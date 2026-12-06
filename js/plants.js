// Pflanzen rund um die Kamera: Wiesenblumen, Farne im Wald, Schilf am Ufer und Sträucher.
// Wie die Grasbüschel werden sie aus einem festen Raster gesetzt (immer gleich an derselben Stelle),
// wachsen nicht, wo gegraben, geschüttet oder gefahren wurde, und legen sich unter Maschinen flach.
import { rng, noise2, col, srgbToLinear } from './util.js';

// Farben im sRGB-Raum angeben, als lineare Werte speichern (wie die übrigen Szenenfarben)
const lin3 = (r, g, b) => [srgbToLinear(r), srgbToLinear(g), srgbToLinear(b)];
import { SURF } from './terrain.js';

const hash = (i, j, s) => {
  const h = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
  return h - Math.floor(h);
};

function geo(pos, colr, nor) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(colr, 3));
  if (nor) g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  else g.computeVertexNormals();
  return g;
}

// Blumen: ein paar Stängel mit Blütenköpfen (Farbe in die Ecken gebacken, Instanzfarbe nur zum Aufhellen)
function flowerGeometry(seed, head, center) {
  const r = rng(seed);
  const pos = [], c = [], nor = [];
  const n = 4 + ((r() * 4) | 0);
  const stem = lin3(0.3, 0.48, 0.2);
  for (let q = 0; q < n; q++) {
    const a = r() * 6.28, d = Math.sqrt(r()) * 0.12;
    const x = Math.cos(a) * d, z = Math.sin(a) * d, h = 0.22 + r() * 0.26;
    const lx = x + (r() - 0.5) * 0.05, lz = z + (r() - 0.5) * 0.05;
    const w = 0.01;
    pos.push(x - w, 0, z, x + w, 0, z, lx, h, lz);
    c.push(...stem, ...stem, ...stem);
    nor.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
    // Blütenkopf: kleiner Stern aus 5 Dreiecken, leicht geneigt
    const R = 0.045 + r() * 0.03;
    for (let p = 0; p < 5; p++) {
      const a0 = (p / 5) * 6.28, a1 = ((p + 0.5) / 5) * 6.28;
      pos.push(lx, h + 0.005, lz, lx + Math.cos(a0) * R, h, lz + Math.sin(a0) * R, lx + Math.cos(a1) * R * 0.45, h + 0.004, lz + Math.sin(a1) * R * 0.45);
      c.push(...center, ...head, ...head);
      nor.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
    }
  }
  return geo(pos, c, nor);
}

// Farn: Wedel strahlen aus der Mitte, gebogen, mit Fiedern
function fernGeometry(seed) {
  const r = rng(seed);
  const pos = [], c = [], nor = [];
  const n = 6 + ((r() * 3) | 0);
  for (let q = 0; q < n; q++) {
    const a = (q / n) * 6.28 + r() * 0.4;
    const L = 0.45 + r() * 0.35, rise = 0.32 + r() * 0.2;
    const ca = Math.cos(a), sa = Math.sin(a);
    const seg = 5;
    let px = 0, py = 0.02, pz = 0;
    for (let s = 1; s <= seg; s++) {
      const t = s / seg;
      const nx = ca * L * t, nz = sa * L * t, ny = 0.02 + rise * Math.sin(t * 2.4) * (1 - t * 0.35);
      const w = 0.11 * Math.sin(Math.PI * Math.min(1, t * 1.15)) + 0.012;
      // Fieder links und rechts als Dreiecke
      const ox = -sa * w, oz = ca * w;
      const g0 = 0.55 + 0.4 * t;
      const cc = lin3(0.2 * g0, 0.38 * g0, 0.12 * g0);
      pos.push(px, py, pz, nx + ox, ny - 0.03, nz + oz, nx, ny, nz);
      pos.push(px, py, pz, nx, ny, nz, nx - ox, ny - 0.03, nz - oz);
      c.push(...cc, ...cc, ...cc, ...cc, ...cc, ...cc);
      for (let k = 0; k < 6; k++) nor.push(0, 1, 0);
      px = nx; py = ny; pz = nz;
    }
  }
  return geo(pos, c, nor);
}

