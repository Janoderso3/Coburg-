// 3D-Betrachter für den MAN Lion's City A21 der SÜC Coburg: ansehen, einsteigen, bedienen, fahren. three.js, Modell aus modelle/.
import * as T from 'three';
import { GLTFLoader } from './lib/GLTFLoader.js';
import { MeshoptDecoder } from './lib/meshopt_decoder.module.js';
import { Strasse, STUECK } from './strasse.js';
import { Busklang } from './klang.js';

const el = i => document.getElementById(i), V = (x, y, z) => new T.Vector3(x, y, z), klemm = (x, a, b) => Math.min(b, Math.max(a, x)), GRAD = Math.PI / 180, start = el('start');
const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;
const leinwand = document.createElement('canvas'); leinwand.id = 'bild'; document.body.prepend(leinwand);
const R = new T.WebGLRenderer({ canvas: leinwand, antialias: true, powerPreference: 'high-performance' }); R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.toneMapping = T.NeutralToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.shadowMap.autoUpdate = false;
const szene = new T.Scene(), kamera = new T.PerspectiveCamera(38, 1, .05, 900); szene.fog = new T.Fog(0xdfe6ea, 70, 260);

// ---------------------------------------------------------------- Himmel, Sonne, Spiegelbild der Umgebung
function himmel(stufen, wolken) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 512); stufen.forEach(([t, f]) => g.addColorStop(t, f)); x.fillStyle = g; x.fillRect(0, 0, 1024, 512);
  if (wolken) for (let i = 0; i < 46; i++) { const u = (i * 197) % 1024, v = 60 + (i * 71) % 150, r = 26 + (i * 37) % 60; for (let k = 0; k < 6; k++) { const X = u + (k - 2.5) * r * .8, Y = v + ((k * 53 + i * 17) % 20) - 8, w = x.createRadialGradient(X, Y, 0, X, Y, r); w.addColorStop(0, 'rgba(255,255,255,.20)'); w.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = w; for (const o of [0, -1024, 1024]) { x.setTransform(1, 0, 0, .42, o, Y * .58); x.fillRect(X - r, Y - r, 2 * r, 2 * r); } x.setTransform(1, 0, 0, 1, 0, 0); } }
  const t = new T.CanvasTexture(c); t.mapping = T.EquirectangularReflectionMapping; t.colorSpace = T.SRGBColorSpace; return t;
}
const TAG = { bild: himmel([[0, '#3f7fc0'], [.28, '#7fb0dc'], [.46, '#cfe0ea'], [.5, '#dfe6ea'], [.52, '#8d8f86'], [1, '#66675f']], true), nebel: 0xdfe6ea, sonne: 2.7, farbe: 0xfff1dc, hemi: .75, umg: 1.15 }, NACHT = { bild: himmel([[0, '#050914'], [.35, '#0b1426'], [.48, '#233049'], [.5, '#2a3650'], [.52, '#0b0d10'], [1, '#070809']]), nebel: 0x1b2436, sonne: .30, farbe: 0x9db6e4, hemi: .34, umg: .95 };
const hemi = new T.HemisphereLight(0xe9f1f8, 0x77736a, .5), sonne = new T.DirectionalLight(0xffffff, 3); sonne.position.set(9.5, 12, -8.5); sonne.castShadow = true; sonne.shadow.mapSize.set(2048, 2048); sonne.shadow.bias = -.0004; sonne.shadow.normalBias = .025; Object.assign(sonne.shadow.camera, { left: -9, right: 9, top: 8, bottom: -8, near: 1, far: 34 });
const kegel = new T.SpotLight(0xfff2da, 0, 80, .44, 1, 1.1); kegel.position.set(0, .75, -5.8); kegel.target.position.set(0, -.3, -22); const leselicht = new T.PointLight(0xfff0d6, 0, 3.2, 1.6); leselicht.position.set(-.85, 2.05, -4.75);
szene.add(hemi, sonne, sonne.target, kegel, kegel.target, leselicht);
const strasse = new Strasse(); szene.add(strasse.g);
const pmrem = new T.PMREMGenerator(R); let umgebung = null; const RAUM = pmrem.fromEquirectangular(himmel([[0, '#f4f2ec'], [.3, '#ffffff'], [.5, '#e9ebec'], [.7, '#b9bab8'], [1, '#8f9090']])).texture;
function spiegele() { const y = strasse.g.position.y; strasse.g.position.y = -1.5; const s = new T.Scene(); s.background = zustand.nacht ? NACHT.bild : TAG.bild; s.add(new T.HemisphereLight(0xffffff, 0x777777, zustand.nacht ? .35 : 1.6), strasse.g); const l = new T.DirectionalLight(0xfff1dc, zustand.nacht ? 0 : 2); l.position.set(9, 12, -8); s.add(l); const t = pmrem.fromScene(s, 0, .5, 600).texture; szene.add(strasse.g); strasse.g.position.y = y; if (umgebung) umgebung.dispose(); umgebung = t; szene.environment = t; }

