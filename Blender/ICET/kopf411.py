"""Kopf des ICE T: GFK-Haut mit Frontscheibe, seitlichem Glasband, Leuchten, Spitzenlicht, zweiteiliger Bugklappe, Kuppelraum mit
Scharfenbergkupplung, Bahnräumer, Wischer. Umrisse (y, z) und (s, z) aus den Pressefotos und der DB-Zeichnung (masse411)."""
import math
import os
import sys
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen411 as FL
import form411 as FO
import masse411 as MA
import bau
from bau import MeshBuilder, add_lathe, add_box, mat4, rrect, smooth_poly
from flaechen411 import laibung, flaeche, XN, region
from kopfhc import schraube

KV = FL.KopfVorn(); KS = {1: FL.KopfSeite(1), -1: FL.KopfSeite(-1)}
YZ, XZ = (1, 2), (0, 2)
GY, GZ = np.arange(-1.5, 1.51, 0.075), np.arange(0.3, 4.0, 0.075)
GX = np.arange(10.4, 14.6, 0.10)
KEIN = np.array([])


def spiegel(pts): h = Polygon(pts).buffer(0); return unary_union([h, shapely.affinity.scale(h, -1, 1, origin=(0, 0))])
def sx(pts): return [(XN - a, b) for a, b in pts]


def rund(p, n=4, ecke=35.0):
    """Geschlossenen Umriss mit Catmull-Rom glätten; Ecken mit mehr als `ecke` Grad bleiben scharf."""
    c = np.asarray(shapely.geometry.polygon.orient(p.simplify(1e-4), 1.0).exterior.coords)[:-1]; m = len(c); d = np.roll(c, -1, 0) - c; w = np.degrees(np.arctan2(d[:, 1], d[:, 0])); k = np.abs((w - np.roll(w, 1) + 180) % 360 - 180) > ecke; t = np.linspace(0, 1, n, endpoint=False)[:, None]; out = []
    for i in range(m):
        a, b = c[i], c[(i + 1) % m]; l = np.linalg.norm(b - a); v0, v1 = c[i - 1], c[(i + 2) % m]; f = lambda q0, q1, q2: (q2 - q0) / max(np.linalg.norm(q2 - q0), 1e-9)
        ta = (b - a) if k[i] else f(v0, a, b) * l; tb = (b - a) if k[(i + 1) % m] else f(a, b, v1) * l; out.append((2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * ta + (-2 * t ** 3 + 3 * t ** 2) * b + (t ** 3 - t ** 2) * tb)
    return Polygon(np.concatenate(out)).buffer(0)
def um(g, s): return g if s > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))
def linie(pts, b): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)
def ring(p): return np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]


def puffer(surf, g, d):
    """Umriss g um d Meter (auf der Fläche gemessen) versetzen; das Maß am Schwerpunkt gilt für die ganze Form (kleine Teile)."""
    c = g.centroid; h = 5e-3; P = surf.surface(np.array([c.x, c.x + h, c.x]), np.array([c.y, c.y, c.y + h])); J = np.stack([(P[1] - P[0]) / h, (P[2] - P[0]) / h], 1); A = np.linalg.cholesky(J.T @ J).T; B = np.linalg.inv(A); k = lambda m, q: shapely.affinity.affine_transform(q, [m[0, 0], m[0, 1], m[1, 0], m[1, 1], 0, 0])
    return k(B, k(A, g).buffer(d, join_style=1 if d > 0 else 2, quad_segs=5))


def versatz(surf, g, d, schritt=0.03):
    """Umriss g Punkt für Punkt um d Meter auf der Fläche versetzen (große Umrisse; d > 0 nach außen)."""
    ab = (1, 2) if isinstance(surf, FL.KopfVorn) else (0, 2); c = bau.densify_ring(np.vstack([ring(g), ring(g)[:1]]), schritt); P = surf.surface(c[:, 0], c[:, 1]); N = FL.n_kopf(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); B = np.cross(T, N); B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-12); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); aus = np.stack([t[:, 1], -t[:, 0]], 1); q = B[:, ab]; B *= np.where(np.einsum("ij,ij->i", q, aus) < 0, -1, 1)[:, None]; Q = P + B * d
    if surf is KV or isinstance(surf, FL.KopfVorn):          # zurück auf die Fläche
        Q = KV.surface(Q[:, 1], Q[:, 2])
    p = Polygon(Q[:, ab]).buffer(0); return max(bau.as_polys(p), key=lambda q: q.area)


