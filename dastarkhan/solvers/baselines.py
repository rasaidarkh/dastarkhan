"""Random seating, the manual rule a human would follow, and greedy construction."""

import time
from random import Random

import numpy as np

from dastarkhan.config import SolverConfig
from dastarkhan.model.instance import Instance
from dastarkhan.model.units import IntArray, UnitProblem, contract
from dastarkhan.solvers.base import Chooser, SolverResult, construct, make_result


class RandomSolver:
    """Random order, random feasible table. Not exactly uniform over all seatings."""

    name = "random"

    def __init__(self, config: SolverConfig) -> None:
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        p, rng = contract(instance), Random(seed)
        order = list(range(p.n_units))
        rng.shuffle(order)

        def any_table(_u: int, options: list[int], _free: IntArray) -> int:
            return rng.choice(options)

        assign = construct(p, order, lambda: any_table, rng, self.attempts)
        return make_result(
            self.name, instance, None if assign is None else p.to_persons(assign), started
        )


class ManualRuleSolver:
    """What a careful human would do without a computer.

    Event: elders to the most prestigious tables, then kin group after kin group into the next
    free seats. Conference: go through the list organization by organization and deal people to
    the emptiest table, which spreads colleagues out.
    """

    name = "manual_rule"

    def __init__(self, config: SolverConfig) -> None:
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        p = contract(instance)
        prestige = [t.prestige for t in instance.tables]

        def human_order(u: int) -> tuple[bool, str, int]:
            members = [instance.persons[i] for i in p.units[u]]
            return (not any(m.elder for m in members), members[0].group, u)

        def first_free(_u: int, options: list[int], _free: IntArray) -> int:
            return min(options, key=lambda t: (prestige[t], t))

        def emptiest(_u: int, options: list[int], free: IntArray) -> int:
            return max(options, key=lambda t: (int(free[t]), -t))

        rule = first_free if instance.mode == "event" else emptiest
        order = sorted(range(p.n_units), key=human_order)
        assign = construct(p, order, lambda: rule, Random(seed), self.attempts)
        return make_result(
            self.name, instance, None if assign is None else p.to_persons(assign), started
        )


def greedy_assignment(p: UnitProblem, rng: Random, attempts: int) -> IntArray | None:
    """Best-connected unit first, each to the table with the highest marginal gain.

    Ties go to the table with more free seats, then to the lower index. Cost: O(U * (U + T)).
    """

    def new_chooser() -> Chooser:
        gains = p.bonus.copy()

        def best_table(u: int, options: list[int], free: IntArray) -> int:
            t = max(options, key=lambda t: (int(gains[u, t]), int(free[t]), -t))
            gains[:, t] += p.weight[:, u]
            return t

        return best_table

    degree = p.weight.sum(axis=1)
    order = np.argsort(-degree, kind="stable").tolist()
    return construct(p, order, new_chooser, rng, attempts)


class GreedySolver:
    name = "greedy"

    def __init__(self, config: SolverConfig) -> None:
        self.attempts = config.construction_attempts

    def solve(self, instance: Instance, time_limit: float, seed: int) -> SolverResult:
        started = time.perf_counter()
        p = contract(instance)
        assign = greedy_assignment(p, Random(seed), self.attempts)
        return make_result(
            self.name, instance, None if assign is None else p.to_persons(assign), started
        )
