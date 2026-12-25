# RE 19 Franken-Thüringen-Express – Vectron mit Doppelstockwagen

Zwei fertige Züge für Spiele. Beide haben ausgebaute Fahrgasträume auf allen Ebenen, Führerstände mit beweglichen Hebeln und
Zeigern, einzeln bewegliche Türen, schaltbare Lichter, umschaltbare Zugziele und Ton. Alles entsteht aus Python-Skripten.

| Zug | Reihung | Länge |
| --- | --- | --- |
| Mit Steuerwagen | Vectron 193 802, drei Doppelstockwagen, Steuerwagen | 126,65 m |
| Zwei Vectron | Vectron 193 802, fünf Doppelstockwagen, Vectron 193 801 | 171,96 m |

| Datei | Größe | Wofür |
| --- | --- | --- |
| `modelle/re19_steuerwagen_voll.glb` | 36,2 MB | volle Fassung ohne Kompression: Unity, Godot, Blender, three.js |
| `modelle/re19_doppel_voll.glb` | 26,6 MB | volle Fassung mit zwei Loks |
| `modelle/re19_steuerwagen.glb`, `re19_doppel.glb` | 12,9 MB, 10,4 MB | gleiche Geometrie, meshopt-komprimiert, für den Browser |
| `ton/zugklang.js` | | spielt alle Geräusche aus der GLB ab (WebAudio) |
| `viewer/index.html` | | 3D-Betrachter: Zug wählen, fahren, ansehen, bewegen, schalten |

Alle vier Dateien bestehen den Khronos-Validator mit 0 Fehlern und 0 Warnungen. Gezeichnet werden 1,70 Millionen Dreiecke in
619 Aufrufen (Steuerwagen) und 2,39 Millionen in 833 Aufrufen (zwei Loks). In den Dateien stehen nur 766 000 und 576 000, weil
gleiche Wagen, Drehgestelle und Loks ihr Netz teilen. Der Betrachter lässt weit entfernte Innenräume weg.

![Zug mit Steuerwagen](bilder/steuerwagen.jpg)

![Zug mit zwei Vectron](bilder/doppel.jpg)

| Steuerwagen | Lok mit Zugziel |
| --- | --- |
| ![Kopf des Steuerwagens](bilder/kopf.jpg) | ![Vectron 193 802](bilder/lok.jpg) |
| Führerstand | Oberdeck |
| ![Führerstand des Steuerwagens](bilder/fuehrerstand.jpg) | ![Oberdeck](bilder/oberdeck.jpg) |
| Unterdeck | 1. Klasse |
| ![Unterdeck](bilder/unterdeck.jpg) | ![1. Klasse im Oberdeck](bilder/klasse1.jpg) |
| Einstieg mit Treppen | Mehrzweckbereich |
| ![Einstieg](bilder/einstieg.jpg) | ![Mehrzweckbereich](bilder/mehrzweck.jpg) |
| Lok und erster Wagen | Nacht |
| ![Kupplung](bilder/kupplung.jpg) | ![Nacht](bilder/nacht.jpg) |

## Die Fahrzeuge

| | DABpza 785.2 | DBpza 780.1 | DBpbzfa 766.0 |
| --- | --- | --- | --- |
| Rolle | erster Wagen hinter der Lok | übrige Mittelwagen | Steuerwagen |
| Länge über Puffer | 26,80 m | 26,80 m | 27,27 m |
| Sitze 1. und 2. Klasse | 31 und 63 | 0 und 119 | 0 und 91 |
| Masse | 50 t | 50 t | 52 t |
| Nummern | 50 80 36-81 031-7 | 50 80 26-81 084-8, 091-3, 097-0, 088-9 | 50 80 86-81 043-1 |

Alle Wagen sind 2,784 m breit und 4,631 m hoch, haben 20,00 m Drehzapfenabstand, Drehgestelle Görlitz VIII mit 2,50 m Achsstand
und 920-mm-Rädern und fahren 160 km/h. Der Fußboden liegt im Unterdeck 440 mm, am Einstieg 600 mm, im Zwischendeck 1340 mm und
im Oberdeck 2490 mm über der Schiene. Zur Lok siehe [`../BR193`](../BR193).

## Im Spiel verwenden

Koordinaten (glTF): y oben, x in Fahrtrichtung der Lok, Meter, Ursprung in der Zugmitte auf Schienenoberkante. In Unity mit
glTFast, in Godot 4 und Blender mit dem eingebauten Import laden. Die Browserfassung braucht in three.js
`GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`. Eine Kurzanleitung steckt auch in der Datei selbst (Extras `anleitung`).

