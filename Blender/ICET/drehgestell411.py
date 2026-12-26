"""Drehgestelle des ICE T (Radstand 2,70 m, Räder 890 mm) nach der Zeichnung im DB-Fahrzeuglexikon und den Pressefotos: tief gekröpfter
Außenrahmen, je Achslager zwei Schraubenfedern, zwei Schraubenfederpaare unter der Wiege, vier Pendel mit Neigezylindern, schräg liegende
Schlingerdämpfer, Wellenscheibenbremsen, Magnetschienenbremse.  Bei den Triebdrehgestellen treibt eine Gelenkwelle den inneren Radsatz.
Örtliche Koordinaten: Drehgestellmitte auf Schienenoberkante, +x zum nahen Wagenende."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen411 as FL          # Suchpfade
import masse411 as MA
import bau
from bau import MeshBuilder, add_box, add_lathe, mat4, cylinder, tube, fillet_path, rot_x, rot_y, rot_z, extrude_2d, plane_map
from drehgestell612 import platte, bolzen, scheibe, feder

A, R = MA.ACHSSTAND / 2, MA.R_RAD
SI = 0.680                                             # halber Abstand der Radrückseiten
YI, YA = 0.905, 1.065                                  # Längsträger innen/außen
YF = 0.985                                             # Mitte der Achslager und Federn
X_, Y_, Z_ = (1, 0, 0), (0, 1, 0), (0, 0, 1)
O_KONTUR = [(0, .412), (.130, .412), (.245, .432), (.400, .500), (.560, .605), (.690, .700), (.770, .734), (1.800, .734)]
U_KONTUR = [(0, .152), (.260, .152), (.390, .180), (.520, .262), (.680, .420), (.810, .535), (.920, .590), (1.020, .606), (1.800, .606)]


def radsatz(M, trieb):
    """Radsatz um die Achsmitte: Vollräder mit geschwungenem Steg, Wellenbremsscheiben, beim Treibradsatz das Achsgetriebe-Rad."""
    mb = MeshBuilder()
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0))
        add_lathe(mb, M["rad"], [(0.100, -0.028), (0.128, -0.028), (0.140, -0.010), (0.170, 0.030), (0.250, 0.052), (R - 0.100, 0.034), (R - 0.066, 0.006), (R - 0.058, 0.0)][::-1], 40, T)
        add_lathe(mb, M["lauf"], [(R - 0.058, 0.0), (0.4635, 0.0), (0.4710, 0.008), (0.4735, 0.016), (0.4705, 0.024), (0.4565, 0.031), (0.4490, 0.040), (0.4465, 0.065), (0.4450, 0.095), (0.4415, 0.128), (0.4365, 0.135), (R - 0.052, 0.135)][::-1], 48, T)
        add_lathe(mb, M["rad"], [(R - 0.052, 0.135), (R - 0.060, 0.126), (R - 0.100, 0.070), (0.250, 0.086), (0.175, 0.066), (0.150, 0.150), (0.135, 0.156), (0.088, 0.156)], 40, T); add_lathe(mb, M["rad"], [(0.088, 0.156), (0.088, 0.250), (0.0, 0.252)], 20, T)
    cylinder(mb, M["drehgestell"], (0, -0.66, 0), (0, 0.66, 0), 0.088, 18, caps=False)
    for y in ((-0.400, 0.330) if trieb else (-0.390, 0.0, 0.390)):
        for d in (-1, 1): add_lathe(mb, M["bremsscheibe"], [(0.150, 0.0), (0.320, 0.0), (0.320, 0.024), (0.150, 0.024)][::-1], 32, mat4(rot_x(-math.pi / 2), (0, y + (0.016 if d > 0 else -0.040), 0)), smooth=False)
        cylinder(mb, M["drehgestell"], (0, y - 0.075, 0), (0, y + 0.075, 0), 0.150, 20); [add_box(mb, M["drehgestell"], (0.150, 0.030, 0.012), (0.232 * math.cos(q), y, 0.232 * math.sin(q)), rot=rot_y(-q), seg=1) for q in np.arange(10) * math.pi / 5]
    return mb


def _waagrecht(mb, mat, P, z0, z1): extrude_2d(mb, mat, Polygon(P).buffer(0), z1 - z0, plane_map((0, 0, z0), X_, Y_, Z_))


def laengstraeger(mb, M):
    """Geschweißter Kastenträger, in der Mitte bis 150 mm über Schiene gekröpft; Gurte stehen vor."""
    G = M["drehgestell"]; gl = lambda p: [tuple(q) for q in bau.fillet_path([(x, 0, z) for x, z in p], 0.12, 5)[:, [0, 2]]]; sp = lambda p: [(-x, z) for x, z in p[:0:-1]] + list(p); o, u = sp(gl(O_KONTUR)), sp(gl(U_KONTUR)); steg = Polygon(o + u[::-1]).buffer(0)
    for s in (-1, 1):
        platte(mb, G, steg, s * (YI + .012), s * (YA - .014), fase=0)
        for l in (o, u): platte(mb, G, LineString(l).buffer(.0075, cap_style=2, join_style=2), s * YI, s * YA, fase=0)
        for x in (-1.30, -1.05, 1.05, 1.30): bolzen(mb, M["schraube_dunkel"], x, .672, s * (YA - .014), s, .010, .008)


def achslager(mb, M, e, s):
    """Achslager als dreieckiges Gussteil mit Deckel, außen lange, innen kürzere Schraubenfeder (Zeichnung)."""
    G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]; xa = e * A; f = lambda p: [(xa + e * x, z) for x, z in p]
    g = f([(-.440, .190), (.440, .190), (.440, .262), (.170, .500), (.105, .560), (.050, .592), (-.050, .592), (-.110, .555), (-.190, .482), (-.312, .482), (-.312, .345), (-.340, .318), (-.440, .300)])
    platte(mb, G, g, s * (YF - .085), s * (YF + .085), r=.010, fase=.008); platte(mb, G, f([(-.400, .222), (.400, .222), (.400, .262), (.150, .470), (-.150, .470), (-.290, .330), (-.400, .290)]), s * (YF + .080), s * (YF + .094), r=.02, fase=.006)
    scheibe(mb, G, xa, R, s * (YF + .085), s, [(0.0, .062), (.085, .062), (.098, .054), (.104, .030), (.128, .026), (.136, .018), (.136, .0)], 26); [bolzen(mb, K, xa + .117 * math.cos(q), R + .117 * math.sin(q), s * (YF + .110), s, .011, .012) for q in (np.arange(6) + .5) * math.pi / 3]; scheibe(mb, M["schraube"], xa, R, s * (YF + .147), s, [(0.0, .010), (.022, .009), (.026, .0)], 12)
    for x, z0, r in ((.300, .300, .100), (-.300, .318, .092)):
        c = xa + e * x; T = mat4(None, (c, s * YF, 0)); feder(mb, M["feder"], c, s * YF, z0, .578, r, .0155, 4.2, 11); add_lathe(mb, G, [(0.0, .606), (r + .022, .606), (r + .022, .578), (r - .02, .570), (r - .02, .540), (0.0, .540)], 18, T); add_lathe(mb, G, [(0.0, z0 + .030), (r - .024, z0 + .030), (r - .024, z0), (r + .024, z0), (r + .024, z0 - .035), (0.0, z0 - .035)], 18, T)
    add_box(mb, G, (.120, .150, .050), (xa, s * YF, .590), r=.010, seg=1); cylinder(mb, M["kabel"], (xa - e * .10, s * (YF + .125), R + .02), (xa - e * .16, s * (YF + .125), R + .02), .012, 8); tube(mb, M["kabel"], fillet_path([(xa - e * .15, s * (YF + .125), R + .02), (xa - e * .30, s * (YF + .115), R + .01), (xa - e * .46, s * (YA + .012), .52), (xa - e * .55, s * (YA + .012), .640), (xa - e * .80, s * (YA + .012), .660)], .06), .009, 6)
    # stehender Achslagerdämpfer am Ende des Längsträgers
    x = xa + e * .425; y = s * (YA + .062); add_box(mb, G, (.080, .110, .026), (x, s * (YA + .040), .640), r=.006, seg=1); add_box(mb, G, (.080, .120, .026), (x, s * (YA + .035), .245), r=.006, seg=1); cylinder(mb, M["daempfer_dunkel"], (x, y, .275), (x, y, .560), .037, 16); cylinder(mb, M["daempfer_dunkel"], (x, y, .470), (x, y, .610), .043, 16); cylinder(mb, M["schraube_dunkel"], (x, y, .215), (x, y, .670), .013, 8)


def _schlinger(mb, M, p, q):
    """Schlingerdämpfer: dickes Rohr mit Schutzrohr, Augen mit Bolzen (Foto DB169069)."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; G = M["daempfer_dunkel"]; H = M["drehgestell_grau"]; a, b, c = p + d * .10, p + d * L * .56, q - d * .14; cylinder(mb, H, a, b, .049, 20); cylinder(mb, H, b - d * .010, c, .060, 22); cylinder(mb, G, p, a + d * .01, .028, 12); cylinder(mb, G, c - d * .01, q, .032, 12); cylinder(mb, G, c - d * .012, c + d * .012, .064, 22)
    for v in (p, q): cylinder(mb, G, v - [0, .034, 0], v + [0, .034, 0], .050, 18); cylinder(mb, M["schraube"], v - [0, .060, 0], v + [0, .060, 0], .016, 8)


