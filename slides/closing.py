"""Demo cue, team slide and appendix."""

from experiments.common import ROOT
from experiments.facts import (
    OPTION_ORDER,
    Summary,
    option_gap,
    read,
    runs_without_plan,
    sparsification_table,
)
from experiments.team import TEAM
from slides.deck import GREY, Deck, best_cells, ornament, part_of, picture, place, table, text

METHODS = {"cpsat": "Exact", "sa": "Annealing", "tabu": "Tabu", "manual_rule": "Manual rule",
           "greedy": "Greedy"}  # fmt: skip

MODEL_ROWS = [
    ("Part", "Formula", "Meaning"),
    ("Objective", "max  Σ w(u,v) z(u,v,t) + Σ b(u,t) x(u,t)", "pair values and seat bonuses"),
    ("One table", "Σₜ x(u,t) = 1", "every household sits exactly once"),
    ("Capacity", "Σᵤ s(u) x(u,t) ≤ c(t)", "s = people in the household"),
    ("Conflict", "x(u,t) + x(v,t) ≤ 1", "for every table t"),
    ("Link, w > 0", "z(u,v,t) ≤ x(u,t),  z(u,v,t) ≤ x(v,t)", "no value without sharing"),
    ("Link, w < 0", "z(u,v,t) ≥ x(u,t) + x(v,t) − 1", "a penalty cannot be avoided"),
    ("Added cut", "Σᵥ s(v) z(u,v,t) ≤ (c(t) − s(u)) x(u,t)", "neighbours fit into free seats"),
]
GENERATOR_ROWS = [
    ("", "Toi", "Conference"),
    ("Seats per table", "10", "8"),
    ("Spare seats", "10%", "10%"),
    ("Groups", "households of 1 to 5 people", "one organization per 6 people"),
    (
        "What connects people",
        "7 family sides, the largest 28%",
        "1 to 5 of 20 topics per person",
    ),
    (
        "Extra",
        "35% of guests name 1 to 3 wishes",
        "20% of tables have a fixed speaker or moderator",
    ),
    ("Conflicts per 100 people", "3", "1"),
]


def demo(deck: Deck, _: Summary) -> None:
    s = deck.slide(
        "Now live: one guest list, three sets of rules",
        "Now live: one guest list with sixty guests, and three sets of rules.",
    )
    figures = ROOT / "figures"
    shot = part_of(figures / "guest_list_page.png", (370, 270, 1390, 1010))
    alt = "Guests tab of the organizer page: the guest list with names, spouses and age groups"
    picture(s, shot, alt, 0.7, 1.55, 5.9, frame=True)
    shot = part_of(figures / "seating_names.png", (370, 270, 1390, 1010))
    alt = "Seating tab: objective, no violations, and the tables coloured by family side"
    picture(s, shot, alt, 6.75, 1.55, 5.9, frame=True)
    text(s, 0.7, 6.0, 5.9, 0.3, "1. The organizer keeps the guest list and chooses the rules", 14,
         color=GREY)  # fmt: skip
    text(s, 6.75, 6.0, 5.9, 0.3, "2. The plan, how the rules were kept, where the points come from",
         14, color=GREY)  # fmt: skip


def team(deck: Deck, _: Summary) -> None:
    s = deck.slide(
        "Thank you! Questions?",
        """Each of us is responsible for one part and answers questions about it. The code was written
with the AI assistant Claude Code under our direction. Thank you. We are happy to answer.""",
        number=False,
    )
    place(s.shapes.title, 0.7, 0.9, 11.9, 0.9)
    rows = [("Name", "ID", "Responsible for"), *((m.name, m.id, m.area) for m in TEAM)]
    table(s, 0.7, 2.0, (3.6, 2.0, 5.6), rows, size=18, height=0.66)
    ornament(s, 6.66)


def _appendix(deck: Deck, title: str, notes: str) -> object:
    return deck.slide(title, f"Backup slide for questions. {notes}")


def formulation(deck: Deck, _: Summary) -> None:
    s = _appendix(deck, "A1. The full model", "Files: docs/problem.md, solvers/cpsat.py.")
    table(s, 0.7, 1.5, (1.9, 5.8, 4.2), MODEL_ROWS, size=16, height=0.58)
    text(s, 0.7, 6.35, 10.2, 0.4, "Households are merged into one unit u. All variables are 0 or 1.",
         14, color=GREY)  # fmt: skip


def all_results(deck: Deck, facts: Summary) -> None:
    s = _appendix(
        deck,
        "A2. All results for the toi",
        "Share of the best known plan. Files: results/final/summary.csv, tests.csv.",
    )
    tests = read("tests")
    tests = tests[tests["mode"] == "event"].set_index(["n", "comparison"])
    order = ("cpsat", "sa", "tabu", "manual_rule", "greedy")
    rows = [("Guests", *(METHODS[m] for m in order), "p, tabu", "p, exact")]
    for n in facts.sizes("event"):
        cells = []
        for m in order:
            mean, sd = (100 * facts("event", n, m, f"share_of_best_{k}") for k in ("mean", "std"))
            cells.append("no plan" if mean != mean else f"{mean:.1f} ± {sd:.1f}")
        for rival in ("tabu", "cpsat"):
            key = (n, f"sa - {rival}")
            cells.append(f"{tests.loc[key, 'p_holm']:.3f}" if key in tests.index else "–")
        rows.append((str(n), *cells))
    best = best_cells(rows, range(1, len(rows)), range(1, 1 + len(order)))
    table(s, 0.7, 1.5, (1.1, 1.7, 1.7, 1.6, 1.75, 1.75, 1.1, 1.2), rows, size=15, height=0.58,
          numbers_from=1, bold=best)  # fmt: skip
    notes = [
        "% of the best known plan, mean ± sd, 15 runs (5 seeds, 3 weight sets). Bold = best mean.",
        "p: annealing against tabu and against exact, paired Wilcoxon test with Holm correction.",
        f"Exact, 1000 guests: {runs_without_plan()} runs returned no plan, the mean covers the others.",
    ]
    text(s, 0.7, 5.8, 10.8, 1.0, notes, 14, color=GREY)


