"""IVECO Crossway LE Line 12 m (ab Modelljahr 2024) – Aufbau des 3D-Modells in Blender.

Aufruf (ohne Oberfläche):
    python crossway.py --out crossway.blend --glb crossway.glb
"""
import os
import sys
import math
import argparse

import numpy as np
import bpy
import shapely
from shapely.geometry import box, Point, Polygon, LineString
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import karosserie as K   # noqa: E402
import bau as B          # noqa: E402

UF, UR, UL = K.u_front, K.u_rear, K.u_left
UF0 = UF(0.0)            # Frontmitte in u
UR0 = UR(0.0)            # Heckmitte in u
SPAN = K.U_END - K.U_START

# ---------------------------------------------------------------- Aufteilung
FRONT_DOOR = (4.30, 5.40)        # Tür 1 (rechts), x-Bereich
MID_DOOR = (-1.25, -0.05)        # Tür 2 (rechts)
DOOR_TOP = 2.62
BELT = 1.46                      # Unterkante Fensterband
BAND_TOP = 2.86                  # Oberkante Fensterband (dann weißes Dach)
WIN_BOT, WIN_TOP = 1.50, 2.55    # durchsichtige Scheiben
BLK_FRONT = 0.985                # Unterkante schwarze Frontmaske (Mitte)
BLK_SIDE = 1.09                  # ... an den Ecken und Seiten
WS_BOT, WS_TOP = 1.175, 2.62     # Frontscheibe (durchsichtig) bis auf die Zierleiste (Fotos: Lippe 1.17)
FRIT_TOP = 1.30                   # Oberkante des schwarzen Siebdruckrands (nur von außen sichtbar)
DISPLAY = (2.67, 2.905)          # Zielanzeige

RIGHT_WINDOWS = [(2.98, 4.22, True), (1.42, 2.90, True), (0.03, 1.34, False),
                 (-2.70, -1.33, True), (-4.24, -2.78, True), (-5.62, -4.32, False)]
LEFT_WINDOWS = [(3.05, 4.38, False), (1.50, 2.97, True), (-0.06, 1.42, False), (-1.62, -0.14, True),
                (-3.18, -1.70, True), (-4.74, -3.26, False), (-5.62, -4.82, False)]
DRIVER_WIN = (4.48, 5.37)

# Scheinwerfer rechts (Blick von vorn links im Bild): innen tief, außen hoch, läuft in die Ecke
HEADLIGHT = None
DRL_PATH = None


def _headlight():
    """Umriss aus dem Kameraabgleich mit einem Foto des Crossway 12 LE (Innenkante bei y = -0.645,
    innen 0.19 m hoch, außen bis in die Ecke gezogen)."""
    from shapely.geometry import Polygon as _P
    pts = [(5.516, 0.798), (5.571, 0.794), (5.725, 0.766), (5.880, 0.730), (6.030, 0.690), (6.218, 0.654),
           (6.276, 0.646), (6.305, 0.550), (6.313, 0.454),
           (6.218, 0.486), (6.097, 0.510), (5.934, 0.554), (5.829, 0.582), (5.729, 0.618), (5.667, 0.638),
           (5.637, 0.662), (5.604, 0.686), (5.575, 0.710), (5.533, 0.726), (5.512, 0.746), (5.508, 0.770)]
    p = _P(pts).buffer(0)
    p = p.buffer(-0.010, join_style=1).buffer(0.010, join_style=1)
    # LED-Lichtleiter: oben außen beginnend, in der Mitte steil abfallend, dann entlang der Unterkante
    drl = [(5.583, 0.746), (5.604, 0.742), (5.717, 0.714), (5.767, 0.678), (5.809, 0.634), (5.842, 0.606),
           (5.905, 0.590), (6.005, 0.570), (6.097, 0.546), (6.168, 0.522), (6.180, 0.508)]
    return p, drl


def mask_edge(u):
    """Unterkante der schwarzen Frontmaske: Mitte 0.985, zu den Ecken auf 1.09 ansteigend (Foto-Abgleich)."""
    s = np.abs(np.asarray(u, float) - UF0)
    t = np.clip((s - 0.60) / 0.95, 0, 1)
    return BLK_FRONT + (BLK_SIDE - BLK_FRONT) * t * t * (3 - 2 * t)


HEADLIGHT, DRL_PATH = _headlight()

# Heckscheibe (Foto-Abgleich): 2.135 bis 2.88 m, fast heckbreit, oben kleine, unten größere Eckradien;
# die dritten Bremsleuchten sitzen darüber im Dachabschluss
# Heckscheibe nach dem Heckfoto (Kontur spaltenweise abgetastet und auf die Haut rückprojiziert), Hälfte y > 0:
# Oberkante gerade bei 2.856, bis 2.56 volle Breite, darunter trapezförmig eingezogen bis ±0.85 an der leicht
# gebogenen Unterkante (2.13 .. 2.15)
RW_HALF = [(0.0, 2.856), (1.058, 2.856), (1.058, 2.56), (1.04, 2.48), (1.005, 2.38), (0.965, 2.29), (0.925, 2.21), (0.89, 2.15), (0.85, 2.128),
           (0.60, 2.138), (0.30, 2.149), (0.0, 2.152)]


def _half_to_uz(half):
    """Symmetrische Heckform aus der Hälfte y > 0 (Liste von oben nach unten) -> Polygon in (u, z)."""
    full = half + [(-y, z) for y, z in reversed(half[1:-1])]
    return Polygon([(UR(y), z) for y, z in full]).buffer(0)


def _rear_window():
    return B.smooth_poly(list(_half_to_uz(RW_HALF).exterior.coords), 0.03)


