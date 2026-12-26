// Alle Geräusche des ICE T für WebAudio (three.js oder ohne): Fahrmotoren, Rollen, Fahrtwind, Türen, Bremsen, Pfeifen, Gong, dazu Nachhall.
//
//   import { Zugklang, klangdaten } from "./icetklang.js";
//   const ton = new Zugklang(new AudioContext(), klangdaten(arrayBufferDerGLB));      // nach einem Tippen anlegen
//   ton.setze({ kmh: 80, last: 1 });                        // jedes Bild: last 1 Ziehen, 0 Rollen, -1 Bremsen; vor dem Losfahren kurz kmh 0 mit last 1
//   ton.hoerer({ loks: [{ abstand: 25, links: -.3 }], wagen: { abstand: 6, links: 0 }, innen: false });      // jedes Bild, Meter vom Ohr
//       loks: die Motorwagen (Reihenfolge wie daten.klang.loks); achsen: [{ abstand, links }] aller Drehgestelle, dann wummert jedes einzeln vorbei
//       links: Seite von -1 bis 1; innen: false = draußen, "wagen" = Fahrgastraum, true = Führerstand
//   ton.spiele("tuer_auf", { abstand: 5, links: .2 });      // Namen und Zweck: ton.liste
//   ton.pfeife(0);                                          // 0 tief, 1 hoch
//
// Die Klangdaten liegen in der GLB (KHR_audio_emitter). Jede Stufe des Umrichters hat mehrere Schleifen gleicher Strecke: Alle laufen gleichzeitig los,
// Abspielrate = Tempo / Bezug, darum bleiben sie im Gleichlauf und gehen ohne Schwebung ineinander über. Der Motorklang läuft einmal und geht an jeden
// Motorwagen über eine eigene Laufzeit (Abstand / 340 m/s): Daraus entstehen Tonhöhe beim Vorbeifahren und Echo von selbst.
import { klangdaten, puffer } from "../../BR193/ton/klang193.js";
export { klangdaten };

const LAUT = 1.7, SCHALL = 340, grenze = (x, a, b) => Math.min(b, Math.max(a, x)), glatt = (x) => { x = grenze(x, 0, 1); return x * x * (3 - 2 * x); };

function raum(ctx, dauer, ab, hell, vor, saat) {          // Raumantwort: Rauschen, das abklingt und dabei dunkler wird, links und rechts verschieden
  const sr = ctx.sampleRate, n = Math.floor(dauer * sr), b = ctx.createBuffer(2, n, sr); let a = saat; const z = () => { a = (a * 16807) % 2147483647; return a / 1073741823.5 - 1; };
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let y = 0; for (let i = 0; i < n; i++) { const t = i / sr - vor; if (t < 0) continue; y += hell * Math.exp(-t / ab / 1.6) * (z() - y); d[i] = y * Math.exp(-t / ab) * Math.min(1, t / .004); } }
  return b;
}

