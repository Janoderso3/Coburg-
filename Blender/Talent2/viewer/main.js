// 3D-Betrachter für den Talent 2, Baureihe 442, des Franken-Thüringen-Express (three.js). Lädt die GLB aus ../modelle, spielt
// die eingebauten Animationen, schaltet Lichter und Anzeigen und fährt den Zug über einen geschlossenen Gleisring: Die fünf
// Drehgestelle folgen dem Gleis, die Wagen ihren Drehpunkten; benachbarte Wagen teilen sich ein Jakobsdrehgestell.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const el = (id) => document.getElementById(id);
const DATEI = window.T2_DATEI || "../modelle/br442_ftx.glb";
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;               // hält Verkehrsrot farbtreu
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;                          // nur neu rechnen, wenn sich etwas bewegt
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(42, 1, 0.05, 4000);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxDistance = 400;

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
const TAG = { ...himmel([[0, "#4d86c0"], [0.30, "#8fb8dc"], [0.47, "#dbe7f0"], [0.50, "#e6ecef"], [0.52, "#a3a48e"], [1, "#6c6c58"]]), nebel: 0xdfe8ee, sonne: 3.0, hemi: 0.55, umg: 0.95 };
// Räume bekommen ein eigenes, neutrales Umgebungslicht: Decke hell, Wände warm, Boden dunkel
const RAUM = himmel([[0, "#ffffff"], [0.25, "#fff8ea"], [0.5, "#d6d1c6"], [0.72, "#d8d4ca"], [1, "#e2ddd2"]]).umgebung;          // unten hell: Boden und Sitze werfen Licht an die Decke zurück
const RAUM_FS = himmel([[0, "#f2f2ee"], [0.25, "#ffffff"], [0.5, "#ffffff"], [0.72, "#f2f1ee"], [1, "#e4e3e2"]]).umgebung;          // Führerstand: große Scheibe, helles Licht von allen Seiten
const NACHT = { ...himmel([[0, "#050a16"], [0.35, "#0b1428"], [0.49, "#1c2740"], [0.52, "#0a0c0e"], [1, "#050606"]]), nebel: 0x121a2b, sonne: 0.22, hemi: 0.28, umg: 1.0 };
scene.fog = new THREE.Fog(0xffffff, 250, 1500);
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
  const R1 = 350, R2 = 300, U = 60, a = 40 * Math.PI / 180;       // Rechtsbogen, Linksbogen, Übergang, Winkel
  const teile = [];                                               // [Länge, Krümmung am Anfang, am Ende]
  const bogen = (w, r) => { const k = Math.sign(w) / r, l = Math.abs(w) * r - U; teile.push([U, 0, k], [l, k, k], [U, k, 0]); };
  for (let i = 0; i < 2; i++) { teile.push([170, 0, 0]); bogen(-a, R1); teile.push([80, 0, 0]); bogen(Math.PI + 2 * a, R2); teile.push([80, 0, 0]); bogen(-a, R1); teile.push([170, 0, 0]); }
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
  const G = GLEIS, t = (((s % G.L) + G.L) % G.L) / G.h, i = Math.min(Math.floor(t), G.n - 1), f = t - i;
  ziel.x = G.x[i] + (G.x[i + 1] - G.x[i]) * f; ziel.z = G.z[i] + (G.z[i + 1] - G.z[i]) * f;
  ziel.w = G.w[i] + (G.w[i + 1] - G.w[i]) * f; ziel.k = G.k[i] + ((i + 1 < G.n ? G.k[i + 1] : 0) - G.k[i]) * f;
  return ziel;
}

