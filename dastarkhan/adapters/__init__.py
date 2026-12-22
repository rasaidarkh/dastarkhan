"""Turn input rows into an Instance."""

from collections.abc import Iterable, Mapping

from dastarkhan.model.instance import InstanceError, Pair, Table
from dastarkhan.schemas import RuleRow, TableRow


def to_tables(rows: Iterable[TableRow]) -> tuple[Table, ...]:
    return tuple(Table(r.table_id, r.capacity, r.prestige, r.kids) for r in rows)


def split_rules(
    rules: Iterable[RuleRow], person: Mapping[str, int], table: Mapping[str, int]
) -> tuple[list[Pair], list[Pair], list[Pair]]:
    """Resolve codes to indices: (conflicts, must-together, fixed seats)."""
    conflicts: list[Pair] = []
    together: list[Pair] = []
    fixed: list[Pair] = []
    for n, rule in enumerate(rules, start=2):  # row 1 is the CSV header
        if rule.rule == "separate_organization":
            continue
        seat_rule = rule.rule in ("fixed_table", "host_table")
        target = table if seat_rule else person
        for column, code, known in (("a", rule.a, person), ("b", rule.b or "", target)):
            if code not in known:
                raise InstanceError(f"rules row {n}, column {column}: unknown code '{code}'")
        pair = (person[rule.a], target[rule.b or ""])
        if not seat_rule and pair[0] == pair[1]:
            raise InstanceError(f"rules row {n}: '{rule.a}' is paired with itself")
        {"conflict": conflicts, "must_together": together}.get(rule.rule, fixed).append(pair)
    return conflicts, together, fixed
