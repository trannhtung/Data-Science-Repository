"""Project-specific data access. Replace ``fetch_data`` with your own source."""

from pathlib import Path

import numpy as np
import pandas as pd
from ds_core import load_config, write_table

from tpl_timeseries_forecasting.config import Config


def fetch_data(config_path: Path) -> None:
    """Write a synthetic monthly demand series to ``data.path``."""
    config = load_config(config_path, Config)
    write_table(make_demo_data(seed=config.seed), config_path.parent / config.data.path)


def make_demo_data(n: int = 144, seed: int = 42) -> pd.DataFrame:
    """Simulate trend, yearly seasonality and autocorrelated noise."""
    rng = np.random.default_rng(seed)
    noise = np.zeros(n)
    for i in range(1, n):
        noise[i] = 0.6 * noise[i - 1] + rng.normal(0, 3)
    t = np.arange(n)
    demand = 200 + 0.8 * t + 25 * np.sin(2 * np.pi * t / 12) + noise
    dates = pd.date_range("2014-01-01", periods=n, freq="MS")
    return pd.DataFrame({"date": dates, "demand": demand.round(2)})
