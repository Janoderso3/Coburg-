"""Drehgestell SF4 der BR 193 nach der Seiten- und Grundrisszeichnung im Siemens-Datenblatt: gekröpfter Kastenrahmen, Schraubenfedern
der Achslager, Flexicoil-Federn, Schlinger- und Senkrechtdämpfer, Radsatzlenker, Radscheibenbremse, Fahrmotoren, Schienenräumer.
Lokale Koordinaten: Drehzapfen auf Schienenoberkante; das Drehgestell ist punktsymmetrisch."""
import math
import bpy
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import flaechen193          # noqa: F401  setzt die Suchpfade
import bau
import masse193 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, fillet_path, mat4, rot_x, rot_y, rot_z, tube
from drehgestell612 import bolzen, feder, platte, scheibe
from flaechen612 import glatt
from kupplung193 import glatt3
from raumhc import quader

A, R = MA.RADSTAND / 2, MA.R_RAD
SI = 0.680
YI, YA = 0.900, 1.209                                  # Rahmenlängsträger innen, außen
X_ = lambda u: (u - 716) / 273.3                       # Zeichnungspunkte der Seitenansicht
Z_ = lambda v: 0.625 + (232 - v) / 273.3


def radsatz(M):
    """Radsatz um die Achsmitte: Lauffläche blank, Radbremsscheiben mit 18 Bohrungen, Achswelle."""
    mb = MeshBuilder(); k = R - 0.385
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0)); add_lathe(mb, M["rad"], [(0.110, -0.03), (0.140, -0.03), (0.150, 0.0), (0.180, 0.014), (0.330, 0.016), (0.525, 0.012), (0.560, 0.0)], 48, T, frei=True)
        add_lathe(mb, M["lauf"], [(0.560, 0.0)] + [(r + k, z) for r, z in ((0.4035, 0.0), (0.411, 0.008), (0.4135, 0.016), (0.4105, 0.024), (0.3965, 0.031), (0.389, 0.040), (0.3865, 0.065), (0.385, 0.095), (0.3815, 0.128), (0.3765, 0.135))][::1] + [(0.568, 0.135)], 64, T); add_lathe(mb, M["rad"], [(0.568, 0.135), (0.562, 0.128), (0.556, 0.112), (0.545, 0.106)], 48, T, frei=True)
        add_lathe(mb, M["bremsscheibe"], [(0.545, 0.106), (0.543, 0.124), (0.315, 0.124), (0.312, 0.106)], 56, T); add_lathe(mb, M["rad"], [(0.312, 0.106), (0.255, 0.102), (0.200, 0.116), (0.180, 0.150), (0.160, 0.156), (0.110, 0.156)], 40, T)
        for j in range(18): a = (j + 0.5) * math.pi / 9; c, q = 0.475 * math.cos(a), 0.475 * math.sin(a); scheibe(mb, M["nische"], c, q, s * (SI + 0.1242), s, [(0.0, 0.0006), (0.0125, 0.0006)], 10, smooth=False)
        for a in (0.62, 0.62 + math.pi): c, q = math.cos(a), math.sin(a); add_box(mb, M["weiss"], (0.060, 0.0015, 0.016), (0.590 * c, s * (SI + 0.1355), 0.590 * q), rot=rot_y(-a))
    cylinder(mb, M["dg"], (0, -0.70, 0), (0, 0.70, 0), 0.098, 20, caps=False); cylinder(mb, M["rad"], (0, -0.50, 0), (0, 0.10, 0), 0.165, 24); return mb


# ================================================================== Rahmen
_OBEN = [(62, 105), (180, 97), (300, 91), (420, 78), (490, 70), (512, 73), (548, 118), (585, 166), (612, 181), (640, 185), (792, 185), (822, 181), (850, 166), (890, 116), (922, 73), (944, 70), (1010, 78), (1130, 91), (1250, 97), (1372, 105)]
_UNTEN = [(62, 150), (425, 150), (462, 160), (490, 190), (500, 225), (506, 262), (520, 284), (545, 292), (888, 292), (912, 284), (926, 262), (934, 225), (944, 190), (972, 160), (1008, 150), (1372, 150)]


