// Natur-Karte (256 × 256 m): Berge mit Serpentinenstraße, Hügel, Wälder, ein Fluss durch einen See, zwei Bäche,
// Kiesgrube und Feldwege.
// Alles lässt sich kaputt machen: Bäume umschieben, mit dem Löffel umdrücken oder untergraben,
// liegende Stämme und Findlinge wegschieben, Ufer abgraben.
import { clamp, lerp, smoothstep, fbm, noise2, rng, col, noiseTexture } from './util.js';
import { MAT, SURF } from './terrain.js';
import { mergeGeometries } from './models.js';
import { Excavator, WheelLoader, DumpTruck, ArticulatedDumper } from './vehicles.js';
import { WaterSim } from './water.js';
import { CityBus } from './bus.js';

const G = 9.81;
const HALF = 128;

// ---------------- Gewässer ----------------
const POND = { x: 22, z: 6, rx: 12, rz: 8, depth: 2.2, slope: 0.25, level: -0.6, fx: 0.55, fz: 0.83, speed: 0.1 };
const pondU = (x, z) => Math.hypot((x - POND.x) / POND.rx, (z - POND.z) / POND.rz);
// Mulde mit weichem Übergang zum Ufer (Kosinusform)
const bowl = (u) => 0.5 * (1 + Math.cos(Math.PI * Math.min(1, u)));
function pondProfile(u) {
  if (u < 1) return POND.level - 0.05 - POND.depth * bowl(u);
  return POND.level - 0.05 + (u - 1) * Math.min(POND.rx, POND.rz) * POND.slope;
}

class River {
  constructor(o) {
    Object.assign(this, o); // name, pts, w (halbe Wasserbreite), depth, slope (Uferneigung), l0/l1 (Wasserspiegel), speed, fords
    this.fords = this.fords || [];
    this.sample();
  }
  sample() {
    const P = this.pts;
    const xs = [], zs = [];
    for (let i = 0; i < P.length - 1; i++) {
      const p0 = P[Math.max(0, i - 1)], p1 = P[i], p2 = P[i + 1], p3 = P[Math.min(P.length - 1, i + 2)];
      const n = Math.max(2, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 0.4));
      for (let k = 0; k < n; k++) {
        const t = k / n, t2 = t * t, t3 = t2 * t;
        const cr = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
        xs.push(cr(p0[0], p1[0], p2[0], p3[0]));
        zs.push(cr(p0[1], p1[1], p2[1], p3[1]));
      }
    }
    xs.push(P[P.length - 1][0]);
    zs.push(P[P.length - 1][1]);
    const n = (this.n = xs.length);
    this.x = Float32Array.from(xs);
    this.z = Float32Array.from(zs);
    this.s = new Float32Array(n);
    this.lv = new Float32Array(n);
    this.tx = new Float32Array(n);
    this.tz = new Float32Array(n);
    this.fd = new Float32Array(n); // 1 = Furt: breit, flach, sanfte Ufer
    for (let i = 0; i < n; i++) {
      for (const [fx, fz, fr] of this.fords) this.fd[i] = Math.max(this.fd[i], smoothstep(fr + 4, fr, Math.hypot(xs[i] - fx, zs[i] - fz)));
    }
    for (let i = 1; i < n; i++) this.s[i] = this.s[i - 1] + Math.hypot(xs[i] - xs[i - 1], zs[i] - zs[i - 1]);
    for (let i = 0; i < n; i++) {
      const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1);
      const dx = xs[b] - xs[a], dz = zs[b] - zs[a], l = Math.hypot(dx, dz) || 1;
      this.tx[i] = dx / l;
      this.tz[i] = dz / l;
    }
    // Wasserspiegel: fällt bis zum Teich, im Teich eben, danach weiter
    const total = this.s[n - 1];
    let sIn = -1, sOut = -1;
    for (let i = 0; i < n; i++) {
      if (pondU(xs[i], zs[i]) < 1) {
        if (sIn < 0) sIn = this.s[i];
        sOut = this.s[i];
      }
    }
    for (let i = 0; i < n; i++) {
      const s = this.s[i];
      if (sIn < 0) this.lv[i] = lerp(this.l0, this.l1, s / total);
      else if (s <= sIn) this.lv[i] = lerp(this.l0, POND.level, s / Math.max(1e-3, sIn));
      else if (s <= sOut) this.lv[i] = POND.level;
      else this.lv[i] = lerp(POND.level, this.l1, (s - sOut) / Math.max(1e-3, total - sOut));
    }
    let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
    for (let i = 0; i < n; i++) {
      x0 = Math.min(x0, xs[i]); x1 = Math.max(x1, xs[i]);
      z0 = Math.min(z0, zs[i]); z1 = Math.max(z1, zs[i]);
    }
    this.box = [x0, x1, z0, z1];
    // Raster (4 m) mit den Abschnitten in Reichweite: Abfragen müssen nicht den ganzen Fluss absuchen
    const GC = 4, R = 12;
    this.gx0 = x0 - R; this.gz0 = z0 - R;
    const gw = (this.gw = Math.ceil((x1 - x0 + 2 * R) / GC) + 1), gh = (this.gh = Math.ceil((z1 - z0 + 2 * R) / GC) + 1);
    const cells = Array.from({ length: gw * gh }, () => []);
    for (let i = 0; i < n - 1; i++) {
      const ax = Math.min(xs[i], xs[i + 1]) - R, bx = Math.max(xs[i], xs[i + 1]) + R;
      const az = Math.min(zs[i], zs[i + 1]) - R, bz = Math.max(zs[i], zs[i + 1]) + R;
      for (let cz = Math.floor((az - this.gz0) / GC); cz <= Math.floor((bz - this.gz0) / GC); cz++) {
        for (let cx = Math.floor((ax - this.gx0) / GC); cx <= Math.floor((bx - this.gx0) / GC); cx++) {
          if (cx >= 0 && cz >= 0 && cx < gw && cz < gh) cells[cz * gw + cx].push(i);
        }
      }
    }
    this.cells = cells.map((c) => Int32Array.from(c));
  }
  // Abstand zur Mittellinie, Wasserspiegel und Fließrichtung am nächsten Punkt
  near(x, z, maxD, out) {
    const b = this.box;
    if (x < b[0] - maxD || x > b[1] + maxD || z < b[2] - maxD || z > b[3] + maxD) return false;
    let best = maxD * maxD, bi = -1, bt = 0;
    const X = this.x, Z = this.z;
    let list = null;
    if (maxD <= 12) {
      const cx = Math.floor((x - this.gx0) / 4), cz = Math.floor((z - this.gz0) / 4);
      if (cx < 0 || cz < 0 || cx >= this.gw || cz >= this.gh) return false;
      list = this.cells[cz * this.gw + cx];
    }
    const cnt = list ? list.length : this.n - 1;
    for (let q = 0; q < cnt; q++) {
      const i = list ? list[q] : q;
      const ax = X[i], az = Z[i];
      const ex = x - ax, ez = z - az;
      if (ex * ex + ez * ez > best + 1.2 * Math.sqrt(best) + 0.4) continue;
      const dx = X[i + 1] - ax, dz = Z[i + 1] - az;
      let t = (ex * dx + ez * dz) / (dx * dx + dz * dz || 1e-6);
      t = t < 0 ? 0 : t > 1 ? 1 : t;
      const qx = ax + dx * t - x, qz = az + dz * t - z;
      const d2 = qx * qx + qz * qz;
      if (d2 < best) { best = d2; bi = i; bt = t; }
    }
    if (bi < 0) return false;
    out.d = Math.sqrt(best);
    out.lv = lerp(this.lv[bi], this.lv[bi + 1], bt);
    out.fx = this.tx[bi];
    out.fz = this.tz[bi];
    out.f = lerp(this.fd[bi], this.fd[bi + 1], bt);
    return true;
  }
  // Querschnitt: Sohle als Mulde, darüber die Uferböschung; in der Furt breit und flach
  profile(d, lv, f = 0) {
    const w = lerp(this.w, 3.8, f), depth = lerp(this.depth, 0.38, f), slope = lerp(this.slope, 0.18, f);
    if (d < w) return lv - 0.05 - depth * bowl(d / w);
    return lv - 0.05 + (d - w) * slope;
  }
}

const RIVERS = [
  new River({ name: 'Fluss', pts: [[-6, -128], [-2, -116], [6, -104], [3, -92], [-2, -82], [2, -72], [6, -64], [6, -58], [10, -50], [7, -41], [3, -33], [5, -24], [11, -15], [16, -6], [20, 2], [24, 8], [29, 14], [35, 20], [42, 25], [50, 29], [57, 31], [64, 31], [74, 34], [86, 32], [98, 37], [110, 44], [120, 46], [128, 47]], w: 2.8, depth: 1.2, slope: 0.3, l0: -0.32, l1: -1.0, speed: 0.75, fords: [[4.2, -36, 3], [46, 27, 3]] }),
  new River({ name: 'Bach', pts: [[-128, -34], [-118, -30], [-106, -22], [-94, -24], [-82, -18], [-72, -19], [-64, -16], [-58, -16], [-50, -11], [-41, -14], [-32, -8], [-24, -12], [-15, -6], [-6, -9], [2, -4], [9, -1], [13, 3]], w: 1.2, depth: 0.55, slope: 0.35, l0: -0.22, l1: -0.6, speed: 0.55, fords: [[-3.6, -7.8, 1.5]] }),
  new River({ name: 'Wiesenbach', pts: [[-44, 128], [-40, 116], [-34, 106], [-32, 94], [-26, 84], [-24, 74], [-22, 64], [-22, 57], [-15, 49], [-6, 42], [1, 35], [8, 28], [14, 20], [18, 13]], w: 1.0, depth: 0.45, slope: 0.35, l0: -0.2, l1: -0.6, speed: 0.45, fords: [[5.4, 30.8, 1.5]] }),
];

// Enden am Spielfeldrand: dort laufen Flussbett und Wasser in die Kulisse weiter
const EXITS = [];
for (const r of RIVERS) {
  for (const end of [0, 1]) {
    const i = end ? r.n - 1 : 0;
    if (Math.max(Math.abs(r.x[i]), Math.abs(r.z[i])) < HALF - 0.01) continue; // endet im See
    const s = end ? 1 : -1;
    EXITS.push({ rv: r, x: r.x[i], z: r.z[i], dx: r.tx[i] * s, dz: r.tz[i] * s, lv: r.lv[i], flow: s });
  }
}
// halbe Breite des Flussbetts bis zur Grasnarbe
const corridor = (rv, lv) => rv.w + (0.02 - lv) / rv.slope;

const _nr = { d: 0, lv: 0, fx: 0, fz: 0, f: 0 };
// Gewässer an einer Stelle: tiefstes Profil (Teich, Fluss oder Bach), Spiegel, Strömung
export function waterAt(x, z, maxD = 10, out = {}) {
  out.y = Infinity;
  out.lv = 0; out.fx = 0; out.fz = 0; out.sp = 0;
  const u = pondU(x, z);
  if (u < 2.5) {
    out.y = pondProfile(u);
    out.lv = POND.level;
    out.fx = POND.fx; out.fz = POND.fz; out.sp = POND.speed;
  }
  for (const r of RIVERS) {
    if (!r.near(x, z, maxD, _nr)) continue;
    const y = r.profile(_nr.d, _nr.lv, _nr.f);
    if (y < out.y) {
      out.y = y;
      out.lv = _nr.lv;
      out.fx = _nr.fx; out.fz = _nr.fz;
      out.sp = r.speed * (1 - 0.5 * clamp(_nr.d / r.w, 0, 1));
    }
  }
  return out;
}

// ---------------- Gelände ----------------
const HILLS = [
  { x: -42, z: 36, h: 6.0, r2: 320 },
  { x: 40, z: -40, h: 5.0, r2: 260 },
  { x: -34, z: -40, h: 3.5, r2: 200 },
  { x: 46, z: 50, h: 3.0, r2: 160 },
  { x: -50, z: 6, h: 2.2, r2: 120 },
  { x: 14, z: 46, h: 2.0, r2: 45 },
  { x: 26, z: -24, h: 1.6, r2: 50 },
  // äußerer Ring der großen Karte: Hügel zwischen den Bergen
  { x: -42, z: -100, h: 5.0, r2: 520 },
  { x: 36, z: 102, h: 6.0, r2: 620 },
  { x: 108, z: 14, h: 4.5, r2: 420 },
  { x: -108, z: 22, h: 5.0, r2: 460 },
  { x: 48, z: -108, h: 4.0, r2: 380 },
  { x: -64, z: 118, h: 3.5, r2: 300 },
  { x: 114, z: -34, h: 3.0, r2: 260 },
  { x: 72, z: -42, h: 3.5, r2: 300 },
  { x: -70, z: -52, h: 3.0, r2: 280 },
  { x: 8, z: 96, h: 3.5, r2: 300 },
  { x: -118, z: -122, h: 4.0, r2: 300 },
  { x: 120, z: 120, h: 4.0, r2: 300 },
];

