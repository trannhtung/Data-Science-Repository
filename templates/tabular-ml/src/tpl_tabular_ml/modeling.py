"""Candidate models, metrics and model selection."""

import logging
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from sklearn.base import clone
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from tpl_tabular_ml.config import Config
from tpl_tabular_ml.preparation import Dataset, Indices, cv_splits

logger = logging.getLogger(__name__)

BASELINE = "baseline"


@dataclass(frozen=True)
class Metric:
    function: Callable[..., float]
    greater_is_better: bool


METRICS: dict[str, Metric] = {
    "roc_auc": Metric(roc_auc_score, True),
    "average_precision": Metric(average_precision_score, True),
    "brier": Metric(brier_score_loss, False),
    "mae": Metric(mean_absolute_error, False),
    "rmse": Metric(root_mean_squared_error, False),
    "r2": Metric(r2_score, True),
}


def build_model(name: str, task: str, seed: int) -> Pipeline:
    """Build preprocessing and estimator as one pipeline, so CV cannot leak statistics."""
    binary = task == "binary"
    if name == BASELINE:
        estimator = DummyClassifier(strategy="prior") if binary else DummyRegressor()
    elif name == "linear":
        estimator = LogisticRegression(max_iter=2000) if binary else Ridge()
    elif name == "hist_gradient_boosting":
        cls = HistGradientBoostingClassifier if binary else HistGradientBoostingRegressor
        estimator = cls(random_state=seed)
    else:
        raise ValueError(f"Unknown model: {name}")
    numeric = make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
        StandardScaler(),
    )
    categorical = make_pipeline(
        SimpleImputer(strategy="constant", fill_value="__missing__"),
        OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=10, sparse_output=False),
    )
    preprocessing = ColumnTransformer(
        [
            ("numeric", numeric, make_column_selector(dtype_include="number")),
            ("categorical", categorical, make_column_selector(dtype_exclude="number")),
        ]
    )
    return Pipeline([("preprocessing", preprocessing), ("estimator", estimator)])


def predict(model: Pipeline, features: pd.DataFrame, task: str) -> NDArray[np.float64]:
    """Return the probability of the positive class, or the regression value."""
    if task == "binary":
        return np.asarray(model.predict_proba(features)[:, 1], dtype=float)
    return np.asarray(model.predict(features), dtype=float)


def cross_validate(dataset: Dataset, train: Indices, config: Config) -> pd.DataFrame:
    """Score the baseline and all candidates on identical folds (columns = models)."""
    metric, task = METRICS[config.model.metric], config.data.task
    folds = list(cv_splits(dataset, train, config))
    scores: dict[str, list[float]] = {}
    for name in (BASELINE, *config.model.candidates):
        template = build_model(name, task, config.seed)
        scores[name] = []
        for fit, validate in folds:
            model = clone(template).fit(dataset.features.iloc[fit], dataset.target[fit])
            predictions = predict(model, dataset.features.iloc[validate], task)
            scores[name].append(float(metric.function(dataset.target[validate], predictions)))
        logger.info("CV %s %s: %.4f", name, config.model.metric, np.mean(scores[name]))
    return pd.DataFrame(scores)


def select_model(cv_scores: pd.DataFrame, config: Config) -> str:
    """Pick the candidate with the best mean CV score; the baseline cannot win."""
    means = cv_scores[list(config.model.candidates)].mean()
    best = means.idxmax() if METRICS[config.model.metric].greater_is_better else means.idxmin()
    return str(best)
