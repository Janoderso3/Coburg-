"""Dachgerät (Kühlanlage mit vier Lüftern, Abgasrohre), Pilzlüfter und Antenne der BR 612; Lagen aus Luftbildern."""
import math
import numpy as np
from shapely.geometry import Polygon, box, Point

import bau
from bau import add_box, add_lathe, mat4, rrect, rrect_c
import masse612 as MA
import flaechen612 as FL

Z_OBEN = 4.215                 # Oberkante Dachgerät


def _dachhoehe(y):
    return float(np.interp(abs(y), FL.PY[::-1], FL.PZ[::-1]))


def _seite(s):
    """Abbildung der leicht geneigten Seitenfläche: (u entlang x, v von unten nach oben) und ihre Höhe."""
    y0, y1 = 0.905, 0.835; z0, z1 = 3.925, Z_OBEN; ey = np.array([0, s * (y1 - y0), z1 - z0]); L = float(np.linalg.norm(ey)); n = np.array([0, s * (z1 - z0), y0 - y1]) / L
    return bau.plane_map((0, s * y0, z0), (1, 0, 0), ey / L, n), L, n


def dachgeraet(mb, M):
    """Kühlanlage: seitlich je zwei Gitterfelder und ein Blechfeld, vorn eine abfallende gefaltete Haube, oben vier
    Lüfter, dahinter zwei stehende Abgasrohre auf einer Wanne. Eckpunkte aus zwei Fotos zurückprojiziert."""
    x = MA.x; h, r, r0 = x(18.95), x(16.55), x(16.12); G, K = M["dachgeraet"], M["gitter"]; YK = 0.835
    fan = [(x(a), b) for a in (17.62, 18.36) for b in (0.44, -0.44)]; R = 0.262
    deck = box(r, -YK, h, YK).union(box(r0, -0.60, r + 0.01, 0.60)).difference(bau.union(*[Point(a, b).buffer(R, quad_segs=10) for a, b in fan])); T = bau.plane_map((0, 0, Z_OBEN), (1, 0, 0), (0, 1, 0), (0, 0, 1)); bau.flat_shape(mb, G, deck, T, 0.0, (0, 0, 1.0))
    for a, b in fan:
        add_lathe(mb, G, [(R + 0.030, 0.0), (R + 0.030, 0.012), (R - 0.002, 0.012), (R - 0.002, -0.14)], 40, mat4(None, (a, b, Z_OBEN)), smooth=False)
        add_lathe(mb, M["innen_schwarz"], [(R, 0.0), (0.0, 0.0)], 40, mat4(None, (a, b, Z_OBEN - 0.138)), smooth=False); add_lathe(mb, K, [(0.085, 0.0), (0.085, 0.045), (0.07, 0.055), (0.0, 0.055)], 20, mat4(None, (a, b, Z_OBEN - 0.10)))
        for k in range(8): t = k * math.pi / 4; add_box(mb, K, (0.18, 0.075, 0.006), (a + 0.165 * math.cos(t), b + 0.165 * math.sin(t), Z_OBEN - 0.085), rot=bau.rot_z(t) @ bau.rot_x(0.45))
        for q in (0.07, 0.12, 0.17, 0.22): bau.tube(mb, K, np.array([(a + q * math.cos(t), b + q * math.sin(t), Z_OBEN + 0.008) for t in np.linspace(0, 2 * math.pi, 29)]), 0.0028, 4, caps=False)
        for k in range(4): add_box(mb, K, (2 * R, 0.008, 0.006), (a, b, Z_OBEN + 0.006), rot=bau.rot_z(k * math.pi / 4 + 0.2))
    # Blechstöße, verschraubte Deckel, weiße Kappen und Aufkleber auf der Deckfläche
    for xq in (x(17.24), x(17.99)): add_box(mb, M["fuge"], (0.010, 2 * YK, 0.003), (xq, 0, Z_OBEN + 0.0005))
    for xq in (x(16.42), x(16.94)):
        add_box(mb, G, (0.46, 1.12, 0.016), (xq, 0, Z_OBEN + 0.006), r=0.005)
        for yq in np.linspace(-0.52, 0.52, 6):
            for d in (-0.205, 0.205): add_lathe(mb, M["schraube"], [(0.0, 0.005), (0.008, 0.004), (0.009, 0.0)], 8, mat4(None, (xq + d, yq, Z_OBEN + 0.014)))
    for a, b in ((x(16.50), 0.12), (x(17.24), 0.0), (x(17.99), 0.10), (x(18.72), 0.0)): add_lathe(mb, M["weiss"], [(0.0, 0.020), (0.045, 0.018), (0.062, 0.008), (0.065, 0.0)], 20, mat4(None, (a, b, Z_OBEN + 0.012)))
    for a, b in ((x(16.52), -0.36), (x(17.99), -0.12)): add_box(mb, M["gelb"], (0.10, 0.07, 0.002), (a, b, Z_OBEN + 0.015))
    # abfallende Haube vorn: drei gefaltete Bleche mit schrägen Ecken, darunter Spalt mit Haltern
    st = [(18.95, YK, Z_OBEN), (19.05, 0.815, 4.197), (19.32, 0.745, 4.120), (19.66, 0.635, 4.000)]; Q = np.array([[(x(a), sg * y, z) for sg in (-1, 1)] for a, y, z in st])
    for k in range(3): v = np.array([Q[k, 0], Q[k, 1], Q[k + 1, 1], Q[k + 1, 0]]); n = np.cross(v[1] - v[0], v[3] - v[0]); mb.add(v, [(0, 1, 2, 3)], G, flip_to=np.tile(n * np.sign(n[2]), (4, 1)))
    for sg, j in ((-1, 0), (1, 1)): f = np.array([(h, sg * 0.905, 3.925)]); v = np.vstack([Q[:, j], f]); mb.add(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4)], G, flip_to=np.tile([0.4, sg, 0.3], (5, 1)))
    D = FL.Dach(); dc = lambda y: D.c_von_y(np.asarray(y, float)); fuss = np.array([(h, -0.905), (x(19.66), -0.635), (x(19.66), 0.635), (h, 0.905)])
    for k in range(3):
        t = np.linspace(0, 1, 12)[:, None]; q = fuss[k] + (fuss[k + 1] - fuss[k]) * t; u = D.place(q[:, 0], dc(q[:, 1]), -0.004); o = np.column_stack([q, np.interp(q[:, 1], [-0.905, -0.635, 0.635, 0.905], [3.925, 4.0, 4.0, 3.925])]); u[:, 0] -= 0.03; mb.add(np.concatenate([u, o]), [(i, i + 1, 13 + i, 12 + i) for i in range(11)], M["innen_schwarz"], flip_to=np.tile([1.0, 0.3 * (k - 1), 0], (24, 1)))
    for sg in (-1, 1):
        for a, y in ((19.36, 0.755), (19.14, 0.835)): bau.tube(mb, G, np.array([(x(a) - 0.05, sg * y, 4.045), (x(a) + 0.02, sg * (y + 0.02), 4.020), (x(a) + 0.03, sg * (y + 0.025), 3.955)]), 0.010, 6)
    for s in (-1, 1):
        T3, L, n = _seite(s); a1, a2 = x(17.285), x(18.075); feld = [box(a1, 0.045, a2 - 0.022, L - 0.040), box(a2 + 0.022, 0.045, h - 0.055, L - 0.040)]
        bau.extrude_2d(mb, G, box(r, 0, h, L).difference(bau.union(*feld)), 0.020, T3); bau.flat_shape(mb, M["innen_schwarz"], box(r, 0, h, L).buffer(-0.01), T3, -0.045)
        for f in feld:          # Schutzgitter: waagerechte Stäbe weit hinten, dunkel
            u0, v0, u1, v1 = f.bounds
            for v in np.linspace(v0 + 0.025, v1 - 0.020, 5): add_box(mb, K, (u1 - u0, 0.022, 0.004), T3(np.array([[(u0 + u1) / 2, v]]), -0.022)[0], rot=bau.rot_x(s * math.radians(-25)))
        for v, hh, d in ((0.012, 0.030, 0.034), (L - 0.012, 0.030, 0.030)): add_box(mb, G, (h - r, 0.012, hh), T3(np.array([[(r + h) / 2, v]]), d)[0], rot=bau.rot_x(s * math.atan2(0.07, Z_OBEN - 3.925)))
        niet = [(u, v) for u in np.arange(r + 0.03, h, 0.092) for v in (0.034, L - 0.032)] + [(u, v) for u in (r + 0.018, a1 - 0.020, h - 0.028) for v in np.arange(0.07, L - 0.05, 0.05)]
        for q in niet: add_lathe(mb, M["schraube"], [(0.0, 0.005), (0.006, 0.004), (0.0075, 0.0)], 6, mat4(bau.frame_from_axis(n), T3(np.array([q]), 0.020)[0]))
        # Spalt unter dem Gerät, stehendes Abgasrohr auf der Wanne
        xs = np.linspace(r, h, 6); u = D.place(xs, np.full(6, float(dc(np.array([0.895 * s]))[0])), -0.004); o = np.column_stack([xs, np.full(6, s * 0.900), np.full(6, 3.93)]); mb.add(np.concatenate([u, o]), [(i, i + 1, 7 + i, 6 + i) for i in range(5)], M["innen_schwarz"], flip_to=np.tile([0, float(s), 0], (12, 1)))
        bau.extrude_2d(mb, G, Polygon([(x(15.56), 3.940), (x(16.60), 3.930), (x(16.60), 4.020), (x(15.66), 4.035), (x(15.56), 4.010)]), 0.30, bau.plane_map((0, s * 0.60, 0), (1, 0, 0), (0, 0, 1), (0, s, 0)))
        for q in (15.70, 15.92): add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.007), (0.012, 0.006), (0.014, 0.0)], 8, mat4(bau.frame_from_axis([0, s, 0]), (x(q), s * 0.90, 3.985)))
        add_lathe(mb, M["auspuff"], [(0.095, 0.0), (0.095, 0.012), (0.077, 0.016), (0.077, 0.185), (0.071, 0.187), (0.071, 0.02)], 28, mat4(None, (x(16.03), s * 0.755, 4.018)), smooth=False); add_lathe(mb, M["innen_schwarz"], [(0.072, 0.0), (0.0, 0.0)], 24, mat4(None, (x(16.03), s * 0.755, 4.060)), smooth=False)
        rk = np.array([(r, s * 0.905, 3.925), (r, s * YK, Z_OBEN), (r, s * 0.60, Z_OBEN), (r, s * 0.60, 3.95)]); mb.add(rk, [(0, 1, 2, 3)], G, flip_to=np.tile([-1.0, 0, 0], (4, 1))); sk = np.array([(r, s * 0.60, 3.95), (r, s * 0.60, Z_OBEN), (r0, s * 0.60, Z_OBEN), (r0, s * 0.60, 3.95)]); mb.add(sk, [(0, 1, 2, 3)], G, flip_to=np.tile([0, float(s), 0], (4, 1)))
    bau.flat_shape(mb, G, box(-0.60, 3.95, 0.60, Z_OBEN), bau.plane_map((r0, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)), 0.0, (-1.0, 0, 0)); add_box(mb, M["innen_schwarz"], (0.012, 1.10, 0.10), (r0 - 0.002, 0, 4.10)); bau.tube(mb, M["gummi"], D.place(np.full(24, r0 - 0.42), np.linspace(-0.92, 0.92, 24), 0.006), 0.012, 6)


