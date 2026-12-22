import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from ds_core import DsError, load_config, write_table
from scipy import stats
from tpl_ab_test.config import Config, MetricConfig
from tpl_ab_test.data import make_demo_data
from tpl_ab_test.pipeline import decide, plan, run, validate
from tpl_ab_test.stats import Effect, cuped, holm, required_sample_size, srm_p_value, welch

CONFIG = Path(__file__).parents[1] / "config.yaml"


def setup_project(tmp_path: Path, df: pd.DataFrame) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG.read_text())
    write_table(df, tmp_path / "data/raw.csv")
    return path


def test_pipeline_recovers_true_effect(tmp_path: Path) -> None:
    path = setup_project(tmp_path, make_demo_data(effect=3.0))
    metrics = json.loads((run(path) / "metrics.json").read_text())
    revenue = metrics["metrics"]["revenue"]
    assert metrics["srm"]["passed"]
    assert revenue["low"] < 3.0 < revenue["high"]
    assert set(plan(path)) == {"revenue", "converted"}


def test_sample_ratio_mismatch_blocks_decision(tmp_path: Path) -> None:
    df = make_demo_data()
    lost = df[df["variant"] == "treatment"].index[:400]
    path = setup_project(tmp_path, df.drop(index=lost))
    metrics = json.loads((run(path) / "metrics.json").read_text())
    assert metrics["decision"].startswith("No decision")


def test_false_positive_rate_with_cuped() -> None:
    rng = np.random.default_rng(0)
    rejected = 0
    for _ in range(2000):
        x = rng.normal(size=200)
        y = cuped(x + rng.normal(size=200), x)
        rejected += welch(y[:100], y[100:], 0.05).p_value < 0.05
    assert 0.035 <= rejected / 2000 <= 0.065


def test_planned_sample_size_reaches_power() -> None:
    n_control, n_treatment = required_sample_size(4.0, 0.5, 0.05, 0.8, 0.5)
    assert n_control == n_treatment
    rng = np.random.default_rng(0)
    hits = [
        welch(rng.normal(0, 2, n_control), rng.normal(0.5, 2, n_treatment), 0.05).p_value < 0.05
        for _ in range(2000)
    ]
    assert 0.77 <= np.mean(hits) <= 0.83


def test_cuped_reduces_variance() -> None:
    df = make_demo_data()
    y, x = df["revenue"].to_numpy(), df["revenue_before"].to_numpy()
    assert cuped(y, x).var() < 0.6 * y.var()


def test_holm_matches_known_example() -> None:
    np.testing.assert_allclose(holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
    assert holm([]) == []


def test_srm_matches_scipy() -> None:
    assert srm_p_value(500, 500, 0.5) == 1.0
    assert srm_p_value(450, 550, 0.5) == stats.binomtest(550, 1000, 0.5).pvalue


@pytest.mark.parametrize(
    ("low", "high", "higher_is_better", "expected"),
    [
        (2.5, 4, True, "at least as large"),
        (0.5, 4, True, "may be smaller"),
        (-4, -0.5, True, "Deterioration"),
        (-4, -2.5, False, "at least as large"),
        (-1, 1, True, "ruled out"),
        (-1, 4, True, "Inconclusive"),
    ],
)
def test_decision(low: float, high: float, higher_is_better: bool, expected: str) -> None:
    metric = MetricConfig(name="m", higher_is_better=higher_is_better, min_effect=2)
    assert expected in decide(Effect(0, 0, 0, low, high, 0), metric)


def test_multiple_rows_per_unit_are_rejected() -> None:
    df = make_demo_data(200)
    with pytest.raises(DsError, match="randomization unit"):
        validate(pd.concat([df, df.head(3)]), load_config(CONFIG, Config))
