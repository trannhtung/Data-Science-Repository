"""CLI: plan computes sample sizes, run analyzes the finished experiment."""

import sys

from ds_core import run_cli

from tpl_ab_test.data import fetch_data
from tpl_ab_test.pipeline import plan, run

if __name__ == "__main__":
    sys.exit(run_cli("tpl-ab-test", {"fetch-data": fetch_data, "plan": plan, "run": run}))
