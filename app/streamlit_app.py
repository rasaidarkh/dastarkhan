"""Organizer view. Run: streamlit run app/streamlit_app.py"""

import math
from dataclasses import replace
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from dastarkhan.adapters.csv_import import ImportProblems, Rows, load_rows
from dastarkhan.config import load_config
from dastarkhan.model.instance import Instance, InstanceError
from dastarkhan.reopt import replan
from dastarkhan.solvers import METHODS, make_solver

DATA = Path(__file__).resolve().parents[1] / "data" / "main"
MODES = {"event": "Event (toi)", "conference": "Conference"}
SAMPLES = {
    "event": {"60 guests": "event_60", "200 guests": "event_200"},
    "conference": {"40 people": "conference_40", "100 people": "conference_100"},
}
LABELS = {
    "cpsat": "Exact (CP-SAT)",
    "sa": "Simulated annealing",
    "tabu": "Tabu search",
    "greedy": "Greedy",
    "manual_rule": "Manual rule",
    "random": "Random",
}
CONFIG = load_config()


def seating_chart(
    ins: Instance, seat: tuple[int, ...], marked: frozenset[str] = frozenset()
) -> alt.LayerChart:
    """Tables as circles of people. Marked people get a dark ring."""
    columns = min(6, math.ceil(math.sqrt(len(ins.tables))))
    people, centres = [], []
    for t, table in enumerate(ins.tables):
        cx, cy = 3 * (t % columns), -3 * (t // columns)
        members = [p for p, s in zip(ins.persons, seat, strict=True) if s == t]
        centres.append({"x": cx, "y": cy, "label": f"{table.id} {len(members)}/{table.capacity}"})
        for k, person in enumerate(members):
            angle = 2 * math.pi * k / table.capacity
            people.append(
                {
                    "x": cx + math.cos(angle),
                    "y": cy + math.sin(angle),
                    "person": person.id,
                    "group": person.group,
                    "table": table.id,
                    "moved": person.id in marked,
                }
            )
    rows = math.ceil(len(ins.tables) / columns)
    across = alt.Scale(domain=[-1.5, 3 * columns - 1.5], nice=False)
    down = alt.Scale(domain=[1.5 - 3 * rows, 1.5], nice=False)
    axes = {"x": alt.X("x:Q", axis=None, scale=across), "y": alt.Y("y:Q", axis=None, scale=down)}
    few_groups = len({p["group"] for p in people}) <= 10
    dots = (
        alt.Chart(pd.DataFrame(people))
        .mark_circle(size=130, opacity=1, strokeWidth=2.5)
        .encode(
            **axes,
            color=alt.Color("group:N", legend=alt.Legend() if few_groups else None),
            stroke=alt.condition("datum.moved", alt.value("#2B2B2B"), alt.value("transparent")),
            tooltip=["person", "group", "table"],
        )
    )
    labels = alt.Chart(pd.DataFrame(centres)).mark_text(fontSize=12).encode(**axes, text="label:N")
    return (dots + labels).properties(width=170 * columns, height=170 * rows)


def choose_input() -> Rows | None:
    mode = st.radio("Mode", list(MODES), format_func=lambda m: MODES[m])
    source = st.selectbox("Data", [*SAMPLES[mode], "Upload files"], key=f"data-{mode}")
    if source != "Upload files":
        folder = DATA / SAMPLES[mode][source]
        return load_rows(mode, *(folder / f"{n}.csv" for n in ("people", "tables", "rules")))
    people = st.file_uploader("People (CSV or Excel)", ["csv", "xlsx"])
    tables = st.file_uploader("Tables", ["csv", "xlsx"])
    rules = st.file_uploader("Rules (optional)", ["csv", "xlsx"])
    return load_rows(mode, people, tables, rules) if people and tables else None


def show_seating(rows: Rows, ins: Instance, notes: list[str]) -> None:
    result = st.session_state.result
    cells = st.columns(4)
    cells[0].metric("Objective", f"{result.objective:.1f}")
    cells[1].metric("Violations", len(result.violations))
    cells[2].metric("Runtime", f"{result.runtime_s:.2f} s")
    cells[3].metric("Optimality gap", "unknown" if result.gap is None else f"{result.gap:.1%}")
    for violation in result.violations:
        st.error(violation)
    if notes:
        with st.expander(f"Notes for the organizer ({len(notes)})"):
            st.write("\n".join(f"- {n}" for n in notes))
    st.altair_chart(seating_chart(ins, result.assignment), width="content")
    plan = [(p.id, ins.tables[t].id) for p, t in zip(ins.persons, result.assignment, strict=True)]
    table = pd.DataFrame(plan, columns=["person_id", "table_id"])
    st.download_button("Download seating (CSV)", table.to_csv(index=False), "seating.csv")


def show_replanning(rows: Rows, ins: Instance) -> None:
    key = "guest_id" if rows.mode == "event" else "attendee_id"
    ids = [getattr(p, key) for p in rows.people]
    absent = set(st.multiselect("Who is not coming?", ids, select_all=False))
    share = st.slider("How many people may be moved, %", 0, 30, 10)
    if not st.button("Re-plan", disabled=len(absent) == len(ids)):
        return
    changed = replace(
        rows,
        people=tuple(p for p in rows.people if getattr(p, key) not in absent),
        rules=tuple(r for r in rows.rules if r.a not in absent and r.b not in absent),
    )
    after, _ = changed.instance(CONFIG)
    seat = st.session_state.result.assignment
    old = {p.id: ins.tables[t].id for p, t in zip(ins.persons, seat, strict=True)}
    plan = replan(after, old, round(share / 100 * len(ins.persons)))
    if plan is None:
        st.error("The late guests do not fit without moving other people.")
        return
    untouched = replan(after, old, 0)
    moved = frozenset(
        p.id
        for p, t in zip(after.persons, plan.assignment, strict=True)
        if old.get(p.id) != after.tables[t].id
    )
    cells = st.columns(3)
    gain = plan.objective - untouched.objective if untouched else 0.0
    cells[0].metric("Objective after re-planning", f"{plan.objective:.1f}", f"{gain:+.1f}")
    cells[1].metric("People moved", plan.moved)
    cells[2].metric("Broken rules", len(plan.violations))
    st.caption("The change is measured against leaving everybody where they were. Rings: moved.")
    st.altair_chart(seating_chart(after, plan.assignment, moved), width="content")


def show_comparison(ins: Instance, limit: int, seed: int) -> None:
    if not st.button("Compare all methods"):
        return
    rows = []
    with st.spinner("Running every method"):
        for method in METHODS:
            r = make_solver(method, CONFIG.solver).solve(ins, limit, seed)
            rows.append((LABELS[method], r.objective, round(r.runtime_s, 2), len(r.violations)))
    table = pd.DataFrame(rows, columns=["Method", "Objective", "Runtime, s", "Violations"])
    bars = alt.Chart(table).mark_bar(color="#008A7A", height=18)
    st.altair_chart(
        bars.encode(
            x="Objective:Q",
            y=alt.Y(
                "Method:N", sort=None, title=None, axis=alt.Axis(labelOverlap=False, labelLimit=200)
            ),
        ).properties(width=520, height=190),
        width="content",
    )
    st.dataframe(table, hide_index=True, width="content")


def main() -> None:
    st.set_page_config(page_title="Dastarkhan", layout="wide")
    st.title("Dastarkhan")
    try:
        with st.sidebar:
            rows = choose_input()
            method = st.selectbox("Method", METHODS, METHODS.index("sa"), format_func=LABELS.get)
            limit = st.slider("Time limit, s", 1, 120, 10)
            seed = int(st.number_input("Seed", 0, value=1))
            run = st.button("Solve", type="primary", disabled=rows is None)
        if rows is None:
            st.info("Upload both the people and the tables file.")
            return
        ins, notes = rows.instance(CONFIG)
    except (ImportProblems, InstanceError) as error:
        st.error(str(error).replace("\n", "  \n"))
        return
    st.caption(
        f"{len(ins.persons)} people, {len(ins.units)} groups that stay together, "
        f"{len(ins.tables)} tables, {len(ins.conflicts)} conflicts"
    )
    if run:
        with st.spinner("Solving"):
            st.session_state.result = make_solver(method, CONFIG.solver).solve(ins, limit, seed)
        st.session_state.solved = rows
    if st.session_state.get("solved") != rows:
        st.write("Choose the data on the left and press **Solve**.")
        return
    if st.session_state.result.assignment is None:
        st.error("No seating satisfies all rules. Remove a conflict or add a table.")
        return
    seating, replanning, comparison = st.tabs(["Seating", "Re-plan", "Compare"])
    with seating:
        show_seating(rows, ins, notes)
    with replanning:
        show_replanning(rows, ins)
    with comparison:
        show_comparison(ins, limit, seed)


main()
