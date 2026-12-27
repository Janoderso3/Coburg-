// Spielt Sound/sound.cfg des Fahrzeugpakets ab wie OMSI 2: Schleifen mit Tonhöhe und Lautstärkekurven nach Skriptwerten, Ereignisse über Auslöser, Orte im Wagen.
import * as T from 'three';
import { blockliste } from './spiel.js';

const PRUEF = [(a, b) => a !== b, (a, b) => a === b, (a, b) => a < b, (a, b) => a > b, (a, b) => a <= b, (a, b) => a >= b];

export function liesKlang(text) {
  const E = []; let e = null, k = null; const z = (w, i) => parseFloat(w[i]);
  for (const [n, w] of blockliste(text)) {
    if (n === 'sound') { e = { datei: w[0], laut: z(w, 1), kurven: [], bed: [], ausloeser: [] }; k = null; E.push(e); }
    else if (n === 'loopsound') { e = { datei: w[0], rate: z(w, 1), var: w[2], bezug: z(w, 3), laut: z(w, 4), kurven: [], bed: [], ausloeser: [] }; k = null; E.push(e); }
    else if (!e) continue; else if (n === '3d') e.ort = w.slice(0, 4).map(Number); else if (n === 'viewpoint') e.sicht = z(w, 0); else if (n === 'noloop') e.einmal = true;
    else if (n === 'volcurve') { k = { var: w[0], p: [] }; e.kurven.push(k); } else if (n === 'pnt') k.p.push([z(w, 0), z(w, 1)]);
    else if (n === 'conditionSingle' || n === 'conditionInt') e.bed.push([w[0], z(w, 1), z(w, 2)]); else if (n === 'conditionBool') e.bed.push([w[0], z(w, 1), 1]); else if (n === 'trigger') e.ausloeser.push(w[0].toLowerCase());
  }
  return E;
}
const kurve = (p, x) => { if (x <= p[0][0]) return p[0][1]; for (let i = 1; i < p.length; i++) if (x <= p[i][0]) { const [a, b] = p[i - 1], [c, d] = p[i]; return b + (d - b) * (x - a) / (c - a || 1); } return p[p.length - 1][1]; };

export class Klang {
  constructor() { this.ctx = null; this.E = []; this.an = true; this.nach = {}; this.letzt = {}; this.o = new T.Vector3(); this.q = new T.Vector3(); }
  lade(L) { const t = L.texte['sound/sound.cfg']; if (!t) return; this.L = L; this.E = liesKlang(t); for (const e of this.E) for (const n of e.ausloeser) (this.nach[n] = this.nach[n] || []).push(e); }
  // Nur aus einem Tippen heraus erlaubt; darf beliebig oft gerufen werden
  start(an = true) {
    if (!this.L) return; if (this.ctx) { if (this.ctx.state !== 'running') this.ctx.resume(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; if (navigator.audioSession) navigator.audioSession.type = 'playback';
    const c = this.ctx = new C(); c.resume(); this.an = an; this.haupt = c.createGain(); this.haupt.gain.value = an ? 1 : 0; const k = c.createDynamicsCompressor(); k.threshold.value = -14; k.ratio.value = 5; k.attack.value = .004; k.release.value = .18; this.haupt.connect(k).connect(c.destination); this.puffer = {};
    for (const n of new Set(this.E.map(e => e.datei))) { let d; try { d = this.L.hol('sound/' + n.toLowerCase()); } catch { continue; } c.decodeAudioData(d.slice(0), b => { this.puffer[n] = b; }, () => {}); }
  }
  laut(an) { this.an = an; if (this.ctx) this.haupt.gain.setTargetAtTime(an ? 1 : 0, this.ctx.currentTime, .05); }
  pause(weg) { if (this.ctx) weg ? this.ctx.suspend() : this.ctx.resume(); }
  // Lautstärke und Richtung eines Eintrags für den Hörer
  hoere(e) {
    const h = this.h; if (!h) return [0, 0]; let v = e.laut; const s = e.sicht; if (s !== undefined) { if (h.innen) v *= s & 2 ? 1 : s & 1 ? this.aussen : 0; else v *= s & 1 ? 1 : 0; } if (!v) return [0, 0]; for (const k of e.kurven) v *= kurve(k.p, this.sp.v(k.var)); if (v < .0005) return [0, 0];
    let p = 0; if (e.ort) { const [x, y, z, w] = e.ort; this.o.set(x, z, -y); h.wagen.localToWorld(this.o).sub(h.kamera.position); const d = this.o.length(); v *= Math.min(w / Math.max(d, .01), 1); this.q.setFromMatrixColumn(h.kamera.matrixWorld, 0); p = this.o.dot(this.q) / (d + .6) * .8; } return [v, Math.max(-1, Math.min(1, p))];
  }
  quelle(e, schleife) { const c = this.ctx, b = this.puffer[e.datei]; if (!b) return null; const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = schleife; g.gain.value = 0; let z = g; if (c.createStereoPanner) { z = c.createStereoPanner(); g.connect(z); } z.connect(this.haupt); s.connect(g); return { s, g, z }; }
  spiele(name) {
    if (!this.ctx || !this.sp || !this.an) return; const t = this.ctx.currentTime; if (t - (this.letzt[name] || -1) < .03) return; this.letzt[name] = t; for (const e of this.nach[name] || []) { const [v, p] = this.hoere(e); if (!v) continue; const q = this.quelle(e, false); if (!q) continue; q.g.gain.value = v; if (q.z.pan) q.z.pan.value = p; q.s.start(); q.s.onended = () => q.z.disconnect(); }
  }
  schritt(dt, spiel, h) {
    this.sp = spiel; this.h = h; if (!this.ctx) return; this.aussen = spiel.v('Snd_OutsideVol'); const t = this.ctx.currentTime;
    for (const e of this.E) {
      if (e.ausloeser.length) continue; const ok = e.bed.every(([n, w, r]) => PRUEF[r](spiel.v(n), w)); let [v, p] = ok ? this.hoere(e) : [0, 0], rate = 1; if (e.var) { rate = Math.abs(spiel.v(e.var)) / e.bezug; if (rate * e.rate < 100) v = 0; }
      if (e.einmal) { if (ok && !e.war && v) { const q = this.quelle(e, false); if (q) { q.g.gain.value = v; q.s.start(); q.s.onended = () => q.z.disconnect(); } } e.war = ok; continue; }
      if (v > 0 && !e.q) { e.q = this.quelle(e, true); if (e.q) e.q.s.start(0, Math.random() * e.q.s.buffer.duration); } const q = e.q; if (!q) continue; if (v > 0) { e.still = 0; q.g.gain.setTargetAtTime(v, t, .035); q.s.playbackRate.setTargetAtTime(Math.min(rate, 6), t, .03); if (q.z.pan) q.z.pan.setTargetAtTime(p, t, .06); } else { q.g.gain.setTargetAtTime(0, t, .03); e.still = (e.still || 0) + dt; if (e.still > .6) { q.s.stop(); q.z.disconnect(); e.q = null; } }
    }
  }
}
