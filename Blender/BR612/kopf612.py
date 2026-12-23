"""Kopf der BR 612: Außenhaut mit Haube, Maske, Frontscheibe, Leuchten, Kupplungsnische, Schürze, Seitenfenster
des Führerstands, dazu Wischer und Scharfenbergkupplung. Alle Umrisse sind aus Fotos auf die Kopffläche
zurückgerechnet (siehe README). Koordinaten: x ab Kupplungsebene, Bau wagenlokal mit x_k.
"""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union

import bau
from bau import MeshBuilder, add_lathe, add_box, mat4, rrect, rrect_c, smooth_poly
import flaechen612 as FL
import masse612 as MA
from wagen import region, rand_innen
from flaechen612 import laibung, glatt

X_NAHT = MA.S_KOPF - MA.L_WAGEN           # -3,485: Anschluss an das Wagenrohr
KV, KO = FL.KopfVorn, FL.KopfOben


def spiegel(pts):
    """Halbe Kontur (y >= 0) von oben nach unten zur geschlossenen Kontur ergänzen."""
    p = [(float(a), float(b)) for a, b in glatt(pts, 5)]; return Polygon(p + [(-a, b) for a, b in p[::-1]]).buffer(0)


# ---------------------------------------------------------------- Umrisse in der Frontansicht (y, z)
MASKE = spiegel([(1.003, 4.10), (1.003, 3.83), (1.000, 3.71), (0.991, 3.59), (0.977, 3.41), (0.956, 3.16), (0.936, 2.94), (0.918, 2.72), (0.899, 2.49),
                 (0.876, 2.25), (0.861, 2.07), (0.846, 1.965), (0.820, 1.895), (0.782, 1.847), (0.715, 1.810), (0.600, 1.779), (0.395, 1.757), (0.20, 1.751), (0.0, 1.749)])
SCHEIBE = smooth_poly([(-0.976, 3.604), (0.976, 3.604), (0.829, 2.407), (0.795, 2.200), (0.750, 2.036), (0.35, 2.026), (0.0, 2.023), (-0.35, 2.026), (-0.750, 2.036), (-0.795, 2.200), (-0.829, 2.407)], 0.030, 6)
SCHEIBE = SCHEIBE.intersection(smooth_poly([(-1.1, 3.8), (1.1, 3.8), (0.829, 2.407), (0.795, 2.200), (0.750, 2.036), (0, 2.023), (-0.750, 2.036), (-0.795, 2.200), (-0.829, 2.407)], 0.095, 8))
Z_TEIL = 2.407                             # Fuge Scheibe / schwarze Tafel
NISCHE = smooth_poly([(-0.810, 1.347), (0.810, 1.347), (0.806, 1.16), (0.801, 0.91), (0.794, 0.729), (-0.794, 0.729), (-0.801, 0.91), (-0.806, 1.16)], 0.058, 6)
NISCHE = NISCHE.union(Polygon([(-0.794, 0.729), (0.794, 0.729), (0.800, 0.87), (-0.800, 0.87)]))          # unten eckig
LEUCHTE_Y, LEUCHTE_Z = 0.5775, 1.584
L_FUGE = (0.560, 0.322)                    # äußere Fuge der geschraubten Leuchtenrahmen
L_OEFF = (0.472, 0.230)                    # Öffnung
LAMPEN = {"aussen": 0.687, "innen": 0.462}
LAMPE_R = 0.083
KLAPPE_Y = 0.306                           # Mittelklappe der Haube
KLAPPE_X = -2.27                           # hinteres Ende (Draufsicht)
ZWILLING = (0.236, 3.683, 3.908)           # Nische mit zwei Makrofonen: halbe Breite, unten, oben
SCHLITZE = [rrect_c(s * 0.616, 2.122, 0.130, 0.043, 0.016) for s in (-1, 1)]
TAFEL_SCHRAUBEN = [(s * y, z) for s in (-1, 1) for y, z in ((0.687, 2.350), (0.255, 2.348), (0.735, 2.207), (0.320, 2.094))]
PLATTE = (0.262, 0.258, 2.218)             # quadratische Platte der dritten Leuchte


def stadion(cy, cz, b, h):
    return rrect_c(cy, cz, b, h, h / 2 - 1e-3, 10)


def linie(pts, b=0.007):
    return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


