"""Builds the deck, its PDF and the speaker notes from results/final/*.csv.

python -m slides.build
"""

import logging
import re
import subprocess
from pathlib import Path

from experiments.common import ROOT, log_to_console
from experiments.facts import (
    RULE_SETS,
    Summary,
    reduced_exact_behind,
    rule_set_table,
    rule_strength_table,
    sensitivity_table,
    time_limit_gap,
)
from experiments.team import SPEAKERS, TEAM
from slides import closing, opening, results
from slides.deck import Deck, speaker
from slides.results import SIZE

FOLDER = ROOT / "slides"
DECK = FOLDER / "dastarkhan_deck.pptx"
SUBTITLE = "Intelligent Seating Optimization for Large Events"
PARTS = "AAABBCCCDDD"  # the speaker of each spoken slide, names are in config/team.yaml
DEMO_AFTER = 10  # the live demo follows this slide
WORDS_PER_MINUTE = 121  # the pace that the talk is planned for
EXPORT = """
$app = New-Object -ComObject PowerPoint.Application
$deck = $app.Presentations.Open('{source}', -1, 0, 0)
$deck.SaveAs('{target}', 32)
$deck.Close()
if ($app.Presentations.Count -eq 0) {{ $app.Quit() }}
"""


def spoken(notes: str) -> str:
    """The words to say, without file names."""
    return re.split(r"\nFiles?:", notes)[0].strip()


def words(notes: str) -> int:
    return len(re.sub(r"\[.*?\]", "", spoken(notes)).split())


