"""Drehgestelle des Talent 2 nach den Zeichnungen und dem Werksfoto von Bombardier (J. W. Fischer, Schienenfahrzeugtagung Graz 2013, S. 24/25):
Triebdrehgestell am Zugende (Radstand 2,30 m) und Jakobsdrehgestelle (2,80 m, das mittlere angetrieben), Räder 840 mm. Der Rahmen liegt außen
vor den Rädern; je Achslager eine Schraubenfeder mit Dämpfer außen und eine Gummifeder innen, dazu Wankstütze, senkrechte Dämpfer und
Schlingerdämpfer. Maße aus den Zeichnungen abgelesen (± 2 cm); Magnetschienenbremse des Laufdrehgestells, Sandrohre und PZB-Magnet angenommen.
Lokale Koordinaten: Drehgestellmitte auf Schienenoberkante; beim Triebdrehgestell zeigt +x zur Zugspitze."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union

import bau
import masse442 as MA
from bau import MeshBuilder, add_lathe, cylinder, tube, mat4, rot_x, fillet_path, extrude_2d, plane_map
from drehgestell612 import platte, bolzen, scheibe, feder

SI = 0.680                                             # halber Abstand der Radrückseiten
YI, YA, YM = 0.922, 1.102, 1.000                       # Längsträger innen/außen, Mitte der Federn
YD = 1.183                                             # Dämpfer am Achslager
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)

# Längsträger, Punkte (x, z) von der Mitte nach außen: Obergurt, Untergurt mit Bogen über dem Achslager
def _bogen(A): return [(A - .150, .560), (A - .118, .622), (A - .072, .676), (A - .030, .698), (A + .030, .698), (A + .072, .676), (A + .112, .640)]
TRIEB_O = [(0, .566), (.340, .566), (.378, .586), (.591, .752), (.640, .763), (.805, .763), (.850, .738), (1.300, .735), (1.520, .702), (1.690, .692)]
TRIEB_U = [(0, .309), (.360, .309), (.395, .318), (.549, .384), (.677, .480), (.762, .512), (1.000, .516)] + _bogen(1.15) + [(1.690, .640)]
JAKOB_O = [(0, .512), (.636, .512), (.692, .567), (.780, .638), (.855, .693), (.918, .744), (.968, .751), (1.219, .738), (1.545, .721), (1.700, .702), (1.840, .690)]
JAKOB_U = [(0, .291), (.670, .291), (.742, .311), (.817, .349), (.893, .437), (.943, .487), (1.018, .512), (1.250, .513)] + _bogen(1.40) + [(1.840, .640)]


def radsatz(M, R, trieb):
    """Radsatz um die Achsmitte: Lauffläche blank, Bremsscheiben beidseits am Radsteg mit zwölf Schrauben, Achsstummel bis ins Achslager."""
    mb = MeshBuilder(); k = R - 0.4445
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0))
        add_lathe(mb, M["rad"], [(0.095, -0.03), (0.130, -0.03), (0.140, 0.0), (0.165, 0.012), (R - 0.085, 0.012), (R - 0.070, 0.004), (R - 0.060, 0.0)][::-1], 40, T)
        add_lathe(mb, M["lauf"], [(R - 0.060, 0.0), (0.463 + k, 0.0), (0.4705 + k, 0.008), (0.473 + k, 0.016), (0.470 + k, 0.024), (0.456 + k, 0.031), (0.4485 + k, 0.040), (0.446 + k, 0.065), (0.4445 + k, 0.095), (0.441 + k, 0.128), (0.436 + k, 0.135), (R - 0.052, 0.135)][::-1], 48, T)
        add_lathe(mb, M["rad"], [(R - 0.052, 0.135), (R - 0.058, 0.128), (R - 0.070, 0.112), (R - 0.084, 0.108)], 40, T)
        add_lathe(mb, M["bremsscheibe"], [(R - 0.084, 0.108), (R - 0.086, 0.122), (0.178, 0.122), (0.176, 0.110)], 40, T, smooth=False)
        add_lathe(mb, M["rad"], [(0.176, 0.110), (0.150, 0.112), (0.140, 0.146), (0.128, 0.150), (0.088, 0.150)], 32, T); add_lathe(mb, M["rad"], [(0.088, 0.150), (0.088, 0.268), (0.0, 0.270)], 20, T)
        for j in range(12): a = (j + 0.5) * math.pi / 6; bolzen(mb, M["schraube_dunkel"], 0.262 * math.cos(a), 0.262 * math.sin(a), s * (SI + 0.122), s, 0.012, 0.008)
    cylinder(mb, M["drehgestell"], (0, -0.66, 0), (0, 0.66, 0), 0.085, 18, caps=False)
    if not trieb:
        for y in (-0.300, 0.272):
            cylinder(mb, M["bremsscheibe"], (0, y - 0.052, 0), (0, y - 0.018, 0), 0.290, 30); cylinder(mb, M["bremsscheibe"], (0, y + 0.018, 0), (0, y + 0.052, 0), 0.290, 30); cylinder(mb, M["drehgestell"], (0, y - 0.070, 0), (0, y + 0.070, 0), 0.130, 18)
    return mb


# ======================================================================= Bauteile
def add_box(mb, mat, size, center, r=0.0, rot=None): bau.add_box(mb, mat, size, center, r=r, rot=rot, seg=1)


def _waagrecht(mb, mat, P, z0, z1): extrude_2d(mb, mat, Polygon(P).buffer(0), z1 - z0, plane_map((0, 0, z0), X_, Y_, Z_))


def laengstraeger(mb, M, oben, unten):
    """Geschweißter Kastenträger: Steg leicht zurückgesetzt, Gurte folgen den Konturen."""
    G = M["drehgestell"]; sp = lambda p: [(-x, z) for x, z in p[:0:-1]] + list(p); o, u = sp(oben), sp(unten); steg = Polygon(o + u[::-1]).buffer(0)
    for s in (-1, 1):
        platte(mb, G, steg, s * (YI + .012), s * (YA - .014), fase=0)
        for l in (o, u): platte(mb, G, LineString(l).buffer(.0065, cap_style=2, join_style=2), s * YI, s * YA, fase=0)


def daempfer(mb, M, p, q, r=(.056, .047, .030), teil=(.06, .56, .80), weiss=True):
    """Schlingerdämpfer von p (Wagenkasten) nach q (Drehgestell): dickes Rohr, Schutzrohr, Kolbenstange, Augen mit senkrechten Bolzen (Werksfoto)."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; G = M["daempfer_dunkel"]; a, b, c = (p + d * L * t for t in teil); cylinder(mb, G, a, b, r[0], 22); cylinder(mb, G, b - d * .006, c, r[1], 20); cylinder(mb, G, p, a + d * .01, r[2], 12); cylinder(mb, G, c - d * .01, q, r[2], 12)
    if weiss: n = np.array([0, np.sign(p[1]), 0.0]); e = np.cross(d, n); e = e / np.linalg.norm(e); add_box(mb, M["leiste"], (.085, .050, .003), a + (b - a) * .62 + n * (r[0] - .0004), rot=np.column_stack([d, e, np.cross(d, e)]))
    for v in (p, q): cylinder(mb, G, v - [0, 0, .030], v + [0, 0, .030], .052, 20); cylinder(mb, M["schraube"], v - [0, 0, .068], v + [0, 0, .068], .015, 8); cylinder(mb, M["drehgestell_grau"], v - [0, 0, .034], v + [0, 0, .034], .031, 14)


