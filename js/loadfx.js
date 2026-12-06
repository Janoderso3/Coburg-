// Lade-Darstellung: Brocken rollen beim Graben in Löffel/Schaufel, liegen dort als Haufen
// und bleiben in der Mulde als Haufen dort liegen, wo sie hineinfallen.
import { MAT, MAT_HEX } from './terrain.js';
import { rockGeometry, CLOD_COLOR } from './effects.js';
import { col, clamp } from './util.js';
import { looseMaterial, setLooseKind } from './soiltex.js';

const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _e = new THREE.Euler(), _s = new THREE.Vector3();
const _p = new THREE.Vector3(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _v = new THREE.Vector3();
const _q2 = new THREE.Quaternion();
const colCache = {};
const lcol = (hex) => colCache[hex] || (colCache[hex] = col(hex));
const pickCol = (mat) => {
  const c = CLOD_COLOR[mat] || CLOD_COLOR[MAT.SOIL];
  return c[(Math.random() * c.length) | 0];
};
let _geo = null, _mat = null;
function chunkGeo() { return _geo || (_geo = rockGeometry(97)); }
function chunkMat() { return _mat || (_mat = new THREE.MeshLambertMaterial({ color: 0xffffff })); }

function makeInstanced(max, parent) {
  const m = new THREE.InstancedMesh(chunkGeo(), chunkMat(), max);
  m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3).setUsage(THREE.DynamicDrawUsage);
  m.count = 0;
  m.castShadow = true;
  m.frustumCulled = false;
  parent.add(m);
  return m;
}
function randQuat() {
  return new THREE.Quaternion().setFromEuler(_e.set(Math.random() * 6.3, Math.random() * 6.3, Math.random() * 6.3));
}

// ---------------- Löffel / Schaufel ----------------
export class BucketFx {
  constructor(bucket, o) {
    this.b = bucket;
    this.chunkR = o.chunkR;
    this.slotN = o.slots || 34;
    this.max = this.slotN + 40;
    this.mesh = makeInstanced(this.max, bucket.group);
    // Liegeplätze der Brocken auf der sichtbaren (offenen) Seite des Haufens
    const open = bucket.openL;
    this.slots = [];
    while (this.slots.length < this.slotN) {
      _v.set(Math.random() * 2 - 1, Math.random() * 2 - 1, Math.random() * 2 - 1);
      const l = _v.length();
      if (l > 1 || l < 0.2) continue;
      _v.divideScalar(l);
      if (_v.dot(open) < -0.15) continue;
      this.slots.push({ d: _v.clone(), k: 0.8 + Math.random() * 0.25, sz: 0.6 + Math.random() * 0.55, q: randQuat(), c: Math.random() });
    }
    this.fly = [];
    this.flyAcc = 0;
    this.mat = MAT.SOIL;
  }
  // Punkt auf dem aktuellen Haufen (lokal) für Liegeplatz i
  slotPos(i, out) {
    const b = this.b, sl = this.slots[i], c = b.content;
    return out.set(sl.d.x * c.scale.x * sl.k, sl.d.y * c.scale.y * sl.k, sl.d.z * c.scale.z * sl.k).add(c.position);
  }
  // Brocken vom Boden vor der Schneide (Weltkoordinaten) rollt in den Löffel
  launch(wx, wy, wz, r, colHex, q) {
    if (this.fly.length >= this.max - this.slotN) return;
    const g = this.b.group;
    const start = g.worldToLocal(_p.set(wx, wy, wz)).clone();
    const target = (Math.random() * this.slotN) | 0;
    this.fly.push({
      s: start, t: 0, dur: 0.32 + Math.random() * 0.3, slot: target, r,
      col: colHex, q: q ? q.clone() : randQuat(), ax: new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).normalize(),
    });
  }
  // beim Schneiden: Material vor der Schneide wird sichtbar mitgerissen
  onCut(vol, mat) {
    const b = this.b;
    this.mat = mat;
    this.flyAcc += vol;
    const step = b.cap * 0.022;
    let n = 0;
    const T = b.world.terrain;
    while (this.flyAcc > step && n < 3) {
      this.flyAcc -= step;
      n++;
      const t = (Math.random() - 0.5) * b.width * 0.85;
      const ahead = 0.12 + Math.random() * 0.4;
      const x = b.tip.x + b.side.x * t + b.tipDir.x * ahead;
      const z = b.tip.z + b.side.z * t + b.tipDir.z * ahead;
      const r = this.chunkR * (0.55 + Math.random() * 0.6);
      const y = Math.max(b.tip.y, T.height(x, z)) + r * 0.4;
      this.launch(x, y, z, r, pickCol(mat));
    }
    if (this.flyAcc > step * 4) this.flyAcc = step * 4;
  }
  update(dt) {
    const b = this.b, m = this.mesh;
    let n = 0;
    // Haufen im Löffel
    const f = clamp(b.load / b.cap, 0, 1.15);
    const vis = b.content.visible ? Math.min(this.slotN, Math.round(this.slotN * Math.min(1, f * 1.25 + 0.1))) : 0;
    const cols = CLOD_COLOR[b.mat] || CLOD_COLOR[MAT.SOIL];
    const s0 = Math.cbrt(Math.max(0.05, f));
    for (let i = 0; i < vis; i++) {
      const sl = this.slots[i];
      this.slotPos(i, _p);
      const r = this.chunkR * sl.sz * (0.7 + 0.3 * s0);
      _s.set(r, r * 0.85, r);
      _m.compose(_p, sl.q, _s);
      m.setMatrixAt(n, _m);
      m.setColorAt(n, lcol(cols[((sl.c * cols.length) | 0) % cols.length]));
      n++;
    }
    // fliegende Brocken: über die Schneide in den Löffel
    let k = 0;
    const tipL = b.tipL;
    for (let i = 0; i < this.fly.length; i++) {
      const o = this.fly[i];
      o.t += dt / o.dur;
      if (o.t >= 1) continue;
      this.fly[k++] = o;
      const t = o.t, u = 1 - t;
      this.slotPos(o.slot, _b);
      // Bezier: Start -> über die Schneide -> Liegeplatz
      _a.copy(tipL).addScaledVector(b.openL, 0.12 + o.r);
      _p.copy(o.s).multiplyScalar(u * u).addScaledVector(_a, 2 * u * t).addScaledVector(_b, t * t);
      _q2.setFromAxisAngle(o.ax, dt * 9);
      o.q.premultiply(_q2);
      const r = o.r * (1 - 0.25 * t);
      _s.set(r, r * 0.85, r);
      _m.compose(_p, o.q, _s);
      if (n < this.max) {
        m.setMatrixAt(n, _m);
        m.setColorAt(n, lcol(o.col));
        n++;
      }
    }
    this.fly.length = k;
    m.count = n;
    m.instanceMatrix.needsUpdate = true;
    m.instanceColor.needsUpdate = true;
  }
}

