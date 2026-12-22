"""Builds the Endterm deck for a 5-minute progress update: a title, then the slides of each member.

The three questions of the course are answered in this order: the problem and why we chose the
approach, what is completed with one preliminary result, what remains before the Final.
The numbers come from results/prelim/bench.csv. The deck for the Final is built by slides.build
and is not touched.

python -m slides.endterm
"""

import logging
import math
from typing import Any

import pandas as pd
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN

from dastarkhan.config import load_config
from experiments.common import ROOT, log_to_console
from experiments.facts import ways_to_split
from experiments.team import SPEAKERS, TEAM
from slides import charts, opening
from slides.build import clock, export_pdf, spoken, words
from slides.deck import GREEN, GREY, IMAGES, RED, Deck, picture, table, text

FOLDER = ROOT / "slides"
DECK = FOLDER / "dastarkhan_endterm.pptx"
NOTES = FOLDER / "endterm_notes.md"
SUBTITLE = "Intelligent Seating Optimization for Large Events"
PARTS = "AAABCD"  # the speaker of each slide, names are in config/team.yaml
DEMO_AFTER = 5  # the live demo follows this slide
WORDS_PER_MINUTE = 121  # the pace of the talk for the Final
DEMO_WAIT = 15  # seconds of the demo in which the program computes and nobody speaks
NUMBERS = {30: "thirty", 60: "sixty", 100: "a hundred"}
METHODS = {"random": "Random", "greedy": "Greedy", "manual_rule": "Manual rule",
           "cpsat": "Exact", "tabu": "Tabu", "sa": "Annealing"}  # fmt: skip
DEMO = """This is the organizer page with a generated toi: sixty guests and seven tables. [press Solve]
Annealing seats them in half a second. Colours are family sides, and no rule is broken. [tab
Compare, press Compare all methods] Now six methods solve the same event. [wait for the table]
Random seating gives 467 points, the manual rule 800, annealing and tabu about 1,095."""


class Prelim:
    """The preliminary benchmark: tois and one conference size, three seeds, six methods."""

    def __init__(self) -> None:
        self.runs = pd.read_csv(ROOT / "results" / "prelim" / "bench.csv")
        if (self.runs.violations != 0).any():
            raise ValueError("a preliminary plan breaks a rule")
        self.mean = self.runs.groupby(["mode", "n", "method"]).mean(numeric_only=True)

    def __call__(self, n: int, method: str, column: str) -> float:
        return float(self.mean.loc[("event", n, method), column])

    def sizes(self) -> list[int]:
        return sorted(self.runs[self.runs["mode"] == "event"].n.unique())

    def proven(self, n: int) -> bool:
        exact = self.runs[(self.runs["mode"] == "event") & (self.runs.method == "cpsat")]
        return bool((exact[exact.n == n].status == "optimal").all())


def speaker(slide: Any, part: str) -> None:
    """The name of the member who presents the slide and is responsible for this part."""
    text(
        slide, 7.6, 0.2, 5.0, 0.3, SPEAKERS[part], 16, color=GREEN, bold=True, align=PP_ALIGN.RIGHT
    )


def problem(deck: Deck, _: Prelim) -> None:
    power = ways_to_split(300, 30).removeprefix("10^")
    s = deck.slide(
        "The problem: seating a large event by hand",
        f"""We solve one question: who sits with whom at a large event. Today organizers do it by hand in
a spreadsheet. [point at table 7] Here two guests who do not talk to each other got the same
table, and nobody noticed. At a conference it is the opposite: colleagues sit together again
instead of meeting new people. And we cannot simply try every plan. For three hundred guests the
number of plans is a one with {power} zeros. So we need optimization.""",
    )
    speaker(s, "A")
    content = [
        ("Seating large events is harder than it looks.", {"bold": True, "gap": 14}),
        ("Complexity", {"bold": True, "color": RED, "gap": 2}),
        ("Manually arranging 300 guests is time-consuming and error-prone.", {"gap": 12}),
        ("Conflicts", {"bold": True, "color": RED, "gap": 2}),
        ("Guests 141 and 143 have a conflict, yet both are assigned to table 7.", {"gap": 12}),
        ("Networking", {"bold": True, "color": RED, "gap": 2}),
        "At conferences, colleagues often sit together instead of meeting new people.",
    ]
    text(s, 0.7, 1.6, 5.5, 4.2, content, 20)
    alt = "Excel guest list: guests 141 and 143 must not sit together, but both have table 7"
    picture(s, IMAGES / "guest_list.png", alt, 6.6, 1.65, 6.0)
    scale = f"300 guests at 30 tables: about 10^{{{power}}} possible plans. We cannot try them all."
    text(s, 0.7, 6.15, 11.9, 0.5, scale, 20, color=GREEN, bold=True)


