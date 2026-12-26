// 3D-Betrachter für die drei Güterzüge mit Vectron BR 193 (DB Cargo, MRCE, Railpool) und je zwölf Wagen (three.js). Lädt die GLB aus
// ../modelle, spielt die eingebauten Animationen, blendet Ladungen ein und aus, schaltet Lichter und fährt den Zug über einen
// geschlossenen Gleisring: Jedes Drehgestell folgt dem Gleis, jeder Wagen seinen Drehpunkten. ?zug=mrce wählt den Zug beim Aufruf.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const el = (id) => document.getElementById(id);
const ZUEGE = Object.assign({
  db: { datei: "../modelle/gueterzug_db_cargo.glb", name: "193 300 der DB Cargo", farbe: "#d60c0c", schrift: "#ffffff" },
  mrce: { datei: "../modelle/gueterzug_mrce.glb", name: "X4 E-642 der MRCE", farbe: "#f2a62c", schrift: "#1b1300" },
  railpool: { datei: "../modelle/gueterzug_railpool.glb", name: "193 802 der Railpool", farbe: "#1f74d1", schrift: "#ffffff" },
}, window.GZ_ZUEGE || {});
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;               // hält das Verkehrsrot farbtreu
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
const TAG = { ...himmel([[0, "#4d86c0"], [0.30, "#8fb8dc"], [0.47, "#dbe7f0"], [0.50, "#e6ecef"], [0.52, "#a3a48e"], [1, "#6c6c58"]]), nebel: 0xdfe8ee, sonne: 3.0, hemi: 0.55, umg: 0.95 };
const RAUM = himmel([[0, "#f2f2ee"], [0.25, "#ffffff"], [0.5, "#ffffff"], [0.72, "#f2f1ee"], [1, "#e4e3e2"]]).umgebung;          // Führerstand: große Scheibe, helles Licht von allen Seiten
const NACHT = { ...himmel([[0, "#050a16"], [0.35, "#0b1428"], [0.49, "#1c2740"], [0.52, "#0a0c0e"], [1, "#050606"]]), nebel: 0x121a2b, sonne: 0.22, hemi: 0.28, umg: 1.0 };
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
  const R1 = 450, R2 = 380, U = 80, a = 40 * Math.PI / 180;       // Rechtsbogen, Linksbogen, Übergang, Winkel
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

