# MAN Lion's City A21 der SÜC Coburg

Zwölf-Meter-Stadtbus Nr. 134 in der weißen Lackierung der SÜC, komplett von innen und außen: Fahrgastraum mit 36 Sitzen und gelben
Haltestangen, Führerhaus mit 45 beweglichen Schaltern, Hebeln und Drehknöpfen, zwei Innenschwenktüren, Absenken, Klapprampe,
Scheibenwischer, schaltbare Lichter und Zielanzeigen für die Coburger Stadtlinien. Alles entsteht aus Python-Skripten.

| Datei | Größe | Wofür |
| --- | --- | --- |
| `viewer/modelle/man_a21_suec.glb` | 6,9 MB | Fassung für den Browser, meshopt-komprimiert, mit eingerechnetem Licht |
| `viewer/index.html` | | 3D-Betrachter: ansehen, einsteigen, jeden Schalter antippen, fahren |
| `bus.py` | | baut das Modell neu: `python bus.py --glb ziel.glb` für Unity, Godot und three.js, `--blend ziel.blend` für Blender |

| | |
| --- | --- |
| ![Außen](bilder/aussen.jpg) | ![Führerhaus](bilder/fuehrerhaus.jpg) |
| ![Fahrgastraum](bilder/fahrgastraum.jpg) | ![Als KI-Bus im Spiel „Linie 735“](bilder/im_spiel.jpg) |

Im Spiel „Linie 735“ fährt der MAN als KI-Bus auf allen Linien. Dafür gibt es dort eine leichte Hülle mit rund 2.700 Dreiecken, gebaut aus derselben
Blender-Datei.

## Das Fahrzeug

| | |
| --- | --- |
| Länge, Breite, Höhe | 11,98 m, 2,50 m, 2,88 m |
| Radstand, Überhang vorn und hinten | 5,875 m, 2,70 m, 3,405 m |
| Einstiegshöhe | 320 mm an Tür 1, 340 mm an Tür 2; Absenken um 80 mm |
| Motor | MAN D 2066 LUH, liegend, 206 kW (280 PS), 1250 Nm, Sechsgang-Automatik |
| Reifen | 275/70 R 22,5 |
| Plätze | 36 Sitze, Stellfläche gegenüber Tür 2 |

Maße aus dem MAN-Prospekt, Außenform aus der Seitenansicht und vier Prospektfotos zurückgerechnet. Das Führerhaus folgt der
Betriebsanleitung des Lion's City und Prospektbildern. Von den SÜC-Wagen selbst lag kein Foto des Führerhauses vor; einzelne Schalter
können dort anders belegt sein.

## Führerhaus

| Bereich | Was sich bedienen lässt |
| --- | --- |
| Tafel | Motor starten und abstellen, Innenlicht, Licht am Fahrerplatz, Rollo, Lampentest, Nebellicht, Anfahrhilfe, Retarder, Warnblinker; Heben, Senken, Absenken von Hand oder an jeder Haltestelle, Schulbus-Warnblinken, Türfreigabe, Türflügel sperren, Kinderwagenwunsch, Rampe; Türtaster, Lichtschalter, Gangwahl, Haltestellenbremse |
| Lenksäule | Lenkrad, Hupe, Blinkerhebel, Retarderhebel |
| Konsole links | Feststellbremse, Luftverteilung, Temperatur, Gebläse, Heizungen, Dachlüfter, Mikrofon, Rückfahrwarner, Drucklufthorn, Batterie, Dachluken, Not-Aus, Spiegelverstellung |
| Zahltisch | Bordrechner mit Fahrscheinverkauf, Drucker, Kundenanzeige |

Im Betrachter zeigen Tacho, Drehzahlmesser, Druckluft, Tank und Kühlmittel laufende Werte, das Fahrerdisplay Gang, Halt, Uhrzeit und
bis zu 33 Kontrollleuchten. Alle vier Spiegel zeigen echte Spiegelbilder, passend zur Wölbung ihres Glases.

## Im Spiel verwenden

Koordinaten (glTF): y oben, vorn = −z, rechts (Türseite) = +x, Meter, Ursprung auf der Fahrbahn in der Fahrzeugmitte. In Unity mit glTFast,
in Godot 4 und Blender mit dem eingebauten Import laden. Die Browserfassung braucht in three.js
`GLTFLoader.setMeshoptDecoder(MeshoptDecoder)`.

```
MAN_A21_SUEC                 Extras: lichter, ziele, zielzeilen, masse, auge, lichtstufen
  Aufbau                     federt und kniet
    Karosserie, Unterboden, Innenraum, Fahrerplatz
    Tuerrahmen_1/2, Tuer_1v, Tuer_1h, Tuer_2v, Tuer_2h und je _Saeule
    Spiegel_R/L, Spiegel_Innen, Spiegel_Rund, Wischer_R/L, Rampe, Rollo_Tuch, Rollo_Stab
    Zielanzeige_vorn/_rechts/_links/_hinten
    Lenksaeule → Lenkrad
    Zeiger_…, Taste_…, Taster_…, Knopf_…, Hebel_…
  Lenkung_VR/VL → Rad_VR/VL, Rad_HR, Rad_HL
```

