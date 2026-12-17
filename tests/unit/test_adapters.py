import pytest

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.model.instance import InstanceError
from dastarkhan.schemas import AttendeeRow, GuestRow, RuleRow, TableRow
from tests.factories import CONFIG

TABLES = [TableRow(table_id="T1", capacity=4, prestige=1), TableRow(table_id="T2", capacity=4, prestige=2)]  # fmt: skip # noqa: E501


def guest(guest_id, **kw):
    base = {"attending": "yes", "companions": 0, "language": "kk", "kin_group": "friends"}
    return GuestRow(guest_id=guest_id, **(base | kw))


def test_event_adapter():
    guests = [
        guest("C", kin_group="couple"),
        guest("E", age_group="56+", companions=1, kin_group="nagashy"),
        guest("F", household_id="H", avoid=("E", "NO")),
        guest("G", household_id="H", sit_with=("ABSENT",)),
        guest("N", attending="no"),
    ]
    rules = [RuleRow(rule="conflict", a="F", b="C")]
    ins, notes = event_instance(guests, TABLES, rules, CONFIG.event)
    assert [p.id for p in ins.persons] == ["C", "E", "E+1", "F", "G"]
    assert ins.units == ((0,), (1, 2), (3, 4))
    assert ins.fixed == ((0, 0),)  # the couple sits at the head table
    assert ins.conflicts == {(0, 3)}
    assert ins.seat_bonus == ((1, 0, 2000),)  # only E is an elder
    assert len(notes) == 3  # E is unconfirmed, NO and ABSENT do not attend


def test_conference_adapter():
    people = [
        AttendeeRow(attendee_id=a, organization=o, role="attendee")
        for a, o in [("A", "X"), ("B", "X"), ("C", "Y"), ("D", "Y")]
    ]
    rules = [
        RuleRow(rule="separate_organization", a="X"),
        RuleRow(rule="host_table", a="C", b="T2"),
    ]
    ins = conference_instance(people, TABLES, rules, CONFIG.conference)
    assert ins.conflicts == {(0, 1)}
    assert ins.penalties == ((0, 1, 3000), (2, 3, 3000))
    assert ins.fixed == ((2, 1),)


def test_unknown_code_names_row_and_column():
    with pytest.raises(InstanceError, match="rules row 2, column b: unknown code 'T9'"):
        event_instance(
            [guest("A")], TABLES, [RuleRow(rule="fixed_table", a="A", b="T9")], CONFIG.event
        )
