"""CLI: fetch-data creates the raw data, run executes the pipeline."""

import sys

from ds_core import run_cli

from breast_cancer.data import fetch_data
from breast_cancer.pipeline import run

if __name__ == "__main__":
    sys.exit(run_cli("breast-cancer", {"fetch-data": fetch_data, "run": run}))
