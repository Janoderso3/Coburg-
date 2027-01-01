// Straße mit Haltestelle: ein Stück von 192 m, dreimal hintereinander. Beim Fahren steht der Bus still und die Straße läuft unter ihm durch.
// Achsen wie im Modell: x nach rechts, y nach oben, Fahrtrichtung −z. Alles gerechnet, keine Fotos.
import * as T from 'three';

export const STUECK = 192;                                             // Abstand der Haltestellen
const zufall = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(4711), f = h => new T.Color(h);

function bild(n, male) { const c = document.createElement('canvas'); c.width = c.height = n; male(c.getContext('2d'), n); const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t; }
function koernig(x, n, grund, streu, zahl) { x.fillStyle = grund; x.fillRect(0, 0, n, n); for (let i = 0; i < zahl; i++) { x.fillStyle = streu[Math.floor(zufall() * streu.length)]; x.fillRect(zufall() * n, zufall() * n, 1 + zufall() * 1.6, 1 + zufall() * 1.6); } }

// Sammelt Vierecke je Stoff zu einem Netz mit Punktfarben
class Bau {
  constructor() { this.P = []; this.N = []; this.U = []; this.F = []; this.I = []; }
  viereck(a, b, c, d, farbe, uv = [0, 0, 1, 0, 1, 1, 0, 1]) {
    const n = this.P.length / 3, u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]], q = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...q) || 1;
    for (const p of [a, b, c, d]) { this.P.push(...p); this.N.push(q[0] / l, q[1] / l, q[2] / l); this.F.push(farbe.r, farbe.g, farbe.b); } this.U.push(...uv); this.I.push(n, n + 1, n + 2, n, n + 2, n + 3);
  }
  // Quader: Mitte unten (x, y, z), Breite in x, Höhe, Tiefe in z
  quader(x, y, z, b, h, t, farbe, oben = farbe) {
    const [x0, x1, y0, y1, z0, z1] = [x - b / 2, x + b / 2, y, y + h, z - t / 2, z + t / 2];
    this.viereck([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], farbe); this.viereck([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], farbe); this.viereck([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], farbe); this.viereck([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], farbe); this.viereck([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], oben);
  }
  rohr(x, y0, y1, z, r, farbe, n = 10, r1 = r) { for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI, b = (i + 1) / n * 2 * Math.PI, q = (w, y, s) => [x + Math.cos(w) * s, y, z - Math.sin(w) * s]; this.viereck(q(a, y0, r), q(b, y0, r), q(b, y1, r1), q(a, y1, r1), farbe); } }
  flach(x0, x1, z0, z1, y, farbe, k = 1) { this.viereck([x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0], farbe, [x0 / k, -z1 / k, x1 / k, -z1 / k, x1 / k, -z0 / k, x0 / k, -z0 / k]); }
  krone(x, y, z, r, farbe, kern) {                                      // Baumkrone: mehrere verbeulte Kugeln, unten dunkler; kern = Netz für das dunkle Innere
    for (let k = 0; k < 6; k++) {
      const w = k * 2.4 + zufall(), a = k ? r * .55 : 0, X = x + Math.cos(w) * a, Z = z + Math.sin(w) * a, Y = y + (k ? (zufall() - .4) * r * .8 : r * .35), R = r * (k ? .60 + zufall() * .2 : .85), nu = 12, nv = 8;
      for (const [B, s, hell] of [[kern, .90, .42], [this, 1.0, 1], [this, 1.09, 1.12]]) { const n0 = B.P.length / 3, dreh = zufall() * 3; for (let i = 0; i <= nv; i++) for (let j = 0; j <= nu; j++) { const t = i / nv * Math.PI, p = j / nu * 2 * Math.PI + dreh, n = [Math.sin(t) * Math.cos(p), Math.cos(t), -Math.sin(t) * Math.sin(p)], q = R * s * (1 + .07 * Math.sin(j % nu * 2.6 + i * 1.7 + k)), h = hell * (.70 + .42 * (1 - i / nv)); B.P.push(X + n[0] * q, Y + n[1] * q * .92, Z + n[2] * q); B.N.push(n[0] * .75, n[1] * .75 + .25, n[2] * .75); B.U.push(j / nu * 3 * R, i / nv * 1.6 * R); B.F.push(farbe.r * h, farbe.g * h, farbe.b * h); if (i && j) { const e = n0 + i * (nu + 1) + j; B.I.push(e, e - nu - 1, e - nu - 2, e, e - nu - 2, e - 1); } } }
    }
  }
  netz(stoff) { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(this.P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(this.N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(this.U, 2)); g.setAttribute('color', new T.Float32BufferAttribute(this.F, 3)); g.setIndex(this.I); return new T.Mesh(g, stoff); }
}

