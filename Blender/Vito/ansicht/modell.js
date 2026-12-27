// Liest Model/model.cfg und die .o3d-Netze eines OMSI-2-Fahrzeugs und baut daraus Objekte für three.js.
// Achsen im Wagen: x rechts, y vorn, z hoch (rechtshändig). In der Datei: X rechts, Y hoch, Z vorn; Drehwinkel kehren deshalb ihr Vorzeichen um.
import * as T from 'three';
import { blockliste } from './spiel.js';

const cp = new TextDecoder('windows-1252'), klein = s => s.replace(/\\/g, '/').toLowerCase();

export function liesO3d(puffer) {
  const b = new Uint8Array(puffer), d = new DataView(puffer); if (b[0] !== 0x84 || b[1] !== 0x19) throw new Error('keine .o3d-Datei'); let i = 3; const r = { stoffe: [] };
  while (i < b.length) {
    const k = b[i++];
    if (k === 0x17) { const n = d.getUint16(i, true), f = new Float32Array(puffer.slice(i + 2, i + 2 + n * 32)), P = new Float32Array(n * 3), N = new Float32Array(n * 3), U = new Float32Array(n * 2); i += 2 + n * 32; for (let j = 0; j < n; j++) { const q = j * 8, p = j * 3; P[p] = f[q]; P[p + 1] = f[q + 2]; P[p + 2] = f[q + 1]; N[p] = f[q + 3]; N[p + 1] = f[q + 5]; N[p + 2] = f[q + 4]; U[j * 2] = f[q + 6]; U[j * 2 + 1] = f[q + 7]; } Object.assign(r, { P, N, U }); }
    else if (k === 0x49) { const n = d.getUint16(i, true), f = new Uint16Array(puffer.slice(i + 2, i + 2 + n * 8)); i += 2 + n * 8; r.n = n; r.dreiecke = f; }
    else if (k === 0x26) { const n = d.getUint16(i, true); i += 2; for (let j = 0; j < n; j++) { const v = []; for (let q = 0; q < 11; q++) v.push(d.getFloat32(i + q * 4, true)); const l = b[i + 44]; r.stoffe.push({ tex: cp.decode(b.subarray(i + 45, i + 45 + l)), diffus: v.slice(0, 4), glanz: v.slice(4, 7), leucht: v.slice(7, 10) }); i += 45 + l; } }
    else if (k === 0x79) { r.rahmen = new Float32Array(puffer.slice(i, i + 64)); i += 64; }
  }
  return r;
}

