# Data-Science-Repository

Monorepo für Data-Science-Projekte: vier lauffähige Templates, ein Generator für neue Projekte, eine gemeinsame Bibliothek und automatische Prüfungen.

## Schnellstart

Voraussetzung ist [uv](https://docs.astral.sh/uv/getting-started/installation/). Python 3.12 installiert uv bei Bedarf selbst.

```bash
uv sync --all-packages                      # alles installieren
cd projects/co2-forecast
uv run python -m co2_forecast fetch-data    # Daten erzeugen
uv run python -m co2_forecast run           # Pipeline ausführen, Ergebnis in artifacts/
```

## Neues Projekt anlegen

```bash
uv run python scripts/new_project.py --template tabular-ml --name customer-churn
uv sync --all-packages
```

| Template | Für welche Frage? | Beispielprojekt |
|---|---|---|
| [`tabular-ml`](templates/tabular-ml/README.md) | Welche Klasse oder welcher Wert ist zu erwarten? | [`breast-cancer`](projects/breast-cancer/README.md) |
| [`timeseries-forecasting`](templates/timeseries-forecasting/README.md) | Wie entwickelt sich eine Zeitreihe weiter? | [`co2-forecast`](projects/co2-forecast/README.md) |
| [`ab-test`](templates/ab-test/README.md) | Wirkt eine Änderung, und wie viele Nutzer brauche ich für den Test? | – |
| [`data-pipeline`](templates/data-pipeline/README.md) | Wie werden aus rohen Exporten geprüfte Tabellen? | – |

## Ordner und Dateien

| Pfad | Zweck |
|---|---|
| `templates/` | Vorlagen. Jede ist selbst ein lauffähiges, getestetes Paket |
| `projects/` | Echte Projekte, aus Templates erzeugt |
| `packages/ds-core/` | [Gemeinsame Bibliothek](packages/ds-core/README.md): Config, I/O, Run-Tracking, Bootstrap |
| `scripts/new_project.py` | Legt ein Projekt aus einem Template an |
| `scripts/run_all.py` | Führt alle oder ausgewählte Pipelines aus |
| `tests/` | Tests für den Projektgenerator |
| `docs/` | Dokumentation |
| `.github/workflows/ci.yml` | Prüft Stil, Typen, Tests und alle Pipelines bei jedem Pull Request |
| `.github/workflows/run-pipeline.yml` | Startet eine Pipeline per Klick auf GitHub |
| `.github/dependabot.yml` | Monatliche Update-Vorschläge für Abhängigkeiten |
| `pyproject.toml` | Workspace und Einstellungen für Ruff, mypy und pytest |
| `uv.lock` | Exakte Versionen aller Pakete, gehört ins Git |
| `.pre-commit-config.yaml` | Prüfungen vor jedem Commit, entfernt u. a. Notebook-Outputs |
| `Makefile` | Kurzbefehle wie `make check` und `make smoke` |
| `_config.yml` | Einstellungen für GitHub Pages |
| `archive/` | Alte Übungsdateien |

`data/` und `artifacts/` entstehen beim Ausführen und sind bewusst nicht im Git.

## Dokumentation

- [Anleitung](docs/anleitung.md): Einrichtung, Alltag, eigenes Projekt Schritt für Schritt
- [Architektur und Entscheidungen](docs/architektur.md): warum es so aufgebaut ist und was dagegen spricht
- [Methodik-Checkliste](docs/methodik.md): typische Fehler bei Daten, Modellen und Experimenten
- [Umbau-Protokoll](docs/umbau-protokoll.md): was bei der Modernisierung Schritt für Schritt passiert ist
