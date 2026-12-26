"""Dach des ICE T: Klimaklappen mit Lüftern und Gittern, Antennen, Mulde des Endwagens mit Hochspannungsteil und querbeweglichem
Einholm-Stromabnehmer (Gelenkpunkte aus der DB-Zeichnung), Hochspannungsleitung über den Wagenübergängen.  Vorbild: Pressefoto von oben."""
import math
import numpy as np
from shapely.geometry import Polygon, Point, box
import shapely.affinity

import flaechen411 as FL
import form411 as FO
import masse411 as MA
import bau
from bau import MeshBuilder, add_box, add_lathe, mat4, cylinder, tube, fillet_path, rot_x, rot_y, rot_z, empty
from flaechen411 import region, laibung, rand_innen, XN

D = FL.Dach()
KEIN = np.array([])
GC = np.unique(np.round(np.concatenate([-np.linspace(0, FL.C_DACH, 15), np.linspace(0, FL.C_DACH, 15)]), 5))
_y, _z = FO.kontur_u(np.linspace(FL.U_NAHT, FO.U_GES, 200)); _y, _z = _y[::-1], _z[::-1]


def zr(y): return float(np.interp(abs(y), _y, _z))
def xe(s): return XN - s


C_VENT = (0.919, 1.152)                                # Querlage der seitlichen Dachlüfter


def neig(y):
    n = D.normal(np.array([0.0]), np.array([float(y)]))[0]; return rot_x(-math.atan2(n[1], n[2]))


# ====================================================================== Öffnungen und Klappen
def klappen(w):
    """Klappen (x0, x1, Art) auf dem Dach."""
    if w.end: return [(xe(7.103), xe(5.150), "front"), (xe(15.175), xe(13.151), "klein")]
    s = 1 if w.name == "W2" else -1; f = lambda a, b, k: (min(s * a, s * b), max(s * a, s * b), k); return [f(9.030, 10.447, "luefter"), f(7.621, 9.030, "zwei")]


def oeffnungen(w):
    """[(Fläche (x, c), Art)] – Löcher in der Dachhaut."""
    out = []
    for a, b, k in klappen(w):
        m = (a + b) / 2
        if k == "front": out.append((box(b - 1.10, -0.80, b - 0.35, 0.80), "gitter"))
        elif k == "klein": out += [(box(m - 0.27, -0.88, m + 0.27, -0.76), "gitter")] + [(box(x - 0.025, y - 0.14, x + 0.025, y + 0.14), "schlitz") for x in (a + 0.07, b - 0.07) for y in (-0.52, 0.62)]
        elif k == "luefter": out += [(Point(m + d, 0).buffer(0.315, quad_segs=9), "luefter") for d in (-0.345, 0.345)]
        else: out += [(box(m - 0.03, y - 0.20, m + 0.03, y + 0.20), "schlitz") for y in (-0.55, 0.55)]
    if not w.end: d = 1 if w.name == "W2" else -1; x0, x1 = sorted((d * 7.950, d * 9.010)); out += [(box(x0, min(s * C_VENT[0], s * C_VENT[1]), x1, max(s * C_VENT[0], s * C_VENT[1])), "gitter") for s in (1, -1)]          # seitliche Dachlüfter (Zeichnung z 3,50 bis 3,70)
    return out


