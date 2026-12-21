# DB-Baureihe 1440 (Alstom Coradia Continental) – Blender-Modell für Spiele

Prozedurales Modell des Elektrotriebzugs 1440 mit der zweiten Kopfform des Coradia Continental.
Das Modell wird komplett aus Python-Skripten gebaut (Blender als Python-Modul) und als GLB für
Spiele exportiert, mit beweglichen Teilen, eingebauten Animationen, schaltbarem Licht und
austauschbarer Zugzielanzeige.

| Variante | Datei | Länge | Wagen | Lackierung |
| --- | --- | --- | --- | --- |
| `sbahn4` | `modelle/br1440_sbahn4.glb` | 73,3 m | 1440 032 + 1441 032 + 1441 532 + 1440 532 | DB S-Bahn Nürnberg, Ziel „S1 Bamberg“ |
| `regio3` | `modelle/br1440_regio3.glb` | 56,9 m | 1440 311 + 1441 811 + 1440 811 | DB Regio, „RB33 Aachen Hbf“ |
| `regio5` | `modelle/br1440_regio5.glb` | 89,7 m | 1440 234 + 1441 234 + 1441 434 + 1441 734 + 1440 734 | DB Regio (RE 8), „RE8 M'gladbach Hbf“ |
| `hlb4` | `modelle/br1440_hlb4.glb` | 73,3 m | 1440 348 + … + 1440 848 | HLB (Hessenbahn), „RB75 Wiesbaden Hbf“ |

Zu jeder Variante gibt es eine leichte Fassung ohne Fahrgastraum und Führerstand
(`…_aussen.glb`), etwa für Züge, denen der Spieler nicht zusteigt.

![S-Bahn Nürnberg](bilder/sbahn4_front.jpg)

| HLB | RE 8 (5-teilig) |
| --- | --- |
| ![HLB](bilder/hlb4_front.jpg) | ![RE 8](bilder/regio5_front.jpg) |
| Fahrgastraum | Führerstand |
| ![Fahrgastraum](bilder/fahrgastraum.jpg) | ![Führerstand](bilder/fuehrerstand.jpg) |

Im Betrachter fährt der Zug durch einen Bogen; Wagen und Jakobs-Drehgestelle folgen dem Gleis:

![Betrachter, Fahrt durch den Bogen](bilder/betrachter_bogen.jpg)

## Maße

| Maß | Wert | Quelle |
| --- | --- | --- |
| Länge über Kupplung | 56,9 / 73,3 / 89,7 m (3/4/5-teilig) | Datenblätter DB, mobil.nrw, nahverkehr-franken.de |
| Endwagen: Kupplungsebene bis Jakobs-Drehzapfen | 20,25 m | gerechnet: 2 × 20,25 + n × 16,4 |
| Drehzapfenabstand Endwagen / Mittelwagen | 15,55 / 16,4 m | Datenblatt bzw. gerechnet |
| Wagenkastenbreite | 2,92 m | Datenblatt |
| Einstiegshöhe | 0,80 m über SO | Datenblatt S-Bahn Nürnberg |
| Raddurchmesser | 850 mm (neu) | Datenblatt |
| Achsstand Enddrehgestell / Jakobsdrehgestell | 2,44 / 2,70 m | Datenblatt |
| Fenster (Seitenwand) | 1,73 … 2,605 m über SO, 1,05–1,08 m breit | Foto, gelöste Kamera |
| Türflügel | 0,76 … 2,95 m, Öffnung außen 1,57 m | Foto, gelöste Kamera |
| hellgraues Band | 0,94 … 1,175 m | Foto, beide Kameras |
| S-Bahn-Streifen oben | 3,04 … 3,15 m | Foto |
| Dachkante / Dachmitte Wagenkasten | 3,54 / 3,74 m | Foto (Umriss) |
| Kopf: Gesicht hinter der Kupplungsebene | 0,95 m | Foto Überführungsfahrt |
| DB-Keks Mitte | 1,74 m, 0,40 × 0,28 m | beide Fotos (1,73 / 1,74 m) |
| Leuchten | y ±0,78 m, 1,83 m | Foto |
| Frontscheibe | 2,22 … 3,47 m, ~33° geneigt, oben ±1,0 m breit | Foto |
| Spitzenlicht oben / Lüftungsgitter | 3,57–3,80 m / 3,82–3,98 m | Foto |
| Kupplungsnische | ±0,605 m, bis 1,41 m (Mitte) | Foto |
| Kopfnaht (Ende Kopfmodul) | 2,95 m hinter der Kupplungsebene | Foto |

Fenster- und Türlagen (S-Bahn Nürnberg), gemessen über die perspektivische Abbildung der
Seitenwand mit drei Wagenübergängen (16,4 m Teilung) als Bezug:

