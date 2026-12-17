from dataclasses import replace
from random import Random

import numpy as np
import pytest
from hypothesis import HealthCheck, assume, given, settings
from hypothesis import strategies as st

from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import InstanceError, build_instance
from dastarkhan.model.units import contract
from dastarkhan.solvers import METHODS, make_solver
from dastarkhan.solvers.baselines import greedy_assignment
from dastarkhan.solvers.cpsat import CpSatSolver, canonical, interchangeable_tables
from dastarkhan.solvers.sa import Seating
from tests.factories import CONFIG, conference, event, valid

FAST = CONFIG.solver.model_copy(
    update={
        "sa": CONFIG.solver.sa.model_copy(update={"iterations_per_unit": 200}),
        "tabu": CONFIG.solver.tabu.model_copy(update={"max_iterations": 100}),
        "cpsat": CONFIG.solver.cpsat.model_copy(update={"sparsify_k": None}),
    }
)
relaxed = settings(max_examples=40, deadline=None, suppress_health_check=list(HealthCheck))


@st.composite
def instances(draw, max_n=24):
    make = draw(st.sampled_from([event, conference]))
    try:
        return make(
            draw(st.integers(0, 10**6)), draw(st.integers(4, max_n)), draw(st.integers(3, 8))
        )
    except InstanceError:
        assume(False)


@relaxed
@given(instances(), st.sampled_from(METHODS), st.integers(0, 1000))
def test_output_is_feasible(ins, method, seed):
    result = make_solver(method, FAST).solve(ins, 5, seed)
    if result.assignment is not None:
        assert result.violations == ()
        assert result.objective == objective(ins, result.assignment) / 1000


@relaxed
@given(instances(), st.integers(0, 1000))
def test_incremental_bookkeeping_matches_recomputation(ins, seed):
    p, rng = contract(ins), Random(seed)
    start = greedy_assignment(p, rng, 50)
    assume(start is not None)
    seating, value = Seating(p, start), p.value(start)
    for _ in range(300):
        move = seating.propose(rng)
        if move is not None:
            seating.apply(move)
            value += move[3]
    assign = np.array(seating.table)
    assert value == p.value(assign) == objective(ins, p.to_persons(assign))
    assert (p.gains(assign) == seating.gain_rows.T).all()
    assert violations(ins, p.to_persons(assign)) == ()


@relaxed
@given(instances(), st.integers(0, 1000))
def test_renaming_equal_tables_keeps_the_objective(ins, seed):
    p = contract(ins)
    assign = greedy_assignment(p, Random(seed), 50)
    assume(assign is not None)
    renamed = canonical(assign, interchangeable_tables(p))
    assert p.value(renamed) == p.value(assign)


@relaxed
@given(instances(), st.randoms(use_true_random=False))
def test_objective_survives_relabelling(ins, rng):
    n = len(ins.persons)
    new = list(range(n))
    rng.shuffle(new)
    people = [None] * n
    for i, person in enumerate(ins.persons):
        people[new[i]] = person
    renamed = build_instance(
        ins.mode,
        people,
        ins.tables,
        pairs=[(new[i], new[j], w) for i, j, w in ins.pairs],
        penalties=[(new[i], new[j], c) for i, j, c in ins.penalties],
        seat_bonus=[(new[i], t, b) for i, t, b in ins.seat_bonus],
    )
    seat = [rng.randrange(len(ins.tables)) for _ in range(n)]
    moved = [0] * n
    for i, t in enumerate(seat):
        moved[new[i]] = t
    assert objective(ins, seat) == objective(renamed, moved)


@settings(max_examples=15, deadline=None, suppress_health_check=list(HealthCheck))
@given(instances(max_n=9), st.data())
def test_extra_conflict_never_helps(ins, data):
    a, b = data.draw(st.sampled_from([(u[0], v[0]) for u in ins.units for v in ins.units if u < v]))
    solver = CpSatSolver(FAST)
    before = solver.solve(ins, 20, 1)
    after = solver.solve(replace(ins, conflicts=ins.conflicts | {(min(a, b), max(a, b))}), 20, 1)
    if after.status == "optimal":
        assert before.status == "optimal"
        assert after.objective <= before.objective + 1e-9


@pytest.mark.parametrize("make", [event, conference])
def test_search_is_never_worse_than_random(make):
    for seed, ins in enumerate(valid(make, 0, 30, 40, capacity=8)):
        value = {
            m: make_solver(m, FAST).solve(ins, 10, seed).objective
            for m in ("random", "greedy", "sa", "tabu")
        }
        assert None not in value.values()
        assert value["greedy"] >= value["random"]
        assert value["sa"] >= value["greedy"]
        assert value["tabu"] >= value["greedy"]
