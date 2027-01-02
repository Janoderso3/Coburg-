"""Bilder für den Fahrerplatz des Citaro C2: Zifferblätter, Tasten mit Zeichen, Fahrstufen, Taster, Lichtschalter, Farbbildschirm, Fahrscheindrucker.
Alles eigene Zeichnungen; die Zeichen kommen aus dem Zeichensatz des MAN A21."""
import importlib.util, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import haut                                                     # setzt den Pfad zu den Werkzeugen des Vito
import schriften as VS

A = np.asarray; HELL = (232, 236, 238); ORANGE = (255, 128, 22)
def _lade(name):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'MANA21', name + '.py'); s = importlib.util.spec_from_file_location('a21_' + name, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
SY = _lade('symbole')
def f_(g, art='Medium'): return ImageFont.truetype(VS.INTER % art, max(6, int(round(g))))
def t_(d, xy, t, g, f=HELL, art='Medium', anker='mm'): d.text(xy, t, fill=f, font=f_(g, art), anchor=anker)
_z = SY._z; u, li, lage, pfeil, wort, rrecht = SY.u, SY.li, SY.lage, SY.pfeil, SY.wort, SY.rrecht
_z('haltebremse', lambda: u(lage(SY.klammer(wort('H', .28)), 0, .0, .82), li([(-.34, -.46), (.34, -.46)], .026))); _z('absenken', lambda: SY.form('kneeling')); _z('fluegel', lambda: u(SY.rahmenform(rrecht(-.34, -.32, -.03, .32, .03), .026), SY.rahmenform(rrecht(.03, -.32, .34, .32, .03), .026), li([(.08, -.22), (.29, .22)], .024), li([(.08, .22), (.29, -.22)], .024)))
_z('spurweite', lambda: u(li([(0, -.26), (0, .26)], .034), pfeil((-.12, 0), (-.44, 0), .034, .11), pfeil((.12, 0), (.44, 0), .034, .11))); _z('fahrerlicht', lambda: u(SY.Point(0, .24).buffer(.10), rrecht(-.16, -.30, .16, .10, .06), SY.strahlen(0, .24, .16, .30, (30, 60, 90, 120, 150), .022))); _z('spiegel', lambda: SY.form('spiegelheizung'))


# ---------------------------------------------------------------- Lage der Bilder in c2_tasten (Bildpunkte)
GR = 1024; ZB, ZHH = 80, 164
WIPPENBILDER = ['', 'haltebremse', 'heben', 'absenken', 'warnblink', 'fluegel', 'kinderwagen', 'spurweite', 'rollo', 'scheibe', 'fahrerlicht', 'innenlicht', 'nebel', 'spiegel', 'klima', 'geblaese', 'umluft', 'luke', 'fenster_l', 'fenster_r', 'luefter', 'sitzheizung', 'zahltisch', 'ruecksperre']
LAGE = {n: (i % 12 * ZB + 2, i // 12 * ZHH + 2, i % 12 * ZB + ZB - 2, i // 12 * ZHH + ZHH - 2) for i, n in enumerate(WIPPENBILDER)}
LAGE.update(lichtschalter=(0, 340, 256, 596), tuer1=(264, 340, 392, 468), tuer2=(400, 340, 528, 468), tuerzu=(536, 340, 664, 468), gang_D=(672, 340, 752, 444), gang_N=(760, 340, 840, 444), gang_R=(848, 340, 928, 444), park=(264, 480, 520, 648), notaus=(528, 480, 656, 560), warnschild=(672, 452, 800, 580), nachthell=(808, 452, 936, 580), tasten_drucker=(0, 656, 512, 1016))
def zelle(n): a = LAGE.get(n) or LAGE['']; return tuple(v / GR for v in a)


def scheibe(n, mat, name, r, z, mx=None, k=36):
    """Kreisscheibe mit einem quadratischen Bildausschnitt."""
    a, b, c, d = zelle(name); w = np.linspace(0, 2 * np.pi, k + 1)[:-1]; P = np.c_[np.r_[0, r * np.cos(w)], np.r_[0, r * np.sin(w)], np.full(k + 1, z)]; U = np.c_[a + (P[:, 0] / r * .5 + .5) * (c - a), b + (.5 - P[:, 1] / r * .5) * (d - b)]; T = [(0, i + 1, (i + 1) % k + 1) for i in range(k)]
    if mx is not None: P = P @ A(mx)[:3, :3].T + A(mx)[:3, 3]
    n.dazu(P, T, mat, None, U); return n


ZWEI = {'heben': ('heben', 'senken'), 'fluegel': ('tuerfreigabe', 'fluegel'), 'spurweite': ('asrlampe', 'asr'), 'kinderwagen': ('', 'kinderwagen'), 'geblaese': ('ventilator', 'ventilator'), 'fenster_l': ('auf', 'ab'), 'fenster_r': ('auf', 'ab')}
ZEIGT = {'scheibe': 'frontscheibe', 'spiegel': 'spiegelheizung', 'umluft': 'ventilator', 'luefter': 'dachluefter', 'sitzheizung': 'podest', 'ruecksperre': 'nothalt', 'warnblink': 'warnblinker'}
def tasten():
    im = Image.new('RGB', (GR, GR), (18, 19, 21)); d = ImageDraw.Draw(im)
    for n in WIPPENBILDER:
        a, b, c, e = LAGE[n]; rot = n == 'warnblink'; g = A([176, 18, 20] if rot else [21, 22, 24], float); v = np.linspace(1.25, .85, e - b + 4)[:, None, None] * np.ones((1, c - a + 4, 1)) * g; im.paste(Image.fromarray(np.clip(v, 0, 255).astype(np.uint8)), (a - 2, b - 2)); m = (a + c) / 2
        d.rounded_rectangle([m - 22, b + 9, m + 22, b + 15], 3, fill=(120, 126, 130) if not rot else (226, 90, 84)); ob, un = ZWEI.get(n, ('', n)); f = (238, 84, 66) if n in ('heben', 'absenken') else HELL
        ob and SY.zeichen(im, ob, m, b + 46, 44, f); un and SY.zeichen(im, ZEIGT.get(un, un), m, e - 40, 46, f)
    # Lichtschalter: Zeichen rund um den Griff
    a, b, c, e = LAGE['lichtschalter']; d.rectangle([a, b, c, e], fill=(17, 18, 20)); mx, my = (a + c) / 2, (b + e) / 2; d.ellipse([mx - 120, my - 120, mx + 120, my + 120], outline=(60, 64, 68), width=2)
    for w, z, k in ((118, '0', 26), (90, 'A', 26), (62, 'standlicht', 40), (34, 'abblendlicht', 40), (212, 'nebel', 44), (-118, 'nebelschluss', 0)):
        x, y = mx + 92 * math.cos(math.radians(w)), my - 92 * math.sin(math.radians(w)); t_(d, (x, y), z, 30, art='SemiBold') if z in '0A' else SY.male(im, SY.lampe(0, True, z == 'nebelschluss'), x, y, 42, HELL) if z.startswith('nebel') else SY.zeichen(im, z, x, y, k, HELL)
    # Türtaster, leuchtend rot, mit zwei Türflügeln
    for n, t in (('tuer1', '1'), ('tuer2', '2'), ('tuerzu', '')):
        a, b, c, e = LAGE[n]; k = c - a; y, x = np.mgrid[0:k, 0:k]; r = np.hypot(x - k / 2, y - k / 2) / (k / 2); g = A([205, 16, 18]) * (1.12 - .42 * np.clip(r, 0, 1)[..., None] ** 2); im.paste(Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)), (a, b)); m = ((a + c) / 2, (b + e) / 2); SY.male(im, u(SY.rahmenform(rrecht(-.26, -.30, -.03, .30, .02), .028), SY.rahmenform(rrecht(.03, -.30, .26, .30, .02), .028)), m[0], m[1], 78, (70, 6, 8)); t and t_(d, (m[0], m[1]), t, 30, (255, 236, 232), 'Bold')
    for k in 'DNR': a, b, c, e = LAGE['gang_' + k]; v = np.linspace(1.2, .85, e - b)[:, None, None] * np.ones((1, c - a, 1)) * A([20, 21, 23.]); im.paste(Image.fromarray(v.astype(np.uint8)), (a, b)); t_(d, ((a + c) / 2, (b + e) / 2), k, 62, art='SemiBold')
    # Schild der Feststellbremse: Pfeil und P-Zeichen
    a, b, c, e = LAGE['park']; d.rectangle([a, b, c, e], fill=(18, 19, 21)); d.rounded_rectangle([a + 3, b + 3, c - 3, e - 3], 16, fill=(236, 238, 238)); SY.male(im, u(pfeil((0, 0), (-.46, 0), .016, .07), pfeil((0, 0), (.46, 0), .016, .07)), a + 86, b + 84, 120, (20, 20, 22)); [(SY.male(im, SY.klammer(wort('P', .30)), a + x, b + 84, 78, (20, 20, 22)), SY.male(im, SY.form(z), a + x, b + y, 26, (20, 20, 22))) for x, z, y in ((178, 'auf', 34), (178, 'ab', 138))]
    a, b, c, e = LAGE['notaus']; d.rectangle([a, b, c, e], fill=(190, 20, 20)); t_(d, ((a + c) / 2, b + 26), 'NOT', 30, art='Bold'); t_(d, ((a + c) / 2, b + 56), 'AUS', 30, art='Bold')
    a, b, c, e = LAGE['warnschild']; d.rectangle([a, b, c, e], fill=(200, 24, 24)); SY.male(im, SY.form('hupe'), (a + c) / 2, (b + e) / 2, 90, HELL)
    return im


# ---------------------------------------------------------------- Kombiinstrument: Ausschnitt und Lage der Zifferblätter auf der Ebene PK
FELD = (-.216, -.108, .216, .108); K = 2048 / (FELD[2] - FELD[0]); TACHO, DREH, R_T, R_D = (-.1300, .0045), (.1384, .0035), .0468, .0468
W_V = lambda v: 211 - 2.067 * v; W_N = lambda n: 199 - 7.98 * n / 100                        # Winkel in Grad, rechts = 0, gegen den Uhrzeigersinn
TFT = (-.0457, -.0378, .0543, .0400)                            # Farbbildschirm in der Mitte
LEUCHTEN = ['links', 'fernlicht', 'nebel', 'bustuer', 'parken', 'haltebremse', 'absenken', 'haltewunsch', 'warnung', 'rechts']; LY, LX = .0590, [-.0632 + i * .0150 for i in range(10)]
LFARBE = {'links': (52, 226, 92), 'rechts': (52, 226, 92), 'fernlicht': (70, 130, 255), 'nebel': (52, 226, 92), 'bustuer': (255, 52, 38), 'parken': (255, 52, 38), 'haltebremse': (255, 186, 28), 'absenken': (255, 186, 28), 'haltewunsch': (255, 186, 28), 'warnung': (255, 186, 28)}
def _xy(x, y): return (x - FELD[0]) * K, (FELD[3] - y) * K
def kombi():
    """Zifferblätter ohne Zeiger auf schwarzem Grund, Weiß mit silbernem Ring; Kontrollleuchten dunkel angedeutet."""
    B, H = 2048, int(round((FELD[3] - FELD[1]) * K)); im = Image.new('RGB', (B, H), (9, 10, 11)); d = ImageDraw.Draw(im)
    def P(m, w, q): x, y = _xy(*m); return x + q * K * math.cos(math.radians(w)), y - q * K * math.sin(math.radians(w))
    def ring(m, r, b, f): x, y = _xy(*m); d.ellipse([x - r * K, y - r * K, x + r * K, y + r * K], outline=f, width=int(b * K))
    def flaeche(m, r, f): x, y = _xy(*m); d.ellipse([x - r * K, y - r * K, x + r * K, y + r * K], fill=f)
    for m, r in ((TACHO, R_T), (DREH, R_D)): flaeche(m, r, (20, 21, 23)); ring(m, r, .0013, (236, 239, 240)); flaeche(m, r * .60, (11, 12, 13))
    for i in range(25): gr = i % 4 == 0; d.line([P(TACHO, W_V(i * 5), R_T * 1.04), P(TACHO, W_V(i * 5), R_T * (1.155 if i % 2 == 0 else 1.11))], fill=HELL, width=9 if gr else 7 if i % 2 == 0 else 4)
    for v in range(0, 121, 10): t_(d, P(TACHO, W_V(v), R_T * (.80 if v < 100 else .775)), str(v), K * (.0058 if v % 20 == 0 else .0040), art='SemiBold' if v % 20 == 0 else 'Medium')
    for v in (30, 50): d.line([P(TACHO, W_V(v), R_T * 1.04), P(TACHO, W_V(v), R_T * 1.13)], fill=(240, 60, 44), width=7)
    t_(d, P(TACHO, -50, R_T * .74), 'km/h', K * .0030, (196, 200, 203)); x, y = _xy(TACHO[0] + .0015, TACHO[1] - R_T * .50); d.rounded_rectangle([x - .0155 * K, y - .0070 * K, x + .0155 * K, y + .0070 * K], 8, fill=(26, 32, 30), outline=(60, 64, 66), width=3)
    for a, b, f in ((1000, 1750, (40, 168, 86)), (2800, 3000, (206, 40, 32))):
        q = [P(DREH, W_N(v), R_D * 1.045) for v in np.linspace(a, b, 30)] + [P(DREH, W_N(v), R_D * 1.115) for v in np.linspace(b, a, 30)]; d.polygon(q, fill=f)
    for i in range(31): gr = i % 5 == 0; d.line([P(DREH, W_N(i * 100), R_D * 1.04), P(DREH, W_N(i * 100), R_D * (1.16 if gr else 1.11))], fill=HELL, width=9 if gr else 4)
    for i in range(0, 31, 5): t_(d, P(DREH, W_N(i * 100), R_D * .79), str(i), K * .0062, art='SemiBold')
    t_(d, P(DREH, -62, R_D * .80), '1/min × 100', K * .0026, (196, 200, 203))
    a, b = _xy(TFT[0], TFT[3]); c, e = _xy(TFT[2], TFT[1]); d.rounded_rectangle([a - 12, b - 12, c + 12, e + 12], 14, fill=(5, 6, 7), outline=(34, 36, 39), width=3)
    for x, z in zip(LX, LEUCHTEN): SY.zeichen(im, z, *_xy(x, LY), K * .0092, (40, 43, 46))
    return im


def leuchten():
    """Leuchtende Fassung der Kontrollleuchten: zehn Felder nebeneinander, je 96 × 96."""
    im = Image.new('RGBA', (960, 96), (0, 0, 0, 0))
    for i, z in enumerate(LEUCHTEN): SY.zeichen(im, z, 48 + i * 96, 48, 80, (*LFARBE[z], 255))
    return im


def bildschirm(text=True):
    """Farbbildschirm im Kombiinstrument: Kopfzeile, Fahrstufe, nächster Halt, Tür- und Luftzustand."""
    B, H = 768, 610; im = Image.new('RGB', (B, H), (8, 14, 24)); d = ImageDraw.Draw(im); d.rectangle([0, 0, B, 84], fill=(18, 40, 74)); d.rectangle([0, H - 92, B, H], fill=(14, 24, 40)); d.line([0, 84, B, 84], fill=(74, 130, 200), width=3); d.line([0, H - 92, B, H - 92], fill=(44, 78, 122), width=2)
    d.rounded_rectangle([26, 320, B - 26, 500], 14, outline=(44, 78, 122), width=3); SY.zeichen(im, 'bustuer', 70, H - 46, 64, (120, 150, 190)); t_(d, (50, 366), 'Nächster Halt', 38, (150, 176, 208), anker='lm')
    if text: t_(d, (28, 44), '13:42', 50, anker='lm', art='SemiBold'); t_(d, (B - 28, 44), '18 °C', 46, anker='rm'); t_(d, (150, 200), 'N', 190, art='SemiBold'); t_(d, (B - 40, 168), '146 218 km', 50, (190, 204, 220), anker='rm'); t_(d, (B - 40, 240), '8,4 bar', 50, (190, 204, 220), anker='rm'); t_(d, (50, 436), 'Theaterplatz', 62, anker='lm', art='SemiBold'); t_(d, (130, H - 46), 'Türen zu', 44, (150, 220, 160), anker='lm')
    return im


# ---------------------------------------------------------------- Fahrersitz, Bordrechner, Fahrscheindrucker
def sitzmitte():
    """Gewebe der Sitzmitte: kurze helle Stiche in versetzten Reihen auf Schwarz (Kachel 64 mm)."""
    B = 256; r = np.random.default_rng(5); a = np.full((B, B, 3), 27., float) + r.normal(0, 3.2, (B, B, 1)); a[:, ::4] *= .86; im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for j in range(16):
        for i in range(8): x = (i * 32 + (16 if j % 2 else 0) + 6) % B; y = j * 16 + 5; d.line([x, y, x + 9, y + 3], fill=(126, 131, 138), width=3)
    return im


def rechner(text=True):
    """Bordrechner über der linken Düse: Linie und Ziel, Uhr, Verspätung, die nächsten Halte, Tastenleiste."""
    B, H = 1024, 640; im = Image.new('RGB', (B, H), (10, 16, 26)); d = ImageDraw.Draw(im); d.rectangle([0, 0, B, 108], fill=(22, 52, 96)); d.rectangle([0, H - 104, B, H], fill=(18, 28, 44))
    for i, w in enumerate(('Linie', 'Ziel', 'Halt', 'Ansage', 'Funk')): x = 14 + i * 202; d.rounded_rectangle([x, H - 90, x + 188, H - 14], 12, fill=(40, 62, 96), outline=(76, 108, 152), width=3); t_(d, (x + 94, H - 52), w, 36)
    d.rounded_rectangle([24, 236, B - 24, 352], 14, fill=(30, 70, 46), outline=(84, 196, 120), width=3)
    if text:
        t_(d, (26, 54), '2', 84, anker='lm', art='Bold'); t_(d, (110, 54), 'Lauterer Höhe', 56, anker='lm', art='SemiBold'); t_(d, (B - 26, 54), '13:42', 60, anker='rm', art='SemiBold'); t_(d, (26, 172), 'pünktlich', 60, (120, 226, 150), anker='lm', art='SemiBold'); t_(d, (B - 26, 172), 'Kurs 204', 44, (150, 176, 208), anker='rm')
        for y, n, z, f in ((294, 'Theaterplatz', '13:43', HELL), (404, 'Ketschentor', '13:45', (176, 190, 208)), (482, 'Klinikum', '13:48', (176, 190, 208))): t_(d, (50, y), n, 54, f, anker='lm', art='SemiBold' if y < 300 else 'Medium'); t_(d, (B - 50, y), z, 50, f, anker='rm')
    return im


def druckerbild(text=True):
    """Fahrscheindrucker: oben der Farbschirm mit Fahrkarten, darunter die Tasten (512 × 768)."""
    B, H = 512, 768; im = Image.new('RGB', (B, H), (24, 26, 29)); d = ImageDraw.Draw(im); d.rectangle([0, 0, B, 330], fill=(12, 22, 36)); d.rectangle([0, 0, B, 62], fill=(22, 52, 96)); t_(d, (20, 31), 'Fahrkarten', 34, anker='lm', art='SemiBold')
    for i, (n, p) in enumerate((('Einzel', '1,80'), ('Kind', '0,90'), ('Tag', '4,60'), ('Gruppe', '7,90'))): x, y = 14 + i % 2 * 246, 76 + i // 2 * 124; d.rounded_rectangle([x, y, x + 234, y + 112], 10, fill=(38, 88, 142), outline=(104, 156, 210), width=3); t_(d, (x + 117, y + 36), n, 36, art='SemiBold'); text and t_(d, (x + 117, y + 82), p, 38, (255, 232, 150), art='SemiBold')
    for i in range(16):
        x, y = 20 + i % 4 * 120, 352 + i // 4 * 100; z = '123-456-789-0..'[i // 4 * 4 + i % 4] if i < 15 else ''; f = {3: (176, 40, 34), 7: (196, 150, 24), 11: (60, 96, 140), 15: (34, 132, 62)}.get(i, (58, 62, 67)); d.rounded_rectangle([x, y, x + 110, y + 88], 12, fill=f, outline=(90, 95, 100), width=2); t_(d, (x + 55, y + 44), {3: 'C', 7: '‹', 11: 'Info', 12: '0', 13: '00', 14: ',', 15: 'OK'}.get(i, z), 40 if i in (11, 15) else 50, art='SemiBold')
    return im


def preisbild(text=True):
    """Kleine Anzeige am Drucker zum Fahrgast hin."""
    im = Image.new('RGB', (384, 184), (8, 14, 24)); d = ImageDraw.Draw(im); text and (t_(d, (20, 44), 'Einzel', 44, (160, 186, 216), anker='lm', art='SemiBold'), t_(d, (364, 122), '1,80 €', 92, (255, 226, 130), anker='rm', art='SemiBold')); return im


def bilder(text=True): return {'c2_tasten': tasten(), 'c2_kombi': kombi(), 'c2_leuchten': leuchten(), 'c2_tft': bildschirm(text), 'c2_fsitz': sitzmitte(), 'c2_rechner': rechner(text), 'c2_drucker': druckerbild(text), 'c2_preis': preisbild(text)}


if __name__ == '__main__':
    import sys; [b.save(f'{sys.argv[1]}/{n}.png') for n, b in bilder().items()]
