// Lebende Anzeigen am Fahrerplatz: Mittelfeld der Instrumente mit Kontrollleuchten, Bordrechner mit Fahrscheinverkauf, Kundenanzeige, beleuchtete Tasten.
import * as T from 'three';

const TINTE = '#141b18', WEISS = '#f0f3f6', GRAU = '#8e9aaa', BLAU = '#227abe', zwei = n => String(n).padStart(2, '0');
export const FAHRSCHEINE = [['Einzel', 2.4], ['Kind', 1.2], ['4er', 8], ['Tag', 4.9], ['Woche', 16.8], ['Hund', 1.2], ['Storno', 0], ['Druck', 0]], geld = b => b.toFixed(2).replace('.', ',') + ' €';
const schrift = (x, g, art = 600) => { x.font = `${art} ${g}px BusInter, Inter, Arial, sans-serif`; };
function text(x, t, X, Y, g, f, art = 600, an = 'center') { schrift(x, g, art); x.fillStyle = f; x.textAlign = an; x.textBaseline = 'middle'; x.fillText(t, X, Y + g * .035); }
function eng(x, t, X, Y, g, f, art, an, breit) { schrift(x, g, art); const b = x.measureText(t).width; text(x, t, X, Y, b > breit ? g * breit / b : g, f, art, an); }
function rund(x, X, Y, b, h, r, f) { x.beginPath(); x.roundRect(X, Y, b, h, r); x.fillStyle = f; x.fill(); }

export async function ladeTafeln() {
  const [a, ...s] = await Promise.all([fetch('modelle/anzeigen.json').then(r => r.json()), ...[['medium', 500], ['semibold', 600], ['bold', 700]].map(async ([n, w]) => { try { const f = new FontFace('BusInter', await (await fetch(`lib/inter-${n}.woff`)).arrayBuffer(), { weight: String(w) }); await f.load(); document.fonts.add(f); } catch { /* dann Ersatzschrift */ } })]);
  const b = new Image(); b.src = 'modelle/leuchten.png'; await b.decode(); return Object.assign(a, { bild: b });
}

// Leinwand an die Stelle eines Bildes im Modell setzen, gleiche Lage der Bildkoordinaten
function ersetze(Q, B, H) { const c = document.createElement('canvas'); c.width = B; c.height = H; const t = new T.CanvasTexture(c), alt = Q[0].emissiveMap || Q[0].map; t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; t.wrapS = alt.wrapS; t.wrapT = alt.wrapT; t.repeat.copy(alt.repeat); t.offset.copy(alt.offset); t.rotation = alt.rotation; for (const q of Q) { if (q.map) q.map = t; q.emissiveMap = t; q.needsUpdate = true; } return { c, x: c.getContext('2d'), t, neu(m) { this.stand = m; t.needsUpdate = true; } }; }

