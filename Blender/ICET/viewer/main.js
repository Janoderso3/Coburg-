// 3D-Betrachter für den ICE T, Baureihe 411 (three.js). Lädt die GLB aus ../modelle, spielt die eingebauten Bewegungen, schaltet Lichter, Anzeigen und den
// Streifen am Kopf und fährt in beide Richtungen über einen geschlossenen Gleisring: Jedes Drehgestell folgt dem Gleis, jeder Wagen seinen zwei
// Drehgestellen, und im Bogen neigen sich die Kästen je nach Tempo bis 8 Grad nach innen. Drinnen neigt sich die Kamera mit. Alle Geräusche stecken in
// der GLB (KHR_audio_emitter), abgespielt werden sie mit zugklang.js.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { Zugklang, klangdaten } from "../../Dosto/ton/zugklang.js";

const el = (id) => document.getElementById(id);
const MODELL = window.ICET_MODELL || { datei: "../modelle/br411_coburg.glb" };          // { datei, bytes }
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;               // hält Weiß, Rot und Grün farbtreu
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;                          // nur neu rechnen, wenn sich etwas bewegt
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 4000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxDistance = 900;

// ------------------------------------------------------------------ Himmel und Licht
const pmrem = new THREE.PMREMGenerator(renderer);
function himmel(farben) {
  // Verlauf als Panorama: oben, über dem Horizont, Horizont, Boden
  const c = document.createElement("canvas"); c.width = 1024; c.height = 512;
  const g = c.getContext("2d"), v = g.createLinearGradient(0, 0, 0, 512);
  farben.forEach(([t, f]) => v.addColorStop(t, f));
  g.fillStyle = v; g.fillRect(0, 0, 1024, 512);
  const t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; t.colorSpace = THREE.SRGBColorSpace;
  return { bild: t, umgebung: pmrem.fromEquirectangular(t).texture };
}
const TAG = { ...himmel([[0, "#4d86c0"], [0.30, "#8fb8dc"], [0.47, "#dbe7f0"], [0.50, "#e6ecef"], [0.52, "#a3a48e"], [1, "#6c6c58"]]), nebel: 0xdfe8ee, sonne: 3.0, farbe: 0xfff4e2, hemi: 0.55, umg: 0.95 };
const RAUM = himmel([[0, "#f2f2ee"], [0.25, "#ffffff"], [0.5, "#ffffff"], [0.72, "#f2f1ee"], [1, "#e4e3e2"]]).umgebung;          // Führerstand: große Scheibe, helles Licht von allen Seiten
const NACHT = { ...himmel([[0, "#050a16"], [0.35, "#0b1428"], [0.49, "#1c2740"], [0.52, "#0a0c0e"], [1, "#050606"]]), nebel: 0x121a2b, sonne: 0.30, farbe: 0x8fa8dc, hemi: 0.28, umg: 1.0 };
scene.fog = new THREE.Fog(0xffffff, 300, 2000);
const hemi = new THREE.HemisphereLight(0xe8f1fb, 0x6a6452, 0.6);
const sonne = new THREE.DirectionalLight(0xfff4e2, 3);
sonne.castShadow = true;
sonne.shadow.mapSize.set(2048, 2048);
sonne.shadow.bias = -0.0004; sonne.shadow.normalBias = 0.03;
Object.assign(sonne.shadow.camera, { near: 1, far: 220 });
const kegel = new THREE.SpotLight(0xfff0d0, 0, 160, 0.30, 0.6, 1.6);                // Lichtkegel vor dem Zug
scene.add(hemi, sonne, sonne.target, kegel, kegel.target);

// ------------------------------------------------------------------ Gleisring mit Übergangsbögen (Schritt 1 m)
const GLEIS = (() => {
  const R1 = 650, R2 = 560, U = 110, a = 40 * Math.PI / 180;       // Rechtsbogen, Linksbogen, Übergang, Winkel: weit genug für 160 km/h mit Neigetechnik
  const teile = [];                                               // [Länge, Krümmung am Anfang, am Ende]
  const bogen = (w, r) => { const k = Math.sign(w) / r, l = Math.abs(w) * r - U; teile.push([U, 0, k], [l, k, k], [U, k, 0]); };
  for (let i = 0; i < 2; i++) { teile.push([260, 0, 0]); bogen(-a, R1); teile.push([80, 0, 0]); bogen(Math.PI + 2 * a, R2); teile.push([80, 0, 0]); bogen(-a, R1); teile.push([260, 0, 0]); }
  const L = teile.reduce((s, t) => s + t[0], 0), n = Math.round(L), h = L / n;
  const kr = (s) => { for (const [l, a0, a1] of teile) { if (s <= l) return a0 + (a1 - a0) * (s / l); s -= l; } return 0; };
  const x = new Float64Array(n + 1), z = new Float64Array(n + 1), w = new Float64Array(n + 1), k = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) {
    k[i] = kr(i * h); const km = kr((i + 0.5) * h), wm = w[i] + k[i] * h / 2;
    x[i + 1] = x[i] + Math.cos(wm) * h; z[i + 1] = z[i] - Math.sin(wm) * h; w[i + 1] = w[i] + km * h;
  }
  const fx = x[n] / n, fz = z[n] / n, fw = (w[n] - 2 * Math.PI) / n;                 // Rundungsrest gleichmäßig verteilen
  for (let i = 0; i <= n; i++) { x[i] -= fx * i; z[i] -= fz * i; w[i] -= fw * i; }
  return { L, n, h, x, z, w, k };
})();
function gleis(s, ziel = {}) {
  const G = GLEIS, r = Math.floor(s / G.L), t = (((s % G.L) + G.L) % G.L) / G.h, i = Math.min(Math.floor(t), G.n - 1), f = t - i;
  ziel.x = G.x[i] + (G.x[i + 1] - G.x[i]) * f; ziel.z = G.z[i] + (G.z[i + 1] - G.z[i]) * f;
  ziel.w = G.w[i] + (G.w[i + 1] - G.w[i]) * f + r * 2 * Math.PI; ziel.k = G.k[i] + ((i + 1 < G.n ? G.k[i + 1] : 0) - G.k[i]) * f;
  return ziel;
}

