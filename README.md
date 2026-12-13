# Feuerwehr-Simulator

Realistische deutsche Feuerwehrsimulation im Browser (Three.js). Aktueller Stand: Phase 2.

## Inhalt

- Begehbare Feuerwache mit Fahrzeughalle (3 Stellplätze, Rolltore), Sozialtrakt mit Erd- und Obergeschoss, Treppenhaus, Technikflügel und 16 m hohem Schlauchturm
- 18 Räume: Fahrzeughalle, Aufenthaltsraum, Wachbüro, Verbindungsgang, Flur, Umkleide, Sanitär Herren und Damen, Atemschutzwerkstatt, Schlauchpflege, Schlauchturm, Werkstatt, Lager, Flur Obergeschoss, Wachleitung, Schulungsraum, Ruheraum, Kleiderkammer
- Arbeitsstationen mit echten Abläufen: Pressluftatmer prüfen, Atemluftflaschen füllen, Schläuche waschen und trocknen, Gerätewartung nach Prüffrist, Lager und Kleiderkammer nachbestellen, Ausbildung im Schulungsraum, Ruhen im Ruheraum
- Fahrzeuge LF 10, HLF 20 und MTF in der Halle: Geräteräume öffnen, Blaulicht testen, Einsteigen in das Fahrerhaus
- Fahrzeugkatalog mit zehn Typen: HLF 20, LF 10, LF 20, TLF 3000, DLK 23 (Leiter aufrichtbar), ELW 1, RW, MTF, GW-L, GW-A
- Wachenbuch mit Übersicht, Fahrzeugen, Technikstatus, Haushalt und Lageplan beider Geschosse
- Tag-Nacht-Wechsel, Speichern im Browser (Spielstände aus Phase 1 werden übernommen), Touch-Steuerung

## Starten

```
npm start
```

Dann http://localhost:5173 öffnen. Ohne Node: `index.html` direkt im Browser öffnen. Three.js liegt lokal in `vendor/`, eine Internetverbindung ist nur für die Schriftarten nötig.

## Steuerung

- Gehen: W A S D, Laufen: Umschalt, Umsehen: ins Bild klicken und Maus bewegen
- Benutzen: E, Wachenbuch: Tab oder B, Pause: Esc
- Türen öffnen sich beim Annähern, das Obergeschoss erreichst du über die Treppe im Flur
- Im Fahrzeug: E zum Aussteigen
- Touch: links ziehen zum Gehen, rechts wischen zum Umsehen, roter Knopf zum Benutzen

Hinweise für die Weiterentwicklung stehen in `AGENTS.md`, die Quellen der Fahrzeugreferenzen in `docs/REFERENZEN.md`.