def pilz(mb, M, x0, y0):
    """Flacher Dachlüfter: Hals, darüber eine nach oben breiter werdende Haube mit runden Ecken."""
    z = _dachhoehe(y0); s = np.sign(y0); D = M["pilz"]; neig = float(np.interp(abs(y0), [0.6, 0.94], [0.10, 0.30])) * -s; R = bau.rot_x(neig); unten, oben = rrect_c(0, 0, 0.215, 0.125, 0.05, 5), rrect_c(0, 0, 0.285, 0.175, 0.06, 5)
    add_box(mb, D, (0.17, 0.10, 0.05), (x0, y0, z + 0.008), r=0.02, rot=R); a = np.asarray(unten.exterior.coords)[:-1]; b = np.asarray(oben.exterior.coords)[:-1]; o = np.array([x0, y0, z]); k = len(a)
    ringe = [np.column_stack([a, np.full(k, 0.032)]), np.column_stack([b, np.full(k, 0.085)]), np.column_stack([b * 0.985, np.full(k, 0.097)]), np.column_stack([b * 0.90, np.full(k, 0.104)])]; P = np.concatenate(ringe) @ R.T + o
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(3) for j in range(k)]; N = np.concatenate([np.column_stack([a, np.full(k, -0.06)]), np.column_stack([b, np.full(k, 0.0)]), np.column_stack([b, np.full(k, 0.10)]), np.column_stack([b * 0.1, np.full(k, 1.0)])]); N = N / np.linalg.norm(N, axis=1, keepdims=True) @ R.T; mb.add(P, F, D, normals=N, flip_to=N)
    mb.add(ringe[0] @ R.T + o, [tuple(range(k))], D, flip_to=np.tile(R @ [0, 0, -1.0], (k, 1))); mb.add(ringe[3] @ R.T + o, [tuple(range(k))], D, flip_to=np.tile(R @ [0, 0, 1.0], (k, 1)))


def baue_dach(mb, M, wg):
    dachgeraet(mb, M)
    for side in (1, -1):
        for s in MA.PILZE[(wg.name, side)]: pilz(mb, M, MA.x(s), side * MA.PILZ_Y)
    # Zugfunkantenne vorn auf der Dachmitte, kleine GPS-Antenne hinten
    x0 = MA.x(21.35); add_lathe(mb, M["pilz"], [(0.0, 0.085), (0.030, 0.082), (0.045, 0.060), (0.060, 0.012), (0.085, 0.008), (0.085, 0.0)], 22, mat4(None, (x0, 0.0, 3.996)))
    add_lathe(mb, M["pilz"], [(0.0, 0.050), (0.030, 0.047), (0.044, 0.030), (0.048, 0.0)], 18, mat4(None, (MA.x(2.45), 0.55, _dachhoehe(0.55) - 0.002)))
