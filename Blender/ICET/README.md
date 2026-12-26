# ICE T „Coburg“ – Baureihe 411, siebenteilig

Triebzug 1176 der zweiten Bauserie für Spiele, komplett von innen und außen: Lounge hinter der Glaswand, 1. und 2. Klasse,
Bordrestaurant, Kleinkindabteil, WCs und beide Führerstände. Er neigt sich im Bogen, hat einzeln bewegliche Türen, Bugklappen mit
Kupplung, zwei Stromabnehmer, schaltbare Lichter, umschaltbare Zugziele und Ton. Alles entsteht aus Python-Skripten.

| Datei | Größe | Wofür |
| --- | --- | --- |
| `modelle/br411_coburg_voll.glb` | 54,9 MB | volle Fassung ohne Kompression: Unity, Godot, Blender, three.js |
| `modelle/br411_coburg.glb` | 17,8 MB | gleiche Geometrie, meshopt-komprimiert, für den Browser |
| `ton/icetklang.js` | | spielt alle Geräusche aus der GLB ab (WebAudio) |
| `viewer/index.html` | | 3D-Betrachter: fahren, ansehen, bewegen, schalten |

Beide Dateien bestehen den Khronos-Validator mit 0 Fehlern und 0 Warnungen. Gezeichnet werden 1,92 Millionen Dreiecke in 691
Aufrufen. In der Datei stehen nur 1,16 Millionen, weil Sitze, Drehgestelle und Köpfe ihr Netz teilen. Der Betrachter lässt weit
entfernte Innenräume weg.

![Der ganze Zug im Bogen](bilder/zug.jpg)

| Grüner Streifen am Kopf (heutiges Aussehen) | Roter Streifen, umschaltbar |
| --- | --- |
| ![Kopf mit grünem Streifen](bilder/kopf.jpg) | ![Kopf mit rotem Streifen](bilder/rot.jpg) |
| Neigetechnik im Bogen, 8 Grad | Bugklappen offen, Kupplung ausgefahren |
| ![Zug neigt sich im Bogen](bilder/neigung.jpg) | ![Kupplung](bilder/kupplung.jpg) |
| Einstieg mit Klapptritt | Triebdrehgestell |
| ![Einstieg](bilder/einstieg.jpg) | ![Drehgestell](bilder/drehgestell.jpg) |
| Stromabnehmer | Nacht |
| ![Stromabnehmer](bilder/stromabnehmer.jpg) | ![Nacht](bilder/nacht.jpg) |
| Führerstand | Lounge mit Blick über die Schulter |
| ![Führerstand](bilder/fuehrerstand.jpg) | ![Lounge](bilder/lounge.jpg) |
| 1. Klasse | 2. Klasse |
| ![1. Klasse](bilder/klasse1.jpg) | ![2. Klasse](bilder/klasse2.jpg) |
| Bordrestaurant | Bordbistro |
| ![Bordrestaurant](bilder/restaurant.jpg) | ![Bordbistro](bilder/bistro.jpg) |

## Das Fahrzeug

| | |
| --- | --- |
| Länge | Zug 184,4 m, Endwagen 27,45 m, Mittelwagen 25,90 m |
| Drehzapfenabstand, Achsstand, Raddurchmesser | 19,00 m, 2,70 m, 890 mm |
| Fußboden, Einstiegsschwelle | 1250 mm und 930 mm über der Schiene |
| Masse, Leistung, Anfahrzugkraft | 368 t, 4000 kW, 200 kN |
| Höchstgeschwindigkeit, Neigung | 230 km/h, bis 8 Grad |
| Sitze 1. und 2. Klasse | 55 und 321, dazu 24 Plätze im Bordrestaurant |

