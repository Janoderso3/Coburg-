// Ton des Busses, komplett gerechnet (keine Aufnahmen): Sechszylinder-Diesel mit 10,5 Litern, Turbolader, Getriebe, Rollen, Druckluft, Türen, Blinker, Hupe, Glocke.
const klemm = (x, a, b) => Math.min(b, Math.max(a, x));

export class Busklang {
  constructor() {
    const C = window.AudioContext || window.webkitAudioContext; if (navigator.audioSession) try { navigator.audioSession.type = 'playback'; } catch { /* nur Safari */ }
    const c = this.c = new C(); this.haupt = c.createGain(); this.haupt.gain.value = .85; const k = c.createDynamicsCompressor(); k.threshold.value = -12; k.ratio.value = 5; this.haupt.connect(k).connect(c.destination);
    this.innen = c.createBiquadFilter(); this.innen.type = 'lowpass'; this.innen.frequency.value = 9000; this.innen.connect(this.haupt); this.nah = c.createGain(); this.nah.connect(this.innen); this.rausch = this.rauschen(3);
    // Motor: zwei Schleifen über zwölf Arbeitsspiele (leer und unter Last), Grundlage 600/min
    this.leer = this.schleife(this.motorbild(0)); this.last = this.schleife(this.motorbild(1)); this.motorton = c.createBiquadFilter(); this.motorton.type = 'lowpass'; this.motorton.frequency.value = 900; this.motorton.Q.value = .4; this.leer.g.connect(this.motorton); this.last.g.connect(this.motorton); this.motorton.connect(this.nah);
    this.turbo = this.pfeife('sine'); this.getriebe = this.pfeife('triangle'); this.rollen = this.rauschband('lowpass', 380, .5); this.luefter = this.rauschband('bandpass', 720, .7); this.wind = this.rauschband('bandpass', 1500, .4); this.geblaese = this.rauschband('bandpass', 600, .5); this.retarder = this.pfeife('sawtooth', 620);
  }
  start() { if (this.c.state !== 'running') this.c.resume(); }
  laut(v) { this.haupt.gain.setTargetAtTime(v, this.c.currentTime, .05); }
  rauschen(s) { const c = this.c, b = c.createBuffer(1, c.sampleRate * s, c.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return b; }
  motorbild(last) {
    const c = this.c, sr = c.sampleRate, takt = .2 / 6, spiele = 12, N = Math.round(.2 * spiele * sr), b = c.createBuffer(1, N, sr), d = b.getChannelData(0), zyl = [1, .93, 1.05, .9, 1.02, .96];
    const dazu = (t0, l, fn) => { const a = Math.round(t0 * sr), n = Math.round(l * sr); for (let i = 0; i < n; i++) d[(a + i) % N] += fn(i / sr); };
    for (let k = 0; k < 6 * spiele; k++) {
      const v = zyl[k % 6] * (.94 + Math.random() * .12), t = k * takt + (Math.random() - .5) * .0011, f = 58 + (k % 6) * 1.6, p = Math.random() * 6.3; let r = 0, q = 0;
      dazu(t, .11, s => v * (.62 * Math.sin(2 * Math.PI * f * s) * Math.exp(-s * 34) + (.30 + .22 * last) * Math.sin(2 * Math.PI * f * 2.02 * s + .4) * Math.exp(-s * 46) + .13 * Math.sin(2 * Math.PI * (212 + 9 * (k % 6)) * s + p) * Math.exp(-s * 70)));         // Druckstoß im Auspuff
      dazu(t + .0012, .030, s => { const w = Math.random() * 2 - 1; r += .34 * (w - r); q += .06 * (r - q); return v * (.30 + .34 * last) * (r - q) * Math.exp(-s * 175); });                                                          // Verbrennung, hartes Nageln
      dazu(t + takt * .46, .012, s => .055 * Math.sin(2 * Math.PI * (1850 + 130 * (k % 6)) * s) * Math.exp(-s * 420));                                                                                                                  // Ventiltrieb
    }
    let m = 0; for (const x of d) m = Math.max(m, Math.abs(x)); for (let i = 0; i < N; i++) d[i] *= .8 / m; return b;
  }
  schleife(b) { const c = this.c, s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = true; g.gain.value = 0; s.connect(g); s.start(0, Math.random()); return { s, g }; }
  pfeife(art, tief) { const c = this.c, o = c.createOscillator(), g = c.createGain(); o.type = art; g.gain.value = 0; if (tief) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = tief; o.connect(f).connect(g); } else o.connect(g); g.connect(this.nah); o.start(); return { o, g }; }
  rauschband(art, f, q) { const c = this.c, s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.rausch; s.loop = true; b.type = art; b.frequency.value = f; b.Q.value = q; g.gain.value = 0; s.connect(b).connect(g).connect(this.nah); s.start(0, Math.random() * 2); return { b, g }; }
  // Zustand nachführen: n Drehzahl, last 0…1, v m/s, brems 0…1, drinnen, nah 0…1 (Entfernung), heck 0…1 (wie nah am Motor)
  schritt({ an, n, last, v, brems, drinnen, naehe, heck, luefter = 0 }) {
    const t = this.c.currentTime, z = (p, w, s = .07) => p.setTargetAtTime(w, t, s), r = n / 600, d = klemm((n - 600) / 1500, 0, 1), laut = an ? 1 : 0;
    z(this.nah.gain, drinnen ? .8 : naehe, .1); z(this.innen.frequency, drinnen ? 1500 + 900 * d : 11000, .15); z(this.leer.s.playbackRate, r, .05); z(this.last.s.playbackRate, r * 1.001, .05);
    const m = laut * (.34 + .5 * heck) * (.62 + .55 * d); z(this.leer.g.gain, m * (1 - .75 * last)); z(this.last.g.gain, m * last * 1.15); z(this.motorton.frequency, 620 + 1500 * d + 1500 * last + 700 * heck);
    z(this.turbo.o.frequency, 1500 + 3000 * d * (.5 + .5 * last)); z(this.turbo.g.gain, laut * .016 * d * last * (.3 + heck)); z(this.getriebe.o.frequency, 90 + v * 41); z(this.getriebe.g.gain, laut * .020 * klemm(v / 6, 0, 1) * (.4 + .6 * last)); z(this.luefter.g.gain, laut * (.020 + .035 * d) * (.3 + heck)); z(this.geblaese.g.gain, drinnen ? .030 * luefter : 0, .3); z(this.geblaese.b.frequency, 420 + 380 * luefter, .3);
    z(this.rollen.g.gain, .30 * klemm(v / 18, 0, 1) ** 1.4); z(this.rollen.b.frequency, 260 + v * 16); z(this.wind.g.gain, .035 * klemm(v / 20, 0, 1) ** 2); z(this.retarder.o.frequency, 60 + v * 17); z(this.retarder.g.gain, .05 * brems * klemm((v - 2) / 5, 0, 1));
  }
  ton(f, t0, l, v, art = 'sine', bis = f, ziel = this.innen) { const c = this.c, t = c.currentTime + t0, o = c.createOscillator(), g = c.createGain(); o.type = art; o.frequency.setValueAtTime(f, t); if (bis !== f) o.frequency.exponentialRampToValueAtTime(bis, t + l); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .006); g.gain.exponentialRampToValueAtTime(.0004, t + l); o.connect(g).connect(ziel); o.start(t); o.stop(t + l + .05); }
  luft(t0, l, v, f, bis = f, q = .7, art = 'bandpass') { const c = this.c, t = c.currentTime + t0, s = c.createBufferSource(), b = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.rausch; s.loop = true; b.type = art; b.Q.value = q; b.frequency.setValueAtTime(f, t); b.frequency.exponentialRampToValueAtTime(bis, t + l); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + Math.min(.04, l * .15)); g.gain.setTargetAtTime(v * .5, t + .05, l * .4); g.gain.setTargetAtTime(0, t + l * .75, l * .10); s.connect(b).connect(g).connect(this.innen); s.start(t, Math.random() * 2); s.stop(t + l + .3); }
  dumpf(t0, v, f = 90) { this.ton(f, t0, .16, v, 'sine', f * .55); this.luft(t0, .05, v * .7, 420, 300, 1); }
  spiele(n) {
    switch (n) {
      case 'tuer_auf': this.luft(0, .32, .30, 3600, 2400); this.luft(.15, 1.4, .055, 900, 600, 1.2); this.dumpf(.03, .30, 120); this.luft(1.55, .30, .16, 3000, 1900); this.dumpf(1.75, .38, 85); break;
      case 'tuer_zu': this.luft(0, .28, .26, 3200, 2200); this.luft(.1, 1.45, .05, 820, 620, 1.2); this.dumpf(1.72, .55, 78); this.dumpf(1.80, .22, 150); this.luft(1.86, .45, .20, 4200, 2600); break;
      case 'warnton': for (let i = 0; i < 4; i++) this.ton(1950, i * .24, .15, .045, 'square'); break;
      case 'senken': this.luft(0, 2.1, .30, 4800, 2600, .5); break; case 'heben': this.luft(0, .25, .16, 2600, 3200); this.ton(128, .1, 2.2, .06, 'sawtooth', 150); break;
      case 'bremse_los': this.luft(0, .55, .34, 4200, 2300, .6); this.dumpf(0, .18, 140); break; case 'feststell': this.luft(0, .9, .42, 5200, 2200, .5); break;
      case 'rampe': this.dumpf(0, .25, 180); this.luft(.3, 2.0, .012, 1400, 900, 3); this.dumpf(2.9, .8, 95); this.ton(610, 2.9, .22, .08, 'triangle', 560); break; case 'rampe_zu': this.dumpf(.1, .3, 170); this.dumpf(2.9, .55, 110); break;
      case 'glocke': this.ton(1318, 0, 1.3, .16); this.ton(2636, 0, .8, .05); this.ton(3560, 0, .35, .03); break; case 'tick': this.luft(0, .018, .20, 2600, 2300, 2.5); break; case 'tack': this.luft(0, .018, .14, 1900, 1700, 2.5); break; case 'schalter': this.luft(0, .022, .12, 3100, 2700, 2); break;
      case 'anlasser': for (let i = 0; i < 6; i++) this.ton(96 + 10 * (i % 2), i * .13, .14, .13, 'sawtooth', 84); this.luft(0, .85, .05, 900, 1300, 2); this.dumpf(.84, .5, 62); this.luft(.84, .6, .12, 500, 260, .6); break; case 'motor_aus': this.dumpf(.05, .32, 60); this.dumpf(.22, .22, 52); this.luft(.1, .5, .05, 700, 200, .8); break;
      case 'gong': this.ton(784, 0, 1.1, .12); this.ton(988, .34, 1.2, .12); this.ton(1568, 0, .5, .02); break; case 'piep': this.ton(2100, 0, .07, .05, 'square'); break; case 'drucker': for (let i = 0; i < 16; i++) this.luft(.05 + i * .055, .04, .10, 2600 + (i % 3) * 300, 2100, 2.2); this.luft(1.0, .14, .22, 3800, 1500, 1.2); break;
      case 'rueckwaerts': for (let i = 0; i < 3; i++) this.ton(1240, i * .8, .38, .05, 'square'); break; case 'rollo': this.ton(142, 0, 2.3, .035, 'sawtooth', 150); this.luft(0, 2.3, .02, 900, 900, 2); break; case 'luke': this.ton(118, 0, .9, .05, 'sawtooth', 126); this.dumpf(.9, .25, 130); break; case 'horn': for (const f of [233, 294, 349]) this.ton(f, 0, .8, .11, 'sawtooth'); break;
      case 'wisch': this.luft(0, .55, .035, 1100, 700, 1.1); this.luft(.72, .55, .035, 750, 1100, 1.1); this.ton(92, 0, 1.4, .020, 'sawtooth', 88); break;
      case 'hupe': for (const [f, v] of [[311, .16], [392, .15], [622, .05]]) { const c = this.c, t = c.currentTime, o = c.createOscillator(), g = c.createGain(), b = c.createBiquadFilter(); o.type = 'sawtooth'; o.frequency.value = f; b.type = 'lowpass'; b.frequency.value = 2100; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .03); g.gain.setValueAtTime(v, t + .62); g.gain.linearRampToValueAtTime(0, t + .74); o.connect(b).connect(g).connect(this.innen); o.start(t); o.stop(t + .8); } break;
    }
  }
}
