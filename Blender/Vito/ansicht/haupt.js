// Probefahrt mit dem Vito: verbindet das Fahrzeugpaket (modell.js, spiel.js), die Landschaft (welt.js), die Fahrgäste (leute.js), den Klang (ton.js) und die Bedienung der Seite.
import * as T from 'three';
import { lade } from './lader.js';
import { Wagen, textbreite, tonwerte } from './modell.js';
import { Spiel, blockliste } from './spiel.js';
import { Welt, stufe, zufall } from './welt.js';
import { Fahrgaeste } from './leute.js';
import { Klang } from './ton.js';

const el = id => document.getElementById(id), klemm = (x, a, b) => Math.max(a, Math.min(b, x)), weich = (dt, t) => 1 - Math.exp(-dt / t), rad = Math.PI / 180, winkel = a => Math.atan2(Math.sin(a), Math.cos(a));
const RUHIG = matchMedia('(prefers-reduced-motion: reduce)').matches, GROB = matchMedia('(pointer: coarse)').matches;
const HALTE = ['Probstzella Bf', 'Probstzella Markt', 'Marktgölitz Kirche', 'Gabe Gottes', 'Unterloquitz Schule', 'Schaderthal Ort', 'Lichtentanne Dorf'];
const LACKE = [['OVR modern', 'anstriche/ovr_modern.dds', 'linear-gradient(115deg,#f2f5f7 0 38%,#a9c93f 38% 50%,#2f8a3c 50% 62%,#2f77c4 62% 74%,#1c2f72 74%)'], ['OVR Rennsteig-Linie', '', 'linear-gradient(180deg,#f3efe0 0 42%,#4aa437 42% 56%,#f3efe0 56% 64%,#1f4fa0 64%)'], ['OVR ältere Lackierung', 'anstriche/ovr_alt.dds', 'linear-gradient(180deg,#f1ead2 0 55%,#2d8a45 55%)'], ['Arktikweiß', 'anstriche/weiss.dds', '#f2f3f2'], ['Obsidianschwarz', 'anstriche/schwarz.dds', '#15171a'], ['Hightechsilber', 'anstriche/silber.dds', '#b4b8bb'], ['Selenitgrau', 'anstriche/grau.dds', '#5d6266'], ['Jupiterrot', 'anstriche/rot.dds', '#b3131a'], ['Stahlblau', 'anstriche/blau.dds', '#3a5570']];
const MOTOREN = [['114', '136 PS'], ['116', '163 PS'], ['119', '190 PS'], ['124', '237 PS']];
const SICHTEN = [['aussen', 'Von außen'], ['fahrer', 'Fahrersitz', 0], ['tacho', 'Instrumente', 1], ['schirm', 'Bildschirm und Mittelkonsole', 2], ['dach', 'Dachbedieneinheit', 7], ['ftuer', 'Fahrertür und Lichtschalter', 8], ['tuer', 'Blick zur Schiebetür', 6], ['gast', 'Fahrgast, zweite Reihe', 'P2'], ['strasse', 'Vom Straßenrand']];
const NAMEN = { cp_start: 'Start-Stopp-Knopf', cp_schiebetuer: 'Schiebetür', cp_dach_schiebetuer: 'Schiebetür', cp_schiebetuer_griff: 'Türgriff Schiebetür', cp_heckklappe: 'Heckklappe', cp_heck: 'Heckscheibenheizung', cp_heckklappe_griff: 'Heckklappe', cp_tuer_heckklappe: 'Heckklappe', cp_tuer_fl: 'Fahrertür', cp_tuer_fr: 'Beifahrertür', cp_haube: 'Motorhaube', cp_handschuhfach: 'Handschuhfach', cp_blende_l: 'Sonnenblende', cp_blende_r: 'Sonnenblende', cp_armlehne: 'Armlehne', cp_fernlicht: 'Fernlicht', cp_lichthupe: 'Lichthupe', cp_blinker_l: 'Blinker links', cp_blinker_r: 'Blinker rechts', cp_licht: 'Lichtschalter', cp_nebel_h: 'Nebelschlussleuchte', cp_parkbremse: 'Feststellbremse', cp_eco: 'ECO Start-Stopp', cp_wischer: 'Scheibenwischer', cp_waschen: 'Scheibenwaschanlage', cp_hupe: 'Hupe', cp_warnblink: 'Warnblinker', cp_ac: 'Klimaanlage', cp_auto: 'Klima Automatik', cp_front: 'Scheibe frei', cp_umluft: 'Umluft', cp_luft: 'Luftverteilung', cp_luefter_plus: 'Gebläse stärker', cp_luefter_minus: 'Gebläse schwächer', cp_temp_l_plus: 'Temperatur links wärmer', cp_temp_l_minus: 'Temperatur links kälter', cp_temp_r_plus: 'Temperatur rechts wärmer', cp_temp_r_minus: 'Temperatur rechts kälter', cp_fenster_l_auf: 'Fenster links öffnen', cp_fenster_l_zu: 'Fenster links schließen', cp_fenster_r_auf: 'Fenster rechts öffnen', cp_fenster_r_zu: 'Fenster rechts schließen', cp_spiegel_l: 'Linker Spiegel gewählt', cp_spiegel_r: 'Rechter Spiegel gewählt', cp_spiegel_auf: 'Spiegel nach oben', cp_spiegel_ab: 'Spiegel nach unten', cp_spiegel_li: 'Spiegel nach links', cp_spiegel_re: 'Spiegel nach rechts', cp_spiegel_klappen: 'Spiegel anklappen', cp_verriegeln: 'Türen verriegeln', cp_dach_verriegeln: 'Türen verriegeln', cp_zv_auf: 'Entriegeln', cp_zv_zu: 'Verriegeln', cp_innenlicht: 'Innenlicht', cp_licht_innen: 'Innenlicht', cp_licht_fahrer: 'Leselicht Fahrer', cp_licht_beifahrer: 'Leselicht Beifahrer', cp_licht_tuer: 'Licht bei offener Tür', cp_gang_d: 'Wählhebel D', cp_gang_r: 'Wählhebel R', cp_gang_n: 'Wählhebel N', cp_gang_p: 'Parkstellung P', cp_gang_plus: 'Schaltpaddel +', cp_gang_minus: 'Schaltpaddel −', cp_tempo_ein: 'Tempomat', cp_tempo_res: 'Tempomat wieder aufnehmen', cp_tempo_set_plus: 'Tempomat schneller', cp_tempo_set_minus: 'Tempomat langsamer', cp_limiter: 'Limiter', cp_assist: 'Assistenzsysteme', cp_kamera: 'Rückfahrkamera', cp_karte: 'Karte', cp_radio: 'Radio', cp_linie: 'Linie und Fahrplan', cp_fahrzeug: 'Fahrzeug', cp_home: 'Startbild', cp_mb_home: 'Startbild', cp_mb_zurueck: 'Zurück', cp_ansage: 'Ansage', cp_stumm: 'Ton stumm', cp_vol_plus: 'Lauter', cp_vol_minus: 'Leiser', cp_lr_vol_plus: 'Lauter', cp_lr_vol_minus: 'Leiser', cp_lr_stumm: 'Stumm', cp_seite_links: 'Seite zurück', cp_seite_rechts: 'Seite weiter', cp_telefon: 'Telefon', cp_sitz_l: 'Sitzheizung', cp_sos: 'Notruf SOS', cp_halt_0l: 'Haltewunsch', cp_halt_0r: 'Haltewunsch', cp_halt_1l: 'Haltewunsch', cp_halt_1r: 'Haltewunsch', int_haltewunsch: 'Haltewunsch', door_aussenoeffner: 'Türöffner außen', veh_tank: 'Tankklappe' };
const ZEICHEN = { motor: '<path d="M12 3.6v8M7.1 6.7a7.5 7.5 0 1 0 9.8 0"/>', links: '<path class="voll" d="M10.6 4.8 3.4 12l7.2 7.2v-4.3h9.6V9.1h-9.6z"/>', rechts: '<path class="voll" d="M13.4 4.8 20.6 12l-7.2 7.2v-4.3H3.8V9.1h9.6z"/>', warn: '<path d="M12 3.8 21.2 19.6H2.8zM12 9.4l4.3 7.4H7.7z"/>', licht: '<path d="M13.2 5.6c4.9 0 7.4 2.9 7.4 6.4s-2.5 6.4-7.4 6.4c-1.2-4-1.2-8.8 0-12.8zM9.9 6.9 3.6 8.8M9.2 10.3l-6 1.9M9.2 13.7l-6 1.9M9.9 17.1l-6.3 1.9"/>', fern: '<path d="M13.2 5.6c4.9 0 7.4 2.9 7.4 6.4s-2.5 6.4-7.4 6.4c-1.2-4-1.2-8.8 0-12.8zM9.9 7.2H3.4M9.2 10.4H3M9.2 13.6H3M9.9 16.8H3.4"/>', hupe: '<path d="M3.8 9.8v4.4h3.4l8 4.5V5.3l-8 4.5zM18.2 9a4.3 4.3 0 0 1 0 6"/>', wischer: '<path d="M2.8 11.4a13.2 13.2 0 0 1 18.4 0l-2.7 3.1a9 9 0 0 0-13 0zM12 19.4 7.4 9.6"/><circle class="voll" cx="12" cy="19.2" r="1.5"/>', tuer: '<path d="M9 4.2h6.2L19.8 9v10.8H9zM9 10.8h10.8M6.6 15.4H1.9M4 13.2l-2.2 2.2L4 17.6"/>', heck: '<path d="M2.8 18.8h13.6v-6.1L13 7.6H2.8zM2.8 12.7h13.6M15.6 9.4l5.2-6.2M20.8 7V3.2H17"/>' };

