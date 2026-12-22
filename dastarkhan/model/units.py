"""The instance contracted to units (households), as matrices. All solvers work on this form.

A unit always moves as a whole, so must-together constraints hold by construction and the exact
model needs one variable per unit instead of equality constraints between people.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from dastarkhan.model.instance import Instance

IntArray = npt.NDArray[np.int64]
BoolArray = npt.NDArray[np.bool_]


@dataclass(frozen=True, slots=True)
class UnitProblem:
    units: tuple[tuple[int, ...], ...]
    size: IntArray  # [u]
    capacity: IntArray  # [t]
    weight: IntArray  # [u, v] symmetric net weight (gain minus penalty), zero diagonal
    bonus: IntArray  # [u, t]
    conflict: BoolArray  # [u, v] symmetric
    allowed: BoolArray  # [u, t] false where a fixed seat rules the table out
    constant: int  # pairs inside one unit always share a table

    @property
    def n_units(self) -> int:
        return len(self.units)

    @property
    def n_tables(self) -> int:
        return len(self.capacity)

    def value(self, assign: IntArray) -> int:
        """Objective of a complete unit assignment."""
        same = assign[:, None] == assign[None, :]
        pair_value = int(self.weight[same].sum()) // 2
        bonus_value = int(self.bonus[np.arange(self.n_units), assign].sum())
        return pair_value + bonus_value + self.constant

    def gains(self, assign: IntArray) -> IntArray:
        """gains[u, t]: value unit u gets from table t, given where the others sit."""
        members = np.zeros((self.n_units, self.n_tables), dtype=np.int64)
        members[np.arange(self.n_units), assign] = 1
        result: IntArray = self.weight @ members + self.bonus
        return result

    def to_persons(self, assign: Sequence[int] | IntArray) -> tuple[int, ...]:
        seat = [0] * int(self.size.sum())
        for u, unit in enumerate(self.units):
            for person in unit:
                seat[person] = int(assign[u])
        return tuple(seat)


def contract(ins: Instance) -> UnitProblem:
    n_units, n_tables = len(ins.units), len(ins.tables)
    unit_of = {person: u for u, unit in enumerate(ins.units) for person in unit}
    weight = np.zeros((n_units, n_units), dtype=np.int64)
    constant = 0
    for sign, pairs in ((1, ins.pairs), (-1, ins.penalties)):
        for i, j, w in pairs:
            u, v = unit_of[i], unit_of[j]
            if u == v:
                constant += sign * w
            else:
                weight[u, v] += sign * w
                weight[v, u] += sign * w
    bonus = np.zeros((n_units, n_tables), dtype=np.int64)
    for i, t, b in ins.seat_bonus:
        bonus[unit_of[i], t] += b
    conflict = np.zeros((n_units, n_units), dtype=np.bool_)
    for i, j in ins.conflicts:
        conflict[unit_of[i], unit_of[j]] = conflict[unit_of[j], unit_of[i]] = True
    size = np.array([len(u) for u in ins.units], dtype=np.int64)
    capacity = np.array([t.capacity for t in ins.tables], dtype=np.int64)
    allowed = size[:, None] <= capacity[None, :]
    for i, t in ins.fixed:
        only = np.zeros(n_tables, dtype=np.bool_)
        only[t] = True
        allowed[unit_of[i]] &= only
    for i, t in ins.banned:
        allowed[unit_of[i], t] = False
    return UnitProblem(ins.units, size, capacity, weight, bonus, conflict, allowed, constant)
