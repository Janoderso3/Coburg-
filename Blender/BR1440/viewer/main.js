// 3D-Betrachter für das BR-1440-Modell (three.js). Zeigt die GLB-Dateien aus ../modelle, spielt die
// eingebauten Animationen (Türen, Stromabnehmer, Wischer), schaltet Licht und Zugzielanzeige und lässt den
// Zug durch einen Bogen fahren (Drehgestelle und Wagen folgen dem Gleis wie im Spiel).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const VARIANTEN = {
  hlb3: "HLB ET 352, 3-teilig",
  hlb4: "HLB, 4-teilig",
  sbahn4: "S-Bahn Nürnberg, 4-teilig",
  regio3: "DB Regio, 3-teilig",
  regio5: "DB Regio, 5-teilig (RE 8)",
};

const el = (id) => document.getElementById(id);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xbfd6ea);
scene.fog = new THREE.Fog(0xbfd6ea, 150, 700);
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.05, 2000);
camera.position.set(52, 4, 18);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(36, 2, 0);
controls.enableDamping = true;

const hemi = new THREE.HemisphereLight(0xdfefff, 0x5a5048, 1.2);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2.4);
sun.position.set(40, 60, 30);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 200 });
scene.add(sun, sun.target);

// ------------------------------------------------------------------ Gleis (Gerade, Bogen R 180 m, Gerade)
const R = 180, L1 = 160, ANG = Math.PI / 2.2;
const LB = R * ANG;
function gleisPunkt(s) {
  // Fahrtrichtung +x, Bogen nach links (in three: -z)
  if (s <= L1) return { p: new THREE.Vector3(s - L1, 0, 0), yaw: 0 };
  if (s <= L1 + LB) {
    const a = (s - L1) / R;
    return { p: new THREE.Vector3(R * Math.sin(a), 0, -R * (1 - Math.cos(a))), yaw: a };
  }
  const e = s - L1 - LB;
  const p0 = new THREE.Vector3(R * Math.sin(ANG), 0, -R * (1 - Math.cos(ANG)));
  const t = new THREE.Vector3(Math.cos(ANG), 0, -Math.sin(ANG));
  return { p: p0.addScaledVector(t, e), yaw: ANG };
}
const GLEIS_LAENGE = L1 + LB + 220;
(function baueGleis() {
  const schiene = new THREE.MeshStandardMaterial({ color: 0x8a8580, metalness: 0.8, roughness: 0.35 });
  const schwelle = new THREE.MeshStandardMaterial({ color: 0x6b6259, roughness: 0.9 });
  const schotter = new THREE.MeshStandardMaterial({ color: 0x7d766e, roughness: 1 });
  const nS = Math.floor(GLEIS_LAENGE / 0.6);
  const sw = new THREE.InstancedMesh(new THREE.BoxGeometry(0.26, 0.16, 2.6), schwelle, nS);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i < nS; i++) {
    const g = gleisPunkt(i * 0.6);
    q.setFromAxisAngle(up, g.yaw);
    m.compose(g.p.clone().add(new THREE.Vector3(0, -0.25, 0)), q, new THREE.Vector3(1, 1, 1));
    sw.setMatrixAt(i, m);
  }
  sw.receiveShadow = true;
  scene.add(sw);
  for (const off of [-0.7175, 0.7175]) {
    const pts = [];
    for (let s = 0; s <= GLEIS_LAENGE; s += 2) {
      const g = gleisPunkt(s);
      pts.push(g.p.clone().add(new THREE.Vector3(Math.sin(g.yaw) * off, -0.08, Math.cos(g.yaw) * off)));
    }
    const curve = new THREE.CatmullRomCurve3(pts);
    const geo = new THREE.TubeGeometry(curve, pts.length * 2, 0.04, 6, false);
    const mesh = new THREE.Mesh(geo, schiene);
    mesh.receiveShadow = true;
    scene.add(mesh);
  }
  const boden = new THREE.Mesh(new THREE.PlaneGeometry(1500, 1500), new THREE.MeshStandardMaterial({ color: 0x8f9a78, roughness: 1 }));
  boden.rotation.x = -Math.PI / 2;
  boden.position.y = -0.42;
  boden.receiveShadow = true;
  scene.add(boden);
  // Schotterbett folgt dem Gleis (Stücke von 2 m)
  const nB = Math.floor(GLEIS_LAENGE / 2);
  const bett = new THREE.InstancedMesh(new THREE.BoxGeometry(2.05, 0.1, 4.4), schotter, nB);
  for (let i = 0; i < nB; i++) {
    const g = gleisPunkt(i * 2 + 1);
    q.setFromAxisAngle(up, g.yaw);
    m.compose(g.p.clone().add(new THREE.Vector3(0, -0.38, 0)), q, new THREE.Vector3(1, 1, 1));
    bett.setMatrixAt(i, m);
  }
  bett.receiveShadow = true;
  scene.add(bett);
})();

