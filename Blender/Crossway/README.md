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

Lackierung neutral weiß, Kennzeichen `CO-CW 125`.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `karosserie.py` | Außenhaut als glatte Fläche P(u, z): Grundriss mit Superellipsen-Ecken, Front- und Heckprofil, Dach- und Unterkantenrundung |
| `bau.py` | Werkzeuge: 2D-Formen auf die Haut legen (shapely + earcut), Prägungen, Drehkörper, Rohre, Materialien |
| `crossway.py` | Zusammenbau: Scheiben, schwarze Maske, Scheinwerfer, IVECO-Logo, Grill, Türen, Räder, Spiegel, Wischer, Dach, Innenraum |
| `fahrerplatz.py` | Fahrerplatz nach dem Iveco-Cockpitfoto: um den Fahrer gezogenes Armaturenbrett mit Instrumentenhutze, Schalterblock links und schwarzem Feld rechts, Kombiinstrument (im oberen Lenkradausschnitt sichtbar), Lenkrad mit gewölbtem Pralltopf, Chromband und U-Bügel, Konsole links (Getränkehalter, Hebel, Türtasten, Schalterhang, Gangtasten, Licht/Klima, Not-Aus), gepolsterter Fahrersitz mit Ziernähten, Podest mit Alu-Kanten, Fahrerschutztür und Fahrscheindrucker als eigene Objekte |
| `ansichten.py` | Vergleichsansichten rendern (Cycles) |
| `glb2json.py` | GLB in glTF-JSON mit eingebettetem Puffer umwandeln |
| `viewer/index.html` | 3D-Betrachter: Ansichten, Türen öffnen |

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
Wischer und der Fahrscheindrucker sind eigene Objekte, damit sie im Spiel
bewegt bzw. bedient werden können.