# ---------------------------------------------------------------- Umrisse in der Vorderansicht
SCHEIBE = rund(spiegel(MA.SCHEIBE), 3)
SPITZE = smooth_poly(list(spiegel(MA.SPITZE).exterior.coords)[:-1], 0.008, 3)
LICHT, GITTER = Polygon(MA.LICHT).buffer(0), Polygon(MA.GITTER).buffer(0)
LEUCHTE = unary_union([LICHT, GITTER.buffer(1e-4)]).buffer(-0.010, join_style=2).buffer(0.010, join_style=1, quad_segs=4)
KLAPPE = rund(spiegel(MA.KLAPPE), 4)
UNTEN = Polygon(sx(MA.BUG_UNTEN) + [(XN - 6, MA.Z_UK), (XN - 6, -1), (XN - 1.9, -1)]).buffer(0)
S_FUGE = (FO.S_GFK - 0.005, FO.S_GFK + 0.005)
Z_TEIL = 3.20                                          # über dieser Höhe reicht der Kopf bis zum vollen Rohr
_bo = list(map(tuple, FL.glatt(MA.BANDSPITZE_O[1:-1], 4))); BANDK = Polygon(sx([(1.343, 1.9065)] + _bo + [(S_FUGE[0], 2.761), (S_FUGE[0], MA.BAND[0])] + MA.BANDSPITZE_U[-2::-1])).buffer(0)
STREIF = Polygon(sx(MA.STREIFEN_O[:-1] + [(S_FUGE[0], 1.756), (S_FUGE[0], 1.506)] + MA.STREIFEN_U[-2::-1])).buffer(0)
_m = MA.MULDE; MULDE = Polygon(sx([(3.30, _m[3]), (_m[0] + 0.10, _m[3]), (_m[0] + 0.045, _m[3] - 0.008), (_m[0] + 0.012, _m[3] - 0.028), (_m[0], _m[3] - 0.046), (_m[0] + 0.014, _m[3] - 0.066), (_m[0] + 0.05, _m[2] + 0.006), (_m[0] + 0.12, _m[2]), (3.30, _m[2])])).buffer(0).difference(UNTEN)
_h = MA.STUTZEN; LOCH = rrect(_h[0] - _h[2] + 0.003, _h[1] - _h[2], _h[0] + _h[2], _h[1] + _h[2], 0.012, 3)
KLAPPE_A, KLAPPE_I = versatz(KV, KLAPPE, 0.006), versatz(KV, KLAPPE, -0.006)
S_SCHUERZE = 1.700                                     # senkrechte Fuge der Bugschürze


def haut():
    """Kopfnetz mit Zonen: lack, fuge, streifen; Öffnungen fallen weg."""
    H = FL.kopfnetz(); vorn = lambda c, n: c[:, 0] > XN - 3.95
    H.zone(XZ, UNTEN, "weg"); H.zone(XZ, box(XN - 5.3, 0, XN - S_FUGE[1], Z_TEIL), "weg"); H.zone(XZ, box(XN - S_FUGE[1], 0, XN - S_FUGE[0], 5), "fuge", nur=("lack",))
    H.zone(YZ, SCHEIBE, "weg", vorn); H.zone(YZ, SPITZE, "weg", vorn); H.zone(YZ, KLAPPE_A, "weg", vorn)
    for s in (1, -1):
        w = lambda c, n, s=s: c[:, 1] * s > 0.5; H.zone(YZ, um(LEUCHTE, s), "weg", vorn); H.zone(XZ, BANDK, "weg", w); H.zone(XZ, STREIF, "streifen", w, nur=("lack",)); H.zone(XZ, MULDE, "weg", w)
        H.zone(XZ, box(XN - S_SCHUERZE - 0.006, 0, XN - S_SCHUERZE + 0.006, MA.MULDE[2] + 1e-4), "fuge", lambda c, n: c[:, 0] > 0, nur=("lack",)); H.zone(XZ, box(XN - 3.99, 0.9965, XN - 0.655, 0.9995), "fuge", w, nur=("lack",))
    return H


def _px(surf, a, b, off=0.0): return surf.place(np.array([a]), np.array([b]), off)[0], surf.normal(np.array([a]), np.array([b]))[0]


def baue_kopf(mbs, M):
    """Kopf in die MeshBuilder legen: kasten, glas, licht_spitze, licht_schluss, licht_fern."""
    mb, gl = mbs["kasten"], mbs["glas"]; H = haut(); H.bauen(mb, {"lack": M["lack"], "fuge": M["fuge"], "streifen": M["streifen_kopf"]}, FL.n_kopf)
    _scheibe(mb, gl, M); _spitzenlicht(mbs, M); _kuppelraum(mb, M); _pflug(mb, M); _kanten(mb, M)
    for s in (1, -1): _leuchte(mbs, M, s); _band(mb, gl, M, s); _mulde(mb, M, s)
    return H


