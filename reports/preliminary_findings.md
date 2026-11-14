# Erste Auswertung (explorativ)

Ziel: sehen, ob sich die drei Fragen aus dem Pitch mit den Daten bearbeiten lassen. Alle Zahlen stammen aus `reports/preliminary_output.txt` (erzeugt von `src/analysis/preliminary.py`).

**Wichtig:** Die Hypothesen aus dem Pitch standen vor dem Blick in die Daten. Wer sie jetzt ändert, sollte das als nachträglich (explorativ) kennzeichnen.

## Daten

- 12 Monate (2025-11 bis 2026-10), jeweils alle Fahrten, die die Region berühren: 16,9 Mio. Halte, 1,37 Mio. Fahrten, 196 MB lokal (`data/interim`, nicht im Repo). Die Extraktion dauert ca. 3 Minuten (einmal 429-Limit von Hugging Face).
- Region = Bounding-Box um Thüringen: 602 Stationen (inkl. Leipzig, Halle, Göttingen, Hof). Nach Entfernen von Bus/SEV bleiben 11,3 Mio. Halte an Regionsstationen.
- **`train_line_ride_id` ist keine eindeutige Fahrt.** Sie wiederholt sich im Schnitt an 12,7 Tagen pro Monat. Der Fahrtschlüssel ist `id` ohne die Haltenummer am Ende (Mai 2026: 1,28 Mio. Fahrten, keine doppelten Halte).
- `delay_in_min` ist die Abfahrtsverspätung (am letzten Halt die Ankunftsverspätung). Änderungszeiten fehlen nie, wenn Planzeiten da sind. Bei 3,3 % der Fahrten fehlen Halte in der Nummerierung; diese Abschnitte werden ausgeschlossen.

## RQ1: Wo entsteht Verspätung? (H1: Zuwachs in/vor Knoten größer)

- Insgesamt sinkt die Verspätung auf der Strecke leicht (−0,13 Min im Mittel) und steigt an Halten (+0,27 Min). Der Median ist fast überall 0, die Effekte sind klein.
- Der Rohvergleich Knoten (Halle/Erfurt/Leipzig) vs. andere ist verzerrt: Knotenabschnitte sind im Plan viel länger (18,7 vs. 4,5 Min). Bei **gleicher geplanter Fahrzeit** bleibt der Unterschied bei 1–20 Min bestehen (z. B. 11–20 Min: 10,6 % vs. 6,1 % der Abschnitte mit Zuwachs ≥ 3 Min), bei > 20 Min nicht (17,8 % vs. 16,0 %, Mittelwert 0,31 vs. 0,36).
- Am Halt: bei geplanten 2–3 Min Halt wächst die Verspätung an Knoten im Mittel um +1,07 Min, an anderen Stationen −0,03 Min (n = 98.763 vs. 492.330).
- **Einschätzung:** H1 wird gestützt, aber mit kleinen Effekten (meist unter 1 Min im Mittel). Besser vergleichbar sind Anteile mit Zuwachs ≥ 3 Min als Mittelwerte. Halle und Leipzig stehen nicht in den Top 12 nach Zuwachs, Erfurt und Göttingen schon.

## RQ2: Wo erleben Fahrgäste Verspätung? (H2)

- Quote verspäteter Halte (≥ 6 Min) in der Region: 11,3 %. Stationen mit ≥ 3.000 Halten: von 0,9 % bis 30,6 %.
- Zugtypen: ICE 43 %, IC 35 %, ABR 16 %, RE 17 %, S 10 %, `ag` 8 %, `STB` 6 %.
- Die Top 15 bestehen aus Göttingen, Gotha, Mühlhausen und mehreren kleinen Stationen, die offenbar an denselben Regionalstrecken liegen (Mühlhausen–Gotha, Kyffhäuser-/Unstrut-Gebiet). **Die Strecke, nicht die Station, ist vermutlich die sinnvollere Einheit.**
- Rangkorrelation Quote vs. Position in der Fahrt: 0,0; Quote vs. mittlerer Zuwachs: 0,24. Von den 20 Stationen mit höchster Quote sind nur 5 auch unter den 20 mit höchstem Zuwachs.
- **Einschätzung:** Der erste Teil von H2 (Ranglisten unterscheiden sich) stimmt. Die Erklärung „am Ende langer Fahrten“ stimmt nicht: Die mittlere Position ist überall ca. 0,5, weil wir ganze Fahrten behalten und die Region in der Mitte liegt.
- **Offen:** Die niedrigsten Quoten (ca. 1 %) liegen an `ag`-Stationen (Bad Rodach, Großwalbur, Helmbrechts, Wüstenselbitz) und an einer CB-Station. Verspätungen von 1–5 Min kommen dort vor, es fehlen also nicht einfach die Echtzeitdaten. Ob die Strecken wirklich so pünktlich sind, wissen wir nicht.

## RQ3: Wann ist die Quote gestörter Halte am höchsten? (verspätet ≥ 6 Min oder ausgefallen)

| Hypothese | Ergebnis | Status |
|---|---|---|
| H3a Wochenende höher | Wochenende 10,9 % vs. Werktag 13,9 %; auch getrennt: Fern 40,4 vs. 47,6 %, Regional 10,2 vs. 13,1 %; Zusammensetzung (Fernanteil) fast gleich | **widerlegt**, Gegenrichtung |
| H3b tagsüber (6–18) höher als abends/nachts | gesamt 13,0 vs. 13,3 % (unter 1 Prozentpunkt); Fern 42,7 vs. 51,2 % (abends höher); Regional 12,3 vs. 12,5 % | **widerlegt/nicht belegt** |
| H3c Winter höher als Sommer | Winter 13,1 % vs. Sommer 15,6 %; Fern 44,1 vs. 54,3 % | **widerlegt**, Gegenrichtung |

- **Stundenverlauf:** Minimum um 4–5 Uhr (ca. 6 %), Anstieg bis zum Maximum um 16–18 Uhr (Werktag ca. 17 %, Wochenende ca. 13,5 %), danach ca. 14–15 %. Die Zweiteilung 6–18 / 18–6 trifft das Muster nicht gut. Nachts (0–3 Uhr) sind die Werte wegen weniger Züge unsicher (Spitze um 2 Uhr mit 22 % ist vermutlich Rauschen).
- **Monate:** Höchstwerte im Juni 2026 (18,4 %) und Januar 2026 (16,3 %), Tiefstwerte im April (10,6 %). Winter/Sommer ist mit nur einem Jahr kaum von einzelnen Monaten zu trennen; der Juni treibt den Sommerwert.
- Feiertage sind nicht ausgeschlossen; Baustellen, Wetter und Ferien nicht kontrolliert. Ursachen sind mit diesen Daten nicht bestimmbar.

## Fazit zur Machbarkeit

Die Daten tragen alle drei Fragen. Die Pipeline läuft in Minuten, die Datenmenge ist unproblematisch. Die Effekte bei RQ1 sind klein; RQ2 sollte eher auf Strecken/Linien als auf einzelne Stationen zielen; bei RQ3 liegen die Hypothesen in den Daten in drei von drei Fällen gegenläufig.

## Nicht geprüft

- Ob die Region mit der Bounding-Box dem entspricht, was wir „Thüringen und angrenzende Knoten“ nennen wollen (Göttingen und Hof haben großen Einfluss).
- Statistische Tests und Unsicherheiten (nur Mittelwerte und Anteile).
- Linien-/Streckenebene für RQ2, Folgezug-Effekt, Feiertage.
- Ob 1,2 % späte Halte an den ruhigsten Stationen echt sind.
