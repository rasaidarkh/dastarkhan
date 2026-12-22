"""Organizer view. Run: streamlit run app/streamlit_app.py

For a toi the organizer edits the guest list, builds the rules and seats the guests. A conference
is read from files and seated with the fixed weights.
"""

import math
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from pydantic import ValidationError

from dastarkhan.adapters.csv_import import ImportProblems, Rows, load_rows
from dastarkhan.adapters.event_rsvp import EventProblem, breakdown
from dastarkhan.adapters.sheets import (
    display_names,
    frame_of,
    guests_frame,
    guests_of,
    named_frame,
    named_of,
    sides_frame,
    sides_of,
    tables_of,
)
from dastarkhan.config import load_config
from dastarkhan.model.instance import Instance, InstanceError
from dastarkhan.preferences import (
    PRESETS,
    SIDES,
    EventPreferences,
    dump_preferences,
    load_preferences,
)
from dastarkhan.reopt import replan
from dastarkhan.schemas import TableRow
from dastarkhan.solvers import METHODS, make_solver

DATA = Path(__file__).resolve().parents[1] / "data" / "main"
MODES = {"event": "Event (toi)", "conference": "Conference"}
SAMPLES = {
    "event": {
        "Invited list, 60 guests": "toi_invited_60",
        "60 guests": "event_60",
        "200 guests": "event_200",
    },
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
POINTS = {"min_value": 0.0, "max_value": 10.0, "step": 0.5}
HOUSEHOLDS = {"always": "Always together", "prefer": "Preferably together", "free": "No matter"}
CHILDREN = {
    "with_family": "With their family",
    "kids_table": "At a kids' table",
    "free": "Anywhere",
}
GENDER = {"free": "No matter", "mixed": "Mixed", "together": "Separately"}


def edit_guests(base: Rows, key: str) -> Rows:
    """The guest list and the tables, as the organizer changes them."""
    column = st.column_config
    st.caption(
        "Change a cell, or add a guest in the last line. A new guest gets a code automatically."
    )
    people = st.data_editor(
        guests_frame(base.people),
        key=f"guests-{key}",
        num_rows="dynamic",
        hide_index=True,
        height=420,
        column_config={
            "name": column.TextColumn("Name"),
            "guest_id": column.TextColumn("Code"),
            "kin_group": column.SelectboxColumn(
                "Family side", options=list(SIDES), required=True, default="friends"
            ),
            "age_group": column.SelectboxColumn("Age", options=["0-17", "18-35", "36-55", "56+"]),
            "gender": column.SelectboxColumn("Gender", options=["m", "f"]),
            "language": column.SelectboxColumn(
                "Language", options=["kk", "ru", "kk_ru"], required=True, default="kk_ru"
            ),
            "household_id": column.TextColumn("Household"),
            "spouse": column.TextColumn("Spouse", help="Code or name of the husband or wife"),
            "honoured": column.CheckboxColumn("Honoured", default=False),
            "attending": column.SelectboxColumn(
                "Coming", options=["yes", "maybe", "no"], required=True, default="yes"
            ),
            "companions": column.NumberColumn("Companions", min_value=0, max_value=4, default=0),
            "sit_with": column.TextColumn("Wants to sit with", help="Codes or names, with ;"),
            "avoid": column.TextColumn("Rather not with", help="Codes or names, with ;"),
        },
    )
    st.markdown("**Tables**")
    seats = st.data_editor(
        frame_of(base.tables, list(TableRow.model_fields)),
        key=f"tables-{key}",
        num_rows="dynamic",
        hide_index=True,
        width="content",
        column_config={
            "table_id": column.TextColumn("Table", required=True),
            "capacity": column.NumberColumn("Seats", min_value=1, required=True, default=10),
            "prestige": column.NumberColumn(
                "Rank", min_value=1, required=True, default=4, help="1 is the head table"
            ),
            "kids": column.CheckboxColumn("Kids' table", default=False),
        },
    )
    return replace(base, people=guests_of(people), tables=tables_of(seats))


def edit_rules(rows: Rows) -> tuple[Rows, EventPreferences]:
    """The rule constructor. Every control starts from the chosen set of rules."""
    column = st.column_config
    left, right = st.columns([2, 3])
    start = left.selectbox("Start from", list(PRESETS))
    file = right.file_uploader("or load rules from a file", ["yaml", "yml"])
    if file is None:
        base, key = PRESETS[start](CONFIG.event), start
    else:
        base, key = load_preferences(file.getvalue().decode("utf-8")), f"{file.name}-{file.size}"

    def points(label: str, field: str, where: object = st, disabled: bool = False) -> float:
        value = float(getattr(base, field))
        return where.slider(label, value=value, key=f"{key}:{field}", disabled=disabled, **POINTS)

    def choice(label: str, field: str, options: dict[str, str], where: object = st) -> str:
        names = list(options)
        return where.radio(
            label,
            names,
            index=names.index(getattr(base, field)),
            format_func=options.get,
            key=f"{key}:{field}",
            horizontal=True,
        )

    st.markdown("**Family sides.** Who sits with whom, and how much it matters.")
    sides = st.data_editor(
        sides_frame(base.sides),
        key=f"{key}:sides",
        num_rows="dynamic",
        hide_index=True,
        width="content",
        column_config={
            "a": column.SelectboxColumn("Side", options=list(SIDES), required=True),
            "b": column.SelectboxColumn("with side", options=list(SIDES), required=True),
            "effect": column.SelectboxColumn(
                "sit", options=["together", "apart"], required=True, default="together"
            ),
            "points": column.NumberColumn(
                "Points", min_value=0.5, max_value=10.0, step=0.5, default=3.0
            ),
        },
    )
    one, two, three = st.columns(3)
    with one:
        st.markdown("**Everybody**")
        same_age = points("Same age", "same_age")
        language = points("Common language", "shared_language")
        wishes = points("A guest's wish to sit with somebody", "wishes")
        avoid = points("A guest's wish not to sit with somebody", "avoid")
        gender = choice("Men and women", "gender", GENDER)
        gender_points = points("Points for it", "gender_points", disabled=gender == "free")
    with two:
        st.markdown("**Families**")
        households = choice("Households", "households", HOUSEHOLDS)
        household_points = points(
            "Points for a household", "household_points", disabled=households != "prefer"
        )
        spouses = choice("Husband and wife", "spouses", HOUSEHOLDS)
        spouse_points = points("Points for spouses", "spouse_points", disabled=spouses != "prefer")
        children = choice("Children under 18", "children", CHILDREN)
    with three:
        st.markdown("**Seats near the head table**")
        elders = points("Guests of 56 and older", "elders_near_head")
        honoured = points("Honoured guests", "honoured_near_head")
        maybe = st.checkbox(
            'Keep a seat for guests who answered "maybe"', base.include_maybe, key=f"{key}:maybe"
        )
    st.markdown('**Named guests.** Use the code or the name. Without "always" the points apply.')
    named = st.data_editor(
        named_frame(rows.rules, base.pairs, display_names(rows.people)),
        key=f"{key}:named:{hash(rows.rules)}",
        num_rows="dynamic",
        hide_index=True,
        width="content",
        column_config={
            "a": column.TextColumn("Guest", required=True),
            "relation": column.SelectboxColumn(
                "sits", options=["together", "apart", "at table"], required=True, default="together"
            ),
            "b": column.TextColumn("with guest, or at table", required=True),
            "always": column.CheckboxColumn("Always", default=True),
            "points": column.NumberColumn("Points", min_value=0.5, max_value=10.0, step=0.5),
        },
    )
    kept, pairs = named_of(named, rows.rules)
    prefs = EventPreferences(
        sides=sides_of(sides),
        same_age=same_age,
        shared_language=language,
        gender=gender,
        gender_points=gender_points,
        wishes=wishes,
        avoid=avoid,
        households=households,
        household_points=household_points,
        spouses=spouses,
        spouse_points=spouse_points,
        children=children,
        elders_near_head=elders,
        honoured_near_head=honoured,
        pairs=pairs,
        include_maybe=maybe,
    )
    st.download_button("Download these rules (YAML)", dump_preferences(prefs), "preferences.yaml")
    return replace(rows, rules=kept), prefs


# --- the seating ---


def seating_chart(
    ins: Instance,
    seat: tuple[int, ...],
    names: dict[str, str],
    marked: frozenset[str] = frozenset(),
) -> alt.LayerChart:
    """Tables as circles of people. Marked people get a dark ring."""
    columns = min(6, math.ceil(math.sqrt(len(ins.tables))))
    people, centres = [], []
    for t, table in enumerate(ins.tables):
        cx, cy = 3 * (t % columns), -3 * (t // columns)
        members = [p for p, s in zip(ins.persons, seat, strict=True) if s == t]
        centres.append({"x": cx, "y": cy, "label": f"{table.id} {len(members)}/{table.capacity}"})
        for k, person in enumerate(members):
            angle = 2 * math.pi * k / max(table.capacity, len(members))
            people.append(
                {
                    "x": cx + math.cos(angle),
                    "y": cy + math.sin(angle),
                    "person": names.get(person.id, person.id),
                    "code": person.id,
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
            tooltip=["person", "code", "group", "table"],
        )
    )
    labels = alt.Chart(pd.DataFrame(centres)).mark_text(fontSize=12).encode(**axes, text="label:N")
    return (dots + labels).properties(width=170 * columns, height=170 * rows)


def who_sits_where(ins: Instance, seat: Sequence[int], names: dict[str, str]) -> pd.DataFrame:
    lines = []
    for t, table in enumerate(ins.tables):
        members = [names.get(p.id, p.id) for p, s in zip(ins.persons, seat, strict=True) if s == t]
        label = f"{table.id} (kids)" if table.kids else table.id
        lines.append((label, f"{len(members)}/{table.capacity}", ", ".join(members)))
    return pd.DataFrame(lines, columns=["Table", "Seats", "Guests"])


def kept_rules(problem: EventProblem, seat: Sequence[int]) -> pd.DataFrame:
    """How the plan treats families, children and the seats near the head table."""
    ins, people = problem.instance, problem.people
    at = {g.guest_id: seat[i] for i, g in enumerate(people)}
    lines = []
    couples = [tuple(pair) for pair in problem.scorer.spouses]
    if couples:
        same = sum(at[a] == at[b] for a, b in couples)
        lines.append(("Husband and wife at one table", f"{same} of {len(couples)}"))
    homes: dict[str, set[int]] = {}
    for g in people:
        if g.household_id:
            homes.setdefault(g.household_id, set()).add(at[g.guest_id])
    if homes:
        whole = sum(len(tables) == 1 for tables in homes.values())
        lines.append(("Households at one table", f"{whole} of {len(homes)}"))
    for rule in problem.scorer.prefs.sides:
        members = [at[g.guest_id] for g in people if g.kin_group == rule.a]
        if rule.a == rule.b and rule.effect == "apart" and members:
            largest = max(members.count(table) for table in set(members))
            lines.append(
                (f"Largest group of {rule.a} at one table", f"{largest} of {len(members)}")
            )
    children = [g for g in people if g.age_group == "0-17"]
    if children and any(t.kids for t in ins.tables):
        there = sum(ins.tables[at[g.guest_id]].kids for g in children)
        lines.append(("Children at a kids' table", f"{there} of {len(children)}"))
    for label, group in (
        ("Guests of 56 and older", [g for g in people if g.age_group == "56+"]),
        ("Honoured guests", [g for g in people if g.honoured]),
    ):
        if group:
            near = sum(ins.tables[at[g.guest_id]].prestige <= 2 for g in group)
            lines.append((f"{label} at tables of rank 1 or 2", f"{near} of {len(group)}"))
    return pd.DataFrame(lines, columns=["Rule", "Kept"])


def show_seating(
    ins: Instance, notes: list[str], names: dict[str, str], problem: EventProblem | None
) -> None:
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
    st.altair_chart(seating_chart(ins, result.assignment, names), width="content")
    st.table(who_sits_where(ins, result.assignment, names).set_index("Table"))
    if problem is not None:
        left, right = st.columns(2)
        left.markdown("**How the rules were kept**")
        left.dataframe(kept_rules(problem, result.assignment), hide_index=True)
        parts = breakdown(problem, result.assignment)
        table = pd.DataFrame(
            sorted(parts.items(), key=lambda p: -abs(p[1])), columns=["Reason", "Points"]
        )
        right.markdown("**Where the points come from**")
        right.dataframe(table, hide_index=True)
    plan = [
        (p.id, names.get(p.id, ""), ins.tables[t].id)
        for p, t in zip(ins.persons, result.assignment, strict=True)
    ]
    table = pd.DataFrame(plan, columns=["person_id", "name", "table_id"])
    st.download_button("Download seating (CSV)", table.to_csv(index=False), "seating.csv")


def show_replanning(
    rows: Rows, ins: Instance, prefs: EventPreferences | None, names: dict[str, str]
) -> None:
    key = "guest_id" if rows.mode == "event" else "attendee_id"
    ids = [getattr(p, key) for p in rows.people]
    absent = set(
        st.multiselect(
            "Who is not coming?", ids, select_all=False, format_func=lambda c: names.get(c, c)
        )
    )
    share = st.slider("How many people may be moved, %", 0, 30, 10)
    if not st.button("Re-plan", disabled=len(absent) == len(ids)):
        return
    gone = absent | {names[c] for c in absent if c in names}
    changed = replace(
        rows,
        people=tuple(p for p in rows.people if getattr(p, key) not in absent),
        rules=tuple(r for r in rows.rules if r.a not in gone and r.b not in gone),
    )
    if prefs is not None:
        left = tuple(p for p in prefs.pairs if p.a not in gone and p.b not in gone)
        prefs = prefs.model_copy(update={"pairs": left})
    after, _ = changed.instance(CONFIG, prefs)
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
    for violation in plan.violations:
        st.error(violation)
    st.caption("The change is measured against leaving everybody where they were. Rings: moved.")
    st.altair_chart(seating_chart(after, plan.assignment, names, moved), width="content")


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


# --- the page ---


def choose_input() -> tuple[Rows | None, str]:
    """The rows of the chosen data and a key that changes with the data."""
    mode = st.radio("Mode", list(MODES), format_func=lambda m: MODES[m])
    source = st.selectbox("Data", [*SAMPLES[mode], "Upload files"], key=f"data-{mode}")
    if source != "Upload files":
        folder = DATA / SAMPLES[mode][source]
        files = (folder / f"{n}.csv" for n in ("people", "tables", "rules"))
        return load_rows(mode, *files), f"{mode}-{source}"
    people = st.file_uploader("People (CSV or Excel)", ["csv", "xlsx"])
    tables = st.file_uploader("Tables", ["csv", "xlsx"])
    rules = st.file_uploader("Rules (optional)", ["csv", "xlsx"])
    if not (people and tables):
        return None, ""
    return load_rows(mode, people, tables, rules), f"{mode}-{people.name}-{people.size}"


def main() -> None:
    st.set_page_config(page_title="Dastarkhan", layout="wide")
    st.title("Dastarkhan")
    state = st.session_state
    try:
        with st.sidebar:
            rows, key = choose_input()
            method = st.selectbox("Method", METHODS, METHODS.index("sa"), format_func=LABELS.get)
            limit = st.slider("Time limit, s", 1, 120, 10)
            seed = int(st.number_input("Seed", 0, value=1))
            run = st.button("Solve", type="primary", disabled=rows is None)
        if rows is None:
            st.info("Upload both the people and the tables file.")
            return
        if run:
            state.runs = state.get("runs", 0) + 1
        summary = st.empty()
        toi = rows.mode == "event"
        names = ["Guests", "Rules"] * toi + ["Seating", "Re-plan", "Compare"]
        # After Solve the page opens on the seating; a new key makes the tabs start again.
        opened = "Seating" if state.get("runs") else None
        tabs = dict(
            zip(
                names,
                st.tabs(names, default=opened, key=f"tabs-{state.get('runs', 0)}"),
                strict=True,
            )
        )
        prefs, problem = None, None
        if toi:
            with tabs["Guests"]:
                rows = edit_guests(rows, key)
            with tabs["Rules"]:
                rows, prefs = edit_rules(rows)
            problem = rows.problem(CONFIG, prefs)
            ins, notes = problem.instance, problem.notes
            labels = {g.guest_id: g.name for g in problem.people if g.name}
        else:
            (ins, notes), labels = rows.instance(CONFIG), {}
    except (ImportProblems, InstanceError, ValidationError) as error:
        st.error(str(error).replace("\n", "  \n"))
        return
    summary.caption(
        f"{len(ins.persons)} people, {len(ins.units)} groups that stay together, "
        f"{len(ins.tables)} tables, {len(ins.conflicts)} conflicts"
    )
    if run:
        with st.spinner("Solving"):
            state.result = make_solver(method, CONFIG.solver).solve(ins, limit, seed)
        state.solved = ins
    with tabs["Seating"]:
        if state.get("solved") != ins:
            st.write("Choose the data and the rules, then press **Solve** on the left.")
        elif state.result.assignment is None:
            st.error("No seating satisfies all rules. Remove a rule or add a table.")
        else:
            show_seating(ins, notes, labels, problem)
    ready = state.get("solved") == ins and state.result.assignment is not None
    with tabs["Re-plan"]:
        if ready:
            show_replanning(rows, ins, prefs, labels)
        else:
            st.write("Press **Solve** first.")
    with tabs["Compare"]:
        show_comparison(ins, limit, seed)


main()
