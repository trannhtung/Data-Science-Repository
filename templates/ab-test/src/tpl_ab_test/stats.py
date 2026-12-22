"""Statistics for two-variant experiments."""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy import stats

type Array = NDArray[np.float64]


@dataclass(frozen=True)
class Effect:
    """Difference in means (treatment minus control) with Welch confidence interval."""

    control_mean: float
    treatment_mean: float
    difference: float
    low: float
    high: float
    p_value: float


def welch(control: Array, treatment: Array, alpha: float) -> Effect:
    """Welch's t-test. For 0/1 metrics this is the unpooled large-sample test."""
    result = stats.ttest_ind(treatment, control, equal_var=False)
    interval = result.confidence_interval(1 - alpha)
    return Effect(
        float(control.mean()),
        float(treatment.mean()),
        float(treatment.mean() - control.mean()),
        float(interval.low),
        float(interval.high),
        float(result.pvalue),
    )


def cuped(outcome: Array, covariate: Array) -> Array:
    """Remove the part of ``outcome`` explained by a pre-experiment covariate.

    Unbiased only if the treatment cannot influence the covariate.
    """
    variance = covariate.var(ddof=1)
    if variance == 0:
        return outcome
    theta = np.cov(outcome, covariate, ddof=1)[0, 1] / variance
    adjusted: Array = outcome - theta * (covariate - covariate.mean())
    return adjusted


def srm_p_value(n_control: int, n_treatment: int, expected_share: float) -> float:
    """Exact binomial test for a sample ratio mismatch."""
    test = stats.binomtest(n_treatment, n_control + n_treatment, expected_share)
    return float(test.pvalue)


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm-adjusted p-values in the original order."""
    m, adjusted, running = len(p_values), [0.0] * len(p_values), 0.0
    for rank, index in enumerate(np.argsort(p_values)):
        running = max(running, min(1.0, (m - rank) * p_values[index]))
        adjusted[int(index)] = running
    return adjusted


def required_sample_size(
    variance: float, min_effect: float, alpha: float, power: float, treatment_share: float
) -> tuple[int, int]:
    """Units needed in (control, treatment), normal approximation, equal variances."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    total = z**2 * variance / (min_effect**2 * treatment_share * (1 - treatment_share))
    return int(np.ceil(total * (1 - treatment_share))), int(np.ceil(total * treatment_share))