| Knoten | Wagen | Nummer | Einrichtung | Sitze |
| --- | --- | --- | --- | --- |
| `W1` | 28 | 5411 076 | 1. Klasse mit drei halboffenen Abteilen, Lounge, Führerstand, Stromabnehmer 1 | 43 |
| `W2` | 27 | 5411 176 | vorn 1., hinten 2. Klasse, zwei WCs, angetrieben | 59 |
| `W3` | 26 | 5411 276 | Bordrestaurant, Bistro, Küche, Kleinkindabteil, WC, angetrieben | 6 |
| `W4` | 24 | 5411 876 | 2. Klasse, drei Fahrradplätze, WC, Personal-WC | 68 |
| `W5` | 23 | 5411 776 | 2. Klasse, Dienstabteil, zwei WCs, angetrieben | 68 |
| `W6` | 22 | 5411 676 | 2. Klasse, Rollstuhlplatz, WC und Rollstuhl-WC, angetrieben | 66 |
| `W7` | 21 | 5411 576 | 2. Klasse, Lounge, Führerstand, Stromabnehmer 2 | 66 |

Jeder Platz hat die Nummer aus dem Sitzplan der Bahn; auch die Reservierungsanzeigen stimmen damit überein.

## Im Spiel verwenden

Koordinaten (glTF): y oben, x in Fahrtrichtung (Wagen 28 vorn), Meter, Ursprung in der Zugmitte auf Schienenoberkante. In Unity mit
glTFast, in Godot 4 und Blender mit dem eingebauten Import laden. Die Browserfassung braucht in three.js
`GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`. Eine Kurzanleitung steckt auch in der Datei selbst (Extras `anleitung`).

```
BR411_ice_t                            Zugmitte; Extras: anleitung, wagen, drehgestelle, neigung, zugziele, kupplung, ausfuehrung, lichter
  W1 … W7                              Wagen, Ursprung in der Mitte zwischen den Drehzapfen; W7 ist um 180° gedreht
    W<k>_Drehgestell_vorn/_hinten      mit _Radsatz1/2
    W<k>_Neigung                       dreht um x, 1,55 m über der Schiene
      W<k>_Kasten                      Rohbau; darunter _Huelle, _Glas, _Balg_…, _Schilder, _Zugziel und
        W<k>_Tuer_<L|R>…, _Tritt_…     Einstiege; W2, W4, W5 und W6 haben je Seite _vorn und _hinten
        W<k>_innen_…                   Raum, Sitze, Ausstattung, Licht, Türen, WC
        W1/W7_Fst_…                    Führerstand mit Hebeln, Tacho und Glastür zur Lounge
        W1/W7_Klappe_…, _Kupplung      Bug
        W1/W7_Stromabnehmer_…          auf dem Schlitten, der die Neigung ausgleicht
        W1/W7_Wischer_…                Scheibenwischer
```

**Fahren im Bogen:** Lage, Achsstand und Radhalbmesser jedes Drehgestells stehen in den Extras `drehgestelle`. Jedes Drehgestell auf
das Gleis setzen, den Wagen dazwischen ausrichten, Räder um Weg ÷ 0,445 m drehen.

**Neigetechnik:** Die Knoten aus `neigung.knoten` um ihre x-Achse drehen, Winkel mal `neigung.vorzeichen`, höchstens 8 Grad. Die
Schlitten aus `neigung.gegen` um denselben Winkel zurückdrehen, dann bleibt der Stromabnehmer aufrecht unter dem Fahrdraht. Oder die
Clips `Neigen_links` und `Neigen_rechts` anteilig abspielen. Der Betrachter rechnet die Neigung aus Tempo und Krümmung
(`viewer/main.js`, Funktionen `aufGleis` und `neige`).

**Animationen** (rückwärts abspielen schließt oder senkt wieder):