def _scheibe(mb, gl, M):
    """Eingeklebte Panoramascheibe: dünne graue Dichtung, schwarzer Druckrand, gebogener Steg, darüber getöntes Oberteil."""
    laibung(mb, KV, SCHEIBE, 0.030, M["fuge"], step=0.05); g = versatz(KV, SCHEIBE, -0.012); i = versatz(KV, SCHEIBE, -0.055); flaeche(mb, KV, SCHEIBE.difference(g), M["rahmen_grau"], GY, GZ, off=-0.004)
    st = FL.glatt(MA.SCHEIBE_STEG, 6); L = np.vstack([st[::-1] * [-1, 1], st[1:]]); steg = LineString(L).buffer(0.011, cap_style=2).intersection(g); oben = Polygon(list(map(tuple, L)) + [(1.5, 4), (-1.5, 4)]).buffer(0); flaeche(mb, KV, g.difference(i).difference(steg).difference(oben), M["siebdruck"], GY, GZ, off=-0.003)
    flaeche(mb, KV, steg, M["steg_grau"], GY, GZ, off=-0.0025); flaeche(gl, KV, i.difference(oben).difference(steg), M["glas_front"], GY, GZ, off=-0.003); flaeche(gl, KV, g.intersection(oben).difference(steg), M["glas_oben"], GY, GZ, off=-0.003)


def led_feld(mbs, M, mitte, n, r, rot=True, teilung=0.0215, tiefe=0.020):
    """Runder LED-Strahler: weiße, dazwischen rote Leuchtdioden auf dunkler Platine; n = Achse nach vorn."""
    mb = mbs["kasten"]; R = bau.frame_from_axis(n); T = mat4(R, mitte); add_lathe(mb, M["leuchte_platte"], [(0.0, -tiefe), (r, -tiefe)], 26, T, smooth=False); add_lathe(mb, M["reflektor"], [(r, -tiefe), (r * 1.04, 0.0), (r * 1.10, 0.0), (r * 1.12, -0.03)], 26, T)
    P = [(i * teilung + (j % 2) * teilung / 2, j * teilung * 0.866) for i in range(-6, 7) for j in range(-6, 7)]
    for a, b in P:
        if math.hypot(a, b) < r - teilung * 0.42: add_lathe(mbs["licht_spitze"], M["licht_spitze"], [(0.0, 0.0085), (0.0055, 0.0062), (0.0080, 0.0)], 7, mat4(R, mitte + R @ np.array([a, b, -tiefe])))
        a, b = a + teilung / 2, b + teilung * 0.289
        if rot and math.hypot(a, b) < r - teilung * 0.4: add_lathe(mbs["licht_schluss"], M["licht_schluss"], [(0.0, 0.0050), (0.0036, 0.0035), (0.0048, 0.0)], 6, mat4(R, mitte + R @ np.array([a, b, -tiefe])))


def _leuchte(mbs, M, s):
    """Leuchteneinheit: dunkle Dichtung, heller Druckrand, Scheibe mit feinen hellen Linien, oben Fernlicht, unten LED (weiß/rot); daneben Lüftungsgitter."""
    mb = mbs["kasten"]; U = um(LEUCHTE, s); laibung(mb, KV, U, 0.012, M["fuge"], step=0.04); L, G = um(LICHT, s), um(GITTER, s); la, ga = puffer(KV, L, -0.0080), puffer(KV, G, -0.0080); la = la.intersection(puffer(KV, U, -0.013)); ga = ga.intersection(puffer(KV, U, -0.013)); flaeche(mb, KV, U.difference(unary_union([la, ga])), M["gummi"], GY, GZ, off=-0.0025)
    m = -0.27; kante = lambda d: um(Polygon([(0.3, 1.457 + d + m * (0.3 - 0.532)), (1.0, 1.457 + d + m * (1.0 - 0.532)), (1.0, 2.2), (0.3, 2.2)]), s); li = puffer(KV, la, -0.017).intersection(kante(0.082)); rand = la.difference(li); strich = kante(0.029).difference(kante(0.023)).intersection(la); flaeche(mb, KV, rand.difference(strich), M["leuchte_weiss"], GY, GZ, off=-0.003); flaeche(mb, KV, strich, M["fuge"], GY, GZ, off=-0.003)
    linien = unary_union([box(-2, z - 0.0018, 2, z + 0.0018) for z in np.arange(1.552, 1.87, 0.0243)]).intersection(li); flaeche(mb, KV, linien, M["leuchte_weiss"], KEIN, GZ, off=-0.0030); flaeche(mbs["glas"], KV, li.difference(linien), M["glas_scheinwerfer"], GY, GZ, off=-0.0035)
    # Gehäuse dahinter: Wände waagerecht nach hinten, Rückwand
    c = bau.densify_ring(np.vstack([ring(li), ring(li)[:1]]), 0.05); n = len(c); A = KV.place(c[:, 0], c[:, 1], -0.004); x1 = XN - 0.985; B = A.copy(); B[:, 0] = np.minimum(A[:, 0] - 0.03, x1); mi = np.array([0, li.centroid.x, li.centroid.y]); V = mi - A; V[:, 0] = 0; mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["leuchte_innen"], flip_to=np.concatenate([V, V])); p, t = bau.triangulate_2d(li.buffer(0.002)); mb.add(np.column_stack([np.full(len(p), x1 + 0.001), p]), t.tolist(), M["leuchte_innen"], flip_to=np.tile([1.0, 0, 0], (len(p), 1)))
    ax = np.array([1.0, 0.0, 0.0]); y, z, r = MA.LAMPEN[0]; T = mat4(bau.frame_from_axis(ax), np.array([XN - 0.900, s * y, z])); add_lathe(mb, M["reflektor"], [(0.010, -0.052), (r * 0.45, -0.044), (r * 0.75, -0.027), (r * 0.94, 0.002)], 28, T); add_lathe(mb, M["edelstahl"], [(r * 0.94, 0.002), (r, 0.006), (r * 1.08, 0.003), (r * 1.10, -0.07)], 28, T); add_lathe(mbs["licht_fern"], M["licht_fern"], [(0.0, -0.012), (0.012, -0.018), (0.016, -0.030), (0.012, -0.050)], 14, T)
    y, z, r = MA.LAMPEN[1]; led_feld(mbs, M, np.array([XN - 0.800, s * y, z]), ax, r * 0.94)
    # Lüftungsgitter: heller Rahmen, fünf schwarze Schlitze
    gi = puffer(KV, ga, -0.015); sl = unary_union([box(-2, a, 2, b) for a, b in ((1.541, 1.583), (1.592, 1.633), (1.642, 1.684), (1.692, 1.737), (1.744, 1.800))]).intersection(gi); flaeche(mb, KV, ga.difference(sl), M["leuchte_weiss"], GY, GZ, off=-0.003); laibung(mb, KV, sl, 0.045, M["fuge"], step=0.2, off0=-0.003); flaeche(mb, KV, sl.buffer(0.002), M["nische"], GY, GZ, off=-0.047)


