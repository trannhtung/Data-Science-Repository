"""Mauna Loa CO2 measurements, bundled with statsmodels (no download needed)."""

from pathlib import Path

from ds_core import load_config, write_table
from statsmodels.datasets import co2

from co2_forecast.config import Config


def fetch_data(config_path: Path) -> None:
    """Aggregate weekly measurements to monthly means and write them to ``data.path``.

    The series starts in 1965 because earlier years contain months without measurements.
    The last month is dropped, since it may be incomplete.
    """
    config = load_config(config_path, Config)
    weekly = co2.load_pandas().data["co2"]
    monthly = weekly.resample("MS").mean().loc["1965":].iloc[:-1]
    df = monthly.rename(config.data.target).rename_axis(config.data.date_column).reset_index()
    write_table(df, config_path.parent / config.data.path)
