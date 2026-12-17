"""Main benchmark: every method on every size, seed and scenario.

python -m experiments.run_bench full|prelim|repro
"""

import argparse
import csv
import logging
import shutil
import sys
import tempfile
from pathlib import Path

from dastarkhan.solvers import METHODS, make_solver
from experiments.common import (
    CONFIG,
    FINAL,
    ROOT,
    SCENARIOS,
    Row,
    Task,
    log_to_console,
    make_instance,
    result_row,
    run,
)

HEURISTICS = tuple(m for m in METHODS if m != "cpsat")
CPSAT_PARALLEL = 3  # three solvers with 8 workers each on 24 cores
SIZES = {"event": (30, 60, 100, 200, 500, 1000), "conference": (40, 100, 200, 400)}
PRELIM = {"event": (30, 60, 100), "conference": (40,)}
PRELIM_FILE = ROOT / "results" / "prelim" / "bench.csv"


def work(task: Task) -> Row:
    ins = make_instance(task["mode"], task["n"], task["seed"], task["scenario"])
    solver = make_solver(task["method"], CONFIG.solver)
    return result_row(ins, solver.solve(ins, task["time_limit"], task["seed"]))


def tasks(
    sizes: dict[str, tuple[int, ...]],
    seeds: range,
    methods: tuple[str, ...],
    time_limit: int,
    all_scenarios: bool,
) -> list[Task]:
    return [
        {"mode": mode, "scenario": s, "n": n, "seed": seed, "method": m, "time_limit": time_limit}
        for mode, ns in sizes.items()
        for n in ns
        for s in (SCENARIOS[mode] if all_scenarios else ("balanced",))
        for seed in seeds
        for m in methods
    ]


def benchmark(
    path: Path, sizes: dict[str, tuple[int, ...]], seeds: range, cpsat_s: int, full: bool
) -> None:
    """Heuristics run alone, so their runtimes are not disturbed. The exact solver runs last."""
    run(work, tasks(sizes, seeds, HEURISTICS, 120, full), path)
    run(work, tasks(sizes, seeds, ("cpsat",), cpsat_s, full), path, CPSAT_PARALLEL)


def repro() -> int:
    """Repeat part of the preliminary runs and compare them with the stored numbers.

    Only methods with a fixed number of steps are compared. The exact solver stops after a time
    limit, so its unproven answers depend on the machine.
    """
    folder = Path(tempfile.mkdtemp())
    fresh = folder / "bench.csv"
    run(work, tasks(PRELIM, range(1, 3), HEURISTICS, 120, False), fresh)
    key = ("mode", "scenario", "n", "seed", "method")

    def values(path: Path) -> dict[tuple[str, ...], str]:
        with path.open(encoding="utf-8", newline="") as file:
            return {tuple(r[k] for k in key): r["objective"] for r in csv.DictReader(file)}

    stored, new = values(PRELIM_FILE), values(fresh)
    shutil.rmtree(folder)
    wrong = [k for k, v in new.items() if stored.get(k) != v]
    logging.info("%d of %d stored objectives reproduced", len(new) - len(wrong), len(new))
    for k in wrong:
        logging.error("differs: %s stored=%s new=%s", k, stored.get(k), new[k])
    return 1 if wrong else 0


if __name__ == "__main__":
    log_to_console()
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=("full", "prelim", "repro"))
    what = parser.parse_args().what
    if what == "repro":
        sys.exit(repro())
    if what == "prelim":
        benchmark(PRELIM_FILE, PRELIM, range(1, 4), cpsat_s=15, full=False)
    else:
        benchmark(FINAL / "bench.csv", SIZES, range(1, 6), cpsat_s=60, full=True)
