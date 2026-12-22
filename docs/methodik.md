# Methodik-Checkliste

Was die Templates automatisch absichern, und was weiterhin selbst geprüft werden muss.

## Vor dem Start

- [ ] Welche Entscheidung hängt vom Ergebnis ab? Ohne Antwort ist keine Metrik sinnvoll wählbar.
- [ ] Wie gut ist die einfachste Lösung? Alle Prognose-Templates vergleichen deshalb mit einer Baseline.
- [ ] Wer oder was fehlt in den Daten? Auswahlverzerrung lässt sich später nicht wegmodellieren.

## Leakage

| Risiko | Absicherung im Template | Selbst prüfen |
|---|---|---|
| Statistiken aus Testdaten im Preprocessing | Preprocessing steckt in der Pipeline und wird pro Fold angepasst | Eigene Features aus Aggregaten |
| Gleiche Person in Train und Test | `strategy: group` | Gibt es mehrere Zeilen pro Einheit? |
| Zukunft im Training | `strategy: time`, Rolling-Origin-Backtest | Wann war jeder Wert wirklich verfügbar? |
| Feature kennt das Ergebnis | grobe Heuristik mit Warnung | Bedeutung jeder Spalte mit Fachleuten klären |

## Evaluation

- [ ] Testset nur einmal auswerten. Wer danach weiter tunt, braucht neue Testdaten.
- [ ] Intervalle statt nur Punktwerte berichten. Die Bootstrap-Intervalle enthalten keine Trainingsvarianz.
- [ ] Bei seltenen Klassen `average_precision` zusammen mit dem Baseline-Wert ansehen, nicht nur ROC AUC.
- [ ] Werden Wahrscheinlichkeiten verwendet? Dann die Kalibrierung prüfen; der Brier Score allein reicht nicht.
- [ ] Ergebnisse für wichtige Teilgruppen getrennt ansehen.

## Experimente

- [ ] Primäre Metrik, `min_effect` und Stichprobengröße vor dem Start committen.
- [ ] Nicht früher stoppen, weil ein Zwischenstand signifikant aussieht.
- [ ] „Nicht signifikant" heißt nicht „kein Effekt". Entscheidend ist, welche Effekte das Intervall ausschließt.
- [ ] CUPED-Kovariate muss vor dem Experiment gemessen sein.

## Interpretation

- Vorhersagemodelle zeigen Zusammenhänge. Was nach einem Eingriff passiert, beantworten sie nicht; dafür braucht es ein Experiment oder ein Design zur kausalen Inferenz.
- Koeffizienten und Feature Importances sind keine Wirkungen.
