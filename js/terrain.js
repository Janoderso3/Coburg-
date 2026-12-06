// Verformbares Gelände: Höhenfeld mit Bodenschichten, losem Material und Böschungswinkel
import { clamp, lerp, smoothstep, srgbToLinear, noiseTexture, noise2, packBytes, unpackBytes } from './util.js';
import { clodTexture, pebbleTexture, grassTexture, rockTexture, DETAIL_VS_DECL, DETAIL_VS, DETAIL_FS_DECL, DETAIL_FS } from './soiltex.js';

// Materialarten für loses Material (fill)
export const MAT = { NATURAL: 0, SOIL: 1, RUBBLE: 2, GRAVEL: 3, CONCRETE: 4, ASPHALT: 5, MILLINGS: 6, HOTMIX: 7 };
export const MAT_NAME = { 1: 'Erde', 2: 'Bauschutt', 3: 'Schotter', 4: 'Beton', 5: 'Asphaltschollen', 6: 'Fräsgut', 7: 'Heißasphalt' };
// Schüttdichte in t/m³ (realistische Werte für loses Material)
export const MAT_DENSITY = { 1: 1.6, 2: 1.45, 3: 1.75, 4: 2.3, 5: 1.6, 6: 1.5, 7: 2.0 };
// Farbe losen Materials (Löffel, Mulde, Kübel)
export const MAT_HEX = { 1: 0x834f3c, 2: 0x8d8780, 3: 0xa4a7ab, 4: 0x9a9a96, 5: 0x56544f, 6: 0x3b3936, 7: 0x1c1b1a };
// Zusätzliche Oberflächen der Natur-Karte (Feld surf)
export const SURF = { SAND: 8, BED: 9, FOREST: 10, PATH: 11 };
// Schüttwinkel je Material (trocken, Grad) und wie stark Nässe ihn senkt (Erde: von 37° auf ~22°)
const REPOSE = { 1: [37, 0.42], 2: [40, 0.15], 3: [33, 0.08], 4: [39, 0.1], 5: [38, 0.1], 6: [35, 0.12], 7: [31, 0] };
const TAN_REP = new Float32Array(8), WET_REP = new Float32Array(8);
for (let m = 0; m < 8; m++) { const r = REPOSE[m] || REPOSE[1]; TAN_REP[m] = Math.tan((r[0] * Math.PI) / 180); WET_REP[m] = r[1]; }

const lin = (r, g, b) => [srgbToLinear(r), srgbToLinear(g), srgbToLinear(b)];
const C = {
  grass1: lin(0.33, 0.45, 0.19),
  grass2: lin(0.42, 0.50, 0.22),
  grassDry: lin(0.52, 0.52, 0.30),
  mud: lin(0.40, 0.26, 0.19),
  topsoil: lin(0.45, 0.28, 0.21),
  clay: lin(0.58, 0.36, 0.26),
  sand: lin(0.74, 0.64, 0.46),
  shore: lin(0.70, 0.62, 0.47),
  shoreWet: lin(0.50, 0.44, 0.34),
  bed: lin(0.36, 0.33, 0.27),
  pebble: lin(0.62, 0.62, 0.63),
  forest: lin(0.30, 0.24, 0.16),
  path: lin(0.51, 0.37, 0.27),
  pathDark: lin(0.39, 0.28, 0.21),
  needles: lin(0.42, 0.30, 0.18),
  moss: lin(0.27, 0.34, 0.15),
  deep: lin(0.62, 0.58, 0.50),
  soil: lin(0.51, 0.32, 0.24),
  rubble: lin(0.58, 0.55, 0.52),
  gravel: lin(0.54, 0.55, 0.58),
  concrete: lin(0.66, 0.66, 0.64),
  asphOld: lin(0.40, 0.40, 0.39),
  asphWorn: lin(0.33, 0.33, 0.33),
  asphCrack: lin(0.17, 0.17, 0.17),
  asphFresh: lin(0.15, 0.15, 0.155),
  milled: lin(0.47, 0.465, 0.45),
  milledGroove: lin(0.43, 0.425, 0.415),
  base: lin(0.56, 0.54, 0.50),
  white: lin(0.93, 0.93, 0.9),
  yellow: lin(0.96, 0.74, 0.1),
  chunks: lin(0.36, 0.355, 0.345),
  millings: lin(0.25, 0.245, 0.24),
  hot: lin(0.07, 0.07, 0.07),
  rock: lin(0.56, 0.55, 0.52),
  rockDark: lin(0.42, 0.41, 0.39),
  scree: lin(0.50, 0.47, 0.42),
  alpine: lin(0.46, 0.50, 0.30),
};

