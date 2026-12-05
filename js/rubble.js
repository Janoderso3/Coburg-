// Erdbrocken und Kiesel als echte 3D-Körper auf losem Boden rund um die Kamera.
// Lose Erde (Aushub, Haufen, abgekippte Ladung) liegt als Feld aus kantigen Klumpen da,
// Kies als viele helle Steinchen. Die Körper folgen dem Gelände: wird gegraben oder
// aufgeschüttet, werden sie in der Umgebung neu verteilt.
import { MAT } from './terrain.js';
import { srgbToLinear } from './util.js';

const hash = (i, j, s) => {
  const h = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
  return h - Math.floor(h);
};

// kantiger Brocken: Ikosaeder mit verschobenen Ecken, flache Facetten
function lumpGeometry(seed, detail, flat) {
  const g = new THREE.IcosahedronGeometry(1, detail);
  const pos = g.attributes.position;
  const jit = new Map();
  let s = seed;
  const rnd = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < pos.count; i++) {
    const key = `${pos.getX(i).toFixed(3)},${pos.getY(i).toFixed(3)},${pos.getZ(i).toFixed(3)}`;
    let f = jit.get(key);
    if (f === undefined) { f = 0.7 + rnd() * 0.55; jit.set(key, f); }
    pos.setXYZ(i, pos.getX(i) * f, pos.getY(i) * f * flat, pos.getZ(i) * f);
  }
  g.computeVertexNormals();
  return g;
}

export class RubbleField {
  constructor(world, { radius = 17, max = 5200, stones = 7000 } = {}) {
    this.world = world;
    this.R = radius;
    this.Rg = radius * 0.72; // Kiesel nur näher an der Kamera
    // wirksame Radien: schrumpfen, wenn der Puffer nicht reicht (große Kiesflächen), damit der Rand weich ausläuft
    this.effL = this.R;
    this.effS = this.Rg;
    this.cx = 1e9;
    this.cz = 1e9;
    this.ver = -1;
    this.timer = 0;
    this.cool = 0;
    const mat = new THREE.MeshLambertMaterial({ color: 0xffffff });
    const mk = (geo, cap) => {
      const m = new THREE.InstancedMesh(geo, mat, cap);
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.count = 0;
      m.frustumCulled = false;
      m.receiveShadow = true;
      m.castShadow = false;
      world.scene.add(m);
      return m;
    };
    // drei Klumpenformen für Erde, zwei Steinformen für Kies
    this.lumps = [lumpGeometry(11, 0, 0.75), lumpGeometry(29, 0, 0.62), lumpGeometry(53, 0, 0.85)].map((g) => mk(g, Math.ceil(max / 3)));
    this.stones = [new THREE.OctahedronGeometry(1, 0), lumpGeometry(71, 0, 0.6)].map((g, q) => {
      if (q === 0) { g.scale(1, 0.55, 0.8); g.computeVertexNormals(); }
      return mk(g, Math.ceil(stones / 2));
    });
    // Rasterzellen nach Abstand sortiert: bei vollem Puffer fehlen nur die entferntesten
    const offsets = (sp, R) => {
      const n = Math.ceil(R / sp) + 1, L = [];
      for (let dj = -n; dj <= n; dj++) for (let di = -n; di <= n; di++) if ((di * di + dj * dj) * sp * sp <= (R + sp) * (R + sp)) L.push([di, dj, di * di + dj * dj]);
      L.sort((p, q) => p[2] - q[2]);
      const out = new Int16Array(L.length * 2);
      L.forEach((o, q) => { out[q * 2] = o[0]; out[q * 2 + 1] = o[1]; });
      return out;
    };
    this.offL = offsets(0.3, this.R);
    this.offS = offsets(0.17, this.Rg);
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._e = new THREE.Euler();
    this._p = new THREE.Vector3();
    this._s = new THREE.Vector3();
    this._c = new THREE.Color();
    this.col = [0, 0, 0];
  }

