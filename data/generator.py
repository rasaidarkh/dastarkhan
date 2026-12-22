"""Synthetic events and conferences. Every assumption is a constant here and listed in docs/DATA.md.

python -m data.generator        writes the committed instances to data/main/
"""

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from random import Random

from pydantic import BaseModel

from dastarkhan.schemas import AttendeeRow, GuestRow, RuleRow, TableRow

SPARE_SEATS = 0.10  # share of seats left empty
# --- toi ---
EVENT_TABLE = 10
KIN = {
    "ozhurty": 0.28,
    "nagashy": 0.18,
    "kudalar": 0.18,
    "friends": 0.14,
    "colleagues": 0.10,
    "schoolmates": 0.08,
    "other": 0.04,
}
HOUSEHOLD_SIZE = {1: 0.34, 2: 0.40, 3: 0.13, 4: 0.09, 5: 0.04}
RELATIVES = ("ozhurty", "nagashy", "kudalar")
AGE_RELATIVES = {"18-35": 0.25, "36-55": 0.40, "56+": 0.35}
AGE_PEERS = {"18-35": 0.65, "36-55": 0.30, "56+": 0.05}
LANGUAGE_RELATIVES = {"kk": 0.50, "ru": 0.10, "kk_ru": 0.40}
LANGUAGE_PEERS = {"kk": 0.25, "ru": 0.30, "kk_ru": 0.45}
ONE_FORM_PER_HOUSEHOLD = 0.30  # one person answers and lists the others as companions
AGE_NOT_GIVEN = 0.10
HAS_WISHES = 0.35
WISH_IN_OWN_GROUP = 0.85
CONFLICTS_PER_GUEST = 0.03
CONFLICT_CONFIRMED = 0.80
# --- toi, the organizer's own list ---
CHILD_AMONG_FURTHER_MEMBERS = 0.6  # third and later members of a household who are under 18
HONOURED = 0.06  # share of adults whom the organizer marks as honoured guests
WISHES_KNOWN_TO_ORGANIZER = 0.15
# Invented people: common first names and surnames combined at random.
MEN = ("Arman", "Daulet", "Nurlan", "Bolat", "Serik", "Askar", "Kanat", "Timur", "Aidos", "Marat",
       "Ruslan", "Azamat", "Bauyrzhan", "Sanzhar", "Yerzhan", "Talgat", "Zhandos", "Madi",
       "Olzhas", "Daniyar", "Nurzhan", "Kairat", "Samat", "Galym")  # fmt: skip
WOMEN = ("Aigerim", "Dinara", "Gulnara", "Saule", "Aliya", "Madina", "Zhanar", "Asel", "Kamila",
         "Aizhan", "Botagoz", "Karlygash", "Gulmira", "Nazgul", "Dana", "Ainur", "Zarina",
         "Togzhan", "Meruyert", "Sholpan", "Aruzhan", "Zhuldyz", "Laura", "Aida")  # fmt: skip
SURNAMES = ("Akhmetov", "Omarov", "Suleimenov", "Abdrakhmanov", "Kaliyev", "Zhumabayev", "Ospanov",
            "Iskakov", "Tulegenov", "Mukanov", "Sadykov", "Kassymov", "Baimukhanov", "Nurpeisov",
            "Kenzhebayev", "Amanzholov", "Yessenov", "Kurmangaliyev", "Zhunusov", "Abenov",
            "Sarsenbayev", "Mamyrov", "Utepov", "Bekov")  # fmt: skip