# ---------------------------------------------------------------- Umrisse in der Seitenansicht (x, z)
_roh = [(-1.022, 2.163), (-2.425, 2.166), (-2.446, 3.16), (-2.415, 3.245), (-2.31, 3.283), (-2.12, 3.279), (-1.985, 3.255), (-1.862, 3.190), (-1.423, 2.667)]
FST_FENSTER = smooth_poly(_roh, 0.022, 5).intersection(smooth_poly([(-0.6, 1.7), (-2.425, 1.7), (-2.446, 3.16), (-2.415, 3.245), (-2.31, 3.283), (-2.12, 3.279), (-1.985, 3.255), (-1.862, 3.190)], 0.07, 6))
Z_ROT = ([-3.6, -2.6, -1.85, -0.64, -0.36, -0.10], [1.146, 1.163, 1.182, 1.179, 1.173, 1.164])          # rot / lichtgrau
Z_BAND = ([-3.6, -2.7, -1.80, -0.70, -0.36, -0.10], [0.869, 0.873, 0.893, 0.914, 0.918, 0.911])         # lichtgrau / dunkelgrau
Z_FUGE = ([-3.03, -1.85, -0.82, -0.36, -0.10], [1.211, 1.230, 1.258, 1.260, 1.252])                     # waagerechte Fuge im Rot
Z_UNTEN = ([-3.9, -3.535, -3.43, -3.17, -3.09, -2.8, -1.6, -1.0, -0.66, -0.10], [0.868, 0.868, 0.855, 0.500, 0.458, 0.444, 0.424, 0.420, 0.415, 0.415])
NAHT = [[(-2.838, 3.62), (-2.822, 3.522), (-2.760, 2.75), (-2.733, 2.316), (-2.770, 1.75), (-2.806, 1.212)], [(-2.998, 3.62), (-2.998, 3.504), (-3.020, 2.75), (-3.026, 2.188), (-3.012, 1.70), (-3.000, 1.214)]]
SCHUERZEN_SCHLITZE = [-1.905, -2.485]


def _hz(t, unten, x0=-3.9, x1=0.3, schritt=0.02):
    """Fläche unter (unten=True) oder über der Linie z(x) in der Seitenansicht."""
    xs = np.arange(x0, x1 + schritt / 2, schritt); z = np.interp(xs, *t); z1 = -0.5 if unten else 5.0
    return Polygon(list(zip(xs, z)) + [(x1, z1), (x0, z1)]).buffer(0)


def _hv(t, x_an_y):
    """dieselbe Linie für die Frontfläche als Funktion von y."""
    ys = np.linspace(-1.2, 1.2, 61); z = np.interp(np.interp(np.abs(ys), [0, 0.8, 1.0, 1.1, 1.2], x_an_y), *t); return Polygon(list(zip(ys, z)) + [(1.2, -0.5), (-1.2, -0.5)]).buffer(0)


X_AN_Y = [-0.19, -0.25, -0.36, -0.45, -0.64]
vorn = lambda c, n: n[:, 0] > 0.62                      # Frontfläche: Umrisse in der Frontansicht
seite = lambda c, n: n[:, 0] <= 0.62
front_all = lambda c, n: (n[:, 0] > 0.10) & (c[:, 0] > -1.62)
oben = lambda c, n: (n[:, 2] > 0.35) & (c[:, 0] <= -1.62)


def haut(erste_klasse):
    """Kopfnetz mit Zonen."""
    H = FL.kopfnetz(X_NAHT)
    xz, yz, xy = (0, 2), (1, 2), (0, 1)
    # Lackflächen
    H.zone(xz, _hz(Z_ROT, True), "band", seite); H.zone(yz, _hv(Z_ROT, X_AN_Y), "band", vorn)
    H.zone(xz, _hz(Z_BAND, True), "schuerze", seite); H.zone(yz, _hv(Z_BAND, X_AN_Y), "schuerze", vorn)
    H.zone(xz, _hz(Z_UNTEN, True), "weg", seite); H.zone(yz, _hv(Z_UNTEN, X_AN_Y), "weg", vorn)
    H.zone(yz, MASKE, "maske", front_all)
    rand = [(-1.55, 1.003), (-1.75, 0.995), (-2.1, 0.975), (-2.6, 0.955), (-3.0, 0.945)]; H.zone(xy, Polygon(rand + [(a, -b) for a, b in rand[::-1]]).buffer(0), "maske", oben)
    H.zone(xy, box(-3.6, -MA.Y_DACHGRAU, -3.0, MA.Y_DACHGRAU), "dach", oben)
    s1 = MA.S_STREIFEN_VORN - MA.L_WAGEN; sg = MA.S_GELB[1] - MA.L_WAGEN
    H.zone(xz, box(-3.6, MA.STREIFEN[0], s1, MA.STREIFEN[1]), "streifen", seite)
    if erste_klasse: H.zone(xz, box(-3.6, MA.STREIFEN[0], sg, MA.STREIFEN[1]), "gelb", seite)
    # Öffnungen
    H.zone(yz, NISCHE.union(box(-0.794, -0.5, 0.794, 0.74)), "weg", front_all); H.zone(yz, SCHEIBE, "weg", front_all)
    for s in (-1, 1): H.zone(yz, stadion(s * LEUCHTE_Y, LEUCHTE_Z, *L_OEFF), "weg", front_all)
    b, z0, z1 = ZWILLING; H.zone(yz, smooth_poly([(-b, z0), (b, z0), (b - 0.004, z1), (-b + 0.004, z1)], 0.014, 4), "weg", lambda c, n: (n[:, 0] > 0.05) & (c[:, 0] > -1.80))
    H.zone(xz, FST_FENSTER, "weg", seite)
    for xs in SCHUERZEN_SCHLITZE: H.zone(xz, rrect_c(xs, 0.746, 0.205, 0.160, 0.05), "weg", seite)
    # Fugen
    F = []
    for s in (-1, 1):
        F.append((yz, rand_innen(stadion(s * LEUCHTE_Y, LEUCHTE_Z, *L_FUGE).buffer(0.003), 0.006), front_all)); F.append((yz, linie([(s * KLAPPE_Y, 3.60), (s * KLAPPE_Y, 4.05)]), front_all))
        F.append((xy, linie([(-1.60, s * KLAPPE_Y), (KLAPPE_X, s * KLAPPE_Y)]), oben))
    F.append((xy, linie([(KLAPPE_X, -KLAPPE_Y - 0.0035), (KLAPPE_X, KLAPPE_Y + 0.0035)]), oben))
    xs = np.linspace(-3.0, -0.30, 60); F.append((xz, linie(list(zip(xs, np.interp(xs, *Z_FUGE)))), seite)); ys = np.linspace(0.80, 1.12, 14); zf = np.interp(np.interp(ys, [0, 0.8, 1.0, 1.1, 1.2], X_AN_Y), *Z_FUGE)
    for s in (-1, 1): F.append((yz, linie(list(zip(s * ys, zf))), vorn))
    for nh, xo in zip(NAHT, (-2.838, -2.998)):
        F.append((xz, linie(nh), lambda c, n: (n[:, 0] <= 0.62) & (c[:, 2] < 3.62))); F.append((xy, linie([(xo, -1.4), (xo, 1.4)]), lambda c, n: (c[:, 2] >= 3.62)))
    F.append((xz, linie([(-3.000, 1.214), (-3.030, 1.211), (-3.052, 0.865)]), seite)); F.append((xz, linie([(-1.718, 1.222), (-1.735, 0.98), (-1.760, 0.75), (-1.700, 0.55), (-1.602, 0.40)]), seite))
    F.append((xz, rand_innen(rrect(-2.752, 1.320, -2.553, 1.546, 0.012), 0.0045), seite))
    for ax, g, w in F: H.zone(ax, g, "fuge", w, nur=("lack", "maske", "band", "schuerze", "streifen", "gelb", "dach"))
    return H


