"""Erzeugt eine 13 Punkte hohe, fette Schmalschrift für LCD-/LED-Zeilen aus einer Outline-Schrift (OFL)."""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image, ImageDraw, ImageFont
import numpy as np
src, out, sx, ppem = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
f = TTFont(src); gs = f.getGlyphSet(); cm = f.getBestCmap(); Z = "ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÜabcdefghijklmnopqrstuvwxyzäöüß0123456789 -.,:()/!+"
neu = {}
from fontTools.pens.recordingPen import DecomposingRecordingPen
for ch in Z:
    n = cm[ord(ch)]; p = TTGlyphPen(None); r = DecomposingRecordingPen(gs); gs[n].draw(r); r.replay(TransformPen(p, (sx, 0, 0, 1, 0, 0))); neu[n] = (p.glyph(), int(gs[n].width * sx))
for n, (g, w) in neu.items(): f["glyf"][n] = g; f["hmtx"][n] = (w, 0)
for t in ("fpgm", "prep", "cvt ", "hdmx", "VDMX", "LTSH", "gasp", "GSUB", "GPOS", "kern"):
    if t in f: del f[t]
f["maxp"].maxSizeOfInstructions = 0; f.save(out)
F = ImageFont.truetype(out, ppem, layout_engine=ImageFont.Layout.BASIC)
T = {}
for ch in Z:
    im = Image.new("1", (40, 40), 0); ImageDraw.Draw(im).text((8, 4), ch, font=F, fill=1); a = np.asarray(im)
    T[ch] = a
H = np.nonzero(T["H"].any(1))[0]; top, base = H[0], H[-1]; print("Versalhöhe", base - top + 1)
tab = {}
for ch, a in T.items():
    c = np.nonzero(a.any(0))[0]; b = a[top - 3:base + 4]
    tab[ch] = b[:, c[0]:c[-1] + 1] if len(c) else np.zeros((b.shape[0], 3), bool)
def zeile(s):
    M = [];
    for ch in s: M += [tab[ch], np.zeros((tab["H"].shape[0], 1), bool)]
    return np.concatenate(M, 1)
for s in sys.argv[5:]:
    m = zeile(s); print(s, m.shape)
    for r in m: print("".join("#" if q else "." for q in r))
import json; json.dump({k: ["".join("#" if q else "." for q in r) for r in v] for k, v in tab.items()}, open(out + ".json", "w"), ensure_ascii=False)
