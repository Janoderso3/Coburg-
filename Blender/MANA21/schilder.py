"""Bilder: Zielanzeigen aus Leuchtpunkten (bernsteinfarben, wie bei den SÜC-Wagen) und Kennzeichen CO-L 134."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import netz                                                    # setzt nichts, nur damit der Vito-Pfad steht
import schriften as VS

# Stadtlinien der SÜC im VGN: (Linie, Ziel). Zeile 0 = Anzeige im Lieferzustand
ZIELE = [('1402', 'Wüstenahorn'), ('1401', 'Klinikum'), ('1401', 'Neuses'), ('1402', 'Lauterer Höhe'), ('1403', 'Scheuerfeld'), ('1403', 'Dörfles-Esbach'), ('1405', 'Brandensteinsebene'), ('1406', 'Klinikum'), ('1406', 'Heimatring'), ('1406', 'Hirschfeld-Ring'), ('1408', 'Veste Coburg'), ('1410', 'Lauterer Höhe'),
         ('1410', 'Theaterplatz'), ('', 'Coburg ZOB'), ('', 'Betriebsfahrt'), ('', 'Bitte nicht einsteigen')]
ZEILEN = 16; assert len(ZIELE) == ZEILEN
P = 6                                                         # Bildpunkte je Leuchtpunkt
AN, AUS = np.array([255, 138, 14.]), np.array([26, 17, 9.])


def punkttext(t, h=14, breit=.80, fett=True, luecke=1):
    """Buchstaben auf Leuchtpunkte rastern: h Punkte Versalhöhe, breit = Verhältnis Breite zu Höhe gegenüber der Schrift. Rückgabe (19 Zeilen, B) mit 0/1."""
    H = 19; sp = []; f = ImageFont.truetype(VS.INTER % ('SemiBold' if fett else 'Medium'), 400); k = f.getbbox('H'); hh = k[3] - k[1]; s = h / hh
    for c in t:
        if c == ' ': sp.append(np.zeros((H, 4 if breit > .6 else 3), bool)); continue
        bb = f.getbbox(c); w = bb[2] - bb[0]; im = Image.new('L', (w, 700)); ImageDraw.Draw(im).text((-bb[0], 100), c, fill=255, font=f); B = max(2, int(round(w * s * breit))); y0 = 100 + k[1] - 2.02 / s; a = np.asarray(im.crop((0, int(y0), w, int(y0 + H / s))).resize((B * 4, H * 4), Image.BOX), float).reshape(H, 4, B, 4).mean((1, 3)) / 255
        sp += [a > min(.43, .62 * a.max()), np.zeros((H, luecke + (1 if breit > .72 else 0)), bool)]
    return np.concatenate(sp[:-1], 1) if sp else np.zeros((H, 1), bool)


def passend(t, platz, h=14):
    for b, f, l in ((.86, True, 1), (.78, True, 1), (.70, True, 1), (.62, False, 1), (.54, False, 1), (.46, False, 1)):
        q = punkttext(t, h, b, f, l)
        if q.shape[1] <= platz: return q
    return q


def matrix(feld):
    """Punktfeld → Bild mit runden Leuchtpunkten."""
    n, m = feld.shape; y, x = np.mgrid[0:P, 0:P]; k = np.clip(1.25 - np.hypot(x - (P - 1) / 2, y - (P - 1) / 2) / (P * .42), 0, 1) ** .8; q = np.where(feld[..., None], AN, AUS); return (np.repeat(np.repeat(q, P, 0), P, 1) * np.tile(k, (n, m))[..., None]).astype(np.uint8)


def setze(b, h, teile):
    f = np.zeros((h, b), bool)
    for x, q in teile: x = int(x); q = q[:h]; w = min(q.shape[1], b - x); f[:q.shape[0], x:x + w] |= q[:, :w]
    return f


def bilder():
    aus = {}; V, S_, N = [], [], []
    for l, z in ZIELE:
        b = 160; a = punkttext(l, 14, .70) if l else None; gr = a.shape[1] + 9 if a is not None else 0; t = passend(z, b - gr - 2); x = gr + ((b - gr - t.shape[1]) // 2 if a is None else min(8, (b - gr - t.shape[1]) // 2)); V.append(setze(b, 20, ([(2, a)] if a is not None else []) + [(x, t)]))
        b = 148; a = punkttext(l, 13, .66) if l else None; gr = a.shape[1] + 5 if a is not None else 0; t = passend(z, b - gr - 2, 13); S_.append(setze(b, 19, ([(1, a)] if a is not None else []) + [(gr + 1, t)])); N.append(setze(40, 19, [(max(0, (40 - a.shape[1]) // 2), a)] if a is not None else []))
    for k, q in (('ziel_vorn', V), ('ziel_seite', S_), ('ziel_nummer', N)): aus[k] = Image.fromarray(np.concatenate([matrix(f) for f in q], 0), 'RGB')
    aus['kennzeichen'] = kennzeichen(); aus['sitzstoff'] = sitzstoff(); aus['boden'] = boden(); return aus


def kennzeichen(t=('CO', 'L 134'), B=1040, H=220):
    """EU-Kennzeichen 520 × 110 mm."""
    G = VS._kennzglyphen(); im = Image.new('RGB', (B * 2, H * 2), (246, 246, 243)); d = ImageDraw.Draw(im); k = 2 * B / 520; mm = lambda *p: [(x * k, y * k) for x, y in p]; d.rounded_rectangle([2, 2, 2 * B - 3, 2 * H - 3], 20, outline=(10, 10, 10), width=int(2.6 * k)); d.rectangle([3.4 * k, 3.4 * k, 44 * k, 106.6 * k], fill=(18, 60, 158)); f = ImageFont.truetype(VS.INTER % 'Bold', int(26 * k)); d.text((23.5 * k, 84 * k), 'D', fill=(250, 250, 250), font=f, anchor='mm')
    for i in range(12): w = np.radians(30 * i); x, y = 23.5 + 13.5 * np.sin(w), 33 - 13.5 * np.cos(w); s = [(x + r * np.sin(q), y - r * np.cos(q)) for j in range(10) for q, r in [(np.pi * j / 5, 3.0 if j % 2 == 0 else 1.2)]]; d.polygon(mm(*s), fill=(250, 208, 20))
    def zeichne(c, x):
        g = G[c]; b = g.bounds; e = 75 / 158
        for p in (g.geoms if hasattr(g, 'geoms') else [g]):
            if p.geom_type != 'Polygon': continue
            d.polygon(mm(*[(x + (u - b[0]) * e, 17.5 + v * e) for u, v in p.exterior.coords]), fill=(12, 12, 12)); [d.polygon(mm(*[(x + (u - b[0]) * e, 17.5 + v * e) for u, v in r.coords]), fill=(246, 246, 243)) for r in p.interiors]
        return x + (b[2] - b[0]) * e + 7
    x = 68
    for c in t[0]: x = zeichne(c, x)
    for y, f in ((36, (28, 96, 172)), (74, (150, 150, 146))): d.ellipse([(x + 4) * k, (y - 14) * k, (x + 32) * k, (y + 14) * k], fill=f, outline=(60, 60, 60), width=3); d.ellipse([(x + 11) * k, (y - 7) * k, (x + 25) * k, (y + 7) * k], outline=(235, 235, 235), width=5)
    x += 46
    for c in t[1]: x = x + 16 if c == ' ' else zeichne(c, x)
    return im.resize((B, H), Image.LANCZOS)


def sitzstoff(n=1024, saat=7):
    """Sitzbezug: dunkles Blau mit gekritzelten Strichbündeln in Orange, Rot, Gelb, Hellblau und Grau. Kachelbar."""
    z = np.random.default_rng(saat); im = Image.new('RGB', (n, n), (22, 38, 82)); d = ImageDraw.Draw(im); F = [(214, 92, 44), (196, 52, 48), (206, 160, 62), (92, 138, 190), (128, 134, 150), (70, 104, 168), (170, 84, 120)]
    for _ in range(5200): x, y = z.integers(0, n, 2); w = z.uniform(0, 3.14); l = z.uniform(6, 20); c = z.choice([(16, 28, 66), (30, 50, 100), (26, 44, 92)]); d.line([(x, y), (x + l * np.cos(w), y + l * np.sin(w))], fill=tuple(int(v) for v in c), width=2)
    for _ in range(330):
        x, y = z.uniform(0, n, 2); w = z.uniform(0, np.pi); f = F[z.choice(len(F), p=[.27, .16, .17, .16, .09, .10, .05])]; k = z.integers(3, 8); l = z.uniform(26, 84); q = z.uniform(5, 11)
        for i in range(k):
            a = w + z.normal(0, .10); dx, dy = -np.sin(w) * q * (i - k / 2), np.cos(w) * q * (i - k / 2); L = l * z.uniform(.55, 1.0); p = [(x + dx + (t - .5) * L * np.cos(a) + z.normal(0, 1.2), y + dy + (t - .5) * L * np.sin(a) + z.normal(0, 1.2)) for t in np.linspace(0, 1, 5)]
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    if -90 < x + ox < n + 90 and -90 < y + oy < n + 90: d.line([(u + ox, v + oy) for u, v in p], fill=f, width=int(z.integers(2, 5)))
    a = np.asarray(im, float); r = z.normal(0, 5, (n, n, 1)); g = 4 * np.sin(np.arange(n) * np.pi / 2)[:, None, None]; return Image.fromarray(np.clip(a + r + g, 0, 255).astype(np.uint8))


def boden(n=512, saat=3):
    """Bodenbelag: dunkelgrauer Kunststoff mit feinen hellen und dunklen Einstreuungen."""
    z = np.random.default_rng(saat); a = np.full((n, n, 3), (86, 88, 91), float); a += z.normal(0, 5, (n, n, 1))
    for f, k in (((150, 152, 154), 2600), ((48, 49, 52), 2600), ((112, 124, 142), 900)): x, y = z.integers(0, n, (2, k)); a[y, x] = f; a[y, (x + 1) % n] = f
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
