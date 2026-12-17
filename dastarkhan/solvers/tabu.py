"""Tabu search: always take the best non-tabu move, even if it makes the seating worse.

Every iteration scores the complete neighbourhood (all swaps and all relocations) with matrix
operations, O(U^2 + U*T). A unit that leaves a table may not return for `tenure` iterations,
unless that gives a new best solution (aspiration).
"""

import time
from random import Random

import numpy as np

from dastarkhan.config import SolverConfig
from dastarkhan.model.instance import Instance
from dastarkhan.model.units import contract
from dastarkhan.solvers.base import SolverResult, make_result
from dastarkhan.solvers.baselines import greedy_assignment

FORBIDDEN = np.iinfo(np.int64).min // 4


class TabuSolver:
    name = "tabu"

    def __init__(self, config: SolverConfig) -> None:
        self.config = config.tabu
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        p = contract(instance)
        assign = greedy_assignment(p, Random(seed), self.attempts)
        if assign is None:
            return make_result(self.name, instance, None, started)
        first_feasible = time.perf_counter() - started

        rows = np.arange(p.n_units)
        conflict = p.conflict.astype(np.int64)
        members = np.zeros((p.n_units, p.n_tables), dtype=np.int64)
        members[rows, assign] = 1
        gains, clashes = p.gains(assign), conflict @ members
        free = p.capacity - p.size @ members
        tabu_until = np.zeros((p.n_units, p.n_tables), dtype=np.int64)
        current, best, best_assign, best_step = 0, 0, assign.copy(), 0
        step = 0
        for step in range(1, self.config.max_iterations + 1):
            if step - best_step > self.config.max_stagnation:
                break
            if time.perf_counter() - started > time_limit:
                break
            own = gains[rows, assign]
            tabu = tabu_until >= step

            relocate = gains - own[:, None]
            ok = p.allowed & (clashes == 0) & (free[None, :] >= p.size[:, None])
            ok[rows, assign] = False
            ok &= ~tabu | (current + relocate > best)
            relocate = np.where(ok, relocate, FORBIDDEN)

            there = gains[:, assign] - own[:, None]  # [u, v]: u moves to v's table
            swap = there + there.T - 2 * p.weight
            extra = p.size[:, None] - p.size[None, :]
            fits = (free[assign][None, :] >= extra) & p.allowed[:, assign]
            fits &= clashes[:, assign] == conflict  # the only enemy there may be v, who leaves
            ok = fits & fits.T & (assign[:, None] != assign[None, :])
            tabu_pair = tabu[:, assign]
            ok &= ~(tabu_pair | tabu_pair.T) | (current + swap > best)
            swap = np.where(ok, swap, FORBIDDEN)

            r, s = int(relocate.argmax()), int(swap.argmax())
            r_delta, s_delta = int(relocate.flat[r]), int(swap.flat[s])
            if max(r_delta, s_delta) == FORBIDDEN:
                continue  # everything is tabu; wait until something expires
            if r_delta >= s_delta:
                u, target = divmod(r, p.n_tables)
                shifts = [(u, int(assign[u]), target)]
            else:
                u, v = divmod(s, p.n_units)
                a, b = int(assign[u]), int(assign[v])
                shifts = [(u, a, b), (v, b, a)]
            for u, a, b in shifts:
                assign[u] = b
                free[a] += p.size[u]
                free[b] -= p.size[u]
                gains[:, a] -= p.weight[:, u]
                gains[:, b] += p.weight[:, u]
                clashes[:, a] -= conflict[:, u]
                clashes[:, b] += conflict[:, u]
                tabu_until[u, a] = step + self.config.tenure
            current += max(r_delta, s_delta)
            if current > best:
                best, best_assign, best_step = current, assign.copy(), step
        return make_result(
            self.name,
            instance,
            p.to_persons(best_assign),
            started,
            first_feasible_s=first_feasible,
            info={"iterations": step, "improvement_over_greedy": best / 1000},
        )
