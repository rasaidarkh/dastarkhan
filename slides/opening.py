"""Slides without measured results: title, problem, rules, difficulty, applications, model."""

from pptx.enum.text import PP_ALIGN
from pptx.util import Pt

from dastarkhan.config import load_config
from experiments.common import ROOT
from experiments.facts import ways_in_full, ways_to_split
from experiments.team import TEAM
from slides.deck import (
    GREEN,
    GREY,
    IMAGES,
    RED,
    Deck,
    ornament,
    part_of,
    picture,
    place,
    table,
    text,
)

FOOD = "Photo: Symbat Bolatova, Wikimedia Commons, CC BY-SA 4.0"


def title(deck: Deck, subtitle: str = "Who should sit with whom at a big event?") -> None:
    s = deck.slide(
        "Dastarkhan",
        "Good afternoon. We are team Dastarkhan. We let a computer decide who sits with whom.",
        number=False,
    )
    place(s.shapes.title, 0.7, 1.5, 5.4, 1.1)
    s.shapes.title.text_frame.paragraphs[0].runs[0].font.size = Pt(50)
    text(s, 0.7, 2.75, 5.2, 0.9, subtitle, 22, color=GREEN)
    text(s, 0.7, 4.1, 5.2, 1.8, [m.name for m in TEAM], 18, gap=4)
    alt = "A table with baursaks, kazy, fruit and sweets"
    picture(s, IMAGES / "dastarkhan.jpg", alt, 6.4, 0, 6.933, 6.45)
    text(s, 0.7, 6.2, 5.5, 0.25, FOOD, 9, color=GREY)
    ornament(s, 6.66)


def problem(deck: Deck) -> None:
    s = deck.slide(
        "Seating 300 guests by hand leads to mistakes",
        """Imagine a toi with three hundred guests and one spreadsheet. [point at table 7] Two people who
do not speak to each other got the same table, and nobody noticed. Even a modest wedding costs four
to five million tenge, without the menu and the rings. It should not fail because of a seating
plan.""",
    )
    alt = "Excel guest list: guests 141 and 143 must not sit together, but both have table 7"
    picture(s, IMAGES / "guest_list.png", alt, 0.7, 1.6, 7.0)
    content = [
        ("141 and 143 do not talk to each other. Both got table 7.", {"color": RED, "bold": True}),
        "At conferences it is the other way round: colleagues sit together again",
        "Even a modest wedding costs 4 to 5 million ₸, without menu and rings",
    ]
    text(s, 8.2, 1.7, 4.4, 4.5, content, 22, gap=20)
    source = (
        "M. Maulenkulov, “Сезон свадеб в разгаре: сколько стоит торжество в Казахстане в 2026 году”, "
        "NUR.KZ, 7 August 2026"
    )
    text(s, 0.7, 6.85, 10.6, 0.3, source, 11, color=GREY)


RULE_ROWS = [
    ("The organizer says", "Choice"),
    ("Which family sides sit together or apart", "points"),
    ("Husband and wife, households", "always, preferably or no matter"),
    ("Children", "with the family or at a kids' table"),
    ("Elders and honoured guests near the head table", "points"),
    ("Two named guests together or apart", "points or always"),
]


def rules(deck: Deck) -> None:
    s = deck.slide(
        "Now the organizer chooses the rules",
        """At the Endterm you told us that fixed weights are too simple and that the organizer should
decide. So we built a rule constructor. [point at the table] The organizer keeps the guest list
with names and says what matters: which family sides sit together or apart, husband and wife,
children, elders near the head table. Every rule either gives points or always holds. There are
three ready sets to start from, for example in-laws mixed with the relatives of the hosts.
Files: dastarkhan/preferences.py, app/streamlit_app.py, docs/RULES.md.""",
    )
    table(s, 0.7, 1.55, (4.6, 2.9), RULE_ROWS, size=16, height=0.62)
    content = [
        ("Every rule gives points or always holds", {"bold": True, "color": GREEN, "gap": 8}),
        ("Three ready sets: classic toi, in-laws mixed with the hosts, everybody meets new people",
         {"bullets": True}),
        ("A set of rules is saved as a file and can be loaded again", {"bullets": True}),
    ]  # fmt: skip
    text(s, 0.7, 5.5, 7.5, 1.5, content, 18, gap=4)
    shot = part_of(ROOT / "figures" / "rules_page.png", (370, 385, 1390, 1290))
    alt = "Rules tab of the organizer page: a table of family sides, sliders and choices"
    picture(s, shot, alt, 8.55, 1.55, 4.05, frame=True)
    text(s, 8.55, 5.25, 4.05, 0.3, "The Rules tab of the organizer page", 12, color=GREY)


