"""Dachausrüstung des Talent 2: Klimaanlage des Führerstands, Stromrichter, Klimageräte, Hochspannungsteil mit Trennschalter und
Überspannungsableitern, Einholm-Stromabnehmer DSA 200, Drucklufterzeugung, Antennen, Leitungsbögen über den Übergängen.
Lagen aus den Zeichnungen 442 / 3442 / 8442, Querschnitt der Geräte aus dem Foto 442 270 (siehe masse442)."""
import math
import numpy as np
from shapely.geometry import Polygon

import flaechen442 as FL
import bau
import masse442 as MA
from bau import MeshBuilder, add_box, add_lathe, mat4, cylinder, tube, fillet_path, rot_x, rot_y, rot_z
from dachhc import gitter, luefter, isolator, verschraubung

ZD = 3.616
xe = MA.xe


def prisma(mb, x0, x1, profil, mats, stirn):
    """Längsprofil, spiegelbildlich: profil = rechte Hälfte [(y, z) …] von unten außen bis zur Mitte oben, mats je Abschnitt."""
    a, c = sorted((float(x0), float(x1))); q = np.array(profil, float); n = len(q)
    for s in (1, -1):
        P = np.concatenate([np.column_stack([np.full(n, x), q * [s, 1]]) for x in (a, c)])
        for i in range(n - 1): d = q[i + 1] - q[i]; mb.add(P[[i, i + 1, n + i + 1, n + i]], [(0, 1, 2, 3)], mats[i], flip_to=np.tile([0, s * d[1], -d[0]], (4, 1)))
    p2, t2 = bau.triangulate_2d(Polygon(np.vstack([q, q[::-1] * [-1, 1]])).buffer(0))
    for x, d in ((a, -1.0), (c, 1.0)): mb.add(np.column_stack([np.full(len(p2), x), p2]), t2.tolist(), stirn, flip_to=np.tile([d, 0, 0], (len(p2), 1)))


def lamellen(mb, M, x0, x1, s, b, z0, z1, n, mat="lamelle"):
    """Lüftungsgitter in einer senkrechten Seitenwand: dunkler Grund, Rahmen, schräge Lamellen."""
    a, c = sorted((x0, x1)); add_box(mb, M["nische"], (c - a, 0.004, z1 - z0), ((a + c) / 2, s * (b + 0.002), (z0 + z1) / 2)); h = (z1 - z0) / n
    for k in range(n): add_box(mb, M[mat], (c - a - 0.02, 0.004, h * 0.72), ((a + c) / 2, s * (b + 0.012), z0 + h * (k + 0.5)), rot=rot_x(s * math.radians(32)))
    for x in np.linspace(a, c, max(2, int((c - a) / 0.55) + 1)): add_box(mb, M[mat], (0.022, 0.026, z1 - z0 + 0.02), (x, s * (b + 0.010), (z0 + z1) / 2))


def bolzen(mb, M, x0, x1, y, z, n, neig=0.0):
    R = rot_x(neig)
    for x in np.linspace(x0, x1, n): add_lathe(mb, M["schraube"], [(0.0, 0.008), (0.010, 0.007), (0.012, 0.0)], 6, mat4(R, (x, y, z)), smooth=False)


B_, ZS, BO = MA.GERAET_B, MA.GERAET_ZS, MA.GERAET_BO


def geraet(mb, M, x0, x1, zo, seite, oben, b=B_, zs=ZS, bo=BO):
    prisma(mb, x0, x1, [(b - 0.02, ZD), (b, ZD + 0.03), (b, zs), (bo, zo), (0.0, zo)], [M["dachgeraet_dunkel"], seite, oben, oben], seite)


def schraegdeckel(mb, M, x0, x1, s, zo, mat, b=B_, zs=ZS, bo=BO, bolz=5):
    """Deckel auf der Schräge mit Bolzenreihe und Griff."""
    a, c = sorted((x0, x1)); w = math.atan2(zo - zs, b - bo); m = np.array([(a + c) / 2, s * (b + bo) / 2, (zs + zo) / 2]); R = rot_x(-s * w); L = math.hypot(b - bo, zo - zs); add_box(mb, mat, (c - a, L - 0.05, 0.014), m + R @ np.array([0, 0, 0.006]), r=0.004, rot=R)
    for t in (-1, 1): p = m + R @ np.array([0, t * (L / 2 - 0.055), 0.013]); bolzen(mb, M, a + 0.06, c - 0.06, p[1], p[2], bolz, -s * w)


