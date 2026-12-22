"""Builds the progress report for the Endterm: report/progress_report.docx and .md.

It covers the five points the course asks for: the problem, the generated test cases, the model
and algorithms, the prototype with first results, and the responsibilities. The numbers come from
results/prelim/bench.csv.

python -m report.progress
"""

import logging

from dastarkhan.config import load_config
from experiments.common import ROOT, log_to_console
from experiments.facts import ways_to_split
from experiments.team import TEAM
from report.doc import Report
from slides.endterm import Prelim

TITLE = "Dastarkhan: progress report for the Endterm"
SUBTITLE = "Seating guests at large events with exact and heuristic optimization"
METHODS = {"cpsat": "Exact solver (CP-SAT)", "sa": "Simulated annealing", "tabu": "Tabu search",
           "manual_rule": "Manual rule", "greedy": "Greedy", "random": "Random"}  # fmt: skip


def problem(r: Report) -> None:
    power = (
        ways_to_split(300, 30)
        .removeprefix("10^")
        .translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))
    )
    r.heading("1. The problem and why it matters")
    r.text(f"""Organizers of tois, conferences and team events split hundreds of people into tables by
        hand, usually in a spreadsheet. Typical failures: a family is split, two people in conflict
        share a table, or all colleagues of one company sit together at a networking dinner. Our task:
        given people, tables with capacities and preferences between pairs of people, give every
        person one table so that no hard rule is broken and the total value of the people who share
        a table is as large as possible. Trying every plan is impossible: 300 guests can be split
        into 30 tables of ten in about 10{power} ways.""")


def data(r: Report, prelim: Prelim) -> None:
    sizes, seeds = prelim.sizes(), prelim.runs.seed.nunique()
    talks = sorted(prelim.runs[prelim.runs["mode"] == "conference"].n.unique())
    r.heading("2. Generated test cases")
    r.text(f"""We have no real guest list yet, so every test event comes from a generator
        (`data/generator.py`). It creates a toi or a conference from a size and a seed, so each test
        can be repeated. A toi has 10 seats per table, 10% spare seats, households of 1 to 5 people
        and seven family sides. About 35% of the guests name one to three wishes, and there are 3
        conflicts per 100 guests. None of these shares was measured at a real event; all of them are
        listed in `docs/DATA.md`. The first benchmark uses tois with
        {", ".join(str(n) for n in sizes[:-1])} and {sizes[-1]} guests and a conference with
        {talks[0]} people, {seeds} seeds each.""")


def model(r: Report) -> None:
    w = load_config().event
    r.heading("3. Model and algorithms")
    r.text(f"""**Model.** People who must sit together are merged into one unit. The variable x(u,t) is
        1 if unit u sits at table t, and z(u,v,t) is 1 if units u and v share table t. A pair at one
        table brings points: {w.same_kin:.0f} for the same family side, {w.same_age:.0f} for the same
        age group, {w.shared_language:.0f} for a common language and {w.sit_with:.0f} for a personal
        wish. We maximize the points of all pairs that share a table, plus a small bonus for elders
        near the head table. Hard rules: every unit has exactly one table, no table is overfilled,
        people in conflict never share a table, and fixed seats are kept. The weights are our own
        choice.""")
    r.text("""**Why this approach.** The task contains graph partitioning with capacities, which is
        NP-hard, so no exact method stays fast as the event grows. We therefore combine two kinds of
        methods. The exact solver CP-SAT from Google OR-Tools returns a plan and an upper bound;
        when they meet, the plan is proven to be the best. For larger events we use two fast methods
        that improve a plan step by step: simulated annealing, which sometimes accepts a worse plan
        to leave a dead end, and tabu search, which takes the best swap and forbids going back.
        A greedy method, a manual rule that imitates a careful organizer, and random seating are
        the baselines. The fast methods do not use CP-SAT. Its upper bound tells us how good their
        plans are.""")


def prototype(r: Report, prelim: Prelim) -> None:
    small, middle, large = prelim.sizes()
    limit = round(prelim(large, "cpsat", "time_limit"))
    if not prelim.proven(small) or prelim.proven(middle):
        raise ValueError("the text says: proven for the smallest size only")
    gaps = {n: 100 * prelim(n, "cpsat", "cpsat_gap") for n in (middle, large)}
    r.heading("4. Prototype and first results")
    r.text("""The prototype has a command line (`python -m dastarkhan solve` and `compare`) and an
        organizer page that shows the tables, the score and the broken rules (Figure 1). A checker
        that shares no code with the solvers scores every plan again.""")
    rows = [("Method", *(f"{n} guests" for n in prelim.sizes()), f"Seconds, {large} guests")]
    for method, label in METHODS.items():
        points = (f"{prelim(n, method, 'objective'):,.0f}" for n in prelim.sizes())
        rows.append((label, *points, f"{prelim(large, method, 'runtime_s'):.2f}"))
    r.table(f"Mean points of the plan for generated tois, 3 seeds. The exact solver stops after "
            f"{limit} seconds.", rows, (3.2, 1.4, 1.4, 1.4, 2.2), 1)  # fmt: skip
    r.text(f"""With {small} guests the exact solver proves the best plan in about
        {prelim(small, "cpsat", "runtime_s"):.0f} second. With {middle} guests it is not finished after
        {limit} seconds, and the gap to the upper bound is {gaps[middle]:.0f}%. With {large} guests the
        gap is {gaps[large]:.0f}%, and annealing finds a better plan in under a second. No plan of any
        method breaks a rule. On 30 small events with 5 to 8 people the exact solver finds the same
        result as trying every plan.""")
    r.text("""A first run of the full benchmark with up to 1,000 guests has also finished. Checking
        and interpreting it is work for the Final.""")
    r.figure(ROOT / "figures" / "demo_endterm.png",
             "Organizer page: a generated toi with 60 guests, seated by simulated annealing.", 9.0,
             "Seven tables with guests coloured by family side, objective 1093.3, no violations")  # fmt: skip


def roles(r: Report) -> None:
    team = sorted(TEAM, key=lambda m: m.speaker)
    r.heading("5. Responsibilities and work before the Final")
    rows = [("Member", "Student ID", "Responsible for", "Before the Final")]
    rows += [(m.name, m.id, m.area, m.final) for m in team]
    rows.append(("All four", "", "Report", "6 to 8 pages, with the contribution of each member"))
    r.table("Responsibilities of each team member.", rows, (2.5, 1.4, 4.0, 4.6), 99)
    r.text("""Three of these tasks answer weaknesses we already know. The weights were chosen by us and
        no organizer has checked them. The score does not reward equal tables, so a table can stay
        empty. In the guest form a guest must type the codes of other guests, which a real guest
        does not know.""")
    r.text("""**Tools.** The code, the tests, the slides and the draft of this report were prepared with
        the AI assistant Claude Code from our specification. Each member is responsible for one
        part and explains it.""")


def build() -> None:
    authors = ", ".join(f"{m.name} ({m.id})" for m in TEAM)
    report, prelim = Report(TITLE, SUBTITLE, authors), Prelim()
    problem(report)
    data(report, prelim)
    model(report)
    prototype(report, prelim)
    roles(report)
    target = report.save(ROOT / "report", "progress_report")
    logging.info("%s: %d figures, %d tables", target.name, report.figures, report.tables)


if __name__ == "__main__":
    log_to_console()
    build()
