"""Raumschale des ICE T: Boden mit Einstiegsstufen, Seitenwände mit Fensterleibungen, Rollos und Mantelhaken, Lichtband, gerippte Blende mit
Reservierungsanzeigen, Gepäckablage aus Milchglas, Decke mit gerippter Mitte, Glastrennwände, Stirnwände, Türsäulen, WC und Schränke.
Querschnitt aus dem Foto der 2. Klasse von bahn.de gemessen (|y|, z über Schiene); Lagen aus dem Sitzplan."""
import math
import numpy as np
import shapely.affinity
import shapely.geometry
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

import flaechen411 as FL
import form411 as FO
import masse411 as MA
import innenbilder411 as IB
import wagen411 as WG
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, rrect, tube
from flaechen411 import region, XN, W
from raumhc import X_, Y_, Z_, bahn, bogenwand, ebene_x, ebene_y, ebene_z, gespiegelt, quader, saeulenkoerper, senkrecht

FB = MA.FB
#            z      |y|
WAND = np.array([(1.250, 1.285), (1.330, 1.293), (1.450, 1.309), (1.600, 1.325), (1.700, 1.328), (1.850, 1.324), (2.000, 1.318), (2.350, 1.303), (2.700, 1.285), (2.772, 1.275), (2.950, 1.236), (3.080, 1.170), (3.180, 1.080)])
LICHT_U = [(1.275, 2.772), (1.262, 2.800)]                                          # Lichtband über den Fenstern
BLENDE = [(1.262, 2.800), (1.247, 2.822), (1.225, 2.850), (1.190, 2.872), (1.150, 2.892), (1.080, 2.915)]
GLAS_U = [(1.080, 2.915), (1.005, 2.927), (.930, 2.945), (.862, 2.964), (.800, 2.985)]          # Unterseite der Ablage
ROHR = (.787, 2.997)
HELL = [(1.196, 2.930), (1.195, 2.985), (1.178, 3.030), (1.140, 3.066)]                  # angestrahlte Rückwand über der Ablage
KEHLE = [(1.140, 3.066), (1.060, 3.105), (.970, 3.146), (.884, 3.187)]
ROTBAND = [(.884, 3.187), (.850, 3.206)]
SEITE_D = [(.846, 3.208), (.760, 3.261), (.660, 3.315), (.564, 3.358)]
MITTE_D = [(.546, 3.362), (.420, 3.379), (.280, 3.392), (.140, 3.402), (0.0, 3.405)]
ZD_V = 3.285                                           # Decke der Einstiegsräume
VORRAUM = [(1.236, 2.950), (1.190, 3.050), (1.110, 3.150), (.990, 3.225), (.840, 3.268), (.680, ZD_V), (0.0, ZD_V)]
LOCH = (0.072, 0.080, 0.032)                           # Rand der Fensterleibung um das Sichtfeld: seitlich, unten, oben
Y_GLAS = 0.450                                         # Kante der festen Scheiben am Gang
KEIN = np.array([])
GZ = WAND[1:-1, 0]


def yi(z): return np.interp(z, WAND[:, 0], WAND[:, 1])


class Innenwand:
    """Verkleidung der Seitenwand über (x, z); im Endwagen folgt sie vorn der Verjüngung des Kopfes."""

    def __init__(self, side, end=False): self.side, self.end = side, end

    def _y(self, x, z):
        x, z = np.asarray(x, float), np.asarray(z, float); y = yi(z)
        if self.end:
            k = x > XN - FO.S_VOLL
            if np.any(k): y = np.where(k, y - (W(z) - FO.y_seite(np.maximum(XN - x, 3.0), z)), y)
        return y

    def surface(self, x, z): x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); return np.column_stack([x, self.side * self._y(x, z), z])

    def normal(self, x, z):
        x, z = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float)); e = .012; dz = (self._y(x, z + e) - self._y(x, z - e)) / (2 * e); dx = (self._y(x + e, z) - self._y(x - e, z)) / (2 * e); n = np.column_stack([-dx, np.full(len(x), float(self.side)), -dz]); return n / np.linalg.norm(n, axis=1, keepdims=True)

    def place(self, x, z, off): return self.surface(x, z) + self.normal(x, z) * np.reshape(off, (-1, 1) if np.ndim(off) else ())


class Netze:
    """Netze eines Wagens nach Aufgabe: hu Hülle, au Ausstattung, li Licht, gl Glas, sm Schilder, re Reservierungen, lz Laufschrift, sz Sitze."""

    def __init__(self, M, w): self.M, self.w = M, w; self.hu, self.au, self.li, self.gl, self.sm, self.re, self.lz, self.sz = (MeshBuilder() for _ in range(8)); self.tueren = []; self.wcs = []; self.seite = {s: Innenwand(s, w.end) for s in (1, -1)}


# ====================================================================== Querschnitte (y, z)
def _spiegel(p): p = [tuple(q) for q in p]; return p + [(-a, b) for a, b in p[::-1] if a > 1e-6]


def saal(): return Polygon(_spiegel([(yi(z), z) for z in [FB - .02] + list(WAND[1:10, 0])] + BLENDE + HELL + KEHLE[1:] + SEITE_D[1:] + MITTE_D)).buffer(0)
def vorraum(): return Polygon(_spiegel([(yi(z), z) for z in [FB - .02] + list(WAND[1:10, 0])] + VORRAUM)).buffer(0)
def halb(g, side, ya=0.0): return g.intersection(box(ya, 0, 9, 9) if side > 0 else box(-9, 0, -ya, 9))
def quer(g, side): return g if side > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))          # Querschnitt (y, z) der rechten Seite


# ====================================================================== Fenster
def _ringe(q, z0, z1, r):
    """Ring (x, z) um ein Rechteck mit runden Ecken, immer mit gleich vielen Punkten; q = (x0, x1)."""
    n = 4; out = []
    for cx, cz, a in ((q[1] - r, z1 - r, 0), (q[0] + r, z1 - r, 90), (q[0] + r, z0 + r, 180), (q[1] - r, z0 + r, 270)): t = np.radians(np.linspace(a, a + 90, n + 1)); out += [(cx + r * math.cos(b), cz + r * math.sin(b)) for b in t]
    return np.array(out)


def sicht(w, q):
    """Sichtfeld einer Scheibe wie in wagen411.sichtfeld: x0, x1, z0, z1."""
    r = 0.022 if w.end and q[0] > XN - 6.5 else MA.F_RAND; z0, z1 = MA.SICHT if r > 0.05 else (MA.SICHT[0] - 0.012, MA.SICHT[1] + 0.012); return q[0] - q[1] / 2 + r, q[0] + q[1] / 2 - r, z0, z1


def fensterloch(w, q): x0, x1, z0, z1 = sicht(w, q); a, b, c = LOCH; return Polygon(_ringe((x0 - a, x1 + a), z0 - b, z1 + c, .088))


def fensterrahmen(N, side, q, mat="wand_leibung"):
    """Breite, gerundete Leibung von der Verkleidung bis zur schwarzen Dichtung, oben die Leiste des aufgerollten Sonnenschutzes mit
    Seitenschienen."""
    M, mb, w, S = N.M, N.hu, N.w, N.seite[side]; x0, x1, z0, z1 = sicht(w, q); a, b, c = LOCH; A = FL.Seite(side, w.end); P = []
    for k, r, tief, ein in ((1.0, .088, None, 0.0), (.96, .086, None, -.0045), (.86, .080, None, -.0050), (.66, .070, None, .006), (.24, .050, .058, 0), (.16, .046, .050, 0), (-.05, .034, .047, 0)): R = _ringe((x0 - a * k, x1 + a * k), z0 - b * k, z1 + c * k, r); P.append(S.place(R[:, 0], R[:, 1], ein) if tief is None else A.place(R[:, 0], R[:, 1], -tief))
    n = len(P[0]); m = np.array([(x0 + x1) / 2, side * 1.0, (z0 + z1) / 2]); G = np.array(P)
    for i0, i1, mt in ((0, 5, mat), (5, 6, "schwarz_i")):
        V = G[i0:i1 + 1].reshape(-1, 3); F = [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j) for k in range(i1 - i0) for j in range(n)]; T = np.roll(G[i0:i1 + 1], -1, 1) - np.roll(G[i0:i1 + 1], 1, 1); D = np.gradient(G[i0:i1 + 1], axis=0); C = np.cross(T, D).reshape(-1, 3); C *= np.sign((C * (m - V)).sum(1, keepdims=True) + 1e-12); C /= np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-9); mb.add(V, F, M[mt], normals=C, flip_to=C)
    y = float(FO.y_seite(XN - (x0 + x1) / 2, z1)) if w.end and x1 > XN - FO.S_VOLL else float(W(z1)); add_box(mb, M["rolloschiene"], (x1 - x0 + .016, .012, .026), ((x0 + x1) / 2, side * (y - .062), z1 + .010)); add_box(mb, M["rollo"], (x1 - x0 + .012, .012, .014), ((x0 + x1) / 2, side * (y - .058), z1 + .029))
    for x in (x0 - .007, x1 + .007): zm = (z0 + z1) / 2; add_box(mb, M["rolloschiene"], (.007, .009, z1 - z0 - .010), (x, side * (float(W(zm)) - .057), zm), rot=bau.rot_x(side * math.atan2(float(W(z0) - W(z1)), z1 - z0)))


