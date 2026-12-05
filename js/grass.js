// Grasbüschel: echte Halme auf der Wiese rund um die Kamera (Instanzen), wiegen sich im Wind.
// Wo gefahren, gegraben oder Erde abgekippt wurde, wächst kein Büschel; unter Maschinen legen sie sich flach.
import { rng } from './util.js';
import { SURF } from './terrain.js';

const hash = (i, j, s) => {
  const h = Math.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453;
  return h - Math.floor(h);
};

function tuftGeometry(seed, blades) {
  const r = rng(seed);
  const pos = [], col = [], nor = [];
  for (let b = 0; b < blades; b++) {
    const a = r() * Math.PI * 2, d = Math.sqrt(r()) * 0.14;
    const bx = Math.cos(a) * d, bz = Math.sin(a) * d;
    const h = 0.16 + r() * 0.24, w = 0.022 + r() * 0.018;
    const face = r() * Math.PI * 2;
    const cx = Math.cos(face) * w, cz = Math.sin(face) * w;
    const lean = 0.04 + r() * 0.12;
    const tx = bx + Math.cos(a) * lean, tz = bz + Math.sin(a) * lean;
    const base = 0.4 + r() * 0.12, tip = 0.95 + r() * 0.22;
    pos.push(bx - cx, 0, bz - cz, bx + cx, 0, bz + cz, tx, h, tz);
    col.push(base, base, base, base, base, base, tip, tip, tip * 0.92);
    // Normalen nach oben: Halme hell wie die Wiese, kein Flackern beim Drehen
    nor.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  return g;
}

export class GrassField {
  constructor(world, { radius = 21, spacing = 0.5, density = 0.75, max = 5200 } = {}) {
    this.world = world;
    this.R = radius;
    this.sp = spacing;
    this.density = density;
    this.max = max;
    this.cx = 1e9;
    this.cz = 1e9;
    this.t = 0;
    this.timer = 0;
    this.uTime = { value: 0 };
    this.uVeh = { value: [0, 1, 2, 3, 4, 5].map(() => new THREE.Vector4(1e5, 1e5, 0, 0)) };
    const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = this.uTime;
      sh.uniforms.uVeh = this.uVeh;
      // beidseitig sichtbar, aber immer wie die Vorderseite beleuchtet (sonst sind abgewandte Halme schwarz)
      sh.fragmentShader = sh.fragmentShader
        .replace('( gl_FrontFacing ) ? vLightFront : vLightBack', 'vLightFront')
        .replace('( gl_FrontFacing ) ? vIndirectFront : vIndirectBack', 'vIndirectFront');
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float uTime;\nuniform vec4 uVeh[6];')
        .replace('#include <begin_vertex>', `#include <begin_vertex>
{
  vec2 ip = vec2(instanceMatrix[3].x, instanceMatrix[3].z);
  float flat_ = 1.0;
  for (int q = 0; q < 6; q++) {
    vec2 dd = ip - uVeh[q].xy;
    // gedrehtes Rechteck (halbe Breite z, halbe Länge w aus xy-Richtung)
    float c = cos(uVeh[q].w), s = sin(uVeh[q].w);
    vec2 l = vec2(dd.x * c - dd.y * s, dd.x * s + dd.y * c);
    vec2 hb = vec2(fract(uVeh[q].z) * 10.0, floor(uVeh[q].z) * 0.1);
    if (abs(l.x) < hb.x && abs(l.y) < hb.y) flat_ = 0.12;
  }
  float sway = sin(uTime * 1.9 + ip.x * 0.55 + ip.y * 0.37) + 0.5 * sin(uTime * 3.1 + ip.x * 1.3 - ip.y * 0.9);
  float hgt = transformed.y;
  transformed.y *= flat_;
  transformed.x += sway * 0.045 * hgt * 4.0 * flat_;
  transformed.z += sway * 0.025 * hgt * 4.0 * flat_;
}`);
    };
    this.mat = mat;
    this.meshes = [tuftGeometry(11, 7), tuftGeometry(23, 6), tuftGeometry(37, 8)].map((g) => {
      const cap = Math.ceil(max / 3);
      const m = new THREE.InstancedMesh(g, mat, cap);
      // Farbpuffer gleich in voller Größe (setColorAt legt ihn sonst nur für die aktuelle Anzahl an)
      m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
      m.count = 0;
      m.frustumCulled = false;
      m.receiveShadow = true;
      m.castShadow = false;
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      world.scene.add(m);
      return m;
    });
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._p = new THREE.Vector3();
    this._s = new THREE.Vector3();
    this._c = new THREE.Color();
    this._up = new THREE.Vector3(0, 1, 0);
    this.col = [0, 0, 0];
  }

  // Kann an dieser Stelle Gras stehen?
  grassy(k) {
    const T = this.world.terrain;
    if (T.surf[k] !== 0 || T.fill[k] > 0.008 || T.wear[k] > 0.04) return false;
    if (T.h0[k] - T.h[k] > 0.03) return false;
    if (T.pave && T.pave0[k] > 0) return false;
    if (T.zone[k]) return false;
    return true;
  }

  rebuild(cx, cz) {
    const T = this.world.terrain, W = this.world.nature ? this.world.nature.water : null;
    const sp = this.sp, R = this.R, R2 = R * R;
    const i0 = Math.floor((cx - R) / sp), i1 = Math.ceil((cx + R) / sp);
    const j0 = Math.floor((cz - R) / sp), j1 = Math.ceil((cz + R) / sp);
    const cnt = [0, 0, 0];
    const lim = this.meshes[0].instanceMatrix.count;
    const { _m, _q, _p, _s, _c, _up } = this;
    const E = T.half - 0.6;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const hs = hash(i, j, 1);
        if (hs > this.density) continue;
        const x = i * sp + (hash(i, j, 2) - 0.5) * sp * 0.9, z = j * sp + (hash(i, j, 3) - 0.5) * sp * 0.9;
        const dx = x - cx, dz = z - cz;
        const d2 = dx * dx + dz * dz;
        if (d2 > R2 || Math.abs(x) > E || Math.abs(z) > E) continue;
        // am Rand ausdünnen (kein harter Kreis)
        if (d2 > R2 * 0.6 && hash(i, j, 4) < (d2 / R2 - 0.6) * 2.2) continue;
        const gi = Math.round(T.gx(x)), gj = Math.round(T.gx(z));
        const k = gj * T.V + gi;
        if (!this.grassy(k)) continue;
        // steile Böschung: kein Gras
        const hl = T.h[k - 1], hr = T.h[k + 1], hu = T.h[k - T.V], hd = T.h[k + T.V];
        if (Math.abs(hr - hl) > 0.2 || Math.abs(hd - hu) > 0.2) continue;
        if (W && W.levelAt(x, z) !== null) continue;
        const type = (hash(i, j, 5) * 3) | 0;
        if (cnt[type] >= lim) continue;
        const y = T.height(x, z) - 0.02;
        const s = 0.7 + hash(i, j, 6) * 0.65;
        _q.setFromAxisAngle(_up, hash(i, j, 7) * 6.28);
        _m.compose(_p.set(x, y, z), _q, _s.set(s, s * (0.8 + hash(i, j, 8) * 0.5), s));
        const m = this.meshes[type];
        m.setMatrixAt(cnt[type], _m);
        // Farbe des Bodens an dieser Stelle (trockene Flecken gelblich), etwas aufgehellt
        T.vertexColor(gi, gj, this.col);
        const f = 0.92 + hash(i, j, 9) * 0.22;
        m.setColorAt(cnt[type], _c.setRGB(this.col[0] * f, this.col[1] * f * 1.04, this.col[2] * f));
        cnt[type]++;
      }
    }
    this.meshes.forEach((m, q) => {
      m.count = cnt[q];
      m.instanceMatrix.needsUpdate = true;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    });
    this.cx = cx;
    this.cz = cz;
  }

  update(dt, center) {
    this.t += dt;
    this.uTime.value = this.t;
    this.timer -= dt;
    // nachführen, wenn sich die Mitte bewegt hat, sonst gelegentlich (frische Spuren, Gruben)
    if (Math.hypot(center.x - this.cx, center.z - this.cz) > 3 || this.timer <= 0) {
      this.timer = 1.2;
      this.rebuild(center.x, center.z);
    }
    // Maschinen drücken das Gras flach
    const V = this.uVeh.value;
    const list = this.world.vehicles;
    for (let q = 0; q < V.length; q++) {
      const v = list[q];
      if (!v || !v.footprint) { V[q].set(1e5, 1e5, 0.01, 0); continue; }
      const f = v.footprint();
      const hw = Math.min(0.99, (f.hw + 0.25) / 10), hl = Math.round((f.hl + 0.3) * 10);
      V[q].set(f.x, f.z, hl + hw, v.yaw);
    }
  }
}
