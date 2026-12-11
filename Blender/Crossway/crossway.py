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
BLK_FRONT = 0.99                 # Unterkante schwarze Frontmaske
WS_BOT, WS_TOP = 1.30, 2.62      # Frontscheibe (durchsichtig)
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
    from shapely.geometry import Polygon as _P
    pts = [(UF(-0.530), 0.470), (UF(-0.530), 0.600), (UF(-0.70), 0.636), (UF(-0.86), 0.672),
           (UF(-0.955), 0.700), (5.90, 0.728), (5.76, 0.752), (5.64, 0.768), (5.585, 0.755),
           (5.60, 0.700), (5.70, 0.655), (5.84, 0.610), (UF(-0.955), 0.575), (UF(-0.80), 0.522),
           (UF(-0.66), 0.484), (UF(-0.58), 0.470)]
    p = _P(pts).buffer(0)
    p = p.buffer(-0.012, join_style=1).buffer(0.012, join_style=1)
    drl = [(UF(-0.56), 0.484), (UF(-0.66), 0.497), (UF(-0.80), 0.535), (UF(-0.955), 0.588),
           (5.84, 0.624), (5.71, 0.668), (5.625, 0.712), (5.615, 0.745)]
    return p, drl


HEADLIGHT, DRL_PATH = _headlight()