# ====================================================================== Seitenwand und Decke
def wandflaeche(N, side, xa, xb, loecher=(), mat="wand_i", z0=FB, z1=2.772, uv=False):
    """Verkleidung zwischen xa und xb mit Fenster- und Türlöchern."""
    g = box(xa, z0 + .080, xb, z1).difference(unary_union(list(loecher))) if len(loecher) else box(xa, z0 + .080, xb, z1); A = np.arange(XN - FO.S_VOLL, xb, .20) if N.w.end and xb > XN - FO.S_VOLL else KEIN; region(N.hu, N.seite[side], g, N.M[mat], A, GZ, innen=True, uvmap=(lambda q: q / IB.HOLZ) if uv else None)


def sockel(N, side, xa, xb): bahn(N.hu, N.M["sockel_i"], [(1.268, FB), (1.268, FB + .066), (float(yi(FB + .080)), FB + .080)], xa, xb, side)


def fuge(N, side, x, z0=FB + .080, z1=2.772, mat="fuge_i"): region(N.hu, N.seite[side], box(x - .0022, z0, x + .0022, z1), N.M[mat], KEIN, GZ, off=-.0010, innen=True)


def haken(N, side, x, z=2.500, mat="haken_i"):
    """Kleiner geschwungener Mantelhaken."""
    y = float(yi(z)); P = [(y - .001, z + .030), (y - .008, z + .029), (y - .013, z + .006), (y - .023, z - .014), (y - .031, z - .009), (y - .033, z + .005)]; b = .0085; G = np.array([[(x + s * b * k, side * a, c) for s in (-1, 1)] for (a, c), k in zip(P, (1.1, 1.1, 1, .85, .7, .55))]); n = len(P)
    N.au.add(G.reshape(-1, 3), [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], N.M[mat], flip_to=np.tile([0, -side * 1.0, .3], (2 * n, 1))); N.au.add(G.reshape(-1, 3) + [0, side * .0015, 0], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)], N.M[mat], flip_to=np.tile([0, side * 1.0, -.3], (2 * n, 1)))


def saalwand(N, side, xa, xb, stil="hell", tueren=()):
    """Seitenwand des Fahrgastraums mit allen Fenstern zwischen xa und xb, Fugen und Haken zwischen den Fenstern."""
    w = N.w; F = [q for q in w.fenster(side) if xa < q[0] < xb]; holz = stil == "holz"; wandflaeche(N, side, xa, xb, [fensterloch(w, q) for q in F] + list(tueren), "buche" if holz else "wand_i", uv=holz); sockel(N, side, xa, xb)
    for q in F: fensterrahmen(N, side, q, "buche_kante" if holz else "wand_leibung")
    X = sorted((q[0] - q[1] / 2, q[0] + q[1] / 2) for q in F); luecken = [(a[1], b[0]) for a, b in zip(X, X[1:])] + ([(xa, X[0][0])] if X else [(xa, xb)]) + ([(X[-1][1], xb)] if X else [])
    for a, b in luecken:
        if b - a < .45: continue
        m = (a + b) / 2
        for x in ([m] if b - a < .95 else [a + .30, b - .30]):
            if not xa + .10 < x < xb - .10: continue
            fuge(N, side, x); [haken(N, side, x + d, mat="buche_kante" if holz else "haken_i") for d in (-.055, .055)]


def glatt_bahn(mb, mat, prof, x0, x1, side, von, uv=0.0, quer=None):
    """Streifen längs des Wagens mit weichen Normalen über ein Profil (|y|, z)."""
    p = np.asarray(prof, float); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n *= np.sign((n * (np.asarray(von) - p)).sum(1, keepdims=True) + 1e-12); n /= np.linalg.norm(n, axis=1, keepdims=True); m = len(p); xs = [x0, x1] if quer is None else quer; k = len(xs); P = np.array([[(x, side * a, b) for a, b in p] for x in xs]).reshape(-1, 3); Q = np.tile(np.column_stack([np.zeros(m), side * n[:, 0], n[:, 1]]), (k, 1)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); U = np.array([[(x, s) for s in l] for x in xs]).reshape(-1, 2) / uv if uv else None
    mb.add(P, [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(k - 1) for j in range(m - 1)], mat, normals=Q, uvs=U, flip_to=Q)


def saaldecke(N, xa, xb, band=True, stege=None, erste=False):
    """Lichtband, Blende, Ablage aus Milchglas, angestrahlte Kehle, farbiges Band und Decke von xa bis xb."""
    M, hu, li = N.M, N.hu, N.li; unten = (0.0, 1.0)
    for s in (1, -1):
        bahn(li, M["licht_ablage"], LICHT_U, xa, xb, s, von=unten); glatt_bahn(hu, M["blende_i"], BLENDE, xa, xb, s, unten, IB.RIPPE); glatt_bahn(hu, M["ablage_glas"], GLAS_U, xa, xb, s, unten); bahn(hu, M["ablage_glas"], [(.800, 2.990), (.930, 2.952), (1.196, 2.930)], xa, xb, s, von=(.9, 9)); glatt_bahn(li, M["innenlicht"], HELL, xa, xb, s, (0, 3.0)); glatt_bahn(hu, M["decke_i"], KEHLE, xa, xb, s, (0, 2.5))
        if band: bahn(hu, M["band_rot"], [ROTBAND[0], (.858, 3.2015)], xa, xb, s, von=unten); bahn(hu, M["band_orange"], [(.858, 3.2015), ROTBAND[1]], xa, xb, s, von=unten)
        else: bahn(hu, M["decke_i"], ROTBAND, xa, xb, s, von=unten)
        bahn(hu, M["fuge_i"], [ROTBAND[1], (.850, 3.212), SEITE_D[0]], xa, xb, s, von=unten); glatt_bahn(hu, M["decke_i"], SEITE_D, xa, xb, s, unten); bahn(hu, M["schwarz_i"], [SEITE_D[-1], (.564, 3.372), (.546, 3.372), MITTE_D[0]], xa, xb, s, von=unten); glatt_bahn(hu, M["decke_rippe"], MITTE_D, xa, xb, s, unten, IB.RIPPE); cylinder(hu, M["ablage_rohr" if erste else "ablage_steg"], (xa, s * ROHR[0], ROHR[1]), (xb, s * ROHR[0], ROHR[1]), .0165, 10, caps=False); bahn(hu, M["ablage_rohr"], [(.774, 2.985), (.800, 2.979)], xa, xb, s, von=unten)
    n = max(1, int(round((xb - xa) / 1.02))); X = np.linspace(xa, xb, n + 1)
    for i, x in enumerate(X[1:-1] if stege is None else stege):
        for s in (1, -1):
            bahn(hu, M["ablage_steg"], [(a, b - .003) for a, b in GLAS_U], x - .007, x + .007, s, von=unten); [bahn(hu, M["fuge_i"], [(a - .001 * (a > 0), b - .001) for a, b in p], x - .0018, x + .0018, s, von=unten) for p in ((KEHLE[0], KEHLE[-1]), (SEITE_D[0], SEITE_D[-1])) if i % 2 == 0]
            if erste and i % 3 == 0: [cylinder(hu, M["ablage_rohr"], (x + d, s * .800, 3.004), (x + d + .05, s * 1.155, 3.052), .0055, 6, caps=False) for d in (-.10, 0, .10)]
            if i % 4 == 1: [bahn(hu, M["schwarz_i"], [(.690, 3.2975), (.670, 3.3085)], x + .55 + .014 * k, x + .558 + .014 * k, s, von=unten) for k in range(5)]          # Lautsprecherschlitze


