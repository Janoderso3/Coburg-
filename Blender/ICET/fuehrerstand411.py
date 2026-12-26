"""Führerstand des ICE T: Verkleidung, Fensterrahmen, Dachbogen mit Oberlicht, Ablage unter der Scheibe, Seitenkonsolen, Glaswand zur Lounge.

Alle Lagen stammen aus zwei Fotos des Originals, deren Aufnahmeort über den Umriss der Frontscheibe bestimmt ist (README). Die Verkleidung
liegt im Abstand tiefe(P) hinter der Außenhaut; weil der Abstand nur vom Hautpunkt abhängt, passen Seiten- und Dachkarte an der Naht genau
zusammen. Wagenkoordinaten: x nach vorn, y nach links, z über Schiene, Meter."""
import math
import numpy as np
import shapely.affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechen411 as FL
import form411 as FO
import kopf411 as KO
import masse411 as MA
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, rot_y, rrect, tube
from pultdo import Fl
from raumhc import X_, Y_, Z_, ebene_x, ebene_y, ebene_z, platte_x, quader, saeulenkoerper, senkrecht
from sitze612 import gitter

XN, FB = MA.X_N, MA.FB
XR = 10.187                           # Glaswand zur Lounge


# ======================================================================= Verkleidung
PROFIL = np.array([(1.270, 1.10), (1.300, 1.40), (1.325, 1.70), (1.320, 2.00), (1.305, 2.35), (1.278, 2.70), (1.225, 2.94), (1.130, 3.11), (1.000, 3.225), (.820, 3.315), (.580, 3.374), (.300, 3.400), (0.0, 3.405)])          # Querschnitt hinten (|y|, z)
_PW, _PR = (lambda q: (np.arctan2(q[:, 1] - 2.2, q[:, 0]), np.hypot(q[:, 0], q[:, 1] - 2.2)))(FL.glatt(PROFIL, 4))


def tiefe(P, N):
    """Abstand der Verkleidung von der Haut an Hautpunkten P mit Normalen N: vorn 15 cm, hinten 7,5 cm und nie höher als der Querschnitt hinten."""
    u = np.clip((P[:, 0] - 10.25) / 1.75, 0, 1); a = .075 + .075 * u * u * (3 - 2 * u); lo, hi = np.zeros(len(P)), np.full(len(P), .9)
    for _ in range(26): m = (lo + hi) / 2; Q = P - N * m[:, None]; y, z = np.abs(Q[:, 1]), Q[:, 2] - 2.2; g = np.hypot(y, z) > np.interp(np.arctan2(z, y), _PW, _PR); lo, hi = np.where(g, m, lo), np.where(g, hi, m)
    return .5 * (a + lo + np.sqrt((a - lo) ** 2 + .03 ** 2))


class Schale:
    """Verkleidungsfläche über einer Karte der Kopfhaut: Seite (x, z) oder Dach (x, y)."""

    def __init__(self, seite=0): self.seite = seite; self.k = FL.KopfSeite(seite) if seite else None

    def haut(self, a, b):
        a, b = np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float)); return self.k.surface(a, b) if self.seite else np.column_stack([a, b, FO.z_oben(XN - a, b)])

    def surface(self, a, b, off=0.0): P = self.haut(a, b); N = FL.n_kopf(P); return P - N * (tiefe(P, N) + off)[:, None]

    def normal(self, a, b):
        """Nach außen, wie bei der Haut."""
        a, b = np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float)); e = .008; n = np.cross(self.surface(a + e, b) - self.surface(a - e, b), self.surface(a, b + e) - self.surface(a, b - e)); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); return n * np.where((n * FL.n_kopf(self.haut(a, b))).sum(1) < 0, -1, 1)[:, None]

    def place(self, a, b, off=0.0): return self.surface(a, b) + self.normal(a, b) * np.reshape(off, (-1, 1) if np.ndim(off) else ())


SCH = {1: Schale(1), -1: Schale(-1), 0: Schale(0)}


def flaeche(mb, S, geom, mat, ga, gb, off=0.0):
    """Stück der Verkleidung, Sichtseite zum Raum; off > 0 nach außen."""
    for g in bau.as_polys(geom):
        uv, t = bau.tessellate(g, ga, gb)
        if len(t): N = S.normal(uv[:, 0], uv[:, 1]); mb.add(S.surface(uv[:, 0], uv[:, 1]) + N * off, t.tolist(), mat, normals=-N, flip_to=-N)


# ======================================================================= Kurven (linke Seite, aus beiden Fotos)
def linie(pts):
    """Glatte Raumkurve durch Stützpunkte als Funktion der bezogenen Bogenlänge; Rückgabe f(t), t = 0 ... 1."""
    P = FL.glatt(np.asarray(pts, float), 6) if len(pts) > 2 else np.asarray(pts, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); d /= d[-1]; return lambda t: np.stack([np.interp(t, d, P[:, k]) for k in range(P.shape[1])], -1)


# Fugen der Verkleidung: Seite über (x, z), Dachfuge |y|
J1 = [(12.187, 2.944), (12.248, 2.903), (12.370, 2.846), (12.510, 2.748), (12.616, 2.661), (12.714, 2.591), (12.842, 2.494), (12.930, 2.420), (13.083, 2.300), (13.273, 2.115), (13.352, 2.040)]          # Rahmen gegen vorderes Feld
J2 = [(10.198, 2.905), (11.000, 2.860), (11.600, 2.735), (12.044, 2.602), (12.246, 2.510), (12.413, 2.447), (12.565, 2.388), (12.720, 2.320), (12.877, 2.227), (12.968, 2.176), (13.078, 2.098), (13.190, 2.026)]          # oberes gegen unteres Seitenfeld
J3 = [(12.248, 2.903), (12.210, 2.842), (12.144, 2.749), (12.087, 2.668), (12.044, 2.602)]          # hinteres Ende des vorderen Felds
Y_DACH = 1.087                        # Fuge zwischen Seite und Dach (auf der Haut)
KANTE_G = [(12.393, .867, 2.892), (12.484, .865, 2.834), (12.583, .861, 2.770), (12.698, .857, 2.695), (12.792, .852, 2.633), (12.944, .846, 2.535), (13.022, .839, 2.487), (13.104, .829, 2.439), (13.168, .815, 2.402), (13.244, .790, 2.353), (13.341, .749, 2.295), (13.402, .717, 2.262), (13.461, .681, 2.232), (13.515, .645, 2.205)]          # Rahmenkante an der Scheibe
KNICK = [(12.340, .866, 2.812), (12.450, .862, 2.730), (12.650, .851, 2.584), (12.850, .816, 2.428), (13.050, .755, 2.277), (13.250, .686, 2.168), (13.428, .643, 2.0885)]          # Knick zwischen heller und dunkler Rahmenfläche
KANTE_W = [[0, .27, .48, .65, .83, 1], [.27, .29, .34, .38, .47, .52]]          # Kante der oberen hellen Fläche als Anteil zwischen Scheibenkante und Knick, über der Länge
KANTE_V = [[0, .13, .27, .48, .65, 1], [.27, .28, .45, .57, .60, .60]]          # untere Kante der Nut neben der Blindleiste
T_ENDE = .65                          # Ende der Blindleiste
BANK = [[(13.777, 0, 2.119), (13.755, .225, 2.124), (13.705, .396, 2.136), (13.650, .503, 2.152), (13.591, .576, 2.175), (13.515, .645, 2.205)], [(13.715, 0, 2.057), (13.695, .221, 2.063), (13.645, .390, 2.077), (13.590, .495, 2.096), (13.533, .568, 2.117), None], [(13.575, 0, 2.028), (13.555, .211, 2.034), (13.508, .373, 2.049), (13.475, .478, 2.062), (13.447, .552, 2.077), (13.428, .643, 2.0885)], [(13.615, 0, 1.996), (13.607, .215, 1.996), (13.584, .384, 1.996), (13.556, .494, 1.996), (13.525, .572, 1.996), (13.486, .648, 1.996)]]          # Fensterbank: Scheibenkante, Kante, Nase, Unterschnitt
C1 = [(12.360, 0, 3.085), (12.355, .2, 3.075), (12.335, .4, 3.047), (12.288, .61, 2.998), (12.262, .74, 2.950), (12.240, .825, 2.912), (12.212, .865, 2.897), (12.183, .885, 2.902)]          # Kante des Dachbogens; Ende an der Dachfuge
SCHLITZ = [(12.456, 0, 3.0585), (12.425, .1, 3.053), (12.401, .2, 3.045), (12.384, .3, 3.035), (12.376, .4, 3.023), (12.369, .5, 3.006), (12.370, .6, 2.987), (12.365, .7, 2.960), (12.350, .77, 2.929), (12.325, .845, 2.882)]          # hintere Kante des Rolloschlitzes
BLENDE_H = [(12.556, 0, 3.070), (12.548, .15, 3.067), (12.518, .3, 3.055), (12.480, .4, 3.038), (12.440, .5, 3.017), (12.422, .6, 2.994), (12.400, .7, 2.964), (12.372, .79, 2.918), (12.362, .853, 2.885)]          # vordere Kante des Schlitzes
z_bl = lambda y: np.interp(np.abs(y), [.385, .640, .905], [3.058, 2.995, 2.915])          # obere Grenze der Scheibe von innen (auf der Haut): drei Geraden
Z_ABL = 2.000                         # Ablage unter der Scheibe
NISCHE = [(10.700, 1.905), (10.700, 2.720), (10.730, 2.775), (10.790, 2.800), (11.350, 2.795), (11.620, 2.700), (12.000, 2.500), (12.407, 2.306), (12.489, 2.262), (12.562, 2.232), (12.640, 2.193), (12.715, 2.153), (12.750, 2.122), (12.772, 2.085), (12.780, 1.905)]          # Fensternische (x, z)


