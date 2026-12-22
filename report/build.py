"""Builds report.md and report.docx. Every result is read from results/final/*.csv.

python -m report.build
"""

import logging

from experiments.common import ROOT, log_to_console
from experiments.facts import Summary
from experiments.team import TEAM
from report import analysis, opening
from report.doc import Report

TITLE = "Constrained Group Partitioning for Event Seating"
SUBTITLE = (
    "Exact and metaheuristic methods with a rule constructor for the organizer. "
    "Case studies: Kazakh toi and conference networking"
)
AUTHORS = ", ".join(m.name for m in TEAM)


def build() -> None:
    report, facts = Report(TITLE, SUBTITLE, AUTHORS), Summary()
    opening.write(report)
    analysis.write(report, facts)
    target = report.save(ROOT / "report")
    logging.info("%s: %d figures, %d tables", target.name, report.figures, report.tables)


if __name__ == "__main__":
    log_to_console()
    build()