def data(deck: Deck, _: Prelim) -> None:
    """The slide of the team's own deck, with the diagram the team drew."""
    s = deck.slide(
        "Synthetic data generation",
        """We have no real guest list yet, so we generate the test events. [point at the diagram] The
input is the size of the event and a random seed. The generator creates the guests, their wishes
and conflicts, and the tables. Then the data is validated and saved as CSV files, ready for the
solvers. So every test can be repeated.""",
    )
    speaker(s, "A")
    content = [
        ("Data generation method", {"bold": True, "bullets": False, "gap": 6}),
        "Input: event size, random seed and predefined assumptions",
        "Profiles: synthetic guests and attendee information",
        "Relationships: seating preferences and conflicts",
        "Structure: tables, capacities and seating rules",
        "Output: validated CSV datasets ready for optimization",
    ]
    text(s, 0.7, 1.5, 11.9, 2.2, content, 18, bullets=True, gap=3)
    alt = (
        "Flow diagram: input, event type, generate guests or attendees, relationships or rules, "
        "tables, build dataset, validate with pydantic models, CSV export, final dataset"
    )
    picture(s, IMAGES / "data_flow.png", alt, 0.7, 3.85, 11.9)


def approach(deck: Deck, prelim: Prelim) -> None:
    small, middle, large = prelim.sizes()
    limit = round(prelim(middle, "cpsat", "time_limit"))
    seconds = prelim(small, "cpsat", "runtime_s")
    if not prelim.proven(small) or prelim.proven(middle) or prelim(large, "sa", "runtime_s") >= 1:
        raise ValueError("the slide says: 30 guests proven, 60 not, annealing under a second")
    w = load_config().event
    s = deck.slide(
        "Approach: exact for small, fast for large",
        f"""Why this approach? First, the model. Every pair of guests at one table brings points: the same
family side, a common language, a personal wish. Three rules are never broken: no table is
overfilled, a household stays together, and people in conflict sit apart. [point at the formula] We maximize the total.
[point at the table] This task is NP-hard, so we use two kinds of methods. The exact solver,
CP-SAT from Google, finds the best plan and proves it, but only for small events: {NUMBERS[small]}
guests take about {seconds:.0f} second, {NUMBERS[middle]} are not finished after {limit}. The fast methods,
annealing and tabu, improve a plan step by step. They give no proof, but they seat {NUMBERS[large]}
guests in under a second. The exact solver gives the ceiling that tells us how good they are.""",
    )
    speaker(s, "B")
    content = [
        ("The model", {"bold": True, "color": GREEN, "gap": 6}),
        (f"A pair at one table brings points: family side {w.same_kin:.0f}, wish "
         f"{w.sit_with:.0f}, language {w.shared_language:.0f}, age {w.same_age:.0f}",
         {"bullets": True}),
        ("Never allowed: an overfilled table, a split household, a conflict at one table",
         {"bullets": True}),
        ("Goal: the largest total of points", {"bullets": True}),
    ]  # fmt: skip
    text(s, 0.7, 1.6, 4.9, 4.2, content, 20, gap=10)
    rows = [
        ("", "Exact solver (CP-SAT)", "Fast methods (annealing, tabu)"),
        ("Result", "the best plan, with a proof", "a good plan, no proof"),
        ("Speed", f"{small} guests in {seconds:.0f} s, {middle} not done in {limit} s",
         f"{large} guests: under 1 s"),
        ("We use it for", "small events and as a ceiling for the fast methods", "large events"),
    ]  # fmt: skip
    table(s, 6.0, 1.65, (1.6, 2.9, 2.1), rows, size=16, height=0.82)
    formula = "max  Σ w(u,v) · z(u,v,t)  +  Σ b(u,t) · x(u,t)"
    text(s, 0.7, 5.1, 11.9, 0.5, [(formula, {"font": "Cambria Math"})], 22, align=PP_ALIGN.CENTER)
    legend = (
        "x(u,t) = 1 if household u sits at table t,  z(u,v,t) = 1 if u and v share table t,  "
        "w = points of a pair,  b = seat bonus"
    )
    text(s, 0.7, 5.65, 11.9, 0.35, legend, 14, color=GREY, align=PP_ALIGN.CENTER)
    hard = "The task is NP-hard: no exact method stays fast as the event grows."
    text(s, 0.7, 6.2, 11.9, 0.5, hard, 20, color=GREEN, bold=True)