const schwellen = (() => {
  const stoff = (farbe, rauh, metall = 0) => new THREE.MeshStandardMaterial({ color: farbe, roughness: rauh, metalness: metall });
  const band = (profil, schritt, mat) => {                         // Querschnitt [quer, hoch] am Gleis entlang ziehen
    const m = Math.floor(GLEIS.L / schritt), P = [], I = [], q = profil.length;
    for (let i = 0; i <= m; i++) { const g = gleis(Math.min(i * GLEIS.L / m, GLEIS.L - 1e-6)); for (const [a, b] of profil) P.push(g.x + Math.sin(g.w) * a, b, g.z + Math.cos(g.w) * a); }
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
  const N = 1100, sw = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.2, 2.6), stoff(0x8c8880, 0.9), N); sw.receiveShadow = true; sw.frustumCulled = false; scene.add(sw);
  // Bäume in der Landschaft, abseits des Gleises
  const zufall = (() => { let a = 193; return () => { a = (a * 16807) % 2147483647; return a / 2147483647; }; })();
  const NB = 900, baum = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), stoff(0xffffff, 1), NB), stamm = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.16, 0.24, 1, 6), stoff(0x5a4632, 1), NB);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), f = new THREE.Color(); let j = 0;
  while (j < NB) {
    const s = zufall() * GLEIS.L, g = gleis(s), nah = s < 420 || s > GLEIS.L - 60, ab = (zufall() < 0.5 ? -1 : 1) * ((nah ? 62 : 26) + 190 * zufall() ** 1.6), x = g.x + Math.sin(g.w) * ab, z = g.z + Math.cos(g.w) * ab;          // am Startplatz bleibt der Blick frei
    let frei = true; for (let i = 0; i < GLEIS.n && frei; i += 8) frei = (GLEIS.x[i] - x) ** 2 + (GLEIS.z[i] - z) ** 2 > (i < 420 ? 3000 : 520);
    if (!frei) continue;
    const h = 4 + 7 * zufall(), b = h * (0.26 + 0.12 * zufall());
    baum.setMatrixAt(j, m.compose(V3(x, h * 0.62 - 0.6, z), q.setFromAxisAngle(V3(0, 1, 0), zufall() * 6), V3(b, h * 0.42, b))); baum.setColorAt(j, f.setHSL(0.22 + 0.05 * zufall(), 0.30, 0.36 + 0.14 * zufall()));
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

// ------------------------------------------------------------------ Modell
const zustand = { tueren: false, wandL: false, wandR: false, klappen: false, licht: true, fern: false, fs: false, anzeige: true, nacht: false, fahrt: false };
const ladungAus = new Set();
let art = null, zug = null, wurzel = null, mixer = null, clips = {}, wagen = [], dgs = [], paare = [], radsaetze = [], lichter = {}, stoffe = new Map(), schein = [], gast = [];
let S = 0, start = 0, tempo = 0, neu = true, schatten = true, laeuft = 0;
let offen = {};
const zeichne = (mitSchatten) => { neu = true; if (mitSchatten) schatten = true; };

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
function lade(k) {
  const nr = ++laeuft, mb = (b) => (b / 1e6).toFixed(1).replace(".", ","), Z = ZUEGE[k]; art = k; el("laden").hidden = false; el("balken").hidden = false; el("balken").value = 0; el("ladetext").textContent = `Zug mit ${Z.name} wird geladen …`;
  document.documentElement.style.setProperty("--akzent", Z.farbe); document.documentElement.style.setProperty("--aufakzent", Z.schrift); for (const q of Object.keys(ZUEGE)) { const b = el("z-" + q); b.classList.toggle("an", q === k); b.setAttribute("aria-pressed", q === k); }
  loader.load(Z.datei, (g) => { if (nr === laeuft) aufbauen(g); }, (e) => {
    if (nr !== laeuft) return; const g = Z.bytes || (e.lengthComputable ? e.total : 0);
    if (g) el("balken").value = Math.min(1, e.loaded / g);
    el("ladetext").textContent = g ? `${mb(Math.min(e.loaded, g))} von ${mb(g)} MB geladen` : `${mb(e.loaded)} MB geladen`;
  }, (e) => { if (nr !== laeuft) return; el("ladetext").textContent = "Das Modell ließ sich nicht laden: " + (e.message || e) + ". Bitte die Seite neu laden."; el("balken").hidden = true; });
}
function abraeumen() {
  if (!zug) return; mixer.stopAllAction(); scene.remove(zug); const T = new Set();
  zug.traverse((o) => { if (!o.isMesh) return; o.geometry.dispose(); for (const m of [].concat(o.material)) { for (const v of Object.values(m)) if (v && v.isTexture && v !== RAUM) T.add(v); m.dispose(); } }); for (const t of T) t.dispose();
  zug = null; stoffe = new Map(); schein = []; radsaetze = []; offen = {}; gast = [];
}

function aufbauen(gltf) {
  const erster = !zug, alteAnsicht = letzteAnsicht; abraeumen();
  zug = gltf.scene; scene.add(zug); wurzel = zug.children.find((o) => o.userData.wagen) || zug.children[0] || zug; const X = wurzel.userData, hol = (n) => zug.getObjectByName(n);
  mixer = new THREE.AnimationMixer(zug); clips = Object.fromEntries(gltf.animations.map((c) => [c.name, c])); lichter = X.lichter || {};
  zug.traverse((o) => {
    if (!o.isMesh) return; const teil = teilname(o); for (const m of [].concat(o.material)) stoffe.set(m.uuid, m);
    o.castShadow = !/Licht|Glas$|Schilder$|Fuehrerstand|Wischer/.test(teil); o.receiveShadow = !/Licht|Glas$/.test(teil);
  });
  const D = [...X.drehgestelle].sort((a, b) => b.x - a.x); dgs = D.map((d) => hol(d.name)); wagen = X.wagen.map((w) => hol(w.name));
  paare = X.wagen.map((w) => D.map((d, i) => (d.wagen.includes(w.name) ? dgs[i] : null)).filter(Boolean));      // vorderer und hinterer Drehpunkt jedes Wagens; der Taschenwagen teilt sich das mittlere Drehgestell
  for (const d of dgs) wurzel.attach(d);                           // Drehgestelle laufen selbst auf dem Gleis, die Wagen folgen ihnen
  for (const w of [...wagen, ...dgs]) { w.userData.q0 = w.quaternion.clone(); w.userData.x0 = w.position.x; w.userData.y0 = w.position.y; }
  baueSchein(wagen[0]);
  dgs.forEach((d, i) => d.traverse((o) => { if (/_Radsatz\d$/.test(o.name)) { o.userData.q0 = o.quaternion.clone(); radsaetze.push({ o, r: D[i].radius, vz: Math.abs(d.userData.q0.y) > 0.7 ? 1 : -1 }); } }));
  for (const m of stoffe.values()) if ((X.stoffe_fuehrerstand || []).includes(m.name)) { m.userData.raum = true; m.envMap = RAUM; }
  S = start = 150 + X.laenge / 2 - 12; tempo = 0; zustand.fahrt = false; for (const k of ["tueren", "wandL", "wandR", "klappen"]) zustand[k] = false;
  el("info").textContent = `${ZUEGE[art].name}, zwölf Wagen, ${Math.round(X.laenge)} m`; bedienfeld(X);
  mixer.update(0.001); aufGleis(); for (const k of Object.keys(X.ladung || {})) zeigeLadung(k); setzeZeile(0); setzeLicht(); ansicht(erster ? "aussen" : alteAnsicht); knoepfe(); el("laden").hidden = true; dockhoehe(); zeichne(true);
}
function bedienfeld(X) {                                             // Knöpfe, die vom Zug abhängen: Stromabnehmer, Ladungen, Wagenliste, Frontanzeige
  const knopf = (text, id, tun) => { const b = document.createElement("button"); b.textContent = text; b.id = id; b.onclick = tun; return b; };
  const n = Object.keys(clips).filter((c) => /^Stromabnehmer\d_heben$/.test(c)).sort(); el("sa").replaceChildren(...n.map((c, i) => { const s = c.slice(0, -6); return knopf(`Stromabnehmer ${i + 1}`, "b-" + s, () => { bewege(s, !offen[s]); knoepfe(); }); }));
  const NAMEN = { Container: "Container", Sattelanhaenger: "Sattelanhänger", Holz: "Holz", Schuettgut: "Schüttgut", Paletten: "Paletten" }; el("ladungen").replaceChildren(...Object.keys(X.ladung || {}).map((k) => knopf(NAMEN[k] || k, "l-" + k, () => { if (!ladungAus.delete(k)) ladungAus.add(k); zeigeLadung(k); knoepfe(); })));
  const W = []; X.wagen.forEach((w, i) => { if (i && !/hintere Hälfte/.test(w.art)) W.push([i, `${W.length + 1}. ${w.art.replace(", vordere Hälfte", "")}`]); });
  el("wagenwahl").replaceChildren(...[["", "Wagen ansehen …"], ...W].map(([v, t]) => { const o = document.createElement("option"); o.value = v; o.textContent = t; return o; }));
  const Z = X.zugziele || []; el("zeilenfeld").hidden = !Z.length; el("zeile").replaceChildren(...Z.map((t, i) => { const o = document.createElement("option"); o.value = i; o.textContent = t; return o; }));
}
const zeigeLadung = (k) => { for (const n of wurzel.userData.ladung[k] || []) { const o = zug.getObjectByName(n); if (o) o.visible = !ladungAus.has(k); } zeichne(true); };
// Lichtschein vor den Lampen (nur bei Nacht)
let SCHEINBILD = null;
function baueSchein(lok) {
  if (!SCHEINBILD) {
    const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), v = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, "rgba(255,255,255,.95)"], [0.10, "rgba(255,255,255,.55)"], [0.35, "rgba(255,255,255,.12)"], [1, "rgba(255,255,255,0)"]].forEach(([a, f]) => v.addColorStop(a, f)); g.fillStyle = v; g.fillRect(0, 0, 128, 128); SCHEINBILD = new THREE.CanvasTexture(c);
  }
  for (const [x, y, z] of [[8.88, 1.655, 1.16], [8.88, 1.655, -1.16], [8.42, 3.57, 0]]) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: SCHEINBILD, color: 0xf4f6ff, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false }));
    s.position.set(x, y, z); s.raycast = () => {}; lok.children.find((k) => /_Kasten$/.test(k.name)).add(s); schein.push(s);
  }
}
const TEIL = /^(Lok|Kopf|Fuehrerstand|Tuer|Wischer|Stromabnehmer|Drehgestell|W\d+|Zugschluss)/;
const teilname = (o) => { while (o && (!TEIL.test(o.name) || (/_\d+$/.test(o.name) && o.parent && TEIL.test(o.parent.name)))) o = o.parent; return o ? o.name : ""; };