def _px(surf, a, b, off=0.0):
    return surf.place(np.array([a]), np.array([b]), off)[0], surf.normal(np.array([a]), np.array([b]))[0]


def schraube(mb, mat, p, n, r=0.008, h=0.003):
    add_lathe(mb, mat, [(0.0, h), (r * 0.75, h), (r, 0.0)], 10, mat4(bau.frame_from_axis(n), p))


def lampe(mb, M, p, n, r, tiefe=0.05):
    """Runde Leuchte: schwarzer Ring, Spiegel, Streuglas. p = Mitte der Glasebene, n = Richtung."""
    T = mat4(bau.frame_from_axis(n), p)
    add_lathe(mb, M["leuchte_ring"], [(r * 0.90, -0.012), (r * 0.90, 0.006), (r * 0.94, 0.010), (r, 0.008), (r * 1.02, -0.02), (r * 1.02, -0.09)], 40, T)
    prof = [(rr * r * 0.90, -tiefe + tiefe * rr ** 2 * 0.86) for rr in np.linspace(0, 1, 9)]; add_lathe(mb, M["leuchte_spiegel"], prof, 40, T)
    add_lathe(mb, M["leuchte_spiegel"], [(0.0, -tiefe + 0.030), (r * 0.17, -tiefe + 0.026), (r * 0.20, -tiefe + 0.004)], 20, T)
    add_lathe(mb, M["leuchte_linse"], [(0.0, 0.006), (r * 0.45, 0.004), (r * 0.9, -0.004)], 40, T)


def leuchtscheibe(mb, mat, p, n, r):
    """Leuchtende Fläche im Spiegel; Ringe wie beim Halogenscheinwerfer."""
    T = mat4(bau.frame_from_axis(n), p); add_lathe(mb, mat, [(0.0, -0.010), (r * 0.42, -0.012), (r * 0.80, -0.010), (r * 0.88, -0.008)], 40, T)


