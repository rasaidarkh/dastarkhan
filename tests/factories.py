"""Random rows for tests only. Not a model of real events and never used for reported results."""

from contextlib import suppress
from random import Random

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.config import Config, load_config
from dastarkhan.model.instance import Instance, InstanceError
from dastarkhan.preferences import EventPreferences, PairRule, SideRule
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


def event_with_rules(seed: int, n: int, capacity: int = 3, config: Config = CONFIG) -> Instance:
    """A small toi with random preferences of every kind and a kids' table."""
    rng = Random(seed)
    ids = [f"G{i}" for i in range(n)]
    sides = ["ozhurty", "kudalar", "friends"]

    def other(g: str) -> tuple[str, ...]:
        return tuple(rng.sample([x for x in ids if x != g], 1))

    guests = [
        GuestRow(
            guest_id=g,
            attending="yes",
            companions=0,
            language=rng.choice(["kk", "ru", "kk_ru"]),
            kin_group=rng.choice(sides),
            age_group=rng.choice(["0-17", "18-35", "56+", None]),
            gender=rng.choice(["m", "f", None]),
            honoured=rng.random() < 0.2,
            household_id=f"H{rng.randrange(n)}" if rng.random() < 0.4 else None,
            spouse=rng.choice(ids) if rng.random() < 0.2 else None,
            sit_with=other(g) if rng.random() < 0.5 else (),
            avoid=other(g) if rng.random() < 0.3 else (),
        )
        for g in ids
    ]
    a, b = rng.sample(ids, 2)
    prefs = EventPreferences(
        sides=tuple(
            SideRule(
                a=rng.choice(sides),
                b=rng.choice(sides),
                effect=rng.choice(["together", "apart"]),
                points=rng.choice([1, 2, 3]),
            )
            for _ in range(3)
        ),
        same_age=rng.choice([0, 1]),
        shared_language=rng.choice([0, 1]),
        gender=rng.choice(["free", "mixed", "together"]),
        gender_points=1,
        wishes=rng.choice([0, 4]),
        avoid=rng.choice([0, 2]),
        households=rng.choice(["always", "prefer", "free"]),
        household_points=2,
        spouses=rng.choice(["always", "prefer", "free"]),
        spouse_points=3,
        children=rng.choice(["with_family", "kids_table", "free"]),
        elders_near_head=rng.choice([0, 2]),
        honoured_near_head=rng.choice([0, 2]),
        pairs=(
            PairRule(
                a=a, b=b, effect=rng.choice(["together", "apart"]), points=rng.choice([None, 2])
            ),
        ),
    )
    kids = TableRow(table_id="KIDS", capacity=capacity, prestige=4, kids=True)
    seats = [*tables(n, capacity, capacity // 2), kids]
    return event_instance(guests, seats, [], config.event, prefs)[0]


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
