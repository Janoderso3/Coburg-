// Linienbus IVECO Crossway LE 12 m, Facelift (2. Generation) – nach Fotos nachgebaut:
// schwarzes Glasband vorn mit großer Scheibe, keilförmige LED-Scheinwerfer, weißes Frontteil mit
// IVECO-Schriftzug, Fensterlinie mit Keil unter dem Fahrerfenster, Kühlergitter hinten rechts,
// C-förmige Rückleuchten, Motorklappe. Low-Entry, Türen vorne und Mitte (rechts), Heckmotor Cursor 9.
// Koordinaten: z nach vorn, +x = links (Fahrerseite), Ursprung Mitte Bus auf Fahrbahnhöhe.
import { clamp, approach, smoothstep, col } from './util.js';
import { MATS, PartBuilder, makeWheel, mergeGeometries } from './models.js';
import { Vehicle } from './vehicles.js';

const LEN = 12.06, ZF = LEN / 2, ZR = -LEN / 2, HW = 1.275;
const AXF = ZF - 2.73, AXR = AXF - 6.03; // Überhang vorn 2,73 m, Radstand 6,03 m, Überhang hinten 3,30 m
const WR = 0.478; // 275/70 R22.5
const SKIRT = 0.3, SILL = 1.48, WT = 2.76, FRIT = 2.95, ROOF = 3.08, RR = 0.15;
const ZSF = ZF - 0.36, ZSR = ZR + 0.36; // gerade Seitenwand endet hier, davor/dahinter die gerundeten Schalen
const FLOOR = 0.34, FLOOR_R = 0.8; // Niederflur vorne, Podest hinten
const DOORS = [{ z0: -0.55, z1: 0.65 }, { z0: 4.43, z1: ZSF - 0.015 }]; // Mitte, vorn (rechte Seite)
const ARCHES = [AXR, AXF], ARCH_R = 0.6;
const GEARS = [3.36, 1.91, 1.42, 1.0, 0.72, 0.62], AXLE = 5.4, REV = 4.0;
const IDLE = 600, RMAX = 2200;

let M = null;
function mats() {
  if (M) return M;
  const DS = THREE.DoubleSide;
  const std = (hex, r, m, o = {}) => new THREE.MeshStandardMaterial({ color: col(hex), roughness: r, metalness: m, ...o });
  M = {
    body: std(0xf4f5f2, 0.3, 0.1, { side: DS }),
    gloss: std(0x08090b, 0.14, 0.55, { side: DS }), // schwarze Glas-/Lackflächen
    trim: std(0x1d1f22, 0.65, 0.15, { side: DS }),
    seam: std(0x8e949a, 0.6, 0.1),
    liner: std(0x111214, 0.95, 0, { side: DS }),
    glass: new THREE.MeshStandardMaterial({ color: col(0x0f161b), roughness: 0.05, metalness: 0.7, transparent: true, opacity: 0.62, side: DS, depthWrite: false }),
    wind: new THREE.MeshStandardMaterial({ color: col(0x1b2328), roughness: 0.04, metalness: 0.55, transparent: true, opacity: 0.3, side: DS, depthWrite: false }),
    lens: std(0xcdd4da, 0.08, 0.9),
    logo: std(0x868c93, 0.28, 0.65),
    pict: std(0x1f63b8, 0.45, 0.1),
    tailLens: std(0x5c0808, 0.18, 0.4),
    seat: std(0x2c3a58, 0.95, 0, { emissive: col(0x0b1020) }),
    seatShell: std(0x3b3e44, 0.7, 0.1),
    floor: std(0x55595d, 0.9, 0),
    wall: std(0xc6c9cc, 0.8, 0, { emissive: col(0x2a2c2e) }),
    ceil: std(0xe2e4e5, 0.85, 0, { emissive: col(0x6a6c6e) }),
    pole: std(0xe8b416, 0.4, 0.3),
    dash: std(0x41454b, 0.75, 0.05),
    dashDark: std(0x232529, 0.7, 0.1),
    led: new THREE.MeshBasicMaterial({ color: col(0xfff6e6) }),
    drl: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: col(0xeaf4ff), emissiveIntensity: 1.4, roughness: 0.2 }),
    brake: new THREE.MeshStandardMaterial({ color: col(0x5a0505), emissive: col(0xff1a10), emissiveIntensity: 0.35, roughness: 0.3 }),
  };
  return M;
}

// IVECO-Schriftzug als extrudierte Buchstaben (Höhe 1, linksbündig)
function letter(ch) {
  const poly = (pts) => {
    const s = new THREE.Shape();
    s.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
    s.closePath();
    return s;
  };
  if (ch === 'I') return { s: [poly([[0, 0], [0.19, 0], [0.19, 1], [0, 1]])], adv: 0.19 };
  if (ch === 'V') return { s: [poly([[0, 1], [0.21, 1], [0.42, 0.24], [0.63, 1], [0.84, 1], [0.53, 0], [0.31, 0]])], adv: 0.84 };
  if (ch === 'E') return { s: [poly([[0, 0], [0.64, 0], [0.64, 0.17], [0.2, 0.17], [0.2, 0.42], [0.58, 0.42], [0.58, 0.58], [0.2, 0.58], [0.2, 0.83], [0.64, 0.83], [0.64, 1], [0, 1]])], adv: 0.64 };
  if (ch === 'C') {
    const s = new THREE.Shape(), a0 = 0.62, a1 = Math.PI * 2 - 0.62;
    s.absarc(0.5, 0.5, 0.5, a0, a1, false);
    s.absarc(0.5, 0.5, 0.32, a1, a0, true);
    s.closePath();
    return { s: [s], adv: 0.92 };
  }
  const s = new THREE.Shape();
  s.absarc(0.5, 0.5, 0.5, 0, Math.PI * 2, false);
  const h = new THREE.Path();
  h.absarc(0.5, 0.5, 0.32, 0, Math.PI * 2, true);
  s.holes.push(h);
  return { s: [s], adv: 1.0 };
}
function lettering(text, height, depth, sx = 1) {
  const list = [];
  let x = 0;
  for (const ch of text) {
    const L = letter(ch);
    const g = new THREE.ExtrudeGeometry(L.s, { depth: depth / height, bevelEnabled: false, curveSegments: 14 });
    g.translate(x, 0, 0);
    list.push(g);
    x += L.adv + 0.14;
  }
  x -= 0.14;
  const g = mergeGeometries(list);
  g.translate(-x / 2, -0.5, 0);
  g.scale(height * sx, height, height);
  return g;
}

// LED-Zielanzeige (Punktmatrix) als Textur
function destTexture(line, text, w = 512) {
  const c = document.createElement('canvas');
  c.width = w; c.height = 64;
  const g = c.getContext('2d');
  g.fillStyle = '#050505';
  g.fillRect(0, 0, w, 64);
  g.fillStyle = '#ffb21a';
  g.font = 'bold 46px Arial, Helvetica, sans-serif';
  g.textBaseline = 'middle';
  g.textAlign = 'left';
  g.fillText(line, 16, 34);
  if (text) {
    g.textAlign = 'center';
    g.fillText(text, w * 0.56, 34);
  }
  g.fillStyle = 'rgba(5,5,5,0.78)';
  for (let y = 0; y < 64; y += 4) g.fillRect(0, y, w, 1.4);
  for (let x = 0; x < w; x += 4) g.fillRect(x, 0, 1.4, 64);
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 4;
  return t;
}
// Kennzeichen
function plateTexture() {
  const c = document.createElement('canvas');
  c.width = 260; c.height = 56;
  const g = c.getContext('2d');
  g.fillStyle = '#f6f6f2';
  g.fillRect(0, 0, 260, 56);
  g.strokeStyle = '#111';
  g.lineWidth = 3;
  g.strokeRect(2, 2, 256, 52);
  g.fillStyle = '#1e48a8';
  g.fillRect(4, 4, 24, 48);
  g.fillStyle = '#fff';
  g.font = 'bold 13px Arial, sans-serif';
  g.textAlign = 'center';
  g.fillText('D', 16, 46);
  g.fillStyle = '#111';
  g.font = 'bold 38px Arial, Helvetica, sans-serif';
  g.textBaseline = 'middle';
  g.fillText('CO IV 925', 146, 30);
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 4;
  return t;
}

