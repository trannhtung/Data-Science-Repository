"""Pipeline: load -> validate -> split -> select by CV -> evaluate once -> report."""

import logging
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from ds_core import (
    Estimate,
    Run,
    bootstrap_ci,
    load_config,
    paired_bootstrap_ci,
    read_table,
)

from tpl_tabular_ml.config import BINARY_METRICS, REGRESSION_METRICS, Config
from tpl_tabular_ml.modeling import (
    BASELINE,
    METRICS,
    build_model,
    cross_validate,
    predict,
    select_model,
)
from tpl_tabular_ml.preparation import holdout_split, leakage_suspects, prepare

logger = logging.getLogger(__name__)


def run(config_path: Path) -> Path:
    """Execute the full pipeline and return the run directory."""
    config = load_config(config_path, Config)
    root, task = config_path.parent, config.data.task
    data_path = root / config.data.path

    dataset = prepare(read_table(data_path), config)
    train, test = holdout_split(dataset, config)
    suspects = leakage_suspects(dataset, train, config)
    cv_scores = cross_validate(dataset, train, config)
    selected = select_model(cv_scores, config)

    x_train, y_train = dataset.features.iloc[train], dataset.target[train]
    x_test, y_test = dataset.features.iloc[test], dataset.target[test]
    model = build_model(selected, task, config.seed).fit(x_train, y_train)
    baseline = build_model(BASELINE, task, config.seed).fit(x_train, y_train)
    pred, pred_baseline = predict(model, x_test, task), predict(baseline, x_test, task)

    options: dict[str, Any] = {
        "n_resamples": config.evaluation.n_resamples,
        "confidence": config.evaluation.confidence,
        "seed": config.seed,
        "groups": dataset.groups[test] if dataset.groups is not None else None,
    }
    names = BINARY_METRICS if task == "binary" else REGRESSION_METRICS
    results = {
        name: {
            "model": bootstrap_ci(METRICS[name].function, y_test, pred, **options),
            "baseline": bootstrap_ci(METRICS[name].function, y_test, pred_baseline, **options),
            "difference": paired_bootstrap_ci(
                METRICS[name].function, y_test, pred, pred_baseline, **options
            ),
        }
        for name in names
    }

    result = Run.start(root, config, [data_path])
    joblib.dump(model, result.path / "model.joblib")
    result.save_json(
        "metrics.json",
        {
            "selected_model": selected,
            "n_train": len(train),
            "n_test": len(test),
            "leakage_suspects": suspects,
            "cv": cv_scores.to_dict(orient="list"),
            "test": {m: {k: vars(e) for k, e in r.items()} for m, r in results.items()},
        },
    )
    result.save_text(
        "report.md",
        _render_report(config, selected, cv_scores, results, len(train), len(test), suspects),
    )
    logger.info("Selected %s, results in %s", selected, result.path)
    return result.path


def _render_report(
    config: Config,
    selected: str,
    cv_scores: pd.DataFrame,
    results: dict[str, dict[str, Estimate]],
    n_train: int,
    n_test: int,
    suspects: list[str],
) -> str:
    metric = config.model.metric
    difference = results[metric]["difference"]
    if METRICS[metric].greater_is_better:
        better, worse = difference.low > 0, difference.high < 0
    else:
        better, worse = difference.high < 0, difference.low > 0
    verdict = (
        "The model beats the baseline."
        if better
        else "The model is WORSE than the baseline."
        if worse
        else "No clear difference from the baseline."
    )
    lines = [
        f"# Report: {config.data.target}",
        "",
        f"**{verdict}** Selected model: `{selected}` (by mean CV `{metric}`).",
        "",
        f"Split: `{config.split.strategy}`, {n_train} training rows, {n_test} test rows.",
        "",
        "## Cross-validation (training data only)",
        "",
        f"| Model | Mean {metric} | SD across folds |",
        "|---|---|---|",
        *(f"| {c} | {cv_scores[c].mean():.4f} | {cv_scores[c].std():.4f} |" for c in cv_scores),
        "",
        f"## Test set ({config.evaluation.confidence:.0%} bootstrap intervals)",
        "",
        "| Metric | Model | Baseline | Difference |",
        "|---|---|---|---|",
        *(
            f"| {name} | {r['model']} | {r['baseline']} | {r['difference']} |"
            for name, r in results.items()
        ),
        "",
        "## Read this before using the result",
        "",
        "- Intervals cover test-set sampling only, not training variance or future drift.",
        "- Looking at the test set repeatedly while tuning makes these numbers optimistic.",
        "- The model describes associations. It does not show what happens after interventions.",
    ]
    if suspects:
        lines.append(f"- Possible target leakage, check these features: {', '.join(suspects)}")
    return "\n".join(lines) + "\n"
