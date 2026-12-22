import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from ds_core import (
    DsError,
    Run,
    StrictModel,
    bootstrap_ci,
    load_config,
    paired_bootstrap_ci,
    read_table,
    run_cli,
    write_table,
)


class Config(StrictModel):
    seed: int


def mean_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(y_true - y_pred))


def test_config_rejects_unknown_keys(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.write_text("seed: 1\nsede: 2\n")
    with pytest.raises(DsError, match="sede"):
        load_config(path, Config)


@pytest.mark.parametrize("suffix", ["csv", "parquet"])
def test_table_roundtrip(tmp_path: Path, suffix: str) -> None:
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    path = tmp_path / "nested" / f"table.{suffix}"
    write_table(df, path)
    pd.testing.assert_frame_equal(read_table(path), df)
    assert [p.name for p in path.parent.iterdir()] == [path.name]


def test_missing_file_is_expected_error(tmp_path: Path) -> None:
    with pytest.raises(DsError, match="fetch-data"):
        read_table(tmp_path / "missing.csv")


def test_bootstrap_coverage_is_close_to_nominal() -> None:
    rng = np.random.default_rng(1)
    hits = 0
    for seed in range(200):
        y = rng.normal(size=80)
        ci = bootstrap_ci(mean_error, y, np.zeros(80), n_resamples=300, seed=seed)
        hits += ci.low <= 0 <= ci.high
    assert 0.89 <= hits / 200 <= 0.99


def test_cluster_bootstrap_is_wider_for_dependent_rows() -> None:
    y = np.repeat(np.random.default_rng(0).normal(size=30), 20)
    zeros, groups = np.zeros_like(y), np.repeat(np.arange(30), 20)
    naive = bootstrap_ci(mean_error, y, zeros)
    cluster = bootstrap_ci(mean_error, y, zeros, groups=groups)
    assert (cluster.high - cluster.low) > 2 * (naive.high - naive.low)


def test_paired_bootstrap_of_identical_models_is_zero() -> None:
    y = np.arange(10.0)
    ci = paired_bootstrap_ci(mean_error, y, y + 1, y + 1)
    assert (ci.value, ci.low, ci.high) == (0, 0, 0)


def test_run_records_metadata(tmp_path: Path) -> None:
    data = tmp_path / "raw.csv"
    data.write_text("a\n1\n")
    run = Run.start(tmp_path, Config(seed=3), [data])
    meta = json.loads((run.path / "run.json").read_text())
    assert meta["config"] == {"seed": 3}
    assert len(meta["inputs"]["raw.csv"]) == 64
    with pytest.raises(ValueError, match="JSON"):
        run.save_json("bad.json", {"x": float("nan")})


def test_cli_maps_expected_errors_to_exit_code_2(tmp_path: Path) -> None:
    def fail(_: Path) -> None:
        raise DsError("nope")

    assert run_cli("demo", {"run": fail}, ["run"]) == 2
    assert run_cli("demo", {"run": lambda _: None}, ["run"]) == 0
