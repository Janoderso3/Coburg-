# Feuerwehr-Simulator

Realistische deutsche Feuerwehrsimulation im Browser (Three.js). Aktueller Stand: Phase 1 bis 6 spielbar, Phase 9 teilweise.

## Inhalt

- Begehbare Feuerwache mit Fahrzeughalle (3 Stellplätze, Rolltore), Sozialtrakt mit Erd- und Obergeschoss, Treppenhaus, Technikflügel und 16 m hohem Schlauchturm
- 18 Räume: Fahrzeughalle, Aufenthaltsraum, Wachbüro, Verbindungsgang, Flur, Umkleide, Sanitär Herren und Damen, Atemschutzwerkstatt, Schlauchpflege, Schlauchturm, Werkstatt, Lager, Flur Obergeschoss, Wachleitung, Schulungsraum, Ruheraum, Kleiderkammer
- Arbeitsstationen mit echten Abläufen: Pressluftatmer prüfen, Atemluftflaschen füllen, Schläuche waschen und trocknen, Gerätewartung nach Prüffrist, Lager und Kleiderkammer nachbestellen, Ausbildung im Schulungsraum, Ruhen im Ruheraum
- Fahrzeuge LF 10, HLF 20 und MTF in der Halle: Geräteräume öffnen, Blaulicht testen, Einsteigen in das Fahrerhaus
- Fahrzeugkatalog mit elf Typen: HLF 20, LF 10, LF 20, MLF, TLF 3000, DLK 23 (Leiter aufrichtbar), ELW 1, RW, MTF, GW-L, GW-A; Fahrerhaus nach Referenzfotos (Frontgrill, Frontblitzer, Scheinwerfer, Spiegel, Fahrgestell) mit Ortswappen an den Türen
- Lizenzierte Fahrzeugmodelle (GLB/glTF) lassen sich über `assets/vehicles/modelle.json` einbinden und ersetzen dann das prozedurale Modell (siehe `assets/vehicles/README.md`)
- Wachenbuch mit Übersicht, Fahrzeugen, Technikstatus, Haushalt und Lageplan beider Geschosse
- Grafik: physikalischer Himmel mit Sonnenstand, Sterne und Wolken, Umgebungsspiegelung, Normal-Maps, HDR-Nachbearbeitung mit Bloom und ACES-Tonemapping (abschaltbar)
- Personal: 28 Einsatzkräfte mit Namen, Dienstgrad, Qualifikationen (Atemschutz, Maschinist, C-Führerschein, Truppführer, Gruppenführer), Verfügbarkeit und Lehrgängen; zwei hauptamtliche Gerätewarte arbeiten werktags selbstständig in der Wache, mittwochs ist Übungsdienst
- Alarmierung: Gong, Durchsage, Alarmmonitor, Personal fährt zur Wache, zieht sich um und besetzt die Fahrzeuge, Tore öffnen, Ausrücken mit Sondersignal, Statusmeldungen (FMS), zehn Einsatzarten mit Lagemeldung und Entscheidungen, Rückfahrt, rückwärts Einparken, Nachrüsten und Einsatzbericht
- Mitfahren: in Einsatzkleidung als Einheitsführer aufsitzen und am Einsatzort selbst entscheiden
- Nachbarwachen: Stützpunktfeuerwehr Mühlhausen (DLK 23, RW, TLF 3000, ELW 1) westlich und Ortsteilfeuerwehr Oberlinden (MLF, MTF) östlich der Hauptwache, beide mit begehbarer Fahrzeughalle, Rolltoren, Funktisch mit Statusanzeige und Parkplatz der Einsatzkräfte. Die Leitstelle alarmiert sie nach Alarm- und Ausrückeordnung mit (Drehleiter bei Wohnungsbrand, Rüstwagen bei Verkehrsunfall, Ortsteilwehr bei Einsätzen im eigenen Ort), sie übernehmen Einsätze, wenn die Hauptwache nicht ausrücken kann, und haben eigene Einsätze. Abschnitt „Wachen“ im Wachenbuch mit Status, Einsatzliste und Fahrt zu jeder Wache
- Leitstelle: Funkverkehr mit Funkton und vorgelesenen Funksprüchen (im Fahrzeug und in den Wachen), Statusmeldungen aller Fahrzeuge, Lagemeldung über Status 5 und Sprechaufforderung, Funkprotokoll. Jede Einsatzart hat eine Priorität (1 Menschenleben in Gefahr, 2 dringend, 3 nicht zeitkritisch). Während die Wache gebunden ist, gehen neue Einsätze an die Nachbarwehr oder werden zurückgestellt und danach aus der Warteschlange alarmiert. Kräfte lassen sich am Einsatzort oder im Reiter „Leitstelle“ nachfordern; der Einsatzleiter fordert selbst nach, wenn eine deutlich bessere Maßnahme nur so möglich ist. Fahrzeuge können abgemeldet werden (Status 6). Funkplatz im Wachbüro, Taste L
- Tag-Nacht-Wechsel, Speichern im Browser (Spielstände älterer Versionen werden übernommen), Touch-Steuerung

## Starten

```
npm start
```

Dann http://localhost:5173 öffnen. Ohne Node: `index.html` direkt im Browser öffnen. Three.js liegt lokal in `vendor/`, eine Internetverbindung ist nur für die Schriftarten nötig.

Online-Version: `npm run artifact` schreibt `dist/index.html`. Diese Fassung lädt three.js r128 und die Zusatzmodule unverändert vom npm-CDN (jsDelivr) statt aus `vendor/` und wird zusammen mit `css/`, `src/` und `assets/vehicles/modelle.json` veröffentlicht. Spielstände liegen dort im Speicher des jeweiligen Browsers.

## Steuerung

- Gehen: W A S D, Laufen: Umschalt, Umsehen: ins Bild klicken und Maus bewegen
- Benutzen: E, Wachenbuch: Tab oder B, Leitstelle und Funk: L, Pause: Esc
- Türen öffnen sich beim Annähern, das Obergeschoss erreichst du über die Treppe im Flur
- Im Fahrzeug: E zum Aussteigen
- Bei Alarm: Einsatzkleidung in der Umkleide anziehen, an der Fahrertür eines ausrückenden Fahrzeugs aufsitzen
- Touch: links ziehen zum Gehen, rechts wischen zum Umsehen, roter Knopf zum Benutzen

Hinweise für die Weiterentwicklung stehen in `AGENTS.md`, die Quellen der Fahrzeugreferenzen in `docs/REFERENZEN.md`.
