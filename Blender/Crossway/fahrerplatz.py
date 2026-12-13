"""Fahrerplatz des Crossway (Armaturenbrett ab 2024, Red-Dot-Design): Armaturen, Lenkrad,
Schalterkonsole, Fahrersitz, Pedale und Fahrscheindrucker."""
import math
import numpy as np
from shapely.geometry import box, Polygon, Point
from shapely.ops import unary_union
import shapely
import shapely.affinity
import mapbox_earcut as earcut

import karosserie as K
import bau as B

PLATFORM_Z = 0.56          # Podest Fahrerplatz
WHEEL_C = np.array([5.24, 0.62, 1.28])
WHEEL_TILT = math.radians(34)   # Lenkradebene gegen die Waagrechte


# ------------------------------------------------------------------ Texturen
def _font(size, bold=True):
    from PIL import ImageFont
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, size)


# Kombiinstrument auf der gewölbten Brettfront: Lage der Elemente als (Winkel, Höhe), per Sichtstrahl aus dem
# Cockpitfoto auf die Front übertragen (12.12.). Die Textur überdeckt Winkel KOMBI_TH und Höhe KOMBI_Z.
KOMBI_TH = (17.5, -19.5)
KOMBI_Z = (1.095, 1.312)
KOMBI_PX = (2048, 920)
KOMBI = {
    "tacho": (10.33, 1.2470), "tacho_r": 0.052,
    "druck": [(13.70, 1.1927), (10.06, 1.1760)], "druck_r": 0.0235,
    "tft": [(4.83, 1.2792), (-6.92, 1.2589), (-9.75, 1.1542), (6.07, 1.1703)],      # oben links, oben rechts, ...
    "leuchten": [(1.81, 1.2911), (0.74, 1.2880)],
    "tasten": [(6.21, 1.1433), (3.82, 1.1354), (1.42, 1.1282), (-0.67, 1.1237), (-3.27, 1.1175), (-5.65, 1.1141)],
    "tasten_r": 0.0098,
    "rechts": (-17.3, 1.2175), "rechts_r": 0.048,
}


def kombi_px(th, z):
    W, H = KOMBI_PX
    return ((KOMBI_TH[0] - th) / (KOMBI_TH[0] - KOMBI_TH[1]) * W, (KOMBI_Z[1] - z) / (KOMBI_Z[1] - KOMBI_Z[0]) * H)


def kombi_m2px():
    d = 0.766
    return KOMBI_PX[0] / (math.radians(KOMBI_TH[0] - KOMBI_TH[1]) * d)


def tft_image(speed=0, gear="N"):
    """7-Zoll-TFT (Gangstufe, Bus-Grafik, Bordcomputer) als eigenes Bild 820 x 290."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1560, 400), (16, 17, 19))
    d = ImageDraw.Draw(im)
    X0, Y0, X1, Y1 = 470, 40, 1290, 330
    d.rounded_rectangle((X0, Y0, X1, Y1), 18, fill=(4, 8, 16), outline=(46, 50, 58), width=6)
    for y in range(Y0 + 8, Y1 - 8):
        t = (y - Y0) / (Y1 - Y0)
        d.line((X0 + 10, y, X1 - 10, y), fill=(int(8 + 14 * t), int(24 + 36 * t), int(48 + 62 * t)))
    for k in range(13):                                   # feine Strahlen
        d.line((880, Y1 - 14, 520 + k * 60, Y0 + 10), fill=(30, 62, 100), width=2)
    d.line((520, 300, 1010, 70), fill=(170, 200, 230), width=3)
    d.line((640, 312, 1130, 90), fill=(170, 200, 230), width=3)
    d.arc((1080, 60, 1300, 560), 180, 245, fill=(200, 220, 240), width=4)
    for k in range(40):                                   # J-förmige Leistungs-/Rekuperationsanzeige
        t = k / 39
        x = 560 + 50 * t
        yy = 100 + 170 * t
        d.ellipse((x - 18, yy - 6, x + 18, yy + 6), fill=(int(90 + 120 * t), int(150 + 80 * t), int(200 + 50 * t)))
    d.line((540, 280, 640, 280), fill=(200, 225, 245), width=4)
    d.rounded_rectangle((790, 120, 930, 230), 22, outline=(235, 242, 250), width=7)
    d.text((860, 175), f"{speed:d}", font=_font(84), fill=(240, 246, 252), anchor="mm")
    d.text((860, 262), "km/h", font=_font(26, False), fill=(190, 215, 240), anchor="mm")
    d.text((1200, 230), gear, font=_font(110, False), fill=(240, 246, 252), anchor="mm")
    d.text((500, 66), "13:01", font=_font(30), fill=(235, 240, 245), anchor="lm")
    d.rounded_rectangle((600, 92, 628, 116), 4, fill=(240, 170, 30))
    d.text((900, 80), "Linie 8  Coburg", font=_font(22, False), fill=(170, 200, 230), anchor="lm")
    d.text((500, 312), "643,2 km", font=_font(22, False), fill=(190, 210, 230), anchor="lm")
    d.text((1270, 312), "456 830 km", font=_font(22, False), fill=(190, 210, 230), anchor="rm")
    return im.crop((X0, Y0, X1, Y1))


def cluster_image(speed=0, gear="N"):
    """Kombiinstrument nach dem Cockpitfoto: links großer analoger Tacho, darunter die Doppelanzeige
    Vorratsdruck, Mitte 7-Zoll-TFT mit Kontrollleuchten und Tastenreihe, rechts Rundinstrument."""
    from PIL import Image, ImageDraw
    W, H = KOMBI_PX
    im = Image.new("RGB", (W, H), (16, 17, 19))
    d = ImageDraw.Draw(im)
    k = kombi_m2px()

    def dial(c, r_m, vmax, step, label, val, a0=135, a1=405, nums=True):
        cx, cy = kombi_px(*c)
        r = r_m * k
        s = r / 170.0
        d.ellipse((cx - r - 8 * s, cy - r - 8 * s, cx + r + 8 * s, cy + r + 8 * s), fill=(30, 31, 34))   # dunkle Einfassung (Foto: kein Chromring)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(6, 7, 9), outline=(70, 74, 80), width=max(2, int(5 * s)))
        a0, a1 = math.radians(a0), math.radians(a1)
        for i in range(0, vmax + 1, max(1, step // 4)):
            a = a0 + (a1 - a0) * i / vmax
            big = i % step == 0
            r1 = r - (26 if big else 14) * s
            col = (230, 232, 236) if i < vmax * 0.85 else (230, 60, 40)
            d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + (r - 6 * s) * math.cos(a), cy + (r - 6 * s) * math.sin(a)),
                   fill=col, width=max(1, int((4 if big else 2) * s)))
            if big and nums:
                tx, ty = cx + (r - 50 * s) * math.cos(a), cy + (r - 50 * s) * math.sin(a)
                d.text((tx, ty), str(i), font=_font(max(8, int(19 * s))), fill=(225, 228, 232), anchor="mm")
        a = a0 + (a1 - a0) * min(val, vmax) / vmax
        d.line((cx, cy, cx + (r - 22 * s) * math.cos(a), cy + (r - 22 * s) * math.sin(a)), fill=(236, 238, 242),
               width=max(2, int(7 * s)))                 # Nadel weiß wie auf dem Foto
        d.ellipse((cx - 16 * s, cy - 16 * s, cx + 16 * s, cy + 16 * s), fill=(40, 42, 46))
        d.text((cx, cy + r * 0.42), label, font=_font(max(8, int(20 * s)), False), fill=(150, 156, 164), anchor="mm")

    dial(KOMBI["tacho"], KOMBI["tacho_r"], 120, 10, "km/h", speed)     # Zahlen alle 10 km/h (Foto)
    for c in KOMBI["druck"]:                             # Doppelanzeige Vorratsdruck Kreis 1 / 2
        cx, cy = kombi_px(*c)
        r = KOMBI["druck_r"] * k
        d.ellipse((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), fill=(30, 31, 34))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(6, 7, 9), outline=(60, 64, 70), width=3)
        for i in range(9):
            a = math.radians(150 + 30 * i)
            d.line((cx + 0.72 * r * math.cos(a), cy + 0.72 * r * math.sin(a), cx + 0.92 * r * math.cos(a), cy + 0.92 * r * math.sin(a)),
                   fill=(225, 228, 232) if i < 7 else (220, 40, 30), width=3)
        d.line((cx, cy, cx + 0.75 * r * math.cos(math.radians(-30)), cy + 0.75 * r * math.sin(math.radians(-30))),
               fill=(235, 238, 242), width=5)
    dial(KOMBI["rechts"], KOMBI["rechts_r"], 10, 2, "bar", 8.4, 150, 390)
    # TFT: gedrehtes Rechteck an der oberen linken Ecke, Kanten nach den Fotoecken
    TL, TR, BR, BL = [np.array(kombi_px(*c)) for c in KOMBI["tft"]]
    e1 = (TR - TL) / np.linalg.norm(TR - TL)
    e2 = np.array([-e1[1], e1[0]])
    w = max((TR - TL) @ e1, (BR - BL) @ e1)
    h = ((BL - TL) @ e2 + (BR - TR) @ e2) / 2
    src = tft_image(speed, gear)
    sw, sh = src.size
    a_, b_, c_ = e1[0] * sw / w, e1[1] * sw / w, -(TL @ e1) * sw / w
    d_, e_, f_ = e2[0] * sh / h, e2[1] * sh / h, -(TL @ e2) * sh / h
    warped = src.transform((W, H), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=Image.BICUBIC)
    mask = Image.new("L", (sw, sh), 255).transform((W, H), Image.AFFINE, (a_, b_, c_, d_, e_, f_), resample=Image.BILINEAR)
    im.paste(warped, (0, 0), mask)
    d = ImageDraw.Draw(im)
    for c, col, ch in zip(KOMBI["leuchten"], [(255, 140, 0), (235, 50, 30)], "T!"):   # Kontrollleuchten
        cx, cy = kombi_px(*c)
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), outline=col, width=5)
        d.text((cx, cy), ch, font=_font(18), fill=col, anchor="mm")
    for c in KOMBI["tasten"]:                            # runde Tastenreihe unter dem TFT
        cx, cy = kombi_px(*c)
        r = KOMBI["tasten_r"] * k
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(26, 28, 32), outline=(80, 84, 92), width=3)
        d.ellipse((cx - r * 0.3, cy - r * 0.3, cx + r * 0.3, cy + r * 0.3), fill=(170, 175, 182))
    return np.array(im)


def label_image(labels, cols, rows, cw=96, ch=96, fg=(225, 228, 232), bg=(14, 15, 17), key=(36, 38, 42)):
    """Tastenfeld mit Beschriftung (Gangtasten, Türtasten)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (cols * cw, rows * ch), bg)
    d = ImageDraw.Draw(im)
    for i, t in enumerate(labels):
        c, r = i % cols, i // cols
        x0, y0 = c * cw + 8, r * ch + 8
        d.rounded_rectangle((x0, y0, x0 + cw - 16, y0 + ch - 16), 12, fill=key, outline=(80, 84, 92), width=2)
        col = (255, 60, 40) if t == "R" else fg
        d.text((x0 + (cw - 16) / 2, y0 + (ch - 16) / 2), t, font=_font(int(ch * 0.42)), fill=col, anchor="mm")
    return np.array(im)