// Körnige Muster für Wiese und Schotter: Rauschen in mehreren Größen, an allen Rändern nahtlos
function muster(n, stufen, dunkel, hell, saat) {
  let a = saat; const zufall = () => { a = (a * 16807) % 2147483647; return a / 2147483647; }, W = new Float32Array(n * n), weich = (t) => t * t * (3 - 2 * t);
  for (const [m, g] of stufen) { const R = Float32Array.from({ length: m * m }, zufall); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const u = x * m / n, v = y * m / n, i = u | 0, j = v | 0, fu = weich(u - i), fv = weich(v - j), r = (p, q) => R[(q % m) * m + p % m]; W[y * n + x] += g * ((r(i, j) * (1 - fu) + r(i + 1, j) * fu) * (1 - fv) + (r(i, j + 1) * (1 - fu) + r(i + 1, j + 1) * fu) * fv); } }
  const c = document.createElement("canvas"); c.width = c.height = n; const g = c.getContext("2d"), B = g.createImageData(n, n), S = stufen.reduce((q, t) => q + t[1], 0), f = [dunkel, hell].map((h) => [h >> 16, (h >> 8) & 255, h & 255]);
  for (let i = 0; i < n * n; i++) { const t = W[i] / S; for (let k = 0; k < 3; k++) B.data[i * 4 + k] = f[0][k] + (f[1][k] - f[0][k]) * t; B.data[i * 4 + 3] = 255; }
  g.putImageData(B, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

const schwellen = (() => {
  const stoff = (farbe, rauh, metall = 0) => new THREE.MeshStandardMaterial({ color: farbe, roughness: rauh, metalness: metall });
  const band = (profil, schritt, mat) => {                         // Querschnitt [quer, hoch] am Gleis entlang ziehen
    const m = Math.floor(GLEIS.L / schritt), P = [], U = [], I = [], q = profil.length;
    for (let i = 0; i <= m; i++) { const g = gleis(Math.min(i * GLEIS.L / m, GLEIS.L - 1e-6)); for (const [a, b] of profil) { P.push(g.x + Math.sin(g.w) * a, b, g.z + Math.cos(g.w) * a); U.push(a / 2.4, i * GLEIS.L / m / 2.4); } }
    for (let i = 0; i < m; i++) for (let j = 0; j < q - 1; j++) { const a = i * q + j; I.push(a, a + 1, a + q, a + 1, a + q + 1, a + q); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2)); geo.setIndex(I); geo.computeVertexNormals();
    const o = new THREE.Mesh(geo, mat); o.receiveShadow = true; o.frustumCulled = false; scene.add(o); return o;
  };
  const schotter = stoff(0xffffff, 1); schotter.side = THREE.DoubleSide; schotter.map = muster(256, [[128, 1.6], [64, 1], [8, 0.35]], 0x4f4a43, 0xc2baac, 12);
  band([[-2.9, -0.62], [-1.75, -0.20], [1.75, -0.20], [2.9, -0.62]], 4, schotter);
  const stahl = stoff(0x9a948c, 0.35, 0.8), rost = stoff(0x5d4a3c, 0.8, 0.2); stahl.side = rost.side = THREE.DoubleSide;
  for (const s of [-1, 1]) { const y = s * 0.7535; band([[y - 0.036, -0.012], [y - 0.030, 0], [y + 0.030, 0], [y + 0.036, -0.012]], 3, stahl); band([[y - 0.075, -0.165], [y - 0.010, -0.140], [y - 0.010, -0.040], [y - 0.036, -0.012], [y + 0.036, -0.012], [y + 0.010, -0.040], [y + 0.010, -0.140], [y + 0.075, -0.165]], 3, rost); }
  const wiese = stoff(0xffffff, 1), gras = muster(256, [[4, 1.1], [9, 0.9], [32, 0.6], [128, 0.9]], 0x4c6234, 0x93a562, 77); wiese.map = gras; gras.repeat.set(9000 / 34, 9000 / 34);
  const boden = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), wiese); boden.rotation.x = -Math.PI / 2; boden.position.y = -0.62; boden.receiveShadow = true; scene.add(boden);
  // Schwellen nur rund um den Zug, sie wandern mit
  const N = 1100, sw = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.2, 2.6), stoff(0x8c8880, 0.9), N); sw.receiveShadow = true; sw.frustumCulled = false; scene.add(sw);
  // Bäume in der Landschaft, abseits des Gleises
  const zufall = (() => { let a = 411; return () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; })();
  const roh = new THREE.IcosahedronGeometry(1, 3); roh.deleteAttribute("normal"); roh.deleteAttribute("uv"); const krone = mergeVertices(roh); { const p = krone.attributes.position, F = [], v = V3(0, 0, 0); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const r = 1 + 0.13 * Math.sin(3.7 * v.x + 1.1) * Math.sin(3.3 * v.y + 0.4) + 0.12 * Math.sin(4.1 * v.z + 2.0) * Math.cos(3.9 * v.x) + 0.06 * Math.sin(9 * v.y + 7 * v.x) * Math.sin(8 * v.z), d = 0.52 + 0.30 * (v.y + 1) + 0.9 * (r - 1); v.multiplyScalar(r); p.setXYZ(i, v.x, v.y < -0.55 ? -0.55 + (v.y + 0.55) * 0.4 : v.y, v.z); F.push(d, d, d); } krone.setAttribute("color", new THREE.Float32BufferAttribute(F, 3)); }          // unregelmäßige Krone, unten flacher und dunkler
  const laub = stoff(0xffffff, 1), NB = 1300, baum = new THREE.InstancedMesh(krone, laub, NB), stamm = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.24, 1, 6), stoff(0x5a4632, 1), NB);
  laub.vertexColors = true; krone.computeVertexNormals(); const m = new THREE.Matrix4(), q = new THREE.Quaternion(), f = new THREE.Color(); let j = 0;
  while (j < NB) {
    const s = zufall() * GLEIS.L, g = gleis(s), nah = s < 430 || s > GLEIS.L - 60, ab = (zufall() < 0.5 ? -1 : 1) * ((nah ? 62 : 26) + 190 * zufall() ** 1.6), x = g.x + Math.sin(g.w) * ab, z = g.z + Math.cos(g.w) * ab;          // am Startplatz bleibt der Blick frei
    let frei = true; for (let i = 0; i < GLEIS.n && frei; i += 8) frei = (GLEIS.x[i] - x) ** 2 + (GLEIS.z[i] - z) ** 2 > (i < 420 ? 3000 : 520);
    if (!frei) continue;
    const h = 4 + 7 * zufall(), b = h * (0.26 + 0.12 * zufall());
    baum.setMatrixAt(j, m.compose(V3(x, h * 0.62 - 0.6, z), q.setFromAxisAngle(V3(0, 1, 0), zufall() * 6), V3(b, h * 0.42, b))); baum.setColorAt(j, f.setHSL(0.23 + 0.07 * zufall(), 0.36, 0.23 + 0.10 * zufall()));
    stamm.setMatrixAt(j, m.compose(V3(x, h * 0.12 - 0.6, z), q.identity(), V3(1, h * 0.4, 1))); j++;
  }
  baum.frustumCulled = stamm.frustumCulled = false; scene.add(baum, stamm);
  let letzte = null; const g = {}, O = V3(0, 1, 0), p = V3(0, 0, 0), eins = V3(1, 1, 1);
  return (S) => {
    const i0 = Math.round(S / 0.6); if (i0 === letzte) return; letzte = i0;
    for (let i = 0; i < N; i++) { const s = (i0 - N / 2 + i) * 0.6; gleis(s, g); sw.setMatrixAt(((i0 + i) % N + N) % N, m.compose(p.set(g.x, -0.265, g.z), q.setFromAxisAngle(O, g.w), eins)); }
    sw.instanceMatrix.needsUpdate = true;
  };
})();

// ------------------------------------------------------------------ Oberleitung: Fahrdraht auf 5,50 m im Zickzack, Tragseil mit Hängern, Masten links vom Gleis
(() => {
  const n = 2 * Math.round(GLEIS.L / 130), d = GLEIS.L / n, P = [], punkt = (s, q, h) => { const g = gleis(s); P.push(g.x + Math.sin(g.w) * q, h, g.z + Math.cos(g.w) * q); };
  const quer = (i, f) => (i % 2 ? -0.3 : 0.3) * (1 - 2 * f), seil = (f) => 6.95 - 3.8 * f * (1 - f);
  for (let i = 0; i < n; i++) for (let k = 0; k < 13; k++) { const a = k / 13, b = (k + 1) / 13, s = (i + a) * d, e = (i + b) * d; punkt(s, quer(i, a), 5.5); punkt(e, quer(i, b), 5.5); punkt(s, quer(i, a), seil(a)); punkt(e, quer(i, b), seil(b)); if (k) { punkt(s, quer(i, a), 5.5); punkt(s, quer(i, a), seil(a)); } }
  const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); const draht = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0x3b403d, transparent: true, opacity: 0.75 })); draht.frustumCulled = false; scene.add(draht);
  const stahl = new THREE.MeshStandardMaterial({ color: 0x79807c, roughness: 0.6, metalness: 0.4 }), m = new THREE.Matrix4(), dreh = new THREE.Quaternion(), O = V3(0, 1, 0), p = V3(0, 0, 0), kipp = new THREE.Quaternion();
  // Teile in Mastkoordinaten [Breite, Höhe, Tiefe quer, Mitte quer, Mitte hoch, Neigung]: Mast, Ausleger oben, Strebe, Seitenhalter
  for (const [b, h, l, q, y, w] of [[0.24, 8.2, 0.24, -3.5, 3.5, 0], [0.06, 0.06, 3.45, -1.72, 7.0, 0], [0.05, 0.05, 3.3, -1.9, 6.32, -0.42], [0.04, 0.04, 2.5, -1.35, 5.72, 0.03]]) {
    const o = new THREE.InstancedMesh(new THREE.BoxGeometry(b, h, l), stahl, n); o.frustumCulled = false; o.castShadow = true; scene.add(o);
    for (let i = 0; i < n; i++) { const g = gleis(i * d); o.setMatrixAt(i, m.compose(p.set(g.x + Math.sin(g.w) * q, y, g.z + Math.cos(g.w) * q), dreh.setFromAxisAngle(O, g.w).multiply(kipp.setFromAxisAngle(V3(1, 0, 0), w)), V3(1, 1, 1))); }
  }
})();

