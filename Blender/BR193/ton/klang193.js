// Fahrgeräusch der BR 193 für WebAudio (three.js oder ohne). Ein Klang je Lok.
//
//   import { klangAusGLB } from "./klang193.js";
//   const ctx = new AudioContext();                              // nach einem Tippen: await ctx.resume()
//   const klang = await klangAusGLB(ctx, arrayBufferDerGLB);     // liest die eingebetteten Klänge (KHR_audio_emitter)
//   klang.setze({ kmh: 80, last: 1 });                           // jedes Bild: last 1 = Ziehen, 0 = Rollen, -1 = Bremsen; doppler: Tonhöhe beim Vorbeifahren
//   klang.hoerer({ abstand: 25, links: -0.3, innen: false });    // Entfernung in Metern, Seite -1…1; innen: false, true = Führerstand, "wagen" = Fahrgastraum
//   klang.pfeife(0);                                             // 0 tief, 1 hoch
//
// Alle Motorschleifen laufen gleichzeitig los und bleiben im Gleichlauf: Abspielrate = Geschwindigkeit / Bezug, überblendet wird zwischen den zwei
// nächsten Bezügen. Hat eine Schleife die Angabe bis (km/h), wird erst dort und dann schnell gewechselt (Tonsprung eines Stromrichters mit
// Pulsmustern, ICE T); fest = Tonhöhe unabhängig vom Tempo. klang.aus ist der Ausgang; für eigene Raumklang-Knoten klangAusGLB(ctx, glb, { ziel: meinKnoten }).

const PEGEL = .55;                                      // Gesamtlautstärke: bei 140 km/h bleibt der Ausschlag unter 0,65
const glatt = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };

function wav(ctx, bytes) {                              // 16-Bit-WAV selbst lesen: decodeAudioData rechnet um und stört die Naht
  const d = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength); let p = 12, sr = 24000, k = 1, a = 0, n = 0;
  while (p + 8 <= d.byteLength) { const id = d.getUint32(p), l = d.getUint32(p + 4, true); if (id === 0x666d7420) { k = d.getUint16(p + 10, true); sr = d.getUint32(p + 12, true); } if (id === 0x64617461) { a = p + 8; n = l; break; } p += 8 + l + (l & 1); }
  const m = Math.floor(n / 2 / k), b = ctx.createBuffer(1, m, sr), c = b.getChannelData(0); for (let i = 0; i < m; i++) c[i] = d.getInt16(a + 2 * k * i, true) / 32768; return b;
}

export function puffer(ctx, daten, i) {                 // Klang i als AudioBuffer, jeder nur einmal gelesen
  const b = daten.wav[i], c = (daten.fertig ||= new Map()); if (!c.has(b.byteOffset)) c.set(b.byteOffset, wav(ctx, b)); return c.get(b.byteOffset);
}

export function klangdaten(glb) {                       // eingebettete Klänge einer GLB: { klang, wav: [Uint8Array …] } oder null
  const d = new DataView(glb), n = d.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(glb, 20, n))), E = j.extensions?.KHR_audio_emitter; if (!E?.extras?.klang) return null;
  const b = 20 + n + 8; return { klang: E.extras.klang, wav: E.sources.map(s => { const v = j.bufferViews[E.audio[s.audio].bufferView]; return new Uint8Array(glb, b + (v.byteOffset || 0), v.byteLength); }) };
}

