"""Alle Bilder des Vito: Lackierungen (OVR neu/alt, Einfarbig), Leuchten, Reifen, Kennzeichen … – alles selbst gezeichnet."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import form as F

LS = '/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'
CA = '/usr/share/fonts/truetype/crosextra/Carlito-%s.ttf'
INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'


def schrift(name, h): return ImageFont.truetype(name, max(1, int(round(h))))


# ---------------------------------------------------------------- Bildfeld der Lackierung (4096 × 4096)
G = 4096
K = G / 5.44                               # Bildpunkte je Meter an den Seiten
YL, YR = 2.64, -2.80                       # vordere/hintere Grenze der Seitenstreifen
ZO = 1.80                                  # obere Grenze
V_L, V_R, V_H = 0, 1240, 2490              # Bildzeilen: links, rechts, Heck/Haube/Dach
U_M, U_D, KD = 1470, 2210, 400.0           # Haube bei u = 1470, Dach bei u = 2210 (400 Bildpunkte je Meter)
U_F, V_F = 2230, 3120                      # Stoßfänger vorn, von vorn gesehen (x nach rechts, z nach unten)


def feld_links(P): return np.c_[(YL - P[:, 1]) * K, V_L + (ZO - P[:, 2]) * K]
def feld_rechts(P): return np.c_[(P[:, 1] - YR) * K, V_R + (ZO - P[:, 2]) * K]
def feld_heck(P): return np.c_[(P[:, 0] + .96) * K, V_H + (ZO - P[:, 2]) * K]
def feld_front(P): return np.c_[U_F + (P[:, 0] + .98) * K, V_F + (.95 - P[:, 2]) * K]
def feld_haube(P): return np.c_[U_M + (2.56 - P[:, 1]) * K, V_H + (.87 - P[:, 0]) * K]
def feld_dach(P): return np.c_[U_D + (.95 - P[:, 1]) * KD, V_H + (.75 - P[:, 0]) * KD]


def lack_uv(art):
    """Funktion für Netz.uv: art = 's' (Seite, je nach Vorzeichen von x), 'h' Heck, 'm' Haube, 'd' Dach."""
    def f(P, N):
        if art == 's': return np.where(P[:, :1] < 0, feld_links(P), feld_rechts(P)) / G
        return {'h': feld_heck, 'm': feld_haube, 'd': feld_dach, 'v': feld_front}[art](P) / G
    return f


CREME, BLAU, GRUEN, WEISS = (226, 217, 184), (36, 80, 158), (18, 128, 62), (244, 245, 243)


def ovr_logo(h, tanne=GRUEN, text=BLAU, pfeil=GRUEN):
    """OVR-Zeichen: halbe Tanne, kursive Buchstaben, Strich mit Pfeil. h = Höhe der Buchstaben in Bildpunkten. RGBA."""
    s = 4; e = h * s; W, H = int(3.95 * e), int(1.55 * e); im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gl = 1.12 * e
    p = lambda x, y: ((x + .08) * e, gl - y * e); lagen = []
    def lage(): m = Image.new('L', (W, H), 0); lagen.append(m); return m, ImageDraw.Draw(m)
    # Buchstaben
    ft = schrift(LS % 'BoldItalic', e * 1.0 / .729 * 1.0); m = Image.new('L', (int(3.4 * e), H), 0); d = ImageDraw.Draw(m); d.text((.1 * e, gl), 'OVR', font=ft, fill=255, anchor='ls'); bb = m.getbbox(); m = m.crop(bb).resize((int(2.26 * e), bb[3] - bb[1]), Image.LANCZOS); t = Image.new('L', (W, H), 0); t.paste(m, (int(p(.72, 0)[0]), bb[1]))
    im.paste(Image.new('RGBA', (W, H), text + (255,)), (0, 0), t)
    # Tanne: rechts gerade abgeschnitten, links gezackt
    m, d = lage(); n = 5; pts = [(.69, 1.02)]
    for i in range(n): y0 = 1.02 - (i + 1) * 1.0 / n; b = .16 + .44 * (i + 1) / n; pts += [(.69 - b, y0 + .045), (.69 - b * .60, y0 + .020)] if i < n - 1 else [(.69 - b, y0)]
    pts += [(.69, .02)]; d.polygon([p(x + .0 * y, y) for x, y in pts], fill=255); im.paste(Image.new('RGBA', (W, H), tanne + (255,)), (0, 0), m)
    # Strich und Pfeil
    m, d = lage(); d.polygon([p(-.02, -.12), p(3.02, -.12), p(3.02, -.26), p(-.02, -.26)], fill=255); a, b = np.array([3.00, -.19]), np.array([3.60, .80]); r = (b - a) / np.linalg.norm(b - a); q = np.array([-r[1], r[0]]); w = .072
    d.polygon([p(*(a - q * w)), p(*(b - q * w)), p(*(b + q * w)), p(*(a + q * w))], fill=255); d.ellipse([p(3.00 - .07, -.12)[0], p(0, -.12)[1], p(3.00 + .07, -.26)[0], p(0, -.26)[1]], fill=255); d.polygon([p(*(b + r * .30)), p(*(b - r * .06 - q * .19)), p(*(b - r * .06 + q * .19))], fill=255); im.paste(Image.new('RGBA', (W, H), pfeil + (255,)), (0, 0), m)
    return im.resize((W // s, H // s), Image.LANCZOS)


def _tafel(farbe, alpha): return Image.new('RGBA', (G, G), farbe + (alpha,))


def _male(im, form, farbe):
    """Vieleck mit weichen Kanten auf das Bild; Alphawert (Spiegelung) bleibt."""
    x = [p[0] for p in form]; y = [p[1] for p in form]; x0, y0, x1, y1 = max(0, int(min(x)) - 2), max(0, int(min(y)) - 2), min(im.width, int(max(x)) + 3), min(im.height, int(max(y)) + 3)
    if x1 <= x0 or y1 <= y0: return
    s = 4; m = Image.new('L', ((x1 - x0) * s, (y1 - y0) * s), 0); ImageDraw.Draw(m).polygon([((a - x0) * s, (b - y0) * s) for a, b in form], fill=255); m = m.resize((x1 - x0, y1 - y0), Image.BOX); _farbe(im, m, farbe, x0, y0)


def _farbe(im, maske, farbe, x0, y0):
    teil = im.crop((x0, y0, x0 + maske.width, y0 + maske.height)); a = teil.getchannel('A'); rgb = teil.convert('RGB'); rgb.paste(Image.new('RGB', maske.size, farbe), (0, 0), maske); rgb.putalpha(a); im.paste(rgb, (x0, y0))


def _setze(im, bild, x, y):
    """RGBA-Bild auf die Lackierung legen (Mitte bei x, y), Spiegelwert bleibt."""
    x0, y0 = int(round(x - bild.width / 2)), int(round(y - bild.height / 2)); teil = im.crop((x0, y0, x0 + bild.width, y0 + bild.height)); a = teil.getchannel('A'); rgb = teil.convert('RGB'); rgb.paste(bild.convert('RGB'), (0, 0), bild.getchannel('A')); rgb.putalpha(a); im.paste(rgb, (x0, y0))


def text_bild(t, name, h, farbe, breite=None, abstand=0):
    s = 3; ft = schrift(name, h * s); b = ft.getbbox(t); w = b[2] - b[0] + abstand * s * (len(t) - 1); im = Image.new('L', (int(w + 8), int(b[3] - b[1] + 8)), 0); d = ImageDraw.Draw(im); x = 4 - b[0]
    if abstand:
        for c in t: d.text((x, 4 - b[1]), c, font=ft, fill=255); x += d.textlength(c, font=ft) + abstand * s
    else: d.text((x, 4 - b[1]), t, font=ft, fill=255)
    w2 = int(im.width / s) if breite is None else int(breite); im = im.resize((w2, max(1, im.height // s)), Image.LANCZOS); o = Image.new('RGBA', im.size, farbe + (0,)); o.putalpha(im); return o


ZB0, ZB1, ZG0, ZG1 = .492, .516, .516, .590           # Blau bis ZB0, Cremestreifen, Grün ZG0…ZG1
ZB1 = .514


def _firmenblock(farbe=WEISS):
    """Kleines weißes Zeichen mit Firmenname für die vordere Tür."""
    im = Image.new('RGBA', (400, 170), farbe + (0,)); l = ovr_logo(52, farbe, farbe, farbe); im.alpha_composite(l, (200 - l.width // 2, 0)); y = 86
    for t, h in (('Omnibus-Verkehr Rennsteig GmbH', 19), ('Betriebshof Lichtentanne', 17), ('Rufbus · Bürgerbus · Linienverkehr', 17)): b = text_bild(t, LS % 'Bold', h, farbe); im.alpha_composite(b, (200 - b.width // 2, y)); y += h + 6
    return im


def _dachlinie(im, links, farbe, d0=.018, d1=.044):
    """Linie dicht unter der Dachkante entlang der ganzen Seite."""
    y = np.linspace(1.10, -2.47, 120); z = F.holm(y)[:, 1]; w = lambda d: np.c_[(YL - y) * K if links else (y - YR) * K, (V_L if links else V_R) + (ZO - (z - d)) * K]; a, b = w(d0), w(d1); _male(im, [tuple(q) for q in np.r_[a, b[::-1]]], farbe)


KUNSTSTOFF, KS_GLANZ = (69, 70, 72), 9         # genarbter grauer Kunststoff der unlackierten Stoßfänger


def _stoss_grau(im):
    """Stoßfänger vorn, hinten und seitlich hinten in unlackiertem Kunststoff."""
    import umriss as U
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m); d.rectangle([U_F - 8, V_F - 8, U_F + 1.96 * K + 8, V_F + .80 * K], fill=255); d.rectangle([0, V_H + (ZO - .7255) * K, 1.92 * K, V_R + V_H - 1], fill=255); k = np.asarray(U.KLAPPE_INNEN.exterior.coords); ks = [((a + .96) * K, V_H + (ZO - b) * K) for a, b in k]; d.polygon(ks, fill=0); d.polygon([((.96 - a) * K, V_H + (ZO - b) * K) for a, b in k], fill=0)
    p = np.r_[U.NAHT_H, [(-1.80, .10), (-2.80, .10), (-2.80, .725)]]; d.polygon([((YL - a) * K, V_L + (ZO - b) * K) for a, b in p], fill=255); d.polygon([((a - YR) * K, V_R + (ZO - b) * K) for a, b in p], fill=255); im.paste(KUNSTSTOFF + (KS_GLANZ,), (0, 0), m)


def lackierung(art='ovr_neu', nummer='612'):
    """Lackierung als 4096er-Bild. Alpha = Stärke der Spiegelung."""
    if art == 'ovr_modern': import lackmodern; return lackmodern.bild(nummer)
    if art.startswith('uni:'):
        r, g, b, a = (int(v) for v in art[4:].split(',')); return _tafel((r, g, b), a)
    im = _tafel(CREME, 40)
    for links in (True, False):
        v0 = V_L if links else V_R; X = (lambda y: (YL - y) * K) if links else (lambda y: (y - YR) * K); Zv = lambda z, v0=v0: v0 + (ZO - z) * K; s = 1 if links else -1
        band = lambda y0, y1, z0, z1, f, sch0=0, sch1=0: _male(im, [(X(y0 + sch0 / 2 * s * 1), Zv(z1)), (X(y1 + sch1 / 2 * s), Zv(z1)), (X(y1 - sch1 / 2 * s), Zv(z0)), (X(y0 - sch0 / 2 * s), Zv(z0))], f)
        ym = -.44
        if art == 'ovr_neu':
            band(2.64, -2.80, .158, ZB0, BLAU); band(2.64, -2.80, ZG0, ZG1, GRUEN)
            # Schild mit Zeichen im Band: schräge Enden (kippen auf beiden Seiten nach rechts wie beim Vorbild)
            h = .118 * K; l = ovr_logo(h, GRUEN, WEISS, GRUEN); br = l.width / K / 2 + .035; sl = .055; f0, f1 = (ym + br, ym - br) if links else (ym - br, ym + br); q = lambda y: X(y)
            _male(im, [(q(f0) + sl * K * .5, Zv(ZG1)), (q(f1) + sl * K * .5, Zv(ZG1)), (q(f1) - sl * K * .5, Zv(.30)), (q(f0) - sl * K * .5, Zv(.30))], BLAU); _setze(im, l, q(ym), Zv(.468))
            fb = _firmenblock(); fb = fb.resize((int(.40 * K), int(.40 * K * 170 / 400)), Image.LANCZOS); _setze(im, fb, X(.72), Zv(.385)); _dachlinie(im, links, BLAU)
        elif art == 'ovr_alt':
            z0, z1 = .420, .600; h = .100 * K; l = ovr_logo(h); br = l.width / K / 2 + .03; sl = .06 * K; q = lambda y: X(y); a0, a1 = (2.64, ym + br) if links else (ym + br, 2.64)
            if links: _male(im, [(q(2.64), Zv(z1)), (q(ym + br) + sl / 2, Zv(z1)), (q(ym + br) - sl / 2, Zv(z0)), (q(2.64), Zv(z0))], BLAU); _male(im, [(q(ym - br) + sl / 2, Zv(z1)), (q(-2.8), Zv(z1)), (q(-2.8), Zv(z0)), (q(ym - br) - sl / 2, Zv(z0))], GRUEN)
            else: _male(im, [(q(ym + br) + sl / 2, Zv(z1)), (q(2.64), Zv(z1)), (q(2.64), Zv(z0)), (q(ym + br) - sl / 2, Zv(z0))], BLAU); _male(im, [(q(-2.8), Zv(z1)), (q(ym - br) + sl / 2, Zv(z1)), (q(ym - br) - sl / 2, Zv(z0)), (q(-2.8), Zv(z0))], GRUEN)
            _setze(im, l, q(ym), Zv(.520)); fb = _firmenblock(); fb = fb.resize((int(.37 * K), int(.37 * K * 170 / 400)), Image.LANCZOS); _setze(im, fb, X(.72), Zv(.510))
            y = np.linspace(2.0, -2.53, 90); z = F.c1(y); o = lambda d: np.c_[[X(v) for v in y], Zv(z + d)]; a, b = o(-.006), o(.008); _male(im, [tuple(w) for w in np.r_[a, b[::-1]]], (22, 24, 28))
        _setze(im, text_bild(nummer, LS % 'Bold', .052 * K, BLAU), X(1.09), Zv(.985)); _setze(im, text_bild(nummer, LS % 'Bold', .052 * K, BLAU), X(-2.27), Zv(1.045))
    # Heck
    X = lambda x: (x + .96) * K; Zv = lambda z: V_H + (ZO - z) * K
    def quer(z0, z1, f, x0=-.96, x1=.96): _male(im, [(X(x0), Zv(z1)), (X(x1), Zv(z1)), (X(x1), Zv(z0)), (X(x0), Zv(z0))], f)
    if art == 'ovr_neu': quer(.10, ZB0, BLAU); quer(ZG0, ZG1, GRUEN); _setze(im, ovr_logo(.070 * K, WEISS, WEISS, WEISS), X(-.50), Zv(.428))
    else: quer(.420, .600, GRUEN)
    if art == 'ovr_alt': _setze(im, ovr_logo(.075 * K, WEISS, WEISS, WEISS), X(-.52), Zv(.515))
    _setze(im, text_bild('Omnibusverkehr Rennsteig', LS % 'BoldItalic', .068 * K, BLAU), X(0), Zv(1.045)); _setze(im, text_bild(nummer, LS % 'Bold', .050 * K, BLAU), X(.60), Zv(1.045))
    # Haube: Zeichen von vorn lesbar (vorn = links im Bildfeld), aus Sicht des Betrachters links = rechte Fahrzeugseite
    l = ovr_logo(.088 * K).rotate(-90, expand=True); p = feld_haube(np.array([[.44, 2.10, 0.]]))[0]; _setze(im, l, p[0], p[1]); _stoss_grau(im); return im


# ---------------------------------------------------------------- Rückleuchte
def leuchte_uv(P, N): return np.c_[(np.abs(P[:, 0]) + .9 * (P[:, 1] + 2.72) - .745) / .40, (1.135 - P[:, 2]) / .43]


def rueckleuchte(an=False):
    """Feld der Rückleuchte (512 × 512): x außen rechts, oben Kappe. Muster aus feinen Linsen."""
    n = 1024; z = lambda v: int((1.135 - v) / .43 * n); a = np.zeros((n, n, 3), float); yy, xx = np.mgrid[0:n, 0:n]
    def feld(z1, z0, farbe): a[max(0, z(z1)):z(z0)] = farbe
    feld(1.2, 1.028, (104, 10, 14)); feld(1.0275, .879, (196, 22, 24)); feld(.8785, .8085, (214, 216, 214)); feld(.8080, .69, (128, 10, 14))
    # hellere Bänder im roten Feld
    for z1, z0 in ((1.020, .995), (.968, .940), (.914, .888)): r = slice(z(z1), z(z0)); a[r] = (226, 58, 54)
    lin = 1 + .10 * np.sin(xx * 2 * np.pi / 14) * (np.abs(np.sin(yy * np.pi / 22)) ** .4); a *= lin[..., None]
    # Trennung Blinker / Rückfahrlicht und dunkler Rückstrahler unten
    r = slice(z(.8785), z(.8085)); xm = int(.52 * n); a[r, xm - 5:xm + 5] = (120, 122, 122); a[r, xm + 5:] = a[r, xm + 5:] * [1.0, .93, .84]; u = slice(z(.806), z(.735)); w = (xx[u] < .40 * n + (yy[u] - z(.806)) * .5); b = a[u]; b[w] = (44, 14, 18); a[u] = b
    d = np.clip((xx / n - .02) / .06, 0, 1) * np.clip((1.0 - xx / n) / .05, 0, 1); a *= (.55 + .45 * d)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).resize((512, 512), Image.LANCZOS); im.putalpha(70); return im


# ---------------------------------------------------------------- Reifen, Radblende
def reifen_bild():
    """Reifen: Flankenschrift in der Seitenansicht; Bildfeld ±35 cm um die Radmitte."""
    n = 1024; im = Image.new('L', (n, n), 30); d = ImageDraw.Draw(im); c = n / 2; r = lambda m: m / .70 * n
    for m, h in ((.2300, 44), (.2330, 24), (.3010, 42), (.3035, 22), (.3180, 36)): d.ellipse([c - r(m), c - r(m), c + r(m), c + r(m)], outline=h, width=3)
    def bogen(t, m, h, start, f):
        ft = schrift(LS % 'Bold', r(h)); w = start
        for ch in t:
            b = Image.new('L', (140, 140), 0); ImageDraw.Draw(b).text((70, 70), ch, font=ft, fill=f, anchor='mm'); g = ft.getlength(ch) / r(m); w += g / 2; b = b.rotate(-math.degrees(w), Image.BICUBIC); im.paste(255 if f > 60 else f, (int(c + r(m) * math.sin(w) - 70), int(c - r(m) * math.cos(w) - 70)), b.point(lambda v: int(v * .30))); w += g / 2 + .012
    bogen('RENNSTEIG VAN', .262, .026, -.62, 200); bogen('225/55 R17 C 109/107 T', .262, .018, 2.35, 180); bogen('RENNSTEIG VAN', .262, .026, 1.0, 200); a = np.asarray(im).astype(float); rng = np.random.default_rng(4); a += rng.normal(0, 1.6, a.shape); return Image.fromarray(np.clip(np.stack([a, a, a * 1.03], -1), 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- Kennzeichen
def kennzeichen(text=None):
    """Grundplatte 520 × 110 mm mit Euro-Feld; text = feste Aufschrift (für die Ansicht) oder leer (OMSI schreibt das Kennzeichen)."""
    s = 2; W, H = 1024 * s, 216 * s; im = Image.new('RGB', (W, H), (238, 239, 236)); d = ImageDraw.Draw(im); d.rounded_rectangle([5 * s, 5 * s, W - 6 * s, H - 6 * s], 18 * s, outline=(20, 20, 22), width=7 * s); d.rounded_rectangle([5 * s, 5 * s, 96 * s, H - 6 * s], 18 * s, fill=(16, 54, 150)); d.rectangle([70 * s, 5 * s, 96 * s, H - 6 * s], fill=(16, 54, 150))
    for i in range(12):
        w = math.radians(30 * i); x, y = 51 * s + 27 * s * math.sin(w), 66 * s - 27 * s * math.cos(w); q = [(x + (5 if k % 2 == 0 else 2.1) * s * math.sin(math.pi * k / 5), y - (5 if k % 2 == 0 else 2.1) * s * math.cos(math.pi * k / 5)) for k in range(10)]; d.polygon(q, fill=(250, 215, 40))
    d.text((51 * s, 160 * s), 'D', font=schrift(LS % 'Bold', 62 * s), fill=(245, 245, 245), anchor='mm')
    if text:
        ft = schrift(CA % 'Bold', 196 * s); t = text.split(' ', 1); x = 118 * s; m = Image.new('L', (W, H), 0); e = ImageDraw.Draw(m); e.text((x, 176 * s), t[0], font=ft, fill=255, anchor='ls'); x += e.textlength(t[0], font=ft) + 14 * s
        for y, f in ((70, (150, 152, 150)), (140, (190, 160, 60))): d.ellipse([x, (y - 27) * s, x + 54 * s, (y + 27) * s], fill=f, outline=(110, 110, 108), width=3 * s)
        e.text((x + 66 * s, 176 * s), t[1], font=ft, fill=255, anchor='ls'); im.paste((18, 18, 20), (0, 0), m)
    return im.resize((1024, 216), Image.LANCZOS)


def schriftzuege():
    """Chromschriften für das Heck (1024 × 512, mit Alpha): Modellname und vier Motorbezeichnungen."""
    im = Image.new('RGBA', (1024, 512), (150, 153, 156, 0)); orte = {}
    def zeile(t, y, h, name, breite, ab=0):
        b = text_bild(t, name, h, (196, 199, 203), breite, ab); s = Image.new('RGBA', b.size, (60, 62, 66, 0)); s.putalpha(b.getchannel('A')); im.alpha_composite(s, (22, y + 3)); im.alpha_composite(b, (20, y)); orte[t] = (20 / 1024, y / 512, (24 + b.width) / 1024, (y + b.height + 4) / 512)
    zeile('VITO TOURER', 16, 76, INTER % 'SemiBold', 700, 6)
    for i, t in enumerate(('114 CDI', '116 CDI', '119 CDI', '124 CDI')): zeile(t, 112 + i * 98, 76, INTER % 'SemiBold', 400, 4)
    return im, orte
