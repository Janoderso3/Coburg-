"""Drehgestelle des Desiro HC: Triebdrehgestell (Radstand 2,60 m) an den Endwagen, Laufdrehgestell (2,50 m) an den
Mittelwagen, Räder 920 mm, Luftfedern. Lage von Schlingerdämpfer, Achslagerdeckeln und Magnetschienenbremse nach der
Seitenzeichnung und Fotos von 1462 031 und 4462 505; Einzelheiten im verdeckten Bereich sind Annahmen.
Lokale Koordinaten: Ursprung Drehzapfen auf Schienenoberkante, +x zeigt zum eigenen Wagenende."""
import math
import numpy as np
from shapely.geometry import Polygon, Point

import flaechenhc as FL
import bau
import massehc as MA
from bau import MeshBuilder, add_lathe, add_box, cylinder, tube, mat4, rot_x, rot_y, fillet_path, frame_from_axis
from drehgestell612 import platte, feder, bolzen, scheibe

R = MA.R_RAD
SI = 0.680


def radsatz(M, trieb):
    mb = MeshBuilder()
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0)); k = R - 0.4445
        add_lathe(mb, M["rad"], [(0.095, -0.03), (0.130, -0.03), (0.140, 0.0), (0.17, 0.024), (0.34, 0.040), (0.385, 0.016), (0.400, 0.0)][::-1], 40, T)
        add_lathe(mb, M["lauf"], [(0.400, 0.0), (0.463 + k, 0.0), (0.4705 + k, 0.008), (0.473 + k, 0.016), (0.470 + k, 0.024), (0.456 + k, 0.031), (0.4485 + k, 0.040), (0.446 + k, 0.065), (0.4445 + k, 0.095), (0.441 + k, 0.128), (0.436 + k, 0.135), (0.412, 0.135)][::-1], 48, T)
        add_lathe(mb, M["rad"], [(0.412, 0.135), (0.404, 0.128), (0.385, 0.112), (0.36, 0.104), (0.18, 0.104), (0.15, 0.125), (0.12, 0.138), (0.095, 0.138)], 40, T)
        add_lathe(mb, M["bremsscheibe"], [(0.362, 0.104), (0.362, 0.118), (0.210, 0.118), (0.210, 0.104)], 40, T, smooth=False)
        for j in range(6): a = j * math.pi / 3; bolzen(mb, M["schraube_dunkel"], 0.285 * math.cos(a), 0.285 * math.sin(a), s * (SI + 0.118), s, 0.018, 0.006)
        cylinder(mb, M["drehgestell"], (0, s * (SI + 0.13), 0), (0, s * 1.02, 0), 0.075, 18)
    cylinder(mb, M["drehgestell"], (0, -0.70, 0), (0, 0.70, 0), 0.088, 20, caps=False)
    if trieb: add_lathe(mb, M["motor"], [(0.10, -0.30), (0.245, -0.28), (0.255, -0.20), (0.255, -0.10), (0.10, -0.06)][::-1], 28, mat4(rot_x(-math.pi / 2), (0, 0.0, 0)))
    else:
        for y in (-0.30, 0.30):
            for o in (-0.055, 0.027): cylinder(mb, M["bremsscheibe"], (0, y + o, 0), (0, y + o + 0.028, 0), 0.305, 32)
    return mb


