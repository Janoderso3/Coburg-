// Alstom-Zeichen wie auf der Zugfront (Foto ET 350, 1440 020): weißes Ringsymbol über dem weißen
// Schriftzug ALSTOM (mit normalem O). Quelle: Commons "Alstom logo.svg" (Pfade unverändert, nur umgefärbt).
// node alstom_zug.js eingabe.svg ausgabe.png hoehe_px
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [inp, out, hStr] = process.argv.slice(2);
  const H = parseInt(hStr || '600', 10);
  const src = fs.readFileSync(inp, 'utf8');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2400, height: 2400 } });
  await page.setContent(`<html><body style="margin:0;background:transparent">${src}</body></html>`);
  const info = await page.evaluate(() => {
    const svg = document.querySelector('svg');
    const paths = [...svg.querySelectorAll('path')];
    const rot = paths.filter(p => (p.getAttribute('fill') || '').toUpperCase() === '#DC3223');
    const blau = paths.filter(p => (p.getAttribute('fill') || '').toUpperCase() === '#1E3246');
    const bb = (els) => { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      for (const e of els) { const b = e.getBBox(); x0 = Math.min(x0, b.x); y0 = Math.min(y0, b.y);
        x1 = Math.max(x1, b.x + b.width); y1 = Math.max(y1, b.y + b.height); } return { x0, y0, x1, y1 }; };
    return { rot: rot.map(p => p.getAttribute('d')), blau: blau.map(p => p.getAttribute('d')),
             bbRot: bb(rot), bbBlau: bb(blau) };
  });
  // Schriftzeile: Buchstaben (blaue Pfade) + normales O an der Stelle des Ringsymbols
  const r = info.bbRot, t = info.bbBlau;
  const capH = t.y1 - t.y0;                       // Versalhöhe der Buchstaben
  const oCx = (r.x0 + r.x1) / 2, oCy = (t.y0 + t.y1) / 2;
  const oRx = capH * 0.47, oRy = capH * 0.5, sw = capH * 0.245;
  const symS = 1.15;                              // Symbolgröße relativ zur Schriftbreite
  const textW = Math.max(t.x1, r.x1) - t.x0;
  const symW = (r.x1 - r.x0), symH = (r.y1 - r.y0);
  const symScale = (textW * 0.95) / symW;         // Symbol so breit wie der Schriftzug (Fotos ET 350, 1440 020)
  const gap = capH * 0.70;
  const totalH = symH * symScale + gap + capH;
  const vb = `${t.x0 - capH * 0.2} ${-symH * symScale - gap - capH * 0.2} ${textW + capH * 0.4} ${totalH + capH * 0.4}`;
  const sym = info.rot.map(d => `<path fill="#fff" d="${d}"/>`).join('');
  const txt = info.blau.map(d => `<path fill="#fff" d="${d}"/>`).join('');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}">
    <g transform="translate(${t.x0 + textW / 2 - symW * symScale / 2 - r.x0 * symScale}, ${-symH * symScale - gap - r.y0 * symScale}) scale(${symScale})">${sym}</g>
    <g transform="translate(0, ${-t.y0})">
      <g>${txt}</g>
      <ellipse cx="${oCx}" cy="${oCy}" rx="${oRx}" ry="${oRy}" fill="none" stroke="#fff" stroke-width="${sw}"/>
    </g></svg>`;
  fs.writeFileSync(out.replace(/\.png$/, '.svg'), svg);
  const dataUrl = 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');
  await page.setContent(`<html><body style="margin:0;background:transparent"><img id="i" src="${dataUrl}" style="height:${H}px;display:block"></body></html>`);
  await page.waitForFunction(() => document.getElementById('i').complete);
  const bbox = await (await page.$('#i')).boundingBox();
  await page.screenshot({ path: out, omitBackground: true, clip: { x: 0, y: 0, width: Math.ceil(bbox.width), height: H } });
  console.log(out, Math.ceil(bbox.width), H);
  await browser.close();
})();