def steg(y): return np.interp(np.abs(y), *np.array(MA.SCHEIBE_STEG).T)


def netz(mb, G, mat, blick=(11.95, 0.0, 2.55), zu=(False, False), uv=None):
    """Glattes Netz über ein Punktgitter, Sichtseite zum Punkt blick."""
    G = np.asarray(G, float); du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = np.cross(du, dv); gitter(mb, G, mat, uv, zu, 1.0 if (N * (np.asarray(blick) - G)).sum() > 0 else -1.0)


def beide(mb, G, mat, **k):
    """Punktgitter links und gespiegelt rechts."""
    G = np.asarray(G, float); netz(mb, G, mat, **k); netz(mb, G * [1, -1, 1], mat, **k)


def flicken(mb, G, mat, blick=(11.95, 0.0, 2.55)):
    """Kleine Fläche links und rechts mit ebenen Dreiecken, jedes für sich zum Raum gerichtet."""
    for m in ([1, 1, 1], [1, -1, 1]):
        g, b = np.asarray(G, float) * m, np.asarray(blick) * m
        for i in range(g.shape[0] - 1):
            for j in range(g.shape[1] - 1):
                for t in ((g[i, j], g[i, j + 1], g[i + 1, j + 1]), (g[i, j], g[i + 1, j + 1], g[i + 1, j])):
                    t = np.array(t); n = np.cross(t[1] - t[0], t[2] - t[0]); l = np.linalg.norm(n)
                    if l > 1e-9: n = n / l * (1 if n @ (b - t[0]) > 0 else -1); mb.add(t, [(0, 1, 2)], mat, flip_to=np.tile(n, (3, 1)))


def band(mb, P, mat, b=.004, h=.0008, blick=(11.95, 0.0, 2.55), seiten=2):
    """Schmale dunkle Fuge entlang eines Linienzugs, knapp vor der Fläche."""
    P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); v = np.asarray(blick) - P; v /= np.linalg.norm(v, axis=1, keepdims=True); q = np.cross(d, v); q /= np.linalg.norm(q, axis=1, keepdims=True); (beide if seiten == 2 else netz)(mb, np.array([P - q * b / 2 + v * h, P + q * b / 2 + v * h]), mat, blick=blick)


# ======================================================================= Raumschale
GX, GZ = np.arange(10.2, 13.7, .16), np.arange(1.2, 3.4, .16)
GXD, GYD = np.arange(10.2, 12.5, .17), np.arange(-1.1, 1.11, .11)
YA, XE = 1.001, 12.211                # Ende der Bogenkante auf der Haut (|y|, x)


def ecken():
    """Gemeinsame Punkte von Dachfeld, Bogen, Rahmen und vorderem Seitenfeld (links)."""
    e = {}; e["JO"] = SCH[1].surface(12.190, 2.9425)[0]; e["JU"] = SCH[1].surface(12.372, 2.8485)[0]; e["JM"] = SCH[1].surface(np.array([12.248, 12.308]), np.array([2.906, 2.878])); e["C1"] = SCH[0].surface(XE, YA)[0]; e["C2"] = np.array([12.190, .897, 2.971]); P = _dachpunkt([.941], [3.066]); e["R"] = (P - FL.n_kopf(P) * .050)[0]; e["K0"] = np.array(KNICK[0]); return e


def _oeffnung(d=0.0):
    """Oberlicht über dem Scheibensteg in der Vorderansicht (y, z), Außenkante der Dichtung; d > 0 schrumpft den Umriss."""
    y = np.linspace(-1.1, 1.1, 45); return KO.SCHEIBE.buffer(-.020 - d).intersection(Polygon(np.vstack([np.column_stack([y, steg(y) + .092 + d]), [(1.1, 3.6), (-1.1, 3.6)]])))


def _ring(p, n=90):
    """Punkte in gleichen Abständen auf dem Rand, Beginn vorn unten in der Mitte."""
    r = shapely.geometry.polygon.orient(p, 1.0).exterior; t0 = r.project(Point(0, p.bounds[1])); return np.array([r.interpolate((t0 + k / n * r.length) % r.length).coords[0] for k in range(n)])


def _dachpunkt(y, z): return KO.KV.surface(np.asarray(y, float), np.asarray(z, float))