def wiege(mb, M):
    """Wiege auf vier Schraubenfedern, Pendel und Neigezylinder, Drehstab, Querdämpfer."""
    G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]
    for s in (-1, 1):
        for x in (-.146, .146): T = mat4(None, (x, s * .935, 0)); feder(mb, M["feder"], x, s * .935, .452, .742, .107, .0185, 4.0, 12); feder(mb, M["feder"], x, s * .935, .458, .738, .066, .0110, 6.0, 9); add_lathe(mb, G, [(0.0, .765), (.135, .765), (.135, .742), (.040, .742), (.040, .700), (0.0, .700)], 20, T); add_lathe(mb, G, [(0.0, .470), (.042, .470), (.042, .452), (.138, .452), (.138, .424), (0.0, .424)], 20, T)
        add_box(mb, G, (.640, .300, .034), (0, s * .935, .426), r=.008, seg=1); platte(mb, G, [(-.500, .960), (.500, .960), (.300, .780), (.300, .762), (-.300, .762), (-.300, .780)], s * .790, s * 1.100, r=.012, fase=.010)
        # Pendel vom Wiegenbalken zum Wagenkasten, davor die Konsole am Kasten (gehört zum Kasten)
        for x in (-.470, .470):
            p, q = np.array([x, s * 1.205, .640]), np.array([x, s * 1.110, .930]); d = (q - p) / np.linalg.norm(q - p); platte(mb, G, [(x - .060, .560), (x + .060, .560), (x + .075, .800), (x - .075, .800)], s * 1.080, s * 1.130, r=.02, fase=.006); cylinder(mb, H, p, q, .030, 14)
            for v in (p, q): cylinder(mb, G, v - [.060, 0, 0], v + [.060, 0, 0], .052, 18); cylinder(mb, M["schraube"], v - [.082, 0, 0], v + [.082, 0, 0], .022, 10)
        _schlinger(mb, M, (-.560, s * 1.300, .715), (.560, s * 1.300, .515)); add_box(mb, G, (.110, .230, .150), (.560, s * 1.170, .500), r=.014, seg=1); add_box(mb, G, (.130, .060, .110), (.560, s * 1.240, .510), r=.012, seg=1)
        # kleine Konsolen am Rahmen (Zeichnung): Anschlag und Dämpferbock
        for e in (-1, 1): platte(mb, G, [(e * .440, .575), (e * .500, .575), (e * .590, .665), (e * .590, .770), (e * .430, .770), (e * .430, .660)], s * 1.000, s * 1.075, r=.008, fase=.006); platte(mb, G, [(e * .720, .734), (e * .860, .734), (e * .960, .800), (e * 1.040, .845), (e * 1.040, .860), (e * .840, .860), (e * .800, .890), (e * .740, .890), (e * .720, .850)], s * .930, s * 1.040, r=.006, fase=.006); scheibe(mb, H, e * .775, .845, s * 1.040, s, [(0.0, .016), (.040, .014), (.052, .0)], 16)
    add_box(mb, G, (.520, 1.700, .150), (0, 0, .850), r=.025, seg=1); add_box(mb, G, (.460, 1.500, .060), (0, 0, .950), r=.012, seg=1); cylinder(mb, H, (0, 0, .30), (0, 0, .99), .115, 22); add_box(mb, G, (.420, .460, .120), (0, 0, .330), r=.03, seg=1)
    for e in (-1, 1): p, q = np.array([e * .340, -e * .760, .800]), np.array([e * .340, e * .340, .985]); d = (q - p) / np.linalg.norm(q - p); cylinder(mb, M["hydraulik"], p + d * .12, p + d * .72, .072, 20); cylinder(mb, M["schraube"], p + d * .70, q, .030, 14); cylinder(mb, G, p, p + d * .13, .045, 14); [cylinder(mb, G, v - [.05, 0, 0], v + [.05, 0, 0], .055, 16) for v in (p, q)]; tube(mb, M["kabel"], fillet_path([p + d * .20 + [0, 0, .07], p + d * .30 + [0, 0, .13], p + d * .60 + [0, 0, .12], p + d * .68 + [0, 0, .07]], .05), .013, 6)


