# Fahrplan

`fahrplan.json` enthält die echten Linien 1452, 1403, 1475, 1481 und 1482 im Gebiet Coburg – Rödental – Neustadt:
Haltestellen mit Lage, die Fahrwege (Haltefolgen) jeder Linie, alle Fahrten mit Soll-Ankunfts- und Abfahrtszeiten
und die Verkehrstage (Wochentage, Gültigkeit, Ausnahmetage). Fahrplanjahr ab 13.12.2026.

Erzeugt mit `werkzeuge/fahrplan_laden.py` aus `https://www.vgn.de/opendata/GTFS.zip` (Stand 10.12.2026).

**Quelle und Lizenz:** Soll-Fahrplandaten © VGN – Verkehrsverbund Großraum Nürnberg GmbH, Lizenz
[CC BY-SA 3.0 DE](https://creativecommons.org/licenses/by-sa/3.0/de/) laut
[Nutzungsbedingungen](https://www.vgn.de/opendata/Nutzungsbedingungen.txt). `fahrplan.json` ist eine Bearbeitung
(Auszug und Umformung) und steht unter derselben Lizenz. Marken und Logos des VGN werden nicht verwendet.

`werkzeuge/welt_bauen.py` legt die Fahrwege über die echten Haltepunkte durch das Straßennetz der Karte
(Einbahnstraßen, Busfreigaben und Gewichtsgrenzen aus den Kartendaten) und schreibt Wege, Fahrten und die
Leerfahrten vom Betriebshof in `welt.json`. Haltestellen außerhalb des Kartengebiets (z. B. Sonneberg) stehen im
Fahrplan, der Bus fährt bis zum letzten Halt in der Karte.
