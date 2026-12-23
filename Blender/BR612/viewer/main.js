// 3D-Betrachter für das Modell der Baureihe 612 (three.js). Lädt die GLB aus ../modelle, spielt die eingebauten
// Animationen, schaltet Lichter und Anzeigen und fährt den Zug mit Neigetechnik über einen geschlossenen Gleisring
// mit Links- und Rechtsbögen (Drehgestelle folgen dem Gleis, die Wagen den Drehzapfen wie im Spiel).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const el = (id) => document.getElementById(id);
const DATEI = window.BR612_DATEI || "../modelle/br612_db.glb";
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;               // hält Verkehrsrot farbtreu
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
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
const RAUM = himmel([[0, "#ffffff"], [0.25, "#fff8ea"], [0.5, "#c9c3b6"], [0.72, "#8e8b85"], [1, "#77777a"]]).umgebung;
const NACHT = { ...himmel([[0, "#050a16"], [0.35, "#0b1428"], [0.49, "#1c2740"], [0.52, "#0a0c0e"], [1, "#050606"]]), nebel: 0x121a2b, sonne: 0.22, hemi: 0.28, umg: 1.0 };
scene.fog = new THREE.Fog(0xffffff, 250, 1500);
const hemi = new THREE.HemisphereLight(0xe8f1fb, 0x6a6452, 0.6);
const sonne = new THREE.DirectionalLight(0xfff4e2, 3);
sonne.castShadow = true;
sonne.shadow.mapSize.set(2048, 2048);
sonne.shadow.bias = -0.0004; sonne.shadow.normalBias = 0.03;
Object.assign(sonne.shadow.camera, { left: -34, right: 34, top: 34, bottom: -34, near: 1, far: 160 });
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
  const zufall = (() => { let a = 612; return () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; })();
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
const zustand = { tl: false, tr: false, glas: false, tf: false, kuppeln: false, licht: true, fern: false, vorn: 1, innen: true, lese: false, fs: false, taster: false, signal: false, ziel: true, nacht: false, neige: true, hand: 0, fahrt: false };
let zug = null, wurzel = null, mixer = null, clips = {}, wagen = [], dgs = [], dgS = [], radsaetze = [], neiger = [], balg = null, lichter = {}, stoffe = new Map();
let zielJ = 0, zielPhase = 0, S = 60, start = 60, tempo = 0;
const offen = {};

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
function lade() {
  const mb = (b) => (b / 1e6).toFixed(1).replace(".", ",");
  loader.load(DATEI, aufbauen, (e) => {
    const g = window.BR612_BYTES || (e.lengthComputable ? e.total : 0);
    if (g) el("balken").value = Math.min(1, e.loaded / g);
    el("ladetext").textContent = g ? `${mb(Math.min(e.loaded, g))} von ${mb(g)} MB geladen` : `${mb(e.loaded)} MB geladen`;
  }, (e) => { el("ladetext").textContent = "Das Modell ließ sich nicht laden: " + (e.message || e) + ". Bitte die Seite neu laden."; el("balken").hidden = true; });
}

