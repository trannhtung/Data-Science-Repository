import json
from pathlib import Path

import pytest
import yaml
from breast_cancer.data import fetch_data
from breast_cancer.pipeline import run

CONFIG = Path(__file__).parents[1] / "config.yaml"


def test_pipeline_end_to_end(tmp_path: Path) -> None:
    raw = yaml.safe_load(CONFIG.read_text())
    raw["model"]["candidates"] = ["linear"]
    raw["evaluation"]["n_resamples"] = 100
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(raw))
    fetch_data(path)
    metrics = json.loads((run(path) / "metrics.json").read_text())
    assert metrics["n_train"] + metrics["n_test"] == 569
    # 212 of 569 samples are malignant; guards against a flipped positive class.
    assert metrics["test"]["average_precision"]["baseline"]["value"] == pytest.approx(
        212 / 569, abs=0.01
    )
    assert metrics["test"]["roc_auc"]["difference"]["low"] > 0.3
