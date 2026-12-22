"""Slides with measured results. Every number comes from results/final/ through facts.py."""

from experiments.facts import (
    RULE_SETS,
    Summary,
    checked_plans,
    colleague_pairs,
    field_shares,
    largest_always_proven,
    option_gap,
    response_shares,
    rule_set_plans,
    rule_set_table,
    rule_strength_table,
)
from slides import charts
from slides.deck import GREEN, GREY, Deck, table, text

SIZE = 200  # the size used in the examples

HEURISTIC_ROWS = [
    ("Method", "What it does", "Cost of one step"),
    ("Greedy", "Best free table for each household", "O(U + T)"),
    ("Simulated annealing", "Random swap, sometimes accepts a worse plan", "O(1) to score"),
    ("Tabu search", "Best of all swaps, no way back for a while", "O(U² + UT)"),
]


def exact(deck: Deck, _: Summary) -> None:
    gap = option_gap("event", 100)
    toi, talk = largest_always_proven("event"), largest_always_proven("conference")
    s = deck.slide(
        "One extra rule helped the exact solver most",
        f"""The exact solver returns a plan and a ceiling that no plan can beat. The gap between
them shows how much could still be missing. [point at the first bar] With the plain model it is
{gap["none"]:.0f} percent. We added one rule: the neighbours of a guest must fit into the seats left
at the table. Now it is {gap["cuts"]:.0f} percent.
Files: dastarkhan/solvers/cpsat.py, results/final/cpsat_options.csv.""",
        technical=True,
    )
    charts.gap_by_option(s, (0.7, 1.5, 7.4, 5.0))
    content = [
        ("Our rule", {"bold": True, "color": GREEN, "gap": 4}),
        ("The neighbours of a guest must fit into the free seats of the table.", {"gap": 26}),
        ("Best plan proven every time", {"bold": True, "color": GREEN, "gap": 4}),
        f"Toi: up to {toi} guests",
        f"Conference: up to {talk} people",
    ]
    text(s, 8.5, 1.9, 4.1, 4.2, content, 20, gap=4)


def heuristics(deck: Deck, _: Summary) -> None:
    s = deck.slide(
        "Fast methods improve a plan step by step",
        """For large events we improve a plan step by step. Annealing tries a random swap and
sometimes accepts a worse plan, so it can leave a dead end. Tabu takes the best of all swaps and
forbids going back. [point at the numbers] A separate checker found no
broken rule. On small events the exact solver agrees with trying every plan.
Files: dastarkhan/solvers/sa.py, tabu.py, dastarkhan/model/constraints.py, tests/.""",
        technical=True,
    )
    table(s, 0.7, 1.6, (3.2, 6.1, 2.6), HEURISTIC_ROWS, size=18, height=0.6)
    text(s, 0.7, 4.1, 8.0, 0.3, "U = households, T = tables", 14, color=GREY)
    checks = [
        ("How we checked the program", {"bold": True, "bullets": False}),
        f"{checked_plans()} plans checked, no broken rule",
        "30 small events: the exact solver finds the same result as trying every plan",
        "40 of 40 saved results came out the same when we ran them again",
    ]
    text(s, 0.7, 4.75, 11.9, 2.0, checks, 20, bullets=True, gap=6)


def benchmark(deck: Deck, facts: Summary) -> None:
    annealing = facts("event", 1000, "sa", "runtime_s_mean")
    over_manual = facts.gain("event", SIZE, "sa", "manual_rule")
    gap = facts("event", 1000, "sa", "gap_to_bound_mean")
    s = deck.slide(
        "From 200 guests on, annealing is the best",
        f"""[left chart] One hundred percent is the best plan any method found. The exact solver wins up
to sixty guests. From one hundred on, annealing is as good or better. At two hundred it
beats a careful manual rule by {100 * over_manual:.0f} percent.
[right chart] The exact solver uses its full minute. Annealing needs {annealing:.0f} seconds for a
thousand guests, and at most {100 * gap:.0f} percent can be missing.
Files: results/final/summary.csv, experiments/stats.py.""",
    )
    charts.quality(s, facts, (0.7, 1.45, 6.7, 4.7))
    charts.seconds(s, facts, (7.6, 1.45, 5.0, 4.7))
    note = (
        f"With 1000 guests annealing takes {annealing:.0f} seconds and is on average at most "
        f"{100 * gap:.0f}% below the best possible plan."
    )
    text(s, 0.7, 6.3, 11.9, 0.5, note, 18)


