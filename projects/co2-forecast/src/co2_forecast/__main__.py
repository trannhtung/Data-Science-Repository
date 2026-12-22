"""CLI: fetch-data creates the raw data, run executes the pipeline."""

import sys

from ds_core import run_cli

from co2_forecast.data import fetch_data
from co2_forecast.pipeline import run

if __name__ == "__main__":
    sys.exit(run_cli("co2-forecast", {"fetch-data": fetch_data, "run": run}))
