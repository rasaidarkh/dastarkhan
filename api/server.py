"""Local RSVP prototype: personal link -> form -> stored answer -> CSV export for the solver.

The link carries a signed token, so nobody can answer for a guest without having the link. The
same property protects the form against cross-site requests: the attacker would need the token.
"""

import argparse
import base64
import csv
import hashlib
import hmac
import io
import json
import os
import sqlite3
import sys
import time
from collections import deque
from collections.abc import Awaitable, Callable, Iterator
from contextlib import closing, contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from dastarkhan.schemas import GuestRow

TEMPLATES = Jinja2Templates(Path(__file__).parent / "templates")
VALID_AFTER_EVENT = timedelta(days=7)
DELETE_AFTER_EVENT = timedelta(days=30)
REQUESTS_PER_MINUTE = 30  # per address, for the guest pages
COLUMNS = list(GuestRow.model_fields)
# What a guest may answer. Name, gender, spouse and "honoured" belong to the organizer's list.
ANSWERS = ("attending", "companions", "language", "kin_group", "age_group", "household_id",
           "sit_with", "avoid")  # fmt: skip
# What a guest may choose. "couple" is missing on purpose: only the organizer sets it.
KIN_LABELS = {
    "ozhurty": "Relatives on the father's side (өз жұрты)",
    "nagashy": "Relatives on the mother's side (нағашы)",
    "kudalar": "In-laws (құдалар)",
    "friends": "Friends",
    "colleagues": "Colleagues",
    "schoolmates": "Schoolmates",
    "other": "Other",
}


def make_token(secret: str, event: str, guest: str, event_date: date) -> str:
    expires = datetime.combine(event_date, datetime.min.time(), UTC) + VALID_AFTER_EVENT
    payload = json.dumps([event, guest, int(expires.timestamp())]).encode()
    return f"{_encode(payload)}.{_encode(_sign(secret, payload))}"


def read_token(secret: str, token: str) -> tuple[str, str] | None:
    """(event, guest), or None if the token is malformed, forged or expired."""
    try:
        payload, signature = (
            base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)) for part in token.split(".")
        )
        if not hmac.compare_digest(signature, _sign(secret, payload)):
            return None
        event, guest, expires = json.loads(payload)
    except ValueError:
        return None
    return (event, guest) if time.time() < expires else None


def _sign(secret: str, payload: bytes) -> bytes:
    return hmac.new(secret.encode(), payload, hashlib.sha256).digest()


def _encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


@contextmanager
def database(path: Path) -> Iterator[sqlite3.Connection]:
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS guest"
            "(event TEXT, guest TEXT, answer TEXT, delete_on TEXT, PRIMARY KEY (event, guest))"
        )
        # Expired events disappear the next time anybody uses the database.
        db.execute("DELETE FROM guest WHERE delete_on < ?", (date.today().isoformat(),))
        yield db


def invite(path: Path, secret: str, event: str, event_date: date, guests: list[str]) -> list[str]:
    with database(path) as db:
        delete_on = (event_date + DELETE_AFTER_EVENT).isoformat()
        rows = [(event, guest, delete_on) for guest in guests]
        db.executemany("INSERT OR IGNORE INTO guest VALUES (?, ?, NULL, ?)", rows)
    return [make_token(secret, event, g, event_date) for g in guests]


