// Landschaft für die Probefahrt: hügelige Rundstraße im Thüringer Wald mit drei Orten, Wald, Feldern und sieben Haltestellen.
// Alles selbst erzeugt. Koordinaten wie im Fahrzeug: x Ost, y Nord, z hoch; in three.js wird daraus (x, z, −y).
import * as T from 'three';

export const zufall = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
export const stufe = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const TAU = Math.PI * 2;

// Verlauf der Straße (Meter), geschlossen
const LAUF = [[0, 0], [0, 150], [26, 270], [100, 365], [215, 400], [335, 375], [425, 295], [480, 190], [565, 115], [640, 10], [625, -105], [535, -185], [420, -200], [325, -150], [235, -190], [135, -230], [40, -185], [0, -95]];
const BREIT = 3.1;                 // halbe Fahrbahnbreite

// ------------------------------------------------------------ Straße
export class Strasse {
  constructor() {
    const k = new T.CatmullRomCurve3(LAUF.map(([x, y]) => new T.Vector3(x, y, 0)), true, 'centripetal'); k.arcLengthDivisions = 3000;
    this.L = k.getLength(); const n = this.n = Math.round(this.L / 2.5), p = k.getSpacedPoints(n); this.schritt = this.L / n;
    this.x = new Float32Array(n); this.y = new Float32Array(n); this.z = new Float32Array(n); this.tx = new Float32Array(n); this.ty = new Float32Array(n);
    for (let i = 0; i < n; i++) { this.x[i] = p[i].x; this.y[i] = p[i].y; const s = i / n * TAU; this.z[i] = 9 * Math.sin(s - .6) + 4 * Math.sin(2 * s + 1.1) + 1.7 * Math.sin(5 * s + .4) + 14; }
    for (let i = 0; i < n; i++) { const a = (i + n - 1) % n, b = (i + 1) % n, dx = this.x[b] - this.x[a], dy = this.y[b] - this.y[a], l = Math.hypot(dx, dy); this.tx[i] = dx / l; this.ty[i] = dy / l; }
    // Suchgitter: nächster Straßenpunkt im Umkreis von 100 m
    this.g = 8; this.gx = -200; this.gy = -430; this.gb = 130; this.gh = 130; this.nah = new Int16Array(this.gb * this.gh).fill(-1); const d = new Float32Array(this.gb * this.gh).fill(1e9), r = 13;
    for (let i = 0; i < n; i++) { const cx = Math.floor((this.x[i] - this.gx) / this.g), cy = Math.floor((this.y[i] - this.gy) / this.g); for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) { const u = cx + a, v = cy + b; if (u < 0 || v < 0 || u >= this.gb || v >= this.gh) continue; const q = v * this.gb + u, e = Math.hypot(this.gx + (u + .5) * this.g - this.x[i], this.gy + (v + .5) * this.g - this.y[i]); if (e < d[q]) { d[q] = e; this.nah[q] = i; } } }
  }
  // nächster Ort auf der Straße: s (Weg), quer (rechts positiv), i; oder null, wenn weiter als etwa 100 m
  ort(x, y) {
    const u = Math.floor((x - this.gx) / this.g), v = Math.floor((y - this.gy) / this.g); if (u < 0 || v < 0 || u >= this.gb || v >= this.gh) return null; const m = this.nah[v * this.gb + u]; if (m < 0) return null;
    let best = 1e9, bi = m; for (let k = -5; k <= 5; k++) { const i = (m + k + this.n) % this.n, e = (x - this.x[i]) ** 2 + (y - this.y[i]) ** 2; if (e < best) { best = e; bi = i; } }
    const dx = x - this.x[bi], dy = y - this.y[bi], l = dx * this.tx[bi] + dy * this.ty[bi], quer = dx * this.ty[bi] - dy * this.tx[bi]; return { i: bi, s: ((bi * this.schritt + l) % this.L + this.L) % this.L, quer, z: this.hoehe(bi * this.schritt + l) };
  }
  hoehe(s) { const u = ((s / this.schritt) % this.n + this.n) % this.n, i = Math.floor(u), f = u - i; return mix(this.z[i], this.z[(i + 1) % this.n], f); }
  punkt(s, quer = 0) { const u = ((s / this.schritt) % this.n + this.n) % this.n, i = Math.floor(u), j = (i + 1) % this.n, f = u - i, tx = mix(this.tx[i], this.tx[j], f), ty = mix(this.ty[i], this.ty[j], f), l = Math.hypot(tx, ty); return { x: mix(this.x[i], this.x[j], f) + ty / l * quer, y: mix(this.y[i], this.y[j], f) - tx / l * quer, z: mix(this.z[i], this.z[j], f), kurs: Math.atan2(tx, ty), tx: tx / l, ty: ty / l }; }
}

// ------------------------------------------------------------ Bilder
const leinwand = (b, h, f) => { const c = document.createElement('canvas'); c.width = b; c.height = h; f(c.getContext('2d'), b, h); return c; };
const bildstoff = (c, wdh = true) => { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; if (wdh) t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; return t; };
function rauschen(x, b, h, n, farben, r, g = 1) { const z = zufall(r); for (let i = 0; i < n; i++) { x.fillStyle = farben[Math.floor(z() * farben.length)]; const s = g * (.6 + z() * 1.2), u = z() * b, v = z() * h; for (const du of [0, u < 4 ? b : u > b - 4 ? -b : 0]) for (const dv of [0, v < 4 ? h : v > h - 4 ? -h : 0]) x.fillRect(u + du, v + dv, s, s); } }

const asphaltbild = () => leinwand(512, 1024, (x, b, h) => {
  x.fillStyle = '#64676a'; x.fillRect(0, 0, b, h); rauschen(x, b, h, 26000, ['#5c5f62', '#6c6f72', '#585b5e', '#74777a', '#66696c'], 3, 1.6);
  const v = x.createLinearGradient(0, 0, b, 0); [[0, .16], [.16, .02], [.24, .10], [.32, .02], [.5, .06], [.68, .02], [.76, .10], [.84, .02], [1, .16]].forEach(([a, d]) => v.addColorStop(a, `rgba(30,31,33,${d})`)); x.fillStyle = v; x.fillRect(0, 0, b, h);
  x.strokeStyle = 'rgba(38,39,41,.55)'; x.lineWidth = 2; const z = zufall(8); for (let k = 0; k < 5; k++) { x.beginPath(); let u = z() * b, w = z() * h; x.moveTo(u, w); for (let i = 0; i < 9; i++) { u += (z() - .5) * 46; w += z() * 30; x.lineTo(u, w); } x.stroke(); }
  const m = u => (u + BREIT) / (2 * BREIT) * b; x.fillStyle = 'rgba(236,237,234,.92)'; for (const u of [-2.93, 2.81]) x.fillRect(m(u), 0, 10, h); x.fillRect(m(-.06), 0, 10, h / 3); });
