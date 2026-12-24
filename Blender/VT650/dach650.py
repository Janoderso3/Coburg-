"""Dachausrüstung des VT 650: zwei Klimageräte über den Türabschnitten mit Abgasrohr der Heizung, Abgaskrümmer der Motoren, Antenne.
Umrisse aus der Stadler-Zeichnung (Seite und Stirn), Schlitze, Bohrungen und Nummer nach Foto 650 725. Die Oberseite der Klimageräte
(Lüfter und Ansauggitter) zeigt keine Quelle, sie ist angenommen."""
import math
import numpy as np
from shapely.geometry import Polygon

import flaechen650 as FL
import bau
import masse650 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, rot_x, rot_y, tube, fillet_path
from flaechen650 import glatt

zd = lambda y: FL.Dach.z(np.asarray(y, float))


def netz(mb, P, mat, aussen, geschlossen=False):
    """Gitterfläche P (n, m, 3) mit glatten Normalen; aussen: Richtung oder Feld von Richtungen, in die die Fläche zeigen soll."""
    n, m = P.shape[:2]; a = np.gradient(P, axis=0) if n > 1 else 0; b = np.gradient(P, axis=1); N = np.cross(a, b); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12); A = np.broadcast_to(np.asarray(aussen, float), P.shape); N *= np.where((N * A).sum(-1, keepdims=True) < 0, -1, 1); q = m if geschlossen else m - 1
    mb.add(P.reshape(-1, 3), [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(q)], mat, normals=N.reshape(-1, 3), flip_to=N.reshape(-1, 3))


# Querschnitt der Haube, rechte Hälfte von unten außen zur Mitte
_Q = np.array([(1.084, 3.600), (1.040, 3.706), (1.000, 3.795), (0.986, 3.818), (0.962, 3.836), (0.930, 3.8425), (0.72, 3.852), (0.36, 3.8635), (0.0, 3.8665)])
_Y = np.concatenate([_Q[:, 0], -_Q[-2::-1, 0]]); _Z = np.concatenate([_Q[:, 1], _Q[-2::-1, 1]])


def haube(mb, M, x0, x1, sch=None, nummer=True):
    G, D = M["dachgeraet"], M["fuge"]; L0, L1 = 0.182, 0.155; u = np.array([0.0, 0.45, 0.86, 0.95, 1.03]); v = np.array([0.0, 0.50, 0.93, 0.985, 1.0]); fuss = np.minimum(zd(_Y) + 0.030, _Z)
    st = [(x0 + L0 * a, b) for a, b in zip(u, v)] + [(x, 1.0) for x in np.linspace(x0 + L0 * 1.2, x1 - L1 * 1.2, 5)] + [(x1 - L1 * a, b) for a, b in zip(u[::-1], v[::-1])]
    P = np.array([np.column_stack([np.full(len(_Y), x), _Y, fuss + (_Z - fuss) * h]) for x, h in st]); mitte = P.mean((0, 1)) - [0, 0, 0.5]; netz(mb, P, G, P - mitte)
    # Grundplatte und Dichtung
    y = np.linspace(-1.105, 1.105, 15)
    for d, h, mat in ((0.020, 0.012, D), (0.012, 0.028, G)):
        a, b = x0 - d, x1 + d; o = np.array([np.column_stack([np.full(15, x), y, zd(y) + h]) for x in (a, b)]); netz(mb, o, mat, (0, 0, 1.0))
        for x, r in ((a, -1.0), (b, 1.0)): netz(mb, np.array([np.column_stack([np.full(15, x), y, zd(y) + q]) for q in (0.0, h)]), mat, (r, 0, 0))
        for s in (1, -1): netz(mb, np.array([[(x, s * 1.105, float(zd(1.105)) + q) for x in (a, b)] for q in (0.0, h)]), mat, (0, s * 1.0, 0))
    # Trennfugen der Deckel
    for x in (x0 + 0.560, x1 - 0.930): netz(mb, np.array([np.column_stack([np.full(len(_Y), x + e), _Y * 1.0012, _Z + 0.0014]) for e in (-0.003, 0.003)]), D, P[6] - mitte * [0, 1, 1])
    n = np.array([0, 0.195, 0.084]); n /= np.linalg.norm(n); w = math.atan2(0.084, 0.195)
    for s in (1, -1):
        R = rot_x(s * w); auf = lambda x, t, o: np.array([x, s * (1.084 - 0.084 * t + n[1] * o), 3.600 + 0.195 * t + n[2] * o])          # t: 0 unten, 1 oben auf der schrägen Seitenfläche
        for i in range(6): add_box(mb, M["nische"], (0.022, 0.004, 0.098), auf(x1 - 0.215 - 0.112 * i, 0.50, 0.0005), rot=R); add_box(mb, G, (0.008, 0.010, 0.104), auf(x1 - 0.232 - 0.112 * i, 0.50, 0.003), rot=R)
        for x in (x0 + 0.22, x0 + 0.86, x0 + 1.32, x0 + 1.78, x0 + 2.24): T = mat4(rot_x(-s * (math.pi / 2 - w)), auf(x, 0.60, 0.0)); add_lathe(mb, M["nische"], [(0.0, 0.0012), (0.0235, 0.0012)], 16, T, smooth=False); add_lathe(mb, G, [(0.0235, 0.0012), (0.026, 0.0035), (0.030, 0.0)], 16, T)
        for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05): add_box(mb, M["schraube"], (0.070, 0.020, 0.018), (x, s * 1.100, float(zd(1.10)) + 0.020), r=0.003)
        if nummer: add_box(mb, G, (0.300, 0.040, 0.050), auf(x0 + 1.55, 0.13, 0.012), r=0.014, rot=R)          # kleiner Höcker unter der Nummer (Foto 650 725)
    from dachhc import gitter, luefter
    for x in (x0 + 0.98, x0 + 1.62): luefter(mb, M, x, 0.0, 3.866, 0.250)
    gitter(mb, M, x0 + 2.00, x0 + 2.46, -0.60, 0.60, 3.858, 8)


