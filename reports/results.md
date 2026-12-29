# Ergebnisse

Stand der Auswertung zu RQ1 bis RQ3. Die Tabellen stehen in `reports/rq1_output.txt` bis `rq3_output.txt` und `reports/exploration_output.txt`, die Abbildungen in `reports/figures/`. Abweichungen vom Pitch und Entscheidungen: [`docs/decisions.md`](../docs/decisions.md). Verspätet heißt mindestens 6 Minuten.

## Daten

2,30 Mio. Halte von 184.918 Fahrten auf 21 Linien (EB 210 Stationen, STB 80), 14.12.2025 bis 31.10.2026. 0,73 % der Halte sind ausgefallen, 7,1 % mindestens 6 Minuten verspätet. Die Quote verspätet oder ausgefallen liegt bei EB 8,7 %, bei STB 6,1 %. Die Hälfte der Halte hat genau 0 Minuten Abfahrtsverspätung.

## RQ1: Wo entsteht Verspätung? (H1)

Der mittlere Zuwachs ist auf Abschnitten, die an einem Knoten enden, **nicht größer** als auf anderen (standardisiert −0,12 Min bei gleicher geplanter Fahrzeit). Mann-Whitney-U ist in einzelnen Klassen signifikant, aber mit Effektgrößen von 0,51 bis 0,54 (0,5 = kein Unterschied); in 4 von 6 Klassen ist der Zuwachs am Knoten sogar kleiner. H1 ist für den Mittelwert nicht gestützt.

Nachträglich (explorativ) betrachtet haben Knotenabschnitte beide Enden häufiger:

| | Knotenabschnitt | andere |
|---|---|---|
| Zuwachs ab 3 Min | 2,35 % | 1,54 % |
| Abbau ab 3 Min | 1,57 % | 0,75 % |
| Ankunft ab 6 Min verspätet | 12,1 % | 7,4 % |

Der Abbau hängt an der Verspätung am Start (bei 3 bis 5 Min Vorverspätung 4,3 % gegen 1,0 %), das passt zu Pufferzeit am Knoten; das ist eine Deutung. Der Zuwachs ab 3 Min liegt mit +0,8 Prozentpunkten knapp unter der Mindestschwelle von 1. Je Knoten ist das Bild uneinheitlich (Erfurt +3,7, Leipzig −0,5 Prozentpunkte).

## RQ2: Wo wird Verspätung erlebt? (H2)

**Gestützt.** Spearman-ρ zwischen Quote verspäteter Ankünfte und mittlerem Zuwachs je Halt: −0,08 [−0,21; 0,06] (214 Halte, Bootstrap-Intervall). Mit dem Anteil großer Zuwächse: 0,36 [0,23; 0,48]. Die Intervalle liegen unter 0,5, auch getrennt nach Position in der Fahrt und beim Betreiber (Ausnahme: EB mit Anteil großer Zuwächse, obere Grenze 0,53). Von den 20 Halten mit der höchsten Quote sind nur 3 auch unter den 20 mit dem größten mittleren Zuwachs.

Die Quote verspäteter Ankünfte steigt entlang der Fahrt: 5,1 % am Anfang, 7,6 % in der Mitte, 9,0 % am Ende. Höchste Quoten haben Leipzig Hbf (25,1 %), Mehltheuer (19,3 %) und Gera Hbf (18,7 %). Beim größten Zuwachs sticht Bad Salzungen heraus (41 % der Abschnitte ab 3 Min, Anstieg von Dezember bis Oktober): vermutlich eine dauerhafte Langsamfahrstelle, nicht geprüft.

## RQ3: Wann ist die Quote am höchsten? (H3a bis H3c)

Quote der Halte, die verspätet oder ausgefallen sind (7,7 % insgesamt). Differenz standardisiert innerhalb von Betreiber und Stunde (H3b: Betreiber und Wochenende):

| Hypothese | Gruppe 1 | Gruppe 2 | Differenz | Ergebnis |
|---|---|---|---|---|
| H3a Wochenende höher | 5,9 % | 8,3 % (Werktag) | −2,6 Prozentpunkte | Gegenrichtung |
| H3b tagsüber höher | 7,6 % | 7,8 % (Abend/Nacht) | −0,2 | nicht gestützt |
| H3c Winter höher | 8,1 % | 8,3 % (Sommer) | −0,3 | nicht gestützt |

Mit der Zugdichte (Halte pro Station und Stunde) als zusätzlicher Schicht ändern sich die Werte kaum (−2,7, −0,3, −0,2). Am Werktag gibt es 7.594 Halte und 627 gestörte pro Tag, am Wochenende 5.967 und 352. Der Tagesverlauf passt nicht zur Zweiteilung 6–18/18–6 (Spitzen am Morgen und nachmittags, Maximum um 16 Uhr). Die Monatswerte schwanken stärker als die Jahreszeiten: April 5,4 %, Juni 10,7 %, Oktober 10,1 %.

## RQ4: Vorhersage

Noch nicht ausgewertet, siehe `docs/decisions.md`.

## Einschränkungen

- Halte derselben Fahrt sind nicht unabhängig, die p-Werte sind zu optimistisch. Wir stützen uns auf Effektgrößen.
- Die Zugdichte zählt nur EB- und STB-Halte, andere Betreiber am selben Bahnhof fehlen.
- Ein Jahr reicht nicht, um Jahreszeit von einzelnen Monaten zu trennen; der Dezember beginnt erst am 14.
- Ursachen (Baustellen, Störungen, Wetter, Ferien) sind nicht in den Daten, ebenso Fahrgastzahlen. Wir sprechen deshalb von Quoten der Halte, nicht von betroffenen Personen.
- Nachts (0 bis 3 Uhr) sind die Quoten wegen weniger Halte unsicher.