const schwellen = (() => {
  const stoff = (farbe, rauh, metall = 0) => new THREE.MeshStandardMaterial({ color: farbe, roughness: rauh, metalness: metall });
  const band = (profil, schritt, mat) => {                         // Querschnitt [quer, hoch] am Gleis entlang ziehen
    const m = Math.floor(GLEIS.L / schritt), P = [], I = [], q = profil.length;
    for (let i = 0; i <= m; i++) { const g = gleis(i * GLEIS.L / m); for (const [a, b] of profil) P.push(g.x + Math.sin(g.w) * a, b, g.z + Math.cos(g.w) * a); }
    for (let i = 0; i < m; i++) for (let j = 0; j < q - 1; j++) { const a = i * q + j; I.push(a, a + 1, a + q, a + 1, a + q + 1, a + q); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); geo.setIndex(I); geo.computeVertexNormals();
    const o = new THREE.Mesh(geo, mat); o.receiveShadow = true; o.frustumCulled = false; scene.add(o); return o;
  };
  const schotter = stoff(0x8b8478, 1); schotter.side = THREE.DoubleSide;
  band([[-2.9, -0.62], [-1.75, -0.20], [1.75, -0.20], [2.9, -0.62]], 4, schotter);
  const stahl = stoff(0x9a948c, 0.35, 0.8), rost = stoff(0x5d4a3c, 0.8, 0.2); stahl.side = rost.side = THREE.DoubleSide;
  for (const s of [-1, 1]) { const y = s * 0.7535; band([[y - 0.036, -0.012], [y - 0.030, 0], [y + 0.030, 0], [y + 0.036, -0.012]], 3, stahl); band([[y - 0.075, -0.165], [y - 0.010, -0.140], [y - 0.010, -0.040], [y - 0.036, -0.012], [y + 0.036, -0.012], [y + 0.010, -0.040], [y + 0.010, -0.140], [y + 0.075, -0.165]], 3, rost); }
  const boden = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000), stoff(0x7f8c5c, 1)); boden.rotation.x = -Math.PI / 2; boden.position.y = -0.62; boden.receiveShadow = true; scene.add(boden);
  // Schwellen nur rund um den Zug, sie wandern mit
  const N = 640, sw = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.2, 2.6), stoff(0x8c8880, 0.9), N); sw.receiveShadow = true; sw.frustumCulled = false; scene.add(sw);
  // Bäume in der Landschaft, abseits des Gleises
  const zufall = (() => { let a = 442; return () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; })();
  const baum = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), stoff(0xffffff, 1), 900), stamm = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.24, 1, 6), stoff(0x5a4632, 1), 900);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), f = new THREE.Color(); let j = 0;
  while (j < 900) {
    const s = zufall() * GLEIS.L, g = gleis(s), ab = (zufall() < 0.5 ? -1 : 1) * (24 + 190 * zufall() ** 1.6), x = g.x + Math.sin(g.w) * ab, z = g.z + Math.cos(g.w) * ab;
    let frei = true; for (let i = 0; i < GLEIS.n && frei; i += 8) frei = (GLEIS.x[i] - x) ** 2 + (GLEIS.z[i] - z) ** 2 > 500;
    if (!frei || Math.hypot(x - 40, z) < 75) continue;
    const h = 4 + 7 * zufall(), b = h * (0.26 + 0.12 * zufall());
    baum.setMatrixAt(j, m.compose(V3(x, h * 0.62 - 0.6, z), q.setFromAxisAngle(V3(0, 1, 0), zufall() * 6), V3(b, h * 0.42, b))); baum.setColorAt(j, f.setHSL(0.22 + 0.05 * zufall(), 0.30, 0.36 + 0.14 * zufall()));
    stamm.setMatrixAt(j, m.compose(V3(x, h * 0.12 - 0.6, z), q.identity(), V3(1, h * 0.4, 1))); j++;
  }
  scene.add(baum, stamm);
  let letzte = null; const g = {}, Y = V3(0, 1, 0), p = V3(0, 0, 0), eins = V3(1, 1, 1);
  return (S) => {
    const i0 = Math.round(S / 0.6); if (i0 === letzte) return; letzte = i0;
    for (let i = 0; i < N; i++) { const s = (i0 - N / 2 + i) * 0.6; gleis(s, g); sw.setMatrixAt(((i0 + i) % N + N) % N, m.compose(p.set(g.x, -0.265, g.z), q.setFromAxisAngle(Y, g.w), eins)); }
    sw.instanceMatrix.needsUpdate = true;
  };
})();

