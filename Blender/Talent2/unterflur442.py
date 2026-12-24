"""Unterseite des Talent 2: Kästen von unten geschlossen (Unterkante der Seitenwand quer durchgezogen), Drehgestellbuchten,
Querträger über den Jakobsdrehgestellen, Abdeckungen und Leitungen. Unterseiten sind angenommen, Außenkanten nach Zeichnung und Foto."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen442 as FL
import wagen442 as WA
import masse442 as MA
import bau
from bau import add_box, add_lathe, cylinder, tube, mat4, fillet_path

xe = MA.xe


def kontur(w):
    """Unterkante der Seitenwand als Linie [(x, z)] von vorn nach hinten."""
    q = list(WA.umriss(w).exterior.coords)[:-1]; q = [p for p in q if p[1] < 1.5]; return sorted(set(q), key=q.index)


def _bahn(mb, mat, P, breit, auf, taschen=()):
    """Flächen quer unter dem Wagen entlang der Punkte P [(x, z)]; auf: Punkt im Wageninneren (Normale zeigt davon weg).
    taschen: (xmin, xmax, yi, ya) lassen zwischen yi und ya auf beiden Seiten Platz für den Drehgestellrahmen."""
    P = np.array(P, float); Q = [P[0]]
    for a, b in zip(P[:-1], P[1:]):          # an den Taschengrenzen teilen
        t = sorted((x - a[0]) / (b[0] - a[0]) for q in taschen for x in q[:2] if abs(b[0] - a[0]) > 1e-6 and 1e-4 < (x - a[0]) / (b[0] - a[0]) < 1 - 1e-4); Q += [a + (b - a) * k for k in t] + [b]
    for a, b in zip(Q[:-1], Q[1:]):
        if np.linalg.norm(b - a) < 1e-4: continue
        ya, yb = breit(a[1]), breit(b[1]); d = b - a; n = np.array([d[1], 0.0, -d[0]]); n = n if n[2] < -1e-6 or (abs(n[2]) <= 1e-6 and n[0] * (auf(a) - a[0]) < 0) else -n; xm = (a[0] + b[0]) / 2; t = [q for q in taschen if q[0] < xm < q[1]]
        for u0, u1, v0, v1 in [(-ya, ya, -yb, yb)] if not t else ([(-t[0][2], t[0][2]) * 2] if t[0][2] > 0 else []) + [(t[0][3], ya, t[0][3], yb), (-ya, -t[0][3], -yb, -t[0][3])]:
            V = np.array([(a[0], u0, a[1]), (a[0], u1, a[1]), (b[0], v1, b[1]), (b[0], v0, b[1])]); mb.add(V, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1)))


def _tasche(mb, mat, U, zu, yi, ya):
    """Tasche hinter der Schürze: Seitenflächen mit Umriss U (x, z) bei yi und ya (nach innen offen sichtbar), geschlossene Kanten zu [(a, b, n)]."""
    P, T = bau.triangulate_2d(Polygon(U).buffer(0)); P = np.asarray(P); T = [tuple(t) for t in T]
    for s in (1, -1):
        for y, n in ((yi, s), (ya, -s)):
            if y > 0: mb.add(np.column_stack([P[:, 0], np.full(len(P), s * y), P[:, 1]]), T, mat, flip_to=np.tile([0, float(n), 0], (len(P), 1)))
        for a, b, n in zu: mb.add(np.array([(a[0], s * yi, a[1]), (a[0], s * ya, a[1]), (b[0], s * ya, b[1]), (b[0], s * yi, b[1])]), [(0, 1, 2, 3)], mat, flip_to=np.tile([n[0], 0.0, n[1]], (4, 1)))


def _daempferlager(mb, M, x, s, y, z, zo):
    """Konsole am Wagenkasten mit zwei Laschen für das obere Auge des Schlingerdämpfers."""
    G = M["drehgestell"]; add_box(mb, G, (0.150, 0.024, zo - z + 0.075), (x, s * (y - 0.082), (zo + z - 0.075) / 2), r=0.004)
    for h in (0.052, -0.052): add_box(mb, G, (0.110, 0.130, 0.018), (x, s * (y - 0.020), z + h), r=0.006)
    for d in (-0.055, 0.055): add_box(mb, G, (0.014, 0.090, zo - z - 0.060), (x + d, s * (y - 0.050), (zo + z + 0.060) / 2), r=0.002)


def _abdeckung(mb, M, x0, x1, z, b, n):
    """Verschraubte Bodenbleche unter der Wanne."""
    L = (x1 - x0) / n
    for k in range(n):
        c = x0 + L * (k + 0.5); add_box(mb, M["trog"], (L - 0.03, 2 * b, 0.010), (c, 0, z - 0.005), r=0.0)
        for y in (-b + 0.05, b - 0.05):
            for d in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, 0.008), (0.012, 0.006), (0.014, 0.0)], 6, mat4(np.diag([1.0, -1.0, -1.0]), (c + d * (L / 2 - 0.08), y, z - 0.010)), smooth=False)


def baue_unterflur(mbs, w, M):
    mb = mbs["kasten"]; T, D, K = M["trog"], M["trog_dunkel"], M["kabel"]; breit = lambda z: float(FL.W(z)) - 0.034; f = w.f
    P = kontur(w); xm = (w.x0 + w.x1) / 2; yi, ya = 0.860, 1.284; a, b = MA.AUSSCHNITT_J; zr, zu = MA.ROT_N, MA.Z_SCHUERZE; taschen = []
    if w.end: xb = xe(MA.S_DG1); xk = xe(8.0); auf = lambda a: xk if a[0] < xe(5.0) and a[0] > xe(9.0) else xm - 1.0
    else: auf = lambda a: xm
    # Taschen hinter der Schürze für die Enden der Drehgestellrahmen
    for x, d in [(w.x0 - MA.L_FUGE / 2, 1)] if w.end else [(w.x0 - MA.L_FUGE / 2, 1), (w.x1 + MA.L_FUGE / 2, -1)]:
        U = [(x + d * a, zr), (x + d * b, zr), (x + d * b, zu), (x + d * (b - 0.07), zu + 0.03), (x + d * (a + 0.10), zr - 0.06)]; _tasche(mb, D, U, [(U[0], U[1], (0, -1)), (U[1], U[2], (-d, 0))], yi, ya); taschen.append((min(U[0][0], U[1][0]), max(U[0][0], U[1][0]), yi, ya))
    if w.end:
        k = MA.KASTEN_UF; zo = MA.Z_KASTEN_O; sv, sh = 2.860, 6.300; U = [(f(k[0]), zo), (f(sh), zo), (f(sh), zu), (f(k[1]), zu)]; _tasche(mb, D, U, [(U[0], U[1], (0, -1)), (U[1], U[2], (1, 0))], 0.800, ya); taschen.append((f(sh), f(k[0]), 0.800, ya))
        q = [p for p in P if f(5.45) - 1e-6 <= p[0] <= f(sv)]; V = [(f(sv), zo), (f(5.45), zo)] + [(p[0], p[1]) for p in sorted(q)] + [(f(sv), 0.897)]; _tasche(mb, D, V, [(V[0], V[1], (0, -1)), (V[0], V[-1], (-1, 0))], 0.0, ya); taschen.append((f(5.45), f(sv), 0.0, ya))          # Bucht über dem Triebdrehgestell
    _bahn(mb, D, P, breit, auf, taschen)
    if w.end:          # dunkle Innenseite des GFK-Kopfs unten, sonst scheint er durch die Drehgestellbucht rot
        U = [(xe(a), b) for a, b in MA.UNTEN_KOPF if 1.2 <= a <= 2.80] + [(xe(2.86), 0.8975), (xe(2.86), 1.020), (xe(1.2), 1.020)]
        for s in (1, -1): FL.flaeche(mb, FL.KopfSeite(s), Polygon(U).buffer(0), D, 0.22, 0.22, off=-0.022, innen=True)
    # Querträger auf den Luftfedern der Jakobsdrehgestelle, Lager der Wankstützen und Dämpfer
    enden = [w.x0] if w.end else [w.x0, w.x1]; G = M["drehgestell"]
    for x in enden:
        d = 1 if x == w.x0 else -1; xj = x - d * MA.L_FUGE / 2; add_box(mb, D, (0.44, 2.30, 0.048), (xj + d * 0.400, 0, 0.820), r=0.012); add_box(mb, D, (0.30, 0.62, 0.10), (x + d * 0.10, 0, 0.785), r=0.012)
        for y in (-0.50, 0.50): tube(mb, K, fillet_path([(x + d * 1.45, y, 0.815), (x + d * 0.80, y, 0.815), (x + d * 0.55, y, 0.700), (x + d * 0.05, y, 0.700)], 0.08), 0.020, 6)
        for y, r in ((0.30, 0.016), (0.36, 0.016), (-0.36, 0.022)): tube(mb, K, np.array([(x + d * 1.45, y, 0.812), (x + d * 0.62, y, 0.812)]), r, 6)
        for s in (1, -1):
            add_box(mb, G, (0.190, 0.175, 0.022), (xj + d * 0.235, s * 1.212, 0.888), r=0.004); add_box(mb, G, (0.050, 0.110, 0.090), (xj + d * 0.579, s * 1.204, 0.812), r=0.006)
            if d == 1 and not w.gedreht: _daempferlager(mb, M, xj + 1.103, s, 1.378, 0.638, zr)          # Schlingerdämpfer greifen am Wagen in +x an (Zeichnung 100101520)
    if w.end:
        k = MA.KASTEN_UF; b = 1.150; x0, x1 = f(k[3]) + 0.060, f(sh) - 0.020; add_box(mb, D, (f(k[1]) - 0.060 - x1 + 0.02, 1.56, MA.Z_SCHUERZE + 0.050 - k[4]), ((f(k[1]) - 0.060 + x1 - 0.02) / 2, 0, (MA.Z_SCHUERZE + 0.050 + k[4]) / 2), r=0.020); add_box(mb, D, (x1 - x0, 2 * b, MA.Z_SCHUERZE + 0.050 - k[4]), ((x0 + x1) / 2, 0, (MA.Z_SCHUERZE + 0.050 + k[4]) / 2), r=0.030, seg=2)          # dunkler Gerätekasten unter der Schürze
        for x in np.linspace(x0, x1, 6)[1:-1]: add_box(mb, D, (0.040, 2 * b + 0.012, 0.100), (x, 0, k[4] + 0.060), r=0.004)
        _abdeckung(mb, M, x0 + 0.02, x1 - 0.02, k[4], b - 0.06, 4); _abdeckung(mb, M, f(MA.L_EW - 2.35), f(k[3]) - 0.10, MA.Z_SCHUERZE, breit(MA.Z_SCHUERZE) - 0.10, 4)
        # Drehgestellbucht: Leitungen, Konsolen für Schlingerdämpfer und Luftfeder, Behälter vorn
        for y, r in ((-0.52, 0.020), (-0.44, 0.015), (0.40, 0.026), (0.48, 0.015)): tube(mb, K, np.array([(f(6.20), y, zo - 0.022), (f(2.88), y, zo - 0.022)]), r, 6)
        for s in (1, -1):
            add_box(mb, G, (0.70, 0.70, 0.040), (f(4.24), s * 0.750, 0.966), r=0.006); add_box(mb, G, (0.130, 0.185, 0.110), (f(4.24 - 0.357), s * 1.230, 0.932), r=0.008); add_box(mb, G, (0.050, 0.110, 0.200), (f(4.24 + 0.397), s * 1.236, 0.900), r=0.006); _daempferlager(mb, M, f(4.24 + 1.1425), s, 1.393, 0.650, zo)
    else:
        a, b = MA.AUSSCHNITT_J; _abdeckung(mb, M, w.x0 - MA.L_FUGE / 2 + b + 0.10, w.x1 + MA.L_FUGE / 2 - b - 0.10, MA.Z_SCHUERZE, breit(MA.Z_SCHUERZE) - 0.10, 7)