def baue_kopf(mbs, M, x_k, erste_klasse):
    """Kopf in die MeshBuilder legen: kasten, glas, licht_spitze, licht_schluss, licht_fern."""
    mb, gl = mbs["kasten"], mbs["glas"]; V = KV(x_k)
    H = haut(erste_klasse)
    H.bauen(mb, {"lack": M["lack"], "maske": M["maske"], "band": M["band"], "schuerze": M["schuerze"], "streifen": M["streifen"], "gelb": M["gelb_klasse"], "dach": M["dach"], "fuge": M["fuge"]}, FL.kopf_normale, x_k)
    ga, gb = np.arange(-1.1, 1.11, 0.06), np.arange(0.4, 4.0, 0.06)
    # ---- Frontscheibe und schwarze Tafel, fast bündig in einer Gummifuge
    laibung(mb, V, SCHEIBE, 0.030, M["fuge"], step=0.03)
    innen = SCHEIBE.buffer(-0.009, join_style=1); scheibe = innen.intersection(box(-2, Z_TEIL + 0.005, 2, 5)); tafel = innen.intersection(box(-2, 0, 2, Z_TEIL - 0.004))
    klar = scheibe.buffer(-0.034, join_style=1).intersection(box(-2, Z_TEIL + 0.018, 2, 3.572))
    region(gl, V, klar, M["glas_front"], ga, gb, off=-0.003); region(gl, V, scheibe.difference(klar), M["siebdruck"], ga, gb, off=-0.003)
    region(mb, V, SCHEIBE.difference(innen.buffer(-0.02)).union(box(-0.83, Z_TEIL - 0.022, 0.83, Z_TEIL + 0.022)), M["fuge"], ga, gb, off=-0.012)
    b, h, zc = PLATTE; platte = rrect_c(0, zc, b, h, 0.006); loch = Point(0, zc).buffer(0.092, quad_segs=16); frei = unary_union(SCHLITZE + [loch])
    region(mb, V, tafel.difference(platte.buffer(0.003)).difference(frei), M["tafel"], ga, gb, off=-0.003); region(mb, V, platte.buffer(-0.002).difference(loch), M["tafel"], ga, gb, off=0.001)
    region(mb, V, platte.buffer(0.016).difference(platte.buffer(-0.016)), M["fuge"], ga, gb, off=-0.007)
    for s in SCHLITZE: laibung(mb, V, s, 0.05, M["fuge"], step=0.01, off0=-0.003); region(mb, V, s, M["nische"], ga, gb, off=-0.05)
    for a, c in TAFEL_SCHRAUBEN: schraube(mb, M["schraube"], *_px(V, a, c, -0.003), r=0.007)
    for a in (-0.108, 0.108):
        for c in (2.110, 2.326): schraube(mb, M["schraube"], *_px(V, a, c, 0.001), r=0.006)
    # dritte Leuchte: zylindrisch zurückgesetzt, waagerecht nach vorn gerichtet
    p, n = _px(V, 0.0, zc, 0.0); ax = np.array([1.0, 0.0, 0.0]); pl = p + ax * -0.055; laibung(mb, V, loch, 0.10, M["leuchte_ring"], step=0.02, off0=0.001); lampe(mb, M, pl, ax, 0.086)
    add_lathe(mb, M["leuchte_ring"], [(0.06, -0.085), (0.125, -0.085)], 24, mat4(bau.rot_y(math.pi / 2), pl), smooth=False)
    leuchtscheibe(mbs["licht_spitze"], M["licht_spitze"], pl, ax, 0.086)
    # ---- Scheinwerfer: Gehäuse in Wagenfarbe, geschraubter Rahmen
    for s in (-1, 1):
        o = stadion(s * LEUCHTE_Y, LEUCHTE_Z, *L_OEFF); laibung(mb, V, o, 0.075, M["lack_innen"], step=0.015); region(mb, V, o.buffer(0.004), M["lack_innen"], ga, gb, off=-0.072)
        fr = stadion(s * LEUCHTE_Y, LEUCHTE_Z, 0.516, 0.276); L = fr.exterior.length
        for k in range(10): q = fr.exterior.interpolate(k / 10 * L); schraube(mb, M["schraube_dunkel"], *_px(V, q.x, q.y, 0.0), r=0.0055, h=0.0015)
        for art, y in LAMPEN.items():
            y = s * y; p, n = _px(V, y, 1.588, 0.0); ax = np.array([1.0, s * 0.10, 0.0]); ax /= np.linalg.norm(ax); pl = p + ax * -0.034; lampe(mb, M, pl, ax, LAMPE_R)
            if art == "aussen": leuchtscheibe(mbs["licht_spitze"], M["licht_spitze"], pl, ax, LAMPE_R); leuchtscheibe(mbs["licht_schluss"], M["licht_schluss"], pl, ax, LAMPE_R)
            else: leuchtscheibe(mbs["licht_fern"], M["licht_fern"], pl, ax, LAMPE_R)
        # Halter mit zwei Bohrungen über der Nische
        p, n = _px(V, s * 0.5715, 1.379, 0.0); T = np.stack([np.cross([0, 0, 1.0], n), [0, 0, 1.0], n], 1); add_box(mb, M["lack"], (0.070, 0.058, 0.014), p + n * 0.004, r=0.004, rot=T)
        for d in (-0.0155, 0.0155): add_lathe(mb, M["fuge"], [(0.0, 0.0), (0.0075, 0.0)], 12, mat4(bau.frame_from_axis(n), p + n * 0.0115 + np.array([0, d, 0.006])), smooth=False)
    # ---- Makrofonnische in der Haubenklappe
    b, z0, z1 = ZWILLING; o = smooth_poly([(-b, z0), (b, z0), (b - 0.004, z1), (-b + 0.004, z1)], 0.014, 4); c = bau.densify_ring(np.asarray(bau.shapely.geometry.polygon.orient(o, 1.0).exterior.coords), 0.02); nn = len(c); a = V.surface(c[:, 0], c[:, 1])
    xr = x_k - 1.700; hz = np.where(c[:, 1] > (z0 + z1) / 2, 3.905, z0 + 0.004); hinten = np.column_stack([np.full(nn, xr), c[:, 0] * 0.97, hz * 0 + np.interp(c[:, 1], [z0, z1], [z0 + 0.004, 3.905])])
    P = np.concatenate([a, hinten]); Fq = [(i, (i + 1) % nn, nn + (i + 1) % nn, nn + i) for i in range(nn)]; mitte = np.array([x_k - 1.55, 0, 3.79]); mb.add(P, Fq, M["maske"], flip_to=mitte - P)
    pp, tt = bau.triangulate_2d(Polygon(hinten[:, 1:])); mb.add(np.column_stack([np.full(len(pp), xr), pp]), tt.tolist(), M["maske"], flip_to=np.tile([1.0, 0, 0], (len(pp), 1)))
    for s in (-1, 1):
        T = mat4(bau.rot_y(math.pi / 2), (xr, s * 0.134, 3.793)); add_lathe(mb, M["schraube_dunkel"], [(0.060, 0.004), (0.060, 0.012), (0.069, 0.012), (0.072, 0.0)], 32, T); add_lathe(mb, M["gitter"], [(0.0, 0.006), (0.061, 0.005)], 32, T)
        for k in range(-3, 4): h = 0.056 * math.sqrt(max(0.0, 1 - (k / 3.6) ** 2)); add_box(mb, M["schraube_dunkel"], (0.003, 0.0035, 2 * h), (xr + 0.008, s * 0.134 + k * 0.0155, 3.793)); add_box(mb, M["schraube_dunkel"], (0.003, 2 * h, 0.0035), (xr + 0.008, s * 0.134, 3.793 + k * 0.0155))
    for s in (-1, 1):
        for y, z in ((0.309 - 0.022, 3.912), (0.309 - 0.022, 3.788), (0.309 - 0.022, 3.640), (0.148, 3.652)): schraube(mb, M["schraube_dunkel"], *_px(V, s * y, z, 0.0), r=0.008)
        O = KO(x_k)
        for xo in (-1.95, -2.20): schraube(mb, M["schraube_dunkel"], *_px(O, x_k + xo, s * 0.284, 0.0), r=0.008)
    # ---- Kupplungsnische: dunkler Kasten
    xr = x_k - 1.35; c = bau.densify_ring(np.asarray(bau.shapely.geometry.polygon.orient(NISCHE, 1.0).exterior.coords), 0.05); nn = len(c); a = V.surface(c[:, 0], c[:, 1]); z = np.zeros(nn); hinten = np.column_stack([np.full(nn, xr), c])
    P = np.concatenate([a, hinten]); mb.add(P, [(i, (i + 1) % nn, nn + (i + 1) % nn, nn + i) for i in range(nn)], M["nische"], flip_to=np.array([x_k - 0.8, 0, 1.03]) - P)
    pp, tt = bau.triangulate_2d(NISCHE); mb.add(np.column_stack([np.full(len(pp), xr), pp]), tt.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(pp), 1)))
    _nischenrahmen(mb, M, V); _pflug(mb, M, V, x_k)
    # ---- untere Kante der Schürze: Umkantung nach innen
    for s in (-1, 1): _kante_unten(mb, M, x_k, s)
    for s in (-1, 1): _seite(mb, gl, M, x_k, s)
    return H


