// Führt OMSI-Skripte (.osc) aus: Rechenwerk mit 8 Zahlen und 8 Texten, Register, Makros, Auslöser, Kennlinien. Ohne eval.
const LEER = [];

function woerter(text) {                               // Kommentarzeilen (' in Spalte 1) weg, Texte in "…" bleiben ganz
  const aus = [];
  for (const zeile of text.replace(/\r/g, '').split('\n')) {
    if (zeile[0] === "'") continue;
    let i = 0; const n = zeile.length;
    while (i < n) {
      const c = zeile[i];
      if (c === ' ' || c === '\t') { i++; continue; }
      if (c === '"') { const j = zeile.indexOf('"', i + 1); if (j < 0) throw new Error('Text ohne Ende: ' + zeile); aus.push(zeile.slice(i, j + 1)); i = j + 1; continue; }
      let j = i; while (j < n && zeile[j] !== ' ' && zeile[j] !== '\t') j++;
      aus.push(zeile.slice(i, j)); i = j;
    }
  }
  return aus;
}

export function liesKonstanten(text, ziel) {            // [const] name wert, [newcurve] name, [pnt] x y
  const z = text.replace(/\r/g, '').split('\n').map(s => s.trim()); let k = null;
  for (let i = 0; i < z.length; i++) {
    if (z[i] === '[const]') { const n = z[i + 1].toLowerCase(); if (!(n in ziel.fest)) ziel.fest[n] = parseFloat(z[i + 2]); i += 2; }
    else if (z[i] === '[newcurve]') { const n = z[i + 1].toLowerCase(); k = []; if (!(n in ziel.kurven)) ziel.kurven[n] = k; i++; }
    else if (z[i] === '[pnt]') { k.push([parseFloat(z[i + 1]), parseFloat(z[i + 2])]); i += 2; }
  }
  return ziel;
}

function kurve(p, x) {
  if (!p.length) return 0; if (x <= p[0][0]) return p[0][1]; const n = p.length; if (x >= p[n - 1][0]) return p[n - 1][1];
  let i = 1; while (p[i][0] < x) i++; const a = p[i - 1], b = p[i]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]);
}