def spline(path, n=8):
    """Catmull-Rom-Kurve durch die Punkte (N,3), n Teilstücke je Abschnitt."""
    P = np.asarray(path, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return np.array(out)


def mirror_front(g):
    """Spiegelung y -> -y für Teile an Front und Seiten (u -> 2*UF0 - u)."""
    return affinity.scale(g, xfact=-1, yfact=1, origin=(UF0, 0))


def mirror_rear(g):
    return affinity.scale(g, xfact=-1, yfact=1, origin=(UR0, 0))


def side_both(g_right):
    """Formen der rechten Seite (u = x) auf beide Seiten legen."""
    return unary_union([g_right, mirror_front(g_right)])


# ============================================================== Logos/Schrift
def _arc(o, cx, cy, r, a0, a1, n=14):
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        o.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return o


def _rr_pts(x0, y0, x1, y1, r, n=10):
    H = math.pi / 2
    o = []
    _arc(o, x1 - r, y0 + r, r, -H, 0, n)
    _arc(o, x1 - r, y1 - r, r, 0, H, n)
    _arc(o, x0 + r, y1 - r, r, H, 2 * H, n)
    _arc(o, x0 + r, y0 + r, r, 2 * H, 3 * H, n)
    return o


def iveco_letters():
    """IVECO-Schriftzug (Logo ab 2023) als Polygone, Höhe 1, Breite ~4.9."""
    H = math.pi / 2
    w = 0.2
    out = []
    x = 0.0
    gap = 0.17
    for ch in "IVECO":
        if ch == "I":
            p, adv = Polygon([(0, 0), (0.22, 0), (0.22, 1), (0, 1)]), 0.22
        elif ch == "V":
            p, adv = Polygon([(0, 1), (0.25, 1), (0.535, 0.24), (0.82, 1), (1.07, 1), (0.66, 0), (0.41, 0)]), 1.07
        elif ch == "E":
            o = [(0.93, 1), (0.3, 1)]
            _arc(o, 0.3, 0.7, 0.3, H, 2 * H)
            _arc(o, 0.3, 0.3, 0.3, 2 * H, 3 * H)
            o += [(0.93, 0), (0.93, w), (0.3, w)]
            _arc(o, 0.3, 0.3, 0.1, 3 * H, 2 * H, 6)
            o += [(w, 0.4), (0.84, 0.4), (0.84, 0.6), (w, 0.6)]
            _arc(o, 0.3, 0.7, 0.1, 2 * H, H, 6)
            o += [(0.93, 1 - w)]
            p, adv = Polygon(o).buffer(0), 0.93
        elif ch == "C":
            o = [(1, 1)]
            _arc(o, 0.3, 0.7, 0.3, H, 2 * H)
            _arc(o, 0.3, 0.3, 0.3, 2 * H, 3 * H)
            o += [(1, 0), (1, w)]
            _arc(o, 0.3, 0.3, 0.1, 3 * H, 2 * H, 6)
            _arc(o, 0.3, 0.7, 0.1, 2 * H, H, 6)
            o += [(1, 1 - w)]
            p, adv = Polygon(o).buffer(0), 1.0
        else:
            p = Polygon(_rr_pts(0, 0, 1, 1, 0.3), [list(reversed(_rr_pts(w, w, 1 - w, 1 - w, 0.1)))])
            adv = 1.0
        out.append(affinity.translate(p, x, 0))
        x += adv + gap
    x -= gap
    return unary_union(out), x


REAR_WINDOW = _rear_window()


def _yz(g):
    """Form am Heck in (y, z) (y > 0 = linke Fahrzeugseite) -> (u, z) der Haut."""
    return affinity.affine_transform(g, [-1, 0, 0, 1, UR0, 0])


def _ell_rect(x0, z0, x1, z1, radii, n=14):
    """Rechteck mit elliptischen Ecken; radii = (a, b) für unten links, unten rechts, oben rechts, oben links."""
    H = math.pi / 2
    spec = [(x0, z0, 1, 1, 2 * H), (x1, z0, -1, 1, 3 * H), (x1, z1, -1, -1, 0.0), (x0, z1, 1, -1, H)]
    pts = []
    for (cx, cz, sx, sz, a0), (a, b) in zip(spec, radii):
        ox, oz = cx + sx * a, cz + sz * b
        for i in range(n + 1):
            t = a0 + H * i / n
            pts.append((ox + a * math.cos(t), oz + b * math.sin(t)))
    return Polygon(pts).buffer(0)


# Rückleuchte rechts, Foto-Abgleich wm06 (du = u - U7: > 0 läuft in die Heckecke; z in m):
# breite Sichel, außen bis kurz vor die enge Ecke, innen fast senkrecht, unten zur Mitte gezogen
TL_OUT = [(0.045, 1.415), (0.111, 1.345), (0.133, 1.282), (0.134, 1.194), (0.123, 1.084), (0.109, 0.997),
          (0.079, 0.899), (0.046, 0.824), (0.008, 0.760), (-0.042, 0.712), (-0.096, 0.694)]
TL_IN = [(-0.227, 0.700), (-0.165, 0.734), (-0.102, 0.787), (-0.051, 0.851), (-0.005, 0.926), (0.020, 1.013),
         (0.034, 1.090), (0.044, 1.200), (0.045, 1.310), (0.042, 1.400)]
TAILLIGHT = B.smooth_poly([(K.U7 + a, z) for a, z in TL_OUT + TL_IN], 0.006)
TL_EDGE = LineString([(K.U7 + a, z) for a, z in TL_OUT[1:-1]])
# Motorklappe: oben 1.79, seitlich bis du 0.024, unten folgt die Fuge der Leuchten-Innenkante bis zum Stoßfänger
_FL = [(0.024, 1.79), (0.024, 1.40), (0.029, 1.30), (0.029, 1.20), (0.020, 1.09), (0.006, 1.013), (-0.019, 0.926),
       (-0.065, 0.851), (-0.115, 0.787), (-0.178, 0.734), (-0.24, 0.700)]
_flr = [(K.U7 + a, z) for a, z in _FL]
FLAP = B.smooth_poly(_flr + [(2 * UR0 - u, z) for u, z in reversed(_flr)], 0.012)
# Mulde für die CROSSWAY-Plakette über dem Stoßfänger (schräge Enden), U-förmige Kennzeichenmulde
BADGE_RECESS = _yz(B.smooth_poly([(0.67, 0.86), (-0.67, 0.86), (-0.755, 0.702), (0.755, 0.702)], 0.03))
PLATE_RECESS = _yz(_ell_rect(-0.212, 0.425, 0.212, 0.64, [(0.07, 0.07), (0.07, 0.07), (0.02, 0.02), (0.02, 0.02)]))
RECESS_D = 0.025
# Stoßfänger-Mittelteil zwischen den schrägen Fugen: wölbt sich vor (gerundete Kanten, Foto wm06)
BUMPER = _yz(Polygon([(0.812, 0.695), (-0.812, 0.695), (-0.90, 0.39), (0.90, 0.39)]))
BUMPER_H, BUMPER_R = 0.03, 0.05


def _louvres():
    """Lüftungsgitter (Foto wm06): je Heckseite zwei blattförmige Felder (oben innen und unten außen stark
    gerundet), rechts das Kühlergitter mit vorn gerundeten Rippenenden.
    Rückgabe: Liste (Öffnung in (u, z), z0, z1, Rippenzahl, u ab dem die Rippen rund enden oder None)."""
    out = []
    s = (0.015, 0.015)
    for (y0, y1, z0, z1, ti, bo, n) in ((0.60, 1.00, 1.455, 1.59, (0.06, 0.065), (0.10, 0.077), 2),
                                        (0.60, 1.005, 1.145, 1.41, (0.10, 0.09), (0.12, 0.115), 4)):
        g = _yz(_ell_rect(y0, z0, y1, z1, [s, bo, s, ti]))
        out += [(g, z0, z1, n, None), (mirror_rear(g), z0, z1, n, None)]
    x0, x1, z0, z1, n = -5.66, -4.71, 0.47, 1.28, 10
    r = (z1 - z0) / n / 2
    caps = [LineString([(x0 - 0.1, z0 + (2 * k + 1) * r), (x1 - r, z0 + (2 * k + 1) * r)]).buffer(r, quad_segs=12)
            for k in range(n)]
    g = unary_union(caps).buffer(1e-5).intersection(B.rrect(x0, z0, x1 + 0.1, z1, 0.02))
    out.append((g, z0, z1, n, x1 - r))
    return out


LOUVRES = _louvres()


def text_shape(text, font="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=200):
    """Text als Polygon (aus einem Pixelbild nachgezeichnet), Höhe 1 = Versalhöhe."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, size)
    bb = f.getbbox(text)
    W, H = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=255)
    a = np.array(im) > 127
    # Konturen über Rasterzellen -> Vereinigung von Kästchen (vereinfachen)
    rects = []
    for yy in range(a.shape[0]):
        row = a[yy]
        xx = 0
        while xx < len(row):
            if row[xx]:
                x0 = xx
                while xx < len(row) and row[xx]:
                    xx += 1
                rects.append(box(x0, -yy - 1, xx, -yy))
            else:
                xx += 1
    g = unary_union(rects).simplify(0.8)
    minx, miny, maxx, maxy = g.bounds
    s = 1.0 / (maxy - miny)
    g = affinity.translate(g, -minx, -miny)
    g = affinity.scale(g, s, s, origin=(0, 0))
    return g, (maxx - minx) * s


# ============================================================== Texturen
def display_image(text="CROSSWAY", w=192, h=24, line=None):
    """LED-Zielanzeige (Punktmatrix, bernsteinfarben)."""
    from PIL import Image, ImageDraw, ImageFont
    dots = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(dots)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    x = 4
    if line:
        d.text((x, 2), line, font=f, fill=255)
        x += int(d.textlength(line, font=f)) + 10
    tw = d.textlength(text, font=f)
    d.text((x + (w - x - tw) / 2, 2), text, font=f, fill=255)
    a = np.array(dots) > 100
    S = 8
    img = np.zeros((h * S, w * S, 3), np.uint8)
    yy, xx = np.mgrid[0:S, 0:S]
    disk = ((yy - S / 2 + 0.5) ** 2 + (xx - S / 2 + 0.5) ** 2) < (S * 0.38) ** 2
    on = np.array([255, 150, 20], np.uint8)
    off = np.array([22, 16, 10], np.uint8)
    for j in range(h):
        for i in range(w):
            c = on if a[j, i] else off
            img[j * S:(j + 1) * S, i * S:(i + 1) * S][disk] = c
    return img


def plate_image(text="CO-CW 125"):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1040, 220
    im = Image.new("RGB", (W, H), (240, 240, 236))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, W - 5, H - 5), 18, outline=(10, 10, 10), width=8)
    d.rectangle((12, 12, 100, H - 13), fill=(0, 51, 153))
    for k in range(12):
        a = 2 * math.pi * k / 12
        cx, cy = 56 + 26 * math.cos(a), 70 + 26 * math.sin(a)
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 204, 0))
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 50)
    d.text((38, 130), "D", font=fs, fill=(255, 255, 255))
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 165)
    tw = d.textlength(text, font=f)
    d.text((110 + (W - 110 - tw) / 2, 12), text, font=f, fill=(10, 10, 10))
    return np.array(im)


def plate_image2(l1="CO CW", l2="125"):
    """Zweizeiliges Kennzeichen 340 x 200 mm (hinten in der Kennzeichenmulde)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 680, 400
    im = Image.new("RGB", (W, H), (240, 240, 236))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, W - 5, H - 5), 18, outline=(10, 10, 10), width=8)
    d.rectangle((12, 12, 100, H - 13), fill=(0, 51, 153))
    for k in range(12):
        a = 2 * math.pi * k / 12
        cx, cy = 56 + 26 * math.cos(a), 150 + 26 * math.sin(a)
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 204, 0))
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 50)
    d.text((38, 230), "D", font=fs, fill=(255, 255, 255))
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 165)
    for t, y in ((l1, 14), (l2, 200)):
        tw = d.textlength(t, font=f)
        d.text((110 + (W - 110 - tw) / 2, y), t, font=f, fill=(10, 10, 10))
    return np.array(im)


def fabric_image(n=256, seed=5):
    """Sitzstoff (Moquette): dunkelblau mit kleinen farbigen Rechtecken, kachelbar."""
    from PIL import Image, ImageDraw
    rng = np.random.default_rng(seed)
    im = Image.new("RGB", (n, n), (20, 26, 52))
    d = ImageDraw.Draw(im)
    cols = [(0, 150, 170), (240, 140, 30), (150, 160, 175), (60, 90, 160)]
    for _ in range(140):
        x, y = rng.integers(0, n, 2)
        w, h = rng.integers(4, 14), rng.integers(3, 7)
        c = cols[rng.integers(0, len(cols))]
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                d.rectangle((x + dx, y + dy, x + dx + w, y + dy + h), fill=c)
    arr = np.array(im).astype(float)
    arr += rng.normal(0, 6, arr.shape)              # Webstruktur
    return np.clip(arr, 0, 255).astype(np.uint8)


