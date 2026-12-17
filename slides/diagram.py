"""The PlantUML diagram of slide 5: the best plan for the test event, with the points of the pairs.

PLANTUML_JAR=path/to/plantuml.jar python -m slides.diagram
"""

import os
import subprocess
from itertools import combinations
from pathlib import Path

from dastarkhan.adapters.csv_import import load_rows
from dastarkhan.config import load_config
from dastarkhan.model.weights import SCALE, event_pair_weight
from dastarkhan.solvers import make_solver
from experiments.common import ROOT

SOURCE = Path(__file__).parent / "images" / "plan.puml"
SAMPLE = ROOT / "data" / "samples" / "tiny_event"
SHOWN = 4  # weaker pairs are left out, otherwise the lines cover everything


def source() -> str:
    config = load_config()
    rows = load_rows("event", *(SAMPLE / f"{n}.csv" for n in ("guests", "tables", "rules")))
    ins, _ = rows.instance(config)
    plan = make_solver("cpsat", config.solver).solve(ins, 60, 1)
    if plan.status != "optimal" or plan.assignment is None:
        raise RuntimeError("the test event was not solved to optimality")
    guests = {g.guest_id: g for g in rows.people}
    out = ["@startuml", "skinparam dpi 200", "skinparam defaultFontSize 17"]
    for t, table in enumerate(ins.tables):
        seated = [p.id for p, s in zip(ins.persons, plan.assignment, strict=True) if s == t]
        known = [i for i in seated if i in guests]
        out.append(f'rectangle "Table {table.id[1:]}" {{')
        out += [f'  card "{i}\\n{guests[i].kin_group}" as {i}' for i in known]
        out.append("}")
        for a, b in combinations(known, 2):
            points = event_pair_weight(guests[a], guests[b], config.event) / SCALE
            house = guests[a].household_id
            together = house is not None and house == guests[b].household_id
            if points >= SHOWN or together:
                out.append(f"{a} {'=[thickness=3]=' if together else '--'} {b} : {points:.0f}")
    out += [
        f"{r.a} .[#red,thickness=2]. {r.b} : <color:red>conflict"
        for r in rows.rules
        if r.rule == "conflict"
    ]
    return "\n".join([*out, "@enduml", ""])


if __name__ == "__main__":
    SOURCE.write_text(source(), encoding="utf-8", newline="\n")
    command = ["java", "-jar", os.environ["PLANTUML_JAR"], "-tpng", str(SOURCE)]
    subprocess.run(command, check=True, timeout=120)