// ------------------------------------------------------------------ Modell
const zustand = { tl: false, tr: false, it: false, ft: false, stufen: false, sa: true, kuppeln: false, licht: true, fern: false, vorn: 1, innen: true, fs: false, taster: false, signal: false, ziel: true, nacht: false, fahrt: false };
let zug = null, wurzel = null, mixer = null, clips = {}, wagen = [], dgs = [], paare = [], balg = [], radsaetze = [], lichter = {}, stoffe = new Map(), schein = [];
let zielJ = 0, zielPhase = 0, S = 60, start = 60, tempo = 0, neu = true, schatten = true;
const offen = {};
const zeichne = (mitSchatten) => { neu = true; if (mitSchatten) schatten = true; };

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
function lade() {
  const mb = (b) => (b / 1e6).toFixed(1).replace(".", ",");
  loader.load(DATEI, aufbauen, (e) => {
    const g = window.T2_BYTES || (e.lengthComputable ? e.total : 0);
    if (g) el("balken").value = Math.min(1, e.loaded / g);
    el("ladetext").textContent = g ? `${mb(Math.min(e.loaded, g))} von ${mb(g)} MB geladen` : `${mb(e.loaded)} MB geladen`;
  }, (e) => { el("ladetext").textContent = "Das Modell ließ sich nicht laden: " + (e.message || e) + ". Bitte die Seite neu laden."; el("balken").hidden = true; });
}

function aufbauen(gltf) {
  zug = gltf.scene; scene.add(zug); wurzel = zug.children.find((o) => o.userData.wagen) || zug.children[0] || zug; const X = wurzel.userData, hol = (n) => zug.getObjectByName(n);
  mixer = new THREE.AnimationMixer(zug); clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c])); lichter = X.lichter || {};
  zug.traverse((o) => {
    if (!o.isMesh) return; const teil = teilname(o); for (const m of [].concat(o.material)) stoffe.set(m.uuid, m);
    o.castShadow = /Huelle|Kupplung|_DG|Jakobs|_Tuer|tuer_|Uebergang|Stromabnehmer/.test(teil); o.receiveShadow = !/Licht|Glas$/.test(teil);
  });
  const D = [...X.drehgestelle].sort((a, b) => b.x - a.x); dgs = D.map((d) => hol(d.name)); wagen = X.wagen.map((w) => hol(w.name)); balg = X.wagen.slice(1).map((_, i) => hol(`Uebergang${i + 1}`));
  paare = X.wagen.map((w) => D.map((d, i) => (d.wagen.includes(w.name) ? dgs[i] : null)).filter(Boolean));      // vorderer und hinterer Drehpunkt jedes Wagens
  for (const d of dgs) wurzel.attach(d);                           // Drehgestelle laufen selbst auf dem Gleis, die Wagen folgen ihnen
  for (const w of [...wagen, ...dgs, ...balg]) { w.userData.q0 = w.quaternion.clone(); w.userData.x0 = w.position.x; w.userData.y0 = w.position.y; }
  wagen.forEach((w, i) => baueSchein(w, i, schein));
  for (const d of dgs) d.traverse((o) => { if (/Radsatz\d$/.test(o.name)) { o.userData.q0 = o.quaternion.clone(); radsaetze.push({ o, r: o.userData.radius || 0.4, vz: Math.abs(d.userData.q0.y) > 0.7 ? 1 : -1 }); } });
  el("ziel").replaceChildren(...(X.zugziele || []).map((z, j) => { const o = document.createElement("option"); o.value = j; o.textContent = z || "(dunkel)"; return o; }));
  el("info").textContent = `442 270 Franken-Thüringen-Express, ${X.laenge.toFixed(2).replace(".", ",")} m`;
  for (const m of stoffe.values()) for (const [r, k] of [["innen", "stoffe_fahrgastraum"], ["fs", "stoffe_fuehrerstand"]]) if ((X[k] || []).includes(m.name)) { m.userData.raum = r; m.envMap = r === "fs" ? RAUM_FS : RAUM; }
  GRUPPEN = gruppen(X); const c = clips.Stromabnehmer_heben; if (c) { spiele("Stromabnehmer_heben", true); mixer.clipAction(c).time = c.duration; }
  aufGleis(); setzeZiel(0); setzeLicht(); ansicht("aussen"); knoepfe(); el("laden").hidden = true; mixer.update(0.001); zeichne(true);
}
// Lichtschein vor den Lampen (nur bei Nacht)
let SCHEINBILD = null;
function baueSchein(w, i, liste) {
  if (!w.getObjectByName(w.name + "_Licht_Spitze")) return;
  if (!SCHEINBILD) {
    const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), v = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, "rgba(255,255,255,.95)"], [0.10, "rgba(255,255,255,.55)"], [0.35, "rgba(255,255,255,.12)"], [1, "rgba(255,255,255,0)"]].forEach(([a, f]) => v.addColorStop(a, f)); g.fillStyle = v; g.fillRect(0, 0, 128, 128); SCHEINBILD = new THREE.CanvasTexture(c);
  }
  for (const [rot, x, y, z] of [[false, 11.12, 1.856, 0.71], [false, 11.12, 1.856, -0.71], [false, 9.84, 3.664, 0], [true, 11.12, 1.853, 0.71], [true, 11.12, 1.853, -0.71]]) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: SCHEINBILD, color: rot ? 0xff2a14 : 0xfff1d6, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
    s.position.set(x, y, z); s.scale.setScalar(rot ? 0.7 : 1.4); s.userData = { vorn: i === 0, rot }; s.raycast = () => {}; w.children.find((k) => /_Kasten$/.test(k.name)).add(s); liste.push(s);
  }
}
const teilname = (o) => { while (o && /_\d+$/.test(o.name) && o.parent && o.parent.isGroup && o.parent.name && !/^BR\d+/.test(o.parent.name)) o = o.parent; return o ? o.name : ""; };

