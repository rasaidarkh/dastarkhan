"""Builds the Endterm deck: problem, data, model, exact solver, fast methods, prototype, roles.

The numbers come from results/prelim/bench.csv and from one run of every method on the sample
event with 60 guests. The deck for the Final is built by slides.build and is not touched.

python -m slides.endterm
"""

import logging

import pandas as pd

from dastarkhan.adapters.csv_import import load_rows
from dastarkhan.config import load_config
from dastarkhan.solvers import METHODS, make_solver
from experiments.common import ROOT, log_to_console
from experiments.facts import Summary
from experiments.team import SPEAKERS, TEAM
from slides import closing, opening
from slides.build import clock, export_pdf, spoken, words
from slides.closing import GENERATOR_ROWS, MODEL_ROWS
from slides.deck import GREEN, GREY, Deck, picture, table, text
from slides.results import HEURISTIC_ROWS

FOLDER = ROOT / "slides"
DECK = FOLDER / "dastarkhan_endterm.pptx"
NOTES = FOLDER / "endterm_notes.md"
PARTS = "AAAABBBCCDD"  # the speaker of each spoken slide, names are in config/team.yaml
WORDS_PER_MINUTE = 121  # the pace of the talk for the Final
SAMPLE, DEMO_LIMIT, DEMO_SEED = ROOT / "data" / "main" / "event_60", 10, 1
LABELS = {"random": "Random", "manual_rule": "Manual rule", "greedy": "Greedy",
          "sa": "Simulated annealing", "tabu": "Tabu search", "cpsat": "Exact (CP-SAT)"}  # fmt: skip
NUMBERS = {30: "thirty", 60: "sixty", 100: "one hundred"}


class Prelim:
    """The preliminary benchmark: tois and one conference size, three seeds, six methods."""

    def __init__(self) -> None:
        self.runs = pd.read_csv(ROOT / "results" / "prelim" / "bench.csv")
        if (self.runs.violations != 0).any():
            raise ValueError("a preliminary plan breaks a rule")
        self.mean = self.runs.groupby(["mode", "n", "method"]).mean(numeric_only=True)

    def __call__(self, n: int, method: str, column: str, mode: str = "event") -> float:
        return float(self.mean.loc[(mode, n, method), column])

    def sizes(self, mode: str) -> list[int]:
        return sorted(self.runs[self.runs["mode"] == mode].n.unique())

    def proven(self, n: int) -> bool:
        exact = self.runs[(self.runs["mode"] == "event") & (self.runs.method == "cpsat")]
        return bool((exact[exact.n == n].status == "optimal").all())


def data(deck: Deck, prelim: Prelim) -> None:
    tois, talks = prelim.sizes("event"), prelim.sizes("conference")
    seeds = prelim.runs.seed.nunique()
    s = deck.slide(
        "We test on generated events",
        """We have no real guest list yet. So all test events come from a generator. It creates a toi or
a conference of any size from one number, the seed, so every test can be repeated. [point at the
table] A toi has ten seats per table and households of one to five people. None of these shares
was measured at a real event.
Files: data/generator.py, docs/DATA.md.""",
    )
    table(s, 0.7, 1.6, (3.0, 4.3, 4.6), GENERATOR_ROWS, size=17, height=0.66)
    sizes = f"{', '.join(str(n) for n in tois[:-1])} and {tois[-1]}"
    note = (
        f"The generator makes an event from a size and a seed. First tests: tois with {sizes} "
        f"guests and a conference with {talks[0]} people, {seeds} seeds each."
    )
    text(s, 0.7, 6.3, 10.6, 0.6, note, 16)


def formulas(deck: Deck, _: Prelim) -> None:
    s = deck.slide(
        "The model uses only 0/1 variables",
        """Here is the same model in formulas. x says that a household sits at a table. z says that two
households share it. [point at the first row] We maximize the points of all pairs that share a
table. Every household gets one table, no table is overfilled, and a conflict never shares a table.
The last row is our addition. It does not change the answer, but it helps the solver.
Files: docs/problem.md, dastarkhan/solvers/cpsat.py.""",
        technical=True,
    )
    meaning = "x(u,t) = 1 if household u sits at table t.   z(u,v,t) = 1 if u and v share table t."
    text(s, 0.7, 1.5, 11.9, 0.4, meaning, 18)
    table(s, 0.7, 2.05, (1.9, 5.8, 4.2), MODEL_ROWS, size=16, height=0.54)
    legend = (
        "w = points of a pair, b = seat bonus, s = people in the household, c = seats at the table"
    )
    text(s, 0.7, 6.5, 10.6, 0.35, legend, 14, color=GREY)


