"""Configuration schema."""

from typing import Self

from ds_core import StrictModel
from pydantic import Field, model_validator


class DataConfig(StrictModel):
    path: str
    unit_column: str
    variant_column: str
    control: str
    treatment: str
    expected_treatment_share: float = Field(default=0.5, gt=0, lt=1)


class MetricConfig(StrictModel):
    name: str
    higher_is_better: bool = True
    min_effect: float = Field(gt=0)
    covariate: str | None = None


class Config(StrictModel):
    seed: int = 42
    data: DataConfig
    alpha: float = Field(default=0.05, gt=0, lt=0.5)
    power: float = Field(default=0.8, gt=0.5, lt=1)
    srm_alpha: float = Field(default=0.001, gt=0, lt=0.05)
    primary: MetricConfig
    secondary: tuple[MetricConfig, ...] = ()

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        names = [m.name for m in (self.primary, *self.secondary)]
        if len(names) != len(set(names)):
            raise ValueError("metric names must be unique")
        if self.data.control == self.data.treatment:
            raise ValueError("control and treatment must differ")
        return self
