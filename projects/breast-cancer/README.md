# breast-cancer

Beispielprojekt aus dem Template [`tabular-ml`](../../templates/tabular-ml/README.md): Klassifikation von 569 Tumorproben als gut- oder bösartig. Der Datensatz ist in scikit-learn enthalten, ein Download ist nicht nötig.

## Ausführen

```bash
cd projects/breast-cancer
uv run python -m breast_cancer fetch-data
uv run python -m breast_cancer run
```

## Was gegenüber dem Template geändert wurde

| Datei | Änderung |
|---|---|
| `config.yaml` | Target `diagnosis`, positive Klasse `malignant`, keine ID-Spalte |
| `src/breast_cancer/data.py` | lädt den Datensatz aus scikit-learn |
| `tests/test_pipeline.py` | ein End-to-End-Test; die ausführlichen Tests liegen beim Template |

## Ergebnis (Seed 42, 114 Testzeilen)

| Metrik | Modell (95 %-Intervall) | Baseline |
|---|---|---|
| ROC AUC | 0,996 [0,987; 1,000] | 0,500 |
| Average Precision | 0,994 [0,981; 1,000] | 0,368 |
| Brier Score (kleiner ist besser) | 0,021 [0,006; 0,043] | 0,233 |

**Einordnung:** Der Datensatz ist klein, alt und bekannt dafür, dass er leicht zu trennen ist. Der Abstand zwischen logistischer Regression und Gradient Boosting ist in der Cross-Validation kleiner als die Streuung zwischen den Folds. Das Projekt zeigt die Pipeline. Es ist kein medizinisch brauchbares Modell.