// ---------------------------------------------------------------- Zustand
const zustand = { tuer1: false, tuer2: false, knie: false, rampe: false, wunsch: false, wisch: false, nacht: false, abblend: true, fern: false, nebel: false, blinkl: false, blinkr: false, warn: false, innen: true, fahrer: false, anzeige: true, ton: true, fahrt: false };
let bus = null, wurzel = null, aufbau = null, mixer = null, clips = {}, lichter = {}, stoffe = {}, ziele = [], zeile = 0, zielbild = null, raeder = [], schein = [], neu = true, schatten = true, takt = 0, klang = null, wackel = 0;
let v = 0, s = 0, halt = null, lenk = 0, lenkSoll = 0, gang = 1, n = 0, motor = true, last = 0, brems = 0;
const zeichne = (mit = false) => { neu = true; if (mit) schatten = true; };

// ---------------------------------------------------------------- Laden mit Fortschritt
async function lade() {
  const a = await fetch(start.dataset.modell); if (!a.ok) throw new Error(a.status); const soll = +start.dataset.bytes, teile = []; let da = 0; const l = a.body.getReader(); for (;;) { const { done, value } = await l.read(); if (done) break; teile.push(value); da += value.length; el('balken').value = Math.min(1, da / soll); }
  const b = new Uint8Array(da); let o = 0; for (const t of teile) { b.set(t, o); o += t.length; } el('ladetext').textContent = 'Der Bus wird aufgebaut'; await MeshoptDecoder.ready; const L = new GLTFLoader(); L.setMeshoptDecoder(MeshoptDecoder); return L.parseAsync(b.buffer, '');
}
const INNEN = /^(Innenraum|Fahrerplatz|Lenkrad|Lenksaeule|Pult|Zeiger|Rampe)/, teil = o => { while (o && (!o.name || !/^(Tuer|Rampe|Wischer|Lenkrad|Innenraum|Fahrerplatz|Karosserie|Rad_|Spiegel|Ziel|Zeiger|Unterboden|Aufbau|Pult|Lenk)/.test(o.name))) o = o.parent; return o; };
function richteEin(gltf) {
  bus = gltf.scene; szene.add(bus); bus.traverse(o => { if (o.userData && o.userData.lichter) wurzel = o; }); aufbau = bus.getObjectByName('Aufbau'); lichter = JSON.parse(wurzel.userData.lichter); ziele = JSON.parse(wurzel.userData.ziele); const fertig = new Map();
  bus.traverse(o => {
    if (!o.isMesh) return; const t = teil(o), drin = !!t && INNEN.test(t.name), m = o.material, k = m.name + (drin ? '|' : ''); let q = fertig.get(k);
    if (!q) {                                                          // einfache Stoffe statt der teuren mit Klarlack; Lack, Glas und Spiegel behalten Glanz
      q = new T.MeshStandardMaterial({ name: m.name, color: m.color, map: m.map, roughness: m.roughness, metalness: m.metalness, transparent: m.transparent, opacity: m.opacity, emissive: m.emissive, emissiveMap: m.emissiveMap, emissiveIntensity: m.emissiveIntensity, side: m.side, alphaTest: m.alphaTest }); if (m.map) m.map.anisotropy = 8; if (m.emissiveMap) m.emissiveMap.anisotropy = 8;
      if (m.name === 'lack' || m.name === 'blende') { q.roughness = .20; q.envMapIntensity = 1.0; } if (m.transparent) { q.depthWrite = false; if (/^glas/.test(m.name)) { q.roughness = .03; q.envMapIntensity = 1.25; } } if (m.name === 'spiegelglas') { q.metalness = 1; q.roughness = .02; q.color.set(0xe8eef2); }
      if (/^Licht_/.test(m.name)) { const L = lichter[m.name]; q.emissive.setRGB(...L.farbe); q.userData.licht = L; } if (drin) { q.userData.innen = true; q.envMap = RAUM; } fertig.set(k, q); (stoffe[m.name] ||= []).push(q); if (/^Licht_Ziel_/.test(m.name)) (zielbild ||= new Set()).add(q.emissiveMap);
    }
    o.material = q; o.castShadow = !m.transparent && !(t && /^(Zeiger|Ziel)/.test(t.name)); o.receiveShadow = !m.transparent; if (m.transparent) o.renderOrder = drin ? 1 : 2;
  });
  mixer = new T.AnimationMixer(bus); for (const c of gltf.animations) clips[c.name] = c; raeder = ['Rad_VR', 'Rad_VL', 'Rad_HR', 'Rad_HL'].map(k => bus.getObjectByName(k)); aufbau.add(leselicht); aufbau.add(kegel, kegel.target); baueSchein(); setzeZiel(0); schalte(); tageszeit(); ansicht('vorn', true); el('laden').remove(); for (const k of ['z-zurueck', 'z-weiter']) el(k).hidden = false; knoepfe(); zeichne(true);
}