def clock(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def write_notes(deck: Deck) -> int:
    """Time per slide follows its number of words."""
    talk = deck.notes[: len(PARTS)]
    total = sum(words(n) for _, n in talk)
    lines = [
        "# Speaker notes for the Final",
        "",
        f"{total} words, about {clock(60 * total / WORDS_PER_MINUTE)} of the 5 minutes, then the live "
        "demo (2 minutes) and questions (2 minutes). Square brackets are actions, not words.",
        "",
        "| Speaker | Slides | Responsible for |",
        "|---|---|---|",
    ]
    for member in sorted(TEAM, key=lambda m: m.speaker):
        own = [str(k) for k, p in enumerate(PARTS, 1) if p == member.speaker]
        demo = " and the live demo" if member.speaker == "D" else ""
        lines.append(f"| {member.name} | {', '.join(own)}{demo} | {member.area} |")
    lines.append("")
    start = 0.0
    for k, ((title, notes), part) in enumerate(zip(talk, PARTS, strict=True), start=1):
        end = start + 60 * words(notes) / WORDS_PER_MINUTE
        lines += [f"## {k}. {title}", "", f"{clock(start)} to {clock(end)}, {SPEAKERS[part]}", ""]
        lines += [" ".join(spoken(notes).split()), ""]
        if k == DEMO_AFTER:
            lines += [
                "## Live demo",
                "",
                f"2 minutes, {SPEAKERS['D']}. The script with the numbers to expect is in "
                "docs/DEMO.md.",
                "",
            ]
        start = end
    lines += ["## After the talk", ""]
    lines += ["Questions: 2 minutes. The slides after the last one are backup for questions.", ""]
    lines += ["## Likely questions", ""]
    for question, answer in questions(Summary()):
        lines += [f"**{question}** {' '.join(answer.split())}", ""]
    (FOLDER / "speaker_notes.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return total


def questions(facts: Summary) -> list[tuple[str, str]]:
    gap, loss = time_limit_gap(), sensitivity_table().loc["event"].loss.max()
    share = [100 * facts("event", SIZE, m, "share_of_best_mean") for m in ("manual_rule", "greedy")]
    slider, small = rule_strength_table(), rule_set_table(60)
    classic, _, meet = RULE_SETS
    return [
        (
            "What changed after the Endterm?",
            """The weights became data. The organizer keeps the guest list with names and builds the
            rules: family sides together or apart, husband and wife, children, elders and honoured
            guests, named guests. Each rule gives points or always holds. We also ran the six methods
            under three sets of rules.""",
        ),
        (
            "Where do the weights come from?",
            f"""The ready sets are our own choice, and the organizer can change every number. If a toi
            weight changes by half, the new plan loses on average at most {loss:.1f}%, measured with
            the original weights. So small changes matter little; the kind of rule matters more.""",
        ),
        (
            "How should an organizer choose the points?",
            f"""By looking at the result, not at the numbers. The page shows how every rule was kept.
            Example: with 2 points for elders, {slider.near[2]:.0f}% of them sit at the front tables.
            With 8 points it is {slider.near[8]:.0f}%, and the plan keeps {slider.value[8]:.0f}% of its
            value by the classic rules.""",
        ),
        (
            "What if two rules contradict each other?",
            """Rules with points are traded off by the score. Rules that always hold can make an event
            impossible. Then the program names the rule, for example that the children do not fit at
            the kids' tables.""",
        ),
        (
            "Did the solvers need new code for the rules?",
            """Almost none. Every rule becomes a pair value, a seat bonus, a merged group, a conflict
            or a banned table. Only the banned table is new, for the kids' table.""",
        ),
        (
            "Why is the exact solver worse with the new rules?",
            f"""Penalties weaken its ceiling. With 60 guests the gap after one minute is
            {small.loc[classic, "cpsat_gap"]:.0f}% with the classic set and
            {small.loc[meet, "cpsat_gap"]:.0f}% with the set where everybody meets new people.""",
        ),
        (
            "Why does the exact solver get better again at 500 guests?",
            f"""Above 200 people it uses only the 20 strongest pairs per person. The smaller model is
            easier to search. It would also help at 200 guests (slide A3), but the plans stay
            {reduced_exact_behind():.0f}% behind annealing.""",
        ),
        (
            "Why not give the exact solver more time?",
            f"""We tried four minutes instead of one. With 100 guests the gap falls only from
            {gap["event", 60]:.1f}% to {gap["event", 240]:.1f}%.""",
        ),
        (
            "How do you know that the programs are correct?",
            """On small events the exact solver equals trying every plan, also with random rules of
            every kind. A checker that shares no code with the solvers scores every plan again.""",
        ),
        (
            "Why is greedy worse than the manual rule?",
            f"""Greedy reaches {share[1]:.0f}% and the manual rule {share[0]:.0f}% at 200 guests. Almost
            all pairs share something, for example a language. So greedy fills open tables with slightly
            suitable guests and mixes families. The manual rule seats family by family.""",
        ),
        (
            "Do guests still fill in a form?",
            """They can: the form with a personal link still works. For the Final the organizer enters
            the list, as the review suggested.""",
        ),
        ("Is the data real?", "No. Everything is generated; the assumptions are on slide A6."),
        (
            "Who did what?",
            """Answer in your own words and truthfully. The last slide says what each of us is
            responsible for. The code was written with Claude Code; the report says so.""",
        ),
    ]


def export_pdf(source: Path) -> None:
    """Uses the installed PowerPoint (Windows only)."""
    script = EXPORT.format(source=source, target=source.with_suffix(".pdf"))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, timeout=180)


def build() -> None:
    deck, facts = Deck(), Summary()
    opening.title(deck, SUBTITLE)
    for make in (opening.problem, opening.rules, opening.model):
        make(deck)
    for draw in (*results.TALK, closing.demo, closing.team):
        draw(deck, facts)
    if len(deck.notes) != len(PARTS):
        raise ValueError("PARTS needs one letter per spoken slide")
    for draw in closing.APPENDIX:
        draw(deck, facts)
    for make in (opening.difficulty, opening.applications):
        make(deck)
    for draw in results.BACKUP:
        draw(deck, facts)
    for k, (slide, part) in enumerate(zip(deck.file.slides, PARTS, strict=False)):
        frame = slide.notes_slide.notes_text_frame
        frame.text = f"{SPEAKERS[part]}:\n{frame.text}"
        if k:  # the title slide lists all four names
            speaker(slide, SPEAKERS[part])
    properties = deck.file.core_properties
    properties.title, properties.author = "Dastarkhan: seating for large events", "Team Dastarkhan"
    deck.file.save(str(DECK))
    total = write_notes(deck)
    logging.info("%d slides, %d spoken words", len(deck.file.slides), total)
    export_pdf(DECK)


if __name__ == "__main__":
    log_to_console()
    build()
