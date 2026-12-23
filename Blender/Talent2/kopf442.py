"""Kopf des Talent 2 (442 270 / 442 770): Haut mit Maske, Fugen und Stoßleiste, Frontscheibe mit Anzeigefeld, Leuchten,
Wischermulde, Makrofonschlitze, unten offene Kupplungsnische, Aufkletterschutz, Bahnräumer, Dachverkleidung, Wischer, Kupplung.
Umrisse aus den beiden ausgeglichenen Fotos (y, z) und (s, z), siehe README."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union

import flaechen442 as FL
import bau
import masse442 as MA
from bau import MeshBuilder, add_lathe, add_box, mat4, rrect, smooth_poly
from flaechen442 import laibung, flaeche, XV, W, FORM
from wagen import rand_innen
import kopfhc as KH
from kopfhc import schraube, ring_wand

KV = FL.KopfVorn()
YZ, XZ, XY = (1, 2), (0, 2), (0, 1)
GA, GB = np.arange(-1.5, 1.51, 0.06), np.arange(0.4, 4.3, 0.05)
GX, GZ = np.arange(8.8, 12.0, 0.08), np.arange(0.4, 4.2, 0.08)


def spiegel(pts): return Polygon(list(pts) + [(-a, b) for a, b in list(pts)[::-1]]).buffer(0)


def linie(pts, b=0.011): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


def sx(pts): return [(XV - a, b) for a, b in pts]


def um(g, s): return g if s > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))


# ---------------------------------------------------------------- Umrisse in der Vorderansicht
def _scheibe_umriss():
    (yu, zu), (yo, zo) = MA.SCHEIBE_L; zum, zom = MA.SCHEIBE_ZM; t = np.linspace(1, 0, 13); return smooth_poly(list(spiegel([(yu * a, zum + (zu - zum) * a * a) for a in t[::-1]] + [(yo * a, zom + (zo - zom) * a * a) for a in t]).exterior.coords)[:-1], 0.012, 4)


SCHEIBE = _scheibe_umriss()
SICHT = smooth_poly(list(spiegel(MA.SICHT).exterior.coords)[:-1], 0.022, 5)
ANZEIGE = smooth_poly(list(spiegel(MA.ANZEIGE_FELD).exterior.coords)[:-1], 0.012, 4)
MASKE = unary_union([spiegel(MA.MASKE_L + [(MA.MASKE_L[-1][0], 4.3)]), box(-1.6, 3.560, 1.6, 4.3)])
KASTEN = Polygon(FL.glatt(MA.SPITZE_KASTEN, 5)).buffer(0)
LICHT = smooth_poly(MA.LICHT, 0.020, 5)
KLAPPE = MA.KLAPPE
MULDE = smooth_poly(list(spiegel(MA.MULDE).exterior.coords)[:-1], 0.018, 4)
SCHLITZE = [um(rrect(a, z - MA.SCHLITZ_H / 2, b, z + MA.SCHLITZ_H / 2, MA.SCHLITZ_H / 2 - 0.001, 5), s) for a, b, z in MA.SCHLITZE for s in (1, -1)]
_n = MA.NISCHE; NISCHE = rrect(-_n[0], 0.0, _n[0], _n[1], 0.045, 6)
SCHRAEGE = Polygon([(0.62, 0.735), (0.625, 0.733), (0.692, 0.598), (0.62, 0.598)])          # Leistenenden an der Nische nach unten außen abgeschrägt
UNTEN = Polygon(sx(MA.UNTEN_KOPF) + [(XV - 6, -1), (XV + 1, -1)]).buffer(0)
BAND = Polygon(sx(MA.BAND_VORN[:-1] + [(2.83, 2.990), (2.83, MA.BAND_H[0])])).buffer(0)
TASCHE = rrect(XV - MA.TASCHE[2], MA.TASCHE[1], XV - MA.TASCHE[0], MA.TASCHE[3], 0.055, 5)


def haut():
    """Kopfnetz mit Zonen: lack, maske, leiste, fuge; Öffnungen fallen weg."""
    H = FL.kopfnetz(); H.zone(YZ, MASKE, "maske"); H.zone(YZ, SCHEIBE, "weg"); H.zone(XZ, UNTEN, "weg"); H.zone(YZ, NISCHE, "weg", lambda c, n: c[:, 0] > XV - 1.6)
    H.zone(XZ, box(XV - 4, 0, XV, MA.Z_ROT_V), "leiste", nur=("lack",)); H.zone(XZ, box(XV - 4, MA.Z_NUT - 0.006, XV, MA.Z_NUT + 0.006), "fuge", nur=("leiste",))
    for s in (1, -1):
        H.zone(YZ, um(SCHRAEGE, s), "weg"); H.zone(YZ, um(LICHT, s), "weg"); f = MA.FUGE_VORN; H.zone(YZ, um(linie(f), s), "fuge", nur=("lack",)); H.zone(XZ, linie(sx(MA.FUGE_SEITE)), "fuge", lambda c, n, s=s: c[:, 1] * s > 1.1, nur=("lack", "leiste"))
        H.zone(XZ, TASCHE, "weg", lambda c, n, s=s: c[:, 1] * s > 0.5); H.zone(XZ, BAND, "band", lambda c, n, s=s: c[:, 1] * s > 0.8, nur=("lack",))
    for g in SCHLITZE + [MULDE, KASTEN]: H.zone(YZ, g, "weg")
    k = KLAPPE + [(-a, b) for a, b in KLAPPE[-2::-1]]; H.zone(YZ, linie(k, 0.010), "fuge", nur=("lack",)); H.zone(XZ, box(XV - 2.805, 0, XV - 2.792, 5), "fuge", nur=("lack", "leiste")); return H


def _px(surf, a, b, off=0.0): return surf.place(np.array([a]), np.array([b]), off)[0], surf.normal(np.array([a]), np.array([b]))[0]


def baue_kopf(mbs, M, w):
    """Kopf in die MeshBuilder legen: kasten, glas, licht_spitze, licht_schluss, licht_fern."""
    mb, gl = mbs["kasten"], mbs["glas"]; H = haut(); H.bauen(mb, {"lack": M["lack"], "maske": M["maske"], "leiste": M["leiste"], "band": M["band"], "fuge": M["fuge"]}, FL.n_kopf)
    _scheibe(mb, gl, M); _spitzenlicht(mbs, M); _front(mb, M); _nische(mb, M); _pflug(mb, M); _unterkante(mb, M); _verkleidung(mb, M)
    for s in (1, -1): _scheinwerfer(mbs, M, s); _klemm(mb, M, s); _tasche(mb, M, s)
    return H


def _scheibe(mb, gl, M):
    laibung(mb, KV, SCHEIBE, 0.030, M["fuge"], step=0.05); g = SCHEIBE.buffer(-0.006, join_style=1); flaeche(mb, KV, SCHEIBE.difference(g.buffer(-0.01)), M["gummi"], GA, GB, off=-0.006); offen = unary_union([SICHT, ANZEIGE]); flaeche(mb, KV, g.difference(offen), M["siebdruck"], GA, GB, off=-0.002)
    for f in (SICHT, ANZEIGE): flaeche(gl, KV, f, M["glas_front"], GA, GB, off=-0.002)
    flaeche(mb, KV, ANZEIGE.buffer(0.015), M["anzeige_feld"], GA, GB, off=-0.050); laibung(mb, KV, ANZEIGE.buffer(0.012), 0.048, M["anzeige_feld"], step=0.08, off0=-0.004)
    flaeche(mb, KV, SCHEIBE.buffer(0.04).difference(SICHT.buffer(0.006)), M["fuge"], GA, GB, off=-0.052, innen=True)          # Rahmen von innen


def led_feld(mbs, M, mitte, n, r, rot=True, teilung=0.0245, tiefe=0.030, ring=True):
    """Runder LED-Strahler: Trichter, Platine, weiße und dazwischen rote Leuchtdioden. n = Achse nach vorn."""
    mb = mbs["kasten"]; T = mat4(bau.frame_from_axis(n), mitte); add_lathe(mb, M["leuchte_dunkel"], [(0.0, -tiefe), (r, -tiefe)], 26, T, smooth=False); add_lathe(mb, M["leuchte_platte"], [(r, -tiefe), (r * 1.03, 0.0)], 26, T)
    if ring: add_lathe(mb, M["schraube"], [(r * 1.03, 0.0), (r * 1.05, 0.004), (r * 1.10, 0.004), (r * 1.13, -0.004)], 26, T)
    R = bau.frame_from_axis(n); P = [(i * teilung + (j % 2) * teilung / 2, j * teilung * 0.866) for i in range(-8, 9) for j in range(-8, 9)]; W1 = [p for p in P if math.hypot(*p) < r - teilung * 0.42]; q = r * 2
    for a, b in W1: p = mitte + R @ np.array([a, b, -tiefe]); add_lathe(mbs["licht_spitze"], M["licht_spitze"], [(0.0, 0.0085), (0.0060, 0.0062), (0.0088, 0.0)], 8, mat4(R, p))
    if rot:
        for a, b in [(a + teilung / 2, b + teilung * 0.289) for a, b in P]:
            if math.hypot(a, b) < r - teilung * 0.4: p = mitte + R @ np.array([a, b, -tiefe]); add_lathe(mbs["licht_schluss"], M["licht_schluss"], [(0.0, 0.0050), (0.0040, 0.0035), (0.0052, 0.0)], 6, mat4(R, p))


def _spitzenlicht(mbs, M):
    """Oberes Spitzenlicht über der Scheibe: schwarzer Bogenkasten mit rundem LED-Strahler hinter bündigem Glas."""
    mb = mbs["kasten"]; laibung(mb, KV, KASTEN, 0.006, M["fuge"], step=0.04); i = KASTEN.buffer(-0.012, join_style=1); z, r = MA.SPITZE_LAMPE; r = r - 0.004; loch = Point(0, z - 0.004).buffer(1).intersection(Polygon([(r * 1.04 * math.cos(a), z - 0.006 + r * 0.98 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)[:-1]]))
    flaeche(mb, KV, KASTEN.difference(loch), M["leuchte_dunkel"], GA, GB, off=-0.005); n = np.array([math.cos(math.radians(43)), 0.0, math.sin(math.radians(43))]); p, _ = _px(KV, 0.0, z - 0.006); c = p - n * 0.022; laibung(mb, KV, loch, 0.055, M["leuchte_dunkel"], step=0.03, off0=-0.005); led_feld(mbs, M, c, n, r - 0.002, rot=False, tiefe=0.012, ring=False); flaeche(mbs["glas"], KV, loch, M["glas_leuchte"], GA, GB, off=-0.004)


def _scheinwerfer(mbs, M, s):
    """Seitliche Leuchten: dunkle Dichtung, graues Gehäuse, oben Fernlicht mit Reflektor, unten LED-Strahler (Spitzen- und Schlusslicht)."""
    mb = mbs["kasten"]; g = um(LICHT, s); i = g.buffer(-0.022, join_style=1); laibung(mb, KV, g, 0.010, M["fuge"], step=0.03); flaeche(mb, KV, g.difference(i), M["leuchte_dunkel"], GA, GB, off=-0.002); laibung(mb, KV, i, 0.055, M["leuchte_gehaeuse"], step=0.03, off0=-0.002); flaeche(mbs["glas"], KV, i, M["glas_leuchte"], GA, GB, off=-0.003)
    lampen = [(MA.LAMPE_O, 0.056), (MA.LAMPE_U, 0.062)]; ax = np.array([1.0, 0.0, 0.0]); loecher = []
    for (y, z, r), t in lampen: loecher.append(Point(s * y, z).buffer(r * 1.10, quad_segs=8))
    flaeche(mb, KV, i.buffer(0.004).difference(unary_union(loecher)), M["leuchte_gehaeuse"], GA, GB, off=-0.054)
    y, z, r = MA.LAMPE_O; p, n = _px(KV, s * y, z); c = p - n * 0.050 - ax * 0.02; T = mat4(bau.frame_from_axis(ax), c)
    add_lathe(mb, M["reflektor"], [(0.010, -0.052), (r * 0.45, -0.044), (r * 0.75, -0.027), (r * 0.94, 0.002)], 28, T); add_lathe(mb, M["leuchte_gehaeuse"], [(r * 0.94, 0.002), (r, 0.006), (r * 1.10, 0.003), (r * 1.12, -0.06)], 28, T); add_lathe(mbs["licht_fern"], M["licht_fern"], [(0.0, -0.012), (0.012, -0.018), (0.016, -0.030), (0.012, -0.050)], 14, T); add_lathe(mbs["glas"], M["glas_leuchte"], [(0.0, 0.012), (r * 0.5, 0.009), (r * 0.94, 0.003)], 24, T)
    y, z, r = MA.LAMPE_U; p, n = _px(KV, s * y, z); c = p - n * 0.048 - ax * 0.012; led_feld(mbs, M, c, ax, r * 0.97)


def _front(mb, M):
    """Wischermulde, Klappenschrauben, Makrofone hinter den Schlitzen."""
    laibung(mb, KV, MULDE, 0.020, M["lack_innen"], step=0.04); flaeche(mb, KV, MULDE.buffer(0.004), M["maske"], GA, GB, off=-0.020)
    for y, z in ((-0.165, 2.165), (0.165, 2.165), (-0.150, 2.080), (0.150, 2.080), (-0.06, 2.052), (0.06, 2.052)): schraube(mb, M["schraube"], *_px(KV, y, z, -0.020), r=0.0085)
    y, z = MA.SCHRAUBE
    for s in (1, -1): p, n = _px(KV, s * y, z); T = mat4(bau.frame_from_axis(n), p); add_lathe(mb, M["schraube"], [(0.0, 0.001), (0.007, 0.001), (0.0075, 0.0035), (0.013, 0.0035), (0.016, 0.0)], 16, T, smooth=False); add_lathe(mb, M["fuge"], [(0.0, 0.0015), (0.006, 0.0015)], 6, T, smooth=False)
    for g in SCHLITZE: laibung(mb, KV, g, 0.014, M["lack_innen"], step=0.04)
    for s in (1, -1):
        c = np.array([XV - 0.925, s * 0.372, 1.512]); T = mat4(bau.rot_y(math.pi / 2), c); add_lathe(mb, M["schraube"], [(0.052, 0.0), (0.054, 0.012), (0.062, 0.012), (0.064, 0.0), (0.064, -0.08)], 28, T); add_lathe(mb, M["gewebe"], [(0.0, 0.008), (0.03, 0.006), (0.052, 0.002)], 20, T)
        add_box(mb, M["nische"], (0.02, 0.46, 0.27), (XV - 1.04, s * 0.38, 1.512))
        for z in (1.398, 1.626): add_box(mb, M["nische"], (0.11, 0.46, 0.01), (XV - 0.985, s * 0.38, z))
        for y in (0.155, 0.605): add_box(mb, M["nische"], (0.11, 0.01, 0.24), (XV - 0.985, s * y, 1.512))


def _nische(mb, M):
    """Kupplungsnische: rote Seitenwände (25 cm tief), dahinter schwarz; unten offen, Schläuche."""
    b, zo, t = MA.NISCHE; r = 0.045; yb = lambda z: b + 0.067 * np.clip((MA.Z_NUT - z) / 0.135, 0, 1); q = [(-float(yb(z)), z) for z in np.linspace(MA.Z_LEISTE, zo - r, 26)] + [(-b + r * (1 - math.cos(a)), zo - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)[1:]] + [(y, zo) for y in np.linspace(-b + r, b - r, 14)[1:-1]] + [(b - r * (1 - math.cos(a)), zo - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 7)] + [(float(yb(z)), z) for z in np.linspace(zo - r, MA.Z_LEISTE, 26)[1:]]; q = np.array(q)
    P = KV.surface(q[:, 0], q[:, 1]); H = P.copy(); H[:, 0] = np.minimum(P[:, 0] - 0.05, XV - 0.72 - t); n = len(q); m = np.array([0, 0, 1.0])
    for z0, z1, mat in ((0, MA.Z_ROT_V, "leiste"), (MA.Z_ROT_V, 9, "lack")):
        F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1) if z0 <= (q[i, 1] + q[i + 1, 1]) / 2 < z1]; A = np.concatenate([P, H]); c = np.array([0, 0, 0.95]); d = c - A; d[:, 0] = 0; mb.add(A, F, M[mat], flip_to=d)
    x0, x1 = XV - 0.72 - t, XV - 1.72; bb, zz, zu = 0.80, 1.40, 0.555          # schwarzer Innenraum
    K = np.array([(x, y, z) for x in (x0, x1) for y, z in ((-bb, zu), (-bb, zz), (bb, zz), (bb, zu))]); mb.add(K, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)], M["nische"], flip_to=np.array([(x0 + x1) / 2, 0, 0.95]) - K)
    rahmen = box(-bb, zu, bb, zz).difference(rrect(-b, 0.2, b, zo, r, 5)); bau.extrude_2d(mb, M["nische"], rahmen, 0.004, bau.plane_map((x0 - 0.002, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    X = lambda s: XV - s; zv = [(X(1.65), -0.42, 1.02), (X(1.35), -0.44, 0.92), (X(1.02), -0.43, 0.66), (X(0.92), -0.33, 0.575), (X(0.80), -0.20, 0.585), (X(0.62), -0.12, 0.74), (X(0.45), -0.10, 0.86)]; bau.tube(mb, M["schlauch"], bau.fillet_path(zv, 0.10), 0.022, 10)
    for pts, rr, mat in (([(X(1.60), 0.40, 1.05), (X(1.20), 0.42, 0.86), (X(0.98), 0.34, 0.64), (X(0.70), 0.18, 0.72), (X(0.42), 0.12, 0.86)], 0.016, "kabel"), ([(X(1.60), -0.30, 1.32), (X(1.10), -0.33, 1.28), (X(0.70), -0.30, 1.26), (X(0.34), -0.20, 1.22)], 0.013, "kabel"), ([(X(1.60), 0.28, 1.30), (X(1.05), 0.32, 1.22), (X(0.55), 0.30, 1.24), (X(0.30), 0.22, 1.22)], 0.013, "kabel")): bau.tube(mb, M[mat], bau.fillet_path(pts, 0.10), rr, 8)
    for y in (-0.52, 0.52): add_box(mb, M["kupplung"], (0.12, 0.10, 0.34), (X(1.50), y, 0.98), r=0.01)
    add_box(mb, M["kupplung"], (0.06, 0.90, 0.10), (X(1.62), 0, 1.16), r=0.01)


def _klemm(mb, M, s):
    """Aufkletterschutz: Kasten mit Rippen in dunkler Dichtung."""
    y0, y1, z0, z1 = MA.KLEMM; g = rrect(y0, z0, y1, z1, 0.030, 5); f = MA.S_KLEMM; to = lambda xs: bau.plane_map((XV - xs, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)); o = lambda q: shapely.geometry.polygon.orient(um(q, s))
    bau.extrude_2d(mb, M["fuge"], o(g.buffer(0.013)), 0.36, to(1.05)); bau.extrude_2d(mb, M["puffer"], o(g), 0.44, to(f + 0.018 + 0.44)); n = 6; h = (z1 - z0 - 0.036) / (n - 1); yk = np.linspace(y0 + 0.003, y1 - 0.003, 3)
    for k in range(n):          # Rippe: oben gerundet, unten flach auslaufend
        z = z1 - 0.018 - k * h; prof = [(f + 0.020, z + 0.016), (f + 0.004, z + 0.013), (f, z + 0.006), (f, z - 0.001), (f + 0.004, z - 0.007), (f + 0.018, z - min(h * 0.62, 0.05))]; P = np.array([(XV - a, s * y, max(b, z0 + 0.002)) for y in (yk[0], yk[-1]) for a, b in prof]); m = len(prof); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], M["puffer"], flip_to=np.tile([(0.3, 0, 1.0), (0.8, 0, 0.7), (1.0, 0, 0.2), (1.0, 0, -0.2), (0.8, 0, -0.6), (0.5, 0, -0.7)], (2, 1)))
        for y, sg in ((yk[0], -s), (yk[-1], s)): mb.add(np.array([(XV - a, s * y, max(b, z0 + 0.002)) for a, b in prof]), [tuple(range(m))], M["puffer"], flip_to=np.tile([0, float(sg), 0], (m, 1)))


def _tasche(mb, M, s):
    S = FL.KopfSeite(s); laibung(mb, S, TASCHE, 0.045, M["lack"], step=0.03); flaeche(mb, S, TASCHE.buffer(0.002), M["lack_innen"], GX, GZ, off=-0.045)


def _pflug(mb, M):
    """Bahnräumer: gebogenes Blech unter der Stoßleiste, seitlich gerundet, mit Kante und Haltern."""
    kante = FL.glatt([(1.255, 0.555), (1.240, 0.47), (1.195, 0.37), (1.120, 0.275), (1.030, 0.215)], 4); g = Polygon([(a, b) for a, b in kante] + [(-a, b) for a, b in kante[::-1]]).buffer(0); sk = lambda y: 1.180 + 0.245 * (np.abs(y) / 1.03) ** 2.2
    uv, T = bau.tessellate(g, np.linspace(-1.26, 1.26, 43), np.array([0.32, 0.44])); lean = lambda z: 0.030 * (0.555 - z) / 0.34; x = XV - sk(uv[:, 0]) - lean(uv[:, 1]); h = 1e-3; dy = (sk(uv[:, 0] + h) - sk(uv[:, 0] - h)) / (2 * h); N = np.stack([np.ones(len(uv)), dy, np.full(len(uv), -0.088)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); P = np.stack([x, uv[:, 0], uv[:, 1]], 1); mb.add(P, T.tolist(), M["pflug"], normals=N, flip_to=N); mb.add(P - N * 0.012, T.tolist(), M["pflug"], normals=-N, flip_to=-N)
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords), 0.10); n = len(c); A = np.stack([XV - sk(c[:, 0]) - lean(c[:, 1]), c[:, 0], c[:, 1]], 1); B = A - [0.012, 0, 0]; W2 = np.column_stack([0 * c[:, 0], c - [0, 0.40]]); mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["pflug"], flip_to=np.concatenate([W2, W2]))
    for s in (1, -1): add_box(mb, M["pflug"], (0.42, 0.05, 0.16), (XV - 1.46, s * 0.72, 0.47), r=0.006); add_box(mb, M["trog_dunkel"], (0.10, 0.10, 0.34), (XV - 1.66, s * 0.72, 0.62), r=0.006)
    y = np.linspace(-1.16, 1.16, 17); a = np.stack([XV - sk(y) - 0.012, y, np.full(17, 0.548)], 1); b = np.stack([np.full(17, XV - 1.70), y, np.full(17, 0.548)], 1); mb.add(np.concatenate([a, b]), [(i, i + 1, 17 + i + 1, 17 + i) for i in range(16)], M["trog_dunkel"], flip_to=np.tile([0, 0, 1.0], (34, 1)))


def _unterkante(mb, M):
    """Unterkante der Stoßleiste und des Kopfes, 6 cm nach innen gekantet; Rückwand über dem Dach."""
    xs = np.array([q[0] for q in MA.UNTEN_KOPF]); zs = np.array([q[1] for q in MA.UNTEN_KOPF]); phi = np.radians(np.linspace(15, 90, 60)); D = np.stack([-np.cos(phi), np.sin(phi), 0 * phi], -1); z = np.full(60, 0.62)
    for _ in range(8): O = np.stack([np.full(60, FL.S_K), 0 * z, z], -1); r = FL._suche(O, D); P = O + D * r[:, None]; z = np.interp(P[:, 0], xs, zs)
    P = P[P[:, 1] > MA.NISCHE[0] + 0.055]; n = len(P)
    for s in (1, -1): A = np.stack([XV - P[:, 0], s * P[:, 1], P[:, 2]], 1); N = FL.n_kopf(A); N[:, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); B = A - N * 0.075; mb.add(np.concatenate([A, B]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["leiste"], flip_to=np.tile([0, 0, -1.0], (2 * n, 1)))
    y = np.linspace(-1.165, 1.165, 41); zo = FORM.z_oben(np.full(41, FL.S_K), np.abs(y)); q = np.vstack([np.stack([y, zo], 1), [(1.165, 3.52), (-1.165, 3.52)]]); p2, t2 = bau.triangulate_2d(Polygon(q).buffer(0)); mb.add(np.column_stack([np.full(len(p2), XV - FL.S_K - 0.002), p2]), t2.tolist(), M["dachgeraet_dunkel"], flip_to=np.tile([-1.0, 0, 0], (len(p2), 1)))


# ====================================================================== Dachverkleidung
class Verkleidung(FL._Karte):
    """Hellgraue Dachverkleidung über (x, t); t = 0 an der Dachkante, 0,62 an der Innenkante."""
    T = 0.62

    def __init__(self, side): self.H, self.G = FL.verkleidungsnetz(side, 53, 53)

    def surface(self, x, t):
        x, t = np.broadcast_arrays(np.asarray(x, float), np.asarray(t, float)); G = self.G; a, b = G.shape[:2]; s = XV - x; u = np.clip((s - MA.VERKLEIDUNG[0]) / (MA.VERKLEIDUNG[1] - MA.VERKLEIDUNG[0]) * (a - 1), 0, a - 1.0001); v = np.clip(t / self.T * (b - 1), 0, b - 1.0001); i, j = u.astype(int), v.astype(int); p, q = (u - i)[..., None], (v - j)[..., None]
        return G[i, j] * (1 - p) * (1 - q) + G[i + 1, j] * p * (1 - q) + G[i, j + 1] * (1 - p) * q + G[i + 1, j + 1] * p * q


def verkleidung_oeffnungen():
    """Lüftungsöffnungen (x, t): Dreiecksfeld hinter der Maske, zwei Spalten schräger Schlitze (Foto 442 270)."""
    drei = smooth_poly(sx([(2.985, 0.052), (3.350, 0.045), (3.390, 0.300), (3.300, 0.262), (2.975, 0.092)]), 0.018, 4); aus = [drei]
    for s0, r0, r1 in ((3.480, 0, 6), (3.860, 0, 6)):
        for k in range(r0, r1): t = 0.045 + 0.062 * k; v = 0.030 * k * 0.0; aus.append(smooth_poly(sx([(s0 + v, t), (s0 + 0.250 + v, t), (s0 + 0.275 + v, t + 0.032), (s0 + 0.025 + v, t + 0.032)]), 0.008, 3))
    return aus


def _verkleidung(mb, M):
    x0, x1 = XV - MA.VERKLEIDUNG[1], XV - MA.VERKLEIDUNG[0]; ga, gb = np.arange(x0, x1, 0.13), np.linspace(0, 0.62, 17)[1:-1]
    for s in (1, -1):
        S = Verkleidung(s); T = S.T; o = verkleidung_oeffnungen(); g = box(x0, 0.004, x1 - 0.008, T); flaeche(mb, S, g.difference(unary_union(o)), M["verkleidung"], ga, gb); flaeche(mb, S, box(x1 - 0.008, 0, x1, T).union(box(x0, 0, x1, 0.004)), M["fuge"], ga, gb, off=-0.004)
        for p in o: laibung(mb, S, p, 0.018, M["verkleidung"], step=0.06)
        flaeche(mb, S, o[0].buffer(0.004), M["gitter"], ga, gb, off=-0.030); flaeche(mb, S, box(XV - 4.18, 0.03, XV - 3.44, 0.42), M["nische"], ga, gb, off=-0.045)
        # Innenkante und hinteres Ende
        xs = np.linspace(x0, x1, 18); A = S.surface(xs, np.full(18, T)); B = A.copy(); B[:, 2] = 3.612; Q = np.concatenate([A, B]); mb.add(Q, [(i, i + 1, 18 + i + 1, 18 + i) for i in range(17)], M["dachgeraet_dunkel"], flip_to=np.tile([0, -float(s), 0], (36, 1)))
        t = np.linspace(0, T, 18); R = S.surface(np.full(18, x0), t)[:, 1:]; q = np.vstack([R, [(s * FL.Y_KLIMA, 3.575)]]); p2, t2 = bau.triangulate_2d(Polygon(q).buffer(0)); mb.add(np.column_stack([np.full(len(p2), x0), p2]), t2.tolist(), M["verkleidung"], flip_to=np.tile([-1.0, 0, 0], (len(p2), 1)))


# ====================================================================== Wischer
WISCH_WINKEL = 78.0


def baue_wischer(M):
    """Parallelogrammwischer: zwei Arme aus der Mulde, senkrechtes Blatt (Lage nach Foto 442 769). Liste (Name, Netz, Drehpunkt, Achse)."""
    out = []; ax = _px(KV, 0.0, 2.5)[1]; AL, AR, TL, TR = np.array([-0.052, 2.100]), np.array([0.030, 2.128]), np.array([0.432, 2.690]), np.array([0.492, 2.704])
    for nm, a, b, r0, r1 in (("Arm1", AR, TR, 0.0150, 0.0110), ("Arm2", AL, TL, 0.0090, 0.0075)):
        mb = MeshBuilder(); t = np.linspace(0, 1, 26)[:, None]; q = a + (b - a) * t; off = np.interp(t[:, 0], [0, 0.10, 0.5, 1.0], [0.026, 0.054, 0.064, 0.054]); P = KV.place(q[:, 0], q[:, 1], off); bau.tube(mb, M["gummi"], P[:16], r0, 8); bau.tube(mb, M["gummi"], P[15:], r1, 8)
        p, n = _px(KV, *a, -0.020); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.062), (0.013, 0.060), (0.020, 0.050), (0.021, 0.0)], 16, mat4(bau.frame_from_axis(n), p)); mb.localize(p); out.append((nm, mb, p, ax))
    mb = MeshBuilder(); z = np.linspace(3.060, 2.215, 28); y = np.interp(z, [2.215, 3.060], [0.468, 0.460]); B = KV.place(y, z, 0.028); G = KV.place(y, z, 0.008); bau.tube(mb, M["gummi"], B, np.float64(0.0060), 6); bau.tube(mb, M["fuge"], G, 0.0042, 6)
    for f in (0.03, 0.20, 0.40, 0.60, 0.80, 0.97): i = int(f * 27); bau.tube(mb, M["gummi"], np.array([B[i], G[i]]), 0.0070, 6)
    g = KV.place(np.array([TL[0], 0.470, TR[0]]), np.array([TL[1], 2.700, TR[1]]), 0.053); bau.tube(mb, M["gummi"], g, 0.011, 8); m = KV.place(np.array([0.470, 0.465]), np.array([2.700, 2.650]), np.array([0.053, 0.030])); bau.tube(mb, M["gummi"], m, 0.009, 8)
    for q in (TL, TR): p, n = _px(KV, *q, 0.050); add_lathe(mb, M["schraube"], [(0.0, 0.016), (0.009, 0.015), (0.011, 0.0)], 12, mat4(bau.frame_from_axis(n), p))
    p = _px(KV, *TR, 0.052)[0]; mb.localize(p); out.append(("Blatt", mb, p, ax)); return out


# ====================================================================== Scharfenbergkupplung
def baue_kupplung(mb, me, M):
    """Scharfenbergkupplung Typ 10 (Fotos 442 270 und 442 769): Stirnplatte mit Kegel (rechts am Zug) und Trichter, schräges Führungshorn,
    lange Führungsleiste, Kontaktwalze mit Lagerböcken und Klappdeckel (eigenes Netz me). Stirnfläche bei s = 0."""
    z = MA.Z_KUPPLUNG; X = lambda d: XV + d; to = bau.plane_map((X(0), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0)); K = M["kupplung_hell"]; hinten = bau.plane_map((X(-0.050), 0, z), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    kc, tc = np.array([-0.103, 0.0]), np.array([0.112, 0.0]); tri = Point(*tc).buffer(0.101, quad_segs=10); augen = [Point(0.004, 0.112).buffer(0.021), Point(0.004, -0.122).buffer(0.021)]
    rahmen = smooth_poly([(-0.232, 0.120), (-0.205, 0.145), (0.225, 0.145), (0.252, 0.120), (0.252, 0.060), (0.244, 0.050), (0.244, -0.045), (0.252, -0.055), (0.252, -0.138), (0.120, -0.150), (0.055, -0.178), (-0.050, -0.178), (-0.110, -0.150), (-0.232, -0.142)], 0.012, 4); bau.extrude_2d(mb, K, rahmen.difference(unary_union([tri] + augen)), 0.050, hinten)
    r0 = bau.densify_ring(np.asarray(tri.exterior.coords), 0.03); r1 = tc + (r0 - tc) * 0.62; n = len(r0); P = np.concatenate([to(r0, 0.0), to(r1, -0.19)]); mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["kupplung"], flip_to=to(np.tile([tc], (2 * n, 1)), -0.05) - P); p2, t2 = bau.triangulate_2d(Polygon(r1)); mb.add(to(p2, -0.19), t2.tolist(), M["nische"], flip_to=np.tile([1.0, 0, 0], (len(p2), 1)))
    add_box(mb, M["schraube_dunkel"], (0.12, 0.150, 0.022), (X(-0.075), 0.085, z), r=0.006); add_box(mb, M["kupplung_hell"], (0.05, 0.050, 0.030), (X(-0.10), 0.150, z + 0.004), r=0.004)          # Kuppelbügel im Trichter
    prof = [(0.108, 0.0), (0.107, 0.018), (0.100, 0.050), (0.085, 0.085), (0.064, 0.112), (0.045, 0.128), (0.0, 0.132)]; add_lathe(mb, M["kegel"], prof, 28, mat4(bau.rot_y(math.pi / 2), (X(0), kc[0], z))); add_box(mb, M["fuge"], (0.09, 0.075, 0.070), (X(0.088), kc[0] + 0.030, z)); add_box(mb, M["kupplung"], (0.05, 0.034, 0.084), (X(0.112), kc[0] + 0.004, z), r=0.006); add_box(mb, M["kupplung"], (0.10, 0.075, 0.018), (X(0.060), kc[0] + 0.090, z), r=0.004)
    for a in (0.112, -0.122): add_lathe(mb, M["messing"], [(0.0, -0.02), (0.012, -0.02), (0.013, 0.006), (0.021, 0.006), (0.021, -0.01)], 20, mat4(bau.rot_y(math.pi / 2), (X(0.0), 0.004, z + a)))
    bau.tube(mb, K, bau.fillet_path([(X(-0.03), 0.020, z - 0.150), (X(0.05), 0.040, z - 0.165), (X(0.17), 0.110, z - 0.230), (X(0.275), 0.205, z - 0.330)], 0.06), 0.0175, 10)          # Führungshorn
    bau.extrude_2d(mb, K, smooth_poly([(-0.225, -0.100), (-0.420, -0.158), (-0.440, -0.172), (-0.400, -0.182), (-0.225, -0.146)], 0.007, 3), 0.032, hinten)          # Führungsleiste
    add_box(mb, M["kupplung"], (0.24, 0.42, 0.25), (X(-0.170), 0.01, z), r=0.03); bau.cylinder(mb, M["kupplung"], (X(-0.25), 0, z), (X(-1.60), 0, z - 0.02), 0.088, 20); bau.cylinder(mb, M["kupplung"], (X(-0.62), 0, z), (X(-0.68), 0, z), 0.150, 24); bau.cylinder(mb, M["schraube_dunkel"], (X(-0.68), 0, z), (X(-0.74), 0, z), 0.110, 20)
    for s in (-1, 1):
        bau.cylinder(mb, M["schraube_dunkel"], (X(-0.30), s * 0.15, z - 0.05), (X(-1.10), s * 0.15, z - 0.05), 0.026, 10); bau.tube(mb, M["kabel"], bau.fillet_path([(X(-0.16), s * 0.10, z - 0.13), (X(-0.24), s * 0.14, z - 0.24), (X(-0.62), s * 0.20, z - 0.27), (X(-1.25), s * 0.36, z - 0.16)], 0.10), 0.016, 8)
        for k in (-1, 1): schraube(mb, M["schraube"], np.array([X(0.0), s * 0.212 + 0.01, z + k * 0.114]), np.array([1.0, 0, 0]), r=0.013, h=0.007)
    zk = z + 0.232; r = 0.060; ring = np.array([(X(-0.045) + r * math.sin(a), zk + r * math.cos(a)) for a in np.linspace(-0.9, math.pi + 0.3, 17)] + [(X(-0.27), zk - 0.052), (X(-0.27), zk + 0.020)]); k = len(ring); P = np.concatenate([np.column_stack([ring[:, 0], np.full(k, y), ring[:, 1]]) for y in (-0.212, 0.218)]); c = np.array([X(-0.10), 0, zk]); V = P - c; V[:, 1] = 0; me.add(P, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], M["kontaktkasten"], flip_to=V)          # Kontaktwalze
    for j, y in ((0, -1.0), (1, 1.0)): me.add(P[j * k:(j + 1) * k], [tuple(range(k))], M["kontaktkasten"], flip_to=np.tile([0, y, 0], (k, 1)))
    for i in range(9): y = -0.110 + 0.026 * i; bau.tube(me, M["kupplung"], np.array([(X(-0.045) + (r + 0.001) * math.sin(a), y, zk + (r + 0.001) * math.cos(a)) for a in np.linspace(0.2, 1.9, 7)]), 0.0022, 4, caps=False)
    for s in (-1, 1): add_box(me, M["kupplung"], (0.20, 0.020, 0.150), (X(-0.09), 0.003 + s * 0.238, zk - 0.010), r=0.006); bau.cylinder(me, M["schraube"], (X(-0.045), 0.003 + s * 0.228, zk), (X(-0.045), 0.003 + s * 0.266, zk), 0.014, 10); add_box(mb, M["kupplung"], (0.05, 0.030, 0.11), (X(-0.03), 0.003 + s * 0.240, z + 0.108), r=0.006)
    add_box(me, M["kupplung_hell"], (0.05, 0.10, 0.045), (X(-0.10), 0.300, zk + 0.012), r=0.004); add_box(mb, M["kontaktkasten"], (0.24, 0.43, 0.035), (X(-0.16), 0.003, zk - 0.072), r=0.006)
    e = np.array([-0.62, 0, 0.785]); e /= np.linalg.norm(e); g = Polygon([(-0.245, 0.0), (0.245, 0.0), (0.225, 0.090), (-0.225, 0.090)]); bau.extrude_2d(me, M["kupplung"], g, 0.010, bau.plane_map((X(-0.130), 0.003, zk + 0.048), (0, 1, 0), e, np.cross((0, 1, 0), e))); bau.cylinder(me, M["schraube_dunkel"], (X(-0.130), -0.240, zk + 0.048), (X(-0.130), 0.246, zk + 0.048), 0.010, 8)          # Klappdeckel, offen
    add_box(mb, M["kupplung_hell"], (0.10, 0.060, 0.075), (X(-0.10), -0.275, z + 0.020), r=0.010); bau.tube(mb, M["griff_rot"], bau.fillet_path([(X(-0.06), 0.272, z + 0.03), (X(-0.04), 0.282, z - 0.05), (X(-0.05), 0.305, z - 0.14)], 0.03), 0.006, 6)