def passenger_info_image(stop="Coburg Bahnhof"):
    """Innenanzeige: nächster Halt."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 900, 500
    im = Image.new("RGB", (W, H), (8, 30, 80))
    d = ImageDraw.Draw(im)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
    d.rectangle((0, 0, W, 90), fill=(255, 255, 255))
    d.text((30, 45), "Nächster Halt", font=fr, fill=(8, 30, 80), anchor="lm")
    d.text((W - 30, 45), "12:34", font=fr, fill=(8, 30, 80), anchor="rm")
    d.text((30, 200), stop, font=fb, fill=(255, 255, 255), anchor="lm")
    d.rectangle((30, 300, W - 30, 304), fill=(255, 190, 0))
    d.text((30, 380), "Bitte beim Aussteigen", font=fr, fill=(200, 215, 235), anchor="lm")
    d.text((30, 440), "auf den Spalt achten", font=fr, fill=(200, 215, 235), anchor="lm")
    return np.array(im)


def np_image(name, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[::-1].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


# ============================================================== Karosserie
class Bus:
    def __init__(self):
        self.M = B.materials()
        self.coll = bpy.data.collections.new("Crossway LE Line 12m")
        bpy.context.scene.collection.children.link(self.coll)
        self.root = bpy.data.objects.new("Crossway_LE_Line_12m", None)
        self.coll.objects.link(self.root)
        self.disp_img = np_image("Zielanzeige", display_image())
        self.M["anzeige"] = B.image_material("LED Zielanzeige", self.disp_img, rough=0.3, emit_strength=2.5)
        self.plate_img = np_image("Kennzeichen", plate_image())
        self.M["kennzeichen"] = B.image_material("Kennzeichen Schild", self.plate_img, rough=0.35)
        self.plate2_img = np_image("Kennzeichen hinten", plate_image2())
        self.M["kennzeichen2"] = B.image_material("Kennzeichen Schild hinten", self.plate2_img, rough=0.35)
        self.M["rippen"] = B._principled("Gitterrippen Grau", (0.30, 0.305, 0.315), rough=0.5, metal=0.25)
        self.M["tl_klar"] = B._principled("Rückleuchte Klarglas", (0.62, 0.55, 0.55), rough=0.3, metal=0.7)

    def obj(self, mb, name):
        return mb.build(name, self.coll, self.root)

    # ---------------------------------------------------------- Bereiche
    def holes(self):
        R = K.ARCH_R

        def arch(uc):
            return unary_union([Point(uc, K.WHEEL_Z).buffer(R, 48), box(uc - R, K.Z_BOT - 0.2, uc + R, K.WHEEL_Z)])
        hs = [arch(K.AX_F), arch(K.AX_R), arch(UL(K.AX_F)), arch(UL(K.AX_R))]
        hs.append(box(FRONT_DOOR[0], K.Z_BOT - 0.2, FRONT_DOOR[1], DOOR_TOP))
        hs.append(box(MID_DOOR[0], K.Z_BOT - 0.2, MID_DOOR[1], DOOR_TOP))
        hs += [HEADLIGHT, mirror_front(HEADLIGHT)]          # Scheinwerfer sitzen vertieft hinter Klarglas
        hs += [g for g, *_ in LOUVRES]                      # Lüftungsgitter: Öffnungen mit Rippen dahinter
        hs += [BADGE_RECESS, PLATE_RECESS, BUMPER]          # Mulden und Stoßfänger am Heck
        return unary_union(hs)

    def domain(self):
        d = box(K.U_START, K.Z_BOT, K.U_END, K.Z_TOP)
        # Heck: Unterkante steigt hinter der Hinterachse an (Böschungswinkel)
        x0 = K.AX_R - K.ARCH_R - 0.1
        cut_r = Polygon([(x0, K.Z_BOT - 0.01), (K.U_START, K.Z_BOT - 0.01), (K.U_START, 0.40)])
        cut = unary_union([cut_r, mirror_front(cut_r), box(K.U5, K.Z_BOT - 0.01, K.U_END, 0.40)])
        return d.difference(cut).difference(self.holes())

    def regions(self):
        """Liste (Form, Material) in absteigender Priorität."""
        R = []
        # ---- Front: Scheibe, Anzeige, schwarze Maske
        ws = B.rrect(K.XF_C + 0.07, WS_BOT, K.U4 - 0.07, WS_TOP, 0.05)
        disp = B.rrect(UF(-0.80), DISPLAY[0], UF(0.80), DISPLAY[1], 0.01)
        R.append((disp, "anzeige"))
        # schwarzer Siebdruckrand bis 1.30 (Außenfotos: Glanzkante bei 1.30, darunter schwarz bis zur Zierleiste)
        R.append((ws.difference(B.rrect(K.XF_C + 0.07, FRIT_TOP, K.U4 - 0.07, WS_TOP, 0.05)), "glas_rand"))
        R.append((ws, "glas_front"))
        # Fahrerfenster links + Seitenscheiben
        side_glass = []
        for x0, x1, vent in RIGHT_WINDOWS:
            side_glass.append(B.rrect(x0, WIN_BOT, x1, WIN_TOP, 0.035))
        for x0, x1, vent in LEFT_WINDOWS:
            side_glass.append(B.rrect(UL(x1), WIN_BOT, UL(x0), WIN_TOP, 0.035))
        drv = B.smooth_poly([(UL(DRIVER_WIN[1]), 1.19), (UL(DRIVER_WIN[0]), 1.19),
                             (UL(DRIVER_WIN[0]), 2.58), (UL(DRIVER_WIN[1] + 0.03), 2.58)], 0.035)
        glass = unary_union(side_glass)
        # Lüftungsklappen (Line): Rahmenstrich im oberen Fensterteil
        vents = []
        for x0, x1, vent in RIGHT_WINDOWS:
            if vent:
                vents.append(box(x0, 2.195, x1, 2.215))
                vents.append(box((x0 + x1) / 2 - 0.01, 2.2, (x0 + x1) / 2 + 0.01, WIN_TOP))
        for x0, x1, vent in LEFT_WINDOWS:
            if vent:
                vents.append(box(UL(x1), 2.195, UL(x0), 2.215))
                vents.append(box(UL((x0 + x1) / 2) - 0.01, 2.2, UL((x0 + x1) / 2) + 0.01, WIN_TOP))
        vents = unary_union(vents)
        R.append((glass.difference(vents), "glas"))
        R.append((drv, "glas_fahrer"))                 # Fahrerfenster heller getönt (Sicht von innen)
        # Heckscheibe
        rw = REAR_WINDOW
        R.append((rw, "glas"))
        # Schwarze Bereiche: Fensterband beidseitig, Frontmaske, Rahmen Heckscheibe
        band_r = B.rrect(-5.665, BELT, K.XF_C + 0.02, BAND_TOP, 0.05)
        band = side_both(band_r)
        us = np.linspace(K.XF_C - 0.06, K.U4 + 0.06, 120)
        front_blk = Polygon(list(zip(us, mask_edge(us))) + [(K.U4 + 0.06, 2.965), (K.XF_C - 0.06, 2.965)])
        # rechts zwischen Tür und Ecke, links Fahrerfensterbereich bis Fensterband
        r_front = box(FRONT_DOOR[1] - 0.02, BLK_SIDE, K.XF_C + 0.01, BAND_TOP)
        l_front = Polygon([(UL(K.XF_C), BLK_SIDE), (UL(4.38), BLK_SIDE), (UL(4.30), BELT), (UL(4.30), BAND_TOP), (UL(K.XF_C), BAND_TOP)])
        rear_frame = rw.buffer(0.014, join_style=1)
        black = unary_union([band, front_blk, r_front, l_front, rear_frame])
        R.append((black, "schwarz"))
        # ---- Front unten: Scheinwerfer, Grill
        gu = np.linspace(UF(-0.672), UF(0.672), 41)
        g_top = 0.650 + 0.006 * ((gu - UF0) / 0.672) ** 2
        grille = Polygon([(UF(-0.672), 0.545), (UF(0.672), 0.545)] + list(zip(gu[::-1], g_top[::-1])))
        R.append((grille, "gitter"))
        # Fugen der Eckteile (vom Fensterband bis zum Scheinwerfer, unter dem Scheinwerfer bis unten)
        fug = []
        for a, b in (((5.955, float(mask_edge(5.955)) - 0.004), (5.968, 0.718)), ((5.83, 0.585), (5.80, 0.30)),
                     ((UF(-0.648), 0.452), (UF(-0.668), 0.30))):
            l = LineString([a, b]).buffer(0.0035)
            fug += [l, mirror_front(l)]
        R.append((unary_union(fug), "gitter"))
        # ---- Heck: Rückleuchten, Fugen von Motorklappe und Stoßfänger (Foto wm06)
        tl_r = TAILLIGHT
        R.append((unary_union([tl_r, mirror_rear(tl_r)]), "rot_glas"))
        gap = [FLAP.difference(FLAP.buffer(-0.007))]
        # Stoßfänger: Oberkante 0.695, schräge Fugen zu den Eckteilen unter den Leuchten
        gap.append(LineString([(UR(0.83), 0.695), (UR(-0.83), 0.695)]).buffer(0.0035))
        for sgn in (1, -1):
            gap.append(LineString([(UR(sgn * 0.812), 0.695), (UR(sgn * 0.90), 0.39)]).buffer(0.0035))
        # Charakterlinie der Heckpfosten: von der oberen Scheibenecke schräg nach außen bis über die Motorklappe
        crease = [(0.035, 2.75), (0.044, 2.678), (0.050, 2.588), (0.062, 2.498), (0.075, 2.236), (0.091, 1.883),
                  (0.097, 1.816), (0.103, 1.760), (0.116, 1.714), (0.125, 1.700)]
        cl = LineString([(K.U7 + a, z) for a, z in crease]).buffer(0.0025)
        gap += [cl, mirror_rear(cl)]
        # Unterkante der Dachkappe über der Scheibe: Schattenfuge im Bogen (2.957 Mitte, 2.92 außen)
        ys = np.linspace(-1.10, 1.10, 45)
        gap.append(LineString([(UR(y), 2.957 - 0.035 * y * y) for y in ys]).buffer(0.004))
        R.append((unary_union(gap), "gitter"))
        # seitliche Klappenfugen (Batterie/Gepäck; rechts hinten Motorraumklappe vom Fensterband bis unten, Foto wm06)
        gaps = []
        for (x0, x1, z0, z1, sides) in ((1.15, 2.35, 0.40, 1.30, "rl"), (-4.65, -3.55, 0.25, 1.44, "r"),
                                        (-5.70, -4.90, 0.50, 1.32, "l")):
            g = B.rrect(x0, z0, x1, z1, 0.03)
            if "r" in sides:
                gaps.append(g.difference(g.buffer(-0.006)))
            if "l" in sides:
                gm = mirror_front(g)
                gaps.append(gm.difference(gm.buffer(-0.006)))
        R.append((unary_union(gaps), "gitter"))
        return R

    def build_shell(self):
        mb = B.MeshBuilder()
        rest = self.domain()
        for g, m in self.regions():
            piece = g.intersection(rest)
            if piece.is_empty:
                continue
            B.skin_piece(mb, piece, self.M[m], uvmap=self.uv_for(m))
            rest = rest.difference(piece)
        B.skin_piece(mb, rest, self.M["lack"])
        self.roof_cap(mb)
        self.bottom(mb)
        return self.obj(mb, "Karosserie")

    def uv_for(self, m):
        if m != "anzeige":
            return None
        u0, u1 = UF(-0.80), UF(0.80)
        return lambda uv: np.stack([(uv[:, 0] - u0) / (u1 - u0), (uv[:, 1] - DISPLAY[0]) / (DISPLAY[1] - DISPLAY[0])], 1)

    def roof_cap(self, mb):
        u = K.grid_lines_u()
        ring = K.surface(u, np.full_like(u, K.Z_TOP))[:-1]
        poly2 = Polygon(ring[:, :2]).buffer(0)
        if poly2.geom_type != "Polygon":
            poly2 = max(poly2.geoms, key=lambda p: p.area)
        # leichtes Dachgewölbe: Raster für Höhenverlauf
        cells = []
        xs = np.linspace(-6.0, 6.0, 49)
        ys = np.linspace(-1.2, 1.2, 13)
        g = poly2
        uv, tris = B.tessellate(g, xs, ys)
        z = K.Z_TOP + 0.018 * np.clip(1 - (uv[:, 1] / 1.05) ** 2, 0, 1) * np.clip((np.abs(uv[:, 1]) < 1.0), 0, 1)
        # Rand exakt auf Z_TOP (Anschluss an die Haut)
        edge = np.array([g.exterior.distance(Point(p)) < 1e-4 for p in uv])
        z[edge] = K.Z_TOP
        pts = np.column_stack([uv, z])
        nrm = np.tile([0, 0, 1.0], (len(pts), 1))
        mb.add(pts, tris.tolist(), self.M["lack"], normals=nrm, flip_to=nrm)

    def bottom(self, mb):
        u = np.linspace(K.U_START, K.U_END, 400)
        z0 = K.Z_BOT
        x0 = K.AX_R - K.ARCH_R - 0.1                 # ab hier steigt die Schürze nach hinten an (wie domain)
        rise = lambda x: 0.10 * np.clip((x0 - x) / (x0 - K.U_START), 0.0, 1.0)
        r30 = Polygon(K.surface(u, np.full_like(u, z0))[:-1, :2]).buffer(-0.01)
        r40 = Polygon(K.surface(u, np.full_like(u, z0 + 0.10))[:-1, :2]).buffer(-0.01)
        g = unary_union([r30.intersection(box(x0, -2, 7, 2)), r40.intersection(box(-7, -2, x0, 2))]).buffer(0)
        uv, tris = B.tessellate(g, np.linspace(-6.1, 6.1, 49), np.linspace(-1.3, 1.3, 5))
        pts = np.column_stack([uv, z0 + 0.01 + rise(uv[:, 0])])
        dn = np.tile([0, 0, -1.0], (len(pts), 1))
        mb.add(pts, tris.tolist(), self.M["dunkel"], normals=dn, flip_to=dn)

    # ---------------------------------------------------------- Anbauteile
    def details(self):
        M = self.M
        mb = B.MeshBuilder()
        # IVECO vorn (Chrom, erhaben)
        # vorn: 0.135 m hoch, 0.76 m breit (Foto-Abgleich), dunkles Titangrau mit glänzender Kante
        letters, wl = iveco_letters()
        h = 0.135
        g = affinity.scale(affinity.translate(letters, -wl / 2, -0.5), 0.76 / wl, h, origin=(0, 0))
        B.emboss(mb, affinity.translate(g, UF0, 0.772), 0.008, M["logo_titan"], cell=0.02)
        # IVECO hinten
        # Rahmen um Heckscheibe und Logofeld (steht 8 mm vor, wirft unten Schatten): seitlich 3 cm neben der
        # Scheibe, unten bis 2.005; darauf IVECO verchromt, 0.578 x 0.08 m, Mitte 2.06 (Heckfoto)
        rw = REAR_WINDOW
        low = _half_to_uz([(0.955, 2.21), (0.84, 2.005), (0.0, 2.005)])
        bez = unary_union([rw.buffer(0.03), low])
        bez = B.smooth_poly(list(bez.exterior.coords), 0.04)
        frame = bez.difference(rw.buffer(0.014)).intersection(box(K.U_START, 0.0, K.U_END, 2.80))
        B.emboss(mb, frame, 0.008, M["lack"], cell=0.03)
        g2 = affinity.scale(affinity.translate(letters, -wl / 2, -0.5), 0.578 / wl, 0.08, origin=(0, 0))
        B.emboss(mb, affinity.translate(g2, UR0, 2.06), 0.006, M["chrom"], cell=0.02, base=0.008)
        # kleiner Sensor mittig unter der Dachkappe
        B.emboss(mb, Point(UR0, 2.935).buffer(0.008, 16), 0.004, M["schwarz"])
        # Schloss der Motorklappe
        B.emboss(mb, Point(UR(-0.447), 1.304).buffer(0.022, 24), 0.006, M["chrom"])
        B.emboss(mb, Point(UR(-0.447), 1.304).buffer(0.010, 16), 0.009, M["schwarz"])
        # Mulden am Heck (Laibung und Boden in Wagenfarbe); CROSSWAY-Plakette in der oberen Mulde
        for g in (BADGE_RECESS, PLATE_RECESS):
            B.recess(mb, g, RECESS_D, M["lack"], floor_mat=M["lack"], step=0.008)
        badge = B.rrect(UR(0.26), 0.725, UR(-0.26), 0.848, 0.008)
        B.emboss(mb, badge, 0.004, M["alu"], base=-RECESS_D)
        bt, btw = text_shape("C R O S S W A Y", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        bh = 0.024
        bt = affinity.scale(affinity.translate(bt, -btw / 2, 0), 0.42 / btw, bh, origin=(0, 0))
        B.emboss(mb, affinity.translate(bt, UR0, 0.7745), 0.0055, M["schwarz"], cell=0.01, base=-RECESS_D)
        # Rückfahrkamera rechts in der Mulde, Parksensoren im Stoßfänger und in den Eckteilen
        B.emboss(mb, Point(UR(-0.584), 0.80).buffer(0.015, 24), 0.008, M["schwarz"], base=-RECESS_D)
        self.bumper(mb)
        for y in (0.42, -0.42):
            B.emboss(mb, Point(UR(y), 0.555).buffer(0.011, 20), 0.002, M["kunststoff"], base=BUMPER_H)
        for y in (0.985, -0.985):
            B.emboss(mb, Point(UR(y), 0.555).buffer(0.011, 20), 0.002, M["kunststoff"])
        # Grill: durchgehendes schwarzes Band, Unterkante als glänzende Lippe leicht vorstehend
        B.emboss(mb, box(UF(-0.655), 0.546, UF(0.655), 0.556), 0.010, M["schwarz"])
        # Zierleiste in der schwarzen Maske (an der Profilkante über dem Logo), zu den Ecken leicht ansteigend
        us = np.linspace(5.78, 2 * UF0 - 5.78, 90)
        zl = 1.144 + 0.02 * ((us - UF0) / (UF0 - 5.78)) ** 2
        strip = Polygon(list(zip(us, zl)) + list(zip(us[::-1], zl[::-1] + 0.026)))
        B.emboss(mb, strip, 0.005, M["alu"], cell=0.03)
        # mittlere Abdeckklappe (Abschleppöse) unter der Leiste
        flap = B.rrect(UF(-0.245), 1.026, UF(0.24), 1.142, 0.012)
        B.emboss(mb, flap, 0.004, M["schwarz"])
        # Kennzeichen vorn / hinten
        plate_w, plate_h = 0.52, 0.11
        pz = 0.405
        pf = box(UF(-plate_w / 2), pz, UF(plate_w / 2), pz + plate_h)
        # hinten zweizeilig (340 x 200 mm) in der Kennzeichenmulde
        pr_w, pr_h, pr_z = 0.34, 0.20, 0.435
        pr = box(UR(pr_w / 2), pr_z, UR(-pr_w / 2), pr_z + pr_h)
        uvf = lambda uv: np.stack([(uv[:, 0] - UF(-plate_w / 2)) / plate_w, (uv[:, 1] - pz) / plate_h], 1)
        uvr = lambda uv: np.stack([(uv[:, 0] - UR(pr_w / 2)) / pr_w, (uv[:, 1] - pr_z) / pr_h], 1)
        B.skin_piece(mb, pf, M["kennzeichen"], off=0.006, uvmap=uvf)
        B.skin_piece(mb, pr, M["kennzeichen2"], off=-RECESS_D + 0.004, uvmap=uvr)
        # Seitenmarkierungsleuchten (orange)
        for x in (4.08, 2.55, 0.62, -1.70, -4.05):
            g = B.rrect(x - 0.035, 0.425, x + 0.035, 0.462, 0.012)
            B.emboss(mb, side_both(g) if x > MID_DOOR[1] or x < MID_DOOR[0] else mirror_front(g), 0.006, M["orange"])
        # hinterste Seitenleuchte und runder roter Rückstrahler sitzen in der Heckecke (Foto wm06)
        uc = K.U_END - 0.18
        g = B.rrect(uc - 0.035, 0.617, uc + 0.035, 0.654, 0.012)
        B.emboss(mb, unary_union([g, mirror_rear(g)]), 0.006, M["orange"])
        g = Point(K.U_END - 0.133, 0.898).buffer(0.018, 20)
        B.emboss(mb, unary_union([g, mirror_rear(g)]), 0.005, M["rot_glas"])
        # Rückleuchten-Lichtband + obere Begrenzungsleuchten hinten
        for sgn in (1, -1):
            def SR(g):
                return g if sgn > 0 else mirror_rear(g)
            # Rückleuchte: außen entlang der Ecke ein heller Reflektorstreifen, daneben ein rotes Lichtband,
            # unten innen und oben rote Leuchtfelder (Foto wm06)
            inner = TAILLIGHT.buffer(-0.008)
            zone = TL_EDGE.buffer(0.055, cap_style=2)
            B.emboss(mb, SR(inner.intersection(zone)), 0.003, M["tl_klar"])
            cut = zone.exterior.intersection(TAILLIGHT.buffer(-0.014))
            parts = list(getattr(cut, "geoms", [cut]))
            led = max(parts, key=lambda p: p.length)
            B.emboss(mb, SR(led.buffer(0.005)), 0.004, M["rot"])
            low = inner.intersection(box(K.U7 - 0.3, 0.0, K.U7 + 0.3, 0.755)).difference(zone.buffer(0.01))
            top = inner.intersection(box(K.U7 - 0.3, 1.33, K.U7 + 0.3, 1.5)).difference(zone.buffer(0.01))
            B.emboss(mb, SR(unary_union([low, top])), 0.002, M["rot"])
            # dritte Bremsleuchten in den oberen Scheibenecken (Heckfoto): halbe Ellipse 0.27 x 0.075 m auf der
            # Scheibenoberkante, rotes Glas, weißes LED-Feld oben in der Mitte, heller Rand unten
            t = np.linspace(0, np.pi, 40)
            arch = [(0.935 + 0.135 * math.cos(a), 2.858 + 0.075 * math.sin(a)) for a in t]
            lens = _yz(Polygon(arch).buffer(0))
            B.emboss(mb, SR(lens), 0.010, M["rot_glas"])
            leds = _yz(Point(0.928, 2.905).buffer(1.0, 24))
            leds = affinity.scale(leds, 0.042, 0.022, origin=(UR(0.928), 2.905))
            B.emboss(mb, SR(leds), 0.012, M["tl_klar"])
            B.emboss(mb, SR(_yz(box(0.80, 2.850, 1.07, 2.861))), 0.011, M["alu"])
            ft = B.rrect(K.XF_C + 0.30, 2.93, K.XF_C + 0.40, 2.955, 0.01)
            B.emboss(mb, ft if sgn > 0 else mirror_front(ft), 0.005, M["led_aus"])
        # Gummidichtungen um die Türöffnungen
        for (x0, x1) in (FRONT_DOOR, MID_DOOR):
            o = box(x0 - 0.012, K.Z_BOT, x1 + 0.012, DOOR_TOP + 0.012)
            ring = o.difference(box(x0, K.Z_BOT - 0.1, x1, DOOR_TOP))
            B.emboss(mb, ring, 0.006, M["gitter"])
        # CROSSWAY-Schriftzug an den Seiten (oben im Fensterband)
        cw, cww = text_shape("CROSSWAY", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        hh = 0.032
        gcw = affinity.scale(cw, hh * 1.15, hh, origin=(0, 0))
        gcw = affinity.translate(gcw, 3.55, 2.735)
        B.emboss(mb, gcw, 0.002, M["alu"], cell=0.03)
        gl = affinity.translate(gcw, UL(3.55 + cww * hh * 1.15) - 3.55, 0)
        B.emboss(mb, gl, 0.002, M["alu"], cell=0.03)
        return self.obj(mb, "Anbauteile")

    def bumper(self, mb):
        """Stoßfänger-Mittelteil als eigene Fläche: um BUMPER_H vor der Haut, Kanten mit Viertelkreis-Profil
        (Breite BUMPER_R) zur Fuge, zur Unterkante und als Lippe in die Kennzeichenmulde."""
        g = BUMPER.intersection(box(K.U_START, 0.40, K.U_END, 1.0)).difference(PLATE_RECESS)
        edge = g.boundary
        H, Rr = BUMPER_H, BUMPER_R

        def off(u, z):
            d = shapely.distance(shapely.points(u, z), edge)
            t = np.clip(d / Rr, 0, 1)
            return H * np.sqrt(1 - (1 - t) ** 2)
        u0, z0, u1, z1 = g.bounds
        fine = []
        for y in (0.90, -0.90, 0.212, -0.212):            # Fugenenden und Kennzeichenmulde fein teilen
            fine.append(np.arange(UR(y) - 0.12, UR(y) + 0.12, 0.007))
        ul = np.union1d(np.arange(u0, u1 + 0.03, 0.03), np.concatenate(fine))
        zl = np.arange(z0, z1 + 0.006, 0.006)
        uv, tris = B.tessellate(g, ul, zl)
        u, z = uv[:, 0], uv[:, 1]
        P = K.place(u, z, off(u, z))
        e = 2e-4
        Pu = K.place(u + e, z, off(u + e, z)) - K.place(u - e, z, off(u - e, z))
        Pz = K.place(u, z + e, off(u, z + e)) - K.place(u, z - e, off(u, z - e))
        N = np.cross(Pu, Pz)
        sn = K.normal(u, z)
        N *= np.sign(np.sum(N * sn, 1))[:, None]
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        mb.add(P, tris.tolist(), self.M["lack"], normals=N, flip_to=sn)

    def louvres(self):
        """Lüftungsgitter: Öffnung in der Haut mit Laibung in Wagenfarbe, darin waagrechte gewölbte Rippen
        (Halbrundprofil, Scheitel knapp unter der Haut, dunkle Fugen dazwischen); Foto wm06."""
        M = self.M
        mb = B.MeshBuilder()
        D = 0.03                                   # Tiefe bis zum Rippengrund
        for g, z0, z1, n, u_end in LOUVRES:
            r = (z1 - z0) / n / 2
            zc = z0 + (2 * np.arange(n) + 1) * r

            def off(u, z):
                d = np.abs(z[:, None] - zc[None, :])
                if u_end is not None:                # vorn: Rippen enden halbrund
                    d = np.hypot(d, np.maximum(0.0, u[:, None] - u_end))
                d = d.min(1)
                return -D + (D - 0.004) * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
            zl = (zc[:, None] + r * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 11))[None, :]).ravel()
            u0, _, u1, _ = g.bounds
            ul = np.arange(u0, u1 + 0.02, 0.02)
            if u_end is not None:
                ul = np.union1d(ul, u_end + r * np.sin(np.linspace(0, np.pi / 2, 9)))
            uv, tris = B.tessellate(g, ul, np.unique(np.round(zl, 6)))
            u, z = uv[:, 0], uv[:, 1]
            P = K.place(u, z, off(u, z))
            e = 2e-4
            Pu = K.place(u + e, z, off(u + e, z)) - K.place(u - e, z, off(u - e, z))
            Pz = K.place(u, z + e, off(u, z + e)) - K.place(u, z - e, off(u, z - e))
            N = np.cross(Pu, Pz)
            sn = K.normal(u, z)
            N *= np.sign(np.sum(N * sn, 1))[:, None]
            N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
            mb.add(P, tris.tolist(), M["rippen"], normals=N, flip_to=sn)
            B.recess(mb, g, D + 0.002, M["lack"], step=0.006)
        return self.obj(mb, "Lueftungsgitter")

    def arch_liners(self):
        mb = B.MeshBuilder()
        M = self.M
        R = K.ARCH_R
        for xc in (K.AX_F, K.AX_R):
            for side in (-1, 1):
                a = np.linspace(0, math.pi, 40)
                xs = xc + R * np.cos(a)
                zs = K.WHEEL_Z + R * np.sin(a)
                pts_out, pts_in = [], []
                y_out = side * (K.HW - 0.004)
                y_in = side * 0.62
                for x, z in zip(xs, zs):
                    pts_out.append((x, y_out, z))
                    pts_in.append((x, y_in, z))
                P = np.array(pts_out + pts_in)
                n = len(xs)
                F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
                want = np.array([[xc - p[0], 0, K.WHEEL_Z - p[2]] for p in P])
                mb.add(P, F, M["dunkel"], flip_to=want)
                # senkrechte Stirnwände unter der Radmitte bis zur Schürze
                for x in (xc - R, xc + R):
                    Q = np.array([(x, y_out, K.Z_BOT), (x, y_out, K.WHEEL_Z), (x, y_in, K.WHEEL_Z), (x, y_in, K.Z_BOT)])
                    d = np.sign(xc - x)
                    mb.add(Q, [(0, 1, 2, 3)], M["dunkel"], flip_to=np.tile([d, 0, 0], (4, 1)))
                # innere Abdeckung
                ring = [(x, z) for x, z in zip(xs, zs)] + [(xc - R, K.Z_BOT), (xc + R, K.Z_BOT)]
                g = Polygon([(xc + R, K.Z_BOT)] + [(x, z) for x, z in zip(xs, zs)] + [(xc - R, K.Z_BOT)])
                uv, tris = B.tessellate(g, np.linspace(xc - R, xc + R, 9), np.linspace(K.Z_BOT, K.WHEEL_Z + R, 7))
                Pp = np.column_stack([uv[:, 0], np.full(len(uv), y_in), uv[:, 1]])
                mb.add(Pp, tris.tolist(), M["dunkel"], flip_to=np.tile([0, -side, 0], (len(Pp), 1)))
        return self.obj(mb, "Radkaesten")

    # ---------------------------------------------------------- Räder
    def wheels(self):
        """Reifen 295/80 R22.5 mit Profilrillen, polierte Alufelge 22.5 x 9.00 mit zehn Lüftungslöchern,
        vorn verchromte Nabenabdeckung mit Mutterkappen und IVECO-Mitte, hinten tiefe Zwillingsfelge."""
        M = self.M
        tire = [(0.290, -0.112), (0.296, -0.126), (0.320, -0.140), (0.36, -0.147), (0.42, -0.148), (0.465, -0.144),
                (0.495, -0.137), (0.512, -0.127), (0.520, -0.113), (0.522, -0.100)]
        for g in (-0.075, -0.025, 0.025, 0.075):        # vier Umfangsrillen
            tire += [(0.522, g - 0.009), (0.509, g - 0.007), (0.509, g + 0.007), (0.522, g + 0.009)]
        tire += [(r, -y) for r, y in reversed(tire[:10])]
        lip = [(0.287, 0.108), (0.297, 0.116), (0.301, 0.126), (0.296, 0.132), (0.285, 0.129), (0.272, 0.114)]
        rim_f = lip + [(0.264, 0.098), (0.258, 0.086), (0.252, 0.080)]
        rim_r = lip + [(0.266, 0.090), (0.261, 0.04), (0.258, -0.02), (0.255, -0.070), (0.252, -0.082)]
        rim_in = [(0.287, -0.108), (0.297, -0.116), (0.290, -0.104), (0.272, -0.07), (0.262, 0.0), (0.262, 0.05)]
        hub_f = [(0.212, 0.070), (0.211, 0.086), (0.205, 0.096), (0.190, 0.101), (0.150, 0.103), (0.140, 0.108),
                 (0.128, 0.122), (0.116, 0.130), (0.104, 0.132)]
        hub_r = [(0.212, -0.090), (0.208, -0.076), (0.190, -0.070), (0.152, -0.068), (0.142, -0.062), (0.136, 0.04),
                 (0.132, 0.078), (0.120, 0.090), (0.090, 0.095), (0.0, 0.097)]
        centre = [(0.104, 0.1315), (0.07, 0.1355), (0.0, 0.137)]
        nut = [(0.0, 0.034), (0.008, 0.033), (0.014, 0.027), (0.016, 0.016), (0.016, 0.0)]
        letters, wl = iveco_letters()

        def rev(prof, sgn):
            pr = [(r, y * sgn) for r, y in prof]
            return pr[::-1] if sgn < 0 else pr           # Außenseite bleibt rechts der Laufrichtung

        def turn(mb, prof, mat, sgn, segs, off=None):
            pr = rev(prof, sgn)
            P, F = B.lathe(pr, segs)
            N = B.lathe_normals(pr, segs)
            if off is not None:
                P = P + off
            mb.add(P, F, mat, normals=N, flip_to=N)

        def disc(mb, sgn, y_face, holes=True):
            """Felgenschüssel als ebener Ring mit Handlöchern (Durchblick auf die Bremstrommel)."""
            g = Point(0, 0).buffer(0.256, 96).difference(Point(0, 0).buffer(0.10, 48))
            if holes:
                for k in range(10):
                    a = 2 * math.pi * (k + 0.5) / 10
                    g = g.difference(Point(0.207 * math.cos(a), 0.207 * math.sin(a)).buffer(0.034, 28))
            B.extrude_2d(mb, M["alu_felge"], g, 0.014,
                         lambda xy, h: np.column_stack([xy[:, 0], np.full(len(xy), sgn * (y_face - h)), xy[:, 1]]))

        def nut_caps(mb, sgn, y0, r=0.1675):
            for k in range(10):
                a = 2 * math.pi * k / 10
                turn(mb, nut, M["chrom"], sgn, 12, off=np.array([r * math.cos(a), sgn * y0, r * math.sin(a)]))

        def wheel_mesh(mb, sgn, kind):
            turn(mb, tire, M["gummi"], 1, 72)
            turn(mb, rim_in, M["alu_felge"], -sgn, 48)
            if kind == "vorn":
                turn(mb, rim_f, M["alu_felge"], sgn, 72)
                disc(mb, sgn, 0.080)
                turn(mb, hub_f, M["chrom"], sgn, 64)
                turn(mb, centre, M["nabe"], sgn, 40)
                nut_caps(mb, sgn, 0.101)
                gl = affinity.scale(affinity.translate(letters, -wl / 2, -0.5), 0.03, 0.03, origin=(0, 0))
                B.extrude_2d(mb, M["chrom"], gl, 0.0015,
                             lambda xy, h: np.column_stack([-sgn * xy[:, 0], np.full(len(xy), sgn * (0.1365 + h)), xy[:, 1]]))
            elif kind == "hinten":
                turn(mb, rim_r, M["alu_felge"], sgn, 72)
                disc(mb, sgn, -0.082)
                turn(mb, hub_r, M["chrom"], sgn, 64)
                nut_caps(mb, sgn, -0.070)
            else:                                        # innerer Zwillingsreifen (Felge nach innen gewandt)
                turn(mb, rim_r, M["alu_felge"], sgn, 48)
                disc(mb, sgn, -0.082, holes=False)

        objs = []
        y_tire = K.HW - 0.020 - 0.148
        specs = [("Rad_VL", K.AX_F, y_tire, 1), ("Rad_VR", K.AX_F, -y_tire, -1),
                 ("Rad_HL_aussen", K.AX_R, y_tire, 1), ("Rad_HR_aussen", K.AX_R, -y_tire, -1),
                 ("Rad_HL_innen", K.AX_R, y_tire - 0.322, 1), ("Rad_HR_innen", K.AX_R, -(y_tire - 0.322), -1)]
        for name, x, y, s in specs:
            mb = B.MeshBuilder()
            inner = "innen" in name
            rear = "H" in name.split("_")[1]
            wheel_mesh(mb, -s if inner else s, "innen" if inner else ("hinten" if rear else "vorn"))
            ob = mb.build(name, self.coll, self.root)
            ob.location = (x, y, K.WHEEL_Z)
            objs.append(ob)
        # Bremstrommeln/Achsen (dunkel) sichtbar durch die Felge
        mb = B.MeshBuilder()
        for x in (K.AX_F, K.AX_R):
            for s in (-1, 1):
                P, F = B.lathe([(0.0, 0.0), (0.21, 0.0), (0.21, 0.18), (0.0, 0.18)], 32)
                P = P * np.array([1, s, 1]) + np.array([x, s * (y_tire - 0.26), K.WHEEL_Z])
                mb.add(P, F, M["bremse"], flip_to=P - np.array([x, s * (y_tire - 0.17), K.WHEEL_Z]))
        self.obj(mb, "Bremsen")
        return objs

    # ---------------------------------------------------------- Türen
    def doors(self):
        M = self.M
        objs = []

        def leaf(name, x_hinge, x_free, z0, z1):
            """Türflügel: Glas in schwarzem Rahmen mit Querholm; Ursprung im Drehpunkt."""
            mb = B.MeshBuilder()
            w = abs(x_free - x_hinge)
            s = 1 if x_free > x_hinge else -1
            fr = 0.045
            outer = box(0, z0, w, z1)
            panes = [box(fr, z0 + 0.06, w - fr, 1.02), box(fr, 1.07, w - fr, z1 - fr)]
            frame = outer.difference(unary_union(panes))
            y_out = -(K.HW - 0.003)

            def to3d(xy, h):
                x = xy[:, 0] * s
                return np.column_stack([x, np.full(len(xy), y_out + h), xy[:, 1]])
            B.extrude_2d(mb, M["schwarz"], frame, 0.035, to3d)
            for p in panes:
                B.extrude_2d(mb, M["glas_tuer"], p, 0.008, lambda xy, h: to3d(xy, h + 0.012))
            # Gummi an der Schließkante
            seal = box(w - 0.012, z0, w + 0.008, z1)
            B.extrude_2d(mb, M["gummi"], seal, 0.03, to3d)
            # Haltegriff innen
            B.tube(mb, M["chrom"], [(s * (w - 0.10), y_out + 0.07, 1.0), (s * (w - 0.10), y_out + 0.07, 1.8)], 0.016, 10)
            # Außenschwenktür: Drehsäule innen an der Scharnierseite, oben und unten mit Schwenkarm am Flügel.
            # Der Flügel dreht um die Säule nach außen und steht offen quer zur Seitenwand (Achse 5 cm in der
            # Öffnung, 6 cm hinter der Außenhaut; die Welt dreht ihn um genau diese Achse).
            ax, ay = s * 0.05, y_out + 0.06
            B.tube(mb, M["alu"], [(ax, ay, z0 + 0.02), (ax, ay, z1 - 0.02)], 0.024, 14)
            for zz in (z0 + 0.16, z1 - 0.16):
                B.add_rounded_box(mb, M["schwarz"], (0.16, 0.05, 0.05), 0.012, (s * 0.10, y_out + 0.04, zz), seg=2)
            ob = mb.build(name, self.coll, self.root)
            ob.location = (x_hinge, 0, 0)
            objs.append(ob)

        z0, z1 = K.Z_BOT + 0.03, DOOR_TOP - 0.01
        xm = (FRONT_DOOR[0] + FRONT_DOOR[1]) / 2
        leaf("Tuer1_vorn", FRONT_DOOR[1], xm + 0.004, z0, z1)
        leaf("Tuer1_hinten", FRONT_DOOR[0], xm - 0.004, z0, z1)
        xm2 = (MID_DOOR[0] + MID_DOOR[1]) / 2
        leaf("Tuer2_vorn", MID_DOOR[1], xm2 + 0.004, z0, z1)
        leaf("Tuer2_hinten", MID_DOOR[0], xm2 - 0.004, z0, z1)
        return objs

    # ---------------------------------------------------------- Spiegel, Wischer, Dach
    def mirrors(self):
        """Außenspiegel nach Fotos des Crossway LE: rechts (Türseite) Doppelrohr-Arm über der Tür, der in
        einem Bogen nach vorn läuft, Spiegelkopf hängt vor der Frontecke; links kurzer Arm, Kopf an der A-Säule."""
        M = self.M
        mb = B.MeshBuilder()

        def head(hc, side, rot, w=0.26, h=0.52):
            R = B.rot_z(side * rot)
            B.add_rounded_box(mb, M["schwarz"], (0.12, w, h), 0.05, hc, rot=R, seg=4)
            # Spiegelglas (nach hinten), unten ein kleiner Weitwinkelspiegel
            k = h / 0.52
            g = hc + R @ np.array([-0.061, 0, 0.045 * k])
            B.add_rounded_box(mb, M["chrom"], (0.006, w - 0.035, 0.34 * k), 0.004, g, rot=R, seg=1)
            g2 = hc + R @ np.array([-0.061, 0, -0.175 * k])
            B.add_rounded_box(mb, M["chrom"], (0.006, w - 0.035, 0.11 * k), 0.004, g2, rot=R, seg=1)

        # rechts (Fotos wm03/wm04, aus beiden trianguliert): flacher Kunststoffsteg mit zwei Langlöchern,
        # Fuß an der A-Säule vor der Tür, steigt parallel zur Seitenwand nach vorn und biegt vor der
        # Frontscheibe nach unten in den Spiegelkopf
        side = -1
        hc = np.array([6.10, -1.36, 2.46])
        cl = LineString(spline(np.array([[5.44, 2.690], [5.62, 2.735], [5.80, 2.770], [5.95, 2.790],
                                          [6.04, 2.775], [6.095, 2.735], [6.10, 2.70]]), 8))
        arm = cl.buffer(0.066, quad_segs=10)
        slots = [shapely.ops.substring(cl, a, b).buffer(0.024, quad_segs=8) for a, b in ((0.09, 0.20), (0.235, 0.42))]
        arm = arm.difference(unary_union(slots))
        y0, t = -(K.HW + 0.05), 0.034
        B.extrude_2d(mb, M["schwarz"], arm, t, lambda p, h: np.column_stack([p[:, 0], np.full(len(p), y0 - h), p[:, 1]]))
        # Fuß an der Säule, dahinter eine kleine Öse (wm04)
        B.add_rounded_box(mb, M["schwarz"], (0.11, 0.075, 0.19), 0.025, (5.455, -(K.HW + 0.035), 2.69), seg=2)
        a = np.linspace(0, 2 * np.pi, 17)[:-1]
        B.tube(mb, M["schwarz"], np.column_stack([5.385 + 0.026 * np.cos(a), np.full_like(a, -(K.HW + 0.03)),
                                                  2.71 + 0.02 * np.sin(a)]), 0.006, 8, closed=True)
        head(hc, side, 0.22)
        # links (Fotos von vorn links und von vorn, aus beiden trianguliert): kleiner Kopf (0.20 x 0.40)
        # neben dem Fahrerfenster, kurzer Hakenarm von der Seitenwand auf Höhe der Scheibenoberkante
        side = 1
        hc = np.array([5.37, 1.385, 2.33])
        path = np.array([[5.27, K.HW - 0.01, 2.62], [5.30, 1.335, 2.665], [5.355, 1.38, 2.645], [hc[0], hc[1], hc[2] + 0.17]])
        B.tube(mb, M["schwarz"], spline(path, 10), 0.02, 12)
        B.add_rounded_box(mb, M["schwarz"], (0.09, 0.05, 0.10), 0.02, (5.27, K.HW + 0.01, 2.62), seg=2)
        head(hc, side, 0.12, 0.20, 0.40)
        return self.obj(mb, "Spiegel")

    def wipers(self):
        """Parkstellung nach zwei Frontfotos (Red Dot, Wikimedia): Drehpunkte in den Ecken auf der Lippe
        über der Zierleiste, Arme steigen nach innen, Blätter liegen waagerecht übereinander
        (türseitig oben bei 1.49 m, fahrerseitig bei 1.41 m)."""
        M = self.M
        mb = B.MeshBuilder()
        # (Drehpunkt y, Gelenk y, Blattende y, Blatthöhe)
        for (y_piv, y_j, y_end, zb) in ((-0.90, -0.46, 0.44, 1.49), (0.90, 0.58, -0.38, 1.41)):
            z_piv = 1.20                    # auf der Lippe unter der Scheibe
            pv = K.place(UF(y_piv), z_piv, 0.035)
            jn = K.place(UF(y_j), zb - 0.012, 0.05)
            # Arm: am Drehpunkt kräftig, leicht gewölbt bis zum Gelenk, dann flach über dem Blatt bis zur Mitte
            ys = np.linspace(y_piv, y_j, 9)
            zs = np.linspace(z_piv, zb - 0.012, 9)
            arm = K.place(UF(ys), zs, 0.035 + 0.02 * np.sin(np.linspace(0, np.pi, 9)))
            arm[-1] = jn
            B.tube(mb, M["schwarz"], arm, 0.011, 8)
            ym = (y_j + y_end) / 2
            yy = np.linspace(y_j, ym, 8)
            B.tube(mb, M["schwarz"], K.place(UF(yy), np.full(8, zb - 0.004), 0.045), 0.007, 8)
            # Blatt mit Gummilippe
            yy = np.linspace(y_j, y_end, 16)
            B.tube(mb, M["gummi"], K.place(UF(yy), np.full(16, zb), 0.028), 0.008, 8)
            # Abdeckkappe am Drehpunkt
            B.add_rounded_box(mb, M["schwarz"], (0.05, 0.07, 0.06), 0.022, pv - np.array([0.012, 0, 0]), seg=2)
        return self.obj(mb, "Wischer")

    def roof(self):
        M = self.M
        mb = B.MeshBuilder()
        # Klimaanlage (Dachaufbau) – Oberkante 3.21 m; Lage aus zwei Seitenfotos (gelber Bus rechts,
        # Bus von vorn links): zwischen Mitteltür und Vordertür, x -0.15 .. 2.85, vorn flache Keilverkleidung
        ac0, ac1 = -0.15, 2.85
        B.add_rounded_box(mb, M["lack"], (ac1 - ac0, 1.92, 0.16), 0.07, ((ac0 + ac1) / 2, 0, 3.13), seg=4)
        for k in range(4):
            for sy in (0.48, -0.48):
                B.add_rounded_box(mb, M["kunststoff"], (0.42, 0.5, 0.012), 0.005, (ac0 + 0.36 + k * 0.76, sy, 3.212), seg=1)
        keil = B.smooth_poly([(ac1 - 0.10, 3.05), (ac1 + 0.58, 3.05), (ac1 + 0.30, 3.13), (ac1 + 0.02, 3.205),
                              (ac1 - 0.10, 3.205)], 0.05)
        B.extrude_2d(mb, M["lack"], keil, 1.78, lambda p, h: np.column_stack([p[:, 0], np.full(len(p), h - 0.89), p[:, 1]]))
        # Dachluken (hinter der Klimaanlage)
        for x in (-1.25, -3.55):
            B.add_rounded_box(mb, M["innen_hell"], (0.92, 0.72, 0.06), 0.025, (x, 0, K.Z_TOP + 0.03), seg=2)
        # Antennen
        B.add_rounded_box(mb, M["kunststoff"], (0.16, 0.06, 0.07), 0.025, (4.3, 0, K.Z_TOP + 0.045), seg=2)
        B.add_rounded_box(mb, M["kunststoff"], (0.10, 0.10, 0.03), 0.015, (-0.55, 0.3, K.Z_TOP + 0.02), seg=2)
        return self.obj(mb, "Dach")

    # ---------------------------------------------------------- Innenraum (einfach)
    def interior(self):
        M = self.M
        mb = B.MeshBuilder()
        yi = K.HW - 0.06
        # Boden: vorn Niederflur 0.36, hinten Podest 0.86
        F_LOW, F_HIGH, X_STEP = 0.36, 0.86, -1.55
        R = K.ARCH_R
        # Radkästen aussparen (der Boden liegt tiefer als die Radoberkante)
        wh = unary_union([box(ax - R - 0.02, sg * 0.60, ax + R + 0.02, sg * 1.4) if sg > 0 else
                          box(ax - R - 0.02, -1.4, ax + R + 0.02, -0.60) for ax in (K.AX_F, K.AX_R) for sg in (-1, 1)])
        for (x0, x1, z) in ((X_STEP, 5.55, F_LOW), (-5.85, X_STEP - 0.35, F_HIGH)):
            g = box(x0, -yi, x1, yi).difference(wh)
            uv, tris = B.tessellate(g, np.arange(-6.0, 6.0, 0.5), np.array([-0.6, 0.0, 0.6]))
            P = np.column_stack([uv, np.full(len(uv), z)])
            mb.add(P, tris.tolist(), M["boden"], flip_to=np.tile([0, 0, 1], (len(P), 1)))
        # Stufen
        for k in range(2):
            xs = X_STEP - k * 0.175
            z = F_LOW + (k + 1) * 0.25
            P = np.array([(xs - 0.175, -yi, z), (xs, -yi, z), (xs, yi, z), (xs - 0.175, yi, z)])
            mb.add(P, [(0, 1, 2, 3)], M["boden"], flip_to=np.tile([0, 0, 1], (4, 1)))
            P = np.array([(xs, -yi, z - 0.25), (xs, -yi, z), (xs, yi, z), (xs, yi, z - 0.25)])
            mb.add(P, [(0, 1, 2, 3)], M["boden"], flip_to=np.tile([1, 0, 0], (4, 1)))
        # Seitenwände innen (unter den Fenstern) und Decke
        for s in (-1, 1):
            # rechts (Türseite) mit Aussparungen für die Türen
            wall = box(-5.85, 0.36, 5.5, 1.48)
            cut = [unary_union([Point(ax, K.WHEEL_Z).buffer(R + 0.01, 48), box(ax - R - 0.01, 0.0, ax + R + 0.01, K.WHEEL_Z)])
                   for ax in (K.AX_F, K.AX_R)]
            if s < 0:
                cut += [box(MID_DOOR[0] - 0.02, 0.0, MID_DOOR[1] + 0.02, 2.0), box(FRONT_DOOR[0] - 0.02, 0.0, 5.6, 2.0)]
            else:
                cut += [box(DRIVER_WIN[0] + 0.02, 1.19, 5.6, 2.0)]
            wall = wall.difference(unary_union(cut))
            uv, tris = B.tessellate(wall, np.arange(-6.0, 6.0, 0.25), np.arange(0.3, 1.6, 0.1))
            P = np.column_stack([uv[:, 0], np.full(len(uv), s * yi), uv[:, 1]])
            mb.add(P, tris.tolist(), M["innen_hell"], flip_to=np.tile([0, -s, 0], (len(P), 1)))
            # Radkasten innen: Abdeckung über dem Rad (Kasten bis zur Wand)
            for ax in (K.AX_F, K.AX_R):
                top = K.WHEEL_Z + R + 0.02
                for (a, b, n) in (((ax - R - 0.02, s * 0.60, top), (ax + R + 0.02, s * yi, top), (0, 0, 1)),):
                    Q = np.array([(a[0], a[1], top), (b[0], a[1], top), (b[0], b[1], top), (a[0], b[1], top)])
                    mb.add(Q, [(0, 1, 2, 3)], M["innen_dunkel"], flip_to=np.tile(n, (4, 1)))
                Q = np.array([(ax - R - 0.02, s * 0.60, 0.36), (ax + R + 0.02, s * 0.60, 0.36),
                              (ax + R + 0.02, s * 0.60, top), (ax - R - 0.02, s * 0.60, top)])
                mb.add(Q, [(0, 1, 2, 3)], M["innen_dunkel"], flip_to=np.tile([0, -s, 0], (4, 1)))
            if s > 0:          # Rahmen des Fahrerfensters innen (schwarz), Maße per Sichtstrahl aus dem Cockpitfoto
                def bar(xa, za, xb, zb, h, dep, yc):
                    ang = math.atan2(zb - za, xb - xa)
                    B.add_rounded_box(mb, M["schwarz"], (math.hypot(xb - xa, zb - za), dep, h), 0.01,
                                      ((xa + xb) / 2, yc, (za + zb) / 2), rot=B.rot_y(-ang), seg=2)
                # Brüstung: zur Front leicht fallend (Glas ab 1.21 hinten bis 1.17 vorn)
                bar(DRIVER_WIN[0], 1.209, DRIVER_WIN[1] + 0.05, 1.146, 0.036, 0.05, yi - 0.015)
                # hinterer Rahmen (Foto: x 4.51 bis 4.56), oberhalb des Holms
                B.add_rounded_box(mb, M["schwarz"], (0.045, 0.028, 2.60 - 1.28), 0.01, (4.52, K.HW - 0.03, (1.28 + 2.60) / 2), seg=2)
                # Schiebefenster: breiter, nach vorn ansteigender Holm (Unterkante 1.26 hinten bis 1.42 vorn)
                bar(DRIVER_WIN[0] - 0.06, 1.284, DRIVER_WIN[1] + 0.03, 1.457, 0.075, 0.05, K.HW - 0.035)
                # Steg zwischen den Schiebescheiben
                B.add_rounded_box(mb, M["schwarz"], (0.04, 0.045, 2.56 - 1.42), 0.01, (5.04, K.HW - 0.03, (1.42 + 2.56) / 2), seg=2)
            P = np.array([(-5.85, s * yi, 2.56), (5.4, s * yi, 2.56), (5.4, s * (yi - 0.25), 2.75), (-5.85, s * (yi - 0.25), 2.75)])
            mb.add(P, [(0, 1, 2, 3)], M["innen_hell"], flip_to=np.tile([0, -s, -1], (4, 1)))
            # Lichtband
            P = np.array([(-5.6, s * (yi - 0.27), 2.745), (5.0, s * (yi - 0.27), 2.745), (5.0, s * (yi - 0.33), 2.745), (-5.6, s * (yi - 0.33), 2.745)])
            mb.add(P, [(0, 1, 2, 3)], M["licht"], flip_to=np.tile([0, 0, -1], (4, 1)))
        P = np.array([(-5.85, -yi + 0.25, 2.76), (5.4, -yi + 0.25, 2.76), (5.4, yi - 0.25, 2.76), (-5.85, yi - 0.25, 2.76)])
        mb.add(P, [(0, 1, 2, 3)], M["innen_hell"], flip_to=np.tile([0, 0, -1], (4, 1)))
        # Rückwand innen
        P = np.array([(-5.86, -yi, 0.86), (-5.86, yi, 0.86), (-5.86, yi, 2.76), (-5.86, -yi, 2.76)])
        mb.add(P, [(0, 1, 2, 3)], M["innen_dunkel"], flip_to=np.tile([1, 0, 0], (4, 1)))

        stoff = B.image_material("Sitzbezug Muster", np_image("Sitzstoff", fabric_image()), rough=0.95)
        letters_free = True

        def seat(x, y, z, facing=1):
            """Stadtbussitz: Kunststoffschale, Stoffpolster mit Muster, Griff oben, Stütze zum Gang."""
            R = B.rot_z(0 if facing > 0 else math.pi)
            c = np.array([x, y, z])
            prof = LineString([(0.22, 0.43), (-0.14, 0.41), (-0.20, 0.47), (-0.25, 0.76), (-0.285, 1.07),
                               (-0.27, 1.12)]).buffer(0.017, cap_style=1, join_style=1)
            B.extrude_2d(mb, M["sitzschale"], prof, 0.43,
                         lambda xy, h: (np.column_stack([xy[:, 0], np.full(len(xy), h - 0.215), xy[:, 1]]) @ R.T) + c)
            B.add_rounded_box(mb, stoff, (0.38, 0.40, 0.055), 0.022, c + R @ np.array([0.03, 0, 0.462]), rot=R, seg=2, uv_scale=0.12)
            B.add_rounded_box(mb, stoff, (0.035, 0.38, 0.50), 0.015, c + R @ np.array([-0.218, 0, 0.80]),
                              rot=R @ B.rot_y(-0.144), seg=2, uv_scale=0.12)
            # Haltegriff in der Rückenlehne
            B.tube(mb, M["sitzschale"], np.array([c + R @ np.array(p) for p in
                   ((-0.282, -0.11, 1.09), (-0.29, -0.10, 1.16), (-0.29, 0.10, 1.16), (-0.282, 0.11, 1.09))]), 0.013, 10)
            # Sitzgestell: Mittelstütze mit Fußplatte
            B.tube(mb, M["alu"], np.array([c + R @ np.array([0.0, 0, 0.02]), c + R @ np.array([0.0, 0, 0.40])]), 0.022, 12)
            B.add_rounded_box(mb, M["alu"], (0.16, 0.10, 0.02), 0.008, c + R @ np.array([0.0, 0, 0.01]), rot=R, seg=1)

        def pole(x, y, z0, z1=2.76, button=True):
            B.tube(mb, M["gelb"], [(x, y, z0), (x, y, z1)], 0.017, 12)
            if button:
                B.add_rounded_box(mb, M["haltewunsch"], (0.05, 0.05, 0.085), 0.015, (x, y, 1.42), seg=2)

        # Podeste über den Vorderrädern (Sitze erhöht, Radkasten darunter)
        Z_POD = 0.78
        for sg in (-1, 1):
            g = Polygon([(K.AX_F - 0.75, sg * 0.28), (K.AX_F + 0.75, sg * 0.28), (K.AX_F + 0.75, sg * yi), (K.AX_F - 0.75, sg * yi)])
            B.extrude_2d(mb, M["boden"], g, Z_POD - F_LOW, lambda xy, h: np.column_stack([xy, np.full(len(xy), F_LOW + h)]))

        def base_z(x, rear=False):
            if rear:
                return F_HIGH
            return Z_POD if abs(x - K.AX_F) < 0.75 else F_LOW

        # Sitzreihen links (Fahrerseite); gegenüber Tür 2 Mehrzweckfläche
        for x in np.arange(3.75, 0.4, -0.80):
            for y in (0.96, 0.52):
                seat(x, y, base_z(x))
        for x in np.arange(-2.15, -5.3, -0.78):
            for y in (0.96, 0.52):
                seat(x, y, base_z(x, True))
        # rechts: vorn nach der Tür, hinten nach Tür 2
        for x in np.arange(3.55, 0.3, -0.80):
            for y in (-0.96, -0.52):
                seat(x, y, base_z(x))
        for x in np.arange(-2.15, -5.3, -0.78):
            for y in (-0.96, -0.52):
                seat(x, y, base_z(x, True))
        # Rückbank
        for y in np.linspace(-0.96, 0.96, 5):
            seat(-5.55, y, F_HIGH)
        # Mehrzweckfläche links gegenüber Tür 2: Anlehnplatte, Handlauf, Taster für Rollstuhl/Kinderwagen
        B.add_rounded_box(mb, stoff, (0.40, 0.08, 0.36), 0.03, (-0.65, yi - 0.05, 1.05), seg=2, uv_scale=0.12)
        B.tube(mb, M["gelb"], np.array([(-1.35, yi - 0.06, 0.92), (-1.30, yi - 0.12, 0.92), (0.15, yi - 0.12, 0.92), (0.20, yi - 0.06, 0.92)]), 0.016, 10)
        B.add_rounded_box(mb, M["rolli"], (0.06, 0.03, 0.09), 0.012, (0.05, yi - 0.02, 1.05), seg=2)
        # Haltestangen senkrecht (Gangseite) mit Haltewunschtastern
        for x in (4.25, 3.15, 1.75, 0.95, 0.15):
            pole(x, -0.30, F_LOW if abs(x - K.AX_F) > 0.75 else Z_POD)
        for x in (3.35, 1.75, 0.55):
            pole(x, 0.30, F_LOW if abs(x - K.AX_F) > 0.75 else Z_POD)
        for x in (-1.32, 0.02):
            pole(x, -0.55, F_LOW)
        for x in (-2.55, -3.33, -4.11, -4.89):
            for y in (-0.30, 0.30):
                pole(x, y, F_HIGH)
        # Deckenhandläufe über den Sitzreihen mit Haltern
        for y in (-0.62, 0.62):
            B.tube(mb, M["gelb"], np.array([(-5.2, y, 2.25), (3.95, y, 2.25)]), 0.016, 10)
            for x in np.arange(-5.0, 4.0, 1.5):
                B.tube(mb, M["gelb"], np.array([(x, y, 2.25), (x, y, 2.76)]), 0.011, 8)
        # Fahrgastinformation: Bildschirm unter der Decke hinter dem Fahrerplatz
        B.add_rounded_box(mb, M["kunststoff"], (0.05, 0.62, 0.34), 0.02, (4.35, 0.0, 2.50), seg=2)
        from fahrerplatz import quad
        info = B.image_material("Fahrgastinformation", np_image("Fahrgastinfo", passenger_info_image()), rough=0.2, emit_strength=1.4)
        quad(mb, info, (4.322, 0.0, 2.50), np.array([0, -0.28, 0]), np.array([0, 0, 0.155]))   # Bild nach hinten
        ob = self.obj(mb, "Innenraum")
        B.box_uv(ob, [M["boden"]])
        import fahrerplatz
        fahrerplatz.materials(self)
        fahrerplatz.build(self)
        return ob

    def headlights(self):
        """Scheinwerfer in der Hautöffnung: Gehäuse 7 cm tief, oben dunkle Blende, unten Chromreflektor,
        Projektor innen, drei Reflektorschalen, LED-Lichtleiter entlang der Unterkante, bündiges Klarglas."""
        M = self.M
        mb = B.MeshBuilder()
        depth = 0.07
        for sgn in (-1, 1):
            def S(g):
                return g if sgn < 0 else mirror_front(g)

            def su(u):                      # u der rechten Lampe -> u dieser Lampe
                return u if sgn < 0 else 2 * UF0 - u
            hl = S(HEADLIGHT)
            ring = B.densify_ring(np.asarray(hl.exterior.coords), 0.008)
            cu, cz = hl.centroid.x, hl.centroid.y
            ctr = K.place(cu, cz, -depth * 0.5)
            p0 = K.place(ring[:, 0], ring[:, 1], 0.0)
            p1 = K.place(ring[:, 0], ring[:, 1], np.full(len(ring), -depth))
            n = len(ring)
            P = np.concatenate([p0, p1])
            F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            mb.add(P, F, M["leuchte"], flip_to=ctr - P)
            # Rückwand: Chrom, oben ein dunkles Blendenband
            top = hl.difference(affinity.translate(hl, 0, -0.03))
            B.skin_piece(mb, hl, M["reflektor_dunkel"], off=-depth)
            B.skin_piece(mb, top, M["leuchte"], off=-depth + 0.004)

            def frame(u, z, off):
                o = K.place(u, z, off)
                nz = K.normal(u, z)
                ex = K.place(u + 0.001, z, off) - o
                ex /= np.linalg.norm(ex)
                ey = np.cross(nz, ex)
                return o, np.column_stack([ex, nz, ey])      # lokale y-Achse = Hautnormale

            def place_lathe(prof, mat, u, z, off, segs=32):
                o, R = frame(u, z, off)
                P, F = B.lathe(prof, segs)
                N = B.lathe_normals(prof, segs)
                mb.add(P @ R.T + o, F, mat, normals=N @ R.T, flip_to=N @ R.T)
            # Reflektorschalen (konkav, Innenseite zum Betrachter) mit LED-Modul in der Mitte
            bowl = [(0.033, 0.0), (0.030, -0.010), (0.022, -0.020), (0.011, -0.026), (0.0, -0.028)]
            led = [(0.0, 0.010), (0.008, 0.009), (0.010, 0.004), (0.010, -0.02)]
            for uc, zc, sc in ((5.700, 0.664, 0.85), (5.900, 0.662, 1.0), (6.228, 0.582, 0.85)):
                bw = [(r * sc, y * sc) for r, y in bowl]
                place_lathe(bw, M["chrom"], su(uc), zc, -depth + 0.034)
                place_lathe(led, M["linse_dunkel"], su(uc), zc, -depth + 0.012, 16)
            # Projektor (Abblendlicht) im großen Innenmodul: Chromring und dunkle Linse
            uc, zc = su(6.075), 0.606
            place_lathe([(0.0, 0.016), (0.022, 0.012), (0.029, 0.0), (0.029, -0.04)], M["linse_dunkel"], uc, zc, -0.026, 32)
            place_lathe([(0.036, -0.045), (0.036, 0.0), (0.030, 0.004)], M["chrom"], uc, zc, -0.022, 32)
            # LED-Lichtleiter entlang der Unterkante, außen nach oben gezogen
            path = np.array([(su(u), z) for u, z in DRL_PATH])
            path = B.densify_ring(np.vstack([path, path[-1:]]), 0.01)
            pts = K.place(path[:, 0], path[:, 1], np.full(len(path), -0.012))
            B.tube(mb, M["led"], pts, 0.0085, 10)
            # bündiges Klarglas
            B.skin_piece(mb, hl, M["linse"], off=0.0015)
        return self.obj(mb, "Scheinwerfer")

    def build(self):
        self.build_shell()
        self.details()
        self.louvres()
        self.headlights()
        self.arch_liners()
        self.wheels()
        self.doors()
        self.mirrors()
        self.wipers()
        self.roof()
        self.interior()
        return self.root


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "crossway.blend"))
    ap.add_argument("--glb", default=None)
    a = ap.parse_args(argv)
    reset_scene()
    Bus().build()
    bpy.ops.wm.save_as_mainfile(filepath=a.out)
    if a.glb:
        # glTF kennt kein "Rückseite durchsichtig": dort deckend und einseitig (Rückseiten werden verworfen)
        for m in bpy.data.materials:
            if m.use_nodes and m.use_backface_culling:
                b = m.node_tree.nodes.get("Principled BSDF")
                for l in list(b.inputs["Alpha"].links) if b else []:
                    m.node_tree.links.remove(l)
        bpy.ops.export_scene.gltf(filepath=a.glb, export_format="GLB", export_apply=True, export_yup=True)
    print("fertig", a.out)


if __name__ == "__main__":
    main(sys.argv[1:])
