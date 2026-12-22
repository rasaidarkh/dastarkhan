"""Names for the report and the slides, read from config/team.yaml."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, TypeAdapter

FILE = Path(__file__).resolve().parents[1] / "config" / "team.yaml"


class Member(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    id: str
    speaker: Literal["A", "B", "C", "D"]
    area: str = ""
    final: str = ""
    report: str = ""
    modules: str = ""
    slides: str = ""


TEAM = TypeAdapter(list[Member]).validate_python(
    yaml.safe_load(FILE.read_text(encoding="utf-8"))["members"]
)
SPEAKERS = {m.speaker: m.name for m in TEAM}
if len(SPEAKERS) != len(TEAM):
    raise ValueError(f"{FILE}: every member needs a different speaker letter")
