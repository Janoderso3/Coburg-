"""Fahrerplatz des Crossway (Armaturenbrett ab 2024, Red-Dot-Design): Armaturen, Lenkrad,
Schalterkonsole, Fahrersitz, Pedale, Fahrerschutztür und Fahrscheindrucker."""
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
WHEEL_C = np.array([5.31, 0.62, 1.15])
WHEEL_TILT = math.radians(28)   # Lenkradebene gegen die Waagrechte
SEAT_X = 4.68


# ------------------------------------------------------------------ Texturen
def _font(size, bold=True):
    from PIL import ImageFont
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, size)


def cluster_image(speed=0, gear="N"):
    """Kombiinstrument nach dem Cockpitfoto: links analoger Tacho mit Chromring, Mitte 7-Zoll-TFT
    (Gangstufe, Bus-Grafik, Bordcomputer), rechts kleines Vorratsdruck-Rundinstrument, Tastenreihe."""
    from PIL import Image, ImageDraw
    W, H = 1560, 400
    im = Image.new("RGB", (W, H), (16, 17, 19))
    d = ImageDraw.Draw(im)

    def dial(cx, cy, r, vmax, step, label, val, a0=135, a1=405, nums=True):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(6, 7, 9), outline=(70, 74, 80), width=5)
        a0, a1 = math.radians(a0), math.radians(a1)
        for i in range(0, vmax + 1, max(1, step // 4)):
            a = a0 + (a1 - a0) * i / vmax
            big = i % step == 0
            r1 = r - (26 if big else 14)
            col = (230, 232, 236) if i < vmax * 0.85 else (230, 60, 40)
            d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + (r - 6) * math.cos(a), cy + (r - 6) * math.sin(a)),
                   fill=col, width=4 if big else 2)
            if big and nums:
                tx, ty = cx + (r - 50) * math.cos(a), cy + (r - 50) * math.sin(a)
                d.text((tx, ty), str(i), font=_font(22), fill=(225, 228, 232), anchor="mm")
        a = a0 + (a1 - a0) * min(val, vmax) / vmax
        d.line((cx, cy, cx + (r - 22) * math.cos(a), cy + (r - 22) * math.sin(a)), fill=(255, 70, 20), width=7)
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(40, 42, 46))
        d.text((cx, cy + r * 0.42), label, font=_font(20, False), fill=(150, 156, 164), anchor="mm")

    dial(235, 200, 170, 120, 20, "km/h", speed)
    # TFT mit Rahmen
    d.rounded_rectangle((470, 22, 1290, 320), 18, fill=(4, 8, 16), outline=(46, 50, 58), width=6)
    # Hintergrundverlauf
    for y in range(32, 312):
        t = (y - 32) / 280
        d.line((480, y, 1280, y), fill=(int(6 + 10 * t), int(18 + 26 * t), int(38 + 50 * t)))
    # Bus-Grafik links (Fahrzeug von oben, Türen)
    d.rounded_rectangle((540, 70, 640, 270), 22, outline=(120, 190, 255), width=5)
    for k in range(4):
        d.line((552, 110 + k * 40, 628, 110 + k * 40), fill=(60, 120, 190), width=3)
    d.rectangle((636, 120, 646, 160), fill=(80, 230, 120))
    d.rectangle((636, 200, 646, 240), fill=(80, 230, 120))
    # Gangstufe groß, Bogenanzeige
    d.arc((720, 60, 960, 300), 200, 340, fill=(90, 170, 255), width=10)
    d.text((840, 175), gear, font=_font(130), fill=(240, 246, 252), anchor="mm")
    d.text((840, 270), f"{speed:d} km/h", font=_font(30), fill=(150, 205, 255), anchor="mm")
    # Bordcomputer rechts
    d.text((1010, 80), "12:34", font=_font(34), fill=(235, 240, 245), anchor="lm")
    d.text((1150, 80), "7 °C", font=_font(30, False), fill=(200, 210, 220), anchor="lm")
    d.text((1010, 140), "Linie 8  Coburg Bf", font=_font(24, False), fill=(170, 200, 230), anchor="lm")
    d.text((1010, 190), "Kraftstoff", font=_font(22, False), fill=(150, 160, 170), anchor="lm")
    d.rectangle((1010, 210, 1250, 226), outline=(120, 130, 140), width=2)
    d.rectangle((1012, 212, 1180, 224), fill=(90, 200, 120))
    d.text((1010, 262), "123 456 km", font=_font(24, False), fill=(150, 160, 170), anchor="lm")
    # Tastenreihe unter dem TFT
    for k in range(8):
        x = 560 + k * 85
        d.rounded_rectangle((x, 336, x + 60, 378), 8, fill=(30, 32, 36), outline=(70, 74, 80), width=2)
        d.line((x + 18, 357, x + 42, 357), fill=(190, 195, 200), width=3)
    # Kontrollleuchten oben rechts
    for i, c in enumerate([(255, 150, 0), (230, 40, 30), (40, 200, 70)]):
        d.ellipse((1310 + i * 40, 30, 1336 + i * 40, 56), fill=c)
    # kleines Rundinstrument rechts (Vorratsdruck)
    dial(1430, 220, 105, 10, 2, "bar", 8.4, 150, 390, nums=True)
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