**Animationen** (rückwärts abspielen schließt oder hebt wieder):

| Clip | Bewegung | Dauer |
| --- | --- | --- |
| `Tuer_1_auf`, `Tuer_2_auf` | Innenschwenktür, beide Flügel | 1,9 s |
| `Kneeling` | Türseite 80 mm tiefer | 2,2 s |
| `Rampe_auf` | Klapprampe an Tür 2 | 3,0 s |
| `Wischer` | einmal hin und zurück | 1,5 s |
| `Lenkung` | geradeaus, links, rechts, geradeaus; Räder und Lenkrad | 4,0 s |
| `Raeder_rollen` | eine Umdrehung | 2,0 s |

**Schalter bewegen** (Angaben in den Extras des Knotens, Achsen des Knotens in glTF):

| Extra | Bedeutung |
| --- | --- |
| `kipp` | Wippe: gedrückt um so viele Grad um x kippen; `Hebel_Feststellbremse`: um z mit umgekehrtem Vorzeichen, Ruhelage = angezogen |
| `hub` | Taster: gedrückt um so viele Meter entlang y verschieben |
| `winkel`, `stand` | Zeiger: Drehung um y um Zielwinkel minus `winkel`. Tacho 206 − 1,69 · km/h, Drehzahl 183,5 − (n/100 − 5) · 7,94, kleine Uhren 122 − 64 · Füllstand |
| `grad`, `dreh` | Drehknopf: Ruhelage in Grad |
| `spiegel` | je Glas Mitte, Achsen, Breite, Höhe und Wölbungsradius |

**Räder:** um x drehen, Weg ÷ 0,478 m. Kurveninneres Rad höchstens 38 Grad, Lenkrad 810 Grad je Seite.

**Lichter:** Jedes Licht ist ein eigenes Material `Licht_…`. Die Extras `lichter` nennen Leuchtfarbe, Stärke und Grundzustand; einschalten mit
`emissive = farbe`, `emissiveIntensity = staerke`. Blinker, Stand-, Abblend-, Fern-, Nebel-, Brems-, Schluss- und Rückfahrlicht,
Innenlicht, Licht am Fahrerplatz, Leselampen, Haltewunsch, Türwarnung, Instrumente, Tasten, Bildschirme und Zielanzeigen schalten einzeln.

**Fahrziele:** Die Texturen der Zielanzeigen haben 16 Zeilen, die Texte stehen in den Extras `ziele`. Zeile `k` anzeigen: Texturversatz in v um
`k / 16`. Dabei sind Ziele der Linien 1401 bis 1410, „Coburg ZOB“, „Betriebsfahrt“ und „Bitte nicht einsteigen“.

## Eingerechnetes Licht

Die Browserfassung trägt an jedem Punkt drei Beleuchtungsstärken als Farbe: Rot Tageslicht, Grün Lampen im Fahrgastraum, Blau Lampen am
Fahrerplatz, jeweils die Wurzel des Werts geteilt durch `lichtstufen`. `viewer/licht.js` mischt sie je nach Tageszeit und Schalterstellung.

```
python bus.py --fein --blend fein.blend
python backen.py fein.blend licht.npz --spp 64
python bus.py --aus fein.blend --licht licht.npz --glb betrachter.glb
gltfpack -i betrachter.glb -o viewer/modelle/man_a21_suec.glb -cc -kn -km -ke -vp 16 -vt 15 -vn 10
```

Die mitgelieferte Browserfassung ist vor der letzten Änderung entstanden; der rechte Außenspiegel sitzt dort noch 30 cm weiter hinten als im
Skript. Nach einer neuen Ausgabe die Dateigröße in `viewer/index.html` (`data-bytes`) anpassen. `python vorlagen.py` schreibt die Bilder und Listen für die
Anzeigen neu. Gebraucht werden Blender als Python-Modul (`bpy` 5), numpy, scipy, shapely, Pillow und die Schrift Inter; `netz.py` und
`schriften.py` liegen im Ordner `../Vito`.

## Rechte

Alle Netze, Bilder, Symbole und Klänge sind selbst gezeichnet oder gerechnet. Fotos und die Betriebsanleitung dienten nur zum Messen.
Die Haltestellen sind aus dem Netz der SÜC gekürzt. MAN, Lion's City, der Löwe, das SÜC-Zeichen und das VGN-Zeichen sind Marken ihrer
Inhaber; vor einer Veröffentlichung ist deren Erlaubnis nötig. Schrift der Anzeigen: Inter, SIL Open Font License 1.1
(`viewer/lib/inter.LICENSE.txt`). Betrachter: three.js, MIT-Lizenz (`viewer/lib/three.LICENSE.txt`).