// Wagen, Drehgestelle und Übergänge auf das Gleis setzen; S = Lage des vordersten Drehzapfens
const Y = V3(0, 1, 0), QX = new THREE.Quaternion(), ZA = V3(0, 0, 1);
function aufGleis() {
  const x0 = dgs[0].userData.x0, l = new Map(dgs.map((d) => [d, gleis(S - (x0 - d.userData.x0))]));
  for (const d of dgs) { const g = l.get(d); d.position.set(g.x, d.userData.y0, g.z); d.quaternion.setFromAxisAngle(Y, g.w).multiply(d.userData.q0); }
  const lage = paare.map(([a, b], i) => {
    const p = l.get(a), q = l.get(b), w = Math.atan2(-(p.z - q.z), p.x - q.x), W = wagen[i];
    W.position.set((p.x + q.x) / 2, W.userData.y0, (p.z + q.z) / 2); W.quaternion.setFromAxisAngle(Y, w).multiply(W.userData.q0); return w;
  });
  balg.forEach((b, i) => {                                         // Übergang über dem gemeinsamen Drehgestell, halb zwischen beiden Wagen gedreht
    const A = wagen[i], B = wagen[i + 1], da = b.userData.x0 - A.userData.x0, db = b.userData.x0 - B.userData.x0;
    b.position.set((A.position.x + Math.cos(lage[i]) * da + B.position.x + Math.cos(lage[i + 1]) * db) / 2, b.userData.y0, (A.position.z - Math.sin(lage[i]) * da + B.position.z - Math.sin(lage[i + 1]) * db) / 2);
    b.quaternion.setFromAxisAngle(Y, Math.atan2(Math.sin(lage[i]) + Math.sin(lage[i + 1]), Math.cos(lage[i]) + Math.cos(lage[i + 1]))).multiply(b.userData.q0);
  });
  for (const { o, r, vz } of radsaetze) o.quaternion.copy(o.userData.q0).multiply(QX.setFromAxisAngle(ZA, vz * (S - start) / r));
  schwellen(S - (x0 - (bezug < 0 ? 0 : wagen[bezug].userData.x0)));
  sonnenstand(); const v = zustand.vorn > 0 ? wagen[0] : wagen[wagen.length - 1]; v.updateMatrixWorld(); kegel.position.copy(v.localToWorld(V3(11.2, 1.8, 0))); kegel.target.position.copy(v.localToWorld(V3(48, -0.4, 0))); zeichne(true);
}
function sonnenstand() {                                           // Schatten nur um den betrachteten Zugteil, bei Gesamtansichten größer
  const m = bezug < 0 ? mitte().position : wagen[bezug].position, w = bezug < 0 ? wurzel.userData.laenge / 2 + 6 : 34; sonne.target.position.copy(m); sonne.position.copy(m).add(V3(48, 78, 56));
  const c = sonne.shadow.camera; if (c.right !== w) { Object.assign(c, { left: -w, right: w, top: w, bottom: -w, far: 230 }); c.updateProjectionMatrix(); } schatten = true;
}