const Z = { sicht: 'aussen', lack: LACKE[0][1], motor: '116', uhr: 13.95, regen: 0, ton: true, hilfe: 'spur', knoepfe: true, dran: false, zug: 0 };
let L, spiel, wagen, welt, leute, r, szene, kamera, klang = new Klang(), ph, st, zeit = 0, letzte = 0, bereit = false;
const plan = [], spaeter = (t, f) => plan.push([zeit + t, f]);
const ein = { gas: 0, brems: 0, lenk: 0, gasSoll: 0, bremsSoll: 0, lenkSoll: 0, zieht: false, haltBremse: 0, tasten: new Set() }, lage = { h: 0, nick: 0, wank: 0 }, blick = { gier: 0, nick: 0, zoom: 1, aGier: 2.5, aNick: .20, aWeit: 9.4 }, kopf = { x: 0, y: 0, z: 0 };
let ort = null, stand = 0, faehrt = null, nah = null, fertigSeit = 0;

// ------------------------------------------------------------ Laden
async function los() {
  const k = document.body.dataset, mb = +k.bytes / 1048576, zahl = v => v.toFixed(1).replace('.', ',');
  try {
    if (!document.createElement('canvas').getContext('webgl2')) throw new Error('Dieses Gerät zeigt hier keine 3D-Bilder (WebGL 2 fehlt).');
    L = await lade(k.paket, +k.bytes, p => { el('balken').style.transform = `scaleX(${p})`; el('ladetext').textContent = `Der Vito wird geladen: ${zahl(p * mb)} von ${zahl(mb)} MB`; }); el('ladetext').textContent = 'Der Vito wird zusammengebaut.'; await pause();
    r = new T.WebGLRenderer({ canvas: el('bild'), antialias: true, powerPreference: 'high-performance' }); tonwerte(r); r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.shadowMap.autoUpdate = false; r.info.autoReset = false;
    welt = new Welt(HALTE); st = welt.st; await pause(); neuesSpiel(Z.motor); wagen = new Wagen({ hol: L.hol, bild: L.bild, schriften: L.schriften, spiel }); wagen.g.rotation.order = 'YXZ'; await pause();
    szene = new T.Scene(); szene.add(welt.g, wagen.g); szene.fog = welt.nebel; for (const l of [welt.sonne, welt.himmelslicht, welt.scheinwerfer]) l.layers.enableAll(); kamera = new T.PerspectiveCamera(50, 1, .1, 3400); leute = new Fahrgaeste({ welt, wagen, spiel, text: L.texte['model/passengercabin.cfg'] }); regenbau(); spiegelbau();
    klang.lade(L); wagen.lackiere({ Lack: Z.lack }); stelleAuf(0); fahrplan(); wetter(); oberflaeche(); groesse(); for (let i = 0; i < 40; i++) schritt(1 / 30); bereit = true; umgebung(true); requestAnimationFrame(t => { letzte = t; bild(t); });
    el('laden').hidden = true; el('start').hidden = false; document.body.classList.add('bereit');
  } catch (e) { console.error(e); el('ladetext').textContent = 'Das hat nicht geklappt: ' + e.message + ' Lade die Seite bitte neu.'; el('laden').classList.add('fehler'); }
}
const pause = () => new Promise(f => setTimeout(f, 20));

function neuesSpiel(motor) {
  const alt = spiel; spiel = new Spiel(L.texte, `vito_${motor}cdi.bus`, { hof: 'ovr_rennsteig.hof', textbreite: (f, t) => textbreite(L.schriften.Vito_LED_16, t), scheine: [], klang: (n, d) => { if (bereit) klang.spiele(n, d); }, sys: { time: Z.uhr * 3600 } }); spiel.s.setze('Wischer_Stufe', 1);   // Wischerhebel steht auf Regensensor
  if (alt) { const a = alt.ph, n = spiel.ph; for (const k of ['x', 'y', 'kurs', 'v', 'weg']) n[k] = a[k]; spiel.sys.time = alt.sys.time; for (const k of ['preciptype', 'preciprate', 'weather_temperature']) spiel.sys[k] = alt.sys[k]; } ph = spiel.ph; Z.motor = motor;
}

// ------------------------------------------------------------ Aufstellen, Fahrplan, Wetter
function stelleAuf(nr) { const h = welt.halte[nr], p = st.punkt(h.s + .4, 2.02); Object.assign(ph, { x: p.x, y: p.y, kurs: p.kurs, v: 0, gier: 0, lenk: 0, ax: 0, ay: 0 }); ph.w.fill(0); stand = nr; lage.neu = true; ort = st.ort(ph.x, ph.y); }
function fahrplan() {
  const H = welt.halte; let t = Math.ceil(spiel.sys.time / 60) * 60 + 60; const halte = H.map((h, k) => { if (k) t += ((h.s - H[k - 1].s + st.L) % st.L) / 8.5 + 24; return { name: h.name, an: t, ab: t }; }); spiel.fahrplan = { linie: '735', ziel: 'Lichtentanne', halte, stand, abweichung: 0 }; spiel.s.setze('schedule_active', 1);
}
function wetter() {
  const tag = welt.wetter(Z.uhr, Z.regen), u = wagen.u, s = spiel.s; Z.tag = tag; spiel.sys.time = Z.uhr * 3600 + (spiel.sys.time % 60); spiel.sys.preciptype = Z.regen ? 1 : 0; spiel.sys.preciprate = Z.regen * .7; s.setze('PrecipType', Z.regen ? 1 : 0); s.setze('PrecipRate', Z.regen * .7); s.setze('Envir_Brightness', klemm(tag * (1 - .45 * Z.regen), .02, 1)); s.setze('StreetCond', Z.regen ? 1 : 0); spiel.sys.weather_temperature = 5 + 12 * tag - 3 * Z.regen; ph.reib = Z.regen ? .60 : .80;
  const h = tag * (1 - .38 * Z.regen), a = welt.sonne.color; u.innen.value.setRGB(.018 + h * (.80 + .20 * a.r), .021 + h * (.80 + .20 * a.g), .032 + h * (.86 + .14 * a.b)); u.envStark.value = .4 + .6 * stufe(0, .4, tag); r.toneMappingExposure = 1 + .55 * (1 - stufe(0, .5, tag)); el('uhrzeit').textContent = uhrtext(Z.uhr); schattenNeu = 3; if (bereit) umgebung(true);
}
const uhrtext = u => { const m = Math.round(u * 60) % 1440; return `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')} Uhr`; };

