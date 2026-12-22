"""The immutable problem instance shared by every solver. People and tables are indices."""

from collections.abc import Iterable
from dataclasses import dataclass, replace
from typing import Literal

Mode = Literal["event", "conference"]
Pair = tuple[int, int]
Weighted = tuple[int, int, int]


class InstanceError(ValueError):
    """The input is contradictory or cannot fit, so no solver should be started."""


@dataclass(frozen=True, slots=True)
class Person:
    id: str
    group: str  # kin_group (event) or organization (conference)
    elder: bool = False


@dataclass(frozen=True, slots=True)
class Table:
    id: str
    capacity: int
    prestige: int
    kids: bool = False


@dataclass(frozen=True, slots=True)
class Instance:
    mode: Mode
    persons: tuple[Person, ...]
    tables: tuple[Table, ...]
    pairs: tuple[Weighted, ...]  # (i, j, weight > 0), i < j
    penalties: tuple[Weighted, ...]  # (i, j, cost > 0), i < j
    conflicts: frozenset[Pair]  # i < j
    units: tuple[tuple[int, ...], ...]  # partition of persons; a unit is never split
    fixed: tuple[Pair, ...]  # (person, table)
    seat_bonus: tuple[Weighted, ...]  # (person, table, value > 0)
    banned: tuple[Pair, ...] = ()  # (person, table): this person may not sit at this table


def build_instance(
    mode: Mode,
    persons: Iterable[Person],
    tables: Iterable[Table],
    *,
    pairs: Iterable[Weighted] = (),
    penalties: Iterable[Weighted] = (),
    conflicts: Iterable[Pair] = (),
    together: Iterable[Pair] = (),
    fixed: Iterable[Pair] = (),
    seat_bonus: Iterable[Weighted] = (),
    banned: Iterable[Pair] = (),
) -> Instance:
    """Normalize the input, merge must-together people into units, reject contradictions."""
    people, seats = tuple(persons), tuple(tables)
    units = _merge(len(people), together)
    instance = Instance(
        mode=mode,
        persons=people,
        tables=seats,
        pairs=tuple(sorted((min(i, j), max(i, j), w) for i, j, w in pairs if w > 0)),
        penalties=tuple(sorted((min(i, j), max(i, j), c) for i, j, c in penalties if c > 0)),
        conflicts=frozenset((min(i, j), max(i, j)) for i, j in conflicts),
        units=units,
        fixed=tuple(sorted(set(fixed))),
        seat_bonus=tuple(sorted(b for b in seat_bonus if b[2] > 0)),
        banned=tuple(sorted(set(banned))),
    )
    problems = _contradictions(instance)
    if problems:
        raise InstanceError("; ".join(problems))
    return instance


def _merge(n: int, together: Iterable[Pair]) -> tuple[tuple[int, ...], ...]:
    """Connected components of the must-together graph (union-find)."""
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in together:
        parent[find(i)] = find(j)
    members: dict[int, list[int]] = {}
    for i in range(n):
        members.setdefault(find(i), []).append(i)
    return tuple(sorted(tuple(m) for m in members.values()))


def _contradictions(ins: Instance) -> list[str]:
    problems: list[str] = []
    name = [p.id for p in ins.persons]
    if len(set(name)) != len(name):
        problems.append("person ids are not unique")
    if len({t.id for t in ins.tables}) != len(ins.tables):
        problems.append("table ids are not unique")
    seats = sum(t.capacity for t in ins.tables)
    if seats < len(name):
        problems.append(f"{len(name)} people do not fit into {seats} seats")
    largest = max((t.capacity for t in ins.tables), default=0)
    fixed_tables: dict[int, set[int]] = {}
    for person, table in ins.fixed:
        fixed_tables.setdefault(person, set()).add(table)
    closed: dict[int, set[int]] = {}
    for person, table in ins.banned:
        closed.setdefault(person, set()).add(table)
    for unit in ins.units:
        label = ", ".join(name[i] for i in unit)
        if len(unit) > largest:
            problems.append(f"group [{label}] is larger than any table")
        shut = set().union(*(closed.get(i, set()) for i in unit))
        open_tables = [
            t for t, table in enumerate(ins.tables) if t not in shut and table.capacity >= len(unit)
        ]
        if shut and not open_tables:
            problems.append(f"group [{label}] has no table where all of it may sit")
        for a, i in enumerate(unit):
            for j in unit[a + 1 :]:
                if (i, j) in ins.conflicts:
                    problems.append(f"{name[i]} and {name[j]} must sit together and apart")
        if len(set().union(*(fixed_tables.get(i, set()) for i in unit))) > 1:
            problems.append(f"group [{label}] is fixed to several tables")
    return problems


def sparsify(ins: Instance, k: int) -> tuple[Instance, float]:
    """Keep a pair if it is among the k heaviest of either person.

    Returns the reduced instance and the share of total pair weight that was kept.
    Ties go to the nearer index, which keeps groups of equal people connected in a band
    instead of linking everyone to the same few low-index people.
    """
    neighbours: list[list[tuple[int, int, int]]] = [[] for _ in ins.persons]
    for i, j, w in ins.pairs:
        neighbours[i].append((-w, j - i, j))
        neighbours[j].append((-w, j - i, i))
    keep: set[Pair] = set()
    for i, options in enumerate(neighbours):
        options.sort()
        keep.update((min(i, j), max(i, j)) for _, _, j in options[:k])
    pairs = tuple(p for p in ins.pairs if (p[0], p[1]) in keep)
    total = sum(w for _, _, w in ins.pairs)
    share = sum(w for _, _, w in pairs) / total if total else 1.0
    return replace(ins, pairs=pairs), share