// ---------------- Berge ----------------
const MOUNTAINS = [
  { x: -88, z: 88, h: 22, r: 44, sd: 1, face: Math.atan2(-88, 88), stretch: 0.45 }, // Serpentinenberg: flachere Seite zur Mitte, Straße bis zum Gipfel
  { x: 86, z: -84, h: 24, r: 40, sd: 2 }, // hoher, steiler Berg ohne Weg
  { x: 92, z: 86, h: 11, r: 32, sd: 3 },
  { x: -94, z: -84, h: 13, r: 34, sd: 4 },
];
function mountainH(x, z) {
  let h = 0;
  for (const M of MOUNTAINS) {
    const dx = x - M.x, dz = z - M.z;
    const ext = M.r * (1.2 + (M.stretch || 0));
    if (Math.abs(dx) > ext || Math.abs(dz) > ext) continue;
    const d = Math.hypot(dx, dz);
    // Grate und Rinnen: Radius je Richtung etwas anders
    const a = Math.atan2(dz, dx);
    let rr = M.r * (1 + 0.1 * Math.sin(a * 3 + M.sd) + 0.06 * Math.sin(a * 7 + M.sd * 2));
    // flachere Seite (Straßenseite): dort weiter auslaufend
    if (M.stretch) { const c = Math.max(0, Math.cos(a - M.face)); rr *= 1 + M.stretch * c * c; }
    const u = d / rr;
    if (u >= 1) continue;
    const t = 1 - u;
    let m = M.h * t * t * (3 - 2 * t);
    m *= 0.92 + 0.16 * noise2(x * 0.05 + M.sd * 7, z * 0.05);
    m += 1.1 * t * fbm(x * 0.09 + M.sd, z * 0.09 - M.sd, 3); // felsige, unruhige Oberfläche
    h += m;
  }
  return h;
}
// Gelände ohne Wege, Gewässer und Haufen
function baseHeight(x, z) {
  let h = 0.3 * fbm(x / 20 + 3.3, z / 20 - 1.7, 3) + 0.09 * fbm(x / 6 + 8, z / 6 + 2, 2) + 0.12;
  for (const H of HILLS) h += H.h * Math.exp(-((x - H.x) ** 2 + (z - H.z) ** 2) / H.r2);
  return h + mountainH(x, z);
}

// ---------------- Serpentinenstraße ----------------
// Die Straße steigt gleichmäßig (10 %) und sucht sich dabei am Hang die passende Richtung;
// nach jedem Abschnitt eine Spitzkehre bergauf. Am Gipfel ein ebener Platz.
const ROAD_HW = 2.7, ROAD_BLEND = 6, HAIRPIN_W = 1.6;
const ROAD = (() => {
  const M = MOUNTAINS[0];
  const grade = 0.1, RHO = 7, OFF = -0.8;
  const fa = M.face; // Seite zur Kartenmitte
  const P = (r, th) => [M.x + Math.cos(fa + th) * r, M.z + Math.sin(fa + th) * r];
  const f = (r, th = 0) => { const [x, z] = P(r, th); return baseHeight(x, z); };
  const pts2 = [], wid = [];
  let len = 0;
  const add = (p, w = ROAD_HW) => {
    const q = pts2[pts2.length - 1];
    if (q) len += Math.hypot(p[0] - q[0], p[1] - q[1]);
    pts2.push(p);
    wid.push(w);
  };
  // Zufahrt von außen gerade auf den Hang
  const rOut = M.r * (1 + M.stretch) * 1.02;
  let r = M.r * (1 + M.stretch) * 0.8, dir = 1, th = -0.55;
  for (let q = 0; q <= 10; q++) add(P(lerp(rOut, r, q / 10), th));
  const y0 = f(rOut, th);
  const yAt = () => y0 + grade * len;
  // Abschnitte quer zum Hang, dazwischen Spitzkehren bergauf
  for (let leg = 0; leg < 12 && r - 2 * RHO > 9; leg++) {
    const r1 = r - 2 * RHO;
    // so lang, dass die Straße nach der Kehre wieder auf Hanghöhe ist
    const need = f(r1, 0) + OFF - yAt();
    let L = need / grade - Math.PI * RHO;
    let thEnd = th + dir * Math.max(0.25, L / r);
    thEnd = Math.max(-1.15, Math.min(1.15, thEnd));
    const n = Math.max(2, Math.ceil(Math.abs(thEnd - th) * r / 1.2));
    for (let q = 1; q <= n; q++) add(P(r, lerp(th, thEnd, q / n)));
    th = thEnd;
    // Spitzkehre: Halbkreis nach vorn ausholend, endet 2·RHO weiter oben am Hang
    const er = [Math.cos(fa + th), Math.sin(fa + th)], et = [-Math.sin(fa + th) * dir, Math.cos(fa + th) * dir];
    const C = [M.x + er[0] * (r - RHO), M.z + er[1] * (r - RHO)];
    for (let q = 1; q <= 12; q++) {
      const ph = (Math.PI * q) / 12;
      // Kurvenverbreiterung: in der Kehre braucht ein 12-m-Bus fast die doppelte Fahrbahnbreite
      add([C[0] + RHO * (Math.cos(ph) * er[0] + Math.sin(ph) * et[0]), C[1] + RHO * (Math.cos(ph) * er[1] + Math.sin(ph) * et[1])], ROAD_HW + HAIRPIN_W);
    }
    r = r1;
    dir = -dir;
  }
  // letzter Abschnitt zum Gipfelplatz
  const last = pts2[pts2.length - 1];
  const sm = [M.x + Math.cos(fa) * 4, M.z + Math.sin(fa) * 4];
  for (let q = 1; q <= 8; q++) add([lerp(last[0], sm[0], q / 8), lerp(last[1], sm[1], q / 8)]);
  const pts = [], sA = [];
  let acc = 0;
  for (let q = 0; q < pts2.length; q++) {
    if (q) acc += Math.hypot(pts2[q][0] - pts2[q - 1][0], pts2[q][1] - pts2[q - 1][1]);
    sA.push(acc);
  }
  for (let q = 0; q < pts2.length; q++) {
    // Verbreiterung läuft vor und nach der Kehre über 8 m aus
    let w = wid[q];
    for (let o = 0; o < pts2.length; o++) if (wid[o] > ROAD_HW) w = Math.max(w, wid[o] - (HAIRPIN_W * Math.abs(sA[o] - sA[q])) / 8);
    pts.push([pts2[q][0], pts2[q][1], y0 + grade * sA[q], w]);
  }
  const x = sm[0], z = sm[1], y = pts[pts.length - 1][2];
  // Raster 4 m: Abschnitte in Reichweite
  const GC = 4, R = ROAD_HW + HAIRPIN_W + ROAD_BLEND + 1;
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const p of pts) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); }
  const gx0 = x0 - R, gz0 = z0 - R, gw = Math.ceil((x1 - x0 + 2 * R) / GC) + 1, gh = Math.ceil((z1 - z0 + 2 * R) / GC) + 1;
  const cells = Array.from({ length: gw * gh }, () => []);
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    for (let cz = Math.floor((Math.min(az, bz) - R - gz0) / GC); cz <= Math.floor((Math.max(az, bz) + R - gz0) / GC); cz++) {
      for (let cx = Math.floor((Math.min(ax, bx) - R - gx0) / GC); cx <= Math.floor((Math.max(ax, bx) + R - gx0) / GC); cx++) {
        if (cx >= 0 && cz >= 0 && cx < gw && cz < gh) cells[cz * gw + cx].push(i);
      }
    }
  }
  return { pts, top: y, summit: [x, z], gx0, gz0, gw, gh, cells: cells.map((c) => Int32Array.from(c)), start: pts[0] };
})();
// Straße an einer Stelle: w = Anteil Straße (1 auf der Fahrbahn), y = Fahrbahnhöhe, d = Abstand zur Mitte
const _rd = { w: 0, y: 0, d: 1e9, hw: ROAD_HW };
function roadAt(x, z) {
  const R = ROAD;
  _rd.w = 0; _rd.d = 1e9; _rd.hw = ROAD_HW;
  const cx = Math.floor((x - R.gx0) / 4), cz = Math.floor((z - R.gz0) / 4);
  if (cx < 0 || cz < 0 || cx >= R.gw || cz >= R.gh) return _rd;
  const list = R.cells[cz * R.gw + cx];
  let sw = 0, swy = 0;
  for (let q = 0; q < list.length; q++) {
    const i = list[q], a = R.pts[i], b = R.pts[i + 1];
    const dx = b[0] - a[0], dz = b[1] - a[1];
    let t = ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1e-6);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    const d = Math.hypot(a[0] + dx * t - x, a[1] + dz * t - z);
    const hw = a[3] + (b[3] - a[3]) * t;
    // Abstand relativ zur (verbreiterten) Fahrbahn: d - hw + ROAD_HW
    const dr = d - hw + ROAD_HW;
    if (dr < _rd.d) { _rd.d = dr; _rd.hw = hw; }
    let w = d <= hw ? 1 : 1 - (d - hw) / ROAD_BLEND;
    if (w <= 0) continue;
    w = w * w * (3 - 2 * w);
    sw += w; swy += w * (a[2] + (b[2] - a[2]) * t);
    if (w > _rd.w) _rd.w = w;
  }
  // Gipfelplatz
  const ds = Math.hypot(x - R.summit[0], z - R.summit[1]);
  if (ds < 9 + ROAD_BLEND) {
    let w = ds <= 9 ? 1 : 1 - (ds - 9) / ROAD_BLEND;
    w = w * w * (3 - 2 * w);
    sw += w * 2; swy += w * 2 * R.top;
    if (w > _rd.w) _rd.w = w;
    if (ds < 9) _rd.d = Math.min(_rd.d, 0);
  }
  _rd.y = sw > 0 ? swy / sw : 0;
  return _rd;
}
const HEAPS = [{ x: -6, z: 22, r: 5, h: 2.4 }, { x: 24, z: -32, r: 4, h: 1.8 }, { x: 66, z: -56, r: 5, h: 2.2 }, { x: -60, z: 40, r: 4.5, h: 2.0 }];
const HEAP = HEAPS[0];
const PIT = { x: -30, z: 30, r: 10, floor: 0.4 }; // Kiesgrube in den Hang gegraben
const GRAVELS = [{ x: -32, z: 33, r: 4.5, h: 2.3 }, { x: -24, z: 28, r: 3.2, h: 1.5 }, { x: -34, z: 24, r: 2.6, h: 1.1 }];
const GRAVEL = GRAVELS[0];
// Feldwege (Mittellinien), halbe Breite 1,5 m
const PATHS = [
  [[-8, 4], [-14, 14], [-20, 22], [-25, 25]],
  [[-8, 4], [-6, -8], [-1, -20], [3, -31], [4.2, -36], [6, -42], [14, -48], [26, -50], [36, -46]],
  [[-8, 4], [0, 14], [4, 24], [5.4, 30.8], [12, 36], [26, 36], [38, 34], [46, 27], [52, 20], [56, 12], [72, 4], [90, 8], [104, 0]],
  // zur Serpentinenstraße am Berg im Nordwesten
  [[-25, 25], [-33, 33], [-40, 40], ROAD.start.slice(0, 2)],
  // zum Erdhaufen und zum hohen Berg im Südosten
  [[36, -46], [48, -54], [60, -60], [70, -66]],
  // Südwesten: zum Berg am Bach
  [[-1, -20], [-24, -30], [-46, -42], [-66, -56]],
];
// Abstand zum nächsten Feldweg (nur bis 6 m genau, weiter weg 1e9). Raster 4 m für schnelle Abfragen.
const PSEG = [];
for (const P of PATHS) for (let i = 0; i < P.length - 1; i++) PSEG.push([P[i][0], P[i][1], P[i + 1][0], P[i + 1][1]]);
const PG = (() => {
  const GC = 4, R = 6, n = Math.ceil((2 * HALF) / GC) + 1;
  const cells = Array.from({ length: n * n }, () => []);
  PSEG.forEach(([ax, az, bx, bz], q) => {
    for (let cz = Math.floor((Math.min(az, bz) - R + HALF) / GC); cz <= Math.floor((Math.max(az, bz) + R + HALF) / GC); cz++) {
      for (let cx = Math.floor((Math.min(ax, bx) - R + HALF) / GC); cx <= Math.floor((Math.max(ax, bx) + R + HALF) / GC); cx++) {
        if (cx >= 0 && cz >= 0 && cx < n && cz < n) cells[cz * n + cx].push(q);
      }
    }
  });
  return { GC, n, cells: cells.map((c) => Int32Array.from(c)) };
})();
function pathDist(x, z) {
  const cx = Math.floor((x + HALF) / PG.GC), cz = Math.floor((z + HALF) / PG.GC);
  if (cx < 0 || cz < 0 || cx >= PG.n || cz >= PG.n) return 1e9;
  const list = PG.cells[cz * PG.n + cx];
  let best = 1e9;
  for (let q = 0; q < list.length; q++) {
    const [ax, az, bx, bz] = PSEG[list[q]];
    const dx = bx - ax, dz = bz - az;
    let t = ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    const d = Math.hypot(ax + dx * t - x, az + dz * t - z);
    if (d < best) best = d;
  }
  return best;
}
export const NAT = {
  road: ROAD,
  starts: [[-12, 1, 2.6], [-3, 8, Math.PI], [-16, 8, Math.PI / 2], [-20, -2, Math.PI / 2]],
  fords: RIVERS.flatMap((r) => r.fords),
  pond: POND,
  heap: HEAP,
  gravel: GRAVEL,
  half: HALF,
};

