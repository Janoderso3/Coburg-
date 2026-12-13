# AGENTS.md – Feuerwehr-Simulator

Anweisungen für KI-Coding-Agenten (z. B. Codex), die an diesem Projekt arbeiten.

## Ziel

Eine umfangreiche, realistische deutsche Feuerwehrsimulation: lebendige Feuerwache, selbstständig handelndes Personal, realistische Fahrzeuge, zufällige Alarmierungen. Es ist ein richtiges, spielbares Spiel, keine Demo.

## Aktueller Stand

Phase 1 ist fertig. Spielbar sind:

- Hauptmenü, Spielstart (Neuer Dienst), Fortsetzen, Pause, Einstellungen, Steuerungshilfe, Entwicklungsstand
- Speichersystem in `localStorage` (Schlüssel `fwsim_save_v1`, Einstellungen `fwsim_set_v1`), Autosave alle 120 s und beim Schließen der Seite
- Begehbare Kleinstadt-Feuerwache: Fahrzeughalle (3 Stellplätze, Rolltore mit Taster), Aufenthaltsraum, Büro mit live gezeichnetem Alarmmonitor, Umkleide, Sanitärbereich, Flur, Schlauchturm
- Fahrzeuge HLF 20, LF 10, MTF als prozedurale Modelle mit öffnenden Geräteräumen und Blaulicht-Test
- Tag-Nacht-Wechsel, Umgebung (Straße, Häuser, Bäume, Laternen, Parkplatz)
- Wachenbuch: Übersicht, Fahrzeuge, Haushalt (tägliche Kosten um Mitternacht), Räume
- Steuerung: Tastatur und Maus (Pointer Lock mit Fallback „Maus gedrückt halten“) sowie Touch (Joystick, Wischen, Knöpfe)

## Projektstruktur

```
index.html     Markup aller Bildschirme (Menü, Dialoge, HUD, Touch)
css/style.css  Gesamtes Styling
src/main.js    Gesamte Spiellogik (Three.js r128 über CDN, globales THREE)
```

`src/main.js` ist in Abschnitte gegliedert (Kommentare `/* ---------- … ---------- */`):
Einstellungen, Renderer, Texturen, Materialien, Bauhilfen, Spielzustand, Gelände, Feuerwache, Einrichtung, Fahrzeuge, Umgebung, Alarmmonitor, UI-Steuerung, Speichern, Eingabe, Spieler, Welt-Update, Hauptschleife.

Zum Debuggen gibt es `window.__fw` mit `P` (Spieler), `G()` (Spielzustand), `V` (Fahrzeuge), `doors`, `act()` und `state()`.

## Starten

```
npm start
```

Das startet einen statischen Server auf http://localhost:5173. Alternativ öffnest du `index.html` direkt im Browser.

## Empfohlene erste Aufgabe

`src/main.js` in ES-Module aufteilen (`world/`, `vehicles/`, `ui/`, `systems/save.js`, `systems/input.js`, `player.js`) und Three.js über npm statt CDN einbinden (Vite). Dabei darf sich das Verhalten nicht ändern. Spielstände müssen weiter laden.

## Entwicklungsplan

1. Grundspiel, Spielmenü und erste Feuerwache – **fertig**
2. Begehbare Wache: eigene Räume für Werkstatt, Schlauchpflege, Atemschutzwerkstatt, Lager; Obergeschoss
3. Fahrzeuge, Stellplätze, Garagentore mit Alarmautomatik; lizenzierte Fahrzeugmodelle (GLB/glTF) per GLTFLoader statt der prozeduralen Modelle
4. Feuerwehrpersonal mit Namen, Qualifikationen, KI-Bewegung in der Wache (Sitzen, Stehen, Interagieren)
5. Alarmierung: Gong, Durchsage, Alarmmonitor, Personal läuft zu den Fahrzeugen, Tore öffnen, Ausrücken
6. Leitstelle, Funk, Statusmeldungen (FMS), Einsatzstichwörter, Prioritäten
7. Fahrzeugsteuerung (Physik, Cockpit, Sondersignal), Einsatzmechaniken
8. Wirtschaft, Personalverwaltung, Fuhrpark (kaufen, verkaufen, warten)
9. Weitere Wachen, Städte, Einsatzarten
10. Optimierung, Fehlerbehebung, Qualitätskontrolle

## Regeln

- Schritt für Schritt arbeiten, nach jeder Phase erklären, was umgesetzt wurde und was als Nächstes kommt.
- Keine Funktion vortäuschen. Jede Schaltfläche muss funktionieren, keine leeren Menüs.
- Keine Platzhalter als endgültige Inhalte, keine Emoji-Oberfläche.
- Bestehende Funktionen dürfen bei Updates nicht kaputtgehen. Bestehende Spielstände migrieren statt verwerfen (Feld `v` im Spielstand).
- Die Benutzeroberfläche ist professionell und deutsch.
- Echte Fahrzeuge nur mit lizenzierten Modellen und Logos darstellen. Die Lizenzen liegen beim Projektinhaber; Modelldateien kommen nach `assets/vehicles/`.
- Performance auf Mobilgeräten regelmäßig prüfen (Qualitätsstufe „Mittel“, Ziel 30+ FPS).
- Code sauber strukturieren, Funktionen klein halten.