def senkrecht(mb, M, x, y, z0, z1, r=.041, ringe=False):
    """Stehender Dämpfer; ringe: außen liegende Augen mit Querbolzen (Sekundärdämpfer), sonst Zapfen mit Mutter (Achslagerdämpfer)."""
    s = np.sign(y); G = M["daempfer_dunkel"]; a, b = z0 + .045, z1 - .075; cylinder(mb, G, (x, y, a), (x, y, b), r, 20)
    for z, h in ((a, .010), (b, -.010)): cylinder(mb, M["drehgestell_grau"], (x, y, z - .006), (x, y, z + .006), r * 1.10, 20)
    add_box(mb, M["leiste"], (.050, .0022, .095), (x, y + s * (r - .0002), z0 + (z1 - z0) * .46))
    if ringe:
        cylinder(mb, G, (x, y, z0), (x, y, z1), .019, 10)
        for z in (z0, z1): cylinder(mb, G, (x, y - .026, z), (x, y + .026, z), .038, 16); cylinder(mb, M["schraube"], (x, y - .062, z), (x, y + .062, z), .012, 8)
    else:
        cylinder(mb, M["schraube_dunkel"], (x, y, z0 - .012), (x, y, z1), .013, 8)
        for z in (z0 + .012, z1 - .040): cylinder(mb, M["schraube_dunkel"], (x, y, z - .010), (x, y, z + .010), .034, 14)


