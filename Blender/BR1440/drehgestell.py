"""Drehgestelle des 1440: Enddrehgestell (Triebdrehgestell, Achsstand 2,44 m) und Jakobs-Drehgestell
(Laufdrehgestell zwischen zwei Wagen, Achsstand 2,70 m), Räder 850 mm neu.

Aufbau je Drehgestell (eigene Objekte, damit ein Spiel sie bewegen kann):
  Drehgestell_N        Ursprung im Drehzapfen auf Schienenhöhe (z = 0), dreht um z (Bogenlauf)
    Radsatz_N_1/2      Ursprung in der Achsmitte (z = 0,425), dreht um die lokale y-Achse
Spurweite 1435 mm, Radrückenabstand 1360 mm. Außenliegende Rahmen mit Achslagern, Primärfedern
(Schraubenfedern), Luftfedern als Sekundärfederung, Schlingerdämpfer, Bremse und Fahrmotor.
"""
import math
import numpy as np
import bau
from bau import MeshBuilder, add_lathe, add_box, cylinder, tube, mat4, rot_x, rot_y, rot_z, set_frame, fillet_path

R_RAD = 0.425
SPUR_I = 1.360 / 2             # Innenseite Radreifen (Radrückenabstand / 2)
RAD_B = 0.135                  # Radbreite
Y_LAGER = 1.02                 # Achslager (außen)
Y_RAHMEN = 1.02                # Langträger


def radsatz(M, bremsscheiben=False, getriebe=False):
    """Radsatz in lokalen Koordinaten: Ursprung Achsmitte, Achse = y."""
    mb = MeshBuilder()
    for s in (-1, 1):
        # Rad als Drehkörper um die y-Achse: Profil (r, y) von innen nach außen
        y0 = s * SPUR_I
        # Profil (r, Abstand von der Innenseite nach außen); add_lathe dreht um die lokale z-Achse,
        # die hier auf ±y gelegt wird. Laufkreis/Spurkranz blank, Radscheibe dunkel.
        Tw = mat4(rot_x(-math.pi / 2), (0, y0, 0)) if s > 0 else mat4(rot_x(math.pi / 2), (0, y0, 0))
        mb_r = MeshBuilder()
        add_lathe(mb_r, M["rad"], [(0.10, 0.0), (0.14, 0.0), (0.33, 0.03), (0.40, 0.01)], 40, Tw)
        add_lathe(mb_r, M["lauf"], [(0.40, 0.01), (0.445, 0.0), (0.448, 0.012), (0.425, 0.030), (0.418, 0.135)], 40, Tw)
        add_lathe(mb_r, M["rad"], [(0.418, 0.135), (0.40, 0.135), (0.33, 0.10), (0.14, 0.11), (0.10, 0.11)], 40, Tw)
        mb.extend(mb_r)
        # Achslagergehäuse außen
        cylinder(mb, M["drehgestell_grau"], (0, s * 0.94, 0), (0, s * 1.10, 0), 0.115, 20)
        add_lathe(mb, M["drehgestell_grau"], [(0.115, 0.0), (0.09, 0.03), (0.0, 0.035)], 20,
                  mat4(rot_x(-math.pi / 2) if s > 0 else rot_x(math.pi / 2), (0, s * 1.10, 0)))
        if bremsscheiben:
            # Wellenbremsscheiben
            cylinder(mb, M["rost"], (0, s * 0.30, 0), (0, s * 0.42, 0), 0.32, 32)
    cylinder(mb, M["metall"], (0, -0.95, 0), (0, 0.95, 0), 0.085, 20)
    if getriebe:
        add_box(mb, M["drehgestell"], (0.38, 0.32, 0.44), (0.06, -0.30, 0.0), r=0.06)
    return mb


def _federn(mb, M, x, y, z0, z1, r=0.085, wind=5, draht=0.018):
    """Schraubenfeder als Rohr entlang einer Wendel."""
    n = wind * 16
    t = np.linspace(0, wind * 2 * math.pi, n)
    zz = np.linspace(z0, z1, n)
    path = np.stack([x + r * np.cos(t), y + r * np.sin(t), zz], 1)
    tube(mb, M["feder"], path, draht, 8, caps=False)