  // Wie viel loses Material liegt an der Stelle? 0 = keins. Art: 1 Erde, 2 Kies, 3 dunkle Schollen
  kindAt(k) {
    const T = this.world.terrain;
    const fl = T.fill[k];
    if (fl > 0.012) {
      const m = T.fillMat[k];
      if (m === MAT.SOIL || m === MAT.NATURAL) return fl > 0.03 ? 1 : 0;
      if (m === MAT.GRAVEL) return 2;
      if (m === MAT.MILLINGS || m === MAT.ASPHALT || m === MAT.RUBBLE) return 3;
      return 0;
    }
    if (T.pave && T.pave0[k] > 0) return 0;
    // frisch abgegrabener Boden: einzelne Klumpen
    if (T.h0[k] - T.h[k] > 0.06) return 4;
    if (T.surf[k] === MAT.GRAVEL) return 2;
    return 0;
  }

  rebuild(cx, cz) {
    const T = this.world.terrain, W = this.world.nature ? this.world.nature.water : null;
    const { _m, _q, _e, _p, _s, _c } = this;
    const E = T.half - 0.6;
    const lim = this.lumps[0].instanceMatrix.count, slim = this.stones[0].instanceMatrix.count;
    const cnt = [0, 0, 0], scnt = [0, 0];
    let fullL = -1, fullS = -1;
    const wet = (x, z) => {
      if (!W) return false;
      const lv = W.levelAt(x, z);
      return lv !== null && lv > T.height(x, z) + 0.04;
    };
    // Erdklumpen: Raster 0,3 m
    {
      const sp = 0.3, R = this.effL, R2 = R * R, O = this.offL;
      const ic = Math.round(cx / sp), jc = Math.round(cz / sp);
      for (let q = 0; q < O.length; q += 2) {
        {
          const i = ic + O[q], j = jc + O[q + 1];
          const x = i * sp + (hash(i, j, 2) - 0.5) * sp, z = j * sp + (hash(i, j, 3) - 0.5) * sp;
          if (Math.abs(x) > E || Math.abs(z) > E) continue;
          const dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
          if (d2 > R2) continue;
          const gi = Math.round(T.gx(x)), gj = Math.round(T.gx(z));
          const k = gj * T.V + gi;
          const kind = this.kindAt(k);
          if (kind !== 1 && kind !== 3 && kind !== 4) continue;
          // an der steilen Grubenkante keine Klumpen (sie stünden sonst wie Zähne über den Rand)
          if (kind === 4 && (Math.abs(T.h[k + 1] - T.h[k - 1]) > 0.3 || Math.abs(T.h[k + T.V] - T.h[k - T.V]) > 0.3)) continue;
          const h = hash(i, j, 1);
          // Dichte: dicke lose Schicht voll bedeckt, dünne und abgegrabene Flächen lückig, am Rand ausdünnen
          let dens = kind === 4 ? 0.22 : kind === 3 ? 0.5 : Math.min(1, 0.35 + T.fill[k] * 4);
          if (d2 > R2 * 0.55) dens *= 1 - (d2 / R2 - 0.55) / 0.45;
          if (h > dens) continue;
          if (wet(x, z)) continue;
          const type = (hash(i, j, 5) * 3) | 0;
          if (cnt[type] >= lim) { if (fullL < 0) fullL = d2; continue; }
          const big = hash(i, j, 6);
          const sz = kind === 3 ? 0.06 + big * 0.08 : 0.08 + big * big * 0.17;
          const y = T.height(x, z) - sz * 0.32;
          _e.set((hash(i, j, 7) - 0.5) * 0.8, hash(i, j, 8) * 6.28, (hash(i, j, 9) - 0.5) * 0.8);
          _q.setFromEuler(_e);
          _m.compose(_p.set(x, y, z), _q, _s.set(sz * (0.9 + hash(i, j, 10) * 0.4), sz, sz * (0.9 + hash(i, j, 11) * 0.4)));
          const m = this.lumps[type];
          m.setMatrixAt(cnt[type], _m);
          T.vertexColor(gi, gj, this.col);
          // hellere und dunklere Klumpen, damit das Feld körnig wirkt
          const f = 0.62 + hash(i, j, 12) * 0.66;
          m.setColorAt(cnt[type], _c.setRGB(this.col[0] * f, this.col[1] * f, this.col[2] * f));
          cnt[type]++;
        }
      }
    }
    // Kiesel: Raster 0,17 m, kleiner Radius
    {
      const sp = 0.17, R = this.effS, R2 = R * R, O = this.offS;
      const ic = Math.round(cx / sp), jc = Math.round(cz / sp);
      for (let q = 0; q < O.length; q += 2) {
        {
          const i = ic + O[q], j = jc + O[q + 1];
          const x = i * sp + (hash(i, j, 22) - 0.5) * sp, z = j * sp + (hash(i, j, 23) - 0.5) * sp;
          if (Math.abs(x) > E || Math.abs(z) > E) continue;
          const dx = x - cx, dz = z - cz, d2 = dx * dx + dz * dz;
          if (d2 > R2) continue;
          const gi = Math.round(T.gx(x)), gj = Math.round(T.gx(z));
          const k = gj * T.V + gi;
          if (this.kindAt(k) !== 2) continue;
          let dens = 0.92;
          if (d2 > R2 * 0.55) dens *= 1 - (d2 / R2 - 0.55) / 0.45;
          if (hash(i, j, 21) > dens) continue;
          const type = hash(i, j, 25) < 0.5 ? 0 : 1;
          if (scnt[type] >= slim) { if (fullS < 0) fullS = d2; continue; }
          const sz = 0.04 + Math.pow(hash(i, j, 26), 2) * 0.08;
          const y = T.height(x, z) - sz * 0.2;
          _e.set((hash(i, j, 27) - 0.5) * 1.2, hash(i, j, 28) * 6.28, (hash(i, j, 29) - 0.5) * 1.2);
          _q.setFromEuler(_e);
          _m.compose(_p.set(x, y, z), _q, _s.set(sz * (0.9 + hash(i, j, 30) * 0.5), sz, sz));
          const m = this.stones[type];
          m.setMatrixAt(scnt[type], _m);
          // eigene Gesteinsfarbe: meist hellgrau mit Blaustich, einige fast weiß, einige dunkel, wenige bräunlich
          const v = hash(i, j, 31);
          const lum = v > 0.86 ? 0.86 : v < 0.14 ? 0.34 + v : 0.52 + (v - 0.14) * 0.4;
          const warm = hash(i, j, 32) < 0.12 ? 0.05 : 0;
          m.setColorAt(scnt[type], _c.setRGB(srgbToLinear(lum + warm), srgbToLinear(lum + warm * 0.3), srgbToLinear(Math.min(1, lum * 1.03 + 0.015 - warm))));
          scnt[type]++;
        }
      }
    }
    const fin = (m, n) => {
      m.count = n;
      m.instanceMatrix.needsUpdate = true;
      m.instanceColor.needsUpdate = true;
    };
    this.lumps.forEach((m, q) => fin(m, cnt[q]));
    this.stones.forEach((m, q) => fin(m, scnt[q]));
    // Radius anpassen: voll → auf den erreichten Abstand verkleinern, viel Platz → langsam wieder wachsen
    const adapt = (eff, max, full, used) => (full >= 0 ? Math.max(4, Math.sqrt(full) * 0.97) : used < 0.7 ? Math.min(max, eff * 1.15 + 0.3) : eff);
    this.effL = adapt(this.effL, this.R, fullL, Math.max(...cnt) / lim);
    this.effS = adapt(this.effS, this.Rg, fullS, Math.max(...scnt) / slim);
    this.cx = cx;
    this.cz = cz;
    this.ver = T.version || 0;
  }

  update(dt, center) {
    const T = this.world.terrain;
    this.timer -= dt;
    this.cool -= dt;
    const moved = Math.hypot(center.x - this.cx, center.z - this.cz) > 2.5;
    let changed = false;
    if (!moved && this.cool <= 0 && (T.version || 0) !== this.ver) {
      const R = this.R;
      changed = T.changedSince(this.ver, Math.floor(T.gx(this.cx - R)), Math.floor(T.gx(this.cz - R)), Math.ceil(T.gx(this.cx + R)), Math.ceil(T.gx(this.cz + R)));
      if (!changed) this.ver = T.version || 0;
    }
    if (moved || changed || this.timer <= 0) {
      this.timer = 4;
      this.cool = 0.3;
      this.rebuild(center.x, center.z);
    }
  }
}
