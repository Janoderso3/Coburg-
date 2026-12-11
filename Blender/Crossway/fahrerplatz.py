"""Fahrerplatz des Crossway (Armaturenbrett ab 2024, Red-Dot-Design): Armaturen, Lenkrad,
Schalterkonsole, Fahrersitz, Pedale, Fahrerschutztür und Fahrscheindrucker."""
import math
import numpy as np
from shapely.geometry import box, Polygon, Point
from shapely.ops import unary_union
import shapely
import mapbox_earcut as earcut

import karosserie as K
import bau as B

PLATFORM_Z = 0.56          # Podest Fahrerplatz
WHEEL_C = np.array([5.33, 0.60, 1.17])
WHEEL_TILT = math.radians(36)   # Lenkradebene gegen die Waagrechte
SEAT_X = 4.80


# ------------------------------------------------------------------ Texturen
def _font(size, bold=True):
    from PIL import ImageFont
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, size)


def cluster_image(speed=0, gear="D"):
    """Digitales Kombiinstrument (12,3 Zoll) – Rundinstrument links, Mittelfeld, Rundinstrument rechts."""
    from PIL import Image, ImageDraw
    W, H = 1440, 540
    im = Image.new("RGB", (W, H), (6, 8, 12))
    d = ImageDraw.Draw(im)

    def dial(cx, cy, r, vmax, step, label, val, col=(235, 240, 245)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(40, 48, 60), width=6)
        a0, a1 = math.radians(135), math.radians(405)
        for i in range(0, vmax + 1, step // 2):
            a = a0 + (a1 - a0) * i / vmax
            big = i % step == 0
            r1 = r - (34 if big else 20)
            d.line((cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + (r - 8) * math.cos(a), cy + (r - 8) * math.sin(a)),
                   fill=col, width=5 if big else 2)
            if big:
                tx, ty = cx + (r - 62) * math.cos(a), cy + (r - 62) * math.sin(a)
                d.text((tx, ty), str(i), font=_font(28), fill=col, anchor="mm")
        a = a0 + (a1 - a0) * min(val, vmax) / vmax
        d.line((cx, cy, cx + (r - 30) * math.cos(a), cy + (r - 30) * math.sin(a)), fill=(255, 80, 30), width=8)
        d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(30, 34, 40))
        d.text((cx, cy + r * 0.45), label, font=_font(24, False), fill=(150, 160, 170), anchor="mm")

    dial(270, 270, 240, 100, 20, "km/h", speed)
    dial(W - 270, 270, 240, 25, 5, "x100/min", 6)
    # Mittelfeld
    d.rounded_rectangle((540, 40, 900, 500), 24, fill=(14, 20, 30), outline=(40, 60, 90), width=3)
    d.text((720, 150), gear, font=_font(150), fill=(240, 245, 250), anchor="mm")
    d.text((720, 260), f"{speed:d} km/h", font=_font(44), fill=(120, 200, 255), anchor="mm")
    d.text((720, 330), "Haltestellenbremse", font=_font(22, False), fill=(160, 170, 180), anchor="mm")
    d.text((720, 400), "12:34    7 °C", font=_font(30, False), fill=(200, 210, 220), anchor="mm")
    d.text((720, 455), "123 456 km", font=_font(26, False), fill=(150, 160, 170), anchor="mm")
    # Kontrollleuchten
    for i, c in enumerate([(40, 200, 60), (40, 120, 255), (255, 190, 0), (220, 40, 40)]):
        d.ellipse((560 + i * 80, 60, 590 + i * 80, 90), fill=c)
    return np.array(im)