def _umriss(): o = np.array([(X_(u), Z_(v)) for u, v in _OBEN]); u = np.array([(X_(a), Z_(b)) for a, b in _UNTEN]); return Polygon(np.vstack([o, u[::-1]])).buffer(0)


def rahmenseite(mb, M, s):
    """Längsträger: Kastenprofil mit überstehenden Gurten."""
    G = M["dg"]; g = _umriss(); w = g.buffer(-0.010, join_style=2); platte(mb, G, w, s * (YI + 0.006), s * (YA - 0.014), fase=0.0); gurt = g.difference(g.buffer(-0.014, join_style=2)); platte(mb, G, gurt, s * YI, s * YA, fase=0.0)
    for x in (X_(245), X_(390), X_(1045), X_(1190)): quader(mb, G, (x - 0.006, x + 0.006), (s * (YA - 0.016), s * (YA - 0.002)), (Z_(148), Z_(92)), r=0.0)          # Schweißnähte der Stege
    x0 = X_(716); platte(mb, G, [(X_(622), Z_(184)), (X_(622), Z_(168)), (X_(680), Z_(158)), (X_(752), Z_(158)), (X_(812), Z_(168)), (X_(812), Z_(184))], s * 0.780, s * 1.340, fase=0.0)          # Federteller
    platte(mb, G, [(X_(628), Z_(150)), (X_(640), Z_(130)), (X_(806), Z_(130)), (X_(812), Z_(140)), (X_(770), Z_(162)), (X_(664), Z_(162))], s * 1.325, s * 1.340, fase=0.0)
    for x in (X_(300), X_(1126)): quader(mb, G, (x - 0.115, x + 0.115), (s * (YA - 0.02), s * (YA + 0.012)), (Z_(148), Z_(140)), r=0.0)


def achslager(mb, M, e, s):
    """Achslagergehäuse mit Deckel, zwei Schraubenfedern, Senkrechtdämpfer und Lenker zum Rahmen. e = +1 vorn, -1 hinten."""
    G, D = M["dg"], M["daempfer_dunkel"]; x = e * A; y = s * 1.105; platte(mb, G, unary_union([Point(x, R).buffer(0.170, quad_segs=10), box(x - 0.115, R, x + 0.115, 0.800)]), s * 0.985, s * 1.215, fase=0.012); fl = Polygon([(x - 0.440, 0.690), (x - 0.420, 0.724), (x + 0.420, 0.724), (x + 0.440, 0.690), (x + 0.330, 0.560), (x + 0.150, 0.500), (x - 0.150, 0.500), (x - 0.330, 0.560)]); platte(mb, G, fl, s * 1.010, s * 1.190, fase=0.010)
    scheibe(mb, G, x, R, s * 1.213, s, [(0.0, 0.052), (0.062, 0.052), (0.070, 0.044), (0.074, 0.030), (0.140, 0.026), (0.152, 0.016), (0.154, 0.0)], 36); [bolzen(mb, M["schraube"], x + 0.122 * math.cos(a), R + 0.122 * math.sin(a), s * 1.238, s, 0.012, 0.010) for a in np.arange(6) * math.pi / 3 + 0.5]; scheibe(mb, M["messing"], x, R, s * 1.265, s, [(0.0, 0.008), (0.020, 0.007), (0.024, 0.0)], 14)
    for d in (-0.274, 0.274): feder(mb, M["federn"], x + d, y, 0.724, 0.918, 0.108, 0.0165, 4.2); cylinder(mb, G, (x + d, y, 0.722), (x + d, y, 0.734), 0.136, 22); cylinder(mb, G, (x + d, y, 0.908), (x + d, y, 0.922), 0.136, 22); cylinder(mb, M["nische"], (x + d, y, 0.73), (x + d, y, 0.91), 0.075, 14)
    # Senkrechtdämpfer vor dem Lager
    yd = s * 1.275; cylinder(mb, D, (x, yd, 0.905), (x, yd, 1.120), 0.043, 18); cylinder(mb, M["schraube"], (x, yd, 0.780), (x, yd, 0.910), 0.021, 12); cylinder(mb, D, (x, yd, 0.825), (x, yd, 0.915), 0.050, 18)
    for z in (0.785, 1.130): cylinder(mb, G, (x - 0.062, yd, z), (x + 0.062, yd, z), 0.022, 12); [add_box(mb, G, (0.026, 0.075, 0.070), (x + q * 0.052, s * 1.250, z), r=0.006) for q in (-1, 1)]; [cylinder(mb, M["messing"], (x + q * 0.066, yd, z), (x + q * 0.082, yd, z), 0.014, 6) for q in (-1, 1)]
    # Lenker vom Lager zur Rahmenmitte
    xa, xb = x - e * 0.230, x - e * 0.640; cylinder(mb, G, (xa, y, R), (xb, y, R), 0.028, 14); [cylinder(mb, G, (q, y - 0.062, R), (q, y + 0.062, R), 0.050, 18) for q in (xa, xb)]; add_box(mb, G, (0.090, 0.150, 0.120), (xb - e * 0.045, y, R), r=0.010); [cylinder(mb, M["messing"], (q, s * 1.160, R), (q, s * 1.182, R), 0.018, 6) for q in (xa, xb)]
    platte(mb, G, [(x - 0.090, 0.870), (x + 0.090, 0.870), (x + 0.120, 0.930), (x - 0.120, 0.930)], s * 1.190, s * 1.215, fase=0.0)