def verkleidung(mb, E):
    """Seitenfelder mit Fensternische, Dachfeld mit Oberlicht; Fugen als dunkle Streifen dahinter."""
    W, F = E["tf_wand"], E["tf_fuge"]; j1, j2, j3 = (LineString(FL.glatt(np.array(q), 3)) for q in (J1, J2, J3))
    x = np.linspace(10.198, 12.181, 22); zn = FO.z_oben(XN - x, np.full(len(x), Y_DACH)); vorn = Polygon([(10.198, 1.2), (13.42, 1.2)] + [tuple(p) for p in np.asarray(j1.coords)[::-1]] + [(a, b) for a, b in zip(x[::-1], zn[::-1])]).buffer(0); nd = LineString(np.column_stack([x, zn])); ni = Polygon(NISCHE).buffer(-.03).buffer(.03, quad_segs=4)
    fugen = unary_union([j1.buffer(.0032, cap_style=2), j2.buffer(.0024), j3.buffer(.0024), nd.buffer(.0024)]); hinten = unary_union([q.buffer(.014) for q in (j1, j2, j3, nd)]).difference(ni.buffer(.004)); feld = vorn.difference(ni).difference(fugen).difference(box(12.30, 0, 14, 1.95))
    for s in (1, -1):
        S = SCH[s]; flaeche(mb, S, feld, W, GX, GZ); flaeche(mb, S, hinten.intersection(box(10.198, 1.2, 13.5, 3.7)), F, GX, GZ, off=.007)
        for (a, b), r, art in (((12.022, 2.768), .061, "luefter"), ((12.244, 2.675), .039, "deckel")):          # Lüfter hinten, runder Deckel im vorderen Feld
            p = S.surface(a, b)[0]; n = -S.normal(a, b)[0]; w = np.linspace(0, 2 * math.pi, 12, False); h = float((((S.surface(a + r * np.cos(w), b + r * np.sin(w)) - p) @ n)).max()); T = mat4(frame_from_axis(n), p + n * (max(h, 0) + .0045))
            if art == "luefter": add_lathe(mb, E["tf_blau"], [(r + .001, -.018), (r, .002), (r - .003, .004), (r - .009, .004), (r - .013, .0)], 28, T); add_lathe(mb, E["tf_luefter"], [(r - .013, .0), (r - .023, .0), (r - .025, .0035), (r - .035, .0035), (r - .037, .0), (.013, .002), (0, .003)], 28, T)
            else: add_lathe(mb, F, [(r, .0006), (r - .0016, .0006)], 24, T, smooth=False); add_lathe(mb, F, [(.003, .0008), (0, .0008)], 8, T, smooth=False)
    # Dach: hinter dem Bogen; zum Oberlicht helle Schräge und steile Leibung
    e = ecken(); r = _oeffnung(); c = _ring(r); P0 = _dachpunkt(*c.T); k = np.nonzero(P0[:, 0] < e["R"][0] + .015)[0]; c = c[k[(np.abs(c[k, 0]) < .935) | (c[k, 1] > 3.08)]]; c = c[np.argsort(-np.arctan2(c[:, 0], c[:, 1] - 3.0))]; d = np.gradient(c, axis=0); q = np.column_stack([-d[:, 1], d[:, 0]]); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= np.where((q * (c - [0, 3.2])).sum(1, keepdims=True) < 0, -1, 1); P = _dachpunkt(*c.T); d2 = np.interp(P[:, 0], [11.90, 12.21], [.100, .053]); l2 = c + q * d2[:, None]; l1 = c + q * .029; H2, H1 = _dachpunkt(*l2.T), _dachpunkt(*l1.T); N2, N1, N0 = (FL.n_kopf(h) for h in (H2, H1, P)); A = H2 - N2 * tiefe(H2, N2)[:, None]; B = H1 - N1 * np.minimum(.100, .5 * (.050 + tiefe(H1, N1)))[:, None]; C = P - N0 * .050; m = np.array([1, -1, 1.0])
    rand = lambda M, a: np.vstack([a, M, a * m]); jy = 1.0785; ub = Polygon(np.vstack([[(10.198, -Y_DACH), (10.198, Y_DACH), (12.179, Y_DACH), (12.186, jy), (XE - .003, YA)], H2[:, :2], [(XE - .003, -YA), (12.186, -jy), (12.179, -Y_DACH)]])); ub = ub if ub.is_valid else ub.buffer(0); flaeche(mb, SCH[0], ub, W, GXD, GYD); netz(mb, np.array([rand(A, SCH[0].surface(XE - .003, YA)[0]), rand(B, e["C2"] - [.003, 0, 0])]), W); netz(mb, np.array([rand(B, e["C2"] - [.003, 0, 0]), rand(C, e["R"] - [.003, 0, 0])]), E["tf_wand_d"])
    j = np.array([e["JO"], e["C1"], e["C2"], e["R"]]); v = np.array([-.012, 0, 0]); beide(mb, np.array([j + v + [0, .004, .004], j + [.004, .004, .004]]), F)
    g, g2 = _ring(r, 72), _ring(r.buffer(-.030), 72); Q, Q2 = _dachpunkt(*g.T), _dachpunkt(*g2.T); G = np.array([Q - FL.n_kopf(Q) * .050, Q2 - FL.n_kopf(Q2) * .026]); netz(mb, np.concatenate([G, G[:, :1]], 1), E["tf_gummi"], zu=(False, True)); return r


def oberlicht(gl, E, r):
    """Von innen grün getönte Scheibe im Dach (nur von innen sichtbar)."""
    KO.flaeche(gl, KO.KV, r.buffer(-.028), E["glas_gruen"], np.arange(-1, 1.01, .15), np.arange(3.0, 3.5, .08), off=-.024, innen=True)


# ======================================================================= Fensterrahmen, Bogen, Fensterbank
_G, _K = linie(KANTE_G), linie(KNICK)
_glatt = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(t, float) - a) / (b - a), 0, 1))
f_w, f_v = (lambda t: np.interp(t, *KANTE_W)), (lambda t: np.interp(t, *KANTE_V))


def leiste(t, f, h=0.0):
    """Punkt der hellen Rahmenfläche: t längs von oben nach unten, f von der Scheibenkante (0) zum Knick (1), h zum Raum. Das Leistenende steht schräg."""
    t, f = np.broadcast_arrays(np.asarray(t, float), np.asarray(f, float)); u = t + .10 * np.minimum(f, .6) * np.cos(math.pi / 2 * np.clip(np.abs(t - T_ENDE) / .2, 0, 1)) ** 2; g, k = _G(u), _K(u); P = g * (1 - f[..., None]) + k * f[..., None]
    if np.any(h): d = _G(np.minimum(u + .01, 1)) - _G(np.maximum(u - .01, 0)); n = np.cross(d, k - g); n /= np.linalg.norm(n, axis=-1, keepdims=True); n *= np.where((n * (np.array([11.95, 0, 2.55]) - P)).sum(-1, keepdims=True) < 0, -1, 1); P = P + n * np.broadcast_to(np.asarray(h, float), t.shape)[..., None]
    return P