def _oeffnung(mb, M, g, k):
    x0, c0, x1, c1 = g.bounds; laibung(mb, D, g, 0.085 if k != "schlitz" else 0.03, M["dachgeraet_dunkel"], step=0.10)
    if k == "luefter":
        m = g.centroid; r = (x1 - x0) / 2; z = zr(0); region(mb, D, g, M["nische"], KEIN, KEIN, off=-0.16); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.03), (0.07, 0.028), (0.085, 0.0)], 14, mat4(None, (m.x, 0, z - 0.075)))
        for q in range(8): a = q * math.pi / 4; add_box(mb, M["dachgeraet_dunkel"], (r * 0.80, 0.13, 0.005), (m.x + math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, z - 0.085), rot=rot_z(a) @ rot_x(0.45))
        for q in np.arange(-r + 0.045, r - 0.01, 0.045): l = math.sqrt(r * r - q * q); cylinder(mb, M["schraube"], (m.x - l, q, zr(q) - 0.002), (m.x + l, q, zr(q) - 0.002), 0.0022, 4)
        for q in (0.35, 0.68): t = np.linspace(0, 2 * math.pi, 25); tube(mb, M["schraube"], np.stack([m.x + q * r * np.cos(t), q * r * np.sin(t), np.array([zr(v) - 0.002 for v in q * r * np.sin(t)])], 1), 0.0026, 4, caps=False)
    elif k == "gitter":
        region(mb, D, g, M["nische"], KEIN, GC, off=-0.085); quer = c1 - c0 > x1 - x0
        if quer:
            for x in np.arange(x0 + 0.03, x1 - 0.01, 0.042): c = np.linspace(c0, c1, 9); A = D.place(np.full(9, x), c, -0.002); B = D.place(np.full(9, x - 0.022), c, -0.040); mb.add(np.concatenate([A, B]), [(i, i + 1, 10 + i, 9 + i) for i in range(8)], M["gitter"], flip_to=np.tile([1.0, 0, 0.6], (18, 1))); mb.add(np.concatenate([A, B]) + [-0.003, 0, 0], [(i, i + 1, 10 + i, 9 + i) for i in range(8)], M["gitter"], flip_to=np.tile([-1.0, 0, -0.6], (18, 1)))
        else:
            for x in np.arange(x0 + 0.030, x1 - 0.01, 0.038): A, B = D.place(np.array([x, x]), np.array([c0, c1]), -0.003); cylinder(mb, M["schraube_dunkel"], A, B, 0.0028, 4)
            for c in np.linspace(c0, c1, 4)[1:-1]: A, B = D.place(np.array([x0, x1]), np.array([c, c]), -0.006); cylinder(mb, M["schraube_dunkel"], A, B, 0.004, 4)
    else: region(mb, D, g, M["nische"], KEIN, KEIN, off=-0.03)


def _klappe(mb, M, a, b, k):
    """Fugen, Scharniere und Schrauben einer Klappe."""
    c = 0.955; g = rand_innen(box(a, -c, b, c), 0.005); region(mb, D, g, M["fuge_dach"], KEIN, GC, off=0.0006)
    for x in (a, b):
        for y in (-0.72, -0.36, 0.0, 0.36, 0.72): p = D.place(np.array([x]), np.array([y]), 0.004)[0]; add_box(mb, M["dachgeraet"], (0.030, 0.085, 0.012), p, r=0.003, rot=neig(y))
    for y in (-0.915, 0.915):
        for x in np.linspace(a + 0.12, b - 0.12, 8): add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.004), (0.010, 0.003), (0.012, 0.0)], 8, mat4(neig(y), D.surface(np.array([x]), np.array([y]))[0]), smooth=False)


def antenne(mb, M, x, h, r0, r1):
    z = zr(0); add_lathe(mb, M["dachgeraet_dunkel"], [(0.0, h), (r1 * 0.7, h - 0.004), (r1, h - 0.02), (r0, 0.05), (r0 * 2.0, 0.02), (r0 * 2.3, 0.0)], 14, mat4(None, (x, 0, z)))


def sockel(mb, M, x):
    z = zr(0); add_box(mb, M["dachgeraet"], (0.16, 0.24, 0.014), (x, 0, z + 0.005), r=0.004); add_box(mb, M["schraube_dunkel"], (0.07, 0.13, 0.020), (x, 0, z + 0.020), r=0.004)
    for a in (-0.045, 0.045):
        for y in (-0.085, 0.085): cylinder(mb, M["schraube"], (x + a, y, z), (x + a, y, z + 0.055), 0.010, 8)


def baue(mb, w, M, coll=None, parent=None):
    """Alles, was fest auf dem Dach sitzt; Rückgabe des Stromabnehmers (Endwagen) oder None."""
    a, b = (xe(MA.WANNE_DACH[0]) + 0.004, FL.XN - 5.12) if w.end else (w.x0 + 0.42, w.x1 - 0.42)
    for c in (-0.66, -0.30, 0.30, 0.66):          # Längsstöße der Dachbleche, an den Klappen unterbrochen
        g = box(a, c - 0.0016, b, c + 0.0016)
        for x0, x1, _ in klappen(w): g = g.difference(box(x0 - 0.01, -9, x1 + 0.01, 9))
        region(mb, D, g, M["fuge_dach"], KEIN, KEIN, off=0.0004)
    for k in klappen(w): _klappe(mb, M, *k)
    for g, k in oeffnungen(w): _oeffnung(mb, M, g, k)
    if not w.end: _hochspannung_mitte(mb, M, w); return None
    antenne(mb, M, xe(8.00), 0.20, 0.034, 0.018); antenne(mb, M, xe(9.60), 0.56, 0.042, 0.020)
    for s in (12.00, 16.05, 19.20): sockel(mb, M, xe(s))
    z = zr(0); add_box(mb, M["dachgeraet"], (0.20, 0.20, 0.014), (xe(17.30), 0, z + 0.005), r=0.004); add_lathe(mb, M["isolator"], [(0.0, 0.150), (0.030, 0.147), (0.042, 0.130), (0.044, 0.045), (0.056, 0.040), (0.058, 0.010)], 16, mat4(None, (xe(17.30), 0, z)))
    mulde(mb, M); return stromabnehmer(M, w.name + "_Stromabnehmer", parent, coll)


