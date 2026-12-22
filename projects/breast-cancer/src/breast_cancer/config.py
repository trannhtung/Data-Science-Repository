"""Configuration schema."""

from typing import Literal, Self

from ds_core import StrictModel
from pydantic import Field, model_validator

BINARY_METRICS = ("roc_auc", "average_precision", "brier")
REGRESSION_METRICS = ("mae", "rmse", "r2")


class DataConfig(StrictModel):
    path: str
    target: str
    task: Literal["binary", "regression"]
    positive_label: bool | int | str = 1
    drop_columns: tuple[str, ...] = ()
    group_column: str | None = None
    time_column: str | None = None


class SplitConfig(StrictModel):
    strategy: Literal["random", "group", "time"] = "random"
    test_size: float = Field(default=0.2, gt=0, lt=0.5)
    cv_folds: int = Field(default=5, ge=2)


class ModelConfig(StrictModel):
    candidates: tuple[Literal["linear", "hist_gradient_boosting"], ...] = Field(min_length=1)
    metric: Literal["roc_auc", "average_precision", "brier", "mae", "rmse", "r2"]


class EvaluationConfig(StrictModel):
    n_resamples: int = Field(default=1000, ge=100)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)


class Config(StrictModel):
    seed: int = 42
    data: DataConfig
    split: SplitConfig = SplitConfig()
    model: ModelConfig
    evaluation: EvaluationConfig = EvaluationConfig()

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        allowed = BINARY_METRICS if self.data.task == "binary" else REGRESSION_METRICS
        if self.model.metric not in allowed:
            raise ValueError(f"metric {self.model.metric!r} does not fit task {self.data.task!r}")
        if self.split.strategy == "group" and self.data.group_column is None:
            raise ValueError("strategy 'group' needs data.group_column")
        if self.split.strategy == "time" and self.data.time_column is None:
            raise ValueError("strategy 'time' needs data.time_column")
        return self