function aufbauen(gltf) {
  zug = gltf.scene; scene.add(zug); wurzel = zug.getObjectByName("BR612_db") || zug;
  mixer = new THREE.AnimationMixer(zug); clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c]));
  const nummer = (o) => parseInt(o.name.replace(/\D/g, ""), 10);
  zug.traverse((o) => {
    if (/^W\d$/.test(o.name)) wagen.push(o);
    if (/^DG\d$/.test(o.name)) dgs.push(o);
    if (/^W\d_Neige$/.test(o.name)) neiger.push(o);
    if (o.name === "Uebergang_Neige") balg = o;
    if (!o.isMesh) return;
    const teil = teilname(o);
    o.castShadow = /Huelle|Dachgeraete|Unterflur|Kupplung|^DG|Tuer|Balg/.test(teil); o.receiveShadow = !/Licht|Glas$/.test(teil);
    for (const m of [].concat(o.material)) stoffe.set(m.uuid, m);
  });
  for (const l of [wagen, dgs, neiger]) l.sort((a, b) => nummer(a) - nummer(b));
  for (const d of dgs) wurzel.attach(d);                           // Drehgestelle laufen selbst auf dem Gleis, die Wagen folgen ihnen
  for (const w of [...wagen, ...dgs, balg]) { w.userData.q0 = w.quaternion.clone(); w.userData.y0 = w.position.y; }
  dgS = dgs.map((d) => dgs[0].position.x - d.position.x);
  for (const d of dgs) d.traverse((o) => { if (/Radsatz\d$/.test(o.name)) { o.userData.q0 = o.quaternion.clone(); radsaetze.push({ o, vz: Math.abs(d.userData.q0.y) > 0.7 ? 1 : -1 }); } });
  const X = wurzel.userData; lichter = X.lichter || {};
  (X.zugziele || []).forEach((z, j) => { const o = document.createElement("option"); o.value = j; o.textContent = z || "(dunkel)"; el("ziel").appendChild(o); });
  el("info").textContent = `${(X.titel || "DB Regio").replace(/^BR 612 /, "")}, ${(X.laenge || 51.75).toFixed(2).replace(".", ",")} m`;
  for (const m of stoffe.values()) for (const [r, k] of [["innen", "stoffe_fahrgastraum"], ["fs", "stoffe_fuehrerstand"]]) if ((X[k] || []).includes(m.name)) { m.userData.raum = r; m.envMap = RAUM; }
  baueSchein(); aufGleis(); setzeZiel(0); setzeLicht(); ansicht("aussen"); knoepfe(); el("laden").hidden = true;
}
// Lichtschein vor den Lampen (nur bei Nacht); Lage wie im Modell: zwei Leuchten unten, eine unter der Frontscheibe
const schein = [];
function baueSchein() {
  const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), v = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  [[0, "rgba(255,255,255,.95)"], [0.10, "rgba(255,255,255,.55)"], [0.35, "rgba(255,255,255,.12)"], [1, "rgba(255,255,255,0)"]].forEach(([a, f]) => v.addColorStop(a, f)); g.fillStyle = v; g.fillRect(0, 0, 128, 128);
  const bild = new THREE.CanvasTexture(c);
  neiger.forEach((n, i) => { for (const rot of [false, true]) for (const [x, y, z] of [[13.66, 1.588, 0.687], [13.66, 1.588, -0.687], [13.38, 2.218, 0]]) {
    if (rot && z === 0) continue;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: bild, color: rot ? 0xff2a14 : 0xfff1d6, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
    s.position.set(x, y, z); s.scale.setScalar(rot ? 0.7 : 1.5); s.userData = { wagen: i, rot }; s.raycast = () => {}; n.children[0].add(s); schein.push(s);
  } });
}
const teilname = (o) => { while (o && /_\d+$/.test(o.name) && o.parent && o.parent.name && !/^BR612/.test(o.parent.name)) o = o.parent; return o ? o.name : ""; };

