# ds-core

Gemeinsame Bausteine für alle Templates und Projekte. Hier landet nur Code, den mindestens zwei Projekte brauchen.

| Modul | Zweck |
|---|---|
| `config.py` | YAML-Config typisiert laden; unbekannte Schlüssel sind ein Fehler |
| `io.py` | CSV/Parquet lesen, atomar schreiben, SHA-256 berechnen |
| `runs.py` | Pro Lauf ein Ordner mit Config, Git-Commit, Paketversionen und Input-Hashes |
| `evaluation.py` | Bootstrap-Konfidenzintervalle, auch gepaart und auf Gruppenebene |
| `cli.py` | Einheitliches CLI: `python -m <paket> <command> --config <pfad>` |
| `errors.py` | `DsError` für erwartbare Fehler (Exit-Code 2, ohne Traceback) |

**Vorsicht bei Änderungen:** Sie wirken sofort auf alle Projekte. Deshalb testet die CI immer das gesamte Repo.
