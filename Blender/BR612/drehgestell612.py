"""Drehgestelle der BR 612 (Achsstand 2,45 m, Räder 890 mm, Radsätze radial einstellbar).

Die Umrisse stammen aus einer Seitenaufnahme (Kamera in rund 7,5 m Entfernung, Maßstab aus dem Achsstand, Lage der
Teile quer zum Gleis berücksichtigt). Lokale Koordinaten: Ursprung Drehzapfen auf Schienenoberkante, +x zeigt zum
eigenen Wagenende hin (äußeres Drehgestell: zum Führerstand), y quer, z nach oben. Das innere Drehgestell ist das um
180 Grad gedrehte Gegenstück; es wird angetrieben (Achsgetriebe mit Gelenkwelle), das äußere läuft mit.

Objekte: DG<n> (Rahmen mit allem Festen), darunter DG<n>_Radsatz1/2 (Ursprung Achsmitte, drehen um y).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box, Point

import bau
from bau import MeshBuilder, add_lathe, add_box, cylinder, tube, mat4, rot_x, rot_y, rot_z, fillet_path, frame_from_axis
import masse612 as MA

A = MA.ACHSSTAND / 2
R = MA.R_RAD
SPUR_I = 1.360 / 2


# ------------------------------------------------------------------ Hilfen
def platte(mb, mat, pts, y0, y1, r=0.0, fase=0.006, spiegel=False):
    """Umriss in (x, z) von y0 nach y1 (Betrag) auf beiden Seiten oder einer Seite; kleine Fase an der Außenkante."""
    g = pts if hasattr(pts, "area") else Polygon(pts).buffer(0)
    if r: g = g.buffer(-r, quad_segs=3, join_style=1).buffer(2 * r, quad_segs=3, join_style=1).buffer(-r, quad_segs=3, join_style=1)
    s = 1 if y1 >= y0 else -1; h = abs(y1 - y0)
    if fase and h > 2 * fase:
        i = g.buffer(-fase, join_style=1, quad_segs=2)
        bau.extrude_2d(mb, mat, g, h - fase, bau.plane_map((0, y0, 0), (1, 0, 0), (0, 0, 1), (0, s, 0)))
        bau.extrude_2d(mb, mat, i, fase, bau.plane_map((0, y0 + s * (h - fase), 0), (1, 0, 0), (0, 0, 1), (0, s, 0)))
    else:
        bau.extrude_2d(mb, mat, g, h, bau.plane_map((0, y0, 0), (1, 0, 0), (0, 0, 1), (0, s, 0)))


def feder(mb, mat, x, y, z0, z1, r, draht, wind, n=12):
    k = int(wind * n) + 1; t = np.linspace(0, wind * 2 * math.pi, k); f = np.clip((t - 1.2 * math.pi) / (t[-1] - 2.4 * math.pi), 0, 1)          # Enden angelegt
    z = z0 + draht + (z1 - z0 - 2 * draht) * (0.08 * t / t[-1] + 0.92 * f); tube(mb, mat, np.stack([x + r * np.cos(t), y + r * np.sin(t), z], 1), draht, 6, caps=False)


def bolzen(mb, mat, x, z, y, s, r=0.012, h=0.010):
    add_lathe(mb, mat, [(0.0, h), (r * 0.8, h), (r, h * 0.7), (r, 0.0)], 6, mat4(rot_x(-s * math.pi / 2), (x, y, z)), smooth=False)


def scheibe(mb, mat, x, z, y, s, prof, segs=24, smooth=True):
    add_lathe(mb, mat, prof, segs, mat4(rot_x(-s * math.pi / 2), (x, y, z)), smooth=smooth)


# ------------------------------------------------------------------ Radsatz
def radsatz(M, trieb):
    """Radsatz um die Achsmitte; blanke Lauffläche, Scheibe dunkel, Bremsscheiben bzw. Achsgetriebe."""
    mb = MeshBuilder(); d = R - 0.425
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SPUR_I, 0))
        add_lathe(mb, M["rad"], [(0.095, -0.03), (0.125, -0.03), (0.135, 0.0), (0.16, 0.020), (0.33, 0.040), (0.375, 0.018), (0.385, 0.0)][::-1], 48, T)
        add_lathe(mb, M["lauf"], [(0.385 + d * 0.3, 0.0), (0.448 + d, 0.0), (0.4705, 0.008), (0.473, 0.016), (0.470, 0.024), (0.456, 0.031), (0.4485, 0.040), (0.446, 0.065), (0.4445, 0.095), (0.441, 0.128), (0.436, 0.135), (0.402, 0.135)][::-1], 48, T)
        add_lathe(mb, M["rad"], [(0.402, 0.135), (0.396, 0.130), (0.375, 0.108), (0.33, 0.092), (0.17, 0.092), (0.14, 0.120), (0.115, 0.135), (0.095, 0.135)], 48, T)
        for k in range(10 if trieb else 0):          # Radbremsscheiben: Schrauben im Kranz
            a = k * math.pi / 5; bolzen(mb, M["schraube_dunkel"], 0.255 * math.cos(a), 0.255 * math.sin(a), s * (SPUR_I + 0.094), s, 0.016, 0.014)
        if trieb: add_lathe(mb, M["rost"], [(0.350, 0.094), (0.350, 0.104), (0.215, 0.104), (0.215, 0.094)], 40, T, smooth=False)
        cylinder(mb, M["drehgestell_grau"], (0, s * (SPUR_I + 0.13), 0), (0, s * 0.95, 0), 0.072, 20)
    cylinder(mb, M["drehgestell_grau"], (0, -0.70, 0), (0, 0.70, 0), 0.090, 24, caps=False)
    if not trieb:
        for y in (-0.42, 0.0, 0.42):          # drei Wellenbremsscheiben, innenbelüftet
            for o in (-0.055, 0.027): cylinder(mb, M["bremsscheibe"], (0, y + o, 0), (0, y + o + 0.028, 0), 0.305, 40)
            cylinder(mb, M["drehgestell"], (0, y - 0.03, 0), (0, y + 0.03, 0), 0.27, 24, caps=False); cylinder(mb, M["drehgestell_grau"], (0, y - 0.075, 0), (0, y + 0.075, 0), 0.135, 24)
    return mb


# ------------------------------------------------------------------ Rahmen
OBEN = [(1.584, 0.812), (0.960, 0.814), (0.868, 0.776), (0.791, 0.716), (0.746, 0.650), (0.685, 0.581), (0.630, 0.554), (0.0, 0.553)]
UNTEN = [(0.0, 0.318), (0.60, 0.322), (0.700, 0.345), (0.770, 0.390), (0.822, 0.472), (0.883, 0.562), (0.953, 0.628), (1.010, 0.643), (1.584, 0.648)]
STEG = [(1.102, 0.650), (1.048, 0.532), (1.020, 0.497), (0.950, 0.492), (0.885, 0.452), (0.800, 0.397), (0.700, 0.340), (0.72, 0.62), (0.95, 0.70), (1.05, 0.70)]


def _spiegeln(p): return [(-x, z) for x, z in p[::-1]]


def rahmen(M, trieb):
    mb = MeshBuilder(); G, H, D, K = M["drehgestell"], M["drehgestell_grau"], M["daempfer"], M["schraube_dunkel"]
    lang = Polygon(OBEN[:-1] + _spiegeln(OBEN[:-1]) + _spiegeln(UNTEN[1:]) + UNTEN[1:]).buffer(0)
    for s in (-1, 1):
        platte(mb, G, lang, s * 0.930, s * 1.090, r=0.025, fase=0.008)
        for e in (1, -1):
            sp = (lambda p: p) if e > 0 else _spiegeln
            platte(mb, G, sp(STEG), s * 0.945, s * 1.072, r=0.012); xa = e * A
            # Federteller, Federn, Federtöpfe
            add_box(mb, G, (0.286, 0.27, 0.026), (e * 1.517, s * 1.005, 0.641), r=0.008); feder(mb, M["feder"], e * 1.495, s * 1.0, 0.415, 0.628, 0.086, 0.0185, 4.6); add_lathe(mb, M["gummi"], [(0.050, 0.43), (0.050, 0.62)], 14, mat4(None, (e * 1.495, s * 1.0, 0)))
            feder(mb, M["feder"], e * 0.955, s * 1.0, 0.232, 0.494, 0.080, 0.0175, 5.6); add_lathe(mb, M["gummi"], [(0.046, 0.25), (0.046, 0.48)], 14, mat4(None, (e * 0.955, s * 1.0, 0)))
            # Achslagergehäuse: Tragschale mit zwei Federtöpfen, Deckel mit sechs Schrauben
            schale = Polygon(sp([(1.602, 0.415), (1.387, 0.418), (1.360, 0.330), (1.330, 0.560), (1.262, 0.590), (1.190, 0.590), (1.080, 0.536), (1.048, 0.440), (1.046, 0.232), (0.858, 0.232), (0.823, 0.180), (0.960, 0.148), (1.342, 0.154), (1.571, 0.243), (1.602, 0.330)])).buffer(0)
            platte(mb, H, schale, s * 0.925, s * 1.085, r=0.010, fase=0.008); platte(mb, H, sp([(1.411, 0.214), (1.077, 0.214), (1.077, 0.196), (1.411, 0.196)]), s * 1.080, s * 1.125)
            platte(mb, H, sp([(1.330, 0.545), (1.250, 0.578), (1.170, 0.566), (1.046, 0.528), (1.024, 0.505), (1.026, 0.404), (1.090, 0.395), (1.110, 0.45), (1.16, 0.53), (1.29, 0.53), (1.345, 0.46), (1.372, 0.40), (1.38, 0.45)]), s * 1.080, s * 1.150, r=0.006)
            stern = Point(xa, R).buffer(0.128, quad_segs=10)
            for k in range(6): a = math.radians(30 + 60 * k); stern = stern.union(Point(xa + 0.128 * math.cos(a), R + 0.128 * math.sin(a)).buffer(0.024, quad_segs=4))
            platte(mb, H, stern, s * 1.080, s * 1.172, r=0.004, fase=0.008); scheibe(mb, H, xa, R, s * 1.172, s, [(0.0, 0.034), (0.070, 0.034), (0.092, 0.028), (0.108, 0.010), (0.110, 0.0)], 32)
            for k in range(6): a = math.radians(30 + 60 * k); bolzen(mb, K, xa + 0.130 * math.cos(a), R + 0.130 * math.sin(a), s * 1.172, s, 0.014, 0.012)
            # senkrechter Anschlag über dem Lager
            add_box(mb, H, (0.092, 0.12, 0.05), (e * 1.218, s * 1.0, 0.622), r=0.006); add_lathe(mb, M["gummi"], [(0.0, 0.045), (0.040, 0.040), (0.048, 0.0)][::-1], 14, mat4(None, (e * 1.218, s * 1.0, 0.560)))
            add_box(mb, H, (0.128, 0.14, 0.018), (e * 1.218, s * 1.0, 0.565), r=0.004)
            # Öse zum Anheben an der Kröpfung
            oese = Point(e * 0.735, 0.722).buffer(0.052).union(Polygon(sp([(0.84, 0.70), (0.80, 0.765), (0.735, 0.774), (0.69, 0.70), (0.66, 0.56), (0.76, 0.60)]))).difference(Point(e * 0.735, 0.722).buffer(0.024)); platte(mb, G, oese, s * 0.965, s * 0.995)
            # Schläuche vom Achslager zum Rahmen (Erdung, Temperatur)
            tube(mb, M["gummi"], fillet_path([(e * 1.250, s * 1.185, 0.300), (e * 1.255, s * 1.185, 0.225), (e * 1.200, s * 1.19, 0.158), (e * 1.085, s * 1.19, 0.136), (e * 0.950, s * 1.18, 0.180), (e * 0.855, s * 1.16, 0.243), (e * 0.74, s * 1.12, 0.300), (e * 0.66, s * 1.08, 0.315)], 0.06, 5), 0.0125, 8); cylinder(mb, H, (e * 1.249, s * 1.185, 0.285), (e * 1.249, s * 1.185, 0.335), 0.019, 10)
        # Wippe des Lenkgestänges mit drei Zapfen
        wippe = Point(0.023, 0.416).buffer(0.082).union(Polygon([(0.105, 0.46), (0.135, 0.415), (0.105, 0.36), (-0.02, 0.296), (-0.075, 0.375), (-0.09, 0.42), (-0.05, 0.47), (0.01, 0.505)])); platte(mb, H, wippe.union(Point(-0.083, 0.500).buffer(0.052)).union(Point(0.131, 0.332).buffer(0.052)).buffer(0.012).buffer(-0.012), s * 1.105, s * 1.150, r=0.004)
        scheibe(mb, H, 0.023, 0.416, s * 1.150, s, [(0.0, 0.028), (0.040, 0.028), (0.044, 0.020), (0.052, 0.018), (0.058, 0.0)], 28); cylinder(mb, H, (0.023, s * 1.08, 0.416), (0.023, s * 1.12, 0.416), 0.075, 24)
        for k in range(4): a = math.radians(45 + 90 * k); bolzen(mb, K, 0.023 + 0.080 * math.cos(a), 0.416 + 0.080 * math.sin(a), s * 1.150, s, 0.011, 0.010)
        # Lenker nach vorn (I-Profil) mit Fortsatz für den Lenkdämpfer
        platte(mb, H, [(1.036, 0.415), (0.930, 0.413), (0.555, 0.381), (0.194, 0.372), (0.150, 0.390), (0.100, 0.384), (0.076, 0.340), (0.044, 0.303), (-0.010, 0.318), (-0.060, 0.350), (-0.080, 0.366), (-0.122, 0.372), (-0.140, 0.352), (-0.140, 0.338), (-0.085, 0.338), (-0.085, 0.288), (-0.140, 0.288), (-0.143, 0.262), (-0.120, 0.243), (-0.077, 0.249), (-0.047, 0.285), (-0.002, 0.268), (0.059, 0.252), (0.224, 0.294), (0.555, 0.329), (0.930, 0.346), (1.036, 0.366)], s * 1.160, s * 1.215, r=0.004)
        bau.sweep(mb, H, [(-0.006, -0.010), (0.006, -0.010), (0.006, 0.010), (-0.006, 0.010)], np.array([(1.00, s * 1.220, 0.390), (0.555, s * 1.220, 0.355), (0.24, s * 1.220, 0.334)]), smooth=False, caps=True)
        scheibe(mb, H, 0.131, 0.334, s * 1.215, s, [(0.0, 0.022), (0.030, 0.022), (0.034, 0.014), (0.046, 0.012), (0.050, 0.0)], 24); add_box(mb, H, (0.085, 0.085, 0.026), (1.052, s * 1.165, 0.424), r=0.005); add_box(mb, H, (0.085, 0.085, 0.026), (1.052, s * 1.165, 0.336), r=0.005); cylinder(mb, K, (1.052, s * 1.175, 0.312), (1.052, s * 1.175, 0.446), 0.017, 10)
        # Lenker nach hinten: breite, zum Achslager auslaufende Schwinge
        platte(mb, H, [(-0.030, 0.515), (-0.070, 0.552), (-0.150, 0.546), (-0.227, 0.540), (-0.330, 0.566), (-0.588, 0.564), (-0.888, 0.506), (-0.978, 0.457), (-0.978, 0.408), (-0.648, 0.430), (-0.227, 0.458), (-0.140, 0.460), (-0.075, 0.448), (-0.034, 0.470)], s * 1.150, s * 1.200, r=0.006)
        tube(mb, H, np.array([(-0.16, s * 1.200, 0.505), (-0.60, s * 1.200, 0.483), (-0.94, s * 1.198, 0.437)]), 0.026, 10); scheibe(mb, H, -0.083, 0.500, s * 1.200, s, [(0.0, 0.026), (0.030, 0.026), (0.034, 0.016), (0.044, 0.014), (0.050, 0.0)], 24)
        add_box(mb, H, (0.085, 0.085, 0.030), (-1.010, s * 1.160, 0.484), r=0.005); add_box(mb, H, (0.085, 0.085, 0.030), (-1.010, s * 1.160, 0.388), r=0.005); cylinder(mb, K, (-1.010, s * 1.172, 0.365), (-1.010, s * 1.172, 0.508), 0.017, 10)
        # Lenkdämpfer zwischen Fortsatz und Rahmenhalter
        cylinder(mb, D, (-0.100, s * 1.19, 0.313), (-0.190, s * 1.19, 0.331), 0.022, 14); cylinder(mb, D, (-0.181, s * 1.19, 0.331), (-0.335, s * 1.19, 0.342), 0.052, 24); cylinder(mb, D, (-0.325, s * 1.19, 0.341), (-0.415, s * 1.19, 0.350), 0.057, 24); cylinder(mb, M["stahl"], (-0.41, s * 1.19, 0.350), (-0.50, s * 1.19, 0.358), 0.019, 12)
        halt = Polygon([(-0.478, 0.423), (-0.683, 0.421), (-0.560, 0.318), (-0.500, 0.284), (-0.478, 0.300), (-0.505, 0.340), (-0.505, 0.385)]).difference(Polygon([(-0.585, 0.408), (-0.655, 0.406), (-0.585, 0.352)])); platte(mb, G, halt, s * 1.085, s * 1.200, r=0.003); cylinder(mb, K, (-0.493, s * 1.19, 0.300), (-0.493, s * 1.19, 0.420), 0.014, 10)
        # Schlingerdämpfer: Konsole am Rahmen, Dämpfer, Konsole an der Wiege
        platte(mb, H, [(0.397, 0.506), (0.397, 0.672), (0.376, 0.686), (0.240, 0.735), (0.160, 0.735), (0.146, 0.700), (0.222, 0.697), (0.222, 0.628), (0.146, 0.618), (0.158, 0.586), (0.231, 0.584), (0.231, 0.506)], s * 1.085, s * 1.205, r=0.004); add_box(mb, G, (0.122, 0.11, 0.11), (0.302, s * 1.10, 0.445), r=0.008)
        cylinder(mb, K, (0.180, s * 1.165, 0.575), (0.180, s * 1.165, 0.745), 0.016, 10); cylinder(mb, D, (0.20, s * 1.165, 0.664), (0.075, s * 1.165, 0.670), 0.028, 16); add_lathe(mb, D, [(0.028, 0.0), (0.050, 0.035), (0.050, 0.37)][::-1], 24, mat4(frame_from_axis([-1, 0, 0.045]), (0.085, s * 1.165, 0.6695)))
        cylinder(mb, D, (-0.284, s * 1.165, 0.6865), (-0.664, s * 1.165, 0.7035), 0.0595, 28); cylinder(mb, M["stahl"], (-0.655, s * 1.165, 0.703), (-0.88, s * 1.165, 0.7135), 0.021, 14); add_box(mb, H, (0.085, 0.060, 0.050), (-0.905, s * 1.165, 0.7145), r=0.008)
        platte(mb, H, [(-0.774, 0.905), (-1.043, 0.905), (-1.043, 0.850), (-0.994, 0.852), (-0.985, 0.655), (-0.904, 0.640), (-0.904, 0.688), (-0.965, 0.690), (-0.965, 0.745), (-0.904, 0.748), (-0.900, 0.805), (-0.846, 0.856), (-0.774, 0.850)], s * 1.110, s * 1.220, r=0.004); cylinder(mb, K, (-0.930, s * 1.165, 0.625), (-0.930, s * 1.165, 0.800), 0.015, 10)
        for x in (-0.80, -1.02): cylinder(mb, K, (x, s * 1.165, 0.826), (x, s * 1.165, 0.855), 0.013, 6)
        # Halteband um den vorderen Lenker, Typschild, Beschlag
        platte(mb, H, [(0.592, 0.549), (0.541, 0.550), (0.541, 0.285), (0.592, 0.285)], s * 1.222, s * 1.232, r=0.004); add_box(mb, H, (0.05, 0.14, 0.012), (0.566, s * 1.160, 0.545), r=0.003); add_box(mb, H, (0.05, 0.14, 0.012), (0.566, s * 1.160, 0.291), r=0.003)
        # Magnetschienenbremse (hochgezogen) mit Gliedern und Tragbügeln
        platte(mb, M["magnet"], [(0.641, 0.112), (0.575, 0.180), (-0.560, 0.180), (-0.625, 0.112), (-0.600, 0.078), (0.616, 0.078)], s * 0.715, s * 0.835, r=0.004); platte(mb, M["bremsscheibe"], [(0.560, 0.080), (-0.545, 0.080), (-0.530, 0.056), (0.545, 0.056)], s * 0.722, s * 0.828)
        for x in np.linspace(-0.43, 0.45, 9): add_box(mb, G, (0.010, 0.134, 0.108), (x, s * 0.775, 0.130), r=0.002)
        for x in (-0.36, 0.38): cylinder(mb, H, (x, s * 0.80, 0.17), (x, s * 0.86, 0.42), 0.022, 10); cylinder(mb, H, (x, s * 0.86, 0.30), (x, s * 0.86, 0.46), 0.040, 14)
        # Bremszylinder und Bremszangen am Rad
        for e in (1, -1): add_box(mb, G, (0.10, 0.20, 0.17), (e * 0.655, s * 0.60, 0.50), r=0.02); cylinder(mb, H, (e * 0.66, s * 0.53, 0.56), (e * 0.66, s * 0.70, 0.56), 0.078, 18)
    # Querverbindungen, Wiege (Neigetraverse) mit Pendeln, Drehzapfen und Stellantrieb
    for x in (-0.36, 0.36): cylinder(mb, G, (x, -0.95, 0.44), (x, 0.95, 0.44), 0.085, 20)
    add_box(mb, G, (0.60, 1.10, 0.09), (0.0, 0.0, 0.44), r=0.03); wiege = Polygon([(-0.98, 0.72), (-0.70, 0.62), (0.70, 0.62), (0.98, 0.72), (0.98, 0.83), (-0.98, 0.83)])
    bau.extrude_2d(mb, G, wiege, 0.44, bau.plane_map((-0.22, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    add_box(mb, G, (1.10, 0.10, 0.10), (-0.40, 0.98, 0.835), r=0.015); add_box(mb, G, (1.10, 0.10, 0.10), (-0.40, -0.98, 0.835), r=0.015)
    for s in (-1, 1):
        for x, z, r in ((-0.126, 0.778, 0.048), (-0.244, 0.761, 0.040)): scheibe(mb, H, x, z, s * 0.985, s, [(0.0, 0.052), (r * 0.30, 0.052), (r * 0.34, 0.045), (r * 0.8, 0.045), (r, 0.036), (r, 0.0)], 20)
        add_lathe(mb, M["gummi"], [(0.19, 0.545), (0.235, 0.565), (0.215, 0.590), (0.235, 0.615), (0.19, 0.635)][::-1], 28, mat4(None, (0.0, s * 0.72, 0)))
        cylinder(mb, H, (0.16, s * 0.86, 0.66), (0.16, s * 0.62, 1.02), 0.034, 12); cylinder(mb, H, (-0.16, s * 0.86, 0.66), (-0.16, s * 0.62, 1.02), 0.034, 12)
    cylinder(mb, D, (0.30, -0.62, 0.90), (0.30, 0.10, 0.96), 0.075, 20); cylinder(mb, M["stahl"], (0.30, 0.08, 0.958), (0.30, 0.48, 0.99), 0.034, 14); cylinder(mb, H, (0.0, 0.0, 0.42), (0.0, 0.0, 0.88), 0.13, 24)
    if trieb:
        # Achsgetriebe auf beiden Achsen, Gelenkwelle zur Wagenmitte hin (hier -x)
        for xa in (A, -A):
            add_lathe(mb, H, [(0.115, -0.17), (0.235, -0.13), (0.265, -0.04), (0.265, 0.06), (0.215, 0.14), (0.115, 0.17)][::-1], 32, mat4(rot_x(-math.pi / 2), (xa, 0.0, R))); add_box(mb, H, (0.44, 0.22, 0.20), (xa - 0.12, 0.0, R + 0.01), r=0.04)
            cylinder(mb, H, (xa - 0.30, 0.0, R + 0.01), (xa - 0.38, 0.0, R + 0.01), 0.085, 18); cylinder(mb, K, (xa - 0.37, 0, R + 0.01), (xa - 0.40, 0, R + 0.01), 0.105, 20); cylinder(mb, H, (xa, 0.16, R + 0.05), (xa - 0.30, 0.34, 0.56), 0.030, 10)
        cylinder(mb, M["stahl"], (A - 0.40, 0, R + 0.01), (-A + 0.30, 0, R + 0.01), 0.055, 18)
    else:
        # Bahnräumer und Sandrohre am führenden Ende
        for s in (-1, 1):
            platte(mb, G, [(1.765, 0.820), (1.655, 0.820), (1.655, 0.300), (1.610, 0.160), (1.690, 0.112), (1.735, 0.150), (1.752, 0.270)], s * 0.720, s * 0.752, r=0.006); add_box(mb, G, (0.022, 0.20, 0.56), (1.752, s * 0.80, 0.54), r=0.006); add_box(mb, G, (0.10, 0.34, 0.05), (1.62, s * 0.88, 0.79), r=0.008)
            tube(mb, M["gummi"], fillet_path([(1.60, s * 0.77, 0.78), (1.66, s * 0.77, 0.45), (1.66, s * 0.76, 0.22), (1.56, s * 0.755, 0.075)], 0.10, 6), 0.021, 10)
        add_box(mb, G, (0.10, 1.90, 0.10), (1.61, 0, 0.745), r=0.012)
        for xa in (A, -A):
            for y in (-0.42, 0.0, 0.42): b = xa - (0.36 if xa > 0 else -0.36); add_box(mb, G, (0.24, 0.10, 0.10), (b, y, 0.50), r=0.02); add_box(mb, H, (0.22, 0.16, 0.045), (xa - (0.19 if xa > 0 else -0.19), y, R + 0.02), r=0.01)
    return mb


def baue_drehgestelle(M, wagen_parent, name_nr, coll=None, netze=None, schilder=None):
    """Zwei Drehgestelle eines Wagens (außen, innen). name_nr = (Nummer außen, Nummer innen). netze: Zwischenspeicher."""
    netze = netze if netze is not None else {}; out = []
    if not netze:
        for k in ("lauf", "trieb"):
            mb = rahmen(M, k == "trieb"); schilder.drehgestell(mb) if schilder else None; netze[k] = mb.mesh(f"DG_{k}"); netze["rad_" + k] = radsatz(M, k == "trieb").mesh(f"Radsatz_{k}")
    for (k, s, rot), nr in zip((("lauf", MA.S_DZ[1], 0.0), ("trieb", MA.S_DZ[0], math.pi)), name_nr):
        o = bau.new_object(f"DG{nr}", netze[k], coll, wagen_parent); o.location = (MA.x(s), 0, 0); o.rotation_euler = (0, 0, rot); o["art"] = "Triebdrehgestell" if k == "trieb" else "Laufdrehgestell"; o["achsstand"] = MA.ACHSSTAND
        for i, xa in enumerate((A, -A)):
            r = bau.new_object(f"DG{nr}_Radsatz{i + 1}", netze["rad_" + k], coll, o); r.location = (xa, 0, R); r["radius"] = R
        out.append(o)
    return out
