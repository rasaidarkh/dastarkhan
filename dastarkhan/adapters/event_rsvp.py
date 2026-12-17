"""Mode A: RSVP responses -> instance."""

from collections.abc import Iterable, Sequence
from itertools import combinations

from dastarkhan.adapters import split_rules, to_tables
from dastarkhan.config import EventWeights
from dastarkhan.model.instance import Instance, InstanceError, Person, build_instance
from dastarkhan.model.weights import elder_seat_bonus, event_pair_weight
from dastarkhan.schemas import GuestRow, RuleRow, TableRow


def _expand(guest: GuestRow) -> list[GuestRow]:
    """Companions take seats too: 'G7' with two companions becomes G7, G7+1, G7+2."""
    own = {"companions": 0, "age_group": None, "sit_with": (), "avoid": ()}
    extra = range(1, (guest.companions or 0) + 1)
    return [guest] + [
        guest.model_copy(update={**own, "guest_id": f"{guest.guest_id}+{n}"}) for n in extra
    ]


def event_instance(
    guests: Sequence[GuestRow],
    tables: Sequence[TableRow],
    rules: Iterable[RuleRow],
    w: EventWeights,
) -> tuple[Instance, list[str]]:
    """Returns the instance and notes for the organizer (unknown codes, unconfirmed wishes)."""
    attending = ("yes", "maybe") if w.include_maybe else ("yes",)
    parties = [_expand(g) for g in guests if g.attending in attending]
    people = [g for party in parties for g in party]
    index = {g.guest_id: i for i, g in enumerate(people)}
    seats = to_tables(tables)
    rules = list(rules)
    if any(r.rule == "separate_organization" for r in rules):
        raise InstanceError("separate_organization is only available in conference mode")
    conflicts, together, fixed = split_rules(rules, index, {t.id: i for i, t in enumerate(seats)})

    together += [(index[party[0].guest_id], index[g.guest_id]) for party in parties for g in party]
    household_head: dict[str, int] = {}
    for i, g in enumerate(people):
        if g.household_id is not None:
            together.append((household_head.setdefault(g.household_id, i), i))
    if seats:
        head_table = min(range(len(seats)), key=lambda t: (seats[t].prestige, t))
        fixed += [(i, head_table) for i, g in enumerate(people) if g.kin_group == "couple"]

    worst = max((t.prestige for t in seats), default=1)
    instance = build_instance(
        "event",
        [Person(g.guest_id, g.kin_group, g.age_group == "56+") for g in people],
        seats,
        pairs=[
            (i, j, event_pair_weight(people[i], people[j], w))
            for i, j in combinations(range(len(people)), 2)
        ],
        conflicts=conflicts,
        together=together,
        fixed=fixed,
        seat_bonus=[
            (i, t, elder_seat_bonus(table.prestige, worst, w))
            for i, g in enumerate(people)
            if g.age_group == "56+"
            for t, table in enumerate(seats)
        ],
    )
    return instance, _notes(people, index, instance)


def _notes(people: list[GuestRow], index: dict[str, int], ins: Instance) -> list[str]:
    notes = []
    for i, g in enumerate(people):
        for code in g.sit_with:
            if code not in index:
                notes.append(f"{g.guest_id} wants to sit with '{code}', who is not attending")
        for code in g.avoid:
            j = index.get(code)
            if j is None:
                notes.append(f"{g.guest_id} wants to avoid '{code}', who is not attending")
            elif (min(i, j), max(i, j)) not in ins.conflicts:
                notes.append(f"{g.guest_id} wants to avoid '{code}': not confirmed, ignored")
    return notes
