"""Führerstand der BR 193, gebaut für das Ende bei +x (Führer auf der Seite y < 0); das andere Ende entsteht durch halbe Drehung.

Pult, Sitze, Schränke und Durchgang nach dem Grundriss im Einsatzmerkblatt 193/X4E (11/2013), Aufteilung und Farben des Pults nach dem
Foto dort, Rückwand und Ablage unter der Scheibe nach Werkfotos durch Tür und Frontscheibe. Höhen im Raum sind angenommen: Boden
1,60 m über Schienenoberkante (Türschwelle), Pultplatte 0,77 m darüber, Decke 1,98 m. Der EBuLa-Bildschirm sitzt auf dem im Foto freien Platz."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechen193 as FL
import bau
import kasten193 as KA
import kopf193 as KO
import masse193 as MA
import pultbilder193 as PB
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, rrect_c, tube
from flaechen193 import BD, laibung, netz, glatt
from fuehrerstand612 import Feld
from kopfhc import schraube
from raumhc import bogenwand, ebene_x, ebene_y, ebene_z, quader, saeulenkoerper, senkrecht
from wagen import region

KEIN = np.array([])
ZF, ZP, ZD, T = 1.600, 2.370, 3.585, 0.120             # Fußboden, Pultplatte, Decke, Dicke der Verkleidung
ZT, ZK, ZH, ZS = ZP + 0.263, ZP + 0.291, 2.525, 2.470  # Tafeloberkante, Abdeckung vorn und hinten, Ablage unter der Scheibe
XR, XN = 6.300, 5.975                                  # Schrankfront, Tür zum Maschinenraum
XD, ZW = 8.050, 3.300                                  # Beginn der schrägen Decke, Oberkante der senkrechten Wand
YD = 1.100                                             # halbe Breite der ebenen Decke
NISCHE = (-0.320, 0.340, 3.350)
yw = lambda x: float(FL.wand_y(x)) - T
X_, Y_, Z_ = np.eye(3)
v3 = lambda *q: np.array(q, float)

# ------------------------------------------------------------------ Grundriss des Pults
L0, L1, R0, R1 = v3(7.625, 0.310), v3(8.100, -0.285), v3(8.100, -0.885), v3(7.8965, -1.245)          # Fußlinien der drei Tafeln
TL0, TLM, TRM = v3(7.7016, 0.3712), v3(8.195, -0.247), v3(8.195, -0.916); TR0 = v3(8.0093, -1.245)          # Oberkanten
KANTE = np.array([(7.505, 0.210), (7.527, 0.110), (7.562, 0.000), (7.612, -0.170), (7.662, -0.300), (7.700, -0.430), (7.722, -0.560), (7.729, -0.660), (7.722, -0.760), (7.700, -0.870), (7.662, -0.970), (7.622, -1.050), (7.604, -1.120), (7.600, -1.200), (7.600, -1.245)])
VORN = glatt(KANTE, 4)
BOGEN = glatt([(7.7016, 0.3712), (7.755, 0.418), (7.850, 0.445), (7.980, 0.453), (8.100, 0.442), (8.205, 0.408)], 4)          # Rückseite des Pults zum Beimann
HINTEN = (8.545, 0.0)


def _tafel(a, b, schraeg):
    """Rahmen einer Instrumententafel über der Fußlinie a-b (von links nach rechts gesehen), Neigung aus waagerechter Tiefe schraeg."""
    r = np.array([*(b - a), 0.0]); r /= np.linalg.norm(r); h = np.array([-r[1], r[0], 0.0]); u = h * schraeg + Z_ * (ZT - ZP); l = np.linalg.norm(u); u /= l; return Feld((np.array([*a, ZP]), r, u, np.cross(r, u))), l


F_P = Feld((v3(7.5, 0, ZP), -Y_, X_, Z_))              # Pultplatte: a = -y, b = x - 7,50
F_L, H_L = _tafel(L0, L1, 0.098)
F_M, H_M = _tafel(v3(8.100, -0.585), v3(8.100, -0.885), 0.095)
F_R, H_R = _tafel(R0, R1, 0.098)


def _ab(f, p, z): d = np.array([*p, z]) - f.o; return float(d @ f.r), float(d @ f.u)


G_L = Polygon([(0, 0), _ab(F_L, L1, ZP), _ab(F_L, TLM, ZT), _ab(F_L, TL0, ZT)])
G_M = Polygon([_ab(F_M, L1, ZP), _ab(F_M, R0, ZP), _ab(F_M, TRM, ZT), _ab(F_M, TLM, ZT)])
G_R = Polygon([(0, 0), _ab(F_R, R1, ZP), _ab(F_R, TR0, ZT), _ab(F_R, TRM, ZT)])


def _versatz(d):
    """Vorderkante des Pults um d nach innen (vom Führer weg) versetzt."""
    t = np.gradient(VORN, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); return VORN + np.stack([-t[:, 1], t[:, 0]], 1) * d


# ======================================================================= Hilfen
def _bild(mb, mat, B, f, name, g, h):
    """Fläche g eines Rahmens mit dem gleichnamigen Feld der Tafeltextur belegen."""
    for q in bau.as_polys(g): p, t = bau.triangulate_2d(q); V = np.array([f.p(a, b, h) for a, b in p]); N = np.tile(f.n, (len(V), 1)); mb.add(V, t.tolist(), mat, uvs=B.uv(name, p), normals=N, flip_to=N)


def _vieleck(mb, mat, P, von): P = np.array(P, float); mb.add(P, [tuple(range(len(P)))], mat, flip_to=np.tile(np.asarray(von, float), (len(P), 1)))


def _taster(f, mb, M, a, b, farbe, r=0.0100, ring="weiss"):
    """Runder Drucktaster mit hellem Ring."""
    f.dreh(mb, M[ring], a, b, [(r + 0.0048, 0.0), (r + 0.0044, 0.0030), (r + 0.0006, 0.0036), (r + 0.0004, 0.0010)], 20); f.dreh(mb, M[farbe], a, b, [(r, 0.0010), (r - 0.0004, 0.0060), (r - 0.0022, 0.0074), (0.0, 0.0078)], 18)


def _kipp(f, mb, M, a, b, w=0.0, lage=0.42, kugel=None):
    """Kipphebelschalter in weißem Ring; w dreht in der Fläche, lage neigt den Hebel."""
    f.dreh(mb, M["weiss"], a, b, [(0.0158, 0.0), (0.0154, 0.0026), (0.0122, 0.0030), (0.0120, 0.0008)], 22); f.dreh(mb, M["pult_schwarz"], a, b, [(0.0121, 0.0010), (0.0085, 0.0016), (0.0070, 0.0062), (0.0, 0.0066)], 16); q = f.R @ rot_z(w); e = q @ np.array([0, math.sin(lage), math.cos(lage)]); p = f.p(a, b, 0.004)
    add_lathe(mb, M["pult_schwarz"], [(0.0040, 0.0), (0.0048, 0.012), (0.0066, 0.030), (0.0060, 0.0355), (0.0, 0.0365)], 12, mat4(frame_from_axis(e), p))
    if kugel: add_lathe(mb, M[kugel], [(0.0110 * math.sin(t), -0.0110 * math.cos(t)) for t in np.linspace(0, math.pi, 9)][::-1], 14, mat4(f.R, p + e * 0.040))


def _konsole(f, mb, M, a, b, br=0.072, l=0.155):
    """Schwarze Hebelkonsole mit Schlitz."""
    extrude_2d(mb, M["konsole_schwarz"], rrect_c(a, b, br, l, 0.014, 5), 0.010, plane_map(f.o, f.r, f.u, f.n)); f.kasten(mb, M["konsole_schwarz"], a, b, br * 0.62, l * 0.90, 0.010, 0.0145, r=0.002); f.kasten(mb, M["fuge"], a, b, 0.0095, l * 0.74, 0.0140, 0.0150)


def _geraet(f, mb, M, B, im, bi, name, a, b):
    """Bildschirm mit grauem Tastenrahmen."""
    w, h = PB.GERAET; f.kasten(mb, M["bildrahmen"], a, b, w, h, 0.0, 0.0105, r=0.004); o = f.p(a, b, 0.0); g = Feld((o, f.r, f.u, f.n)); _bild(mb, im, B, g, "geraet", rrect_c(0, 0, w - 0.004, h - 0.004, 0.005, 3), 0.0109); f.bild(mb, bi[name], a, b, *PB.SCHIRM, 0.0114)
    for s in (1, -1): f.kasten(mb, M["fuge"], a + s * (PB.SCHIRM[0] / 2 + 0.0015), b, 0.003, PB.SCHIRM[1] + 0.006, 0.0105, 0.0128); f.kasten(mb, M["fuge"], a, b + s * (PB.SCHIRM[1] / 2 + 0.0015), PB.SCHIRM[0] + 0.006, 0.003, 0.0105, 0.0128)


def _wendel(mb, mat, P, r=0.0068, d=0.0022, dichte=80):
    """Wendelschnur entlang der Punktfolge P."""
    P = np.array(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = int(s[-1] * dichte * 6); t = np.linspace(0, s[-1], n); C = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1); V = np.gradient(C, axis=0); V /= np.linalg.norm(V, axis=1, keepdims=True); u = np.cross(V, [0.3, 0.9, 0.1]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(V, u); w = t * dichte * 2 * math.pi; tube(mb, mat, C + u * (r * np.cos(w))[:, None] + v * (r * np.sin(w))[:, None], d, 4, caps=False)


# ======================================================================= Pult
def pult(mb, bi, M, B, im):
    BL, K, S = M["pult_blau"], M["pult_schwarz"], M["schraube"]
    # blaue Platte und gerundete Vorderkante
    innen = _versatz(0.012); platte = Polygon(np.vstack([innen, [(7.62, -1.245), R1, R0, L1, L0]])).buffer(0); ebene_z(mb, BL, platte, ZP, 1); t = np.gradient(VORN, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); m = np.stack([t[:, 1], -t[:, 0]], 1); pr = [(0.0125, 0.0), (0.006, -0.0010), (0.0015, -0.0050), (0.0, -0.0120), (0.0, -0.0400), (0.004, -0.0800), (0.010, -0.0960), (0.020, -0.1030), (0.034, -0.1050), (0.130, -0.1050)]; P = np.array([[(*(p - n * a), ZP + h) for a, h in pr] for p, n in zip(VORN, m)]); netz(mb, P, BL, np.concatenate([m, 0 * m[:, :1]], 1)[:, None] * 1.0 + np.array([[0, 0, z] for z in (1, .8, .5, .1, 0, -.1, -.6, -2, -5, -9.0)])[None])
    # linke Wange: vom Pult schräg nach oben zur Abdeckung
    a, b = np.array([*L0, ZP]), np.array([*TL0, ZT]); c, d = np.array([*VORN[0], ZP]), np.array([7.702, 0.402, ZT + 0.004]); s = np.linspace(0, 1, 9)[:, None]; I = a + (b - a) * s; O = c + (d - c) * s; O[:, :2] += np.array([-0.55, 0.83]) * (0.028 * np.sin(math.pi * s)); O[:, 2] += 0.0; w = np.stack([I, (I + O) / 2 + [0, 0, 0.006], O], 1); netz(mb, w, BL, (-0.5, 0.2, 1.0)); un = O.copy(); un[:, 2] -= 0.105; netz(mb, np.stack([O, un], 1), BL, (-0.6, 0.8, 0)); ebene_z(mb, BL, Polygon([innen[0], L0, VORN[0]]), ZP - 0.0002, 1); fu = un.copy(); fu[:, 2] = ZP - 0.1052; netz(mb, np.stack([un, fu], 1)[1:], M["fst_schrank"], (-0.6, 0.8, 0)); _vieleck(mb, M["fst_schrank"], [*fu, (7.702, 0.300, fu[0, 2]), (*L0, fu[0, 2])], (0, 0, -1))
    # schwarze Felder der Platte, getrennt durch blaue Stege
    feld = Polygon(np.vstack([_versatz(0.046), [(7.646, -1.232), R1 + [-0.004, 0.013], R0 + [-0.012, 0.0], L1 + [-0.012, -0.004], L0 + [-0.004, -0.024]]])).buffer(0); steg = unary_union([box(7.4, y - 0.0105, 8.3, y + 0.0105) for y in (-0.180, -0.990)]); T_ = [q.buffer(-0.006).buffer(0.006) for q in bau.as_polys(feld.difference(steg))]
    for q in T_: r = np.asarray(q.exterior.coords); g = Polygon(np.stack([-r[:, 1], r[:, 0] - 7.5], 1)); _bild(mb, im, B, F_P, "platte", g, 0.0014)
    # drei Tafeln: blauer Rahmen, schwarze Platten
    for f, g, n in ((F_L, G_L, "links"), (F_M, G_M, "mitte"), (F_R, G_R, "rechts")): p, q = bau.triangulate_2d(g); V = np.array([f.p(*k) for k in p]); mb.add(V, q.tolist(), BL, flip_to=np.tile(f.n, (len(V), 1))); _bild(mb, im, B, f, n, g.buffer(-0.0125, join_style=2).buffer(-0.004).buffer(0.004), 0.0018)
    for f, L in ((F_L, ((0.028, 0.020), (0.110, 0.020), (0.110, 0.262), (0.028, 0.262), (0.420, 0.024), (0.735, 0.024), (0.420, 0.258), (0.755, 0.258), (0.590, 0.024), (0.590, 0.258))), (F_M, ((-0.285, 0.018), (0.285, 0.018), (0.0, 0.262), (0.0, 0.018))), (F_R, ((0.020, 0.020), (0.392, 0.020), (0.350, 0.262), (0.002, 0.262)))): [f.dreh(mb, S, a, b, [(0.0038, 0.0018), (0.0034, 0.0036), (0.0, 0.0040)], 8) for a, b in L]
    _links(mb, bi, M, B, im); _mitte(mb, bi, M, B, im); _rechts(mb, bi, M, B, im); _abdeckung(mb, M); _unterbau(mb, M, B, im)


def _links(mb, bi, M, B, im):
    """Linke Tafel: Handapparat, Zugfunkgerät, Störungstaster, Belegdrucker; darunter Notbremstaster und Schalter."""
    f, K = F_L, M["konsole_schwarz"]
    # Handapparat hochkant in der Schale
    a = 0.066; f.kasten(mb, K, a, 0.148, 0.062, 0.232, 0.0, 0.014, r=0.006); f.kasten(mb, K, a, 0.150, 0.036, 0.150, 0.026, 0.050, r=0.011); [f.kasten(mb, K, a, 0.150 + e * 0.088, 0.054, 0.056, 0.012, 0.050, r=0.013) for e in (1, -1)]; tube(mb, M["silber"], np.array([f.p(a + 0.034, 0.262, 0.004), f.p(a + 0.036, 0.262, 0.030), f.p(a + 0.036, 0.180, 0.034), f.p(a + 0.034, 0.120, 0.010)]), 0.0016, 5)
    f.dreh(mb, M["weiss"], 0.092, 0.016, [(0.0120, 0.0), (0.0115, 0.004), (0.0085, 0.005), (0.0080, 0.001)], 18); o = f.p(a, 0.034, 0.030); g = F_P; _wendel(mb, K, [o, o + [-0.006, 0.0, -0.022], g.p(-0.236, 0.112, 0.030), g.p(-0.206, 0.086, 0.011), g.p(-0.184, 0.062, 0.010), g.p(-0.170, 0.084, 0.010), g.p(-0.182, 0.132, 0.011), g.p(-0.205, 0.168, 0.016), f.p(0.092, 0.016, 0.006)], r=0.0060, dichte=66)
    # Zugfunkgerät
    f.kasten(mb, K, 0.262, 0.083, 0.258, 0.124, 0.0, 0.0050, r=0.003); _bild(mb, im, B, f, "links", rrect_c(0.262, 0.083, 0.254, 0.120, 0.004, 3), 0.0054); f.bild(mb, bi["funk"], 0.252, 0.092, 0.144, 0.076, 0.0060); f.dreh(mb, M["taster_rot"], 0.1465, 0.133, [(0.0075, 0.0052), (0.0068, 0.0090), (0.0, 0.0094)], 14)
    _taster(f, mb, M, 0.262, 0.206, "taster_rot", 0.0110); f.kasten(mb, M["fuge"], 0.372, 0.214, 0.034, 0.080, 0.0018, 0.0030)
    # Pultplatte links
    f = F_P; f.dreh(mb, M["notaus_gelb"], -0.110, 0.105, [(0.0455, 0.0014), (0.0450, 0.0052), (0.0430, 0.0062), (0.0, 0.0062)], 36); f.dreh(mb, M["taster_rot"], -0.110, 0.105, [(0.0200, 0.0060), (0.0195, 0.0200), (0.0215, 0.0230), (0.0215, 0.0300), (0.0185, 0.0330), (0.0185, 0.0370), (0.0250, 0.0410), (0.0260, 0.0480), (0.0235, 0.0540), (0.0150, 0.0575), (0.0, 0.0585)], 28)
    f.dreh(mb, M["innen_grau"], -0.108, 0.182, [(0.0150, 0.0), (0.0146, 0.0040), (0.0125, 0.0048), (0.0, 0.0050)], 20); w = -math.radians(38); _taster(f, mb, M, 0.015, 0.175, "taster_rot"); _kipp(f, mb, M, 0.050, 0.210, w); _kipp(f, mb, M, 0.085, 0.235, w, 0.30, "taster_orange"); [_kipp(f, mb, M, a, b, w, l) for a, b, l in ((0.055, 0.315, 0.42), (0.095, 0.345, -0.25), (0.130, 0.375, 0.42))]


def _mitte(mb, bi, M, B, im):
    """Mitte: EBuLa und Fahrbildschirm, zwei Leuchttaster; auf der Platte Richtungs-, Fahr- und Bremshebel und die Schalterreihe."""
    f, K, C = F_M, M["konsole_schwarz"], M["silber"]; _geraet(f, mb, M, B, im, bi, "ebula", -0.1535, 0.139); _geraet(f, mb, M, B, im, bi, "tacho", 0.1405, 0.139); _taster(f, mb, M, -0.318, 0.250, "taster_blau", 0.0095); _taster(f, mb, M, 0.318, 0.250, "taster_rot", 0.0095)
    f = F_P; [_konsole(f, mb, M, a, 0.350) for a in (0.290, 0.430, 0.915)]
    # Richtungshebel mit silberner Kugel, zum Führer geneigt
    p, q = f.p(0.290, 0.350, 0.012), f.p(0.290, 0.300, 0.058); cylinder(mb, K, p, q, 0.0060, 10); add_lathe(mb, C, [(0.0155 * math.sin(t), -0.0155 * math.cos(t)) for t in np.linspace(0, math.pi, 11)][::-1], 18, mat4(f.R, q)); f.kasten(mb, K, 0.290, 0.366, 0.030, 0.044, 0.012, 0.026, r=0.006)
    # Fahrhebel: schwarzer kegeliger Griff mit silberner Kappe
    p = f.p(0.430, 0.350, 0.012); e = f.R @ np.array([0, 0.05, 1.0]); e /= np.linalg.norm(e); T1 = mat4(frame_from_axis(e), p); add_lathe(mb, K, [(0.0065, 0.0), (0.0065, 0.052), (0.0085, 0.062), (0.0160, 0.098), (0.0205, 0.112), (0.0210, 0.120), (0.0195, 0.123)], 22, T1); add_lathe(mb, C, [(0.0196, 0.1225), (0.0185, 0.1270), (0.0120, 0.1300), (0.0, 0.1308)], 22, T1); f.kasten(mb, K, 0.430, 0.350, 0.026, 0.040, 0.012, 0.024, r=0.005)
    # Führerbremshebel: Stahlschaft, flacher schwarzer Griff
    p = f.p(0.915, 0.356, 0.012); e = f.R @ np.array([-0.06, 0.16, 1.0]); e /= np.linalg.norm(e); cylinder(mb, C, p, p + e * 0.085, 0.0058, 12); r = np.cross(f.u, e); r /= np.linalg.norm(r); R = np.column_stack([r, np.cross(e, r), e]); add_box(mb, K, (0.036, 0.018, 0.074), p + e * 0.118, r=0.007, rot=R, seg=2); f.kasten(mb, K, 0.915, 0.356, 0.024, 0.048, 0.012, 0.030, r=0.007)
    _taster(f, mb, M, 0.455, 0.535, "konsole_schwarz"); _taster(f, mb, M, 0.500, 0.535, "taster_rot"); _taster(f, mb, M, 0.545, 0.535, "taster_gelb"); [_kipp(f, mb, M, a, 0.535, 0.0, l) for a, l in ((0.630, 0.36), (0.675, 0.36), (0.730, -0.20), (0.780, 0.36))]
    # Wippe und kleiner Steuerhebel
    f.kasten(mb, K, 0.590, 0.467, 0.036, 0.052, 0.0, 0.008, r=0.003); add_box(mb, K, (0.026, 0.040, 0.018), f.p(0.590, 0.467, 0.013), rot=f.R @ rot_x(0.22), r=0.005, seg=2); f.dreh(mb, K, 0.820, 0.430, [(0.0220, 0.0), (0.0210, 0.006), (0.0130, 0.012), (0.0105, 0.020), (0.0, 0.022)], 18); add_box(mb, K, (0.013, 0.046, 0.012), f.p(0.826, 0.444, 0.028), rot=f.R @ rot_z(-0.5) @ rot_x(0.35), r=0.004, seg=1)


def _rechts(mb, bi, M, B, im):
    """Rechte Tafel mit Leittechnikbildschirm, Uhr und Schalter; auf der Platte fünf Leuchttaster und die Zusatzbremse."""
    f = F_R; K = M["konsole_schwarz"]; _geraet(f, mb, M, B, im, bi, "technik", 0.158, 0.139); _kipp(f, mb, M, 0.356, 0.112, 0.4); _taster(f, mb, M, 0.368, 0.060, "licht_weiss")
    f = F_P; [_taster(f, mb, M, a, b, "licht_weiss", 0.0105) for a, b in ((1.055, 0.285), (1.055, 0.335), (1.055, 0.380), (1.120, 0.325), (1.120, 0.370))]; f.dreh(mb, K, 1.110, 0.215, [(0.0270, 0.0), (0.0260, 0.0060), (0.0210, 0.0080), (0.0190, 0.0200), (0.0120, 0.0300), (0.0070, 0.0340), (0.0065, 0.0700), (0.0110, 0.0760), (0.0125, 0.0900), (0.0105, 0.0980)], 22); f.dreh(mb, M["silber"], 1.110, 0.215, [(0.0106, 0.0978), (0.0070, 0.1010), (0.0, 0.1018)], 16); _taster(f, mb, M, 1.170, 0.190, "konsole_schwarz", 0.0090)


def _schlitze(mb, M, o, ex, ey, n, felder, br, l, d=0.011):
    """Ausströmer der Heizung: Felder aus schmalen dunklen Schlitzen auf der Abdeckung."""
    ex, ey, n = (np.asarray(v, float) / np.linalg.norm(v) for v in (ex, ey, n)); R = np.column_stack([ex, ey, n])
    for k in range(felder):
        c = o + ey * ((k - (felder - 1) / 2) * br * 1.10); add_box(mb, M["pult_hell"], (l + 0.012, br + 0.002, 0.004), c + n * 0.001, rot=R, r=0.001, seg=1)
        for i in range(int(l / d)): add_box(mb, M["fuge"], (d * 0.52, br - 0.010, 0.0012), c + ex * ((i + 0.5) * d - l / 2) + n * 0.0032, rot=R)


def _abdeckung(mb, M):
    """Hellgraue Abdeckung hinter den Tafeln: Sichtkante, drei zur Scheibe fallende Flächen, Rückseite, Ablage unter der Scheibe."""
    H, W = M["pult_hell"], M["fst_wand"]; u = 0.010; nL, nR = np.array([0.7816, 0.6238]), np.array([0.8708, -0.4917]); E0 = TL0 - nL * u; E1 = np.array([8.195 - u, -0.247 + 0.004]); E2 = np.array([8.195 - u, -0.916 - 0.002]); E3 = np.array([TR0[0] - 0.012, -1.245]); g = np.array([E0, E1, E2, E3])
    # Sichtkante über den Tafeln mit gerundeter Oberkante
    for i in range(3): a, b = g[i], g[i + 1]; d = (b - a) / np.linalg.norm(b - a); n = np.array([d[1], -d[0]]); n = n if n[0] < 0 else -n; P = np.array([[(*(q + n * 0), ZT - 0.004), (*(q + n * 0), ZK - 0.008), (*(q - n * 0.0024), ZK - 0.0024), (*(q - n * 0.008), ZK)] for q in (a, b)]); netz(mb, P, H, (*n, 0.4)); _vieleck(mb, H, [(*a, ZT - 0.004), (*b, ZT - 0.004), (*(b - n * 0.02), ZT - 0.004), (*(a - n * 0.02), ZT - 0.004)], (0, 0, -1))
    g = np.array([E0 + nL * 0.008, E1 + [0.008, 0], E2 + [0.008, 0], E3 + [0.006, 0]])
    zl = lambda p: ZK - (ZK - ZH) / 0.428 * max(0.0, float((np.asarray(p) - g[0]) @ nL)); h3 = lambda p, z=None: (*p, zl(p) if z is None else z); B0, B1, B2, B3 = np.array(HINTEN), np.array([8.565, -0.170]), np.array([8.565, -0.955]), np.array([8.565, -1.095]); A = np.array([8.262, -1.118])
    rand = np.vstack([BOGEN, HINTEN]); q = Polygon(np.vstack([g[:2][::-1], rand[1:]])); p, tr = bau.triangulate_2d(q); V = np.array([h3(k) for k in p]); mb.add(V, tr.tolist(), H, flip_to=np.tile(Z_, (len(V), 1)))
    _vieleck(mb, H, [h3(g[1], ZK), h3(g[2], ZK), h3(B2, ZH), h3(B1, ZH)], Z_); _vieleck(mb, H, [h3(g[1], ZK), h3(B0), h3(B1, ZH)], Z_); _vieleck(mb, H, [h3(g[2], ZK), h3(B2, ZH), h3(B3, ZH)], Z_); _vieleck(mb, H, [h3(g[2], ZK), h3(B3, ZH), h3(A, ZH + 0.022)], Z_); _vieleck(mb, H, [h3(g[2], ZK), h3(A, ZH + 0.022), (8.10, -1.245, ZK - 0.030), h3(g[3], ZK)], Z_)
    saeulenkoerper(mb, H, Polygon([E0, (7.700, 0.404), BOGEN[2], BOGEN[2] - [0.0, 0.02], g[0] + [0.03, -0.03]]), ZT - 0.020, ZK - 0.0012)
    # Rückseite zum Beimann und zur Scheibe
    P = np.array([[(*k, zl(k)), (*k, ZF)] for k in np.vstack([rand[:-1], rand[-2] + (rand[-1] - rand[-2]) * np.linspace(0, 1, 5)[1:, None]])]); netz(mb, P[:len(BOGEN)], M["fst_schrank"], (0, 1, 0)); netz(mb, P[len(BOGEN) - 1:], M["fst_schrank"], (0.7, 0.7, 0)); senkrecht(mb, H, [HINTEN, B1, B2, B3], ZS - 0.02, ZH, (9.5, -0.5))
    # Ausströmer nach dem Grundriss: vier links, vier in der Mitte, zwei rechts
    c = np.array([8.172, 0.145]); d1, d2 = np.array([0.8290, 0.5592, 0]), np.array([0.5592, -0.8290, 0]); nl = np.array([(ZK - ZH) / 0.428 * nL[0], (ZK - ZH) / 0.428 * nL[1], 1.0]); d1 = np.array([*nL, -(ZK - ZH) / 0.428]); d2 = np.array([nL[1], -nL[0], 0]); _schlitze(mb, M, np.array([*c, zl(c)]), d1, d2, nl, 4, 0.064, 0.118); s = (ZK - ZH) / (8.565 - 8.193); xm = 8.388; _schlitze(mb, M, np.array([xm, -0.566, ZK - s * (xm - 8.193)]), (1, 0, -s), (0, -1, 0), (s, 0, 1), 4, 0.068, 0.134)
    k = np.array([8.345, -1.040]); zk = ZK - (ZK - ZH) * 0.52; e1 = np.array([*(B3 - g[2]), ZH - ZK]); e2 = np.array([*(A - g[2]), ZH + 0.022 - ZK]); n = np.cross(e2, e1); n = n if n[2] > 0 else -n; n /= np.linalg.norm(n); zk = ZK - ((k - g[2]) @ n[:2]) / n[2]; dx = np.array([0.80, 0.60, 0]); dx -= n * (dx @ n); _schlitze(mb, M, np.array([*k, zk]), dx, np.cross(n, dx), n, 2, 0.058, 0.088)
    # Ablage unter der Scheibe mit Defrosterleiste
    y = np.linspace(-1.03, 1.03, 25); s = BD.s_aus_z(np.full(25, ZS), y); V = BD.place(s, y, -0.060)[:, :2]; G = Polygon(np.vstack([V, [(8.90, 1.085), (8.40, 1.105), (8.40, -1.105), (8.90, -1.085)]])).buffer(0); ebene_z(mb, W, G, ZS, 1); quader(mb, H, (8.572, 8.640), (-1.080, 1.080), (ZS - 0.004, ZS + 0.022), r=0.004)
    for s_ in (1, -1): quader(mb, M["fuge"], (8.590, 8.622), (s_ * 0.040, s_ * 1.040), (ZS + 0.0205, ZS + 0.0226))
    for y0 in (-0.95, -0.55, -0.15, 0.15, 0.55, 0.95): schraube(mb, M["schraube"], v3(8.690, y0, ZS), Z_, 0.0050, 0.0025)


def _unterbau(mb, M, B, im):
    """Schränke unter dem Pult, Knieraum mit Fußstütze und Sifa-Pedal, Boden des Pults."""
    G, D, K = M["fst_schrank"], M["pult_hell"], M["konsole_schwarz"]; zu = ZP - 0.105; Li = Polygon([(7.590, 0.235), (7.640, 0.040), (7.715, -0.215), (8.360, -0.215), (8.360, 0.180), (8.190, 0.392), (7.980, 0.437), (7.850, 0.428), (7.700, 0.355)]); Re = Polygon([(7.705, -0.978), (7.670, -1.080), (7.665, -yw(7.665) - 0.002), (8.360, -yw(8.36) - 0.002), (8.360, -0.978)])
    unten = Polygon(np.vstack([_versatz(0.100), [(8.36, -1.245), (8.36, 0.20), (7.70, 0.36)]])).buffer(0); ebene_z(mb, M["lack_innen"], unten, zu, -1)
    for g in (Li, Re): saeulenkoerper(mb, G, g, ZF + 0.075, zu); saeulenkoerper(mb, M["sockel_dunkel"], g.buffer(-0.018, join_style=2), ZF, ZF + 0.076, caps=False)
    # Türen mit Fugen an der Vorderseite des linken Schranks
    a, b = np.array([7.640, 0.040]), np.array([7.715, -0.215]); e = b - a; l = np.linalg.norm(e); e = np.array([*(e / l), 0]); n = np.array([e[1], -e[0], 0]); n = n if n[0] < 0 else -n; F = Feld((np.array([*a, ZF]), e, Z_, n)); r = rrect(0.012, 0.100, l - 0.012, 0.640, 0.006, 2); fl = lambda f, g, m, h: extrude_2d(mb, M[m], g, h, plane_map(f.o, f.r, f.u, f.n)); fl(F, r.difference(r.buffer(-0.0025)), "fuge", 0.0008); F.kasten(mb, K, l - 0.040, 0.560, 0.022, 0.050, 0.0, 0.003, r=0.001)
    # Knieraum: Rückwand, Fußstütze aus Riffelblech, Pedal
    ebene_x(mb, D, box(-0.985, ZF, -0.205, zu), 8.340, -1); R = rot_y(math.radians(24)); add_box(mb, M["sockel_dunkel"], (0.420, 0.720, 0.030), (8.080, -0.596, ZF + 0.128), rot=R, r=0.005, seg=1); add_box(mb, M["riffelblech"], (0.400, 0.700, 0.005), (8.0735, -0.596, ZF + 0.1445), rot=R); quader(mb, M["sockel_dunkel"], (7.930, 8.300), (-0.930, -0.262), (ZF, ZF + 0.075)); R2 = rot_y(math.radians(15)); add_box(mb, K, (0.230, 0.110, 0.016), (8.040, -0.610, ZF + 0.176), rot=R2, r=0.005)
    # Heizlüfter im Knieraum
    quader(mb, K, (8.325, 8.341), (-0.820, -0.380), (ZF + 0.330, ZF + 0.470), r=0.004); [quader(mb, M["fuge"], (8.3235, 8.3255), (-0.806, -0.394), (ZF + 0.345 + i * 0.0165, ZF + 0.353 + i * 0.0165)) for i in range(7)]


# ======================================================================= Raum
def raum(mb, li, M, B, im):
    W, C, F, K = M["fst_wand"], M["fst_schrank"], M["fuge"], M["konsole_schwarz"]; gr = unary_union(KO.GLAS)
    # Fußboden mit Türschwellen
    P = [(XR - 0.35, yw(XR)), (8.10, yw(8.10)), (8.42, yw(8.42))]; ebene_z(mb, M["fst_boden"], Polygon(P + [(a, -b) for a, b in P[::-1]]), ZF, 1, 0.5)
    for s in (1, -1):
        S = KA.S_[s]; loch = KA.tuer(0.0); g = box(XR - 0.30, ZF - 0.002, 8.120, ZW).difference(loch); region(mb, S, g, W, KEIN, KEIN, off=-T, innen=True); laibung(mb, S, loch, T - 0.050, M["fst_rahmen"], step=0.10, off0=-0.050); laibung(mb, S, loch.buffer(-0.0012), 0.030, M["gummi"], step=0.10, off0=-0.026); q = loch.buffer(0.034).difference(loch).intersection(box(6, ZF, 8, 4)); region(mb, S, q, M["fst_rahmen"], KEIN, KEIN, off=-T - 0.0045, innen=True); laibung(mb, S, loch.buffer(0.034).intersection(box(6, ZF - 0.001, 8, 4)), -0.0050, M["fst_rahmen"], step=0.10, off0=-T - 0.0045)
        quader(mb, M["riffelblech"], (6.400, 7.040), sorted((s * (yw(6.7) - 0.002), s * (yw(6.7) + 0.066))), (ZF - 0.012, ZF + 0.0025))
        # Schräge zwischen Wand und Decke, A-Säule bis zur Scheibe
        x = [XR - 0.30, 8.100, 8.262]; A = np.array([(x[0], yw(x[0]), ZW), (x[1], yw(x[1]), ZW), (x[2], 1.115, _zd(x[2]))]); O = np.array([(x[0], YD, ZD), (x[1], 1.103, _zd(x[1])), (x[2], 1.115, _zd(x[2]))]); k = np.array([1, s, 1.0]); _vieleck(mb, W, np.array([A[0], (XD, yw(XD), ZW), (XD, YD, ZD), O[0]]) * k, (0, -s, -1)); _vieleck(mb, W, np.array([(XD, yw(XD), ZW), A[1], O[1], (XD, YD, ZD)]) * k, (0, -s, -1)); _vieleck(mb, W, np.array([A[1], A[2], O[1]]) * k, (-0.3, -s, -1))
        zu = 2.330; _vieleck(mb, W, np.array([(8.100, yw(8.100), zu), (8.262, 1.115, zu), (8.262, 1.115, _zd(8.262)), (8.100, yw(8.100), ZW)]) * k, (-1, -s, 0)); n = 13; so, su = float(BD.s_aus_z(np.array([ZE]), np.array([0.0]))[0]), float(BD.s_aus_z(np.array([ZS]), np.array([YE]))[0]); c = BD.place(np.linspace(su, so, n), np.full(n, YE), -0.060); c = np.vstack([[c[0, 0], c[0, 1], zu], c]); q = (c[:, 2] - zu) / (c[-1, 2] - zu); a = np.stack([np.full(n + 1, 8.262), np.full(n + 1, 1.115), zu + (_zd(8.262) - zu) * q], 1); m = a + (c - a) * 0.5 + [0, 0.018, 0]; netz(mb, np.stack([a, a * 0.6 + m * 0.4 + [0, .003, 0], m, m * 0.4 + c * 0.6 + [0, .003, 0], c], 1) * k, W, (0, -s, 0)); schr = [(8.40, 2.62), (8.40, 3.20)]
        for xs, zs in schr: schraube(mb, M["schraube"], v3(xs, s * 1.1085, zs), v3(0, -s, 0), 0.0055, 0.003)
    # Decke: eben, vorn schräg zur Scheibe; Kasten unter dem dritten Spitzenlicht
    ebene_z(mb, W, box(XR - 0.30, -YD, XD, YD), ZD, -1); y = np.linspace(-1, 1, 21); s1 = float(BD.s_aus_z(np.array([ZE]), np.array([0.0]))[0]); e = BD.place(np.full(21, s1), y * YE, -0.060); r0 = np.stack([np.full(21, XD), y * YD, np.full(21, ZD)], 1); r1 = np.stack([np.full(21, 8.262), y * 1.115, np.full(21, _zd(8.262))], 1); netz(mb, np.stack([r0, r1]), W, (0, 0, -1)); o = y[:, None] * [0, 1.0, 0]; mi = (r1 + e) * 0.5 + 0.018 * o; netz(mb, np.stack([r1, r1 * 0.6 + mi * 0.4 + 0.003 * o, mi, mi * 0.4 + e * 0.6 + 0.003 * o, e]), W, (0, 0, -1)); extrude_2d(mb, W, Polygon([(8.222, 3.548), (8.236, 3.402), (8.545, 3.402), (8.545, 3.452), (8.300, 3.530)]).buffer(-0.010).buffer(0.010, quad_segs=3), 0.600, plane_map((0, 0.300, 0), X_, Z_, -Y_))
    # Rahmen um die Scheiben von innen
    zb = BD.s_aus_z(np.full(25, ZS), np.linspace(-YE, YE, 25)); fr = Polygon(np.vstack([np.stack([zb, np.linspace(-YE, YE, 25)], 1), [(s1, YE), (s1, -YE)]])).buffer(0); region(mb, BD, fr.difference(gr), M["fst_rahmen"], KO.GS, KO.GY, off=-0.060, innen=True); laibung(mb, BD, gr, 0.040, K, step=0.10, off0=-0.022)
    _decke(mb, li, M); _rueckwand(mb, li, M, B, im); _beimann(mb, M); _kleinteile(mb, M, B, im)


ZE, YE = 3.430, 1.030                                  # Oberkante und seitlicher Rand der inneren Scheibeneinfassung


def _zd(x):
    """Höhe der Decke über x (vorn zur Scheibe geneigt)."""
    return float(np.interp(x, [XD, 8.545], [ZD, ZE]))


def _decke(mb, li, M):
    """Leuchten, Luftauslässe, Lautsprecher, Rauchmelder, Sonnenrollos."""
    K, A = M["konsole_schwarz"], M["fst_rahmen"]
    for s in (1, -1):
        quader(mb, A, (6.960, 7.640), (s * 0.545, s * 0.715), (ZD - 0.012, ZD + 0.002), r=0.004); ebene_z(li, M["licht_fst"], rrect(6.980, min(s * 0.560, s * 0.700), 7.620, max(s * 0.560, s * 0.700), 0.010, 3), ZD - 0.0126, -1); T_ = lambda x, y, z=ZD: mat4(np.column_stack([X_, -Y_, -Z_]), (x, y, z))
        for x in (7.860, 6.700): add_lathe(mb, K, [(0.052, 0), (0.051, 0.006), (0.043, 0.009), (0.036, 0.004), (0.022, 0.006), (0.010, 0.011), (0, 0.011)], 22, T_(x, s * 0.640))          # drehbare Luftdüsen
        # Sonnenrollo: Rolle über der Scheibe, Bahn ein Stück heruntergezogen
        y = np.linspace(s * 0.055, s * 0.985, 7); sr = BD.s_aus_z(np.full(7, 3.392), y); o = BD.place(sr, y, -0.098); tube(mb, M["rollo_sand"], o, 0.0200, 12); z2 = np.array([3.385, 3.330, 3.275]); G = np.array([BD.place(BD.s_aus_z(np.full(7, z), y), y, -0.079) for z in z2]); netz(mb, G, M["rollo_sand"], (1, 0, 0.3)); netz(mb, G - [0.0012, 0, 0], M["rollo_sand"], (-1, 0, -0.3)); tube(mb, M["alu"], G[-1], 0.0055, 7); [add_box(mb, K, (0.040, 0.012, 0.050), q, r=0.004, seg=1) for q in (o[0], o[-1])]
    add_lathe(mb, M["fst_rahmen"], [(0.048, 0), (0.047, 0.020), (0.036, 0.030), (0, 0.032)], 22, mat4(np.column_stack([X_, -Y_, -Z_]), (6.72, 0.0, ZD)))          # Rauchmelder
    add_lathe(mb, M["fst_rahmen"], [(0.092, 0), (0.090, 0.006), (0.078, 0.008)], 28, mat4(np.column_stack([X_, -Y_, -Z_]), (7.30, 0.0, ZD))); add_lathe(mb, K, [(0.079, 0.0070), (0, 0.0070)], 28, mat4(np.column_stack([X_, -Y_, -Z_]), (7.30, 0.0, ZD)), smooth=False); [quader(mb, A, (7.30 - w, 7.30 + w), (k * 0.014 - 0.0022, k * 0.014 + 0.0022), (ZD - 0.0086, ZD - 0.006)) for k in range(-5, 6) for w in (math.sqrt(0.078 ** 2 - (k * 0.014) ** 2),)]          # Lautsprecher


def _tuerblatt(mb, M, y0, y1, z0, z1, x=XR, riegel=1, mat=None):
    """Schranktür in der Rückwand: umlaufende Fuge, versenkter Klappriegel (riegel = Seite, 0 = keiner)."""
    r = rrect(y0, z0, y1, z1, 0.006, 2); ebene_x(mb, M["fuge"], r.difference(r.buffer(-0.0028)), x + 0.0008, 1)
    if mat: ebene_x(mb, M[mat], r.buffer(-0.0028), x + 0.0010, 1)
    if riegel: yr = (y1 - 0.062) if riegel > 0 else (y0 + 0.062); zr = (z0 + z1) / 2; quader(mb, M["silber"], (x, x + 0.005), (yr - 0.026, yr + 0.026), (zr - 0.040, zr + 0.040), r=0.003); quader(mb, M["fuge"], (x + 0.004, x + 0.0056), (yr - 0.019, yr + 0.019), (zr - 0.030, zr + 0.004)); quader(mb, M["silber"], (x + 0.004, x + 0.0085), (yr - 0.018, yr + 0.018), (zr - 0.030, zr - 0.012), r=0.002)


def _rueckwand(mb, li, M, B, im):
    """Rückwand: Schrank mit Schalttafel hinter dem Führer, Durchgang zum Maschinenraum, Schränke hinter dem Beimann."""
    C, K, S = M["fst_schrank"], M["konsole_schwarz"], M["schraube"]; x = XR; b = yw(x); y0, y1, zn = NISCHE; w = Polygon([(-b, ZF), (b, ZF), (b, ZW), (YD, ZD), (-YD, ZD), (-b, ZW)]); loe = rrect(0.985, 1.700, 1.225, 2.420, 0.010, 3); ebene_x(mb, C, w.difference(unary_union([box(y0, ZF - 1, y1, zn), loe])), x, 1)
    # Nische mit Tür zum Maschinenraum
    ebene_y(mb, C, box(XN, ZF, x, zn), y0, 1); ebene_y(mb, C, box(XN, ZF, x, zn), y1, -1); ebene_z(mb, C, box(XN, y0, x, y1), zn, -1); ebene_x(mb, C, box(y0, ZF, y1, zn), XN, 1); t = rrect(-0.225, ZF + 0.030, 0.245, 3.290, 0.030, 4); ebene_x(mb, M["gummi"], t.buffer(0.014).difference(t), XN + 0.002, 1); extrude_2d(mb, M["fst_tuer"], t.buffer(-0.002), 0.022, plane_map((XN, 0, 0), Y_, Z_, X_)); xt = XN + 0.022
    tube(mb, M["silber"], fillet_path(np.array([(xt, 0.190, 2.150), (xt + 0.060, 0.190, 2.150), (xt + 0.060, 0.190, 2.750), (xt, 0.190, 2.750)]), 0.030, 4), 0.0110, 10); quader(mb, M["silber"], (xt, xt + 0.006), (0.120, 0.160), (2.360, 2.560), r=0.002); cylinder(mb, M["silber"], (xt, 0.140, 2.500), (xt + 0.050, 0.140, 2.500), 0.009, 12); tube(mb, M["silber"], np.array([(xt + 0.046, 0.140, 2.500), (xt + 0.046, 0.020, 2.500)]), 0.0088, 9); g = Feld((v3(xt + 0.0006, -0.020, 2.880), Y_, Z_, X_)); _bild(mb, im, B, g, "maschinenraum", box(-0.12, -0.04, 0.12, 0.04), 0.0)
    for z in (1.86, 2.44, 3.04): cylinder(mb, M["silber"], (xt + 0.004, -0.232, z - 0.045), (xt + 0.004, -0.232, z + 0.045), 0.0085, 10)
    # Schrank hinter dem Führer: Schalttafel oben (Werkfoto), Tür mit Klappriegel, Lüftungsstreifen, untere Tür mit Aushang
    F = Feld((v3(x + 0.0010, -1.105, 3.055), Y_, Z_, X_)); quader(mb, M["konsole_schwarz"], (x, x + 0.006), (-1.320, -0.890), (2.820, 3.290), r=0.003); F = Feld((v3(x + 0.0062, -1.105, 3.055), Y_, Z_, X_)); _bild(mb, im, B, F, "schrank", box(-0.21, -0.23, 0.21, 0.23), 0.0004); F.dreh(mb, K, -0.140, 0.055, [(0.0190, 0.0), (0.0180, 0.004), (0.0125, 0.005), (0.0115, 0.018), (0, 0.0185)], 18); F.kasten(mb, M["weiss"], -0.140, 0.061, 0.003, 0.012, 0.0180, 0.0192)
    for a, bb, f in ((-0.048, 0.055, "taster_rot"), (0.044, 0.055, "taster_gruen"), (0.136, 0.055, "licht_weiss"), (0.136, 0.152, "licht_weiss")): _taster(F, mb, M, a, bb, f, 0.0115)
    _tuerblatt(mb, M, -1.325, -0.885, 2.330, 2.805); _tuerblatt(mb, M, -1.325, -0.885, 1.690, 2.318); F = Feld((v3(x + 0.0012, -1.250, 1.790), Y_, Z_, X_)); _bild(mb, im, B, F, "aushang", box(0, 0, 0.21, 0.297), 0.0004); _tuerblatt(mb, M, -0.870, -0.775, 1.690, 3.290, riegel=0)
    for i in range(38): quader(mb, M["fuge"], (x, x + 0.0016), (-0.858, -0.842 + 0.030), (1.800 + i * 0.030, 1.812 + i * 0.030)); quader(mb, M["fuge"], (x, x + 0.0016), (-0.816 + 0.012, -0.788), (1.800 + i * 0.030, 1.812 + i * 0.030))
    add_lathe(mb, M["silber"], [(0.013, 0), (0.012, 0.005), (0, 0.006)], 14, mat4(frame_from_axis(X_), (x, -0.8225, 3.120)))
    # mittleres Schrankfeld: zwei Türen, Klappfach
    _tuerblatt(mb, M, -0.760, -0.335, 2.560, 3.290, riegel=1); _tuerblatt(mb, M, -0.760, -0.335, 1.690, 2.545, riegel=1); quader(mb, M["fst_tuer"], (x, x + 0.030), (-0.735, -0.485), (2.180, 2.400), r=0.008); quader(mb, K, (x + 0.029, x + 0.034), (-0.650, -0.570), (2.350, 2.380), r=0.002)
    # Schränke hinter dem Beimann, Feuerlöscher in einer offenen Nische
    _tuerblatt(mb, M, 0.355, 0.640, 2.560, 3.290, riegel=-1); _tuerblatt(mb, M, 0.355, 0.640, 1.690, 2.545, riegel=-1); _tuerblatt(mb, M, 0.655, 0.945, 2.560, 3.290, riegel=-1); _tuerblatt(mb, M, 0.655, 0.945, 1.690, 2.545, riegel=-1); _tuerblatt(mb, M, 0.960, 1.325, 2.560, 3.290, riegel=-1)
    r = np.asarray(loe.exterior.coords)[:-1]; n = len(r); m = np.array([1.105, 2.06]); a = np.column_stack([np.full(n, x), r]); c = np.column_stack([np.full(n, x - 0.200), r]); N = np.column_stack([np.zeros(n), m - r]); mb.add(np.vstack([a, c]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], C, flip_to=np.vstack([N, N])); ebene_x(mb, C, loe, x - 0.200, 1); extrude_2d(mb, M["fst_rahmen"], loe.buffer(0.012).difference(loe), 0.006, plane_map((x, 0, 0), Y_, Z_, X_)); _loescher(mb, M, x - 0.095, 1.105, 1.712); F = Feld((v3(x + 0.0010, 1.105, 2.492), Y_, Z_, X_)); _bild(mb, im, B, F, "loescher", box(-0.05, -0.05, 0.05, 0.05), 0.0004)
    for y in (0.72, 0.80, 0.88): add_lathe(mb, M["silber"], [(0.016, 0), (0.015, 0.004), (0.006, 0.006), (0.006, 0.028), (0.011, 0.032), (0.010, 0.040), (0, 0.042)], 14, mat4(frame_from_axis(X_), (x, y, 3.390)))          # Kleiderhaken
    quader(mb, M["sockel_dunkel"], (x - 0.02, x + 0.0040), (-b, y0), (ZF, ZF + 0.075)); quader(mb, M["sockel_dunkel"], (x - 0.02, x + 0.0040), (y1, b), (ZF, ZF + 0.075))


def _loescher(mb, M, x, y, z):
    """Feuerlöscher (6 kg) stehend."""
    T_ = mat4(None, (x, y, z)); add_lathe(mb, M["taster_rot"], [(0.0, 0.0), (0.070, 0.0), (0.077, 0.010), (0.077, 0.400), (0.068, 0.438), (0.040, 0.462), (0.022, 0.468)], 26, T_); add_lathe(mb, M["weiss"], [(0.0776, 0.180), (0.0776, 0.320)], 26, T_, a0=-1.1, a1=1.1); add_lathe(mb, M["silber"], [(0.022, 0.466), (0.022, 0.500), (0.0, 0.502)], 14, T_); K = M["konsole_schwarz"]; add_box(mb, K, (0.120, 0.020, 0.016), (x + 0.020, y, z + 0.520), r=0.004, rot=rot_y(-0.20), seg=1); add_box(mb, K, (0.110, 0.020, 0.012), (x + 0.018, y, z + 0.548), r=0.004, rot=rot_y(-0.34), seg=1); tube(mb, K, glatt3([(x, y - 0.020, z + 0.488), (x + 0.010, y - 0.070, z + 0.470), (x + 0.014, y - 0.094, z + 0.380), (x + 0.012, y - 0.094, z + 0.200), (x + 0.010, y - 0.090, z + 0.120)]), 0.0085, 8)


def glatt3(P, n=5):
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.linspace(0, 1, n + 1)[:-1]: o.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(o + [P[-1]])


def _beimann(mb, M):
    """Schrank vor dem Beimannsitz mit Klappdeckel, dahinter Abdeckung bis zur Ablage."""
    C, H, K = M["fst_schrank"], M["pult_hell"], M["konsole_schwarz"]; x0, x1, y0, y1, z = 7.712, 8.120, 0.500, yw(7.9) + 0.004, 2.360
    ebene_x(mb, C, box(0.360, ZF, y1 + 0.01, z), x0, -1); b_ = BOGEN[BOGEN[:, 0] < x1 + 0.03]; saeulenkoerper(mb, H, Polygon(np.vstack([[(x0 - 0.012, 0.372)], b_ - [0, 0.004], [(b_[-1, 0], 0.4585), (x0 - 0.012, 0.4585)]])).buffer(0), z - 0.004, z + 0.026); quader(mb, H, (x0 - 0.012, x1), (0.452, y1), (z - 0.004, z + 0.026), r=0.006); r = rrect(x0 + 0.020, y0 + 0.020, 8.030, y1 - 0.030, 0.010, 3); ebene_z(mb, M["fuge"], r.difference(r.buffer(-0.0025)), z + 0.0268, 1); quader(mb, M["silber"], (7.950, 7.990), (0.815, 0.905), (z + 0.024, z + 0.0285), r=0.002); quader(mb, M["fuge"], (7.956, 7.984), (0.823, 0.897), (z + 0.0275, z + 0.0291)); quader(mb, H, (8.060, x1 + 0.004), (0.430, y1), (z + 0.020, z + 0.105), r=0.006); quader(mb, K, (8.085, 8.110), (1.120, 1.165), (z + 0.104, z + 0.122), r=0.003)
    for a, b in ((ZF + 0.090, ZF + 0.400), (ZF + 0.412, z - 0.020)): q = rrect(y0 + 0.010, a, y1 - 0.030, b, 0.006, 2); ebene_x(mb, M["fuge"], q.difference(q.buffer(-0.0028)), x0 - 0.0008, -1); quader(mb, M["silber"], (x0 - 0.006, x0), (0.835, 0.885), (b - 0.090, b - 0.050), r=0.002); quader(mb, M["fuge"], (x0 - 0.0068, x0 - 0.004), (0.842, 0.878), (b - 0.084, b - 0.064))
    quader(mb, M["sockel_dunkel"], (x0 - 0.0040, x0 + 0.02), (0.440, y1), (ZF, ZF + 0.075))
    # Fläche zwischen Schrank und Ablage, begrenzt durch die Pultrückseite
    zl = ZS + 0.004; g = Polygon([(x1, y1 + 0.02), (8.262, 1.118), (8.575, 1.100), (8.575, 0.0), (8.540, 0.0), (8.205, 0.408), (x1, 0.440)]); p, t = bau.triangulate_2d(g); V = np.column_stack([p, z + 0.100 + (zl - z - 0.100) * np.clip((p[:, 0] - x1) / 0.445, 0, 1)]); mb.add(V, t.tolist(), H, flip_to=np.tile(Z_, (len(V), 1)))


def _kleinteile(mb, M, B, im):
    """Haltestangen, Ablage mit Becherhalter neben dem Führer, Nothammer, Schilder, Steckdose."""
    A, K = M["silber"], M["konsole_schwarz"]
    for s in (1, -1):          # senkrechte Haltestange vor der Tür
        y = s * 1.215; cylinder(mb, A, (7.135, y, ZF), (7.135, y, 3.405), 0.0170, 16)
        for z, e in ((ZF, 1), (3.408, -1)): add_lathe(mb, A, [(0.018, 0.022), (0.022, 0.010), (0.050, 0.006), (0.052, 0.0)], 22, mat4(np.column_stack([X_, Y_ * e, Z_ * e]), (7.135, y, z)))
    y0 = -yw(7.32); quader(mb, M["pult_hell"], (7.175, 7.475), (y0 - 0.002, y0 + 0.095), (2.170, 2.235), r=0.008); add_lathe(mb, K, [(0.046, 0.0), (0.046, 0.006), (0.040, 0.007), (0.039, -0.040), (0.0, -0.040)], 24, mat4(None, (7.385, y0 + 0.048, 2.235))); quader(mb, K, (7.190, 7.320), (y0 + 0.012, y0 + 0.082), (2.233, 2.238), r=0.002)
    # Nothammer und Steckdose an der Wand
    y = yw(7.30); quader(mb, M["taster_rot"], (7.255, 7.285), (y - 0.022, y + 0.002), (2.660, 2.840), r=0.004); quader(mb, M["taster_rot"], (7.235, 7.305), (y - 0.026, y + 0.002), (2.815, 2.845), r=0.004); quader(mb, M["weiss"], (7.420, 7.500), (yw(7.46) - 0.010, yw(7.46) + 0.002), (2.060, 2.140), r=0.004); add_lathe(mb, M["innen_grau"], [(0.024, 0.0), (0.023, -0.006), (0, -0.006)], 18, mat4(frame_from_axis((0, -1, 0)), (7.460, yw(7.46) - 0.0105, 2.100)))


# ======================================================================= Sitze
def sitz(mb, M, x, y, unten=True):
    """Gefederter Sitz nach dem Grundriss: Sitzfläche mit zwei Längsnähten, Lehne mit Seitenwangen, Kopfstütze. unten=False: Armlehnen hochgeklappt."""
    S, S2, D = M["sitzstoff"], M["sitzwange"], M["konsole_schwarz"]; Z = 2.055; W = math.radians(12); T1 = rot_y(-W); o = lambda a, b, c: (x + a, y + b, c); B_ = lambda size, p, mat, r, R=None, seg=3: add_box(mb, mat, size, p, r=r, rot=R, seg=seg)
    # Sitzfläche: Mitte und zwei Wangen, Vorderkante gerundet
    n = rot_y(math.radians(-4)); B_((0.500, 0.250, 0.100), o(0.045, 0, Z - 0.050), S, 0.036, n)
    for s in (1, -1): B_((0.490, 0.120, 0.112), o(0.040, s * 0.180, Z - 0.046), S2, 0.040, n @ rot_x(s * 0.13)); tube(mb, D, np.array([o(-0.19, s * 0.1255, Z - 0.012), o(0.05, s * 0.1255, Z + 0.002), o(0.245, s * 0.1255, Z + 0.010)]), 0.0026, 5)
    B_((0.470, 0.440, 0.050), o(0.030, 0, Z - 0.105), D, 0.014, n, 2)
    # Lehne in der Lehnenebene (l nach oben, q quer)
    fuss = v3(x - 0.215, y, Z - 0.010); l_ = T1 @ Z_; h_ = T1 @ X_; P = lambda q, l, h: fuss + l_ * l + h_ * h + Y_ * q; B_((0.110, 0.255, 0.620), P(0, 0.325, 0.0), S, 0.040, T1)
    for s in (1, -1): B_((0.125, 0.112, 0.600), P(s * 0.176, 0.318, 0.016), S2, 0.040, T1 @ rot_z(-s * 0.30)); tube(mb, D, np.array([P(s * 0.127, 0.050, 0.052), P(s * 0.127, 0.320, 0.0555), P(s * 0.127, 0.600, 0.050)]), 0.0026, 5)
    B_((0.040, 0.400, 0.600), P(0, 0.310, -0.055), D, 0.018, T1, 2); B_((0.090, 0.275, 0.185), P(0, 0.755, -0.006), S, 0.038, T1); [cylinder(mb, M["silber"], P(s * 0.075, 0.600, -0.020), P(s * 0.075, 0.700, -0.020), 0.0065, 8) for s in (1, -1)]
    # Armlehnen
    for s in (1, -1):
        c = P(s * 0.262, 0.245, -0.010); add_lathe(mb, D, [(0.0, 0.026), (0.026, 0.026), (0.030, 0.018), (0.030, -0.012)], 16, mat4(frame_from_axis((0, s, 0)), c))
        if unten: B_((0.360, 0.062, 0.050), c + [0.165, s * 0.014, 0.010], D, 0.020, rot_y(math.radians(-3)), 3)
        else: B_((0.050, 0.060, 0.360), c + l_ * 0.150 + h_ * -0.020 + Y_ * s * 0.014, D, 0.020, T1, 3)
    # Unterbau: Faltenbalg, Schlitten, Säule mit Fußplatte, Bedienhebel
    zz = np.linspace(Z - 0.140, ZF + 0.185, 6)
    for k, z in enumerate(zz): g = 0.330 - 0.024 * (k % 2); B_((g + 0.02, g, 0.036), o(0.015, 0, z), D, 0.010, None, 1)
    B_((0.440, 0.360, 0.026), o(0.010, 0, ZF + 0.155), M["sockel_dunkel"], 0.006, None, 1); B_((0.560, 0.300, 0.020), o(0.010, 0, ZF + 0.130), M["silber"], 0.003, None, 1); cylinder(mb, M["sockel_dunkel"], o(0.010, 0, ZF), o(0.010, 0, ZF + 0.125), 0.090, 24); B_((0.440, 0.400, 0.014), o(0.010, 0, ZF + 0.007), M["sockel_dunkel"], 0.004, None, 1)
    for a, b in ((0.200, 1), (0.120, 1), (0.170, -1)): tube(mb, D, np.array([o(a, b * 0.170, Z - 0.115), o(a + 0.012, b * 0.262, Z - 0.112)]), 0.0070, 7); B_((0.052, 0.018, 0.024), o(a + 0.018, b * 0.268, Z - 0.112), D, 0.006, None, 1)


# ======================================================================= Zusammenbau
def stoffe(M):
    """Zusätzliche Materialien des Führerstands."""
    from materialhc import neu, srgb
    E = dict(M); N = lambda k, n, c, **kw: E.__setitem__(k, neu(n, srgb(*c), **kw))
    N("pult_blau", "Pult blau", (22, 100, 172), rough=0.30, coat=0.45, coat_rough=0.12); N("pult_schwarz", "Pult schwarz", (30, 31, 33), rough=0.48); N("konsole_schwarz", "Bedienteile schwarz", (24, 25, 27), rough=0.42); N("pult_hell", "Pultabdeckung hell", (208, 211, 207), rough=0.55); N("fst_wand", "Fuehrerraum Wand", (212, 211, 201), rough=0.6); N("fst_schrank", "Fuehrerstand Schrank", (196, 195, 184), rough=0.5); N("fst_rahmen", "Fuehrerstand Rahmen", (224, 223, 214), rough=0.5); N("fst_tuer", "Tuer Maschinenraum", (182, 184, 180), rough=0.45); N("fst_boden", "Fuehrerstand Boden", (66, 68, 71), rough=0.75); N("sockel_dunkel", "Sockel dunkel", (52, 54, 57), rough=0.6)
    N("bildrahmen", "Bildschirmrahmen", PB.RAHMEN, rough=0.45); N("sitzstoff", "Tf-Sitz Mitte", (50, 58, 74), rough=0.95); N("sitzwange", "Tf-Sitz Wange", (32, 35, 42), rough=0.9)
    for k, c in (("taster_rot", (196, 22, 24)), ("taster_gelb", (232, 178, 32)), ("taster_blau", (38, 112, 206)), ("taster_gruen", (38, 142, 78)), ("taster_orange", (242, 146, 20)), ("notaus_gelb", (246, 192, 16)), ("licht_weiss", (226, 226, 216))): N(k, "Bedienteil " + k, c, rough=0.30, coat=0.4, coat_rough=0.1)
    N("silber", "Bedienteil silber", (196, 198, 200), rough=0.25, metal=0.85)
    return E


def baue_fuehrerstand(M, art, parent, name="Fuehrerstand", zug=None):
    """Führerstand unter dem Knoten parent (Ende +x). Rückgabe: Liste der Objekte (Raum mit Pult, Leuchten)."""
    import material193 as MT
    E = stoffe(M); L = MT.MH.LICHTER; Z = PB.ZUEGE[zug or art]; nr = {"db": "193 300", "mrce": "193 642", "railpool": "193 802"}[art]; b = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=0.18, emit_strength=L[n][1]); bi = dict(tacho=b("Licht_Anzeige_Tacho", PB.fahrbild(160 if art != "mrce" and zug is None else 200)), technik=b("Licht_Anzeige_Technik", PB.technikbild(nr)), ebula=b("Licht_Anzeige_EBuLa", PB.ebulabild(Z, fuss="Tfz 193   Mbr 130   160 km/h   ZF GSM-R") if zug else PB.ebulabild(Z)), funk=b("Licht_Anzeige_Zugfunk", PB.funkbild(Z[0], nr)))
    B = PB.tafeln(); im = bau.image_material("Pulttafeln", bau.image_from_pil("Pulttafeln", B.im), rough=0.46); mb, li = MeshBuilder(), MeshBuilder(); pult(mb, bi, E, B, im); raum(mb, li, E, B, im); sitz(mb, E, 7.405, -0.625, True); sitz(mb, E, 7.390, 0.695, False)
    out = [mb.build(name, None, parent), li.build(name + "_Licht", None, parent)]; print(f"  Führerstand: {sum(len(f) - 2 for f in mb.faces)} Dreiecke", flush=True); return out
