"""Choice of the solver settings, on seeds 101-103 that no reported result uses.

python -m experiments.tuning               all methods
python -m experiments.tuning exact         only the exact solver

The setting with the best mean share of the best objective per instance is put into
config/default.yaml.
"""

import argparse
import logging
from itertools import product

import pandas as pd

from dastarkhan.solvers.cpsat import CpSatSolver
from dastarkhan.solvers.sa import SASolver
from dastarkhan.solvers.tabu import TabuSolver
from experiments.common import (
    CONFIG,
    FINAL,
    Row,
    Task,
    cpsat_config,
    log_to_console,
    make_instance,
    result_row,
    run,
)

SEEDS = (101, 102, 103)
SIZES = (("event", 100), ("event", 500), ("conference", 200))
EXACT_SIZES = (("event", 100), ("event", 200), ("conference", 40), ("conference", 100))
INSTANCE = ["mode", "n", "seed"]


def heuristic(task: Task) -> Row:
    ins = make_instance(task["mode"], task["n"], task["seed"])
    solver: SASolver | TabuSolver
    if task["method"] == "sa":
        change = {"iterations_per_unit": task["a"], "final_temperature_ratio": task["b"]}
        sa = CONFIG.solver.sa.model_copy(update=change)
        solver = SASolver(CONFIG.solver.model_copy(update={"sa": sa}))
    else:
        change = {"tenure": task["a"], "max_stagnation": task["b"]}
        tabu = CONFIG.solver.tabu.model_copy(update=change)
        solver = TabuSolver(CONFIG.solver.model_copy(update={"tabu": tabu}))
    result = solver.solve(ins, 120, task["seed"])
    return {"objective": result.objective, "runtime_s": result.runtime_s}


def exact(task: Task) -> Row:
    ins = make_instance(task["mode"], task["n"], task["seed"])
    switches = {k: task[k] for k in ("use_hint", "break_symmetry", "capacity_cuts")}
    solver = CpSatSolver(CONFIG.solver, cpsat_config(sparsify_k=None, **switches))
    return result_row(ins, solver.solve(ins, 60, task["seed"]))


def tune_heuristics() -> None:
    grid = [("sa", a, b) for a, b in product((4000, 20000), (0.001, 0.01, 0.05))]
    grid += [("tabu", a, b) for a, b in product((6, 12, 25), (600, 1500))]
    tasks = [
        {"method": method, "a": a, "b": b, "mode": mode, "n": n, "seed": seed}
        for method, a, b in grid
        for mode, n in SIZES
        for seed in SEEDS
    ]
    run(heuristic, tasks, FINAL / "tuning.csv", parallel=8)


def tune_exact() -> None:
    """Capacity cuts stay on: without them the gap is above 100% (study cpsat_options)."""
    tasks = [
        {"use_hint": h, "break_symmetry": s, "capacity_cuts": True, "mode": m, "n": n, "seed": seed}
        for h, s in product((False, True), repeat=2)
        for m, n in EXACT_SIZES
        for seed in SEEDS
    ]
    run(exact, tasks, FINAL / "tuning_exact.csv", parallel=3)


def ranking(name: str, settings: list[str]) -> pd.DataFrame:
    """Mean share of the best objective per instance, best setting first."""
    runs = pd.read_csv(FINAL / f"{name}.csv")
    group = [*settings[:1], *INSTANCE] if name == "tuning" else INSTANCE
    runs["share"] = runs.objective / runs.groupby(group).objective.transform("max")
    columns = ["share"] + (["cpsat_gap"] if "cpsat_gap" in runs else [])
    return runs.groupby(settings)[columns].mean().sort_values("share", ascending=False)


if __name__ == "__main__":
    log_to_console()
    parser = argparse.ArgumentParser()
    parser.add_argument("what", nargs="?", choices=("all", "exact"), default="all")
    if parser.parse_args().what == "all":
        tune_heuristics()
        logging.info("\n%s", ranking("tuning", ["method", "a", "b"]))
    tune_exact()
    logging.info("\n%s", ranking("tuning_exact", ["use_hint", "break_symmetry", "capacity_cuts"]))
