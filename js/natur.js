// Natur-Karte: Hügel, Wald, ein Fluss mit Teich und ein Bach – nur Bagger und Radlader.
// Alles lässt sich kaputt machen: Bäume umschieben, mit dem Löffel umdrücken oder untergraben,
// liegende Stämme und Findlinge wegschieben, Ufer abgraben.
import { clamp, lerp, smoothstep, fbm, noise2, rng, col, noiseTexture } from './util.js';
import { MAT, SURF } from './terrain.js';
import { mergeGeometries } from './models.js';
import { Excavator, WheelLoader, DumpTruck } from './vehicles.js';
import { WaterSim, WATER_DT } from './water.js';

const G = 9.81;
const HALF = 32;

// ---------------- Gewässer ----------------
const POND = { x: 11, z: -5, rx: 7, rz: 5, depth: 1.8, slope: 0.28, level: -0.4, fx: 0.35, fz: 0.94, speed: 0.12 };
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
  }
  // Abstand zur Mittellinie, Wasserspiegel und Fließrichtung am nächsten Punkt
  near(x, z, maxD, out) {
    const b = this.box;
    if (x < b[0] - maxD || x > b[1] + maxD || z < b[2] - maxD || z > b[3] + maxD) return false;
    let best = maxD * maxD, bi = -1, bt = 0;
    const X = this.x, Z = this.z;
    for (let i = 0; i < this.n - 1; i++) {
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
  new River({ name: 'Fluss', pts: [[4, -32], [4, -27], [6.5, -20], [10, -13], [11, -5], [14, 2], [19, 8], [26, 11], [32, 11]], w: 2.6, depth: 1.1, slope: 0.3, l0: -0.3, l1: -0.52, speed: 0.75, fords: [[16.6, 5.0, 2.5], [6.3, -20.5, 2.5]] }),
  new River({ name: 'Bach', pts: [[-32, -12], [-27, -12], [-20, -9], [-12, -12], [-4, -8], [2, -6], [7, -5]], w: 1.1, depth: 0.5, slope: 0.35, l0: -0.12, l1: -0.4, speed: 0.55 }),
];

// Enden am Spielfeldrand: dort laufen Flussbett und Wasser in die Kulisse weiter
const EXITS = [
  { rv: RIVERS[0], end: 0 },
  { rv: RIVERS[0], end: 1 },
  { rv: RIVERS[1], end: 0 },
].map((e) => {
  const r = e.rv, i = e.end ? r.n - 1 : 0;
  const s = e.end ? 1 : -1;
  return { rv: r, x: r.x[i], z: r.z[i], dx: r.tx[i] * s, dz: r.tz[i] * s, lv: r.lv[i], flow: s };
});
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
  { x: -22, z: 16, h: 3.2, r2: 70 },
  { x: 24, z: -22, h: 2.6, r2: 60 },
  { x: -14, z: -25, h: 2.0, r2: 50 },
  { x: 26, z: 26, h: 1.5, r2: 40 },
];
const HEAP = { x: -4, z: 24, r: 4.5, h: 2.2 };
const GRAVEL = { x: 9, z: 21, r: 4.2, h: 1.9 };
export const NAT = {
  starts: [[-9, 9, 2.86], [2, 15, Math.PI], [-11, 0, Math.PI / 2]],
  fords: RIVERS[0].fords,
  pond: POND,
  heap: HEAP,
  gravel: GRAVEL,
};

function forestMask(x, z) {
  const nw = smoothstep(-13, -17, z + 3 * noise2(x * 0.15, 3.1)) * smoothstep(0, -4, x + 2.5 * noise2(z * 0.15, 7.3));
  const e = smoothstep(16, 20, x + 3 * noise2(z * 0.12, 1.7)) * smoothstep(1, -3, z + 3 * noise2(x * 0.12, 5.2));
  return Math.max(nw, e);
}