def rahmen(M, achsstand, art="end"):
    """Rahmen eines Drehgestells (lokal: Ursprung Drehzapfen auf SO)."""
    mb = MeshBuilder()
    a = achsstand / 2
    zr = R_RAD
    for s in (-1, 1):
        y = s * Y_RAHMEN
        # Langträger: über den Achsen hoch, in der Mitte abgesenkt (gekröpft)
        pts = np.array([(-a - 0.35, y, zr + 0.31), (-a, y, zr + 0.34), (-a + 0.50, y, zr + 0.10),
                        (a - 0.50, y, zr + 0.10), (a, y, zr + 0.34), (a + 0.35, y, zr + 0.31)])
        path = fillet_path(pts, 0.25, 8)
        bau.sweep(mb, M["drehgestell"], [(-0.07, -0.11), (0.07, -0.11), (0.07, 0.11), (-0.07, 0.11)], path,
                  smooth=False, caps=True)
        # Primärfedern über den Achslagern (je zwei)
        for xa in (-a, a):
            for dx in (-0.13, 0.13):
                _federn(mb, M, xa + dx, y, zr + 0.10, zr + 0.24, 0.06, 4, 0.014)
            add_box(mb, M["drehgestell_grau"], (0.42, 0.18, 0.04), (xa, y, zr + 0.10), r=0.01)
        # Luftfeder (Sekundärfederung) auf der Rahmenmitte
        add_lathe(mb, M["gummi"], [(0.0, zr + 0.20), (0.22, zr + 0.20), (0.27, zr + 0.30), (0.24, zr + 0.42),
                                   (0.20, zr + 0.45), (0.0, zr + 0.45)], 28, mat4(None, (0.0, s * 0.98, 0.0)))
        # Schlingerdämpfer (schräg zum Wagenkasten)
        cylinder(mb, M["schwarz"], (0.35, s * 1.12, zr + 0.18), (1.05, s * 1.18, zr + 0.30), 0.04, 12)
        # Vertikaldämpfer an den Achslagern
        cylinder(mb, M["schwarz"], (-a + 0.30, s * 1.14, zr - 0.02), (-a + 0.30, s * 1.14, zr + 0.22), 0.03, 10)
        cylinder(mb, M["schwarz"], (a - 0.30, s * 1.14, zr - 0.02), (a - 0.30, s * 1.14, zr + 0.22), 0.03, 10)
        # Bremszangen/Bremseinheiten an den Rädern
        for xa in (-a, a):
            add_box(mb, M["drehgestell_grau"], (0.16, 0.10, 0.22), (xa + (0.47 if xa < 0 else -0.47) * 1.0, s * 0.74, zr), r=0.02)
    # Querträger
    add_box(mb, M["drehgestell"], (0.32, 2.04, 0.22), (0.0, 0.0, zr + 0.07), r=0.03)
    for xa in (-a, a):
        add_box(mb, M["drehgestell"], (0.12, 2.0, 0.12), (xa * 0.55, 0.0, zr + 0.10), r=0.02)
    if art == "end":
        # Fahrmotoren zwischen den Achsen
        for sg in (-1, 1):
            add_box(mb, M["drehgestell_grau"], (0.46, 0.62, 0.42), (sg * 0.55, 0.22 * sg, zr + 0.02), r=0.07)
            cylinder(mb, M["drehgestell_grau"], (sg * 0.55, 0.22 * sg - 0.31, zr + 0.02), (sg * 0.55, 0.22 * sg - 0.36, zr + 0.02), 0.17, 20)
        # Sandrohre vor den Rädern
        for s in (-1, 1):
            path = np.array([(a + 0.62, s * 0.70, zr + 0.45), (a + 0.62, s * 0.70, zr + 0.05), (a + 0.48, s * 0.70, 0.08)])
            tube(mb, M["schwarz"], fillet_path(path, 0.08), 0.015, 8)
    else:
        # Jakobs-Drehgestell: Drehpfannenträger für die beiden Wagenenden
        add_lathe(mb, M["drehgestell_grau"], [(0.0, zr + 0.18), (0.32, zr + 0.18), (0.32, zr + 0.30), (0.0, zr + 0.30)], 28,
                  mat4(None, (0, 0, 0)))
    # Bahnräumer nur am Enddrehgestell (vorn)
    return mb


def baue_drehgestell(M, name, achsstand, art, coll=None, parent=None, angetrieben=None):
    """Drehgestell mit zwei Radsätzen als Objekte. Rückgabe (rahmen_obj, [radsatz_obj, ...])."""
    if angetrieben is None:
        angetrieben = art == "end"
    mb = rahmen(M, achsstand, art)
    ob = mb.build(name, coll, parent)
    ob["art"] = art
    ob["achsstand"] = achsstand
    rs = []
    rmesh = radsatz(M, bremsscheiben=not angetrieben, getriebe=angetrieben).mesh(f"Radsatz_{'Trieb' if angetrieben else 'Lauf'}")
    for k, xa in enumerate((achsstand / 2, -achsstand / 2)):
        r = bau.new_object(f"{name}_Radsatz{k + 1}", rmesh, coll, ob)
        r.location = (xa, 0.0, R_RAD)
        r["radius"] = R_RAD
        rs.append(r)
    return ob, rs
