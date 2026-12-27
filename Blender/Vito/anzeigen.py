"""Eigene Zeichnungen der Anzeigen: Ziffernblätter, Farbdisplay im Kombiinstrument, Mittelbildschirm, Fahrscheindrucker, Fahrschein,
LED-Maske und Sitzstoff. Alle veränderlichen Werte sind Textfelder (Tabelle TEXTE), die OMSI über [texttexture] einblendet."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from symbole import zeichne, SYMBOLE
from ausstattung import IVU

INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
_f = {}


def F(g, art='Medium'):
    k = (round(g), art)
    if k not in _f: _f[k] = ImageFont.truetype(INTER % art, k[0])
    return _f[k]


def verlauf(w, h, ecken):
    """Farbverlauf aus vier Eckfarben (lo, ro, lu, ru)."""
    e = np.array(ecken, float); u = np.linspace(0, 1, w)[None, :, None]; v = np.linspace(0, 1, h)[:, None, None]; q = (e[0] * (1 - u) + e[1] * u) * (1 - v) + (e[2] * (1 - u) + e[3] * u) * v; q = q + np.random.default_rng(1).uniform(-.5, .5, (h, w, 1)); return Image.fromarray(np.clip(q, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


class Blatt:
    """Zeichenfläche in Seiteneinheiten mit zweifacher Überabtastung."""
    def __init__(s, w, h, grund=(0, 0, 0), ss=2):
        s.w, s.h, s.ss = w, h, ss; s.b = grund.resize((w * ss, h * ss), Image.BICUBIC) if isinstance(grund, Image.Image) else Image.new('RGBA', (w * ss, h * ss), tuple(grund) + (255,)); s.d = ImageDraw.Draw(s.b, 'RGBA')

    def _k(s, *a): return [v * s.ss for v in a]

    def feld(s, x0, y0, x1, y1, r=0, farbe=None, rand=None, dicke=1):
        lage = Image.new('RGBA', s.b.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lage); d.rounded_rectangle(s._k(x0, y0, x1, y1), r * s.ss, fill=farbe, outline=rand, width=int(round(dicke * s.ss))); s.b.alpha_composite(lage); s.d = ImageDraw.Draw(s.b, 'RGBA')

    def linie(s, p, farbe, dicke=1): f = lambda d: d.line([(x * s.ss, y * s.ss) for x, y in p], fill=farbe, width=max(1, int(round(dicke * s.ss))), joint='curve'); s._lage(f) if len(farbe) > 3 and farbe[3] < 255 else f(s.d)

    def _lage(s, malen): q = Image.new('RGBA', s.b.size, (0, 0, 0, 0)); malen(ImageDraw.Draw(q)); s.b.alpha_composite(q); s.d = ImageDraw.Draw(s.b, 'RGBA')

    def kreis(s, x, y, r, farbe=None, rand=None, dicke=1):
        f = lambda d: d.ellipse(s._k(x - r, y - r, x + r, y + r), fill=farbe, outline=rand, width=max(1, int(round(dicke * s.ss))))
        s._lage(f) if any(c and len(c) > 3 and c[3] < 255 for c in (farbe, rand)) else f(s.d)

    def viel(s, p, farbe): f = lambda d: d.polygon([(x * s.ss, y * s.ss) for x, y in p], fill=farbe); s._lage(f) if len(farbe) > 3 and farbe[3] < 255 else f(s.d)

    def text(s, x, y, t, g, farbe=(240, 243, 246), art='Medium', anker='lm'): s.d.text((x * s.ss, y * s.ss), t, fill=farbe, font=F(g * s.ss, art), anchor=anker)

    def symbol(s, n, x, y, g, farbe=None, linie=1.): c, ops = SYMBOLE[n]; q = zeichne(ops, int(g * s.ss), 3, farbe or c, linie); s.b.alpha_composite(q, (int((x - g / 2) * s.ss), int((y - g / 2) * s.ss)))

    def fertig(s, w, h): return s.b.convert('RGB').resize((w, h), Image.LANCZOS)


def stern_bild(s, x, y, r, farbe=(225, 230, 236)):
    """Dreizackstern im Ring."""
    s.kreis(x, y, r, None, farbe, r * .075); q = r * .11
    for k in range(3):
        a = math.radians(-90 + 120 * k); b = [(x + r * .95 * math.cos(a), y + r * .95 * math.sin(a))]; s.viel([(x, y), (x + q * math.cos(a - math.pi / 3), y + q * math.sin(a - math.pi / 3)), b[0]], tuple(int(c * .78) for c in farbe)); s.viel([(x, y), (x + q * math.cos(a + math.pi / 3), y + q * math.sin(a + math.pi / 3)), b[0]], farbe)


# ---------------------------------------------------------------- Kombiinstrument
V_MAX, V_W0, V_W1 = 260, 218, -38           # Winkel in Grad, 0 = rechts, gegen den Uhrzeigersinn
N_MAX, N_W0, N_W1 = 6, 218, -38
KLEIN_W0, KLEIN_W1 = 152, 28                # Tank und Kühlwasser


def schraeg(s, x, y, t, g, farbe, art='SemiBold', neig=.20):
    """Text mit schräg gestellten Ziffern, mittig an (x, y)."""
    f = F(g * s.ss * 4, art); b = f.getbbox(t, anchor='mm'); w, h = b[2] - b[0] + 80, b[3] - b[1] + 80; q = Image.new('L', (w, h), 0); ImageDraw.Draw(q).text((w / 2, h / 2), t, fill=255, font=f, anchor='mm'); q = q.transform((w + int(h * neig), h), Image.AFFINE, (1, neig, -h * neig, 0, 1, 0), Image.BICUBIC); q = q.resize((max(1, q.width // 4), max(1, h // 4)), Image.LANCZOS); s.b.paste(Image.new('RGBA', q.size, tuple(farbe) + (255,)), (int(round(x * s.ss - q.width / 2)), int(round(y * s.ss - q.height / 2))), q); s.d = ImageDraw.Draw(s.b, 'RGBA')


def kombi():
    """Ziffernblätter, 2048 × 1024 Bildpunkte über 330 × 165 mm: weiße schräge Ziffern auf dunkelgrauem Grund."""
    W, H = 2048, 1024; m = W / .330; s = Blatt(W, H, (6, 6, 7), 1); X = lambda u, v: (W / 2 + u * m, H / 2 - (v - .020) * m)
    for i, (cu, mx, w0, w1) in enumerate(((-.100, V_MAX, V_W0, V_W1), (.100, N_MAX, N_W0, N_W1))):
        x, y = X(cu, -.0058); R = .0512 * m
        for k in range(60, 0, -1): r = R * k / 60; q = k / 60; g = 17 + 17 * np.exp(-((q - .30) / .34) ** 2) - 9 * max(q - .62, 0) / .38; s.kreis(x, y, r, (int(g), int(g), int(g + 2)))
        n = (52 if i == 0 else 30)
        for k in range(n + 1):
            t = k / n; a = math.radians(w0 + (w1 - w0) * t); gross = k % (4 if i == 0 else 5) == 0; r1 = R * (.885 if gross else .925); rot = i == 1 and t * mx >= 4.59; c = (226, 44, 34) if rot else (246, 247, 249) if gross else (196, 199, 204); s.linie([(x + R * .970 * math.cos(a), y - R * .970 * math.sin(a)), (x + r1 * math.cos(a), y - r1 * math.sin(a))], c, 7 if gross else 4)
            if gross: v = t * mx; q = .735 if i == 0 else .72; schraeg(s, x + R * q * math.cos(a), y - R * q * math.sin(a), f'{v:.0f}', 41 if i == 0 else 60, (247, 248, 250))
        schraeg(s, x, y - R * (.47 if i == 0 else .50), 'km/h' if i == 0 else '1/min', 25, (214, 217, 222), 'Medium')
        if i == 1: schraeg(s, x, y - R * .38, '×1000', 25, (214, 217, 222), 'Medium')
        # kleine Anzeige unten: links Tank, rechts Kühlwasser
        yk = y + .0335 * m; rk = .0168 * m; s.d.arc((x - rk, yk - rk, x + rk, yk + rk), -KLEIN_W0, -KLEIN_W1, fill=(206, 209, 214), width=3)
        for k in range(5):
            a = math.radians(KLEIN_W0 + (KLEIN_W1 - KLEIN_W0) * k / 4); r1 = rk * (.78 if k % 2 == 0 else .87); c = (226, 44, 34) if (i == 0 and k == 0) or (i == 1 and k == 4) else (236, 238, 241); s.linie([(x + rk * math.cos(a), yk - rk * math.sin(a)), (x + r1 * math.cos(a), yk - r1 * math.sin(a))], c, 5)
        schraeg(s, x - rk * 1.02, yk + 6, 'R' if i == 0 else '40', 21, (230, 233, 237), 'Medium'); schraeg(s, x + rk * 1.04, yk + 6, '1/1' if i == 0 else '120', 21, (230, 233, 237), 'Medium')
    return s.b.convert('RGB')


# ---------------------------------------------------------------- Farbdisplay zwischen den Instrumenten (Seite 380 × 550)
TW, TH = 380, 550
HELL, GRAU, DUNKEL = (240, 243, 246), (150, 157, 166), (70, 76, 84)


def horizont(w, h, oben=.0, linie=.66, glut=1.):
    """Dunkler Himmel, heller blauer Horizont, darunter ferne Berge."""
    y, x = np.mgrid[0:h, 0:w]; v = y / h; u = x / w - .5; S_ = lambda a, b, q: np.clip((q - a) / (b - a), 0, 1) ** 1.6; k = S_(oben, linie, v)[..., None]; f = (1 - k) * np.array([2, 5, 16.]) + k * np.array([22, 104, 208.]) * glut; g = np.exp(-((v - linie) / .050) ** 2 - (u / .42) ** 2)[..., None]; f = f + g * np.array([78, 108, 60.]) * glut
    berg = linie + .010 + .022 * np.abs(np.sin(x / w * 7.1 + .6)) * (.35 + 1.3 * np.abs(u)) + .008 * np.sin(x / w * 31); u_ = v > berg; t = np.clip((v - berg) / (1 - linie), 0, 1)[..., None]; f = np.where(u_[..., None], (1 - t) * np.array([16, 62, 134.]) * glut + t * np.array([3, 8, 22.]), f); f += np.random.default_rng(2).uniform(-.6, .6, (h, w, 1)); return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def tft_seiten():
    """0 aus, 1 Startbild, 2 Geschwindigkeit, 3 Reise, 4 Verbrauch und Reichweite, 5 Linie, 6 Türen."""
    Q = []; aus = Blatt(TW, TH, (2, 2, 3)); Q.append(aus); st = Blatt(TW, TH, verlauf(TW, TH, [(4, 6, 12), (4, 6, 12), (10, 22, 46), (8, 16, 36)])); stern_bild(st, TW / 2, 235, 92); st.text(TW / 2, 400, 'Vito', 44, HELL, 'Light', 'mm'); Q.append(st)
    def grund(linie=.74, glut=.62):
        s = Blatt(TW, TH, horizont(TW, TH, .12, linie, glut)); s.feld(0, 0, TW, 60, 0, (0, 0, 0, 255)); s.linie([(16, 115), (150, 115)], (120, 176, 232, 210), 2.5); s.linie([(230, 115), (364, 115)], (120, 176, 232, 210), 2.5); s.linie([(18, 478), (362, 478)], (120, 176, 232, 110), 2); return s
    s = grund(.66, .95); s.text(TW / 2, 318, 'km/h', 30, (196, 216, 238), 'Regular', 'mm'); s.symbol('k_tempo', 78, 392, 46, (120, 128, 138)); Q.append(s)
    s = grund(); s.text(24, 92, 'Ab Start', 27, HELL, 'SemiBold')
    for i, (a, b) in enumerate((('Strecke', 'km'), ('Fahrzeit', 'h'), ('Schnitt', 'km/h'), ('Verbrauch', 'l/100 km'))): y = 138 + i * 84; s.text(24, y, a, 23, GRAU, 'Regular'); s.text(356, y + 36, b, 21, GRAU, 'Regular', 'rm'); s.linie([(24, y + 62), (356, y + 62)], (36, 44, 56), 1.5)
    Q.append(s)
    s = grund(); s.text(24, 92, 'Reichweite', 27, HELL, 'SemiBold'); s.text(356, 174, 'km', 21, GRAU, 'Regular', 'rm')
    for i, (a, b) in enumerate((('Diesel', 'l'), ('AdBlue', '%'), ('Momentan', 'l/100 km'))): y = 222 + i * 84; s.text(24, y, a, 23, GRAU, 'Regular'); s.text(356, y + 36, b, 21, GRAU, 'Regular', 'rm'); s.linie([(24, y + 60), (356, y + 60)], (36, 44, 56), 1.5)
    Q.append(s)
    s = grund(); s.text(24, 92, 'Linie', 27, HELL, 'SemiBold'); s.text(24, 200, 'Nächster Halt', 23, GRAU, 'Regular'); s.text(24, 300, 'Ziel', 23, GRAU, 'Regular'); s.text(24, 404, 'Abweichung', 23, GRAU, 'Regular'); s.text(356, 404, 'min', 21, GRAU, 'Regular', 'rm'); Q.append(s)
    s = grund(.86, .45); s.text(24, 92, 'Türen', 27, HELL, 'SemiBold'); draufsicht(s, TW / 2, 278, .96); Q.append(s); return [q.fertig(512, 1024) for q in Q]


def draufsicht(s, x, y, k, farbe=(205, 212, 220)):
    """Fahrzeug von oben (Front oben), für die Türanzeige."""
    p = lambda a, b: (x + a * k, y + b * k); s.viel([p(-52, -120), p(-40, -150), p(40, -150), p(52, -120), p(54, 140), p(46, 152), p(-46, 152), p(-54, 140)], (44, 52, 64)); s.linie([p(-52, -120), p(-40, -150), p(40, -150), p(52, -120), p(54, 140), p(46, 152), p(-46, 152), p(-54, 140), p(-52, -120)], farbe, 2.5); s.viel([p(-44, -82), p(-36, -104), p(36, -104), p(44, -82), p(40, -58), p(-40, -58)], (16, 22, 32)); s.viel([p(-42, 140), p(-38, 122), p(38, 122), p(42, 140)], (16, 22, 32)); [s.linie([p(-54, v), p(54, v)], (90, 99, 112), 1.5) for v in (-46, 32)]


# ---------------------------------------------------------------- Mittelbildschirm (Seite 1024 × 384)
MW, MH = 1024, 384


def tiefblau(w, h, glut=1.):
    """Blauer Grund: oben fast schwarzblau, unten in der Mitte ein heller Schein."""
    y, x = np.mgrid[0:h, 0:w]; v = y / h; u = x / w - .5; f = np.array([7, 18, 52.]) * (1 - v[..., None]) + np.array([14, 58, 142.]) * v[..., None]; g = np.exp(-(((v - 1.02) / .42) ** 2) - (u / .30) ** 2)[..., None]; f = f + g * np.array([70, 116, 110.]) * glut; r = np.exp(-(((v - .95) / .75) ** 2) - (u / .62) ** 2)[..., None]; f = f + r * np.array([4, 34, 62.]) * glut; f *= (1 - .35 * np.clip(np.abs(u) * 2 - .55, 0, 1))[..., None]; f += np.random.default_rng(3).uniform(-.6, .6, (h, w, 1)); return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')


def mbux_seiten():
    """0 aus, 1 Startbild, 2 Startseite, 3 Radio, 4 Fahrzeug, 5 Karte, 6 Kamera-Rahmen, 7 Klima, 8 Linie. Tastenraster 8 × 6 Felder zu 128 × 64."""
    Q = [Blatt(MW, MH, (2, 2, 3))]; s = Blatt(MW, MH, verlauf(MW, MH, [(3, 5, 10), (3, 5, 10), (8, 20, 44), (8, 20, 44)])); stern_bild(s, MW / 2, 170, 86); s.text(MW / 2, 305, 'Mercedes-Benz', 26, HELL, 'Light', 'mm'); Q.append(s); blass = (176, 206, 238)
    def grund(titel=None, bild=None, glut=.45):
        s = Blatt(MW, MH, bild or tiefblau(MW, MH, glut)); s.viel([(0, 0), (112, 0), (92, 50), (0, 50)], (255, 255, 255, 34)); s.linie([(0, 50), (92, 50), (112, 0)], (150, 196, 240, 150), 1.5); s.symbol('home', 46, 25, 32, HELL)
        for x, n, g, f in ((40, 'minus', 26, None), (216, 'plus', 26, None), (808, 'minus', 26, None), (984, 'plus', 26, None), (434, 'luefter_minus', 32, blass), (590, 'luefter_plus', 32, blass), (320, 'auto', 42, blass), (704, 'front', 32, blass)): s.symbol(n, x, 354, g, f)
        s.linie([(0, 324), (MW, 324)], (170, 208, 246, 60), 1.5)
        if titel: s.text(128, 25, titel, 23, HELL, 'SemiBold')
        return s
    kachel = lambda s, x, y, n, t, w=2, h=2: (s.feld(x * 128 + 6, y * 64 + 6, (x + w) * 128 - 6, (y + h) * 64 - 6, 10, (190, 220, 255, 26), (190, 220, 255, 60), 1), s.symbol(n, (x + w / 2) * 128, y * 64 + 48, 56, HELL), s.text((x + w / 2) * 128, y * 64 + 100, t, 22, HELL, 'Medium', 'mm'))
    s = grund(None, None, 1.); s.kreis(330, 34, 17, (226, 238, 252)); s.kreis(330, 29, 5.5, (20, 48, 98)); s.d.pieslice(s._k(320, 34, 340, 52), 180, 360, fill=(20, 48, 98)); s.feld(384, 18, 640, 50, 4, (4, 14, 38, 190), (130, 180, 230, 160), 1.5); s.kreis(482, 32, 7, None, HELL, 2.5); s.linie([(487, 37), (494, 44)], HELL, 3); s.text(506, 34, 'Suche', 20, HELL, 'Medium'); s.viel([(690 + (15 if k % 2 == 0 else 6.2) * math.sin(math.pi * k / 5), 34 - (15 if k % 2 == 0 else 6.2) * math.cos(math.pi * k / 5)) for k in range(10)], (226, 238, 252))
    for i, (n, t, e) in enumerate((('nav', 'Navigation', ('ansage', 'kamera')), ('linie', 'Linie', ('zurueck_', 'weiter_')), ('radio', 'Radio', ('stumm', 'weiter_')), ('fahrzeug', 'Fahrzeug', ('schiebetuer', 'innenlicht')))):
        x, y = 128 + i * 256, 148
        if n == 'nav': s.viel([(x, 84), (x + 38, 192), (x, 172)], (196, 18, 26)); s.viel([(x, 84), (x - 38, 192), (x, 172)], (246, 58, 58)); s.viel([(x, 84), (x + 8, 172), (x, 172)], (150, 8, 16))
        if n == 'linie': s.feld(x - 44, 92, x + 44, 184, 12, (228, 236, 246)); s.feld(x - 36, 100, x + 36, 116, 3, (16, 24, 34)); s.text(x, 108.5, 'LINIE', 13, (255, 200, 60), 'Bold', 'mm'); s.feld(x - 36, 121, x + 36, 156, 4, (40, 74, 118)); s.kreis(x - 27, 170, 6, (255, 214, 110)); s.kreis(x + 27, 170, 6, (255, 214, 110)); s.feld(x - 38, 184, x - 22, 196, 3, (26, 30, 38)); s.feld(x + 22, 184, x + 38, 196, 3, (26, 30, 38)); s.feld(x - 54, 118, x - 48, 138, 2, (228, 236, 246)); s.feld(x + 48, 118, x + 54, 138, 2, (228, 236, 246))
        if n == 'radio': s.linie([(x, 118), (x - 12, 194)], (230, 238, 248), 5); s.linie([(x, 118), (x + 12, 194)], (230, 238, 248), 5); s.linie([(x - 8, 170), (x + 8, 170)], (230, 238, 248), 4); s.kreis(x, 112, 9, (246, 250, 255)); [s.d.arc(s._k(x - r, 112 - r, x + r, 112 + r), a, a + 70, fill=(255, 212, 40), width=10) for r in (24, 40) for a in (-35, 145)]
        if n == 'fahrzeug': s.symbol('fahrzeug', x, 144, 118, (232, 240, 250), .8)
        s.text(x, 226, t, 25, HELL, 'Medium', 'mm')
        for k, q in enumerate(e):
            u = x + (k * 2 - 1) * 38; s.kreis(u, 284, 23, (190, 220, 255, 44))
            if q in ('zurueck_', 'weiter_'): w = -1 if q == 'zurueck_' else 1; s.viel([(u - 7 * w, 273), (u + 9 * w, 284), (u - 7 * w, 295)], HELL); s.linie([(u + 10 * w, 273), (u + 10 * w, 295)], HELL, 3)
            else: s.symbol({'ansage': 'lauter'}.get(q, q), u, 284, 32, HELL)
    Q.append(s); s = grund('Radio')
    for i, (a, b) in enumerate((('Rennsteig FM', '89,2'), ('Welle Saale', '94,6'), ('Radio Schiefer', '101,8'), ('Klassik Süd', '105,1'))): y = 64 + i * 64; s.feld(16, y + 4, 500, y + 60, 8, (190, 220, 255, 26), (190, 220, 255, 50), 1); s.text(38, y + 32, a, 25, HELL, 'Medium'); s.text(480, y + 32, b, 23, blass, 'Regular', 'rm')
    s.feld(524, 68, 1008, 314, 10, (4, 14, 38, 120), (190, 220, 255, 50), 1); s.linie([(604, 122), (590, 206)], (230, 238, 248), 5); s.linie([(604, 122), (618, 206)], (230, 238, 248), 5); s.linie([(594, 182), (614, 182)], (230, 238, 248), 4); s.kreis(604, 116, 9, HELL); [s.d.arc(s._k(604 - r, 116 - r, 604 + r, 116 + r), a, a + 70, fill=(255, 212, 40), width=9) for r in (24, 40) for a in (-35, 145)]; s.text(684, 112, 'Es läuft', 20, blass, 'Regular'); s.symbol('stumm', 576, 286, 42); s.symbol('leiser', 704, 286, 42); s.symbol('lauter', 960, 286, 42); Q.append(s)
    s = grund('Fahrzeug'); s.feld(16, 69, 240, 315, 10, (4, 14, 38, 120), (190, 220, 255, 50), 1); draufsicht(s, 128, 192, .74)
    for i, (n, t) in enumerate((('schiebetuer', 'Schiebetür'), ('heckklappe', 'Heckklappe'), ('zu', 'Verriegeln'), ('innenlicht', 'Innenlicht'), ('spiegel_klapp', 'Spiegel'), ('haube', 'Motorhaube'))): kachel(s, 2 + i % 3 * 2, 1 + i // 3 * 2, n, t)
    Q.append(s); s = grund('Navigation', karte(MW, MH)); s.feld(16, 68, 330, 198, 10, (6, 16, 40, 228), (150, 196, 240, 90), 1); s.text(36, 94, 'Nächster Halt', 19, blass, 'Regular'); s.text(36, 166, 'Abweichung', 19, blass, 'Regular'); s.text(312, 166, 'min', 19, blass, 'Regular', 'rm'); Q.append(s)
    s = Blatt(MW, MH, (4, 4, 5)); s.text(MW - 18, 356, 'Umgebung prüfen!', 21, HELL, 'SemiBold', 'rm'); s.symbol('zurueck', 40, 352, 40); Q.append(s)
    s = grund('Klima')
    for i, (n, t) in enumerate((('ac', 'Klima'), ('auto', 'Automatik'), ('front', 'Scheibe frei'), ('heck', 'Heckscheibe'), ('umluft', 'Umluft'), ('luft', 'Luftverteilung'), ('sitzheizung', 'Sitz links'), ('sitzheizung', 'Sitz rechts'))): kachel(s, i % 4 * 2, 1 + i // 4 * 2, n, t)
    Q.append(s); s = grund('Linie')
    for i, t in enumerate(('Linie', 'Route', 'Ziel')): y = 64 + i * 64; s.feld(14, y + 5, 372, y + 59, 8, (4, 14, 38, 150), (190, 220, 255, 80), 1); s.text(32, y + 32, t, 21, blass, 'Regular')
    for j, t in enumerate(('Fahrt starten', 'Ziel löschen', 'Ansage')): y = 64 + j * 64; s.feld(388, y + 5, 632, y + 59, 8, (30, 128, 92, 210) if j == 0 else (190, 220, 255, 30), (190, 220, 255, 80), 1); s.text(510, y + 32, t, 22, HELL, 'SemiBold' if j == 0 else 'Medium', 'mm')
    for x0, x1, t in ((388, 508, '−  Halt'), (516, 632, 'Halt  +')): s.feld(x0, 261, x1, 315, 8, (190, 220, 255, 30), (190, 220, 255, 80), 1); s.text((x0 + x1) / 2, 288, t, 21, HELL, 'Medium', 'mm')
    for k, t in enumerate(('1', '2', '3', '4', '5', '6', '7', '8', '9', 'C', '0', 'OK')): x, y = 640 + k % 3 * 128, 64 + k // 3 * 64; s.feld(x + 6, y + 5, x + 122, y + 59, 8, (190, 220, 255, 40), (190, 220, 255, 70), 1); s.text(x + 64, y + 32, t, 29 if len(t) < 2 else 24, HELL, 'SemiBold', 'mm')
    Q.append(s); return [q.fertig(1024, 512) for q in Q]


def karte(w, h):
    """Erdachte Straßenkarte in Dunkelblau mit Route."""
    s = Blatt(w, h, (18, 27, 44)); r = np.random.default_rng(7)
    for _ in range(26): x, y = r.uniform(0, w), r.uniform(0, h); a = r.uniform(30, 110); n = 9; s.viel([(x + a * r.uniform(.7, 1.2) * math.cos(t), y + a * .6 * r.uniform(.7, 1.2) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n + 1)[:-1]], (22, 44, 46, 160))
    fl = [(x, 250 + 60 * math.sin(x / 150) + 24 * math.sin(x / 47)) for x in range(-20, w + 40, 12)]; s.linie(fl, (30, 66, 112), 13)
    for _ in range(16): x, y = r.uniform(0, w), r.uniform(0, h); a = r.uniform(0, 6.3); p = [(x, y)]; [(p.append((p[-1][0] + 46 * math.cos(a), p[-1][1] + 34 * math.sin(a))), a := a + r.uniform(-.5, .5)) for _ in range(9)]; s.linie(p, (56, 70, 94), 3)
    ro = [(x, 190 - 46 * math.sin((x - 60) / 170) + 16 * math.sin(x / 38)) for x in range(-20, w + 40, 10)]; s.linie(ro, (86, 104, 132), 13); s.linie(ro[36:], (52, 140, 255), 9); x, y = ro[36]; s.kreis(x, y, 17, (255, 255, 255)); s.viel([(x + 13, y), (x - 8, y - 9), (x - 3, y), (x - 8, y + 9)], (30, 110, 240))
    for i in (52, 68, 86): s.kreis(*ro[i], 9, (250, 214, 40), (30, 110, 50), 3); s.text(*ro[i], 'H', 12, (20, 100, 40), 'Bold', 'mm')
    return s.b


# ---------------------------------------------------------------- Fahrscheindrucker (Seite 800 × 500, Tastenraster 8 × 6)
IW, IH = 800, 500
IBLAU, IHELL = (14, 34, 66), (46, 122, 178)


def ivu_seiten():
    """0 aus, 1 Startbild, 2 Anmeldung, 3 Linie wählen, 4 Fahrt, 5 Fahrscheine, 6 Einstellungen."""
    Q = [Blatt(IW, IH, (2, 2, 3))]; s = Blatt(IW, IH, verlauf(IW, IH, [(8, 26, 56), (8, 26, 56), (16, 70, 118), (16, 70, 118)])); s.text(IW / 2, 210, 'IVU', 104, HELL, 'Bold', 'mm'); s.text(IW / 2, 292, '.ticket.box', 40, (150, 205, 240), 'Regular', 'mm'); s.feld(250, 370, 550, 382, 6, (255, 255, 255, 50)); s.feld(250, 370, 440, 382, 6, (120, 200, 250)); Q.append(s)
    def grund(titel=None):
        s = Blatt(IW, IH, verlauf(IW, IH, [(16, 40, 78), (16, 40, 78), (10, 26, 52), (10, 26, 52)])); s.feld(0, 0, IW, 58, 0, (7, 18, 38)); s.feld(8, 7, 70, 51, 6, IHELL); s.symbol('home', 39, 29, 34, HELL)
        for i in range(4): s.feld(92 + i * 7, 35 - i * 6, 96 + i * 7, 41, 0, (130, 230, 120))
        s.kreis(138, 30, 7, (130, 230, 120)); s.linie([(131, 41), (145, 41)], (130, 230, 120), 3)
        if titel: s.text(164, 30, titel, 23, HELL, 'SemiBold')
        return s
    def tasten(s, x0, y0, b=78, h=70):
        for i, t in enumerate(('1', '2', '3', '4', '5', '6', '7', '8', '9', 'C', '0', 'OK')):
            x, y = x0 + i % 3 * 100, y0 + i // 3 * 83; f = (196, 84, 40) if t == 'C' else (40, 150, 90) if t == 'OK' else (236, 240, 245); s.feld(x + 5, y + 5, x + 95, y + 78, 8, f); s.text(x + 50, y + 42, t, 33, HELL if t in ('C', 'OK') else (18, 36, 64), 'SemiBold', 'mm')
    s = grund('Anmeldung'); s.text(40, 118, 'Fahrernummer', 24, (170, 200, 226)); s.feld(36, 146, 460, 214, 8, (236, 240, 245)); s.text(40, 262, 'Nummer eingeben und mit OK', 21, (170, 200, 226), 'Regular'); s.text(40, 292, 'bestätigen (beliebige Zahl)', 21, (170, 200, 226), 'Regular'); tasten(s, 500, 83); Q.append(s)
    s = grund('Linie und Ziel'); [(s.text(40, 98 + i * 83, t, 20, (170, 200, 226)), s.feld(36, 112 + i * 83, 290, 160 + i * 83, 8, (236, 240, 245))) for i, t in enumerate(('Linie', 'Route', 'Zielcode'))]; [(s.feld(305, 112 + i * 83, 392, 160 + i * 83, 8, IHELL), s.text(348, 136 + i * 83, 'Feld', 20, HELL, 'SemiBold', 'mm')) for i in range(3)]
    s.feld(6, 422, 194, 494, 8, IHELL); s.text(100, 458, 'Fahrplan', 23, HELL, 'SemiBold', 'mm'); s.feld(206, 422, 394, 494, 8, (40, 150, 90)); s.text(300, 458, 'Fahrt starten', 23, HELL, 'SemiBold', 'mm'); s.feld(406, 422, 494, 494, 8, (90, 100, 116)); s.symbol('zurueck', 450, 458, 44); tasten(s, 500, 83); Q.append(s)
    s = grund()
    for i, (t, c) in enumerate((('Fahrscheine', (0, 128, 150)), ('Linie', IHELL), ('Ansage', (52, 104, 160)), ('Leitstelle', (214, 120, 30)), ('Einstellung', (96, 108, 126)))): y = 83 + i * 83; s.feld(6, y + 3, 194, y + 79, 8, c); s.text(100, y + 41, t, 24, HELL, 'SemiBold', 'mm')
    s.linie([(238, 104), (238, 470)], (230, 214, 60), 5)
    for i in range(5):
        y = 125 + (4 - i) * 78 - 8
        if i == 0: s.feld(208, y - 34, 692, y + 34, 8, (255, 255, 255, 30), (225, 232, 240), 2.5)
        s.kreis(238, y, 13, (238, 220, 40), (24, 120, 50), 3.5); s.text(238, y, 'H', 14, (20, 100, 40), 'Bold', 'mm')
    for y, t in ((83, 0), (249, 1)): s.feld(706, y + 3, 794, y + 79 + (0 if t else 0), 8, (70, 84, 106)); p = [(750, y + 20), (772, y + 56), (728, y + 56)] if t == 0 else [(750, y + 60), (728, y + 24), (772, y + 24)]; s.viel(p, HELL)
    s.feld(706, 418, 794, 494, 8, (40, 150, 90)); s.text(750, 446, 'Halt', 20, HELL, 'SemiBold', 'mm'); s.text(750, 470, 'fertig', 20, HELL, 'SemiBold', 'mm'); Q.append(s)
    s = grund('Fahrscheine')
    for i in range(6): x, y = 6 + i % 3 * 200, 83 + i // 3 * 166; s.feld(x + 3, y + 3, x + 191, y + 160, 10, ((0, 128, 150), (0, 128, 150), (52, 104, 160), (52, 104, 160), (96, 108, 126), (96, 108, 126))[i])
    s.feld(606, 86, 794, 243, 8, (236, 240, 245)); s.text(622, 112, 'Zu zahlen', 19, (60, 80, 110)); s.text(622, 180, 'Rückgeld', 19, (60, 80, 110)); s.feld(606, 252, 794, 326, 8, (40, 150, 90)); s.text(700, 289, 'Drucken', 24, HELL, 'SemiBold', 'mm'); s.feld(606, 335, 794, 409, 8, (214, 120, 30)); s.text(700, 372, 'Gegeben', 24, HELL, 'SemiBold', 'mm'); s.feld(606, 418, 794, 494, 8, (90, 100, 116)); s.symbol('zurueck', 700, 456, 44); s.text(20, 456, 'Auswahl:', 21, (170, 200, 226), 'Regular'); Q.append(s)
    s = grund('Einstellung')
    for i, t in enumerate(('Helligkeit −', 'Helligkeit +', 'Ansagen ein/aus', 'Ziel löschen', 'Abmelden', 'Testdruck')): x, y = 6 + i % 2 * 300, 83 + i // 2 * 83; s.feld(x + 3, y + 3, x + 291, y + 77, 10, IHELL); s.text(x + 147, y + 40, t, 25, HELL, 'SemiBold', 'mm')
    s.feld(606, 418, 794, 494, 8, (90, 100, 116)); s.symbol('zurueck', 700, 456, 44); Q.append(s); return [q.fertig(1024, 512) for q in Q]


def kunde(): s = Blatt(296, 200, verlauf(296, 200, [(12, 40, 84), (12, 40, 84), (8, 24, 50), (8, 24, 50)])); s.text(148, 50, 'Willkommen', 30, HELL, 'SemiBold', 'mm'); s.linie([(30, 84), (266, 84)], (90, 150, 200), 2); return s.fertig(256, 256)


def fahrschein():
    s = Blatt(224, 548, (246, 247, 244)); s.feld(0, 0, 224, 92, 0, (120, 186, 226)); s.text(112, 34, 'OVR', 40, (255, 255, 255), 'Bold', 'mm'); s.text(112, 70, 'Omnibusverkehr', 18, (255, 255, 255), 'SemiBold', 'mm'); s.text(112, 130, 'Einzelfahrschein', 22, (30, 34, 40), 'SemiBold', 'mm'); s.text(112, 164, 'Erwachsene', 20, (30, 34, 40), 'Regular', 'mm'); s.text(112, 214, '2,60 EUR', 34, (20, 24, 30), 'Bold', 'mm'); s.linie([(18, 250), (206, 250)], (120, 126, 134), 2)
    for i, t in enumerate(('Linie 735', 'Zone 12', 'gültig ab Kauf', '90 Minuten')): s.text(112, 280 + i * 27, t, 18, (50, 56, 64), 'Regular', 'mm')
    r = np.random.default_rng(3); [s.feld(56 + a * 14, 396 + b * 14, 70 + a * 14, 410 + b * 14, 0, (24, 28, 34)) for a in range(8) for b in range(8) if r.random() < .5 or a in (0,) or b in (7,)]; return s.fertig(256, 512)


# ---------------------------------------------------------------- Kleinteile
def ledmaske(n=8, px=16):
    """Lochmaske vor der LED-Anzeige: 8 × 8 Punkte, zwischen den Punkten dunkel."""
    m = np.zeros((n * px, n * px, 4), np.uint8); m[..., :3] = 9; y, x = np.mgrid[0:px, 0:px] + .5; r = np.hypot(x - px / 2, y - px / 2); a = np.clip((r - px * .40) * 1.2 + .5, 0, 1) * 235 + 20 * (r < px * .4) * 0; m[..., 3] = np.tile(a, (n, n)).astype(np.uint8); return Image.fromarray(m, 'RGBA')


def sitzstoff(n=1024, sp=16, re=32):
    """Schwarzer Webstoff nach dem Foto: schmale Spalten mit dunklen Trennfäden, darin kurze helle Querfäden in wechselnder Helligkeit (wiederholbar)."""
    y, x = np.mgrid[0:n, 0:n]; r = np.random.default_rng(5); z = r.normal(0, 1, (n, n)); b, h = n / sp, n / re; i = (x / b).astype(int) % sp; u = x / b % 1; ver = r.integers(0, 2, sp) * .5 + r.uniform(-.12, .12, sp); q = y / h + ver[i]; j = np.floor(q).astype(int) % re; v = q % 1
    hell = r.uniform(0, 1, (re, sp)); hell = np.where(hell > .62, .55 + .45 * (hell - .62) / .38, .16 + .30 * hell / .62)[j, i]; kante = lambda a, lo, hi, w: np.clip((a - lo) / w, 0, 1) * np.clip((hi - a) / w, 0, 1); faden = kante(u, .14, .88, .05) * kante(v, .30, .64, .10); grund = 24 + 5 * kante(u, .08, .94, .05) + 3.5 * np.sin(y * 2 * math.pi / (n / 128)) * kante(u, .08, .94, .05)
    rille = 1 - kante(u, .035, .985, .045); g = grund * (1 - .62 * rille) + faden * hell * (62 + 7 * np.sin(x * 2 * math.pi / (n / 128))) + z * 2.; f = np.stack([g * .97, g * .99, g * 1.06], -1); return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), 'RGB')


# ---------------------------------------------------------------- Veränderliche Textfelder
# (Seite, Textvariable, x, y der Mitte/Kante, Schrift, Schrifthöhe in Seiteneinheiten, Ausrichtung l/m/r, Breite in Seiteneinheiten, Farbe, sichtbar (Variable, Werte))
TEXTE = [
    # Kombi-Display
    ('tft', 'TFT_Uhr', 24, 32, 'sans', 30, 'l', 110, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Aussen', 356, 32, 'sans', 30, 'r', 130, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Gang', 190, 514, 'sans', 52, 'm', 130, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Km', 356, 516, 'sans', 24, 'r', 120, GRAU, ('TFT_An', (1,))),
    ('tft', 'TFT_Meldung', 190, 456, 'sans', 24, 'm', 350, (255, 200, 60), ('TFT_An', (1,))), ('tft', 'TFT_Tempo', 190, 220, 'zahl', 150, 'm', 330, HELL, ('TFT_Seite', (2,))), ('tft', 'TFT_Soll', 230, 392, 'sans', 36, 'm', 180, HELL, ('TFT_Seite', (2,))),
    ('tft', 'TFT_Z1', 230, 172, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z2', 230, 256, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z3', 230, 340, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z4', 230, 424, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))),
    ('tft', 'TFT_L1', 24, 148, 'sans', 44, 'l', 332, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L2', 24, 240, 'sans', 28, 'l', 340, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L3', 24, 340, 'sans', 28, 'l', 340, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L4', 290, 404, 'sans', 34, 'r', 110, HELL, ('TFT_Seite', (5,))),
    # Mittelbildschirm
    ('mbux', 'MB_Uhr', 1006, 25, 'sans', 27, 'r', 120, HELL, ('MB_An', (1,))), ('mbux', 'MB_Aussen', 896, 25, 'sans', 23, 'r', 130, HELL, ('MB_An', (1,))), ('mbux', 'MB_TempL', 128, 353, 'sans', 32, 'm', 110, HELL, ('MB_An', (1,))), ('mbux', 'MB_TempR', 896, 353, 'sans', 32, 'm', 110, HELL, ('MB_An', (1,))), ('mbux', 'MB_Luefter', 512, 353, 'sans', 30, 'm', 110, HELL, ('MB_An', (1,))),
    ('mbux', 'MB_Sender', 684, 152, 'sans', 36, 'l', 320, HELL, ('MB_Seite', (3,))), ('mbux', 'MB_Laut', 832, 286, 'sans', 34, 'm', 70, HELL, ('MB_Seite', (3,))), ('mbux', 'MB_Halt', 36, 128, 'sans', 26, 'l', 280, HELL, ('MB_Seite', (5,))), ('mbux', 'MB_Abw', 262, 166, 'sans', 26, 'r', 90, HELL, ('MB_Seite', (5,))),
    ('mbux', 'MB_E1', 360, 96, 'sans', 34, 'r', 220, HELL, ('MB_Seite', (8,))), ('mbux', 'MB_E2', 360, 160, 'sans', 34, 'r', 220, HELL, ('MB_Seite', (8,))), ('mbux', 'MB_E3', 360, 224, 'sans', 34, 'r', 220, HELL, ('MB_Seite', (8,))), ('mbux', 'MB_Info', 16, 288, 'sans', 23, 'l', 362, (255, 214, 90), ('MB_Seite', (8,))),
    # Fahrscheindrucker
    ('ivu', 'IVU_Kopf', 792, 30, 'sans', 25, 'r', 300, HELL, ('IVU_An', (1,))), ('ivu', 'IVU_Titel', 164, 30, 'sans', 25, 'l', 320, HELL, ('IVU_Seite', (4,))), ('ivu', 'IVU_Eingabe', 56, 180, 'sans', 46, 'l', 380, (18, 36, 64), ('IVU_Seite', (2,))),
    ('ivu', 'IVU_E1', 52, 136, 'sans', 34, 'l', 220, (18, 36, 64), ('IVU_Seite', (3,))), ('ivu', 'IVU_E2', 52, 219, 'sans', 34, 'l', 220, (18, 36, 64), ('IVU_Seite', (3,))), ('ivu', 'IVU_E3', 52, 302, 'sans', 34, 'l', 220, (18, 36, 64), ('IVU_Seite', (3,))), ('ivu', 'IVU_Info', 40, 372, 'sans', 25, 'l', 440, (255, 214, 90), ('IVU_Seite', (2, 3))),
    *[('ivu', f'IVU_H{i}', 268, 117 + (4 - i) * 78, 'sans', 30 if i == 0 else 26, 'l', 330, HELL, ('IVU_Seite', (4,))) for i in range(5)], *[('ivu', f'IVU_Z{i}', 684, 117 + (4 - i) * 78, 'sans', 26, 'r', 84, (190, 220, 246), ('IVU_Seite', (4,))) for i in range(5)],
    *[('ivu', f'IVU_T{i + 1}', 103 + i % 3 * 200, 134 + i // 3 * 166, 'sans', 23, 'm', 180, HELL, ('IVU_Seite', (5,))) for i in range(6)], *[('ivu', f'IVU_P{i + 1}', 103 + i % 3 * 200, 194 + i // 3 * 166, 'sans', 34, 'm', 170, HELL, ('IVU_Seite', (5,))) for i in range(6)],
    ('ivu', 'IVU_Summe', 782, 146, 'sans', 34, 'r', 170, (18, 36, 64), ('IVU_Seite', (5,))), ('ivu', 'IVU_Geld', 782, 214, 'sans', 34, 'r', 170, (18, 36, 64), ('IVU_Seite', (5,))), ('ivu', 'IVU_Wunsch', 206, 456, 'sans', 26, 'l', 390, (255, 214, 90), ('IVU_Seite', (5,))),
    ('kunde', 'IVU_K1', 148, 122, 'sans', 34, 'm', 270, HELL, ('IVU_An', (1,))), ('kunde', 'IVU_K2', 148, 166, 'sans', 24, 'm', 270, (170, 200, 226), ('IVU_An', (1,))),
]
SEITE = dict(tft=(TW, TH), mbux=(MW, MH), ivu=(IW, IH), kunde=(296, 200))


def alle():
    """Name → Bild, für die Texturen des Pakets."""
    d = {'vito_kombi': kombi(), **({'vito_ivu_kunde': kunde(), 'vito_fahrschein': fahrschein()} if IVU else {}), 'vito_ledmaske': ledmaske(), 'vito_stoff': sitzstoff()}
    for k, q in (('vito_tft', tft_seiten()), ('vito_mbux', mbux_seiten()), *([('vito_ivu', ivu_seiten())] if IVU else [])):
        for i, b in enumerate(q): d[f'{k}{i}'] = b
    return d


if __name__ == '__main__':
    import sys
    d = alle(); q = sys.argv[1]
    def bogen(n, je, w, h): b = [d[k] for k in n]; g = Image.new('RGB', (je * (w + 8), math.ceil(len(b) / je) * (h + 8)), (90, 90, 90)); [g.paste(x.convert('RGB').resize((w, h), Image.LANCZOS), (i % je * (w + 8), i // je * (h + 8))) for i, x in enumerate(b)]; return g
    bogen([f'vito_tft{i}' for i in range(7)], 7, 266, 385).save(q + '_tft.png'); bogen([f'vito_mbux{i}' for i in range(1, 8)], 2, 900, 338).save(q + '_mbux.png'); bogen([f'vito_ivu{i}' for i in range(1, 7)], 2, 900, 562).save(q + '_ivu.png'); d['vito_kombi'].save(q + '_kombi.png'); bogen(['vito_ivu_kunde', 'vito_fahrschein', 'vito_stoff'], 3, 400, 500).save(q + '_rest.png')
