"""Random rows for tests only. Not a model of real events and never used for reported results."""

from contextlib import suppress
from random import Random

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.config import Config, load_config
from dastarkhan.model.instance import Instance, InstanceError
from dastarkhan.schemas import AttendeeRow, GuestRow, RuleRow, TableRow

CONFIG = load_config()
TOPICS = ["optimization", "energy", "fintech", "education", "robotics", "statistics"]


def tables(n_people: int, capacity: int, spare: int) -> list[TableRow]:
    count = -(-(n_people + spare) // capacity)
    return [
        TableRow(table_id=f"T{t}", capacity=capacity, prestige=min(t + 1, 3)) for t in range(count)
    ]


def event(seed: int, n: int, capacity: int = 4, config: Config = CONFIG) -> Instance:
    rng = Random(seed)
    ids = [f"G{i}" for i in range(n)]
    guests = [
        GuestRow(
            guest_id=g,
            attending="yes",
            companions=0,
            language=rng.choice(["kk", "ru", "kk_ru"]),
            kin_group=rng.choice(["ozhurty", "nagashy", "friends", "other"]),
            age_group=rng.choice(["18-35", "36-55", "56+", None]),
            household_id=f"H{rng.randrange(n)}" if rng.random() < 0.4 else None,
            sit_with=tuple(rng.sample([x for x in ids if x != g], min(1, n - 1))),
        )
        for g in ids
    ]
    rules = [
        RuleRow(rule="conflict", a=a, b=b) for a, b in (rng.sample(ids, 2) for _ in range(n // 4))
    ]
    return event_instance(guests, tables(n, capacity, capacity // 2), rules, config.event)[0]


def conference(seed: int, n: int, capacity: int = 4, config: Config = CONFIG) -> Instance:
    rng = Random(seed)
    people = [
        AttendeeRow(
            attendee_id=f"A{i}",
            organization=f"Org{rng.randrange(max(2, n // 4))}",
            role=rng.choice(["attendee", "attendee", "speaker"]),
            topics=tuple(rng.sample(TOPICS, rng.randint(0, 3))),
            goal=rng.choice(["learn", "hire", "partner", "none"]),
            session_track=rng.choice(["X", "Y", None]),
        )
        for i in range(n)
    ]
    rules = [RuleRow(rule="host_table", a="A0", b="T0"), RuleRow(rule="conflict", a="A0", b="A1")]
    return conference_instance(people, tables(n, capacity, capacity // 2), rules, config.conference)


def valid(make, start: int, count: int, *args, **kwargs) -> list[Instance]:
    """The first `count` random instances that are not contradictory."""
    found, seed = [], start
    while len(found) < count:
        with suppress(InstanceError):
            found.append(make(seed, *args, **kwargs))
        seed += 1
    return found