# ====================================================================== Isolatoren
def isolator(mb, M, x, y, z0, z1, r=0.060, R=0.100, n=6, mat="isolator_rot", segs=18, kopf=0.0):
    """Gerippter Stützisolator; kopf = Höhe der Haube."""
    prof = [(0.0, z1 - z0), (r * 0.80, z1 - z0), (r * 0.95, z1 - z0 - max(kopf, 0.012))]; H = z1 - z0 - kopf - 0.03; h = H / n
    for k in range(n)[::-1]: z = 0.02 + k * h; prof += [(r * 0.72, z + h * 0.90), (R * 0.96, z + h * 0.46), (R, z + h * 0.36), (r * 0.80, z + h * 0.16)]
    prof += [(r * 1.15, 0.015), (r * 1.25, 0.0)]; add_lathe(mb, M[mat], prof, segs, mat4(None, (x, y, z0)))


def durchfuehrung(mb, M, p0, p1, r=0.030, R=0.085, n=6, mat="isolator_rot"):
    """Gerippter Kabelendverschluss zwischen zwei Punkten."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); L = np.linalg.norm(p1 - p0); T = mat4(bau.frame_from_axis((p1 - p0) / L), p0); prof = [(0.0, 0.0), (r, 0.001)]
    for k in range(n): z = L * (k + 0.5) / n; prof += [(r, z - 0.012), (R * (1 - 0.05 * k), z), (r, z + 0.006)]
    add_lathe(mb, M[mat], (prof + [(r, L - 0.001), (0.0, L)])[::-1], 16, T)


# ====================================================================== Mulde des Endwagens
def mulde(mb, M):
    """Feste Einbauten der Stromabnehmermulde: Gerätekästen, Laufrollenhebel, Hauptschalter, Isolatoren, Leitungen."""
    zb = MA.WANNE_DACH[3]; P, H, S = M["dachwanne"], M["hebel"], M["schraube_dunkel"]; B = M["muldenkasten"]

    def kasten(s0, s1, y0, y1, z1, bolz=True, mat=None):
        mt = mat or B; add_box(mb, mt, (s1 - s0, y1 - y0, z1 - zb), (xe((s0 + s1) / 2), (y0 + y1) / 2, (zb + z1) / 2), r=0.012)
        if bolz:
            d = (s1 - s0 - 0.12, y1 - y0 - 0.12); add_box(mb, mt, (d[0], d[1], 0.012), (xe((s0 + s1) / 2), (y0 + y1) / 2, z1 + 0.004), r=0.003)
            for i in range(6):
                for q in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, 0.012), (0.009, 0.010), (0.011, 0.0)], 6, mat4(None, (xe((s0 + s1) / 2) + d[0] * (i / 5 - 0.5) * 0.92, (y0 + y1) / 2 + q * (d[1] / 2 - 0.025), z1 + 0.010)), smooth=False)
    kasten(21.60, 22.52, -0.96, -0.20, 3.860); kasten(21.60, 22.36, 0.50, 0.96, 3.800, False); add_lathe(mb, M["schraube"], [(0.0, 0.03), (0.10, 0.026), (0.115, 0.0)], 20, mat4(None, (xe(22.02), -0.55, 3.872)))
    isolator(mb, M, xe(22.15), 0.18, 3.56, 4.162, 0.085, 0.152, 6, kopf=0.06); add_box(mb, S, (0.34, 0.34, 0.03), (xe(22.15), 0.18, 3.56), r=0.006)
    # Führung des Stromabnehmerschlittens: vier Hebel mit Laufrollen, Querträger
    for s in (22.95, 23.72):
        for q in (1, -1):
            prof = Polygon([(-0.10, 3.52), (0.10, 3.52), (0.11, 3.66), (0.055, 3.80), (0.050, 3.900), (0.0, 3.950), (-0.050, 3.900), (-0.040, 3.790), (-0.10, 3.660)]).buffer(0.012, quad_segs=3); T = bau.plane_map((xe(s) - 0.012, q * 0.930, 0), (0, q * 1.0, 0), (0, 0, 1), (1, 0, 0)); pr = shapely.affinity.skew(prof, xs=-22, origin=(0, 3.52)); bau.extrude_2d(mb, H, pr, 0.024, T); bau.extrude_2d(mb, H, pr, 0.024, bau.plane_map((xe(s) - 0.075, q * 0.930, 0), (0, q * 1.0, 0), (0, 0, 1), (1, 0, 0))); y = q * (0.930 - (3.895 - 3.52) * math.tan(math.radians(22)))
            cylinder(mb, M["schraube"], (xe(s) - 0.095, y, 3.895), (xe(s) + 0.030, y, 3.895), 0.018, 10); cylinder(mb, M["stahl"], (xe(s) - 0.050, y, 3.895), (xe(s) - 0.014, y, 3.895), 0.048, 18)
        add_box(mb, S, (0.07, 1.84, 0.06), (xe(s) + 0.12, 0, 3.560), r=0.006)
    # hinterer Teil: Kästen, Hauptschalter, Stützer, Endverschluss
    kasten(24.05, 25.98, -0.40, 0.36, 3.700); kasten(24.90, 25.95, -0.94, -0.46, 3.760); add_box(mb, M["schraube"], (0.90, 0.06, 0.010), (xe(25.42), -0.70, 3.770)); kasten(24.10, 24.75, 0.46, 0.94, 3.700, False)
    for s, y, c in ((24.32, 0.12, "stromabnehmer"), (24.61, -0.10, "isolator_kopf")): isolator(mb, M, xe(s), y, 3.70, 4.130, 0.060, 0.100, 6); add_lathe(mb, M[c], [(0.0, 0.12), (0.055, 0.116), (0.072, 0.085), (0.066, 0.0)], 18, mat4(None, (xe(s), y, 4.125)))
    isolator(mb, M, xe(24.52), 0.70, 3.70, 4.080, 0.062, 0.105, 6, "isolator_hell"); isolator(mb, M, xe(25.55), 0.74, 3.52, 3.960, 0.120, 0.182, 5, kopf=0.10); add_lathe(mb, S, [(0.0, 0.05), (0.035, 0.045), (0.04, 0.0)], 12, mat4(None, (xe(25.55), 0.74, 3.955)))
    # Vakuum-Hauptschalter: liegende Schaltkammer auf zwei Stützern
    for s in (24.98, 25.42): isolator(mb, M, xe(s), 0.18, 3.70, 4.000, 0.055, 0.092, 5)
    durchfuehrung(mb, M, (xe(24.92), 0.18, 4.075), (xe(25.46), 0.18, 4.075), 0.052, 0.086, 8, "isolator_rot"); add_box(mb, S, (0.05, 0.16, 0.16), (xe(24.90), 0.18, 4.075), r=0.01); add_box(mb, S, (0.05, 0.16, 0.16), (xe(25.48), 0.18, 4.075), r=0.01); add_box(mb, B, (0.24, 0.20, 0.16), (xe(25.20), -0.12, 3.78), r=0.012)
    cylinder(mb, M["muldenpfosten"], (xe(25.32), -0.70, 3.77), (xe(25.32), -0.70, 4.150), 0.034, 14); add_box(mb, M["muldenpfosten"], (0.15, 0.15, 0.018), (xe(25.32), -0.70, 3.78), r=0.004); add_box(mb, S, (0.12, 0.10, 0.05), (xe(25.32), -0.70, 4.165), r=0.006)
    # Endverschluss zum Stützer am Wagenende, Dachleitung
    for s, y in ((26.08, 0.0), (26.70, 0.0)): isolator(mb, M, xe(s), y, 3.62, 4.135, 0.055, 0.098, 6); add_box(mb, S, (0.14, 0.10, 0.085), (xe(s), y, 4.170), r=0.008)
    add_box(mb, B, (0.90, 0.50, 0.03), (xe(26.34), 0, 3.620), r=0.004); add_box(mb, S, (0.05, 0.40, 0.12), (xe(26.10), 0, 3.56)); add_box(mb, S, (0.05, 0.40, 0.12), (xe(26.65), 0, 3.56)); durchfuehrung(mb, M, (xe(25.58), 0.02, 4.02), (xe(25.90), 0.0, 4.150), 0.032, 0.105, 6, "isolator_dunkel"); tube(mb, M["kabel_rot"], fillet_path([(xe(24.95), 0.05, 3.80), (xe(25.30), 0.04, 3.90), (xe(25.60), 0.02, 4.03)], 0.06), 0.032, 10); cylinder(mb, S, (xe(25.88), 0, 4.145), (xe(26.08), 0, 4.180), 0.026, 10); cylinder(mb, M["stahl"], (xe(26.08), 0, 4.205), (xe(26.70), 0, 4.205), 0.018, 10)
    tube(mb, M["kabel"], fillet_path([(xe(24.32), 0.12, 4.235), (xe(24.42), 0.30, 4.30), (xe(24.72), 0.32, 4.12), (xe(24.90), 0.18, 4.15)], 0.08), 0.020, 8); tube(mb, M["kabel"], fillet_path([(xe(24.61), -0.10, 4.235), (xe(24.80), -0.20, 4.28), (xe(24.95), 0.02, 4.16)], 0.06), 0.018, 8); tube(mb, M["kabel"], fillet_path([(xe(25.55), 0.74, 4.00), (xe(25.42), 0.55, 4.08), (xe(25.48), 0.26, 4.09)], 0.06), 0.018, 8)
    for i, y in enumerate((-0.98, 0.985)): tube(mb, M["kabel"], fillet_path([(xe(21.62), y, 3.56), (xe(23.8), y, 3.56), (xe(24.4), y * 0.97, 3.60), (xe(26.80), y * 0.97, 3.56)], 0.10), 0.022, 8)


# ====================================================================== Stromabnehmer
P0 = np.array([xe(23.45), 0.0, 4.060])                  # Fußgelenk (Zeichnung)
L_U, L_O, L_K = 1.650, 1.850, 1.134                    # Unterarm, Oberarm, Kuppelstange
F_K = np.array([23.45 - 22.655, 3.976 - 4.060])         # Fußpunkt der Kuppelstange gegen das Fußgelenk (nach vorn, nach oben)
HEBEL = (-0.290, -0.098)                               # Hebel am Oberarm, in dessen Richtung
A_AB, A_AUF = math.radians(0.6), math.radians(28.0)
ZR_NEIG = 1.55                                         # Neigeachse des Kastens (Höhe)


def _oberarm(a):
    """Winkel b des Oberarms (gegen hinten waagerecht) zum Unterarmwinkel a aus der Viergelenkkette."""
    k = L_U * np.array([math.cos(a), math.sin(a)]); f = lambda b: np.linalg.norm(k + HEBEL[0] * np.array([-math.cos(b), math.sin(b)]) + HEBEL[1] * np.array([math.sin(b), math.cos(b)]) - F_K) - L_K; bs = np.radians(np.linspace(-4, 45, 200)); v = [f(b) for b in bs]; i = next(i for i in range(199) if v[i] * v[i + 1] <= 0); lo, hi = bs[i], bs[i + 1]
    for _ in range(40):
        m = (lo + hi) / 2
        if f(lo) * f(m) <= 0: hi = m
        else: lo = m
    return (lo + hi) / 2


def pose(t, f):
    """Stellung 0 (gesenkt) bis 1 (gehoben) der Gelenkkette."""
    a = A_AB + (A_AUF - A_AB) * f; b = _oberarm(a); k = L_U * np.array([math.cos(a), math.sin(a)]); h = k + HEBEL[0] * np.array([-math.cos(b), math.sin(b)]) + HEBEL[1] * np.array([math.sin(b), math.cos(b)]) - F_K
    t["unter"].rotation_euler = (0, -a, 0); t["ober"].rotation_euler = (0, a + b - math.pi, 0); t["wippe"].rotation_euler = (0, math.pi - b, 0); t["koppel"].rotation_euler = (0, -math.atan2(h[1], h[0]), 0)


def hoehe(f): a = A_AB + (A_AUF - A_AB) * f; b = _oberarm(a); return P0[2] + L_U * math.sin(a) + L_O * math.sin(b) + 0.128


def stromabnehmer(M, name, parent, coll=None):
    """Schlitten (dreht bei Neigung zurück) -> Grundrahmen -> Unterarm -> Oberarm -> Wippe, dazu die Kuppelstange."""
    S, R, K = M["stromabnehmer"], M["stromabnehmer_rot"], M["schraube_dunkel"]; m = MeshBuilder(); X = lambda s: xe(s); o = np.array([X(23.45), 0, ZR_NEIG])
    # Schlitten: grauer Rahmen mit Diagonalen auf den Laufrollen
    H = M["schlitten"]
    for s in (22.90, 23.78): add_box(m, H, (0.075, 1.56, 0.070), (X(s), 0, 3.780), r=0.008); [add_box(m, H, (0.10, 0.16, 0.030), (X(s), q * 0.70, 3.830), r=0.006) for q in (1, -1)]
    for q in (1, -1): add_box(m, H, (0.90, 0.075, 0.065), (X(23.34), q * 0.56, 3.780), r=0.008); L = math.hypot(0.80, 1.0); add_box(m, H, (L, 0.055, 0.045), (X(23.34), 0, 3.775), r=0.006, rot=rot_z(q * math.atan2(1.0, 0.80)))
    for s in (22.90, 23.40):
        for q in (1, -1): isolator(m, M, X(s), q * 0.64, 3.815, 4.200, 0.062, 0.108, 6, kopf=0.075); add_lathe(m, M["schraube"], [(0.0, 0.03), (0.016, 0.028), (0.018, 0.0)], 8, mat4(None, (X(s), q * 0.64, 4.198))); P = np.array([(X(s), q * 0.64, 4.185), (X(s), q * 0.47, 4.150), (X(s), q * 0.36, 4.030)]); [add_box(m, R, (0.075, 0.18 if i == 0 else 0.17, 0.018), (P[i] + P[i + 1]) / 2, r=0.004, rot=rot_x(math.atan2(P[i + 1][2] - P[i][2], P[i + 1][1] - P[i][1]))) for i in range(2)]
    # Grundrahmen rot: zwei Längs-, drei Querträger, Fußgelenk, Luftfederantrieb mit Kurvenscheibe
    for q in (1, -1): add_box(m, R, (1.19, 0.060, 0.090), (X(23.24), q * 0.345, 3.990), r=0.008)
    for s in (22.68, 23.05, 23.80): add_box(m, R, (0.075, 0.70, 0.085), (X(s), 0, 3.990), r=0.008)
    cylinder(m, R, (P0[0], -0.36, P0[2]), (P0[0], 0.36, P0[2]), 0.046, 18); [add_box(m, R, (0.13, 0.026, 0.15), (P0[0], q * 0.335, 4.045), r=0.010) for q in (1, -1)]; cylinder(m, M["gummi"], (X(23.62), 0.10, 3.985), (X(23.62), 0.21, 3.985), 0.118, 26); cylinder(m, R, (X(23.62), 0.095, 3.985), (X(23.62), 0.215, 3.985), 0.076, 20); add_box(m, K, (0.10, 0.12, 0.10), (X(23.76), -0.12, 4.03), r=0.012); add_box(m, M["anzeige_gruen"], (0.004, 0.10, 0.055), (X(23.84), 0.02, 3.992)); cylinder(m, S, (X(23.55), -0.18, 4.02), (X(22.80), -0.18, 4.02), 0.034, 14)
    [add_box(m, R, (0.05, 0.020, 0.09), (P0[0] + F_K[0], q * 0.045, 4.012), r=0.008) for q in (1, -1)]; cylinder(m, M["schraube"], (P0[0] + F_K[0], -0.06, P0[2] + F_K[1]), (P0[0] + F_K[0], 0.06, P0[2] + F_K[1]), 0.012, 10); tube(m, M["kabel"], fillet_path([(X(23.70), -0.12, 4.05), (X(23.90), 0.00, 4.14), (X(24.10), 0.10, 4.16), (X(24.30), 0.12, 4.22)], 0.08), 0.020, 8)
    m.localize(o); sl = m.build(name + "_Schlitten", coll, parent); sl.location = o; gr = empty(name + "_Grund", coll, sl, tuple(P0 - o))
    u = MeshBuilder(); add_lathe(u, R, [(0.0, 0.0), (0.056, 0.001), (0.052, 0.45), (0.044, L_U - 0.05), (0.0, L_U - 0.049)][::-1], 16, mat4(rot_y(math.pi / 2), (0, 0, 0))); add_box(u, R, (0.15, 0.15, 0.13), (0.02, 0, 0), r=0.02); cylinder(u, R, (L_U, -0.150, 0), (L_U, 0.150, 0), 0.052, 16); [cylinder(u, K, (L_U, q * 0.150, 0), (L_U, q * 0.165, 0), 0.044, 14) for q in (1, -1)]; tube(u, M["kabel"], np.array([(0.05, 0.030, 0.058), (0.5, 0.028, 0.056), (L_U - 0.06, 0.026, 0.050)]), 0.007, 6); [cylinder(u, K, (x, 0, 0), (x + 0.012, 0, 0), 0.056, 14) for x in np.linspace(0.25, L_U - 0.22, 6)]; un = u.build(name + "_Unterarm", coll, gr)
    # Ortssystem des Oberarms: x zur Wippe, z nach unten
    b = MeshBuilder(); cylinder(b, S, (0, -0.205, 0), (0, 0.205, 0), 0.036, 14)
    for q in (1, -1): cylinder(b, S, (-0.02, q * 0.185, 0.0), (L_O, q * 0.500, 0.0), 0.027, 12); tube(b, S, np.array([(0.0, q * 0.185, 0.0), (-0.200, q * 0.10, -0.006), (HEBEL[0], q * 0.030, -HEBEL[1])]), 0.022, 8); cylinder(b, M["stahl"], (0.35, q * 0.243, 0), (0.98, -q * 0.350, 0), 0.0045, 5)
    cylinder(b, S, (0.55, -0.285, 0), (0.55, 0.285, 0), 0.012, 8); cylinder(b, S, (L_O, -0.56, 0), (L_O, 0.56, 0), 0.020, 12); cylinder(b, M["stahl"], (0.05, 0.0, 0.060), (L_O - 0.05, 0.36, 0.062), 0.009, 6); add_box(b, S, (0.17, 0.035, 0.035), (0.20, 0.032, 0.060), r=0.004); ob = b.build(name + "_Oberarm", coll, un); ob.location = (L_U, 0, 0)
    v = MeshBuilder(); _wippe(v, M); wi = v.build(name + "_Wippe", coll, ob); wi.location = (L_O, 0, 0); k = MeshBuilder(); cylinder(k, M["stahl"], (0, 0, 0), (L_K, 0, 0), 0.014, 10); [add_lathe(k, S, [(0.0, 0.022), (0.026, 0.014), (0.026, -0.014), (0.0, -0.022)], 12, mat4(rot_x(math.pi / 2), (x, 0, 0))) for x in (0.0, L_K)]; ko = k.build(name + "_Koppel", coll, gr); ko.location = (F_K[0], 0, F_K[1]); t = dict(schlitten=sl, grund=gr, unter=un, ober=ob, wippe=wi, koppel=ko); pose(t, 0.0); return t


def _wippe(w, M):
    """Wippe 1950 mm: zwei Schleifleisten auf gebogenen Trägern, Auflaufhörner, Federkästen."""
    S, G = M["stromabnehmer"], M["wippe"]; y = np.linspace(-0.62, 0.62, 13)
    for dx in (-0.265, 0.265):
        z = 0.118 - 0.020 * (np.abs(y) / 0.62) ** 2; q = np.array([(dx, a, b) for a, b in zip(y, z)]); n = len(q)
        for a, b, h0, h1, mat in ((-0.018, 0.018, 0.000, 0.022, "kohle"), (-0.024, 0.024, -0.024, 0.0, "wippe")):
            R = [q + [a, 0, h0], q + [b, 0, h0], q + [b, 0, h1], q + [a, 0, h1]]; V = np.concatenate(R)
            for i in range(4): j = (i + 1) % 4; nrm = [(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)][i]; w.add(np.concatenate([R[i], R[j]]), [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)], M[mat], flip_to=np.tile(np.array(nrm, float), (2 * n, 1)))
        for s in (-1, 1): tube(w, G, fillet_path([(dx, s * 0.60, 0.088), (dx, s * 0.76, 0.070), (dx, s * 0.90, -0.015), (dx, s * 0.965, -0.150), (dx, s * 0.975, -0.215)], 0.12, 6), 0.0125, 8); add_box(w, S, (0.085, 0.10, 0.075), (dx * 0.86, s * 0.505, 0.045), r=0.010); cylinder(w, S, (dx * 0.86, s * 0.505, 0.0), (dx * 0.86, s * 0.505, 0.09), 0.018, 8)
    for s in (-1, 1): add_box(w, S, (0.52, 0.036, 0.032), (0, s * 0.505, 0.010), r=0.006); tube(w, G, np.array([(-0.265, s * 0.905, -0.022), (0.265, s * 0.905, -0.022)]), 0.008, 6)


# ====================================================================== Hochspannungsleitung der Mittelwagen
def _hochspannung_mitte(mb, M, w):
    """An jedem Wagenende: Stützisolator, roter gerippter Endverschluss, Kabel in den Dachschlitz; vorn dazu die Leitungswendel über den Übergang."""
    S = M["schraube_dunkel"]
    for d in (1, -1):
        x = (w.x1 if d > 0 else w.x0) - d * 0.330; z = zr(0); q = -d; add_box(mb, S, (0.26, 0.26, 0.022), (x, 0, z + 0.008), r=0.006); isolator(mb, M, x, 0, z + 0.010, 4.215, 0.062, 0.112, 6, kopf=0.02); add_box(mb, S, (0.13, 0.13, 0.045), (x, 0, 4.232), r=0.008)
        for a in (-0.09, 0.09): cylinder(mb, M["schraube"], (x + a, 0.09, z), (x + a, 0.09, z + 0.05), 0.012, 8); cylinder(mb, M["schraube"], (x + a, -0.09, z), (x + a, -0.09, z + 0.05), 0.012, 8)
        p = np.array([(x - d * 0.10, q * 0.05, 4.215), (x - d * 0.42, q * 0.28, 4.090), (x - d * 0.80, q * 0.55, 3.950)]); cylinder(mb, M["kabel_rot"], p[0], p[1], 0.030, 12); durchfuehrung(mb, M, p[0] * .72 + p[1] * .28, p[1], 0.030, 0.098, 4, "isolator_hrot"); tube(mb, M["kabel"], fillet_path([p[1], p[2], (x - d * 1.05, q * 0.72, 3.880), (x - d * 1.28, q * 0.84, 3.800), (x - d * 1.62, q * 0.87, zr(0.87) + 0.010)], 0.15, 6), 0.033, 12); c = p[1] * .15 + p[2] * .85; add_box(mb, M["schlitten"], (0.07, 0.12, c[2] - zr(c[1]) + 0.03), (c[0], c[1], (c[2] + zr(c[1])) / 2), r=0.006); add_box(mb, M["schlitten"], (0.14, 0.18, 0.012), (c[0], c[1], zr(c[1]) + 0.004), r=0.003, rot=neig(c[1]))
        g = box(min(x - d * 1.30, x - d * 1.78), min(q * 0.84, q * 0.94), max(x - d * 1.30, x - d * 1.78), max(q * 0.84, q * 0.94)); region(mb, D, g, M["nische"], KEIN, KEIN, off=0.0010); region(mb, D, rand_innen(g.buffer(0.012, join_style=2), 0.010), M["schlitten"], KEIN, KEIN, off=0.0030); cylinder(mb, S, (x + d * 0.02, 0.0, 4.235), (x + d * 0.02, 0.0, 4.262), 0.020, 8)
    # Wendel vom vorderen Stützer zum Nachbarwagen
    vorn = w.name != "W2"; x = w.x1 - 0.330; L = 0.330 * 2 + 2 * MA.SPALT if vorn else 0.330 + 2 * MA.SPALT + (MA.S_ENDE - 26.70); _wendel(mb, M, (x + 0.05, 0, 4.262), (x + L - 0.05, 0, 4.262 if vorn else 4.215))
    if w.name == "W6": x = w.x0 + 0.330; L = 0.330 + 2 * MA.SPALT + (MA.S_ENDE - 26.70); _wendel(mb, M, (x - 0.05, 0, 4.262), (x - L + 0.05, 0, 4.215))


def _wendel(mb, M, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, 145); m = a[None] * (1 - t[:, None]) + b[None] * t[:, None]; f = np.clip(np.minimum(t, 1 - t) / 0.14, 0, 1); w = 2 * math.pi * 9 * t; r = 0.080 * f; m[:, 2] += 0.035 * np.sin(math.pi * t) - 0.0; P = m + np.stack([0 * t, r * np.cos(w), r * np.sin(w)], 1); tube(mb, M["wendel"], P, 0.0135, 6)
