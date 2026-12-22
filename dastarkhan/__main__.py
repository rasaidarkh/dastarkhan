"""Command line: python -m dastarkhan solve|compare ..."""

import argparse
import csv
import sys
from pathlib import Path

from dastarkhan.adapters.csv_import import ImportProblems, load_instance
from dastarkhan.config import load_config
from dastarkhan.model.instance import Instance, InstanceError
from dastarkhan.preferences import load_preferences
from dastarkhan.solvers import METHODS, SolverResult, make_solver


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    config = load_config()
    try:
        prefs = load_preferences(args.preferences) if args.preferences else None
        if prefs is not None and args.mode != "event":
            raise InstanceError("--preferences is only available in event mode")
        ins, notes = load_instance(args.mode, args.people, args.tables, args.rules, config, prefs)
    except (ImportProblems, InstanceError, OSError, ValueError) as error:
        print(f"Input error:\n{error}", file=sys.stderr)
        return 2
    print(
        f"{len(ins.persons)} people in {len(ins.units)} units, {len(ins.tables)} tables, "
        f"{len(ins.pairs)} weighted pairs, {len(ins.conflicts)} conflicts"
    )
    for note in notes:
        print(f"note: {note}")
    methods = METHODS if args.command == "compare" else (args.method,)
    print(f"{'method':12} {'status':11} {'objective':>10} {'bound':>9} {'gap':>7} {'time':>8} viol")
    results = []
    for method in methods:
        result = make_solver(method, config.solver).solve(ins, args.time_limit, args.seed)
        results.append(result)
        print(_line(result))
    if args.command == "solve" and args.out and results[0].assignment is not None:
        _write(ins, results[0].assignment, args.out)
        print(f"seating written to {args.out}")
    return 0 if all(r.assignment is not None for r in results) else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dastarkhan")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("solve", "run one method"), ("compare", "run every method")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--mode", choices=("event", "conference"), required=True)
        command.add_argument("--people", type=Path, required=True, help="guests or attendees")
        command.add_argument("--tables", type=Path, required=True)
        command.add_argument("--rules", type=Path)
        command.add_argument("--preferences", type=Path, help="the organizer's rules (YAML)")
        command.add_argument("--time-limit", type=float, default=30.0, help="seconds per method")
        command.add_argument("--seed", type=int, default=1)
        if name == "solve":
            command.add_argument("--method", choices=METHODS, default="sa")
            command.add_argument("--out", type=Path, help="CSV file for the seating")
    return parser


def _line(r: SolverResult) -> str:
    value = "-" if r.objective is None else f"{r.objective:.2f}"
    bound = "-" if r.best_bound is None else f"{r.best_bound:.2f}"
    gap = "-" if r.gap is None else f"{r.gap:.1%}"
    count = len(r.violations)
    return (
        f"{r.method:12} {r.status:11} {value:>10} {bound:>9} {gap:>7} {r.runtime_s:7.2f}s {count}"
    )


def _write(ins: Instance, seat: tuple[int, ...], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["person_id", "table_id"])
        writer.writerows((p.id, ins.tables[t].id) for p, t in zip(ins.persons, seat, strict=True))


if __name__ == "__main__":
    sys.exit(main())
