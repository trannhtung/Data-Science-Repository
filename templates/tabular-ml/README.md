# tpl-tabular-ml

Klassifikation (binär) und Regression auf tabellarischen Daten. Das ausführlichste Template und der übliche Startpunkt.

## Ausführen

```bash
cd <dieser Ordner>
uv run python -m tpl_tabular_ml fetch-data   # erzeugt data/raw.csv
uv run python -m tpl_tabular_ml run          # Ergebnis in artifacts/<zeitstempel>/
uv run pytest .
```

## Ablauf der Pipeline

1. **Laden und validieren:** fehlende Spalten, fehlende Targets und doppelte Zeilen brechen den Lauf ab.
2. **Holdout abtrennen:** `random` (bei `binary` stratifiziert), `group` oder `time`.
3. **Leakage-Heuristik:** warnt, wenn ein einzelnes numerisches Feature das Target fast perfekt vorhersagt.
4. **Cross-Validation:** nur auf Trainingsdaten, mit derselben Split-Logik wie beim Holdout. Das beste Modell gewinnt nach mittlerem CV-Score.
5. **Einmalige Evaluation:** Testset, Bootstrap-Intervalle und gepaarte Differenz zur Baseline.

## Dateien

| Datei | Zweck |
|---|---|
| `config.yaml` | Alle Einstellungen: Daten, Split, Modelle, Metrik |
| `src/tpl_tabular_ml/data.py` | **Hier eigene Datenquelle einbauen** (`fetch_data`) |
| `src/tpl_tabular_ml/config.py` | Schema, das `config.yaml` prüft |
| `src/tpl_tabular_ml/preparation.py` | Validierung, Features, Splits, Leakage-Heuristik |
| `src/tpl_tabular_ml/modeling.py` | Preprocessing, Modelle, Metriken, Modellwahl |
| `src/tpl_tabular_ml/pipeline.py` | Ablauf und Report |
| `src/tpl_tabular_ml/__main__.py` | CLI |
| `tests/test_pipeline.py` | Tests, auch gegen Leakage zwischen Splits |

## Ergebnisse pro Lauf

`report.md` (lesbar), `metrics.json` (maschinenlesbar), `model.joblib` (Pipeline mit Preprocessing), `run.json` (Config, Commit, Versionen, Daten-Hash).

## An ein eigenes Projekt anpassen

1. `fetch_data` in `data.py` durch die eigene Quelle ersetzen.
2. In `config.yaml` Target, Task und `drop_columns` setzen. Dort gehört alles hinein, was zum Vorhersagezeitpunkt noch nicht bekannt ist.
3. Split-Strategie wählen: `group` bei mehreren Zeilen pro Kunde oder Patient, `time` bei Vorhersagen in die Zukunft.

## Grenzen

- Keine Multiclass-Klassifikation, kein Hyperparameter-Tuning, keine Kalibrierung und keine Schwellenwertwahl.
- `model.joblib` nutzt Pickle: nur selbst erzeugte Dateien laden. Fremde Dateien können beim Laden Code ausführen.
- Die Leakage-Heuristik erkennt nur grobe Fälle und ersetzt keine fachliche Prüfung.