def rahmen(mb, E):
    W, D, F = E["tf_wand"], E["tf_wand_d"], E["tf_fuge"]; e = ecken(); S = SCH[1]; ta = np.concatenate([np.linspace(0, .5, 13), [.55, .60, T_ENDE]]); tb = np.linspace(T_ENDE, 1, 11); st = _glatt(.10, .28, ta); tief = -.013 * st
    # Blindleiste, Nut und helle Fläche; hinter dem Leistenende ohne Nut
    beide(mb, np.array([leiste(ta, 0), leiste(ta, f_w(ta), .002 + .004 * st)]), W); beide(mb, np.array([leiste(ta, f_w(ta), .002 + .004 * st), leiste(ta, f_w(ta) - .02, tief)]), E["tf_nut"], blick=(12.4, .3, 1.6)); beide(mb, np.array([leiste(ta, f_w(ta) - .03, tief), leiste(ta, f_v(ta), tief * .6)]), E["tf_nut"]); beide(mb, np.array([leiste(ta, f_v(ta), tief), leiste(ta, f_v(ta), 0), leiste(ta, (1 + f_v(ta)) / 2, .001), leiste(ta, 1)])[1:], W)
    beide(mb, np.array([leiste(tb, 0), leiste(tb, f_w(tb), .003)]), W); beide(mb, np.array([leiste(tb, f_w(tb), .003), leiste(tb, (1 + f_w(tb)) / 2, .002), leiste(tb, 1)]), W)
    q = np.linspace(f_w(T_ENDE), f_v(T_ENDE), 4); beide(mb, np.array([leiste(T_ENDE, q, .0025), leiste(T_ENDE, q, -.013)]), W, blick=(12.6, .8, 2.7)); q = np.linspace(.0, f_w(T_ENDE), 4); band(mb, leiste(T_ENDE, q, .0065), F, b=.0035);
    # dunkle Fläche bis zur Fuge am vorderen Feld und zur Ablage
    t = np.linspace(0, 1, 30); K = _K(t); j = np.array([(12.372, 2.8485)] + [(a + .0035, b + .003) for a, b in J1 if 12.38 < a < 13.3] + [(13.322, 2.074)]); L = S.surface(*linie(j)(np.linspace(0, 1, 24)).T); u = np.linspace(0, 1, 8)[1:, None]; L = np.vstack([L, L[-1] * (1 - u) + np.array([13.486, .648, 1.994]) * u]); L[23:, 2] = np.linspace(min(L[23, 2], 1.994), 1.994, 8); d = np.interp(t, [0, .86, 1], [0, 23 / 30, 1]); L = linie_grob(L, d); beide(mb, np.array([K, K * .5 + L * .5, L]), D)
    band(mb, np.array([leiste(0, f_w(0), .002), leiste(0, .6), e["K0"], (e["K0"] + e["JU"]) / 2, e["JU"]]), F, b=.0035)
    # Fensterbank zwischen den Fugen
    B = [list(r) for r in BANK]; B[1][5] = tuple(leiste(1, f_w(1), .003)); f = [linie(r)(np.linspace(0, 1, 9)) for r in B]; Y = lambda q: np.vstack([q[::-1], q[1:] * [1, -1, 1]])
    for i, mt in enumerate((W, W, D)): netz(mb, np.array([Y(f[i]), Y(f[i + 1])]), mt, blick=(11.95, 0, 2.55) if i < 2 else (13.0, 0, 1.2))
    band(mb, np.array([q[-1] for q in f]) - [0, .0015, 0], F, b=.005)
    # schwarzer Rand der Scheibe von innen und außen, bis zu den drei Geraden oben
    y = np.linspace(-1.1, 1.1, 89); sicht = KO.SCHEIBE.buffer(-.050).intersection(Polygon(np.vstack([np.column_stack([y, 2.153 + .16 * y * y]), np.column_stack([y, z_bl(y)])[::-1]]))); rand = KO.SCHEIBE.buffer(-.014).difference(sicht).intersection(Polygon(np.vstack([np.column_stack([y, steg(y) + .012]), [(1.1, 1.9), (-1.1, 1.9)]]))); [KO.flaeche(mb, KO.KV, rand, E["tf_gummi"], KO.GY, KO.GZ, off=o, innen=i) for o, i, rand in ((-.0118, True, rand.intersection(Polygon(np.vstack([np.column_stack([y, z_bl(y) + .003]), [(1.1, 1.9), (-1.1, 1.9)]])))), (-.0112, False, rand))]


def linie_grob(P, d):
    """Linienzug an Anteilen d seiner Punktfolge."""
    x = np.linspace(0, 1, len(P)); return np.column_stack([np.interp(d, x, P[:, k]) for k in range(3)])


def bogen(mb, E):
    """Dachbogen zwischen Frontscheibe und Oberlicht mit Knotenstück an beiden Enden, Rolloschlitz und Blende bis zur Scheibe."""
    W, D, F = E["tf_wand"], E["tf_wand_d"], E["tf_fuge"]; e = ecken(); n = 19; t = np.linspace(0, 1, n); c1 = linie(C1 + [tuple(e["C1"])])(t); y = np.interp(t, [0, .8, .92, 1], [0, .80, .915, .941]); z = np.where(t < .92, steg(y) + .092, np.interp(t, [.92, 1], [3.056, 3.066])); P = _dachpunkt(y, z); R = P - FL.n_kopf(P) * .050; R[-1] = e["R"]; v = _glatt(.80, 1, t)[:, None]; c2 = (R + (c1 - R) * .45 + np.array([-.010, 0, -.004])) * (1 - v) + e["C2"] * v
    beide(mb, np.array([R, c2]), D); beide(mb, np.array([c2, (c2 + c1) / 2 + np.array([-.004, 0, -.002]) * (1 - v), c1]), W)
    # Untersicht bis zum Schlitz und Knotenstück in einem Netz
    s = linie(SCHLITZ)(t); se = s[-1]; M = lambda a, b, u: np.asarray(a) * (1 - u) + np.asarray(b) * u; h = np.array([(12.293, .842, 2.870), (12.296, .856, 2.850), (12.316, .863, 2.831)]); A = np.vstack([c1, M(e["C1"], e["JO"], .35), M(e["C1"], e["JO"], .7), e["JO"], e["JM"], e["JU"]]); B = np.vstack([s, h, e["K0"], M(e["K0"], e["JU"], .5), e["JU"]]); beide(mb, np.array([A, (A + B) / 2, B]), D)
    i = np.vstack([(12.366, .857, 2.888), KANTE_G[0], leiste(0, .13), leiste(0, .27), e["K0"]]); H = np.vstack([se, h, e["K0"]]); u = np.array([1, 1, 1, 1, 0.0])[:, None]; flicken(mb, np.array([H, H * .5 + i * .5 - np.array([.003, .003, 0]) * u, i]), W)
    # Schlitz des Sonnenrollos, Blende, Halter in der Mitte
    b = linie(BLENDE_H)(t); o = np.array([0, 0, .012]); beide(mb, np.array([s, s + o, b + o, b]), E["tf_schlitz"], blick=(12.0, .3, 1.9)); yb = np.interp(t, [0, 1], [0, .893]); g = KO.KV.place(yb, z_bl(yb) - .0015, -.0124); beide(mb, np.array([b, (b + g) / 2, g]), D, blick=(12.0, .3, 1.9)); quader(mb, W, (12.395, 12.452), (-.023, .023), (3.046, 3.078), r=.003)


# ======================================================================= Nische der Seitenfenster
def nische(mb, gl, E):
    A, B, C = KO.kopffenster(); voll = unary_union([A, B, C]).buffer(.10).buffer(-.085, quad_segs=4); vorn = Polygon([(10, 1.5), (12.355, 1.5), (12.728, 2.160), (12.728, 3), (10, 3)]); innen = voll.intersection(vorn).buffer(-.014).buffer(.014, quad_segs=3); ni = Polygon(NISCHE).buffer(-.03).buffer(.03, quad_segs=4); r = shapely.geometry.polygon.orient(ni, 1.0).exterior; n = 72; c = np.array([r.interpolate(k / n, normalized=True).coords[0] for k in range(n)]); w = innen.exterior; d = np.array([w.interpolate(w.project(Point(q))).coords[0] for q in c]); posten = Polygon(d).buffer(0)
    for s in (1, -1):
        S, H = SCH[s], KO.KS[s]; a = S.surface(c[:, 0], c[:, 1]); b = H.place(d[:, 0], d[:, 1], -.052); m = np.array([np.append(a.mean(0)[:1], [0, 2.3])]); G = np.array([a, a * .5 + b * .5, b]); G = np.concatenate([G, G[:, :1]], 1); z = np.array([a[:, 0].mean(), s * 1.18, 2.30]); netz(mb, G, E["tf_nische"], blick=z, zu=(False, True)); KO.flaeche(mb, H, posten.difference(unary_union([A, B, C.buffer(-.034, join_style=1)])), E["tf_gummi"], KO.GX, KO.GZ, off=-.052, innen=True); KO.flaeche(mb, H, voll.difference(innen.buffer(-.004)), E["tf_gummi"], KO.GX, KO.GZ, off=-.046, innen=True)