def sparsification(deck: Deck, _: Summary) -> None:
    s = _appendix(
        deck,
        "A3. Keeping only the strongest pairs",
        "Files: results/final/sparsification.csv, sparsification_exact.csv.",
    )
    share, exact = sparsification_table(), read("sparsification_exact").groupby("k")
    rows = [("Strongest pairs kept per guest", "10", "20", "50", "all")]
    ks = ["10", "20", "50", "all"]
    rows.append(("Weight kept, 200 guests", *(f"{share.loc[(200, k), 'kept']:.0f}%" for k in ks)))
    for n in (200, 1000):
        values = (f"{share.loc[(n, k), 'share']:.1f}%" for k in ks)
        rows.append((f"Annealing, {n} guests, % of all pairs", *values))
    score, size = exact.objective.mean(), exact.variables.mean()
    rows.append(("Exact solver, 200 guests, points", *(f"{score[k]:,.0f}" for k in ks)))
    rows.append(("Variables in the exact model", *(f"{size[k]:,.0f}" for k in ks)))
    best = best_cells(rows, (2, 3, 4), range(1, 5))
    table(s, 0.7, 1.5, (5.5, 1.6, 1.6, 1.6, 1.6), rows, size=17, height=0.62, numbers_from=1,
          bold=best)  # fmt: skip
    text(s, 0.7, 5.5, 11.9, 0.5,
         "Fewer pairs help the exact solver, but annealing is better with all of them.", 20)  # fmt: skip
    text(s, 0.7, 6.35, 10.2, 0.4, "Bold = best. Every plan is scored with all pairs. 60 s limit, 3 to 5 events.",
         14, color=GREY)  # fmt: skip


def options(deck: Deck, _: Summary) -> None:
    s = _appendix(
        deck,
        "A4. What helped the exact solver",
        "Gap = (bound - plan) / plan. File: results/final/cpsat_options.csv.",
    )
    d = read("cpsat_options")
    names = {"none": "Plain", "hint": "+ hint", "symmetry": "+ symmetry", "cuts": "+ cuts",
             "chosen": "Hint, cuts", "all": "All three"}  # fmt: skip
    rows = [("Case", *(names[k] for k in OPTION_ORDER))]
    for mode, n, label in (("conference", 20, "Conference"), ("event", 30, "Toi")):
        time = d[(d["mode"] == mode) & (d.n == n)].groupby("options").runtime_s.mean()
        cells = (f"{time[k]:.1f} s" for k in OPTION_ORDER)
        rows.append((f"{label}, {n} people: time to prove", *cells))
    for n in (100, 200):
        gap = option_gap("event", n)
        rows.append((f"Toi, {n} guests: gap after 60 s", *(f"{gap[k]:,.0f}%" for k in gap)))
    best = best_cells(rows, range(1, 5), range(1, 1 + len(names)), lowest=True)
    table(s, 0.7, 1.5, (4.5, 1.15, 1.15, 1.5, 1.15, 1.3, 1.15), rows, size=15, height=0.62,
          numbers_from=1, bold=best)  # fmt: skip
    notes = [
        "Hint: start from the greedy plan",
        "Symmetry: skip plans that only rename tables",
        "Cuts: the neighbours of a household must fit into the free seats (our extra rule)",
    ]
    text(s, 0.7, 4.95, 11.9, 1.4, notes, 18, bullets=True, gap=4)
    text(s, 0.7, 6.35, 10.2, 0.4, "Bold = best value of the row", 14, color=GREY)


def privacy(deck: Deck, _: Summary) -> None:
    s = _appendix(deck, "A5. Privacy of the guest form", "Files: api/server.py, docs/PRIVACY.md.")
    items = [
        "Asks for consent before anything is stored",
        "Never asks for names of companions",
        "Each guest has a personal signed link and can correct the answer with it",
        "Links expire 7 days after the event",
        "All answers are deleted 30 days after the event, or earlier if the organizer asks",
        "At most 30 requests per minute",
        "Runs on one computer: it is a prototype, not a public service",
    ]
    text(s, 0.7, 1.7, 11.5, 4.8, items, 20, bullets=True, gap=12)


def generator(deck: Deck, _: Summary) -> None:
    s = _appendix(
        deck,
        "A6. How we generated the data",
        "File: docs/DATA.md. None of the shares was measured at a real event.",
    )
    table(s, 0.7, 1.6, (3.0, 4.3, 4.6), GENERATOR_ROWS, size=17, height=0.66)


APPENDIX = (formulation, all_results, sparsification, options, privacy, generator)
