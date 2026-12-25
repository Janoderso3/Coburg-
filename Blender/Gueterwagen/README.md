# Güterzüge mit Vectron BR 193 – drei 3D-Züge für Spiele

Drei fertige Güterzüge, jeder 276 m lang: eine Lok der Baureihe 193 und zwölf Wagen, fest gekuppelt. Hinter jeder
Lok laufen alle sechs Wagenarten: Container-, Taschen-, Kessel-, Schiebewand-, Schüttgut- und Rungenwagen. Die Loks haben
zwei ausgebaute Führerstände; Türen, Wischer, Stromabnehmer, Schiebewände und Entladeklappen bewegen sich, die Ladung lässt
sich ausblenden. Alles entsteht aus Python-Skripten.

| Datei | Größe | Wofür |
| --- | --- | --- |
| `modelle/gueterzug_db_cargo_voll.glb` | 25,5 MB | 193 300 der DB Cargo, volle Fassung: Unity, Godot, Blender, three.js |
| `modelle/gueterzug_mrce_voll.glb` | 27,0 MB | X4 E-642 (193 642) der MRCE, volle Fassung |
| `modelle/gueterzug_railpool_voll.glb` | 27,1 MB | 193 802 der Railpool, volle Fassung |
| `modelle/gueterzug_db_cargo.glb`, `_mrce.glb`, `_railpool.glb` | 7,1 bis 7,8 MB | gleiche Geometrie, meshopt-komprimiert, für den Browser |
| `viewer/index.html` | | 3D-Betrachter: Zug wählen, bewegen, Ladung, Licht, fahren |

Alle sechs Dateien bestehen den Khronos-Validator mit 0 Fehlern und 0 Warnungen. Gezeichnet werden je Zug rund
1,6 Millionen Dreiecke in etwa 400 Zeichenaufrufen. In der Datei stehen nur 620 000 bis 664 000, weil gleiche
Teile (Radsätze, Drehgestelle, Wagen einer Art) ihr Netz teilen.

![193 300 der DB Cargo](bilder/db_cargo.jpg)

![X4 E-642 der MRCE](bilder/mrce.jpg)

![193 802 der Railpool](bilder/railpool.jpg)

| Mitte des Railpool-Zugs | Zugschluss |
| --- | --- |
| ![Zugmitte](bilder/zugmitte.jpg) | ![Zugschluss](bilder/zugschluss.jpg) |
| Schiebewand offen, Paletten | Kesselwagen und Holz |
| ![Schiebewandwagen](bilder/schiebewand.jpg) | ![Kesselwagen](bilder/kesselwagen.jpg) |
| Kupplung | Pult |
| ![Kupplung](bilder/kupplung.jpg) | ![Pult](bilder/pult.jpg) |
| Führerstand | Nacht |
| ![Führerstand](bilder/fuehrerstand.jpg) | ![Nacht](bilder/nacht.jpg) |

## Die Züge

| | DB Cargo | MRCE | Railpool |
| --- | --- | --- | --- |
| Lok | 193 300 (MS, vier Stromabnehmer) | X4 E-642 (MS, vier Stromabnehmer) | 193 802-6 (AC, zwei Stromabnehmer, Frontanzeige) |
| 1 | Containertragwagen DB: Maersk, Hapag-Lloyd | Taschenwagen VTG: DHL, LKW Walter | Kesselwagen Ermewa |
| 2 | Schiebewandwagen DB | Containertragwagen AAE: Evergreen, CMA CGM | Schiebewandwagen Rail Cargo |
| 3 | Taschenwagen DB: LKW Walter, Schenker | Kesselwagen VTG | Containertragwagen Wascosa: COSCO, Maersk |
| 4 | Schüttgutwagen DB, Kohle | Kesselwagen VTG | Rungenwagen Rail Cargo, Fichte |
| 5 | Kesselwagen GATX | Rungenwagen Transwaggon, Fichte | Schüttgutwagen Rail Cargo, Erz |
| 6 | Rungenwagen DB, Eiche | Schiebewandwagen Transwaggon | Schüttgutwagen Ermewa, Erz |
| 7 | Schüttgutwagen DB, Kohle | Schüttgutwagen On Rail, Schotter | Taschenwagen Wascosa: DSV, LKW Walter |
| 8 | Containertragwagen DB: Hamburg Süd, Hoyer, MSC | Containertragwagen VTG: ONE, Bertschi, Triton | Containertragwagen Wascosa: Evergreen, Stolt, Hapag-Lloyd |
| 9 | Kesselwagen VTG | Schiebewandwagen Transwaggon | Schiebewandwagen Rail Cargo |
| 10 | Schiebewandwagen DB | Taschenwagen AAE: LKW Walter, DHL | Kesselwagen Wascosa |
| 11 | Rungenwagen DB, Eiche | Schüttgutwagen On Rail, Schotter | Taschenwagen Wascosa |
| 12 | Taschenwagen DB | Rungenwagen Transwaggon, Fichte | Rungenwagen Rail Cargo, Fichte |

