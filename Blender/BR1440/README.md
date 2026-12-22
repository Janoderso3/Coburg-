# DB-Baureihe 1440 (Alstom Coradia Continental) – Blender-Modell für Spiele

Prozedurales Modell des Elektrotriebzugs 1440 mit der zweiten Kopfform des Coradia Continental.
Das Modell wird komplett aus Python-Skripten gebaut (Blender als Python-Modul) und als GLB für
Spiele exportiert, mit beweglichen Teilen, eingebauten Animationen, schaltbaren Lichtern,
umschaltbarer Zugzielanzeige und den Original-Logos der Betreiber.

| Variante | Datei | Länge | Wagen | Lackierung |
| --- | --- | --- | --- | --- |
| `hlb3` | `modelle/br1440_hlb3.glb` | 56,9 m | ET 352: 1440 352 + 1441 852 + 1440 852 | HLB (Hessenbahn), „RB75 Wiesbaden Hbf“ |
| `hlb4` | `modelle/br1440_hlb4.glb` | 73,3 m | 1440 160 + 1441 160 + 1441 660 + 1440 660 (Nummer angenommen) | HLB, Mittelwagen mit je einer Tür |
| `sbahn4` | `modelle/br1440_sbahn4.glb` | 73,3 m | 1440 032 + 1441 032 + 1441 532 + 1440 532 | DB S-Bahn Nürnberg, „S1 Bamberg“ |
| `regio3` | `modelle/br1440_regio3.glb` | 56,9 m | 1440 311 + 1441 811 + 1440 811 | DB Regio, „RB33 Aachen Hbf“ |
| `regio5` | `modelle/br1440_regio5.glb` | 89,7 m | 1440 234 + 1441 234 + 1441 434 + 1441 734 + 1440 734 | DB Regio (RE 8), „RE8 Mönchengladbach Hbf“ |

Zu jeder Variante gibt es eine leichte Fassung ohne Fahrgastraum und Führerstand
(`…_aussen.glb`), etwa für Züge, denen der Spieler nicht zusteigt. Jede Datei gibt es zweimal:

- `modelle/` – für den Browser (three.js), mit meshopt komprimiert (klein, braucht den Decoder)
- `modelle/spiel/` – für Unity, Godot und andere Engines: ohne meshopt, nur mit
  `KHR_mesh_quantization` (ganzzahlige Vertexdaten, ohne Decoder lesbar)

**HLB komplett in einer Datei:** `modelle/br1440_hlb_voll.glb` (33 MB) enthält beide HLB-Züge,
ET 352 (dreiteilig) und den Vierteiler, jeweils mit Fahrgastraum, Führerstand, allen Animationen und
Extras. Die Daten haben volle Genauigkeit (Gleitkomma) und brauchen keine Erweiterung; die Datei öffnet
in Blender, Unity, Godot, three.js und einfachen glTF-Betrachtern (Khronos-Validator: 0 Fehler,
0 Warnungen). Der Vierteiler steht 6 m daneben auf einem Parallelgleis. Alle Knoten unter den Wurzeln
und alle Animationen tragen die Variante als Vorsilbe (`hlb3_W1_Tuer1_La`, `hlb4_Tueren_links_auf`),
damit die Namen eindeutig sind; die Materialnamen (Lichter, Anzeigen) bleiben gleich.

![S-Bahn Nürnberg](bilder/sbahn4_front.jpg)

| HLB ET 352 (3-teilig) | HLB-Vierteiler, Kopfseite |
| --- | --- |
| ![HLB ET 352](bilder/hlb3_front.jpg) | ![HLB-Vierteiler](bilder/hlb4_seite.jpg) |
| RE 8 (5-teilig) | |
| ![RE 8](bilder/regio5_front.jpg) | |
| Fahrgastraum (HLB) | Führerstand |
| ![Fahrgastraum](bilder/fahrgastraum.jpg) | ![Führerstand](bilder/fuehrerstand.jpg) |
| Dach (S-Bahn Nürnberg) | |
| ![Dach](bilder/dach.jpg) | |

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
| Frontscheibe | 2,275 … 3,47 m, ~33° geneigt, oben ±1,0 m breit, unten bis an die Kinnecken (±0,505 m) | Fotos ET 270, ET 348, 1440 534 |
| Spitzenlicht oben / Lüftungsgitter | 3,57–3,80 m / 3,82–3,98 m | Foto |
| Kupplungsnische | ±0,62 m (bündig mit der Innenkante der Augen), bis 1,39 m (Mitte) | Fotos ET 270, ET 348 |
| Kopfnaht (Ende Kopfmodul) | 2,95 m hinter der Kupplungsebene | Foto |
| Führerstandstür | 0,63 m breit, 1,30 … 2,92 m; Fenster 0,42 m breit (2,16–2,79 / 1,70–2,08 m) | Fotos Bad Vilbel, Forstbrücke |
| Griffstangen neben der Tf-Tür | ±0,47 m neben der Türmitte, 1,32 … 2,58 m | Foto Bad Vilbel |
| Türtaster (Fahrgasttür) | 0,14 m neben der Schließkante, 1,55 und 1,31 m | Foto Bad Vilbel |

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