def achslager(mb, M, xa, e, s, kappe):
    """Achslager mit Schwinge: Schraubenfeder und Dämpfer nach außen (e), Gummifeder zur Drehgestellmitte, Deckel, Kabel."""
    G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]; x = lambda q: xa + e * q; R = MA.R_RAD_T
    scheibe(mb, G, xa, R, s * .915, s, [(0.0, .294), (.092, .294), (.098, .287), (.098, .206), (.122, .200), (.127, .192), (.127, .0)] if kappe else [(0.0, .250), (.040, .250), (.044, .244), (.062, .240), (.080, .236), (.084, .228), (.084, .206), (.122, .200), (.127, .192), (.127, .0)], 22)
    for j in range(8): a = (j + .5) * math.pi / 4; bolzen(mb, K, xa + .110 * math.cos(a), R + .110 * math.sin(a), s * 1.114, s, .011, .012)
    if kappe:
        for q in (-.066, .066): bolzen(mb, M["messing"], x(q), R + q * .25, s * 1.209, s, .012, .010)
        tube(mb, M["kabel"], fillet_path([(x(-.092), s * 1.165, R + .020), (x(-.230), s * 1.165, R + .005), (x(-.390), s * 1.120, R - .035), (x(-.470), s * 1.108, R + .030)], .05), .009, 6); cylinder(mb, H, (x(-.090), s * 1.165, R + .020), (x(-.165), s * 1.165, R + .013), .013, 8)
    else: add_box(mb, G, (.060, .040, .030), (xa, s * 1.150, R + .100), r=.006)
    # Schwinge unter Schrauben- und Gummifeder, Nase oben im Bogen des Längsträgers
    w = Polygon([(x(.392), .258), (x(.392), .284), (x(.170), .296), (x(.118), .372), (x(-.118), .372), (x(-.165), .322), (x(-.365), .326), (x(-.392), .300), (x(-.250), .262), (x(-.105), .222), (x(.105), .222), (x(.235), .244)]); platte(mb, G, w, s * .945, s * 1.082, fase=.008)
    platte(mb, G, [(x(-.052), .520), (x(.052), .520), (x(.044), .650), (x(.020), .668), (x(-.020), .668), (x(-.044), .650)], s * .940, s * 1.070, fase=.008); add_box(mb, M["gummi"], (.050, .090, .020), (xa, s * 1.005, .678), r=.006)
    c = x(.268); T = mat4(None, (c, s * YM, 0)); feder(mb, M["daempfer_dunkel"], c, s * YM, .286, .628, .0935, .0158, 6.8, 11); add_lathe(mb, G, [(0.0, .640), (.112, .640), (.112, .624), (0.0, .624)], 18, T); add_lathe(mb, G, [(0.0, .288), (.114, .288), (.114, .260), (0.0, .260)], 18, T)
    add_lathe(mb, M["gummi"], [(0.0, .514), (.092, .514), (.092, .494), (.074, .486), (.088, .464), (.080, .446), (.062, .440), (.074, .416), (.054, .394), (.054, .346), (.074, .340), (.074, .322)], 18, mat4(None, (x(-.272), s * YM, 0)))
    # Dämpfer mit Laschen
    for z0, z1, y0 in ((.640, .656, 1.085), (.262, .280, 1.070)): _waagrecht(mb, G, [(x(.150), s * y0), (x(.155), s * (y0 + .020)), (x(.226), s * 1.222), (x(.310), s * 1.222), (x(.400), s * (y0 + .020)), (x(.405), s * y0)], z0, z1)
    senkrecht(mb, M, c, s * YD, .226, .706)