// ------------------------------------------------------------------ Modell
const zustand = { einL: false, einR: false, innen: false, ton: true, licht: true, fern: false, fs: false, raum: true, lese: false, anzeige: true, nacht: false, fahrt: false, neige: true, rot: false };
let zug = null, wurzel = null, mixer = null, clips = {}, wagen = [], dgs = [], paare = [], radsaetze = [], achsen = [], lichter = {}, stoffe = new Map(), schein = [], raeume = [], pulte = {}, neigung = [], kasten_ = [];
let S = 0, start = 0, tempo = 0, richtung = 1, neu = true, schatten = true, laedt = false, offen = {}, zeile = 0, hand = 0;
const zeichne = (mitSchatten) => { neu = true; if (mitSchatten) schatten = true; };
const ende = (r = richtung) => (r > 0 ? 0 : wagen.length - 1);          // Nummer des führenden Fahrzeugs

const loader = new GLTFLoader(), holen = new THREE.FileLoader(); holen.setResponseType("arraybuffer");
loader.setMeshoptDecoder(MeshoptDecoder);
let rohdaten = null;                                              // die GLB als Bytes; darin stecken auch die Klänge
function lade() {
  if (laedt || zug) return; laedt = true; el("laden").hidden = false; const mb = (b) => (b / 1e6).toFixed(1).replace(".", ","), fehler = (e) => { laedt = false; el("ladetext").textContent = "Das Modell ließ sich nicht laden: " + (e.message || e) + ". Bitte die Seite neu laden."; el("balken").hidden = true; };
  holen.load(MODELL.datei, (d) => { rohdaten = d; loader.parse(d, "", (g) => { laedt = false; aufbauen(g); }, fehler); }, (e) => {
    const g = MODELL.bytes || (e.lengthComputable ? e.total : 0); if (g) el("balken").value = Math.min(1, e.loaded / g);
    el("ladetext").textContent = g ? `${mb(Math.min(e.loaded, g))} von ${mb(g)} MB geladen` : `${mb(e.loaded)} MB geladen`;
  }, fehler);
}

function aufbauen(gltf) {
  zug = gltf.scene; scene.add(zug); wurzel = zug.children.find((o) => o.userData.wagen) || zug.children[0] || zug; const X = wurzel.userData, hol = (n) => zug.getObjectByName(n);
  mixer = new THREE.AnimationMixer(zug); clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c])); lichter = X.lichter || {}; wagen = X.wagen.map((w) => hol(w.name));
  zug.traverse((o) => {
    if (!o.isMesh) return; const teil = teilname(o); for (const m of [].concat(o.material)) { stoffe.set(m.uuid, m); m.userData.staerke ??= m.emissiveIntensity; }
    o.castShadow = !/_Licht_|_Glas$|_Schilder$|_innen_|_Fst_|_Wischer|_Zugziel|_Klimaschutz|_Streifen/.test(teil); o.receiveShadow = !/_Licht_|_Glas$/.test(teil);
  });
  raeume = wagen.map((w) => { const L = []; w.traverse((o) => { if (/^W\d_(innen|Fst)_/.test(o.name) && !L.some((q) => { for (let p = o.parent; p; p = p.parent) if (p === q) return true; return false; })) L.push(o); }); return L; });          // alles, was nur aus der Nähe zu sehen ist
  const D = [...X.drehgestelle].sort((a, b) => b.x - a.x); dgs = D.map((d) => hol(d.name)); D.forEach((d) => { for (const e of [1, -1]) achsen.push({ x: d.x + e * d.achsstand / 2 }); });
  paare = X.wagen.map((w) => D.map((d, i) => (d.wagen.includes(w.name) ? dgs[i] : null)).filter(Boolean));      // vorderer und hinterer Drehpunkt jedes Wagens
  const N = X.neigung; neigung = N.knoten.map((n, i) => ({ o: hol(n), s: N.vorzeichen[i], gegen: N.gegen.filter((g) => g.startsWith(wagen[i].name)).map(hol), w: 0, ziel: 0 })); kasten_ = wagen.map((w) => hol(w.name + "_Kasten"));
  scene.updateMatrixWorld(true); schein = wagen.flatMap((w, i) => (i === 0 || i === wagen.length - 1 ? baueSchein(kasten_[i], i) : []));
  for (const d of dgs) wurzel.attach(d);                           // Drehgestelle laufen selbst auf dem Gleis, die Wagen folgen ihnen
  for (const w of [...wagen, ...dgs]) { w.userData.q0 = w.quaternion.clone(); w.userData.x0 = w.position.x; w.userData.y0 = w.position.y; }
  dgs.forEach((d, i) => d.traverse((o) => { if (/_Radsatz\d$/.test(o.name)) { o.userData.q0 = o.quaternion.clone(); radsaetze.push({ o, r: D[i].radius, vz: Math.abs(d.userData.q0.y) > 0.7 ? 1 : -1 }); } }));
  for (const [liste, art] of [[X.stoffe_fuehrerstand, "fst"], [X.stoffe_fahrgastraum, "wagen"]]) for (const m of stoffe.values()) if ((liste || []).includes(m.name)) { m.userData.raum = art; m.envMap = RAUM; }
  zug.traverse((o) => { const m = /^(W\d)_Fst_(\w+)$/.exec(o.name); if (m && o.userData.bedienung) (pulte[m[1]] ||= {})[m[2]] = o; });
  S = start = 150 + X.laenge / 2 - 12; el("info").textContent = `Triebzug 1176 „Coburg“, ${X.wagen.length} Wagen, ${X.laenge.toFixed(1).replace(".", ",")} m`; bedienfeld(X);
  bewege("Stromabnehmer2", true, true); mixer.update(5); aufGleis(); setzeZeile(0); setzeStreifen(); setzeLicht(); ansicht("aussen"); knoepfe(); el("laden").hidden = true; dockhoehe(); zeichne(true);
}
const pult = new Proxy({}, { get: (_, n) => pulte[wagen[ende()]?.name]?.[n] });          // Führerstand des führenden Endwagens
function bedienfeld(X) {                                             // Listen, die vom Zug abhängen: Wagen und Zugziele
  const wahl = (id, L) => el(id).replaceChildren(...L.map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = t; return o; })), art = { W1: "1. Klasse, Lounge", W2: "1. und 2. Klasse", W3: "Restaurant, Familie", W6: "2. Klasse, Rollstuhlplatz", W7: "2. Klasse, Lounge" };
  wahl("wagenwahl", [["", "Mehr Ansichten …"], ["dach", "Dach"], ["sa", "Stromabnehmer"], ["dg", "Triebdrehgestell"], ["kuppel", "Bugklappen und Kupplung"], ["uebergang", "Wagenübergang"], ["wc", "WC"], ["rolliwc", "Rollstuhl-WC"], ["kinder", "Kleinkindabteil"], ...X.wagen.map((w, i) => [i, `Wagen ${w.wagen_nr}: ${art[w.name] || "2. Klasse"}`])]);
  wahl("zeile", (X.zugziele || []).map((t, i) => [i, t || "Anzeige aus"]));
}
function setzeStreifen() {                                           // grüner Streifen am Kopf wie heute oder roter wie früher
  const A = wurzel.userData.ausfuehrung, a = zustand.rot ? A.rot : A.gruen; for (const n of a.sichtbar) zug.getObjectByName(n).visible = true; for (const n of a.unsichtbar) zug.getObjectByName(n).visible = false; for (const m of stoffe.values()) if (m.name === "Streifen_Kopf") m.color.setRGB(...a.streifen_kopf, THREE.LinearSRGBColorSpace); zeichne(false);
}
// Lichtschein vor den Lampen (nur bei Nacht), Lage aus den Lampennetzen
let SCHEINBILD = null;
function baueSchein(w, nummer) {
  if (!SCHEINBILD) {
    const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), v = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, "rgba(255,255,255,.95)"], [0.10, "rgba(255,255,255,.55)"], [0.35, "rgba(255,255,255,.12)"], [1, "rgba(255,255,255,0)"]].forEach(([a, f]) => v.addColorStop(a, f)); g.fillStyle = v; g.fillRect(0, 0, 128, 128); SCHEINBILD = new THREE.CanvasTexture(c);
  }
  const inv = w.matrixWorld.clone().invert(), G = {}, p = V3(0, 0, 0);
  w.traverse((o) => {
    if (!o.isMesh) return; const m = [].concat(o.material)[0].name, rot = /^Licht_Schluss/.test(m); if (!rot && !/^Licht_Spitze/.test(m)) return; const a = o.geometry.attributes.position, M = inv.clone().multiply(o.matrixWorld);
    for (let i = 0; i < a.count; i++) { p.fromBufferAttribute(a, i).applyMatrix4(M); if (p.x < 7) continue; const k = (rot ? "r" : "w") + (p.z > 0.2 ? 1 : p.z < -0.2 ? -1 : 0), q = (G[k] ||= { n: 0, x: 0, y: 0, z: 0 }); q.n++; q.x += p.x; q.y += p.y; q.z += p.z; }
  });
  return Object.entries(G).map(([k, q]) => {
    const rot = k[0] === "r", s = new THREE.Sprite(new THREE.SpriteMaterial({ map: SCHEINBILD, color: rot ? 0xff2a18 : 0xf4f6ff, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true, fog: false }));
    s.position.set(q.x / q.n, q.y / q.n, q.z / q.n); s.raycast = () => {}; w.add(s); const seit = Math.sign(+k.slice(1)); return { s, rot, nummer, w, n: V3(seit ? 0.80 : 1, seit ? 0.25 : 0, 0.55 * seit).normalize() };
  });
}
const TEIL = /^W\d(_|$)/;
const teilname = (o) => { while (o && (!TEIL.test(o.name) || (/_\d+$/.test(o.name) && o.parent && TEIL.test(o.parent.name)))) o = o.parent; return o ? o.name : ""; };