# ------------------------------------------------------------------ Führerstand
def klima_fst(mb, M):
    """Klimagerät des Führerstands zwischen den hellgrauen Verkleidungen: geneigte helle Stirnplatte, dunkle Seitenkästen, Gebläsetrommel."""
    s0, s1 = MA.KLIMA_FST; G, D, H = M["dachgeraet"], M["dachgeraet_dunkel"], M["dachgeraet_hell"]; to = lambda y0: bau.plane_map((MA.X_V, y0, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0))
    u, o, z0, z1 = s0 + 0.013, 3.268, 3.930, 4.096          # geneigte Stirnplatte (aus beiden Fotos eingemessen)
    prof = Polygon([(s0 + 0.03, 3.63), (s0 + 0.03, 3.870), (s0, 3.870), (s0, 3.922), (o, 4.090), (3.860, 4.094), (3.860, 3.63)]); bau.extrude_2d(mb, D, prof, 0.90, to(-0.45)); w = math.atan2(z1 - z0, o - u); L = math.hypot(z1 - z0, o - u); add_box(mb, H, (L, 0.896, 0.010), (xe((u + o) / 2), 0, (z0 + z1) / 2 + 0.002), r=0.003, rot=rot_y(w)); add_box(mb, G, (3.850 - o, 0.90, 0.010), (xe((o + 3.850) / 2), 0, 4.096), r=0.003)
    for y in (-0.330, 0.240): add_box(mb, H, (0.10, 0.162, 0.034), (xe(3.700), y, 4.117), r=0.010); add_box(mb, D, (0.14, 0.10, 0.012), (xe(3.700), y, 4.104), r=0.003)
    q = mat4(rot_y(w), (xe(3.030), 0.002, z0 + (3.030 - u) / (o - u) * (z1 - z0) + 0.0085)); d = np.array([[-0.013, 0.030, 0], [-0.013, -0.030, 0], [0.018, 0.0, 0]]); mb.add((q[:3, :3] @ d.T).T + q[:3, 3], [(0, 1, 2)], M["gelb"], flip_to=np.tile(q[:3, 2], (3, 1)))          # Warndreieck
    add_box(mb, D, (1.98, 1.28, 0.05), (xe(3.87), 0, 3.640))
    for s in (1, -1):          # dunkle Seitenkästen: Oberseite fällt nach außen ab, Vorderseite mit der Stirnplatte geneigt
        P = []
        for y, zo_, sv in ((0.455, 4.088, 3.250), (0.646, 3.990, 3.080)): P += [(xe(s0 + 0.02), s * y, 3.650), (xe(s0 + 0.02), s * y, 3.850), (xe(sv), s * y, zo_), (xe(4.200), s * y, zo_), (xe(4.200), s * y, 3.650)]
        P = np.array(P); c = P.mean(0)
        for fl in ((0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (5, 6, 7, 8, 9), (0, 1, 2, 3, 4)):
            v = P[list(fl)]; n = np.cross(v[1] - v[0], v[2] - v[0]); n = n if n @ (v.mean(0) - c) > 0 else -n; mb.add(v, [(0, i + 1, i + 2) for i in range(len(fl) - 2)], D, flip_to=np.tile(n, (len(fl), 1)))
        for k in range(7): add_box(mb, M["lamelle"], (0.020, 0.205, 0.016), (xe(3.310 + 0.140 * k), s * 0.550, 4.046), rot=rot_x(-s * 0.474))
        for a_, b_ in (((2.900, 0.60, 3.885), (3.085, 0.60, 4.000)), ((2.985, 0.53, 3.925), (3.200, 0.53, 4.050)), ((2.915, 0.48, 3.890), (3.000, 0.62, 3.950))): cylinder(mb, M["schraube"], (xe(a_[0]) + 0.012, s * a_[1], a_[2]), (xe(b_[0]) + 0.012, s * b_[1], b_[2]), 0.009, 6)
        tube(mb, M["kabel"], fillet_path([(xe(4.10), s * 0.56, 4.02), (xe(4.35), s * 0.56, 3.98), (xe(4.75), s * 0.58, 3.80), (xe(5.00), s * 0.50, 3.70)], 0.10), 0.022, 8)
    add_box(mb, D, (0.44, 0.88, 0.40), (xe(4.060), 0, 3.830), r=0.01); gitter(mb, M, xe(4.250), xe(3.880), -0.40, 0.40, 4.030, 9)
    cylinder(mb, D, (xe(4.540), -0.42, 3.935), (xe(4.540), 0.42, 3.935), 0.262, 28); add_box(mb, D, (0.46, 0.86, 0.26), (xe(4.560), 0, 3.750), r=0.01)
    for y in (-0.42, -0.14, 0.14, 0.42): cylinder(mb, G, (xe(4.540), y - 0.012, 3.935), (xe(4.540), y + 0.012, 3.935), 0.268, 28)
    add_box(mb, H, (0.30, 0.30, 0.040), (xe(4.700), 0.30, 3.700), r=0.01)


# ------------------------------------------------------------------ Große Geräte
def stromrichter(mb, M, x0, x1, vorn):
    """Stromrichter mit Kühlanlage. vorn = Richtung (+1/-1) zur Hälfte mit den oberen Lüftungsgittern."""
    zo = 4.178; G, D = M["dachgeraet"], M["dachgeraet_dunkel"]; a, c = sorted((x0, x1)); geraet(mb, M, a, c, zo, G, G); m = (a + c) / 2; L = (c - a) / 2
    for s in (1, -1):
        v0, v1 = (m + 0.04, c - 0.06) if vorn > 0 else (a + 0.06, m - 0.04); h0, h1 = (a + 0.06, m - 0.04) if vorn > 0 else (m + 0.04, c - 0.06)
        lamellen(mb, M, v0, v1, s, B_, 3.780, 3.935, 4); lamellen(mb, M, h0, h1, s, B_, 3.665, 3.935, 7)
        for k in range(4): schraegdeckel(mb, M, a + L / 2 * k + 0.03, a + L / 2 * (k + 1) - 0.03, s, zo, D if (k > 1) == (vorn > 0) else G)
        tube(mb, M["kabel"], np.array([(a - 0.02, s * 0.965, 3.640), (c + 0.02, s * 0.965, 3.640)]), 0.024, 6)
    for k in range(4):
        x = a + L / 2 * (k + 0.5)
        if (k > 1) == (vorn > 0): luefter(mb, M, x, 0.0, zo, 0.330)
        else: add_box(mb, G, (L / 2 - 0.08, 2 * BO - 0.10, 0.016), (x, 0, zo + 0.006), r=0.004); bolzen(mb, M, x - L / 4 + 0.09, x + L / 4 - 0.09, 0.44, zo + 0.014, 5); bolzen(mb, M, x - L / 4 + 0.09, x + L / 4 - 0.09, -0.44, zo + 0.014, 5)
    for d, x in ((-1, a), (1, c)): add_box(mb, D, (0.14, 0.80, 0.24), (x + d * 0.07, 0, 3.770), r=0.02); cylinder(mb, M["kabel"], (x + d * 0.10, 0.52, 3.72), (x + d * 0.34, 0.52, 3.66), 0.030, 8)


def klimageraet(mb, M, f, s0, s1, d):
    """Klimagerät des Fahrgastraums: glatter Teil mit Kerbe und schwarzem Gitter, dann höherer Lamellenteil. d = Richtung in s."""
    G, D = M["dachgeraet"], M["dachgeraet_dunkel"]; H = M["klima_hell"]; X = lambda t: f(s0 + d * t); zo = 4.142
    for a, c in ((0.0, 1.340), (1.620, 2.650)): geraet(mb, M, X(a), X(c), zo, H, H)
    geraet(mb, M, X(1.340), X(1.620), 4.060, H, H, bo=0.70); geraet(mb, M, X(2.665), X(4.040), 4.172, G, G); add_box(mb, D, (0.13, 0.62, 0.17), (X(4.105), 0, 3.765), r=0.02); x = X(4.17); tube(mb, M["kabel"], fillet_path([(x, 0.18, 3.76), (f(s0 + d * 4.35), 0.22, 3.68), (f(s0 + d * 4.55), 0.60, 3.645), (f(s0 + d * 4.9), 0.90, 3.640)], 0.08), 0.024, 8)
    for s in (1, -1):
        lamellen(mb, M, X(1.270), X(1.810), s, B_, 3.660, 3.930, 6); lamellen(mb, M, X(2.720), X(3.990), s, B_, 3.660, 3.935, 7); add_box(mb, D, (0.012, 0.010, 0.29), (X(0.960), s * (B_ + 0.001), 3.795))
        for a, c in ((0.04, 0.94), (0.98, 1.32), (1.64, 2.62)): schraegdeckel(mb, M, X(a), X(c), s, zo, H, bolz=4)
        for a, c in ((2.70, 3.34), (3.36, 4.01)): schraegdeckel(mb, M, X(a), X(c), s, 4.172, D, bolz=4)
    for t in (0.36, 0.98): add_box(mb, H, (0.54, 2 * BO - 0.12, 0.014), (X(t), 0, zo + 0.006), r=0.004)
    for t in (3.02, 3.68): luefter(mb, M, X(t), 0.0, 4.172, 0.290)
    gitter(mb, M, X(1.72), X(2.56), -0.44, 0.44, zo, 12); add_lathe(mb, M["schraube"], [(0.0, 0.10), (0.035, 0.095), (0.040, 0.0)], 12, mat4(None, (X(0.68), 0.30, zo)))


def zusatzgeraet(mb, M):
    """Dunkler Kasten zwischen Stromrichter und Klimagerät mit gerundeter Vorderseite."""
    a, c = xe(MA.ZUSATZ[1]), xe(MA.ZUSATZ[0]); geraet(mb, M, a, c - 0.34, 4.060, M["dachgeraet_dunkel"], M["dachgeraet_dunkel"], zs=3.900, bo=0.62); cylinder(mb, M["dachgeraet_dunkel"], (c - 0.30, -0.80, 3.830), (c - 0.30, 0.80, 3.830), 0.205, 24)
    for y in (-0.55, 0.0, 0.55): cylinder(mb, M["lamelle"], (c - 0.30, y - 0.015, 3.830), (c - 0.30, y + 0.015, 3.830), 0.211, 24)
    for s in (1, -1): lamellen(mb, M, a + 0.08, c - 0.44, s, B_, 3.665, 3.880, 5); tube(mb, M["schlauch_hell"], fillet_path([(c + 0.10, s * 0.62, 3.70), (c - 0.02, s * 0.62, 3.96), (c - 0.22, s * 0.62, 4.02), (c - 0.42, s * 0.62, 3.98)], 0.08), 0.030, 8)


def drucklufterzeugung(mb, M):
    f = MA.xm; a, c = f(MA.LUFT[1]), f(MA.LUFT[0]); add_box(mb, M["dachgeraet_dunkel"], (c - a + 0.12, 1.72, 0.06), ((a + c) / 2, 0, 3.648), r=0.008); prisma(mb, a, c, [(0.80, 3.67), (0.80, 4.00), (0.70, 4.215), (0.0, 4.215)], [M["dachgeraet"]] * 3, M["dachgeraet"])
    for s in (1, -1): lamellen(mb, M, a + 0.10, (a + c) / 2 - 0.05, s, 0.80, 3.715, 3.960, 6); lamellen(mb, M, (a + c) / 2 + 0.05, c - 0.10, s, 0.80, 3.715, 3.960, 6)
    luefter(mb, M, (a + c) / 2 - 0.34, 0, 4.215, 0.27); luefter(mb, M, (a + c) / 2 + 0.34, 0, 4.215, 0.27)
    for y in (-0.62, 0.62): tube(mb, M["schraube"], fillet_path([(a + 0.12, y, 4.21), (a + 0.12, y, 4.262), (a + 0.42, y, 4.262), (a + 0.42, y, 4.21)], 0.02), 0.008, 6)


def antenne(mb, M, x):
    """Flache Dachantenne mit Sockel."""
    add_box(mb, M["dachgeraet_dunkel"], (0.24, 0.24, 0.06), (x, 0, 3.645), r=0.01); add_lathe(mb, M["dachgeraet_dunkel"], [(0.0, 0.075), (0.09, 0.070), (0.150, 0.040), (0.155, 0.020), (0.10, 0.0)], 20, mat4(None, (x, 0, 3.670)))


# ------------------------------------------------------------------ Hochspannung (442 770)
def hochspannung(mb, M):
    K, S = M["schraube_dunkel"], M["dachgeraet_dunkel"]; br = "isolator_rot"
    # Kabelendverschluss und Zuleitung vom Stromrichter
    add_lathe(mb, M["gummi"], [(0.0, 0.30), (0.08, 0.29), (0.150, 0.20), (0.165, 0.12), (0.120, 0.02), (0.07, 0.0)], 20, mat4(None, (xe(15.730), 0.30, 3.625))); tube(mb, M["kabel"], fillet_path([(xe(15.76), 0.30, 3.88), (xe(15.95), 0.30, 4.00), (xe(16.10), 0.30, 4.085), (xe(16.30), 0.30, 4.085)], 0.08), 0.034, 10); tube(mb, M["kabel"], fillet_path([(xe(15.62), 0.30, 3.66), (xe(15.45), 0.50, 3.645), (xe(15.2), 0.955, 3.645), (xe(9.0), 0.955, 3.645)], 0.10), 0.030, 8)
    # Schaltergerüst: Grundrahmen, Stützisolatoren, Vakuum-Hauptschalter quer oben, Erdungsschalter
    add_box(mb, S, (1.02, 0.86, 0.045), (xe(16.525), 0.06, 3.640), r=0.008)
    for s_, y in ((16.10, 0.30), (16.42, 0.30), (16.10, -0.22), (16.42, -0.22)): isolator(mb, M, xe(s_), y, 3.662, 4.030, 0.046, 6, br)
    for s_ in (16.22, 17.00):
        for y in (0.42, -0.34): cylinder(mb, M[br], (xe(s_), y, 3.66), (xe(s_), y, 4.05), 0.022, 10)
    for y in (0.42, -0.34): add_box(mb, S, (0.86, 0.035, 0.050), (xe(16.610), y, 4.070), r=0.006)
    for y in (0.30, -0.22): add_box(mb, S, (0.42, 0.05, 0.035), (xe(16.26), y, 4.050), r=0.006)
    T = mat4(rot_y(math.pi / 2), (xe(16.90), 0.04, 4.060)); add_lathe(mb, M[br], [(0.045, 0.0)] + [q for k in range(6) for q in ((0.045, 0.02 + 0.045 * k), (0.075, 0.034 + 0.045 * k), (0.075, 0.042 + 0.045 * k), (0.045, 0.056 + 0.045 * k))] + [(0.045, 0.30)], 16, T); add_box(mb, S, (0.05, 0.14, 0.14), (xe(16.915), 0.04, 4.060), r=0.01); add_box(mb, S, (0.05, 0.14, 0.14), (xe(16.590), 0.04, 4.060), r=0.01)
    bau.tube(mb, M["kupfer"], np.array([(xe(16.44), -0.22, 4.055), (xe(16.72), -0.22, 3.70)]), 0.012, 6); add_box(mb, S, (0.22, 0.16, 0.10), (xe(16.80), -0.22, 3.710), r=0.012)
    # Dachleitung zum Stromabnehmer, Durchführung, Überspannungsableiter
    tube(mb, M["kupfer"], fillet_path([(xe(17.00), 0.04, 4.085), (xe(17.12), 0.04, 4.06), (xe(17.32), 0.14, 3.965), (xe(17.55), 0.30, 4.02), (xe(17.68), 0.44, 4.10), (xe(18.08), 0.44, 4.10), (xe(18.60), 0.36, 3.96)], 0.05), 0.013, 8)
    isolator(mb, M, xe(17.32), 0.14, ZD, 3.950, 0.040, 5)
    for s_, y in ((17.68, 0.44), (18.08, 0.44), (17.68, -0.44)): add_box(mb, K, (0.17, 0.17, 0.025), (xe(s_), y, 3.630)); isolator(mb, M, xe(s_), y, 3.642, 4.060, 0.055, 7, br); add_lathe(mb, K, [(0.0, 0.05), (0.03, 0.045), (0.035, 0.0)], 12, mat4(None, (xe(s_), y, 4.055)))
    add_box(mb, S, (0.30, 0.24, 0.17), (xe(17.95), -0.62, 3.705), r=0.012); tube(mb, M["kabel"], fillet_path([(xe(18.10), -0.62, 3.68), (xe(18.45), -0.40, 3.66), (xe(18.60), -0.20, 3.66)], 0.08), 0.014, 6)


# ====================================================================== Stromabnehmer DSA 200
L_U, L_O, DX = MA.SA_ARME
H_AB, H_AUF = MA.SA_HUB
SA = np.array([xe(MA.STROMABNEHMER[0]), 0.0, MA.STROMABNEHMER[1]])
WIPPE = 1.950


def winkel(h):
    """Winkel von Unterarm und Oberarm gegen die Waagerechte (x zeigt nach hinten, zur Wippe)."""
    d = math.hypot(DX, h); a = math.acos(np.clip((L_U ** 2 + d ** 2 - L_O ** 2) / (2 * L_U * d), -1, 1)); u = math.atan2(h, DX) + a; k = np.array([L_U * math.cos(u), L_U * math.sin(u)]); v = np.array([DX, h]) - k; return u, math.atan2(v[1], v[0])


def baue_stromabnehmer(M, name, parent, coll=None):
    """Einholm-Stromabnehmer als Gelenkkette Grund -> Unterarm -> Oberarm -> Wippe. Ortssystem am Fußgelenk, x nach hinten."""
    S, K, m = M["stromabnehmer"], M["schraube_dunkel"], MeshBuilder(); X = lambda s: s - MA.STROMABNEHMER[0]; Z = lambda z: z - MA.STROMABNEHMER[1]
    for s_, y in ((18.770, -0.40), (18.770, 0.40), (19.560, -0.40), (19.560, 0.40)): isolator(m, M, X(s_), y, Z(3.645), Z(3.900), 0.052, 4, "isolator_rot"); add_box(m, K, (0.20, 0.17, 0.025), (X(s_), y, Z(3.630)), r=0.004)
    isolator(m, M, X(18.460), 0.0, Z(3.63), Z(3.905), 0.040, 4); add_box(m, K, (0.16, 0.16, 0.02), (X(18.46), 0, Z(3.625)))
    for y in (-0.40, 0.40): add_box(m, S, (1.26, 0.055, 0.050), (X(19.200), y, Z(3.930)), r=0.008)
    for s_ in (18.60, 19.10, 19.80): add_box(m, S, (0.050, 0.80, 0.045), (X(s_), 0, Z(3.930)), r=0.008)
    cylinder(m, S, (0, -0.32, 0), (0, 0.32, 0), 0.048, 16); add_box(m, S, (0.34, 0.30, 0.060), (X(19.23), 0, Z(3.965)), r=0.01)          # Fußgelenk
    for y in (-0.30, 0.30): add_box(m, S, (0.10, 0.03, 0.12), (0, y, -0.03), r=0.006)
    cylinder(m, M["gummi"], (X(19.600), 0.0, Z(3.990)), (X(19.840), 0.0, Z(3.990)), 0.112, 20); add_box(m, S, (0.03, 0.26, 0.23), (X(19.595), 0, Z(3.990)), r=0.006); add_box(m, S, (0.03, 0.26, 0.23), (X(19.850), 0, Z(3.990)), r=0.006); cylinder(m, M["schraube"], (0.06, 0.07, 0.03), (X(19.60), 0.07, Z(4.06)), 0.009, 6)
    grund = m.build(name + "_Grund", coll, parent); grund.location = SA; grund.rotation_euler = (0, 0, math.pi)
    u = MeshBuilder(); cylinder(u, S, (0, 0, 0), (L_U, 0, 0), 0.047, 14); add_box(u, S, (0.17, 0.13, 0.13), (0.02, 0, 0.005), r=0.02); add_box(u, S, (0.14, 0.14, 0.12), (L_U, 0, 0), r=0.02); cylinder(u, S, (L_U, -0.12, 0), (L_U, 0.12, 0), 0.036, 12); tube(u, M["kupfer"], fillet_path([(0.05, 0.10, 0.02), (0.30, 0.09, 0.06), (L_U - 0.25, 0.08, 0.06), (L_U + 0.02, 0.10, 0.02)], 0.08), 0.009, 6); un = u.build(name + "_Unterarm", coll, grund)
    o = MeshBuilder()
    cylinder(o, S, (-0.20, 0, -0.035), (0.10, 0, 0.010), 0.030, 10); cylinder(o, S, (0, 0, 0), (0.62, 0, 0), 0.036, 12)          # Oberarm: Rohr, ab 0,55 m gegabelt
    for s in (-1, 1): cylinder(o, S, (0.55, s * 0.02, 0), (L_O - 0.02, s * 0.30, 0), 0.022, 10); cylinder(o, S, (0.05, s * 0.09, 0), (0.62, s * 0.045, 0), 0.010, 6)
    cylinder(o, S, (0, -0.10, 0), (0, 0.10, 0), 0.042, 12); cylinder(o, S, (L_O - 0.02, -0.34, 0), (L_O - 0.02, 0.34, 0), 0.019, 10); cylinder(o, S, (L_O * 0.62, -0.150, 0), (L_O * 0.62, 0.150, 0), 0.010, 8); cylinder(o, M["schraube"], (0.02, 0.0, -0.060), (L_O - 0.08, 0.0, -0.045), 0.008, 6); ob = o.build(name + "_Oberarm", coll, un)
    w = MeshBuilder(); wippe(w, M); wi = w.build(name + "_Wippe", coll, ob)
    k = MeshBuilder(); L = koppel_laenge(); cylinder(k, S, (0, 0, 0), (L, 0, 0), 0.013, 8); add_lathe(k, S, [(0.0, 0.02), (0.024, 0.012), (0.024, -0.012), (0.0, -0.02)], 12, mat4(rot_x(math.pi / 2))); ko = k.build(name + "_Koppel", coll, grund)
    t = dict(grund=grund, unter=un, ober=ob, wippe=wi, koppel=ko); pose(t, 0.0); grund["stromabnehmer"] = True; return t


KOPPEL_F = np.array([18.500 - MA.STROMABNEHMER[0], 3.965 - MA.STROMABNEHMER[1]])          # Fußpunkt der Kuppelstange (Zeichnung 8442)


def _koppelpunkt(h):
    u, o = winkel(h); k = np.array([L_U * math.cos(u), L_U * math.sin(u)]); d = np.array([-0.200, -0.035]); return k + np.array([d[0] * math.cos(o) - d[1] * math.sin(o), d[0] * math.sin(o) + d[1] * math.cos(o)])


def koppel_laenge(): return float(np.linalg.norm(_koppelpunkt(H_AUF) - KOPPEL_F))


def wippe(w, M):
    """Wippe: zwei Schleifleisten im Abstand 0,57 m, Auflaufhörner, Federkästen."""
    G, S = M["dachgeraet_hell"], M["stromabnehmer"]
    for dx in (-0.285, 0.285):
        add_box(w, M["kohle"], (0.036, 1.03, 0.024), (dx, 0, 0.118), r=0.004); add_box(w, G, (0.044, 1.12, 0.020), (dx, 0, 0.097), r=0.004)
        for s in (-1, 1): tube(w, G, fillet_path([(dx, s * 0.52, 0.105), (dx, s * 0.72, 0.092), (dx, s * 0.90, 0.010), (dx, s * WIPPE / 2, -0.175)], 0.16, 6), 0.0125, 8); add_box(w, G, (0.07, 0.09, 0.055), (dx, s * 0.36, 0.058), r=0.008)
    for s in (-1, 1): add_box(w, S, (0.60, 0.032, 0.032), (0, s * 0.36, 0.030), r=0.006); add_box(w, S, (0.08, 0.05, 0.07), (0, s * 0.33, 0.0), r=0.008); tube(w, G, np.array([(-0.285, s * 0.915, -0.02), (0.285, s * 0.915, -0.02)]), 0.009, 6)
    cylinder(w, S, (0, -0.36, 0), (0, 0.36, 0), 0.015, 10)


def pose(t, f):
    """f = 0 gesenkt, 1 gehoben: Drehwinkel der Gelenkkette um y."""
    h = H_AB + (H_AUF - H_AB) * f; u, o = winkel(h); t["unter"].location = (0, 0, 0); t["unter"].rotation_euler = (0, -u, 0); t["ober"].location = (L_U, 0, 0); t["ober"].rotation_euler = (0, -(o - u), 0); t["wippe"].location = (L_O - 0.02, 0, 0); t["wippe"].rotation_euler = (0, o, 0); p = _koppelpunkt(h) - KOPPEL_F; t["koppel"].location = (KOPPEL_F[0], 0, KOPPEL_F[1]); t["koppel"].rotation_euler = (0, -math.atan2(p[1], p[0]), 0)


# ------------------------------------------------------------------ Leitungen über den Übergängen
def dachleitung(mb, M, art):
    """Kabel über dem Übergang (Mitte x = 0). art: 'bogen' an den äußeren Übergängen, 'spirale' zwischen den Mittelwagen."""
    if art == "bogen":
        for y in (-0.34, -0.20, 0.20, 0.34): tube(mb, M["kabel"], fillet_path([(0.62, y, 3.640), (0.30, y, 3.86), (0.0, y, 3.965), (-0.30, y, 3.86), (-0.62, y, 3.640)], 0.30, 8), 0.024, 8)
        tube(mb, M["kabel"], fillet_path([(0.95, 0.62, 3.645), (0.42, 0.62, 3.92), (0.0, 0.62, 4.030), (-0.42, 0.62, 3.92), (-0.95, 0.62, 3.645)], 0.35, 8), 0.034, 10)
        for d in (-1, 1): add_box(mb, M["dachgeraet_dunkel"], (0.10, 0.86, 0.06), (d * 0.64, 0, 3.645), r=0.01); add_box(mb, M["dachgeraet_dunkel"], (0.16, 0.14, 0.08), (d * 0.97, 0.62, 3.650), r=0.01)
        return
    for d in (-1, 1):          # aufgerollte Hochspannungsleitung
        t = np.linspace(0, 2.6 * 2 * math.pi, 78); r = 0.275 - 0.028 * t / (2 * math.pi); a = -math.pi / 2 + t; P = np.stack([d * (1.02 + r * np.cos(a)), 0.44 + 0.055 * t / (2 * math.pi), 3.925 + r * np.sin(a)], 1); tube(mb, M["kabel"], P, 0.026, 8); add_box(mb, M["dachgeraet_dunkel"], (0.52, 0.30, 0.03), (d * 1.02, 0.50, 3.630), r=0.006); add_box(mb, M["dachgeraet_dunkel"], (0.04, 0.22, 0.50), (d * 1.02, 0.51, 3.86), r=0.006); isolator(mb, M, d * 0.60, 0.50, 3.63, 3.90, 0.042, 4, "isolator_rot")
    tube(mb, M["kabel"], fillet_path([(0.60, 0.50, 3.91), (0.30, 0.50, 4.03), (0.0, 0.50, 4.085), (-0.30, 0.50, 4.03), (-0.60, 0.50, 3.91)], 0.25, 8), 0.026, 8)
    for y in (-0.46, -0.32, -0.18): tube(mb, M["kabel"], fillet_path([(0.62, y, 3.640), (0.30, y, 3.86), (0.0, y, 3.965), (-0.30, y, 3.86), (-0.62, y, 3.640)], 0.30, 8), 0.024, 8)
    for d in (-1, 1): add_box(mb, M["dachgeraet_dunkel"], (0.10, 0.46, 0.06), (d * 0.64, -0.32, 3.645), r=0.01)


def baue_dach(mbs, w, M):
    mb = mbs["kasten"]; n = w.name; f = w.f
    if w.end: klima_fst(mb, M); zusatzgeraet(mb, M)
    if n in MA.STROMRICHTER: a, b = MA.STROMRICHTER[n]; stromrichter(mb, M, f(a), f(b), 1 if w.end else -1)
    a, b, d = MA.KLIMA[n]; klimageraet(mb, M, f, a, b, d)
    if w.erste: hochspannung(mb, M)
    if w.wc: drucklufterzeugung(mb, M)
    for s in MA.ANTENNEN.get(n, []): antenne(mb, M, f(s))
    y = 1.045
    for s in (1, -1): tube(mb, M["kabel"], np.array([(w.x0 + 0.05, s * y, 3.632), ((xe(5.0) if w.end else w.x1 - 0.05), s * y, 3.632)]), 0.018, 6)
