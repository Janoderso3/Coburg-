# IVECO Crossway LE Line 12 m (ab 2024) – Blender-Modell

Prozedurales Modell des Stadtbusses für den Bus-Simulator Coburg – Neustadt.
Nachgebaut nach Iveco-Pressefotos (Red Dot Award 2024, Pressemappe) und
Wikimedia-Commons-Fotos (CC BY-SA), Maße aus dem Iveco-Datenblatt:

| Maß | Wert |
| --- | --- |
| Länge | 12 050 mm |
| Breite | 2 550 mm |
| Höhe | 3 140 mm (3 210 mm über Klimaanlage) |
| Radstand | 6 030 mm |
| Überhang vorn / hinten | 2 725 / 3 295 mm |
| Reifen | 295/80 R22.5 |

Lackierung neutral weiß, Kennzeichen `CO-CW 125` (hinten zweizeilig 340 × 200 mm in der Kennzeichenmulde).

## Dateien

| Datei | Inhalt |
| --- | --- |
| `karosserie.py` | Außenhaut als glatte Fläche P(u, z): Grundriss mit Superellipsen-Ecken, Front- und Heckprofil, Dach- und Unterkantenrundung; hintere Ecken nach der Silhouette im Heckfoto unten eng (Heck läuft fast flach bis in die Ecke), oben am Fenster runder |
| `bau.py` | Werkzeuge: 2D-Formen auf die Haut legen (shapely + earcut), Prägungen, Drehkörper, Rohre, Materialien |
| `crossway.py` | Zusammenbau: Scheiben, schwarze Maske, Scheinwerfer, IVECO-Logo, Grill, Türen, Räder, Spiegel (rechts flacher Arm mit zwei Langlöchern vom Fuß an der A-Säule, Kopf aus zwei Seitenfotos trianguliert; links kleiner Kopf 0,20 × 0,40 m an einem kurzen Hakenarm, aus zwei Frontfotos trianguliert), Wischer, Dach (Klimaanlage nach zwei Seitenfotos zwischen Mitteltür und Vordertür, vorn mit Keilverkleidung), Innenraum; Heck nach dem Heckfoto (Maße per Rückprojektion auf die Haut): Heckscheibe oben gerade, unten trapezförmig eingezogen, vorstehender Rahmen um Scheibe und Logofeld mit verchromtem IVECO, dritte Bremsleuchten als halbe Ellipsen mit LED-Feld in den oberen Scheibenecken, Schattenfuge der Dachkappe, Charakterlinien an den Heckpfosten, sichelförmige Rückleuchten um die Heckecken mit hellem Reflektorstreifen, Motorklappe mit Fuge entlang der Leuchten, blattförmige Lüftungsgitter (je Seite 2 + 4 gewölbte Rippen in einer Vertiefung), seitliches Kühlergitter mit 10 vorn gerundeten Rippen, Motorraumklappe rechts, Mulde mit CROSSWAY-Plakette und Rückfahrkamera, gewölbter Stoßfänger mit gerundeten Kanten, schrägen Fugen und Parksensoren, U-förmige Kennzeichenmulde mit runder Lippe |
| `fahrerplatz.py` | Fahrerplatz nach dem Iveco-Cockpitfoto (Lagen per Kameraabgleich und Rückprojektion): um den Fahrer gezogenes Armaturenbrett mit Instrumentenhutze, Kombiinstrument (Rundtacho ohne Chromring mit Teilung alle 10 km/h und weißer Nadel, TFT mit Geschwindigkeit und Fahrstufe), Lenkrad (eigenes Objekt, Kranz Ø 54 cm, Schüsselform: Topf 5,5 cm unter dem Kranz) mit kissenförmigem Pralltopf (gerundete Kante, weiche Ecken), schmaler seidenmatter Chromlinie, Tastenfeldern mit offenem Chromrahmen und U-Griff unter dem Topf (Stege zum Topf, Schenkel schräg in den Kranz), Schalterturm mit 7 × 2 Wippschaltern, Konsole mit drei gestuften Schalterreihen, Gangtasten R N D 3 2 1, Licht/Klima und Not-Aus, Getränkehaltern, Hebel und Türtasten; rechts hohe schwarze Blende in der Fotokontur mit Düse, Drehknopf und schräger Warnblinkleiste, Brettende als Seitenwand, daneben tiefe helle Ablage auf der Türseite, schräg liegendes Kniemodul (Umriss, Gitter und Fach rückprojiziert), Fußraumverkleidung; Ablage mit Getränkehaltern auf 1,10 m, bauchig zum Fahrer, darunter langes Wandfach, darüber ein gerundeter Wulst unter dem Fenster; Brettoberseite läuft bis an die Scheibe; Boden mit gesprenkeltem Sicherheitsbelag (Textur, kachelbar); Fahrersitz mit Seitenwangen und zurückgeklappter Lehne wie auf dem Foto; Podest mit schräger Alu-Kante, Pedale; Wippschalter als 3D-Teile mit Piktogrammen; Fahrscheindrucker als eigenes Objekt auf einer Säule |
| `ansichten.py` | Vergleichsansichten rendern (Cycles) |
| `glb2json.py` | GLB in glTF-JSON mit eingebettetem Puffer umwandeln |
| `viewer/index.html` | 3D-Betrachter: Ansichten, Türen öffnen (Außenschwenktüren: jeder Flügel hat innen an der Scharnierkante eine Drehsäule mit zwei Schwenkarmen und dreht um sie gut 90° nach außen) |

