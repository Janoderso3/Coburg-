// Detailtexturen für loses Material: Erdkrümel und Kiesel mit Licht und Schatten.
// Die Sonne steht fest (wie in main.js), daher ist die Beleuchtung im Bild schon enthalten.
// Mittelwert jeder Textur ist 0,5 – im Shader mal 2 genommen, ändert sie den Farbton nicht.
import { rng } from './util.js';

const SUN = (() => {
  const x = 0.45, z = 0.35, l = Math.hypot(x, z);
  return [x / l, z / l]; // Richtung zur Sonne in der Bildebene (Bild-y = Welt-z)
})();

function finish(c, size) {
  // Helligkeit auf Mittelwert 128 je Kanal bringen
  const g = c.getContext('2d');
  const img = g.getImageData(0, 0, size, size);
  const d = img.data;
  const sum = [0, 0, 0];
  for (let i = 0; i < d.length; i += 4) { sum[0] += d[i]; sum[1] += d[i + 1]; sum[2] += d[i + 2]; }
  const n = d.length / 4;
  const f = sum.map((s) => (128 * n) / Math.max(1, s));
  for (let i = 0; i < d.length; i += 4) {
    d[i] = Math.min(255, d[i] * f[0]);
    d[i + 1] = Math.min(255, d[i + 1] * f[1]);
    d[i + 2] = Math.min(255, d[i + 2] * f[2]);
    d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.flipY = false;
  t.anisotropy = 4;
  t.encoding = THREE.LinearEncoding;
  return t;
}

// an allen Kanten wiederholen, damit die Kachel nahtlos ist
function wrapped(size, x, y, r, fn) {
  for (const ox of [-size, 0, size]) {
    if (x + ox < -r || x + ox > size + r) continue;
    for (const oy of [-size, 0, size]) {
      if (y + oy < -r || y + oy > size + r) continue;
      fn(x + ox, y + oy);
    }
  }
}

function blob(g, x, y, r, verts, rand, rot = 0, aspect = 1) {
  g.beginPath();
  for (let i = 0; i < verts.length; i++) {
    const a = rot + (i / verts.length) * Math.PI * 2;
    const rr = r * verts[i];
    const px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr * aspect;
    if (i === 0) g.moveTo(px, py); else g.lineTo(px, py);
  }
  g.closePath();
}

let clodTex = null;
// Erdkrümel: unregelmäßige Klumpen (1–10 cm), dunkle Fugen, feine Brösel. Kachel = 2 m.
export function clodTexture() {
  if (clodTex) return clodTex;
  const S = 512;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const r = rng(91);
  g.fillStyle = 'rgb(92,92,92)';
  g.fillRect(0, 0, S, S);
  // feine Körnung im Untergrund
  const img = g.getImageData(0, 0, S, S);
  for (let i = 0; i < img.data.length; i += 4) {
    const v = 80 + r() * 40;
    img.data[i] = img.data[i + 1] = img.data[i + 2] = v;
  }
  g.putImageData(img, 0, 0);
  const clods = [];
  for (let i = 0; i < 1100; i++) {
    const t = r();
    clods.push({ x: r() * S, y: r() * S, rad: 2.5 + 22 * Math.pow(t, 2.4) });
  }
  clods.sort((a, b) => b.rad - a.rad);
  for (const cl of clods) {
    const n = 7 + ((r() * 4) | 0);
    const verts = [];
    for (let i = 0; i < n; i++) verts.push(0.72 + r() * 0.4);
    const rot = r() * 6.28, asp = 0.75 + r() * 0.3;
    const lum = 0.85 + r() * 0.3;
    wrapped(S, cl.x, cl.y, cl.rad * 1.5, (x, y) => {
      // Schlagschatten auf der sonnenabgewandten Seite
      g.fillStyle = 'rgba(0,0,0,0.38)';
      blob(g, x - SUN[0] * cl.rad * 0.35, y - SUN[1] * cl.rad * 0.35, cl.rad * 1.08, verts, r, rot, asp);
      g.fill();
      // Klumpen: zur Sonne hin hell, abgewandt dunkel
      const gr = g.createRadialGradient(x + SUN[0] * cl.rad * 0.4, y + SUN[1] * cl.rad * 0.4, cl.rad * 0.1, x, y, cl.rad * 1.1);
      const hi = Math.round(176 * lum), mid = Math.round(132 * lum), lo = Math.round(84 * lum);
      gr.addColorStop(0, `rgb(${hi},${hi},${hi})`);
      gr.addColorStop(0.55, `rgb(${mid},${mid},${mid})`);
      gr.addColorStop(1, `rgb(${lo},${lo},${lo})`);
      g.fillStyle = gr;
      blob(g, x, y, cl.rad, verts, r, rot, asp);
      g.fill();
    });
    // Brösel auf großen Klumpen
    if (cl.rad > 9) {
      for (let q = 0; q < cl.rad * 0.6; q++) {
        const a = r() * 6.28, d = r() * cl.rad * 0.8, s = 0.8 + r() * 1.8;
        const v = r() < 0.5 ? 60 : 200;
        g.fillStyle = `rgba(${v},${v},${v},0.45)`;
        wrapped(S, cl.x + Math.cos(a) * d, cl.y + Math.sin(a) * d, s, (x, y) => g.fillRect(x, y, s, s));
      }
    }
  }
  clodTex = finish(c, S);
  return clodTex;
}

let pebbleTex = null;
// Kies: dicht gepackte runde Kiesel (1–3 cm) in verschiedenen Gesteinsfarben. Kachel = 1,2 m.
export function pebbleTexture() {
  if (pebbleTex) return pebbleTex;
  const S = 512;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const r = rng(57);
  g.fillStyle = 'rgb(58,56,54)';
  g.fillRect(0, 0, S, S);
  // Gesteinsfarben (Faktor auf den Grundton)
  const tints = [[1, 1, 1], [1.1, 1.02, 0.86], [1.02, 0.9, 0.78], [0.88, 0.94, 1.04], [1.18, 1.16, 1.12], [0.74, 0.72, 0.7], [1.05, 0.98, 0.92]];
  const pebbles = [];
  for (let i = 0; i < 3200; i++) {
    const t = r();
    pebbles.push({ x: r() * S, y: r() * S, rad: 3 + 10 * Math.pow(t, 1.7) });
  }
  pebbles.sort((a, b) => b.rad - a.rad);
  for (const p of pebbles) {
    const n = 9;
    const verts = [];
    for (let i = 0; i < n; i++) verts.push(0.88 + r() * 0.16);
    const rot = r() * 6.28, asp = 0.65 + r() * 0.35;
    const tn = tints[(r() * tints.length) | 0];
    const lum = 0.85 + r() * 0.3;
    const col = (v) => `rgb(${Math.min(255, Math.round(v * tn[0] * lum))},${Math.min(255, Math.round(v * tn[1] * lum))},${Math.min(255, Math.round(v * tn[2] * lum))})`;
    wrapped(S, p.x, p.y, p.rad * 1.5, (x, y) => {
      g.fillStyle = 'rgba(0,0,0,0.45)';
      blob(g, x - SUN[0] * p.rad * 0.3, y - SUN[1] * p.rad * 0.3, p.rad * 1.06, verts, r, rot, asp);
      g.fill();
      const gr = g.createRadialGradient(x + SUN[0] * p.rad * 0.35, y + SUN[1] * p.rad * 0.35 * asp, p.rad * 0.05, x, y, p.rad);
      gr.addColorStop(0, col(196));
      gr.addColorStop(0.6, col(146));
      gr.addColorStop(1, col(96));
      g.fillStyle = gr;
      blob(g, x, y, p.rad, verts, r, rot, asp);
      g.fill();
      // Glanzpunkt
      if (p.rad > 5) {
        g.fillStyle = 'rgba(255,255,255,0.22)';
        g.beginPath();
        g.arc(x + SUN[0] * p.rad * 0.45, y + SUN[1] * p.rad * 0.45 * asp, p.rad * 0.22, 0, 6.29);
        g.fill();
      }
    });
  }
  pebbleTex = finish(c, S);
  return pebbleTex;
}

let grassTex = null;
// Wiese von oben: dichte Halme in hellen und dunklen Grüntönen, dazwischen Schatten. Kachel ≈ 1,2 m.
export function grassTexture() {
  if (grassTex) return grassTex;
  const S = 256;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const r = rng(57);
  g.fillStyle = 'rgb(70,78,60)';
  g.fillRect(0, 0, S, S);
  g.lineCap = 'round';
  for (let i = 0; i < 5200; i++) {
    const x = r() * S, y = r() * S;
    const len = 4 + r() * 11, a = r() * Math.PI * 2;
    const dx = Math.cos(a) * len, dy = Math.sin(a) * len * 0.8;
    // Halme zur Sonne heller
    const lit = 0.5 + 0.5 * Math.max(-1, Math.min(1, (dx * SUN[0] + dy * SUN[1]) / len));
    const v = 95 + r() * 90 + lit * 40;
    const yel = r() < 0.12 ? 30 : 0;
    g.strokeStyle = `rgb(${Math.round(v * 0.86 + yel)},${Math.round(v)},${Math.round(v * 0.62)})`;
    g.lineWidth = 0.8 + r() * 1.3;
    wrapped(S, x, y, 16, (px, py) => {
      g.beginPath();
      g.moveTo(px, py);
      g.quadraticCurveTo(px + dx * 0.5 + (r() - 0.5) * 3, py + dy * 0.5, px + dx, py + dy);
      g.stroke();
    });
  }
  grassTex = finish(c, S);
  return grassTex;
}

let rockTex = null;
// Fels: kantige Platten mit Rissen, leichter Schichtung und Flechten. Kachel ≈ 4 m (seitlich projiziert).
export function rockTexture() {
  if (rockTex) return rockTex;
  const S = 256;
  const c = document.createElement('canvas');
  c.width = c.height = S;
  const g = c.getContext('2d');
  const r = rng(313);
  // gebrochenes Gestein: Voronoi-Flächen mit je eigener Neigung zur Sonne, dunkle Klüfte an den Rändern
  const seeds = [];
  for (let q = 0; q < 46; q++) {
    // leicht waagrecht gestreckt (Schichtung)
    const nx = r() - 0.5, ny = (r() - 0.5) * 0.6, nl = Math.hypot(nx, ny, 0.5);
    seeds.push({ x: r() * S, y: r() * S, lit: 0.78 + 0.5 * ((nx * SUN[0] + ny * SUN[1]) / nl + 0.3) * 0.8 + (r() - 0.5) * 0.12, tint: 0.96 + r() * 0.08 });
  }
  const img = g.createImageData(S, S);
  for (let y = 0; y < S; y++) {
    for (let x = 0; x < S; x++) {
      let d1 = 1e9, d2 = 1e9, best = null;
      for (const sd of seeds) {
        let dx = Math.abs(x - sd.x), dy = Math.abs(y - sd.y);
        if (dx > S / 2) dx = S - dx;
        if (dy > S / 2) dy = S - dy;
        const d = dx * dx * 0.55 + dy * dy * 1.6;
        if (d < d1) { d2 = d1; d1 = d; best = sd; } else if (d < d2) d2 = d;
      }
      const edge = Math.sqrt(d2) - Math.sqrt(d1);
      const crack = edge < 1.4 ? 0.35 : edge < 3 ? 0.7 : 1;
      const grain = 0.9 + r() * 0.2;
      const v = 128 * best.lit * crack * grain;
      const i = (y * S + x) * 4;
      img.data[i] = v * 1.02 * best.tint; img.data[i + 1] = v; img.data[i + 2] = v * 0.95;
      img.data[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  // Flechten und Moos in Flecken
  for (let q = 0; q < 140; q++) {
    const x = r() * S, y = r() * S, rad = 1 + r() * 3.5;
    const lich = r() < 0.6;
    g.fillStyle = lich ? `rgba(200,196,160,${0.2 + r() * 0.25})` : `rgba(90,110,60,${0.2 + r() * 0.25})`;
    wrapped(S, x, y, rad, (px, py) => { g.beginPath(); g.arc(px, py, rad, 0, 6.29); g.fill(); });
  }
  rockTex = finish(c, S);
  return rockTex;
}

// Shader-Bausteine für das Gelände (MeshLambertMaterial): Detail je nach losem Material
export const DETAIL_VS_DECL = `
attribute vec3 loose;
varying vec3 vLoose;
varying vec3 vTW;
varying vec3 vTN;`;
export const DETAIL_VS = `
vLoose = loose;
vTW = (modelMatrix * vec4(transformed, 1.0)).xyz;
vTN = normal;`;
export const DETAIL_FS_DECL = `
uniform sampler2D uClod;
uniform sampler2D uPebble;
uniform sampler2D uGrass;
uniform sampler2D uRock;
uniform vec3 uWall;
uniform sampler2D uWet;
uniform vec4 uWetMap; // halbe Kartengröße, 1/Zellgröße, Zellen, an/aus
varying vec3 vLoose;
varying vec3 vTW;
varying vec3 vTN;`;
export const DETAIL_FS = `
vec3 an = abs(normalize(vTN));
// gewachsener Hang (z >= 1): Farbe bleibt wie berechnet, z - 1 = Anteil Fels
float natural = step(0.5, vLoose.z);
float rockW = clamp(vLoose.z - 1.0, 0.0, 1.0);
// steile Grubenwand: Grasfarbe der Oberkante nicht die Wand hinunterziehen
float steep = smoothstep(0.8, 0.5, an.y) * (1.0 - natural);
float wallW = max(vLoose.x, steep * 0.7);
if (steep > 0.0) {
  float green = clamp((vColor.g - vColor.r) * 20.0, 0.0, 1.0);
  diffuseColor.rgb = mix(diffuseColor.rgb, uWall * texelColor.rgb, steep * green);
}
if (wallW > 0.01) {
  vec3 wt = an * an; wt *= wt;
  wt /= (wt.x + wt.y + wt.z);
  vec3 P = vTW;
  vec3 cl = texture2D(uClod, P.xz * 0.5).rgb * wt.y;
  vec3 pb = texture2D(uPebble, P.xz * 0.83).rgb * wt.y;
  if (wt.y < 0.97) {
    cl += texture2D(uClod, vec2(P.x, -P.y) * 0.5).rgb * wt.z + texture2D(uClod, vec2(P.z, -P.y) * 0.5).rgb * wt.x;
    pb += texture2D(uPebble, vec2(P.x, -P.y) * 0.83).rgb * wt.z + texture2D(uPebble, vec2(P.z, -P.y) * 0.83).rgb * wt.x;
  }
  // zweite, gröbere Lage gegen sichtbare Wiederholung
  float big = texture2D(uClod, P.xz * 0.137 + vec2(0.31, 0.77)).g;
  vec3 det = mix(cl, pb, vLoose.y) * 2.0 * (0.82 + 0.36 * big);
  diffuseColor.rgb *= mix(vec3(1.0), det, wallW);
}
// Fels an steilen Bergflanken: seitlich projizierte Gesteinsstruktur
if (rockW > 0.01) {
  vec3 wt = an * an; wt *= wt;
  wt /= (wt.x + wt.y + wt.z);
  vec3 P = vTW;
  vec3 rk = texture2D(uRock, P.xz * 0.13).rgb * wt.y
    + texture2D(uRock, vec2(P.x, -P.y) * 0.16).rgb * wt.z
    + texture2D(uRock, vec2(P.z, -P.y) * 0.16 + 0.37).rgb * wt.x;
  float camR = length(cameraPosition - vTW);
  float fade = 1.0 - smoothstep(60.0, 140.0, camR) * 0.6;
  diffuseColor.rgb *= mix(vec3(1.0), rk * 2.0, rockW * fade);
}
// Wiese: Halmstruktur (nur auf grünem, unberührtem Boden), in der Ferne ausgeblendet gegen Flimmern
{
  float gw = clamp((vColor.g - vColor.r) * 14.0 - 0.15, 0.0, 1.0) * (1.0 - wallW) * (1.0 - steep);
  float camD = length(cameraPosition - vTW);
  gw *= 1.0 - smoothstep(30.0, 70.0, camD) * 0.75;
  if (gw > 0.01) {
    vec3 g1 = texture2D(uGrass, vTW.xz * 0.83).rgb;
    vec3 g2 = texture2D(uGrass, vTW.xz * 0.29 + vec2(0.37, 0.11)).rgb;
    float patchy = texture2D(uClod, vTW.xz * 0.061).g;
    vec3 det = mix(g1, g2, 0.35) * 2.0 * (0.86 + 0.28 * patchy);
    diffuseColor.rgb *= mix(vec3(1.0), det, gw);
  }
}
// nasser Boden ist dunkler (Ufer, Matsch, überflutete Wiese)
if (uWetMap.w > 0.5) {
  vec2 wuv = ((vTW.xz + uWetMap.x) * uWetMap.y + 0.5) / uWetMap.z;
  float wet = texture2D(uWet, wuv).r;
  float gr = clamp((vColor.g - vColor.r) * 20.0, 0.0, 1.0);
  diffuseColor.rgb *= 1.0 - wet * mix(0.42, 0.18, gr);
}`;

// Material für Ladung in Löffel, Schaufel und Mulde: dieselben Krümel bzw. Kiesel wie am Boden
export function looseMaterial(color) {
  const m = new THREE.MeshLambertMaterial({ color });
  const peb = { value: 0 };
  m.userData.peb = peb;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uClod = { value: clodTexture() };
    sh.uniforms.uPebble = { value: pebbleTexture() };
    sh.uniforms.uPeb = peb;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vLP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLP = position;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D uClod;\nuniform sampler2D uPebble;\nuniform float uPeb;\nvarying vec3 vLP;')
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec3 c = texture2D(uClod, vLP.xz * 0.5 + vLP.y * 0.13).rgb;
  vec3 p = texture2D(uPebble, vLP.xz * 0.83 + vLP.y * 0.21).rgb;
  diffuseColor.rgb *= mix(c, p, uPeb) * 2.0;
}`);
  };
  return m;
}
// Kiesel statt Krümel für Kies und Fräsgut
export function setLooseKind(mat, isPebble) {
  if (mat.userData.peb) mat.userData.peb.value = isPebble ? 1 : 0;
}