# ======================================================================= Ablage unter der Scheibe, Konsolen, Schränke
def ablage(mb, E, L):
    """Helle Fläche von der Haubenkante zur Fensterbank: steigt vom Knick bei x = 13,2 m zur Haube an."""
    W = E["tf_ablage"]; k = len(L) // 2 + 1; l = L[:k][::-1]; S = SCH[1]; zb = 2.0; x = np.linspace(13.14, 12.05, 9); r = S.surface(x, np.array([_zu(S, a, zb) for a in x])); r[:, 2] = zb
    rand = np.vstack([[(*p[:2], zb) for p in BANK[3][:1] + BANK[3][1:]], [(13.330, .872, zb)], r]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rand, axis=0), axis=1))]); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(l, axis=0), axis=1))]); t = t / t[-1]; ende = .80 * d[-1]; u = np.interp(t, [0, .42, 1], [0, .30 * d[-1], ende]); u[np.argmin(abs(u - d[5]))] = d[5]; u[np.argmin(abs(u - d[6]))] = d[6]; B = np.column_stack([np.interp(u, d, rand[:, i]) for i in range(3)]); aus = B - l; aus[:, 2] = 0; aus /= np.linalg.norm(aus, axis=1, keepdims=True); B = B + aus * .020
    G = [l, l + [0, 0, .006] + aus * .003, l + [0, 0, .010] + aus * .012]; f0 = l + aus * .030 + [0, 0, .006]
    h = np.interp(np.arange(len(l)), [len(l) - 6, len(l) - 1], [1.0, 1.9])          # am Ende bleibt die Ablage erst flach, vom Führer aus verdeckt
    for f in np.linspace(0, .69, 7): p = f0 + (B - f0) * f; p[:, 2] = f0[:, 2] + (zb - f0[:, 2]) * (f / .69) ** h; G.append(p)
    G = np.array(G + [B]); beide(mb, G, W, blick=(13.2, 0, 3.2))
    # feine Fugen der mittleren Platte
    v = np.array([(*p[:2], 0) for p in BANK[3]]) - [.024, 0, 0]; v[-1, 1] = .640; for_ = np.vstack([v, np.column_stack([np.linspace(13.36, 12.36, 9), np.interp(np.linspace(13.36, 12.36, 9), [12.36, 13.46], [.399, .640]), np.zeros(9)])]); j = np.array([_hoehe(G, *p[:2]) for p in for_]); band(mb, j[:6], E["tf_fuge"], b=.0035, h=.0010, blick=(13.2, 0, 4.0)); band(mb, j[5:], E["tf_fuge"], b=.0035, h=.0010, blick=(13.2, 0, 4.0))
    # Stirnkante und Unterseite am seitlichen Ende, Lochreihen hinter der Scheibe
    d = np.interp(np.arange(len(G)), [0, 5], [.021, .027])[:, None] * [0, 0, 1.0]; beide(mb, np.array([G[:, -1], G[:, -1] - d]), W, blick=(11.6, 1.4, 2.1)); beide(mb, np.array([G[:, -1] - d, G[:, -2] - d]), W, blick=(12.0, .9, 0))
    for i, xx in enumerate((13.30, 13.34, 13.38)):
        for y in np.arange(-.54, .541, .06): add_lathe(mb, E["fuge"], [(.0042, .0006), (0, .0006)], 6, mat4(np.eye(3), (xx - .10 * y * y, y, zb)), smooth=False)
    return G


def _hoehe(G, x, y):
    """Punkt eines Netzes über der Stelle (x, y)."""
    for i in range(G.shape[0] - 1):
        for j in range(G.shape[1] - 1):
            for t in ((G[i, j], G[i, j + 1], G[i + 1, j + 1]), (G[i, j], G[i + 1, j + 1], G[i + 1, j])):
                a, b, c = t; D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(D) < 1e-12: continue
                u, v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / D, ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / D
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6: return a + (b - a) * u + (c - a) * v
    raise ValueError(f"({x:.3f}, {y:.3f}) liegt nicht auf dem Netz")


def _zu(S, x, z, n=26):
    """Kartenhöhe, bei der die Verkleidung an der Stelle x die Raumhöhe z hat."""
    lo, hi = z - .15, z + .35
    for _ in range(n): m = (lo + hi) / 2; lo, hi = (m, hi) if S.surface(x, m)[0, 2] < z else (lo, m)
    return (lo + hi) / 2


INNEN = [(12.030, .879), (11.865, .955), (11.700, 1.026), (11.480, 1.080), (11.250, 1.108), (10.780, 1.140)]          # Innenkante der Seitenkonsolen (Plan)
Z_KON = 1.905