// Wagen und Drehgestelle auf das Gleis setzen; S = Lage des vordersten Drehzapfens
const Y = V3(0, 1, 0), QX = new THREE.Quaternion(), ZA = V3(0, 0, 1);
const ortAuf = (x) => S - (dgs[0].userData.x0 - x);               // Gleisort eines Punkts mit der Lage x im Zug
function aufGleis(dt = 99) {
  neige(dt); const l = new Map(dgs.map((d) => [d, gleis(ortAuf(d.userData.x0))]));
  for (const d of dgs) { const g = l.get(d); d.position.set(g.x, d.userData.y0, g.z); d.quaternion.setFromAxisAngle(Y, g.w).multiply(d.userData.q0); }
  paare.forEach(([a, b], i) => {
    const p = l.get(a), q = l.get(b), w = Math.atan2(-(p.z - q.z), p.x - q.x), W = wagen[i];
    W.position.set((p.x + q.x) / 2, W.userData.y0, (p.z + q.z) / 2); W.quaternion.setFromAxisAngle(Y, w).multiply(W.userData.q0);
  });
  for (const { o, r, vz } of radsaetze) o.quaternion.copy(o.userData.q0).multiply(QX.setFromAxisAngle(ZA, vz * (S - start) / r));
  letzteSchwellen(); sonnenstand(); const v = wagen[ende()], x = wurzel.userData.wagen[ende()].laenge / 2; v.updateMatrixWorld(); kegel.position.copy(v.localToWorld(V3(x + 1.1, 1.5, 0))); kegel.target.position.copy(v.localToWorld(V3(x + 39, -0.4, 0))); zeichne(true);
}
// Neigetechnik: Ziel aus Krümmung mal Tempo², jeder Kasten für sich, weich nachgeführt; der Stromabnehmer dreht zurück und bleibt aufrecht
const HOECHST = 8 * Math.PI / 180, OBEN = V3(0, 1, 0);
function neige(dt) {
  let bewegt = false; neigung.forEach((q, i) => {
    const a = tempo * tempo * gleis(ortAuf(wagen[i].userData.x0)).k, z = zustand.neige && tempo > 14 ? THREE.MathUtils.clamp(Math.sign(a) * Math.max(0, Math.abs(a) - 0.35) * 0.075, -HOECHST, HOECHST) : tempo > 14 ? 0 : hand;
    if (Math.abs(z - q.ziel) > 0.035 && Math.abs(z) + Math.abs(q.ziel) > 0.05) { if (!q.laut || performance.now() - q.laut > 9000) { q.laut = performance.now(); ton("neigen", wagen[i], { pegel: 0.8 }); } } q.ziel = z;
    const w = q.w + (z - q.w) * Math.min(1, dt * 1.6); if (Math.abs(w - q.w) > 1e-6) { q.w = w; bewegt = true; q.o.rotation.x = -q.s * w; for (const g of q.gegen) g.rotation.x = q.s * w; }
  }); return bewegt;
}
let bezug = 0, drinnen = "", weit = false, letzteAnsicht = "aussen", seite = 1;          // drinnen: "", "fst" oder "wagen"
const letzteSchwellen = () => schwellen(ortAuf(wagen[bezug].userData.x0));
function sonnenstand() {                                           // Schatten nur um den betrachteten Zugteil, bei Gesamtansichten größer
  const m = wagen[bezug].position, w = weit ? 150 : 26; sonne.target.position.copy(m); sonne.position.copy(m).add(V3(-48, 78, 56).multiplyScalar(weit ? 2.2 : 1));
  const c = sonne.shadow.camera; if (c.right !== w) { Object.assign(c, { left: -w, right: w, top: w, bottom: -w, far: weit ? 480 : 230 }); c.updateProjectionMatrix(); sonne.shadow.bias = weit ? -0.0012 : -0.0004; sonne.shadow.normalBias = weit ? 0.12 : 0.03; } schatten = true;
}
function sichtweite() {                                            // Innenräume weit weg vom Auge weglassen, bei Nacht erst später: da leuchten die Fenster
  raeume.forEach((L, i) => { const nah = (drinnen && i === bezug) || camera.position.distanceTo(wagen[i].position) < wurzel.userData.wagen[i].laenge / 2 + (zustand.nacht && zustand.raum ? 230 : 46); if (L.length && L[0].visible !== nah) for (const o of L) o.visible = nah; });
}

// ------------------------------------------------------------------ Lichter, Anzeigen
let blinkt = false;                                                // Warnleuchten an den Einstiegen, solange sie schließen
const blick = new THREE.Vector3(), wohin = new THREE.Vector3();
function scheinen() {                                              // der Schein liegt über dem Bug und verschwindet, sobald die Lampe vom Auge wegzeigt
  for (const { s, w, n } of schein) if (s.visible) { s.getWorldPosition(blick); blick.subVectors(camera.position, blick).normalize(); s.material.opacity = THREE.MathUtils.smoothstep(blick.dot(wohin.copy(n).transformDirection(w.matrixWorld)), 0.02, 0.55); }
}
function setzeLicht() {
  if (!zug) return;
  const Z = zustand, H = Z.nacht ? NACHT : TAG, vor = richtung > 0, frei = Z.einL || Z.einR;
  const an = { Innenlicht: Z.raum, Licht_Ablage: Z.raum, Licht_Restaurant: Z.raum, Licht_Leselampen: Z.lese, Licht_Fuehrerstand: Z.fs, Licht_Pult: Z.anzeige, Licht_Pult_Tasten: Z.anzeige, Zugziel: Z.anzeige, Licht_Tuertaster: frei, Licht_Tuersignal: blinkt,
    Licht_Spitze: Z.licht && vor, Licht_Fernlicht: Z.fern && vor, Licht_Schluss: Z.licht && vor, Licht_Spitze_hinten: Z.licht && !vor, Licht_Fernlicht_hinten: Z.fern && !vor, Licht_Schluss_vorn: Z.licht && !vor };          // vorn weiß, hinten rot
  scene.background = H.bild; scene.environment = H.umgebung; scene.environmentIntensity = H.umg; scene.fog.color.set(H.nebel); sonne.intensity = H.sonne; sonne.color.set(H.farbe); hemi.intensity = H.hemi; kegel.intensity = Z.nacht && Z.licht ? (Z.fern ? 1600 : 500) : 0;
  for (const m of stoffe.values()) {
    const L = lichter[m.name]; if (/^(Laufschrift|Reservierung)$/.test(m.name)) m.emissiveIntensity = Z.anzeige ? m.userData.staerke : 0;
    if (L) { if (Array.isArray(L.farbe)) m.emissive.setRGB(...L.farbe, THREE.LinearSRGBColorSpace); else m.emissive.setRGB(1, 1, 1); m.emissiveIntensity = an[m.name] ? L.staerke : 0; }
    else if (m.userData.raum) { const hell = m.userData.raum === "fst" ? Z.fs : Z.raum; m.envMapIntensity = Z.nacht ? (hell ? (drinnen ? 0.6 : 1.1) : 0.04) : 0.74 + (hell ? 0.3 : 0); }
  }
  for (const { s, rot, nummer } of schein) { s.visible = Z.nacht && Z.licht && drinnen !== "fst" && nummer === ende(rot ? -richtung : richtung); s.scale.setScalar(rot ? 0.8 : Z.fern ? 2.2 : 1.4); }
  zeichne(false);
}
function setzeZeile(r) {                                           // Anzeigen außen und Laufschrift innen: Zeilen untereinander in der Textur
  zeile = r; const X = wurzel.userData, n = (X.zugziele || []).length; if (!n) return; el("zeile").value = r; el("ueber").textContent = X.zugziel_ueber?.[r] ? "über " + X.zugziel_ueber[r] : "";
  for (const m of stoffe.values()) if (/^(Zugziel|Laufschrift)$/.test(m.name)) for (const t of new Set([m.map, m.emissiveMap])) if (t) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.userData.basis ||= t.offset.clone(); t.offset.set(t.userData.basis.x, t.userData.basis.y + r / n); }
  zeichne(false);
}

