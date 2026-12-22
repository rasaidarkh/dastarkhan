"""All studies besides the main benchmark. Each writes one CSV to results/final/.

python -m experiments.studies            runs all of them
python -m experiments.studies fields     runs one
"""

import argparse
import math
from collections.abc import Callable
from random import Random

import numpy as np
from scipy.optimize import linear_sum_assignment

from dastarkhan.adapters.event_rsvp import event_problem, kept
from dastarkhan.model.constraints import objective, violations
from dastarkhan.model.instance import Instance, sparsify
from dastarkhan.model.weights import SCALE
from dastarkhan.preferences import acquaintance, classic, mixed_in_laws
from dastarkhan.reopt import replan
from dastarkhan.schemas import GuestRow
from dastarkhan.solvers import make_solver
from dastarkhan.solvers.cpsat import CpSatSolver, FairSolver
from data.generator import Dataset, make_guests, make_invited
from experiments.common import (
    CONFIG,
    FINAL,
    Row,
    Task,
    cpsat_config,
    log_to_console,
    make_data,
    make_instance,
    result_row,
    run,
    scaled_config,
    to_instance,
)

SEEDS = range(1, 6)
N = 200  # size of all studies that do not vary the size
PARALLEL = 3


def anneal(ins: Instance, seed: int) -> tuple[int, ...]:
    seat = make_solver("sa", CONFIG.solver).solve(ins, 120, seed).assignment
    if seat is None:
        raise RuntimeError("no feasible seating")
    return seat


def points(ins: Instance, seat: tuple[int, ...]) -> float:
    return objective(ins, seat) / SCALE


# --- exact solver ---------------------------------------------------------------------------


def exactness(task: Task) -> Row:
    """How long the exact solver needs to prove the optimum of small instances."""
    ins = make_instance(task["mode"], task["n"], task["seed"])
    exact = CpSatSolver(CONFIG.solver, cpsat_config(sparsify_k=None)).solve(ins, 60, task["seed"])
    heuristics = {
        f"{m}_objective": make_solver(m, CONFIG.solver).solve(ins, 60, task["seed"]).objective
        for m in ("sa", "tabu")
    }
    return result_row(ins, exact) | heuristics


OPTIONS = {
    "none": (),
    "hint": ("use_hint",),
    "symmetry": ("break_symmetry",),
    "cuts": ("capacity_cuts",),
    "chosen": ("use_hint", "capacity_cuts"),
    "all": ("use_hint", "break_symmetry", "capacity_cuts"),
}


def cpsat_options(task: Task) -> Row:
    """Effect of each improvement of the exact model."""
    ins = make_instance(task["mode"], task["n"], task["seed"])
    on = OPTIONS[task["options"]]
    switches = {name: name in on for name in OPTIONS["all"]}
    solver = CpSatSolver(CONFIG.solver, cpsat_config(sparsify_k=None, **switches))
    return result_row(ins, solver.solve(ins, 60, task["seed"]))


def time_limit(task: Task) -> Row:
    """Does the exact solver only need more time?"""
    ins = make_instance(task["mode"], task["n"], task["seed"])
    solver = CpSatSolver(CONFIG.solver, cpsat_config(sparsify_k=None))
    return result_row(ins, solver.solve(ins, task["limit_s"], task["seed"]))


def sparsification(task: Task) -> Row:
    """Solve with the k strongest pairs per person, score with all pairs."""
    ins = make_instance("event", task["n"], task["seed"])
    k, seed = task["k"], task["seed"]
    reduced, kept = (ins, 1.0) if k == "all" else sparsify(ins, k)
    return {"kept": kept, "objective": points(ins, anneal(reduced, seed))}


def sparsification_exact(task: Task) -> Row:
    """The same for the exact solver."""
    ins = make_instance("event", task["n"], task["seed"])
    k = None if task["k"] == "all" else task["k"]
    cfg = cpsat_config(sparsify_k=k, all_pairs_up_to=0)
    return result_row(ins, CpSatSolver(CONFIG.solver, cfg).solve(ins, 60, task["seed"]))