export function liesModell(text) {
  const M = { texte: [], ctc: {}, netze: [], lampen: [], spots: [], flecke: [], stufen: 0 }; let n = null, s = null;
  for (const [k, w] of blockliste(text)) {
    if (k === 'LOD') M.stufen++; if (M.stufen > 1) continue;
    const z = i => parseFloat(w[i]);
    if (k === 'texttexture_enh') M.texte.push({ var: w[0], schrift: w[1], b: z(2), h: z(3), bunt: z(4), farbe: [z(5), z(6), z(7)], lage: z(8), raster: z(9) });
    else if (k === 'CTCTexture') M.ctc[w[0]] = w[1];
    else if (k === 'mesh') { n = { datei: w[0], sicht: 7, anims: [], stoffe: [], lampen: [-1, -1, -1, -1] }; s = null; M.netze.push(n); }
    else if (k === 'mesh_ident') n.ident = w[0]; else if (k === 'viewpoint') n.sicht = z(0); else if (k === 'animparent') n.eltern = w[0]; else if (k === 'mouseevent') n.klick = w[0]; else if (k === 'visible') n.sichtbar = [w[0], z(1)];
    else if (k === 'illumination_interior') n.lampen = w.slice(0, 4).map(Number);
    else if (k === 'newanim') { const a = { rahmen: [] }; for (let i = 0; i < w.length; i++) { const c = w[i]; if (c === 'origin_from_mesh') a.rahmen.push(['netz']); else if (c === 'origin_trans') { a.rahmen.push(['ort', z(i + 1), z(i + 2), z(i + 3)]); i += 3; } else if (/^origin_rot_/.test(c)) a.rahmen.push(['dreh', c.slice(-1), z(++i)]); else if (/^anim_/.test(c)) { a.art = c.slice(5); a.var = w[++i]; a.faktor = z(++i); } else if (/^(offset|delay|maxspeed)$/.test(c)) a[c] = z(++i); } n.anims.push(a); }
    else if (k === 'matl') { s = { tex: w[0], nr: z(1) }; n.stoffe.push(s); }
    else if (k === 'matl_alpha') s.alpha = z(0); else if (k === 'matl_noZwrite') s.ohneZ = true; else if (k === 'matl_envmap') s.spiegel = z(1); else if (k === 'useTextTexture') s.text = z(0); else if (k === 'texcoordtransX') s.tx = w[0]; else if (k === 'texcoordtransY') s.ty = w[0]; else if (k === 'alphascale') s.skala = w[0];
    else if (k === 'interiorlight') M.lampen.push({ var: w[0], weite: z(1), farbe: [z(2), z(3), z(4)], ort: [z(5), z(6), z(7)] });
    else if (k === 'spotlight') { const v = w.slice(0, 12).map(Number); M.spots.push({ ort: v.slice(0, 3), ziel: v.slice(3, 6), farbe: v.slice(6, 9), weite: v[9], innen: v[10], aussen: v[11] }); }
    else if (k === 'light_enh_2') { const v = w.slice(0, 17).map(Number); M.flecke.push({ netz: n, ort: v.slice(0, 3), ziel: v.slice(3, 6), farbe: v.slice(11, 14), mass: v[14], innen: v[15], aussen: v[16], var: w[17], faktor: z(18), zeit: z(22) }); }
  }
  return M;
}

// ------------------------------------------------------------ Schrift und Textfelder
export function liesSchrift(oft, bilder) {
  const s = { zeichen: new Map() };
  for (const [k, w] of blockliste(oft)) { if (k === 'newfont') Object.assign(s, { name: w[0], farbe: bilder(w[1]), maske: bilder(w[2]), h: parseInt(w[3]), abstand: parseInt(w[4]) }); else if (k === 'char') { const c = { l: +w[1], b: +w[2] - +w[1], o: +w[3] }; s.erstes ??= c; s.zeichen.set(w[0], c); } }
  return s;
}
export function liesBmp(puffer) {
  const d = new DataView(puffer), o = d.getUint32(10, true), b = d.getInt32(18, true), h = d.getInt32(22, true), z = (b * 3 + 3) & ~3, q = new Uint8Array(puffer), a = new Uint8Array(b * h * 3); if (d.getUint16(28, true) !== 24) throw new Error('BMP nicht 24 Bit');
  for (let y = 0; y < h; y++) for (let x = 0; x < b; x++) { const i = o + (h - 1 - y) * z + x * 3, j = (y * b + x) * 3; a[j] = q[i + 2]; a[j + 1] = q[i + 1]; a[j + 2] = q[i]; } return { b, h, a };
}
export const textbreite = (s, t) => { let b = 0; for (const c of t) b += (s.zeichen.get(c) || s.erstes).b + s.abstand; return b; };
function schreibe(feld, t) {
  const s = feld.s, B = feld.b, H = feld.h, a = feld.bild.data; a.fill(0); let br = textbreite(s, t) - (t.length ? s.abstand : 0), x = feld.lage === 1 ? 0 : feld.lage === 2 ? B - br : Math.trunc((B - br) / 2); x = Math.max(x, 0); const m = s.maske, f = s.farbe, [r, g, bl] = feld.farbe;
  for (const c of t) { const q = s.zeichen.get(c) || s.erstes; for (let y = 0; y < Math.min(s.h, H); y++) for (let i = 0; i < q.b; i++) { const zx = x + i; if (zx >= B) break; const al = m.a[((q.o + y) * m.b + q.l + i) * 3], j = (y * B + zx) * 4, k = ((q.o + y) * m.b + q.l + i) * 3; if (!al) continue; a[j] = feld.bunt ? f.a[k] : r; a[j + 1] = feld.bunt ? f.a[k + 1] : g; a[j + 2] = feld.bunt ? f.a[k + 2] : bl; a[j + 3] = al; } x += q.b + s.abstand; }
  if (!feld.bunt) for (let i = 0; i < a.length; i += 4) { a[i] = r; a[i + 1] = g; a[i + 2] = bl; }
}

