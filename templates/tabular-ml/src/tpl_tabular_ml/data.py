"""Project-specific data access. Replace ``fetch_data`` with your own source."""

from pathlib import Path

import numpy as np
import pandas as pd
from ds_core import load_config, write_table

from tpl_tabular_ml.config import Config


def fetch_data(config_path: Path) -> None:
    """Write a synthetic churn dataset to ``data.path``."""
    config = load_config(config_path, Config)
    write_table(make_demo_data(seed=config.seed), config_path.parent / config.data.path)


def make_demo_data(n: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Simulate customers whose churn depends on tenure, tickets and plan."""
    rng = np.random.default_rng(seed)
    tenure = rng.gamma(2.0, 12.0, n)
    tickets = rng.poisson(1.2, n)
    plan = rng.choice(["basic", "plus", "pro"], n, p=[0.5, 0.3, 0.2])
    logit = -0.6 - 0.05 * tenure + 0.6 * tickets + 0.8 * (plan == "basic")
    churned = rng.random(n) < 1 / (1 + np.exp(-logit))
    spend = rng.lognormal(3.5, 0.4, n)
    spend[rng.random(n) < 0.05] = np.nan
    return pd.DataFrame(
        {
            "customer_id": np.arange(n),
            "tenure_months": tenure.round(1),
            "support_tickets": tickets,
            "plan": plan,
            "monthly_spend": spend.round(2),
            "churned": churned.astype(int),
        }
    )