// ---------------------------------------------------------------- Zielanzeige: sechzehn Zeilen untereinander in der Textur, oben im Kopf groß
function setzeZiel(z) { zeile = (z + ziele.length) % ziele.length; for (const t of zielbild) { t.offset.y = zeile / ziele.length; t.needsUpdate = false; } const [q] = stoffe.Licht_Ziel_vorn, i = q.emissiveMap.image, x = el('led').getContext('2d'), h = i.height / ziele.length; x.globalCompositeOperation = 'source-over'; x.clearRect(0, 0, 960, 120); for (let k = 0; k < 3; k++) { x.drawImage(i, 0, h * zeile, i.width, h, 0, 0, 960, 120); x.globalCompositeOperation = 'lighter'; } el('led').setAttribute('aria-label', ziele[zeile].join(' ').trim()); zeichne(); }
el('z-zurueck').onclick = () => { if (bus) { tonStart(); setzeZiel(zeile - 1); klang?.spiele('schalter'); } }; el('z-weiter').onclick = () => { if (bus) { tonStart(); setzeZiel(zeile + 1); klang?.spiele('schalter'); } };

// ---------------------------------------------------------------- Lichter
let blinkAn = false; const HELL = { Abblend: .5, Fern: .5, Blinker: .8, Stand: .7, Bremse: 1.1, Schluss: 1.2, Innen: .42, Ziel: .62, Instrumente: .9, Bildschirm: .8 };
function schalte() {
  if (!bus) return; const Z = zustand, l = (Z.blinkl || Z.warn) && blinkAn, r = (Z.blinkr || Z.warn) && blinkAn, an = m => {
    const k = m.slice(6); if (/^Abblend/.test(k)) return Z.abblend; if (/^Fern/.test(k)) return Z.fern; if (/^Blinker/.test(k)) return /_R$/.test(k) ? r : l; if (k === 'Nebel') return Z.nebel; if (k === 'Nebelschluss') return Z.nebel && Z.nacht; if (/^(Stand|Schluss|Umriss|Kennzeichen|Seite)/.test(k)) return Z.abblend || Z.nacht; if (k === 'Bremse') return brems > .02 || (v < .05 && !Z.fahrt && (Z.tuer1 || Z.tuer2)); if (k === 'Rueckfahr') return false;
    if (k === 'Innen') return Z.innen; if (k === 'Fahrer') return Z.fahrer; if (k === 'Haltewunsch') return Z.wunsch; if (k === 'Tuerwarnung') return warnung > 0 && blinkAn; if (/^(Ziel|Instrumente|Bildschirm|Zeiger|Taste)/.test(k)) return Z.anzeige; if (k === 'Tuertaster') return v < .1; return true; };
  for (const [m, Q] of Object.entries(stoffe)) if (/^Licht_/.test(m)) { const e = an(m), f = HELL[m.slice(6).split('_')[0]] ?? .8; for (const q of Q) q.emissiveIntensity = e ? q.userData.licht.staerke * f * (Z.nacht ? .75 : 1) : 0; }
  for (const Q of Object.values(stoffe)) for (const q of Q) if (q.userData.innen) q.envMapIntensity = Z.nacht ? (Z.innen ? .72 : .025) : Z.innen ? .66 : .50; kegel.intensity = Z.nacht ? (Z.fern ? 190 : Z.abblend ? 95 : 0) : 0; kegel.target.position.set(0, Z.fern ? .6 : -.1, -22); leselicht.intensity = Z.fahrer ? (Z.nacht ? 2.2 : 1.2) : 0; scheinen(); zeichne();
}
function tageszeit() { const H = zustand.nacht ? NACHT : TAG; szene.background = H.bild; szene.fog.color.setHex(H.nebel); sonne.intensity = H.sonne; sonne.color.setHex(H.farbe); hemi.intensity = H.hemi; strasse.nacht(zustand.nacht); spiegele(); szene.environmentIntensity = H.umg; schalte(); zeichne(true); }
// Lichtschein: weiche Scheiben vor den Lampen, nur zu sehen, wenn die Lampe zur Kamera zeigt
let scheinbild = null;
function baueSchein() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.14, 'rgba(255,255,255,.55)'); g.addColorStop(.4, 'rgba(255,255,255,.12)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); scheinbild = new T.CanvasTexture(c); aufbau.updateWorldMatrix(true, true); const kiste = new T.Box3();
  for (const [name, farbe, gross, z] of [['Licht_Abblend_R', 0xfff4e0, .62, -1], ['Licht_Abblend_L', 0xfff4e0, .62, -1], ['Licht_Fern_R', 0xf4f7ff, .85, -1], ['Licht_Fern_L', 0xf4f7ff, .85, -1], ['Licht_Blinker_R', 0xff8a10, .50, -1], ['Licht_Blinker_L', 0xff8a10, .50, -1], ['Licht_Blinker_hinten_R', 0xff8a10, .50, 1], ['Licht_Blinker_hinten_L', 0xff8a10, .50, 1], ['Licht_Schluss', 0xff1a10, .32, 1], ['Licht_Bremse', 0xff1a10, .55, 1]]) {
    const L = []; bus.traverse(o => { if (o.isMesh && o.material.name === name) L.push(o); }); for (const o of L) { kiste.setFromObject(o); const M = kiste.getCenter(new T.Vector3()), b = kiste.getSize(new T.Vector3()), orte = b.x > 1 ? [V(kiste.min.x + .10, M.y, M.z), V(kiste.max.x - .10, M.y, M.z)] : [M]; for (const p of orte) { p.z += z * .10; const q = new T.Sprite(new T.SpriteMaterial({ map: scheinbild, color: farbe, blending: T.AdditiveBlending, transparent: true, depthWrite: false, fog: false })); q.position.copy(p); q.scale.setScalar(gross); q.renderOrder = 5; aufbau.attach(q); schein.push({ q, name, z }); } }
  }
}
const wo = new T.Vector3(); function scheinen() { const N = zustand.nacht ? 1 : .45; for (const { q, name, z } of schein) { const an = stoffe[name][0].emissiveIntensity > 0, d = wo.setFromMatrixPosition(q.matrixWorld).sub(kamera.position).normalize(), k = klemm(-d.z * z * 1.6 - .2, 0, 1); q.visible = an && k > .02 && !drinnen; q.material.opacity = k * N; } }

