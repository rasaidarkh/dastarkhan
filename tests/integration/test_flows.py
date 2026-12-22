from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from api.server import REQUESTS_PER_MINUTE, create_app, database, invite, make_token
from dastarkhan.__main__ import main
from dastarkhan.adapters.csv_import import load_instance
from dastarkhan.preferences import PRESETS
from dastarkhan.solvers import make_solver
from tests.factories import CONFIG

ROOT = Path(__file__).parents[2]
SAMPLES = ROOT / "data" / "samples"
ADMIN = {"X-Admin-Token": "admin"}
SOON = date.today() + timedelta(days=30)
ANSWER = {
    "attending": "yes",
    "companions": "1",
    "language": "kk",
    "kin_group": "friends",
    "consent": "yes",
}


def sample_args(mode):
    folder = SAMPLES / f"tiny_{mode}"
    people = folder / ("guests.csv" if mode == "event" else "people.csv")
    files = {"--people": people, "--tables": folder / "tables.csv", "--rules": folder / "rules.csv"}
    return ["--mode", mode, *(str(x) for pair in files.items() for x in pair)]


@pytest.mark.parametrize(("mode", "people"), [("event", 17), ("conference", 12)])
def test_cli_solves_the_sample(mode, people, tmp_path, capsys):
    out = tmp_path / "seating.csv"
    assert main(["solve", *sample_args(mode), "--method", "sa", "--out", str(out)]) == 0
    assert len(out.read_text().splitlines()) == people + 1
    assert "feasible" in capsys.readouterr().out


def test_cli_reports_bad_input(tmp_path, capsys):
    bad = tmp_path / "tables.csv"
    bad.write_text("table_id,capacity,prestige\nT1,zero,1\n")
    args = sample_args("event")
    args[args.index("--tables") + 1] = str(bad)
    assert main(["solve", *args]) == 2
    assert "tables.csv, row 2, column capacity" in capsys.readouterr().err


@pytest.fixture
def service(tmp_path):
    path = tmp_path / "rsvp.sqlite3"
    tokens = invite(path, "secret", "toi", SOON, ["G1", "G2", "G3"])
    return TestClient(create_app(path, "secret", "admin")), tokens


def test_rsvp_export_solve_delete(service, tmp_path):
    client, tokens = service
    assert "G1" in client.get(f"/rsvp/{tokens[0]}").text
    reply = client.post(f"/rsvp/{tokens[0]}", data=ANSWER | {"sit_with": "G2;NOPE"})
    assert reply.status_code == 200
    assert "not on the guest list: NOPE" in reply.text
    client.post(f"/rsvp/{tokens[1]}", data=ANSWER | {"companions": "0"})

    export = tmp_path / "guests.csv"
    export.write_text(client.get("/admin/export/toi", headers=ADMIN).text, encoding="utf-8")
    tables = SAMPLES / "tiny_event" / "tables.csv"
    ins, notes = load_instance("event", export, tables, None, CONFIG)
    assert [p.id for p in ins.persons] == ["G1", "G1+1", "G2"]
    assert len(notes) == 1
    result = make_solver("cpsat", CONFIG.solver).solve(ins, 10, 1)
    assert result.violations == ()
    assert len(set(result.assignment)) == 1  # they like each other and they fit

    assert client.delete("/admin/event/toi", headers=ADMIN).json() == {"deleted": 3}
    assert client.get("/admin/export/toi", headers=ADMIN).text.count("\n") == 1
    assert client.get(f"/rsvp/{tokens[0]}").status_code == 404


def test_rsvp_rejects_bad_tokens(service):
    client, tokens = service
    payload, signature = tokens[0].split(".")
    other_payload = tokens[1].split(".")[0]
    expired = make_token("secret", "toi", "G1", date.today() - timedelta(days=9))
    forged = make_token("wrong", "toi", "G1", SOON)
    for token in ("x", "a.b", "%C3%A9.b", f"{other_payload}.{signature}", payload, expired, forged):
        assert client.get(f"/rsvp/{token}").status_code == 404
        assert client.post(f"/rsvp/{token}", data=ANSWER).status_code == 404


@pytest.mark.parametrize(
    "change",
    [
        {"consent": ""},
        {"language": ""},
        {"kin_group": "couple"},
        {"companions": "7"},
        {"sit_with": "A;B;C;D"},
    ],
)
def test_rsvp_rejects_bad_answers(service, change):
    client, tokens = service
    reply = client.post(f"/rsvp/{tokens[0]}", data=ANSWER | change)
    assert reply.status_code == 422
    assert reply.text.count('<small class="error">') == 1
    assert client.get("/admin/export/toi", headers=ADMIN).text.count("\n") == 1


def test_form_escapes_input_and_admin_needs_token(service):
    client, tokens = service
    reply = client.post(f"/rsvp/{tokens[0]}", data={"household_id": '"><script>x</script>'})
    assert "<script>" not in reply.text
    assert client.get("/admin/export/toi").status_code == 403
    assert client.delete("/admin/event/toi", headers={"X-Admin-Token": "no"}).status_code == 403


def test_rate_limit(service):
    client, tokens = service
    codes = [client.get(f"/rsvp/{tokens[0]}").status_code for _ in range(REQUESTS_PER_MINUTE + 1)]
    assert codes == [200] * REQUESTS_PER_MINUTE + [429]
    assert client.get("/admin/export/toi", headers=ADMIN).status_code == 200


def test_answers_are_deleted_30_days_after_the_event(tmp_path):
    path = tmp_path / "rsvp.sqlite3"
    invite(path, "s", "old", date.today() - timedelta(days=31), ["G1"])
    invite(path, "s", "recent", date.today() - timedelta(days=29), ["G1"])
    with database(path) as db:
        assert db.execute("SELECT event FROM guest").fetchall() == [("recent",)]


@pytest.mark.parametrize("mode", ["event", "conference"])
def test_streamlit_solve_compare_replan(mode):
    app = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120).run()
    app.sidebar.radio[0].set_value(mode).run()
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert {m.label: m.value for m in app.metric}["Violations"] == "0"
    people = app.multiselect[0].options
    app.multiselect[0].set_value(people[5:9]).run()
    next(b for b in app.button if b.label == "Re-plan").click().run()
    assert not app.exception
    assert not app.error
    assert {m.label: m.value for m in app.metric}["Broken rules"] == "0"
    next(b for b in app.button if b.label == "Compare all methods").click().run()
    assert not app.exception
    table = next(d.value for d in app.dataframe if "Method" in d.value.columns)
    assert len(table) == 6 and (table.Violations == 0).all()


@pytest.mark.parametrize("rules", PRESETS)
def test_streamlit_rule_sets(rules):
    """The organizer chooses a set of rules for the invited list and gets a plan that keeps it."""
    app = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120).run()
    next(s for s in app.selectbox if s.label == "Start from").set_value(rules).run()
    app.sidebar.button[0].click().run()
    assert not app.exception and not app.error
    assert {m.label: m.value for m in app.metric}["Violations"] == "0"
    kept = next(d.value for d in app.dataframe if "Kept" in d.value.columns)
    kept = dict(zip(kept.Rule, kept.Kept, strict=True))
    assert kept["Husband and wife at one table"] == "18 of 18"
    points = next(d.value for d in app.dataframe if "Points" in d.value.columns)
    objective = float({m.label: m.value for m in app.metric}["Objective"])
    assert points.Points.sum() == pytest.approx(objective, abs=0.06)
    if PRESETS[rules](CONFIG.event).children == "kids_table":
        assert kept["Children at a kids' table"] == "5 of 5"