## Maße

| Fahrzeug | Länge über Puffer | Drehzapfenabstand | Bemerkung |
| --- | --- | --- | --- |
| BR 193 | 18,98 m | 9,50 m | Breite 3,012 m, Höhe 4,248 m, Achsstand 3,00 m, Räder 1250 mm |
| Containertragwagen Sgns | 19,64 m | 14,20 m | Platz für 60 Fuß |
| Taschenwagen Sdggmrss (T3000e) | 34,20 m | 2 × 14,20 m | zwei Hälften, drei Drehgestelle |
| Kesselwagen Zans, 95 m³ | 17,00 m | 11,46 m | Tank zur Mitte um 1° geneigt |
| Schiebewandwagen Habbiins 344 | 23,90 m | 18,36 m | je Seite zwei Wände |
| Schüttgutwagen Falns 121 | 13,04 m | 7,70 m | je Seite zwei Klappen |
| Rungenwagen Snps 719 | 20,84 m | 15,80 m | Drehgestelle DB 665 |

Alle Güterwagen haben 1,80 m Achsstand und 920-mm-Räder; außer dem Rungenwagen laufen sie auf Drehgestellen der Bauart Y25.
Die Lok leistet 6400 kW und zieht mit 320 kN an; sie fährt je nach Ausführung 160 oder 200 km/h und durch Bögen ab 80 m.

## Im Spiel verwenden

Koordinaten (glTF): y oben, x in Fahrtrichtung, Meter, Ursprung in der Zugmitte auf Schienenoberkante. In Unity mit glTFast,
in Godot 4 und Blender mit dem eingebauten Import laden. Die Browserfassung braucht in three.js
`GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`.

```
Gueterzug_DB_Cargo | _MRCE | _Railpool  Zugmitte; Extras: wagen, drehgestelle, ladung, kupplung, lichter …
  Lok                                   Lokmitte
    Lok_Kasten                          Außenhaut, Dach, Unterflur, Schilder
      Kopf1, Kopf2                      Lokenden mit Fuehrerstand<n>, Tuer_<L|R><n>, Wischer<n>, Lichtern
      Stromabnehmer<n>_Grund            darin _Unterarm > _Oberarm > _Wippe
    Drehgestell1, Drehgestell2          mit _Radsatz1/2
  W1 … W12                              Wagen; der Taschenwagen besteht aus W<k>a und W<k>b
    W<k>_Kasten                         Untergestell und Aufbau, darunter alles Bewegliche und die Ladung
      W<k>_Schiebewand_<L|R><1|2>       L = links in Fahrtrichtung, 1 = vordere Wagenhälfte
      W<k>_Klappe_<L|R><1|2>            Entladeklappen
      W<k>_Container<n>, _Anhaenger<n>, _Holz, _Paletten, _Schuettgut
    W<k>_Drehgestell1/2(/3)             mit _Radsatz1/2
    W<k>_Kupplung_vorn, _hinten         Schraubenkupplung und Bremsschlauch
    Zugschluss                          zwei Tafeln, nur am letzten Wagen
```

**Fahren im Bogen:** Lage und Achsstand jedes Drehgestells stehen in den Extras `drehgestelle`. Jedes Drehgestell auf das
Gleis setzen, den Wagenkasten dazwischen ausrichten, Räder um Weg ÷ Radius drehen (Lok 0,625 m, Wagen 0,46 m). Der Betrachter
macht das in `viewer/main.js` vor.

**Ladung umschalten:** Die Extras `ladung` nennen je Gruppe die Knoten: `Container`, `Sattelanhaenger`, `Holz`, `Paletten`,
`Schuettgut`. Zum Entladen den Knoten unsichtbar schalten; die leeren Wagen sind darunter vollständig gebaut.

**Animationen** (rückwärts abspielen schließt wieder):

| Clip | Bewegung |
| --- | --- |
| `Stromabnehmer<n>_heben` | je Stromabnehmer (DB und MRCE vier, Railpool zwei) |
| `Tueren_auf`, `Tuer_<L|R><1|2>_auf` | Führerstandstüren, zusammen oder einzeln |
| `Wischer` | einmal hin und zurück |
| `W<k>_Schiebewand_<L|R><1|2>_auf` | eine Wand eines Schiebewandwagens |
| `Schiebewaende_links_auf`, `Schiebewaende_rechts_auf` | die vordere Wand aller Schiebewandwagen |
| `W<k>_Klappen_auf`, `Klappen_auf` | Entladeklappen eines oder aller Schüttgutwagen, die Ladung sinkt mit |

