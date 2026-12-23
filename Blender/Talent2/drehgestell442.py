"""Drehgestelle des Talent 2 (Bauart FLEXX Compact): Triebdrehgestell unter dem Führerstand (Radstand 2,30 m, Räder 840 mm) und
Jakobsdrehgestelle (2,80 m, 770 mm; das mittlere angetrieben). Rahmen innen gelagert, Räder von außen ganz sichtbar, zwischen den Rädern der
abgesenkte Träger mit Luftfedern. Lage der sichtbaren Teile nach den Zeichnungen 6442 / 8442 und Foto 442 270, Verdecktes angenommen.
Lokale Koordinaten: Drehgestellmitte auf Schienenoberkante; beim Triebdrehgestell zeigt +x zur Zugspitze."""
import math
import numpy as np
from shapely.geometry import Polygon

import bau
import masse442 as MA
from bau import MeshBuilder, add_lathe, add_box, cylinder, tube, mat4, rot_x, rot_y, fillet_path
from drehgestell612 import platte, bolzen, scheibe

SI = 0.680


def radsatz(M, R, trieb):
    """Radsatz um die Achsmitte: Lauffläche blank, Bremsscheibe außen auf der Radscheibe, Nabe mit Deckel."""
    mb = MeshBuilder(); k = R - 0.4445
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0))
        add_lathe(mb, M["rad"], [(0.095, -0.03), (0.130, -0.03), (0.140, 0.0), (0.17, 0.022), (R - 0.115, 0.036), (R - 0.075, 0.018), (R - 0.060, 0.0)][::-1], 40, T)
        add_lathe(mb, M["lauf"], [(R - 0.060, 0.0), (0.463 + k, 0.0), (0.4705 + k, 0.008), (0.473 + k, 0.016), (0.470 + k, 0.024), (0.456 + k, 0.031), (0.4485 + k, 0.040), (0.446 + k, 0.065), (0.4445 + k, 0.095), (0.441 + k, 0.128), (0.436 + k, 0.135), (R - 0.040, 0.135)][::-1], 48, T)
        add_lathe(mb, M["rad"], [(R - 0.040, 0.135), (R - 0.048, 0.130), (R - 0.064, 0.110), (R - 0.080, 0.098), (0.175, 0.098), (0.160, 0.118), (0.152, 0.140), (0.138, 0.147), (0.118, 0.147)], 40, T)
        add_lathe(mb, M["bremsscheibe"], [(R - 0.088, 0.098), (R - 0.088, 0.116), (0.195, 0.116), (0.195, 0.098)], 40, T, smooth=False)
        for j in range(8): a = j * math.pi / 4 + 0.2; bolzen(mb, M["schraube_dunkel"], 0.215 * math.cos(a), 0.215 * math.sin(a), s * (SI + 0.116), s, 0.012, 0.007)
        add_lathe(mb, M["drehgestell_grau"], [(0.118, 0.147), (0.112, 0.160), (0.0, 0.163)], 24, T)
        for j in range(3): a = j * 2 * math.pi / 3; bolzen(mb, M["schraube"], 0.075 * math.cos(a), 0.075 * math.sin(a), s * (SI + 0.162), s, 0.010, 0.006)
    cylinder(mb, M["drehgestell"], (0, -0.66, 0), (0, 0.66, 0), 0.085, 18, caps=False)
    if trieb: add_lathe(mb, M["motor"], [(0.10, -0.30), (0.225, -0.28), (0.235, -0.20), (0.235, -0.10), (0.10, -0.06)][::-1], 28, mat4(rot_x(-math.pi / 2), (0, 0.0, 0)))
    else:
        for o in (-0.055, 0.027): cylinder(mb, M["bremsscheibe"], (0, o, 0), (0, o + 0.028, 0), 0.290, 30)
    return mb


