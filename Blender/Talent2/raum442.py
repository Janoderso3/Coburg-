"""Bausteine für den Fahrgastraum des Talent 2: gewölbte Seitenwände mit Fensterrahmen, zwei Deckenhöhen mit Leuchten und
Lüftungsgittern, Gepäckablagen, orange Haltestangen mit Glasscheiben, silbergraue Türschränke, Podeste mit Rampe, Stufen, Portal am
Übergang. Wagenkoordinaten (x, y, z), side = +1 links, -1 rechts.

Die Verkleidung liegt T = 75 mm hinter der Außenhaut und folgt deren 6-m-Bogen. Formen und Maße stammen aus den Pressefotos des
Franken-Thüringen-Express (11.09.2012, entzerrt), dem Heft SIGNAL 3/2012 und den Fotos der Baureihe 1442 bei der DB; siehe README."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flaechen442 as FL
import bau
import masse442 as MA
import raumhc as R
from bau import add_box, add_lathe, tube, cylinder, mat4, rrect, plane_map, extrude_2d
from raumhc import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, senkrecht, gespiegelt, _ring
from sitze612 import gitter
from wagen import region
from wagen442 import Z_GANG, portal

T = 0.075                             # Verkleidung hinter der Außenhaut
_zs = np.linspace(0.45, 3.30, 190); _dw = (FL.W(_zs + 3e-3) - FL.W(_zs - 3e-3)) / 6e-3; _nl = np.hypot(1.0, _dw); _ZI, _YI = _zs + T * _dw / _nl, FL.W(_zs) - T / _nl          # Innenfläche: Höhe und halbe Breite
GB = np.arange(0.62, 3.00, 0.17)
KEIN = np.array([])


def wy(z): return np.interp(z, _ZI, _YI)


def yb(z): return float(wy(z)) + .015          # halbe Breite eines Bodens in Höhe z: bis knapp hinter die Verkleidung, nie durch die Außenhaut


def za(z): return np.interp(z, _ZI, _zs)          # Höhe auf der Außenhaut, deren Innenpunkt in Höhe z liegt


def spiegel(g, side): return g if side > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))          # Form in (y, z)


class Decke:
    """Deckenquerschnitt über (|y|, z): Kehle ab der Wandhöhe zk, Leuchten, Lüftungsgitter, weiße Mitte."""

    def __init__(self, zk, kehle, zl, zg, mitte, licht=(.652, .474), gitter=(.452, .343)):
        self.zk = zk; self.kehle = FL.glatt([(float(wy(zk)), zk)] + kehle, 3); self.licht = np.array([(licht[0], zl), (licht[1], zl + .003)]); self.gitter = np.array([(gitter[0], zg), (gitter[1], zg + .002)]) if gitter else np.zeros((0, 2)); self.mitte = np.array(mitte, float); self.linie = np.vstack([self.kehle, self.licht, self.gitter, self.mitte])

    def z(self, y): l = self.linie[::-1]; return float(np.interp(abs(y), l[:, 0], l[:, 1]))

    def umriss(self, unten):
        """Querschnitt des Innenraums als Polygon (y, z) ab der Höhe unten."""
        z = np.linspace(unten, self.zk, 12); h = np.vstack([np.stack([wy(z), z], 1), self.linie[1:]]); return Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0)


TIEF = Decke(2.720, [(1.284, 2.776), (1.236, 2.846), (1.150, 2.906), (1.020, 2.945), (.800, 2.966), (.664, 2.974)], 2.977, 2.985, [(.333, 2.989), (0.0, 3.000)])          # über Niederflur, Podesten und Türräumen
HOCH = Decke(3.020, [(1.232, 3.047), (1.150, 3.086), (.950, 3.140), (.760, 3.182), (.664, 3.196)], 3.199, 3.207, [(.333, 3.211), (0.0, 3.220)])          # über dem Hochflur
FST = Decke(3.010, [(1.243, 3.068), (1.215, 3.135), (1.150, 3.200), (1.040, 3.255), (.940, 3.290), (.880, 3.305)], 3.309, 0, [(.644, 3.334), (.580, 3.344), (.300, 3.356), (0.0, 3.360)], licht=(.872, .652), gitter=None)          # Führerstand
SEITEN = {(s, e): FL.Seite(s, e) for s in (1, -1) for e in (False, True)}


def querschnitt(side, ya, z0, D, rand=.004, zo=None, aussen=None, n=9):
    """Fläche quer zum Wagen zwischen |y| = ya und Wand bzw. Decke D (y, z); aussen(z) = andere Außenkante, zo = Oberkante."""
    f = aussen or (lambda z: float(wy(z)) - rand); p = [(f(q), float(q)) for q in np.linspace(z0, D.zk, n)] + [(min(a - rand, f(b)), b - rand * .5) for a, b in D.linie[1:] if a > ya + .01] + [(ya, D.z(ya) - rand * .5), (ya, z0)]; g = Polygon(p).buffer(0); g = g.intersection(box(-9, -9, 9, zo)) if zo else g; return spiegel(g, side)


def flaeche_glatt(mb, mat, prof, x0, x1, side, von=(0.0, 2.2)):
    """Längsbahn über ein glattes Querprofil (|y|, z) mit weichen Normalen, sichtbar vom Punkt von = (|y|, z) aus."""
    p = np.asarray(prof, float); t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); v = np.asarray(von, float) - p; n = np.where((np.einsum("ij,ij->i", n, v) < 0)[:, None], -n, n); m = len(p)
    P = np.array([[x, side * a, b] for x in (x0, x1) for a, b in p]); N = np.array([[0, side * a, b] for _ in (0, 1) for a, b in n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, normals=N, flip_to=N)


# ======================================================================= Seitenwand und Fenster
def fensterloch(q):
    r = MA.F_RAHMEN - .030; return rrect(q[0] + r, q[2] + r, q[1] - r, q[3] - r, MA.F_R + .012, 5)


def fensterrahmen(mb, M, side, q):
    """Innenrahmen: breite schwarze Dichtung am Glas, gerundete helle Laibung bis zur Verkleidung (Pressefoto FTX)."""
    S = SEITEN[side, False]; f = MA.F_RAHMEN; P, N = _ring(q[1] - q[0] - 2 * f, q[3] - q[2] - 2 * f, MA.F_R - .018, 5); c = np.array([(q[0] + q[1]) / 2, (q[2] + q[3]) / 2]); G = []
    for a, d in ((-.026, .044), (-.004, .052), (.006, .055), (.013, .067), (.022, .0735), (.029, T), (.033, T - .0008)):          # letzter Punkt liegt 3 mm hinter dem Wandausschnitt
        p = c + P + N * a; G.append(S.place(p[:, 0], p[:, 1], -d))
    G = np.array(G); G = np.concatenate([G, G[:, :1]], 1); vz = 1.0 if side > 0 else -1.0; gitter(mb, G[:3], M["gummi"], None, (False, True), vz); gitter(mb, G[2:], M["innen_wand"], None, (False, True), vz)


def wand(mb, M, side, x0, x1, z0, z1, loecher=(), mat="innen_wand"):
    g = box(x0, float(za(z0)), x1, float(za(z1))); g = g.difference(unary_union(list(loecher))) if len(loecher) else g; region(mb, SEITEN[side, False], g, M[mat], KEIN, GB, off=-T, innen=True)


def wandfuge(mb, M, side, x, z0, z1): region(mb, SEITEN[side, False], box(x - .002, float(za(z0)), x + .002, float(za(z1))), M["innen_fuge"], KEIN, GB, off=-T - .0010, innen=True)


def leiste(mb, mat, side, x0, x1, pts, von=(0.0, 2.2), uv=0.0):
    """Längsleiste vor der Wand; pts = Folge (Abstand vor der Wand, z)."""
    bahn(mb, mat, [(float(wy(z)) - a, z) for a, z in pts], x0, x1, side, von=von, uv=uv)


def heizkanal(mb, M, side, x0, x1, z0):
    """Grauer Heizkanal am Boden mit einer Lochreihe, darüber die Trägerschiene der freitragenden Sitze (Foto Fahrradplatz)."""
    h = lambda *p: [(a, z0 + b) for a, b in p]; leiste(mb, M["alu"], side, x0, x1, h((0, .335), (.024, .328), (.024, .262), (0, .255))); leiste(mb, M["innen_schwarz"], side, x0, x1, h((0, .255), (.004, .215))); leiste(mb, M["sitz_rahmen"], side, x0, x1, h((.0, .215), (.078, .196))); leiste(mb, M["heizkanal"], side, x0, x1, h((.078, .196), (.090, .040)), uv=.156); leiste(mb, M["innen_schwarz"], side, x0, x1, h((.090, .040), (.070, .036), (.070, 0.0)), von=(0, z0 + .02))


def abschnitt(mb, M, w, side, x0, x1, zb, D):
    """Seitenwand eines Abschnitts mit Fenstern, Paneelfugen und Heizkanal; zb = Bodenhöhe, D = Decke darüber."""
    F = [q for q in w.fenster(side) if x0 - .02 < (q[0] + q[1]) / 2 < x1 + .02]; wand(mb, M, side, x0, x1, zb, D.zk, [fensterloch(q) for q in F]); heizkanal(mb, M, side, x0, x1, zb)
    for q in F:
        fensterrahmen(mb, M, side, q)
        for x in (q[0] - .085, q[1] + .085):
            if x0 + .06 < x < x1 - .06: wandfuge(mb, M, side, x, zb + .34, D.zk)
        wandfuge(mb, M, side, (q[0] + q[1]) / 2, zb + .34, q[2] - .006)
    return F


def sims(mb, M, side, x0, x1, haken_=True):
    """Umlaufende Leiste über den Fenstern des Niederflurteils mit Blechhaken darunter (Pressefoto FTX: alle 45 cm)."""
    bahn(mb, M["innen_wand"], [(float(wy(2.708)), 2.708), (1.262, 2.700), (1.250, 2.688), (1.250, 2.642), (1.264, 2.630), (float(wy(2.630)), 2.630)], x0, x1, side, von=(.9, 2.67)); n = int((x1 - x0) / .46)
    if haken_: [haken(mb, M, side, x0 + (x1 - x0 - (n - 1) * .46) / 2 + i * .46, 2.612) for i in range(n)]


def haken(mb, M, side, x, z):
    """Doppelhaken aus Blech."""
    y = float(wy(z)); quader(mb, M["saeule_hell"], (x - .020, x + .020), (side * (y + .003), side * (y - .012)), (z - .020, z + .020))
    for e in (-1, 1): quader(mb, M["saeule_hell"], (x + e * .014 - .004, x + e * .014 + .004), (side * (y - .010), side * (y - .040)), (z - .020, z - .012)); quader(mb, M["saeule_hell"], (x + e * .014 - .004, x + e * .014 + .004), (side * (y - .034), side * (y - .040)), (z - .014, z + .004))


def steckdose(mb, M, side, x, z=2.560):
    """Schutzkontaktsteckdose mit silbernem Rahmen."""
    y = float(wy(z)); add_box(mb, M["stange_alu"], (.080, .010, .080), (x, side * (y - .004), z), r=.006, seg=1); T_ = mat4(bau.frame_from_axis((0, -side, 0)), (x, side * (y - .009), z)); add_lathe(mb, M["innen_schwarz"], [(.006, -.012), (.0205, -.012), (.0205, .001), (.026, .001), (.027, 0.0)], 16, T_, smooth=False)


# ======================================================================= Decke
FELD = .780                           # Teilung der Leuchten (Pressefoto FTX)


def decke(mb, li, M, D, x0, x1, kehle=None, kuppel=()):
    """Decke von x0 bis x1: beidseits einzelne Leuchten mit blanken Zwischenstücken, schwarzes Lüftungsgitter, weiße Mitte mit Querfugen.
    kehle = Abschnitte (x0, x1), in denen die Kehle bis zur Wand reicht; kuppel = Lagen der Kamerakuppeln."""
    n = max(1, int(round((x1 - x0) / FELD))); l = (x1 - x0) / n; c = (0, 1.6)
    for s in (1, -1):
        for a, b in ([(x0, x1)] if kehle is None else kehle): flaeche_glatt(mb, M["innen_decke"], D.kehle, a, b, s, c)
        k, p, g, m = D.kehle[-1], D.licht, D.gitter, D.mitte; bahn(mb, M["leuchte_rahmen"], [k, p[0]], x0, x1, s, von=c); bahn(mb, M["leuchte_rahmen"], [p[1], g[0]], x0, x1, s, von=c); bahn(mb, M["decke_gitter"], g, x0, x1, s, von=c, uv=.109); bahn(mb, M["leuchte_rahmen"], [g[1], m[0]], x0, x1, s, von=c); bahn(mb, M["innen_decke"], m, x0, x1, s, von=c)
        for i in range(n): u, v = x0 + i * l + .070, x0 + (i + 1) * l - .070; bahn(li, M["innenlicht"], p, u, v, s, von=c); [bahn(mb, M["leuchte_rahmen"], p, q, r, s, von=c) for q, r in ((u - .070, u), (v, v + .070))]
        for i in range(1, max(1, int((x1 - x0) / 2.09))): x = x0 + i * (x1 - x0) / max(1, int((x1 - x0) / 2.09)); bahn(mb, M["innen_fuge"], m - [0, .0012], x - .0018, x + .0018, s, von=c); [bahn(mb, M["innen_fuge"], D.kehle[-7:] - [0, .0012], x - .0018, x + .0018, s, von=c) for a, b in ([(x0, x1)] if kehle is None else kehle) if a < x < b]
    for x in kuppel: T_ = mat4(np.column_stack([X_, -Y_, -Z_]), (x, 0, D.z(0) - .001)); add_lathe(mb, M["innen_grau"], [(.050, .012), (.066, .008), (.070, 0.0)], 18, T_); add_lathe(mb, M["monitor"], [(0, .052), (.022, .047), (.040, .030), (.050, .012)], 18, T_)


def ablage(mb, M, side, felder, yv, zv, yh, zh, rv=.031, rh=.012, mat="ablage", bogen=1.35, d=1):
    """Gepäckablage aus Feldern (x0, x1): helles Rohr vorn, Stange hinten, geschlitzte Platte, Querträger zwischen den Feldern, flacher
    Bügel über dem Rohr. yv, zv = Mitte des vorderen Rohrs, yh, zh = hintere Stange; d = Richtung (x), in der der Bügel endet."""
    a0, a1 = min(q[0] for q in felder), max(q[1] for q in felder); tube(mb, M["ablage_rohr"], np.array([[a0, side * yv, zv], [a1, side * yv, zv]]), rv, 12); tube(mb, M["ablage_rohr"], np.array([[a0, side * yh, zh], [a1, side * yh, zh]]), rh, 8); e = np.array([yh - yv, zh - zv]); e /= np.linalg.norm(e); n = np.array([-e[1], e[0]]); n = n if n[1] > 0 else -n; p, q = np.array([yv, zv]) + e * rv * .8 - n * .006, np.array([yh, zh]) - e * rh * .6
    for x0, x1 in felder:
        x0, x1 = x0 + .022, x1 - .022; k = max(1, round((x1 - x0) / .140))
        for h, w in ((0.0, -1), (.018, 1)): A, B = p + n * h, q + n * h; P = np.array([[x0, side * A[0], A[1]], [x1, side * A[0], A[1]], [x1, side * B[0], B[1]], [x0, side * B[0], B[1]]]); mb.add(P, [(0, 1, 2, 3)], M[mat], uvs=np.array([[0, 0], [k, 0], [k, 1], [0, 1]], float), flip_to=np.tile([0, side * w * n[0], w * n[1]], (4, 1)))
        for x, w in ((x0, -1.0), (x1, 1.0)): P = np.array([[x, side * a, b] for a, b in (p, q, q + n * .018, p + n * .018)]); mb.add(P, [(0, 1, 2, 3)], M["ablage_flosse"], flip_to=np.tile([w, 0, 0], (4, 1)))
        if bogen:          # flacher Bügel: steigt an und fällt am Ende zum Rohr ab
            xe, xa = (x1 - .03, x1 - .03 - min(bogen, x1 - x0 - .2)) if d > 0 else (x0 + .03, x0 + .03 + min(bogen, x1 - x0 - .2)); o = FL.glatt([(xa, .0), (xa + (xe - xa) * .30, .040), (xa + (xe - xa) * .62, .058), (xa + (xe - xa) * .86, .050), (xe, .004)], 3); u = [(x, h * .55 - .004) for x, h in o[::-1]]; extrude_2d(mb, M["ablage_flosse"], Polygon([tuple(v) for v in o] + u).buffer(0), .010, plane_map((0, side * (yv + .004) - .005, zv + rv - .004), X_, Z_, Y_))
    for x in sorted({round(v, 3) for q_ in felder for v in q_}):          # Querträger mit Ansatz an der Wand
        x = min(max(x, a0 + .024), a1 - .024); yw = float(wy(zh)); extrude_2d(mb, M["ablage_rohr"], Polygon([(yv, zv + rv * .75), (yv, zv - rv * .95), (yh, zh - rh - .010), (yw + .004, zh - .020), (yw + .004, zh + .040), (yh, zh + rh + .012)]).buffer(0), .044, plane_map((x - .022, 0, 0), (0, side, 0), Z_, X_))


def blende(mb, sm, M, sch, x, z=2.862, zeichen=None):
    """Cremefarbene Blende zwischen hoher und tiefer Decke am Beginn der Stufen, darauf blaue Wegweiser; der Hochflur liegt auf der Seite +x."""
    g = HOCH.umriss(z); ebene_x(mb, M["innen_wand"], g, x, 1); ebene_x(mb, M["innen_wand"], TIEF.umriss(z), x - .055, -1); y = float(wy(z)); ebene_z(mb, M["innen_wand"], box(x - .055, -y, x, y), z, -1)
    if zeichen: sch.innen(sm, zeichen, (x + .002, 0, (z + HOCH.z(0)) / 2 - .01), (0, 1, 0), Z_, (1, 0, 0), 1.0)


# ======================================================================= Böden, Stufen, Podeste
def flaeche_z(mb, mat, pts, z, uv=.5):
    """Bodenstück aus Eckpunkten (x, y, z) oder (x, y) in der Höhe z."""
    P = np.array([(*p, z) if len(p) == 2 else p for p in pts], float); f = mb.add(P, [tuple(range(len(P)))], mat, flip_to=np.tile([0, 0, 1.0], (len(P), 1)), uvs=P[:, :2] / uv); return f


def rampe(mb, M, punkte, zb=None, mat="boden", kante=True):
    """Rampe im Gang über Stützpunkte (x, halbe Breite, z) mit heller Kantenlinie; zb = Boden darunter: Seitenflächen bis dort."""
    for (a, u, h), (b, v, k) in zip(punkte[:-1], punkte[1:]):
        P = np.array([[a, -u, h], [b, -v, k], [b, v, k], [a, u, h]]); mb.add(P, [(0, 1, 2, 3)], M[mat], flip_to=np.tile([0, 0, 1.0], (4, 1)), uvs=P[:, :2] / (.80 if mat == "boden" else .5))
        for s in (1, -1):
            if zb is not None and max(h, k) > zb + .004: Q = np.array([[a, s * u, zb], [b, s * v, zb], [b, s * v, k], [a, s * u, h]]); mb.add(Q, [(0, 1, 2, 3)], M["sockel"], flip_to=np.tile([0, s, 0.0], (4, 1)))
            if kante: Q = np.array([[a, s * u, h + .002], [b, s * v, k + .002], [b, s * (v - .012), k + .002], [a, s * (u - .012), h + .002]]); mb.add(Q, [(0, 1, 2, 3)], M["innen_kante"], flip_to=np.tile([0, 0, 1.0], (4, 1)))


def querleiste(mb, M, x, y, z, b=.022, neigung=0.0, mat="innen_kante"): add_box(mb, M[mat], (b, 2 * y, .004), (x, 0, z + .001), rot=bau.rot_y(neigung) if neigung else None)


STREIFEN = .055                       # Breite der orangen Kantenleiste
Y_KANTE = .285                        # Innenkante der Leiste neben dem Gang


def podest(mb, M, xg, d, z_vorn, zg, zp, tuer, stufe=None):
    """Sitzpodeste beidseits des Gangs am Wagenende. xg = Übergangsmitte, d = Richtung (x) in den Wagen, z_vorn = Boden davor,
    tuer: Das Podest endet am Türraum (Leiste läuft zum Fuß der Haltestange), sonst mit senkrechter Leiste. stufe = Höhe einer Stufe vor der
    Rampe (Türraum des Wagens mit WC). e = Abstand von der Übergangsmitte."""
    X = lambda e: xg + d * e; vorn = 2.950; ye = .385 if tuer else .345; ek = 2.350 if tuer else 2.600; zb = zp - .002; K = lambda e: float(np.interp(e, [ek, vorn], [Y_KANTE, ye])); g_ = MA.L_FUGE / 2 + .10; steig = .1228
    ez = z_vorn if stufe is None else stufe; eo = (zg - ez) / steig          # Länge der Rampe
    if tuer: el = vorn if stufe is None else vorn - .02; pr = [(X(el), K(el) - .004, ez), (X(max(ek, el - eo)), K(max(ek, el - eo)) - .004, ez + min(eo, el - ek) * steig)] + ([(X(el - eo), Y_KANTE - .004, zg)] if el - eo < ek - .01 else []); er = el - eo
    else: ef = vorn + .560; H = lambda e: min(zg, ez + (ef - e) * steig); er = ef - eo; pr = [(X(ef), .500, ez), (X(vorn), ye - .004, H(vorn)), (X(ek), Y_KANTE - .004, H(ek)), (X(er), Y_KANTE - .004, zg)]
    rampe(mb, M, pr, None); mb_ = pr[-1]; rampe(mb, M, [mb_, (X(g_), Y_KANTE - .004, zg)], None)
    if not tuer: rampe(mb, M, pr[:2], z_vorn, kante=False)
    unten = (lambda e: (min(zg, ez + (el - e) * steig) if e < el else z_vorn) - .02) if tuer else (lambda e: H(e) - .02)          # Sockel folgt dem Gangboden und ragt nicht in die Drehgestellbucht
    for s in (1, -1):
        P = [(X(g_), s * Y_KANTE), (X(ek), s * Y_KANTE), (X(vorn), s * ye), (X(vorn), s * yb(zp)), (X(g_), s * yb(zp))]; g = Polygon(P).buffer(0); ebene_z(mb, M["boden"], g, zb, 1, .80); ebene_x(mb, M["sockel"], querschnitt(s, ye, z_vorn, TIEF, -.012, zb), X(vorn), d); E = sorted({g_, vorn, *(e for e in (er, ek, el if tuer else vorn) if g_ < e < vorn)})
        for a, b in zip(E[:-1], E[1:]): V = np.array([(X(a), s * K(a), unten(a + 1e-6)), (X(b), s * K(b), unten(b - 1e-6)), (X(b), s * K(b), zb), (X(a), s * K(a), zb)]); mb.add(V, [(0, 1, 2, 3)], M["sockel"], flip_to=np.tile([0, -s, 0.0], (4, 1)))
        o = [(X(g_ + .10), s * Y_KANTE), (X(ek), s * Y_KANTE), (X(vorn + .006), s * ye), (X(vorn + .006), s * (ye + STREIFEN)), (X(ek - .02), s * (Y_KANTE + STREIFEN)), (X(g_ + .10), s * (Y_KANTE + STREIFEN))]; R.saeulenkoerper(mb, M["stange"], Polygon(o).buffer(0), zp - .022, zp + .008); add_box(mb, M["innen_kante"], (.012, yb(zp) - ye - STREIFEN, .034), (X(vorn + .004), s * (yb(zp) + ye + STREIFEN) / 2, zp - .012))
        if tuer: add_box(mb, M["stange"], (.095, .080, .150), (X(vorn + .030), s * (ye + .026), zp - .060), r=.012, seg=1)          # Fuß der Haltestange
        else: extrude_2d(mb, M["stange"], rrect(s * (ye + STREIFEN / 2) - STREIFEN / 2, zp - .140, s * (ye + STREIFEN / 2) + STREIFEN / 2, zp + .008, .020, 3), .012, plane_map((X(vorn + .004), 0, 0), Y_, Z_, X_ * d))
    if tuer and stufe is not None:          # eine flach gewölbte Stufe mit oranger Kante vor der Rampe
        b = K(el) + .004; L = [(X(el + .055 * (1 - (q / b) ** 2)), q) for q in np.linspace(-b, b, 9)]; senkrecht(mb, M["sockel"], L, z_vorn, ez, (X(9), 0)); ebene_z(mb, M["boden"], Polygon(L + [(X(el) - d * .002, b), (X(el) - d * .002, -b)]).buffer(0), ez, 1, .80)
        for (x, u), (y, v) in zip(L[:-1], L[1:]): P = np.array([[x, u, ez + .004], [y, v, ez + .004], [y - d * .042, v, ez + .004], [x - d * .042, u, ez + .004]]); mb.add(P, [(0, 1, 2, 3)], M["stange"], flip_to=np.tile([0, 0, 1.0], (4, 1))); P = np.array([[x + d * .003, u, ez + .004], [y + d * .003, v, ez + .004], [y + d * .003, v, ez - .034], [x + d * .003, u, ez - .034]]); mb.add(P, [(0, 1, 2, 3)], M["stange"], flip_to=np.tile([d, 0, 0.0], (4, 1)))
    n = -d * math.atan(steig)          # helle Querleisten auf der Rampe
    if tuer: q = [e for e in (2.600, 2.220) if er < e < el - .10]; querleiste(mb, M, X(el - .015), K(el) - .010, ez + .015 * steig, .030, -n)
    else: q = [2.950, 2.600, 2.220, 1.840]; querleiste(mb, M, X(ef - .034), .488, ez + .034 * steig, .060, -n)
    for e in q: querleiste(mb, M, X(e), K(e) - .012, (ez + (el - e) * steig) if tuer else H(e), .020, -n)
    querleiste(mb, M, X(er), Y_KANTE - .012, zg, .020); return X(vorn)


def stufen(mb, M, f, z0, z1, sx, hb, aussen):
    """Drei Stufen vom Türraum zum Hochflur; sx = Lagen s der Setzstufen von oben, hb = halbe Breiten, aussen = halbe Breite der Sockel daneben."""
    n = len(sx); h = (z1 - z0) / n; sag = lambda i: .055 if i == n - 1 else .0

    def linie(i): b = hb[i]; y = np.linspace(-b, b, 9 if sag(i) else 2); return [(f(sx[i] + sag(i) * (1 - (q / b) ** 2)), q) for q in y]
    for i in range(n):
        L = linie(i); zo = z1 - i * h; senkrecht(mb, M["sockel"], L, zo - h, zo, (f(sx[i] + 9), 0)); d = np.sign(f(1.0) - f(0.0))
        for (a, u), (b, v) in zip(L[:-1], L[1:]): P = np.array([[a, u, zo + .004], [b, v, zo + .004], [b - d * .042, v, zo + .004], [a - d * .042, u, zo + .004]]); mb.add(P, [(0, 1, 2, 3)], M["stange"], flip_to=np.tile([0, 0, 1.0], (4, 1))); P = np.array([[a + d * .003, u, zo + .004], [b + d * .003, v, zo + .004], [b + d * .003, v, zo - .034], [a + d * .003, u, zo - .034]]); mb.add(P, [(0, 1, 2, 3)], M["stange"], flip_to=np.tile([d, 0, 0.0], (4, 1)))
        if i < n - 1: M_ = linie(i + 1); ebene_z(mb, M["boden"], Polygon(L + M_[::-1]).buffer(0), zo - h, 1, .80)
    x0, x1 = f(sx[0]), f(sx[-1])
    for s in (1, -1):
        senkrecht(mb, M["sockel"], [(x0, s * hb[0]), (x1, s * hb[-1])], z0, z1, ((x0 + x1) / 2, 0)); senkrecht(mb, M["sockel"], [(x1, s * hb[-1]), (x1, s * aussen)], z0, z1, (f(sx[-1] + 9), s)); d = np.sign(x1 - x0)
        R.saeulenkoerper(mb, M["ablage_rohr"], Polygon([(x0, s * hb[0]), (x1 + d * .004, s * hb[-1]), (x1 + d * .004, s * aussen), (x1 - d * .034, s * aussen), (x1 - d * .034, s * (hb[-1] + .036)), (x0, s * (hb[0] + .030))]).buffer(0), z1 - .024, z1 + .010)


# ======================================================================= Haltestangen, Glas, Abfall, Bildschirm
Y_ST, Y_STO, Y_S = .405, .650, .850          # Haltestange am Fuß und an der Decke, Innenkante der Türschränke
R_ST = .0170


def stangenlinie(z0, D, ys=Y_ST):
    """Verlauf der Haltestange (|y|, z): unten senkrecht, oben nach außen gebogen (Pressefoto FTX und SIGNAL 3/2012)."""
    zo = D.z(Y_STO) + .004; k = Y_ST - ys; return FL.glatt([(ys, z0), (ys, (z0 + 1.72) / 2), (ys, 1.720), (ys + .040 + k * .3, 2.100), (ys + .116 + k * .6, 2.500), (Y_STO, zo)], 4)


def glasstange(mb, gl, M, x, side, z0, D, zg=None, ys=Y_ST, stutzen=(.30, 2.700), scheibe=True):
    """Orange Haltestange vom Boden z0 bis zur Decke; daran hält sie an zwei Stutzen mit Kugelkopf die Glasscheibe bis zum Türschrank (ab zg)."""
    p = stangenlinie(z0, D, ys); tube(mb, M["stange"], np.column_stack([np.full(len(p), x), side * p[:, 0], p[:, 1]]), R_ST, 10); add_lathe(mb, M["stange"], [(R_ST, .016), (.030, .012), (.032, 0.0)], 14, mat4(np.column_stack([X_, -Y_, -Z_]), (x, side * Y_STO, D.z(Y_STO) + .001))); zu = z0 if zg is None else zg
    for z in stutzen:
        z = zu + z if z < 1 else z; y = float(np.interp(z, p[:, 1], p[:, 0])); a, b = np.array([x, side * y, z]), np.array([x, side * (y + .135), z]); cylinder(mb, M["stange"], a, b, .0135, 10); add_lathe(mb, M["stange"], [(0, -.026), (.015, -.021), (.0245, -.009), (.0245, .009), (.015, .021), (0, .026)], 12, mat4(bau.frame_from_axis((0, side, 0)), b))
    if scheibe:
        q = p[p[:, 1] > zu + .06]; q = np.vstack([[np.interp(zu + .06, p[:, 1], p[:, 0]), zu + .06], q]); q = q[q[:, 1] < D.z(Y_S) - .012]; g = spiegel(Polygon([(a + .045, b) for a, b in q] + [(Y_S, D.z(Y_S) - .012), (Y_S, zu + .06)]).buffer(0), side)
        for n in (1, -1): ebene_x(gl, M["glas_innen"], g, x + n * .004, n)


def eimer(mb, sm, M, sch, x, d, y0, y1, z0, z1):
    """Abfallbehälter mit schrägem Klappdeckel an einer Fläche quer zum Wagen; d = Richtung (x) nach vorn, y0 < y1."""
    g = Polygon([(0, z0), (.145, z0), (.158, z1 - .085), (.030, z1), (0, z1)]); extrude_2d(mb, M["abfall"], g, y1 - y0, plane_map((x, y0, 0), (d, 0, 0), Z_, Y_)); add_box(mb, M["fuge"], (.0015, y1 - y0 - .012, .004), (x + d * .1575, (y0 + y1) / 2, z1 - .100)); e = np.array([d * (.030 - .158), 0, .085]); e /= np.linalg.norm(e); n = np.array([e[2] * d, 0, abs(e[0])]); o = np.array([x + d * .094, (y0 + y1) / 2, z1 - .0425]) + n * .0015; sch.innen(sm, "abfall", o, (0, d, 0), e, n, 1.0)


def monitor(mb, dm, M, sch, o, n, b=.305):
    """Fahrgastbildschirm 4:3 in hellgrauem Gehäuse mit breitem Rand; o = Mitte der Rückseite, n = Blickrichtung (waagerecht)."""
    n = np.asarray(n, float); u = np.cross(Z_, n); h = b * .75; B = np.column_stack([u, Z_, n]); o = np.asarray(o, float); add_box(mb, M["monitor_weiss"], (b + .100, h + .104, .070), o + n * .035, r=.014, seg=1, rot=B); ra = rrect(-b / 2 - .008, -h / 2 - .008, b / 2 + .008, h / 2 + .008, .006, 2); extrude_2d(mb, M["monitor"], ra, .0016, plane_map(o + n * .0695, u, Z_, n)); sch.bildschirm(dm, o + n * .0722, u, Z_, n, b, h)


def prospekte(mb, M, x, d, y, z):
    """Halter mit Faltblättern an der Glasscheibe."""
    add_box(mb, M["weiss"], (.012, .235, .200), (x + d * .010, y, z), r=.003, seg=1)
    for i, m in enumerate(("griff_rot", "pult", "griff_rot")): add_box(mb, M[m], (.006, .062, .150), (x + d * .019, y + (i - 1) * .074, z + .030)); add_box(mb, M["weiss"], (.010, .070, .080), (x + d * .024, y + (i - 1) * .074, z - .055), r=.002, seg=1)


def laufschrift(mb, zv, M, sch, x, y, z, d, b=.98, z_decke=None):
    """Einzeilige Laufschriftanzeige mit bernsteinfarbenen Punkten in hellgrauem Gehäuse; zeigt das Zugziel der Seitenanzeige."""
    import beschriftung442 as BH
    h = b * BH.INNEN[1] / BH.INNEN[0]; g = bau.smooth_poly([(y - b / 2 - .150, z - h / 2 - .026), (y + b / 2 + .150, z - h / 2 - .026), (y + b / 2 + .185, z + h / 2 + .026), (y - b / 2 - .185, z + h / 2 + .026)], .020, 3); g = g.union(box(y - .30, z, y + .30, z_decke)) if z_decke else g; platte_x(mb, M["monitor_weiss"], g, x - .030, .060); f = box(y - b / 2 - .012, z - h / 2 - .010, y + b / 2 + .012, z + h / 2 + .010); platte_x(mb, M["monitor"], f, x + d * .030, d * .002); sch.flach(zv, None, (x + d * .0332, y, z), (0, d, 0), Z_, (d, 0, 0), b, h, sch.ziel, sch._zielfeld(BH.FELD_INNEN))


def stange_senkrecht(mb, M, x, y, z0, z1, r=.0165, mat="stange_alu"):
    tube(mb, M[mat], np.array([[x, y, z0], [x, y, z1 + .004]]), r, 10)
    for z, s in ((z0, 1), (z1, -1)): add_lathe(mb, M[mat], [(r, .014), (.032, .010), (.034, 0.0)], 14, mat4(np.column_stack([X_, s * Y_, s * Z_]), (x, y, z)))


# ======================================================================= Türraum
def tuerschrank(mb, sm, M, sch, side, xt, d, z0, laenge, voll=True):
    """Schrank neben der Tür (xt = Türkante, d = Richtung (x) von der Tür weg, laenge = Tiefe bis zum Sitzraum). Zum Türraum silbergrau: Mulde mit
    gelboranger Griffstange, Luftgitter, bei voll dazu Notbremse, Notentriegelung, Schlüsselschalter und Sprechstelle; zum Sitzraum cremefarben."""
    a = lambda q: xt + d * q; n = np.array([-d, 0, 0.0]); u = np.array([0, -d, 0.0]); B = np.column_stack([u, Z_, n]); D = TIEF; F = querschnitt(side, Y_S, z0, D, aussen=lambda z: float(FL.W(min(z, 2.87))) - .034); mu = spiegel(rrect(1.075, z0 + .490, 1.262, z0 + 1.660, .030, 4), side); platte_x(mb, M["saeule"], F.difference(mu), a(.080), -d * .065); ebene_x(mb, M["saeule_hell"], mu.buffer(.004), a(.0795), -d)
    senkrecht(mb, M["saeule"], [(a(.015), side * Y_S), (a(min(.210, laenge)), side * Y_S)], z0, D.z(Y_S), (a(0), 0))
    bahn(mb, M["innen_schwarz"], [(float(FL.W(z)) - .099, z) for z in np.linspace(z0 - .06, 2.950, 16)], *sorted((a(-.0005), a(.0160))), side, von=(0, 1.9))          # Gummileiste zwischen Türlaibung und Schrank
    if laenge > .211: senkrecht(mb, M["innen_wand"], [(a(.210), side * Y_S), (a(laenge), side * Y_S)], z0, D.z(Y_S), (a(0), 0))
    o = lambda y, z, h=0.0: np.array([a(.015) - d * h, side * y, z0 + z]); yq = 1.168; tube(mb, M["stange_gelb"], np.array([o(yq, .560, -.004), o(yq, 1.600, -.004)]), .0150, 10); [cylinder(mb, M["innen_schwarz"], o(yq, z - .016, -.004), o(yq, z + .016, -.004), .0190, 10) for z in (.548, 1.612)]
    for i in range(6): add_box(mb, M["innen_schwarz"], (.330, .0075, .0012), o(1.070, .085 + i * .022, .0004), rot=B)
    add_box(mb, M["innen_fuge"], (float(wy(z0 + .46)) - Y_S, .0025, .0008), o((float(wy(z0 + .46)) + Y_S) / 2, .455, .0004), rot=B)
    if voll:
        c = o(.955, 1.570); add_box(mb, M["rot_notruf"], (.105, .175, .034), c + n * .017, r=.010, seg=2, rot=B); add_box(mb, M["innen_schwarz"], (.070, .050, .004), c + n * .0342 - Z_ * .040, rot=B); tube(mb, M["griff_rot"], bau.fillet_path([c + u * v + Z_ * h + n * t for v, h, t in ((-.030, -.020, .030), (-.030, -.048, .050), (.030, -.048, .050), (.030, -.020, .030))], .012, 3), .0065, 6); add_box(mb, M["weiss"], (.074, .026, .001), c + n * .0345 + Z_ * .050, rot=B); nottuer(mb, M, B, lambda z, h=0.0, v=0.0: o(.955, 0) + Z_ * (z - z0) + n * h + u * v, z0 + 1.290)
        T_ = mat4(bau.frame_from_axis(n), o(.955, 1.060)); add_lathe(mb, M["schraube"], [(0.0, .005), (.011, .004), (.014, 0.0)], 14, T_, smooth=False); add_box(mb, M["innen_grau"], (.094, .162, .006), o(.955, .820, .003), rot=B); sch.innen(sm, "sprechstelle", o(.955, .820, .0070), u, Z_, n, 1.0); T_ = mat4(bau.frame_from_axis(n), o(.955, .778, .007)); add_lathe(mb, M["gruen"], [(.011, .006), (.019, .006), (.022, 0.0)], 14, T_); add_lathe(mb, M["schraube"], [(0.0, .008), (.010, .007), (.011, .004)], 12, T_)
        nn = (0, -side, 0); uu = (side, 0, 0); xm = a(.112); [sch.innen(sm, k, (xm, side * (Y_S - .0012), z0 + h), uu, Z_, nn, q) for k, h, q in (("kamera", 1.80, .95), ("text_notbremse", 1.60, 1.0), ("text_nottuer", 1.44, 1.0))]
    else: sch.innen(sm, "gelb", (a(.112), side * (Y_S - .0012), z0 + 1.560), (side, 0, 0), Z_, (0, -side, 0), 1.0)


def nottuer(mb, M, B, o, z):
    """Rote Klappe der Türnotentriegelung: Rahmen mit vier Schrauben, tiefe Mulde oben, Klappe (Merkblatt 442, Foto innen)."""
    w, h = .115, .230; ra = rrect(-w / 2, -h / 2, w / 2, h / 2, .010, 3); mu = rrect(-w / 2 + .016, -h / 2 + .022, w / 2 - .016, h / 2 - .018, .008, 2); u, n = B[:, 0], B[:, 2]; ur = o(z); extrude_2d(mb, M["griff_rot"], ra.difference(mu), .010, plane_map(ur, u, Z_, n)); extrude_2d(mb, M["griff_rot"], mu, .0012, plane_map(ur, u, Z_, n))
    add_box(mb, M["griff_rot"], (w - .042, h - .092, .012), ur + n * .0085 - Z_ * .024, r=.003, seg=1, rot=B); add_box(mb, M["rot_notruf"], (w - .036, .038, .004), ur + n * .0022 + Z_ * .070, rot=B)
    for a in (-1, 1):
        for b in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, .0020), (.0045, .0016), (.0055, 0.0)], 8, mat4(bau.frame_from_axis(n), ur + u * a * (w / 2 - .009) + Z_ * b * (h / 2 - .010) + n * .010), smooth=False)
        cylinder(mb, M["weiss"], ur + u * a * (w / 2 - .020) - Z_ * (h / 2 - .031) + n * .004, ur + u * a * (w / 2 - .020) - Z_ * (h / 2 - .031) + n * .017, .005, 8)


def tuerkopf(mb, li, M, side, x0, x1, tuer):
    """Schräge cremefarbene Blende über der Tür von der Decke bis zum Türblatt, darin Türsignal, Lautsprecher und Fugen."""
    p = FL.glatt([(.664, 2.974), (.800, 2.966), (.930, 2.946), (1.060, 2.910), (1.215, 2.874), (1.296, 2.866)], 3); flaeche_glatt(mb, M["innen_wand"], p, x0, x1, side, (0, 1.4)); xm = (tuer[0] + tuer[1]) / 2; bahn(mb, M["innen_dunkel"], [(1.296, 2.866), (1.300, 3.030)], x0, x1, side, von=(9, 2.9)); v = p[p[:, 0] > .82] - [0, .0010]
    for x in (x0 + .010, xm, x1 - .010): bahn(mb, M["innen_fuge"], v, x - .0016, x + .0016, side, von=(0, 1.4))
    z = 2.892; A = mat4(np.column_stack([X_, -Y_, -Z_]), (xm - .30, side * 1.135, z + .002)); add_lathe(mb, M["griff_rot"], [(.030, .012), (.046, .010), (.052, 0.0)], 18, A); add_lathe(li, M["licht_tuersignal"], [(0.0, .015), (.020, .015), (.030, .012)], 18, A); add_box(mb, M["lochblech"], (.140, .070, .004), (xm + .30, side * 1.135, z), rot=bau.rot_x(side * .235), uv_scale=.05)


def schwelle(mb, M, side, c, z):
    """Boden an der Tür: Aluminiumschwelle, davor die orange Kante."""
    y = float(FL.W(z)) - .075; add_box(mb, M["alu"], (1.40, .070, .006), (c, side * (y - .010), z + .001)); add_box(mb, M["stange"], (1.46, .078, .006), (c, side * (y - .080), z + .002)); senkrecht(mb, M["alu"], [(c - .72, side * (y + .024)), (c + .72, side * (y + .024))], z - .06, z + .003, (c, side * 9))


def matten(mb, M, x0, x1, z):
    """Fußmatten im Türraum: dunkler Belag mit hellen Längsleisten, in der Mitte ein gerahmtes Feld (Foto SIGNAL)."""
    for s in (1, -1): [add_box(mb, M["innen_kante"], (x1 - x0, .017, .0040), ((x0 + x1) / 2, s * y, z + .0014)) for y in (.560, .670, .780, .890, 1.000, 1.110)]
    g = box(x0 + .06, -.440, x1 - .06, .440); ebene_z(mb, M["innen_kante"], g.difference(g.buffer(-.016, join_style=2)), z + .0025, 1); ebene_z(mb, M["innen_schwarz"], g.buffer(-.016, join_style=2).difference(g.buffer(-.030, join_style=2)), z + .0015, 1)


# ======================================================================= Trennwände, Wagenende
def trennwand(mb, gl, M, x, side, ya, z0, D, zo=None):
    """Klare Glasscheibe quer zum Wagen vom Aluminiumpfosten am Gang bis zur Seitenwand (Klassentrennwand)."""
    g = querschnitt(side, ya + .030, z0 + .030, D, zo=zo)
    for n in (1, -1): ebene_x(gl, M["glas_innen"], g, x + n * .004, n)
    stange_senkrecht(mb, M, x, side * ya, z0, D.z(ya), .0190); y1 = float(wy(z0 + .03)); quader(mb, M["alu"], (x - .014, x + .014), (side * ya, side * y1), (z0, z0 + .034)); [quader(mb, M["stange_alu"], (x - .016, x + .016), (side * (ya + .006), side * (ya + .062)), (z - .020, z + .020), r=.004) for z in (z0 + .45, z0 + 1.45)]


def endwand(mb, sm, M, sch, x, d, z0, links="loescher"):
    """Wand am Übergang mit dem sechseckigen Durchgang in olivgrauem Rahmen; d = Richtung in den Raum. Rote Zeichen neben dem Portal."""
    tor = portal(); voll = TIEF.umriss(z0); ebene_x(mb, M["innen_wand"], voll.difference(tor.union(box(-.300, 0, .300, 1.2))), x, d); aus = portal(.075, zu=1.130).difference(portal(.0, zu=1.0)); platte_x(mb, M["portal"], aus, x, d * .045)
    i = portal(.012, zu=Z_GANG - .02).difference(portal(.0, zu=Z_GANG - .1)); extrude_2d(mb, M["innen_wand"], i, .115, plane_map((x + d * .004, 0, 0), Y_, Z_, X_ * -d))          # helle Zarge bis in den Übergang
    n = (d, 0, 0); u = (0, d, 0); y = -d * 1.120; sch.innen(sm, "loescher", (x + d * .002, y - d * .042, 2.545), u, Z_, n, .90); sch.innen(sm, "pfeil_rot", (x + d * .002, y + d * .036, 2.545), u, (0, 0, -1), n, .90)


def schrank(mb, M, x0, x1, side, ya, z0, D, d, klappe=True):
    """Deckenhoher cremefarbener Schrank an der Seitenwand zwischen |y| = ya und Wand; d = Richtung (x) der Vorderseite."""
    a, b = sorted((x0, x1)); extrude_2d(mb, M["innen_wand"], querschnitt(side, ya, z0, D, .002), b - a, plane_map((a, 0, 0), Y_, Z_, X_)); xf = b if d > 0 else a
    if klappe: lo, hi = sorted((side * (ya + .045), side * (float(wy(z0)) - .06))); g = box(lo, z0 + .10, hi, D.zk - .16); ebene_x(mb, M["fuge"], g.difference(g.buffer(-.0035)), xf + d * .0008, d); [add_lathe(mb, M["schraube"], [(0.0, .003), (.009, .0025), (.011, 0.0)], 10, mat4(bau.frame_from_axis((d, 0, 0)), (xf, side * (ya + .075), z)), smooth=False) for z in (z0 + .30, D.zk - .30)]
