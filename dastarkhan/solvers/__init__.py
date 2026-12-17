"""All solvers by name."""

from dastarkhan.config import SolverConfig
from dastarkhan.solvers.base import Solver, SolverResult
from dastarkhan.solvers.baselines import GreedySolver, ManualRuleSolver, RandomSolver
from dastarkhan.solvers.cpsat import CpSatSolver
from dastarkhan.solvers.sa import SASolver
from dastarkhan.solvers.tabu import TabuSolver

METHODS = ("random", "manual_rule", "greedy", "sa", "tabu", "cpsat")


def make_solver(name: str, config: SolverConfig) -> Solver:
    solvers: dict[str, type] = {
        "random": RandomSolver,
        "manual_rule": ManualRuleSolver,
        "greedy": GreedySolver,
        "sa": SASolver,
        "tabu": TabuSolver,
        "cpsat": CpSatSolver,
    }
    if name not in solvers:
        raise ValueError(f"unknown method '{name}'; allowed values: {', '.join(METHODS)}")
    solver: Solver = solvers[name](config)
    return solver


__all__ = ["METHODS", "Solver", "SolverResult", "make_solver"]
