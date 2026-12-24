# Regio-Shuttle RS1, VT 650 der agilis – 3D-Modell für Spiele

Dieseltriebwagen von Stadler in agilis-Lackierung, Vorbild **VT 650.720 „Coburg“** (95 80 0650 720-5 D-AGIL),
Zustand heute: außen mit „Wir fahren für das Bahnland Bayern“, innen mit den neuen Infobildschirmen und ohne
Fahrkartenautomat. Außen, Fahrgastraum, WC und beide Führerstände sind voll ausgebaut; Türen, Schiebetritte,
Wischer, Kupplungen, Lichter und Zugziele sind beweglich oder schaltbar. Das Modell entsteht komplett aus
Python-Skripten.

| Datei | Größe | Wofür |
| --- | --- | --- |
| `modelle/vt650_agilis_voll.glb` | 18,6 MB | volle Fassung ohne Kompression: Unity, Godot, Blender, three.js |
| `modelle/vt650_agilis.glb` | 7,2 MB | gleiche Geometrie, meshopt-komprimiert, für den Browser |
| `viewer/index.html` | | 3D-Betrachter mit Türen, Licht, Zugzielen und Fahrt |

Beide Dateien bestehen den Khronos-Validator mit 0 Fehlern und 0 Warnungen. Sie haben rund
508 000 Dreiecke, 80 Netzteile und 46 Materialien.

![VT 650.720 „Coburg“](bilder/aussen.jpg)

![Seitenansicht](bilder/seite.jpg)

| Front | Dach |
| --- | --- |
| ![Front](bilder/front.jpg) | ![Dach](bilder/dach.jpg) |
| Fahrgastraum | Mehrzweckbereich |
| ![Fahrgastraum](bilder/fahrgastraum.jpg) | ![Mehrzweckbereich](bilder/mehrzweck.jpg) |
| Hochflurbereich | WC |
| ![Hochflur](bilder/hochflur.jpg) | ![WC](bilder/wc.jpg) |
| Führerstand | Tür mit Schiebetritt |
| ![Führerstand](bilder/fuehrerstand.jpg) | ![Tür](bilder/tuer.jpg) |
| Drehgestell | Nacht |
| ![Drehgestell](bilder/drehgestell.jpg) | ![Nacht](bilder/nacht.jpg) |

## Maße

| Größe | Wert | Quelle |
| --- | --- | --- |
| Länge über Puffer, Wagenkasten | 25,50 m, 24,46 m | Stadler-Datenblatt |
| Breite, Höhe | 2,90 m, 3,70 m (Abgasrohre 4,04 m) | Stadler-Datenblatt, Zeichnung |
| Drehzapfenabstand, Achsstand | 17,10 m, 1,80 m | Stadler-Datenblatt |
| Raddurchmesser | 770 mm (abgenutzt 710 mm) | Stadler-Datenblatt |
| Fußboden | 597 mm, an den Wagenenden 998 mm | Zeichnung |
| Türen | je Seite zwei, 1,30 m im Lichten | Stadler-Datenblatt |
| Höchstgeschwindigkeit | 120 km/h | Einsatzmerkblatt 650 |

Umrisse, Fenster, Türen, Dach und Unterflur sind aus der Seiten-, Stirn- und Grundrisszeichnung im
Stadler-Datenblatt abgegriffen und an Fotos von agilis-Wagen geprüft. Lackfarben, Beschriftung,
Sitze, Decke und Trennwände folgen Fotos der agilis-Wagen.

## Im Spiel verwenden

Koordinaten (glTF): y oben, x in Fahrtrichtung, Meter, Ursprung in der Wagenmitte auf Schienenoberkante.
In Unity mit glTFast, in Godot 4 und Blender mit dem eingebauten Import laden. Die Browserfassung braucht
in three.js `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`.

```
VT650_agilis                           Wagenmitte; Extras: lichter, zugziele, drehgestelle, kupplung …
  W1
    W1_Kasten                          alle festen und beweglichen Teile des Kastens
      Kasten_…                         Außenhülle, Glas, Dach, Unterflur, Schilder, Seitenanzeigen
      Kopf1, Kopf2                     Wagenenden (Kopf2 um 180° gedreht) mit Fuehrerstand<n>,
                                       Wischer<n>, Kupplung<n> > Kuppelbuegel<n>
      Tuer_<L|R><1|2>_<vorn|hinten>    Türblätter, L = links in Fahrtrichtung, 1 = vorderes Ende
      Schiebetritt_<L|R><1|2>          ausfahrbare Tritte
      Fahrgastraum_Mitte, _1, _2       Innenraum mit WC_Tuer und Fst_Tuer<n>
    Drehgestell1, Drehgestell2         mit _Radsatz1/2
  Kupplung_vorn, Kupplung_hinten       Kuppelpunkte (Ebene der Pufferteller, leere Knoten)
```

