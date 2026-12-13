# AGENTS.md – Feuerwehr-Simulator

Anweisungen für KI-Coding-Agenten (z. B. Codex), die an diesem Projekt arbeiten.

## Ziel

Eine umfangreiche, realistische deutsche Feuerwehrsimulation: lebendige Feuerwache, selbstständig handelndes Personal, realistische Fahrzeuge, zufällige Alarmierungen. Es ist ein richtiges, spielbares Spiel, keine Demo.

## Aktueller Stand

Phase 1 bis 6 sind fertig, Phase 9 teilweise. Spielbar sind:

- Hauptmenü, Neuer Dienst, Fortsetzen, Pause, Einstellungen, Steuerungshilfe, Entwicklungsstand, Fahrzeugkatalog
- Speichersystem in `localStorage` (Schlüssel `fwsim_save_v1`, Einstellungen `fwsim_set_v1`), Autosave alle 120 s und beim Schließen der Seite. Spielstandformat `v: 3` (`SAVE_V` in src/game.js); ältere Spielstände werden in `migrate()` übernommen. Module hängen eigene Felder über die Ereignisse `snap` und `load` an (z. B. `s.crew`, `s.al`).
- Feuerwache mit drei Gebäudeteilen:
  - Fahrzeughalle x −6…18, z −14…6, Höhe 6,5 m, Rolltore bei z = 6 (Stellplätze `FW.BAYX = [−2, 6, 14]`)
  - Sozialtrakt x −22…−6 mit Erdgeschoss (Aufenthaltsraum, Wachbüro, Verbindungsgang, Flur, Umkleide, Sanitär) und Obergeschoss auf y = 3,4 (Wachleitung, Schulungsraum, Ruheraum, Kleiderkammer), Treppe im Flur
  - Technikflügel z −22…−14 (Atemschutzwerkstatt, Schlauchpflege, Werkstatt, Lager) und Schlauchturm (16 m)
- Arbeitsstationen mit Zustand in `G.tech`, `G.dev`, `G.inv`, `G.train`: Prüfstand, Kompressor (füllt mit der Spielzeit), Schlauchwaschanlage mit Druckprüfung, Schlauchturm (Trocknung), Gerätewartung nach Prüffristen, Lager und Kleiderkammer mit Nachbestellung, Ausbildung, Ruheraum, Dienstplan mit offenen Aufgaben
- Fahrzeuge als prozedurale Typmodelle nach Norm (ohne Herstellerlogos) in `src/vehicles.js`: HLF 20, LF 10, LF 20, MLF, TLF 3000, DLK 23, ELW 1, RW, MTF, GW-L, GW-A. Fahrerhausfront nach Referenzfotos (`cabFront`, `mirror`, `chassis`), Türwappen je Ort (`build(id,{ort,call,plate})`). Mit Geräteräumen (Rollläden, Beladung), öffnenden Türen, Fahrerhaus-Innenraum mit Atemschutzsitzen, Blaulicht mit Frontblitzern, Konturmarkierung, Kennzeichen und Funkrufname. DLK mit Abstützung, Drehen, Aufrichten und Ausfahren.
- In der Halle stehen LF 10, HLF 20 und MTF; Einsteigen an der Fahrertür, Geräteräume und Fahrzeugdaten an den Fahrzeugen
- Tag-Nacht-Wechsel mit Lichtpool (wenige echte Punktlichter wandern zu den nächsten Leuchten), Straßenlaternen nachts
- Steuerung: Tastatur und Maus (Pointer Lock mit Fallback) sowie Touch
- Grafik (`src/gfx.js`): Sky-Shader mit Nachtabdunklung, Sterne, Wolken, Umgebungs-Cubemap (PMREM), Normal-Maps aus Canvas-Texturen, HDR-Composer (WebGL2 mit `EXT_color_buffer_float`) mit Bloom und ACES im Abschlusspass; ohne Nachbearbeitung ACES direkt in den Materialien
- Figuren (`src/people.js`): instanzierte, gelenkige Menschen (max. 40) in Dienst- oder Einsatzkleidung, Animationen walk, run, sit, work, idle
- Personal (`src/crew.js`): Mannschaft in `G.crew` (Namen, Dienstgrad, Qualifikationen, Verfügbarkeit, Lehrgänge), Wegenetz mit Dijkstra, Gerätewarte mit Aufgabenwahl, Übungsdienst mittwochs 18:30, Abschnitt „Personal“ im Wachenbuch
- Alarmierung (`src/alarm.js`): Zufallsalarme je Spielminute, Einsatzarten `IT`, Alarmmonitor, Gong und Sprachdurchsage (WebAudio, speechSynthesis), Ausrücken, Fahrt über Splines, FMS-Status, KI-Entscheidung oder Spielerentscheidung beim Mitfahren, Rückkehr, Nachrüsten, Abrechnung und Einsatzbericht (`G.al`). Fahrwege und Fahrlogik stehen anderen Modulen über `FW.alarmPaths` zur Verfügung.
- Nachbarwachen (`src/wachen.js`): Stützpunktfeuerwehr Mühlhausen bei x = −170 und Ortsteilfeuerwehr Oberlinden bei x = 150 (`FW.SITES` in world.js, dort bleiben Bordstein und Bäume frei). Begehbare Hallen mit Rolltoren, Funktisch mit Statusanzeige, Fahrzeuge mit eigenem Zustand (`v.nb`, `v.ph` home/turnout/out/away/in/rev). Mitalarmierung nach `AAO`, Übernahme (`nbTakeover`), eigene Einsätze, Zustand in `G.nb` (Einsatzliste, nächster Einsatz, Fahrzeuge unterwegs), Abschnitt „Wachen“ im Wachenbuch mit Fahrt zur Wache. Schnittstelle `FW.nb`: `free()`, `request(v,A)`, `eta(v,dist)`, `etaOf(v)`, `take(t,pl,txt)`, `crewFor(v)`
- Leitstelle (`src/leitstelle.js`): `FW.funk(from,text,{k,hud,mute})` und `FW.funkV(v,text)` schreiben ins Funkprotokoll (`G.ls.log`), zeigen die Zeilen im Spielbild (`#funk`), spielen Funkton und lesen vor (Einstellung `funk`). Statusänderungen aller Fahrzeuge werden automatisch als FMS-Meldung eingetragen. Prioritäten `PRIO` in alarm.js, Paralleleinsätze während eines Alarms (`G.ls.par`, Zeitpunkt `G.ls.next`), Warteschlange für Priorität 3 (`G.ls.q`, Start über `FW.alarm.startQ(t,pre)`), Nachforderung (`FW.alarm.nach(u)`, im Entscheidungsdialog und durch den KI-Einsatzleiter mit `A.hold`/`A.wait`), Abmelden mit Status 6 (`v.off`, `G.ls.off`), Reiter „Leitstelle“, Funkplatz im Wachbüro, Taste L

