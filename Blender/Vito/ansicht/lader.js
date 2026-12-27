// Lädt die gepackte Datei (packe.py): Netze, Texte, Schriften und Bilder.
import * as T from 'three';
import { liesSchrift, liesBmp } from './modell.js';
const cp = new TextDecoder('windows-1252');

async function hole(url, bytes, melde) {
  const r = await fetch(url); if (!r.ok) throw new Error('Datei nicht gefunden: ' + url); if (!r.body || !r.body.getReader) return new Uint8Array(await r.arrayBuffer());
  const l = r.body.getReader(), t = []; let n = 0; for (;;) { const { done, value } = await l.read(); if (done) break; t.push(value); n += value.length; melde(Math.min(n / bytes, 1)); } const a = new Uint8Array(n); let o = 0; for (const x of t) { a.set(x, o); o += x.length; } return a;
}
const entpacke = async a => new Uint8Array(await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());

export async function lade(url, bytes, melde = () => {}) {
  const a = typeof url === 'string' ? await hole(url, bytes, melde) : new Uint8Array(url); if (cp.decode(a.subarray(0, 4)) !== 'VITO') throw new Error('Falsches Dateiformat'); const n = new DataView(a.buffer, a.byteOffset).getUint32(4, true), J = JSON.parse(new TextDecoder().decode(a.subarray(8, 8 + n))), o = 8 + n, D = {};
  for (const g of J.gruppen) { const r = await entpacke(a.subarray(o + g.o, o + g.o + g.l)); for (const [k, p, l] of g.dateien) D[k] = r.buffer.slice(r.byteOffset + p, r.byteOffset + p + l); }
  const texte = {}; for (const k in D) if (/\.(osc|txt|bus|cfg|hof|cti|oft)$/.test(k)) texte[k] = cp.decode(D[k]);
  const B = {}; await Promise.all(J.bilder.map(async ([k, p, l]) => {
    const im = new Image(); im.src = URL.createObjectURL(new Blob([a.subarray(o + p, o + p + l)], { type: 'image/webp' })); await im.decode(); const t = new T.Texture(im); t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 8; t.magFilter = T.LinearFilter; t.minFilter = T.LinearMipmapLinearFilter; t.needsUpdate = true; t.name = k; B[k] = t;
  }));
  const bild = n => { const t = B['texture/' + n] || B['texture/' + n.replace(/\.\w+$/, '.dds')]; if (!t) throw new Error('Textur fehlt: ' + n); return t; }, schriften = {};
  for (const k in texte) if (k.endsWith('.oft')) { const s = liesSchrift(texte[k], f => liesBmp(D['fonts/' + f.trim().toLowerCase()])); schriften[s.name] = s; }
  return { hol: n => { const d = D[n]; if (!d) throw new Error('Datei fehlt: ' + n); return d; }, texte, bild, B, schriften };
}
