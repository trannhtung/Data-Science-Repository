# co2-forecast

Beispielprojekt aus dem Template [`timeseries-forecasting`](../../templates/timeseries-forecasting/README.md): Prognose der monatlichen CO₂-Konzentration am Mauna Loa, zwölf Monate voraus. Die Daten sind in statsmodels enthalten, ein Download ist nicht nötig.

## Ausführen

```bash
cd projects/co2-forecast
uv run python -m co2_forecast fetch-data
uv run python -m co2_forecast run
```

## Was gegenüber dem Template geändert wurde

| Datei | Änderung |
|---|---|
| `config.yaml` | Target `co2_ppm`, Horizont 12, je 10 Folds für Modellwahl und Test |
| `pyproject.toml` | zusätzliche Abhängigkeit `statsmodels` |
| `src/co2_forecast/data.py` | Wochenwerte zu Monatsmitteln aggregiert, ab 1965 (vorher fehlen Monate) |
| `tests/test_pipeline.py` | ein End-to-End-Test; die ausführlichen Tests liegen beim Template |

## Ergebnis (10 Test-Folds mit je 12 Monaten)

| Modell | MAE in ppm |
|---|---|
| naive | 2,99 |
| seasonal_naive | 1,53 |
| seasonal_naive_drift | 0,75 |
| **ridge_lags** (gewählt) | **0,48** |

Die 80-%-Intervalle enthielten 80 % der Testwerte.

**Einordnung:** Der große Vorsprung vor `seasonal_naive` ist wenig aussagekräftig, weil dieses Modell den Trend ignoriert. Der faire Vergleich ist `seasonal_naive_drift`. Die Reihe endet 2001 und eignet sich damit nur als Beispiel.