// Wagen und Drehgestelle auf das Gleis setzen; S = Lage des vordersten Drehzapfens
const Y = V3(0, 1, 0), QY = new THREE.Quaternion(), QX = new THREE.Quaternion();
let neigung = [0, 0];
function aufGleis() {
  const l = dgS.map((d) => gleis(S - d)), paare = wurzel.userData.drehgestelle_je_wagen || [[0, 1], [2, 3]];
  dgs.forEach((d, i) => { d.position.set(l[i].x, d.userData.y0, l[i].z); d.quaternion.setFromAxisAngle(Y, l[i].w).multiply(d.userData.q0); });
  const lage = paare.map(([a, b], i) => {
    const w = Math.atan2(-(l[a].z - l[b].z), l[a].x - l[b].x), W = wagen[i];
    W.position.set((l[a].x + l[b].x) / 2, W.userData.y0, (l[a].z + l[b].z) / 2); W.quaternion.setFromAxisAngle(Y, w).multiply(W.userData.q0); return w;
  });
  if (balg) {                                                     // Übergang in der Mitte zwischen den Wagenenden
    const h = 12.07, a = wagen[0].position, b = wagen[1].position;
    balg.position.set((a.x - Math.cos(lage[0]) * h + b.x + Math.cos(lage[1]) * h) / 2, balg.userData.y0, (a.z + Math.sin(lage[0]) * h + b.z - Math.sin(lage[1]) * h) / 2);
    balg.quaternion.setFromAxisAngle(Y, (lage[0] + lage[1]) / 2).multiply(QX.setFromAxisAngle(V3(1, 0, 0), (neigung[0] + neigung[1]) / 2)).multiply(balg.userData.q0);
  }
  neiger.forEach((n, i) => { n.quaternion.setFromAxisAngle(V3(1, 0, 0), (i ? -1 : 1) * neigung[i]); });
  const dreh = (S - start) / (wurzel.userData.radius_rad || 0.445);
  for (const { o, vz } of radsaetze) o.quaternion.copy(o.userData.q0).multiply(QX.setFromAxisAngle(V3(0, 0, 1), vz * dreh));
  schwellen(S - 21);
  const m = wagen[0].position.clone().add(wagen[1].position).multiplyScalar(0.5); sonne.target.position.copy(m); sonne.position.copy(m).add(V3(38, 62, 44));
  const v = zustand.vorn > 0 ? wagen[0] : wagen[1]; kegel.position.copy(v.localToWorld(V3(13.6, 1.7, 0))); kegel.target.position.copy(v.localToWorld(V3(50, -0.4, 0)));
}
// Neigetechnik: Sollwinkel aus Bogen und Tempo, höchstens 8° und 8° in 3 s wie in den Animationen
function neige(dt) {
  const max = THREE.MathUtils.degToRad((wurzel.userData.neigung || {}).grad || 8); let ruhig = true;
  neigung = neigung.map((w, i) => {
    const k = gleis(S - 8.75 - i * 24.14 + 10).k, a = zustand.fahrt || tempo > 0 ? (tempo * tempo * k) / 9.81 / 0.262 : 0;       // positiv = Linksbogen
    const soll = -max * THREE.MathUtils.clamp(zustand.hand || (zustand.neige ? a : 0), -1, 1), d = soll - w, r = (max / 3) * dt;
    if (Math.abs(d) > 1e-5) ruhig = false; return w + THREE.MathUtils.clamp(d, -r, r);
  });
  return !ruhig;
}

// ------------------------------------------------------------------ Lichter, Anzeigen
function setzeLicht() {
  if (!zug) return;
  const Z = zustand, H = Z.nacht ? NACHT : TAG;
  scene.background = H.bild; scene.environment = H.umgebung; scene.environmentIntensity = H.umg; scene.fog.color.set(H.nebel); sonne.intensity = H.sonne; hemi.intensity = H.hemi;
  kegel.intensity = Z.nacht && Z.licht ? (Z.fern ? 1600 : 500) : 0;
  const an = { Licht_Spitze: Z.licht, Licht_Schluss: Z.licht, Licht_Fernlicht: Z.licht && Z.fern, Innenlicht: Z.innen, Licht_Leselampen: Z.lese, Licht_Fuehrerstand: Z.fs, Licht_Tuertaster: Z.taster,
               Licht_Tuersignal: Z.signal || Z.warnt, Zugziel: Z.ziel, Licht_Fahrgastinfo: Z.ziel, Licht_Innenanzeige: Z.ziel, Licht_Anzeige_Tacho: Z.licht, Licht_Anzeige_EBuLa: Z.licht, Licht_Anzeige_Technik: Z.licht, Licht_Anzeige_Zugfunk: Z.licht };
  for (const m of stoffe.values()) {
    const L = lichter[m.name];
    if (L) {
      if (Array.isArray(L.farbe)) m.emissive.setRGB(...L.farbe, THREE.LinearSRGBColorSpace); else m.emissive.setRGB(1, 1, 1);
      m.emissiveIntensity = an[m.name] ? L.staerke : 0;
    } else if (m.userData.raum) {
      const innen = m.userData.raum === "innen";
      m.envMapIntensity = Z.nacht ? (Z[m.userData.raum] ? (innen ? 1.15 : 0.6) : 0.04) : (innen ? 0.5 : 0.62) + (Z[m.userData.raum] ? (innen ? 0.55 : 0.4) : 0);
    }
  }
  const vorn = Z.vorn > 0 ? "W1" : "W2";
  for (const s of schein) { s.visible = Z.nacht && Z.licht && (("W" + (s.userData.wagen + 1)) === vorn) !== s.userData.rot; if (!s.userData.rot) s.scale.setScalar(Z.fern ? 2.4 : 1.5); }
  zug.traverse((o) => {
    const t = /^(W\d)_Licht_(Spitze|Schluss|Fern)$/.exec(o.name); if (!t) return;
    o.visible = Z.licht && (t[2] === "Schluss" ? t[1] !== vorn : t[2] === "Spitze" ? t[1] === vorn : Z.fern && t[1] === vorn);
  });
}
// Zugziel und LED-Innenanzeige: zwei Zeilen je Ziel; Fahrgastinfo: ein Rasterfeld je Ziel
function verschiebe(name, u, v) {
  for (const m of stoffe.values()) if (m.name === name) for (const t of new Set([m.map, m.emissiveMap])) if (t) { t.userData.basis ||= t.offset.clone(); t.offset.set(t.userData.basis.x + u, t.userData.basis.y + v); }
}
function zeile(r) { const n = 2 * (wurzel.userData.zugziele || []).length; if (n) for (const k of ["Zugziel", "Licht_Innenanzeige"]) verschiebe(k, 0, r / n); }
function setzeZiel(j) {
  const X = wurzel.userData, [sp, ze] = X.fahrgastinfo_raster || [1, 1], u = (X.zugziel_ueber || [])[j]; zielJ = j; zielPhase = 0; zeile(2 * j); verschiebe("Licht_Fahrgastinfo", (j % sp) / sp, Math.floor(j / sp) / ze);
  el("ueber").textContent = u ? "über " + u : "";
}
setInterval(() => { if (zug && ((wurzel.userData.zugziel_ueber || [])[zielJ] || ((wurzel.userData.fahrgastinfo_halte || [])[zielJ] || []).length)) { zielPhase = 1 - zielPhase; zeile(2 * zielJ + zielPhase); } }, 3500);

