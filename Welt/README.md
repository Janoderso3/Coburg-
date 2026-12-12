# Welt: Coburg – Neustadt bei Coburg

Spielwelt für die Strecke Coburg → Dörfles-Esbach → Rödental → Mönchröden → Neustadt bei Coburg, mit Abzweig über Mittelberg und Fischbach zum Froschgrundsee.

Sie entsteht vollständig aus offenen Karten- und Höhendaten. Google Street View wird nicht verwendet; die Nutzungsbedingungen verbieten es.

| Inhalt | Umfang |
|---|---|
| Gebiet | 10,90–11,16° Ost, 50,225–50,36° Nord (≈ 18,5 km × 15 km) |
| Kacheln | 80 Stück zu 2 km × 2 km, zusammen 3,6 Mio. Dreiecke, 34 MB (komprimiert) |
| Gebäude | 51 351 aus den Grundrissen; Satteldach bei Wohnhäusern, sonst Flachdach; Fassaden mit Fensterkoordinaten |
| Straßen | Fahrbahnbänder nach Straßenklasse, Mittellinie auf größeren Straßen; Brücken mit Platte und Pfeilern; Tunnel ausgespart |
| Bahn | Gleisbett mit Schienen, auch die Talbrücke am Froschgrundsee |
| Gewässer | Seen mit fester Spiegelhöhe, Flüsse (Itz, Röden, Lauter) als Flächen bzw. Bänder |
| Haltestellen | 640 mit Mast und H-Schild, quer zur Straße neben die Fahrbahn gestellt (575 aus den Kartendaten, 65 aus dem Fahrplan) |
| Linien | 1452, 1403, 1475, 1481, 1482 mit 46 Fahrwegen und 196 Fahrten nach VGN-Fahrplan |
| Betriebshof | beim Bahnhof Rödental, Halle, Werkstatt, Tankstelle, 9 Stellplätze |
| Gelände | Höhenraster aus Terrain Tiles (Zoom 14), Dreiecksnetz 20 m, Bodentextur ≈ 2 m/px aus Landnutzung und Landbedeckung |

## Echte Linien und Fahrpläne

Linien, Haltefolgen und Abfahrtszeiten stammen aus dem Soll-Fahrplan des VGN (Open Data, GTFS, Fahrplanjahr ab 13.12.2026), siehe `fahrplan/README.md`.

| Linie | Verlauf | Fahrwege | Fahrten |
|---|---|---|---|
| 1452 | Coburg Bahnhof/ZOB – Dörfles-Esbach – Rödental – Neustadt – Sonneberg (Nachtfahrten) | 2 | 7 |
| 1403 | Stadtbus Coburg (früher Linie 3): Scheuerfeld Sändleinweg – ZOB – Stadtmitte – Cortendorf – Dörfles-Esbach, einzelne Fahrten bis Rödental und Rosenau | 15 | 125 |
| 1475 | Rödental – Neustadt, Schulverkehr über die Dörfer | 14 | 15 |
| 1481 | Stadtbus Rödental (Ring) | 8 | 22 |
| 1482 | Stadtbus Rödental: Bahnhof – Froschgrund – Oeslau – Rosenau – Einberg | 7 | 27 |

Den genauen Straßenverlauf nennt der Fahrplan nicht. `welt_bauen.py` legt jeden Fahrweg über die echten Haltepunkte durch das Straßennetz der Karte:

- Einbahnstraßen gelten; Busspuren und Fußgängerzonen mit Busfreigabe sind befahrbar (Coburg: Georgengasse, Theaterplatz).
- Gewichts- und Höhengrenzen gelten nach den Maßen des Busses (18 t, 3,2 m), ebenso allgemeine Sperren. Sie machen eine Straße nur teuer, weil Ausnahmen wie „Linienverkehr frei“ in den Daten oft fehlen. So meidet der Bus die 2,5-t-Straße durch den Rosenau-Park, erreicht aber Gnailes.
- Jede Haltestelle hat bis zu vier mögliche Straßenstücke in der Nähe; welches der Bus nimmt, wird für die ganze Fahrt gemeinsam entschieden (kürzester Gesamtweg).
- Wenden an einer Haltestelle ist erlaubt, wenn eine Schleife deutlich länger wäre (10 Stellen, meist Endpunkte in Dörfern).
- 65 Haltepunkte des Fahrplans fehlen in den Kartendaten und sind als Mast mit H-Schild ergänzt.
- Halte außerhalb des Kartengebiets (Sonneberg, Hassenberg u. a.) stehen in der Haltestellenliste, der Bus fährt bis zum letzten Halt in der Karte.

## Betriebshof

Der Betriebshof steht beim Bahnhof Rödental, rund 270 m südwestlich vom Bahnhofsplatz, auf einer freien Fläche an der Zufahrt zum großen Parkplatz. Der echte Standort des Betreibers ist nicht bekannt; die Lage ist frei gewählt.

