"""Project-specific data access. Replace ``fetch_data`` with your own source."""

from pathlib import Path

import pandas as pd
from ds_core import load_config, write_table

from tpl_data_pipeline.config import Config


def fetch_data(config_path: Path) -> None:
    """Write two order exports: the second one corrects an order and has a bad row."""
    config = load_config(config_path, Config)
    target = config_path.parent / config.incoming_dir
    for name, df in make_demo_data().items():
        write_table(df, target / name)


def make_demo_data() -> dict[str, pd.DataFrame]:
    """Create small, deterministic order exports."""
    n = 40
    first = pd.DataFrame(
        {
            "order_id": [f"A{i:03d}" for i in range(n)],
            "ordered_at": pd.date_range("2025-01-01", periods=n, freq="8h").astype(str),
            "updated_at": "2025-02-01 00:00:00",
            "amount": [f"{10 + i}.50" for i in range(n)],
            "currency": ["EUR" if i % 3 else "USD" for i in range(n)],
        }
    )
    correction = first.iloc[[0]].assign(amount="99.00", updated_at="2025-02-02 00:00:00")
    broken = first.iloc[[1]].assign(order_id="A999", amount="-5")
    second = pd.concat([correction, broken])
    return {"orders_2025-02-01.csv": first, "orders_2025-02-02.csv": second}