def fairness(task: Task) -> Row:
    """Best total versus best result for the least satisfied guest."""
    ins = make_instance("event", task["n"], task["seed"])
    solver = {"total": CpSatSolver, "fair": FairSolver}[task["goal"]]
    result = solver(CONFIG.solver, cpsat_config(sparsify_k=None)).solve(ins, 60, task["seed"])
    return result_row(ins, result)


def balance(task: Task) -> Row:
    """How evenly and how mixed the tables are. The objective does not ask for balance."""
    ins = make_instance(task["mode"], N, task["seed"])
    seat = make_solver(task["method"], CONFIG.solver).solve(ins, 120, task["seed"]).assignment
    if seat is None:
        raise RuntimeError("no feasible seating")
    people = np.bincount(seat, minlength=len(ins.tables))
    return {
        "tables": len(people),
        "empty": int((people == 0).sum()),
        "full": int((people == [t.capacity for t in ins.tables]).sum()),
        "smallest_used": int(people[people > 0].min()),
        "groups_per_table": len({(p.group, t) for p, t in zip(ins.persons, seat, strict=True)})
        / int((people > 0).sum()),
        "pairs_with_value": sum(w > 0 for _, _, w in ins.pairs) / math.comb(len(seat), 2),
    }


# --- value of the input ---------------------------------------------------------------------

FIELDS = {
    "household": ("same_kin", "same_age", "elder_prestige", "shared_language", "sit_with"),
    "+ kin group": ("same_age", "elder_prestige", "shared_language", "sit_with"),
    "+ age": ("shared_language", "sit_with"),
    "+ language": ("sit_with",),
    "+ wishes and conflicts": (),
}


def fields(task: Task) -> Row:
    """Plan with only some form fields, then score the plan with the complete truth."""
    data = make_data("event", N, task["seed"])
    truth = to_instance("event", data)
    unknown = FIELDS[task["fields"]]
    rules = () if "sit_with" in unknown else data.rules
    known = to_instance(
        "event",
        Dataset(data.people, data.tables, rules),
        scaled_config("event", dict.fromkeys(unknown, 0)),
    )
    seat = anneal(known, task["seed"])
    return {
        "objective": points(truth, seat),
        "conflicts_at_one_table": len(violations(truth, seat)),
        "conflicts_total": len(truth.conflicts),
    }


def response(task: Task) -> Row:
    """Part of the guests never answer. Households are known from the invitation list.

    organizer_knows_kin: the organizer fills in the kin group of the silent guests.
    """
    data = make_data("event", N, task["seed"])
    truth = to_instance("event", data)
    rng = Random(f"response-{task['seed']}")
    order = [g.guest_id for g in data.people if g.kin_group != "couple"]
    rng.shuffle(order)  # the same order for every rate, so a lower rate only adds silent guests
    silent = set(order[round(task["rate"] * len(order)) :])

    def seen(g: GuestRow) -> GuestRow:
        if g.guest_id not in silent:
            return g
        blank = {"language": None, "age_group": None, "sit_with": (), "avoid": ()}
        kin = {} if task["organizer_knows_kin"] else {"kin_group": "other"}
        return g.model_copy(update=blank | kin)

    known = Dataset(tuple(map(seen, data.people)), data.tables, data.rules)
    seat = anneal(to_instance("event", known), task["seed"])
    return {"objective": points(truth, seat), "violations": len(violations(truth, seat))}


def moved_people(a: tuple[int, ...], b: tuple[int, ...], n_tables: int) -> int:
    """People who change table, after matching the tables of both plans as well as possible."""
    overlap = np.zeros((n_tables, n_tables), dtype=np.int64)
    np.add.at(overlap, (np.array(a), np.array(b)), 1)
    rows, columns = linear_sum_assignment(-overlap)
    return len(a) - int(overlap[rows, columns].sum())


