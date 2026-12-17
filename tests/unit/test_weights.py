import pytest

from dastarkhan.model.weights import (
    conference_pair_weight,
    elder_seat_bonus,
    event_pair_weight,
    organization_penalty,
)
from dastarkhan.schemas import AttendeeRow, GuestRow
from tests.factories import CONFIG


def guest(guest_id, **kw):
    base = {"attending": "yes", "companions": 0, "language": "kk", "kin_group": "friends"}
    return GuestRow(guest_id=guest_id, **(base | kw))


def attendee(attendee_id, **kw):
    return AttendeeRow(attendee_id=attendee_id, **({"organization": "X", "role": "attendee"} | kw))


@pytest.mark.parametrize(
    ("a", "b", "points"),
    [
        ({}, {}, 3 + 1),  # kin + language
        ({"kin_group": "other"}, {"kin_group": "other"}, 1),  # "other" is not a relationship
        ({"language": "kk"}, {"language": "ru", "kin_group": "nagashy"}, 0),
        ({"language": "kk_ru"}, {"language": "ru", "kin_group": "nagashy"}, 1),
        ({"age_group": "56+"}, {"age_group": "56+"}, 3 + 1 + 1),
        ({"age_group": None}, {"age_group": None}, 3 + 1),  # unknown ages never match
        ({"sit_with": ("B",)}, {}, 3 + 1 + 4),
        ({"sit_with": ("B",)}, {"sit_with": ("A",)}, 3 + 1 + 8),
    ],
)
def test_event_pair_weight(a, b, points):
    first, second = guest("A", **a), guest("B", **b)
    assert event_pair_weight(first, second, CONFIG.event) == points * 1000
    assert event_pair_weight(second, first, CONFIG.event) == points * 1000


@pytest.mark.parametrize(
    ("a", "b", "points"),
    [
        ({}, {}, 0),
        ({"topics": ("ml", "energy")}, {"topics": ("ml", "cloud")}, 4 / 3),
        ({"goal": "hire"}, {"goal": "learn"}, 1),
        ({"goal": "hire"}, {"goal": "learn", "role": "speaker"}, 0),
        ({"goal": "partner"}, {"goal": "partner"}, 1),
        ({"session_track": "S"}, {"session_track": "S"}, 1),
    ],
)
def test_conference_pair_weight(a, b, points):
    first, second = attendee("A", **a), attendee("B", **b)
    assert conference_pair_weight(first, second, CONFIG.conference) == round(points * 1000)
    assert conference_pair_weight(second, first, CONFIG.conference) == round(points * 1000)


def test_penalty_and_elder_bonus():
    assert organization_penalty(attendee("A"), attendee("B"), CONFIG.conference) == 3000
    other = attendee("B", organization="Y")
    assert organization_penalty(attendee("A"), other, CONFIG.conference) == 0
    assert [elder_seat_bonus(p, 3, CONFIG.event) for p in (1, 2, 3)] == [2000, 1000, 0]
    assert elder_seat_bonus(1, 1, CONFIG.event) == 0
