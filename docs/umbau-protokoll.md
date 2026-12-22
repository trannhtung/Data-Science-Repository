# Umbau-Protokoll

Stand: 22.12.2026. Durchgeführt von Claude auf dem Branch `modernize-repository`, ausgehend von Commit `6b07609`.

## Ausgangslage

Das Repo enthielt vier Dateien: ein README mit vier Zeilen, `testchild.py` (Übungsskript), `testtoadd.txt` (leer) und `_config.yml` mit einem Tippfehler im Theme-Namen. Es gab also keinen Bestandscode zum Modernisieren, sondern einen Neuaufbau.

## Schritt für Schritt

### 1. Altbestand gesichert

- `testchild.py` und `testtoadd.txt` nach `archive/` verschoben, nichts gelöscht.
- In `_config.yml` den Theme-Namen von `jeykll-theme-minimal` zu `jekyll-theme-minimal` korrigiert.

### 2. Fundament gelegt

- `pyproject.toml` als uv-Workspace mit den Ordnern `packages/`, `templates/` und `projects/`.
- Ruff (Stil und typische Fehler), mypy (Typen) und pytest (Tests) an einer Stelle konfiguriert.
- `.gitignore` schließt Daten, Ergebnisse und `.env` aus.
- `.pre-commit-config.yaml` prüft vor jedem Commit und entfernt Notebook-Outputs.
- `Makefile` mit Kurzbefehlen.

### 3. Gemeinsame Bibliothek `ds-core` geschrieben

Config-Prüfung, atomares Schreiben, Run-Tracking, Bootstrap-Intervalle und CLI. Ein Simulationstest prüft, ob die Intervalle ungefähr die versprochene Abdeckung haben.

### 4. Vier Templates geschrieben

- `tabular-ml`: Klassifikation und Regression mit drei Split-Strategien.
- `timeseries-forecasting`: Rolling-Origin-Backtest mit getrennten Folds für Auswahl und Test.
- `ab-test`: Stichprobenplanung, SRM-Prüfung, CUPED und Holm-Korrektur.
- `data-pipeline`: Validierung, Quarantäne und Quality Gate.

Beim Testen gefunden und behoben:

- **Prognoseintervalle:** Die Breite war um einen Rang zu groß berechnet. Ein Test mit bekanntem Ergebnis hat das aufgedeckt.
- **Datenpipeline:** Sie stürzte ab, wenn keine einzige Zeile ungültig war.
- **Projektgenerator:** Neue Projekte verstießen je nach Name gegen die Import-Sortierung, die CI wäre fehlgeschlagen. Der Generator formatiert die Kopie jetzt selbst. Aufgefallen ist das erst im frischen Klon (Schritt 9).
- **`pandas-stubs`:** wieder entfernt, weil fast nur Fehlalarme kamen.

### 5. Projektgenerator geschrieben

`scripts/new_project.py` kopiert ein Template und benennt das Paket um. Er überschreibt nie ein vorhandenes Projekt und lehnt ungültige oder bereits vergebene Namen ab. `scripts/run_all.py` führt alle Pipelines aus.

### 6. Zwei Beispielprojekte erzeugt

`breast-cancer` und `co2-forecast` entstanden mit dem Generator und wurden danach auf echte Daten angepasst. Was genau geändert wurde, steht im jeweiligen README.

### 7. GitHub-Workflows angelegt

- `ci.yml` prüft jeden Pull Request und jeden Push auf `main`.
- `run-pipeline.yml` startet eine einzelne Pipeline per Klick.
- `dependabot.yml` schlägt monatlich Updates vor.

### 8. Dokumentation geschrieben

README, Anleitung, Architektur, Methodik-Checkliste und dieses Protokoll. Dazu ein README pro Template, Projekt und Bibliothek.

### 9. Geprüft

In einem frischen Klon wurden alle Pakete neu installiert und danach geprüft:

- Ruff und mypy ohne Befund, alle 69 Tests bestanden.
- Alle sechs Pipelines liefen von `fetch-data` bis zum Report.
- Aus jedem der vier Templates wurde ein neues Projekt erzeugt; die Tests und Stilprüfungen dieser Projekte bestanden.
- Alle internen Links in den Markdown-Dateien zeigen auf vorhandene Dateien.

Zusätzlich die Intervallabdeckung im Forecast-Template über 60 simulierte Reihen: im Mittel 83 % bei nominal 80 %, bei einzelnen Reihen 42 % bis 100 %.

## Nicht geprüft

- **GitHub-Workflows:** Sie laufen erst nach dem Push. Lokal wurden nur dieselben Befehle ausgeführt.
- **GitHub Pages:** Ob das korrigierte Theme sichtbar wird, hängt davon ab, ob Pages im Repo aktiviert ist.
- **Windows und macOS:** Getestet wurde nur unter Linux.

## Offene Entscheidungen

- **Lizenz:** fehlt. Bei einem öffentlichen Repo sollte der Eigentümer eine wählen.
- **`archive/`:** kann gelöscht werden, wenn die Dateien nicht mehr gebraucht werden.
- **Branch-Schutz:** Damit die CI fehlerhafte Änderungen wirklich blockiert, muss sie in den GitHub-Einstellungen für `main` als Pflicht gesetzt werden.