const grasbild = () => leinwand(512, 512, (x, b, h) => { x.fillStyle = '#ffffff'; x.fillRect(0, 0, b, h); rauschen(x, b, h, 24000, ['#e6efdc', '#cfdcc0', '#f6f8ee', '#d9e4c9', '#c2d1b0'], 5, 2.4); });

// Fassaden: 4 × 2 Felder: Fenster, Putz, Tür, Schieferwand | Schieferdach, Ziegeldach, Schaufenster, Holztor
function fassadenbild(nacht) {
  return leinwand(1024, 512, (x) => {
    const F = 256, feld = (i, j, f) => { x.save(); x.translate(i * F, j * F); x.beginPath(); x.rect(0, 0, F, F); x.clip(); f(); x.restore(); }, putz = () => { x.fillStyle = nacht ? '#000' : '#f4f2ec'; x.fillRect(0, 0, F, F); if (!nacht) rauschen(x, F, F, 2600, ['#ece9e1', '#f9f8f4', '#e6e3da'], 9, 2.2); };
    feld(0, 0, () => { putz(); if (nacht) { x.fillStyle = '#ffce86'; x.fillRect(82, 62, 92, 128); x.fillStyle = '#000'; x.fillRect(125, 62, 6, 128); x.fillRect(82, 104, 92, 5); return; } x.fillStyle = '#d3cfc4'; x.fillRect(66, 44, 124, 164); x.fillStyle = '#fbfbf9'; x.fillRect(74, 54, 108, 144); const v = x.createLinearGradient(0, 62, 0, 190); v.addColorStop(0, '#8ea0ad'); v.addColorStop(1, '#3a434a'); x.fillStyle = v; x.fillRect(82, 62, 92, 128); x.fillStyle = 'rgba(240,238,230,.55)'; x.fillRect(82, 62, 20, 128); x.fillRect(154, 62, 20, 128); x.fillStyle = '#fbfbf9'; x.fillRect(124, 54, 8, 144); x.fillRect(74, 102, 108, 7); x.fillStyle = '#b9b4a6'; x.fillRect(62, 204, 132, 9); });
    feld(1, 0, putz);
    feld(2, 0, () => { putz(); if (nacht) return; x.fillStyle = '#cfcabd'; x.fillRect(74, 34, 108, 222); x.fillStyle = '#5a3a22'; x.fillRect(84, 44, 88, 212); x.fillStyle = '#7c5434'; x.fillRect(94, 130, 68, 112); x.fillStyle = '#93a3ad'; x.fillRect(94, 56, 68, 60); x.fillStyle = '#d9d6cc'; x.fillRect(156, 150, 8, 8); });
    const schindel = (f, r, n) => { x.fillStyle = nacht ? '#000' : f[0]; x.fillRect(0, 0, F, F); if (nacht) return; const z = zufall(r), h = F / n, b = F / (n * .9); for (let j = 0; j < n; j++) for (let i = -1; i < n; i++) { x.fillStyle = f[1 + Math.floor(z() * (f.length - 1))]; x.beginPath(); const u = i * b + (j % 2) * b / 2, v = j * h; x.moveTo(u + 1, v); x.lineTo(u + b - 1, v); x.lineTo(u + b - 1, v + h * .7); x.quadraticCurveTo(u + b / 2, v + h * 1.18, u + 1, v + h * .7); x.fill(); } };
    feld(3, 0, () => schindel(['#3b4046', '#565d65', '#4d545b', '#616870', '#525960'], 4, 14)); feld(0, 1, () => schindel(['#33373c', '#4a5057', '#434950', '#525860', '#3e444a'], 6, 16)); feld(1, 1, () => schindel(['#5f2a1c', '#94452f', '#a14e36', '#87402c', '#9b4a33'], 7, 13));
    feld(2, 1, () => { putz(); x.fillStyle = nacht ? '#ffd79a' : '#4d5a63'; x.fillRect(20, 70, 216, 160); if (!nacht) { x.fillStyle = '#7f929e'; x.fillRect(26, 76, 100, 148); x.fillRect(132, 76, 98, 148); x.fillStyle = '#1f6b3b'; x.fillRect(14, 34, 228, 30); } });
    feld(3, 1, () => { x.fillStyle = nacht ? '#000' : '#6b4a2e'; x.fillRect(0, 0, F, F); if (!nacht) { x.fillStyle = '#573a22'; for (let i = 0; i < 9; i++) x.fillRect(i * 30, 0, 4, F); x.fillStyle = '#7d5a3a'; x.fillRect(0, 118, F, 14); } });
  });
}

// ------------------------------------------------------------ Netzbauer für zusammengefasste Bauteile
class Bau {
  constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.i = []; }
  // Viereck a, b, c, d (gegen den Uhrzeiger), Punkte in Weltlage (x, y, z hoch)
  viereck(a, b, c, d, uv, f) { const k = this.p.length / 3, u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]], n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1; for (const [q, w] of [[a, uv[0]], [b, uv[1]], [c, uv[2]], [d, uv[3]]]) { this.p.push(q[0], q[2], -q[1]); this.n.push(n[0] / l, n[2] / l, -n[1] / l); this.u.push(...w); this.c.push(...f); } this.i.push(k, k + 1, k + 2, k, k + 2, k + 3); }
  geometrie() { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(this.u, 2)); g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3)); g.setIndex(this.i); return g; }
}
const FELD = (i, j, a = 0, b = 0, c = 1, d = 1) => { const x = v => (i + .008 + v * .984) / 4, y = v => 1 - (j + 1 - .008 - v * .984) / 2; return [[x(a), y(b)], [x(c), y(b)], [x(c), y(d)], [x(a), y(d)]]; };