// ------------------------------------------------------------ Spiegelungen, Außenspiegel, Regen
let wuerfel, wkam, wseite = 0, wort = null, schattenNeu = 3;
function umgebung(ganz) {      // Umgebung des Wagens als Würfelbild; während der Fahrt je Bild höchstens eine Seite
  if (!wuerfel) { wuerfel = new T.WebGLCubeRenderTarget(GROB ? 128 : 256, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); wkam = new T.CubeCamera(.5, 3200, wuerfel); wagen.u.env.value = wuerfel.texture; szene.add(wkam); }
  const p = wagen.g.position; if (ganz) { wkam.position.set(p.x, p.y + 1.2, p.z); wkam.updateMatrixWorld(); wkam.update(r, szene); wseite = 0; wort = [p.x, p.z]; return; }
  if (wseite === 0) { if (Math.hypot(p.x - wort[0], p.z - wort[1]) < 9) return; wort = [p.x, p.z]; wkam.position.set(p.x, p.y + 1.2, p.z); wkam.updateMatrixWorld(); }
  wuerfel.texture.generateMipmaps = wseite === 5; r.setRenderTarget(wuerfel, wseite); r.render(szene, wkam.children[wseite]); r.setRenderTarget(null); wseite = (wseite + 1) % 6;
}
const spiegel = [], glaeser = []; let spnr = 0;
function spiegelbau() { spiel.bus.spiegel.forEach(([x, y, z, , fov, pan, tilt], i) => { const k = new T.PerspectiveCamera(fov, 1, .06, 1200); k.position.set(x, z, -y); k.rotation.order = 'YXZ'; k.rotation.set(tilt * rad, -pan * rad, 0); k.layers.set(0); k.layers.enable(1); wagen.g.add(k); spiegel.push(k); }); const t = new Set(wagen.spiegel.filter(Boolean).map(z => z.texture)); for (const e of wagen.netze) if ([].concat(e.m.material).some(m => t.has(m.map))) glaeser.push(e.m); }
function spiegeln() { if (Z.sicht === 'dach') return; const l = innenSicht() ? [0, 1, 2] : [0, 1]; if (spiel.v('MB_Seite') === 6) l.unshift(3); const i = l[spnr++ % l.length], z = wagen.spiegel[i]; if (!z) return; const sicht = glaeser.map(m => m.visible); for (const m of glaeser) m.visible = false; r.setRenderTarget(z); r.clear(); r.render(szene, spiegel[i]); r.setRenderTarget(null); glaeser.forEach((m, k) => { m.visible = sicht[k]; }); }
let regen;
function regenbau() {
  const n = 2600, z = zufall(3), P = new Float32Array(n * 6), E = new Float32Array(n * 2); for (let i = 0; i < n; i++) { const a = [z() * 24, z() * 13, z() * 24]; P.set([...a, ...a], i * 6); E.set([0, 1], i * 2); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setAttribute('ende', new T.BufferAttribute(E, 1));
  regen = new T.LineSegments(g, new T.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: 0 }, auge: { value: new T.Vector3() }, fahrt: { value: new T.Vector3() }, wagen: { value: new T.Matrix4() }, farbe: { value: new T.Color(1, 1, 1) } },
    vertexShader: `attribute float ende; uniform float t; uniform vec3 auge, fahrt; uniform mat4 wagen; varying float a; void main() { vec3 b = vec3(24., 13., 24.), f = vec3(.6, -9.5, .3); vec3 p = mod(position + f * t - auge, b) - b * vec3(.5, .42, .5) + auge; p -= (f - fahrt) * .030 * ende; vec3 w = (wagen * vec4(p, 1.)).xyz; float innen = step(abs(w.x), 1.02) * step(abs(w.z + .1), 2.75) * step(w.y, 2.0); a = (1. - ende * .8) * smoothstep(11., 5., distance(p, auge)) * smoothstep(.4, 1.5, distance(p, auge)); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); if (innen > .5) gl_Position = vec4(2., 2., 2., 1.); }`,
    fragmentShader: 'varying float a; uniform vec3 farbe; void main() { gl_FragColor = vec4(farbe, a * .42);\n#include <colorspace_fragment>\n}' })); regen.frustumCulled = false; regen.renderOrder = 9000; regen.visible = false; szene.add(regen);
}

// ------------------------------------------------------------ Fahren
const innenSicht = () => !['aussen', 'strasse'].includes(Z.sicht), motorAn = () => spiel.v('Motor_an') > .5;
function starte() { if (motorAn()) { if (Math.abs(ph.v) < .8) spiel.tippe('cp_start'); else melde('Erst anhalten, dann den Motor abstellen.'); return; } ein.haltBremse = Math.max(ein.haltBremse, 2.4); spaeter(.12, () => spiel.tippe('cp_start')); }
function gang(g) { if (g !== 'p' && !motorAn()) { melde('Starte zuerst den Motor.'); return; } if (Math.abs(ph.v) > 2 && g !== 'n' && !(g === 'd' && ph.v > 0)) { melde('Dafür muss der Wagen stehen.'); return; } if (Math.abs(ph.v) < 2 && g !== 'n') ein.haltBremse = Math.max(ein.haltBremse, g === 'p' ? .5 : .9); spaeter(.12, () => spiel.tippe('cp_gang_' + g)); }
const vmaxLenk = () => { const v = Math.abs(ph.v); return Math.min(1, Math.atan(ph.lx * 5.2 / Math.max(v * v, 1)) / Math.atan(ph.b.wende * ph.lx)); };
// Spurhilfe: auf einen Punkt der eigenen Fahrspur zielen (um die Hinterachse)
function spur(quer) {
  const s = Math.sin(ph.kurs), c = Math.cos(ph.kurs), hx = ph.x - s * ph.c, hy = ph.y - c * ph.c, o = st.ort(hx, hy); if (!o) return 0; const q = st.punkt(o.s), r_ = s * q.tx + c * q.ty >= 0 ? 1 : -1, w = 4.2 + Math.abs(ph.v) * .62, z = st.punkt(o.s + r_ * w, r_ * quer), dx = z.x - hx, dy = z.y - hy, a = winkel(Math.atan2(dx, dy) - ph.kurs); return klemm(Math.atan(2 * ph.lx * Math.sin(klemm(a, -1.4, 1.4)) / Math.hypot(dx, dy)) / Math.atan(ph.b.wende * ph.lx), -1, 1);
}
let profil = null;
function tempoprofil() { const n = st.n, d = st.schritt, V = new Float32Array(n); for (let i = 0; i < n; i++) { const a = (i + n - 5) % n, b = (i + 5) % n, k = Math.abs(winkel(Math.atan2(st.tx[b], st.ty[b]) - Math.atan2(st.tx[a], st.ty[a]))) / (10 * d); V[i] = Math.min(welt.imOrt(i * d) ? 13.6 : 20.5, Math.sqrt(2.1 / Math.max(k, 1e-4))); } for (let q = 0; q < 2; q++) for (let i = n - 1; i >= 0; i--) V[i] = Math.min(V[i], Math.sqrt(V[(i + 1) % n] ** 2 + 2 * 1.0 * d)); return V; }
const rest = k => { const L_ = st.L; return ((welt.halte[k].s + .4 - ort.s + 20) % L_ + L_) % L_ - 20; };