**Fahren im Bogen:** beide Drehgestelle auf das Gleis setzen (Lage in den Extras `drehgestelle`) und den
Kasten dazwischen ausrichten. Räder um Weg ÷ 0,385 m drehen. Der Betrachter macht das in `viewer/main.js`
(Funktion `aufGleis`) vor.

**Animationen** (rückwärts abspielen schließt wieder):

| Clip | Bewegung |
| --- | --- |
| `Tueren_links_auf`, `Tueren_rechts_auf` | beide Türen einer Seite, in Fahrtrichtung |
| `Tuer_<L|R><1|2>_auf` | jede Tür einzeln |
| `Tritte_links_aus`, `Tritte_rechts_aus`, `Tritt_<L|R><1|2>_aus` | Schiebetritte, zusammen oder einzeln |
| `Fuehrerstandstueren_auf`, `Fst_Tuer<n>_auf` | Türen zu den Führerständen |
| `Innentueren_auf`, `WC_Tuer_auf` | alle Innentüren, nur die WC-Tür |
| `Wischer` | einmal hin und zurück |
| `Kupplung_vorn`, `Kupplung_hinten` | Schraubenkupplung hebt sich in den Haken des Nachbarwagens |

**Lichter:** Jedes Licht ist ein eigenes Material. Die Extras `lichter` nennen Leuchtfarbe, Stärke und
ob es beim Export an ist; einschalten mit `emissive = farbe`, `emissiveIntensity = staerke`.

| Material | Licht |
| --- | --- |
| `Licht_Spitze`, `Licht_Schluss_vorn`, `Licht_Fernlicht` | am vorderen Ende (+x) |
| `Licht_Spitze_hinten`, `Licht_Schluss`, `Licht_Fernlicht_hinten` | am hinteren Ende |
| `Innenlicht`, `Licht_Fuehrerstand` | Lichtbänder im Fahrgastraum, Leuchten in den Führerständen |
| `Licht_Tuertaster`, `Licht_Tuersignal` | grüner Ring der Türtaster, Warnlicht über den Türen |
| `Zugziel` | gelbgrüne LED-Anzeigen vorn und seitlich, Laufschriften innen |
| `Licht_Fahrgastinfo` | Bildschirme im Fahrgastraum |
| `Licht_Anzeige_Tacho`, `_EBuLa`, `_Technik`, `_Zugfunk` | Anzeigen im Führerstand |

**Zugziele:** Die Textur von `Zugziel` enthält zu jedem der 21 Ziele zwei Zeilen: `2j` das Ziel, `2j+1`
„über …“. Zeile `r` anzeigen: Texturversatz in v um `r / 42`. Die Seiten der Bildschirme liegen als Raster
von 4 × 6 Feldern, Ziel `j` im Feld (`j % 4`, `j // 4`). Beim Laden steht „RB24 Coburg“ über Lichtenfels.
Enthalten sind die Linien RB 18, 22, 24, 26, 34, 39 und 95 bis 99, „Dienstfahrt“, „Bitte nicht einsteigen“,
„agilis“ und eine dunkle Anzeige. Die Halte stehen in den Extras `fahrgastinfo_halte`.

**Mehrere Triebwagen:** `Kupplung_vorn` des einen auf `Kupplung_hinten` des anderen legen (1,05 m über
Schienenoberkante, die Pufferteller berühren sich) und eine der beiden Kupplungsanimationen abspielen.

## Was gemessen ist und was angenommen

Gemessen oder belegt sind Außenform, Fenster- und Türlagen, Dachumrisse, Drehgestelle, Lackierung,
Beschriftung der Seite und Front, Fußbodenhöhen, WC-Grundriss, Sitzform, Stoffmuster in Art und Farbe,
Decke und Trennwände. Angenommen oder abweichend sind:

- **Sitzplätze:** gebaut sind 68 feste Sitze und 20 Klappsitze. agilis nennt 101 Sitzplätze, davon
  25 Klappsitze. Der Plan stammt teils aus Fotos, teils aus dem Grundriss der Vogtlandbahn.
- **Führerstand:** nach dem Foto eines anderen Regio-Shuttles (VT 501); Geräte, Schränke, Verkleidung und
  Bildschirminhalte können bei agilis anders sein.
- **Name „Coburg“:** nur der Schriftzug, ohne Stadtwappen (dafür braucht es die Erlaubnis der Stadt).
- **Lampen:** welche der unteren Leuchten Fernlicht ist.
- Lage der Infobildschirme, Abfallbehälter, Fahrradgurte, Hinweisschilder und Nothämmer.
- Einrichtung und Farben im WC.
- Oberseite der Klimageräte, Tiefe und Unterseiten der Kästen unter dem Wagen, Motorblock.
- Kleine Anschriften, die auf den Fotos nicht lesbar sind, und der Text im runden Türaufkleber.