// ---------------------------------------------------------------- Bewegungen
const spielt = {}, offen = {};
function bewege(name, auf) { const c = clips[name]; if (!c) return; const a = spielt[name] ||= mixer.clipAction(c); a.setLoop(T.LoopOnce); a.clampWhenFinished = true; a.paused = false; a.enabled = true; if (!a.isRunning() && !offen[name] && auf) a.reset(); a.timeScale = ruhig ? 8 : auf ? 1 : -1; if (!auf && a.time === 0) a.time = c.duration; offen[name] = auf; a.play(); }
let warnung = 0;
const TAT = {
  tuer1: () => tuer(1), tuer2: () => tuer(2),
  knie: () => { if (faehrt()) return; zustand.knie = !zustand.knie; bewege('Kneeling', zustand.knie); ton(zustand.knie ? 'senken' : 'heben'); melde(zustand.knie ? 'Der Bus senkt sich an der Türseite um 8 cm' : 'Der Bus hebt sich wieder'); },
  rampe: () => { if (faehrt()) return; if (!zustand.rampe && !zustand.tuer2) { tuer(2); setTimeout(() => { if (zustand.tuer2 && !zustand.rampe) TAT.rampe(); knoepfe(); }, 1900); return; } zustand.rampe = !zustand.rampe; bewege('Rampe_auf', zustand.rampe); ton(zustand.rampe ? 'rampe' : 'rampe_zu'); },
  wunsch: () => { if (!zustand.wunsch) { zustand.wunsch = true; ton('glocke'); melde('Haltewunsch'); } schalte(); }, wisch: () => { zustand.wisch = !zustand.wisch; }, hupe: () => ton('hupe'),
  nacht: () => { zustand.nacht = !zustand.nacht; tageszeit(); }, warn: () => { zustand.warn = !zustand.warn; zustand.blinkl = zustand.blinkr = false; blinkStart(); }, blinkl: () => { zustand.blinkl = !zustand.blinkl; zustand.blinkr = zustand.warn = false; blinkStart(); }, blinkr: () => { zustand.blinkr = !zustand.blinkr; zustand.blinkl = zustand.warn = false; blinkStart(); },
  ton: () => { zustand.ton = !zustand.ton; tonStart(); klang?.laut(zustand.ton ? .85 : 0); }, fahrt: () => abfahren(),
};
for (const k of ['abblend', 'fern', 'nebel', 'innen', 'fahrer', 'anzeige']) TAT[k] = () => { zustand[k] = !zustand[k]; if (k === 'fern' && zustand.fern) zustand.abblend = true; if (k === 'abblend' && !zustand.abblend) zustand.fern = false; ton('schalter'); schalte(); };
const faehrt = () => { if (v > .05 || zustand.fahrt) { melde('Das geht nur im Stand'); return true; } return false; };
function tuer(k) { if (faehrt()) return; const q = 'tuer' + k; if (zustand[q] && k === 2 && zustand.rampe) { TAT.rampe(); setTimeout(() => { if (zustand.tuer2 && !zustand.rampe) tuer(2); knoepfe(); }, 3100); return; } zustand[q] = !zustand[q]; bewege(`Tuer_${k}_auf`, zustand[q]); ton(zustand[q] ? 'tuer_auf' : 'tuer_zu'); if (zustand[q]) zustand.wunsch = false; else warnung = 1.9; schalte(); }
function blinkStart() { takt = 0; blinkAn = zustand.blinkl || zustand.blinkr || zustand.warn; if (blinkAn) ton('tick'); schalte(); }
function abfahren() {
  if (zustand.fahrt) { zustand.fahrt = false; const weg = v * v / 2 / 1.15 + v * 1.2; halt = Math.ceil((s + weg) / STUECK) * STUECK; melde('Nächster Halt: Theaterplatz'); zustand.wunsch = true; ton('glocke'); schalte(); return; }
  if (v > .1) { zustand.fahrt = true; halt = null; return; } const zu = zustand.rampe ? 5.0 : zustand.tuer1 || zustand.tuer2 ? 2.0 : 0; if (zustand.rampe) TAT.rampe(); setTimeout(() => { for (const k of [1, 2]) if (zustand['tuer' + k]) tuer(k); if (zustand.knie) TAT.knie(); knoepfe(); }, zustand.rampe === false && zu === 5 ? 3000 : 0); warte = zu; zustand.fahrt = true; halt = null; zustand.wunsch = false; zustand.blinkl = !ruhig; zustand.blinkr = zustand.warn = false; blinkStart(); setTimeout(() => { zustand.blinkl = false; schalte(); knoepfe(); }, zu * 1000 + 3600); setTimeout(() => { if (zustand.fahrt) ton('bremse_los'); }, zu * 1000 + 300);
}
let warte = 0;