# Heckscheibe: hoch angesetzt (Motor darunter), unten große Radien, oben Schrägen für die Bremsleuchten
REAR_WINDOW = B.smooth_poly([(UR(0.90), 2.905), (UR(-0.90), 2.905), (UR(-1.055), 2.83), (UR(-1.055), 2.30),
                             (UR(-0.93), 2.115), (UR(0.93), 2.115), (UR(1.055), 2.30), (UR(1.055), 2.83)], 0.06)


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
        R.append((ws, "glas_front"))
        # Fahrerfenster links + Seitenscheiben
        side_glass = []
        for x0, x1, vent in RIGHT_WINDOWS:
            side_glass.append(B.rrect(x0, WIN_BOT, x1, WIN_TOP, 0.035))
        for x0, x1, vent in LEFT_WINDOWS:
            side_glass.append(B.rrect(UL(x1), WIN_BOT, UL(x0), WIN_TOP, 0.035))
        drv = B.smooth_poly([(UL(DRIVER_WIN[1]), 1.22), (UL(DRIVER_WIN[0]), 1.22),
                             (UL(DRIVER_WIN[0]), 2.58), (UL(DRIVER_WIN[1] + 0.03), 2.58)], 0.035)
        side_glass.append(drv)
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
        # Heckscheibe
        rw = REAR_WINDOW
        R.append((rw, "glas"))
        # Schwarze Bereiche: Fensterband beidseitig, Frontmaske, Rahmen Heckscheibe
        band_r = B.rrect(-5.665, BELT, K.XF_C + 0.02, BAND_TOP, 0.05)
        band = side_both(band_r)
        front_blk = box(K.XF_C - 0.06, BLK_FRONT, K.U4 + 0.06, 2.965)
        # rechts zwischen Tür und Ecke, links Fahrerfensterbereich bis Fensterband
        r_front = box(FRONT_DOOR[1] - 0.02, BLK_FRONT, K.XF_C + 0.01, BAND_TOP)
        l_front = Polygon([(UL(K.XF_C), BLK_FRONT), (UL(4.38), BLK_FRONT), (UL(4.30), BELT), (UL(4.30), BAND_TOP), (UL(K.XF_C), BAND_TOP)])
        rear_frame = rw.buffer(0.014, join_style=1)
        black = unary_union([band, front_blk, r_front, l_front, rear_frame])
        R.append((black, "schwarz"))
        # ---- Front unten: Scheinwerfer, Grill
        hl_r = HEADLIGHT
        R.append((unary_union([hl_r, mirror_front(hl_r)]), "leuchte"))
        grille = Polygon([(UF(-0.535), 0.488), (UF(0.535), 0.488), (UF(0.535), 0.600), (UF(-0.535), 0.600)])
        R.append((grille, "gitter"))
        # Fugen der Eckteile (vom Fensterband bis zum Scheinwerfer, unter dem Scheinwerfer bis unten)
        fug = []
        for a, b in (((UF(-0.935), 0.985), (UF(-0.952), 0.712)), ((5.83, 0.612), (5.80, 0.30)),
                     ((UF(-0.60), 0.468), (UF(-0.64), 0.30))):
            l = LineString([a, b]).buffer(0.0035)
            fug += [l, mirror_front(l)]
        R.append((unary_union(fug), "gitter"))
        # ---- Heck: Rückleuchten, Lüftungsgitter, Fugen
        tl_r = B.smooth_poly([(K.U7 - 0.17, 0.705), (K.U7 - 0.07, 0.705), (K.U7 + 0.02, 0.99), (K.U7 + 0.09, 1.27),
                              (K.U7 + 0.13, 1.385), (K.U7 + 0.05, 1.385), (K.U7 - 0.04, 1.17), (K.U7 - 0.12, 0.92)], 0.02)
        R.append((unary_union([tl_r, mirror_rear(tl_r)]), "rot"))
        louv = []
        for (y0, y1, z0, z1) in ((0.58, 0.97, 1.40, 1.55), (0.58, 0.98, 1.10, 1.35)):
            g = B.rrect(UR(y1), z0, UR(y0), z1, 0.035)
            louv += [g, mirror_rear(g)]
        # rechte Seite: Kühlergitter nahe der Heckecke
        louv.append(B.rrect(-5.60, 0.56, -4.52, 1.40, 0.04))
        self.louvres = louv
        R.append((unary_union(louv), "gitter"))
        # Motorklappe (fast heckbreit), Stoßfänger-Fuge, Kennzeichenmulde, Scheibenrahmen-Mulde
        flap = B.rrect(UR(1.06), 0.725, UR(-1.06), 1.80, 0.05)
        gap = [flap.difference(flap.buffer(-0.007))]
        gap.append(LineString([(UR(0.98), 0.70), (UR(-0.98), 0.70)]).buffer(0.0035))
        pm = B.rrect(UR(0.30), 0.405, UR(-0.30), 0.60, 0.04)
        gap.append(pm.difference(pm.buffer(-0.005)))
        bez = B.smooth_poly([(UR(1.085), 2.93), (UR(-1.085), 2.93), (UR(-1.07), 2.20), (UR(-0.96), 1.965),
                             (UR(0.96), 1.965), (UR(1.07), 2.20)], 0.08)
        gap.append(bez.difference(bez.buffer(-0.005)))
        R.append((unary_union(gap), "gitter"))
        # seitliche Klappenfugen (Batterie/Gepäck)
        gaps = []
        for (x0, x1, z0, z1, sides) in ((1.15, 2.35, 0.40, 1.30, "rl"), (-4.42, -3.52, 0.46, 1.34, "r"),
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
        letters, wl = iveco_letters()
        h = 0.148
        g = affinity.scale(affinity.translate(letters, -wl / 2, -0.5), h, h, origin=(0, 0))
        B.emboss(mb, affinity.translate(g, UF0, 0.768), 0.007, M["chrom_logo"], cell=0.02)
        # IVECO hinten
        h2 = 0.118
        g2 = affinity.scale(affinity.translate(letters, -wl / 2, -0.5), h2, h2, origin=(0, 0))
        B.emboss(mb, affinity.translate(g2, UR0, 2.035), 0.006, M["chrom_logo"], cell=0.02)
        # CROSSWAY-Plakette auf der Motorklappe
        badge = B.rrect(UR(0.245), 0.745, UR(-0.245), 0.835, 0.012)
        B.emboss(mb, badge, 0.004, M["alu"])
        bt, btw = text_shape("C R O S S W A Y", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        bh = 0.022
        bt = affinity.scale(affinity.translate(bt, -btw / 2, 0), bh, bh, origin=(0, 0))
        B.emboss(mb, affinity.translate(bt, UR0, 0.779), 0.0055, M["schwarz"], cell=0.01)
        # Grill: drei Felder mit glänzenden Trennstegen, Unterkante leicht vorstehend
        for yc in (-0.17, 0.17):
            B.emboss(mb, box(UF(yc - 0.006), 0.49, UF(yc + 0.006), 0.598), 0.008, M["schwarz"])
        B.emboss(mb, box(UF(-0.53), 0.488, UF(0.53), 0.497), 0.010, M["schwarz"])
        # Scheinwerfer: Linse, LED-Tagfahrlicht (oberer Rand), zwei Projektoren
        for sgn in (-1, 1):
            def S(g):
                return g if sgn < 0 else mirror_front(g)
            # LED-Tagfahrlicht: Bogen an der Unterkante, außen nach oben gezogen
            drl = LineString(DRL_PATH).buffer(0.0065, cap_style=1)
            B.emboss(mb, S(drl), 0.007, M["led"], side_mat=M["led"])
            # Reflektorkammern und Projektoren
            # Reflektorkammern (Chrom) mit kleinen Projektorlinsen, dazwischen dunkle Blenden
            hl_in = HEADLIGHT.buffer(-0.014)
            for uc, zc, r in ((UF(-0.625), 0.545, 0.028), (UF(-0.735), 0.572, 0.028), (UF(-0.845), 0.600, 0.026)):
                cham = B.rrect(uc - 0.05, zc - 0.035, uc + 0.05, zc + 0.04, 0.025).intersection(hl_in)
                B.emboss(mb, S(cham), 0.003, M["reflektor"])
                ring = Point(uc, zc).buffer(r, 24).difference(Point(uc, zc).buffer(r * 0.8, 24))
                B.emboss(mb, S(ring), 0.007, M["leuchte"])
                B.emboss(mb, S(Point(uc, zc).buffer(r * 0.8, 24)), 0.005, M["linse_dunkel"])
            # Fernlicht-Reflektor außen in der Ecke
            outer = B.rrect(5.66, 0.66, 5.86, 0.73, 0.02).intersection(hl_in)
            B.emboss(mb, S(outer), 0.003, M["reflektor"])
            # Klarglas über dem ganzen Scheinwerfer
            B.emboss(mb, S(HEADLIGHT), 0.013, M["linse"], side_mat=M["leuchte"])
        # Kennzeichen vorn / hinten
        plate_w, plate_h = 0.52, 0.11
        pf = box(UF(-plate_w / 2), 0.375, UF(plate_w / 2), 0.375 + plate_h)
        pr = box(UR(plate_w / 2), 0.465, UR(-plate_w / 2), 0.465 + plate_h)
        uvf = lambda uv: np.stack([(uv[:, 0] - UF(-plate_w / 2)) / plate_w, (uv[:, 1] - 0.375) / plate_h], 1)
        uvr = lambda uv: np.stack([(uv[:, 0] - UR(plate_w / 2)) / plate_w, (uv[:, 1] - 0.465) / plate_h], 1)
        B.skin_piece(mb, pf, M["kennzeichen"], off=0.006, uvmap=uvf)
        B.skin_piece(mb, pr, M["kennzeichen"], off=0.006, uvmap=uvr)
        # Lüftungsgitter: Lamellen in Wagenfarbe
        for g in self.louvres:
            x0, z0, x1, z1 = g.bounds
            n = max(3, int((z1 - z0) / 0.045))
            for k in range(n):
                zc = z0 + (k + 0.5) * (z1 - z0) / n
                sl = box(x0 + 0.012, zc - 0.012, x1 - 0.012, zc + 0.012).intersection(g.buffer(-0.01))
                B.emboss(mb, sl, 0.008, M["lack"])
        # Seitenmarkierungsleuchten (orange)
        for x in (4.08, 2.55, 0.62, -1.70, -4.05, -5.45):
            g = B.rrect(x - 0.035, 0.425, x + 0.035, 0.462, 0.012)
            B.emboss(mb, side_both(g) if x > MID_DOOR[1] or x < MID_DOOR[0] else mirror_front(g), 0.006, M["orange"])
        # Rückleuchten-Lichtband + obere Begrenzungsleuchten hinten
        for sgn in (1, -1):
            def SR(g):
                return g if sgn > 0 else mirror_rear(g)
            led = LineString([(K.U7 - 0.115, 0.735), (K.U7 - 0.02, 1.00), (K.U7 + 0.06, 1.27), (K.U7 + 0.09, 1.36)]).buffer(0.008)
            B.emboss(mb, SR(led), 0.004, M["rot"])
            # dritte Bremsleuchten in den oberen Ecken der Heckscheibe
            top = LineString([(UR(-0.90), 2.918), (UR(-1.04), 2.86)]).buffer(0.017)
            B.emboss(mb, SR(top), 0.006, M["rot"])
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
        M = self.M
        tire = [(0.287, -0.118), (0.33, -0.138), (0.40, -0.147), (0.465, -0.144), (0.500, -0.134), (0.515, -0.118),
                (0.521, -0.095), (0.522, -0.05), (0.522, 0.05), (0.521, 0.095), (0.515, 0.118), (0.500, 0.134),
                (0.465, 0.144), (0.40, 0.147), (0.33, 0.138), (0.287, 0.118)]
        # Felge (Außenseite +y): Horn, Schüssel, Nabe
        rim = [(0.287, 0.118), (0.297, 0.112), (0.286, 0.100), (0.270, 0.085), (0.258, 0.060), (0.245, 0.055),
               (0.215, 0.058), (0.20, 0.064), (0.185, 0.062), (0.17, 0.060), (0.0, 0.060)]
        rim_in = [(0.287, -0.118), (0.297, -0.112), (0.286, -0.100), (0.27, -0.06), (0.26, 0.0), (0.258, 0.060)]
        cap = [(0.132, 0.060), (0.132, 0.07), (0.128, 0.095), (0.115, 0.112), (0.09, 0.126), (0.05, 0.133), (0.0, 0.135)]
        nut_ring = [(0.178, 0.062), (0.178, 0.080), (0.168, 0.084), (0.145, 0.084), (0.135, 0.080), (0.135, 0.062)]

        def wheel_mesh(mb, outer_sign, cap_on=True):
            for prof, mat, segs in ((tire, M["gummi"], 64), (rim, M["felge"], 64), (rim_in, M["felge"], 48),
                                    (nut_ring, M["chrom"], 40), (cap, M["chrom"], 40)):
                if prof is cap and not cap_on:
                    continue
                pr = [(r, y * outer_sign) for r, y in prof]
                if outer_sign < 0:
                    pr = pr[::-1]          # Außenseite bleibt rechts der Laufrichtung
                P, F = B.lathe(pr, segs)
                N = B.lathe_normals(pr, segs)
                # Normalenrichtung nach außen (weg von der Achse bzw. Profilseite)
                mb.add(P, F, mat, normals=N, flip_to=N)
            # Radmuttern
            for k in range(10):
                a = 2 * math.pi * k / 10
                c = np.array([0.157 * math.cos(a), 0.09 * outer_sign, 0.157 * math.sin(a)])
                B.add_rounded_box(mb, M["chrom"], (0.026, 0.03, 0.026), 0.008, c, seg=1)
            # Lüftungslöcher in der Schüssel (dunkle Ovale)
            for k in range(10):
                a = 2 * math.pi * (k + 0.5) / 10
                c = np.array([0.225 * math.cos(a), 0.0595 * outer_sign, 0.225 * math.sin(a)])
                B.add_rounded_box(mb, M["dunkel"], (0.045, 0.004, 0.045), 0.018, c, rot=B.rot_y(-a), seg=2)

        objs = []
        y_tire = K.HW - 0.020 - 0.148
        specs = [("Rad_VL", K.AX_F, y_tire, 1), ("Rad_VR", K.AX_F, -y_tire, -1),
                 ("Rad_HL_aussen", K.AX_R, y_tire, 1), ("Rad_HR_aussen", K.AX_R, -y_tire, -1),
                 ("Rad_HL_innen", K.AX_R, y_tire - 0.322, 1), ("Rad_HR_innen", K.AX_R, -(y_tire - 0.322), -1)]
        for name, x, y, s in specs:
            mb = B.MeshBuilder()
            inner = "innen" in name
            rear = "H" in name.split("_")[1]
            wheel_mesh(mb, s if not inner else -s, cap_on=not inner)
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
        M = self.M
        mb = B.MeshBuilder()
        # rechts (Türseite): Arm von der A-Säule nach vorn, Spiegelkopf hängt davor
        for side, head_z, reach in ((-1, 2.36, 0.34), (1, 2.20, 0.40)):
            base = np.array([5.52, side * (K.HW - 0.02), 2.84])
            path = [base,
                    base + np.array([0.10, side * 0.05, 0.05]),
                    base + np.array([0.26, side * 0.11, 0.05]),
                    base + np.array([0.40, side * 0.14, 0.0]),
                    np.array([5.52 + reach + 0.12, side * (K.HW + 0.16), head_z + 0.30])]
            B.tube(mb, M["schwarz"], np.array(path), 0.028, 14)
            # Gelenk am Dach und am Spiegelkopf
            B.add_rounded_box(mb, M["schwarz"], (0.10, 0.08, 0.06), 0.025, base + np.array([0.02, 0, 0.0]), seg=2)
            hc = np.array([5.52 + reach + 0.13, side * (K.HW + 0.15), head_z])
            B.add_rounded_box(mb, M["schwarz"], (0.13, 0.27, 0.50), 0.055, hc, rot=B.rot_z(side * 0.25), seg=4)
            # Spiegelglas (nach hinten gerichtet), unten ein kleiner Weitwinkelspiegel
            R = B.rot_z(side * 0.25)
            g = hc + R @ np.array([-0.066, 0, 0.035])
            B.add_rounded_box(mb, M["chrom"], (0.006, 0.235, 0.33), 0.004, g, rot=R, seg=1)
            g2 = hc + R @ np.array([-0.066, 0, -0.175])
            B.add_rounded_box(mb, M["chrom"], (0.006, 0.235, 0.11), 0.004, g2, rot=R, seg=1)
        return self.obj(mb, "Spiegel")

    def wipers(self):
        M = self.M
        mb = B.MeshBuilder()
        for (y_piv, y_tip) in ((-0.10, -1.02), (0.86, -0.06)):
            pv = K.place(UF(y_piv), 1.205, 0.03)
            tip = K.place(UF(y_tip), 1.345, 0.035)
            mid = K.place(UF((y_piv + y_tip) / 2), 1.36, 0.045)
            B.tube(mb, M["schwarz"], np.array([pv, (pv + mid) / 2 + np.array([0.02, 0, 0.03]), mid]), 0.009, 8)
            us = np.linspace(UF(y_tip), UF(y_tip + (y_piv - y_tip) * 0.92), 12)
            blade = K.place(us, np.linspace(1.345, 1.33, 12), 0.03)
            B.tube(mb, M["gummi"], blade, 0.007, 8)
            B.add_rounded_box(mb, M["schwarz"], (0.05, 0.06, 0.05), 0.02, pv - np.array([0.01, 0, 0]), seg=2)
        return self.obj(mb, "Wischer")

    def roof(self):
        M = self.M
        mb = B.MeshBuilder()
        # Klimaanlage (Dachaufbau) – Oberkante 3.21 m
        B.add_rounded_box(mb, M["lack"], (3.05, 1.92, 0.16), 0.07, (-2.15, 0, 3.13), seg=4)
        for k in range(4):
            B.add_rounded_box(mb, M["kunststoff"], (0.42, 0.5, 0.012), 0.005, (-3.3 + k * 0.76, 0.48, 3.212), seg=1)
            B.add_rounded_box(mb, M["kunststoff"], (0.42, 0.5, 0.012), 0.005, (-3.3 + k * 0.76, -0.48, 3.212), seg=1)
        # Dachluken
        for x in (2.55, -0.30):
            B.add_rounded_box(mb, M["innen_hell"], (0.92, 0.72, 0.06), 0.025, (x, 0, K.Z_TOP + 0.03), seg=2)
        # Antennen
        B.add_rounded_box(mb, M["kunststoff"], (0.16, 0.06, 0.07), 0.025, (4.3, 0, K.Z_TOP + 0.045), seg=2)
        B.add_rounded_box(mb, M["kunststoff"], (0.10, 0.10, 0.03), 0.015, (1.4, 0.3, K.Z_TOP + 0.02), seg=2)
        return self.obj(mb, "Dach")

    # ---------------------------------------------------------- Innenraum (einfach)
    def interior(self):
        M = self.M
        mb = B.MeshBuilder()
        yi = K.HW - 0.06
        # Boden: vorn Niederflur 0.36, hinten Podest 0.86
        F_LOW, F_HIGH, X_STEP = 0.36, 0.86, -1.55
        for (x0, x1, z) in ((X_STEP, 5.55, F_LOW), (-5.85, X_STEP - 0.35, F_HIGH)):
            P = np.array([(x0, -yi, z), (x1, -yi, z), (x1, yi, z), (x0, yi, z)])
            mb.add(P, [(0, 1, 2, 3)], M["boden"], flip_to=np.tile([0, 0, 1], (4, 1)))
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
            spans = [(-5.85, MID_DOOR[0] - 0.02), (MID_DOOR[1] + 0.02, FRONT_DOOR[0] - 0.02)] if s < 0 else [(-5.85, 5.5)]
            for x0, x1 in spans:
                P = np.array([(x0, s * yi, 0.36), (x1, s * yi, 0.36), (x1, s * yi, 1.48), (x0, s * yi, 1.48)])
                mb.add(P, [(0, 1, 2, 3)], M["innen_hell"], flip_to=np.tile([0, -s, 0], (4, 1)))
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

        def seat(x, y, z, facing=1):
            R = B.rot_z(0 if facing > 0 else math.pi)
            c = np.array([x, y, z])
            B.add_rounded_box(mb, M["sitz"], (0.44, 0.44, 0.10), 0.04, c + R @ np.array([0, 0, 0.42]), rot=R, seg=2)
            back = B.rot_y(-0.18)
            B.add_rounded_box(mb, M["sitz"], (0.09, 0.44, 0.62), 0.04, c + R @ np.array([-0.22, 0, 0.78]), rot=R @ back, seg=2)
            B.add_rounded_box(mb, M["kunststoff"], (0.05, 0.12, 0.05), 0.02, c + R @ np.array([-0.24, 0, 1.12]), rot=R, seg=1)
            B.add_rounded_box(mb, M["kunststoff"], (0.06, 0.06, 0.38), 0.02, c + R @ np.array([0, 0, 0.18]), rot=R, seg=1)

        # Sitzreihen links (Fahrerseite)
        for x in np.arange(3.75, -1.2, -0.80):
            for y in (0.96, 0.52):
                seat(x, y, F_LOW + (0.18 if abs(x - K.AX_F) < 0.7 else 0))
        for x in np.arange(-2.15, -5.3, -0.78):
            for y in (0.96, 0.52):
                seat(x, y, F_HIGH - 0.36)
        # rechts: vorn nach der Tür, hinten nach Tür 2
        for x in np.arange(3.55, 0.3, -0.80):
            for y in (-0.96, -0.52):
                seat(x, y, F_LOW + (0.18 if abs(x - K.AX_F) < 0.7 else 0))
        for x in np.arange(-2.15, -5.3, -0.78):
            for y in (-0.96, -0.52):
                seat(x, y, F_HIGH - 0.36)
        # Rückbank
        for y in np.linspace(-0.96, 0.96, 5):
            seat(-5.55, y, F_HIGH - 0.36)
        # Haltestangen (gelb)
        for x, y in ((4.25, -0.55), (3.0, -0.25), (0.1, -0.55), (-1.3, -0.55), (-0.6, 0.25), (1.8, 0.25)):
            B.tube(mb, M["gelb"], [(x, y, 0.36), (x, y, 2.6)], 0.018, 12)
        ob = self.obj(mb, "Innenraum")
        import fahrerplatz
        fahrerplatz.materials(self)
        fahrerplatz.build(self)
        return ob

    def build(self):
        self.build_shell()
        self.details()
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
        bpy.ops.export_scene.gltf(filepath=a.glb, export_format="GLB", export_apply=True, export_yup=True)
    print("fertig", a.out)


if __name__ == "__main__":
    main(sys.argv[1:])
