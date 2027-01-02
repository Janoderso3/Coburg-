"""Bilder für den Citaro C2: Bezug, Boden, Lochblech, Scheiben, Bildschirme. Alles selbst gezeichnet."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import haut                                                          # setzt den Pfad zu den gemeinsamen Modulen
import schriften as VS
from schilder import _m as SA

F = lambda g, w='SemiBold': ImageFont.truetype(VS.INTER % w, int(g))
BLAU, HELL, ROT, GELB = (16, 42, 92), (238, 242, 247), (204, 32, 44), (255, 196, 0)


def loch(n=256, k=16):
    """Lochblech der Decke: feine Löcher im Versatz, kachelbar."""
    s = 4; im = Image.new('L', (n * s, n * s), 255); d = ImageDraw.Draw(im); a = n * s / k
    for i in range(-1, k + 1):
        for j in range(-1, k + 1): x, y = (i + .5 + .5 * (j % 2)) * a, (j + .5) * a; d.ellipse([x - a * .20, y - a * .20, x + a * .20, y + a * .20], fill=0)
    t = np.asarray(im.resize((n, n), Image.LANCZOS), float)[..., None] / 255; return Image.fromarray(np.clip(A_((112, 114, 115)) * (1 - t) + A_((214, 216, 215)) * t, 0, 255).astype(np.uint8))
A_ = lambda c: np.array(c, float)


def riffel(n=128):
    """Gummibelag der Rampe: kurze Noppen in wechselnder Richtung."""
    im = Image.new('RGB', (n * 4, n * 4), (36, 37, 39)); d = ImageDraw.Draw(im); a = n
    for i in range(4):
        for j in range(4): x, y = i * a + a / 2, j * a + a / 2; l, b = a * .34, a * .075; q = (x - l, y - b, x + l, y + b) if (i + j) % 2 else (x - b, y - l, x + b, y + l); d.rounded_rectangle(q, b, fill=(66, 68, 71))
    return im.resize((n, n), Image.LANCZOS)


def glas(f, a, n=16): return Image.new('RGBA', (n, n), (*f, int(255 * a)))
def punktglas(w=256, h=512):
    """Scheibe an den Türen mit Punktraster, das nach oben dünner wird. Bildhöhe = ganze Scheibe."""
    s = 2; im = Image.new('RGBA', (w * s, h * s), (190, 205, 205, 26)); d = ImageDraw.Draw(im); a = w * s / 16
    for j in range(int(h * s / a)):
        r = a * .30 * np.clip((j * a / (h * s) - .10) / .75, 0, 1) ** .7
        if r < .8: continue
        for i in range(16): x, y = (i + .5 + .5 * (j % 2)) * a % (w * s), (j + .5) * a; d.ellipse([x - r, y - r, x + r, y + r], fill=(236, 238, 238, 215))
    return im.resize((w, h), Image.LANCZOS)


def schirm(linie='2', ziel='Lauterer Höhe', halte=('Mohrenstraße', 'Lossaustraße', 'Callenberger Str.', 'Rodacher Straße'), text=True, w=1792, h=500):
    """Doppelbildschirm: links Linie, Ziel und die nächsten Halte, rechts groß der nächste Halt. Ohne text bleibt nur der Hintergrund."""
    im = Image.new('RGB', (w, h), (9, 12, 18)); d = ImageDraw.Draw(im); m = w // 2
    for x0 in (0, m): d.rectangle([x0 + 6, 6, x0 + m - 7, h - 7], fill=HELL)
    d.rectangle([6, 6, m - 7, 98], fill=BLAU); d.rectangle([m + 6, 6, w - 7, 98], fill=BLAU); d.text((m + 34, 52), 'Nächster Halt', fill=(255, 255, 255), font=F(46), anchor='lm'); d.line([(70, 150), (70, h - 46)], fill=BLAU, width=10)
    for i in range(4): y = 150 + i * 92; d.ellipse([70 - 18, y - 18, 70 + 18, y + 18], fill=(255, 255, 255) if i else ROT, outline=BLAU, width=7)
    d.rounded_rectangle([26, 20, 26 + 92, 84], 10, fill=ROT)
    if text:
        d.text((72, 52), linie, fill=(255, 255, 255), font=F(50, 'Bold'), anchor='mm'); d.text((142, 52), ziel, fill=(255, 255, 255), font=F(46), anchor='lm')
        for i, t in enumerate(halte): d.text((116, 150 + i * 92), t, fill=(20, 26, 36) if i == 0 else (74, 82, 96), font=F(48, 'Bold' if i == 0 else 'Medium'), anchor='lm')
        d.text((m + 34, 210), halte[0], fill=(16, 20, 28), font=F(84, 'Bold'), anchor='lm'); d.rounded_rectangle([m + 34, 330, m + 300, 440], 16, fill=ROT); d.text((m + 167, 385), 'STOP', fill=(255, 255, 255), font=F(66, 'Bold'), anchor='mm')
    return im


def entwerter():
    im = Image.new('RGB', (204, 138), (20, 92, 66)); d = ImageDraw.Draw(im); d.text((102, 42), 'Bitte', fill=(224, 255, 236), font=F(32), anchor='mm'); d.text((102, 92), 'entwerten', fill=(224, 255, 236), font=F(32), anchor='mm'); return im


def bilder(text=True):
    """Alle Bilder unter dem Namen aus stoffe.py."""
    return dict(c2_loch=loch(), c2_riffel=riffel(), c2_boden=SA.boden(), c2_sitz=SA.sitzstoff(), c2_punktglas=punktglas(), c2_schirm=schirm(text=text), c2_entwerter=entwerter(), c2_glas=glas((46, 56, 56), .50), c2_glasklar=glas((92, 108, 102), .16), c2_glastuer=glas((60, 70, 70), .34), c2_glasheck=glas((40, 46, 48), .58), c2_glasziel=glas((16, 20, 22), .34), c2_lampenglas=glas((226, 230, 235), .13), c2_acryl=glas((220, 228, 228), .12), c2_spiegel=Image.new('RGB', (16, 16), (150, 165, 180)))