// ------------------------------------------------------------------ Animationen
function spiele(name, vor) {
  const c = clips[name]; if (!c) return;
  const a = mixer.clipAction(c); a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.enabled = true;
  if (!vor && !a.isRunning() && a.time === 0) return;
  a.paused = false; a.timeScale = vor ? 1 : -1; if (!a.isRunning()) a.play();
}
function tuer(name, auf) { if (!!offen[name] === auf) return; offen[name] = auf; spiele(name + "_auf", auf); if (!auf && /_Tuer\d/.test(name)) warnen(); }
let warnzeit = 0;
function warnen() { clearTimeout(warnzeit); zustand.warnt = true; setzeLicht(); warnzeit = setTimeout(() => { zustand.warnt = false; setzeLicht(); }, 2800); }
const seite = (links) => ["W1", "W2"].flatMap((w) => [1, 2].map((n) => `${w}_Tuer${n}_${(w === "W1") === links ? "L" : "R"}`));      // in Fahrtrichtung, W2 ist gedreht
const GRUPPEN = { tl: seite(true), tr: seite(false), glas: ["W1", "W2"].flatMap((w) => [1, 2].map((n) => `${w}_Glastuer${n}`)), tf: ["W1_FstTuer", "W2_FstTuer"] };
function gruppe(k, auf) { zustand[k] = auf; for (const t of GRUPPEN[k]) if (clips[t + "_auf"]) tuer(t, auf); knoepfe(); }