Je Wagenseite darf nur eine der beiden Schiebewände offen sein, sie schieben sich übereinander.

**Lichter:** Jedes Licht ist ein eigenes Material. Die Extras `lichter` nennen Leuchtfarbe, Stärke und ob es beim Export an
ist; einschalten mit `emissive = farbe`, `emissiveIntensity = staerke`.

| Material | Licht |
| --- | --- |
| `Licht_Spitze`, `Licht_Fernlicht`, `Licht_Schluss_vorn` | am vorderen Ende der Lok |
| `Licht_Spitze_hinten`, `Licht_Fernlicht_hinten`, `Licht_Schluss` | am hinteren Ende der Lok |
| `Licht_Fuehrerstand` | Deckenleuchten in beiden Führerständen |
| `Licht_Anzeige_Tacho`, `_EBuLa`, `_Technik`, `_Zugfunk` | Bildschirme im Führerstand |
| `Zugziel` | LED-Frontanzeige, nur Railpool |

**Frontanzeige (Railpool):** Die Textur von `Zugziel` enthält vier Zeilen: „RAILPOOL“, „DGS 41857“, „Güterzug“ und „Bitte
nicht einsteigen“. Zeile `r` anzeigen: Texturversatz in v um `r / 4`.

**Einzelne Wagen:** Jeder Wagen ist ein eigener Teilbaum mit dem Ursprung in der Wagenmitte auf Schienenoberkante und lässt sich
im Spiel aus dem Zug lösen.

## Was gemessen ist und was angenommen

Die Lok folgt der Maßzeichnung und dem Grundriss im Einsatzmerkblatt, den Siemens-Datenblättern und Fotos der drei Loks mit
zurückgerechnetem Kamerastandort. Die Wagen folgen den Typzeichnungen und Werkfotos in den Katalogen von DB Cargo und Rail Cargo
und dem VTG-Datenblatt. Angenommen oder abweichend sind:

- **Wagennummern:** nur 4558 531, 6646 401, 2740 003 und 4725 041 stammen von Fotos, alle anderen sind erfunden, ebenso Container-
  und Anhängernummern. Die Prüfziffern sind richtig gerechnet.
- **Farben:** Lok und DB-Wagen nach Fotos; die Farbtöne der Wagen von VTG, GATX, Ermewa, Wascosa, AAE, Transwaggon, On Rail und
  Rail Cargo sind angenommen.
- **Firmenzeichen:** mit ähnlichen freien Schriften nachgezeichnet, sie weichen leicht vom Original ab.
- **Anschriften:** Halteranschriften, Werkstattkürzel, Untersuchungsdaten und Lastgrenzen sind zum Teil angenommen.
- **Führerstand:** Pult nach dem Foto im Einsatzmerkblatt; Raumhöhen, Rückwand, Schränke und der Platz des EBuLa-Bildschirms sind
  zum Teil angenommen. Bildschirminhalte sind eigene Zeichnungen, Zugnummern und Fahrzeiten erfunden.
- **Rechte Lokseite unter dem Rahmen:** nach dem Foto einer Schwesterlok.
- **Taschenwagen, Behälter und Sattelanhänger:** Kleinteile und Unterseiten sind angenommen.

Im Modell steckt kein Foto als Textur.

## Ton

