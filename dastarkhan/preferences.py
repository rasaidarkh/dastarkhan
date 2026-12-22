"""What the organizer of a toi wants, as data: the rule constructor.

Every preference is either worth points (soft) or always holds (hard). The classic set repeats
the fixed weights of config/default.yaml, so an event without own preferences is seated exactly
as before. A file with preferences is YAML and can be written by hand or by the organizer page.
"""

from pathlib import Path
from typing import Literal, get_args

import yaml
from pydantic import BaseModel, ConfigDict, Field

from dastarkhan.config import EventWeights
from dastarkhan.schemas import KinGroup

Effect = Literal["together", "apart"]
SIDES: tuple[KinGroup, ...] = get_args(KinGroup)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SideRule(_Strict):
    """People of side a with people of side b. With a == b: people of one side among themselves."""

    a: KinGroup
    b: KinGroup
    effect: Effect
    points: float = Field(gt=0)


class PairRule(_Strict):
    """Two named guests, by code or by name. Without points the rule always holds."""

    a: str = Field(min_length=1)
    b: str = Field(min_length=1)
    effect: Effect
    points: float | None = Field(default=None, gt=0)


class EventPreferences(_Strict):
    # points for a pair at one table
    sides: tuple[SideRule, ...] = ()
    same_age: float = Field(default=0, ge=0)
    shared_language: float = Field(default=0, ge=0)
    gender: Literal["free", "mixed", "together"] = "free"
    gender_points: float = Field(default=0, ge=0)
    wishes: float = Field(default=0, ge=0)  # a guest's own "sit with", per direction
    avoid: float = Field(default=0, ge=0)  # a guest's own "rather not", per direction; 0 = a note
    # families
    households: Literal["always", "prefer", "free"] = "always"
    household_points: float = Field(default=0, ge=0)
    spouses: Literal["always", "prefer", "free"] = "free"
    spouse_points: float = Field(default=0, ge=0)
    children: Literal["with_family", "kids_table", "free"] = "with_family"
    # seats: full points at the head table, falling to 0 at the last table
    elders_near_head: float = Field(default=0, ge=0)
    honoured_near_head: float = Field(default=0, ge=0)
    # named guests
    pairs: tuple[PairRule, ...] = ()
    include_maybe: bool = True  # reserve seats for guests who answered "maybe"


def classic(w: EventWeights) -> EventPreferences:
    """The fixed weights of the configuration, written as preferences."""
    own_side = [
        SideRule(a=side, b=side, effect="together", points=w.same_kin)
        for side in SIDES
        if side != "other" and w.same_kin > 0
    ]
    return EventPreferences(
        sides=tuple(own_side),
        same_age=w.same_age,
        shared_language=w.shared_language,
        wishes=w.sit_with,
        elders_near_head=w.elder_prestige,
        include_maybe=w.include_maybe,
    )


def mixed_in_laws(w: EventWeights) -> EventPreferences:
    """In-laws do not sit among themselves but with the relatives of the hosts."""
    base = classic(w)
    hosts: tuple[KinGroup, ...] = ("ozhurty", "nagashy")
    sides = [s for s in base.sides if s.a != "kudalar"]
    sides.append(SideRule(a="kudalar", b="kudalar", effect="apart", points=2))
    sides += [SideRule(a="kudalar", b=side, effect="together", points=2) for side in hosts]
    return base.model_copy(
        update={"sides": tuple(sides), "spouses": "always", "honoured_near_head": 2.0}
    )


def acquaintance(w: EventWeights) -> EventPreferences:
    """Everybody meets new people: no side sits among itself, men and women are mixed."""
    apart = [
        SideRule(a=side, b=side, effect="apart", points=1)
        for side in SIDES
        if side not in ("other", "couple")
    ]
    return EventPreferences(
        sides=tuple(apart),
        same_age=w.same_age,
        shared_language=2 * w.shared_language,
        gender="mixed",
        gender_points=1,
        wishes=w.sit_with,
        spouses="always",
        households="prefer",
        household_points=1,
        children="kids_table",
        elders_near_head=w.elder_prestige,
        honoured_near_head=w.elder_prestige,
        include_maybe=w.include_maybe,
    )


PRESETS = {
    "Classic toi: every side together": classic,
    "In-laws mixed with the hosts": mixed_in_laws,
    "Everybody meets new people": acquaintance,
}


def load_preferences(source: Path | str) -> EventPreferences:
    """From a file, or from YAML text."""
    text = source.read_text(encoding="utf-8") if isinstance(source, Path) else source
    return EventPreferences.model_validate(yaml.safe_load(text) or {})


def dump_preferences(prefs: EventPreferences) -> str:
    return yaml.safe_dump(prefs.model_dump(mode="json"), sort_keys=False, allow_unicode=True)