// ------------------------------------------------------------------ Modell laden
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
let zug = null, mixer = null, clips = {}, wagen = [], dgs = [], dgS = [], radsaetze = [];
let zustand = { tuerenL: false, tuerenR: false, pant: false, tf: false, licht: true, richtung: 1, innen: true, fahrt: false,
                fern: false, taster: false, signal: false, fs: false, ziel: true };
let lichter = {}, zugziele = [], zugziel_ueber = [], fgiRaster = [1, 1], fgiHalte = [], ersteLadung = true;
let S = 0, startS = 0;

function quelle(key, aussen) {
  const name = `br1440_${key}${aussen ? "_aussen" : ""}${window.BR1440_ENDUNG || ".glb"}`;
  if (window.BR1440_EINGEBETTET && window.BR1440_EINGEBETTET[name]) return window.BR1440_EINGEBETTET[name];
  return (window.BR1440_PFAD || "../modelle/") + name;
}

function lade(key, aussen) {
  el("status").textContent = "lade …";
  if (zug) { scene.remove(zug); zug = null; }
  loader.load(quelle(key, aussen), (gltf) => {
    zug = gltf.scene;
    zug.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    scene.add(zug);
    mixer = new THREE.AnimationMixer(zug);
    clips = {};
    for (const c of gltf.animations) clips[c.name] = c;
    // Wagen und Drehgestelle finden (Reihenfolge von vorn nach hinten)
    wagen = []; dgs = []; radsaetze = [];
    zug.traverse((o) => {
      if (/^W\d+$/.test(o.name)) wagen.push(o);
      if (/^DG\d+$/.test(o.name)) dgs.push(o);
    });
    const num = (o) => parseInt(o.name.replace(/\D/g, ""));
    wagen.sort((a, b) => num(a) - num(b));
    dgs.sort((a, b) => num(a) - num(b));
    for (const w of wagen) w.userData.q0 = w.quaternion.clone();
    const x0 = dgs[0].position.x;
    dgS = dgs.map((d) => x0 - d.position.x);                // Abstand vom vordersten Drehzapfen
    for (const d of dgs) {
      d.userData.q0 = d.quaternion.clone();
      d.traverse((o) => { if (/Radsatz\d$/.test(o.name)) { o.userData.rot0 = o.quaternion.clone(); radsaetze.push({ o, d }); } });
    }
    const wurzel = zug.getObjectByName("BR1440_" + key) || zug;
    lichter = wurzel.userData.lichter || {};
    zugziele = wurzel.userData.zugziele || [];
    zugziel_ueber = wurzel.userData.zugziel_ueber || [];
    fgiRaster = wurzel.userData.fahrgastinfo_raster || [1, 1];
    fgiHalte = wurzel.userData.fahrgastinfo_halte || [];
    zielJ = 0; zielPhase = 0;
    const sel = el("ziel");
    sel.innerHTML = "";
    zugziele.forEach((z, j) => { const o = document.createElement("option"); o.value = j; o.textContent = z || "(dunkel)"; sel.appendChild(o); });
    sel.value = "0";
    const len = wurzel.userData.laenge || 73.3;
    el("info").textContent = `${wurzel.userData.titel || VARIANTEN[key]} · ${len.toFixed(1)} m · ${wagen.length} Wagen`;
    startS = L1 - 5;
    S = startS;
    setzeAufGleis(S);
    setzeLicht();
    if (ersteLadung) {            // beim ersten Laden den Zug ins Bild holen
      ersteLadung = false;
      const [p, t] = KAMERAS.aussen();
      camera.position.copy(p); controls.target.copy(t); controls.update();
    }
    el("status").textContent = "";
    zustand.tuerenL = zustand.tuerenR = zustand.pant = zustand.tf = zustand.kuppeln = false;
    aktualisiereKnoepfe();
  }, (e) => {
    const mb = (x) => (x / 1048576).toFixed(1);
    el("status").textContent = e.total ? `lade … ${mb(e.loaded)} von ${mb(e.total)} MB` : `lade … ${mb(e.loaded)} MB`;
  }, (e) => { el("status").textContent = "Fehler beim Laden: " + e.message; });
}

