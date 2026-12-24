"""Sitze des Talent 2 (Kiel „Match“): freitragend an der Seitenwand, 2. Klasse mit A-förmigem, 1. Klasse mit V-förmigem
Kopfteil (Beschreibung in der Wikipedia), Klapptisch an der Rückseite, fester Tisch über dem Abfallbehälter in den Sitzgruppen.
Grundnetz vom Desiro HC (sitzehc) mit eigenen Umrissen. u = Blickrichtung ab Lehnenrückseite, v = Abstand von der Wagenmitte."""
import numpy as np
from shapely.geometry import Polygon, box

import flaechen442          # setzt die Suchpfade
import bau
import sitzehc as SI
from bau import MeshBuilder, add_box, cylinder, extrude_2d, plane_map

V_SITZ = (0.560, 1.070)               # Sitzmitten 2. Klasse am Gang und am Fenster
V_ERSTE = {1: (0.500, 1.060), -1: (1.010,)}          # 1. Klasse 2+1
SI.HW = {2: [(.42, .225), (.52, .235), (.66, .2375), (.80, .228), (.92, .208), (.985, .194), (1.01, .196), (1.06, .196), (1.13, .180), (1.20, .160), (1.245, .138), (1.268, .100), (1.280, .060)],
         1: [(.42, .230), (.52, .242), (.66, .245), (.80, .232), (.92, .202), (.985, .176), (1.02, .176), (1.10, .196), (1.18, .220), (1.235, .226), (1.265, .206), (1.285, .160), (1.296, .100)]}
SI.UF = {2: [(.42, .230), (.50, .218), (.62, .196), (.80, .163), (.92, .137), (.985, .124), (1.01, .130), (1.08, .134), (1.16, .124), (1.22, .106), (1.255, .080), (1.280, .040)],
         1: [(.42, .234), (.50, .224), (.62, .203), (.80, .170), (.92, .142), (.985, .128), (1.02, .136), (1.10, .144), (1.18, .138), (1.235, .120), (1.270, .090), (1.296, .044)]}
SI.UR = [(.42, .105), (.70, .058), (1.00, .018), (1.10, .004), (1.18, .000), (1.23, .004), (1.262, .016), (1.296, .034)]
SI.ZL = {2: [.42, .52, .66, .80, .91, .985, 1.05, 1.12, 1.19, 1.245, 1.268, 1.280], 1: [.42, .52, .66, .80, .92, .990, 1.08, 1.17, 1.23, 1.265, 1.285, 1.296]}
SI.GRENZE = {2: 5, 1: 5}


def seitenstoff(mb, M):
    """Seitenflächen der Polster mit demselben Stoffraster belegen wie die Sitzflächen (sonst wäre das Bild dort verzerrt)."""
    import innenbilder442 as IB
    st = [mb.mats.index(m) for m in (M["stoff1"], M["stoff2"]) if m in mb.mats]; V = np.asarray(mb.verts, float)
    for i, f in enumerate(mb.faces):
        if mb.fmat[i] not in st: continue
        P = V[f]; n = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(n)
        if l > 1e-12 and abs(n[1]) > .70 * l: mb.uvs[i] = [(p[0] / IB.STOFF_B, p[2] / IB.STOFF_H) for p in P]
    return mb


def klapptisch(mb, M, vc):
    """Hochgeklappter Tisch an der Rückenschale."""
    r = np.array([-.058, 0, .30]); r = r / np.linalg.norm(r); n = np.array([-r[2], 0, r[0]]); o = np.array([.052, vc, .755]) + n * .006; B = np.column_stack([[0, -1.0, 0], r, n]); add_box(mb, M["holz_tisch"], (.375, .235, .016), o + n * .010, r=.008, seg=1, rot=B); add_box(mb, M["schale_dunkel"], (.060, .022, .012), o + r * .130 + n * .010, r=.003, seg=1, rot=B)


def gruppe(M, kl, vs, wand, tisch=False, griff=True):
    """Sitze nebeneinander auf einem Träger an der Wand; wand = Abstand der Trägerschiene von der Wagenmitte."""
    mb = MeshBuilder(); b = .2580 if kl == 2 else .2700
    for v in vs:
        SI.lehne(mb, M, kl, v); SI.kissen(mb, M, kl, v)
        if tisch: klapptisch(mb, M, v)
    for a in [min(vs) - b] + [(p + q) / 2 for p, q in zip(vs, vs[1:])] + [min(max(vs) + b, wand - .034)]: SI.armlehne(mb, M, a)
    if griff: SI.griff(mb, M, min(vs))
    SI.traeger(mb, M, vs, wand); return seitenstoff(mb, M)


def tisch(M, wand, z=.720, b=.400, t=.315):
    """Fester Tisch am Fenster einer Sitzgruppe, darunter der große Abfallbehälter. u längs (Mitte 0), v quer, z über Boden."""
    mb = MeshBuilder(); h = b / 2; g = bau.smooth_poly([(-h, wand), (-h + .020, wand - t), (h - .020, wand - t), (h, wand)], .045, 4).union(box(-h, wand - .08, h, wand + .02)).buffer(0); SI._platte(mb, M, g, z, .022)
    k = bau.smooth_poly([(-.135, wand + .02), (-.135, wand - .205), (.135, wand - .205), (.135, wand + .02)], .040, 4).union(box(-.135, wand - .06, .135, wand + .02)).buffer(0); extrude_2d(mb, M["abfall"], k, .330, plane_map((0, 0, z - .420), (1, 0, 0), (0, 1, 0), (0, 0, 1))); extrude_2d(mb, M["innen_dunkel"], k.buffer(-.012), .050, plane_map((0, 0, z - .092), (1, 0, 0), (0, 1, 0), (0, 0, 1)), caps=False); extrude_2d(mb, M["abfall"], k, .014, plane_map((0, 0, z - .046), (1, 0, 0), (0, 1, 0), (0, 0, 1))); add_box(mb, M["schraube"], (.090, .006, .016), (0, wand - .207, z - .115)); return mb


def klappsitz(M): return seitenstoff(SI.klappsitz(M, .440), M)