// ------------------------------------------------------------------ Animationen
const clipname = (n) => [n + "_auf", n + "_heben", n].find((c) => clips[c]) || null;
function spiele(name, vor) {
  const c = clips[name]; if (!c) return;
  const a = mixer.clipAction(c); a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.enabled = true;
  if (!vor && !a.isRunning() && a.time === 0) return;
  a.paused = false; a.timeScale = vor ? 1 : -1; if (!a.isRunning()) a.play();
}
function bewege(name, auf, still = false) { const c = clipname(name); if (!c || !!offen[name] === auf) return false; offen[name] = auf; spiele(c, auf); if (!still) geraeusch(name, auf); return true; }
const EINSTIEG = /^(W\d)_Tuer_([LR])/, INNEN = /^W\d_(innen_\w*Tuer|Fst_Glastuer)/, namen = (pruefe) => Object.keys(clips).filter((c) => /_auf$/.test(c)).map((c) => c.slice(0, -4)).filter(pruefe);
const seiteVon = (n) => { const m = EINSTIEG.exec(n); if (!m) return ""; return (m[2] === "L") !== !!wurzel.userData.wagen.find((w) => w.name === m[1]).gedreht ? "einL" : "einR"; };          // der letzte Wagen steht umgedreht
const GRUPPE = { einL: (n) => seiteVon(n) === "einL", einR: (n) => seiteVon(n) === "einR", innen: (n) => INNEN.test(n) }, termin = {};
const nach = (n) => mitte(zug.getObjectByName(n) || wagen[0]).distanceTo(camera.position);
function blinken(ms) { blinkt = true; setzeLicht(); clearTimeout(termin.blink); let k = 0; const z = () => { blinkt = ++k % 2 === 0; if (k * 300 >= ms) { blinkt = false; setzeLicht(); return; } setzeLicht(); termin.blink = setTimeout(z, 300); }; termin.blink = setTimeout(z, 300); }
function gruppe(k, auf) {                                            // alle Türen einer Art; vor dem Schließen der Einstiege kommt der Warnton
  zustand[k] = auf; const L = namen(GRUPPE[k]).filter((n) => !!offen[n] !== auf).sort((a, b) => nach(a) - nach(b)), los = () => { delete termin[k]; L.forEach((n, i) => bewege(n, auf, i > 1)); knoepfe(); }; if (termin[k]) { clearTimeout(termin[k]); delete termin[k]; }
  if (L.length && !auf && /^ein/.test(k)) { ton("tuer_warnton", zug.getObjectByName(L[0])); blinken(4800); termin[k] = setTimeout(los, 1500); } else { if (auf && /^ein/.test(k) && L.length) ton("tuer_freigabe", zug.getObjectByName(L[0])); los(); } setzeLicht(); knoepfe(); return L.length;
}

// ------------------------------------------------------------------ Bedienung
const TASTEN = { "b-einL": "einL", "b-einR": "einR", "b-innen": "innen", "b-ton": "ton", "b-licht": "licht", "b-fern": "fern", "b-fs": "fs", "b-raum": "raum", "b-lese": "lese", "b-anzeige": "anzeige", "b-nacht": "nacht", "b-fahrt": "fahrt", "b-neige": "neige" };
const setze = (b, an) => { b.classList.toggle("an", !!an); b.setAttribute("aria-pressed", !!an); };
function knoepfe() {
  for (const [id, k] of Object.entries(TASTEN)) setze(el(id), zustand[k]);
  for (const n of ["Stromabnehmer1", "Stromabnehmer2", "Kupplung_vorn", "Kupplung_hinten"]) setze(el("b-" + n), offen[n]);
  el("b-fahrt").textContent = zustand.fahrt ? "Anhalten" : "Abfahren"; el("b-richtung").textContent = "Vorn: Wagen " + (richtung > 0 ? 28 : 21); el("b-streifen").textContent = zustand.rot ? "Streifen: rot" : "Streifen: grün";
}
for (const k of ["licht", "fern", "fs", "raum", "lese", "anzeige", "nacht"]) el("b-" + k).onclick = () => { zustand[k] = !zustand[k]; if (k === "fern" && zustand.fern) zustand.licht = true; if (k === "licht" && !zustand.licht) zustand.fern = false; setzeLicht(); knoepfe(); };
for (const k of Object.keys(GRUPPE)) el("b-" + k).onclick = () => { if (!zug) return; if (k !== "innen" && !zustand[k] && tempo > 0.1) { melde("Das geht nur im Stand."); return; } tonStart(); gruppe(k, !zustand[k]); };
for (const n of ["Stromabnehmer1", "Stromabnehmer2"]) el("b-" + n).onclick = () => { if (!zug) return; tonStart(); bewege(n, !offen[n]); knoepfe(); };
for (const n of ["Kupplung_vorn", "Kupplung_hinten"]) el("b-" + n).onclick = () => klappen(n);
function klappen(n) { if (!zug) return; if (!offen[n] && tempo > 0.1) { melde("Das geht nur im Stand."); return; } tonStart(); bewege(n, !offen[n]); melde(offen[n] ? "Bugklappen auf, Kupplung fährt aus" : "Kupplung fährt ein, Bugklappen zu"); knoepfe(); }
el("b-streifen").onclick = () => { if (!zug) return; zustand.rot = !zustand.rot; setzeStreifen(); knoepfe(); };
el("b-neige").onclick = () => { zustand.neige = !zustand.neige; knoepfe(); };
el("neigen").oninput = () => { hand = -el("neigen").value * Math.PI / 180; el("grad").textContent = Math.abs(el("neigen").value).toString().replace(".", ",") + " Grad"; if (tempo > 14) melde("Von Hand nur im Stand."); else tonStart(); zeichne(true); };
el("b-wisch").onclick = () => { if (!zug) return; tonStart(); const n = richtung > 0 ? "Wischer_vorn" : "Wischer_hinten"; mixer.clipAction(clips[n]).reset().setLoop(THREE.LoopRepeat, 3).play(); for (let i = 0; i < 3; i++) ton("wischer", wagen[ende()], { nach: i * 2.4 }); };
el("b-gong").onclick = () => { if (!zug) return; zustand.ton = true; tonStart(); if (klang) { klang.laut(1); klang.spiele("gong", { abstand: 4 }); } knoepfe(); };
let abfahrt = 0, gequietscht = true;
function abfahren() {
  zustand.fahrt = !zustand.fahrt; tonStart(); const w = wagen[drinnen ? bezug : ende()];
  if (zustand.fahrt) {
    const zu = schliesseAlles(), buegel = offen.Stromabnehmer1 || offen.Stromabnehmer2 ? 0 : 4300, auf = Math.max(zu, buegel); if (buegel) bewege(richtung > 0 ? "Stromabnehmer2" : "Stromabnehmer1", true); if (hand) { hand = 0; el("neigen").value = 0; el("grad").textContent = "0 Grad"; }
    if (auf) melde(buegel ? "Stromabnehmer hoch, dann geht es los." : "Türen und Klappen schließen, dann geht es los."); abfahrt = performance.now() + auf + 700; setTimeout(() => { if (zustand.fahrt) ton("bremse_loesen", w); }, auf); gequietscht = false;
  } else if (tempo > 0.1) ton("bremse_anlegen", w);
  knoepfe();
}
el("b-fahrt").onclick = () => { if (zug) abfahren(); };
el("b-richtung").onclick = () => { if (!zug) return; if (tempo > 0.1 || zustand.fahrt) { melde("Erst anhalten, dann die Richtung wechseln."); return; } stelle("Richtungsschalter", 0); richtung *= -1; tonStart(); ton("hauptschalter", wagen[ende()]); stelle("Richtungsschalter", 1); bewege("Stromabnehmer1", richtung < 0, true); bewege("Stromabnehmer2", richtung > 0); setzeLicht(); aufGleis(); ansicht(richtung > 0 ? "aussen" : "ende"); knoepfe(); };
el("b-ton").onclick = () => { zustand.ton = !klang || !zustand.ton; tonStart(); if (klang) klang.laut(zustand.ton ? 1 : 0); knoepfe(); };
for (const [id, n] of [["b-pfeife0", "pfeife_tief"], ["b-pfeife1", "pfeife_hoch"]]) el(id).onclick = () => { if (!zug) return; zustand.ton = true; tonStart(); if (klang) { klang.laut(1); const w = wagen[ende()]; ton(n, w, drinnen === "fst" ? { abstand: 6, dumpf: false, pegel: 1.1 } : { dumpf: false, pegel: 1.9, abstand: hoere(w.localToWorld(V3(11, 1.5, 0))).abstand / 2.5 }); } knoepfe(); };
function schliesseAlles() {                                        // Zeit bis zur Abfahrt in ms
  let t = 0; for (const k of ["einL", "einR"]) if (gruppe(k, false)) t = 4900; for (const q of Object.keys(offen)) if (offen[q] && EINSTIEG.test(q) && !termin.einL && !termin.einR) { bewege(q, false); t = Math.max(t, 3300); } for (const q of ["Kupplung_vorn", "Kupplung_hinten"]) if (offen[q]) { bewege(q, false); t = Math.max(t, 6300); } return t;
}
el("regler").oninput = () => { el("soll").textContent = el("regler").value + " km/h"; };
el("zeile").onchange = () => setzeZeile(parseInt(el("zeile").value, 10));
el("wagenwahl").onchange = () => { const v = el("wagenwahl").value; if (v !== "" && zug) KAMERA[v] ? ansicht(v) : ansicht("wagen", +v); };
el("b-seite").onclick = () => { if (!zug) return; seite *= -1; ansicht(letzteAnsicht, gewaehlt); };
const REITER = ["fahrt", "ansicht", "bewegen", "licht"];
function reiter(k) { for (const r of REITER) { el("f-" + r).hidden = r !== k; el("r-" + r).setAttribute("aria-selected", r === k); } dockhoehe(); }
for (const r of REITER) el("r-" + r).onclick = () => reiter(r);
let meldezeit = 0;
function melde(t) { el("status").textContent = t; clearTimeout(meldezeit); meldezeit = setTimeout(() => { el("status").textContent = ""; }, 2400); }