// Autopilot: fährt die Linie, hält an jeder Haltestelle, öffnet und schließt die Tür
function autopilot(dt) {
  profil ||= tempoprofil(); const v = ph.v, d = rest(stand), A = faehrt ||= { art: 'an', t: 0, i: 0 }; A.t += dt; ein.lenkSoll = 0; const steht = Math.abs(v) < .06, zu = spiel.v('Schiebetuer_Weg') < .001, D = spiel.v('Wahl') === 3;
  if (A.art === 'an') { ein.bremsSoll = .45; ein.gasSoll = 0; if (!motorAn()) { if (A.t > 1.2) { spiel.tippe('cp_start'); A.t = -1.6; } return; } Object.assign(A, { art: steht && Math.abs(d) < 4 ? 'halt' : 'fahrt', t: 0 }); }
  if (A.art === 'halt') { ein.gasSoll = 0; ein.bremsSoll = .35; if (zu && !A.offen && A.t > .7) { if (spiel.v('Schiebe_Soll') < .5) spiel.tippe('cp_schiebetuer'); A.offen = true; } const h = welt.halte[stand]; if (A.offen && spiel.v('Schiebetuer_Weg') > .98 && leute.fertig(h)) A.leer = (A.leer || 0) + dt; if ((A.leer || 0) > 1.4 && spiel.v('Schiebe_Soll') > .5) spiel.tippe('cp_schiebetuer'); if ((A.leer || 0) > 1.4 && zu) { Object.assign(A, { art: 'weg', t: 0, offen: false, leer: 0 }); spiel.tippe('cp_blinker_l'); } return; }
  if (A.art === 'weg') { ein.gasSoll = 0; ein.bremsSoll = .35; if (!D && A.t > .5 && A.t < .5 + dt * 1.5) spiel.tippe('cp_gang_d'); if (D && A.t > 1.6) Object.assign(A, { art: 'fahrt', t: 0, von: stand, aus: false }); if (A.t > 3) A.t = 0; return; }
  if (!D && steht) { Object.assign(A, { art: 'weg', t: .4 }); return; }
  const weg = A.von === stand; if (A.t > 2.4 && spiel.v('Blinker') === -1 && !A.aus) { spiel.tippe('cp_blinker_l'); A.aus = true; } if (!weg && d < 55 && d > 20 && A.blink !== stand) { A.blink = stand; if (spiel.v('Blinker') !== 1) spiel.tippe('cp_blinker_r'); }
  const i = Math.floor(ort.s / st.schritt) % st.n, ziel = d > -3 && !weg ? Math.min(Math.sqrt(2 * 1.05 * Math.max(d - .15, 0)), Math.max(d, 0) * .95 + .12) : 99, soll = Math.min(profil[i], ziel), e = soll - v; A.i = klemm(A.i + e * dt * .16, -1.5, .6); const a = e * .55 + A.i; ein.gasSoll = a > 0 ? klemm(a * .62 + .03, 0, .72) : 0; ein.bremsSoll = a < -.06 ? klemm(-a * .26, 0, .75) : 0; if (e < -1.5) ein.gasSoll = 0; if (!weg && d < .7 && d > -3 && v < 1.2) { ein.gasSoll = 0; ein.bremsSoll = klemm(.22 + Math.max(0, -ph.steig) * 4.5, .22, .7); }
  if (!weg && steht && Math.abs(d) < 3 && A.t > 1) { if (spiel.v('Blinker') === 1) spiel.tippe('cp_blinker_r'); Object.assign(A, { art: 'halt', t: 0, offen: false, leer: 0, i: 0 }); }
}

function eingabe(dt) {
  const k = ein.tasten, links = k.has('ArrowLeft') || k.has('KeyA'), rechts = k.has('ArrowRight') || k.has('KeyD'), g = k.has('ArrowUp') || k.has('KeyW'), b = k.has('ArrowDown') || k.has('KeyS') || k.has('Space'), hand = ein.gasFinger || ein.bremsFinger || g || b || ein.zieht || links || rechts;
  if (Z.hilfe === 'auto' && Z.dran) { if (hand) { setzeHilfe('spur'); melde('Du fährst jetzt selbst. Die Spurhilfe lenkt mit.'); } else autopilot(dt); }
  if (Z.hilfe !== 'auto') { ein.gasSoll = ein.gasFinger || (g ? .85 : 0); ein.bremsSoll = ein.bremsFinger || (b ? .6 : 0); if (!ein.zieht) ein.lenkSoll = links ? -1 : rechts ? 1 : 0; }
  ein.gas += klemm(ein.gasSoll - ein.gas, -dt * 5, dt * 2.6); ein.brems += klemm(ein.bremsSoll - ein.brems, -dt * 5, dt * 3.2); ein.haltBremse = Math.max(0, ein.haltBremse - dt);
  if (!ein.zieht) ein.lenk += klemm(ein.lenkSoll - ein.lenk, -dt * 2.6, dt * 2.6); else ein.lenk += (ein.lenkSoll - ein.lenk) * weich(dt, .05);
  const max = vmaxLenk(), rueck = ph.v < -.05 || spiel.v('Wahl') === 1; let lenk = ein.lenk * max; if (Z.hilfe !== 'aus' && !rueck && ort) { const d = rest(stand), am = d < 26 && d > -9 ? stufe(26, 9, d) * (1 - stufe(-3, -9, -d + 0 > 0 ? -d : 0)) : 0; const q = 1.62 + .42 * am; lenk = klemm(spur(q) * (1 - Math.abs(ein.lenk)) + lenk, -1, 1); }
  spiel.lenkung += klemm(lenk - spiel.lenkung, -dt * 3.2, dt * 3.2); spiel.gas = ein.brems > .02 ? 0 : ein.gas; spiel.brems = Math.max(ein.brems, ein.haltBremse > 0 ? .55 : 0);
  if (ein.gasFinger && motorAn() && Math.abs(ph.v) < .2 && spiel.v('Wahl') === 0 && zeit > (ein.hinweis || 0)) { ein.hinweis = zeit + 5; melde('Wähle zuerst D, dann rollt der Vito los.'); } if (ein.gasFinger && !motorAn() && zeit > (ein.hinweis || 0)) { ein.hinweis = zeit + 5; melde('Der Motor ist aus. Tippe auf Motor.'); }
}
function untergrund(dt) {
  const s = Math.sin(ph.kurs), c = Math.cos(ph.kurs), P = (u, v) => welt.boden(ph.x + u * c + v * s, ph.y - u * s + v * c), vl = P(-.82, ph.a), vr = P(.82, ph.a), hl = P(-.82, -ph.c), hr = P(.82, -ph.c), h = (vl + vr + hl + hr) / 4, n = Math.atan((vl + vr - hl - hr) / 2 / ph.lx), w = Math.atan((vl + hl - vr - hr) / 2 / 1.64), f = lage.neu ? 1 : weich(dt, .07); lage.neu = false; lage.h += (h - lage.h) * f; lage.nick += (n - lage.nick) * f; lage.wank += (w - lage.wank) * f; ph.steig = Math.tan(lage.nick);
}
function schranke(dt) {
  const o = ort = st.ort(ph.x, ph.y); if (!o) { zurueck(); return; } const inOrt = welt.imOrt(o.s), amHalt = welt.halte.some(h => { const w = ((o.s - h.s + st.L * 1.5) % st.L) - st.L / 2; return w > -11 && w < 9; }), re = amHalt ? 3.1 : inOrt ? 4.5 : 7, li = inOrt ? 4.5 : 7, z = o.quer > re ? o.quer - re : o.quer < -li ? o.quer + li : 0; ph.b.rollwiderstand = Math.abs(o.quer) > 4 && !inOrt ? 1500 : 260;
  if (z) { const p = st.punkt(o.s); ph.x -= p.ty * z; ph.y += p.tx * z; ph.v *= Math.exp(-dt * 2.2); ort = st.ort(ph.x, ph.y); }
}
function zurueck() { const s = ort ? ort.s : welt.halte[stand].s; const p = st.punkt(s, 1.6); Object.assign(ph, { x: p.x, y: p.y, kurs: p.kurs, v: 0, gier: 0, lenk: 0 }); ph.w.fill(0); lage.neu = true; ort = st.ort(ph.x, ph.y); }

