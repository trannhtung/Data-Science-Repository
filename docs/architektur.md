# Architektur und Entscheidungen

## Überblick

```text
templates/<name>  --new_project.py-->  projects/<name>
        \                                   /
         \------> packages/ds-core <-------/

config.yaml --> fetch-data --> data/ --> run --> artifacts/<lauf>/
```

Alle Pakete haben dieselbe Form: `config.yaml` steuert, `data.py` beschafft Daten, `pipeline.py` enthält den Ablauf, `__main__.py` ist das CLI. Projekte importieren `ds-core`, aber nie andere Projekte.

## Entscheidungen

| Entscheidung | Warum | Nachteil | Wann ändern? |
|---|---|---|---|
| Ein Monorepo als uv-Workspace | Gemeinsamer Code, eine CI, eine Lock-Datei | Alle Projekte müssen sich auf Paketversionen einigen | Bei Versionskonflikten das Projekt aus `members` nehmen oder in ein eigenes Repo ziehen |
| Templates sind lauffähige Pakete statt Platzhalter-Dateien | Sie werden wie normaler Code getestet und veralten nicht unbemerkt | Der Generator ersetzt nur Namen, er stellt keine Fragen | Bei vielen Varianten pro Template: Copier |
| Projekte sind Kopien des Templates | Jedes Projekt lässt sich frei ändern | Verbesserungen am Template kommen nicht automatisch an | Bei vielen Projekten: Copier mit Update-Funktion, oder mehr Code nach `ds-core` |
| Pipelines sind normale Python-Funktionen | Leicht zu lesen, zu testen und zu debuggen | Kein Caching, keine Wiederholungen, kein Zeitplan | Lange Schritte: DVC. Zeitpläne und Abhängigkeiten: Dagster, Prefect oder Airflow |
| Run-Tracking als Dateien | Kein Server nötig | Kein Vergleich vieler Läufe in einer Oberfläche | Bei mehreren Personen oder vielen Experimenten: MLflow |
| pandas und scikit-learn | Verbreitet, für diese Datenmengen ausreichend | Daten müssen in den Speicher passen | Ab einigen GB: DuckDB oder Polars |
| Typprüfung ohne `pandas-stubs` | Die Stubs meldeten fast nur Fehlalarme | Falsche Spaltennamen und dtypes fallen erst zur Laufzeit auf | Wenn die Stubs besser werden |

## Bewusst nicht enthalten

- **Model Serving und Docker:** hängen von der Zielumgebung ab, die noch offen ist.
- **Deep Learning, NLP, Bildverarbeitung:** brauchen eigene Templates und meist eine GPU.
- **Hyperparameter-Tuning:** lohnt sich erst, wenn Daten und Zielmetrik feststehen.
- **Lizenz:** Das Repo ist öffentlich, hat aber keine. Andere dürfen den Code damit formal nicht nutzen. Diese Entscheidung liegt beim Eigentümer.

## Sicherheit

- `data/`, `artifacts/` und `.env` sind in `.gitignore`. Das schützt nicht vor `git add -f`.
- GitHub Actions sind auf Commit-Hashes fixiert und haben nur Leserechte.
- `model.joblib` basiert auf Pickle: nur selbst erzeugte Dateien laden.