| Clip | Bewegung | Dauer |
| --- | --- | --- |
| `Tueren_links_auf`, `Tueren_rechts_auf` | alle Einstiege einer Zugseite mit Klapptritt | 3,0 s |
| `W<k>_Tuer_<L\|R>_auf`, `W<k>_Tuer_<L\|R>_<vorn\|hinten>_auf` | ein Einstieg | 3,0 s |
| `Innentueren_auf`, `W<k>_innen_…_auf`, `W<1\|7>_Fst_Glastuer_auf` | Innentüren, zusammen oder einzeln | 1,6 s |
| `Neigen_links`, `Neigen_rechts` | ganzer Zug bis 8 Grad | 3,0 s |
| `Kupplung_vorn`, `Kupplung_hinten` | Bugklappen auf, Kupplung fährt aus | 6,0 s |
| `Stromabnehmer1_heben`, `Stromabnehmer2_heben` | Stromabnehmer; im Betrieb ist einer oben | 4,0 s |
| `Wischer_vorn`, `Wischer_hinten` | einmal hin und zurück | 2,4 s |

**Hebel und Zeiger:** `W1_Fst_…` und `W7_Fst_…` mit AFB, Fahrschalter, Zugbremse, Richtungsschalter, Sifa-Pedal und Tachozeiger.
Jeder dreht sich um die Achse in seinen Extras `bedienung`; dort stehen Endlagen, Ruhelage und beim Tacho die Skala.

**Lichter:** Jedes Licht ist ein eigenes Material. Die Extras `lichter` nennen Leuchtfarbe, Stärke und ob es beim Export an ist;
einschalten mit `emissive = farbe`, `emissiveIntensity = staerke`.

| Material | Licht |
| --- | --- |
| `Licht_Spitze`, `Licht_Fernlicht`, `Licht_Schluss_vorn` | am Wagen 28 |
| `Licht_Spitze_hinten`, `Licht_Fernlicht_hinten`, `Licht_Schluss` | am Wagen 21 |
| `Innenlicht`, `Licht_Ablage`, `Licht_Restaurant`, `Licht_Leselampen` | im Fahrgastraum |
| `Licht_Fuehrerstand`, `Licht_Pult`, `Licht_Pult_Tasten` | im Führerstand |
| `Licht_Tuertaster`, `Licht_Tuersignal` | Taster und Warnleuchten an den Einstiegen |
| `Zugziel` | Anzeigen neben den Türen |

**Zugziele:** Die Texturen von `Zugziel` (außen) und `Laufschrift` (innen) haben acht Zeilen: München Hbf, Hamburg-Altona, Berlin
Gesundbrunnen, Wien Hbf, Dresden Hbf, Frankfurt (Main) Hbf, „Nicht einsteigen“ und leer. Zeile `r` anzeigen: Texturversatz in v um `r / 8`.

**Streifen grün oder rot:** Eingestellt ist der grüne Streifen mit „Deutschlands schnellster Klimaschützer“. Für den roten
Streifen in den Extras `ausfuehrung.rot` nachsehen: Farbe des Materials `Streifen_Kopf` setzen, die genannten Knoten ein- und ausblenden.

## Ton

Die GLB enthält 20 Schleifen für das Fahrgeräusch und 22 einmalige Klänge: Türen mit Warnton, Innentüren, Bremsen, Neigetechnik,
Bugklappen, Stromabnehmer, Hauptschalter, Schienenstöße, Wischer, Gong und zwei Pfeifen. `ton/icetklang.py` rechnet alles selbst.
Es steckt keine Aufnahme darin.

Der Motorton entsteht aus den Schaltflanken eines Umrichters, dem Magnetfluss im Ständer und den Eigenschwingungen des Gehäuses:
feste Pulsfrequenz bis 30 km/h, danach 11, 7, 5, 3 Pulse und ab 130 km/h einer je Periode. In jeder Stufe steigt der Ton mit dem
Tempo und springt beim Umschalten zurück. Dazu kommen Getriebe, Netzstromrichter, Rollen, Fahrtwind und Nachhall.

```js
import { Zugklang, klangdaten } from "./icetklang.js";
const ton = new Zugklang(new AudioContext(), klangdaten(glbArrayBuffer));      // nach einem Tippen anlegen
ton.setze({ kmh: 80, last: 1 });                       // jedes Bild; last 1 Ziehen, 0 Rollen, -1 Bremsen
ton.hoerer({ loks: [{ abstand: 25, links: -0.3 }], wagen: { abstand: 6, links: 0 }, innen: false });
ton.spiele("tuer_auf", { abstand: 5, links: 0.2 });    // Namen und Zweck stehen in ton.liste
ton.pfeife(0);                                         // 0 tief, 1 hoch
```