function linie(dt) {           // Haltestellen, Fahrplan, Haltewunsch, Fahrgäste
  const f = spiel.fahrplan, h = welt.halte[stand], d = rest(stand); nah = Math.abs(d) < 6.5 && Math.abs(ph.v) < .3 ? h : null; leute.schritt(dt, nah, spiel.v('PAX_Entry0_Open') > .5);
  if (d < -13) { const alt = h; stand = (stand + 1) % welt.halte.length; f.stand = stand; spaeter(2.6, () => ansage('Nächste Haltestelle: ' + welt.halte[stand].name.replace(' Bf', ' Bahnhof'))); if (stand === 0) { spiel.s.setze('schedule_active', 0); spaeter(1.6, fahrplan); } spaeter(20, () => { if (alt.leute.length < 1 && rest(alt.nr) > 90) leute.fuelle(alt, Math.floor(leute.r() * 3)); }); }
  f.abweichung = Math.max(-240, spiel.sys.time + Math.max(rest(stand), 0) / 10 - f.halte[stand].an); if (d < 260 && d > 40 && ph.v > 4 && h.wunsch !== zeitrunde() && leute.will(stand)) { h.wunsch = zeitrunde(); spiel.tippe('int_haltewunsch'); }
}
// Ansage mit der Stimme des Geräts (nur wenn es eine deutsche hat)
function ansage(t) { if (!Z.ton || !klang.ctx || !window.speechSynthesis) return; try { const S = speechSynthesis, st_ = S.getVoices().filter(v => /^de/i.test(v.lang)); if (!st_.length) return; const u = new SpeechSynthesisUtterance(t); u.voice = st_.find(v => v.default) || st_[0]; u.lang = 'de-DE'; u.rate = .94; u.volume = .9; S.cancel(); S.speak(u); } catch { /* ohne Stimme bleibt der Gong */ } }
const zeitrunde = () => Math.floor(spiel.fahrplan.halte[0].an);

function schritt(dt) {
  zeit += dt; for (let i = plan.length - 1; i >= 0; i--) if (plan[i][0] <= zeit) { const f = plan[i][1]; plan.splice(i, 1); f(); }
  eingabe(dt); untergrund(dt); spiel.bild(dt); schranke(dt); linie(dt); const l = ph.lage(); wagen.g.position.set(ph.x, lage.h + l.hub, -ph.y); wagen.g.rotation.set(lage.nick + l.nick, -ph.kurs, -lage.wank - l.wank); wagen.g.updateMatrixWorld();
}

// ------------------------------------------------------------ Kamera
const kq = new T.Quaternion(), ke = new T.Euler(0, 0, 0, 'YXZ'), kv = new T.Vector3(), ziel = new T.Vector3(); let aKurs = null, frei = { o: 0, u: 0, b: 1, h: 1 };
function kamerastand(dt) {
  const S = SICHTEN.find(s => s[0] === Z.sicht), g = wagen.g, seiten = frei.b / frei.f; let f = 50;
  if (innenSicht()) {
    const K = S[2] === 'P2' ? spiel.bus.mitfahrer[2] : spiel.bus.kameras[S[2]], [x, y, z, , fov, pan, tilt] = K; kopf.x += (-ph.ay * .006 - kopf.x) * weich(dt, .25); kopf.y += (-ph.ax * .008 - kopf.y) * weich(dt, .25); kv.set(x + klemm(kopf.x, -.05, .05), z, -(y + klemm(kopf.y, -.05, .05))); kamera.position.copy(g.localToWorld(kv)); ke.set(klemm((tilt + (S[0] === 'fahrer' ? seiten < 1 ? -4 : -5 : 0)) * rad + blick.nick, -1.45, 1.45), -pan * rad - blick.gier - (seiten < 1 && S[0] === 'fahrer' ? .10 : 0), 0); kamera.quaternion.copy(g.quaternion).multiply(kq.setFromEuler(ke)); f = seiten >= 1.2 ? fov : 2 * Math.atan(Math.tan(fov * rad / 2) * 1.34 / Math.max(seiten, .62)) / rad * (S[0] === 'fahrer' || S[0] === 'gast' ? 1 : .86); f = klemm(f, 30, 88); kamera.near = .04;
  } else if (Z.sicht === 'aussen') {
    if (aKurs === null) aKurs = ph.kurs; aKurs += winkel(ph.kurs - aKurs) * weich(dt, .45); if (!Z.dran && !RUHIG && !finger.size) blick.aGier += dt * .055; const w = aKurs + Math.PI + blick.aGier, e = blick.aNick, d = blick.aWeit * (seiten < 1 ? 1.12 : 1); ziel.set(g.position.x, g.position.y + .98, g.position.z); kv.set(ziel.x + Math.sin(w) * Math.cos(e) * d, ziel.y + Math.sin(e) * d, ziel.z - Math.cos(w) * Math.cos(e) * d); kv.y = Math.max(kv.y, welt.boden(kv.x, -kv.z) + .35); kamera.position.copy(kv); kamera.up.set(0, 1, 0); kamera.lookAt(ziel); f = seiten < 1 ? 44 : 36; kamera.near = .25;
  } else { const s = Math.round(ort.s / 90) * 90 + 34, p = st.punkt(s, -5.4); kv.set(p.x, welt.boden(p.x, p.y) + 1.65, -p.y); kamera.position.copy(kv); ziel.set(g.position.x, g.position.y + .9, g.position.z); kamera.lookAt(ziel); f = klemm(300 / Math.max(kv.distanceTo(ziel), 6), 9, 52); kamera.near = .25; }
  kamera.layers.set(0); kamera.layers.enable(innenSicht() ? 2 : 1); kamera.fov = klemm(2 * Math.atan(Math.tan(f * rad / 2) / blick.zoom) / rad, 3, 100); kamera.aspect = frei.b / frei.f; kamera.setViewOffset(frei.b, frei.f, 0, -frei.o, frei.b, frei.h); kamera.updateMatrixWorld();
}

