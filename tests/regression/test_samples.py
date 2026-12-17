"""Optimal values of the committed samples, proven by CP-SAT. A change here must be intended."""

from pathlib import Path

import pytest

from dastarkhan.adapters.csv_import import load_instance
from dastarkhan.solvers import make_solver
from tests.factories import CONFIG

SAMPLES = Path(__file__).parents[2] / "data" / "samples"


@pytest.mark.parametrize(
    ("mode", "people", "optimum"), [("event", "guests", 131.0), ("conference", "people", 34.997)]
)
def test_known_optimum(mode, people, optimum):
    folder = SAMPLES / f"tiny_{mode}"
    files = (folder / f"{name}.csv" for name in (people, "tables", "rules"))
    ins, _ = load_instance(mode, *files, CONFIG)
    exact = make_solver("cpsat", CONFIG.solver).solve(ins, 30, 1)
    assert (exact.status, exact.objective) == ("optimal", optimum)
    for method in ("sa", "tabu"):
        assert make_solver(method, CONFIG.solver).solve(ins, 30, 1).objective == optimum
