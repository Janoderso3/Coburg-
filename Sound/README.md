# Sound

Der Ton für den Crossway: Ein Prüfstand im Browser zum Anhören und Abstimmen, dazu ein Werkzeug, das aus einer
Motoraufnahme die Drehzahl herausliest. Das Spiel soll später dieselben Aufnahmen und dasselbe Verfahren nutzen.

## Ordner

| Pfad | Inhalt |
| --- | --- |
| `pruefstand/index.html` | Sound-Prüfstand: Fahrpult, Tacho, Drehzahlmesser, Anzeige, Tonband-Ansicht, Vorlage laden |
| `pruefstand/analyse.js` | Drehzahl- und Lastkurve aus einer Aufnahme (Browser, Web Worker und Node) |
| `pruefstand/ton/motor.wav` | Motor-Tonband (70 s, 24 kHz) aus drei echten Aufnahmen, siehe unten |
| `pruefstand/ton/motor.json` | Notizen dazu: Drehzahl je 20 ms (0 = nicht verwenden), Last 0–9, Teile des Bands |
| `pruefstand/ton/abrollen.wav` | Abrollen im fahrenden Bus, 16 s als nahtlose Schleife |
| `pruefstand/ton/anlassen.wav`, `abstellen.wav` | Anlassen und Abstellen, im Bus aufgenommen |
| `pruefstand/ton/druckluft.wav` | Druckluft: Freesound #504865 „air_brakes_loud_fade_out“ von rabbydaw, CC0 |
| `pruefstand/ton/c9_aufnahme.wav`, `.json` | eigene Aufnahme eines Iveco Cursor 9 mit Notizen (Quelle für das Motor-Tonband) |
| `werkzeuge/drehzahl.py` | dasselbe Verfahren wie `analyse.js` für die Kommandozeile (nur numpy) |
| `werkzeuge/band_bauen.py`, `motor_plan.json` | setzt das Motor-Tonband zusammen (nur numpy) |
| `werkzeuge/geraeusche_bauen.py` | schneidet Abrollen, Anlassen und Abstellen zu (nur numpy) |

Der Prüfstand erzeugt die übrigen Geräusche selbst: Verdichter, Türwarnton, Blinkrelais, Haltewunsch, Retarder,
Wind, Hupe und Fahrscheindrucker. Den Anlasser erzeugt er nur, solange die Aufnahme noch lädt.

## Aufnahmen

Alle fremden Aufnahmen stehen unter CC0 (gemeinfrei) und stammen von Freesound. Verwendet wurde jeweils die
Vorschau-MP3, mit ffmpeg zu 32 kHz mono gewandelt.

| Verwendung | Freesound | Titel | Von |
| --- | --- | --- | --- |
| Motor: Leerlauf, Hochdrehen | – | eigene Aufnahme eines Iveco Cursor 9 | – |
| Motor: Anfahren mit Wandler, Überbrückung und zwei Schaltungen | #831721 | Diesel bus pulling away | pnwheeler |
| Motor: Leerlauf | #453415 | bus coach ext diesel truck engine idle throaty | kyles |
| Abrollen | #264409 | bus_interior_highway | ivolipa |
| Anlassen | #379386 | bus_engine_start_inside | 13FPanska_Sychra_Petr |
| Abstellen | #379389 | bus_engine_shutdown_inside | 13FPanska_Sychra_Petr |
| Druckluft | #504865 | air_brakes_loud_fade_out | rabbydaw |

Durchgehört und verworfen wurden unter anderem:
- #875299: Die Drehzahl war nicht sicher zu lesen.
- #263111 und #691635: verrauscht, das Anfahren zu leise oder zu kurz.
- #803256: Brummen mit 50 Hz.
- #721009 und #733370: klingen künstlich.
- Mehrere Türaufnahmen: mit Piepen oder Stimmen.

Aufnahmen mit Einschränkungen (NC, Sampling+) wurden nicht genommen.

## So klingt der Motor

Die Aufnahme läuft wie ein Tonband. Jede Stelle ist mit ihrer Drehzahl notiert. Der Prüfstand spielt die
Stelle genau so schnell ab, dass sie zur gefahrenen Drehzahl passt. Weicht die Drehzahl zu weit ab oder endet
der Abschnitt, blendet er in 0,12 s auf eine passende Stelle über, im Takt der Zündungen.

Bei der Wahl der Stelle zählt Folgendes:
- **Last:** Unter Zug spielt er Stellen, an denen der Motor in der Aufnahme gezogen hat, im Schub die ruhigen.
- **Steigung:** Steigt die Drehzahl gerade, nimmt er Stellen, die ähnlich schnell steigen.
- **Gleiche Aufnahme:** Er bleibt lieber in derselben Aufnahme, damit der Klang nicht wechselt.
- **Laufzeit:** Er bevorzugt Stellen, die lange passen.

Fehlt Material für den Schub, spielt er eine Stelle unter Zug, gedämpft und etwas leiser.
Über 1860/min, der höchsten Drehzahl in den Aufnahmen, stimmt er die obersten Stellen höher.