def wankstuetze(mb, M, xd, xe, zd, ze, xo, zo, y, s):
    """Drehstabende im Lager am Rahmen (xd, zd), Hebel mit Langmulde zum Gelenk (xe, ze), Stange hinauf zum Wagenkasten (xo, zo)."""
    G, H = M["drehgestell"], M["drehgestell_grau"]; add_box(mb, G, (.170, .090, .170), (xd, s * (YA + .030), zd), r=.018); cylinder(mb, G, (xd, s * YA, zd), (xd, s * (y - .010), zd), .066, 18); scheibe(mb, G, xd, zd, s * (y - .010), s, [(0.0, .062), (.032, .062), (.040, .054), (.060, .046), (.066, .036), (.066, .0)], 18); bolzen(mb, M["schraube"], xd, zd, s * (y + .052), s, .012, .006)
    h = unary_union([Point(xd, zd).buffer(.068, quad_segs=5), Point(xe, ze).buffer(.040, quad_segs=4)]).convex_hull; a, b = np.array([xd, zd]), np.array([xe, ze]); m = LineString([a + (b - a) * .40, a + (b - a) * .74]).buffer(.021, quad_segs=3); platte(mb, G, h, s * (y - .024), s * (y + .004), fase=0); platte(mb, G, h.difference(m), s * (y + .004), s * (y + .022), fase=0)
    bolzen(mb, M["messing"], xe, ze, s * (y + .022), s, .022, .014); p, q = np.array([xe, s * (y - .050), ze]), np.array([xo, s * (y - .050), zo]); d = (q - p) / np.linalg.norm(q - p); cylinder(mb, G, p + d * .02, q - d * .02, .021, 14)
    for v, r in ((p, .036), (q, .044)): cylinder(mb, G, v - [0, .026, 0], v + [0, .026, 0], r, 14)
    cylinder(mb, H, q - [0, .070, 0], q + [0, .070, 0], .017, 10)
    for t in (-.060, .060): cylinder(mb, M["schraube"], q + [0, t, -.060], q + [0, t, .070], .010, 8); cylinder(mb, H, q + [0, t, -.026], q + [0, t, .026], .024, 10)


def luftfeder(mb, M, x, y, z0, z1, r, fuss):
    """Luftfederbalg mit Deckplatte und Anschlussstutzen, darunter der Kegel der Notfeder; fuss: Oberkante des Querträgers."""
    h = z1 - z0; T = mat4(None, (x, y, 0)); G = M["drehgestell"]; add_lathe(mb, G, [(0.0, z1 + .068), (.040, z1 + .068), (.045, z1 + .062), (.045, z1)], 16, T); add_lathe(mb, G, [(.045, z1), (r, z1), (r, z1 - .016), (r * .80, z1 - .018)], 40, T)
    add_lathe(mb, M["luftfeder"], [(r * .86, z1 - .016), (r * .95, z1 - .030), (r * .995, z1 - .30 * h), (r, z1 - .48 * h), (r * .975, z1 - .68 * h), (r * .90, z0 + .10 * h), (r * .74, z0), (r * .60, z0)], 36, T); add_lathe(mb, G, [(r * .66, z0 + .004), (r * .66, z0 - .018), (r * .40, z0 - .030), (r * .36, fuss)], 24, T)


