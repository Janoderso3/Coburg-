"""Dach der BR 193: Führerraumdach mit abgesenktem Mittelfeld, drei Dachteile des Maschinenraums mit Schräge, Lüftungsgitter und
Schraubleiste, Einholm-Stromabnehmer (AC: zwei, MS: vier) und Hochspannungsausrüstung. Lagen aus dem Seitenbild und den Fotos
193 802 von schräg oben und 193 300 (zurückgerechnete Kamera)."""
import math
import bpy
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flaechen193 as FL
import bau
import masse193 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, rrect_c, tube
from dachhc import isolator
from flaechen193 import BD, laibung, netz
from kopf193 import W_O, W_U, _kantenstreifen
from kopfhc import schraube
from raumhc import ebene_x, ebene_z, quader
from wagen import region

KEIN = np.array([])
XV, XH_O, XH_U = MA.X_KOPF - 0.005, 5.985, 5.930       # Führerraumdach: vorn, hinten oben, hinten unten
ZF, ZT = 3.345, 3.262                                  # Fuß der Dachschräge, Schraubleiste
YF = 1.432


# ================================================================== Führerraumdach
def _wolbung(y): y = np.asarray(y, float); return BD.surface(BD.s_aus_x(np.full(y.shape, MA.X_KOPF), y), y)[..., 2]


def baue_fst_dach(mb, M, offen=False):
    """Dach über dem Führerstand (Ende +x): vorn gewölbt, dahinter flaches Feld zwischen erhöhten Rändern, seitlich die Fase.

    offen: ohne Unterseite, weil der Führerstand seine eigene Decke hat."""
    yo = lambda x: np.interp(x, [XH_O, XV], [MA.Y_FST_DACH, float(FL.y_rand(0.0))]); L = M["dach_oben"]; R = np.array([0.0, 0.30, 0.60, 0.800, 0.862, 0.930, 1.020, None], object); zr = np.array([3.762, 3.762, 3.760, 3.757, 3.800, 3.811, 3.802, 3.786])
    ys = lambda x: np.array([*R[:-1].astype(float), float(yo(x)) - W_O]); xs = np.array([XV, 7.66, 7.60, 7.53, XH_O]); z = [_wolbung(ys(XV)), _wolbung(ys(7.66)) - 0.002, _wolbung(ys(7.60)) - 0.008, zr, zr]; z[2][5:] = np.minimum(z[2][5:], z[1][5:]); P = np.array([np.column_stack([np.full(8, x), ys(x), h]) for x, h in zip(xs, z)])
    for sg in (1, -1):
        k = np.array([1, sg, 1.0]); netz(mb, P[:3] * k, L, (0, 0, 1.0)); netz(mb, P[3:, :4] * k, L, (0, 0, 1.0)); netz(mb, P[3:, 3:] * k, L, (0, 0, 1.0)); netz(mb, P[2:4, :5] * k, L, (-0.3, 0, 1.0)); netz(mb, P[2:4, 4:] * k, L, (0, 0, 1.0))
        # Fase mit gerundeten Kanten, passend zum Bug
        xo = np.array([XV, 7.66, 7.60, 7.53, 7.00, 6.50, XH_O]); n = len(xo); t = (XV - xo) / (XV - XH_O); xu = XV + (XH_U - XV) * t; zo = np.interp(xo, xs[::-1], [h[-1] for h in z][::-1]) - 0.006; zo[0] = _wolbung(np.array([float(FL.y_rand(0.0))]))[0]; O = np.column_stack([xo, yo(xo), zo]); U = np.column_stack([xu, FL.wand_y(xu), np.full(n, 3.302)]); d = U - O; d /= np.linalg.norm(d, axis=1, keepdims=True); A, B = O + d * W_O, U - d * W_U; q = np.linspace(0, 1, 5)[None, :, None]; G = A[:, None] * (1 - q) + B[:, None] * q; N = np.cross(np.array([1.0, 0, 0]), d); N *= np.where(N[:, 1:2] < 0, -1, 1); N /= np.linalg.norm(N, axis=1, keepdims=True); G = G + N[:, None] * 0.004 * 4 * q * (1 - q)
        netz(mb, G * k, M["fase"], N[:, None] * k); a = O - [0, W_O, 0]; a[:, 2] = np.interp(xo, xs[::-1], [h[-1] for h in z][::-1]); b = U - [0, 0, W_U]; _kantenstreifen(mb, M["fase"], a * k, A * k, O * k, np.tile([0, 0.06, 1.0], (n, 1)) * k, N * k); _kantenstreifen(mb, M["fase"], B * k, b * k, U * k, N * k, np.tile([0.05, 1.0, 0], (n, 1)) * k)
        w = np.column_stack([xu, FL.wand_y(xu) - 0.0, np.full(n, 3.255)]); netz(mb, np.stack([b, w], 1) * k - [0, sg * 0.003, 0], M["fuge"], (0, sg * 1.0, 0))
        # Regenleiste über der Tür
        r = np.array([(x, sg * (float(FL.wand_y(x)) + 0.006), 3.291) for x in (6.180, 6.300, 7.150, 7.270)]); tube(mb, M["regenleiste"], r, 0.0085, 6)
    # Stirn nach hinten zum abgesenkten Maschinenraumdach, Dichtprofil
    h = np.column_stack([ys(XH_O), zr]); g = Polygon([*[(-a, b) for a, b in h[::-1]], *map(tuple, h), (MA.Y_FST_DACH, 3.78), (1.405, 3.302), (1.405, 3.25), (-1.405, 3.25), (-1.405, 3.302), (-MA.Y_FST_DACH, 3.78)]).buffer(0); p, f = bau.triangulate_2d(g); p = np.asarray(p); x = np.interp(p[:, 1], [3.302, 3.78], [XH_U, XH_O]); mb.add(np.column_stack([x, p]), [tuple(t) for t in f], M["fase"], flip_to=np.tile([-1.0, 0, 0], (len(p), 1))); quader(mb, M["gummi"], (XH_O - 0.030, XH_O - 0.002), (-0.86, 0.86), (3.672, 3.768), r=0.006)
    ebene_z(mb, M["lack_innen"], box(XH_U, -1.36, 6.000 if offen else XV, 1.36), 3.245, -1)
    # Antennen: weißer Stab, flache Haube
    T = mat4(None, (7.640, 0.690, float(np.interp(0.69, ys(7.6), z[2])) - 0.004)); add_box(mb, M["antenne_weiss"], (0.090, 0.090, 0.010), (7.640, 0.690, T[2, 3] + 0.005), r=0.003); add_lathe(mb, M["antenne_weiss"], [(0.0, 0.160), (0.020, 0.156), (0.029, 0.140), (0.034, 0.030), (0.038, 0.008)], 20, T)
    _haube(mb, M["antenne_dunkel"], (6.755, -0.150, 3.759), 1, 0.240, 0.040, 0.070)
    for s in (1, -1):
        for x in (6.30, 7.25): add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.012), (0.045, 0.010), (0.055, 0.0)], 20, mat4(None, (x, s * 0.60, 3.761)))