**HLB** (Seitenfoto Bad Vilbel, Kamera aus acht Fenstern und der Tür gelöst, 0,7 Pixel Fehler):

- Der Endwagen entspricht dem der S-Bahn Nürnberg (alle Fenster und die Tür liegen auf 2 Pixel genau).
- Der **Vierteiler** hat Mittelwagen mit nur einer Tür, beide 3,40 m neben der Wagenmitte zum
  mittleren Übergang hin (4 Türen je Seite, wie im Datenblatt). Der Stromabnehmer sitzt am hinteren
  Ende von Wagen 2.
- Der **Dreiteiler** ET 352 hat den zweitürigen Mittelwagen der S-Bahn.
- Lackierung (Höhen über SO): dunkle Schürze bis 1,06 m; gelbe Kopffläche bis 3,085 m; roter
  Schrägstreifen hinter der Tf-Tür, unten 1,0 m breit und fast senkrecht, oben 2,3 m breit und flach
  in das Dachband auslaufend (Kanten als Kurven zurückprojiziert); rotes Dachband 3,125 … 3,41 m,
  darunter weiße (3,08–3,125), türkisgrüne (3,025–3,08) und dunkelblaue Linie (2,96–3,025).
- Wortmarke „HLBahn“: Vorderkante des H 1,84 m hinter der Kupplung, Versalien 2,20 … 2,42 m.
  RMV-Zeichen 1,52 … 2,18 m, 1,22 … 1,36 m hoch. Klassenziffern 0,26 m hoch in den Fensterpfeilern,
  großes rotes Fahrrad (1,1 × 0,55 m) unter dem Fenster neben der Tür.
- Zugzielanzeige zusätzlich seitlich oben im fünften Fenster des Endwagens.
- Front (Fotos ET 270 frontal, ET 348, ET 350): rot zwischen den Charakterlinien und zwischen den
  Augen bis zum Bogen über der Kupplungsnische; unter den Augen und neben der Nische gelb; dunkle
  Haube und Kinn; „ET“-Nummer 0,32 m breit zwischen Auge und Lackfuge; „HLBahn“ mit Grundlinie 1,575 m.
  Der Wischer steht bei der HLB leicht nach außen, bei der DB nach innen.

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

Für die HLB kamen zwei weitere Kameras dazu: **ET 352 auf der Kaiserbrücke Mainz** (mit vier
Frontpunkten, für Frontlogo und Nummer) und **Bahnhof Bad Vilbel** (Seite des Vierteilers). Bei der
Bad-Vilbel-Kamera ist die Lage entlang des Zuges aus Punkten einer Ebene nur schwach bestimmt; die
Unterkante der Fahrgasttür (0,76 m) legt sie fest.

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

- **Front:** Scheibe und Kinn als durchgehendes dunkles Schild, schwarzer Siebdruckrand (unten breiter),
  Lackfuge von den Kinnecken nach außen, eine runde LED-Leuchte je Auge (weiß oder rot, Fernlicht als
  hellere Stufe derselben Leuchte), oberes Spitzenlicht hinter einer grauen Abdeckscheibe,
  Lüftungsgitter, Umriss der Wartungsklappe, Führerstandstür mit zwei Fenstern und Griffstangen.
- **Kupplung:** Scharfenberg Typ 10 mit dunklem Kopf, Kegel mit Haken und Trichter (0,24 m Abstand),
  E-Kontaktkästen mit gelben Warndreiecken, hellem Abdeckblech, Entkupplungshebel und rotem
  Schlauchgriff, rund 0,85 m breit.
