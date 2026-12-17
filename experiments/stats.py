"""Summary tables and significance tests from results/final/bench.csv.

python -m experiments.stats
"""

import pandas as pd
from scipy.stats import wilcoxon

from experiments.common import FINAL

INSTANCE = ["mode", "scenario", "n", "seed"]
COMPARISONS = (("sa", "greedy"), ("sa", "manual_rule"), ("sa", "tabu"), ("sa", "cpsat"))


def load_bench() -> pd.DataFrame:
    """One row per run, plus two scale-free measures of quality.

    share_of_best: objective / best objective any method found for this instance
    gap_to_bound:  how far the proven upper bound is above the objective

    A run may end without a plan (status no_solution). It stays in the table with empty values.
    """
    runs = pd.read_csv(FINAL / "bench.csv")
    planned = runs.status != "no_solution"
    if (runs.violations[planned] != 0).any() or (runs.objective.isna() == planned).any():
        raise ValueError("bench.csv contains a plan that breaks a rule or has no score")
    by_instance = runs.groupby(INSTANCE)
    runs["best_known"] = by_instance.objective.transform("max")
    runs["instance_bound"] = by_instance.upper_bound.transform("min")
    runs["share_of_best"] = runs.objective / runs.best_known
    runs["gap_to_bound"] = runs.instance_bound / runs.objective - 1
    return runs


def summary(runs: pd.DataFrame) -> pd.DataFrame:
    columns = ["objective", "share_of_best", "runtime_s", "mean_satisfaction", "min_satisfaction"]
    columns += ["gap_to_bound", "same_group_pairs", "isolated"]
    table = runs.groupby(["mode", "n", "method"])[columns].agg(["mean", "std"])
    table.columns = [f"{a}_{b}" for a, b in table.columns]
    table["runs"] = runs.groupby(["mode", "n", "method"]).size()
    table["plans"] = runs.groupby(["mode", "n", "method"]).objective.count()
    table["proven_optimal"] = runs.groupby(["mode", "n", "method"]).status.agg(
        lambda s: int((s == "optimal").sum())
    )
    return table.reset_index()


def holm(p: pd.Series) -> pd.Series:
    """Holm's step-down correction."""
    order = p.sort_values().index
    steps = pd.Series(range(len(p), 0, -1), index=order)
    return (p[order] * steps).cummax().clip(upper=1.0).reindex(p.index)


def tests(runs: pd.DataFrame) -> pd.DataFrame:
    """Paired Wilcoxon signed-rank tests per mode and size.

    Five seeds alone cannot give p < 0.0625, so the pairs run over seeds and scenarios. Scenarios
    of one seed share the same people and are not fully independent.
    """
    wide = runs.pivot(index=INSTANCE, columns="method", values="share_of_best")
    rows = []
    for (mode, n), block in wide.groupby(["mode", "n"]):
        for a, b in COMPARISONS:
            difference = (block[a] - block[b]).dropna()
            if difference.empty:
                continue  # one method found no plan at all; summary.csv shows this as plans = 0
            p = wilcoxon(difference).pvalue if (difference != 0).any() else 1.0
            rows.append(
                {
                    "mode": mode,
                    "n": n,
                    "comparison": f"{a} - {b}",
                    "pairs": len(difference),
                    "mean_difference": difference.mean(),
                    "wins": int((difference > 1e-9).sum()),
                    "losses": int((difference < -1e-9).sum()),
                    "p": p,
                }
            )
    table = pd.DataFrame(rows)
    table["p_holm"] = holm(table.p)
    return table


if __name__ == "__main__":
    bench = load_bench()
    summary(bench).to_csv(FINAL / "summary.csv", index=False)
    tests(bench).to_csv(FINAL / "tests.csv", index=False)
