# AGENTS.md – Feuerwehr-Simulator

Anweisungen für KI-Coding-Agenten (z. B. Codex), die an diesem Projekt arbeiten.

## Ziel

Eine umfangreiche, realistische deutsche Feuerwehrsimulation: lebendige Feuerwache, selbstständig handelndes Personal, realistische Fahrzeuge, zufällige Alarmierungen. Es ist ein richtiges, spielbares Spiel, keine Demo.

## Aktueller Stand

Phase 1 und Phase 2 sind fertig. Spielbar sind:

- Hauptmenü, Neuer Dienst, Fortsetzen, Pause, Einstellungen, Steuerungshilfe, Entwicklungsstand, Fahrzeugkatalog
- Speichersystem in `localStorage` (Schlüssel `fwsim_save_v1`, Einstellungen `fwsim_set_v1`), Autosave alle 120 s und beim Schließen der Seite. Spielstandformat `v: 2`; Spielstände `v: 1` aus Phase 1 werden in `migrate()` (src/game.js) übernommen, nur die Position wird zurückgesetzt.
- Feuerwache mit drei Gebäudeteilen:
  - Fahrzeughalle x −6…18, z −14…6, Höhe 6,5 m, Rolltore bei z = 6 (Stellplätze `FW.BAYX = [−2, 6, 14]`)
  - Sozialtrakt x −22…−6 mit Erdgeschoss (Aufenthaltsraum, Wachbüro, Verbindungsgang, Flur, Umkleide, Sanitär) und Obergeschoss auf y = 3,4 (Wachleitung, Schulungsraum, Ruheraum, Kleiderkammer), Treppe im Flur
  - Technikflügel z −22…−14 (Atemschutzwerkstatt, Schlauchpflege, Werkstatt, Lager) und Schlauchturm (16 m)
- Arbeitsstationen mit Zustand in `G.tech`, `G.dev`, `G.inv`, `G.train`: Prüfstand, Kompressor (füllt mit der Spielzeit), Schlauchwaschanlage mit Druckprüfung, Schlauchturm (Trocknung), Gerätewartung nach Prüffristen, Lager und Kleiderkammer mit Nachbestellung, Ausbildung, Ruheraum, Dienstplan mit offenen Aufgaben
- Fahrzeuge als prozedurale Typmodelle nach Norm (ohne Herstellerlogos) in `src/vehicles.js`: HLF 20, LF 10, LF 20, TLF 3000, DLK 23, ELW 1, RW, MTF, GW-L, GW-A. Mit Geräteräumen (Rollläden, Beladung), öffnenden Türen, Fahrerhaus-Innenraum mit Atemschutzsitzen, Blaulicht mit Frontblitzern, Konturmarkierung, Kennzeichen und Funkrufname. DLK mit Abstützung, Drehen, Aufrichten und Ausfahren.
- In der Halle stehen LF 10, HLF 20 und MTF; Einsteigen an der Fahrertür, Geräteräume und Fahrzeugdaten an den Fahrzeugen
- Tag-Nacht-Wechsel mit Lichtpool (wenige echte Punktlichter wandern zu den nächsten Leuchten), Straßenlaternen nachts
- Steuerung: Tastatur und Maus (Pointer Lock mit Fallback) sowie Touch

## Projektstruktur

```
index.html          Markup aller Bildschirme (Menü, Dialoge, HUD, Touch, Fahrzeugkatalog)
css/style.css       Gesamtes Styling
vendor/three.min.js Three.js r128 (lokal, MIT-Lizenz in vendor/three-LICENSE.txt), globales THREE
src/core.js         Namensraum window.FW, Einstellungen, Renderer, Texturen, Materialien, Bauhilfen,
                    Kollision mit Stockwerken (floorAt, collideXZ), Lichtpool, Geometrie-Zusammenführung
src/world.js        Gelände, Straße, Vorplatz, Häuser, Bäume, Laternen, Parkplatz, Fahnen, Außenstrahler
src/station.js      Feuerwache: Räume (FW.ROOMS), Wände, Türen, Treppe, Einrichtung, Arbeitsstationen
src/vehicles.js     Fahrzeugbaukasten FW.VEH: TYPES (Daten), build(id), update(v), setDoor(v)
src/game.js         Spielzustand, Fuhrpark, Arbeitsabläufe, Oberfläche, Wachenbuch, Katalog,
                    Speichern und Migration, Eingabe, Spieler, Tag und Nacht, Hauptschleife
assets/vehicles/    Ablage für lizenzierte Fahrzeugmodelle (GLB/glTF) ab Phase 3
docs/REFERENZEN.md  Bild- und Datenquellen der Fahrzeugreferenzen
```

Die Skripte werden in dieser Reihenfolge geladen: core, world, station, vehicles, game. Sie teilen sich `window.FW`; Funktionen aus game.js (zum Beispiel `FW.G`, `FW.toast`, `FW.openBook`) werden in station.js erst bei der Benutzung aufgerufen.

Konventionen:

- `bx(w,h,d,material,x,y,z,{col,walk,p,cs,uv})` baut Quader; `col:true` erzeugt eine Kollisionsbox, `walk:true` eine begehbare Oberseite (Stufen, Geschossdecke)
- Interaktionen: `FW.acts.push({x,z,y,r,label(),run()})`; `y` ist die Ebene (0 oder 3,4)
- Bewegliche Objekte bekommen `userData.dyn = true`, alles andere wird beim Start je Material zusammengeführt (`FW.mergeInto`)
- Fahrzeug-Achsen: +z ist vorne, +x ist die Fahrerseite, y = 0 ist der Boden

Zum Debuggen gibt es `window.__fw` mit `P` (Spieler), `G()` (Spielzustand), `V` (Fahrzeuge), `gates`, `act()`, `state()`, `openCat()`, `catShow(i)`, `save()`, `snap()`, `applySnap()`, `findAct()`.

## Starten

```
npm start
```

Das startet einen statischen Server auf http://localhost:5173. Alternativ öffnest du `index.html` direkt im Browser.

## Empfohlene nächste Aufgabe (Phase 3)

Lizenzierte Fahrzeugmodelle (GLB/glTF aus `assets/vehicles/`) per GLTFLoader laden und den Typmodellen aus `src/vehicles.js` zuordnen; die prozeduralen Modelle bleiben als Rückfall, wenn keine Datei vorhanden ist. Danach Alarmautomatik für Tore und Stellplätze. Spielstände müssen weiter laden (Feld `v`).

## Entwicklungsplan

1. Grundspiel, Spielmenü und erste Feuerwache – **fertig**
2. Begehbare Wache: eigene Räume für Werkstatt, Schlauchpflege, Atemschutzwerkstatt, Lager; Obergeschoss – **fertig**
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