// Hebel und Tachozeiger am Pult des führenden Endwagens: Winkel aus der Skala oder zwischen von (0) und bis (1)
function stelle(name, wert, o = pult[name]) {
  if (!o) return; const b = o.userData.bedienung, W = b.skala_wert || b.stufen_wert, A = b.skala_winkel || b.stufen_winkel; let w;
  if (W) { wert = THREE.MathUtils.clamp(wert, W[0], W[W.length - 1]); let i = 0; while (i < W.length - 2 && W[i + 1] < wert) i++; w = A[i] + (A[i + 1] - A[i]) * (wert - W[i]) / (W[i + 1] - W[i]); } else w = b.von + (b.bis - b.von) * wert;
  const k = b.achse; if (Math.abs(o.rotation[k] - w) > 1e-4) { o.rotation[k] = w; if (drinnen === "fst") zeichne(false); }
}
const P = { zug: 0, bremse: 0, afb: 0 };
function pultSchritt(dt, last) {                                     // Zeiger und Hebel folgen Tempo, Zugkraft und Bremse
  const f = (k, z, t) => { P[k] += (z - P[k]) * Math.min(1, dt / t); }; f("zug", last > 0 ? 0.92 : last > -1 && tempo > 0.1 ? 0.30 : 0, 0.3); f("bremse", last < 0 ? 0.55 : tempo < 0.05 && !zustand.fahrt ? 0.32 : 0, 0.3); f("afb", zustand.fahrt ? el("regler").value / 230 : 0, 0.5);
  stelle("Zeiger_Tacho", tempo * 3.6); stelle("Fahrschalter", P.zug); stelle("Zugbremse", P.bremse); stelle("AFB", P.afb); if (!hebel.Richtungsschalter) stelle("Richtungsschalter", zustand.fahrt || tempo > 0.05 ? 1 : 0);
}