def exact(deck: Deck, prelim: Prelim) -> None:
    limit = round(prelim(60, "cpsat", "time_limit"))
    small, middle, large = prelim.sizes("event")
    if not prelim.proven(small) or prelim.proven(middle):
        raise ValueError("the slide says: proven for the smallest size only")
    seconds = prelim(small, "cpsat", "runtime_s")
    gaps = {n: 100 * prelim(n, "cpsat", "cpsat_gap") for n in (middle, large)}
    s = deck.slide(
        "CP-SAT solves this model exactly",
        f"""We give this model to CP-SAT, an open solver from Google. It returns a plan, and a ceiling
that no plan can beat. When they meet, the plan is proven to be the best. [point at the table] For
{NUMBERS[small]} guests this takes about {seconds:.0f} second. For {NUMBERS[middle]} guests it is not done
after {limit} seconds, and up to {gaps[middle]:.0f} percent can be missing. So we use it for small events,
and as a ceiling for the fast methods. The fast methods themselves do not use it.
Files: dastarkhan/solvers/cpsat.py, results/prelim/bench.csv.""",
        technical=True,
    )
    content = [
        ("What CP-SAT is", {"bold": True, "color": GREEN, "gap": 4}),
        ("An open-source solver from Google OR-Tools for models with whole-number variables "
         "and rules", {"gap": 18}),
        ("What it returns", {"bold": True, "color": GREEN, "gap": 4}),
        ("A plan and a ceiling that no plan can beat. If they meet, the plan is proven best.",
         {"gap": 18}),
        ("Where we use it", {"bold": True, "color": GREEN, "gap": 4}),
        ("best plans for small events", {"bullets": True}),
        ("a ceiling to judge the fast methods", {"bullets": True}),
        ("a check of the other programs", {"bullets": True}),
    ]  # fmt: skip
    text(s, 0.7, 1.6, 6.1, 4.8, content, 20, gap=4)
    rows = [("Guests", "0/1 variables", f"After {limit} seconds")]
    rows.append((str(small), f"{prelim(small, 'cpsat', 'variables'):,.0f}",
                 f"proven best in {seconds:.0f} s"))  # fmt: skip
    for n in (middle, large):
        rows.append((str(n), f"{prelim(n, 'cpsat', 'variables'):,.0f}", f"gap {gaps[n]:.0f}%"))
    table(s, 7.3, 1.7, (1.2, 1.8, 2.3), rows, size=18, height=0.6, numbers_from=0)
    caption = "Toi, mean of 3 events, 8 threads. Gap = how much better the best plan could be."
    text(s, 7.3, 4.25, 5.3, 0.6, caption, 14, color=GREY)
    text(s, 7.3, 5.2, 5.3, 1.0, "The fast methods on the next slide do not use CP-SAT.", 20,
         bold=True)  # fmt: skip


def heuristics(deck: Deck, prelim: Prelim) -> None:
    n = prelim.sizes("event")[-1]
    limit = round(prelim(n, "cpsat", "time_limit"))
    fast, slow = prelim(n, "sa", "objective"), prelim(n, "cpsat", "objective")
    seconds = prelim(n, "sa", "runtime_s")
    if fast <= slow or seconds >= 1:
        raise ValueError("the slide says: annealing beats the exact solver in under a second")
    s = deck.slide(
        "Fast methods improve a plan step by step",
        f"""For large events the exact solver is too slow, so we improve a plan step by step. Greedy seats
one household after another. Annealing tries a random swap and sometimes accepts a worse plan, so
it can leave a dead end. Tabu takes the best of all swaps and forbids going back. [point at the
results] With {NUMBERS[n]} guests annealing already beats the exact solver, in under a second. No
plan broke a rule.
Files: dastarkhan/solvers/sa.py, tabu.py, dastarkhan/model/constraints.py, tests/.""",
        technical=True,
    )
    table(s, 0.7, 1.6, (3.2, 6.1, 2.6), HEURISTIC_ROWS, size=18, height=0.6)
    text(s, 0.7, 4.1, 8.0, 0.3, "U = households, T = tables", 14, color=GREY)
    results = [
        ("First results", {"bold": True, "bullets": False}),
        f"Toi with {n} guests: annealing {fast:,.0f} points in {seconds:.1f} s, "
        f"exact solver {slow:,.0f} points in {limit} s",
        f"{len(prelim.runs)} test runs of six methods: a separate checker found no broken rule",
        "30 small events: the exact solver finds the same result as trying every plan",
    ]
    text(s, 0.7, 4.7, 11.9, 2.1, results, 20, bullets=True, gap=6)