function forestMask(x, z) {
  const nw = smoothstep(-26, -32, z + 5 * noise2(x * 0.08, 3.1)) * smoothstep(-8, -14, x + 5 * noise2(z * 0.08, 7.3));
  const ne = smoothstep(28, 34, x + 5 * noise2(z * 0.07, 1.7)) * smoothstep(-2, -8, z + 5 * noise2(x * 0.07, 5.2));
  const se = smoothstep(36, 42, z + 4 * noise2(x * 0.09, 2.2)) * smoothstep(30, 36, x + 4 * noise2(z * 0.09, 8.1));
  const sw = smoothstep(46, 52, z + 4 * noise2(x * 0.09, 6.6)) * smoothstep(-44, -50, x + 4 * noise2(z * 0.09, 0.4));
  const w = smoothstep(-50, -56, x + 3 * noise2(z * 0.1, 9.9)) * smoothstep(20, 14, Math.abs(z - 4));
  // große Karte: Wald an den Bergflanken und Waldstücke im äußeren Ring
  let mt = 0;
  for (let q = 0; q < MOUNTAINS.length; q++) {
    const M = MOUNTAINS[q], u = Math.hypot(x - M.x, z - M.z) / M.r;
    mt = Math.max(mt, smoothstep(1.15, 0.95, u + 0.1 * noise2(x * 0.08, z * 0.08 + q)) * smoothstep(0.22, 0.4, u));
  }
  const ring = smoothstep(66, 76, Math.max(Math.abs(x), Math.abs(z)));
  const patches = ring * smoothstep(0.08, 0.22, fbm(x * 0.022 + 5.1, z * 0.022 - 3.7, 3));
  return Math.max(nw, ne, se, sw, w, mt, patches);
}

const _wa = {};
export function genNatur(x, z) {
  let h = baseHeight(x, z);
  const e = Math.max(Math.abs(x), Math.abs(z));
  h = lerp(h, 0, smoothstep(HALF - 4.5, HALF - 0.5, e));
  let surf = 0;
  if (forestMask(x, z) > 0.5) surf = SURF.FOREST;
  // Serpentinenstraße: Fahrbahn eben in den Hang geschnitten bzw. aufgeschüttet
  const rd = roadAt(x, z);
  if (rd.w > 0) {
    h = lerp(h, rd.y, rd.w);
    if (rd.d < ROAD_HW) surf = SURF.PATH;
    else if (surf === SURF.FOREST && rd.d < ROAD_HW + 2.5) surf = 0;
  }
  // Kiesgrube: ebene Sohle, in den Hang geschnitten
  const dp = Math.hypot(x - PIT.x, z - PIT.z);
  let pit = 0;
  if (dp < PIT.r + 3 && h > PIT.floor) {
    pit = 1 - smoothstep(PIT.r - 1, PIT.r + 3, dp + 0.8 * noise2(x * 0.4, z * 0.4));
    h = lerp(h, PIT.floor, pit);
    if (pit > 0.5) surf = SURF.SAND; // sandige Grubensohle
  }
  // Feldweg
  const pd = pathDist(x, z);
  if (pd < 1.5 && pit < 0.5) surf = pd < 0.3 ? 0 : SURF.PATH;
  // Flussbett, See und Bäche einschneiden
  const w = waterAt(x, z, 10, _wa);
  let bed = 0;
  if (w.y < h - 0.005) {
    h = w.y;
    if (w.y < w.lv - 0.03) { surf = SURF.BED; bed = 0.15 * smoothstep(w.lv - 0.03, w.lv - 0.2, w.y); }
    else if (w.y < w.lv + 0.5) surf = SURF.SAND;
    else if ((surf === SURF.FOREST || surf === SURF.PATH) && w.y < w.lv + 1.2) surf = 0;
  }
  // Erdhaufen (loser Boden) für den Radlader
  let fill = 0;
  for (const HP of HEAPS) {
    const dh = Math.hypot(x - HP.x, z - HP.z);
    if (dh < HP.r) {
      const f = HP.h * Math.pow(1 - dh / HP.r, 1.15) * (0.92 + 0.08 * fbm(x, z, 1));
      fill += f; h += f;
    }
  }
  let mat = fill ? MAT.SOIL : 0;
  // Kieshaufen in der Grube, loser Kies auf der Grubensohle und auf der Flusssohle
  for (const GR of GRAVELS) {
    const dg = Math.hypot(x - GR.x, z - GR.z);
    if (dg < GR.r) {
      const f = GR.h * Math.pow(1 - dg / GR.r, 1.1) * (0.94 + 0.06 * fbm(x * 1.3, z * 1.3, 1));
      fill += f; h += f; mat = MAT.GRAVEL;
    }
  }
  // verstreuter Kies auf der Grubensohle (Flecken)
  if (pit > 0.6 && !fill) {
    const f = 0.22 * smoothstep(0.05, 0.35, fbm(x * 0.35 + 4, z * 0.35 - 2, 2)) * smoothstep(0.6, 0.9, pit);
    if (f > 0.005) { fill = f; h += f; mat = MAT.GRAVEL; }
  }
  if (bed > 0.01 && !fill) { fill = bed; mat = MAT.GRAVEL; }
  // Fels: in den Bergen dicht unter der Oberfläche, sonst tief unter Lehm
  const mh = mountainH(x, z);
  const rock = clamp(3.0 - mh * 0.45 + 0.6 * noise2(x * 0.09 + 11, z * 0.09 - 4), 0.25, 3.6);
  return { h, surf, fill, fillMat: mat, zone: 0, rock };
}

export function createNaturVehicles(world) {
  const [a, b, c, d] = NAT.starts;
  // Bus unten an der Serpentinenstraße, in Fahrtrichtung bergauf
  const P = ROAD.pts, i0 = Math.min(P.length - 1, 4), q = P[i0], q2 = P[Math.min(P.length - 1, i0 + 3)];
  const bus = new CityBus(world, q[0], q[1], Math.atan2(q2[0] - q[0], q2[1] - q[1]));
  return [new Excavator(world, a[0], a[1], a[2]), new WheelLoader(world, b[0], b[1], b[2]), new DumpTruck(world, c[0], c[1], c[2]), new ArticulatedDumper(world, d[0], d[1], d[2]), bus];
}

// ---------------- Kulisse ----------------
function gridIndex(rows, cols) {
  const idx = [];
  for (let r = 0; r < rows - 1; r++) {
    for (let c = 0; c < cols - 1; c++) {
      const a = r * cols + c, b = a + 1, d = a + cols, e = d + 1;
      idx.push(a, d, b, b, d, e);
    }
  }
  return idx;
}
// Normalen nach oben: Dreiecksreihenfolge bei Bedarf umdrehen
function faceUp(g) {
  g.computeVertexNormals();
  const n = g.attributes.normal;
  let sy = 0;
  for (let i = 0; i < n.count; i++) sy += n.getY(i);
  if (sy < 0) {
    const ix = g.index.array;
    for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
    g.index.needsUpdate = true;
    g.computeVertexNormals();
  }
  return g;
}

const ALONG = [0, 2, 5, 10, 20, 45, 90, 180, 350, 700, 1100];

export function buildNaturScenery(world) {
  const scene = world.scene;
  const R = rng(311);
  const hh = HALF - 0.1, F = 1100, S = 1200;
  // Wiese rund um das Spielfeld, mit Aussparungen für die Flussbetten
  const P = (x, z) => new THREE.Vector2(x, -z);
  const ex = EXITS.map((e) => ({ ...e, C: corridor(e.rv, e.lv) + 0.05 }));
  // Rand ablaufen (N → O → S → W) und für jeden Flussausgang eine Aussparung nach außen einfügen
  const side = (e) => (e.dz < -0.5 ? 0 : e.dx > 0.5 ? 1 : e.dz > 0.5 ? 2 : 3);
  const hole = [];
  const corner = [P(-hh, -hh), P(hh, -hh), P(hh, hh), P(-hh, hh)];
  for (let sd = 0; sd < 4; sd++) {
    hole.push(corner[sd]);
    const list = ex.filter((e) => side(e) === sd).sort((a, b) => (sd === 0 ? a.x - b.x : sd === 1 ? a.z - b.z : sd === 2 ? b.x - a.x : b.z - a.z));
    for (const e of list) {
      if (sd === 0) hole.push(P(e.x - e.C, -hh), P(e.x - e.C, -F), P(e.x + e.C, -F), P(e.x + e.C, -hh));
      else if (sd === 1) hole.push(P(hh, e.z - e.C), P(F, e.z - e.C), P(F, e.z + e.C), P(hh, e.z + e.C));
      else if (sd === 2) hole.push(P(e.x + e.C, hh), P(e.x + e.C, F), P(e.x - e.C, F), P(e.x - e.C, hh));
      else hole.push(P(-hh, e.z + e.C), P(-F, e.z + e.C), P(-F, e.z - e.C), P(-hh, e.z - e.C));
    }
  }
  const sh = new THREE.Shape([P(-S, -S), P(S, -S), P(S, S), P(-S, S)]);
  sh.holes.push(new THREE.Path(hole));
  const gTex = noiseTexture(256, { base: 200, amp: 60, seed: 5 });
  gTex.repeat.set(0.05, 0.05);
  const outer = new THREE.Mesh(new THREE.ShapeGeometry(sh), new THREE.MeshLambertMaterial({ color: col(0x5d7a35), map: gTex }));
  outer.rotation.x = -Math.PI / 2;
  outer.position.y = -0.03;
  outer.receiveShadow = true;
  scene.add(outer);
  // Unterlage: feine Fugen zwischen Spielfeld, Rand und Flussbetten zeigen Wiese statt Himmel
  const ush = new THREE.Shape([P(-S, -S), P(S, -S), P(S, S), P(-S, S)]);
  const ui = HALF - 0.6;
  ush.holes.push(new THREE.Path([P(-ui, -ui), P(ui, -ui), P(ui, ui), P(-ui, ui)]));
  const under = new THREE.Mesh(new THREE.ShapeGeometry(ush), new THREE.MeshBasicMaterial({ color: col(0x45602a) }));
  under.rotation.x = -Math.PI / 2;
  under.position.y = -3;
  scene.add(under);
  // Flussbetten außerhalb des Spielfelds (gleicher Querschnitt wie am Rand)
  const cBed = col(0x4e463a), cSand = col(0xa89a78), cGrass = col(0x5d7a35);
  for (const e of ex) {
    const rv = e.rv, cols = 15, half = e.C;
    const pos = [], clr = [];
    const sx = -e.dz, sz = e.dx; // quer zur Fließrichtung
    for (const a of ALONG) {
      for (let c = 0; c < cols; c++) {
        const d = -half + (2 * half * c) / (cols - 1);
        const y = Math.min(-0.03, rv.profile(Math.abs(d), e.lv));
        pos.push(e.x + e.dx * a + sx * d, y, e.z + e.dz * a + sz * d);
        const k = y < e.lv - 0.03 ? cBed : y < e.lv + 0.4 ? cSand : cGrass;
        clr.push(k.r, k.g, k.b);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(clr, 3));
    g.setIndex(gridIndex(ALONG.length, cols));
    faceUp(g);
    const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true }));
    m.receiveShadow = true;
    scene.add(m);
  }
  // Wald und Baumgruppen rundherum (einfache Formen, weit weg)
  const inCorr = (x, z) => ex.some((e) => {
    const rx = x - e.x, rz = z - e.z;
    const along = rx * e.dx + rz * e.dz, across = Math.abs(rx * -e.dz + rz * e.dx);
    return along > -1 && across < e.C + 3.5;
  });
  const dec = [], con = [];
  for (let i = 0; i < 640; i++) {
    const a = R() * Math.PI * 2, d = HALF + 4 + Math.pow(R(), 1.6) * 240;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    if (inCorr(x, z)) continue;
    // Waldstreifen im Norden und Osten dichter, im Süden Wiese mit einzelnen Bäumen
    if (z > HALF + 8 && R() < 0.55) continue;
    (R() < 0.45 ? con : dec).push([x, z, 0.8 + R() * 0.7, R()]);
  }
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), sc = new THREE.Vector3(), cc = new THREE.Color();
  const decTrunk = new THREE.CylinderGeometry(0.2, 0.32, 3.4, 6).translate(0, 1.7, 0);
  const decCrown = new THREE.IcosahedronGeometry(2.5, 0).translate(0, 4.6, 0);
  const conTrunk = new THREE.CylinderGeometry(0.12, 0.3, 3, 6).translate(0, 1.5, 0);
  const conCrown = new THREE.ConeGeometry(2.1, 8.5, 7).translate(0, 6.2, 0);
  const trunkMat = new THREE.MeshLambertMaterial({ color: col(0x5a4330) });
  const leafMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
  for (const [list, tg, cg] of [[dec, decTrunk, decCrown], [con, conTrunk, conCrown]]) {
    const tm = new THREE.InstancedMesh(tg, trunkMat, list.length);
    const cm = new THREE.InstancedMesh(cg, leafMat, list.length);
    list.forEach(([x, z, s, r], i) => {
      q.setFromAxisAngle(v.set(0, 1, 0), r * 6.28);
      m4.compose(v.set(x, -0.05, z), q, sc.set(s, s * (0.9 + r * 0.3), s));
      tm.setMatrixAt(i, m4);
      cm.setMatrixAt(i, m4);
      const base = cg === conCrown ? col(0x24402a) : col(0x3f6a2c);
      cm.setColorAt(i, cc.copy(base).lerp(cg === conCrown ? col(0x2f4f2c) : col(0x60802e), r));
    });
    // Kulisse liegt außerhalb des Schattenbereichs; Hülle der Einzelgeometrie passt nicht zum ganzen Wald
    tm.frustumCulled = cm.frustumCulled = false;
    scene.add(tm, cm);
  }
  // sanfte Hügel am Horizont
  const hillMat = new THREE.MeshLambertMaterial({ color: col(0x56743a) });
  for (const [x, z, sx, sy, sz] of [[-320, -480, 300, 60, 200], [260, -520, 260, 75, 180], [520, 120, 200, 45, 260], [-520, 200, 240, 55, 220], [80, 560, 320, 40, 160]]) {
    const g = new THREE.SphereGeometry(1, 20, 10, 0, Math.PI * 2, 0, Math.PI / 2);
    g.scale(sx, sy, sz);
    const m = new THREE.Mesh(g, hillMat);
    m.position.set(x, -6, z);
    scene.add(m);
  }
}

