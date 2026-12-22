"""All figures, drawn only from results/final/*.csv.

python -m experiments.plots
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from experiments.common import ROOT
from experiments.facts import (
    RULE_SETS,
    field_shares,
    option_gap,
    read,
    response_shares,
    rule_set_table,
    rule_strength_table,
)

FIGURES = ROOT / "figures"
INK, MUTED, GRID = "#2B2B2B", "#5F5F5F", "#E3E3E3"
TEAL, OCHRE, TERRACOTTA = "#008A7A", "#C27C0E", "#9C3B2E"
# (label, colour, marker, line). Marker and line keep the methods apart in black and white.
STYLE = {
    "cpsat": ("Exact (CP-SAT)", TEAL, "s", "-"),
    "sa": ("Simulated annealing", OCHRE, "o", "-"),
    "tabu": ("Tabu search", TERRACOTTA, "^", "--"),
    "greedy": ("Greedy", "#7A7A7A", "D", "-."),
    "manual_rule": ("Manual rule", "#3F3F3F", "v", ":"),
    "random": ("Random", "#ABABAB", "x", ":"),
}
MODES = {"event": "Toi", "conference": "Conference"}

plt.rcParams.update(
    {
        "font.family": "Arial",
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.edgecolor": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": False,
        "lines.linewidth": 2,
        "lines.markersize": 6,
    }
)


def save(figure: Figure, name: str) -> None:
    figure.savefig(FIGURES / f"{name}.png", dpi=200, bbox_inches="tight")
    plt.close(figure)


def size_axis(ax: Axes, sizes: list[int]) -> None:
    ax.set_xscale("log")
    ax.set_xticks(sizes, [str(n) for n in sizes])
    ax.minorticks_off()
    ax.set_xlabel("People")


def method_lines(column: str, name: str, label: str, log: bool, factor: float) -> None:
    table = read("summary")
    figure, axes = plt.subplots(1, 2, figsize=(7.2, 2.45), sharey=True)
    for ax, (mode, title) in zip(axes, MODES.items(), strict=True):
        part = table[table["mode"] == mode]
        for method, (text, color, marker, line) in STYLE.items():
            d = part[part.method == method].sort_values("n")
            y = d[f"{column}_mean"] * factor
            ax.plot(d.n, y, line, color=color, marker=marker, label=text)
        size_axis(ax, sorted(part.n.unique()))
        ax.set_title(title)
        if log:
            ax.set_yscale("log")
    axes[0].set_ylabel(label)
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.16))
    save(figure, name)


def bars(ax: Axes, labels: list[str], values: list[float], color: str, form: str) -> None:
    drawn = ax.bar(labels, values, color=color, width=0.62)
    ax.bar_label(drawn, [form.format(v) for v in values], padding=2, color=INK, fontsize=9)
    ax.grid(False)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)


def exactness() -> None:
    d = read("exactness")
    figure, ax = plt.subplots(figsize=(4.6, 2.7))
    for mode, color, marker in (("event", TEAL, "s"), ("conference", OCHRE, "o")):
        part = d[d["mode"] == mode]
        ax.plot(part.n, part.runtime_s, marker, color=color, label=MODES[mode], alpha=0.85)
    limit = 60
    ax.axhline(limit, color=MUTED, linewidth=1, linestyle="--")
    ax.text(12, limit * 1.25, "time limit: optimum not proven", color=MUTED, fontsize=9)
    ax.set_yscale("log")
    ax.set_ylim(top=250)
    ax.set_xticks(sorted(d.n.unique()))
    ax.set_xlabel("People")
    ax.set_ylabel("Seconds to prove the optimum")
    ax.legend(loc="lower right")
    save(figure, "exactness")


def cpsat_options() -> None:
    names = {"none": "Plain model", "hint": "+ starting hint", "symmetry": "+ symmetry breaking"}
    names |= {"cuts": "+ capacity cuts", "chosen": "Hint and cuts", "all": "All three"}
    figure, ax = plt.subplots(figsize=(6.4, 2.7))
    for n, color, marker in ((100, TEAL, "s"), (200, OCHRE, "o")):
        gap = option_gap("event", n)
        rows = [list(names)[::-1].index(k) for k in gap]
        ax.plot(list(gap.values()), rows, marker, color=color, label=f"{n} guests", markersize=8)
        for value, row in zip(gap.values(), rows, strict=True):
            side = (0, 7) if n == 200 else (0, -14)
            ax.annotate(f"{value:,.0f}%", (value, row), xytext=side, textcoords="offset points",
                        ha="center", fontsize=8, color=INK)  # fmt: skip
    ax.set_xscale("log")
    ax.set_xlim(4, 25000)
    ax.set_ylim(-0.9, 5.6)
    ax.set_yticks(range(len(names)), list(names.values())[::-1])
    ax.grid(axis="y")
    ax.grid(False, axis="x")
    ax.set_xlabel("Gap between bound and plan after 60 s (log scale)")
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.45, 1.2))
    save(figure, "cpsat_options")


def self_service() -> None:
    figure, (left, right) = plt.subplots(1, 2, figsize=(7.2, 2.7), width_ratios=(1.1, 1))
    labels = ["Household", "+ kin\ngroup", "+ age", "+ lan-\nguage", "+ wishes,\nconflicts"]
    bars(left, labels, list(field_shares().values()), TEAL, "{:.0f}%")
    left.tick_params(axis="x", labelsize=8.5)
    left.set_ylim(0, 112)
    left.set_title("Quality with part of the form")
    for known, color, marker, line, text in (
        (True, TEAL, "s", "-", "Organizer fills in the kin group"),
        (False, TERRACOTTA, "^", "--", "Kin group unknown"),
    ):
        mean = response_shares(known)
        x = [100 * rate for rate in mean]
        right.plot(x, list(mean.values()), line, color=color, marker=marker, label=text)
    right.set_xticks([70, 80, 90, 100])
    right.set_xlabel("Guests who answered, %")
    right.set_ylabel("Quality, %")
    right.set_title("Quality when guests do not answer")
    right.legend(loc="lower right", fontsize=8.5)
    figure.tight_layout(w_pad=2)
    save(figure, "self_service")


def replanning() -> None:
    d = read("replanning")
    new = d[d.budget == "new plan"].set_index("seed")
    old = d[d.budget != "new plan"].copy()
    old["share"] = 100 * old.objective / old.seed.map(new.objective)
    old["budget"] = old.budget.astype(float) * 100
    mean = old.groupby("budget").share.mean()
    figure, ax = plt.subplots(figsize=(4.6, 2.4))
    bars(ax, [f"{b:.0f}%" for b in mean.index], list(mean), TEAL, "{:.1f}%")
    ax.set_ylim(0, 110)
    ax.set_xlabel("Guests who may be moved")
    ax.set_title("Quality compared with a completely new plan")
    save(figure, "replanning")


def sparsification() -> None:
    d = read("sparsification")
    figure, axes = plt.subplots(1, 2, figsize=(7.2, 2.4), sharey=True)
    for ax, n in zip(axes, (200, 1000), strict=True):
        part = d[d.n == n]
        full = part[part.k == "all"].set_index("seed").objective
        share = 100 * part.objective / part.seed.map(full)
        ks = ["10", "20", "50", "all"]
        kept = part.groupby("k").kept.mean() * 100
        mean = share.groupby(part.k).mean()
        bars(ax, [f"{k}\n({kept[k]:.0f}%)" for k in ks], [mean[k] for k in ks], TEAL,
             "{:.1f}%")  # fmt: skip
        ax.set_title(f"{n:,} guests", pad=14)
        ax.set_xlabel("Neighbours kept per guest (share of the weight)")
    save(figure, "sparsification")


def rule_sets() -> None:
    """Left: every method under three sets of rules. Right: one slider of the constructor."""
    figure, (left, right) = plt.subplots(1, 2, figsize=(7.2, 2.9), width_ratios=(1.15, 1))
    table = rule_set_table(200)
    order = ["random", "greedy", "manual_rule", "cpsat", "tabu", "sa"]
    marks = zip(RULE_SETS.items(), ((TEAL, "s"), (OCHRE, "o"), (TERRACOTTA, "^")), strict=True)
    for (rules, label), (color, marker) in marks:
        values = [table.loc[rules, m] for m in order]
        left.plot(values, range(len(order)), marker, color=color, label=label, markersize=7)
    left.set_yticks(range(len(order)), [STYLE[m][0] for m in order])
    left.set_xlim(35, 103)
    left.set_xlabel("Quality, % of the best known plan")
    left.grid(axis="y")
    left.grid(False, axis="x")
    left.set_title("Six methods, three sets of rules", pad=38)
    left.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), fontsize=8, borderaxespad=0,
                labelspacing=0.2)  # fmt: skip
    slider = rule_strength_table()
    for column, color, marker, line, label in (
        ("value", OCHRE, "o", "-", "Value by the classic rules"),
        ("near", TEAL, "s", "-", "Elders at the front tables"),
    ):
        right.plot(slider.index, slider[column], line, color=color, marker=marker, label=label)
    right.set_ylim(0, 105)
    right.set_xticks(list(slider.index))
    right.set_xlabel("Points for an elder at the head table")
    right.set_ylabel("%")
    right.set_title("One slider of the constructor", pad=38)
    right.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), fontsize=8, borderaxespad=0,
                 labelspacing=0.2)  # fmt: skip
    figure.tight_layout(w_pad=2)
    save(figure, "rule_sets")


if __name__ == "__main__":
    FIGURES.mkdir(exist_ok=True)
    method_lines("share_of_best", "quality", "Quality, % of best known", False, 100)
    method_lines("runtime_s", "runtime", "Runtime, s (log scale)", True, 1)
    exactness()
    cpsat_options()
    self_service()
    replanning()
    sparsification()
    rule_sets()
