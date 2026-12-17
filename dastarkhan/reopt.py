"""Re-planning after no-shows and late additions without reseating everybody.

Guests who were already seated keep their table. Late guests are placed greedily, the best table
first. Then a local search applies the best improving move or swap while at most `max_moved`
already seated people change their table.
"""

import time
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import Instance
from dastarkhan.model.units import UnitProblem, contract
from dastarkhan.model.weights import SCALE

FORBIDDEN = np.iinfo(np.int64).min // 4


@dataclass(frozen=True, slots=True)
class Replan:
    assignment: tuple[int, ...]
    objective: float
    moved: int  # already seated people who changed their table
    placed: int  # late additions
    runtime_s: float
    violations: tuple[str, ...]


def replan(ins: Instance, seated: Mapping[str, str], max_moved: int) -> Replan | None:
    """`ins` is the new situation, `seated` the old plan (person id -> table id).

    Returns None if a late unit does not fit anywhere without moving others.
    """
    started = time.perf_counter()
    p = contract(ins)
    table = {t.id: k for k, t in enumerate(ins.tables)}
    old = [
        next((table[seated[ins.persons[i].id]] for i in u if ins.persons[i].id in seated), -1)
        for u in p.units
    ]
    home = np.array(old, dtype=np.int64)
    assign = home.copy()
    known = home >= 0
    members = np.zeros((p.n_units, p.n_tables), dtype=np.int64)
    members[np.flatnonzero(known), home[known]] = 1
    for u in sorted(np.flatnonzero(~known).tolist(), key=lambda u: -int(p.size[u])):
        free = p.capacity - p.size @ members
        fits = p.allowed[u] & (free >= p.size[u]) & ~(p.conflict[u] @ members).astype(np.bool_)
        if not fits.any():
            return None
        gain = np.where(fits, p.weight[u] @ members + p.bonus[u], FORBIDDEN)
        assign[u] = int(gain.argmax())
        members[u, assign[u]] = 1
    _improve(p, assign, home, max_moved)
    seat = p.to_persons(assign)
    return Replan(
        assignment=seat,
        objective=objective(ins, seat) / SCALE,
        moved=_moved(p, assign, home),
        placed=int(p.size[~known].sum()),
        runtime_s=time.perf_counter() - started,
        violations=violations(ins, seat),
    )


def _moved(p: UnitProblem, assign: np.ndarray, home: np.ndarray) -> int:  # type: ignore[type-arg]
    return int(p.size[(home >= 0) & (assign != home)].sum())


def _improve(p: UnitProblem, assign: np.ndarray, home: np.ndarray, max_moved: int) -> None:  # type: ignore[type-arg]
    rows = np.arange(p.n_units)
    conflict = p.conflict.astype(np.int64)
    weight_of = np.where(home >= 0, p.size, 0)  # what a change of table costs
    while True:
        members = np.zeros((p.n_units, p.n_tables), dtype=np.int64)
        members[rows, assign] = 1
        gains, clashes = p.gains(assign), conflict @ members
        free = p.capacity - p.size @ members
        budget = max_moved - _moved(p, assign, home)
        away_now = (assign != home) * weight_of
        cost = (np.arange(p.n_tables)[None, :] != home[:, None]) * weight_of[:, None]
        cost = cost - away_now[:, None]  # [u, t]: extra people away from home after the move
        own = gains[rows, assign]

        relocate = gains - own[:, None]
        ok = p.allowed & (clashes == 0) & (free[None, :] >= p.size[:, None]) & (cost <= budget)
        relocate = np.where(ok, relocate, FORBIDDEN)
        relocate[rows, assign] = FORBIDDEN

        there = gains[:, assign] - own[:, None]
        swap = there + there.T - 2 * p.weight
        fits = free[assign][None, :] >= p.size[:, None] - p.size[None, :]
        fits &= p.allowed[:, assign] & (clashes[:, assign] == conflict)
        pair_cost = cost[:, assign]
        ok = fits & fits.T & (assign[:, None] != assign[None, :])
        ok &= pair_cost + pair_cost.T <= budget
        swap = np.where(ok, swap, FORBIDDEN)

        r, s = int(relocate.argmax()), int(swap.argmax())
        if max(relocate.flat[r], swap.flat[s]) <= 0:
            return
        if relocate.flat[r] >= swap.flat[s]:
            u, t = divmod(r, p.n_tables)
            assign[u] = t
        else:
            u, v = divmod(s, p.n_units)
            assign[u], assign[v] = assign[v], assign[u]