def anzeige(N, sch, side, x, paar):
    """Reservierungsanzeige in der Blende: schwarzes Fenster mit den Platznummern."""
    a, b = np.array(BLENDE[1]), np.array(BLENDE[3]); t = (b - a) / np.linalg.norm(b - a); o2 = (a + b) / 2; n = np.array([0, -side * t[1], t[0]]); v = np.array([0, side * t[0], t[1]]); o = np.array([x, side * o2[0], o2[1]]) + n * .004; u = np.cross(v, n); B, H = IB.RES; add_box(N.au, N.M["anzeige_i"], (B + .022, H + .016, .010), o - n * .0035, rot=np.column_stack([u, v, n])); sch.reservierung(N.re, o + n * .0024, u, v, n, paar)


def leselicht(N, side, x):
    """Zwei Leseleuchten mit blauem Taster neben der Anzeige (1. Klasse)."""
    a, b = np.array(BLENDE[2]), np.array(BLENDE[3]); t = (b - a) / np.linalg.norm(b - a); o2 = (a + b) / 2; n = np.array([0, -side * t[1], t[0]]); o = np.array([x, side * o2[0], o2[1]])
    for d in (-.21, .21): T = mat4(bau.frame_from_axis(n), o + [d, 0, 0]); add_lathe(N.au, N.M["anzeige_i"], [(0.0, .004), (.017, .004), (.020, .0)], 12, T); add_lathe(N.li, N.M["leselampe"], [(0.0, .0052), (.012, .0052)], 10, T); add_lathe(N.li, N.M["taster_blau"], [(0.0, .0040), (.0045, .0030)], 8, mat4(bau.frame_from_axis(n), o + [d * 1.20, 0, 0]))


def notfenster(N, sch, side, q, links=False):
    """Grüne Tafeln und roter Hammerhalter über einem Notfenster."""
    S = N.seite[side]; z = 2.736; x0, x1, *_ = sicht(N.w, q); e = -side; x = (x0 + x1) / 2 - e * .36; f = lambda nm, x: sch.innenwand(N.sm, nm, S, x, z); f("notfenster", x); f("hammerhinweis", x + e * .40); y = float(yi(z)); add_box(N.au, N.M["rot_i"], (.150, .034, .034), (x + e * .270, side * (y - .018), z - .004), r=.0); add_box(N.au, N.M["rot_i"], (.030, .030, .062), (x + e * .235, side * (y - .040), z - .010)); cylinder(N.au, N.M["schwarz_i"], (x + e * .165, side * (y - .022), z - .030), (x + e * .165, side * (y - .022), z + .022), .013, 8); cylinder(N.au, N.M["stahl_blank"], (x + e * .165, side * (y - .022), z - .042), (x + e * .165, side * (y - .022), z - .030), .010, 8)


GESIMS = [(1.275, 2.772), (1.249, 2.798), (1.185, 2.900), (1.115, 2.990), (1.052, 3.056)]
RINNE = [(1.052, 3.056), (1.038, 3.076), (1.054, 3.090)]
R_LICHT = [(1.054, 3.090), (1.030, 3.125), (.985, 3.163)]
R_DECKE = [(.985, 3.163), (.900, 3.204), (.780, 3.242), (.620, 3.271), (.460, 3.284)]
R_MITTE = [(.460, 3.284), (.444, 3.316), (.385, 3.343), (.200, 3.366), (0.0, 3.374)]
def restaurant(): return Polygon(_spiegel([(yi(z), z) for z in [FB - .02] + list(WAND[1:10, 0])] + GESIMS[1:] + RINNE[1:] + R_LICHT[1:] + R_DECKE[1:] + R_MITTE[1:])).buffer(0)


def restaurantdecke(N, xa, xb, fugen=(), lampen=()):
    """Buchengesims mit Lichtrinne, helle Decke mit erhöhter Mitte und verchromten Langleuchten."""
    M, hu, li = N.M, N.hu, N.li; u = (0.0, 1.0)
    for s in (1, -1):
        glatt_bahn(hu, M["buche"], GESIMS, xa, xb, s, u, IB.HOLZ); bahn(hu, M["buche_kante"], RINNE, xa, xb, s, von=u); glatt_bahn(li, M["licht_restaurant"], R_LICHT, xa, xb, s, (0, 2.6)); glatt_bahn(hu, M["decke_i"], R_DECKE, xa, xb, s, u); glatt_bahn(hu, M["decke_i"], R_MITTE, xa, xb, s, u)
        for x in fugen: bahn(hu, M["fuge_i"], [(a - .0010, b - .0008) for a, b in GESIMS], x - .002, x + .002, s, von=u); bahn(hu, M["fuge_i"], [(a, b - .0012) for a, b in (R_DECKE[0], R_DECKE[2], R_DECKE[-1])], x - .0016, x + .0016, s, von=u)
    for x in lampen: cylinder(hu, M["stahl_blank"], (x - .52, 0, 3.318), (x + .52, 0, 3.318), .024, 12); [add_box(li, M["licht_restaurant"], (.98, .035, .010), (x, s * .045, 3.336)) for s in (1, -1)]; [cylinder(hu, M["stahl_matt"], (x + q, 0, 3.318), (x + q, 0, 3.374), .010, 8, caps=False) for q in (-.4, .4)]


def tuerfeld(t): return t[0] - t[1] / 2 - .022, t[0] + t[1] / 2 + .022


STURZ_U, STURZ_Y = 3.105, 1.015                        # Unterkante und Vorderkante des Kastens über den Außentüren
_STURZ = [(1.330, STURZ_U), (1.075, STURZ_U), (1.045, STURZ_U + .018), (1.030, STURZ_U + .080), (STURZ_Y, 3.2094)]


def vorraumdecke(N, xa, xb, spots=(), mat="wand_i"):
    """Glatte Decke der Einstiegsräume mit runden Einbauleuchten; über den Außentüren endet sie am Sturzkasten."""
    w, M = N.w, N.M; uv = (lambda q: q / IB.HOLZ) if mat.startswith("buche") else None
    for s in (1, -1):
        T = sorted(tuerfeld(t) for t in w.tuer(s) if xa < t[0] < xb); G = [xa] + [q for a, b in T for q in (a - .02, b + .02)] + [xb]
        for a, b in zip(G[::2], G[1::2]): glatt_bahn(N.hu, M["decke_i"], VORRAUM, a, b, s, (0, 1.5)); region(N.hu, N.seite[s], box(a, 2.772, b, 2.950), M[mat], KEIN, GZ, innen=True, uvmap=uv)
        kappe = Polygon(_STURZ + [(STURZ_Y, 3.6), (1.330, 3.6)]).intersection(halb(vorraum(), 1, .5))
        for a, b in T: glatt_bahn(N.hu, M["decke_i"], [_STURZ[-1], (.990, 3.225), (.840, 3.268), (.680, ZD_V), (0.0, ZD_V)], a - .02, b + .02, s, (0, 1.5)); [ebene_x(N.hu, M["grau_i"], quer(kappe, s), x, n) for x, n in ((a - .02, -1), (b + .02, 1))]
    for x, y in spots: T = mat4(np.diag([1.0, -1, -1]), (x, y, ZD_V)); add_lathe(N.hu, M["stahl_blank"], [(.052, .006), (.064, .004), (.066, .0)], 14, T); add_lathe(N.li, M["innenlicht"], [(0.0, .0035), (.052, .0035)], 14, T)


