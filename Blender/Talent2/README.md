# Talent 2, DB-Baureihe 442 (Franken-Thüringen-Express) – 3D-Modell für Spiele

Vierteiliger Bombardier Talent 2 in Verkehrsrot, wie er von September 2012 bis Dezember 2023 zwischen
Nürnberg, Bamberg, Coburg und Sonneberg fuhr. Vorbild ist der Zug **442 270 / 442 770**. Außen,
Fahrgastraum, WC und Führerstand sind voll ausgebaut; Türen, Trittstufen, Stromabnehmer, Wischer,
Lichter und Zugziele sind beweglich oder schaltbar. Das Modell entsteht komplett aus Python-Skripten.

| Datei | Größe | Wofür |
| --- | --- | --- |
| `modelle/br442_ftx_voll.glb` | 34 MB | volle Fassung ohne Kompression: Unity, Godot, Blender, three.js |
| `modelle/br442_ftx.glb` | 8,6 MB | gleiche Geometrie, meshopt-komprimiert, für den Browser |
| `viewer/index.html` | | 3D-Betrachter mit Türen, Licht, Zugzielen und Fahrt |

Beide Dateien bestehen den Khronos-Validator mit 0 Fehlern und 0 Warnungen. Sie haben rund
967 000 Dreiecke, 330 Zeichenaufrufe und 53 Materialien.

![Talent 2 442 770](bilder/aussen.jpg)

| 2. Klasse | 1. Klasse |
| --- | --- |
| ![2. Klasse](bilder/klasse2.jpg) | ![1. Klasse](bilder/klasse1.jpg) |
| Führerstand | Mehrzweckbereich mit Rollstuhlplätzen |
| ![Führerstand](bilder/fuehrerstand.jpg) | ![Mehrzweckbereich](bilder/mehrzweck.jpg) |
| Tür mit ausgefahrenen Trittstufen | Nacht |
| ![Tür](bilder/tuer.jpg) | ![Nacht](bilder/nacht.jpg) |
| Dach mit Stromabnehmer | Jakobsdrehgestell |
| ![Dach](bilder/dach.jpg) | ![Jakobsdrehgestell](bilder/jakobsdrehgestell.jpg) |

## Maße

| Größe | Wert | Quelle |
| --- | --- | --- |
| Länge über Kupplung | 72,30 m | Einsatzmerkblatt 442, Wikipedia |
| Breite, Höhe | 2,925 m, 4,26 m | Einsatzmerkblatt, Wikipedia |
| Drehgestellmitten | 4,24 m hinter der Kupplung, dann alle 15,81 / 16,10 m | Seitenzeichnung 8442 |
| Achsstand | Triebdrehgestell 2,30 m, Jakobsdrehgestell 2,80 m | Wikipedia |
| Raddurchmesser | 840 mm | Wikipedia, Herstellerzeichnung |
| Fußboden | 695 mm, hinter dem Führerstand 1250 mm | Wikipedia |
| Einstieg | 800 mm, am Wagen mit WC 600 mm, zwei ausfahrbare Trittstufen | Wikipedia (Ausführung FTX) |
| Türen | 1,30 × 2,00 m im Lichten | Wikipedia |

Die Außenform ist aus den Zeichnungen der Einsatzmerkblätter und aus Fotos von 442 270 und 442 769
gemessen: Kameras wurden aus den Fotos berechnet und die Umrisse auf das Modell zurückgerechnet.

## Wagen

| Wagen | Nummer | Inhalt |
| --- | --- | --- |
| `W1` | 442 770 | Führerstand, 1. Klasse (2+1), 2. Klasse, Mehrzweckbereich, Stromabnehmer |
| `W2` | 443 770 | 2. Klasse, Klappsitze |
| `W3` | 443 270 | WC, zwei Rollstuhlplätze, Mehrzweckbereich, tiefer Einstieg |
| `W4` | 442 270 | Führerstand, 2. Klasse, Mehrzweckbereich |

Gebaut sind 200 feste Sitze und 21 Klappsitze. Die Quellen nennen für den vierteiligen Zug rund 250 Plätze
einschließlich der Klappsitze.

