"""Independent referee: objective and hard-constraint checks, straight from the definitions.

Solvers track the objective incrementally. This module recomputes it from the raw instance,
so a bug in a solver cannot hide in its own bookkeeping.
"""

from collections import Counter
from collections.abc import Sequence

from dastarkhan.model.instance import Instance


def objective(ins: Instance, seat: Sequence[int]) -> int:
    """seat[person] = table. Result is in 1/1000 of a point."""
    gain = sum(w for i, j, w in ins.pairs if seat[i] == seat[j])
    cost = sum(c for i, j, c in ins.penalties if seat[i] == seat[j])
    bonus = sum(b for i, t, b in ins.seat_bonus if seat[i] == t)
    return gain - cost + bonus


def violations(ins: Instance, seat: Sequence[int]) -> tuple[str, ...]:
    """Every broken hard constraint in readable form; empty for a feasible seating."""
    person, table = [p.id for p in ins.persons], [t.id for t in ins.tables]
    if len(seat) != len(person):
        return (f"assignment: {len(seat)} seats given for {len(person)} people",)
    bad = [i for i, t in enumerate(seat) if not 0 <= t < len(table)]
    if bad:
        return tuple(f"assignment: {person[i]} has no valid table" for i in bad)
    found: list[str] = []
    load = Counter(seat)
    for t, info in enumerate(ins.tables):
        if load[t] > info.capacity:
            found.append(f"capacity: table {info.id} has {load[t]} people for {info.capacity}")
    for i, j in sorted(ins.conflicts):
        if seat[i] == seat[j]:
            found.append(f"conflict: {person[i]} and {person[j]} share table {table[seat[i]]}")
    for unit in ins.units:
        if len({seat[i] for i in unit}) > 1:
            found.append(f"must_together: [{', '.join(person[i] for i in unit)}] is split")
    for i, t in ins.fixed:
        if seat[i] != t:
            found.append(f"fixed: {person[i]} is not at table {table[t]}")
    for i, t in ins.banned:
        if seat[i] == t:
            found.append(f"banned: {person[i]} may not sit at table {table[t]}")
    return tuple(found)