def konsolen(mb, E):
    """Konsolen unter den Seitenfenstern und niedrige Schränke an der Glaswand."""
    import pult411 as PU
    W, D, F = E["tf_konsole"], E["tf_schrank"], E["fuge"]; P = np.array(FL.glatt(np.array(INNEN), 3)); a = SCH[1].surface(P[:, 0], np.full(len(P), Z_KON + .02)); a = np.column_stack([a[:, 0], a[:, 1] + .02])
    for s in (1, -1):
        m = [1, s]; v = np.array(PU.W_AUSSEN); xv = np.array([12.10, 12.20, 12.30, 12.40, 12.51]); av = SCH[1].surface(xv, np.full(5, Z_KON + .02))[:, :2] + [0, .02]; ebene_z(mb, W, Polygon(np.vstack([v[::-1], P, a[::-1], av]) * m).buffer(0), Z_KON, 1); q = np.array([np.column_stack([P + n * o, np.full(len(P), z)]) for n, o, z in ((_quer(P), 0, Z_KON), (_quer(P), -.003, Z_KON - .003), (_quer(P), -.004, Z_KON - .022), (_quer(P), .010, Z_KON - .026))]) * [1, s, 1]; netz(mb, q, W, blick=(11.4, 0, 1.9)); senkrecht(mb, D, [tuple(p) for p in (P + _quer(P) * .010) * m], FB, Z_KON - .024, (11.4, 0))
        # Schrank in der Ecke
        g = Polygon(np.array([(10.215, 1.40), (10.779, 1.40), (10.779, 1.153), (10.608, 1.153), (10.535, 1.047), (10.529, .955), (10.529, .341), (10.215, .341)]) * m).buffer(0); c = np.array([(10.779, 1.141), (10.608, 1.141), (10.545, 1.047), (10.539, .955), (10.539, .351), (10.225, .351)]) * m; ecke = bau.fillet_path(c, .022, 3); u = np.array([a_ for a_ in SCH[s].surface(np.array([10.20, 10.50, 10.79]), np.full(3, 1.97))[:, :2]]); pl = Polygon(np.vstack([ecke, u + [0, s * .02]])).buffer(0); saeulenkoerper(mb, E["tf_platte"], pl.intersection(box(10.215, -2, 10.80, 2)), 1.930, 1.955, caps=False); ebene_z(mb, E["tf_platte"], pl.intersection(box(10.215, -2, 10.80, 2)), 1.955, 1); i = bau.fillet_path(np.array([(10.770, 1.160), (10.600, 1.160), (10.525, 1.050), (10.519, .955), (10.519, .371), (10.225, .371)]) * m, .02, 3); senkrecht(mb, D, [tuple(p) for p in i], FB, 1.932, (11.6, 0)); f = Fl(mb, [10.5192, 0, FB], [0, 1, 0], [1, 0, 0])
        for y0, y1 in ((.385, .660), (.668, .943)): b0, b1 = sorted((s * y0 * 1000, s * y1 * 1000)); f.flach(F, box(b0, 30, b1, 660).difference(box(b0 + 3, 33, b1 - 3, 657)), .4); f.dreh(E["edelstahl"], b1 - 32 if s < 0 else b0 + 32, 380, [(14, 0), (14, 3), (10, 4), (0, 4)], 14)
    # Pult mit Schalttafel links hinten auf dem Schrank
    w = math.radians(22); n = np.array([math.cos(w), 0, math.sin(w)]); f = Fl(mb, np.array([10.360, .690, 1.955]) + n * .062 + np.array([-math.sin(w), 0, math.cos(w)]) * .168, [0, 1, 0], n); f.koerper(E["tf_platte"], rrect(-156, -160, 156, 156, 10, 3), -9, 0); f.flach(E["tafeln"], box(-141, -141, 141, 141), .4, lambda ab: E["bogen"].uv("schalttafel", ab)); g = Fl(mb, np.array([0, .690, 0.0]), [1, 0, 0], [0, -1, 0]); g.koerper(E["tf_schrank"], Polygon([(10232, 1955), (10404, 1955), (10291, 2256), (10250, 2262), (10232, 2240)]), -150, 150)
    import pultbilder411 as PB
    for k, z, _, _, d in PB.SCHALTER: a, b = PB.tafel_ort(k, z); f.dreh(E["griff_dunkel"], a, b, [(12, .4), (12, 3), (9.5, 4.5), (9, 13), (0, 14)], 16); u = f.neu(a, b, 14, math.radians(d)); u.kasten(E["weiss"], 0, 5.5, 1.6, 7, -.2, .3)
    a, b = PB.tafel_ort(6, 2); f.dreh(E["griff_dunkel"], a, b, [(14, .4), (14, 3), (12, 4)], 18); f.dreh(E["rot"], a, b, [(12, 3), (12, 9), (10, 11), (0, 11.5)], 18); a, b = PB.tafel_ort(5.5, 3); f.dreh(E["edelstahl"], a, b, [(11, .5), (11, 4), (9, 5.5), (4, 5.5), (4, 3), (0, 3)], 18)
    # links: Leselampe und Becherring; rechts: Druckmesser, Ablageschale
    f = Fl(mb, [11.46, 1.16, Z_KON], [0, -1, 0], [0, 0, 1]); f.dreh(E["edelstahl"], 0, 0, [(47, 0), (47, 5), (43, 7), (40, 5), (40, -1)], 26); f.dreh(E["griff_dunkel"], 0, 0, [(40, .4), (0, .4)], 20, False); g = Fl(mb, [11.70, 1.13, Z_KON], [0, -1, 0], [0, 0, 1]); g.dreh(E["griff_dunkel"], 0, 0, [(34, 0), (34, 8), (24, 13), (8, 15), (7, 40)], 20); p = np.array([[11.70, 1.13, Z_KON + .03], [11.70, 1.135, Z_KON + .12], [11.70, 1.12, Z_KON + .20], [11.70, 1.07, Z_KON + .215]]); tube(mb, E["griff_dunkel"], bau.fillet_path(p, .05, 6), .0055, 8); add_lathe(mb, E["griff_dunkel"], [(0, -.012), (.012, -.010), (.020, .012), (.027, .040), (.025, .042)], 18, mat4(frame_from_axis(np.array([.05, -.50, -.86])), (11.70, 1.07, Z_KON + .215)))
    f = Fl(mb, [11.880, -.990, Z_KON + .062], [-.35, -.94, 0], [-.70, .35, .62]); f.dreh(E["griff_dunkel"], 0, 0, [(54, -58), (54, -4), (51, 0), (45, 2.5), (43, -3)], 30); f.flach(E["tafeln"], Point(0, 0).buffer(42.5, 8), -3, lambda ab: E["bogen"].uv("druck", np.asarray(ab) * .97))
    for w, c, h in ((225 - 270 * 5 / 12, "rot", -1.6), (225 - 270 * 9.6 / 12, "griff_dunkel", -.6)): c0, s0 = math.cos(math.radians(w)), math.sin(math.radians(w)); f.flach(E[c], Polygon([(-9 * c0 + 1.6 * s0, -9 * s0 - 1.6 * c0), (30 * c0, 30 * s0), (-9 * c0 - 1.6 * s0, -9 * s0 + 1.6 * c0)]), h)
    f.dreh(E["griff_dunkel"], 0, 0, [(4.5, -3), (4, 1), (0, 1.4)], 10); quader(mb, E["griff_dunkel"], (11.36, 11.62), (-1.225, -1.120), (Z_KON - .001, Z_KON + .012), r=.004)


def _quer(P): d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); q = np.column_stack([-d[:, 1], d[:, 0]]); return q * np.where(q[:, 1:] < 0, -1, 1)          # nach außen (+y)


def _quer3(P): return np.column_stack([_quer(P), np.zeros(len(P))])


# ======================================================================= Glaswand, Decke, Boden
YP = .305                             # Säulen neben der Tür
ZTUER = 3.190


