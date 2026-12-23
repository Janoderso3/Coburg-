"""Bug des Desiro HC: Außenhaut (Front, Wangen, Haube), Frontscheibe mit Anzeigefeld, Leuchten, Kupplungsnische mit
Aufprallelementen, Bahnräumer, Seitenfenster des Führerstands, Einarm-Parallelogrammwischer, Scharfenbergkupplung.
Umrisse aus Frontfoto (y, z) und Seitenzeichnung (xd, z), siehe README."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union

import flaechenhc as FL
import bau
import massehc as MA
from bau import MeshBuilder, add_lathe, add_box, mat4, rrect, rrect_c, smooth_poly
from flaechenhc import laibung, XV, kante
from wagen import region, rand_innen

KV = FL.KopfVorn()
YZ, XZ, XY = (1, 2), (0, 2), (0, 1)
GA, GB = np.arange(-1.5, 1.51, 0.05), np.arange(0.4, 4.3, 0.05)


def spiegel(pts): return Polygon(list(pts) + [(-a, b) for a, b in list(pts)[::-1]]).buffer(0)


def linie(pts, b=0.007): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


def sx(pts): return [(XV - a, b) for a, b in pts]          # Seitenansicht xd -> x


# ---------------------------------------------------------------- Frontansicht (y, z)
Z_MASKE = 1.975                            # rot / schwarz
Z_SCHEIBE = (2.290, 3.672)
_zs = np.linspace(*Z_SCHEIBE, 40); _s = [(float(kante(z)) - 0.011, z) for z in _zs]
SCHEIBE = smooth_poly([(-a, b) for a, b in _s[::-1]] + _s, 0.030, 5)
SICHT = smooth_poly([(-0.742, 3.293), (0.742, 3.293), (0.682, 2.374), (-0.682, 2.374)], 0.032, 6)
ANZEIGE = smooth_poly([(-0.654, 3.610), (0.654, 3.610), (0.706, 3.351), (-0.706, 3.351)], 0.016, 5)
MATRIX = (-0.596, 3.425, 0.596, 3.543)
PLATTE = smooth_poly([(-0.243, 2.216), (0.243, 2.216), (0.197, 1.992), (-0.197, 1.992)], 0.018, 5)
PLATTE_SCHRAUBEN = [(-0.181, 2.196), (0.175, 2.198), (-0.181, 2.008), (-0.003, 2.008), (0.175, 2.009), (0.144, 2.110), (-0.079, 2.087), (-0.024, 2.086)]
SW_L = smooth_poly([(0.566, 1.847), (1.140, 1.848), (1.2135, 1.755), (1.145, 1.717), (1.068, 1.679), (0.950, 1.634), (0.826, 1.6035), (0.514, 1.603)], 0.012, 4)
SPITZE = smooth_poly([(-0.120, 3.912), (0.120, 3.912), (0.190, 3.742), (-0.190, 3.742)], 0.012, 4)
SPITZE_GLAS = smooth_poly([(-0.112, 3.870), (0.112, 3.870), (0.147, 3.752), (-0.147, 3.752)], 0.010, 4)
NISCHE = spiegel([(0.0, 1.435), (0.755, 1.435), (0.744, 1.300), (1.118, 1.300), (1.112, 0.735), (0.631, 0.735), (0.679, 0.536), (0.770, 0.502), (0.770, 0.2), (0.0, 0.2)])
UNTEN_V = [(0.0, 0.500), (0.770, 0.502), (1.380, 0.561), (1.500, 0.561)]
DB_FELD = (-0.146, 1.628, 0.146, 1.830)
# ---------------------------------------------------------------- Seitenansicht (xd, z)
NAHT_BOGEN = [(0.854, 1.963), (0.899, 2.099), (0.958, 2.245), (1.028, 2.393), (1.107, 2.535), (1.192, 2.664), (1.281, 2.771), (1.365, 2.853), (1.447, 2.924), (1.530, 2.986), (1.614, 3.040), (1.702, 3.087), (1.796, 3.128), (1.889, 3.160), (1.967, 3.182), (2.042, 3.198)]
NAHT_LEUCHTE = [(1.155, 2.007), (1.038, 1.991), (0.950, 1.976), (0.864, 1.959), (0.779, 1.938), (0.695, 1.913), (0.612, 1.885), (0.528, 1.848), (0.455, 1.805), (0.400, 1.768), (0.372, 1.752), (0.345, 1.737)]
X_NAHT_S, X_NAHT_O = 1.155, 2.042
GITTER_SEITE = (2.233, 3.632, 2.811, 3.999)


def _fst():
    a, b, c, d = MA.FST_FENSTER; return rrect(XV - c, b, XV - a, d, 0.085, 6)


def _unter(k, x1=30.0):
    """Fläche unter einem Linienzug (xd, z) in der Seitenansicht, in x."""
    p = sx(k); return Polygon(p + [(p[-1][0], -1.0), (p[0][0], -1.0)]).buffer(0)


UNTEN_S = _unter([(-0.5, 0.561)] + MA.UNTEN_EW)


def haut(w):
    """Netze der drei Bugteile mit Zonen. Rückgabe [(Haut, Normale)]."""
    vorn = FL.netz_front(); wl, wr = FL.netz_wange(1), FL.netz_wange(-1); hb = FL.netz_haube()
    vorn.zone(YZ, box(-2, Z_MASKE, 2, 5), "maske"); vorn.zone(YZ, SCHEIBE, "weg"); vorn.zone(YZ, SPITZE, "weg"); vorn.zone(YZ, NISCHE, "weg")
    unten = spiegel([(0.0, -1.0)] + [(a, b) for a, b in UNTEN_V][::-1][:0] + [(1.5, -1.0)] + UNTEN_V[::-1])
    vorn.zone(YZ, unten, "weg"); vorn.zone(YZ, box(-2, 0, 2, MA.BAND[1]), "band", nur=("lack",)); vorn.zone(YZ, box(-2, 0, 2, MA.BAND[0]), "schuerze", nur=("band",))
    vorn.zone(YZ, box(-1, 3.668, 1, 3.676), "fuge", nur=("maske",)); vorn.zone(YZ, rand_innen(PLATTE.buffer(0.004), 0.008), "fuge", nur=("maske",))
    for h, s in ((wl, 1), (wr, -1)):
        h.zone(XZ, _unter(MA.BAND_EW), "band"); h.zone(XZ, _unter(MA.SCHUERZE_EW), "schuerze"); h.zone(XZ, UNTEN_S, "weg"); h.zone(YZ, unten, "weg", lambda c, n: n[:, 0] > 0.25); h.zone(YZ, NISCHE, "weg", lambda c, n: n[:, 0] > 0.2)
        h.zone(XZ, box(XV - 9, MA.STREIFEN[0], XV - MA.STREIFEN_AB, MA.STREIFEN[1]), "streifen")
        if w.erste: h.zone(XZ, box(XV - 9, MA.STREIFEN[0], XV - MA.GELB[w.typ][0], MA.STREIFEN[1]), "gelb")
        h.zone(XZ, _fst(), "weg"); a, b, c, d = GITTER_SEITE; h.zone(XZ, box(XV - c + 0.035, b + 0.035, XV - a - 0.035, d - 0.035), "weg")
        n = ("lack", "band", "schuerze", "streifen", "gelb")
        h.zone(XZ, linie(sx(NAHT_BOGEN), 0.018), "fuge", nur=n); h.zone(XZ, linie(sx(NAHT_LEUCHTE), 0.010), "fuge", nur=n)
        h.zone(XZ, linie(sx([(X_NAHT_S, 2.60), (X_NAHT_S, 0.55)]), 0.007), "fuge", nur=n); h.zone(XZ, linie(sx([(X_NAHT_O, 3.198), (X_NAHT_O, 4.3)]), 0.008), "fuge", nur=n); h.zone(XZ, box(XV - 5, 3.583, XV - X_NAHT_O, 3.597), "fuge", nur=n)
        h.zone(XZ, box(XV - c, b, XV - a, d).difference(box(XV - c + 0.007, b + 0.007, XV - a - 0.007, d - 0.007)), "fuge", nur=n)
    for h in (vorn, wl, wr):
        for s in (1, -1): h.zone(YZ, SW_L if s > 0 else shapely.affinity.scale(SW_L, -1, 1, origin=(0, 0)), "weg", lambda c, n: n[:, 0] > 0.2)
    g = GITTER_HAUBE; hb.zone(XY, box(XV - g[2], g[1], XV - g[0], g[3]), "weg"); f = lambda a, b, c, d, r: rrect(XV - c, b, XV - a, d, r, 4)
    for q in (f(2.10, -0.545, 2.96, -0.030, 0.05), f(2.545, -0.026, 2.965, 0.474, 0.012)): hb.zone(XY, rand_innen(q, 0.007), "fuge", nur=("lack",))
    hb.zone(XY, box(XV - 2.036, -1.2, XV - 2.028, 1.2), "fuge", nur=("lack",)); return dict(vorn=vorn, links=wl, rechts=wr, haube=hb)


X_LED = (0.150, 0.182, 0.280)          # Tiefe der LED-Platten: innen, Mitte, außen (aus zwei Fotos)
GITTER_HAUBE = (2.185, -0.490, 2.830, -0.085)          # xd0, y0, xd1, y1


def _px(surf, a, b, off=0.0): return surf.place(np.array([a]), np.array([b]), off)[0], surf.normal(np.array([a]), np.array([b]))[0]


def schraube(mb, mat, p, n, r=0.008, h=0.003): add_lathe(mb, mat, [(0.0, h), (r * 0.75, h), (r, 0.0)], 10, mat4(bau.frame_from_axis(n), p))


def sechskant(mb, M, p, n, r=0.018, h=0.012):
    T = mat4(bau.frame_from_axis(n), p); add_lathe(mb, M["schraube"], [(0.0, 0.004), (r * 1.35, 0.003), (r * 1.4, 0.0)], 16, T, smooth=False); add_lathe(mb, M["schraube"], [(0.0, h), (r * 0.9, h), (r, h - 0.002), (r, 0.0)], 6, T, smooth=False)


def ring_wand(mb, surf, geom, x_ziel, mat, step=0.03):
    """Wand von der Haut an der Kante geom waagerecht nach hinten bis x_ziel."""
    for p in bau.as_polys(geom):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), step); n = len(c); a = surf.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 0] = x_ziel; m = np.append(a.mean(0)[:1] * 0 + (x_ziel + a[:, 0].mean()) / 2, [p.representative_point().x, p.representative_point().y])
        P = np.concatenate([a, b]); mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=m - P)


def baue_kopf(mbs, M, w):
    """Bug in die MeshBuilder legen: kasten, glas, licht_spitze, licht_schluss, licht_fern."""
    mb, gl = mbs["kasten"], mbs["glas"]; H = haut(w)
    S = {"lack": M["lack"], "maske": M["maske"], "band": M["band"], "schuerze": M["schuerze"], "streifen": M["streifen"], "gelb": M["gelb_klasse"], "fuge": M["fuge"]}
    H["vorn"].bauen(mb, S, FL.n_front); H["links"].bauen(mb, S, FL.n_wange); H["rechts"].bauen(mb, S, FL.n_wange); H["haube"].bauen(mb, {"lack": M["haube"], "fuge": M["fuge"]}, FL.n_haube)
    _kanten(mb, M); _scheibe(mb, gl, M); _spitzenlicht(mbs, M)
    for s in (1, -1): _scheinwerfer(mbs, M, s); _seite(mbs, M, w, s)
    _haubenteile(mb, M); _nische(mb, M); _pflug(mb, M); return H


def _kanten(mb, M):
    """Wulst an der Wangenkante, dunkle Fuge zur Maske, Absatz zwischen Haube und roter Wange, hintere Abschlüsse."""
    for s in (1, -1):
        P = FL.kantenlinie(s, 1.310, 70); k = 70; N = FL.n_wange(P); Q = P[:k + 1] - N[:k + 1] * 0.0045; zq = P[:k + 1, 2]
        for m in (zq <= 1.6035, zq >= 1.847):
            q = Q[m]; e = np.array([[np.interp(v, zq, Q[:, j]) for j in range(3)] for v in ((1.6035,) if m[0] else (1.847,))]); bau.tube(mb, M["lack_kante"], np.vstack([q, e]) if m[0] else np.vstack([e, q]), 0.0075, 8)
        bau.tube(mb, M["lack_kante"], P[k:] - N[k:] * 0.006, 0.0085, 8)
        z = np.linspace(1.99, 4.10, 46); y = kante(z); a = np.stack([XV - FL.xd_front(y - 0.010, z) + 0.0015, s * (y - 0.010), z], 1); b = np.stack([XV - FL.xd_front(y, z) + 0.0015, s * y, z], 1); n = len(z); Q = np.concatenate([a, b]); mb.add(Q, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["fuge"], normals=FL.n_front(Q), flip_to=FL.n_front(Q))
        # Stufe Wange -> Maske/Haube
        zz = np.linspace(2.05, 4.10, 40); yy = kante(zz); a = np.stack([XV - FL.bug(zz) - (1 - FL._k(zz)) * FL._e(zz), s * yy, zz], 1); b = np.stack([XV - FL.xd_front(yy, zz) - 0.002, s * yy, zz], 1)
        xs = np.linspace(1.769, FL.MA.X_HAUBE, 30); yk = FL.y_kante_dach(xs); zo = FL.first(xs); a2 = np.stack([XV - xs, s * FL.y_wange(xs, zo), zo], 1); b2 = np.stack([XV - xs, s * yk, FL.z_haube(xs, yk) - 0.002], 1)
        for p, q in ((a, b), (a2, b2)): n = len(p); Q = np.concatenate([p, q]); mb.add(Q, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack_innen"], flip_to=np.tile([0.0, -float(s), 0.3], (2 * n, 1)))
        # Dachrand der Wange hinter der Haube: senkrecht nach innen in die Dachwanne
        xs = np.linspace(MA.X_HAUBE, MA.X_KOPF, 24); zo = np.where(xs > 3.905, MA.Z_SCHULTER, FL.first(np.minimum(xs, 3.905))); a = np.stack([XV - xs, s * FL.y_wange(xs, zo), zo], 1); b = a.copy(); b[:, 1] = s * np.minimum(np.abs(a[:, 1]) - 0.015, MA.Y_WANNE); b[:, 2] = MA.Z_WANNE; n = len(xs); Q = np.concatenate([a, b]); mb.add(Q, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack_innen"], flip_to=np.tile([0.0, -float(s), 0.2], (2 * n, 1)))
    # Rückwand der Haube
    y = np.linspace(-0.955, 0.955, 41); x = XV - MA.X_HAUBE; zt = FL.z_haube(np.full(41, MA.X_HAUBE), y); r = 0.05
    A = [np.stack([np.full(41, x - r * math.sin(t)), y * (1 - 0.01 * math.sin(t)), zt - r * (1 - math.cos(t))], 1) for t in np.linspace(0, math.pi / 2, 5)] + [np.stack([np.full(41, x - r), y * 0.99, np.full(41, MA.Z_WANNE - 0.02)], 1)]; P = np.concatenate(A); F = [(i * 41 + j, i * 41 + j + 1, (i + 1) * 41 + j + 1, (i + 1) * 41 + j) for i in range(5) for j in range(40)]
    N = np.concatenate([np.stack([np.full(41, -math.sin(t)), np.zeros(41), np.full(41, math.cos(t))], 1) for t in np.linspace(0, math.pi / 2, 5)] + [np.tile([-1.0, 0, 0], (41, 1))]); mb.add(P, F, M["haube"], normals=N, flip_to=N)


def _scheibe(mb, gl, M):
    laibung(mb, KV, SCHEIBE, 0.030, M["fuge"], step=0.04); innen = SCHEIBE.buffer(-0.008, join_style=1).intersection(box(-2, Z_SCHEIBE[0] + 0.040, 2, Z_SCHEIBE[1] - 0.014))
    region(mb, KV, SCHEIBE.difference(innen.buffer(-0.02)), M["gummi"], GA, GB, off=-0.005)
    region(gl, KV, SICHT, M["glas_front"], GA, GB, off=-0.002); region(gl, KV, ANZEIGE, M["glas_front"], GA, GB, off=-0.002); region(gl, KV, innen.difference(SICHT).difference(ANZEIGE), M["siebdruck"], GA, GB, off=-0.002)
    # Kasten der Zielanzeige hinter der Scheibe
    region(mb, KV, ANZEIGE.buffer(0.012), M["anzeige_feld"], GA, GB, off=-0.045); laibung(mb, KV, ANZEIGE.buffer(0.010), 0.045, M["anzeige_feld"], step=0.06, off0=-0.004)
    for a, c in PLATTE_SCHRAUBEN: schraube(mb, M["schraube"], *_px(KV, a, c, 0.0), r=0.007)
    region(mb, KV, PLATTE.buffer(-0.004), M["maske"], GA, GB, off=0.003); laibung(mb, KV, PLATTE.buffer(-0.004), 0.003, M["maske"], step=0.05, off0=0.003)


def led(mb, lampe, M, matl, p, n, r):
    """Leuchtdiode mit Linse: Ring und leuchtende Kuppe (eigenes Netz)."""
    T = mat4(bau.frame_from_axis(n), p); add_lathe(lampe, matl, [(0.0, r * 0.75), (r * 0.55, r * 0.55), (r * 0.9, 0.0)], 10, T)


def _spitzenlicht(mbs, M):
    mb = mbs["kasten"]; laibung(mb, KV, SPITZE, 0.020, M["maske"], step=0.04); region(mb, KV, SPITZE.difference(SPITZE_GLAS), M["maske"], GA, GB, off=-0.016); laibung(mb, KV, SPITZE_GLAS, 0.07, M["leuchte_gehaeuse"], step=0.04, off0=-0.016)
    region(mb, KV, SPITZE_GLAS.buffer(0.003), M["leuchte_platte"], GA, GB, off=-0.068); region(mbs["glas"], KV, SPITZE_GLAS, M["glas_leuchte"], GA, GB, off=-0.014)
    for z, n, b in ((3.848, 6, 0.053), (3.822, 8, 0.078), (3.796, 8, 0.092), (3.770, 7, 0.075)):
        for y in np.linspace(-b, b, n): p, q = _px(KV, float(y), z, 0.0); p = p - [0.070, 0, 0.004]; ax = np.array([1.0, 0.0, 0.05]); led(mb, mbs["licht_spitze"], M, M["licht_spitze"], p, ax, 0.0095)


def _scheinwerfer(mbs, M, s):
    """Keilförmiger Scheinwerfer: Gehäuse, LED-Feld 5 x 5 (Spitzenlicht), 13 LED außen (Fern-/Schlusslicht), Glas."""
    mb = mbs["kasten"]; sp = lambda g: g if s > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0)); g = sp(SW_L); laibung(mb, KV, g, 0.012, M["lack_innen"], step=0.03); i = g.buffer(-0.010, join_style=1); region(mb, KV, g.difference(i), M["fuge"], GA, GB, off=-0.010)
    rand = i.difference(i.buffer(-0.012, join_style=1)); region(mb, KV, rand, M["leuchte_gehaeuse"], GA, GB, off=-0.008); laibung(mb, KV, i, 0.115, M["leuchte_gehaeuse"], step=0.04, off0=-0.010); region(mb, KV, i.buffer(0.004), M["leuchte_gehaeuse"], GA, GB, off=-0.115); region(mbs["glas"], KV, i, M["glas_leuchte"], GA, GB, off=-0.006)
    platte = lambda ring, xd, mat: (lambda g2: bau.extrude_2d(mb, mat, shapely.geometry.polygon.orient(g2.intersection(i.buffer(-0.004))), 0.030, bau.plane_map((XV - xd - 0.030, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))))(sp(Polygon(ring)))
    platte([(0.540, 1.820), (0.838, 1.820), (0.850, 1.600), (0.530, 1.600)], X_LED[0] + 0.005, M["leuchte_platte"]); platte([(0.846, 1.86), (0.962, 1.86), (0.962, 1.58), (0.852, 1.58)], X_LED[1] + 0.005, M["leuchte_gehaeuse"]); platte([(0.966, 1.86), (1.20, 1.86), (1.20, 1.58), (0.966, 1.58)], X_LED[2] + 0.005, M["leuchte_gehaeuse"]); ax = np.array([1.0, 0.0, 0.0])
    for u in np.linspace(0, 1, 5):
        for v in np.linspace(0, 1, 5): y = (0.645 + 0.146 * u) * (1 - v) + (0.620 + 0.146 * u) * v; led(mb, mbs["licht_spitze"], M, M["licht_spitze"], np.array([XV - X_LED[0], s * y, 1.777 - 0.110 * v]), ax, 0.0100)
    for X, Y in ((386, 357), (437, 356), (487, 356), (535, 356), (582, 360), (461, 381), (412, 398), (522, 394), (575, 410), (462, 416), (512, 432), (553, 450), (607, 460)):
        y, z = 1.074 - (X - 385) * 0.000959, 1.774 - (Y - 357) * 0.00098; p = np.array([XV - X_LED[1 if y < 0.965 else 2], s * y, z]); T = mat4(bau.frame_from_axis(ax), p); add_lathe(mb, M["led_aus"], [(0.0090, -0.004), (0.0090, 0.004), (0.0125, 0.003), (0.0135, -0.004)], 12, T)
        led(mb, mbs["licht_fern"], M, M["licht_fern"], p, ax, 0.0088); led(mb, mbs["licht_schluss"], M, M["licht_schluss"], p, ax, 0.0094)


def _haubenteile(mb, M):
    """Lüftungsgitter und Klappe auf der Haube."""
    O = FL.KopfOben(); a, y0, b, y1 = GITTER_HAUBE; g = box(XV - b, y0, XV - a, y1); laibung(mb, O, g, 0.05, M["haube"], step=0.08); region(mb, O, g, M["nische"], np.arange(10, 12, 0.08), np.arange(-0.6, 0.1, 0.08), off=-0.048)
    n = 27
    for k in range(n):
        x = XV - (a + (b - a) * (k + 0.5) / n); ys = np.linspace(y0, y1, 5); P = O.place(np.full(5, x), ys, 0.0); N = O.normal(np.full(5, x), ys); v = np.array([0.0065, 0, 0]); Q = np.concatenate([P - v - N * 0.004, P + v - N * 0.001, P + v * 0.4 - N * 0.022]); mb.add(Q, [(5 * r + i, 5 * r + i + 1, 5 * r + 6 + i, 5 * r + 5 + i) for r in range(2) for i in range(4)], M["haube"], flip_to=np.concatenate([N, N + [0.3, 0, 0], N * 0 + [1.0, 0, 0]]))
    for y in np.linspace(y0, y1, 4)[1:3]: p = O.place(np.linspace(XV - a, XV - b, 10), np.full(10, y), -0.018); bau.tube(mb, M["gitter"], p, 0.003, 4)
    for y in (0.07, 0.37):          # Scharniere der Klappe
        p, n = O.place(np.array([XV - 2.93]), np.array([y]), 0.003)[0], O.normal(np.array([XV - 2.93]), np.array([y]))[0]; add_box(mb, M["haube"], (0.05, 0.10, 0.008), p, r=0.003)


def _seite(mbs, M, w, s):
    """Seitenfenster des Führerstands, Regenrinne, Lüftungsgitter in der Dachschulter, Auftritt- und Anschlussplatten."""
    mb, gl = mbs["kasten"], mbs["glas"]; S = FL.KopfSeite(s); ga, gb = np.arange(9, 13.4, 0.06), np.arange(1.0, 4.2, 0.06); f = _fst(); i = f.buffer(-0.030, join_style=1)
    laibung(mb, S, f, 0.010, M["gummi"], step=0.04); region(mb, S, f.difference(i), M["rahmen"], ga, gb, off=-0.003); laibung(mb, S, i, 0.030, M["rahmen"], step=0.04, off0=-0.003); region(gl, S, i, M["glas_fst"], ga, gb, off=-0.012)
    x0, x1 = XV - 2.825, XV - 2.155; xs = np.linspace(x0, x1, 12); rinne(mb, M, S, xs, 3.064)
    a, b, c, d = GITTER_SEITE; g = box(XV - c + 0.035, b + 0.035, XV - a - 0.035, d - 0.035); laibung(mb, S, g, 0.05, M["lack_innen"], step=0.08); region(mb, S, g, M["nische"], ga, gb, off=-0.045)
    lamellen(mb, M["lack"], S, g.bounds[0], g.bounds[2], g.bounds[1], g.bounds[3], 9)
    # Platten vor der Tür: Anschlussdose und Klappe (Zeichnung), Griffmulde
    n = np.array([0.0, s, 0.0]); at = lambda xd, z, o=0.0: S.place(np.array([XV - xd]), np.array([z]), o)[0]; p = at(1.943, 1.436)          # graue Platte mit vier Schrauben und Vierkantöffnung (Foto 4462 505)
    add_box(mb, M["schuerze"], (0.150, 0.024, 0.250), p + n * 0.006, r=0.006); add_box(mb, M["fuge"], (0.054, 0.003, 0.054), p + n * 0.0185, r=0.0)
    for dx in (-0.034, 0.034):
        for dz in (-0.096, 0.096): schraube(mb, M["schraube"], p + n * 0.018 + [dx, 0, dz], n, r=0.013, h=0.006)
    g = rrect(XV - 1.574, 1.340, XV - 1.320, 1.560, 0.014); region(mb, S, rand_innen(g, 0.010), M["fuge"], ga, gb, off=0.0012); region(mb, S, box(XV - 1.560, 1.412, XV - 1.538, 1.480), M["fuge"], ga, gb, off=0.0014)          # Klappe mit Dichtung und Griffmulde
    p = at(1.735, 1.440); add_box(mb, M["lack"], (0.112, 0.022, 0.140), p + n * 0.004, r=0.008); add_lathe(mb, M["fuge"], [(0.0, 0.0155), (0.031, 0.0155), (0.034, 0.0150)], 18, mat4(bau.frame_from_axis(n), p), smooth=False)          # Steckdose
    for dx in (-0.045, 0.045):
        for dz in (-0.058, 0.058): schraube(mb, M["schraube_dunkel"], p + n * 0.015 + [dx, 0, dz], n, r=0.006, h=0.003)
    region(mb, S, Point(XV - 1.480, 0.832).buffer(0.047), M["fuge"], ga, gb, off=0.0012)          # Öffnung in der Schürze
    # Umkantung unten
    k = [q for q in MA.UNTEN_EW if q[0] < MA.X_KOPF] ; xs = XV - np.array([q[0] for q in k]); zs = np.array([q[1] for q in k]); P = S.surface(xs, zs); Q = P.copy(); Q[:, 1] -= s * 0.045; n = len(k); R = np.concatenate([P, Q]); mb.add(R, [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], M["schuerze"], flip_to=np.tile([0, 0, -1.0], (2 * n, 1)))
    th = np.linspace(0.16, 1.42, 24); y = np.sin(th) * 0.0; xs = np.linspace(0.12, 1.328, 30); yk = FL.y_wange(xs, np.full(30, 0.561)); zu = np.interp(yk, [q[0] for q in UNTEN_V], [q[1] for q in UNTEN_V]); P = np.stack([XV - xs, s * yk, zu], 1); N = FL.n_wange(P); Q = P - N * 0.05; Q[:, 2] = zu; m = P[:, 1] * s > 0.770; P, Q = P[m], Q[m]; n = len(P); mb.add(np.concatenate([P, Q]), [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], M["schuerze"], flip_to=np.tile([0, 0, -1.0], (2 * n, 1)))


def lamellen(mb, mat, S, x0, x1, z0, z1, n, anteil=0.50):
    """n waagerechte, leicht geneigte Lamellen bündig in einer Öffnung der Seitenwand oder Dachschulter."""
    h = (z1 - z0) / n; xs = np.linspace(x0, x1, 4)
    for k in range(n):
        zo = z0 + h * (k + 1) - h * 0.12; zu = zo - h * anteil; A, B = S.place(xs, np.full(4, zo), -0.001), S.place(xs, np.full(4, zu), 0.001); N = S.normal(xs, np.full(4, zu)); C = B - N * 0.022; Q = np.concatenate([A, B, C]); mb.add(Q, [(4 * r + i, 4 * r + i + 1, 4 * r + 5 + i, 4 * r + 4 + i) for r in range(2) for i in range(3)], mat, flip_to=np.concatenate([N, N - [0, 0, 0.6], np.tile([0, 0, -1.0], (4, 1))]))


def rinne(mb, M, S, xs, z):
    """Kurze Regenrinne in Wagenfarbe über Tür oder Fenster (Winkelprofil)."""
    n = len(xs); prof = [(0.0, 0.016), (0.030, 0.018), (0.034, 0.012), (0.034, -0.014), (0.028, -0.016), (0.027, 0.006), (0.0, 0.004)]; k = len(prof); P = np.stack([S.place(xs, np.full(n, z + dz), 0.0) + np.outer(np.full(n, o), [0, S.side, 0]) for o, dz in prof], 1)
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]; c = P.mean(1, keepdims=True); mb.add(P.reshape(-1, 3), F, M["lack"], flip_to=(P - c).reshape(-1, 3))
    for i in (0, n - 1): mb.add(P[i], [tuple(range(k))], M["lack"], flip_to=np.tile([-1.0 if i == 0 else 1.0, 0, 0], (k, 1)))


def _nische(mb, M):
    """Kupplungsnische: schwarze Rahmenplatte mit U-förmigem Ausschnitt, Aufprallelemente, Makrofone, Schrauben."""
    X = lambda xd: XV - xd; to = lambda xd: bau.plane_map((X(xd), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    ring_wand(mb, KV, NISCHE.intersection(box(-1.5, 0.45, 1.5, 1.436)), X(0.34), M["schuerze"], 0.05)          # Laibung der Öffnung
    u = [(0.445, 1.50), (0.445, 1.00)] + [(0.445 * math.cos(t), 1.00 - 0.435 * math.sin(t)) for t in np.linspace(0, math.pi, 25)[1:-1]] + [(-0.445, 1.00), (-0.445, 1.50)]; loch = Polygon(u); platte = box(-0.99, 0.46, 0.99, 1.47).difference(loch); bau.extrude_2d(mb, M["pflug"], platte, 0.035, to(0.205))
    hinten = NISCHE.buffer(0.02).intersection(box(-1.5, 0.46, 1.5, 1.47)).difference(box(-0.985, 0.0, 0.985, 2.0)); [bau.extrude_2d(mb, M["nische"], g, 0.01, to(0.330)) for g in bau.as_polys(hinten)]
    for s in (1, -1):          # aufgesetzte Seitenplatten mit Schrauben
        bau.extrude_2d(mb, M["pflug"], smooth_poly([(s * 0.452, 1.440), (s * 0.60, 1.440), (s * 0.60, 1.31), (s * 0.545, 1.27), (s * 0.545, 0.62), (s * 0.452, 0.62)], 0.02, 3), 0.018, to(0.172))
        for y, z in ((0.561, 1.370), (0.497, 1.404), (0.497, 1.329), (0.588, 1.223), (0.591, 0.820)): sechskant(mb, M, (X(0.150 if z > 1.3 else 0.128), s * y, z), (1, 0, 0), 0.017)
        # Aufprallelement: Kasten mit sechs Rippen
        g = Polygon([(s * 0.622, 0.752), (s * 1.045, 0.752), (s * 1.045, 1.284), (s * 0.622, 1.284)]); bau.extrude_2d(mb, M["puffer"], shapely.geometry.polygon.orient(g), 0.30, to(0.252)); add_box(mb, M["puffer"], (0.24, 0.055, 0.50), (X(0.16), s * 1.068, 1.017), r=0.006)
        for k in range(6): z = 1.268 - 0.100 * k; add_box(mb, M["puffer"], (0.030, 0.378, 0.020), (X(-0.060), s * 0.832, z), r=0.005); add_box(mb, M["puffer"], (0.022, 0.400, 0.006), (X(-0.055), s * 0.832, z + 0.011), r=0.001)
        add_box(mb, M["puffer"], (0.05, 0.10, 0.44), (X(0.10), s * 0.592, 1.02), r=0.004)
    # Innenraum der Nische
    r = smooth_poly([(-0.99, 0.46), (0.99, 0.46), (0.99, 1.47), (-0.99, 1.47)], 0.02, 3); c = np.asarray(shapely.geometry.polygon.orient(r, 1.0).exterior.coords)[:-1]; n = len(c); P = np.concatenate([np.column_stack([np.full(n, X(0.24)), c]), np.column_stack([np.full(n, X(1.45)), c])]); mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["nische"], flip_to=np.array([X(0.8), 0, 0.97]) - P)
    p2, t2 = bau.triangulate_2d(r); mb.add(np.column_stack([np.full(len(p2), X(1.45)), p2]), t2.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(p2), 1)))
    for y, z, rr in ((-0.129, 1.361, 0.071), (0.154, 1.360, 0.106)):          # Makrofone mit Gewebe
        T = mat4(bau.rot_y(math.pi / 2), (X(0.24), y, z)); add_lathe(mb, M["schraube"], [(rr * 0.90, 0.0), (rr * 0.93, 0.012), (rr * 1.0, 0.012), (rr * 1.02, 0.0), (rr * 1.02, -0.10)], 32, T); add_lathe(mb, M["gewebe"], [(0.0, 0.010), (rr * 0.6, 0.007), (rr * 0.92, 0.002)], 32, T); add_lathe(mb, M["kupplung"], [(rr * 1.0, -0.02), (rr * 0.8, -0.16), (rr * 0.3, -0.26), (0.0, -0.26)], 20, T)
    # Schläuche und Leitungen
    for pts, rr, mat in (([(X(0.35), -0.36, 1.30), (X(0.16), -0.36, 1.15), (X(0.10), -0.32, 0.98), (X(0.12), -0.22, 0.86), (X(0.45), -0.12, 0.80)], 0.016, "kabel"), ([(X(0.40), 0.33, 1.42), (X(0.24), 0.33, 1.20), (X(0.24), 0.33, 0.92), (X(0.55), 0.28, 0.76)], 0.012, "kabel"), ([(X(0.45), -0.30, 1.40), (X(0.28), -0.29, 1.22), (X(0.20), -0.24, 1.10), (X(0.05), -0.20, 1.06)], 0.010, "kabel"), ([(X(0.45), 0.24, 1.38), (X(0.20), 0.27, 1.25), (X(-0.02), 0.27, 1.12), (X(-0.10), 0.26, 1.06)], 0.008, "kabel_rot")): bau.tube(mb, M[mat], bau.fillet_path(pts, 0.06), rr, 8)
    for z in (1.140, 0.885): sechskant(mb, M, (X(0.24), 0.372, z), (1, 0, 0), 0.026, 0.03)
    add_box(mb, M["kupplung"], (0.10, 0.14, 0.12), (X(0.20), -0.26, 1.02), r=0.01)


PFLUG_Y, PFLUG_ZU = [0.0, 0.55, 0.80, 0.90, 0.972, 1.040, 1.100, 1.165], [0.243, 0.246, 0.262, 0.288, 0.327, 0.372, 0.418, 0.470]


def _pflug(mb, M):
    """Bahnräumer: gebogenes Blech (Umriss aus dem Frontfoto, Tiefe aus p530), oben abgekantet, Boden zur Rahmenplatte."""
    n = 49; t = np.linspace(-1, 1, n) * 1.30; y = 1.165 * np.sin(t) / math.sin(1.30); xd = -0.055 + 0.90 * (1 - np.cos(t)) / (1 - math.cos(1.30)); zo = np.full(n, 0.524); zu = np.interp(np.abs(y), PFLUG_Y, PFLUG_ZU); x = XV - xd
    N = np.stack([np.cos(t), np.sin(t), np.zeros(n)], 1); prof = [(-0.20, zo + 0.030, (0, 0, 1)), (-0.014, zo + 0.012, (0, 0, 1)), (0.0, zo, (1, 0, 0.4)), (0.0, np.maximum(zu + 0.047, zu), (1, 0, 0)), (0.010, zu, (1, 0, -0.3)), (-0.05, zu - 0.004, (0, 0, -1))]
    P = np.stack([np.stack([x + N[:, 0] * o, y + N[:, 1] * o, z], 1) for o, z, _ in prof], 0); NN = np.stack([N * a[0] + np.array([0, 0, 1.0]) * a[2] for _, _, a in prof], 0); k = len(prof); F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(k - 1) for j in range(n - 1)]; mb.add(P.reshape(-1, 3), F, M["pflug"], flip_to=NN.reshape(-1, 3))
    b = P[1:5] - N[None] * 0.02; m = b.shape[0]; mb.add(b.reshape(-1, 3), [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)], M["pflug"], flip_to=np.tile(-N, (m, 1)))
    # Deckblech zwischen Räumer und Rahmenplatte, dunkler Abschluss nach unten
    a = P[0]; q = np.stack([np.minimum(a[:, 0], XV - 0.20), np.clip(a[:, 1], -1.0, 1.0), np.full(n, 0.556)], 1); mb.add(np.concatenate([a, q]), [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], M["pflug"], flip_to=np.tile([0, 0, 1.0], (2 * n, 1)))
    add_box(mb, M["nische"], (1.25, 1.96, 0.02), (XV - 0.86, 0, 0.462)); add_box(mb, M["nische"], (0.70, 2.36, 0.09), (XV - 1.00, 0, 0.517))
    for s in (1, -1): add_box(mb, M["pflug"], (0.55, 0.035, 0.20), (XV - 0.62, s * 0.70, 0.40), r=0.006)


# ====================================================================== Wischer
WISCH_WINKEL = 74.0
_AL, _AR, _TL, _TR = np.array([-0.046, 2.112]), np.array([0.047, 2.112]), np.array([0.523, 2.838]), np.array([0.614, 2.842])


def baue_wischer(M):
    """Zwei parallele Arme und senkrechtes Wischerblatt. Rückgabe Liste (Name, Netz, Drehpunkt, Achse, elternlos/Arm)."""
    out = []; ax = _px(KV, 0.0, 2.45)[1]
    for nm, a, b in (("Arm1", _AL, _TL), ("Arm2", _AR, _TR)):
        mb = MeshBuilder(); t = np.linspace(0, 1, 24)[:, None]; q = a + (b - a) * t; off = np.interp(t[:, 0], [0, 0.10, 0.5, 1.0], [0.030, 0.055, 0.062, 0.055]); P = KV.place(q[:, 0], q[:, 1], off); bau.tube(mb, M["gummi"], P[:14], 0.0125, 8); bau.tube(mb, M["gummi"], P[13:], 0.0060, 8)
        p, n = _px(KV, *a, 0.0); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.052), (0.013, 0.050), (0.020, 0.040), (0.021, 0.0)], 16, mat4(bau.frame_from_axis(n), p)); add_box(mb, M["gummi"], (0.026, 0.030, 0.075), P[-1], r=0.006, rot=bau.rot_y(math.radians(-24)))
        mb.localize(p); out.append((nm, mb, p, ax))
    mb = MeshBuilder(); z = np.linspace(3.232, 2.330, 26); y = np.interp(z, [2.33, 3.232], [0.566, 0.547]); B = KV.place(y, z, 0.030); G = KV.place(y, z, 0.010); bau.tube(mb, M["gummi"], B, 0.0065, 6); bau.tube(mb, M["fuge"], G, 0.0045, 6)
    for f in (0.03, 0.18, 0.36, 0.60, 0.80, 0.97): i = int(f * 25); bau.tube(mb, M["gummi"], np.array([B[i], G[i]]), 0.0075, 6)
    g = KV.place(np.array([0.520, 0.565, 0.620]), np.array([2.838, 2.842, 2.844]), 0.056); bau.tube(mb, M["gummi"], g, 0.010, 8); m = KV.place(np.array([0.566, 0.560]), np.array([2.842, 2.780]), np.array([0.056, 0.032])); bau.tube(mb, M["gummi"], m, 0.009, 8); c = KV.place(np.array([0.566, 0.566]), np.array([2.90, 2.79]), 0.045); bau.tube(mb, M["gummi"], c, 0.012, 6)
    p = _px(KV, *_TL, 0.055)[0]; mb.localize(p); out.append(("Blatt", mb, p, ax)); return out


# ====================================================================== Scharfenbergkupplung
def baue_kupplung(mb, me, M):
    """Scharfenbergkupplung Typ 10: Stirnplatte mit Kegel (rechts am Zug) und Trichter, Kontaktkasten oben (eigenes Netz me), Führungshorn."""
    z = MA.Z_KUPPLUNG; X = lambda d: MA.X_KUPPLUNG + d; to = bau.plane_map((X(0), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)); K = M["kupplung_hell"]
    kc, tc = np.array([-0.098, 0.0]), np.array([0.113, 0.0]); tri = Point(*tc).buffer(0.098, quad_segs=10); augen = [Point(0.004, 0.108).buffer(0.021), Point(0.004, -0.118).buffer(0.021)]
    rahmen = smooth_poly([(-0.232, 0.140), (0.252, 0.140), (0.252, -0.135), (0.150, -0.140), (0.055, -0.172), (-0.060, -0.140), (-0.232, -0.135)], 0.016, 4); bau.extrude_2d(mb, K, rahmen.difference(unary_union([tri] + augen)), 0.050, bau.plane_map((X(-0.050), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    r0 = bau.densify_ring(np.asarray(tri.exterior.coords), 0.03); r1 = tc + (r0 - tc) * 0.62; n = len(r0); P = np.concatenate([to(r0, 0.0), to(r1, -0.19)]); mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["kupplung"], flip_to=to(np.tile([tc], (2 * n, 1)), -0.05) - P); p2, t2 = bau.triangulate_2d(Polygon(r1)); mb.add(to(p2, -0.19), t2.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(p2), 1)))
    add_box(mb, M["schraube_dunkel"], (0.12, 0.055, 0.022), (X(-0.075), 0.055, z), r=0.006); add_box(mb, M["messing"], (0.03, 0.045, 0.035), (X(-0.12), 0.135, z + 0.03), r=0.005); add_box(mb, K, (0.03, 0.03, 0.08), (X(-0.10), 0.160, z - 0.02), r=0.008)
    prof = [(0.105, 0.0), (0.104, 0.018), (0.097, 0.050), (0.082, 0.085), (0.062, 0.112), (0.044, 0.128), (0.0, 0.132)]; add_lathe(mb, M["kegel"], prof, 28, mat4(bau.rot_y(math.pi / 2), (X(0), kc[0], z))); add_box(mb, M["fuge"], (0.09, 0.075, 0.075), (X(0.090), kc[0] + 0.022, z)); add_box(mb, M["kupplung"], (0.05, 0.030, 0.085), (X(0.112), kc[0] + 0.006, z), r=0.006)
    for a in (0.108, -0.118): add_lathe(mb, M["messing"], [(0.0, -0.02), (0.012, -0.02), (0.013, 0.006), (0.021, 0.006), (0.021, -0.01)], 20, mat4(bau.rot_y(math.pi / 2), (X(0.0), 0.004, z + a)))
    bau.tube(mb, M["kupplung"], bau.fillet_path([(X(-0.03), 0.020, z - 0.150), (X(0.05), 0.030, z - 0.158), (X(0.15), 0.095, z - 0.215), (X(0.245), 0.185, z - 0.305)], 0.06), 0.0165, 10)
    bau.extrude_2d(mb, K, smooth_poly([(-0.225, -0.100), (-0.225, -0.142), (-0.300, -0.160), (-0.400, -0.160), (-0.400, -0.138), (-0.300, -0.130)], 0.008, 3), 0.030, bau.plane_map((X(-0.045), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0))); add_box(mb, K, (0.03, 0.045, 0.135), (X(-0.06), -0.372, z - 0.125), r=0.004)
    add_box(mb, M["kupplung"], (0.24, 0.42, 0.25), (X(-0.170), 0.01, z), r=0.03); bau.cylinder(mb, M["kupplung"], (X(-0.25), 0, z), (X(-1.55), 0, z - 0.02), 0.090, 20); bau.cylinder(mb, M["kupplung"], (X(-0.62), 0, z), (X(-0.68), 0, z), 0.145, 24)
    for s in (-1, 1):
        bau.cylinder(mb, M["schraube_dunkel"], (X(-0.30), s * 0.15, z - 0.05), (X(-1.10), s * 0.15, z - 0.05), 0.026, 10); bau.tube(mb, M["kabel"], bau.fillet_path([(X(-0.16), s * 0.10, z - 0.13), (X(-0.24), s * 0.14, z - 0.26), (X(-0.62), s * 0.22, z - 0.28), (X(-1.25), s * 0.36, z - 0.16)], 0.10), 0.018, 8)
        for k in (-1, 1): schraube(mb, M["schraube"], np.array([X(0.0), s * 0.214 + 0.01, z + k * 0.113]), np.array([1.0, 0, 0]), r=0.012, h=0.006)
    # Kontaktkasten oben, federnd gelagert: Walze mit Klappe, Schilder kommen aus beschriftunghc
    zk = z + 0.245
    for g in ([(X(-0.02) + 0.055 * math.sin(a), zk + 0.048 * math.cos(a)) for a in np.linspace(0.0, math.pi, 13)] + [(X(-0.30), zk - 0.048), (X(-0.30), zk + 0.048)],):
        ring = np.array(g); k = len(ring); P = np.concatenate([np.column_stack([ring[:, 0], np.full(k, y), ring[:, 1]]) for y in (-0.212, 0.218)]); c = np.array([X(-0.14), 0, zk]); W = P - c; W[:, 1] = 0; me.add(P, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], M["kontaktkasten"], flip_to=W)
        for j, y in ((0, -1.0), (1, 1.0)): me.add(P[j * k:(j + 1) * k], [tuple(range(k))], M["kontaktkasten"], flip_to=np.tile([0, y, 0], (k, 1)))
    for s in (-1, 1): add_box(me, M["kupplung"], (0.20, 0.018, 0.115), (X(-0.09), 0.003 + s * 0.236, zk - 0.004), r=0.006); bau.cylinder(me, M["schraube"], (X(-0.05), 0.003 + s * 0.226, zk - 0.03), (X(-0.05), 0.003 + s * 0.262, zk - 0.03), 0.012, 10)
    add_box(mb, M["kontaktkasten"], (0.26, 0.43, 0.055), (X(-0.16), 0.003, zk - 0.082), r=0.006)
    for y in (-0.16, -0.055, 0.09, 0.185): bau.cylinder(mb, M["schraube"], (X(-0.03), y, zk - 0.082), (X(-0.012), y, zk - 0.082), 0.011, 10)
    bau.tube(mb, M["griff_rot"], bau.fillet_path([(X(-0.05), 0.275, z + 0.03), (X(-0.03), 0.285, z - 0.06), (X(-0.04), 0.315, z - 0.17)], 0.03), 0.006, 6)
