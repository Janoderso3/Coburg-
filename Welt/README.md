# Welt: Coburg – Neustadt bei Coburg

Spielwelt für die Strecke Coburg → Dörfles-Esbach → Rödental → Mönchröden → Neustadt bei Coburg, mit Abzweig über Mittelberg und Fischbach zum Froschgrundsee.

Sie entsteht vollständig aus offenen Karten- und Höhendaten. Google Street View wird nicht verwendet; die Nutzungsbedingungen verbieten es.

| Inhalt | Umfang |
|---|---|
| Gebiet | 10,90–11,16° Ost, 50,225–50,36° Nord (≈ 18,5 km × 15 km) |
| Kacheln | 80 Stück zu 2 km × 2 km, zusammen 6,8 Mio. Dreiecke, 62 MB (komprimiert) |
| Gebäude | 51 351 aus den Grundrissen; Geschosse und Höhen aus den Kartendaten oder nach Lage geschätzt; Sattel-, Walm-, Zelt-, Krüppelwalm-, Mansard- und Pultdächer, Flachdächer mit Attika; 15 Fassadenarten; 12 Coburger Wahrzeichen nachgebaut |
| Straßen | Fahrbahnbänder nach Straßenklasse; innerorts Gehwege mit Bordstein, außerorts Randlinien; Leitlinien, Haltlinien, Fußgängerfurten, Wartelinien mit Schildern; 652 Laternen; Brücken mit Platte und Pfeilern; Tunnel ausgespart |
| Bahn | Gleisbett mit Schienen, auch die Talbrücke am Froschgrundsee |
| Gewässer | Seen mit fester Spiegelhöhe, Flüsse (Itz, Röden, Lauter) als Flächen bzw. Bänder |
| Haltestellen | 640 mit Mast und H-Schild, quer zur Straße neben die Fahrbahn gestellt (575 aus den Kartendaten, 65 aus dem Fahrplan) |
| Linien | 1452, 1403, 1475, 1481, 1482 mit 46 Fahrwegen und 196 Fahrten nach VGN-Fahrplan |
| Betriebshof | beim Bahnhof Rödental, Halle, Werkstatt, Tankstelle, 9 Stellplätze |
| Ampeln | 85 Anlagen (78 Kreuzungen, 7 Fußgängerampeln) mit 273 Signalgebern und Haltlinien an den 211 echten Ampelstandorten |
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
- Wege, die nur mit Zweck freigegeben sind (etwa „Lieferverkehr frei“) und keine allgemeine Freigabe haben, sind für alle anderen gesperrt und deshalb ebenfalls teuer. So nimmt die Leerfahrt am Bahnhof Rödental nicht mehr die Gasse zwischen den Häusern.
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
- Beim Mitfahren hält der Bus an roten Ampeln vor der Haltlinie. Bei Gelb hält er nur, wenn es mit mäßigem Bremsen reicht.
- Haben mehrere Halte hintereinander dieselbe Minute, verteilt der Betrachter die Zeiten für die Fahrt nach der Strecke.

## Gebäude

- **Amtliche 3D-Gebäude (LoD2):** In Coburg, Dörfles-Esbach, Rödental und Neustadt (alle 2-km-Kacheln, die die Linien auf 400 m berühren, 53 564 Gebäude) stammen Grundriss, Wände und Dachflächen aus den LoD2-Daten der Bayerischen Vermessungsverwaltung. Höhen, Traufen, Firste und Dachformen sind damit gemessen statt geschätzt.
  - Der Weltbauer ergänzt, was LoD2 nicht enthält: Fenster und Haustür (Fassaden-Shader), Brandwände, Fenster im Giebel, Dachüberstand mit Traufbrett und Ortgang, Gauben und Schornsteine.
  - Wandstücke derselben Kante teilen sich die Fensterachsen. Über der Traufe zählt ein Wandstück als Giebel.
  - Art, Kennung und Farben übernimmt jedes Gebäude vom Kartengebäude, das es am meisten überdeckt; sonst gilt die Gebäudefunktion aus LoD2 (Wohnhaus, Garage, Kirche, Schule …).
  - Die Wahrzeichen bleiben eigener Nachbau. Außerhalb der LoD2-Kacheln (Thüringen, Ränder) entstehen die Gebäude wie unten beschrieben aus den Kartendaten.
