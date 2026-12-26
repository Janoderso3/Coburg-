"""Inneneinrichtung der sieben Wagen des ICE T (2. Serie) nach dem Sitzplan der 411: alle 376 Plätze mit ihren Nummern, Tische, Trennwände,
Schränke, Gepäckregale, WC, Bordrestaurant mit Küche, Kinderabteil, Dienstabteil, Rollstuhlplatz und Lounges.
x vorn, y links, z über Schiene; Blickrichtung +1 = nach vorn (+x)."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechen411 as FL
import masse411 as MA
import raum411 as RA
import sitze411 as SI
import innenbilder411 as IB
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, tube
from raum411 import FB, Netze, Y_GLAS
from raumhc import X_, Y_, Z_, bogenwand, ebene_x, ebene_y, ebene_z, gespiegelt, quader, saeulenkoerper, senkrecht

# ====================================================================== Sitzplan
# 2. Klasse: (x, Blickrichtung, Plätze Fenster links, Gang links, Gang rechts, Fenster rechts); 0 = kein Platz
_R45 = [(10.415, -1, (96, 98, 94, 92)), (9.183, 1, (95, 97, 93, 91)), (8.273, 1, (86, 88, 84, 82)), (7.364, 1, (85, 87, 83, 81)), (6.573, -1, (76, 78, 74, 72)), (5.664, -1, (75, 77, 73, 71)), (4.755, -1, (66, 68, 64, 62)), (3.523, 1, (65, 67, 63, 61)),
        (2.741, -1, (56, 58, 54, 52)), (1.509, 1, (55, 57, 53, 51)), (.600, 1, (46, 48, 44, 42)), (-.310, 1, (45, 47, 43, 41)), (-1.101, -1, (36, 38, 34, 32)), (-2.010, -1, (35, 37, 33, 31)), (-2.919, -1, (25, 27, 23, 21)), (-3.828, -1, (16, 18, 14, 12)), (-5.060, 1, (15, 17, 13, 11))]
REIHEN_2 = {
    "W2": [(.789, -1, (65, 67, 0, 61)), (-.444, 1, (66, 68, 64, 62)), (-1.415, 1, (75, 77, 73, 71)), (-2.384, 1, (76, 78, 74, 72)), (-3.253, -1, (85, 87, 83, 81)), (-4.487, 1, (86, 88, 84, 82)), (-5.455, 1, (95, 97, 93, 91)), (-6.423, 1, (96, 98, 94, 92)), (-7.241, -1, (105, 107, 103, 101)), (-8.212, -1, (106, 108, 104, 102)), (-9.181, -1, (115, 117, 113, 111)), (-10.415, 1, (116, 118, 114, 112))],
    "W4": _R45, "W5": _R45, "W6": [(x + .014, d, p if p[3] != 11 else (15, 17, 0, 0)) for x, d, p in _R45],
    "W7": [(5.110, -1, (21, 23, 27, 25)), (3.879, 1, (22, 24, 28, 26)), (3.062, -1, (31, 33, 37, 35)), (2.152, -1, (32, 34, 38, 36)), (1.243, -1, (41, 43, 47, 45)), (.334, -1, (42, 44, 48, 46)), (-1.691, -1, (51, 53, 57, 55)), (-2.600, -1, (52, 54, 58, 56)), (-3.509, -1, (61, 63, 67, 65)), (-4.742, 1, (62, 64, 68, 66)), (-5.530, 1, (71, 73, 77, 75)), (-6.440, 1, (72, 74, 78, 76)), (-7.346, -1, (81, 83, 87, 85)), (-8.578, 1, (82, 84, 88, 86))]}
EINZELN_2 = {"W7": [(-.896, 1, 1, .894, 49), (-.896, 1, -1, .893, 59)]}          # Einzelsitze: x, Richtung, Seite, |y|, Platz
TISCHE_2 = {"W2": [(.168, 1, .205), (.168, -1, .430), (-3.868, 1, .205), (-3.868, -1, .213), (-9.795, 1, .205), (-9.795, -1, .213)], "W4": [(x, s, .255) for x in (9.795, 4.140, 2.128, -4.445) for s in (1, -1)], "W7": [(x, s, .260) for x in (4.495, -.283, -4.127, -7.963) for s in (1, -1)]}
TISCHE_2["W5"] = TISCHE_2["W4"]; TISCHE_2["W6"] = [(x + .012, s, v if (x, s) != (-4.445, -1) else .560) for x, s, v in TISCHE_2["W4"]]
# 1. Klasse: (x, Blickrichtung, Seite, Plätze Gang, Fenster); ein Platz = Einzelsitz am Fenster
REIHEN_1 = {
    "W1": [(5.061, -1, -1, (21,)), (5.060, -1, 1, (23, 25)), (3.755, 1, -1, (22,)), (3.753, 1, 1, (24, 26)), (2.742, 1, 1, (33, 35)), (2.741, 1, -1, (31,)), (1.736, 1, 1, (34, 36)), (1.732, 1, -1, (32,)), (.710, 1, -1, (41,)), (.633, -1, 1, (43, 45)), (-1.790, -1, 1, (52,)), (-1.831, 1, -1, (54, 56)), (-2.758, -1, -1, (63, 65)), (-2.817, -1, 1, (61,)), (-4.065, 1, -1, (64, 66)), (-4.127, 1, 1, (62,)), (-4.995, -1, -1, (73, 75)), (-5.135, 1, 1, (71,)), (-6.147, 1, 1, (72,)), (-6.303, 1, -1, (74, 76)), (-7.233, -1, -1, (83, 85)), (-7.236, -1, 1, (81,)), (-8.541, 1, 1, (82,)), (-8.544, 1, -1, (86,))],
    "W2": [(5.054, -1, 1, (13, 15)), (5.051, -1, -1, (11,)), (4.049, -1, -1, (12,)), (4.046, -1, 1, (14, 16)), (3.038, -1, -1, (21,)), (3.036, -1, 1, (23, 25)), (1.728, 1, 1, (24, 26)), (1.726, 1, -1, (22,))]}
WAND_1 = [(-.510, -1, -1, .878, 55), (-.673, 1, 1, .862, 46)]          # Einzelsitze mit Wandpolster, Wagen 28
LOUNGE_1 = [(9.176, .938, 15, -4), (9.145, -.948, 11, 5), (9.125, .274, 13, -2), (8.167, .939, 16, -4), (8.133, -.948, 12, 5), (8.116, .275, 14, -2)]          # x, y, Platz, Drehung
LOUNGE_2 = [(9.070, (11, 13, 17, 15)), (8.100, (12, 14, 18, 16))]
TISCHE_1 = {"W1": [(4.408, -1, .642, 1.312), (4.403, 1, -.050, 1.306), (-.018, 1, .004, 1.306), (-1.165, -1, .019, 1.312), (-3.417, -1, .175, 1.312), (-3.474, 1, .629, 1.306), (-5.653, -1, .173, 1.312), (-7.890, -1, .019, 1.312), (-7.892, 1, .630, 1.306)], "W2": [(2.385, 1, -.045, 1.306), (2.382, -1, .640, 1.312)]}
KINDER = [(-7.715, -.502, -1, 97), (-7.715, -1.056, -1, 95), (-9.104, -1.002, -1, 105), (-10.475, -.480, 1, 104), (-10.475, -1.053, 1, 106)]; KINDER_Q = (-9.871, .127, 102)


def alle_paare():
    """Alle Platzgruppen, für die es eine Reservierungsanzeige gibt."""
    P = [p for R in REIHEN_2.values() for _, _, n in R for p in (tuple(q for q in n[:2] if q), tuple(q for q in n[2:] if q)) if p]; P += [(n,) for R in EINZELN_2.values() for *_, n in R]; P += [n for R in REIHEN_1.values() for *_, n in R]; P += [(n,) for *_, n in WAND_1] + [(n,) for _, _, n, _ in LOUNGE_1] + [tuple(q) for _, n in LOUNGE_2 for q in (n[:2], n[2:])] + [(97, 95), (104, 106), (105,), (102,)]; return P


def anzahl():
    z = {k: 0 for k in ("W1", "W2", "W3", "W4", "W5", "W6", "W7")}
    for k, R in REIHEN_2.items(): z[k] += sum(1 for *_, n in R for q in n if q)
    for k, R in EINZELN_2.items(): z[k] += len(R)
    for k, R in REIHEN_1.items(): z[k] += sum(len(n) for *_, n in R)
    z["W1"] += len(WAND_1) + len(LOUNGE_1); z["W7"] += 8; z["W3"] += len(KINDER) + 1; return z


# ====================================================================== Hilfen
def _lage(x, y, d, grad=0.0):
    """Transformation für Sitze: u = Blickrichtung ab Lehnenrückseite, Sitzmitte bei x, y."""
    a = math.radians(grad) + (0 if d > 0 else math.pi); c, s = math.cos(a), math.sin(a); h = SI.TIEFE / 2; return mat4(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (x - c * h, y - s * h, FB))


class Lager:
    """Sitzgruppen und Tische werden je Bauart nur einmal erzeugt."""

    def __init__(self, M): self.M, self.d = M, {}

    def __call__(self, name, *a, **k):
        q = (name,) + a + tuple(sorted(k.items()))
        if q not in self.d: self.d[q] = getattr(SI, name)(self.M, *a, **k)
        return self.d[q]


def sitz_2(N, L, x, d, side, vs=SI.V2, ruecken=True, mb=None): (N.sz if mb is None else mb).extend(L("gruppe", 2, tuple(vs), side * d, ruecken), _lage(x, 0, d))
def sitz_1(N, L, x, d, side, vs, ruecken=True): N.sz.extend(L("gruppe", 1, tuple(vs), side * d, ruecken), _lage(x, 0, d))


def _hinten_frei(R, x, d):
    """Steht hinter der Lehne ein Sitz mit gleicher Blickrichtung? Nur dann gibt es Klapptisch und Netz."""
    return any(q[1] == d and .5 < (x - q[0]) * d < 1.25 for q in R)


def sitze_2(N, sch, L):
    w = N.w; R = REIHEN_2[w.name]
    for x, d, n in R:
        for s, p in ((1, n[:2]), (-1, n[:1:-1])):          # p = Fenster, Gang
            if not any(p): continue
            vs = SI.V2 if all(p) else (SI.V2[1],); sitz_2(N, L, x, d, s, vs, _hinten_frei(R, x, d)); RA.anzeige(N, sch, s, x - d * .04, tuple(q for q in (n[:2] if s > 0 else n[2:]) if q))
    for x, d, s, v, n in EINZELN_2.get(w.name, ()): sitz_2(N, L, x, d, s, (v,), False); RA.anzeige(N, sch, s, x, (n,)); wandpolster(N, s, x + d * .02, .22)
    for x, s, v in TISCHE_2[w.name]: N.sz.extend(L("tisch_2", v), mat4(np.eye(3) if s > 0 else bau.rot_z(math.pi), (x, 0, FB)))


def sitze_1(N, sch, L):
    w = N.w; R = REIHEN_1[w.name]
    for x, d, s, n in R: sitz_1(N, L, x, d, s, SI.V1D if len(n) > 1 else SI.V1E, any(q[1] == d and q[2] == s and .5 < (x - q[0]) * d < 1.25 for q in R)); RA.anzeige(N, sch, s, x - d * .05, n); RA.leselicht(N, s, x - d * .05)
    for x, s, a, b in TISCHE_1[w.name]: N.sz.extend(L("tisch_1", round(a, 3), round(b, 3)), mat4(np.eye(3) if s > 0 else bau.rot_z(math.pi), (x, 0, FB)))


def wandpolster(N, s, x, h=.17):
    """Hellgraues Wandpolster hinter den schmalen Fensterplätzen in Wagenmitte."""
    P = [(1.330, FB + .35), (1.235, FB + .40), (1.215, FB + .70), (1.215, FB + 1.20), (1.235, FB + 1.34), (1.300, FB + 1.38)]; RA.glatt_bahn(N.hu, N.M["grau_i"], P, x - h, x + h, s, (0, 2.0)); g = Polygon([(s * a, b) for a, b in P] + [(s * 1.34, FB + 1.36)]).buffer(0); [ebene_x(N.hu, N.M["grau_i"], g, x + q * h, q) for q in (1, -1)]


def fensterschilder(N, sch, side, xa, xb):
    """Hinweise über den Fenstern: Nichtraucher, Lautsprecher, WLAN; Notausstieg am zweiten und vorletzten Fenster."""
    F = sorted((q for q in N.w.fenster(side) if xa < q[0] < xb), key=lambda q: q[0]); n = len(F); not_ = {1, n - 2} if n > 3 else set()
    for i, q in enumerate(F):
        if i in not_: RA.notfenster(N, sch, side, q)
        elif i % 2 == 0 or n < 4: sch.innenwand(N.sm, "fensterzeichen", N.seite[side], q[0] - .18, 2.731)


def aushang(N, sch, o, u, n, namen=("netz",), z=(1.62,)):
    """Aushänge hinter Glas mit dünnem Metallrahmen an einer Wand; o = Punkt der Wand (x, y), u = Leserichtung."""
    o = np.array([o[0], o[1], 0.0])
    for nm, h in zip(namen, z): b, t = sch.masse_i[nm]; c = o + [0, 0, FB + h]; add_box(N.au, N.M["stahl_matt"], (b + .024, t + .024, .008), c + np.asarray(n) * .002, rot=np.column_stack([u, Z_, n])); sch.innen(N.sm, nm, c + np.asarray(n) * .0075, u, Z_, n)


def feuerloescher(N, sch, x, y, n):
    """Roter Feuerlöscher in einer Halterung an der Wand, darüber das Zeichen."""
    M = N.M; n = np.asarray(n, float); o = np.array([x, y, FB]) + n * .085; add_lathe(N.au, M["rot_i"], [(0.0, 0), (.066, .0), (.070, .02), (.070, .34), (.052, .395), (.022, .415), (.0, .415)], 16, mat4(np.eye(3), o + [0, 0, .30])); add_box(N.au, M["schwarz_i"], (.030, .030, .060), o + [0, 0, .745]); tube(N.au, M["schwarz_i"], [o + [0, 0, .76], o + np.cross(Z_, n) * .06 + [0, 0, .74], o + np.cross(Z_, n) * .085 + [0, 0, .60], o + np.cross(Z_, n) * .080 + [0, 0, .42]], .010, 6); add_box(N.au, M["stahl_matt"], (.150, .150, .012), o + [0, 0, .294]); sch.innen(N.sm, "loescher", np.array([x, y, FB + 1.30]) + n * .003, np.cross(Z_, n), Z_, n)


# ====================================================================== Schränke und Kabinen
def koerper(N, pts, side, mat="buche_erste", z1=None, uv=True, sockel=True):
    """Einbau mit Grundriss pts (x, y) bis zur Decke; Holz mit Maserung längs der Wand."""
    z1 = z1 or RA.ZD_V - .002; g = pts if hasattr(pts, "exterior") else Polygon(pts).buffer(0); g = shapely.transform(g, lambda q: np.column_stack([q[:, 0], np.where(abs(q[:, 1]) > 1.284, np.sign(q[:, 1]) * 1.345, q[:, 1])])); g = shapely.geometry.polygon.orient(g, 1.0); c = np.asarray(g.exterior.coords); m = np.asarray(g.representative_point().coords)[0]; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); t = np.diff(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); no = np.stack([t[:, 1], -t[:, 0]], 1); k = len(no)
    for i in range(k):
        a, b = c[i], c[i + 1]
        if abs(a[1]) > 1.24 and abs(b[1]) > 1.24: continue
        v = [no[i] + no[i - 1] if no[i] @ no[i - 1] > .82 else no[i], no[i] + no[(i + 1) % k] if no[i] @ no[(i + 1) % k] > .82 else no[i]]; v = [q / np.linalg.norm(q) for q in v]; P = np.array([[*a, FB], [*b, FB], [*b, z1], [*a, z1]]); Q = np.array([[*v[0], 0], [*v[1], 0], [*v[1], 0], [*v[0], 0]]); U = np.array([[l[i], 0], [l[i + 1], 0], [l[i + 1], z1 - FB], [l[i], z1 - FB]]) / IB.HOLZ if uv else None; N.hu.add(P, [(0, 1, 2, 3)], N.M[mat], normals=Q, uvs=U, flip_to=Q)
        if sockel: P2 = P + Q * .0015; P2[2:, 2] = FB + .100; N.hu.add(P2, [(0, 1, 2, 3)], N.M["stahl_matt"], normals=Q, flip_to=Q)
    return g


def tuerblatt(N, a, b, n, sch=None, zeichen=None, h=1.96, griff=1, mat="buche_erste", fenster=False):
    """Drehtür in einer Wand: Fuge ringsum, Drücker mit Schild; a, b = Endpunkte (x, y), n = Normale."""
    M = N.M; a, b, n = np.asarray(a, float), np.asarray(b, float), np.asarray([*n, 0.0][:3], float); u = np.array([*(b - a), 0]); l = np.linalg.norm(u); u /= l; o = np.array([*a, FB]) + n * .0016; F = lambda x0, z0, x1, z1, m, d=0.0: N.hu.add(np.array([o + u * p + Z_ * q + n * d for p, q in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]), [(0, 1, 2, 3)], M[m], flip_to=np.tile(n, (4, 1)))
    F(0, 0, .006, h, "dunkel_i"); F(l - .006, 0, l, h, "dunkel_i"); F(0, h - .006, l, h, "dunkel_i"); g = l - .075 if griff > 0 else .075; add_box(N.au, M["stahl_matt"], (.040, .180, .006), o + u * g + Z_ * 1.03 + n * .003, rot=np.column_stack([u, Z_, n])); cylinder(N.au, M["stahl_blank"], o + u * g + Z_ * 1.05, o + u * g + Z_ * 1.05 + n * .055, .009, 8); cylinder(N.au, M["stahl_blank"], o + u * g + Z_ * 1.05 + n * .050, o + u * (g - griff * .120) + Z_ * 1.05 + n * .050, .009, 8)
    if zeichen: sch.innen(N.sm, zeichen, o + u * l / 2 + Z_ * 1.62 + n * .0015, np.cross(Z_, n), Z_, n)


def wc_kabine(N, x, s, d, name):
    """WC mit gerader Trennwand bei x, das sich in Richtung d erstreckt; s = Wagenseite. Netze teilen sich alle WC des Zuges."""
    N.wcs.append(dict(name=name, x=x, seite=s, d=d, art=s * d))


def schacht(N, x0, x1, side):
    """Schmaler Technikschacht zwischen zwei WC mit leicht gewölbter Klappe."""
    m = (x0 + x1) / 2; g = [(x0, .045), (x0 + .02, .088), (m, .100), (x1 - .02, .088), (x1, .045), (x1, 1.30), (x0, 1.30)]; koerper(N, [(x, side * y) for x, y in g], side, "stahl_matt", uv=False, sockel=False)


def wcwand(N, x, side, n, ya=.560, d=.0):
    """Glatte Stirnseite einer WC-Kabine oder eines Schranks zum Gang."""
    ebene_x(N.hu, N.M["buche_erste"], RA.quer(RA.halb(RA.vorraum(), 1, ya).intersection(box(0, FB, 9, 9)), side), x, n, IB.HOLZ)


def gepaeckregal(N, x0, x1, side, ya, yb): N.au.extend(SI.regal(N.M, x1 - x0, yb - ya), mat4(np.eye(3) if side > 0 else bau.rot_z(math.pi), ((x0 + x1) / 2, side * ya, FB)))


def abfall(N, sch, x0, x1, side, ya):
    """Abfallschrank: Edelstahl, zwei Klappen."""
    M = N.M; g = Polygon([(x0, side * ya), (x1, side * ya), (x1, side * 1.29), (x0, side * 1.29)]); saeulenkoerper(N.hu, M["grau_i"], g, FB, FB + 1.02); saeulenkoerper(N.hu, M["stahl_matt"], g.buffer(.004, join_style=2), FB + 1.02, FB + 1.04); w = (x1 - x0) / 2
    for i in range(2): xm = x0 + w * (i + .5); add_box(N.au, M["dunkel_i"], (w * .62, .006, .10), (xm, side * (ya - .002), FB + .80), rot=bau.rot_x(-side * .10)); add_box(N.au, M["stahl_matt"], (w * .84, .004, .62), (xm, side * (ya - .001), FB + .34))


def saal_2(N, sch, L, xa, xb):
    """Fahrgastraum der 2. Klasse zwischen zwei Glaswänden."""
    w = N.w
    for s in (1, -1): RA.saalwand(N, s, xa, xb); fensterschilder(N, sch, s, xa, xb)
    RA.saaldecke(N, xa, xb); RA.boden(N, xa, xb); RA.ganglinien(N, xa + .06, xb - .06)


def vorraum(N, sch, xa, xb, spots, ohne=((), ()), saeulen=(), m="wand_i", teppich="teppich"):
    """Einstiegsraum mit Wänden, Decke, Boden, Stufen und Säulen. ohne = verdeckte x-Bereiche (links, rechts)."""
    w = N.w; loch = []
    for s, o in ((1, ohne[0]), (-1, ohne[1])):
        RA.vorraumwand(N, s, xa, xb, m, o)
        for t in w.tuer(s):
            if xa < t[0] < xb: loch.append(RA.einstieg_loch(t, s)); RA.einstieg(N, sch, t, s)
    for x0, x1, s, d, art, *t in saeulen: RA.tuersaeule(N, sch, s, x0, x1, d, art, trenn=t[0] if t else None)
    RA.vorraumdecke(N, xa, xb, spots, m); RA.boden(N, xa, xb, loch, teppich)


# ====================================================================== Mittelwagen 2. Klasse (Wagen 24, 23, 22)
def _hinten_vorn(N, sch, L, name, tor=(-Y_GLAS, Y_GLAS), fl=2):
    """Gemeinsamer Teil der drei 2.-Klasse-Wagen: Fahrgastraum, vorderer Einstieg und beide Wagenenden."""
    w = N.w; RA.stirnwand(N, sch, -12.290, 1, "Ende_hinten"); RA.stirnwand(N, sch, 12.290, -1, "Ende_vorn"); RA.glaswand(N, sch, -5.725, 1, "Saal_hinten", "2", tor, fl); RA.glaswand(N, sch, 11.083, -1, "Saal_vorn", "2"); saal_2(N, sch, L, -5.725, 11.083); sitze_2(N, sch, L)
    vorraum(N, sch, 11.083, 12.290, [(11.45, .45), (11.45, -.45), (12.05, 0)], saeulen=[(10.845, 11.321, 1, 1, "taster", 11.083), (10.845, 11.321, -1, 1, "notruf", 11.083)])
    [aushang(N, sch, (12.286, s * .86), np.cross(Z_, -X_), -X_, ("netz",) if s > 0 else ("blatt0", "blatt1"), (1.55,) if s > 0 else (1.68, 1.34)) for s in (1, -1)]


def w4(N, sch, L):
    """Wagen 24: WC, Personal-WC, Gepäckregal, drei Fahrradplätze."""
    _hinten_vorn(N, sch, L, "W4"); w = N.w; vorraum(N, sch, -12.290, -5.725, [(x, 0) for x in (-11.7, -10.6, -9.5, -8.4)] + [(-7.3, .3), (-7.3, -.3), (-6.51, 0)], ohne=(((-12.290, -9.523),), ((-12.290, -9.840),)), saeulen=[(-5.962, -5.487, 1, -1, "notruf", -5.725), (-5.962, -5.487, -1, -1, "taster", -5.725)])
    wc_kabine(N, -11.050, 1, -1, "Personal"); wc_kabine(N, -10.830, 1, 1, "WC"); schacht(N, -11.050, -10.830, 1); RA.schrank(N, -9.590, -9.523, 1, .561, griffe=False); wcwand(N, -12.288, 1, -1); gepaeckregal(N, -9.482, -7.617, 1, .560, 1.172); RA.schrank(N, -7.580, -7.062, 1, .620, fugen=(-7.32,)); RA.schrank(N, -12.288, -9.840, -1, .557, fugen=(-11.68, -11.07, -10.45)); fahrradplatz(N, sch, -9.80, -7.76); RA.schrank(N, -7.752, -7.058, -1, 1.150, griffe=False); aushang(N, sch, (-10.10, -.555), np.cross(Z_, Y_), Y_, ("netz",), (1.55,)); feuerloescher(N, sch, -7.40, -1.150, Y_)


def fahrradplatz(N, sch, x0, x1):
    """Drei Fahrradhalter an der rechten Wand mit Bodenmarkierung und Zeichen."""
    M = N.M; [ebene_z(N.hu, M["linie_blau"], q, FB + .0018, 1) for q in bau.as_polys(box(x0 + .05, -1.22, x1 - .05, -.42).difference(box(x0 + .08, -1.19, x1 - .08, -.45)))]; sch.innen(N.sm, "q_rad", (x0 + .30, -.80, FB + .0030), X_, Y_, Z_, 2.2)
    for i in range(3): x = x0 + .42 + i * .62; tube(N.au, M["stahl_blank"], bau.fillet_path([(x - .05, -1.300, FB + .02), (x - .05, -1.18, FB + .02), (x - .05, -1.18, FB + .62), (x + .05, -1.18, FB + .62), (x + .05, -1.18, FB + .02), (x + .05, -1.300, FB + .02)], .04, 3), .012, 8); add_box(N.au, M["schwarz_i"], (.060, .030, .10), (x, -1.18, FB + .40))
    cylinder(N.au, M["stahl_blank"], (x0 + .1, -1.255, FB + .70), (x1 - .1, -1.255, FB + .70), .015, 10); [cylinder(N.au, M["stahl_blank"], (x, -1.255, FB + .70), (x, -1.325, FB + .70), .010, 8) for x in np.linspace(x0 + .2, x1 - .2, 4)]


def w5(N, sch, L):
    """Wagen 23: zwei WC, Dienstabteil mit runder Front."""
    _hinten_vorn(N, sch, L, "W5"); vorraum(N, sch, -12.290, -5.725, [(x, .1) for x in (-11.7, -10.6)] + [(x, -.85) for x in (-9.0, -8.1)] + [(-7.0, 0), (-6.3, 0)], ohne=(((-12.290, -7.262),), ((-12.290, -9.233),)), saeulen=[(-7.259, -7.066, 1, 1, "taster"), (-7.531, -7.057, -1, 1, "notruf"), (-5.962, -5.487, 1, -1, "notruf", -5.725), (-5.962, -5.487, -1, -1, "taster", -5.725)])
    wc_kabine(N, -11.051, 1, -1, "WC_1"); wc_kabine(N, -10.845, 1, 1, "WC_2"); schacht(N, -11.051, -10.845, 1); t = np.linspace(0, math.pi / 2, 7); rund = [(-9.533 + .300 * math.sin(a), -.852 - .300 * math.cos(a) + .0) for a in t]; koerper(N, [(-12.288, -1.31), (-9.233, -1.31), (-9.233, -.852)] + [(-9.533 + .300 * math.cos(a), -.852 + .300 * math.sin(a)) for a in t[1:]] + [(-12.288, -.552)], -1); [ebene_y(N.hu, N.M["dunkel_i"], box(x - .0022, FB + .1, x + .0022, 3.25), -.5508, 1) for x in (-11.7, -11.1, -10.5, -9.9)]; aushang(N, sch, (-10.20, -.550), np.cross(Z_, Y_), Y_, ("netz",), (1.55,)); aushang(N, sch, (-11.40, -.550), np.cross(Z_, Y_), Y_, ("blatt0", "blatt1"), (1.68, 1.34)); dienstabteil(N, sch, L)


def dienstabteil(N, sch, L):
    """Abteil des Zugpersonals: runde Buchenwand mit Glasausschnitt und Tür, dahinter Pult, Stuhl und Bildschirm."""
    M = N.M; w = N.w; A = bau.smooth_poly([(-9.604, 1.30), (-9.604, .490), (-9.500, .180), (-9.400, -.040), (-8.840, -.478), (-8.300, -.478), (-7.900, -.420), (-7.560, -.110), (-7.500, .080), (-7.420, .250), (-7.262, .330), (-7.262, 1.30)], .12, 3); c = np.asarray(shapely.geometry.polygon.orient(Polygon(A) if not hasattr(A, "exterior") else A, 1.0).exterior.coords)[:-1]; k = int(np.argmin(np.abs(c[:, 0] + 9.604) + np.abs(c[:, 1] - 1.30))); c = np.roll(c, -k, 0)
    if c[1][1] > 1.2: c = np.roll(c[::-1], 1, 0)
    c = np.array([q for q in c if q[1] < 1.295]); c = np.vstack([[-9.604, 1.29], c, [-7.262, 1.29]]); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); I = lambda s: np.array([np.interp(s, l, c[:, 0]), np.interp(s, l, c[:, 1])]); L_ = l[-1]; s0 = float(np.interp(-9.25, c[:, 0], l)); s1 = float(np.interp(-8.55, c[:, 0], l)); t0, t1 = float(np.interp(-8.36, c[:, 0], l)), float(np.interp(-7.66, c[:, 0], l))

    def innen(p):
        """Linienzug 4 cm nach innen versetzt."""
        p = np.asarray(p, float); t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); return min((p + n * q for q in (.040, -.040)), key=lambda v: Polygon(c).centroid.distance(Point(v[len(v) // 2])))

    def stueck(a, b, z0, z1, mat, glas=False):
        s = np.unique(np.concatenate([[a, b], l[(l > a) & (l < b)]])); p = np.array([I(q) for q in s]); m = Polygon(c).centroid; d = p[-1] - p[0]; a_ = -1.0 if np.array([d[1], -d[0]]) @ (np.array([m.x, m.y]) - p.mean(0)) > 0 else 1.0; mb = N.gl if glas else N.hu; bogenwand(mb, M[mat], p, z0, z1, a_); bogenwand(mb, M[mat if glas else "wand_i"], p if glas else innen(p), z0, z1, -a_)
    z0, z1, zo = FB + 1.02, FB + 1.90, RA.ZD_V; stueck(0, s0, FB, zo, "buche_erste"); stueck(s0, s1, FB, z0, "buche_erste"); stueck(s0, s1, z1, zo, "buche_erste"); stueck(s1, L_, FB, zo, "buche_erste"); stueck(s0, s1, z0, z1, "glas_i", True)
    for q in (s0, s1): P = I(q); cylinder(N.hu, M["stahl_blank"], (*P, z0), (*P, z1), .014, 10, caps=False)
    s = np.unique(np.concatenate([[s0, s1], l[(l > s0) & (l < s1)]])); [tube(N.hu, M["stahl_blank"], [(*I(q), z) for q in s], .014, 8) for z in (z0, z1)]; a, b = I(t0), I(t1); n = np.array([(b - a)[1], -(b - a)[0], 0]); n /= np.linalg.norm(n); n = n if n[1] < 0 else -n; m = (a + b) / 2
    a2, b2 = a + n[:2] * .035, b + n[:2] * .035; P = np.array([[*a2, FB + .01], [*b2, FB + .01], [*b2, FB + 1.97], [*a2, FB + 1.97]]); platte = LineString([a2, b2]).buffer(.012, cap_style=2); saeulenkoerper(N.hu, M["buche_erste"], platte, FB + .01, FB + 1.97); tuerblatt(N, a2 + n[:2] * .012, b2 + n[:2] * .012, n, sch, "q_dienst")
    # Einrichtung
    g = Polygon(c).buffer(-.05); saeulenkoerper(N.hu, M["grau_i"], g.intersection(box(-9.30, -.45, -8.55, .10)), FB + .730, FB + .760); saeulenkoerper(N.hu, M["dunkel_i"], g.intersection(box(-9.28, -.40, -8.90, -.02)), FB, FB + .730, caps=False); N.sz.extend(SI.hocker(M), mat4(bau.rot_z(math.radians(215)), (-8.45, .55, FB))); add_box(N.au, M["schwarz_i"], (.34, .030, .22), (-9.02, -.12, FB + .93), rot=bau.rot_z(math.radians(55))); add_box(N.au, M["dunkel_i"], (.10, .10, .06), (-9.02, -.12, FB + .79)); ebene_x(N.hu, M["wand_i"], RA.halb(RA.vorraum(), 1, .30).intersection(box(0, FB, 9, 9)), -7.300, -1); ebene_x(N.hu, M["wand_i"], RA.halb(RA.vorraum(), 1, .45).intersection(box(0, FB, 9, 9)), -9.566, 1)
    RA.vorraumwand(N, 1, -9.60, -7.265); add_box(N.au, M["grau_i"], (.90, .30, 1.95), (-7.78, 1.13, FB + .975)); [add_box(N.au, M["dunkel_i"], (.004, .004, 1.9), (x, .9785, FB + .98)) for x in (-7.93, -7.63)]


def w6(N, sch, L):
    """Wagen 22: WC, rollstuhlgerechtes WC, Rollstuhlplatz."""
    _hinten_vorn(N, sch, L, "W6", (-1.150, .049), 1); M = N.M; vorraum(N, sch, -12.290, -5.725, [(x, .15) for x in (-11.7, -10.6)] + [(x, -.80) for x in (-9.2, -8.2)] + [(-6.9, 0), (-6.2, 0)], ohne=(((-11.120, -7.341),), ((-12.290, -9.794),)), saeulen=[(-7.277, -6.995, 1, 1, "taster"), (-7.468, -6.994, -1, 1, "notruf"), (-5.962, -5.487, 1, -1, "notruf", -5.725), (-5.962, -5.487, -1, -1, "taster", -5.725)])
    wc_kabine(N, -9.797, 1, -1, "WC"); RA.schrank(N, -11.120, -11.037, 1, .560, griffe=False); gepaeckregal(N, -12.237, -11.157, 1, .546, 1.158); RA.schrank(N, -12.288, -9.794, -1, .552, fugen=(-11.65, -11.03, -10.41)); aushang(N, sch, (-10.10, -.550), np.cross(Z_, Y_), Y_, ("netz",), (1.55,)); koerper(N, [(-9.797, .045), (-9.777, .080), (-9.760, .080), (-9.748, .045), (-9.748, 1.30), (-9.797, 1.30)], 1, "stahl_matt", uv=False, sockel=False); N.wcs.append(dict(name="WC_Rollstuhl", art="rolli"))
    ebene_z(N.hu, M["linie_blau"], box(-5.60, -1.25, -4.62, -.36).difference(box(-5.57, -1.22, -4.65, -.39)), FB + .0018, 1); sch.innen(N.sm, "q_rolli", (-5.09, -.80, FB + .0030), X_, Y_, Z_, 3.0); sch.innenwand(N.sm, "q_rolli", N.seite[-1], -5.35, 2.20); y = float(RA.yi(FB + .80)); cylinder(N.au, M["stahl_blank"], (-5.55, -y + .055, FB + .80), (-4.75, -y + .055, FB + .80), .015, 10); [cylinder(N.au, M["stahl_blank"], (x, -y + .055, FB + .80), (x, -y - .005, FB + .80), .010, 8) for x in (-5.45, -4.85)]


# ====================================================================== Wagen 27: 1. und 2. Klasse
TOR_1 = (-.763, .129)                                  # Durchgang neben den Einzelsitzen der 1. Klasse


def saal_1(N, sch, L, xa, xb):
    """Fahrgastraum der 1. Klasse: ohne farbiges Band, Reling aus Edelstahl."""
    for s in (1, -1): RA.saalwand(N, s, xa, xb); fensterschilder(N, sch, s, xa, xb)
    RA.saaldecke(N, xa, xb, False, erste=True); RA.boden(N, xa, xb)


def w2(N, sch, L):
    """Wagen 27: hinten 47 Plätze 2. Klasse, vorn 12 Plätze 1. Klasse, zwei WC und Gepäckregale."""
    RA.stirnwand(N, sch, -12.290, 1, "Ende_hinten"); RA.stirnwand(N, sch, 12.290, -1, "Ende_vorn"); RA.glaswand(N, sch, -11.083, 1, "Saal_hinten", "2"); vorraum(N, sch, -12.290, -11.083, [(-11.45, .45), (-11.45, -.45), (-12.05, 0)], saeulen=[(-11.318, -10.844, 1, -1, "notruf", -11.083), (-11.318, -10.844, -1, -1, "taster", -11.083)]); [aushang(N, sch, (-12.286, s * .86), np.cross(Z_, X_), X_, ("netz",) if s < 0 else ("blatt0", "blatt1"), (1.55,) if s < 0 else (1.68, 1.34)) for s in (1, -1)]
    saal_2(N, sch, L, -11.083, 1.360); sitze_2(N, sch, L); RA.glaswand(N, sch, 1.360, 1, "Klassen", "1", TOR_1, 1, RA.saal(), lauf=(1, -1), stufe=False); sch.innen(N.sm, "kl2", (1.3665, .30, 2.86), np.cross(Z_, X_), Z_, X_); saal_1(N, sch, L, 1.360, 5.722); sitze_1(N, sch, L); RA.glaswand(N, sch, 5.722, -1, "Saal_vorn", "1", TOR_1, 1)
    vorraum(N, sch, 5.722, 12.290, [(6.5, 0), (7.4, 0), (8.4, 0), (9.3, 0), (10.2, .25), (11.0, .25), (11.8, .25)], ohne=(((8.193, 8.411), (9.814, 12.290)), ((8.193, 8.411), (9.529, 12.290))), saeulen=[(5.488, 5.963, 1, 1, "taster", 5.722), (5.488, 5.963, -1, 1, "notruf", 5.722), (7.057, 7.530, 1, -1, ""), (7.057, 7.530, -1, -1, "")]); [koerper(N, [(8.193, s * .563), (8.146, s * .640), (8.146, s * .824), (8.193, s * .899), (8.193, s * 1.31), (8.411, s * 1.31), (8.411, s * .563)], s, "grau_i", uv=False) for s in (1, -1)]
    gepaeckregal(N, 8.450, 9.775, 1, .570, 1.182); gepaeckregal(N, 8.439, 9.492, -1, .573, 1.185); RA.schrank(N, 9.529, 9.592, -1, .575, griffe=False); RA.schrank(N, 9.814, 12.288, 1, .545, fugen=(10.43, 11.05, 11.67)); wc_kabine(N, 10.830, -1, -1, "WC_1"); wc_kabine(N, 11.044, -1, 1, "WC_2"); schacht(N, 10.830, 11.044, -1); aushang(N, sch, (10.12, .5430), np.cross(Z_, -Y_), -Y_, ("netz",), (1.55,)); aushang(N, sch, (11.36, .5430), np.cross(Z_, -Y_), -Y_, ("blatt1",), (1.55,)); feuerloescher(N, sch, 7.85, 1.258, -Y_)


# ====================================================================== Endwagen
def abteile(N):
    """Halboffene Abteile auf der rechten Seite von Wagen 28 (Sitzplan: Gangwände mit Nische, dazwischen Querwände, Glas am Kopfende)."""
    for x0, x1, xm in ((-7.221, -6.064, -6.774), (-5.239, -3.826, -4.530), (-2.998, -1.857, -2.289)):
        RA.abteilwand(N, x0, x1, xm); RA.querwand(N, xm, .060)
        for x, d in ((x0, -1), (x1, 1)): g = box(*sorted((x + d * .026, x + d * .190))[:1], FB + .380, sorted((x + d * .026, x + d * .190))[1], FB + 1.440); [ebene_y(N.gl, N.M["glas_i"], g, .056 + q * .004, q) for q in (1, -1)]; add_box(N.hu, N.M["glas_satin"], (.004, .008, 1.06), (x + d * .191, .056, FB + .91))


def endwagen(N, sch, L, erste):
    """Gemeinsamer Teil beider Endwagen: Schränke am Übergang, Glaswände, Einstieg, Lounge mit Blick in den Führerstand."""
    w = N.w; x0, xs = -12.330, -9.012; tor = TOR_1 if erste else (-.450, .450); ya, yb = (.535, .545) if erste else (.551, .542); k = "1" if erste else "2"; RA.stirnwand(N, sch, x0, 1, "Ende"); vorraum(N, sch, x0, xs, [(x, 0) for x in (-11.9, -11.1, -10.3, -9.5)], ohne=(((x0, xs),), ((-11.269 if erste else x0, xs),))); RA.schrank(N, x0 + .002, xs, 1, ya, fugen=(-11.67, -11.01, -10.35, -9.69)); RA.schrank(N, -11.269 if erste else x0 + .002, xs, -1, yb, fugen=(-10.51, -9.76) if erste else (-11.67, -11.01, -10.35, -9.69)); RA.absatz(N, xs, 1)
    if erste: gepaeckregal(N, -12.292, -11.317, -1, .556, 1.168)
    aushang(N, sch, (-10.02, ya - .0015), np.cross(Z_, -Y_), -Y_, ("netz",), (1.55,)); aushang(N, sch, (-10.02 if not erste else -10.13, -yb + .0015), np.cross(Z_, Y_), Y_, ("blatt0", "blatt1"), (1.68, 1.34)); feuerloescher(N, sch, -9.25, -yb, Y_)
    (saal_1 if erste else saal_2)(N, sch, L, xs, 5.610); RA.glaswand(N, sch, 5.610, -1, "Saal_vorn", k, tor, 1); laufrueck(N, sch, xs); vorraum(N, sch, 5.610, 7.150, [(6.515, .45), (6.515, -.45)], saeulen=[(5.493, 5.971, 1, 1, "taster", 5.610), (5.493, 5.971, -1, 1, "notruf", 5.610), (7.035, 7.508, 1, -1, "notruf", 7.150), (7.035, 7.508, -1, -1, "taster", 7.150)]); RA.glaswand(N, sch, 7.150, 1, "Lounge", k, tor, 1, lauf=())
    for s in (1, -1): RA.saalwand(N, s, 7.150, 10.187); q = [f for f in w.fenster(s) if f[0] > 7.5][0]; sch.innenwand(N.sm, "ruhezone", N.seite[s], q[0] - .10, 2.731)
    RA.saaldecke(N, 7.150, 10.187, not erste, erste=erste); RA.boden(N, 7.150, 10.187); garderobe(N, 0.0 if erste else -.022)
    for s in (1, -1): g = Polygon([(10.187, s * 1.300), (9.914, s * 1.300), (9.910, s * .330), (10.050, s * .292), (10.187, s * .292)]).buffer(0); saeulenkoerper(N.hu, N.M["dunkel_i"], g.buffer(-.018), FB, FB + .080, caps=False); RA._mantel(N.hu, N.M["buche_erste"], g, FB + .080, FB + .640); SI.platte(N.hu, N.M, g.buffer(.004, join_style=1), FB + .665, "buche_tisch", "buche_kante", .025, .006)


def laufrueck(N, sch, x): add_box(N.hu, N.M["stahl_matt"], (.050, 1.36, .110), (x + .025, 0, FB + 2.030)); RA.laufschrift(N, sch, (x + .046, 0, FB + 2.030), 1)


def garderobe(N, dx):
    """Garderobe der Lounge mit gebogener Glasscheibe (links) und Abfallschrank (rechts)."""
    M = N.M; p = np.array([(7.283, .991), (7.424, 1.005), (7.500, 1.050), (7.561, 1.110), (7.660, 1.200), (7.705, 1.310)]) + [dx, 0]; [bogenwand(N.gl, M["glas_satin"], p, FB + .10, FB + 1.62, q) for q in (1, -1)]; tube(N.hu, M["stahl_blank"], [(*q, FB + 1.625) for q in p], .012, 8); g = Polygon([(7.268 + dx, 1.30), (7.268 + dx, .728), (7.246 + dx, .728), (7.150, .760), (7.150, 1.30)]); koerper(N, g, 1, "buche_erste", FB + 1.62); ebene_z(N.hu, M["stahl_matt"], g, FB + 1.62, 1); cylinder(N.au, M["stahl_blank"], (7.268 + dx, 1.13, FB + 1.52), (7.62 + dx, 1.13, FB + 1.52), .010, 8); [add_box(N.au, M["dunkel_i"], (.006, .30, .012), (7.33 + dx + .06 * i, 1.13, FB + 1.49)) for i in range(4)]
    abfall(N, None, 7.368 + dx, 7.690 + dx, -1, .760)


def w1(N, sch, L):
    """Wagen 28, 1. Klasse mit drei halboffenen Abteilgruppen und Lounge."""
    endwagen(N, sch, L, True); sitze_1(N, sch, L); abteile(N)
    for x, d, s, v, n in WAND_1: N.sz.extend(L("gruppe", 1, (v,), s * d, False), _lage(x, 0, d)); RA.anzeige(N, sch, s, x, (n,)); wandpolster(N, s, -.591)
    for x, y, n, g in LOUNGE_1: N.sz.extend(L("gruppe", 1, (0.0,), 1, True, .10), _lage(x, y, 1, g)); RA.anzeige(N, sch, 1 if y > 0 else -1, x + (.17 if n in (13, 14) else -.10), (n,))


def w7(N, sch, L):
    """Wagen 21, 2. Klasse mit Lounge."""
    endwagen(N, sch, L, False); sitze_2(N, sch, L)
    for x, (a, b, c, d) in LOUNGE_2:
        for s, p in ((1, (a, b)), (-1, (c, d))): sitz_2(N, L, x, 1, s, SI.V2, x > 9); RA.anzeige(N, sch, s, x - .04, p)


# ====================================================================== Wagen 26: Bordrestaurant, Küche, Kinderabteil
BAENKE = [(3.151, 1), (5.158, -1), (5.188, 1), (7.197, -1), (7.226, 1), (9.236, -1), (9.262, 1), (11.273, -1)]          # Lehnenrückseite, Blickrichtung
TISCH_R = (4.155, 6.194, 8.232, 10.270)


def w3(N, sch, L):
    """Wagen 26: Kinderabteil, Bistro mit Tresen, Küche, Restaurant mit 24 Plätzen."""
    M = N.M; RA.stirnwand(N, sch, -12.290, 1, "Ende_hinten"); RA.stirnwand(N, sch, 12.290, -1, "Ende_vorn"); H = "buche"
    vorraum(N, sch, -12.290, 3.165, [(x, .85) for x in np.arange(-9.7, 3.0, 1.02) if abs(x - 2.4) > .55] + [(-11.75, .2), (-10.95, .2), (-6.9, -.3), (-6.1, -.75), (-6.1, .1), (-5.45, -.3)], ohne=(((-12.290, -10.966),), ((-12.290, -7.131), (-4.900, 3.165))), m=H, teppich="teppich_blau"); vorraum(N, sch, 11.274, 12.290, [(11.6, 0), (12.0, 0)], ohne=(((11.274, 12.29),), ((11.298, 12.29),)), m=H, teppich="teppich_blau")
    koerper(N, [(-12.288, .550), (-11.683, .554), (-11.568, .592), (-11.352, .662), (-11.242, .722), (-10.966, .723), (-10.966, 1.31), (-12.288, 1.31)], 1); [ebene_y(N.hu, M["dunkel_i"], box(x - .0022, FB + .1, x + .0022, 3.25), .5488, -1) for x in (-12.05, -11.80)]; wc_kabine(N, -11.047, -1, -1, "WC"); kinderabteil(N, sch, L); bistro(N, sch); kueche(N, sch)
    # Restaurant
    for s in (1, -1): RA.saalwand(N, s, 3.165, 11.274, "holz"); fensterschilder(N, sch, s, 3.165, 11.274)
    RA.restaurantdecke(N, 3.165, 11.274, (5.173, 7.212, 9.249), TISCH_R); RA.boden(N, 3.165, 11.274, mat="teppich_blau"); RA.absatz(N, 3.165, 1, RA.restaurant()); RA.absatz(N, 11.274, -1, RA.restaurant())
    for x, d in BAENKE: [N.sz.extend(L("bank", a, b), mat4(np.diag([float(d), float(s), 1.0]), (x + d * .003, 0, FB))) for s, a, b in ((1, .674, 1.300), (-1, .042, 1.300))]
    for i, x in enumerate(TISCH_R):
        for s, a, b in ((1, .671, 1.285), (-1, .041, 1.285)):
            N.sz.extend(L("tisch_restaurant", a, b), mat4(np.diag([1.0, float(s), 1.0]), (x, 0, FB))); z = FB + .7362; SI.lampe(N.li, M, x + .02, s * 1.205, FB + .735); SI.menage(N.au, M, x - .16, s * 1.150, FB + .735); add_box(N.au, M["stahl_matt"], (.10, .030, .006), (x + .17, s * 1.170, FB + .738)); sch.innen(N.sm, f"heft{i % 3}", (x + .17, s * 1.170, FB + .845), X_ * s, Z_, (0, -s, 0)); sch.innen(N.sm, f"heft{(i + 1) % 3}", (x + .17, s * 1.173, FB + .845), -X_ * s, Z_, (0, s, 0))
            for y in ((.30, .82) if b - a > .9 else (.90,)):
                for d in (1, -1): sch.innen(N.sm, f"karte{(i + (d > 0)) % 2}", (x - d * .196, s * y, z), (0, -d * 1.0, 0), (d * 1.0, 0, 0), Z_, .84)
    RA.schrank(N, 11.274, 12.288, 1, .559, H, fugen=(11.60, 11.935)); RA.schrank(N, 11.298, 12.288, -1, .552, H, fugen=(11.63, 11.96)); feuerloescher(N, sch, 11.45, .559, -Y_); aushang(N, sch, (12.11, .5575), np.cross(Z_, -Y_), -Y_, ("blatt0",), (1.55,))


def kinderabteil(N, sch, L):
    """Kleinkindabteil: Buchenwände mit runden Ecken, zweiflügelige Glastür zum Gang, sechs Plätze um einen Tisch."""
    M = N.M; H = RA.ZD_V
    r = Polygon([(-7.407, -1.60), (-7.407, -.050), (-7.880, .451), (-10.450, .451), (-10.800, .090), (-10.800, -1.60)]).buffer(-.12).buffer(.12, quad_segs=4); a, b = -9.400, -8.450; innen = r.buffer(-.040); um = box(-20, -1.345, 0, 2); t = box(a, .30, b, .60)
    def wand(g, z0, z1, aussen):
        """Senkrechte Flächen des Umrisses g, soweit sie im Bereich um liegen."""
        l = shapely.geometry.polygon.orient(g, 1.0).exterior.intersection(um if z1 > FB + RA.TUER_H + .02 and z0 > FB + 1 else um.difference(t))
        for q in getattr(l, "geoms", [l]):
            p = np.asarray(q.coords)
            if len(p) < 2: continue
            for i in range(len(p) - 1):
                d = p[i + 1] - p[i]; e = np.linalg.norm(d)
                if e < 1e-6: continue
                n = np.array([d[1], -d[0], 0]) / e; m = np.array([*(p[i] + p[i + 1]) / 2, 0]); n = n if g.contains(Point(m[:2] - n[:2] * .01)) else -n; n = n if aussen else -n; N.hu.add(np.array([[*p[i], z0], [*p[i + 1], z0], [*p[i + 1], z1], [*p[i], z1]]), [(0, 1, 2, 3)], M["buche"], uvs=np.array([[p[i][0] + p[i][1], z0], [p[i + 1][0] + p[i + 1][1], z0], [p[i + 1][0] + p[i + 1][1], z1], [p[i][0] + p[i][1], z1]]) / IB.HOLZ, flip_to=np.tile(n, (4, 1)))
    zt = FB + RA.TUER_H + .010
    for g, q in ((r, True), (innen, False)): wand(g, FB, zt, q); wand(g, zt, H, q)
    for x, n in ((a, 1), (b, -1)): ebene_x(N.hu, M["stahl_matt"], box(.411, FB, .451, zt), x, n)
    ebene_z(N.hu, M["stahl_matt"], box(a, .411, b, .451), zt, -1); add_box(N.hu, M["stahl_matt"], (1.95, .060, .090), ((a + b) / 2, .375, zt + .040)); RA.schiebetuer(N, (a + b) / 2, "Kinderabteil", .2375, .455, 2, laengs=.382); RA.vorraumwand(N, -1, -10.76, -7.447, "buche"); ebene_z(N.hu, M["teppich_blau"], innen, FB + .001, 1, IB.TEPPICH)
    sch.innen(N.sm, "q_kind", (-8.05, .4525, FB + 1.62), -X_, Z_, Y_); [sch.innen(N.sm, "fensterzeichen", (-9.62, .4525, FB + 1.62), -X_, Z_, Y_)]
    for x, y, d, n in KINDER: N.sz.extend(L("gruppe", 2, (0.0,), 1, False, .10), _lage(x, y, d))
    x, y, n = KINDER_Q; N.sz.extend(L("gruppe", 2, (0.0,), 1, False, .10), mat4(bau.rot_z(-math.pi / 2), (x, y + SI.TIEFE / 2, FB))); N.sz.extend(L("tisch_1", .212, 1.300), mat4(bau.rot_z(math.pi), (-9.790, 0, FB))); [RA.anzeige(N, sch, -1, x, p) for x, p in ((-7.75, (97, 95)), (-9.12, (105,)), (-10.40, (104, 106)))]
    schacht(N, -11.047, -10.800, -1); koerper(N, [(-7.414, -1.31), (-7.414, -.201), (-7.488, -.021), (-7.131, -.024), (-7.131, -1.31)], -1, "buche", FB + 1.46); ebene_z(N.hu, M["buche_kante"], Polygon([(-7.414, -1.29), (-7.414, -.201), (-7.488, -.021), (-7.131, -.024), (-7.131, -1.29)]), FB + 1.46, 1)
    for i in range(3): [sch.innen(N.sm, f"heft{(i + j) % 3}", (-7.1285, -.30 - .27 * i, FB + 1.24 - .30 * j), Y_, Z_, X_) for j in range(2)]


def bistro(N, sch):
    """Stehtisch und geschwungener Tresen."""
    M = N.M; t = np.linspace(0, 2 * math.pi, 32, endpoint=False); e = lambda k: Polygon([(-6.194 + (.635 + k) * math.cos(a), -.723 + (.295 + k) * math.sin(a)) for a in t]); SI.platte(N.hu, M, e(0), FB + 1.100, "buche_platte", "buche_kante", .034, .014); cylinder(N.hu, M["stahl_blank"], (-6.194, -.723, FB), (-6.194, -.723, FB + 1.07), .045, 16, caps=False); add_lathe(N.hu, M["stahl_blank"], [(.045, .030), (.200, .014), (.215, 0.0)], 24, mat4(np.eye(3), (-6.194, -.723, FB))); tube(N.hu, M["stahl_blank"], [(-6.194 + .50 * math.cos(a), -.723 + .20 * math.sin(a), FB + .22) for a in np.linspace(0, 2 * math.pi, 25)], .012, 6); [cylinder(N.hu, M["stahl_blank"], (-6.194 + s * .04, -.723, FB + .22), (-6.194 + s * .50, -.723, FB + .22), .010, 6, caps=False) for s in (1, -1)]; SI.menage(N.au, M, -6.194, -.62, FB + 1.10); sch.innen(N.sm, "karte0", (-6.42, -.76, FB + 1.1012), X_, Y_, Z_, .8); sch.innen(N.sm, "karte1", (-5.95, -.70, FB + 1.1012), -X_, -Y_, Z_, .8)
    rund = lambda p: rund_(rund_(p)); rund_ = lambda p: np.vstack([p[:1], *[[a + (b - a) * t for t in (.25, .75)] for a, b in zip(np.asarray(p, float)[:-1], np.asarray(p, float)[1:])], p[-1:]])          # Ecken zweimal abschneiden: weicher Schwung
    A = [(-4.700, -1.27), (-4.980, -1.27), *rund([(-4.980, -1.25), (-5.059, -.925), (-5.160, -.700), (-5.180, -.420), (-5.176, .040), (-5.080, .290), (-4.758, .449)]), *rund([(-4.60, .449), (-3.223, .449), (-3.060, .420), (-2.994, .270), (-2.994, .112)]), *rund([(-4.400, .120), (-4.560, .120), (-4.690, -.080), (-4.751, -.300), (-4.751, -.564), (-4.700, -.840)])]; g = Polygon(A).buffer(-.02).buffer(.02, quad_segs=3).buffer(.02, quad_segs=3).buffer(-.02); RA._mantel(N.hu, M["buche"], g.buffer(-.045), FB + .100, FB + 1.045); saeulenkoerper(N.hu, M["stahl_matt"], g.buffer(-.075), FB, FB + .100, caps=False); SI.platte(N.hu, M, g, FB + 1.100, "buche_platte", "buche_kante", .050, .016); f = g.exterior; [tube(N.hu, M["stahl_blank"], [(*q, FB + .20) for q in np.asarray(LineString(rund([(-5.10, -.90), (-5.200, -.70), (-5.224, -.42), (-5.216, .055), (-5.110, .320), (-4.770, .490), (-3.30, .490)])).segmentize(.2).coords)], .013, 8)]
    # Glasaufsatz mit Auslage, Kasse, Säule
    p = rund(np.array([(-5.060, -.60), (-5.083, -.42), (-5.078, .010), (-4.995, .210), (-4.740, .345)])); [bogenwand(N.gl, M["glas_i"], p, FB + 1.10, FB + 1.42, q) for q in (1, -1)]; tube(N.hu, M["stahl_blank"], [(*q, FB + 1.422) for q in p], .009, 8); [cylinder(N.hu, M["stahl_blank"], (*q, FB + 1.10), (*q, FB + 1.42), .009, 8, caps=False) for q in (p[0], p[len(p) // 2], p[-1])]; cylinder(N.hu, M["buche"], (-3.000, .212, FB), (-3.000, .212, RA.ZD_V), .108, 20, caps=False); T = bau.rot_z(math.radians(180)); add_box(N.au, M["schwarz_i"], (.30, .32, .080), (-4.05, .285, FB + 1.140)); add_box(N.au, M["schwarz_i"], (.030, .34, .240), (-4.10, .260, FB + 1.320), rot=bau.rot_z(math.radians(-90)) @ bau.rot_y(.25))
    for i, x in enumerate((-4.96, -4.90, -4.93)): add_lathe(N.au, M["keramik"], [(0.0, .012), (.060, .014), (.095, .024), (.098, .020), (.055, 0.0)], 18, mat4(np.eye(3), (x, -.45 + .24 * i, FB + 1.101))); add_lathe(N.au, M["buche_kante"], [(0.0, .060), (.040, .050), (.058, .026), (.040, .014)], 12, mat4(np.eye(3), (x, -.45 + .24 * i, FB + 1.104)))
    add_box(N.hu, M["buche"], (.050, 1.30, .200), (-4.86, -.10, RA.ZD_V - .10)); sch.innen(N.sm, "q_restaurant", (-4.8865, -.10, RA.ZD_V - .10), -Y_, Z_, -X_, 1.5)


def kueche(N, sch):
    """Bordküche: Schrankblock mit runder Buchenfront zum Gang, innen Edelstahl mit Arbeitsplatte, Öfen, Kaffeemaschinen und Durchreiche."""
    M = N.M; H = RA.ZD_V; E = M["stahl_matt"]; ga = Polygon([(-2.020, .175), (-2.162, .312), (-2.243, .390), (-2.290, .500), (-2.270, .575), (-2.194, .613), (2.180, .613), (2.360, .560), (2.470, .400), (2.520, .160), (2.538, -.131), (2.268, -.131), (2.200, -.025), (-2.048, -.025)]); c = np.asarray(shapely.geometry.polygon.orient(ga, 1.0).exterior.coords); inn = lambda p: p[1] < .13 and p[0] < 2.30
    for a, b in zip(c[:-1], c[1:]):
        i = inn(a) and inn(b); d = b - a; e = np.linalg.norm(d); n = np.array([d[1], -d[0], 0]) / e; l = a[0] - a[1]; N.hu.add(np.array([[*a, FB], [*b, FB], [*b, H], [*a, H]]), [(0, 1, 2, 3)], E if i else M["buche"], uvs=None if i else np.array([[l, 0], [l + e, 0], [l + e, 2], [l, 2]]) / IB.HOLZ, flip_to=np.tile(n, (4, 1)))
    ebene_y(N.hu, M["stahl_matt"], box(-2.19, FB, 2.18, FB + .10), .6145, 1); [ebene_y(N.hu, M["dunkel_i"], box(x - .002, FB + .1, x + .002, H - .02), .6142, 1) for x in (-1.45, -.70, .05, .80, 1.55)]; [ebene_y(N.hu, M["dunkel_i"], box(x - .003, FB + .05, x + .003, 3.0), -.0262, -1) for x in (-1.5, -.95, -.40, .15, .70, 1.25, 1.80)]; [add_box(N.au, M["stahl_blank"], (.016, .024, .30), (x, -.040, FB + 1.25)) for x in (-1.40, -.85, -.30, .25, .80, 1.35)]
    # Rückwand, Arbeitsplatte mit Unterschränken, Oberschränke
    t = N.w.tuer(-1)[0]; a, b = RA.tuerfeld(t); S = N.seite[-1]; ebene_x(N.hu, E, RA.halb(RA.vorraum(), -1, .92).intersection(box(-9, FB, 9, 9)), -4.900, 1); ebene_x(N.hu, M["buche"], RA.halb(RA.vorraum(), -1, .92).intersection(box(-9, FB, 9, 9)), -4.940, -1, IB.HOLZ); ebene_y(N.hu, M["buche_kante"], box(-4.940, FB, -4.900, 3.245), -.92, 1)
    for x0, x1 in ((-4.900, a), (b, 3.090)): RA.region(N.hu, S, box(x0, FB, x1, 2.950), E, RA.KEIN, RA.GZ, innen=True)
    quader(N.hu, E, (-4.300, 1.444), (-.670, -1.300), (FB + .10, FB + .880)); quader(N.hu, M["dunkel_i"], (-4.280, 1.424), (-.720, -1.300), (FB, FB + .10)); quader(N.hu, M["stahl_blank"], (-4.320, 1.450), (-.655, -1.310), (FB + .880, FB + .915)); quader(N.hu, E, (-4.300, 1.444), (-.960, -1.260), (FB + 1.480, FB + 2.000)); X = np.arange(-4.300, 1.45, .574)
    for x in X[1:-1]: ebene_y(N.hu, M["dunkel_i"], box(x - .002, FB + .12, x + .002, FB + .87), -.6688, 1); ebene_y(N.hu, M["dunkel_i"], box(x - .002, FB + 1.49, x + .002, FB + 1.99), -.9588, 1)
    for x in X[:-1]: add_box(N.au, M["stahl_blank"], (.20, .016, .014), (x + .287, -.660, FB + .80)); add_box(N.au, M["stahl_blank"], (.20, .016, .014), (x + .287, -.950, FB + 1.53))
    for x, l, h, m in ((-3.70, .46, .42, "schwarz_i"), (-3.10, .46, .42, "schwarz_i"), (-1.75, .52, .50, "stahl_blank"), (-.60, .40, .34, "schwarz_i"), (.65, .46, .44, "stahl_blank")): add_box(N.au, M["stahl_matt"], (l, .42, h), (x, -1.04, FB + .915 + h / 2)); add_box(N.au, M[m], (l * .74, .006, h * .62), (x - l * .08, -.828, FB + .915 + h * .52)); add_box(N.au, M["anzeige_i"], (l * .16, .006, h * .5), (x + l * .40, -.828, FB + .915 + h * .55)); add_box(N.li, M["licht_taster"], (.012, .003, .012), (x + l * .40, -.8235, FB + .915 + h * .70))
    b_ = box(-2.70, -1.12, -2.30, -.76); ebene_z(N.hu, M["dunkel_i"], b_, FB + .9158, 1); tube(N.au, M["stahl_blank"], bau.fillet_path([(-2.5, -1.18, FB + .91), (-2.5, -1.18, FB + 1.18), (-2.5, -.98, FB + 1.16)], .05, 4), .012, 8); [add_lathe(N.au, M["keramik"], [(0.0, .004), (.030, .004), (.040, .075), (.036, .075), (.026, .010)], 14, mat4(np.eye(3), (-.10 + .095 * i, -.90, FB + .916))) for i in range(4)]; add_box(N.li, M["innenlicht"], (5.4, .030, .010), (-1.43, -.985, FB + 1.474))
    # Durchreiche zum Restaurant
    quader(N.hu, M["buche"], (2.268, 2.538), (-.131, -1.300), (FB, FB + 1.02)); quader(N.hu, M["stahl_blank"], (2.250, 2.570), (-.131, -1.300), (FB + 1.02, FB + 1.05)); quader(N.hu, M["buche"], (2.268, 2.538), (-.131, -1.300), (FB + 1.92, H)); RA.schrank(N, 2.560, 3.165, -1, .577, "buche", fugen=(2.86,), griffe=False); sch.innen(N.sm, "notbremse", (3.1665, -.86, FB + 1.62), Y_, Z_, X_); sch.innen(N.sm, "loescher", (3.1665, -.86, FB + 1.44), Y_, Z_, X_)


# ====================================================================== Ablauf
BAU = dict(W1=w1, W2=w2, W3=w3, W4=w4, W5=w5, W6=w6, W7=w7)


def im_kasten(mb, luft=.006, z0=0.0, wand=.031, z=(.60, .75, .90, 1.0, 1.10, 1.25, 1.60, 2.0, 2.4, 2.6, 2.8, 2.9, 3.0, 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8)):
    """Schneidet alles ab, was über die Innenseite der Außenhaut hinausragt (Schrankseiten, Säulen und Teppiche werden gerade gebaut).
    Querwände enden früher (wand): Genau von der Kante gesehen ist ihre Tiefe im Bild ungenau, dicht an der Haut schienen sie als feine Linien durch."""
    h = FL.halbprofil(.55, None, 400); i = np.argsort(h[:, 1]); hz, hy = h[i, 1] - z0, h[i, 0]; V = np.asarray(mb.verts, float); z = np.array([-9, *(np.array(z) - z0), 9.0]); ab = []; d_ = np.abs(V[:, 1]) - np.interp(V[:, 2], hz, hy); g0 = np.interp(z, hz, hy); g0[-1] = g0[-2] - 5 * (g0[-3] - g0[-2]) / .1

    def teile(P, d):          # Ecken mit Abstand d >= 0 behalten (Ort, Normale, Bildlage zusammen)
        out = []
        for k in range(len(P)):
            a, b, da, db = P[k - 1], P[k], d[k - 1], d[k]
            if (da >= 0) != (db >= 0): out.append(a + (b - a) * (da / (da - db)))
            if db >= 0: out.append(b)
        return np.array(out)
    for k, f in list(enumerate(mb.faces)):
        n = np.mean(np.asarray(mb.lnorm[k], float), axis=0); l = wand if abs(n[0]) > .9 or n[1] * V[f[0], 1] > .9 * abs(V[f[0], 1]) else luft          # Querwände und Rückseiten
        if not (d_[list(f)] > 1e-6 - l).any(): continue
        g = g0 - l; ab.append(k); uv = mb.uvs[k]; P = np.column_stack([V[f], np.asarray(mb.lnorm[k], float), np.asarray(uv, float) if uv is not None else np.zeros((len(f), 2))])
        for a, b, ga, gb in zip(z[:-1], z[1:], g[:-1], g[1:]):
            if P[:, 2].max() < a or P[:, 2].min() > b: continue
            Q = P
            for d in (lambda q: q[:, 2] - a, lambda q: b - q[:, 2], lambda q: ga + (q[:, 2] - a) / (b - a) * (gb - ga) - q[:, 1], lambda q: ga + (q[:, 2] - a) / (b - a) * (gb - ga) + q[:, 1]):
                if len(Q) >= 3: Q = teile(Q, d(Q))
            if len(Q) < 3: continue
            q = [Q[j] for j in range(len(Q)) if np.linalg.norm(Q[j, :3] - Q[j - 1, :3]) > 1e-6]
            if len(q) < 3: continue
            q = np.array(q); n = len(mb.verts); mb.verts.extend(q[:, :3].tolist()); mb.faces.append(list(range(n, n + len(q)))); mb.fmat.append(mb.fmat[k]); mb.lnorm.append(list(q[:, 3:6])); mb.uvs.append(None if uv is None else [tuple(e) for e in q[:, 6:]])
    ab = set(ab)
    for l in ("faces", "fmat", "lnorm", "uvs"): setattr(mb, l, [e for k, e in enumerate(getattr(mb, l)) if k not in ab])


def baue_innen(w, M, sch, L=None):
    """Innenraum eines Wagens (ohne Führerstand). Rückgabe Netze."""
    N = Netze(M, w); L = L or Lager(M)
    if w.name in BAU: BAU[w.name](N, sch, L)
    for m in (N.hu, N.au, N.li, N.sm): im_kasten(m)
    return N


class Geteilt:
    """Netze, die mehrere Wagen gemeinsam benutzen: Türflügel und WC-Kabinen."""

    def __init__(self, M, sch):
        self.M, self.sch, self.d = M, sch, {}

    def __call__(self, art):
        if art not in self.d:
            m = [RA.glastuer(self.M)] if art == "tuer2" else [RA.glastuer(self.M, RA.TUER_1)] if art == "tuer1" else RA.wc_rolli(self.M, self.sch) if art == "rolli" else RA.wc(self.M, self.sch, art); im_kasten(m[0], z0=FB) if art not in ("tuer1", "tuer2") else None; self.d[art] = [q.mesh(f"{'WC' if art not in ('tuer1', 'tuer2') else 'Innentuer'}_{art}_{i}") for i, q in enumerate(m)]
        return self.d[art]


def stelle(N, M, sch, name, parent, coll=None, geteilt=None, offen=False):
    """Baut die Objekte eines Wagens; Rückgabe Liste der beweglichen Teile [(Objekt, art, Weg)]."""
    G = geteilt or Geteilt(M, sch); aus = []; neu = lambda n, m, p: bau.new_object(n, m, coll, p)
    for k, n in dict(hu="Raum", au="Ausstattung", li="Licht", gl="Glas", sm="Schilder", re="Reservierung", lz="Laufschrift", sz="Sitze").items():
        mb = getattr(N, k)
        if len(mb): mb.build(f"{name}_{n}", coll, parent)
    for t in N.tueren:
        for i, s in enumerate((1, -1) if t["fluegel"] == 2 else (1,)):
            o = neu(f"{name}_Tuer_{t['name']}" + ("_LR"[i + 1] if t["fluegel"] == 2 else ""), G("tuer2" if t["fluegel"] == 2 else "tuer1")[0], parent); l = t["laengs"]; o.location = (t["x"], s * t["y"], FB + .004) if l is None else (t["x"] + s * t["y"], l, FB + .004); o.rotation_euler[2] = 0 if l is None else math.pi / 2; v = (0.0, s * t["weg"], 0.0) if l is None else (s * t["weg"], 0.0, 0.0); o["oeffnen_schieben"] = v; aus.append((o, "schieben", v))
    for c in N.wcs:
        if c["art"] == "rolli": a, (hu, li, tu) = None, G("rolli"); ort, dreh, achse, weg = (0, 0, FB), 0.0, (*RA.ROLLI_M, 0), RA.ROLLI_WEG
        else: hu, li, tu = G(c["art"]); ort, dreh = (c["x"], 0, FB), 0.0 if c["d"] > 0 else math.pi; achse, weg = (RA.WC_M[0], RA.WC_M[1] * c["art"], 0), RA.wc_weg() * c["art"]
        e = bau.empty(f"{name}_{c['name']}", coll, parent, ort); e.rotation_euler[2] = dreh; neu(f"{name}_{c['name']}_Kabine", hu, e); neu(f"{name}_{c['name']}_Licht", li, e); o = neu(f"{name}_{c['name']}_Tuer", tu, e); o.location = achse; o["oeffnen_drehen"] = weg; aus.append((o, "drehen", weg))
    if offen:
        for o, a, v in aus:
            if a == "schieben": o.location = np.array(o.location) + v
            else: o.rotation_euler[2] = v
    return aus


if __name__ == "__main__": z = anzahl(); print(z, sum(z.values())); print(len(alle_paare()), len(set(alle_paare())))