// Wagen und Drehgestelle auf das Gleis setzen: S = Lage des vordersten Drehzapfens
function setzeAufGleis(Sv) {
  if (!zug) return;
  zug.position.set(0, 0, 0);
  zug.rotation.set(0, 0, 0);
  const lagen = dgS.map((d) => gleisPunkt(Sv - d));
  const Y = new THREE.Vector3(0, 1, 0);
  dgs.forEach((d, i) => {
    d.position.copy(lagen[i].p);
    d.quaternion.setFromAxisAngle(Y, lagen[i].yaw).multiply(d.userData.q0);
  });
  wagen.forEach((w, i) => {
    const a = lagen[i].p, b = lagen[i + 1].p;
    w.position.copy(a).add(b).multiplyScalar(0.5);
    const dir = a.clone().sub(b);
    const yaw = Math.atan2(-dir.z, dir.x);
    w.quaternion.setFromAxisAngle(Y, yaw).multiply(w.userData.q0);
  });
  // Räder drehen: Weg / Radius, Drehachse = lokale z-Achse (Blender y)
  const ang = (Sv - startS) / 0.425;
  for (const { o, d } of radsaetze) {
    const sign = Math.abs(d.userData.q0.y) > 0.7 ? 1 : -1;
    o.quaternion.copy(o.userData.rot0).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), sign * ang));
  }
}

// Schaltbare Lichter: Einschaltwerte stehen in den Extras des Zugs ("lichter": Material -> farbe, staerke)
function schalte(mat, an) {
  const L = lichter[mat.name];
  if (!L) return;
  if (Array.isArray(L.farbe)) mat.emissive.setRGB(L.farbe[0], L.farbe[1], L.farbe[2], THREE.LinearSRGBColorSpace);
  else mat.emissive.setRGB(1, 1, 1);
  // Fernlicht: dieselbe weiße Leuchte heller
  const st = mat.name === "Licht_Spitze" && zustand.fern && L.staerke_fern ? L.staerke_fern : L.staerke;
  mat.emissiveIntensity = an ? st : 0;
}

function setzeLicht() {
  if (!zug) return;
  const vorn = zustand.richtung > 0 ? wagen[0] : wagen[wagen.length - 1];
  const an = {
    Licht_Spitze: zustand.licht, Licht_Schluss: zustand.licht, Innenlicht: zustand.innen, Licht_Innenanzeige: zustand.innen,
    Licht_Tuertaster: zustand.taster, Licht_Tuersignal: zustand.signal, Licht_Fuehrerstand: zustand.fs, Zugziel: zustand.ziel,
    Licht_Fahrgastinfo: zustand.innen,
  };
  zug.traverse((o) => {
    if (/_Licht_Spitze$/.test(o.name)) o.visible = zustand.licht && o.parent === vorn;
    if (/_Licht_Schluss$/.test(o.name)) o.visible = zustand.licht && o.parent !== vorn;
    if (o.isMesh && o.material) {
      const n = o.material.name;
      if (n in an) schalte(o.material, an[n]);
      else if (n.startsWith("Licht_Anzeige")) schalte(o.material, zustand.licht);   // Pultbildschirme laufen im Betrieb
    }
  });
}

// Zugziel: je Ziel zwei Zeilen in der Textur (2j Ziel, 2j+1 "über …"), Ziel 0 = Ziel der Variante.
// Die Anzeige wechselt alle 3 s zwischen beiden Zeilen, wenn es Zwischenhalte gibt.
let zielJ = 0, zielPhase = 0;
function zeigeZeile(r) {
  if (!zug || !zugziele.length) return;
  const n = 2 * zugziele.length;
  zug.traverse((o) => {
    // Zugziel außen und LED-Innenanzeige: gleiche Zeilenordnung (2j Ziel, 2j+1 "über …" bzw. "Nächster Halt")
    if (o.isMesh && o.material && (o.material.name === "Zugziel" || o.material.name === "Licht_Innenanzeige")) {
      for (const t of [o.material.map, o.material.emissiveMap]) if (t) { t.offset.set(0, r / n); t.needsUpdate = true; }
    }
  });
}
function setzeZiel(j) {
  if (!zug) return;
  zielJ = j; zielPhase = 0; zeigeZeile(2 * j);
  // TFT-Fahrgastinfo: Ziel j im Rasterfeld (j % Spalten, j // Spalten)
  const [sp, ze] = fgiRaster;
  zug.traverse((o) => {
    if (o.isMesh && o.material && o.material.name === "Licht_Fahrgastinfo") {
      for (const t of [o.material.map, o.material.emissiveMap]) if (t) { t.offset.set((j % sp) / sp, Math.floor(j / sp) / ze); t.needsUpdate = true; }
    }
  });
}
setInterval(() => {
  if (!zug || !((zugziel_ueber[zielJ] || "") || (fgiHalte[zielJ] || []).length)) return;
  zielPhase = 1 - zielPhase;
  zeigeZeile(2 * zielJ + zielPhase);
}, 3000);