## Im Spiel verwenden

Koordinaten (glTF): y oben, x in Fahrtrichtung (442 770 vorn), Meter, Ursprung in der Zugmitte auf
Schienenoberkante. In Unity mit glTFast, in Godot 4 und Blender mit dem eingebauten Import laden.
Die Browserfassung braucht in three.js `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`.

```
BR442_ftx                              Zugmitte; Extras: lichter, zugziele, wagen, drehgestelle, kupplung …
  W1 … W4                              Wagen, Ursprung mitten zwischen den Drehpunkten; W4 um 180° gedreht
    Wk_Kasten                          alle festen und beweglichen Teile des Wagens
      Wk_Tuer_<L|R>_<vorn|hinten>      Türblätter, Wk_Tritt_<L|R> Trittstufen
      W1/W4_Fuehrerstandstuer_<L|R>    Außentüren des Führerstands
      W1/W4_Fst_Tuer, W1_Glastuer, W3_WC_Tuer   Innentüren
      W1_Stromabnehmer_…, Wk_Wischer_…, Wk_EKontakt, Wk_Zugziel, Wk_Innen_Laufschrift
    W1_DG, W4_DG                       Triebdrehgestelle mit _Radsatz1/2
  Jakobsdrehgestell1 … 3               gemeinsame Drehgestelle unter den Übergängen mit _Radsatz1/2
  Uebergang1 … 3                       Faltenbälge
  Kupplung_vorn, Kupplung_hinten       Kuppelpunkte (leere Knoten)
```

**Fahren im Bogen:** Jakobsdrehgestelle und Triebdrehgestelle auf das Gleis setzen (Lage in den Extras
`drehgestelle`), jeden Wagen zwischen seine beiden Drehpunkte legen und ausrichten, W4 zusätzlich um
180° drehen. Räder um Weg ÷ `radius` drehen. Der Betrachter macht das in `viewer/main.js`
(Funktion `aufGleis`) vor.

**Animationen** (rückwärts abspielen schließt wieder):

| Clip | Bewegung |
| --- | --- |
| `Tueren_links_auf`, `Tueren_rechts_auf` | alle Fahrgasttüren einer Seite, in Fahrtrichtung |
| `Wk_Tuer_<L|R>_auf` | jede Fahrgasttür einzeln |
| `Tritte_links_aus`, `Tritte_rechts_aus` | Trittstufen ausfahren |
| `Fuehrerstandstueren_auf`, `Wk_Fuehrerstandstuer_<L|R>_auf` | Außentüren des Führerstands, zusammen oder einzeln |
| `Innentueren_auf`, `W3_WC_Tuer_auf`, `W1_Glastuer_auf`, `Wk_Fst_Tuer_auf` | WC, Glastür zur 1. Klasse, Tür zum Führerstand |
| `Stromabnehmer_heben` | 4 s, Wippe bleibt waagerecht |
| `Wischer` | einmal hin und zurück |
| `Kupplung_vorn`, `Kupplung_hinten` | E-Kontakte der Scharfenbergkupplung fahren vor |

**Lichter:** Jedes Licht ist ein eigenes Material. Die Extras `lichter` nennen Leuchtfarbe, Stärke und
ob es beim Export an ist; einschalten mit `emissive = farbe`, `emissiveIntensity = staerke`.

| Material | Licht |
| --- | --- |
| `Licht_Spitze`, `Licht_Schluss_vorn`, `Licht_Fernlicht` | am Führerstand von W1 |
| `Licht_Spitze_hinten`, `Licht_Schluss`, `Licht_Fernlicht_hinten` | am Führerstand von W4 |
| `Innenlicht`, `Licht_Fuehrerstand` | Lichtbänder im Fahrgastraum, Leuchte im Führerstand |
| `Licht_Tuertaster`, `Licht_Tuersignal` | grüner Ring der Türtaster, Warnlicht über den Türen |
| `Zugziel` | LED-Anzeigen vorn und seitlich, Laufschriften innen |
| `Licht_Fahrgastinfo` | Bildschirme im Fahrgastraum |
| `Licht_Anzeige_Tacho`, `_EBuLa`, `_Technik`, `_Zugfunk` | Bildschirme im Führerstand |