// ---------------------------------------------------------------- Fahren: 206 kW, 14 t, Sechsgang-Automatik
const GAENGE = [3.43, 2.01, 1.42, 1, .83, .59], ACHSE = 6.2, RAD = .478;
function fahre(dt) {
  const soll = +el('regler').value / 3.6; let a = 0; if (warte > 0) { warte -= dt; } else if (zustand.fahrt) { const zug = Math.min(1.05, 206000 * .8 / 14500 / Math.max(v, 1.5)); a = klemm((soll - v) * .9, -1.0, zug); } else if (halt !== null) { const weg = halt - s; if (weg <= .02 || (v < .06 && weg < .4)) { v = 0; s = halt; halt = null; ton('feststell'); a = 0; schalte(); } else { const b = v * v / 2 / weg; a = b > 1.0 ? -b : v < 7 && weg > v * v / 2 / .95 + 1 ? .6 : 0; } } else a = -v * 3;
  if (v > 0 || a > 0) { v = Math.max(0, v + a * dt); if (halt !== null && v < .25) v = Math.min(.25, Math.max(v, .12)); s += v * dt; const w = v * dt / RAD; for (const r of raeder) r.rotation.x -= w; strasse.setze(s); zeichne(); }
  const l = a > .05 ? klemm(a / 1.0, .25, 1) : 0, b = a < -.25 ? klemm(-a / 1.2, 0, 1) : 0; if ((b > .02) !== (brems > .02)) { brems = b; schalte(); } brems = b; last += (l - last) * Math.min(1, dt * 5);
  const dreh = g => v / (2 * Math.PI * RAD) * 60 * GAENGE[g - 1] * ACHSE; if (gang < 6 && dreh(gang) > 1150 + 650 * last) gang++; else if (gang > 1 && dreh(gang) < 780 + 260 * last) gang--; const nz = Math.max(600 + (v < 3 && last > .1 ? 420 * last : 0), Math.min(2150, dreh(gang))); n += (nz - n) * Math.min(1, dt * 5);
  const nick = klemm(a * .0042, -.007, .006); wackel += (nick - wackel) * Math.min(1, dt * 3.2); if (Math.abs(wackel - (aufbau.userData.nick || 0)) > 1e-5) { aufbau.userData.nick = wackel; zeichne(); }
  stelleZeiger('Zeiger_Tempo', v * 3.6 / 120); stelleZeiger('Zeiger_Drehzahl', n / 3000); const t = Math.round(v * 3.6) + ' km/h'; if (el('tempo').textContent !== t) el('tempo').textContent = t;
}
const zeigerteil = {}; function stelleZeiger(k, w) { const o = zeigerteil[k] ||= bus.getObjectByName(k), r = -klemm(w, 0, 1) * 270 * GRAD; if (o && Math.abs(o.rotation.y - r) > .002) { o.rotation.y = r; zeichne(); } }
const INNENRAD = 38 * GRAD; function lenke(dt) { lenk += (lenkSoll - lenk) * Math.min(1, dt * 7); if (Math.abs(lenk - (lenke.alt ?? 0)) < 1e-4) return; lenke.alt = lenk; const g = q => { const w = Math.abs(lenk); return Math.sign(-lenk) * (q ? Math.atan(w * Math.tan(INNENRAD)) : Math.atan(w / (1 / Math.tan(INNENRAD) + 2.1 / 5.875))); }; bus.getObjectByName('Lenkung_VR').rotation.y = g(lenk > 0); bus.getObjectByName('Lenkung_VL').rotation.y = g(lenk < 0); bus.getObjectByName('Lenkrad').rotation.y = -lenk * 810 * GRAD; zeichne(true); }

