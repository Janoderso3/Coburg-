// Linienbus IVECO Crossway LE 12 m, Front ab Modelljahr 2024 – nach Fotos nachgebaut:
// schwarze Maske unter der großen Scheibe, schmale LED-Scheinwerfer mit J-Lichtleiter, Grill-Band,
// Gesicht in Wagenfarbe mit neuem IVECO-Logo, Fensterlinie mit Keil unter dem Fahrerfenster, Kühlergitter hinten rechts,
// C-förmige Rückleuchten, Motorklappe. Low-Entry, Türen vorne und Mitte (rechts), Heckmotor Cursor 9.
// Koordinaten: z nach vorn, +x = links (Fahrerseite), Ursprung Mitte Bus auf Fahrbahnhöhe.
import { clamp, approach, smoothstep, damp, col } from './util.js';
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
const GRAV = 9.81;
// Unterboden-Prüfpunkte [x, Bodenfreiheit, z]: Frontschürze, Heckschürze, Bauch zwischen den Achsen
const BELLY = [
  [0.95, 0.31, ZF - 0.12], [-0.95, 0.31, ZF - 0.12], [0, 0.33, ZF - 0.04],
  [0.95, 0.37, ZR + 0.12], [-0.95, 0.37, ZR + 0.12], [0, 0.39, ZR + 0.04],
  [0, 0.25, AXF - 1.3], [0.9, 0.27, (AXF + AXR) / 2], [-0.9, 0.27, (AXF + AXR) / 2], [0, 0.25, AXR + 1.25],
];
const XWF = 1.08, XWR = 0.92; // Radaufstandspunkte vorn / hinten (Zwillingsrad-Mitte)
const _bq = new THREE.Quaternion(), _e = new THREE.Euler(), _pv = new THREE.Vector3(), _pv2 = new THREE.Vector3();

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
    sideGlass: new THREE.MeshStandardMaterial({ color: col(0x0c1216), roughness: 0.04, metalness: 0.75, transparent: true, opacity: 0.74, side: DS, depthWrite: false }),
    wind: new THREE.MeshStandardMaterial({ color: col(0x1b2328), roughness: 0.04, metalness: 0.55, transparent: true, opacity: 0.3, side: DS, depthWrite: false }),
    lens: std(0xd3d9de, 0.14, 0.3),
    logo: std(0xc9cdd1, 0.3, 0.35),
    chrome: std(0xeef0f2, 0.22, 0.35),
    projector: std(0x8a939a, 0.12, 0.75),
    pict: std(0x1f63b8, 0.45, 0.1),
    tailLens: std(0x8a1010, 0.16, 0.25),
    rearGlass: new THREE.MeshStandardMaterial({ color: col(0x161d22), roughness: 0.06, metalness: 0.55, transparent: true, opacity: 0.8, side: DS, depthWrite: false }),
    louvre: std(0xa9aeb3, 0.45, 0.5),
    capChrome: std(0xf2f4f6, 0.1, 0.32),
    rim: std(0x3a3d42, 0.5, 0.4),
    flap: std(0x16171a, 0.95, 0),
    seat: std(0x2c3a58, 0.95, 0, { emissive: col(0x0b1020) }),
    seatShell: std(0x3b3e44, 0.7, 0.1),
    floor: std(0x55595d, 0.9, 0),
    wall: std(0xc6c9cc, 0.8, 0, { emissive: col(0x2a2c2e) }),
    ceil: std(0xe2e4e5, 0.85, 0, { emissive: col(0x6a6c6e) }),
    pole: std(0xe8b416, 0.4, 0.3),
    dash: std(0x41454b, 0.75, 0.05),
    dashDark: std(0x232529, 0.7, 0.1),
    dashTop: std(0x2a2d31, 0.72, 0.08),
    dashTopDS: std(0x2a2d31, 0.72, 0.08, { side: DS }),
    dashLow: std(0x5a636d, 0.78, 0.05),
    btn: std(0x15171a, 0.5, 0.1),
    fabric: std(0x36393d, 0.97, 0, { emissive: col(0x0c0d0e) }),
    wheel: std(0x1d1f22, 0.55, 0.05),
    hub: std(0x2e3034, 0.5, 0.08),
    redBtn: std(0xc8170f, 0.35, 0.1, { emissive: col(0x300000) }),
    yellow: std(0xe3b31a, 0.5, 0.1),
    lcd: std(0x2b6f7c, 0.3, 0.1, { emissive: col(0x0b3a44) }),
    led: new THREE.MeshBasicMaterial({ color: col(0xfff6e6) }),
    drl: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: col(0xeaf4ff), emissiveIntensity: 1.4, roughness: 0.2 }),
    brake: new THREE.MeshStandardMaterial({ color: col(0x5a0505), emissive: col(0xff1a10), emissiveIntensity: 0.35, roughness: 0.3 }),
  };
  return M;
}