def _spitzenlicht(mbs, M):
    """Oberes Spitzenlicht: langes, flach geneigtes Fenster vor der Dachkante, darin hinten ein quadratischer Strahler."""
    mb = mbs["kasten"]; i = puffer(KV, SPITZE, -0.018); laibung(mb, KV, SPITZE, 0.010, M["fuge"], step=0.08); flaeche(mb, KV, SPITZE.difference(i), M["siebdruck"], GY, GZ, off=-0.002); flaeche(mbs["glas"], KV, i, M["glas_leuchte"], GY, GZ, off=-0.003); a, zu, b, zo = i.bounds; xh = XN - 3.56; q = 0.004
    P = lambda y, z, o=-0.006: KV.place(np.array([y]), np.array([z]), o)[0]; vl, vr = P(b - q, zu + q), P(a + q, zu + q); zd = float(FO.z_oben(3.56, 0.13)) - 0.010
    K = np.array([vl, vr, (xh, a + q, zu), (xh, b - q, zu), (xh, b - q, zd), (xh, a + q, zd)]); mb.add(K, [(0, 1, 2, 3)], M["leuchte_weiss"], flip_to=np.tile([0, 0, 1.0], (6, 1))); mb.add(K, [(3, 2, 5, 4)], M["leuchte_innen"], flip_to=np.tile([1.0, 0, 0], (6, 1))); mb.add(K, [(0, 3, 4)], M["leuchte_weiss"], flip_to=np.tile([0, -1.0, 0], (6, 1))); mb.add(K, [(1, 5, 2)], M["leuchte_weiss"], flip_to=np.tile([0, 1.0, 0], (6, 1)))
    z = 3.632; add_box(mb, M["leuchte_gehaeuse"], (0.10, 0.176, 0.205), (XN - 3.535, 0, z), r=0.008); add_box(mbs["licht_spitze"], M["licht_spitze"], (0.006, 0.112, 0.112), (XN - 3.484, 0, z), r=0.002)
    for k in range(-3, 4): add_box(mb, M["reflektor"], (0.010, 0.0025, 0.130), (XN - 3.480, k * 0.0195, z), r=0.0)
    for k in (-1, 1): add_box(mb, M["edelstahl"], (0.012, 0.012, 0.150), (XN - 3.480, k * 0.072, z), r=0.002); add_box(mb, M["edelstahl"], (0.012, 0.150, 0.012), (XN - 3.480, 0, z + k * 0.072), r=0.002)


