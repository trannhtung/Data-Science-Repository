"""Table I/O and content hashing."""

import hashlib
from pathlib import Path

import pandas as pd

from ds_core.errors import DsError


def read_table(path: Path) -> pd.DataFrame:
    """Read a CSV or Parquet file, chosen by suffix."""
    if not path.is_file():
        raise DsError(f"Data file not found: {path} (did you run `fetch-data`?)")
    match path.suffix.lower():
        case ".csv":
            return pd.read_csv(path)
        case ".parquet":
            return pd.read_parquet(path)
        case suffix:
            raise DsError(f"Unsupported file type {suffix!r}: {path}")


def write_table(df: pd.DataFrame, path: Path) -> None:
    """Write CSV or Parquet atomically: readers never see a half-written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    try:
        match path.suffix.lower():
            case ".csv":
                df.to_csv(tmp, index=False)
            case ".parquet":
                df.to_parquet(tmp, index=False)
            case suffix:
                raise DsError(f"Unsupported file type {suffix!r}: {path}")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def sha256_file(path: Path) -> str:
    """Hash a file in constant memory."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()
