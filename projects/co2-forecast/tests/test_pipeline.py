import json
from pathlib import Path

import pandas as pd
from co2_forecast.data import fetch_data
from co2_forecast.pipeline import run

CONFIG = Path(__file__).parents[1] / "config.yaml"


def test_pipeline_end_to_end(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG.read_text())
    fetch_data(path)
    result = run(path)
    metrics = json.loads((result / "metrics.json").read_text())
    test = metrics["test"]
    # A strongly trending series: ignoring the trend must be clearly worse.
    assert test[metrics["selected_model"]]["mae"] < 0.6 * test["seasonal_naive"]["mae"]
    assert len(pd.read_csv(result / "forecast.csv")) == 12