// ------------------------------------------------------------------ Lichter, Anzeigen
function setzeLicht() {
  if (!zug) return;
  const Z = zustand, H = Z.nacht ? NACHT : TAG, v = Z.vorn > 0;
  scene.background = H.bild; scene.environment = H.umgebung; scene.environmentIntensity = H.umg; scene.fog.color.set(H.nebel); sonne.intensity = H.sonne; hemi.intensity = H.hemi;
  kegel.intensity = Z.nacht && Z.licht ? (Z.fern ? 1600 : 500) : 0;
  const an = { Licht_Spitze: Z.licht && v, Licht_Schluss: Z.licht && v, Licht_Fernlicht: Z.licht && Z.fern && v, Licht_Spitze_hinten: Z.licht && !v, Licht_Schluss_vorn: Z.licht && !v, Licht_Fernlicht_hinten: Z.licht && Z.fern && !v,
               Innenlicht: Z.innen, Licht_Fuehrerstand: Z.fs, Licht_Tuertaster: Z.taster, Licht_Tuersignal: Z.signal || Z.warnt, Zugziel: Z.ziel, Licht_Fahrgastinfo: Z.ziel, Licht_Anzeige_Tacho: Z.licht, Licht_Anzeige_EBuLa: Z.licht, Licht_Anzeige_Technik: Z.licht, Licht_Anzeige_Zugfunk: Z.licht };
  for (const m of stoffe.values()) {
    const L = lichter[m.name];
    if (L) {
      if (Array.isArray(L.farbe)) m.emissive.setRGB(...L.farbe, THREE.LinearSRGBColorSpace); else m.emissive.setRGB(1, 1, 1);
      m.emissiveIntensity = an[m.name] ? L.staerke : 0;
    } else if (m.userData.raum) {
      const innen = m.userData.raum === "innen";
      m.envMapIntensity = Z.nacht ? (Z[m.userData.raum] ? (innen ? 1.05 : 0.6) : 0.04) : (innen ? 0.5 : 0.74) + (Z[m.userData.raum] ? (innen ? 0.45 : 0.4) : 0);
    }
  }
  for (const s of schein) { s.visible = Z.nacht && Z.licht && (s.userData.vorn === v) !== s.userData.rot; if (!s.userData.rot) s.scale.setScalar(Z.fern ? 2.2 : 1.4); }
  zeichne(false);
}
// Zugziel: zwei Zeilen je Ziel; Fahrgastinfo: ein Rasterfeld je Ziel
function verschiebe(name, u, v) {
  for (const m of stoffe.values()) if (m.name === name) for (const t of new Set([m.map, m.emissiveMap])) if (t) { t.userData.basis ||= t.offset.clone(); t.offset.set(t.userData.basis.x + u, t.userData.basis.y + v); }
  zeichne(false);
}
function zeile(r) { const n = 2 * (wurzel.userData.zugziele || []).length; if (n) verschiebe("Zugziel", 0, r / n); }
function setzeZiel(j) {
  const X = wurzel.userData, [sp, ze] = X.fahrgastinfo_raster || [1, 1], u = (X.zugziel_ueber || [])[j]; zielJ = j; zielPhase = 0; zeile(2 * j); verschiebe("Licht_Fahrgastinfo", (j % sp) / sp, Math.floor(j / sp) / ze); el("ziel").value = j;
  el("ueber").textContent = u ? "über " + u : "";
}
setInterval(() => { if (zug && (wurzel.userData.zugziel_ueber || [])[zielJ]) { zielPhase = 1 - zielPhase; zeile(2 * zielJ + zielPhase); } }, 3500);

