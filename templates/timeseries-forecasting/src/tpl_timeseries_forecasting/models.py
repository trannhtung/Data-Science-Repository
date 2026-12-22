"""Forecasting models. Each one maps a history to ``horizon`` future values."""

from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

type Array = NDArray[np.float64]
type Forecaster = Callable[[Array, int, int], Array]

REFERENCE = "seasonal_naive"


def naive(history: Array, horizon: int, season: int) -> Array:
    """Repeat the last value."""
    return np.full(horizon, history[-1])


def seasonal_naive(history: Array, horizon: int, season: int) -> Array:
    """Repeat the last season."""
    return np.resize(history[-season:], horizon)


def seasonal_naive_drift(history: Array, horizon: int, season: int) -> Array:
    """Repeat the last season and add the average change over the last season."""
    drift = np.mean(history[-season:] - history[-2 * season : -season]) / season
    seasons_ahead = np.arange(horizon) // season + 1
    return seasonal_naive(history, horizon, season) + drift * season * seasons_ahead


def ridge_lags(history: Array, horizon: int, season: int) -> Array:
    """Direct multi-step ridge regression on seasonal differences.

    One model per step. Features at origin t use values up to t only. Modelling the
    difference to the same period one season earlier removes trend and seasonality.
    """
    diff = history[season:] - history[:-season]
    n_lags = min(season, 12, len(diff) // 4)
    if n_lags < 1 or len(diff) - n_lags - horizon < 10:
        raise ValueError("History too short for ridge_lags")
    windows = np.lib.stride_tricks.sliding_window_view(diff, n_lags)  # row i ends at i+n_lags-1

    extended = list(history)
    for step in range(1, horizon + 1):
        x, y = windows[:-step], diff[n_lags - 1 + step :]
        model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 4, 13)))
        model.fit(x, y)
        anchor = extended[len(history) + step - 1 - season]
        extended.append(anchor + float(model.predict(windows[-1:])[0]))
    return np.asarray(extended[len(history) :])


MODELS: dict[str, Forecaster] = {
    "naive": naive,
    REFERENCE: seasonal_naive,
    "seasonal_naive_drift": seasonal_naive_drift,
    "ridge_lags": ridge_lags,
}