// ---------- Gerundete Stirnfläche (Front oder Heck) als Parameterfläche ----------
// u in [-3, 3]: |u|<=1 leicht gewölbte Stirn, 1..2 Eckradius, 2..3 kurzes gerades Stück der Seitenwand.
// Höhe y frei; Rücksprung dz(y) (Scheibenneigung, Dachrundung) und Eckradius r(y) aus Tabellen.
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _du = new THREE.Vector3(), _dy = new THREE.Vector3(), _q = new THREE.Vector3(), _c = new THREE.Vector3();
function tab(t, y) {
  if (y <= t[0][0]) return t[0][1];
  for (let i = 1; i < t.length; i++) {
    if (y <= t[i][0]) {
      const [y0, v0] = t[i - 1], [y1, v1] = t[i];
      return v0 + ((v1 - v0) * (y - y0)) / (y1 - y0);
    }
  }
  return t[t.length - 1][1];
}
class Shell {
  constructor(dir, dzTab, rTab, bulge) {
    this.dir = dir;
    this.zs = dir > 0 ? ZSF : ZSR;
    this.Rm = Math.abs((dir > 0 ? ZF : ZR) - this.zs);
    this.dzTab = dzTab;
    this.rTab = rTab;
    this.bulge = bulge;
  }
  hw(y) {
    const yc = ROOF - RR;
    return y <= yc ? HW : HW - RR + Math.sqrt(Math.max(0, RR * RR - (y - yc) * (y - yc)));
  }
  dims(y) {
    const hw = this.hw(y);
    const wf = this.Rm + tab(this.dzTab, y);
    const B = Math.min(this.bulge, wf * 0.4);
    const r = Math.max(0.004, Math.min(tab(this.rTab, y), wf - B - 0.002));
    return { hw, wf, B, r, a: hw - r };
  }
  raw(u, y, out) {
    const { hw, wf, B, r, a } = this.dims(y);
    const s = u < 0 ? -1 : 1, au = Math.min(3, Math.abs(u));
    let x, w;
    if (au <= 1) { x = au * a; w = wf - B * au * au; }
    else if (au <= 2) { const t = ((au - 1) * Math.PI) / 2; x = a + r * Math.sin(t); w = wf - B - r + r * Math.cos(t); }
    else { x = hw; w = (wf - B - r) * (3 - au); }
    return out.set(s * x, y, this.zs + this.dir * w);
  }
  normal(u, y, out) {
    const e = 0.003;
    this.raw(u + e, y, _a); this.raw(u - e, y, _b); _du.subVectors(_a, _b);
    this.raw(u, y + e, _a); this.raw(u, y - e, _b); _dy.subVectors(_a, _b);
    out.crossVectors(_du, _dy).normalize();
    this.raw(u, y, _c);
    if (out.x * _c.x * 0.5 + out.z * this.dir < 0) out.negate();
    return out;
  }
  point(u, y, off, out) {
    this.raw(u, y, out);
    if (off) { this.normal(u, y, _q); this.raw(u, y, out).addScaledVector(_q, off); }
    return out;
  }
  // u-Wert zu einer Querposition x auf der Stirnfläche
  uAt(x, y) {
    const { a } = this.dims(y);
    return clamp(x / a, -1, 1);
  }
  // Flächenstück: Grenzen als Zahl oder Funktion (y-Grenzen von u ODER u-Grenzen von y)
  grid(o) {
    const P = [], UV = [];
    const v = (f, t) => (typeof f === 'function' ? f(t) : f);
    const fnU = typeof o.u0 === 'function' || typeof o.u1 === 'function';
    const nu = o.nu || 8, ny = o.ny || 2, off = o.off || 0;
    const p = new THREE.Vector3();
    for (let i = 0; i <= nu; i++) {
      for (let j = 0; j <= ny; j++) {
        let u, y;
        if (fnU) {
          y = o.y0 + ((o.y1 - o.y0) * j) / ny;
          const a = v(o.u0, y), b = v(o.u1, y);
          u = a + ((b - a) * i) / nu;
        } else {
          u = o.u0 + ((o.u1 - o.u0) * i) / nu;
          const a = v(o.y0, u), b = v(o.y1, u);
          y = a + ((b - a) * j) / ny;
        }
        this.point(u, y, off, p);
        P.push(p.x, p.y, p.z);
        UV.push(this.dir > 0 ? i / nu : 1 - i / nu, j / ny);
      }
    }
    const idx = [], N = ny + 1;
    for (let i = 0; i < nu; i++) {
      for (let j = 0; j < ny; j++) {
        const a = i * N + j, b = a + N;
        // Vorderseite nach außen (Heck: Laufrichtung von u gespiegelt)
        if (this.dir > 0) idx.push(a, b, a + 1, b, b + 1, a + 1);
        else idx.push(a, a + 1, b, b, a + 1, b + 1);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }
  // Deckel (oben am Dach oder unten am Stoßfänger)
  cap(y, nu = 40) {
    const P = [], idx = [];
    const p = new THREE.Vector3();
    P.push(0, y, this.zs - this.dir * 0.05);
    for (let i = 0; i <= nu; i++) {
      this.raw(-3 + (6 * i) / nu, y, p);
      P.push(p.x, p.y, p.z);
      if (i > 0) idx.push(0, i, i + 1);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  }
}

export class CityBus extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, {
      name: 'Linienbus IVECO Crossway LE 12 m', short: 'Bus', kind: 'wheeled', x, z, yaw,
      hl: 3.0, hw: 1.0, colHL: 6.05, colHW: 1.3, colOff: 0, maxSpeed: 22, revSpeed: 3, mass: 12.5, height: 3.3,
      exhaust: new THREE.Vector3(-0.95, 0.32, -5.7),
      audio: { idle: IDLE, max: RMAX, cyl: 6, vol: 1.15, deep: 1, turbo: 1.6, sample: 'cursor9' },
    });
    this.wheelbase = 6.03;
    this.accel = 1.35;
    this.steerRate = 1.15;
    this.gear = 0;
    this.shiftT = 0;
    this.engRpm = IDLE;
    this.doorT = 0;
    this.doorsOpen = false;
    this.parked = true;
    this.dashT = 0;
    this.build();
  }