# --- conference ---
CONFERENCE_TABLE = 8
PEOPLE_PER_ORGANIZATION = 6
ROLES = {"attendee": 0.78, "speaker": 0.10, "moderator": 0.03, "sponsor": 0.06, "organizer": 0.03}
TRACK_TOPICS = {
    "ai": ("machine learning", "computer vision", "natural language", "robotics"),
    "industry": ("optimization", "logistics", "energy", "agritech"),
    "society": ("public health", "education", "urban planning", "climate", "healthcare analytics"),
    "business": ("fintech", "marketing analytics", "blockchain", "statistics"),
    "systems": ("data engineering", "cybersecurity", "cloud infrastructure"),
}
TOPIC_COUNT = {1: 0.15, 2: 0.30, 3: 0.30, 4: 0.15, 5: 0.10}
TOPIC_IN_OWN_TRACK = 0.70
GOAL_ATTENDEE = {"learn": 0.50, "partner": 0.20, "hire": 0.08, "mentor": 0.05, "none": 0.17}
GOAL_OTHER = {"learn": 0.05, "partner": 0.35, "hire": 0.30, "mentor": 0.20, "none": 0.10}
TRACK_NOT_GIVEN = 0.10
PANEL_TABLES = 0.20  # share of tables that get one assigned speaker or moderator
CONFERENCE_CONFLICTS = 0.01


@dataclass(frozen=True)
class Dataset:
    people: tuple[GuestRow, ...] | tuple[AttendeeRow, ...]
    tables: tuple[TableRow, ...]
    rules: tuple[RuleRow, ...]


def _draw[T](rng: Random, weights: dict[T, float]) -> T:
    return rng.choices(list(weights), list(weights.values()))[0]