def federn_daempfer(mb, M, s):
    """Flexicoil-Federn, Schlingerdämpfer und Senkrechtdämpfer zum Kasten. Auf der Seite s liegt der Schlingerdämpfer bei x * -s."""
    G, D = M["dg"], M["daempfer_dunkel"]
    for y in (0.899, 1.194): feder(mb, M["federn"], 0.0, s * y, 0.905, 1.010, 0.106, 0.0225, 1.6) if False else feder(mb, M["federn"], 0.0, s * y, 0.880, 1.400, 0.106, 0.0225, 8.0); cylinder(mb, G, (0, s * y, 0.862), (0, s * y, 0.884), 0.134, 24); cylinder(mb, G, (0, s * y, 1.396), (0, s * y, 1.440), 0.138, 24); cylinder(mb, M["nische"], (0, s * y, 0.88), (0, s * y, 1.40), 0.080, 14)
    d = -s; y = s * 1.405; a, b = np.array([d * -0.105, y - s * 0.02, 0.690]), np.array([d * 0.800, y + s * 0.030, 0.775]); q = b - a; m = lambda t: a + q * t; cylinder(mb, D, m(0.06), m(0.36), 0.050, 20); cylinder(mb, M["daempfer"], m(0.34), m(0.73), 0.057, 20); cylinder(mb, M["schraube"], m(0.72), m(0.90), 0.022, 12)
    for p in (a, b): cylinder(mb, G, p - [0, 0, 0.055], p + [0, 0, 0.055], 0.036, 16); [cylinder(mb, M["messing"], p + [0, 0, v * 0.058], p + [0, 0, v * 0.078], 0.017, 6) for v in (-1, 1)]
    add_box(mb, G, (0.110, 0.200, 0.030), (a[0], s * 1.310, 0.615), r=0.006); add_box(mb, G, (0.110, 0.200, 0.030), (a[0], s * 1.310, 0.765), r=0.006); add_box(mb, G, (0.100, 0.080, 0.330), (b[0] + d * 0.03, s * 1.390, 0.930), r=0.010); add_box(mb, G, (0.180, 0.180, 0.030), (b[0] + d * 0.02, s * 1.380, 1.088), r=0.006)
    x = d * -0.322; yv = s * 1.400; cylinder(mb, D, (x, yv, 0.600), (x, yv, 0.930), 0.044, 18); cylinder(mb, D, (x, yv, 0.430), (x, yv, 0.640), 0.036, 18); cylinder(mb, M["schraube"], (x, yv, 0.92), (x, yv, 1.00), 0.018, 10)
    for z in (0.425, 0.985): cylinder(mb, G, (x - 0.062, yv, z), (x + 0.062, yv, z), 0.020, 12); [add_box(mb, G, (0.024, 0.130, 0.070), (x + v * 0.052, s * 1.365, z), r=0.006) for v in (-1, 1)]
    add_box(mb, G, (0.150, 0.170, 0.040), (x, s * 1.285, 0.425), r=0.006)