def label_card_image():
    """Rot-weißes Hinweisetikett auf der Konsole."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (192, 128), (236, 236, 232))
    d = ImageDraw.Draw(im)
    d.rectangle((4, 4, 187, 123), outline=(200, 30, 30), width=6)
    d.text((96, 44), "ACHTUNG", font=_font(26), fill=(200, 30, 30), anchor="mm")
    for k in range(3):
        d.line((24, 74 + k * 14, 168, 74 + k * 14), fill=(120, 120, 120), width=4)
    return np.array(im)


def climate_image():
    """Klima-/Radiobedienteil mit LCD."""
    from PIL import Image, ImageDraw
    W, H = 520, 200
    im = Image.new("RGB", (W, H), (18, 19, 22))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((150, 30, 500, 110), 10, fill=(70, 110, 90))
    d.text((170, 70), "21.5°C   AUTO", font=_font(40), fill=(20, 30, 25), anchor="lm")
    for k in range(5):
        x = 150 + k * 72
        d.rounded_rectangle((x, 130, x + 58, 180), 8, fill=(36, 38, 42), outline=(80, 84, 92), width=2)
    d.ellipse((20, 40, 120, 140), fill=(36, 38, 42), outline=(90, 94, 100), width=3)
    d.rectangle((60, 50, 72, 90), fill=(40, 120, 230))
    d.rectangle((60, 90, 72, 130), fill=(220, 50, 40))
    return np.array(im)


def weave_image(n=256, base=(50, 50, 53), seed=5):
    """Feines Stoffgewebe (dunkelgrau) für den Fahrersitz."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n]
    w = ((x // 2 + y // 2) % 2) * 8 + ((x // 8 + y // 8) % 2) * 4
    a = np.stack([np.full((n, n), c, float) for c in base], -1) + w[..., None] + rng.normal(0, 4, (n, n, 1))
    return np.clip(a, 0, 255).astype(np.uint8)


ICON_N = 16                 # Piktogramme je Zeile im Atlas (2 Zeilen: ohne / mit LED)


def icon_atlas_image():
    """Piktogramme der Wippschalter (weiß auf Schwarz), Zeile 0 ohne, Zeile 1 mit LED-Fenster.
    0 Abblendlicht, 1 Nebelscheinwerfer, 2 Innenlicht, 3 Wischer, 4 Scheibenheizung, 5 Gebläse,
    6 Kneeling, 7 Rollstuhlrampe, 8 Tür, 9 Haltestellenbremse, 10 ASR aus, 11 Spiegelheizung,
    12 Zielanzeige, 13 Fahrerplatzleuchte, 14 Klima, 15 Stopp-Anforderung."""
    from PIL import Image, ImageDraw
    S = 128
    im = Image.new("RGB", (ICON_N * S, 2 * S), (36, 37, 40))
    d = ImageDraw.Draw(im)
    c = (222, 225, 230)
    for row in range(2):
        for i in range(ICON_N):
            ox, oy = i * S, row * S
            cx, cy = ox + S / 2, oy + S * 0.56
            if i in (0, 1):            # Scheinwerfer: D-Form mit Strahlen
                d.chord((cx - 6, cy - 26, cx + 46, cy + 26), 90, 270, outline=c, width=7)
                d.line((cx + 20, cy - 26, cx + 20, cy + 26), fill=c, width=7)
                for k in (-18, -6, 6, 18):
                    d.line((cx - 44, cy + k + 8, cx - 14, cy + k), fill=c, width=6)
                if i == 1:
                    d.arc((cx - 50, cy - 40, cx + 10, cy + 40), 300, 60, fill=c, width=6)
            elif i == 2:               # Innenlicht (Glühlampe)
                d.ellipse((cx - 20, cy - 34, cx + 20, cy + 6), outline=c, width=7)
                d.rectangle((cx - 11, cy + 8, cx + 11, cy + 24), outline=c, width=6)
            elif i == 3:               # Wischer
                d.arc((cx - 40, cy - 30, cx + 40, cy + 50), 200, 340, fill=c, width=7)
                d.line((cx, cy + 24, cx - 22, cy - 22), fill=c, width=7)
                d.ellipse((cx - 6, cy + 18, cx + 6, cy + 30), fill=c)
            elif i == 4:               # Frontscheibenheizung
                d.polygon([(cx - 42, cy + 28), (cx + 42, cy + 28), (cx + 32, cy - 28), (cx - 32, cy - 28)], outline=c, width=6)
                for k in (-16, 0, 16):
                    d.line((cx + k, cy + 18, cx + k + 6, cy + 4, cx + k - 6, cy - 8, cx + k, cy - 20), fill=c, width=5)
            elif i == 5:               # Gebläse
                for a in (90, 210, 330):
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    d.ellipse((cx + ca * 17 - 13, cy - sa * 17 - 13, cx + ca * 17 + 13, cy - sa * 17 + 13), fill=c)
                d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(36, 37, 40))
            elif i == 6:               # Kneeling: Bus mit Pfeil nach unten
                d.rounded_rectangle((cx - 44, cy - 14, cx + 30, cy + 18), 6, outline=c, width=6)
                d.ellipse((cx - 30, cy + 12, cx - 16, cy + 26), fill=c)
                d.ellipse((cx + 8, cy + 12, cx + 22, cy + 26), fill=c)
                d.line((cx + 42, cy - 40, cx + 42, cy + 10), fill=c, width=6)
                d.polygon([(cx + 32, cy + 4), (cx + 52, cy + 4), (cx + 42, cy + 20)], fill=c)
            elif i == 7:               # Rollstuhl
                d.ellipse((cx - 8, cy - 44, cx + 6, cy - 30), fill=c)
                d.line((cx - 2, cy - 26, cx - 2, cy + 2, cx + 22, cy + 2, cx + 30, cy + 26), fill=c, width=7)
                d.arc((cx - 34, cy - 12, cx + 14, cy + 36), 90, 330, fill=c, width=7)
            elif i == 8:               # Tür mit Pfeilen
                d.rectangle((cx - 24, cy - 36, cx + 24, cy + 36), outline=c, width=6)
                d.line((cx, cy - 36, cx, cy + 36), fill=c, width=5)
                d.polygon([(cx - 6, cy), (cx - 18, cy - 9), (cx - 18, cy + 9)], fill=c)
                d.polygon([(cx + 6, cy), (cx + 18, cy - 9), (cx + 18, cy + 9)], fill=c)
            elif i == 9:               # Haltestellenbremse: (H)
                d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), outline=c, width=7)
                d.arc((cx - 48, cy - 40, cx - 12, cy + 40), 120, 240, fill=c, width=6)
                d.arc((cx + 12, cy - 40, cx + 48, cy + 40), 300, 60, fill=c, width=6)
                d.text((cx, cy), "H", font=_font(44), fill=c, anchor="mm")
            elif i == 10:              # ASR aus: Fahrzeug mit Schleuderspuren
                d.rounded_rectangle((cx - 26, cy - 34, cx + 26, cy + 4), 8, outline=c, width=6)
                for k in (-1, 1):
                    d.line((cx + k * 18, cy + 10, cx + k * 6, cy + 22, cx + k * 22, cy + 34), fill=c, width=5)
                d.text((cx + 34, cy - 30), "OFF", font=_font(18), fill=c, anchor="mm")
            elif i == 11:              # Spiegelheizung
                d.rounded_rectangle((cx - 30, cy - 34, cx + 30, cy + 34), 12, outline=c, width=6)
                for k in (-12, 4, 20):
                    d.line((cx - 16, cy + k, cx - 6, cy + k - 8, cx + 6, cy + k, cx + 16, cy + k - 8), fill=c, width=5)
            elif i == 12:              # Zielanzeige
                d.rectangle((cx - 44, cy - 20, cx + 44, cy + 20), outline=c, width=6)
                d.text((cx, cy), "123", font=_font(26), fill=c, anchor="mm")
            elif i == 13:              # Fahrerplatzleuchte
                d.polygon([(cx - 26, cy - 14), (cx + 26, cy - 14), (cx + 12, cy - 36), (cx - 12, cy - 36)], outline=c, width=6)
                d.ellipse((cx - 10, cy - 2, cx + 10, cy + 18), fill=c)
                d.pieslice((cx - 24, cy + 20, cx + 24, cy + 64), 180, 360, fill=c)
            elif i == 14:              # Klima: Schneeflocke
                for a in (0, 60, 120):
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    d.line((cx - ca * 34, cy - sa * 34, cx + ca * 34, cy + sa * 34), fill=c, width=6)
            else:                      # Haltewunsch: Glocke
                d.chord((cx - 28, cy - 30, cx + 28, cy + 36), 180, 360, fill=c)
                d.rectangle((cx - 28, cy + 2, cx + 28, cy + 14), fill=c)
                d.ellipse((cx - 7, cy + 16, cx + 7, cy + 30), fill=c)
            if row == 1:               # LED-Fenster
                d.rounded_rectangle((cx - 22, oy + 8, cx + 22, oy + 20), 4, fill=(255, 150, 20) if i % 3 else (70, 230, 90))
    return np.array(im)


def quad_uv(mb, mat, c, ex, ey, uvr):
    u0, v0, u1, v1 = uvr
    c, ex, ey = map(np.asarray, (c, ex, ey))
    P = np.array([c - ex - ey, c + ex - ey, c + ex + ey, c - ex + ey])
    n = np.cross(ex, ey)
    n = n / np.linalg.norm(n)
    mb.add(P, [(0, 1, 2, 3)], mat, normals=np.tile(n, (4, 1)), uvs=np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]),
           flip_to=np.tile(n, (4, 1)))


def rocker_bank(mb, M, c, n, ex, cols, rows, pw, ph, icons=None, depth=0.009, led=()):
    """Feld aus 3D-Wippschaltern. c: Mitte auf der Trägerfläche, n: Normale (zum Fahrer), ex: nach rechts (Fahrersicht).
    pw, ph: Rastermaß. icons: Atlasindex je Schalter (None = ohne), led: Indizes mit LED-Fenster."""
    n = np.asarray(n, float); n /= np.linalg.norm(n)
    ex = np.asarray(ex, float); ex = ex - n * np.dot(ex, n); ex /= np.linalg.norm(ex)
    ey = np.cross(n, ex)
    Rr = np.column_stack([-n, -ex, ey])
    for r in range(rows):
        for k in range(cols):
            i = r * cols + k
            p = c + ex * ((k + 0.5) - cols / 2) * pw + ey * (rows / 2 - (r + 0.5)) * ph
            w, h = pw - 0.0035, ph - 0.0035
            B.add_rounded_box(mb, M["taste_schwarz"], (depth, w, h), min(0.0025, w * 0.12), p + n * depth / 2, rot=Rr, seg=1)
            B.add_rounded_box(mb, M["panel"], (0.0015, w * 0.92, 0.0012), 0.0004, p + n * (depth + 0.0002) - ey * h * 0.08, rot=Rr, seg=1)
            if icons is not None and icons[i] is not None:
                ic = icons[i]
                rw = 1 if i in led else 0
                uvr = (ic / ICON_N, 1 - (rw + 1) / 2, (ic + 1) / ICON_N, 1 - rw / 2)
                s = min(w, h) * 0.42
                quad_uv(mb, M["piktogramme"], p + n * (depth + 0.0005) + ey * (h / 2 - s * 1.15), ex * s, ey * s, uvr)



def printer_screen_image():
    """Startbild des Fahrscheindruckers (wird im Spiel live ersetzt)."""
    from PIL import Image, ImageDraw
    W, H = 800, 480
    im = Image.new("RGB", (W, H), (236, 240, 244))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 60), fill=(0, 70, 140))
    d.text((20, 30), "Fahrschein", font=_font(30), fill=(255, 255, 255), anchor="lm")
    d.text((W - 20, 30), "Linie 8  ·  Zone 1", font=_font(24, False), fill=(255, 255, 255), anchor="rm")
    labels = ["Einzelfahrt", "Einzel Kind", "Tageskarte", "4-Fahrten", "Kurzstrecke", "Zuschlag"]
    prices = ["2,30 €", "1,20 €", "5,20 €", "8,40 €", "1,60 €", "1,00 €"]
    for i, (l, p) in enumerate(zip(labels, prices)):
        x = 20 + (i % 3) * 260
        y = 80 + (i // 3) * 150
        d.rounded_rectangle((x, y, x + 240, y + 130), 14, fill=(255, 255, 255), outline=(0, 70, 140), width=3)
        d.text((x + 120, y + 45), l, font=_font(26), fill=(20, 30, 40), anchor="mm")
        d.text((x + 120, y + 92), p, font=_font(30, False), fill=(0, 90, 170), anchor="mm")
    d.rounded_rectangle((20, 390, 380, 460), 14, fill=(30, 150, 60))
    d.text((200, 425), "Drucken", font=_font(30), fill=(255, 255, 255), anchor="mm")
    d.rounded_rectangle((420, 390, 780, 460), 14, fill=(200, 60, 50))
    d.text((600, 425), "Storno", font=_font(30), fill=(255, 255, 255), anchor="mm")
    return np.array(im)


# ------------------------------------------------------------------ Hilfen
def quad(mb, mat, c, ex, ey, uv=True):
    """Rechteck mit Mitte c und Halbachsen ex, ey (3D-Vektoren), Normale = ex × ey."""
    c, ex, ey = map(np.asarray, (c, ex, ey))
    P = np.array([c - ex - ey, c + ex - ey, c + ex + ey, c - ex + ey])
    n = np.cross(ex, ey)
    n = n / np.linalg.norm(n)
    mb.add(P, [(0, 1, 2, 3)], mat, normals=np.tile(n, (4, 1)),
           uvs=np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) if uv else None, flip_to=np.tile(n, (4, 1)))


def prism_xz(mb, mat, profile_xz, y0, y1):
    """Prisma: Profil in (x, z), extrudiert von y0 bis y1."""
    g = Polygon(profile_xz).buffer(0)
    B.extrude_2d(mb, mat, g, y1 - y0, lambda xy, h: np.column_stack([xy[:, 0], np.full(len(xy), y0 + h), xy[:, 1]]))


_INNER_CACHE = {}


def x_inner(y, z, wall=0.04):
    """x der Innenseite der Frontwand (Haut minus Wandstärke entlang der Normalen) bei (y, z)."""
    key = (round(float(z), 4), round(float(wall), 4))      # Wandstärke gehört zum Schlüssel
    tab = _INNER_CACHE.get(key)
    if tab is None:
        us = np.linspace(K.XF_C - 0.05, K.U4 + 0.05, 400)
        zz = np.full_like(us, key[0])
        P = K.surface(us, zz) - K.normal(us, zz) * wall
        o = np.argsort(P[:, 1])
        ys, xs = P[o, 1], P[o, 0]
        # gleiche y (Seitenwandteil hinter der Ecke): größtes x behalten, damit die Tabelle eindeutig bleibt
        keep_y, keep_x = [ys[0]], [xs[0]]
        for yv, xv in zip(ys[1:], xs[1:]):
            if yv - keep_y[-1] < 1e-4:
                keep_x[-1] = max(keep_x[-1], xv)
            else:
                keep_y.append(yv); keep_x.append(xv)
        tab = (np.array(keep_y), np.array(keep_x))
        _INNER_CACHE[key] = tab
    return np.interp(y, tab[0], tab[1])          # außerhalb: Randwert


def prism_xz_inside(mb, mat, profile_xz, y0, y1, n=24, step=0.03, wall=0.04):
    """Wie prism_xz, aber vorn an die gekrümmte Innenseite der Front angepasst (Ecken)."""
    g = shapely.geometry.polygon.orient(Polygon(profile_xz).buffer(0), 1.0)
    ring = B.densify_ring(np.asarray(g.exterior.coords), step)
    ys = np.linspace(y0, y1, n + 1)
    m = len(ring)
    V = np.zeros((n + 1, m, 3))
    for i, y in enumerate(ys):
        for k, (x, z) in enumerate(ring):
            V[i, k] = (min(x, x_inner(y, z, wall)), y, z)
    # Mantel: je Profilkante ein Streifen; Normalen je Punkt, über flache Knicke (< 35°) gemittelt
    Ty = np.gradient(V, axis=0)
    left, right, outs = [], [], []
    for k in range(m):
        k2 = (k + 1) % m
        d = ring[k2] - ring[k]
        out = np.array([d[1], 0.0, -d[0]])        # rechts der Laufrichtung (Profil gegen den Uhrzeigersinn)
        E = V[:, k2] - V[:, k]
        nl, nr = np.cross(Ty[:, k], E), np.cross(Ty[:, k2], E)
        for nn in (nl, nr):
            nn *= np.sign(np.sum(nn * out, axis=1, keepdims=True) + 1e-12)
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        left.append(nl); right.append(nr); outs.append(out)
    for k in range(m):                            # Punkt k: rechtes Ende von Streifen k-1, linkes von Streifen k
        a, b = right[k - 1], left[k]
        cosang = np.sum(a * b, axis=1, keepdims=True)
        avg = a + b
        avg /= np.maximum(np.linalg.norm(avg, axis=1, keepdims=True), 1e-12)
        smooth = cosang > math.cos(math.radians(35))
        right[k - 1] = np.where(smooth, avg, a)
        left[k] = np.where(smooth, avg, b)
    for k in range(m):
        k2 = (k + 1) % m
        P = np.concatenate([V[:, k], V[:, k2]])
        N = np.concatenate([left[k], right[k]])
        F = [(i, i + 1, n + 1 + i + 1, n + 1 + i) for i in range(n)]
        mb.add(P, F, mat, normals=N, flip_to=np.tile(outs[k], (len(P), 1)))
    # Deckel
    idx = np.asarray(earcut.triangulate_float64(ring, np.array([m], np.uint32))).reshape(-1, 3).tolist()
    for i, sgn in ((0, -1.0), (n, 1.0)):
        mb.add(V[i], idx, mat, flip_to=np.tile((0.0, sgn, 0.0), (m, 1)))


