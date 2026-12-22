# tpl-timeseries-forecasting

Prognose einer einzelnen, regelmäßigen Zeitreihe mit Backtest und Prognoseintervallen.

## Ausführen

```bash
cd <dieser Ordner>
uv run python -m tpl_timeseries_forecasting fetch-data
uv run python -m tpl_timeseries_forecasting run
uv run pytest .
```

## Ablauf der Pipeline

1. **Laden und validieren:** Lücken, doppelte Zeitpunkte und fehlende Werte brechen den Lauf ab.
2. **Rolling-Origin-Backtest:** Jedes Modell prognostiziert mehrfach, immer nur mit der bis dahin bekannten Historie.
3. **Modellwahl** auf den früheren Folds (`selection_folds`), nach MASE.
4. **Evaluation** auf den späteren Folds (`test_folds`), inklusive tatsächlicher Abdeckung der Intervalle.
5. **Finale Prognose** mit der gesamten Historie.

## Dateien

| Datei | Zweck |
|---|---|
| `config.yaml` | Frequenz, Horizont, Saisonlänge, Folds |
| `src/tpl_timeseries_forecasting/data.py` | **Hier eigene Datenquelle einbauen** (`fetch_data`) |
| `src/tpl_timeseries_forecasting/config.py` | Schema, das `config.yaml` prüft |
| `src/tpl_timeseries_forecasting/models.py` | Drei naive Modelle und Ridge auf saisonalen Differenzen |
| `src/tpl_timeseries_forecasting/pipeline.py` | Backtest, Modellwahl, Intervalle, Report |
| `src/tpl_timeseries_forecasting/__main__.py` | CLI |
| `tests/test_pipeline.py` | Tests, u. a. dass Prognosen nicht von der Zukunft abhängen |

## Ergebnisse pro Lauf

`forecast.csv`, `backtest.csv`, `metrics.json`, `report.md`, `run.json`.

## An ein eigenes Projekt anpassen

1. `fetch_data` ersetzen. Lücken dort bewusst füllen, ohne Werte aus der Zukunft zu verwenden.
2. `frequency`, `horizon` und `season_length` in `config.yaml` setzen.
3. Neue Modelle als Funktion in `MODELS` eintragen. Der Test auf Zukunftsunabhängigkeit gilt dann automatisch auch für sie.

## Grenzen

- Eine Reihe, eine Saisonalität, keine exogenen Variablen und keine Feiertage.
- Die Intervallbreite ist für alle Schritte gleich. Bei langen Horizonten ist sie anfangs zu groß und am Ende zu klein.
- Die Abdeckung der Intervalle stimmt nur im Mittel. In 60 simulierten Reihen lag sie bei nominal 80 % im Schnitt bei 83 %, bei einzelnen Reihen aber zwischen 42 % und 100 %. Im Report immer den beobachteten Wert ansehen.