def _nischenrahmen(mb, M, V):
    """Schwarzer Gummirand oben und seitlich an der Nische (Foto Lindau)."""
    o = NISCHE; r = o.buffer(0.001).difference(o.buffer(-0.022, join_style=1)).intersection(box(-1, 0.76, 1, 2)); region(mb, V, r, M["fuge"], np.arange(-1, 1.01, 0.05), np.arange(0.7, 1.5, 0.05), off=-0.010)


def _pflug(mb, M, V, x_k):
    """Bahnräumer: eigenes Blech unter der Kupplung mit seitlichen Fugen, oben abgekantet."""
    g = Polygon([(-0.789, 0.727), (0.789, 0.727), (0.792, 0.415), (-0.792, 0.415)]); region(mb, V, g, M["pflug"], np.arange(-0.8, 0.81, 0.05), np.arange(0.4, 0.75, 0.04), off=-0.004)
    ys = np.linspace(-0.789, 0.789, 40); a = V.place(ys, np.full(40, 0.727), -0.004); b = a + [-0.16, 0, 0]; P = np.concatenate([a, b]); mb.add(P, [(i, i + 1, 41 + i, 40 + i) for i in range(39)], M["pflug"], flip_to=np.tile([0, 0, 1.0], (80, 1)))
    a = V.place(ys, np.full(40, 0.415), -0.004); b = a + [-0.10, 0, 0.0]; P = np.concatenate([a, b]); mb.add(P, [(i, i + 1, 41 + i, 40 + i) for i in range(39)], M["pflug"], flip_to=np.tile([0, 0, -1.0], (80, 1)))
    for s in (-1, 1): bau.sweep(mb, M["fuge"], [(-0.012, -0.006), (0.012, -0.006), (0.012, 0.006), (-0.012, 0.006)], V.place(np.linspace(0.7935, 0.796, 8) * s, np.linspace(0.727, 0.415, 8), -0.022), up=(1, 0, 0), smooth=False)
    # Anhebezeichen (Dreieck mit Strich) und zwei Schraubenpaare
    for s in (-1, 1):
        for g2 in (Polygon([(s * 0.557, 0.612), (s * 0.533, 0.612), (s * 0.545, 0.634)]), linie([(s * 0.535, 0.640), (s * 0.480, 0.616)], 0.006)): region(mb, V, g2, M["band"], np.array([]), np.array([]), off=-0.002)
        for y in (0.19, 0.165): schraube(mb, M["schraube"], *_px(V, s * y, 0.600, -0.004), r=0.006)


