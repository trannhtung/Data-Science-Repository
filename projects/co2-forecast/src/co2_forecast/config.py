"""Configuration schema."""

from ds_core import StrictModel
from pydantic import Field


class DataConfig(StrictModel):
    path: str
    date_column: str
    target: str
    frequency: str


class ForecastConfig(StrictModel):
    horizon: int = Field(ge=1)
    season_length: int = Field(ge=1)
    selection_folds: int = Field(default=8, ge=3)
    test_folds: int = Field(default=6, ge=1)
    coverage: float = Field(default=0.8, gt=0, lt=1)


class Config(StrictModel):
    seed: int = 42
    data: DataConfig
    forecast: ForecastConfig
