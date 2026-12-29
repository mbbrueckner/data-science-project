# Entscheidungen und Abweichungen vom Pitch

Hier stehen Entscheidungen, die vom Pitch ([`pitch.md`](../pitch.md)) abweichen oder die dort offen waren, jeweils mit Begründung. Sie gehören in Bericht und Präsentation.

## Datenquelle

Vorhandener Datensatz [`piebro/deutsche-bahn-data`](https://huggingface.co/datasets/piebro/deutsche-bahn-data) statt eigener API-Abfrage. Er enthält die Monate Nov. 2025 bis Okt. 2026 vollständig, die Extraktion dauert wenige Minuten, und er trägt H3c (Jahreszeit). Die Rohdaten werden direkt aus Hugging Face gelesen.

## Filter

Alle Fahrten mit Zugtyp `EB` oder `STB`, mit allen Halten der Fahrt (auch außerhalb Thüringens). Die Saarbahn (STB-Linie 1) wird ausgeschlossen. Der Fahrtschlüssel ist die Halt-`id` ohne die Haltenummer am Ende, weil `train_line_ride_id` sich über Tage wiederholt.

## Zeitraum: 14.12.2025 bis 31.10.2026

Statt 12 Monaten. Vor dem Fahrplanwechsel fuhren auf diesen Linien andere Betreiber (z. B. HLB, ME, SMD): Im November 2025 gibt es keine EB/STB-Zeilen, im Dezember erst ab dem 14. Für H3c ist der Dezember deshalb nur zur Hälfte dabei.

## Knotenbahnhöfe: feste Liste

Erfurt Hbf, Gera Hbf, Leipzig Hbf, Arnstadt Hbf, Saalfeld (Saale). Die Regel „mindestens 3 Linien“ aus dem Pitch markiert 74 Stationen und 44 % aller Halte als Knoten, mit 5 Linien sind es noch 28 Stationen und 20 %, darunter kleine Haltepunkte an denselben Strecken (Liniennummern sind uneinheitlich). Ein Knoten ist für uns ein Bahnhof mit viel Betrieb, an dem aktiv umgestiegen wird. Ein Graph-Grad (Zahl der Nachbarhalte) taugt nicht, weil Züge Halte überspringen. Die Liste steht in `src/features/build_features.py` (`HUBS`); die Zahl der Linien je Station liegt in `data/processed/hubs.parquet` für Prüfungen mit anderen Schwellen.

## Verspätung aus Zeitstempeln

`delay_in_min` ist die Abfahrtsverspätung und nur am letzten Halt die Ankunftsverspätung. Wir berechnen Ankunfts- und Abfahrtsverspätung aus geplanter und tatsächlicher Zeit. Differenzen ab 600 Minuten gelten als ungültig und werden verworfen.

## Bereinigung

- Halte ohne Plan-Eintrag (`has_plan_record`) entfallen, weil ohne Planzeit keine Verspätung berechenbar ist (ca. 10.000 Zeilen).
- Ausgefallene Halte bleiben mit Flag `canceled` in den Daten und zählen in RQ3 als gestört.
- Linien werden normalisiert: Leerzeichen entfallen (`RB 41` = `RB41`), reine Zahlen werden zu `RB<Zahl>`.
- Fahrten mit Lücken in der Haltenummerierung (3,5 %) bleiben, aus Abschnitten und Vorverspätungen über eine Lücke hinweg wird aber nichts gebildet.

## Ersatzzüge bleiben drin

413 Halte von 38 Fahrten (Flag `is_replacement`). Sie haben keinen Plan-Eintrag, aber echte Planzeiten, und ein ausgefallener Zug samt Ersatz soll keine Verspätung verstecken. Der ersetzte Originalzug wird über `replaced_train_number` am selben Tag erkannt (`is_replaced`, 34 Fahrten). Beide Seiten zählen aktuell getrennt; die Ersatzzug-bedingten Ausfälle sind nur 2,8 % aller Ausfälle.

## Fehlende Stunden

Laut Projektseite des Datensatz-Autors fehlen Stunden (u. a. Februar 7, März 10, April 34, Mai 30, Juli 102, meist nachts). Wir markieren die erkennbaren in `suspect_hour` (Julinächte 18. bis 25.7. und Stunden mit mindestens 10 Halten ohne jede Verspätung) und schließen sie in RQ3 und RQ4 aus. Die Quote ändert sich dadurch kaum; nicht alle Lücken sind in den Daten erkennbar.

## Auswertung

- **RQ1:** Vergleich innerhalb von Klassen gleicher geplanter Fahrzeit, weil Knotenabschnitte länger geplant sind. Zusätzlich eine nachträgliche (explorative) Auswertung der beiden Enden der Verteilung (große Zuwächse und großer Abbau), weil der Mittelwert sie verdeckt.
- **RQ2:** Mindestens 500 Ankünfte je Halt. Spearmans p-Wert prüft nur ρ = 0 und taugt für H2 nicht, deshalb Bootstrap-Intervall über die Halte.
- **RQ3:** Ein Unterschied zählt ab 1 Prozentpunkt. Zugdichte (Halte pro Station und Stunde) wird nur aus EB/STB-Halten berechnet.

## RQ4 aufgeschoben

Ein erster Lauf (ein Split, Standard-Hyperparameter) war zu schnell gebaut und ist nicht verwertbar. Der Entwurf für einen sauberen Aufbau (zeitliche Kreuzvalidierung über Wochenblöcke, Tuning, unberührte Testwochen, zusätzlich eine Fahrtende-Variante) liegt auf dem Branch `wip/rq4-models`. Der MLP war dort zu langsam, das Gitter müsste verkleinert werden.
