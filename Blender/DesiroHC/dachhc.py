"""Dachausrüstung: Endwagen mit Stromrichter, Klimagerät, Bremswiderstand, Transformator, Hochspannungsteil und
Einholm-Stromabnehmer (Lagen aus der Seitenzeichnung), Mittelwagen mit je einem Klimagerät an beiden Enden."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box

import flaechenhc as FL
import bau
import massehc as MA
from bau import MeshBuilder, add_box, add_lathe, mat4, cylinder, tube, fillet_path, rot_x, rot_y, rot_z

xe = MA.xe
ZW = MA.Z_WANNE


def haube(mb, mat, x0, x1, b, z0, z1, fase=0.10, stirn=0.0, bo=None):
    """Längliche Geräteverkleidung: Querschnitt mit Schrägen (halbe Breite b unten, bo oben), Stirnseiten um stirn geneigt."""
    bo = bo if bo is not None else b - fase; q = np.array([(-b, z0), (b, z0), (b, z1 - fase), (bo, z1), (-bo, z1), (-b, z1 - fase)]); a, c = min(x0, x1), max(x0, x1); f = np.clip((q[:, 1] - z0) / (z1 - z0), 0, 1) * stirn; P = np.concatenate([np.column_stack([a + f, q]), np.column_stack([c - f, q])]); n = 6; m = np.array([(a + c) / 2, 0, (z0 + z1) / 2])
    mb.add(P, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(1, n)], mat, flip_to=(P - m) * [0, 1, 1]); mb.add(P, [tuple(range(n)), tuple(range(n, 2 * n))], mat, flip_to=np.concatenate([np.tile([-1.0, 0, 0], (n, 1)), np.tile([1.0, 0, 0], (n, 1))]))


def gitter(mb, M, x0, x1, y0, y1, z, n=14, quer=True, mat="lamelle"):
    """Lüftungsgitter auf einer waagerechten Fläche: dunkler Grund, Rahmen und n Lamellen."""
    a, c = min(x0, x1), max(x0, x1); add_box(mb, M["nische"], (c - a, y1 - y0, 0.004), ((a + c) / 2, (y0 + y1) / 2, z + 0.002)); r = 0.022
    for y in (y0, y1): add_box(mb, M[mat], (c - a + r, r, 0.026), ((a + c) / 2, y, z + 0.013))
    for x in (a, c): add_box(mb, M[mat], (r, y1 - y0, 0.026), (x, (y0 + y1) / 2, z + 0.013))
    for k in range(n):
        if quer: add_box(mb, M[mat], ((c - a) / n * 0.42, y1 - y0, 0.004), (a + (c - a) * (k + 0.5) / n, (y0 + y1) / 2, z + 0.016), rot=rot_y(math.radians(28)))
        else: add_box(mb, M[mat], (c - a, (y1 - y0) / n * 0.42, 0.004), ((a + c) / 2, y0 + (y1 - y0) * (k + 0.5) / n, z + 0.016), rot=rot_x(math.radians(28)))


def luefter(mb, M, x, y, z, r=0.30):
    """Axiallüfter mit Schutzgitter."""
    T = mat4(None, (x, y, z)); add_lathe(mb, M["dachgeraet_dunkel"], [(r + 0.045, 0.0), (r + 0.040, 0.030), (r + 0.005, 0.036), (r, 0.020), (r, 0.002), (0.0, 0.002)][::-1], 28, T); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.026), (0.075, 0.024), (0.085, 0.004)], 14, T)
    for k in range(7): a = k * 2 * math.pi / 7; add_box(mb, M["nische"], (r * 0.78, 0.115, 0.004), (x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, z + 0.012), rot=rot_z(a) @ rot_x(math.radians(24)))
    for q in (0.36, 0.60, 0.84): t = np.linspace(0, 2 * math.pi, 25); tube(mb, M["lamelle"], np.stack([x + q * r * np.cos(t), y + q * r * np.sin(t), np.full(25, z + 0.036)], 1), 0.003, 4, caps=False)
    for a in np.linspace(0, math.pi, 5)[:-1]: cylinder(mb, M["lamelle"], (x - r * math.cos(a), y - r * math.sin(a), z + 0.036), (x + r * math.cos(a), y + r * math.sin(a), z + 0.036), 0.0035, 4)


def isolator(mb, M, x, y, z0, z1, r=0.060, n=5, mat="isolator"):
    prof = [(r * 0.62, z1 - z0)]; h = (z1 - z0) / n
    for k in range(n)[::-1]: z = k * h; prof += [(r * 0.62, z + h * 0.70), (r * 1.55, z + h * 0.42), (r * 1.55, z + h * 0.34), (r * 0.62, z + h * 0.18)]
    prof.append((r * 0.62, 0.0)); add_lathe(mb, M[mat], prof, 14, mat4(None, (x, y, z0)))


def verschraubung(mb, M, x0, x1, y, z, n):
    for x in np.linspace(x0, x1, n): add_lathe(mb, M["schraube"], [(0.0, 0.010), (0.011, 0.009), (0.013, 0.0)], 6, mat4(None, (x, y, z)), smooth=False)


def endwagen(mb, M):
    G, D = M["dachgeraet"], M["dachgeraet_dunkel"]
    # Stromrichter: Grundwanne, vier Deckel mit Griffen, seitliche Kühlgitter
    a, b = xe(8.861), xe(3.132); haube(mb, G, a, b, 0.90, 3.728, 4.150, 0.06, 0.03); L = (b - a) / 4
    for k in range(4):
        c = a + L * (k + 0.5); haube(mb, G, c - L / 2 + 0.03, c + L / 2 - 0.03, 0.80, 4.148, 4.219, 0.03, 0.02); verschraubung(mb, M, c - L / 2 + 0.10, c + L / 2 - 0.10, 0.76, 4.206, 6); verschraubung(mb, M, c - L / 2 + 0.10, c + L / 2 - 0.10, -0.76, 4.206, 6)
        if k in (1, 2): gitter(mb, M, c - 0.50, c + 0.50, -0.58, 0.58, 4.219, 18)
        else:
            for y in (-0.45, 0.45): tube(mb, M["schraube"], fillet_path([(c - 0.12, y, 4.215), (c - 0.12, y, 4.260), (c + 0.12, y, 4.260), (c + 0.12, y, 4.215)], 0.02), 0.008, 6)
    haube(mb, D, xe(3.886), xe(3.516), 0.28, 4.19, 4.31, 0.05, 0.03); add_lathe(mb, M["weiss"], [(0.0, 0.075), (0.05, 0.068), (0.085, 0.030), (0.09, 0.0)], 20, mat4(None, (xe(3.70), 0.0, 4.31)))          # Antenne
    # Klimagerät der Fahrgasträume
    a, b = xe(14.765), xe(9.538); haube(mb, G, a, b - 0.30, 0.92, 3.728, 4.297, 0.16, 0.05); haube(mb, D, b - 0.31, b, 0.80, 3.73, 3.96, 0.05, 0.02); haube(mb, D, b - 0.31, b, 0.86, 4.245, 4.297, 0.02, 0.01)
    for x in (a + 0.62, a + 1.42, a + 3.55, a + 4.35): luefter(mb, M, x, 0.0, 4.297, 0.33)
    gitter(mb, M, a + 1.95, a + 3.02, -0.62, 0.62, 4.297, 20); verschraubung(mb, M, a + 0.2, b - 0.5, 0.72, 4.297, 16); verschraubung(mb, M, a + 0.2, b - 0.5, -0.72, 4.297, 16)
    # Bremswiderstand: hoher Kasten mit Flansch und Gitterdeckel
    a, b = xe(17.528), xe(15.229); haube(mb, D, a, b, 0.86, 3.80, 4.500, 0.05, 0.10); add_box(mb, M["lamelle"], (b - a - 0.14, 1.72, 0.022), ((a + b) / 2, 0, 4.512)); gitter(mb, M, a + 0.18, b - 0.18, -0.68, 0.68, 4.522, 30)
    for s in (-1, 1): verschraubung(mb, M, a + 0.14, b - 0.14, s * 0.80, 4.523, 12); [add_box(mb, M["lamelle"], (0.020, 0.012, 0.40), (x, s * 0.862, 4.20)) for x in np.linspace(a + 0.20, b - 0.20, 10)]
    # Transformator mit Ausdehnungsgefäß, Kühler und Hochspannungsdurchführung
    a, b = xe(20.104), xe(17.616); haube(mb, G, a, b, 0.88, 3.694, 4.169, 0.07, 0.03); a2, b2 = a, xe(17.979); haube(mb, D, a2, b2, 0.70, 4.013, 4.418, 0.06, 0.04); add_box(mb, M["lamelle"], (b2 - a2 + 0.10, 1.46, 0.036), ((a2 + b2) / 2, 0, 4.440)); gitter(mb, M, a2 + 1.05, b2 - 0.12, -0.52, 0.52, 4.458, 14); add_box(mb, D, (0.36, 0.42, 0.07), (xe(19.82), 0.0, 4.495), r=0.015)
    for s in (-1, 1): cylinder(mb, M["kupfer"], (xe(18.2), s * 0.79, 4.23), (xe(19.8), s * 0.79, 4.23), 0.030, 10)
    haube(mb, D, xe(20.713), xe(20.104), 0.52, 4.01, 4.28, 0.05, 0.03); isolator(mb, M, xe(20.40), 0.0, 4.28, 4.52, 0.050, 4, "isolator_rot")
    # Kabel und Leitungen am Rand der Wanne
    for s in (-1, 1):
        tube(mb, M["kabel"], np.array([(xe(24.9), s * 0.965, 3.76), (xe(3.2), s * 0.965, 3.76)]), 0.022, 6); tube(mb, M["kabel"], fillet_path([(xe(20.7), s * 0.40, 4.05), (xe(21.0), s * 0.50, 3.92), (xe(21.3), s * 0.62, 3.76), (xe(24.8), s * 0.66, 3.76)], 0.10), 0.026, 8)
    # Hochspannungsteil: Trennschalter, Überspannungsableiter, Dachleitung
    for x, y in ((22.88, 0.62), (24.25, 0.55), (24.75, 0.0)): isolator(mb, M, xe(x), y, ZW + 0.02, ZW + 0.36, 0.052, 5); add_box(mb, M["schraube_dunkel"], (0.16, 0.16, 0.02), (xe(x), y, ZW + 0.012)); add_box(mb, M["kupfer"], (0.10, 0.06, 0.02), (xe(x), y, ZW + 0.372))
    tube(mb, M["kupfer"], fillet_path([(xe(20.40), 0.0, 4.53), (xe(20.85), 0.18, 4.42), (xe(21.55), 0.50, 4.16), (xe(22.88), 0.62, 4.09), (xe(24.25), 0.55, 4.09), (xe(24.75), 0.0, 4.09)], 0.10), 0.013, 8)
    add_box(mb, M["dachgeraet"], (0.42, 0.34, 0.22), (xe(24.72), -0.62, ZW + 0.11), r=0.02); tube(mb, M["kabel"], fillet_path([(xe(24.75), 0.0, 4.09), (xe(25.10), 0.10, 4.12), (xe(25.45), 0.30, 3.95), (xe(25.70), 0.60, 3.80)], 0.10), 0.024, 8)
    add_box(mb, M["riffelblech"], (0.55, 1.90, 0.02), (xe(25.32), 0, ZW + 0.02))


def mittelwagen(mb, M):
    for s in (1, -1):
        a, b = sorted((s * (MA.X_ME - 0.615), s * (MA.X_ME - 2.960))); q = [(-1.045, 4.070), (-0.420, 4.462), (0.420, 4.462), (1.045, 4.070)]; H = M["klima_haube"]
        P = np.concatenate([np.array([(x, y, z) for y, z in q]) for x in (a, b)]); mb.add(P, [(i, i + 1, 5 + i, 4 + i) for i in range(3)], H, flip_to=np.tile([(0, -0.6, 1), (0, -0.2, 1), (0, 0.2, 1), (0, 0.6, 1)], (2, 1)).astype(float))
        for x, d in ((a, -1.0), (b, 1.0)): p = np.array([(x, y, z) for y, z in q + [(1.0, ZW), (-1.0, ZW)]]); mb.add(p, [(0, 1, 2, 3, 4, 5)], M["dachgeraet_dunkel"], flip_to=np.tile([d, 0, 0], (6, 1)))
        c = (a + b) / 2; x_a = b if s > 0 else a
        for y in (-0.42, 0.42): add_box(mb, M["lamelle"], (b - a, 0.030, 0.020), (c, y, 4.466))          # Kanten
        for x in np.linspace(a + 0.02, b - 0.02, 4):
            for t in (-1, 1): p0, p1 = np.array([x, t * 0.43, 4.462]), np.array([x, t * 1.030, 4.085]); cylinder(mb, M["lamelle"], p0, p1, 0.012, 6)
        for t in (-1, 1):          # helle Klappen in den Schrägen
            for x in (c - 0.39 * 1, c + 0.39 * 1): R = rot_x(-t * math.atan2(0.392, 0.625)); add_box(mb, M["dachgeraet"], (0.62, 0.50, 0.014), (x, t * 0.735, 4.272), rot=R, r=0.004)
        for x in (c - 0.58, c + 0.30): luefter(mb, M, x, 0.0, 4.464, 0.30)
        gitter(mb, M, c + 0.72 if s < 0 else c - 1.08, c + 1.08 if s < 0 else c - 0.90, -0.32, 0.32, 4.464, 5)
        for y in (-0.36, 0.36): tube(mb, M["schraube"], fillet_path([(x_a - s * 0.10, y, 4.462), (x_a - s * 0.10, y, 4.520), (x_a - s * 0.80, y, 4.520), (x_a - s * 0.80, y, 4.462)], 0.05), 0.012, 6)
        # Leitungen am Wagenende
        for y in (-0.60, 0.60): tube(mb, M["kabel"], fillet_path([(x_a + s * 0.02, y, 3.95), (x_a + s * 0.25, y, 3.90), (s * (MA.X_ME - 0.02), y, 3.80)], 0.08), 0.022, 8)
        add_box(mb, M["riffelblech"], (0.52, 1.90, 0.02), (s * (MA.X_ME - 0.30), 0, ZW + 0.02))


# ====================================================================== Stromabnehmer
SA_X, SA_Z = xe(22.800), 4.030                         # Fußgelenk (Zeichnung)
L_U, L_O, DX = 1.110, 2.090, 0.990                     # Unterarm, Oberarm, Wippe vor dem Fußgelenk
H_AB, H_AUF = 0.165, 1.385                             # Wippenlager über dem Fußgelenk: gesenkt / Fahrdraht 5,50 m
WIPPE = 1.950


def winkel(h):
    d = math.hypot(DX, h); a = math.acos(np.clip((L_U ** 2 + d ** 2 - L_O ** 2) / (2 * L_U * d), -1, 1)); u = math.atan2(h, DX) + a; k = np.array([L_U * math.cos(u), L_U * math.sin(u)]); v = np.array([DX, h]) - k; return u, math.atan2(v[1], v[0])


def baue_stromabnehmer(M, name, parent, coll=None):
    """Einholm-Stromabnehmer als Gelenkkette: Grund -> Unterarm -> Oberarm -> Wippe. Knie zeigt zum Wagenübergang."""
    S, K, m = M["stromabnehmer"], M["schraube_dunkel"], MeshBuilder()
    for x in (21.325, 22.161):
        for y in (-0.46, 0.46): isolator(m, M, xe(x), y, 3.745, 3.965, 0.062, 3); add_box(m, K, (0.267, 0.20, 0.050), (xe(x), y, 3.722), r=0.006); cylinder(m, K, (xe(x), y, 3.96), (xe(x), y, 4.05), 0.030, 10)
    isolator(m, M, xe(22.93), 0.0, 3.76, 3.955, 0.072, 4); add_box(m, K, (0.308, 0.26, 0.050), (xe(22.93), 0, 3.722), r=0.006)
    for y in (-0.46, 0.46): add_box(m, S, (1.10, 0.060, 0.055), (xe(21.80), y, 4.060), r=0.008); bau.cylinder(m, S, (xe(22.30), y, 4.060), (SA_X, y * 0.55, SA_Z), 0.026, 8)
    for x in (21.325, 22.161): add_box(m, S, (0.060, 0.92, 0.050), (xe(x), 0, 4.060), r=0.008)
    cylinder(m, S, (SA_X, -0.30, SA_Z), (SA_X, 0.30, SA_Z), 0.045, 16); add_box(m, S, (0.34, 0.40, 0.045), (xe(22.93), 0, 3.985), r=0.008); cylinder(m, M["gummi"], (xe(22.40), 0.0, 4.035), (xe(22.62), 0.0, 4.035), 0.105, 18); add_box(m, S, (0.05, 0.24, 0.20), (xe(22.38), 0, 4.03), r=0.008)
    for y in (-0.16, 0.16): cylinder(m, M["schraube"], (xe(21.36), y, 4.062), (xe(22.10), y, 4.062), 0.010, 6)
    grund = m.build(name + "_Grund", coll, parent)
    u = MeshBuilder(); bau.cylinder(u, S, (0, 0, 0), (L_U, 0, 0), 0.044, 14); cylinder(u, S, (0, -0.24, 0), (0, 0.24, 0), 0.055, 14); add_box(u, S, (0.16, 0.12, 0.13), (0.02, 0, 0.01), r=0.02); add_box(u, S, (0.13, 0.14, 0.12), (L_U, 0, 0), r=0.02); cylinder(u, S, (L_U, -0.11, 0), (L_U, 0.11, 0), 0.036, 12); cylinder(u, M["schraube"], (0.16, 0.10, 0.02), (L_U - 0.10, 0.09, 0.05), 0.013, 8); tube(u, M["kupfer"], fillet_path([(0.05, -0.10, 0.02), (0.30, -0.09, 0.07), (L_U - 0.20, -0.08, 0.07), (L_U + 0.02, -0.10, 0.02)], 0.08), 0.010, 6); un = u.build(name + "_Unterarm", coll, grund)
    o = MeshBuilder()
    for s in (-1, 1): bau.cylinder(o, S, (0.02, s * 0.045, 0), (L_O - 0.03, s * 0.36, 0), 0.0215, 10); cylinder(o, S, (L_O * 0.45, s * 0.19, 0), (L_O * 0.70, -s * 0.262, 0), 0.0075, 6)
    cylinder(o, S, (0, -0.09, 0), (0, 0.09, 0), 0.040, 12); cylinder(o, S, (L_O * 0.45, -0.19, 0), (L_O * 0.45, 0.19, 0), 0.011, 8); cylinder(o, S, (L_O - 0.03, -0.38, 0), (L_O - 0.03, 0.38, 0), 0.020, 10); cylinder(o, M["schraube"], (-0.06, 0.0, -0.055), (L_O - 0.10, 0.0, -0.030), 0.009, 6); ob = o.build(name + "_Oberarm", coll, un)
    w = MeshBuilder(); wip(w, M); wi = w.build(name + "_Wippe", coll, ob); t = dict(grund=grund, unter=un, ober=ob, wippe=wi); pose(t, 0.0); grund["stromabnehmer"] = True; return t


def wip(w, M):
    """Wippe: zwei Schleifleisten im Abstand 0,55 m, Auflaufhörner, Federkästen, Querträger."""
    G, S = M["dachgeraet"], M["stromabnehmer"]
    for dx in (-0.275, 0.275):
        add_box(w, M["kohle"], (0.036, 1.06, 0.024), (dx, 0, 0.118), r=0.004); add_box(w, G, (0.044, 1.16, 0.022), (dx, 0, 0.096), r=0.004)
        for s in (-1, 1): tube(w, G, fillet_path([(dx, s * 0.54, 0.105), (dx, s * 0.72, 0.092), (dx, s * 0.90, 0.010), (dx, s * WIPPE / 2, -0.175)], 0.16, 6), 0.0125, 8); add_box(w, G, (0.07, 0.10, 0.055), (dx, s * 0.40, 0.058), r=0.008)
    for s in (-1, 1): add_box(w, S, (0.60, 0.034, 0.034), (0, s * 0.40, 0.030), r=0.006); add_box(w, S, (0.09, 0.05, 0.075), (0, s * 0.37, 0.0), r=0.008); tube(w, G, np.array([(-0.275, s * 0.915, -0.02), (0.275, s * 0.915, -0.02)]), 0.009, 6)
    cylinder(w, S, (0, -0.40, 0), (0, 0.40, 0), 0.016, 10)


def pose(t, f):
    """f = 0 gesenkt, 1 gehoben: Drehwinkel der Gelenkkette um y setzen."""
    u, o = winkel(H_AB + (H_AUF - H_AB) * f); t["unter"].location = (SA_X, 0, SA_Z); t["unter"].rotation_euler = (0, -u, 0); t["ober"].location = (L_U, 0, 0); t["ober"].rotation_euler = (0, -(o - u), 0); t["wippe"].location = (L_O - 0.03, 0, 0); t["wippe"].rotation_euler = (0, o, 0)


def baue_dach(mbs, w, M): (endwagen if w.art == "end" else mittelwagen)(mbs["kasten"], M)
