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
| Haltestellen | 575 mit Mast und H-Schild, quer zur Straße neben die Fahrbahn gestellt |
| Gelände | Höhenraster aus Terrain Tiles (Zoom 14), Dreiecksnetz 20 m, Bodentextur ≈ 2 m/px aus Landnutzung und Landbedeckung |

## Linienwege (Annahme)

Die frei zugänglichen Daten (Overture) enthalten **keine Buslinien-Relationen**. Der OSM-Server, die Overpass-API und Geofabrik sind aus dieser Arbeitsumgebung gesperrt. Die originalen Linienverläufe und Liniennummern sind deshalb noch nicht drin.

Bis dahin werden zwei Linienwege angenommen: Die Haltestellen dienen als Wegpunkte, die Hauptstraßen werden bevorzugt.

- Der Weg wird über das Straßennetz gesucht (Dijkstra), ohne Wenden an Haltestellen.
- Liegt eine Haltestelle so, dass der Bus nur mit Wenden oder mehr als 1,5 km Umweg hinkommt, fällt sie als Wegpunkt weg (in `welt.json` unter `ausgelassen`). Bei Linie 1 betrifft das den Theaterplatz.

| Linienweg | Länge | Halte |
|---|---|---|
| Coburg ZOB – Dörfles-Esbach – Rödental – Mönchröden – Neustadt Bahnhof | 17,0 km | 21 |
| Rödental Bahnhofsplatz – Mittelberg – Fischbach – Froschgrundsee | 9,9 km | 7 |

Für die echten Linien wird eine dieser Quellen gebraucht:

- die OSM-Linienrelationen, wenn `overpass-api.de` freigegeben wird;
- die Fahrplandaten (GTFS) des Verkehrsverbunds.

Damit lassen sich die `LINIEN` in `werkzeuge/welt_bauen.py` ersetzen.

## Ordner

- `werkzeuge/overture_laden.py`: lädt Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung und Orte aus Overture Maps. Es werden nur die Zeilengruppen im Rechteck per HTTP-Range gelesen.
- `werkzeuge/gelaende_laden.py`: lädt die Höhenkacheln (Terrarium-Kodierung) und speichert sie als ein Raster.
- `werkzeuge/welt_bauen.py`: baut die Kacheln (glTF-Binär) und `welt.json` mit Ursprung, Kacheln, Haltestellen, Linienwegen und Orten.
- `werkzeuge/packen.sh`: komprimiert die Kacheln (meshopt, 16-Bit-Positionen) und wandelt sie für den Web-Betrachter um.
- `kacheln/`: die fertigen, komprimierten Kacheln und `welt.json`. In Unity mit glTFast und meshopt-Dekompression laden.
- `betrachter/index.html`: Web-Betrachter (three.js). Er bietet eine Übersicht, das Mitfahren hinter dem Bus oder vom Fahrerplatz aus, Halte mit Türöffnen und Bäume aus der Waldfläche.

## Neu bauen

```
python werkzeuge/overture_laden.py roh/
python werkzeuge/gelaende_laden.py hoehe.npz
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
- Die Kacheln sind aus diesen Daten abgeleitet. Werden sie weitergegeben, gilt für die Kartendaten die ODbL: Namensnennung und Weitergabe unter gleichen Bedingungen.