**Zugziele:** Die Textur von `Zugziel` enthält zu jedem Ziel zwei Zeilen: `2j` das Ziel, `2j+1` „über …“.
Zeile `r` anzeigen: Texturversatz in v um `r / (2 · Anzahl)`. Die Seiten der Bildschirme liegen als
Raster von 4 × 4 Feldern, Ziel `j` im Feld (`j % 4`, `j // 4`). Beim Laden steht Nürnberg Hbf. Enthalten
sind außerdem Coburg, Sonneberg, Saalfeld, Würzburg, Bamberg, Lichtenfels, Jena Saalbf, Kronach,
RB Coburg, „Nicht einsteigen“, „Sonderzug“ und eine dunkle Anzeige. Die Halte stehen in den Extras
`fahrgastinfo_halte`.

**Doppeltraktion:** `Kupplung_vorn` der einen auf `Kupplung_hinten` der anderen Einheit legen
(1,00 m über Schienenoberkante) und beide Kupplungsanimationen abspielen.

## Was gemessen ist und was angenommen

Gemessen oder belegt sind Außenform, Fenster- und Türlagen, Dachgeräte, Beschriftung der rechten Seite und
der Front, Fußbodenhöhen und die FTX-Besonderheiten (Rampen an den Wagenübergängen, Einstieg mit 600 mm
am WC-Wagen, Leder in der 1. Klasse, Kopfstützen in V- und A-Form). Dazu kommen:

- Drehgestelle mit Außenrahmen nach der Herstellerzeichnung
- Fahrgastraum nach Fotos von DB Regio und aus der Zeitschrift SIGNAL: Lichtbänder, Decke, Gepäckablagen,
  orange Haltestangen, Sitzbezug, Mehrzweckbereich
- Führerstand nach Fotos und nach dem Handbuch zum Simulator: Pult, Bildschirme, Hebel, Schaltfelder

Angenommen sind:

- genauer Sitzplan der 1. und 2. Klasse und die Einrichtung des WCs
- Schalttafel im rechten Schrank des Führerstands und Einzelheiten der Rückwand
- kleine Anschriften, die auf den Fotos nicht lesbar sind; die linke Seite ist wie die rechte beschriftet
- Unterseite des Zuges

Netzplan, Plakat und alle Bildschirminhalte sind eigene Zeichnungen, keine Kopien.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `masse442.py` | Maße, Fenster- und Türlagen, Linien und Halte |
| `form442.py`, `flaechen442.py` | Kopfform und Außenhaut |
| `kopf442.py`, `wagen442.py`, `dach442.py`, `unterflur442.py`, `drehgestell442.py` | Außenteile |
| `raum442.py`, `innen442.py`, `sitze442.py`, `innenbilder442.py` | Fahrgastraum und WC |
| `fuehrerstand442.py` | Führerstand |
| `beschriftung442.py`, `schilder442.py`, `material442.py` | Anschriften, Anzeigen, Materialien |
| `zug442.py` | Zusammenbau, Animationen, Export |
| `viewer/` | Betrachter (`main.js`, gebündelt in `talent2-viewer.js`) |

