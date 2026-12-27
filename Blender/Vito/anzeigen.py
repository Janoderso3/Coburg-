"""Eigene Zeichnungen der Anzeigen: Ziffernblätter, Farbdisplay im Kombiinstrument, Mittelbildschirm, Fahrscheindrucker, Fahrschein,
LED-Maske und Sitzstoff. Alle veränderlichen Werte sind Textfelder (Tabelle TEXTE), die OMSI über [texttexture] einblendet."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from symbole import zeichne, SYMBOLE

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

    def linie(s, p, farbe, dicke=1): s.d.line([(x * s.ss, y * s.ss) for x, y in p], fill=farbe, width=max(1, int(round(dicke * s.ss))), joint='curve')

    def kreis(s, x, y, r, farbe=None, rand=None, dicke=1): s.d.ellipse(s._k(x - r, y - r, x + r, y + r), fill=farbe, outline=rand, width=max(1, int(round(dicke * s.ss))))

    def viel(s, p, farbe): s.d.polygon([(x * s.ss, y * s.ss) for x, y in p], fill=farbe)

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


def kombi():
    """Ziffernblätter, 2048 × 1024 Bildpunkte über 330 × 165 mm."""
    W, H = 2048, 1024; m = W / .330; s = Blatt(W, H, (7, 7, 8), 1); X = lambda u, v: (W / 2 + u * m, H / 2 - (v - .020) * m)
    for i, (cu, mx, w0, w1) in enumerate(((-.100, V_MAX, V_W0, V_W1), (.100, N_MAX, N_W0, N_W1))):
        x, y = X(cu, -.008); R = .0562 * m
        for k in range(40, 0, -1): r = R * k / 40; g = int(11 + 15 * (1 - k / 40) ** 1.5); s.kreis(x, y, r, (g, g, g + 1))
        n = (52 if i == 0 else 30)
        for k in range(n + 1):
            t = k / n; a = math.radians(w0 + (w1 - w0) * t); gross = k % (4 if i == 0 else 5) == 0; mitte = i == 0 and k % 2 == 0; r1 = R * (.80 if gross else .87 if mitte else .905); rot = i == 1 and t * mx >= 4.59; c = (225, 40, 30) if rot else (240, 242, 244) if gross else (170, 173, 178); s.linie([(x + R * .955 * math.cos(a), y - R * .955 * math.sin(a)), (x + r1 * math.cos(a), y - r1 * math.sin(a))], c, 6 if gross else 3)
            if gross: v = t * mx; q = .69 if i == 0 else .655; s.text(x + R * q * math.cos(a), y - R * q * math.sin(a), f'{v:.0f}', 37 if i == 0 else 60, (244, 246, 248), 'Medium', 'mm')
        if i == 1: s.d.arc((x - R * .955, y - R * .955, x + R * .955, y + R * .955), -(w0 + (w1 - w0) * 4.6 / 6), -w1, fill=(205, 34, 26), width=9)
        s.text(x, y - R * .36, 'km/h' if i == 0 else '1/min', 30, (200, 203, 208), 'Regular', 'mm'); s.text(x, y - R * .24, '' if i == 0 else '× 1000', 25, (170, 173, 178), 'Regular', 'mm')
        # kleine Anzeige unten
        yk = y + .0385 * m; rk = .0205 * m; s.d.arc((x - rk, yk - rk, x + rk, yk + rk), -KLEIN_W0, -KLEIN_W1, fill=(200, 203, 208), width=4)
        for k in range(5):
            a = math.radians(KLEIN_W0 + (KLEIN_W1 - KLEIN_W0) * k / 4); r1 = rk * (.76 if k % 2 == 0 else .86); c = (225, 40, 30) if (i == 0 and k == 0) or (i == 1 and k == 4) else (230, 232, 235); s.linie([(x + rk * math.cos(a), yk - rk * math.sin(a)), (x + r1 * math.cos(a), yk - r1 * math.sin(a))], c, 5)
        s.text(x - rk * 1.02, yk + 4, 'R' if i == 0 else '40', 24, (225, 228, 232), 'Medium', 'mm'); s.text(x + rk * 1.04, yk + 4, '1/1' if i == 0 else '120', 24, (225, 228, 232), 'Medium', 'mm')
    return s.b.convert('RGB')


# ---------------------------------------------------------------- Farbdisplay zwischen den Instrumenten (Seite 380 × 550)
TW, TH = 380, 550
HELL, GRAU, DUNKEL = (240, 243, 246), (150, 157, 166), (70, 76, 84)


def tft_seiten():
    """0 aus, 1 Startbild, 2 Geschwindigkeit, 3 Reise, 4 Verbrauch und Reichweite, 5 Linie, 6 Türen."""
    Q = []; aus = Blatt(TW, TH, (2, 2, 3)); Q.append(aus); st = Blatt(TW, TH, verlauf(TW, TH, [(4, 6, 12), (4, 6, 12), (10, 22, 46), (8, 16, 36)])); stern_bild(st, TW / 2, 235, 92); st.text(TW / 2, 400, 'Vito', 44, HELL, 'Light', 'mm'); Q.append(st)
    def grund():
        s = Blatt(TW, TH, verlauf(TW, TH, [(6, 8, 13), (6, 8, 13), (9, 15, 28), (9, 15, 28)])); s.linie([(18, 58), (362, 58)], (60, 70, 84), 2); s.linie([(18, 478), (362, 478)], (60, 70, 84), 2); return s
    s = grund(); s.text(TW / 2, 318, 'km/h', 30, GRAU, 'Regular', 'mm'); s.symbol('k_tempo', 78, 392, 46, (120, 128, 138)); Q.append(s)
    s = grund(); s.text(24, 92, 'Ab Start', 27, HELL, 'SemiBold')
    for i, (a, b) in enumerate((('Strecke', 'km'), ('Fahrzeit', 'h'), ('Schnitt', 'km/h'), ('Verbrauch', 'l/100 km'))): y = 138 + i * 84; s.text(24, y, a, 23, GRAU, 'Regular'); s.text(356, y + 36, b, 21, GRAU, 'Regular', 'rm'); s.linie([(24, y + 62), (356, y + 62)], (36, 44, 56), 1.5)
    Q.append(s)
    s = grund(); s.text(24, 92, 'Reichweite', 27, HELL, 'SemiBold'); s.text(356, 174, 'km', 21, GRAU, 'Regular', 'rm')
    for i, (a, b) in enumerate((('Diesel', 'l'), ('AdBlue', '%'), ('Momentan', 'l/100 km'))): y = 222 + i * 84; s.text(24, y, a, 23, GRAU, 'Regular'); s.text(356, y + 36, b, 21, GRAU, 'Regular', 'rm'); s.linie([(24, y + 60), (356, y + 60)], (36, 44, 56), 1.5)
    Q.append(s)
    s = grund(); s.text(24, 92, 'Linie', 27, HELL, 'SemiBold'); s.text(24, 200, 'Nächster Halt', 23, GRAU, 'Regular'); s.text(24, 300, 'Ziel', 23, GRAU, 'Regular'); s.text(24, 404, 'Abweichung', 23, GRAU, 'Regular'); s.text(356, 404, 'min', 21, GRAU, 'Regular', 'rm'); Q.append(s)
    s = grund(); s.text(24, 92, 'Türen', 27, HELL, 'SemiBold'); draufsicht(s, TW / 2, 278, .96); Q.append(s); return [q.fertig(512, 1024) for q in Q]


def draufsicht(s, x, y, k, farbe=(205, 212, 220)):
    """Fahrzeug von oben (Front oben), für die Türanzeige."""
    p = lambda a, b: (x + a * k, y + b * k); s.viel([p(-52, -120), p(-40, -150), p(40, -150), p(52, -120), p(54, 140), p(46, 152), p(-46, 152), p(-54, 140)], (44, 52, 64)); s.linie([p(-52, -120), p(-40, -150), p(40, -150), p(52, -120), p(54, 140), p(46, 152), p(-46, 152), p(-54, 140), p(-52, -120)], farbe, 2.5); s.viel([p(-44, -82), p(-36, -104), p(36, -104), p(44, -82), p(40, -58), p(-40, -58)], (16, 22, 32)); s.viel([p(-42, 140), p(-38, 122), p(38, 122), p(42, 140)], (16, 22, 32)); [s.linie([p(-54, v), p(54, v)], (90, 99, 112), 1.5) for v in (-46, 32)]


# ---------------------------------------------------------------- Mittelbildschirm (Seite 1024 × 384)
MW, MH = 1024, 384


def mbux_seiten():
    """0 aus, 1 Startbild, 2 Startseite, 3 Radio, 4 Fahrzeug, 5 Karte, 6 Kamera-Rahmen, 7 Klima. Tastenraster 8 × 6 Felder zu 128 × 64."""
    Q = [Blatt(MW, MH, (2, 2, 3))]; blau = lambda: verlauf(MW, MH, [(10, 16, 40), (34, 22, 66), (5, 9, 22), (12, 34, 74)]); s = Blatt(MW, MH, verlauf(MW, MH, [(3, 5, 10), (3, 5, 10), (8, 20, 44), (8, 20, 44)])); stern_bild(s, MW / 2, 170, 86); s.text(MW / 2, 305, 'Mercedes-Benz', 26, HELL, 'Light', 'mm'); Q.append(s)
    def grund(titel=None, bild=None):
        s = Blatt(MW, MH, bild or blau()); s.feld(0, 0, MW, 50, 0, (0, 0, 0, 90)); s.symbol('home', 40, 25, 32, HELL); s.feld(0, 322, MW, MH, 0, (0, 0, 0, 130)); s.linie([(0, 322), (MW, 322)], (255, 255, 255, 40), 1.5)
        for x, n, g, f in ((40, 'minus', 30, None), (216, 'plus', 30, None), (808, 'minus', 30, None), (984, 'plus', 30, None), (434, 'luefter_minus', 36, HELL), (590, 'luefter_plus', 36, HELL), (320, 'auto', 46, GRAU), (704, 'front', 34, GRAU)): s.symbol(n, x, 353, g, f)
        if titel: s.text(84, 25, titel, 23, HELL, 'SemiBold')
        return s
    kachel = lambda s, x, y, n, t, w=2, h=2: (s.feld(x * 128 + 5, y * 64 + 5, (x + w) * 128 - 5, (y + h) * 64 - 5, 12, (255, 255, 255, 30)), s.symbol(n, (x + w / 2) * 128, y * 64 + 48, 58, HELL), s.text((x + w / 2) * 128, y * 64 + 100, t, 22, HELL, 'Medium', 'mm'))
    s = grund()
    for i, (n, t, c0, c1) in enumerate((('assist', 'Karte', (38, 120, 210), (18, 60, 130)), ('lauter', 'Radio', (150, 60, 190), (72, 26, 110)), ('fahrzeug', 'Fahrzeug', (30, 150, 140), (12, 78, 80)), ('kamera', 'Kamera', (205, 110, 40), (120, 52, 18)))):
        x = 11 + i * 256; k = verlauf(234, 244, [c0, c0, c1, c1]).resize((468, 488)); m = Image.new('L', k.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 467, 487), 36, fill=225); s.b.paste(k, (int(x * 2), 64 * 2), m); s.d = ImageDraw.Draw(s.b, 'RGBA')
        if n == 'lauter': s.linie([(x + 100, 206), (x + 100, 134), (x + 146, 122), (x + 146, 194)], HELL, 7); s.kreis(x + 88, 206, 14, HELL); s.kreis(x + 134, 194, 14, HELL)
        elif n == 'assist': s.viel([(x + 117, 122), (x + 152, 212), (x + 117, 194), (x + 82, 212)], HELL)
        else: s.symbol(n, x + 117, 168, 104, HELL, .8)
        s.text(x + 117, 270, t, 28, HELL, 'SemiBold', 'mm')
    Q.append(s); s = grund('Radio')
    for i, (a, b) in enumerate((('Rennsteig FM', '89,2'), ('Welle Saale', '94,6'), ('Radio Schiefer', '101,8'), ('Klassik Süd', '105,1'))): y = 64 + i * 64; s.feld(16, y + 4, 500, y + 60, 10, (255, 255, 255, 26)); s.text(38, y + 32, a, 25, HELL, 'Medium'); s.text(480, y + 32, b, 23, GRAU, 'Regular', 'rm')
    s.feld(524, 68, 1008, 314, 14, (255, 255, 255, 18)); s.kreis(604, 146, 56, (120, 60, 170, 200)); s.linie([(592, 170), (592, 122), (626, 113), (626, 161)], HELL, 6); s.kreis(583, 170, 11, HELL); s.kreis(617, 161, 11, HELL); s.text(684, 112, 'Es läuft', 20, GRAU, 'Regular'); s.symbol('stumm', 576, 286, 42); s.symbol('leiser', 704, 286, 42); s.symbol('lauter', 960, 286, 42); Q.append(s)
    s = grund('Fahrzeug'); s.feld(16, 69, 240, 315, 14, (255, 255, 255, 18)); draufsicht(s, 128, 192, .74)
    for i, (n, t) in enumerate((('schiebetuer', 'Schiebetür'), ('heckklappe', 'Heckklappe'), ('zu', 'Verriegeln'), ('innenlicht', 'Innenlicht'), ('spiegel_klapp', 'Spiegel'), ('haube', 'Motorhaube'))): kachel(s, 2 + i % 3 * 2, 1 + i // 3 * 2, n, t)
    Q.append(s); s = grund('Karte', karte(MW, MH)); s.feld(16, 68, 330, 198, 12, (8, 14, 26, 225)); s.text(36, 94, 'Nächster Halt', 19, GRAU, 'Regular'); s.text(36, 166, 'Abweichung', 19, GRAU, 'Regular'); s.text(312, 166, 'min', 19, GRAU, 'Regular', 'rm'); Q.append(s)
    s = Blatt(MW, MH, (4, 4, 5)); s.text(MW - 18, 356, 'Umgebung prüfen!', 21, HELL, 'SemiBold', 'rm'); s.symbol('zurueck', 40, 352, 40); Q.append(s)
    s = grund('Klima')
    for i, (n, t) in enumerate((('ac', 'Klima'), ('auto', 'Automatik'), ('front', 'Scheibe frei'), ('heck', 'Heckscheibe'), ('umluft', 'Umluft'), ('luft', 'Luftverteilung'), ('sitzheizung', 'Sitz links'), ('sitzheizung', 'Sitz rechts'))): kachel(s, i % 4 * 2, 1 + i // 4 * 2, n, t)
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
    s.feld(606, 86, 794, 243, 8, (236, 240, 245)); s.text(622, 112, 'Zu zahlen', 19, (60, 80, 110)); s.text(622, 180, 'Gegeben', 19, (60, 80, 110)); s.feld(606, 252, 794, 326, 8, (40, 150, 90)); s.text(700, 289, 'Drucken', 24, HELL, 'SemiBold', 'mm'); s.feld(606, 335, 794, 409, 8, (214, 120, 30)); s.text(700, 372, 'Rückgeld', 24, HELL, 'SemiBold', 'mm'); s.feld(606, 418, 794, 494, 8, (90, 100, 116)); s.symbol('zurueck', 700, 456, 44); s.text(20, 456, 'Fahrgast möchte:', 21, (170, 200, 226), 'Regular'); Q.append(s)
    s = grund('Einstellung')
    for i, t in enumerate(('Helligkeit −', 'Helligkeit +', 'Ansagen ein/aus', 'Ziel löschen', 'Abmelden', 'Testdruck')): x, y = 6 + i % 2 * 300, 83 + i // 2 * 110; s.feld(x + 3, y + 3, x + 291, y + 102, 10, IHELL); s.text(x + 147, y + 52, t, 25, HELL, 'SemiBold', 'mm')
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


def sitzstoff(n=512):
    """Dunkler Webstoff mit feinem Gittermuster in OVR-Farben (wiederholbar)."""
    y, x = np.mgrid[0:n, 0:n]; r = np.random.default_rng(5); z = r.normal(0, 1, (n, n)); web = ((x // 2 + y // 2) % 2) * 5 - 2.5; g = np.zeros((n, n, 3)) + [44, 47, 54]; g += web[..., None] + z[..., None] * 2.6; t = 64
    for a, c, w in ((0, (48, 66, 100), 4), (32, (66, 70, 80), 2)):
        for q in (x, y): m = ((q + (t - a)) % t < w) & (((x + y) // 3) % 2 == 0); g[m] = np.array(c) + z[m][:, None] * 5
    p = ((x + 32) % t < 5) & ((y + 32) % t < 5); g[p] = np.array((52, 104, 78)) + z[p][:, None] * 5; return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), 'RGB')


# ---------------------------------------------------------------- Veränderliche Textfelder
# (Seite, Textvariable, x, y der Mitte/Kante, Schrift, Schrifthöhe in Seiteneinheiten, Ausrichtung l/m/r, Breite in Seiteneinheiten, Farbe, sichtbar (Variable, Werte))
TEXTE = [
    # Kombi-Display
    ('tft', 'TFT_Uhr', 24, 32, 'sans', 30, 'l', 110, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Aussen', 356, 32, 'sans', 30, 'r', 130, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Gang', 190, 514, 'sans', 52, 'm', 130, HELL, ('TFT_An', (1,))), ('tft', 'TFT_Km', 356, 516, 'sans', 24, 'r', 120, GRAU, ('TFT_An', (1,))),
    ('tft', 'TFT_Meldung', 190, 456, 'sans', 24, 'm', 350, (255, 200, 60), ('TFT_An', (1,))), ('tft', 'TFT_Tempo', 190, 220, 'zahl', 150, 'm', 330, HELL, ('TFT_Seite', (2,))), ('tft', 'TFT_Soll', 230, 392, 'sans', 36, 'm', 180, HELL, ('TFT_Seite', (2,))),
    ('tft', 'TFT_Z1', 230, 172, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z2', 230, 256, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z3', 230, 340, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))), ('tft', 'TFT_Z4', 230, 424, 'sans', 38, 'r', 200, HELL, ('TFT_Seite', (3, 4))),
    ('tft', 'TFT_L1', 24, 148, 'sans', 44, 'l', 332, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L2', 24, 240, 'sans', 28, 'l', 340, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L3', 24, 340, 'sans', 28, 'l', 340, HELL, ('TFT_Seite', (5,))), ('tft', 'TFT_L4', 290, 404, 'sans', 34, 'r', 110, HELL, ('TFT_Seite', (5,))),
    # Mittelbildschirm
    ('mbux', 'MB_Uhr', 512, 25, 'sans', 27, 'm', 120, HELL, ('MB_An', (1,))), ('mbux', 'MB_Aussen', 1004, 25, 'sans', 23, 'r', 130, HELL, ('MB_An', (1,))), ('mbux', 'MB_TempL', 128, 353, 'sans', 32, 'm', 110, HELL, ('MB_An', (1,))), ('mbux', 'MB_TempR', 896, 353, 'sans', 32, 'm', 110, HELL, ('MB_An', (1,))), ('mbux', 'MB_Luefter', 512, 353, 'sans', 30, 'm', 110, HELL, ('MB_An', (1,))),
    ('mbux', 'MB_Sender', 684, 152, 'sans', 36, 'l', 320, HELL, ('MB_Seite', (3,))), ('mbux', 'MB_Laut', 832, 286, 'sans', 34, 'm', 70, HELL, ('MB_Seite', (3,))), ('mbux', 'MB_Halt', 36, 128, 'sans', 26, 'l', 280, HELL, ('MB_Seite', (5,))), ('mbux', 'MB_Abw', 262, 166, 'sans', 26, 'r', 90, HELL, ('MB_Seite', (5,))),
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
    d = {'vito_kombi': kombi(), 'vito_ivu_kunde': kunde(), 'vito_fahrschein': fahrschein(), 'vito_ledmaske': ledmaske(), 'vito_stoff': sitzstoff()}
    for k, q in (('vito_tft', tft_seiten()), ('vito_mbux', mbux_seiten()), ('vito_ivu', ivu_seiten())):
        for i, b in enumerate(q): d[f'{k}{i}'] = b
    return d


if __name__ == '__main__':
    import sys
    d = alle(); q = sys.argv[1]
    def bogen(n, je, w, h): b = [d[k] for k in n]; g = Image.new('RGB', (je * (w + 8), math.ceil(len(b) / je) * (h + 8)), (90, 90, 90)); [g.paste(x.convert('RGB').resize((w, h), Image.LANCZOS), (i % je * (w + 8), i // je * (h + 8))) for i, x in enumerate(b)]; return g
    bogen([f'vito_tft{i}' for i in range(7)], 7, 266, 385).save(q + '_tft.png'); bogen([f'vito_mbux{i}' for i in range(1, 8)], 2, 900, 338).save(q + '_mbux.png'); bogen([f'vito_ivu{i}' for i in range(1, 7)], 2, 900, 562).save(q + '_ivu.png'); d['vito_kombi'].save(q + '_kombi.png'); bogen(['vito_ivu_kunde', 'vito_fahrschein', 'vito_stoff'], 3, 400, 500).save(q + '_rest.png')
