# Lizenzierte Fahrzeugmodelle

Hier liegen lizenzierte Fahrzeugmodelle (GLB oder glTF). Die Lizenz für jede Datei muss beim Projektinhaber liegen. Ohne Eintrag verwendet das Spiel das prozedurale Typmodell aus `src/vehicles.js`.

## Einbinden

1. Datei in diesen Ordner kopieren, zum Beispiel `hlf20.glb`.
2. In `modelle.json` eintragen:

```json
{
  "modelle": [
    {
      "typ": "hlf20",
      "datei": "hlf20.glb",
      "lizenz": "Quelle und Lizenz, z. B. Kaufmodell von …, Lizenz Nr. …",
      "laenge": 8.4,
      "drehungGrad": 0,
      "versatz": [0, 0, 0],
      "innenraum": "prozedural"
    }
  ]
}
```

- `typ`: Typ-ID aus `src/vehicles.js` (`hlf20`, `lf10`, `lf20`, `tlf3000`, `dlk23`, `elw1`, `rw`, `mtf`, `gwl`, `gwa`)
- `laenge`: Fahrzeuglänge in Metern; das Modell wird darauf skaliert (ohne Angabe die Länge des Typs). Alternativ `massstab` als fester Faktor.
- `drehungGrad`: Drehung um die Hochachse, bis die Fahrzeugfront nach +z zeigt
- `innenraum`: `prozedural` behält Sitze und Armaturen des Typmodells für die Fahrerhausansicht, `modell` nutzt nur das Modell

Das Spiel muss dafür über einen Webserver laufen (`npm start`); beim direkten Öffnen von `index.html` lädt der Browser keine Modelldateien.

## Bewegliche Teile

Benannte Knoten im Modell werden automatisch angebunden:

| Knotenname beginnt mit | Verhalten |
| --- | --- |
| `Tuer` oder `Door` | Tür, dreht um die Hochachse; Ursprung des Knotens am Scharnier |
| `Rollladen` oder `Shutter` | Rollladen, wird nach oben eingerollt; Ursprung an der Oberkante |
| `Rad` oder `Wheel` | Rad, dreht sich beim Fahren |

Knoten oder Materialien mit `Blaulicht`, `Kennleuchte` oder `Frontblitzer` im Namen blinken im Wechsel, `Scheinwerfer` und `Rueckleuchte` leuchten mit. Bei der Drehleiter bleiben Leiterpark, Drehkranz und Abstützungen des Typmodells erhalten, damit Aufrichten und Ausfahren weiter funktionieren.

## Quellen und Lizenzen

Bitte für jede Datei hier ergänzen: Dateiname, Quelle, Lizenz, Datum.