- **Türen:** Türtaster mit Leuchtring auf dem (vom Bahnsteig aus) linken Flügel, Signalleuchte im
  oberen Türrahmen.
- **Drehgestelle:** Enddrehgestell mit Fahrmotoren und Sandrohren, Jakobs-Drehgestell mit
  Wellenbremsscheiben. Beide haben Primärfedern, Luftfedern, Dämpfer und Radsätze mit Spurkranz.
- **Dach** (Draufsicht 1440 011 in Trier, Seitenansicht 1440 020):
  - Gerätekästen mit schrägen, gelamellten Seiten in Anthrazit: hinter der Haube ein flaches
    Gerätebündel mit Rohr, dann das große Klimagerät mit Lüftern, Lüfterklappe, Bremswiderstand mit
    Gitterdeckel und flache Kästen bis zum Übergang
  - Silikon-Isolatoren, Dachleitung, schwarze Kabelschlaufen an den Übergängen, Hauptschalter
  - Einholm-Stromabnehmer (DB-Wippe 1950 mm) als Gelenkkette; beim HLB-Vierteiler am hinteren Ende
    von Wagen 2
- **Fahrgastraum** (HLB nach dem Innenfoto des Vierteilers, 2. Klasse):
  - Niederflur 0,80 m, über den Drehgestellen 1,18 m mit Rampen
  - Sitzgruppen 2+2 vis-à-vis in der Fensterteilung: dunkle Kopfschale, silberne Seitenrahmen mit
    runder Gelenkkappe, Armlehnen als Bügel mit Holzauflage, Haltegriff am Gang
  - Bezüge: HLB orange-rot mit Pinselstrichen in Gelb, Rot und Grau; DB blau gemustert
  - breiter Holztisch (0,66 m) mit weißem Fuß und Abfallbehälter, weiße Fensterblenden mit Laibung,
    Heizungsverkleidung mit Lüftungsschlitzen, Garderobenhaken, cremeweiße Wände (HLB)
  - Gepäckablagen über den Fenstern, Lichtbänder, Mehrzweckbereiche mit Klappsitzen und Haltestangen
  - gelbe Einstiegskanten, Universal-WC im ersten Mittelwagen
  - Fahrgastinformation nach dem Innenfoto eines 1440 (Leipzig Hbf): im Einstieg je Abteilseite
    ein TFT-Monitor 19 Zoll (4:3) im hellgrauen Gehäuse auf einer Säule, rechts vom Durchgang;
    unter der Decke über den Durchgängen orange LED-Innenanzeigen (Ziel und „Nächster Halt“).
    Die TFT-Seite zeigt Linie, Ziel, Uhr, nächsten Halt, Ausstiegsseite und die folgenden Halte mit
    Ankunftszeiten, unten Betreiber- und Verbundzeichen; HLB im Hausblau mit gelber Kante, DB weiß
    mit roter Kante (S-Bahn mit grünem Linienzeichen)
  - 1. Klasse vorn in den Endwagen bis zur Glastrennwand: Sitze 2+1 mit dunkelgrauem Stoff,
    Kopfpolster und hellen Kopfschonern (angenommen, ohne Foto)
- **Führerstand** nach dem Foto aus Leipzig:
  - königsblaues, glänzendes Pult um den mittigen Fahrerplatz
  - vom Fahrer aus links der Diagnosebildschirm mit gelben Softkeys, dann Tacho, Feld mit farbigen
    Tasten, Mittelbildschirm, rechts Zugdateneingabe mit Zifferntastatur, Druckmesser und Notaus
  - Reihe farbiger Leuchttasten oben, Fahr-/Bremshebel, gelber Knopf, Schwanenhalsmikrofon,
    Tf-Sitz mit blaugrauem Stoff, Riffelblechboden, Deckenleuchte
  - Zugzielanzeige als LED-Punktmatrix hinter der Scheibe
