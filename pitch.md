# Verspätungen in Thüringen: Regionalstrecken der Erfurter Bahn und Süd-Thüringen-Bahn

Modul: Skriptsprachen für Data Science (WiSe 2026/27), FSU Jena
Team: Yannik Köllmann, Mika Brückner
Stand: Präsentation vom 23. November 2026. Spätere Entscheidungen und Abweichungen stehen in [`docs/decisions.md`](docs/decisions.md).

## Idee

Verspätung entsteht an einer Stelle und wird entlang der Fahrt mitgeschleppt. Deshalb trennen wir zwei Sichten: der **Zuwachs je Abschnitt** (wo entsteht sie?) und die **Quote verspäteter Halte** (wo wird sie erlebt?). Wir zeigen *wo, wann und wie stark*, nicht *warum*. Verspätet heißt: mindestens 6 Minuten.

Beispiel (schematisch, keine Messwerte): Eine Fahrt startet pünktlich (0 Min), erreicht Halt B mit 1 Min, vor einem Knoten mit 7 Min (Zuwachs +6 auf dem Knotenabschnitt) und das Ende mit 9 Min. Die Quote verspäteter Halte zeigt erst die letzten Halte als verspätet, der Zuwachs zeigt den Knotenabschnitt.

## Daten

| | Vorhandener Datensatz | Eigene API-Abfrage |
|---|---|---|
| Quelle | `piebro/deutsche-bahn-data` (Hugging Face, CC BY 4.0) | Timetables-API der Deutschen Bahn |
| Zeitraum | ein volles Jahr (Nov. 2025 bis Okt. 2026) | erst ab Sammelbeginn, H3c entfällt |
| Aufwand | Parquet, keine eigene Erhebung | Takt und Umfang selbst bestimmt, nur Stationen unserer Linien |
| Nachteile | einzelne Stunden fehlen | keine neuen Abonnements (OpenBoards) |
| Zukunft | Monate bleiben nutzbar | |

Die Entscheidung fällt zu Projektbeginn, auch ein Mix ist möglich. **Filter:** alle Fahrten von EB und STB, von jeder Fahrt bleiben alle Halte. In den Daten sind die Unternehmen über das Zugtyp-Kürzel (`EB`, `STB`) erkennbar, die Linie über `line_number`; das Kürzel `STB` enthält auch die Saarbahn (Linie 1), sie wird ausgeschlossen.

## Forschungsfragen und Hypothesen

Ein *Streckenabschnitt* ist die Strecke zwischen zwei aufeinanderfolgenden Halten einer Fahrt. Zuwachs = Verspätung am Zielhalt minus Verspätung am Starthalt. Ein *Knotenbahnhof* ist eine Station, an der mindestens drei Linien halten (z. B. Erfurt Hbf).

**RQ1: Wo entsteht Verspätung?** Auf welchen Streckenabschnitten nimmt die Verspätung am stärksten zu?
- **H1:** Der mittlere Verspätungszuwachs ist auf Knotenabschnitten größer als auf allen übrigen Abschnitten.
- Test: Mann-Whitney-U mit Effektgröße.

**RQ2: Wo wird sie erlebt?** Welche Halte haben die höchste Quote verspäteter Ankünfte, und sind das dieselben, an denen die Verspätung zunimmt?
- **H2:** Die Rangfolge nach Quote unterscheidet sich von der Rangfolge nach Zuwachs (Spearman ρ < 0,5), weil sich Verspätung bis zum Fahrtende ansammelt.
- Nur Ankünfte, gruppiert nach Position im Fahrtverlauf (Anfang, Mitte, Ende). Test: Spearman.

**RQ3: Wann ist es am schlimmsten?** Wann ist die Quote verspäteter oder ausgefallener Halte am höchsten?
- **H3a (Wochentag):** Wochenende (Sa, So) höher als Werktage (Mo bis Fr).
- **H3b (Tageszeit):** Tagsüber (6 bis 18 Uhr) höher als abends und nachts.
- **H3c (Jahreszeit):** Dezember bis Februar höher als Juni bis August. Braucht den vollen Jahreszyklus, also den vorhandenen Datensatz.
- Test: χ² mit Effektgröße. Ein Unterschied zählt erst ab 1 Prozentpunkt, da p-Werte bei vielen Zeilen wenig aussagen. Ausfälle zählen mit, sonst sähen Zeiten mit vielen Sperrungen fälschlich besser aus.

**RQ4: Lässt sie sich vorhersagen?** Wie gut lässt sich klassifizieren, ob ein Halt verspätet ist, und wie groß die Verspätung?
- **H4:** Mit der Verspätung der zwei vorherigen Halte ist der F1-Wert auf den Testdaten höher als nur mit Station, Wochentag und Uhrzeit.
- Modelle (scikit-learn): logistische Regression, Random Forest, Gradient Boosting, MLP. Split nach Kalenderwochen (70/15/15 %). H4 auf Testdaten mit Bootstrap-Konfidenzintervall. Zusätzlich die Minuten schätzen (MAE) gegen die Basis „Verspätung des vorherigen Halts“.

## Vorgehen

1. **Daten holen und filtern:** Monatsdateien lesen oder API abfragen, Filter auf EB und STB, als kleine lokale Datei speichern.
2. **Bereinigen und explorieren:** Ausreißer, fehlende Werte, Bus und Ersatzverkehr, fehlende Stunden; Verteilungen, Linien und Stationen.
3. **Analyse RQ1 bis RQ3:** Mann-Whitney, Spearman, χ²; Visualisierung (z. B. Zuwachs je Abschnitt und Quote je Station).
4. **Modell RQ4:** Merkmale bauen, Modelle trainieren und auf den Testdaten evaluieren (scikit-learn).

Wir prüfen, ob die Muster für beide Unternehmen und für einzelne Linien gelten. Alle Schritte sind in einem Repository mit README (Anleitung zum Herunterladen der Daten und zum Reproduzieren) dokumentiert.

## Grenzen und Risiken

- **Wo und wann, nicht warum:** Baustellen, Störungen, Wetter und Ferien stecken nicht in den Daten.
- **Keine Fahrgastzahlen:** Auslastung ist nicht messbar.
- **Umfang:** Wird es zu viel, streichen wir zuerst H3b und H3c.