// ------------------------------------------------------------------ Bedienung
const TASTEN = { "b-tl": "tl", "b-tr": "tr", "b-glas": "glas", "b-tf": "tf", "b-licht": "licht", "b-fern": "fern", "b-innen": "innen", "b-lese": "lese", "b-fs": "fs", "b-taster": "taster", "b-signal": "signal", "b-ziel": "ziel", "b-nacht": "nacht", "b-neige": "neige", "b-kuppeln": "kuppeln", "b-fahrt": "fahrt" };
function knoepfe() {
  for (const [id, k] of Object.entries(TASTEN)) { el(id).classList.toggle("an", !!zustand[k]); el(id).setAttribute("aria-pressed", !!zustand[k]); }
  el("b-nl").classList.toggle("an", zustand.hand > 0); el("b-nr").classList.toggle("an", zustand.hand < 0);
  el("b-fahrt").textContent = zustand.fahrt ? "Anhalten" : "Abfahren";
}
for (const k of ["licht", "fern", "innen", "lese", "fs", "taster", "signal", "ziel", "nacht"]) el("b-" + k).onclick = () => { zustand[k] = !zustand[k]; if (k === "fern" && zustand.fern) zustand.licht = true; setzeLicht(); knoepfe(); };
for (const k of ["tl", "tr", "glas", "tf"]) el("b-" + k).onclick = () => { if (k[0] === "t" && k !== "tf" && !zustand[k] && tempo > 0.1) { melde("Türen öffnen nur im Stand."); return; } gruppe(k, !zustand[k]); };
el("b-richt").onclick = () => { zustand.vorn *= -1; zustand.licht = true; setzeLicht(); aufGleis(); knoepfe(); };
el("b-neige").onclick = () => { zustand.neige = !zustand.neige; knoepfe(); };
el("b-nl").onclick = () => { zustand.hand = zustand.hand > 0 ? 0 : 1; knoepfe(); };
el("b-nr").onclick = () => { zustand.hand = zustand.hand < 0 ? 0 : -1; knoepfe(); };
el("b-wisch").onclick = () => { const c = clips.Wischer; if (c) mixer.clipAction(c).reset().setLoop(THREE.LoopRepeat, 3).play(); };
el("b-kuppeln").onclick = () => { zustand.kuppeln = !zustand.kuppeln; spiele("Kupplung_vorn", zustand.kuppeln); spiele("Kupplung_hinten", zustand.kuppeln); knoepfe(); };
el("b-fahrt").onclick = () => { zustand.fahrt = !zustand.fahrt; if (zustand.fahrt) { zustand.hand = 0; gruppe("tl", false); gruppe("tr", false); for (const t of [...GRUPPEN.tl, ...GRUPPEN.tr]) tuer(t, false); } knoepfe(); };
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
  const t = strahl.intersectObject(zug, true).find((q) => q.object.visible); if (!t) return;
  for (let o = t.object; o; o = o.parent) {
    const m = /^W(\d)_(?:Tuer(\d)_([LR])|Glastuer(\d)|FstTuer)$/.exec(o.name); if (!m) continue;
    if (m[2] && !offen[o.name] && tempo > 0.1) { melde("Türen öffnen nur im Stand."); return; }
    tuer(o.name, !offen[o.name]);
    melde(`Wagen ${m[1]}: ${m[2] ? "Tür " + m[2] + ((m[1] === "1") === (m[3] === "L") ? " links" : " rechts") : m[4] ? "Glastür " + m[4] : "Führerstandstür"} ${offen[o.name] ? "auf" : "zu"}`); return;
  }
});

// ------------------------------------------------------------------ Kameras (Wagenkoordinaten x nach vorn, y hoch, z rechts)
const KAMERA = {
  aussen: [0, [27.5, 2.5, 10.5], [5.5, 1.9, 0]], front: [0, [23.5, 2.1, 2.2], [13.2, 2.15, 0]], seite: [-1, [0, 2.6, 58], [0, 2.0, 0]], oben: [-1, [12, 46, 26], [0, 0, 0]], dg: [0, [10.6, 0.95, 5.0], [8.75, 0.75, 0.6]],
  saal: [0, [1.63, 2.94, 0], [-6.07, 2.37, 0], 1], einstieg: [0, [6.88, 2.87, -0.75], [5.83, 1.32, 1.3], 1], mehr: [0, [-6.87, 2.92, 0.1], [-11.77, 2.32, -0.1], 1], fst: [0, [11.185, 2.86, -0.06], [12.505, 2.36, 0.0], 1],
};
let bezug = 0, drinnen = false;
function rahmen() {                                               // Bezugssystem, in dem die Kamera mitfährt
  if (drinnen) return neiger[bezug] ? neiger[bezug].children[0] : wagen[bezug];
  return bezug < 0 ? balg : wagen[bezug];
}
const flach = new THREE.Object3D();
function matrix() { const r = rahmen(); if (drinnen) { r.updateWorldMatrix(true, false); return r.matrixWorld.clone(); } const w = r === balg ? null : r, g = gleis(S - 21); flach.position.set(w ? w.position.x : balg.position.x, 0, w ? w.position.z : balg.position.z); if (w) flach.quaternion.copy(w.quaternion); else flach.quaternion.setFromAxisAngle(Y, g.w); flach.updateMatrix(); return flach.matrix.clone(); }
function ansicht(k) {
  const [b, p, t, innen] = KAMERA[k]; bezug = b; drinnen = !!innen; const M = matrix(); let P = V3(...p), T = V3(...t);
  if (!innen) { const a = camera.aspect, weit = a < 1 ? Math.min(2.6, 1.15 / a) : 1; if (k !== "front" && k !== "dg") P = T.clone().add(P.sub(T).multiplyScalar(k === "seite" ? Math.max(0.8, 1.3 / a) : weit)); else P = T.clone().add(P.sub(T).multiplyScalar(a < 1 ? 1.35 : 1)); }
  camera.fov = innen ? (k === "fst" ? 68 : 62) : 42; camera.updateProjectionMatrix();
  camera.position.copy(P.applyMatrix4(M)); controls.target.copy(T.applyMatrix4(M)); controls.minDistance = innen ? 0.05 : 1; controls.update();
}
for (const k of Object.keys(KAMERA)) el("k-" + k).onclick = () => { if (zug) ansicht(k); };