// ---------------- Mulde ----------------
// Höhenfeld im Muldenkoordinatensystem (x quer, z längs, Heck bei z0) und liegende Brocken obenauf.
export class BedHeap {
  constructor(parent, o) {
    this.W = o.W; this.L = o.L; this.z0 = o.z0; this.fy = o.floorY;
    this.nx = o.nx || 8;
    this.nz = o.nz || Math.max(8, Math.round(o.L / 0.3));
    this.cw = this.W / this.nx; this.cl = this.L / this.nz;
    this.area = this.cw * this.cl;
    this.h = new Float32Array(this.nx * this.nz);
    this.total = 0;
    this.dirty = true;
    this.mat = MAT.SOIL;
    // Oberfläche
    const NX = this.nx + 1, NZ = this.nz + 1;
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(NX * NZ * 3);
    for (let k = 0; k < NZ; k++) for (let i = 0; i < NX; i++) {
      const v = (k * NX + i) * 3;
      pos[v] = -this.W / 2 + i * this.cw; pos[v + 1] = this.fy; pos[v + 2] = this.z0 + k * this.cl;
    }
    const idx = [];
    for (let k = 0; k < this.nz; k++) for (let i = 0; i < this.nx; i++) {
      const a = k * NX + i, b = a + 1, c = a + NX, d = c + 1;
      idx.push(a, c, b, b, c, d);
    }
    g.setIndex(idx);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.computeVertexNormals();
    this.geo = g;
    this.mesh = new THREE.Mesh(g, looseMaterial(0x5a4030));
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = true;
    this.mesh.visible = false;
    parent.add(this.mesh);
    // liegende Brocken
    this.maxChunks = o.maxChunks || 90;
    this.chunks = [];
    this.cmesh = makeInstanced(this.maxChunks, parent);
    this.time = 0;
  }
  cellAt(x, z) {
    const i = clamp(Math.floor((x + this.W / 2) / this.cw), 0, this.nx - 1);
    const k = clamp(Math.floor((z - this.z0) / this.cl), 0, this.nz - 1);
    return k * this.nx + i;
  }
  // Höhe der Oberfläche über dem Boden (bilinear über Zellmitten)
  heightAt(x, z) {
    const fx = clamp((x + this.W / 2) / this.cw - 0.5, 0, this.nx - 1), fz = clamp((z - this.z0) / this.cl - 0.5, 0, this.nz - 1);
    const i = Math.min(this.nx - 2, Math.floor(fx)), k = Math.min(this.nz - 2, Math.floor(fz));
    const tx = fx - i, tz = fz - k, h = this.h, nx = this.nx;
    const a = h[k * nx + i], b = h[k * nx + i + 1], c = h[(k + 1) * nx + i], d = h[(k + 1) * nx + i + 1];
    return (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz;
  }
  // Material landet bei (x, z)
  addAt(x, z, vol, mat) {
    this.mat = mat;
    const fx = (x + this.W / 2) / this.cw - 0.5, fz = (z - this.z0) / this.cl - 0.5;
    const ci = Math.round(fx), ck = Math.round(fz);
    let wsum = 0;
    const ws = this._ws || (this._ws = []);
    ws.length = 0;
    for (let dk = -1; dk <= 1; dk++) for (let di = -1; di <= 1; di++) {
      const i = ci + di, k = ck + dk;
      if (i < 0 || k < 0 || i >= this.nx || k >= this.nz) continue;
      const d2 = (i - fx) * (i - fx) + (k - fz) * (k - fz);
      const w = Math.exp(-d2 * 1.2);
      ws.push(k * this.nx + i, w);
      wsum += w;
    }
    for (let j = 0; j < ws.length; j += 2) this.h[ws[j]] += (vol * ws[j + 1]) / wsum / this.area;
    this.total += vol;
    this.dirty = true;
    // neue Ladung verschüttet Brocken, die dort schon liegen
    for (let j = this.chunks.length - 1; j >= 0; j--) {
      const c = this.chunks[j];
      if (this.time - c.born < 0.6) continue;
      const dx = c.x - x, dz = c.z - z;
      if (dx * dx + dz * dz < 0.12 && Math.random() < vol / 0.04) this.chunks.splice(j, 1);
    }
  }
  // Brocken bleibt obenauf liegen
  addChunk(x, z, r, colHex, q) {
    if (this.chunks.length >= this.maxChunks) this.chunks.shift();
    const hw = this.W / 2 - r * 0.6;
    this.chunks.push({ x: clamp(x, -hw, hw), z: clamp(z, this.z0 + r * 0.6, this.z0 + this.L - r * 0.6), r, col: colHex, q: q ? q.clone() : randQuat(), born: this.time });
  }
  // gleichmäßig aus der Mitte (Verladesilo, Spielstand)
  addSpread(vol, mat) {
    let wsum = 0;
    const N = this.nx * this.nz;
    const wt = this._wt || (this._wt = new Float32Array(N));
    for (let k = 0; k < this.nz; k++) for (let i = 0; i < this.nx; i++) {
      const u = ((i + 0.5) / this.nx - 0.5) * 2, w = ((k + 0.5) / this.nz - 0.5) * 2;
      const v = Math.max(0.05, (1 - u * u * 0.7) * (1 - w * w * 0.6));
      wt[k * this.nx + i] = v; wsum += v;
    }
    for (let j = 0; j < N; j++) this.h[j] += (vol * wt[j]) / wsum / this.area;
    this.total += vol;
    this.mat = mat;
    this.dirty = true;
  }
  // Abkippen: Material verlässt die Mulde am Heck
  removeRear(vol) {
    let need = vol / this.area;
    for (let k = 0; k < this.nz && need > 1e-6; k++) {
      for (let pass = 0; pass < 2 && need > 1e-6; pass++) {
        for (let i = 0; i < this.nx && need > 1e-6; i++) {
          const j = k * this.nx + i;
          const take = Math.min(this.h[j], pass === 0 ? need / (this.nx - i) : need);
          this.h[j] -= take;
          need -= take;
        }
      }
    }
    const got = vol - need * this.area;
    this.total = Math.max(0, this.total - got);
    if (need > 1e-6) this.clear();
    this.dirty = true;
  }
  clear() {
    this.h.fill(0);
    this.total = 0;
    this.chunks.length = 0;
    this.dirty = true;
  }
  // Schüttwinkel: zu steile Stufen rutschen ab (in geneigter Mulde Richtung Heck)
  relax(tilt) {
    const nx = this.nx, nz = this.nz, h = this.h;
    const ca = Math.cos(tilt), sa = Math.sin(tilt);
    const mx = 0.72 * this.cw, mz = 0.72 * this.cl;
    let moved = 0;
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) {
      const j = k * nx + i;
      if (i + 1 < nx) {
        const d = (h[j] - h[j + 1]) * ca;
        if (Math.abs(d) > mx) {
          const m = ((Math.abs(d) - mx) / ca) * 0.35 * Math.sign(d);
          const t = m > 0 ? Math.min(m, h[j]) : -Math.min(-m, h[j + 1]);
          h[j] -= t; h[j + 1] += t; moved += Math.abs(t);
        }
      }
      if (k + 1 < nz) {
        const d = (h[j] - h[j + nx]) * ca - this.cl * sa;
        if (Math.abs(d) > mz) {
          const m = ((Math.abs(d) - mz) / ca) * 0.35 * Math.sign(d);
          const t = m > 0 ? Math.min(m, h[j]) : -Math.min(-m, h[j + nx]);
          h[j] -= t; h[j + nx] += t; moved += Math.abs(t);
        }
      }
    }
    return moved;
  }
  // je Bild: an die tatsächliche Ladung angleichen, abrutschen lassen, Darstellung
  update(dt, cargo, mat, tilt, dumping) {
    this.time += dt;
    const d = cargo - this.total;
    if (d > 1e-4) this.addSpread(d, mat);
    else if (d < -1e-4) this.removeRear(-d);
    if (cargo < 0.005 && this.total > 0) this.clear();
    this.mat = mat;
    if (this.dirty || tilt > 0.05) {
      for (let it = 0; it < 3; it++) if (this.relax(tilt) > 1e-5) this.dirty = true;
    }
    // Brocken rutschen beim Kippen mit zum Heck
    if (this.chunks.length) {
      let k = 0;
      for (let j = 0; j < this.chunks.length; j++) {
        const c = this.chunks[j];
        if (dumping && tilt > 0.3) c.z -= (tilt - 0.25) * 2.4 * dt * (0.7 + c.r * 2);
        if (c.z < this.z0 + 0.05 || this.heightAt(c.x, c.z) < c.r * 0.4) continue;
        this.chunks[k++] = c;
      }
      if (k !== this.chunks.length) this.dirty = true;
      this.chunks.length = k;
      if (dumping) this.dirty = true;
    }
    this.mesh.visible = this.total > 0.01;
    if (!this.dirty) return;
    this.dirty = false;
    // Oberfläche aus Zellhöhen (Ecken = Mittel der angrenzenden Zellen)
    const nx = this.nx, nz = this.nz, h = this.h, NX = nx + 1;
    const pos = this.geo.attributes.position.array;
    for (let k = 0; k <= nz; k++) for (let i = 0; i <= nx; i++) {
      let s = 0, c = 0;
      for (let dk = -1; dk <= 0; dk++) for (let di = -1; di <= 0; di++) {
        const ii = i + di, kk = k + dk;
        if (ii < 0 || kk < 0 || ii >= nx || kk >= nz) continue;
        s += h[kk * nx + ii]; c++;
      }
      const hv = s / c;
      pos[(k * NX + i) * 3 + 1] = this.fy + (hv > 0.004 ? hv : -0.03);
    }
    this.geo.attributes.position.needsUpdate = true;
    this.geo.computeVertexNormals();
    this.geo.computeBoundingSphere();
    const mm = this.mesh.material;
    mm.color.setHex(MAT_HEX[this.mat] || 0x5a4030).convertSRGBToLinear();
    setLooseKind(mm, this.mat === MAT.GRAVEL || this.mat === MAT.MILLINGS);
    // Brocken auf die Oberfläche setzen
    const m = this.cmesh;
    let n = 0;
    for (const c of this.chunks) {
      _p.set(c.x, this.fy + this.heightAt(c.x, c.z) + c.r * 0.3, c.z);
      _s.set(c.r, c.r * 0.82, c.r);
      _m.compose(_p, c.q, _s);
      m.setMatrixAt(n, _m);
      m.setColorAt(n, lcol(c.col));
      n++;
    }
    m.count = n;
    m.instanceMatrix.needsUpdate = true;
    m.instanceColor.needsUpdate = true;
  }
}

export { pickCol };
