"""CSV or Excel files -> validated rows -> instance. Errors name the row and the column."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import pandas as pd
from pydantic import BaseModel, ValidationError

from dastarkhan.adapters.conference import conference_instance
from dastarkhan.adapters.event_rsvp import event_instance
from dastarkhan.config import Config
from dastarkhan.model.instance import Instance, Mode
from dastarkhan.schemas import AttendeeRow, GuestRow, RuleRow, TableRow

Source = Path | IO[bytes]


class ImportProblems(ValueError):
    def __init__(self, problems: Sequence[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = list(problems)


def read_rows[Row: BaseModel](source: Source, schema: type[Row]) -> list[Row]:
    """Row numbers in messages match the spreadsheet: row 1 is the header."""
    name = str(getattr(source, "name", source))
    label = Path(name).name
    read = pd.read_excel if name.lower().endswith((".xlsx", ".xls")) else pd.read_csv
    frame = read(source, dtype=str, keep_default_na=False)
    rows, problems = [], []
    for number, record in enumerate(frame.to_dict("records"), start=2):
        cells = {str(k).strip(): v for k, v in record.items() if str(v).strip()}
        try:
            rows.append(schema.model_validate(cells))
        except ValidationError as error:
            problems += [f"{label}, row {number}, {_explain(dict(e))}" for e in error.errors()]
    if problems:
        raise ImportProblems(problems)
    return rows


def _explain(error: dict[str, Any]) -> str:
    column = f"column {error['loc'][0]}: " if error["loc"] else ""
    if error["type"] == "literal_error":
        allowed = error["ctx"]["expected"]
        return f"{column}'{error['input']}' is not allowed; allowed values: {allowed}"
    if error["type"] == "missing":
        return f"{column}a value is required"
    if error["type"] == "extra_forbidden":
        return f"{column}unknown column"
    return f"{column}{error['msg'].removeprefix('Value error, ')}"


@dataclass(frozen=True)
class Rows:
    """Validated input of one event, before it becomes an instance."""

    mode: Mode
    people: tuple[GuestRow, ...] | tuple[AttendeeRow, ...]
    tables: tuple[TableRow, ...]
    rules: tuple[RuleRow, ...]

    def instance(self, config: Config) -> tuple[Instance, list[str]]:
        if self.mode == "event":
            return event_instance(self.people, self.tables, self.rules, config.event)
        return conference_instance(self.people, self.tables, self.rules, config.conference), []


def load_rows(mode: Mode, people: Source, tables: Source, rules: Source | None) -> Rows:
    schema = GuestRow if mode == "event" else AttendeeRow
    return Rows(
        mode,
        tuple(read_rows(people, schema)),
        tuple(read_rows(tables, TableRow)),
        tuple(read_rows(rules, RuleRow)) if rules is not None else (),
    )


def load_instance(
    mode: Mode, people: Source, tables: Source, rules: Source | None, config: Config
) -> tuple[Instance, list[str]]:
    return load_rows(mode, people, tables, rules).instance(config)