def _kante_unten(mb, M, x_k, s):
    """Unterkante der Kopfschürze 45 mm nach innen umgekantet."""
    S = FL.KopfSeite(s, x_k); xs = np.concatenate([np.linspace(-3.43, -0.95, 60), np.linspace(-0.93, -0.70, 12)]); a = S.surface(x_k + xs, np.interp(xs, *Z_UNTEN)); b = a.copy(); b[:, 1] -= s * 0.045; b[:, 2] += 0.004; n = len(xs); P = np.concatenate([a, b])
    mb.add(P, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["schuerze"], flip_to=np.tile([0, 0, -1.0], (2 * n, 1)))


def _seite(mb, gl, M, x_k, s):
    """Seitenfenster des Führerstands, Schlitze der Schürze, kleine Klappe."""
    S = FL.KopfSeite(s, x_k); sch = lambda g: bau.shapely.affinity.translate(g, x_k, 0)
    f = sch(FST_FENSTER); ga, gb = np.arange(x_k - 2.6, x_k - 0.9, 0.05), np.arange(2.0, 3.4, 0.06); laibung(mb, S, f, 0.030, M["rahmen"], step=0.03)
    pf = sch(Polygon([(-1.905, 2.0), (-1.840, 3.5), (-1.795, 3.5), (-1.850, 2.0)])); innen = f.buffer(-0.030, join_style=1); teile = innen.difference(pf); gl_v = teile.intersection(sch(box(-1.88, 2, -0.9, 3.4))).difference(sch(box(-1.92, 2.0, -1.84, 2.2))) ; hi = teile.difference(sch(Polygon([(-1.88, 1.9), (-1.81, 3.6), (0, 3.6), (0, 1.9)])))
    steg = sch(box(-2.6, 2.440, -1.7, 2.505)); ob = smooth_poly(np.asarray(hi.intersection(sch(box(-3, 2.505, 0, 4))).exterior.coords), 0.03).buffer(-0.018, join_style=1); un = hi.intersection(sch(box(-3, 2, 0, 2.440))).buffer(-0.018, join_style=1).buffer(-0.012).buffer(0.012); gv = innen.intersection(sch(Polygon([(-1.850, 2.0), (-1.795, 3.5), (0.0, 3.5), (0.0, 2.0)])))
    glas = unary_union([ob, un, gv]); region(gl, S, glas, M["glas_fst"], ga, gb, off=-0.010); region(mb, S, f.difference(glas), M["rahmen"], ga, gb, off=-0.004)
    for g in bau.as_polys(glas): laibung(mb, S, g, 0.012, M["rahmen"], step=0.04, off0=-0.004)
    for xs in SCHUERZEN_SCHLITZE:
        g = sch(rrect_c(xs, 0.746, 0.205, 0.160, 0.05)); laibung(mb, S, g, 0.06, M["schuerze"], step=0.012); region(mb, S, g, M["nische"], ga * 0 + 0, gb, off=-0.060); region(mb, S, g.buffer(0.005, join_style=1).difference(g), M["trog"], np.array([]), np.array([]), off=0.0015)
    for a, c in ((-2.575, 1.525), (-2.73, 1.525), (-2.575, 1.341), (-2.73, 1.341)): schraube(mb, M["schraube_dunkel"], *_px(S, x_k + a, c, 0.0), r=0.005, h=0.0015)
    add_box(mb, M["fuge"], (0.006, 0.004, 0.05), S.place(np.array([x_k - 2.60]), np.array([1.44]), 0.0)[0])