def rueckwand(mb, gl, E, M):
    """Glaswand zur Lounge mit zwei Säulen und Glastür; Rahmen schließt den Ring zwischen beiden Räumen. Rückgabe Tür (Netz, Drehpunkt)."""
    import raum411 as RA
    zd = float(FO.z_oben(XN - 10.20, np.array([Y_DACH]))[0]); h = np.vstack([SCH[1].surface(np.full(30, 10.20), np.linspace(_zu(SCH[1], 10.20, 1.27), zd, 30))[:, 1:], SCH[0].surface(np.full(16, 10.20), np.linspace(Y_DACH, 0, 16))[1:, 1:]]); a = Polygon(np.vstack([[(h[0, 0], 1.20)], h, h[::-1] * [-1, 1], [(-h[0, 0], 1.20)]])).buffer(0); b = RA.saal(); R = E["tf_rahmen"]; aus = a.union(b).buffer(.014); I = a.intersection(b)
    w = np.radians(np.arange(-88, 89, 2.0)); o = np.array([0, 2.15]); rr = np.array([I.exterior.intersection(LineString([o, o + 3 * np.array([math.cos(t), math.sin(t)])])).distance(Point(o)) for t in np.concatenate([w, w[1:] * 0 + math.pi / 2])][:len(w)]); rr = np.array([rr[max(i - 7, 0):i + 8].min() for i in range(len(rr))]); k = np.exp(-(np.arange(-8, 9) / 4.0) ** 2); rr = np.convolve(np.pad(rr, 8, mode="edge"), k / k.sum(), "valid") - .035; v = o + rr[:, None] * np.column_stack([np.cos(w), np.sin(w)]); v = v[v[:, 1] > 1.5]; v = np.vstack([[(v[0, 0], FB)], v]); innen = Polygon(np.vstack([v, v[::-1] * [-1, 1]])).buffer(0).intersection(box(-2, FB, 2, 4)); ring = aus.difference(innen).intersection(box(-2, FB, 2, 4)); platte_x(mb, R, ring, 10.176, .024); ebene_x(mb, R, ring, 10.176, -1)
    A = E["chrom"]
    for s in (1, -1): cylinder(mb, A, (XR + .001, s * YP, FB), (XR + .001, s * YP, innen.bounds[3] - .004), .021, 20, caps=False); f = innen.intersection(box(YP + .012, FB + .665, 2, 4) if s > 0 else box(-2, FB + .665, -YP - .012, 4)); [ebene_x(gl, M["glas_klar"], f, XR + d, n) for d, n in ((.003, 1), (-.003, -1))]
    f = innen.intersection(box(-YP + .012, ZTUER + .006, YP - .012, 4)); [ebene_x(gl, M["glas_klar"], f, XR + d, n) for d, n in ((.003, 1), (-.003, -1))]; quader(mb, A, (XR - .012, XR + .012), (-YP, YP), (ZTUER - .001, ZTUER + .022), r=.003)
    # Tür: Glasblatt an der linken Säule, Griffstange, Bildzeichen
    T = MeshBuilder(); g = box(-YP + .026, FB + .012, YP - .026, ZTUER - .006); G = MeshBuilder(); [ebene_x(G, M["glas_klar"], g, XR + d, n) for d, n in ((.004, 1), (-.004, -1))]; [platte_x(T, M["alu"], box(-YP + .026, z0, YP - .026, z1), XR - .006, .012) or ebene_x(T, M["alu"], box(-YP + .026, z0, YP - .026, z1), XR - .006, -1) for z0, z1 in ((FB + .012, FB + .080), (ZTUER - .040, ZTUER - .006))]
    for d in (.030, -.030): cylinder(T, A, (XR + d, -.225, FB + .82), (XR + d, -.225, FB + 1.22), .0095, 12); [cylinder(T, A, (XR + d, -.225, q), (XR + d * .1, -.225, q), .006, 8, caps=False) for q in (FB + .88, FB + 1.16)]
    for z0 in (FB + .10, ZTUER - .10): quader(T, A, (XR - .013, XR + .013), (YP - .050, YP - .014), (z0 - .045, z0 + .045), r=.003)
    for d, n in ((-.0052, -1), (.0052, 1)): f = Fl(T, [XR + d, 0, FB + 1.10], [0, float(n), 0], [n, 0, 0]); f.flach(E["tafeln"], box(-29.5, -29.5, 29.5, 29.5), 0, lambda ab: E["bogen"].uv("zutritt", ab))
    p = np.array([XR, YP - .012, FB]); T.localize(p); G.localize(p); return T, G, p, a


def decke_boden(mb, li, E):
    """Leuchten im Dachfeld, Gummiboden."""
    for s in (1, -1):
        for x0, x1 in ((10.62, 11.18),): x = np.linspace(x0, x1, 5); y = np.array([.34, .44, .54]) * s; P = np.array([SCH[0].place(np.full(3, a), y, -.004) for a in x]); netz(li, P, E["licht_fst"], blick=(11, 0, 2)); r = np.vstack([P[0], P[1:, 2], P[-1, 1::-1], P[-2:0:-1, 0]]); tube(mb, E["alu"], np.vstack([r, r[:2]]), .006, 6, caps=False)
    P = np.array([SCH[1].surface(x, _zu(SCH[1], x, FB + .01))[0] for x in np.linspace(10.19, 12.55, 14)]); ebene_z(mb, E["tf_boden"], Polygon(np.vstack([P[:, :2], [(12.62, .70), (12.62, -.70)], (P[:, :2] * [1, -1])[::-1]])).buffer(0), FB, 1, .5)


# ======================================================================= Stoffe, Zusammenbau
def stoffe(M):
    """Eigene Stoffe; Kopien der auch im Fahrgastraum benutzten, damit sich beide Räume getrennt beleuchten lassen."""
    import materialhc as MH, material411 as MT, pultbilder411 as PB
    from material import srgb
    P = lambda n, *a, **k: MH.neu("ICE " + n + " Fst", *a, **k); E = dict(M)
    for k in ("alu", "edelstahl", "fuge", "weiss", "fahrersitz", "dunkel_i", "armpolster_1", "schwarz_i"):
        n = M[k].name + " St"; m = bau.bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n
        E[k] = m
    wand = srgb(178, 184, 196); E["tf_wand"] = P("Verkleidung", wand, rough=.50); E["tf_wand_d"] = P("Verkleidung dunkel", srgb(150, 157, 172), rough=.52); E["tf_fuge"] = P("Verkleidung Fuge", srgb(44, 49, 62), rough=.8); E["tf_gummi"] = P("Scheibendichtung", srgb(10, 11, 13), rough=.6); E["tf_blau"] = P("Luefter blaugrau", srgb(96, 106, 126), rough=.45); E["tf_luefter"] = P("Luefter", srgb(52, 57, 66), rough=.55); E["tf_nut"] = P("Verkleidung Nut", srgb(70, 75, 88), rough=.7); E["tf_schlitz"] = P("Rolloschlitz", srgb(18, 26, 48), rough=.7); E["tf_nische"] = P("Fensternische", srgb(134, 141, 154), rough=.55); E["tf_ablage"] = P("Ablage", srgb(158, 170, 186), rough=.45)
    E["tf_konsole"] = P("Konsole", srgb(150, 157, 170), rough=.45); E["tf_schrank"] = P("Schrank", srgb(92, 98, 110), rough=.55); E["tf_platte"] = P("Schrankplatte", srgb(120, 126, 138), rough=.45); E["tf_rahmen"] = P("Glaswand Rahmen", srgb(140, 146, 156), rough=.45, metal=.2); E["tf_boden"] = P("Gummiboden", srgb(52, 55, 62), rough=.75); E["chrom"] = P("Chrom", (.80, .81, .82), rough=.12, metal=1.0); E["glas_gruen"] = P("Glas gruen", srgb(66, 124, 96), rough=.04, alpha=.55, spec=.6); E["glas_gruen"].use_backface_culling = True
    E["pult_hell"] = P("Pultplatte", srgb(176, 185, 198), rough=.42); E["pult_dunkel"] = P("Pult dunkel", srgb(30, 32, 38), rough=.7); E["pult_unten"] = P("Pultschrank", srgb(66, 63, 64), rough=.6); E["pult_rand"] = P("Pult Schalterrand", srgb(150, 156, 168), rough=.4); E["pult_wange"] = P("Pultwange", srgb(96, 104, 134), rough=.48); E["haube"] = P("Haube blau", srgb(36, 48, 74), rough=.48); E["mulde"] = P("Tabletmulde", srgb(16, 17, 20), rough=.6)
    E["griff_grau"] = P("Schalter grau", srgb(120, 125, 133), rough=.42); E["griff_dunkel"] = P("Schalter dunkel", srgb(24, 26, 30), rough=.45); E["griff_hell"] = P("Hebelscheibe", srgb(196, 199, 203), rough=.4); E["griff_kegel"] = P("Hebelgriff", srgb(128, 133, 140), rough=.35, metal=.25); E["silber"] = P("Silber", srgb(186, 189, 192), rough=.30, metal=.7); E["klammer"] = P("Papierklammer", srgb(214, 212, 200), rough=.5); E["rot"] = P("Rot", srgb(186, 24, 30), rough=.4); E["blau_licht"] = P("Taster blau", srgb(30, 60, 190), rough=.3); E["tablet"] = P("Tablet weiss", srgb(226, 228, 230), rough=.3, coat=.4); E["riffel"] = P("Pedalplatte", srgb(120, 124, 128), rough=.4, metal=.5)
    A, H = PB.tafeln(); E["bogen"], E["schirmbogen"] = A, PB.schirme(); L = MT.LICHTER; bild = lambda n, im, **k: bau.image_material(n, bau.image_from_pil(n, im), **k)
    m = bild("Licht_Pult_Tasten", A.im, rough=.42, emit_strength=L["Licht_Pult_Tasten"][1]); nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bau.image_from_pil("Licht_Pult_Tasten_Nacht", H.im); [nt.links.remove(l) for l in list(b.inputs["Emission Color"].links)]; nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); E["tafeln"] = m; E["schirme"] = bild("Licht_Pult", E["schirmbogen"].im, rough=.16, emit_strength=L["Licht_Pult"][1]); return E