Er hat eine Abstellhalle mit vier Toren, Werkstatt mit Büro, Tankstelle mit Dach, neun markierte Stellplätze und einen Zaun mit Tor zur Straße. Für jeden Fahrweg gibt es in `welt.json` eine Leerfahrt vom Stellplatz bis zur ersten Haltestelle.

## Betrachter

- Linie wählen (1452, 1403, 1475, 1481, 1482), dann den Tag (Mo–Fr, Sa, So oder ein Datum). Die Abfahrtsliste zeigt alle Fahrten, die an diesem Tag verkehren, mit Ausnahmetagen und Ferien aus dem Fahrplan.
- Eine Fahrt wählen: Haltestellenliste mit Soll-Zeiten, der Fahrweg wird auf der Karte hervorgehoben.
- **Mitfahren:** Der Bus startet im Betriebshof (abschaltbar), fährt zur ersten Haltestelle und dann die Fahrt nach Uhrzeit. Ist er zu früh, wartet er mit offenen Türen bis zur Abfahrtszeit. Die Anzeige zeigt Uhrzeit, Pünktlichkeit, Tempo, nächsten Halt und dessen Ankunftszeit. Die Reisegeschwindigkeit je Abschnitt richtet sich nach der Fahrplanzeit (innerorts höchstens 50 km/h, sonst 80 km/h).
- Haben mehrere Halte hintereinander dieselbe Minute, verteilt der Betrachter die Zeiten für die Fahrt nach der Strecke.

## Ordner

- `werkzeuge/overture_laden.py`: lädt Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung und Orte aus Overture Maps. Es werden nur die Zeilengruppen im Rechteck per HTTP-Range gelesen.
- `werkzeuge/gelaende_laden.py`: lädt die Höhenkacheln (Terrarium-Kodierung) und speichert sie als ein Raster.
- `werkzeuge/fahrplan_laden.py`: zieht die Linien 1452, 1403, 1475, 1481 und 1482 aus dem VGN-GTFS nach `fahrplan/fahrplan.json`.
- `werkzeuge/welt_bauen.py`: baut die Kacheln (glTF-Binär) und `welt.json` mit Ursprung, Kacheln, Haltestellen, Fahrwegen, Fahrplan, Betriebshof mit Leerfahrten und Orten.
- `werkzeuge/packen.sh`: komprimiert die Kacheln (meshopt, 16-Bit-Positionen) und wandelt sie für den Web-Betrachter um.
- `kacheln/`: die fertigen, komprimierten Kacheln und `welt.json`. In Unity mit glTFast und meshopt-Dekompression laden.
- `fahrplan/`: der Fahrplanauszug (`fahrplan.json`) mit Quelle und Lizenz.
- `betrachter/index.html`: Web-Betrachter (three.js). Er bietet Linien- und Fahrtauswahl, eine Übersicht, das Mitfahren nach Fahrplan hinter dem Bus oder vom Fahrerplatz aus, Halte mit Türöffnen und Bäume aus der Waldfläche.

## Neu bauen

```
python werkzeuge/overture_laden.py roh/
python werkzeuge/gelaende_laden.py hoehe.npz
python werkzeuge/fahrplan_laden.py GTFS.zip fahrplan/fahrplan.json     # GTFS.zip von www.vgn.de/opendata
python werkzeuge/welt_bauen.py roh/ hoehe.npz ausgabe/
werkzeuge/packen.sh ausgabe/
```

Benötigt werden `numpy`, `shapely` (≥ 2), `pyarrow`, `Pillow` und `mapbox_earcut`. Ein Lauf dauert etwa 80 s.

Für den Betrachter kommt noch der Bus dazu: `gltfpack -i ../Blender/Crossway/viewer/crossway.glb -o bus.glb -cc -kn -km`, dann `glb2json.py bus.glb betrachter/bus.gltf.json`.

## Koordinaten

- glTF: x = Osten, y = oben, z = Süden, in Metern.
- Ursprung: Coburg, Marktplatz (10,9646° O, 50,2582° N); 280 m ü. NN entspricht y = 0.
- Kachel `kachel_i_j` deckt Ost i·2000 … (i+1)·2000 und Nord j·2000 … (j+1)·2000 ab.

## Quellen und Lizenzen

- Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung, Orte: © OpenStreetMap-Mitwirkende, Open Database License (ODbL). Bezogen über Overture Maps Foundation, Release 2026-11-18.0. Einzelne Gebäudeumrisse und die Landbedeckung stammen dort aus weiteren offenen Quellen; die Lizenz jedes Themas steht in der Overture-Dokumentation.
- Höhen: Terrain Tiles (Mapzen/Tilezen) auf AWS Open Data, unter anderem aus SRTM und EU-DEM.
- Linien, Haltepunkte und Fahrpläne: © VGN – Verkehrsverbund Großraum Nürnberg GmbH, Open Data, Lizenz CC BY-SA 3.0 DE. Der Fahrplanauszug und die Fahrplanteile in `welt.json` stehen unter derselben Lizenz.
- Die Kacheln sind aus diesen Daten abgeleitet. Werden sie weitergegeben, gilt für die Kartendaten die ODbL: Namensnennung und Weitergabe unter gleichen Bedingungen.