// Türen, Klappen, Stromabnehmer und Hebel antippen; Ziehen dreht weiter die Kamera
const strahl = new THREE.Raycaster(), maus = new THREE.Vector2(); let druck = null;
renderer.domElement.addEventListener("pointerdown", (e) => { druck = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener("pointerup", (e) => {
  if (!zug || !druck || Math.hypot(e.clientX - druck[0], e.clientY - druck[1]) > 6) return;
  const r = renderer.domElement.getBoundingClientRect(), [o, frei] = fenster(); if (e.clientY - r.top > o + frei) return;
  maus.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); strahl.setFromCamera(maus, camera);
  const t = strahl.intersectObject(zug, true).find((q) => sichtbar(q.object) && !/_Glas$/.test(teilname(q.object))); if (t) tippe(t.object);
});
const sichtbar = (o) => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
const hebel = {};
function tippe(ziel) {
  for (let o = ziel; o; o = o.parent) {
    const h = /^(W\d)_Fst_(\w+)$/.exec(o.name); if (h && o.userData.bedienung) { tippeHebel(h[2], o); return; }
    const p = /^(W\d)_Stromabnehmer/.exec(o.name); if (p) { const n = p[1] === "W1" ? "Stromabnehmer1" : "Stromabnehmer2"; tonStart(); bewege(n, !offen[n]); melde("Stromabnehmer " + (offen[n] ? "gehoben" : "gesenkt")); knoepfe(); return; }
    const k = /^(W\d)_(Klappe|Kupplung)/.exec(o.name); if (k) { klappen(k[1] === "W1" ? "Kupplung_vorn" : "Kupplung_hinten"); return; }
    if (!clips[o.name + "_auf"]) continue; const auf = !offen[o.name]; if (auf && EINSTIEG.test(o.name) && tempo > 0.1) { melde("Das geht nur im Stand."); return; }
    tonStart(); const paar = /[LR]$/.test(o.name) && INNEN.test(o.name) ? ["L", "R"].map((q) => o.name.slice(0, -1) + q).filter((q) => clips[q + "_auf"]) : [o.name]; if (paar.length < 2) bewege(o.name, auf); else paar.forEach((q, i) => bewege(q, auf, i > 0)); melde((INNEN.test(o.name) ? "Innentür " : "Tür ") + (auf ? "auf" : "zu")); knoepfe(); return;
  }
}
function tippeHebel(n, o) {
  tonStart(); ton("schalter", o); const b = o.userData.bedienung;
  if (n === "Fahrschalter" || n === "AFB") { if (!zustand.fahrt) abfahren(); else { el("regler").value = Math.min(230, +el("regler").value + 20); el("regler").oninput(); } melde(`Sollgeschwindigkeit ${el("regler").value} km/h`); return; }
  if (n === "Zugbremse") { if (zustand.fahrt) abfahren(); melde("Bremse: der Zug hält an"); return; }
  if (/^Zeiger/.test(n)) { melde(b.titel); return; } const W = b.stufen_wert; hebel[n] = W ? ((hebel[n] ?? 1) + 1) % W.length : hebel[n] ? 0 : 1; stelle(n, W ? W[hebel[n]] : hebel[n], o); melde(b.titel);
}

// ------------------------------------------------------------------ Kameras: [Wagen (-1 = letzter), Ort, Blickpunkt, innen, Bildwinkel]; Wagenkoordinaten x nach vorn, y hoch, z rechts
const FST = [[11.52, 2.50, 0.0], [13.2, 2.16, 0.0], "fst", 86], KAMERA = {
  aussen: [0, [25.5, 2.4, 7.6], [9.2, 2.05, 0]], ende: [-1, [25.5, 2.4, 7.6], [9.2, 2.05, 0]], front: [0, [22.5, 2.3, 2.0], [12.5, 1.95, 0]], seite: [0, [4, 2.7, 19], [4, 2.1, 0]], dach: [0, [1.5, 10.5, 9.5], [-6.5, 3.8, 0]], sa: [-1, [-5.2, 6.1, 5.2], [-8.8, 4.7, 0]], dg: [1, [11.4, 1.15, 4.6], [9.4, 0.62, 0.9]], kuppel: [0, [18.3, 1.9, 3.1], [14.4, 1.15, 0]], uebergang: [1, [16.5, 2.9, 5.4], [12.9, 2.1, 0]],
  fst: [0, ...FST], fst2: [-1, ...FST], lounge: [0, [7.55, 2.74, 0.16], [10.7, 2.10, -0.02], "wagen", 80], klasse1: [0, [4.95, 2.72, -0.06], [-1.8, 2.10, 0.2], "wagen", 76], klasse2: [3, [-4.75, 2.70, 0.02], [2.4, 2.15, -0.12], "wagen", 76], restaurant: [2, [3.55, 2.74, -0.24], [8.6, 1.95, 0.42], "wagen", 74], bistro: [2, [-7.3, 2.74, -0.80], [-3.0, 2.12, -0.35], "wagen", 74],
  einstieg: [1, [7.55, 2.62, 0.0], [5.2, 1.95, -1.1], "wagen", 84], kinder: [2, [-7.62, 2.70, 0.24], [-9.6, 1.95, 0.75], "wagen", 82], wc: [1, [10.05, 2.86, 0.36], [10.75, 2.0, 1.05], "wagen", 88], rolliwc: [5, [-8.35, 2.86, -0.10], [-8.95, 2.0, -1.0], "wagen", 88],
};
let gewaehlt = null;
function matrix() { const w = drinnen ? kasten_[bezug] : wagen[bezug]; w.updateWorldMatrix(true, false); return w.matrixWorld.clone(); }          // Bezugssystem, in dem die Kamera mitfährt: drinnen der geneigte Kasten
function oberkante(M) { const u = drinnen ? quelle.setFromMatrixColumn(M, 1).normalize() : OBEN; if (camera.up.distanceToSquared(u) < 1e-10) return; camera.up.copy(u); controls._quat.setFromUnitVectors(camera.up, OBEN); controls._quatInverse.copy(controls._quat).invert(); }          // drinnen bleibt der Wagen gerade und der Horizont kippt
function ansicht(k, i) {
  const X = wurzel.userData, a = camera.aspect, letzter = wagen.length - 1; let P, T, winkel = 42, innen = ""; letzteAnsicht = k; gewaehlt = i ?? null; weit = false; fest = k === "gleis"; stossOrt = null;
  if (k === "ganz") {                                                // ganzer Zug: breit von der Seite, im Hochformat schräg am führenden Wagen entlang
    bezug = 3; weit = true; const L = X.laenge, r = richtung; if (a > 1.25) { T = V3(0, 2, 0); P = V3(0, 26, (L / 2 + 14) / (Math.tan(THREE.MathUtils.degToRad(21)) * a)); } else { T = V3(r * L * 0.24, 1, 0); P = V3(r * (L / 2 + 34), 22, 38); }
  } else if (k === "gleis") { bezug = ende(); amGleis(); return; }          // neben dem Gleis stehen, der Zug fährt vorbei
  else if (k === "wagen") { bezug = i; const w = X.wagen[i], l = w.drehzapfenabstand / 2 + 3.4, d = l * 1.05 + 5.5; T = V3(0, 2.2, 0); P = V3(l * 0.62, 3.9, d * 1.22); }          // einzelner Wagen schräg von vorn
  else { let p, t, b; [b, p, t, innen, winkel] = KAMERA[k]; bezug = b < 0 ? letzter : b; if (k === "aussen" && richtung < 0) bezug = 0; P = V3(...p); T = V3(...t); }
  winkel ||= 42; innen ||= ""; if (!innen && k !== "ganz" && X.wagen[bezug].gedreht) P.z *= -1;          // von der Sonnenseite, ohne Masten davor
  if (!innen && seite < 0) P.z *= -1; if (innen === "wagen" && seite < 0 && !/wc/.test(k)) { const d = T.clone().sub(P); T.set(P.x - d.x, T.y, P.z + d.z * 0.3); } if (drinnen !== innen) { drinnen = innen; setzeLicht(); } camera.fov = winkel; camera.updateProjectionMatrix();
  if (!innen && k !== "ganz" && a < 1.5) P = T.clone().add(P.sub(T).multiplyScalar(Math.min(1.9, 1.5 / a)));
  const M = matrix(); oberkante(M); camera.position.copy(P.applyMatrix4(M)); controls.target.copy(T.applyMatrix4(M)); controls.minDistance = innen ? 0.05 : 1; controls.update(); sonnenstand(); letzteSchwellen(); if (k !== "wagen" && el("k-" + k)) el("wagenwahl").value = ""; for (const b of document.querySelectorAll("[id^=k-]")) setze(b, b.id === "k-" + k); zeichne(true);
}
for (const b of document.querySelectorAll("[id^=k-]")) b.onclick = () => { if (zug) ansicht(b.id.slice(2)); };
controls.addEventListener("change", () => zeichne(false));
let fest = false, stand = 0;                                      // Kamera steht fest am Gleis; stand = Gleisort
function amGleis() {
  const L = wurzel.userData.laenge / 2, r = richtung; stand = ortAuf(r * L) + r * 100; const g = gleis(stand), q = 7.5 * seite, a = gleis(ortAuf(r * L)); drinnen = ""; oberkante(); setzeLicht(); camera.fov = 42; camera.position.set(g.x + Math.sin(g.w) * q, 1.7, g.z + Math.cos(g.w) * q); controls.minDistance = 1; controls.target.set(a.x, 2.2, a.z); camera.updateProjectionMatrix(); sonnenstand(); letzteSchwellen(); el("wagenwahl").value = ""; for (const b of document.querySelectorAll("[id^=k-]")) setze(b, b.id === "k-gleis"); zeichne(true);
}

// ------------------------------------------------------------------ Ton: Motorwagen, Rollen, Türen, Schienenstöße; Lautstärke nach Entfernung
let klang = null, ctx = null, stossOrt = null; const vorher = [], quelle = new THREE.Vector3(), quer = new THREE.Vector3(), schachtel = new THREE.Box3();
function tonStart() {                                             // nur aus einem Tippen heraus erlaubt
  if (!rohdaten) return; if (klang) { if (ctx.state !== "running") ctx.resume(); return; } const d = klangdaten(rohdaten); if (!d) return; if (navigator.audioSession) navigator.audioSession.type = "playback";
  ctx ||= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); klang = new Zugklang(ctx, d); klang.laut(zustand.ton ? 1 : 0); motorwagen = d.klang.loks.map((n) => wagen.findIndex((w) => w.name === n));
}
let motorwagen = [];
const mitte = (o) => { if (!o.userData.mitte) { schachtel.setFromObject(o); o.userData.mitte = o.worldToLocal(schachtel.getCenter(new THREE.Vector3())); } return o.localToWorld(o.userData.mitte.clone()); };          // Mitte eines Bauteils in der Welt
function hoere(p) { const v = p.clone().sub(camera.position), d = v.length(); quer.setFromMatrixColumn(camera.matrixWorld, 0); return { abstand: d, links: v.dot(quer) / (d + 3) }; }
function ton(name, o, wie = {}) { if (!klang || !zustand.ton || !o) return; const W = wagen.find((w) => { for (let q = o; q; q = q.parent) if (q === w) return true; return false; }); klang.spiele(name, { ...hoere(wagen.includes(o) ? o.localToWorld(V3(o === wagen[ende()] ? 11 : 0, 1.5, 0)) : mitte(o)), dumpf: !!drinnen && W !== wagen[bezug], ...wie }); }
function geraeusch(n, auf) { const i = /_(vorn|1)$|1$/.test(n) ? 0 : wagen.length - 1; if (/^Stromabnehmer/.test(n)) ton(auf ? "stromabnehmer_heben" : "stromabnehmer_senken", wagen[n === "Stromabnehmer1" ? 0 : wagen.length - 1]); else if (/^Kupplung/.test(n)) ton("kupplung", wagen[i]); else ton(INNEN.test(n) ? "innentuer" : auf ? "tuer_auf" : "tuer_zu", zug.getObjectByName(n)); }
function tonSchritt(dt, last) {
  if (!klang) return; const X = wurzel.userData, D = [], halb = (i) => X.wagen[i].laenge / 2 - 2;
  const naechster = (i) => { const w = wagen[i], p = w.worldToLocal(camera.position.clone()); p.set(THREE.MathUtils.clamp(p.x, -halb(i), halb(i)), 1, 0); return hoere(w.localToWorld(p)); };
  const loks = motorwagen.map((i, k) => { const h = naechster(i), n = h.abstand, weg = dt > 0 && vorher[k] !== undefined ? (n - vorher[k]) / dt : 0; vorher[k] = n; D.push(fest ? 340 / (340 + THREE.MathUtils.clamp(weg, -70, 70)) : 1); return { abstand: Math.max(n, drinnen ? 9 : 5), links: h.links, hier: false }; });
  let nah = { abstand: 1e9, links: 0 }; wagen.forEach((w, i) => { const h = naechster(i); if (h.abstand < nah.abstand) nah = h; });
  klang.setze({ kmh: tempo * 3.6, last, doppler: D }); klang.hoerer({ loks, wagen: nah, innen: drinnen ? "wagen" : false });
}
function stoesse() {                                              // jede Achse klopft an Isolierstößen: am Gleis genau vor dem Hörer, sonst alle 260 m
  if (!klang || !zustand.ton || tempo < 1) return; const o = (fest ? "f" : "z") + stand, neuer = o !== stossOrt; stossOrt = o;
  for (const a of achsen) { const s = ortAuf(a.x), n = fest ? (s > stand ? 1 : 0) : Math.floor(s / 260), vor = a.n; a.n = n; if (neuer || n === vor) continue; const g = gleis(fest ? stand : Math.max(n, vor) * 260), h = hoere(quelle.set(g.x, 0.2, g.z)); if (h.abstand < 34) klang.spiele("schienenstoss", { ...h, pegel: Math.min(1, (tempo / 30) ** 0.8) * 0.6, dumpf: !!drinnen, rate: 0.96 + 0.08 * Math.random() }); }
}