function haus(B, o, r) {
  const c = Math.cos(o.kurs), s = Math.sin(o.kurs), W = (u, v, z) => [o.x + u * c + v * s, o.y - u * s + v * c, o.z + z], b = o.b / 2, t = o.t / 2, H = o.stock * 2.75 + .5, f = o.farbe, dh = o.b / 2 * Math.tan(o.neigung), weiss = [1, 1, 1], dach = o.ziegel ? FELD(1, 1) : null;
  const wand = (p, q, n, tuer) => { for (let k = 0; k < n; k++) { const a = k / n, e = (k + 1) / n, P = (w, z) => [mix(p[0], q[0], w), mix(p[1], q[1], w), o.z + z]; B.viereck(P(a, -1.2), P(e, -1.2), P(e, .5), P(a, .5), FELD(1, 0), [f[0] * .62, f[1] * .62, f[2] * .62]); for (let j = 0; j < o.stock; j++) { const tu = tuer && j === 0 && k === (n >> 1), leer = !tu && r() < .08; B.viereck(P(a, .5 + j * 2.75), P(e, .5 + j * 2.75), P(e, .5 + (j + 1) * 2.75), P(a, .5 + (j + 1) * 2.75), tu ? (o.laden ? FELD(2, 1) : FELD(2, 0)) : leer ? FELD(1, 0) : FELD(0, 0), f); } } };
  const nb = Math.max(2, Math.round(o.b / 2.5)), nt = Math.max(2, Math.round(o.t / 2.5)), E = [W(-b, -t, 0), W(b, -t, 0), W(b, t, 0), W(-b, t, 0)];
  wand(E[0], E[1], nb, true); wand(E[1], E[2], nt, false); wand(E[2], E[3], nb, false); wand(E[3], E[0], nt, true);
  // Giebel (Schiefer, wie in der Gegend üblich) und Dach mit Überstand
  for (const v of [-1, 1]) { const uv = FELD(o.schiefer ? 3 : 1, 0), g = o.schiefer ? weiss : f, l = v < 0 ? [W(-b, -t, H), W(b, -t, H)] : [W(b, t, H), W(-b, t, H)], sp = W(0, v * t, H + dh), m = [mix(l[1][0], sp[0], .5), mix(l[1][1], sp[1], .5), mix(l[1][2], sp[2], .5)], m2 = [mix(l[0][0], sp[0], .5), mix(l[0][1], sp[1], .5), mix(l[0][2], sp[2], .5)]; B.viereck(l[0], l[1], m, m2, uv, g); B.viereck(m2, m, sp, sp, uv, g); const fe = (a, q) => { const h0 = H + dh * .12, h1 = H + dh * .12 + 1.9; if (dh > 3) B.viereck(...(v < 0 ? [W(-1.1, -t - .03, h0), W(1.1, -t - .03, h0), W(1.1, -t - .03, h1), W(-1.1, -t - .03, h1)] : [W(1.1, t + .03, h0), W(-1.1, t + .03, h0), W(-1.1, t + .03, h1), W(1.1, t + .03, h1)]), FELD(0, 0, .2, .1, .8, .9), weiss); }; fe(); }
  const ue = .55, vt = t + .45, zu = H - ue * Math.tan(o.neigung), schr = Math.hypot(b + ue, dh + ue * Math.tan(o.neigung)), nu = Math.max(1, Math.round(2 * vt / 3)), nv = Math.max(1, Math.round(schr / 3));
  for (const v of [-1, 1]) for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) { const P = (a, q) => W(v * (b + ue) * (1 - q), v * mix(-vt, vt, a), mix(zu, H + dh, q) + .05); B.viereck(P(i / nu, j / nv), P((i + 1) / nu, j / nv), P((i + 1) / nu, (j + 1) / nv), P(i / nu, (j + 1) / nv), dach || FELD(0, 1), weiss); }
  for (const v of [-1, 1]) { const y0 = v * vt; for (const u of [-1, 1]) { const a = [W(u * (b + ue), y0, zu + .05), W(u * (b + ue), y0, zu - .17), W(0, y0, H + dh - .17), W(0, y0, H + dh + .05)]; B.viereck(...(u * v > 0 ? [a[0], a[3], a[2], a[1]] : a), FELD(1, 0), [.80, .78, .74]); } }
  // Schornstein
  const k = [b * .3, t * .4], kz = H + dh * .62, kh = H + dh + .8, q = .32, C = [W(k[0] - q, k[1] - q, kz), W(k[0] + q, k[1] - q, kz), W(k[0] + q, k[1] + q, kz), W(k[0] - q, k[1] + q, kz)], O = C.map(e => [e[0], e[1], o.z + kh]); for (let i = 0; i < 4; i++) B.viereck(C[i], C[(i + 1) % 4], O[(i + 1) % 4], O[i], FELD(1, 1), [.8, .7, .66]); B.viereck(O[0], O[1], O[2], O[3], FELD(1, 0), [.25, .25, .26]);
}

function kirche(B, o) {
  const c = Math.cos(o.kurs), s = Math.sin(o.kurs), W = (u, v, z) => [o.x + u * c + v * s, o.y - u * s + v * c, o.z + z], f = [.98, .95, .86], w = [1, 1, 1];
  const kasten = (u0, v0, u1, v1, z0, z1, uv, n) => { const E = [[u0, v0], [u1, v0], [u1, v1], [u0, v1]]; for (let i = 0; i < 4; i++) for (let k = 0; k < n; k++) { const a = E[i], b = E[(i + 1) % 4], P = (t, z) => W(mix(a[0], b[0], t), mix(a[1], b[1], t), z); B.viereck(P(k / n, z0), P((k + 1) / n, z0), P((k + 1) / n, z1), P(k / n, z1), uv, f); } };
  kasten(-5, -9, 5, 9, -1.5, 6.5, FELD(0, 0, .2, .05, .8, .95), 4); for (const v of [-1, 1]) { B.viereck(W(v * 5.5, v * -9.4, 6.2), W(v * 5.5, v * 9.4, 6.2), W(0, v * 9.4, 12.2), W(0, v * -9.4, 12.2), FELD(0, 1), w); B.viereck(...(v < 0 ? [W(-5, -9, 6.5), W(5, -9, 6.5), W(0, -9, 12), W(0, -9, 12)] : [W(5, 9, 6.5), W(-5, 9, 6.5), W(0, 9, 12), W(0, 9, 12)]), FELD(1, 0), f); }
  kasten(-3, 8.5, 3, 14.5, -1.5, 9, FELD(1, 0), 1); kasten(-3, 8.5, 3, 14.5, 9, 15, FELD(0, 0, .1, 0, .9, 1), 1); const Z = [[-3.4, 8.1], [3.4, 8.1], [3.4, 14.9], [-3.4, 14.9]], M = Z.map(([u, v]) => [u * .55, 11.5 + (v - 11.5) * .55]);
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; B.viereck(W(...Z[i], 14.9), W(...Z[j], 14.9), W(...M[j], 19), W(...M[i], 19), FELD(0, 1), w); B.viereck(W(...M[i], 19), W(...M[j], 19), W(0, 11.5, 28), W(0, 11.5, 28), FELD(0, 1), w); }
}

