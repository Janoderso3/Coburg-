"""Schüttgutwagen Falns 121 der DB Cargo: Länge über Puffer 13,04 m, Drehzapfenabstand 7,70 m, 90 m³, Sattel 49 Grad, vier Entladeklappen.
Maße aus dem Güterwagenkatalog der DB Cargo (Klappenlänge, Öffnungsbreite, Höhe), Form nach dem Werkfoto und der Zeichnung der Reihe Falns.

Die vier Klappen hängen oben am Kasten und schwenken unten nach außen; das Schüttgut ist ein eigenes Netz und rutscht dabei heraus."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, rohr, quader, balken, blech, i_profil, ebene_x, ebene_y
import bau
from bau import MeshBuilder, add_lathe, cylinder, extrude_2d, mat4, plane_map
import anschriften_gw as AN
import ende_gw as EN
import ladung as LA

LUEP, DZ, XK, XP = 13.040, 7.700, 5.900, 6.520
ZO, XO = 4.307, 6.060          # Oberkante, halbe Kastenlänge oben
K0, K1, KM, AUF = .179, 5.504, 2.8415, 27.0          # Klappen: Kanten, Mitte, Öffnungswinkel (unten 4,30 m Gesamtbreite)
ACHSE = (1.440, 2.335)          # Drehachse der Klappen (|y|, z)
WAND = np.array([(.950, 4.300), (1.474, 3.680), (1.496, 2.385)])          # Außenwand (|y|, z)
STIRN = [(6.052, 4.300), (6.052, 3.485), (5.905, 3.465), (5.548, 2.900), (5.548, .960)]          # Stirnwand (x, z)
FIRST, FUSS = 2.560, (1.420, .930)          # Sattel
Z_LAST = .935          # Fußpunkt der Ladung: dorthin sinkt sie beim Öffnen


def y_wand(z): return float(np.interp(z, WAND[::-1, 1], WAND[::-1, 0]))


def _tafel(mb, mat, inn, geom, o, u, v, n, d=.008):
    """Ebenes Blech: geom in (u, v) ab o, Außenseite n, Dicke nach innen; die Innenseite bekommt den Stoff inn."""
    o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); extrude_2d(mb, mat, geom, d, plane_map(o - n * d, u, v, n)); P, F = bau.triangulate_2d(geom); P = np.asarray(P); mb.add(o - n * (d + .0015) + P[:, :1] * u + P[:, 1:2] * v, [tuple(f) for f in F], inn, flip_to=np.tile(-n, (len(P), 1)))


def _stirn(M, la):
    """Ein Wagenende (+x): Stirnwand mit Schräge und Steifen, Bühne, Griffe, Tritte, Puffer."""
    mb = MeshBuilder(); st = M["gw_stahl"]; yw = lambda z: y_wand(z) - .010
    laengs(mb, la, Polygon(doppelt([(yw(3.485), 3.485), (yw(3.680), 3.680), (.940, 4.300)])), 6.044, 6.052); ebene_x(mb, st, Polygon(doppelt([(yw(3.485), 3.485), (yw(3.680), 3.680), (.940, 4.300)])), 6.0425, -1)
    for (xa, za), (xb, zb) in zip(STIRN[1:3], STIRN[2:4]):
        p = np.array([(xa, -yw(za), za), (xa, yw(za), za), (xb, yw(zb), zb), (xb, -yw(zb), zb)]); n = np.array([-(za - zb), 0, xa - xb]); n = n / np.linalg.norm(n) * (1 if n[2] > 0 else -1); blech(mb, la, p, .008); mb.add(p + n * .0056, [(0, 1, 2, 3)], st, flip_to=np.tile(n, (4, 1)))
    U = Polygon(doppelt([(1.440, .960), (1.440, 2.335), (yw(2.385), 2.385), (yw(2.9), 2.900)])); laengs(mb, la, U, 5.540, 5.548); ebene_x(mb, st, U, 5.5385, -1)
    quader(mb, la, (6.052, 6.096), (-.930, .930), (4.236, 4.300)); quader(mb, la, (6.052, 6.090), (-1.450, 1.450), (3.485, 3.560)); quader(mb, la, (5.548, 5.700), (-1.450, 1.450), (2.545, 2.700), r=.006); quader(mb, la, (5.548, 5.610), (-1.430, 1.430), (1.930, 1.990))
    for s in (1, -1):
        for y in (.420, 1.180): quer(mb, la, Polygon([(5.548, 2.700), (5.700, 2.700), (6.040, 3.485), (5.905, 3.465), (5.548, 2.900)]), s * y - .005, s * y + .005)
        for y in (.420, 1.000): quader(mb, la, (5.548, 5.640), (s * y - .035, s * y + .035), (1.345, 2.545))
        quader(mb, la, (5.500, 5.612), (s * 1.440, s * 1.532), (2.395, 2.650), r=.006); quader(mb, la, (5.540, 5.590), (s * 1.375, s * 1.452), (.960, 2.340)); quader(mb, la, (5.548, XK - .010), (s * 1.255, s * 1.267), (.900, 1.300)); quader(mb, la, (5.548, XK - .010), (s * 1.215, s * 1.300), (1.300, 1.312))
        # Klappengestänge an der Kastenecke
        balken(mb, la, (5.655, s * 1.470, .960), (5.655, s * 1.150, 1.190), .085, .016); [cylinder(mb, M["gw_schwarz"], (5.625, s * y, z), (5.690, s * y, z), .036, 12) for y, z in ((1.462, .966), (1.160, 1.183))]; balken(mb, la, (5.690, s * 1.160, 1.183), (5.690, s * .420, 1.250), .060, .014)
        # Haltebügel und Tritte
        rohr(mb, la, [(5.800, s * 1.290, 1.200), (5.800, s * 1.290, 2.480), (5.800, s * .950, 2.480), (5.800, s * .950, 1.330)], .0175, .16, 10, 5); rohr(mb, la, [(5.800, s * 1.290, 2.330), (6.010, s * 1.290, 2.330), (6.010, s * 1.290, 1.610), (5.800, s * 1.290, 1.610)], .0145, .07, 8)
        EN.rost(mb, M, (XK - .040, XK + .230), (s * 1.060, s * 1.390), .500); [quader(mb, la, (XK + .070, XK + .110), (s * y - .008, s * y + .008), (.485, .960)) for y in (1.090, 1.350)]; EN.rost(mb, M, (XK + .012, XK + .200), (s * 1.120, s * 1.390), .905)
    EN.rost(mb, M, (5.556, XK + .030), (-1.250, 1.250), 1.345); EN.zug_stoss(mb, M, la, XK, XP, zh=.880); EN.kopfstueck(mb, la, XK, 1.300, .860, 1.300); return mb


def wagen(M, la):
    """Alle festen Teile ohne Drehgestelle, Klappen und Ladung."""
    mb = MeshBuilder(); st, sw = M["gw_stahl"], M["gw_schwarz"]; (y0, z0), (y1, z1), (y2, z2) = WAND; l1, l2 = math.hypot(y1 - y0, z0 - z1), math.hypot(y2 - y1, z1 - z2); f = l2 / (z1 - z2); E = [(5.548, 0), (5.548, .515 * f), (5.905, 1.080 * f), (XO, 1.100 * f), (XO, l2)]
    for s in (1, -1):
        v1, v2 = np.array([0, s * (y0 - y1), z0 - z1]) / l1, np.array([0, s * (y1 - y2), z1 - z2]) / l2; n1, n2 = np.array([0, s * v1[2], -s * v1[1]]), np.array([0, s * v2[2], -s * v2[1]]); n1[2], n2[2] = abs(n1[2]), abs(n2[2])
        _tafel(mb, la, st, box(-XO, 0, XO, l1), (0, s * y1, z1), (1, 0, 0), v1, n1); _tafel(mb, la, st, Polygon(E + [(-a, b) for a, b in E[::-1]]), (0, s * y2, z2), (1, 0, 0), v2, n2)
        extrude_2d(mb, la, box(-.030, .010, .030, l1 - .020), .004, plane_map((0, s * y1, z1), (1, 0, 0), v1, n1)); extrude_2d(mb, la, box(-.045, .050, .045, l2 - .004), .004, plane_map((0, s * y2, z2), (1, 0, 0), v2, n2))
        laengs(mb, la, Polygon([(s * a, b) for a, b in ((.905, 4.262), (.905, 4.302), (.952, 4.316), (.990, 4.282), (.972, 4.262), (.946, 4.290))]).buffer(0), -XO - .036, XO + .036); laengs(mb, la, Polygon([(s * a, b) for a, b in ((1.450, 2.365), (1.516, 2.365), (1.522, 2.378), (1.500, 2.400), (1.450, 2.400))]), -5.560, 5.560)
        for x0, w, h, z in ((-s * .300, .170, .150, 2.620),): quader(mb, la, (x0 - w / 2, x0 + w / 2), (s * 1.488, s * 1.504), (z - h / 2, z + h / 2)); quader(mb, sw, (x0 - .055, x0 + .055), (s * 1.500, s * 1.5055), (z - .045, z + .045))
        # Untergestell unter dem Klappenfuß, Mittelsäule, Verschlusshaken
        laengs(mb, la, Polygon([(s * a, b) for a, b in ((1.290, .928), (1.432, .928), (1.432, .790), (1.418, .790), (1.418, .914), (1.290, .914))]), -5.545, 5.545); quader(mb, la, (-.112, .112), (s * 1.300, s * 1.452), (.790, 2.345)); [quader(mb, sw, (-.060, .060), (s * 1.452, s * 1.470), (z - .05, z + .05), r=.008) for z in (1.15, 1.98)]; quader(mb, M["gw_gelb"], (-.030, .030), (s * 1.452, s * 1.500), (.960, 1.040), r=.008)
        H = Polygon([(s * a, b) for a, b in ((1.370, .905), (1.405, .850), (1.480, .800), (1.555, .806), (1.588, .850), (1.586, .915), (1.566, .944), (1.548, .930), (1.562, .905), (1.556, .868), (1.530, .852), (1.490, .858), (1.440, .902), (1.430, .930))]).buffer(0)
        for e in (1, -1):
            for x in (-2.250, -1.125, 0.0, 1.125, 2.250): laengs(mb, sw, H, e * KM + x - .038, e * KM + x + .038); cylinder(mb, sw, (e * KM + x - .060, s * 1.405, .845), (e * KM + x + .060, s * 1.405, .845), .032, 10)
        cylinder(mb, sw, (-5.560, s * 1.405, .845), (5.560, s * 1.405, .845), .016, 8, caps=False); EN.seilhaken(mb, M, -s * .950, s, 1.436, .790)
        # Sattel und Trennwände
        for e in (1, -1): a, b = e * .172, e * 5.540; p = np.array([(a, 0, FIRST), (b, 0, FIRST), (b, s * FUSS[0], FUSS[1]), (a, s * FUSS[0], FUSS[1])]); blech(mb, st, p, .008); laengs(mb, st, Polygon([(0, FIRST), (s * 1.450, FIRST), (s * 1.450, .930), (s * FUSS[0], .930)]), e * .164, e * .172)
    quer(mb, st, Polygon([(0, 3.250), (.176, 2.760), (.176, 2.300), (-.176, 2.300), (-.176, 2.760)]), -1.470, 1.470); [cylinder(mb, st, (x, -1.468, 3.560), (x, 1.468, 3.560), .024, 10, caps=False) for x in (-3.2, 3.2)]
    for x in (-4.95, -2.30, -1.20, 1.20, 2.30, 4.95): laengs(mb, la, Polygon([(-1.330, .925), (1.330, .925), (0, 2.450)]).difference(box(-.16, 1.25, .16, 1.60)), x - .004, x + .004)
    for s in (1, -1): laengs(mb, la, i_profil(s * .330, .935, 1.215, .140, .014, .010), -XK + .014, XK - .014)
    for e in (1, -1):
        quader(mb, la, (e * 3.560, e * 4.140), (-1.300, 1.300), (.905, 1.200)); laengs(mb, la, Polygon([(-1.300, 1.200), (1.300, 1.200), (.250, 2.250), (-.250, 2.250)]), e * 3.83, e * 3.87); add_lathe(mb, la, [(0.0, -.012), (.150, -.012), (.180, 0.0), (.180, .020)][::-1], 24, mat4(None, (e * 3.85, 0, .905))); [quader(mb, la, (e * 3.85 - .17, e * 3.85 + .17), (s * .780, s * .920), (.897, .910)) for s in (1, -1)]
    K = _stirn(M, la); mb.extend(K); mb.extend(K, np.diag([-1.0, -1, 1, 1]))
    # Handbremse auf der vorderen Bühne, Bremsausrüstung
    quader(mb, la, (5.850, 5.905), (-.045, .045), (1.340, 2.120), r=.006); rohr(mb, M["gw_gelb"], [(5.8775, 0, 2.110), (5.8775, 0, 2.200), (5.8775, .200, 2.235), (5.8775, .200, 2.360)], .0135, .03, 8); EN.luftbehaelter(mb, M, (-1.05, .62, .700), (.35, .62, .700), .165); EN.luftbehaelter(mb, M, (-1.05, -.62, .720), (-.10, -.62, .720), .135); EN.steuerventil(mb, M, .75, -.55, .74)
    for e in (1, -1): EN.bremszylinder(mb, M, e * 1.85, 0, .74, .150, .300, -e)
    for s in (1, -1): EN.umstellhebel(mb, M, la, s * .550, s, 1.436, .690, "gw_rot", 30); EN.loeseruf(mb, M, s, -s * 1.70, 1.45, .74)
    rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (4.9, -.24, .870), (.75, -.24, .840), (-4.9, .24, .870), (-XK + .02, .300, 1.052)], .0165, .10, 8); return mb


def klappe(M, la):
    """Eine Entladeklappe der Seite +y; Ursprung in der Mitte der Drehachse, für alle vier Plätze gleich."""
    mb = MeshBuilder(); h = (K1 - K0) / 2; Q = Polygon([(1.430, 2.350), (1.462, 2.354), (1.484, 2.340), (1.496, 2.305), (1.500, 2.240), (1.500, .990), (1.490, .935), (1.464, .908), (1.448, .915), (1.455, .965), (1.455, 2.250), (1.430, 2.305)]); laengs(mb, la, Q, -h, h); ebene_y(mb, M["gw_stahl"], box(-h + .004, .965, h - .004, 2.250), 1.4535, -1)
    for e in (1, -1): quader(mb, la, (e * (h - .030), e * h), (1.498, 1.507), (.990, 2.240))
    cylinder(mb, la, (-h + .060, 1.530, .893), (h - .060, 1.530, .893), .0165, 10); [quader(mb, la, (x - .012, x + .012), (1.470, 1.532), (.886, .912)) for x in (-1.6875, -.5625, .5625, 1.6875, -2.52, 2.52)]
    mb.localize((0, *ACHSE)); return mb


def ladung(mb, M, saat=4, hoch_=.62):
    """Schüttgut mit vier Kegeln und den Seitenflächen hinter den Klappen; Ursprung in Höhe Z_LAST."""
    m = M["schutt"]; y0, z0 = 1.080, 4.085; LA.haufen(mb, m, -6.030, 6.030, y0, ZO, (-4.2, -1.45, 1.45, 4.2), hoch_, saat, nx=62, ny=12, tief=ZO - z0)
    for s in (1, -1):
        for (ya, za), (yb, zb) in zip(((y0, z0 + .03), (1.446, 3.680), (1.452, 2.40)), ((1.446, 3.680), (1.452, 2.40), (1.440, Z_LAST))): x = 6.030 if zb > 3 else 5.530; n = np.array([0, s * (za - zb), yb - ya]); n[2] = abs(n[2]); n = n / np.linalg.norm(n); P = np.array([(-x, s * ya, za), (x, s * ya, za), (x, s * yb, zb), (-x, s * yb, zb)]); mb.add(P, [(0, 1, 2, 3)], m, uvs=np.stack([P[:, 0], P[:, 2]], 1) / 1.35, flip_to=np.tile(n, (4, 1)))
    mb.localize((0, 0, Z_LAST)); return mb


def stoffe(M): M["gw_stahl"] = neu("GW Stahl innen", srgb(112, 104, 98), rough=.52, metal=.45); return M


# ======================================================================= Anschriften; gebaut für die Seite +y, die andere ist um 180 Grad gedreht
def blaetter(T, k, f):
    D = AN.DATEN["falns"]; T.neu(k("cm"), AN.raster_cm(("CM2", "CM3", "CM4"), ("58,5", "59,5", "59,5"), f)); T.neu("oh", AN.oh())


def schilder_wand(T, mb, logo, h=.77, b=3.20):
    """Halterzeichen auf der leicht geneigten Oberwand links; h, b = größte Höhe und Breite."""
    W, H = T.M[logo]; h = min(h, b * H / W); (y1, z1), (y2, z2) = WAND[1:]; T.seite(mb, logo, 1, -5.040 + h * W / H / 2, 3.170, y_wand(3.170), h=h, n=np.array([0, z1 - z2, y2 - y1]) / math.hypot(z1 - z2, y2 - y1), anker="m")


def schilder_links(T, mb, k, nr):
    """Klappe links aus Sicht des Betrachters (Seite +y, Hälfte +x)."""
    S = lambda n, x, z, b: T.seite(mb, n, 1, x, z, 1.500, b); S(k("raster"), -5.180, 2.030, .800); S(k("cm"), -3.680, 2.050, .560); S(nr, -3.680, 1.610, .860); S(k("aufsetz"), -5.420, 1.640, .150); S(k("raum"), -4.840, 1.690, .320); S(k("eigen"), -4.840, 1.480, .320); S(k("lueb"), -4.850, 1.340, .340); S("zettel", -4.620, 1.120, .340); S(k("rampe"), -4.080, 1.050, .260); S(k("berg"), -3.760, 1.060, .180); S(k("bogen"), -3.520, 1.050, .260); S(k("dz"), -1.900, 1.060, .360); mb.localize((KM, *ACHSE)); return mb


def schilder_rechts(T, mb, k):
    """Klappe rechts (Seite +y, Hälfte -x)."""
    S = lambda n, x, z, b: T.seite(mb, n, 1, x, z, 1.500, b); S("oh", 3.380, 1.620, .860); S(k("halter"), 4.500, 2.130, .640); S(k("gewicht"), 4.720, 1.900, .340); S(k("rev"), 4.560, 1.680, .540); S(k("bremse"), 4.640, 1.520, .400); mb.localize((-KM, *ACHSE)); return mb
