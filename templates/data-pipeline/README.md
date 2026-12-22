# tpl-data-pipeline

Batch-Pipeline von rohen CSV-Exporten zu geprüften Parquet-Tabellen.

## Ausführen

```bash
cd <dieser Ordner>
uv run python -m tpl_data_pipeline fetch-data   # Beispiel-Exporte in data/incoming/
uv run python -m tpl_data_pipeline run
uv run pytest .
```

## Ablauf der Pipeline

1. **Extract:** alle CSV-Dateien als Text lesen, damit Parsing-Fehler sichtbar bleiben.
2. **Validate:** ungültige Zeilen landen mit Begründung in `rejected.csv`.
3. **Quality Gate:** Bei zu vielen ungültigen Zeilen wird nichts veröffentlicht. Der alte Stand bleibt erhalten.
4. **Deduplicate:** pro Bestellung zählt die neueste Version.
5. **Publish:** `orders.parquet` und `daily_revenue.parquet` in `data/published/`.

Jeder Lauf baut alles neu auf. Gleicher Input ergibt deshalb gleichen Output.

## Dateien

| Datei | Zweck |
|---|---|
| `config.yaml` | Ordner, erlaubte Währungen, Grenze für das Quality Gate |
| `src/tpl_data_pipeline/data.py` | **Hier eigene Datenquelle einbauen** (`fetch_data`) |
| `src/tpl_data_pipeline/config.py` | Schema, das `config.yaml` prüft |
| `src/tpl_data_pipeline/transform.py` | Validierungsregeln, Deduplizierung, Aggregation (ohne I/O) |
| `src/tpl_data_pipeline/pipeline.py` | Ablauf, Quality Gate, Publish |
| `src/tpl_data_pipeline/__main__.py` | CLI |
| `tests/test_pipeline.py` | Tests für jede Regel, Idempotenz und Quality Gate |

## An ein eigenes Projekt anpassen

1. `COLUMNS` und `rules` in `transform.py` an das eigene Schema anpassen.
2. `fetch_data` durch den Export aus Datenbank, API oder Storage ersetzen.

## Grenzen

- Alles liegt im Arbeitsspeicher. Ab einigen GB auf DuckDB oder Polars umstellen.
- Jede Datei wird einzeln atomar ersetzt, nicht beide zusammen. Zwischen den beiden Schritten sind kurz unterschiedliche Stände sichtbar.
- Beträge sind `float`. Für Buchhaltung `Decimal` verwenden.
- Kein Scheduling und kein Locking gegen parallele Läufe.