export class Anzeigen {
  constructor(tafeln, stoffe) {
    this.T = tafeln; this.feld = ersetze(stoffe.Licht_Anzeige, 1024, 1024); this.rechner = ersetze(stoffe.Licht_Bildschirm, 1024, 672); this.kunde = ersetze(stoffe.Licht_Kunde, 540, 220); this.tastenstoff(stoffe.Licht_Tasten[0]);
  }
  // Tasten: Aufdruck beleuchtet, eingeschaltete Tasten mit leuchtendem Fenster
  tastenstoff(q) {
    const bild = q.emissiveMap.image, mache = an => { const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d'); x.drawImage(bild, 0, 0, 1024, 1024); x.globalAlpha = .62; x.fillStyle = '#000'; x.fillRect(0, 0, 1024, 1024); x.globalAlpha = 1; if (an) this.T.tasten.forEach((n, i) => { if (/^(heben|senken|luke|kinderwagen|leer)$/.test(n)) return; const X = i % 8 * 128 + 64, Y = Math.floor(i / 8) * 256 + 46, f = /^(warnblinker|notaus|nothalt|notheben)$/.test(n) ? '#ff7a5c' : /^(asr|retarder|tuersperre|rueckwaerts|batterie)$/.test(n) ? '#ffc23c' : '#7dff9a'; for (const d of n === 'nebel' ? [-18, 18] : [0]) { rund(x, X + d - 10, Y - 1, 20, 38, 6, f); rund(x, X + d - 5, Y + 6, 10, 24, 4, '#ffffff'); } }); const t = new T.CanvasTexture(c), a = q.emissiveMap; t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; t.repeat.copy(a.repeat); t.offset.copy(a.offset); return t; };
    this.taste = [q, q.clone()]; this.taste[1].onBeforeCompile = q.onBeforeCompile; this.taste[1].customProgramCacheKey = q.customProgramCacheKey; this.taste[1].userData = q.userData; this.taste.forEach((m, i) => { m.emissiveMap = mache(i === 1); m.needsUpdate = true; });
  }
  // z: leuchten (Menge der Namen), gang, zeilen, uhr (Date), grad, kmh, km, halt, an
  pult(z) {
    const m = JSON.stringify([[...z.leuchten].sort(), z.gang, z.zeilen, zwei(z.uhr.getHours()) + zwei(z.uhr.getMinutes()), z.grad, Math.round(z.kmh), z.km.toFixed(1), z.halt, z.an]); if (m === this.feld.stand) return false;
    const { x } = this.feld, { bild, leuchten, display: [x0, y0, x1, y1], lcd } = this.T, uhr = `${z.uhr.getHours()}:${zwei(z.uhr.getMinutes())}`, stueck = (a, b, c, d) => x.drawImage(bild, 1024 + a, b, c - a, d - b, a, b, c - a, d - b); x.globalAlpha = 1; x.drawImage(bild, 0, 0, 1024, 1024, 0, 0, 1024, 1024);
    if (!z.an) { x.fillStyle = '#4d564a'; for (const [a, b, c, d] of [[x0 + 4, y0 + 4, x1 - 4, y1 - 4], ...Object.values(lcd).map(([a, b, c, d]) => [a + 4, b + 4, c - 4, d - 4])]) x.fillRect(a, b, c - a, d - b); this.feld.neu(m); return true; }
    for (const n of z.leuchten) if (leuchten[n]) stueck(...leuchten[n]);
    if (z.halt) stueck(x0 + 18, y0 + 18, x0 + 138, y0 + 138); stueck(x0 + 152, y0 + 14, x0 + 420, y0 + 142); stueck(x0 + 8, y0 + 146, x1 - 8, y0 + 158);
    text(x, z.gang, x0 + 316, y0 + 80, 104, TINTE, 700); text(x, uhr, x1 - 24, y0 + 50, 60, TINTE, 600, 'right'); text(x, z.grad + ' °C', x1 - 24, y0 + 108, 40, TINTE, 500, 'right'); z.zeilen.forEach((t, i) => eng(x, t, x0 + 24, y0 + 192 + i * 56, 46, TINTE, 600, 'left', x1 - x0 - 48));
    let [a, b, c, d] = lcd.uhr; text(x, uhr, (a + c) / 2, (b + d) / 2, 74, TINTE); [a, b, c, d] = lcd.km; text(x, z.km.toFixed(1).replace('.', ','), (a + c) / 2, (b + d) / 2, 66, TINTE); [a, b, c, d] = lcd.tacho; text(x, uhr, a + 10, b + 26, 34, TINTE, 600, 'left'); text(x, Math.round(z.kmh) + ' km/h', c - 10, b + 26, 34, TINTE, 600, 'right'); text(x, z.km.toFixed(1).replace('.', ',') + ' km', a + 10, b + 68, 34, TINTE, 600, 'left');
    [a, b, c, d] = lcd.heizung; text(x, ['SO', 'MO', 'DI', 'MI', 'DO', 'FR', 'SA'][z.uhr.getDay()] + '  ' + uhr, (a + c) / 2, (b + d) / 2, 46, TINTE); this.feld.neu(m); return true;
  }
  // z: linie, ziel, halte [[Name, Minuten ab jetzt]], lage (Minuten), uhr, gedrueckt (Feldnummer), an
  bordrechner(z) {
    const m = JSON.stringify([z.linie, z.ziel, z.halte, z.lage, zwei(z.uhr.getHours()) + zwei(z.uhr.getMinutes()), z.gedrueckt, z.an]); if (m === this.rechner.stand) return false; const { x, c } = this.rechner, B = c.width; x.fillStyle = z.an ? '#161c26' : '#030303'; x.fillRect(0, 0, B, c.height); if (!z.an) { this.rechner.neu(m); return true; }
    const um = t => { const u = new Date(z.uhr.getTime() + t * 60000); return `${u.getHours()}:${zwei(u.getMinutes())}`; }; x.fillStyle = '#103468'; x.fillRect(0, 0, B, 92); rund(x, 20, 16, 170, 60, 10, '#ecf0f4'); text(x, z.linie || '–', 105, 47, 52, '#103468', 700); eng(x, z.ziel, 214, 47, 50, WEISS, 600, 'left', 590); text(x, um(0), B - 24, 47, 54, WEISS, 600, 'right');
    z.halte.slice(0, 4).forEach(([t, u], i, L) => { const y = 142 + i * 66, f = i === 0; if (f) rund(x, 16, y - 31, 612, 62, 10, '#243042'); x.fillStyle = BLAU; x.fillRect(44.5, f ? y : y - 33, 7, (i < L.length - 1 ? 33 : 0) + (f ? 0 : 33)); x.beginPath(); x.arc(48, y, 14, 0, 7); x.fillStyle = BLAU; x.fill(); if (f) { x.beginPath(); x.arc(48, y, 9, 0, 7); x.fillStyle = WEISS; x.fill(); } eng(x, t, 86, y, 38, f ? WEISS : '#c6ced8', f ? 600 : 500, 'left', 410); text(x, um(u), 610, y, 38, f ? WEISS : GRAU, 500, 'right'); });
    rund(x, 648, 110, B - 664, 280, 12, '#243042'); text(x, 'Fahrplanlage', 668, 142, 30, GRAU, 500, 'left'); text(x, (z.lage > 0 ? '+' + z.lage : z.lage < 0 ? '−' + -z.lage : '±0') + ' min', 836, 222, 78, z.lage > 2 ? '#ffb43c' : z.lage < 0 ? '#ff6a5a' : '#60e282', 700); x.fillStyle = '#3c4c62'; x.fillRect(668, 283, B - 704, 3); text(x, 'Umlauf', 668, 318, 28, GRAU, 500, 'left'); text(x, '14 / 3', B - 36, 318, 32, WEISS, 600, 'right'); text(x, 'Wagen', 668, 360, 28, GRAU, 500, 'left'); text(x, '134', B - 36, 360, 32, WEISS, 600, 'right');
    FAHRSCHEINE.forEach(([t, p], i) => { const X = 16 + i % 4 * 250, Y = 412 + Math.floor(i / 4) * 128; rund(x, X, Y, 240, 116, 12, i === z.gedrueckt ? '#f4b21c' : t === 'Storno' ? '#962c28' : t === 'Druck' ? '#288a4a' : BLAU); text(x, t, X + 120, Y + (p ? 44 : 58), 38, WEISS); if (p) text(x, geld(p), X + 120, Y + 84, 30, '#d0e2f4', 500); }); this.rechner.neu(m); return true;
  }
  feldAuf(u, v) { const X = u * 1024, Y = v * 672; if (Y > 404) { const i = Math.min(3, Math.floor((X - 8) / 250)) + (Y > 532 ? 4 : 0); return ['schein', i]; } return Y < 100 ? ['ziel'] : ['liste']; }
  kundenanzeige(a, b, an = true) { const m = a + '|' + b + an; if (m === this.kunde.stand) return false; const { x } = this.kunde; x.fillStyle = an ? '#122822' : '#060a09'; x.fillRect(0, 0, 540, 220); if (an) { eng(x, a, 270, 66, 74, '#96ffce', 600, 'center', 500); eng(x, b, 270, 158, 66, '#96ffce', 600, 'center', 500); } this.kunde.neu(m); return true; }
}