def heizungsabgas(mb, M, x, y):
    """Abgasrohr der Zusatzheizung: Stutzen, Flansch und schräg angeschnittener Aufsatz (Öffnung zur Wagenmitte)."""
    A = M["auspuff"]; T = mat4(None, (x, y, 0)); add_lathe(mb, M["dachgeraet"], [(0.0815, 3.925), (0.0815, 3.850)], 24, T); add_lathe(mb, A, [(0.0, 3.9365), (0.118, 3.9365), (0.120, 3.934), (0.120, 3.927), (0.0815, 3.925)], 28, T); t = np.linspace(0, 2 * math.pi, 25)[:-1]; s = 1 if y > 0 else -1; ex, ey = 0.055 * np.cos(t), 0.090 * np.sin(t); zo = 3.940 + (ey * s + 0.090) / 0.180 * 0.096
    u = np.column_stack([x + ex, y + ey, np.full(24, 3.936)]); o = np.column_stack([x + ex, y + ey, zo]); i = np.column_stack([x + ex * 0.92, y + ey * 0.95, zo]); b = np.column_stack([x + ex * 0.92, y + ey * 0.95, np.full(24, 3.938)]); r = np.column_stack([ex, ey, 0 * ex]); netz(mb, np.array([u, o]), A, r[None], True); netz(mb, np.array([o, i]), A, (0, 0, 1.0), True); netz(mb, np.array([i, b]), M["nische"], -r[None], True); mb.add(b, [tuple(range(24))], M["nische"], flip_to=np.tile([0, 0, 1.0], (24, 1)))


def motorabgas(mb, M, x, y):
    """Abgaskrümmer des Fahrmotors auf seiner Grundplatte, Mündung zur Wagenmitte."""
    A = M["auspuff"]; s = 1 if y > 0 else -1; z0 = float(zd(y)); w = -s * math.asin(abs(y) / MA.R_DACH); add_box(mb, M["dach"], (0.354, 0.300, 0.070), (x, y - s * 0.02, z0 + 0.012), r=0.008, rot=rot_x(w)); add_lathe(mb, A, [(0.098, z0 + 0.056), (0.096, z0 + 0.064), (0.069, z0 + 0.066)], 26, mat4(None, (x, y, 0)))
    for a in (-0.14, 0.14):
        for b in (-0.115, 0.115): add_lathe(mb, M["schraube"], [(0.0, 0.010), (0.010, 0.009), (0.013, 0.0)], 6, mat4(rot_x(w), (x + a, y - s * 0.02 + b, z0 + 0.047 - s * b * math.tan(-w) * -1)), smooth=False)
    c = [(0.0, z0 + 0.02), (0.0, 3.752), (-0.004, 3.775), (-0.013, 3.800), (-0.028, 3.826), (-0.048, 3.848), (-0.073, 3.8655)]; tube(mb, A, np.array([(x, y + s * a, z) for a, z in c]), 0.0665, 22, caps=False); d = np.array([0, -s * 0.82, 0.57]); m = np.array([x, y - s * 0.0732, 3.8656]); u = np.array([1.0, 0, 0]); v = np.cross(d, u); t = np.linspace(0, 2 * math.pi, 23)[:-1]
    for r0, r1, k, mat in ((0.0665, 0.0615, 0.0, A), (0.0615, 0.0600, -0.050, M["nische"])): a_ = np.array([m + u * r0 * math.cos(q) + v * r0 * math.sin(q) for q in t]); b_ = np.array([m + d * k + u * r1 * math.cos(q) + v * r1 * math.sin(q) for q in t]); netz(mb, np.array([a_, b_]), mat, d if k == 0 else (m - a_)[None], True)
    mb.add(b_, [tuple(range(22))], M["nische"], flip_to=np.tile(d, (22, 1)))


def antenne(mb, M, x):
    add_lathe(mb, M["weiss"], [(0.0, 3.846), (0.028, 3.844), (0.040, 3.836), (0.045, 3.822), (0.050, 3.735), (0.060, 3.731), (0.060, 3.700)], 24, mat4(None, (x, 0, 0)))


def baue_dach(mbs, M, sch=None):
    mb = mbs["dach"]; a, b = 4.393, 7.692; haube(mb, M, a, b, sch); haube(mb, M, -b, -a, sch); heizungsabgas(mb, M, 7.160, 0.145); heizungsabgas(mb, M, -7.160, -0.145); motorabgas(mb, M, 10.268, 0.978); motorabgas(mb, M, -10.268, -0.978); antenne(mb, M, -9.862)
    if sch:
        for x in (a + 1.55, -b + 1.55):
            for s in (1, -1): sch.dachnummer(mbs["schild"], x, s)
