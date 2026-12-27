// Fahrgäste und Fahrer: schlichte Gliederfiguren, die warten, gehen, einsteigen, sitzen und wieder aussteigen.
import * as T from 'three';
import { blockliste } from './spiel.js';
import { zufall } from './welt.js';

const TAU = Math.PI * 2, wahl = (r, a) => a[Math.floor(r() * a.length)];

// Körper aus Ringen: [Höhe, halbe Breite, halbe Tiefe, x, z, Farbe]; vorn ist −z
class Form {
  constructor() { this.p = []; this.c = []; this.i = []; }
  ringe(R, f, n = 12) { const k = this.p.length / 3; for (const [y, a, b, x = 0, z = 0, g] of R) for (let j = 0; j < n; j++) { const w = j / n * TAU; this.p.push(x + Math.cos(w) * a, y, z + Math.sin(w) * b); this.c.push(...(g || f)); } for (let q = 0; q < R.length - 1; q++) for (let j = 0; j < n; j++) { const a = k + q * n + j, b = k + q * n + (j + 1) % n; this.i.push(a, a + n, b, b, a + n, b + n); } return this; }
  netz(m) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(this.p, 3)); g.setAttribute('color', new T.Float32BufferAttribute(this.c, 3)); g.setIndex(this.i); g.computeVertexNormals(); return new T.Mesh(g, m); }
}