def d_ring(n=72, r=0.235, flat=0.19):
    """Lenkradkranz in D-Form (unten abgeflacht), lokale Koordinaten (a, b)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        a, b = r * math.cos(t), r * math.sin(t)
        if b < -flat:
            b = -flat - (b + flat) * 0.15
        pts.append((a, b))
    return np.array(pts)


# ------------------------------------------------------------------ Aufbau
def materials(bus):
    from crossway import np_image
    M = bus.M
    # Farben nach dem Iveco-Cockpitfoto: helle Oberseite, mittelgraue Konsole, dunkle Instrumentenfront
    M["armatur"] = B._principled("Armaturen Hellgrau", (0.205, 0.205, 0.2), rough=0.62)
    M["armatur_mittel"] = B._principled("Armaturen Mittelgrau", (0.085, 0.092, 0.11), rough=0.55)
    M["armatur_grau"] = B._principled("Armaturen Grau", (0.115, 0.12, 0.13), rough=0.55)
    M["konsole"] = B._principled("Konsole Blaugrau", (0.13, 0.14, 0.18), rough=0.5)
    M["etikett"] = B.image_material("Etikett Konsole", np_image("Etikett", label_card_image()), rough=0.4)
    M["armatur_dunkel"] = B._principled("Armaturen Dunkelgrau", (0.028, 0.029, 0.032), rough=0.5)
    M["panel"] = B._principled("Schalttafel Schwarz", (0.010, 0.010, 0.011), rough=0.35, coat=0.3)
    M["lenkrad"] = B._principled("Lenkrad Leder", (0.032, 0.033, 0.036), rough=0.55)
    # Prallpolster, Speichen und U-Bügel (Kunststoff): auf dem Foto heller als der Lederkranz (Messung Polster 129/117 sRGB gegen Render 112/82)
    M["prallpolster"] = B._principled("Lenkrad Prallpolster", (0.052, 0.054, 0.058), rough=0.6)
    M["lenkradtaste"] = B._principled("Lenkradtasten", (0.040, 0.041, 0.045), rough=0.45)
    M["silber"] = B._principled("Zierteile Silber", (0.62, 0.63, 0.65), rough=0.18, metal=1.0)
    # Chromleisten am Lenkrad: auf dem Foto eine schmale, seidenmatte Silberlinie, kein Spiegelchrom
    M["chrom_satin"] = B._principled("Lenkrad Chrom satiniert", (0.56, 0.57, 0.59), rough=0.3, metal=1.0)
    M["fahrersitz"] = B.image_material("Fahrersitz Stoff", np_image("Sitzstoff", weave_image()), rough=0.95)
    # Kissen: auf dem Pressefoto heller als die Lehne (Messung Foto 91/81 sRGB gegen Render 78/82 bei gleichem Stoff)
    M["sitzkissen"] = B.image_material("Fahrersitz Kissen", np_image("Sitzstoff hell", weave_image(base=(60, 60, 63), seed=6)), rough=0.95)
    M["gurt"] = B._principled("Gurt", (0.02, 0.02, 0.02), rough=0.8)
    M["rot_knopf"] = B._principled("Not-Aus Rot", (0.6, 0.02, 0.02), rough=0.3, coat=0.5)
    M["drucker"] = B._principled("Drucker Gehäuse", (0.06, 0.065, 0.07), rough=0.45)
    M["fahrschein"] = B._principled("Fahrschein Papier", (0.9, 0.9, 0.86), rough=0.8)
    M["taste"] = B._principled("Taste Grau", (0.3, 0.32, 0.34), rough=0.4)
    M["boden_fahrer"] = B.image_material("Boden Fahrerplatz", B.image_from_array("Bodenbelag", B.speckle_image()), rough=0.85)
    M["taste_schwarz"] = B._principled("Wippschalter", (0.016, 0.016, 0.018), rough=0.42)
    M["piktogramme"] = B.image_material("Piktogramme", np_image("Piktogramme", icon_atlas_image()), rough=0.42, emit_strength=0.08)
    M["kombi"] = B.image_material("Kombiinstrument", np_image("Kombiinstrument", cluster_image()), rough=0.15, emit_strength=1.4)
    M["gangtasten"] = B.image_material("Gangtasten", np_image("Gangtasten", label_image(["1", "2", "3", "D", "N", "R"], 1, 6)), rough=0.4, emit_strength=0.15)
    M["tuertasten"] = B.image_material("Türtasten", np_image("Tuertasten", label_image(["1", "2", "3", "A", "K", "X"], 2, 3)), rough=0.4, emit_strength=0.1)
    M["klima"] = B.image_material("Klimabedienteil", np_image("Klima", climate_image()), rough=0.3, emit_strength=0.5)
    M["druckerschirm"] = B.image_material("Drucker Bildschirm", np_image("Druckerschirm", printer_screen_image()), rough=0.15, emit_strength=1.2)


# ---------------------------------------------------------------- umlaufendes Armaturenbrett
C_DRV = np.array([4.86, 0.60])          # Bezugspunkt des Fahrers (Draufsicht): das Brett wölbt sich darum
DASH_TH = (-52.0, 40.0)                 # Winkelbereich (Grad, 0 = geradeaus, + = links)
GLASS_Z = 1.185                         # Brettabschluss an der Frontscheibe (Scheibe ab 1.175); Cockpitfoto: die
                                        # hellgraue Oberseite reicht sichtbar bis an die Scheibe
Y_END = 0.0                             # rechts endet das Fahrerbrett mit einer Seitenwand (Foto: daneben die tiefe Ablage)
# schwarze Blende rechts vom Kombiinstrument (Fotokontur, Winkel / Höhe auf der Brettfront)
RPANEL = [(-20.0, 1.333), (-22.4, 1.325), (-27.3, 1.310), (-31.9, 1.296), (-37.1, 1.277), (-41.9, 1.264), (-44.9, 1.257),
          (-48.5, 1.249), (-50.2, 1.238), (-51.0, 1.212), (-51.4, 1.180), (-51.0, 1.150), (-50.1, 1.113), (-48.9, 1.085),
          (-45.4, 1.026), (-40.6, 0.995), (-33.8, 0.993), (-26.9, 1.013), (-22.1, 1.032), (-19.6, 1.059), (-19.6, 1.158),
          (-19.8, 1.30)]
# Oberkante der Blende = Höhe der Brettfront rechts (Strahlen der Fotokontur auf die Brettfront, 12.12.)
RP_TH = [-54.0, -50.7, -48.5, -44.9, -41.9, -37.1, -31.9, -27.3, -22.4, -16.0]
RP_Z = [1.200, 1.232, 1.249, 1.257, 1.264, 1.277, 1.296, 1.310, 1.325, 1.355]
# Profile (Abstand d vom Bezugspunkt, Höhe z) vom Boden bis zur Frontscheibe; gleiche Punktzahl
_PZ = PLATFORM_Z
DASH_MID = np.array([(1.00, _PZ), (0.86, _PZ + 0.03), (0.82, 0.78), (0.77, 0.92), (0.735, 1.00), (0.72, 1.06),
                     (0.74, 1.13), (0.775, 1.315), (0.735, 1.335), (0.742, 1.356), (0.79, 1.372), (0.86, 1.358),
                     (0.97, 1.27), (1.22, 1.300)])
DASH_SIDE = np.array([(1.00, _PZ), (0.86, _PZ + 0.03), (0.82, 0.78), (0.77, 0.92), (0.74, 1.02), (0.725, 1.10),
                      (0.72, 1.16), (0.72, 1.22), (0.725, 1.255), (0.745, 1.272), (0.80, 1.282), (0.92, 1.288),
                      (1.06, 1.293), (1.22, 1.300)])
# linker Flügel über der Konsole: Gehäuse des Schalterblocks, oben höher
DASH_LWING = np.array([(1.00, _PZ), (0.86, _PZ + 0.03), (0.82, 0.78), (0.77, 0.92), (0.74, 1.02), (0.725, 1.10),
                       (0.72, 1.18), (0.725, 1.27), (0.742, 1.385), (0.765, 1.405), (0.85, 1.405), (0.98, 1.375),
                       (1.10, 1.335), (1.22, 1.300)])
# ganz links (neben dem Schalterblock): niedrig, Höhe des Konsolengehäuses mit dem Not-Aus
DASH_LOW = np.array([(1.00, _PZ), (0.86, _PZ + 0.03), (0.82, 0.78), (0.77, 0.92), (0.74, 1.02), (0.725, 1.10),
                     (0.72, 1.16), (0.722, 1.20), (0.73, 1.23), (0.76, 1.245), (0.86, 1.25), (0.98, 1.26),
                     (1.10, 1.275), (1.22, 1.285)])
# Materialien der Profilstreifen (Streifen k liegt zwischen Punkt k und k+1)
# Oberseite (Streifen 8 bis 12) hellgrau bis an die Scheibe wie im Cockpitfoto
DASH_MATS = ["armatur_mittel"] * 5 + ["armatur_dunkel"] * 3 + ["armatur"] * 5
X_WING = 5.525                          # Front des linken Flügels (knapp vor der Konsolenkante 5.50)


def _ss(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def dash_profile(th):
    if th >= 0:
        w = _ss((23.0 - th) / 6.0)
        wl = _ss((th - 35.0) / 4.0)
        return DASH_MID * w + (DASH_LWING * (1 - wl) + DASH_LOW * wl) * (1 - w)
    w = _ss((th + 20.0) / 4.0)
    return DASH_MID * w + side_profile(th) * (1 - w)


def side_profile(th):
    """Rechte Brettfront: hoch bis zur Oberkante der schwarzen Blende (Foto), Oberseite fällt zur Scheibe ab."""
    P = DASH_SIDE.copy()
    zt = float(np.interp(th, RP_TH, RP_Z)) + 0.014
    P[6, 1] = min(P[6, 1], zt - 0.075)
    P[7, 1] = zt - 0.035
    P[8, 1] = zt - 0.008
    P[9, 1] = zt + 0.006
    # Kuppe = Oberkante der Front (Punkt 9); davor fällt die helle Oberseite gleichmäßig bis zur Scheibe
    zc = P[9, 1]
    for k, d in ((10, 0.80), (11, 0.88), (12, 1.00)):
        s_ = (d - 0.745) / (1.22 - 0.745)
        P[k] = (d, GLASS_Z + (zc - GLASS_Z) * (1.0 - s_ ** 1.5))
    P[13] = (1.22, GLASS_Z)                      # an der Scheibe (auch dort, wo die Seitenwand schneidet)
    return P


def dash_scale(th):
    """Grundriss: links wird das Brett zur Ebene x = X_WING gestreckt statt um den Fahrer zu laufen."""
    if th <= 0:
        return 1.0
    return max(1.0, (X_WING - C_DRV[0]) / (0.725 * math.cos(math.radians(th))))


def dash_point(th, d, z, wall=0.11):
    t = math.radians(th)
    d = d * dash_scale(th)
    s_, c_ = math.sin(t), math.cos(t)
    if abs(s_) > 1e-6:                              # an der Seitenwand entlang des Strahls kürzen statt y abzuschneiden
        d = min(d, (math.copysign(1.20, s_) - C_DRV[1]) / s_)
    if s_ < 0:                                      # rechts: Seitenwand des Fahrerbretts bei y = Y_END
        d = min(d, (Y_END - C_DRV[1]) / s_)
    def over(dd):
        return C_DRV[0] + dd * c_ - float(x_inner(C_DRV[1] + dd * s_, z, wall))
    if over(d) > 0:                                 # an der Frontwand ebenfalls entlang des Strahls kürzen (Bisektion)
        lo, hi = 0.0, d
        for _ in range(30):
            mid = (lo + hi) / 2
            if over(mid) > 0:
                hi = mid
            else:
                lo = mid
        d = lo
    return np.array([C_DRV[0] + d * c_, C_DRV[1] + d * s_, z])


def face_d(th, z):
    """Abstand der Brettfront (Fahrerseite) bei Winkel th und Höhe z."""
    pr = dash_profile(th)[2:8]
    return float(np.interp(z, pr[:, 1], pr[:, 0])) * dash_scale(th)


def dash_frame(th, tilt=0.0, yaw=None):
    """Lokales System an der Brettfront: Spalten (in das Brett hinein, links, oben), oben nach hinten geneigt.
    yaw: Blickrichtung der Fläche (Grad), sonst th."""
    t, tl = math.radians(th if yaw is None else yaw), math.radians(tilt)
    f = np.array([math.cos(t), math.sin(t), 0.0])
    l = np.array([-math.sin(t), math.cos(t), 0.0])
    u = np.array([0.0, 0.0, 1.0])
    return np.column_stack([f * math.cos(tl) - u * math.sin(tl), l, u * math.cos(tl) + f * math.sin(tl)])


def face_point(th, z, out=0.0):
    """Punkt auf der Brettfront einschließlich der oberen Rundung (Profilpunkte 2 bis 9)."""
    pr = dash_profile(th)[2:10]
    d = float(np.interp(z, pr[:, 1], pr[:, 0])) * dash_scale(th) - out
    t = math.radians(th)
    return np.array([C_DRV[0] + d * math.cos(t), C_DRV[1] + d * math.sin(t), z])


def face_patch(mb, mat, outline, out=0.003, dth=1.5, dz=0.02):
    """Fläche auf der gewölbten Brettfront; outline in (Winkel in Grad, Höhe), fein unterteilt, um out vorgesetzt."""
    sc = math.radians(1.0) * 0.73
    g = Polygon([(t * sc, z) for t, z in outline]).buffer(0)
    x0, y0, x1, y1 = g.bounds
    for a in np.arange(x0, x1, dth * sc):
        for b in np.arange(y0, y1, dz):
            cell = g.intersection(box(a, b, a + dth * sc, b + dz))
            if cell.is_empty:
                continue
            for p in B.as_polys(cell):
                ring = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]
                if len(ring) < 3 or p.area < 1e-9:
                    continue
                idx = np.asarray(earcut.triangulate_float64(ring, np.array([len(ring)], np.uint32))).reshape(-1, 3).tolist()
                P = np.array([face_point(t / sc, z, out) for t, z in ring])
                tow = np.column_stack([C_DRV[0] - P[:, 0], C_DRV[1] - P[:, 1], np.zeros(len(P))])
                mb.add(P, idx, mat, flip_to=tow)


def dash_pos(th, z, out=0.0):
    d = face_d(th, z) - out
    t = math.radians(th)
    return np.array([C_DRV[0] + d * math.cos(t), C_DRV[1] + d * math.sin(t), z])


def _d_end(th):
    """Abstand bis zur rechten Seitenwand des Fahrerbretts entlang des Strahls (unendlich links)."""
    s_ = math.sin(math.radians(th))
    return (Y_END - C_DRV[1]) / s_ if s_ < -1e-6 else 1e9


def _cut_profile(th, prof):
    """Profilpunkte jenseits der Seitenwand auf den Schnitt mit der Wand legen (unten wie oben)."""
    dcl = _d_end(th) - 0.0005
    P = np.array(prof, float)
    inside = P[:, 0] <= dcl
    if inside.all() or not inside.any():
        return P
    ks = np.where(inside)[0]
    k0, k1 = ks[0], ks[-1]

    def cross(a, b):
        t = (dcl - P[a, 0]) / (P[b, 0] - P[a, 0])
        return np.array([dcl, P[a, 1] + t * (P[b, 1] - P[a, 1])])
    out = P.copy()
    if k0 > 0:
        out[:k0] = cross(k0, k0 - 1)
    if k1 < len(P) - 1:
        out[k1 + 1:] = cross(k1, k1 + 1)
    return out


def dash_sweep(mb, M):
    ths = np.arange(DASH_TH[0], DASH_TH[1] + 0.01, 2.0)
    profs = np.array([_cut_profile(t, dash_profile(t)) for t in ths])
    nt, nr = profs.shape[:2]
    V = np.array([[dash_point(t, d, z) for d, z in profs[i]] for i, t in enumerate(ths)])
    cut = np.array([[d > _d_end(t) - 0.001 for d, z in profs[i]] for i, t in enumerate(ths)])
    # Abschluss an der Scheibe: die helle Oberseite endet an der Scheibeninnenseite knapp über deren Unterkante
    for i, t in enumerate(ths):
        d, z = profs[i][-1]
        if not cut[i, -1]:
            V[i, -1] = dash_point(t, d + 0.3, GLASS_Z, wall=0.022)
    Pt = np.gradient(V, axis=0)
    left, right = [], []
    for k in range(nr - 1):
        E = V[:, k + 1] - V[:, k]
        nl, nr_ = -np.cross(Pt[:, k], E), -np.cross(Pt[:, k + 1], E)
        for nn in (nl, nr_):
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        left.append(nl); right.append(nr_)
    # an der rechten Seitenwand abgeschnittene Profile: zusammenfallende Punkte übernehmen die Normale des Nachbarstreifens
    for k in range(nr - 1):
        deg = np.linalg.norm(V[:, k + 1] - V[:, k], axis=1) < 1e-5
        if k > 0:
            left[k][deg], right[k][deg] = right[k - 1][deg], right[k - 1][deg]
    for k in range(nr - 2, -1, -1):
        deg = np.linalg.norm(V[:, k + 1] - V[:, k], axis=1) < 1e-5
        if k < nr - 2:
            bad = deg & (np.abs(np.sum(left[k] * left[k], axis=1) - 1) > 1e-3)
            left[k][bad], right[k][bad] = left[k + 1][bad], left[k + 1][bad]
    for k in range(1, nr - 1):                   # Punkt k: oberes Ende von Streifen k-1, unteres von Streifen k
        a, b = right[k - 1], left[k]
        cosang = np.sum(a * b, axis=1, keepdims=True)
        avg = a + b
        avg /= np.maximum(np.linalg.norm(avg, axis=1, keepdims=True), 1e-12)
        sm = cosang > math.cos(math.radians(40))
        right[k - 1] = np.where(sm, avg, a)
        left[k] = np.where(sm, avg, b)
    for k in range(nr - 1):
        P = np.concatenate([V[:, k], V[:, k + 1]])
        N = np.concatenate([left[k], right[k]])
        F = [(i, i + 1, nt + i + 1, nt + i) for i in range(nt - 1)
             if np.linalg.norm(np.cross(P[nt + i + 1] - P[i], P[nt + i] - P[i + 1])) > 1e-7]
        thm = {f: (ths[f[0]] + ths[f[0] + 1]) / 2 for f in F}
        wing = [f for f in F if k >= 8 and thm[f] >= 24]                                # linker Flügel oben dunkelgrau
        # rechts: grauer Rahmen um Kniemodul und schwarze Blende (die Blende selbst liegt als eigene Fläche davor)
        frame = [f for f in F if (k <= 2 and thm[f] <= -10) or (3 <= k <= 7 and thm[f] <= -20)]
        rest = [f for f in F if f not in wing and f not in frame]
        mb.add(P, rest, M[DASH_MATS[k]], normals=N, flip_to=N)
        if frame:
            mb.add(P, frame, M["armatur_grau"], normals=N, flip_to=N)
        if wing:
            mb.add(P, wing, M["armatur_mittel"], normals=N, flip_to=N)
    # Seitenwand am rechten Brettende bis knapp unter die Oberseite (schließt das Brettinnere zur Türseite)
    tops = []
    for i in range(nt):
        ks = [k for k in range(8, nr) if cut[i, k]]
        if ks:
            tops.append((float(V[i, ks[0], 0]), float(V[i, ks[0], 2]) - 0.004))
    if len(tops) > 1:
        tops.sort()
        prof = [(tops[0][0], 0.36)] + tops + [(6.40, tops[-1][1]), (6.40, 0.36)]
        prism_xz_inside(mb, M["armatur_grau"], prof, Y_END - 0.004, Y_END - 0.0005, n=4, wall=0.11)
    # Enddeckel (Profil plus Rückkante)
    for i, sgn in ((0, -1.0), (nt - 1, 1.0)):
        pr = list(profs[i]) + [(1.22, _PZ)]
        P = np.array([dash_point(ths[i], d, z) for d, z in pr])
        keep = [0] + [k for k in range(1, len(P)) if np.linalg.norm(P[k] - P[k - 1]) > 1e-4]
        P = P[keep]
        ring2 = np.column_stack([np.hypot(P[:, 0] - C_DRV[0], P[:, 1] - C_DRV[1]), P[:, 2]])
        g = Polygon(ring2).buffer(0)
        if g.is_empty:
            continue
        g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g
        ring2 = np.asarray(g.exterior.coords)[:-1]
        idx = np.asarray(earcut.triangulate_float64(ring2, np.array([len(ring2)], np.uint32))).reshape(-1, 3).tolist()
        t = math.radians(ths[i])
        P = np.column_stack([C_DRV[0] + ring2[:, 0] * math.cos(t), C_DRV[1] + ring2[:, 0] * math.sin(t), ring2[:, 1]])
        tang = np.array([-math.sin(t), math.cos(t), 0.0]) * sgn
        mb.add(P, idx, M["armatur_mittel"], flip_to=np.tile(tang, (len(P), 1)))


def vent(mb, M, c, R, w, h, slats=4, vertical=False):
    """Luftdüse mit silbernem Rahmen; R: Spalten (hinein, links, oben)."""
    B.add_rounded_box(mb, M["silber"], (0.018, w, h), min(w, h) * 0.22, c, rot=R, seg=2)
    B.add_rounded_box(mb, M["panel"], (0.02, w - 0.014, h - 0.014), min(w, h) * 0.18, c - R[:, 0] * 0.003, rot=R, seg=2)
    for k in range(slats):
        if vertical:
            o = R[:, 1] * ((k + 0.5) / slats - 0.5) * (w - 0.02)
            sz = (0.022, 0.004, h - 0.02)
        else:
            o = R[:, 2] * ((k + 0.5) / slats - 0.5) * (h - 0.02)
            sz = (0.022, w - 0.02, 0.004)
        B.add_rounded_box(mb, M["armatur_dunkel"], sz, 0.0015, c - R[:, 0] * 0.004 + o, rot=R, seg=1)


def panel_quad(mb, mat, c, R, w, h):
    """Textur auf der Brettfront: Bild rechts = vom Fahrer aus rechts, oben = R oben."""
    quad(mb, mat, c, -R[:, 1] * w / 2, R[:, 2] * h / 2)


def orient_y(n):
    """Drehung, die die y-Achse (Drehkörperachse) auf n legt."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    a = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 0, 1.0])
    x = np.cross(n, a); x /= np.linalg.norm(x)
    z = np.cross(x, n)
    return np.column_stack([x, n, z])