def _haube(mb, mat, p, e, l, b, h):
    """Flache Antennenhaube (Haifischflosse): vorn auslaufend, hinten steil; e = Richtung der Spitze in x."""
    t = np.array([0.0, 0.10, 0.25, 0.45, 0.65, 0.82, 0.94, 1.0]); w = np.array([0.02, 0.45, 0.72, 0.92, 1.0, 0.95, 0.72, 0.35]) * b; z = np.array([0.02, 0.10, 0.24, 0.50, 0.80, 1.0, 0.96, 0.55]) * h; c = np.linspace(0, math.pi, 13); P = np.array([[(e * l * (0.5 - q), a * math.copysign(abs(math.cos(v)) ** 0.8, math.cos(v)), k * math.sin(v)) for v in c] for q, a, k in zip(t, w, z)]) + np.asarray(p, float); netz(mb, P, mat, (0, 0, 1.0)); r = P[-1]; mb.add(r, [tuple(range(len(r)))], mat, flip_to=np.tile([-e * 1.0, 0, 0], (len(r), 1)))


# ================================================================== Maschinenraumdach
GITTER = dict(MS=[(-1, 3.320, 4.520, -1), (-1, 4.620, 5.830, 1)], AC=[(1, 3.420, 4.580, 1), (1, 4.640, 5.830, 1), (1, 3.420, 4.580, -1), (1, 4.640, 5.830, -1)])          # (Seite, x0, x1, Ende)


def baue_dachteile(mb, M, art):
    """Drei Dachteile; Lüftungsgitter liegen nach halber Drehung auf der Gegenseite."""
    G, D = M["maschinendach"], M["dachboden"]; teile = [(-XH_U + 0.012, -MA.X_DACH_M - 0.004, MA.Z_DACH_A), (-MA.X_DACH_M + 0.004, MA.X_DACH_M - 0.004, MA.Z_DACH_M), (MA.X_DACH_M + 0.004, XH_U - 0.012, MA.Z_DACH_A)]
    gi = [(s * v, *sorted((e * x0, e * x1))) for s, x0, x1, e in GITTER[art] for v in (1, -1) for e in [e * v]]
    xe = lambda z: float(np.interp(z, [3.302, 3.78], [XH_U, XH_O])) - 0.012          # Ende schräg wie die Rückkante des Führerraumdachs
    for x0, x1, zd in teile:
        o0, u0 = (-xe(zd), -xe(ZF)) if x0 < -3 else (x0, x0); o1, u1 = (xe(zd), xe(ZF)) if x1 > 3 else (x1, x1); ebene_z(mb, D, box(o0, -MA.Y_DACH + 0.020, o1, MA.Y_DACH - 0.020), zd, 1)
        for x, d in ((x0, -1), (x1, 1)):
            if abs(x) < 2: ebene_x(mb, G, Polygon([(-MA.Y_DACH, zd), (MA.Y_DACH, zd), (YF, ZF), (YF, ZF - 0.08), (-YF, ZF - 0.08), (-YF, ZF)]), x, d)
        for s in (1, -1):
            a, b = np.array([0, s * MA.Y_DACH, zd]), np.array([0, s * YF, ZF]); L = np.linalg.norm(b - a); e = (b - a) / L; n = np.cross([1.0, 0, 0], e); n = n * (1 if n[2] > 0 else -1); E = FL.Ebene(a, (1.0, 0, 0), e, n); q = 0.018 / L; f = Polygon([(o0 + (u0 - o0) * q, 0.018), (o1 + (u1 - o1) * q, 0.018), (u1, L), (u0, L)]); loch = [box(p, 0.075, r, L - 0.075) for t, p, r in gi if t == s and p > x0 - 0.01 and r < x1 + 0.01]; region(mb, E, f.difference(unary_union(loch)) if loch else f, G, KEIN, KEIN)
            k = np.array([[(x, s * (MA.Y_DACH - 0.020), zd), (x, s * (MA.Y_DACH - 0.004), zd - 0.003), (x2, *(a + e * 0.018)[1:])] for x, x2 in ((o0, o0 + (u0 - o0) * q), (o1, o1 + (u1 - o1) * q))]); netz(mb, k, G, (0, s * 0.5, 1.0)); u = np.array([[(x, *b[1:]), (x, *(b + [0, -s * 0.010, -0.012])[1:]), (x, *(b + [0, -s * 0.030, -0.012])[1:])] for x in (u0, u1)]); netz(mb, u, G, (0, s * 1.0, -0.5))
            for g in loch: _gitter(mb, M, E, g)
    for s in (1, -1): _leiste(mb, M, s)


