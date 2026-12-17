"""Shared plumbing: scenarios, instances, result rows, and a resumable parallel runner."""

import csv
import logging
import platform
import subprocess
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache
from pathlib import Path
from typing import Any

import numpy
import ortools

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.config import Config, CpSatConfig, load_config
from dastarkhan.model.bounds import combinatorial_bound
from dastarkhan.model.instance import Instance
from dastarkhan.model.metrics import isolated, same_group_pairs, satisfaction
from dastarkhan.model.units import contract
from dastarkhan.model.weights import SCALE
from dastarkhan.solvers import SolverResult
from data.generator import Dataset, make_conference, make_event

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "results" / "final"
CONFIG = load_config()
SCENARIOS: dict[str, dict[str, dict[str, float]]] = {
    "event": {
        "balanced": {},
        "kinship_heavy": {"same_kin": 2},
        "age_heavy": {"same_age": 3, "elder_prestige": 3},
    },
    "conference": {
        "balanced": {},
        "networking_heavy": {"hire_match": 2, "partner_match": 2},
        "separation_strict": {"same_org_penalty": 3},
    },
}
Task = dict[str, Any]
Row = dict[str, Any]


def scaled_config(mode: str, factors: Mapping[str, float]) -> Config:
    """The default configuration with some weights of one mode multiplied."""
    weights = getattr(CONFIG, mode)
    changed = weights.model_copy(update={k: getattr(weights, k) * f for k, f in factors.items()})
    return CONFIG.model_copy(update={mode: changed})


def make_data(mode: str, n: int, seed: int) -> Dataset:
    return make_event(n, seed) if mode == "event" else make_conference(n, seed)


def to_instance(mode: str, data: Dataset, config: Config = CONFIG) -> Instance:
    if mode == "event":
        return event_instance(data.people, data.tables, data.rules, config.event)[0]
    return conference_instance(data.people, data.tables, data.rules, config.conference)


def make_instance(mode: str, n: int, seed: int, scenario: str = "balanced") -> Instance:
    config = scaled_config(mode, SCENARIOS[mode][scenario])
    return to_instance(mode, make_data(mode, n, seed), config)


def cpsat_config(**changes: Any) -> CpSatConfig:
    return CONFIG.solver.cpsat.model_copy(update=changes)


@cache
def environment() -> Row:
    cpu = platform.processor()
    if platform.system() == "Windows":
        query = ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]
        cpu = subprocess.run(query, capture_output=True, text=True, check=False).stdout.strip()
    return {
        "hardware": cpu,
        "python": platform.python_version(),
        "ortools": ortools.__version__,
        "numpy": numpy.__version__,
    }


def result_row(ins: Instance, r: SolverResult) -> Row:
    """Everything the analysis needs about one run."""
    quick_bound = combinatorial_bound(contract(ins)) / SCALE
    bound = quick_bound if r.best_bound is None else min(quick_bound, r.best_bound)
    row: Row = {
        "status": r.status,
        "objective": r.objective,
        # Empty without a plan: "0 violations" must always mean that a plan was checked.
        "violations": None if r.assignment is None else len(r.violations),
        "runtime_s": round(r.runtime_s, 4),
        "time_to_first_feasible_s": r.time_to_first_feasible_s,
        "cpsat_best_bound": r.best_bound,
        "cpsat_gap": r.gap,
        "upper_bound": bound,
        "units": len(ins.units),
        "tables": len(ins.tables),
        "pairs": len(ins.pairs),
    }
    row |= dict.fromkeys(("mean_satisfaction", "min_satisfaction", "same_group_pairs", "isolated"))
    if r.assignment is not None:
        share = satisfaction(ins, r.assignment)
        row |= {
            "mean_satisfaction": share.mean(),
            "min_satisfaction": share.min(),
            "same_group_pairs": same_group_pairs(ins, r.assignment),
            "isolated": isolated(ins, r.assignment),
        }
    names = ("workers", "sparsify_k", "weight_kept", "variables", "constraints", "build_s")
    row |= {k: r.info.get(k) for k in (*names, "model_objective", "model_bound", "solver_status")}
    row |= {k: r.info.get(k) for k in ("iterations", "start_temperature", "stopped_by_time")}
    return row | environment()


def run(work: Callable[[Task], Row], tasks: Iterable[Task], path: Path, parallel: int = 1) -> None:
    """Run every task that has no row yet and append its row, so an interrupted run can resume."""
    tasks = list(tasks)
    path.parent.mkdir(parents=True, exist_ok=True)
    done: set[tuple[str, ...]] = set()
    if path.exists():
        with path.open(encoding="utf-8", newline="") as file:
            done = {tuple(row[k] for k in tasks[0]) for row in csv.DictReader(file)}
    todo = [t for t in tasks if tuple("" if v is None else str(v) for v in t.values()) not in done]
    logging.info("%s: %d of %d runs to do", path.name, len(todo), len(tasks))
    if parallel == 1:
        for k, task in enumerate(todo, start=1):
            _append(path, task | work(task))
            logging.info("%s %d/%d %s", path.name, k, len(todo), task)
        return
    with ProcessPoolExecutor(parallel) as pool:
        futures = {pool.submit(work, task): task for task in todo}
        for k, future in enumerate(as_completed(futures), start=1):
            _append(path, futures[future] | future.result())
            logging.info("%s %d/%d %s", path.name, k, len(todo), futures[future])


def _append(path: Path, row: Row) -> None:
    """Add one row. All rows of a file must have the same columns in the same order."""
    columns = list(row)
    if path.exists():
        with path.open(encoding="utf-8", newline="") as file:
            header = next(csv.reader(file))
        if header != columns:
            raise ValueError(f"{path.name}: columns differ: {sorted(set(header) ^ set(columns))}")
    else:
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file, lineterminator="\n").writerow(columns)
    with path.open("a", encoding="utf-8", newline="") as file:
        csv.DictWriter(file, columns, lineterminator="\n").writerow(row)


def log_to_console() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
