"""Unterflurausrüstung zwischen den Drehgestellen (Kästen des Endwagens nach der Seitenzeichnung, Rückseiten angenommen)."""
import math
import numpy as np
import flaechenhc as FL
import bau
import massehc as MA
from bau import add_box, add_lathe, cylinder, tube, mat4, rot_x, fillet_path

xe = MA.xe


def kasten(mb, M, a, b, z0, z1, y0, y1, mat="trog", deckel=2):
    x0, x1 = xe(b), xe(a); add_box(mb, M[mat], (x1 - x0, abs(y1 - y0), z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r=0.012); s = 1 if y1 > 0 else -1; L = (x1 - x0) / deckel
    for k in range(deckel):
        c = x0 + L * (k + 0.5); add_box(mb, M[mat], (L - 0.05, 0.012, z1 - z0 - 0.05), (c, max(y0, y1, key=abs) + s * 0.004, (z0 + z1) / 2), r=0.004)
        for d in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, 0.008), (0.012, 0.007), (0.014, 0.0)], 8, mat4(rot_x(-s * math.pi / 2), (c + d * (L / 2 - 0.10), max(y0, y1, key=abs) + s * 0.010, z1 - 0.06)))


def baue_unterflur(mbs, w, M):
    if w.art != "end": return
    mb = mbs["kasten"]
    for s in (1, -1):
        kasten(mb, M, 9.243, 10.091, 0.332, 0.582, s * 0.35, s * 1.24, deckel=1); kasten(mb, M, 9.062, 10.271, 0.481, 0.582, s * 0.30, s * 1.30, "trog_dunkel", 1)
        kasten(mb, M, 14.303, 15.757, 0.332, 0.582, s * 0.30, s * 1.26); kasten(mb, M, 14.338, 15.707, 0.242, 0.340, s * 0.42, s * 1.12, "trog_dunkel", 2); kasten(mb, M, 15.953, 17.911, 0.332, 0.582, s * 0.30, s * 1.26, deckel=3); kasten(mb, M, 16.015, 17.847, 0.237, 0.340, s * 0.42, s * 1.12, "trog_dunkel", 3)
        for y, r in ((0.62, 0.021), (0.70, 0.016), (0.78, 0.026)): tube(mb, M["kabel"], np.array([(xe(20.3), s * y, 0.575), (xe(6.8), s * y, 0.575)]), r, 6)
    for a in (11.05, 12.15):          # Luftbehälter quer
        x = xe(a); cylinder(mb, M["trog"], (x, -0.72, 0.40), (x, 0.72, 0.40), 0.165, 22)
        for y in (-0.45, 0.45): add_box(mb, M["trog_dunkel"], (0.36, 0.05, 0.04), (x, y, 0.585)); cylinder(mb, M["trog_dunkel"], (x, y - 0.02, 0.40), (x, y + 0.02, 0.40), 0.170, 22)
        for s in (1, -1): add_lathe(mb, M["trog"], [(0.0, 0.055), (0.08, 0.045), (0.14, 0.020), (0.165, 0.0)], 22, mat4(rot_x(-s * math.pi / 2), (x, s * 0.72, 0.40)))
    kasten(mb, M, 12.60, 13.95, 0.300, 0.600, -0.85, 0.85, deckel=2)