def lathe_at(mb, mat, prof, c, n, segs=24):
    R = orient_y(n)
    P, F = B.lathe(prof, segs)
    P = P @ R.T + c
    mb.add(P, F, mat, flip_to=P - (c - np.asarray(n) * 0.5))


def dashboard(mb, M):
    dash_sweep(mb, M)
    face_patch(mb, M["panel"], RPANEL)
    door_side_dash(mb, M)
    # Kombiinstrument: gewölbt auf der Brettfront (folgt ihr, sonst verschwinden die Ränder dahinter)
    ths = np.linspace(KOMBI_TH[0], KOMBI_TH[1], 49)
    zs = np.linspace(KOMBI_Z[0], KOMBI_Z[1], 9)
    P = np.array([dash_pos(t, z, 0.006) for z in zs for t in ths])
    nu = len(ths)
    F = [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(len(zs) - 1) for i in range(nu - 1)]
    UV = np.array([((KOMBI_TH[0] - t) / (KOMBI_TH[0] - KOMBI_TH[1]), (z - KOMBI_Z[0]) / (KOMBI_Z[1] - KOMBI_Z[0]))
                   for z in zs for t in ths])
    tow = np.column_stack([C_DRV[0] - P[:, 0], C_DRV[1] - P[:, 1], np.zeros(len(P))])
    mb.add(P, F, M["kombi"], uvs=UV, flip_to=tow)
    # links: senkrechte Düse neben der Hutze, darüber hinaus der schwarze Schalterblock (5 x 4)
    R = dash_frame(20, 5, yaw=10)
    vent(mb, M, dash_pos(20, 1.31, 0.004), R, 0.058, 0.11, 5, vertical=True)
    # Schalterturm (Foto: dunkles Gehäuse, schwarzes Feld mit 7 x 2 hohen Wippen, darunter 6 kleine Schalter und Drehknopf)
    yw, tl = math.radians(20), math.radians(8)
    n = np.array([-math.cos(yw) * math.cos(tl), -math.sin(yw) * math.cos(tl), math.sin(tl)])
    ex = np.array([math.sin(yw), -math.cos(yw), 0.0])
    ey = np.cross(n, ex)
    Rt = np.column_stack([-n, -ex, ey])
    c = np.array([5.46, 1.023, 1.349])          # Mitte des Schalterfelds (Strahl durch die Feldmitte im Foto, vor der Brettfront)
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.13, 0.34, 0.25), 0.035, c - n * 0.069 - ey * 0.013 + ex * 0.005, rot=Rt, seg=3)
    B.add_rounded_box(mb, M["panel"], (0.02, 0.248, 0.118), 0.008, c - n * 0.008, rot=Rt, seg=2)
    lip = np.asarray(box(-0.12, -0.053, 0.12, 0.053).buffer(0.012, quad_segs=4).exterior.coords)[:-1]
    _closed_tube(mb, M["armatur_dunkel"], [c - n * 0.002 + ex * x + ey * y for x, y in lip], 0.006, 8)
    rocker_bank(mb, M, c + n * 0.002, n, ex, 7, 2, 0.033, 0.054, icons=[0, 1, 2, 13, 4, 11, 3, 5, 14, 12, 15, 6, 8, 7],
                led=(0, 4, 8, 11))
    c2 = c - ey * 0.08 - ex * 0.03
    B.add_rounded_box(mb, M["panel"], (0.02, 0.205, 0.036), 0.006, c2 - n * 0.002, rot=Rt, seg=2)
    rocker_bank(mb, M, c2 + n * 0.008, n, ex, 6, 1, 0.032, 0.030, icons=[9, 10, 2, 5, 3, 12], depth=0.007)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.014, 0.0), (0.014, 0.012), (0.0, 0.014)], c2 + ex * 0.127, n, 16)
    # schwarze Blende rechts (Lage aus dem Foto): Düse, Drehknopf, Sensor, schräge Leiste mit Warnblinkschalter
    R = dash_frame(-24, 10)
    vent(mb, M, dash_pos(-24, 1.232, 0.004), R, 0.11, 0.075, 4)
    lathe_at(mb, M["armatur_dunkel"], [(0.0, 0.0), (0.017, 0.0), (0.017, 0.016), (0.012, 0.024), (0.0, 0.025)],
             dash_pos(-23.1, 1.113, 0.003), -dash_frame(-23.1, 8)[:, 0], 20)
    lathe_at(mb, M["armatur_dunkel"], [(0.0, 0.0), (0.011, 0.0), (0.011, 0.004), (0.0, 0.006)],
             dash_pos(-19.9, 1.271, 0.003), -dash_frame(-19.9, 8)[:, 0], 16)
    p0, p1 = dash_pos(-26.4, 1.087, 0.004), dash_pos(-40.1, 1.049, 0.004)
    c = (p0 + p1) / 2
    n = -dash_frame(-33.3, 10)[:, 0]
    ex = p1 - p0
    ex = ex - n * np.dot(ex, n); ex /= np.linalg.norm(ex)
    R = np.column_stack([-n, -ex, np.cross(n, ex)])
    B.add_rounded_box(mb, M["panel"], (0.022, 0.205, 0.052), 0.008, c + R[:, 0] * 0.004, rot=R, seg=2)
    rocker_bank(mb, M, c + n * 0.007, n, ex, 4, 1, 0.044, 0.043, icons=[13, None, 2, 9])
    hz = c + n * 0.007 + ex * (-0.5 * 0.044)
    B.add_rounded_box(mb, M["rot_knopf"], (0.0105, 0.0395, 0.0395), 0.0025, hz + n * 0.005, rot=R, seg=1)
    tri = [hz + n * 0.0106 + (ex * math.sin(a) + R[:, 2] * math.cos(a)) * 0.011 for a in (0, 2.094, 4.189)]
    _closed_tube(mb, M["silber"], tri, 0.0015, 4)
    knee_module(mb, M)
    # Lenksäulenverkleidung und Lenkstockhebel
    axis = np.array([math.sin(WHEEL_TILT), 0, -math.cos(WHEEL_TILT)])
    col_top, col_bot = WHEEL_C + axis * 0.07, WHEEL_C + axis * 0.62
    B.tube(mb, M["armatur_dunkel"], np.array([col_bot, (col_bot + col_top) / 2, col_top]), 0.045, 16)
    Rc = B.rot_y(-WHEEL_TILT)
    sh = WHEEL_C + axis * 0.17
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.13, 0.15, 0.20), 0.045, sh, rot=Rc @ B.rot_y(math.pi / 2), seg=3)
    for sgn in (-1, 1):
        st = sh + np.array([0, sgn * 0.07, 0.01])
        B.tube(mb, M["panel"], np.array([st, st + np.array([-0.04, sgn * 0.10, 0.01]), st + np.array([-0.07, sgn * 0.16, 0.02])]), 0.008, 8)
        B.add_rounded_box(mb, M["panel"], (0.03, 0.05, 0.024), 0.01, st + np.array([-0.075, sgn * 0.175, 0.022]), seg=2)


