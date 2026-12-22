import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
import yaml
from ds_core import DsError, load_config
from tpl_tabular_ml.config import Config
from tpl_tabular_ml.data import make_demo_data
from tpl_tabular_ml.pipeline import run
from tpl_tabular_ml.preparation import cv_splits, holdout_split, leakage_suspects, prepare


def make_config(**changes: dict[str, Any]) -> Config:
    raw: dict[str, Any] = {
        "seed": 0,
        "data": {
            "path": "data/raw.csv",
            "target": "churned",
            "task": "binary",
            "drop_columns": ["customer_id"],
        },
        "split": {"strategy": "random", "cv_folds": 3},
        "model": {"candidates": ["linear"], "metric": "roc_auc"},
        "evaluation": {"n_resamples": 100},
    }
    for section, values in changes.items():
        raw[section] = raw[section] | values
    return Config.model_validate(raw)


def execute(tmp_path: Path, df: pd.DataFrame, config: Config) -> dict[str, Any]:
    (tmp_path / "data").mkdir()
    df.to_csv(tmp_path / "data/raw.csv", index=False)
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(config.model_dump(mode="json")))
    result = run(path)
    assert {p.name for p in result.iterdir()} == {
        "metrics.json",
        "model.joblib",
        "report.md",
        "run.json",
    }
    return json.loads((result / "metrics.json").read_text())


def test_binary_pipeline_beats_baseline(tmp_path: Path) -> None:
    metrics = execute(tmp_path, make_demo_data(800), make_config())
    assert metrics["test"]["roc_auc"]["difference"]["low"] > 0


def test_model_does_not_beat_baseline_on_noise(tmp_path: Path) -> None:
    df = make_demo_data(800)
    df["churned"] = np.random.default_rng(5).permutation(df["churned"])
    metrics = execute(tmp_path, df, make_config())
    assert abs(metrics["test"]["roc_auc"]["model"]["value"] - 0.5) < 0.12


def test_regression_pipeline(tmp_path: Path) -> None:
    df = make_demo_data(500).dropna()
    df["value"] = 3 * df["tenure_months"] + np.random.default_rng(0).normal(0, 5, len(df))
    config = make_config(
        data={"target": "value", "task": "regression"},
        model={"candidates": ["linear", "hist_gradient_boosting"], "metric": "mae"},
    )
    assert execute(tmp_path, df, config)["selected_model"] == "linear"


def test_group_split_keeps_groups_together() -> None:
    df = make_demo_data(600).assign(household=np.arange(600) // 4)
    config = make_config(data={"group_column": "household"}, split={"strategy": "group"})
    dataset = prepare(df, config)
    assert dataset.groups is not None
    train, test = holdout_split(dataset, config)
    for a, b in [(train, test), *cv_splits(dataset, train, config)]:
        assert not set(dataset.groups[a]) & set(dataset.groups[b])


def test_time_split_never_trains_on_the_future() -> None:
    df = make_demo_data(600)
    days = np.random.default_rng(0).integers(0, 60, 600)
    df["date"] = pd.Timestamp("2025-01-01") + pd.to_timedelta(days, unit="D")
    config = make_config(data={"time_column": "date"}, split={"strategy": "time"})
    dataset = prepare(df, config)
    assert dataset.time is not None
    train, test = holdout_split(dataset, config)
    for a, b in [(train, test), *cv_splits(dataset, train, config)]:
        assert dataset.time.iloc[a].max() < dataset.time.iloc[b].min()


def test_leakage_heuristic_flags_copied_target() -> None:
    df = make_demo_data(300)
    df["cancellation_fee"] = df["churned"] * 10.0
    config = make_config()
    dataset = prepare(df, config)
    assert leakage_suspects(dataset, np.arange(300), config) == ["cancellation_fee"]


def test_invalid_data_is_rejected() -> None:
    df = make_demo_data(100)
    with pytest.raises(DsError, match="duplicate"):
        prepare(pd.concat([df, df.head(1)]), make_config())
    with pytest.raises(DsError, match="missing in data"):
        prepare(df.drop(columns="churned"), make_config())


def test_metric_must_fit_task() -> None:
    with pytest.raises(ValueError, match="does not fit"):
        make_config(model={"metric": "mae"})


def test_shipped_config_is_valid() -> None:
    load_config(Path(__file__).parents[1] / "config.yaml", Config)