export class Mensch {
  constructor(r, stoff, fahrer) {
    const haut = wahl(r, [[.60, .38, .28], [.66, .45, .34], [.55, .34, .24], [.33, .19, .12]]), haar = wahl(r, [[.045, .032, .024], [.13, .075, .038], [.34, .23, .11], [.36, .35, .34], [.20, .09, .04]]), hose = fahrer ? [.030, .036, .055] : wahl(r, [[.040, .055, .105], [.075, .075, .08], [.13, .115, .09], [.026, .026, .032], [.09, .11, .15]]), jacke = fahrer ? [.045, .085, .20] : wahl(r, [[.36, .055, .05], [.05, .12, .27], [.07, .19, .12], [.46, .34, .07], [.22, .23, .26], [.045, .045, .06], [.30, .13, .22], [.50, .48, .43]]), schuh = wahl(r, [[.02, .02, .02], [.09, .055, .035], [.42, .42, .42]]), hemd = fahrer ? [.62, .68, .76] : [.55, .55, .55];
    const g = this.g = new T.Group(), M = f => { const m = f.netz(stoff); m.castShadow = true; return m; }, voll = .94 + r() * .16, lang = r() < .42 && !fahrer, dreh = new T.Group(); this.rumpf = dreh; g.add(dreh);
    // Rumpf mit Hals, Kopf und Haar; Drehpunkt an der Hüfte (0,90 m)
    const f = new Form(); f.ringe([[-.10, .02, .02, 0, 0, hose], [-.085, .150 * voll, .115 * voll, 0, 0, hose], [-.02, .166 * voll, .122 * voll, 0, 0, hose], [-.019, .172 * voll, .128 * voll], [.10, .158 * voll, .118 * voll], [.22, .160 * voll, .118 * voll], [.36, .176 * voll, .126 * voll, 0, .004], [.455, .172, .112, 0, .010], [.515, .128, .082, 0, .012], [.545, .068, .060, 0, .012], [.546, .062, .058, 0, .010, hemd], [.562, .055, .055, 0, .008, hemd]], jacke, 16);
    f.ringe([[.545, .050, .052, 0, .010], [.62, .049, .053, 0, .002], [.632, .058, .066, 0, -.010], [.660, .067, .082, 0, -.014], [.70, .074, .092, 0, -.010], [.745, .077, .096, 0, -.004], [.79, .074, .093, 0, .002], [.825, .056, .072, 0, .006], [.842, .010, .014, 0, .006]], haut, 14); f.ringe([[.700, .016, .008, 0, -.100], [.722, .010, .012, 0, -.104], [.745, .006, .004, 0, -.098]], haut.map(v => v * .94), 7);
    const h = lang ? [[.56, .070, .040, 0, .062], [.66, .086, .062, 0, .040]] : [[.665, .060, .045, 0, .050], [.68, .078, .060, 0, .038]]; f.ringe([...h, [.725, .084, .084, 0, .022], [.775, .085, .099, 0, .006], [.815, .073, .088, 0, .004], [.848, .044, .054, 0, .006], [.858, .006, .008, 0, .006]], haar, 14); const k = M(f); k.position.y = .90; dreh.position.y = 0; dreh.add(k); this.kopf = k;
    // Arme (Drehpunkt Schulter), leicht angewinkelt
    this.arme = [-1, 1].map(s => { const a = new Form(); a.ringe([[.035, .020, .022], [.02, .046, .050], [-.10, .050, .053], [-.26, .042, .045, 0, -.004], [-.40, .036, .039, 0, -.022], [-.515, .033, .036, 0, -.046], [-.518, .026, .029, 0, -.046, haut], [-.560, .024, .036, 0, -.052, haut], [-.610, .018, .034, 0, -.060, haut], [-.655, .008, .016, 0, -.066, haut]], jacke, 10); const m = M(a); m.position.set(s * (.176 * voll + .022), .485, .008); m.rotation.z = s * .10; k.add(m); return m; });
    // Beine: Oberschenkel (Hüfte) und Unterschenkel mit Schuh (Knie)
    this.beine = [-1, 1].map(s => { const o = new Form(); o.ringe([[.03, .030, .040], [0, .084 * voll, .096 * voll], [-.14, .078 * voll, .088 * voll], [-.30, .064, .070], [-.43, .056, .060], [-.455, .020, .022]], hose, 11); const m = M(o); m.position.set(s * .088, .90, 0); g.add(m); const u = new Form(); u.ringe([[.03, .020, .022], [0, .057, .060], [-.12, .055, .060, 0, .008], [-.26, .049, .053, 0, .008], [-.385, .050, .056, 0, .002], [-.387, .010, .010]], hose, 11); u.ringe([[-.36, .036, .045, 0, 0], [-.395, .044, .085, 0, -.030], [-.430, .047, .125, 0, -.062], [-.452, .047, .132, 0, -.066], [-.455, .01, .02, 0, -.06]], schuh, 12); const n = M(u); n.position.y = -.445; m.add(n); m.userData.u = n; return m; });
    this.mass = .94 + r() * .10; g.scale.setScalar(this.mass); this.phase = r() * 9; this.r = r; this.steh();
  }
  schicht(...l) { this.g.traverse(o => { if (o.isMesh) { o.layers.disableAll(); for (const n of l) o.layers.enable(n); if (l[0] === 0) o.layers.enable(3); } }); }
  steh() { this.beine.forEach((b, i) => { b.rotation.x = 0; b.userData.u.rotation.x = 0; }); this.arme.forEach((a, i) => { a.rotation.x = .06; }); this.kopf.rotation.set(0, 0, 0); }
  // schaut sich beim Warten ein wenig um
  warte(t) { const p = this.phase; this.kopf.rotation.y = .16 * Math.sin(t * .23 + p) * Math.sin(t * .11 + 2 * p); this.kopf.rotation.x = .015 * Math.sin(t * .9 + p); this.arme.forEach((a, i) => { a.rotation.x = .06 + .03 * Math.sin(t * .7 + p + i); }); }
  geh(weg) { const w = weg * 4.3 + this.phase, s = Math.sin(w); this.beine.forEach((b, i) => { const q = i ? -s : s; b.rotation.x = q * .46; b.userData.u.rotation.x = -Math.max(0, Math.cos(w + (i ? Math.PI : 0))) * .75 - .06; }); this.arme.forEach((a, i) => { a.rotation.x = (i ? s : -s) * .38 + .08; }); this.kopf.rotation.x = -.03; }
  sitz(lenkt) { this.beine.forEach((b, i) => { b.rotation.x = 1.42; b.rotation.y = (i ? -1 : 1) * .05; b.userData.u.rotation.x = -(lenkt ? 1.02 : 1.36); }); this.kopf.rotation.set(-.17, 0, 0); this.arme.forEach((a, i) => { a.rotation.x = lenkt ? 1.12 : .62; a.rotation.z = (i ? 1 : -1) * (lenkt ? -.10 : -.06); }); }
}