def _gitter(mb, M, E, g):
    """Lüftungsgitter in der Dachschräge: Rahmen, senkrechte Lamellen, verstärkte Randprofile."""
    x0, v0, x1, v1 = g.bounds; region(mb, E, g, M["gitter_dach"], KEIN, KEIN, off=-0.040); laibung(mb, E, g, 0.040, M["gitter_dach"], step=1.0); F = M["maschinendach"]; B = np.column_stack([E.a, np.cross(E.n, E.a), E.n]); at = lambda x, v, o: E.place(np.array([x]), np.array([v]), o)[0]
    n = int((x1 - x0) / 0.0165); xs = np.linspace(x0 + 0.012, x1 - 0.012, n)
    P = np.concatenate([E.place(np.array([x - 0.003, x + 0.003, x + 0.003, x - 0.003]), np.array([v0, v0, v1, v1]), 0.001) for x in xs]); mb.add(P, [tuple(4 * i + j for j in range(4)) for i in range(n)], M["lamelle_dach"], flip_to=np.tile(E.n, (len(P), 1)))
    for v in np.linspace(v0, v1, 5)[1:-1]: add_box(mb, M["lamelle_dach"], (x1 - x0, 0.004, 0.004), at((x0 + x1) / 2, v, 0.003), r=0.0, rot=B)
    for v in (v0 - 0.024, v1 + 0.024): add_box(mb, F, (x1 - x0 + 0.05, 0.048, 0.016), at((x0 + x1) / 2, v, 0.008), r=0.003, rot=B); [schraube(mb, M["schraube"], at(x, v, 0.016), E.n, 0.0075, 0.003) for x in np.linspace(x0 + 0.05, x1 - 0.05, 6)]
    for x in (x0 - 0.022, x1 + 0.022): add_box(mb, F, (0.044, v1 - v0 + 0.120, 0.046), at(x, (v0 + v1) / 2, 0.022), r=0.008, rot=B)


def _leiste(mb, M, s):
    """Schraubleiste unter der Dachschräge: dunkle Taschen zwischen Rippen, je Tasche eine Schraube."""
    m, dk = M["leiste"], M["lack_innen"]; x1 = XH_U - 0.014; y0, yi = s * 1.476, s * 1.392; netz(mb, np.array([[(x, y0, ZT - 0.004), (x, y0, ZT + 0.006), (x, yi, ZT + 0.008), (x, yi, ZF)] for x in (-x1, x1)]), m, (0, s * 0.7, 0.7)); n = 24; t = 2 * x1 / n
    for i in range(n):
        x = -x1 + t * (i + 0.5); q = Polygon([(x - t / 2 + 0.016, ZT + 0.004), (x + t / 2 - 0.016, ZT + 0.004), (x + t / 2 - 0.044, ZF - 0.012), (x - t / 2 + 0.044, ZF - 0.012)])
        for z0, z1, w0, w1 in ((ZT + 0.004, ZF - 0.010, 0.016, 0.044),):          # Rippe zwischen zwei Taschen
            xr = x + t / 2
            if i < n - 1: P = np.array([[(xr - w0, s * 1.452, z0), (xr - w1, s * 1.424, z1)], [(xr + w0, s * 1.452, z0), (xr + w1, s * 1.424, z1)]]); netz(mb, P, m, (0, s * 1.0, 0.4)); [netz(mb, np.array([[P[j, 0], P[j, 1]], [(P[j, 0][0], yi, z0), (P[j, 1][0], yi, z1)]]), m, (1.0 if j else -1.0, 0, 0)) for j in (0, 1)]
        p = np.array([x - t / 2 + 0.070, s * 1.434, ZT + 0.007]); add_lathe(mb, M["unterlage"], [(0.0, 0.004), (0.026, 0.004), (0.026, 0.0)], 14, mat4(None, p)); add_lathe(mb, M["schraube"], [(0.0, 0.040), (0.008, 0.038), (0.009, 0.020), (0.016, 0.019), (0.016, 0.004)], 6, mat4(None, p), smooth=False)


# ================================================================== Dachausrüstung
def stuetzer(mb, M, x, y, z0, h, mat="isolator", r=0.034, n=6, kopf=True):
    """Stützisolator auf runder Fußplatte."""
    add_lathe(mb, M["schraube"], [(r * 1.7, 0.022), (r * 2.3, 0.016), (r * 2.4, 0.0)], 20, mat4(None, (x, y, z0))); isolator(mb, M, x, y, z0 + 0.020, z0 + h - 0.024, r, n, mat); add_lathe(mb, M["schraube"], [(0.0, 0.026), (r * 0.8, 0.024), (r * 0.9, 0.0)], 14, mat4(None, (x, y, z0 + h - 0.026)))


