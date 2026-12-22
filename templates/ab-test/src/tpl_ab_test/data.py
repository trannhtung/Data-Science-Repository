"""Project-specific data access. Replace ``fetch_data`` with your own source."""

from pathlib import Path

import numpy as np
import pandas as pd
from ds_core import load_config, write_table

from tpl_ab_test.config import Config


def fetch_data(config_path: Path) -> None:
    """Write a simulated experiment to ``data.path``."""
    config = load_config(config_path, Config)
    write_table(make_demo_data(seed=config.seed), config_path.parent / config.data.path)


def make_demo_data(n: int = 6000, effect: float = 3.0, seed: int = 42) -> pd.DataFrame:
    """Simulate one row per user with a true additive revenue effect."""
    rng = np.random.default_rng(seed)
    treated = rng.random(n) < 0.5
    before = rng.gamma(4.0, 10.0, n)
    revenue = 10 + 0.8 * before + rng.normal(0, 12, n) + effect * treated
    return pd.DataFrame(
        {
            "user_id": np.arange(n),
            "variant": np.where(treated, "treatment", "control"),
            "revenue_before": before.round(2),
            "revenue": revenue.round(2),
            "converted": (rng.random(n) < 0.10 + 0.01 * treated).astype(int),
        }
    )