def stirnseite(mb, M, e):
    """Kopfträger mit Schienenräumern, Sandrohren und Leitungen am Ende e."""
    G = M["dg"]; x0, x1 = X_(1310), X_(1372); quader(mb, G, tuple(sorted((e * x0, e * x1))), (-YA, YA), (Z_(150), Z_(105)), r=0.006); quader(mb, G, tuple(sorted((e * (x0 - 0.02), e * (x1 + 0.012)))), (-YA - 0.01, YA + 0.01), (Z_(105) - 0.002, Z_(105) + 0.010), r=0.0)
    for y in np.linspace(-1.05, 1.05, 11): cylinder(mb, M["schraube"], (e * (x1 + 0.000), y, 0.985), (e * (x1 + 0.014), y, 0.985), 0.014, 6)
    for s in (1, -1):
        p = Polygon([(e * x0, Z_(150)), (e * x1, Z_(150)), (e * x1, Z_(300)), (e * (x1 - 0.030), Z_(345)), (e * (x0 + 0.045), Z_(345)), (e * (x0 + 0.010), Z_(300))]).buffer(0); platte(mb, G, p, s * 0.690, s * 0.800, fase=0.006)
        quader(mb, M["raeumer_rost"], tuple(sorted((e * (x0 + 0.03), e * (x1 + 0.03)))), (s * 0.660, s * 0.830), (0.070, 0.215), r=0.004); quader(mb, G, tuple(sorted((e * (x0 + 0.01), e * (x1 + 0.055)))), (s * 0.690, s * 0.800), (0.190, 0.245), r=0.004); [bolzen(mb, M["schraube"], e * x, 0.215, s * 0.800, s, 0.015, 0.012) for x in (x0 + 0.05, x1 - 0.02)]
        # Sandrohr mit kupferner Düse vor dem Rad
        xs = e * (A + 0.690); tube(mb, M["schlauch"], glatt3([(e * (A + 0.560), s * 1.060, 1.020), (e * (A + 0.640), s * 1.020, 0.780), (xs, s * 0.900, 0.480), (e * (A + 0.640), s * 0.780, 0.240)], 5), 0.022, 9); tube(mb, M["kupfer"], np.array([(e * (A + 0.645), s * 0.785, 0.250), (e * (A + 0.570), s * 0.755, 0.110)]), 0.019, 10)
        tube(mb, M["kabel"], glatt3([(e * (A + 0.52), s * 1.225, 0.985), (e * (A + 0.30), s * 1.235, 0.950), (e * (A + 0.20), s * 1.262, 0.800), (e * (A + 0.06), s * 1.285, 0.690)], 5), 0.0085, 6)
        cylinder(mb, M["schraube_dunkel"], (e * (x1 - 0.02), s * 1.10, 1.09), (e * (x1 - 0.02), s * 1.10, 1.16), 0.050, 16)


def bremse(mb, M, e, s):
    """Zangenbremse innen und außen am Rad."""
    G = M["dg"]; x = e * (A - 0.500); y = s * (SI + 0.068)
    for v in (-1, 1): add_box(mb, G, (0.300, 0.030, 0.050), (x + e * 0.080, y + v * 0.105, 0.625), r=0.010, rot=rot_z(-e * v * 0.06)); add_box(mb, M["nische"], (0.110, 0.028, 0.230), (x + e * 0.185, y + v * 0.082, 0.625), r=0.012)
    add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.10), (0.085, 0.095), (0.092, 0.080), (0.092, -0.080), (0.080, -0.095), (0.0, -0.10)], 22, mat4(rot_x(math.pi / 2), (x - e * 0.110, y, 0.640))); add_box(mb, G, (0.170, 0.190, 0.120), (x - e * 0.030, y, 0.640), r=0.020); add_box(mb, G, (0.200, 0.120, 0.160), (x - e * 0.140, y, 0.800), r=0.014)


