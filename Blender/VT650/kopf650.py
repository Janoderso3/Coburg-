"""Kopf des VT 650: Haut mit gelbgrünem Frontfeld, Frontscheibe, Leuchten, Lüftungsgitter, Kuppelnische mit Schraubenkupplung,
Puffer, Bremsschläuche, Schürzen, Seitenfenster und Spiegel. Gebaut für das Ende bei +x; Umrisse aus der Stirnzeichnung (y, z)."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen650 as FL
import bau
import masse650 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, smooth_poly, tube
from flaechen650 import FORM, flaeche, laibung, glatt
from kopfhc import schraube
from wagen import region, rand_innen

KV = FL.KopfVorn()
KS = {s: FL.KopfSeite(s) for s in (1, -1)}
YZ, XZ = (1, 2), (0, 2)
GA = np.unique(np.concatenate([np.linspace(-1.3, 1.3, 27)])); GZ = np.arange(0.3, 3.6, 0.06)
GX = np.concatenate([np.arange(10.6, 11.7, 0.10), np.arange(11.7, 12.2, 0.03)])
KEIN = np.array([])


def spiegel(pts): return Polygon(list(pts) + [(-a, b) for a, b in list(pts)[::-1]]).buffer(0)


def um(g, s): return g if s > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))


def linie(pts, b): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


# ------------------------------------------------------------------ Umrisse in der Stirnansicht
def _scheibe():
    p = MA.SCHEIBE; oben = [tuple(q) for q in glatt([(-0.392, 3.428)] + p[:3:-1] + [(1.1700, 3.3745)], 5)[5:]]; return spiegel(p[:3] + [(1.1945, 3.364)] + oben[::-1])


def _front():
    """Gelbgrünes Feld: seitlich bis zur Kopfkante, oben 7 cm über die Scheibe, unten bis zur Nische; Ecken gerundet."""
    z = np.linspace(1.10, 3.52, 60); seite = [(float(FORM.b_kante(q)) - 0.004, q) for q in z]; t = np.linspace(1.25, 0, 14); oben = [(a, float(np.interp(a, [0, 0.392, 0.587, 0.98, 1.19, 1.30], [3.437, 3.428, 3.419, 3.391, 3.366, 3.350])) + 0.071) for a in t]
    g = spiegel([(0, 0.9), (1.05, 0.9)] + seite + [(1.29, 3.9), (0, 3.9)]).intersection(spiegel([(0, 0.9), (1.4, 0.9), (1.4, 3.42)] + oben)).intersection(box(-2, MA.FRONT_U, 2, 4)); return g.buffer(-MA.FRONT_R, quad_segs=8).buffer(MA.FRONT_R, quad_segs=8)


SCHEIBE, FRONT = _scheibe(), _front()
SICHT = smooth_poly([(-MA.SICHT[0][0], MA.SICHT[0][1]), (MA.SICHT[0][0], MA.SICHT[0][1]), MA.SICHT[1], (-MA.SICHT[1][0], MA.SICHT[1][1])], 0.018, 4)
SPITZE_F = rrect(-0.090, 3.215, 0.090, 3.403, 0.020, 4)
_n = MA.NISCHE; NISCHE = rrect(-_n[0], 0.30, _n[0], _n[2], _n[3], 6)
_g = MA.GITTER_V; GITTER = rrect(_g[0], _g[2], _g[1], _g[3], 0.006, 3)
FENSTER = smooth_poly(MA.FST_FENSTER, 0.010, 3)
_l = MA.LAMPE; _f = MA.FERN


def _lampenform():
    """Schwarze Fassung: Ring der runden Leuchte, darunter der Rahmen des Scheinwerfers, dazwischen der Hals (y >= 0)."""
    m = (_f[0] + _f[1]) / 2; return unary_union([Point(_l[0], _l[1]).buffer(_l[2], quad_segs=14), rrect(_f[0] - 0.006, _f[2] - 0.006, _f[1] + 0.006, _f[3] + 0.006, 0.018, 4), Polygon([(m - 0.066, 1.500), (m + 0.066, 1.500), (m + 0.046, 1.545), (m - 0.046, 1.545)])]).buffer(0.008).buffer(-0.008)


LAMPE = _lampenform()


def haut():
    """Kopfnetz in Zonen: grau, gruen; Öffnungen fallen weg."""
    H = FL.kopfnetz(); vorn = lambda c, n: (c[:, 0] > 10.95) & (n[:, 0] > 0.12); H.zone(YZ, FRONT, "gruen", vorn); H.zone(YZ, SCHEIBE, "weg", vorn); H.zone(YZ, NISCHE, "weg", vorn); H.zone(YZ, GITTER, "weg", vorn)
    for s in (1, -1): H.zone(YZ, um(LAMPE.buffer(-0.004), s), "weg", vorn); H.zone(XZ, FENSTER, "weg", lambda c, n, s=s: c[:, 1] * s > 0.8)
    return H


def px(surf, a, b, off=0.0): return surf.place(np.array([a]), np.array([b]), off)[0], surf.normal(np.array([a]), np.array([b]))[0]


def wulst(mb, surf, geom, b, h, mat, n=3, step=0.03, off=0.0):
    """Gerundeter Rand auf der Haut: steigt von der Kante des Umrisses (off) auf der Breite b nach innen um h an."""
    for p in bau.as_polys(geom):
        for k, r in enumerate([p.exterior] + list(p.interiors)):
            c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(Polygon(r), 1.0).exterior.coords), step); m = len(c); d = np.roll(c, -1, 0) - np.roll(c, 1, 0); d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-9); e = np.stack([-d[:, 1], d[:, 0]], 1) * (1 if k == 0 else -1); N0 = surf.normal(c[:, 0], c[:, 1]); q = surf.surface(c[:, 0] - e[:, 0] * 1e-3, c[:, 1] - e[:, 1] * 1e-3) - surf.surface(c[:, 0], c[:, 1]); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); P, N = [], []
            for t in np.linspace(0, math.pi / 2, n + 1): a = b * (1 - math.cos(t)); P.append(surf.place(c[:, 0] + e[:, 0] * a, c[:, 1] + e[:, 1] * a, off + h * math.sin(t))); N.append(q * math.cos(t) + N0 * math.sin(t))
            N = np.concatenate(N); mb.add(np.concatenate(P), [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)], mat, normals=N, flip_to=N)


# ------------------------------------------------------------------ Kopf zusammensetzen
def baue_kopf(mbs, M, sch=None):
    """Alle festen Teile des Kopfes in die MeshBuilder legen (kasten, glas, licht_spitze, licht_schluss, licht_fern, schild)."""
    mb = mbs["kasten"]; H = haut(); H.bauen(mb, {"grau": M["grau"], "lack": M["grau"], "gruen": M["gruen"]}, FORM.normale); _scheibe_teile(mbs, M); _spitzenlicht(mbs, M); _gitter(mb, M); _nische(mb, M); _frontschuerze(mb, M); _schlaeuche(mb, M)
    for s in (1, -1): _leuchte(mbs, M, s); _puffer(mb, M, s); _seitenfenster(mbs, M, s); _seitenkleinteile(mb, M, s); _kopfschuerze(mb, M, s)
    return H


def _scheibe_teile(mbs, M):
    mb, gl = mbs["kasten"], mbs["glas"]; laibung(mb, KV, SCHEIBE, 0.030, M["gummi"], step=0.05); g = SCHEIBE.buffer(-0.007, join_style=1); flaeche(mb, KV, SCHEIBE.difference(g.buffer(-0.012)), M["gummi"], GA, GZ, off=-0.007); offen = unary_union([SICHT, SPITZE_F])
    flaeche(mb, KV, g.difference(offen), M["siebdruck"], GA, GZ, off=-0.002); flaeche(gl, KV, SICHT, M["glas_front"], GA, GZ, off=-0.002); flaeche(gl, KV, SPITZE_F, M["glas_leuchte"], GA, GZ, off=-0.002)
    flaeche(mb, KV, SCHEIBE.buffer(0.045).difference(SICHT.buffer(0.008)), M["fuge"], GA, GZ, off=-0.045, innen=True); laibung(mb, KV, SICHT.buffer(0.010), 0.040, M["fuge"], step=0.10, off0=-0.005)          # Rahmen von innen


def _spitzenlicht(mbs, M):
    """Oberes Spitzenlicht: rundes Glas im hellgrauen Gehäuse hinter der Scheibe, Achse waagerecht nach vorn."""
    mb = mbs["kasten"]; z, r = MA.SPITZE; x = float(FORM.x_vorn(0.0, 3.215)) - 0.150; laibung(mb, KV, SPITZE_F, 0.022, M["leuchte_dunkel"], step=0.05, off0=-0.004); P = KV.place(*np.asarray(SPITZE_F.buffer(0.001).exterior.coords)[:-1].T, -0.024); n = len(P); Q = P.copy(); Q[:, 0] = x; c = np.array([0, 0, z])
    mb.add(np.concatenate([P, Q]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["leiste_hell"] if "leiste_hell" in M else M["innen_grau"], flip_to=np.concatenate([c - P, c - Q]) * [0, 1, 1]); T = mat4(rot_y(math.pi / 2), (x, 0, z)); extrude_2d(mb, M["innen_grau"], SPITZE_F.buffer(0.002).difference(Point(0, z).buffer(r)), 0.004, plane_map((x - 0.001, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    add_lathe(mb, M["schraube"], [(r - 0.006, 0.006), (r - 0.002, 0.011), (r + 0.003, 0.010), (r + 0.004, 0.0)], 30, T); add_lathe(mb, M["reflektor"], [(0.010, -0.050), (r * 0.5, -0.040), (r * 0.8, -0.020), (r - 0.005, 0.004)], 28, T); add_lathe(mbs["licht_spitze"], M["licht_spitze"], [(0.0, -0.010), (0.024, -0.014), (0.036, -0.026), (0.036, -0.046)], 18, T)
    add_lathe(mbs["glas"], M["glas_leuchte"], [(0.0, 0.014), (r * 0.5, 0.012), (r - 0.006, 0.005)], 24, T)


def _leuchte(mbs, M, s):
    """Runde Signalleuchte (weiß und rot hinter klarem Glas) und rechteckiger Scheinwerfer in gemeinsamer schwarzer Fassung."""
    mb, gl = mbs["kasten"], mbs["glas"]; y, z, ra, r = MA.LAMPE; g = um(LAMPE, s); rund = Point(s * y, z).buffer(r + 0.004, quad_segs=12); a, b, c, d = MA.FERN; eck = um(rrect(a + 0.010, c + 0.010, b - 0.010, d - 0.010, 0.010, 3), s); rest = g.difference(unary_union([rund, eck]))
    kern = g.buffer(-0.010, join_style=1); wulst(mb, KV, g, 0.010, 0.012, M["rahmen"], step=0.02); flaeche(mb, KV, kern.difference(unary_union([rund.buffer(0.010), eck.buffer(0.005)])), M["rahmen"], KEIN, KEIN, off=0.012); wulst(mb, KV, g.difference(rund), 0.014, 0.010, M["rahmen"], step=0.02) if False else None
    for q, t, w in ((rund, 0.030, 0.010), (eck, 0.034, 0.005)):          # Trichter vom Rahmen zum Glas
        ca = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(q.buffer(w), 1.0).exterior.coords), 0.02); n = len(ca); p0 = np.array(q.centroid.coords[0]); cb = np.array([np.asarray(q.exterior.interpolate(q.exterior.project(Point(*v))).coords[0]) for v in ca]); A, B = KV.place(ca[:, 0], ca[:, 1], 0.012), KV.place(cb[:, 0], cb[:, 1], -0.004); C = KV.place(cb[:, 0], cb[:, 1], -t - 0.02); m = KV.place(np.array([p0[0]]), np.array([p0[1]]), 0.0)[0]
        mb.add(np.concatenate([A, B, C]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)], M["rahmen"], flip_to=np.concatenate([m - A + [0.05, 0, 0], m - B, m - C]) * [0.4, 1, 1])
    # runde Leuchte: Glas leicht gewölbt, dahinter weißer Strahler in der Mitte, roter Leuchtdiodenring außen
    p, n = px(KV, s * y, z); R = frame_from_axis(n); T = mat4(R, p); add_lathe(gl, M["glas_leuchte"], [(0.0, 0.010), (r * 0.5, 0.0075), (r * 0.85, 0.001), (r + 0.002, -0.006)], 32, T); add_lathe(mb, M["reflektor"], [(0.034, -0.040), (0.040, -0.034), (r + 0.003, -0.016)], 32, T); add_lathe(mb, M["leuchte_dunkel"], [(0.0, -0.046), (0.036, -0.046), (0.036, -0.040)], 20, T, smooth=False)
    add_lathe(mbs["licht_spitze"], M["licht_spitze"], [(0.0, -0.022), (0.018, -0.026), (0.031, -0.040)], 20, T)
    for ring, k in ((0.0500, 14), (0.0645, 18), (0.0780, 22)):
        for i in range(k): w = 2 * math.pi * (i + 0.5 * (k % 4 == 2)) / k; q = p + R @ np.array([ring * math.cos(w), ring * math.sin(w), -0.034 + (ring - 0.04) * 0.40]); add_lathe(mbs["licht_schluss"], M["licht_schluss"], [(0.0, 0.0060), (0.0042, 0.0042), (0.0056, 0.0)], 7, mat4(R, q))
    for w in np.radians([45, 135, 225, 315]): schraube(mb, M["schraube_dunkel"], KV.place(np.array([s * y + (r + 0.017) * math.cos(w)]), np.array([z + (r + 0.017) * math.sin(w)]), 0.0115)[0], n, 0.0042, 0.0015)
    # Scheinwerfer: Reflektorwanne mit Halogenlampe, geriffeltes Glas
    y1, z1 = s * (a + b) / 2, (c + d) / 2; p, n = px(KV, y1, z1); ex = np.array([0.0, 1.0, 0.0]) - n * n[1]; ex /= np.linalg.norm(ex); ey = np.cross(n, ex); w, h = (b - a) / 2 - 0.010, (d - c) / 2 - 0.010; k = 7; u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(-1, 1, k), indexing="ij"); t = -0.052 * (1 - np.maximum(abs(u) ** 2.4, abs(v) ** 2.4)) - 0.006
    P = (p + ex * (u * w)[..., None] + ey * (v * h)[..., None] + n * t[..., None]).reshape(-1, 3); mb.add(P, [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(10) for j in range(k - 1)], M["reflektor"], flip_to=np.tile(n, (len(P), 1))); cylinder(mbs["licht_fern"], M["licht_fern"], p - ex * 0.028 - n * 0.030, p + ex * 0.028 - n * 0.030, 0.0105, 10); add_box(mb, M["schraube"], (0.034, 0.030, 0.004), p - n * 0.016, r=0.0015, rot=np.column_stack([ex, ey, n]), seg=1); flaeche(gl, KV, eck, M["glas_leuchte"], KEIN, KEIN, off=0.001)


def _gitter(mb, M):
    """Aufgeschraubtes Lüftungsgitter, zwei Felder mit je sechs Schlitzen, in Wagenfarbe."""
    y0, y1, z0, z1 = MA.GITTER_V; laibung(mb, KV, GITTER, 0.05, M["lack_innen"], step=0.08); flaeche(mb, KV, GITTER, M["nische"], KEIN, KEIN, off=-0.045); m = (y0 + y1) / 2 + 0.012; feld = [(y0 + 0.058, m - 0.010), (m + 0.010, y1 - 0.030)]; zs = np.linspace(z0 + 0.026, z1 - 0.026, 7); schl = [rrect(a, zs[i] + 0.0045, b, zs[i + 1] - 0.0045, 0.003, 2) for a, b in feld for i in range(6)]
    platte = GITTER.buffer(0.006, join_style=1).difference(unary_union(schl)); flaeche(mb, KV, platte, M["gruen"], KEIN, KEIN, off=0.004); laibung(mb, KV, unary_union(schl), 0.012, M["gruen"], step=0.2, off0=0.004); wulst(mb, KV, GITTER.buffer(0.010, join_style=1), 0.004, 0.004, M["gruen"], n=1, step=0.2)
    for a, b in feld:          # Lamellen stehen schräg nach unten
        for i in range(6): P = [KV.place(np.array([a - 0.002, b + 0.002]), np.array([q, q]), o) for q, o in ((zs[i + 1] - 0.004, 0.002), (zs[i] + 0.004, -0.020))]; P = np.concatenate(P); mb.add(P, [(0, 1, 3, 2)], M["gruen"], flip_to=np.tile([1.0, 0, 0.5], (4, 1)))
    for z in np.linspace(z0 + 0.012, z1 - 0.012, 6): schraube(mb, M["schraube_dunkel"], *px(KV, y0 + 0.030, z, 0.004), 0.0045, 0.002)
    for z in (z0 + 0.008, z1 - 0.008): schraube(mb, M["schraube_dunkel"], *px(KV, y1 - 0.014, z, 0.004), 0.0045, 0.002)


# ------------------------------------------------------------------ Kuppelnische, Puffer, Kupplung
X_BOHLE = 12.020                                       # vordere Fläche der Pufferbohle in der Nische


def _nische(mb, M):
    """Dunkle Nische mit Pufferbohle, Trägern, Leitungen, Signalhörnern und Zughakenführung."""
    b, zu, zo, r = MA.NISCHE; rand = np.array([q for q in np.asarray(shapely.geometry.polygon.orient(rrect(-b, 0.30, b, zo, r, 6), 1.0).exterior.coords)[:-1] if q[1] > 0.32]); rand = np.concatenate([rand[np.argsort(-np.arctan2(rand[:, 1] - 0.9, rand[:, 0]))]]) if False else np.array([(b, zu)] + [(b - r + r * math.cos(t), zo - r + r * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)] + [(q, zo) for q in np.linspace(b - r, -b + r, 14)[1:-1]] + [(-b + r - r * math.sin(t), zo - r + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 8)] + [(-b, zu)])
    P = KV.surface(rand[:, 0], rand[:, 1]); H = P.copy(); H[:, 0] = 11.45; n = len(P); m = np.array([0, 0, 1.0]); A = np.concatenate([P, H]); d = m - A; d[:, 0] = 0; mb.add(A, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack_innen"], flip_to=d)
    D, G, K = M["nische"], M["unterflur_dunkel"], M["kupplung"]; extrude_2d(mb, D, Polygon([(-1.020, 0.350), (1.020, 0.350), (1.180, 0.560), (1.250, 0.800), (1.250, 1.450), (-1.250, 1.450), (-1.250, 0.800), (-1.180, 0.560)]), 0.02, plane_map((11.43, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); extrude_2d(mb, D, Polygon([(11.44, -1.180), (11.960, -1.150), (12.090, -0.980), (12.110, 0.0), (12.090, 0.980), (11.960, 1.150), (11.44, 1.180)]), 0.02, plane_map((0, 0, 0.680), (1, 0, 0), (0, 1, 0), (0, 0, 1))); cy = lambda *a, **k: cylinder(mb, *a, **k)
    add_box(mb, D, (0.012, 2 * b, 0.110), (11.874, 0, zo - 0.050)); add_box(mb, D, (0.430, 2 * b, 0.012), (11.660, 0, zo - 0.099))          # Bleche vor und unter dem Führerstandsboden
    # Pufferbohle: Kastenträger quer, oben ein U-Profil, dahinter Stegbleche
    add_box(mb, G, (0.10, 1.426, 0.150), (X_BOHLE - 0.05, 0, 1.165), r=0.008); add_box(mb, G, (0.16, 1.426, 0.030), (X_BOHLE - 0.06, 0, 1.245), r=0.004); add_box(mb, G, (0.06, 1.426, 0.140), (X_BOHLE - 0.08, 0, 0.850), r=0.006); add_box(mb, D, (0.02, 1.426, 0.36), (X_BOHLE - 0.12, 0, 1.0))
    for y in (-0.56, -0.30, 0.30, 0.56): add_box(mb, G, (0.12, 0.020, 0.34), (X_BOHLE - 0.05, y, 1.0), r=0.003)
    add_box(mb, G, (0.10, 0.30, 0.30), (X_BOHLE - 0.02, 0, 1.000), r=0.012); add_box(mb, K, (0.05, 0.200, 0.200), (X_BOHLE + 0.045, 0, 1.000), r=0.010)          # Zughakenführung
    for y in (-0.075, 0.075):
        for z in (0.925, 1.075): schraube(mb, M["schraube"], np.array([X_BOHLE + 0.070, y, z]), np.array([1.0, 0, 0]), 0.014, 0.012)
    for y, l in ((-0.44, 0.34), (0.45, 0.28)): add_box(mb, G, (0.34, 0.16, l * 0.7), (11.70, y, 1.24), r=0.02)          # Geräte hinter der Bohle
    for y, z, q in ((-0.62, 1.33, 0.012), (-0.52, 1.35, 0.009), (0.60, 1.34, 0.012), (0.10, 1.36, 0.008), (0.18, 1.35, 0.008)): tube(mb, M["kabel"], fillet_path([(11.46, y, z), (11.85, y * 0.98, z - 0.02), (11.98, y * 0.9, z - 0.09), (11.95, y * 0.9, 1.0)], 0.06, 4), q, 7)
    # zwei Signalhörner unter der Oberkante
    for y in (-0.4055, 0.3745):
        c = np.array([12.085, y, 1.3300]); T = mat4(rot_y(math.pi / 2), c); add_lathe(mb, M["unterflur"], [(0.046, 0.040), (0.050, 0.044), (0.053, 0.040), (0.034, -0.030), (0.020, -0.070), (0.017, -0.130), (0.0, -0.135)], 24, T); add_lathe(mb, D, [(0.046, 0.039), (0.030, -0.028), (0.0, -0.034)], 20, T); cy(M["unterflur"], c + [-0.135, 0, 0], c + [-0.135, 0, 0.055], 0.012, 10)


def _buffer_y(s): return s * 0.875


def _puffer(mb, M, s):
    """Pufferkasten aus Edelstahl mit Hülse, Teller (620 x 345 mm, vorn leicht gewölbt), Rangiergriff und Eckblech."""
    y0, y1, z0, z1 = MA.PUFFER; E = M["pufferkasten"]; r = 0.022; poly = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)] if s < 0 else [(y0 + 0.075, z0), (y1, z0), (y1, z1), (y0, z1), (y0, 0.962), (y0 + 0.075, 0.962)]; g = um(smooth_poly(poly, r, 4), s); xv = 12.530; c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords), 0.04); n = len(c); A = np.column_stack([np.full(n, xv), c]); B = KV.surface(c[:, 0], c[:, 1]); B[:, 0] -= 0.03
    d = np.roll(c, -1, 0) - np.roll(c, 1, 0); N = np.stack([0 * d[:, 0], d[:, 1], -d[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], E, normals=np.concatenate([N, N]), flip_to=np.concatenate([N, N])); yp = _buffer_y(s); zp = 1.045; loch = Point(yp, zp).buffer(0.118, quad_segs=10); pm = lambda x: plane_map((x, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    extrude_2d(mb, E, g.difference(loch), 0.004, pm(xv - 0.004)); T = mat4(rot_y(math.pi / 2), (0, yp, zp)); add_lathe(mb, M["unterflur_dunkel"], [(0.118, xv - 0.001), (0.112, xv - 0.10)], 28, T); add_lathe(mb, M["unterflur_dunkel"], [(0.108, xv - 0.10), (0.108, xv + 0.030), (0.102, xv + 0.034), (0.092, xv + 0.034)], 28, T); add_lathe(mb, M["puffer"], [(0.090, xv + 0.0), (0.090, 12.700), (0.120, 12.712)], 28, T)
    # Teller: Seiten gebogen, Stirnfläche mit großem Radius
    b, h = 0.310, 0.1725; t = np.linspace(-1, 1, 9); u = [(b - 0.030 * v * v, v * (h - 0.018)) for v in t]; form = smooth_poly([(u[0][0] - 0.012, -h)] + u + [(u[-1][0] - 0.012, h), (-(u[-1][0] - 0.012), h)] + [(-a, q) for a, q in u[::-1]] + [(-(u[0][0] - 0.012), -h)], 0.012, 3)
    dick = lambda a, q: 12.750 - ((a * a) / (2 * 1.9) + (q * q) / (2 * 1.9)); uv, tri = bau.tessellate(form, np.linspace(-0.3, 0.3, 9), np.linspace(-0.17, 0.17, 5)); P = np.column_stack([dick(uv[:, 0], uv[:, 1]), yp + uv[:, 0], zp + uv[:, 1]]); nn = np.column_stack([np.ones(len(uv)), uv / 1.9]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); mb.add(P, tri.tolist(), M["pufferteller"], normals=nn, flip_to=nn)
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(form, 1.0).exterior.coords), 0.05); n = len(c); A = np.column_stack([dick(c[:, 0], c[:, 1]), yp + c[:, 0], zp + c[:, 1]]); B = A.copy(); B[:, 0] = 12.700; d = np.roll(c, -1, 0) - np.roll(c, 1, 0); N = np.stack([0 * d[:, 0], d[:, 1], -d[:, 0]], 1); mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["puffer"], flip_to=np.concatenate([N, N])); extrude_2d(mb, M["puffer"], shapely.affinity.translate(form, yp, zp), 0.003, pm(12.698))
    # Eckblech oben außen, Rangiergriff unter dem Kasten
    ye = s * (y1 + 0.012); x = float(FORM.x_vorn(y1, z1)); add_box(mb, M["hahn"], (0.090, 0.016, 0.140), (x + 0.060, ye, z1 - 0.055), r=0.004); schraube(mb, M["schraube_dunkel"], np.array([x + 0.085, ye + s * 0.008, z1 - 0.02]), np.array([0, s * 1.0, 0]), 0.008, 0.004); schraube(mb, M["schraube_dunkel"], np.array([x + 0.085, ye + s * 0.008, z1 - 0.09]), np.array([0, s * 1.0, 0]), 0.008, 0.004)
    ya, yb = s * 0.800, s * 1.040; tube(mb, M["hahn"], fillet_path([(12.455, ya, z0 + 0.01), (12.475, ya, 0.775), (12.475, yb, 0.775), (12.455, yb, z0 + 0.01)], 0.030, 4), 0.0115, 8)
    # schwarzer Schrägstreifen auf der Außenseite des Kastens
    S = s * (y1 + 0.0008); q = np.array([(12.330, z0 + 0.105), (12.245, z0 + 0.105), (12.170, z1 - 0.030), (12.235, z1 - 0.030)]) if s > 0 else np.array([(12.330, z0 + 0.105), (12.245, z0 + 0.105), (12.170, z1 - 0.030), (12.235, z1 - 0.030)]); mb.add(np.column_stack([q[:, 0], np.full(4, S), q[:, 1]]), [(0, 1, 2, 3)], M["band"], flip_to=np.tile([0, s * 1.0, 0], (4, 1)))
    for z in (z0 + 0.055, z0 + 0.030):
        for k in (0, 0.024): p = np.array([(12.250 + k, z - 0.008), (12.262 + k, z), (12.250 + k, z + 0.008), (12.256 + k, z)]); mb.add(np.column_stack([p[:, 0], np.full(4, S), p[:, 1]]), [(0, 1, 2, 3)], M["band"], flip_to=np.tile([0, s * 1.0, 0], (4, 1)))


KUPPEL_DREH = np.array([12.330, 0.0, 1.010])           # Bolzen der Schraubenkupplung am Zughaken
ZUGHAKEN_V = np.array([12.470, 0.0, 1.050])            # Kuppelpunkt: Anlage des Bügels im Haken


def zughaken(mb, M):
    """Zughaken mit Schaft, fest am Wagen."""
    K = M["kupplung"]; g = Polygon(glatt([(12.060, 0.965), (12.260, 0.955), (12.360, 0.945), (12.430, 0.955), (12.490, 0.985), (12.525, 1.035), (12.535, 1.095), (12.518, 1.140), (12.500, 1.118), (12.488, 1.085), (12.462, 1.052), (12.430, 1.046), (12.405, 1.068), (12.392, 1.100), (12.360, 1.112), (12.300, 1.090), (12.200, 1.060), (12.060, 1.050)], 4)).buffer(0)
    extrude_2d(mb, K, g, 0.056, plane_map((0, 0.028, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))); add_lathe(mb, M["schraube"], [(0.0, 0.052), (0.020, 0.052), (0.024, 0.048), (0.024, 0.030)], 16, mat4(rot_x(-math.pi / 2), KUPPEL_DREH)); add_lathe(mb, M["schraube"], [(0.0, 0.052), (0.020, 0.052), (0.024, 0.048), (0.024, 0.030)], 16, mat4(rot_x(math.pi / 2), KUPPEL_DREH))


BUEGEL_Z, BUEGEL_RUHE = -0.625, math.radians(-166)       # Drehpunkt des Kuppelbügels an der unteren Mutter, Ruhelage nach hinten hochgeklappt


def schraubenkupplung(M):
    """Schraubenkupplung (Laschen, Spindel mit Schwengel, Muttern), hängt am Bolzen senkrecht nach unten; Ursprung im Bolzen.
    Rückgabe: Netz der Kupplung und Netz des Bügels (Ursprung im Drehpunkt an der unteren Mutter, nach unten zeigend)."""
    mb = MeshBuilder(); K, H = M["kupplung"], M["schraube_dunkel"]; zl, zu = -0.335, BUEGEL_Z          # Laschen bis zur oberen Mutter
    for s in (1, -1):
        g = Polygon(glatt([(-0.036, 0.0), (-0.026, 0.030), (0.0, 0.041), (0.026, 0.030), (0.036, 0.0), (0.026, -0.070), (0.020, -0.240), (0.031, zl), (0.022, zl - 0.028), (0.0, zl - 0.036), (-0.022, zl - 0.028), (-0.031, zl), (-0.020, -0.240), (-0.026, -0.070), (-0.036, 0.0)], 3)).buffer(0); extrude_2d(mb, K, g, 0.018, plane_map((0, s * 0.052 + 0.009, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)))
        cylinder(mb, K, (0, s * 0.040, zl), (0, s * 0.084, zl), 0.024, 16)
    add_box(mb, K, (0.062, 0.076, 0.062), (0, 0, zl), r=0.013); add_box(mb, K, (0.060, 0.080, 0.060), (0, 0, zu), r=0.013); prof = []
    for i in range(24): z = zl - 0.012 - i * 0.0158; prof += [(0.0175, z), (0.0215, z - 0.0055), (0.0175, z - 0.0110)]
    add_lathe(mb, H, [q for q in prof if q[1] > zu - 0.075], 14); a = np.array([0, 0, (zl + zu) / 2 + 0.010]); add_lathe(mb, K, [(0.018, 0.024), (0.034, 0.019), (0.034, -0.019), (0.018, -0.024)], 18, mat4(None, a)); h = [a + [0.0, -0.030, 0], a + [0.012, -0.085, -0.004], a + [0.016, -0.110, 0.060], a + [0.014, -0.118, 0.130]]
    tube(mb, K, fillet_path(h, 0.035, 4), 0.0125, 10); add_lathe(mb, K, [(0.0, 0.040), (0.018, 0.035), (0.025, 0.0), (0.018, -0.035), (0.0, -0.040)], 14, mat4(None, h[-1] + np.array([0, 0, 0.02])))          # Schwengel, zur Seite geklappt
    for s in (1, -1): cylinder(mb, K, (0, s * 0.038, zu), (0, s * 0.082, zu), 0.022, 16)
    b = MeshBuilder()
    for s in (1, -1): add_lathe(b, K, [(0.021, -0.012), (0.037, -0.012), (0.037, 0.012), (0.021, 0.012)], 18, mat4(rot_x(math.pi / 2), (0, s * 0.066, 0.0)))
    w = np.linspace(0, math.pi, 15); tube(b, K, np.array([(0, 0.067, -0.026), (0, 0.064, -0.150), (0, 0.060, -0.220)] + [(0, 0.055 * math.cos(t), -0.262 - 0.054 * math.sin(t)) for t in w] + [(0, -0.060, -0.220), (0, -0.064, -0.150), (0, -0.067, -0.026)]), 0.0175, 12); return mb, b


# Bremsschläuche und Steuerkabel, Punkt für Punkt aus dem Foto 650 728 (vom Betrachter aus +y rechts): Ring am Hahn … Ring am Schlauchkopf
SCHLAUCH = [[(12.290, -0.626, 0.848), (12.340, -0.643, 0.811), (12.380, -0.669, 0.779), (12.420, -0.705, 0.740), (12.440, -0.738, 0.685), (12.440, -0.765, 0.613), (12.420, -0.787, 0.546), (12.370, -0.808, 0.483), (12.320, -0.805, 0.445), (12.280, -0.792, 0.430)],
            [(12.290, -0.476, 0.850), (12.350, -0.502, 0.800), (12.400, -0.535, 0.758), (12.430, -0.562, 0.702), (12.440, -0.586, 0.630), (12.420, -0.614, 0.559), (12.370, -0.650, 0.493), (12.320, -0.676, 0.450), (12.280, -0.668, 0.430)],
            [(12.290, 0.468, 0.850), (12.350, 0.442, 0.800), (12.395, 0.408, 0.752), (12.430, 0.384, 0.690), (12.440, 0.366, 0.612), (12.420, 0.342, 0.542), (12.370, 0.318, 0.479), (12.320, 0.316, 0.438), (12.280, 0.334, 0.414)],
            [(12.290, 0.622, 0.848), (12.350, 0.594, 0.796), (12.400, 0.560, 0.744), (12.435, 0.530, 0.660), (12.430, 0.506, 0.589), (12.400, 0.479, 0.523), (12.360, 0.454, 0.466), (12.315, 0.448, 0.430), (12.280, 0.464, 0.412)]]
KABEL = [[(12.180, -0.770, 0.850), (12.270, -0.817, 0.844), (12.340, -0.842, 0.812), (12.400, -0.877, 0.761), (12.430, -0.912, 0.692), (12.440, -0.933, 0.615), (12.430, -0.937, 0.529), (12.400, -0.930, 0.441), (12.360, -0.912, 0.388), (12.310, -0.886, 0.380), (12.250, -0.868, 0.410), (12.190, -0.862, 0.440)], [(12.380, -1.060, 0.790), (12.410, -0.982, 0.752), (12.400, -0.930, 0.715)]]


def _schlaeuche(mb, M):
    """Hähne mit roten Hebeln, Bremsschläuche bis zu den Blindkupplungen, Steuerkabel, UIC-Dose mit Hebel."""
    S, H, R = M["schlauch"], M["hahn"], M["griff_rot"]; w = lambda *p: np.array(p, float)
    for P in SCHLAUCH:
        P = np.array(P); tube(mb, S, glatt(P, 3), 0.0225, 12); a, b = P[0], P[-1]; yh = a[1] + 0.104; h = w(12.205, yh, 0.905)
        cylinder(mb, H, w(12.060, yh + 0.004, 0.905), h, 0.026, 14); add_lathe(mb, H, [(0.0, 0.036), (0.024, 0.034), (0.036, 0.018), (0.036, -0.018), (0.024, -0.034), (0.0, -0.036)], 16, mat4(None, h)); cylinder(mb, H, h, a + (h - a) * 0.18, 0.024, 14)          # Hahn
        v = P[1] - P[0]; v /= np.linalg.norm(v); cylinder(mb, H, a - v * 0.034, a + v * 0.030, 0.0275, 16); cylinder(mb, M["fuge"], a - v * 0.004, a + v * 0.002, 0.0282, 16)
        add_box(mb, R, (0.006, 0.014, 0.150), h + [0.030, 0.004, 0.066], r=0.002); cylinder(mb, M["schraube_dunkel"], h + [0.020, 0.004, 0.004], h + [0.040, 0.004, 0.004], 0.010, 8)
        v = P[-1] - P[-2]; v /= np.linalg.norm(v); cylinder(mb, H, b - v * 0.018, b + v * 0.020, 0.0275, 16); k = b + v * 0.050 + [-0.012, 0.022, -0.008]; add_box(mb, H, (0.056, 0.084, 0.052), k, r=0.016); cylinder(mb, H, k + [-0.020, 0.020, 0.0], k + [-0.020, 0.030, 0.046], 0.026, 14); add_box(mb, H, (0.030, 0.050, 0.016), k + [0.0, 0.058, 0.012], r=0.006)          # Schlauchkopf
    for P, r in zip(KABEL, (0.0190, 0.0170)): tube(mb, S, glatt(P, 3), r, 10)
    cylinder(mb, M["unterflur_dunkel"], (12.135, -0.858, 0.462), (12.205, -0.862, 0.434), 0.031, 14); c = w(12.245, 0.880, 0.690); add_box(mb, M["unterflur_dunkel"], (0.150, 0.170, 0.170), c, r=0.014); add_box(mb, M["kupplung"], (0.020, 0.150, 0.130), c + [0.085, 0, -0.004], r=0.010); cylinder(mb, M["kupplung"], c + [0.09, 0, -0.01], c + [0.125, 0, -0.018], 0.052, 20)
    tube(mb, H, fillet_path([c + [0.06, -0.150, 0.045], c + [0.120, -0.150, 0.043], c + [0.130, 0.040, 0.040], c + [0.120, 0.064, 0.005]], 0.02, 3), 0.007, 7)
    for q in (-0.07, 0.07): schraube(mb, M["schraube"], c + [0.095, q, 0.050], w(1.0, 0, 0), 0.006, 0.003)


# ------------------------------------------------------------------ Schürzen
class Frontschuerze:
    """Vordere Schürze über (y, z), quer gewölbt wie die Front, unten leicht zurückgesetzt."""

    def __init__(self, x_oben, neigung): self.xo, self.k = x_oben, neigung

    def surface(self, y, z): y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([self.xo - self.k * (0.755 - z) - (8.96 - np.sqrt(8.96 ** 2 - y * y)), y, z], -1)

    def normal(self, y, z): y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); n = np.stack([np.ones(y.shape), y / 8.96, np.full(y.shape, -self.k)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def place(self, y, z, off=0.0): off = np.asarray(off, float); return self.surface(y, z) + self.normal(y, z) * (off[..., None] if off.ndim else off)


FS_O, FS_U = Frontschuerze(12.193, 0.0785), Frontschuerze(12.214, 0.0560)
PFLUG = [(0.0, 0.150), (0.254, 0.153), (0.664, 0.160), (0.969, 0.206), (1.0285, 0.255), (1.0285, 0.650)]          # agilis: gerade Außenkante, unten abgeschrägt (Foto 650 728)


def _kante(mb, surf, g, mat, off0, d):
    """Blechkante: Schmalseite eines aufgesetzten Blechs, von off0 um d nach innen."""
    for p in bau.as_polys(g):
        for k, r in enumerate([p.exterior] + list(p.interiors)):
            c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(Polygon(r), 1.0).exterior.coords), 0.15); n = len(c); a, b = surf.place(c[:, 0], c[:, 1], off0), surf.place(c[:, 0], c[:, 1], off0 - d); q = np.roll(c, -1, 0) - np.roll(c, 1, 0); w = np.stack([0 * q[:, 0], q[:, 1], -q[:, 0]], 1) * (1 if k == 0 else -1); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=np.concatenate([w, w]))


def _frontschuerze(mb, M):
    """Obere Blechtafel hinter den Schläuchen, davor der Bahnräumer mit zwei aufgesetzten Deckeln."""
    G = M["grau_matt"]; ga = np.linspace(-1.05, 1.05, 15); oben = box(-1.0285, 0.600, 1.0285, 0.820).difference(rrect(-0.713, 0.768, 0.713, 0.9, 0.04, 4)); flaeche(mb, FS_O, oben, G, ga, KEIN); _kante(mb, FS_O, oben, G, 0.0, 0.030); pflug = spiegel(PFLUG)
    flaeche(mb, FS_U, pflug, G, ga, KEIN); _kante(mb, FS_U, pflug, G, 0.0, 0.035)
    # Rückseite, damit man von unten nicht hineinsieht
    flaeche(mb, FS_U, pflug.buffer(-0.002), M["unterflur_dunkel"], ga, KEIN, off=-0.036, innen=True); flaeche(mb, FS_O, oben.buffer(-0.002), M["unterflur_dunkel"], ga, KEIN, off=-0.031, innen=True)
    for y0, y1, z0, z1, ys, zs in ((-0.850, -0.036, 0.296, 0.640, (-0.800, -0.560, -0.325, -0.090), (0.410, 0.535)), (0.004, 0.618, 0.282, 0.632, (0.052, 0.225, 0.395, 0.570), (0.360, 0.450, 0.545))):          # aufgesetzte Deckel, der rechte mit runden Ecken
        d = rrect(y0, z0, y1, z1, 0.030, 5); flaeche(mb, FS_U, d, G, ga, KEIN, off=0.018); _kante(mb, FS_U, d, G, 0.018, 0.020); q = d.buffer(-0.016, join_style=1); flaeche(mb, FS_U, q.difference(q.buffer(-0.004)), M["fuge"], ga, KEIN, off=0.0184)
        for y in ys:
            for z in (z0 + 0.030, z1 - 0.030): schraube(mb, M["schraube"], *px(FS_U, y, z, 0.018), 0.0080, 0.004)
        for z in zs:
            for y in (y0 + 0.030, y1 - 0.030): schraube(mb, M["schraube"], *px(FS_U, y, z, 0.018), 0.0080, 0.004)
    flaeche(mb, FS_U, box(0.640, 0.3385, 1.0285, 0.3405).union(box(-1.0285, 0.3385, -0.870, 0.3405)), M["fuge"], KEIN, KEIN, off=0.0006)          # Stoß des unteren Blechs
    for y, z in ((-0.684, 0.460), (-0.552, 0.463), (0.416, 0.461), (0.580, 0.461)):          # Blindkupplungen: dunkle Schalen, in denen die Schlauchköpfe hängen
        p = FS_U.place(np.array([y]), np.array([z]), 0.018)[0]; T = mat4(rot_y(math.pi / 2), p); add_lathe(mb, M["unterflur_dunkel"], [(0.0, 0.070), (0.030, 0.068), (0.040, 0.058), (0.042, 0.0)], 18, T)
    unten = np.array(PFLUG[:4]); y = np.concatenate([-unten[::-1, 0], unten[1:, 0]]); z = np.concatenate([unten[::-1, 1], unten[1:, 1]]); n = len(y); P = np.concatenate([FS_U.surface(y, z), FS_U.surface(y, z) - [0.060, 0, -0.004]]); mb.add(P, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], G, flip_to=np.tile([0, 0, -1.0], (2 * n, 1)))


def _kopfschuerze(mb, M, s):
    """Seitliche Kopfschürze: Seitentafel (links glatt mit Ölklappe, rechts Kühlergitter), vorn die gerundete Ecke."""
    K = FL.Kopfschuerze(s); G, F = M["grau"], M["fuge"]; x0, x1 = MA.X_STOSS + 0.0095, MA.SCHUERZE_X - 0.003; z0, z1 = MA.SCHUERZE_Z, MA.Z_FUGE_U - 0.003; gx, gz = np.arange(10.7, 11.85, 0.12), np.array([0.33, 0.35, 0.38, 0.42, 0.47, 0.53, 0.60, 0.68]); tafel = box(x0, z0, x1, z1); kuehl = s < 0; a, b, c, d = MA.KUEHLER
    loch = rrect(a, c - 0.02, b, d, 0.012, 3) if kuehl else None; klappe = rrect(10.690, 0.430, 10.905, 0.742, 0.012, 3)
    fl = tafel.difference(loch) if kuehl else tafel.difference(rand_innen(klappe.buffer(0.002), 0.005)); flaeche(mb, K, fl, G, gx, gz)
    if not kuehl: flaeche(mb, K, rand_innen(klappe.buffer(0.002), 0.005).intersection(tafel), F, gx, gz, off=-0.004); [schraube(mb, M["schraube_dunkel"], *px(K, x, 0.700, 0.0), 0.008, 0.002) for x in (10.720, 10.875)]; [add_box(mb, M["hahn"], (0.022, 0.006, 0.012), px(K, x, 0.424, 0.002)[0], r=0.002) for x in (10.705, 10.890)]
    ecke, N = FL.schuerze_ecke(s); n, m = ecke.shape[:2]; P = ecke.reshape(-1, 3); N = N.reshape(-1, 3); mb.add(P, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)], G, normals=N, flip_to=N)
    # nach innen gekantete Ränder und dunkle Rückseite
    xs = np.linspace(x0, x1, 12); u = K.surface(xs, np.full(12, z0)); o = u.copy(); o[:, 1] -= s * 0.050; o[:, 2] += 0.012; mb.add(np.concatenate([u, o]), [(i, i + 1, i + 13, i + 12) for i in range(11)], G, flip_to=np.tile([0, 0, -1.0], (24, 1))); u = ecke[-1]; o = u.copy(); o[:, 1] -= s * 0.040; o[:, 0] -= 0.020; mb.add(np.concatenate([u, o]), [(i, i + 1, i + m + 1, i + m) for i in range(m - 1)], G, flip_to=np.tile([0, 0, -1.0], (2 * m, 1)))
    for q in (ecke[:, 0], ecke[:, -1]): r = q.copy(); r[:, 1] -= s * 0.035; r[:, 0] -= 0.010; v = np.tile([-1.0 if q is ecke[:, 0] else 0.2, 0 if q is ecke[:, 0] else -s * 1.0, 0], (2 * n, 1)); mb.add(np.concatenate([q, r]), [(i, i + 1, i + n + 1, i + n) for i in range(n - 1)], G, flip_to=v)
    flaeche(mb, K, tafel.buffer(-0.004) if not kuehl else tafel.difference(loch.buffer(0.004)), M["unterflur_dunkel"], gx, gz, off=-0.022, innen=True); R = P - N * 0.022; mb.add(R, [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)], M["unterflur_dunkel"], normals=-N, flip_to=-N)
    for g in (box(x1 - 0.002, z0 + 0.01, x1 + 0.008, z1), box(x0, z1 - 0.002, 12.08, z1 + 0.008)): flaeche(mb, K, g, F, np.arange(10.7, 12.0, 0.08), gz, off=-0.012)          # Gummi in den Fugen
    for x, z in ((11.130, 0.585), (11.560, 0.560)) if not kuehl else ():
        p, nn = px(K, x, z, 0.0); T = mat4(frame_from_axis(nn), p); add_lathe(mb, F, [(0.0, -0.002), (0.026, -0.002), (0.030, 0.0008)], 20, T); add_lathe(mb, M["hahn"], [(0.0, 0.002), (0.012, 0.002), (0.019, 0.0), (0.021, -0.002)], 18, T); add_box(mb, F, (0.026, 0.004, 0.003), p + nn * 0.0025, rot=np.column_stack([np.array([1.0, 0, 0]), np.cross(nn, [1.0, 0, 0]), nn]))
    if kuehl: _kuehlergitter(mb, M, K, s, loch)


def _kuehlergitter(mb, M, K, s, loch):
    """Kühlergitter: waagerechte Lamellen vor dunklem Kühlernetz, Eckverschlüsse."""
    a, z0, b, z1 = loch.bounds; laibung(mb, K, loch, 0.040, M["grau"], step=0.10); xs = np.linspace(a, b, 9); flaeche(mb, K, loch, M["nische"], xs, np.linspace(z0, z1, 5), off=-0.075); zs = np.arange(z0 + 0.012, z1 - 0.006, 0.0225); n = len(xs)
    for z in zs: A, B = K.place(xs, np.full(n, z + 0.012), -0.004), K.place(xs, np.full(n, z - 0.002), -0.030); mb.add(np.concatenate([A, B]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["grau_matt"], flip_to=np.tile([0, s * 0.8, 0.6], (2 * n, 1))); mb.add(np.concatenate([A, B]) - [0, 0, 0.003], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack_innen"], flip_to=np.tile([0, -s * 0.8, -0.6], (2 * n, 1)))
    for x in np.linspace(a, b, 5)[1:-1]: P = [K.place(np.array([x]), np.array([z]), -0.012)[0] for z in np.linspace(z0, z1, 7)]; tube(mb, M["grau_matt"], np.array(P), 0.005, 6)
    for x in (a - 0.030, b + 0.030):
        p, nn = px(K, x, 0.575, 0.0); T = mat4(frame_from_axis(nn), p); add_lathe(mb, M["hahn"], [(0.0, 0.003), (0.013, 0.003), (0.019, 0.0)], 16, T)


# ------------------------------------------------------------------ Seitenfenster, Spiegel, Kleinteile
def _seitenfenster(mbs, M, s):
    """Fenster des Führerstands: schwarzer Rahmen, vorn festes Dreieck, hinten Schiebefenster; Spiegel eingeklappt."""
    mb, gl = mbs["kasten"], mbs["glas"]; K = KS[s]; R = M["rahmen"]; g = FENSTER; wulst(mb, K, g, 0.012, 0.007, R, step=0.10); innen = g.buffer(-0.042, join_style=2); p0, p1 = MA.FST_PFOSTEN; gx, gz = np.arange(10.8, 11.6, 0.15), np.arange(2.4, 3.1, 0.15)
    hinten = smooth_poly(list(np.asarray(innen.intersection(box(10.0, 2.0, p0, 4.0)).exterior.coords)[:-1]), 0.012, 3); vorn = innen.intersection(box(p1, 2.0, 12.0, 4.0)); vorn = max(bau.as_polys(vorn), key=lambda q: q.area); flaeche(mb, K, g.buffer(-0.012, join_style=1).difference(unary_union([hinten, vorn])), R, gx, gz, off=0.007)
    for q in (hinten, vorn): laibung(mb, K, q, 0.060, R, step=0.10, off0=0.007); flaeche(gl, K, q, M["glas_fst"], gx, gz, off=-0.010); flaeche(gl, K, q, M["glas_klar"], gx, gz, off=-0.018, innen=True)
    fl = hinten.buffer(-0.022, join_style=1); flaeche(mb, K, hinten.difference(fl), R, gx, gz, off=-0.006); laibung(mb, K, fl, 0.014, R, step=0.1, off0=-0.006); flaeche(mb, K, g.buffer(0.02).difference(unary_union([hinten, vorn])), R, gx, gz, off=-0.050, innen=True)
    _spiegel(mb, M, s)


def _spiegel(mb, M, s):
    """Rückspiegel in Arbeitsstellung: gewölbte schwarze Schale an einem Rohrbügel, der vom Pfosten nach außen steht; das Glas zeigt
    schräg nach hinten zum Fahrer. Lage und Neigung aus dem Foto 650 728."""
    S, D = M["spiegel"], M["schraube_dunkel"]; ax = lambda z: 11.339 - 0.283 * (z - 2.612); zm, hh = 2.738, 0.183; w = lambda x, y, z: np.array([x, s * y, z], float)
    k = np.array(glatt([(0.004, 1.449), (0.014, 1.470), (0.016, 1.515), (0.002, 1.540), (-0.030, 1.553), (-0.085, 1.553), (-0.116, 1.542), (-0.122, 1.530)], 4)); g = np.linspace(0, 1, 6)[1:-1, None]; rueck = k[-1] + (k[0] - k[-1]) * g; R = np.vstack([k, rueck]); n, m = len(R), len(k); c = np.array([-0.050, 1.500]); t = np.sin(np.linspace(-1, 1, 17) * math.pi / 2); P = []
    for q in t: f = (1 - abs(q) ** 3.2) ** (1 / 2.6) if abs(q) < 1 else 0.0; z = zm + hh * q; r = c + (R - c) * max(f, 0.02); P.append(np.column_stack([ax(z) + r[:, 0], s * r[:, 1], np.full(n, z)]))
    P = np.array(P); mitte = np.array([[ax(zm + hh * q) + c[0], s * c[1], zm + hh * q * 0.75] for q in t]); mb.add(P.reshape(-1, 3), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(16) for j in range(n)], S, flip_to=(P - mitte[:, None]).reshape(-1, 3))
    a, b = R[m - 1], R[0]; e = np.array([-(b - a)[1], (b - a)[0]]); e /= np.linalg.norm(e); e *= np.sign(np.dot(e, [-1.0, -0.8])); G = []          # Spiegelglas knapp vor der Rückseite
    for q in np.linspace(-0.86, 0.86, 11): f = (1 - abs(q) ** 3.2) ** (1 / 2.6) - 0.05; z = zm + hh * q; v = np.array([c + (a - c) * f, c + (b - c) * f]) + e * 0.003; G.append(np.column_stack([ax(z) + v[:, 0], s * v[:, 1], np.full(2, z)]))
    G = np.array(G).reshape(-1, 3); nn = np.array([e[0], s * e[1], 0.0]); mb.add(G, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(10)], M["reflektor"], normals=np.tile(nn, (len(G), 1)), flip_to=np.tile(nn, (len(G), 1)))
    weg = [w(11.384, 1.430, 2.465), w(ax(2.560) + 0.012, 1.430, 2.560), w(ax(2.575) + 0.022, 1.480, 2.590), w(ax(2.560) + 0.014, 1.553, 2.562), w(ax(2.640) + 0.010, 1.560, 2.640), w(ax(2.850) + 0.010, 1.560, 2.850), w(ax(2.930) + 0.008, 1.553, 2.930), w(ax(2.948) + 0.004, 1.480, 2.946), w(ax(2.965) - 0.004, 1.432, 2.965), w(11.226, 1.430, 3.030)]
    tube(mb, S, fillet_path([tuple(q) for q in weg], 0.026, 4), 0.0095, 9); kl = [(2.590, -1), (2.738, 0), (2.880, 1)]          # Bügel mit Klemmstücken
    for z, _ in kl: add_box(mb, D, (0.026, 0.024, 0.030), w(ax(z) + 0.006, 1.556, z), r=0.005)
    add_box(mb, D, (0.076, 0.030, 0.052), w(11.425, 1.418, 2.505), r=0.005); add_box(mb, D, (0.026, 0.030, 0.060), w(11.384, 1.428, 2.505), r=0.005); add_box(mb, D, (0.026, 0.026, 0.030), w(11.226, 1.428, 3.030), r=0.004)


def _seitenkleinteile(mb, M, s):
    """Schalterkasten neben dem Fensterband und flache graue Platte darüber (Foto 650 728)."""
    K = KS[s]; x0, x1, z0, z1 = MA.KOPF_SCHILD; g = rrect(x0, z0, x1, z1, 0.006, 2); wulst(mb, K, g, 0.003, 0.004, M["hahn"], n=1, step=0.1); flaeche(mb, K, g.buffer(-0.003), M["hahn"], KEIN, KEIN, off=0.004); flaeche(mb, K, rrect(x0 + 0.018, z0 + 0.018, x1 - 0.018, z1 - 0.018, 0.004, 2), M["fuge"], KEIN, KEIN, off=0.0048); add_box(mb, M["hahn"], (0.008, 0.006, 0.060), px(K, (x0 + x1) / 2, (z0 + z1) / 2, 0.006)[0], r=0.002)


# ------------------------------------------------------------------ Wischer
def baue_wischer(M):
    """Einarmwischer mit Drehpunkt unter der Scheibe; Ruhelage schräg nach rechts oben. Rückgabe [(Name, Netz, Drehpunkt, Achse)]."""
    mb = MeshBuilder(); zd, ye, ze = MA.WISCHER; D, G = M["gummi"], M["schraube_dunkel"]; p, n = px(KV, 0.004, zd, 0.0); a = np.array([0.004, zd]); e = np.array([ye, ze]); d = (e - a) / np.linalg.norm(e - a); q = np.array([-d[1], d[0]]); L = np.linalg.norm(e - a)
    ort = lambda t, seit, o: KV.place(np.array([a[0] + d[0] * t + q[0] * seit]), np.array([a[1] + d[1] * t + q[1] * seit]), o)[0]; add_lathe(mb, G, [(0.0, 0.052), (0.020, 0.050), (0.026, 0.040), (0.028, 0.0)], 18, mat4(frame_from_axis(n), p))
    t = np.linspace(-0.045, 0.300, 7); P = np.array([ort(v, 0.0, 0.046 - 0.020 * max(v, 0)) for v in t])          # kräftiger unterer Arm
    for i in range(6): b = 0.044 - 0.014 * i / 5; m = (P[i] + P[i + 1]) / 2; r = P[i + 1] - P[i]; l = np.linalg.norm(r); r /= l; sn = np.cross(n, r); sn /= np.linalg.norm(sn); add_box(mb, D, (l + 0.006, b, 0.022), m, r=0.004, rot=np.column_stack([r, sn, np.cross(r, sn)]))
    arm = np.array([ort(v, 0.004, 0.036) for v in np.linspace(0.28, L * 0.66, 8)]); tube(mb, D, arm, 0.0065, 8); tube(mb, D, np.array([ort(v, -0.016, 0.034) for v in np.linspace(0.28, L * 0.64, 8)]), 0.0050, 8)
    v0, v1 = L * 0.335, L; vs = np.linspace(v0, v1, 17); s0 = -0.020; tube(mb, D, np.array([ort(v, s0, 0.020) for v in vs]), 0.0060, 7); blatt = np.concatenate([np.array([ort(v, s0, o) for v in vs]) for o in (0.018, 0.001)]); k = len(vs)
    for sg in (1, -1): mb.add(blatt + np.tile(np.array([0, q[0], q[1]]) * 0.0022 * sg, (2 * k, 1)), [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], D, flip_to=np.tile(np.array([0, q[0], q[1]]) * sg, (2 * k, 1)))
    for v in (v0 + 0.10, (v0 + v1) / 2, v1 - 0.10): add_box(mb, D, (0.030, 0.016, 0.020), ort(v, s0 + 0.004, 0.026), r=0.003)
    add_box(mb, G, (0.030, 0.050, 0.030), ort(L * 0.665, -0.008, 0.034), r=0.005); return [("Wischer", mb, p, n)]