def weave_image(n=256, base=(44, 45, 48), seed=5):
    """Feines Stoffgewebe (dunkelgrau) für den Fahrersitz."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:n, 0:n]
    w = ((x // 2 + y // 2) % 2) * 6 + ((x // 8 + y // 8) % 2) * 3
    a = np.stack([np.full((n, n), c, float) for c in base], -1) + w[..., None] + rng.normal(0, 3, (n, n, 1))
    return np.clip(a, 0, 255).astype(np.uint8)


def switch_image(cols=8, rows=2, seed=3, tint=(14, 15, 17)):
    """Wippschalterfeld: dunkle Wippen mit kleinen Piktogrammen und LED-Fenstern."""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(seed)
    cw, ch = 96, 120
    W, H = cols * cw, rows * ch
    im = Image.new("RGB", (W, H), tint)
    d = ImageDraw.Draw(im)
    col = (200, 204, 210)
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw + 7, r * ch + 7
            x1, y1 = x0 + cw - 14, y0 + ch - 14
            d.rounded_rectangle((x0, y0, x1, y1), 9, fill=(30, 31, 35), outline=(52, 54, 60), width=2)
            d.rounded_rectangle((x0 + 4, y0 + 4, x1 - 4, y0 + (y1 - y0) * 0.45), 7, fill=(40, 41, 46))   # Wippe oben
            cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * 0.62
            kind = int(rng.integers(0, 7))
            s_ = 11
            if kind == 0:      # Lampe
                d.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), outline=col, width=3)
                for a in range(0, 360, 60):
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    d.line((cx + ca * 10, cy + sa * 10, cx + ca * 14, cy + sa * 14), fill=col, width=2)
            elif kind == 1:    # Lüfter
                for a in (90, 210, 330):
                    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
                    d.ellipse((cx + ca * 7 - 5, cy - sa * 7 - 5, cx + ca * 7 + 5, cy - sa * 7 + 5), fill=col)
            elif kind == 2:    # Wischer
                d.arc((cx - s_, cy - s_, cx + s_, cy + s_), 200, 340, fill=col, width=3)
                d.line((cx, cy + 6, cx - 7, cy - 9), fill=col, width=3)
            elif kind == 3:    # Tür
                d.rectangle((cx - 8, cy - s_, cx + 8, cy + s_), outline=col, width=3)
                d.line((cx - 3, cy, cx + 3, cy), fill=col, width=3)
            elif kind == 4:    # Heizung
                for k in (-6, 0, 6):
                    d.line((cx + k, cy - s_, cx + k + 3, cy, cx + k, cy + s_), fill=col, width=2)
            elif kind == 5:    # Rampe / Kneeling
                d.line((cx - s_, cy + 8, cx + s_, cy + 8), fill=col, width=3)
                d.polygon([(cx, cy - 10), (cx - 7, cy), (cx + 7, cy)], fill=col)
            if rng.random() < 0.45:
                led = (255, 150, 0) if rng.random() < 0.6 else (60, 220, 80)
                d.rectangle((cx - 9, y0 + 10, cx + 9, y0 + 15), fill=led)
    return np.array(im)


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
    key = round(float(z), 4)
    tab = _INNER_CACHE.get(key)
    if tab is None:
        us = np.linspace(K.XF_C - 0.05, K.U4 + 0.05, 400)
        zz = np.full_like(us, key)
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
    M["armatur"] = B._principled("Armaturen Hellgrau", (0.30, 0.31, 0.325), rough=0.62)
    M["armatur_mittel"] = B._principled("Armaturen Mittelgrau", (0.085, 0.092, 0.11), rough=0.55)
    M["konsole"] = B._principled("Konsole Blaugrau", (0.095, 0.105, 0.13), rough=0.5)
    M["etikett"] = B.image_material("Etikett Konsole", np_image("Etikett", label_card_image()), rough=0.4)
    M["armatur_dunkel"] = B._principled("Armaturen Dunkelgrau", (0.028, 0.029, 0.032), rough=0.5)
    M["panel"] = B._principled("Schalttafel Schwarz", (0.010, 0.010, 0.011), rough=0.35, coat=0.3)
    M["lenkrad"] = B._principled("Lenkrad Leder", (0.032, 0.033, 0.036), rough=0.55)
    M["silber"] = B._principled("Zierteile Silber", (0.62, 0.63, 0.65), rough=0.18, metal=1.0)
    M["fahrersitz"] = B.image_material("Fahrersitz Stoff", np_image("Sitzstoff", weave_image()), rough=0.95)
    M["gurt"] = B._principled("Gurt", (0.02, 0.02, 0.02), rough=0.8)
    M["rot_knopf"] = B._principled("Not-Aus Rot", (0.6, 0.02, 0.02), rough=0.3, coat=0.5)
    M["drucker"] = B._principled("Drucker Gehäuse", (0.06, 0.065, 0.07), rough=0.45)
    M["fahrschein"] = B._principled("Fahrschein Papier", (0.9, 0.9, 0.86), rough=0.8)
    M["taste"] = B._principled("Taste Grau", (0.3, 0.32, 0.34), rough=0.4)
    M["boden_fahrer"] = B._principled("Boden Fahrerplatz", (0.26, 0.27, 0.28), rough=0.85)
    M["kombi"] = B.image_material("Kombiinstrument", np_image("Kombiinstrument", cluster_image()), rough=0.15, emit_strength=1.4)
    M["schalter"] = B.image_material("Schalter Konsole", np_image("Schalter1", switch_image(8, 3, 1)), rough=0.5, emit_strength=0.1)
    M["schalter2"] = B.image_material("Schalter Armatur links", np_image("Schalter2", switch_image(5, 4, 7)), rough=0.5, emit_strength=0.1)
    M["schalter3"] = B.image_material("Schalter rechts", np_image("Schalter3", switch_image(4, 2, 11)), rough=0.5, emit_strength=0.1)
    M["gangtasten"] = B.image_material("Gangtasten", np_image("Gangtasten", label_image(list("RND1234"), 1, 7)), rough=0.4, emit_strength=0.15)
    M["tuertasten"] = B.image_material("Türtasten", np_image("Tuertasten", label_image(["1", "2", "3", "A", "K", "X"], 2, 3)), rough=0.4, emit_strength=0.1)
    M["klima"] = B.image_material("Klimabedienteil", np_image("Klima", climate_image()), rough=0.3, emit_strength=0.5)
    M["druckerschirm"] = B.image_material("Drucker Bildschirm", np_image("Druckerschirm", printer_screen_image()), rough=0.15, emit_strength=1.2)


# ---------------------------------------------------------------- umlaufendes Armaturenbrett
C_DRV = np.array([4.86, 0.60])          # Bezugspunkt des Fahrers (Draufsicht): das Brett wölbt sich darum
DASH_TH = (-42.0, 40.0)                 # Winkelbereich (Grad, 0 = geradeaus, + = links)
# Profile (Abstand d vom Bezugspunkt, Höhe z) vom Boden bis zur Frontscheibe; gleiche Punktzahl
_PZ = PLATFORM_Z
DASH_MID = np.array([(1.00, _PZ), (0.86, _PZ + 0.03), (0.82, 0.78), (0.77, 0.90), (0.74, 0.98), (0.73, 1.03),
                     (0.745, 1.05), (0.772, 1.165), (0.695, 1.212), (0.700, 1.236), (0.77, 1.258), (0.90, 1.28),
                     (1.04, 1.295), (1.22, 1.300)])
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
    w = _ss((th + 27.0) / 10.0)
    return DASH_MID * w + DASH_SIDE * (1 - w)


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


def dash_pos(th, z, out=0.0):
    d = face_d(th, z) - out
    t = math.radians(th)
    return np.array([C_DRV[0] + d * math.cos(t), C_DRV[1] + d * math.sin(t), z])


def dash_sweep(mb, M):
    ths = np.arange(DASH_TH[0], DASH_TH[1] + 0.01, 2.0)
    profs = np.array([dash_profile(t) for t in ths])
    nt, nr = profs.shape[:2]
    V = np.array([[dash_point(t, d, z) for d, z in profs[i]] for i, t in enumerate(ths)])
    Pt = np.gradient(V, axis=0)
    left, right = [], []
    for k in range(nr - 1):
        E = V[:, k + 1] - V[:, k]
        nl, nr_ = -np.cross(Pt[:, k], E), -np.cross(Pt[:, k + 1], E)
        for nn in (nl, nr_):
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-12)
        left.append(nl); right.append(nr_)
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
        F = [(i, i + 1, nt + i + 1, nt + i) for i in range(nt - 1)]
        black = [f for i, f in enumerate(F) if 1 <= k <= 6 and -39 <= (ths[i] + ths[i + 1]) / 2 <= -21]
        rest = [f for f in F if f not in black]
        mb.add(P, rest, M[DASH_MATS[k]], normals=N, flip_to=N)
        if black:
            mb.add(P, black, M["panel"], normals=N, flip_to=N)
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
    # Beifahrerseite: gerades Brett bis zur Tür
    prof = [(5.96, 1.24), (5.96, 0.40), (5.70, 0.40), (5.66, 0.62), (5.56, 0.82), (5.50, 1.02),
            (5.52, 1.17), (5.60, 1.27), (5.80, 1.30), (5.93, 1.29)]
    prism_xz_inside(mb, M["armatur"], prof, -1.15, 0.02, wall=0.11)
    # Kombiinstrument in der Hutze (Rundinstrument links, TFT Mitte, kleines Instrument rechts)
    R = dash_frame(0, 12)
    c = dash_pos(0, 1.105, 0.006)
    cw, chh = 0.42, 0.108
    panel_quad(mb, M["kombi"], c, R, cw, chh)
    B.add_rounded_box(mb, M["panel"], (0.02, cw + 0.035, chh + 0.03), 0.018, c + R[:, 0] * 0.0105, rot=R, seg=2)
    for off, r in ((cw * 545 / 1560, cw * 178 / 1560), (-cw * 650 / 1560, cw * 112 / 1560)):  # Chromringe
        cc = c - R[:, 0] * 0.003 + R[:, 1] * off
        ring = [cc + (R[:, 1] * math.cos(a) + R[:, 2] * math.sin(a)) * r for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
        _closed_tube(mb, M["silber"], ring, 0.003, 8)
    # links: senkrechte Düse neben der Hutze, darüber hinaus der schwarze Schalterblock (5 x 4)
    R = dash_frame(20, 5, yaw=10)
    vent(mb, M, dash_pos(20, 1.31, 0.004), R, 0.058, 0.11, 5, vertical=True)
    R = dash_frame(31, 9, yaw=0)
    c = dash_pos(31, 1.33, 0.004)
    c[1] = 0.995
    B.add_rounded_box(mb, M["panel"], (0.025, 0.20, 0.15), 0.012, c + R[:, 0] * 0.008, rot=R, seg=2)
    panel_quad(mb, M["schalter2"], c - R[:, 0] * 0.0055, R, 0.18, 0.135)
    # rechter Flügel: Düse, Feld mit Warnblinkschalter, untere Düse, Ablagefach
    R = dash_frame(-27, 10)
    vent(mb, M, dash_pos(-27, 1.215, 0.004), R, 0.115, 0.075, 4)
    R = dash_frame(-31, 18)
    c = dash_pos(-31, 1.06, 0.004)
    B.add_rounded_box(mb, M["panel"], (0.025, 0.16, 0.095), 0.012, c + R[:, 0] * 0.008, rot=R, seg=2)
    panel_quad(mb, M["schalter3"], c - R[:, 0] * 0.0055 + R[:, 1] * 0.025, R, 0.10, 0.07)
    B.add_rounded_box(mb, M["rot_knopf"], (0.016, 0.035, 0.035), 0.006, c - R[:, 0] * 0.008 - R[:, 1] * 0.05, rot=R, seg=1)
    R = dash_frame(-21, 12)
    c = dash_pos(-21, 0.88, 0.004)
    B.add_rounded_box(mb, M["panel"], (0.02, 0.12, 0.11), 0.012, c + R[:, 0] * 0.006, rot=R, seg=2)
    for k in range(6):
        o = R[:, 1] * ((k + 0.5) / 6 - 0.5) * 0.10
        B.add_rounded_box(mb, M["armatur_dunkel"], (0.02, 0.006, 0.09), 0.002, c - R[:, 0] * 0.004 + o, rot=R, seg=1)
    R = dash_frame(-37, 15)
    c = dash_pos(-37, 0.90, 0.002)
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.015, 0.15, 0.13), 0.015, c, rot=R, seg=2)
    B.add_rounded_box(mb, M["silber"], (0.01, 0.05, 0.012), 0.004, c - R[:, 0] * 0.009 + R[:, 2] * 0.045, rot=R, seg=1)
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


# ---------------------------------------------------------------- Konsole links
def console(mb, M):
    """Konsole an der linken Seitenwand nach dem Cockpitfoto (Lage aus dem Kameraabgleich)."""
    y0, y1 = 0.92, 1.205
    ym = (y0 + y1) / 2
    # Seitenprofil: hinten Ablage mit Getränkehaltern, dann Schalterhang, vorn Gehäuse für Licht/Klima mit Not-Aus
    prof = [(4.64, PLATFORM_Z), (5.70, PLATFORM_Z), (5.70, 1.245), (5.34, 1.245), (5.31, 1.232), (5.285, 1.13),
            (5.03, 1.07), (5.00, 1.062), (4.72, 1.062), (4.665, 1.04), (4.64, 1.0)]
    prism_xz(mb, M["konsole"], prof, y0, y1)
    # vorn bis zur Frontwand geschlossen
    prism_xz_inside(mb, M["konsole"], [(5.60, 0.95), (6.40, 0.95), (6.40, 1.245), (5.60, 1.245)], y0, y1, wall=0.11)
    # schwarze Ablage mit erhabenem Rand
    tray = [(4.665, 1.062), (5.00, 1.064), (5.03, 1.072), (5.285, 1.132)]
    edge = B.densify_ring(np.array(tray + [tray[-1]]), 0.02)
    for yy in (y0 + 0.012, y1 - 0.012):
        B.tube(mb, M["panel"], np.column_stack([edge[:, 0], np.full(len(edge), yy), edge[:, 1] + 0.008]), 0.012, 10)
    B.add_rounded_box(mb, M["panel"], (0.03, y1 - y0, 0.03), 0.012, (4.668, ym, 1.068), seg=2)
    B.add_rounded_box(mb, M["panel"], (0.34, y1 - y0 - 0.01, 0.010), 0.004, (4.835, ym, 1.064), seg=1)
    # geneigtes Schalterfeld: drei Reihen Wippschalter quer, Gangtastenleiste am inneren Rand
    t = math.atan2(0.06, 0.255)
    Rs = B.rot_y(-t)
    sl = np.array([math.cos(t), 0, math.sin(t)])
    nrm = np.array([-math.sin(t), 0, math.cos(t)])
    c = np.array([5.158, ym, 1.101]) + nrm * 0.005
    B.add_rounded_box(mb, M["panel"], (0.262, y1 - y0 - 0.01, 0.012), 0.005, c, rot=Rs, seg=1)
    quad(mb, M["schalter"], c + nrm * 0.0065 + np.array([0, 0.03, 0]) + sl * 0.03, np.array([0, -1.0, 0]) * 0.098, sl * 0.098 * 0.47)
    gc = c + nrm * 0.0065 + np.array([0, -(y1 - y0) / 2 + 0.03, 0])
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.245, 0.042, 0.012), 0.005, gc - nrm * 0.002, rot=Rs, seg=1)
    quad(mb, M["gangtasten"], gc + nrm * 0.005, np.array([0, -1.0, 0]) * 0.0165, sl * 0.115)
    rs = c + nrm * 0.012 - sl * 0.085 + np.array([0, 0.105, 0])                   # Schalter mit roter Klappe
    B.add_rounded_box(mb, M["rot_knopf"], (0.045, 0.03, 0.022), 0.005, rs, rot=Rs, seg=1)
    # Gehäusefront (zum Fahrer): Lichtdrehschalter links, Klimabedienteil rechts
    t2 = math.atan2(0.102, 0.025)
    n2 = np.array([-math.sin(t2), 0, math.cos(t2)])
    up2 = np.array([math.cos(t2), 0, math.sin(t2)])
    c2 = np.array([5.298, ym, 1.18]) + n2 * 0.004
    B.add_rounded_box(mb, M["panel"], (0.112, y1 - y0 - 0.01, 0.012), 0.005, c2, rot=B.rot_y(-t2), seg=1)
    kc = c2 + n2 * 0.006 + np.array([0, 0.09, 0])
    lathe_at(mb, M["silber"], [(0.0, 0.0), (0.034, 0.0), (0.034, 0.007), (0.027, 0.009)], kc, n2, 32)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.024, 0.0), (0.024, 0.026), (0.0, 0.028)], kc, n2, 24)
    B.add_rounded_box(mb, M["panel"], (0.012, 0.045, 0.012), 0.005, kc + n2 * 0.034, rot=orient_y(n2) @ B.rot_z(0.4), seg=1)
    quad(mb, M["klima"], c2 + n2 * 0.0065 + np.array([0, -0.04, 0]), np.array([0, -1.0, 0]) * 0.078, up2 * 0.03)
    # Not-Aus auf dem Gehäuse
    eo = np.array([5.37, 1.155, 1.245])
    lathe_at(mb, M["gelb"], [(0.0, 0.0), (0.03, 0.0), (0.03, 0.012), (0.02, 0.016), (0.0, 0.016)], eo, (0, 0, 1), 24)
    lathe_at(mb, M["rot_knopf"], [(0.0, 0.016), (0.011, 0.016), (0.011, 0.03), (0.026, 0.032), (0.024, 0.044), (0.0, 0.048)], eo, (0, 0, 1), 24)
    # Ablage: zwei Getränkehalter, Hebel mit Faltenbalg, Drehknopf, Türtastenfeld, Etikett, USB
    for x in (4.75, 4.86):
        P, F = B.lathe([(0.0, -0.075), (0.036, -0.075), (0.040, 0.0)], 24)
        P = P @ B.rot_x(math.pi / 2).T + np.array([x, 1.125, 1.071])
        mb.add(P, F, M["armatur_dunkel"], flip_to=-(P - np.array([x, 1.125, 1.03])))
        _closed_tube(mb, M["panel"], [np.array([x, 1.125, 1.072]) + 0.043 * np.array([math.cos(a), math.sin(a), 0]) for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)], 0.006, 8)
    hb = np.array([4.90, 1.02, 1.07])
    lathe_at(mb, M["gurt"], [(0.036, 0.0), (0.03, 0.018), (0.022, 0.036), (0.013, 0.055)], hb, (0, 0, 1), 16)
    B.tube(mb, M["armatur_dunkel"], np.array([hb + (0, 0, 0.04), hb + (0.006, 0, 0.08), hb + (0.015, 0, 0.11)]), 0.010, 10)
    B.add_rounded_box(mb, M["lenkrad"], (0.05, 0.032, 0.06), 0.014, hb + (0.02, 0, 0.13), rot=B.rot_y(-0.3), seg=2)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.016, 0.0), (0.016, 0.012), (0.0, 0.014)], np.array([4.87, 0.965, 1.07]), (0, 0, 1), 16)
    kp = np.array([5.045, 1.08, 1.083])
    Rk = B.rot_y(-t)
    B.add_rounded_box(mb, M["panel"], (0.095, 0.075, 0.012), 0.008, kp, rot=Rk, seg=1)
    quad(mb, M["tuertasten"], kp + nrm * 0.0065, np.array([0, -0.03, 0]), sl * 0.045)
    quad(mb, M["etikett"], np.array([4.98, 1.15, 1.0705]), np.array([0, -0.022, 0]), np.array([0.032, 0, 0]))
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.035, 0.05, 0.012), 0.004, (5.06, 0.975, 1.082), rot=Rk, seg=1)


def side_trim(mb, M):
    """Verkleidung der Seitenwand am Fahrerplatz (blaugrau bis zur Fensterbrüstung) mit langem Ablagefach."""
    yi = K.HW - 0.06 - 0.006
    wall = [(4.10, PLATFORM_Z), (5.62, PLATFORM_Z), (5.62, 1.20), (4.10, 1.20)]
    prism_xz(mb, M["konsole"], wall, yi - 0.012, yi)
    prof = [(4.10, PLATFORM_Z), (4.66, PLATFORM_Z), (4.66, 0.98), (4.10, 0.98)]
    prism_xz(mb, M["konsole"], prof, 1.06, 1.205)
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.46, 0.10, 0.06), 0.01, (4.38, 1.13, 0.955), seg=1)
    B.tube(mb, M["konsole"], np.array([(4.12, 1.065, 0.985), (4.64, 1.065, 0.985)]), 0.012, 10)


# ---------------------------------------------------------------- Lenkrad
def steering_wheel(mb, M):
    """Lenkrad nach dem Foto: runder dicker Kranz, großer trapezförmiger Pralltopf mit Chromspange,
    seitliche Speichen mit Tastenfeldern, unten offener U-Bügel."""
    R = B.rot_y(-WHEEL_TILT)                    # lokal: x = oben auf dem Kranz, y = links, z = zum Fahrer

    def L(x, y, z=0.0):
        return WHEEL_C + R @ np.array([x, y, z])

    def to3d(z0):
        return lambda xy, h: WHEEL_C + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), z0 + h)]) @ R.T
    rr = 0.245
    ring = [L(rr * math.cos(a), rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
    _closed_tube(mb, M["lenkrad"], ring, 0.022, 16)
    # Pralltopf: Trapez, oben breit, in zwei Lagen (gewölbt)
    pad = Polygon([(0.085, 0.125), (0.085, -0.125), (-0.095, -0.08), (-0.095, 0.08)]).buffer(-0.03).buffer(0.03, quad_segs=8)
    B.extrude_2d(mb, M["lenkrad"], pad, 0.040, to3d(0.0))
    dome(mb, M["lenkrad"], pad, 0.040, 0.026, 0.06, WHEEL_C, R)
    # seitliche Speichen zum Kranz
    for sgn in (-1, 1):
        sp = Polygon([(0.06, sgn * 0.10), (0.03, sgn * 0.235), (-0.025, sgn * 0.235), (-0.06, sgn * 0.10)]).buffer(0.012, quad_segs=6)
        B.extrude_2d(mb, M["lenkrad"], sp, 0.03, to3d(0.0))
        # Tastenfeld mit Silberrahmen
        fc = (0.022, sgn * 0.158)
        frame = Point(fc).buffer(1.0, quad_segs=12)
        frame = shapely.affinity.scale(frame, 0.036, 0.05)
        B.extrude_2d(mb, M["silber"], frame.difference(frame.buffer(-0.006)), 0.006, to3d(0.03))
        B.extrude_2d(mb, M["panel"], frame.buffer(-0.006), 0.003, to3d(0.03))
        for dx, dy in ((0.014, 0.0), (-0.014, 0.0), (0.0, 0.02), (0.0, -0.02), (0.0, 0.0)):
            B.add_rounded_box(mb, M["taste"], (0.012, 0.014, 0.008), 0.003, L(fc[0] + dx, fc[1] + dy, 0.035), rot=R, seg=1)
    # unterer U-Bügel: zwei Arme vom Topf zum Kranz, unten geschlossen über den Kranz
    u_path = [(-0.075, 0.062), (-0.14, 0.078), (-0.20, 0.080), (-0.232, 0.055), (-0.245, 0.0),
              (-0.232, -0.055), (-0.20, -0.080), (-0.14, -0.078), (-0.075, -0.062)]
    B.tube(mb, M["lenkrad"], np.array([L(a, b, 0.012) for a, b in spline(u_path, 48)]), 0.016, 12)
    # Chromspange um den unteren Rand des Topfs bis zu den Tastenfeldern
    # Chromband um die untere Hälfte des Topfs (seitlich bis zu den Tastenfeldern)
    band = pad.buffer(0.007, quad_segs=8).difference(pad.buffer(-0.001, quad_segs=8)).intersection(box(-0.2, -0.2, 0.035, 0.2))
    B.extrude_2d(mb, M["chrom"], band, 0.046, to3d(0.0))
    from crossway import iveco_letters
    letters, lw = iveco_letters()
    hl = 0.023

    def on_pad(xy, h):
        loc = np.column_stack([0.015 + xy[:, 1] * hl, -(xy[:, 0] - lw / 2) * hl, np.full(len(xy), 0.069 + h)])
        return WHEEL_C + loc @ R.T
    B.extrude_2d(mb, M["silber"], letters, 0.0015, on_pad)


def dome(mb, mat, poly, z0, h, fall, origin, R, step=0.008):
    """Gewölbte Deckfläche über einer 2D-Form (lokal x, y): Höhe z0 am Rand bis z0 + h innen (Abstand fall)."""
    uv, tris = B.tessellate(poly, np.arange(-0.4, 0.4, step), np.arange(-0.4, 0.4, step))
    if len(uv) == 0:
        return
    bd = poly.exterior
    dist = np.array([bd.distance(Point(p)) for p in uv])
    t = np.clip(dist / fall, 0, 1)
    zz = z0 + h * (1 - (1 - t) ** 2)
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
def driver_seat(mb, M):
    """Fahrersitz nach dem Foto: breites gepolstertes Kissen und Lehne mit Ziernähten, integrierte Kopfstütze."""
    sx, sy = SEAT_X, 0.60
    fz = PLATFORM_Z
    fab = M["fahrersitz"]
    # Luftfederung mit Faltenbalg, Sitzkonsole
    lathe_at(mb, M["gurt"], [(0.0, 0.0), (0.16, 0.0)] + [(0.13 + 0.02 * (k % 2), 0.03 + k * 0.025) for k in range(8)] + [(0.0, 0.23)],
             np.array([sx, sy, fz]), (0, 0, 1), 32)
    B.add_rounded_box(mb, M["armatur_dunkel"], (0.46, 0.46, 0.06), 0.02, (sx, sy, fz + 0.27), seg=2)

    def cushion(origin, R, poly, thick, h, fall, seam):
        B.extrude_2d(mb, fab, poly, thick, lambda xy, hh: origin + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), hh - thick)]) @ R.T)
        dome(mb, fab, poly, 0.0, h, fall, origin, R, step=0.012)
        for sp in seam:
            ring = np.asarray(sp.exterior.coords)
            dist = np.array([poly.exterior.distance(Point(p)) for p in ring])
            zz = h * (1 - (1 - np.clip(dist / fall, 0, 1)) ** 2) + 0.0015
            B.tube(mb, M["gurt"], origin + np.column_stack([ring, zz]) @ R.T, 0.0025, 5)
    # Sitzkissen (leicht nach hinten geneigt)
    rc = B.rot_y(-0.07)
    oc = np.array([sx + 0.02, sy, fz + 0.375])
    cpoly = Polygon([(-0.24, -0.26), (0.26, -0.26), (0.26, 0.26), (-0.24, 0.26)]).buffer(-0.07).buffer(0.07, quad_segs=8)
    cseam = [Polygon([(-0.20, -0.15), (0.19, -0.15), (0.19, 0.15), (-0.20, 0.15)]).buffer(-0.03).buffer(0.03, quad_segs=6)]
    cushion(oc, rc, cpoly, 0.07, 0.04, 0.09, cseam)
    # Lehne mit integrierter Kopfstütze
    back = B.rot_y(-0.22)
    Rb = np.column_stack([back @ np.array([0, 0, 1.0]), np.array([0, -1.0, 0]), back @ np.array([1.0, 0, 0])])
    ob = np.array([sx - 0.21, sy, fz + 0.40])
    bpoly = Polygon([(0, -0.255), (0.56, -0.255), (0.63, -0.20), (0.68, -0.15), (0.83, -0.15), (0.85, -0.12), (0.85, 0.12),
                     (0.83, 0.15), (0.68, 0.15), (0.63, 0.20), (0.56, 0.255), (0, 0.255)]).buffer(-0.04).buffer(0.04, quad_segs=8)
    bseam = [Polygon([(0.06, -0.15), (0.54, -0.15), (0.54, 0.15), (0.06, 0.15)]).buffer(-0.03).buffer(0.03, quad_segs=6),
             Polygon([(0.66, -0.10), (0.80, -0.10), (0.80, 0.10), (0.66, 0.10)]).buffer(-0.03).buffer(0.03, quad_segs=6)]
    cushion(ob, Rb, bpoly, 0.09, 0.045, 0.10, bseam)
    shell = bpoly.buffer(0.008)
    B.extrude_2d(mb, M["armatur_dunkel"], shell, 0.025, lambda xy, hh: ob + np.column_stack([xy[:, 0], xy[:, 1], np.full(len(xy), hh - 0.11)]) @ Rb.T)
    # Gurt (vom Gurtumlenker oben links schräg über den Sitz) und Schlösser mit rotem Knopf beidseitig hinten
    B.tube(mb, M["gurt"], np.array([(sx - 0.30, sy + 0.27, fz + 1.20), (sx - 0.20, sy + 0.28, fz + 0.75), (sx - 0.16, sy + 0.27, fz + 0.45)]), 0.010, 6)
    for sgn in (-1, 1):
        bk = np.array([sx - 0.17, sy + sgn * 0.27, fz + 0.43])
        B.add_rounded_box(mb, M["gurt"], (0.035, 0.03, 0.08), 0.01, bk, seg=1)
        B.add_rounded_box(mb, M["rot_knopf"], (0.03, 0.02, 0.018), 0.006, bk + np.array([0.012, 0, 0.045]), seg=1)


# ---------------------------------------------------------------- Gesamtaufbau
def build(bus):
    """bus: crossway.Bus (Materialien, Collection)."""
    M = bus.M
    mb = B.MeshBuilder()
    # Podest mit Alu-Kante
    # Podest (nach dem Foto: neben dem Sitz schmaler, vor dem Sitz nach rechts erweitert) mit Alu-Kantenschutz
    XS, YA, YB = 5.16, 0.36, 0.17
    prism_xz(mb, M["boden_fahrer"], [(4.50, 0.36), (XS, 0.36), (XS, PLATFORM_Z), (4.50, PLATFORM_Z)], YA, K.HW - 0.07)
    prism_xz(mb, M["boden_fahrer"], [(XS, 0.36), (5.86, 0.36), (5.86, PLATFORM_Z), (XS, PLATFORM_Z)], YB, K.HW - 0.07)
    al = PLATFORM_Z + 0.004
    prism_xz(mb, M["alu"], [(4.50, al - 0.03), (XS + 0.02, al - 0.03), (XS + 0.02, al), (4.50, al)], YA - 0.012, YA + 0.03)
    prism_xz(mb, M["alu"], [(XS - 0.01, al - 0.03), (5.86, al - 0.03), (5.86, al), (XS - 0.01, al)], YB - 0.012, YB + 0.03)
    prism_xz(mb, M["alu"], [(XS - 0.012, al - 0.03), (XS + 0.03, al - 0.03), (XS + 0.03, al), (XS - 0.012, al)], YB, YA)
    prism_xz(mb, M["alu"], [(4.488, al - 0.03), (4.53, al - 0.03), (4.53, al), (4.488, al)], YA, K.HW - 0.07)
    dashboard(mb, M)
    console(mb, M)
    side_trim(mb, M)
    steering_wheel(mb, M)
    # Pedale (Stehpedale mit Rippen) und Bodenschalter
    for y, w, h in ((0.47, 0.10, 0.27), (0.70, 0.13, 0.22)):
        pc = np.array([5.66, y, PLATFORM_Z + 0.15])
        Rp = B.rot_y(-0.62)
        B.add_rounded_box(mb, M["kunststoff"], (0.025, w, h), 0.008, pc, rot=Rp, seg=1)
        for k in range(5):
            B.add_rounded_box(mb, M["panel"], (0.008, w - 0.02, 0.012), 0.003, pc + Rp @ np.array([-0.014, 0, (k - 2) * h / 6]), rot=Rp, seg=1)
    B.add_rounded_box(mb, M["alu"], (0.09, 0.09, 0.006), 0.004, (5.42, 0.86, PLATFORM_Z + 0.003), seg=1)
    lathe_at(mb, M["panel"], [(0.0, 0.0), (0.02, 0.0), (0.02, 0.012), (0.0, 0.014)], np.array([5.42, 0.86, PLATFORM_Z + 0.006]), (0, 0, 1), 16)
    driver_seat(mb, M)
    # Fahrerschutztür (halbhoch mit Glas oben) hinter dem Fahrer: eigenes Objekt
    mb_t = B.MeshBuilder()
    xd = 4.50
    B.add_rounded_box(mb_t, M["armatur"], (0.04, 0.66, 0.70), 0.015, (xd, 0.47, PLATFORM_Z + 0.42), seg=1)
    B.add_rounded_box(mb_t, M["glas_tuer"], (0.012, 0.62, 0.80), 0.006, (xd, 0.47, PLATFORM_Z + 1.20), seg=1)
    B.tube(mb_t, M["chrom"], np.array([(xd, 0.14, PLATFORM_Z), (xd, 0.14, 2.30)]), 0.02, 12)
    bus.obj(mb_t, "Fahrerschutztuer")

    ob = bus.obj(mb, "Fahrerplatz")
    # Fahrscheindrucker als eigene Objekte (Gehäuse und Bildschirm), damit das Spiel ihn bedienen kann
    mb_p, mb_s = B.MeshBuilder(), B.MeshBuilder()
    # Kassentisch / Wechselgeldschale rechts vom Fahrer, darauf der Drucker
    B.add_rounded_box(mb_p, M["armatur"], (0.40, 0.30, 0.05), 0.02, (5.08, 0.16, 1.06), seg=2)
    B.add_rounded_box(mb_p, M["armatur_dunkel"], (0.18, 0.20, 0.02), 0.008, (5.06, 0.16, 1.09), seg=1)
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