export class Terrain {
  constructor(scene, size = 64, cell = 0.25) {
    this.size = size;
    this.cell = cell;
    this.N = Math.round(size / cell);
    this.V = this.N + 1;
    this.half = size / 2;
    this.area = cell * cell;
    const n = this.V * this.V;
    this.h = new Float32Array(n); // aktuelle Höhe
    this.h0 = new Float32Array(n); // ursprüngliche Geländeoberkante
    this.fill = new Float32Array(n); // Dicke losen Materials obenauf
    this.fillMat = new Uint8Array(n); // Art des losen Materials
    this.surf = new Uint8Array(n); // Oberflächenart des gewachsenen Bodens (0 Gras, 3 Schotter)
    this.wear = new Float32Array(n); // Abnutzung der Grasnarbe 0..1
    this.zone = new Uint8Array(n); // 1 = Deponie
    this.dens = new Uint8Array(n); // Verdichtung 0..255: loses Material bzw. befahrene Oberfläche wird fest
    this.rockD = new Float32Array(n); // Tiefe der Felsoberkante unter dem gewachsenen Gelände
    this.tanLoose = Math.tan((34 * Math.PI) / 180); // Schüttwinkel loser Boden (trockener Sand/Erde)
    this.tanNatural = Math.tan((78 * Math.PI) / 180); // Überhang: bricht sofort nach
    this.bulking = 1.25; // gelöster Boden lockert um 25 % auf
    this.stress = new Float32Array(n); // Spannung in steilen Wänden (0..1 → Bruch)
    this.crit = new Float32Array(n); // je Zelle zufälliger kritischer Böschungswinkel (tan)
    for (let k = 0; k < n; k++) this.crit[k] = Math.tan(((58 + Math.random() * 22) * Math.PI) / 180);
    // je Stelle etwas anderer Schüttwinkel: Haufen werden klumpig statt glatter Kegel
    this.rough = new Float32Array(n);
    for (let k = 0; k < n; k++) {
      const x = (k % this.V) * cell, z = Math.floor(k / this.V) * cell;
      this.rough[k] = 1 + 0.14 * noise2(x * 1.4 + 3.1, z * 1.4 - 7.7) + 0.1 * (Math.random() * 2 - 1);
    }
    this.cand = new Set(); // Zellen, die auf Böschungsbruch geprüft werden
    this.collapseT = 0;
    this.onClod = null; // (x, y, z, vol, mat, dirX, dirZ) → abgebrochene Brocken
    this.onCrumble = null; // (x, y, z, dirX, dirZ) → Wand rieselt, bevor sie bricht
    this.dirty = []; // geänderte Bereiche (Kästen), werden in flush() hochgeladen
    this.relaxBoxes = []; // Bereiche, in denen loses Material noch rutscht
    this.scene = scene;
    this.disposed = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0 };
    this.moved = 0; // mit Werkzeugen gelöstes Volumen (Statistik)
    this.pave = null; // Asphaltdecke (nur Autobahn): Dicke der intakten Decke in m
    this.water = null; // Wassersimulation (Natur): nasse Erde zerfließt flacher
    this.wetTex = { value: null }; // Nässe als Textur für den Shader (Natur)
    this.wetMap = { value: new THREE.Vector4(0, 1, 1, 0) };
    this.tanWet = Math.tan((26 * Math.PI) / 180);
  }

  // Asphaltschicht anlegen (Autobahn-Karte)
  enablePavement(fx = null) {
    const n = this.V * this.V;
    this.roadFx = fx; // Darstellung der Fahrbahn im Shader (Markierungen, Rillen, Körnung)
    this.pave = new Float32Array(n); // intakte Decke (Teil von h)
    this.pave0 = new Float32Array(n);
    this.crack = new Float32Array(n); // Risse 0..1 (bei 1 bricht die Decke)
    this.milled = new Uint8Array(n); // Fräsrillen sichtbar
    this.fresh = new Uint8Array(n); // neue, gewalzte Decke
    this.mark = new Uint8Array(n); // Markierung 1 weiß, 2 gelb
    this.comp = new Float32Array(n); // Verdichtungsgrad des Mischguts
    this.pavedArea = 0;
  }

  idx(i, j) {
    return j * this.V + i;
  }
  gx(x) {
    return (x + this.half) / this.cell;
  }
  wx(i) {
    return i * this.cell - this.half;
  }

  generate(fn) {
    const { V } = this;
    for (let j = 0; j < V; j++) {
      for (let i = 0; i < V; i++) {
        const k = j * V + i;
        const r = fn(this.wx(i), this.wx(j));
        this.h[k] = this.h0[k] = r.h;
        this.surf[k] = r.surf || 0;
        this.fill[k] = r.fill || 0;
        this.fillMat[k] = r.fillMat || 0;
        this.zone[k] = r.zone || 0;
        // Bodenschichten: Mutterboden, Lehm, darunter Fels (Karte kann die Tiefe vorgeben)
        this.rockD[k] = r.rock !== undefined ? r.rock : 4.2 + 0.9 * noise2(this.wx(i) * 0.07 + 5.3, this.wx(j) * 0.07 - 2.1);
        if (this.pave) {
          this.pave[k] = this.pave0[k] = r.pave || 0;
          this.mark[k] = r.mark || 0;
          this.crack[k] = r.crack || 0;
        }
        // Bei Anfangshaufen: Oberkante des gewachsenen Bodens liegt unter dem Haufen
        if (r.fill) this.h0[k] = r.h - r.fill;
      }
    }
    // Ausgangszustand merken: der Spielstand speichert nur Abweichungen davon
    this.gen = { h0: this.h0.slice(), fill: this.fill.slice(), fm: this.fillMat.slice(), sf: this.surf.slice() };
    this.buildMesh();
  }

  // Gelände in Kacheln (je 64×64 Zellen): nur geänderte Kacheln werden hochgeladen,
  // Kacheln außerhalb des Blickfelds fallen weg (wichtig für große Karten)
  buildMesh() {
    const { V, N, cell, half } = this;
    const CH = (this.CH = Math.min(64, N));
    const nc = (this.nc = Math.ceil(N / CH));
    const tex = noiseTexture(256, { base: 215, amp: 70, scale: 1, seed: 3 });
    tex.encoding = THREE.LinearEncoding;
    this.material = new THREE.MeshLambertMaterial({ vertexColors: true, map: tex });
    const road = this.roadFx ? this._roadShader(this.roadFx) : null;
    const clod = clodTexture(), peb = pebbleTexture();
    this.material.onBeforeCompile = (sh) => {
      sh.uniforms.uClod = { value: clod };
      sh.uniforms.uPebble = { value: peb };
      sh.uniforms.uGrass = { value: grassTexture() };
      sh.uniforms.uRock = { value: rockTexture() };
      sh.uniforms.uWall = { value: new THREE.Color(C.topsoil[0], C.topsoil[1], C.topsoil[2]) };
      sh.uniforms.uWet = this.wetTex;
      sh.uniforms.uWetMap = this.wetMap;
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\n' + DETAIL_VS_DECL)
        .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + DETAIL_VS);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\n' + DETAIL_FS_DECL)
        .replace('#include <color_fragment>', '#include <color_fragment>\n' + DETAIL_FS);
      if (road) road(sh);
    };
    this.mesh = new THREE.Group();
    this.chunks = [];
    for (let cj = 0; cj < nc; cj++) {
      for (let ci = 0; ci < nc; ci++) {
        const i0 = ci * CH, j0 = cj * CH, w = Math.min(CH, N - i0) + 1, hgt = Math.min(CH, N - j0) + 1;
        const m = w * hgt;
        const pos = new Float32Array(m * 3), uv = new Float32Array(m * 2);
        for (let j = 0; j < hgt; j++) {
          for (let i = 0; i < w; i++) {
            const q = j * w + i;
            pos[q * 3] = (i0 + i) * cell - half;
            pos[q * 3 + 2] = (j0 + j) * cell - half;
            uv[q * 2] = ((i0 + i) * cell) / 3;
            uv[q * 2 + 1] = ((j0 + j) * cell) / 3;
          }
        }
        const index = new (m > 65535 ? Uint32Array : Uint16Array)((w - 1) * (hgt - 1) * 6);
        let p = 0;
        for (let j = 0; j < hgt - 1; j++) {
          for (let i = 0; i < w - 1; i++) {
            const a = j * w + i, b = a + 1, c = a + w, d = c + 1;
            if ((i0 + i + j0 + j) & 1) {
              index[p++] = a; index[p++] = c; index[p++] = b;
              index[p++] = b; index[p++] = c; index[p++] = d;
            } else {
              index[p++] = a; index[p++] = c; index[p++] = d;
              index[p++] = a; index[p++] = d; index[p++] = b;
            }
          }
        }
        const g = new THREE.BufferGeometry();
        const dyn = (arr, n) => new THREE.BufferAttribute(arr, n).setUsage(THREE.DynamicDrawUsage);
        const ch = { i0, j0, w, h: hgt, g, r0: 1e9, r1: -1 };
        ch.aPos = dyn(pos, 3);
        ch.aNor = dyn(new Float32Array(m * 3), 3);
        ch.aCol = dyn(new Float32Array(m * 3), 3);
        // Detail für loses Material: x = Stärke, y = Anteil Kiesel (sonst Krümel)
        // z: gewachsener Boden (1 + Felsanteil) oder 0 (gegraben/geschüttet)
        ch.aLoose = dyn(new Float32Array(m * 3), 3);
        g.setAttribute('position', ch.aPos);
        g.setAttribute('normal', ch.aNor);
        g.setAttribute('color', ch.aCol);
        g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
        g.setAttribute('loose', ch.aLoose);
        if (this.roadFx) {
          ch.aRoad = dyn(new Float32Array(m * 3), 3);
          ch.aPaint = dyn(new Float32Array(m * 2), 2);
          g.setAttribute('road', ch.aRoad);
          g.setAttribute('paint', ch.aPaint);
        }
        g.setIndex(new THREE.BufferAttribute(index, 1));
        // großzügige Hülle (Gruben und Haufen ändern die Höhe)
        const cx = (i0 + (w - 1) / 2) * cell - half, cz = (j0 + (hgt - 1) / 2) * cell - half;
        const ext = ((Math.max(w, hgt) - 1) * cell) / 2;
        g.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, 0, cz), Math.hypot(ext * Math.SQRT2, 12));
        g.boundingBox = new THREE.Box3(new THREE.Vector3(cx - ext, -12, cz - ext), new THREE.Vector3(cx + ext, 14, cz + ext));
        const mesh = new THREE.Mesh(g, this.material);
        mesh.receiveShadow = true;
        mesh.castShadow = false;
        ch.mesh = mesh;
        // Detailstufen: weit entfernte Kacheln mit jedem 2. bzw. 4. Gitterpunkt (Ränder voll aufgelöst, keine Risse)
        ch.lod = [g.index, this._lodIndex(pos, w, hgt, 2), this._lodIndex(pos, w, hgt, 4)];
        ch.cx = cx; ch.cz = cz; ch.ext = ext;
        ch.level = 0;
        this.mesh.add(mesh);
        this.chunks.push(ch);
      }
    }
    this.scene.add(this.mesh);
    this.updateRegion(0, 0, N, N);
  }

  _lodIndex(pos, w, h, s) {
    const cw = w - 1, chh = h - 1;
    if (cw % s || chh % s) return null;
    const out = [];
    const v = (i, j) => j * w + i;
    const tri = (a, b, c) => {
      const ax = pos[a * 3], az = pos[a * 3 + 2];
      const cr = (pos[b * 3 + 2] - az) * (pos[c * 3] - ax) - (pos[b * 3] - ax) * (pos[c * 3 + 2] - az);
      if (cr > 0) out.push(a, b, c); else out.push(a, c, b);
    };
    for (let j = 0; j < chh; j += s) {
      for (let i = 0; i < cw; i += s) {
        const top = j === 0, right = i + s === cw, bot = j + s === chh, left = i === 0;
        if (!top && !right && !bot && !left) {
          tri(v(i, j), v(i, j + s), v(i + s, j));
          tri(v(i + s, j), v(i, j + s), v(i + s, j + s));
          continue;
        }
        // Randfeld: Fächer um den Mittelpunkt, am Kachelrand alle feinen Punkte
        const per = [];
        if (top) for (let q = 0; q < s; q++) per.push(v(i + q, j)); else per.push(v(i, j));
        if (right) for (let q = 0; q < s; q++) per.push(v(i + s, j + q)); else per.push(v(i + s, j));
        if (bot) for (let q = 0; q < s; q++) per.push(v(i + s - q, j + s)); else per.push(v(i + s, j + s));
        if (left) for (let q = 0; q < s; q++) per.push(v(i, j + s - q)); else per.push(v(i, j + s));
        const m = v(i + s / 2, j + s / 2);
        for (let q = 0; q < per.length; q++) tri(m, per[q], per[(q + 1) % per.length]);
      }
    }
    return new THREE.BufferAttribute(w * h > 65535 ? new Uint32Array(out) : new Uint16Array(out), 1);
  }

  // dargestellte Bodenfarbe an einem Gitterpunkt (für Grasbüschel)
  vertexColor(i, j, out) {
    const nc = this.nc, CH = this.CH;
    const ch = this.chunks[Math.min(nc - 1, Math.floor(j / CH)) * nc + Math.min(nc - 1, Math.floor(i / CH))];
    const q = ((j - ch.j0) * ch.w + (i - ch.i0)) * 3, a = ch.aCol.array;
    out[0] = a[q]; out[1] = a[q + 1]; out[2] = a[q + 2];
    return out;
  }

  // Detailstufe je Kachel nach Abstand zur Kamera
  updateLod(cam) {
    if (!this.chunks || this.chunks.length < 20) return; // kleine Karten: immer voll
    for (const ch of this.chunks) {
      const d = Math.max(0, Math.hypot(cam.x - ch.cx, cam.z - ch.cz) - ch.ext * 1.2) + Math.max(0, cam.y - 10) * 0.5;
      const lv = d < 22 ? 0 : d < 52 ? 1 : 2;
      if (lv !== ch.level && ch.lod[lv]) {
        ch.level = lv;
        ch.g.setIndex(ch.lod[lv]);
      }
    }
  }

  // ---------- Abfragen ----------
  heightGrid(i, j) {
    i = clamp(i, 0, this.N);
    j = clamp(j, 0, this.N);
    return this.h[j * this.V + i];
  }
  height(x, z) {
    const fx = clamp(this.gx(x), 0, this.N - 0.0001);
    const fz = clamp(this.gx(z), 0, this.N - 0.0001);
    const i = Math.floor(fx), j = Math.floor(fz);
    const u = fx - i, v = fz - j;
    const V = this.V, h = this.h;
    const k = j * V + i;
    return lerp(lerp(h[k], h[k + 1], u), lerp(h[k + V], h[k + V + 1], u), v);
  }
  normal(x, z, out) {
    const e = this.cell;
    const hx = this.height(x - e, z) - this.height(x + e, z);
    const hz = this.height(x, z - e) - this.height(x, z + e);
    return out.set(hx, 2 * e, hz).normalize();
  }
  paveAt(x, z) {
    if (!this.pave) return 0;
    const i = clamp(Math.round(this.gx(x)), 0, this.N), j = clamp(Math.round(this.gx(z)), 0, this.N);
    return this.pave[j * this.V + i];
  }
  inside(x, z, m = 0) {
    return Math.abs(x) < this.half - m && Math.abs(z) < this.half - m;
  }
  // Volumen über Referenzhöhe im Rechteck (für Prüfungen)
  statsRect(cx, cz, hw, hd, yaw = 0) {
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const r = Math.sqrt(hw * hw + hd * hd);
    const i0 = Math.max(1, Math.floor(this.gx(cx - r))), i1 = Math.min(this.N - 1, Math.ceil(this.gx(cx + r)));
    const j0 = Math.max(1, Math.floor(this.gx(cz - r))), j1 = Math.min(this.N - 1, Math.ceil(this.gx(cz + r)));
    let sum = 0, cnt = 0, mn = Infinity, mx = -Infinity;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - cx, dz = this.wx(j) - cz;
        const lx = dx * c - dz * s, lz = dx * s + dz * c;
        if (Math.abs(lx) > hw || Math.abs(lz) > hd) continue;
        const hh = this.h[j * this.V + i];
        sum += hh; cnt++;
        if (hh < mn) mn = hh;
        if (hh > mx) mx = hh;
      }
    }
    return { mean: cnt ? sum / cnt : 0, min: mn, max: mx, count: cnt };
  }

  // ---------- Verformung ----------
  _range(cx, cz, r) {
    const m = 2;
    return [
      Math.max(m, Math.floor(this.gx(cx - r))),
      Math.min(this.N - m, Math.ceil(this.gx(cx + r))),
      Math.max(m, Math.floor(this.gx(cz - r))),
      Math.min(this.N - m, Math.ceil(this.gx(cz + r))),
    ];
  }

  // Schneidet Boden entlang einer Strecke (Schneidkante) bis auf Höhe y ab.
  // Gibt entnommenes Volumen und überwiegendes Material zurück.
  cutSegment(ax, az, bx, bz, y, halfThick, maxVol, frac = 1) {
    const out = { vol: 0, mat: MAT.SOIL };
    if (maxVol <= 0) return out;
    const r = Math.max(Math.abs(bx - ax), Math.abs(bz - az)) * 0.5 + halfThick + this.cell;
    const cx = (ax + bx) / 2, cz = (az + bz) / 2;
    const [i0, i1, j0, j1] = this._range(cx, cz, r);
    const dx = bx - ax, dz = bz - az;
    const l2 = dx * dx + dz * dz || 1e-6;
    const list = [];
    let avail = 0;
    const P = this.pave;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const px = this.wx(i), pz = this.wx(j);
        let t = ((px - ax) * dx + (pz - az) * dz) / l2;
        t = clamp(t, 0, 1);
        const qx = ax + dx * t - px, qz = az + dz * t - pz;
        if (qx * qx + qz * qz > halfThick * halfThick) continue;
        const k = j * this.V + i;
        // Zähne und Brocken: die Schnittfläche bleibt etwas uneben
        let d = this.h[k] - y - Math.random() * 0.04;
        // intakte Asphaltdecke: Löffel und Schild nehmen nur loses Material obenauf
        if (P && P[k] > 0.005 && d > this.fill[k] + 0.001) {
          out.hard = true;
          d = this.fill[k];
        }
        if (d > 0.001) {
          list.push(k, d);
          // Lockervolumen: loses Material 1:1, gewachsener Boden lockert auf
          const fl = Math.min(this.fill[k], d);
          avail += fl + (d - fl) * this.bulking;
        }
      }
    }
    if (!list.length) return out;
    // frac < 1: harter Boden – die Schneide löst nur einen Teil des überstrichenen Materials
    const f = Math.min(1, maxVol / (avail * this.area)) * frac;
    const mv = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0 };
    for (let q = 0; q < list.length; q += 2) {
      const k = list[q], d = list[q + 1] * f;
      this._remove(k, d, mv);
    }
    let best = 1, bv = -1;
    for (const m in mv) if (mv[m] > bv) { bv = mv[m]; best = +m; }
    out.vol = avail * f * this.area;
    out.mat = best;
    this.moved += out.vol;
    this.markDirty(i0, j0, i1, j1);
    this.markRelax(i0, j0, i1, j1);
    this.markCollapse(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
    return out;
  }

  _remove(k, d, mv) {
    const fl = this.fill[k];
    const fromFill = Math.min(fl, d);
    if (fromFill > 0) {
      mv[this.fillMat[k] || 1] += fromFill;
      this.fill[k] = fl - fromFill;
    }
    const nat = d - fromFill;
    const base = this.pave ? this.pave0[k] : 0;
    if (nat > 0) {
      // was unter der Felsoberkante liegt, bricht als Schotter (Bruchstein)
      const bottom = this.h0[k] - (this.h[k] - fl - nat), rockPart = clamp(bottom - this.rockD[k], 0, nat);
      if (rockPart > 0) mv[MAT.GRAVEL] += rockPart * 1.45;
      if (nat > rockPart) mv[this.surf[k] === MAT.GRAVEL && this.h0[k] - (this.h[k] - fl) < 0.3 + base ? MAT.GRAVEL : MAT.SOIL] += (nat - rockPart) * this.bulking;
    }
    this.h[k] -= d;
    this.wear[k] = 1;
    if (this.fill[k] < 0.001) { this.fillMat[k] = 0; this.dens[k] = 0; }
  }

  // Ausgehobenes Volumen (gewachsener Boden unter der Ursprungshöhe) in einem Rechteck
  excavatedRect(cx, cz, hw, hd, yaw = 0, maxDepth = 99) {
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const r = Math.sqrt(hw * hw + hd * hd);
    const i0 = Math.max(1, Math.floor(this.gx(cx - r))), i1 = Math.min(this.N - 1, Math.ceil(this.gx(cx + r)));
    const j0 = Math.max(1, Math.floor(this.gx(cz - r))), j1 = Math.min(this.N - 1, Math.ceil(this.gx(cz + r)));
    let v = 0;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - cx, dz = this.wx(j) - cz;
        const lx = dx * c - dz * s, lz = dx * s + dz * c;
        if (Math.abs(lx) > hw || Math.abs(lz) > hd) continue;
        const k = j * this.V + i;
        v += clamp(this.h0[k] - this.h[k], 0, maxDepth);
      }
    }
    return v * this.area;
  }

  // Verdichtung: schwere Maschinen drücken loses Material zusammen (Spurrillen)
  compact(x, z, r, pressure, dt, vib = 0) {
    const [i0, i1, j0, j1] = this._range(x, z, r);
    let any = false;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - x, dz = this.wx(j) - z;
        if (dx * dx + dz * dz > r * r) continue;
        const k = j * this.V + i;
        // Grasnarbe nutzt sich erst nach vielen Überfahrten ab (die einzelnen Abdrücke zeichnet tracks.js)
        if (this.wear[k] < 1) { this.wear[k] = Math.min(1, this.wear[k] + pressure * dt * 0.06); any = true; }
        const fl = this.fill[k];
        if (this.pave && this.fillMat[k] === MAT.HOTMIX && fl > 0.004) {
          // Mischgut: Walze mit Vibration verdichtet zur fertigen Decke, Reifen machen nur Spuren
          this.comp[k] = Math.min(1, this.comp[k] + (vib > 0 ? vib * dt * 1.3 : pressure * dt * 0.02));
          if (this.comp[k] >= 0.999) {
            const thick = fl / 1.2;
            this.h[k] -= fl - thick;
            this.pave[k] += thick;
            this.fresh[k] = 1; this.milled[k] = 0; this.crack[k] = 0; this.mark[k] = 0;
            this.fill[k] = 0; this.fillMat[k] = 0; this.comp[k] = 0;
            this.pavedArea += this.area;
            any = true;
          }
          continue;
        }
        const d0 = this.dens[k] / 255;
        if (d0 >= 0.996) continue;
        // Verdichtung je Überfahrt; Walze mit Vibration schafft es in wenigen Übergängen
        const dd = Math.min(1 - d0, (pressure * 0.05 + vib * 1.4) * dt);
        if (dd < 0.002) continue;
        this.dens[k] = Math.min(255, Math.round((d0 + dd) * 255));
        if (fl < 0.02) continue; // gewachsener Boden: wird nur fester
        // loses Material setzt sich bis zur vollen Verdichtung um ~13 %
        const cmp = fl * 0.13 * dd;
        this.fill[k] -= cmp; this.h[k] -= cmp; any = true;
      }
    }
    if (any) { this.markDirty(i0, j0, i1, j1); this.markRelax(i0, j0, i1, j1); }
  }

  // Nässe 0..1 (Natur: aus der Wassersimulation – Ufer, überflutete und frisch abgetrocknete Stellen)
  wetAt(k) {
    const W = this.water;
    if (!W || !W.moist) return 0;
    const st = W.stride, i = k % this.V, j = (k / this.V) | 0;
    return W.moist[Math.round(j / st) * W.n + Math.round(i / st)];
  }

  // Wie weich ist der Boden? 0 = trägt (Wiese, Schotter, Asphalt), ~1 = lose Erde, ~2 = Matsch
  softAt(k) {
    const fl = this.fill[k];
    let s, wetF = 1;
    if (fl > 0.03) {
      const m = this.fillMat[k];
      if (m === MAT.HOTMIX) return 0;
      if (m === MAT.SOIL) s = 0.9;
      else if (m === MAT.GRAVEL) { s = 0.16; wetF = 0.12; } // Kies trägt auch nass
      else if (m === MAT.MILLINGS) { s = 0.25; wetF = 0.3; }
      else { s = 0.35; wetF = 0.5; }
    } else {
      if (this.pave && this.pave[k] > 0.005) return 0;
      const surf = this.surf[k];
      if (surf === MAT.GRAVEL || surf === MAT.CONCRETE) { s = 0; wetF = 0.1; }
      else if (surf === SURF.PATH) { s = 0.02; wetF = 0.2; } // festgefahrener Feldweg
      else if (surf === SURF.SAND) s = 0.3;
      else if (surf === SURF.BED) { s = 0.15; wetF = 0.45; }
      else s = this.h0[k] - (this.h[k] - fl) > 0.04 ? 0.3 : 0.03; // aufgerissener Boden / Grasnarbe
    }
    // verdichteter Boden trägt (festgefahrene Spur, gewalzte Schüttung)
    return (s + this.wetAt(k) * 1.4 * wetF) * (1 - 0.7 * (this.dens[k] / 255));
  }

  // Wie schwer lässt sich hier graben? (Löffelspitze auf Höhe y)
  // lose Schüttung 0,35 · Mutterboden 0,6 · Lehm 1,0–1,3 · Fels 4 · nass weicher, verdichtet fester
  hardAt(x, z, y) {
    const i = clamp(Math.round(this.gx(x)), 0, this.N), j = clamp(Math.round(this.gx(z)), 0, this.N);
    const k = j * this.V + i;
    const fl = this.fill[k];
    if (this.h[k] - y <= fl + 0.03 && fl > 0.03) return 0.35 * (1 + 0.6 * (this.dens[k] / 255));
    const depth = this.h0[k] - y;
    const s = this.surf[k];
    let hd;
    if (depth > this.rockD[k]) hd = 4;
    else if (s === SURF.SAND || s === SURF.BED) hd = 0.5;
    else if ((s === MAT.GRAVEL || s === MAT.CONCRETE) && depth < 0.4) hd = 1.3; // Tragschicht
    else if (depth < 0.35) hd = 0.6;
    else hd = 1.0 + 0.3 * clamp((depth - 0.35) / 1.5, 0, 1);
    if (hd < 4) hd *= 1 - 0.3 * Math.min(1, this.wetAt(k)) + 0.3 * (this.dens[k] / 255);
    return hd;
  }

  // Haftreibung Reifen/Boden (µ): Asphalt griffig, Schotter und Feldweg gut, Wiese mittel,
  // lose Erde und Sand weniger, nasser Boden/Matsch rutschig
  gripAt(x, z) {
    const i = clamp(Math.round(this.gx(x)), 0, this.N), j = clamp(Math.round(this.gx(z)), 0, this.N);
    const k = j * this.V + i;
    const fl = this.fill[k];
    let mu, wetF = 1;
    if (fl > 0.03) {
      const m = this.fillMat[k];
      if (m === MAT.SOIL) mu = 0.5;
      else if (m === MAT.GRAVEL) { mu = 0.6; wetF = 0.25; }
      else if (m === MAT.HOTMIX) { mu = 0.7; wetF = 0.2; }
      else if (m === MAT.MILLINGS) { mu = 0.66; wetF = 0.3; }
      else { mu = 0.55; wetF = 0.5; }
    } else if (this.pave && this.pave[k] > 0.005) { mu = 0.85; wetF = 0.3; }
    else {
      const surf = this.surf[k];
      if (surf === MAT.CONCRETE) { mu = 0.8; wetF = 0.3; }
      else if (surf === MAT.GRAVEL) { mu = 0.68; wetF = 0.25; }
      else if (surf === SURF.PATH) { mu = 0.64; wetF = 0.6; }
      else if (surf === SURF.SAND) mu = 0.42;
      else if (surf === SURF.BED) { mu = 0.4; wetF = 0.8; }
      else mu = this.h0[k] - (this.h[k] - fl) > 0.04 ? 0.48 : 0.58; // aufgerissener Boden / Wiese
    }
    mu += (0.7 - mu) * 0.35 * (this.dens[k] / 255) * (mu < 0.7 ? 1 : 0); // festgefahren greift besser
    return clamp(mu * (1 - 0.62 * Math.min(1, this.wetAt(k) * 1.3) * wetF), 0.14, 0.9);
  }

  // Reifen oder Kettenabschnitt drückt eine Spurrille in weichen Boden. Der verdrängte Boden
  // quillt seitlich als Wulst heraus, ein Teil wird verdichtet. (fx, fz) = Fahrtrichtung.
  // Rückgabe: mittlere Rillentiefe unter dem Kontakt (m)
  sink(x, z, r, load, dt, fx, fz, moving) {
    const R = r + 0.4;
    const [i0, i1, j0, j1] = this._range(x, z, R);
    const V = this.V, h = this.h, fill = this.fill;
    const inner = this._sinkIn || (this._sinkIn = []), side = this._sinkSide || (this._sinkSide = []);
    inner.length = 0; side.length = 0;
    let rim = 0;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - x, dz = this.wx(j) - z;
        const lon = dx * fx + dz * fz, lat = dx * fz - dz * fx;
        if (Math.abs(lon) > R) continue;
        const al = Math.abs(lat);
        const k = j * V + i;
        if (al <= r && Math.abs(lon) <= r + 0.05) inner.push(k);
        else if (al > r && al <= R) { side.push(k); rim += h[k]; }
      }
    }
    if (!inner.length || !side.length) return 0;
    rim /= side.length;
    let depthSum = 0, push = 0, mat = MAT.SOIL;
    const rate = moving ? 0.9 : 0.08;
    for (const k of inner) {
      const cur = rim - h[k];
      depthSum += Math.max(0, cur);
      const soft = this.softAt(k);
      if (soft < 0.05) continue;
      const maxD = soft * load * 0.22;
      if (cur >= maxD) continue;
      const fl = fill[k];
      // nicht tiefer als die weiche Schicht (lose Erde bzw. Matsch über festem Untergrund)
      const floor = this.h0[k] - 0.15 - this.wetAt(k) * 0.45;
      let dz = Math.min(maxD - cur, soft * load * rate * dt, h[k] - Math.min(floor, h[k] - fl));
      if (dz <= 0.0004) continue;
      const fromFill = Math.min(fl, dz);
      if (fromFill > 0 && fl > 0.03) mat = this.fillMat[k] || MAT.SOIL;
      fill[k] = fl - fromFill;
      if (fill[k] < 0.001) { fill[k] = 0; this.fillMat[k] = 0; }
      h[k] -= dz;
      // die Rillensohle wird zusammengedrückt: weitere Überfahrten sinken kaum noch tiefer
      this.dens[k] = Math.min(255, this.dens[k] + Math.round(dz * 900));
      // nasser Boden lässt sich kaum verdichten: fast alles quillt heraus
      push += dz * (0.5 + 0.35 * Math.min(1, this.wetAt(k)));
    }
    if (push > 0) {
      const add = push / side.length;
      for (const k of side) this._add(k, add, mat);
      this.markDirty(i0, j0, i1, j1);
      this.markRelax(i0, j0, i1, j1);
    }
    return depthSum / inner.length;
  }

  // Auflast an der Grubenkante (schwere Maschine) beschleunigt den Böschungsbruch
  surcharge(x, z, r, amount) {
    const [i0, i1, j0, j1] = this._range(x, z, r);
    for (let j = j0; j <= j1; j += 2) {
      for (let i = i0; i <= i1; i += 2) {
        const k = j * this.V + i;
        if (this.h0[k] - (this.h[k] - this.fill[k]) < -0.05) continue;
        this.stress[k] += amount;
        this.cand.add(k);
      }
    }
  }

  // Material ablegen, verteilt als flacher Hügel (Gaußglocke)
  deposit(x, z, vol, mat = MAT.SOIL, radius = 0.5) {
    if (vol <= 0) return;
    const [i0, i1, j0, j1] = this._range(x, z, radius * 1.6);
    const ks = [];
    let wsum = 0;
    const s2 = radius * radius;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - x, dz = this.wx(j) - z;
        const d2 = dx * dx + dz * dz;
        if (d2 > s2 * 2.56) continue;
        // klumpig abladen statt glatter Glocke
        const w = Math.exp(-d2 / s2) * (0.55 + 0.9 * Math.random());
        ks.push(j * this.V + i, w);
        wsum += w;
      }
    }
    if (!wsum) return;
    const dhTot = vol / this.area;
    for (let q = 0; q < ks.length; q += 2) {
      const k = ks[q];
      const dh = (dhTot * ks[q + 1]) / wsum;
      this._add(k, dh, mat);
    }
    this.markDirty(i0, j0, i1, j1);
    this.markRelax(i0, j0, i1, j1);
  }

  _add(k, dh, mat) {
    if (this.zone[k] === 1) { this.disposed[mat] = (this.disposed[mat] || 0) + dh * this.area; return; }
    // ein Haufen anderes Material deckt die Stelle ab (z. B. Erde rutscht auf das Kiesbett)
    if (!this.fillMat[k] || (mat !== this.fillMat[k] && dh > 0.2 * this.fill[k])) this.fillMat[k] = mat;
    // frisch geschüttetes Material ist locker: Verdichtung mischt sich anteilig
    if (dh > 0) this.dens[k] = Math.round((this.dens[k] * this.fill[k]) / (this.fill[k] + dh));
    this.fill[k] += dh;
    this.h[k] += dh;
  }

  // Grasnarbe abnutzen (Fahrspuren)
  addWear(x, z, r, amount) {
    const [i0, i1, j0, j1] = this._range(x, z, r);
    let changed = false;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - x, dz = this.wx(j) - z;
        if (dx * dx + dz * dz > r * r) continue;
        const k = j * this.V + i;
        if (this.wear[k] < 1) {
          this.wear[k] = Math.min(1, this.wear[k] + amount);
          changed = true;
        }
      }
    }
    if (changed) this.markDirty(i0, j0, i1, j1);
  }

  // Gelände in einem Rechteck exakt auf Höhe y bringen (Feinplanum durch Bautrupp)
  levelRect(cx, cz, hw, hd, yaw, y, surf = MAT.GRAVEL) {
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const r = Math.sqrt(hw * hw + hd * hd);
    const [i0, i1, j0, j1] = this._range(cx, cz, r);
    let removed = 0;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - cx, dz = this.wx(j) - cz;
        const lx = dx * c - dz * s, lz = dx * s + dz * c;
        if (Math.abs(lx) > hw || Math.abs(lz) > hd) continue;
        const k = j * this.V + i;
        removed += this.h[k] - y;
        this.h[k] = y;
        this.h0[k] = y;
        this.fill[k] = 0;
        this.surf[k] = surf;
        this.wear[k] = 0;
      }
    }
    this.markDirty(i0, j0, i1, j1);
    this.markRelax(i0 - 2, j0 - 2, i1 + 2, j1 + 2);
    return removed * this.area;
  }

  // ---------- Asphalt ----------
  // Kaltfräse: Walze schneidet entlang der Strecke a-b bis auf Höhe y. Rückgabe: Lockervolumen und Material
  millSegment(ax, az, bx, bz, y, halfThick) {
    const out = { vol: 0, mat: MAT.MILLINGS };
    const r = Math.max(Math.abs(bx - ax), Math.abs(bz - az)) * 0.5 + halfThick + this.cell;
    const [i0, i1, j0, j1] = this._range((ax + bx) / 2, (az + bz) / 2, r);
    const dx = bx - ax, dz = bz - az;
    const l2 = dx * dx + dz * dz || 1e-6;
    let asph = 0, gravel = 0, loose = 0;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const px = this.wx(i), pz = this.wx(j);
        const t = clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1);
        const qx = ax + dx * t - px, qz = az + dz * t - pz;
        if (qx * qx + qz * qz > halfThick * halfThick) continue;
        const k = j * this.V + i;
        let d = this.h[k] - y;
        if (d <= 0.002) continue;
        const fl = Math.min(this.fill[k], d);
        if (fl > 0) { loose += fl; this.fill[k] -= fl; if (this.fill[k] < 0.001) this.fillMat[k] = 0; }
        let rest = d - fl;
        const pv = this.pave ? this.pave[k] : 0;
        const pc = Math.min(pv, rest);
        if (pc > 0) {
          asph += pc * 1.25;
          this.pave[k] = pv - pc;
          rest -= pc;
        }
        if (rest > 0) gravel += rest * this.bulking;
        this.h[k] -= d;
        if (this.pave) {
          this.mark[k] = 0;
          this.fresh[k] = 0;
          this.crack[k] *= 0.3;
          this.milled[k] = this.pave[k] > 0.005 ? 1 : 0;
        }
      }
    }
    out.vol = (asph + gravel + loose) * this.area;
    out.mat = gravel > asph + loose ? MAT.GRAVEL : MAT.MILLINGS;
    if (out.vol > 0) { this.markDirty(i0, j0, i1, j1); this.markRelax(i0, j0, i1, j1); }
    return out;
  }

  // Hydraulikhammer: Schläge lassen die Decke reißen und in Schollen zerbrechen. Rückgabe: gebrochenes Volumen
  breakPave(x, z, r, energy) {
    if (!this.pave) return 0;
    const [i0, i1, j0, j1] = this._range(x, z, r);
    let broken = 0, any = false;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const dx = this.wx(i) - x, dz = this.wx(j) - z;
        const d2 = dx * dx + dz * dz;
        if (d2 > r * r) continue;
        const k = j * this.V + i;
        const pv = this.pave[k];
        if (pv <= 0.005) continue;
        this.crack[k] += energy * (0.35 + 1 - Math.sqrt(d2) / r);
        any = true;
        if (this.crack[k] < 1) continue;
        const add = pv * 1.4; // Schollen lockern auf
        this.pave[k] = 0; this.fresh[k] = 0; this.milled[k] = 0; this.mark[k] = 0;
        this.h[k] += add - pv;
        if (this.fill[k] < add * 0.8 || !this.fillMat[k]) this.fillMat[k] = MAT.ASPHALT;
        this.fill[k] += add;
        broken += add;
      }
    }
    if (any) this.markDirty(i0, j0, i1, j1);
    if (broken > 0) this.markRelax(i0, j0, i1, j1);
    return broken * this.area;
  }

  // Fertiger-Bohle: legt loses Mischgut bis zur Höhe yTop ein. Rückgabe: verbrauchtes Volumen, neu belegte Fläche
  layHotMix(ax, az, bx, bz, yTop, halfThick, maxVol) {
    const out = { vol: 0, area: 0 };
    if (!this.pave || maxVol <= 0) return out;
    const r = Math.max(Math.abs(bx - ax), Math.abs(bz - az)) * 0.5 + halfThick + this.cell;
    const [i0, i1, j0, j1] = this._range((ax + bx) / 2, (az + bz) / 2, r);
    const dx = bx - ax, dz = bz - az;
    const l2 = dx * dx + dz * dz || 1e-6;
    const ks = [];
    let need = 0;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const px = this.wx(i), pz = this.wx(j);
        const t = clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1);
        const qx = ax + dx * t - px, qz = az + dz * t - pz;
        if (qx * qx + qz * qz > halfThick * halfThick) continue;
        const k = j * this.V + i;
        const add = yTop - this.h[k];
        if (add < 0.004) continue;
        ks.push(k, add);
        need += add;
      }
    }
    if (!ks.length) return out;
    const f = Math.min(1, maxVol / (need * this.area));
    for (let q = 0; q < ks.length; q += 2) {
      const k = ks[q], add = ks[q + 1] * f;
      if (this.fill[k] < 0.004) out.area += this.area;
      this.fillMat[k] = MAT.HOTMIX;
      this.fill[k] += add;
      this.h[k] += add;
      this.comp[k] = 0;
    }
    out.vol = need * f * this.area;
    this.markDirty(i0, j0, i1, j1);
    return out;
  }

  // Zählt Flächen im Rechteck (m²)
  paveStats(x0, z0, x1, z1) {
    const o = { milled: 0, broken: 0, fresh: 0, hot: 0, total: 0 };
    if (!this.pave) return o;
    const i0 = Math.max(1, Math.ceil(this.gx(x0))), i1 = Math.min(this.N - 1, Math.floor(this.gx(x1)));
    const j0 = Math.max(1, Math.ceil(this.gx(z0))), j1 = Math.min(this.N - 1, Math.floor(this.gx(z1)));
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const k = j * this.V + i;
        if (this.pave0[k] < 0.02) continue;
        o.total++;
        const pv = this.pave[k];
        if (this.fresh[k] && pv > 0.02) o.fresh++;
        else if (this.fill[k] > 0.004 && this.fillMat[k] === MAT.HOTMIX) o.hot++;
        else if (pv <= 0.005 && this.crack[k] >= 1) o.broken++;
        else if (this.milled[k] || this.pave0[k] - pv > 0.03) o.milled++;
      }
    }
    for (const key in o) o[key] *= this.area;
    return o;
  }

  // Kästen sammeln: überlappende Bereiche werden vereinigt, solange der gemeinsame Kasten nicht viel
  // größer wird (zwei Stellen weit auseinander oder eine schräge Flusslinie bleiben getrennte Kästen)
  _addBox(list, i0, j0, i1, j1, gap, cap = 24) {
    const area = (b) => (b[2] - b[0] + 1) * (b[3] - b[1] + 1);
    let b = [i0, j0, i1, j1];
    for (let again = true; again; ) {
      again = false;
      for (let q = list.length - 1; q >= 0; q--) {
        const d = list[q];
        if (d[0] - gap > b[2] || b[0] - gap > d[2] || d[1] - gap > b[3] || b[1] - gap > d[3]) continue;
        const u = [Math.min(d[0], b[0]), Math.min(d[1], b[1]), Math.max(d[2], b[2]), Math.max(d[3], b[3])];
        if (area(u) > 1.3 * (area(d) + area(b))) continue;
        b = u;
        list.splice(q, 1);
        again = true;
      }
    }
    if (list.length >= cap) {
      let best = 0, bc = Infinity;
      for (let q = 0; q < list.length; q++) {
        const d = list[q];
        const c = (Math.max(d[2], b[2]) - Math.min(d[0], b[0]) + 1) * (Math.max(d[3], b[3]) - Math.min(d[1], b[1]) + 1) - area(d);
        if (c < bc) { bc = c; best = q; }
      }
      const d = list[best];
      list.splice(best, 1);
      b = [Math.min(d[0], b[0]), Math.min(d[1], b[1]), Math.max(d[2], b[2]), Math.max(d[3], b[3])];
    }
    list.push(b);
  }
  markDirty(i0, j0, i1, j1) {
    this._addBox(this.dirty, i0, j0, i1, j1, 2);
    // Änderungsprotokoll für Deko, die dem Boden folgt (Erdbrocken, Kiesel, Gras)
    this.version = (this.version || 0) + 1;
    const L = this.chgLog || (this.chgLog = []);
    L.push([this.version, i0, j0, i1, j1]);
    if (L.length > 64) L.shift();
  }
  // Wurde seit Version v im Rechteck (Gitterindizes) etwas verändert?
  changedSince(v, i0, j0, i1, j1) {
    const L = this.chgLog;
    if (!L) return false;
    for (let q = L.length - 1; q >= 0; q--) {
      const e = L[q];
      if (e[0] <= v) break;
      if (e[1] <= i1 && e[3] >= i0 && e[2] <= j1 && e[4] >= j0) return true;
    }
    return false;
  }
  markRelax(i0, j0, i1, j1) {
    i0 = Math.max(1, i0 - 1); j0 = Math.max(1, j0 - 1);
    i1 = Math.min(this.N - 1, i1 + 1); j1 = Math.min(this.N - 1, j1 + 1);
    this._addBox(this.relaxBoxes, i0, j0, i1, j1, 2);
  }

  markCollapse(i0, j0, i1, j1) {
    i0 = Math.max(3, i0); j0 = Math.max(3, j0); i1 = Math.min(this.N - 3, i1); j1 = Math.min(this.N - 3, j1);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) this.cand.add(j * this.V + i);
  }

  // Böschungsrutschung: loses Material rutscht, bis der Schüttwinkel erreicht ist
  relax(iterations = 2) {
    if (!this.relaxBoxes.length) return;
    const boxes = this.relaxBoxes;
    this.relaxBoxes = [];
    for (const b of boxes) {
      const r = this._relaxBox(b, iterations);
      if (r) this._addBox(this.relaxBoxes, r[0], r[1], r[2], r[3], 2);
    }
  }
  _relaxBox(box, iterations) {
    const { V, h, fill, cell, rough, dens } = this;
    const diagD = cell * Math.SQRT2;
    const W = this.water, wst = W ? W.stride : 1, wn = W ? W.n : 0;
    const NB = [1, 0, -1, 0, 0, 1, 0, -1, 1, 1, -1, -1, 1, -1, -1, 1];
    for (let it = 0; it < iterations && box; it++) {
      const [i0, j0, i1, j1] = box;
      let ni0 = 1e9, nj0 = 1e9, ni1 = -1, nj1 = -1;
      const odd = it & 1;
      for (let jj = j0; jj <= j1; jj++) {
        const j = odd ? j1 - (jj - j0) : jj;
        for (let ii = i0; ii <= i1; ii++) {
          const i = odd ? i1 - (ii - i0) : ii;
          const k = j * V + i;
          // Schüttwinkel dieser Stelle: je Material, nass flacher, verdichtet etwas steiler
          const mk = fill[k] > 0.01 ? this.fillMat[k] || 1 : 1;
          let tk = TAN_REP[mk];
          let tNat = this.tanNatural;
          if (W) {
            const wi = Math.round(j / wst) * wn + Math.round(i / wst);
            const wt = W.moist ? Math.min(1, W.moist[wi]) : 0;
            tk *= 1 - WET_REP[mk] * wt;
            // Erde unter Wasser ist nass und breitet sich flach aus (Kies nicht)
            if (fill[k] > 0.01 && mk !== MAT.GRAVEL && W.d[wi] > 0.05) tk = Math.min(tk, this.tanWet);
            // durchnässter gewachsener Hang wird zum Schlammrutsch
            if (wt > 0.3) tNat = Math.min(tNat, lerp(this.tanNatural, 1.0, (wt - 0.3) / 0.7));
          }
          tk *= (1 + 0.22 * (dens[k] / 255)) * rough[k];
          const limK = tk * cell, limKd = tk * diagD;
          for (let q = 0; q < 16; q += 2) {
            const ni = i + NB[q], nj = j + NB[q + 1];
            if (ni < 1 || nj < 1 || ni >= this.N || nj >= this.N) continue;
            const n = nj * V + ni;
            const diff = h[k] - h[n];
            const diag = q >= 8;
            const lim = diag ? limKd : limK;
            if (diff <= lim) continue;
            // Sand fließt zügig: ~30 % des Überschusses je Schritt
            let amt = (diff - lim) * 0.3;
            // loses Material rutscht; gewachsener Boden nur bei Überhang (nass schon früher)
            const limNat = tNat * (diag ? diagD : cell);
            let movable = fill[k];
            if (diff > limNat) movable += (diff - limNat) * 0.35;
            if (amt > movable) amt = movable;
            if (amt < 0.0004) continue;
            const mt = this.fillMat[k] || 1;
            const fromFill = Math.min(fill[k], amt);
            fill[k] -= fromFill;
            h[k] -= amt;
            if (fill[k] < 0.001) this.fillMat[k] = 0;
            // nachbrechender gewachsener Boden lockert auf
            this._add(n, fromFill + (amt - fromFill) * this.bulking, mt);
            if (i < ni0) ni0 = i; if (i > ni1) ni1 = i;
            if (j < nj0) nj0 = j; if (j > nj1) nj1 = j;
            if (ni < ni0) ni0 = ni; if (ni > ni1) ni1 = ni;
            if (nj < nj0) nj0 = nj; if (nj > nj1) nj1 = nj;
          }
        }
      }
      if (ni1 < 0) box = null;
      else {
        box = [Math.max(1, ni0 - 2), Math.max(1, nj0 - 2), Math.min(this.N - 1, ni1 + 2), Math.min(this.N - 1, nj1 + 2)];
        this.markDirty(box[0], box[1], box[2], box[3]);
      }
    }
    return box;
  }

  // Böschungsbruch: steile Wände aus gewachsenem Boden bauen Spannung auf und brechen in Brocken ab
  updateCollapse(dt) {
    this.collapseT += dt;
    if (this.collapseT < 0.2) return;
    const step = this.collapseT;
    this.collapseT = 0;
    if (!this.cand.size) return;
    const list = [...this.cand];
    this.cand.clear();
    const { V, h, fill, cell } = this;
    const NB4 = [1, 0, -1, 0, 0, 1, 0, -1];
    let events = 0;
    for (const k of list) {
      const i = k % V, j = (k / V) | 0;
      if (i < 3 || j < 3 || i > this.N - 3 || j > this.N - 3) continue;
      const natTop = h[k] - fill[k];
      // Fels steht senkrecht – nur Boden darüber kann nachbrechen
      if (this.h0[k] - natTop > this.rockD[k] + 0.05) { this.stress[k] = 0; continue; }
      let worst = 0, wn = -1, wq = 0;
      for (let q = 0; q < 8; q += 2) {
        const n = (j + NB4[q + 1]) * V + (i + NB4[q]);
        const d = natTop - h[n];
        if (d > worst) { worst = d; wn = n; wq = q; }
      }
      const slope = worst / cell;
      if (slope < 1.2) { this.stress[k] = Math.max(0, this.stress[k] - step); continue; }
      // Wandhöhe: Abfall über ~1 m in Richtung des steilsten Nachbarn
      let wall = worst;
      for (let s2 = 2; s2 <= 4; s2++) {
        const ii = i + NB4[wq] * s2, jj = j + NB4[wq + 1] * s2;
        if (ii < 1 || jj < 1 || ii >= this.N || jj >= this.N) break;
        wall = Math.max(wall, natTop - h[jj * V + ii]);
      }
      // Spannung wächst, je steiler und vor allem je höher die Wand ist
      // (bindiger Boden: ~1 m hohe Wände stehen lange, ab ~2 m bricht es nach Sekunden nach)
      // nasse Wände (Ufer, Grundwasser) halten deutlich weniger
      const wet = this.water ? Math.min(1, this.wetAt(k)) : 0;
      const over = slope / (this.crit[k] * (1 - 0.32 * wet));
      const hf = Math.min(wall, 4) / 1.5;
      this.stress[k] += step * (Math.max(0, over - 0.8) * 0.045 * hf * hf * (1 + wet) + (over > 1 ? 0.004 : 0));
      // Vorwarnung: angespannte Wand rieselt an der Kante
      if (this.stress[k] > 0.45 && Math.random() < step * 0.3 * this.stress[k]) {
        const n = wn, crumb = Math.min(0.008, Math.max(0, natTop - h[n]) * 0.04);
        if (crumb > 0.002) {
          h[k] -= crumb;
          this._add(n, crumb * this.bulking, MAT.SOIL);
          this.markDirty(i - 1, j - 1, i + 1, j + 1);
          this.markRelax(i - 2, j - 2, i + 2, j + 2);
        }
        if (this.onCrumble) this.onCrumble(this.wx(i), h[k], this.wx(j), this.wx(n % V) - this.wx(i), this.wx((n / V) | 0) - this.wx(j));
      }
      if (this.stress[k] < 1 || events > 5) { this.cand.add(k); continue; }
      this.stress[k] = 0;
      events++;
      this._failure(i, j, wn, Math.max(worst, wall * 0.7));
    }
  }

  _failure(i, j, lowN, drop) {
    const { V, h, fill, cell } = this;
    const ni = lowN % V, nj = (lowN / V) | 0;
    const di = i - ni, dj = j - nj; // hangaufwärts
    const targetSlope = Math.tan(((48 + Math.random() * 12) * Math.PI) / 180);
    const depthCells = clamp(Math.ceil(drop / (targetSlope * cell)), 1, 8);
    const widthCells = 1 + ((Math.random() * 3) | 0);
    const baseH = h[lowN];
    let vol = 0, cx = 0, cy = 0, cz = 0, cnt = 0;
    for (let s = 0; s < depthCells; s++) {
      for (let w = -widthCells; w <= widthCells; w++) {
        const ci = i + di * s + (dj !== 0 ? w : 0);
        const cj = j + dj * s + (di !== 0 ? w : 0);
        if (ci < 3 || cj < 3 || ci > this.N - 3 || cj > this.N - 3) continue;
        const k = cj * V + ci;
        const allowed = baseH + targetSlope * cell * (s + 1);
        const natTop = h[k] - fill[k];
        if (natTop <= allowed) continue;
        const cut = natTop - allowed;
        const total = cut + fill[k];
        vol += cut * this.bulking + fill[k];
        h[k] -= total;
        fill[k] = 0; this.fillMat[k] = 0;
        cx += this.wx(ci); cy += h[k] + total * 0.5; cz += this.wx(cj); cnt++;
      }
    }
    if (vol <= 0 || !cnt) return;
    vol *= this.area;
    cx /= cnt; cy /= cnt; cz /= cnt;
    this.markDirty(i - 10, j - 10, i + 10, j + 10);
    this.markRelax(i - 10, j - 10, i + 10, j + 10);
    this.markCollapse(i - 10, j - 10, i + 10, j + 10);
    const dl = Math.hypot(di, dj) || 1;
    if (this.onClod) this.onClod(cx, cy, cz, vol, MAT.SOIL, -di / dl, -dj / dl);
    else this.deposit(this.wx(ni), this.wx(nj), vol, MAT.SOIL, 0.5);
  }

  // Deponie: loses Material in der Zone wird abtransportiert
  processZones(dt) {
    if (!this.zoneBox) return;
    const [i0, j0, i1, j1] = this.zoneBox;
    let any = false;
    const rate = Math.min(1, dt * 0.25);
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const k = j * this.V + i;
        if (this.zone[k] !== 1 || this.fill[k] < 0.002) continue;
        const d = this.fill[k] * rate + 0.0005;
        const take = Math.min(this.fill[k], d);
        const mt = this.fillMat[k] || 1;
        this.disposed[mt] += take * this.area;
        this.fill[k] -= take;
        this.h[k] -= take;
        any = true;
      }
    }
    if (any) this.markDirty(i0, j0, i1, j1);
  }

  // ---------- Darstellung ----------
  _road(k, out, o) {
    const pv = this.pave[k];
    let c;
    const i = k % this.V, j = (k / this.V) | 0;
    const nv = noise2(i * 0.31, j * 0.31) * 0.5 + 0.5;
    if (pv > 0.005) {
      if (this.fresh[k]) {
        const t = nv * 0.25;
        out[o] = C.asphFresh[0] * (1 + t); out[o + 1] = C.asphFresh[1] * (1 + t); out[o + 2] = C.asphFresh[2] * (1 + t);
        return;
      }
      if (this.milled[k]) c = this.roadFx ? C.milled : j & 1 ? C.milled : C.milledGroove;
      else {
        const w = noise2(i * 0.05 + 3, j * 0.9) * 0.5 + 0.5;
        const t = 0.3 + nv * 0.5;
        out[o] = lerp(C.asphWorn[0], C.asphOld[0], t * w + 0.2);
        out[o + 1] = lerp(C.asphWorn[1], C.asphOld[1], t * w + 0.2);
        out[o + 2] = lerp(C.asphWorn[2], C.asphOld[2], t * w + 0.2);
        const m = this.mark[k];
        if (m && !this.roadFx) { const mc = m === 2 ? C.yellow : C.white; out[o] = mc[0]; out[o + 1] = mc[1]; out[o + 2] = mc[2]; }
        const ck = Math.min(1, this.crack[k]);
        if (ck > 0.05) {
          out[o] = lerp(out[o], C.asphCrack[0], ck * 0.85); out[o + 1] = lerp(out[o + 1], C.asphCrack[1], ck * 0.85); out[o + 2] = lerp(out[o + 2], C.asphCrack[2], ck * 0.85);
        }
        return;
      }
      out[o] = c[0] * (0.92 + nv * 0.16); out[o + 1] = c[1] * (0.92 + nv * 0.16); out[o + 2] = c[2] * (0.92 + nv * 0.16);
      return;
    }
    // Decke entfernt: Tragschicht aus Schotter
    c = C.base;
    out[o] = c[0] * (0.9 + nv * 0.2); out[o + 1] = c[1] * (0.9 + nv * 0.2); out[o + 2] = c[2] * (0.9 + nv * 0.2);
  }

  _color(k, out, o) {
    const fl = this.fill[k];
    const natTop = this.h[k] - fl;
    const depth = this.h0[k] - natTop;
    let r, g, b;
    // Gewachsener Boden: Farbe nach Tiefe (Bodenhorizonte)
    if (this.pave && this.pave0[k] > 0 && depth < this.pave0[k] + 0.4) {
      this._road(k, out, o);
      r = out[o]; g = out[o + 1]; b = out[o + 2];
    } else if (depth > 0.04) {
      let c1, c2, t;
      if (depth < 0.35) { c1 = C.topsoil; c2 = C.topsoil; t = 0; }
      else if (depth < 0.6) { c1 = C.topsoil; c2 = C.clay; t = (depth - 0.35) / 0.25; }
      else if (depth < 2.3) { c1 = C.clay; c2 = C.clay; t = 0; }
      else if (depth < 2.7) { c1 = C.clay; c2 = C.sand; t = (depth - 2.3) / 0.4; }
      else if (depth < 5.5) { c1 = C.sand; c2 = C.sand; t = 0; }
      else { c1 = C.sand; c2 = C.deep; t = Math.min(1, (depth - 5.5) / 1.0); }
      r = lerp(c1[0], c2[0], t); g = lerp(c1[1], c2[1], t); b = lerp(c1[2], c2[2], t);
      const surf = this.surf[k];
      if (surf === MAT.GRAVEL && depth < 0.3) { r = C.gravel[0] * 0.9; g = C.gravel[1] * 0.9; b = C.gravel[2] * 0.9; }
      // bis auf den Fels gegraben: Gestein (zum Übergang hin verwittert)
      const rd = this.rockD[k];
      if (depth > rd - 0.15) {
        const tr = clamp((depth - rd + 0.15) / 0.3, 0, 1);
        const nv = noise2((k % this.V) * 0.4, ((k / this.V) | 0) * 0.4) * 0.5 + 0.5;
        r = lerp(r, lerp(C.rockDark[0], C.rock[0], nv), tr); g = lerp(g, lerp(C.rockDark[1], C.rock[1], nv), tr); b = lerp(b, lerp(C.rockDark[2], C.rock[2], nv), tr);
      }
    } else {
      const surf = this.surf[k];
      if (surf === MAT.GRAVEL) { r = C.gravel[0]; g = C.gravel[1]; b = C.gravel[2]; }
      else if (surf === MAT.CONCRETE) { r = C.concrete[0]; g = C.concrete[1]; b = C.concrete[2]; }
      else {
        const x = (k % this.V) * 0.11, z = Math.floor(k / this.V) * 0.11;
        const nv = noise2(x * 0.35, z * 0.35) * 0.5 + 0.5;
        if (surf === SURF.SAND || surf === SURF.BED) {
          // Ufer: trockener Sand oben, nasser Sand an der Wasserlinie, Kies im Flussbett
          const hsh = Math.sin((k % this.V) * 12.9898 + ((k / this.V) | 0) * 78.233) * 43758.5453;
          const pb = hsh - Math.floor(hsh);
          const c1 = surf === SURF.BED ? C.bed : C.shore, c2 = surf === SURF.BED ? C.pebble : C.shoreWet;
          const t = surf === SURF.BED ? (pb > 0.72 ? 0.7 : 0.15 * nv) : 0.25 + 0.35 * nv;
          r = lerp(c1[0], c2[0], t); g = lerp(c1[1], c2[1], t); b = lerp(c1[2], c2[2], t);
        } else if (surf === SURF.PATH) {
          // Feldweg: festgefahrene Erde mit Splitt, Fahrspuren dunkler
          const hsh = Math.sin((k % this.V) * 12.9898 + ((k / this.V) | 0) * 78.233) * 43758.5453;
          const pb = hsh - Math.floor(hsh);
          const t = 0.3 * nv + (pb > 0.8 ? 0.25 : 0);
          r = lerp(C.path[0], C.pathDark[0], t); g = lerp(C.path[1], C.pathDark[1], t); b = lerp(C.path[2], C.pathDark[2], t);
          if (pb > 0.93) { r = C.pebble[0]; g = C.pebble[1]; b = C.pebble[2]; }
        } else if (surf === SURF.FOREST) {
          // Waldboden: Nadelstreu, Laub, Moosflecken
          const m = Math.max(0, noise2(x * 0.5 + 4, z * 0.5 - 2));
          r = lerp(C.forest[0], C.needles[0], nv * 0.6); g = lerp(C.forest[1], C.needles[1], nv * 0.6); b = lerp(C.forest[2], C.needles[2], nv * 0.6);
          r = lerp(r, C.moss[0], m); g = lerp(g, C.moss[1], m); b = lerp(b, C.moss[2], m);
        } else {
          const dry = Math.max(0, noise2(x * 0.08 + 9, z * 0.08)) * 0.8;
          r = lerp(C.grass1[0], C.grass2[0], nv); g = lerp(C.grass1[1], C.grass2[1], nv); b = lerp(C.grass1[2], C.grass2[2], nv);
          r = lerp(r, C.grassDry[0], dry); g = lerp(g, C.grassDry[1], dry); b = lerp(b, C.grassDry[2], dry);
        }
        // Berge: oben kürzeres, helleres Berggras; steile Flanken mit Erosionsrinnen, Geröll und Fels
        const rd = this.rockD[k];
        if (rd < 2.6 && surf !== SURF.SAND && surf !== SURF.BED && surf !== SURF.PATH) {
          const sl = this._natSlope(k);
          if (surf === SURF.FOREST) {
            // am steilen Hang wachsen keine Bäume: statt Nadelstreu Bergwiese mit Moos
            const gt = smoothstep(0.45, 0.8, sl);
            const gr = lerp(C.grass1[0], C.alpine[0], nv), gg = lerp(C.grass1[1], C.alpine[1], nv), gb = lerp(C.grass1[2], C.alpine[2], nv);
            r = lerp(r, gr, gt); g = lerp(g, gg, gt); b = lerp(b, gb, gt);
          } else {
            const alt = clamp((this.h0[k] - 4) / 12, 0, 0.7);
            r = lerp(r, C.alpine[0], alt); g = lerp(g, C.alpine[1], alt); b = lerp(b, C.alpine[2], alt);
          }
          const ero = smoothstep(0.45, 0.85, sl) * clamp((2.2 - rd) / 1.5, 0, 1) * Math.max(0, noise2(x * 0.9 + 3, z * 0.25 - 1)) * 1.5;
          if (ero > 0) { const e = Math.min(0.75, ero); r = lerp(r, C.scree[0], e); g = lerp(g, C.scree[1], e); b = lerp(b, C.scree[2], e); }
          const rk = this._natural(k) ? this._rockAt(k) : 0;
          if (rk > 0) {
            const rv = noise2(x * 0.6 + 1.3, z * 0.6 + 8.1) * 0.5 + 0.5;
            const cr = lerp(C.rockDark[0], C.rock[0], rv), cg = lerp(C.rockDark[1], C.rock[1], rv), cb = lerp(C.rockDark[2], C.rock[2], rv);
            const t = Math.min(1, rk * 1.4);
            r = lerp(r, cr, t); g = lerp(g, cg, t); b = lerp(b, cb, t);
          }
        }
        const w = this.wear[k];
        if (w > 0) {
          r = lerp(r, C.mud[0], w); g = lerp(g, C.mud[1], w); b = lerp(b, C.mud[2], w);
        }
      }
      if (depth > 0.0) {
        const t = depth / 0.04;
        r = lerp(r, C.topsoil[0], t); g = lerp(g, C.topsoil[1], t); b = lerp(b, C.topsoil[2], t);
      }
    }
    // Loses Material obenauf
    if (fl > 0.002) {
      const m = this.fillMat[k];
      const c = m === MAT.RUBBLE ? C.rubble : m === MAT.GRAVEL ? C.gravel : m === MAT.CONCRETE ? C.concrete
        : m === MAT.ASPHALT ? C.chunks : m === MAT.MILLINGS ? C.millings : m === MAT.HOTMIX ? C.hot : C.soil;
      const t = Math.min(1, fl / (m === MAT.HOTMIX ? 0.012 : 0.05));
      let f = 1;
      if (m === MAT.GRAVEL) {
        // Kies: helle und dunkle Kiesel
        const hsh = Math.sin((k % this.V) * 12.9898 + ((k / this.V) | 0) * 78.233) * 43758.5453;
        const p = hsh - Math.floor(hsh);
        f = p > 0.8 ? 1.28 : p < 0.25 ? 0.68 : 0.88 + 0.28 * p;
      } else if (m === MAT.ASPHALT || m === MAT.MILLINGS) {
        // Schollen und Fräsgut: fleckig, einzelne Brocken
        const hsh = Math.sin((k % this.V) * 12.9898 + ((k / this.V) | 0) * 78.233) * 43758.5453;
        f = 0.6 + 0.8 * (hsh - Math.floor(hsh));
      }
      r = lerp(r, c[0] * f, t); g = lerp(g, c[1] * f, t); b = lerp(b, c[2] * f, t);
    }
    out[o] = r; out[o + 1] = g; out[o + 2] = b;
  }

  // Fahrbahnzustand je Gitterpunkt für den Shader: alte Decke / gefräst / neu, Markierung weiß / gelb
  _roadAttr(k, r, p, q) {
    let old = 0, mil = 0, frs = 0, wh = 0, ye = 0;
    const depth = this.h0[k] - (this.h[k] - this.fill[k]);
    if (this.pave0[k] > 0 && depth < this.pave0[k] + 0.4 && this.pave[k] > 0.005) {
      const fl = this.fill[k];
      const cov = fl > 0.002 ? 1 - Math.min(1, fl / (this.fillMat[k] === MAT.HOTMIX ? 0.012 : 0.05)) : 1;
      if (this.fresh[k]) frs = cov;
      else if (this.milled[k]) mil = cov;
      else {
        old = cov;
        const m = this.mark[k];
        if (m) {
          const v = cov * (1 - Math.min(1, this.crack[k]) * 0.85);
          if (m === 2) ye = v; else wh = v;
        }
      }
    }
    r[q * 3] = old; r[q * 3 + 1] = mil; r[q * 3 + 2] = frs;
    p[q * 2] = wh; p[q * 2 + 1] = ye;
  }

  _roadShader(fx) {
    const lines = fx.lines || [];
    const rect = fx.rect || { x0: 0, z0: 0, x1: 0, z1: 0 };
    const lanes = (fx.lanes || []).slice(0, 6);
    while (lanes.length < 6) lanes.push(1e4);
    return (sh) => {
      sh.uniforms.uLine = { value: lines.map((l) => new THREE.Vector4(l.z, l.w / 2, l.dash || 0, l.period || 1)) };
      sh.uniforms.uDashOff = { value: fx.dashOff || 0 };
      sh.uniforms.uRect = { value: new THREE.Vector4(rect.x0, rect.z0, rect.x1, rect.z1) };
      sh.uniforms.uLanes = { value: lanes };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>
attribute vec3 road;
attribute vec2 paint;
varying vec3 vRoad;
varying vec2 vPaint;
varying vec3 vWPos;`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>
vRoad = road;
vPaint = paint;
vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
#define NL ${Math.max(1, lines.length)}
uniform vec4 uLine[NL];
uniform float uDashOff;
uniform vec4 uRect;
uniform float uLanes[6];
varying vec3 vRoad;
varying vec2 vPaint;
varying vec3 vWPos;
float rh12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}`)
        .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec2 P = vWPos.xz;
  float camD = distance(cameraPosition, vWPos);
  float n1 = 1.0 - smoothstep(3.0, 14.0, camD);
  float n2 = 1.0 - smoothstep(8.0, 45.0, camD);
  float asph = clamp(vRoad.x + vRoad.y + vRoad.z, 0.0, 1.0);
  // Gesteinskörnung (fein + grob), neue Decke feiner
  float g1 = rh12(floor(P * 48.0));
  float g2 = rh12(floor(P * 13.0) + 17.0);
  float grain = (g1 - 0.5) * 0.24 * n1 * (1.0 - 0.5 * vRoad.z) + (g2 - 0.5) * 0.1 * n2;
  diffuseColor.rgb *= 1.0 + asph * grain;
  // helle Splittkörner in der alten und gefrästen Decke
  diffuseColor.rgb += vec3(0.05) * step(0.94, g1) * n1 * (vRoad.x + vRoad.y);
  // Reifenspuren in den Fahrstreifen
  float wp = 0.0;
  for (int i = 0; i < 6; i++) {
    float dz = abs(abs(P.y - uLanes[i]) - 0.95);
    wp = max(wp, 1.0 - smoothstep(0.12, 0.42, dz));
  }
  diffuseColor.rgb *= 1.0 - 0.13 * wp * vRoad.x;
  // Fräsrillen in Fahrtrichtung
  float gr = smoothstep(0.25, 0.95, 0.5 + 0.5 * sin(P.y * 104.7 + sin(P.x * 0.9) * 0.6));
  float tooth = smoothstep(0.6, 1.0, 0.5 + 0.5 * sin((P.x + P.y * 0.6) * 42.0));
  diffuseColor.rgb *= 1.0 - vRoad.y * (0.3 * gr + 0.08 * tooth) * n1 - vRoad.y * 0.06 * n2;
  // Fahrbahnmarkierung (weiß) – scharfe Kanten unabhängig vom Gitter
  float aa = 0.008 + camD * 0.0018;
  float wm = 0.0;
  for (int i = 0; i < NL; i++) {
    vec4 L = uLine[i];
    float mm = 1.0 - smoothstep(-aa, aa, abs(P.y - L.x) - L.y);
    if (L.z > 0.0) {
      float t = mod(P.x + uDashOff, L.w);
      mm *= smoothstep(0.0, 2.0 * aa, t) * (1.0 - smoothstep(L.z - 2.0 * aa, L.z, t));
    }
    wm = max(wm, mm);
  }
  wm *= smoothstep(0.05, 0.3, vPaint.x) * (0.86 + 0.14 * g2);
  // gelbe Sprühmarkierung um die Schadstelle
  vec2 rc = (uRect.xy + uRect.zw) * 0.5, rhs = (uRect.zw - uRect.xy) * 0.5;
  vec2 q = abs(P - rc) - rhs;
  float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
  float wob = sin(P.x * 7.3 + P.y * 3.1) * 0.012 + sin(P.y * 11.7 - P.x * 2.3) * 0.008;
  float ym = (1.0 - smoothstep(0.05 - aa, 0.05 + aa + 0.015, abs(sd + 0.07 + wob))) * smoothstep(0.05, 0.3, vPaint.y);
  vec3 paintW = vec3(0.68, 0.68, 0.63) * (0.9 + 0.2 * g1 * n1);
  vec3 paintY = vec3(0.86, 0.47, 0.02) * (0.85 + 0.3 * g1 * n1);
  diffuseColor.rgb = mix(diffuseColor.rgb, paintW, wm * 0.96);
  diffuseColor.rgb = mix(diffuseColor.rgb, paintY, ym * 0.9);
}`);
    };
  }

  // Detailstärke für den Shader: Krümel auf loser Erde und frisch gegrabenem Boden, Kiesel auf Kies und im Flussbett
  _looseAttr(k, out, o) {
    const fl = this.fill[k];
    let w = 0, peb = 0;
    const depth = this.h0[k] - (this.h[k] - fl);
    const paved = this.pave && this.pave0[k] > 0 && depth < this.pave0[k] + 0.4;
    if (!paved) {
      const surf = this.surf[k];
      if (depth > 0.04) w = 0.6; // Grubenwand, Sohle: aufgerissener Boden
      else if (surf === SURF.BED) { w = 0.75; peb = 1; }
      else if (surf === SURF.SAND) { w = 0.3; peb = 1; }
      else if (surf === SURF.PATH) { w = 0.45 + this.wear[k] * 0.3; peb = 0.55; }
      else if (surf === MAT.GRAVEL) { w = 0.6; peb = 1; }
      else if (this.wear[k] > 0) w = this.wear[k] * 0.55;
    }
    if (fl > 0.002) {
      const m = this.fillMat[k];
      const t = Math.min(1, fl / 0.04);
      const mw = m === MAT.HOTMIX ? 0 : m === MAT.SOIL ? 1 : m === MAT.GRAVEL ? 1 : m === MAT.MILLINGS ? 0.8 : 0.7;
      const mp = m === MAT.GRAVEL || m === MAT.MILLINGS ? 1 : m === MAT.RUBBLE || m === MAT.CONCRETE ? 0.45 : m === MAT.ASPHALT ? 0.3 : 0;
      w = lerp(w, mw * (1 - 0.55 * (this.dens[k] / 255)), t); // verdichtet: glatter, weniger Krümel
      peb = lerp(peb, mp, t);
    }
    out[o] = w;
    out[o + 1] = peb;
    out[o + 2] = this._natural(k) ? 1 + this._rockAt(k) : 0;
  }

  // unberührter gewachsener Boden (auch keine gegrabene Stelle direkt daneben)
  _natural(k) {
    if (this.fill[k] > 0.002 || this.h0[k] - this.h[k] > 0.04) return false;
    if (this.pave && this.pave0[k] > 0) return false;
    const V = this.V, i = k % V, j = (k / V) | 0;
    for (const q of [i > 0 ? k - 1 : k, i < this.N ? k + 1 : k, j > 0 ? k - V : k, j < this.N ? k + V : k]) {
      if (this.h0[q] - (this.h[q] - this.fill[q]) > 0.04) return false;
    }
    return true;
  }
  // Steigung des gewachsenen Geländes (tan)
  _natSlope(k) {
    const V = this.V, N = this.N, i = k % V, j = (k / V) | 0, h = this.h0;
    const dx = h[j * V + Math.min(N, i + 1)] - h[j * V + Math.max(0, i - 1)];
    const dz = h[Math.min(N, j + 1) * V + i] - h[Math.max(0, j - 1) * V + i];
    return Math.hypot(dx, dz) / (2 * this.cell);
  }
  // Fels tritt zutage: steil und dünne Bodendecke über dem Fels (Berge), sehr steil auch sonst
  _rockAt(k) {
    const rd = this.rockD[k];
    if (rd > 2.6) return 0;
    const s = this._natSlope(k);
    if (s < 0.25) return 0;
    const thin = clamp((1.5 - rd) / 1.15, 0, 1);
    const V = this.V, x = (k % V) * this.cell, z = ((k / V) | 0) * this.cell;
    const n = noise2(x * 0.16 + 7.7, z * 0.16 - 3.1);
    // große Zonen: felsige und grasige Flanken wechseln sich ab
    const zone = noise2(x * 0.035 - 2.2, z * 0.035 + 5.4) * 0.5 + 0.5;
    // Felsbänder an den steilsten Stellen, dazu einzelne Felsköpfe
    const band = smoothstep(0.85, 1.15, s + n * 0.3 + (zone - 0.5) * 0.4);
    const knob = smoothstep(0.45, 0.75, n) * smoothstep(0.35, 0.65, s) * smoothstep(0.45, 0.8, zone);
    const a = (band + knob * 0.85) * thin + smoothstep(1.1, 1.5, s) * 0.6;
    return clamp(a, 0, 1);
  }

  // Darstellung eines Bereichs neu berechnen (Höhe, Normale, Farbe, Detail) und in die Kacheln schreiben
  updateRegion(i0, j0, i1, j1) {
    this._writeRegion(i0, j0, i1, j1);
    this._commit();
  }
  _writeRegion(i0, j0, i1, j1) {
    const { V, h, cell, N } = this;
    i0 = clamp(i0 - 1, 0, N); j0 = clamp(j0 - 1, 0, N);
    i1 = clamp(i1 + 1, 0, N); j1 = clamp(j1 + 1, 0, N);
    const CH = this.CH, nc = this.nc;
    const ci0 = Math.max(0, Math.floor((i0 - 1) / CH)), ci1 = Math.min(nc - 1, Math.floor(i1 / CH));
    const cj0 = Math.max(0, Math.floor((j0 - 1) / CH)), cj1 = Math.min(nc - 1, Math.floor(j1 / CH));
    for (let cj = cj0; cj <= cj1; cj++) {
      for (let ci = ci0; ci <= ci1; ci++) {
        const ch = this.chunks[cj * nc + ci];
        const a0 = Math.max(i0, ch.i0), a1 = Math.min(i1, ch.i0 + ch.w - 1);
        const b0 = Math.max(j0, ch.j0), b1 = Math.min(j1, ch.j0 + ch.h - 1);
        if (a0 > a1 || b0 > b1) continue;
        const pos = ch.aPos.array, nor = ch.aNor.array, colr = ch.aCol.array, loo = ch.aLoose.array;
        const rd = ch.aRoad ? ch.aRoad.array : null, pt = ch.aPaint ? ch.aPaint.array : null;
        for (let j = b0; j <= b1; j++) {
          for (let i = a0; i <= a1; i++) {
            const k = j * V + i, q = (j - ch.j0) * ch.w + (i - ch.i0);
            pos[q * 3 + 1] = h[k];
            const hl = h[j * V + Math.max(0, i - 1)], hr = h[j * V + Math.min(N, i + 1)];
            const hd = h[Math.max(0, j - 1) * V + i], hu = h[Math.min(N, j + 1) * V + i];
            const nx = hl - hr, ny = 2 * cell, nz = hd - hu;
            const l = Math.sqrt(nx * nx + ny * ny + nz * nz);
            nor[q * 3] = nx / l; nor[q * 3 + 1] = ny / l; nor[q * 3 + 2] = nz / l;
            this._color(k, colr, q * 3);
            this._looseAttr(k, loo, q * 3);
            if (rd) this._roadAttr(k, rd, pt, q);
          }
        }
        const r0 = b0 - ch.j0, r1 = b1 - ch.j0;
        if (r0 < ch.r0) ch.r0 = r0;
        if (r1 > ch.r1) ch.r1 = r1;
      }
    }
  }
  _commit() {
    for (const ch of this.chunks) {
      if (ch.r1 < 0) continue;
      const off = ch.r0 * ch.w, cnt = (ch.r1 - ch.r0 + 1) * ch.w;
      for (const a of [ch.aPos, ch.aNor, ch.aCol, ch.aLoose, ch.aRoad, ch.aPaint]) {
        if (!a) continue;
        a.updateRange.offset = off * a.itemSize;
        a.updateRange.count = cnt * a.itemSize;
        a.needsUpdate = true;
      }
      ch.r0 = 1e9;
      ch.r1 = -1;
    }
  }

  flush() {
    if (!this.dirty.length) return;
    const list = this.dirty;
    this.dirty = [];
    for (const d of list) this._writeRegion(d[0], d[1], d[2], d[3]);
    this._commit();
  }

  setZoneRect(x0, z0, x1, z1) {
    const i0 = Math.floor(this.gx(x0)), i1 = Math.ceil(this.gx(x1));
    const j0 = Math.floor(this.gx(z0)), j1 = Math.ceil(this.gx(z1));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) this.zone[j * this.V + i] = 1;
    this.zoneBox = [i0, j0, i1, j1];
  }

  // Speichern / Laden (Differenz zur Ausgangslage)
  serialize() {
    const n = this.V * this.V, G = this.gen;
    const b8 = (a) => packBytes(new Uint8Array(a.buffer));
    const dh = new Int16Array(n), dh0 = new Int16Array(n), fl = new Int16Array(n), fm = new Uint8Array(n), wr = new Uint8Array(n), sf = new Uint8Array(n);
    for (let k = 0; k < n; k++) {
      dh[k] = Math.round((this.h[k] - this.h0[k]) * 1000);
      dh0[k] = Math.round((this.h0[k] - G.h0[k]) * 1000);
      fl[k] = Math.round((this.fill[k] - G.fill[k]) * 1000);
      fm[k] = this.fillMat[k] ^ G.fm[k];
      wr[k] = Math.round(this.wear[k] * 255);
      sf[k] = this.surf[k] ^ G.sf[k];
    }
    const out = { z: 1, n, dh: b8(dh), h0: b8(dh0), fl: b8(fl), fm: b8(fm), wr: b8(wr), sf: b8(sf), dn: b8(this.dens), disp: this.disposed, mv: this.moved };
    if (this.pave) {
      const pv = new Uint16Array(n), ck = new Uint8Array(n), cp = new Uint8Array(n);
      for (let k = 0; k < n; k++) {
        pv[k] = Math.round(this.pave[k] * 10000);
        ck[k] = Math.round(Math.min(1, this.crack[k]) * 255);
        cp[k] = Math.round(this.comp[k] * 255);
      }
      out.pv = b8(pv); out.ck = b8(ck); out.cp = b8(cp);
      out.ml = b8(this.milled); out.fr = b8(this.fresh); out.mk = b8(this.mark);
      out.pa = this.pavedArea;
    }
    return out;
  }
  deserialize(d) {
    const n = this.V * this.V;
    if (!d) return false;
    if (d.z) return this._deserializePacked(d, n);
    const fromB64 = (s, T) => {
      const bin = atob(s);
      const u8 = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
      return new T(u8.buffer);
    };
    const h0 = fromB64(d.h0, Int16Array), dh = fromB64(d.dh, Int16Array), fl = fromB64(d.fl, Uint16Array);
    const fm = fromB64(d.fm, Uint8Array), wr = fromB64(d.wr, Uint8Array), sf = fromB64(d.sf, Uint8Array);
    if (h0.length !== n) return false;
    for (let k = 0; k < n; k++) {
      this.h0[k] = h0[k] / 1000;
      this.h[k] = this.h0[k] + dh[k] / 1000;
      this.fill[k] = fl[k] / 1000;
      this.fillMat[k] = fm[k];
      this.wear[k] = wr[k] / 255;
      this.surf[k] = sf[k];
    }
    if (d.dn) this.dens.set(get(d.dn, Uint8Array));
    else this.dens.fill(0);
    if (d.disp) Object.assign(this.disposed, d.disp);
    this.moved = d.mv || 0;
    if (this.pave && d.pv) {
      const pv = fromB64(d.pv, Uint16Array), ck = fromB64(d.ck, Uint8Array), cp = fromB64(d.cp, Uint8Array);
      const ml = fromB64(d.ml, Uint8Array), fr = fromB64(d.fr, Uint8Array), mk = fromB64(d.mk, Uint8Array);
      for (let k = 0; k < n; k++) {
        this.pave[k] = pv[k] / 10000; this.crack[k] = ck[k] / 255; this.comp[k] = cp[k] / 255;
        this.milled[k] = ml[k]; this.fresh[k] = fr[k]; this.mark[k] = mk[k];
      }
      this.pavedArea = d.pa || 0;
    }
    this.stress.fill(0);
    this.cand.clear();
    this.relaxBoxes = [];
    this.dirty = [];
    this.updateRegion(0, 0, this.N, this.N);
    return true;
  }

  _deserializePacked(d, n) {
    if (d.n !== n) return false;
    const G = this.gen;
    const get = (s, T) => new T(unpackBytes(s, n * T.BYTES_PER_ELEMENT).buffer);
    const dh = get(d.dh, Int16Array), dh0 = get(d.h0, Int16Array), fl = get(d.fl, Int16Array);
    const fm = get(d.fm, Uint8Array), wr = get(d.wr, Uint8Array), sf = get(d.sf, Uint8Array);
    for (let k = 0; k < n; k++) {
      this.h0[k] = G.h0[k] + dh0[k] / 1000;
      this.h[k] = this.h0[k] + dh[k] / 1000;
      this.fill[k] = Math.max(0, G.fill[k] + fl[k] / 1000);
      this.fillMat[k] = fm[k] ^ G.fm[k];
      this.wear[k] = wr[k] / 255;
      this.surf[k] = sf[k] ^ G.sf[k];
    }
    if (d.disp) Object.assign(this.disposed, d.disp);
    this.moved = d.mv || 0;
    if (this.pave && d.pv) {
      const pv = get(d.pv, Uint16Array), ck = get(d.ck, Uint8Array), cp = get(d.cp, Uint8Array);
      const ml = get(d.ml, Uint8Array), fr = get(d.fr, Uint8Array), mk = get(d.mk, Uint8Array);
      for (let k = 0; k < n; k++) {
        this.pave[k] = pv[k] / 10000; this.crack[k] = ck[k] / 255; this.comp[k] = cp[k] / 255;
        this.milled[k] = ml[k]; this.fresh[k] = fr[k]; this.mark[k] = mk[k];
      }
      this.pavedArea = d.pa || 0;
    }
    this.stress.fill(0);
    this.cand.clear();
    this.relaxBoxes = [];
    this.dirty = [];
    this.updateRegion(0, 0, this.N, this.N);
    return true;
  }
}