def zange(mb, M, xa, e, s, R):
    """Bremszange zur Drehgestellmitte hin: Halter hinter dem Rad, Arme innen und außen, Beläge auf den Radbremsscheiben."""
    G, H = M["drehgestell"], M["drehgestell_grau"]; x = lambda q: xa - e * q; p = lambda q0, q1, z0, z1: [(x(q0), z0), (x(q1), z0 + .02), (x(q1), z1 - .02), (x(q0), z1)]
    for y0, y1, b0, b1 in ((.836, .905, .806, .832), (.560, .625, .628, .660)): platte(mb, G, p(.545, .150, R - .075, R + .090), s * y0, s * y1, fase=.010); platte(mb, H, p(.330, .130, R - .110, R + .120), s * b0, s * b1, fase=0)
    add_box(mb, G, (.120, .350, .170), (x(.500), s * .735, R + .010), r=.020); add_box(mb, G, (.200, .260, .030), (x(.560), s * .750, R + .110), r=.008)
    for q in (.500, .625):
        for y in (.650, .850): cylinder(mb, H, (x(q), s * y, R + .122), (x(q), s * y, R + .142), .022, 8)


def magnetbremse(mb, M, b):
    """Magnetschienenbremse in Ruhelage über der Schiene: Polschuhe, Träger, Führungen, Tragzylinder."""
    G, D = M["drehgestell"], M["trog_dunkel"]
    for s in (-1, 1):
        y = s * .7555; add_box(mb, D, (2 * b, .086, .078), (0, y, .190), r=.006); n = 7; t = (2 * b - .14) / n
        for i in range(n): add_box(mb, G, (t - .012, .074, .062), (-b + .07 + t * (i + .5), y, .121))
        for e in (-1, 1): platte(mb, G, [(e * (b - .070), .090), (e * (b + .010), .110), (e * (b + .050), .160), (e * b, .230), (e * (b - .070), .230)], y - .036, y + .036, fase=0); cylinder(mb, G, (e * b * .62, y, .22), (e * b * .62, y, .33), .036, 14)


def antrieb(mb, M, d, xm, A, zm, ym, yg):
    """Fahrmotor quer (ym = Bereich in y), Kupplung und Achsgetriebe (yg); d = +1 vordere, −1 hintere Achse, punktsymmetrisch."""
    O = M["motor"]; f = lambda x, y, z: (d * x, d * y, z); cylinder(mb, O, f(xm, ym[0], zm), f(xm, ym[1], zm), .235, 26); add_box(mb, O, (.300, .8 * (ym[1] - ym[0]), .470), f(xm, (ym[0] + ym[1]) / 2, zm), r=.040); g = unary_union([Point(d * A, MA.R_RAD_T).buffer(.262, quad_segs=7), Point(d * (xm - .02), zm).buffer(.170, quad_segs=6)]).convex_hull
    a, b = sorted((d * yg[0], d * yg[1])); extrude_2d(mb, O, g, b - a, plane_map((0, a, 0), X_, Z_, Y_)); cylinder(mb, M["drehgestell_grau"], f(xm, ym[1] if yg[0] > ym[1] else ym[0], zm), f(xm, yg[0] if yg[0] > ym[1] else yg[1], zm), .095, 18)
    for y in np.linspace(ym[0] + .06, ym[1] - .06, 5): cylinder(mb, M["drehgestell_grau"], f(xm, y - .004, zm), f(xm, y + .004, zm), .241, 26, caps=True)


