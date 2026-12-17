import pytest

from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import InstanceError, Person, Table, build_instance, sparsify


def small(**kw):
    people = [Person(x, "g") for x in "ABCD"]
    args = {"conflicts": [(0, 1)], "together": [(2, 3)], "fixed": [(0, 0)]} | kw
    return build_instance("event", people, [Table("T1", 3, 1), Table("T2", 3, 2)], **args)


@pytest.mark.parametrize(
    ("seat", "kinds"),
    [
        ((0, 1, 1, 1), []),
        ((0, 0, 1, 1), ["conflict"]),
        ((0, 1, 0, 1), ["must_together"]),
        ((1, 0, 0, 0), ["fixed"]),
        ((0, 0, 0, 0), ["capacity", "conflict"]),
        ((0, 1, 5, 5), ["assignment", "assignment"]),
        ((0, 1), ["assignment"]),
    ],
)
def test_every_violation_type_is_detected(seat, kinds):
    assert [v.split(":")[0] for v in violations(small(), seat)] == kinds


def test_objective_by_hand():
    ins = small(pairs=[(1, 0, 9), (2, 3, 5), (1, 2, 7)], penalties=[(1, 3, 2)],
                seat_bonus=[(0, 0, 4), (1, 0, 50)])  # fmt: skip
    assert objective(ins, (0, 1, 1, 1)) == 5 + 7 - 2 + 4


@pytest.mark.parametrize(
    ("kw", "message"),
    [
        ({"together": [(0, 1)]}, "together and apart"),
        ({"together": [(0, 2), (2, 1)], "conflicts": [(0, 1)]}, "together and apart"),
        ({"together": [(0, 1), (1, 2), (2, 3)], "conflicts": []}, "larger than any table"),
        ({"fixed": [(2, 0), (3, 1)]}, "several tables"),
    ],
)
def test_contradictions_are_rejected(kw, message):
    with pytest.raises(InstanceError, match=message):
        small(**kw)


def test_sparsify_keeps_heaviest_pairs():
    ins = small(pairs=[(0, 1, 1), (0, 2, 5), (1, 3, 4), (2, 3, 2)])
    reduced, kept = sparsify(ins, 1)
    assert [p[:2] for p in reduced.pairs] == [(0, 2), (1, 3)]
    assert kept == 9 / 12
    assert sparsify(ins, 3) == (ins, 1.0)
