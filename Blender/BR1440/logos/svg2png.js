// SVG -> PNG (transparent) mit Chromium: node svg2png.js eingabe.svg ausgabe.png hoehe_px
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
(async () => {
  const [inp, out, hStr] = process.argv.slice(2);
  const h = parseInt(hStr || '512', 10);
  const svg = fs.readFileSync(inp);
  const dataUrl = 'data:image/svg+xml;base64,' + svg.toString('base64');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 4096, height: h + 20 }, deviceScaleFactor: 1 });
  await page.setContent(`<html><body style="margin:0;background:transparent">
    <img id="i" src="${dataUrl}" style="height:${h}px;display:block"></body></html>`);
  await page.waitForFunction(() => document.getElementById('i').complete);
  const el = await page.$('#i');
  const bb = await el.boundingBox();
  await page.screenshot({ path: out, omitBackground: true, clip: { x: 0, y: 0, width: Math.ceil(bb.width), height: h } });
  console.log(path.basename(out), Math.ceil(bb.width), h);
  await browser.close();
})();