def outlook(deck: Deck, _: Prelim) -> None:
    s = deck.slide(
        "At the Final we show large events",
        """Today we showed the problem, the data, the model and a working prototype. At the Final we show
how the methods behave on large events, the guest form, re-planning after cancellations, and the
limits of our approach.""",
    )
    today = [
        "Problem and model",
        "Generated test events",
        "Exact solver and three fast methods",
        "Prototype with a live demo",
    ]
    final = [
        "Events from 30 to 1,000 guests",
        "Quality, time and limits of every method",
        "Guest form and re-planning after cancellations",
        "The conference mode",
        "Report",
    ]
    for x, head, items in ((0.7, "Today", today), (7.0, "At the Final", final)):
        text(s, x, 1.8, 5.5, 0.5, head, 24, color=GREEN, bold=True)
        text(s, x, 2.5, 5.5, 3.8, items, 22, bullets=True, gap=14)


def slides_of(part: str) -> str:
    numbers = [str(k) for k, p in enumerate(PARTS, 1) if p == part]
    if part == "D":
        return f"{', '.join(numbers)} and the demo"
    return f"{numbers[0]} to {numbers[-1]}" if len(numbers) > 2 else " and ".join(numbers)


def roles(deck: Deck, _: Prelim) -> None:
    team = sorted(TEAM, key=lambda m: m.speaker)
    if not all(m.area for m in team):
        raise ValueError("config/team.yaml: every member needs an area")
    first = {m.speaker: m.name.split()[0] for m in team}
    area = {m.speaker: m.area[0].lower() + m.area[1:] for m in team}
    s = deck.slide(
        "Each of us is responsible for one part",
        f"""Each of us is responsible for one part and answers questions about it. {first["A"]}: the
{area["A"]}. {first["B"]}: the {area["B"].split(" (")[0]}. {first["C"]}: the {area["C"]}. I am
responsible for the {area["D"]}. The code was prepared with the AI assistant Claude Code from our
specification.""",
    )
    rows = [("Name", "Responsible for", "Slides")]
    rows += [(m.name, m.area, slides_of(m.speaker)) for m in team]
    table(s, 0.7, 1.7, (3.6, 5.4, 2.9), rows, size=20, height=0.7)
    note = (
        "The code, the tests and the slides were prepared with the AI assistant Claude Code from "
        "our specification."
    )
    text(s, 0.7, 5.6, 11.9, 0.8, note, 18)


def compare() -> list[tuple[str, str, str]]:
    """Every method on the sample event, as the Compare tab of the organizer page shows it."""
    config = load_config()
    files = (SAMPLE / f"{name}.csv" for name in ("people", "tables", "rules"))
    instance, _ = load_rows("event", *files).instance(config)
    rows = [("Method", "Points", "Broken rules")]
    for method in METHODS:
        r = make_solver(method, config.solver).solve(instance, DEMO_LIMIT, DEMO_SEED)
        if r.objective is None:
            raise ValueError(f"{method} found no plan for the demo event")
        rows.append((LABELS[method], f"{r.objective:,.0f}", str(len(r.violations))))
    return rows


def demo(deck: Deck, _: Prelim) -> None:
    s = deck.slide(
        "Now we show the prototype live",
        """Now live. We seat sixty guests with annealing, then with the exact solver. Then all six methods
solve the same event.""",
    )
    alt = "Organizer page: 60 guests at 7 tables, coloured by kin group, no rule violations"
    picture(s, ROOT / "figures" / "demo_endterm.png", alt, 0.7, 1.5, 6.3, frame=True)
    table(s, 7.4, 1.5, (2.4, 1.1, 1.7), compare(), size=17, height=0.55, numbers_from=1)
    caption = f"Toi with 60 guests and 7 tables. Exact solver: {DEMO_LIMIT} s limit."
    text(s, 7.4, 5.5, 5.2, 0.4, caption, 14, color=GREY)