- **Drehgestelle:** dunkle Radscheiben mit blanker Lauffläche, dunkle Achslagerdeckel
- **Beschriftung:** alle Schilder in einem Atlas mit einem Material (`beschriftung.py`):
  - Original-Logos von Wikimedia Commons (Ordner `logos/`, Quellen in `logos/QUELLEN.md`):
    DB-Keks, S-Bahn-Zeichen und Schriftzug „S-Bahn Nürnberg“, Bahnland Bayern, Alstom, HLB, RMV
  - Fahrzeugnummern, UIC-Nummern mit Prüfziffer (`94 80 1440 352-1 D-HEB`), Klassenschilder,
    Fahrrad- und Rollstuhl-Piktogramme, Datenfelder, VGN-Zeichen (nach Foto gezeichnet)
  - HLB: „HLBahn“ an Front und Seite, „ET 352“ an beiden Fronten, RMV-Zeichen, am Vierteiler
    zusätzlich das blau-grüne Pfeilzeichen (nach Foto nachgezeichnet)

## Im Spiel verwenden

- **Browser (three.js):** `modelle/…glb`, komprimiert mit `EXT_meshopt_compression` und
  `KHR_mesh_quantization`; im Loader `GLTFLoader.setMeshoptDecoder(MeshoptDecoder)` setzen.
- **Unity, Godot, Blender:** `modelle/spiel/…glb` direkt importieren (Unity mit glTFast oder
  UnityGLTF, Godot 4 mit dem eingebauten glTF-Import). Braucht eine Engine ganz unkomprimierte Daten,
  hilft `npx gltfpack -i modelle/spiel/br1440_hlb3.glb -o hlb3_roh.glb -noq -kn -km -ke`.

Koordinaten (glTF): **y oben, x in Fahrtrichtung** (Führerstand von Wagen 1 bei +x), Meter, Ursprung
in der Zugmitte auf Schienenoberkante.

