# Fahrgeräusch der BR 193

Aus einer Tonaufnahme der Vectron werden hier saubere Schleifen fürs Spiel. **Die Töne selbst liegen nicht im Repo:** Die Aufnahme stammt aus einem fremden Video
(YouTube, „Fahrsound Br.193/Vectron“, Kanal @Trainspotting_Stuttgart). Für ein veröffentlichtes Spiel braucht es die Erlaubnis des Kanals.

| Datei | Aufgabe |
| --- | --- |
| `saeubern.py aufnahme.wav ordner` | verfolgt den Motorton, ersetzt Knarzen, Knackser und Rauschlücken, trennt Motor und Grundgeräusch |
| `schleifen.py ordner ziel` | schneidet neun Motorschleifen (46 bis 107 km/h), Stand- und Rollgeräusch, baut zwei Pfeifen nach, rechnet eine ganze Anfahrt |
| `klang_glb.py ein.glb ziel aus.glb [Knoten,…] [ordner]` | bettet die Töne in eine GLB ein (`KHR_audio_emitter`, Khronos-Entwurf); nach gltfpack ausführen |
| `klang193.js` | Abspieler für WebAudio, mit oder ohne three.js |

Bei `klang_glb.py` nennt `Knoten` die Loks im Zug (Vorgabe `Lok`, zwei Loks: `Lok,Lok2`), `ordner` weitere Klänge wie in
[`../../Dosto/ton/klaenge`](../../Dosto/ton/klaenge). Ein `-` statt `ziel` bettet nur diese weiteren Klänge ein. Für ganze Züge mit Türen, Bremsen und Gong
spielt [`../../Dosto/ton/zugklang.js`](../../Dosto/ton/zugklang.js) alles ab.

```js
import { klangAusGLB } from "./klang193.js";
const klang = await klangAusGLB(audioContext, glbBytes);          // nach einem Tippen: audioContext.resume()
klang.setze({ kmh: 80, last: 1 });                                // jedes Bild; last 1 Ziehen, 0 Rollen, -1 Bremsen
klang.hoerer({ abstand: 25, links: -0.3, innen: false });
klang.pfeife(0);                                                  // 0 tief, 1 hoch
```

**Regel für andere Spiele (Unity, Godot):** Alle Motorschleifen gleichzeitig starten, Tonhöhe = Geschwindigkeit / Bezug aus `klang.json`, zwischen den zwei nächsten
Bezügen überblenden. So bleiben sie im Gleichlauf.

**Original:** Motorton von 41 bis 107 km/h aus der Aufnahme. **Gerechnet oder nachgebaut:** alles darunter und darüber, das Standgeräusch, die Pfeifen (370 und 660 Hz nach
EN 15153-2). **Annahme:** Der Grundton ist der Zahneingriff des Radsatzgetriebes, 7,4 Hz je km/h.