// ------------------------------------------------------------ Bild für Bild
let takt = 0, dpr = 1, last = [], zahl = {};
function male(dt) {
  const s = welt.scheinwerfer, i = Math.round(spiel.v('Spot_Select')), q = wagen.M.spots[i]; wagen.stelle(dt, kamera); szene.updateMatrixWorld();
  if (q && Z.tag < .8) { s.intensity = (i ? 46 : 30) * (1 - Z.tag); s.distance = q.weite * 1.5; s.angle = q.aussen * rad * .62; s.position.copy(wagen.g.localToWorld(kv.set(q.ort[0], q.ort[2], -q.ort[1]))); s.target.position.copy(wagen.g.localToWorld(kv.set(q.ort[0] + q.ziel[0] * 30, q.ort[2] + q.ziel[2] * 30 * .6, -(q.ort[1] + q.ziel[1] * 30)))); s.target.updateMatrixWorld(); s.updateMatrixWorld(); } else s.intensity = 0;
  welt.mit(wagen.g.position, zeit); welt.sonne.target.updateMatrixWorld(); welt.sonne.updateMatrixWorld(); regen.visible = Z.regen > 0; if (regen.visible) { const u = regen.material.uniforms; u.t.value = zeit % 600; u.auge.value.copy(kamera.position); u.wagen.value.copy(wagen.g.matrixWorld).invert(); u.fahrt.value.set(Math.sin(ph.kurs) * ph.v, 0, -Math.cos(ph.kurs) * ph.v); u.farbe.value.setRGB(.55, .60, .66).multiplyScalar(.10 + .9 * Z.tag); }
  r.info.reset(); const gerade = takt % 2 === 0; if (schattenNeu > 0 || (Math.abs(ph.v) > .05 ? !gerade : takt % 4 === 1)) { r.shadowMap.needsUpdate = true; schattenNeu = Math.max(0, schattenNeu - 1); } if (gerade || schattenNeu > 0) spiegeln(); else if (takt % (Z.sparen ? 6 : 4) === 1) umgebung(false); r.render(szene, kamera); zahl = { rufe: r.info.render.calls, dreiecke: r.info.render.triangles };
}
function bild(jetzt) {
  requestAnimationFrame(bild); if (document.hidden) { letzte = jetzt; return; } const roh = (jetzt - letzte) / 1000, dt = klemm(roh, .001, .1); letzte = jetzt; takt++; if (Z.steht) return;
  schritt(dt); kamerastand(dt); male(dt); klang.schritt(dt, spiel, { innen: innenSicht(), kamera, wagen: wagen.g, sicht: Z.sicht }); if (takt % 6 === 0) anzeige(); last.push(roh); if (last.length >= 50) { const m = last.sort((a, b) => a - b)[25]; last = []; if (m > .027 && zeit > 3) { if (dpr > 1.05) { dpr = Math.max(1, dpr - .25); groesse(); } else if (!Z.sparen) Z.sparen = true; } }
}
function groesse() {
  const c = el('bild'), b = c.clientWidth, h = c.clientHeight, hoch = b < h, p = el('pult'), k = el('kopf'); r.setPixelRatio(dpr); r.setSize(b, h, false); const o = hoch ? k.getBoundingClientRect().bottom : 0, u = hoch ? (Z.dran ? p.getBoundingClientRect().top : el('start').hidden ? h : el('start').getBoundingClientRect().top) : h; frei = { b, h, o, f: Math.max(140, (u || h) - o) };
}

// ------------------------------------------------------------ Bedienfeld der Seite
let meldeZeit = 0;
function melde(t, dauer = 2600) { const m = el('meldung'); m.textContent = t; m.classList.add('da'); clearTimeout(meldeZeit); meldeZeit = setTimeout(() => m.classList.remove('da'), dauer); }
const KNOEPFE = [['motor', 'Motor', starte, () => motorAn() ? 'gruen' : ''], ['links', 'Blinker links', 'cp_blinker_l', () => spiel.v('Licht_Blink_L') && !spiel.v('Licht_Warn_An') ? 'gruen' : ''], ['warn', 'Warnblinker', 'cp_warnblink', () => spiel.v('Licht_Warn') ? 'rot' : ''], ['rechts', 'Blinker rechts', 'cp_blinker_r', () => spiel.v('Licht_Blink_R') && !spiel.v('Licht_Warn_An') ? 'gruen' : ''], ['licht', 'Licht', 'cp_licht', () => spiel.v('Licht_Abblend') ? 'gruen' : spiel.v('Licht_Schluss') ? 'gelb' : ''], ['fern', 'Fernlicht', () => { if (spiel.v('Licht_Abblend') < .5) melde('Fernlicht geht nur mit Abblendlicht.'); spiel.tippe('cp_fernlicht'); }, () => spiel.v('Licht_Fern') ? 'blau' : ''], ['hupe', 'Hupe', 'cp_hupe', () => spiel.v('Hupe') ? 'gelb' : '', true], ['wischer', 'Wischer', 'cp_wischer', () => spiel.v('Wischer_Stufe') ? 'gruen' : ''], ['tuer', 'Schiebetür', () => { if (Math.abs(ph.v) > 1) melde('Die Tür öffnet nur im Stand.'); spiel.tippe('cp_schiebetuer'); }, () => spiel.v('Schiebe_Soll') ? 'rot' : ''], ['heck', 'Heckklappe', () => { if (Math.abs(ph.v) > .5) melde('Die Heckklappe öffnet nur im Stand.'); spiel.tippe('cp_heckklappe'); }, () => spiel.v('Heck_Soll') ? 'rot' : '']];
const LICHTSTUFE = ['Licht aus', 'Licht automatisch', 'Standlicht', 'Abblendlicht'], WISCHSTUFE = ['Wischer aus', 'Wischer mit Regensensor', 'Wischer Intervall', 'Wischer an', 'Wischer schnell'];
function bau(tag, a = {}, ...k) { const e = document.createElement(tag); for (const n in a) if (n.startsWith('on')) e.addEventListener(n.slice(2), a[n]); else if (n === 'html') e.innerHTML = a[n]; else if (a[n] !== undefined) e.setAttribute(n, a[n]); e.append(...k); return e; }
const knopf = [];
function druck(e, an, aus) {   // Knopf, der auch gehalten werden kann (Finger, Maus und Tastatur)
  let id = null; e.addEventListener('pointerdown', v => { if (v.button) return; id = v.pointerId; e.setPointerCapture(id); e.classList.add('druck'); an(v); }); const l = () => { if (id === null) return; id = null; e.classList.remove('druck'); aus && aus(); }; for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) e.addEventListener(n, l); e.addEventListener('contextmenu', v => v.preventDefault());
  e.addEventListener('keydown', v => { if ((v.key === 'Enter' || v.key === ' ') && !v.repeat) { v.preventDefault(); an(v); } }); e.addEventListener('keyup', v => { if (v.key === 'Enter' || v.key === ' ') aus && aus(); });
}
function bediene(k) { const [n, name, f, , halten] = k; klang.start(Z.ton); if (typeof f === 'function') f(); else if (halten) spiel.taste(f); else { spiel.tippe(f); if (n === 'licht') melde(LICHTSTUFE[spiel.v('Lichtschalter')]); if (n === 'wischer') melde(WISCHSTUFE[spiel.v('Wischer_Stufe')]); } }