**Motor-Tonband zusammensetzen** (`werkzeuge/band_bauen.py`, Plan in `werkzeuge/motor_plan.json`):
- **Teile:** die eigene Cursor-9-Aufnahme, das Anfahren (#831721, 0–10 s) und der Leerlauf (#453415).
- **Pegel:** Im Anfahren fährt der Bus am Mikrofon vorbei. Sein Pegel wird deshalb auf ein festes Gesetz aus Drehzahl und Last gebracht (+16 dB je Verzehnfachung der Drehzahl, +5 dB unter Last).
- **Klang:** Alle Teile werden zur Hälfte auf ihr gemeinsames Klangmittel gezogen, höchstens 8 dB leiser oder 4 dB lauter je Terz.
- **Gedehnte Abschnitte:** Das Anfahren dreht im 1. Gang mit rund 500/min je Sekunde hoch, das Fahrmodell in den höheren Gängen mit 100 bis 300. Die drei Abschnitte unter Last liegen deshalb zusätzlich gedehnt im Band (×3, ×3, ×2,5), bei gleichem Klang und gleicher Tonhöhe (WSOLA, Fenster 40 ms).

Am Fahrerplatz klingt der Motor dumpf (Tiefpass 950 Hz) mit Dröhnen im Bass (+5 dB unter 160 Hz). Das
Abrollen wird mit dem Tempo lauter, heller und schneller.

Beim Anlassen läuft die Aufnahme. Das Tonband setzt nach dem Anspringen ein, bei 760/min, und pendelt sich in
etwa einer Sekunde auf den Leerlauf ein.

## Prüfungen

- **Mitschnitt einer Testfahrt** mit dem Motor-Tonband (Anlassen, Vollgas bis in den 5. Gang mit bis zu 2180/min, Schub, Bremsen, Abstellen):
  - Die Drehzahl, die `drehzahl.py` aus dem Ton liest, weicht im Median 0,9 % von der gefahrenen ab, an 90 % der Stellen höchstens 9 %. Mehr gibt es nur beim Schalten.
  - Überblendungen: 40 in 34 s Motorlauf, beim Vollgas 1,4 je Sekunde. Mit dem ersten Band ohne gedehnte Abschnitte waren es 100.
  - Dasselbe Profil in der Welt (`motorton.js`), von außen und vom Fahrerplatz: Median 0,8 und 0,9 %.

- **Analyse gegen die Hand-Notizen** der Cursor-9-Aufnahme:
  - Drehzahl: 0,8 % Abweichung im Median, 90 % der Stellen höchstens 1,9 %, eine Stelle über 8 %.
  - Last: 96 % gleich.
  - Python und Browser liefern dasselbe.
  - Eine Testdatei mit 44,1 kHz, Stereo, Rauschen und 1 s Vorlauf ergibt dieselben Werte. Die Schnittstelle in der Aufnahme wird erkannt.
- **Mitschnitt einer Testfahrt** im Prüfstand: Anlassen, Leerlauf, Anfahren bis zum 5. Gang, Bremsen, Tür.
  - Die Drehzahl, die das Analysewerkzeug aus dem Ton liest, folgt der gefahrenen.
  - Abweichung: 0,9 % im Median bei 20 ms Versatz.
  - Größere Abweichungen gibt es nur kurz beim Schalten.

## Neu bauen

Die fremden Aufnahmen liegen nicht im Repository. Ihre Vorschau-MP3 kommen von `https://freesound.org/s/<Nummer>/`
(Knopf „Download“ braucht ein Konto, die Vorschau nicht). Jede wird gewandelt und ausgewertet:

```
ffmpeg -i 831721.mp3 -ac 1 -ar 32000 -sample_fmt s16 quellen/831721.wav
python Sound/werkzeuge/drehzahl.py quellen/831721.wav quellen/831721.json --max 2600   # ebenso 453415
cp Sound/pruefstand/ton/c9_aufnahme.* quellen/
python Sound/werkzeuge/band_bauen.py Sound/werkzeuge/motor_plan.json quellen Sound/pruefstand/ton/motor.wav Sound/pruefstand/ton/motor.json
python Sound/werkzeuge/geraeusche_bauen.py quellen Sound/pruefstand/ton      # 264409, 379386, 379389
```

## Eine eigene Vorlage verwenden

YouTube lässt sich hier weder abspielen noch auslesen, und der Ton wird nicht von dort heruntergeladen.
Für ein eigenes Video gibt es zwei Wege:

1. Im Prüfstand unter „Deine Vorlage laden“ die Video- oder Tondatei auswählen (auf dem iPad aus Fotos oder Dateien).
   Der Prüfstand sucht die Drehzahl heraus. „Als Motor verwenden“ schaltet den Motor auf die Vorlage um.
   „Notizen kopieren“ gibt die Notizen als JSON aus.
2. Die Datei als `Sound/vorlage.wav` ins Repository legen und auswerten:

   ```
   python Sound/werkzeuge/drehzahl.py Sound/vorlage.wav Sound/vorlage.json
   ```

Am besten eignen sich Stellen ohne Musik und Sprache: Leerlauf, Anfahren mit Hochschalten und Ausrollen.

## Annahmen im Fahrzeugmodell

Die folgenden Werte sind Annahmen für einen Stadtbus dieser Klasse, keine Iveco-Daten:

- Getriebeübersetzungen wie ZF EcoLife 6AP: 3,36 / 1,91 / 1,42 / 1,00 / 0,72 / 0,62.
- Achse 6,2; Radhalbmesser 0,476 m; Masse 12,8 t.
- Leerlauf 560 U/min.
- Schaltpunkte: hochschalten bei 1150–1630 U/min, je nach Gas.
- Wandler im 1. Gang.
- Druckluft-Verdichter schaltet bei 8,6 bar ein und bei 10,0 bar ab.