def questions(prelim: Prelim) -> list[tuple[str, str]]:
    middle, large = prelim.sizes("event")[1:]
    limit = round(prelim(large, "cpsat", "time_limit"))
    gap = 100 * prelim(large, "cpsat", "cpsat_gap")
    greedy, manual = (prelim(middle, m, "objective") for m in ("greedy", "manual_rule"))
    return [
        (
            "How does CP-SAT work inside?",
            """It combines constraint propagation with a SAT solver that learns from dead ends, and it
            uses linear relaxations for the ceiling. Eight workers search with different strategies
            and share what they find.""",
        ),
        (
            "Do all your methods use CP-SAT?",
            """No. Only the exact method does. Greedy, annealing and tabu are separate programs. CP-SAT
            gives the ceiling that tells us how good their plans are.""",
        ),
        (
            "Why not use CP-SAT for every event?",
            f"""Its search grows exponentially. With {large} guests the gap is still {gap:.0f}% after
            {limit} seconds, and annealing finds a better plan in under a second.""",
        ),
        (
            "How do you know that the programs are correct?",
            """On 30 small events the exact solver equals trying every plan. A checker that shares no
            code with the solvers scores every plan again.""",
        ),
        (
            "Why is greedy worse than the manual rule?",
            f"""With {middle} guests greedy reaches {greedy:,.0f} points and the manual rule
            {manual:,.0f}. Almost all pairs share something, for example a language. So greedy fills
            open tables with slightly suitable guests and mixes families. The manual rule seats kin
            group after kin group.""",
        ),
        (
            "Why is one table empty in the demo?",
            """There are 70 seats for 60 guests, and the score does not reward equal tables. Balancing
            the tables is an open point.""",
        ),
        (
            "Where do the weights come from?",
            "They are our own choice. No organizer has checked them yet.",
        ),
        ("Is the data real?", "No. A generator creates every event from a size and a seed."),
        (
            "Who did what?",
            """Answer in your own words and truthfully. The slide says what each of us is responsible
            for, and that the code was prepared with Claude Code.""",
        ),
    ]


def write_notes(deck: Deck, prelim: Prelim) -> int:
    talk = deck.notes[: len(PARTS)]
    total = sum(words(n) for _, n in talk)
    lines = [
        "# Speaker notes for the Endterm",
        "",
        f"{total} words, about {total / WORDS_PER_MINUTE:.1f} minutes at the pace of the talk for the "
        "Final. Square brackets are actions, not words.",
        "",
        "| Speaker | Slides | Responsible for |",
        "|---|---|---|",
    ]
    for member in sorted(TEAM, key=lambda m: m.speaker):
        lines.append(f"| {member.name} | {slides_of(member.speaker)} | {member.area} |")
    lines.append("")
    start = 0.0
    for k, ((title, notes), speaker) in enumerate(zip(talk, PARTS, strict=True), start=1):
        end = start + 60 * words(notes) / WORDS_PER_MINUTE
        lines += [
            f"## {k}. {title}",
            "",
            f"{clock(start)} to {clock(end)}, {SPEAKERS[speaker]}",
            "",
        ]
        lines += [" ".join(spoken(notes).split()), ""]
        start = end
    lines += ["## After the talk", ""]
    lines += [f"Live demo: about 2 minutes, {SPEAKERS['D']}, script in docs/DEMO_ENDTERM.md.", ""]
    lines += ["## Likely questions", ""]
    for question, answer in questions(prelim):
        lines += [f"**{question}** {' '.join(answer.split())}", ""]
    NOTES.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return total


def build() -> None:
    deck, prelim = Deck(), Prelim()
    for make in (opening.title, opening.problem, opening.difficulty):
        make(deck)
    data(deck, prelim)
    opening.model(deck)
    for draw in (formulas, exact, heuristics, outlook, roles, demo):
        draw(deck, prelim)
    closing.team(deck, Summary())
    for slide, part in zip(deck.file.slides, PARTS, strict=False):
        frame = slide.notes_slide.notes_text_frame
        frame.text = f"{SPEAKERS[part]}:\n{frame.text}"
    properties = deck.file.core_properties
    properties.title, properties.author = "Dastarkhan: Endterm", "Team Dastarkhan"
    deck.file.save(str(DECK))
    total = write_notes(deck, prelim)
    logging.info("%d slides, %d spoken words", len(deck.file.slides), total)
    export_pdf(DECK)


if __name__ == "__main__":
    log_to_console()
    build()
