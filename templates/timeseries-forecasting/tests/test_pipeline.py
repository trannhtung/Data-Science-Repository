import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from ds_core import DsError, load_config
from tpl_timeseries_forecasting.config import Config
from tpl_timeseries_forecasting.data import fetch_data, make_demo_data
from tpl_timeseries_forecasting.models import MODELS, seasonal_naive, seasonal_naive_drift
from tpl_timeseries_forecasting.pipeline import backtest, interval_width, load_series, run

CONFIG = Path(__file__).parents[1] / "config.yaml"


def make_config() -> Config:
    raw = load_config(CONFIG, Config).model_dump()
    raw["data"] |= {"date_column": "date", "target": "demand", "frequency": "MS"}
    raw["forecast"] |= {"horizon": 6, "season_length": 12, "selection_folds": 4, "test_folds": 3}
    return Config.model_validate(raw)


def test_pipeline_end_to_end(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG.read_text())
    fetch_data(path)
    result = run(path)
    metrics = json.loads((result / "metrics.json").read_text())
    assert metrics["selected_model"] in MODELS
    forecast = pd.read_csv(result / "forecast.csv")
    assert len(forecast) == load_config(path, Config).forecast.horizon
    assert (forecast["low"] < forecast["high"]).all()


@pytest.mark.parametrize("name", MODELS)
def test_forecasts_do_not_depend_on_the_future(name: str) -> None:
    config = make_config()
    series = load_series(make_demo_data(), config)
    horizon = config.forecast.horizon
    changed = series.copy()
    changed.iloc[-horizon:] += 1000  # touches the last fold only
    before, after = backtest(series, config), backtest(changed, config)
    a = before.loc[before["model"] == name, "forecast"].to_numpy()
    b = after.loc[after["model"] == name, "forecast"].to_numpy()
    np.testing.assert_array_equal(a, b)


def test_naive_models_by_hand() -> None:
    history = np.array([1.0, 2.0, 3.0, 5.0])
    np.testing.assert_array_equal(seasonal_naive(history, 3, 2), [3, 5, 3])
    np.testing.assert_array_equal(seasonal_naive_drift(history, 3, 2), [5.5, 7.5, 8])


@pytest.mark.parametrize("name", ["seasonal_naive_drift", "ridge_lags"])
def test_deterministic_series_is_extrapolated(name: str) -> None:
    t = np.arange(126)
    y = 2.0 * t + 10 * np.sin(2 * np.pi * t / 12)
    np.testing.assert_allclose(MODELS[name](y[:108], 18, 12), y[108:], atol=1e-6)


def test_selection_folds_precede_test_folds() -> None:
    config = make_config()
    results = backtest(load_series(make_demo_data(), config), config)
    dates = results.groupby("set")["date"]
    assert dates.max()["selection"] < dates.min()["test"]


def test_gaps_are_rejected() -> None:
    with pytest.raises(DsError, match="grid"):
        load_series(make_demo_data().drop(index=5), make_config())


def test_interval_width_is_conservative() -> None:
    assert interval_width(pd.Series(np.arange(1.0, 10.0)), 0.8) == 8.0