// ------------------------------------------------------------ Stoffe
const KOPF = `uniform vec4 uLampOrt[4]; uniform vec3 uLampFarbe[4]; uniform mat4 uWagen; varying vec3 vWagen;`;
export class Umfeld {            // gemeinsame Werte aller Stoffe des Wagens
  constructor() { this.lampOrt = { value: [0, 1, 2, 3].map(() => new T.Vector4()) }; this.lampFarbe = { value: [0, 1, 2, 3].map(() => new T.Vector3()) }; this.env = { value: null }; this.envStark = { value: 1 }; this.himmel = { value: new T.Color(1, 1, 1) }; this.innen = { value: new T.Color(1, 1, 1) }; }      // innen: Tageslicht im Wagen (die Schatten stecken schon in den Farben)
}

// Tonwerte: bis 0,62 unverändert (dunkle Kunststoffe behalten ihre Zeichnung), darüber weich auslaufend
export function tonwerte(r) {
  T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', 'vec3 CustomToneMapping( vec3 color ) { color *= toneMappingExposure; vec3 h = .62 + .38 * (1. - exp(-(color - .62) / .38)); return mix(color, h, step(.62, color)); }'); r.toneMapping = T.CustomToneMapping;
}

function stoff(q, art, u, innen, map) {
  // art: { alpha, ohneZ, spiegel, skala }
  const m = new T.MeshLambertMaterial({ map, color: new T.Color(...q.diffus.slice(0, 3)), emissive: new T.Color(...q.leucht), emissiveMap: q.leucht.some(v => v > 0) ? map : null, transparent: art.alpha === 2, depthWrite: !art.ohneZ && art.alpha !== 2, side: T.FrontSide });
  m.userData.skala = { value: 1 }; const glas = art.alpha === 2 && art.spiegel !== undefined, spiegel = art.spiegel !== undefined, eigen = q.leucht.some(v => v > .5);
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uLampOrt: u.lampOrt, uLampFarbe: u.lampFarbe, uEnv: u.env, uEnvStark: u.envStark, uSkala: m.userData.skala, uInnen: u.innen });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWagen; varying vec3 vWelt; varying vec3 vNWelt;').replace('#include <project_vertex>', '#include <project_vertex>\nvWagen = position; vWelt = (modelMatrix * vec4(transformed, 1.)).xyz; vNWelt = normalize(mat3(modelMatrix) * objectNormal);');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec4 uLampOrt[4]; uniform vec3 uLampFarbe[4]; uniform samplerCube uEnv; uniform float uEnvStark, uSkala; uniform vec3 uInnen; varying vec3 vWagen, vWelt, vNWelt;`)
      .replace('#include <map_fragment>', `#include <map_fragment>\nfloat glanz = diffuseColor.a; ${art.alpha === 2 ? '' : 'diffuseColor.a = 1.;'} ${art.skala ? 'diffuseColor.a *= uSkala;' : ''}`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${innen && !eigen ? `{ vec3 nW = normalize(vNWelt); reflectedLight.indirectDiffuse = diffuseColor.rgb * uInnen * (.92 + .08 * nW.y); for (int i = 0; i < 4; i++) { vec3 d = uLampOrt[i].xyz - vWelt; float e = length(d), w = uLampOrt[i].w; float a = clamp(1. - e / (w * 2.2), 0., 1.); a *= a * (.35 + .65 * max(dot(nW, d / max(e, .01)), 0.)); reflectedLight.directDiffuse += diffuseColor.rgb * uLampFarbe[i] * a; } }` : ''}`)
      .replace('#include <opaque_fragment>', `${spiegel ? `{ vec3 nW = normalize(vNWelt), bl = normalize(vWelt - cameraPosition); float c = clamp(dot(-bl, nW), 0., 1.), fr = pow(1. - c, 5.); vec3 r = reflect(bl, nW); vec3 e = textureCube(uEnv, vec3(-r.x, r.yz)${innen ? ', 3.' : ''}).rgb * uEnvStark; ${glas ? `float f = (.05 + .70 * fr) * ${innen ? '.0' : '1.'}; outgoingLight = mix(outgoingLight * diffuseColor.a, e, f) / max(diffuseColor.a + (1. - diffuseColor.a) * f, .001); diffuseColor.a = diffuseColor.a + (1. - diffuseColor.a) * f;` : `float f = clamp(glanz * (.55 + 3.2 * fr), 0., 1.) * ${innen ? '.5' : '1.'}; outgoingLight = mix(outgoingLight, e, f);`} }` : ''}\n#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => ['w', innen, eigen, glas, spiegel, art.alpha, !!art.skala].join('_'); return m;
}