# Kniemodul im Foto: Umriss, Gitter, Fach und Lamellen (Rückprojektion auf die Modulebene, Koordinaten ex/ey in m)
KNEE_OUT = [(-0.300, 0.045), (-0.285, 0.086), (-0.244, 0.132), (-0.200, 0.168), (-0.166, 0.183), (-0.104, 0.176), (-0.026, 0.159),
            (0.051, 0.138), (0.119, 0.113), (0.175, 0.090), (0.214, 0.063), (0.238, 0.030), (0.244, -0.016), (0.228, -0.088),
            (0.211, -0.165), (0.204, -0.194), (0.180, -0.205), (0.109, -0.174), (-0.009, -0.118), (-0.117, -0.065),
            (-0.213, -0.014), (-0.274, 0.015)]
KNEE_GRILLE = [(-0.264, 0.087), (-0.156, 0.185), (-0.053, 0.128), (-0.128, -0.012)]
KNEE_POCKET = [(-0.126, -0.039), (-0.045, 0.144), (0.212, 0.041), (0.235, -0.016), (0.197, -0.172), (0.176, -0.186)]
KNEE_SLATS = [((-0.246, 0.094), (-0.135, 0.008)), ((-0.229, 0.114), (-0.120, 0.029)), ((-0.209, 0.135), (-0.103, 0.052)),
              ((-0.196, 0.149), (-0.091, 0.071)), ((-0.179, 0.163), (-0.077, 0.090)), ((-0.162, 0.178), (-0.063, 0.114))]


def door_side_dash(mb, M):
    """Türseite (Foto): neben der Seitenwand des Fahrerbretts eine tiefe, helle Ablage mit dunkler Kante;
    vorn steigt das Brett zur Frontscheibe an."""
    Z_SH = 0.86
    wall = [(float(x_inner(y, Z_SH, 0.11)), y) for y in np.linspace(-1.30, 0.10, 57)]
    inside = Polygon([(4.0, 0.10), (4.0, -1.30)] + wall[::1])
    plan = Polygon([(5.42, -0.005), (6.40, -0.005), (6.40, -1.22), (5.42, -1.22), (5.42, -0.80),
                    (5.34, -0.60), (5.34, -0.20)]).intersection(inside)
    plan = plan.buffer(-0.05, quad_segs=6).buffer(0.05, quad_segs=6)
    B.extrude_2d(mb, M["armatur_grau"], plan, Z_SH - 0.016 - 0.36,
                 lambda xy, h: np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), 0.36 + h)]))
    B.extrude_2d(mb, M["armatur"], plan.buffer(-0.004), 0.016,
                 lambda xy, h: np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), Z_SH - 0.016 + h)]))
    # dunkle Kante an Hinter- und Innenkante (nicht an der Frontwand)
    edge = B.densify_ring(np.asarray(plan.buffer(-0.006).exterior.coords), 0.02)
    ok = np.array([p[0] < float(x_inner(p[1], Z_SH, 0.11)) - 0.03 for p in edge])
    if ok.any() and not ok.all():
        sh = int(np.argmin(ok))
        edge, ok = np.roll(edge, -sh, axis=0), np.roll(ok, -sh)
        run = []
        for p, k in zip(list(edge) + [edge[0]], list(ok) + [False]):
            if k:
                run.append(p)
            elif len(run) > 1:
                B.tube(mb, M["armatur_dunkel"], np.column_stack([np.array(run), np.full(len(run), Z_SH - 0.002)]), 0.005, 8)
                run = []
            else:
                run = []
    # vorn: Anstieg zur Scheibe
    prism_xz_inside(mb, M["armatur_grau"], [(5.74, Z_SH - 0.01), (6.40, Z_SH - 0.01), (6.40, GLASS_Z), (6.02, GLASS_Z),
                                            (5.96, 1.28), (5.90, 1.265), (5.80, 0.97), (5.77, 0.895), (5.74, Z_SH)],
                    -1.22, -0.005, wall=0.022)


def knee_module(mb, M):
    """Rechts unter dem Brett (Foto): schräg liegendes schwarzes Modul vom Lenkstock zur Fußraumverkleidung,
    oben Lüftungsgitter mit Lamellen, darunter langes Ablagefach mit Lippe und Stegen."""
    nf = np.array([-0.905, 0.426, 0.0])
    tl = math.radians(20)
    n = np.array([nf[0] * math.cos(tl), nf[1] * math.cos(tl), math.sin(tl)])
    ex = np.array([-0.426, -0.905, 0.0])
    ey = np.cross(n, ex)
    c = np.array([5.495, 0.225, 0.795])
    dep = 0.20

    def to3(xy, h=dep):
        xy = np.atleast_2d(xy)
        return c + np.outer(xy[:, 0], ex) + np.outer(xy[:, 1], ey) + np.outer(np.full(len(xy), h - dep), n)

    def flat(poly, mat, h):
        for p in B.as_polys(poly):
            ring = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]
            idx = np.asarray(earcut.triangulate_float64(ring, np.array([len(ring)], np.uint32))).reshape(-1, 3).tolist()
            mb.add(to3(ring, h), idx, mat, flip_to=np.tile(n, (len(ring), 1)))

    out = Polygon(KNEE_OUT).buffer(0.015, quad_segs=6).buffer(-0.03, quad_segs=6).buffer(0.015, quad_segs=6)
    B.extrude_2d(mb, M["panel"], out, dep, lambda xy, h: to3(xy, h))
    # Rand: graue Lippe entlang der Oberkante (Foto: heller Wulst zwischen Modul und Blende)
    rim = np.asarray(out.buffer(-0.006).exterior.coords)[:-1]
    rim = [p for p in rim if p[1] > 0.03 or p[0] > 0.17]
    B.tube(mb, M["armatur_grau"], to3(np.array(rim), dep + 0.002), 0.008, 8)
    # Lüftungsgitter
    gr = Polygon(KNEE_GRILLE).buffer(-0.004)
    flat(gr, M["gurt"], dep + 0.001)
    lr = np.asarray(gr.buffer(0.006, quad_segs=3).exterior.coords)[:-1]
    _closed_tube(mb, M["armatur_dunkel"], list(to3(lr, dep + 0.003)), 0.005, 6)
    for a, b in KNEE_SLATS:
        a, b = np.array(a), np.array(b)
        d = b - a
        L = float(np.linalg.norm(d)) - 0.012
        u = (d[0] * ex + d[1] * ey) / np.linalg.norm(d)
        Rr = np.column_stack([-n, np.cross(u, -n), u])
        B.add_rounded_box(mb, M["armatur_dunkel"], (0.016, 0.0055, L), 0.0018, to3((a + b) / 2, dep - 0.002)[0], rot=Rr, seg=1)
    # Ablagefach: dunkle Mulde, glänzende Lippe, zwei Längsstege
    pk = Polygon(KNEE_POCKET).buffer(0.01, quad_segs=4).buffer(-0.02, quad_segs=4).buffer(0.01, quad_segs=4)
    flat(pk, M["gurt"], dep + 0.001)
    lr = np.asarray(pk.buffer(0.004, quad_segs=3).exterior.coords)[:-1]
    _closed_tube(mb, M["panel"], list(to3(lr, dep + 0.004)), 0.0065, 8)
    rr = pk.minimum_rotated_rectangle
    q = np.asarray(rr.exterior.coords)[:4]
    e1, e2 = q[1] - q[0], q[2] - q[1]
    if np.linalg.norm(e1) < np.linalg.norm(e2):
        q = np.roll(q, -1, axis=0); e1, e2 = e2, e1
    ctr = q.mean(axis=0)
    ul = e1 / np.linalg.norm(e1)
    for t in (-0.22, 0.22):
        mid = ctr + e2 * t
        Lr = float(np.linalg.norm(e1)) * 0.82
        u = (ul[0] * ex + ul[1] * ey)
        Rr = np.column_stack([-n, np.cross(u, -n), u])
        B.add_rounded_box(mb, M["panel"], (0.008, 0.005, Lr), 0.002, to3(mid, dep + 0.003)[0], rot=Rr, seg=1)
    # graue Fußraumverkleidung (Türseite) bis zum Boden, vorn an die Frontwand
    prism_xz_inside(mb, M["armatur_mittel"], [(5.28, 0.36), (6.40, 0.36), (6.40, 0.645), (5.40, 0.645), (5.37, 0.636),
                                             (5.30, 0.45)], -0.55, 0.17, wall=0.11)
    B.add_rounded_box(mb, M["gurt"], (0.03, 0.15, 0.05), 0.006, (5.375, -0.125, 0.585), rot=B.rot_y(0.18), seg=1)
    lathe_at(mb, M["silber"], [(0.0, 0.0), (0.011, 0.0), (0.011, 0.02), (0.0, 0.022)], np.array([5.37, -0.09, 0.586]), (-1, 0, 0.18), 16)
    B.add_rounded_box(mb, M["panel"], (0.02, 0.04, 0.018), 0.004, (5.365, -0.15, 0.586), rot=B.rot_y(0.18), seg=1)
    # Boden vor dem Podest bis zur Front (unter Fußraumverkleidung und Beifahrerbrett)
    prism_xz_inside(mb, M["boden"], [(5.50, 0.352), (6.40, 0.352), (6.40, 0.36), (5.50, 0.36)], -1.15, 0.17, wall=0.11)



# ---------------------------------------------------------------- Konsole links
TRAY_Z = 1.10
BIN_YA, BIN_ZT = 1.02, 0.975          # langes Wandfach: Innenkante, Oberkante
# Grundriss der Ablage (Rückprojektion des Fotorands auf 1,10 m): Wandseite gerade, zum Fahrer bauchig, hinten rund
TRAY_PLAN = [(5.02, 0.925), (4.95, 0.935), (4.877, 0.942), (4.80, 0.968), (4.745, 1.025), (4.708, 1.095), (4.700, 1.15),
             (4.715, 1.185), (4.75, 1.205), (5.02, 1.205)]