// ---------------------------------------------------------------- Kamera: außen um den Bus drehen, innen umschauen
const SICHT = {                                                        // Fahrzeugmaße: x rechts, y vorn, z oben
  vorn: { ziel: [.1, 1.0, 1.30], w: -40, hoch: -27, h: 8, d: 14.5 }, hinten: { ziel: [.1, -1.0, 1.30], w: -140, hoch: -152, h: 10, d: 14.5 }, links: { ziel: [0, 0, 1.30], w: 66, hoch: 40, h: 6, d: 15.5 }, oben: { ziel: [0, 0, 1.6], w: -32, hoch: -22, h: 46, d: 16 },
  fahrer: { ort: [-.735, 4.50, 1.84], w: -4, h: -13, f: 74 }, einstieg: { ort: [1.02, 4.66, 1.98], w: 92, h: -22, f: 78 }, raum: { ort: [.02, 3.72, 2.02], w: 180, h: -10, f: 74 }, steh: { ort: [.42, 1.02, 1.98], w: 143, h: -20, f: 74 }, bank: { ort: [0, -4.98, 2.22], w: 0, h: -11, f: 72 } };
const weiteste = q => q.d * klemm(1.42 / kamera.aspect, .90, 1.40);                                                                        // hochkant weiter weg
let drinnen = false, sicht = 'vorn'; const K = { w: 0, h: 0, d: 15, ziel: V(0, 1.2, 0), f: 38 }, G = { w: 0, h: 0, d: 15, ziel: V(0, 1.2, 0), f: 38 }, ort = V(0, 0, 0);
function ansicht(k, sofort = false) {
  const q = SICHT[k], a = kamera.aspect; sicht = k; const war = drinnen; drinnen = !!q.ort; G.w = q.w * GRAD; G.h = q.h * GRAD; if (drinnen) { ort.set(q.ort[0], q.ort[2], -q.ort[1]); G.f = klemm(q.f * (a < 1 ? 1.08 : 1), 40, 90); } else { G.ziel.set(q.ziel[0], q.ziel[2], -q.ziel[1]); G.f = 38; G.d = weiteste(q); if (a < 1) G.w = (q.hoch ?? q.w) * GRAD; }
  if (sofort || drinnen || war || ruhig) Object.assign(K, { w: G.w, h: G.h, d: G.d, f: G.f, ziel: G.ziel.clone() }); else { let d = G.w - K.w; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; K.w = G.w - d; } for (const b of document.querySelectorAll('[id^=k-]')) { const an = b.id === 'k-' + k; b.classList.toggle('an', an); b.setAttribute('aria-pressed', an); } schalte(); zeichne(true);
}
const M4 = new T.Matrix4(), EU = new T.Euler(0, 0, 0, 'YXZ'), QU = new T.Quaternion();
function stelleKamera(dt) {
  const e = 1 - Math.exp(-dt * 9); let weg = 0; for (const k of ['w', 'h', 'd', 'f']) { const d = G[k] - K[k]; weg += Math.abs(d); K[k] += d * e; } weg += K.ziel.distanceTo(G.ziel); K.ziel.lerp(G.ziel, e); if (weg > 1e-4) zeichne();
  if (drinnen) { aufbau.updateWorldMatrix(true, false); kamera.position.copy(ort).applyMatrix4(aufbau.matrixWorld); QU.setFromRotationMatrix(M4.extractRotation(aufbau.matrixWorld)); kamera.quaternion.setFromEuler(EU.set(K.h, K.w, 0)).premultiply(QU); }
  else { const c = Math.cos(K.h); kamera.position.set(K.ziel.x - Math.sin(K.w) * c * K.d, Math.max(.35, K.ziel.y + Math.sin(K.h) * K.d), K.ziel.z - Math.cos(K.w) * c * K.d); kamera.lookAt(K.ziel); }
  if (strasse.links(kamera.position.x > -10.6)) zeichne();
  if (kamera.fov !== K.f) { kamera.fov = K.f; kamera.updateProjectionMatrix(); }
}
const finger = new Map(); let abstand = 0, mitte = null, weit = 0, unten = 0;
leinwand.addEventListener('pointerdown', e => { leinwand.setPointerCapture(e.pointerId); finger.set(e.pointerId, [e.clientX, e.clientY]); if (finger.size === 1) { weit = 0; unten = performance.now(); } abstand = 0; });
leinwand.addEventListener('pointermove', e => {
  const a = finger.get(e.pointerId); if (!a) return; const b = [e.clientX, e.clientY], dx = b[0] - a[0], dy = b[1] - a[1]; finger.set(e.pointerId, b); weit += Math.hypot(dx, dy);
  if (finger.size === 1) { if (e.shiftKey && !drinnen) schiebe(dx, dy); else { const k = drinnen ? kamera.fov * GRAD / frei()[2] * 1.05 : .0062; G.w += drinnen ? dx * k : -dx * k; G.h = klemm(G.h + dy * k, drinnen ? -1.35 : -.02, drinnen ? 1.2 : 1.45); } }
  else { const [p, q] = [...finger.values()], d = Math.hypot(p[0] - q[0], p[1] - q[1]), m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; if (abstand) { zoome(abstand / d); if (!drinnen) schiebe(m[0] - mitte[0], m[1] - mitte[1]); } abstand = d; mitte = m; } zeichne();
});
const los = e => { if (!finger.delete(e.pointerId)) return; abstand = 0; if (e.type === 'pointerup' && !finger.size && weit < 9 && performance.now() - unten < 500) tippe(e.clientX, e.clientY); }; leinwand.addEventListener('pointerup', los); leinwand.addEventListener('pointercancel', los);
leinwand.addEventListener('wheel', e => { e.preventDefault(); zoome(Math.exp(e.deltaY * .0011)); }, { passive: false });
function zoome(f) { if (drinnen) G.f = klemm(G.f * f, 22, 95); else G.d = klemm(G.d * f, 2.2, 46); zeichne(); }
function schiebe(dx, dy) { const k = G.d * Math.tan(kamera.fov * GRAD / 2) * 2 / frei()[2], links = V(Math.cos(K.w), 0, -Math.sin(K.w)); G.ziel.addScaledVector(links, dx * k); G.ziel.y = klemm(G.ziel.y + dy * k, .3, 3.2); G.ziel.x = klemm(G.ziel.x, -4, 4); G.ziel.z = klemm(G.ziel.z, -8, 8); }
addEventListener('keydown', e => { if (/INPUT|BUTTON/.test(document.activeElement?.tagName) && e.key !== 'Escape') return; const p = { ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, .08], ArrowDown: [0, -.08] }[e.key]; if (p) { G.w += drinnen ? -p[0] : p[0]; G.h = klemm(G.h + p[1], drinnen ? -1.35 : -.02, 1.45); zeichne(); } else if (e.key === '+') zoome(.88); else if (e.key === '-') zoome(1.14); });

