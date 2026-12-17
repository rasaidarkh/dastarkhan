"""An upper bound on the objective that is cheap at any size.

Whatever the seating, unit u shares its table with at most (largest table - size[u]) other people.
So it collects at most the value of its best partners for that many seats (a fractional knapsack).
Each pair is counted from both sides, hence the half. The seat bonus is bounded by the best table.
"""

import numpy as np

from dastarkhan.model.units import UnitProblem


def combinatorial_bound(p: UnitProblem) -> float:
    """Valid for every feasible seating; in 1/1000 of a point."""
    value = np.where(p.conflict, 0, np.maximum(p.weight, 0)).astype(np.float64)
    order = np.argsort(-(value / p.size[None, :]), axis=1, kind="stable")
    sizes = p.size[order]
    values = np.take_along_axis(value, order, axis=1)
    room = (p.capacity.max() - p.size)[:, None]
    before = np.cumsum(sizes, axis=1) - sizes
    taken = np.clip((room - before) / sizes, 0.0, 1.0)
    partners = (values * taken).sum(axis=1)
    bonus = np.where(p.allowed, p.bonus, 0).max(axis=1)
    return float(partners.sum() / 2 + bonus.sum() + p.constant)