// Fichte: gestufte, leicht unregelmäßige Kegel mit hellen Spitzen; Höhe 1
function fichte(seiten, stufen, start) {
  const z = zufall(start), p = [], c = [], n = [], idx = [], ring = (r, h, f, zacke) => { const k = p.length / 3; for (let i = 0; i < seiten; i++) { const w = i / seiten * TAU + h * 9, q = r * (zacke ? .80 + .4 * z() : 1); p.push(Math.cos(w) * q, h, Math.sin(w) * q); n.push(Math.cos(w) * .78, .62, Math.sin(w) * .78); c.push(...f.map(v => v * (.85 + .3 * z()))); } return k; };
  const st = ring(.022, 0, [.16, .11, .07]), so = ring(.018, .12, [.13, .09, .06]); for (let i = 0; i < seiten; i++) { const j = (i + 1) % seiten; idx.push(st + i, so + i, st + j, st + j, so + i, so + j); }
  for (let s = 0; s < stufen; s++) { const t = s / stufen, r = .205 * Math.pow(1 - t, .82) + .012, h0 = .085 + t * .80, h1 = Math.min(1, h0 + 1.55 / stufen * .62 + .05), u = ring(r, h0 - .02, [.050, .105, .055], true), o = ring(r * .16, h1, [.125, .235, .105]); for (let i = 0; i < seiten; i++) { const j = (i + 1) % seiten; idx.push(u + i, o + i, u + j, u + j, o + i, o + j); } }
  const sp = p.length / 3; p.push(0, 1.02, 0); n.push(0, 1, 0); c.push(.16, .29, .13); const l = sp - seiten; for (let i = 0; i < seiten; i++) idx.push(l + i, sp, l + (i + 1) % seiten);
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(n, 3)); g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); g.setIndex(idx); return g;
}
function laubbaum(start) {
  const z = zufall(start), P = [], N = [], C = [], K = [], dazu = (g, m, f) => { const q = g.index ? g.toNonIndexed() : g; const a = q.attributes.position, v = new T.Vector3(), mm = new T.Vector3(); for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i); const h = Math.sin(v.x * 11 + start) * Math.sin(v.y * 13) * Math.sin(v.z * 12 + 1); if (!f.fest) v.multiplyScalar(1 + .16 * h); v.applyMatrix4(m); P.push(v.x, v.y, v.z); mm.set(v.x * 1.4, v.y - .52, v.z * 1.4).normalize(); if (f.fest) mm.set(v.x, 0, v.z).normalize(); N.push(mm.x, mm.y, mm.z); const l = f.fest ? 1 : .62 + .55 * stufe(.30, .95, v.y) + .12 * h; C.push(...f.f.map(e => e * l)); } };
  dazu(new T.CylinderGeometry(.022, .036, .45, 7, 1), new T.Matrix4().makeTranslation(0, .22, 0), { fest: true, f: [.20, .15, .11] }); const gr = [.20 + z() * .06, .36 + z() * .05, .10];
  for (let k = 0; k < 6; k++) { const w = k * 2.4, r = k ? .17 : 0, h = k ? .52 + z() * .24 : .78, s = k ? .20 + z() * .06 : .23; dazu(new T.IcosahedronGeometry(1, 2), new T.Matrix4().makeTranslation(Math.cos(w) * r, h, Math.sin(w) * r).multiply(new T.Matrix4().makeScale(s, s * .86, s)), { f: gr }); }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); return g;
}

// Mensch, schlicht: Kleidung in Farben, 1,72 m hoch
export function mensch(r) {
  const P = [], N = [], C = [], v = new T.Vector3(), nn = new T.Vector3(), dazu = (g, m, f) => { const q = g.index ? g.toNonIndexed() : g, M = new T.Matrix3().getNormalMatrix(m); for (let i = 0; i < q.attributes.position.count; i++) { v.fromBufferAttribute(q.attributes.position, i).applyMatrix4(m); nn.fromBufferAttribute(q.attributes.normal, i).applyMatrix3(M).normalize(); P.push(v.x, v.y, v.z); N.push(nn.x, nn.y, nn.z); C.push(...f); } };
  const W = a => a[Math.floor(r() * a.length)], hose = W([[.05, .07, .13], [.09, .09, .10], [.16, .14, .11], [.03, .03, .04]]), jacke = W([[.45, .08, .07], [.07, .16, .34], [.10, .26, .16], [.55, .42, .10], [.30, .31, .34], [.06, .06, .08], [.42, .20, .32]]), haut = W([[.62, .40, .29], [.68, .47, .36], [.36, .21, .14]]), haar = W([[.05, .035, .025], [.16, .09, .045], [.36, .25, .12], [.40, .39, .38]]);
  const M = (x, y, z, a = 1, b = 1, c = 1, rz = 0) => new T.Matrix4().makeTranslation(x, y, z).multiply(new T.Matrix4().makeRotationZ(rz)).multiply(new T.Matrix4().makeScale(a, b, c));
  for (const s of [-1, 1]) { dazu(new T.CapsuleGeometry(.075, .62, 3, 8), M(s * .088, .45, 0, 1, 1, 1.05), hose); dazu(new T.CapsuleGeometry(.05, .13, 3, 7), M(s * .095, .045, -.045).multiply(new T.Matrix4().makeRotationX(Math.PI / 2)), [.03, .03, .03]); dazu(new T.CapsuleGeometry(.049, .46, 3, 7), M(s * .235, 1.13, 0, 1, 1, 1, s * .10), jacke); dazu(new T.SphereGeometry(.043, 7, 6), M(s * .262, .845, 0), haut); }
  dazu(new T.CapsuleGeometry(.155, .38, 4, 10), M(0, 1.14, 0, 1.12, 1, .74), jacke); dazu(new T.CapsuleGeometry(.050, .06, 2, 7), M(0, 1.46, 0), haut); dazu(new T.SphereGeometry(.102, 12, 10), M(0, 1.60, 0, .92, 1.14, 1), haut); dazu(new T.SphereGeometry(.110, 12, 8, 0, TAU, 0, 1.75), M(0, 1.625, .014, .95, 1.10, 1.02), haar);
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); return g;
}

