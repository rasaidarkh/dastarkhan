"""The CSV files are only useful if every row has the columns of the header."""

import csv
from pathlib import Path

import pytest

from dastarkhan.solvers import make_solver
from dastarkhan.solvers.base import make_result
from experiments.common import CONFIG, make_instance, result_row, run


def test_run_without_a_plan_has_the_same_columns_and_no_violation_count() -> None:
    ins = make_instance("event", 30, 1)
    solved = result_row(ins, make_solver("greedy", CONFIG.solver).solve(ins, 5, 1))
    failed = result_row(ins, make_result("cpsat", ins, None, 0.0))
    assert list(failed) == list(solved)
    assert solved["violations"] == 0
    assert failed["violations"] is None
    assert failed["status"] == "no_solution"


def test_runner_resumes_and_rejects_rows_with_other_columns(tmp_path: Path) -> None:
    path = tmp_path / "runs.csv"
    tasks = [{"seed": s} for s in range(3)]
    run(lambda t: {"value": t["seed"] * 2}, tasks[:1], path)
    run(lambda t: {"value": t["seed"] * 2}, tasks, path)
    with path.open(encoding="utf-8", newline="") as file:
        assert [r["value"] for r in csv.DictReader(file)] == ["0", "2", "4"]
    with pytest.raises(ValueError, match="columns differ"):
        run(lambda _: {"other": 1}, [{"seed": 9}], path)