const LINIEN = { 1401: '#d5281e', 1402: '#1c86b8', 1403: '#1f6fd1', 1405: '#8a3fa0', 1406: '#5f7f9c', 1408: '#5c8f17', 1410: '#c4287c' };     // Farben wie im Netzplan
const BORD = 1.46, WEITE = 4.6;                                        // rechter Bordstein (Hochbord 18 cm an der Haltestelle), Gehwegbreite
export class Strasse {
  constructor() {
    this.g = new T.Group(); this.stuecke = []; const W = f(0xffffff), H = STUECK / 2;
    const asphalt = new T.MeshStandardMaterial({ map: bild(512, (x, n) => { koernig(x, n, '#5c5e61', ['#6d6f72', '#4d4f52', '#7a7b7d', '#444649'], 26000); }), roughness: .95 }), pflaster = new T.MeshStandardMaterial({ map: bild(512, (x, n) => { koernig(x, n, '#a8a49c', ['#b4b0a8', '#9c988f', '#aeaaa2'], 9000); x.strokeStyle = '#827e76'; x.lineWidth = 3; for (let i = 0; i < 4; i++) for (let j = 0; j < 8; j++) x.strokeRect(i * 128 + (j % 2) * 64, j * 64, 128, 64); }), roughness: .9 });
    const wiese = new T.MeshStandardMaterial({ map: bild(256, (x, n) => koernig(x, n, '#6c8a45', ['#7d9a52', '#5c7a39', '#88a35e', '#547033'], 14000)), roughness: 1 }), farbig = new T.MeshStandardMaterial({ vertexColors: true, roughness: .85 }), glas = new T.MeshStandardMaterial({ color: 0x9fb4bd, roughness: .08, metalness: .2, transparent: true, opacity: .28, depthWrite: false, side: T.DoubleSide }), scheiben = new T.MeshStandardMaterial({ color: 0x39464f, roughness: .12, metalness: .35 });
    const laub = new T.MeshStandardMaterial({ vertexColors: true, roughness: .9, alphaTest: .5, side: T.DoubleSide, map: bild(256, (x, n) => { for (let i = 0; i < 1150; i++) { const X = zufall() * n, Y = zufall() * n, w = zufall() * 6.3, h = 150 + Math.floor(zufall() * 105); x.fillStyle = `rgb(${h},${h},${Math.floor(h * .86)})`; for (const a of [0, -n, n]) for (const b of [0, -n, n]) { if (X + a < -12 || X + a > n + 12 || Y + b < -12 || Y + b > n + 12) continue; x.beginPath(); x.ellipse(X + a, Y + b, 8.5, 4.2, w, 0, 7); x.fill(); } } }) });
    this.hell = new T.MeshBasicMaterial({ color: 0x000000 }); this.lampe = new T.MeshBasicMaterial({ color: 0xd9dcdd }); this.schein = new T.MeshBasicMaterial({ map: bild(128, (x, n) => { const v = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2); v.addColorStop(0, 'rgba(255,214,150,.9)'); v.addColorStop(.35, 'rgba(255,196,120,.42)'); v.addColorStop(1, 'rgba(255,180,90,0)'); x.fillStyle = v; x.fillRect(0, 0, n, n); }), transparent: true, blending: T.AdditiveBlending, depthWrite: false, opacity: 0 });
    const tafel = new T.MeshStandardMaterial({ map: this.schild(), roughness: .5, side: T.DoubleSide }); tafel.map.wrapS = tafel.map.wrapT = T.ClampToEdgeWrapping;
    const A = new Bau(), P = new Bau(), G = new Bau(), Bg = new Bau(), Q = new Bau(), M = new Bau(), Z = new Bau(), X = new Bau(), Y = new Bau(), SEITEN = [0, 1].map(() => [new Bau(), new Bau(), new Bau()]); let B = Bg, S, L;
    A.flach(-6.9, BORD, -H, H, 0, W, 4); P.flach(BORD + .16, BORD + WEITE, -H, H, .18, W, 2); P.flach(-10.4, -7.06, -H, H, .14, W, 2); G.flach(BORD + WEITE, 60, -H, H, .17, W, 3); G.flach(-60, -10.4, -H, H, .13, W, 3);
    const stein = f(0xb9b6ae), hell = f(0xd8d5cc), mark = f(0xe8e8e4); for (let z = -H; z < H; z += 1) { const an = Math.abs(z + .5) < 13; B.quader(BORD + .08, 0, z + .5, .16, .185, .988, an ? hell : stein); B.quader(-6.98, 0, z + .5, .16, .145, .988, stein); }
    for (let z = -H; z < H; z += 6) B.flach(-2.78, -2.66, z + 1.5, z + 4.5, .004, mark); for (let z = -13; z < 13; z += 2) B.flach(BORD - .22, BORD - .10, z, z + 1, .004, mark);
    P.flach(BORD + .42, BORD + .72, -13, 13, .183, f(0xf4f2ea), 2);                     // Leitstreifen
    // Häuser rechts und links: Sockel, Putz, Fenster, Satteldach
    const PUTZ = [0xe6d7b4, 0xf0ece2, 0xd9b98a, 0xc9d3cf, 0xe9e2d2, 0xd8a48a, 0xf2e6c4, 0xcfd6dc].map(f), DACH = [0x8f4a35, 0x7d4433, 0x6d5148, 0x9a5540].map(f); let nr = 0;
    for (const s of [1, -1]) for (let z = -H + 2; z < H - 8;) {
      [B, S, L] = SEITEN[s > 0 ? 1 : 0]; const b = 10 + zufall() * 6, st = 2 + Math.floor(zufall() * 2), t = 9.5, x = s > 0 ? 52 : -16.4, y = .17, h = .7 + st * 3.05, p = PUTZ[nr % 8], zm = z + b / 2; if (z + b > H - 1) break; const front = x - s * t / 2, q = (d, yy, zz) => [front - s * d, yy, zz], wand = (B_, y0, y1, z0, z1, d, c) => s > 0 ? B_.viereck(q(d, y0, z0), q(d, y0, z1), q(d, y1, z1), q(d, y1, z0), c) : B_.viereck(q(d, y0, z1), q(d, y0, z0), q(d, y1, z0), q(d, y1, z1), c);
      B.quader(x, y, zm, t, h, b, p); wand(B, y, y + .62, zm - b / 2, zm + b / 2, .02, f(0x9a958c)); const dh = 3.6, u = .45, d = DACH[nr % 4], y1 = y + h; for (const e of [1, -1]) { const xa = x + e * (t / 2 + u), a = [xa, y1 - .28, zm + e * (b / 2 + .3)], c = [xa, y1 - .28, zm - e * (b / 2 + .3)]; B.viereck(a, c, [x, y1 + dh, zm - e * (b / 2 + .3)], [x, y1 + dh, zm + e * (b / 2 + .3)], d); } for (const e of [1, -1]) B.viereck([x + e * t / 2, y1, zm + e * b / 2], [x, y1 + dh - .25, zm + e * b / 2], [x, y1 + dh - .25, zm + e * b / 2], [x - e * t / 2, y1, zm + e * b / 2], p);
      const n = Math.max(3, Math.round(b / 2.9)); for (let i = 0; i < n; i++) for (let k = 0; k < st; k++) { const zf = zm - b / 2 + (i + .5) * b / n, tuer = k === 0 && i === (nr % n), y0 = tuer ? y + .3 : y + 1.15 + k * 3.05, y2 = tuer ? y + 2.55 : y0 + 1.5, w = tuer ? .55 : .5; wand(B, y0 - .10, y2 + .10, zf - w - .11, zf + w + .11, .03, tuer ? f(0xc9c2b4) : f(0xf6f4ee)); if (tuer) wand(B, y0, y2, zf - w, zf + w, .05, f(0x5b4231)); else { wand(S, y0, y2, zf - w, zf + w, .05, W); if (zufall() < .38) wand(L, y0, y2, zf - w, zf + w, .06, W); wand(B, y0, y2, zf - .025, zf + .025, .065, f(0xf6f4ee)); } }
      z += b + (zufall() < .45 ? 5 + zufall() * 5 : .02); nr++;
    }
    // Bäume, Laternen, Wege
    B = Bg; for (const [x, z] of [[8.4, -88], [8.4, -70], [8.4, -52], [8.4, 48], [8.4, 66], [8.4, 84], [36, -84], [38, -64], [35, -44], [39, -22], [36, 0], [38, 20], [35, 42], [39, 62], [36, 82], [-8.9, -78], [-8.9, -52], [-8.9, -24], [-8.9, 6], [-8.9, 34], [-8.9, 60], [-8.9, 86]]) { const r = 1.75 + zufall() * .55, h = 2.7 + zufall() * .5; B.rohr(x, .15, h + .4, z, .15, f(0x6a5745), 7, .10); Y.krone(x, h + r * .55, z, r, f([0x7ba24c, 0x8aab52, 0x6d9646][Math.floor(zufall() * 3)]), B); B.flach(x - .7, x + .7, z - .7, z + .7, .186, f(0x5d4c3b)); }
    for (let z = -H + 16; z < H; z += 32) for (const x of [5.4, -9.9]) { const s = x > 0 ? -1 : 1; B.rohr(x, .15, 6.6, z, .075, f(0x5a6066), 8, .05); B.quader(x + s * .55, 6.52, z, 1.2, .07, .07, f(0x5a6066)); Q.quader(x + s * 1.05, 6.44, z, .60, .08, .24, W); X.viereck([x + s * 1.6 - 5, .19, z + 5], [x + s * 1.6 + 5, .19, z + 5], [x + s * 1.6 + 5, .19, z - 5], [x + s * 1.6 - 5, .19, z - 5], W); }
    // Haltestelle: Mast mit Schild und Fahrplankasten vor dem Bus, Wartehalle mit Bank hinter ihm
    const mast = f(0x8b9094), dunkel = f(0x3a3f44), zm = -13, zh = 15; B.rohr(3.1, .18, 3.35, zm, .035, mast, 10); M.viereck([2.62, 2.52, zm + .04], [3.06, 2.52, zm + .04], [3.06, 3.32, zm + .04], [2.62, 3.32, zm + .04], W, [0, 0, .5, 0, .5, 1, 0, 1]); M.viereck([3.06, 2.52, zm - .04], [2.62, 2.52, zm - .04], [2.62, 3.32, zm - .04], [3.06, 3.32, zm - .04], W, [0, 0, .5, 0, .5, 1, 0, 1]); B.quader(3.1, 1.05, zm, .10, .78, .52, dunkel); M.viereck([3.04, 1.09, zm - .23], [3.04, 1.09, zm + .23], [3.04, 1.79, zm + .23], [3.04, 1.79, zm - .23], W, [.5, 0, 1, 0, 1, 1, .5, 1]);
    for (const z of [zh - 2.1, zh + 2.1]) { B.quader(5.65, .18, z, .08, 2.35, .08, dunkel); B.quader(4.35, .18, z, .08, 2.35, .08, dunkel); Z.viereck([4.42, .45, z], [5.58, .45, z], [5.58, 2.35, z], [4.42, 2.35, z], W); } B.quader(5.0, 2.52, zh, 1.75, .10, 4.7, dunkel, f(0x6f767c)); Z.viereck([5.65, .45, zh - 2.05], [5.65, .45, zh + 2.05], [5.65, 2.35, zh + 2.05], [5.65, 2.35, zh - 2.05], W); B.quader(5.42, .62, zh, .42, .05, 2.6, f(0x9a6f45)); for (const z of [zh - 1.1, zh + 1.1]) B.quader(5.42, .18, z, .06, .44, .06, dunkel); B.quader(3.75, .18, zh - 3.4, .38, .85, .38, f(0x4d5a52), f(0x2b3230));
    const teile = [[A, asphalt], [P, pflaster], [G, wiese], [Bg, farbig], [Q, this.lampe], [M, tafel], [Z, glas], [X, this.schein], [Y, laub], ...SEITEN.flatMap(([b, s, l], i) => [[b, farbig, i], [s, scheiben, i], [l, this.hell, i]])].map(([b, m, i]) => Object.assign(b.netz(m), i === 0 ? { name: 'haus_links' } : {}));
    for (const m of teile.slice(0, 4)) m.receiveShadow = true; teile[7].renderOrder = 2; teile[6].renderOrder = 3;
    for (const k of [1, 0, -1]) { const g = new T.Group(); g.userData.k = k; for (const m of teile) g.add(k === 1 ? m : Object.assign(m.clone(), {})); this.g.add(g); this.stuecke.push(g); } this.setze(0);
  }
  schild() { const t = bild(512, x => { this.tafel = x; }); this.tafelbild = t; this.beschrifte('Coburg ZOB', ['1402']); return t; }
  // linke Hälfte: Haltestellenschild mit Namen und Linien, rechte Hälfte: Fahrplanaushang
  beschrifte(name, linien) {
    const m = name + linien; if (m === this.tafelstand) return; this.tafelstand = m; const x = this.tafel, n = 512, t = (s, X, y, g, c, a = 'center', w = 700, breit = 236) => { x.font = `${w} ${g}px BusInter, Inter, Arial, sans-serif`; const b = x.measureText(s).width; if (b > breit) x.font = `${w} ${Math.floor(g * breit / b)}px BusInter, Inter, Arial, sans-serif`; x.fillStyle = c; x.textAlign = a; x.fillText(s, X, y); }, F = l => LINIEN[l] || '#4a4f55';
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, n, n); x.fillStyle = '#f7f7f4'; x.fillRect(0, 0, 256, n); x.beginPath(); x.arc(128, 150, 104, 0, 7); x.fillStyle = '#f6c500'; x.fill(); x.lineWidth = 17; x.strokeStyle = '#1f7a3d'; x.stroke(); x.fillStyle = '#1f7a3d'; x.fillRect(86, 92, 24, 116); x.fillRect(146, 92, 24, 116); x.fillRect(100, 138, 56, 24);
    t(name, 128, 318, 36, '#17181a'); linien.slice(0, 4).forEach((l, i) => { const X = linien.length > 1 ? 20 + (i % 2) * 112 : 76, y = 352 + Math.floor(i / 2) * 66; x.fillStyle = F(l); x.fillRect(X, y, 102, 54); t(l, X + 51, y + 39, 34, '#fff'); });
    t('Fahrplan ' + linien[0], 384, 56, 28, '#17181a'); x.fillStyle = F(linien[0]); x.fillRect(276, 72, 216, 8); for (let i = 0; i < 17; i++) { t(String(5 + i), 284, 110 + i * 23, 17, '#17181a', 'left'); t(i % 3 ? '08  28  48' : '18  38  58', 330, 110 + i * 23, 17, '#3a3d42', 'left', 400); } this.tafelbild.needsUpdate = true;
  }
  setze(s) { this.s = s; const m = ((s % STUECK) + STUECK) % STUECK; for (const g of this.stuecke) { let z = g.userData.k * STUECK + m; if (z > 1.5 * STUECK) z -= 3 * STUECK; g.position.z = z; } }
  links(an) { if (an !== this.li) { this.li = an; this.g.traverse(o => { if (o.name === 'haus_links') o.visible = an; }); return true; } return false; }            // Häuser links ausblenden, wenn die Kamera dahinter steht
  nacht(an) { this.hell.color.set(an ? 0xffcf8a : 0x39464f); this.lampe.color.setHex(an ? 0xfff0d0 : 0xd9dcdd); if (an) this.lampe.color.multiplyScalar(2.2); this.schein.opacity = an ? .5 : 0; }
}