export class Fahrgaeste {
  constructor({ welt, wagen, spiel, text, melde }) {
    this.w = welt; this.wagen = wagen; this.spiel = spiel; this.melde = melde || (() => {}); this.stoff = new T.MeshLambertMaterial({ vertexColors: true }); this.r = zufall(41); this.plaetze = blockliste(text).filter(b => b[0] === 'passpos').map(b => b[1].slice(0, 3).map(Number)); this.innen = this.plaetze.map(() => null); this.geher = []; this.takt = 0; this.t = 0;
    welt.halte.forEach((h, i) => { h.leute = []; h.platz = 0; this.fuelle(h, i === welt.halte.length - 1 ? 1 : undefined); });
    const f = this.fahrer = new Mensch(zufall(7), this.stoff, true); f.sitz(true); f.g.position.set(-.432, 1.0128 + .085 - .90 * f.mass, -.434 + .06); f.schicht(1); wagen.g.add(f.g);
  }
  // Wartende an eine Haltestelle stellen
  fuelle(h, n = 1 + Math.floor(this.r() * 3)) { while (h.leute.length < n) { const m = new Mensch(this.r, this.stoff), k = h.leute.length, a = -.2 - k * .85 - this.r() * .35, q = .45 + this.r() * .7, nr = h.nr, l = this.w.halte.length; m.ziel = (nr + 1 + Math.floor(this.r() * Math.min(3, l - 2))) % l; m.g.position.set(h.x + h.tx * a + h.ty * q, h.z + .145, -(h.y + h.ty * a - h.tx * q)); m.g.rotation.y = -h.kurs + Math.PI / 2 + (this.r() - .5) * .9; m.schicht(0); this.w.g.add(m.g); h.leute.push(m); } }
  anzahl() { return this.innen.reduce((n, m) => n + (m ? 1 : 0), 0); }
  will(nr) { return this.innen.some(m => m && m.ziel === nr); }
  welt(x, y, z = 0) { return this.wagen.g.localToWorld(new T.Vector3(x, z, -y)); }
  // halt: Haltestelle, an der der Wagen steht (sonst null); offen: Schiebetür offen
  schritt(dt, halt, offen) {
    this.t += dt; const w = this.w, frei = !this.geher.some(g => g.sperrt); this.takt -= dt; for (const h of w.halte) for (const m of h.leute) m.warte(this.t);
    if (halt && offen && frei && this.takt <= 0) {
      const i = this.innen.findIndex(m => m && m.ziel === halt.nr);
      if (i >= 0) { const m = this.innen[i]; this.innen[i] = null; this.wagen.g.remove(m.g); m.steh(); const a = this.welt(1.0, -.42), s = this.welt(1.75, -.50), d = (this.r() < .5 ? -1 : 1) * (9 + this.r() * 8), e = w.st.punkt(halt.s + d, 4.6 + this.r() * .4); m.g.position.set(a.x, halt.z + .30, a.z); m.schicht(0); w.g.add(m.g); const p = [s, new T.Vector3(halt.x + halt.ty * .55 + halt.tx * d * .25, 0, -(halt.y - halt.tx * .55 + halt.ty * d * .25)), new T.Vector3(e.x, 0, -e.y)]; this.geher.push({ m, weg: p, tempo: 1.15 + this.r() * .3, sperrt: true, dann: () => { w.g.remove(m.g); m.g.traverse(o => o.geometry && o.geometry.dispose()); } }); this.takt = 1.1; this.melde('aus', m); }
      else if (halt.leute.length && this.innen.some(m => !m)) { const m = halt.leute.shift(), pl = this.innen.map((q, i) => q ? -1 : i).filter(i => i >= 0), nr = pl[Math.floor(this.r() * pl.length)]; this.innen[nr] = m; m.sitzt = false; this.geher.push({ m, weg: [this.welt(1.70, -.50), this.welt(1.0, -.42)], tempo: 1.25, sperrt: true, ein: true, dann: () => { w.g.remove(m.g); const [x, y, z] = this.plaetze[nr]; m.sitz(); m.g.rotation.set(0, 0, 0); m.g.position.set(x, z + .09 - .90 * m.mass, -y + .05); m.schicht(1, 2); this.wagen.g.add(m.g); this.melde('ein', m); } }); this.takt = .5; }
    }
    for (const g of [...this.geher]) { const p = g.m.g.position, z = g.weg[0], dx = z.x - p.x, dz = z.z - p.z, l = Math.hypot(dx, dz), s = g.tempo * dt; g.lauf = (g.lauf || 0) + s; g.m.geh(g.lauf); if (l > .05) { const soll = Math.atan2(-dx, -dz); let d = soll - g.m.g.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); g.m.g.rotation.y += d * Math.min(1, dt * 7); } if (l <= s) { p.x = z.x; p.z = z.z; g.weg.shift(); if (g.weg.length === (g.ein ? 0 : 2)) g.sperrt = g.ein; if (!g.weg.length) { this.geher.splice(this.geher.indexOf(g), 1); g.dann(); } } else { p.x += dx / l * s; p.z += dz / l * s; } const o = w.st.ort(p.x, -p.z), q = o ? o.quer : 0, hoch = g.ein && g.weg.length === 1 ? .30 : .145; if (o) { const y = o.z + (q > 3.14 ? hoch : hoch > .2 ? hoch : .02); p.y += (y - p.y) * Math.min(1, dt * 8); } }
    this.spiel.s.setze('PAX_Entry0_Busy', this.geher.some(g => g.sperrt) ? 1 : 0); this.spiel.leute = this.anzahl();
  }
  // niemand steigt mehr ein oder aus
  fertig(halt) { return !this.geher.some(g => g.sperrt) && !this.will(halt.nr) && (!halt.leute.length || !this.innen.includes(null)); }
}