Die Güterzüge haben noch keinen Ton. Das Werkzeug dafür liegt in [`../BR193/ton`](../BR193/ton/README.md); wie ein ganzer Zug klingt, zeigt der RE 19 in
[`../Dosto`](../Dosto/README.md#ton). Echte Aufnahmen der Vectron mit freier Lizenz gibt es auf Wikimedia Commons:

- [EU46 of PKP Cargo.webm](https://commons.wikimedia.org/wiki/File:EU46_of_PKP_Cargo.webm): Anfahrt einer Vectron MS in Ostrava-Svinov,
  9,8 s, Karel Furiš / Wikimedia Commons, CC BY-SA 3.0
- [Videos of trains in Slovakia](https://commons.wikimedia.org/wiki/Category:Videos_of_trains_in_Slovakia): „Siemens Vectron MS of S Rail Lease
  in Železničná spoločnosť Slovensko service.webm“, 66 s; Lizenz auf der Dateiseite nachlesen

Bei CC BY-SA den Urheber nennen und die bearbeitete Tondatei unter dieselbe Lizenz stellen.

## Dateien

| Datei | Inhalt |
| --- | --- |
| `zuege.py` | Reihung der drei Züge, Halter, Farben, Ladung |
| `gueterzug.py` | Zusammenbau, Animationen, Export |
| `basis_gw.py`, `drehgestell_gw.py`, `ende_gw.py`, `anschriften_gw.py`, `firmen.py` | gemeinsame Teile, Anschriften, Firmenzeichen |
| `sgns.py`, `t3000.py`, `kessel.py`, `habb.py`, `falns.py`, `snps.py` | die sechs Wagenarten |
| `container.py`, `trailer.py`, `ladung.py` | Container, Sattelanhänger, Holz, Schüttgut, Paletten |
| `viewer/` | Betrachter (`main.js`, gebündelt in `gueterzug-viewer.js`) |
| [`../BR193`](../BR193) | die Lok |

Die Skripte nutzen Hilfsmodule aus `../BR1440`, `../BR612` und `../DesiroHC`. Schriften: siehe `schrift/SCHRIFTEN.md`.

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow fonttools
bvenv/bin/python gueterzug.py --art db --blend zug.blend --glb roh.glb      # oder mrce, railpool
npx gltfpack -i roh.glb -o modelle/gueterzug_db_cargo_voll.glb -noq -kn -km -ke
npx gltfpack -i roh.glb -o modelle/gueterzug_db_cargo.glb -cc -kn -km -ke -vp 16
npx esbuild viewer/main.js --bundle --minify --format=iife --outfile=viewer/gueterzug-viewer.js
```

`--nur 1,4` baut nur diese Wagen, `--ohne-fst` lässt die Führerstände weg. Betrachter: `python -m http.server` im Ordner
`Blender/Gueterwagen`, dann `viewer/index.html` öffnen; `?zug=mrce` oder `?zug=railpool` wählt den Zug.

## Quellen

- Güterwagenkatalog der DB Cargo: [Katalog 2011](https://nl.dbcargo.com/resource/blob/1430008/9767e97bb070ccbbf77efd84e7d64948/freight_wagon_catalog_v2011-data.pdf), [Sgns 696](https://gueterwagenkatalog.dbcargo.com/katalog/nach-gattung/Sgns-696-5852706), [Sgns 681](https://gueterwagenkatalog.dbcargo.com/katalog/nach-gattung/s-drehgestellflachwagen-mit-4-radsaetzen/Sgns-681-8713116), [Kesselwagen 95 m³](https://gueterwagenkatalog.dbcargo.com/catalogue/by-wagon-category/Tank-wagons-for-standard-mineral-oil-95-m%C2%B3-9121232), [Habbiins 344](https://gueterwagenkatalog.dbcargo.com/catalogue/by-wagon-category/h-covered-high-capacity-sliding-wall-wagons/Habbiins-344-9120554), [Falns 121](https://gueterwagenkatalog.dbcargo.com/katalog/nach-gattung/f-offene-schuettgutwagen/Falns-121-5832358), [Snps 719](https://gueterwagenkatalog.dbcargo.com/katalog/nach-gattung/s-drehgestellflachwagen-mit-niederbindeeinrichtungen/Snps-719-0-5853550), [Sdggmrs 738](https://gueterwagenkatalog.dbcargo.com/katalog/nach-gattung/s-drehgestellflachwagen-mit-6-radsaetzen/sdggmrs-s-738-5852764)
- Rail Cargo: [Habbiins 2743](https://www.railcargo.com/pl/dam/jcr:f3a409c8-b5cc-406c-95d7-3f72719872e9/habbiins-2743.pdf), [Sdggmrss](https://www.railcargo.com/en/dam/jcr:5a212126-c51b-441f-9f90-edcb1ffc005e/sdggmrss-fs.pdf), [Falns-x](https://www.railcargo.com/sl/dam/jcr:19c6aa82-cd74-43a4-9103-441409b0dd06/falns-x-fs.pdf)
- VTG: [Kesselwagen Zans](https://www.vtg.de/loesungen/flotte/mineraloel-kesselwagen-hell/mineral-oil-rail-tank-car_zans), [Taschenwagen T3000e](https://www.vtg.de/fileadmin/VTG/Dokumente/waggon_datenblaetter/Taschenwagen-T3000e-T72.104D.pdf)
- Lok: siehe [`../BR193/README.md`](../BR193/README.md)

Die Fotos dieser Seiten dienten nur zum Abmessen und sind nicht im Repository enthalten.

## Marken

Laut Auftraggeber liegt eine Lizenz der DB vor. Für Siemens, Vectron, MRCE, Railpool, die Wagenhalter (VTG, GATX, Ermewa, Wascosa, AAE,
Transwaggon, On Rail, Rail Cargo) und alle Reedereien und Speditionen auf Containern und Anhängern ist hier keine Lizenz
hinterlegt; vor einer Veröffentlichung des Spiels klären.
