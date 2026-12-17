"""Simulated annealing over feasible seatings only.

Two moves: relocate a unit to a table with free seats, or swap two units at different tables.
The matrix gains[u][t] (value of table t for unit u) makes a proposal O(1); an accepted move
updates two columns of it, which is O(U).
"""

import math
import time
from random import Random

import numpy as np

from dastarkhan.config import SolverConfig
from dastarkhan.model.instance import Instance
from dastarkhan.model.units import IntArray, UnitProblem, contract
from dastarkhan.solvers.base import SolverResult, make_result
from dastarkhan.solvers.baselines import greedy_assignment

Move = tuple[int, int, int, int]  # (unit, its new table, other unit or -1, delta)
CLOCK_EVERY = 4096


class Seating:
    """A feasible assignment with O(1) move evaluation.

    gains and clashes are stored [table, unit], so moving one unit changes two contiguous rows.
    The rows are updated with numpy; single cells are read through memoryviews, which are much
    faster than numpy for scalars.
    """

    def __init__(self, p: UnitProblem, assign: IntArray) -> None:
        self.n_units, self.n_tables = p.n_units, p.n_tables
        self.table: list[int] = assign.tolist()
        self.size: list[int] = p.size.tolist()
        self.free: list[int] = (p.capacity - np.bincount(assign, p.size, p.n_tables)).tolist()
        self.allowed: list[list[bool]] = p.allowed.tolist()
        self.weight_rows = p.weight
        self.enemy_rows = p.conflict.astype(np.int64)
        self.gain_rows = np.ascontiguousarray(p.gains(assign).T)
        members = np.zeros((p.n_tables, p.n_units), dtype=np.int64)
        members[assign, np.arange(p.n_units)] = 1
        self.clash_rows = members @ self.enemy_rows
        self.has_conflicts = bool(p.conflict.any())
        self.weight = memoryview(self.weight_rows)
        self.enemy = memoryview(self.enemy_rows)
        self.gains = memoryview(self.gain_rows)
        self.clashes = memoryview(self.clash_rows)

    def propose(self, rng: Random) -> Move | None:
        """A random feasible move, or None if the sampled one is not feasible."""
        u = int(rng.random() * self.n_units)
        a = self.table[u]
        if rng.random() < 0.5:
            b = int(rng.random() * self.n_tables)
            if b == a or self.free[b] < self.size[u]:
                return None
            if not self.allowed[u][b] or self.clashes[b, u]:
                return None
            return u, b, -1, self.gains[b, u] - self.gains[a, u]
        v = int(rng.random() * self.n_units)
        b = self.table[v]
        if a == b:
            return None
        extra = self.size[u] - self.size[v]
        if self.free[b] < extra or self.free[a] < -extra:
            return None
        if not (self.allowed[u][b] and self.allowed[v][a]):
            return None
        mutual = self.enemy[u, v]  # they trade places, so they never meet
        if self.clashes[b, u] != mutual or self.clashes[a, v] != mutual:
            return None
        g = self.gains
        delta = g[b, u] - g[a, u] + g[a, v] - g[b, v] - 2 * self.weight[u, v]
        return u, b, v, delta

    def apply(self, move: Move) -> None:
        u, b, v, _ = move
        a = self.table[u]
        self._shift(u, a, b)
        if v >= 0:
            self._shift(v, b, a)

    def _shift(self, u: int, a: int, b: int) -> None:
        self.table[u] = b
        self.free[a] += self.size[u]
        self.free[b] -= self.size[u]
        self.gain_rows[a] -= self.weight_rows[u]
        self.gain_rows[b] += self.weight_rows[u]
        if self.has_conflicts:
            self.clash_rows[a] -= self.enemy_rows[u]
            self.clash_rows[b] += self.enemy_rows[u]


def start_temperature(seating: Seating, rng: Random, acceptance: float, samples: int) -> float:
    """Temperature at which the average worsening move is accepted with the given probability."""
    losses = []
    for _ in range(samples):
        move = seating.propose(rng)
        if move is not None and move[3] < 0:
            losses.append(-move[3])
    if not losses:
        return 1.0
    low, high = 1e-6, 1e9
    for _ in range(100):  # bisection: acceptance grows with temperature
        middle = math.sqrt(low * high)
        if sum(math.exp(-loss / middle) for loss in losses) / len(losses) < acceptance:
            low = middle
        else:
            high = middle
    return high


class SASolver:
    name = "sa"

    def __init__(self, config: SolverConfig) -> None:
        self.config = config.sa
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        p, rng = contract(instance), Random(seed)
        start = greedy_assignment(p, rng, self.attempts)
        if start is None:
            return make_result(self.name, instance, None, started)
        first_feasible = time.perf_counter() - started

        seating = Seating(p, start)
        cfg = self.config
        t0 = start_temperature(seating, rng, cfg.start_acceptance, cfg.calibration_samples)
        steps = cfg.iterations_per_unit * p.n_units
        cooling = cfg.final_temperature_ratio ** (1 / steps)
        temperature, current, best = t0, 0, 0
        best_table = list(seating.table)
        done, accepted = 0, 0
        for done in range(1, steps + 1):
            if done % CLOCK_EVERY == 0 and time.perf_counter() - started > time_limit:
                break
            temperature *= cooling
            move = seating.propose(rng)
            if move is None:
                continue
            delta = move[3]
            if delta < 0 and rng.random() >= math.exp(delta / temperature):
                continue
            seating.apply(move)
            accepted += 1
            current += delta
            if current > best:
                best, best_table = current, list(seating.table)
        return make_result(
            self.name,
            instance,
            p.to_persons(best_table),
            started,
            first_feasible_s=first_feasible,
            info={
                "start_temperature": t0,
                "iterations": done,
                "accepted": accepted,
                "improvement_over_greedy": best / 1000,
                "stopped_by_time": done < steps,
            },
        )