- **Höhe:** Geschosszahl aus den Kartendaten, sonst die Höhe. Fehlt beides, wird geschätzt:
  - In der Altstadt 2 bis 4 Geschosse.
  - Sonst nach der Bebauungsdichte im Umkreis von gut 60 m und nach der Grundfläche.
- **Dächer:** Die Dachflächen entstehen als gerades Skelett (CGAL) über dem echten Grundriss. Dadurch passen sie auch auf Winkel-, T- und U-Häuser.
  - Dachform aus den Kartendaten, sonst nach Gebäudeart und Lage: Satteldach mit Giebeln an den schmalen Enden, Walm-, Zelt-, Krüppelwalm-, Mansard- und Pultdach.
  - Altstadt steil (50–56°), Wohnhäuser 36–48°, Hallen flach.
  - Ziegel in mehreren Rottönen, Schiefer bei Kirchen und alten Bauten.
  - Dazu Dachüberstand mit Traufbrett, Gauben, Schornsteine. Flachdächer bekommen eine Attika.
- **Fassaden:** Die Fenster zeichnet der Betrachter im Shader. So bleibt die Dreieckszahl klein.
  - 15 Arten: Putz, Altbau mit Gesimsen, Fachwerk, Laden mit Schaufenstern, Wohnblock mit Balkonen, Büro, Halle, Klinker, Sandstein, Kirche, Glas, Scheune, Garage, Renaissance, Turm.
  - Die Wahl hängt von Gebäudeart, Lage (Altstadt, Kern, Vorort, Dorf), Dichte und Größe ab.
  - Wände an Nachbarhäusern (Brandwände) bleiben ohne Fenster, die Eingangstür liegt an der Straßenseite.
  - Die Fenster liegen in einer Laibung, 14 cm hinter der Wand (Parallaxe im Shader). Unter den Sohlbänken laufen Schmutzspuren herab.
  - Der Putz hat Korn, Flecken und Regenstreifen aus einer Rauschtextur. Häuser in Altstadt und Kern bekommen einen Sockel aus Sandsteinquadern.
- **Wahrzeichen:**
  - Markt: Stadthaus (weiß, roter Sandstein, drei Zwerchhäuser, Eckerker mit Spitzhelmen), Rathaus (blaugrau, Giebeldreieck, Dachreiter mit Zwiebel, Eckerker), Prinz-Albert-Denkmal auf Sockel im Brunnenbecken.
  - Morizkirche: Nordturm mit Achteck, Welscher Haube und Laterne; niedrigerer Südturm mit Glockenhaube.
  - Veste Coburg: Fürstenbau, Kemenate, Herzogin- und Carl-Eduard-Bau, Hohes Haus, Lutherkapelle und die übrigen Bauten nach ihren Umrissen, dazu Ringmauer mit Zinnen, Futtermauern und der Wald am Festungsberg.
  - Bahnhöfe: Bahnsteige 0,76 m hoch, in Coburg mit Bahnsteigdach.
  - Schloss Ehrenburg, Landestheater, Spitaltor, Ketschentor, Judentor, Hexenturm, Blauer, Roter und Bulgarenturm.
  - Sie sind nach Kartenumriss, Fotos und Beschreibungen nachgebaut; Turmhöhen und Einzelheiten sind angenähert.
- **Kodierung im glTF** (Material `Fassade`):
  - `TEXCOORD_0.x` = Meter entlang der Wand, Fensterachsen je Wand mittig. Die Achse 200 ist die Tür, 128 die Giebelmitte.
  - `TEXCOORD_0.y` = Höhe über dem mittleren Boden + 30.
  - `COLOR_0` hat vier Werte: Farbe und in Alpha (Art + 16 · Merkmal + 64 · Variante) / 255. Merkmal 1 = ohne Fenster, 2 = Dachgeschoss im Giebel.

## Straßen und Markierungen

