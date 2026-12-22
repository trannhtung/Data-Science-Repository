"""Pipelines: plan (sample size) and run (validate -> SRM check -> effects -> decision)."""

import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from ds_core import DsError, Run, load_config, read_table

from tpl_ab_test.config import Config, MetricConfig
from tpl_ab_test.stats import Array, Effect, cuped, holm, required_sample_size, srm_p_value, welch

logger = logging.getLogger(__name__)


def validate(df: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Check that there is exactly one complete row per randomized unit."""
    data, metrics = config.data, (config.primary, *config.secondary)
    columns = [data.unit_column, data.variant_column]
    columns += [m.name for m in metrics] + [m.covariate for m in metrics if m.covariate]
    if missing := sorted(set(columns) - set(df.columns)):
        raise DsError(f"Columns missing in data: {missing}")
    if df[columns].isna().any().any():
        raise DsError("Missing values found; dropping them can bias the comparison")
    if not df[data.unit_column].is_unique:
        raise DsError("Several rows per unit; aggregate to the randomization unit first")
    unknown = set(df[data.variant_column].astype(str)) - {data.control, data.treatment}
    if unknown:
        raise DsError(f"Unknown variants: {sorted(unknown)}")
    counts = df[data.variant_column].astype(str).value_counts()
    if len(counts) < 2 or counts.min() < 30:
        raise DsError("Each variant needs at least 30 units for these large-sample methods")
    return df


def _outcome(df: pd.DataFrame, metric: MetricConfig) -> Array:
    outcome = df[metric.name].to_numpy(dtype=float)
    if metric.covariate is None:
        return outcome
    return cuped(outcome, df[metric.covariate].to_numpy(dtype=float))


def decide(effect: Effect, metric: MetricConfig) -> str:
    """Translate the interval into one of five statements."""
    sign = 1 if metric.higher_is_better else -1
    low, high = sorted((sign * effect.low, sign * effect.high))
    if low >= metric.min_effect:
        return "Improvement, and at least as large as min_effect."
    if low > 0:
        return "Improvement, but it may be smaller than min_effect."
    if high < 0:
        return "Deterioration."
    if high < metric.min_effect:
        return "No clear effect; an improvement as large as min_effect is ruled out."
    return "Inconclusive: neither zero nor a relevant improvement can be ruled out."


def plan(config_path: Path) -> dict[str, tuple[int, int]]:
    """Log the sample size per metric, using the variance of the control group.

    ``data.path`` should hold historical data here. Secondary metrics use the
    Bonferroni level, which is slightly conservative compared to Holm.
    """
    config = load_config(config_path, Config)
    df = read_table(config_path.parent / config.data.path)
    control = df[df[config.data.variant_column].astype(str) == config.data.control]
    if len(control) < 30:
        raise DsError("Planning needs at least 30 control rows")
    sizes = {}
    for metric in (config.primary, *config.secondary):
        alpha = config.alpha
        if metric is not config.primary:
            alpha /= len(config.secondary)
        sizes[metric.name] = required_sample_size(
            float(np.var(_outcome(control, metric), ddof=1)),
            metric.min_effect,
            alpha,
            config.power,
            config.data.expected_treatment_share,
        )
        logger.info(
            "%s: %d control and %d treatment units to detect %s with %.0f%% power",
            metric.name,
            *sizes[metric.name],
            metric.min_effect,
            100 * config.power,
        )
    return sizes


def run(config_path: Path) -> Path:
    """Analyze the experiment and return the run directory."""
    config = load_config(config_path, Config)
    root, data = config_path.parent, config.data
    data_path = root / data.path
    df = validate(read_table(data_path), config)
    treated = (df[data.variant_column].astype(str) == data.treatment).to_numpy()

    srm = srm_p_value(int((~treated).sum()), int(treated.sum()), data.expected_treatment_share)
    valid = srm >= config.srm_alpha
    if not valid:
        logger.warning("Sample ratio mismatch (p=%.2g): results are not trustworthy", srm)

    metrics = (config.primary, *config.secondary)
    effects = {}
    for metric in metrics:
        outcome = _outcome(df, metric)
        effects[metric.name] = welch(outcome[~treated], outcome[treated], config.alpha)
    adjusted = holm([effects[m.name].p_value for m in config.secondary])
    p_adjusted = dict(zip((m.name for m in config.secondary), adjusted, strict=True))

    decision = (
        decide(effects[config.primary.name], config.primary)
        if valid
        else "No decision: sample ratio mismatch. Fix assignment or logging first."
    )
    payload: dict[str, Any] = {
        "decision": decision,
        "srm": {"p_value": srm, "passed": valid},
        "n": {data.control: int((~treated).sum()), data.treatment: int(treated.sum())},
        "metrics": {
            name: asdict(effect) | {"p_holm": p_adjusted.get(name)}
            for name, effect in effects.items()
        },
    }
    result = Run.start(root, config, [data_path])
    result.save_json("metrics.json", payload)
    result.save_text("report.md", _render_report(config, payload))
    logger.info("%s Results in %s", decision, result.path)
    return result.path


def _format_p(p: float | None) -> str:
    if p is None:
        return "-"
    return "<0.0001" if p < 0.0001 else f"{p:.4f}"


def _render_report(config: Config, payload: dict[str, Any]) -> str:
    rows = []
    for metric in (config.primary, *config.secondary):
        e = payload["metrics"][metric.name]
        role = "primary" if metric is config.primary else "secondary"
        cuped_used = metric.covariate or "-"
        rows.append(
            f"| {metric.name} | {role} | {e['control_mean']:.4f} | {e['treatment_mean']:.4f} | "
            f"{e['difference']:.4f} [{e['low']:.4f}, {e['high']:.4f}] | {metric.min_effect} | "
            f"{_format_p(e['p_value'])} | {_format_p(e['p_holm'])} | {cuped_used} |"
        )
    srm = payload["srm"]
    lines = [
        "# A/B test report",
        "",
        f"**Primary metric `{config.primary.name}`: {payload['decision']}**",
        "",
        f"Units: {payload['n']}. Sample ratio check: "
        f"{'passed' if srm['passed'] else 'FAILED'} (p {_format_p(srm['p_value'])}).",
        "",
        f"| Metric | Role | Control | Treatment | Difference [{1 - config.alpha:.0%} CI] "
        "| min_effect | p | p (Holm) | CUPED covariate |",
        "|---|---|---|---|---|---|---|---|---|",
        *rows,
        "",
        "## Read this before using the result",
        "",
        "- Valid only for one analysis after the planned sample size was reached. "
        "Stopping at the first significant result inflates false positives.",
        "- Intervals are not adjusted for multiple metrics; for secondary metrics use p (Holm).",
        "- Assumes units do not influence each other (no network effects).",
        "- With CUPED, group means are adjusted values, not raw averages.",
    ]
    return "\n".join(lines) + "\n"