function oberflaeche() {
  for (const k of KNOEPFE) { const e = bau('button', { type: 'button', class: 'taste', 'aria-label': k[1], title: k[1], html: `<svg viewBox="0 0 24 24" aria-hidden="true">${ZEICHEN[k[0]]}</svg><i></i>` }); druck(e, () => bediene(k), () => { if (k[4]) spiel.los(k[2]); }); el('knoepfe').append(e); knopf.push(e); }
  for (const g of 'prnd') { const b = bau('button', { type: 'button', 'data-gang': g, 'aria-label': 'Wählhebel ' + g.toUpperCase() }, g.toUpperCase()); b.addEventListener('click', () => { klang.start(Z.ton); gang(g); }); el('gang').append(b); }
  const pedal = (id, ziel_) => { const e = el(id); const an = v => { const q = e.getBoundingClientRect(); ein[ziel_] = v.clientY === undefined ? .7 : klemm(1.02 - (v.clientY - q.top) / q.height * .75, .28, 1); }; druck(e, v => { klang.start(Z.ton); an(v); }, () => { ein[ziel_] = 0; }); e.addEventListener('pointermove', v => { if (e.classList.contains('druck')) an(v); }); }; pedal('gas', 'gasFinger'); pedal('bremse', 'bremsFinger');
  const w = el('lenkrad'); let x0 = 0, l0 = 0; w.addEventListener('pointerdown', v => { w.setPointerCapture(v.pointerId); ein.zieht = true; x0 = v.clientX; l0 = ein.lenk; ein.lenkSoll = l0; w.classList.add('druck'); }); w.addEventListener('pointermove', v => { if (ein.zieht) ein.lenkSoll = klemm(l0 + (v.clientX - x0) / (w.clientWidth * .62), -1, 1); }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) w.addEventListener(n, () => { ein.zieht = false; ein.lenkSoll = 0; w.classList.remove('druck'); }); w.addEventListener('contextmenu', v => v.preventDefault());
  // Ansichten
  for (const [n, t] of SICHTEN) el('sichten').append(bau('button', { type: 'button', 'data-sicht': n, onclick: () => { setzeSicht(n); klappe('sichten', false); } }, t)); el('ansicht').addEventListener('click', () => klappe('sichten')); el('wechsel').addEventListener('click', () => { klang.start(Z.ton); setzeSicht(innenSicht() ? 'aussen' : 'fahrer'); }); el('auswahl').addEventListener('click', () => klappe('menue')); el('zu').addEventListener('click', () => klappe('menue', false));
  // Auswahl
  LACKE.forEach(([n, d, f]) => el('lacke').append(bau('button', { type: 'button', 'data-lack': d, onclick: () => { Z.lack = d; wagen.lackiere(d ? { Lack: d } : {}); marken(); merke(); } }, bau('i', { style: `background:${f}` }), n))); MOTOREN.forEach(([n, p]) => el('motoren').append(bau('button', { type: 'button', 'data-motor': n, onclick: () => setzeMotor(n) }, bau('b', {}, n + ' CDI'), p)));
  const uhr = el('uhr'); uhr.value = Z.uhr; uhr.addEventListener('input', () => { Z.uhr = +uhr.value; wetter(); }); uhr.addEventListener('change', () => { fahrplan(); merke(); }); for (const b of document.querySelectorAll('[data-uhr]')) b.addEventListener('click', () => { Z.uhr = +b.dataset.uhr; uhr.value = Z.uhr; wetter(); fahrplan(); merke(); });
  for (const b of document.querySelectorAll('[data-regen]')) b.addEventListener('click', () => { Z.regen = +b.dataset.regen; wetter(); marken(); merke(); }); for (const b of document.querySelectorAll('[data-hilfe]')) b.addEventListener('click', () => { klang.start(Z.ton); setzeHilfe(b.dataset.hilfe); if (b.dataset.hilfe === 'auto') { beginne(); klappe('menue', false); } }); for (const b of document.querySelectorAll('[data-ton]')) b.addEventListener('click', () => { Z.ton = b.dataset.ton === '1'; klang.start(Z.ton); klang.laut(Z.ton); marken(); merke(); });
  for (const b of document.querySelectorAll('[data-knoepfe]')) b.addEventListener('click', () => { Z.knoepfe = b.dataset.knoepfe === '1'; marken(); merke(); requestAnimationFrame(groesse); }); el('neustart').addEventListener('click', () => { stelleAuf(0); fahrplan(); faehrt = null; klappe('menue', false); melde('Zurück am Bahnhof Probstzella.'); });
  el('selbst').addEventListener('click', () => { klang.start(Z.ton); setzeHilfe('spur'); beginne(); setzeSicht('fahrer'); if (!motorAn()) starte(); spaeter(2.6, () => melde('Der Motor läuft. Wähle D und gib Gas.', 5000)); }); el('mitfahren').addEventListener('click', () => { klang.start(Z.ton); setzeHilfe('auto'); beginne(); setzeSicht('fahrer'); melde('Der Autopilot fährt die Linie 735. Probier dabei die Knöpfe aus.', 5000); });
  addEventListener('keydown', taste); addEventListener('keyup', v => ein.tasten.delete(v.code)); addEventListener('blur', () => ein.tasten.clear()); addEventListener('resize', () => { requestAnimationFrame(groesse); }); new ResizeObserver(() => groesse()).observe(el('pult')); document.addEventListener('visibilitychange', () => klang.pause(document.hidden)); dpr = Math.min(devicePixelRatio || 1, GROB ? 2 : 1.75); zeiger(el('bild')); marken();
}
function beginne() { if (Z.dran) return; Z.dran = true; el('start').hidden = true; document.body.classList.add('faehrt'); requestAnimationFrame(groesse); faehrt = null; }
function klappe(id, an) { const e = el(id), auf = an === undefined ? e.hidden : an; for (const n of ['sichten', 'menue']) if (n !== id) el(n).hidden = true; e.hidden = !auf; el('ansicht').setAttribute('aria-expanded', !el('sichten').hidden); el('auswahl').setAttribute('aria-expanded', !el('menue').hidden); if (auf && id === 'menue') el('zu').focus({ preventScroll: true }); }
function setzeSicht(n) { Z.sicht = n; blick.gier = blick.nick = 0; blick.zoom = 1; if (n === 'aussen') { aKurs = ph.kurs; if (Z.dran) { blick.aGier = 2.55; blick.aNick = .20; } } schattenNeu = 2; marken(); }
function setzeHilfe(h) { Z.hilfe = h; faehrt = null; if (h !== 'auto') ein.gasSoll = ein.bremsSoll = 0; marken(); }
function setzeMotor(n) { if (n === Z.motor) return; if (Math.abs(ph.v) > .5) { melde('Zum Motorwechsel bitte anhalten.'); return; } const lief = motorAn(); neuesSpiel(n); wagen.spiel = spiel; leute.spiel = spiel; spiel.leute = leute.anzahl(); wagen.gemalt = false; fahrplan(); wetter(); faehrt = null; if (lief) spaeter(.3, starte); melde(`Vito ${n} CDI eingebaut.`); marken(); merke(); }
function marken() {
  const s = (a, w) => { for (const b of document.querySelectorAll(`[data-${a}]`)) b.setAttribute('aria-pressed', b.dataset[a] === String(w)); }; s('lack', Z.lack); s('motor', Z.motor); s('regen', Z.regen); s('hilfe', Z.hilfe); s('ton', Z.ton ? 1 : 0); s('knoepfe', Z.knoepfe ? 1 : 0); s('sicht', Z.sicht); el('knoepfe').hidden = !Z.knoepfe; el('wechsel').lastElementChild.textContent = innenSicht() ? 'Außen' : 'Einsteigen'; el('wechsel').title = innenSicht() ? 'Von außen ansehen' : 'Einsteigen';
}
const merke = () => { try { localStorage.setItem('vito', JSON.stringify({ lack: Z.lack, motor: Z.motor, uhr: Z.uhr, regen: Z.regen, ton: Z.ton, knoepfe: Z.knoepfe })); } catch { /* ohne Speicher geht es auch */ } };
try { Object.assign(Z, JSON.parse(localStorage.getItem('vito') || '{}')); } catch { /* egal */ }