```
RE19                                   Zugmitte; Extras: anleitung, wagen, drehgestelle, zugziele, kupplung, lichter
  Lok                                  Lokmitte, Aufbau wie in ../Gueterwagen
  W1 … W4 (W5)                         Wagen, Ursprung in der Mitte zwischen den Drehzapfen
    W<k>_Kasten                        Rohbau; darunter _Glas, _Dach, _Unterflur, _Schilder, _Zugziel und
      W<k>_Tuer_<L|R><1|2>             Einstieg, L = links in Fahrtrichtung der Lok, 1 = vorn
      W<k>_Uebergang_<vorn|hinten>     Wagenende mit Gummiwulst, Puffern und Leitungen
      W<k>_Innen_…                     Einstieg, Unterdeck, Zwischendeck, Oberdeck, WC, Mehrzweckbereich
      W<k>_Innentuer_…                 Übergang, WC, Dienstraum, Führerstand
    W<k>_Drehgestell1/2                mit _Radsatz1/2
    W<k>_Kupplung_<vorn|hinten>        Schraubenkupplung
  W4 (Steuerwagen)                     um 180° gedreht, darunter zusätzlich
      W4_Fuehrerstand                  Pult, Schränke, Sitz
      W4_Fst_<Teil>                    Hebel und Zeiger zum Drehen
      W4_Wischer_…, W4_Licht_Kopf      Wischer und Lampen am Kopf
  Lok2                                 zweite Lok am Zugschluss, Teile mit der Vorsilbe Lok2_
```

**Fahren im Bogen:** Lage, Achsstand und Radhalbmesser jedes Drehgestells stehen in den Extras `drehgestelle`. Jedes Drehgestell
auf das Gleis setzen, den Wagen dazwischen ausrichten, Räder um Weg ÷ Radius drehen (Lok 0,625 m, Wagen 0,46 m). Der Betrachter
macht das in `viewer/main.js` (Funktion `aufGleis`) vor.

**Animationen** (rückwärts abspielen schließt oder senkt wieder):

| Clip | Bewegung |
| --- | --- |
| `W<k>_Tuer_<L|R><1|2>_auf` | ein Einstieg |
| `Tueren_links_auf`, `Tueren_rechts_auf` | alle Einstiege einer Zugseite |
| `Innentueren_auf`, `W<k>_Innentuer_…_auf` | Innentüren, zusammen oder einzeln |
| `Stromabnehmer<1|2>_heben` | Stromabnehmer der Lok |
| `Tueren_auf`, `Tuer_<L|R><1|2>_auf` | Führerstandstüren der Lok |
| `Wischer`, `Wischer_Steuerwagen` | einmal hin und zurück |
| `Lok2_…` | dieselben Clips für die zweite Lok |

**Hebel und Zeiger im Steuerwagen:** Jeder Knoten `W4_Fst_<Teil>` dreht sich um die Achse in seinen Extras `bedienung`. Dort stehen
Endlagen, Ruhelage und bei Zeigern die Skala (Wert und Winkel im Bogenmaß): Tacho, Zugkraft, Hauptluftleitung, Hauptluftbehälter,
zwei Bremszylinder, Fahrschalter, E-Bremse, Führerbremse, Zusatzbremse, Richtungsschalter, Sifa-Pedal, LZB-Schalter und Notbremse.

**Lichter:** Jedes Licht ist ein eigenes Material. Die Extras `lichter` nennen Leuchtfarbe, Stärke und ob es beim Export an ist;
einschalten mit `emissive = farbe`, `emissiveIntensity = staerke`.

| Material | Licht |
| --- | --- |
| `Licht_Spitze`, `Licht_Fernlicht`, `Licht_Schluss_vorn` | am Zuganfang (Lok 193 802) |
| `Licht_Spitze_hinten`, `Licht_Fernlicht_hinten`, `Licht_Schluss` | am Zugende (Steuerwagen oder zweite Lok) |
| `Innenlicht` | Leuchten im Fahrgastraum |
| `Licht_Fuehrerstand` | Deckenleuchten in den Führerständen |
| `Licht_Tuertaster`, `Licht_Tuersignal` | Taster und Warnleuchten an den Einstiegen |
| `Licht_Anzeige_…` | Bildschirme in den Führerständen |
| `Zugziel`, `Zugziel Wagen` | Anzeigen an der Lok und an den Wagen |

