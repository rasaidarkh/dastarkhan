"""Quality measures that describe a seating from the guests' point of view."""

from collections import Counter
from collections.abc import Sequence

import numpy as np
import numpy.typing as npt

from dastarkhan.model.instance import Instance


def best_possible(ins: Instance) -> npt.NDArray[np.int64]:
    """Per person: total weight of the best table mates that fit at the largest table."""
    partners: list[list[int]] = [[] for _ in ins.persons]
    for i, j, w in ins.pairs:
        partners[i].append(w)
        partners[j].append(w)
    seats = max(t.capacity for t in ins.tables) - 1
    return np.array([sum(sorted(p, reverse=True)[:seats]) for p in partners], dtype=np.int64)


def satisfaction(ins: Instance, seat: Sequence[int]) -> npt.NDArray[np.float64]:
    """Achieved share of best_possible per person. People without any preference are left out."""
    achieved = np.zeros(len(ins.persons))
    for i, j, w in ins.pairs:
        if seat[i] == seat[j]:
            achieved[i] += w
            achieved[j] += w
    best = best_possible(ins)
    return achieved[best > 0] / best[best > 0]


def same_group_pairs(ins: Instance, seat: Sequence[int]) -> int:
    """Pairs from one group at one table: colleagues in conference mode (fewer is better)."""
    cells = Counter((p.group, t) for p, t in zip(ins.persons, seat, strict=True))
    return sum(c * (c - 1) // 2 for c in cells.values())


def isolated(ins: Instance, seat: Sequence[int]) -> int:
    """People without anybody from their kin group at the table, although others exist."""
    groups = Counter(p.group for p in ins.persons)
    cells = Counter((p.group, t) for p, t in zip(ins.persons, seat, strict=True))
    skip = ("other", "couple")
    return sum(
        cells[p.group, t] == 1 and groups[p.group] > 1 and p.group not in skip
        for p, t in zip(ins.persons, seat, strict=True)
    )
