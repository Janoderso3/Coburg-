"""Unterflur sichtbare Teile am Wagenkasten: Konsolen der Neigetechnik, Schläuche und Kabel über den Drehgestellen, Kurzkupplung zwischen den Wagen,
Fahrmotoren hinter dem Schott (die Gelenkwelle läuft durch eine Öffnung)."""
import math
import numpy as np

import flaechen411 as FL
import masse411 as MA
import drehgestell411 as DG
from bau import add_box, add_lathe, mat4, cylinder, tube, fillet_path, rot_y


def baue(mb, w, M):
    G, D, H = M["drehgestell"], M["trog_dunkel"], M["drehgestell_grau"]; DG.konsolen(mb, M, w); z = 1.062
    for c, d in ((MA.DZ / 2, 1), (-MA.DZ / 2, -1)):          # Rohre und Kästen unter dem Boden über dem Drehgestell
        for y, r, m in ((-.62, .020, "edelstahl"), (-.56, .014, "kabel"), (.58, .022, "edelstahl"), (.66, .014, "kabel"), (.72, .012, "kabel")): cylinder(mb, M[m], (c - 2.10 * d, y, z - .035), (c + (1.9 if not (w.end and d > 0) else 1.5) * d, y, z - .035), r, 8)
        for x in (-1.45, 1.10): add_box(mb, D, (.42, .60, .080), (c + d * x, .10, z - .050), r=.012, seg=1)
        for s in (1, -1):
            for x in (-1.55, 1.45): tube(mb, M["gummi"], fillet_path([(c + d * x, s * .80, z - .02), (c + d * x, s * .82, .90), (c + d * (x - math.copysign(.18, x)), s * .86, .80), (c + d * (x - math.copysign(.30, x)), s * .88, .74)], .07), .018, 8)
        if w.name in ("W2", "W3", "W5", "W6"): x = c - d * 2.46; cylinder(mb, H, (x - d * .02, -d * -.040, .585), (x + d * .10, -d * -.040, .585), .150, 24); cylinder(mb, D, (x + d * .098, d * .040, .585), (x + d * .104, d * .040, .585), .125, 24)
    # Kurzkupplung unter dem Übergang, Leitungen zwischen den Wagen
    for x, d in ([(w.x0, -1)] if w.end else [(w.x1, 1), (w.x0, -1)]):
        add_box(mb, G, (.36, .46, .34), (x - d * .20, 0, .760), r=.03, seg=1); cylinder(mb, G, (x - d * .05, 0, .760), (x + d * .203, 0, .760), .095, 22); cylinder(mb, H, (x + d * .110, 0, .760), (x + d * .150, 0, .760), .135, 22); add_box(mb, D, (.30, 1.90, .16), (x - d * .20, 0, .980), r=.02, seg=1)
        for y in (-.62, .62): cylinder(mb, M["daempfer_dunkel"], (x - d * .30, y, .800), (x + d * .203, y, .800), .048, 16); add_box(mb, G, (.14, .16, .20), (x - d * .28, y, .860), r=.014, seg=1)
        for i, y in enumerate((-.42, -.34, -.27, .27, .35, .43)): tube(mb, M["kabel"], fillet_path([(x - d * .10, y, .93), (x + d * .06, y, .74 - .02 * (i % 3)), (x + d * .203, y, .66 - .02 * (i % 3))], .08), .019 if i % 2 else .014, 8)