def sensitivity(task: Task) -> Row:
    """Change one weight by half and compare with the plan for the original weights.

    weight "none" repeats the search with another seed: that difference is pure search noise.
    """
    mode, seed, weight = task["mode"], task["seed"], task["weight"]
    data = make_data(mode, N, seed)
    base = to_instance(mode, data)
    before = anneal(base, seed)
    if weight == "none":
        after = anneal(base, seed + 1000)
    else:
        config = scaled_config(mode, {weight: task["factor"]})
        after = anneal(to_instance(mode, data, config), seed)
    return {
        "people_moved": moved_people(before, after, len(base.tables)),
        "objective_before": points(base, before),
        "objective_after": points(base, after),
    }


def replanning(task: Task) -> Row:
    """10% no-shows and 5% late guests; compare limited re-planning with a new plan."""
    seed = task["seed"]
    data = make_data("event", N, seed)
    before = to_instance("event", data)
    seat = anneal(before, seed)
    old = {p.id: before.tables[t].id for p, t in zip(before.persons, seat, strict=True)}
    rng = Random(f"replan-{seed}")
    homes = sorted({g.household_id or g.guest_id for g in data.people if g.kin_group != "couple"})
    rng.shuffle(homes)
    gone: set[str] = set()
    lost = 0
    for home in homes:
        if lost >= 0.10 * N:
            break
        gone.add(home)
        lost += sum(
            1 + (g.companions or 0) for g in data.people if (g.household_id or g.guest_id) == home
        )
    stay = [g for g in data.people if (g.household_id or g.guest_id) not in gone]
    late = make_guests(round(0.05 * N), rng, prefix="L")
    ids = {g.guest_id for g in stay}
    rules = tuple(r for r in data.rules if {r.a, r.b} <= ids)
    after = to_instance("event", Dataset((*stay, *late), data.tables, rules))
    row: Row = {"people": len(after.persons), "no_shows": lost}
    if task["budget"] == "new plan":
        seat = anneal(after, seed)
        broken = len(violations(after, seat))
        n_tables = len(after.tables)
        kept = [i for i, p in enumerate(after.persons) if p.id in old]
        table = {t.id: k for k, t in enumerate(after.tables)}
        a = tuple(table[old[after.persons[i].id]] for i in kept)
        moved = moved_people(a, tuple(seat[i] for i in kept), n_tables)
        return row | {"objective": points(after, seat), "moved": moved, "violations": broken}
    plan = replan(after, old, math.floor(task["budget"] * N))
    if plan is None:
        return row | {"objective": None, "moved": None, "violations": None}
    return row | {
        "objective": plan.objective,
        "moved": plan.moved,
        "violations": len(plan.violations),
    }


# --- rules of the organizer -----------------------------------------------------------------

RULE_SETS = {"classic": classic, "mixed_in_laws": mixed_in_laws, "acquaintance": acquaintance}
KEPT = {
    "spouses": "Husband and wife at one table",
    "households": "Households at one table",
    "in_laws_largest": "Largest group of kudalar at one table",
    "children_kids_table": "Children at a kids' table",
    "elders_near": "Guests of 56 and older at tables of rank 1 or 2",
    "honoured_near": "Honoured guests at tables of rank 1 or 2",
}


def rule_sets(task: Task) -> Row:
    """One guest list with names, three sets of the organizer's rules, every method."""
    data = make_invited(task["n"], task["seed"])
    prefs = RULE_SETS[task["rules"]](CONFIG.event)
    problem = event_problem(data.people, data.tables, data.rules, prefs)
    ins = problem.instance
    result = make_solver(task["method"], CONFIG.solver).solve(ins, 60, task["seed"])
    row = result_row(ins, result)
    row["penalty_pairs"] = len(ins.penalties)
    row["banned"] = len(ins.banned)
    found = {} if result.assignment is None else kept(problem, result.assignment, ["kudalar"])
    for column, label in KEPT.items():
        row[column], row[f"{column}_of"] = found.get(label, (None, None))
    return row