- **Mittelwagen** (symmetrisch, ab Wagenmitte): Fenster bei 0 und ±1,64 m, Türen bei ±3,39 m,
  Fenster bei ±5,33 und ±6,95 m.
- **Endwagen** (ab Kupplungsebene):
  - Führerstandstür −3,23 … −3,86 m
  - Fenster −5,37 / −7,00 / −8,87 / −10,50 / −12,13 / −13,76 m
  - Tür −15,44 m
  - Fenster −17,32 / −19,00 m

Bei den RE/RB-Endwagen (Fotos 1440 020, 234, 519) sitzt die Tür vorn hinter zwei Fenstern der
ersten Klasse (gelber Streifen oben); der 5-Teiler hat einen eintürigen Mittelwagen
(7 Türen je Seite, wie im Datenblatt von mobil.nrw).

## So wurde gemessen

Zwei Fotos wurden mit gelöster Kamera ausgewertet (`abgleich.py`, Kameras in `KAMERAS`):

1. **„Alstom Coradia Continental S-Bahn Nürnberg 01“** (iPhone SE, 28 mm KB laut Bilddaten).
   - Brennweite aus den Bilddaten, Blickrichtung aus dem Fluchtpunkt der Fenster- und Bandlinien.
   - Abstand und Lage aus drei Wagenübergängen.
   - Die zurückgerechneten Bildpunkte treffen die gemessenen auf 1–2 Pixel.
   - Geprüft an den Schienen im Vordergrund: Die Schienenköpfe liegen 1,50 m auseinander, wie in
     der Wirklichkeit.
2. **Überführungsfahrt an der Forstbrücke** (1440 038, Teleobjektiv).
   - Kamera aus zwölf Fenster- und Türecken gelöst, mittlerer Fehler 1,4 Pixel.
   - Die Front ist fast von vorn zu sehen. Daraus kommen Scheibe, Kinnstück, Leuchtenaugen,
     DB-Keks, Nische, Haube und Gitter als Umrisse in der Frontansicht.

Danach wird das Modell aus genau diesen Kameras gerendert und über die Fotos gelegt
(`abgleich.render_ueberlagerung`). So wurden Kopfbreite, Eckenrundung und Charakterlinie
eingestellt.

## Aufbau des Modells

Der **Wagenkasten** ist eine glatte Fläche über (x, z): Der Querschnitt ist unten senkrecht und
oben leicht eingezogen, die Dachkante hat eine Rundung mit 0,25 m Radius, das Dach ist gewölbt.
Fenster, Türen, Band und Streifen sind 2D-Formen auf dieser Fläche (shapely) und werden genau auf
die Haut gelegt.

Der **Kopf** (GFK-Kopfmodul bis zur Kopfnaht) ist eine Fläche über (u, z):

- Für jede Höhe ist der Grundriss eine Superellipse, die tangential in die Seitenwand übergeht.
- Ein Grat bildet die **Charakterlinie** vom Leuchtenauge schräg nach oben. Sie ist ein echter Knick
  mit getrennten Normalen.
- Die Haube über dem Führerstand liegt höher als das Wagendach. Die Stufe an der Kopfnaht ist mit
  modelliert.

Ausstattung:

- **Front:** Scharfenbergkupplung, Wischer, Führerstandstür mit zwei Fenstern, Spitzen- und
  Schlusslicht, oberes Spitzenlicht, Lüftungsgitter.
- **Drehgestelle:** Enddrehgestell mit Fahrmotoren und Sandrohren, Jakobs-Drehgestell mit
  Wellenbremsscheiben. Beide haben Primärfedern, Luftfedern, Dämpfer und Radsätze mit Spurkranz.
- **Dach:**
  - Stromrichter-Verkleidung mit Lüftungsgittern, Bremswiderstand mit Gitterdeckel, Klimageräte
  - Silikon-Isolatoren, Dachleitung, Hauptschalter
  - Einholm-Stromabnehmer (DB-Wippe 1950 mm) als Gelenkkette
- **Fahrgastraum:**
  - Niederflur 0,80 m, über den Drehgestellen 1,18 m mit Rampen
  - Sitzgruppen 2+2 vis-à-vis in der Fensterteilung, Kopfteile, Armlehnen, Tische, Haltegriffe
  - Gepäckablagen, Lichtbänder, Mehrzweckbereiche mit Klappsitzen und Haltestangen
  - gelbe Einstiegskanten, Fahrgastinfo-Bildschirme, Universal-WC im ersten Mittelwagen
  - Die Sitzbezüge sind blau gemustert (DB) bzw. rot-orange (HLB) wie im Innenfoto.