// ------------------------------------------------------------ Aufbau
const RX = new T.Matrix4(), HILF = new T.Matrix4();
function rahmenmatrix(teile, netz) {
  const m = new T.Matrix4(); if (netz) { const r = netz; for (const q of teile) if (q[0] === 'netz') m.set(r[0], r[8], r[4], r[12], r[2], r[10], r[6], r[14], r[1], r[9], r[5], r[13], 0, 0, 0, 1); }
  for (const q of teile) { if (q[0] === 'ort') m.multiply(HILF.makeTranslation(q[1], q[2], q[3])); if (q[0] === 'dreh') { const w = -q[2] * Math.PI / 180; m.multiply(q[1] === 'x' ? HILF.makeRotationX(w) : q[1] === 'y' ? HILF.makeRotationY(w) : HILF.makeRotationZ(w)); } }
  return m;
}

export class Wagen {
  // hol: Name → ArrayBuffer (klein, relativ zum Fahrzeugordner); bild: Name → THREE.Texture; schriften: Name → Schrift; s: Skript
  constructor({ hol, bild, schriften, spiel }) {
    this.g = new T.Group(); this.g.name = 'wagen'; this.auf = new T.Group(); this.auf.rotation.x = -Math.PI / 2; this.g.add(this.auf); this.spiel = spiel; const s = spiel.s, M = this.M = liesModell(cp.decode(hol('model/model.cfg'))); this.u = new Umfeld(); this.ctc = {}; this.bild = bild; this.klickbar = []; this.stoffe = []; this.spiegel = [];
    this.texte = M.texte.map(t => { const f = schriften[t.schrift]; const bild_ = { data: new Uint8Array(t.b * t.h * 4) }; const tex = new T.DataTexture(bild_.data, t.b, t.h, T.RGBAFormat); tex.colorSpace = T.SRGBColorSpace; tex.minFilter = T.LinearMipmapLinearFilter; tex.magFilter = T.LinearFilter; tex.generateMipmaps = true; tex.anisotropy = 4; tex.flipY = false; return { ...t, s: f, bild: bild_, tex, i: s.index(t.var, true), alt: null }; });
    this.netze = []; const nach = {}, zahl = {}; this.dreiecke = 0;
    for (const n of M.netze) {
      const o = liesO3d(hol('model/' + klein(n.datei))), innen = n.lampen.some(v => v >= 0), g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(o.P, 3)); g.setAttribute('normal', new T.BufferAttribute(o.N, 3)); g.setAttribute('uv', new T.BufferAttribute(o.U, 2));
      const je = o.stoffe.map(() => []); for (let i = 0; i < o.n; i++) je[o.dreiecke[i * 4 + 3]].push(i); const idx = new Uint16Array(o.n * 3); let k = 0; const mats = []; zahl[n.datei] = 1; const gez = {};
      je.forEach((l, j) => { const q = o.stoffe[j], nr = gez[klein(q.tex)] = (gez[klein(q.tex)] ?? -1) + 1, a = n.stoffe.find(x => klein(x.tex) === klein(q.tex) && x.nr === nr) || {}; g.addGroup(k, l.length * 3, j); for (const i of l) { idx[k++] = o.dreiecke[i * 4]; idx[k++] = o.dreiecke[i * 4 + 2]; idx[k++] = o.dreiecke[i * 4 + 1]; } mats.push(this.stoff(q, a, innen, bild)); });
      g.setIndex(new T.BufferAttribute(idx, 1)); this.dreiecke += o.n; const m = new T.Mesh(g, mats.length === 1 ? mats[0] : mats); m.name = n.datei; m.matrixAutoUpdate = false; m.renderOrder = this.netze.length + 10; const e = { n, m, o, innen, anims: n.anims.map(a => ({ ...a, i: s.index(a.var), F: rahmenmatrix(a.rahmen, o.rahmen), G: null, wert: NaN, ist: 0 })), sicht: n.sichtbar ? [s.index(n.sichtbar[0]), n.sichtbar[1]] : null, eltern: n.eltern ? nach[klein(n.eltern)] : null };
      for (const a of e.anims) a.G = a.F.clone().invert(); if (n.ident) nach[klein(n.ident)] = e; m.userData.e = e; e.eigen = new T.Matrix4(); e.neu = true; (e.eltern ? e.eltern.m : this.auf).add(m);
      m.layers.set(0); m.layers.disableAll(); if (n.sicht & 1) m.layers.enable(1); if (n.sicht & 2) m.layers.enable(2); const unsicht = mats.every(x => x.userData.klick); if (unsicht) m.layers.disableAll(); if (n.klick) { this.klickbar.push(e); m.layers.enable(n.sicht & 2 ? 5 : 6); if (n.sicht === 7) m.layers.enable(6); }
      g.computeBoundingSphere(); if (n.sicht === 7 && !unsicht && mats[0].transparent === false && g.boundingSphere.radius > .25) { m.castShadow = true; m.layers.enable(3); } if (!mats[0].transparent) m.receiveShadow = true; this.netze.push(e);
    }
    // Lichtflecke
    const gl = this.fleckbild(); this.flecke = M.flecke.map(f => { const sp = new T.Sprite(new T.SpriteMaterial({ map: gl, color: new T.Color(...f.farbe.map(v => v / 255)), blending: T.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 })); sp.position.set(...f.ort); sp.scale.setScalar(f.mass * 1.5); sp.layers.disableAll(); sp.layers.enable(1); sp.renderOrder = 5000; const e = this.netze.find(x => x.n === f.netz); e.m.add(sp); return { ...f, sp, i: s.index(f.var), hell: 0, r: new T.Vector3(...f.ziel), ci: Math.cos(f.innen * Math.PI / 360 * 1), ca: Math.cos(f.aussen * Math.PI / 360 * 1) }; });
    this.lampen = M.lampen.map(l => ({ ...l, i: s.index(l.var) }));
  }
  stoff(q, a, innen, bild) {
    const u = this.u, name = klein(q.tex); let map; const sp = /^reflexion(\d)\.bmp$/.exec(name);
    if (sp) { map = this.spiegelziel(+sp[1]); } else if (a.text !== undefined) map = this.texte[a.text].tex; else map = bild(name);
    if (a.tx || a.ty) { if (!sp) { map = map.clone(); map.needsUpdate = true; if (a.text !== undefined) this.texte[a.text].tex = map; } map.matrixAutoUpdate = false; }
    const m = stoff(q, a, u, innen, map); m.userData.klick = name === 'vito_klick.dds'; const s = this.spiel.s, tausch = Object.keys(this.M.ctc).find(k => klein(this.M.ctc[k]) === name); if (tausch) (this.ctc[tausch] = this.ctc[tausch] || []).push(m);
    if (a.skala) m.userData.si = s.index(a.skala); if (a.tx || sp) m.userData.t = { x: a.tx ? s.index(a.tx) : -1, y: a.ty ? s.index(a.ty) : -1, kipp: !!sp, map }; if (a.skala || m.userData.t) this.stoffe.push(m); return m;
  }
  // Lackierung wechseln: wahl = { Lack: 'anstriche/ovr_modern.dds' }, ohne Angabe die Grundlackierung
  lackiere(wahl = {}) { for (const k in this.ctc) for (const m of this.ctc[k]) m.map = this.bild(klein(wahl[k] || this.M.ctc[k])); }
  spiegelziel(n) { if (!this.spiegel[n]) { const z = new T.WebGLRenderTarget(512, 512, { generateMipmaps: false, samples: 0 }); z.texture.colorSpace = T.LinearSRGBColorSpace; z.texture.matrixAutoUpdate = false; this.spiegel[n] = z; } return this.spiegel[n].texture; }
  fleckbild() { const n = 64, a = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const r = Math.hypot(x - 31.5, y - 31.5) / 32, v = Math.max(0, 1 - r), w = Math.min(1, v * v * .55 + Math.pow(v, 9) * 1.6) * 255, i = (y * n + x) * 4; a[i] = a[i + 1] = a[i + 2] = 255; a[i + 3] = w; } const t = new T.DataTexture(a, n, n); t.magFilter = T.LinearFilter; t.needsUpdate = true; return t; }
  // Bewegungen, Sichtbarkeit, Texte und Lampen nach den Skriptwerten stellen
  stelle(dt, kamera) {
    const v = this.spiel.s.v, tt = this.spiel.s; for (const e of this.netze) {
      if (e.sicht) { const an = Math.abs(v[e.sicht[0]] - e.sicht[1]) < .5; if (e.m.visible !== an) e.m.visible = an; }
      let neu = e.neu; for (const a of e.anims) { let z = v[a.i]; if (a.delay || a.maxspeed) { const alt = a.ist; if (a.delay) z = alt + (z - alt) * Math.min(dt * a.delay, 1); if (a.maxspeed) z = alt + Math.max(-a.maxspeed * dt, Math.min(a.maxspeed * dt, z - alt)); a.ist = z; } if (z !== a.wert) { a.wert = z; neu = true; } }
      if (neu) { e.neu = false; const m = e.m.matrix.identity(); for (const a of e.anims) { const w = a.wert * a.faktor + (a.offset || 0); if (a.art === 'rot') RX.makeRotationX(-w * Math.PI / 180); else RX.makeTranslation(w, 0, 0); m.premultiply(a.G).premultiply(RX).premultiply(a.F); } e.m.matrixWorldNeedsUpdate = true; }
    }
    for (const m of this.stoffe) { const d = m.userData; if (d.si !== undefined) d.skala.value = Math.max(0, Math.min(1, v[d.si])); if (d.t) { const x = d.t.x >= 0 ? v[d.t.x] : 0, y = d.t.y >= 0 ? v[d.t.y] : 0; if (d.t.kipp) d.t.map.matrix.set(1, 0, x, 0, -1, 1 - y, 0, 0, 1); else d.t.map.matrix.set(1, 0, x, 0, 1, y, 0, 0, 1); } }
    if (tt.var('Refresh_Strings') || !this.gemalt) { this.gemalt = true; tt.setze('Refresh_Strings', 0); for (const f of this.texte) { const t = tt.text(f.var); if (t !== f.alt) { f.alt = t; schreibe(f, t); f.tex.needsUpdate = true; } } }
    this.lampen.forEach((l, i) => { const h = v[l.i], o = this.u.lampOrt.value[i], p = new T.Vector3(...l.ort).applyMatrix4(this.auf.matrixWorld); o.set(p.x, p.y, p.z, l.weite); this.u.lampFarbe.value[i].set(...l.farbe.map(c => Math.pow(c / 255, 2.2) * h * 1.5)); });
    if (kamera) { const w = new T.Vector3(), r = new T.Vector3(); for (const f of this.flecke) { f.hell += (Math.min(1, v[f.i]) - f.hell) * Math.min(1, dt / Math.max(f.zeit, .001)); let h = f.hell * f.faktor; if (h > .01) { f.sp.getWorldPosition(w); r.copy(f.r).transformDirection(f.sp.parent.matrixWorld); const c = r.dot(w.clone().sub(kamera.position).normalize().negate()); h *= Math.max(0, Math.min(1, (c - f.ca) / Math.max(f.ci - f.ca, .001) * .92 + .08 * (c > 0))); } f.sp.material.opacity = h; f.sp.visible = h > .01; } }
  }
}
