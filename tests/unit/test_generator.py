import pytest

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.csv_import import read_rows
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.preferences import PRESETS
from dastarkhan.schemas import AttendeeRow, GuestRow, TableRow
from dastarkhan.solvers import make_solver
from data.generator import make_conference, make_event, make_invited, write_dataset
from tests.factories import CONFIG

INSTANCE = {
    "event": lambda d: event_instance(d.people, d.tables, d.rules, CONFIG.event)[0],
    "conference": lambda d: conference_instance(d.people, d.tables, d.rules, CONFIG.conference),
}
MAKE = {"event": make_event, "conference": make_conference}


@pytest.mark.parametrize("mode", ["event", "conference"])
@pytest.mark.parametrize("n", [12, 30, 60, 200])
def test_generated_data_is_consistent_and_solvable(mode, n):
    for seed in range(1, 6):
        ins = INSTANCE[mode](MAKE[mode](n, seed))
        assert len(ins.persons) == n
        assert ins.conflicts or n < 50
        for method in ("random", "manual_rule", "greedy"):
            assert make_solver(method, CONFIG.solver).solve(ins, 5, seed).violations == ()
            assert make_solver(method, CONFIG.solver).solve(ins, 5, seed).assignment is not None


@pytest.mark.parametrize("make", [make_event, make_conference, make_invited])
def test_seed_decides_everything(make):
    assert make(50, 1) == make(50, 1)
    assert make(50, 1) != make(50, 2)


@pytest.mark.parametrize(
    ("make", "schema"), [(make_event, GuestRow), (make_conference, AttendeeRow)]
)
def test_files_round_trip(make, schema, tmp_path):
    data = make(40, 3)
    write_dataset(tmp_path, data)
    assert tuple(read_rows(tmp_path / "people.csv", schema)) == data.people
    assert tuple(read_rows(tmp_path / "tables.csv", TableRow)) == data.tables


@pytest.mark.parametrize("preset", PRESETS)
def test_invited_list_is_consistent_and_solvable_with_every_preset(preset, tmp_path):
    for seed in range(1, 5):
        data = make_invited(60, seed)
        by_code = {g.guest_id: g for g in data.people}
        assert len(by_code) == len({g.name for g in data.people}) == 60
        for g in data.people:
            if g.spouse:
                other = by_code[g.spouse]
                assert (other.spouse, other.household_id) == (g.guest_id, g.household_id)
                assert other.gender != g.gender and "0-17" not in (g.age_group, other.age_group)
        children = sum(g.age_group == "0-17" for g in data.people)
        assert children <= sum(t.capacity for t in data.tables if t.kids)
        prefs = PRESETS[preset](CONFIG.event)
        ins, notes = event_instance(data.people, data.tables, data.rules, CONFIG.event, prefs)
        assert notes == []
        for method in ("random", "manual_rule", "greedy", "sa"):
            result = make_solver(method, CONFIG.solver).solve(ins, 5, seed)
            assert result.assignment is not None and result.violations == ()
    write_dataset(tmp_path, data)
    assert tuple(read_rows(tmp_path / "people.csv", GuestRow)) == data.people
    assert tuple(read_rows(tmp_path / "tables.csv", TableRow)) == data.tables