**Zugziele:** Beide Texturen haben sechs Zeilen: „RE19 Sonneberg Hbf“, „RE19 Nürnberg Hbf“, „RE19 Coburg“, „RE29 Erfurt Hbf“,
„RAILPOOL“ (an den Wagen leer) und „Bitte nicht einsteigen“. Zeile `r` anzeigen: Texturversatz in v um `r / 6`.

## Ton

Die GLB im Repo enthalten 20 selbst gerechnete Klänge: Türwarnton, Türen, Innentüren, Bremsen, Rollen der Wagen, Schienenstöße,
Lüftung, Gong, Wischer, Stromabnehmer, Hauptschalter und Schalter. `ton/zusatzklang.py` erzeugt sie ohne fremde Aufnahmen.

**Motorgeräusch und Pfeifen der Vectron fehlen hier mit Absicht.** Sie beruhen auf der Tonspur eines fremden Videos; für ein
veröffentlichtes Spiel braucht es die Erlaubnis des Kanals. Wie sie eingebettet werden, steht in
[`../BR193/ton`](../BR193/ton/README.md). `zugklang.js` spielt beide Fassungen ab.

```js
import { Zugklang, klangdaten } from "./zugklang.js";
const ton = new Zugklang(new AudioContext(), klangdaten(glbArrayBuffer));      // nach einem Tippen anlegen
ton.setze({ kmh: 80, last: 1 });                       // jedes Bild; last 1 Ziehen, 0 Rollen, -1 Bremsen
ton.hoerer({ loks: [{ abstand: 25, links: -0.3 }], wagen: { abstand: 6, links: 0 }, innen: false });
ton.spiele("tuer_auf", { abstand: 5, links: 0.2 });    // Namen und Zweck stehen in ton.liste
ton.pfeife(0);                                         // 0 tief, 1 hoch; nur mit eingebettetem Lokklang
```

In Unity und Godot die Klänge einzeln laden: Sie liegen als WAV in `ton/klaenge`, Pegel und Zweck in `zusatz.json`.

## Was gemessen ist und was angenommen

Umrisse, Fenster, Türen, Etagenhöhen und Treppen der Wagen folgen den Maßzeichnungen in den DB-Einsatzmerkblättern und zehn Fotos
mit zurückgerechnetem Kamerastandort. Wo sich Zeichnung (jüngerer Typ) und Fotos unterscheiden, gelten die Fotos. Das Pult des
Steuerwagens ist aus Handbuchbildern des Train Sim World vermessen; Schirme, Schilder und Stoffmuster sind eigene Zeichnungen.
Angenommen oder abweichend sind:

- **Reihung:** drei Doppelstockwagen mit Steuerwagen nach Vorgabe des Auftraggebers, fünf Wagen zwischen zwei Loks nach Wikipedia.
- **Nummern:** Die zweite Lok 193 801 und die Wagen im Zug mit zwei Loks sind frei zusammengestellt. Die Prüfziffern sind
  richtig gerechnet.
- **Führerstand:** Der Schrank hinter dem rechten Fenster mit Klappsitz ist auf keinem Bild zu sehen und frei ergänzt.
- **Innenraum:** Die Zweierreihe rechts hinter dem Führerstand, WC, Dienstraum und Verdecktes an den Drehgestellen sind zum Teil
  angenommen.
- **Fahrplan und Zugnummern** auf den Schirmen sind erfunden.
- **Türtöne und Gong** sind eigene Klänge und nicht mit einer Norm oder dem Vorbild abgeglichen.

Im Modell steckt kein Foto als Textur.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `zug_re19.py` | Reihung, Zusammenbau, Animationen, Export |
| `massedo.py`, `flaechendo.py` | Maße, Außenflächen |
| `wagendo.py`, `endedo.py`, `drehgestelldo.py`, `kopfdo.py` | Wagenkasten, Wagenenden, Drehgestell, Kopf des Steuerwagens |
| `innendo.py`, `raumdo.py`, `sitzedo.py` | Fahrgastraum |
| `fuehrerstanddo.py`, `pultdo.py`, `pultbilder.py` | Führerstand, Pult, Schirme und Schilder |
| `materialdo.py`, `beschriftungdo.py`, `schilderdo.py` | Stoffe, Anschriften, Zugziele |
| `ton/zusatzklang.py`, `ton/klaenge/`, `ton/zugklang.js` | Klänge erzeugen, fertige Klänge, Abspieler |
| `viewer/` | Betrachter (`main.js`, gebündelt in `re19-viewer.js`) |