// ------------------------------------------------------------------ Schleife
const uhr = new THREE.Clock(), oben = V3(0, 1, 0);
let halbe = 0;
function schleife() {
  requestAnimationFrame(schleife);
  const dt = Math.min(uhr.getDelta(), 0.05);
  if (zug) {
    mixer.update(dt);
    const soll = zustand.fahrt ? Number(el("regler").value) / 3.6 : 0, a = tempo < soll ? 1.6 : 2.2; tempo += THREE.MathUtils.clamp(soll - tempo, -a * dt, a * dt);
    const neigt = neige(dt);
    if (tempo > 0 || neigt) {                                     // Kamera bleibt im Bezugssystem des Wagens
      const inv = matrix().invert(), p = camera.position.clone().applyMatrix4(inv), t = controls.target.clone().applyMatrix4(inv);
      S += tempo * dt; aufGleis(); const M = matrix(); camera.position.copy(p.applyMatrix4(M)); controls.target.copy(t.applyMatrix4(M));
    }
    const grad = -THREE.MathUtils.radToDeg(neigung[0]), zeigen = tempo > 0 || Math.abs(grad) > 0.05; el("fahrwerte").hidden = !zeigen;
    if (zeigen && (halbe = (halbe + 1) % 6) === 0) { el("tempo").textContent = Math.round(tempo * 3.6) + " km/h"; el("neigung").textContent = `Neigung ${Math.abs(grad).toFixed(1).replace(".", ",")}°${Math.abs(grad) < 0.05 ? "" : grad > 0 ? " links" : " rechts"}`; }
  }
  controls.update();
  if (zug && drinnen) { camera.up.set(0, 1, 0).transformDirection(rahmen().matrixWorld); camera.lookAt(controls.target); camera.up.copy(oben); }       // innen kippt der Blick mit
  renderer.render(scene, camera);
}
function dockhoehe() { document.documentElement.style.setProperty("--dock", el("dock").offsetHeight + "px"); groesse(); }
function groesse() {
  const b = window.innerWidth, h = window.innerHeight, frei = Math.max(120, h - el("dock").offsetHeight); renderer.setSize(b, h);
  camera.aspect = b / frei; camera.setViewOffset(b, frei, 0, 0, b, h); camera.updateProjectionMatrix();       // Bildmitte liegt in der freien Fläche über dem Bedienfeld
}
window.addEventListener("resize", dockhoehe);
window.__br612 = { THREE, scene, camera, controls, renderer, zustand, ansicht, reiter, setzeZiel, setzeLicht, gleis, GLEIS, get zug() { return zug; }, get clips() { return clips; }, get S() { return S; }, set S(v) { S = v; aufGleis(); }, get neigung() { return neigung; }, set neigung(v) { neigung = v; aufGleis(); }, set tempo(v) { tempo = v; } };
dockhoehe(); knoepfe(); lade(); schleife();