Die Skripte nutzen Hilfsmodule aus `../BR1440`, `../BR612` und `../DesiroHC`.

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow
bvenv/bin/python zug442.py --blend br442.blend --glb roh.glb
npx gltfpack -i roh.glb -o modelle/br442_ftx_voll.glb -noq -kn -km -ke
npx gltfpack -i roh.glb -o modelle/br442_ftx.glb -cc -kn -km -ke -vp 16
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/talent2-viewer.js
```

`--ohne innen,fst` baut nur die Außenhülle. Betrachter: `python -m http.server` im Ordner
`Blender/Talent2`, dann `viewer/index.html` öffnen.

## Quellen

- DB-Einsatzmerkblätter für Feuerwehren:
  [442](https://www1.deutschebahn.com/resource/blob/12718454/27562ebac16468335c1fe52e95fa7a3a/DB-442_________05-2009-data.pdf),
  [3442](https://www1.deutschebahn.com/resource/blob/12718462/96e6492d2fbc33340f3aaa1a52fd1526/DB-3442_12-2016-data.pdf),
  [6442](https://www1.deutschebahn.com/resource/blob/12718472/944f1302fb2068dd1055b5835b9af704/BTH-6442_07-2022-data.pdf),
  [8442](https://www1.deutschebahn.com/resource/blob/12718474/514bb471599765684142c702f3f49cbb/BTH-8442_07-2022-data.pdf)
- [Bombardier Talent 2 (Wikipedia)](https://de.wikipedia.org/wiki/Bombardier_Talent_2)
- [ÖPNV-Info: Talent 2 bei DB Regio Bayern](https://www.oepnv-info.de/reisen/bahnreisen/informationen-zur-barrierefreiheit-und-ausstattung-von-zuegen/fahrzeuginformationen-nahverkehr/talent-2-db-regio-bayern)
- [VGN-Fahrplan 2022](https://www.vgn.de/bf542a71-35c4-218d-94f2-a64a277f2205) für Linien und Halte
- [Zusi-Forum: Führerstand des ET 442](https://forum.zusi.de/viewtopic.php?t=13341&start=80)
- [inFranken: Testfahrt des Franken-Thüringen-Express](http://www.infranken.de/regional/bamberg/Franken-Thueringen-Express-auf-grosser-Testfahrt;art212,324408),
  [DMM: Testfahrt](https://www.dmm.travel/nc/news/dmm-auf-testfahrt-nit-dem-neuen-franken-thueringen-express),
  [PRO BAHN: FTX](https://www.pro-bahn.de/mittel-oberfranken/pdf/FTX.pdf)
- [Fischer, Schienenfahrzeugtagung 2013](https://www.schienenfahrzeugtagung.at/download/PDF2013/07_Fischer.pdf) für die Drehgestelle
- [SIGNAL 3/2012](https://signalarchiv.de/Meldungen/10000913),
  [DB Elektronetz Oberelbe](https://microsites.bahn.de/regional-de/regionen/sachsen/wir/elektronetz_oberelbe/Fahrzeuge),
  [elektrolok.de](https://www.elektrolok.de/news/news.php?news_id=1325),
  [mobil.nrw: Talent 2](https://infoportal.mobil.nrw/technik/spnv-fahrzeuge/elektrotriebwagen-br-442-talent-2.html)
- Führerstand: [Handbuch BR 442 (Dovetail Games)](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/258656/manuals/DB_BR_442_Talent_2_Manual.pdf?t=1742286943),
  [Anleitung zum BR 442](https://gameplay.tips/guides/train-sim-world-4-definitive-db-br-442-guide-procedures-unique-features-cab-controls.html);
  daraus ist nur die Anordnung abgelesen, kein Bild übernommen
- Fotos zum Abmessen (Wikimedia Commons, nicht im Repository enthalten):
  [442 769 in Schweinfurt](https://commons.wikimedia.org/wiki/File:442_769_Franken-Th%C3%BCringen-Express_Schweinfurt.JPG),
  [442 270 in Zapfendorf](https://commons.wikimedia.org/wiki/File:Zapfendorf_Bahnsteig_DBAG_Class_442_270-20170731-RM-155030.jpg)
  (Reinhold Möller, CC BY-SA). Im Modell steckt kein Foto als Textur.

## Marken

DB-Logo, „Franken-Thüringen-Express“, „Bahnland Bayern“ und die übrigen Zeichen gehören ihren Inhabern.
Laut Auftraggeber liegt die Lizenz für die DB-Marken vor. „Talent“ ist eine Marke des Herstellers
(Bombardier, heute Alstom). Das Landeswappen von Thüringen darf nur mit
Genehmigung des Freistaats verwendet werden; vor einer Veröffentlichung des Spiels klären.