def vorraumwand(N, side, xa, xb, mat="wand_i", ohne=()):
    """Wände eines Einstiegsraums mit Tür- und Fensteröffnungen; ohne = x-Bereiche, die Schränke oder WC verdecken."""
    w = N.w; F = [q for q in w.fenster(side) if xa < q[0] < xb]; T = [tuerfeld(t) for t in w.tuer(side) if xa < t[0] < xb]; G = [(xa, xb)]
    for a, b in list(T) + list(ohne): G = [q for u, v in G for q in ((u, min(v, a)), (max(u, b), v)) if q[1] - q[0] > .004]
    for a, b in G:
        f = [q for q in F if a < q[0] < b]; wandflaeche(N, side, a, b, [fensterloch(w, q) for q in f], mat, uv=mat.startswith("buche")); sockel(N, side, a, b); [fensterrahmen(N, side, q, "buche_kante" if mat.startswith("buche") else "wand_leibung") for q in f]


# ====================================================================== Boden
def boden(N, xa, xb, loecher=(), mat="teppich", y=1.285):
    """Teppich von xa bis xb; loecher = ausgesparte Rechtecke (x, y)."""
    g = box(xa, -y, xb, y); k = [q for q in loecher if q.intersects(g)]; g = g.difference(unary_union(k)) if k else g
    if N.w.end and xb > XN - FO.S_VOLL: x = np.linspace(XN - FO.S_VOLL, xb, 5); r = N.seite[1]._y(x, np.full(5, FB)); g = g.intersection(Polygon([(xa - 1, -2), (x[0], -2), (x[0], -y)] + [(a, -b) for a, b in zip(x, r)] + [(a, b) for a, b in zip(x[::-1], r[::-1])] + [(x[0], y), (x[0], 2), (xa - 1, 2)]))
    ebene_z(N.hu, N.M[mat], g, FB, 1, IB.TEPPICH)


def ganglinien(N, xa, xb, y=.238): [ebene_z(N.hu, N.M["linie_blau"], box(xa, s * y - .0045, xb, s * y + .0045), FB + .0015, 1) for s in (1, -1)]


def einstieg_loch(t, side): b = t[1] / 2 + .022; return box(t[0] - b, .860, t[0] + b, 1.40) if side > 0 else box(t[0] - b, -1.40, t[0] + b, -.860)


def einstieg(N, sch, t, side):
    """Stufen in der Türnische (Schwelle 0,932, Zwischenstufe 1,09, Boden 1,25), Sturzkasten über der Tür, Taster und Hinweise."""
    M, hu = N.M, N.hu; b = t[1] / 2 + .022; x0, x1 = t[0] - b, t[0] + b; zs, zm, ya, ym, yo = MA.Z_TUER_U - .002, 1.091, .860, 1.110, 1.315; s = side; ab = lambda p, q: tuple(sorted((s * p, s * q)))
    for z, p, q in ((zs, ym, yo), (zm, ya, ym)): y0, y1 = ab(p, q); ebene_z(hu, M["gummiboden"], box(x0, y0, x1, y1), z, 1, .12)
    for y, z0, z1 in ((ym, zs, zm), (ya, zm, FB)): ebene_y(hu, M["dunkel_i"], box(x0, z0, x1, z1), s * y, s)
    for y, z in ((ym, zm), (ya, FB)): y0, y1 = ab(y - .035, y); ebene_z(hu, M["trittkante"], box(x0, y0, x1, y1), z + .0015, 1); ebene_y(hu, M["trittkante"], box(x0, z - .022, x1, z + .0015), s * (y + .0010), s)
    for x, n in ((x0 + .002, 1), (x1 - .002, -1)): ebene_x(hu, M["grau_i"], Polygon([(s * ya, FB), (s * ya, zm), (s * ym, zm), (s * ym, zs), (s * yo, zs), (s * yo, FB)]), x, n)
    # Sturz: Kasten mit Türantrieb, unten Leuchte über der Stufe
    zu = STURZ_U; bahn(hu, M["grau_i"], _STURZ, x0 - .02, x1 + .02, s, von=(.6, 2.0)); bahn(hu, M["dunkel_i"], [(1.150, zu), (1.150, 3.480)], x0 - .02, x1 + .02, s, von=(1.6, 3.2)); y0, y1 = ab(1.092, 1.128); ebene_z(N.li, M["innenlicht"], box(t[0] - .30, y0, t[0] + .30, y1), zu - .0012, -1); add_box(N.au, M["licht_tuersignal"], (.070, .012, .026), (t[0] + .34, s * 1.038, zu + .052)); [add_box(N.au, M["schwarz_i"], (.10, .004, .0035), (t[0] - .34, s * (1.036 - .002 * k), zu + .034 + .010 * k)) for k in range(5)]


def tuersaeule(N, sch, side, x0, x1, d, art, oben=3.235, trenn=None):
    """Halbrunde Säule neben der Tür (Grundriss im Sitzplan). d = Richtung (x) zur Tür; art: 'taster', 'notruf' oder ''; trenn = x der
    Glaswand: im Fahrgastraum endet die Säule unter dem Lichtband."""
    M, s = N.M, side; yi_, r = 1.140, .048; g = Polygon([(x0, s * 1.36), (x0, s * (yi_ + r)), (x0 + .03, s * (yi_ + .016)), (x0 + .105, s * yi_), (x1 - .105, s * yi_), (x1 - .03, s * (yi_ + .016)), (x1, s * (yi_ + r)), (x1, s * 1.36)]); [saeulenkoerper(N.hu, M["grau_i"], q, FB, h, caps=h < 3) for q, h in (((g, oben),) if trenn is None else tuple((g.intersection(box(*((trenn, -9, 99, 9) if e * d > 0 else (-99, -9, trenn, 9)))), oben if e > 0 else 2.795) for e in (1, -1)))]; saeulenkoerper(N.hu, M["stahl_matt"], g.buffer(.0015, join_style=2), FB, FB + .130, caps=False); x = (x0 + x1) / 2; y = yi_ - .002; n = (0, -s, 0); u = np.cross(Z_, np.array([0, -s, 0.0])); q = lambda z, dx=0.0, t_=.0: np.array([x + dx, s * (y - t_), z])
    cylinder(N.hu, M["stahl_blank"], q(1.95, -d * -.15, .055), q(2.75, -d * -.15, .055), .0155, 10); [cylinder(N.hu, M["stahl_blank"], q(z, -d * -.15, .055), q(z, -d * -.15, -.004), .010, 8, caps=False) for z in (1.99, 2.71)]
    if art == "taster":
        add_box(N.au, M["stahl_matt"], (.105, .006, .190), q(2.320, d * .055, .001)); T = mat4(bau.frame_from_axis(np.array(n, float)), q(2.360, d * .055, .004)); add_lathe(N.au, M["schwarz_i"], [(.0, .006), (.024, .006), (.030, 0.0)], 18, T); add_lathe(N.li, M["licht_taster"], [(.019, .0075), (.024, .0075)], 18, T); sch.innen(N.sm, "tuerhinweis", q(2.560, d * .055, .001), u, Z_, n); sch.innen(N.sm, "nottuer", q(2.140, d * .055, .001), u, Z_, n)
    if art == "notruf":
        add_box(N.au, M["rot_i"], (.110, .016, .150), q(2.330, d * .055, .006)); add_box(N.au, M["schwarz_i"], (.080, .010, .060), q(2.352, d * .055, .012)); cylinder(N.au, M["rot_i"], q(2.350, d * .055 - .034, .022), q(2.350, d * .055 + .034, .022), .008, 8); sch.innen(N.sm, "notbremse", q(2.500, d * .055, .001), u, Z_, n); add_box(N.au, M["stahl_matt"], (.105, .006, .230), q(2.080, d * .055, .001)); [add_box(N.au, M["schwarz_i"], (.060, .004, .004), q(2.150 - .011 * k, d * .055, .004)) for k in range(6)]; add_lathe(N.au, M["rot_i"], [(0.0, .009), (.014, .007), (.018, 0.0)], 14, mat4(bau.frame_from_axis(np.array(n, float)), q(2.030, d * .055, .004)))


# ====================================================================== Trennwände und Schiebetüren
TUER_B, TUER_H, TUER_1 = .475, 1.965, .930