def _bodenplatte(mb, M, b, z, ze):
    """Blech unter dem Querträger mit abgekanteter Außenkante (Werksfoto)."""
    G = M["drehgestell"]
    for s in (-1, 1):
        _waagrecht(mb, G, [(-b, s * .840), (b, s * .840), (b - .045, s * 1.120), (-b + .045, s * 1.120)], z, z + .010); add_box(mb, G, (2 * b - .090, .010, .032), (0, s * 1.120, z - .008), r=.003)
        for x in (-.300, .300): add_box(mb, G, (.014, .200, ze - z), (x, s * .980, (z + ze) / 2), r=.003); [bolzen(mb, M["schraube"], x + q, z, s * 1.060, s, .009, .006) for q in (-.05, .05)]


def _oese(mb, M, x, s, z): tube(mb, M["drehgestell"], np.array([(x + .036 * math.cos(a), s * YM, z + .036 * math.sin(a)) for a in np.linspace(-.6, math.pi + .6, 11)]), .010, 7)


# ======================================================================= Drehgestelle
def rahmen_trieb(M, sch=None, sm=None):
    """Triebdrehgestell unter dem Führerstand."""
    mb = MeshBuilder(); A, R = MA.RADSTAND_T / 2, MA.R_RAD_T; G, H = M["drehgestell"], M["drehgestell_grau"]; laengstraeger(mb, M, TRIEB_O, TRIEB_U)
    add_box(mb, G, (.700, 1.860, .230), (0, 0, .424), r=.020); add_box(mb, G, (.660, 1.500, .040), (0, 0, .552), r=.008); add_lathe(mb, H, [(0.0, .955), (.245, .955), (.245, .938), (.165, .900), (.092, .780), (.070, .640), (.110, .566)], 24, None); _bodenplatte(mb, M, .570, .160, .309); magnetbremse(mb, M, .620)
    antrieb(mb, M, 1, .750, A, .430, (-.462, .088), (.289, .536)); antrieb(mb, M, -1, .750, A, .430, (-.462, .088), (.289, .536))
    for s in (-1, 1):
        luftfeder(mb, M, 0.0, s * .750, .746, .945, .340, .570); wankstuetze(mb, M, 0.0, .293, .420, .399, .357, .804, 1.280, s)
        senkrecht(mb, M, -.397, s * 1.236, .304, .800, .041, True); add_box(mb, G, (.090, .110, .080), (-.397, s * 1.140, .320), r=.010); add_box(mb, G, (.110, .100, .050), (-.397, s * 1.130, .372), r=.008)
        daempfer(mb, M, (-1.1425, s * 1.393, .650), (-.242, s * 1.348, .486)); add_box(mb, G, (.120, .250, .036), (-.256, s * 1.215, .536), r=.006); add_box(mb, G, (.120, .250, .036), (-.256, s * 1.215, .436), r=.006); add_box(mb, G, (.140, .080, .150), (-.256, s * 1.130, .486), r=.010)
        for e in (1, -1):
            achslager(mb, M, e * A, e, s, (e > 0) == (s > 0)); zange(mb, M, e * A, e, s, R); _oese(mb, M, e * .700, s, .790)
            _waagrecht(mb, G, [(e * 1.52, s * .935), (e * 1.52, s * 1.090), (e * 1.700, s * 1.090), (e * 1.762, s * 1.050), (e * 1.762, s * .975), (e * 1.700, s * .935)], .632, .646)
            for q in (1.580, 1.690):
                for y in (.965, 1.060): cylinder(mb, H, (e * q, s * y, .690), (e * q, s * y, .712), .019, 8)
        tube(mb, M["kabel"], fillet_path([(-.36, s * 1.112, .585), (-.60, s * 1.112, .728), (-.86, s * 1.112, .712), (-1.10, s * 1.112, .716), (-1.32, s * 1.112, .690)], .05), .009, 6); tube(mb, M["kabel"], fillet_path([(-.68, s * 1.108, .450), (-.56, s * 1.108, .365), (-.38, s * 1.108, .296), (.38, s * 1.108, .296), (.56, s * 1.108, .365), (.68, s * 1.108, .450)], .05), .010, 6)
        # Schienenräumer und Sandrohr am führenden Radsatz
        platte(mb, G, [(A + .530, .632), (A + .450, .632), (A + .450, .280), (A + .400, .130), (A + .490, .085), (A + .545, .150)], s * .738, s * .762, r=.006); add_box(mb, G, (.110, .340, .036), (A + .500, s * .900, .612), r=.006)
        tube(mb, M["gummi"], fillet_path([(A + .610, s * .800, .600), (A + .600, s * .800, .260), (A + .470, s * .785, .165), (A + .330, s * .757, .045)], .05), .017, 8); add_box(mb, G, (.050, .060, .060), (A + .560, s * .800, .560), r=.006)
        if sch: sch.flach(sm, "dg230", (-.205, s * (YA + .0015), .365), (-s, 0, 0), Z_, (0, s, 0))
    # PZB-Magnet rechts, Antennenträger vorn
    add_box(mb, M["daempfer"], (.500, .150, .085), (.330, -1.215, .205), r=.015); add_box(mb, M["trog_dunkel"], (.460, .130, .035), (.330, -1.215, .262), r=.008); add_box(mb, G, (.120, .160, .040), (.330, -1.150, .300), r=.006); add_box(mb, G, (.120, .040, .080), (.330, -1.095, .330), r=.006)
    add_box(mb, M["trog_dunkel"], (.420, .500, .060), (A + .620, 0, .300), r=.012); add_box(mb, G, (.060, 1.900, .070), (A + .540, 0, .600), r=.010)
    for y in (-.220, .220): add_box(mb, G, (.040, .040, .270), (A + .540, y, .455), r=.004)
    return mb