// ------------------------------------------------------------------ Schleife: gezeichnet wird nur, wenn sich etwas ändert
const uhr = new THREE.Clock();
let zaehl = 0;
function mitfahren(tun) { const inv = matrix().invert(), p = camera.position.clone().applyMatrix4(inv), t = controls.target.clone().applyMatrix4(inv); tun(); const M = matrix(); camera.position.copy(p.applyMatrix4(M)); controls.target.copy(t.applyMatrix4(M)); oberkante(M); }          // Kamera bleibt im Bezugssystem des Wagens
function schleife() {
  requestAnimationFrame(schleife);
  const dt = Math.min(uhr.getDelta(), 0.05);
  if (zug) {
    if (Object.values(clips).some((c) => { const a = mixer.existingAction(c); return a && a.isRunning(); })) { mixer.update(dt); zeichne(true); }
    const soll = zustand.fahrt && performance.now() > abfahrt ? Number(el("regler").value) / 3.6 : 0, a = tempo < soll ? Math.min(0.55, 19 / Math.max(1, tempo)) : 0.95, w = soll - tempo, last = w > 0.05 ? 1 : w < -0.05 ? -1 : tempo > 0 ? 0.35 : 0; tempo += THREE.MathUtils.clamp(w, -a * dt, a * dt);
    tonSchritt(dt, last); pultSchritt(dt, last); if (soll === 0 && !gequietscht && tempo > 0 && tempo * 3.6 < 13 && last < 0) { gequietscht = true; ton("bremse_quietschen", wagen[bezug], { abstand: Math.max(3, hoere(wagen[bezug].position).abstand - 8) }); }
    if (tempo > 0) {
      const weg = richtung * tempo * dt;
      if (fest) { S += weg; aufGleis(dt); const r = richtung, L = wurzel.userData.laenge / 2, kopf = ortAuf(r * L); if (r * (ortAuf(-r * L) - stand) > 160) amGleis(); else { const g = gleis(r * (kopf - stand) > 40 ? stand + r * 55 : kopf - r * 6); controls.target.lerp(quelle.set(g.x, 2.2, g.z), Math.min(1, dt * 6)); } }
      else mitfahren(() => { S += weg; aufGleis(dt); });
      stoesse();
    } else if (neigung.some((q) => Math.abs(q.w - hand) > 1e-4)) mitfahren(() => { if (neige(dt)) zeichne(true); });
    if (tempo > 0 || el("tempo").textContent !== "0 km/h") { if (tempo === 0 || (zaehl = (zaehl + 1) % 6) === 0) el("tempo").textContent = Math.round(tempo * 3.6) + " km/h"; }
  }
  controls.update();
  if (!neu) return; neu = false; if (zug) sichtweite(); if (schatten) { renderer.shadowMap.needsUpdate = true; schatten = false; }
  scheinen(); renderer.render(scene, camera);
}
function dockhoehe() { document.documentElement.style.setProperty("--dock", el("dock").offsetHeight + "px"); groesse(); }
function fenster() { const h = window.innerHeight, o = window.innerWidth < 620 ? document.querySelector("header").offsetHeight : 0; return [o, Math.max(120, h - o - el("dock").offsetHeight)]; }          // freie Fläche zwischen Kopf und Bedienfeld: Oberkante, Höhe
function groesse() {
  const b = window.innerWidth, h = window.innerHeight, [o, frei] = fenster(); renderer.setSize(b, h);
  camera.aspect = b / frei; camera.setViewOffset(b, frei, 0, -o, b, h); camera.updateProjectionMatrix(); zeichne(false);       // Bildmitte liegt in der freien Fläche
}
window.addEventListener("resize", dockhoehe);
document.addEventListener("visibilitychange", () => { if (ctx) document.hidden ? ctx.suspend() : ctx.resume(); });
window.__zug = { THREE, KAMERA, scene, camera, controls, renderer, zustand, ansicht, reiter, setzeZeile, setzeLicht, setzeStreifen, aufGleis, zeichne, bewege, gruppe, spiele, tippe, tippeHebel, abfahren, gleis, GLEIS, knoepfe, tonStart, Zugklang, klangdaten, sichtweite, stelle, pult, hoere, namen, GRUPPE, matrix, get pulte() { return pulte; }, get neigung() { return neigung; }, get schein() { return schein; }, get raeume() { return raeume; }, get rohdaten() { return rohdaten; }, get klang() { return klang; }, get offen() { return offen; }, get zug() { return laedt ? null : zug; }, get wurzel() { return wurzel; }, get wagen() { return wagen; }, get dgs() { return dgs; }, get clips() { return clips; }, get mixer() { return mixer; }, get stoffe() { return stoffe; }, get S() { return S; }, set S(v) { mitfahren(() => { S = v; aufGleis(); }); }, get tempo() { return tempo; }, set tempo(v) { tempo = v; }, get hand() { return hand; }, set hand(v) { hand = v; }, get richtung() { return richtung; } };
dockhoehe(); knoepfe(); lade(); schleife();