def result_chart(slide: Any, prelim: Prelim, place: charts.Place) -> int:
    """Mean points of every method on the largest preliminary toi, as a native Excel chart."""
    n = prelim.sizes()[-1]
    points = sorted((prelim(n, m, "objective"), label) for m, label in METHODS.items())
    series = {"Points": ([p for p, _ in points], charts.TEAL, None)}
    title = f"Points of the plan, toi with {n} guests"
    kind = XL_CHART_TYPE.COLUMN_CLUSTERED
    chart = charts._chart(slide, kind, place, title, [label for _, label in points], series, "0")
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = 400 * math.ceil(1.1 * points[-1][0] / 400)
    plot = chart.plots[0]
    plot.gap_width, plot.has_data_labels = 80, True
    labels = plot.data_labels
    labels.number_format, labels.number_format_is_linked = "0", False
    labels.position = XL_LABEL_POSITION.OUTSIDE_END
    charts._font(labels.font, 16, "404040")
    for drawn in plot.series:
        drawn.format.fill.solid()
        charts._rgb(drawn.format.fill.fore_color, charts.TEAL)
    return n


def done(deck: Deck, prelim: Prelim) -> None:
    n = prelim.sizes()[-1]
    limit = round(prelim(n, "cpsat", "time_limit"))
    low, manual, fast, exact = (
        prelim(n, m, "objective") for m in ("random", "manual_rule", "sa", "cpsat")
    )
    if not fast > exact > manual > low:
        raise ValueError("the slide says: annealing > exact > manual rule > random")
    s = deck.slide(
        "Done so far: six methods and a prototype",
        f"""What is done so far? Besides the generator, we have six methods: the exact solver,
annealing, tabu, greedy and two baselines, a manual rule and random seating. A separate checker and automatic tests verify every plan. And we have a
prototype. [point at the chart] This is a first result for a toi with {NUMBERS[n]} guests. Random
seating gives about {round(low, -1):,.0f} points and a careful manual rule {round(manual, -1):,.0f}.
Annealing reaches {round(fast, -1):,.0f} in under a second, more than the exact solver after {limit}
seconds. No plan breaks a rule. Now we show the prototype.""",
    )
    speaker(s, "C")
    content = [
        ("Completed", {"bold": True, "color": GREEN, "gap": 6, "bullets": False}),
        "Generator of test events: any size, from a seed",
        "Six methods: exact, annealing, tabu, greedy, manual rule, random",
        "A separate checker and automatic tests",
        "Prototype: command line and organizer page",
    ]
    text(s, 0.7, 1.6, 5.2, 4.4, content, 20, bullets=True, gap=10)
    result_chart(s, prelim, (6.2, 1.5, 6.4, 4.5))
    caption = (
        f"Mean of 3 generated events. Exact solver stopped after {limit} s. No plan breaks a rule."
    )
    text(s, 6.2, 6.1, 6.4, 0.4, caption, 14, color=GREY)


def remaining(deck: Deck, _: Prelim) -> None:
    team = sorted(TEAM, key=lambda m: m.speaker)
    if not all(m.area and m.final for m in team):
        raise ValueError("config/team.yaml: every member needs area and final")
    s = deck.slide(
        "Before the Final: who does what",
        """What remains before the Final? [point at the table] Alisher checks our weights with a person
who has organized a toi, because so far they are our own choice. Dias adds a balance between
tables to the model: today one table can stay empty. Anuza analyses the runs with up to a thousand
guests. I change the guest form, so that guests type names instead of codes. And together we write
the report. The code was prepared with the AI assistant Claude Code from our specification. Thank
you.""",
    )
    speaker(s, "D")
    rows = [("Name", "Responsible for", "Before the Final")]
    rows += [(m.name, m.area, m.final) for m in team]
    rows.append(("All four", "Report", "6 to 8 pages, with the contribution of each member"))
    table(s, 0.7, 1.6, (2.7, 4.2, 5.0), rows, size=17, height=0.72)


