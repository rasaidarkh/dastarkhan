"""The rule constructor: every kind of preference, and the classic set changes nothing."""

from itertools import combinations, product

import pytest

from dastarkhan.adapters.event_rsvp import (
    NEAR_HEAD,
    breakdown,
    event_instance,
    event_problem,
    kept,
)
from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import InstanceError
from dastarkhan.model.weights import PairScorer, event_pair_weight
from dastarkhan.preferences import (
    PRESETS,
    EventPreferences,
    PairRule,
    SideRule,
    classic,
    dump_preferences,
    load_preferences,
)
from dastarkhan.schemas import GuestRow, RuleRow, TableRow
from dastarkhan.solvers import METHODS, make_solver
from dastarkhan.solvers.cpsat import CpSatSolver
from data.generator import make_event
from tests.factories import CONFIG, event_with_rules, valid

W = CONFIG.event
TABLES = [
    TableRow(table_id="T1", capacity=4, prestige=1),
    TableRow(table_id="T2", capacity=4, prestige=2),
    TableRow(table_id="KIDS", capacity=3, prestige=3, kids=True),
]


def guest(guest_id, **kw):
    base = {"attending": "yes", "companions": 0, "language": None, "kin_group": "other"}
    return GuestRow(guest_id=guest_id, **(base | kw))


def value(a, b, **prefs):
    return PairScorer(EventPreferences(**prefs)).value(a, b) / 1000


def test_classic_preferences_repeat_the_fixed_weights():
    scorer = PairScorer(classic(W))
    for a, b in combinations(make_event(80, 4).people, 2):
        assert scorer.value(a, b) == event_pair_weight(a, b, W)
    data = make_event(40, 2)
    assert event_instance(data.people, data.tables, data.rules, W) == event_instance(
        data.people, data.tables, data.rules, W, classic(W)
    )


def test_sides_together_apart_and_across():
    k1, k2, o = (
        guest("A", kin_group="kudalar"),
        guest("B", kin_group="kudalar"),
        guest("C", kin_group="ozhurty"),
    )
    rules = (
        SideRule(a="kudalar", b="kudalar", effect="apart", points=2),
        SideRule(a="ozhurty", b="kudalar", effect="together", points=1.5),
    )
    assert value(k1, k2, sides=rules) == -2
    assert value(k1, o, sides=rules) == value(o, k1, sides=rules) == 1.5
    ins, _ = event_instance([k1, k2, o], TABLES, [], W, EventPreferences(sides=rules))
    assert ins.penalties == ((0, 1, 2000),)
    assert ins.pairs == ((0, 2, 1500), (1, 2, 1500))


def test_gender_wishes_and_refusals():
    m1, m2, f = (
        guest("A", gender="m", sit_with=("B",)),
        guest("B", gender="m", avoid=("C",)),
        guest("C", gender="f"),
    )
    assert value(m1, m2, gender="mixed", gender_points=1) == -1
    assert value(m1, m2, gender="together", gender_points=1) == 1
    assert value(m1, f, gender="mixed", gender_points=1) == 0
    assert value(m1, guest("X"), gender="mixed", gender_points=1) == 0  # gender unknown
    assert value(m1, m2, wishes=4) == 4
    assert value(m2, f, avoid=3) == -3
    _, notes = event_instance([m1, m2, f], TABLES, [], W, EventPreferences(avoid=3))
    assert notes == []  # the wish is applied, so there is nothing to confirm
    _, notes = event_instance([m1, m2, f], TABLES, [], W, EventPreferences())
    assert notes == ["B wants to avoid 'C': not confirmed, ignored"]


def test_households_can_be_a_preference():
    family = [guest("A", household_id="H"), guest("B", household_id="H"), guest("C")]
    always, _ = event_instance(family, TABLES, [], W, EventPreferences())
    assert always.units == ((0, 1), (2,))
    prefer = EventPreferences(households="prefer", household_points=5)
    ins, _ = event_instance(family, TABLES, [], W, prefer)
    assert ins.units == ((0,), (1,), (2,))
    assert ins.pairs == ((0, 1, 5000),)
    free, _ = event_instance(family, TABLES, [], W, EventPreferences(households="free"))
    assert (free.units, free.pairs) == (((0,), (1,), (2,)), ())