- **Innerorts oder außerorts:** Das entscheidet das Tempolimit aus den Kartendaten (bis 60 km/h innerorts). Fehlt es, zählen die Gebäude: mindestens drei im Umkreis von 40 m heißt innerorts.
- **Gehwege:** Innerorts gibt es Gehwege an Bundes-, Staats-, Kreis-, Gemeinde- und Wohnstraßen (2,5 m, 2,2 m bzw. 1,8 m breit).
  - Abgezogen werden Fahrbahnen, Plätze, Gleise, Gebäude, Gewässer und der Betriebshof. An Kreuzungen ergeben sich so gerundete Ecken.
  - Die Gehwege liegen 0,34 m über dem Gelände, also 0,12–0,18 m über der Fahrbahn. Die Kanten sind Bordsteine.
  - Der Bus kann über den Bordstein fahren und spürt den Absatz; er hält ihn nicht auf.
- **Leitlinie (Mittellinie):** auf Straßen ab Kreisstraße mit mindestens 6,5 m Fahrbahn.
  - Innerorts 3 m Strich, 6 m Lücke; außerorts 6 m Strich, 12 m Lücke.
  - 12 m vor Kreuzungen unterbrochen.
- **Randlinien** außerorts auf denselben Straßen, 15 m um Kreuzungen unterbrochen.
- **An Ampeln:** Haltlinie über die rechte Fahrbahnhälfte, dahinter eine Fußgängerfurt aus zwei unterbrochenen Linien (an Fußgängerampeln über die ganze Breite).
- **Vorfahrt:** An den 180 Vorfahrt-gewähren-Stellen und 27 Halt-Stellen der Kartendaten liegen eine Wartelinie (unterbrochen) bzw. eine Haltlinie. Rechts davor steht Zeichen 205 bzw. 206. Zusammen sind es 178 Schilder; die übrigen Punkte liegen auf derselben Zufahrt oder an keiner Kreuzung.
- **Laternen:** 652 Straßenlaternen an den Standorten der Kartendaten, 6,5 m hoch, mit Ausleger zur Straße.
- **Plätze:** Fußgängerplätze der Kartendaten (Markt, Albertsplatz, Schloßplatz, Theaterplatz, Bahnhofsplatz, Marktplatz Neustadt …) liegen als gepflasterte Fläche auf Gehweghöhe, ohne die Fahrbahnen.
- **Oberfläche:** Im Betrachter bekommen Asphalt in der Nähe ein feines Korn, Plätze und Gehwege Pflastersteine mit Fugen.

## Ampeln

- **Standorte:** Die Ampeln stehen an den 211 Ampelpunkten der Kartendaten (OSM `highway=traffic_signals`).
  - Ein Punkt bis 15 m um eine Kreuzung gehört zu dieser Anlage. Bis 35 m gilt das nur, wenn er an einem ihrer Arme liegt.
  - Nahe Kreuzungsknoten mit Ampeln sind eine Anlage, z. B. bei zweibahnigen Straßen.
  - Punkte abseits von Kreuzungen sind Fußgängerampeln.
- **Zufahrten:** Jede Zufahrt, auf der man zur Kreuzung fahren darf, bekommt eine weiße Haltlinie über die rechte Fahrbahnhälfte (bei Einbahnstraßen über die ganze Breite). 2,5 m dahinter steht rechts ein Signalgeber: Mast, Gehäuse mit Kontrastblende, drei Lampen mit Schuten und Lichthof.
  - Die Haltlinie liegt am Ampelpunkt, wenn einer auf der Zufahrt liegt, sonst 3,5 m hinter dem Rand der Querstraße.
  - Grundstückszufahrten (service) bekommen nur dann eine Ampel, wenn dort ein Ampelpunkt liegt.
- **Schaltung:** Rot, Rot-Gelb (1 s), Grün, Gelb (3 s), Alles-Rot (2 s).
  - Zufahrten in Richtung der wichtigsten Straße schalten zusammen, die Querrichtung gegenläufig.
  - Grünzeiten: Hauptstraße 32 s und Nebenstraße 18 s, bei gleichrangigen Straßen je 26 s.
  - Fußgängerampeln: 40 s Grün für die Fahrbahn, dann 12 s Rot.
  - Jede Anlage hat einen festen eigenen Versatz.
  - Die Kartendaten nennen nur den Standort; Umlauf und Zeiten sind geschätzt.
