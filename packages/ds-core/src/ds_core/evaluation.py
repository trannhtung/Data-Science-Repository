"""Uncertainty for arbitrary metrics via the percentile bootstrap."""

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

type MetricFn = Callable[[NDArray[np.float64], NDArray[np.float64]], float]

_MAX_FAILED_SHARE = 0.05


@dataclass(frozen=True)
class Estimate:
    """Point estimate with a two-sided confidence interval."""

    value: float
    low: float
    high: float

    def __str__(self) -> str:
        return f"{self.value:.4f} [{self.low:.4f}, {self.high:.4f}]"


def _bootstrap(
    statistic: Callable[[NDArray[np.intp]], float],
    n: int,
    n_resamples: int,
    confidence: float,
    seed: int,
    groups: ArrayLike | None,
) -> Estimate:
    if n < 2:
        raise ValueError("Bootstrap needs at least two observations")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be in (0, 1)")
    rng = np.random.default_rng(seed)

    members: list[NDArray[np.intp]] | None = None
    if groups is not None:
        codes = np.unique(np.asarray(groups), return_inverse=True)[1]
        if len(codes) != n:
            raise ValueError("groups must have one entry per observation")
        members = [np.flatnonzero(codes == code) for code in range(codes.max() + 1)]
        if len(members) < 2:
            raise ValueError("Cluster bootstrap needs at least two groups")

    values: list[float] = []
    for _ in range(n_resamples):
        if members is None:
            index = rng.integers(0, n, size=n)
        else:
            drawn = rng.integers(0, len(members), size=len(members))
            index = np.concatenate([members[i] for i in drawn])
        try:
            value = statistic(index)
        except ValueError:  # e.g. ROC AUC on a resample with a single class
            continue
        if np.isfinite(value):
            values.append(value)

    if len(values) < (1 - _MAX_FAILED_SHARE) * n_resamples:
        raise ValueError("Metric undefined on too many resamples; the test set is too small")
    tail = (1 - confidence) / 2
    low, high = np.quantile(values, [tail, 1 - tail])
    return Estimate(float(statistic(np.arange(n))), float(low), float(high))


def bootstrap_ci(
    metric: MetricFn,
    y_true: ArrayLike,
    y_pred: ArrayLike,
    *,
    n_resamples: int = 1000,
    confidence: float = 0.95,
    seed: int = 0,
    groups: ArrayLike | None = None,
) -> Estimate:
    """Confidence interval for ``metric``.

    Rows are assumed independent. If they are not (several rows per customer), pass
    ``groups`` to resample whole groups, otherwise the interval is too narrow.
    Training variance is not included: the model is treated as fixed.
    """
    true, pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    if true.shape != pred.shape:
        raise ValueError("y_true and y_pred must have the same shape")
    return _bootstrap(
        lambda i: float(metric(true[i], pred[i])),
        len(true),
        n_resamples,
        confidence,
        seed,
        groups,
    )


def paired_bootstrap_ci(
    metric: MetricFn,
    y_true: ArrayLike,
    y_pred_a: ArrayLike,
    y_pred_b: ArrayLike,
    *,
    n_resamples: int = 1000,
    confidence: float = 0.95,
    seed: int = 0,
    groups: ArrayLike | None = None,
) -> Estimate:
    """Confidence interval for ``metric(a) - metric(b)`` on the same rows."""
    true = np.asarray(y_true, dtype=float)
    a, b = np.asarray(y_pred_a, dtype=float), np.asarray(y_pred_b, dtype=float)
    if not true.shape == a.shape == b.shape:
        raise ValueError("All inputs must have the same shape")
    return _bootstrap(
        lambda i: float(metric(true[i], a[i]) - metric(true[i], b[i])),
        len(true),
        n_resamples,
        confidence,
        seed,
        groups,
    )