// Wagen und Drehgestelle auf das Gleis setzen; S = Lage des vordersten Drehzapfens
const Y = V3(0, 1, 0), QX = new THREE.Quaternion(), ZA = V3(0, 0, 1);
function aufGleis() {
  const x0 = dgs[0].userData.x0, l = new Map(dgs.map((d) => [d, gleis(S - (x0 - d.userData.x0))]));
  for (const d of dgs) { const g = l.get(d); d.position.set(g.x, d.userData.y0, g.z); d.quaternion.setFromAxisAngle(Y, g.w).multiply(d.userData.q0); }
  paare.forEach(([a, b], i) => {
    const p = l.get(a), q = l.get(b), w = Math.atan2(-(p.z - q.z), p.x - q.x), W = wagen[i];
    W.position.set((p.x + q.x) / 2, W.userData.y0, (p.z + q.z) / 2); W.quaternion.setFromAxisAngle(Y, w).multiply(W.userData.q0);
  });
  for (const { o, r, vz } of radsaetze) o.quaternion.copy(o.userData.q0).multiply(QX.setFromAxisAngle(ZA, vz * (S - start) / r));
  letzteSchwellen();
  sonnenstand(); const v = wagen[0]; v.updateMatrixWorld(); kegel.position.copy(v.localToWorld(V3(9.2, 1.65, 0))); kegel.target.position.copy(v.localToWorld(V3(48, -0.4, 0))); zeichne(true);
}
let bezug = 0, drinnen = false, weit = false, letzteAnsicht = "aussen", seite = 1;
const letzteSchwellen = () => schwellen(S - (dgs[0].userData.x0 - wagen[bezug].userData.x0));
function sonnenstand() {                                           // Schatten nur um den betrachteten Zugteil, bei Gesamtansichten größer
  const m = wagen[bezug].position, w = weit ? 150 : 26; sonne.target.position.copy(m); sonne.position.copy(m).add(V3(-48, 78, 56).multiplyScalar(weit ? 2.2 : 1));
  const c = sonne.shadow.camera; if (c.right !== w) { Object.assign(c, { left: -w, right: w, top: w, bottom: -w, far: weit ? 480 : 230 }); c.updateProjectionMatrix(); sonne.shadow.bias = weit ? -0.0012 : -0.0004; sonne.shadow.normalBias = weit ? 0.12 : 0.03; } schatten = true;
}