def antrieb(mb, M, e):
    """Fahrmotor mit Getriebekasten, von unten sichtbar; punktsymmetrisch angeordnet."""
    G, T = M["dg"], M["motor"]; s = e; xm = e * (A - 0.560); cylinder(mb, T, (xm, s * -0.480, 0.560), (xm, s * 0.330, 0.560), 0.300, 28); [cylinder(mb, G, (xm, s * y, 0.560), (xm, s * (y + 0.030), 0.560), 0.318, 28) for y in (-0.490, -0.150, 0.310)]
    g = unary_union([Point(e * A, R).buffer(0.400, quad_segs=10), Point(xm, 0.560).buffer(0.240, quad_segs=10)]).convex_hull; platte(mb, G, g, s * 0.350, s * 0.560, fase=0.020); [bolzen(mb, M["schraube"], e * A + 0.375 * math.cos(a), R + 0.375 * math.sin(a), s * 0.560, s, 0.012, 0.010) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    add_box(mb, T, (0.420, 0.300, 0.160), (xm - e * 0.05, s * -0.300, 0.880), r=0.020); add_box(mb, M["unterflur_dunkel"], (0.520, 0.240, 0.090), (e * 0.420, s * 0.480, 0.175), r=0.010)


def rahmen(M):
    """Alles Feste eines Drehgestells."""
    mb = MeshBuilder(); G = M["dg"]
    for s in (1, -1):
        rahmenseite(mb, M, s); federn_daempfer(mb, M, s)
        for e in (1, -1): achslager(mb, M, e, s); bremse(mb, M, e, s)
        tube(mb, M["kabel"], glatt3([(X_(1000), s * 1.230, 0.985), (X_(935), s * 1.236, 0.930), (X_(905), s * 1.240, 0.800), (X_(870), s * 1.300, 0.960), (X_(890), s * 1.330, 1.280)], 5), 0.011, 7); tube(mb, M["schlauch"], glatt3([(X_(430), s * 1.230, 0.985), (X_(545), s * 1.240, 0.900), (X_(600), s * 1.260, 1.050), (X_(600), s * 1.300, 1.300)], 5), 0.014, 7)
    for e in (1, -1): stirnseite(mb, M, e); antrieb(mb, M, e)
    quader(mb, G, (-0.300, 0.300), (-0.900, 0.900), (0.440, 0.800), r=0.030); add_lathe(mb, M["schraube_dunkel"], [(0.0, 1.10), (0.150, 1.09), (0.160, 0.80), (0.340, 0.78), (0.360, 0.44), (0.0, 0.40)], 28, None)
    for s in (1, -1): add_box(mb, M["unterflur_dunkel"], (0.600, 0.130, 0.100), (s * 0.540, s * -0.700, 0.200), r=0.010); add_box(mb, G, (0.050, 0.060, 0.260), (s * 0.420, s * -0.760, 0.340), r=0.006); add_box(mb, G, (0.050, 0.060, 0.260), (s * 0.700, s * -0.760, 0.340), r=0.006)
    return mb


def baue_drehgestelle(M, parent, coll=None, schild=None):
    """Zwei Drehgestelle mit gemeinsamen Netzen, schild = Schilder für die Anschriften am Rahmen; Rückgabe [(Rahmen, [Radsätze])]."""
    sc = coll or bpy.context.scene.collection; r = rahmen(M)
    if schild: schild.drehgestell(r)
    rn, rs = r.mesh("SF4_Rahmen"), radsatz(M).mesh("SF4_Radsatz"); out = []
    for nr, (x, w) in enumerate(((MA.DREHZAPFEN, 0.0), (-MA.DREHZAPFEN, math.pi)), 1):
        ob = bpy.data.objects.new(f"Drehgestell{nr}", rn); sc.objects.link(ob); ob.parent = parent; ob.location = (x, 0, 0); ob.rotation_euler = (0, 0, w); saetze = []
        for j, q in enumerate((A, -A), 1): r = bpy.data.objects.new(f"Drehgestell{nr}_Radsatz{j}", rs); sc.objects.link(r); r.parent = ob; r.location = (q, 0, R); saetze.append(r)
        out.append((ob, saetze))
    return out


def probe(mbs, M, A_, root, doppelt, einfach): baue_drehgestelle(M, root)