## Projektstruktur

```
index.html          Markup aller Bildschirme (Menü, Dialoge, HUD, Touch, Fahrzeugkatalog)
css/style.css       Gesamtes Styling
vendor/three.min.js Three.js r128 (lokal, MIT-Lizenz in vendor/three-LICENSE.txt), globales THREE
vendor/three-addons.js  r128-Beispiele: EffectComposer, RenderPass, ShaderPass, UnrealBloomPass, Sky, RoundedBoxGeometry
vendor/GLTFLoader.js  r128-GLTFLoader, wird nur geladen, wenn modelle.json Einträge hat
src/core.js         Namensraum window.FW, Einstellungen, Renderer, Texturen, Materialien, Bauhilfen,
                    Kollision mit Stockwerken (floorAt, collideXZ), Lichtpool, Geometrie-Zusammenführung,
                    Ereignisse FW.on/FW.emit
src/gfx.js          Himmel, Umgebungslicht, Normal-Maps, HDR-Nachbearbeitung, FW.gfx.render
src/world.js        Gelände, Straße, Vorplatz, Häuser, Bäume, Laternen, Parkplatz, Fahnen, Außenstrahler
src/station.js      Feuerwache: Räume (FW.ROOMS), Wände, Türen, Treppe, Einrichtung, Arbeitsstationen
src/vehicles.js     Fahrzeugbaukasten FW.VEH: TYPES (Daten), build(id), update(v), setDoor(v)
src/models.js       Lader für lizenzierte GLB/glTF-Modelle (assets/vehicles/modelle.json), FW.MODELS
src/people.js       Instanzierte Figuren FW.PPL: create(look), setOutfit, animate(p,mode,dt), flush()
src/game.js         Spielzustand, Fuhrpark, Arbeitsabläufe (FW.ops), Oberfläche, Wachenbuch, Katalog,
                    Speichern und Migration, Eingabe, Spieler, Tag und Nacht, Hauptschleife step()
src/crew.js         Mannschaft, Wegenetz, Gerätewarte, Übungsdienst, Lehrgänge, Schnittstelle FW.crew
src/alarm.js        Einsatzarten, Alarmablauf, Fahrten, Ton, Alarmmonitor, Einsatzberichte, FW.alarm
src/wachen.js       Nachbarwachen Mühlhausen und Oberlinden, Mitalarmierung, FW.nb
src/leitstelle.js   Leitstelle: Funk, Statusmeldungen, Prioritäten, Paralleleinsätze, Warteschlange, Nachforderung, FW.ls
assets/vehicles/    Lizenzierte Fahrzeugmodelle (GLB/glTF) mit modelle.json und README (Format, Knotennamen)
docs/REFERENZEN.md  Bild- und Datenquellen der Fahrzeugreferenzen
```