def rahmen(M, A, trieb):
    mb = MeshBuilder(); G, H, D, K = M["drehgestell"], M["drehgestell_grau"], M["daempfer"], M["schraube_dunkel"]; r = R
    for s in (-1, 1):
        # Langträger, in der Mitte abgesenkt
        t = [(-A - 0.36, 0.740), (-A + 0.28, 0.745), (-0.62, 0.660), (-0.45, 0.560), (0.45, 0.560), (0.62, 0.660), (A - 0.28, 0.745), (A + 0.36, 0.740), (A + 0.36, 0.640), (A - 0.22, 0.630), (0.72, 0.520), (0.52, 0.380), (-0.52, 0.380), (-0.72, 0.520), (-A + 0.22, 0.630), (-A - 0.36, 0.640)]
        platte(mb, G, t, s * 0.905, s * 1.085, r=0.02, fase=0.010)
        for e in (1, -1):
            xa = e * A
            # Achslager mit Schwinge, Deckel (heller Teller mit vier Laschen), Primärfeder
            sch = Polygon([(xa + e * 0.19, r - 0.10), (xa + e * 0.20, r + 0.10), (xa + e * 0.10, r + 0.175), (xa - e * 0.12, r + 0.175), (xa - e * 0.52, r + 0.09), (xa - e * 0.60, r + 0.03), (xa - e * 0.58, r - 0.06), (xa - e * 0.16, r - 0.155), (xa + e * 0.10, r - 0.165)]).buffer(0); platte(mb, G, sch, s * 0.925, s * 1.085, r=0.02, fase=0.010)
            add_lathe(mb, H, [(0.0, 0.034), (0.120, 0.034), (0.138, 0.026), (0.142, 0.0)], 32, mat4(rot_x(-s * math.pi / 2), (xa, s * 1.085, r)))
            for q in (45, 135, 225, 315): a = math.radians(q); add_box(mb, H, (0.034, 0.012, 0.050), (xa + 0.140 * math.cos(a), s * 1.112, r + 0.140 * math.sin(a)), rot=rot_y(-a + math.pi / 2), r=0.003)
            scheibe(mb, K, xa - e * 0.56, r + 0.02, s * 1.085, s, [(0.0, 0.022), (0.045, 0.022), (0.056, 0.0)], 18)
            x = xa + e * 0.02; add_lathe(mb, M["gummi"], [(0.085, 0.630), (0.105, 0.640), (0.105, 0.665), (0.085, 0.680), (0.085, 0.700), (0.105, 0.712), (0.105, 0.735)][::-1], 18, mat4(None, (x, s * 0.99, 0))); feder(mb, K, x, s * 0.99, 0.625, 0.742, 0.120, 0.015, 2.2)
            cylinder(mb, M["daempfer_dunkel"], (xa + e * 0.27, s * 1.13, 0.42), (xa + e * 0.27, s * 1.13, 0.60), 0.034, 12); cylinder(mb, M["stahl"], (xa + e * 0.27, s * 1.13, 0.59), (xa + e * 0.27, s * 1.13, 0.72), 0.016, 8); add_box(mb, G, (0.10, 0.12, 0.03), (xa + e * 0.27, s * 1.09, 0.735), r=0.006); add_box(mb, G, (0.12, 0.12, 0.03), (xa + e * 0.23, s * 1.07, 0.405), r=0.006)
            # Bremszange an der Radscheibe
            add_box(mb, G, (0.16, 0.20, 0.22), (xa - e * 0.52, s * 0.63, 0.56), r=0.02); add_box(mb, H, (0.22, 0.040, 0.13), (xa - e * 0.31, s * 0.825, r + 0.02), r=0.012); add_box(mb, H, (0.22, 0.040, 0.13), (xa - e * 0.31, s * 0.655, r + 0.02), r=0.012)
            tube(mb, M["kabel"], fillet_path([(xa + e * 0.02, s * 1.13, r + 0.12), (xa - e * 0.10, s * 1.14, r + 0.24), (xa - e * 0.34, s * 1.13, r + 0.22), (xa - e * 0.62, s * 1.10, r + 0.16)], 0.07), 0.013, 6)
        # Luftfeder mit Teller und Zusatzluftbehälter
        add_lathe(mb, M["luftfeder"], [(0.20, 0.800), (0.285, 0.815), (0.325, 0.850), (0.335, 0.890), (0.315, 0.930), (0.26, 0.955), (0.26, 0.975)][::-1], 30, mat4(None, (0, s * 0.95, 0))); add_lathe(mb, G, [(0.0, 0.560), (0.27, 0.560), (0.27, 0.780), (0.21, 0.805), (0.0, 0.805)][::-1], 26, mat4(None, (0, s * 0.95, 0))); add_box(mb, H, (1.199, 0.34, 0.057), (0.0, s * 1.00, 0.9855), r=0.012)
        # Schlingerdämpfer: Halter hängt am Kasten (zur Wagenmitte), Dämpfer fällt zum Wagenende ab
        y = s * 1.205; p, q = np.array([-0.405, y, 0.790]), np.array([0.300, y, 0.690]); d = (q - p) / np.linalg.norm(q - p); cylinder(mb, D, p + d * 0.05, p + d * 0.40, 0.066, 24); cylinder(mb, D, p + d * 0.395, p + d * 0.405, 0.069, 24); cylinder(mb, D, p + d * 0.40, p + d * 0.60, 0.057, 24); cylinder(mb, M["stahl"], p + d * 0.60, q, 0.021, 12)
        for v in (p, q): cylinder(mb, K, v + [0, -0.045, 0], v + [0, 0.045, 0], 0.045, 16)
        h = Polygon([(-0.47, 1.040), (-0.36, 1.040), (-0.36, 0.86), (-0.355, 0.74), (-0.455, 0.74), (-0.46, 0.84)]).union(Polygon([(-0.36, 1.040), (-0.10, 1.040), (-0.10, 1.005), (-0.36, 0.84)]).difference(Polygon([(-0.34, 1.012), (-0.17, 1.012), (-0.34, 0.905)]))); platte(mb, H, h, s * 1.165, s * 1.200, r=0.003, fase=0.004); add_box(mb, G, (0.15, 0.17, 0.11), (0.345, s * 1.13, 0.675), r=0.012)
        # Wankstütze, senkrechter Dämpfer, Höhenstandsgestänge
        cylinder(mb, M["schraube"], (0.52, s * 1.20, 0.50), (0.52, s * 1.20, 0.99), 0.011, 8)
        for z in (0.52, 0.72, 0.97): add_box(mb, M["schraube"], (0.040, 0.034, 0.045), (0.52, s * 1.20, z), r=0.008)
        add_box(mb, M["daempfer_dunkel"], (0.085, 0.085, 0.62), (0.640, s * 1.185, 0.690), r=0.014); add_box(mb, H, (0.13, 0.12, 0.020), (0.640, s * 1.185, 0.372), r=0.005); cylinder(mb, G, (0.52, s * 1.20, 0.505), (0.52, s * 0.90, 0.470), 0.028, 10); add_box(mb, M["gelb"], (0.030, 0.006, 0.030), (0.52, s * 1.219, 0.53), r=0.003)
        add_box(mb, M["weiss"], (0.10, 0.006, 0.055), (-0.62, s * 1.092, 0.600)); add_box(mb, M["gruen"], (0.045, 0.007, 0.055), (-0.555, s * 1.092, 0.600))
        if not trieb:          # Magnetschienenbremse, hochgezogen
            platte(mb, M["trog_dunkel"], [(-0.57, 0.259), (0.57, 0.259), (0.60, 0.190), (0.57, 0.130), (-0.57, 0.130), (-0.60, 0.190)], s * 0.705, s * 0.795, r=0.004)
            for x in np.linspace(-0.48, 0.48, 9): add_box(mb, G, (0.100, 0.075, 0.034), (x, s * 0.750, 0.115), r=0.003)
            for x in (-0.42, 0.42): cylinder(mb, G, (x, s * 0.750, 0.25), (x, s * 0.750, 0.44), 0.040, 12); add_box(mb, G, (0.12, 0.24, 0.05), (x, s * 0.83, 0.440), r=0.01)
    # Querträger, Drehzapfen, Zugstange
    for x in (-0.30, 0.30): cylinder(mb, G, (x, -0.92, 0.500), (x, 0.92, 0.500), 0.080, 18)
    add_box(mb, G, (0.72, 1.30, 0.12), (0, 0, 0.500), r=0.03); cylinder(mb, H, (0, 0, 0.44), (0, 0, 1.02), 0.12, 20); add_box(mb, G, (0.34, 0.52, 0.14), (0, 0, 0.66), r=0.03)
    for s in (-1, 1): cylinder(mb, H, (0.0, s * 0.18, 0.40), (s * 0.70, s * 0.18, 0.40), 0.045, 12)
    cylinder(mb, M["daempfer_dunkel"], (0.12, -0.55, 0.70), (0.12, 0.12, 0.72), 0.040, 12)
    for e in (1, -1):
        add_box(mb, G, (0.10, 1.90, 0.09), (e * (A + 0.36), 0, 0.690), r=0.012)
        if trieb: xm = e * (A - 0.52); cylinder(mb, M["motor"], (xm, -0.10, 0.52), (xm, 0.50, 0.52), 0.235, 24); add_box(mb, M["motor"], (0.40, 0.44, 0.40), (xm, 0.20, 0.54), r=0.04); add_box(mb, M["motor"], (0.62, 0.20, 0.34), (e * (A - 0.28), -0.20, 0.50), r=0.05); tube(mb, M["kabel"], fillet_path([(xm, 0.30, 0.74), (xm, 0.36, 0.86), (xm - e * 0.2, 0.40, 0.98)], 0.06), 0.030, 8)
        else:
            for y in (-0.30, 0.30): add_box(mb, G, (0.26, 0.13, 0.13), (e * (A - 0.40), y, 0.52), r=0.02); add_box(mb, H, (0.24, 0.16, 0.05), (e * (A - 0.20), y, r + 0.02), r=0.01)
    # Schienenräumer und Sandrohr am äußeren Ende
    for s in (-1, 1):
        platte(mb, G, [(A + 0.62, 0.72), (A + 0.50, 0.72), (A + 0.50, 0.30), (A + 0.47, 0.165), (A + 0.545, 0.120), (A + 0.590, 0.155), (A + 0.62, 0.28)], s * 0.735, s * 0.765, r=0.006); add_box(mb, G, (0.24, 0.30, 0.05), (A + 0.49, s * 0.82, 0.700), r=0.010)
        if trieb: tube(mb, M["gummi"], fillet_path([(A + 0.47, s * 0.80, 0.66), (A + 0.50, s * 0.79, 0.40), (A + 0.47, s * 0.77, 0.20), (A + 0.36, s * 0.755, 0.075)], 0.10), 0.020, 8)
    if trieb:          # PZB-Magnet rechts, Antenne in der Mitte
        add_box(mb, M["daempfer"], (0.52, 0.19, 0.13), (A - 0.62, -1.115, 0.215), r=0.02); add_box(mb, G, (0.10, 0.10, 0.30), (A - 0.62, -1.08, 0.40), r=0.01); add_box(mb, M["trog_dunkel"], (0.45, 0.52, 0.07), (A + 0.42, 0, 0.300), r=0.012)
    return mb