// ---------------------------------------------------------------- Antippen im Bild
const strahl = new T.Raycaster(), maus = new T.Vector2();
function tippe(x, y) {
  if (!bus) return; const [o, b, h] = frei(); if (y < o || y > o + h || x > b) return; maus.set(x / b * 2 - 1, 1 - (y - o) / h * 2); strahl.setFromCamera(maus, kamera); tonStart(); const t = strahl.intersectObject(aufbau, true).find(q => q.object.visible && !(q.object.material.transparent && !/^Tuer/.test(teil(q.object)?.name || ''))); if (!t) return; const k = teil(t.object)?.name || '', m = t.object.material.name;
  if (/^Licht_(Haltewunsch|Taste)|^taster/.test(m)) TAT.wunsch(); else if (/^Tuer_?1|^Tuerrahmen_1/.test(k)) tuer(1); else if (/^Tuer_?2|^Tuerrahmen_2/.test(k)) tuer(2); else if (/^Rampe/.test(k)) TAT.rampe(); else if (/^Wischer/.test(k)) TAT.wisch(); else if (/^Lenkrad/.test(k)) TAT.hupe(); else if (/^Licht_(Abblend|Fern)/.test(m)) TAT.fern(); else if (/^Licht_Blinker/.test(m)) TAT.warn(); else if (/^Ziel/.test(k)) setzeZiel(zeile + 1); knoepfe();
}

// ---------------------------------------------------------------- Knöpfe, Reiter, Meldungen, Ton
const EINFACH = ['tuer1', 'tuer2', 'knie', 'rampe', 'wunsch', 'wisch', 'hupe', 'nacht', 'abblend', 'fern', 'nebel', 'blinkl', 'blinkr', 'warn', 'innen', 'fahrer', 'anzeige', 'ton', 'fahrt'];
function knoepfe() { for (const k of EINFACH) if (k !== 'hupe' && k !== 'fahrt') { const b = el('b-' + k); b.classList.toggle('an', !!zustand[k]); b.setAttribute('aria-pressed', !!zustand[k]); } el('b-fahrt').textContent = zustand.fahrt ? 'Anhalten' : halt !== null ? 'Weiterfahren' : 'Losfahren'; }
for (const k of EINFACH) el('b-' + k).onclick = () => { if (!bus) return; tonStart(); TAT[k](); knoepfe(); zeichne(); };
for (const b of document.querySelectorAll('[id^=k-]')) b.onclick = () => { if (bus) { tonStart(); ansicht(b.id.slice(2)); } };
el('lenk').oninput = () => { lenkSoll = klemm(el('lenk').value / 100, -1, 1); zeichne(); }; el('regler').oninput = () => { el('soll').textContent = el('regler').value + ' km/h'; };
const REITER = ['ansicht', 'bus', 'licht', 'fahrt']; function reiter(k) { for (const r of REITER) { el('f-' + r).hidden = r !== k; el('r-' + r).setAttribute('aria-selected', r === k); el('r-' + r).tabIndex = r === k ? 0 : -1; } groesse(); }
REITER.forEach((r, i) => { el('r-' + r).onclick = () => reiter(r); el('r-' + r).onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const q = REITER[(i + d + 4) % 4]; reiter(q); el('r-' + q).focus(); } }; });
let meldezeit = 0; function melde(t) { el('status').textContent = t; clearTimeout(meldezeit); meldezeit = setTimeout(() => { el('status').textContent = ''; }, 2600); }
function tonStart() { if (!klang) { try { klang = new Busklang(); } catch { return; } klang.laut(zustand.ton ? .85 : 0); } klang.start(); } const ton = k => { if (klang && zustand.ton) klang.spiele(k); };
document.addEventListener('visibilitychange', () => { if (klang) document.hidden ? klang.c.suspend() : klang.c.resume(); });

