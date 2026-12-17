from itertools import product
from random import Random

import pytest

from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.model.bounds import combinatorial_bound
from dastarkhan.model.constraints import violations
from dastarkhan.model.metrics import isolated, same_group_pairs, satisfaction
from dastarkhan.model.units import contract
from dastarkhan.reopt import replan
from dastarkhan.solvers import make_solver
from dastarkhan.solvers.cpsat import FairSolver
from data.generator import make_event, make_guests
from tests.factories import CONFIG, conference, event, valid
from tests.unit.test_exact import SMALL, brute_force


def test_bound_is_never_below_the_optimum():
    for ins in SMALL:
        assert combinatorial_bound(contract(ins)) / 1000 >= brute_force(ins) - 1e-9
    for ins in valid(event, 0, 5, 40, capacity=8) + valid(conference, 0, 5, 40, capacity=8):
        best = make_solver("tabu", CONFIG.solver).solve(ins, 10, 1).objective
        assert combinatorial_bound(contract(ins)) / 1000 >= best


def test_fair_solver_equals_brute_force():
    cfg = CONFIG.solver.cpsat.model_copy(update={"sparsify_k": None})
    for ins in [i for i in SMALL if i.mode == "event"]:
        best = max(
            satisfaction(ins, s).min()
            for s in product(range(len(ins.tables)), repeat=len(ins.persons))
            if not violations(ins, s)
        )
        result = FairSolver(CONFIG.solver, cfg).solve(ins, 20, 1)
        assert result.info["solver_status"] == "OPTIMAL"
        assert satisfaction(ins, result.assignment).min() == pytest.approx(best, abs=1.01e-3)


def test_group_metrics_by_hand():
    ins = event(1, 6)
    groups = [p.group for p in ins.persons]
    together = (0,) * 6
    expected = sum(groups[i] == groups[j] for i in range(6) for j in range(i))
    assert same_group_pairs(ins, together) == expected
    assert isolated(ins, together) == 0
    apart = tuple(range(6))
    relatives = [g for g in groups if g != "other" and groups.count(g) > 1]
    assert isolated(ins, apart) == len(relatives)


@pytest.mark.parametrize("share", [0.0, 0.05, 0.2])
def test_replan_respects_the_budget(share):
    data = make_event(100, 1)
    before, _ = event_instance(data.people, data.tables, data.rules, CONFIG.event)
    seat = make_solver("sa", CONFIG.solver).solve(before, 20, 1).assignment
    old = {p.id: before.tables[t].id for p, t in zip(before.persons, seat, strict=True)}
    stay = data.people[:10] + data.people[18:]
    ids = {g.guest_id for g in stay}
    rules = [r for r in data.rules if {r.a, r.b} <= ids]
    after, _ = event_instance(
        (*stay, *make_guests(5, Random(1), "L")), data.tables, rules, CONFIG.event
    )
    plan = replan(after, old, round(share * 100))
    assert plan.violations == ()
    assert plan.placed == 5
    changed = [p.id for p, t in zip(after.persons, plan.assignment, strict=True)
               if p.id in old and old[p.id] != after.tables[t].id]  # fmt: skip
    assert plan.moved == len(changed) <= share * 100