  build() {
    const m = mats();
    const pb = new PartBuilder();
    const B = m.body, G = m.gloss, T = m.trim;
    this.brakeMat = m.brake.clone();
    const BR = this.brakeMat;
    const ch = (this.chassis = new THREE.Group());
    this.root.add(ch);
    const p = new THREE.Vector3(), n = new THREE.Vector3();

    // =====================================================================
    // FRONT: gerundete Schale mit Farbzonen wie beim Original
    // =====================================================================
    const FS = new Shell(1,
      [[0.27, -0.06], [0.31, -0.015], [0.38, 0], [0.85, 0], [0.95, -0.006], [1.24, -0.03], [2.3, -0.085], [2.82, -0.11], [2.92, -0.14], [2.99, -0.18], [3.04, -0.23], [3.08, -0.33]],
      [[0.27, 0.2], [0.6, 0.24], [2.9, 0.21], [3.08, 0.1]], 0.05);
    const blackBot = (u) => 0.9 + 0.1 * Math.min(1, Math.abs(u)) ** 2; // Unterkante schwarzes Band, in der Mitte tiefer
    const S = (o) => FS.grid(o);
    pb.add(S({ u0: -3, u1: 3, nu: 64, y0: 0.27, y1: blackBot, ny: 10 }), B); // weißes Frontteil
    pb.add(S({ u0: -3, u1: 3, nu: 64, y0: blackBot, y1: 1.24, ny: 3 }), G); // schwarzes Band unter der Scheibe
    pb.add(S({ u0: -2.55, u1: 2.55, nu: 48, y0: 1.24, y1: 2.3, ny: 6 }), m.wind); // Panorama-Frontscheibe
    for (const s of [-1, 1]) pb.add(S({ u0: s < 0 ? -3 : 2.55, u1: s < 0 ? -2.55 : 3, nu: 3, y0: 1.24, y1: 2.92, ny: 8 }), G); // A-Säulen
    pb.add(S({ u0: -2.55, u1: 2.55, nu: 48, y0: 2.3, y1: 2.92, ny: 4 }), G); // Siebdruck oben mit Zielanzeige
    pb.add(S({ u0: -3, u1: 3, nu: 64, y0: 2.92, y1: 3.08, ny: 6 }), B); // Dachkappe
    pb.add(FS.cap(3.08), B);
    pb.add(FS.cap(0.27), T);
    // Scheinwerfer: Keilform an den Ecken, LED-Tagfahrlicht als Kontur oben, außen nach unten gezogen
    const hlTop = (u) => 0.53 + 0.19 * smoothstep(0.6, 1.45, Math.abs(u));
    const hlBot = (u) => 0.47 - 0.07 * smoothstep(0.6, 1.3, Math.abs(u));
    for (const s of [-1, 1]) {
      const R = (a, b) => (s > 0 ? { u0: a, u1: b } : { u0: -b, u1: -a });
      pb.add(S({ ...R(0.6, 1.8), nu: 26, y0: hlBot, y1: hlTop, ny: 3, off: 0.006 }), G);
      pb.add(S({ ...R(0.78, 1.5), nu: 16, y0: (u) => hlBot(u) + 0.03, y1: (u) => hlTop(u) - 0.045, ny: 2, off: 0.009 }), m.lens);
      pb.add(S({ ...R(0.64, 1.62), nu: 22, y0: (u) => hlTop(u) - 0.032, y1: (u) => hlTop(u) - 0.012, ny: 1, off: 0.012 }), m.drl);
      pb.add(S({ ...R(1.56, 1.63), nu: 2, y0: 0.43, y1: 0.7, ny: 2, off: 0.012 }), m.drl);
      pb.add(S({ ...R(1.67, 1.77), nu: 3, y0: 0.42, y1: 0.62, ny: 2, off: 0.009 }), MATS.beacon);
      // zwei Projektionsmodule in schwarzen Ringen
      for (const uu of [1.02, 1.3]) {
        FS.point(s * uu, 0.53, 0.012, p);
        FS.normal(s * uu, 0.53, n);
        const g = new THREE.CylinderGeometry(0.03, 0.03, 0.02, 16);
        g.rotateX(Math.PI / 2);
        const mtx = new THREE.Matrix4().lookAt(new THREE.Vector3(0, 0, 0), n, new THREE.Vector3(0, 1, 0));
        mtx.setPosition(p);
        pb.addM(g, MATS.light, mtx);
        const ring = new THREE.TorusGeometry(0.036, 0.009, 6, 18);
        pb.addM(ring, T, mtx.clone());
      }
      // Fuge Stoßfänger unter dem Scheinwerfer
      pb.add(S({ ...R(0.62, 2.4), nu: 20, y0: 0.398, y1: 0.405, ny: 1, off: 0.004 }), m.seam);
    }
    pb.add(S({ u0: -0.62, u1: 0.62, nu: 16, y0: 0.445, y1: 0.505, ny: 1, off: 0.005 }), G); // schmale Lufteinlass-Fuge
    // Kennzeichen, Schriftzug, Piktogramme
    FS.point(0, 0.345, 0.012, p);
    const plateMat = new THREE.MeshStandardMaterial({ map: plateTexture(), roughness: 0.5 });
    pb.box(plateMat, 0.52, 0.11, 0.012, 0, 0.345, p.z);
    pb.box(T, 0.54, 0.125, 0.012, 0, 0.345, p.z - 0.006);
    FS.point(0, 0.67, 0, p);
    pb.add(lettering('IVECO', 0.115, 0.012, 1.48), m.logo, 0, 0.67, p.z - 0.003);
    for (const [i, x] of [-0.61, -0.525, -0.44].entries()) {
      const u = FS.uAt(x, 0.672);
      FS.point(u, 0.672, 0.004, p);
      pb.cyl(m.pict, 0.034, 0.034, 0.008, 16, p.x, p.y, p.z, Math.PI / 2, 0, 0);
      pb.cyl(MATS.light, 0.012 + i * 0.002, 0.012, 0.01, 8, p.x, p.y + 0.004, p.z + 0.002, Math.PI / 2, 0, 0);
    }
    // Scheibenwischer (in Parkstellung unten auf der Scheibe)
    for (const [x0, x1] of [[-0.95, 0.05], [0.12, 0.98]]) {
      FS.point(FS.uAt((x0 + x1) / 2, 1.3), 1.3, 0.025, p);
      pb.box(T, x1 - x0, 0.022, 0.018, (x0 + x1) / 2, 1.3, p.z, 0, 0, 0.04);
      pb.box(T, 0.28, 0.035, 0.03, x0 + 0.14, 1.27, p.z - 0.01, 0, 0, 0.18);
    }
    // Rammbock-Spiegel an gebogenen Armen vom Dach
    for (const sx of [-1, 1]) {
      pb.tube(G, 0.028, [[sx * 1.16, 3.0, ZF - 0.32], [sx * 1.36, 2.98, ZF - 0.12], [sx * 1.46, 2.9, ZF + 0.14], [sx * 1.48, 2.72, ZF + 0.3]], 8);
      pb.rbox(G, 0.1, 0.44, 0.26, 0.05, sx * 1.48, 2.45, ZF + 0.32);
      pb.box(m.glass, 0.02, 0.38, 0.21, sx * 1.48, 2.45, ZF + 0.19);
      pb.rbox(G, 0.09, 0.2, 0.22, 0.04, sx * 1.47, 2.12, ZF + 0.31);
    }

    // =====================================================================
    // HECK: Schale mit großer Heckscheibe, Motorklappe, C-Rückleuchten
    // =====================================================================
    const RS = new Shell(-1,
      [[0.27, -0.05], [0.31, -0.012], [0.38, 0], [1.85, 0], [1.95, -0.01], [2.75, -0.05], [2.88, -0.09], [2.97, -0.14], [3.03, -0.2], [3.08, -0.33]],
      [[0.27, 0.24], [2.8, 0.26], [3.08, 0.1]], 0.035);
    const H = (o) => RS.grid(o);
    const wBot = (u) => 2.02 + 0.22 * smoothstep(0.5, 1.0, Math.abs(u)); // Heckscheibe mit runden unteren Ecken
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: 0.27, y1: 1.95, ny: 12 }), B);
    for (const s of [-1, 1]) pb.add(H({ u0: s < 0 ? -3 : 1, u1: s < 0 ? -1 : 3, nu: 16, y0: 1.95, y1: 2.82, ny: 5 }), G);
    pb.add(H({ u0: -1, u1: 1, nu: 24, y0: 1.95, y1: wBot, ny: 2 }), G);
    pb.add(H({ u0: -1, u1: 1, nu: 24, y0: wBot, y1: 2.74, ny: 4 }), m.glass);
    pb.add(H({ u0: -1, u1: 1, nu: 24, y0: 2.74, y1: 2.82, ny: 1 }), G);
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: 2.82, y1: 3.08, ny: 6 }), B);
    pb.add(RS.cap(3.08), B);
    pb.add(RS.cap(0.27), T);
    // Motorklappe mit schwarzer Fuge
    const ux = (x) => RS.uAt(x, 1.3);
    pb.add(H({ u0: ux(-0.42), u1: ux(0.66), nu: 12, y0: 0.84, y1: 1.8, ny: 3, off: 0.004 }), G);
    pb.add(H({ u0: ux(-0.385), u1: ux(0.625), nu: 12, y0: 0.875, y1: 1.765, ny: 3, off: 0.007 }), B);
    // Stoßfänger: Fugen oben und zu den Eckteilen
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: 0.79, y1: 0.8, ny: 1, off: 0.003 }), m.seam);
    for (const s of [-1, 1]) {
      const f = (y) => 1.0 + (0.18 * (0.79 - y)) / 0.52;
      pb.add(H({ u0: s > 0 ? f : (y) => -f(y) - 0.014, u1: s > 0 ? (y) => f(y) + 0.014 : (y) => -f(y), nu: 1, y0: 0.28, y1: 0.79, ny: 4, off: 0.003 }), m.seam);
      // Rückleuchten: schmal oben, unten breiter (C-Form), mit LED-Lichtleiter
      const uIn = (y) => 1.22 - 0.44 * smoothstep(1.4, 0.6, y);
      const RU = (fa, fb) => (s > 0 ? { u0: fa, u1: fb } : { u0: (y) => -fb(y), u1: (y) => -fa(y) });
      pb.add(H({ ...RU(uIn, () => 1.62), nu: 12, y0: 0.56, y1: 1.42, ny: 10, off: 0.006 }), m.tailLens);
      pb.add(H({ ...RU((y) => uIn(y) + 0.05, (y) => uIn(y) + 0.085), nu: 1, y0: 0.6, y1: 1.4, ny: 10, off: 0.009 }), BR);
      pb.add(H({ ...RU((y) => uIn(y) + 0.16, () => 1.55), nu: 3, y0: 0.62, y1: 0.7, ny: 1, off: 0.009 }), MATS.beacon);
      pb.add(H({ ...RU((y) => uIn(y) + 0.16, () => 1.55), nu: 3, y0: 0.74, y1: 0.8, ny: 1, off: 0.009 }), MATS.light);
      // Begrenzungs-/Bremsleuchten oben an den Ecken
      pb.add(H({ u0: s > 0 ? 0.72 : -0.94, u1: s > 0 ? 0.94 : -0.72, nu: 4, y0: 2.9, y1: 2.955, ny: 1, off: 0.006 }), BR);
    }
    RS.point(0, 1.89, 0, p);
    pb.add(lettering('IVECO', 0.058, 0.01, 1.48), m.logo, 0, 1.89, p.z + 0.003, 0, Math.PI, 0);
    RS.point(RS.uAt(0.17, 0.71), 0.71, 0.012, p);
    pb.box(plateMat, 0.52, 0.11, 0.012, 0.17, 0.71, p.z, 0, Math.PI, 0);
    pb.box(T, 0.54, 0.125, 0.012, 0.17, 0.71, p.z + 0.006);
    // Linienanzeige hinter der Heckscheibe
    pb.box(T, 0.5, 0.3, 0.06, -0.33, 2.58, ZR + 0.14);

    // =====================================================================
    // SEITENWÄNDE
    // =====================================================================
    const archPts = (c, dirz) => {
      const out = [];
      for (let i = 0; i <= 14; i++) {
        const t = dirz > 0 ? Math.PI - (Math.PI * i) / 14 : (Math.PI * i) / 14;
        out.push([c + ARCH_R * Math.cos(t), WR + ARCH_R * Math.sin(t)]);
      }
      return out;
    };
    // Unterkante einer Wandfläche von za nach zb mit Radausschnitten
    const bottom = (za, zb) => {
      const pts = [[za, SKIRT]];
      for (const c of ARCHES) {
        if (c - ARCH_R > za && c + ARCH_R < zb) {
          pts.push([c - ARCH_R, SKIRT], ...archPts(c, 1), [c + ARCH_R, SKIRT]);
        }
      }
      pts.push([zb, SKIRT]);
      return pts;
    };
    const ZK0 = 4.85, ZK1 = 3.5; // Keil unter dem Fahrerfenster
    for (const side of ['L', 'R']) {
      const sx = side === 'L' ? 1 : -1;
      const X0 = sx > 0 ? HW - 0.04 : -HW;
      if (side === 'L') {
        pb.profileX(B, [...bottom(ZSR, ZSF), [ZSF, 1.0], [ZK0, 1.0], [ZK1, SILL], [ZSR, SILL]], 0.04, X0);
        pb.profileX(G, [[ZSF, 1.0], [ZK0, 1.0], [ZK1, SILL], [ZSF, SILL]], 0.025, HW - 0.045);
      } else {
        const segs = [[ZSR, DOORS[0].z0], [DOORS[0].z1, DOORS[1].z0]];
        for (const [za, zb] of segs) pb.profileX(B, [...bottom(za, zb), [zb, SILL], [za, SILL]], 0.04, X0);
      }
      // Radlauf-Gummilippe und Radhausschale innen
      for (const c of ARCHES) {
        const pts = [];
        for (let i = 0; i <= 16; i++) {
          const t = (Math.PI * i) / 16;
          pts.push([sx * (HW + 0.004), WR + (ARCH_R + 0.005) * Math.sin(t), c + (ARCH_R + 0.005) * Math.cos(t)]);
        }
        pts.unshift([sx * (HW + 0.004), SKIRT, c + ARCH_R + 0.005]);
        pts.push([sx * (HW + 0.004), SKIRT, c - ARCH_R - 0.005]);
        pb.tube(T, 0.018, pts, 6);
        const xi = c === AXF ? 0.9 : 0.58, ll = HW - xi; // Innenwand: vorn hinter dem Einzelrad, hinten hinter der Zwillingsbereifung
        const liner = new THREE.CylinderGeometry(ARCH_R, ARCH_R, ll, 18, 1, true, 0, Math.PI);
        pb.add(liner, m.liner, sx * (xi + ll / 2), WR, c, 0, 0, Math.PI / 2);
        pb.box(m.liner, 0.03, WR + ARCH_R - SKIRT, 2 * ARCH_R, sx * xi, (SKIRT + WR + ARCH_R) / 2, c);
        for (const e of [-1, 1]) pb.box(m.liner, ll, WR - SKIRT + 0.02, 0.03, sx * (xi + ll / 2), (WR + SKIRT) / 2, c + e * ARCH_R);
      }
      // Fensterband: Scheiben, schwarze Säulen, Gummi unten, Siebdruck oben
      const XG = sx * (HW - 0.008);
      const panes = side === 'L'
        ? [[ZSR + 0.3, -4.6], [-4.6, -3.4], [-3.4, -2.1], [-2.1, -0.85], [-0.85, 0.4], [0.4, 1.75], [1.75, 3.05], [3.05, 4.5]]
        : [[ZSR + 0.3, -4.6], [-4.6, -3.4], [-3.4, -2.1], [-2.1, DOORS[0].z0 - 0.03], [DOORS[0].z1 + 0.03, 1.95], [1.95, 3.2], [3.2, DOORS[1].z0 - 0.03]];
      const tilt = side === 'L' ? [2, 5] : [2, 5];
      panes.forEach(([a, b], i) => {
        pb.box(m.glass, 0.02, WT - SILL - 0.02, b - a - 0.04, XG, (WT + SILL) / 2, (a + b) / 2);
        pb.box(G, 0.03, WT - SILL, 0.08, sx * (HW - 0.012), (WT + SILL) / 2, a);
        pb.box(G, 0.03, WT - SILL, 0.08, sx * (HW - 0.012), (WT + SILL) / 2, b);
        if (tilt.includes(i)) pb.box(G, 0.03, 0.035, b - a, sx * (HW - 0.004), 2.43, (a + b) / 2); // Kippfenster
      });
      // schwarze C-Säule hinten
      pb.box(G, 0.03, WT - SILL, 0.3, sx * (HW - 0.012), (WT + SILL) / 2, ZSR + 0.15);
      // Gummi unter dem Fensterband (nicht an den Türen)
      const sillSegs = side === 'L' ? [[ZSR, ZSF]] : [[ZSR, DOORS[0].z0], [DOORS[0].z1, DOORS[1].z0]];
      for (const [a, b] of sillSegs) pb.box(G, 0.035, 0.035, b - a, sx * (HW - 0.01), SILL + 0.005, (a + b) / 2);
      pb.box(G, 0.03, FRIT - WT, ZSF - ZSR, sx * (HW - 0.012), (FRIT + WT) / 2, (ZSF + ZSR) / 2);
      // Seitenmarkierungsleuchten unten, Seitenblinker hinter der Vorderachse
      const marks = side === 'L' ? [5.2, 2.1, 0.9, -0.6, -1.7, -4.3, -5.4] : [2.1, 1.2, -1.7, -4.3, -5.45];
      for (const zz of marks) pb.box(MATS.beacon, 0.02, 0.045, 0.1, sx * (HW + 0.006), 0.4, zz);
      pb.box(MATS.beacon, 0.02, 0.05, 0.13, sx * (HW + 0.006), 1.05, AXF - 0.95);
      // Klappenfugen der Seitenverkleidung
      const seams = side === 'L' ? [2.62, 1.75, 0.35, -0.93, -1.6, -3.66, -4.45, -4.96] : [2.62, 1.75, -1.6, -1.05];
      for (const zz of seams) pb.box(m.seam, 0.006, SILL - SKIRT - 0.08, 0.01, sx * (HW + 0.002), (SILL + SKIRT) / 2 - 0.02, zz);
    }
    // Fahrerfenster links: tiefer gezogen, mit Schiebefenster
    pb.box(m.wind, 0.02, WT - 1.05, ZSF - 4.5 - 0.04, HW - 0.008, (WT + 1.05) / 2, (ZSF + 4.5) / 2);
    pb.box(G, 0.03, 0.03, 0.55, HW - 0.004, 1.92, 4.5 + 0.275);
    pb.box(G, 0.03, WT - 1.92, 0.03, HW - 0.004, (WT + 1.92) / 2, 5.05);
    // Kühlergitter hinten rechts (Lamellen)
    pb.rbox(T, 2.1, 0.9, 0.03, 0.08, -(HW + 0.004), 0.88, -4.48, 0, Math.PI / 2, 0);
    for (let i = 0; i < 13; i++) pb.rbox(B, 2.02, 0.054, 0.034, 0.024, -(HW + 0.014), 0.48 + i * 0.067, -4.48, 0, Math.PI / 2, 0);
    // kleiner Lufteinlass links hinten im Fensterband
    pb.box(T, 0.02, 0.16, 0.26, HW + 0.002, 1.66, -5.2);
    for (let i = 0; i < 4; i++) pb.box(G, 0.025, 0.018, 0.24, HW + 0.006, 1.6 + i * 0.04, -5.2);

    // =====================================================================
    // DACH: gerundete Längskanten, Klimaanlage, Dachluken
    // =====================================================================
    pb.rbox(B, ZSF - ZSR + 0.04, 0.34, 2 * HW, RR, 0, ROOF - 0.17, (ZSF + ZSR) / 2, 0, Math.PI / 2, 0);
    pb.rbox(B, 2.7, 0.21, 1.86, 0.08, 0, ROOF + 0.1, 1.2, 0, Math.PI / 2, 0);
    for (const z of [0.45, 1.95]) pb.cyl(T, 0.27, 0.27, 0.02, 20, 0, ROOF + 0.205, z);
    for (const z of [0.45, 1.95]) pb.cyl(m.seam, 0.08, 0.08, 0.03, 10, 0, ROOF + 0.21, z);
    for (const z of [4.1, -2.6]) {
      pb.rbox(m.seam, 0.85, 0.06, 0.85, 0.03, 0, ROOF + 0.02, z);
      pb.rbox(m.glass, 0.6, 0.02, 0.6, 0.01, 0, ROOF + 0.055, z);
    }
    pb.cyl(G, 0.015, 0.02, 0.12, 6, 0.2, ROOF + 0.06, 5.1); // Antenne
    // Unterboden (dunkel) zwischen den Rädern
    pb.box(T, 1.1, 0.06, LEN - 0.6, 0, 0.29, 0);
    pb.box(T, 2.2, 0.06, ZSF - AXF - 0.7, 0, 0.29, (ZSF + AXF + 0.7) / 2);
    pb.box(T, 2.2, 0.06, AXR - 0.7 - ZSR, 0, 0.29, (AXR - 0.7 + ZSR) / 2);
    pb.box(T, 2.2, 0.06, AXF - AXR - 1.4, 0, 0.29, (AXF + AXR) / 2);

    // =====================================================================
    // INNENRAUM
    // =====================================================================
    const F = m.floor;
    // Böden: neben den Radkästen schmaler, damit die Räder frei bleiben
    const slab = (z0, z1, y0, y1) => {
      let z = z0;
      for (const a of ARCHES) {
        const c0 = a - 0.65, c1 = a + 0.65;
        if (c1 < z0 || c0 > z1) continue;
        if (c0 > z) pb.box(F, 2.44, y1 - y0, c0 - z, 0, (y0 + y1) / 2, (z + c0) / 2);
        pb.box(F, a === AXF ? 1.8 : 1.16, y1 - y0, Math.min(c1, z1) - Math.max(c0, z), 0, (y0 + y1) / 2, (Math.max(c0, z) + Math.min(c1, z1)) / 2);
        z = Math.min(c1, z1);
      }
      if (z1 > z) pb.box(F, 2.44, y1 - y0, z1 - z, 0, (y0 + y1) / 2, (z + z1) / 2);
    };
    slab(-1.0, ZSF, FLOOR - 0.05, FLOOR);
    slab(ZSR, -1.45, 0.3, FLOOR_R);
    pb.box(F, 2.44, (FLOOR + FLOOR_R) / 2 - 0.3, 0.45, 0, ((FLOOR + FLOOR_R) / 2 + 0.3) / 2, -1.225); // Stufe
    pb.box(m.pole, 2.44, 0.02, 0.04, 0, (FLOOR + FLOOR_R) / 2 + 0.03, -1.06);
    pb.box(m.pole, 2.44, 0.02, 0.04, 0, FLOOR_R + 0.01, -1.36);
    // Innenverkleidung unter den Fenstern, Decke mit Lichtbändern
    for (const side of ['L', 'R']) {
      const sx = side === 'L' ? 1 : -1;
      const gaps = [...(side === 'R' ? DOORS : []), ...ARCHES.map((a) => ({ z0: a - 0.65, z1: a + 0.65 }))].sort((a, b) => a.z0 - b.z0);
      let z = ZSR;
      for (const d of [...gaps, { z0: ZSF - 0.05, z1: ZSF }]) {
        if (d.z0 - z > 0.05) pb.box(m.wall, 0.03, SILL - FLOOR, d.z0 - z, sx * (HW - 0.07), (SILL + FLOOR) / 2, (z + d.z0) / 2);
        z = d.z1;
      }
      for (const [a, b] of side === 'L' ? [[ZSR, 4.45]] : [[ZSR, DOORS[0].z0], [DOORS[0].z1, DOORS[1].z0]]) pb.box(m.wall, 0.12, 0.04, b - a, sx * (HW - 0.1), SILL - 0.01, (a + b) / 2); // Fensterbank
      pb.box(m.ceil, 0.45, 0.03, ZSF - ZSR, sx * (HW - 0.24), 2.62, (ZSF + ZSR) / 2, 0, 0, sx * 0.35); // Voute
      pb.box(m.led, 0.1, 0.012, LEN - 1.4, sx * 0.72, 2.55, -0.2);
      pb.tube(m.pole, 0.018, [[sx * 0.62, 2.1, 4.3], [sx * 0.62, 2.1, -5.4]], 6);
    }
    pb.box(m.ceil, 1.9, 0.03, ZSF - ZSR, 0, 2.58, (ZSF + ZSR) / 2);
    // Radkästen innen
    for (const sx of [-1, 1]) {
      pb.rbox(m.wall, 0.4, 0.08, 1.3, 0.04, sx * 1.07, WR + ARCH_R + 0.04, AXF);
      pb.rbox(m.wall, 0.72, 0.08, 1.3, 0.04, sx * 0.91, WR + ARCH_R + 0.04, AXR);
    }
    // Sitze: 2+2, vorn niederflurig, hinten auf dem Podest, Rückbank
    const seat = (x, y, z) => {
      pb.box(m.seatShell, 0.44, 0.06, 0.44, x, y + 0.42, z);
      pb.box(m.seat, 0.42, 0.08, 0.4, x, y + 0.48, z + 0.01);
      pb.box(m.seatShell, 0.44, 0.62, 0.05, x, y + 0.78, z - 0.22, -0.1, 0, 0);
      pb.box(m.seat, 0.4, 0.52, 0.04, x, y + 0.79, z - 0.19, -0.1, 0, 0);
      pb.box(m.seatShell, 0.08, 0.4, 0.08, x, y + 0.2, z);
      pb.tube(MATS.steel, 0.014, [[x - 0.16, y + 1.08, z - 0.25], [x + 0.16, y + 1.08, z - 0.25]], 6);
    };
    const pair = (sx, y, z) => { seat(sx * 0.95, y, z); seat(sx * 0.5, y, z); };
    pair(1, 0.7, AXF); // Sitze auf den Radkästen vorn
    pair(-1, 0.7, AXF);
    for (const z of [2.4, 1.6, 0.8]) pair(1, FLOOR, z);
    for (const z of [2.4, 1.6]) pair(-1, FLOOR, z);
    for (const z of [-1.9, -2.7, -3.5, -4.3, -5.1]) { pair(1, FLOOR_R, z); pair(-1, FLOOR_R, z); }
    for (const x of [-0.95, -0.5, 0, 0.5, 0.95]) seat(x, FLOOR_R + 0.05, -5.6);
    // Klappsitz und Anlehnplatte im Rollstuhlbereich gegenüber der Mitteltür
    pb.box(m.seatShell, 0.04, 0.5, 1.1, HW - 0.1, 1.0, -0.1);
    pb.box(m.seat, 0.05, 0.3, 0.9, HW - 0.13, 1.05, -0.1);
    // senkrechte Haltestangen mit Haltewunschtasten
    const pole = (x, y0, z) => {
      pb.tube(m.pole, 0.02, [[x, y0, z], [x, 2.58, z]], 8);
      pb.box(MATS.tail, 0.05, 0.06, 0.05, x, 1.35, z + 0.03);
    };
    for (const [x, z] of [[-0.3, 4.2], [-0.95, 4.33], [-0.95, 0.75], [-0.95, -0.65], [0.3, 1.2], [-0.3, 2.0], [0.3, -0.9], [-0.3, -0.9]]) pole(x, FLOOR, z);
    for (const z of [-2.3, -3.9]) { pole(0.3, FLOOR_R, z); pole(-0.3, FLOOR_R, z); }

    // ---------- Fahrerplatz (grau, digitales Kombiinstrument, Seitenkonsolen) ----------
    pb.box(F, 1.0, 0.24, 1.3, 0.72, FLOOR + 0.12, 5.1); // Podest
    pb.box(m.seatShell, 0.5, 0.08, 0.48, 0.72, 0.98, 4.95);
    pb.box(m.seat, 0.48, 0.1, 0.46, 0.72, 1.04, 4.95);
    pb.box(m.seat, 0.5, 0.72, 0.1, 0.72, 1.42, 4.66, -0.18, 0, 0);
    pb.box(m.seat, 0.3, 0.18, 0.08, 0.72, 1.88, 4.6, -0.18, 0, 0);
    pb.cyl(m.seatShell, 0.05, 0.08, 0.36, 8, 0.72, 0.76, 4.95);
    // Armaturenbrett umlaufend
    pb.rbox(m.dash, 2.3, 0.4, 0.5, 0.12, 0.05, 1.12, ZF - 0.36);
    pb.box(m.dashDark, 2.2, 0.03, 0.4, 0.05, 1.34, ZF - 0.32, 0.22, 0, 0);
    pb.box(m.dashDark, 0.6, 0.3, 0.2, 0.72, 1.45, 5.66); // Kombiinstrument
    pb.rbox(m.dashDark, 0.66, 0.04, 0.2, 0.02, 0.72, 1.62, 5.6); // Blendschutz
    pb.rbox(m.dash, 0.28, 0.52, 0.66, 0.06, 1.0, 1.0, 5.2); // Seitenkonsole links
    pb.box(m.dashDark, 0.22, 0.02, 0.5, 1.0, 1.265, 5.2);
    pb.rbox(m.dash, 0.42, 0.62, 0.5, 0.06, 0.2, 0.95, 5.5); // Mittelkonsole rechts
    for (let i = 0; i < 18; i++) {
      const bx = 0.93 + (i % 3) * 0.065, bz = 4.98 + Math.floor(i / 3) * 0.075;
      pb.box(m.dashDark, 0.05, 0.016, 0.055, bx, 1.276, bz);
      if (i % 4 !== 1) pb.box(i % 5 === 0 ? MATS.beacon : MATS.light, 0.012, 0.006, 0.006, bx, 1.286, bz + 0.016);
    }
    for (const [i, c] of [[0, MATS.light], [1, m.dashDark], [2, MATS.beacon]]) pb.box(c, 0.065, 0.05, 0.03, 0.12 + i * 0.075, 1.12, 5.24); // D N R
    pb.box(m.dashDark, 0.3, 0.08, 0.03, 0.2, 1.0, 5.24); // Radio
    // Trennwand hinter dem Fahrer
    pb.box(G, 0.05, 1.5, 0.05, 0.28, 1.1, 4.45);
    pb.box(m.glass, 0.9, 1.1, 0.02, 0.73, 1.35, 4.45);
    pb.box(m.wall, 0.95, 0.5, 0.03, 0.73, 0.6, 4.45);
    // Sonnenrollo
    pb.box(m.trim, 2.1, 0.08, 0.08, 0, 2.25, ZF - 0.2);
    pb.build(ch);

    // ---------- Anzeigen, Lenkrad (eigene Meshes) ----------
    const add = (geo, mat, x, y, z, rx = 0, ry = 0, rz = 0) => {
      const o = new THREE.Mesh(geo, mat);
      o.position.set(x, y, z);
      o.rotation.set(rx, ry, rz);
      ch.add(o);
      return o;
    };
    const dest = new THREE.Mesh(FS.grid({ u0: -0.78, u1: 0.78, nu: 16, y0: 2.4, y1: 2.68, ny: 1, off: 0.004 }), new THREE.MeshBasicMaterial({ map: destTexture('1', 'Coburg') }));
    ch.add(dest);
    add(new THREE.PlaneGeometry(0.42, 0.2), new THREE.MeshBasicMaterial({ map: destTexture('1', null, 160) }), -0.33, 2.58, ZR + 0.105, 0, Math.PI, 0);
    // Fahrerdisplay
    const dc = (this.dashCanvas = document.createElement('canvas'));
    dc.width = 256; dc.height = 128;
    this.dashTex = new THREE.CanvasTexture(dc);
    add(new THREE.PlaneGeometry(0.48, 0.24), new THREE.MeshBasicMaterial({ map: this.dashTex }), 0.72, 1.45, 5.555, 0.12, Math.PI, 0);
    this.drawDash();
    // Lenkrad (dreht mit): Kranz, zwei untere Speichen und Querspeiche, Prallplatte
    const sw = (this.steerWheelG = new THREE.Group());
    sw.position.set(0.72, 1.3, 5.3);
    sw.rotation.x = 1.0;
    ch.add(sw);
    sw.add(new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.028, 8, 30), m.dashDark));
    const spokes = new PartBuilder();
    for (const a of [Math.PI * 7 / 6, -Math.PI / 6, -Math.PI / 2]) spokes.box(m.dashDark, 0.06, 0.22, 0.025, Math.cos(a) * 0.11, Math.sin(a) * 0.11, 0, 0, 0, a - Math.PI / 2);
    spokes.cyl(m.dash, 0.085, 0.085, 0.06, 16, 0, 0, 0.01, Math.PI / 2, 0, 0);
    spokes.cyl(m.logo, 0.03, 0.03, 0.065, 12, 0, 0, 0.01, Math.PI / 2, 0, 0);
    spokes.build(sw);
    const col1 = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.05, 0.42, 8), m.dashDark);
    col1.position.set(0.72, 1.115, 5.42);
    col1.rotation.x = -0.57;
    ch.add(col1);

    // ---------- Türen: je zwei Flügel (Schwenkschiebetüren), fast ganz verglast ----------
    this.leaves = [];
    const XD = -HW + 0.012;
    for (const d of DOORS) {
      const mid = (d.z0 + d.z1) / 2, half = (d.z1 - d.z0) / 2;
      for (const s of [-1, 1]) {
        const g = new THREE.Group();
        const zc = mid + (s * half) / 2;
        g.position.set(XD, 0, zc);
        ch.add(g);
        const lp = new PartBuilder();
        const w = half - 0.01;
        lp.box(m.glass, 0.02, 2.16, w - 0.08, 0, 1.6, 0);
        lp.box(G, 0.045, WT - FLOOR - 0.04, 0.045, 0, (WT + FLOOR) / 2, w / 2 - 0.022);
        lp.box(G, 0.045, WT - FLOOR - 0.04, 0.045, 0, (WT + FLOOR) / 2, -(w / 2 - 0.022));
        lp.box(G, 0.045, 0.06, w, 0, WT - 0.05, 0);
        lp.box(G, 0.045, 0.16, w, 0, FLOOR + 0.1, 0);
        lp.box(T, 0.05, 0.02, 0.02, 0, 1.3, -s * (w / 2 - 0.012)); // Gummi Mittelkante
        lp.tube(MATS.steel, 0.016, [[0.06, 0.85, -s * (w / 2 - 0.1)], [0.06, 1.95, -s * (w / 2 - 0.1)]], 6);
        lp.build(g);
        this.leaves.push({ g, zc, s, half });
      }
      const fr = new PartBuilder();
      fr.box(G, 0.05, 0.08, d.z1 - d.z0 + 0.06, XD, WT - 0.02, mid);
      fr.box(G, 0.05, WT - FLOOR, 0.035, XD, (WT + FLOOR) / 2, d.z0 - 0.017);
      fr.box(G, 0.05, WT - FLOOR, 0.035, XD, (WT + FLOOR) / 2, d.z1 + 0.017);
      fr.box(MATS.steel, 0.3, 0.02, d.z1 - d.z0, -HW + 0.15, FLOOR + 0.005, mid);
      fr.box(MATS.beacon, 0.02, 0.03, 0.3, XD - 0.02, WT + 0.04, mid); // Türleuchte
      fr.build(ch);
    }

    // ---------- Räder: vorn einzeln (gelenkt), hinten Zwillingsbereifung ----------
    this.wheels = [];
    this.steerWheels = [];
    for (const sx of [-1, 1]) {
      const w = makeWheel(WR, 0.28, MATS.steel, 0.6, {});
      w.position.set(sx * 1.08, WR, AXF);
      ch.add(w);
      this.wheels.push(w);
      this.steerWheels.push(w);
      for (const x of [1.05, 0.76]) {
        const r = makeWheel(WR, 0.27, MATS.steel, 0.6, {});
        r.position.set(sx * x, WR, AXR);
        ch.add(r);
        this.wheels.push(r);
      }
    }
    this.wheelR = WR;
    this.cabEye = new THREE.Vector3(0.72, 1.95, 5.0);
  }

  drawDash() {
    const g = this.dashCanvas.getContext('2d');
    g.fillStyle = '#070b10';
    g.fillRect(0, 0, 256, 128);
    // Drehzahlbogen
    const r01 = clamp((this.engRpm - IDLE) / (RMAX - IDLE), 0, 1);
    g.lineWidth = 9;
    g.strokeStyle = '#1d2a36';
    g.beginPath(); g.arc(60, 74, 42, Math.PI * 0.8, Math.PI * 2.2); g.stroke();
    g.strokeStyle = r01 > 0.85 ? '#ff5a3a' : '#43b4ff';
    g.beginPath(); g.arc(60, 74, 42, Math.PI * 0.8, Math.PI * (0.8 + 1.4 * r01)); g.stroke();
    g.fillStyle = '#cfe6ff';
    g.font = 'bold 20px Arial, sans-serif';
    g.textAlign = 'center';
    g.fillText(String(Math.round(this.engRpm / 10) * 10), 60, 80);
    g.font = '11px Arial, sans-serif';
    g.fillText('1/min', 60, 96);
    // Geschwindigkeit
    g.font = 'bold 52px Arial, sans-serif';
    g.fillStyle = '#ffffff';
    g.fillText(String(Math.round(Math.abs(this.speed) * 3.6)), 170, 78);
    g.font = '13px Arial, sans-serif';
    g.fillStyle = '#9fb3c8';
    g.fillText('km/h', 170, 98);
    // Gang und Türen
    g.font = 'bold 18px Arial, sans-serif';
    g.fillStyle = '#7dff9a';
    g.fillText(this.speed < -0.05 ? 'R' : this.parked ? 'N' : 'D' + (this.gear + 1), 232, 26);
    g.fillStyle = this.doorT > 0.02 ? '#ffb21a' : '#3a4a5a';
    g.fillRect(12, 10, 40, 16);
    g.fillStyle = '#070b10';
    g.font = 'bold 11px Arial, sans-serif';
    g.fillText('TÜR', 32, 22);
    this.dashTex.needsUpdate = true;
  }

  controls() {
    return {
      left: { up: 'Gas', down: 'Bremse/Rück', left: 'Lenken L', right: 'Lenken R' },
      right: { up: '', down: '', left: '', right: '' },
      buttons: [{ id: 'doors', label: this.doorsOpen ? 'Türen zu' : 'Türen auf', hint: 'Druckluft' }],
    };
  }
  onButton(id) {
    if (id !== 'doors') return false;
    if (!this.doorsOpen && Math.abs(this.speed) > 0.4) {
      this.world.ui.toast('Erst anhalten – die Türen öffnen nur im Stand.', 'warn');
      return true;
    }
    this.doorsOpen = !this.doorsOpen;
    this.world.audio.shot('air', 1, 0.2);
    if (!this.doorsOpen) this.world.audio.shot('chime', 1, 0.2);
    return true;
  }

  update(dt, inp) {
    let thr = 0, st = 0;
    if (inp) { thr = inp.ly; st = inp.lx; }
    // Haltestellenbremse: mit offenen Türen fährt der Bus nicht
    if (this.doorT > 0.02 && thr > 0.2) {
      thr = 0;
      const now = performance.now();
      if (now - (this.doorWarnT || 0) > 5000) { this.doorWarnT = now; this.world.ui.toast('Haltestellenbremse: erst die Türen schließen.', 'warn'); }
    }
    // Automatik: beim Schalten kurz weniger Zugkraft
    this.shiftT = Math.max(0, this.shiftT - dt);
    const acc0 = 1.35;
    this.accel = this.shiftT > 0 ? acc0 * 0.25 : acc0 * (this.gear === 0 ? 1.15 : 1.0 - this.gear * 0.08);
    const prevSp = this.speed;
    this.drive(dt, thr, st, 0);
    this.updateGround(dt);
    // Getriebe ZF 6-Gang: Motordrehzahl aus Geschwindigkeit, Wandler im 1. Gang
    const v = Math.abs(this.speed);
    const wheelRpm = (v / (2 * Math.PI * WR)) * 60 * AXLE;
    const tp = Math.max(0, Math.abs(thr));
    let rpm;
    if (this.speed < -0.05) rpm = Math.max(IDLE + 500 * tp, wheelRpm * REV);
    else {
      rpm = wheelRpm * GEARS[this.gear];
      const up = 1250 + 650 * tp;
      if (rpm > up && this.gear < GEARS.length - 1 && this.shiftT <= 0) { this.gear++; this.shiftT = 0.45; }
      else if (rpm < 900 && this.gear > 0 && this.shiftT <= 0) { this.gear--; this.shiftT = 0.3; }
      rpm = wheelRpm * GEARS[this.gear];
      if (this.gear === 0) rpm = Math.max(rpm, IDLE + 750 * tp); // Wandlerschlupf
      if (this.shiftT > 0.15 && tp > 0.1) rpm *= 0.92;
    }
    this.engRpm = clamp(rpm, IDLE, RMAX + 100);
    // Druckluft-Zischen beim Anhalten
    if (Math.abs(prevSp) > 0.6 && v < 0.05 && !this.parked) this.world.audio.shot('air', 0.5, 1.5);
    this.parked = v < 0.05 && tp < 0.05;
    // Bremsleuchten: beim Bremsen und bei aktiver Haltestellenbremse
    this.brakeMat.emissiveIntensity = (inp && inp.ly < -0.05 && this.speed > 0.2) || this.doorT > 0.02 ? 1.8 : 0.35;
    // Türen
    this.doorT = approach(this.doorT, this.doorsOpen ? 1 : 0, dt / 1.6);
    for (const L of this.leaves) {
      const t = this.doorT;
      L.g.position.x = -HW + 0.012 - 0.17 * smoothstep(0, 0.35, t);
      L.g.position.z = L.zc + L.s * (L.half - 0.02) * smoothstep(0.25, 1, t);
    }
    // Räder, Lenkrad
    for (const w of this.wheels) w.userData.spin.rotation.x += (this.speed * dt) / WR;
    for (const w of this.steerWheels) w.rotation.y = this.steer;
    this.steerWheelG.rotation.z = -this.steer * 6;
    // Anzeige im Cockpit
    this.dashT -= dt;
    if (this.active && this.dashT <= 0) { this.dashT = 0.2; this.drawDash(); }
    this.load = clamp(thr > 0 ? thr * (this.shiftT > 0 ? 0.3 : 1) : 0, 0, 1);
    this.updateCommon(dt, (this.engRpm - IDLE) / (RMAX - IDLE));
  }

  soundState() {
    const s = super.soundState();
    s.reverse = this.speed < -0.1;
    s.rpmAbs = this.engRpm;
    return s;
  }
  cameraTarget(out) {
    return out.set(this.pos.x, this.pos.y + 2.0, this.pos.z);
  }
  cabin(out, look) {
    out.copy(this.cabEye).applyMatrix4(this.root.matrixWorld);
    look.set(0, -0.1, 1).transformDirection(this.root.matrixWorld);
  }
  hud() {
    return [
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(0)} km/h`, this.speed < -0.1 ? 'rückwärts' : this.parked ? 'steht' : `Gang ${this.gear + 1}/6`],
      ['Motor', `${Math.round(this.engRpm / 10) * 10} U/min`, 'Cursor 9, 360 PS'],
      ['Türen', this.doorT > 0.98 ? 'offen' : this.doorT > 0.02 ? 'bewegen' : 'zu', this.doorT > 0.02 ? 'Haltestellenbremse' : ''],
    ];
  }
  serialize() {
    return { ...super.serialize(), d: this.doorsOpen ? 1 : 0 };
  }
  deserialize(d) {
    super.deserialize(d);
    this.doorsOpen = !!d.d;
    this.doorT = this.doorsOpen ? 1 : 0;
  }
}