def bremse(mb, M, e, ys):
    """Bremszangen zur Drehgestellmitte hin an einem Querrohr."""
    G, H = M["drehgestell"], M["drehgestell_grau"]; x0 = e * (A - .560); cylinder(mb, G, (x0, -YI - .02, .560), (x0, YI + .02, .560), .080, 18)
    for y in ys:
        add_box(mb, G, (.110, .180, .150), (x0 + e * .080, y, .510), r=.020, seg=1); cylinder(mb, G, (x0 + e * .02, y - .13, .455), (x0 + e * .02, y + .13, .455), .070, 18)
        for d in (-1, 1): platte(mb, H, [(x0 + e * .06, .470), (x0 + e * .06, .550), (x0 + e * .300, R + .055), (x0 + e * .420, R + .030), (x0 + e * .420, R - .030), (x0 + e * .300, R - .055)], y + d * .062, y + d * .086, fase=0); platte(mb, G, [(x0 + e * .270, R - .130), (x0 + e * .400, R - .160), (x0 + e * .420, R + .160), (x0 + e * .270, R + .130)], y + d * .042, y + d * .062, fase=0)


def magnetbremse(mb, M):
    """Magnetschienenbremse zwischen den Rädern (Umriss mit spitzen Enden wie in der Zeichnung)."""
    G, D = M["drehgestell"], M["trog_dunkel"]
    for s in (-1, 1):
        y = s * .7525; platte(mb, D, [(-.560, .135), (.560, .135), (.700, .165), (.560, .215), (-.560, .215), (-.700, .165)], y - .045, y + .045, fase=0)
        for i in range(8): add_box(mb, G, (.125, .076, .050), (-.490 + .140 * i, y, .112), seg=1)
        for x in (-.420, .420): cylinder(mb, G, (x, y, .20), (x, y, .50), .034, 14); cylinder(mb, M["schraube"], (x, y, .20), (x, y, .24), .042, 14); add_box(mb, G, (.090, .260, .040), (x, s * .86, .470), r=.008, seg=1)
    for x in (-.520, .520): cylinder(mb, G, (x, -.74, .185), (x, .74, .185), .018, 10)