def write_notes(deck: Deck) -> int:
    """Time per part follows its number of words; the demo adds the seconds of computing."""
    total = sum(words(n) for _, n in deck.notes) + words(DEMO)
    seconds = 60 * total / WORDS_PER_MINUTE + DEMO_WAIT
    lines = [
        "# Speaker notes for the Endterm",
        "",
        f"{total} words and a live demo, about {clock(seconds)} of the 5 minutes. Square brackets are "
        "actions, not words.",
        "",
        "| Speaker | Slide | Responsible for |",
        "|---|---|---|",
    ]
    for member in sorted(TEAM, key=lambda m: m.speaker):
        own = [str(k) for k, p in enumerate(PARTS, 1) if p == member.speaker]
        demo = "the live demo, then " if member.speaker == "D" else ""
        span = f"{own[0]} to {own[-1]}" if len(own) > 2 else " and ".join(own)
        lines.append(f"| {member.name} | {demo}{span} | {member.area} |")
    lines.append("")
    start = 0.0

    def part(head: str, who: str, said: str, wait: float = 0) -> None:
        nonlocal start
        end = start + 60 * words(said) / WORDS_PER_MINUTE + wait
        lines.extend([f"## {head}", "", f"{clock(start)} to {clock(end)}, {who}", ""])
        lines.extend([" ".join(spoken(said).split()), ""])
        start = end

    for k, ((title, notes), speaker_) in enumerate(zip(deck.notes, PARTS, strict=True), start=1):
        if k == DEMO_AFTER + 1:
            part("Live demo", SPEAKERS["D"], DEMO, DEMO_WAIT)
        part(f"{k}. {title}", SPEAKERS[speaker_], notes)
    lines += ["The demo script with the numbers to expect is in docs/DEMO_ENDTERM.md.", ""]
    lines += ["## Likely questions", ""]
    for question, answer in QUESTIONS:
        lines += [f"**{question}** {' '.join(answer.split())}", ""]
    NOTES.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return total


QUESTIONS = [
    (
        "Why did you choose this approach?",
        """The task is NP-hard. An exact solver proves the best plan only for small events, so for
        large events we need fast methods. We keep both: the exact solver gives a ceiling that
        shows how good the fast plans are.""",
    ),
    (
        "Do all your methods use CP-SAT?",
        "No. Only the exact method does. Greedy, annealing and tabu are separate programs.",
    ),
    (
        "How does CP-SAT work inside?",
        """It combines constraint propagation with a SAT solver that learns from dead ends, and it
        uses linear relaxations for the ceiling. Eight workers search with different strategies.""",
    ),
    (
        "How do you know that the programs are correct?",
        """On 30 small events the exact solver equals trying every plan. A checker that shares no
        code with the solvers scores every plan again.""",
    ),
    (
        "Where do the weights come from?",
        "They are our own choice. Checking them with an organizer is a task for the Final.",
    ),
    ("Is the data real?", "No. A generator creates every event from a size and a seed."),
    (
        "Why is one table empty in the demo?",
        """There are 70 seats for 60 guests, and the score does not reward equal tables. Balancing
        the tables is a task for the Final.""",
    ),
    (
        "Who did what?",
        """Answer in your own words and truthfully. The last slide says what each of us is responsible
        for. The talk and the progress report say that the code was prepared with Claude Code.""",
    ),
]


def build() -> None:
    deck, prelim = Deck(), Prelim()
    opening.title(deck, SUBTITLE)
    for draw in (problem, data, approach, done, remaining):
        draw(deck, prelim)
    deck.notes[0] = (
        deck.notes[0][0],
        "Good afternoon. We are team Dastarkhan. This is our progress.",
    )
    first = deck.file.slides[0].notes_slide.notes_text_frame
    first.text = deck.notes[0][1]
    for slide, part in zip(deck.file.slides, PARTS, strict=True):
        frame = slide.notes_slide.notes_text_frame
        frame.text = f"{SPEAKERS[part]}:\n{frame.text}"
    properties = deck.file.core_properties
    properties.title, properties.author = "Dastarkhan: Endterm", "Team Dastarkhan"
    deck.file.save(str(DECK))
    total = write_notes(deck)
    logging.info("%d slides, %d spoken words", len(deck.file.slides), total)
    export_pdf(DECK)


if __name__ == "__main__":
    log_to_console()
    build()