def horn(mb, M, x, y, z, d, r, L):
    """Makrofontrichter; d = Blickrichtung in x."""
    T = mat4(frame_from_axis((d * 1.0, 0, 0)), (x, y, z)); add_lathe(mb, M["horn"], [(0.014, -L), (0.018, -L * 0.6), (r * 0.42, -L * 0.25), (r * 0.72, -0.030), (r, 0.0), (r + 0.004, -0.002), (r * 0.76, -0.036), (r * 0.46, -L * 0.25 - 0.004), (0.024, -L * 0.6), (0.020, -L)], 22, T); add_lathe(mb, M["messing"], [(0.0, -L - 0.050), (0.028, -L - 0.048), (0.030, -L - 0.006), (0.020, -L)], 16, T); cylinder(mb, M["rahmen"], (x - d * L * 0.8, y, z - 0.02), (x - d * L * 0.8, y, z - 0.200), 0.012, 8)


def _platte(mb, M, x0, x1, y0, y1, z, mat="dach_hell"):
    add_box(mb, M[mat], (x1 - x0, y1 - y0, 0.014), ((x0 + x1) / 2, (y0 + y1) / 2, z + 0.007), r=0.004)
    for x in np.linspace(x0 + 0.03, x1 - 0.03, 5):
        for y in (y0 + 0.025, y1 - 0.025): add_lathe(mb, M["schraube"], [(0.0, 0.005), (0.007, 0.004), (0.008, 0.0)], 6, mat4(None, (x, y, z + 0.014)), smooth=False)