def antrieb(mb, M):
    """Achsgetriebe auf dem inneren Radsatz (-x), Gelenkwelle zum Fahrmotor unter dem Wagenboden, Drehmomentstütze."""
    O, H = M["motor"], M["drehgestell_grau"]; x = -A; g = unary_union([Point(x, R).buffer(.245, quad_segs=7), Point(x - .20, R + .060).buffer(.150, quad_segs=6)]).convex_hull; extrude_2d(mb, O, g, .300, plane_map((0, -.190, 0), X_, Z_, Y_))
    for y in (-.196, .116): cylinder(mb, O, (x, y, R), (x, y + .010, R), .205, 26)
    cylinder(mb, O, (x - .30, -.040, .520), (x - .44, -.040, .530), .115, 22); cylinder(mb, H, (x - .43, -.040, .530), (x - .50, -.040, .534), .135, 22); cylinder(mb, M["stahl"], (x - .49, -.040, .534), (x - 1.12, -.040, .580), .062, 18)
    for q in (x - .56, x - 1.06): add_lathe(mb, H, [(0.0, .09), (.080, .088), (.098, .060), (.098, .030), (.080, .002), (0.0, 0.0)], 18, mat4(rot_y(-math.pi / 2), (q + .045, -.040, .555)))
    cylinder(mb, H, (x + .16, .06, .60), (x + .36, .06, .74), .030, 12); add_box(mb, M["drehgestell"], (.10, .30, .09), (x + .38, .06, .73), r=.012, seg=1)


