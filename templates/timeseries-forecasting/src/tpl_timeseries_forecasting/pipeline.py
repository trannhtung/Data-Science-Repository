"""Pipeline: load -> validate -> backtest -> select -> evaluate on later folds -> forecast."""

import logging
from pathlib import Path

import numpy as np
import pandas as pd
from ds_core import DsError, Run, load_config, read_table, write_table

from tpl_timeseries_forecasting.config import Config
from tpl_timeseries_forecasting.models import MODELS, REFERENCE

logger = logging.getLogger(__name__)


def load_series(df: pd.DataFrame, config: Config) -> pd.Series:
    """Return a gap-free series on the configured frequency or fail."""
    data = config.data
    missing = {data.date_column, data.target} - set(df.columns)
    if missing:
        raise DsError(f"Columns missing in data: {sorted(missing)}")
    dates = pd.DatetimeIndex(pd.to_datetime(df[data.date_column]))
    series = pd.Series(df[data.target].to_numpy(dtype=float), index=dates).sort_index()
    if not series.index.is_unique:
        raise DsError("Duplicate dates; aggregate the data first")
    expected = pd.date_range(series.index[0], series.index[-1], freq=data.frequency)
    if not series.index.equals(expected):
        raise DsError(f"Dates do not form a complete {data.frequency!r} grid; fill gaps explicitly")
    if not np.isfinite(series.to_numpy()).all():
        raise DsError("Missing or infinite target values; decide explicitly how to fill them")
    return series


def backtest(series: pd.Series, config: Config) -> pd.DataFrame:
    """Forecast from successive origins; test folds come strictly after selection folds."""
    f = config.forecast
    values = series.to_numpy()
    folds = f.selection_folds + f.test_folds
    first_origin = len(values) - folds * f.horizon
    min_history = 3 * f.season_length + f.horizon
    if first_origin < min_history:
        raise DsError(
            f"Series too short: {len(values)} points, need {min_history + folds * f.horizon}"
        )
    rows = []
    for fold in range(folds):
        origin = first_origin + fold * f.horizon
        history = values[:origin]
        scale = np.mean(np.abs(history[f.season_length :] - history[: -f.season_length]))
        if scale == 0:
            raise DsError("Seasonal naive error is zero, MASE is undefined for this series")
        for name, forecaster in MODELS.items():
            try:
                forecast = forecaster(history, f.horizon, f.season_length)
            except ValueError as exc:
                raise DsError(f"{name}: {exc}") from exc
            for step in range(f.horizon):
                error = values[origin + step] - forecast[step]
                rows.append(
                    {
                        "fold": fold,
                        "set": "selection" if fold < f.selection_folds else "test",
                        "model": name,
                        "step": step + 1,
                        "date": series.index[origin + step],
                        "actual": values[origin + step],
                        "forecast": forecast[step],
                        "abs_error": abs(error),
                        "scaled_error": abs(error) / scale,
                    }
                )
    return pd.DataFrame(rows)


def interval_width(abs_errors: pd.Series, coverage: float) -> float:
    """Half width of the interval: conformal quantile of past absolute errors."""
    n = len(abs_errors)
    rank = min(n, int(np.ceil((n + 1) * coverage)))
    return float(np.sort(abs_errors.to_numpy())[rank - 1])


def run(config_path: Path) -> Path:
    """Execute the full pipeline and return the run directory."""
    config = load_config(config_path, Config)
    root, f = config_path.parent, config.forecast
    data_path = root / config.data.path
    series = load_series(read_table(data_path), config)

    results = backtest(series, config)
    scores = (
        results.groupby(["set", "model"])
        .agg(mase=("scaled_error", "mean"), mae=("abs_error", "mean"))
        .reset_index()
    )
    selection = scores[scores["set"] == "selection"].set_index("model")
    test = scores[scores["set"] == "test"].set_index("model")
    selected = str(selection["mase"].idxmin())

    chosen = results[results["model"] == selected]
    past_errors = chosen.loc[chosen["set"] == "selection", "abs_error"]
    width = interval_width(past_errors, f.coverage)
    observed = float((chosen.loc[chosen["set"] == "test", "abs_error"] <= width).mean())

    # The final forecast may use all errors, because no evaluation follows.
    final_width = interval_width(chosen["abs_error"], f.coverage)
    point = MODELS[selected](series.to_numpy(), f.horizon, f.season_length)
    dates = pd.date_range(series.index[-1], periods=f.horizon + 1, freq=config.data.frequency)[1:]
    forecast = pd.DataFrame(
        {"date": dates, "forecast": point, "low": point - final_width, "high": point + final_width}
    )

    result = Run.start(root, config, [data_path])
    write_table(results, result.path / "backtest.csv")
    write_table(forecast, result.path / "forecast.csv")
    result.save_json(
        "metrics.json",
        {
            "selected_model": selected,
            "selection": selection[["mase", "mae"]].to_dict(orient="index"),
            "test": test[["mase", "mae"]].to_dict(orient="index"),
            "interval": {"nominal": f.coverage, "observed_on_test": observed},
        },
    )
    result.save_text("report.md", _render_report(config, selected, selection, test, observed))
    logger.info("Selected %s, results in %s", selected, result.path)
    return result.path


def _render_report(
    config: Config, selected: str, selection: pd.DataFrame, test: pd.DataFrame, observed: float
) -> str:
    f = config.forecast
    gain = 1 - test.loc[selected, "mae"] / test.loc[REFERENCE, "mae"]
    lines = [
        f"# Forecast report: {config.data.target}",
        "",
        f"Selected model: `{selected}`. MAE on the test folds is {gain:+.1%} better than "
        f"`{REFERENCE}` (negative means worse).",
        "",
        "| Model | MASE selection | MASE test | MAE test |",
        "|---|---|---|---|",
        *(
            f"| {m} | {selection.loc[m, 'mase']:.3f} | {test.loc[m, 'mase']:.3f} "
            f"| {test.loc[m, 'mae']:.3f} |"
            for m in MODELS
        ),
        "",
        f"Prediction intervals: nominal {f.coverage:.0%}, observed on test {observed:.0%} "
        f"({f.test_folds * f.horizon} points).",
        "",
        "## Read this before using the result",
        "",
        f"- Only {f.test_folds} test folds, and errors within a fold are correlated. "
        "Small differences between models are not reliable.",
        "- Intervals use the same width for every step. They are usually too wide for the "
        "first steps and too narrow for the last ones.",
        "- Structural breaks after the last data point are not covered.",
    ]
    return "\n".join(lines) + "\n"
