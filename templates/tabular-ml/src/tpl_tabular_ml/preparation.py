"""Validation, feature preparation and splitting."""

import logging
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import pandas as pd
from ds_core import DsError
from numpy.typing import NDArray
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import (
    GroupKFold,
    GroupShuffleSplit,
    KFold,
    StratifiedGroupKFold,
    StratifiedKFold,
    TimeSeriesSplit,
    train_test_split,
)

from tpl_tabular_ml.config import Config

logger = logging.getLogger(__name__)

type Indices = NDArray[np.intp]

_LEAKAGE_THRESHOLD = 0.98


@dataclass(frozen=True)
class Dataset:
    """Model-ready data. Rows are sorted by time if a time column is configured."""

    features: pd.DataFrame
    target: NDArray[np.float64]
    groups: NDArray[np.intp] | None
    time: pd.Series | None


def prepare(df: pd.DataFrame, config: Config) -> Dataset:
    """Validate the raw table and separate features, target, groups and time."""
    data = config.data
    special = [c for c in (data.target, data.group_column, data.time_column) if c]
    missing = sorted({*special, *data.drop_columns} - set(df.columns))
    if missing:
        raise DsError(f"Columns missing in data: {missing}")
    if df.empty:
        raise DsError("The dataset is empty")
    if df[special].isna().any().any():
        raise DsError(f"Missing values are not allowed in: {special}")
    if duplicates := int(df.duplicated().sum()):
        raise DsError(f"{duplicates} duplicate rows; they could end up in both train and test")

    time = None
    if data.time_column:
        parsed = pd.to_datetime(df[data.time_column])
        order = np.argsort(parsed.to_numpy(), kind="stable")
        df, time = df.iloc[order], parsed.iloc[order].reset_index(drop=True)
    df = df.reset_index(drop=True)

    features = clean_features(df.drop(columns=list({*special, *data.drop_columns})))
    if features.shape[1] == 0:
        raise DsError("No feature columns left")
    groups = pd.factorize(df[data.group_column])[0] if data.group_column else None
    return Dataset(features, _encode_target(df[data.target], config), groups, time)


def clean_features(features: pd.DataFrame) -> pd.DataFrame:
    """Normalize dtypes: numbers become float, everything else object with NaN."""
    cleaned = {}
    for name, column in features.items():
        if is_datetime64_any_dtype(column):
            raise DsError(f"Datetime feature {name!r}: derive numeric features or drop it")
        if is_bool_dtype(column) or is_numeric_dtype(column):
            cleaned[name] = column.astype("Float64").to_numpy(dtype=float, na_value=np.nan)
        else:
            cleaned[name] = column.astype(object).where(column.notna(), np.nan)
    return pd.DataFrame(cleaned, index=features.index)


def _encode_target(target: pd.Series, config: Config) -> NDArray[np.float64]:
    if config.data.task == "regression":
        if not is_numeric_dtype(target):
            raise DsError("Regression needs a numeric target")
        return target.to_numpy(dtype=float)
    labels = set(target.unique())
    if len(labels) != 2 or config.data.positive_label not in labels:
        raise DsError(
            f"Binary target needs two classes including {config.data.positive_label!r}, "
            f"found {sorted(map(str, labels))[:10]}"
        )
    return (target == config.data.positive_label).to_numpy(dtype=float)


def holdout_split(dataset: Dataset, config: Config) -> tuple[Indices, Indices]:
    """Split off the final test set, which is used exactly once."""
    n, split = len(dataset.target), config.split
    index = np.arange(n)
    if split.strategy == "time":
        assert dataset.time is not None  # noqa: S101 - guaranteed by Config
        # Cut between timestamps, so that equal timestamps never land on both sides.
        cutoff = dataset.time.iloc[int(n * (1 - split.test_size))]
        is_test = (dataset.time >= cutoff).to_numpy()
        train, test = index[~is_test], index[is_test]
    elif split.strategy == "group":
        splitter = GroupShuffleSplit(
            n_splits=1, test_size=split.test_size, random_state=config.seed
        )
        train, test = next(splitter.split(index, groups=dataset.groups))
    else:
        stratify = dataset.target if config.data.task == "binary" else None
        train, test = train_test_split(
            index, test_size=split.test_size, random_state=config.seed, stratify=stratify
        )
    if len(train) == 0 or len(test) == 0:
        raise DsError("Train or test set is empty; check split settings")
    if config.data.task == "binary":
        for name, part in (("train", train), ("test", test)):
            if len(np.unique(dataset.target[part])) < 2:
                raise DsError(f"The {name} set contains only one class")
    return np.sort(train), np.sort(test)


def cv_splits(
    dataset: Dataset, train: Indices, config: Config
) -> Iterator[tuple[Indices, Indices]]:
    """Yield CV folds inside the training data, using the same logic as the holdout."""
    y = dataset.target[train]
    binary, folds, seed = config.data.task == "binary", config.split.cv_folds, config.seed
    if config.split.strategy == "time":
        assert dataset.time is not None  # noqa: S101 - guaranteed by Config
        # Folds are built on distinct timestamps for the same reason as in the holdout.
        codes = pd.factorize(dataset.time.iloc[train])[0]
        splits = (
            (np.flatnonzero(np.isin(codes, a)), np.flatnonzero(np.isin(codes, b)))
            for a, b in TimeSeriesSplit(folds).split(np.unique(codes))
        )
    elif config.split.strategy == "group":
        assert dataset.groups is not None  # noqa: S101 - guaranteed by Config
        cls = StratifiedGroupKFold if binary else GroupKFold
        splits = cls(folds, shuffle=True, random_state=seed).split(train, y, dataset.groups[train])
    else:
        cls = StratifiedKFold if binary else KFold
        splits = cls(folds, shuffle=True, random_state=seed).split(train, y)
    for fit, validate in splits:
        yield train[fit], train[validate]


def leakage_suspects(dataset: Dataset, train: Indices, config: Config) -> list[str]:
    """Return numeric features that predict the target almost perfectly on their own.

    A heuristic only: it cannot prove leakage and misses leakage spread over features.
    """
    y, suspects = dataset.target[train], []
    numeric = dataset.features.iloc[train].select_dtypes("number")
    for name, column in numeric.items():
        known = column.notna().to_numpy()
        x, target = column.to_numpy()[known], y[known]
        if len(np.unique(x)) < 2 or len(np.unique(target)) < 2:
            continue
        if config.data.task == "binary":
            auc = roc_auc_score(target, x)
            score = max(auc, 1 - auc)
        else:
            score = abs(pd.Series(x).corr(pd.Series(target), method="spearman"))
        if score > _LEAKAGE_THRESHOLD:
            suspects.append(str(name))
    if suspects:
        logger.warning("Possible target leakage, check these features: %s", suspects)
    return suspects
