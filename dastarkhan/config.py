"""Loads and validates config/default.yaml."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config" / "default.yaml"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class EventWeights(_Strict):
    same_kin: float = Field(ge=0)
    same_age: float = Field(ge=0)
    shared_language: float = Field(ge=0)
    sit_with: float = Field(ge=0)
    elder_prestige: float = Field(ge=0)
    include_maybe: bool


class ConferenceWeights(_Strict):
    topic_overlap: float = Field(ge=0)
    hire_match: float = Field(ge=0)
    partner_match: float = Field(ge=0)
    same_track: float = Field(ge=0)
    same_org_penalty: float = Field(ge=0)


class SAConfig(_Strict):
    iterations_per_unit: int = Field(gt=0)
    start_acceptance: float = Field(gt=0, lt=1)
    calibration_samples: int = Field(gt=0)
    final_temperature_ratio: float = Field(gt=0, lt=1)


class TabuConfig(_Strict):
    tenure: int = Field(ge=0)
    max_iterations: int = Field(gt=0)
    max_stagnation: int = Field(gt=0)


class CpSatConfig(_Strict):
    workers: int = Field(gt=0)
    all_pairs_up_to: int = Field(ge=0)
    sparsify_k: int | None = Field(gt=0)
    use_hint: bool
    break_symmetry: bool
    capacity_cuts: bool


class SolverConfig(_Strict):
    construction_attempts: int = Field(gt=0)
    sa: SAConfig
    tabu: TabuConfig
    cpsat: CpSatConfig


class Config(_Strict):
    event: EventWeights
    conference: ConferenceWeights
    solver: SolverConfig


def load_config(path: Path = DEFAULT_PATH) -> Config:
    return Config.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