def test_spouses_by_code_or_by_name():
    people = [
        guest("A", name="Arman Omarov", spouse="Saule Omarova"),
        guest("B", name="Saule Omarova"),
        guest("C", spouse="NOBODY"),
    ]
    always = EventPreferences(households="free", spouses="always")
    ins, notes = event_instance(people, TABLES, [], W, always)
    assert ins.units == ((0, 1), (2,))
    assert notes == ["C: spouse 'NOBODY' is not on the list"]
    prefer = EventPreferences(spouses="prefer", spouse_points=6)
    ins, _ = event_instance(people, TABLES, [], W, prefer)
    assert (ins.units, ins.pairs) == (((0,), (1,), (2,)), ((0, 1, 6000),))


def test_wishes_and_rules_may_use_names():
    people = [guest("A", name="Arman", sit_with=("Saule",)), guest("B", name="Saule"), guest("C")]
    rules = [RuleRow(rule="conflict", a="Arman", b="C")]
    ins, notes = event_instance(people, TABLES, rules, W, EventPreferences(wishes=4))
    assert ins.pairs == ((0, 1, 4000),)
    assert ins.conflicts == {(0, 2)}
    assert notes == []


def children_and_parents():
    return [
        guest("P1", household_id="H", age_group="36-55"),
        guest("P2", household_id="H", age_group="36-55"),
        guest("K1", household_id="H", age_group="0-17"),
        guest("K2", household_id="H", age_group="0-17"),
        guest("K3", age_group="0-17"),
    ]


def test_children_follow_the_family_by_default():
    ins, _ = event_instance(children_and_parents(), TABLES, [], W, EventPreferences())
    assert ins.units == ((0, 1, 2, 3), (4,))
    assert ins.banned == ()


@pytest.mark.parametrize("method", METHODS)
def test_kids_table(method):
    prefs = EventPreferences(children="kids_table")
    ins, _ = event_instance(children_and_parents(), TABLES, [], W, prefs)
    assert ins.units == ((0, 1), (2, 3), (4,))  # brothers and sisters stay together
    assert (0, 2) in ins.banned and (2, 0) in ins.banned and (2, 2) not in ins.banned
    result = make_solver(method, CONFIG.solver).solve(ins, 5, 1)
    assert result.violations == ()
    assert [ins.tables[t].id for t in result.assignment[2:]] == ["KIDS"] * 3
    assert "KIDS" not in [ins.tables[t].id for t in result.assignment[:2]]
    assert "banned: P1 may not sit at table KIDS" in violations(ins, (2, 0, 2, 2, 2))


def test_kids_table_problems_are_explained():
    prefs, people = EventPreferences(children="kids_table"), children_and_parents()
    with pytest.raises(InstanceError, match="no table is marked as a kids' table"):
        event_instance(people, TABLES[:2], [], W, prefs)
    with pytest.raises(InstanceError, match="5 children do not fit into 3 seats"):
        event_instance(
            [*people, guest("K4", age_group="0-17"), guest("K5", age_group="0-17")],
            TABLES,
            [],
            W,
            prefs,
        )
    with pytest.raises(InstanceError, match="has no table where all of it may sit"):
        event_instance(people, TABLES, [RuleRow(rule="must_together", a="P1", b="K3")], W, prefs)
    free, _ = event_instance(people, TABLES, [], W, EventPreferences(children="free"))
    assert (free.units, free.banned) == (((0, 1), (2,), (3,), (4,)), ())


