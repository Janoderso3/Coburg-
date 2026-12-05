// Fahrspuren: Reifen- und Kettenabdrücke als Streifen mit Profil, die dem Gelände folgen.
// Auf Gras richten sich die Halme langsam wieder auf (Spur verblasst), in Erde und Sand bleiben sie.
// Wird an der Stelle gegraben oder etwas aufgeschüttet, verschwindet der Abdruck.
import { clamp, srgbToLinear } from './util.js';
import { MAT, SURF } from './terrain.js';

const MAXS = 6000; // Segmente im Ringpuffer
const LIFT = 0.025; // über dem Gelände (gegen Flimmern)
const STEP = 0.3; // Segmentlänge in m
const lin = (r, g, b) => [srgbToLinear(r), srgbToLinear(g), srgbToLinear(b)];

// Aussehen je Untergrund: Farbe, Deckkraft, Lebensdauer in s
const LOOK = {
  grass: { c: lin(0.25, 0.29, 0.12), a: 0.5, life: 240 },
  forest: { c: lin(0.2, 0.15, 0.09), a: 0.6, life: 600 },
  soil: { c: lin(0.24, 0.17, 0.11), a: 0.85, life: 1e9 },
  dug: { c: lin(0.22, 0.16, 0.1), a: 0.75, life: 1e9 },
  sand: { c: lin(0.45, 0.38, 0.28), a: 0.7, life: 1e9 },
  gravel: { c: lin(0.36, 0.35, 0.33), a: 0.35, life: 900 },
  path: { c: lin(0.3, 0.25, 0.19), a: 0.4, life: 600 },
};

// Profil-Atlas: drei Spalten (Reifen, Kette, glatte Walze), in Fahrtrichtung kachelbar
function treadTexture() {
  const W = 192, H = 256;
  const cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  const g = cv.getContext('2d');
  const img = g.createImageData(W, H);
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const col = Math.floor(x / 64), u = (x % 64) / 63, v = y / H;
      const edge = Math.min(1, Math.min(u, 1 - u) / 0.14);
      let a, lum;
      if (col === 0) {
        // Reifen: schräge Stollen, links und rechts versetzt (Radlader-/Lkw-Profil)
        const side = u < 0.5 ? 0 : 0.5;
        const c = Math.abs(u - 0.5) * 2;
        const ph = (v * 6 + c * 0.45 + side) % 1;
        const lug = ph < 0.4 ? 1 : 0;
        const mid = Math.abs(u - 0.5) < 0.04 ? 1 : 0;
        a = (0.4 + 0.55 * lug) * edge * (mid ? 0.6 : 1);
        lum = lug ? 0.55 : 1.0;
      } else if (col === 1) {
        // Kette: Bodenplatten mit querem Greifersteg, dazwischen eine schmale Fuge
        const ph = (v * 5) % 1;
        const bar = ph < 0.2 ? 1 : 0;
        const gap = ph > 0.93 ? 1 : 0;
        a = (0.6 + 0.35 * bar - 0.25 * gap) * edge;
        lum = bar ? 0.5 : gap ? 0.85 : 0.9;
      } else {
        a = 0.6 * edge;
        lum = 0.92;
      }
      const n = rnd() * 0.18;
      const i = (y * W + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = Math.round(255 * clamp(lum - n * 0.4, 0, 1));
      img.data[i + 3] = Math.round(255 * clamp(a * (0.88 + n), 0, 1));
    }
  }
  g.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(cv);
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 4;
  return tex;
}

const _p = new THREE.Vector3(), _n = new THREE.Vector3();

