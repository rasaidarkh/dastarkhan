"""Mode A: guests (RSVP answers or the organizer's own list) and preferences -> instance."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations

from dastarkhan.adapters import split_rules, to_tables
from dastarkhan.config import EventWeights
from dastarkhan.model.instance import Instance, InstanceError, Pair, Person, build_instance
from dastarkhan.model.weights import SCALE, PairScorer, seat_bonus
from dastarkhan.preferences import EventPreferences, classic
from dastarkhan.schemas import GuestRow, RuleRow, TableRow

CHILD, ELDER = "0-17", "56+"
NEAR_HEAD = "seats near the head table"


@dataclass(frozen=True)
class EventProblem:
    """The instance together with what is needed to explain a seating to the organizer."""

    instance: Instance
    notes: list[str]
    people: list[GuestRow]  # one per seat, in the order of instance.persons
    scorer: PairScorer


def _expand(guest: GuestRow) -> list[GuestRow]:
    """Companions take seats too: 'G7' with two companions becomes G7, G7+1, G7+2."""
    own = {"companions": 0, "age_group": None, "sit_with": (), "avoid": (), "name": None,
           "gender": None, "spouse": None, "honoured": False}  # fmt: skip
    extra = range(1, (guest.companions or 0) + 1)
    return [guest] + [
        guest.model_copy(update={**own, "guest_id": f"{guest.guest_id}+{n}"}) for n in extra
    ]


def _lookup(people: Sequence[GuestRow]) -> dict[str, int]:
    """A guest is found by code, or by name if exactly one guest has this name."""
    found = {g.guest_id: i for i, g in enumerate(people)}
    names: dict[str, list[int]] = {}
    for i, g in enumerate(people):
        if g.name:
            names.setdefault(g.name, []).append(i)
    for name, owners in names.items():
        if len(owners) == 1:
            found.setdefault(name, owners[0])
    return found


def _with_codes(people: list[GuestRow], find: dict[str, int]) -> list[GuestRow]:
    """Wishes may name a guest; the rest of the program compares codes."""
    if not any(g.name for g in people):
        return people

    def code(text: str) -> str:
        return people[find[text]].guest_id if text in find else text

    return [
        g.model_copy(
            update={"sit_with": tuple(map(code, g.sit_with)), "avoid": tuple(map(code, g.avoid))}
        )
        for g in people
    ]


def event_problem(
    guests: Sequence[GuestRow],
    tables: Sequence[TableRow],
    rules: Iterable[RuleRow],
    prefs: EventPreferences,
) -> EventProblem:
    attending = ("yes", "maybe") if prefs.include_maybe else ("yes",)
    parties = [_expand(g) for g in guests if g.attending in attending]
    people = [g for party in parties for g in party]
    find = _lookup(people)
    people = _with_codes(people, find)
    index = {g.guest_id: i for i, g in enumerate(people)}
    seats = to_tables(tables)
    rules = list(rules)
    if any(r.rule == "separate_organization" for r in rules):
        raise InstanceError("separate_organization is only available in conference mode")
    conflicts, together, fixed = split_rules(rules, find, {t.id: i for i, t in enumerate(seats)})
    notes: list[str] = []

    # families
    together += [(index[party[0].guest_id], index[g.guest_id]) for party in parties for g in party]
    child = [g.age_group == CHILD for g in people]
    head_of: dict[tuple[str, str], int] = {}
    for i, g in enumerate(people):
        if g.household_id is None:
            continue
        if child[i] and prefs.children != "with_family":
            if prefs.children == "free":
                continue
            key = (g.household_id, "children")  # brothers and sisters share a kids' table
        elif prefs.households == "always":
            key = (g.household_id, "family")
        else:
            continue
        together.append((head_of.setdefault(key, i), i))
    spouses: set[frozenset[str]] = set()
    for i, g in enumerate(people):
        if g.spouse is None:
            continue
        j = find.get(g.spouse)
        if j is None:
            notes.append(f"{g.guest_id}: spouse '{g.spouse}' is not on the list")
        elif j != i:
            spouses.add(frozenset((g.guest_id, people[j].guest_id)))
            if prefs.spouses == "always":
                together.append((i, j))

    # named guests
    named: dict[frozenset[str], float] = {}
    for rule in prefs.pairs:
        for code in (rule.a, rule.b):
            if code not in find:
                raise InstanceError(f"preferences, named guests: unknown guest '{code}'")
        i, j = find[rule.a], find[rule.b]
        if i == j:
            raise InstanceError(f"preferences, named guests: '{rule.a}' is paired with itself")
        if rule.points is None:
            (together if rule.effect == "together" else conflicts).append((i, j))
        else:
            key = frozenset((people[i].guest_id, people[j].guest_id))
            signed = rule.points if rule.effect == "together" else -rule.points
            named[key] = named.get(key, 0.0) + signed

    # tables
    regular = [t for t, table in enumerate(seats) if not table.kids] or list(range(len(seats)))
    banned: list[Pair] = []
    if prefs.children == "kids_table" and any(child):
        kids = [t for t, table in enumerate(seats) if table.kids]
        if not kids:
            raise InstanceError("children: no table is marked as a kids' table")
        room = sum(seats[t].capacity for t in kids)
        if sum(child) > room:
            raise InstanceError(
                f"children: {sum(child)} children do not fit into {room} seats at the kids' tables"
            )
        adults, other = len(people) - sum(child), sum(seats[t].capacity for t in regular)
        if adults > other:
            raise InstanceError(
                f"{adults} adults do not fit into {other} seats at the other tables"
            )
        banned = [
            (i, t)
            for i in range(len(people))
            for t in range(len(seats))
            if child[i] != seats[t].kids
        ]
    if seats:
        head_table = min(regular, key=lambda t: (seats[t].prestige, t))
        fixed += [(i, head_table) for i, g in enumerate(people) if g.kin_group == "couple"]
    worst = max((seats[t].prestige for t in regular), default=1)
    bonus = []
    for i, g in enumerate(people):
        points = (prefs.elders_near_head if g.age_group == ELDER else 0) + (
            prefs.honoured_near_head if g.honoured else 0
        )
        if points:
            bonus += [(i, t, seat_bonus(seats[t].prestige, worst, points)) for t in regular]

    scorer = PairScorer(prefs, spouses, named)
    pairs, penalties = [], []
    for i, j in combinations(range(len(people)), 2):
        value = scorer.value(people[i], people[j])
        if value > 0:
            pairs.append((i, j, value))
        elif value < 0:
            penalties.append((i, j, -value))
    instance = build_instance(
        "event",
        [Person(g.guest_id, g.kin_group, g.age_group == ELDER) for g in people],
        seats,
        pairs=pairs,
        penalties=penalties,
        conflicts=conflicts,
        together=together,
        fixed=fixed,
        seat_bonus=bonus,
        banned=banned,
    )
    notes += _notes(people, index, instance, prefs)
    return EventProblem(instance, notes, people, scorer)


def event_instance(
    guests: Sequence[GuestRow],
    tables: Sequence[TableRow],
    rules: Iterable[RuleRow],
    w: EventWeights,
    prefs: EventPreferences | None = None,
) -> tuple[Instance, list[str]]:
    """Returns the instance and notes for the organizer (unknown codes, unconfirmed wishes).

    Without preferences the fixed weights of the configuration apply.
    """
    problem = event_problem(guests, tables, rules, prefs or classic(w))
    return problem.instance, problem.notes


def breakdown(problem: EventProblem, seat: Sequence[int]) -> dict[str, float]:
    """The points of a seating by reason. The sum is the objective."""
    total: dict[str, float] = {}
    at_table: dict[int, list[int]] = {}
    for i, t in enumerate(seat):
        at_table.setdefault(t, []).append(i)
    for members in at_table.values():
        for i, j in combinations(members, 2):
            parts = problem.scorer.parts(problem.people[i], problem.people[j])
            for reason, points in parts.items():
                total[reason] = total.get(reason, 0.0) + points
    near = sum(b for i, t, b in problem.instance.seat_bonus if seat[i] == t) / SCALE
    if near:
        total[NEAR_HEAD] = near
    return total


def kept(
    problem: EventProblem, seat: Sequence[int], sides: Iterable[str] | None = None
) -> dict[str, tuple[int, int]]:
    """How a seating treats families, sides, children and the seats near the head table.

    Every value is (how many, out of how many). For a side the first number is its largest group
    at one table. Without sides, those are reported that the preferences ask to sit apart.
    """
    ins, people = problem.instance, problem.people
    at = {g.guest_id: seat[i] for i, g in enumerate(people)}
    found: dict[str, tuple[int, int]] = {}
    couples = [tuple(pair) for pair in problem.scorer.spouses]
    if couples:
        same = sum(at[a] == at[b] for a, b in couples)
        found["Husband and wife at one table"] = (same, len(couples))
    homes: dict[str, set[int]] = {}
    for g in people:
        if g.household_id:
            homes.setdefault(g.household_id, set()).add(at[g.guest_id])
    if homes:
        found["Households at one table"] = (sum(len(t) == 1 for t in homes.values()), len(homes))
    if sides is None:
        rules = problem.scorer.prefs.sides
        sides = [r.a for r in rules if r.a == r.b and r.effect == "apart"]
    for side in sides:
        members = [at[g.guest_id] for g in people if g.kin_group == side]
        if members:
            largest = max(members.count(table) for table in set(members))
            found[f"Largest group of {side} at one table"] = (largest, len(members))
    children = [g for g in people if g.age_group == CHILD]
    if children and any(t.kids for t in ins.tables):
        there = sum(ins.tables[at[g.guest_id]].kids for g in children)
        found["Children at a kids' table"] = (there, len(children))
    for label, group in (
        ("Guests of 56 and older", [g for g in people if g.age_group == ELDER]),
        ("Honoured guests", [g for g in people if g.honoured]),
    ):
        if group:
            near = sum(ins.tables[at[g.guest_id]].prestige <= 2 for g in group)
            found[f"{label} at tables of rank 1 or 2"] = (near, len(group))
    return found


def _notes(
    people: list[GuestRow], index: dict[str, int], ins: Instance, prefs: EventPreferences
) -> list[str]:
    notes = []
    for i, g in enumerate(people):
        for code in g.sit_with:
            if code not in index:
                notes.append(f"{g.guest_id} wants to sit with '{code}', who is not attending")
        for code in g.avoid:
            j = index.get(code)
            if j is None:
                notes.append(f"{g.guest_id} wants to avoid '{code}', who is not attending")
            elif prefs.avoid == 0 and (min(i, j), max(i, j)) not in ins.conflicts:
                notes.append(f"{g.guest_id} wants to avoid '{code}': not confirmed, ignored")
    return notes
