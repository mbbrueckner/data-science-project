# Projektpitch: Wo entstehen Verspätungen auf Thüringer Regionalstrecken?

Modul: Skriptsprachen für Data Science (WiSe 2026/27), FSU Jena
Team: Yannik Köllmann, Mika

## Idee

Wir untersuchen Zugverspätungen auf den Strecken der beiden großen Thüringer Regionalbahnunternehmen, der Erfurter Bahn (EB) und der Süd-Thüringen-Bahn (STB). Uns interessiert, **auf welchen Streckenabschnitten** Verspätung entsteht, **an welchen Halten** Fahrgäste sie erleben und **wann** sie besonders häufig ist. Zusätzlich trainieren wir ein Modell, das vorhersagt, ob ein Zug am Ende seiner Fahrt verspätet ankommt. Wichtig dabei: Verspätung entsteht an einer Stelle und wird dann entlang der Fahrt mitgeschleppt. Eine Rangliste von Halten nach Verspätungsquote zeigt deshalb vor allem, wo sich Verspätung ansammelt, nicht wo sie entsteht. Die Daten zeigen *wo, wann und wie stark*, nicht *warum*; Ursachen wie Baustellen, Störungen oder Wetter sind nicht enthalten.

Statt einer geografischen Region wählen wir die **Linien dieser beiden Unternehmen**. Das ergibt ein klar abgegrenztes Netz, in dem Fahrten, Linien und Umsteigepunkte eindeutig sind, und wir müssen keine Stationen nach Koordinaten zusammensuchen.

## Datenquelle

Grundlage ist die Timetables-API der Deutschen Bahn (DB API Marketplace). Sie liefert den Fahrplan und die aktuellen Änderungen (Verspätungen, Ausfälle) je Station. Eine Historie entsteht erst, wenn man die API regelmäßig abfragt und die Antworten speichert. Wir halten zwei Wege offen und entscheiden zu Projektbeginn:

1. **Vorhandener Datensatz:** [`piebro/deutsche-bahn-data`](https://huggingface.co/datasets/piebro/deutsche-bahn-data) (Hugging Face, CC BY 4.0). Er speichert die API-Antworten fortlaufend und stellt sie als Monatsdateien (`monthly_processed_data/data-YYYY-MM.parquet`) bereit; jede Zeile ist ein Halt eines Zuges mit geplanter und tatsächlicher Zeit, Verspätung in Minuten, Ausfall-Markierung, Zugtyp, Fahrt-ID und Position des Halts in der Fahrt.
2. **Eigene Erhebung:** Wir fragen die Timetables-API selbst ab, beschränkt auf die Stationen der ausgewählten Linien. Mika hat damit bereits Erfahrung. Vorteil: Wir bestimmen Abfragetakt und Umfang selbst und müssen keine Daten anderer Unternehmen verarbeiten. Nachteil: Es steht nur der Zeitraum ab Beginn unserer Sammlung zur Verfügung. Eine Jahreszeit-Auswertung (H3c) wäre dann nicht möglich und entfiele. Damit das Projekt für Dritte reproduzierbar bleibt, stellen wir die erhobenen Daten dann selbst bereit. Auch ein Mix ist möglich: Historie aus dem vorhandenen Datensatz, aktuelle Daten selbst erhoben.

**Zum vorhandenen Datensatz:** 23 Variablen, 28 Monate (Juli 2024 bis Oktober 2026), insgesamt ca. 210 Mio. Zeilen (5,3 GB). Bis Oktober 2025 enthält er nur die größten Bahnhöfe (ca. 130–140 Stationen), erst ab November 2025 rund 5.300. Für unsere Strecken kommt deshalb nur **November 2025 bis Oktober 2026 (12 Monate, ein voller Jahreszyklus)** in Frage. Laut Autor fehlen einzelne Stunden (im Juli 2026 z. B. 102 Stunden), das wirkt sich auf Auswertungen nach Tageszeit aus. Fahrgastzahlen sind nicht enthalten, Auslastung ist daher nicht messbar.

## Auswahl der Strecken

- **Auswahl:** Alle Fahrten der Erfurter Bahn und der Süd-Thüringen-Bahn. In den Daten sind die Unternehmen über das Zugtyp-Kürzel (`EB`, `STB`) erkennbar, die Linie über `line_number`. Das Kürzel `STB` enthält auch die Saarbahn (Linie 1); sie wird ausgeschlossen. Einzelne Linien der Erfurter Bahn reichen über Thüringen hinaus (z. B. nach Unterfranken).
- **Ganze Fahrten:** Von jeder ausgewählten Fahrt behalten wir alle Halte, damit die Entstehung einer Verspätung entlang der Strecke nachvollziehbar bleibt.

## Forschungsfragen und Hypothesen

Verspätung bedeutet hier: tatsächliche minus geplante Zeit, in Minuten. Ein *Streckenabschnitt* ist die Strecke zwischen zwei aufeinanderfolgenden Halten einer Fahrt. Ein *Knotenbahnhof* ist eine Station, an der mindestens drei Linien halten, gezählt über alle Betreiber (zu erwarten z. B. Erfurt Hbf, Arnstadt Hbf). Die betrachteten Abschnitte bleiben auf EB und STB beschränkt; die Knotenliste und der Schwellenwert ergeben sich aus den Daten.

**RQ1: Auf welchen Streckenabschnitten entsteht Verspätung, und auf welchen wird sie abgebaut?**
- **H1:** Der mittlere Verspätungszuwachs eines Streckenabschnitts (Ankunftsverspätung am Endhalt minus Abfahrtsverspätung am Starthalt, in Minuten) ist auf dem Abschnitt unmittelbar vor einem Knotenbahnhof größer als auf allen übrigen Abschnitten gleicher geplanter Länge. Ob der Effekt auch zwei Abschnitte vor dem Knoten sichtbar ist, prüfen wir zusätzlich explorativ.
- Ein negativer Zuwachs bedeutet, dass der Zug Verspätung aufholt (Fahrplanpuffer), keine Entwarnung. Verglichen wird innerhalb von Klassen gleicher geplanter Fahrzeit, weil längere Abschnitte mehr Spielraum haben. Die Haltezeit am Knoten selbst untersuchen wir in RQ1 nicht, weil dort die geplante Haltezeit (Puffer) oft länger ist.

**RQ2: An welchen Halten ist der Anteil verspäteter Ankünfte am höchsten, und wo im Fahrtverlauf liegen diese Halte?**
- **H2:** Die 10 Halte mit der höchsten Quote verspäteter Ankünfte (Anteil der Ankünfte mit mindestens 6 Minuten Verspätung an allen Ankünften des Halts) liegen im Mittel weiter hinten im Fahrtverlauf (relative Position = Haltenummer geteilt durch die Zahl der Halte der Fahrt) als die 10 Halte mit dem größten mittleren Verspätungszuwachs der Streckenabschnitte, die dort enden.
- **Hinweis zur Messung:** Halte, an denen viele Fahrten beginnen oder enden, können den Vergleich verfälschen: Am Fahrtende ist die Verspätung angesammelt, am Fahrtanfang vermutlich gering. Wir betrachten deshalb nur Ankünfte (erste Halte einer Fahrt entfallen), nehmen eine Mindestzahl an Ankünften pro Halt und werten Halte mit häufigem Fahrtende zusätzlich getrennt aus.

**RQ3: Wann ist der Anteil der Halte mit Verspätung oder Ausfall am höchsten?** Gemeint ist jeweils die Quote: der Anteil der Halte, die mindestens 6 Minuten verspätet sind oder ausfallen, an allen Halten der betrachteten Gruppe. Ausfälle zählen mit, sonst sähen Zeiten mit vielen Sperrungen fälschlich besser aus.
- **H3a:** Die Quote der Halte mit mindestens 6 Minuten Verspätung oder Ausfall ist an Wochenenden (Samstag und Sonntag) um mindestens 1 Prozentpunkt höher als an Werktagen (Montag bis Freitag).
- **H3b:** Die Quote der Halte mit mindestens 6 Minuten Verspätung oder Ausfall ist tagsüber (geplante Zeit 6–18 Uhr) um mindestens 1 Prozentpunkt höher als abends und nachts (18–6 Uhr).
- **H3c:** Die Quote der Halte mit mindestens 6 Minuten Verspätung oder Ausfall ist im Winter (Dezember bis Februar) um mindestens 1 Prozentpunkt höher als im Sommer (Juni bis August). Dafür braucht es einen vollen Jahreszyklus.

**RQ4: Wie gut lässt sich vorhersagen, ob ein Zug am Ende seiner Fahrt mindestens 6 Minuten verspätet ankommt, wenn man die Lage an einem Halt unterwegs kennt, und welche Merkmale helfen dabei?**
- **Modell:** Zielgröße ist, ob die Ankunft am letzten Halt der Fahrt mindestens 6 Minuten verspätet ist (ja/nein). Jeder Halt einer Fahrt (außer dem letzten) ist eine Beobachtung. Merkmale an diesem Halt: aktuelle Abfahrtsverspätung, Linie, Position im Fahrtverlauf, Zahl der noch folgenden Halte, geplante Restfahrzeit bis zum Fahrtende; je nach Variante zusätzlich Uhrzeit, Wochentag und Zugdichte. Wir trainieren eine logistische Regression und einen Random Forest (scikit-learn). Die Aufteilung in Training und Test erfolgt nach Monaten (Training: frühere Monate, Test: die letzten Monate), nicht zufällig, damit das Modell nicht auf Zukunft trainiert. Als Vergleich dient die einfache Regel „Die Verspätung am Fahrtende ist so groß wie am betrachteten Halt“. Weil verspätete Fahrten voraussichtlich die Minderheit sind, bewerten wir mit F1-Wert und ROC-AUC statt mit der Genauigkeit. Die Ergebnisse schlüsseln wir nach der Zahl der Halte bis zum Fahrtende auf, weil die Vorhersage kurz vor dem Ende leichter ist als am Anfang.
- **H4a (Merkmale):** Ein Modell, das zusätzlich zu den Merkmalen der Fahrt (aktuelle Verspätung, Linie, Position, Zahl der noch folgenden Halte, geplante Restfahrzeit) auch Uhrzeit, Wochentag und Zugdichte erhält, erreicht auf den Testmonaten einen um mindestens 0,02 höheren F1-Wert als dasselbe Modell ohne diese drei Merkmale.
- **H4b (Modell):** Ein Random Forest erreicht auf den Testmonaten einen höheren F1-Wert als eine logistische Regression mit denselben Merkmalen.

**Auswertung der Vergleiche (RQ1 bis RQ3):** Für jeden Vergleich führen wir einen Signifikanztest durch (Anteile: χ²-Test; Mittelwerte: Welch-t-Test). Wegen der großen Datenmenge wird aber fast jeder Unterschied signifikant; deshalb legen wir vorab einen Mindestabstand fest (1 Prozentpunkt bei Quoten) und berichten die Größe der Unterschiede. Wir prüfen, ob ein Muster für beide Unternehmen und für einzelne Linien gilt, und berücksichtigen die Zugdichte (Halte pro Station und Stunde), weil mehr Züge meist mehr Verspätung bedeuten. Wetter, Baustellen, Wochenendfahrplan und Ferien können wir nicht herausrechnen; wir sagen daher, wo und wann Verspätungen auftreten, nicht warum.

**Mögliche Erweiterungen:** Übertragung von Verspätung zwischen aufeinanderfolgenden Zügen derselben Station; Ausfallquoten; Verknüpfung mit Wetterdaten des DWD.

## Vorgehen

1. **Datenbeschaffung:** Einlesen der Monatsdateien aus dem vorhandenen Datensatz oder eigene Abfrage der Timetables-API (Python); in beiden Fällen Filter auf die Linien von EB und STB und Speichern als kleine lokale Datei.
2. **Bereinigung:** Ausreißer, fehlende Werte, Bus und Ersatzverkehr, fehlende Stunden.
3. **Exploration:** Verteilungen, Missing Values, Linien und Stationen.
4. **Analyse RQ1 bis RQ3:** Gruppierungen, Differenzen entlang der Fahrt und Vergleiche mit Signifikanztests (scipy); Visualisierung mit matplotlib.
5. **Modell RQ4:** Merkmale bauen, Modelle trainieren und auf den Testmonaten evaluieren (scikit-learn), Vergleich mit der einfachen Regel.

Alle Schritte sind in einem Repository mit README (Anleitung zum Herunterladen der Daten und zum Reproduzieren) dokumentiert.