- **Uhr:** Geschaltet wird nach der Uhr der Fahrt (Mitfahren und Selbst fahren), in der Übersicht nach der echten Uhrzeit.

## Selbst fahren

Mit **Selbst fahren** steuert man den Bus selbst, entweder ab dem Betriebshof oder ab der ersten Haltestelle. Aus dem Mitfahren heraus übernimmt man ihn an Ort und Stelle.

- **Lenken:**
  - Das Lenkrad unten links greifen und drehen. Der Drehbereich ist ±270°, das Lenkrad im Bus dreht mit. Beim Fahren stellt es sich langsam zurück.
  - Oder die Pfeiltasten links und rechts.
  - Oder **Neigen**: das iPad wie ein Lenkrad drehen. »Mitte« setzt die Geradeausstellung, rund 40° Neigung ist voller Einschlag.
  - Neigen braucht die Lagesensoren. Im Claude-Fenster gibt der Browser sie nicht frei. Dann meldet der Betrachter das, und man lenkt mit dem Lenkrad auf dem Bildschirm.
- **Pedale** unten rechts, je höher der Daumen, desto mehr; loslassen heißt 0.
  - Das erste Fünftel des Bremspedals schaltet den Retarder zu, darüber wirkt die Betriebsbremse. Mit Retarder sind gut 7 m/s² möglich.
  - Tasten: Pfeil hoch = Gas, Pfeil runter = Bremse.
- **Fahrstufen D, N, R** (Tasten D, N, R).
  - Zwischen D und R erst anhalten.
  - In D kriecht der Bus ohne Gas mit gut 4 km/h.
