// Motorton: Ton des Crossway in der Welt, wie im Sound-Prüfstand.
// Aufgenommen: Motor-Tonband (eigene Cursor-9-Aufnahme, dazu Freesound #831721 Anfahren und #453415 Leerlauf),
// Abrollen innen (#264409), Anlassen (#379386), Abstellen (#379389), Druckluft (#504865); alle Freesound CC0.
// Erzeugt: Wind, Retarder, Verdichter, Türgong, Hupe.
//
// Benutzung:  Motorton.unlock()               bei jedem Tippen (startet den Ton beim ersten Mal)
//             Motorton.update(dt, {on, rpm, load, v, ret, cab})
//             Motorton.air(), .doorOpen(), .doorClose(), .horn(an), .testBeep()
//
// Ausgabe wahlweise direkt (Web Audio) oder über ein <audio>-Element („Medien“). Der zweite Weg gilt am
// iPad als Medienwiedergabe und ist auch bei Stummschaltung hörbar, wenn der direkte Weg stumm bleibt.
(function () {
  'use strict';
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
  };

  // ------------------------------------------------ Motor aus einer Aufnahme (Tonband mit Drehzahl-Notizen)
  const XF = 0.12, SEG = 0.04;
  class Band {
    constructor(ctx, out, buf, notes) {
      this.ctx = ctx; this.buf = buf;
      this.data = buf.getChannelData(0); this.sr = buf.sampleRate;
      this.step = notes.step; this.rpm = notes.rpm;
      this.load = Array.from(notes.load, (c) => +c / 9);
      const v = this.rpm.filter((r) => r > 0);
      this.rmin = Math.min(...v); this.rmax = Math.max(...v);
      // Ende des durchgehend nutzbaren Abschnitts je Stelle; oben etwas Platz lassen, damit über der höchsten
      // Drehzahl der Aufnahmen nicht immer nur das letzte Stück eines Abschnitts passt
      this.end = new Int32Array(this.rpm.length);
      for (let i = this.rpm.length - 1, e = i + 1; i >= 0; i--) { if (!this.rpm[i]) e = i; this.end[i] = e; }
      this.rtop = this.rmax - 0.06 * (this.rmax - this.rmin);
      let e = 0, n = 0;
      for (let i = 0; i < this.rpm.length; i += 3) if (this.rpm[i]) { const s = Math.round(i * this.step * this.sr); for (let k = 0; k < 400 && s + k < this.data.length; k += 4) { e += this.data[s + k] ** 2; n++; } }
      this.gain = clamp(0.12 / Math.sqrt(e / Math.max(1, n) + 1e-9), 0.2, 6);
      // Teile des Tonbands: beim Springen lieber im selben Teil bleiben (gleicher Klang)
      this.part = new Int8Array(this.rpm.length);
      (notes.teile || []).forEach((p, k) => { for (let i = Math.round(p.von / this.step); i < Math.min(this.rpm.length, Math.round(p.bis / this.step)); i++) this.part[i] = p.quelle ?? k; });
      // Schub: Stellen, an denen der Motor in der Aufnahme gezogen hat, klingen dann dunkler und leiser
      this.lp = ctx.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 16000; this.lp.Q.value = 0.5;
      this.out = ctx.createGain(); this.out.gain.value = 0; this.out.connect(this.lp).connect(out);
      this.voice = null; this.R = 600; this.dR = 0; this.L = 0; this.recent = [];
    }
    score(i, R) {
      const j = i + Math.round(0.3 / this.step);
      if (i < 0 || j >= this.rpm.length || this.end[i] <= j) return -1;
      const Rj = Math.max(300, R + clamp(this.dR, -1500, 1500) * 0.3);   // Drehzahl in 0,3 s, wenn sie so weiterläuft
      return Math.abs(Math.log(this.rpm[i] / R)) * 12 + Math.abs(Math.log(this.rpm[j] / Rj)) * 4 + Math.abs(this.load[i] - this.L) * 1.5;
    }
    best(R) {
      if (this.bR !== undefined && Math.abs(this.bR - R) < 3 && Math.abs(this.bL - this.L) < 0.03 && Math.abs(this.bD - this.dR) < 40) return this.bV;
      let b = 1e9;
      for (let i = 0; i < this.rpm.length; i += 2) { const s = this.score(i, R); if (s >= 0 && s < b) b = s; }
      this.bR = R; this.bL = this.L; this.bD = this.dR; this.bV = b;
      return b;
    }
    pick(avoid) {
      const R = clamp(this.R, this.rmin, this.rtop), cand = [];
      const cp = avoid >= 0 ? this.part[clamp(Math.round(avoid / this.step), 0, this.rpm.length - 1)] : -1;
      let b = 1e9;
      for (let i = 0; i < this.rpm.length; i += 2) {
        let s = this.score(i, R);
        if (s < 0) continue;
        if (cp >= 0 && this.part[i] !== cp) s += 0.5;
        s += 0.4 * Math.max(0, 1 - (this.end[i] - i) * this.step);   // lieber Stellen, die länger passen
        cand.push(s, i); if (s < b) b = s;
      }
      const far = (t) => Math.abs(t - avoid) > 0.4 && this.recent.every((r) => Math.abs(t - r) > 0.35);
      let pool = [];
      for (let k = 0; k < cand.length; k += 2) if (cand[k] < b + 0.5 && far(cand[k + 1] * this.step)) pool.push(cand[k + 1]);
      if (!pool.length) for (let k = 0; k < cand.length; k += 2) if (cand[k] <= b) pool.push(cand[k + 1]);
      if (!pool.length) return -1;
      const i = pool[(Math.random() * pool.length) | 0];
      this.recent.push(i * this.step);
      if (this.recent.length > 3) this.recent.shift();
      return i * this.step;
    }
    align(o, p) {         // Zielstelle um höchstens eine Zündperiode verschieben, bis sie zur laufenden passt
      const d = this.data, sr = this.sr, W = Math.round(0.05 * sr), P = Math.round((20 / Math.max(this.R, 400)) * sr);
      const io = Math.round(o * sr), ip = Math.round(p * sr);
      if (io < 0 || io + W >= d.length) return p;
      let best = -Infinity, bd = 0;
      for (let dd = -P; dd <= P; dd += 2) {
        const j = ip + dd;
        if (j < 0 || j + W >= d.length) continue;
        let c = 0, e = 0;
        for (let k = 0; k < W; k += 2) { const q = d[j + k]; c += d[io + k] * q; e += q * q; }
        const s = c / Math.sqrt(e + 1e-9);
        if (s > best) { best = s; bd = dd; }
      }
      return (ip + bd) / sr;
    }
    start(t, p) {
      const ctx = this.ctx, src = ctx.createBufferSource(), g = ctx.createGain();
      src.buffer = this.buf;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + XF);
      src.connect(g).connect(this.out);
      src.start(t, p);
      const old = this.voice;
      if (old) {
        old.g.gain.cancelScheduledValues(t); old.g.gain.setValueAtTime(1, t); old.g.gain.linearRampToValueAtTime(0, t + XF);
        old.src.stop(t + XF + 0.02);
        old.src.onended = () => { old.src.disconnect(); old.g.disconnect(); };
      }
      this.voice = { src, g, pos: p, t0: t, tSched: t, calm: t + 0.3 };
    }
    stopVoice(now) {
      if (!this.voice) return;
      const v = this.voice;
      v.g.gain.cancelScheduledValues(now); v.g.gain.setTargetAtTime(0, now, 0.05); v.src.stop(now + 0.4);
      this.voice = null;
    }
    tick(now, st, dt) {
      if (dt > 0) this.dR += ((st.R - this.R) / dt - this.dR) * Math.min(1, dt * 3);
      this.R = st.R;
      this.L += (st.load - this.L) * Math.min(1, dt * 4);
      const ip = this.voice ? clamp(Math.round(this.voice.pos / this.step), 0, this.rpm.length - 1) : 0;
      const m = this.voice ? Math.max(0, this.load[ip] - this.L) : 0;
      this.lp.frequency.setTargetAtTime(16000 * Math.pow(2, -2.3 * m), now, 0.15);
      this.out.gain.setTargetAtTime(st.on ? (0.75 + 0.35 * this.L) * (1 - 0.3 * m) * this.gain : 0, now, 0.12);
      if (!st.on) { this.stopVoice(now); return; }
      if (!this.voice || this.voice.tSched < now) { const c = this.pick(-1); if (c < 0) { this.stopVoice(now); return; } this.start(now + 0.03, c); }
      let v = this.voice;
      for (let n = 0; n < 12 && v.tSched < now + 0.1; n++) {
        const R = this.R, Rc = clamp(R, this.rmin, this.rtop);
        const i = Math.round(v.pos / this.step), look = i + Math.round(0.2 / this.step);
        const valid = i >= 0 && look < this.rpm.length && this.end[i] > look;
        let jump = !valid;
        if (valid && v.tSched >= v.calm) { const cur = this.score(i, Rc); if (cur < 0 || cur > this.best(Rc) + 2.0) jump = true; }
        if (jump && (v.tSched >= v.t0 + XF || !valid)) {
          const c = this.pick(v.pos);
          if (c < 0) break;
          this.start(v.tSched, valid ? this.align(v.pos, c) : c);
          v = this.voice;
          continue;
        }
        const ii = clamp(i, 0, this.rpm.length - 1);
        const rate = clamp(R / (this.rpm[ii] || R), 0.5, 2);
        v.src.playbackRate.setValueAtTime(rate, v.tSched);
        v.pos += rate * SEG;
        v.tSched += SEG;
      }
    }
  }

  // ------------------------------------------------ kleine WAV-Dateien (Stille, Testton)
  function wav(sr, samples) {
    const n = samples.length, b = new ArrayBuffer(44 + 2 * n), v = new DataView(b);
    const w = (o, t) => { for (let i = 0; i < t.length; i++) v.setUint8(o + i, t.charCodeAt(i)); };
    w(0, 'RIFF'); v.setUint32(4, 36 + 2 * n, true); w(8, 'WAVE'); w(12, 'fmt ');
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, sr, true);
    v.setUint32(28, 2 * sr, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true); w(36, 'data'); v.setUint32(40, 2 * n, true);
    for (let i = 0; i < n; i++) v.setInt16(44 + 2 * i, clamp(samples[i], -1, 1) * 32767, true);
    return URL.createObjectURL(new Blob([b], { type: 'audio/wav' }));
  }
  const silence = () => wav(8000, new Float32Array(4000));
  function beep() {         // zwei kurze Töne wie ein Türgong, 0,8 s
    const sr = 22050, n = Math.round(0.8 * sr), x = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const t = i / sr, k = t < 0.35 ? 0 : 1, tt = t - k * 0.4, f = k ? 784 : 988;
      const env = tt < 0 || tt > 0.32 ? 0 : Math.min(1, tt / 0.01) * Math.min(1, (0.32 - tt) / 0.05);
      x[i] = 0.5 * env * Math.sin(2 * Math.PI * f * t);
    }
    return wav(sr, x);
  }

  // ------------------------------------------------ Ton
  const T = {
    ctx: null, ready: false, weg: store.get('ton-weg', 'direkt') === 'medien' ? 'medien' : 'direkt',
    vol: +store.get('ton-vol', '0.8'), mute: store.get('ton-aus', '0') === '1',
    loaded: { motor: false, luft: false, abrollen: false }, err: '', base: 'ton/', onchange: null,
    band: null, airBuf: null, startBuf: null, stopBuf: null, comp: 0, el: null, msd: null, out: null,
    wasOn: false, startT: -99, offT: -99,
  };

  function mediaEl() {
    if (!T.el) {
      T.el = document.createElement('audio');
      T.el.setAttribute('playsinline', ''); T.el.setAttribute('x-webkit-airplay', 'deny');
      T.el.hidden = true; T.el.loop = true;
      document.body.appendChild(T.el);
    }
    return T.el;
  }
  function playEl() { const el = mediaEl(); if (el.paused) { const p = el.play(); if (p && p.catch) p.catch((e) => { T.err = 'Wiedergabe abgelehnt: ' + e.name; changed(); }); } }
  function route() {
    // direkt: Web Audio an den Lautsprecher, daneben läuft Stille als Medienwiedergabe (iPad: Stummschaltung)
    // medien: Web Audio in einen Strom, den ein <audio>-Element abspielt
    const ctx = T.ctx, el = mediaEl();
    try { T.out.disconnect(); } catch (e) {}
    if (T.weg === 'medien' && ctx.createMediaStreamDestination) {
      if (!T.msd) T.msd = ctx.createMediaStreamDestination();
      T.out.connect(T.msd);
      if (el.srcObject !== T.msd.stream) { el.removeAttribute('src'); el.srcObject = T.msd.stream; }
    } else {
      T.out.connect(ctx.destination);
      if (el.srcObject) el.srcObject = null;
      if (!el.getAttribute('src')) el.src = silence();
    }
    playEl();
  }
  function changed() { if (T.onchange) T.onchange(T.status()); }

  async function load(url) {
    const r = await fetch(T.base + url);
    if (!r.ok) throw new Error(url + ' ' + r.status);
    const ab = await r.arrayBuffer();
    return new Promise((ok, bad) => T.ctx.decodeAudioData(ab, ok, bad));
  }

  T.unlock = function () {
    if (T.ready) { if (T.ctx.state !== 'running') T.ctx.resume(); playEl(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { T.err = 'Dieser Browser kann keinen Ton erzeugen'; changed(); return; }
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) {}
    const ctx = (T.ctx = new AC());
    T.ready = true;
    ctx.resume();
    ctx.addEventListener('statechange', changed);
    const gain = (v = 0) => { const g = ctx.createGain(); g.gain.value = v; return g; };
    const filt = (type, f, q = 0.7) => { const x = ctx.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; };
    const master = (T.master = gain(T.mute ? 0 : T.vol));
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -12; comp.ratio.value = 4;
    T.out = gain(1);
    master.connect(comp).connect(T.out);
    route();
    // Motorweg mit Hörposition
    // Fahrerplatz: Motor hinten, 11 m entfernt: dumpf, mit Dröhnen im Bass
    T.engLp = filt('lowpass', 16000, 0.5); T.engSh = filt('lowshelf', 160); T.engSh.gain.value = 0; T.engG = gain(1);
    T.engLp.connect(T.engSh).connect(T.engG).connect(master);
    // Rauschen für Abrollen, Wind, Retarder, Verdichter
    const len = ctx.sampleRate * 2, nb = ctx.createBuffer(1, len, ctx.sampleRate), nd = nb.getChannelData(0);
    let br = 0;
    for (let i = 0; i < len; i++) { const w = Math.random() * 2 - 1; br = 0.985 * br + 0.015 * w; nd[i] = w * 0.5 + br * 4; }
    T.nb = nb;
    const loop = () => { const s = ctx.createBufferSource(); s.buffer = nb; s.loop = true; s.start(0, Math.random() * 1.5); return s; };
    // Abrollen: Innenaufnahme als Schleife, mit dem Tempo lauter, heller und schneller
    T.rollLp = filt('lowpass', 800, 0.5); T.rollG = gain();
    T.rollLp.connect(T.rollG).connect(master);
    T.windBp = filt('bandpass', 900, 0.5); T.windG = gain(); loop().connect(T.windBp).connect(T.windG).connect(master);
    T.retBp = filt('bandpass', 700, 1.4); T.retG = gain(); loop().connect(T.retBp).connect(T.retG).connect(master);
    const cBp = filt('bandpass', 650, 1.6), cAm = gain(0.5), cLfo = ctx.createOscillator(), cLfoG = gain(0.5);
    cLfo.type = 'square'; cLfo.frequency.value = 10; cLfo.connect(cLfoG).connect(cAm.gain); cLfo.start();
    T.compG = gain(); T.compLfo = cLfo;
    loop().connect(cBp).connect(cAm).connect(T.compG).connect(master);
    // Hupe: zwei Sägezähne, leicht übersteuert
    T.hornG = gain();
    const hLp = filt('lowpass', 2200), hSh = ctx.createWaveShaper(), curve = new Float32Array(256);
    for (let i = 0; i < 256; i++) curve[i] = Math.tanh(2.5 * (i / 127.5 - 1));
    hSh.curve = curve;
    for (const f of [410, 510]) { const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f; o.connect(gain(0.3)).connect(hSh); o.start(); }
    hSh.connect(hLp).connect(T.hornG).connect(master);
    T._gain = gain; T._filt = filt;
    load('druckluft.wav').then((b) => { T.airBuf = b; T.loaded.luft = true; changed(); }).catch((e) => { T.err = 'Druckluft fehlt (' + e.message + ')'; changed(); });
    load('abrollen.wav').then((b) => {
      const s = ctx.createBufferSource(); s.buffer = b; s.loop = true; s.start(0, Math.random() * 10);
      s.connect(T.rollLp); T.rollSrc = s; T.loaded.abrollen = true; changed();
    }).catch(() => {});
    load('anlassen.wav').then((b) => (T.startBuf = b)).catch(() => {});
    load('abstellen.wav').then((b) => (T.stopBuf = b)).catch(() => {});
    Promise.all([load('motor.wav'), fetch(T.base + 'motor.json').then((r) => r.json())])
      .then(([buf, notes]) => { T.band = new Band(ctx, T.engLp, buf, notes); T.loaded.motor = true; changed(); })
      .catch((e) => { T.err = 'Motoraufnahme fehlt (' + e.message + ')'; changed(); });
    changed();
  };

  T.setWeg = function (w) { T.weg = w === 'medien' ? 'medien' : 'direkt'; store.set('ton-weg', T.weg); if (T.ready) route(); changed(); };
  T.setVol = function (v) { T.vol = clamp(v, 0, 1); store.set('ton-vol', String(T.vol)); if (T.master) T.master.gain.setTargetAtTime(T.mute ? 0 : T.vol, T.ctx.currentTime, 0.03); };
  T.setMute = function (m) { T.mute = !!m; store.set('ton-aus', T.mute ? '1' : '0'); if (T.master) T.master.gain.setTargetAtTime(T.mute ? 0 : T.vol, T.ctx.currentTime, 0.03); changed(); };
  T.status = function () {
    return { ready: T.ready, state: T.ctx ? T.ctx.state : 'aus', rate: T.ctx ? T.ctx.sampleRate : 0, weg: T.weg,
      motor: T.loaded.motor, luft: T.loaded.luft, err: T.err, mute: T.mute };
  };
  // Testton über ein einfaches <audio>-Element, ganz ohne Web Audio
  T.testBeep = function () {
    const a = new Audio(beep());
    a.setAttribute('playsinline', '');
    a.volume = 1;
    const p = a.play();
    return p && p.then ? p.then(() => true, (e) => { T.err = 'Testton abgelehnt: ' + e.name; changed(); return false; }) : Promise.resolve(true);
  };

  // ------------------------------------------------ Einzelgeräusche
  T.air = function (o = {}) {
    if (!T.ready || !T.airBuf) return;
    const ctx = T.ctx, t = ctx.currentTime, s = ctx.createBufferSource(), f = T._filt(o.type || 'highpass', o.f || 1200, o.type === 'bandpass' ? 0.6 : 0.7), g = T._gain();
    s.buffer = T.airBuf; s.playbackRate.value = (o.rate || 1) * (0.95 + Math.random() * 0.1);
    const len = o.len || 0.6, v = (o.vol || 0.3) * (T.cab ? 0.8 : 0.6);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + 0.015);
    g.gain.setValueAtTime(v, t + len * 0.45); g.gain.exponentialRampToValueAtTime(0.001, t + len);
    s.connect(f).connect(g).connect(T.master);
    s.start(t, o.off || 0, len + 0.05);
    T.comp = Math.max(T.comp, 5 + 4 * len);        // Verdichter füllt nach
  };
  function clunk(v, delay = 0) {
    const ctx = T.ctx, t = ctx.currentTime + delay, o = ctx.createOscillator(), g = T._gain();
    o.frequency.setValueAtTime(95, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.18);
    g.gain.setValueAtTime(0, ctx.currentTime); g.gain.setValueAtTime(0.5 * v, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.22);
    o.connect(g).connect(T.master); o.start(t); o.stop(t + 0.25);
    const s = ctx.createBufferSource(), f = T._filt('bandpass', 1700, 1.5), g2 = T._gain();
    s.buffer = T.nb; g2.gain.setValueAtTime(0, ctx.currentTime); g2.gain.setValueAtTime(0.35 * v, t); g2.gain.exponentialRampToValueAtTime(0.001, t + 0.06);
    s.connect(f).connect(g2).connect(T.master); s.start(t, Math.random(), 0.08);
  }
  function tone(f, t0, dur, v) {
    const ctx = T.ctx, o = ctx.createOscillator(), g = T._gain(), l = T._filt('lowpass', 2600);
    o.type = 'square'; o.frequency.value = f;
    g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(v, t0 + 0.008); g.gain.setValueAtTime(v, t0 + dur - 0.02); g.gain.linearRampToValueAtTime(0, t0 + dur);
    o.connect(l).connect(g).connect(T.master); o.start(t0); o.stop(t0 + dur + 0.02);
  }
  T.chime = function () { if (!T.ready) return; const t = T.ctx.currentTime; for (let i = 0; i < 3; i++) tone(1180, t + i * 0.34, 0.2, T.cab ? 0.06 : 0.03); };
  // Außenschwenktür: Ventil, Zylinder, am Ende Anschlag
  T.doorOpen = function () { if (!T.ready) return; T.air({ type: 'bandpass', f: 1500, len: 1.1, vol: 0.32, off: 0.2 }); clunk(0.6, 1.25); };
  T.doorClose = function () { if (!T.ready) return; T.chime(); T.air({ type: 'bandpass', f: 1300, len: 1.0, vol: 0.28, off: 0.4 }); clunk(0.9, 1.3); };
  T.release = function () { T.air({ type: 'highpass', f: 1600, len: 0.55, vol: 0.34 }); };     // Haltestellenbremse lösen
  T.brakeAir = function (k) { T.air({ type: 'highpass', f: 1900, len: 0.35 + 0.3 * k, vol: 0.12 + 0.18 * k, off: 0.5 }); };
  function clip(buf, v) {         // Aufnahme einmal abspielen, über den Motorweg (am Fahrerplatz gedämpft)
    if (!T.ready || !buf) return;
    const s = T.ctx.createBufferSource(), g = T._gain(v);
    s.buffer = buf; s.connect(g).connect(T.engLp); s.start();
  }
  T.horn = function (on) { T.hornOn = !!on; if (T.ready) T.hornG.gain.setTargetAtTime(on ? 0.09 : 0, T.ctx.currentTime, 0.012); };

  // ------------------------------------------------ je Bild
  // st: on (Motor läuft), rpm, load 0..1, v in m/s, ret 0..1, cab (Fahrerplatz statt außen), still (nur Pause)
  T.update = function (dt, st) {
    if (!T.ready || T.ctx.state !== 'running') return;
    const ctx = T.ctx, t = ctx.currentTime, kmh = Math.abs(st.v) * 3.6;
    if (st.cab !== T.cab) {
      T.cab = st.cab;
      T.engLp.frequency.setTargetAtTime(st.cab ? 950 : 16000, t, 0.05);
      T.engSh.gain.setTargetAtTime(st.cab ? 5 : 0, t, 0.05);
      T.engG.gain.setTargetAtTime(st.cab ? 0.6 : 1, t, 0.05);
    }
    // Anlassen und Abstellen: Aufnahme spielen, das Tonband setzt nach dem Anspringen ein und pendelt sich ein
    // (still: nur angehalten, z. B. Pause – dann ohne Anlassen und Abstellen)
    if (st.on && !T.wasOn) { const skip = T.quietOff || t - T.offT < 3 || !T.startBuf; T.startT = skip ? t - 9 : t; if (!skip) clip(T.startBuf, 1.3); }
    if (!st.on && T.wasOn) { T.offT = t; T.quietOff = !!st.still; if (!st.still) clip(T.stopBuf, 1.3); }
    T.wasOn = st.on;
    const ts = t - T.startT, on = st.on && ts > 2.6;
    const R = ts < 6 ? Math.max(st.rpm, 600 + 160 * Math.exp(-Math.max(0, ts - 2.6) / 0.9)) : st.rpm;
    if (T.band) T.band.tick(t, { on, R: Math.max(280, R), load: clamp(st.load, 0, 1) }, dt);
    const rp = st.cab ? 1 : 0.45, kv = clamp(kmh / 50, 0, 1.8);
    T.rollG.gain.setTargetAtTime(rp * 3.2 * Math.pow(kv, 1.3), t, 0.12);
    T.rollLp.frequency.setTargetAtTime((st.cab ? 450 : 700) + kmh * (st.cab ? 55 : 90), t, 0.12);
    if (T.rollSrc) T.rollSrc.playbackRate.setTargetAtTime(0.8 + 0.35 * clamp(kmh / 60, 0, 1.3), t, 0.2);
    T.windBp.frequency.setTargetAtTime(500 + kmh * 14, t, 0.1);
    T.windG.gain.setTargetAtTime(rp * 2.4e-6 * kmh * kmh, t, 0.1);
    T.retBp.frequency.setTargetAtTime(480 + kmh * 9, t, 0.1);
    T.retG.gain.setTargetAtTime(0.05 * clamp(st.ret || 0, 0, 1) * clamp(Math.abs(st.v) / 6, 0, 1), t, 0.15);
    T.comp = Math.max(0, T.comp - dt);
    T.compG.gain.setTargetAtTime(T.comp > 0 && st.on ? 0.04 : 0, t, 0.15);
    T.compLfo.frequency.setTargetAtTime(Math.max(5, st.rpm / 60), t, 0.1);
  };

  document.addEventListener('visibilitychange', () => {
    if (!T.ready) return;
    if (document.hidden) { T.ctx.suspend(); if (T.el) T.el.pause(); } else { T.ctx.resume(); playEl(); }
  });
  window.Motorton = T;
})();
