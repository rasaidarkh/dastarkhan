"""Exact model in OR-Tools CP-SAT.

x[u, t] = 1 if unit u sits at table t. z[u, v, t] linearizes "u and v are both at t":
  positive weight: z <= x[u, t] and z <= x[v, t]   (the objective pushes z up)
  negative weight: z >= x[u, t] + x[v, t] - 1      (the objective pushes z down)
The second line is required for the same-organization penalty; with only the first one the
solver would set z = 0 and never pay it.

Capacity cuts: sum over v of size[v] * z[u, v, t] <= (capacity[t] - size[u]) * x[u, t].
They follow from the other constraints for whole seatings, but not for fractional ones: without
them the relaxation can spread everybody evenly over all tables and collect every pair weight,
which makes the upper bound useless.
"""

import time
from dataclasses import dataclass
from random import Random
from typing import Any

import numpy as np
from ortools.sat.python import cp_model

from dastarkhan.config import CpSatConfig, SolverConfig
from dastarkhan.model.instance import Instance, sparsify
from dastarkhan.model.metrics import best_possible
from dastarkhan.model.units import IntArray, UnitProblem, contract
from dastarkhan.model.weights import SCALE
from dastarkhan.solvers.base import SolverResult, Status, make_result
from dastarkhan.solvers.baselines import greedy_assignment


@dataclass(frozen=True)
class SeatingModel:
    model: Any
    x: dict[tuple[int, int], Any]  # (unit, table)
    z: dict[tuple[int, int, int], Any]  # (unit, unit, table)


def build_model(p: UnitProblem, capacity_cuts: bool) -> SeatingModel:
    model = cp_model.CpModel()
    x = {
        (u, t): model.new_bool_var(f"x_{u}_{t}")
        for u in range(p.n_units)
        for t in range(p.n_tables)
        if p.allowed[u, t]
    }
    z: dict[tuple[int, int, int], Any] = {}
    tables_of = [[t for t in range(p.n_tables) if (u, t) in x] for u in range(p.n_units)]
    for u, tables in enumerate(tables_of):
        model.add_exactly_one(x[u, t] for t in tables)
    for t in range(p.n_tables):
        inside = [u for u in range(p.n_units) if (u, t) in x]
        model.add(sum(int(p.size[u]) * x[u, t] for u in inside) <= int(p.capacity[t]))
    terms = [int(p.bonus[u, t]) * var for (u, t), var in x.items() if p.bonus[u, t]]
    partners: dict[tuple[int, int], list[Any]] = {}
    for u, v in np.argwhere(np.triu(p.weight)).tolist():
        if p.conflict[u, v] or p.size[u] + p.size[v] > p.capacity.max():
            continue  # these two can never share a table
        w = int(p.weight[u, v])
        for t in tables_of[u]:
            if (v, t) not in x:
                continue
            link = z[u, v, t] = model.new_bool_var(f"z_{u}_{v}_{t}")
            if w > 0:
                model.add_implication(link, x[u, t])
                model.add_implication(link, x[v, t])
                partners.setdefault((u, t), []).append(int(p.size[v]) * link)
                partners.setdefault((v, t), []).append(int(p.size[u]) * link)
            else:
                model.add_bool_or(link, x[u, t].negated(), x[v, t].negated())
            terms.append(w * link)
    for u, v in np.argwhere(np.triu(p.conflict)).tolist():
        for t in tables_of[u]:
            if (v, t) in x:
                model.add_at_most_one(x[u, t], x[v, t])
    if capacity_cuts:
        for (u, t), load in partners.items():
            model.add(sum(load) <= int(p.capacity[t] - p.size[u]) * x[u, t])
    model.maximize(sum(terms))
    return SeatingModel(model, x, z)


def interchangeable_tables(p: UnitProblem) -> list[list[int]]:
    """Groups of tables that can be renamed without changing anything.

    Capacity, seat bonuses and fixed seats must all match, so the head table is never grouped
    with ordinary ones.
    """
    classes: dict[tuple[int, bytes, bytes], list[int]] = {}
    for t in range(p.n_tables):
        key = (int(p.capacity[t]), p.bonus[:, t].tobytes(), p.allowed[:, t].tobytes())
        classes.setdefault(key, []).append(t)
    return [c for c in classes.values() if len(c) > 1]


def order_tables(m: SeatingModel, classes: list[list[int]]) -> None:
    """Symmetry breaking: a unit may open a table only if an earlier unit sits at the previous
    equal table."""
    for tables in classes:
        for before, t in zip(tables, tables[1:], strict=False):
            earlier: list[Any] = []
            for u in sorted(u for u, table in m.x if table == t):
                m.model.add_bool_or(*earlier, m.x[u, t].negated())
                earlier.append(m.x[u, before])


def canonical(assign: IntArray, classes: list[list[int]]) -> IntArray:
    """Rename interchangeable tables in order of their first unit, as order_tables requires."""
    n_units = len(assign)
    result = assign.copy()
    for tables in classes:
        first = {t: int(np.argmax(assign == t)) if (assign == t).any() else n_units for t in tables}
        for new, old in zip(tables, sorted(tables, key=lambda t: first[t]), strict=True):
            result[assign == old] = new
    return result


