"""CLI: fetch-data creates the raw data, run executes the pipeline."""

import sys

from ds_core import run_cli

from tpl_data_pipeline.data import fetch_data
from tpl_data_pipeline.pipeline import run

if __name__ == "__main__":
    sys.exit(run_cli("tpl-data-pipeline", {"fetch-data": fetch_data, "run": run}))