// ------------------------------------------------------------ Himmel
function himmel() {
  return new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, depthTest: false, fog: false, uniforms: { zenit: { value: new T.Color() }, rand: { value: new T.Color() }, sonne: { value: new T.Vector3(0, 1, 0) }, sonnenfarbe: { value: new T.Color() }, wolken: { value: .5 }, wolkenfarbe: { value: new T.Color(1, 1, 1) }, zeit: { value: 0 }, sterne: { value: 0 } },
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }',
    fragmentShader: `varying vec3 d; uniform vec3 zenit, rand, sonne, sonnenfarbe, wolkenfarbe; uniform float wolken, zeit, sterne;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float n(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1., 0.)), f.x), mix(h(i + vec2(0., 1.)), h(i + 1.), f.x), f.y); }
      float fb(vec2 p) { float a = .5, s = 0.; for (int i = 0; i < 5; i++) { s += a * n(p); p = p * 2.03 + 17.; a *= .5; } return s; }
      void main() { vec3 r = normalize(d); float o = max(r.y, 0.); vec3 c = mix(rand, zenit, pow(o, .55)); float s = max(dot(r, sonne), 0.); c += sonnenfarbe * (pow(s, 900.) * 3. + pow(s, 24.) * .22 + pow(s, 4.) * .08);
        if (r.y > .015) { vec2 p = r.xz / (r.y + .16) * 1.25 + zeit * .004; float w = fb(p + .35 * fb(p * 1.7)); float m = smoothstep(1. - wolken, 1.18 - wolken * .72, w) * smoothstep(.015, .16, r.y); vec3 f = wolkenfarbe * (.78 + .30 * smoothstep(.45, .85, fb(p * 2.1 + 3.))); c = mix(c, f, m * .88); if (sterne > 0.) { vec2 q = floor(r.xz / (r.y + .3) * 160.); c += sterne * (1. - m) * step(.9975, h(q)) * vec3(.8, .85, 1.) * h(q + 7.); } }
        gl_FragColor = vec4(c, 1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
}

// ------------------------------------------------------------ Welt
export class Welt {
  constructor(halte) {
    const st = this.st = new Strasse(), g = this.g = new T.Group(); this.halte = [];
    // Orte entlang der Strecke (Weg von, bis, Name)
    const L = st.L; this.orte = [[-60, 235, 'Probstzella'], [L * .455, L * .455 + 210, 'Unterloquitz'], [L * .800, L * .800 + 215, 'Lichtentanne']]; this.imOrt = s => this.orte.some(([a, b]) => { const q = ((s - a) % L + L) % L; return q < b - a; });
    const wege = [22, 205, L * .255, L * .365, L * .455 + 120, L * .68, L * .80 + 110]; halte.forEach((n, i) => this.halte.push({ name: n, s: wege[i % wege.length] }));
    this.u = { nacht: { value: 0 } }; this.gelaende(); this.fahrbahn(); this.haeuser(); this.baeume(); this.stationen(); this.kleines(); this.fernberge(); this.leuchten();
    this.himmel = himmel(); const hk = new T.Mesh(new T.SphereGeometry(1, 32, 20), this.himmel); hk.frustumCulled = false; hk.renderOrder = -100; this.hk = hk; g.add(hk);
    this.sonne = new T.DirectionalLight(0xffffff, 3); this.sonne.castShadow = true; this.sonne.shadow.mapSize.set(2048, 2048); Object.assign(this.sonne.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 70 }); this.sonne.shadow.bias = -.0005; this.sonne.shadow.normalBias = .018; this.sonne.shadow.radius = 2.2; this.himmelslicht = new T.HemisphereLight(0xffffff, 0x6d675c, 1.9); g.add(this.sonne, this.sonne.target, this.himmelslicht); this.nebel = new T.Fog(0xbfcfde, 90, 1500);
  }
  huegel(x, y) { const mx = x - 310, my = (y - 90) * 1.12, r = Math.hypot(mx, my), w = Math.atan2(my, mx); return 15 + 10 * Math.sin(x / 118 + .7) * Math.cos(y / 141 - .4) + 6 * Math.sin((x + y) / 83) + 3.5 * Math.sin((x - 1.7 * y) / 61 + 2) + 88 * stufe(390, 900, r) * (.72 + .22 * Math.sin(w * 5 + 1) + .13 * Math.sin(w * 11)); }
  wald(x, y) { const r = Math.hypot(x - 310, (y - 90) * 1.12); return Math.sin(x / 97 + 1.3) * Math.sin(y / 83 - .6) + .5 * Math.sin((x + y) / 53) + .30 * Math.sin((x - y) / 31) + 1.3 * stufe(330, 600, r) - .12; }
  // Geländehöhe wie im Netz; auf der Straße die Fahrbahn
  hoehe(x, y, netz = false) { const o = this.st.ort(x, y); if (!o) return this.huegel(x, y); const d = Math.abs(o.quer), h = this.huegel(x, y); if (!netz && d < 4.4) return o.z; if (!netz && d < 13) return o.z - .45 * stufe(4.4, 13, d); return mix(o.z - .45, h, stufe(14, 78, d)); }
  gelaende() {
    const n = 176, a = 10, x0 = -570, y0 = -790, P = new Float32Array(n * n * 3), C = new Float32Array(n * n * 3), U = new Float32Array(n * n * 2), I = new Uint32Array((n - 1) * (n - 1) * 6), F = [[.140, .235, .060], [.165, .265, .075], [.500, .430, .055], [.185, .290, .070], [.210, .165, .110], [.150, .270, .080]]; let k = 0;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = x0 + i * a, y = y0 + j * a, q = j * n + i, o = this.st.ort(x, y), d = o ? Math.abs(o.quer) : 200, w = this.wald(x, y); P.set([x, this.hoehe(x, y, true), -y], q * 3); U.set([x / 7, y / 7], q * 2); const u = Math.floor((x * .92 + y * .39) / 95 + 40), v = Math.floor((y * .92 - x * .39) / 130 + 40), nr = (u * 7 + v * 13 + u * v) % 11, ort = o && this.imOrt(o.s) && d < 70; let f = F[0]; if (!ort && d > 22) f = F[nr % 6]; const b = stufe(.12, .30, w) * (ort ? 0 : 1) * stufe(9, 16, d), s = .86 + .22 * Math.sin(x / 23) * Math.sin(y / 19) + .10 * Math.sin((x + 2 * y) / 9); C.set([mix(f[0], .055, b) * s, mix(f[1], .078, b) * s, mix(f[2], .036, b) * s], q * 3); }
    for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const q = j * n + i; I.set([q, q + 1, q + n + 1, q, q + n + 1, q + n], k); k += 6; }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('color', new T.BufferAttribute(C, 3)); g.setAttribute('uv', new T.BufferAttribute(U, 2)); g.setIndex(new T.BufferAttribute(I, 1)); g.computeVertexNormals(); this.gras = bildstoff(grasbild()); const m = new T.Mesh(g, new T.MeshLambertMaterial({ map: this.gras, vertexColors: true })); m.receiveShadow = true; this.g.add(m);
  }
  // Band entlang der Straße: Spuren = [quer, Höhe über Fahrbahn], von links nach rechts
  band(spuren, uv, farbe, von = 0, bis = this.st.L, teil = 1) {
    const n = Math.max(1, Math.round((bis - von) / (this.st.schritt * teil))), m = spuren.length, P = [], C = [], U = [], I = [], rund = bis - von >= this.st.L - .01; for (let i = 0; i <= n; i++) { const s = von + (bis - von) * i / n, p = this.st.punkt(s); spuren.forEach(([q, h], j) => { P.push(p.x + p.ty * q, p.z + h, -(p.y - p.tx * q)); U.push(...uv(s, q, j, i / n)); C.push(...(typeof farbe === 'function' ? farbe(s, q, j) : farbe)); }); if (i < n) for (let j = 0; j < m - 1; j++) { const a = i * m + j; I.push(a, a + 1, a + m + 1, a, a + m + 1, a + m); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('color', new T.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals(); if (rund) { const N = g.attributes.normal; for (let j = 0; j < m; j++) for (const k of 'xyz') { const f = 'get' + k.toUpperCase(), w = N[f](j) + N[f](n * m + j); N['set' + k.toUpperCase()](j, w / 2); N['set' + k.toUpperCase()](n * m + j, w / 2); } } return g;
  }
  fahrbahn() {
    const st = this.st, per = Math.round(st.L / 12), a = new T.Mesh(this.band([[-BREIT, 0], [0, .035], [BREIT, 0]], (s, q) => [(q + BREIT) / (2 * BREIT), s / st.L * per], [1, 1, 1]), new T.MeshLambertMaterial({ map: this.asphalt = bildstoff(asphaltbild()) })); a.receiveShadow = true; this.strassenstoff = a.material; this.g.add(a);
    const gr = (s, q, j) => { const d = Math.abs(q), o = this.imOrt(s); return d < 4.4 ? (o ? [.200, .195, .185] : [.215, .200, .165]) : [.135, .225, .062]; }, sp = r => [[BREIT, -.004], [4.35, -.05], [4.4, -.055], [8.5, -.28], [15, -1.05]].map(([q, h]) => [r * q, h]);
    for (const r of [-1, 1]) { const q = sp(r); const m = new T.Mesh(this.band(r > 0 ? q : q.reverse(), (s, u) => [s / 7, u / 7], gr), new T.MeshLambertMaterial({ map: this.gras, vertexColors: true })); m.receiveShadow = true; this.g.add(m); }
    // Gehwege in den Orten
    const pf = bildstoff(leinwand(256, 256, x => { x.fillStyle = '#b4b0a8'; x.fillRect(0, 0, 256, 256); const z = zufall(12); for (let j = 0; j < 8; j++) for (let i = -1; i < 4; i++) { const v = 150 + z() * 34; x.fillStyle = `rgb(${v},${v - 3},${v - 9})`; x.fillRect(i * 64 + (j % 2) * 32 + 1, j * 32 + 1, 62, 30); } }));
    for (const [von, bis] of this.orte) for (const r of [-1, 1]) { const q = [[BREIT + .02, -.05], [BREIT + .03, .11], [BREIT + .16, .125], [BREIT + 1.75, .15], [BREIT + 1.77, -.35]].map(([a, h]) => [r * a, h]); const m = new T.Mesh(this.band(r > 0 ? q : q.reverse(), (s, u) => [s / 1.6, u / 1.6], (s, u) => Math.abs(u) < BREIT + .1 ? [.62, .62, .60] : [1, 1, 1], von, bis), new T.MeshLambertMaterial({ map: pf, vertexColors: true })); m.receiveShadow = true; this.g.add(m); }
  }
  haeuser() {
    const B = new Bau(), z = zufall(77), F = [[1, .97, .88], [1, 1, .98], [.98, .90, .70], [.90, .92, .93], [1, .86, .76], [.86, .92, .84], [.96, .93, .80]]; this.bauten = [];
    this.orte.forEach(([von, bis], nr) => { for (const r of [-1, 1]) for (let s = von + 8 + (r > 0 ? 5 : 0); s < bis - 6;) { const b = 7.5 + z() * 2.5, t = 9 + z() * 4, quer = z() < .45, breit = quer ? t : b, m = s + breit / 2; s += breit + 3.5 + z() * 7; const halt = r > 0 && this.halte.some(h => Math.abs(((m - h.s + this.st.L * 1.5) % this.st.L) - this.st.L / 2) < breit / 2 + 9), ab = r * ((quer ? b : t) / 2 + 6.4 + z() * 2.6 + (halt ? 2.4 : 0)), p = this.st.punkt(m, ab); if (z() < .10) continue; if (nr === 2 && r < 0 && Math.abs(m - (von + bis) / 2) < 16) continue; const o = { x: p.x, y: p.y, z: this.st.hoehe(m) - .1, kurs: p.kurs + (r > 0 ? -Math.PI / 2 : Math.PI / 2) + (quer ? Math.PI / 2 : 0) + (z() - .5) * .10, b, t, stock: z() < .62 ? 2 : 1, neigung: .80 + z() * .16, ziegel: z() < .28, schiefer: z() < .66, farbe: F[Math.floor(z() * F.length)], laden: z() < .08 }; haus(B, o, z); this.bauten.push([p.x, p.y, Math.hypot(b, t) / 2 + 1]); } });
    const [v, b] = this.orte[2], p = this.st.punkt((v + b) / 2, -19); kirche(B, { x: p.x, y: p.y, z: this.st.hoehe((v + b) / 2) + .2, kurs: p.kurs + Math.PI / 2 }); this.bauten.push([p.x, p.y, 19]);
    const m = new T.MeshLambertMaterial({ map: bildstoff(fassadenbild(false), false), emissiveMap: bildstoff(fassadenbild(true), false), emissive: new T.Color(0, 0, 0), vertexColors: true, side: T.DoubleSide }); this.fassade = m; const h = new T.Mesh(B.geometrie(), m); h.receiveShadow = false; this.g.add(h);
  }
  frei(x, y, r) { return !this.bauten.some(b => Math.hypot(b[0] - x, b[1] - y) < b[2] + r); }
  baeume() {
    const z = zufall(5), nah = [], fern = [], laub = [], st = this.st, setz = (liste, x, y, h) => liste.push([x, y, this.hoehe(x, y, true) - .15, h, z() * TAU, z()]);
    for (let s = 0; s < st.L; s += 1.45) for (const r of [-1, 1]) { const q = r * (8.6 + Math.pow(z(), 1.5) * 58), p = st.punkt(s + z() * 3, q), ort = this.imOrt(s), o = st.ort(p.x, p.y), d = o ? Math.abs(o.quer) : 99, w = this.wald(p.x, p.y); if (d < 8 || !this.frei(p.x, p.y, 2) || this.halte.some(h => Math.abs(h.s - s) < 12 && r > 0 && d < 12)) continue; if (!ort && w > .16 && d > 9) z() < .90 ? setz(nah, p.x, p.y, 9 + z() * 15) : setz(laub, p.x, p.y, 8 + z() * 6); else if (z() < (ort ? .10 : .028) && d > 12) setz(laub, p.x, p.y, 6 + z() * 7); }
    for (let i = 0; i < 11000 && fern.length < 4300; i++) { const x = -540 + z() * 1700, y = -760 + z() * 1700, o = st.ort(x, y), d = o ? Math.abs(o.quer) : 200; if (d < 62 || this.wald(x, y) < .16) continue; setz(fern, x, y, 12 + z() * 13); }
    const stoff = new T.MeshLambertMaterial({ vertexColors: true }), M = new T.Matrix4(), Q = new T.Quaternion(), H = new T.Vector3(0, 1, 0), F = new T.Color(), stell = (liste, geo, breit) => { for (let t = 0; t < 4; t++) { /* in vier Gebiete teilen, damit die Karte nur Sichtbares zeichnet */ const l = liste.filter(b => (b[0] > 310 ? 1 : 0) + (b[1] > 90 ? 2 : 0) === t); if (!l.length) continue; const m = new T.InstancedMesh(geo, stoff, l.length); l.forEach((b, i) => { M.compose(new T.Vector3(b[0], b[2], -b[1]), Q.setFromAxisAngle(H, b[4]), new T.Vector3(b[3] * breit * (.85 + b[5] * .35), b[3], b[3] * breit * (.85 + b[5] * .35))); m.setMatrixAt(i, M); F.setRGB(.80 + b[5] * .42, .84 + b[5] * .34, .80 + b[5] * .30); m.setColorAt(i, F); }); m.computeBoundingSphere(); this.g.add(m); } };
    stell(nah, fichte(9, 7, 3), 1); stell(fern, fichte(5, 3, 6), 1.12); stell(laub, laubbaum(2), 1); this.zahl = [nah.length, fern.length, laub.length];
  }
  tafel(b, h, f) { return bildstoff(leinwand(b, h, f), false); }
  schild(x, y, z, kurs, breit, hoch, bild, mitte, rund) { const g = rund ? new T.CircleGeometry(breit / 2, 32) : new T.PlaneGeometry(breit, hoch), m = new T.Mesh(g, new T.MeshLambertMaterial({ map: bild, emissive: 0xffffff, emissiveMap: bild, emissiveIntensity: .08 })), r = new T.Mesh(g, this.blech = this.blech || new T.MeshLambertMaterial({ color: 0x8d9194 })), o = new T.Group(); r.rotation.y = Math.PI; r.position.z = -.012; o.add(m, r); o.position.set(x, z + mitte, -y); o.rotation.y = Math.PI - kurs; this.g.add(o); return o; }
  stationen() {
    const pfosten = new T.CylinderGeometry(.035, .035, 1, 10), grau = new T.MeshLambertMaterial({ color: 0x9a9ea1 }), dunkel = new T.MeshLambertMaterial({ color: 0x1b2c57 }), glas = new T.MeshLambertMaterial({ color: 0xbfd4dc, transparent: true, opacity: .28, side: T.DoubleSide, depthWrite: false }), holz = new T.MeshLambertMaterial({ color: 0x8a5f38 }), stab = (x, y, z, h, m = grau, d = 1) => { const s = new T.Mesh(pfosten, m); s.scale.set(d, h, d); s.position.set(x, z + h / 2, -y); this.g.add(s); return s; };
    const hbild = this.tafel(256, 256, x => { x.fillStyle = '#f7d318'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#0c7a3d'; x.beginPath(); x.arc(128, 128, 126, 0, TAU); x.arc(128, 128, 100, 0, TAU, true); x.fill(); x.font = '700 168px Inter, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('H', 128, 138); }), r = zufall(41); this.wartende = [];
    this.halte.forEach((h, nr) => {
      const p = this.st.punkt(h.s, BREIT + .75), z = p.z + .14, seit = (a, q) => ({ x: p.x + p.tx * a + p.ty * q, y: p.y + p.ty * a - p.tx * q }); Object.assign(h, { nr, x: p.x, y: p.y, z: p.z, kurs: p.kurs }); const m = new T.Mesh(this.band([[BREIT + .02, -.05], [BREIT + .03, .13], [BREIT + 2.7, .15], [BREIT + 2.72, -.4]], (s, q) => [s / 1.6, q / 1.6], [.92, .92, .90], h.s - 9, h.s + 6), new T.MeshLambertMaterial({ map: this.gras, vertexColors: true })); m.receiveShadow = true; this.g.add(m);
      const a = seit(3.6, .0); stab(a.x, a.y, z, 2.75); this.schild(a.x, a.y, z, p.kurs + .0, .46, .46, hbild, 2.52, true); const t = this.tafel(512, 128, x => { x.fillStyle = '#ffffff'; x.fillRect(0, 0, 512, 128); x.fillStyle = '#0d2c68'; x.fillRect(0, 0, 110, 128); x.fillStyle = '#fff'; x.font = '700 50px Inter, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('735', 55, 66); x.fillStyle = '#10151c'; x.textAlign = 'left'; let g = 48; x.font = `600 ${g}px Inter, Arial, sans-serif`; while (x.measureText(h.name).width > 375 && g > 20) x.font = `600 ${--g}px Inter, Arial, sans-serif`; x.fillText(h.name, 124, 66); }); this.schild(a.x, a.y, z, p.kurs, .72, .18, t, 2.17);
      // Wartehäuschen
      const o = new T.Group(), b = (w, hh, d, x, y, zz, mm) => { const k = new T.Mesh(new T.BoxGeometry(w, hh, d), mm); k.position.set(x, y, zz); o.add(k); return k; }; b(3.5, .09, 1.55, 0, 2.38, 0, dunkel); for (const x of [-1.68, 1.68]) for (const zz of [-.70, .62]) b(.07, 2.36, .07, x, 1.18, zz, dunkel); b(3.3, 1.95, .02, 0, 1.25, .66, glas); for (const x of [-1.68, 1.68]) b(.02, 1.95, 1.2, x, 1.25, -.04, glas); b(2.4, .05, .36, -.2, .47, .42, holz); for (const x of [-1.2, .8]) b(.05, .46, .3, x, .23, .42, dunkel); const c = seit(-2.6, 1.22); o.position.set(c.x, z, -c.y); o.rotation.y = -p.kurs - Math.PI / 2; this.g.add(o);
      h.leute = []; const n = nr === this.halte.length - 1 ? 1 : 1 + Math.floor(r() * 3); for (let k = 0; k < n; k++) { const f = new T.Mesh(mensch(r), this.haut = this.haut || new T.MeshLambertMaterial({ vertexColors: true })), q = seit(.4 - k * .95 - r() * .4, .35 + r() * .8); f.position.set(q.x, z, -q.y); f.rotation.y = -p.kurs + Math.PI / 2 + (r() - .5) * .9; f.scale.setScalar(.93 + r() * .12); this.g.add(f); h.leute.push(f); }
    });
    // Ortstafeln
    for (const [von, bis, name] of this.orte) for (const [s, q, dreh] of [[von - 4, 5.6, 0], [bis + 4, -5.6, Math.PI]]) { const p = this.st.punkt(s, q), z = this.st.hoehe(s), t = this.tafel(512, 320, x => { x.fillStyle = '#f6c915'; x.fillRect(0, 0, 512, 320); x.strokeStyle = '#111'; x.lineWidth = 9; x.strokeRect(10, 10, 492, 300); x.fillStyle = '#111'; x.textAlign = 'center'; x.font = '700 74px Inter, Arial, sans-serif'; x.fillText(name, 256, 150); x.font = '500 34px Inter, Arial, sans-serif'; x.fillText('Landkreis', 256, 218); x.fillText('Saalfeld-Rudolstadt', 256, 262); }); this.schild(p.x, p.y, z, p.kurs + dreh, 1.0, .625, t, 2.1); for (const d of [-.36, .36]) stab(p.x + p.ty * d, p.y - p.tx * d, z - .5, 2.9); }
  }
  kleines() {
    // Leitpfosten außerorts, Laternen im Ort
    const g = new T.BoxGeometry(.12, 1.05, .10); g.translate(0, .5, 0); const m = new T.MeshLambertMaterial({ map: this.tafel(32, 128, x => { x.fillStyle = '#f2f2ef'; x.fillRect(0, 0, 32, 128); x.fillStyle = '#16181a'; x.fillRect(0, 20, 32, 30); x.fillStyle = '#e9ecee'; x.fillRect(11, 25, 10, 20); }) }), P = [], L = []; for (let s = 0; s < this.st.L; s += 25) if (!this.imOrt(s)) for (const q of [-3.95, 3.95]) if (!this.halte.some(h => Math.abs(h.s - s) < 12 && q > 0)) P.push(this.st.punkt(s, q));
    const M = new T.Matrix4(), i1 = new T.InstancedMesh(g, m, P.length); P.forEach((p, i) => i1.setMatrixAt(i, M.makeRotationY(-p.kurs).setPosition(p.x, p.z - .06, -p.y))); i1.computeBoundingSphere(); this.g.add(i1);
    for (const [von, bis] of this.orte) for (let s = von + 14, k = 0; s < bis; s += 27, k++) L.push(this.st.punkt(s, k % 2 ? 5.05 : -5.05), k % 2 ? 1 : -1);
    const n = L.length / 2, mast = new T.CylinderGeometry(.045, .07, 5.6, 8); mast.translate(0, 2.8, 0); const kopf = new T.BoxGeometry(.9, .09, .24); kopf.translate(-.38, 5.6, 0); this.lampenkopf = new T.MeshLambertMaterial({ color: 0x55595c, emissive: 0xffd9a0, emissiveIntensity: 0 }); const a = new T.InstancedMesh(mast, new T.MeshLambertMaterial({ color: 0x4c5154 }), n), b = new T.InstancedMesh(kopf, this.lampenkopf, n), schein = new T.PlaneGeometry(15, 15); schein.rotateX(-Math.PI / 2); const verlauf = leinwand(128, 128, x => { const v = x.createRadialGradient(64, 64, 2, 64, 64, 63); v.addColorStop(0, 'rgba(255,214,150,.75)'); v.addColorStop(.4, 'rgba(255,196,120,.28)'); v.addColorStop(1, 'rgba(255,190,110,0)'); x.fillStyle = v; x.fillRect(0, 0, 128, 128); }); this.lichtkreis = new T.MeshBasicMaterial({ map: bildstoff(verlauf, false), transparent: true, blending: T.AdditiveBlending, depthWrite: false, opacity: 0, fog: false }); const c = new T.InstancedMesh(schein, this.lichtkreis, n);
    for (let i = 0; i < n; i++) { const p = L[2 * i], r = L[2 * i + 1], w = -p.kurs + (r < 0 ? Math.PI : 0), z = p.z + .1; a.setMatrixAt(i, M.makeRotationY(w).setPosition(p.x, z, -p.y)); b.setMatrixAt(i, M); const q = { x: p.x - p.ty * r * 1.5, y: p.y + p.tx * r * 1.5 }; c.setMatrixAt(i, M.makeRotationY(w).setPosition(q.x, p.z + .10, -q.y)); } for (const x of [a, b, c]) { x.computeBoundingSphere(); this.g.add(x); } c.renderOrder = 5; this.lichtkreise = c;
  }
  fernberge() {
    this.berge = []; for (const [r, h, k, n] of [[1550, 120, 1, 3], [2050, 200, 2, 7], [2700, 290, 3, 11]]) { const P = [], I = [], m = 150; for (let i = 0; i <= m; i++) { const w = i / m * TAU, z = h * (.55 + .20 * Math.sin(w * 3 + n) + .14 * Math.sin(w * 7 + 2 * n) + .07 * Math.sin(w * 17 + n) + .03 * Math.sin(w * 41)); P.push(310 + Math.cos(w) * r, z, -90 + Math.sin(w) * r, 310 + Math.cos(w) * r, -60, -90 + Math.sin(w) * r); if (i < m) { const a = i * 2; I.push(a, a + 1, a + 3, a, a + 3, a + 2); } } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); const b = new T.Mesh(g, new T.MeshBasicMaterial({ side: T.DoubleSide, fog: false })); b.userData.k = k; b.renderOrder = -50 - k; b.material.depthWrite = false; this.g.add(b); this.berge.push(b); }
  }
  leuchten() { this.scheinwerfer = new T.SpotLight(0xfff0dc, 0, 95, .62, .75, 1.1); this.g.add(this.scheinwerfer, this.scheinwerfer.target); }
  // Uhrzeit (Stunden) und Regen 0…1 → Sonne, Himmel, Nebel
  wetter(uhr, regen) {
    const e = Math.sin((uhr - 5.6) / 13.6 * Math.PI) * 56, az = (uhr - 12.4) * 15 * Math.PI / 180, er = Math.max(e, 3) * Math.PI / 180, ri = new T.Vector3(-Math.sin(az) * -Math.cos(er), Math.sin(er), Math.cos(az) * Math.cos(er)); const tag = stufe(-7, 13, e), dae = stufe(-9, 2, e) * (1 - stufe(3, 22, e)), tr = 1 - .62 * regen; this.richtung = ri; this.tag = tag; const M = (a, b, t) => new T.Color(...a).lerp(new T.Color(...b), t);
    const rand = M([.010, .014, .026], [.56, .69, .82], tag).lerp(new T.Color(.86, .46, .27), dae * .62).lerp(new T.Color(.46 * tag + .01, .49 * tag + .012, .52 * tag + .016), regen * .85), zen = M([.003, .005, .013], [.085, .22, .52], tag).lerp(new T.Color(.13, .17, .32), dae * .5).lerp(new T.Color(.30 * tag + .006, .33 * tag + .008, .37 * tag + .01), regen * .9), so = M([1, .46, .20], [1, .93, .82], stufe(2, 26, e)), H = this.himmel.uniforms;
    H.zenit.value.copy(zen); H.rand.value.copy(rand); H.sonne.value.copy(e > -4 ? ri : new T.Vector3(0, -1, 0)); H.sonnenfarbe.value.copy(so).multiplyScalar(tag * (1 - regen)); H.wolken.value = .46 + .42 * regen; H.wolkenfarbe.value.copy(M([.02, .024, .035], [.98, .98, .99], tag).lerp(new T.Color(1, .66, .48), dae * .55).multiplyScalar(1 - .42 * regen)); H.sterne.value = (1 - stufe(0, .35, tag)) * (1 - regen);
    this.sonne.color.copy(so); this.sonne.intensity = 3.1 * stufe(-1, 12, e) * (1 - .93 * regen); this.himmelslicht.color.copy(M([.30, .38, .62], [.88, .93, 1], tag)); this.himmelslicht.groundColor.copy(M([.10, .10, .13], [.42, .42, .36], tag)); this.himmelslicht.intensity = mix(.14, 2.0, tag) * tr * (regen ? 1.25 : 1); this.nebel.color.copy(rand); this.nebel.near = mix(110, 25, regen); this.nebel.far = mix(1650, 620, regen); this.berge.forEach(b => { b.material.color.copy(M([.012, .016, .028], [.13, .20, .24], tag)).lerp(rand, .52 + .15 * b.userData.k + .12 * regen); });
    this.fassade.emissive.setScalar((1 - tag) * .9); this.lampenkopf.emissiveIntensity = (1 - tag) * 2.2; this.lichtkreis.opacity = (1 - tag) * .8; this.lichtkreise.visible = tag < .9; this.strassenstoff.color.setScalar(1 - .34 * regen); this.regen = regen; return tag;
  }
  // Himmel und Sonnenschatten zur Kamera bzw. zum Wagen mitnehmen
  mit(ort, zeit) { this.himmel.uniforms.zeit.value = zeit; this.sonne.target.position.copy(ort); this.sonne.position.copy(ort).addScaledVector(this.richtung, 32); }
}
