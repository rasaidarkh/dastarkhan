"""Mode B: registration profiles -> instance."""

from collections.abc import Iterable, Sequence
from itertools import combinations

from dastarkhan.adapters import split_rules, to_tables
from dastarkhan.config import ConferenceWeights
from dastarkhan.model.instance import Instance, InstanceError, Person, build_instance
from dastarkhan.model.weights import conference_pair_weight, organization_penalty
from dastarkhan.schemas import AttendeeRow, RuleRow, TableRow


def conference_instance(
    people: Sequence[AttendeeRow],
    tables: Sequence[TableRow],
    rules: Iterable[RuleRow],
    w: ConferenceWeights,
) -> Instance:
    index = {a.attendee_id: i for i, a in enumerate(people)}
    seats = to_tables(tables)
    rules = list(rules)
    conflicts, together, fixed = split_rules(rules, index, {t.id: i for i, t in enumerate(seats)})
    known = {a.organization for a in people}
    strict = {r.a for r in rules if r.rule == "separate_organization"}
    if strict - known:
        raise InstanceError(f"separate_organization: unknown {sorted(strict - known)}")
    pairs = list(combinations(range(len(people)), 2))
    conflicts += [
        (i, j)
        for i, j in pairs
        if people[i].organization == people[j].organization and people[i].organization in strict
    ]
    return build_instance(
        "conference",
        [Person(a.attendee_id, a.organization) for a in people],
        seats,
        pairs=[(i, j, conference_pair_weight(people[i], people[j], w)) for i, j in pairs],
        penalties=[(i, j, organization_penalty(people[i], people[j], w)) for i, j in pairs],
        conflicts=conflicts,
        together=together,
        fixed=fixed,
    )