```
BR1440_<variante>                       Zugmitte, Extras: variante, titel, laenge, lichter, zugziele
  W1 … Wn                               Wagen; Ursprung in der Mitte zwischen den beiden Drehzapfen,
                                        Wn (Endwagen am Zugschluss) um 180° gedreht
    Wk_Kasten, Wk_Glas, Wk_Innen, Wk_Sitze, Wk_Ausstattung, Wk_Dachgeraete, Wk_Schilder, Wk_Kupplung …
    Wk_Fuehrerstand, Wk_Zugziel         nur Endwagen
    Wk_Tuer<n>_<L|R><a|b>               Türflügel (Schwenkschiebetür), Extras: oeffnen_aus, oeffnen_schieben
    Wk_TfTuer_<L|R>                     Führerstandstür (Drehtür), Extras: dreh_achse, dreh_winkel
    Wk_Wischer                          Scheibenwischer
    Wk_Licht_Spitze / Wk_Licht_Schluss  weiße bzw. rote Scheibe der Leuchten; je Fahrtrichtung eine einblenden
    Wk_Licht_Tuersignal                 Signalleuchten über den Fahrgasttüren
    Wk_Kupplung_EKontakt                E-Kontakte der Kupplung (nur Endwagen, Animation Kupplung_…)
  Kupplung_vorn, Kupplung_hinten        Kuppelpunkte (leere Knoten)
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
- jede Tür einzeln: `Wk_Tuer<n>_<L|R>_auf` (beide Flügel einer Fahrgasttür, gleiche Bewegung wie oben)
  und `Wk_TfTuer_<L|R>_auf`. Im Betrachter öffnet ein Klick auf eine Tür genau diese Tür.
- `Kupplung_vorn`, `Kupplung_hinten`: die E-Kontakte der Scharfenbergkupplung fahren in 1,5 s 0,10 m vor.

**Kuppeln (Doppeltraktion):** Die leeren Knoten `Kupplung_vorn` und `Kupplung_hinten` liegen an den
Stirnflächen der Kupplungsköpfe (1,07 m über SO, `hinten` zeigt nach hinten). Zum Kuppeln den Knoten
`Kupplung_vorn` der einen Einheit auf `Kupplung_hinten` der anderen legen, beide Achsen gegenläufig;
danach die Animationen `Kupplung_…` beider Einheiten abspielen. Die Extras `kupplung` nennen dieselben
Punkte (glTF-Koordinaten) und die Länge zwischen den Kupplungsköpfen.

**Lichter:** Jedes Licht hat ein eigenes Material mit festem Namen. Die Extras des Wurzelknotens
(`lichter`) nennen für jedes Material die Leuchtfarbe, die Stärke im eingeschalteten Zustand und ob
es beim Export an ist. Ausgeschaltete Lichter haben im glTF keine Leuchtfarbe; das Spiel setzt
`emissive = farbe` und `emissiveIntensity = staerke`.

| Material | Licht | beim Export |
| --- | --- | --- |
| `Licht_Spitze`, `Licht_Schluss` | Spitzen- und Schlusslicht (dazu `Wk_Licht_…` je Fahrtrichtung einblenden); Fernlicht: `Licht_Spitze` mit `staerke_fern` statt `staerke` | an |
| `Licht_Tuertaster` | grüner Leuchtring der Türtaster (Türfreigabe) | aus |
| `Licht_Tuersignal` | orange Signalleuchte über der Tür (beim Schließen) | aus |
| `Licht_Fuehrerstand` | Deckenleuchte im Führerstand (im Betrieb aus, wie auf den Fotos) | aus |
| `Licht_Anzeige_ETCS`, `_Tacho`, `_Mitte`, `_rechts` | Bildschirme im Führerstand | an |
| `Innenlicht` | Lichtbänder im Fahrgastraum | an |
| `Licht_Fahrgastinfo` | TFT-Monitore im Einstieg (Linie, Ziel, nächster Halt, folgende Halte) | an |
| `Licht_Innenanzeige` | orange LED-Innenanzeigen über den Durchgängen | an |
| `Zugziel` | LED-Zugzielanzeigen (aus: dunkle Anzeige) | an |

**Zugziele:** Die Textur des Materials `Zugziel` enthält alle Ziele untereinander (je Zeile 160 × 19
LED-Punkte), zu jedem Ziel zwei Zeilen: `2j` das Ziel, `2j+1` die Liniennummer mit „über …“. Die
Listen stehen in den Extras `zugziele` und `zugziel_ueber`; Ziel 0 ist das Ziel der Variante. Zeile `r`
anzeigen: Texturversatz in v um `r / (2 · Anzahl)` (glTF-UV, v nach unten), für `map` und
`emissiveMap`. Wie im Betrieb wechselt der Betrachter alle 3 s zwischen Ziel und Zwischenhalten.
**Fahrgastinformation innen:** Die TFT-Seiten (Material `Licht_Fahrgastinfo`) liegen als Raster in einer
Textur, Ziel `j` im Feld (`j % Spalten`, `j // Spalten`); die Extras `fahrgastinfo_raster` nennen
[Spalten, Zeilen], der Versatz ist (`Spalte / Spalten`, `Zeile / Zeilen`). Die LED-Innenanzeigen
(Material `Licht_Innenanzeige`) haben die Zeilenordnung der Zugzielanzeige: `2j` Ziel, `2j+1`
„Nächster Halt: …“ (Extras `innenanzeige_zeilen`). Die Halte stehen in den Extras
`fahrgastinfo_halte` und in `masse.py` (`HALTE`): S-Bahn Nürnberg nach den Linienfahrplänen des VGN
(Jahresfahrplan 2027), HLB und NRW nur sichere Halte, Lücken mit „…“.
Enthalten sind RB75 und RB11 (HLB), S1 bis S4 (S-Bahn Nürnberg), RE8, RB27 und RB33 (NRW),
„Nicht einsteigen“, „Sonderfahrt“ und eine dunkle Zeile. Der Betrachter zeigt das mit der Zielauswahl.

**Draw-Calls:** Sitze, Raum und Ausstattung sind je Wagen zu wenigen Netzen zusammengefasst. Die
volle 4-teilige Fassung hat rund 720 000 Dreiecke (davon gut 200 000 in den Sitzen), die
Außenfassung rund 415 000. Für Züge, in die der Spieler nicht einsteigt, ist die Außenfassung gedacht.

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
| `logos/` | Original-Logos (SVG/PNG von Wikimedia Commons), Quellen in `QUELLEN.md` |
| `material.py` | Materialien und Lackierungen (DB S-Bahn, DB Regio, HLB) |
| `masse.py` | Maße, Fenster-/Türlagen, Varianten |
| `zug.py` | Zusammenbau, Animationen, Export |
| `paket.py` | mehrere GLB zu einer Datei zusammenfassen (HLB komplett) |
| `abgleich.py` | Kameras aus den Fotos, Überlagerung Modell/Foto |
| `ansichten.py` | Renderansichten (Cycles) |
| `viewer/` | 3D-Betrachter (`index.html`, `main.js`, gebündelt in `br1440-viewer.js`) |
| `modelle/` | fertige GLB-Dateien für den Browser (meshopt-komprimiert) |
| `modelle/spiel/` | fertige GLB-Dateien für Engines (ohne Kompressionserweiterung) |