// ------------------------------------------------------------------ Lichter, Anzeigen
function setzeLicht() {
  if (!zug) return;
  const Z = zustand, H = Z.nacht ? NACHT : TAG;
  scene.background = H.bild; scene.environment = H.umgebung; scene.environmentIntensity = H.umg; scene.fog.color.set(H.nebel); sonne.intensity = H.sonne; hemi.intensity = H.hemi;
  kegel.intensity = Z.nacht && Z.licht ? (Z.fern ? 1600 : 500) : 0;
  const an = { Licht_Spitze: Z.licht, Licht_Fernlicht: Z.licht && Z.fern, Licht_Fuehrerstand: Z.fs, Zugziel: Z.anzeige, Licht_Anzeige_Tacho: Z.anzeige, Licht_Anzeige_EBuLa: Z.anzeige, Licht_Anzeige_Technik: Z.anzeige, Licht_Anzeige_Zugfunk: Z.anzeige };          // hinten hängen Wagen: Schlusslicht und hintere Lampen der Lok bleiben aus
  for (const m of stoffe.values()) {
    const L = lichter[m.name];
    if (L) {
      if (Array.isArray(L.farbe)) m.emissive.setRGB(...L.farbe, THREE.LinearSRGBColorSpace); else m.emissive.setRGB(1, 1, 1);
      m.emissiveIntensity = an[m.name] ? L.staerke : 0;
    } else if (m.userData.raum) m.envMapIntensity = Z.nacht ? (Z.fs ? 0.6 : 0.04) : 0.74 + (Z.fs ? 0.4 : 0);
  }
  for (const s of schein) { s.visible = Z.nacht && Z.licht && !drinnen; s.scale.setScalar(Z.fern ? 2.2 : 1.4); }
  zeichne(false);
}
function setzeZeile(r) {                                           // Frontanzeige (nur Railpool): vier Zeilen untereinander in der Textur
  const n = (wurzel.userData.zugziele || []).length; if (!n) return; el("zeile").value = r;
  for (const m of stoffe.values()) if (m.name === "Zugziel") for (const t of new Set([m.map, m.emissiveMap])) if (t) { t.userData.basis ||= t.offset.clone(); t.offset.set(t.userData.basis.x, t.userData.basis.y + r / n); }
  zeichne(false);
}

