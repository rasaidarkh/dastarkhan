"""Builds the deck, its PDF and the speaker notes from results/final/*.csv.

python -m slides.build
"""

import logging
import re
import subprocess
from pathlib import Path

from experiments.common import ROOT, log_to_console
from experiments.facts import (
    Summary,
    reduced_exact_behind,
    sensitivity_table,
    time_limit_gap,
)
from experiments.team import SPEAKERS
from slides import closing, opening, results
from slides.deck import Deck
from slides.results import SIZE

FOLDER = ROOT / "slides"
DECK = FOLDER / "dastarkhan_deck.pptx"
PARTS = "AAABBBCCCACD"  # the speaker of each spoken slide, names are in config/team.yaml
TALK_SECONDS = 300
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
    """Time per slide is proportional to its number of words."""
    talk = deck.notes[: len(PARTS)]
    total = sum(words(n) for _, n in talk)
    lines = [
        "# Speaker notes",
        "",
        f"{total} words for 5 minutes, about {total / 5:.0f} words per minute. Square brackets are "
        "actions, not words.",
        "",
        "| Speaker | Slides |",
        "|---|---|",
        *(
            f"| {SPEAKERS[p]} | {', '.join(str(k) for k, q in enumerate(PARTS, 1) if p == q)}"
            f"{' and the live demo' if p == 'D' else ''} |"
            for p in sorted(SPEAKERS)
        ),
        "",
    ]
    start = 0.0
    for k, ((title, notes), speaker) in enumerate(zip(talk, PARTS, strict=True), start=1):
        end = start + TALK_SECONDS * words(notes) / total
        lines += [
            f"## {k}. {title}",
            "",
            f"{clock(start)} to {clock(end)}, {SPEAKERS[speaker]}",
            "",
        ]
        lines += [" ".join(spoken(notes).split()), ""]
        start = end
    lines += [
        "## After the talk",
        "",
        f"Live demo: 2 minutes, {SPEAKERS['D']}, script in docs/DEMO.md.",
        "",
    ]
    lines += ["Questions: 2 minutes. Slides A1 to A6 are backup.", ""]
    lines += ["## Likely questions", ""]
    for question, answer in questions(Summary()):
        lines += [f"**{question}** {' '.join(answer.split())}", ""]
    (FOLDER / "speaker_notes.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return total


def questions(facts: Summary) -> list[tuple[str, str]]:
    gap, loss = time_limit_gap(), sensitivity_table().loc["event"].loss.max()
    share = [100 * facts("event", SIZE, m, "share_of_best_mean") for m in ("manual_rule", "greedy")]
    return [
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
            """On 30 small events the exact solver equals trying every plan. A checker that shares no
            code with the solvers scores every plan again.""",
        ),
        (
            "Where do the weights come from?",
            f"""They are our own choice. If any toi weight changes by half, the new plan loses on
            average at most {loss:.1f}%, measured with the original weights. So the result does not depend much on them.""",
        ),
        (
            "Why is greedy worse than the manual rule?",
            f"""Greedy reaches {share[1]:.0f}% and the manual rule {share[0]:.0f}% at 200 guests. Almost
            all pairs share something, for example a language. So greedy fills open tables with slightly
            suitable guests and mixes families. The manual rule seats family by family.""",
        ),
        ("Is the data real?", "No. Everything is generated; the assumptions are on slide A6."),
    ]


def export_pdf(source: Path) -> None:
    """Uses the installed PowerPoint (Windows only)."""
    script = EXPORT.format(source=source, target=source.with_suffix(".pdf"))
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, timeout=180)


def build() -> None:
    deck, facts = Deck(), Summary()
    first = (opening.title, opening.problem, opening.difficulty, opening.applications)
    for make in (*first, opening.model):
        make(deck)
    for draw in (*results.ALL, closing.demo, closing.team, *closing.APPENDIX):
        draw(deck, facts)
    for slide, part in zip(deck.file.slides, PARTS, strict=False):
        frame = slide.notes_slide.notes_text_frame
        frame.text = f"{SPEAKERS[part]}:\n{frame.text}"
    properties = deck.file.core_properties
    properties.title, properties.author = "Dastarkhan: fair grouping for events", "Team Dastarkhan"
    deck.file.save(str(DECK))
    total = write_notes(deck)
    logging.info("%d slides, %d spoken words", len(deck.file.slides), total)
    export_pdf(DECK)


if __name__ == "__main__":
    log_to_console()
    build()