def bugtraeger(mb, M):
    """Vorbau des führenden Drehgestells: gebogener Arm mit PZB-/LZB-Träger, Schienenräumer, Sandkästen (Zeichnung, Foto DB164680)."""
    G, D, H = M["drehgestell"], M["trog_dunkel"], M["drehgestell_grau"]; x = lambda s: 5.060 - s
    arm = Polygon([(x(3.35), .734), (x(3.21), .752), (x(3.13), .710), (x(3.06), .610), (x(2.98), .500), (x(2.90), .470), (x(2.70), .470), (x(2.70), .330), (x(3.02), .330), (x(3.13), .400), (x(3.20), .530), (x(3.35), .590)]).buffer(-.012).buffer(.012, quad_segs=3)
    for s in (-1, 1):
        platte(mb, G, arm, s * (YI + .02), s * (YA - .02), fase=.008); platte(mb, G, [(x(3.36), .60), (x(3.32), .60), (x(3.32), .752), (x(3.36), .752)], s * YI, s * (YA + .01), fase=0)
        scheibe(mb, H, x(2.805), .405, s * (YA - .02), s, [(0.0, .030), (.085, .028), (.104, .012), (.104, .0)], 24); add_box(mb, G, (.290, .150, .050), (x(2.80), s * .985, .318), r=.008, seg=1); add_box(mb, D, (.780, .170, .130), (x(2.84), s * .985, .205), r=.012, seg=1); add_box(mb, G, (.680, .130, .024), (x(2.80), s * .985, .130), r=.004, seg=1)
        # Schienenräumer mit Halter, Sandkasten mit Schlauch zum Rad
        platte(mb, G, [(x(3.10), .560), (x(2.86), .560), (x(2.90), .300), (x(2.93), .085), (x(3.05), .085), (x(3.06), .300)], s * .725, s * .775, r=.010, fase=.006); add_box(mb, G, (.180, .340, .060), (x(2.98), s * .880, .540), r=.010, seg=1); add_box(mb, D, (.360, .300, .260), (x(3.34) + .02, s * 1.215, .620), r=.030, seg=1); add_box(mb, M["hebel"], (.150, .010, .110), (x(3.34) + .02, s * 1.368, .640), r=.003, seg=1); [cylinder(mb, H, (x(3.34) + .02 + q, s * 1.366, .64 + r), (x(3.34) + .02 + q, s * 1.378, .64 + r), .009, 8) for q in (-.055, .055) for r in (-.038, .038)]
        tube(mb, M["gummi"], fillet_path([(x(3.30), s * 1.18, .50), (x(3.26), s * 1.10, .36), (x(3.22), s * .84, .22), (x(3.30), s * .755, .070)], .07), .019, 8); tube(mb, M["kabel"], fillet_path([(x(2.80), s * 1.075, .43), (x(3.00), s * 1.12, .52), (x(3.20), s * 1.12, .60), (x(3.55), s * (YA + .012), .650)], .08), .012, 6)
    add_box(mb, G, (.090, 1.90, .090), (x(2.99), 0, .430), r=.014, seg=1); add_box(mb, D, (.420, .520, .070), (x(2.75), 0, .260), r=.012, seg=1); [add_box(mb, G, (.040, .040, .160), (x(2.95), y, .345), seg=1) for y in (-.20, .20)]