// ------------------------------------------------------------------ Animationen
const clipname = (n) => (clips[n + "_auf"] ? n + "_auf" : clips[n + "_heben"] ? n + "_heben" : null);
function spiele(name, vor) {
  const c = clips[name]; if (!c) return;
  const a = mixer.clipAction(c); a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.enabled = true;
  if (!vor && !a.isRunning() && a.time === 0) return;
  a.paused = false; a.timeScale = vor ? 1 : -1; if (!a.isRunning()) a.play();
}
function bewege(name, auf) { const c = clipname(name); if (!c || !!offen[name] === auf) return; offen[name] = auf; spiele(c, auf); }
// Schiebewände: je Seite kann nur eine Hälfte offen sein, die andere fährt vorher zu
const nachbar = (n) => n.slice(0, -1) + (n.endsWith("1") ? "2" : "1");
function wand(n, auf) {
  const g = nachbar(n); if (auf && offen[g]) { bewege(g, false); offen["_warte" + n] = true; const c = clips[clipname(g)]; setTimeout(() => { if (offen["_warte" + n] && zug && !offen[g]) { delete offen["_warte" + n]; bewege(n, true); knoepfe(); } }, c.duration * 1000 + 250); return; }
  delete offen["_warte" + n]; bewege(n, auf);
}
const namen = (r) => Object.keys(clips).filter((n) => r.test(n)).map((n) => n.replace(/_(auf|heben)$/, ""));
const GRUPPE = { tueren: [/^Tuer_[LR]\d_auf$/, bewege], wandL: [/^W\d+_Schiebewand_L1_auf$/, wand], wandR: [/^W\d+_Schiebewand_R1_auf$/, wand], klappen: [/^W\d+_Klappen_auf$/, bewege] };
function gruppe(k, auf) {
  zustand[k] = auf; const [r, tun] = GRUPPE[k]; for (const n of namen(r)) { tun(n, auf); if (tun === wand && !auf) wand(nachbar(n), false); } knoepfe();
}

// ------------------------------------------------------------------ Bedienung
const TASTEN = { "b-tueren": "tueren", "b-wandL": "wandL", "b-wandR": "wandR", "b-klappen": "klappen", "b-licht": "licht", "b-fern": "fern", "b-fs": "fs", "b-anzeige": "anzeige", "b-nacht": "nacht", "b-fahrt": "fahrt" };
function knoepfe() {
  const setze = (b, an) => { b.classList.toggle("an", !!an); b.setAttribute("aria-pressed", !!an); };
  for (const [id, k] of Object.entries(TASTEN)) setze(el(id), zustand[k]);
  for (const b of el("sa").children) setze(b, offen[b.id.slice(2)]); for (const b of el("ladungen").children) setze(b, !ladungAus.has(b.id.slice(2)));
  el("b-fahrt").textContent = zustand.fahrt ? "Anhalten" : "Abfahren";
}
for (const k of Object.keys(ZUEGE)) el("z-" + k).onclick = () => { if (k !== art) lade(k); };
for (const k of ["licht", "fern", "fs", "anzeige", "nacht"]) el("b-" + k).onclick = () => { zustand[k] = !zustand[k]; if (k === "fern" && zustand.fern) zustand.licht = true; if (k === "licht" && !zustand.licht) zustand.fern = false; setzeLicht(); knoepfe(); };
for (const k of Object.keys(GRUPPE)) el("b-" + k).onclick = () => { if (!zug) return; if (!zustand[k] && tempo > 0.1) { melde("Das geht nur im Stand."); return; } gruppe(k, !zustand[k]); };
el("b-wisch").onclick = () => { const c = clips.Wischer; if (c) mixer.clipAction(c).reset().setLoop(THREE.LoopRepeat, 3).play(); };
el("b-fahrt").onclick = () => { if (!zug) return; zustand.fahrt = !zustand.fahrt; if (zustand.fahrt) schliesseAlles(); knoepfe(); };
function schliesseAlles() { for (const k of Object.keys(GRUPPE)) gruppe(k, false); for (const n of Object.keys(offen)) if (!/^(Stromabnehmer|_)/.test(n)) bewege(n, false); }
el("regler").oninput = () => { el("soll").textContent = el("regler").value + " km/h"; };
el("zeile").onchange = () => setzeZeile(parseInt(el("zeile").value, 10));
el("wagenwahl").onchange = () => { const v = el("wagenwahl").value; if (v !== "" && zug) ansicht("wagen", +v); };
el("b-seite").onclick = () => { if (!zug) return; seite *= -1; ansicht(letzteAnsicht, gewaehlt); };
const REITER = ["zug", "ansicht", "bewegen", "ladung", "licht", "fahrt"];
function reiter(k) { for (const r of REITER) { el("f-" + r).hidden = r !== k; el("r-" + r).setAttribute("aria-selected", r === k); } dockhoehe(); }
for (const r of REITER) el("r-" + r).onclick = () => reiter(r);
let meldezeit = 0;
function melde(t) { el("status").textContent = t; clearTimeout(meldezeit); meldezeit = setTimeout(() => { el("status").textContent = ""; }, 2000); }