def _lochfeld(mb, M, x0, x1, y0, y1, z):
    """Helles Lochblech über dem Luftauslass, Rand mit Nieten."""
    ebene_z(mb, M["lochblech_hell"], box(x0, y0, x1, y1), z + 0.0045, 1, uv=0.05); f = box(x0 - 0.03, y0 - 0.03, x1 + 0.03, y1 + 0.03).difference(box(x0, y0, x1, y1)); extrude_2d(mb, M["dach_hell"], f, 0.007, plane_map((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    for x in np.linspace(x0, x1, 12):
        for y in (y0 - 0.015, y1 + 0.015): add_lathe(mb, M["schraube"], [(0.0, 0.004), (0.006, 0.003), (0.007, 0.0)], 6, mat4(None, (x, y, z + 0.007)), smooth=False)


def _oese(mb, M, x, y, z):
    """Schwarze Anschlagplatte mit vier Bohrungen, steht längs."""
    extrude_2d(mb, M["rahmen"], rrect(-0.050, 0.0, 0.050, 0.180, 0.012, 3), 0.012, plane_map((x, y, z), (1, 0, 0), (0, 0, 1), (0, 1, 0))); add_box(mb, M["rahmen"], (0.12, 0.070, 0.010), (x, y + 0.006, z + 0.005), r=0.002); [cylinder(mb, M["schraube"], (x + a, y - 0.004, z + b), (x + a, y + 0.016, z + b), 0.008, 6) for a in (-0.026, 0.026) for b in (0.075, 0.135)]


def _erdung(mb, M, x, y, z, a=0.0): add_box(mb, M["kupfer"], (0.105, 0.034, 0.006), (x, y, z + 0.003), r=0.002, rot=rot_z(a)); [add_lathe(mb, M["schraube"], [(0.0, 0.006), (0.007, 0.005), (0.008, 0.0)], 6, mat4(None, (x + d * 0.034 * math.cos(a), y + d * 0.034 * math.sin(a), z + 0.006)), smooth=False) for d in (-1, 1)]


def _allgemein(mb, M):
    za, zm = MA.Z_DACH_A, MA.Z_DACH_M
    for e in (1, -1):
        for y in (1.125, -1.125): [_erdung(mb, M, e * x, y, za) for x in (2.60, 3.02, 3.44, 3.86, 4.28, 4.70)]
        _erdung(mb, M, e * 5.750, e * 0.460, za, 0.9); _erdung(mb, M, e * 1.05, e * -1.05, zm); _erdung(mb, M, e * 0.20, e * 1.02, zm)
        for x, y, z in ((5.430, 1.085, za), (5.360, -1.085, za), (1.600, -1.010, zm)): _oese(mb, M, e * x, e * y - 0.006, z)
        add_lathe(mb, M["dach_hell"], [(0.0, 0.030), (0.072, 0.028), (0.080, 0.020), (0.082, 0.0)], 24, mat4(None, (e * 5.790, e * -0.430, za))); _haube(mb, M["antenne_dunkel"], (e * 1.690, e * -0.970, zm - 0.001), e, 0.200, 0.034, 0.062)
        for y in (0.90, -0.90): tube(mb, M["schraube"], fillet_path(np.array([(e * 2.55, y, za), (e * 2.55, y, za + 0.045), (e * 2.70, y, za + 0.045), (e * 2.70, y, za)]), 0.015, 3), 0.007, 6)


def _ausruestung_ac(mb, M):
    """AC-Dach: eine kupferne Dachleitung, Hauptschalter, Trennstelle, Makrofone, helle Wartungsdeckel."""
    za, zm = MA.Z_DACH_A, MA.Z_DACH_M; yl = 0.600; K = M["kupfer"]; h = 0.300
    for e in (1, -1): stuetzer(mb, M, e * 4.170, yl - 0.01, za, h); stuetzer(mb, M, e * 2.060, yl + 0.04, za, h + 0.03); stuetzer(mb, M, e * 1.650, yl + 0.04, zm, h - 0.02)
    stuetzer(mb, M, 0.680, yl + 0.05, zm, h); stuetzer(mb, M, -0.810, yl + 0.04, zm, h); stuetzer(mb, M, -1.850, 0.330, zm, h); stuetzer(mb, M, -1.670, 0.070, zm, h)
    L = np.array([(4.980, yl - 0.02, za + h + 0.02), (4.170, yl - 0.01, za + h + 0.018), (2.060, yl + 0.04, za + h + 0.05), (1.650, yl + 0.04, zm + h), (0.680, yl + 0.05, zm + h + 0.018)]); tube(mb, K, L, 0.0125, 10); R = np.array([(-0.810, yl + 0.04, zm + h + 0.018), (-1.650, yl + 0.04, zm + h), (-2.060, yl + 0.04, za + h + 0.05), (-4.170, yl - 0.01, za + h + 0.018), (-4.980, yl - 0.02, za + h + 0.02)]); tube(mb, K, R, 0.0125, 10)
    # Hauptschalter mit blauem Isolator, Bügel, Wandlergehäuse
    _platte(mb, M, 0.760, 1.560, -0.290, 0.260, zm); _platte(mb, M, -0.640, 0.180, -0.270, 0.230, zm); add_box(mb, M["dach_hell"], (0.200, 0.160, 0.085), (0.900, 0.060, zm + 0.055), r=0.012); isolator(mb, M, 0.900, 0.060, zm + 0.095, zm + 0.420, 0.052, 6, "isolator_blau"); add_box(mb, M["schraube"], (0.260, 0.120, 0.050), (0.900, 0.060, zm + 0.440), r=0.010); add_lathe(mb, M["schraube"], [(0.0, 0.05), (0.045, 0.045), (0.050, 0.0)], 18, mat4(None, (0.980, 0.060, zm + 0.462)))
    tube(mb, K, FL_glatt([(0.680, yl + 0.05, zm + h + 0.018), (0.760, 0.480, zm + 0.420), (0.880, 0.220, zm + 0.470), (0.920, 0.100, zm + 0.465)]), 0.011, 8); tube(mb, K, FL_glatt([(0.800, 0.040, zm + 0.445), (0.500, 0.180, zm + 0.480), (0.000, 0.420, zm + 0.440), (-0.500, 0.580, zm + 0.360), (-0.810, yl + 0.04, zm + h + 0.018)]), 0.011, 8)
    for x, y, mat in ((0.520, 0.330, "isolator"), (0.250, 0.480, "isolator_gruen")): stuetzer(mb, M, x, y, zm, 0.330, mat, r=0.030)
    tube(mb, K, np.array([(0.520, 0.330, zm + 0.335), (0.250, 0.480, zm + 0.335)]), 0.008, 8); cylinder(mb, M["rahmen"], (0.120, 0.140, zm + 0.075), (-0.520, 0.140, zm + 0.075), 0.055, 18); add_box(mb, M["schraube"], (0.05, 0.14, 0.10), (0.140, 0.140, zm + 0.060), r=0.008); add_box(mb, M["schraube"], (0.05, 0.14, 0.10), (-0.540, 0.140, zm + 0.060), r=0.008)
    for x, y, d, r, l in ((1.120, -0.470, 1, 0.105, 0.300), (1.080, -0.700, 1, 0.080, 0.240), (-0.120, -0.760, -1, 0.080, 0.240), (-0.300, -0.520, -1, 0.105, 0.300)): horn(mb, M, x, y, zm + 0.175, d, r, l)
    for x0, x1, y0, y1 in ((2.260, 3.420, -0.920, -0.380), (-3.240, -2.260, 0.390, 1.050)): _lochfeld(mb, M, x0, x1, y0, y1, za)


def FL_glatt(p):
    from kupplung193 import glatt3
    return glatt3(p, 5)


def _schiene(mb, M, a, b, y, h=0.095, d=0.012):
    """Flache Kupferschiene hochkant von a nach b (x, z)."""
    a, b = np.asarray(a, float), np.asarray(b, float); g = Polygon([(a[0], a[1] - h / 2), (b[0], b[1] - h / 2), (b[0], b[1] + h / 2), (a[0], a[1] + h / 2)]).buffer(0); extrude_2d(mb, M["kupfer"], g, d, plane_map((0, y - d / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for p in (a, b): add_box(mb, M["schraube"], (0.070, 0.045, 0.110), (p[0], y, p[1]), r=0.006); cylinder(mb, M["schraube"], (p[0], y - 0.035, p[1] + 0.025), (p[0], y + 0.035, p[1] + 0.025), 0.009, 6)


def _ausruestung_ms(mb, M):
    """MS-Dach: Kupferschienen auf Stützern, Trennschalter, Ableiter in Grün und Blau, Hauptschalter, Makrofone (nach Foto 193 300)."""
    za, zm = MA.Z_DACH_A, MA.Z_DACH_M; y = -0.560; h = 0.340
    for x in (-2.560, -1.000, -0.700): stuetzer(mb, M, x, y, za if abs(x) > 1.9 else zm, h - (0 if abs(x) > 1.9 else 0.06), r=0.036)
    for x in (0.860, 1.740, 3.320): stuetzer(mb, M, x, y, za if abs(x) > 1.9 else zm, h - (0 if abs(x) > 1.9 else 0.06) + 0.04, r=0.036)
    _schiene(mb, M, (-2.520, za + h + 0.03), (-1.020, za + h + 0.055), y); _schiene(mb, M, (0.890, zm + h + 0.02), (1.700, zm + h + 0.01), y); _schiene(mb, M, (1.780, zm + h + 0.01), (3.290, za + h + 0.075), y); _schiene(mb, M, (3.340, za + h + 0.075), (4.080, za + h - 0.020), y)
    _schiene(mb, M, (-2.600, za + h + 0.030), (-4.100, za + h - 0.020), y)
    # Erdungstrenner auf Säule, Hauptschalter, Verbindungen
    add_box(mb, M["rahmen"], (0.070, 0.090, 0.180), (-1.460, y + 0.02, zm + 0.090), r=0.006); add_box(mb, M["dach_hell"], (0.120, 0.150, 0.095), (-1.460, y + 0.02, zm + 0.225), r=0.012); tube(mb, M["kupfer"], FL_glatt([(-1.520, y - 0.02, zm + 0.20), (-1.560, y - 0.04, zm + 0.10), (-1.500, y - 0.05, zm + 0.01)]), 0.012, 8)
    add_box(mb, M["rahmen"], (1.500, 0.550, 0.018), (0.050, 0.120, zm + 0.009), r=0.004); add_box(mb, M["dach_hell"], (0.340, 0.240, 0.090), (-0.300, 0.050, zm + 0.060), r=0.012); cylinder(mb, M["isolator"], (-0.460, 0.050, zm + 0.300), (0.260, 0.050, zm + 0.300), 0.050, 18); [cylinder(mb, M["isolator"], (x - 0.006, 0.050, zm + 0.300), (x + 0.006, 0.050, zm + 0.300), 0.078, 18) for x in np.linspace(-0.40, 0.20, 9)]; add_box(mb, M["schraube"], (0.080, 0.150, 0.150), (-0.490, 0.050, zm + 0.300), r=0.010); add_box(mb, M["schraube"], (0.080, 0.150, 0.150), (0.290, 0.050, zm + 0.300), r=0.010); isolator(mb, M, -0.300, 0.050, zm + 0.105, zm + 0.255, 0.046, 4); isolator(mb, M, 0.150, 0.050, zm + 0.020, zm + 0.255, 0.040, 5)
    for x, yy, mat in ((-0.060, -0.420, "isolator_gruen"), (-0.260, -0.390, "isolator_blau"), (0.560, -0.360, "isolator")): stuetzer(mb, M, x, yy, zm, 0.360, mat, r=0.038, n=7)
    tube(mb, M["kupfer"], FL_glatt([(-0.960, y, zm + 0.320), (-0.700, y, zm + 0.310), (-0.450, -0.470, zm + 0.420), (-0.260, -0.390, zm + 0.375)]), 0.014, 8); tube(mb, M["kupfer"], FL_glatt([(-0.060, -0.420, zm + 0.375), (0.200, -0.440, zm + 0.420), (0.560, -0.360, zm + 0.375), (0.860, y, zm + 0.340)]), 0.014, 8); tube(mb, M["schraube"], FL_glatt([(-0.260, -0.390, zm + 0.370), (-0.420, -0.200, zm + 0.400), (-0.490, 0.050, zm + 0.380)]), 0.010, 8); tube(mb, M["schraube"], FL_glatt([(0.560, -0.360, zm + 0.370), (0.430, -0.150, zm + 0.400), (0.290, 0.050, zm + 0.380)]), 0.010, 8)
    for x, yy, d, r, l in ((-0.180, -0.760, -1, 0.105, 0.300), (0.120, -0.930, -1, 0.080, 0.240), (0.960, -0.760, 1, 0.080, 0.240), (1.240, -0.930, 1, 0.105, 0.300)): horn(mb, M, x, yy, zm + 0.165, d, r, l)
    for x, yy in ((-3.10, 0.62), (3.05, 0.55), (-1.20, 0.72), (1.25, 0.66)): stuetzer(mb, M, x, yy, za if abs(x) > 1.9 else zm, 0.300, r=0.030)
    tube(mb, M["schraube"], np.array([(-3.10, 0.62, za + 0.305), (-1.20, 0.72, zm + 0.305), (1.25, 0.66, zm + 0.305), (3.05, 0.55, za + 0.305)]), 0.014, 8)
    for x0, x1, y0, y1 in ((1.980, 2.500, 0.200, 0.900), (-2.500, -1.980, 0.000, 0.500)): _platte(mb, M, x0, x1, y0, y1, za, "rahmen")


# ================================================================== Stromabnehmer
L_U, L_O, DX = 1.720, 2.190, 0.480                     # Unterarm, Oberarm, Wippe hinter dem Fußgelenk
H_AB, H_AUF = 0.125, 1.430                             # Wippenlager über dem Fußgelenk: gesenkt, gehoben (Fahrdraht 5,50 m)
FUSS = (5.540, 3.985)                                  # Fußgelenk des äußeren Stromabnehmers (x, z)
INNEN = 3.650                                          # Fußgelenk des inneren Stromabnehmers (nur MS), Knie zur Lokmitte
KOPPEL_F, KOPPEL_K = np.array([-0.330, -0.075]), np.array([-0.125, -0.150])          # Kuppelstange: Fußpunkt, Hebel am Oberarm hinter dem Knie


def winkel(h):
    """Winkel von Unterarm und Oberarm gegen die Waagerechte; x zeigt vom Fußgelenk zur Wippe."""
    d = math.hypot(DX, h); a = math.acos(np.clip((L_U ** 2 + d ** 2 - L_O ** 2) / (2 * L_U * d), -1, 1)); u = math.atan2(h, DX) + a; k = np.array([L_U * math.cos(u), L_U * math.sin(u)]); v = np.array([DX, h]) - k; return u, math.atan2(v[1], v[0])


def _koppelpunkt(h): u, o = winkel(h); k = np.array([L_U * math.cos(u), L_U * math.sin(u)]); c, s = math.cos(o), math.sin(o); return k + np.array([KOPPEL_K[0] * c - KOPPEL_K[1] * s, KOPPEL_K[0] * s + KOPPEL_K[1] * c])


def _netze(M, breite):
    """Netze der fünf Glieder: Grundrahmen, Unterarm, Oberarm, Wippe, Kuppelstange (Ort am jeweiligen Gelenk)."""
    S, A, K = M["stromabnehmer"], M["stromabnehmer_alu"], M["schraube"]; zi = MA.Z_DACH_A - FUSS[1]; m = MeshBuilder()
    # Grundrahmen: x nach hinten (zur Wippe), Isolatoren vorn mittig, hinten außen
    stuetzer(m, M, -0.340, 0.0, zi, 0.255, r=0.040); [stuetzer(m, M, 0.500, s * 0.600, zi, 0.235, r=0.040) for s in (1, -1)]
    for s in (1, -1):
        tube(m, S, fillet_path(np.array([(-0.330, s * 0.060, -0.045), (-0.180, s * 0.300, -0.045), (0.300, s * 0.360, -0.050), (0.520, s * 0.610, -0.062)]), 0.05, 3), 0.026, 8); add_box(m, S, (0.620, 0.040, 0.100), (0.030, s * 0.345, -0.020), r=0.006); add_box(m, S, (0.180, 0.110, 0.022), (0.500, s * 0.595, -0.070), r=0.006); extrude_2d(m, S, Polygon([(-0.120, -0.060), (0.120, -0.060), (0.070, 0.075), (-0.070, 0.075)]), 0.018, plane_map((0, s * 0.250 - 0.009, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for x, b in ((-0.190, 0.62), (0.270, 0.72)): add_box(m, S, (0.080, b, 0.060), (x, 0, -0.050), r=0.008)
    cylinder(m, S, (0, -0.290, 0), (0, 0.290, 0), 0.052, 18); add_box(m, S, (0.300, 0.180, 0.022), (-0.330, 0, -0.045), r=0.006)
    # Luftbalg, Steuerkasten, Luftschlauch
    cylinder(m, M["gummi"], (0.120, 0.0, 0.020), (0.250, 0.0, 0.020), 0.105, 22); [cylinder(m, M["gummi"], (x - 0.012, 0, 0.020), (x + 0.012, 0, 0.020), 0.118, 22) for x in (0.150, 0.185, 0.220)]; add_box(m, S, (0.022, 0.250, 0.220), (0.268, 0, 0.010), r=0.006); add_box(m, K, (0.140, 0.100, 0.075), (0.150, 0.215, 0.030), r=0.008); add_box(m, M["rahmen"], (0.200, 0.090, 0.080), (0.080, -0.205, 0.025), r=0.010); tube(m, M["schlauch_weiss"], FL_glatt([(0.300, 0.250, -0.020), (0.180, 0.420, -0.020), (0.000, 0.560, -0.120), (-0.120, 0.600, -0.260), (-0.210, 0.560, zi + 0.020), (-0.215, 0.555, zi)]), 0.0105, 8); tube(m, M["kupfer"], FL_glatt([(0.440, 0.500, -0.050), (0.380, 0.360, 0.020), (0.180, 0.240, 0.060), (0.020, 0.150, 0.050)]), 0.010, 7)
    # Unterarm
    u = MeshBuilder(); tube(u, S, np.array([(0, 0, 0), (L_U * 0.5, 0, 0), (L_U, 0, 0)]), 0.049, 14); add_box(u, S, (0.180, 0.190, 0.120), (0.010, 0, 0), r=0.024); cylinder(u, S, (L_U, -0.130, 0), (L_U, 0.130, 0), 0.040, 16); add_box(u, S, (0.150, 0.120, 0.110), (L_U - 0.060, 0, 0), r=0.024); tube(u, M["kupfer"], FL_glatt([(0.10, 0.085, 0.03), (0.40, 0.066, 0.03), (1.30, 0.066, 0.03), (L_U - 0.05, 0.120, 0.05)]), 0.009, 6); [add_box(u, K, (0.026, 0.150, 0.110), (x, 0.0, 0), r=0.004) for x in (0.42, 1.28)]
    # Oberarm: zwei Rohre, am Knie eng, an der Wippe weit
    o = MeshBuilder(); e = L_O - 0.02
    for s in (1, -1): tube(o, A, fillet_path(np.array([(0.0, s * 0.105, 0.012), (0.10, s * 0.140, 0.018), (e * 0.55, s * 0.265, 0.012), (e, s * 0.395, 0.0)]), 0.08, 3), 0.0245, 10); extrude_2d(o, A, Polygon([(0.045, 0.040), (-0.045, 0.040), (-0.175, -0.150), (-0.115, -0.180), (0.045, -0.040)]).buffer(0.008), 0.014, plane_map((0, s * 0.088 - 0.007, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    cylinder(o, A, (0, -0.150, 0), (0, 0.150, 0), 0.036, 16); cylinder(o, A, (KOPPEL_K[0], -0.105, KOPPEL_K[1]), (KOPPEL_K[0], 0.105, KOPPEL_K[1]), 0.017, 12); cylinder(o, A, (e, -0.460, 0), (e, 0.460, 0), 0.0165, 12); cylinder(o, A, (e * 0.55, -0.265, 0.012), (e * 0.55, 0.265, 0.012), 0.012, 10); [cylinder(o, K, (e * 0.55, s * 0.26, 0.012), (0.12, -s * 0.12, 0.018), 0.005, 6) for s in (1, -1)]; tube(o, A, np.array([(0.020, 0.0, -0.090), (e * 0.5, 0.0, -0.075), (e - 0.05, 0.0, -0.045)]), 0.0085, 7)
    # Wippe
    w = MeshBuilder(); wippe(w, M, breite)
    k = MeshBuilder(); L = float(np.linalg.norm(_koppelpunkt(H_AB) - KOPPEL_F)); tube(k, A, np.array([(0, 0, 0), (L / 2, 0, 0), (L, 0, 0)]), 0.0125, 9); [cylinder(k, K, (x, -0.030, 0), (x, 0.030, 0), 0.024, 12) for x in (0, L)]
    return {n: b.mesh(f"SA{int(breite * 1000)}_{n}") for n, b in (("Grund", m), ("Unterarm", u), ("Oberarm", o), ("Wippe", w), ("Kuppelstange", k))}


def wippe(w, M, b):
    """Wippe mit zwei Schleifleisten, herabgezogenen Auflaufhörnern und Federkästen."""
    A, K = M["stromabnehmer_alu"], M["schraube"]; f = 0.500 if b > 1.7 else 0.420
    for dx in (-0.290, 0.290):
        add_box(w, M["kohle"], (0.036, 2 * f, 0.022), (dx, 0, 0.089), r=0.004); add_box(w, A, (0.044, 2 * f + 0.06, 0.020), (dx, 0, 0.069), r=0.004)
        for s in (1, -1): tube(w, A, fillet_path(np.array([(dx, s * (f - 0.02), 0.078), (dx, s * (f + 0.16), 0.070), (dx, s * (b / 2 - 0.090), -0.010), (dx, s * (b / 2), -0.215)]), 0.13, 6), 0.0135, 9); add_box(w, A, (0.060, 0.050, 0.075), (dx, s * (f - 0.045), 0.030), r=0.008); tube(w, K, np.array([(dx, s * (f - 0.045), 0.0), (dx * 0.6, s * (f - 0.06), -0.022), (0, s * (f - 0.07), 0.0)]), 0.012, 7)
    for s in (1, -1): add_box(w, A, (0.640, 0.030, 0.034), (0, s * (f - 0.055), 0.010), r=0.006); add_box(w, A, (0.080, 0.056, 0.070), (0, s * (f - 0.060), 0.0), r=0.010)
    cylinder(w, A, (0, -f + 0.05, 0), (0, f - 0.05, 0), 0.013, 10); cylinder(w, K, (-0.290, -f * 0.35, 0.052), (0.290, -f * 0.35, 0.052), 0.006, 6)


_NETZE = {}


def baue_stromabnehmer(M, name, parent, x, richtung, breite, coll=None):
    """Gelenkkette Grund -> Unterarm -> Oberarm -> Wippe; richtung = Vorzeichen von x, in das das Knie zeigt."""
    if breite not in _NETZE: _NETZE[breite] = _netze(M, breite)
    N = _NETZE[breite]; sc = coll or bpy.context.scene.collection; t = {}
    for g, p in (("Grund", None), ("Unterarm", "Grund"), ("Oberarm", "Unterarm"), ("Wippe", "Oberarm"), ("Kuppelstange", "Grund")): ob = bpy.data.objects.new(f"{name}_{g}", N[g]); sc.objects.link(ob); ob.parent = t[p] if p else parent; t[g] = ob
    t["Grund"].location = (x, 0, FUSS[1]); t["Grund"].rotation_euler = (0, 0, math.pi if richtung > 0 else 0.0); pose(t, 0.0); return t


def pose(t, f):
    """f = 0 gesenkt, 1 gehoben."""
    h = H_AB + (H_AUF - H_AB) * f; u, o = winkel(h); t["Unterarm"].rotation_euler = (0, -u, 0); t["Oberarm"].location = (L_U, 0, 0); t["Oberarm"].rotation_euler = (0, -(o - u), 0); t["Wippe"].location = (L_O - 0.02, 0, 0); t["Wippe"].rotation_euler = (0, o, 0); p = _koppelpunkt(h) - KOPPEL_F; t["Kuppelstange"].location = (KOPPEL_F[0], 0, KOPPEL_F[1]); t["Kuppelstange"].rotation_euler = (0, -math.atan2(p[1], p[0]), 0)


def alle_stromabnehmer(M, art, parent, coll=None):
    out = [baue_stromabnehmer(M, "Stromabnehmer1", parent, FUSS[0], 1, 1.950, coll)]
    if art == "MS": out += [baue_stromabnehmer(M, "Stromabnehmer2", parent, INNEN, -1, 1.600, coll), baue_stromabnehmer(M, "Stromabnehmer3", parent, -INNEN, 1, 1.600, coll)]
    out.append(baue_stromabnehmer(M, f"Stromabnehmer{len(out) + 1}", parent, -FUSS[0], -1, 1.950, coll)); return out


def baue_dach(mb, M, art):
    """Alles Feste auf dem Maschinenraumdach."""
    baue_dachteile(mb, M, art); _allgemein(mb, M); (_ausruestung_ms if art == "MS" else _ausruestung_ac)(mb, M)


def probe(mbs, M, A, root, doppelt, einfach):
    baue_fst_dach(mbs["fstdach"], M); doppelt("Dach_"); baue_dach(mbs["dach"], M, A["dach"]); einfach("Dach_"); t = alle_stromabnehmer(M, A["dach"], root); pose(t[-1], 1.0)
