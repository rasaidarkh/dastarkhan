"""Numbers quoted in the report and on the slides, computed from results/final/*.csv."""

import math
from functools import cache

import pandas as pd

from experiments.common import FINAL, make_instance

FIELD_ORDER = ("household", "+ kin group", "+ age", "+ language", "+ wishes and conflicts")
OPTION_ORDER = ("none", "hint", "symmetry", "cuts", "chosen", "all")


@cache
def read(name: str) -> pd.DataFrame:
    return pd.read_csv(FINAL / f"{name}.csv")


def ways_to_split(people: int, tables: int) -> str:
    """Number of ways to split people into equal unnamed tables, as a power of ten."""
    seats = people // tables
    log = math.lgamma(people + 1) - tables * math.lgamma(seats + 1) - math.lgamma(tables + 1)
    return f"10^{int(log / math.log(10))}"


def ways_in_full(people: int, tables: int) -> str:
    """The same number with all its digits."""
    seats, f = people // tables, math.factorial
    return str(f(people) // (f(seats) ** tables * f(tables)))


class Summary:
    """Access to summary.csv by mode, size and method."""

    def __init__(self) -> None:
        self.table = read("summary").set_index(["mode", "n", "method"])

    def __call__(self, mode: str, n: int, method: str, column: str) -> float:
        return float(self.table.loc[(mode, n, method), column])

    def sizes(self, mode: str) -> list[int]:
        return sorted(self.table.loc[mode].index.get_level_values("n").unique())

    def line(self, mode: str, method: str, column: str, factor: float = 1) -> list[float | None]:
        """One value per size; None where the method found no plan."""
        values = [factor * self(mode, n, method, column) for n in self.sizes(mode)]
        return [None if math.isnan(v) else v for v in values]

    def gain(self, mode: str, n: int, method: str, over: str) -> float:
        """Relative improvement of the mean objective, e.g. 0.1 for 10%."""
        new = self(mode, n, method, "objective_mean")
        return new / self(mode, n, over, "objective_mean") - 1


def checked_plans() -> int:
    """Plans of the main benchmark that the independent referee checked, all without violation."""
    plans = read("bench").dropna(subset="objective")
    if (plans.violations != 0).any():
        raise ValueError("a plan breaks a rule")
    return len(plans)


def runs_without_plan() -> int:
    return int(read("bench").objective.isna().sum())


def largest_always_proven(mode: str) -> int:
    """Largest size up to which the exact solver proved every instance of the exactness study."""
    d = read("exactness")
    proven = d[d["mode"] == mode].groupby("n").status.agg(lambda s: bool((s == "optimal").all()))
    sizes = []
    for n, ok in proven.sort_index().items():
        if not ok:
            break
        sizes.append(int(str(n)))
    return max(sizes)


def option_gap(mode: str, n: int) -> dict[str, float]:
    """Mean gap of the exact solver in percent for each set of improvements."""
    d = read("cpsat_options")
    gap = d[(d["mode"] == mode) & (d.n == n)].groupby("options").cpsat_gap.mean() * 100
    return {k: float(gap[k]) for k in OPTION_ORDER}


def field_shares() -> dict[str, float]:
    """Quality in percent when only the first fields of the form are known."""
    mean = read("fields").groupby("fields").objective.mean()
    return {f: float(100 * mean[f] / mean[FIELD_ORDER[-1]]) for f in FIELD_ORDER}


def response_shares(organizer_knows_kin: bool) -> dict[float, float]:
    """Quality in percent of complete data for each response rate."""
    d = read("response")
    full = d[d.rate == 1.0].groupby("seed").objective.mean()
    share = 100 * d.objective / d.seed.map(full)
    part = share[d.organizer_knows_kin == organizer_knows_kin]
    return {float(str(k)): float(v) for k, v in part.groupby(d.rate).mean().items()}


def replanning_table() -> pd.DataFrame:
    """Share of a completely new plan and people moved, for each budget."""
    d = read("replanning").copy()
    new = d[d.budget == "new plan"].set_index("seed").objective
    d["share"] = 100 * d.objective / d.seed.map(new)
    return d.groupby("budget")[["share", "moved"]].mean()


def sensitivity_table() -> pd.DataFrame:
    """People moved and points lost (percent) when one weight changes by half."""
    d = read("sensitivity").copy()
    d["loss"] = 100 * (1 - d.objective_after / d.objective_before)
    return d.groupby(["mode", "weight", "factor"])[["people_moved", "loss"]].mean()


def sparsification_table() -> pd.DataFrame:
    """Annealing on reduced instances: weight kept and quality, both in percent."""
    d = read("sparsification").copy()
    full = d[d.k == "all"].set_index(["n", "seed"]).objective
    d["share"] = [100 * o / full[n, s] for o, n, s in zip(d.objective, d.n, d.seed, strict=True)]
    d["kept"] *= 100
    return d.groupby(["n", "k"])[["kept", "share"]].mean()


def reduced_exact_behind() -> float:
    """Percent by which CP-SAT with 20 pairs per person stays behind annealing at 200 guests."""
    exact, d = read("sparsification_exact"), read("bench")
    same = (d["mode"] == "event") & (d.n == 200) & (d.scenario == "balanced") & (d.method == "sa")
    annealing = d[same & d.seed.isin(exact.seed)].objective.mean()
    return float(100 * (1 - exact[exact.k == "20"].objective.mean() / annealing))


def time_limit_gap() -> dict[tuple[str, int], float]:
    """Mean gap of the exact solver in percent by mode and time limit, 100 people."""
    gap = read("time_limit").groupby(["mode", "limit_s"]).cpsat_gap.mean() * 100
    return {(str(m), int(s)): float(gap[m, s]) for m, s in gap.index}


@cache
def colleague_pairs(n: int) -> float:
    """Mean number of pairs from the same organization in the conference instances."""
    total = 0
    for seed in range(1, 6):
        groups = pd.Series([p.group for p in make_instance("conference", n, seed).persons])
        counts = groups.value_counts()
        total += int((counts * (counts - 1) // 2).sum())
    return total / 5


RULE_SETS = {
    "classic": "Classic: every side together",
    "mixed_in_laws": "In-laws mixed with the hosts",
    "acquaintance": "Everybody meets new people",
}


def rule_set_plans() -> int:
    """Plans of the rule set study that the independent referee checked, all without violation."""
    plans = read("rule_sets").dropna(subset="objective")
    if (plans.violations != 0).any():
        raise ValueError("a plan breaks a rule")
    return len(plans)


def rule_set_table(n: int) -> pd.DataFrame:
    """One line per set of rules, means over the seeds.

    Quality of every method in percent of the best known plan, penalties in the instance, the
    exact solver's gap, the distance of annealing to the bound, and how the plan made by
    annealing keeps the rules. For the in-laws it is their largest group at one table.
    """
    d = read("rule_sets")
    d = d[d.n == n].copy()
    key = [d.rules, d.seed]
    d["share"] = 100 * d.objective / d.groupby(key).objective.transform("max")
    d["behind"] = 100 * (d.groupby(key).upper_bound.transform("min") / d.objective - 1)
    table = d.pivot_table(index="rules", columns="method", values="share")
    exact, sa = (d[d.method == m].groupby("rules") for m in ("cpsat", "sa"))
    table["penalty_pairs"] = sa.penalty_pairs.mean()
    table["pairs"] = sa.pairs.mean()
    table["cpsat_gap"] = 100 * exact.cpsat_gap.mean()
    table["proven"] = exact.status.agg(lambda s: int((s == "optimal").sum()))
    table["sa_behind_bound"] = sa.behind.mean()
    table["sa_runtime"] = sa.runtime_s.mean()
    table["cpsat_runtime"] = exact.runtime_s.mean()
    for column in ("spouses", "households", "children_kids_table", "elders_near", "honoured_near"):
        table[column] = 100 * sa[column].sum() / sa[f"{column}_of"].sum()
    table["in_laws_largest"] = sa.in_laws_largest.mean()
    table["in_laws"] = sa.in_laws_largest_of.mean()
    return table.loc[list(RULE_SETS)]


def rule_strength_table() -> pd.DataFrame:
    """By points for elders: elders at the front tables and the value by the classic rules, in %."""
    d = read("rule_strength").copy()
    if (d.violations != 0).any():
        raise ValueError("a plan breaks a rule")
    d["near"] = 100 * d.elders_near / d.elders
    d["value"] = 100 * d.classic_value / d.classic_best
    return d.groupby("strength")[["near", "value"]].mean()