def make_tables(n_people: int, capacity: int, ranked: bool) -> tuple[TableRow, ...]:
    """Ranked: one head table, then rings of equally good tables (about 20%, 40% and the rest)."""
    count = -(-round(n_people * (1 + SPARE_SEATS)) // capacity)

    def prestige(t: int) -> int:
        if not ranked or t == 0:
            return 1
        share = t / count
        return 2 if share <= 0.2 or t == 1 else 3 if share <= 0.6 else 4

    return tuple(
        TableRow(table_id=f"T{t + 1:03}", capacity=capacity, prestige=prestige(t))
        for t in range(count)
    )


def make_guests(n_people: int, rng: Random, prefix: str = "G") -> list[GuestRow]:
    """Guests whose forms cover exactly n_people seats, without wishes."""
    guests: list[GuestRow] = []
    seated = household = 0
    while seated < n_people:
        household += 1
        size = min(_draw(rng, HOUSEHOLD_SIZE), n_people - seated)
        seated += size
        kin = _draw(rng, KIN)
        relative = kin in RELATIVES
        language = _draw(rng, LANGUAGE_RELATIVES if relative else LANGUAGE_PEERS)
        age = _draw(rng, AGE_RELATIVES if relative else AGE_PEERS)
        one_form = size > 1 and rng.random() < ONE_FORM_PER_HOUSEHOLD
        for member in range(1 if one_form else size):
            # The first two are partners of similar age; further members are adult children.
            own_age = age if member < 2 else {"56+": "36-55"}.get(age, "18-35")
            guests.append(
                GuestRow(
                    guest_id=f"{prefix}{len(guests) + 1:04}",
                    attending="yes",
                    companions=size - 1 if one_form else 0,
                    language=language,
                    kin_group=kin,
                    age_group=None if rng.random() < AGE_NOT_GIVEN else own_age,
                    household_id=f"{prefix}H{household:04}" if size > 1 and not one_form else None,
                )
            )
    return guests


def make_event(n_people: int, seed: int) -> Dataset:
    rng = Random(f"event-{n_people}-{seed}")
    couple = [
        GuestRow(
            guest_id=f"C{i}",
            attending="yes",
            companions=0,
            language="kk_ru",
            kin_group="couple",
            age_group="18-35",
            household_id="CH",
        )
        for i in (1, 2)
    ]
    guests = make_guests(n_people - 2, rng)
    by_kin: dict[str, list[GuestRow]] = {}
    for g in guests:
        by_kin.setdefault(g.kin_group, []).append(g)

    def strangers(g: GuestRow, pool: Sequence[GuestRow]) -> list[str]:
        home = g.household_id
        return [o.guest_id for o in pool if o is not g and (home is None or o.household_id != home)]

    wishes: dict[str, tuple[str, ...]] = {}
    for g in guests:
        if rng.random() >= HAS_WISHES:
            continue
        chosen: list[str] = []
        for _ in range(rng.randint(1, 3)):
            pool = by_kin[g.kin_group] if rng.random() < WISH_IN_OWN_GROUP else guests
            options = [o for o in strangers(g, pool) if o not in chosen]
            if options:
                chosen.append(rng.choice(options))
        wishes[g.guest_id] = tuple(chosen)

    avoid: dict[str, tuple[str, ...]] = {}
    rules: list[RuleRow] = []
    for g in rng.sample(guests, min(len(guests), round(CONFLICTS_PER_GUEST * n_people))):
        options = [
            o
            for o in strangers(g, guests)
            if o not in wishes.get(g.guest_id, ()) and g.guest_id not in wishes.get(o, ())
        ]
        if options:
            other = rng.choice(options)
            avoid[g.guest_id] = (other,)
            if rng.random() < CONFLICT_CONFIRMED:
                rules.append(RuleRow(rule="conflict", a=g.guest_id, b=other))
    guests = [
        g.model_copy(
            update={"sit_with": wishes.get(g.guest_id, ()), "avoid": avoid.get(g.guest_id, ())}
        )
        for g in guests
    ]
    tables = make_tables(n_people, EVENT_TABLE, ranked=True)
    return Dataset((*couple, *guests), tables, tuple(rules))


def make_invited(n_people: int, seed: int) -> Dataset:
    """The organizer's own list: every person is a named row with gender, spouse and age.

    Households are a couple and, from the third member on, their children. Besides the ordinary
    tables there are kids' tables with a seat for every child; they matter only if the organizer
    asks for a kids' table.
    """
    rng = Random(f"invited-{n_people}-{seed}")

    taken: set[str] = set()

    def person(code: str, man: bool, surname: str, **cells: object) -> GuestRow:
        name = ""
        while not name or name in taken:  # a name is given only once, so it identifies a guest
            name = f"{rng.choice(MEN if man else WOMEN)} {surname if man else surname + 'a'}"
        taken.add(name)
        base = {"attending": "yes", "companions": 0, "gender": "m" if man else "f"}
        return GuestRow.model_validate({**base, **cells, "guest_id": code, "name": name})

    family = rng.choice(SURNAMES)
    newlyweds = {
        "language": "kk_ru",
        "kin_group": "couple",
        "age_group": "18-35",
        "household_id": "CH",
    }
    people = [
        person("C1", True, family, spouse="C2", **newlyweds),
        person("C2", False, family, spouse="C1", **newlyweds),
    ]
    household = 0
    while len(people) < n_people:
        household += 1
        size = min(_draw(rng, HOUSEHOLD_SIZE), n_people - len(people))
        kin = _draw(rng, KIN)
        relative = kin in RELATIVES
        language = _draw(rng, LANGUAGE_RELATIVES if relative else LANGUAGE_PEERS)
        age = _draw(rng, AGE_RELATIVES if relative else AGE_PEERS)
        surname, husband = rng.choice(SURNAMES), rng.random() < 0.5
        first = len(people) - 1  # the number in the code of the first member
        for member in range(size):
            code = f"G{len(people) - 1:04}"
            cells: dict[str, object] = {"language": language, "kin_group": kin}
            if size > 1:
                cells["household_id"] = f"H{household:03}"
            if member < 2:
                man = husband if member == 0 else not husband
                cells["age_group"] = age
                if size > 1:
                    cells["spouse"] = f"G{first if member else first + 1:04}"
                cells["honoured"] = rng.random() < HONOURED
            else:
                man = rng.random() < 0.5
                child = rng.random() < CHILD_AMONG_FURTHER_MEMBERS
                cells["age_group"] = "0-17" if child else {"56+": "36-55"}.get(age, "18-35")
            people.append(person(code, man, surname, **cells))
    guests = people[2:]
    adults = [g for g in guests if g.age_group != "0-17"]
    wishes: dict[str, tuple[str, ...]] = {}
    for g in adults:
        others = [
            o.guest_id
            for o in adults
            if o is not g and (g.household_id is None or o.household_id != g.household_id)
        ]
        if others and rng.random() < WISHES_KNOWN_TO_ORGANIZER:
            wishes[g.guest_id] = (rng.choice(others),)
    rules = []
    for g in rng.sample(adults, min(len(adults), round(CONFLICTS_PER_GUEST * n_people))):
        options = [
            o.guest_id
            for o in adults
            if o is not g
            and (g.household_id is None or o.household_id != g.household_id)
            and o.guest_id not in wishes.get(g.guest_id, ())
            and g.guest_id not in wishes.get(o.guest_id, ())
        ]
        if options:
            rules.append(RuleRow(rule="conflict", a=g.guest_id, b=rng.choice(options)))
    people = [g.model_copy(update={"sit_with": wishes.get(g.guest_id, ())}) for g in people]
    tables = list(make_tables(n_people, EVENT_TABLE, ranked=True))
    children = sum(g.age_group == "0-17" for g in people)
    last = max(t.prestige for t in tables) + 1
    tables += [
        TableRow(table_id=f"K{k + 1:02}", capacity=EVENT_TABLE, prestige=last, kids=True)
        for k in range(-(-children // EVENT_TABLE))
    ]
    return Dataset(tuple(people), tuple(tables), tuple(rules))


def make_conference(n_people: int, seed: int) -> Dataset:
    rng = Random(f"conference-{n_people}-{seed}")
    count = max(3, round(n_people / PEOPLE_PER_ORGANIZATION))
    # A few large delegations and many small ones: size falls with the square root of the rank.
    organizations = {f"Org{k + 1:03}": (k + 1) ** -0.5 for k in range(count)}
    everything = [t for pool in TRACK_TOPICS.values() for t in pool]
    people = []
    for i in range(n_people):
        role = _draw(rng, ROLES)
        track = rng.choice(list(TRACK_TOPICS))
        topics: list[str] = []
        for _ in range(_draw(rng, TOPIC_COUNT)):
            pool = TRACK_TOPICS[track] if rng.random() < TOPIC_IN_OWN_TRACK else everything
            topics.append(rng.choice([t for t in pool if t not in topics] or everything))
        people.append(
            AttendeeRow(
                attendee_id=f"A{i + 1:04}",
                organization=_draw(rng, organizations),
                role=role,
                topics=tuple(dict.fromkeys(topics)),
                session_track=None if rng.random() < TRACK_NOT_GIVEN else track,
                goal=_draw(rng, GOAL_ATTENDEE if role == "attendee" else GOAL_OTHER),
                language=rng.choice(["kk", "ru", "en"]),
            )
        )
    tables = make_tables(n_people, CONFERENCE_TABLE, ranked=False)
    speakers = [p.attendee_id for p in people if p.role in ("speaker", "moderator")]
    panel = tables[: max(1, round(PANEL_TABLES * len(tables)))]
    rules = [
        RuleRow(rule="host_table", a=s, b=t.table_id) for s, t in zip(speakers, panel, strict=False)
    ]
    ids = [p.attendee_id for p in people]
    for _ in range(round(CONFERENCE_CONFLICTS * n_people)):
        a, b = rng.sample(ids, 2)
        rules.append(RuleRow(rule="conflict", a=a, b=b))
    return Dataset(tuple(people), tables, tuple(rules))


def write_rows(path: Path, schema: type[BaseModel], rows: Sequence[BaseModel]) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(schema.model_fields), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            cells = row.model_dump()
            writer.writerow(
                {k: ";".join(v) if isinstance(v, tuple) else v for k, v in cells.items()}
            )


def write_dataset(folder: Path, data: Dataset) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    write_rows(folder / "people.csv", type(data.people[0]), data.people)
    write_rows(folder / "tables.csv", TableRow, data.tables)
    write_rows(folder / "rules.csv", RuleRow, data.rules)


if __name__ == "__main__":
    MAIN = Path(__file__).parent / "main"
    for n in (60, 200):
        write_dataset(MAIN / f"event_{n}", make_event(n, seed=1))
    write_dataset(MAIN / "toi_invited_60", make_invited(60, seed=3))
    for n in (40, 100):
        write_dataset(MAIN / f"conference_{n}", make_conference(n, seed=1))