export class Skript {
  constructor({ osc, zahlen, texte, konst, spiel }) {
    this.spiel = spiel; this.st = new Float32Array(8); this.ts = new Array(8).fill(''); this.reg = new Float32Array(10);
    this.nr = new Map(); this.v = new Float32Array(zahlen.length + 64); this.tnr = new Map(); this.t = [];
    for (const n of zahlen) this.nr.set(n.toLowerCase(), this.nr.size); for (const n of texte) { this.tnr.set(n.toLowerCase(), this.t.length); this.t.push(''); }
    this.k = { fest: {}, kurven: {} }; for (const c of konst) liesKonstanten(c, this.k);
    this.bl = new Map(); this.fehler = []; const roh = [];
    for (const [name, text] of osc) this.lies(name, text, roh);
    for (const r of roh) this.bl.set(r.kopf, { name: r.name, ops: [], w: r.w });
    for (const b of this.bl.values()) b.ops = this.uebersetze(b);
    this.schritte = 0;
  }
  lies(datei, text, roh) {
    let k = null;
    for (const w of woerter(text)) {
      const u = w.toLowerCase();
      if (/^\{(init|frame|frame_ai|macro:.*|trigger:.*)\}$/.test(u)) { if (k) this.fehler.push(`${datei}: ${k.kopf} ohne {end}`); k = { kopf: u.slice(1, -1), name: datei, w: [] }; roh.push(k); }
      else if (u === '{end}') k = null;
      else if (k) k.w.push(w);
      else if (w[0] === '{' || w[0] === '(') this.fehler.push(`${datei}: ${w} außerhalb eines Blocks`);
    }
  }
  var(n) { const i = this.nr.get(n.toLowerCase()); return i === undefined ? undefined : this.v[i]; }
  setze(n, w) { const i = this.nr.get(n.toLowerCase()); if (i !== undefined) this.v[i] = w; else throw new Error('Variable fehlt: ' + n); }
  text(n) { return this.t[this.tnr.get(n.toLowerCase())]; }
  setzeText(n, w) { this.t[this.tnr.get(n.toLowerCase())] = w; }
  index(n) { return this.nr.get(n.toLowerCase()); }
  push(x) { const s = this.st; s[7] = s[6]; s[6] = s[5]; s[5] = s[4]; s[4] = s[3]; s[3] = s[2]; s[2] = s[1]; s[1] = s[0]; s[0] = x; }
  pop() { const s = this.st, x = s[0]; s[0] = s[1]; s[1] = s[2]; s[2] = s[3]; s[3] = s[4]; s[4] = s[5]; s[5] = s[6]; s[6] = s[7]; s[7] = 0; return x; }
  tpush(x) { this.ts.unshift(x); this.ts.length = 8; }
  tpop() { const x = this.ts.shift(); this.ts.push(''); return x; }
  uebersetze(b) {
    const O = [], S = this, spr = [], zwei = f => i => { const y = S.pop(); S.st[0] = f(S.st[0], y); return i + 1; }, eins = f => i => { S.st[0] = f(S.st[0]); return i + 1; }, G = Math.PI / 180;
    const RECHNEN = {
      '+': zwei((x, y) => x + y), '-': zwei((x, y) => x - y), '*': zwei((x, y) => x * y), '/': zwei((x, y) => y === 0 ? 0 : x / y), '%': zwei((x, y) => y === 0 ? 0 : x % y),
      '=': zwei((x, y) => x === y ? 1 : 0), '<': zwei((x, y) => x < y ? 1 : 0), '>': zwei((x, y) => x > y ? 1 : 0), '<=': zwei((x, y) => x <= y ? 1 : 0), '>=': zwei((x, y) => x >= y ? 1 : 0),
      '&&': zwei((x, y) => x && y ? 1 : 0), '||': zwei((x, y) => x || y ? 1 : 0), min: zwei(Math.min), max: zwei(Math.max), '!': eins(x => x ? 0 : 1), '/-/': eins(x => -x), sin: eins(x => Math.sin(x * G)), arcsin: eins(x => Math.asin(x) / G), arctan: eins(x => Math.atan(x) / G),
      exp: eins(Math.exp), sqrt: eins(x => Math.sqrt(Math.max(x, 0))), sqr: eins(x => x * x), sgn: eins(Math.sign), abs: eins(Math.abs), trunc: eins(Math.trunc), random: eins(x => Math.floor(Math.random() * Math.abs(Math.round(x)))), pi: i => { S.push(Math.PI); return i + 1; }, d: i => { S.push(S.st[0]); return i + 1; },
      '$+': i => { const y = S.tpop(); S.ts[0] = S.ts[0] + y; return i + 1; }, '$=': i => { const y = S.tpop(), x = S.tpop(); S.push(x === y ? 1 : 0); return i + 1; }, '$d': i => { S.tpush(S.ts[0]); return i + 1; },
      '$length': i => { S.push(S.ts[0].length); return i + 1; }, '$RemoveSpaces': i => { S.ts[0] = S.ts[0].replace(/^ +| +$/g, ''); return i + 1; }, '$cutBegin': i => { S.ts[0] = S.ts[0].slice(Math.max(Math.trunc(S.pop()), 0)); return i + 1; }, '$cutEnd': i => { const n = Math.max(Math.trunc(S.pop()), 0); S.ts[0] = S.ts[0].slice(0, Math.max(S.ts[0].length - n, 0)); return i + 1; },
      '$SetLengthL': i => { const n = Math.trunc(S.st[0]); S.ts[0] = S.ts[0].slice(0, n).padEnd(n); return i + 1; }, '$SetLengthR': i => { const n = Math.trunc(S.st[0]), x = S.ts[0]; S.ts[0] = x.slice(Math.max(x.length - n, 0)).padStart(n); return i + 1; }, '$SetLengthC': i => { const n = Math.trunc(S.st[0]); let x = S.ts[0].slice(0, n); while (x.length < n) x = x.length % 2 ? ' ' + x : x + ' '; S.ts[0] = x; return i + 1; },
      '$IntToStr': i => { S.tpush(String(Math.trunc(S.pop()))); return i + 1; }, '$IntToStrEnh': i => { const f = S.tpop(), n = parseInt(f.slice(1)); S.tpush(String(Math.trunc(S.pop())).padStart(n, f[0])); return i + 1; }, '$StrToFloat': i => { const x = S.tpop().trim(); S.push(/^-?\d+(\.\d+)?$/.test(x) ? parseFloat(x) : -1); return i + 1; },
    };
    for (const w of b.w) {
      const u = w.toLowerCase();
      if (w[0] === '"') { const x = w.slice(1, -1); O.push(i => { S.tpush(x); return i + 1; }); }
      else if (u === '{if}') { spr.push([O.length]); O.push(null); }
      else if (u === '{else}') { const s = spr[spr.length - 1], hier = O.length; O.push(null); s.push(hier); O[s[0]] = i => S.st[0] !== 0 ? i + 1 : hier + 1; }
      else if (u === '{endif}') { const s = spr.pop(), ziel = O.length; if (s.length === 1) O[s[0]] = i => S.st[0] !== 0 ? i + 1 : ziel; else O[s[1]] = () => ziel; }
      else if (w[0] === '(') O.push(this.benannt(w, b.name));
      else if (RECHNEN[w] && Object.prototype.hasOwnProperty.call(RECHNEN, w)) O.push(RECHNEN[w]);
      else if (/^l\d$/.test(w)) { const k = +w[1]; O.push(i => { S.push(S.reg[k]); return i + 1; }); }
      else if (/^s\d$/.test(w)) { const k = +w[1]; O.push(i => { S.reg[k] = S.st[0]; return i + 1; }); }
      else if (/^-?(\d+\.?\d*|\.\d+)$/.test(w)) { const x = parseFloat(w); O.push(i => { S.push(x); return i + 1; }); }
      else this.fehler.push(`${b.name}: unbekanntes Wort ${w}`);
    }
    if (spr.length) this.fehler.push(`${b.name}: {if} ohne {endif}`);
    return O;
  }
  benannt(w, datei) {
    const m = /^\((.)\.(.)\.(.+)\)$/.exec(w), S = this; if (!m) { this.fehler.push(`${datei}: ${w}`); return i => i + 1; }
    const a = (m[1] + m[2]).toUpperCase(), n = m[3], u = n.toLowerCase(), fehlt = t => { this.fehler.push(`${datei}: ${t} ${n} fehlt`); return i => i + 1; };
    if (a === 'LL' || a === 'SL') { const k = this.nr.get(u); if (k === undefined) return fehlt('Variable'); return a === 'LL' ? i => { S.push(S.v[k]); return i + 1; } : i => { S.v[k] = S.st[0]; return i + 1; }; }
    if (a === 'L$' || a === 'S$') { const k = this.tnr.get(u); if (k === undefined) return fehlt('Text'); return a === 'L$' ? i => { S.tpush(S.t[k]); return i + 1; } : i => { S.t[k] = S.ts[0]; return i + 1; }; }
    if (a === 'LS') { const sp = this.spiel; if (!(u in sp.sys)) return fehlt('Systemvariable'); return i => { S.push(sp.sys[u]); return i + 1; }; }
    if (a === 'CL') { const x = this.k.fest[u]; if (x === undefined) return fehlt('Festwert'); return i => { S.push(x); return i + 1; }; }
    if (a === 'FL') { const p = this.k.kurven[u]; if (!p) return fehlt('Kennlinie'); return i => { S.st[0] = kurve(p, S.st[0]); return i + 1; }; }
    if (a === 'ML') { const b = this.bl.get('macro:' + u); if (!b) return fehlt('Makro'); return i => { S.lauf(b.ops); return i + 1; }; }
    if (a === 'MV') { const f = this.spiel.makro[u]; if (!f) return fehlt('Systemmakro'); return i => { f(S); return i + 1; }; }
    if (a === 'TL') return i => { S.spiel.klang(n, null); return i + 1; };
    if (a === 'TF') return i => { S.spiel.klang(n, S.tpop()); return i + 1; };
    return fehlt('Befehl');
  }
  lauf(ops) { let i = 0, z = 0; const n = ops.length; while (i < n) { i = ops[i](i); z++; } this.schritte += z; }
  block(kopf) { const b = this.bl.get(kopf.toLowerCase()); if (!b) return false; this.lauf(b.ops); return true; }
  ausloeser(n) { return this.block('trigger:' + n); }
}