def _umriss(b0, b1, l, r):
    """Trapez mit runden Ecken: Breite b0 bei v = 0, b1 bei v = l; Punkte (v, y)."""
    return bau.densify_ring(np.asarray(bau.smooth_poly([(0, -b0 / 2), (l, -b1 / 2), (l, b1 / 2), (0, b0 / 2)], r, 4).exterior.coords), .11)


def polster(mb, mat, U, prof, T, wulst=lambda p: 0.0, ringe=(.72, .40)):
    """Polster über einem geschlossenen Umriss U: prof = Liste (Einzug, Höhe) von der Unterkante zur Oberseite; wulst(p) hebt die Oberseite an."""
    U = np.asarray(U, float); e = np.roll(U, -1, 0) - np.roll(U, 1, 0); N = np.column_stack([e[:, 1], -e[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True); N = N if Polygon(U).exterior.is_ccw else -N; c = U.mean(0); pr = np.asarray(prof, float); hm = pr[-1, 1]; G = []
    for d, h in pr: p = U - N * d; f = np.clip((h - pr[0, 1]) / (hm - pr[0, 1]), 0, 1); G.append(np.column_stack([p, h + f * np.array([wulst(q) for q in p])]))
    q = U - N * pr[-1, 0]
    for k in ringe + (.001,): p = c + (q - c) * k; G.append(np.column_stack([p, [hm + wulst(v) for v in p]]))
    G = np.array(G); G = np.concatenate([G, G[:, :1]], 1) @ T[:3, :3].T + T[:3, 3]; gitter(mb, G, mat, None, (False, True), 1.0 if np.cross(G[-2, 0] - G[-3, 0], G[-3, 1] - G[-3, 0]) @ T[:3, 2] > 0 else -1.0)


def sitz(mb, E, x=11.42):
    """Führersitz: gefederter Fuß, Sitzkissen, Lehne mit Seitenwangen, Kopfstütze, zwei Armlehnen; x = Vorderkante der Lehne."""
    S, D, K = E["fahrersitz"], E["dunkel_i"], E["schwarz_i"]; A = E["armpolster_1"]; rund = [(.022, 0.0), (.006, .010), (0.0, .030), (0.0, .066), (.006, .088), (.022, .104), (.050, .112)]; zk = FB + .372
    w = lambda q: .020 * np.clip((abs(q[1]) - .150) / .07, 0, 1) - .012 * np.clip(1 - ((q[0] - .24) / .22) ** 2, 0, 1) - .020 * np.clip((q[0] - .42) / .09, 0, 1) ** 2; R = rot_y(math.radians(-3)); polster(mb, S, _umriss(.46, .50, .500, .06), rund, mat4(R, (x - .010, 0, zk)), w); add_box(mb, D, (.460, .440, .050), (x + .222, 0, zk - .016), r=.014, rot=R)
    a = math.radians(12); L = np.column_stack([[-math.sin(a), 0, math.cos(a)], [0, 1.0, 0], [math.cos(a), 0, math.sin(a)]]); o = np.array([x - .090, 0, zk + .068]); q = lambda h: .034 * np.clip((abs(h[1]) - .110) / .10, 0, 1) - .030 * np.clip((h[0] - .47) / .16, 0, 1) ** 2 + .012 * math.exp(-((h[0] - .16) / .10) ** 2)          # Lendenstütze, Seitenwangen
    polster(mb, S, _umriss(.470, .390, .630, .07), [(.024, 0.0), (.006, .010), (0.0, .030), (0.0, .050), (.008, .070), (.024, .086), (.055, .094)], mat4(L, o), q); polster(mb, D, _umriss(.450, .370, .610, .07), [(.0, 0.0), (0.0, .014), (.02, .030), (.05, .034)], mat4(L * np.array([1, -1, -1]), o + L @ np.array([.010, 0, .004]))); polster(mb, S, _umriss(.280, .250, .190, .05), [(.020, 0.0), (.004, .010), (0.0, .028), (0.0, .046), (.008, .064), (.024, .078), (.045, .084)], mat4(L, o + L @ np.array([.662, 0, -.004])), ringe=(.5,)); polster(mb, D, _umriss(.260, .230, .170, .05), [(0.0, 0.0), (.004, .010), (.03, .016)], mat4(L * np.array([1, -1, -1]), o + L @ np.array([.672, 0, -.002])), ringe=(.5,)); [cylinder(mb, E["edelstahl"], o + L @ np.array([.590, t, .020]), o + L @ np.array([.720, t, .020]), .007, 10) for t in (-.06, .06)]
    for t in (1, -1): add_box(mb, A, (.300, .056, .046), (x + .085, t * .292, zk + .290), r=.014, rot=rot_y(math.radians(-4))); add_box(mb, D, (.060, .030, .060), (x - .080, t * .264, zk + .280), r=.010); add_box(mb, D, (.030, .026, .230), (x - .070, t * .262, zk + .170), r=.008); add_lathe(mb, D, [(.030, 0), (.030, .008), (.022, .012), (0, .012)], 16, mat4(frame_from_axis(Y_ * t), (x - .075, t * .278, zk + .280)))
    for i in range(5): k = .330 - .024 * (i % 2); add_box(mb, K, (k, k, .044), (x + .200, 0, FB + .112 + i * .042), r=.012, seg=2)
    add_box(mb, D, (.420, .400, .030), (x + .205, 0, FB + .326), r=.008); add_box(mb, D, (.400, .380, .034), (x + .200, 0, FB + .076), r=.008); add_lathe(mb, D, [(.085, .062), (.085, .020), (.235, .010), (.240, 0.0)], 24, mat4(np.eye(3), (x + .200, 0, FB))); add_box(mb, D, (.380, .030, .050), (x + .21, -.230, FB + .340), r=.008); [add_box(mb, D, (.016, .060, .016), (x + t, -.262, FB + .340), r=.005) for t in (.22, .33)]


def baue(M):
    """Führerstand für beide Endwagen: dict(raum, licht, glas = Netze; teile = [(Name, Netz, (Ort, Achsen), Angaben)]; tuer = (Netz, Glas, Drehpunkt))."""
    import pult411 as PU
    E = stoffe(M); mb, li, gl = MeshBuilder(), MeshBuilder(), MeshBuilder(); r = verkleidung(mb, E); oberlicht(gl, E, r); rahmen(mb, E); bogen(mb, E); nische(mb, gl, E); H, T = PU.baue(mb, E); PU.wangen(mb, E, ablage(mb, E, H)); konsolen(mb, E); tuer = rueckwand(mb, gl, E, M); decke_boden(mb, li, E); sitz(mb, E); return dict(raum=mb, licht=li, glas=gl, teile=T, tuer=tuer[:3], stoffe=E)