const _wa = {};
export function genNatur(x, z) {
  let h = 0.3 * fbm(x / 20 + 3.3, z / 20 - 1.7, 3) + 0.09 * fbm(x / 6 + 8, z / 6 + 2, 2) + 0.12;
  for (const H of HILLS) h += H.h * Math.exp(-((x - H.x) ** 2 + (z - H.z) ** 2) / H.r2);
  const e = Math.max(Math.abs(x), Math.abs(z));
  h = lerp(h, 0, smoothstep(27.5, 31.5, e));
  let surf = 0;
  if (forestMask(x, z) > 0.5) surf = SURF.FOREST;
  // Flussbett, Teich und Bach einschneiden
  const w = waterAt(x, z, 10, _wa);
  let bed = 0;
  if (w.y < h - 0.005) {
    h = w.y;
    if (w.y < w.lv - 0.03) { surf = SURF.BED; bed = 0.15 * smoothstep(w.lv - 0.03, w.lv - 0.2, w.y); }
    else if (w.y < w.lv + 0.5) surf = SURF.SAND;
    else if (surf === SURF.FOREST && w.y < w.lv + 1.2) surf = 0;
  }
  // Erdhaufen (loser Boden) für den Radlader
  let fill = 0;
  const dh = Math.hypot(x - HEAP.x, z - HEAP.z);
  if (dh < HEAP.r) {
    fill = HEAP.h * Math.pow(1 - dh / HEAP.r, 1.15) * (0.92 + 0.08 * fbm(x, z, 1));
    h += fill;
  }
  let mat = fill ? MAT.SOIL : 0;
  // Kieshaufen und Kies auf der Flusssohle (der Kies bleibt liegen, wenn das Wasser strömt)
  const dg = Math.hypot(x - GRAVEL.x, z - GRAVEL.z);
  if (dg < GRAVEL.r) {
    const f = GRAVEL.h * Math.pow(1 - dg / GRAVEL.r, 1.1) * (0.94 + 0.06 * fbm(x * 1.3, z * 1.3, 1));
    fill += f; h += f; mat = MAT.GRAVEL;
  }
  if (bed > 0.01 && !fill) { fill = bed; mat = MAT.GRAVEL; }
  return { h, surf, fill, fillMat: mat, zone: 0 };
}