class _FirstSolution(cp_model.CpSolverSolutionCallback):
    def __init__(self, started: float) -> None:
        super().__init__()
        self.started = started
        self.seconds: float | None = None

    def on_solution_callback(self) -> None:
        if self.seconds is None:
            self.seconds = time.perf_counter() - self.started


class CpSatSolver:
    name = "cpsat"

    def __init__(self, config: SolverConfig, overrides: CpSatConfig | None = None) -> None:
        self.config = overrides or config.cpsat
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        cfg = self.config
        reduced, kept = instance, 1.0
        k = cfg.sparsify_k if len(instance.persons) > cfg.all_pairs_up_to else None
        if k is not None:
            reduced, kept = sparsify(instance, k)
        complete = len(reduced.pairs) == len(instance.pairs)
        p = contract(reduced)
        m = build_model(p, cfg.capacity_cuts)
        self._prepare(m, p)
        classes = interchangeable_tables(p) if cfg.break_symmetry else []
        order_tables(m, classes)
        if cfg.use_hint:
            hint = greedy_assignment(contract(instance), Random(seed), self.attempts)
            if hint is not None:
                hint = canonical(hint, classes)
                for (u, t), var in m.x.items():
                    m.model.add_hint(var, int(hint[u] == t))

        solver = cp_model.CpSolver()
        solver.parameters.num_workers = cfg.workers
        solver.parameters.random_seed = seed
        build_s = time.perf_counter() - started
        solver.parameters.max_time_in_seconds = max(0.1, time_limit - build_s)
        first = _FirstSolution(started)
        code = solver.solve(m.model, first)

        info: dict[str, object] = {
            "workers": cfg.workers,
            "sparsify_k": k,
            "weight_kept": kept,
            "use_hint": cfg.use_hint,
            "break_symmetry": cfg.break_symmetry,
            "capacity_cuts": cfg.capacity_cuts,
            "build_s": build_s,
            "variables": len(m.model.proto.variables),
            "constraints": len(m.model.proto.constraints),
            "solver_status": solver.status_name(code),
        }
        if code == cp_model.INFEASIBLE:
            return make_result(self.name, instance, None, started, status="infeasible", info=info)
        if code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return make_result(self.name, instance, None, started, info=info)
        assign = [0] * p.n_units
        for (u, t), var in m.x.items():
            if solver.boolean_value(var):
                assign[u] = t
        value, model_bound = self._in_points(solver.objective_value, solver.best_objective_bound, p)
        info |= {"model_objective": value, "model_bound": model_bound}
        return make_result(
            self.name,
            instance,
            p.to_persons(assign),
            started,
            # A bound of the sparsified model says nothing about the full objective.
            status=self._status(code == cp_model.OPTIMAL, complete),
            best_bound=self._full_bound(model_bound, complete),
            first_feasible_s=first.seconds,
            info=info,
        )

    def _prepare(self, m: SeatingModel, p: UnitProblem) -> None:
        """Hook for a different objective."""

    def _in_points(self, value: float, bound: float, p: UnitProblem) -> tuple[float, float]:
        return (value + p.constant) / SCALE, (bound + p.constant) / SCALE

    def _status(self, proven: bool, complete: bool) -> Status:
        return "optimal" if proven and complete else "feasible"

    def _full_bound(self, bound: float, complete: bool) -> float | None:
        return bound if complete else None


class FairSolver(CpSatSolver):
    """Maximizes the satisfaction of the least satisfied person instead of the total.

    Satisfaction is the achieved share of the best table mates a person could have. Event mode
    only, because a penalty has no meaning on this scale. `objective` in the result is still the
    ordinary total, so both goals can be compared; the fair value is info["model_objective"].
    """

    name = "fair"

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        if instance.penalties:
            raise ValueError("the fair objective is only defined without penalties")
        self.instance = instance
        return super().solve(instance, time_limit, seed)

    def _prepare(self, m: SeatingModel, p: UnitProblem) -> None:
        unit_of = {person: u for u, unit in enumerate(p.units) for person in unit}
        to_unit: dict[tuple[int, int], int] = {}  # (person, other unit) -> weight
        for i, j, w in self.instance.pairs:
            for a, b in ((i, j), (j, i)):
                to_unit[a, unit_of[b]] = to_unit.get((a, unit_of[b]), 0) + w
        links: dict[tuple[int, int], list[Any]] = {}
        for (u, v, _), var in m.z.items():
            links.setdefault((u, v), []).append(var)
        achieved: dict[int, list[Any]] = {i: [] for i in unit_of}
        for (person, v), w in to_unit.items():
            u = unit_of[person]
            if u == v:
                achieved[person].append(w)
            else:
                achieved[person] += [w * var for var in links.get((min(u, v), max(u, v)), [])]
        worst = m.model.new_int_var(0, SCALE, "worst_satisfaction")
        for person, best in enumerate(best_possible(self.instance).tolist()):
            if best > 0:
                m.model.add(SCALE * sum(achieved[person]) >= best * worst)
        m.model.maximize(worst)

    def _in_points(self, value: float, bound: float, p: UnitProblem) -> tuple[float, float]:
        return value / SCALE, bound / SCALE

    def _status(self, proven: bool, complete: bool) -> Status:
        return "feasible"  # info["solver_status"] tells whether the fair optimum is proven

    def _full_bound(self, bound: float, complete: bool) -> float | None:
        return None