// IVECO-Schriftzug (Logo ab 2023): geometrische Buchstaben mit gerundeten Ecken, Chrom mit Fase.
// Einheitshöhe 1, linksbündig.
function arcPts(out, cx, cy, r, a0, a1, n = 6) {
  for (let i = 0; i <= n; i++) {
    const a = a0 + ((a1 - a0) * i) / n;
    out.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return out;
}
function rrPts(x0, y0, x1, y1, r) {
  const o = [], H = Math.PI / 2;
  arcPts(o, x1 - r, y0 + r, r, -H, 0);
  arcPts(o, x1 - r, y1 - r, r, 0, H);
  arcPts(o, x0 + r, y1 - r, r, H, 2 * H);
  arcPts(o, x0 + r, y0 + r, r, 2 * H, 3 * H);
  return o;
}
function dedupe(pts) {
  const o = [];
  for (const q of pts) {
    const l = o[o.length - 1];
    if (!l || Math.abs(l[0] - q[0]) + Math.abs(l[1] - q[1]) > 1e-6) o.push(q);
  }
  const f = o[0], l = o[o.length - 1];
  if (o.length > 2 && Math.abs(l[0] - f[0]) + Math.abs(l[1] - f[1]) < 1e-6) o.pop();
  return o;
}
function letter(ch) {
  const shape = (pts) => {
    pts = dedupe(pts);
    const s = new THREE.Shape();
    s.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) s.lineTo(pts[i][0], pts[i][1]);
    s.closePath();
    return s;
  };
  const H = Math.PI / 2, w = 0.2;
  if (ch === 'I') return { s: [shape([[0, 0], [0.22, 0], [0.22, 1], [0, 1]])], adv: 0.22 };
  if (ch === 'V') return { s: [shape([[0, 1], [0.25, 1], [0.535, 0.24], [0.82, 1], [1.07, 1], [0.66, 0], [0.41, 0]])], adv: 1.07 };
  if (ch === 'E') return { s: [shapeE()], adv: 0.93 };
  if (ch === 'C') {
    const o = [[1, 1]];
    arcPts(o, 0.3, 0.7, 0.3, H, 2 * H);
    arcPts(o, 0.3, 0.3, 0.3, 2 * H, 3 * H);
    o.push([1, 0], [1, w]);
    arcPts(o, 0.3, 0.3, 0.1, 3 * H, 2 * H, 4);
    arcPts(o, 0.3, 0.7, 0.1, 2 * H, H, 4);
    o.push([1, 1 - w]);
    return { s: [shape(o)], adv: 1.0 };
  }
  const s = shape(rrPts(0, 0, 1, 1, 0.3));
  const h = new THREE.Path();
  const hp = dedupe(rrPts(w, w, 1 - w, 1 - w, 0.1)).reverse();
  h.moveTo(hp[0][0], hp[0][1]);
  for (let i = 1; i < hp.length; i++) h.lineTo(hp[i][0], hp[i][1]);
  s.holes.push(h);
  return { s: [s], adv: 1.0 };
}
// E: links gerundet, drei Stege (Mitte kürzer)
function shapeE() {
  const H = Math.PI / 2, w = 0.2, o = [];
  o.push([0.93, 1], [0.3, 1]);
  arcPts(o, 0.3, 0.7, 0.3, H, 2 * H);
  arcPts(o, 0.3, 0.3, 0.3, 2 * H, 3 * H);
  o.push([0.93, 0], [0.93, w], [0.3, w]);
  arcPts(o, 0.3, 0.3, 0.1, 3 * H, 2 * H, 4);
  o.push([w, 0.4], [0.84, 0.4], [0.84, 0.6], [w, 0.6]);
  arcPts(o, 0.3, 0.7, 0.1, 2 * H, H, 4);
  o.push([0.93, 1 - w]);
  const q = dedupe(o);
  const s = new THREE.Shape();
  s.moveTo(q[0][0], q[0][1]);
  for (let i = 1; i < q.length; i++) s.lineTo(q[i][0], q[i][1]);
  s.closePath();
  return s;
}
function lettering(text, height, depth, sx = 1) {
  const list = [];
  let x = 0;
  const gap = 0.17;
  for (const ch of text) {
    const L = letter(ch);
    const g = new THREE.ExtrudeGeometry(L.s, { depth: depth / height, bevelEnabled: true, bevelThickness: 0.035, bevelSize: 0.025, bevelSegments: 1, curveSegments: 8 });
    g.translate(x, 0, 0);
    list.push(g);
    x += L.adv + gap;
  }
  x -= gap;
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
// Piktogramme Person / Rollstuhl / Kinderwagen (blaue Scheiben, weiße Symbole)
function pictTexture() {
  const c = document.createElement('canvas');
  c.width = 384; c.height = 128;
  const g = c.getContext('2d');
  g.clearRect(0, 0, 384, 128);
  for (let i = 0; i < 3; i++) {
    const cx = 64 + i * 128, cy = 64;
    g.fillStyle = '#ffffff';
    g.beginPath(); g.arc(cx, cy, 60, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#1f5fb4';
    g.beginPath(); g.arc(cx, cy, 54, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#ffffff'; g.strokeStyle = '#ffffff'; g.lineCap = 'round'; g.lineJoin = 'round';
    if (i === 0) {
      g.beginPath(); g.arc(cx, cy - 30, 9, 0, Math.PI * 2); g.fill();
      g.fillRect(cx - 14, cy - 17, 28, 36);
      g.fillRect(cx - 12, cy + 15, 10, 30); g.fillRect(cx + 2, cy + 15, 10, 30);
    } else if (i === 1) {
      g.lineWidth = 7;
      g.beginPath(); g.arc(cx - 2, cy + 16, 22, 0, Math.PI * 2); g.stroke();
      g.beginPath(); g.arc(cx - 6, cy - 34, 8, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.moveTo(cx - 8, cy - 22); g.lineTo(cx - 6, cy + 4); g.lineTo(cx + 18, cy + 4); g.lineTo(cx + 26, cy + 30); g.stroke();
    } else {
      g.beginPath(); g.moveTo(cx - 30, cy - 18); g.lineTo(cx + 20, cy - 18); g.arc(cx - 5, cy - 18, 25, 0, Math.PI); g.closePath(); g.fill();
      g.beginPath(); g.moveTo(cx - 6, cy - 22); g.arc(cx - 6, cy - 22, 24, Math.PI, Math.PI * 1.5); g.closePath(); g.fill();
      g.lineWidth = 5;
      g.beginPath(); g.moveTo(cx + 20, cy - 18); g.lineTo(cx + 34, cy - 36); g.stroke();
      g.beginPath(); g.arc(cx - 20, cy + 28, 9, 0, Math.PI * 2); g.stroke();
      g.beginPath(); g.arc(cx + 12, cy + 28, 9, 0, Math.PI * 2); g.stroke();
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 4;
  return t;
}
// Modellschriftzug (dünn, weit gesperrt) als Textur
function nameTexture(text) {
  const c = document.createElement('canvas');
  c.width = 512; c.height = 52;
  const g = c.getContext('2d');
  g.clearRect(0, 0, 512, 52);
  g.fillStyle = '#d9dcdf';
  g.font = '300 40px Arial, Helvetica, sans-serif';
  g.textBaseline = 'middle';
  const ws = [...text].map((ch) => g.measureText(ch).width);
  const gap = (512 - 8 - ws.reduce((a, b) => a + b, 0)) / (text.length - 1);
  let x = 4;
  [...text].forEach((ch, i) => { g.fillText(ch, x, 28); x += ws[i] + gap; });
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

// Busrad 275/70 R22.5: Reifen mit runder Flanke, Stahlfelge, außen Chrom-Radkappe mit Lochkranz und IVECO-Mitte
let CAP_TEX = null;
function capTexture() {
  if (CAP_TEX) return CAP_TEX;
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#1b1d21';
  g.beginPath(); g.arc(128, 128, 127, 0, Math.PI * 2); g.fill();
  g.strokeStyle = '#3b3f45'; g.lineWidth = 6; g.stroke();
  g.fillStyle = '#e8ebee';
  g.font = 'bold 62px Arial, sans-serif';
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('IVECO', 128, 120);
  g.fillRect(44, 158, 168, 4);
  CAP_TEX = new THREE.CanvasTexture(c);
  CAP_TEX.anisotropy = 4;
  return CAP_TEX;
}
function busWheel(width, cap, side) {
  const m = mats();
  const g = new THREE.Group(), spin = new THREE.Group();
  g.add(spin);
  g.userData.spin = spin;
  const R = WR, rb = 0.288, hw = width / 2;
  const pb = new PartBuilder();
  // Reifen als Drehkörper: Wulst, Flanke, Schulter, Lauffläche
  const P = (r, y) => new THREE.Vector2(r, y);
  const prof = [P(rb, -hw * 0.8), P(rb + 0.03, -hw * 0.96), P(R - 0.08, -hw), P(R - 0.025, -hw * 0.9), P(R, -hw * 0.68),
    P(R, hw * 0.68), P(R - 0.025, hw * 0.9), P(R - 0.08, hw), P(rb + 0.03, hw * 0.96), P(rb, hw * 0.8)];
  const tire = new THREE.LatheGeometry(prof, 36);
  tire.rotateZ(Math.PI / 2);
  pb.add(tire, MATS.rubber);
  const tread = new THREE.Mesh(new THREE.CylinderGeometry(R + 0.003, R + 0.003, width * 1.32, 36, 1, true), MATS.tread);
  tread.rotation.z = Math.PI / 2;
  spin.add(tread);
  // Felge (dunkles Stahlbett) und Nabe
  pb.add(new THREE.CylinderGeometry(rb, rb, width * 0.9, 24).rotateZ(Math.PI / 2), m.rim);
  pb.add(new THREE.CylinderGeometry(0.09, 0.11, width * 1.05, 12).rotateZ(Math.PI / 2), MATS.dark);
  if (cap) {
    const cg = new PartBuilder();
    const x0 = hw * 0.93;
    // Chromring, gewölbte Kappe, Lochkranz, schwarze Mitte mit Schriftzug
    cg.add(new THREE.RingGeometry(0.232, 0.298, 40).rotateY(Math.PI / 2), m.capChrome, x0 + 0.004, 0, 0);
    const dome = new THREE.LatheGeometry([P(0.238, 0), P(0.215, 0.02), P(0.17, 0.038), P(0.11, 0.05), P(0.0, 0.056)], 40);
    dome.rotateZ(-Math.PI / 2);
    cg.add(dome, m.capChrome, x0, 0, 0);
    for (let i = 0; i < 22; i++) {
      const a = (i / 22) * Math.PI * 2, r = 0.203;
      cg.add(new THREE.BoxGeometry(0.008, 0.042, 0.017), MATS.dark, x0 + 0.03, Math.cos(a) * r, Math.sin(a) * r, a, 0, 0);
    }
    const center = new THREE.Mesh(new THREE.CircleGeometry(0.094, 32).rotateY(Math.PI / 2), new THREE.MeshStandardMaterial({ map: capTexture(), roughness: 0.45, metalness: 0.2 }));
    center.position.x = x0 + 0.06;
    const capG = new THREE.Group();
    cg.build(capG);
    capG.add(center);
    if (side < 0) capG.rotation.y = Math.PI;
    spin.add(capG);
  } else {
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2;
      for (const sx of [-1, 1]) pb.add(new THREE.CylinderGeometry(0.014, 0.014, 0.03, 6).rotateZ(Math.PI / 2), MATS.steel, sx * hw * 0.48, Math.cos(a) * 0.14, Math.sin(a) * 0.14);
    }
  }
  pb.build(spin);
  spin.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  return g;
}

function surfName(mu, sink) {
  if (sink > 0.12) return 'Matsch';
  if (mu >= 0.8) return 'Asphalt';
  if (mu >= 0.62) return 'Schotter/Weg';
  if (mu >= 0.5) return 'Wiese/Erde';
  if (mu >= 0.34) return 'weicher Boden';
  return 'rutschig';
}

export class CityBus extends Vehicle {
  constructor(world, x, z, yaw) {
    super(world, {
      name: 'Linienbus IVECO Crossway LE 12 m', short: 'Bus', kind: 'wheeled', x, z, yaw,
      hl: 3.0, hw: 1.0, colHL: 6.05, colHW: 1.3, colOff: 0, maxSpeed: 22, revSpeed: 3, mass: 12.5, height: 3.3, wade: 0.35,
      exhaust: new THREE.Vector3(0.95, 0.28, -6.15),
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
    // Fahrphysik: Lenkdrehpunkt Hinterachse, Luftfederung, Grip, Aufsetzen
    this.pivotZ = AXR;
    this.body = { h: 0, vh: 0, r: 0, vr: 0, p: 0, vp: 0 };
    this.kneel = 0;
    this.ax = 0; this.ay = 0;
    this.muF = 0.8; this.muR = 0.8; this.rollRes = 0;
    this.fc = 1; this.rc = 1; this.belly = 0; this.spin = 0; this.slide = 0;
    this.stuckT = 0; this.goodPos = []; this.goodT = 0;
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
    // Front ab Modelljahr 2024: schwarze Maske unter der Scheibe mit Stufe, Gesicht in Wagenfarbe mit
    // Chromleiste, schmale LED-Scheinwerfer mit J-Lichtleiter, schwarzes Grill-Band dazwischen.
    const WB = 1.34; // Unterkante Frontscheibe
    const ybk = (u) => 1.0 + 0.06 * smoothstep(0.85, 1.5, Math.abs(u)); // Unterkante Maske, außen etwas höher
    const S = (o) => FS.grid(o);
    const tubeOn = (mat, r, u0, u1, y, off, n) => {
      const pts = [];
      for (let i = 0; i <= n; i++) pts.push(FS.point(u0 + ((u1 - u0) * i) / n, typeof y === 'function' ? y(u0 + ((u1 - u0) * i) / n) : y, off, new THREE.Vector3()).toArray());
      pb.tube(mat, r, pts, 6);
    };
    pb.add(S({ u0: -3, u1: 3, nu: 72, y0: 0.27, y1: ybk, ny: 12 }), B); // Gesicht + Stoßfänger
    pb.add(S({ u0: -3, u1: 3, nu: 72, y0: ybk, y1: WB, ny: 4 }), G); // schwarze Maske
    pb.add(S({ u0: -2.55, u1: 2.55, nu: 48, y0: WB, y1: 2.3, ny: 6 }), m.wind); // Panorama-Frontscheibe
    for (const s of [-1, 1]) pb.add(S({ u0: s < 0 ? -3 : 2.55, u1: s < 0 ? -2.55 : 3, nu: 3, y0: WB, y1: 2.92, ny: 8 }), G); // A-Säulen
    pb.add(S({ u0: -2.55, u1: 2.55, nu: 48, y0: 2.3, y1: 2.92, ny: 4 }), G); // Siebdruck oben mit Zielanzeige
    pb.add(S({ u0: -3, u1: 3, nu: 64, y0: 2.92, y1: 3.08, ny: 6 }), B); // Dachkappe
    pb.add(FS.cap(3.08), B);
    pb.add(FS.cap(0.27), T);
    // Stufe in der Maske mit Lichtkante und Radar-/Kamerablende in der Mitte
    tubeOn(G, 0.032, -2.35, 2.35, 1.165, 0.022, 48);
    tubeOn(m.chrome, 0.004, -1.4, 1.4, 1.196, 0.044, 32);
    // Radarblende unten in der Mitte der Maske
    FS.point(0, 1.07, 0, p);
    pb.rbox(G, 0.48, 0.165, 0.05, 0.02, 0, 1.07, p.z - 0.008);
    pb.rbox(m.chrome, 0.44, 0.012, 0.014, 0.005, 0, 1.142, p.z + 0.012);
    // Chromleiste an der Unterkante der Maske (links und rechts der Radarblende)
    for (const s of [-1, 1]) pb.add(S({ u0: s < 0 ? -1.6 : 0.25, u1: s < 0 ? -0.25 : 1.6, nu: 24, y0: (u) => ybk(u) - 0.028, y1: (u) => ybk(u) - 0.008, ny: 1, off: 0.004 }), m.chrome);
    // Fugen: Mittelteil gegen die Eckteile (durchgehend bis zum Stoßfänger)
    for (const s of [-1, 1]) {
      const f = (y) => s * (0.84 + 0.1 * smoothstep(0.72, 1.06, y));
      pb.add(S({ u0: (y) => f(y) - 0.004, u1: (y) => f(y) + 0.004, nu: 1, y0: 0.27, y1: 1.06, ny: 10, off: 0.003 }), m.seam);
    }
    // Scheinwerfer: schmal, nach außen ansteigend, um die Ecke gezogen
    const hlBot = (u) => 0.47 + 0.16 * smoothstep(0.56, 1.7, Math.abs(u));
    const hlTop = (u) => 0.6 + 0.2 * smoothstep(0.56, 1.55, Math.abs(u));
    for (const s of [-1, 1]) {
      const R = (a, b) => (s > 0 ? { u0: a, u1: b } : { u0: -b, u1: -a });
      pb.add(S({ ...R(0.56, 1.78), nu: 30, y0: hlBot, y1: hlTop, ny: 3, off: 0.007 }), G);
      pb.add(S({ ...R(0.6, 1.72), nu: 24, y0: (u) => hlBot(u) + 0.012, y1: (u) => hlTop(u) - 0.012, ny: 2, off: 0.01 }), m.lens);
      // LED-Lichtleiter als J: an der Unterkante entlang und außen hoch
      pb.add(S({ ...R(0.6, 1.66), nu: 24, y0: (u) => hlBot(u) + 0.008, y1: (u) => hlBot(u) + 0.026, ny: 1, off: 0.013 }), m.drl);
      pb.add(S({ ...R(1.63, 1.69), nu: 2, y0: (u) => hlBot(u) + 0.01, y1: (u) => hlTop(u) - 0.018, ny: 3, off: 0.013 }), m.drl);
      pb.add(S({ ...R(1.4, 1.6), nu: 4, y0: (u) => hlTop(u) - 0.05, y1: (u) => hlTop(u) - 0.024, ny: 1, off: 0.012 }), MATS.beacon);
      // Projektionsmodule (Abblend-/Fernlicht) in schwarzen Ringen
      for (const [uu, rr] of [[0.92, 0.03], [1.18, 0.034]]) {
        const yy = (hlBot(uu) + hlTop(uu)) / 2 + 0.006;
        FS.point(s * uu, yy, 0.013, p);
        FS.normal(s * uu, yy, n);
        const g = new THREE.CylinderGeometry(rr, rr, 0.02, 16);
        g.rotateX(Math.PI / 2);
        const mtx = new THREE.Matrix4().lookAt(new THREE.Vector3(0, 0, 0), n, new THREE.Vector3(0, 1, 0));
        mtx.setPosition(p);
        pb.addM(g, m.projector, mtx);
        pb.addM(new THREE.TorusGeometry(rr + 0.006, 0.007, 6, 18), m.chrome, mtx.clone());
      }
      // Kante unter dem Scheinwerfer
      pb.add(S({ ...R(0.62, 2.2), nu: 24, y0: (u) => hlBot(u) - 0.026, y1: (u) => hlBot(u) - 0.019, ny: 1, off: 0.004 }), m.seam);
    }
    // Grill-Band zwischen den Scheinwerfern (drei Felder)
    pb.add(S({ u0: -0.58, u1: 0.58, nu: 18, y0: 0.474, y1: 0.6, ny: 2, off: 0.007 }), G);
    for (const x of [-0.2, 0.2]) {
      const u = FS.uAt(x, 0.54);
      pb.add(S({ u0: u - 0.003, u1: u + 0.003, nu: 1, y0: 0.477, y1: 0.598, ny: 1, off: 0.009 }), m.seam);
    }
    // Kennzeichen, Schriftzug
    FS.point(0, 0.39, 0.012, p);
    const plateMat = new THREE.MeshStandardMaterial({ map: plateTexture(), roughness: 0.5 });
    pb.box(plateMat, 0.52, 0.11, 0.012, 0, 0.39, p.z);
    pb.box(T, 0.55, 0.13, 0.012, 0, 0.39, p.z - 0.006);
    FS.point(0, 0.77, 0, p);
    pb.add(lettering('IVECO', 0.13, 0.012, 1.12), m.logo, 0, 0.77, p.z - 0.002);
    // Scheibenwischer (in Parkstellung unten auf der Scheibe)
    for (const [x0, x1] of [[-0.95, 0.05], [0.12, 0.98]]) {
      FS.point(FS.uAt((x0 + x1) / 2, WB + 0.06), WB + 0.06, 0.025, p);
      pb.box(T, x1 - x0, 0.022, 0.018, (x0 + x1) / 2, WB + 0.06, p.z, 0, 0, 0.04);
      pb.box(T, 0.28, 0.035, 0.03, x0 + 0.14, WB + 0.03, p.z - 0.01, 0, 0, 0.18);
    }
    // Spiegel an gebogenen Armen vom Dach: Türseite weit ausgestellt, Fahrerseite dicht an der Scheibe
    for (const sx of [-1, 1]) {
      const X = sx < 0 ? 1.66 : 1.48;
      const arm = sx < 0
        ? [[-1.16, 3.0, ZF - 0.32], [-1.42, 2.99, ZF - 0.1], [-1.6, 2.92, ZF + 0.12], [-1.66, 2.74, ZF + 0.28]]
        : [[1.16, 3.0, ZF - 0.32], [1.36, 2.98, ZF - 0.12], [1.46, 2.9, ZF + 0.14], [1.48, 2.72, ZF + 0.3]];
      pb.tube(G, 0.028, arm, 8);
      pb.rbox(G, 0.1, 0.44, 0.26, 0.05, sx * X, 2.45, ZF + 0.32);
      pb.box(m.glass, 0.02, 0.38, 0.21, sx * X, 2.45, ZF + 0.19);
      pb.rbox(G, 0.09, 0.2, 0.22, 0.04, sx * (X - 0.01), 2.12, ZF + 0.31);
    }
    // Begrenzungsleuchten oben an den Ecken der Frontscheibe
    for (const sx of [-1, 1]) {
      const u = FS.uAt(sx * 0.95, 2.8);
      FS.point(u, 2.8, 0.012, p);
      pb.rbox(MATS.light, 0.07, 0.026, 0.02, 0.008, p.x, p.y, p.z);
    }

    // =====================================================================
    // HECK (ab 2024): Dachkappe mit hohen Bremsleuchten, große Heckscheibe mit runden unteren Ecken,
    // Logo-Band, Motorklappe mit vier Lüftungsgittern, sichelförmige LED-Rückleuchten, Stoßfänger.
    // =====================================================================
    const RS = new Shell(-1,
      [[0.27, -0.04], [0.31, -0.008], [0.36, 0.01], [0.6, 0.01], [0.64, 0], [1.8, 0], [1.88, 0.012], [2.0, 0.008], [2.1, -0.01], [2.9, -0.06], [2.97, -0.07], [3.02, -0.12], [3.06, -0.2], [3.08, -0.3]],
      [[0.27, 0.24], [2.8, 0.26], [3.08, 0.1]], 0.03);
    const H = (o) => RS.grid(o);
    // Querposition x -> Flächenparameter u (auch im Eckradius)
    const uX = (SH, x, y) => {
      const { a, r } = SH.dims(y), ax = Math.abs(x);
      const u = ax <= a ? ax / a : 1 + (2 / Math.PI) * Math.asin(Math.min(1, (ax - a) / r));
      return Math.sign(x) * u;
    };
    const line = (SH, mat, r, xy, off, closed = false) => {
      const pts = xy.map(([x, y]) => SH.point(uX(SH, x, y), y, off, new THREE.Vector3()).toArray());
      if (closed) pts.push(pts[0]);
      pb.tube(mat, r, pts, 5);
    };
    const rrXY = (x0, y0, x1, y1, r, n = 4) => {
      const o = [], cs = [[x1 - r, y0 + r, -Math.PI / 2], [x1 - r, y1 - r, 0], [x0 + r, y1 - r, Math.PI / 2], [x0 + r, y0 + r, Math.PI]];
      for (const [cx, cy, a0] of cs) for (let i = 0; i <= n; i++) { const t = a0 + (i / n) * (Math.PI / 2); o.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]); }
      return o;
    };
    // Heckscheibe: unten 2,10 m, oben 2,92 m, Seiten fast senkrecht, Ecken unten r 0,2 / oben r 0,05
    const WY0 = 2.1, WY1 = 2.92;
    const xW = (y) => {
      let x = 0.97 + (0.04 * (y - WY0)) / (WY1 - WY0);
      const rb = 0.2, rt = 0.05;
      if (y < WY0 + rb) x -= rb - Math.sqrt(Math.max(0, rb * rb - (WY0 + rb - y) ** 2));
      if (y > WY1 - rt) x -= rt - Math.sqrt(Math.max(0, rt * rt - (y - (WY1 - rt)) ** 2));
      return x;
    };
    const uW = (y) => uX(RS, xW(y), y);
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: 0.27, y1: WY0, ny: 18 }), B);
    pb.add(H({ u0: -3, u1: (y) => -uW(y), nu: 10, y0: WY0, y1: WY1, ny: 16 }), B);
    pb.add(H({ u0: uW, u1: 3, nu: 10, y0: WY0, y1: WY1, ny: 16 }), B);
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: WY1, y1: 3.08, ny: 8 }), B);
    pb.add(H({ u0: (y) => -uW(y), u1: uW, nu: 24, y0: WY0, y1: WY1, ny: 16, off: 0.002 }), m.rearGlass);
    pb.add(RS.cap(3.08), B);
    pb.add(RS.cap(0.27), T);
    // schwarzer Scheibenrahmen
    {
      const loop = [];
      for (let i = 0; i <= 16; i++) { const y = WY0 + ((WY1 - WY0) * i) / 16; loop.push([xW(y) + 0.008, y]); }
      for (let i = 16; i >= 0; i--) { const y = WY0 + ((WY1 - WY0) * i) / 16; loop.push([-xW(y) - 0.008, y]); }
      line(RS, G, 0.01, loop, 0.003, true);
      // heller Scheibenrand unten (Fensterbank über dem Logo-Band)
      line(RS, m.chrome, 0.006, [...loop.slice(28), ...loop.slice(0, 6)], 0.01);
    }
    // Logo-Band unter der Scheibe mit geschwungener Fuge
    line(RS, m.seam, 0.004, [[-0.99, 2.2], [-0.93, 2.03], [-0.86, 1.975], [0.86, 1.975], [0.93, 2.03], [0.99, 2.2]], 0.004);
    RS.point(0, 2.04, 0, p);
    pb.add(lettering('IVECO', 0.085, 0.01, 1.3), m.logo, 0, 2.04, p.z + 0.004, 0, Math.PI, 0);
    // hohe Bremsleuchten: flache Halbkuppeln auf den oberen Scheibenecken, rot mit weißer Mitte
    {
      const dome = (w, h) => {
        const sh = new THREE.Shape();
        sh.moveTo(-w / 2, 0);
        for (let i = 1; i < 16; i++) { const t = Math.PI - (i / 16) * Math.PI; sh.lineTo((w / 2) * Math.cos(t), h * Math.pow(Math.sin(t), 0.7)); }
        sh.lineTo(w / 2, 0);
        return sh;
      };
      const gRed = new THREE.ExtrudeGeometry(dome(0.24, 0.062), { depth: 0.02, bevelEnabled: true, bevelThickness: 0.008, bevelSize: 0.006, bevelSegments: 2, curveSegments: 8 });
      const gWhite = new THREE.ExtrudeGeometry(dome(0.075, 0.038), { depth: 0.01, bevelEnabled: false, curveSegments: 8 });
      for (const s of [-1, 1]) {
        const x = s * 0.86, y = WY1 - 0.012;
        RS.point(uX(RS, x, y + 0.03), y + 0.03, 0, p);
        pb.add(gRed.clone(), BR, x, y, p.z - 0.004, 0, Math.PI, 0);
        pb.add(gWhite.clone(), MATS.light, x, y + 0.004, p.z - 0.03, 0, Math.PI, 0);
      }
    }
    // Motorklappe: Fugen oben und seitlich, Schloss, vier Lüftungsgitter (gerippt, außen unten weit gerundet)
    line(RS, m.seam, 0.004, [[-1.06, 1.25], [-1.06, 1.83], [1.06, 1.83], [1.06, 1.25]], 0.003);
    line(RS, m.seam, 0.004, [[-0.95, 0.88], [0.95, 0.88]], 0.003);
    RS.point(uX(RS, -0.43, 1.3), 1.3, 0.004, p);
    pb.cyl(m.chrome, 0.02, 0.02, 0.012, 14, -0.43, 1.3, p.z, Math.PI / 2, 0, 0);
    pb.cyl(G, 0.01, 0.01, 0.014, 10, -0.43, 1.3, p.z - 0.002, Math.PI / 2, 0, 0);
    {
      // Eckrundung: wie weit die Kante bei Höhe y nach innen rückt
      const corner = (y, yc, r, up) => {
        const d = up ? y - (yc - r) : yc + r - y;
        return d > 0 ? r - Math.sqrt(Math.max(0, r * r - d * d)) : 0;
      };
      // [y0, y1, Rippen, r innen-unten, r innen-oben, r außen-unten, r außen-oben]
      const LV = [[1.43, 1.58, 3, 0.015, 0.015, 0.13, 0.02], [1.1, 1.37, 5, 0.02, 0.11, 0.16, 0.02]];
      const XI = 0.56, XO = 0.94;
      for (const s of [-1, 1]) {
        for (const [y0, y1, n, rib, rit, rob, rot] of LV) {
          const xi = (y) => XI + corner(y, y0, rib, false) + corner(y, y1, rit, true);
          const xo = (y) => XO - corner(y, y0, rob, false) - corner(y, y1, rot, true);
          const ua = (y) => uX(RS, s * xi(y), y), ub = (y) => uX(RS, s * xo(y), y);
          const lo = s > 0 ? ua : ub, hi = s > 0 ? ub : ua;
          pb.add(H({ u0: lo, u1: hi, nu: 8, y0, y1, ny: 12, off: 0.002 }), G);
          for (let k = 0; k < n; k++) {
            const ya = y0 + ((y1 - y0) * (k + 0.12)) / n, yb = y0 + ((y1 - y0) * (k + 0.88)) / n;
            pb.add(H({ u0: lo, u1: hi, nu: 8, y0: ya, y1: yb, ny: 3, off: 0.004 }), m.louvre);
          }
          // Rand
          const loop = [];
          for (let i = 0; i <= 10; i++) { const y = y0 + ((y1 - y0) * i) / 10; loop.push([s * xo(y), y]); }
          for (let i = 10; i >= 0; i--) { const y = y0 + ((y1 - y0) * i) / 10; loop.push([s * xi(y), y]); }
          line(RS, m.seam, 0.004, loop, 0.004, true);
        }
      }
    }
    // Rückleuchten: Sichel, oben schmal an der Ecke, unten breit nach innen gezogen
    const xIn = (y) => 1.13 - 0.25 * Math.pow(clamp(1 - (y - 0.62) / 0.83, 0, 1), 2.2);
    for (const s of [-1, 1]) {
      const RU = (fa, fb) => (s > 0 ? { u0: fa, u1: fb } : { u0: (y) => -fb(y), u1: (y) => -fa(y) });
      const uIn = (dx) => (y) => uX(RS, xIn(y) + dx, y);
      pb.add(H({ ...RU(uIn(0), () => 1.82), nu: 10, y0: 0.62, y1: 1.45, ny: 18, off: 0.006 }), m.tailLens);
      pb.add(H({ ...RU(uIn(0.02), uIn(0.042)), nu: 1, y0: 0.64, y1: 1.43, ny: 18, off: 0.009 }), BR);
      pb.add(H({ ...RU(uIn(0.07), uIn(0.088)), nu: 1, y0: 0.66, y1: 1.37, ny: 16, off: 0.009 }), BR);
      pb.add(H({ ...RU(() => 1.72, () => 1.8), nu: 2, y0: 0.7, y1: 1.36, ny: 6, off: 0.009 }), m.lens);
      pb.add(H({ ...RU(uIn(0.12), () => 1.7), nu: 6, y0: 0.645, y1: 0.7, ny: 1, off: 0.008 }), m.lens);
    }
    // Stoßfänger: Oberkante, schräge Fugen zum Mittelteil, Abschlepphaken-Deckel, Parksensoren
    pb.add(H({ u0: -3, u1: 3, nu: 64, y0: 0.615, y1: 0.622, ny: 1, off: 0.003 }), m.seam);
    for (const s of [-1, 1]) line(RS, m.seam, 0.004, [[s * 0.95, 0.615], [s * 1.0, 0.3]], 0.003);
    line(RS, m.seam, 0.004, rrXY(-0.21, 0.34, 0.21, 0.54, 0.05), 0.003, true);
    for (const x of [-0.75, -0.32, 0.32, 0.75]) {
      RS.point(uX(RS, x, 0.47), 0.47, 0.002, p);
      pb.cyl(T, 0.013, 0.013, 0.008, 10, x, 0.47, p.z, Math.PI / 2, 0, 0);
    }
    // Kennzeichen in flacher Mulde
    line(RS, m.seam, 0.004, [[-0.8, 0.622], [-0.72, 0.8], [0.72, 0.8], [0.8, 0.622]], 0.003);
    RS.point(0, 0.715, 0.012, p);
    pb.box(plateMat, 0.52, 0.11, 0.012, 0, 0.715, p.z, 0, Math.PI, 0);
    pb.box(T, 0.55, 0.13, 0.012, 0, 0.715, p.z + 0.006);
    // Auspuff links unter dem Stoßfänger
    pb.cyl(MATS.steel, 0.055, 0.055, 0.3, 12, 0.95, 0.28, ZR + 0.12, Math.PI / 2, 0, 0);
    // Rückfahrkamera oben in der Mitte der Dachkappe, rote Rückstrahler unten an den Seiten
    RS.point(0, 2.99, 0, p);
    pb.rbox(G, 0.09, 0.05, 0.07, 0.02, 0, 2.99, p.z - 0.02);
    pb.cyl(m.glass, 0.014, 0.014, 0.01, 10, 0, 2.985, p.z - 0.056, Math.PI / 2, 0, 0);
    for (const sx of [-1, 1]) pb.box(m.tailLens, 0.008, 0.05, 0.09, sx * (HW + 0.004), 0.5, ZR + 0.55);
    // Liniennummer hinter der Heckscheibe (rechts oben)
    pb.box(T, 0.46, 0.26, 0.06, -0.52, 2.64, ZR + 0.16);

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
      const X0 = sx * (HW - 0.02); // Wand von |x| = HW - 0,04 bis HW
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
        // breite schwarze Radlaufblende aus Kunststoff
        const flare = new THREE.RingGeometry(ARCH_R + 0.004, ARCH_R + 0.062, 28, 1, 0, Math.PI);
        flare.rotateY(sx > 0 ? Math.PI / 2 : -Math.PI / 2);
        pb.add(flare, m.flap, sx * (HW + 0.007), WR, c);
        for (const e of [-1, 1]) pb.box(m.flap, 0.012, WR - SKIRT + 0.01, 0.058, sx * (HW + 0.007), (WR + SKIRT) / 2, c + e * (ARCH_R + 0.033));
        // Schmutzfänger (Bürstenlappen) hinter dem Rad
        pb.box(m.flap, c === AXF ? 0.3 : 0.62, 0.34, 0.015, sx * (c === AXF ? 1.08 : 0.92), SKIRT - 0.08, c - ARCH_R + 0.02);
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
        pb.box(m.sideGlass, 0.02, WT - SILL - 0.02, b - a - 0.04, XG, (WT + SILL) / 2, (a + b) / 2);
        pb.box(G, 0.03, WT - SILL, 0.06, sx * (HW - 0.012), (WT + SILL) / 2, a);
        pb.box(G, 0.03, WT - SILL, 0.06, sx * (HW - 0.012), (WT + SILL) / 2, b);
        if (tilt.includes(i)) {
          // Kippfenster oben: schmaler Rahmen rundum, Griffleiste
          const zc = (a + b) / 2, L = b - a - 0.16;
          pb.box(G, 0.03, 0.03, L, sx * (HW - 0.002), 2.42, zc);
          pb.box(G, 0.03, 0.022, L, sx * (HW - 0.002), WT - 0.04, zc);
          for (const e of [-1, 1]) pb.box(G, 0.03, WT - 2.42 - 0.04, 0.022, sx * (HW - 0.002), (WT + 2.42) / 2 - 0.02, zc + e * L / 2);
          pb.box(T, 0.03, 0.018, 0.16, sx * (HW + 0.002), 2.44, zc);
        }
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
      // Kamera-/Leuchtengehäuse über dem Vorderrad
      pb.rbox(G, 0.05, 0.1, 0.28, 0.03, sx * (HW + 0.02), WR + ARCH_R + 0.2, AXF + 0.45);
      if (sx < 0) {
        // Türtaster (gelb mit dunkler Mitte) und Rollstuhltaster neben den Türen
        for (const d of DOORS) {
          const zb = d.z0 - 0.12;
          pb.cyl(m.yellow, 0.04, 0.04, 0.02, 14, -(HW + 0.01), 1.2, zb, 0, 0, Math.PI / 2);
          pb.cyl(T, 0.022, 0.022, 0.024, 12, -(HW + 0.012), 1.2, zb, 0, 0, Math.PI / 2);
        }
        pb.cyl(m.pict, 0.03, 0.03, 0.02, 12, -(HW + 0.01), 1.0, DOORS[0].z0 - 0.12, 0, 0, Math.PI / 2);
      }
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
    {
      // Klimaanlage: flache Haube mit runden Kanten über der vorderen Hälfte
      const ZA = 1.5, LA = 3.7;
      pb.rbox(B, LA, 0.24, 1.9, 0.11, 0, ROOF + 0.11, ZA, 0, Math.PI / 2, 0);
      pb.rbox(B, 1.9, 0.24, LA, 0.11, 0, ROOF + 0.11, ZA);
      for (const z of [ZA - 1.1, ZA, ZA + 1.1]) {
        pb.cyl(T, 0.25, 0.25, 0.02, 24, 0, ROOF + 0.232, z);
        for (let k = 0; k < 6; k++) pb.box(m.seam, 0.48, 0.012, 0.014, 0, ROOF + 0.244, z - 0.19 + k * 0.076);
        pb.cyl(m.seam, 0.06, 0.06, 0.03, 10, 0, ROOF + 0.246, z);
      }
      // seitliche Ansauggitter
      for (const sx of [-1, 1]) {
        pb.box(T, 0.02, 0.1, LA - 0.8, sx * 0.952, ROOF + 0.1, ZA);
        for (let k = 0; k < 18; k++) pb.box(m.seam, 0.024, 0.08, 0.012, sx * 0.955, ROOF + 0.1, ZA - (LA - 0.9) / 2 + k * ((LA - 0.9) / 17));
      }
    }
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

    // ---------- Fahrerplatz ab 2024: Armaturenbrett anthrazit/schiefergrau, Kombiinstrument mit Rundtacho und
    // Farbdisplay, Seitenkonsole links mit Schalterfeldern, Feststellbremse, Becherhaltern und Not-Aus ----------
    const D1 = m.dashTop, D2 = m.dashLow, KB = m.btn;
    // Bauteile auf einer gedrehten Platte: lokale Lage -> Fahrzeug
    const panel = (cx, cy, cz, rx, ry) => {
      const e = new THREE.Euler(rx, ry, 0), v = new THREE.Vector3();
      return (mat, w, h, d, lx, ly, lz, rr = 0) => {
        v.set(lx, ly, lz).applyEuler(e);
        if (rr) pb.rbox(mat, w, h, d, rr, cx + v.x, cy + v.y, cz + v.z, rx, ry, 0);
        else pb.box(mat, w, h, d, cx + v.x, cy + v.y, cz + v.z, rx, ry, 0);
      };
    };
    // Podest mit Alu-Kantenschutz
    pb.box(F, 1.0, 0.24, 1.3, 0.72, FLOOR + 0.12, 5.1);
    pb.box(m.chrome, 0.014, 0.022, 1.3, 0.222, FLOOR + 0.235, 5.1);
    pb.box(m.chrome, 1.0, 0.022, 0.014, 0.72, FLOOR + 0.235, 4.452);
    const PT = FLOOR + 0.24;
    // Fahrersitz: Stoff anthrazit, Luftfederung, hohe Lehne, rotes Gurtschloss
    pb.cyl(KB, 0.07, 0.11, 0.26, 10, 0.72, PT + 0.13, 4.95);
    pb.rbox(KB, 0.44, 0.06, 0.44, 0.02, 0.72, PT + 0.3, 4.96);
    pb.rbox(m.fabric, 0.5, 0.11, 0.5, 0.045, 0.72, PT + 0.39, 4.98);
    for (const sx of [-1, 1]) pb.rbox(m.fabric, 0.07, 0.05, 0.46, 0.02, 0.72 + sx * 0.215, PT + 0.46, 4.98);
    pb.rbox(m.fabric, 0.5, 0.72, 0.13, 0.05, 0.72, PT + 0.84, 4.69, -0.16, 0, 0);
    for (const sx of [-1, 1]) pb.rbox(m.fabric, 0.07, 0.6, 0.1, 0.03, 0.72 + sx * 0.215, PT + 0.8, 4.73, -0.16, 0, 0);
    pb.rbox(m.fabric, 0.3, 0.2, 0.11, 0.04, 0.72, PT + 1.33, 4.61, -0.16, 0, 0);
    pb.box(m.redBtn, 0.035, 0.02, 0.05, 0.43, PT + 0.43, 4.86);
    // obere Ablage unter der Frontscheibe
    pb.rbox(D1, 2.3, 0.07, 0.4, 0.03, 0, 1.285, 5.75);
    // Türseite: Frontteil schiefergrau mit dunkler Leiste, Luftdüse und Handschuhfach-Fuge
    pb.rbox(D2, 1.3, 0.9, 0.24, 0.05, -0.5, 0.8, 5.83);
    pb.box(D1, 1.28, 0.07, 0.02, -0.5, 1.2, 5.705);
    pb.box(KB, 0.24, 0.07, 0.02, -0.2, 1.11, 5.705);
    for (let i = 0; i < 5; i++) pb.box(D1, 0.23, 0.006, 0.012, -0.2, 1.085 + i * 0.013, 5.695);
    pb.box(m.seam, 0.5, 0.006, 0.01, -0.62, 0.98, 5.708);
    pb.box(m.seam, 0.006, 0.3, 0.01, -0.87, 0.83, 5.708);
    pb.box(m.seam, 0.006, 0.3, 0.01, -0.37, 0.83, 5.708);
    // schräge Platte rechts neben dem Lenkrad (zum Fahrer gedreht): Luftdüse, Warnblinkschalter, Tasten
    {
      const P = panel(0.29, 0.98, 5.67, 0, -0.5);
      P(D1, 0.3, 0.6, 0.1, 0, 0, 0, 0.03);
      P(KB, 0.17, 0.08, 0.02, 0, 0.18, -0.05);
      for (let i = 0; i < 5; i++) P(D1, 0.16, 0.006, 0.01, 0, 0.155 + i * 0.012, -0.058);
      P(KB, 0.08, 0.2, 0.02, 0.06, -0.06, -0.05);
      P(m.redBtn, 0.04, 0.035, 0.012, 0.06, 0.0, -0.062);
      for (let i = 0; i < 3; i++) P(KB, 0.045, 0.03, 0.012, 0.06, -0.06 - i * 0.045, -0.062);
    }
    // Fahrerteil: Knieblende schiefergrau, Haube und Rahmen des Kombiinstruments anthrazit
    pb.rbox(D2, 0.8, 0.55, 0.14, 0.05, 0.72, PT + 0.3, 5.67);
    pb.rbox(D1, 0.82, 0.18, 0.32, 0.05, 0.72, 1.2, 5.72);
    pb.box(m.gloss, 0.62, 0.28, 0.04, 0.72, 1.45, 5.66, 0.15, 0, 0);
    {
      // gewölbte Haube über dem Kombiinstrument (überstehend, Seitenwangen)
      const hood = new THREE.CylinderGeometry(0.21, 0.21, 0.7, 18, 1, true, -0.15, 2.2);
      hood.rotateZ(Math.PI / 2);
      pb.add(hood, m.dashTopDS, 0.72, 1.4, 5.69);
      pb.add(new THREE.CylinderGeometry(0.2, 0.2, 0.69, 18, 1, true, -0.15, 2.2).rotateZ(Math.PI / 2), m.dashTopDS, 0.72, 1.4, 5.69);
      for (const x of [0.37, 1.07]) {
        const sideG = new THREE.CircleGeometry(0.21, 18, -0.15, 2.2);
        sideG.rotateY(-Math.PI / 2);
        pb.add(sideG, m.dashTopDS, x, 1.4, 5.69);
      }
    }
    for (let i = 0; i < 8; i++) {
      pb.box(KB, 0.036, 0.02, 0.016, 0.57 + i * 0.043, 1.32, 5.585);
      if (i % 3 === 1) pb.box(MATS.light, 0.008, 0.004, 0.004, 0.57 + i * 0.043, 1.325, 5.576);
    }
    // Pedale (Bremse links, Fahrpedal rechts)
    pb.rbox(KB, 0.11, 0.2, 0.025, 0.01, 0.83, PT + 0.14, 5.5, -0.75, 0, 0);
    pb.rbox(KB, 0.08, 0.24, 0.025, 0.01, 0.6, PT + 0.13, 5.52, -0.85, 0, 0);
    // Seitenkonsole links: Unterteil schiefergrau, Deckel anthrazit
    pb.rbox(D2, 0.25, 0.52, 1.02, 0.05, 1.085, PT + 0.26, 5.22);
    pb.rbox(D1, 0.28, 0.05, 1.02, 0.02, 1.08, PT + 0.535, 5.22, -0.05, 0, 0);
    pb.box(KB, 0.2, 0.2, 0.02, 1.08, PT + 0.18, 4.705);
    // schräges Schalterfeld vorne auf der Konsole (3 Reihen), roter Kippschalter, Gang-Tasten D N R
    {
      const P = panel(1.075, 1.17, 5.5, -0.32, 0);
      P(D1, 0.27, 0.1, 0.38, 0, 0, 0, 0.02);
      for (let r = 0; r < 3; r++) for (let k = 0; k < 4; k++) {
        const lx = -0.08 + r * 0.08, lz = -0.11 + k * 0.05;
        P(KB, 0.064, 0.018, 0.042, lx, 0.055, lz);
        if ((r * 4 + k) % 4 === 1) P(MATS.beacon, 0.012, 0.004, 0.006, lx, 0.066, lz - 0.012);
        else if ((r * 4 + k) % 3 === 0) P(MATS.light, 0.012, 0.004, 0.006, lx, 0.066, lz - 0.012);
      }
      P(m.redBtn, 0.03, 0.03, 0.05, -0.08, 0.07, -0.165);
      const gearC = [MATS.light, m.lcd, MATS.beacon];
      for (let i = 0; i < 3; i++) {
        P(KB, 0.066, 0.024, 0.06, -0.08 + i * 0.08, 0.058, 0.12);
        P(gearC[i], 0.022, 0.004, 0.022, -0.08 + i * 0.08, 0.072, 0.12);
      }
    }
    // Tastenfeld (Fahrscheindrucker/Funk), Feststellbremse mit Manschette, zwei Becherhalter
    for (let r = 0; r < 4; r++) for (let k = 0; k < 3; k++) pb.box(KB, 0.026, 0.012, 0.026, 1.04 + k * 0.032, PT + 0.565, 5.14 + r * 0.032);
    pb.box(m.lcd, 0.09, 0.006, 0.04, 1.075, PT + 0.565, 5.29);
    pb.cyl(KB, 0.045, 0.03, 0.06, 10, 1.07, PT + 0.585, 5.02);
    pb.cyl(KB, 0.012, 0.012, 0.13, 8, 1.07, PT + 0.66, 5.0, -0.3, 0, 0);
    pb.cyl(KB, 0.022, 0.018, 0.05, 10, 1.07, PT + 0.73, 4.98, -0.3, 0, 0);
    for (const [x, z] of [[1.11, 4.86], [1.03, 4.86]]) {
      pb.cyl(m.gloss, 0.036, 0.036, 0.012, 14, x, PT + 0.56, z);
      pb.cyl(D1, 0.042, 0.042, 0.008, 14, x, PT + 0.553, z);
    }
    // Aufsatz vorne links an der A-Säule: Schalterfeld, Klima-/Lichtbedienung, Not-Aus (rot auf gelb), Luftdüse
    {
      const P = panel(1.05, 1.33, 5.68, 0, 0.45);
      P(D1, 0.3, 0.4, 0.12, 0, 0, 0, 0.03);
      for (let r = 0; r < 5; r++) for (let k = 0; k < 4; k++) {
        P(KB, 0.05, 0.032, 0.014, -0.09 + k * 0.06, 0.16 - r * 0.042, -0.065);
        if ((r + k) % 3 === 0) P(MATS.light, 0.012, 0.005, 0.004, -0.09 + k * 0.06, 0.165 - r * 0.042, -0.073);
      }
      P(KB, 0.26, 0.07, 0.016, 0, -0.08, -0.066);
      P(m.lcd, 0.09, 0.03, 0.006, 0.02, -0.08, -0.077);
      P(KB, 0.26, 0.05, 0.016, 0, -0.155, -0.066);
      P(D1, 0.05, 0.27, 0.05, 0.17, 0.05, -0.02);
      for (let i = 0; i < 5; i++) P(KB, 0.04, 0.012, 0.012, 0.17, -0.02 + i * 0.03, -0.05);
      P(m.yellow, 0.07, 0.02, 0.07, 0.09, 0.21, 0.0);
    }
    {
      const v = new THREE.Vector3(0.09, 0.23, 0).applyEuler(new THREE.Euler(0, 0.45, 0));
      pb.cyl(m.redBtn, 0.028, 0.03, 0.035, 14, 1.05 + v.x, 1.33 + v.y, 5.68 + v.z);
      // Drehschalter Licht
      const w = new THREE.Vector3(-0.1, -0.155, -0.08).applyEuler(new THREE.Euler(0, 0.45, 0));
      pb.cyl(KB, 0.022, 0.022, 0.03, 14, 1.05 + w.x, 1.33 + w.y, 5.68 + w.z, Math.PI / 2, 0.45, 0);
    }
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
    add(new THREE.PlaneGeometry(0.4, 0.2), new THREE.MeshBasicMaterial({ map: destTexture('1', null, 160) }), -0.52, 2.64, ZR + 0.125, 0, Math.PI, 0);
    // Piktogramme (Person, Rollstuhl, Kinderwagen) auf der Türseite neben dem Logo
    {
      const u = FS.uAt(-0.69, 0.8);
      FS.point(u, 0.8, 0.004, p);
      FS.normal(u, 0.8, n);
      const pm = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.14), new THREE.MeshStandardMaterial({ map: pictTexture(), transparent: true, roughness: 0.4, depthWrite: false }));
      pm.position.copy(p);
      pm.lookAt(p.clone().add(n));
      ch.add(pm);
    }
    // Modellname klein oben an den Seiten hinter der Front
    const nameMat = new THREE.MeshStandardMaterial({ map: nameTexture('CROSSWAY'), transparent: true, roughness: 0.4, metalness: 0.2, depthWrite: false });
    for (const sx of [-1, 1]) add(new THREE.PlaneGeometry(0.62, 0.062), nameMat, sx * (HW + 0.006), (WT + FRIT) / 2, ZF - 1.55, 0, sx * Math.PI / 2, 0);
    // Fahrerdisplay
    const dc = (this.dashCanvas = document.createElement('canvas'));
    dc.width = 512; dc.height = 208;
    this.dashTex = new THREE.CanvasTexture(dc);
    add(new THREE.PlaneGeometry(0.56, 0.23), new THREE.MeshBasicMaterial({ map: this.dashTex }), 0.72, 1.45, 5.636, 0.15, Math.PI, 0);
    this.drawDash();
    // Lenkrad ab 2024 (dreht mit): dicker Kranz, große Prallplatte mit Schriftzug, silberner Bogen unten,
    // Tastenfelder auf den Querspeichen, zwei untere Speichen mit Durchgriff
    const sw = (this.steerWheelG = new THREE.Group());
    sw.position.set(0.72, 1.3, 5.3);
    sw.rotation.x = 1.0;
    ch.add(sw);
    {
      const wb = new PartBuilder();
      wb.add(new THREE.TorusGeometry(0.235, 0.025, 10, 44), m.wheel);
      const rrShape = (w, h, r, k = 5) => {
        const pts = [];
        for (const [cx, cy, a0] of [[w / 2 - r, -h / 2 + r, -Math.PI / 2], [w / 2 - r, h / 2 - r, 0], [-w / 2 + r, h / 2 - r, Math.PI / 2], [-w / 2 + r, -h / 2 + r, Math.PI]])
          for (let i = 0; i <= k; i++) { const t = a0 + (i / k) * (Math.PI / 2); pts.push(new THREE.Vector2(cx + r * Math.cos(t), cy + r * Math.sin(t))); }
        return new THREE.Shape(pts);
      };
      const hub = new THREE.ExtrudeGeometry(rrShape(0.2, 0.15, 0.05), { depth: 0.04, bevelEnabled: true, bevelThickness: 0.014, bevelSize: 0.012, bevelSegments: 2, curveSegments: 4 });
      hub.translate(0, -0.012, -0.07);
      wb.add(hub, m.hub);
      const lg = lettering('IVECO', 0.024, 0.004);
      lg.rotateY(Math.PI);
      wb.add(lg, m.logo, 0, 0.0, -0.086);
      // silberner U-Bogen um die Unterseite der Prallplatte
      const u = [];
      for (let i = 0; i <= 14; i++) {
        const t = Math.PI + (i / 14) * Math.PI;
        u.push([Math.cos(t) * 0.118, -0.03 + Math.sin(t) * 0.075, -0.074]);
      }
      wb.tube(m.chrome, 0.006, [[-0.118, 0.02, -0.074], ...u, [0.118, 0.02, -0.074]], 6);
      // Querspeichen mit Tastenfeldern
      for (const sx of [-1, 1]) {
        wb.box(m.wheel, 0.14, 0.055, 0.03, sx * 0.165, 0.0, -0.03);
        wb.rbox(KB, 0.07, 0.055, 0.014, 0.01, sx * 0.16, 0.004, -0.05);
        for (const [bx, by] of [[-0.016, 0.014], [0.016, 0.014], [-0.016, -0.012], [0.016, -0.012]])
          wb.box(m.dashLow, 0.022, 0.018, 0.008, sx * 0.16 + bx, 0.004 + by, -0.059);
        // silberne Einfassung des Tastenfelds
        wb.tube(m.chrome, 0.003, [[sx * 0.122, 0.034, -0.058], [sx * 0.2, 0.034, -0.058], [sx * 0.2, -0.026, -0.058], [sx * 0.122, -0.026, -0.058]], 5);
      }
      // untere Speichen
      for (const sx of [-1, 1]) {
        const ax = sx * 0.07, ay = -0.09, bx = sx * 0.1, by = -0.213;
        const len = Math.hypot(bx - ax, by - ay), rz = Math.atan2(by - ay, bx - ax) - Math.PI / 2;
        wb.box(m.wheel, 0.04, len, 0.026, (ax + bx) / 2, (ay + by) / 2, -0.03, 0, 0, rz);
      }
      wb.build(sw);
    }
    const col1 = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.05, 0.42, 8), m.btn);
    col1.position.set(0.72, 1.115, 5.42);
    col1.rotation.x = -0.57;
    ch.add(col1);
    const colShroud = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.075, 0.16, 10), m.dashTop);
    colShroud.position.set(0.72, 1.17, 5.39);
    colShroud.rotation.x = -0.57;
    ch.add(colShroud);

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
        // Flügel: oben großes Glas, schwarzer Querholm, unten Glas bis knapp über den Boden
        const yTop = WT - 0.08, yMid = 1.08, yLow = FLOOR + 0.2;
        lp.box(m.sideGlass, 0.016, yTop - yMid - 0.05, w - 0.08, 0, (yTop + yMid + 0.05) / 2, 0);
        lp.box(m.sideGlass, 0.016, yMid - 0.05 - yLow, w - 0.08, 0, (yMid - 0.05 + yLow) / 2, 0);
        lp.box(G, 0.045, WT - FLOOR - 0.04, 0.045, 0, (WT + FLOOR) / 2, w / 2 - 0.022);
        lp.box(G, 0.045, WT - FLOOR - 0.04, 0.045, 0, (WT + FLOOR) / 2, -(w / 2 - 0.022));
        lp.box(G, 0.045, 0.07, w, 0, WT - 0.05, 0);
        lp.box(G, 0.045, 0.1, w, 0, yMid, 0); // Querholm
        lp.box(G, 0.045, 0.18, w, 0, FLOOR + 0.1, 0); // Trittschutz
        lp.box(MATS.steel, 0.05, 0.035, w - 0.06, 0.004, FLOOR + 0.13, 0); // Stoßleiste
        // Gummidichtung an der Schließkante, über die ganze Höhe
        lp.box(MATS.rubber, 0.05, WT - FLOOR - 0.1, 0.03, 0.002, (WT + FLOOR) / 2, -s * (w / 2 + 0.004));
        for (const y of [yTop, yMid + 0.05, yMid - 0.05, yLow]) lp.box(MATS.rubber, 0.03, 0.012, w - 0.08, 0.004, y, 0);
        // Haltegriffe innen + Notentriegelung außen
        lp.tube(MATS.steel, 0.016, [[0.06, 0.85, -s * (w / 2 - 0.1)], [0.06, 1.95, -s * (w / 2 - 0.1)]], 6);
        lp.box(MATS.steel, 0.012, 0.05, 0.12, -0.03, yMid, -s * (w / 2 - 0.12));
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
    // Räder hängen nicht an der Karosserie, sondern am Achsrahmen: die Karosserie federt darüber
    this.wheels = [];
    this.steerWheels = [];
    const ax = (this.axleG = new THREE.Group());
    this.root.add(ax);
    for (const sx of [-1, 1]) {
      const w = busWheel(0.28, true, sx);
      w.position.set(sx * 1.08, WR, AXF);
      w.userData.base = { x: sx * 1.08, front: true, side: sx };
      ax.add(w);
      this.wheels.push(w);
      this.steerWheels.push(w);
      for (const x of [1.05, 0.76]) {
        const r = busWheel(0.27, x > 1, sx);
        r.position.set(sx * x, WR, AXR);
        r.userData.base = { x: sx * x, front: false, side: sx };
        ax.add(r);
        this.wheels.push(r);
      }
    }
    this.wheelR = WR;
    this.cabEye = new THREE.Vector3(0.72, 1.95, 5.0);
  }

  drawDash() {
    // Kombiinstrument: Rundtacho links, 7-Zoll-Farbdisplay in der Mitte, Drehzahlmesser rechts
    const g = this.dashCanvas.getContext('2d');
    const kmh = Math.abs(this.speed) * 3.6;
    g.fillStyle = '#050608';
    g.fillRect(0, 0, 512, 208);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const dial = (cx, cy, r, max, step, val, label) => {
      g.fillStyle = '#0b0d10';
      g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill();
      g.strokeStyle = '#30353b'; g.lineWidth = 3; g.stroke();
      const a0 = Math.PI * 0.75, a1 = Math.PI * 2.25;
      g.strokeStyle = '#e8edf2'; g.fillStyle = '#e8edf2';
      g.font = `bold ${Math.round(r * 0.17)}px Arial, sans-serif`;
      for (let v = 0; v <= max + 1e-6; v += step / 2) {
        const a = a0 + ((a1 - a0) * v) / max, major = Math.abs(v / step - Math.round(v / step)) < 0.01;
        const r0 = r * (major ? 0.79 : 0.86);
        g.lineWidth = major ? 3 : 1.5;
        g.beginPath(); g.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); g.lineTo(cx + Math.cos(a) * r * 0.93, cy + Math.sin(a) * r * 0.93); g.stroke();
        if (major) g.fillText(String(v), cx + Math.cos(a) * r * 0.63, cy + Math.sin(a) * r * 0.63);
      }
      g.font = `${Math.round(r * 0.13)}px Arial, sans-serif`;
      g.fillStyle = '#9aa4ae';
      g.fillText(label, cx, cy + r * 0.42);
      const a = a0 + (a1 - a0) * clamp(val / max, 0, 1);
      g.strokeStyle = '#ff6a1a'; g.lineWidth = 4;
      g.beginPath(); g.moveTo(cx - Math.cos(a) * r * 0.12, cy - Math.sin(a) * r * 0.12); g.lineTo(cx + Math.cos(a) * r * 0.86, cy + Math.sin(a) * r * 0.86); g.stroke();
      g.fillStyle = '#1c1e21';
      g.beginPath(); g.arc(cx, cy, r * 0.1, 0, Math.PI * 2); g.fill();
    };
    dial(98, 104, 94, 120, 20, kmh, 'km/h');
    dial(430, 108, 74, 25, 5, this.engRpm / 100, 'x100 1/min');
    // Farbdisplay
    const tx = 200, tw = 146;
    const grd = g.createLinearGradient(0, 16, 0, 192);
    grd.addColorStop(0, '#0f2a42'); grd.addColorStop(1, '#061019');
    g.fillStyle = grd;
    g.fillRect(tx, 16, tw, 176);
    g.strokeStyle = '#3f8cc9'; g.lineWidth = 3;
    g.beginPath(); g.moveTo(tx + 14, 176); g.lineTo(tx + 34, 66); g.stroke();
    g.beginPath(); g.moveTo(tx + 58, 176); g.lineTo(tx + 44, 66); g.stroke();
    g.fillStyle = 'rgba(80,170,255,0.25)';
    g.beginPath(); g.moveTo(tx + 16, 176); g.lineTo(tx + 35, 66); g.lineTo(tx + 43, 66); g.lineTo(tx + 56, 176); g.fill();
    const gear = this.speed < -0.05 ? 'R' : this.parked ? 'N' : 'D';
    g.fillStyle = '#ffffff'; g.font = 'bold 46px Arial, sans-serif';
    g.fillText(gear, tx + 102, 84);
    if (gear === 'D') { g.font = 'bold 16px Arial, sans-serif'; g.fillStyle = '#8fd0ff'; g.fillText(String(this.gear + 1), tx + 128, 66); }
    g.fillStyle = '#ffffff'; g.font = 'bold 26px Arial, sans-serif';
    g.fillText(String(Math.round(kmh)), tx + 102, 134);
    g.font = '11px Arial, sans-serif'; g.fillStyle = '#8aa0b4';
    g.fillText('km/h', tx + 102, 154);
    const open = this.doorT > 0.02;
    g.fillStyle = open ? '#ffb21a' : '#1b2b3b';
    g.fillRect(tx + 6, 22, 36, 15);
    g.fillStyle = open ? '#1a1000' : '#5a6a7a'; g.font = 'bold 10px Arial, sans-serif';
    g.fillText('TÜR', tx + 24, 30);
    const d = new Date();
    g.fillStyle = '#cfd8e0'; g.font = '12px Arial, sans-serif';
    g.fillText(`${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`, tx + tw - 22, 30);
    g.fillText('+18 °C', tx + tw - 26, 180);
    // Kontrollleuchten über den Rundinstrumenten
    if (this.parked) {
      g.strokeStyle = '#ff3020'; g.lineWidth = 2;
      g.beginPath(); g.arc(186, 22, 9, 0, Math.PI * 2); g.stroke();
      g.fillStyle = '#ff3020'; g.font = 'bold 11px Arial, sans-serif'; g.fillText('P', 186, 23);
    }
    g.fillStyle = '#2fd060';
    g.beginPath(); g.moveTo(364, 22); g.lineTo(374, 16); g.lineTo(374, 28); g.fill();
    this.dashTex.needsUpdate = true;
  }

  controls() {
    return {
      left: { up: 'Gas', down: 'Bremse/Rück', left: 'Lenken L', right: 'Lenken R' },
      right: { up: '', down: '', left: '', right: '' },
      buttons: [
        { id: 'doors', label: this.doorsOpen ? 'Türen zu' : 'Türen auf', hint: 'Druckluft' },
        ...(this.stuckT > 2.5 ? [{ id: 'free', label: 'Befreien', hint: 'Abschleppen' }] : []),
      ],
    };
  }
  // Abschlepphilfe: setzt den festsitzenden Bus an die letzte Stelle zurück, an der er sauber stand
  free() {
    const h = this.goodPos;
    let p = null;
    for (let i = h.length - 1; i >= 0; i--) {
      if (Math.hypot(h[i].x - this.pos.x, h[i].z - this.pos.z) > 8) { p = h[i]; break; }
    }
    if (!p) p = { x: this.pos.x - Math.sin(this.yaw) * 12, z: this.pos.z - Math.cos(this.yaw) * 12, yaw: this.yaw };
    this.pos.x = p.x; this.pos.z = p.z; this.yaw = p.yaw;
    this.speed = 0; this.steer = 0; this.stuckT = 0; this.belly = 0;
    this.susp.init = false;
    this.goodPos.length = 0;
    this.world.ui.toast('Abgeschleppt – der Bus steht wieder auf festem Grund.', 'info');
  }
  onButton(id) {
    if (id === 'free') { this.free(); return true; }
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
    this.shiftT = Math.max(0, this.shiftT - dt);
    const prevSp = this.speed;
    this.busDrive(dt, thr, st);
    this.updateGround(dt);
    this.updateBody(dt);
    // Getriebe ZF 6-Gang: Motordrehzahl aus Geschwindigkeit (bei durchdrehenden Rädern höher), Wandler im 1. Gang
    const v = Math.abs(this.speed) + this.spin * 4;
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
    // Räder (Antrieb hinten dreht bei Schlupf schneller), Lenkrad
    const vr = this.speed + Math.sign(thr || this.speed) * this.spin * 4;
    for (const w of this.wheels) w.userData.spin.rotation.x += ((w.userData.base.front ? this.speed : vr) * dt) / WR;
    // Ackermann: das kurveninnere Rad schlägt stärker ein
    const t = Math.tan(this.steer), wb = AXF - AXR;
    for (const w of this.steerWheels) w.rotation.y = Math.atan(t / (1 - (w.userData.base.x * t) / wb));
    this.steerWheelG.rotation.z = -this.steer * 6;
    // Anzeige im Cockpit
    this.dashT -= dt;
    if (this.active && this.dashT <= 0) { this.dashT = 0.2; this.drawDash(); }
    this.load = clamp(thr > 0 ? thr * (this.shiftT > 0 ? 0.3 : 1) : 0, 0, 1);
    this.updateCommon(dt, (this.engRpm - IDLE) / (RMAX - IDLE));
  }

  // Längs- und Querdynamik. Antrieb Hinterachse (Cursor 9, 265 kW, Wandler-Automatik), Grip je Untergrund,
  // ABS-Bremse, Haltestellenbremse, Lenken nach dem Fahrradmodell um die Hinterachse.
  busDrive(dt, thr, st) {
    const v = this.speed, av = Math.abs(v);
    const sl = this.pitchSlope || 0, cosS = 1 / Math.sqrt(1 + sl * sl), sinS = sl * cosS;
    const fc = this.fc, rc = this.rc, muF = this.muF, muR = this.muR;
    const mud = clamp((this.sinkD || 0) / 0.35, 0, 1);
    const water = this.waterDrag();
    // Servolenkung: voller Einschlag (innen ~58°, Wendekreis ~21,5 m) nur bei Schritttempo
    const vs = Math.max(0, av - 1.5);
    const lim = 0.88 / (1 + (vs * vs) / 55);
    this.steer = approach(this.steer, -st * lim, dt * this.steerRate);
    // Antrieb
    const shiftF = this.shiftT > 0 ? 0.3 : 1;
    let aDrive = 0, aBrake = 0;
    if (thr > 0.05) {
      // Wandler + 1. Gang: am Berg mehr Zugkraft, sonst sanftes Anfahren; oben begrenzt die Leistung
      if (v < -0.15) aBrake = 6.0 * thr;
      else if (v < this.maxSpeed) aDrive = thr * Math.min(2.0 + Math.max(0, GRAV * sinS) * 0.9, 4.0, 18 / Math.max(av, 0.1)) * shiftF;
    } else if (thr < -0.05) {
      if (v > 0.15) aBrake = 6.0 * -thr;
      else if (v > -this.revSpeed) aDrive = thr * 1.3;
    }
    // Achslast hinten mit Gewichtsverlagerung (bergauf, beim Anfahren mehr)
    const rearShare = clamp(0.62 + 0.18 * (sinS + this.ax / GRAV), 0.4, 0.85);
    const tract = muR * GRAV * cosS * rearShare * rc;
    let spin = 0;
    if (Math.abs(aDrive) > tract) {
      spin = (Math.abs(aDrive) - tract) / Math.abs(aDrive);
      aDrive = Math.sign(aDrive) * tract;
    }
    // Bremsen mit ABS: nie mehr, als der Grip hergibt
    const brakeMax = GRAV * cosS * (0.38 * muF * fc + 0.62 * muR * rc);
    if (Math.abs(thr) < 0.05) aBrake = av < 0.6 ? 9 : 0.55; // Retarder beim Rollen, Bremse hält im Stand
    if (this.doorT > 0.02) aBrake = 9; // Haltestellenbremse
    aBrake = Math.min(aBrake, brakeMax);
    // Widerstände: Rollen (Untergrund, Spurrillen im Matsch), Luft, Wasser, Aufsetzen
    const res = (0.011 + this.rollRes + 0.3 * mud) * GRAV * cosS + water * 3 + 0.00024 * v * v + aBrake + this.belly * 0.6 * GRAV;
    const push = aDrive - GRAV * sinS;
    let nv;
    if (av < 0.03) nv = Math.abs(push) <= res ? 0 : v + (push - Math.sign(push) * res) * dt;
    else {
      nv = v + (push - Math.sign(v) * res) * dt;
      if (Math.sign(nv) !== Math.sign(v) && Math.abs(push) <= res) nv = 0;
    }
    this.ax = damp(this.ax, (nv - v) / dt, 10, dt);
    this.speed = nv;
    this.spin = damp(this.spin, spin * (Math.abs(thr) > 0.05 ? 1 : 0), 8, dt);
    // Gierrate um die Hinterachse; Seitenführung begrenzt (Untersteuern), Vorderachse in der Luft lenkt kaum
    let yawRate = (nv * Math.tan(this.steer)) / this.wheelbase;
    const ayMax = muF * GRAV * 0.92 * (0.3 + 0.7 * fc);
    this.slide = 0;
    if (Math.abs(nv * yawRate) > ayMax) {
      this.slide = 1 - ayMax / Math.abs(nv * yawRate);
      yawRate = (Math.sign(yawRate) * ayMax) / Math.max(Math.abs(nv), 0.1);
    }
    yawRate *= 0.15 + 0.85 * fc;
    this.ay = damp(this.ay, nv * yawRate, 8, dt);
    this.applyMove(dt, nv, yawRate);
    this.groundWork(dt, nv, yawRate, thr * (1 + 2 * this.spin));
    // durchdrehende Räder schleudern Dreck, aufsetzender Unterboden kratzt
    if (this.spin > 0.15 && rc > 0.2) {
      this.spinFxT = (this.spinFxT || 0) - dt;
      if (this.spinFxT <= 0) {
        this.spinFxT = 0.08;
        const c = Math.cos(this.yaw), s = Math.sin(this.yaw), back = thr > 0 ? -1 : 1;
        const colr = muR > 0.75 ? 0x9a9a98 : muR > 0.45 ? 0x7a6448 : 0x4a3626;
        for (const sx of [-1, 1]) {
          const lz = AXR + back * 0.7, lx = sx * XWR;
          const x = this.pos.x + s * lz + c * lx, z = this.pos.z + c * lz - s * lx;
          this.world.effects.dust(x, this.pos.y + 0.3, z, 1, colr, 0.5 + this.spin * 0.8);
        }
      }
    }
    if (this.belly > 0.05 && av > 0.3) {
      this.world.audio.shot('scrape', Math.min(1, this.belly + av * 0.15), 0.35);
      this.scrFxT = (this.scrFxT || 0) - dt;
      if (this.scrFxT <= 0 && this.bellyPt) {
        this.scrFxT = 0.1;
        this.world.effects.dust(this.bellyPt.x, this.bellyPt.y + 0.1, this.bellyPt.z, 1, 0x8a7a66, 0.7);
      }
    }
    if (this.belly > 0.5 && av < 0.2 && Math.abs(thr) > 0.3) {
      const now = performance.now();
      if (now - (this.bellyWarnT || 0) > 6000) { this.bellyWarnT = now; this.world.ui.toast('Der Bus sitzt auf – die Antriebsräder haben keinen Halt mehr.', 'warn'); }
    }
    // festgefahren (aufgesetzt oder im Matsch)? Nach ein paar Sekunden gibt es die Abschlepphilfe
    const stuck = Math.abs(this.speed) < 0.3 && Math.abs(thr) > 0.3 && (this.belly > 0.3 || this.spin > 0.5 || (this.sinkD || 0) > 0.2);
    this.stuckT = stuck ? this.stuckT + dt : Math.max(0, this.stuckT - dt * 0.5);
    this.goodT -= dt;
    if (this.goodT <= 0 && this.belly === 0 && this.fc > 0.9 && this.rc > 0.9 && this.spin < 0.1 && av > 0.5 && this.wadeD < 0.05) {
      this.goodT = 0.5;
      this.goodPos.push({ x: this.pos.x, z: this.pos.z, yaw: this.yaw });
      if (this.goodPos.length > 60) this.goodPos.shift();
    }
  }

  // Bodenkontakt über die echten Radaufstandspunkte. Setzt Front, Heck oder Bauch auf, kippt der Rahmen
  // um die andere Achse: die Räder hängen in der Luft und verlieren Zugkraft.
  updateGround(dt) {
    const c = Math.cos(this.yaw), s = Math.sin(this.yaw);
    const maxY = this.pos.y + 0.8;
    const T = this.world.terrain;
    const gAt = (lx, lz) => this.groundAt(this.pos.x + s * lz + c * lx, this.pos.z + c * lz - s * lx, maxY);
    const muAt = (lx, lz, g) => {
      const x = this.pos.x + s * lz + c * lx, z = this.pos.z + c * lz - s * lx;
      return g > T.height(x, z) + 0.05 ? 0.8 : T.gripAt(x, z);
    };
    const FL = gAt(XWF, AXF), FR = gAt(-XWF, AXF), RL = gAt(XWR, AXR), RR = gAt(-XWR, AXR);
    this.muF = (muAt(XWF, AXF, FL) + muAt(-XWF, AXF, FR)) / 2;
    this.muR = (muAt(XWR, AXR, RL) + muAt(-XWR, AXR, RR)) / 2;
    this.rollRes = Math.max(0, 0.82 - (this.muF + this.muR) / 2) * 0.09;
    const wb = AXF - AXR;
    let sf = ((FL + FR) / 2 - (RL + RR) / 2) / wb;
    let sl = ((FL - FR) / (2 * XWF) + (RL - RR) / (2 * XWR)) / 2;
    let y0 = (RL + RR) / 2 + sf * -AXR;
    // Aufsetzen: Unterboden darf nicht in den Boden
    let pen = 0, best = 0;
    for (let it = 0; it < 2; it++) {
      for (const [bx, cl, bz] of BELLY) {
        const g = gAt(bx, bz);
        const d = g - (y0 + sf * bz + sl * bx + cl);
        if (d <= 0.002) continue;
        if (it === 0) {
          pen += d;
          if (d > best) { best = d; (this.bellyPt || (this.bellyPt = new THREE.Vector3())).set(this.pos.x + s * bz + c * bx, g, this.pos.z + c * bz - s * bx); }
        }
        if (bz > AXF) { sf += d / (bz - AXR); y0 += (d * -AXR) / (bz - AXR); } // kippt um die Hinterachse
        else if (bz < AXR) { sf -= d / (AXF - bz); y0 += (d * AXF) / (AXF - bz); } // kippt um die Vorderachse
        else y0 += d; // Bauch: hebt den ganzen Bus an
      }
    }
    sf = clamp(sf, -0.9, 0.9);
    sl = clamp(sl, -0.9, 0.9);
    const S = this.susp;
    if (!S.init) { S.y = y0; S.sf = sf; S.sl = sl; S.init = true; }
    const k = 170, d = 20;
    if (S.y < y0) {
      S.vy += (k * (y0 - S.y) - d * S.vy) * dt;
      if (S.y < y0 - 0.2) { S.y = y0 - 0.2; S.vy = Math.max(S.vy, 0); }
    } else {
      S.vy -= GRAV * dt;
      S.vy += (k * (y0 - S.y) * 0.3 - d * S.vy * 0.3) * dt;
    }
    S.y += S.vy * dt;
    if (S.y < y0 - 0.02 && S.vy < 0) S.vy *= 0.5;
    S.vsf += (k * 0.8 * (sf - S.sf) - d * S.vsf) * dt;
    S.vsl += (k * 0.8 * (sl - S.sl) - d * S.vsl) * dt;
    S.sf += S.vsf * dt;
    S.sl += S.vsl * dt;
    this.pos.y = S.y;
    // Räder folgen dem Boden (Federweg), hängende Räder verlieren Last
    const ph = (lx, lz) => S.y + S.sf * lz + S.sl * lx;
    const hang = (g, lx, lz) => ph(lx, lz) - g;
    const hF = [hang(FL, XWF, AXF), hang(FR, -XWF, AXF)], hR = [hang(RL, XWR, AXR), hang(RR, -XWR, AXR)];
    const con = (h) => clamp(1 - (h - 0.02) / 0.1, 0, 1);
    this.fc = (con(hF[0]) + con(hF[1])) / 2;
    this.rc = (con(hR[0]) + con(hR[1])) / 2;
    for (const w of this.wheels) {
      const b = w.userData.base, h = b.front ? hF[b.side > 0 ? 0 : 1] : hR[b.side > 0 ? 0 : 1];
      w.position.y = WR - clamp(h, -0.08, 0.1);
    }
    // Last, die den Rädern fehlt, trägt der Unterboden (schleift)
    this.belly = pen > 0.002 ? clamp(1 - (0.38 * this.fc + 0.62 * this.rc) + pen * 2, 0, 1) : 0;
    // Orientierung des Achsrahmens
    const fx = s, fz = c, lx = c, lz = -s;
    _pv.set(0, 1, 0).addScaledVector(_pv2.set(lx, 0, lz), -S.sl).addScaledVector(_pv2.set(fx, 0, fz), -S.sf).normalize();
    this.up.copy(_pv);
    const fwd = _pv.set(fx, 0, fz);
    const left = _pv2.crossVectors(this.up, fwd).normalize();
    fwd.crossVectors(left, this.up).normalize();
    this.fwd.copy(fwd);
    const mb = this._mb || (this._mb = new THREE.Matrix4());
    mb.makeBasis(left, this.up, fwd);
    this.root.quaternion.setFromRotationMatrix(mb);
    this.root.position.copy(this.pos);
    this.tilt = Math.acos(clamp(this.up.y, -1, 1));
    this.pitchSlope = S.sf;
  }

  // Luftfederung: Karosserie wankt in Kurven nach außen, nickt beim Bremsen/Anfahren, senkt sich an der
  // Haltestelle rechts ab (Kneeling). Feder-Dämpfer je Freiheitsgrad, Drehpunkt in Achsmitte.
  updateBody(dt) {
    const B = this.body;
    const kneelT = this.doorsOpen && Math.abs(this.speed) < 0.1 ? 1 : 0;
    const prevK = this.kneel;
    this.kneel = approach(this.kneel, kneelT, dt / 1.8);
    if (prevK === 0 && this.kneel > 0) this.world.audio.shot('air', 0.6, 0.5);
    const kn = smoothstep(0, 1, this.kneel);
    const rT = clamp(this.ay * 0.013, -0.06, 0.06) + kn * 0.032;
    const pT = clamp(-this.ax * 0.006, -0.035, 0.035);
    const hT = -kn * 0.035 - this.belly * 0.02;
    const spring = (x, vx, tgt, w, z) => vx + (w * w * (tgt - x) - 2 * z * w * vx) * dt;
    B.vr = spring(B.r, B.vr, rT, 5.5, 0.4); B.r += B.vr * dt;
    B.vp = spring(B.p, B.vp, pT, 6.5, 0.5); B.p += B.vp * dt;
    // Stöße vom Achsrahmen schaukeln die Karosserie leicht nach
    B.vh = spring(B.h, B.vh, hT, 8, 0.35) - this.susp.vy * 0.4 * dt * 8; B.h += B.vh * dt;
    B.h = clamp(B.h, -0.09, 0.07);
    _bq.setFromEuler(_e.set(B.p, 0, B.r));
    const ch = this.chassis;
    ch.quaternion.copy(_bq);
    _pv.set(0, 0.6, (AXF + AXR) / 2);
    _pv2.copy(_pv).applyQuaternion(_bq);
    ch.position.set(_pv.x - _pv2.x, _pv.y - _pv2.y + B.h, _pv.z - _pv2.z);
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
    // Fahrersicht schaukelt mit der Karosserie
    this.chassis.updateMatrixWorld();
    out.copy(this.cabEye).applyMatrix4(this.chassis.matrixWorld);
    look.set(0, -0.1, 1).transformDirection(this.chassis.matrixWorld);
  }
  hud() {
    return [
      ['Tempo', `${(Math.abs(this.speed) * 3.6).toFixed(0)} km/h`, this.speed < -0.1 ? 'rückwärts' : this.parked ? 'steht' : `Gang ${this.gear + 1}/6`],
      ['Motor', `${Math.round(this.engRpm / 10) * 10} U/min`, 'Cursor 9, 360 PS'],
      ['Türen', this.doorT > 0.98 ? 'offen' : this.doorT > 0.02 ? 'bewegen' : 'zu', this.doorT > 0.02 ? (this.kneel > 0.5 ? 'Haltestellenbremse, abgesenkt' : 'Haltestellenbremse') : ''],
      ['Boden', surfName(this.muR, this.sinkD || 0), this.belly > 0.05 ? 'aufgesetzt!' : this.spin > 0.2 ? 'Räder drehen durch' : this.slide > 0.1 ? 'schiebt über die Vorderräder' : `Grip ${Math.round(this.muR * 100)} %`],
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