Die Skripte nutzen Hilfsmodule aus `../BR193`, `../Gueterwagen`, `../BR1440`, `../BR612` und `../DesiroHC`.

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow fonttools
bvenv/bin/python zug_re19.py --zug wende --blend zug.blend --glb roh.glb          # --zug doppel: zwei Loks
npx gltfpack -i roh.glb -o voll.glb -noq -kn -km -ke
npx gltfpack -i roh.glb -o web.glb -cc -kn -km -ke -vp 16
python ../BR193/ton/klang_glb.py voll.glb - modelle/re19_steuerwagen_voll.glb Lok ton/klaenge      # zwei Loks: Lok,Lok2
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/re19-viewer.js
```

`--nur wagen` und `--nur lok` bauen nur einen Teil. Betrachter: `python -m http.server` im Ordner `Blender/Dosto` starten, dann
`viewer/index.html` öffnen.

## Quellen

- Wagen: [DB-Einsatzmerkblatt Doppelstockwagen 11/2004](https://www.deutschebahn.com/resource/blob/12723972/27f230ccadd935116edcb92217fda017/DB-Wg-D_____11-2004_Doppelstock-data.pdf), [Mittelwagen Do2010](https://www.deutschebahn.com/resource/blob/12723970/819338424e58c1e185b729d441bd7f89/DB-Wagen-tief-Do2010_03-2018-data.pdf), [Steuerwagen Do2010](https://www.deutschebahn.com/resource/blob/12723964/54a08a54d8198bc0194a832048a0979b/DB-Steuerwagen-Do2010_03-2018-data.pdf), [770/790](https://www1.deutschebahn.com/resource/blob/12723932/1a30fc4566875955a410835c848809bf/DB-770_790_05-2020-data.pdf)
- Wagendaten: [DBpza 780](https://www.deutsche-reisezugwagen.de/wagendaten/780-dbpza/), [DABpza 785](https://www.deutsche-reisezugwagen.de/wagendaten/785-bdnrzf-dabpza/), [DBpbzfa 766](https://www.deutsche-reisezugwagen.de/wagendaten/766-bd3ygeb-dbpbzfa/) (Fotos © Christian Dittmer), [TrainsDepot 766](https://www.trainsdepot.org/en/vehicle/3499/dbpbzfa766), [Liste von Doppelstockwagen der DB](https://de.wikipedia.org/wiki/Liste_von_Doppelstockwagen_der_Deutschen_Bahn)
- Einsatz: [Wikipedia: Franken-Thüringen-Express](https://de.wikipedia.org/wiki/Franken-Th%C3%BCringen-Express), [Railcolor News 10.12.2017](https://railcolornews.com/2017/12/10/de-franken-thuringen-express-db-regio-starts-services-using-the-vde8-high-speed-line/), [Hellertal: RE 19](https://hellertal.startbilder.de/name/galerie/kategorie/deutschland~rb-re-linien-in-bayern~re-19-franken-thueringen-express-nuernberg-erlangen-bamberg-coburg-sonneberge.html)
- Innenraum: [ÖPNV-Info Doppelstockwagen DB Regio Nord](https://www.oepnv-info.de/reisen/bahnreisen/informationen-zur-barrierefreiheit-und-ausstattung-von-zuegen/fahrzeuginformationen-nahverkehr/doppelstockwagen-db-regio-nord)
- Führerstand: [Train Sim World 4, Handbuch S. 101–103](https://cdn.akamai.steamstatic.com/steam/apps/2362300/manuals/TSW4_Manual_ENG.pdf), [Train Sim World 2020, Handbuch](https://steamcdn-a.akamaihd.net/steam/apps/530070/manuals/Train_Sim_World_2020_User_Manual_EN.pdf) (Bilder © Dovetail Games)
- Pfeifen: [EN 15153-2](https://standards.iteh.ai/catalog/standards/cen/a88c8a02-8a2a-43e9-921f-10839d83c406/en-15153-2-2020)

Alle Bilder dienten nur zum Abmessen und sind nicht im Repository enthalten.

## Marken

Laut Auftraggeber liegt eine Lizenz der DB vor. Für Siemens, Vectron, Railpool und Bombardier ist hier keine Lizenz hinterlegt; vor
einer Veröffentlichung des Spiels klären.