def rahmen(M, trieb, bug=False):
    mb = MeshBuilder(); G = M["drehgestell"]; laengstraeger(mb, M); wiege(mb, M); magnetbremse(mb, M)
    for x in (-.480, .480): add_box(mb, G, (.200, 1.84, .180), (x, 0, .505), r=.022, seg=1)
    for e in (1, -1):
        cylinder(mb, G, (e * 1.780, -YI - .04, .670), (e * 1.780, YI + .04, .670), .052, 16); t = trieb and e < 0; bremse(mb, M, e, (-.400, .330) if t else (-.390, 0.0, .390))
        for s in (-1, 1): achslager(mb, M, e, s); platte(mb, G, [(e * 1.800, .620), (e * 1.835, .620), (e * 1.835, .765), (e * 1.800, .765)], s * (YI - .01), s * (YA + .012), fase=0)
    if trieb: antrieb(mb, M)
    if bug: bugtraeger(mb, M)
    else:
        for s in (-1, 1): platte(mb, G, [(-1.840, .750), (-1.980, .620), (-2.000, .380), (-1.940, .380), (-1.900, .570), (-1.840, .640)], s * (YI + .03), s * (YA - .02), r=.006, fase=.006)
    for s in (-1, 1): tube(mb, M["kabel"], fillet_path([(1.05, s * (YI - .03), .752), (.72, s * (YI - .03), .752), (.45, s * (YI - .03), .62), (-.45, s * (YI - .03), .62), (-.72, s * (YI - .03), .752), (-1.05, s * (YI - .03), .752)], .08), .013, 6)
    return mb


_NETZ = {}


def stelle(w, M, parent, coll=None):
    """Zwei Drehgestelle unter einen Wagen; Rückgabe [(Objekt, [Radsätze])]."""
    trieb = w.name in ("W2", "W3", "W5", "W6"); out = []

    def hol(k, f):
        try: _NETZ[k].name
        except (KeyError, ReferenceError): _NETZ[k] = f().mesh(k)
        return _NETZ[k]
    for i, d in enumerate((1, -1)):
        bug = w.end and d > 0; art = "DG_Bug" if bug else "DG_Trieb" if trieb else "DG_Lauf"; o = bau.new_object(f"{w.name}_{'Drehgestell_vorn' if d > 0 else 'Drehgestell_hinten'}", hol(art, lambda: rahmen(M, trieb, bug)), coll, parent); o.location = (d * MA.DZ / 2, 0, 0); o.rotation_euler = (0, 0, 0 if d > 0 else math.pi); o["art"] = "Triebdrehgestell" if trieb else "Laufdrehgestell"; o["achsstand"] = MA.ACHSSTAND; rs = []
        for j, xa in enumerate((A, -A)): t = trieb and j == 1; r = bau.new_object(f"{o.name}_Radsatz{j + 1}", hol("Radsatz_T" if t else "Radsatz_L", lambda: radsatz(M, t)), coll, o); r.location = (xa, 0, R); r["radius"] = R; r["angetrieben"] = bool(t); rs.append(r)
        out.append((o, rs))
    return out


def konsolen(mb, M, w):
    """Am Wagenkasten: Halteplatten über den Drehgestellen, an denen die Pendel greifen (Fotos: dunkelgraue Schrägplatte mit zwei hellen Bolzen)."""
    for c in (MA.DZ / 2, -MA.DZ / 2):
        for s in (-1, 1):
            P = np.array([(-.585, 1.235, 1.060), (.585, 1.235, 1.060), (.700, 1.330, .905), (-.700, 1.330, .905)]) * [1, s, 1] + [c, 0, 0]; n = np.cross(P[1] - P[0], P[3] - P[0]); n = n / np.linalg.norm(n) * (1 if n[1] * s > 0 else -1); Q = P - n * .030; V = np.concatenate([P, Q]); m = V.mean(0)
            for f in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): v = V[list(f)]; k = np.cross(v[1] - v[0], v[2] - v[0]); k = k if k @ (v.mean(0) - m) > 0 else -k; mb.add(v, [(0, 1, 2, 3)], M["konsole_dg"], flip_to=np.tile(k, (4, 1)))
            T = lambda x: mat4(bau.frame_from_axis(n), np.array([c + x, s * 1.290, .970])); [add_lathe(mb, M["schraube"], [(0.0, .020), (.016, .018), (.022, .010), (.022, .0)], 12, T(x)) for x in (-.40, .40)]
            for x in (-.470, .470): add_box(mb, M["drehgestell"], (.150, .100, .160), (c + x, s * 1.115, .985), r=.014, seg=1)