def switch_image(cols=8, rows=2, seed=3, tint=(18, 20, 24)):
    """Schalterleiste: Wippschalter mit Symbolen (abstrakt)."""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(seed)
    cw, ch = 96, 120
    W, H = cols * cw, rows * ch
    im = Image.new("RGB", (W, H), tint)
    d = ImageDraw.Draw(im)
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw + 8, r * ch + 8
            d.rounded_rectangle((x0, y0, x0 + cw - 16, y0 + ch - 16), 10, fill=(34, 36, 42), outline=(60, 64, 72), width=2)
            kind = rng.integers(0, 4)
            cx, cy = x0 + (cw - 16) / 2, y0 + (ch - 16) / 2 + 10
            col = (220, 225, 230)
            if kind == 0:
                d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), outline=col, width=4)
            elif kind == 1:
                d.polygon([(cx - 16, cy + 12), (cx + 16, cy + 12), (cx, cy - 16)], outline=col, width=4)
            elif kind == 2:
                d.rectangle((cx - 16, cy - 8, cx + 16, cy + 8), outline=col, width=4)
            else:
                d.line((cx - 16, cy, cx + 16, cy), fill=col, width=5)
                d.line((cx, cy - 16, cx, cy + 16), fill=col, width=5)
            if rng.random() < 0.3:
                d.rectangle((x0 + 30, y0 + 12, x0 + 50, y0 + 18), fill=(255, 170, 0))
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
        tab = (P[o, 1], P[o, 0])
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
    M["armatur"] = B._principled("Armaturen Hellgrau", (0.21, 0.225, 0.25), rough=0.62)
    M["armatur_mittel"] = B._principled("Armaturen Mittelgrau", (0.075, 0.08, 0.09), rough=0.55)
    M["armatur_dunkel"] = B._principled("Armaturen Dunkel", (0.018, 0.019, 0.022), rough=0.5)
    M["lenkrad"] = B._principled("Lenkrad Leder", (0.025, 0.026, 0.028), rough=0.6)
    M["fahrersitz"] = B._principled("Fahrersitz Stoff", (0.035, 0.037, 0.04), rough=0.95)
    M["gurt"] = B._principled("Gurt", (0.02, 0.02, 0.02), rough=0.8)
    M["rot_knopf"] = B._principled("Not-Aus Rot", (0.6, 0.02, 0.02), rough=0.3, coat=0.5)
    M["drucker"] = B._principled("Drucker Gehäuse", (0.06, 0.065, 0.07), rough=0.45)
    M["fahrschein"] = B._principled("Fahrschein Papier", (0.9, 0.9, 0.86), rough=0.8)
    M["taste"] = B._principled("Taste Grau", (0.3, 0.32, 0.34), rough=0.4)
    M["kombi"] = B.image_material("Kombiinstrument", np_image("Kombiinstrument", cluster_image()), rough=0.2, emit_strength=1.6)
    M["schalter"] = B.image_material("Schalter Konsole vorn", np_image("Schalter1", switch_image(10, 3, 1)), rough=0.5, emit_strength=0.12)
    M["schalter2"] = B.image_material("Schalter Konsole", np_image("Schalter2", switch_image(6, 6, 7)), rough=0.5, emit_strength=0.12)
    M["schalter3"] = B.image_material("Schalter rechts", np_image("Schalter3", switch_image(4, 5, 11)), rough=0.5, emit_strength=0.12)
    M["druckerschirm"] = B.image_material("Drucker Bildschirm", np_image("Druckerschirm", printer_screen_image()), rough=0.15, emit_strength=1.2)