export function createNaturVehicles(world) {
  const [a, b, c] = NAT.starts;
  return [new Excavator(world, a[0], a[1], a[2]), new WheelLoader(world, b[0], b[1], b[2]), new DumpTruck(world, c[0], c[1], c[2])];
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
  const north = ex.find((e) => e.dz < -0.5), east = ex.find((e) => e.dx > 0.5), west = ex.find((e) => e.dx < -0.5);
  const hole = [
    P(-hh, -hh),
    P(north.x - north.C, -hh), P(north.x - north.C, -F), P(north.x + north.C, -F), P(north.x + north.C, -hh),
    P(hh, -hh),
    P(hh, east.z - east.C), P(F, east.z - east.C), P(F, east.z + east.C), P(hh, east.z + east.C),
    P(hh, hh),
    P(-hh, hh),
    P(-hh, west.z + west.C), P(-F, west.z + west.C), P(-F, west.z - west.C), P(-hh, west.z - west.C),
  ];
  const sh = new THREE.Shape([P(-S, -S), P(S, -S), P(S, S), P(-S, S)]);
  sh.holes.push(new THREE.Path(hole));
  const gTex = noiseTexture(256, { base: 200, amp: 60, seed: 5 });
  gTex.repeat.set(0.05, 0.05);
  const outer = new THREE.Mesh(new THREE.ShapeGeometry(sh), new THREE.MeshLambertMaterial({ color: col(0x5d7a35), map: gTex }));
  outer.rotation.x = -Math.PI / 2;
  outer.position.y = -0.03;
  outer.receiveShadow = true;
  scene.add(outer);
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
  for (let i = 0; i < 520; i++) {
    const a = R() * Math.PI * 2, d = 36 + Math.pow(R(), 1.6) * 240;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    if (inCorr(x, z)) continue;
    // Waldstreifen im Norden und Osten dichter, im Süden Wiese mit einzelnen Bäumen
    if (z > 40 && R() < 0.55) continue;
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
    tm.castShadow = cm.castShadow = true;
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
attribute vec3 aFlow;
attribute float aSed;
varying vec3 vW;
varying vec3 vFlow;
varying float vSed;
#include <fog_pars_vertex>
void main() {
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vW = wp.xyz;
  vFlow = aFlow;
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
  vec3 body = mix(uShallow, uDeep, smoothstep(0.0, 1.3, depth));
  float mud = clamp(vSed * 75.0, 0.0, 0.85);
  body = mix(body, uMud, mud);
  body *= 0.75 + 0.35 * max(dot(n, uSun), 0.0);
  vec3 c = mix(body, sky, F * 0.85) + vec3(1.0, 0.95, 0.85) * spec;
  float a = mix(0.4, 0.9, smoothstep(0.02, 0.9, depth));
  a = max(a, mud);
  a = max(a, F * 0.9);
  // Schaum an der Uferlinie und in schneller Strömung
  float fn = vn(p * 3.2 - fl * ph0 * C * 3.2) * w0 + vn(p * 3.2 - fl * ph1 * C * 3.2 + 1.3) * (1.0 - w0);
  float shore = 1.0 - smoothstep(0.02, 0.16, depth);
  float foam = smoothstep(0.55, 0.8, fn) * (shore * 0.9 + clamp(spd - 0.45, 0.0, 1.0) * 0.7);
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
    // Oberfläche über dem ganzen Spielfeld, Höhe und Strömung je Bild aus der Simulation
    const g = new THREE.BufferGeometry();
    this.aPos = new THREE.BufferAttribute(new Float32Array(n * n * 3), 3);
    this.aFlow = new THREE.BufferAttribute(new Float32Array(n * n * 3), 3);
    this.aSed = new THREE.BufferAttribute(new Float32Array(n * n), 1);
    for (const a of [this.aPos, this.aFlow, this.aSed]) a.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', this.aPos);
    g.setAttribute('aFlow', this.aFlow);
    g.setAttribute('aSed', this.aSed);
    g.setIndex(gridIndex(n, n));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), HALF * 1.5);
    this.nGrid = n * n;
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
          flow.push(e.dx * sp, e.dz * sp, e.lv - Math.min(-0.03, rv.profile(Math.abs(d), e.lv)));
          sedA.push(0);
        }
      }
      const gi = gridIndex(ALONG.length, cols);
      for (const k of gi) idx.push(base + k);
    }
    const g2 = new THREE.BufferGeometry();
    g2.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g2.setAttribute('aFlow', new THREE.Float32BufferAttribute(flow, 3));
    g2.setAttribute('aSed', new THREE.Float32BufferAttribute(sedA, 1));
    g2.setIndex(idx);
    g2.computeBoundingSphere();
    const uniforms = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      uTime: { value: 0 },
      uSun: { value: new THREE.Vector3(0.45, 0.6, 0.35).normalize() },
      uDeep: { value: col(0x1c3434) },
      uShallow: { value: col(0x58735f) },
      uSkyTop: { value: col(0x6d9bd6) },
      uSkyHor: { value: col(0xc9d8e2) },
      uFoam: { value: col(0xe6ede8) },
      uMud: { value: col(0x7a5a3a) },
    }]);
    this.mat = new THREE.ShaderMaterial({ uniforms, vertexShader: WATER_VS, fragmentShader: WATER_FS, transparent: true, depthWrite: false, fog: true, side: THREE.DoubleSide });
    for (const geo of [g, g2]) {
      const m = new THREE.Mesh(geo, this.mat);
      m.frustumCulled = false;
      m.renderOrder = 1;
      world.scene.add(m);
    }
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
  syncMesh() {
    const sim = this.sim, n = sim.n, P = this.aPos.array, F = this.aFlow.array, S = this.aSed.array;
    const { b, d, vx, vz } = sim, sed = sim.sed;
    for (let j = 0, k = 0; j < n; j++) {
      const z = sim.x(j);
      for (let i = 0; i < n; i++, k++) {
        const dk = d[k];
        const wet = dk > 0.004;
        let y = b[k] + dk;
        if (!wet) {
          // Trockener Randpunkt: Wasserfläche flach ins Ufer verlängern, das Gelände schneidet sie ab
          // (sonst ziehen sich schräge Wasserfetzen die Böschung hinauf)
          let lv = -1e9;
          for (let q = 0; q < 8; q++) {
            const ni = i + NB8[q * 2], nj = j + NB8[q * 2 + 1];
            if (ni < 0 || nj < 0 || ni >= n || nj >= n) continue;
            const m = nj * n + ni;
            if (d[m] > 0.004 && b[m] + d[m] > lv) lv = b[m] + d[m];
          }
          y = lv > -1e8 ? Math.min(b[k] - 0.12, lv - 0.03) : b[k] - 0.12;
        }
        P[k * 3] = sim.x(i);
        P[k * 3 + 1] = y;
        P[k * 3 + 2] = z;
        F[k * 3] = vx[k];
        F[k * 3 + 1] = vz[k];
        F[k * 3 + 2] = wet ? dk : 0;
        S[k] = sed[k];
      }
    }
    this.aPos.needsUpdate = true;
    this.aFlow.needsUpdate = true;
    this.aSed.needsUpdate = true;
  }
  update(dt) {
    this.t += dt;
    this.mat.uniforms.uTime.value = this.t;
    if (this.sim.update(dt)) this.syncMesh();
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
    for (let gz = -30; gz <= 30; gz += 3.1) {
      for (let gx = -30; gx <= 30; gx += 3.1) {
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
    for (const [x, z] of [[-20, 4], [16, 24], [-27, 26], [24, 18], [-1, 3], [-16, 15], [10, 27]]) cand.push([x, z, false]);
    const w = {};
    for (const [x, z, con] of cand) {
      if (Math.abs(x) > 30.2 || Math.abs(z) > 30.2) continue;
      waterAt(x, z, 10, w);
      if (w.y < w.lv + 0.55) continue; // nicht im Wasser oder an der Böschungskante
      if (NAT.starts.some(([sx, sz]) => Math.hypot(x - sx, z - sz) < 7)) continue;
      if (NAT.fords.some(([fx, fz]) => Math.hypot(x - fx, z - fz) < 7)) continue; // Zufahrt zur Furt frei
      if (Math.hypot(x - HEAP.x, z - HEAP.z) < HEAP.r + 1.5) continue;
      if (Math.hypot(x - GRAVEL.x, z - GRAVEL.z) < GRAVEL.r + 1.5) continue;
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

  buildTreeMeshes() {
    const G0 = treeGeometries();
    const dec = this.trees.filter((t) => !t.con), con = this.trees.filter((t) => t.con);
    dec.forEach((t, k) => (t.k = k));
    con.forEach((t, k) => (t.k = k));
    const bark = noiseTexture(128, { base: 150, amp: 80, scale: 2, seed: 13 });
    bark.repeat.set(1, 3);
    const trunkMat = new THREE.MeshLambertMaterial({ color: col(0x6a5038), map: bark, vertexColors: true });
    const leafMat = new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true });
    const rootMat = new THREE.MeshLambertMaterial({ color: col(0x4a3524), vertexColors: true });
    const mk = (geo, mat, n, shadow) => {
      const m = new THREE.InstancedMesh(geo, mat, Math.max(1, n));
      m.count = n;
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.frustumCulled = false;
      m.castShadow = shadow;
      m.receiveShadow = false;
      this.world.scene.add(m);
      return m;
    };
    this.mDT = mk(G0.dTrunk, trunkMat, dec.length, true);
    this.mDC = mk(G0.dCrown, leafMat, dec.length, true);
    this.mCT = mk(G0.cTrunk, trunkMat, con.length, true);
    this.mCC = mk(G0.cCrown, leafMat, con.length, true);
    this.mRoot = mk(G0.root, rootMat, this.trees.length, false);
    const c = new THREE.Color();
    for (const t of this.trees) {
      if (t.con) this.mCC.setColorAt(t.k, c.copy(col(0x27462c)).lerp(col(0x3a5a30), t.tint));
      else this.mDC.setColorAt(t.k, c.copy(col(0x47732f)).lerp(col(0x6f8a34), t.tint));
      this.setMatrix(t);
    }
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
    if (t.con) { this.mCT.setMatrixAt(t.k, _m); this.mCC.setMatrixAt(t.k, _m); }
    else { this.mDT.setMatrixAt(t.k, _m); this.mDC.setMatrixAt(t.k, _m); }
    this.mRoot.setMatrixAt(t.i, _m);
    this.dirty = true;
  }

  placeRocks() {
    const T = this.world.terrain;
    const geos = [rockGeo(5), rockGeo(23), rockGeo(61)];
    const list = [[-14, 4, 0.75], [16, 21, 0.9], [-26, -3, 0.65], [25, -11, 0.8], [-6, -21, 0.7], [27, 25, 0.6], [-1, 8, 0.55], [-21, 24, 0.7]];
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
    this.rockMeshes = geos.map((g) => {
      const m = new THREE.InstancedMesh(g, mat, list.length);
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
    const ncx = clamp(mcx + mx, -30.5, 30.5), ncz = clamp(mcz + mz, -30.5, 30.5);
    t.dx = ndx; t.dz = ndz;
    t.x = ncx - ndx * L * 0.5;
    t.z = ncz - ndz * L * 0.5;
    t.chk = 0;
    if (Math.random() < 0.05) this.world.audio.shot('soil', 0.25, 0.25);
  }

  pushRock(o, mx, mz) {
    const d = Math.hypot(mx, mz);
    if (d < 1e-5) return;
    o.x = clamp(o.x + mx, -30.8, 30.8);
    o.z = clamp(o.z + mz, -30.8, 30.8);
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
        w.effects.dust(cx, cy + 0.4, cz, 5, 0x8f8468, 1.6);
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

  update(dt) {
    this.t += dt;
    // Bugwellen: fahrende Maschinen und der Löffel schieben Wasser vor sich her
    const sim = this.water.sim, ps = dt / WATER_DT;
    for (const v of this.world.vehicles) {
      const sp = v.speed || 0;
      if (Math.abs(sp) > 0.15) {
        const f = v.footprint();
        sim.push(f.x, f.z, f.hw, f.hl, v.yaw, Math.sin(v.yaw) * sp, Math.cos(v.yaw) * sp, 0.3 * ps);
      }
      const b = v.bucket;
      if (b && b.vel.lengthSq() > 0.09) {
        const lv = sim.levelAt(b.tip.x, b.tip.z);
        if (lv !== null && b.tip.y < lv) sim.push(b.tip.x, b.tip.z, b.width * 0.5, 0.45, Math.atan2(b.vel.x, b.vel.z), b.vel.x, b.vel.z, 0.5 * ps);
      }
    }
    const w = this.world.walker;
    if (w && w.active && Math.abs(w.speed) > 0.3) sim.push(w.pos.x, w.pos.z, 0.3, 0.3, w.yaw, Math.sin(w.yaw) * w.speed, Math.cos(w.yaw) * w.speed, 0.25 * ps);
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
        t.chk -= dt;
        if (t.chk <= 0) {
          t.chk = 0.4;
          this.settle(t);
        }
      }
    }
    if (this.dirty) {
      this.dirty = false;
      for (const m of [this.mDT, this.mDC, this.mCT, this.mCC, this.mRoot]) m.instanceMatrix.needsUpdate = true;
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
          if (lv !== null && T.height(v.pos.x, v.pos.z) < lv - 0.06) {
            const c = Math.cos(v.yaw), s = Math.sin(v.yaw);
            for (const side of [1, -1]) {
              E.dust(v.pos.x + s * v.hl + c * v.hw * side, lv + 0.1, v.pos.z + c * v.hl - s * v.hw * side, 2, 0xdfe8ec, 0.6 + sp * 0.15);
            }
            this.world.audio.shot('soil', 0.35, 0.25);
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