// ---------------------------------------------------------------- Größe und Schleife: gezeichnet wird nur, wenn sich etwas ändert
const QUER = matchMedia('(max-height: 460px) and (orientation: landscape)');
function frei() { const k = document.querySelector('header').offsetHeight, d = el('dock'); return QUER.matches ? [0, innerWidth - d.offsetWidth, innerHeight] : [k, innerWidth, Math.max(120, innerHeight - k - d.offsetHeight)]; }
function groesse() { const W = document.documentElement.style; W.setProperty('--kopf', document.querySelector('header').offsetHeight + 'px'); W.setProperty('--dock', el('dock').offsetHeight + 'px'); const [o, b, h] = frei(); R.setSize(b, h); leinwand.style.top = o + 'px'; kamera.aspect = b / h; kamera.updateProjectionMatrix(); zeichne(); }
addEventListener('resize', () => { groesse(); if (bus && !drinnen) G.d = weiteste(SICHT[sicht]); });
let alt = performance.now(), wischt = 0;
function schleife(t) {
  requestAnimationFrame(schleife); const dt = Math.min(.05, Math.max(0, (t - alt) / 1000)); alt = t; if (bus) schritt(dt); if (!neu) return; neu = false; if (schatten) { R.shadowMap.needsUpdate = true; schatten = false; } if (bus) scheinen(); R.render(szene, kamera);
}
function schritt(dt) {
  let laeuft = false; for (const k in spielt) if (spielt[k].isRunning()) laeuft = true;
  if (laeuft) { mixer.update(dt); zeichne(true); } if (zustand.wisch || wischt > 0) wische(dt); fahre(dt); lenke(dt); if (warnung > 0) { warnung -= dt; if (warnung <= 0) schalte(); }
  if (zustand.blinkl || zustand.blinkr || zustand.warn || warnung > 0) { takt += dt; if (takt > .36) { takt = 0; blinkAn = !blinkAn; if (zustand.blinkl || zustand.blinkr || zustand.warn) ton(blinkAn ? 'tick' : 'tack'); schalte(); } } if (!laeuft && !zustand.knie) aufbau.rotation.x = aufbau.userData.nick || 0;
  stelleKamera(dt); if (klang) { const d = kamera.position.distanceTo(heckort); klang.schritt({ an: motor, n, last, v, brems, drinnen, naehe: klemm(9 / Math.max(6, kamera.position.length()), .12, 1), heck: klemm(5.5 / Math.max(2, d), 0, 1) }); }
}
const heckort = V(0, .9, 5.2);
function wische(dt) { const a = spielt.Wischer ||= mixer.clipAction(clips.Wischer); if (!wischt) { a.reset(); a.setLoop(T.LoopRepeat); a.play(); a.paused = true; ton('wisch'); } const z = wischt + dt; if (z >= clips.Wischer.duration) { wischt = 0; a.time = 0; mixer.update(0); if (!zustand.wisch) { a.stop(); zeichne(); return; } wischt = 1e-6; ton('wisch'); } else wischt = z; a.time = wischt; mixer.update(0); zeichne(); }
window.__bus = { lauf(s) { for (let i = 0; i < s * 30; i++) schritt(1 / 30); zeichne(true); }, T, R, szene, kamera, zustand, K, G, SICHT, TAT, ansicht, reiter, setzeZiel, schalte, tageszeit, zeichne, strasse, get bus() { return bus; }, get v() { return v; }, get s() { return s; }, get halt() { return halt; }, clips, spielt, stoffe, knoepfe, tippe, frei, get klang() { return klang; } };
groesse(); requestAnimationFrame(schleife); lade().then(richteEin).catch(e => { console.error(e); el('ladetext').textContent = 'Der Bus konnte nicht geladen werden. Lade die Seite bitte neu.'; el('balken').hidden = true; });