# ---------------------------------------------------------------- seitliches Glasband
def kopffenster():
    """Scheiben im Glasband des Kopfes (x, z): Dreieck vorn, zwei Festfenster, Klappfenster."""
    K = MA.KOPFFENSTER; innen = BANDK.buffer(-0.026, join_style=2); st = lambda p, d: [(XN - p[0][0] + d, p[0][1]), (XN - p[1][0] + d, p[1][1])]

    def zwischen(a, b): return Polygon([a[0], a[1], b[1], b[0]])
    lang = lambda p: [(p[0][0] + (p[0][0] - p[1][0]) * 0.4, p[0][1] + (p[0][1] - p[1][1]) * 0.4), (p[1][0] + (p[1][0] - p[0][0]) * 0.4, p[1][1] + (p[1][1] - p[0][1]) * 0.4)]
    a, b = lang(st(K["steg1"], -0.016)), lang(st(K["steg2"], 0.016)); c = lang(st(K["steg2"], -0.016)); k0, k1 = K["klapp"]; d = [(XN - k0 + 0.022, 3.2), (XN - k0 + 0.022, 1.5)]
    A = zwischen(a, b).intersection(innen); B = zwischen(c, d).intersection(innen); C = box(XN - k1, 0, XN - k0, 9).intersection(BANDK.buffer(-0.012, join_style=2)); r = lambda g: max(bau.as_polys(g.buffer(-0.012, join_style=2).buffer(0.012, join_style=1, quad_segs=4)), key=lambda q: q.area); return r(A), r(B), r(C)


def _band(mb, gl, M, s):
    S = KS[s]; A, B, C = kopffenster(); laibung(mb, S, BANDK, 0.012, M["fuge"], step=0.10); g = versatz(S, BANDK, -0.004); Ci = C.buffer(-0.034, join_style=1); fu = BANDK.difference(g); flaeche(mb, S, BANDK.difference(g.buffer(-0.002)), M["fuge"], GX, GZ, off=-0.0105); FL.stufe(mb, S, fu, 0.0085, M["fuge"], GX, GZ, off0=-0.002); flaeche(mb, S, g.difference(unary_union([A, B, C])), M["band"], GX, GZ, off=-0.002)
    for f in (A, B, Ci): flaeche(gl, S, f, M["glas_fst"], GX, GZ, off=-0.0025); flaeche(gl, S, f, M["glas_klar"], GX, GZ, off=-0.030, innen=True)
    for f in (A, B): FL.stufe(mb, S, f, 0.050, M["rahmen"], GX, GZ, off0=-0.002)
    k = C.difference(C.buffer(-0.006, join_style=1)); flaeche(mb, S, k, M["fuge"], GX, GZ, off=-0.004); FL.stufe(mb, S, k, 0.005, M["fuge"], GX, GZ, off0=0.001); FL.stufe(mb, S, C.buffer(-0.022, join_style=1), 0.002, M["rahmen_grau"], GX, GZ, off0=0.001); flaeche(mb, S, C.buffer(-0.006, join_style=1).difference(C.buffer(-0.022, join_style=1)), M["rahmen_grau"], GX, GZ, off=0.001); flaeche(mb, S, C.buffer(-0.022, join_style=1).difference(Ci), M["rahmen"], GX, GZ, off=-0.001); FL.stufe(mb, S, Ci, 0.050, M["rahmen"], GX, GZ, off0=-0.001)


def _mulde(mb, M, s):
    """Hohlkehle unter der Kastenkante: oben tief, unten und vorn auslaufend; Verschlusskappen."""
    S = KS[s]; x = XN - np.concatenate([np.linspace(MA.MULDE[0], 0.90, 9), np.linspace(0.90, 3.20, 24)[1:]]); v = np.linspace(0, 1, 9); lo, hi = [], []
    for q in x:
        t = MULDE.intersection(LineString([(q, 0.5), (q, 1.2)])); lo.append(t.bounds[1] if not t.is_empty else np.nan); hi.append(t.bounds[3] if not t.is_empty else np.nan)
    lo, hi = np.array(lo), np.array(hi); k = np.isfinite(lo); lo[~k], hi[~k] = 0.927, 0.927; e = np.array([UNTEN.contains(Point(q, h - 1e-3)) for q, h in zip(x, hi)]); k |= x == x[0]; x, lo, hi = x[k & ~e], lo[k & ~e], hi[k & ~e]
    X, V = np.meshgrid(x, v, indexing="ij"); Z = lo[:, None] + (hi - lo)[:, None] * V; tief = 0.030 * np.clip((XN - X - MA.MULDE[0]) / 0.30, 0, 1) ** 0.6 * np.sin(np.clip(V, 0, 1) * math.pi / 2) ** 1.5; P = S.place(X.ravel(), Z.ravel(), -tief.ravel()); a, b = X.shape; I = np.arange(a * b).reshape(a, b); G = P.reshape(a, b, 3); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = np.cross(du, dv); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-12); N *= np.where(N[..., 1:2] * s < 0, -1, 1); N[0] = S.normal(X[0], Z[0])
    F = [(I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]) for i in range(a - 1) for j in range(b - 1)]; mb.add(P, F, M["lack"], normals=N.reshape(-1, 3), flip_to=N.reshape(-1, 3)); A, B = S.surface(x, hi), G[:, -1]; mb.add(np.concatenate([A, B]), [(i, i + 1, a + i + 1, a + i) for i in range(a - 1)], M["fuge"], flip_to=np.tile([0, 0, -1.0], (2 * a, 1)))
    for sk, z in [(q, 1.053) for q in (0.738, 1.171, 1.605)] + [(q, 0.948) for q in (1.800, 2.280, 2.740)]:
        o = 0.0 if z > 1 else -0.020; p, n = _px(S, XN - sk, z, o); T = mat4(bau.frame_from_axis(n), p); add_lathe(mb, M["fuge"], [(0.0135, 0.0012), (0.0165, 0.0012)], 18, T, smooth=False); add_lathe(mb, M["schraube"], [(0.0065, 0.0018), (0.0125, 0.0016), (0.0135, 0.0)], 18, T); add_lathe(mb, M["fuge"], [(0.0, 0.0012), (0.0065, 0.0016)], 6, T, smooth=False)