def zange(mb, M, xa, e, s, R):
    """Bremszange am Rad, zur Drehgestellmitte hin: Gehäuse innen und außen, Beläge, Arm zum Rahmen, Leitungen."""
    G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]; x = xa - e * 0.235
    platte(mb, G, [(x + e * 0.095, R - 0.115), (x + e * 0.110, R + 0.010), (x + e * 0.080, R + 0.130), (x - e * 0.060, R + 0.150), (x - e * 0.235, R + 0.100), (x - e * 0.270, R - 0.010), (x - e * 0.200, R - 0.115)], s * 0.822, s * 0.905, r=0.02, fase=0.012)
    platte(mb, H, [(x + e * 0.090, R - 0.105), (x + e * 0.090, R + 0.110), (x - e * 0.075, R + 0.120), (x - e * 0.075, R - 0.105)], s * 0.800, s * 0.818, r=0.02, fase=0.003)
    add_box(mb, G, (0.25, 0.10, 0.20), (x - e * 0.09, s * 0.615, R + 0.01), r=0.02); add_box(mb, G, (0.10, 0.34, 0.15), (x - e * 0.215, s * 0.740, R + 0.01), r=0.02)
    for a, b in ((0.02, 0.055), (0.02, -0.050), (-0.13, 0.055), (-0.13, -0.050)): bolzen(mb, K, x + e * a, R + b, s * 0.905, s, 0.015, 0.012)
    scheibe(mb, H, x - e * 0.055, R + 0.004, s * 0.905, s, [(0.0, 0.030), (0.038, 0.030), (0.046, 0.022), (0.048, 0.0)], 18)
    tube(mb, M["kabel"], fillet_path([(x - e * 0.05, s * 0.925, R + 0.10), (x - e * 0.10, s * 0.955, R + 0.23), (x - e * 0.28, s * 0.96, R + 0.27), (x - e * 0.44, s * 0.93, R + 0.20)], 0.06), 0.011, 6)


def daempfer(mb, M, p, q, r=0.058, hell="daempfer", dick=0.52):
    """Hydraulischer Dämpfer von p (Kasten) nach q (Drehgestell): dickes Rohr, schlankes Rohr, Kolbenstange, Augen."""
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; cylinder(mb, M[hell], p + d * 0.05, p + d * dick * L, r, 20); cylinder(mb, M["daempfer_dunkel"], p + d * (dick * L - 0.012), p + d * (dick * L + 0.006), r * 1.04, 20); cylinder(mb, M[hell], p + d * dick * L, p + d * 0.80 * L, r * 0.80, 20); cylinder(mb, M["stahl"], p + d * 0.80 * L, q, 0.019, 10)
    for v in (p, q): cylinder(mb, M["schraube_dunkel"], v + [0, -0.042, 0], v + [0, 0.042, 0], 0.042, 14)


def senkrecht(mb, M, x, y, z0, z1, r=0.036):
    zm = z0 + (z1 - z0) * 0.56; cylinder(mb, M["daempfer_dunkel"], (x, y, z0 + 0.03), (x, y, zm), r, 14); cylinder(mb, M["daempfer_dunkel"], (x, y, zm - 0.01), (x, y, z1 - 0.10), r * 1.18, 14); cylinder(mb, M["stahl"], (x, y, z1 - 0.12), (x, y, z1), 0.014, 8)
    for z in (z0, z1): cylinder(mb, M["schraube_dunkel"], (x, y - 0.035, z), (x, y + 0.035, z), 0.034, 12)


def luftfeder(mb, M, x, y, z0, z1, r):
    h = z1 - z0; add_lathe(mb, M["luftfeder"], [(r * 0.72, z0 + 0.02), (r * 0.90, z0 + 0.03), (r, z0 + h * 0.38), (r * 0.99, z0 + h * 0.62), (r * 0.86, z1 - 0.03), (r * 0.74, z1 - 0.02)][::-1], 30, mat4(None, (x, y, 0))); add_lathe(mb, M["drehgestell"], [(0.0, z0 - 0.02), (r * 0.80, z0 - 0.02), (r * 0.80, z0 + 0.022), (0.0, z0 + 0.022)][::-1], 26, mat4(None, (x, y, 0))); add_lathe(mb, M["drehgestell_grau"], [(0.0, z1 - 0.022), (r * 0.98, z1 - 0.022), (r * 0.98, z1), (0.0, z1)][::-1], 28, mat4(None, (x, y, 0)))


def innenrahmen(mb, M, A, R, zu, zo, b):
    """Innenliegende Längsträger mit Achslagern; b = halbe Länge des abgesenkten Mittelstücks."""
    G, H = M["drehgestell"], M["drehgestell_grau"]
    for s in (-1, 1):
        t = [(-A - 0.22, R + 0.10), (-A - 0.12, R + 0.235), (-A + 0.16, R + 0.245), (-b - 0.22, R + 0.18), (-b, zo), (b, zo), (b + 0.22, R + 0.18), (A - 0.16, R + 0.245), (A + 0.12, R + 0.235), (A + 0.22, R + 0.10), (A + 0.17, R - 0.10), (A - 0.12, R - 0.13), (b + 0.20, R - 0.03), (b, zu), (-b, zu), (-b - 0.20, R - 0.03), (-A + 0.12, R - 0.13), (-A - 0.17, R - 0.10)]
        platte(mb, G, t, s * 0.470, s * 0.610, r=0.02, fase=0.010)
        for e in (1, -1): cylinder(mb, H, (e * A, s * 0.455, R), (e * A, s * 0.630, R), 0.150, 24); add_box(mb, M["gummi"], (0.24, 0.12, 0.035), (e * A, s * 0.54, R + 0.262), r=0.008)
    for e in (1, -1): add_box(mb, G, (0.12, 1.00, 0.10), (e * (A + 0.17), 0, R + 0.13), r=0.015)