// Schilf: hohe, schmale Halme, einige mit braunem Kolben
function reedGeometry(seed) {
  const r = rng(seed);
  const pos = [], c = [], nor = [];
  const n = 9 + ((r() * 5) | 0);
  for (let q = 0; q < n; q++) {
    const a = r() * 6.28, d = Math.sqrt(r()) * 0.22;
    const x = Math.cos(a) * d, z = Math.sin(a) * d;
    const h = 0.9 + r() * 0.8, w = 0.016 + r() * 0.01;
    const lean = 0.05 + r() * 0.18;
    const tx = x + Math.cos(a) * lean, tz = z + Math.sin(a) * lean;
    const f = r() * 6.28, cx = Math.cos(f) * w, cz = Math.sin(f) * w;
    const base = lin3(0.34, 0.42, 0.2), tip = r() < 0.3 ? lin3(0.66, 0.6, 0.38) : lin3(0.46, 0.58, 0.27);
    pos.push(x - cx, 0, z - cz, x + cx, 0, z + cz, tx, h, tz);
    c.push(...base, ...base, ...tip);
    nor.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
    if (r() < 0.25) {
      // Rohrkolben
      const k0 = h * 0.74, k1 = h * 0.86, kw = 0.017;
      const bx = x + (tx - x) * 0.79, bz = z + (tz - z) * 0.79;
      const br = lin3(0.34, 0.22, 0.13);
      pos.push(bx - kw, k0, bz, bx + kw, k0, bz, bx + kw, k1, bz, bx - kw, k0, bz, bx + kw, k1, bz, bx - kw, k1, bz);
      pos.push(bx, k0, bz - kw, bx, k0, bz + kw, bx, k1, bz + kw, bx, k0, bz - kw, bx, k1, bz + kw, bx, k1, bz - kw);
      for (let k = 0; k < 12; k++) { c.push(...br); nor.push(0, 1, 0); }
    }
  }
  return geo(pos, c, nor);
}

// Strauch: mehrere kantige Laubballen, unten dunkler
function bushGeometry(seed) {
  const r = rng(seed);
  const parts = [];
  const n = 6 + ((r() * 3) | 0);
  for (let q = 0; q < n; q++) {
    const rad = 0.3 + r() * 0.22;
    const g = new THREE.IcosahedronGeometry(rad, 0).toNonIndexed();
    const a = (q / n) * 6.28 + r() * 0.8, d = q < 2 ? r() * 0.15 : 0.35 + r() * 0.35;
    g.scale(1 + r() * 0.25, 0.75 + r() * 0.3, 1 + r() * 0.25);
    g.rotateY(r() * 6.28);
    g.translate(Math.cos(a) * d, rad * 0.7 + (q < 2 ? 0.35 + r() * 0.3 : r() * 0.3), Math.sin(a) * d);
    parts.push(g);
  }
  const pos = [], c = [];
  for (const g of parts) {
    const p = g.attributes.position.array;
    for (let i = 0; i < p.length; i += 3) {
      pos.push(p[i], p[i + 1], p[i + 2]);
      const t = Math.min(1, Math.max(0, p[i + 1] / 1.0));
      const v = 0.55 + 0.5 * t + (r() - 0.5) * 0.12;
      c.push(v, v, v);
    }
  }
  const g = geo(pos, c);
  g.computeVertexNormals(); // nicht indiziert: kantige Flächen wie bei den Bäumen
  return g;
}