def glastuer(M, b=TUER_B):
    """Türflügel aus Glas mit schmalem Edelstahlrahmen; Mitte unten im Ursprung, Fläche quer zum Wagen."""
    fr = MeshBuilder(); h = TUER_H; R = box(-b / 2, 0, b / 2, h).difference(rrect(-b / 2 + .034, .085, b / 2 - .034, h - .055, .02, 2)); extrude_2d(fr, M["stahl_matt"], R, .024, plane_map((-.012, 0, 0), Y_, Z_, X_)); [ebene_x(fr, M["glas_i"], box(-b / 2 + .030, .080, b / 2 - .030, h - .050), s * .003, s) for s in (1, -1)]; [ebene_x(fr, M["papier"], box(-b / 2 + .036, z, b / 2 - .036, z + .010), s * .0040, s) for s in (1, -1) for z in (.98, 1.02)]
    if b > .6: [add_box(fr, M["stahl_blank"], (.018, .022, .340), (s * .022, -b / 2 + .050, 1.02)) for s in (1, -1)]
    return fr


def schiebetuer(N, x, name, y=.2375, weg=.455, fluegel=2, laengs=None):
    """Merkt eine Schiebetür vor (x, Mitte y, Schiebeweg); zwei gegenläufige Flügel oder einer. Das Netz teilen sich alle Türen."""
    N.tueren.append(dict(name=name, x=x, y=y, weg=weg, fluegel=fluegel, laengs=laengs))


def absatz(N, x, d, A=None, B=None):
    """Stirnflächen zwischen zwei Querschnitten: A auf der Seite d (Vorgabe Fahrgastraum), B auf der Gegenseite (Vorgabe Einstiegsraum)."""
    A, B = A or saal(), B or vorraum()
    for g, n in ((A.difference(B), d), (B.difference(A), -d)):
        for q in bau.as_polys(g.buffer(-.0005)):
            if q.area > 1e-4: ebene_x(N.hu, N.M["decke_i"], q, x, n)


def glaswand(N, sch, x, d, name, kl="2", tor=(-Y_GLAS, Y_GLAS), fluegel=2, schnitt=None, lauf=(1,), zeichen=True, stufe=True):
    """Glaswand mit Schiebetür: feste Scheiben neben der Öffnung tor = (y0, y1), Edelstahlpfosten, Laufschiene, Laufschrift.
    d = Richtung in den Fahrgastraum; lauf = Seiten der Laufschrift (1 = Fahrgastraum, -1 = Gegenseite)."""
    M = N.M; g = (schnitt or saal().intersection(vorraum())).buffer(-.004).intersection(box(-9, FB, 9, 9)); zo = FB + TUER_H + .012; a, b = tor; oben = 3.27
    scheiben = [g.intersection(box(-9, 0, a, 9)), g.intersection(box(b, 0, 9, 9)), g.intersection(box(a, zo + .10, b, 9))]
    for q in scheiben: [ebene_x(N.gl, M["glas_i"], q, x + n * .004, n) for n in (1, -1)]
    for y, s in ((a, -1), (b, 1)):
        cylinder(N.hu, M["stahl_blank"], (x, y, FB), (x, y, oben), .0185, 12, caps=False); e = s * 1.270
        if abs(e - y) > .1: add_box(N.hu, M["stahl_matt"], (.030, abs(e - y), .070), (x, (e + y) / 2, FB + .035)); y0, y1 = sorted((y + s * .04, s * 1.250)); [ebene_x(N.hu, M["papier"], box(y0, z, y1, z + .010), x + n * .0052, n) for n in (1, -1) for z in (FB + .98, FB + 1.02)]
    m = (a + b) / 2; y0, y1 = max(-.95, a - (b - a) * (1 if fluegel == 2 else .08)), min(1.05, b + (b - a) * (.5 if fluegel == 2 else 1.0)); y0 = max(y0, a - .48) if fluegel == 2 else y0; add_box(N.hu, M["stahl_matt"], (.090, y1 - y0, .100), (x - d * .030, (y0 + y1) / 2, zo + .050)); u = lambda n: np.cross(Z_, [n, 0, 0])
    for q in lauf: laufschrift(N, sch, (x + d * q * (.016 if q > 0 else .076), 0, zo + .050), d * q)
    if zeichen: sch.innen(N.sm, "kl" + kl, (x - d * .0065, (b + .16) if d < 0 else (a - .16), 2.86), u(-d), Z_, (-d, 0, 0))
    if stufe: absatz(N, x, d)
    schiebetuer(N, x - d * .032, name, *((.2375, .455, 2) if fluegel == 2 else (m, b - a, 1)))


def abteilwand(N, x0, x1, xm=None, y=.056, h=1.500):
    """Gangwand der 1.-Klasse-Abteile: Buche, Nische am Zwischenstück xm, graue gerippte Polsterkante, Edelstahl an den Enden."""
    M = N.M; p = [(x0, y), (x1, y)] if xm is None else [(x0, y), (xm - .185, y), (xm - .165, y - .020), (xm - .135, y - .085), (xm - .105, y - .104), (xm, y - .106), (xm + .105, y - .108), (xm + .135, y - .088), (xm + .160, y - .020), (xm + .180, y), (x1, y)]; l = LineString(p); g = l.buffer(.019, cap_style=2, join_style=1, quad_segs=2); o = l.buffer(.034, cap_style=2, join_style=1, quad_segs=2); z = FB + h
    saeulenkoerper(N.hu, M["dunkel_i"], g.buffer(-.004), FB, FB + .080, caps=False); _mantel(N.hu, M["buche_erste"], g, FB + .080, z - .030); _mantel(N.hu, M["stahl_matt"], o, z - .042, z - .014); ebene_z(N.hu, M["stahl_matt"], o, z - .042, -1); ebene_z(N.hu, M["wulst"], o, z, 1, .10); _mantel(N.hu, M["wulst"], o.buffer(.0005), z - .014, z, .10)
    for x, d in ((x0, -1), (x1, 1)): add_box(N.hu, M["stahl_blank"], (.030, .064, h - .110), (x + d * .008, y, FB + .080 + (h - .110) / 2))


def _mantel(mb, mat, g, z0, z1, uv=None):
    """Mantelfläche über einem Grundriss mit weichen Normalen an flachen Knicken und Maserung in z."""
    uv = uv or IB.HOLZ; c = np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords); t = np.diff(c, axis=0); e = np.linalg.norm(t, axis=1); t /= e[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); l = np.concatenate([[0], np.cumsum(e)]); k = len(n)
    for i in range(k): v = [n[i] + n[j] if n[i] @ n[j] > .55 else n[i] for j in (i - 1, (i + 1) % k)]; v = [q / np.linalg.norm(q) for q in v]; a, b = c[i], c[i + 1]; Q = np.array([[*v[0], 0], [*v[1], 0], [*v[1], 0], [*v[0], 0]]); mb.add(np.array([[*a, z0], [*b, z0], [*b, z1], [*a, z1]]), [(0, 1, 2, 3)], mat, normals=Q, uvs=np.array([[l[i], z0], [l[i + 1], z0], [l[i + 1], z1], [l[i], z1]]) / uv, flip_to=Q)


def querwand(N, x, ya, h=1.500, side=-1, yb=1.300):
    """Zwischenwand hinter den Rückenlehnen: Buche mit Mittelfuge, Edelstahlkante mit Leuchte, zwei Knöpfe zum Aufhängen."""
    M = N.M; a, b = sorted((side * ya, side * yb)); m = (a + b) / 2; l = b - a; z = FB + h; r = lambda z0: float(yi(z0))
    a_, b_ = (a - .045, b) if side < 0 else (a, b + .045)          # hinter die gewölbte Wandverkleidung
    for d in (1, -1):
        ebene_x(N.hu, M["buche_erste"], box(a_, FB + .02, b_, z - .100), x + d * .020, d, IB.HOLZ); ebene_x(N.hu, M["dunkel_i"], box(m - .0015, FB + .1, m + .0015, z - .1), x + d * .0206, d); ebene_x(N.hu, M["stahl_blank"], box(a_, z - .100, b_, z), x + d * .021, d); add_box(N.hu, M["stahl_matt"], (.085, l, .010), (x + d * .052, m, z - .004)); add_box(N.hu, M["dunkel_i"], (.030, .46, .016), (x + d * .040, m, z - .045)); add_box(N.li, M["licht_ablage"], (.020, .42, .004), (x + d * .040, m, z - .055)); [add_lathe(N.au, M["stahl_blank"], [(0.0, .030), (.014, .028), (.017, .022), (.013, .014), (.007, .010), (.007, 0.0)], 12, mat4(bau.frame_from_axis(np.array([d, 0.0, 0])), (x + d * .0205, m + q, z - .215))) for q in (-.075, .075)]
    ebene_z(N.hu, M["stahl_matt"], box(x - .021, a_, x + .021, b_), z, 1)