def rule_strength(task: Task) -> Row:
    """The organizer's slider: more points for elders near the head table, everything else classic.

    classic_value scores the new plan with the classic rules; classic_best is the plan made for
    the classic rules.
    """
    data = make_invited(N, task["seed"])
    base = classic(CONFIG.event)
    prefs = base.model_copy(update={"elders_near_head": task["strength"]})
    reference = event_problem(data.people, data.tables, data.rules, base).instance
    problem = event_problem(data.people, data.tables, data.rules, prefs)
    seat = anneal(problem.instance, task["seed"])
    near, elders = kept(problem, seat)[KEPT["elders_near"]]
    return {
        "elders": elders,
        "elders_near": near,
        "violations": len(violations(problem.instance, seat)),
        "classic_value": points(reference, seat),
        "classic_best": points(reference, anneal(reference, task["seed"])),
    }


# --- task lists -----------------------------------------------------------------------------

EVENT_WEIGHTS = ("same_kin", "same_age", "shared_language", "sit_with", "elder_prestige")
CONFERENCE_WEIGHTS = (
    "topic_overlap",
    "hire_match",
    "partner_match",
    "same_track",
    "same_org_penalty",
)
MODES = ("event", "conference")
STUDIES: dict[str, tuple[Callable[[Task], Row], list[Task]]] = {
    "fields": (fields, [{"fields": f, "seed": s} for f in FIELDS for s in SEEDS]),
    "response": (
        response,
        [
            {"rate": r, "organizer_knows_kin": k, "seed": s}
            for r in (0.7, 0.8, 0.9, 1.0)
            for k in (False, True)
            for s in SEEDS
        ],
    ),
    "sensitivity": (
        sensitivity,
        [
            {"mode": m, "weight": w, "factor": f, "seed": s}
            for m, names in (("event", EVENT_WEIGHTS), ("conference", CONFERENCE_WEIGHTS))
            for w, f in [("none", 1.0)] + [(w, f) for w in names for f in (0.5, 1.5)]
            for s in SEEDS
        ],
    ),
    "replanning": (
        replanning,
        [{"budget": b, "seed": s} for b in (0.0, 0.05, 0.10, 0.20, "new plan") for s in SEEDS],
    ),
    "sparsification": (
        sparsification,
        [
            {"n": n, "k": k, "seed": s}
            for n in (200, 1000)
            for k in (10, 20, 50, "all")
            for s in SEEDS
        ],
    ),
    "sparsification_exact": (
        sparsification_exact,
        [{"n": 200, "k": k, "seed": s} for k in (10, 20, 50, "all") for s in range(1, 4)],
    ),
    "balance": (
        balance,
        [
            {"mode": m, "method": method, "seed": s}
            for m in MODES
            for method in ("greedy", "manual_rule", "sa")
            for s in SEEDS
        ],
    ),
    "exactness": (
        exactness,
        [
            {"mode": m, "n": n, "seed": s}
            for m in MODES
            for n in (12, 16, 20, 24, 30, 40)
            for s in range(1, 4)
        ],
    ),
    "cpsat_options": (
        cpsat_options,
        [
            {"mode": m, "n": n, "options": o, "seed": s}
            for m, n in (("conference", 20), ("event", 30), ("event", 100), ("event", 200))
            for o in OPTIONS
            for s in range(1, 4)
        ],
    ),
    "time_limit": (
        time_limit,
        [
            {"mode": m, "n": 100, "limit_s": t, "seed": s}
            for m in MODES
            for t in (15, 60, 240)
            for s in (1, 2)
        ],
    ),
    "rule_sets": (
        rule_sets,
        [
            {"n": n, "rules": r, "method": m, "seed": s}
            for n in (60, 200)
            for r in RULE_SETS
            for m in ("random", "manual_rule", "greedy", "sa", "tabu", "cpsat")
            for s in SEEDS
        ],
    ),
    "rule_strength": (
        rule_strength,
        [{"strength": p, "seed": s} for p in (0, 1, 2, 3, 4, 6, 8, 10) for s in SEEDS],
    ),
    "fairness": (
        fairness,
        [
            {"n": n, "goal": g, "seed": s}
            for n in (30, 60)
            for g in ("total", "fair")
            for s in SEEDS
        ],
    ),
}

if __name__ == "__main__":
    log_to_console()
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", default=list(STUDIES), metavar="study")
    for name in parser.parse_args().names:
        work, tasks = STUDIES[name]
        run(work, tasks, FINAL / f"{name}.csv", PARALLEL)