def console(mb, M):
    """Konsole an der linken Seitenwand nach dem Cockpitfoto (Lage aus dem Kameraabgleich)."""
    y0, y1 = 0.92, 1.205
    ym = (y0 + y1) / 2
    # Seitenprofil (Rückprojektion aus dem Foto): hinten Ablage mit Getränkehaltern, Stufe, geneigtes Schalterfeld,
    # vorn hohes Gehäuse (Licht/Klima zum Fahrer, Not-Aus oben)
    SZ0, SK = 1.125, 0.395                     # Schalterfeld: Höhe bei x = 5.055, Steigung
    # Gehäuse: oben nur bis hinter den Not-Aus auf 1,30 m, davor tiefer (Foto: untere Schalterreihe des Turms sichtbar)
    prof = [(4.99, PLATFORM_Z), (5.70, PLATFORM_Z), (5.70, 1.19), (5.43, 1.19), (5.408, 1.205), (5.395, 1.27),
            (5.38, 1.284), (5.345, 1.288), (5.318, 1.284), (5.245, 1.20),
            (5.055, SZ0), (5.045, TRAY_Z), (4.99, TRAY_Z)]
    prism_xz(mb, M["konsole"], prof, y0, y1)
    # vorn bis zur Frontwand geschlossen
    prism_xz_inside(mb, M["konsole"], [(5.60, 0.95), (6.40, 0.95), (6.40, 1.19), (5.60, 1.19)], y0, y1, wall=0.11)
    # hinterer Teil (Foto): Ablage auf 1,10 m, zum Fahrer hin rund ausgestellt, hinten stark gerundet
    plan = Polygon(TRAY_PLAN).buffer(0.03, quad_segs=8).buffer(-0.03, quad_segs=8).intersection(box(4.0, y0 - 0.05, 5.02, y1))
    # unter der Ablage läuft das Wandfach durch (Foto): Ablagekörper ab Fachrand, darunter nur die fahrerseitige Wand
    B.extrude_2d(mb, M["konsole"], plan, TRAY_Z - BIN_ZT,
                 lambda xy, h: np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), BIN_ZT + h)]))
    low = plan.intersection(box(4.0, 0.0, 6.0, BIN_YA + 0.025))
    B.extrude_2d(mb, M["konsole"], low, BIN_ZT - PLATFORM_Z,
                 lambda xy, h: np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), PLATFORM_Z + h)]))
    # schwarze Ablage mit erhabenem, rundum laufendem Rand
    inner = plan.buffer(-0.012, quad_segs=8)
    B.extrude_2d(mb, M["panel"], inner, 0.004,
                 lambda xy, h: np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), TRAY_Z + h)]))
    rim = B.densify_ring(np.asarray(inner.exterior.coords), 0.015)
    _closed_tube(mb, M["panel"], [np.array([x, y, TRAY_Z + 0.008]) for x, y in rim], 0.012, 10)
    # geneigtes Schalterfeld (schwarz), darauf drei gestufte Reihen Wippschalter, Gangtastenleiste am inneren Rand
    t = math.atan2(SK, 1.0)
    Rs = B.rot_y(-t)
    sl = np.array([math.cos(t), 0, math.sin(t)])
    nrm = np.array([-math.sin(t), 0, math.cos(t)])
    zs = lambda x: SZ0 + (x - 5.055) * SK
    c = np.array([5.15, ym, zs(5.15)]) + nrm * 0.004
    B.add_rounded_box(mb, M["panel"], (0.205, y1 - y0 - 0.01, 0.01), 0.004, c, rot=Rs, seg=1)
    tr = math.radians(36)                       # Schalterreihen stärker zum Fahrer geneigt als die Fläche
    nr = np.array([-math.sin(tr), 0, math.cos(tr)])
    Rr = B.rot_y(-tr)
    rows = [(5.192, 7, 0.0, [0, 3, 5, 4, 11, 14, 2]), (5.134, 7, 0.0, [8, 8, 6, 7, 15, 12, 10]), (5.076, 5, 0.035, [9, 2, 13, 5, 3])]
    ry0 = 0.975
    for k, (xr, ncol, shift, icons) in enumerate(rows):
        pw = 0.0305
        wrow = ncol * pw
        yc = 1.195 - shift - wrow / 2
        base = np.array([xr, yc, zs(xr) + 0.006])
        B.add_rounded_box(mb, M["panel"], (0.056, wrow + 0.012, 0.022), 0.004, base + np.array([0, 0, 0.004]), rot=Rr, seg=1)
        top = base + np.array([0, 0, 0.004]) + nr * 0.011
        rocker_bank(mb, M, top, nr, np.array([0, -1.0, 0]), ncol, 1, pw, 0.042, icons=icons, depth=0.007,
                    led=(0, 3) if k == 0 else ((2,) if k == 1 else ()))
    # Schalter mit roter Schutzklappe links in der hinteren Reihe
    rs = np.array([5.076, 1.177, zs(5.076) + 0.026])
    B.add_rounded_box(mb, M["rot_knopf"], (0.040, 0.026, 0.016), 0.004, rs, rot=Rr, seg=1)
    B.add_rounded_box(mb, M["glas_tuer"], (0.044, 0.030, 0.006), 0.003, rs + nr * 0.012, rot=Rr, seg=1)
    # Gangtastenleiste (R N D 3 2 1 von hinten nach vorn) auf dem inneren Rand
    gx0, gx1 = 5.095, 5.215
    gc = np.array([(gx0 + gx1) / 2, 0.948, zs((gx0 + gx1) / 2) + 0.012])
    B.add_rounded_box(mb, M["armatur_dunkel"], (gx1 - gx0 + 0.02, 0.044, 0.024), 0.008, gc, rot=Rs, seg=2)
    for i in range(6):
        p = gc + sl * ((i + 0.5) / 6 - 0.5) * (gx1 - gx0) + nrm * 0.013
        B.add_rounded_box(mb, M["taste_schwarz"], (0.018, 0.028, 0.006), 0.003, p, rot=Rs, seg=1)
    quad(mb, M["gangtasten"], gc + nrm * 0.0165, np.array([0, -1.0, 0]) * 0.014, sl * (gx1 - gx0) / 2)
    # Gehäusefront (zum Fahrer): Lichtdrehschalter links, Klimabedienteil rechts
    t2 = math.atan2(0.088, 0.073)
    n2 = np.array([-math.sin(t2), 0, math.cos(t2)])
    up2 = np.array([math.cos(t2), 0, math.sin(t2)])
    c2 = np.array([5.2815, ym, 1.244]) + n2 * 0.004
    B.add_rounded_box(mb, M["panel"], (0.105, y1 - y0 - 0.01, 0.012), 0.005, c2, rot=B.rot_y(-t2), seg=1)
    kc = c2 + n2 * 0.006 + np.array([0, 0.098, 0]) - up2 * 0.008
    lathe_at(mb, M["armatur_dunkel"], [(0.0, 0.0), (0.040, 0.0), (0.040, 0.006), (0.033, 0.009)], kc, n2, 32)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.026, 0.0), (0.026, 0.026), (0.0, 0.028)], kc, n2, 24)
    B.add_rounded_box(mb, M["panel"], (0.012, 0.048, 0.013), 0.005, kc + n2 * 0.034, rot=orient_y(n2) @ B.rot_z(0.4), seg=1)
    quad(mb, M["klima"], c2 + n2 * 0.0065 + np.array([0, -0.035, 0]) + up2 * 0.006, np.array([0, -1.0, 0]) * 0.085, up2 * 0.036)
    # Not-Aus oben auf dem Gehäuse
    eo = np.array([5.335, 1.17, 1.287])          # Foto: hoher gelber Schutzkragen, großer Pilzkopf
    lathe_at(mb, M["gelb"], [(0.0, 0.0), (0.032, 0.0), (0.032, 0.006), (0.027, 0.028), (0.020, 0.032), (0.0, 0.032)], eo, (0, 0, 1), 24)
    lathe_at(mb, M["rot_knopf"], [(0.0, 0.030), (0.012, 0.030), (0.012, 0.046), (0.029, 0.048), (0.028, 0.060), (0.018, 0.066), (0.0, 0.067)], eo, (0, 0, 1), 24)
    # Ablage (Lage aus dem Foto): zwei Getränkehalter an der Wandseite, Hebel mit Faltenbalg und Drehknopf zum Fahrer,
    # vorn Türtastenfeld, Etikett und USB
    zt = TRAY_Z + 0.004
    for x, y in ((4.767, 1.118), (4.870, 1.133)):
        P, F = B.lathe([(0.0, -0.075), (0.036, -0.075), (0.040, 0.0)], 24)
        P = P @ B.rot_x(math.pi / 2).T + np.array([x, y, zt + 0.001])
        mb.add(P, F, M["armatur_dunkel"], flip_to=-(P - np.array([x, y, zt - 0.04])))
        _closed_tube(mb, M["panel"], [np.array([x, y, zt + 0.002]) + 0.043 * np.array([math.cos(a), math.sin(a), 0]) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], 0.006, 8)
    hb = np.array([4.89, 1.025, zt])
    lathe_at(mb, M["gurt"], [(0.042, 0.0), (0.036, 0.015), (0.027, 0.03), (0.018, 0.045), (0.012, 0.055)], hb, (0, 0, 1), 16)
    B.tube(mb, M["armatur_dunkel"], np.array([hb + (0, 0, 0.04), hb + (0.004, 0, 0.065), hb + (0.01, 0, 0.085)]), 0.010, 10)
    B.add_rounded_box(mb, M["lenkrad"], (0.045, 0.032, 0.055), 0.014, hb + (0.014, 0, 0.10), rot=B.rot_y(-0.3), seg=2)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.009, 0.02), (0.009, 0.03), (0.0, 0.032)],
             np.array([4.824, 1.063, zt]), (0, 0, 1), 16)
    kp = np.array([5.002, 1.08, zt + 0.006])
    Rk = B.rot_y(-0.25)
    nk = Rk @ np.array([0, 0, 1.0])
    sk = Rk @ np.array([1.0, 0, 0])
    B.add_rounded_box(mb, M["panel"], (0.075, 0.075, 0.012), 0.008, kp, rot=Rk, seg=1)
    quad(mb, M["tuertasten"], kp + nk * 0.0065, np.array([0, -0.03, 0]), sk * 0.034)
    quad(mb, M["etikett"], np.array([4.972, 1.155, zt + 0.0015]), np.array([0, -0.018, 0]), np.array([0.026, 0, 0]))
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.03, 0.05, 0.012), 0.004, (5.022, 0.982, zt + 0.006), rot=Rk, seg=1)


def side_trim(mb, M):
    """Verkleidung der Seitenwand am Fahrerplatz (blaugrau bis zur Fensterbrüstung) mit langem Ablagefach."""
    yi = K.HW - 0.06 - 0.006
    wall = [(4.10, PLATFORM_Z), (5.62, PLATFORM_Z), (5.62, 1.20), (4.10, 1.20)]
    prism_xz(mb, M["konsole"], wall, yi - 0.012, yi)
    # offenes Ablagefach hinter der Konsole (Foto): Boden, Wände mit gerundeter Oberkante, Trennsteg
    xa, xb, ya, yb, zt, zb = 4.10, 4.99, BIN_YA, 1.205, BIN_ZT, 0.86
    prism_xz(mb, M["konsole"], [(xa, PLATFORM_Z), (xb, PLATFORM_Z), (xb, zb), (xa, zb)], ya, yb)
    B.add_rounded_box(mb, M["armatur_mittel"], (xb - xa - 0.05, yb - ya - 0.05, 0.006), 0.003, ((xa + xb) / 2, (ya + yb) / 2, zb + 0.003), seg=1)
    for (x0, x1, y0_, y1_) in ((xa, xb, ya, ya + 0.025), (xa, xa + 0.025, ya, yb), (xb - 0.025, xb, ya, yb), (4.40, 4.42, ya, yb)):
        hgt = zt - zb if x1 - x0 > 0.03 or y1_ - y0_ > 0.1 else zt - zb
        B.add_rounded_box(mb, M["konsole"], (x1 - x0, y1_ - y0_, hgt), 0.008, ((x0 + x1) / 2, (y0_ + y1_) / 2, zb + hgt / 2), seg=2)
    B.tube(mb, M["konsole"], np.array([(xa + 0.01, ya + 0.0125, zt), (xb - 0.01, ya + 0.0125, zt)]), 0.014, 12)
    # Wulst unter dem Fenster (Foto): gerundete Rolle über dem Fach, Oberkante fällt nach vorn zur Konsole ab
    wall_bulge(mb, M["konsole"], yi - 0.006, 4.10, 4.80, [4.10, 4.34, 4.55, 4.67, 4.80], [1.225, 1.212, 1.17, 1.115, 1.07],
               zb=0.99, depth=0.07)


def wall_bulge(mb, mat, y_wall, x0, x1, kx, kz, zb, depth, nx=40, nf=14):
    """Gerundeter Wulst an der linken Seitenwand: Querschnitt halbe Superellipse von zb bis zt(x),
    Tiefe zu den Enden weich auslaufend."""
    xs = np.linspace(x0, x1, nx)
    zt = np.interp(xs, kx, kz)
    dep = depth * _ss((xs - x0) / 0.09) * _ss((x1 - xs) / 0.09)
    ph = np.linspace(-math.pi / 2, math.pi / 2, nf)
    V = np.zeros((nx, nf, 3))
    for i, x in enumerate(xs):
        zm, hz = (zb + zt[i]) / 2, (zt[i] - zb) / 2
        c = np.cos(ph)
        V[i, :, 0] = x
        V[i, :, 1] = y_wall - dep[i] * np.sign(c) * np.abs(c) ** 0.55
        V[i, :, 2] = zm + hz * np.sin(ph)
    N = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1))
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12)
    N *= -np.sign(N[:, nf // 2, 1].sum())                  # zum Fahrer (-y) zeigen (Vorzeichen aus der Mitte)
    idx = np.arange(nx * nf).reshape(nx, nf)
    faces = [(idx[i, k], idx[i + 1, k], idx[i + 1, k + 1], idx[i, k + 1]) for i in range(nx - 1) for k in range(nf - 1)]
    mb.add(V.reshape(-1, 3), faces, mat, normals=N.reshape(-1, 3), flip_to=N.reshape(-1, 3))


# ---------------------------------------------------------------- Lenkrad
def steering_wheel(mb, M):
    """Lenkrad nach dem Foto: runder dicker Kranz, großer trapezförmiger Pralltopf mit Chromspange,
    seitliche Speichen mit Tastenfeldern, unten offener U-Bügel."""
    R = B.rot_y(-WHEEL_TILT)                    # lokal: x = oben auf dem Kranz, y = links, z = zum Fahrer

    # Schüssel (Foto): Topf, Speichen und Tastenfelder liegen 5.5 cm tiefer als der Kranz,
    # die Speichen steigen erst kurz vor dem Kranz an
    DISH = 0.055

    # Kranz nach dem Cockpitfoto: Mittellinie auf r = 27 cm (Kreise aus der gelösten Fotokamera), Ø 54 cm
    RIM_R, RIM_T = 0.27, 0.023
    R_RISE = (0.25, 0.27)                       # hier steigen die Speichen zum Kranz an (linear, fast ganz im Kranz)

    def dish(x, y):
        return -DISH * (1 - np.clip((np.hypot(x, y) - R_RISE[0]) / (R_RISE[1] - R_RISE[0]), 0, 1))

    hub_disc = Point(0, 0).buffer(R_RISE[0], quad_segs=32)

    def split_rise(g):
        """Innen flach, außen eigener Teil: sonst spannen große Dreiecke über den Anstieg (Facetten)."""
        return [p for p in (g.intersection(hub_disc), g.difference(hub_disc)) if not p.is_empty]

    def L(x, y, z=0.0):
        return WHEEL_C + R @ np.array([x, y, z + float(dish(x, y))])

    def to3d(z0):
        return lambda xy, h: WHEEL_C + np.column_stack([xy[:, 0], xy[:, 1], z0 + h + dish(xy[:, 0], xy[:, 1])]) @ R.T

    # Speichen und Tastenfelder liegen höher als der Topf: im Cockpitfoto liegen beide Vier-Wege-Felder erst dann
    # spiegelgleich zur Lenkachse, wenn man sie 4,5 cm unter der Kranzebene annimmt (Topf 5,5 cm)
    KEY_DISH = 0.045

    def spoke3d(z0):
        def f(xy, h):
            r = np.hypot(xy[:, 0], xy[:, 1])
            d = -KEY_DISH * (1 - np.clip((r - R_RISE[0]) / (R_RISE[1] - R_RISE[0]), 0, 1))
            return WHEEL_C + np.column_stack([xy[:, 0], xy[:, 1], z0 + h + d]) @ R.T
        return f
    ring = [L(RIM_R * math.cos(a), RIM_R * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 128, endpoint=False)]
    _closed_tube(mb, M["lenkrad"], ring, RIM_T, 16)
    # Pralltopf: Trapez, oben breit, in zwei Lagen (gewölbt)
    # Größe nach Foto (Topfbreite und Abstand der Tastenfelder per Kameraabgleich gemessen)
    # Abgleich mit dem Cockpitfoto (Umrissüberlagerung): Topf 2,6 cm tiefer und 5 % größer, der IVECO-Schriftzug
    # sitzt dann wie im Foto auf der Lenkachse
    HUB_DX, PAD_S = -0.026, 1.05
    # Ecken weich wie auf dem Foto (Radius 4,5 cm statt 3,3 cm)
    pad = Polygon([(0.095, 0.14), (0.095, -0.14), (-0.106, -0.09), (-0.106, 0.09)]).buffer(-0.045).buffer(0.045, quad_segs=10)
    pad = shapely.affinity.translate(shapely.affinity.scale(pad, PAD_S, PAD_S, origin=(0, 0)), HUB_DX, 0)
    # Polster wie ein Kissen: Wand bis 3,4 cm, darüber eine gerundete Kante (1,4 cm) und eine flache Wölbung
    # (Foto: keine Kante zwischen Wand und Deckfläche); Mitte wie bisher 6,6 cm über dem Topfboden
    PAD_WALL, PAD_ROLL, PAD_CROWN, PAD_FALL = 0.034, 0.014, 0.018, 0.07
    B.extrude_2d(mb, M["prallpolster"], pad, PAD_WALL, to3d(0.0))
    dome(mb, M["prallpolster"], pad, PAD_WALL, PAD_CROWN, PAD_FALL, WHEEL_C - R[:, 2] * DISH, R, step=0.004, roll=PAD_ROLL)
    # seitliche Speichen zum Kranz: breite graue Fläche zwischen Topf, Tastenfeld und Kranz (Foto), unten bis an die
    # Durchgriffsöffnung über dem U-Bügel
    for sgn in (-1, 1):
        sp = Polygon([(0.045, sgn * 0.10), (0.034, sgn * 0.255), (-0.074, sgn * 0.255), (-0.095, sgn * 0.10)]).buffer(0.012, quad_segs=6)
        for part in split_rise(sp):
            B.extrude_2d(mb, M["prallpolster"], part, 0.03, spoke3d(0.0))
        # Tastenfelder flach auf der Speiche (ohne Anstieg): das U reicht im Foto bis an den Kranz
        keypad(mb, M, sgn, lambda x, y, z=0.0: WHEEL_C + R @ np.array([x, y, z - KEY_DISH]),
               lambda z0: (lambda xy, h: WHEEL_C + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), z0 + h - KEY_DISH)]) @ R.T))
    # unterer U-Griff nach dem Cockpitfoto (Helligkeitsprofile quer zum Griff, auf die Lenkradebene zurückprojiziert):
    # Boden waagerecht auf x = -22,3 cm, 3 cm breit; an den Ecken (y = ±10 cm) je ein Steg hinauf zum Topf; von den
    # Ecken laufen die Schenkel schräg nach außen oben und gehen bei etwa 4 und 8 Uhr in den Kranz über. Offen bleiben
    # das Loch zwischen Topf und Griffboden, die Löcher zwischen Speichen und Schenkeln und unten ein Spalt zum Kranz.
    half = [(-0.135, 0.240), (-0.151, 0.220), (-0.166, 0.200), (-0.185, 0.180), (-0.198, 0.160), (-0.210, 0.135),
            (-0.220, 0.105), (-0.223, 0.060), (-0.223, 0.0)]
    u_path = half + [(x, -y) for x, y in half[-2::-1]]
    from shapely.geometry import LineString
    ub = LineString(spline(u_path, 72)).buffer(0.015, quad_segs=6, cap_style="flat")
    for sgn in (-1, 1):
        ub = ub.union(LineString([(-0.222, sgn * 0.100), (-0.118, sgn * 0.100)]).buffer(0.024, quad_segs=6, cap_style="flat"))
    ub = ub.buffer(0.003, quad_segs=6).buffer(-0.003, quad_segs=6)    # Kehlen an den Stegen

    def u3d(xy, h):
        # Boden und Stege liegen auf Topfhöhe, die Schenkel steigen von den Ecken bis zum Kranz an
        t = np.clip((np.abs(xy[:, 1]) - 0.13) / (0.245 - 0.13), 0, 1)
        return WHEEL_C + np.column_stack([xy[:, 0], xy[:, 1], -0.002 + h - DISH * (1 - t)]) @ R.T
    for g in getattr(ub, "geoms", [ub]):
        B.extrude_2d(mb, M["prallpolster"], g, 0.026, u3d)
    # Chromleiste um die untere Hälfte des Topfs (seitlich bis zu den Tastenfeldern): auf dem Foto nur eine schmale
    # Linie an der Oberkante der Topfwand, darunter ist die Wand dunkel
    band = pad.buffer(0.0032, quad_segs=8).difference(pad.buffer(-0.001, quad_segs=8)).intersection(box(-0.2, -0.2, KEY_C[0] + U_ARM_LO[-1][0] / 100, 0.2))
    B.extrude_2d(mb, M["chrom_satin"], band, 0.011, to3d(PAD_WALL - 0.008))
    from crossway import iveco_letters
    letters, lw = iveco_letters()
    hl = 0.023

    def on_pad(xy, h):
        # Schriftzug liegt auf der Wölbung (Höhe je Punkt aus der Deckfläche)
        lx, ly = 0.015 + HUB_DX + xy[:, 1] * hl, -(xy[:, 0] - lw / 2) * hl
        lz = dome_z(pad, np.column_stack([lx, ly]), PAD_WALL, PAD_CROWN, PAD_FALL, PAD_ROLL) + 0.0004 - DISH + h
        return WHEEL_C + np.column_stack([lx, ly, lz]) @ R.T
    B.extrude_2d(mb, M["silber"], letters, 0.0015, on_pad)


