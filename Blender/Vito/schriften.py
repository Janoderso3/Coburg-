"""Bitmap-Schriften für OMSI 2 (.oft + zwei 24-Bit-Bilder): Vito_Sans_32, Vito_Zahl_120, Vito_LED_16 und die Kennzeichenschrift Vito_Kennz_128."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from netz import rund, polys

INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
_B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'BR612', 'schrift'); DIN, PUNKT = os.path.join(_B, 'D-DIN-PRO-%s.otf'), os.path.join(_B, 'punktschrift.json')
ZEICHEN = ' ' + ''.join(bytes([i]).decode('cp1252', 'ignore') for i in [*range(33, 127), 0x80, 0x84, 0x85, 0x91, 0x92, 0x93, 0x94, 0x96, 0x97, *range(161, 173), *range(174, 256)])


# ---------------------------------------------------------------- Kennzeichenschrift: eigene Strichzeichnung nach Art der deutschen Schilder (Feld 100 × 158, Strich 21)
B_, H_, D_ = 95., 158., 21.


def _z(*p, r=0., zu=False):
    """Strichzug mit gerundeten Ecken (Mittellinie) in Strichdicke."""
    if zu: q = rund(list(p), r); return LineString([*map(tuple, q), tuple(q[0]), tuple(q[1])]).buffer(D_ / 2, cap_style='flat', join_style='mitre')
    rr = np.broadcast_to(r, len(p)); q = [p[0]]
    for i in range(1, len(p) - 1): q += [tuple(v) for v in _ecke(p[i - 1], p[i], p[i + 1], rr[i])]
    q.append(p[-1]); return LineString(q).buffer(D_ / 2, cap_style='flat', join_style='mitre', mitre_limit=3)


def _ecke(a, b, c, r, n=8):
    a, b, c = (np.asarray(v, float) for v in (a, b, c)); u, v = a - b, c - b; u /= np.linalg.norm(u); v /= np.linalg.norm(v); w = np.arccos(np.clip(u @ v, -1, 1))
    if r <= 0 or w > np.pi - .02: return [b]
    t = r / np.tan(w / 2); m = b + (u + v) / np.linalg.norm(u + v) * r / np.sin(w / 2); p, q = b + u * t - m, b + v * t - m; f = np.arccos(np.clip(p @ q / r / r, -1, 1)); return [m + (p * np.sin(f * (1 - s)) + q * np.sin(f * s)) / np.sin(f) for s in np.linspace(0, 1, n)]


def _kennzglyphen():
    h = D_ / 2; l, r, u, o, m = h, B_ - h, H_ - h, h, H_ / 2; R = 27; k = lambda *a: unary_union(a); s = lambda x: _z((x, 0), (x, H_)); q = lambda y, a=0, b=B_: _z((a, y), (b, y)); G = {}
    ring = _z((l, o), (r, o), (r, u), (l, u), r=R + 6, zu=True)
    G['A'] = k(Polygon([(0, H_), (34, 0), (61, 0), (B_, H_), (B_ - 23, H_), (47.5, 24), (23, H_)]), box(20, 98, B_ - 20, 98 + D_)); G['B'] = k(s(l), _z((0, o), (r - 6, o), (r - 6, m - 3), (0, m - 3), r=[0, R - 4, R - 4, 0]), _z((0, m - 3), (r, m - 3), (r, u), (0, u), r=[0, R, R, 0]))
    G['C'] = _z((r, 48), (r, o), (l, o), (l, u), (r, u), (r, H_ - 48), r=[0, R, R, R, R, 0]); G['D'] = k(s(l), _z((0, o), (r, o), (r, u), (0, u), r=[0, R + 8, R + 8, 0])); G['E'] = k(s(l), q(o), q(m, 0, B_ - 12), q(u)); G['F'] = k(s(l), q(o), q(m + 2, 0, B_ - 12)); G['G'] = k(_z((r, 46), (r, o), (l, o), (l, u), (r, u), (r, 88), r=[0, R, R, R, R, 0]), box(50, 84, B_, 84 + D_))
    G['H'] = k(s(l), s(r), q(m)); G['I'] = k(s(B_ / 2), q(h * .8, 20, B_ - 20), q(H_ - h * .8, 20, B_ - 20)); G['J'] = k(_z((l, H_ - 50), (l, u), (r - 4, u), (r - 4, 0), r=[0, R, R, 0]), box(30, 0, B_ - 4, D_ * .9)); G['K'] = k(s(l), Polygon([(B_ - 27, 0), (B_, 0), (42, 82), (18, 90), (18, 78)]), Polygon([(34, 74), (50, 58), (B_, H_), (B_ - 27, H_)])); G['L'] = k(s(l), q(u))
    G['M'] = k(s(l), s(r), Polygon([(0, 0), (24, 0), (B_ / 2, 62), (B_ - 24, 0), (B_, 0), (B_ / 2 + 9, 98), (B_ / 2 - 9, 98)])); G['N'] = k(s(l), s(r), Polygon([(0, 0), (24, 0), (B_, H_), (B_ - 24, H_)])); G['O'] = ring; G['P'] = k(s(l), _z((0, o), (r, o), (r, 86), (0, 86), r=[0, R, R, 0])); G['Q'] = k(ring, Polygon([(48, 112), (66, 100), (B_, 146), (B_ - 16, H_)]))
    G['R'] = k(G['P'], Polygon([(38, 90), (62, 90), (B_, H_), (B_ - 25, H_)])); G['S'] = _z((r, 44), (r, o), (l, o), (l, m), (r, m), (r, u), (l, u), (l, H_ - 44), r=[0, R, R, R, R, R, R, 0]); G['T'] = k(s(B_ / 2), q(o)); G['U'] = _z((l, 0), (l, u), (r, u), (r, 0), r=[0, R + 6, R + 6, 0]); G['V'] = Polygon([(0, 0), (23, 0), (B_ / 2, 122), (B_ - 23, 0), (B_, 0), (60, H_), (35, H_)])
    G['W'] = Polygon([(0, 0), (20, 0), (27, 112), (40, 34), (55, 34), (68, 112), (75, 0), (B_, 0), (82, H_), (60, H_), (47.5, 80), (35, H_), (13, H_)]); G['X'] = k(Polygon([(0, 0), (25, 0), (B_, H_), (B_ - 25, H_)]), Polygon([(B_ - 25, 0), (B_, 0), (25, H_), (0, H_)])); G['Y'] = k(Polygon([(0, 0), (24, 0), (B_ / 2, 62), (B_ - 24, 0), (B_, 0), (58, 92), (37, 92)]), box(37, 86, 58, H_)); G['Z'] = k(q(o), q(u), Polygon([(B_ - 27, 14), (B_, 14), (27, H_ - 14), (0, H_ - 14)]))
    b = 89.; r2 = b - h; g = lambda *a: unary_union(a); G['0'] = _z((l, o), (r2, o), (r2, u), (l, u), r=R + 10, zu=True); G['1'] = g(box(46, 0, 46 + D_, H_), Polygon([(46, 0), (60, 0), (60, 30), (16, 56), (16, 32)])); G['2'] = g(_z((l, 50), (l, o), (r2, o), (r2, 62), (14, H_ - 16), r=[0, R, R, 20, 0]), box(0, H_ - D_, b, H_)); G['3'] = g(_z((l, 42), (l, o), (r2 - 3, o), (r2 - 3, m - 4), (34, m - 4), r=[0, R, R, R - 4, 0]), _z((34, m - 4), (r2, m - 4), (r2, u), (l, u), (l, H_ - 44), r=[0, R, R, R, 0]))
    G['4'] = g(Polygon([(44, 0), (67, 0), (24, 100), (b, 100), (b, 100 + D_), (0, 100 + D_), (0, 100)]), box(50, 66, 50 + D_, H_)); G['5'] = g(box(8, 0, b - 6, D_), box(8, 0, 8 + D_, 78), _z((8, 66), (r2, 66), (r2, u), (l, u), (l, H_ - 42), r=[0, R + 4, R + 4, R, 0])); G['6'] = g(_z((l, 72), (r2, 72), (r2, u), (l, u), r=R, zu=True), _z((l, 104), (l, 74), (56, 0), r=[0, 60, 0])); G['7'] = g(box(0, 0, b, D_), Polygon([(b - 24, 12), (b, 12), (44, H_), (20, H_)])); G['8'] = g(_z((l + 4, o), (r2 - 4, o), (r2 - 4, m - 4), (l + 4, m - 4), r=R - 4, zu=True), _z((l, m - 4), (r2, m - 4), (r2, u), (l, u), r=R, zu=True))
    from shapely import affinity; G['9'] = affinity.scale(G['6'], -1, -1, origin=(b / 2, H_ / 2)); G['-'] = box(6, m - h, 44, m + h)
    for z, a in (('Ä', 'A'), ('Ö', 'O'), ('Ü', 'U')): G[z] = g(affinity.translate(affinity.scale(G[a], 1, .82, origin=(0, H_)), 0, 0), box(16, 0, 36, 18), box(B_ - 36, 0, B_ - 16, 18))
    return G


# ---------------------------------------------------------------- Ausgabe
def _oft(ordner, name, bild, maske, hoehe, abstand, felder):
    """Schriftdatei und Bilder schreiben. felder: (Zeichen, links, rechts, oben)."""
    maske.convert('RGB').save(os.path.join(ordner, name + '_a.bmp'), 'BMP'); f = name + '_a.bmp'
    if bild is not None: f = name + '_f.bmp'; bild.convert('RGB').save(os.path.join(ordner, f), 'BMP')
    z = ['Schrift fuer den Vito, eigene Bitmap', '', '[newfont]', name, f, name + '_a.bmp', str(hoehe), str(abstand), '']
    for c, l, r, o in felder: z += ['[char]', c, str(l), str(r), str(o), '']
    with open(os.path.join(ordner, name + '.oft'), 'wb') as d: d.write('\r\n'.join(z).encode('cp1252'))


def _setze(glyphen, hoehe, breite):
    """Glyphen (Zeichen, L-Bild gleicher Höhe) zeilenweise in ein Bild packen; rechts bleibt je eine leere Spalte."""
    x = y = 0; lage = []
    for c, g in glyphen:
        if x + g.width + 2 > breite: x = 0; y += hoehe + 1
        lage.append((c, g, x, y)); x += g.width + 2
    m = Image.new('L', (breite, y + hoehe), 0); [m.paste(g, (x, y)) for _, g, x, y in lage]; return m, [(c, x, x + g.width, y) for c, g, x, y in lage]


def umriss_schrift(ordner, name, datei, em, hoehe, zeichen, mitte=0., leer=None):
    """Glatte Schrift aus einer Umrissschrift; Zeilenmitte wie PIL-Anker 'm'."""
    f = ImageFont.truetype(datei, em * 4); a, d = f.getmetrics(); L = []
    for c in zeichen:
        b = max(1, round(f.getlength(c) / 4)); x0, _, x1, _ = f.getbbox(c); q = Image.new('L', (b * 4, hoehe * 4), 0); ImageDraw.Draw(q).text((0, (hoehe / 2 + mitte) * 4 - (a + d) / 2 + a), c, fill=255, font=f, anchor='ls'); L.append((c, q.resize((b, hoehe), Image.LANCZOS)))
    m, felder = _setze(L, hoehe, 512 if hoehe < 64 else 1024); _oft(ordner, name, None, m, hoehe, 0 if leer is None else leer, felder); return {c: g.width for c, g in L}


def led_schrift(ordner, name='Vito_LED_16', art='normal'):
    """Punktschrift 16 hoch, ein Bildpunkt = eine LED. Grundzeichen aus der Punktschrift des Baukastens (13 hoch, 3 Unterlänge), der Rest gerastert."""
    tab = json.load(open(PUNKT, encoding='utf-8'))[art]; f = ImageFont.truetype(DIN % '700-Bold', 17); L = []
    for c in ZEICHEN:
        if c == ' ': L.append((c, Image.new('L', (4, 16), 0))); continue
        if c in tab:
            a = np.array([[p == '#' for p in z] for z in tab[c].split('|')], np.uint8) * 255
            if a[:3].any(): r = a[3:16]; a = np.concatenate([a[:2], r[:1] * 0, r[:3], r[4:7], r[8:10], r[11:13], a[16:19]])[:16]           # Ä Ö Ü: Punkte oben, Buchstabe etwas niedriger
            else: a = a[3:19]
        else:
            x0, y0, x1, y1 = f.getbbox(c, anchor='ls'); q = Image.new('L', (max(x1 - x0, 1) + 4, 16), 0); d = ImageDraw.Draw(q); d.fontmode = '1'; d.text((2 - x0, 13), c, fill=255, font=f, anchor='ls'); a = np.asarray(q)
        k = np.flatnonzero(a.max(0)); a = a[:, k[0]:k[-1] + 1] if len(k) else np.zeros((16, 3), np.uint8); L.append((c, Image.fromarray(a.astype(np.uint8))))
    m, felder = _setze(L, 16, 512); _oft(ordner, name, None, m, 16, 1, felder); return {c: g.width for c, g in L}


ENG = .87                                  # achtstellige Kennzeichen passen nur in Engschrift auf 520 mm


def kennz_schrift(ordner, name='Vito_Kennz_128'):
    """Kennzeichen: schwarze Zeichen, „_“ = Lücke mit Prüfplakette und Siegel; Farbe kommt aus dem Bild."""
    G = _kennzglyphen(); n, ss = 128, 4; k = n * ss / H_ * .985; L, F = [], []
    def glyph(form, breite):
        q = Image.new('L', (round(breite * k), n * ss), 0); d = ImageDraw.Draw(q)
        for p in polys(form):
            d.polygon([(x * k, y * k + 2) for x, y in p.exterior.coords], fill=255); [d.polygon([(x * k, y * k + 2) for x, y in i.coords], fill=0) for i in p.interiors]
        return q.resize((round(breite * k / ss * ENG), n), Image.LANCZOS)
    b = {**{c: B_ for c in G}, **{c: 89. for c in '0123456789'}, '-': 50.}; L.append((' ', Image.new('L', (22, n), 0))); L += [(c, glyph(g, b[c])) for c, g in sorted(G.items())]; s = Image.new('L', (76 * ss, n * ss), 0); sf = Image.new('RGB', s.size, (0, 0, 0)); d, e = ImageDraw.Draw(s), ImageDraw.Draw(sf); c = 38 * ss
    for y, r, art in ((30, 27, 0), (94, 31, 1)):
        d.ellipse([c - r * ss, (y - r) * ss, c + r * ss, (y + r) * ss], fill=255); f = (246, 205, 30) if art == 0 else (214, 217, 216); e.ellipse([c - (r + 1) * ss, (y - r - 1) * ss, c + (r + 1) * ss, (y + r + 1) * ss], fill=f); e.ellipse([c - r * ss, (y - r) * ss, c + r * ss, (y + r) * ss], outline=(30, 30, 30), width=ss * 2)
        if art == 0:
            e.ellipse([c - 12 * ss, (y - 12) * ss, c + 12 * ss, (y + 12) * ss], outline=(30, 30, 30), width=ss); e.text((c, y * ss), '27', font=ImageFont.truetype(INTER % 'Bold', 16 * ss), fill=(20, 20, 20), anchor='mm')
            for i in range(12): a = np.radians(30 * i); e.text((c + 19 * ss * np.sin(a), (y - 19 * np.cos(a)) * ss), str(12 - i if i else 12), font=ImageFont.truetype(INTER % 'SemiBold', 7 * ss), fill=(20, 20, 20), anchor='mm')
        else:
            e.polygon([(c - 11 * ss, (y - 13) * ss), (c + 11 * ss, (y - 13) * ss), (c + 11 * ss, (y + 4) * ss), (c, (y + 16) * ss), (c - 11 * ss, (y + 4) * ss)], fill=(40, 80, 160), outline=(30, 30, 30))
            for i in range(4): e.polygon([(c - 11 * ss, (y - 13 + i * 6) * ss), (c + 11 * ss, (y - 16 + i * 6) * ss), (c + 11 * ss, (y - 13 + i * 6) * ss), (c - 11 * ss, (y - 10 + i * 6) * ss)], fill=(235, 238, 240) if i % 2 == 0 else (196, 34, 40))
            e.arc([c - 25 * ss, (y - 25) * ss, c + 25 * ss, (y + 25) * ss], 0, 360, fill=(90, 94, 96), width=ss)
    L.append(('_', s.resize((76, n), Image.LANCZOS))); m, felder = _setze(L, n, 1024); bild = Image.new('RGB', m.size, (16, 16, 18)); x, y = next((l, o) for c_, l, r, o in felder if c_ == '_'); bild.paste(sf.resize((76, n), Image.LANCZOS), (x, y)); _oft(ordner, name, bild, m, n, 9, felder); return {c_: g.width for c_, g in L}


def alle(ordner):
    """Alle vier Schriften schreiben; liefert Name → Zeichenbreiten."""
    os.makedirs(ordner, exist_ok=True); return {'Vito_Sans_32': umriss_schrift(ordner, 'Vito_Sans_32', INTER % 'SemiBold', 20, 32, ZEICHEN), 'Vito_Zahl_120': umriss_schrift(ordner, 'Vito_Zahl_120', INTER % 'SemiBold', 105, 120, ' 0123456789-,.'), 'Vito_LED_16': led_schrift(ordner), 'Vito_Kennz_128': kennz_schrift(ordner)}


if __name__ == '__main__':
    import sys
    print({k: len(v) for k, v in alle(sys.argv[1]).items()})
