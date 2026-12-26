// Alle Geräusche eines ganzen Zuges für WebAudio: eine oder zwei Loks (klang193.js), Rollen und Bremsen der Wagen, Türen, Stromabnehmer, Gong.
//
//   import { Zugklang, klangdaten } from "./zugklang.js";
//   const ton = new Zugklang(new AudioContext(), klangdaten(arrayBufferDerGLB));      // nach einem Tippen anlegen
//   ton.setze({ kmh: 80, last: 1 });                        // jedes Bild: last 1 Ziehen, 0 Rollen, -1 Bremsen; doppler: Tonhöhe bei der Vorbeifahrt
//   ton.hoerer({ loks: [{ abstand: 25, links: -.3 }], wagen: { abstand: 6, links: 0 }, innen: false });      // innen: false, true = Führerstand, "wagen"
//   ton.spiele("tuer_auf", { abstand: 5, links: .2 });      // Namen und Zweck: ton.liste
//   ton.pfeife(0);                                          // 0 tief, 1 hoch; zweiter Wert: Nummer der Lok
//
// Die Klangdaten liegen in der GLB (KHR_audio_emitter); jede Lok läuft im Gleichlauf mit dem Tempo, die zweite eine Spur höher gestimmt.
import { Klang193, klangdaten, puffer } from "../../BR193/ton/klang193.js";
export { klangdaten };

const LAUT = .8, grenze = (x, a, b) => Math.min(b, Math.max(a, x));

export class Zugklang {
  constructor(ctx, daten, { ziel = ctx.destination } = {}) {
    const K = daten.klang; this.ctx = ctx; this.daten = daten; this.liste = K.zusatz || {}; this.aus = ctx.createGain();
    const d = ctx.createDynamicsCompressor(); d.threshold.value = -5; d.knee.value = 5; d.ratio.value = 14; d.attack.value = .004; d.release.value = .25; this.aus.connect(d).connect(ziel);          // Deckel über allem
    this.loks = (K.motor?.length ? K.loks || ["Lok"] : []).map((_, i) => new Klang193(ctx, daten, { ziel: this.aus, stimmung: 1 + .0017 * i }));
    this.zug = this.kanal(this.aus); this.raum = ctx.createGain(); this.raum.gain.value = 0; this.raum.connect(this.aus); this.rollen = this.schleife("rollen_wagen", this.zug.ein); this.reiben = this.schleife("bremse_reiben", this.zug.ein); this.luft = this.schleife("innenraum", this.raum);
  }
  kanal(nach) { const c = this.ctx, ein = c.createGain(), f = c.createBiquadFilter(), p = c.createStereoPanner ? c.createStereoPanner() : c.createGain(); f.type = "lowpass"; f.frequency.value = 12000; f.Q.value = .4; ein.gain.value = 0; ein.connect(f).connect(p).connect(nach); return { ein, f, p }; }
  schleife(name, nach) { const q = this.liste[name]; if (!q) return null; const s = this.ctx.createBufferSource(), g = this.ctx.createGain(); s.buffer = puffer(this.ctx, this.daten, q.quelle); s.loop = true; g.gain.value = 0; s.connect(g).connect(nach); s.start(this.ctx.currentTime + .06); return { s, g: g.gain, r: s.playbackRate, pegel: q.pegel * LAUT }; }
  setze({ kmh, last = 0, an = true, doppler = 1 }) {
    const t = this.ctx.currentTime, v = Math.max(0, Math.abs(kmh)), w = v / 100, D = Array.isArray(doppler) ? doppler : [doppler, doppler]; this.loks.forEach((k, i) => k.setze({ kmh: v, last, an, doppler: D[i] ?? 1 }));
    if (this.rollen) { this.rollen.g.setTargetAtTime(this.rollen.pegel * Math.min(1.9, w ** 1.6), t, .15); this.rollen.r.setTargetAtTime(grenze(w ** .3, .7, 1.25), t, .15); }
    if (this.reiben) { this.reiben.g.setTargetAtTime(this.reiben.pegel * (last < 0 ? grenze(-last, 0, 1) * grenze(v / 30, 0, 1) : 0), t, .25); this.reiben.r.setTargetAtTime(grenze(.75 + w * .4, .75, 1.3), t, .2); }
    if (this.luft) this.luft.g.setTargetAtTime(this.luft.pegel, t, .3);
  }
  hoerer({ loks = [], wagen = { abstand: 10, links: 0 }, innen = false }) {
    const t = this.ctx.currentTime, d = Math.max(3, wagen.abstand); this.innen = innen; this.loks.forEach((k, i) => k.hoerer({ abstand: 200, links: 0, ...loks[i], innen: innen === true && loks[i]?.hier === false ? "wagen" : innen }));
    this.zug.ein.gain.setTargetAtTime(innen ? .5 : Math.min(1.2, 7 / d), t, .12); this.zug.f.frequency.setTargetAtTime(innen ? 760 : Math.max(900, 11000 / (1 + d / 120)), t, .12); if (this.zug.p.pan) this.zug.p.pan.setTargetAtTime(innen ? 0 : grenze(wagen.links, -.8, .8), t, .12); this.raum.gain.setTargetAtTime(innen === "wagen" ? 1 : 0, t, .2);
  }
  spiele(name, { abstand = 4, links = 0, pegel = 1, dumpf = false, nach = 0, rate = 1 } = {}) {          // einmaliger Klang; dumpf: durch die Wand gehört
    const q = this.liste[name]; if (!q || this.ctx.state === "closed") return null; const c = this.ctx, d = Math.max(3, abstand), k = this.kanal(this.aus), s = c.createBufferSource(); s.buffer = puffer(c, this.daten, q.quelle); s.playbackRate.value = rate; k.ein.gain.value = q.pegel * LAUT * pegel * Math.min(1.2, 7 / d) * (dumpf ? .5 : 1); k.f.frequency.value = dumpf ? 900 : Math.max(900, 11000 / (1 + d / 120)); if (k.p.pan) k.p.pan.value = grenze(links, -.8, .8); s.connect(k.ein); s.onended = () => k.p.disconnect(); s.start(c.currentTime + nach); return s;
  }
  pfeife(i = 0, lok = 0) { const k = this.loks[Math.min(lok, this.loks.length - 1)]; return k?.P[i] ? k.pfeife(i) : this.spiele(i ? "pfeife_hoch" : "pfeife_tief", { abstand: 6, pegel: 1.9 }); }          // Pfeifen der Lok oder aus den Zusatzklängen
  laut(x) { this.aus.gain.setTargetAtTime(x, this.ctx.currentTime, .05); }
  ende() { this.loks.forEach(k => k.ende()); for (const q of [this.rollen, this.reiben, this.luft]) if (q) q.s.stop(); this.aus.disconnect(); }
}
