"""Pipeline: extract -> validate -> quality gate -> deduplicate -> aggregate -> publish."""

import logging
from pathlib import Path

import pandas as pd
from ds_core import DsError, Run, load_config, write_table

from tpl_data_pipeline.config import Config
from tpl_data_pipeline.transform import COLUMNS, daily_revenue, latest_version, split_valid

logger = logging.getLogger(__name__)


def extract(files: list[Path]) -> pd.DataFrame:
    """Read all files as strings, so that parsing errors stay visible."""
    frames = []
    for path in files:
        df = pd.read_csv(path, dtype=str)
        if missing := sorted(set(COLUMNS) - set(df.columns)):
            raise DsError(f"{path.name}: missing columns {missing}")
        frames.append(df[COLUMNS].assign(source_file=path.name))
    return pd.concat(frames, ignore_index=True)


def run(config_path: Path) -> Path:
    """Rebuild all outputs from the raw files and return the run directory.

    A full rebuild makes the pipeline idempotent: the same input gives the same output.
    """
    config = load_config(config_path, Config)
    root = config_path.parent
    files = sorted((root / config.incoming_dir).glob("*.csv"))
    if not files:
        raise DsError(f"No CSV files in {config.incoming_dir} (did you run `fetch-data`?)")

    raw = extract(files)
    if raw.empty:
        raise DsError("Source files contain no rows")
    valid, rejected = split_valid(raw, config.currencies)
    share = len(rejected) / len(raw)

    result = Run.start(root, config, files)
    write_table(rejected, result.path / "rejected.csv")
    passed = share <= config.max_reject_share and not valid.empty
    orders = latest_version(valid)
    result.save_json(
        "metrics.json",
        {
            "rows_read": len(raw),
            "rows_rejected": len(rejected),
            "reject_share": share,
            "rows_superseded": len(valid) - len(orders),
            "rows_published": len(orders) if passed else 0,
            "passed_quality_gate": passed,
        },
    )
    if not passed:
        raise DsError(
            f"Quality gate failed: {share:.1%} of rows rejected "
            f"(limit {config.max_reject_share:.1%}). Nothing published, see {result.path}"
        )

    output = root / config.output_dir
    write_table(orders, output / "orders.parquet")
    write_table(daily_revenue(orders), output / "daily_revenue.parquet")
    logger.info("Published %d orders, rejected %d rows", len(orders), len(rejected))
    return result.path