def test_kept_counts_what_the_plan_did_with_the_rules():
    guests = [
        guest("A", kin_group="kudalar", spouse="B", household_id="H", age_group="56+"),
        guest("B", kin_group="kudalar", spouse="A", household_id="H", honoured=True),
        guest("C", kin_group="kudalar"),
        guest("K", age_group="0-17"),
    ]
    apart = SideRule(a="kudalar", b="kudalar", effect="apart", points=1)
    problem = event_problem(guests, TABLES, [], EventPreferences(sides=(apart,)))
    seat = (0, 0, 1, 2)  # the couple at T1, C at T2, the child at the kids' table
    assert kept(problem, seat) == {
        "Husband and wife at one table": (1, 1),
        "Households at one table": (1, 1),
        "Largest group of kudalar at one table": (2, 3),
        "Children at a kids' table": (1, 1),
        "Guests of 56 and older at tables of rank 1 or 2": (1, 1),
        "Honoured guests at tables of rank 1 or 2": (1, 1),
    }
    # a side is reported on request too, and a side without guests is left out
    plain = event_problem(guests, TABLES, [], EventPreferences())
    assert "Largest group of kudalar at one table" not in kept(plain, seat)
    assert kept(plain, (0, 0, 0, 2), ["kudalar", "friends"])[
        "Largest group of kudalar at one table"
    ] == (3, 3)


def test_elders_and_honoured_guests_near_the_head_table():
    people = [
        guest("E", age_group="56+"),
        guest("H", honoured=True),
        guest("B", age_group="56+", honoured=True),
    ]
    prefs = EventPreferences(elders_near_head=2, honoured_near_head=3, children="kids_table")
    ins, _ = event_instance(people, TABLES, [], W, prefs)
    # the kids' table is not part of the scale: T2 is the last ordinary table and gives nothing
    assert ins.seat_bonus == ((0, 0, 2000), (1, 0, 3000), (2, 0, 5000))


def test_named_guests():
    people = [guest("A", name="Arman"), guest("B"), guest("C"), guest("D")]
    prefs = EventPreferences(
        pairs=(
            PairRule(a="Arman", b="B", effect="together"),
            PairRule(a="A", b="C", effect="apart"),
            PairRule(a="C", b="D", effect="together", points=2),
            PairRule(a="B", b="D", effect="apart", points=1),
        )
    )
    ins, _ = event_instance(people, TABLES, [], W, prefs)
    assert ins.units == ((0, 1), (2,), (3,))
    assert ins.conflicts == {(0, 2)}
    assert (ins.pairs, ins.penalties) == (((2, 3, 2000),), ((1, 3, 1000),))
    with pytest.raises(InstanceError, match="unknown guest 'Z'"):
        event_instance(
            people, TABLES, [], W, EventPreferences(pairs=(PairRule(a="A", b="Z", effect="apart"),))
        )


def test_breakdown_adds_up_to_the_objective():
    data = make_event(40, 3)
    for make in PRESETS.values():
        problem = event_problem(data.people, data.tables, data.rules, make(W))
        result = make_solver("greedy", CONFIG.solver).solve(problem.instance, 5, 1)
        parts = breakdown(problem, result.assignment)
        assert sum(parts.values()) == pytest.approx(result.objective)
    assert NEAR_HEAD in parts


@pytest.mark.parametrize("name", PRESETS)
def test_presets_survive_a_file(name, tmp_path):
    prefs = PRESETS[name](W)
    path = tmp_path / "preferences.yaml"
    path.write_text(dump_preferences(prefs), encoding="utf-8")
    assert load_preferences(path) == prefs == load_preferences(dump_preferences(prefs))
    assert load_preferences("") == EventPreferences()


def brute_force(ins):
    seatings = product(range(len(ins.tables)), repeat=len(ins.persons))
    values = [objective(ins, s) for s in seatings if not violations(ins, s)]
    return max(values) / 1000 if values else None


SMALL = [ins for n in (5, 6, 7) for ins in valid(event_with_rules, 300 * n, 5, n)]


@pytest.mark.parametrize("ins", SMALL, ids=lambda i: f"rules-{len(i.persons)}")
def test_exact_solver_equals_brute_force_with_any_rules(ins):
    best = brute_force(ins)
    cfg = CONFIG.solver.cpsat.model_copy(update={"sparsify_k": None})
    result = CpSatSolver(CONFIG.solver, cfg).solve(ins, 30, seed=1)
    if best is None:
        assert result.assignment is None
        return
    assert (result.status, result.violations) == ("optimal", ())
    assert result.objective == pytest.approx(best)
    for method in ("random", "manual_rule", "greedy", "sa", "tabu"):
        other = make_solver(method, CONFIG.solver).solve(ins, 10, seed=1)
        if other.objective is not None:
            assert other.objective <= best + 1e-9
            assert other.violations == ()