def difficulty(deck: Deck) -> None:
    power = ways_to_split(300, 30).removeprefix("10^")
    s = deck.slide(
        "We cannot try every possible plan",
        f"""Why not simply try every plan? The number of plans is a one with {power} zeros. In two
thousand twelve, two researchers gave a wedding with one hundred and seven guests to professional
software. After thirty-six hours it had a good plan, but they reported no proof that it was the
best. So we compare exact search with fast methods.""",
    )
    text(s, 0.7, 1.55, 6.0, 1.5, f"10^{{{power}}}", 80, color=GREEN, bold=True)
    text(s, 0.7, 3.05, 5.8, 0.8, "ways to seat 300 guests at 30 tables", 22)
    content = [
        "Two researchers tried it for a wedding with 107 guests",
        "36 hours of professional software",
        "A good plan, but no proof reported that it is the best",
    ]
    text(s, 0.7, 4.1, 5.8, 2.4, content, 20, bullets=True, gap=8)
    digits = [(ways_in_full(300, 30), {"font": "Courier New"})]
    text(s, 7.5, 1.7, 5.0, 4.6, digits, 18, color=GREY)
    source = "M. Bellows, J. D. L. Peterson, “Finding an optimal seating chart”, 2012"
    text(s, 0.7, 6.85, 10.0, 0.3, source, 11, color=GREY)


def applications(deck: Deck) -> None:
    s = deck.slide(
        "The program is not only for weddings",
        """This is not only about weddings. At a toi, guests fill in a link themselves. At a
conference, we know the profiles and mix people by topic. In a class, tables become project teams.
In a dormitory, they become rooms. We built and tested the first two.""",
    )
    text(s, 0.7, 1.5, 5.8, 0.45, "Toi: relatives and friends together", 20, bold=True)
    alt = "Part of a toi plan made by our program: most tables have one colour, one family side"
    picture(s, IMAGES / "toi.png", alt, 0.7, 2.05, 5.8, frame=True)
    text(s, 6.9, 1.5, 5.7, 0.45, "Conference: mixed, by topic", 20, bold=True)
    alt = (
        "Part of a conference plan made by our program: people of many organizations at each table"
    )
    picture(s, IMAGES / "conference.png", alt, 6.9, 2.05, 5.7, 3.27, frame=True)
    text(s, 0.7, 5.75, 11.9, 0.9, "The same program could make project teams or dormitory rooms. "
         "We have not tested that yet.", 20)  # fmt: skip


def model(deck: Deck) -> None:
    s = deck.slide(
        "Good neighbours bring points to the plan",
        f"""Every rule becomes a number in one model. A rule with points gives a value to a pair of
guests, and we maximize the total value of people who share a table. [point at the tables] A rule
that always holds becomes a constraint: no table is overfilled, a household stays together, and
people in conflict are apart. We cannot try every plan: for three hundred guests their number is
a one with {ways_to_split(300, 30).removeprefix("10^")} zeros.
Files: dastarkhan/model/weights.py, dastarkhan/solvers/cpsat.py, docs/problem.md.""",
        technical=True,
    )
    alt = "PlantUML diagram: the best plan for the test event, three tables with points between guests"
    height = picture(s, IMAGES / "plan.png", alt, 0.7, 1.45, 7.9, frame=True)
    caption = "Best plan for a small test event. Thick line = household. Pairs below 4 points are not drawn."
    text(s, 0.7, 1.53 + height, 8.0, 0.3, caption, 12, color=GREY)
    w = load_config().event
    content = [
        ("Points for a pair, classic set", {"bold": True, "gap": 6}),
        (f"same family side: {w.same_kin:.0f}", {"bullets": True}),
        (f"same language: {w.shared_language:.0f}", {"bullets": True}),
        (f"same age group: {w.same_age:.0f}", {"bullets": True}),
        (f"personal wish: {w.sit_with:.0f}", {"bullets": True, "gap": 22}),
        ("Never allowed", {"bold": True, "gap": 6}),
        ("too many people at a table", {"bullets": True}),
        ("a split household", {"bullets": True}),
        ("a conflict at one table", {"bullets": True}),
    ]
    text(s, 9.1, 1.6, 3.6, 4.4, content, 18, gap=4)
    formula = "max  Σ w(u,v) · z(u,v,t)  +  Σ b(u,t) · x(u,t)"
    text(s, 0.7, 6.4, 11.9, 0.5, [(formula, {"font": "Cambria Math"})], 20, align=PP_ALIGN.CENTER)


__all__ = ["applications", "difficulty", "model", "problem", "rules", "title"]