- **Führerstand** nach dem Foto aus Leipzig:
  - blaues, um den Fahrer gezogenes Pult mit Bildschirmen (Tacho, ETCS, Anzeigen)
  - Druckmesser, Notaus, Fahr-/Bremshebel, Mikrofon, Tf-Sitz, Riffelblechboden
  - Zugzielanzeige als LED-Punktmatrix hinter der Scheibe
- **Beschriftung:** Alle Schilder sind im Code gezeichnet (`beschriftung.py`) und liegen in einem
  Atlas mit einem Material:
  - DB-Keks, Fahrzeugnummern, UIC-Nummern
  - S-Bahn-Zeichen „S Bahn Nürnberg“, VGN, Bahnland Bayern
  - Klassen-Zweier, Fahrrad- und Rollstuhl-Piktogramme, Datenfelder, Alstom-Logo
  - HLB: „HLBahn“, „ET 348“, RMV

## Im Spiel verwenden

Die GLB-Dateien sind mit meshopt komprimiert (`EXT_meshopt_compression`, `KHR_mesh_quantization`).
Die Decoder dazu:

- **three.js:** `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`
- **Unity (glTFast):** Paket `com.unity.meshopt.decompress`
- **Godot und andere:** ungepackte Dateien mit `python zug.py … --glb` selbst erzeugen.

Koordinaten (glTF): **y oben, x in Fahrtrichtung** (Führerstand von Wagen 1 bei +x), Meter, Ursprung
in der Zugmitte auf Schienenoberkante.

```
BR1440_<variante>                       Zugmitte, Extras: variante, titel, laenge
  W1 … Wn                               Wagen; Ursprung in der Mitte zwischen den beiden Drehzapfen,
                                        Wn (Endwagen am Zugschluss) um 180° gedreht
    Wk_Kasten, Wk_Glas, Wk_Innen, Wk_Sitze, Wk_Ausstattung, Wk_Dachgeraete, Wk_Schilder, Wk_Kupplung …
    Wk_Fuehrerstand, Wk_Zugziel         nur Endwagen
    Wk_Tuer<n>_<L|R><a|b>               Türflügel (Schwenkschiebetür), Extras: oeffnen_aus, oeffnen_schieben
    Wk_TfTuer_<L|R>                     Führerstandstür (Drehtür), Extras: dreh_achse, dreh_winkel
    Wk_Wischer                          Scheibenwischer
    Wk_Licht_Spitze / Wk_Licht_Schluss  weiße bzw. rote Leuchten (Sichtbarkeit schalten)
    Wk_Stromabnehmer_Grund > _Unterarm > _Oberarm > _Wippe
  DG1 … DGm                             Drehgestelle von vorn nach hinten; Ursprung im Drehzapfen auf SO
    DGk_Radsatz1, DGk_Radsatz2          Radsätze, Ursprung in der Achsmitte (0,425 m), drehen um lokal z
```

**Fahren im Bogen:**

1. Jedes Drehgestell `DGk` auf seinen Punkt des Gleises setzen. Sein Abstand vom vorderen
   Drehzapfen ist `x(DG1) − x(DGk)` aus der Ruhelage.
2. Den Wagen `Wk` in die Mitte zwischen `DGk` und `DGk+1` legen und auf die Richtung zwischen
   beiden drehen. Am Endwagen am Zugschluss zusätzlich um 180° drehen; die Ruhelage als
   Quaternion mitmultiplizieren.
3. Die Räder um Weg ÷ 0,425 m drehen.

Der Betrachter (`viewer/main.js`, Funktion `setzeAufGleis`) zeigt das vollständig.

**Animationen** (glTF-Clips):

- `Tueren_links_auf`, `Tueren_rechts_auf`: Die Flügel stellen in 0,4 s 5,5 cm aus und schieben bis
  2,6 s je 0,70 m zur Seite. Rückwärts abspielen schließt sie wieder.
- `TfTueren_auf`, `Stromabnehmer_heben` (4 s, Wippe bleibt waagerecht), `Wischer`

**Licht:**

- `Wk_Licht_Spitze` / `Wk_Licht_Schluss` am vorderen bzw. hinteren Endwagen einblenden.
- Die Materialien heißen `Licht_Spitze`, `Licht_Schluss`, `Innenlicht` (Emission, Stärke
  schaltbar) und `Zugziel`.
- Die Zugzielanzeige hat UV 0…1 über die ganze Fläche. Eine eigene Textur (z. B. Canvas mit
  LED-Punkten) ersetzt `map` und `emissiveMap`; der Betrachter macht das beim Ändern des Textfelds.