def rahmen_trieb(M):
    """Triebdrehgestell (Endwagen)."""
    mb = MeshBuilder(); A, R = MA.RADSTAND_T / 2, MA.R_RAD_T; G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]; innenrahmen(mb, M, A, R, 0.290, 0.470, 0.46)
    cylinder(mb, G, (0.24, -0.98, 0.440), (0.24, 0.98, 0.440), 0.085, 18); cylinder(mb, G, (-0.24, -0.98, 0.440), (-0.24, 0.98, 0.440), 0.085, 18); add_box(mb, G, (0.60, 1.10, 0.13), (0, 0, 0.440), r=0.02)
    for s in (-1, 1):
        platte(mb, G, [(0.735, 0.540), (0.690, 0.600), (0.560, 0.560), (0.440, 0.500), (-0.440, 0.500), (-0.560, 0.560), (-0.690, 0.600), (-0.735, 0.540), (-0.640, 0.420), (-0.470, 0.300), (0.470, 0.300), (0.640, 0.420)], s * 0.880, s * 1.130, r=0.02, fase=0.012)
        add_lathe(mb, G, [(0.0, 0.490), (0.235, 0.490), (0.235, 0.560), (0.200, 0.700), (0.0, 0.705)][::-1], 26, mat4(None, (0, s * 1.02, 0))); luftfeder(mb, M, 0.0, s * 1.02, 0.722, 0.915, 0.272)
        for x in (-0.33, 0.33): add_box(mb, H, (0.10, 0.12, 0.055), (x, s * 1.02, 0.525), r=0.01)
        platte(mb, H, [(-0.300, 0.330), (0.300, 0.330), (0.300, 0.470), (-0.300, 0.470)], s * 1.128, s * 1.142, r=0.02, fase=0.003)
        for x in (-0.26, 0.26):
            for z in (0.355, 0.445): bolzen(mb, K, x, z, s * 1.142, s)
        add_box(mb, M["weiss"], (0.13, 0.004, 0.060), (-0.10, s * 1.1435, 0.400)); add_box(mb, M["gelb"], (0.040, 0.004, 0.040), (0.05, s * 1.1435, 0.400))
        for e in (1, -1): zange(mb, M, e * A, e, s, R)
        # Schlingerdämpfer: hinten am Kasten (hoch), vorn am Drehgestellträger
        daempfer(mb, M, (-1.230, s * 1.325, 0.712), (-0.225, s * 1.325, 0.606)); platte(mb, G, [(-0.330, 0.480), (-0.120, 0.480), (-0.150, 0.655), (-0.290, 0.655)], s * 1.130, s * 1.280, r=0.012, fase=0.008)
        senkrecht(mb, M, 0.330, s * 1.205, 0.400, 0.880); add_box(mb, G, (0.10, 0.12, 0.09), (0.330, s * 1.165, 0.400), r=0.012); cylinder(mb, M["schraube"], (0.46, s * 1.19, 0.46), (0.46, s * 1.19, 0.90), 0.010, 8)
        for z in (0.47, 0.68, 0.89): add_box(mb, M["schraube"], (0.036, 0.030, 0.040), (0.46, s * 1.19, z), r=0.006)
        for z, r in ((0.655, 0.012), (0.625, 0.009)): tube(mb, M["kabel"], fillet_path([(A - 0.30, s * 0.96, z), (0.52, s * 1.00, z), (0.36, s * 1.10, z - 0.06), (-0.36, s * 1.10, z - 0.06), (-0.52, s * 1.00, z), (-A + 0.30, s * 0.96, z)], 0.08), r, 6)
        # Schienenräumer und Sandrohr am führenden Radsatz
        platte(mb, G, [(A + 0.560, 0.560), (A + 0.440, 0.560), (A + 0.440, 0.260), (A + 0.405, 0.125), (A + 0.500, 0.085), (A + 0.560, 0.140)], s * 0.735, s * 0.762, r=0.006); add_box(mb, G, (0.36, 0.26, 0.05), (A + 0.360, s * 0.66, 0.565), r=0.010)
        tube(mb, M["gummi"], fillet_path([(A + 0.760, s * 0.80, 0.600), (A + 0.800, s * 0.80, 0.240), (A + 0.560, s * 0.775, 0.165), (A + 0.330, s * 0.755, 0.045)], 0.05), 0.017, 8)
    cylinder(mb, H, (0, 0, 0.36), (0, 0, 0.93), 0.11, 20); add_box(mb, G, (0.32, 0.46, 0.14), (0, 0, 0.58), r=0.03)
    for s in (-1, 1): cylinder(mb, H, (0.0, s * 0.16, 0.335), (s * 0.66, s * 0.16, 0.335), 0.040, 12)
    for e in (1, -1): xm = e * (A - 0.50); cylinder(mb, M["motor"], (xm, -0.12, 0.50), (xm, 0.43, 0.50), 0.215, 24); add_box(mb, M["motor"], (0.36, 0.40, 0.36), (xm, 0.18, 0.52), r=0.04); add_box(mb, M["motor"], (0.58, 0.19, 0.30), (e * (A - 0.27), -0.20, 0.48), r=0.05); tube(mb, M["kabel"], fillet_path([(xm, 0.28, 0.70), (xm, 0.32, 0.82), (xm - e * 0.18, 0.36, 0.92)], 0.05), 0.026, 8)
    # PZB-Magnet rechts, Antennenträger in der Mitte vorn
    add_box(mb, M["daempfer"], (0.50, 0.180, 0.085), (0.300, -1.160, 0.200), r=0.015); add_box(mb, M["trog_dunkel"], (0.46, 0.15, 0.035), (0.300, -1.160, 0.258), r=0.008); add_box(mb, G, (0.12, 0.07, 0.17), (0.300, -1.150, 0.330), r=0.01); add_box(mb, M["trog_dunkel"], (0.42, 0.50, 0.06), (A + 0.50, 0, 0.300), r=0.012); add_box(mb, G, (0.05, 0.60, 0.05), (A + 0.40, 0, 0.42), r=0.01)
    for y in (-0.22, 0.22): add_box(mb, G, (0.04, 0.04, 0.16), (A + 0.40, y, 0.36), r=0.004)
    return mb


