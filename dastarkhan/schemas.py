"""One pydantic model per input table. Field names are the CSV column names."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def _split_codes(value: Any) -> Any:
    """CSV cells hold lists as 'G1;G2'."""
    if value is None:
        return ()
    if isinstance(value, str):
        return tuple(part.strip() for part in value.split(";") if part.strip())
    return value


def _plain_dash(value: Any) -> Any:
    return value.replace("–", "-") if isinstance(value, str) else value


Codes = Annotated[tuple[str, ...], BeforeValidator(_split_codes)]
AgeGroup = Annotated[Literal["0-17", "18-35", "36-55", "56+"], BeforeValidator(_plain_dash)]
KinGroup = Literal[
    "ozhurty", "nagashy", "kudalar", "friends", "colleagues", "schoolmates", "other", "couple"
]


class _Row(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class GuestRow(_Row):
    """Mode A: one guest, from the RSVP form or from the organizer's own list.

    The form always asks for the language. Only the non-response experiment sets it to None.
    The last four columns are filled in by the organizer, never by the form.
    """

    guest_id: str = Field(min_length=1)
    attending: Literal["yes", "no", "maybe"]
    companions: int | None = Field(default=None, ge=0, le=4)
    language: Literal["kk", "ru", "kk_ru"] | None
    kin_group: KinGroup
    age_group: AgeGroup | None = None
    household_id: str | None = None
    sit_with: Codes = Field(default=(), max_length=3)
    avoid: Codes = Field(default=(), max_length=3)
    name: str | None = None
    gender: Literal["m", "f"] | None = None
    spouse: str | None = None  # code or name of the husband or wife
    honoured: bool = False

    @model_validator(mode="after")
    def _companions_given(self) -> "GuestRow":
        if self.attending == "yes" and self.companions is None:
            raise ValueError("companions is required when attending is 'yes'")
        return self


class AttendeeRow(_Row):
    """Mode B: one registration profile."""

    attendee_id: str = Field(min_length=1)
    organization: str = Field(min_length=1)
    role: Literal["attendee", "speaker", "moderator", "sponsor", "organizer"]
    topics: Codes = Field(default=(), max_length=5)
    session_track: str | None = None
    goal: Literal["learn", "hire", "partner", "mentor", "none"] = "none"
    language: Literal["kk", "ru", "en"] | None = None


class TableRow(_Row):
    table_id: str = Field(min_length=1)
    capacity: int = Field(gt=0)
    prestige: int = Field(ge=1)
    kids: bool = False  # a children's table; used only if the organizer asks for one


class RuleRow(_Row):
    """Organizer exception. `a` is a person (or an organization), `b` a person or a table."""

    rule: Literal["conflict", "must_together", "fixed_table", "host_table", "separate_organization"]
    a: str = Field(min_length=1)
    b: str | None = None

    @model_validator(mode="after")
    def _b_given(self) -> "RuleRow":
        if self.rule != "separate_organization" and self.b is None:
            raise ValueError(f"b is required for rule '{self.rule}'")
        return self