# Tastenfeld am Lenkrad nach dem Cockpitfoto (Rückprojektion beider Felder, Maße in cm relativ zur Mitte des
# Vier-Wege-Felds: u nach oben am Kranz, w nach außen zum Kranz): Chromspange als U um das Vier-Wege-Feld, offen zum
# Topf; der untere Schenkel geht in das Chromband des Topfs über. Darunter eine eigene dunkle Leiste mit drei Tasten.
KEY_C = (0.002, 0.190)
R_KEY = B.rot_y(-WHEEL_TILT)
U_ARM_HI = [(3.0, -5.9), (2.9, -2.0), (2.7, 1.0)]
U_TURN = [(2.7, 1.0), (2.1, 2.6), (0.7, 3.4), (-0.9, 3.3), (-2.1, 2.5), (-2.6, 1.0)]
U_ARM_LO = [(-2.6, 1.0), (-2.7, -1.6), (-2.5, -4.6), (-2.0, -7.2)]
FIELD = (-2.0, 2.3, -3.6, 2.6)            # u0 u1 w0 w1 des Vier-Wege-Felds
STRIP = (-6.2, -3.1, -3.6, 3.7)           # Tastenleiste
STRIP_KEYS = (-2.1, 0.1, 2.3)             # w der drei Zusatztasten (u = Leistenmitte)


def keypad(mb, M, sgn, L, to3d):
    from shapely.geometry import LineString
    q = lambda u, w: (KEY_C[0] + u / 100, sgn * (KEY_C[1] + w / 100))
    path = U_ARM_HI[:-1] + U_TURN[:-1] + U_ARM_LO
    centre = [q(u, w) for u, w in spline(path, 64)]
    spange = LineString(centre).buffer(0.0042, quad_segs=6, cap_style="flat")
    # dunkler Träger innerhalb des U bis an den Topf
    inner = Polygon(centre).buffer(0.001)
    B.extrude_2d(mb, M["panel"], inner, 0.0025, to3d(0.03))
    B.extrude_2d(mb, M["chrom_satin"], spange, 0.009, to3d(0.03))
    # Vier-Wege-Feld: Mitteltaste und vier Segmente, durch ein X getrennt (Foto)
    u0, u1, w0, w1 = FIELD
    field = Polygon([q(u0, w0), q(u0, w1), q(u1, w1), q(u1, w0)]).buffer(-0.008).buffer(0.008, quad_segs=6)
    field = field.intersection(inner.buffer(-0.002))
    mid = Polygon([q(-0.65, -0.65), q(-0.65, 0.65), q(0.65, 0.65), q(0.65, -0.65)]).buffer(-0.0015).buffer(0.0015, quad_segs=3)
    corners = [(u0, w0), (u0, w1), (u1, w1), (u1, w0)]
    icons = (15, 12, 3, 5)
    for k in range(4):
        (ua, wa), (ub, wb) = corners[k], corners[(k + 1) % 4]
        wedge = Polygon([q(0, 0), q(ua * 6, wa * 6), q(ub * 6, wb * 6)])
        seg = field.intersection(wedge).difference(mid.buffer(0.0012)).buffer(-0.0008)
        if seg.is_empty:
            continue
        B.extrude_2d(mb, M["lenkradtaste"], seg, 0.0055, to3d(0.03))
        c = seg.representative_point()
        cc = np.array(seg.centroid.coords[0]) * 0.5 + np.array(c.coords[0]) * 0.5
        quad_uv(mb, M["piktogramme"], L(cc[0], cc[1], 0.0358), R_KEY[:, 1] * -0.0035, R_KEY[:, 0] * 0.0035,
                (icons[k] / ICON_N, 0.5, (icons[k] + 1) / ICON_N, 1.0))
    B.extrude_2d(mb, M["lenkradtaste"], mid.buffer(-0.0004), 0.0065, to3d(0.03))
    # Leiste mit drei Tasten unter dem U
    s0, s1, t0, t1 = STRIP
    strip = Polygon([q(s0, t0), q(s0, t1), q(s1, t1), q(s1, t0)]).buffer(-0.006).buffer(0.006, quad_segs=6)
    B.extrude_2d(mb, M["armatur_dunkel"], strip, 0.006, to3d(0.03))
    um = (s0 + s1) / 2
    for w, ic in zip(STRIP_KEYS, (2, 8, 13)):
        key = Polygon([q(um - 1.0, w - 1.0), q(um - 1.0, w + 1.0), q(um + 1.0, w + 1.0), q(um + 1.0, w - 1.0)])
        key = key.buffer(-0.002).buffer(0.002, quad_segs=4)
        B.extrude_2d(mb, M["lenkradtaste"], key, 0.0035, to3d(0.036))
        c = q(um, w)
        quad_uv(mb, M["piktogramme"], L(c[0], c[1], 0.0398), R_KEY[:, 1] * -0.0035, R_KEY[:, 0] * 0.0035,
                (ic / ICON_N, 0.5, (ic + 1) / ICON_N, 1.0))


def dome_z(poly, xy, z0, h, fall, roll=0.0):
    """Höhe der gewölbten Deckfläche an den Punkten xy: am Rand z0, mit roll ein Viertelkreis (gerundete Kante),
    danach die Wölbung h über den Abstand fall."""
    dist = shapely.distance(shapely.points(np.asarray(xy)), poly.exterior)
    zz = z0 + h * (1 - (1 - np.clip((dist - roll) / fall, 0, 1)) ** 2)
    if roll > 0:
        zz = zz + roll * np.sqrt(1 - (1 - np.clip(dist / roll, 0, 1)) ** 2)
    return zz


def dome(mb, mat, poly, z0, h, fall, origin, R, step=0.008, roll=0.0):
    """Gewölbte Deckfläche über einer 2D-Form (lokal x, y): Höhe z0 am Rand bis z0 + roll + h innen."""
    uv, tris = B.tessellate(poly, np.arange(-0.4, 0.4, step), np.arange(-0.4, 0.4, step))
    if len(uv) == 0:
        return
    zz = dome_z(poly, uv, z0, h, fall, roll)
    if roll > 0:
        # Der Randabstand hat Knicke (Mittelachse der Form): die sieht man als Schattenlinien. Innen glätten,
        # die gerundete Kante am Rand bleibt.
        dist = shapely.distance(shapely.points(uv), poly.exterior)
        free = np.where(dist > roll + 0.004)[0]
        nb = [[] for _ in range(len(uv))]
        for a, b, c in tris:
            nb[a] += [b, c]; nb[b] += [a, c]; nb[c] += [a, b]
        nb = [np.unique(n) for n in nb]
        for _ in range(40):
            zz[free] = np.array([zz[nb[i]].mean() for i in free])
    P = np.column_stack([uv, zz])
    # Normalen aus dem Höhenfeld (Mittel der Dreiecksnormalen)
    N = np.zeros_like(P)
    for a, b, c in tris:
        n = np.cross(P[b] - P[a], P[c] - P[a])
        if n[2] < 0:
            n = -n
        N[[a, b, c]] += n
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    Pw = origin + P @ R.T
    Nw = N @ R.T
    mb.add(Pw, tris.tolist(), mat, normals=Nw, flip_to=Nw)


def spline(path, n):
    """Catmull-Rom durch die Punkte (2D), n Stützpunkte."""
    P = np.asarray(path, float)
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    out = []
    for t in np.linspace(0, len(path) - 1, n):
        i = min(int(t), len(path) - 2)
        u = t - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


# ---------------------------------------------------------------- Sitz
def pad(mb, mat, poly, hfun, origin, R, ulines, vlines):
    """Polsterfläche über einer 2D-Form (lokal u, v): Höhe hfun(uv, Randabstand); Rasterlinien frei
    wählbar, damit Nähte (Rillen) genau auf Gitterlinien liegen."""
    uv, tris = B.tessellate(poly, np.asarray(ulines), np.asarray(vlines))
    if len(uv) == 0:
        return
    dist = shapely.distance(poly.exterior, shapely.points(uv))
    P = np.column_stack([uv, hfun(uv, dist)])
    N = np.zeros_like(P)
    for a, b, c in tris:
        n = np.cross(P[b] - P[a], P[c] - P[a])
        if n[2] < 0:
            n = -n
        N[[a, b, c]] += n
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    # Stoffgewebe: 256-px-Kachel auf 12,5 cm (Bindung ~1 mm, Muster ~4 mm wie auf dem Foto sichtbar)
    mb.add(origin + P @ R.T, tris.tolist(), mat, normals=N @ R.T, uvs=(uv * 8.0).tolist(), flip_to=N @ R.T)


def _grid(lo, hi, step, seams, w):
    g = list(np.arange(lo, hi, step))
    for s in seams:
        g += [s - w, s, s + w]
    return np.unique(np.round(g, 5))


def _groove(x, s, w, depth):
    return -depth * np.clip(1 - np.abs(x - s) / w, 0, 1)


SEAT_C = np.array([4.735, 0.62])       # Sitzmitte (Rückprojektion aus dem Cockpitfoto)
SEAT_YAW = math.radians(-12)           # leicht zur Tür gedreht wie auf dem Foto
SEAT_RECLINE = 0.85                    # Lehne weit zurückgeklappt wie auf dem Pressefoto


