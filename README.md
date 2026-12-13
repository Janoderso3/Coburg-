# Feuerwehr-Simulator

Realistische deutsche Feuerwehrsimulation im Browser (Three.js). Aktueller Stand: Phase 1 bis 5 spielbar, Phase 6 teilweise.

## Inhalt

- Begehbare Feuerwache mit Fahrzeughalle (3 Stellplätze, Rolltore), Sozialtrakt mit Erd- und Obergeschoss, Treppenhaus, Technikflügel und 16 m hohem Schlauchturm
- 18 Räume: Fahrzeughalle, Aufenthaltsraum, Wachbüro, Verbindungsgang, Flur, Umkleide, Sanitär Herren und Damen, Atemschutzwerkstatt, Schlauchpflege, Schlauchturm, Werkstatt, Lager, Flur Obergeschoss, Wachleitung, Schulungsraum, Ruheraum, Kleiderkammer
- Arbeitsstationen mit echten Abläufen: Pressluftatmer prüfen, Atemluftflaschen füllen, Schläuche waschen und trocknen, Gerätewartung nach Prüffrist, Lager und Kleiderkammer nachbestellen, Ausbildung im Schulungsraum, Ruhen im Ruheraum
- Fahrzeuge LF 10, HLF 20 und MTF in der Halle: Geräteräume öffnen, Blaulicht testen, Einsteigen in das Fahrerhaus
- Fahrzeugkatalog mit zehn Typen: HLF 20, LF 10, LF 20, TLF 3000, DLK 23 (Leiter aufrichtbar), ELW 1, RW, MTF, GW-L, GW-A
- Wachenbuch mit Übersicht, Fahrzeugen, Technikstatus, Haushalt und Lageplan beider Geschosse
- Grafik: physikalischer Himmel mit Sonnenstand, Sterne und Wolken, Umgebungsspiegelung, Normal-Maps, HDR-Nachbearbeitung mit Bloom und ACES-Tonemapping (abschaltbar)
- Personal: 28 Einsatzkräfte mit Namen, Dienstgrad, Qualifikationen (Atemschutz, Maschinist, C-Führerschein, Truppführer, Gruppenführer), Verfügbarkeit und Lehrgängen; zwei hauptamtliche Gerätewarte arbeiten werktags selbstständig in der Wache, mittwochs ist Übungsdienst
- Alarmierung: Gong, Durchsage, Alarmmonitor, Personal fährt zur Wache, zieht sich um und besetzt die Fahrzeuge, Tore öffnen, Ausrücken mit Sondersignal, Statusmeldungen (FMS), zehn Einsatzarten mit Lagemeldung und Entscheidungen, Rückfahrt, rückwärts Einparken, Nachrüsten und Einsatzbericht
- Mitfahren: in Einsatzkleidung als Einheitsführer aufsitzen und am Einsatzort selbst entscheiden
- Tag-Nacht-Wechsel, Speichern im Browser (Spielstände älterer Versionen werden übernommen), Touch-Steuerung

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
- Bei Alarm: Einsatzkleidung in der Umkleide anziehen, an der Fahrertür eines ausrückenden Fahrzeugs aufsitzen
- Touch: links ziehen zum Gehen, rechts wischen zum Umsehen, roter Knopf zum Benutzen

Hinweise für die Weiterentwicklung stehen in `AGENTS.md`, die Quellen der Fahrzeugreferenzen in `docs/REFERENZEN.md`.