def rule_sets(deck: Deck, _: Summary) -> None:
    t, small, slider = rule_set_table(SIZE), rule_set_table(60), rule_strength_table()
    classic, mixed, meet = RULE_SETS
    s = deck.slide(
        "New rules change the plan, annealing stays the best",
        f"""[left chart] We seated the same two hundred guests under three sets of rules. Annealing is
the best method every time. The manual rule seats family by family, so it loses when the rules
ask for mixing: it falls from {t.loc[classic, "manual_rule"]:.0f} percent to
{t.loc[meet, "manual_rule"]:.0f}. [right table] And the plans follow the rules. With the classic
set, {t.loc[classic, "in_laws_largest"]:.0f} in-laws share a table. With the mixed set it is
{t.loc[mixed, "in_laws_largest"]:.0f}. With the third set every child sits at a kids' table. No plan
breaks a rule.
Files: results/final/rule_sets.csv, rule_strength.csv, experiments/studies.py.""",
    )
    charts.rule_sets(s, (0.7, 1.45, 6.6, 4.6), SIZE)
    rows = [("Set of rules", "Largest group of in-laws at a table", "Children at a kids' table")]
    for rules, label in zip(
        RULE_SETS, ("Classic", "In-laws mixed", "Everybody meets"), strict=True
    ):
        kids = "with the family" if t.loc[rules, "children_kids_table"] < 100 else "all"
        rows.append(
            (label, f"{t.loc[rules, 'in_laws_largest']:.0f} of {t.loc[rules, 'in_laws']:.0f}", kids)
        )
    table(s, 7.6, 1.5, (1.9, 1.75, 1.35), rows, size=15, height=0.62, numbers_from=1)
    content = [
        f"{rule_set_plans()} plans with 60 and 200 guests, no broken rule",
        f"Exact solver, 60 guests: gap {small.loc[classic, 'cpsat_gap']:.0f}% with the classic set, "
        f"{small.loc[meet, 'cpsat_gap']:.0f}% with the third set",
        f"Elders at the front tables: {slider.near[2]:.0f}% with 2 points, "
        f"{slider.near[8]:.0f}% with 8 points",
    ]
    text(s, 7.6, 4.3, 5.0, 2.4, content, 16, bullets=True, gap=8)


def self_service(deck: Deck, _: Summary) -> None:
    shares, known, unknown = field_shares(), response_shares(True), response_shares(False)
    s = deck.slide(
        "The family side is the most important answer",
        f"""What do we need to ask the guests? [left chart] The household alone gives
{shares["household"]:.0f} percent of the quality, like random seating. With the family side it is
{shares["+ kin group"]:.0f}. [right chart] If thirty percent do not answer, we
lose {100 - unknown[0.7]:.0f} percent, but only {100 - known[0.7]:.0f} if the organizer fills in the
family side.
Files: results/final/fields.csv, response.csv.""",
    )
    charts.questions(s, (0.7, 1.5, 5.9, 4.6))
    charts.silent_guests(s, (6.8, 1.5, 5.8, 4.6))
    text(s, 0.7, 6.3, 11.0, 0.5, f"Toi with {SIZE} guests, average of 5 events", 14, color=GREY)


def conference(deck: Deck, facts: Summary) -> None:
    before, after = (
        facts("conference", SIZE, m, "mean_satisfaction_mean") for m in ("manual_rule", "sa")
    )
    pairs = [facts("conference", SIZE, m, "same_group_pairs_mean") for m in ("manual_rule", "sa")]
    total = round(colleague_pairs(SIZE), -1)
    s = deck.slide(
        "It works for conferences too",
        f"""The same engine seats a conference with two hundred people. The usual rule only spreads
colleagues. Then tablemates share little: {100 * before:.0f} percent of the best possible match. Our
plan reaches {100 * after:.0f}. It has a price: {pairs[1]:.0f} pairs of colleagues sit together
instead of {pairs[0]:.0f}, out of about {total:.0f}.
Files: results/final/summary.csv, mode conference, n 200.""",
    )
    charts.conference(s, facts, (0.7, 1.5, 7.5, 4.9))
    content = [
        ("The price", {"bold": True, "color": GREEN, "gap": 4}),
        (f"With 200 people, {pairs[1]:.0f} pairs of colleagues sit together. "
         f"With the usual rule it is {pairs[0]:.0f}.", {"gap": 14}),
        f"There are about {total:.0f} such pairs.",
    ]  # fmt: skip
    text(s, 8.6, 2.2, 4.0, 3.6, content, 20)


def limits(deck: Deck, _: Summary) -> None:
    s = deck.slide(
        "The program works, but we need real data",
        """What can we not promise yet? All our data is generated. The ready sets of rules are our
own choice, and no tamada has checked them. A rule with few points can lose against the others, so
the page shows how every rule was kept. Next, we want a real guest list and advice from a tamada.
Files: docs/DECISIONS.md, docs/DATA.md, docs/RULES.md.""",
    )
    problems = [
        "All our data is generated",
        "The ready sets of rules are our own choice",
        "A rule with few points can lose: the page shows how every rule was kept",
    ]
    steps = [
        "Try it with a real guest list",
        "Ask a tamada and elders about the ready sets",
        "Balance the number of guests per table",
    ]
    for x, head, items in ((0.7, "Problems", problems), (7.0, "Next steps", steps)):
        text(s, x, 1.8, 5.5, 0.5, head, 24, color=GREEN, bold=True)
        text(s, x, 2.5, 5.5, 3.6, items, 22, bullets=True, gap=14)


TALK = (exact, heuristics, benchmark, rule_sets, limits)
BACKUP = (self_service, conference)