# ====================================================================== Wischer, Kupplung
def baue_wischer(M, x_k):
    """Ein Wischer (Parkstellung rechts, fast senkrecht) mit Spritzschlauch. Rückgabe Netz, Drehpunkt, Achse."""
    V = KV(x_k); mb = MeshBuilder(); dreh = np.array([-0.505, 2.288]); arm = np.array([-0.690, 2.945]); bo, bu = np.array([-0.715, 3.330]), np.array([-0.700, 2.500])
    def bahn(a, b, off0, off1, n=22): t = np.linspace(0, 1, n)[:, None]; q = a + (b - a) * t; return V.place(q[:, 0], q[:, 1], off0 + (off1 - off0) * t[:, 0])
    P = bahn(dreh, arm, 0.050, 0.032); bau.tube(mb, M["schwarz"], P[:9], 0.012, 8); bau.tube(mb, M["schwarz"], P[8:], 0.0075, 8)
    B = bahn(bo, bu, 0.022, 0.022, 30); bau.tube(mb, M["schwarz"], B, 0.0065, 6); G = bahn(bo + [0, 0.005], bu - [0, 0.005], 0.009, 0.009, 30); bau.tube(mb, M["gummi"], G, 0.0045, 6)
    for f in (0.12, 0.35, 0.62, 0.88): i = int(f * 29); bau.tube(mb, M["schwarz"], np.array([B[i], G[i]]), 0.007, 6)
    m = bahn(arm, arm + [-0.015, 0.0], 0.032, 0.026, 3); add_box(mb, M["schwarz"], (0.03, 0.028, 0.11), m[1], r=0.006, rot=bau.rot_y(math.radians(-22)))
    p, n = _px(V, *dreh, 0.0); add_lathe(mb, M["schwarz"], [(0.0, 0.066), (0.020, 0.064), (0.026, 0.050), (0.028, 0.0)], 18, mat4(bau.frame_from_axis(n), p))
    mb.localize(p); return mb, p, n          # Netz um den Drehpunkt; mit set_frame(ob, p) an seinen Platz setzen


WISCH_WINKEL = -78.0           # Ausschlag um die Scheibennormale (Grad)


def baue_schlauch(mb, M, x_k):
    """Wasserschlauch neben dem Wischerlager (fest)."""
    V = KV(x_k); q = np.array([(-0.468, 2.283), (-0.415, 2.31), (-0.392, 2.365), (-0.425, 2.425), (-0.478, 2.430), (-0.512, 2.395)]); o = np.array([0.004, 0.02, 0.03, 0.035, 0.045, 0.055]); bau.tube(mb, M["gummi"], bau.fillet_path(V.place(q[:, 0], q[:, 1], o), 0.05), 0.0045, 6)


Z_KUPPLUNG = 1.035


