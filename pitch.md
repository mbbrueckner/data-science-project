# Projektpitch: Wo entstehen Verspätungen im mitteldeutschen Bahnnetz?

Modul: Skriptsprachen für Data Science (WiSe 2026/27), FSU Jena
Team: Yannik Köllmann, Mika

## Idee

Wir untersuchen Zugverspätungen in Thüringen und den angrenzenden Knoten (Halle, Leipzig, Göttingen, Hof u. a.). Uns interessiert, **wo** Verspätung entsteht, **wo** Fahrgäste sie erleben und **wann** sie besonders häufig ist. Wichtig dabei: Verspätung entsteht an einer Stelle und wird dann entlang der Fahrt mitgeschleppt. Eine Rangliste von Stationen nach Verspätungsquote zeigt deshalb vor allem, wo sich Verspätung ansammelt, nicht wo sie entsteht. Die Daten zeigen *wo, wann und wie stark*, nicht *warum*; Ursachen wie Baustellen, Störungen oder Wetter sind nicht enthalten.

## Datensatz

[`piebro/deutsche-bahn-data`](https://huggingface.co/datasets/piebro/deutsche-bahn-data) (Hugging Face, Lizenz CC BY 4.0, Quelle: Timetable-API der Deutschen Bahn). Genutzt werden die Monatsdateien `monthly_processed_data/data-YYYY-MM.parquet`; jede Zeile ist ein Halt eines Zuges mit geplanter und tatsächlicher Zeit, Verspätung in Minuten, Ausfall-Markierung, Zugtyp, Fahrt-ID und Position des Halts in der Fahrt.

- **Umfang:** 23 Variablen, 28 Monate (Juli 2024 bis Oktober 2026), insgesamt ca. 210 Mio. Zeilen, 5,3 GB.
- **Zeitraum, den wir nutzen:** November 2025 bis Oktober 2026 (12 Monate, ca. 179 Mio. Zeilen). Bis Oktober 2025 enthält der Datensatz nur 131–144 große Bahnhöfe, erst ab November 2025 rund 5.300 Stationen. Nur dieser Zeitraum erlaubt regionale Auswertungen und deckt einen vollen Jahreszyklus ab.
- **Region:** Wir begrenzen die Region, nicht den Zeitraum. Die Region wird über eine Liste von Stationen (EVA-Nummern, Koordinaten aus dem Paket [`db-stations`](https://github.com/derhuerst/db-stations)) festgelegt. Von allen Zügen, die die Region berühren, behalten wir die ganze Fahrt, damit die Entstehung einer Verspätung vor der Region nicht verloren geht.
- **Größe der Region:** Für einen Testmonat (Mai 2026) ergibt eine grobe Bounding-Box um Thüringen ca. 600 Stationen und 1,0 Mio. Zeilen, mit ganzen Fahrten 1,45 Mio. Zeilen (ca. 10 % des Monats). Hochgerechnet sind das etwa 17 Mio. Zeilen für 12 Monate. Die endgültige Stationsliste legen wir zu Projektbeginn fest.

## Datenqualität (Stichprobe Mai 2026, 14,9 Mio. Zeilen)

- 3,2 % der Zeilen haben keinen Planungsdatensatz; bei 2,0 % fehlen Verspätung, Zugtyp und Zugnummer gleichzeitig.
- Erste und letzte Halte einer Fahrt haben systembedingt keine Ankunfts- bzw. Abfahrtszeit (ca. 10 % je Richtung).
- Die Verspätung reicht von −1439 bis +1437 Minuten (29 Zeilen mit Betrag ≥ 600 Min, 0,55 % negative Werte). Die Ursache klären wir in der Bereinigung.
- Busse und Ersatzverkehr (ca. 2,5 %) sind enthalten und uneinheitlich geschrieben; wir filtern sie heraus.
- Keine Koordinaten (Zuordnung über EVA-Nummer) und keine Fahrgastzahlen, Auslastung ist daher nicht messbar.

## Forschungsfragen und Hypothesen

Als verspätet gilt ein Halt mit mindestens 6 Minuten Verspätung; die Schwelle wird in der Analyse variiert.

**RQ1: Wo entsteht Verspätung?** Gemessen wird der Verspätungszuwachs zwischen aufeinanderfolgenden Halten einer Fahrt.
- **H1:** Der mittlere Zuwachs ist auf Abschnitten in und vor Knotenbahnhöfen (Halle, Erfurt, Leipzig) größer als auf Abschnitten ohne Knoten. Abschnitte mit negativem Zuwachs deuten auf Fahrplanpuffer hin, nicht auf Entwarnung.

**RQ2: Wo erleben Fahrgäste Verspätung, und weicht das von RQ1 ab?** Gemessen wird die Quote verspäteter Halte pro Station (mit Mindestzahl an Halten), kontrolliert für die Position im Fahrtverlauf.
- **H2:** Die Stationen mit der höchsten Verspätungsquote sind nicht dieselben wie die mit dem größten Zuwachs aus RQ1. Sie liegen eher am Ende langer Fahrten, weil sich dort Verspätung angesammelt hat.

**RQ3: Wann ist die Quote gestörter Halte am höchsten?** Als gestört gilt ein Halt, der mindestens 6 Minuten verspätet ist oder ausfällt (Ausfälle zählen mit, sonst sähen Zeiten mit vielen Sperrungen fälschlich besser aus). Betrachtet werden Wochentag, Tageszeit und Jahreszeit.
- **H3a:** Die Quote ist am Wochenende höher als werktags (Baustellen, Freizeitverkehr).
- **H3b:** Die Quote ist tagsüber (6–18 Uhr) höher als abends und nachts (18–6 Uhr).
- **H3c:** Die Quote ist im Winter (Dez–Feb) höher als im Sommer (Jun–Aug).
- **Auswertung:** Wegen der großen Datenmenge sind p-Werte wenig aussagekräftig. Wir legen deshalb vorab einen Mindestabstand fest, ab dem wir von „höher“ sprechen (Vorschlag: 1 Prozentpunkt), und berichten die Größe der Unterschiede. Zusätzlich werten wir Fern- und Regionalverkehr getrennt aus und prüfen, ob das Muster in beiden gilt. Zugdichte (Halte pro Station und Stunde) wird als Kontrollvariable verwendet. Wetter, Baustellen, Wochenendfahrplan und Ferien bleiben nicht kontrollierte Störfaktoren; Ursachen können wir mit diesen Daten nicht trennen.

**Mögliche Erweiterungen:** Übertragung von Verspätung zwischen aufeinanderfolgenden Zügen derselben Station; Ausfallquoten; Verknüpfung mit Wetterdaten des DWD.

## Vorgehen

1. **Daten laden und eingrenzen:** Einlesen der 12 Monatsdateien (Python, DuckDB), Filter auf Region und Zugtypen, Speichern als kleine lokale Parquet-Datei.
2. **Bereinigung:** Ausreißer, fehlende Planungsdaten, Bus und Ersatzverkehr.
3. **Exploration:** Verteilungen, Missing Values, Stationen und Zugtypen in der Region.
4. **Analyse:** Auswertung von RQ1 bis RQ3 mit Gruppierungen, Differenzen entlang der Fahrt und Vergleichen (inkl. statistischer Tests); Visualisierung mit matplotlib/seaborn.