def rahmen_jakob(M, trieb):
    """Jakobsdrehgestell: trägt beide Wagenenden auf vier Luftfedern; ohne Antrieb mit Magnetschienenbremse."""
    mb = MeshBuilder(); A, R = MA.RADSTAND_J / 2, MA.R_RAD_J; G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube_dunkel"]; innenrahmen(mb, M, A, R, 0.250, 0.430, 0.72)
    for x in (-0.42, 0.42): cylinder(mb, G, (x, -0.96, 0.380), (x, 0.96, 0.380), 0.080, 18)
    add_box(mb, G, (1.00, 1.05, 0.12), (0, 0, 0.375), r=0.02)
    for s in (-1, 1):
        platte(mb, G, [(1.030, 0.600), (0.980, 0.665), (0.830, 0.640), (0.690, 0.500), (-0.690, 0.500), (-0.830, 0.640), (-0.980, 0.665), (-1.030, 0.600), (-0.900, 0.440), (-0.700, 0.265), (0.700, 0.265), (0.900, 0.440)], s * 0.880, s * 1.120, r=0.02, fase=0.012)
        for x in (-0.400, 0.400): luftfeder(mb, M, x, s * 0.99, 0.522, 0.742, 0.232)
        platte(mb, H, [(-0.200, 0.300), (0.200, 0.300), (0.200, 0.455), (-0.200, 0.455)], s * 1.118, s * 1.132, r=0.02, fase=0.003)
        for x in (-0.165, 0.165):
            for z in (0.325, 0.430): bolzen(mb, K, x, z, s * 1.132, s)
        add_box(mb, M["weiss"], (0.18, 0.004, 0.032), (0.52, s * 1.1215, 0.430)); add_box(mb, M["weiss"], (0.10, 0.004, 0.055), (-0.04, s * 1.1335, 0.378)); add_box(mb, G, (0.10, 0.26, 0.24), (0.0, s * 0.99, 0.610), r=0.02)
        for e in (1, -1): zange(mb, M, e * A, e, s, R)
        daempfer(mb, M, (s * 1.020, s * 1.235, 0.625), (s * 0.085, s * 1.235, 0.505), 0.050, "daempfer_dunkel"); add_box(mb, G, (0.15, 0.14, 0.12), (s * 0.060, s * 1.180, 0.490), r=0.012); platte(mb, H, [(s * 0.960, 0.590), (s * 1.080, 0.590), (s * 1.080, 0.800), (s * 0.960, 0.800)], s * 1.165, s * 1.190, r=0.01, fase=0.004)
        for x in (-0.720, 0.720): senkrecht(mb, M, x, s * 1.165, 0.330, 0.770, 0.032)
        for z, r in ((0.700, 0.012), (0.680, 0.009)): tube(mb, M["kabel"], fillet_path([(A - 0.34, s * 0.96, z - 0.05), (1.00, s * 1.05, z), (0.70, s * 1.14, z - 0.19), (-0.70, s * 1.14, z - 0.19), (-1.00, s * 1.05, z), (-A + 0.34, s * 0.96, z - 0.05)], 0.08), r, 6)
        if not trieb:          # Magnetschienenbremse
            platte(mb, M["trog_dunkel"], [(-0.580, 0.215), (0.580, 0.215), (0.610, 0.155), (0.580, 0.098), (-0.580, 0.098), (-0.610, 0.155)], s * 0.705, s * 0.795, r=0.004)
            for x in np.linspace(-0.50, 0.50, 9): add_box(mb, G, (0.100, 0.075, 0.030), (x, s * 0.750, 0.086), r=0.003)
            for x in (-0.44, 0.44): cylinder(mb, G, (x, s * 0.750, 0.21), (x, s * 0.750, 0.31), 0.036, 12)
        for e in (1, -1): platte(mb, G, [(e * (A - 0.62), 0.260), (e * (A - 0.40), 0.215), (e * (A - 0.40), 0.150), (e * (A - 0.66), 0.150), (e * (A - 0.70), 0.200)], s * 0.830, s * 0.870, r=0.008, fase=0.004)
    cylinder(mb, H, (0, 0, 0.30), (0, 0, 0.80), 0.16, 22); add_box(mb, G, (0.40, 0.50, 0.12), (0, 0, 0.50), r=0.03)
    for e in (1, -1):
        if trieb: xm = e * (A - 0.52); cylinder(mb, M["motor"], (xm, -0.12, 0.46), (xm, 0.43, 0.46), 0.205, 24); add_box(mb, M["motor"], (0.34, 0.40, 0.34), (xm, 0.18, 0.48), r=0.04); add_box(mb, M["motor"], (0.58, 0.19, 0.28), (e * (A - 0.28), -0.20, 0.44), r=0.05)
        else: add_box(mb, G, (0.26, 0.13, 0.13), (e * (A - 0.40), 0, 0.47), r=0.02); add_box(mb, H, (0.24, 0.16, 0.05), (e * (A - 0.20), 0, R + 0.02), r=0.01)
    return mb


