"""The strongest correctness check: every possible seating is enumerated and compared."""

from itertools import product

import pytest

from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import Person, Table, build_instance
from dastarkhan.solvers import METHODS, make_solver
from dastarkhan.solvers.cpsat import CpSatSolver
from tests.factories import CONFIG, conference, event, valid


def brute_force(ins):
    seatings = product(range(len(ins.tables)), repeat=len(ins.persons))
    values = [objective(ins, s) for s in seatings if not violations(ins, s)]
    return max(values) / 1000 if values else None


SMALL = [
    ins
    for make in (event, conference)
    for n in (5, 6, 8)
    for ins in valid(make, 100 * n, 5, n, capacity=3)
]


@pytest.mark.parametrize("ins", SMALL, ids=lambda i: f"{i.mode}-{len(i.persons)}")
@pytest.mark.parametrize("extras", [True, False])
def test_cpsat_equals_brute_force(ins, extras):
    cfg = CONFIG.solver.cpsat.model_copy(
        update={
            "sparsify_k": None,
            "break_symmetry": extras,
            "use_hint": extras,
            "capacity_cuts": extras,
        }
    )
    result = CpSatSolver(CONFIG.solver, cfg).solve(ins, 30, seed=1)
    best = brute_force(ins)
    assert best is not None
    assert result.status == "optimal"
    assert result.objective == pytest.approx(best)
    assert result.best_bound == pytest.approx(best)
    assert result.violations == ()


@pytest.mark.parametrize("method", ["random", "manual_rule", "greedy", "sa", "tabu"])
def test_heuristics_never_beat_the_optimum(method):
    for ins in SMALL:
        result, best = make_solver(method, CONFIG.solver).solve(ins, 10, seed=1), brute_force(ins)
        if result.objective is not None:
            assert best is not None
            assert result.objective <= best + 1e-9
            assert result.violations == ()


@pytest.mark.parametrize("method", METHODS)
def test_impossible_instance_is_reported(method):
    """Three mutual enemies cannot be seated at two tables."""
    ins = build_instance(
        "event",
        [Person(x, "g") for x in "ABC"],
        [Table("T1", 3, 1), Table("T2", 3, 2)],
        conflicts=[(0, 1), (0, 2), (1, 2)],
    )
    result = make_solver(method, CONFIG.solver).solve(ins, 5, seed=1)
    assert result.assignment is None
    assert result.status == ("infeasible" if method == "cpsat" else "no_solution")
