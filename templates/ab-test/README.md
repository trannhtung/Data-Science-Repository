# tpl-ab-test

Planung und Auswertung randomisierter Experimente mit zwei Varianten.

## Ausführen

```bash
cd <dieser Ordner>
uv run python -m tpl_ab_test fetch-data   # simuliertes Experiment
uv run python -m tpl_ab_test plan         # benötigte Stichprobengröße
uv run python -m tpl_ab_test run          # Auswertung
uv run pytest .
```

## Ablauf der Pipeline

1. **Validieren:** genau eine vollständige Zeile pro randomisierter Einheit.
2. **Sample Ratio Mismatch prüfen:** Weicht die Aufteilung zu stark ab, gibt es keine Entscheidung.
3. **Effekte schätzen:** Mittelwertdifferenz mit Welch-Intervall, optional mit CUPED.
4. **Entscheiden:** nur anhand der primären Metrik, im Vergleich zu null und zu `min_effect`.
5. **Sekundäre Metriken:** Holm-korrigierte p-Werte, nur zur Einordnung.

## Dateien

| Datei | Zweck |
|---|---|
| `config.yaml` | Varianten, Metriken, Alpha, Power, kleinster relevanter Effekt |
| `src/tpl_ab_test/data.py` | **Hier eigene Datenquelle einbauen** (`fetch_data`) |
| `src/tpl_ab_test/config.py` | Schema, das `config.yaml` prüft |
| `src/tpl_ab_test/stats.py` | Welch-Test, CUPED, SRM, Holm, Stichprobengröße |
| `src/tpl_ab_test/pipeline.py` | `plan`, `run`, Entscheidungsregel, Report |
| `src/tpl_ab_test/__main__.py` | CLI |
| `tests/test_pipeline.py` | Tests, u. a. Simulation von Fehlerrate und Power |

## An ein eigenes Projekt anpassen

1. **Vor dem Experiment:** Metriken und `min_effect` festlegen und committen. `plan` mit historischen Daten ausführen; alle Zeilen als `control` kennzeichnen.
2. **Nach dem Experiment:** `fetch_data` auf die Ergebnisdaten umstellen und `run` einmal ausführen.

## Grenzen

- Nur zwei Varianten, keine sequenziellen Tests. Zwischenstände anzusehen und früh zu stoppen macht die p-Werte ungültig.
- Large-Sample-Verfahren: ungeeignet für sehr seltene Ereignisse oder extrem schiefe Metriken bei kleinen Gruppen.
- Ratio-Metriken wie Umsatz pro Session brauchen die Delta-Methode, die hier fehlt.
