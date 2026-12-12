// Drehzahl- und Lastkurve aus einer Motoraufnahme (Reihensechszylinder, Viertakt) – Fassung für den Browser.
// Gleiches Verfahren wie Sound/werkzeuge/drehzahl.py, nur vorher auf ~2,4 kHz heruntergerechnet (der Motorton
// liegt unter 900 Hz), damit auch ein mehrminütiges Video in wenigen Sekunden durch ist.
// Läuft als Web Worker (postMessage {x, sr}) und unter Node (module.exports.analyse).
'use strict';

const KMAX = 8;
const WK = [1.5, 1, 1, 1, 0.7, 0.6, 0.5, 0.5]; // Grundton zählt etwas mehr

// Tiefpass (gefenstertes Sinc) und jede D-te Probe behalten
function decimate(x, sr, target) {
  const D = Math.max(1, Math.floor(sr / target));
  if (D === 1) return { y: Float64Array.from(x), sr };
  const sr2 = sr / D, fc = Math.min(1000, 0.42 * sr2) / sr, M = 6 * D;
  const h = new Float64Array(2 * M + 1);
  let hs = 0;
  for (let k = -M; k <= M; k++) {
    const s = k === 0 ? 2 * fc : Math.sin(2 * Math.PI * fc * k) / (Math.PI * k);
    const w = 0.42 + 0.5 * Math.cos((Math.PI * k) / M) + 0.08 * Math.cos((2 * Math.PI * k) / M);
    hs += h[k + M] = s * w;
  }
  for (let k = 0; k < h.length; k++) h[k] /= hs;
  const n = Math.floor(x.length / D), y = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const c = i * D;
    let a = 0;
    const k0 = Math.max(-M, -c), k1 = Math.min(M, x.length - 1 - c);
    for (let k = k0; k <= k1; k++) a += h[k + M] * x[c + k];
    y[i] = a;
  }
  return { y, sr: sr2 };
}

// komplexe FFT (Radix 2, an Ort und Stelle)
function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      let t = re[i]; re[i] = re[j]; re[j] = t;
      t = im[i]; im[i] = im[j]; im[j] = t;
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = (-2 * Math.PI) / len, wr = Math.cos(ang), wi = Math.sin(ang), h = len >> 1;
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let k = 0; k < h; k++) {
        const a = i + k, b = a + h;
        const tr = re[b] * cr - im[b] * ci, ti = re[b] * ci + im[b] * cr;
        re[b] = re[a] - tr; im[b] = im[a] - ti;
        re[a] += tr; im[a] += ti;
        const nr = cr * wr - ci * wi;
        ci = cr * wi + ci * wr;
        cr = nr;
      }
    }
  }
}

function maxOf(a) {
  let m = -Infinity;
  for (let i = 0; i < a.length; i++) if (a[i] > m) m = a[i];
  return m;
}
// Median durch Auswahl (Quickselect) statt Sortieren
function median(a) {
  const s = Float64Array.from(a), n = s.length, k = n >> 1;
  if (!n) return 0;
  let l = 0, r = n - 1;
  while (l < r) {
    const p = s[(l + r) >> 1];
    let i = l, j = r;
    while (i <= j) {
      while (s[i] < p) i++;
      while (s[j] > p) j--;
      if (i <= j) { const t = s[i]; s[i] = s[j]; s[j] = t; i++; j--; }
    }
    if (k <= j) r = j; else if (k >= i) l = i; else break;
  }
  return s[k];
}
function pct(a, p) {
  const s = Float64Array.from(a).sort();
  if (!s.length) return 0;
  const r = (p / 100) * (s.length - 1), i = Math.floor(r);
  return i + 1 < s.length ? s[i] + (s[i + 1] - s[i]) * (r - i) : s[i];
}

// kurze Lücken schließen, kurze Inseln entfernen
function clean(ok, n) {
  ok = ok.slice();
  let i = 0;
  while (i < ok.length) {
    let j = i;
    while (j < ok.length && ok[j] === ok[i]) j++;
    if (j - i < n && i > 0 && j < ok.length) for (let k = i; k < j; k++) ok[k] = !ok[k];
    i = j;
  }
  return ok;
}

// Gerade y = a + b·x nach kleinsten Quadraten (nur Einträge mit w)
function fitLine(x, y, w) {
  let n = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
  for (let i = 0; i < x.length; i++) {
    if (w && !w[i]) continue;
    n++; sx += x[i]; sy += y[i]; sxx += x[i] * x[i]; sxy += x[i] * y[i];
  }
  const d = n * sxx - sx * sx;
  if (n < 2 || Math.abs(d) < 1e-12) return [n ? sy / n : 0, 0];
  const b = (n * sxy - sx * sy) / d;
  return [(sy - b * sx) / n, b];
}

