"""Unterseite des VT 650: Behälter und Kästen zwischen den Drehgestellen, Radkästen, Sandkästen, Motoranlage unter den Führerständen.
Lagen und Höhen aus der Stadler-Seitenansicht; Tiefe der Kästen, Unterseiten und Motorblock sind angenommen. Die Anlage ist wie im
Original doppelt vorhanden: Die Seite y < 0 wird gebaut und um 180 Grad gedreht wiederholt."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen650 as FL
import bau
import masse650 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rot_x, rot_y, fillet_path, plane_map, extrude_2d, rrect
from flaechen650 import GB
from wagen import region
from drehgestell612 import platte, bolzen, scheibe
from wagen650 import S_

DREH = np.diag([-1.0, -1.0, 1.0, 1.0])


def _oval(mb, M, x, z, y, b=0.080, h=0.064):
    """Ovale Öffnung mit Rand (Füllstandsanzeige der Behälter)."""
    t = np.linspace(0, 2 * math.pi, 25)[:-1]; g = Polygon([(x + b * math.cos(a), z + h * math.sin(a)) for a in t]); pm = plane_map((0, y, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)); extrude_2d(mb, M["unterflur_dunkel"], g.difference(g.buffer(-0.010)), 0.006, pm); extrude_2d(mb, M["nische"], g.buffer(-0.010), 0.001, pm)


def _kasten(mb, M, x0, x1, z0, z1, mat="unterflur_dunkel", y0=-1.225, y1=-0.36, r=0.010): add_box(mb, M[mat], (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r=r)


def _griff(mb, M, x0, x1, z, y):
    tube(mb, M["hahn"], fillet_path([(x0, y, z), (x0, y - 0.024, z), (x1, y - 0.024, z), (x1, y, z)], 0.012, 3), 0.0055, 7)


def mitte(M, sch=None):
    """Geräte zwischen den Drehgestellen auf der Seite y < 0."""
    mb = MeshBuilder(); D, U = M["unterflur_dunkel"], M["unterflur"]; Y = -1.225
    _kasten(mb, M, -5.060, -3.475, 0.195, 0.430, "tank"); _kasten(mb, M, -4.223, -3.862, 0.165, 0.200, "tank", -1.05, -0.60); _oval(mb, M, -4.042, 0.295, Y); add_box(mb, D, (0.012, 0.010, 0.230), (-4.590, Y - 0.002, 0.312)); platte(mb, M["tank"], [(-5.060, 0.200), (-4.900, 0.200), (-4.945, 0.330), (-5.060, 0.330)], Y, Y - 0.006, fase=0)
    _kasten(mb, M, -3.462, -2.940, 0.205, 0.420, y0=-1.200); [add_box(mb, U, (0.055, 0.006, 0.070), (x, -1.203, 0.390)) for x in (-3.400, -3.005)]; add_box(mb, U, (0.500, 0.006, 0.012), (-3.200, -1.203, 0.366)); add_lathe(mb, M["hahn"], [(0.0, 0.200), (0.024, 0.200), (0.030, 0.188), (0.050, 0.186)], 14, mat4(rot_x(math.pi), (-3.216, -1.0, 0.380)))
    for z in (0.250, 0.375): _kasten(mb, M, -2.850, -2.650, z - 0.045, z + 0.045, "drehgestell_grau", -1.160, -0.90, 0.020); cylinder(mb, M["schraube"], (-2.790, -1.175, z), (-2.790, -1.160, z), 0.022, 10)
    _kasten(mb, M, -2.650, -1.503, 0.165, 0.400, "tank", -1.235, -0.42, 0.012); add_box(mb, D, (1.130, 0.004, 0.008), (-2.076, -1.236, 0.360)); add_box(mb, D, (1.147, 0.780, 0.014), (-2.076, -0.830, 0.408), r=0.003); [_griff(mb, M, x - 0.062, x + 0.062, 0.278, -1.235) for x in (-2.350, -1.805)]
    _kasten(mb, M, -1.403, -0.748, 0.210, 0.415, "unterflur", -1.190); _kasten(mb, M, -1.270, -0.881, 0.165, 0.212, "unterflur", -1.05, -0.50); [add_box(mb, D, (0.034, 0.012, 0.215), (x, -1.194, 0.312), r=0.003) for x in (-1.386, -0.765)]; add_box(mb, U, (0.600, 0.006, 0.010), (-1.075, -1.193, 0.226))
    for x in np.linspace(-1.30, -0.85, 9): add_box(mb, D, (0.016, 0.050, 0.030), (x, -1.150, 0.418))
    _kasten(mb, M, -0.678, 0.700, 0.192, 0.420, y0=-1.215); add_box(mb, U, (1.370, 0.008, 0.012), (0.011, -1.217, 0.392)); [add_box(mb, U, (0.030, 0.014, 0.225), (x, -1.216, 0.305), r=0.003) for x in (-0.660, 0.682)]; [bolzen(mb, M["schraube"], x, 0.185, -1.10, -1, 0.012, 0.010) for x in (-0.64, 0.33, 0.66)]
    for x, z in ((0.932, 0.345), (1.271, 0.345), (2.385, 0.342), (2.720, 0.342)):          # Druckluftbehälter quer
        prof = [(0.0, 1.190), (0.060, 1.186), (0.110, 1.170), (0.140, 1.145), (0.153, 1.110), (0.153, 0.420), (0.140, 0.385), (0.0, 0.350)]; add_lathe(mb, M["druckluft"], prof, 28, mat4(rot_x(math.pi / 2), (x, 0, z))); add_lathe(mb, M["schraube"], [(0.0, 1.215), (0.016, 1.215), (0.020, 1.205), (0.024, 1.186)], 8, mat4(rot_x(math.pi / 2), (x, 0, z))); add_lathe(mb, M["hahn"], [(0.0, 0.176), (0.014, 0.176), (0.020, 0.168), (0.045, 0.165)], 12, mat4(rot_x(math.pi), (x, -0.80, z)))
        for y in (-1.04, -0.55): cylinder(mb, M["drehgestell_grau"], (x, y - 0.018, z), (x, y + 0.018, z), 0.1555, 28)
    for a, b, z in ((0.932, 1.271, 0.345), (2.385, 2.720, 0.342)): tube(mb, M["schraube"], np.array([(a, -1.210, z), (b, -1.210, z)]), 0.007, 7)
    _kasten(mb, M, 1.500, 2.157, 0.215, 0.415, "unterflur", -1.190); [add_box(mb, D, (0.030, 0.012, 0.225), (x, -1.194, 0.312), r=0.003) for x in (1.516, 2.140)]; _kasten(mb, M, 1.535, 2.680, 0.163, 0.196, y0=-0.95, y1=-0.45, r=0.006)
    _kasten(mb, M, 2.967, 3.485, 0.200, 0.420, y0=-1.200); [add_box(mb, U, (0.055, 0.006, 0.070), (x, -1.203, 0.390)) for x in (3.030, 3.425)]; scheibe(mb, M["hahn"], 3.212, 0.222, -1.200, -1, [(0.0, 0.010), (0.014, 0.008), (0.018, 0.0)], 12)
    _kasten(mb, M, 3.498, 4.945, 0.195, 0.430, "tank"); _oval(mb, M, 4.070, 0.290, Y); _oval(mb, M, 4.748, 0.290, Y); _kasten(mb, M, 3.888, 4.252, 0.165, 0.200, "tank", -1.05, -0.60); add_box(mb, D, (0.012, 0.010, 0.230), (4.602, Y - 0.002, 0.312))
    add_box(mb, M["trog"], (9.90, 0.420, 0.080), (0, -0.10, 0.385), r=0.004); [tube(mb, M["schraube"], np.array([(-5.0, y, z), (5.0, y, z)]), 0.013, 6) for y, z in ((-0.335, 0.300), (-0.300, 0.330), (-0.335, 0.350))]; return mb


def _bahn(mb, mat, pts, b):
    """Dunkle Unterseite quer unter dem Wagen entlang der Punkte (x, z), sichtbar von unten."""
    for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
        P = np.array([(xa, -b(za), za), (xa, b(za), za), (xb, b(zb), zb), (xb, -b(zb), zb)]); n = np.cross(P[1] - P[0], P[2] - P[0]); n = n if n[2] < 0 or (abs(n[2]) < 1e-9 and n[0] * (xa + 0.001) > 0) else -n; mb.add(P, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1)))


def ende(M):
    """Wagenende bei +x: Radkasten, Sandkästen, Träger, Motor mit Getriebe, Kühler hinter dem Gitter, Rahmen unter der Kopfschürze."""
    mb = MeshBuilder(); D, G, O = M["unterflur_dunkel"], M["drehgestell"], M["motorblock"]; b = lambda z: MA.B - 0.060; _bahn(mb, D, [(0.0, 0.432), (6.935, 0.432)], b)
    P = np.array([(6.935, -b(0.432), 0.432), (6.935, b(0.432), 0.432), (6.935, b(0.900), 0.900), (6.935, -b(0.900), 0.900)]); mb.add(P, [(0, 1, 2, 3)], D, flip_to=np.tile([1.0, 0, 0], (4, 1))); _bahn(mb, D, [(6.935, 0.900), (10.140, 0.900)], b); _bahn(mb, D, [(10.140, 1.080), (12.0, 1.080)], lambda z: 1.28); P = np.array([(10.140, -1.36, 0.900), (10.140, 1.36, 0.900), (10.140, 1.36, 1.080), (10.140, -1.36, 1.080)]); mb.add(P, [(0, 1, 2, 3)], D, flip_to=np.tile([1.0, 0, 0], (4, 1)))
    for s in (1, -1):
        region(mb, S_[s], box(6.935, 0.40, 10.150, 0.905).intersection(Polygon([(6.93, 0.500), (8.010, 0.662), (10.10, 0.662), (10.19, 0.560), (10.19, 0.91), (6.93, 0.91)])), D, np.array([FL.X_RUND - 0.0025, FL.X_RUND + 0.0025]), GB, off=-0.030, innen=True)
        # Träger der Luftfeder am Kasten, Sandkasten mit Hebel, Halter
        c = MA.DREHZAPFEN; platte(mb, G, [(c - .312, .720), (c + .312, .720), (c + .312, .632), (c + .290, .606), (c + .255, .592), (c - .255, .592), (c - .290, .606), (c - .312, .632)], s * .800, s * 1.140, fase=.006); add_box(mb, G, (.180, 1.900, .160), (c, 0, .800), r=.01); add_box(mb, G, (.260, .260, .110), (c, 0, .800), r=.02)
        platte(mb, G, [(9.735, .712), (9.735, .540), (9.840, .484), (9.985, .484), (9.985, .712)], s * 1.080, s * 1.310, fase=.008); add_box(mb, M["nische"], (.026, .004, .088), (9.868, s * 1.3115, .630), r=.0); add_box(mb, M["hahn"], (.030, .012, .100), (9.868, s * 1.316, .665), r=.004); add_box(mb, G, (.120, .160, .022), (9.860, s * 1.160, .474), r=.003); cylinder(mb, M["drehgestell_grau"], (9.860, s * 1.160, .380), (9.860, s * 1.160, .474), .025, 14); cylinder(mb, M["drehgestell_grau"], (9.860, s * 1.160, .348), (9.860, s * 1.160, .384), .029, 6)
        tube(mb, M["gummi"], fillet_path([(9.860, s * 1.160, .360), (9.860, s * 1.150, .300), (9.920, s * 1.140, .268), (10.180, s * 1.120, .268), (10.270, s * 1.040, .240)], .05), .0165, 9)
        platte(mb, G, [(9.760, .655), (9.800, .655), (9.960, .420), (9.960, .300), (9.930, .270)], s * .880, s * .892, fase=0); add_box(mb, G, (.012, .260, .200), (9.968, s * .880, .350), r=.003)
        for x in (8.300, 9.360): add_box(mb, D, (.200, .080, .070), (x, s * 1.280, .690), r=.008)
        add_box(mb, M["hahn"], (.100, .030, .085), (8.300, s * 1.336, .640), r=.004)          # Kasten der Bremsanzeige
    # Motoranlage: Dieselmotor längs, Automatikgetriebe, Kühler hinter dem Gitter (y < 0), Abgasrohr nach oben (y > 0)
    add_box(mb, O, (1.060, .620, .560), (11.020, .060, .690), r=.030); add_box(mb, O, (1.020, .420, .150), (11.020, .060, .345), r=.030); add_box(mb, M["druckluft"], (.900, .200, .110), (11.020, .060, 1.010), r=.020); [cylinder(mb, M["druckluft"], (10.62 + .16 * i, -.270, .860), (10.62 + .16 * i, -.180, .980), .040, 10) for i in range(6)]
    cylinder(mb, O, (10.490, .060, .560), (10.390, .060, .560), .260, 24); add_box(mb, O, (.420, .460, .420), (10.250, .040, .555), r=.050); cylinder(mb, M["drehgestell_grau"], (10.110, 0, .480), (10.040, 0, .480), .080, 16); [add_box(mb, O, (.030, .500, .430), (x, .040, .555), r=.004) for x in (10.120, 10.360)]
    add_box(mb, M["lamelle"], (1.060, .070, .500), (11.230, -1.000, .700), r=.004); add_box(mb, G, (1.120, .040, .040), (11.230, -1.030, .455)); add_box(mb, G, (1.120, .110, .040), (11.230, -1.000, .960)); [add_box(mb, G, (.040, .110, .540), (x, -1.000, .700)) for x in (10.690, 11.770)]; cylinder(mb, M["daempfer_dunkel"], (11.230, -.930, .690), (11.230, -.860, .690), .230, 24)
    tube(mb, M["auspuff"], fillet_path([(10.700, .400, .820), (10.450, .640, .820), (10.268, .860, .860), (10.268, .960, 1.075)], .12, 5), .055, 14); tube(mb, M["schlauch"], fillet_path([(11.300, -.950, .900), (11.400, -.700, .980), (11.500, -.300, .900), (11.540, .000, .820)], .12, 5), .035, 10)
    # Rahmen unter der Kopfschürze, PZB-Magnet rechts
    add_box(mb, D, (1.170, 1.700, .050), (11.260, 0, .262), r=.010); add_box(mb, G, (1.280, .060, .026), (11.180, -1.080, .222), r=.004); add_box(mb, G, (1.280, .060, .026), (11.180, 1.080, .222), r=.004); [add_box(mb, G, (.045, 2.150, .040), (x, 0, .235), r=.004) for x in (10.660, 11.240, 11.810)]; [add_box(mb, G, (.030, .030, .100), (x, s * 1.060, .290), r=.003) for x in (10.700, 11.300, 11.780) for s in (1, -1)]
    add_box(mb, M["magnet"], (.480, .140, .095), (10.400, -1.215, .248), r=.014); add_box(mb, M["drehgestell_grau"], (.200, .120, .030), (10.500, -1.180, .308), r=.004); [bolzen(mb, M["schraube"], x, .285, -1.180 - .060, -1, .010, .008) for x in (10.470, 10.560)]; add_box(mb, G, (.060, .060, .200), (10.500, -1.120, .400), r=.004); add_box(mb, G, (.110, 2.000, .060), (10.180, 0, .330), r=.008); [add_box(mb, G, (.080, .050, .560), (10.180, s * .960, .600), r=.004) for s in (1, -1)]
    for y in (-.62, .62): add_box(mb, G, (1.900, .070, .140), (11.050, y, .985), r=.006)
    return mb


def baue_unterflur(mbs, M, sch=None):
    mb = mbs["unterflur"]
    for t in (mitte(M, sch), ende(M)): mb.extend(t); mb.extend(t, DREH)
