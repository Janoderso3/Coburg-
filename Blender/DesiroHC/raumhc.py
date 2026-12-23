"""Bausteine für die Innenräume des Desiro HC: Verkleidungsbahnen, Fensterringe, Decke mit Lichtband, Ablagen, Türsäulen,
Glaswände, Bildschirme, Haltestangen, Böden und Stufen. Alle Funktionen arbeiten in Wagenkoordinaten (x, y, z);
side = +1 links, -1 rechts, Querprofile sind Folgen (|y|, z)."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flaechenhc as FL
import bau
import innenbilder as IB
import massehc as MA
import wagenhc as WG
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, extrude_2d, plane_map, mat4, rrect
from sitze612 import gitter

W = 1.300                             # halbe Innenbreite zwischen den Seitenverkleidungen
Z_D, Z_L = 3.410, 3.436               # Deckenmitte und Lichtband im Endwagen
DECKE = [(1.250, 3.200), (1.234, 3.256), (1.170, 3.310), (.780, 3.385)]          # Deckenschräge
X_, Y_, Z_ = np.eye(3)


# ======================================================================= Flächen
def bahn(mb, mat, prof, x0, x1, side=1, von=(0.0, 2.2), uv=0.0):
    """Streifen längs des Wagens über ein offenes Querprofil, sichtbar vom Punkt von = (|y|, z) aus."""
    p = np.asarray(prof, float) * [side, 1]; w = np.asarray(von, float) * [side, 1]; l = 0.0
    for a, b in zip(p[:-1], p[1:]):
        d = b - a; e = np.linalg.norm(d); n = np.array([0, d[1], -d[0]]); n = n if n[1:] @ (w - (a + b) / 2) > 0 else -n; P = np.array([[x0, *a], [x1, *a], [x1, *b], [x0, *b]]); U = np.array([[x0, l], [x1, l], [x1, l + e], [x0, l + e]]) / uv if uv else None; l += e; mb.add(P, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1)), uvs=U)


def _eben(mb, mat, geom, f, n, uv=0.0):
    for g in bau.as_polys(geom):
        P, T = bau.triangulate_2d(g)
        if len(T): N = np.tile(np.asarray(n, float), (len(P), 1)); mb.add(f(P), T.tolist(), mat, normals=N, flip_to=N, uvs=P / uv if uv else None)


def ebene_x(mb, mat, geom, x, n=1, uv=0.0): _eben(mb, mat, geom, lambda P: np.column_stack([np.full(len(P), x), P]), (n, 0, 0), uv)          # geom in (y, z)
def ebene_y(mb, mat, geom, y, n=1, uv=0.0): _eben(mb, mat, geom, lambda P: np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]]), (0, n, 0), uv)          # geom in (x, z)
def ebene_z(mb, mat, geom, z, n=1, uv=0.0): _eben(mb, mat, geom, lambda P: np.column_stack([P, np.full(len(P), z)]), (0, 0, n), uv)          # geom in (x, y)


def quader(mb, mat, x, y, z, r=0.0, **k): add_box(mb, mat, (abs(x[1] - x[0]), abs(y[1] - y[0]), abs(z[1] - z[0])), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2), r=r, seg=1 if r else 2, **k)
def saeulenkoerper(mb, mat, geom, z0, z1, caps=True): extrude_2d(mb, mat, geom, z1 - z0, plane_map((0, 0, z0), X_, Y_, Z_), caps=caps)          # geom in (x, y)
def platte_x(mb, mat, geom, x, d): extrude_2d(mb, mat, geom, abs(d), plane_map((x, 0, 0), Y_, Z_, X_ * np.sign(d)))          # geom in (y, z)
def platte_y(mb, mat, geom, y, d): extrude_2d(mb, mat, geom, abs(d), plane_map((0, y, 0), X_, Z_, Y_ * np.sign(d)))          # geom in (x, z)
def gespiegelt(geom, side): return geom if side > 0 else shapely.affinity.scale(geom, 1, -1, origin=(0, 0))


def senkrecht(mb, mat, pts, z0, z1, von, uv=0.0):
    """Senkrechte Wand über einem offenen Linienzug (x, y), sichtbar vom Punkt von aus."""
    p = np.asarray(pts, float); w = np.asarray(von, float); l = 0.0
    for a, b in zip(p[:-1], p[1:]):
        d = b - a; e = np.linalg.norm(d); n = np.array([d[1], -d[0]]); n = n if n @ (w - (a + b) / 2) > 0 else -n; P = np.array([[*a, z0], [*b, z0], [*b, z1], [*a, z1]]); mb.add(P, [(0, 1, 2, 3)], mat, flip_to=np.tile([*n, 0], (4, 1)), uvs=np.array([[l, z0], [l + e, z0], [l + e, z1], [l, z1]]) / uv if uv else None); l += e


def bogenwand(mb, mat, pts, z0, z1, aussen=1.0):
    """Glatte senkrechte Wand über einem Linienzug (x, y); aussen = Vorzeichen der sichtbaren Seite."""
    p = np.asarray(pts, float); t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0], 0 * t[:, 0]], 1) * aussen; n /= np.linalg.norm(n, axis=1, keepdims=True); m = len(p); P = np.vstack([np.column_stack([p, np.full(m, z0)]), np.column_stack([p, np.full(m, z1)])]); N = np.vstack([n, n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, normals=N, flip_to=N)


# ======================================================================= Fenster
def _ring(b, h, r, n=4):
    P, N = [], []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for a in np.linspace(0, math.pi / 2, n) + k * math.pi / 2: q = np.array([math.cos(a), math.sin(a)]); P.append([sx * (b / 2 - r), sz * (h / 2 - r)] + q * r); N.append(q)
    return np.array(P), np.array(N)


RING = 0.050                          # Breite des Rings um die Glaskante


def fensterloch(q, w=RING - .004):
    r = MA.F_RAND - w; return rrect(q[0] + r, q[2] + r, q[1] - r, q[3] - r, .075 + w, 4)


def fensterring(mb, M, side, q, w=None, z_wand=None):
    """Innenrahmen eines Fensters: schwarze Dichtung am Glas, weiße gerundete Laibung bis zur Verkleidung (|y| = w oder Funktion von z)."""
    f = w if callable(w) else (lambda z: np.full(np.shape(z), W if w is None else w)); s = MA.F_RAND; P, N = _ring(q[1] - q[0] - 2 * s, q[3] - q[2] - 2 * s, .075); c = np.array([(q[0] + q[1]) / 2, (q[2] + q[3]) / 2]); R = []
    for a, t in ((-.002, 0.0), (.008, .10), (.030, .80), (RING, 1.0)):
        p = c + P + N * a; ya = FL.wand(p[:, 1]) - .057; yi = f(p[:, 1]); R.append(np.column_stack([p[:, 0], side * (ya + (yi - ya) * t), p[:, 1]]))
    G = np.array(R); G = np.concatenate([G, G[:, :1]], 1); vz = 1.0 if side > 0 else -1.0; gitter(mb, G[:2], M["gummi"], None, (False, True), vz); gitter(mb, G[1:], M["innen_wand"], None, (False, True), vz)


def kippfluegel(mb, M, side, q):
    """Klappflügel von innen: breiter schwarzer Rahmen mit zwei Verriegelungen (nur 1462)."""
    c, b, y = (q[0] + q[1]) / 2, .60, float(FL.wand(q[3])) - .010; R = box(c - b, q[3] - .440, c + b, q[3] - .054).difference(rrect(c - b + .060, q[3] - .400, c + b - .060, q[3] - .100, .012, 2)); platte_y(mb, M["rahmen"], R, side * y, -side * .052)
    for s in (-1, 1): quader(mb, M["innen_schwarz"], (c + s * .33 - .075, c + s * .33 + .075), (side * (y - .052), side * (y - .070)), (q[3] - .096, q[3] - .068), r=.006); quader(mb, M["innen_schwarz"], (c + s * .33 - .030, c + s * .33 + .020), (side * (y - .066), side * (y - .082)), (q[3] - .108, q[3] - .060), r=.006)


def wand(mb, M, side, x0, x1, z0, z1, loecher=(), mat="innen_wand", y=W):
    g = box(x0, z0, x1, z1); g = g.difference(unary_union(list(loecher))) if len(loecher) else g; ebene_y(mb, M[mat], g, side * y, -side)


def wandfuge(mb, M, side, x, z0, z1, y=W): bahn(mb, M["fuge"], [(y - .0012, z0), (y - .0012, z1)], x - .0025, x + .0025, side)


def sockel(mb, M, side, x0, x1, z0, y=W):
    """Fußleiste: Aluminiumschiene, dunkler Luftschlitz der Heizung, graue Schräge bis zum Boden (Foto 1. Klasse)."""
    b = lambda m, *p, **k: bahn(mb, M[m], [(y + a, z0 + h) for a, h in p], x0, x1, side, **k); b("alu", (-.001, .345), (-.012, .338), (-.012, .292), (.0, .285)); b("innen_schwarz", (0, .285), (0, .250), von=(0, z0 + .2)); b("innen_grau", (0, .250), (-.045, .225), (-.045, .070)); b("innen_schwarz", (-.045, .070), (-.030, .062), (-.030, .0), von=(0, z0 + .03))


# ======================================================================= Decke und Ablagen
def deckenseite(mb, M, side, x0, x1, kante):
    """Obere Wand ab der Sturzkante (z = kante) und Deckenschräge bis |y| = 0,78."""
    bahn(mb, M["innen_wand"], [(W, kante), (W - .010, kante + .012), (1.225, kante + .014)], x0, x1, side, von=(1.0, 1.0)); bahn(mb, M["innen_wand"], [(1.225, kante + .014), (1.250, 3.200)], x0, x1, side); bahn(mb, M["innen_decke"], DECKE, x0, x1, side)


def deckenmitte(mb, li, M, x0, x1, felder):
    """Deckenmitte: Lochblechstreifen, dunkle Schiene, versenktes Lichtband mit Feldern [(xa, xb)…]."""
    for s in (1, -1):
        bahn(mb, M["innen_decke"], [(.780, 3.385), (.770, 3.387)], x0, x1, s); bahn(mb, M["lochblech"], [(.770, 3.387), (.570, 3.404)], x0, x1, s, uv=.048); bahn(mb, M["innen_decke"], [(.570, 3.404), (.476, Z_D)], x0, x1, s)
        bahn(mb, M["innen_dunkel"], [(.476, Z_D), (.470, Z_D + .020), (.376, Z_D + .020), (.370, Z_D)], x0, x1, s); bahn(mb, M["alu"], [(.446, Z_D + .012), (.440, Z_D + .002), (.420, Z_D + .002), (.414, Z_D + .012)], x0, x1, s); bahn(mb, M["innen_decke"], [(.370, Z_D), (.212, Z_D), (.192, Z_L)], x0, x1, s)
    r = x0
    for a, b in list(felder) + [(x1, x1)]:
        if a > r + .001: ebene_z(mb, M["innen_decke"], box(r, -.192, a, .192), Z_L - .002, -1); add_lathe(mb, M["innen_grau"], [(0.0, .004), (.050, .004), (.056, 0.0)], 14, mat4(np.column_stack([X_, -Y_, -Z_]), ((a + r) / 2, 0, Z_L - .002)), smooth=False)          # Lautsprecher
        if b > a: ebene_z(li, M["innenlicht"], box(a, -.192, b, .192), Z_L, -1)
        r = b


def lichtfelder(x0, x1, laenge=2.35, luecke=.34):
    n = max(1, round((x1 - x0 + luecke) / (laenge + luecke))); l = (x1 - x0 + luecke) / n - luecke; return [(x0 + i * (l + luecke), x0 + i * (l + luecke) + l) for i in range(n)]


def ablage(mb, gl, M, side, x0, x1, z, teilung=.95):
    """Gepäckablage: Aluminiumrohr vorn, Glasboden, schräge Konsolen mit Strebe; z = Höhe der Vorderkante."""
    tube(mb, M["alu"], np.array([[x0, side * .908, z], [x1, side * .908, z]]), .019, 10); bahn(mb, M["alu"], [(.925, z + .004), (.955, z - .004)], x0, x1, side, von=(1.0, 0)); bahn(mb, M["alu"], [(.925, z + .010), (.955, z + .002)], x0, x1, side, von=(1.0, 9)); p = np.array([[x0, side * .950, z + .001], [x1, side * .950, z + .001], [x1, side * 1.222, z - .034], [x0, side * 1.222, z - .034]])
    for n in (1.0, -1.0): gl.add(p + [0, 0, .003 * n], [(0, 1, 2, 3)], M["glas_innen"], flip_to=np.tile([0, 0, n], (4, 1)))
    k = max(2, int(round((x1 - x0) / teilung)) + 1)
    for x in np.linspace(x0 + .06, x1 - .06, k):
        extrude_2d(mb, M["alu"], Polygon([(.905, z + .010), (.905, z - .014), (1.226, z - .062), (1.226, z - .036)]), .018, plane_map((x - .009, 0, 0), (0, side, 0), Z_, X_)); extrude_2d(mb, M["alu"], Polygon([(.915, z + .006), (.930, z - .004), (1.244, z + .176), (1.246, z + .196)]), .012, plane_map((x - .006, 0, 0), (0, side, 0), Z_, X_))


def haken(mb, M, side, x, z, y=W):
    quader(mb, M["alu"], (x - .018, x + .018), (side * y, side * (y - .010)), (z - .018, z + .018), r=.004)
    for s in (-1, 1): tube(mb, M["alu"], np.array([[x + s * .010, side * (y - .008), z - .006], [x + s * .010, side * (y - .034), z - .014], [x + s * .010, side * (y - .040), z + .008]]), .0045, 5)


# ======================================================================= Säulen, Glas, Stangen
def saeule(mb, sm, M, sch, side, xs, xt, y0, z0, z1, art="griff"):
    """Türsäule zwischen Seitenwand und |y| = y0; xs = Seite zum Sitzraum, xt = Seite zur Tür. art: 'notruf' (Notbremse
    und Sprechstelle), 'griff' (Türnotöffnung) oder '' (glatt)."""
    d = 1.0 if xt > xs else -1.0; g = Polygon([(xs, 1.336), (xs, y0 + .02), (xs + d * .02, y0), (xt - d * .055, y0), (xt, y0 + .075), (xt, 1.336)]); saeulenkoerper(mb, M["innen_wand"], gespiegelt(g, side), z0 + .355, z1, caps=False); saeulenkoerper(mb, M["innen_grau"], gespiegelt(g.buffer(.002, join_style=2), side), z0, z0 + .355)
    ym = (max(y0 + .075, 1.075) + 1.325) / 2; F = lambda a, b, c, e: box(*sorted((side * (ym + a), side * (ym + b)))[:1], c, sorted((side * (ym + a), side * (ym + b)))[1], e); n = np.array([d, 0, 0]); u = np.array([0, d, 0]); at = lambda y, z, o=0.0: np.array([xt + d * o, side * (ym + y), z])
    ebene_x(mb, M["innen_grau"], F(-.040, .040, z0 + .440, z0 + 1.300).buffer(0), xt + d * .0010, d); ebene_x(mb, M["innen_dunkel"], F(-.030, .030, z0 + .455, z0 + 1.285), xt + d * .0018, d); tube(mb, M["edelstahl"], np.array([at(0, z0 + .470, -.004), at(0, z0 + 1.270, -.004)]), .0125, 8)          # Mulde mit Griffstange
    for i in range(3): quader(mb, M["innen_schwarz"], (xt + d * .002, xt + d * .004), (side * (ym - .045), side * (ym + .035)), (z0 + .245 - i * .022, z0 + .257 - i * .022))
    add_lathe(mb, M["innen_wand"], [(0.0, .006), (.016, .005), (.019, 0.0)], 12, mat4(bau.frame_from_axis(n), at(.055, z0 + .285, .002)))
    if not art: return
    platte_x(mb, M["innen_grau"], F(-.070, .070, z0 + 1.360, z0 + 1.830).buffer(-.012).buffer(.012, quad_segs=2), xt, d * .006)
    for a in (-.054, .054):
        for z in (z0 + 1.382, z0 + 1.808): add_lathe(mb, M["schraube"], [(0.0, .003), (.006, .002), (.0075, 0.0)], 8, mat4(bau.frame_from_axis(n), at(a, z, .006)), smooth=False)
    if art == "notruf":
        platte_x(mb, M["griff_rot"], F(-.044, .044, z0 + 1.640, z0 + 1.790), xt + d * .006, d * .018); quader(mb, M["rot_notruf"], (xt + d * .018, xt + d * .038), (side * (ym - .034), side * (ym + .034)), (z0 + 1.655, z0 + 1.690), r=.008); sch.innen(sm, "notbremse", at(0, z0 + 1.614, .0072), u, Z_, n, .9); sch.innen(sm, "sprechstelle", at(0, z0 + 1.505, .0072), u, Z_, n, 1.0)
        T = mat4(bau.frame_from_axis(n), at(0, z0 + 1.462, .007)); add_lathe(mb, M["gruen"], [(.011, .006), (.019, .006), (.022, 0.0)], 14, T); add_lathe(mb, M["schraube"], [(0.0, .008), (.010, .007), (.011, .004)], 12, T)
    else:
        platte_x(mb, M["griff_rot"], F(-.052, .052, z0 + 1.590, z0 + 1.790), xt + d * .006, d * .010); ebene_x(mb, M["rot_notruf"], F(-.034, .034, z0 + 1.612, z0 + 1.735), xt + d * .0168, d); quader(mb, M["rot_notruf"], (xt + d * .016, xt + d * .036), (side * (ym - .036), side * (ym + .036)), (z0 + 1.735, z0 + 1.768), r=.008)
        for z in (z0 + 1.52, z0 + 1.42): add_lathe(mb, M["schraube"], [(0.0, .004), (.009, .003), (.011, 0.0)], 10, mat4(bau.frame_from_axis(n), at(-.03, z, .006)), smooth=False)


def glaswand(mb, gl, M, x, side, ya, yb, z0, z1, decke=Z_D, klemmen=True, stange=.018):
    """Glasscheibe quer zum Wagen zwischen Stange (|y| = ya) und Säule oder Wand (yb); Stange bis zur Decke."""
    for n in (1, -1): ebene_x(gl, M["glas_innen"], box(*sorted((side * (ya + .035), side * yb))[:1], z0 + .025, sorted((side * (ya + .035), side * yb))[1], z1), x + n * .004, n)
    bahn_y = lambda a, b, z, h: quader(mb, M["alu"], (x - .011, x + .011), (side * a, side * b), (z, z + h)); bahn_y(ya, yb, z0, .030)
    if stange:
        tube(mb, M["edelstahl"], np.array([[x, side * ya, z0], [x, side * ya, decke]]), stange, 10); add_lathe(mb, M["edelstahl"], [(.018, .012), (.034, .009), (.036, 0.0)], 12, mat4(np.eye(3), (x, side * ya, z0)))
        if klemmen:
            for z in (z0 + .42, (z0 + z1) / 2 + .10, z1 - .16): quader(mb, M["alu"], (x - .016, x + .016), (side * (ya + .005), side * (ya + .085)), (z - .022, z + .022), r=.004)


def haltebuegel(mb, M, side, xw, x, y0=1.0, y1=1.16, z0=1.10, z1=2.75, r=.0165):
    """Dunkler, senkrechter Haltebügel an der Rückseite der Türsäule (Foto Mehrzweckbereich)."""
    tube(mb, M["daempfer_dunkel"], bau.fillet_path([(xw, side * y1, z0), (x, side * y0, z0), (x, side * y0, z1), (xw, side * y1, z1)], .07, 3), r, 8)


def handlauf(mb, M, pts, r=.0175, segs=8, ecke=.08): tube(mb, M["edelstahl"], bau.fillet_path([tuple(p) for p in pts], ecke, 3), r, segs)


def schlaufen(mb, M, x0, n=3, teilung=.30, z=Z_D):
    """Halteschlaufen an der Deckenschiene beidseits des Gangs."""
    for s in (1, -1):
        for i in range(n): x = x0 + i * teilung; quader(mb, M["innen_dunkel"], (x - .015, x + .015), (s * .420, s * .442), (z - .185, z + .005)); tube(mb, M["innen_dunkel"], np.array([(x - .012, s * .431, z - .180), (x - .052, s * .431, z - .285), (x + .052, s * .431, z - .285), (x + .012, s * .431, z - .180)]), .009, 5)


def abfall(mb, M, x, d, side, y0, y1, z0, z1):
    """Abfallbehälter aus Edelstahl, Vorderseite zeigt nach d."""
    quader(mb, M["edelstahl"], (x, x + d * .155), (side * y0, side * y1), (z0, z1), r=.010); xf = x + d * .156; ym = side * (y0 + y1) / 2; ebene_x(mb, M["innen_dunkel"], rrect(ym - .115, z1 - .180, ym + .115, z1 - .085, .012, 2), xf, d); platte_x(mb, M["edelstahl"], box(ym - .118, z1 - .088, ym + .118, z1 - .080), xf, d * .010); add_lathe(mb, M["schraube"], [(0.0, .004), (.008, .003), (.010, 0.0)], 10, mat4(bau.frame_from_axis((d, 0, 0)), (xf, ym, z1 - .040)), smooth=False)


# ======================================================================= Bildschirme
def bildschirm(mb, dm, M, sch, o, n, b=.440, rahmen=.028, tiefe=.045, mat="monitor"):
    """Flacher Bildschirm; o = Mitte der Rückseite, n = Blickrichtung (Einheitsvektor, waagerecht)."""
    n = np.asarray(n, float); u = np.cross(Z_, n); h = b * 9 / 16; R = np.column_stack([u, Z_, n]); o = np.asarray(o, float); add_box(mb, M[mat], (b + 2 * rahmen, h + 2 * rahmen, tiefe), o + n * tiefe / 2, r=.012, seg=1, rot=R); sch.bildschirm(dm, o + n * (tiefe + .0012), u, Z_, n, b, h)


def doppelmonitor(mb, dm, M, sch, x, z=Z_D, b=.480, y=0.0):
    """Von der Decke hängender Doppelbildschirm in heller, unten schmalerer Haube (Foto Mehrzweckbereich)."""
    h = b * 9 / 16; zu = z - .400; g = bau.smooth_poly([(y - .250, zu), (y + .250, zu), (y + .335, z - .02), (y - .335, z - .02)], .055, 4).union(box(y - .300, z - .10, y + .300, z + .02)); platte_x(mb, M["monitor_weiss"], g, x - .075, .150)
    for d in (1, -1): f = bau.smooth_poly([(y - .228, zu + .032), (y + .228, zu + .032), (y + .282, zu + .345), (y - .282, zu + .345)], .040, 4); platte_x(mb, M["monitor"], f, x + d * .075, d * .004); sch.bildschirm(dm, (x + d * .0803, y, zu + .185), (0, d, 0), Z_, (d, 0, 0), .438, .246)


# ======================================================================= Böden und Stufen
def boden(mb, M, geom, z, mat="boden"): ebene_z(mb, M[mat], geom, z, 1, IB.BODEN if mat == "boden" else .5)


def stufenkante(mb, M, pts, z, breite=.045):
    """Helle Trittkante entlang eines Linienzugs (x, y); die Stufe liegt links des Linienzugs."""
    p = [np.asarray(q, float) for q in pts]
    for a, b in zip(p[:-1], p[1:]):
        d = b - a; l = np.linalg.norm(d); d = d / l; n = np.array([-d[1], d[0]]); m = (a + b) / 2; R = np.column_stack([[*d, 0], [*n, 0], Z_]); add_box(mb, M["innen_kante"], (l, breite, .005), (*(m + n * (breite / 2 - .003)), z + .0020), rot=R); add_box(mb, M["innen_kante"], (l, .005, .034), (*(m - n * .0015), z - .0150), rot=R)


def matte(mb, sm, M, sch, x0, x1, side, y0, y1, z, pfeil=1):
    """Fußmatte am Einstieg: schwarzer Belag im Aluminiumrahmen, Pfeil, gelbe Kante an der Tür."""
    a, b = sorted((side * y0, side * y1)); ebene_z(mb, M["alu"], box(x0, a, x1, b).difference(box(x0 + .055, a + .030, x1 - .055, b - .030)), z + .003, 1); ebene_z(mb, M["boden_dunkel"], box(x0 + .055, a + .030, x1 - .055, b - .030), z + .002, 1, .5); sch.innen(sm, "pfeil", ((x0 + x1) / 2, side * (y0 + y1) / 2, z + .0045), (0, -pfeil, 0), (pfeil, 0, 0), Z_, .85)
    a, b = sorted((side * (y1 + .012), side * (y1 + .075))); ebene_z(mb, M["gelb"], box(x0 + .02, a, x1 - .02, b), z + .003, 1); a, b = sorted((side * (y1 + .075), side * 1.395)); ebene_z(mb, M["alu"], box(x0 - .10, a, x1 + .10, b), z + .001, 1)


def stellfeld(mb, sm, M, sch, x0, x1, side, y0, y1, z, zeichen="rad_boden", k=.72, dreh=1):
    """Gestrichelter weißer Rahmen mit Zeichen auf dem Boden."""
    a, b = sorted((side * y0, side * y1)); g = []; n = max(2, int(round((x1 - x0) / .34))); m = max(2, int(round((b - a) / .30)))
    for i in range(n): x = x0 + (i + .25) * (x1 - x0) / n; g += [box(x, a, x + .5 * (x1 - x0) / n, a + .035), box(x, b - .035, x + .5 * (x1 - x0) / n, b)]
    for i in range(m): y = a + (i + .25) * (b - a) / m; g += [box(x0, y, x0 + .035, y + .5 * (b - a) / m), box(x1 - .035, y, x1, y + .5 * (b - a) / m)]
    for x, sx in ((x0, 1), (x1, -1)):
        for y, sy in ((a, 1), (b, -1)): g += [box(*sorted((x, x + sx * .11))[:1], sorted((y, y + sy * .035))[0], sorted((x, x + sx * .11))[1], sorted((y, y + sy * .035))[1]), box(sorted((x, x + sx * .035))[0], sorted((y, y + sy * .11))[0], sorted((x, x + sx * .035))[1], sorted((y, y + sy * .11))[1])]
    ebene_z(mb, M["bodenzeichen"], unary_union(g), z + .0015, 1); sch.innen(sm, zeichen, ((x0 + x1) / 2, side * (y0 + y1) / 2, z + .0020), (dreh, 0, 0), (0, dreh, 0), Z_, k)


def tuerkopf(mb, li, M, side, x0, x1, tuer, z=2.935):
    """Abgesenkter Kasten über der Tür zwischen den Säulen mit Türsignal, Lautsprecher und Leuchte (Foto Einstieg)."""
    q = [(1.345, z), (1.120, z + .004), (1.000, z + .008), (.955, z + .018), (.922, z + .044), (.908, z + .085), (.902, 3.361)]; p = np.array(q); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n = np.where((n @ [0, 1.0] > 0)[:, None], -n, n); n[-1] = (-1, 0); n /= np.linalg.norm(n, axis=1, keepdims=True); m = len(p)
    P = np.array([[x, side * y, h] for x in (x0, x1) for y, h in p]); N = np.array([[0, side * a, c] for x in (x0, x1) for a, c in n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], M["innen_wand"], normals=N, flip_to=N)
    k = Polygon(q + [(.902, 3.46), (1.345, 3.46)]).buffer(0); k = k if side > 0 else shapely.affinity.scale(k, -1, 1, origin=(0, 0)); ebene_x(mb, M["innen_wand"], k, x0, -1); ebene_x(mb, M["innen_wand"], k, x1, 1)
    bahn(mb, M["innen_decke"], [(.902, 3.361), (.780, 3.385)], x0, x1, side)
    xm = (tuer[0] + tuer[1]) / 2 - .42; T = mat4(np.column_stack([X_, -Y_, -Z_]), (xm, side * 1.165, z + .004)); add_lathe(mb, M["griff_rot"], [(.036, .012), (.058, .009), (.066, 0.0)], 18, T); add_lathe(li, M["licht_tuersignal"], [(0.0, .015), (.024, .015), (.036, .012)], 18, T); add_box(mb, M["innen_grau"], (.130, .030, .006), (xm + .42, side * 1.200, z + .002)); ebene_z(mb, M["lochblech"], box(xm - .34, side * 1.165 - .035, xm - .20, side * 1.165 + .035), z + .0005, -1, .05)


def endwand(mb, dm, sm, M, sch, x, d, z0, decke, kante, w=W, monitor=.78, tuer=(-.35, .30), z1=None, offen=-1):
    """Wand am Wagenübergang mit Durchgang, Schiebetür (offen, seitlich geparkt) und Bildschirm; d = Richtung in den Raum."""
    q = [(w, kante)] + list(decke); voll = Polygon([(-w, z0), (w, z0)] + q + [(-a, b) for a, b in q[::-1]]).buffer(0).union(box(-w - .03, z0 - .05, w + .03, kante + .02)); oben = z0 + 2.02 if z1 is None else z1; loch = rrect(tuer[0], z0 - .2, tuer[1], oben, .05, 3); ebene_x(mb, M["innen_wand"], voll.difference(loch), x, d)
    ring = unary_union([loch.buffer(.030, join_style=1).difference(loch)]).intersection(box(-9, z0, 9, 9)); platte_x(mb, M["innen_grau"], ring, x, d * .014); bau.extrude_2d(mb, M["innen_grau"], loch.buffer(.002).difference(loch).intersection(box(-9, z0, 9, 9)), .10, plane_map((x, 0, 0), Y_, Z_, X_ * -d))
    ebene_x(mb, M["innen_wand"], rrect(-.52, z0 - .02, .52, z0 + 2.06, .10, 3).difference(loch), x - d * .058, -d)          # Rückseite zum Faltenbalg
    b = tuer[1] - tuer[0] + .06; ym = tuer[1] + .035 + b / 2 if offen > 0 else tuer[0] - .035 - b / 2; platte_x(mb, M["innen_wand"], box(ym - b / 2, z0 + .02, ym + b / 2, oben + .03), x + d * .016, d * .024); ebene_x(mb, M["innen_dunkel"], rrect(ym - .19, z0 + 1.02, ym + .19, z0 + 1.80, .04, 3), x + d * .0412, d)
    tube(mb, M["edelstahl"], np.array([(x + d * .055, ym - offen * (b / 2 - .06), z0 + .85), (x + d * .055, ym - offen * (b / 2 - .06), z0 + 1.25)]), .010, 6); quader(mb, M["alu"], (x, x + d * .050), (min(tuer[0], ym - b / 2), max(tuer[1], ym + b / 2)), (oben + .030, oben + .075))
    if monitor: bildschirm(mb, dm, M, sch, (x, monitor, z0 + 1.60), (d, 0, 0))
    for nm, y, z in (("loescher_l", tuer[1] + .115 if offen < 0 else tuer[0] - .115, z0 + 1.42),): sch.innen(sm, nm, (x + d * .002, y, z), (0, d, 0), Z_, (d, 0, 0), .8)