def rahmen_jakob(M, trieb, sch=None, sm=None):
    """Jakobsdrehgestell: trägt beide Wagenenden auf vier Luftfedern, Schlingerdämpfer beidseits in +x; ohne Antrieb mit Magnetschienenbremse."""
    mb = MeshBuilder(); A, R = MA.RADSTAND_J / 2, MA.R_RAD_J; G, H = M["drehgestell"], M["drehgestell_grau"]; laengstraeger(mb, M, JAKOB_O, JAKOB_U)
    for s in (-1, 1): add_box(mb, G, (1.290, .520, .212), (0, s * .760, .400), r=.020)
    for e in (-1, 1): add_box(mb, G, (.300, 1.150, .212), (e * .495, 0, .400), r=.020); cylinder(mb, H, (e * .345, 0, .400), (e * .240, 0, .400), .085, 18)
    cylinder(mb, H, (0, 0, .300), (0, 0, .860), .150, 22); add_box(mb, G, (.200, .660, .120), (0, 0, .420), r=.020)
    for s in (-1, 1):
        platte(mb, G, [(-.585, .191), (.585, .191), (.545, .292), (-.545, .292)], s * .900, s * 1.062, r=.004, fase=.006)
        for x in (-.400, .400): luftfeder(mb, M, x, s * .900, .600, .795, .272, .505)
        for e in (1, -1):
            wankstuetze(mb, M, e * .350, e * .152, .357, .374, e * .185, .834, 1.262, s); senkrecht(mb, M, e * .579, s * 1.204, .290, .763, .038, True); add_box(mb, G, (.090, .100, .080), (e * .579, s * 1.130, .312), r=.010)
            achslager(mb, M, e * A, e, s, (e > 0) == (s > 0)); zange(mb, M, e * A, e, s, R); _oese(mb, M, e * .840, s, .778); platte(mb, G, [(e * .185, .153), (e * .240, .153), (e * .240, .296), (e * .185, .296)], s * 1.080, s * 1.108, r=.006, fase=.003); bolzen(mb, M["schraube"], e * .2125, .180, s * 1.108, s, .011, .008)
            _waagrecht(mb, G, [(e * 1.70, s * .935), (e * 1.70, s * 1.090), (e * 1.840, s * 1.090), (e * 1.918, s * 1.035), (e * 1.918, s * .980), (e * 1.840, s * .935)], .632, .646)
            for q in (1.770, 1.850):
                for y in (.970, 1.055): cylinder(mb, H, (e * q, s * y, .688 if q < 1.84 else .646), (e * q, s * y, .710 if q < 1.84 else .664), .016, 8)
        # Arm des Schlingerdämpfers, Dämpfer zum Wagen in +x
        add_box(mb, G, (.118, .260, .170), (0, s * 1.220, .500), r=.012); add_box(mb, G, (.250, .050, .110), (0, s * 1.362, .524), r=.010); daempfer(mb, M, (1.103, s * 1.378, .638), (.150, s * 1.378, .525), (.057, .049, .034), (.05, .55, .80))
        add_box(mb, H, (.165, .004, .080), (-1.080, s * (YA - .012), .602), r=.0); add_box(mb, M["leiste"], (.120, .004, .074), (-.760, s * (YA - .012), .440)); add_box(mb, G, (.090, .0045, .044), (-.760, s * (YA - .0115), .440))
        tube(mb, M["kabel"], fillet_path([(1.05, s * 1.112, .700), (.86, s * 1.112, .660), (.70, s * 1.112, .535), (.40, s * 1.112, .478), (-.40, s * 1.112, .478), (-.70, s * 1.112, .535), (-.86, s * 1.112, .660), (-1.05, s * 1.112, .700)], .05), .010, 6)
        if sch: sch.flach(sm, "dg280", (.760, s * (YA - .0125), .436), (-s, 0, 0), Z_, (0, s, 0))
    if trieb:
        for d in (1, -1): antrieb(mb, M, d, 1.030, A, .426, (-.463, .079), (.270, .563)); add_box(mb, M["motor"], (.300, .400, .070), (d * 1.360, -d * .080, .640), r=.010)
        for y in (.140, .185, .230, -.140, -.185, -.230): tube(mb, M["kabel"], fillet_path([(1.50, y, .630), (1.640, y, .470), (1.790, y, .330), (1.960, y, .330), (2.070, y, .620)], .10), .015, 7)
    else: magnetbremse(mb, M, .620)
    return mb