export class Zugklang {
  constructor(ctx, daten, { ziel = ctx.destination } = {}) {
    const K = daten.klang; this.ctx = ctx; this.daten = daten; this.liste = K.zusatz || {}; this.stufe = 0; this.last = 0; this.zeit = ctx.currentTime; this.v = 0;
    this.aus = ctx.createGain(); const d = ctx.createDynamicsCompressor(); d.threshold.value = -8; d.knee.value = 6; d.ratio.value = 18; d.attack.value = .003; d.release.value = .22; this.aus.connect(d).connect(ziel);          // Deckel über allem
    this.hall = ctx.createGain(); this.hallen = [[1.7, .30, .55, .028, 411], [.30, .055, .30, .002, 76]].map((q) => { const k = ctx.createConvolver(), g = ctx.createGain(); k.buffer = raum(ctx, ...q); g.gain.value = 0; this.hall.connect(k).connect(g).connect(this.aus); return g.gain; });          // draußen, drinnen
    this.start = ctx.currentTime + .08; this.quellen = []; this.motor = this.verstaerker(0); this.wagen = K.loks.map((_, i) => { const k = this.kanal(this.motor, .031 * i), o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = .09 + .053 * i; g.gain.value = .0011; o.connect(g).connect(k.z.delayTime); o.start(this.start); this.quellen.push(o); return k; });          // kein Wagen läuft auf die Umdrehung gleich
    const S = []; for (const q of K.motor) (S[q.stufe] ||= { bis: q.bis, fest: !!q.fest, M: [] }).M.push({ kmh: q.kmh, ...this.schleife(q.quelle, this.motor) }); S.forEach((s, i) => { s.von = i ? S[i - 1].bis : 0; if (!s.fest) for (const m of s.M) m.r.value = s.von / m.kmh; }); this.S = S;
    this.netz = this.schleife(K.netz, this.motor); this.bahn = this.verstaerker(1); this.zug = this.kanal(this.bahn); this.rollen = [-1, 1].map((s) => { const p = ctx.createStereoPanner ? ctx.createStereoPanner() : ctx.createGain(); if (p.pan) p.pan.value = .55 * s; p.connect(this.bahn); return this.zusatz("rollen_wagen", p, s > 0 ? 4.37 : 0); });
    this.wind = this.schleife(K.grund_fahrt.quelle, this.bahn); this.windbezug = K.grund_fahrt.kmh; this.reiben = this.zusatz("bremse_reiben", this.bahn); this.dach = this.kanal(this.verstaerker(1)); this.stand = this.schleife(K.grund_stand, this.dach.ein0); this.raumton = this.verstaerker(0); this.raumton.connect(this.aus); this.luft = this.zusatz("innenraum", this.raumton); if (this.luft) this.luft.g.value = this.luft.pegel;
  }
  verstaerker(w) { const g = this.ctx.createGain(); g.gain.value = w; return g; }
  kanal(ein0, vorlauf = 0) {          // Eingang → Laufzeit → Lautstärke → Luft (Tiefpass) → Seite → Ausgang und Nachhall
    const c = this.ctx, z = c.createDelay(3), ein = c.createGain(), f = c.createBiquadFilter(), p = c.createStereoPanner ? c.createStereoPanner() : c.createGain(); f.type = "lowpass"; f.Q.value = .5; f.frequency.value = 9000; ein.gain.value = 0; z.delayTime.value = vorlauf; ein0.connect(z).connect(ein).connect(f).connect(p); p.connect(this.aus); p.connect(this.hall); return { ein0, z, ein, f, p, vorlauf, d: null, ruhe: 0 };
  }
  schleife(i, nach, ab = 0) { const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = puffer(this.ctx, this.daten, i); s.loop = true; g.gain.value = 0; s.connect(g).connect(nach); s.start(this.start, ab); this.quellen.push(s); return { g: g.gain, r: s.playbackRate }; }
  zusatz(name, nach, ab = 0) { const q = this.liste[name]; return q ? { pegel: q.pegel, ...this.schleife(q.quelle, nach, ab) } : null; }
  richte(k, abstand, links, pegel, hell) {          // Kanal nachführen; springt das Ohr an einen anderen Ort, kurz stumm statt Tonrutsch
    const t = this.ctx.currentTime, d = abstand / SCHALL + k.vorlauf; if (t < k.ruhe) return; let a = t, T = .10;
    if (k.d === null || Math.abs(abstand - k.d) > 12) { k.ein.gain.cancelScheduledValues(t); k.ein.gain.setTargetAtTime(0, t, .012); k.z.delayTime.cancelScheduledValues(t); k.z.delayTime.setValueAtTime(d, t + .06); k.ruhe = a = t + .07; T = .06; } else k.z.delayTime.setTargetAtTime(d, t, .10);
    k.d = abstand; k.ein.gain.setTargetAtTime(pegel * LAUT, a, T); k.f.frequency.setTargetAtTime(hell, t, .12); if (k.p.pan) k.p.pan.setTargetAtTime(grenze(links, -.85, .85), t, .10);
  }
  setze({ kmh, last = 0, an = true }) {
    const t = this.ctx.currentTime, v = this.v = Math.abs(kmh), S = this.S; this.last += (last - this.last) * (1 - Math.exp(-(t - this.zeit) / .16)); this.zeit = t; let s = this.stufe; while (s < S.length - 1 && v > S[s].bis) s++; while (s > 0 && v < S[s - 1].bis - 2.5) s--; this.stufe = s;
    S.forEach((q, k) => {          // nur die Stufe s klingt; ihre zwei nächsten Schleifen teilen sich den Ton
      const M = q.M, u = grenze(v, Math.max(1, q.von * .75), Math.min(260, q.bis * 1.2)); let i = 0; while (i < M.length - 2 && M[i + 1].kmh <= v) i++; const x = M[i + 1] ? grenze(Math.log(Math.max(.1, v) / M[i].kmh) / Math.log(M[i + 1].kmh / M[i].kmh), 0, 1) : 0;
      M.forEach((m, j) => { m.g.setTargetAtTime(k !== s || j < i || j > i + 1 ? 0 : q.fest ? Math.cos((j === i ? x : 1 - x) * Math.PI / 2) : j === i ? 1 - x : x, t, .016); if (!q.fest) m.r.setTargetAtTime(u / m.kmh, t, .05); });
    });
    const l = this.last, zug = Math.max(0, l), halt = Math.max(0, -l), a = an ? 1 : 0, los = Math.sqrt(glatt((v + 9 * glatt(zug * 1.6 - .6)) / 14));
    this.motor.gain.setTargetAtTime(a * (l >= 0 ? (.12 + .88 * zug) * los : (.12 + .66 * halt) * glatt((v - 3) / 9)), t, .06); this.netz.g.setTargetAtTime(.30 + .70 * Math.max(zug, halt), t, .2); this.stand.g.setTargetAtTime(a * Math.max(.45, 1 - v / 90), t, .3);
    const w = v / 100; for (const r of this.rollen) if (r) { r.g.setTargetAtTime(r.pegel * Math.min(3.2, w ** 1.5), t, .15); r.r.setTargetAtTime(grenze(w ** .35, .55, 1.4), t, .15); }
    this.wind.g.setTargetAtTime(Math.min(2.4, (v / this.windbezug) ** 2.4), t, .2); this.wind.r.setTargetAtTime(grenze((v / this.windbezug) ** .3, .7, 1.2), t, .2); if (this.reiben) { this.reiben.g.setTargetAtTime(this.reiben.pegel * .40 * halt * glatt(v / 25) * (v < 60 ? 1 : .55), t, .25); this.reiben.r.setTargetAtTime(grenze(.75 + w * .4, .75, 1.3), t, .2); }
  }
  hoerer({ loks = [], wagen = { abstand: 10, links: 0 }, achsen = null, innen = false }) {
    const t = this.ctx.currentTime, A = achsen?.length ? achsen : [wagen]; this.innen = innen; this.hallen[0].setTargetAtTime(innen ? 0 : .34, t, .1); this.hallen[1].setTargetAtTime(innen ? .22 : 0, t, .1); this.raumton.gain.setTargetAtTime(innen ? LAUT : 0, t, .2);
    this.wagen.forEach((k, i) => { const q = { abstand: 200, links: 0, ...loks[i] }, d = Math.max(5, q.abstand); innen ? this.richte(k, d, q.links * .4, .85 * (11 / (d + 8)) ** .8, innen === true ? 800 : 1150) : this.richte(k, d, q.links, Math.min(1.15, (10 / d) ** .75), Math.max(700, 9500 / (1 + d / 75))); });
    let e = 0, l = 0, n = 1e9; for (const q of A) { const d = Math.max(5, q.abstand), g = (7 / d) ** 2; e += g; l += g * q.links; n = Math.min(n, d); } innen ? this.richte(this.zug, 3, 0, .72, innen === true ? 620 : 480) : this.richte(this.zug, n, l / e, Math.min(1.5, .85 * Math.sqrt(e)), Math.max(800, 9000 / (1 + n / 80)));
    const d = Math.max(4, wagen.abstand); this.richte(this.dach, innen ? 3 : d, innen ? 0 : wagen.links, innen ? .16 : Math.min(1.1, (8 / d) ** .8), innen ? 420 : Math.max(700, 7000 / (1 + d / 80)));
  }
  spiele(name, { abstand = 4, links = 0, pegel = 1, dumpf = false, nach = 0, rate = 1 } = {}) {          // einmaliger Klang; dumpf: durch die Wand gehört
    const q = this.liste[name], c = this.ctx; if (!q || c.state === "closed") return null; const d = Math.max(3, abstand), s = c.createBufferSource(), g = c.createGain(), f = c.createBiquadFilter(), p = c.createStereoPanner ? c.createStereoPanner() : c.createGain(); s.buffer = puffer(c, this.daten, q.quelle); s.playbackRate.value = rate; f.type = "lowpass"; f.Q.value = .5;
    g.gain.value = q.pegel * pegel * Math.min(1.2, (7 / d) ** .85) * (dumpf ? .5 : 1); f.frequency.value = dumpf ? 900 : Math.max(900, 11000 / (1 + d / 110)); if (p.pan) p.pan.value = grenze(links, -.85, .85); s.connect(g).connect(f).connect(p); p.connect(this.aus); p.connect(this.hall); s.onended = () => p.disconnect(); s.start(c.currentTime + nach + Math.min(.4, d / SCHALL)); return s;
  }
  pfeife(i = 0, wie = {}) { return this.spiele(i ? "pfeife_hoch" : "pfeife_tief", { abstand: 6, pegel: 1.9, ...wie }); }
  laut(x) { this.aus.gain.setTargetAtTime(x, this.ctx.currentTime, .05); }
  ende() { this.quellen.forEach((q) => q.stop()); this.aus.disconnect(); }
}
