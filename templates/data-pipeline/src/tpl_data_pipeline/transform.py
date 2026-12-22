"""Pure transformations without I/O, so every rule can be tested in isolation."""

import pandas as pd
from ds_core import DsError

COLUMNS = ["order_id", "ordered_at", "updated_at", "amount", "currency"]


def split_valid(
    raw: pd.DataFrame, currencies: tuple[str, ...]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Parse types and return (valid rows, rejected raw rows with reasons).

    ``raw`` holds strings only. Timestamps are interpreted as UTC.
    """
    if missing := sorted(set(COLUMNS) - set(raw.columns)):
        raise DsError(f"Columns missing in source: {missing}")
    raw = raw.reset_index(drop=True)
    parsed = raw.copy()
    parsed["order_id"] = raw["order_id"].str.strip()
    parsed["currency"] = raw["currency"].str.strip().str.upper()
    parsed["amount"] = pd.to_numeric(raw["amount"], errors="coerce")
    for column in ("ordered_at", "updated_at"):
        parsed[column] = pd.to_datetime(raw[column], errors="coerce", utc=True, format="ISO8601")

    rules = {
        "order_id missing": parsed["order_id"].isna() | (parsed["order_id"] == ""),
        "ordered_at invalid": parsed["ordered_at"].isna(),
        "updated_at invalid": parsed["updated_at"].isna(),
        "updated_at before ordered_at": parsed["updated_at"] < parsed["ordered_at"],
        "amount invalid or negative": ~parsed["amount"].between(0, float("inf"), inclusive="left"),
        "currency not allowed": ~parsed["currency"].isin(currencies),
    }
    violations = pd.DataFrame(rules).fillna(True).astype(bool)
    bad = violations.any(axis=1)
    reasons = ["; ".join(violations.columns[row]) for row in violations[bad].to_numpy(dtype=bool)]
    rejected = raw[bad].assign(reasons=reasons)
    return parsed[~bad].reset_index(drop=True), rejected.reset_index(drop=True)


def latest_version(orders: pd.DataFrame) -> pd.DataFrame:
    """Keep the most recently updated row per order; later files win ties."""
    return (
        orders.sort_values("updated_at", kind="stable")
        .drop_duplicates("order_id", keep="last")
        .sort_values("order_id")
        .reset_index(drop=True)
    )


def daily_revenue(orders: pd.DataFrame) -> pd.DataFrame:
    """Aggregate per UTC day and currency; currencies are never summed together."""
    return (
        orders.assign(date=orders["ordered_at"].dt.strftime("%Y-%m-%d"))
        .groupby(["date", "currency"], as_index=False)
        .agg(orders=("order_id", "size"), revenue=("amount", "sum"))
    )