def create_app(path: Path, secret: str, admin_token: str) -> FastAPI:
    app = FastAPI(title="Dastarkhan RSVP", docs_url=None, redoc_url=None, openapi_url=None)

    recent: dict[str, deque[float]] = {}

    @app.middleware("http")
    async def limit_rate(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.url.path.startswith("/rsvp/"):
            address = request.client.host if request.client else ""
            now, times = time.monotonic(), recent.setdefault(address, deque())
            while times and now - times[0] > 60:
                times.popleft()
            if len(times) >= REQUESTS_PER_MINUTE:
                return PlainTextResponse("Too many requests. Please wait a minute.", 429)
            times.append(now)
        return await call_next(request)

    def invited(event: str) -> set[str]:
        with database(path) as db:
            return {g for (g,) in db.execute("SELECT guest FROM guest WHERE event = ?", (event,))}

    def page(request: Request, name: str, status: int = 200, **context: object) -> HTMLResponse:
        return TEMPLATES.TemplateResponse(request, name, context, status_code=status)

    def form_page(
        request: Request, guest: str, errors: dict[str, str], old: dict[str, str]
    ) -> HTMLResponse:
        kin = list(KIN_LABELS.items())
        status = 422 if errors else 200
        return page(request, "form.html", status, guest=guest, kin=kin, errors=errors, old=old)

    def invalid_link(request: Request) -> HTMLResponse:
        return page(request, "message.html", 404, text="This link is not valid.")

    def require_admin(given: str | None) -> None:
        if not hmac.compare_digest((given or "").encode(), admin_token.encode()):
            raise HTTPException(403, "admin token required")

    @app.get("/rsvp/{token}")
    def form(request: Request, token: str) -> HTMLResponse:
        who = read_token(secret, token)
        if who is None or who[1] not in invited(who[0]):
            return invalid_link(request)
        return form_page(request, who[1], {}, {})

    @app.post("/rsvp/{token}")
    async def answer(request: Request, token: str) -> HTMLResponse:
        who = read_token(secret, token)
        codes = invited(who[0]) if who else set()
        if who is None or who[1] not in codes:
            return invalid_link(request)
        old = {k: str(v).strip() for k, v in (await request.form()).items()}
        cells = {k: v for k, v in old.items() if k in ANSWERS and v}
        errors: dict[str, str] = {}
        row = None
        try:
            row = GuestRow.model_validate(cells | {"guest_id": who[1]})
        except ValidationError as error:
            for e in error.errors():
                errors[str(e["loc"][0]) if e["loc"] else "companions"] = "Please check this answer."
        if cells.get("kin_group") not in KIN_LABELS:
            errors["kin_group"] = "Please check this answer."
        if old.get("consent") != "yes":
            errors["consent"] = "Your consent is needed to store the answers."
        if row is None or errors:
            return form_page(request, who[1], errors, old)
        with database(path) as db:
            db.execute(
                "UPDATE guest SET answer = ? WHERE event = ? AND guest = ?",
                (row.model_dump_json(), *who),
            )
        text = "Thank you, your answer is saved."
        unknown = sorted({*row.sit_with, *row.avoid} - codes)
        if unknown:
            text += f" These codes are not on the guest list: {', '.join(unknown)}."
        return page(request, "message.html", text=text)

    @app.get("/admin/export/{event}")
    def export(
        event: str, x_admin_token: Annotated[str | None, Header()] = None
    ) -> PlainTextResponse:
        require_admin(x_admin_token)
        with database(path) as db:
            answers = db.execute(
                "SELECT answer FROM guest WHERE event = ? AND answer IS NOT NULL ORDER BY guest",
                (event,),
            ).fetchall()
        out = io.StringIO()
        writer = csv.DictWriter(out, COLUMNS, lineterminator="\n")
        writer.writeheader()
        for (stored,) in answers:
            cells = json.loads(stored).items()
            writer.writerow({k: ";".join(v) if isinstance(v, list) else v for k, v in cells})
        return PlainTextResponse(out.getvalue(), media_type="text/csv")

    @app.delete("/admin/event/{event}")
    def delete(event: str, x_admin_token: Annotated[str | None, Header()] = None) -> dict[str, int]:
        require_admin(x_admin_token)
        with database(path) as db:
            return {"deleted": db.execute("DELETE FROM guest WHERE event = ?", (event,)).rowcount}

    return app


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m api.server")
    parser.add_argument("--db", type=Path, default=Path("rsvp.sqlite3"))
    parser.add_argument("--port", type=int, default=8000)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="start the form on this computer")
    new = commands.add_parser("invite", help="create personal links")
    new.add_argument("event")
    new.add_argument("date", type=date.fromisoformat, help="event date, YYYY-MM-DD")
    new.add_argument("guests", nargs="+")
    args = parser.parse_args()
    try:
        secret, admin = os.environ["DASTARKHAN_SECRET"], os.environ["DASTARKHAN_ADMIN_TOKEN"]
    except KeyError as missing:
        sys.exit(f"Set the environment variable {missing} first.")
    if args.command == "invite":
        tokens = invite(args.db, secret, args.event, args.date, args.guests)
        for guest, token in zip(args.guests, tokens, strict=True):
            sys.stdout.write(f"{guest}: http://127.0.0.1:{args.port}/rsvp/{token}\n")
        return
    # The access log would contain the tokens, because they are part of the address.
    uvicorn.run(create_app(args.db, secret, admin), port=args.port, access_log=False)


if __name__ == "__main__":
    main()