// Wiegen im Wind und flach unter Maschinen (wie beim Gras)
function swayMaterial(uTime, uVeh, opts) {
  const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: opts.double ? THREE.DoubleSide : THREE.FrontSide });
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uTime;
    sh.uniforms.uVeh = uVeh;
    if (opts.double) {
      sh.fragmentShader = sh.fragmentShader
        .replace('( gl_FrontFacing ) ? vLightFront : vLightBack', 'vLightFront')
        .replace('( gl_FrontFacing ) ? vIndirectFront : vIndirectBack', 'vIndirectFront');
    }
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uTime;\nuniform vec4 uVeh[6];')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
{
  vec2 ip = vec2(instanceMatrix[3].x, instanceMatrix[3].z);
  float flat_ = 1.0;
  for (int q = 0; q < 6; q++) {
    vec2 dd = ip - uVeh[q].xy;
    float c = cos(uVeh[q].w), s = sin(uVeh[q].w);
    vec2 l = vec2(dd.x * c - dd.y * s, dd.x * s + dd.y * c);
    vec2 hb = vec2(fract(uVeh[q].z) * 10.0, floor(uVeh[q].z) * 0.1);
    if (abs(l.x) < hb.x && abs(l.y) < hb.y) flat_ = ${opts.crush.toFixed(2)};
  }
  float sway = sin(uTime * 1.7 + ip.x * 0.55 + ip.y * 0.37) + 0.5 * sin(uTime * 2.9 + ip.x * 1.3 - ip.y * 0.9);
  float hgt = transformed.y;
  transformed.y *= flat_;
  transformed.x += sway * ${opts.sway.toFixed(3)} * hgt * flat_;
  transformed.z += sway * ${(opts.sway * 0.6).toFixed(3)} * hgt * flat_;
}`);
  };
  return mat;
}

// Pflanzenarten: Raster, Reichweite, Dichte, Geometrien
const KINDS = {
  flower: { sp: 0.9, R: 19, cap: 900 },
  fern: { sp: 1.5, R: 26, cap: 700 },
  reed: { sp: 0.6, R: 24, cap: 1500 },
  bush: { sp: 3.6, R: 48, cap: 420 },
};

export class PlantField {
  constructor(world, { scale = 1 } = {}) {
    this.world = world;
    this.scale = scale;
    this.cx = 1e9;
    this.cz = 1e9;
    this.t = 0;
    this.timer = 0;
    this.uTime = { value: 0 };
    this.uVeh = { value: [0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4(1e5, 1e5, 0, 0)) };
    const thin = swayMaterial(this.uTime, this.uVeh, { double: true, sway: 0.16, crush: 0.1 });
    const reedM = swayMaterial(this.uTime, this.uVeh, { double: true, sway: 0.07, crush: 0.12 });
    const bushM = swayMaterial(this.uTime, this.uVeh, { double: false, sway: 0.03, crush: 0.25 });
    const W = [1, 1, 1], Y = col(0xf2c818), V = col(0x8a5ccf), Wc = col(0xf4f2ea), Yc = col(0xe8b020);
    const mk = (g, mat, cap, shadow) => {
      const m = new THREE.InstancedMesh(g, mat, cap);
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.count = 0;
      m.frustumCulled = false;
      m.receiveShadow = true;
      m.castShadow = !!shadow;
      world.scene.add(m);
      return m;
    };
    const cs = (k, n) => Math.ceil((KINDS[k].cap * scale) / n);
    this.sets = {
      flower: [
        mk(flowerGeometry(3, [Wc.r, Wc.g, Wc.b], [Yc.r, Yc.g, Yc.b]), thin, cs('flower', 3)), // Margerite
        mk(flowerGeometry(7, [Y.r, Y.g, Y.b], [Y.r, Y.g * 0.9, Y.b]), thin, cs('flower', 3)), // Hahnenfuß
        mk(flowerGeometry(13, [V.r, V.g, V.b], [V.r * 0.8, V.g * 0.8, V.b]), thin, cs('flower', 3)), // Glockenblume
      ],
      fern: [mk(fernGeometry(5), thin, cs('fern', 2)), mk(fernGeometry(19), thin, cs('fern', 2))],
      reed: [mk(reedGeometry(8), reedM, cs('reed', 2)), mk(reedGeometry(29), reedM, cs('reed', 2))],
      bush: [mk(bushGeometry(4), bushM, cs('bush', 3), true), mk(bushGeometry(15), bushM, cs('bush', 3), true), mk(bushGeometry(41), bushM, cs('bush', 3), true)],
    };
    this.W = W;
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._p = new THREE.Vector3();
    this._s = new THREE.Vector3();
    this._c = new THREE.Color();
    this._up = new THREE.Vector3(0, 1, 0);
    this.col = [0, 0, 0];
    this.bushTint = [col(0x4f7a2c), col(0x5d8a34), col(0x44692a), col(0x6b8f3a)];
  }

  // unberührter Boden an dieser Stelle?
  untouched(k) {
    const T = this.world.terrain;
    if (T.fill[k] > 0.008 || T.wear[k] > 0.04) return false;
    if (T.h0[k] - T.h[k] > 0.03) return false;
    if (T.pave && T.pave0[k] > 0) return false;
    if (T.zone[k]) return false;
    return true;
  }

  rebuild(cx, cz) {
    const T = this.world.terrain;
    const nat = this.world.nature;
    const W = nat ? nat.water : null, sim = W ? W.sim : null;
    const E = T.half - 0.8;
    const { _m, _q, _p, _s, _c, _up } = this;
    // nicht in Findlinge hinein
    const rocks = nat ? nat.rocks.filter((o) => Math.hypot(o.x - cx, o.z - cz) < KINDS.bush.R + 3) : [];
    const occupied = (x, z, r) => rocks.some((o) => (o.x - x) ** 2 + (o.z - z) ** 2 < (o.r + r) ** 2);
    for (const kind of Object.keys(KINDS)) {
      const K = KINDS[kind], sp = K.sp, R = K.R * (kind === 'bush' ? 1 : Math.sqrt(this.scale)), R2 = R * R;
      const meshes = this.sets[kind];
      const lim = meshes[0].instanceMatrix.count;
      const cnt = meshes.map(() => 0);
      const seed = kind === 'flower' ? 11 : kind === 'fern' ? 23 : kind === 'reed' ? 37 : 53;
      const i0 = Math.floor((cx - R) / sp), i1 = Math.ceil((cx + R) / sp);
      const j0 = Math.floor((cz - R) / sp), j1 = Math.ceil((cz + R) / sp);
      for (let j = j0; j <= j1; j++) {
        for (let i = i0; i <= i1; i++) {
          const x = i * sp + (hash(i, j, seed + 2) - 0.5) * sp * 0.9, z = j * sp + (hash(i, j, seed + 3) - 0.5) * sp * 0.9;
          const dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
          if (d2 > R2 || Math.abs(x) > E || Math.abs(z) > E) continue;
          const gi = Math.round(T.gx(x)), gj = Math.round(T.gx(z));
          const k = gj * T.V + gi;
          if (!this.untouched(k)) continue;
          const surf = T.surf[k];
          const hs = hash(i, j, seed + 1);
          const g = T.height(x, z);
          let ok = false, s = 1;
          if (kind === 'flower') {
            if (surf !== 0) continue;
            // Blumen in Flecken
            const patch = noise2(x * 0.09 + 3.1, z * 0.09 - 7.7);
            if (hs > 0.22 + Math.max(0, patch) * 0.9) continue;
            ok = true; s = 0.8 + hash(i, j, seed + 6) * 0.5;
          } else if (kind === 'fern') {
            if (surf !== SURF.FOREST) continue;
            if (hs > 0.42) continue;
            ok = true; s = 0.7 + hash(i, j, seed + 6) * 0.7;
          } else if (kind === 'reed') {
            if (!sim) continue;
            if (surf !== SURF.SAND && surf !== SURF.BED) continue;
            const lv = W.levelAt(x, z);
            if (lv !== null) {
              const dep = lv - g;
              const q = sim.idx(x, z);
              if (dep > 0.38 || Math.abs(sim.vx[q]) + Math.abs(sim.vz[q]) > 0.35) continue;
              if (hs > 0.75) continue;
            } else if (surf !== SURF.SAND || hs > 0.2) continue;
            ok = true; s = 0.75 + hash(i, j, seed + 6) * 0.5;
          } else {
            // Sträucher: Waldrand und Unterholz, einzeln auf Wiesen und an Hängen
            if (surf !== 0 && surf !== SURF.FOREST) continue;
            if (W && W.levelAt(x, z) !== null) continue;
            const thick = surf === SURF.FOREST ? 0.36 : 0.12 + Math.max(0, noise2(x * 0.05 - 1.3, z * 0.05 + 2.2)) * 0.25;
            if (hs > thick) continue;
            if (occupied(x, z, 0.9)) continue;
            ok = true; s = 0.7 + hash(i, j, seed + 6) * 0.8;
            // am Rand der Reichweite klein werden lassen (kein hartes Auftauchen)
            const e = Math.sqrt(d2) / R;
            if (e > 0.8) s *= Math.max(0.05, (1 - e) / 0.2);
          }
          if (!ok) continue;
          // steile Stellen: keine Blumen und kein Schilf
          if (kind !== 'bush' && kind !== 'fern') {
            const hl = T.h[k - 1], hr = T.h[k + 1], hu = T.h[k - T.V], hd = T.h[k + T.V];
            if (Math.abs(hr - hl) > 0.25 || Math.abs(hd - hu) > 0.25) continue;
          }
          const type = (hash(i, j, seed + 5) * meshes.length) | 0;
          if (cnt[type] >= lim) continue;
          _q.setFromAxisAngle(_up, hash(i, j, seed + 7) * 6.28);
          _m.compose(_p.set(x, g - 0.03, z), _q, _s.set(s, s * (0.85 + hash(i, j, seed + 8) * 0.35), s));
          const m = meshes[type];
          m.setMatrixAt(cnt[type], _m);
          if (kind === 'bush') {
            const tc = this.bushTint[(hash(i, j, seed + 9) * 4) | 0];
            const f = 0.9 + hash(i, j, seed + 10) * 0.2;
            m.setColorAt(cnt[type], _c.setRGB(tc.r * f * 1.3, tc.g * f * 1.3, tc.b * f * 1.3));
          } else {
            const f = 0.9 + hash(i, j, seed + 9) * 0.2;
            m.setColorAt(cnt[type], _c.setRGB(f, f, f));
          }
          cnt[type]++;
        }
      }
      meshes.forEach((m, q) => {
        m.count = cnt[q];
        m.instanceMatrix.needsUpdate = true;
        if (m.instanceColor) m.instanceColor.needsUpdate = true;
      });
    }
    this.cx = cx;
    this.cz = cz;
  }

  update(dt, center) {
    this.t += dt;
    this.uTime.value = this.t;
    this.timer -= dt;
    if (Math.hypot(center.x - this.cx, center.z - this.cz) > 3.5 || this.timer <= 0) {
      this.timer = 1.5;
      this.rebuild(center.x, center.z);
    }
    const V = this.uVeh.value;
    const list = this.world.vehicles;
    for (let q = 0; q < V.length; q++) {
      const v = list[q];
      if (!v || !v.footprint) { V[q].set(1e5, 1e5, 0.01, 0); continue; }
      const f = v.footprint();
      const hw = Math.min(0.99, (f.hw + 0.3) / 10), hl = Math.round((f.hl + 0.4) * 10);
      V[q].set(f.x, f.z, hl + hw, v.yaw);
    }
  }
}