export class Klang193 {
  constructor(ctx, daten, { ziel = ctx.destination, stimmung = 1 } = {}) {          // stimmung: eine zweite Lok läuft nie auf die Umdrehung gleich
    const K = daten.klang, W = new Proxy({}, { get: (_, i) => puffer(ctx, daten, +i) }); this.ctx = ctx; this.stimmung = stimmung; this.v = 0; this.last = 0; this.P = K.pfeifen.map(i => W[i]);
    this.aus = ctx.createGain(); this.aus.gain.value = PEGEL; const deckel = ctx.createDynamicsCompressor(); deckel.threshold.value = -6; deckel.knee.value = 6; deckel.ratio.value = 12; deckel.attack.value = .004; deckel.release.value = .2;          // Pfeife und Motor zusammen übersteuern nicht
    this.pan = ctx.createStereoPanner ? ctx.createStereoPanner() : ctx.createGain(); this.filter = ctx.createBiquadFilter(); this.filter.type = "lowpass"; this.filter.frequency.value = 12000; this.filter.Q.value = .4; this.weite = ctx.createGain(); this.weite.connect(this.filter).connect(this.pan).connect(this.aus).connect(deckel).connect(ziel);
    this.motor = ctx.createGain(); this.motor.gain.value = 0; this.motor.connect(this.weite); const t = ctx.currentTime + .06;
    const schleife = (b, nach, g) => { const s = ctx.createBufferSource(), v = ctx.createGain(); s.buffer = b; s.loop = true; v.gain.value = g; s.connect(v).connect(nach); s.start(t); return { s, g: v.gain, r: s.playbackRate }; };
    this.voll = K.motor_voll || 42; this.M = K.motor.map(q => ({ kmh: q.kmh, bis: q.bis, fest: q.fest, ...schleife(W[q.quelle], this.motor, 0) })); this.M.forEach(q => { q.r.value = q.fest ? 1 : .8 / q.kmh; }); this.stand = schleife(W[K.grund_stand], this.weite, 0); this.fahrt = schleife(W[K.grund_fahrt.quelle], this.weite, 0); this.bezug = K.grund_fahrt.kmh; this.setze({ kmh: 0, last: 0 });
  }
  setze({ kmh, last = 0, an = true, doppler = 1 }) {
    const t = this.ctx.currentTime, T = .07, v = Math.max(0, Math.abs(kmh)), w = Math.max(.8, v), M = this.M, n = M.length; let i = 0, x = 0; const sprung = M[0]?.bis; while (i < n - 1 && (sprung ? M[i].bis + 1 : M[i + 1].kmh) <= v) i++; const j = Math.min(n - 1, i + 1); if (i !== j) x = sprung ? glatt((v - M[i].bis + 1) / 2) : v <= M[0].kmh ? 0 : glatt((v - M[i].kmh) / (M[j].kmh - M[i].kmh));
    M.forEach((q, k) => { q.r.setTargetAtTime((q.fest ? 1 : w / q.kmh) * doppler * this.stimmung, t, T); q.g.setTargetAtTime(k === i ? Math.cos(x * Math.PI / 2) ** 1.5 : k === j ? Math.sin(x * Math.PI / 2) ** 1.5 : 0, t, .05); });
    this.last += (last - this.last) * .12; const l = this.last, a = an ? 1 : 0; this.motor.gain.setTargetAtTime(a * Math.sqrt(glatt(v / this.voll)) * (l >= 0 ? .32 + .68 * l : .32 - .48 * l), t, .08); this.stand.g.setTargetAtTime(a * Math.max(.55, 1 - v / 160), t, .25); this.fahrt.g.setTargetAtTime(Math.min(2.2, (v / this.bezug) ** 1.75), t, .15); this.fahrt.r.setTargetAtTime(Math.max(.75, Math.min(1.35, (v / this.bezug) ** .25)), t, .15); this.v = v;
  }
  hoerer({ abstand = 10, links = 0, innen = false }) {
    const t = this.ctx.currentTime, d = Math.max(3, abstand); this.weite.gain.setTargetAtTime(innen === "wagen" ? Math.min(.5, 5 / d) : innen ? .62 : Math.min(1.25, 12 / d + .02), t, .12); this.filter.frequency.setTargetAtTime(innen === "wagen" ? 800 : innen ? 2600 : Math.max(900, 12000 / (1 + d / 140)), t, .12); if (this.pan.pan) this.pan.pan.setTargetAtTime(innen ? 0 : Math.max(-.8, Math.min(.8, links)), t, .12);
  }
  pfeife(i = 0) { if (!this.P[i]) return null; const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = this.P[i]; g.gain.value = .9; s.connect(g).connect(this.weite); s.start(); return s; }
  laut(x) { this.aus.gain.setTargetAtTime(x * PEGEL, this.ctx.currentTime, .05); }
  ende() { [...this.M, this.stand, this.fahrt].forEach(q => q.s.stop()); this.aus.disconnect(); }
}

export async function klangAusGLB(ctx, glb, wie) { const d = klangdaten(glb); if (!d) throw new Error("In dieser GLB ist kein Klang"); if (navigator.audioSession) navigator.audioSession.type = "playback"; return new Klang193(ctx, d, wie); }
