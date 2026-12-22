"""CLI: fetch-data creates the raw data, run executes the pipeline."""

import sys

from ds_core import run_cli

from tpl_tabular_ml.data import fetch_data
from tpl_tabular_ml.pipeline import run

if __name__ == "__main__":
    sys.exit(run_cli("tpl-tabular-ml", {"fetch-data": fetch_data, "run": run}))