**Draw-Calls:** Sitze, Raum und Ausstattung sind je Wagen zu wenigen Netzen zusammengefasst. Die
volle 4-teilige Fassung hat rund 590 000 Dreiecke, die Außenfassung etwa die Hälfte.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `kasten.py` | Querschnitt, Seitenwand, Kopffläche (u, z) mit Charakterlinie, Haube |
| `kopf.py` | Front: Scheibe, Kinn, Augen, Nische, Haube, Oberlicht, Gitter, Leuchten, Kupplung, Wischer |
| `wagen.py` | Wagenkasten: Lackflächen je Lackierung, Fenster, Türen, Tf-Tür, Wagenenden |
| `drehgestell.py` | End- und Jakobs-Drehgestelle mit Radsätzen |
| `dach.py` | Dachgeräte, Isolatoren, Einholm-Stromabnehmer mit Gelenkrechnung |
| `innen.py` | Fahrgastraum |
| `fuehrerstand.py` | Führerstand und Zugzielanzeige |
| `beschriftung.py`, `schilder.py` | Schilder-Atlas und Abziehbilder |
| `material.py` | Materialien und Lackierungen (DB S-Bahn, DB Regio, HLB) |
| `masse.py` | Maße, Fenster-/Türlagen, Varianten |
| `zug.py` | Zusammenbau, Animationen, Export |
| `abgleich.py` | Kameras aus den Fotos, Überlagerung Modell/Foto |
| `ansichten.py` | Renderansichten (Cycles) |
| `viewer/` | 3D-Betrachter (`index.html`, `main.js`, gebündelt in `br1440-viewer.js`) |
| `modelle/` | fertige GLB-Dateien (meshopt-komprimiert) |

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow
bvenv/bin/python zug.py --variante sbahn4 --blend br1440_sbahn4.blend --glb roh_sbahn4.glb
bvenv/bin/python zug.py --variante sbahn4 --ohne-innen --glb roh_sbahn4_aussen.glb
npx gltfpack -i roh_sbahn4.glb -o modelle/br1440_sbahn4.glb -cc -kn -km -ke
bvenv/bin/python ansichten.py --blend br1440_sbahn4.blend --out renders --views front34,seite,innen,fuehrerstand
```

Betrachter: `python -m http.server` im Ordner `Blender/BR1440`, dann `viewer/index.html` öffnen.
Nach Änderungen an `viewer/main.js` neu bündeln:

```sh
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/br1440-viewer.js
```

`three` muss dazu über npm installiert sein.

## Fotos und Lizenzen

Die Fotos dienen nur zum Abmessen. Kameras werden aus ihnen gelöst und Umrisse auf die Modellflächen
zurückprojiziert. Im Modell steckt kein Foto als Textur, und die Fotos liegen nicht im Repository.
Alle Texturen (Schilder, Stoffe, Bodenbelag, Anzeigen) werden im Code erzeugt.

| Foto (Wikimedia Commons) | Urheber | Lizenz | genutzt für |
| --- | --- | --- | --- |
| Alstom Coradia Continental S-Bahn Nürnberg 01 | HerrMay | CC BY-SA 4.0 | Kamera, Seitenmaße, Kopf |
| Triebzüge der Baureihe 1440 … Forstbrücke bei Altengronau | Joachim Seyferth | CC BY 4.0 | Kamera, Front |
| DB1440 032 Nürnberg 2020 | DoomWarrior | CC BY-SA 4.0 | Front, Lackierung |
| 20230611 DB Regio 1440020 | Alex Noble | CC0 | Dach, RE-Endwagen |
| DB Class 1440 011 train in Trier | Cobatfor | CC BY-SA 3.0 | Draufsicht, Haube |
| L08 857 Bf Leipzig Hbf, Führerstand 1440 4xx | Falk2 | CC BY-SA 4.0 | Führerstand |
| 2019-10 HLB 1440 4er 2. Kl. | Jannis Raabe | CC BY 4.0 | Sitze |
| DarmstadtHBF RB75 1440348HLB | Bh116k | CC BY-SA 4.0 | HLB-Lackierung |
| DB 1440 234 RE8 Mönchengladbach | Rob Dammers | CC BY 2.0 | RE-8-Ausführung |
| 1440 019 als RB 70 in Kaiserslautern | Firolei | CC0 | RE/RB-Endwagen |

DB-Keks, S-Bahn-Zeichen, HLB-, RMV- und VGN-Zeichen sowie das Alstom-Logo sind Marken ihrer
Inhaber. Sie sind hier vereinfacht nachgezeichnet, für das private Projekt des Repository-Inhabers
auf dessen Wunsch („DB mit Logos und HLB“).

## Grenzen

Ohne Bauzeichnungen sind folgende Teile nach Fotos angenähert, die Maße sind geschätzt:

- Unterflur- und Dachgeräte
- Drehgestelle im Einzelnen
- Führerpult
- Innenraumdetails

Auch Folgendes ist nur aus Schrägansichten abgeleitet:

- die Tür- und Fensterlagen der RE/RB-Ausführungen
- die HLB-Mittelwagen
