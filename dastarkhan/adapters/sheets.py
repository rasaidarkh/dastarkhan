"""Tables that a person edits on the organizer page <-> validated rows.

The page shows names where the files hold codes; both are understood when the table is read back.
"""

import math
from collections.abc import Iterable, Sequence

import pandas as pd
from pydantic import BaseModel

from dastarkhan.adapters.csv_import import validate_rows
from dastarkhan.model.instance import InstanceError
from dastarkhan.preferences import PairRule, SideRule
from dastarkhan.schemas import GuestRow, RuleRow, TableRow

GUEST_COLUMNS = ["name", "guest_id", "kin_group", "age_group", "gender", "language", "household_id",
                 "spouse", "honoured", "attending", "companions", "sit_with", "avoid"]  # fmt: skip
NAMED_COLUMNS = ["a", "relation", "b", "always", "points"]
SIDE_COLUMNS = ["a", "b", "effect", "points"]
HARD = {"together": "must_together", "apart": "conflict", "at table": "fixed_table"}
RELATION = {rule: relation for relation, rule in HARD.items()}


def frame_of(rows: Sequence[BaseModel], columns: Sequence[str]) -> pd.DataFrame:
    records = [
        {k: ";".join(v) if isinstance(v, tuple) else v for k, v in row.model_dump().items()}
        for row in rows
    ]
    return pd.DataFrame(records, columns=list(columns))


def as_text(frame: pd.DataFrame) -> pd.DataFrame:
    """What an editor returns, as the text cells of a CSV file. Empty lines are dropped."""

    def text(value: object) -> str:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return ""
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value).strip()

    cells = frame.map(text)
    filled = cells.replace("False", "").astype(bool).any(axis=1)
    return cells[filled].reset_index(drop=True)


def display_names(people: Iterable[GuestRow]) -> dict[str, str]:
    """Code -> name, for guests whose name no other guest has."""
    names = [(g.guest_id, g.name) for g in people if g.name]
    count: dict[str, int] = {}
    for _, name in names:
        count[name] = count.get(name, 0) + 1
    return {code: name for code, name in names if count[name] == 1}


def guests_frame(people: Sequence[GuestRow]) -> pd.DataFrame:
    """The guest list with names in place of codes in the columns that point at other guests."""
    names = display_names(people)

    def shown(codes: object) -> object:
        if not isinstance(codes, str):  # an empty cell
            return codes
        return ";".join(names.get(c, c) for c in codes.split(";"))

    frame = frame_of(people, GUEST_COLUMNS)
    for column in ("spouse", "sit_with", "avoid"):
        frame[column] = frame[column].map(shown)
    return frame


def guests_of(frame: pd.DataFrame) -> tuple[GuestRow, ...]:
    """A guest without a code gets the next free one: N001, N002, ..."""
    cells = as_text(frame)
    taken = set(cells.guest_id)
    free = (code for code in (f"N{k:03}" for k in range(1, 10_000)) if code not in taken)
    cells["guest_id"] = [code or next(free) for code in cells.guest_id]
    return tuple(validate_rows(cells, GuestRow, "guest list"))


def tables_of(frame: pd.DataFrame) -> tuple[TableRow, ...]:
    return tuple(validate_rows(as_text(frame), TableRow, "tables"))


def sides_frame(sides: Iterable[SideRule]) -> pd.DataFrame:
    return pd.DataFrame([s.model_dump() for s in sides], columns=SIDE_COLUMNS)


def sides_of(frame: pd.DataFrame) -> tuple[SideRule, ...]:
    lines = as_text(frame).to_dict("records")
    return tuple(SideRule(**line) for line in lines if all(line[c] for c in SIDE_COLUMNS))


def named_frame(
    rules: Iterable[RuleRow], pairs: Iterable[PairRule], names: dict[str, str]
) -> pd.DataFrame:
    """Rules about named guests: the hard ones of rules.csv and the pairs of the preferences."""
    found = [
        (names.get(r.a, r.a), RELATION[r.rule], names.get(r.b or "", r.b), True, None)
        for r in rules
        if r.rule in RELATION
    ]
    found += [
        (names.get(p.a, p.a), p.effect, names.get(p.b, p.b), p.points is None, p.points)
        for p in pairs
    ]
    return pd.DataFrame(found, columns=NAMED_COLUMNS)


def named_of(
    frame: pd.DataFrame, rules: Iterable[RuleRow]
) -> tuple[tuple[RuleRow, ...], tuple[PairRule, ...]]:
    """The other rules stay; a line with "always" becomes a rule, a line with points a pair."""
    kept = [r for r in rules if r.rule not in RELATION]
    pairs = []
    for line in as_text(frame).to_dict("records"):
        if not (line["a"] and line["b"] and line["relation"]):
            continue
        if line["always"] == "True" or line["relation"] == "at table":
            kept.append(RuleRow(rule=HARD[line["relation"]], a=line["a"], b=line["b"]))
        elif not line["points"]:
            raise InstanceError(f"named guests: give points for {line['a']} and {line['b']}")
        else:
            pairs.append(
                PairRule(a=line["a"], b=line["b"], effect=line["relation"], points=line["points"])
            )
    return tuple(kept), tuple(pairs)