def baue_kupplung(mb, me, M, x_k):
    """Scharfenbergkupplung Typ 10: Stirnplatte mit Kegel (rechts am Zug, im Bild links) und Trichter, Kupplungs-
    verschluss-Augen oben und unten, Führungshorn, Kontaktkästen seitlich (eigenes Netz me), Abdeckblech."""
    z = Z_KUPPLUNG; X = lambda dx: x_k + dx; to = bau.plane_map((X(0), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)); K = M["kupplung_hell"]
    rahmen = rrect_c(0, 0, 0.460, 0.280, 0.018); tri = rrect(0.030, -0.098, 0.208, 0.098, 0.038); keg = rrect(-0.205, -0.106, -0.012, 0.106, 0.05); augen = [Point(0, 0.112).buffer(0.020), Point(0, -0.116).buffer(0.020)]
    bau.extrude_2d(mb, K, rahmen.difference(unary_union([tri] + augen)), 0.045, bau.plane_map((X(-0.045), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    # Trichter: sich verjüngende Vertiefung mit Verschlussscheibe und Kuppelöse
    r0 = bau.densify_ring(np.asarray(tri.exterior.coords), 0.02); r1 = np.array([0.119, 0]) + (r0 - [0.119, 0]) * 0.55; n = len(r0); P = np.concatenate([to(r0, 0.0), to(r1, -0.17)]); mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["kupplung"], flip_to=to(np.tile([[0.119, 0]], (2 * n, 1)), -0.05) - P)
    p2, t2 = bau.triangulate_2d(Polygon(r1)); mb.add(to(p2, -0.17), t2.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(p2), 1)))
    add_box(mb, M["schraube_dunkel"], (0.10, 0.05, 0.022), (X(-0.055), 0.055, z), r=0.006); add_box(mb, K, (0.03, 0.05, 0.07), (X(-0.075), 0.15, z + 0.005), r=0.01)
    # Kegel: runder Stumpf mit Schlitz und Haken
    lagen = [(0.0, 1.0), (0.030, 0.97), (0.070, 0.86), (0.100, 0.70), (0.118, 0.52), (0.124, 0.38)]; kc = np.array([-0.1085, 0.0]); r0 = bau.densify_ring(np.asarray(keg.exterior.coords), 0.02); n = len(r0); R = [to(kc + (r0 - kc) * f, h) for h, f in lagen]; P = np.concatenate(R); Fq = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(lagen) - 1) for i in range(n)]
    W = P - to(np.tile([kc], (len(P), 1)), -0.03); W /= np.linalg.norm(W, axis=1, keepdims=True); mb.add(P, Fq, M["kegel"], normals=W, flip_to=W); p2, t2 = bau.triangulate_2d(Polygon(kc + (r0 - kc) * lagen[-1][1])); mb.add(to(p2, lagen[-1][0]), t2.tolist(), M["kegel"], flip_to=np.tile([1.0, 0, 0], (len(p2), 1)))
    add_box(mb, M["fuge"], (0.09, 0.125, 0.030), (X(0.082), -0.062, z + 0.006)); add_box(mb, M["kupplung"], (0.05, 0.028, 0.075), (X(0.112), -0.075, z + 0.006), r=0.006)
    for a in (0.112, -0.116): add_lathe(mb, M["schraube_dunkel"], [(0.0, -0.02), (0.012, -0.02), (0.013, 0.006), (0.021, 0.006), (0.021, -0.01)], 20, mat4(bau.rot_y(math.pi / 2), (X(0.0), 0.0, z + a)))
    # Führungshorn unten: nach vorn links unten gebogen
    bau.tube(mb, M["stahl"], bau.fillet_path([(X(-0.02), 0.012, z - 0.155), (X(0.075), 0.020, z - 0.160), (X(0.165), 0.085, z - 0.205), (X(0.250), 0.165, z - 0.268)], 0.06), 0.0145, 10); add_box(mb, K, (0.09, 0.07, 0.05), (X(-0.02), 0.0, z - 0.155), r=0.012)
    # Kopfgehäuse, Schaft, Federtöpfe
    add_box(mb, M["kupplung"], (0.24, 0.43, 0.26), (X(-0.165), 0.0, z), r=0.03); bau.cylinder(mb, M["kupplung"], (X(-0.25), 0, z), (X(-1.32), 0, z - 0.02), 0.085, 20); bau.cylinder(mb, M["kupplung"], (X(-0.55), 0, z), (X(-0.60), 0, z), 0.14, 24)
    for s in (-1, 1):
        bau.cylinder(mb, M["schraube_dunkel"], (X(-0.30), s * 0.15, z - 0.05), (X(-1.05), s * 0.15, z - 0.05), 0.026, 10); bau.tube(mb, M["gummi"], bau.fillet_path([(X(-0.16), s * 0.10, z - 0.13), (X(-0.22), s * 0.13, z - 0.27), (X(-0.60), s * 0.20, z - 0.30), (X(-1.25), s * 0.35, z - 0.18)], 0.10), 0.017, 8)
        for k in (-1, 1): schraube(mb, M["schraube"], np.array([X(0.0), s * 0.212, z + k * 0.118]), np.array([1.0, 0, 0]), r=0.010, h=0.006)
        for k in (0.055, 0.0, -0.055): bau.cylinder(mb, M["schraube"], (X(-0.02), s * 0.230, z + k), (X(-0.02), s * 0.262, z + k), 0.008, 8)
    # Abdeckblech mit vier Ringschrauben
    yb, h = 0.447, z + 0.180
    add_box(mb, M["kupplung_blech"], (0.34, 2 * yb, 0.010), (X(-0.190), 0.0, h), r=0.003); add_box(mb, M["kupplung_blech"], (0.008, 2 * yb - 0.03, 0.035), (X(-0.024), 0.0, h - 0.015), r=0.002)
    for y in (-0.39, -0.13, 0.13, 0.39): bau.tube(mb, M["schraube"], bau.arc_path((X(-0.045), y, h + 0.022), 0.012, 0, 2 * math.pi, 14, "yz"), 0.0035, 6)
    # roter Absperrhahngriff links unten
    bau.tube(mb, M["griff_rot"], bau.fillet_path([(X(-0.12), 0.33, z - 0.17), (X(-0.10), 0.43, z - 0.17), (X(-0.10), 0.44, z - 0.36), (X(-0.11), 0.37, z - 0.36), (X(-0.12), 0.36, z - 0.20)], 0.03), 0.008, 8)
    for s in (-1, 1):
        y = s * 0.365; add_box(me, M["kontaktkasten"], (0.26, 0.190, 0.275), (X(-0.150), y, z - 0.008), r=0.012); add_box(me, M["kontaktkasten"], (0.012, 0.150, 0.17), (X(-0.018), y, z + 0.035), r=0.004)
        c = np.array([[-0.034, 0], [0.034, 0], [0, 0.058]]); d = Polygon(c); e = bau.plane_map((X(-0.0185), y, z - 0.128), (0, 1, 0), (0, 0, 1), (1, 0, 0)); bau.flat_shape(me, M["fuge"], d.buffer(0.004, join_style=1), e); bau.flat_shape(me, M["gelb"], d, e, 0.0008); bau.flat_shape(me, M["fuge"], Polygon([(0.004, 0.045), (-0.008, 0.022), (0.000, 0.022), (-0.004, 0.006), (0.009, 0.028), (0.001, 0.028)]), e, 0.0016)
