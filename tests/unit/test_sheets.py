"""The tables of the organizer page: what is shown, and what comes back after an edit."""

import pandas as pd
import pytest

from dastarkhan.adapters.csv_import import ImportProblems
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.adapters.sheets import (
    display_names,
    frame_of,
    guests_frame,
    guests_of,
    named_frame,
    named_of,
    sides_frame,
    sides_of,
    tables_of,
)
from dastarkhan.model.instance import InstanceError
from dastarkhan.preferences import PRESETS, EventPreferences, PairRule
from dastarkhan.schemas import RuleRow, TableRow
from data.generator import make_invited
from tests.factories import CONFIG

DATA = make_invited(40, 2)


def test_guest_list_survives_the_page():
    shown = guests_frame(DATA.people)
    names = display_names(DATA.people)
    husband = next(g for g in DATA.people if g.spouse)
    assert shown.spouse[DATA.people.index(husband)] == names[husband.spouse]
    back = guests_of(shown)
    old, _ = event_instance(DATA.people, DATA.tables, DATA.rules, CONFIG.event)
    new, notes = event_instance(back, DATA.tables, DATA.rules, CONFIG.event)
    assert (new, notes) == (old, [])
    assert tables_of(frame_of(DATA.tables, list(TableRow.model_fields))) == DATA.tables


def test_new_guest_gets_a_code_and_empty_lines_are_dropped():
    shown = guests_frame(DATA.people[:3])
    new = {"name": "Dana Bekova", "kin_group": "friends", "language": "kk", "attending": "yes",
           "companions": 0.0, "honoured": False}  # fmt: skip
    empty = {"honoured": False}
    shown = pd.concat([shown, pd.DataFrame([new, empty, new | {"name": "Madi Bekov"}])])
    back = guests_of(shown)
    assert [g.guest_id for g in back[3:]] == ["N001", "N002"]
    assert (back[3].name, back[3].companions, back[3].honoured) == ("Dana Bekova", 0, False)


def test_a_wrong_cell_is_named():
    shown = guests_frame(DATA.people[:2])
    shown.loc[1, "language"] = "en"
    with pytest.raises(ImportProblems, match="guest list, row 3, column language: 'en'"):
        guests_of(shown)


def test_side_rules_round_trip():
    for make in PRESETS.values():
        sides = make(CONFIG.event).sides
        assert sides_of(sides_frame(sides)) == sides


def test_named_guests_become_rules_or_pairs():
    rules = (
        RuleRow(rule="conflict", a="A", b="B"),
        RuleRow(rule="fixed_table", a="A", b="T1"),
        RuleRow(rule="host_table", a="C", b="T2"),
    )
    pairs = (PairRule(a="A", b="C", effect="together", points=2),)
    shown = named_frame(rules, pairs, {"A": "Arman"})
    assert shown.values.tolist()[0][:4] == ["Arman", "apart", "B", True]
    assert named_of(shown, rules) == (
        (
            rules[2],
            RuleRow(rule="conflict", a="Arman", b="B"),
            RuleRow(rule="fixed_table", a="Arman", b="T1"),
        ),
        (PairRule(a="Arman", b="C", effect="together", points=2),),
    )
    shown.loc[0, "always"] = False
    with pytest.raises(InstanceError, match="give points for Arman and B"):
        named_of(shown, rules)
    shown.loc[0, "points"] = 1.5
    assert named_of(shown, ())[1][0] == PairRule(a="Arman", b="B", effect="apart", points=1.5)
    assert EventPreferences(pairs=named_of(shown, ())[1]).pairs[0].points == 1.5