## Bauen

```sh
python -m venv bvenv
bvenv/bin/pip install bpy shapely mapbox-earcut numpy pillow
bvenv/bin/python zug.py --variante sbahn4 --blend br1440_sbahn4.blend --glb roh_sbahn4.glb
bvenv/bin/python zug.py --variante sbahn4 --ohne-innen --glb roh_sbahn4_aussen.glb
npx gltfpack -i roh_sbahn4.glb -o modelle/br1440_sbahn4.glb -cc -kn -km -ke -vp 16
npx gltfpack -i roh_sbahn4.glb -o modelle/spiel/br1440_sbahn4.glb -kn -km -ke -vp 16
# HLB in einer Datei: beide Züge ohne Quantisierung, dann zusammenfassen
npx gltfpack -i roh_hlb3.glb -o voll_hlb3.glb -noq -kn -km -ke
npx gltfpack -i roh_hlb4.glb -o voll_hlb4.glb -noq -kn -km -ke
python paket.py -o modelle/br1440_hlb_voll.glb voll_hlb3.glb voll_hlb4.glb --abstand 6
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
| DarmstadtHBF RB75 1440348HLB | Bh116k | CC BY-SA 4.0 | HLB-Lackierung, Kamera der Front (ET 348), Wischer, Kupplung |
| DB 1440 234 RE8 Mönchengladbach | Rob Dammers | CC BY 2.0 | RE-8-Ausführung |
| 1440 019 als RB 70 in Kaiserslautern | Firolei | CC0 | RE/RB-Endwagen |
| Bahnhof Bad Vilbel – Coradia Continental der HLB | ManuelB701 | CC0 | Kamera, HLB-Vierteiler, Lackierung, Türen |
| 440.3DB 1440 (1440 352 A W) | Joachim Lutz | CC BY-SA 4.0 | Kamera, HLB-Front, ET 352 |
| CoradiaContinHLB11, CoradiaContinentalRB11 | Tfran71 | CC BY-SA 4.0 | HLB-Logo, RMV-Zeichen, Haube, Front |
| Rame Hessische Landesbahn, Francfort-sur-le-Main, 2025-11-29 – 1 (ET 270) | Chabe01 | CC BY-SA 4.0 | HLB-Front frontal: Scheibe, Augen, Fuge, Nische, Nummer |
| Bahnhof Ansbach S4 1440034DB (1440 534) | Bh116k | CC BY-SA 4.0 | Scheibe und Kinnecken (DB) |
| L08 858 Bf Leipzig Hbf, Fahrgastraum 1440 4xx | Falk2 | CC BY-SA 4.0 | TFT-Monitor und LED-Innenanzeige |

**Logos:** Die Logos sind die Originalzeichen (Dateien von Wikimedia Commons, siehe
`logos/QUELLEN.md`). Laut Auftraggeber liegt die Lizenz für die Nutzung der Logos von DB, HLB und
Alstom vor. Alle Zeichen bleiben Marken ihrer Inhaber; wer das Modell weitergibt oder veröffentlicht,
braucht dafür selbst die Erlaubnis der Markeninhaber.

## Grenzen

Ohne Bauzeichnungen sind folgende Teile nach Fotos angenähert, die Maße sind geschätzt:

- Unterflur- und Dachgeräte
- Drehgestelle im Einzelnen
- Führerpult
- Innenraumdetails

Auch Folgendes ist nur aus Schrägansichten abgeleitet:

- die Tür- und Fensterlagen der RE/RB-Ausführungen
- die Fensterlagen der eintürigen HLB-Mittelwagen (±0,1 m, Foto Bad Vilbel aus 28 m Abstand)

Offen beim HLB-Vierteiler: die echte Fahrzeugnummer (im Modell angenommen: ET 160). Am Foto sitzen dort
die Fenster über den Drehgestellen etwa 0,1 m höher als im Niederflurteil; das ist nicht nachgebaut,
weil die Fotos von ET 352 und der S-Bahn Nürnberg gleich hohe Fenster zeigen.