`loks` sind die Abstände zu den Motorwagen W2, W3, W5 und W6. `innen` ist `false` (draußen), `"wagen"` oder `true` (Führerstand). Mit
`achsen: [{ abstand, links }]` für alle Drehgestelle rollt bei der Vorbeifahrt jedes einzeln am Ohr vorbei. Als eine Datei ohne Importe:
`npx esbuild ton/icetklang.js --bundle --format=esm --outfile=icet_klang.js`. In Unity und Godot die Klänge einzeln laden: Sie liegen
als WAV in `ton/klaenge`, Bezugstempo in `klang.json`, Pegel und Zweck in `zusatz.json`.

## Was gemessen ist und was angenommen

Wagenkästen, Fenster, Türen, Dach, Drehgestelle und Stromabnehmer folgen den maßstäblichen Zeichnungen im Fahrzeuglexikon der Bahn.
Die Kopfform ist aus drei Pressefotos und der Zeichnung gemeinsam ausgeglichen. Sitze und Schränke stehen nach dem Sitzplan, Höhen und
Breiten kommen aus Innenfotos. Der Führerstand ist aus zwei Fotos vermessen, die Belegung der Hebel und Tasten steht im Handbuch des Train
Simulator. Angenommen oder abweichend sind:

- **Klang:** Zum ICE T liegen keine Messwerte vor. Pulsfrequenz, Umschaltpunkte, Getriebe und Eigenschwingungen sind Annahmen,
  ebenso Pfeifen, Türtöne und Gong.
- **Verdecktes:** Technik unter dem Boden, Innenseiten der Drehgestelle, Küchenschränke und Kuppelraum sind zum Teil frei ergänzt.
- **Neigetechnik:** Der Drehpunkt in 1,55 m Höhe ist angenommen.
- **Schirme, Fahrplan, Zugnummern, Reservierungen, Speisekarte und Hefte** sind erfunden, die Laufwege orientieren sich an echten Linien.
- **Kleine Anschriften:** Die Massen der einzelnen Wagen sind so verteilt, dass zusammen etwa 368 t herauskommen.
- **Schrift:** Fira Sans steht für die Hausschrift der Bahn.

Im Modell steckt kein Foto als Textur.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `zug411.py` | Reihung, Zusammenbau, Animationen, Export |
| `masse411.py`, `form411.py`, `kopfform411.json`, `flaechen411.py` | Maße, Kopf- und Kastenform, Außenflächen |
| `wagen411.py`, `kopf411.py`, `dach411.py`, `drehgestell411.py`, `unterflur411.py` | Kästen, Kopf, Dach, Drehgestelle, Unterflur |
| `raum411.py`, `innen411.py`, `sitze411.py`, `innenbilder411.py` | Fahrgastraum |
| `fuehrerstand411.py`, `pult411.py`, `pultbilder411.py` | Führerstand, Pult, Schirme und Schilder |
| `material411.py`, `beschriftung411.py`, `schilder411.py`, `ice_zeichen.json`, `schriften/` | Stoffe, Anschriften, Zugziele |
| `ton/icetklang.py`, `ton/klaenge/`, `ton/icetklang.js` | Klänge erzeugen, fertige Klänge, Abspieler |
| `viewer/` | Betrachter (`main.js`, gebündelt in `icet-viewer.js`) |