- **Türen:** Außenschwenktüren vorn (Tür 1, Taste 1) und in der Mitte (Tür 2, Taste 2), beide zusammen mit Taste T. Sie öffnen nur im Stand und schwenken um die Drehsäule nach außen, bis sie quer zur Seitenwand stehen. Offene Türen halten den Bus mit der Haltestellenbremse; sie löst beim Gasgeben, wenn alle Türen zu sind.
- **Hupe:** Taste »Hupe« oder H, solange gedrückt.
- **Ton** (auch beim Mitfahren), Knopf »Ton« für An/Aus, Lautstärke, Ausgabeweg und Testton:
  - Motor wie im Sound-Prüfstand: ein Tonband aus echten Aufnahmen, gesteuert von Drehzahl, Last und Steigung der Drehzahl. Es besteht aus der eigenen Cursor-9-Aufnahme, einem Dieselbus beim Anfahren (Freesound #831721) und einem im Leerlauf (#453415). Im Schub klingt er dunkler. Beim Mitfahren werden Gang und Drehzahl aus Tempo und Beschleunigung geschätzt.
  - Anlassen beim Einsteigen in eine Fahransicht und Abstellen beim Verlassen (#379386, #379389). In der Pause bleibt der Motor stumm, ohne Anlassen und Abstellen.
  - Abrollen aus einer Aufnahme im fahrenden Bus (#264409), mit dem Tempo lauter, heller und schneller.
  - Druckluft (#504865) für Türen, Haltestellenbremse und Bremse, danach läuft der Verdichter nach. Türgong vor dem Schließen.
  - Wind und Retarder aus gefiltertem Rauschen.
  - Vom Fahrerplatz klingt der Motor dumpf mit Dröhnen im Bass, das Abrollen lauter.
  - Alle Aufnahmen: Freesound, CC0. Mehr dazu in `../Sound/README.md`.
  - Ausgabe »Direkt« (Web Audio) oder »Medien« (über ein `<audio>`-Element, am iPad auch bei Stummschaltung hörbar). Der Testton läuft ganz ohne Web Audio und zeigt, ob der Lautsprecher überhaupt etwas ausgibt.
- **Antrieb:** Iveco Cursor 9 mit 1650 Nm von 1200 bis 1650/min und Abregeln bei 2500/min. Dazu eine ZF-Sechsgangautomatik mit Wandler (Übersetzungen 3,36 / 1,91 / 1,42 / 1,00 / 0,72 / 0,62, Achse 6,2).
  - Bei Vollgas schaltet sie erst kurz vor 2500/min hoch, bei Teilgas früh.
  - Kickdown bei durchgetretenem Gas; der Wandler ist ab dem 2. Gang überbrückt.
  - Damit es sanft anfährt, ist das Motormoment in den unteren Gängen begrenzt.
  - Höchstens 80 km/h (Begrenzer), rückwärts 10 km/h.
  - Offline gerechnet bei 13,2 t: 0–50 km/h in rund 13 s.
- **Gelände und Hindernisse:** Der Bus steht auf den echten Flächen der Kacheln: Gelände, Straßen, Brücken und Hof. Häuserwände, Hallen und Zäune halten ihn auf (»Anstoß«); Bäume und Masten nicht.
- **Fahrt:**
  - Oben rechts stehen Linie, Abbiegehinweis, nächster Halt mit Entfernung und Soll-Ankunft, Uhrzeit und Pünktlichkeit.
  - Ein Halt gilt als bedient, wenn der Bus höchstens 20 m davor oder dahinter steht und die Türen öffnet. Wer vorbeifährt, bekommt »Halt ausgelassen«.
  - »Linienweg« blendet die Führungslinie auf der Straße ein und aus.
  - Neben dem Abbiegehinweis zeigt eine kleine Ampel die nächste Ampel in Fahrtrichtung mit Entfernung zur Haltlinie.
  - Fährt die Front bei Rot oder Rot-Gelb über die Haltlinie, meldet der Betrachter »Rotlicht überfahren!« und zählt mit.
- **Kombiinstrument:** Tacho bis 100 km/h, Drehzahlmesser bis 3000/min mit rotem Bereich ab 2500/min, Fahrstufe mit Gang, Leuchten für Haltestellenbremse, Tür, Retarder und Begrenzer.

## Ordner

- `werkzeuge/overture_laden.py`: lädt Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung und Orte aus Overture Maps. Es werden nur die Zeilengruppen im Rechteck per HTTP-Range gelesen.
- `werkzeuge/gelaende_laden.py`: lädt die Höhenkacheln (Terrarium-Kodierung) und speichert sie als ein Raster.
- `werkzeuge/fahrplan_laden.py`: zieht die Linien 1452, 1403, 1475, 1481 und 1482 aus dem VGN-GTFS nach `fahrplan/fahrplan.json`.
- `werkzeuge/welt_bauen.py`: baut die Kacheln (glTF-Binär) und `welt.json` mit Ursprung, Kacheln, Haltestellen, Fahrwegen, Fahrplan, Betriebshof mit Leerfahrten, Ampeln und Orten.
- `werkzeuge/packen.sh`: komprimiert die Kacheln (meshopt, 16-Bit-Positionen und -Texturkoordinaten) und wandelt sie für den Web-Betrachter um. Ohne `-vt 16` würden die Fensterkoordinaten zu grob.
- `kacheln/`: die fertigen, komprimierten Kacheln und `welt.json`. In Unity mit glTFast und meshopt-Dekompression laden.
- `fahrplan/`: der Fahrplanauszug (`fahrplan.json`) mit Quelle und Lizenz.
- `betrachter/index.html`: Web-Betrachter (three.js). Er bietet Linien- und Fahrtauswahl, eine Übersicht, das Mitfahren nach Fahrplan, schaltende Ampeln, Fassaden mit Fenstern, das Selbstfahren mit Lenkrad, Pedalen und Automatik (hinter dem Bus oder vom Fahrerplatz aus), Halte mit Türöffnen, Ton (`motorton.js`) und Bäume aus der Waldfläche.

## Neu bauen

```
python werkzeuge/overture_laden.py roh/
python werkzeuge/gelaende_laden.py hoehe.npz
python werkzeuge/fahrplan_laden.py GTFS.zip fahrplan/fahrplan.json     # GTFS.zip von www.vgn.de/opendata
python werkzeuge/bayern_laden.py dgm1 dgm1/                            # 358 Kacheln, gut 1 GB
python werkzeuge/dgm_raster.py dgm1/ dgm10.npz
python werkzeuge/bayern_laden.py lod2 lod2/ betrachter/welt.json       # 41 Kacheln, gut 800 MB
python werkzeuge/lod2_lesen.py lod2.npz lod2/*.gml
python werkzeuge/welt_bauen.py roh/ hoehe.npz ausgabe/ --dgm dgm10.npz --lod2 lod2.npz
werkzeuge/packen.sh ausgabe/
```

Ohne `--dgm` und `--lod2` entsteht die Welt nur aus Kartendaten und den groben Höhen. `bayern_laden.py lod2` braucht die Linienwege aus einer vorhandenen `welt.json`.

**Gelände:** In Bayern kommt die Höhe aus dem amtlichen Geländemodell DGM1 (1 m, auf 5 m gemittelt, im Raster von 10 m abgelegt). Die groben Terrain Tiles maßen in der Stadt Dächer und Bäume mit; am Markt lag der Boden dadurch 8 m zu hoch, an der Veste 10 m zu tief. Zum Rand der Abdeckung hin geht das DGM über 300 m weich in die groben Höhen über.

Benötigt werden `numpy`, `shapely` (≥ 2), `pyarrow`, `Pillow`, `mapbox_earcut`, für die amtlichen Daten `pyproj`, `lxml`, `tifffile`, `imagecodecs` und `scipy`, und für die Dächer `compas_cgal` (CGAL, LGPL-3.0; ohne es werden alle Dächer flach). Ein Lauf dauert etwa 3 Minuten.

Für den Betrachter kommt noch der Bus dazu: `gltfpack -i ../Blender/Crossway/viewer/crossway.glb -o bus.glb -cc -kn -km`, dann `glb2json.py bus.glb betrachter/bus.gltf.json`. Für den Ton aus `../Sound/pruefstand/ton/` die Dateien `motor.wav`, `motor.json`, `abrollen.wav`, `anlassen.wav`, `abstellen.wav` und `druckluft.wav` nach `betrachter/ton/` kopieren (`motorton.js` liegt schon im Betrachter).

## Koordinaten

- glTF: x = Osten, y = oben, z = Süden, in Metern.
- Ursprung: Coburg, Marktplatz (10,9646° O, 50,2582° N); 280 m ü. NN entspricht y = 0.
- `ampeln` in `welt.json`: `anlagen` mit Umlauf `T`, Versatz `off` und `gruppen` (Grünbeginn und -dauer in Sekunden). `koepfe` mit Anlage `a`, Gruppe `g`, Mast `x`/`y`, Höhe `h`, Fahrtrichtung `r` (Bogenmaß gegen Osten), Haltlinienmitte `lx`/`ly` und halber Breite `lb`. Diese Angaben sind lokal: x = Osten, y = Norden; im glTF entspricht das (x, h, −y).
- Kachel `kachel_i_j` deckt Ost i·2000 … (i+1)·2000 und Nord j·2000 … (j+1)·2000 ab.

## Quellen und Lizenzen

- Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung, Orte: © OpenStreetMap-Mitwirkende, Open Database License (ODbL). Bezogen über Overture Maps Foundation, Release 2026-11-18.0. Einzelne Gebäudeumrisse und die Landbedeckung stammen dort aus weiteren offenen Quellen; die Lizenz jedes Themas steht in der Overture-Dokumentation.
- Gelände (DGM1) und 3D-Gebäude (LoD2) in Bayern: Datenquelle: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, Lizenz Creative Commons Namensnennung 4.0 (CC BY 4.0). Für die Welt umgerechnet (Gelände gemittelt, Gebäude in lokale Koordinaten gebracht und um Fenster, Dachüberstände, Gauben und Schornsteine ergänzt).
- Höhen außerhalb Bayerns: Terrain Tiles (Mapzen/Tilezen) auf AWS Open Data, unter anderem aus SRTM und EU-DEM.
- Linien, Haltepunkte und Fahrpläne: © VGN – Verkehrsverbund Großraum Nürnberg GmbH, Open Data, Lizenz CC BY-SA 3.0 DE. Der Fahrplanauszug und die Fahrplanteile in `welt.json` stehen unter derselben Lizenz.
- Die Kacheln sind aus diesen Daten abgeleitet. Werden sie weitergegeben, gilt für die Kartendaten die ODbL: Namensnennung und Weitergabe unter gleichen Bedingungen.