def _kanten(mb, M):
    """Unterkanten des Kopfes 45 mm nach innen gekantet; Fugenflanken an der Bugklappe."""
    for s in (1, -1):
        S = KS[s]; q = np.array(sx(MA.BUG_UNTEN[1:]) + [(XN - 3.6, MA.Z_UK), (XN - FO.S_GFK, MA.Z_UK)]); q = bau.densify_ring(np.vstack([q, q[-1:]]), 0.10); q = q[np.concatenate([[True], np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6])]; A = S.surface(q[:, 0], q[:, 1]); B = A - S.normal(q[:, 0], q[:, 1]) * 0.045; n = len(q); mb.add(np.concatenate([A, B]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack"], flip_to=np.tile([-1.0, 0, -1.0], (2 * n, 1)))
    # Abschluss der Bugschürze unten hinter dem Räumer (waagerechter Boden)
    laibung(mb, KV, KLAPPE_A, 0.030, M["fuge"], step=0.04)


# ---------------------------------------------------------------- Bugklappe und Kuppelraum
def klappenhaelfte(M, s):
    """Eine Hälfte der Bugklappe (s = +1 links) in Wagenkoordinaten: Außenhaut, Innenseite, Kanten."""
    mb = MeshBuilder(); g = KLAPPE_I.intersection(box(0.0025, 0, 3, 3) if s > 0 else box(-3, 0, -0.0025, 3)); H = FL.kopfnetz(); H.zone(YZ, g.difference(LOCH) if s > 0 else g, "klappe", lambda c, n: c[:, 0] > XN - 1.2); H.bauen(mb, {"klappe": M["lack"]}, FL.n_kopf); fein = np.arange(-1.0, 1.01, 0.05); flaeche(mb, KV, g.difference(LOCH) if s > 0 else g, M["klappe_innen"], fein, np.arange(.4, 1.6, .05), off=-0.026, innen=True)
    c = bau.densify_ring(np.vstack([ring(g), ring(g)[:1]]), 0.04); n = len(c); A = KV.surface(c[:, 0], c[:, 1]); N = FL.n_kopf(A); B = A - N * 0.026; t = np.roll(c, -1, 0) - np.roll(c, 1, 0); V = np.column_stack([0 * t[:, 0], t[:, 1], -t[:, 0]]); mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["gummi"], flip_to=np.concatenate([V, V]))
    if s > 0: laibung(mb, KV, LOCH, 0.026, M["fuge"], step=0.05)
    return mb


def _hoehenlinie(s, n=60):
    """Querschnitt (y >= 0, z) des Kopfes bei s."""
    th = np.radians(np.linspace(-90, 90, n)); ph = FO.nullstelle(lambda p: FO.S_pol(p, th) - s, np.zeros(n), np.full(n, math.pi / 2)); ph = np.where(FO.S_pol(np.full(n, math.pi / 2), th) < s, math.pi / 2, ph); r = FO.abstand(ph, th); return np.stack([r * np.cos(th), FO.ZC + r * np.sin(th)], 1)


S_RAUM = 1.98                                          # Rückwand des Kuppelraums


def _kuppelraum(mb, M):
    """Dunkler Raum hinter der Klappe, begrenzt von der Kopfschale, einer Decke bei z = 1,52 m und einer Rückwand."""
    h = _hoehenlinie(S_RAUM); U = Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0); zd = 1.520; g = U.intersection(box(-2, 0, 2, zd)).difference(KLAPPE_A); flaeche(mb, KV, g, M["nische"], np.arange(-1.4, 1.41, .12), np.arange(.3, 1.6, .12), off=-0.030, innen=True)
    p, t = bau.triangulate_2d(U.buffer(-0.03).intersection(box(-2, 0, 2, zd))); mb.add(np.column_stack([np.full(len(p), XN - S_RAUM), p]), t.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(p), 1)))
    y = np.linspace(-0.95, 0.95, 21); x = XN - FO.s_vorn(y, np.full(21, zd)) - 0.03; P = np.concatenate([np.column_stack([x, y, np.full(21, zd - .001)]), np.column_stack([np.full(21, XN - S_RAUM), y, np.full(21, zd - .001)])]); mb.add(P, [(i, i + 1, 22 + i, 21 + i) for i in range(20)], M["nische"], flip_to=np.tile([0, 0, -1.0], (42, 1)))
    for s in (1, -1):          # Verriegelung: graue Zylinder mit Warndreieck, Lochblech (Foto DB176792)
        bau.cylinder(mb, M["drehgestell_grau"], (XN - 1.90, s * 0.55, 1.18), (XN - 1.35, s * 0.55, 1.18), 0.070, 18); add_box(mb, M["kontaktkasten"], (0.10, 0.20, 0.22), (XN - 1.90, s * 0.55, 1.18), r=0.01); T = bau.plane_map((XN - 1.348, s * 0.55, 1.175), (0, 1, 0), (0, 0, 1), (1, 0, 0)); bau.extrude_2d(mb, M["gelb"], Polygon([(-0.045, -0.035), (0.045, -0.035), (0, 0.043)]), 0.002, T)
    add_box(mb, M["drehgestell_grau"], (0.02, 0.62, 0.20), (XN - 1.93, 0, 1.36), r=0.004)
    for i in range(9):
        for j in range(3): add_lathe(mb, M["nische"], [(0.0, 0.0008), (0.012, 0.0008)], 8, mat4(bau.rot_y(math.pi / 2), (XN - 1.92, -0.24 + 0.06 * i, 1.31 + 0.05 * j)), smooth=False)