// ------------------------------------------------------------------ Animationen
function spiele(name, vor) {
  const c = clips[name]; if (!c) return;
  const a = mixer.clipAction(c); a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.enabled = true;
  if (!vor && !a.isRunning() && a.time === 0) return;
  a.paused = false; a.timeScale = vor ? 1 : -1; if (!a.isRunning()) a.play();
}
function tuer(name, auf) { if (!!offen[name] === auf) return; offen[name] = auf; spiele(name + "_auf", auf); if (!auf && /_Tuer_[LR]$/.test(name)) warnen(); }
let warnzeit = 0;
function warnen() { clearTimeout(warnzeit); zustand.warnt = true; setzeLicht(); warnzeit = setTimeout(() => { zustand.warnt = false; setzeLicht(); }, 2800); }
let GRUPPEN = { tl: [], tr: [], it: [], ft: [] };
function gruppen(X) {
  const seite = (links) => X.wagen.map((w) => `${w.name}_Tuer_${links !== !!w.gedreht ? "L" : "R"}`), finde = (r) => Object.keys(clips).filter((n) => r.test(n)).map((n) => n.slice(0, -4));      // in Fahrtrichtung, der letzte Wagen ist gedreht
  return { tl: seite(true), tr: seite(false), it: finde(/^W\d_(WC_Tuer|Fst_Tuer|Glastuer)_auf$/), ft: finde(/^W\d_Fuehrerstandstuer_[LR]_auf$/) };
}
function gruppe(k, auf) { zustand[k] = auf; for (const t of GRUPPEN[k]) if (clips[t + "_auf"]) tuer(t, auf); knoepfe(); }

// ------------------------------------------------------------------ Bedienung
const TASTEN = { "b-tl": "tl", "b-tr": "tr", "b-it": "it", "b-ft": "ft", "b-stufen": "stufen", "b-sa": "sa", "b-licht": "licht", "b-fern": "fern", "b-innen": "innen", "b-fs": "fs", "b-taster": "taster", "b-signal": "signal", "b-ziel": "ziel", "b-nacht": "nacht", "b-kuppeln": "kuppeln", "b-fahrt": "fahrt" };
function knoepfe() {
  for (const [id, k] of Object.entries(TASTEN)) { el(id).classList.toggle("an", !!zustand[k]); el(id).setAttribute("aria-pressed", !!zustand[k]); }
  el("b-fahrt").textContent = zustand.fahrt ? "Anhalten" : "Abfahren";
}
for (const k of ["licht", "fern", "innen", "fs", "taster", "signal", "ziel", "nacht"]) el("b-" + k).onclick = () => { zustand[k] = !zustand[k]; if (k === "fern" && zustand.fern) zustand.licht = true; setzeLicht(); knoepfe(); };
for (const k of ["tl", "tr", "it", "ft"]) el("b-" + k).onclick = () => { if (k !== "it" && !zustand[k] && tempo > 0.1) { melde("Türen öffnen nur im Stand."); return; } gruppe(k, !zustand[k]); };
el("b-stufen").onclick = () => { if (!zustand.stufen && tempo > 0.1) { melde("Trittstufen fahren nur im Stand aus."); return; } stufen(!zustand.stufen); };
function stufen(aus) { zustand.stufen = aus; spiele("Tritte_links_aus", aus); spiele("Tritte_rechts_aus", aus); knoepfe(); }
el("b-richt").onclick = () => { zustand.vorn *= -1; zustand.licht = true; setzeLicht(); aufGleis(); knoepfe(); };
el("b-sa").onclick = () => { zustand.sa = !zustand.sa; spiele("Stromabnehmer_heben", zustand.sa); knoepfe(); };
el("b-wisch").onclick = () => { const c = clips.Wischer; if (c) mixer.clipAction(c).reset().setLoop(THREE.LoopRepeat, 3).play(); };
el("b-kuppeln").onclick = () => { zustand.kuppeln = !zustand.kuppeln; spiele("Kupplung_vorn", zustand.kuppeln); spiele("Kupplung_hinten", zustand.kuppeln); knoepfe(); };
el("b-fahrt").onclick = () => {
  zustand.fahrt = !zustand.fahrt; if (zustand.fahrt) { if (!zustand.sa) { zustand.sa = true; spiele("Stromabnehmer_heben", true); } for (const k of ["tl", "tr", "ft"]) { gruppe(k, false); for (const t of GRUPPEN[k]) tuer(t, false); } if (zustand.stufen) stufen(false); } knoepfe();
};
el("regler").oninput = () => { el("soll").textContent = el("regler").value + " km/h"; };
el("ziel").onchange = () => setzeZiel(parseInt(el("ziel").value, 10));
const REITER = ["ansicht", "tueren", "licht", "ziel", "fahrt"];
function reiter(k) { for (const r of REITER) { el("f-" + r).hidden = r !== k; el("r-" + r).setAttribute("aria-selected", r === k); } dockhoehe(); }
for (const r of REITER) el("r-" + r).onclick = () => reiter(r);
let meldezeit = 0;
function melde(t) { el("status").textContent = t; clearTimeout(meldezeit); meldezeit = setTimeout(() => { el("status").textContent = ""; }, 1800); }