def build(bus):
    """bus: crossway.Bus (Materialien, Collection)."""
    M = bus.M
    mb = B.MeshBuilder()
    dash = M["armatur"]
    dash_dk = M["armatur_dunkel"]

    # Podest
    prism_xz(mb, M["boden"], [(4.50, 0.36), (5.86, 0.36), (5.86, PLATFORM_Z), (4.50, PLATFORM_Z)], 0.12, K.HW - 0.07)
    # Riffelblech-Kante
    prism_xz(mb, M["alu"], [(4.49, 0.36), (4.51, 0.36), (4.51, PLATFORM_Z + 0.004), (4.49, PLATFORM_Z + 0.004)], 0.12, K.HW - 0.07)

    # Armaturenbrett-Grundkörper über die ganze Breite (Profil x/z)
    prof = [(5.96, 1.24), (5.96, 0.40), (5.70, 0.40), (5.66, 0.62), (5.56, 0.82), (5.50, 1.02),
            (5.52, 1.17), (5.60, 1.27), (5.80, 1.30), (5.93, 1.29)]
    prism_xz_inside(mb, dash, prof, -1.15, 0.05, wall=0.11)
    # Fahrerseite: tieferer Knieraum, höherer Rand
    prof_d = [(5.96, 1.24), (5.96, 0.62), (5.78, 0.62), (5.72, 0.80), (5.62, 0.98), (5.57, 1.12),
              (5.58, 1.20), (5.64, 1.28), (5.80, 1.31), (5.93, 1.30)]
    prism_xz_inside(mb, dash, prof_d, 0.05, 1.15, wall=0.11)
    # Instrumentenhutze: flache, gewölbte Blende über dem Kombiinstrument, aus der Oberseite gezogen
    brow = [(5.86, 1.300), (5.74, 1.330), (5.63, 1.352), (5.55, 1.350), (5.515, 1.336),
            (5.525, 1.322), (5.56, 1.330), (5.64, 1.332), (5.75, 1.312), (5.86, 1.290)]
    prism_xz(mb, dash, brow, 0.24, 0.96)
    # dunkle Rückwand hinter dem Instrument
    quad(mb, dash_dk, (5.60, 0.60, 1.26), np.array([0, -0.34, 0]), np.array([0.25, 0, 0.97]) * 0.085)
    # Kombiinstrument (Bildschirm), zum Fahrer geneigt
    tilt = math.radians(22)
    ex = np.array([0, -0.29, 0])
    ey = np.array([math.sin(tilt), 0, math.cos(tilt)]) * 0.105
    quad(mb, M["kombi"], (5.555, 0.60, 1.245), ex, ey)
    # Rahmen ums Instrument
    B.add_rounded_box(mb, dash_dk, (0.02, 0.64, 0.26), 0.01, (5.575, 0.60, 1.245), rot=B.rot_y(-tilt), seg=1)

    # Linke Konsole (Wippschalter, Ablage, Getriebetasten) entlang der Seitenwand
    B.add_rounded_box(mb, dash, (0.50, 0.34, 0.62), 0.05, (5.52, 1.03, 0.98), seg=3)
    B.add_rounded_box(mb, dash, (0.72, 0.30, 0.26), 0.05, (5.02, 1.06, 0.86), rot=B.rot_y(0.08), seg=3)
    # Schalterfelder (Texturen) – oben auf der Konsole, zum Fahrer geneigt
    t2 = math.radians(28)
    quad(mb, M["schalter"], (5.45, 1.02, 1.293), np.array([0, -0.15, 0]),
         np.array([math.cos(0.05), 0, math.sin(0.05)]) * 0.10)
    quad(mb, M["schalter2"], (5.06, 1.05, 0.997), np.array([0, -0.12, 0]),
         np.array([math.cos(0.08), 0, math.sin(0.08)]) * 0.17)
    # Getriebe-Drucktasten D / N / R
    for i, x in enumerate((4.86, 4.91, 4.96)):
        B.add_rounded_box(mb, M["kunststoff"], (0.04, 0.05, 0.02), 0.008, (x, 1.00, 0.995), seg=1)
    # Getränkehalter
    for x in (4.75, 4.83):
        P, F = B.lathe([(0.0, -0.06), (0.035, -0.06), (0.035, 0.0)], 20)
        P = P @ B.rot_x(math.pi / 2).T + np.array([x, 1.12, 0.995])
        mb.add(P, F, dash_dk, flip_to=-(P - np.array([x, 1.12, 0.95])))
    # Not-Aus-Taster (rot auf gelb) oben links
    P, F = B.lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.012), (0.0, 0.012)], 20)
    P = P @ B.rot_x(math.pi / 2).T + np.array([5.66, 1.10, 1.30])
    mb.add(P, F, M["gelb"], flip_to=P - np.array([5.66, 1.10, 1.28]))
    P, F = B.lathe([(0.0, 0.035), (0.022, 0.03), (0.022, 0.0)], 20)
    P = P @ B.rot_x(math.pi / 2).T + np.array([5.66, 1.10, 1.312])
    mb.add(P, F, M["rot_knopf"], flip_to=P - np.array([5.66, 1.10, 1.30]))
    # Lüftungsdüsen
    for (x, y, z) in ((5.60, 1.17, 1.20), (5.60, 0.18, 1.17), (5.62, -0.70, 1.22)):
        B.add_rounded_box(mb, dash_dk, (0.03, 0.14, 0.07), 0.012, (x, y, z), seg=1)
        for k in range(4):
            B.add_rounded_box(mb, M["kunststoff"], (0.034, 0.12, 0.006), 0.002, (x - 0.002, y, z - 0.024 + k * 0.016), seg=1)
    # Rechtes Feld neben der Lenksäule (Schalter, Tür-Taster)
    B.add_rounded_box(mb, dash, (0.26, 0.26, 0.40), 0.04, (5.62, 0.17, 1.03), seg=2)
    quad(mb, M["schalter3"], (5.488, 0.17, 1.08), np.array([0, -0.11, 0]), np.array([0.25, 0, 0.97]) * 0.08)

    # Lenksäule und Lenkrad
    axis = np.array([math.sin(WHEEL_TILT), 0, -math.cos(WHEEL_TILT)])   # vom Lenkrad weg nach vorn-unten
    col_top = WHEEL_C + axis * 0.06
    col_bot = WHEEL_C + axis * 0.62
    B.tube(mb, dash_dk, np.array([col_bot, (col_bot + col_top) / 2, col_top]), 0.055, 16)
    R = B.rot_y(-WHEEL_TILT)                    # lokale Ebene (b, a), Normale z zum Fahrer
    ring = d_ring()
    path = np.array([WHEEL_C + R @ np.array([b * 1.0, a, 0]) for a, b in ring] + [WHEEL_C + R @ np.array([ring[0][1], ring[0][0], 0])])
    # geschlossener Kranz (Tube ohne Deckel)
    _closed_tube(mb, M["lenkrad"], path[:-1], 0.018)
    # Speichen und Pralltopf
    for sgn in (-1, 1):
        sp = [WHEEL_C + R @ np.array([0.0, sgn * 0.06, 0.02]), WHEEL_C + R @ np.array([0.02, sgn * 0.225, 0.0])]
        B.add_rounded_box(mb, M["lenkrad"], (0.05, 0.17, 0.025), 0.012, (sp[0] + sp[1]) / 2, rot=R, seg=2)
        B.add_rounded_box(mb, M["kunststoff"], (0.035, 0.05, 0.012), 0.006, WHEEL_C + R @ np.array([-0.005, sgn * 0.13, 0.016]), rot=R, seg=1)
    B.add_rounded_box(mb, M["lenkrad"], (0.15, 0.17, 0.05), 0.035, WHEEL_C + R @ np.array([-0.01, 0, 0.03]), rot=R, seg=3)
    B.add_rounded_box(mb, M["lenkrad"], (0.12, 0.05, 0.03), 0.012, WHEEL_C + R @ np.array([-0.10, 0, 0.01]), rot=R, seg=2)
    # Chromspange in U-Form um den Pralltopf
    u_loc = [(0.045, -0.088), (-0.02, -0.088), (-0.068, -0.075), (-0.088, -0.035), (-0.092, 0.0),
             (-0.088, 0.035), (-0.068, 0.075), (-0.02, 0.088), (0.045, 0.088)]
    B.tube(mb, M["chrom"], np.array([WHEEL_C + R @ np.array([a, b, 0.050]) for a, b in u_loc]), 0.004, 8)
    # IVECO-Schriftzug auf dem Pralltopf
    from crossway import iveco_letters
    letters, lw = iveco_letters()
    hl = 0.019
    def on_pad(xy, h):
        loc = np.column_stack([0.018 + xy[:, 1] * hl, -(xy[:, 0] - lw / 2) * hl, np.full(len(xy), 0.0545 + h)])
        return WHEEL_C + loc @ R.T
    B.extrude_2d(mb, M["chrom"], letters, 0.0015, on_pad)

    # Pedale
    for y, w, h in ((0.47, 0.09, 0.26), (0.68, 0.11, 0.20)):
        B.add_rounded_box(mb, M["kunststoff"], (0.02, w, h), 0.008, (5.70, y, PLATFORM_Z + 0.16), rot=B.rot_y(-0.6), seg=1)

    # Fahrersitz (luftgefedert)
    sx, sy = SEAT_X, 0.62
    B.add_rounded_box(mb, M["kunststoff"], (0.34, 0.36, 0.30), 0.04, (sx, sy, PLATFORM_Z + 0.15), seg=1)
    B.add_rounded_box(mb, M["fahrersitz"], (0.52, 0.52, 0.13), 0.05, (sx + 0.02, sy, PLATFORM_Z + 0.37), rot=B.rot_y(-0.06), seg=3)
    back = B.rot_y(-0.22)
    B.add_rounded_box(mb, M["fahrersitz"], (0.14, 0.52, 0.66), 0.06, (sx - 0.24, sy, PLATFORM_Z + 0.78), rot=back, seg=3)
    B.add_rounded_box(mb, M["fahrersitz"], (0.12, 0.34, 0.24), 0.05, (sx - 0.33, sy, PLATFORM_Z + 1.22), rot=back, seg=3)
    B.add_rounded_box(mb, M["fahrersitz"], (0.36, 0.07, 0.06), 0.025, (sx - 0.02, sy - 0.30, PLATFORM_Z + 0.62), seg=2)
    # Gurt
    B.tube(mb, M["gurt"], np.array([(sx - 0.30, sy + 0.25, PLATFORM_Z + 1.15), (sx - 0.12, sy + 0.05, PLATFORM_Z + 0.85),
                                    (sx + 0.05, sy - 0.20, PLATFORM_Z + 0.45)]), 0.012, 6)

    # Fahrerschutztür (halbhoch mit Glas oben) hinter dem Fahrer, Fahrscheindrucker vorn rechts
    xd = 4.50
    B.add_rounded_box(mb, dash, (0.04, 0.66, 0.70), 0.015, (xd, 0.47, PLATFORM_Z + 0.42), seg=1)
    B.add_rounded_box(mb, M["glas_tuer"], (0.012, 0.62, 0.80), 0.006, (xd, 0.47, PLATFORM_Z + 1.20), seg=1)
    B.tube(mb, M["chrom"], np.array([(xd, 0.14, PLATFORM_Z), (xd, 0.14, 2.30)]), 0.02, 12)
    # Kassentisch / Wechselgeldschale rechts vom Fahrer
    B.add_rounded_box(mb, dash, (0.42, 0.30, 0.05), 0.02, (5.10, 0.17, 1.06), seg=2)
    B.add_rounded_box(mb, dash_dk, (0.18, 0.20, 0.02), 0.008, (5.12, 0.16, 1.09), seg=1)

    ob = bus.obj(mb, "Fahrerplatz")
    # Fahrscheindrucker als eigene Objekte (Gehäuse und Bildschirm), damit das Spiel ihn bedienen kann
    mb_p, mb_s = B.MeshBuilder(), B.MeshBuilder()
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