def laufschrift(N, sch, o, d):
    B, H = IB.LAUF; o = np.asarray(o, float); add_box(N.au, N.M["anzeige_i"], (.034, B + .060, H + .044), o + [d * .010, 0, 0]); sch.lauf(N.lz, o + [d * .0282, 0, 0], np.cross(Z_, [d, 0, 0]), Z_, (d, 0, 0))


def stirnwand(N, sch, x, d, name, tuer=True, mat="buche_erste"):
    """Wand am Wagenende mit Durchgang zum nächsten Wagen: Buche, Rahmen aus Edelstahl, dahinter die Auskleidung bis zum Faltenbalg."""
    M, w = N.M, N.w; g = vorraum().intersection(box(-9, FB, 9, 9)); tor = WG.gang(0.0); ebene_x(N.hu, M[mat], g.difference(tor), x, d, IB.HOLZ); r = WG.gang(.030).difference(tor).intersection(box(-9, FB, 9, 9)); extrude_2d(N.hu, M["stahl_matt"], r, .012, plane_map((x if d > 0 else x - .012, 0, 0), Y_, Z_, X_)); xa = (w.x0 + .040) if d > 0 else (w.x1 - .040)
    c = np.asarray(shapely.geometry.polygon.orient(tor, 1.0).exterior.coords)[:-1]; n = len(c); V = np.array([0, 2.2]) - c; [N.hu.add(np.concatenate([np.column_stack([np.full(n, p), c]), np.column_stack([np.full(n, q), c])]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["grau_i"], flip_to=np.tile(np.column_stack([np.zeros(n), V]), (2, 1))) for p, q in (((x, x - d * .034), (x - d * .066, xa)) if tuer else ((x, xa),))]; ebene_z(N.hu, M["gummiboden"], box(min(x, xa), -.46, max(x, xa), .46), FB + .002, 1, .12)
    if tuer:
        schiebetuer(N, x - d * .050, name); g2 = vorraum().intersection(box(-1.27, FB, 1.27, 9)).difference(tor); [ebene_x(N.hu, M["dunkel_i"], g2, x - d * t, n * d) for t, n in ((.034, -1), (.066, 1))]; [ebene_y(N.hu, M["dunkel_i"], box(*sorted((x - d * .034, x - d * .066))[:1], FB, sorted((x - d * .034, x - d * .066))[1], 3.27), q * 1.22, -q) for q in (1, -1)]
    o = lambda y, z: np.array([x + d * .003, y, z]); u = np.cross(Z_, [d, 0, 0.0])
    return o, u


# ====================================================================== Schränke und WC
def schrank(N, x0, x1, side, ya, mat="buche_erste", fugen=(), enden=(True, True), rund=0.0, z0=FB, schnitt=None, griffe=True):
    """Deckenhoher Schrank zwischen |y| = ya und der Seitenwand; fugen = x-Lagen der Türfugen, enden = sichtbare Stirnseiten (hinten, vorn)."""
    M, s = N.M, side; g = halb(schnitt or vorraum(), 1, ya).intersection(box(0, z0, 9, 9)); zo = max(q[1] for q in np.asarray(g.intersection(box(ya - .001, 0, ya + .001, 9)).exterior.coords)); uv = IB.HOLZ
    for x, n, e in ((x0, -1, enden[0]), (x1, 1, enden[1])):
        if e: ebene_x(N.hu, M[mat], quer(g, s), x, n, uv)
    ebene_y(N.hu, M[mat], box(x0, z0, x1, zo), s * ya, -s, uv); ebene_y(N.hu, M["stahl_matt"], box(x0, z0, x1, z0 + .100), s * (ya - .0015), -s)
    for x in fugen: ebene_y(N.hu, M["dunkel_i"], box(x - .0022, z0 + .10, x + .0022, zo - .02), s * (ya - .0012), -s)
    if griffe:
        for x in fugen: [add_lathe(N.au, M["stahl_blank"], [(0.0, .012), (.012, .010), (.013, .0)], 10, mat4(bau.frame_from_axis(np.array([0, -s, 0.0])), (x + d, s * (ya - .001), z0 + 1.02))) for d in (-.05, .05)]


WC_L, WC_H = 1.240, 2.000                             # Länge der Kabine (x) und Raumhöhe


def _wcbogen():
    """Kreis durch Anfang, Mitte und Ende der runden Vorderwand (Sitzplan 411.7), Lage: x ab der geraden Trennwand, |y|."""
    A, B, C = np.array([.053, .039]), np.array([.674, .191]), np.array([1.240, .566]); q = lambda P, Q: (Q - P, (Q @ Q - P @ P) / 2); (a, r), (b, s) = q(A, B), q(B, C); m = np.linalg.solve(np.array([a, b]), [r, s]); return m, float(np.linalg.norm(A - m))


WC_M, WC_RAD = _wcbogen()                              # Mitte (x, |y|), Halbmesser
WC_TUER = (.560, 1.020)                                # x-Bereich der Tür im Bogen
WC_SCHUB = .420


def wc_winkel(x): return -math.acos((x - WC_M[0]) / WC_RAD)
def _sinn(p, m): p = np.asarray(p, float); t = p[1] - p[0]; return 1.0 if np.array([t[1], -t[0]]) @ (np.asarray(m) - p[0]) > 0 else -1.0
def _wcprofil(): return [(float(yi(z + FB)) - .010, z) for z in (0.0, .35, .75, 1.45, 1.70, 1.83)] + [(1.080, 1.925), (.980, WC_H)]


def gespiegelt_y(mb): q = MeshBuilder(); q.extend(mb, np.diag([1.0, -1, 1, 1])); return q


def wc(M, sch, s=1):
    """WC-Kabine: gerade Trennwand bei x = 0, Stirnwand bei x = 1,24, Außenwand nach dem Wagenquerschnitt; Vorderwand als Bogen mit
    Schiebetür. Lage y > 0 zur Außenwand, z über Fußboden; s = -1 spiegelt an y = 0. Rückgabe Kabine, Licht, Türblatt um die Bogenachse."""
    hu, li, tu = (MeshBuilder() for _ in range(3)); Wd, H = M["wc_wand"], WC_H; bog = lambda x0, x1, r, n: [(WC_M[0] + r * math.cos(a), WC_M[1] + r * math.sin(a)) for a in np.linspace(wc_winkel(x0), wc_winkel(x1), n)]; ta, tb = WC_TUER; aussen, innen_ = (.3, -1), (.6, 1.2)
    wand_ = lambda mb, x0, x1, r, n, z0, z1, m, nach: bogenwand(mb, M[m], bog(x0, x1, r, n), z0, z1, _sinn(bog(x0, x1, r, n), nach))
    for x0, x1, n in ((.053, ta, 7), (tb, WC_L, 4)): wand_(hu, x0, x1, WC_RAD, n, 0, 1.960, "buche_erste", aussen); wand_(hu, x0, x1, WC_RAD - .040, n, 0, H, "wc_wand", innen_)
    wand_(hu, .053, WC_L, WC_RAD, 11, 1.960, 2.034, "stahl_matt", aussen); wand_(hu, ta, tb, WC_RAD - .040, 5, 1.960, H, "wc_wand", innen_); wand_(hu, .053, ta, WC_RAD + .0012, 7, 0, .100, "stahl_matt", aussen); wand_(hu, tb, WC_L, WC_RAD + .0012, 4, 0, .100, "stahl_matt", aussen)
    for x, q in ((ta, 1), (tb, -1)): a, b = np.array(bog(x, x + 1e-4, WC_RAD, 2)[0]), np.array(bog(x, x + 1e-4, WC_RAD - .040, 2)[0]); senkrecht(hu, M["stahl_matt"], [a, b], 0, 1.960, (a + b) / 2 + [q * .2, 0])
    pr = _wcprofil(); f = Polygon([(0, 1.275), (0, .039)] + bog(.053, WC_L, WC_RAD - .040, 11) + [(WC_L, 1.275)]).buffer(0); ebene_z(hu, M["wc_boden"], f, .004, 1); ebene_z(hu, M["decke_i"], f.intersection(box(0, 0, 9, pr[-1][0] + .001)), H, -1); add_lathe(li, M["innenlicht"], [(0.0, .004), (.080, .004)], 16, mat4(np.diag([1.0, -1, -1]), (.60, .70, H))); glatt_bahn(hu, Wd, pr, 0, WC_L, 1, (.6, 1.0))
    quer = lambda y0: Polygon([(y0, 0)] + pr + [(y0, H)]); ebene_x(hu, Wd, quer(.045), .004, 1); ebene_x(hu, Wd, quer(.540), WC_L - .004, -1)
    # Toilette schräg in der Ecke an der Stirnwand (Sitzplan), dahinter Verkleidung mit Spültaste
    c = np.array([.900, .945]); w = math.radians(225); u = np.array([math.cos(w), math.sin(w)]); v = np.array([-u[1], u[0]]); R3 = np.column_stack([[u[0], u[1], 0], [v[0], v[1], 0], [0, 0, 1.0]]); ecke = bau.smooth_poly([(WC_L - .005, .78), (WC_L - .005, 1.300), (.72, 1.300), (.70, 1.262)], .012, 2); saeulenkoerper(hu, M["grau_i"], ecke, 0, .980); t = np.linspace(0, 2 * math.pi, 30, endpoint=False); sitz = lambda k: Polygon([(c + u * ((.225 if math.cos(a) > 0 else .165) * k * math.cos(a)) + v * .180 * k * math.sin(a)).tolist() for a in t])
    for (z0, k0), (z1, k1) in zip(((.0, .52), (.10, .55), (.28, .78), (.385, 1.0)), ((.10, .55), (.28, .78), (.385, 1.0), (.400, 1.0))): a, b = (np.asarray(sitz(k).exterior.coords)[:-1] for k in (k0, k1)); n = len(a); V = np.vstack([np.column_stack([a, np.full(n, z0)]), np.column_stack([b, np.full(n, z1)])]); hu.add(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["keramik"], flip_to=V - [*c, .2])
    saeulenkoerper(hu, M["dunkel_i"], sitz(1.03).difference(sitz(.66)), .400, .424); ebene_z(hu, M["keramik"], sitz(.66), .300, 1); add_box(hu, M["dunkel_i"], (.030, .340, .400), np.array([*(c - u * .205), .620]), rot=R3 @ bau.rot_y(-.12)); add_box(hu, M["stahl_matt"], (.012, .110, .070), np.array([*(c - u * .262), .900]), rot=R3)
    # Waschtisch in der Ecke an der Trennwand: rundes Becken, Armatur, Spiegel, Spender
    wt = bau.smooth_poly([(.004, .700), (.180, .700), (.290, .760), (.420, .930), (.560, 1.040), (.600, 1.130), (.600, 1.300), (.004, 1.300)], .055, 3); b = shapely.geometry.Point(.270, 1.010).buffer(.165, 8); saeulenkoerper(hu, M["wc_blau"], wt.difference(b), .820, .850); saeulenkoerper(hu, M["grau_i"], wt.buffer(-.030), .100, .820, caps=False); add_lathe(hu, M["keramik"], [(.180, .0), (.178, .006), (.170, .009), (.160, .006), (.150, -.058), (.120, -.098), (.070, -.120), (.022, -.125), (.022, -.130), (0.0, -.130)], 32, mat4(np.eye(3), (.270, 1.010, .850)), frei=True); tube(hu, M["stahl_blank"], bau.fillet_path([(.110, 1.190, .850), (.110, 1.190, .990), (.200, 1.090, .990)], .03, 3), .013, 8); ebene_x(hu, M["spiegel"], box(.740, 1.02, 1.200, 1.66), .0065, 1); add_box(hu, M["stahl_matt"], (.180, .050, .260), (.480, 1.262, 1.05)); add_box(hu, M["stahl_matt"], (.012, .120, .120), (.012, .620, .980))
    tube(hu, M["stahl_blank"], bau.fillet_path([(WC_L - .004, .640, .78), (1.170, .640, .78), (1.170, .640, 1.10), (WC_L - .004, .640, 1.10)], .03, 2), .012, 6); [add_box(hu, M["stahl_blank"], (.030, .020, .050), (1.222, .600 + .05 * i, 1.62)) for i in range(2)]
    # Tür im Bogen
    n = 6; ra, ri = WC_RAD - .012, WC_RAD - .034; wand_(tu, ta - .02, tb + .02, ra, n, .012, 1.955, "buche_erste", aussen); wand_(tu, ta - .02, tb + .02, ri, n, .012, 1.955, "wc_wand", innen_); P, I = bog(ta - .02, tb + .02, ra, n), bog(ta - .02, tb + .02, ri, n); [senkrecht(tu, M["stahl_matt"], [P[k], I[k]], .012, 1.955, np.array(P[k]) + np.subtract(P[k], P[-1 - k])) for k in (0, -1)]
    e = lambda a, r, z: np.array([WC_M[0] + r * math.cos(a), WC_M[1] + r * math.sin(a), z]); nn = lambda a: np.array([math.cos(a), math.sin(a), 0.0]); a = wc_winkel(ta + .085); [add_box(tu, M["stahl_blank"], (.020, .024, .420), e(a, r, 1.02), rot=bau.rot_z(a)) for r in (WC_RAD + .014, WC_RAD - .060)]
    a = wc_winkel(ta - .10); add_box(hu, M["stahl_matt"], (.006, .070, .130), e(a, WC_RAD + .002, 1.10), rot=bau.rot_z(a)); T = mat4(bau.frame_from_axis(nn(a)), e(a, WC_RAD + .003, 1.125)); add_lathe(li, M["licht_taster"], [(.012, .008), (.017, .008)], 14, T); add_lathe(hu, M["schwarz_i"], [(0.0, .007), (.012, .007), (.019, .0)], 14, T)
    if s < 0: hu, li, tu = (gespiegelt_y(q) for q in (hu, li, tu))
    a = wc_winkel((ta + tb) / 2); d = np.array([1, s, 1]); q = nn(a) * d; sch.innen(tu, "wc", e(a, WC_RAD - .0095, 1.55) * d, np.cross(Z_, q), Z_, q); t2 = MeshBuilder(); t2.extend(tu, mat4(np.eye(3), (-WC_M[0], -s * WC_M[1], 0))); return hu, li, t2


def wc_weg(): return wc_winkel(WC_TUER[0] - WC_SCHUB) - wc_winkel(WC_TUER[0])          # Drehwinkel der Tür zur Trennwand hin (bei s = -1 mit umgekehrtem Vorzeichen)


# ====================================================================== Rollstuhlgerechtes WC (Wagen 22)
ROLLI = np.array([(-9.748, .000), (-9.400, -.016), (-9.276, -.070), (-9.159, -.177), (-9.030, -.250), (-8.695, -.439), (-8.410, -.470), (-8.125, -.448), (-7.506, .110), (-7.420, .300), (-7.376, .442), (-7.348, .610), (-7.341, .790), (-7.341, 1.345)])
ROLLI_M, ROLLI_R, ROLLI_W = np.array([-8.257, .321]), .780, (math.radians(-81), math.radians(-15.5))          # Drehachse, Halbmesser und Winkelbereich der Bogentür
ROLLI_WEG = math.radians(-60)


def wc_rolli(M, sch):
    """Kabine mit runder Schiebetür in Wagenkoordinaten (x, y), z über Fußboden. Rückgabe Kabine, Licht, Türblatt um die Achse ROLLI_M."""
    hu, li, tu = (MeshBuilder() for _ in range(3)); H = WC_H; grund = Polygon([*ROLLI, (ROLLI[0][0], ROLLI[-1][1])]); m = grund.centroid; i = 7; Wd = M["wc_wand"]; innen = grund.buffer(-.035, join_style=2); A, B = ROLLI[:i + 1], ROLLI[i + 1:]; v = lambda p: _sinn(p, (m.x, m.y))
    for q in (A, B):
        bogenwand(hu, M["buche_erste"], q, 0, 1.960, -v(q)); bogenwand(hu, M["stahl_matt"], q, 1.960, 2.034, -v(q)); bogenwand(hu, M["stahl_matt"], q + (q - [m.x, m.y]) * .0012, 0, .100, -v(q)); k = np.array(LineString(q).offset_curve(.035).coords); k2 = np.array(LineString(q).offset_curve(-.035).coords); k = k if grund.contains(shapely.geometry.Point(k[len(k) // 2])) else k2; bogenwand(hu, Wd, k, 0, H, _sinn(k, (m.x, m.y)))
    for p, r in ((ROLLI[i], ROLLI[i + 1]), (ROLLI[i + 1], ROLLI[i])): n = (ROLLI_M - p) / np.linalg.norm(ROLLI_M - p); senkrecht(hu, M["stahl_matt"], [p, p + n * .060], 0, 1.960, r)
    b = lambda r, n, w=ROLLI_W: np.array([ROLLI_M + r * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(*w, n)]); st = b(ROLLI_R + .004, 8); bogenwand(hu, M["stahl_matt"], st, 1.945, 2.034, -_sinn(st, ROLLI_M)); k = b(ROLLI_R - .034, 8); bogenwand(hu, Wd, k, 1.945, H, _sinn(k, ROLLI_M)); f = innen.union(Polygon(np.vstack([b(ROLLI_R - .030, 8), [ROLLI_M]]))).buffer(0); ebene_z(hu, M["wc_boden"], f, .004, 1); kante = Polygon(np.vstack([st, [ROLLI_M]])).difference(f); ebene_z(hu, M["stahl_matt"], kante, .006, 1); pr = _wcprofil(); ebene_z(hu, M["decke_i"], f.intersection(box(-99, -9, 9, pr[-1][0])), H, -1); glatt_bahn(hu, Wd, pr, -9.713, -7.376, 1, (.4, 1.0)); [ebene_x(hu, Wd, Polygon([(y, 0)] + pr + [(y, H)]), x, n) for x, n, y in ((-9.713, 1, .03), (-7.376, -1, .74))]
    [add_lathe(li, M["innenlicht"], [(0.0, .004), (.090, .004)], 16, mat4(np.diag([1.0, -1, -1]), (x, y, H))) for x, y in ((-8.95, .35), (-8.05, .30))]
    # Toilette an der hinteren Wand, Stützgriffe beiderseits
    c = np.array([-9.230, .976]); t = np.linspace(0, 2 * math.pi, 30, endpoint=False); sitz = lambda k: Polygon([(c[0] + (.310 if math.cos(a) > 0 else .170) * k * math.cos(a), c[1] + .185 * k * math.sin(a)) for a in t])
    for (z0, k0), (z1, k1) in zip(((.0, .50), (.12, .54), (.32, .80), (.455, 1.0)), ((.12, .54), (.32, .80), (.455, 1.0), (.470, 1.0))): a, q = (np.asarray(sitz(k).exterior.coords)[:-1] for k in (k0, k1)); n = len(a); V = np.vstack([np.column_stack([a, np.full(n, z0)]), np.column_stack([q, np.full(n, z1)])]); hu.add(V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], M["keramik"], flip_to=V - [*c, .2])
    saeulenkoerper(hu, M["dunkel_i"], sitz(1.02).difference(sitz(.66)), .470, .494); ebene_z(hu, M["keramik"], sitz(.66), .350, 1); quader(hu, M["grau_i"], (-9.713, -9.480), (.600, 1.300), (0, 1.020)); add_box(hu, M["dunkel_i"], (.040, .360, .380), (-9.440, .976, .700), rot=bau.rot_y(-.10)); add_box(hu, M["stahl_matt"], (.010, .130, .080), (-9.476, .976, .940))
    for y in (1.206, .746): tube(hu, M["stahl_blank"], bau.fillet_path([(-9.480, y, .84), (-8.900, y, .84), (-8.900, y, .70), (-9.480, y, .70)], .05, 3), .0155, 10)
    # Waschtisch an der vorderen Wand, Spiegel, Haltegriff, Notruf
    wt = bau.smooth_poly([(-7.380, .560), (-7.700, .600), (-8.060, .760), (-8.200, .980), (-8.200, 1.300), (-7.380, 1.300)], .07, 3); b2 = shapely.affinity.scale(shapely.geometry.Point(-7.780, .960).buffer(1, 8), .240, .170); saeulenkoerper(hu, M["wc_blau"], wt.difference(b2), .800, .835); gitterring = np.asarray(b2.exterior.coords)[:-1]; n = len(gitterring); V = np.vstack([np.column_stack([gitterring, np.full(n, .834)]), np.column_stack([(gitterring - [-7.78, .96]) * .55 + [-7.78, .96], np.full(n, .720)])]); hu.add(V, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], M["keramik"], flip_to=[-7.78, .96, 1.3] - V); ebene_z(hu, M["keramik"], Polygon(V[n:, :2]), .7205, 1); tube(hu, M["stahl_blank"], bau.fillet_path([(-7.780, 1.190, .83), (-7.780, 1.190, .98), (-7.780, 1.040, .98)], .03, 3), .013, 8); ebene_x(hu, M["spiegel"], box(.780, .95, 1.200, 1.72), -7.3785, -1); quader(hu, M["stahl_matt"], (-8.60, -8.42), (1.215, 1.290), (.98, 1.26)); add_box(hu, M["rot_i"], (.050, .012, .050), (-8.80, 1.300, .42)); tube(hu, M["stahl_blank"], bau.fillet_path([(-9.708, .280, .82), (-9.640, .280, .82), (-9.640, .280, 1.35), (-9.708, .280, 1.35)], .04, 2), .0135, 8)
    # Tür
    w = (ROLLI_W[0] - .03, ROLLI_W[1] + .03); P, I = b(ROLLI_R - .002, 9, w), b(ROLLI_R - .026, 9, w); P2, I2 = P - ROLLI_M, I - ROLLI_M; bogenwand(tu, M["buche_erste"], P2, .012, 1.950, -_sinn(P2, (0, 0))); bogenwand(tu, Wd, I2, .012, 1.950, _sinn(I2, (0, 0))); [senkrecht(tu, M["stahl_matt"], [P2[k], I2[k]], .012, 1.950, P2[k] + (P2[k] - P2[-1 - k])) for k in (0, -1)]; e = lambda a, r, z: np.array([r * math.cos(a), r * math.sin(a), z]); a = ROLLI_W[1] - .14; [add_box(tu, M["stahl_blank"], (.020, .026, .500), e(a, r, 1.00), rot=bau.rot_z(a)) for r in (ROLLI_R + .024, ROLLI_R - .052)]; a = sum(ROLLI_W) / 2; q = np.array([math.cos(a), math.sin(a), 0]); sch.innen(tu, "wc_rolli", e(a, ROLLI_R + .0065, 1.52), np.cross(Z_, q), Z_, q)
    p = ROLLI[i + 1] + (ROLLI[i + 2] - ROLLI[i + 1]) * .5; d = ROLLI[i + 2] - ROLLI[i + 1]; nn = np.array([d[1], -d[0], 0]) / np.linalg.norm(d); T = mat4(bau.frame_from_axis(nn), (*p, 1.02)); add_box(hu, M["stahl_matt"], (.090, .150, .006), np.array([*p, 1.02]) + nn * .003, rot=np.column_stack([np.cross(Z_, nn), Z_, nn])); add_lathe(li, M["licht_taster"], [(.022, .011), (.028, .011)], 16, T); add_lathe(hu, M["schwarz_i"], [(0.0, .010), (.022, .010), (.030, .0)], 16, T); return hu, li, tu


def dreiecke(mb): return sum(len(f) - 2 for f in mb.faces)
