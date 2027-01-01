"""Bilder für den Fahrerplatz: Rundinstrumente, Fahrerdisplay mit Kontrollleuchten, Tasten, Bedienteile, Bordrechner, Stoffe. Alles eigene Zeichnungen.
Maße in Metern auf dem Pult (x nach rechts, y die Tafel hinauf); pult.py legt die Bilder an genau diese Stellen."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import haut                                                     # setzt den Pfad zu den Werkzeugen des Vito
import schriften as VS
import symbole as SY

A = np.asarray; HELL = (232, 236, 238)
def f_(g, art='Medium'): return ImageFont.truetype(VS.INTER % art, max(6, int(round(g))))
def t_(d, xy, t, g, f=HELL, art='Medium', anker='mm'): d.text(xy, t, fill=f, font=f_(g, art), anchor=anker)

# ---------------------------------------------------------------- Lage der Anzeigen auf dem Pult
FELD = (-.190, -.052, .190, .172)                               # Ausschnitt des Instrumentenbildes
K = 2048 / (FELD[2] - FELD[0])                                  # Bildpunkte je Meter
UHR_R, UHR_L = .0545, .0195                                     # Halbmesser der großen und kleinen Zifferblätter
DREHZAHL, TEMPO = (-.116, .072), (.116, .072)
KLEIN = {'Tank': (-.156, -.006), 'Kuehl': (-.0735, -.006), 'Luft1': (.0735, -.006), 'Luft2': (.156, -.006)}
KN = .42                                                        # Drehpunkt der kleinen Zeiger unter der Mitte
W_V = lambda v: 206 - 1.69 * v                                  # Tachowinkel in Grad (rechts = 0, gegen den Uhrzeigersinn)
W_N = lambda n: 183.5 - (n - 5) * 7.94                          # Drehzahl in 100/min
W_K = lambda k: 122 - 64 * k                                    # kleine Uhren 0…1
MITTE = (-.050, .014, .050, .156)                               # Mittelfeld: Display und Kontrollleuchten
DISPLAY = (-.0455, .1105, .0455, .1520)
LEUCHTEN = [['', '', 'gurt', '', 'filter', 'oelstand', ''], ['waschwasser', 'kneeling', 'getriebe', 'motor', '', '', ''], ['ecas', 'bremse', 'parken', 'warnung', 'vorgluehen', 'abs', 'asrlampe'], ['batterie', 'oel', 'bustuer', 'fernlicht', 'klima', 'kinderwagen', 'rampe'], ['halt', 'belag', 'frontscheibe', 'anhaenger', 'luke', 'haltewunsch', 'tempo']]
LX = [-.0408 + i * .0136 for i in range(7)]; LY = [.1010, .0890, .0640, .0492, .0344]; LG = .0118
ROT, GELB, GRUEN, BLAU = (255, 52, 38), (255, 186, 28), (52, 226, 92), (70, 130, 255)
FARBE = {'bremse': ROT, 'parken': ROT, 'warnung': ROT, 'oel': ROT, 'batterie': ROT, 'gurt': ROT, 'belag': ROT, 'ecas': ROT, 'bustuer': ROT, 'fernlicht': BLAU, 'anhaenger': GRUEN, 'klima': GRUEN, 'haltewunsch': GELB, 'tempo': GRUEN}
AN = ('parken', 'halt', 'bustuer')                               # leuchtet im Bild der Datei (Bus steht an der Haltestelle)


def instrumente():
    """Zifferblätter ohne Zeiger; das Mittelfeld und die kleinen Anzeigen liegen als eigenes Bild darüber."""
    B, H = 2048, int(round((FELD[3] - FELD[1]) * K)); im = Image.new('RGB', (B, H), (27, 29, 32)); d = ImageDraw.Draw(im); X = lambda x, y: ((x - FELD[0]) * K, (FELD[3] - y) * K)
    v = np.linspace(1.10, .82, H)[:, None, None] * np.ones((H, B, 1)); im = Image.fromarray(np.clip(np.asarray(im, float) * v + 0, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    def scheibe(m, r, f=(19, 20, 23)): x, y = X(*m); q = r * K; d.ellipse([x - q, y - q, x + q, y + q], fill=f)
    def P(m, w, q): x, y = X(*m); return x + q * K * math.cos(math.radians(w)), y - q * K * math.sin(math.radians(w))
    R = UHR_R
    # Drehzahlmesser: grüner und roter Leuchtbereich
    m = DREHZAHL; scheibe(m, R); [d.arc([X(*m)[0] - q * K, X(*m)[1] - q * K, X(*m)[0] + q * K, X(*m)[1] + q * K], 0, 360, fill=(46, 49, 53), width=3) for q in (R * .985,)]
    for i in range(27):
        a, b = 10 + i * 20 / 27 + .07, 10 + (i + 1) * 20 / 27 - .07; f = (36, 150, 62) if (a + b) / 2 < 23 else (196, 38, 30); d.polygon([P(m, W_N(a), R * .945), P(m, W_N(b), R * .945), P(m, W_N(b), R * .865), P(m, W_N(a), R * .865)], fill=f)
    for i in range(2, 34): gr = i % 5 == 0; (i < 10 or gr or i > 30) and d.line([P(m, W_N(i), R * .95), P(m, W_N(i), R * (.78 if gr else .87))], fill=HELL, width=9 if gr else 5)
    for i in range(5, 31, 5): t_(d, P(m, W_N(i), R * .645), str(i), R * K * .165, art='SemiBold')
    t_(d, (X(*m)[0] - R * K * .42, X(*m)[1] + R * K * .10), '×100', R * K * .070, (190, 195, 198)); t_(d, (X(*m)[0] - R * K * .42, X(*m)[1] + R * K * .18), '1/min', R * K * .070, (190, 195, 198))
    # Tacho mit roten Marken bei 30 und 50
    m = TEMPO; scheibe(m, R); d.arc([X(*m)[0] - R * .985 * K, X(*m)[1] - R * .985 * K, X(*m)[0] + R * .985 * K, X(*m)[1] + R * .985 * K], 0, 360, fill=(46, 49, 53), width=3)
    for i in range(26): gr = i % 4 == 0; mi = i % 2 == 0; d.line([P(m, W_V(i * 5), R * .95), P(m, W_V(i * 5), R * (.79 if gr else .84 if mi else .88))], fill=HELL, width=9 if gr else 6 if mi else 4)
    for i in range(0, 121, 20): t_(d, P(m, W_V(i), R * .645), str(i), R * K * .155, art='SemiBold')
    for i in (30, 50): t_(d, P(m, W_V(i), R * .70), str(i), R * K * .095, (236, 64, 48), 'SemiBold'); d.line([P(m, W_V(i), R * .95), P(m, W_V(i), R * .84)], fill=(236, 64, 48), width=7)
    t_(d, (X(*m)[0] + R * K * .60, X(*m)[1] + R * K * .22), '125', R * K * .085, art='SemiBold'); t_(d, (X(*m)[0], X(*m)[1] - R * K * .36), 'km/h', R * K * .10, (200, 204, 206)); [d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(120, 124, 126)) for x, y in ((X(*m)[0] - R * K * .74, X(*m)[1] + R * K * .56), (X(*m)[0] + R * K * .74, X(*m)[1] + R * K * .56))]
    # kleine Uhren
    for n, zahlen, rot, z in (('Tank', ((0, '0'), (.5, '1/2'), (1, 'MAX')), (0, .14), 'kraftstoff'), ('Kuehl', (), (.86, 1), 'kuehlmittel'), ('Luft1', ((0, '0'), (.5, '6'), (1, '12')), (0, .40), 'bremse'), ('Luft2', ((0, '0'), (.5, '6'), (1, '12')), (0, .40), 'bremse')):
        m = KLEIN[n]; r = UHR_L; scheibe(m, r); q = (m[0], m[1] - KN * r); rr = r * 1.18; x, y = X(*q)
        d.arc([x - rr * K, y - rr * K, x + rr * K, y + rr * K], -W_K(rot[0]), -W_K(rot[1]), fill=(226, 50, 38), width=7)
        for i in range(5): k = i / 4; d.line([P(q, W_K(k), rr), P(q, W_K(k), rr * (.83 if i % 2 == 0 else .90))], fill=HELL if not (rot[0] <= k <= rot[1]) else (226, 50, 38), width=5)
        for k, t in zahlen: t_(d, P(q, W_K(k) + (0 if k == .5 else 5 if k == 0 else -3), rr * .66), t, r * K * (.24 if len(t) < 3 else .17), art='SemiBold')
        SY.zeichen(im, z, X(m[0] + r * .52, 0)[0], X(0, m[1] - r * .36)[1], r * K * .50, (206, 210, 212)); n.startswith('Luft') and t_(d, (X(m[0] - r * .55, 0)[0], X(0, m[1] - r * .40)[1]), 'I' if n == 'Luft1' else 'II', r * K * .26, (206, 210, 212), 'SemiBold')
    x, y = X(0, -.006); d.rounded_rectangle([x - .0455 * K, y - .0165 * K, x + .0455 * K, y + .0165 * K], 22, fill=(20, 21, 24), outline=(44, 47, 51), width=3); return im


# ---------------------------------------------------------------- Mittelfeld und kleine Anzeigen: ein Bild, das der Betrachter laufend neu zeichnen kann
KA = 7000; AB, AH = 1024, 1024
FL = {'mitte': (0, 0, 700, 994), 'lcd_n': (704, 0, 1018, 112), 'lcd_v': (704, 118, 1018, 230), 'blink_l': (704, 236, 858, 362), 'blink_r': (864, 236, 1018, 362), 'licht': (704, 368, 816, 452), 'abgas': (822, 368, 934, 452), 'tacho': (704, 458, 1018, 552), 'heizung': (704, 558, 984, 648)}
LCD = (172, 190, 166); LT = (20, 27, 24)


def display(d, im, gang='N', zeilen=('Haltestelle', 'Coburg ZOB'), uhr='13:42', grad='18 °C'):
    """Inhalt des Fahrerdisplays: links Bremszeichen, Mitte Gang im Kasten, rechts Uhr und Außentemperatur, darunter zwei Zeilen."""
    x0, y0 = (DISPLAY[0] - MITTE[0]) * KA, (MITTE[3] - DISPLAY[3]) * KA; x1, y1 = (DISPLAY[2] - MITTE[0]) * KA, (MITTE[3] - DISPLAY[1]) * KA; d.rounded_rectangle([x0, y0, x1, y1], 16, fill=LCD, outline=(60, 66, 62), width=4)
    if gang is None: return                                       # leeres Feld
    SY.zeichen(im, 'halt', x0 + 78, y0 + 78, 104, LT); d.rectangle([x0 + 160, y0 + 22, x0 + 410, y0 + 134], outline=LT, width=5); [t_(d, (x0 + 200, y0 + 36 + i * 25), c, 25, LT, 'Bold') for i, c in enumerate('AUTO')]; t_(d, (x0 + 316, y0 + 78), gang, 104, LT, 'Bold'); t_(d, (x1 - 24, y0 + 50), uhr, 60, LT, 'SemiBold', 'rm'); t_(d, (x1 - 24, y0 + 108), grad, 40, LT, 'Medium', 'rm')
    d.line([(x0 + 14, y0 + 152), (x1 - 14, y0 + 152)], fill=LT, width=3); t_(d, (x0 + 24, y0 + 190), zeilen[0], 46, LT, 'SemiBold', 'lm'); t_(d, (x0 + 24, y0 + 246), zeilen[1], 46, LT, 'SemiBold', 'lm')


def vorlage():
    """Für Programme, die das Mittelfeld laufend neu zeichnen: links alle Leuchten aus, rechts alle an, ohne Texte."""
    im = Image.new('RGB', (2 * AB, AH)); im.paste(anzeige(None, False), (0, 0)); im.paste(anzeige(True, False), (AB, 0)); return im


def anzeige(alle=False, text=True):
    """alle: None = jede Leuchte aus, True = jede an, False = Bus steht an der Haltestelle."""
    im = Image.new('RGB', (AB, AH), (24, 26, 29)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 699, 993], 46, fill=(36, 39, 42), outline=(58, 62, 66), width=4); display(d, im) if text else display(d, im, '' if alle else None, ('', ''), '', '')
    for i, z in enumerate(LEUCHTEN):
        for j, n in enumerate(z):
            x, y = (LX[j] - MITTE[0]) * KA, (MITTE[3] - LY[i]) * KA
            if not n: d.rectangle([x - 20, y - 4, x + 20, y + 4], fill=(66, 70, 74)); continue
            an = alle or (alle is False and n in AN); f = FARBE.get(n, GELB); SY.zeichen(im, n, x, y, LG * KA, f if an else (74, 78, 82))
    for k, t in (('lcd_n', '13:42'), ('lcd_v', '512408,6')): x0, y0, x1, y1 = FL[k]; d.rounded_rectangle([x0, y0, x1, y1], 14, fill=LCD, outline=(50, 55, 52), width=4); text and t_(d, ((x0 + x1) / 2, (y0 + y1) / 2), t, 74 if k == 'lcd_n' else 66, LT, 'SemiBold')
    for k, z, f in (('blink_l', 'links', GRUEN), ('blink_r', 'rechts', GRUEN), ('licht', 'abblendlicht', GRUEN), ('abgas', 'partikel', GELB)): x0, y0, x1, y1 = FL[k]; d.rectangle([x0, y0, x1, y1], fill=(19, 20, 23) if k in ('licht', 'abgas') else (27, 29, 32)); an = alle or (alle is False and k == 'licht'); SY.zeichen(im, z, (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) * (.92 if 'blink' in k else .98), f if an else (52, 56, 58))
    x0, y0, x1, y1 = FL['tacho']; d.rectangle([x0, y0, x1, y1], fill=(148, 172, 116)); text and (t_(d, (x0 + 10, y0 + 26), '13:42', 34, LT, 'SemiBold', 'lm'), t_(d, (x1 - 10, y0 + 26), '0 km/h', 34, LT, 'SemiBold', 'rm'), t_(d, (x0 + 10, y0 + 68), '512408,6 km', 34, LT, 'SemiBold', 'lm'))
    x0, y0, x1, y1 = FL['heizung']; d.rectangle([x0, y0, x1, y1], fill=(150, 170, 120)); text and t_(d, ((x0 + x1) / 2, (y0 + y1) / 2), 'MO  13:42', 46, LT, 'SemiBold'); return im


# ---------------------------------------------------------------- Tasten: Feld 128 × 256 je Taste, 8 × 4
TASTEN = ['asr', 'retarder', 'motorstart', 'motorstop', 'rollo', 'nebel', 'innenlicht', 'zahltisch', 'birne', 'warnblinker', 'heben', 'senken', 'kneeling', 'kneeling_auto', 'notheben', 'schulbus', 'tuerfreigabe', 'tuersperre', 'kinderwagen', 'rampe', 'podest', 'spiegelheizung', 'dachluefter', 'mikrofon', 'frontscheibe', 'rueckwaerts', 'hupe', 'batterie', 'luke', 'leer', 'notaus', 'nothalt']
def tasten():
    im = Image.new('RGB', (1024, 1024), (40, 42, 45)); d = ImageDraw.Draw(im)
    for i, n in enumerate(TASTEN):
        x, y = i % 8 * 128, i // 8 * 256; rot, gelb = n in ('warnblinker', 'notaus', 'nothalt', 'notheben'), n in ('tuerfreigabe', 'kneeling'); f = A((150, 20, 18) if rot else (214, 158, 22) if gelb else (58, 61, 65), float); v = np.interp(np.arange(256), [0, 26, 120, 136, 236, 255], [1.28, 1.12, .92, 1.06, 1.0, .74])[:, None, None]; im.paste(Image.fromarray(np.clip(f * v * np.ones((256, 128, 3)), 0, 255).astype(np.uint8)), (x, y)); s = (24, 24, 26) if gelb else (238, 240, 240)
        if n == 'leer': continue
        if n not in ('heben', 'senken', 'luke', 'kinderwagen'): [d.rounded_rectangle([x + 64 + v - 9, y + 46, x + 64 + v + 9, y + 82], 6, fill=(30, 12, 12) if not gelb else (110, 66, 8), outline=tuple(int(q * .55) for q in f), width=2) for v in ((-18, 18) if n == 'nebel' else (0,))]
        if n == 'kinderwagen': SY.zeichen(im, 'kinderwagen_aus', x + 64, y + 72, 84, s); SY.zeichen(im, 'kinderwagen', x + 64, y + 182, 84, s)
        elif n == 'luke': SY.zeichen(im, 'auf', x + 64, y + 62, 64, s); SY.zeichen(im, 'luke', x + 64, y + 128, 80, s); SY.zeichen(im, 'ab', x + 64, y + 196, 64, s)
        else: SY.zeichen(im, n, x + 64, y + 176, 100, s)
    return im


# ---------------------------------------------------------------- Bedienteile auf einem gemeinsamen Bild
TF = {'klima': (0, 0, 1100, 420), 'dtco': (1104, 0, 2044, 274), 'radio': (1104, 280, 2044, 554), 'heizung': (0, 426, 560, 700), 'licht': (0, 706, 300, 1006), 'gang': (306, 706, 606, 1006), 'tuer1': (612, 706, 762, 856), 'tuer2': (768, 706, 918, 856), 'tuerzu': (612, 862, 762, 1012), 'schild': (924, 706, 1324, 1016), 'spiegel': (1330, 706, 1530, 1016), 'sitz': (1536, 706, 2044, 860), 'notruf': (1536, 866, 1786, 1016), 'loescher': (1792, 866, 1912, 1016), 'marke': (566, 426, 1098, 700), 'schluessel': (1918, 866, 2044, 1016), 'blick': (1104, 560, 2044, 700)}
def bedienteile():
    im = Image.new('RGB', (2048, 1024), (44, 46, 49)); d = ImageDraw.Draw(im); W, G = (236, 238, 238), (150, 154, 158)
    # Heizen, Lüften, Kühlen: drei Drehregler, links Lüftungsschlitz, oben und rechts Tasten
    x0, y0, x1, y1 = TF['klima']; d.rectangle([x0, y0, x1, y1], fill=(66, 71, 74)); d.rounded_rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], 34, outline=(22, 24, 27), width=10); d.rounded_rectangle([40, 80, 78, 340], 19, fill=(20, 21, 23))
    for i, cx in enumerate((236, 490, 744)):
        cy = 210; [d.arc([cx - 108, cy - 108, cx + 108, cy + 108], a, b, fill=W, width=8) for a, b in (((150, 222), (246, 294), (318, 390), (54, 126)) if i == 0 else ())]
        if i == 1:
            for k in range(11): w0, w1 = 140 + k * 24.5, 140 + (k + 1) * 24.5 - 2.5; c = tuple(int(v) for v in A((60, 120, 220)) * (1 - k / 10) + A((226, 52, 40)) * (k / 10)); d.arc([cx - 114, cy - 114, cx + 114, cy + 114], w0, w1, fill=c, width=26)
        if i == 2: d.polygon([(cx + 114 * math.cos(math.radians(w)), cy + 114 * math.sin(math.radians(w))) for w in range(140, 401, 6)] + [(cx + (112 - 24 * (w - 140) / 260) * math.cos(math.radians(w)), cy + (112 - 24 * (w - 140) / 260) * math.sin(math.radians(w))) for w in range(400, 139, -6)], fill=W)
        d.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], fill=(34, 36, 39))
    for a, z in ((-128, 'gurt'), (-52, 'frontscheibe'), (90, 'podest')): SY.zeichen(im, z, 236 + 142 * math.cos(math.radians(a)), 210 + 142 * math.sin(math.radians(a)), 50, W)
    SY.zeichen(im, 'ventilator', 744, 60, 44, W); SY.zeichen(im, 'kuehlmittel', 490, 58, 44, W)
    for i, z in enumerate(('klima', 'bustuer', 'dachluefter', 'flamme', 'uhr')): y = 26 + i * 76; d.rounded_rectangle([920, y, 1056, y + 64], 10, fill=(48, 51, 55), outline=(20, 22, 24), width=4); SY.zeichen(im, z, 976, y + 32, 52, W); d.ellipse([1026, y + 24, 1042, y + 40], fill=(40, 200, 90) if i in (0, 2) else (26, 40, 30))
    # Digitaler Tachograph
    x0, y0, x1, y1 = TF['dtco']; d.rectangle([x0, y0, x1, y1], fill=(34, 36, 39)); d.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(62, 65, 69), width=3); d.rounded_rectangle([x0 + 40, y0 + 54, x0 + 456, y0 + 160], 8, fill=(18, 20, 22)); [d.rounded_rectangle([x0 + 44 + i * 84, y0 + 176, x0 + 118 + i * 84, y0 + 226], 8, fill=(52, 55, 59), outline=(20, 21, 23), width=3) for i in range(5)]; [t_(d, (x0 + 81 + i * 84, y0 + 201), t, 30, W, 'SemiBold') for i, t in ((0, '1'), (4, '2'))]; [SY.zeichen(im, 'auf', x0 + 81 + i * 84, y0 + 203, 40, W) for i in (1, 3)]
    d.rounded_rectangle([x0 + 500, y0 + 34, x1 - 26, y0 + 236], 10, fill=(40, 42, 46), outline=(20, 21, 23), width=3); cx, cy = x0 + 676, y0 + 135; d.ellipse([cx - 76, cy - 76, cx + 76, cy + 76], fill=(54, 57, 61), outline=(20, 21, 23), width=4); d.line([(cx - 74, cy), (cx + 74, cy)], fill=(20, 21, 23), width=3); d.line([(cx, cy - 74), (cx, cy + 74)], fill=(20, 21, 23), width=3); SY.zeichen(im, 'auf', cx, cy - 46, 40, W); SY.zeichen(im, 'ab', cx, cy + 48, 40, W); t_(d, (cx + 44, cy), 'OK', 24, W, 'Bold'); d.ellipse([x1 - 92, y0 + 60, x1 - 60, y0 + 92], fill=(70, 74, 78), outline=(16, 16, 18), width=4); d.rectangle([x0 + 30, y0 + 250, x0 + 480, y0 + 257], fill=(12, 12, 13)); d.rectangle([x0 + 520, y0 + 250, x1 - 40, y0 + 257], fill=(12, 12, 13)); t_(d, (x0 + 40, y0 + 28), 'Fahrtschreiber', 24, G, 'Medium', 'lm')
    # Funk- und Ansagegerät
    x0, y0, x1, y1 = TF['radio']; d.rectangle([x0, y0, x1, y1], fill=(30, 32, 35)); d.rectangle([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(60, 63, 67), width=3); d.rounded_rectangle([x0 + 220, y0 + 40, x0 + 690, y0 + 142], 8, fill=(16, 34, 30)); t_(d, (x0 + 240, y0 + 74), 'Leitstelle', 40, (120, 240, 190), 'SemiBold', 'lm'); t_(d, (x0 + 240, y0 + 118), 'Kanal 3   bereit', 30, (90, 190, 150), 'Medium', 'lm'); [d.rounded_rectangle([x0 + 220 + i * 80, y0 + 168, x0 + 290 + i * 80, y0 + 226], 8, fill=(54, 57, 61), outline=(18, 19, 20), width=3) for i in range(6)]; [t_(d, (x0 + 255 + i * 80, y0 + 197), str(i + 1), 28, W, 'SemiBold') for i in range(6)]
    for cx in (x0 + 112, x1 - 122): d.ellipse([cx - 76, y0 + 61, cx + 76, y0 + 213], fill=(20, 21, 23))
    # Zusatzheizung mit Uhr
    x0, y0, x1, y1 = TF['heizung']; d.rounded_rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 4], 26, fill=(36, 38, 41), outline=(70, 74, 78), width=4); d.rectangle([x0 + 40, y0 + 40, x0 + 330, y0 + 134], fill=(14, 15, 16)); [(d.rounded_rectangle([x, y, x + 84, y + 64], 10, fill=(58, 61, 65), outline=(18, 19, 20), width=3), SY.zeichen(im, z, x + 42, y + 32, 48, W)) for x, y, z in ((40, y0 + 172, 'uhr'), (140, y0 + 172, 'ab'), (240, y0 + 172, 'auf'), (400, y0 + 60, 'flamme'), (400, y0 + 160, 'ventilator'))]
    # Lichtschalter und Gangwahl
    x0, y0, x1, y1 = TF['licht']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d.rectangle([x0, y0, x1, y1], fill=(26, 27, 30)); d.ellipse([cx - 146, cy - 146, cx + 146, cy + 146], fill=(34, 36, 39), outline=(66, 70, 74), width=5); t_(d, (cx + 120 * math.cos(math.radians(-90)), cy - 118), '0', 34, W, 'SemiBold'); SY.zeichen(im, 'standlicht', cx + 118 * math.cos(math.radians(-55)), cy + 118 * math.sin(math.radians(-55)), 48, W); SY.zeichen(im, 'abblendlicht', cx + 118 * math.cos(math.radians(-20)), cy + 118 * math.sin(math.radians(-20)), 46, W)
    x0, y0, x1, y1 = TF['gang']; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d.rectangle([x0, y0, x1, y1], fill=(26, 27, 30)); d.ellipse([cx - 146, cy - 146, cx + 146, cy + 146], fill=(34, 36, 39), outline=(66, 70, 74), width=5); [t_(d, (cx + 118 * math.cos(math.radians(w)), cy + 118 * math.sin(math.radians(w))), t, 40, (255, 96, 70) if t == 'R' else W, 'Bold') for t, w in GANGWINKEL]
    # Türtaster
    for k, t in (('tuer1', '1'), ('tuer2', '2'), ('tuerzu', '')): x0, y0, x1, y1 = TF[k]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; d.rectangle([x0, y0, x1, y1], fill=(206, 24, 20) if t else (222, 224, 222)); s = (250, 246, 244) if t else (150, 20, 18); SY.zeichen(im, 'tuer1' if t else 'tuerfreigabe', cx, cy - 6, 96, s); t and t_(d, (cx, cy + 52), t, 34, s, 'Bold')
    # Schild mit Maßen und Gewicht
    x0, y0, x1, y1 = TF['schild']; d.rectangle([x0, y0, x1, y1], fill=(20, 21, 23)); d.rounded_rectangle([x0 + 10, y0 + 10, x1 - 10, y0 + 104], 8, fill=(214, 60, 28)); t_(d, ((x0 + x1) / 2, y0 + 57), 'Höhe 2,88 m', 50, (255, 250, 240), 'Bold'); d.rounded_rectangle([x0 + 10, y0 + 114, x1 - 10, y1 - 10], 8, fill=(236, 204, 40)); [t_(d, (x0 + 26, y0 + 146 + i * 46), a, 32, (20, 20, 20), 'SemiBold', 'lm') for i, a in enumerate(('Länge', 'Breite', 'Gewicht', 'Plätze'))]; [t_(d, (x1 - 26, y0 + 146 + i * 46), a, 32, (20, 20, 20), 'Bold', 'rm') for i, a in enumerate(('11,98 m', '2,50 m', '18 t', '36 + 1'))]
    # Spiegelverstellung, Sitztasten, Notruf, Feuerlöscher, Marke
    x0, y0, x1, y1 = TF['spiegel']; d.rounded_rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], 18, fill=(50, 53, 57), outline=(18, 19, 21), width=4); cx = (x0 + x1) / 2; SY.zeichen(im, 'auf', cx, y0 + 34, 44, W); SY.zeichen(im, 'ab', cx, y0 + 206, 44, W); t_(d, (cx - 52, y0 + 274), 'L', 32, W, 'Bold'); t_(d, (cx + 52, y0 + 274), 'R', 32, W, 'Bold')
    x0, y0, x1, y1 = TF['sitz']; d.rectangle([x0, y0, x1, y1], fill=(78, 82, 87)); [(d.rounded_rectangle([x0 + 8 + i * 126, y0 + 10, x0 + 122 + i * 126, y1 - 10], 14, fill=(156, 161, 166), outline=(40, 42, 45), width=4), SY.zeichen(im, z, x0 + 65 + i * 126, (y0 + y1) / 2, 74, (34, 36, 39))) for i, z in enumerate(('auf', 'ab', 'flamme', 'uhr'))]
    x0, y0, x1, y1 = TF['notruf']; d.rounded_rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], 12, fill=(28, 92, 168)); t_(d, ((x0 + x1) / 2, y0 + 48), 'Notruf', 40, W, 'Bold'); t_(d, ((x0 + x1) / 2, y0 + 104), '112', 56, W, 'Bold')
    x0, y0, x1, y1 = TF['loescher']; d.rectangle([x0, y0, x1, y1], fill=(206, 24, 30)); d.rectangle([x0 + 5, y0 + 5, x1 - 5, y1 - 5], outline=W, width=4); d.rounded_rectangle([x0 + 44, y0 + 52, x0 + 80, y0 + 130], 8, fill=W); d.rectangle([x0 + 54, y0 + 36, x0 + 70, y0 + 54], fill=W); d.line([(x0 + 54, y0 + 38), (x0 + 30, y0 + 60), (x0 + 26, y0 + 104)], fill=W, width=7)
    x0, y0, x1, y1 = TF['schluessel']; d.rectangle([x0, y0, x1, y1], fill=(30, 32, 34)); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; [t_(d, (cx + 48 * math.cos(math.radians(w)), cy + 52 * math.sin(math.radians(w))), t, 24, W, 'SemiBold') for t, w in (('0', -150), ('1', -90), ('2', -30), ('3', 20))]
    x0, y0, x1, y1 = TF['blick']; d.rectangle([x0, y0, x1, y1], fill=(30, 31, 34)); t_(d, ((x0 + x1) / 2, (y0 + y1) / 2 - 24), 'Während der Fahrt nicht mit dem Fahrer sprechen', 34, W, 'SemiBold'); t_(d, ((x0 + x1) / 2, (y0 + y1) / 2 + 26), 'Bitte Fahrschein bereithalten', 28, G); return im
GANGWINKEL = [('R', -160), ('N', -125), ('D', -90), ('3', -55), ('2', -20), ('1', 15)]


# ---------------------------------------------------------------- Bordrechner mit Fahrscheinverkauf
def bildschirm(B=1024, H=672, linie='1402', ziel='Wüstenahorn', halte=(('Coburg ZOB', '13:42'), ('Theaterplatz', '13:44'), ('Markt', '13:46'), ('Ketschentor', '13:48')), lage=0):
    im = Image.new('RGB', (B, H), (22, 28, 38)); d = ImageDraw.Draw(im); W, G, BL = (240, 243, 246), (142, 154, 170), (34, 122, 190)
    d.rectangle([0, 0, B, 92], fill=(16, 52, 104)); d.rounded_rectangle([20, 16, 190, 76], 10, fill=(236, 240, 244)); t_(d, (105, 46), linie, 52, (16, 52, 104), 'Bold'); t_(d, (214, 46), ziel, 50, W, 'SemiBold', 'lm'); t_(d, (B - 24, 46), '13:42', 54, W, 'SemiBold', 'rm')
    for i, (t, u) in enumerate(halte): y = 142 + i * 66; f = i == lage; f and d.rounded_rectangle([16, y - 31, 628, y + 31], 10, fill=(36, 48, 66)); d.line([(48, y if i == 0 else y - 33), (48, y + 33 if i < 3 else y)], fill=BL, width=7); d.ellipse([34, y - 14, 62, y + 14], fill=W if f else BL, outline=BL, width=5); t_(d, (86, y), t, 38, W if f else (198, 206, 216), 'SemiBold' if f else 'Regular', 'lm'); t_(d, (610, y), u, 38, W if f else G, 'Medium', 'rm')
    d.rounded_rectangle([648, 110, B - 16, 390], 12, fill=(36, 48, 66)); t_(d, (668, 142), 'Fahrplanlage', 30, G, 'Medium', 'lm'); t_(d, (836, 222), '±0 min', 78, (96, 226, 130), 'Bold'); d.line([(668, 284), (B - 36, 284)], fill=(60, 76, 98), width=3); t_(d, (668, 318), 'Umlauf', 28, G, 'Medium', 'lm'); t_(d, (B - 36, 318), '14 / 3', 32, W, 'SemiBold', 'rm'); t_(d, (668, 360), 'Wagen', 28, G, 'Medium', 'lm'); t_(d, (B - 36, 360), '134', 32, W, 'SemiBold', 'rm')
    for i, (a, b, f) in enumerate((('Einzel', '2,40', BL), ('Kind', '1,20', BL), ('4er', '8,00', BL), ('Tag', '4,90', BL), ('Woche', '16,80', BL), ('Hund', '1,20', BL), ('Storno', '', (150, 44, 40)), ('Druck', '', (40, 138, 74)))): x = 16 + i % 4 * 250; y = 412 + i // 4 * 128; d.rounded_rectangle([x, y, x + 240, y + 116], 12, fill=f); t_(d, (x + 120, y + (44 if b else 58)), a, 38, W, 'SemiBold'); b and t_(d, (x + 120, y + 84), b + ' €', 30, (208, 226, 244), 'Medium')
    return im


def kunde(a='Guten Tag', b='Einzel  2,40 €'):
    """Anzeige für die Fahrgäste am Fahrscheindrucker."""
    im = Image.new('RGB', (540, 220), (18, 40, 34)); d = ImageDraw.Draw(im); t_(d, (270, 66), a, 74, (150, 255, 206), 'SemiBold'); t_(d, (270, 156), b, 66, (150, 255, 206), 'SemiBold'); return im


# ---------------------------------------------------------------- Stoffe und Narbung (kachelbar)
def _rausch(n, k, saat):
    z = np.random.default_rng(saat).normal(0, 1, (n, n)); f = np.fft.fftfreq(n) * n; r = np.hypot(*np.meshgrid(f, f)); a = np.real(np.fft.ifft2(np.fft.fft2(z) * np.exp(-((r - k) / (k * .45)) ** 2))); return a / a.std()


def narbung(n=256):
    """Narbung der Kunststoffteile als Normalenbild."""
    h = np.maximum(_rausch(n, 30, 4), -.6) * .55 + _rausch(n, 70, 5) * .18; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5; v = np.stack([-gx * .55, gy * .55, np.ones_like(h)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True); return Image.fromarray(np.clip(v * 127.5 + 127.5, 0, 255).astype(np.uint8))


def fahrerstoff(mitte=False, n=256):
    """Bezug des Fahrersitzes: feines Gewebe, in der Mitte mit kleinem Rautenmuster."""
    y, x = np.mgrid[0:n, 0:n]; g = np.where((x // 2 + y // 2) % 2 == 0, 1., .78) * (1 + .05 * _rausch(n, 40, 8)); f = np.array((74, 80, 88) if mitte else (50, 53, 59), float)
    if mitte: k = n // 8; r = (np.abs((x % k) - k / 2) + np.abs((y % k) - k / 2)) / k; g = g * np.where((r > .16) & (r < .27), 1.45, 1.)
    else: g = g * (1 + .12 * np.sin(x * 2 * np.pi / 8))
    return Image.fromarray(np.clip(f * g[..., None], 0, 255).astype(np.uint8))


def bilder(): return {'fh_instr': instrumente(), 'fh_anzeige': anzeige(), 'fh_tasten': tasten(), 'fh_tafeln': bedienteile(), 'bildschirm': bildschirm(), 'kunde': kunde(), 'narbe': narbung(), 'fahrerstoff': fahrerstoff(), 'fahrerstoff_mitte': fahrerstoff(True)}


if __name__ == '__main__':
    import sys
    for k, v in bilder().items(): v.save(sys.argv[1].replace('%', k)); print(k, v.size)