Die Skripte nutzen Hilfsmodule aus `../BR193`, `../BR1440`, `../BR612`, `../DesiroHC` und `../Dosto`.

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow fonttools
bvenv/bin/python zug411.py --blend zug.blend --glb roh.glb
npx gltfpack -i roh.glb -o voll.glb -noq -kn -km -ke
npx gltfpack -i roh.glb -o web.glb -cc -kn -km -ke -vp 16
python ton/icetklang.py
python ../BR193/ton/klang_glb.py voll.glb ton/klaenge modelle/br411_coburg_voll.glb W2,W3,W5,W6 ton/klaenge
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/icet-viewer.js
```

`--nur W1,W3` baut nur diese Wagen. Betrachter: `python -m http.server` im Ordner `Blender/ICET` starten, dann `viewer/index.html` öffnen.

## Quellen

- Zeichnungen, Sitzplan, Daten: [DB-Fahrzeuglexikon ICE T, 2. Serie](https://assets.static-bahn.de/dam/jcr:af13732c-f910-46ef-9a6b-13ef732249e7/215192-289018.2023-01-03-09-16-39.pdf), [1. Serie](https://assets.static-bahn.de/dam/jcr:4925f5ab-a1e2-4b5e-9205-221aab02f243/215191-289017.2023-01-03-09-15-29.pdf), [Einsatzmerkblatt 411](https://www.deutschebahn.com/resource/blob/13758410/eb067561ba55ead24cbf46b03512ef84/BR-411-DB-AG-01-2026-data.pdf), [Einsatzmerkblatt 415](https://www.deutschebahn.com/resource/blob/13758412/212ddb733ccabde241592867ea0aa67b/BR-415-DB-AG-01-2026-data.pdf), [Infografik ICE-Baureihen](https://www.deutschebahn.com/resource/blob/7033126/29ebcd7e67e8de5a842d1247aa72c199/Infografik-Uebersicht-ICE-Baureihen-data.pdf), [loco-info](https://www.loco-info.com/view.aspx?id=13123)
- Außen: [DB: ICE-T](https://www.deutschebahn.com/de/ICE-T-7033054), [DB: 1999, ICE-T](https://www.deutschebahn.com/de/1999-ICE-T-7033064), [DB: 30 Jahre ICE](https://www.deutschebahn.com/de/presse/suche_Medienpakete/30-Jahre-ICE/Die-Baureihen-im-Laufe-der-Zeit) (Fotos © Deutsche Bahn AG / Volker Emersleben, Claus Weber, Frank Barteld, Uwe Miethe, Sascha Weise, Hartmut-Joachim Sigrist)
- Innen: [bahn.de: ICE T](https://www.bahn.de/service/ueber-uns/zugtypen/ice-t), [int.bahn.de: ICE T](https://int.bahn.de/en/trains/long-distance-trains/ice_t), [SEAT61: Sitzplan](https://www.seat61.com/reference/trainseatplans/ICE-T-7-car.pdf), [SEAT61: ICE](https://www.seat61.com/trains-and-routes/ice.htm), [ShowMeTheJourney](https://showmethejourney.com/trains-guide/train/12-icet)
- Führerstand: [Train Simulator, Handbuch BR 411](https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/222610/manuals/DB%20BR%20Class%20411%20%27ICE-T%27.pdf) (Bilder © Dovetail Games)
- Name: [ICE-Treff 2003](https://www.ice-treff.de/index.php?id=22120)
- Klang: [TU Darmstadt: Umrichter in Bahnen](https://www.lea.tu-darmstadt.de/media/lea/medien/srt_freunde/srt_freunde_vortragsreihe/kurz01.pdf), [Linköping: Geräusche von Fahrmotoren](https://ep.liu.se/ecp/170/005/ecp19170005.pdf), [Tampere: Pulsverfahren im Vergleich](https://trepo.tuni.fi/bitstream/10024/144736/1/An_Experimental_Assessment_of_Modulation_Methods.pdf)

Alle Bilder dienten nur zum Abmessen und sind nicht im Repository enthalten. Schrift: Fira Sans, SIL Open Font License 1.1
(`schriften/OFL.txt`).

## Marken

Laut Auftraggeber liegt eine Lizenz der DB vor. Für Siemens sowie Bombardier und Fiat Ferroviaria (beide heute Alstom) ist hier
keine eigene Lizenz hinterlegt; vor einer Veröffentlichung des Spiels klären.
