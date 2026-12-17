"""Solver interface, the common result type, and feasible construction."""

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from random import Random
from typing import Literal, Protocol

import numpy as np

from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import Instance
from dastarkhan.model.units import IntArray, UnitProblem
from dastarkhan.model.weights import SCALE

Status = Literal["optimal", "feasible", "infeasible", "no_solution"]


@dataclass(frozen=True, slots=True)
class SolverResult:
    method: str
    status: Status
    assignment: tuple[int, ...] | None  # person -> table
    objective: float | None  # points, always on the full instance
    best_bound: float | None  # valid upper bound for the full instance, if known
    runtime_s: float
    time_to_first_feasible_s: float | None
    violations: tuple[str, ...]
    info: Mapping[str, object] = field(default_factory=dict)

    @property
    def gap(self) -> float | None:
        if self.best_bound is None or self.objective is None:
            return None
        return max(0.0, self.best_bound - self.objective) / max(abs(self.objective), 1e-9)


class Solver(Protocol):
    name: str

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult: ...


def make_result(
    method: str,
    ins: Instance,
    seat: tuple[int, ...] | None,
    started: float,
    *,
    status: Status = "feasible",
    best_bound: float | None = None,
    first_feasible_s: float | None = None,
    info: Mapping[str, object] | None = None,
) -> SolverResult:
    """Score a seating with the independent referee, not with the solver's own counter."""
    runtime = time.perf_counter() - started
    if seat is None:
        failed: Status = "infeasible" if status == "infeasible" else "no_solution"
        return SolverResult(method, failed, None, None, best_bound, runtime, None, (), info or {})
    return SolverResult(
        method=method,
        status=status,
        assignment=seat,
        objective=objective(ins, seat) / SCALE,
        best_bound=best_bound,
        runtime_s=runtime,
        time_to_first_feasible_s=runtime if first_feasible_s is None else first_feasible_s,
        violations=violations(ins, seat),
        info=info or {},
    )


Chooser = Callable[[int, list[int], IntArray], int]
"""(unit, feasible tables, remaining seats) -> chosen table"""


def construct(
    p: UnitProblem,
    order: Sequence[int],
    new_chooser: Callable[[], Chooser],
    rng: Random,
    attempts: int,
) -> IntArray | None:
    """Seat units one by one. Fixed units go first, so nobody takes their seats.

    Seating in an arbitrary order can dead-end when large households are left for last. Each
    retry therefore moves the unit that got stuck to the front; every tenth retry starts over
    with the largest units first in a random order. Each attempt gets a fresh chooser, so a
    chooser may keep state about the units it has already seated.
    """
    queue = sorted(order, key=lambda u: int(p.allowed[u].sum()) > 1)
    for attempt in range(1, attempts + 1):
        assign, stuck = _seat_all(p, queue, new_chooser())
        if stuck is None:
            return assign
        if attempt % 10 == 0:
            rng.shuffle(queue)
            queue.sort(key=lambda u: (int(p.allowed[u].sum()) > 1, -int(p.size[u])))
        else:
            queue.remove(stuck)
            queue.insert(0, stuck)
    return None


def _seat_all(p: UnitProblem, queue: Sequence[int], choose: Chooser) -> tuple[IntArray, int | None]:
    assign = np.full(p.n_units, -1, dtype=np.int64)
    free = p.capacity.copy()
    blocked = ~p.allowed
    for u in queue:
        options = np.flatnonzero((free >= p.size[u]) & ~blocked[u]).tolist()
        if not options:
            return assign, u
        t = choose(u, options, free)
        assign[u] = t
        free[t] -= p.size[u]
        blocked[p.conflict[u], t] = True
    return assign, None