def driver_seat(mb, M):
    """Fahrersitz nach dem Foto: Kissen mit Vorderrolle und Seitenwangen, Lehne mit Mittelbahn,
    hohen Seitenwangen und integrierter Kopfstütze, Ziernähte als Rillen, Luftfederung."""
    S = B.rot_z(SEAT_YAW)
    P0 = np.array([SEAT_C[0], SEAT_C[1], PLATFORM_Z])
    Wp = lambda p: P0 + S @ np.asarray(p, float)
    fab = M["fahrersitz"]
    # Luftfederung mit Faltenbalg, Sitzrahmen, seitliche Abdeckungen
    lathe_at(mb, M["gurt"], [(0.0, 0.0), (0.16, 0.0)] + [(0.13 + 0.02 * (k % 2), 0.03 + k * 0.022) for k in range(8)] + [(0.0, 0.20)],
             Wp((-0.03, 0, 0)), (0, 0, 1), 32)
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.42, 0.46, 0.07), 0.02, Wp((-0.01, 0, 0.235)), rot=S, seg=2)
    for sg in (-1, 1):
        B.add_rounded_box(mb, M["kunststoff"], (0.34, 0.02, 0.09), 0.008, Wp((0.0, sg * 0.235, 0.255)), rot=S, seg=1)
    # Schienenabdeckung auf dem Podest
    B.add_rounded_box(mb, M["panel"], (0.42, 0.10, 0.012), 0.004, Wp((0.02, -0.17, 0.006)), rot=S, seg=1)

    # ---- Sitzkissen: Vorderrolle (vorne), Mittelbahn, Seitenwangen; leicht nach hinten geneigt
    rc = S @ B.rot_y(-0.06)
    oc = Wp((0.0, 0.0, 0.33))
    X0, X1, YH = -0.21, 0.19, 0.245
    cpoly = Polygon([(X0, -YH), (X1, -YH), (X1, YH), (X0, YH)]).buffer(-0.075).buffer(0.075, quad_segs=10)
    XS, YS = 0.07, 0.145          # Naht Vorderrolle, Nähte Seitenwangen

    def h_cush(uv, d):
        x, y = uv[:, 0], uv[:, 1]
        ay = np.abs(y)
        z = 0.050 * (1 - (1 - np.clip(d / 0.065, 0, 1)) ** 2)
        z += 0.020 * _ss((ay - YS) / 0.035) * (1 - _ss((x - XS + 0.02) / 0.04))     # Seitenwangen
        z += 0.010 * _ss((x - XS) / 0.03)                                           # Vorderrolle
        z += np.where(x < XS + 0.004, _groove(ay, YS, 0.008, 0.009), 0)
        z += _groove(x, XS, 0.008, 0.010)
        return z

    th = 0.075
    cush = M["sitzkissen"]
    B.extrude_2d(mb, cush, cpoly, th, lambda xy, hh: oc + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), hh - th)]) @ rc.T)
    pad(mb, cush, cpoly, h_cush, oc, rc, _grid(X0, X1, 0.014, [XS], 0.008), _grid(-YH, YH, 0.014, [-YS, YS], 0.008))

    # ---- Lehne mit integrierter Kopfstütze, weit zurückgeklappt (lokal u = nach oben, v = -y, w = nach vorn)
    back = B.rot_y(-SEAT_RECLINE)
    Rb = S @ np.column_stack([back @ np.array([0, 0, 1.0]), np.array([0, -1.0, 0]), back @ np.array([1.0, 0, 0])])
    ob = Wp((X0 - 0.015, 0.0, 0.36))
    bpoly = Polygon([(0, -0.255), (0.50, -0.255), (0.58, -0.22), (0.64, -0.155), (0.83, -0.15), (0.86, -0.12), (0.86, 0.12),
                     (0.83, 0.15), (0.64, 0.155), (0.58, 0.22), (0.50, 0.255), (0, 0.255)]).buffer(-0.05).buffer(0.05, quad_segs=10)
    VS, UH = 0.135, 0.625          # Nähte Mittelbahn, Kopfstütze

    def h_back(uv, d):
        u, v = uv[:, 0], uv[:, 1]
        av = np.abs(v)
        z = 0.045 * (1 - (1 - np.clip(d / 0.06, 0, 1)) ** 2)
        z += 0.050 * _ss((av - VS) / 0.05) * _ss((u - 0.02) / 0.10) * (1 - _ss((u - 0.42) / 0.14))   # Seitenwangen
        z += 0.012 * _ss((0.30 - np.abs(u - 0.22)) / 0.2)                                              # Lendenstütze
        z += np.where(u < UH, _groove(av, VS, 0.009, 0.010), 0)
        z += _groove(u, UH, 0.009, 0.012) + _groove(u, 0.05, 0.008, 0.006)
        return z

    th = 0.09
    B.extrude_2d(mb, fab, bpoly, th, lambda xy, hh: ob + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), hh - th)]) @ Rb.T)
    pad(mb, fab, bpoly, h_back, ob, Rb, _grid(0, 0.86, 0.016, [0.05, UH], 0.009), _grid(-0.255, 0.255, 0.016, [-VS, VS], 0.009))
    shell = bpoly.buffer(0.008)
    B.extrude_2d(mb, M["armatur_dunkel"], shell, 0.03, lambda xy, hh: ob + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), hh - 0.115)]) @ Rb.T)
    # Lehnengelenk seitlich
    for sg in (-1, 1):
        B.add_rounded_box(mb, M["kunststoff"], (0.10, 0.025, 0.10), 0.02, Wp((X0 + 0.01, sg * 0.262, 0.33)), rot=S, seg=1)

    # ---- Gurt: von der Seitenwand flach über die Konsole zur Schlosszunge links hinten am Sitz
    lat = Wp((X0 + 0.01, 0.235, 0.375))
    B.tube(mb, M["gurt"], np.array([(4.33, 1.13, 1.035), (4.42, 0.98, 1.02), lat + np.array([-0.02, 0.06, 0.01]), lat]), 0.009, 6)
    B.add_rounded_box(mb, M["alu"], (0.05, 0.035, 0.004), 0.003, lat + np.array([0.0, -0.01, 0.01]), rot=S, seg=1)
    # Gurtschloss mit rotem Knopf rechts hinten
    bk = Wp((X0 + 0.03, -0.275, 0.33))
    B.add_rounded_box(mb, M["gurt"], (0.035, 0.03, 0.09), 0.01, bk, rot=S, seg=1)
    B.add_rounded_box(mb, M["rot_knopf"], (0.03, 0.022, 0.02), 0.006, bk + S @ np.array([0.0, 0.0, 0.05]), rot=S, seg=1)


# ---------------------------------------------------------------- Gesamtaufbau
def build(bus):
    """bus: crossway.Bus (Materialien, Collection)."""
    M = bus.M
    mb = B.MeshBuilder()
    # Podest (Rückprojektion aus dem Foto): neben dem Sitz bis y = 0.36, vor dem Sitz schräg nach rechts bis y = 0.17,
    # dort stößt es an die Fußraumverkleidung; Kanten mit Alu-Winkelprofil
    yw = K.HW - 0.07
    plan = Polygon([(4.50, 0.36), (5.20, 0.36), (5.30, 0.17), (5.86, 0.17), (5.86, yw), (4.50, yw)])
    B.extrude_2d(mb, M["boden_fahrer"], plan, PLATFORM_Z - 0.36, lambda xy, h: np.column_stack([xy, np.full(len(xy), 0.36 + h)]))
    al = PLATFORM_Z + 0.002
    for (x0, y0_), (x1, y1_) in (((4.488, 0.36), (5.20, 0.36)), ((5.20, 0.36), (5.30, 0.17)), ((4.488, yw), (4.488, 0.36))):
        d = np.array([x1 - x0, y1_ - y0_]); L = float(np.linalg.norm(d)); d /= L
        mid = np.array([(x0 + x1) / 2, (y0_ + y1_) / 2])
        side = np.array([d[1], -d[0]])          # nach außen (vom Podest weg)
        if np.dot(side, mid - np.array([5.0, 0.8])) < 0:
            side = -side
        Rz = B.rot_z(math.atan2(d[1], d[0]))
        B.add_rounded_box(mb, M["alu"], (L + 0.012, 0.034, 0.005), 0.002, (*(mid - side * 0.013), al), rot=Rz, seg=1)
        B.add_rounded_box(mb, M["alu"], (L + 0.012, 0.004, 0.032), 0.0015, (*(mid + side * 0.002), al - 0.016), rot=Rz, seg=1)
    dashboard(mb, M)
    console(mb, M)
    side_trim(mb, M)
    # Lenkrad als eigenes Objekt: Ursprung in der Nabe, lokale z-Achse = Lenksäule (zum Fahrer),
    # lokale x-Achse = 12 Uhr; das Spiel dreht es um die lokale z-Achse
    mb_w = B.MeshBuilder()
    steering_wheel(mb_w, M)
    Rw = B.rot_y(-WHEEL_TILT)
    mb_w.localize(WHEEL_C, Rw)
    B.set_frame(bus.obj(mb_w, "Lenkrad"), WHEEL_C, Rw)
    # Pedale (Stehpedale mit Rippen auf verschraubter Grundplatte) und Bodenschalter (Lage aus dem Foto)
    for x, y, w, h in ((5.585, 0.505, 0.10, 0.27), (5.64, 0.79, 0.13, 0.22)):
        B.add_rounded_box(mb, M["armatur_dunkel"], (0.20, w + 0.05, 0.008), 0.003, (x - 0.03, y, PLATFORM_Z + 0.004), seg=1)
        for sx_ in (-1, 1):
            for sy_ in (-1, 1):
                lathe_at(mb, M["alu"], [(0.0, 0.0), (0.007, 0.0), (0.006, 0.004), (0.0, 0.005)],
                         np.array([x - 0.03 + sx_ * 0.085, y + sy_ * (w / 2 + 0.012), PLATFORM_Z + 0.008]), (0, 0, 1), 10)
        pc = np.array([x, y, PLATFORM_Z + 0.15])
        Rp = B.rot_y(-0.62)
        B.add_rounded_box(mb, M["kunststoff"], (0.025, w, h), 0.008, pc, rot=Rp, seg=1)
        for k in range(5):
            B.add_rounded_box(mb, M["panel"], (0.008, w - 0.02, 0.012), 0.003, pc + Rp @ np.array([-0.014, 0, (k - 2) * h / 6]), rot=Rp, seg=1)
    fb = np.array([5.545, 0.665, PLATFORM_Z])
    B.add_rounded_box(mb, M["alu"], (0.085, 0.085, 0.006), 0.004, fb + (0, 0, 0.003), seg=1)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.02, 0.0), (0.02, 0.012), (0.0, 0.014)], fb + (0, 0, 0.006), (0, 0, 1), 16)
    driver_seat(mb, M)

    ob = bus.obj(mb, "Fahrerplatz")
    B.box_uv(ob, [M["boden_fahrer"]])
    # Fahrscheindrucker als eigene Objekte (Gehäuse und Bildschirm), damit das Spiel ihn bedienen kann
    mb_p, mb_s = B.MeshBuilder(), B.MeshBuilder()
    # Kassentisch / Wechselgeldschale rechts vom Fahrer auf einer Säule vom Boden, darauf der Drucker
    B.add_rounded_box(mb_p, M["konsole"], (0.34, 0.26, 0.04), 0.016, (5.08, 0.16, 1.065), seg=2)
    B.add_rounded_box(mb_p, M["armatur_dunkel"], (0.18, 0.20, 0.02), 0.008, (5.06, 0.16, 1.09), seg=1)
    col = np.array([5.12, 0.13, 0.36])
    B.tube(mb_p, M["armatur_dunkel"], np.array([col, col + (0, 0, 0.35), col + (0, 0, 0.685)]), 0.024, 16)
    lathe_at(mb_p, M["armatur_dunkel"], [(0.0, 0.0), (0.06, 0.0), (0.06, 0.008), (0.03, 0.02), (0.0, 0.022)], col, (0, 0, 1), 20)
    printer(mb_p, M, base=np.array([5.20, 0.08, 1.09]), screen_mb=mb_s)
    bus.obj(mb_p, "Fahrscheindrucker")
    bus.obj(mb_s, "Fahrscheindrucker_Bildschirm")
    return ob


def printer(mb, M, base, screen_mb=None):
    """Fahrscheindrucker mit Touchscreen, Tasten und Ausgabeschlitz (Fahrer- und Fahrgastseite)."""
    screen_mb = screen_mb or mb
    # Halter
    B.tube(mb, M["chrom"], np.array([base, base + np.array([0, 0, 0.10])]), 0.018, 12)
    body_c = base + np.array([0, 0, 0.22])
    rot = B.rot_z(math.radians(-53)) @ B.rot_y(math.radians(18))
    B.add_rounded_box(mb, M["drucker"], (0.17, 0.30, 0.24), 0.03, body_c, rot=rot, seg=3)
    # Bildschirm zum Fahrer (Rückseite des Geräts zeigt -x)
    n = rot @ np.array([-1.0, 0, 0])
    c = body_c + n * 0.0865 + rot @ np.array([0, 0, 0.02])
    ex = rot @ np.array([0, -0.115, 0])
    ey = rot @ np.array([0, 0, 0.07])
    quad(screen_mb, M["druckerschirm"], c, ex, ey)
    # Ausgabeschlitz oben mit Fahrschein
    slot_c = body_c + rot @ np.array([0.02, 0, 0.121])
    B.add_rounded_box(mb, M["kunststoff"], (0.03, 0.10, 0.004), 0.0015, slot_c, rot=rot, seg=1)
    B.add_rounded_box(mb, M["fahrschein"], (0.004, 0.072, 0.07), 0.001, slot_c + rot @ np.array([0, 0, 0.035]), rot=rot, seg=1)
    # Tastenreihe unter dem Bildschirm
    for k in range(6):
        kc = body_c + n * 0.087 + rot @ np.array([0, -0.08 + k * 0.032, -0.085])
        B.add_rounded_box(mb, M["taste"], (0.008, 0.024, 0.018), 0.004, kc, rot=rot, seg=1)
    return body_c


def _closed_tube(mb, mat, path, r, segs=12):
    """Geschlossener Ring (Torus entlang path)."""
    path = np.asarray(path, float)
    n = len(path)
    ctr = path.mean(axis=0)
    pts, nrm = [], []
    for i in range(n):
        t = path[(i + 1) % n] - path[i - 1]
        t /= np.linalg.norm(t)
        out = path[i] - ctr
        out -= t * np.dot(out, t)
        out /= np.linalg.norm(out)
        b = np.cross(t, out)
        for k in range(segs):
            a = 2 * math.pi * k / segs
            d = out * math.cos(a) + b * math.sin(a)
            pts.append(path[i] + d * r)
            nrm.append(d)
    faces = []
    for i in range(n):
        i2 = (i + 1) % n
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((i * segs + k, i * segs + k2, i2 * segs + k2, i2 * segs + k))
    pts, nrm = np.array(pts), np.array(nrm)
    mb.add(pts, faces, mat, normals=nrm, flip_to=nrm)
