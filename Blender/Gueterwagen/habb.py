"""Schiebewandwagen Habbiins 344 der DB Cargo: Länge über Puffer 23,90 m, Drehzapfenabstand 18,36 m, vier Schiebewände (je Seite zwei).
Querschnitt, Rippenteilung und Untergestell aus der Typzeichnung, Farben und Stirnwand nach dem Werkfoto.

Jede Wand lässt sich einzeln öffnen: Sie rückt nach außen und fährt dann vor die andere Wand derselben Seite."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, blech, handrad, u_profil, ebene_x, ebene_y, ebene_z
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, rot_y, tube
import ende_gw as EN
import ladung as LA

LUEP, DZ, XK, XP = 23.900, 18.360, 11.330, 11.950
Z_BODEN, Z_WU, X0, X1 = 1.200, 1.180, .095, 11.420          # Fußboden, Unterkante der Wände, Wandanfang und -ende
HAUT = np.array([(1.430, 1.180), (1.430, 3.130), (1.412, 3.262), (1.352, 3.420), (1.262, 3.572), (1.146, 3.712), (1.005, 3.834), (.842, 3.934), (.665, 4.008), (.505, 4.058)])          # Wandblech außen von unten nach oben (|y|, z)
RIPPEN = [1.070 + .9155 * i for i in range(11)]
OFFEN_Y, OFFEN_X = .135, 11.400          # Hub nach außen, Fahrweg vor die Nachbarwand
UNTEN = [(11.330, .925), (7.460, .925), (6.640, .410), (0.0, .410)]

_l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(HAUT, axis=0), axis=1))])
_t = np.gradient(HAUT, _l, axis=0); _t[0] = _t[1] = (0, 1); NORM = np.stack([_t[:, 1], -_t[:, 0]], 1); NORM /= np.linalg.norm(NORM, axis=1)[:, None]


def _lage(z): return float(np.interp(z, HAUT[:, 1], _l))


def _kontur(u0, u1, off=0.0):
    """Punkte und Normalen der Wandlinie zwischen zwei Lagen, um off nach außen versetzt."""
    U = np.unique(np.concatenate([[u0, u1], _l[(_l > u0) & (_l < u1)]])); P = np.stack([np.interp(U, _l, HAUT[:, k]) for k in (0, 1)], 1); N = np.stack([np.interp(U, _l, NORM[:, k]) for k in (0, 1)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; return P + N * off, N


def _streifen(mb, mat, xo, u0, u1):
    """Fläche entlang der Wandlinie; xo = Liste (x, Versatz) über die Breite. Gibt Rippen und Bleche mit weichen Normalen."""
    A = [_kontur(u0, u1, o) for _, o in xo]; n = len(A[0][0])
    for i in range(len(xo) - 1):
        (xa, oa), (xb, ob) = xo[i], xo[i + 1]; (P, N), (Q, _) = A[i], A[i + 1]; d = np.array([xb - xa, ob - oa]); q = np.array([-d[1], d[0]]) / np.linalg.norm(d); q = q if q[1] > 0 else -q; V = np.array([(xa, *p) for p in P] + [(xb, *p) for p in Q]); NN = np.array([(q[0], *(m * q[1])) for m in N] * 2); mb.add(V, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], mat, normals=NN, flip_to=NN)


def wand(M, e):
    """Schiebewand der Seite +y, Hälfte e; außen Leichtmetall mit Rippen, innen glatt."""
    mb = MeshBuilder(); si, f, inn = M["habb_silber"], M["habb_feld"], M["habb_innen"]; u = [_lage(z) for z in (1.180, 1.410, 3.010, 3.262)]; ue = _l[-1]; X = lambda x: e * x
    _streifen(mb, f, sorted([(X(X0 + .02), 0.0), (X(X1 - .02), 0.0)]), u[1] - .02, ue); P, N = _kontur(u[0], ue, -.050); V = np.array([(X(x), *p) for x in (X0, X1) for p in P]); NN = np.array([(0, *-m) for _ in (0, 1) for m in N]); n = len(P); mb.add(V, [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], inn, normals=NN, flip_to=NN)
    for x in RIPPEN:
        for a, b in ((u[1], u[2]), (u[3], ue)): _streifen(mb, si, sorted([(X(x) - .126, 0.0), (X(x) - .106, .026), (X(x) + .106, .026), (X(x) + .126, 0.0)]), a, b)
    # Rahmen: unterer Holm, Längsgurt, Endsäulen, oberer Rand
    laengs(mb, si, Polygon([(1.388, 1.180), (1.462, 1.180), (1.462, 1.396), (1.448, 1.412), (1.388, 1.412)]), X(X0), X(X1)); laengs(mb, si, Polygon([(1.405, 3.000), (1.450, 3.000), (1.466, 3.018), (1.466, 3.150), (1.444, 3.268), (1.405, 3.262)]), X(X0), X(X1)); quader(mb, si, (X(X0 + .02), X(X1 - .02)), (1.462, 1.470), (1.205, 1.225))
    for x0, x1 in ((X0, X0 + .190), (X1 - .200, X1)):
        _streifen(mb, si, sorted([(X(x0), .026), (X(x1), .026)]), u[1] - .01, ue)
        xi = x1 if x0 == X0 else x0; P, N = _kontur(u[1] - .01, ue, .026); Q, _ = _kontur(u[1] - .01, ue, -.002); m = len(P); d = (e if x0 == X0 else -e); mb.add(np.array([(X(xi), *p) for p in P] + [(X(xi), *p) for p in Q]), [(k, k + 1, m + k + 1, m + k) for k in range(m - 1)], si, flip_to=np.tile((float(d), 0, 0), (2 * m, 1)))
    for x, d in ((X0, -e), (X1, e)): P, _ = _kontur(u[0], ue, .026); Q, _ = _kontur(u[0], ue, -.050); m = len(P); mb.add(np.array([(X(x), *p) for p in P] + [(X(x), *p) for p in Q]), [(k, k + 1, m + k + 1, m + k) for k in range(m - 1)], si, flip_to=np.tile((float(d), 0, 0), (2 * m, 1)))
    P, N = _kontur(ue - .001, ue, .026); Q, _ = _kontur(ue - .001, ue, -.050); a, b = P[-1], Q[-1]; laengs(mb, si, Polygon([a, a + [-.030, .010], b + [-.030, .010], b]).buffer(0), X(X0), X(X1)); ebene_z(mb, si, box(min(X(X0), X(X1)), 1.382, max(X(X0), X(X1)), 1.460), 1.1802, -1)
    # Griffe, Kranösen, Zettelhalter, Laufrollen
    for x in (X1 - .245, X0 + .245): rohr(mb, si, [(X(x), 1.452, 1.62), (X(x), 1.512, 1.62), (X(x), 1.512, 2.74), (X(x), 1.452, 2.74)] if x > 5 else [(X(x), 1.452, 1.70), (X(x), 1.505, 1.70), (X(x), 1.505, 2.10), (X(x), 1.452, 2.10)], .0125, .035, 8, 3)
    for x in (8.56, 2.75): quer(mb, si, Polygon([(X(x) - .09, 2.998), (X(x) + .09, 2.998), (X(x) + .02, 2.86), (X(x) - .02, 2.86)]).difference(Point(X(x), 2.93).buffer(.024, quad_segs=3)), 1.440, 1.456)
    for x in (10.15, 7.23, 4.21, 1.20): quader(mb, M["gw_zink"], (X(x) - .080, X(x) + .080), (1.392, 1.476), (1.118, 1.196), r=.008); cylinder(mb, M["gw_schwarz"], (X(x), 1.400, 1.120), (X(x), 1.450, 1.120), .042, 14)
    return mb


def _stirn(M, rot):
    """Stirnwand mit A-Bock, Quergurt, Sickenblech unten und glattem Blech oben, Rangierertritte und Griffe."""
    mb = MeshBuilder(); i = M["habb_innen"]; K = Polygon([(-y, z) for y, z in HAUT] + [(y, z) for y, z in HAUT[::-1]]).buffer(0); u = K.intersection(box(-2, 2.98, 2, 5)); laengs(mb, rot, u, 11.425, 11.436); ebene_x(mb, i, K.buffer(-.03).intersection(box(-2, Z_BODEN, 2, 5)), 11.420, -1); r = K.difference(K.buffer(-.055, join_style=2)); laengs(mb, rot, r.intersection(box(-2, 1.17, 2, 4.07)), 11.425, 11.560)
    P = [(-1.385, .0)]; n = 9; t = 2.77 / n
    for k in range(n): a = -1.385 + k * t; P += [(a + .045, 0), (a + .085, .060), (a + t - .085, .060), (a + t - .045, 0)]
    P += [(1.385, .0)]
    for (a, d), (b, f) in zip(P[:-1], P[1:]):
        if b - a > 1e-6: mb.add(np.array([(11.430 + d, a, 1.170), (11.430 + f, b, 1.170), (11.430 + f, b, 2.930), (11.430 + d, a, 2.930)]), [(0, 1, 2, 3)], rot, flip_to=np.tile((1.0, 0, 0), (4, 1)))
    quader(mb, rot, (11.430, 11.640), (-1.470, 1.470), (2.914, 3.070), r=.010); quader(mb, rot, (11.330, 11.560), (-1.440, 1.440), (1.030, 1.185))
    for s in (1, -1):
        A, B = np.array([.219, 4.060]), np.array([.589, 1.180]); d = (B - A) / np.linalg.norm(B - A); q = np.array([-d[1], d[0]]); w = .070; pts = lambda o0, o1, f=0: Polygon([(s * (p + q * o)[0], (p + q * o)[1]) for p, o in ((A, o0), (B, o0), (B, o1), (A, o1))])
        lo = [Point(s * (A + d * k)[0], (A + d * k)[1]).buffer(.036, quad_segs=3) for k in (.30, .55, .80)]; web = pts(-w, w)
        for l in lo: web = web.difference(l)
        laengs(mb, rot, web, 11.655, 11.668); laengs(mb, rot, pts(-w, -w + .012), 11.436, 11.668); laengs(mb, rot, pts(w - .012, w), 11.436, 11.668)
        balken(mb, rot, (11.60, s * .30, 3.90), (11.60, s * 1.02, 3.08), .030, .030, (1, 0, 0)); quader(mb, M["habb_silber"], (11.600, 11.760), (s * 1.330, s * 1.470), (2.930, 3.055), r=.008); ebene_x(mb, M["gw_schwarz"], box(min(s * 1.36, s * 1.44), 2.96, max(s * 1.36, s * 1.44), 3.03), 11.7605, 1)
        quader(mb, rot, (11.43, 11.62), (s * 1.27, s * 1.33), (1.18, 2.92)); EN.rost(mb, M, (11.400, 11.660), (s * 1.030, s * 1.400), 1.530); EN.rost(mb, M, (XK - .04, XK + .22), (s * 1.080, s * 1.400), .480); [quader(mb, rot, (XK + .06, XK + .10), (s * y - .015, s * y + .015), (.47, 1.04)) for y in (1.10, 1.38)]
    for y, z0, z1 in ((1.17, 1.75, 2.45), (-1.17, 1.75, 2.45)): rohr(mb, M["gw_gelb"], [(11.480, y, z0), (11.690, y, z0), (11.690, y, z1), (11.480, y, z1)], .0145, .05, 8)
    rohr(mb, M["gw_gelb"], [(11.690, -1.42, 1.02), (11.690, -1.42, 2.62), (11.690, -1.30, 2.74), (11.500, -1.30, 2.74)], .0145, .08, 8); EN.zug_stoss(mb, M, rot, XK, XP, b=.550, gross=True, zh=.880); EN.kopfstueck(mb, rot, XK, 1.330, .840, 1.185)
    for s in (1, -1): EN.seilhaken(mb, M, 9.05, s, 1.335, .930)
    return mb


def kasten(M, rot):
    """Alles Feste: Untergestell, Boden, Dachträger, Mittelbügel, Stirnwände, Bremse."""
    mb = MeshBuilder(); si, i = M["habb_silber"], M["habb_innen"]; W = Polygon([(-x, z) for x, z in UNTEN] + [(x, z) for x, z in UNTEN[::-1][1:]] + [(XK, 1.150), (-XK, 1.150)]).buffer(0); U = np.array([(-x, z) for x, z in UNTEN] + [(x, z) for x, z in UNTEN[::-1][1:]])
    for k in range(6): W = W.difference(Point(2.0 + .4 * k, .830).buffer(.140, quad_segs=5)).difference(Point(-2.0 - .4 * k, .830).buffer(.140, quad_segs=5))
    for s in (1, -1):
        quer(mb, rot, W, s * 1.160, s * 1.170); quer(mb, rot, Polygon(np.vstack([U, (U + [0, .016])[::-1]])).buffer(0), s * 1.080, s * 1.250); laengs(mb, rot, Polygon([(s * 1.05, 1.095), (s * 1.440, 1.095), (s * 1.440, .965), (s * 1.428, .965), (s * 1.428, 1.083), (s * 1.05, 1.083)]), -XK, XK)
        quader(mb, M["gw_zink"], (-XK + .05, XK - .05), (s * 1.392, s * 1.428), (1.095, 1.112)); rohr(mb, rot, [(-8.9, s * 1.462, 1.010), (8.9, s * 1.462, 1.010)], .016, 0, 8); [quader(mb, rot, (x - .035, x + .035), (s * 1.17, s * 1.476), (.940, 1.085)) for x in (*np.arange(-10.6, 10.7, 1.325),)]
        for x in (10.18, 1.27, -1.27, -10.18): quader(mb, M["gw_zink"], (x - .16, x + .16), (s * 1.440, s * 1.500), (1.030, 1.085), r=.008); balken(mb, M["gw_gelb"], (x - .10, s * 1.505, 1.055), (x + .12, s * 1.505, .985), .030, .012)
    F = box(-X1, -1.375, X1, 1.375); ebene_z(mb, M["habb_boden"], F, Z_BODEN, 1); ebene_z(mb, rot, F, 1.150, -1); [ebene_y(mb, rot, box(-X1, 1.150, X1, Z_BODEN), s * 1.375, s) for s in (1, -1)]; [ebene_z(mb, M["gw_schwarz"], box(x - .002, -1.37, x + .002, 1.37), Z_BODEN + .0006, 1) for x in np.arange(-10.8, 10.9, 1.2)]; [ebene_z(mb, M["gw_rost"], box(min(e * 10.95, e * X1), -1.37, max(e * 10.95, e * X1), 1.37), Z_BODEN + .0012, 1) for e in (1, -1)]
    for s in (1, -1): [quader(mb, M["gw_zink"], (x - .05, x + .05), (s * 1.27, s * 1.33), (Z_BODEN, Z_BODEN + .012)) for x in np.arange(-10.2, 10.3, 1.2) if abs(x) > .2]
    # Dachlängsträger mit Laufrost oben, darunter Dichtgummi zu den Wänden
    laengs(mb, si, Polygon(doppelt_yz([(.336, 4.270), (.454, 4.200), (.454, 3.963)]) + [(.420, 3.963), (.420, 4.180), (.325, 4.238), (-.325, 4.238), (-.420, 4.180), (-.420, 3.963)]), -11.565, 11.565); ebene_z(mb, i, box(-11.42, -.42, 11.42, .42), 4.000, -1); KS = Polygon([(-.470, 3.950), (.470, 3.950), (.470, 4.205), (.345, 4.277), (-.345, 4.277), (-.470, 4.205)])
    for e in (1, -1): laengs(mb, rot, KS.difference(box(-.120, 4.010, .120, 4.170)), e * 11.500, e * 11.700); ebene_x(mb, M["gw_schwarz"], box(-.125, 4.005, .125, 4.175), e * 11.640, e)
    for s in (1, -1): laengs(mb, M["gw_gummi"], Polygon([(s * .452, 3.968), (s * .500, 3.985), (s * .505, 4.055), (s * .452, 4.070)]), -11.42, 11.42)
    for x in (10.2, 5.72, 1.35, -1.35, -5.72, -10.2): quader(mb, M["gw_schwarz"], (x - .12, x + .12), (-.30, .30), (4.2695, 4.2720))
    # Mittelbügel mit Fuß
    for s in (1, -1):
        P, N = _kontur(0, _l[-1], .034); Q, _ = _kontur(0, _l[-1], -.120); G = Polygon([(s * a, b) for a, b in np.vstack([P, Q[::-1]])]).buffer(0); laengs(mb, rot, G, -.052, .052); quader(mb, rot, (-.180, .180), (s * 1.18, s * 1.500), (1.085, 1.170)); quader(mb, rot, (-.075, .075), (s * 1.455, s * 1.505), (1.17, 1.52), r=.008)
        for e in (1, -1): P2, _ = _kontur(0, _l[-1], -.004); R, _ = _kontur(0, _l[-1], -.055); laengs(mb, M["gw_gummi"], Polygon([(s * a, b) for a, b in np.vstack([P2, R[::-1]])]).buffer(0), e * .052, e * .094)
    laengs(mb, rot, box(-.52, 3.85, .52, 3.975), -.05, .05)
    for e in (1, -1):
        quader(mb, rot, (e * 8.83, e * 9.53), (-1.155, 1.155), (.905, 1.140)); add_lathe(mb, rot, [(0.0, -.012), (.150, -.012), (.180, 0.0), (.180, .020)][::-1], 24, mat4(None, (e * 9.18, 0, .905))); [quader(mb, rot, (e * 9.18 - .17, e * 9.18 + .17), (s * .780, s * .920), (.897, .910)) for s in (1, -1)]
        for s in (1, -1): laengs(mb, rot, u_profil(s * .330, .905, 1.140, .085, .013, s), e * 9.53, e * (XK - .014))
    for x in np.arange(-8.0, 8.1, 1.6): quader(mb, rot, (x - .05, x + .05), (-1.155, 1.155), (.96, 1.140))
    S = _stirn(M, rot); mb.extend(S); mb.extend(S, np.diag([-1.0, -1, 1, 1]))
    EN.luftbehaelter(mb, M, (-1.30, .55, .660), (.10, .55, .660), .170); EN.luftbehaelter(mb, M, (-1.30, -.55, .680), (-.20, -.55, .680), .140); EN.steuerventil(mb, M, .90, -.40, .70); rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (9.9, -.26, .87), (6.8, -.26, .87), (.9, -.25, .80), (-6.8, .26, .87), (-9.9, .26, .87), (-XK + .02, .300, 1.052)], .0165, .10, 8)
    for e in (1, -1): EN.bremszylinder(mb, M, e * 6.9, 0, .78, .150, .30, -e)
    for s in (1, -1): handrad(mb, M["gw_gelb"], (-s * 1.200, s * 1.270, .700), (0, s, 0), .175); EN.umstellhebel(mb, M, rot, s * 1.350, s, 1.172, .720, "gw_rot", 30); EN.loeseruf(mb, M, s, s * .2, 1.25, .47)
    return mb


def doppelt_yz(p): return [(-a, b) for a, b in p[::-1]] + list(p)


def ladung(mb, M, karton, folie=None, hoehe=1.62):
    """Zwei Reihen Euro-Paletten in einer Wagenhälfte (x > 0)."""
    q = np.random.default_rng(7)
    for i in range(13):
        for y in (-.612, .612): LA.palette(mb, M, .780 + .825 * i, y, Z_BODEN, folie, karton, hoehe - (.0 if q.random() < .7 else .28))


def stoffe(M, wandfarbe=None):
    M["habb_silber"] = neu("GW Aluminium", srgb(190, 193, 195), rough=.30, metal=.55, coat=.2); M["habb_feld"] = neu("GW Wandfeld", srgb(*(wandfarbe or (164, 167, 168))), rough=.36, metal=.35 if wandfarbe is None else .0, coat=.2); M["habb_innen"] = neu("GW Innenwand", srgb(196, 198, 196), rough=.62); M["habb_boden"] = neu("GW Ladeboden", srgb(120, 92, 64), rough=.80); return M


PROFIL = [(-12.0, 1.430)] + [q for x in RIPPEN[::-1] for q in ((-x - .126, 1.430), (-x - .106, 1.456), (-x + .106, 1.456), (-x + .126, 1.430))] + [(0.0, 1.430)]          # Rippen der linken Wand für Zeichen, die darüber kleben


def schilder_links(T, mb, k, nr, logo, h_logo=.60):
    """Anschriften auf der aus Sicht des Betrachters linken Wand; gebaut für die Seite +y (Hälfte e = 1)."""
    s, y, r = 1, 1.430, 1.462; S = lambda n, x, z, b=None, h=None, yy=y: T.seite(mb, n, s, x, z, yy, b, h)
    S(k("raster"), -11.02, 2.740, .66); S(nr, -11.02, 2.330, .70); S(k("flaeche"), -11.02, 1.890, .28); S(k("raum"), -10.66, 1.900, .29); S(k("eigen"), -11.02, 1.680, .28); S(k("lade"), -10.70, 1.690, .33); S(k("lueb"), -10.72, 1.530, .33); S("zettel", -10.06, 1.660, .30); w = h_logo * T.M[logo][0] / T.M[logo][1]; T.welle(mb, logo, PROFIL, s, -8.560 if w < 1.2 else -9.20 + w / 2, 2.420, w); S(k("bremse"), -8.15, 1.900, .40); S(k("gewicht"), -8.15, 1.700, .32); S(k("rev"), -7.24, 1.700, .54); S(k("halter"), -6.32, 1.560, .52); S("ablauf", -4.425, 2.200, .30); S(k("berg"), -9.86, 1.300, .20, yy=r); S(k("bogen"), -9.50, 1.300, .22, yy=r); S(k("rampe"), -9.20, 1.300, .22, yy=r); S(k("dz"), -7.90, 1.290, .36, yy=r); S(k("aufsetz"), -6.60, 1.300, .13, yy=r)


def schilder_rechts(T, mb, k):
    """Rechte Wand (Seite +y, Hälfte e = -1)."""
    s, y = 1, 1.430; S = lambda n, x, z, b=None, h=None: T.seite(mb, n, s, x, z, y, b, h); S("ablauf", 6.870, 2.200, .30); S("blitz", 10.62, 2.740, .15); S("zettel", 10.44, 1.660, .30)