def _pflug(mb, M):
    """Bahnräumer: durchgehende graue Schürzenplatte unter dem Bug, seitlich nach hinten gezogen, davor die Schienenräumer am Drehgestell."""
    s0, s1, zu, zo = MA.PFLUG; b = 0.850; V = np.array([(s1, b), (1.60, b), (1.05, b - 0.004), (0.86, b - 0.035), (0.765, b - 0.110), (s0 + 0.030, b - 0.250), (s0 + 0.006, 0.30), (s0, 0.0)]); P = FL.glatt(V, 4); K = np.vstack([P, P[-2::-1] * [1, -1]]); n = len(K); d = np.gradient(K, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; aus = np.stack([d[:, 1], -d[:, 0]], 1); aus *= np.where(np.einsum("ij,ij->i", aus, K - [1.6, 0]) < 0, -1, 1)[:, None]
    zob = np.interp(K[:, 0], [0.69, 1.0, 1.6, 2.22], [0.520, 0.500, 0.470, 0.430]); A = lambda o, z: np.column_stack([XN - (K[:, 0] + aus[:, 0] * o), K[:, 1] + aus[:, 1] * o, z]); R = [A(-0.012, zob), A(0.0, zob), A(0.0, np.full(n, zu + 0.018)), A(-0.018, np.full(n, zu)), A(-0.030, np.full(n, zu)), A(-0.030, zob)]
    for i in range(len(R) - 1): c = (R[i] + R[i + 1]) / 2; q = [(0, 1.0), (1, 0.1), (1, -1.0), (0, -1.0), (-1, 0)][i]; N = np.column_stack([-aus[:, 0] * q[0], aus[:, 1] * q[0], np.full(n, q[1] * 1.0)]); mb.add(np.concatenate([R[i], R[i + 1]]), [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], M["pflug"], flip_to=np.concatenate([N, N]))
    for y in (-0.42, 0.42): add_box(mb, M["schott"], (0.75, 0.05, 0.12), (XN - 1.20, y, 0.50), r=0.01)
    add_box(mb, M["schott"], (1.35, 1.40, 0.012), (XN - 1.52, 0, 0.470), r=0.0)


# ====================================================================== Wischer
WISCH_WINKEL = 82.0
W_ACHSEN = ((-0.040, 2.050), (0.028, 2.062))


def baue_wischer(M):
    """Parallelogrammwischer mit gebogenen Armen (Foto DB164680): Bock unter der Scheibe, Blatt schräg rechts. Liste (Name, Netz, Drehpunkt, Achse)."""
    out = []; ax = _px(KV, 0.0, 2.35)[1]; wege = (np.array([W_ACHSEN[0], (0.069, 2.135), (0.190, 2.178), (0.290, 2.200), (0.407, 2.251), (0.483, 2.290), (0.536, 2.356), (0.550, 2.421), (0.562, 2.492)]), np.array([W_ACHSEN[1], (0.140, 2.112), (0.290, 2.161), (0.408, 2.222), (0.494, 2.264), (0.556, 2.332), (0.577, 2.421), (0.598, 2.496)]))
    for nm, q, r in (("Arm1", wege[1], 0.0125), ("Arm2", wege[0], 0.0100)):
        mb = MeshBuilder(); q = FL.glatt(q, 4); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); d /= d[-1]; off = np.interp(d, [0, 0.10, 0.35, 0.8, 1.0], [0.048, 0.060, 0.062, 0.058, 0.050]); P = KV.place(q[:, 0], q[:, 1], off); bau.tube(mb, M["gummi"], P, r, 8); k = int(0.24 * len(q)); b = P[:k + 1]; bau.tube(mb, M["schraube_dunkel"], b, 0.021, 6)
        p, n = _px(KV, *q[0], 0.0); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.080), (0.014, 0.078), (0.024, 0.066), (0.026, 0.0)], 16, mat4(bau.frame_from_axis(n), p)); add_lathe(mb, M["schraube"], [(0.0, 0.088), (0.009, 0.086), (0.010, 0.078)], 10, mat4(bau.frame_from_axis(n), p)); mb.localize(p); out.append((nm, mb, p, ax))
    mb = MeshBuilder(); q = FL.glatt([(0.446, 2.118), (0.481, 2.222), (0.536, 2.421), (0.574, 2.545), (0.612, 2.670), (0.664, 2.801)], 5); B = KV.place(q[:, 0], q[:, 1], 0.028); G = KV.place(q[:, 0], q[:, 1], 0.007); bau.tube(mb, M["gummi"], B, 0.0060, 6); bau.tube(mb, M["fuge"], G, 0.0040, 6)
    for f in (0.03, 0.2, 0.4, 0.6, 0.8, 0.97): i = int(f * (len(q) - 1)); bau.tube(mb, M["gummi"], np.array([B[i], G[i]]), 0.0065, 6)
    g = KV.place(np.array([0.545, 0.580, 0.612]), np.array([2.488, 2.500, 2.512]), 0.052); bau.tube(mb, M["schraube_dunkel"], g, 0.013, 8); m = KV.place(np.array([0.572, 0.563]), np.array([2.500, 2.500]), np.array([0.052, 0.028])); bau.tube(mb, M["schraube_dunkel"], m, 0.012, 8); u = KV.place(np.array([0.520, 0.560, 0.600]), np.array([2.380, 2.500, 2.620]), np.array([0.034, 0.050, 0.034])); bau.tube(mb, M["gummi"], u, 0.010, 8)
    for a, b in ((0.545, 2.488), (0.612, 2.512)): p, n = _px(KV, a, b, 0.055); add_lathe(mb, M["schraube"], [(0.0, 0.016), (0.010, 0.015), (0.012, 0.0)], 12, mat4(bau.frame_from_axis(n), p))
    p = _px(KV, 0.598, 2.496, 0.052)[0]; mb.localize(p); out.append(("Blatt", mb, p, ax)); return out