Netzplan, Plakate, Sitzstoff und alle Bildschirminhalte sind eigene Zeichnungen. Im Modell steckt kein
Foto als Textur.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `masse650.py` | Maße, Fenster- und Türlagen, Linien und Halte |
| `form650.py`, `flaechen650.py` | Kopfform und Außenhaut |
| `kopf650.py`, `wagen650.py`, `dach650.py`, `unterflur650.py`, `drehgestell650.py` | Außenteile |
| `raum650.py`, `innen650.py`, `sitze650.py`, `wc650.py`, `innenbilder650.py` | Fahrgastraum und WC |
| `fuehrerstand650.py` | Führerstand |
| `beschriftung650.py`, `ledschrift650.py`, `schilder650.py`, `material650.py` | Anschriften, Anzeigen, Materialien |
| `zug650.py` | Zusammenbau, Animationen, Export |
| `viewer/` | Betrachter (`main.js`, gebündelt in `vt650-viewer.js`) |

Die Skripte nutzen Hilfsmodule aus `../BR1440`, `../BR612`, `../DesiroHC` und `../Talent2`. Schriften:
Fira Sans (SIL Open Font License, `schrift/`), D-DIN und Source Sans aus `../BR612/schrift`.

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow fonttools
bvenv/bin/python zug650.py --blend vt650.blend --glb roh.glb
npx gltfpack -i roh.glb -o modelle/vt650_agilis_voll.glb -noq -kn -km -ke
npx gltfpack -i roh.glb -o modelle/vt650_agilis.glb -cc -kn -km -ke -vp 16
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/vt650-viewer.js
```

`--ohne innen,fst` baut nur die Außenhülle. Betrachter: `python -m http.server` im Ordner
`Blender/VT650`, dann `viewer/index.html` öffnen.

## Quellen

- [Stadler-Datenblatt Regio-Shuttle RS1 Vogtlandbahn](https://www.letbaner.dk/docs/Faktaark_STADLER_Vogtlandbahn_D_web.pdf) (Zeichnungen, Maße)
- [DB-Einsatzmerkblatt für Feuerwehren, BR 650](https://www1.deutschebahn.com/resource/blob/12724034/126c0a42d15ab75d895ab5394f532249/DB-650_________03-2011-data.pdf)
- agilis: [Imagebroschüre 2024](https://agilis.de/wp-content/uploads/2025/01/Imagebroschuere_2024_web.pdf), [FAQ](https://www.agilis.de/faq/), [Fahrradmitnahme](https://www.agilis.de/wp-content/uploads/2026/03/agilis_Plan-Verbesserung-Fahrradbefoerderung_2026-1.pdf), [Taufe „Coburg“ am 1. Juli 2012](https://de-de.facebook.com/agiliseisenbahn/videos/zugtaufe-in-coburg-am-172012/394970833898395/)
- [ÖPNV-Info: Regio-Shuttle bei agilis](https://www.oepnv-info.de/reisen/bahnreisen/informationen-zur-barrierefreiheit-und-ausstattung-von-zuegen/fahrzeuginformationen-nahverkehr/regio-shuttle-rs-1-agilis)
- [OWS: WLAN-Umbau bei agilis](https://ows-weiden.de/projekte/agilis-wlan-umbau/) (Innenraum)
- [Bahn-Galerie: Baureihe 650](https://www.bahn-galerie.de/Diesel_TW/95-80-0650/Baureihe_650.htm) (Führerstand)
- Heros Rail: [RS1 Bauserie 1](https://heros-rail.com/de/triebzuege/regioshuttle-rs1-bauserie-1-fuer-regionalverkehr.html), [RS1 Bauserie 3](https://heros-rail.com/de/triebzuege/regioshuttle-rs1-bauserie-3-regionalbahn-verkehre.html)
- [Wikipedia: Stadler Regio-Shuttle RS 1](https://de.wikipedia.org/wiki/Stadler_Regio-Shuttle_RS_1), [Alpha Trains](https://www.alphatrains.eu/de/fleet/trainfinder/?lid=43&iid=4&name=REGIO-SHUTTLE+RS1)
- inFranken: [Bad Rodach](https://www.infranken.de/lk/gem/im-stundentakt-nach-bad-rodach-art-5151729), [Ebermannstadt](https://www.infranken.de/lk/forchheim/bald-rollt-der-zug-ebermannstadt-durch-den-landkreis-forchheim-art-3512810)

Die Fotos dieser Seiten dienten nur zum Abmessen und sind nicht im Repository enthalten.

## Marken

agilis-Schriftzug und Vogelschwarm, „Bahnland Bayern“, Stadler und Regio-Shuttle gehören ihren Inhabern.
Eine Lizenz dafür ist hier nicht hinterlegt; vor einer Veröffentlichung des Spiels klären.