def baue_drehgestelle(M, parent_end, parent_zug, coll=None):
    """parent_end: {Wagenname: Objekt} der Endwagen, parent_zug: Wurzel des Zuges. Rückgabe Liste [(Objekt, [Radsätze])]."""
    netz = {}; out = []; RT, RJ = MA.R_RAD_T, MA.R_RAD_J
    def hol(k, f):
        if k not in netz: netz[k] = f().mesh(k)
        return netz[k]
    def setze(name, mesh, parent, x, A, R, rad, art):
        o = bau.new_object(name, mesh, coll, parent); o.location = (x, 0, 0); o["art"] = art; o["achsstand"] = 2 * A; rs = []
        for j, xa in enumerate((A, -A)): r = bau.new_object(f"{name}_Radsatz{j + 1}", rad, coll, o); r.location = (xa, 0, R); r["radius"] = R; rs.append(r)
        out.append((o, rs))
    for n, p in parent_end.items(): setze(n + "_DG", hol("DG_Trieb", lambda: rahmen_trieb(M)), p, MA.X_V - MA.S_DG1, MA.RADSTAND_T / 2, RT, hol("Rad_T", lambda: radsatz(M, RT, True)), "Triebdrehgestell")
    for i, x in enumerate(MA.JAKOBS):
        t = i == 1; setze(f"Jakobsdrehgestell{i + 1}", hol("DG_Jakob_" + ("T" if t else "L"), lambda: rahmen_jakob(M, t)), parent_zug, x, MA.RADSTAND_J / 2, RJ, hol("Rad_J_" + ("T" if t else "L"), lambda: radsatz(M, RJ, t)), "Jakobsdrehgestell mit Antrieb" if t else "Jakobsdrehgestell")
    return out