def wischerbock(mb, M):
    """Fester Lagerbock unter der Scheibe."""
    a, b = np.array(W_ACHSEN[0]), np.array(W_ACHSEN[1]); m = (a + b) / 2; p, n = _px(KV, m[0], m[1], 0.012); u = np.array([0, 1.0, 0]); v = np.cross(n, u); v /= np.linalg.norm(v); add_box(mb, M["schraube_dunkel"], (0.150, 0.075, 0.030), p, r=0.010, rot=np.column_stack([u, v, n]))


# ====================================================================== Kupplung
def baue_kupplung(mb, me, M):
    """Scharfenbergkupplung Typ 10 (Stirnfläche bei s = 0, ausgefahren) aus dem Talent-2-Baukasten, dazu das lange Führungshorn."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../Talent2"); p in sys.path or sys.path.append(p); import kopf442 as K2, masse442 as M2
    alt = K2.XV, M2.Z_KUPPLUNG; K2.XV, M2.Z_KUPPLUNG = XN, Z_KUPPLUNG
    try: K2.baue_kupplung(mb, me, M, horn=False)
    finally: K2.XV, M2.Z_KUPPLUNG = alt
    fuehrungshorn(mb, M)


Z_KUPPLUNG = 1.025
KLAPPE_WEG = [(0.0, 0.0, 0.0), (0.0, -0.05, 0.0), (4.0, -0.10, 0.05), (8.0, -0.15, 0.10), (52.0, -0.85, 0.80)]          # Bahn der linken Klappenhälfte um (XN, 0): Drehwinkel, Weg x, Weg y (rechnerisch ohne Berührung)
EINFAHREN = 0.420                                      # Weg der Kupplung beim Einfahren


def fuehrungshorn(mb, M):
    """Langes Führungshorn der Kupplung (ausgefahrene Lage); eingefahren schaut seine Spitze durch die Öffnung der Bugklappe."""
    e = EINFAHREN; bau.tube(mb, M["edelstahl"], bau.fillet_path([(XN - 0.050, 0.010, Z_KUPPLUNG - 0.140), (XN + 0.060, 0.012, Z_KUPPLUNG - 0.128), (XN - 0.06 + e, 0.066, 0.812), (XN + 0.095 + e, 0.112, 0.700)], 0.10, 6), 0.0145, 10)