def baue_drehgestelle(M, parent_end, parent_zug, coll=None, sch=None):
    """parent_end: {Wagenname: Objekt} der Endwagen, parent_zug: Wurzel des Zuges. Rückgabe Liste [(Objekt, [Radsätze])]."""
    netz = {}; out = []; RT, RJ = MA.R_RAD_T, MA.R_RAD_J
    def hol(k, f):
        if k not in netz: netz[k] = f().mesh(k)
        return netz[k]
    def mit(f, *a):
        sm = MeshBuilder(); mb = f(M, *a, sch, sm)
        if sch: mb.extend(sm)
        return mb
    def setze(name, mesh, parent, x, A, R, rad, art):
        o = bau.new_object(name, mesh, coll, parent); o.location = (x, 0, 0); o["art"] = art; o["achsstand"] = 2 * A; rs = []
        for j, xa in enumerate((A, -A)): r = bau.new_object(f"{name}_Radsatz{j + 1}", rad, coll, o); r.location = (xa, 0, R); r["radius"] = R; rs.append(r)
        out.append((o, rs))
    for n, p in parent_end.items(): setze(n + "_DG", hol("DG_Trieb", lambda: mit(rahmen_trieb)), p, MA.X_V - MA.S_DG1, MA.RADSTAND_T / 2, RT, hol("Rad_T", lambda: radsatz(M, RT, True)), "Triebdrehgestell")
    for i, x in enumerate(MA.JAKOBS):
        t = i == 1; setze(f"Jakobsdrehgestell{i + 1}", hol("DG_Jakob_" + ("T" if t else "L"), lambda: mit(rahmen_jakob, t)), parent_zug, x, MA.RADSTAND_J / 2, RJ, hol("Rad_J_" + ("T" if t else "L"), lambda: radsatz(M, RJ, t)), "Jakobsdrehgestell mit Antrieb" if t else "Jakobsdrehgestell")
    return out