// Tür, Schiebewand, Klappe oder Stromabnehmer antippen; Ziehen dreht weiter die Kamera
const strahl = new THREE.Raycaster(), maus = new THREE.Vector2(); let druck = null;
renderer.domElement.addEventListener("pointerdown", (e) => { druck = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener("pointerup", (e) => {
  if (!zug || !druck || Math.hypot(e.clientX - druck[0], e.clientY - druck[1]) > 6) return;
  const r = renderer.domElement.getBoundingClientRect(), frei = r.height - el("dock").offsetHeight; if (e.clientY - r.top > frei) return;
  maus.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); strahl.setFromCamera(maus, camera);
  const t = strahl.intersectObject(zug, true).find((q) => sichtbar(q.object) && !/^(Kopf\d_Glas|Lok_Glas)$/.test(teilname(q.object))); if (t) tippe(t.object);
});
const sichtbar = (o) => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
function tippe(ziel) {
  for (let o = ziel; o; o = o.parent) {
    const m = /^(?:(Tuer_[LR][12])|(W\d+_Schiebewand_[LR][12])|(W\d+)_Klappe_[LR][12]|(Stromabnehmer\d)_Grund)$/.exec(o.name); if (!m) continue;
    const n = m[1] || m[2] || (m[3] ? m[3] + "_Klappen" : m[4]), auf = !offen[n]; if (auf && !m[4] && tempo > 0.1) { melde("Das geht nur im Stand."); return; }
    if (m[2]) { if (auf && offen[nachbar(n)]) melde("Die andere Wand fährt zuerst zu."); else melde(auf ? "Schiebewand auf" : "Schiebewand zu"); wand(n, auf); } else { bewege(n, auf); melde((m[1] ? "Tür " : m[3] ? "Entladeklappen " : "Stromabnehmer ") + (m[4] ? (auf ? "gehoben" : "gesenkt") : auf ? "auf" : "zu")); }
    knoepfe(); return;
  }
}

// ------------------------------------------------------------------ Kameras: [Wagen, Ort, Blickpunkt, innen, Bildwinkel]; Wagenkoordinaten x nach vorn, y hoch, z rechts
const KAMERA = {
  aussen: [0, [17.2, 2.5, 7.4], [3.6, 2.0, 0]], front: [0, [17.6, 2.5, 2.6], [8.6, 2.15, 0]], seite: [0, [0, 2.6, 17.5], [0, 2.2, 0]], dach: [0, [9.5, 9.6, 8.6], [0.6, 3.9, 0]], dg: [0, [8.6, 1.25, 5.6], [4.6, 0.85, 1.0]],
  fst: [0, [7.05, 2.86, 0.33], [8.60, 2.45, 0.12], 1, 84], kuppel: [0, [-6.6, 2.5, 6.2], [-9.5, 1.35, 0]],
};
let gewaehlt = null;
function matrix() { const w = wagen[bezug]; w.updateWorldMatrix(true, false); return w.matrixWorld.clone(); }          // Bezugssystem, in dem die Kamera mitfährt
function ansicht(k, i) {
  const X = wurzel.userData, a = camera.aspect, letzter = wagen.length - 1; let P, T, winkel = 42, innen = 0; letzteAnsicht = k; gewaehlt = i ?? null; weit = false;
  if (k === "ganz") {                                                // ganzer Zug: breit von der Seite, im Hochformat schräg an der Lok entlang
    bezug = X.wagen.reduce((b, w, j) => (Math.abs(w.mitte) < Math.abs(X.wagen[b].mitte) ? j : b), 0); weit = true; const m = X.wagen[bezug].mitte, L = X.laenge;
    if (a > 1.25) { T = V3(-m, 2, 0); P = V3(-m, 26, (L / 2 + 14) / (Math.tan(THREE.MathUtils.degToRad(21)) * a)); } else { T = V3(L * 0.17 - m, 0, 0); P = V3(L / 2 + 30 - m, 24, 40); }
  } else if (k === "wagen") {                                        // einzelner Wagen schräg von vorn
    bezug = i; const w = X.wagen[i], halb = /vordere Hälfte/.test(w.art), l = halb ? 17 : w.drehzapfenabstand / 2 + 2.8, d = l * 1.05 + 5.5; T = V3(halb ? -7.1 : 0, 2.0, 0); P = V3(T.x + l * 0.62, 3.9, d * 1.22);
  } else if (k === "schluss") { bezug = letzter; const w = X.wagen[letzter]; T = V3(-w.drehzapfenabstand / 2 - 1.2, 1.7, 0); P = V3(T.x - 9.5, 2.9, 6.0); }
  else { let p, t; [bezug, p, t, innen, winkel] = KAMERA[k]; winkel ||= 42; P = V3(...p); T = V3(...t); }
  if (!innen && seite < 0) P.z *= -1; if (drinnen !== !!innen) { drinnen = !!innen; setzeLicht(); } camera.fov = winkel; camera.updateProjectionMatrix();
  if (!innen && k !== "ganz" && a < 1.5) P = T.clone().add(P.sub(T).multiplyScalar(Math.min(1.9, 1.5 / a)));
  const M = matrix(); camera.position.copy(P.applyMatrix4(M)); controls.target.copy(T.applyMatrix4(M)); controls.minDistance = innen ? 0.05 : 1; controls.update(); sonnenstand(); letzteSchwellen(); if (k !== "wagen") el("wagenwahl").value = ""; zeichne(true);
}
for (const k of ["aussen", "front", "seite", "dach", "dg", "fst", "kuppel", "ganz", "schluss"]) el("k-" + k).onclick = () => { if (zug) ansicht(k); };
controls.addEventListener("change", () => zeichne(false));

// ------------------------------------------------------------------ Schleife: gezeichnet wird nur, wenn sich etwas ändert
const uhr = new THREE.Clock();
let zaehl = 0;
function schleife() {
  requestAnimationFrame(schleife);
  const dt = Math.min(uhr.getDelta(), 0.05);
  if (zug) {
    if (Object.values(clips).some((c) => { const a = mixer.existingAction(c); return a && a.isRunning(); })) { mixer.update(dt); zeichne(true); }
    const soll = zustand.fahrt ? Number(el("regler").value) / 3.6 : 0, a = tempo < soll ? 0.7 : 1.4; tempo += THREE.MathUtils.clamp(soll - tempo, -a * dt, a * dt);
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
window.__zug = { THREE, KAMERA, scene, camera, controls, renderer, zustand, ansicht, reiter, setzeZeile, setzeLicht, aufGleis, zeichne, bewege, wand, gruppe, spiele, tippe, gleis, GLEIS, lade, ladungAus, zeigeLadung, knoepfe, get offen() { return offen; }, get art() { return art; }, get zug() { return zug; }, get wurzel() { return wurzel; }, get wagen() { return wagen; }, get dgs() { return dgs; }, get clips() { return clips; }, get mixer() { return mixer; }, get stoffe() { return stoffe; }, get S() { return S; }, set S(v) { S = v; aufGleis(); }, get tempo() { return tempo; }, set tempo(v) { tempo = v; } };
const wunsch = new URLSearchParams(location.search).get("zug");
dockhoehe(); knoepfe(); lade(ZUEGE[wunsch] ? wunsch : "db"); schleife();
