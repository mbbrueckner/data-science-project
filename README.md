# Verspätungen auf den Regionalstrecken der Erfurter Bahn und der Süd-Thüringen-Bahn

Projekt im Modul „Skriptsprachen für Data Science“ (WiSe 2026/27, FSU Jena), Yannik Köllmann und Mika Brückner.
Wir untersuchen, **wo, wann und wie stark** Verspätungen bei der Erfurter Bahn (EB) und der Süd-Thüringen-Bahn (STB) entstehen, nicht *warum*.

## Dokumentation

- [`pitch.md`](pitch.md): Projektpitch mit Forschungsfragen und Hypothesen
- [`reports/results.md`](reports/results.md): Ergebnisse zu RQ1 bis RQ3 und Einschränkungen
- [`docs/decisions.md`](docs/decisions.md): Entscheidungen und Abweichungen vom Pitch, jeweils mit Begründung

## Daten

Quelle ist der Datensatz [`piebro/deutsche-bahn-data`](https://huggingface.co/datasets/piebro/deutsche-bahn-data) (Hugging Face, CC BY 4.0, Daten der Deutschen Bahn). Das Skript liest die Monatsdateien direkt von dort und behält alle Fahrten der Erfurter Bahn (`EB`) und Süd-Thüringen-Bahn (`STB`) mit allen Halten. Es entstehen drei Tabellen in `data/processed` (nicht im Repository):

- `stops.parquet`: ein Halt je Zeile mit Ankunfts- und Abfahrtsverspätung (`ad`, `dd`), Ausfall-Flag, Position in der Fahrt, Zeitmerkmalen, Verspätung der zwei vorherigen Halte und Knoten-Flag
- `sections.parquet`: ein Paar aufeinanderfolgender Halte je Zeile mit Verspätungszuwachs und geplanter Fahrzeit
- `hubs.parquet`: Zahl der Regionallinien je Station

## Reproduzieren

Voraussetzungen: Python 3.12 und [uv](https://docs.astral.sh/uv/). Internetzugang, die Rohdaten werden direkt aus Hugging Face gelesen (nur die benötigten Spalten, DuckDB).

```bash
git clone git@github.com:mbbrueckner/data-science-project.git
cd data-science-project
uv sync
```

Reihenfolge (jeweils aus dem Projektordner):

```bash
# 1. Daten holen und auf EB/STB filtern -> data/interim/ebstb (ca. 10 Minuten, bei Hugging-Face-Limit mit Wartepausen)
uv run python src/data/make_dataset.py

# 2. Bereinigen und Tabellen bauen -> data/processed (Sekunden)
uv run python src/features/build_features.py

# 3. Exploration und Analysen (je Sekunden bis eine halbe Minute)
uv run python src/analysis/explore.py | tee reports/exploration_output.txt
uv run python src/analysis/rq1.py | tee reports/rq1_output.txt
uv run python src/analysis/rq2.py | tee reports/rq2_output.txt
uv run python src/analysis/rq3.py | tee reports/rq3_output.txt
```

Ein einzelner Monat lässt sich mit `uv run python src/data/make_dataset.py 2026-05` laden. Die Dateien in `data/` sind nicht im Repository (`.gitignore`).

## Struktur

```
src/data/make_dataset.py        Download und Filter (DuckDB), schreibt data/interim/ebstb
src/features/build_features.py  Bereinigung, Knoten, Linien, Tabellen hubs/stops/sections in data/processed
src/analysis/explore.py         Datenübersicht und Qualitätsprüfung
src/analysis/rq1.py ... rq3.py  Analysen und Tests zu RQ1 bis RQ3
src/models/                     RQ4 (Gerüst; Entwurf auf Branch wip/rq4-models)
src/pitch_checks/               Hilfsskripte aus der Pitch-Phase (Datenquelle geprüft)
src/analysis/preliminary.py     erste explorative Auswertung auf Basis einer Bounding-Box (veraltet, nicht reproduzierbar)
reports/                        Ausgaben der Skripte, Abbildungen, results.md
docs/decisions.md               Entscheidungen und Abweichungen vom Pitch
pitch.md                        Projektpitch
```

## Lizenz und Quelle

Die Daten stammen von der Deutschen Bahn (CC BY 4.0), bereitgestellt von [piebro/deutsche-bahn-data](https://github.com/piebro/deutsche-bahn-data).