let gemalt = {};
function setz(id, t) { if (gemalt[id] !== t) { gemalt[id] = t; el(id).textContent = t; } }
function anzeige() {
  const d = Math.max(0, rest(stand)), h = welt.halte[stand]; setz('haltname', h.name); setz('haltweg', nah ? (spiel.v('Schiebetuer_Weg') > .5 ? 'Tür offen' : 'Haltestelle erreicht') : d > 1000 ? `in ${(d / 1000).toFixed(1).replace('.', ',')} km` : `in ${Math.round(d / 10) * 10} m`); setz('tempo', String(Math.round(Math.abs(spiel.v('Velocity')))));
  knopf.forEach((e, i) => { const f = KNOEPFE[i][3](); if (e.dataset.an !== f) e.dataset.an = f; }); const w = 'prnd'[Math.round(spiel.v('Wahl'))]; for (const b of el('gang').children) { const an = String(b.dataset.gang === w && spiel.v('Zuendung') > 0); if (b.getAttribute('aria-pressed') !== an) b.setAttribute('aria-pressed', an); } el('kranz').style.transform = `rotate(${(klemm(spiel.lenkung / Math.max(vmaxLenk(), .15), -1, 1) * 105).toFixed(1)}deg)`; el('lenkrad').setAttribute('aria-valuenow', Math.round(ein.lenk * 100));
}
function taste(v) {
  if (v.metaKey || v.ctrlKey || v.altKey) return; const t = v.target.tagName; if (t === 'INPUT') return; if (v.code === 'Escape') { klappe('menue', false); klappe('sichten', false); return; } if (t === 'BUTTON' && (v.code === 'Space' || v.code === 'Enter')) return; if (/^Arrow|^Space$|^Key[WASD]$/.test(v.code)) { if (!Z.dran) return; v.preventDefault(); ein.tasten.add(v.code); return; } if (v.repeat) return;
  const f = { KeyE: () => bediene(KNOEPFE[0]), KeyQ: () => bediene(KNOEPFE[1]), KeyB: () => bediene(KNOEPFE[2]), KeyY: () => bediene(KNOEPFE[3]), KeyL: () => bediene(KNOEPFE[4]), KeyF: () => bediene(KNOEPFE[5]), KeyH: () => { spiel.taste('cp_hupe'); addEventListener('keyup', () => spiel.los('cp_hupe'), { once: true }); }, KeyI: () => bediene(KNOEPFE[7]), KeyT: () => bediene(KNOEPFE[8]), KeyK: () => bediene(KNOEPFE[9]), KeyV: () => setzeSicht(SICHTEN[(SICHTEN.findIndex(s => s[0] === Z.sicht) + 1) % SICHTEN.length][0]), Digit1: () => gang('p'), Digit2: () => gang('r'), Digit3: () => gang('n'), Digit4: () => gang('d') }[v.code]; if (f) { v.preventDefault(); f(); }
}

// ------------------------------------------------------------ Umsehen und Knöpfe im Wagen antippen
const finger = new Map(), strahl = new T.Raycaster(), sv = new T.Vector2();
function treffer(x, y) {       // Taste unter dem Finger, mit etwas Spielraum
  const c = el('bild'), b = c.clientWidth, h = c.clientHeight, liste = wagen.klickbar.filter(e => sichtbar(e.m)).map(e => e.m), innen = innenSicht(), P = [[0, 0]]; for (const q of GROB ? [8, 16, 24] : [5]) for (let i = 0; i < 8; i++) P.push([Math.cos(i * Math.PI / 4) * q, Math.sin(i * Math.PI / 4) * q]);
  for (const [dx, dy] of P) { sv.set((x + dx) / b * 2 - 1, 1 - (y + dy) / h * 2); strahl.setFromCamera(sv, kamera); strahl.layers.set(innen ? 5 : 6); strahl.near = 0; strahl.far = 30; const t = strahl.intersectObjects(liste, false)[0]; if (!t) continue; strahl.layers.set(innen ? 2 : 1); strahl.far = Math.max(.01, t.distance - .025); const e = t.object.userData.e, zu = strahl.intersectObjects(wagen.netze.filter(n => n !== e && !n.m.material.transparent && !Array.isArray(n.m.material) || Array.isArray(n.m.material) && !n.m.material[0].transparent).map(n => n.m).filter(m => m !== t.object && sichtbar(m)), false)[0]; if (!zu) return { e, name: e.n.klick, x: x + dx, y: y + dy }; }
  return null;
}
const sichtbar = m => { for (let o = m; o; o = o.parent) if (!o.visible) return false; return true; };
function punkt(x, y) { const p = el('punkt'); p.style.left = x + 'px'; p.style.top = y + 'px'; p.classList.remove('da'); void p.offsetWidth; p.classList.add('da'); }
function zeiger(c) {
  let weit = 0; const druecke = f => { if (f.fertig || f.hit) return; f.hit = treffer(f.x0, f.y0); if (!f.hit) { f.fertig = true; return; } klang.start(Z.ton); spiel.taste(f.hit.name); punkt(f.hit.x, f.hit.y); const n = NAMEN[f.hit.name]; if (n) melde(n, 1500); }, loese = f => { if (f.hit && !f.gelost) { f.gelost = true; spiel.los(f.hit.name); } clearTimeout(f.uhr); };
  c.addEventListener('pointerdown', v => { if (v.button || !bereit) return; c.setPointerCapture(v.pointerId); klappe('sichten', false); const q = c.getBoundingClientRect(), f = { x: v.clientX - q.left, y: v.clientY - q.top, weg: 0 }; f.x0 = f.x; f.y0 = f.y; finger.set(v.pointerId, f); if (finger.size === 1) f.uhr = setTimeout(() => druecke(f), 170); else { for (const g of finger.values()) { loese(g); g.fertig = true; } weit = 0; } });
  c.addEventListener('pointermove', v => {
    const f = finger.get(v.pointerId); if (!f) return; const q = c.getBoundingClientRect(), x = v.clientX - q.left, y = v.clientY - q.top, dx = x - f.x, dy = y - f.y; f.x = x; f.y = y; f.weg += Math.hypot(dx, dy);
    if (finger.size === 2) { const [a, b] = [...finger.values()], w = Math.hypot(a.x - b.x, a.y - b.y); if (weit) { if (Z.sicht === 'aussen') blick.aWeit = klemm(blick.aWeit * weit / w, 3.6, 40); else blick.zoom = klemm(blick.zoom * w / weit, .8, 6); } weit = w; return; }
    if (f.hit) return; if (f.weg > 9) { f.fertig = true; clearTimeout(f.uhr); const g = kamera.fov * rad / frei.f; if (Z.sicht === 'aussen') { blick.aGier -= dx * .0075; blick.aNick = klemm(blick.aNick + dy * .006, -.10, 1.35); } else { blick.gier = klemm(blick.gier - dx * g * 1.05, -2.9, 2.9); blick.nick = klemm(blick.nick + dy * g * 1.05, -1.3, 1.2); } }
  });
  const hoch = v => { const f = finger.get(v.pointerId); if (!f) return; finger.delete(v.pointerId); weit = 0; if (v.type === 'pointerup' && !f.fertig && !f.hit && f.weg <= 9) { druecke(f); if (f.hit) { spaeter(.14, () => loese(f)); return; } } loese(f); }; for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, hoch); c.addEventListener('contextmenu', v => v.preventDefault());
  c.addEventListener('wheel', v => { v.preventDefault(); const k = Math.exp(v.deltaY * .0012); if (Z.sicht === 'aussen') blick.aWeit = klemm(blick.aWeit * k, 3.6, 40); else blick.zoom = klemm(blick.zoom / k, .8, 6); }, { passive: false });
}

// Zugang für die Prüfungen
window.sim = { T, Z, ein, blick, lage, get spiel() { return spiel; }, get wagen() { return wagen; }, get welt() { return welt; }, get leute() { return leute; }, get kamera() { return kamera; }, get r() { return r; }, get szene() { return szene; }, get ort() { return ort; }, get stand() { return stand; }, get zahl() { return zahl; }, get bereit() { return bereit; }, get klang() { return klang; }, get auto() { return faehrt; }, rest: k => rest(k ?? stand), setzeSicht, setzeHilfe, setzeMotor, wetter, beginne, starte, gang, treffer, stelleAuf, fahrplan, groesse, lauf(t, dt = 1 / 30) { for (let i = 0; i < t / dt; i++) schritt(dt); }, foto() { kamerastand(.02); male(.02); anzeige(); return zahl; } };
los();