function spiele(name, vor) {
  const c = clips[name];
  if (!c || !mixer) return;
  const a = mixer.clipAction(c);
  a.setLoop(THREE.LoopOnce);
  a.clampWhenFinished = true;
  a.enabled = true;
  if (!a.isRunning() && a.time === 0 && !vor) return;
  a.paused = false;
  a.timeScale = vor ? 1 : -1;
  if (vor && a.time >= c.duration) a.time = c.duration;
  if (!a.isRunning()) a.play();
}

function aktualisiereKnoepfe() {
  el("b-tl").classList.toggle("an", zustand.tuerenL);
  el("b-tr").classList.toggle("an", zustand.tuerenR);
  el("b-pant").classList.toggle("an", zustand.pant);
  el("b-tf").classList.toggle("an", zustand.tf);
  el("b-kuppeln").classList.toggle("an", !!zustand.kuppeln);
  el("b-licht").classList.toggle("an", zustand.licht);
  el("b-innen").classList.toggle("an", zustand.innen);
  el("b-fern").classList.toggle("an", zustand.fern);
  el("b-taster").classList.toggle("an", zustand.taster);
  el("b-signal").classList.toggle("an", zustand.signal);
  el("b-fs").classList.toggle("an", zustand.fs);
  el("b-ziel").classList.toggle("an", zustand.ziel);
  el("b-ziel").textContent = zustand.ziel ? "Zugziel an" : "Zugziel aus";
  el("b-fahrt").classList.toggle("an", zustand.fahrt);
}

el("b-tl").onclick = () => { zustand.tuerenL = !zustand.tuerenL; spiele("Tueren_links_auf", zustand.tuerenL); aktualisiereKnoepfe(); };
el("b-tr").onclick = () => { zustand.tuerenR = !zustand.tuerenR; spiele("Tueren_rechts_auf", zustand.tuerenR); aktualisiereKnoepfe(); };
el("b-pant").onclick = () => { zustand.pant = !zustand.pant; spiele("Stromabnehmer_heben", zustand.pant); aktualisiereKnoepfe(); };
el("b-tf").onclick = () => { zustand.tf = !zustand.tf; spiele("TfTueren_auf", zustand.tf); aktualisiereKnoepfe(); };
el("b-kuppeln").onclick = () => {
  zustand.kuppeln = !zustand.kuppeln;
  spiele("Kupplung_vorn", zustand.kuppeln); spiele("Kupplung_hinten", zustand.kuppeln);
  aktualisiereKnoepfe();
};
el("b-wisch").onclick = () => { const c = clips["Wischer"]; if (c) { const a = mixer.clipAction(c); a.reset(); a.setLoop(THREE.LoopRepeat, 3); a.play(); } };
el("b-licht").onclick = () => { zustand.licht = !zustand.licht; setzeLicht(); aktualisiereKnoepfe(); };
el("b-richt").onclick = () => { zustand.richtung *= -1; setzeLicht(); };
el("b-innen").onclick = () => { zustand.innen = !zustand.innen; setzeLicht(); aktualisiereKnoepfe(); };
for (const [id, k] of [["b-fern", "fern"], ["b-taster", "taster"], ["b-signal", "signal"], ["b-fs", "fs"], ["b-ziel", "ziel"]]) {
  el(id).onclick = () => { zustand[k] = !zustand[k]; setzeLicht(); aktualisiereKnoepfe(); };
}
el("ziel").onchange = () => setzeZiel(parseInt(el("ziel").value, 10));
el("b-fahrt").onclick = () => {
  zustand.fahrt = !zustand.fahrt;
  if (zustand.fahrt && (zustand.tuerenL || zustand.tuerenR)) {
    if (zustand.tuerenL) el("b-tl").onclick();
    if (zustand.tuerenR) el("b-tr").onclick();
  }
  aktualisiereKnoepfe();
};
el("variante").onchange = () => lade(el("variante").value, el("aussen").checked);
el("aussen").onchange = () => lade(el("variante").value, el("aussen").checked);

