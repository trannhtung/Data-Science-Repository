# Anleitung

## Einrichtung

1. [uv installieren](https://docs.astral.sh/uv/getting-started/installation/).
2. Im Hauptordner des Repos:

   ```bash
   uv sync --all-packages
   uv run pre-commit install
   ```

Alle Projekte teilen sich eine virtuelle Umgebung (`.venv/`) und eine `uv.lock`.

## Eigenes Projekt in sechs Schritten

Beispiel: Kündigungen vorhersagen.

1. **Projekt erzeugen**

   ```bash
   uv run python scripts/new_project.py --template tabular-ml --name customer-churn
   uv sync --all-packages
   cd projects/customer-churn
   ```

2. **Unverändert ausführen.** Das Projekt läuft sofort mit Demo-Daten. Damit ist klar, dass spätere Fehler aus den eigenen Änderungen kommen.

   ```bash
   uv run python -m customer_churn fetch-data
   uv run python -m customer_churn run
   ```

3. **Eigene Daten anbinden.** `fetch_data` in `src/customer_churn/data.py` ersetzen. Die Funktion schreibt eine CSV- oder Parquet-Datei an den Pfad aus `config.yaml`. Zugangsdaten kommen aus Umgebungsvariablen, nie in den Code oder ins Git.

4. **`config.yaml` anpassen.** Tippfehler in Schlüsseln werden mit einer klaren Meldung abgelehnt.

5. **Tests und README anpassen.** Tests, die von den Demo-Daten abhängen, ersetzen. Wie wenig nötig ist, zeigt `projects/breast-cancer`.

6. **Prüfen und committen.**

   ```bash
   cd ../..
   make check
   git add projects/customer-churn uv.lock
   git commit -m "Add customer churn project"
   ```

## Ergebnisse finden

Jeder Lauf legt einen neuen Ordner `artifacts/<UTC-Zeit>_<id>/` an. `report.md` ist zum Lesen gedacht. `run.json` enthält Config, Git-Commit, Paketversionen und den Hash der Eingabedaten.

Steht dort `"git_dirty": true`, gab es beim Lauf nicht committete Änderungen. Der Lauf ist dann nicht allein über den Commit reproduzierbar.

## Befehle

| Zweck | Mit make | Ohne make (z. B. Windows) |
|---|---|---|
| Stil prüfen | `make lint` | `uv run ruff check .` und `uv run ruff format --check .` |
| Stil korrigieren | `make format` | `uv run ruff check --fix .` und `uv run ruff format .` |
| Tests | `make test` | `uv run pytest` |
| Tests eines Projekts | – | `uv run pytest projects/co2-forecast` |
| Stil, Typen und Tests | `make check` | Einzelbefehle nacheinander, siehe `Makefile` |
| Alle Pipelines ausführen | `make smoke` | `uv run python scripts/run_all.py` |
| Eine Pipeline ausführen | – | `uv run python scripts/run_all.py co2-forecast` |

## Paket hinzufügen

```bash
uv add --package customer-churn lightgbm
```

Das ändert die `pyproject.toml` des Projekts und die gemeinsame `uv.lock`. Beide committen.

## Neues Template hinzufügen

1. Ordner `templates/<name>/` mit dem Paket `src/tpl_<name>/` anlegen, am einfachsten als Kopie eines vorhandenen.
2. Im Projekt müssen `config.yaml` sowie die Befehle `fetch-data` und `run` existieren.
3. `uv sync --all-packages` ausführen. Generator, Tests und CI erkennen das Template automatisch.

## Häufige Fehler

| Meldung | Ursache und Lösung |
|---|---|
| `ModuleNotFoundError` nach dem Anlegen eines Projekts | `uv sync --all-packages` fehlt |
| `Config not found` | Befehl im Projektordner ausführen oder `--config <pfad>` angeben |
| `Data file not found` | zuerst `fetch-data` ausführen |
| CI bricht bei `uv sync --locked` ab | `uv.lock` wurde nicht mitcommittet |