## Bauen

Benötigt Python 3.13 mit dem Blender-Modul und einigen Paketen:

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow
bvenv/bin/python crossway.py --out crossway.blend --glb crossway.glb
bvenv/bin/python ansichten.py --blend crossway.blend --out renders \
    --views front34,seite,heck34,front_nah,fahrer --samples 64
```

Ansichten: `front34`, `front`, `seite`, `heck34`, `front_nah`, `oben`,
`fahrer`, `fahrersicht`, `innen`, `heck_nah`.

## 3D-Betrachter

`viewer/index.html` zeigt das Modell im Browser (three.js, auch auf dem iPad):

```sh
bvenv/bin/python crossway.py --out crossway.blend --glb viewer/crossway.glb
python glb2json.py viewer/crossway.glb viewer/crossway.gltf.json
python -m http.server -d viewer
```

Lage von Konsole, Sitz und Podest wurden mit einer aus dem Iveco-Pressefoto des
Cockpits gelösten Kamera abgeglichen (Rückprojektion der Fotopunkte auf die
Konsolen- und Bodenebene). Die Kamera der Ansicht `fahrer` entspricht ungefähr dem
Standpunkt dieses Fotos.

Die GLB-Datei (Y-oben) ist für Unity bzw. three.js gedacht. Türflügel, Räder,
Wischer, Lenkrad und der Fahrscheindrucker sind eigene Objekte, damit sie im Spiel
bewegt bzw. bedient werden können. Das Lenkrad hat seinen Ursprung in der Nabe;
gelenkt wird um seine lokale z-Achse (Blender) = Lenksäule.

## Fotos und Lizenzen

Die Fotos (Iveco-Pressefotos, Red-Dot-Bilder, Wikimedia Commons) dienen nur
zum Abmessen: Kameras werden aus den Fotos gelöst, Konturen auf die Modellflächen
zurückprojiziert. Im Modell steckt kein Foto als Textur, und die Fotos liegen nicht
im Repository. Alle Texturen (Bodenbelag, Sitzstoff, Piktogramme, Kombiinstrument,
Zielanzeige, Kennzeichen) werden im Code erzeugt. Die Lizenz des Projektinhabers
deckt den IVECO-Schriftzug und das Logo sowie das Fahrzeugdesign (Formgebung von Bus
und Cockpit) ab; vom Projektinhaber bestätigt am 12.12.2026.

Wischer in Parkstellung nach zwei Frontfotos (Red Dot, Wikimedia): Drehpunkte in
den Ecken auf der Lippe über der Zierleiste, Blätter waagerecht auf 1,41 m und 1,49 m.

Frontscheibe und Armaturenbrett sind mit allen drei Fotos abgeglichen (Kameras aus den
Fotos gelöst; die Cockpitkamera ist am karosseriefesten Fahrerfenster geprüft):
die Scheibe reicht bis auf die Zierleiste (1,175 m), die hellgraue Brettoberseite läuft
wie im Cockpitfoto bis an die Scheibe. Die Brettkante liegt im Cockpitfoto an fünf
Messpunkten auf etwa 10 px genau, die Oberkante der schwarzen Blende rechts vom
Kombiinstrument an zehn Messpunkten auf 1 bis 6 px (Fotokontur per Sichtstrahl auf die
Brettfront übertragen). Farbe der Brettoberseite an sechs Messpunkten: Foto 166 bis 189,
Modell 171 bis 181 (Grauwerte 0 bis 255).

Unten auf der Frontscheibe liegt ein schwarzer Siebdruckrand bis 1,30 m; auf beiden
Frontfotos ist dort ein schwarzes Band mit der Glanzkante bei 1,30 m. Im Cockpitfoto ist
über der Brettkante dagegen klares Glas zu sehen. Der Rand ist deshalb einseitig: von
außen schwarz, von innen durchsichtig (im glTF einseitiges Material).

Lenkrad und Fahrersitz mit dem Cockpitfoto abgeglichen (Umrissüberlagerung in der
Fotokamera, Lenkrad um −15° gedreht wie auf dem Foto): Pralltopf 2,6 cm tiefer und 5 %
größer, IVECO-Schriftzug und Chromband sitzen damit auf dem Fotoumriss; die
Vier-Wege-Tastenfelder liegen 19,4 cm neben der Lenkachse, unten links daneben je drei
Zusatztasten in einer Reihe wie auf dem Foto. Die Tastenfelder sind nach dem Foto
nachgebaut: Chromspange als U um das Vier-Wege-Feld (Mitteltaste, vier durch ein X getrennte
Segmente), offen zum Topf, unterer Schenkel geht in das Topfband über; darunter eine dunkle
Leiste mit drei Tasten. Speichen und Tastenfelder liegen 4,5 cm unter der Kranzebene (nur in
dieser Tiefe liegen beide Felder im Foto spiegelgleich zur Lenkachse). Topf, Speichen und U-Bügel sind aus
hellerem Kunststoff als der Lederkranz (Topf: Foto 129, Modell 124). Sitzstoff mit
Gewebetextur (Texturkoordinaten auf den Polstern), Kissen heller als die Lehne wie auf
dem Foto: Kissen Foto 91, Modell 95; Lehne Foto 81, Modell 85 (Grauwerte 0 bis 255).
