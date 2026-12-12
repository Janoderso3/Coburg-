# Sound

Der Ton für den Crossway: Ein Prüfstand im Browser zum Anhören und Abstimmen, dazu ein Werkzeug, das aus einer
Motoraufnahme die Drehzahl herausliest. Das Spiel soll später dieselben Aufnahmen und dasselbe Verfahren nutzen.

## Ordner

| Pfad | Inhalt |
| --- | --- |
| `pruefstand/index.html` | Sound-Prüfstand: Fahrpult, Tacho, Drehzahlmesser, Anzeige, Tonband-Ansicht, Vorlage laden |
| `pruefstand/analyse.js` | Drehzahl- und Lastkurve aus einer Aufnahme (Browser, Web Worker und Node) |
| `pruefstand/ton/c9_aufnahme.wav` | Motor: eigene Aufnahme eines Iveco Cursor 9 (aus der Bau-Sandbox übernommen) |
| `pruefstand/ton/c9_aufnahme.json` | Notizen dazu: Drehzahl je 20 ms (0 = nicht verwenden), Last 0–9 |
| `pruefstand/ton/druckluft.wav` | Druckluft: Freesound #504865 „air_brakes_loud_fade_out“ von rabbydaw, CC0 |
| `werkzeuge/drehzahl.py` | dasselbe Verfahren wie `analyse.js` für die Kommandozeile (nur numpy) |

Alle übrigen Geräusche erzeugt der Prüfstand selbst: Verdichter, Türwarnton, Blinkrelais, Haltewunsch, Retarder,
Abrollen und Wind, Hupe, Anlasser und Fahrscheindrucker.

## So klingt der Motor

Die Aufnahme läuft wie ein Tonband. Jede Stelle ist mit ihrer Drehzahl notiert. Der Prüfstand spielt die
Stelle genau so schnell ab, dass sie zur gefahrenen Drehzahl passt. Weicht die Drehzahl zu weit ab oder endet
der Abschnitt, blendet er in 0,12 s auf eine passende Stelle über, im Takt der Zündungen. Dabei zählt auch die
Last: Unter Zug spielt er Stellen, an denen der Motor in der Aufnahme gezogen hat, im Schub die ruhigen.

## Prüfungen

- **Analyse gegen die Hand-Notizen** der Cursor-9-Aufnahme:
  - Drehzahl: 0,8 % Abweichung im Median, 90 % der Stellen höchstens 1,9 %, eine Stelle über 8 %.
  - Last: 96 % gleich.
  - Python und Browser liefern dasselbe.
  - Eine Testdatei mit 44,1 kHz, Stereo, Rauschen und 1 s Vorlauf ergibt dieselben Werte. Die Schnittstelle in der Aufnahme wird erkannt.
- **Mitschnitt einer Testfahrt** im Prüfstand: Anlassen, Leerlauf, Anfahren bis zum 5. Gang, Bremsen, Tür.
  - Die Drehzahl, die das Analysewerkzeug aus dem Ton liest, folgt der gefahrenen.
  - Abweichung: 0,9 % im Median bei 20 ms Versatz.
  - Größere Abweichungen gibt es nur kurz beim Schalten.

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