// Einzelne Tür antippen; Ziehen dreht weiter die Kamera
const strahl = new THREE.Raycaster(), maus = new THREE.Vector2(); let druck = null;
renderer.domElement.addEventListener("pointerdown", (e) => { druck = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener("pointerup", (e) => {
  if (!zug || !druck || Math.hypot(e.clientX - druck[0], e.clientY - druck[1]) > 6) return;
  const r = renderer.domElement.getBoundingClientRect(); maus.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); strahl.setFromCamera(maus, camera);
  const t = strahl.intersectObject(zug, true).find((q) => q.object.visible && !/_(Innenglas|Glas)$/.test(teilname(q.object))); if (!t) return;
  for (let o = t.object; o; o = o.parent) {
    const m = /^(W(\d)_(?:Tuer_([LR])|Fuehrerstandstuer_([LR])|WC_Tuer|Fst_Tuer|Glastuer))(?:_vorn|_hinten)?$/.exec(o.name); if (!m) continue;
    const s = m[3] || m[4]; if (s && !offen[m[1]] && tempo > 0.1) { melde("Türen öffnen nur im Stand."); return; }
    tuer(m[1], !offen[m[1]]); const w = wurzel.userData.wagen[m[2] - 1], nr = w.nummer, seite = s ? ((s === "L") !== !!w.gedreht ? " links" : " rechts") : "";
    melde(`${nr}: ${m[3] ? "Tür" : m[4] ? "Führerstandstür" : /WC/.test(m[1]) ? "WC-Tür" : /Glas/.test(m[1]) ? "Glastür zur 1. Klasse" : "Tür zum Führerstand"}${seite} ${offen[m[1]] ? "auf" : "zu"}`); return;
  }
});

// ------------------------------------------------------------------ Kameras: [Wagen (-1 = Zugmitte), Ort, Blickpunkt, innen, Bildwinkel]; Wagenkoordinaten x nach vorn, y hoch, z rechts
const KAMERA = {
  aussen: [0, [25.8, 2.5, 10.6], [4.0, 2.15, 0]], front: [0, [21.0, 2.1, 2.2], [11.0, 2.15, 0]], heck: ["B", [24.6, 2.4, -9.8], [4.6, 2.15, 0]], seite: [-1, [0, 3.0, 1], [0, 2.2, 0]], dach: [0, [1.5, 10.8, 9.8], [-3.4, 4.0, 0]], dg: [0, [10.6, 1.0, 5.2], [7.9, 0.75, 0.8]], jakob: [0, [-6.6, 1.1, 5.6], [-7.95, 0.75, 0.6]],
  klasse1: [0, [7.3, 2.75, 0.0], [0, 1.85, 0], 1, 66], mehrzweck: [2, [0.95, 2.45, -0.35], [-6.0, 1.35, 0.45], 1, 68], sitze: [1, [6.6, 2.35, 0.0], [-4, 1.45, 0], 1, 66], wc: [2, [1.60, 2.45, -0.30], [3.05, 1.00, -0.80], 1, 86], fst: [0, [9.36, 2.70, 0.0], [10.75, 2.32, 0.0], 1, 82],
};
let bezug = 0, drinnen = false;
const flach = new THREE.Object3D(), mitte = () => { const n = wagen.length; flach.position.copy(wagen[n / 2 - 1].position).add(wagen[n / 2].position).multiplyScalar(0.5); flach.position.y = 0; const p = wagen[n / 2 - 1].position, q = wagen[n / 2].position; flach.quaternion.setFromAxisAngle(Y, Math.atan2(-(p.z - q.z), p.x - q.x)); return flach; };
function matrix() {                                                // Bezugssystem, in dem die Kamera mitfährt
  if (bezug < 0) { const m = mitte(); m.updateMatrix(); return m.matrix.clone(); }
  const w = wagen[bezug]; w.updateWorldMatrix(true, false); return w.matrixWorld.clone();
}
function ansicht(k) {
  const [b, p, t, innen, winkel] = KAMERA[k]; bezug = b === "B" ? wagen.length - 1 : b; drinnen = !!innen; const M = matrix(); let P = V3(...p), T = V3(...t); const a = camera.aspect;
  camera.fov = innen ? winkel : 42; camera.updateProjectionMatrix();
  if (k === "seite") P.set(0, 3.0, Math.max(26, (wurzel.userData.laenge / 2 + 3) / (Math.tan(THREE.MathUtils.degToRad(21)) * a)));
  else if (!innen && a < 1.5) P = T.clone().add(P.sub(T).multiplyScalar(Math.min(1.9, 1.5 / a)));
  camera.position.copy(P.applyMatrix4(M)); controls.target.copy(T.applyMatrix4(M)); controls.minDistance = innen ? 0.05 : 1; controls.update(); sonnenstand(); letzteSchwellen(); zeichne(true);
}
const letzteSchwellen = () => schwellen(S - (dgs[0].userData.x0 - (bezug < 0 ? 0 : wagen[bezug].userData.x0)));
for (const k of Object.keys(KAMERA)) el("k-" + k).onclick = () => { if (zug) ansicht(k); };
controls.addEventListener("change", () => zeichne(false));

// ------------------------------------------------------------------ Schleife: gezeichnet wird nur, wenn sich etwas ändert
const uhr = new THREE.Clock();
let zaehl = 0;
function schleife() {
  requestAnimationFrame(schleife);
  const dt = Math.min(uhr.getDelta(), 0.05);
  if (zug) {
    if (Object.values(clips).some((c) => { const a = mixer.existingAction(c); return a && a.isRunning(); })) { mixer.update(dt); zeichne(true); }
    const soll = zustand.fahrt ? Number(el("regler").value) / 3.6 : 0, a = tempo < soll ? 1.1 : 1.6; tempo += THREE.MathUtils.clamp(soll - tempo, -a * dt, a * dt);
    if (tempo > 0) {                                               // Kamera bleibt im Bezugssystem des Wagens
      const inv = matrix().invert(), p = camera.position.clone().applyMatrix4(inv), t = controls.target.clone().applyMatrix4(inv);
      S += tempo * dt; aufGleis(); const M = matrix(); camera.position.copy(p.applyMatrix4(M)); controls.target.copy(t.applyMatrix4(M));
    }
    el("fahrwerte").hidden = !(tempo > 0); if (tempo > 0 && (zaehl = (zaehl + 1) % 6) === 0) el("tempo").textContent = Math.round(tempo * 3.6) + " km/h";
  }
  controls.update();
  if (!neu) return; neu = false; if (schatten) { renderer.shadowMap.needsUpdate = true; schatten = false; }
  renderer.render(scene, camera);
}
function dockhoehe() { document.documentElement.style.setProperty("--dock", el("dock").offsetHeight + "px"); groesse(); }
function groesse() {
  const b = window.innerWidth, h = window.innerHeight, frei = Math.max(120, h - el("dock").offsetHeight); renderer.setSize(b, h);
  camera.aspect = b / frei; camera.setViewOffset(b, frei, 0, 0, b, h); camera.updateProjectionMatrix(); zeichne(false);       // Bildmitte liegt in der freien Fläche über dem Bedienfeld
}
window.addEventListener("resize", dockhoehe);
window.__t2 = { THREE, KAMERA, scene, camera, controls, renderer, zustand, ansicht, reiter, setzeZiel, setzeLicht, aufGleis, zeichne, tuer, gruppe, spiele, gleis, GLEIS, offen, get zug() { return zug; }, get wurzel() { return wurzel; }, get wagen() { return wagen; }, get clips() { return clips; }, get mixer() { return mixer; }, get stoffe() { return stoffe; }, get S() { return S; }, set S(v) { S = v; aufGleis(); }, get tempo() { return tempo; }, set tempo(v) { tempo = v; } };
dockhoehe(); knoepfe(); lade(); schleife();