// ---------------- Wasseroberfläche ----------------
const WATER_VS = `
attribute vec4 aW; // Höhe, Strömung x/z, Tiefe
attribute float aSed;
varying vec3 vW;
varying vec3 vFlow;
varying float vSed;
#include <fog_pars_vertex>
void main() {
  vec4 wp = modelMatrix * vec4(position.x, aW.x, position.z, 1.0);
  vW = wp.xyz;
  vFlow = aW.yzw;
  vSed = aSed;
  vec4 mvPosition = viewMatrix * wp;
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;
const WATER_FS = `
uniform float uTime;
uniform vec3 uSun;
uniform vec3 uDeep;
uniform vec3 uShallow;
uniform vec3 uSkyTop;
uniform vec3 uSkyHor;
uniform vec3 uFoam;
uniform vec3 uMud;
varying vec3 vW;
varying vec3 vFlow;
varying float vSed;
#include <fog_pars_fragment>
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vn(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float wav(vec2 p) { return vn(p * 1.1) * 0.5 + vn(p * 2.7 + 5.2) * 0.3 + vn(p * 6.3 - 2.7) * 0.2; }
vec2 wgrad(vec2 p) {
  float c = wav(p);
  return vec2(wav(p + vec2(0.06, 0.0)) - c, wav(p + vec2(0.0, 0.06)) - c) / 0.06;
}
void main() {
  float depth = vFlow.z;
  if (depth < 0.004) discard;
  vec2 fl = vFlow.xy;
  // Strömung: zwei versetzte Phasen, damit das Muster nicht verzerrt
  const float C = 2.4;
  float ph0 = fract(uTime / C), ph1 = fract(uTime / C + 0.5);
  float w0 = 1.0 - abs(1.0 - 2.0 * ph0);
  vec2 p = vW.xz;
  vec2 g = wgrad(p * 0.9 - fl * ph0 * C * 0.9) * w0 + wgrad(p * 0.9 - fl * ph1 * C * 0.9 + 3.7) * (1.0 - w0);
  g += wgrad(p * 2.3 + vec2(uTime * 0.13, uTime * 0.07)) * 0.35;
  float spd = length(fl);
  float amp = 0.07 + 0.12 * clamp(spd, 0.0, 1.0);
  vec3 n = normalize(vec3(-g.x * amp, 1.0, -g.y * amp));
  vec3 V = normalize(cameraPosition - vW);
  float F = 0.02 + 0.98 * pow(1.0 - max(dot(n, V), 0.0), 5.0);
  vec3 R = reflect(-V, n);
  vec3 sky = mix(uSkyHor, uSkyTop, pow(clamp(R.y, 0.0, 1.0), 0.6));
  float spec = pow(max(dot(R, uSun), 0.0), 220.0) * 3.0;
  // Licht wird mit der Tiefe geschluckt: flach klar und grünlich, tief dunkel
  vec3 body = mix(uShallow, uDeep, 1.0 - exp(-depth * 1.5));
  float mud = clamp(vSed * 75.0, 0.0, 0.85);
  body = mix(body, uMud, mud);
  body *= 0.75 + 0.35 * max(dot(n, uSun), 0.0);
  // Lichtnetz (Kaustik) auf dem Grund im flachen, klaren Wasser
  vec2 cp = p * 1.7 + g * 0.35;
  float ca = abs(vn(cp + vec2(uTime * 0.31, uTime * 0.17)) - vn(cp * 1.3 - vec2(uTime * 0.23, -uTime * 0.27) + 4.1));
  float caus = pow(1.0 - clamp(ca * 2.2, 0.0, 1.0), 5.0);
  float shallowW = smoothstep(0.03, 0.12, depth) * (1.0 - smoothstep(0.35, 1.1, depth)) * (1.0 - mud);
  body += vec3(0.55, 0.62, 0.5) * caus * shallowW * 0.6;
  // Glitzern: kleine Wellenflächen werfen die Sonne zurück
  float glint = pow(max(dot(R, uSun), 0.0), 40.0) * step(0.86, vn(p * 14.0 + g * 3.0 + uTime * 1.3));
  vec3 c = mix(body, sky, F * 0.85) + vec3(1.0, 0.95, 0.85) * (spec + glint * 1.6);
  float a = mix(0.3, 0.9, smoothstep(0.03, 1.0, depth));
  a = max(a, mud);
  a = max(a, F * 0.9);
  a = max(a, caus * shallowW * 0.5);
  // Schaum: schmaler Saum an der Uferlinie und in schneller Strömung
  float fn = vn(p * 3.2 - fl * ph0 * C * 3.2) * w0 + vn(p * 3.2 - fl * ph1 * C * 3.2 + 1.3) * (1.0 - w0);
  float shore = 1.0 - smoothstep(0.015, 0.07, depth);
  float foam = smoothstep(0.6, 0.85, fn) * (shore * 0.8 + clamp(spd - 0.45, 0.0, 1.0) * 0.8);
  c = mix(c, uFoam, foam * 0.8);
  a = max(a, foam * 0.85);
  a *= smoothstep(0.004, 0.05, depth);
  gl_FragColor = vec4(c, a);
  #include <tonemapping_fragment>
  #include <encodings_fragment>
  #include <fog_fragment>
}`;

const NB8 = [1, 0, -1, 0, 0, 1, 0, -1, 1, 1, -1, -1, 1, -1, -1, 1];
class Water {
  constructor(world) {
    this.world = world;
    const T = world.terrain;
    // Simulation: Startspiegel aus Fluss-, Teich- und Bachprofil
    const w = {};
    this.sim = new WaterSim(T, (x, z) => {
      waterAt(x, z, 8, w);
      return w.y < w.lv - 0.004 ? w.lv : null;
    });
    const sim = this.sim, n = sim.n;
    // Oberfläche in Kacheln (32×32 Zellen): nur Kacheln mit Wasser werden berechnet, hochgeladen und gezeichnet
    const TS = (this.TS = 32), tn = (this.tn = Math.ceil((n - 1) / TS));
    this.tiles = [];
    const idxCache = new Map();
    for (let tj = 0; tj < tn; tj++) {
      for (let ti = 0; ti < tn; ti++) {
        const i0 = ti * TS, j0 = tj * TS, w = Math.min(TS, n - 1 - i0) + 1, h = Math.min(TS, n - 1 - j0) + 1;
        const pos = new Float32Array(w * h * 3);
        for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
          const q = j * w + i;
          pos[q * 3] = sim.x(i0 + i);
          pos[q * 3 + 2] = sim.x(j0 + j);
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        const aW = new THREE.BufferAttribute(new Float32Array(w * h * 4), 4).setUsage(THREE.DynamicDrawUsage);
        const aSed = new THREE.BufferAttribute(new Float32Array(w * h), 1).setUsage(THREE.DynamicDrawUsage);
        g.setAttribute('aW', aW);
        g.setAttribute('aSed', aSed);
        const key = w + 'x' + h;
        if (!idxCache.has(key)) idxCache.set(key, new THREE.BufferAttribute(new Uint16Array(gridIndex(h, w)), 1));
        g.setIndex(idxCache.get(key));
        const cx = sim.x(i0 + (w - 1) / 2), cz = sim.x(j0 + (h - 1) / 2), ext = ((Math.max(w, h) - 1) * sim.c) / 2;
        g.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, 0, cz), Math.hypot(ext * Math.SQRT2, 8));
        this.tiles.push({ i0, j0, w, h, g, aW, aSed, mesh: null });
      }
    }
    // Fortsetzung außerhalb: gerade Strecken bis zum Horizont (fester Spiegel wie am Rand)
    const pos = [], flow = [], sedA = [], idx = [];
    for (const e of EXITS) {
      const rv = e.rv, cols = 9, half = rv.w + 0.2;
      const sx = -e.dz, sz = e.dx;
      const base = pos.length / 3;
      for (const a of ALONG) {
        for (let c = 0; c < cols; c++) {
          const d = -half + (2 * half * c) / (cols - 1);
          pos.push(e.x + e.dx * a + sx * d, e.lv, e.z + e.dz * a + sz * d);
          const sp = rv.speed * (1 - 0.5 * clamp(Math.abs(d) / rv.w, 0, 1)) * e.flow;
          flow.push(e.lv, e.dx * sp, e.dz * sp, e.lv - Math.min(-0.03, rv.profile(Math.abs(d), e.lv)));
          sedA.push(0);
        }
      }
      const gi = gridIndex(ALONG.length, cols);
      for (const k of gi) idx.push(base + k);
    }
    const g2 = new THREE.BufferGeometry();
    g2.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g2.setAttribute('aW', new THREE.Float32BufferAttribute(flow, 4));
    g2.setAttribute('aSed', new THREE.Float32BufferAttribute(sedA, 1));
    g2.setIndex(idx);
    g2.computeBoundingSphere();
    const uniforms = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      uTime: { value: 0 },
      uSun: { value: new THREE.Vector3(0.45, 0.6, 0.35).normalize() },
      uDeep: { value: col(0x1c3434) },
      uShallow: { value: col(0x5c8070) },
      uSkyTop: { value: col(0x6d9bd6) },
      uSkyHor: { value: col(0xc9d8e2) },
      uFoam: { value: col(0xe6ede8) },
      uMud: { value: col(0x7a5a3a) },
    }]);
    this.mat = new THREE.ShaderMaterial({ uniforms, vertexShader: WATER_VS, fragmentShader: WATER_FS, transparent: true, depthWrite: false, fog: true, side: THREE.DoubleSide });
    const mk = (geo) => {
      const m = new THREE.Mesh(geo, this.mat);
      m.renderOrder = 1;
      world.scene.add(m);
      return m;
    };
    for (const t of this.tiles) { t.mesh = mk(t.g); t.mesh.visible = false; }
    mk(g2).frustumCulled = false;
    this.syncT = 0;
    this.t = 0;
    this.syncMesh();
    // Nässe des Bodens als Textur für das Gelände (dunkle, nasse Ufer)
    this.wetData = new Uint8Array(n * n);
    const wt = (this.wetTex = new THREE.DataTexture(this.wetData, n, n, THREE.LuminanceFormat, THREE.UnsignedByteType));
    wt.unpackAlignment = 1;
    wt.magFilter = wt.minFilter = THREE.LinearFilter;
    T.wetTex.value = wt;
    T.wetMap.value.set(sim.half, 1 / sim.c, n, 1);
    this.wetT = 0;
    this.syncWet();
  }
  syncWet() {
    const m = this.sim.moist, o = this.wetData;
    for (let k = 0; k < o.length; k++) o[k] = Math.min(255, m[k] * 255);
    this.wetTex.needsUpdate = true;
  }
  // Wasserspiegel an einer Stelle (null = trocken)
  levelAt(x, z) {
    return this.sim.levelAt(x, z);
  }
  syncMesh(full = true) {
    const sim = this.sim, n = sim.n;
    const { b, d, vx, vz } = sim, sed = sim.sed;
    const cp = this.camPos;
    this.syncN = (this.syncN || 0) + 1;
    for (let ti = 0; ti < this.tiles.length; ti++) {
      const t = this.tiles[ti];
      // große Karte: ferne Kacheln seltener nachführen, ganz ferne (im Dunst) nicht zeichnen
      let dist = 0;
      if (cp) dist = Math.hypot(sim.x(t.i0 + t.w / 2) - cp.x, sim.x(t.j0 + t.h / 2) - cp.z);
      if (!full && dist > 175) { t.mesh.visible = false; continue; }
      if (!full && dist > 45 && (ti + this.syncN) % 8 !== 0 && t.mesh.visible) continue;
      // Kachel ohne Wasser (samt Rand): ausblenden, nichts rechnen
      let any = false;
      const ia = Math.max(0, t.i0 - 1), ib = Math.min(n - 1, t.i0 + t.w), ja = Math.max(0, t.j0 - 1), jb = Math.min(n - 1, t.j0 + t.h);
      for (let j = sim.anyWet(ia, ja, ib, jb) ? ja : jb + 1; j <= jb && !any; j++) {
        const row = j * n;
        for (let i = ia; i <= ib; i++) if (d[row + i] > 0.004) { any = true; break; }
      }
      t.mesh.visible = any;
      if (!any) continue;
      const W = t.aW.array, S = t.aSed.array;
      for (let jj = 0, q = 0; jj < t.h; jj++) {
        const j = t.j0 + jj;
        for (let ii = 0; ii < t.w; ii++, q++) {
          const i = t.i0 + ii, k = j * n + i;
          const dk = d[k];
          const wet = dk > 0.004;
          let y = b[k] + dk;
          if (!wet) {
            // Trockener Randpunkt: Wasserfläche flach ins Ufer verlängern, das Gelände schneidet sie ab
            // (sonst ziehen sich schräge Wasserfetzen die Böschung hinauf)
            let lv = -1e9;
            for (let e = 0; e < 8; e++) {
              const ni = i + NB8[e * 2], nj = j + NB8[e * 2 + 1];
              if (ni < 0 || nj < 0 || ni >= n || nj >= n) continue;
              const m = nj * n + ni;
              if (d[m] > 0.004 && b[m] + d[m] > lv) lv = b[m] + d[m];
            }
            y = lv > -1e8 ? Math.min(b[k] - 0.12, lv - 0.03) : b[k] - 0.12;
          }
          W[q * 4] = y;
          W[q * 4 + 1] = vx[k];
          W[q * 4 + 2] = vz[k];
          W[q * 4 + 3] = wet ? dk : 0;
          S[q] = sed[k];
        }
      }
      t.aW.needsUpdate = true;
      t.aSed.needsUpdate = true;
    }
  }
  update(dt) {
    this.t += dt;
    this.mat.uniforms.uTime.value = this.t;
    // Oberfläche mit höchstens 20 Hz nachführen (spart Rechenzeit und Grafikspeicher-Uploads)
    this.syncT -= dt;
    if (this.sim.update(dt) && this.syncT <= 0) { this.syncT = 0.05; this.syncMesh(false); }
    this.wetT -= dt;
    if (this.wetT <= 0) { this.wetT = 0.3; this.syncWet(); }
  }
}

// ---------------- Bäume und Findlinge ----------------
function jitterGeo(g, amt, seed, squash = 1) {
  const r = rng(seed);
  const p = g.attributes.position;
  const seen = new Map();
  for (let i = 0; i < p.count; i++) {
    const key = `${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)}`;
    let o = seen.get(key);
    if (!o) { o = [(r() - 0.5) * amt, (r() - 0.5) * amt * squash, (r() - 0.5) * amt]; seen.set(key, o); }
    p.setXYZ(i, p.getX(i) + o[0], p.getY(i) + o[1], p.getZ(i) + o[2]);
  }
  g.computeVertexNormals();
  return g;
}
// Laubbüschel: dunkler unten, heller oben
function shade(g, y0, y1, lo = 0.62, hi = 1.12) {
  const p = g.attributes.position, c = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const t = clamp((p.getY(i) - y0) / (y1 - y0), 0, 1);
    const v = lo + (hi - lo) * t;
    c[i * 3] = c[i * 3 + 1] = c[i * 3 + 2] = v;
  }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  return g;
}
function branch(x0, y0, z0, x1, y1, z1, r0, r1) {
  const dx = x1 - x0, dy = y1 - y0, dz = z1 - z0, l = Math.hypot(dx, dy, dz);
  const g = new THREE.CylinderGeometry(r1, r0, l, 5).translate(0, l / 2, 0);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(dx / l, dy / l, dz / l));
  g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(q));
  g.translate(x0, y0, z0);
  return g;
}
function treeGeometries() {
  // Laubbaum (Höhe ~7 m bei Maßstab 1)
  const dTrunk = mergeGeometries([
    new THREE.CylinderGeometry(0.17, 0.3, 4.4, 8).translate(0, 2.2, 0),
    branch(0, 3.2, 0, 1.1, 4.8, 0.3, 0.11, 0.05),
    branch(0, 3.4, 0, -0.9, 5.0, 0.6, 0.1, 0.05),
    branch(0, 3.6, 0, 0.2, 5.3, -1.0, 0.1, 0.05),
  ].map((g) => shade(g, 0, 5, 1, 1)));
  const blobs = [[0, 5.1, 0, 1.75], [0.95, 4.7, 0.3, 1.3], [-0.9, 4.75, 0.45, 1.25], [0.2, 4.6, -1.05, 1.3], [0, 6.0, 0.2, 1.2], [-0.4, 5.5, -0.6, 1.1]];
  const dCrown = mergeGeometries(blobs.map(([x, y, z, r], i) => shade(jitterGeo(new THREE.IcosahedronGeometry(r, 1), r * 0.28, 17 + i * 7, 0.8).translate(x, y, z), 3.4, 7.2)));
  // Nadelbaum (Höhe ~12 m)
  const cTrunk = shade(new THREE.CylinderGeometry(0.06, 0.32, 12, 7).translate(0, 6, 0), 0, 1, 1, 1);
  const cones = [];
  for (let i = 0; i < 5; i++) {
    const y0 = 2.2 + i * 1.75, r = 2.5 * (1 - i / 5.6) + 0.3, hgt = 2.7;
    cones.push(shade(jitterGeo(new THREE.ConeGeometry(r, hgt, 10, 2), 0.3, 41 + i * 5, 0.5).translate(0, y0 + hgt / 2, 0), y0, y0 + hgt, 0.55, 1.08));
  }
  const cCrown = mergeGeometries(cones);
  // Wurzelteller: steckt im Boden und kommt beim Umkippen heraus
  const root = shade(jitterGeo(new THREE.CylinderGeometry(0.95, 0.7, 0.45, 9, 1), 0.22, 91), -0.3, 0.3, 0.7, 1.1).translate(0, -0.3, 0);
  return { dTrunk, dCrown, cTrunk, cCrown, root };
}
// Vereinfachte Bäume für die Ferne (gleiche Umrisse, viel weniger Dreiecke)
function treeGeometriesLow() {
  const dTrunk = shade(new THREE.CylinderGeometry(0.17, 0.3, 4.4, 5).translate(0, 2.2, 0), 0, 5, 1, 1);
  const blobs = [[0, 5.2, 0, 1.95], [0.9, 4.6, 0.3, 1.4], [-0.85, 4.7, 0.4, 1.35], [0.1, 4.6, -1.0, 1.4]];
  const dCrown = mergeGeometries(blobs.map(([x, y, z, r], i) => shade(jitterGeo(new THREE.IcosahedronGeometry(r, 0), r * 0.2, 17 + i * 7, 0.8).translate(x, y, z), 3.4, 7.2)));
  const cTrunk = shade(new THREE.CylinderGeometry(0.06, 0.32, 12, 5).translate(0, 6, 0), 0, 1, 1, 1);
  const cones = [];
  for (let i = 0; i < 3; i++) {
    const y0 = 2.2 + i * 2.9, r = 2.5 * (1 - i / 3.4) + 0.3, hgt = 3.6;
    cones.push(shade(new THREE.ConeGeometry(r, hgt, 7, 1).translate(0, y0 + hgt / 2, 0), y0, y0 + hgt, 0.55, 1.08));
  }
  return { dTrunk, dCrown, cTrunk, cCrown: mergeGeometries(cones) };
}
function rockGeo(seed) {
  const g = new THREE.IcosahedronGeometry(1, 1);
  const r = rng(seed);
  const p = g.attributes.position;
  const seen = new Map();
  for (let i = 0; i < p.count; i++) {
    const key = `${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)}`;
    let f = seen.get(key);
    if (f === undefined) { f = 0.75 + r() * 0.4; seen.set(key, f); }
    p.setXYZ(i, p.getX(i) * f, p.getY(i) * f * 0.8, p.getZ(i) * f);
  }
  g.computeVertexNormals();
  return g;
}

// 2D-Überlappung: Kreis gegen gedrehtes Rechteck (Konvention wie vehicleBlocked)
function circleBox(cx, cz, r, b) {
  const c = Math.cos(b.yaw), s = Math.sin(b.yaw);
  const dx = cx - b.x, dz = cz - b.z;
  const lx = dx * c - dz * s, lz = dx * s + dz * c;
  const qx = clamp(lx, -b.hw, b.hw) - lx, qz = clamp(lz, -b.hl, b.hl) - lz;
  return qx * qx + qz * qz < r * r;
}
function obb(a, b) {
  const ax = [Math.cos(a.yaw), -Math.sin(a.yaw)], af = [Math.sin(a.yaw), Math.cos(a.yaw)];
  const bx = [Math.cos(b.yaw), -Math.sin(b.yaw)], bf = [Math.sin(b.yaw), Math.cos(b.yaw)];
  const d = [b.x - a.x, b.z - a.z];
  for (const k of [ax, af, bx, bf]) {
    const proj = (o, l, f) => Math.abs(l[0] * k[0] + l[1] * k[1]) * o.hw + Math.abs(f[0] * k[0] + f[1] * k[1]) * o.hl;
    if (Math.abs(d[0] * k[0] + d[1] * k[1]) > proj(a, ax, af) + proj(b, bx, bf)) return false;
  }
  return true;
}

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion();
const _p = new THREE.Vector3(), _s = new THREE.Vector3(), _ax = new THREE.Vector3(), _up = new THREE.Vector3(0, 1, 0);
const _mid = new THREE.Vector3();

export class Nature {
  constructor(world) {
    this.world = world;
    this.trees = [];
    this.rocks = [];
    this.felled = 0;
    this.t = 0;
    this.toastT = -99;
    this.splashT = 0;
    this.water = new Water(world);
    world.terrain.water = this.water.sim;
    this.placeTrees();
    this.buildTreeMeshes();
    this.placeRocks();
  }

  placeTrees() {
    const T = this.world.terrain;
    const R = rng(4242);
    const cand = [];
    // Wald: Nadelwald im Nordwesten, Mischwald im Osten
    const L = HALF - 2;
    for (let gz = -L; gz <= L; gz += 3.1) {
      for (let gx = -L; gx <= L; gx += 3.1) {
        const x = gx + (R() - 0.5) * 2.4, z = gz + (R() - 0.5) * 2.4;
        const f = forestMask(x, z);
        if (f < 0.55 || R() > 0.82) continue;
        cand.push([x, z, R() < (x < 0 ? 0.75 : 0.4)]);
      }
    }
    // Ufergehölz an Fluss und Bach
    for (const rv of RIVERS) {
      let i = 0;
      for (let s = 3; s < rv.s[rv.n - 1]; s += 4.2) {
        while (i < rv.n - 1 && rv.s[i] < s) i++;
        for (const side of [1, -1]) {
          if (R() > 0.42) continue;
          const d = rv.w + 2.3 + R() * 1.8;
          cand.push([rv.x[i] - rv.tz[i] * d * side, rv.z[i] + rv.tx[i] * d * side, R() < 0.15]);
        }
      }
    }
    for (let a = 0; a < Math.PI * 2; a += 0.42) {
      if (R() > 0.45) continue;
      const u = 1.4 + R() * 0.35;
      cand.push([POND.x + Math.cos(a) * POND.rx * u, POND.z + Math.sin(a) * POND.rz * u, R() < 0.2]);
    }
    // einzelne Bäume auf der Wiese
    for (const [x, z] of [[-22, 6], [18, 28], [-40, 18], [28, 24], [0, 2], [-18, 14], [8, 42], [-46, -24], [-20, -32], [40, -16], [30, 46], [-8, 50], [52, 6], [-30, 4], [18, -40], [-52, 26]]) cand.push([x, z, false]);
    // lockere Baumgruppen auf den Wiesen
    for (let q = 0; q < 70; q++) {
      const cx = (R() * 2 - 1) * (HALF - 10), cz = (R() * 2 - 1) * (HALF - 10);
      for (let m = 0; m < 3; m++) cand.push([cx + (R() - 0.5) * 7, cz + (R() - 0.5) * 7, R() < 0.3]);
    }
    const w = {};
    for (const [x, z, con] of cand) {
      if (Math.abs(x) > HALF - 1.8 || Math.abs(z) > HALF - 1.8) continue;
      if (pathDist(x, z) < 3) continue; // Feldwege frei
      if (roadAt(x, z).d < ROAD_HW + 2.2) continue; // Bergstraße frei
      if (Math.hypot(x - PIT.x, z - PIT.z) < PIT.r + 4) continue;
      // nicht an steile Kanten (würde sofort als „untergraben“ umkippen)
      const g0 = T.height(x, z);
      let steep = false;
      for (let a = 0; a < 6 && !steep; a++) steep = g0 - T.height(x + Math.cos(a * 1.047) * 1.2, z + Math.sin(a * 1.047) * 1.2) > 0.5;
      if (steep) continue;
      waterAt(x, z, 10, w);
      if (w.y < w.lv + 0.55) continue; // nicht im Wasser oder an der Böschungskante
      if (NAT.starts.some(([sx, sz]) => Math.hypot(x - sx, z - sz) < 7)) continue;
      if (NAT.fords.some(([fx, fz]) => Math.hypot(x - fx, z - fz) < 7)) continue; // Zufahrt zur Furt frei
      if (HEAPS.some((H) => Math.hypot(x - H.x, z - H.z) < H.r + 1.5)) continue;
      if (GRAVELS.some((G) => Math.hypot(x - G.x, z - G.z) < G.r + 1.5)) continue;
      if (this.trees.some((t) => Math.hypot(t.x - x, t.z - z) < 2.4)) continue;
      const s = con ? 0.7 + R() * 0.45 : 0.75 + R() * 0.5;
      const y = T.height(x, z) - 0.05;
      this.trees.push({
        i: this.trees.length, k: 0, con, x, z, y, y0: y, s, yaw0: R() * Math.PI * 2,
        h: (con ? 12 : 7) * s, r: (con ? 0.32 : 0.3) * s, str: 1.6 + 2.4 * s * s,
        dmg: 0, press: 0, pressT: -9, toolT: -9, dx: 1, dz: 0, lean: 0,
        state: 0, th: 0, thv: 0, hit: false, ground: Math.PI / 2, chk: R() * 0.25, tint: R(),
      });
    }
  }

  // Bäume in 32-m-Feldern: jedes Feld hat eigene Instanz-Meshes mit eigener Hülle, damit Felder
  // außerhalb des Blickfelds (und außerhalb des Schattenbereichs) gar nicht gezeichnet werden
  buildTreeMeshes() {
    const G0 = treeGeometries(), G1 = treeGeometriesLow();
    const bark = noiseTexture(128, { base: 150, amp: 80, scale: 2, seed: 13 });
    bark.repeat.set(1, 3);
    const trunkMat = new THREE.MeshLambertMaterial({ color: col(0x6a5038), map: bark, vertexColors: true });
    const leafMat = new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true });
    const rootMat = new THREE.MeshLambertMaterial({ color: col(0x5a4330), vertexColors: true, emissive: col(0x2e2116) });
    const RS = 32, rn = Math.ceil((2 * HALF) / RS);
    const groups = Array.from({ length: rn * rn }, () => ({ dec: [], con: [], all: [] }));
    for (const t of this.trees) {
      const ri = clamp(Math.floor((t.x + HALF) / RS), 0, rn - 1), rj = clamp(Math.floor((t.z + HALF) / RS), 0, rn - 1);
      t.reg = rj * rn + ri;
      const g = groups[t.reg];
      t.k = t.con ? g.con.length : g.dec.length;
      (t.con ? g.con : g.dec).push(t);
      t.kr = g.all.length;
      g.all.push(t);
    }
    const view = (geo, sphere) => {
      const g = new THREE.BufferGeometry();
      for (const name in geo.attributes) g.setAttribute(name, geo.attributes[name]);
      g.setIndex(geo.index);
      g.boundingSphere = sphere;
      return g;
    };
    const c = new THREE.Color();
    this.regions = groups.map((g, q) => {
      if (!g.all.length) return null;
      const cx = ((q % rn) + 0.5) * RS - HALF, cz = (Math.floor(q / rn) + 0.5) * RS - HALF;
      const sphere = new THREE.Sphere(new THREE.Vector3(cx, 4, cz), RS * 0.71 + 15);
      const mk = (geo, mat, n, shadow, low) => {
        if (!n) return null;
        const m = new THREE.InstancedMesh(view(geo, sphere), mat, n);
        m.userData.lod = low ? [m.geometry, view(low, sphere)] : null;
        m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        m.castShadow = shadow;
        m.receiveShadow = false;
        this.world.scene.add(m);
        return m;
      };
      const R = { sphere, dirty: true, far: false, dT: mk(G0.dTrunk, trunkMat, g.dec.length, true, G1.dTrunk), dC: mk(G0.dCrown, leafMat, g.dec.length, true, G1.dCrown),
        cT: mk(G0.cTrunk, trunkMat, g.con.length, true, G1.cTrunk), cC: mk(G0.cCrown, leafMat, g.con.length, true, G1.cCrown), root: mk(G0.root, rootMat, g.all.length, false) };
      R.meshes = [R.dT, R.dC, R.cT, R.cC, R.root].filter(Boolean);
      for (const t of g.con) R.cC.setColorAt(t.k, c.copy(col(0x27462c)).lerp(col(0x3a5a30), t.tint));
      for (const t of g.dec) R.dC.setColorAt(t.k, c.copy(col(0x47732f)).lerp(col(0x6f8a34), t.tint));
      return R;
    });
    for (const t of this.trees) this.setMatrix(t);
  }

  setMatrix(t) {
    _q.setFromAxisAngle(_up, t.yaw0);
    const ang = t.state === 0 ? t.lean : t.th;
    if (ang > 1e-4) {
      _ax.set(t.dz, 0, -t.dx).normalize();
      _q2.setFromAxisAngle(_ax, ang);
      _q.premultiply(_q2);
    }
    _m.compose(_p.set(t.x, t.y, t.z), _q, _s.set(t.s, t.s, t.s));
    const R = this.regions[t.reg];
    if (t.con) { R.cT.setMatrixAt(t.k, _m); R.cC.setMatrixAt(t.k, _m); }
    else { R.dT.setMatrixAt(t.k, _m); R.dC.setMatrixAt(t.k, _m); }
    R.root.setMatrixAt(t.kr, _m);
    // weit weggeschobener Stamm: Hülle des Feldes mitwachsen lassen
    const sp = R.sphere, dd = Math.hypot(t.x - sp.center.x, t.z - sp.center.z) + 14;
    if (dd > sp.radius) sp.radius = dd;
    R.dirty = true;
    this.dirty = true;
  }

  placeRocks() {
    const T = this.world.terrain;
    const geos = [rockGeo(5), rockGeo(23), rockGeo(61)];
    const list = [[-24, 2, 0.75], [20, 32, 0.9], [-36, -2, 0.65], [36, -10, 0.8], [-10, -22, 0.7], [44, 40, 0.6], [-2, 1, 0.55], [-38, 26, 0.9],
      [-22, 38, 0.7], [-44, -30, 0.8], [30, -40, 0.75], [52, -26, 0.6], [-56, 40, 0.85], [10, 54, 0.7], [-14, -46, 0.65], [56, 48, 0.7], [-24, 25, 0.6], [-35, 36, 1.0]];
    // große Karte: Findlinge an den Bergflanken und im äußeren Ring (nicht auf der Straße)
    const RR = rng(919);
    for (let q = 0; q < 40; q++) {
      const M = MOUNTAINS[q % MOUNTAINS.length], a = RR() * 6.28, u = 0.35 + RR() * 0.6;
      const x = M.x + Math.cos(a) * M.r * u, z = M.z + Math.sin(a) * M.r * u;
      if (Math.max(Math.abs(x), Math.abs(z)) > HALF - 4 || roadAt(x, z).d < ROAD_HW + 2.5) continue;
      list.push([x, z, 0.6 + RR() * 0.7]);
    }
    for (let q = 0; q < 18; q++) {
      const x = (RR() * 2 - 1) * (HALF - 8), z = (RR() * 2 - 1) * (HALF - 8);
      if (Math.max(Math.abs(x), Math.abs(z)) < 70 || pathDist(x, z) < 3 || roadAt(x, z).d < ROAD_HW + 2.5) continue;
      if (waterAt(x, z, 10, {}).y < 1e8) continue;
      list.push([x, z, 0.55 + RR() * 0.5]);
    }
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
    this.rockMeshes = geos.map((g) => {
      const m = new THREE.InstancedMesh(g, mat, list.length);
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(list.length * 3), 3);
      m.count = 0;
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.frustumCulled = false;
      m.castShadow = m.receiveShadow = true;
      this.world.scene.add(m);
      return m;
    });
    const R = rng(77);
    const c = new THREE.Color();
    list.forEach(([x, z, r], n) => {
      const mesh = this.rockMeshes[n % 3];
      const o = { x, z, r, y: 0, q: new THREE.Quaternion().setFromAxisAngle(_up, R() * 6.28), mesh, k: mesh.count++, sc: new THREE.Vector3(r * 1.15, r * 0.85, r) };
      mesh.setColorAt(o.k, c.copy(col(0x8b8880)).lerp(col(0x6f6a60), R()));
      o.y = T.height(x, z) + r * 0.35;
      this.rocks.push(o);
      this.setRock(o);
    });
  }
  setRock(o) {
    _m.compose(_p.set(o.x, o.y, o.z), o.q, o.sc);
    o.mesh.setMatrixAt(o.k, _m);
    o.mesh.instanceMatrix.needsUpdate = true;
  }

  // ---------- Kontakt mit Maschinen ----------
  logLen(t) {
    return t.h * (t.con ? 0.82 : 0.58);
  }
  logBox(t) {
    const L = this.logLen(t) * Math.min(1, Math.sin(t.th));
    return { x: t.x + t.dx * L * 0.5, z: t.z + t.dz * L * 0.5, hw: t.r * 1.2, hl: L * 0.5, yaw: Math.atan2(t.dx, t.dz) };
  }
  // Fußgänger: Stämme, liegende Bäume und Findlinge sind Hindernisse
  walkerBlocked(x, z, r) {
    for (const t of this.trees) {
      const dx = t.x - x, dz = t.z - z;
      if (t.state === 0) {
        const R = t.r * 1.1 + r;
        if (dx * dx + dz * dz < R * R) return true;
      } else if (t.state === 2) {
        const L = this.logLen(t);
        if (dx * dx + dz * dz > (L + 1) ** 2) continue;
        if (circleBox(x, z, r, this.logBox(t))) return true;
      }
    }
    for (const o of this.rocks) {
      const R = o.r * 0.9 + r;
      if ((o.x - x) ** 2 + (o.z - z) ** 2 < R * R) return true;
    }
    return false;
  }
  // Aus vehicleBlocked: stehende Bäume blockieren (und werden dabei umgedrückt),
  // liegende Stämme und Findlinge werden weggeschoben.
  vehicleContact(v, me, cur) {
    let blocked = false;
    const reach = Math.hypot(me.hw, me.hl) + 1.5;
    const mvx = me.x - cur.x, mvz = me.z - cur.z;
    for (const t of this.trees) {
      const ddx = t.x - me.x, ddz = t.z - me.z;
      if (t.state === 0) {
        if (ddx * ddx + ddz * ddz > (reach + t.r) ** 2) continue;
        if (!circleBox(t.x, t.z, t.r * 1.15, me) || circleBox(t.x, t.z, t.r * 1.15, cur)) continue;
        blocked = true;
        const sp = Math.abs(v.speed || 0);
        t.press = (v.mass / 18) * (1 + Math.min(2, sp) * 0.8);
        t.pressT = this.t;
        // Druckrichtung: Fahrtrichtung, etwas vom Fahrzeug weg
        let px = mvx * 4 + ddx * 0.15, pz = mvz * 4 + ddz * 0.15;
        const l = Math.hypot(px, pz);
        if (l > 1e-4) {
          if (t.dmg < 0.05) { t.dx = px / l; t.dz = pz / l; }
          else { t.dx = lerp(t.dx, px / l, 0.1); t.dz = lerp(t.dz, pz / l, 0.1); const l2 = Math.hypot(t.dx, t.dz) || 1; t.dx /= l2; t.dz /= l2; }
        }
      } else if (t.state === 2) {
        const L = this.logLen(t);
        if (ddx * ddx + ddz * ddz > (reach + L) ** 2) continue;
        const b = this.logBox(t);
        if (!obb(me, b)) continue;
        // nur schieben, wenn sich die Maschine auf den Stamm zu bewegt
        const ax = t.dx, az = t.dz;
        const along = clamp((me.x - t.x) * ax + (me.z - t.z) * az, 0, L);
        const cx = t.x + ax * along, cz = t.z + az * along;
        if (mvx * (cx - me.x) + mvz * (cz - me.z) <= 0) continue;
        this.pushLog(t, mvx, mvz, cx, cz);
      }
    }
    for (const o of this.rocks) {
      if (!circleBox(o.x, o.z, o.r * 0.95, me)) continue;
      if (mvx * (o.x - me.x) + mvz * (o.z - me.z) <= 0) continue;
      this.pushRock(o, mvx, mvz);
    }
    return blocked;
  }

  // Löffel / Schaufel: Bäume umdrücken, Stämme und Steine schieben
  toolHit(b, dt) {
    const sp = b.vel.length();
    if (sp < 0.12) return false;
    let hit = false;
    const mid = _mid.addVectors(b.tip, b.heel).multiplyScalar(0.5);
    let hx = b.vel.x, hz = b.vel.z;
    const hl = Math.hypot(hx, hz);
    for (const t of this.trees) {
      if (t.state !== 0) continue;
      for (const [p, rr] of [[b.tip, b.width * 0.4], [mid, b.width * 0.45]]) {
        const dx = p.x - t.x, dz = p.z - t.z, R = rr + t.r;
        if (dx * dx + dz * dz > R * R) continue;
        if (p.y < t.y - 0.6 || p.y > t.y + t.h * 0.8) continue;
        // höher am Stamm = größerer Hebel
        const lever = 0.6 + clamp((p.y - t.y) / 3, 0, 1) * 1.2;
        t.dmg += dt * (0.8 + sp * 1.6) * lever;
        t.toolT = this.t;
        const px = hl > 0.05 ? hx / hl : -dx, pz = hl > 0.05 ? hz / hl : -dz;
        const l = Math.hypot(px, pz) || 1;
        t.dx = px / l; t.dz = pz / l;
        hit = true;
        break;
      }
    }
    if (hl > 0.15) {
      const T = this.world.terrain;
      for (const t of this.trees) {
        if (t.state !== 2) continue;
        const L = this.logLen(t);
        const along = clamp((mid.x - t.x) * t.dx + (mid.z - t.z) * t.dz, 0, L);
        const cx = t.x + t.dx * along, cz = t.z + t.dz * along;
        if (Math.hypot(mid.x - cx, mid.z - cz) > t.r + b.width * 0.45) continue;
        if (mid.y > T.height(cx, cz) + t.r * 2 + 0.5) continue;
        this.pushLog(t, hx * dt, hz * dt, cx, cz);
        hit = true;
      }
      for (const o of this.rocks) {
        if (Math.hypot(mid.x - o.x, mid.z - o.z) > o.r + b.width * 0.45) continue;
        if (mid.y > o.y + o.r) continue;
        this.pushRock(o, hx * dt, hz * dt);
        hit = true;
      }
    }
    return hit;
  }

  pushLog(t, mx, mz, cx, cz) {
    const L = this.logLen(t);
    // Drehung um die Stammmitte je nach Hebelarm
    const mcx = t.x + t.dx * L * 0.5, mcz = t.z + t.dz * L * 0.5;
    const ax = cx - mcx, az = cz - mcz;
    const dpsi = clamp(((az * mx - ax * mz) * 6) / (L * L), -0.08, 0.08);
    const c = Math.cos(dpsi), s = Math.sin(dpsi);
    const ndx = t.dx * c + t.dz * s, ndz = -t.dx * s + t.dz * c;
    const lim = this.world.terrain.half - 1.5;
    const ncx = clamp(mcx + mx, -lim, lim), ncz = clamp(mcz + mz, -lim, lim);
    t.dx = ndx; t.dz = ndz;
    t.x = ncx - ndx * L * 0.5;
    t.z = ncz - ndz * L * 0.5;
    t.chk = 0;
    if (Math.random() < 0.05) this.world.audio.shot('soil', 0.25, 0.25);
  }

  pushRock(o, mx, mz) {
    const d = Math.hypot(mx, mz);
    if (d < 1e-5) return;
    const lim = this.world.terrain.half - 1.2;
    o.x = clamp(o.x + mx, -lim, lim);
    o.z = clamp(o.z + mz, -lim, lim);
    _ax.set(mz / d, 0, -mx / d);
    _q2.setFromAxisAngle(_ax, d / o.r);
    o.q.premultiply(_q2);
    o.y = this.world.terrain.height(o.x, o.z) + o.r * 0.35;
    this.setRock(o);
    if (Math.random() < 0.04) this.world.audio.shot('soil', 0.3, 0.2);
  }

  // ---------- Umfallen ----------
  groundAngle(t) {
    const T = this.world.terrain;
    const L = t.h * 0.6;
    const ex = t.x + t.dx * L, ez = t.z + t.dz * L;
    const yTip = T.inside(ex, ez, 0.5) ? T.height(ex, ez) : 0;
    // die Krone stützt den Stamm etwas ab
    const lift = t.con ? 0.08 : 0.18;
    return clamp(Math.PI / 2 + Math.atan2(t.y - yTip, L) - lift, 1.0, 2.0);
  }

  fall(t, undermined) {
    t.state = 1;
    t.th = Math.max(t.lean, 0.04);
    t.thv = undermined ? 0.12 : 0.22;
    t.hit = false;
    this.felled++;
    const w = this.world, T = w.terrain;
    if (!undermined) {
      // Wurzelteller reißt aus: Loch auf der Zugseite, Erde bröckelt ab
      const g = T.height(t.x, t.z);
      const r = T.cutSegment(t.x - t.dx * 0.7 * t.s, t.z - t.dz * 0.7 * t.s, t.x + t.dx * 0.25 * t.s, t.z + t.dz * 0.25 * t.s, g - 0.4 * t.s, 0.55 + 0.25 * t.s, 1.3 * t.s * t.s);
      if (r.vol > 0) {
        T.deposit(t.x + t.dx * 1.1, t.z + t.dz * 1.1, r.vol * 0.55, MAT.SOIL, 0.7);
        w.clods.burst(t.x + t.dx * 0.4, g + 0.3, t.z + t.dz * 0.4, r.vol * 0.45, MAT.SOIL, t.dx, t.dz, 0.6);
      }
    }
    t.ground = this.groundAngle(t);
    w.audio.shot('crash', 0.75, 0.2);
    w.effects.dust(t.x, t.y + 0.3, t.z, 3, 0x8a7458, 1.1);
    if (this.t - this.toastT > 8) {
      this.toastT = this.t;
      w.ui.toast(undermined ? 'Baum untergraben – er kippt um!' : 'Baum fällt!', 'info');
    }
  }

  stepFall(t, dt) {
    // starre Stange, die um den Fußpunkt kippt: wird immer schneller
    const k = (1.5 * G) / t.h;
    t.thv += k * Math.sin(t.th) * dt;
    t.th += t.thv * dt;
    if (t.th >= t.ground) {
      t.th = t.ground;
      if (!t.hit) {
        t.hit = true;
        const w = this.world;
        const L = t.h * 0.7;
        const cx = t.x + t.dx * L, cz = t.z + t.dz * L;
        const cy = w.terrain.inside(cx, cz) ? w.terrain.height(cx, cz) : 0;
        w.audio.shot('thud', clamp(t.thv * 0.35, 0.4, 1), 0.05);
        w.audio.shot('crash', 0.35, 0.05);
        // Krone schlägt ins Wasser: Platscher und Welle
        const wl = this.water.levelAt(cx, cz);
        if (wl !== null && cy < wl - 0.1) {
          w.effects.dust(cx, wl + 0.2, cz, 6, 0xdfe8ec, 1.8);
          w.effects.dust(t.x + t.dx * L * 0.4, wl + 0.1, t.z + t.dz * L * 0.4, 3, 0xdfe8ec, 1.2);
          this.water.sim.push(cx, cz, 2.2, 2.2, Math.atan2(t.dx, t.dz), t.dx * 2.5, t.dz * 2.5, 1.0);
          w.audio.shot('soil', 0.7, 0.1);
        } else w.effects.dust(cx, cy + 0.4, cz, 5, 0x8f8468, 1.6);
        w.effects.dust(t.x + t.dx * L * 0.5, cy + 0.2, t.z + t.dz * L * 0.5, 3, 0x8a7458, 1.2);
        t.thv = -t.thv * 0.16;
      } else if (Math.abs(t.thv) < 0.5) {
        t.thv = 0;
        t.state = 2;
        t.chk = 0;
      } else t.thv = -t.thv * 0.16;
    }
    this.setMatrix(t);
  }

  // Untergraben: Boden unter dem Wurzelteller weg
  checkUndermined(t) {
    const T = this.world.terrain;
    const g = T.height(t.x, t.z);
    let lowest = g, ldx = 0, ldz = 0, sum = 0;
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI * 2) / 6 + t.yaw0;
      const dx = Math.cos(a), dz = Math.sin(a);
      const hh = T.height(t.x + dx, t.z + dz);
      sum += hh;
      if (hh < lowest) { lowest = hh; ldx = dx; ldz = dz; }
    }
    const ring = sum / 6, base = t.y0 + 0.05;
    if (base - g > 0.45 || base - ring > 0.55 || (base - lowest > 0.9 && (ldx || ldz))) {
      if (ldx || ldz) { t.dx = ldx; t.dz = ldz; }
      t.y = Math.min(t.y, g - 0.05);
      this.fall(t, true);
    }
  }

  // Schwimmender Stamm: Auftrieb, Strömung zieht an beiden Enden (dreht ihn längs zur Strömung),
  // im flachen Wasser setzt er auf und strandet. true = Stamm schwimmt (kein Absetzen auf den Boden)
  floatLog(t, dt) {
    const sim = this.water.sim;
    const L = this.logLen(t);
    const mx = t.x + t.dx * L * 0.5, mz = t.z + t.dz * L * 0.5;
    const k = sim.idx(mx, mz);
    if (k < 0) return false;
    const dep = sim.d[k];
    const need = Math.max(0.2, t.r * 1.25);
    if (!t.fl) {
      if (dep < need) return false;
      t.fl = 1; t.vx = 0; t.vz = 0; t.w = 0; t.bob = Math.random() * 6;
      if (this.t - this.toastT > 8) { this.toastT = this.t; this.world.ui.toast('Der Stamm schwimmt auf und treibt mit der Strömung.', 'info'); }
      this.world.audio.shot('soil', 0.3, 0.2);
    } else if (dep < need * 0.7) {
      // aufgelaufen: bleibt am Ufer oder auf der Sandbank liegen
      t.fl = 0; t.vx = t.vz = t.w = 0; t.chk = 0;
      return false;
    }
    // Strömung an Fuß und Spitze
    const ka = sim.idx(t.x + t.dx * L * 0.1, t.z + t.dz * L * 0.1), kb = sim.idx(t.x + t.dx * L * 0.9, t.z + t.dz * L * 0.9);
    const uax = ka >= 0 && sim.d[ka] > 0.05 ? sim.vx[ka] : 0, uaz = ka >= 0 && sim.d[ka] > 0.05 ? sim.vz[ka] : 0;
    const ubx = kb >= 0 && sim.d[kb] > 0.05 ? sim.vx[kb] : 0, ubz = kb >= 0 && sim.d[kb] > 0.05 ? sim.vz[kb] : 0;
    // Oberflächenströmung ist etwas schneller als das Mittel über die Tiefe
    const ux = ((sim.vx[k] * 2 + uax + ubx) / 4) * 1.2, uz = ((sim.vz[k] * 2 + uaz + ubz) / 4) * 1.2;
    // träge Masse: der Stamm nimmt die Strömungsgeschwindigkeit langsam an (quer stärker gebremst)
    const rel = 1 - Math.exp(-dt * 0.9);
    t.vx += (ux - t.vx) * rel; t.vz += (uz - t.vz) * rel;
    // Drehung: Unterschied der Querströmung zwischen den Enden + Ausrichten längs der Strömung
    const nx = t.dz, nz = -t.dx;
    let wT = (((ubx - uax) * nx + (ubz - uaz) * nz) / Math.max(1, L * 0.8)) * 0.8;
    const us = Math.hypot(ux, uz);
    if (us > 0.08) {
      const cr = (t.dx * uz - t.dz * ux) / us, dt2 = (t.dx * ux + t.dz * uz) / us;
      wT -= cr * Math.sign(dt2 || 1) * 0.25 * Math.min(1, us);
    }
    t.w += (clamp(wT, -0.5, 0.5) - t.w) * Math.min(1, dt * 1.5);
    const lv = sim.b[k] + dep;
    const T = this.world.terrain;
    // liegt ein Ende an Land auf? Dann dreht der Stamm um dieses Ende, die Strömung schwenkt das freie Ende
    const ex = mx + t.dx * L * 0.5, ez = mz + t.dz * L * 0.5, fx = mx - t.dx * L * 0.5, fz = mz - t.dz * L * 0.5;
    const hiE = T.inside(ex, ez, 0.5) ? T.height(ex, ez) : lv, hiF = T.inside(fx, fz, 0.5) ? T.height(fx, fz) : lv;
    const top = lv - t.r * 0.3;
    let pivot = 0;
    if (Math.max(hiE, hiF) > top) {
      pivot = hiE > hiF ? 1 : -1;
      const uf = pivot > 0 ? uax * nx + uaz * nz : ubx * nx + ubz * nz;
      t.w = clamp(((pivot > 0 ? -uf : uf) / (L * 0.5)) * 0.7, -0.3, 0.3);
      t.vx *= 1 - Math.min(1, dt * 3); t.vz *= 1 - Math.min(1, dt * 3);
    }
    const dpsi = t.w * dt;
    const c = Math.cos(dpsi), s = Math.sin(dpsi);
    const ndx = t.dx * c + t.dz * s, ndz = -t.dx * s + t.dz * c;
    let ncx, ncz;
    if (pivot) {
      // aufliegendes Ende bleibt, nur langsames Rutschen
      const px = pivot > 0 ? ex : fx, pz = pivot > 0 ? ez : fz;
      ncx = px - ndx * L * 0.5 * pivot + t.vx * dt * 0.3;
      ncz = pz - ndz * L * 0.5 * pivot + t.vz * dt * 0.3;
    } else {
      ncx = mx + t.vx * dt; ncz = mz + t.vz * dt;
    }
    const lim = T.half - 1.5;
    if (Math.abs(ncx) > lim || Math.abs(ncz) > lim) { ncx = clamp(ncx, -lim, lim); ncz = clamp(ncz, -lim, lim); t.vx = t.vz = 0; }
    t.dx = ndx; t.dz = ndz;
    t.x = ncx - ndx * L * 0.5;
    t.z = ncz - ndz * L * 0.5;
    // schwimmt flach im Wasser, wippt leicht
    t.bob += dt * (1.3 + us);
    t.y = lv - t.r * 0.45 + Math.sin(t.bob) * 0.025;
    t.th = t.ground = Math.PI / 2 - 0.03 + Math.sin(t.bob * 0.7) * 0.012;
    this.setMatrix(t);
    // Wasser kräuselt sich vor dem Stamm
    if (us > 0.25 && Math.random() < dt * 2) this.world.effects.dust(ncx, lv + 0.05, ncz, 1, 0xdfe8ec, 0.5);
    return true;
  }

  // liegender Stamm folgt dem Gelände
  settle(t) {
    const T = this.world.terrain;
    const y = T.height(t.x, t.z) - 0.05;
    const g = this.groundAngle({ ...t, y });
    if (Math.abs(y - t.y) > 0.01 || Math.abs(g - t.th) > 0.01) {
      t.y = y;
      t.th = g;
      t.ground = g;
      this.setMatrix(t);
    }
  }

  // Baumfelder in der Ferne mit einfachen Modellen zeichnen
  updateLod(cam) {
    this.water.camPos = cam;
    for (const R of this.regions) {
      if (!R) continue;
      const d = Math.hypot(cam.x - R.sphere.center.x, cam.z - R.sphere.center.z) - 23;
      const far = R.far ? d > 30 : d > 36;
      // ganz weit weg (im Dunst): Feld gar nicht zeichnen
      const gone = R.gone ? d > 150 : d > 158;
      if (gone !== R.gone) {
        R.gone = gone;
        for (const m of R.meshes) m.visible = !gone;
        if (!gone) R.root.visible = !R.far;
      }
      if (far === R.far) continue;
      R.far = far;
      R.root.visible = !far && !gone;
      for (const m of R.meshes) {
        if (m.userData.lod) m.geometry = m.userData.lod[far ? 1 : 0];
        // Schatten werfen nur nahe Bäume
        if (m !== R.root) m.castShadow = !far;
      }
    }
  }

  update(dt) {
    this.t += dt;
    // Bugwellen: fahrende Maschinen und der Löffel schieben Wasser vor sich her
    const sim = this.water.sim;
    for (const v of this.world.vehicles) {
      const sp = v.speed || 0;
      if (Math.abs(sp) > 0.15) {
        const f = v.footprint();
        sim.push(f.x, f.z, f.hw, f.hl, v.yaw, Math.sin(v.yaw) * sp, Math.cos(v.yaw) * sp, 0.75);
      }
      const b = v.bucket;
      if (b && b.vel.lengthSq() > 0.09) {
        const lv = sim.levelAt(b.tip.x, b.tip.z);
        if (lv !== null && b.tip.y < lv) sim.push(b.tip.x, b.tip.z, b.width * 0.5, 0.45, Math.atan2(b.vel.x, b.vel.z), b.vel.x, b.vel.z, 0.9);
      }
    }
    const w = this.world.walker;
    if (w && w.active && Math.abs(w.speed) > 0.3) sim.push(w.pos.x, w.pos.z, 0.3, 0.3, w.yaw, Math.sin(w.yaw) * w.speed, Math.cos(w.yaw) * w.speed, 0.6);
    this.water.update(dt);
    for (const t of this.trees) {
      if (t.state === 0) {
        const pressing = this.t - t.pressT < 0.3;
        if (pressing) t.dmg += dt * t.press;
        else if (this.t - t.toolT > 0.3) t.dmg = Math.max(0, t.dmg - dt * 0.2);
        const lean = Math.min(0.2, (0.22 * t.dmg) / t.str);
        if (Math.abs(lean - t.lean) > 0.002) {
          t.lean = lean;
          this.setMatrix(t);
          if (pressing && Math.random() < dt * 3) this.world.audio.shot('soil', 0.25, 0.3);
        }
        t.chk -= dt;
        if (t.chk <= 0) {
          t.chk = 0.25;
          this.checkUndermined(t);
        }
        if (t.state === 0 && t.dmg > t.str) this.fall(t, false);
      } else if (t.state === 1) {
        this.stepFall(t, dt);
      } else {
        // Treibholz: im tiefen Wasser schwimmt der Stamm auf und treibt mit der Strömung
        if (this.floatLog(t, dt)) continue;
        t.chk -= dt;
        if (t.chk <= 0) {
          t.chk = 0.4;
          this.settle(t);
        }
      }
    }
    if (this.dirty) {
      this.dirty = false;
      for (const R of this.regions) {
        if (!R || !R.dirty) continue;
        R.dirty = false;
        for (const m of R.meshes) m.instanceMatrix.needsUpdate = true;
      }
    }
    // Spritzwasser: Maschinen fahren durchs Wasser, Löffel taucht ein
    this.splashT -= dt;
    if (this.splashT <= 0) {
      this.splashT = 0.12;
      const T = this.world.terrain, E = this.world.effects;
      for (const v of this.world.vehicles) {
        const sp = Math.abs(v.speed || 0);
        if (sp > 0.35) {
          const lv = this.water.levelAt(v.pos.x, v.pos.z);
          const dep = lv === null ? 0 : lv - T.height(v.pos.x, v.pos.z);
          if (dep > 0.06) {
            const c = Math.cos(v.yaw), s = Math.sin(v.yaw), dir = Math.sign(v.speed) || 1;
            const k = sim.idx(v.pos.x, v.pos.z);
            // Fahrt wühlt den Grund auf: das Wasser hinter der Maschine wird trüb
            if (k >= 0 && T.hardAt(v.pos.x, v.pos.z, T.height(v.pos.x, v.pos.z) - 0.05) < 3) {
              const a = 0.0006 * Math.min(3, sp) * Math.min(1, dep * 2);
              sim.sed[k] += a;
              // gleiche Menge fehlt dann am Grund (Erde bleibt erhalten)
              const i = Math.round(T.gx(v.pos.x)), j = Math.round(T.gx(v.pos.z));
              for (let dj = 0; dj < sim.stride; dj++) for (let di = 0; di < sim.stride; di++) {
                const tk = (j + dj) * T.V + i + di;
                T.h[tk] -= a;
                if (T.fill[tk] > 0) T.fill[tk] = Math.max(0, T.fill[tk] - a);
              }
            }
            const muddy = k >= 0 && sim.sed[k] > 0.004;
            const colr = muddy ? 0xb4a68c : 0xdfe8ec;
            // Bugwelle: Gischt an den vorderen Ecken, mehr bei Tempo und Tiefe
            const n = Math.min(5, 1 + Math.round(sp * Math.min(1, dep) * 2.2));
            const size = 0.55 + sp * 0.18 + Math.min(0.8, dep) * 0.7;
            const L = (v.colHL || v.hl) * 0.95 * dir, off = v.colOff || 0;
            for (const side of [1, -1]) {
              E.dust(v.pos.x + s * (L + off) + c * v.colHW * side, lv + 0.1, v.pos.z + c * (L + off) - s * v.colHW * side, n, colr, size);
            }
            // Kielwasser hinten bei zügiger Fahrt
            if (sp > 1.5) E.dust(v.pos.x - s * (L - off), lv + 0.05, v.pos.z - c * (L - off), 1, colr, 0.6 + sp * 0.1);
            this.world.audio.shot('soil', Math.min(0.6, 0.25 + sp * 0.05 + dep * 0.2), 0.25);
          }
        }
        const b = v.bucket;
        if (b && b.vel.length() > 0.5) {
          const lv = this.water.levelAt(b.tip.x, b.tip.z);
          if (lv !== null && b.tip.y < lv && b.tip.y > lv - 1.2 && T.height(b.tip.x, b.tip.z) < lv) {
            E.dust(b.tip.x, lv + 0.05, b.tip.z, 2, 0xdfe8ec, 0.7);
            this.world.audio.shot('soil', 0.3, 0.3);
          }
        }
      }
    }
  }

  serialize() {
    const r2 = (v) => Math.round(v * 100) / 100;
    return {
      f: this.felled,
      t: this.trees.map((t) => (t.state === 0 ? 0 : [r2(t.x), r2(t.z), Math.round(t.dx * 1000) / 1000, Math.round(t.dz * 1000) / 1000])),
      r: this.rocks.map((o) => [r2(o.x), r2(o.z), ...o.q.toArray().map((v) => Math.round(v * 1000) / 1000)]),
      w: this.water.sim.serialize(),
    };
  }
  deserialize(d) {
    if (!d) return;
    this.felled = d.f || 0;
    this.water.sim.deserialize(d.w);
    this.water.syncMesh();
    this.water.syncWet();
    (d.t || []).forEach((s, i) => {
      const t = this.trees[i];
      if (!t) return;
      t.dmg = 0; t.lean = 0; t.press = 0; t.thv = 0;
      if (!s) {
        t.state = 0; t.th = 0; t.y = t.y0;
      } else {
        [t.x, t.z, t.dx, t.dz] = s;
        t.state = 2;
        t.hit = true;
        t.y = this.world.terrain.height(t.x, t.z) - 0.05;
        t.th = t.ground = this.groundAngle(t);
      }
      this.setMatrix(t);
    });
    (d.r || []).forEach((s, i) => {
      const o = this.rocks[i];
      if (!o) return;
      o.x = s[0]; o.z = s[1];
      o.q.fromArray(s.slice(2)).normalize();
      o.y = this.world.terrain.height(o.x, o.z) + o.r * 0.35;
      this.setRock(o);
    });
  }
}

// ---------------- Anzeige ----------------
export class NaturTasks {
  constructor(world) {
    this.world = world;
    this.next = 0;
  }
  update() {
    const n = this.world.nature.felled;
    const M = [
      [1, 'Der erste Baum liegt! Liegende Stämme und Findlinge kannst du mit dem Radlader wegschieben.'],
      [5, 'Fünf Bäume umgelegt. Tipp: Gräbst du die Wurzeln frei, kippt ein Baum von selbst.'],
      [15, '15 Bäume – das wird ein Kahlschlag!'],
    ];
    if (this.next < M.length && n >= M[this.next][0]) {
      this.world.ui.toast(M[this.next][1], 'ok');
      this.next++;
    }
  }
  status() {
    const N = this.world.nature;
    const total = N.trees.length;
    return {
      title: 'Natur · Freies Spiel',
      detail: `Bäume umgelegt: ${N.felled} von ${total} · Erde bewegt: ${this.world.terrain.moved.toFixed(0)} m³`,
      prog: N.felled / total,
    };
  }
  serialize() {
    return { n: this.next };
  }
  deserialize(d) {
    this.next = (d && d.n) || 0;
  }
}