def baue_drehgestelle(M, w, name, parent, coll=None, netze=None):
    """Zwei Drehgestelle; vorderes ungedreht, hinteres um 180 Grad gedreht (+x zeigt je zum Wagenende)."""
    netze = netze if netze is not None else {}; k = "trieb" if w.art == "end" else "lauf"; A = (MA.ACHSE_T if k == "trieb" else MA.ACHSE_L) / 2; out = []
    if k not in netze: netze[k] = rahmen(M, A, k == "trieb").mesh("DG_" + k); netze["rad_" + k] = radsatz(M, k == "trieb").mesh("Radsatz_" + k)
    for i, (x, rot) in enumerate(((w.dz / 2, 0.0), (-w.dz / 2, math.pi))):
        o = bau.new_object(f"{name}_DG{i + 1}", netze[k], coll, parent); o.location = (x, 0, 0); o.rotation_euler = (0, 0, rot); o["art"] = "Triebdrehgestell" if k == "trieb" else "Laufdrehgestell"; o["achsstand"] = 2 * A
        for j, xa in enumerate((A, -A)): r = bau.new_object(f"{name}_DG{i + 1}_Radsatz{j + 1}", netze["rad_" + k], coll, o); r.location = (xa, 0, R); r["radius"] = R
        out.append(o)
    return out
