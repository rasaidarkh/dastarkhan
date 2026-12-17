import pytest

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.csv_import import read_rows
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.schemas import AttendeeRow, GuestRow, TableRow
from dastarkhan.solvers import make_solver
from data.generator import make_conference, make_event, write_dataset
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


@pytest.mark.parametrize("make", [make_event, make_conference])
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