// Einzelne Tür per Klick öffnen/schließen (Clip "<Tür>_auf"); Ziehen dreht weiter die Kamera
const strahl = new THREE.Raycaster(), maus = new THREE.Vector2();
const offen = {};
let druck = null;
renderer.domElement.addEventListener("pointerdown", (e) => { druck = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener("pointerup", (e) => {
  if (!zug || !druck || Math.hypot(e.clientX - druck[0], e.clientY - druck[1]) > 5) return;
  const r = renderer.domElement.getBoundingClientRect();
  maus.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  strahl.setFromCamera(maus, camera);
  const treffer = strahl.intersectObject(zug, true)[0];
  if (!treffer) return;
  for (let o = treffer.object; o; o = o.parent) {
    const m = /^(W\d+_(?:Tuer\d+_[LR]|TfTuer_[LR]))[ab]?$/.exec(o.name);
    if (m) {
      const clip = m[1] + "_auf";
      offen[clip] = !offen[clip];
      spiele(clip, offen[clip]);
      const t = /^W(\d+)_(?:Tuer(\d+)|TfTuer)_([LR])$/.exec(m[1]);
      const seite = t[3] === "L" ? "links" : "rechts";
      const was = t[2] ? `Tür ${t[2]} ${seite}` : `Führerstandstür ${seite}`;
      el("status").textContent = `${offen[clip] ? "öffne" : "schließe"} Wagen ${t[1]}, ${was}`;
      setTimeout(() => { el("status").textContent = ""; }, 1500);
      break;
    }
  }
});

// Kamera-Vorgaben
const KAMERAS = {
  aussen: () => { const g = gleisPunkt(S); return [g.p.clone().add(new THREE.Vector3(14, 3, 12)), g.p.clone().add(new THREE.Vector3(-4, 2, 0))]; },
  seite: () => { const g = gleisPunkt(S - 30); return [g.p.clone().add(new THREE.Vector3(0, 3, 55)), g.p.clone().add(new THREE.Vector3(0, 2, 0))]; },
  innen: () => kameraImWagen(0, -8, 2.15, 4, 1.7),
  oben: () => { const g = gleisPunkt(S - 35); return [g.p.clone().add(new THREE.Vector3(5, 75, 30)), g.p.clone()]; },
  fuehrer: () => kameraImWagen(0, 9.5, 2.85, 16, 2.4),
};
function kameraImWagen(i, x, z, x2, z2) {
  const w = wagen[i];
  if (!w) return KAMERAS.aussen();
  return [w.localToWorld(new THREE.Vector3(x, z, 0)), w.localToWorld(new THREE.Vector3(x2, z2, 0))];
}
for (const k of Object.keys(KAMERAS)) {
  el("k-" + k).onclick = () => { const [p, t] = KAMERAS[k](); camera.position.copy(p); controls.target.copy(t); controls.update(); };
}

const uhr = new THREE.Clock();
function schleife() {
  const dt = Math.min(uhr.getDelta(), 0.05);
  if (mixer) mixer.update(dt);
  if (zustand.fahrt && zug) {
    const v = 12;                                            // m/s
    const vorher = gleisPunkt(S).p.clone();
    S += v * dt;
    const maxS = GLEIS_LAENGE - 10;
    if (S > maxS) S = dgS[dgS.length - 1] + 5;
    setzeAufGleis(S);
    const nach = gleisPunkt(S).p;
    const d = nach.clone().sub(vorher);
    if (d.length() < 5) { camera.position.add(d); controls.target.add(d); }
  }
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(schleife);
}
window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
const sel = el("variante");
for (const [k, v] of Object.entries(VARIANTEN)) { const o = document.createElement("option"); o.value = k; o.textContent = v; sel.appendChild(o); }
window.__br1440 = { camera, controls, gleisPunkt, zustand, setzeZiel, setzeLicht, get zug() { return zug; },
                    get zugziele() { return zugziele; }, get S() { return S; }, set S(v) { S = v; setzeAufGleis(S); } };
sel.value = "hlb3";
lade("hlb3", false);
schleife();
