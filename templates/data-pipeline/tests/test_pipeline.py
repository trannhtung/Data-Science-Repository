import json
from pathlib import Path

import pandas as pd
import pytest
from ds_core import DsError, read_table, sha256_file
from tpl_data_pipeline.data import fetch_data
from tpl_data_pipeline.pipeline import run
from tpl_data_pipeline.transform import daily_revenue, latest_version, split_valid

CONFIG = Path(__file__).parents[1] / "config.yaml"
GOOD = {
    "order_id": "1",
    "ordered_at": "2025-01-01 10:00:00",
    "updated_at": "2025-01-01 11:00:00",
    "amount": "5",
    "currency": "eur",
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(CONFIG.read_text())
    fetch_data(path)
    return path


def test_pipeline_end_to_end_and_idempotent(project: Path) -> None:
    result = run(project)
    metrics = json.loads((result / "metrics.json").read_text())
    assert metrics["rows_read"] == 42
    assert metrics["rows_rejected"] == 1
    assert metrics["rows_superseded"] == 1
    assert metrics["rows_published"] == 40

    published = project.parent / "data/published"
    orders = read_table(published / "orders.parquet").set_index("order_id")
    assert orders.loc["A000", "amount"] == 99.0
    daily = read_table(published / "daily_revenue.parquet")
    assert daily["revenue"].sum() == pytest.approx(orders["amount"].sum())

    before = {p.name: sha256_file(p) for p in published.iterdir()}
    run(project)
    assert {p.name: sha256_file(p) for p in published.iterdir()} == before


def test_quality_gate_keeps_previous_output(project: Path) -> None:
    run(project)
    target = project.parent / "data/published/orders.parquet"
    before = sha256_file(target)
    pd.DataFrame([GOOD | {"amount": "abc"}] * 20).to_csv(
        project.parent / "data/incoming/orders_2025-02-03.csv", index=False
    )
    with pytest.raises(DsError, match="Quality gate"):
        run(project)
    assert sha256_file(target) == before


@pytest.mark.parametrize(
    ("column", "value", "reason"),
    [
        ("order_id", None, "order_id missing"),
        ("order_id", " ", "order_id missing"),
        ("ordered_at", "31.12.2025", "ordered_at invalid"),
        ("updated_at", "2024-01-01", "updated_at before ordered_at"),
        ("amount", "-1", "amount invalid or negative"),
        ("amount", "inf", "amount invalid or negative"),
        ("amount", None, "amount invalid or negative"),
        ("currency", "GBP", "currency not allowed"),
        ("currency", None, "currency not allowed"),
    ],
)
def test_invalid_rows_are_rejected(column: str, value: str | None, reason: str) -> None:
    raw = pd.DataFrame([GOOD, GOOD | {"order_id": "2"} | {column: value}])
    valid, rejected = split_valid(raw, ("EUR",))
    assert len(valid) == 1
    assert reason in rejected.loc[0, "reasons"]


def test_all_valid_rows() -> None:
    valid, rejected = split_valid(pd.DataFrame([GOOD]), ("EUR",))
    assert rejected.empty
    assert valid.loc[0, "currency"] == "EUR"
    assert latest_version(valid)["order_id"].tolist() == ["1"]
    assert daily_revenue(valid)["date"].tolist() == ["2025-01-01"]
