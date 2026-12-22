"""Wisconsin breast cancer data, bundled with scikit-learn (no download needed)."""

from pathlib import Path

from ds_core import load_config, write_table
from sklearn.datasets import load_breast_cancer

from breast_cancer.config import Config


def fetch_data(config_path: Path) -> None:
    """Write 569 tumor samples with 30 numeric features to ``data.path``."""
    config = load_config(config_path, Config)
    bunch = load_breast_cancer(as_frame=True)
    df = bunch.data.rename(columns=lambda name: name.replace(" ", "_"))
    df["diagnosis"] = bunch.target.map(dict(enumerate(bunch.target_names)))
    write_table(df, config_path.parent / config.data.path)