Die Skripte werden in dieser Reihenfolge geladen: three, three-addons, core, gfx, world, station, vehicles, models, people, game, crew, alarm, wachen, leitstelle. Sie teilen sich `window.FW`; Funktionen aus game.js (zum Beispiel `FW.G`, `FW.toast`, `FW.openBook`) werden in station.js erst bei der Benutzung aufgerufen.

Konventionen:

- `bx(w,h,d,material,x,y,z,{col,walk,p,cs,uv})` baut Quader; `col:true` erzeugt eine Kollisionsbox, `walk:true` eine begehbare Oberseite (Stufen, Geschossdecke)
- Interaktionen: `FW.acts.push({x,z,y,r,label(),run()})`; `y` ist die Ebene (0 oder 3,4)
- Bewegliche Objekte bekommen `userData.dyn = true`, alles andere wird beim Start je Material zusammengeführt (`FW.mergeInto`)
- Fahrzeug-Achsen: +z ist vorne, +x ist die Fahrerseite, y = 0 ist der Boden
- Ereignisse: `FW.on(name, fn)` und `FW.emit(name, ...)`. Es gibt `fresh(G)`, `snap(s,G)`, `load(G,s)`, `reset`, `tick(dt)` (nur im Spiel), `frame(dt,now)`, `worked(min)`, `settings(S)`, `models(typ)`, `alarm(A)`, `alarmBack(A)`, `alarmEnd(A)`, `nbTakeover(t,pl)`. Neue Module hängen sich darüber ein, statt game.js zu verändern.
- Spielzeit: `TS` in game.js (Spielminuten je Sekunde), `FW.tsOverride` verlangsamt die Zeit beim Ausrücken
- Wachenbuch-Abschnitte und Übersichtszeilen lassen sich über `FW.bookTab` und `FW.ovRows` ergänzen

Zum Debuggen gibt es `window.__fw` mit `P` (Spieler), `G()` (Spielzustand), `V` (Fahrzeuge), `gates`, `act()`, `state()`, `openCat()`, `catShow(i)`, `save()`, `snap()`, `applySnap()`, `findAct()`, `sim(sekunden)` (Spiellogik ohne Rendern vorspulen) und `alarm` (z. B. `__fw.alarm.start('b3')`).

## Starten

```
npm start
```

Das startet einen statischen Server auf http://localhost:5173. Alternativ öffnest du `index.html` direkt im Browser.

Online-Version (claude.ai-Artefakt): `npm run artifact` erzeugt `dist/index.html` mit three.js vom npm-CDN (`tools/build-artifact.js`). Veröffentlicht werden `dist/index.html` als `index.html` sowie `css/`, `src/` und `assets/vehicles/modelle.json` unter ihren Pfaden; `vendor/` wird dort nicht gebraucht.

## Empfohlene nächste Aufgabe

Phase 7: Fahrzeugsteuerung (selbst fahren mit Sondersignal, Cockpit) und Einsatzstellen in 3D, an denen die Entscheidungen aus dem Einsatzdialog sichtbar umgesetzt werden. Spielstände müssen weiter laden (Feld `v`).

## Entwicklungsplan

1. Grundspiel, Spielmenü und erste Feuerwache – **fertig**
2. Begehbare Wache: eigene Räume für Werkstatt, Schlauchpflege, Atemschutzwerkstatt, Lager; Obergeschoss – **fertig**
3. Fahrzeuge, Stellplätze, Garagentore mit Alarmautomatik; lizenzierte Fahrzeugmodelle (GLB/glTF) per GLTFLoader statt der prozeduralen Modelle – **fertig** (Modelle über `assets/vehicles/modelle.json`)
4. Feuerwehrpersonal mit Namen, Qualifikationen, KI-Bewegung in der Wache (Sitzen, Stehen, Interagieren) – **fertig**
5. Alarmierung: Gong, Durchsage, Alarmmonitor, Personal läuft zu den Fahrzeugen, Tore öffnen, Ausrücken – **fertig**
6. Leitstelle, Funk, Statusmeldungen (FMS), Einsatzstichwörter, Prioritäten – **fertig**
7. Fahrzeugsteuerung (Physik, Cockpit, Sondersignal), Einsatzmechaniken
8. Wirtschaft, Personalverwaltung, Fuhrpark (kaufen, verkaufen, warten)
9. Weitere Wachen, Städte, Einsatzarten – **teilweise** (zwei Nachbarwachen mit Mitalarmierung)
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