function analyse(x, sr, opt = {}, progress = () => {}) {
  const zyl = opt.zyl || 6, rmin = opt.rmin || 450, rmax = opt.rmax || 2300;
  const step = 0.02, win = 0.36, flim = 900, oddw = opt.oddw === undefined ? 2 : opt.oddw,
    offw = opt.offw === undefined ? 0.4 : opt.offw, wk = WK.slice();
  if (opt.wk0 !== undefined) wk[0] = opt.wk0;
  // digitale Stille (Schnittstellen, Anfang/Ende) in 10-ms-Blöcken merken, bevor heruntergerechnet wird
  const B = Math.max(1, Math.round(sr * 0.01)), nb = Math.ceil(x.length / B), blk = new Float64Array(nb);
  for (let b = 0; b < nb; b++) {
    let e = 0;
    const s = b * B, t = Math.min(x.length, s + B);
    for (let i = s; i < t; i++) e += x[i] * x[i];
    blk[b] = 10 * Math.log10(e / Math.max(1, t - s) + 1e-14);
  }
  const blkMax = maxOf(blk);
  const dec = decimate(x, sr, 2400);
  const y = dec.y, fs = dec.sr;
  const hop = Math.round(step * fs), nw = Math.round(win * fs);
  let nfft = 1;
  while (nfft < fs / 0.25) nfft <<= 1;
  const df = fs / nfft, fac = zyl / 2 / 60;
  const f0s = [];
  for (let f = rmin * fac; f < rmax * fac; f += 0.25) f0s.push(f);
  const nc = f0s.length;
  const hann = new Float64Array(nw);
  for (let i = 0; i < nw; i++) hann[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (nw - 1));
  // Stelle i gehört zur Zeit i·step (Fenstermitte), wie die Notizen im Spiel
  const nfr = Math.max(1, Math.floor(y.length / hop));
  const S = new Float32Array(nfr * nc).fill(-9);
  const lvl = new Float64Array(nfr), quiet = new Uint8Array(nfr);
  const re = new Float64Array(nfft), im = new Float64Array(nfft);
  const nb2 = Math.floor(flim / df) + 2, L = new Float64Array(nb2);
  // Tabellen der Teiltonbins je Kandidat
  const onIdx = [], offIdx = [];
  for (let j = 0; j < nc; j++) {
    const kk = Math.min(KMAX, Math.floor(flim / f0s[j]));
    onIdx.push(Int32Array.from({ length: kk }, (_, k) => Math.round(((k + 1) * f0s[j]) / df)));
    offIdx.push(Int32Array.from({ length: kk }, (_, k) => Math.round(((k + 0.5) * f0s[j]) / df)));
  }
  const lo = Math.floor(15 / df), hi = Math.floor(flim / df);
  for (let i = 0; i < nfr; i++) {
    const c = i * hop - (nw >> 1);
    re.fill(0); im.fill(0);
    let e = 0;
    for (let k = 0; k < nw; k++) {
      const v = c + k >= 0 && c + k < y.length ? y[c + k] : 0;
      e += v * v;
      re[k] = v * hann[k];
    }
    lvl[i] = 10 * Math.log10(e / nw + 1e-12);
    // digitale Stille im mittleren Teil des Fensters → Stelle nicht verwenden
    const t0 = i * step - 0.1, t1 = i * step + 0.1;
    for (let b = Math.max(0, Math.floor(t0 / 0.01)); b <= Math.min(nb - 1, Math.floor(t1 / 0.01)); b++) {
      if (blk[b] < blkMax - 70) { quiet[i] = 1; break; }
    }
    if (t0 < 0 || t1 > x.length / sr) quiet[i] = 1;
    fft(re, im);
    for (let k = 0; k < nb2; k++) L[k] = Math.hypot(re[k], im[k]);
    const band = L.subarray(lo, hi);
    if (maxOf(band) <= 0) continue;
    const med = median(band) + 1e-12;
    for (let k = 0; k < nb2; k++) L[k] = Math.log1p(L[k] / med);
    for (let j = 0; j < nc; j++) {
      const oi = onIdx[j], fi = offIdx[j], kk = oi.length;
      let on = 0, off = 0, ws = 0, odd = 0, no = 0, even = 0, ne = 0;
      for (let k = 0; k < kk; k++) {
        const a = L[oi[k]];
        on += a * wk[k]; off += L[fi[k]] * wk[k]; ws += wk[k];
        if (k % 2 === 0) { odd += a; no++; } else { even += a; ne++; }
      }
      odd /= no;
      even = ne ? even / ne : odd;
      // liegen die ungeraden Teiltöne weit unter den geraden, ist der wahre Grundton doppelt so hoch
      S[i * nc + j] = on / ws - (offw * off) / ws - oddw * Math.max(0, even - odd);
    }
    if (i % 50 === 0) progress(0.9 * (i / nfr));
  }
  // Viterbi: Sprünge in der Tonhöhe kosten 40·|Δ ln f| (nur Sprünge bis ±W Kandidaten je Stelle)
  const W = 24, lf = f0s.map(Math.log);
  let D = Float64Array.from(S.subarray(0, nc));
  const back = new Int16Array(nfr * nc);
  const Dn = new Float64Array(nc);
  for (let i = 1; i < nfr; i++) {
    for (let j = 0; j < nc; j++) {
      let best = -Infinity, bk = j;
      for (let q = Math.max(0, j - W); q <= Math.min(nc - 1, j + W); q++) {
        const v = D[q] - 40 * Math.abs(lf[j] - lf[q]);
        if (v > best) { best = v; bk = q; }
      }
      Dn[j] = best + S[i * nc + j];
      back[i * nc + j] = bk;
    }
    D.set(Dn);
  }
  progress(0.95);
  const path = new Int32Array(nfr);
  let bj = 0;
  for (let j = 1; j < nc; j++) if (D[j] > D[bj]) bj = j;
  path[nfr - 1] = bj;
  for (let i = nfr - 1; i > 0; i--) path[i - 1] = back[i * nc + path[i]];
  const conf = new Float64Array(nfr), rpm = new Float64Array(nfr);
  for (let i = 0; i < nfr; i++) {
    conf[i] = S[i * nc + path[i]];
    rpm[i] = f0s[path[i]] / fac;
  }
  // unklare Stellen (kein deutlicher Motorton) und sehr leise Stellen auslassen
  const mc = median(conf), thr = pct(conf, 20) * 0.5 + mc * 0.5, lmax = maxOf(lvl);
  let ok = Array.from({ length: nfr }, (_, i) => conf[i] > Math.min(thr, mc * 0.6) && lvl[i] > lmax - 45 && !quiet[i]);
  ok = clean(ok, 5);
  for (let i = 0; i < nfr; i++) if (quiet[i]) ok[i] = false;
  // Schaltvorgänge auslassen: wo die Drehzahl schneller als ~400 U/min je Sekunde fällt (Hochschalten),
  // samt 40 ms davor und 100 ms danach
  const sm = new Float64Array(nfr);
  for (let i = 0; i < nfr; i++) {
    let a = 0, n = 0;
    for (let k = i - 2; k <= i + 2; k++) if (k >= 0 && k < nfr && ok[k]) { a += rpm[k]; n++; }
    sm[i] = n >= 3 ? a / n : NaN;
  }
  const drop = new Uint8Array(nfr);
  for (let i = 0; i + 3 < nfr; i++) {
    if (sm[i] - sm[i + 3] > 25) for (let k = Math.max(0, i - 2); k < Math.min(nfr, i + 8); k++) drop[k] = 1;
  }
  // Schnitte (Drehzahl springt in 60 ms um mehr als 15 % nach oben – das schafft kein Motor)
  for (let i = 0; i + 3 < nfr; i++) {
    if (ok[i] && ok[i + 3] && rpm[i + 3] > rpm[i] * 1.15) for (let k = Math.max(0, i - 2); k < Math.min(nfr, i + 7); k++) drop[k] = 1;
  }
  for (let i = 0; i < nfr; i++) if (drop[i]) ok[i] = false;
  for (let i = 0; i < nfr; i++) if (!ok[i]) rpm[i] = 0;
  // Last wie bei der Hand-Notierung: 9 beim Hochdrehen unter Zug, 0 im Leerlauf und beim Abfallen, sonst 3
  const load = new Float64Array(nfr);
  const good = [];
  for (let i = 0; i < nfr; i++) if (ok[i]) good.push(i);
  if (good.length > 10) {
    const idle = pct(good.map((i) => rpm[i]), 5);
    const k = Math.round(0.5 / step);
    const lr = good.map((i) => Math.log(rpm[i])), lv = good.map((i) => lvl[i]);
    let coef = fitLine(lr, lv);
    for (let it = 0; it < 4; it++) {
      const res = lr.map((v, q) => lv[q] - (coef[0] + coef[1] * v));
      const p40 = pct(res, 40);
      coef = fitLine(lr, lv, res.map((r) => r < p40));
    }
    for (const i of good) {
      let sl = 0;
      if (i - k >= 0 && i + k < nfr && ok[i - k] && ok[i + k]) sl = (rpm[i + k] - rpm[i - k]) / (2 * k * step);
      const loud = lvl[i] - (coef[0] + coef[1] * Math.log(rpm[i]));
      if (rpm[i] < idle + 70 || sl < -40) load[i] = 0;
      else if (sl > 40 || loud > 4) load[i] = 1;
      else load[i] = 1 / 3;
    }
  }
  progress(1);
  if (opt.debug) opt.debug.S = S, opt.debug.f0s = f0s, opt.debug.nc = nc, opt.debug.conf = conf;
  return {
    step,
    rpm: Array.from(rpm, (r) => Math.round(r)),
    load: Array.from(load, (l) => String(Math.round(l * 9))).join(''),
  };
}

if (typeof module !== 'undefined' && module.exports) module.exports = { analyse, decimate };
if (typeof self !== 'undefined' && typeof window === 'undefined' && typeof module === 'undefined') {
  self.onmessage = (ev) => {
    const { x, sr, opt } = ev.data;
    try {
      const notes = analyse(x, sr, opt || {}, (p) => self.postMessage({ progress: p }));
      self.postMessage({ notes });
    } catch (e) {
      self.postMessage({ error: String((e && e.message) || e) });
    }
  };
}