export class TrackMarks {
  constructor(world) {
    this.world = world;
    this.T = world.terrain;
    this.t = 0;
    this.head = 0;
    this.count = 0;
    this.rr = 0;
    this.lines = new Map();
    const g = (this.geo = new THREE.BufferGeometry());
    const attr = (n, size) => {
      const a = new THREE.BufferAttribute(new Float32Array(MAXS * 4 * size), size);
      a.setUsage(THREE.DynamicDrawUsage);
      return a;
    };
    this.aPos = attr(MAXS, 3);
    this.aNrm = attr(MAXS, 3);
    this.aUV = attr(MAXS, 2);
    this.aCol = attr(MAXS, 3);
    this.aFade = attr(MAXS, 1);
    g.setAttribute('position', this.aPos);
    g.setAttribute('normal', this.aNrm);
    g.setAttribute('uv', this.aUV);
    g.setAttribute('color', this.aCol);
    g.setAttribute('aFade', this.aFade);
    const idx = new Uint16Array(MAXS * 6);
    for (let s = 0; s < MAXS; s++) {
      const i = s * 4, o = s * 6;
      // Ecken: 0 hinten links, 1 hinten rechts, 2 vorne links, 3 vorne rechts (Normale nach oben)
      idx[o] = i; idx[o + 1] = i + 1; idx[o + 2] = i + 2;
      idx[o + 3] = i + 1; idx[o + 4] = i + 3; idx[o + 5] = i + 2;
    }
    g.setIndex(new THREE.BufferAttribute(idx, 1));
    g.setDrawRange(0, 0);
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
    this.base = new Float32Array(MAXS);
    this.born = new Float32Array(MAXS);
    this.life = new Float32Array(MAXS);
    this.y0 = new Float32Array(MAXS * 4);
    const mat = new THREE.MeshLambertMaterial({
      map: treadTexture(), vertexColors: true, transparent: true, depthWrite: false,
      polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4,
    });
    mat.onBeforeCompile = (sh) => {
      sh.vertexShader = 'attribute float aFade;\nvarying float vFade;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvFade = aFade;');
      sh.fragmentShader = 'varying float vFade;\n' + sh.fragmentShader.replace('#include <alphamap_fragment>', '#include <alphamap_fragment>\ndiffuseColor.a *= vFade;');
    };
    this.mesh = new THREE.Mesh(g, mat);
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    this.mesh.renderOrder = 0;
    world.scene.add(this.mesh);
    this.dMin = Infinity;
    this.dMax = -1;
    this.nMin = Infinity;
    this.nMax = -1;
  }

  // Kontaktlinien je Maschine: Räder der hintersten Achse, Kettenmitten oder Walzenbandagen
  spec(v) {
    if (v.wheels && v.wheels.length) {
      let minZ = Infinity;
      for (const w of v.wheels) minZ = Math.min(minZ, w.position.z);
      return v.wheels.filter((w) => Math.abs(w.position.z - minZ) < 0.05).map((w) => ({ wheel: w, w: v.tireW || 0.45, col: 0, rep: 1.6 }));
    }
    if (v.drumW) return [{ a: 0, b: 0, w: v.drumW, col: 2, rep: 1.5 }];
    if (v.kind === 'tracked') return [1, -1].map((sd) => ({ a: 0, b: sd * v.hw, w: v.shoeW || 0.6, col: 1, rep: 1.0 }));
    return [1, -1].map((sd) => ({ a: -v.hl, b: sd * v.hw, w: v.tireW || 0.5, col: 0, rep: 1.6 }));
  }

  // Untergrund an einer Stelle → Aussehen (null = kein Abdruck, z. B. Asphalt, Beton, Wasser)
  look(x, z) {
    const T = this.T;
    if (!T.inside(x, z, 0.3)) return null;
    const nat = this.world.nature;
    if (nat) {
      const lv = nat.water.levelAt(x, z);
      if (lv !== null && T.height(x, z) < lv + 0.02) return null;
    }
    const i = clamp(Math.round(T.gx(x)), 0, T.N), j = clamp(Math.round(T.gx(z)), 0, T.N);
    const k = j * T.V + i;
    const fl = T.fill[k];
    if (fl > 0.02) {
      const m = T.fillMat[k];
      if (m === MAT.HOTMIX) return null;
      return m === MAT.SOIL || m === MAT.NATURAL ? LOOK.soil : LOOK.gravel;
    }
    if (T.pave && T.pave[k] > 0.005) return null;
    if (T.h0[k] - (T.h[k] - fl) > 0.04) return LOOK.dug;
    const s = T.surf[k];
    if (s === MAT.CONCRETE) return null;
    if (s === MAT.GRAVEL) return LOOK.gravel;
    if (s === SURF.SAND || s === SURF.BED) return LOOK.sand;
    if (s === SURF.FOREST) return LOOK.forest;
    if (s === SURF.PATH) return LOOK.path;
    return LOOK.grass;
  }

  clear() {
    this.head = this.count = this.rr = 0;
    this.lines.clear();
    this.geo.setDrawRange(0, 0);
  }

  update(dt) {
    this.t += dt;
    for (const v of this.world.vehicles) {
      let L = this.lines.get(v);
      if (!L) { L = this.spec(v); this.lines.set(v, L); }
      for (const l of L) this.stepLine(v, l);
    }
    this.resync(Math.min(this.count, 350));
    this.flush();
  }

  stepLine(v, L) {
    const T = this.T;
    let x, z, y;
    if (L.wheel) {
      L.wheel.getWorldPosition(_p);
      x = _p.x; z = _p.z; y = _p.y - (v.wheelR || 0.5);
    } else {
      const c = Math.cos(v.yaw), s = Math.sin(v.yaw);
      x = v.pos.x + s * L.a + c * L.b;
      z = v.pos.z + c * L.a - s * L.b;
      y = v.pos.y;
    }
    if (!T.inside(x, z, 0.5) || y > T.height(x, z) + 0.3) { L.started = false; return; }
    if (!L.started) { L.x = x; L.z = z; L.started = true; L.has = false; return; }
    const dx = x - L.x, dz = z - L.z, d = Math.hypot(dx, dz);
    if (d < STEP) return;
    if (d > 2.5) { L.x = x; L.z = z; L.has = false; return; } // versetzt (z. B. geborgen)
    const lx = Math.cos(v.yaw), lz = -Math.sin(v.yaw), hw = L.w / 2;
    if (!L.has) {
      L.pl = [L.x + lx * hw, L.z + lz * hw];
      L.pr = [L.x - lx * hw, L.z - lz * hw];
      L.v = 0;
      L.has = true;
    }
    const cl = [x + lx * hw, z + lz * hw], cr = [x - lx * hw, z - lz * hw];
    const v1 = L.v + d / L.rep;
    const look = this.look((L.x + x) / 2, (L.z + z) / 2);
    if (look) {
      // hinteres Paar zuerst, damit die Fläche nach oben zeigt (auch beim Rückwärtsfahren)
      const fwd = dx * Math.sin(v.yaw) + dz * Math.cos(v.yaw) >= 0;
      if (fwd) this.addSeg(L.pl, L.pr, cl, cr, L.v, v1, L.col, look);
      else this.addSeg(cl, cr, L.pl, L.pr, v1, L.v, L.col, look);
    }
    L.pl = cl; L.pr = cr;
    L.v = v1 - Math.floor(v1);
    L.x = x; L.z = z;
  }

  addSeg(rl, rr, fl, fr, vr, vf, col, look) {
    const s = this.head;
    this.head = (this.head + 1) % MAXS;
    this.count = Math.min(MAXS, this.count + 1);
    const T = this.T;
    const u0 = col / 3 + 0.012, u1 = (col + 1) / 3 - 0.012;
    const P = this.aPos.array, N = this.aNrm.array, U = this.aUV.array, C = this.aCol.array, F = this.aFade.array;
    const pts = [rl, rr, fl, fr];
    for (let q = 0; q < 4; q++) {
      const i = s * 4 + q, p = pts[q];
      const y = T.height(p[0], p[1]);
      P[i * 3] = p[0]; P[i * 3 + 1] = y + LIFT; P[i * 3 + 2] = p[1];
      T.normal(p[0], p[1], _n);
      N[i * 3] = _n.x; N[i * 3 + 1] = _n.y; N[i * 3 + 2] = _n.z;
      U[i * 2] = q % 2 ? u1 : u0;
      U[i * 2 + 1] = q < 2 ? vr : vf;
      C[i * 3] = look.c[0]; C[i * 3 + 1] = look.c[1]; C[i * 3 + 2] = look.c[2];
      F[i] = look.a;
      this.y0[i] = y;
    }
    this.base[s] = look.a;
    this.born[s] = this.t;
    this.life[s] = look.life;
    this.nMin = Math.min(this.nMin, s);
    this.nMax = Math.max(this.nMax, s);
    this.geo.setDrawRange(0, this.count * 6);
  }

  // Abdrücke dem Gelände nachführen; Gras erholt sich, umgegrabene Stellen verlieren die Spur
  resync(n) {
    if (!n) return;
    const T = this.T, P = this.aPos.array, F = this.aFade.array;
    for (let c = 0; c < n; c++) {
      const s = this.rr;
      this.rr = (this.rr + 1) % this.count;
      if (F[s * 4] <= 0 && this.base[s] <= 0) continue;
      let a = this.base[s] * clamp((this.life[s] - (this.t - this.born[s])) / 30, 0, 1);
      for (let q = 0; q < 4; q++) {
        const i = s * 4 + q;
        const y = T.height(P[i * 3], P[i * 3 + 2]);
        if (Math.abs(y - this.y0[i]) > 0.2) a = 0;
        P[i * 3 + 1] = y + LIFT;
      }
      if (a <= 0) this.base[s] = 0;
      for (let q = 0; q < 4; q++) F[s * 4 + q] = a;
      this.dMin = Math.min(this.dMin, s);
      this.dMax = Math.max(this.dMax, s);
    }
  }

  flush() {
    const upd = (a, size, lo, hi) => {
      a.updateRange.offset = lo * 4 * size;
      a.updateRange.count = (hi - lo + 1) * 4 * size;
      a.needsUpdate = true;
    };
    const lo = Math.min(this.dMin, this.nMin), hi = Math.max(this.dMax, this.nMax);
    if (hi >= lo && hi >= 0) {
      upd(this.aPos, 3, lo, hi);
      upd(this.aFade, 1, lo, hi);
    }
    if (this.nMax >= this.nMin && this.nMax >= 0) {
      upd(this.aNrm, 3, this.nMin, this.nMax);
      upd(this.aUV, 2, this.nMin, this.nMax);
      upd(this.aCol, 3, this.nMin, this.nMax);
    }
    this.dMin = this.nMin = Infinity;
    this.dMax = this.nMax = -1;
  }
}
