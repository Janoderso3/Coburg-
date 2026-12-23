"""Unterseite des Talent 2: Kästen von unten geschlossen (Unterkante der Seitenwand quer durchgezogen), Drehgestellbuchten,
Querträger über den Jakobsdrehgestellen, Abdeckungen und Leitungen. Unterseiten sind angenommen, Außenkanten nach Zeichnung und Foto."""
import math
import numpy as np
from shapely.geometry import box

import flaechen442 as FL
import wagen442 as WA
import masse442 as MA
import bau
from bau import add_box, add_lathe, cylinder, tube, mat4, fillet_path

xe = MA.xe


def kontur(w):
    """Unterkante der Seitenwand als Linie [(x, z)] von vorn nach hinten."""
    q = list(WA.umriss(w).exterior.coords)[:-1]; q = [p for p in q if p[1] < 1.5]; return sorted(set(q), key=q.index)


def _bahn(mb, mat, P, breit, auf):
    """Flächen quer unter dem Wagen entlang der Punkte P [(x, z)]; auf: Punkt im Wageninneren (Normale zeigt davon weg)."""
    P = np.array(P, float)
    for a, b in zip(P[:-1], P[1:]):
        if np.linalg.norm(b - a) < 1e-4: continue
        ya, yb = breit(a[1]), breit(b[1]); V = np.array([(a[0], -ya, a[1]), (a[0], ya, a[1]), (b[0], yb, b[1]), (b[0], -yb, b[1])]); d = b - a; n = np.array([d[1], 0.0, -d[0]]); n = n if n[2] < -1e-6 or (abs(n[2]) <= 1e-6 and n[0] * (auf(a) - a[0]) < 0) else -n; mb.add(V, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1)))


def _abdeckung(mb, M, x0, x1, z, b, n):
    """Verschraubte Bodenbleche unter der Wanne."""
    L = (x1 - x0) / n
    for k in range(n):
        c = x0 + L * (k + 0.5); add_box(mb, M["trog"], (L - 0.03, 2 * b, 0.010), (c, 0, z - 0.005), r=0.0)
        for y in (-b + 0.05, b - 0.05):
            for d in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, 0.008), (0.012, 0.006), (0.014, 0.0)], 6, mat4(np.diag([1.0, -1.0, -1.0]), (c + d * (L / 2 - 0.08), y, z - 0.010)), smooth=False)


def baue_unterflur(mbs, w, M):
    mb = mbs["kasten"]; T, D, K = M["trog"], M["trog_dunkel"], M["kabel"]; breit = lambda z: float(FL.W(z)) - 0.034; f = w.f
    P = kontur(w); xm = (w.x0 + w.x1) / 2
    if w.end: xb = xe(MA.S_DG1); xk = xe(8.0); auf = lambda a: xk if a[0] < xe(5.0) and a[0] > xe(9.0) else xm - 1.0
    else: auf = lambda a: xm
    _bahn(mb, D, P, breit, auf)
    # Querträger auf den Luftfedern der Jakobsdrehgestelle
    enden = [w.x0] if w.end else [w.x0, w.x1]
    for x in enden:
        d = 1 if x == w.x0 else -1; xq = x + d * (0.400 - MA.L_FUGE / 2); add_box(mb, D, (0.44, 2.30, 0.080), (xq, 0, 0.790), r=0.012); add_box(mb, D, (0.30, 0.62, 0.10), (x + d * 0.10, 0, 0.785), r=0.012)
        for y in (-0.62, 0.62): tube(mb, K, fillet_path([(x + d * 1.45, y, 0.815), (x + d * 0.80, y, 0.815), (x + d * 0.55, y, 0.700), (x + d * 0.05, y, 0.700)], 0.08), 0.020, 6)
        for y, r in ((0.30, 0.016), (0.36, 0.016), (-0.36, 0.022)): tube(mb, K, np.array([(x + d * 1.60, y, 0.812), (x + d * 0.62, y, 0.812)]), r, 6)
    if w.end:
        k = MA.KASTEN_UF; b = breit(k[4]) - 0.10; _abdeckung(mb, M, f(k[3]) + 0.08, f(k[1]) - 0.08, k[4], b, 4); _abdeckung(mb, M, f(MA.L_EW - 2.35), f(k[3]) - 0.10, MA.Z_SCHUERZE, breit(MA.Z_SCHUERZE) - 0.10, 4)
        # Drehgestellbucht: Leitungen, Konsolen für Schlingerdämpfer und Luftfeder, Behälter vorn
        for y, r in ((-0.52, 0.020), (-0.44, 0.015), (0.40, 0.026), (0.48, 0.015)): tube(mb, K, np.array([(f(5.60), y, 0.890), (f(2.60), y, 0.876)]), r, 6)
        for s in (1, -1):
            add_box(mb, D, (0.62, 0.56, 0.035), (f(4.24), s * 1.02, 0.925), r=0.006); add_box(mb, M["drehgestell_grau"], (0.16, 0.075, 0.300), (f(5.470), s * 1.285, 0.835), r=0.010); add_box(mb, D, (0.34, 0.10, 0.16), (f(5.30), s * 1.20, 0.905), r=0.010)
            cylinder(mb, D, (f(2.590), s * 1.150, 0.270), (f(2.590), s * 1.150, 0.640), 0.078, 18); add_lathe(mb, D, [(0.0, 0.650), (0.060, 0.645), (0.078, 0.630)][::-1], 18, mat4(None, (f(2.590), s * 1.150, 0))); add_box(mb, D, (0.12, 0.10, 0.22), (f(2.590), s * 1.150, 0.740), r=0.01); tube(mb, M["schlauch_hell"], fillet_path([(f(2.50), s * 1.165, 0.70), (f(2.48), s * 1.170, 0.40), (f(2.53), s * 1.12, 0.26)], 0.04), 0.013, 6)
    else:
        a, b = MA.AUSSCHNITT_J; _abdeckung(mb, M, w.x0 - MA.L_FUGE / 2 + b + 0.10, w.x1 + MA.L_FUGE / 2 - b - 0.10, MA.Z_SCHUERZE, breit(MA.Z_SCHUERZE) - 0.10, 7)
