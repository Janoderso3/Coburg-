"""Kasten der BR 193: Seitenwände, Langträger, Führerraumtüren, Griffstangen, Eckaufstiege, Pufferbohle mit Zugeinrichtung und
Bahnräumer. Die Enden sind für +x beschrieben und werden halb gedreht; Wände und Langträger laufen über die ganze Lok."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechen193 as FL
import bau
import kupplung193 as KU
import masse193 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, rrect_c, tube
from flaechen193 import laibung, netz, glatt, _Karte
from kopfhc import schraube
from raumhc import ebene_x, ebene_y, ebene_z, quader
from wagen import region, rand_innen

KEIN = np.array([])
S_ = {1: FL.Wand(1), -1: FL.Wand(-1)}
XF = MA.X_KOPF - 0.005                                 # Kante vor der Kopffuge
GX = np.array([-5.91, 5.91])
yw = lambda x: float(FL.wand_y(x))
ZO = MA.Z_LEISTE[0] + 0.002


def dreh(g): return shapely.affinity.scale(g, -1, 1, origin=(0, 0))
def beide(g): return unary_union([g, dreh(g)])


# ------------------------------------------------------------------ Umrisse (x, z)
def tuer(d=0.0): a, b, c, e = MA.TUER; return rrect(a - d, c - d, b + d, e + d, 0.055 + d, 6)


TUERLOCH = tuer(0.0)
TRITT = rrect(6.555, 1.157, 6.915, 1.343, 0.036, 5)
HEBE = [rrect_c(7.490, 1.2880, 0.262, 0.150, 0.0745, 8), rrect_c(2.102, 1.2660, 0.256, 0.162, 0.0800, 8), rrect_c(1.622, 1.2660, 0.205, 0.164, 0.0810, 8)]
SCHLITZE = [rrect_c(x, 1.2330, 0.056, 0.116, 0.004, 1) for x in (4.829, 4.702)]
BOGEN = glatt([(6.780, 1.015), (6.860, 1.012), (6.960, 0.990), (7.100, 0.930), (7.250, 0.862), (7.370, 0.824), (7.480, 0.815)], 5)
_r = [(0.0, MA.Z_RAHMEN_U), *map(tuple, BOGEN), (XF, 0.815), (XF, MA.Z_RAHMEN_O), (0.0, MA.Z_RAHMEN_O)]
RAHMEN = Polygon(_r + [(-x, z) for x, z in _r[::-1][1:-1]]).buffer(0)
WAND = Polygon([(-XF, MA.Z_RAHMEN_O), (XF, MA.Z_RAHMEN_O), (XF, 3.302), (5.925, 3.302), (5.925, ZO), (-5.925, ZO), (-5.925, 3.302), (-XF, 3.302)])


def baue_waende(mbs, M, felder=None):
    """Seitenwände und Langträger. felder(side) -> [(Fläche, Material, auch auf dem Rahmen)] liefert große Farbflächen der Lackierung."""
    mb = mbs["kasten"]
    for side in (1, -1):
        S = S_[side]; f = felder(side) if felder else []; w = WAND.difference(beide(TUERLOCH)); loch = unary_union([beide(g) for g in [TRITT] + HEBE] + [g if side < 0 else dreh(g) for g in SCHLITZE] + [dreh(g) if side < 0 else g for g in SCHLITZE]); r = RAHMEN.difference(loch)
        for g, mat, auf in f:
            region(mb, S, w.intersection(g), mat, GX, KEIN); w = w.difference(g)
            if auf: region(mb, S, r.intersection(g), mat, GX, KEIN); r = r.difference(g)
        region(mb, S, w, M["lack"], GX, KEIN); region(mb, S, r, M["rahmenlack"], GX, KEIN)
        # Türlaibung, Nischen und Durchbrüche im Langträger
        laibung(mb, S, beide(TUERLOCH), 0.055, M["lack_kante"], step=0.10); laibung(mb, S, beide(TRITT), 0.190, M["rahmenlack"], step=0.10); region(mb, S, beide(TRITT.buffer(0.01)), M["unterflur_dunkel"], KEIN, KEIN, off=-0.190)
        for g, t in zip(HEBE, (0.090, 0.130, 0.130)): laibung(mb, S, beide(g), t, M["rahmenlack"], step=0.03); region(mb, S, beide(g.buffer(0.004)), M["lack_innen"], KEIN, KEIN, off=-t)
        s2 = loch.intersection(unary_union([box(4.6, 1.1, 5, 1.4), box(-5, 1.1, -4.6, 1.4)])); laibung(mb, S, s2, 0.030, M["rahmenlack"], step=0.2); region(mb, S, s2.buffer(0.003), M["lack_innen"], KEIN, KEIN, off=-0.030)
        # Untergurt und Rückwand des Langträgers
        c = np.asarray(_r[:-3]); c = np.vstack([(c * [-1, 1])[::-1][:-1], c]); P = S.surface(c[:, 0], c[:, 1]); Q = P - [0, side * 0.150, 0]; netz(mb, np.stack([P, Q], 1), M["rahmenlack"], (0, 0, -1.0)); O = Q.copy(); O[:, 2] = 1.300; netz(mb, np.stack([Q, O], 1), M["lack_innen"], (0, -side * 1.0, 0))
        for e in (1, -1): _pin(mb, M, S, side, e)
    ebene_z(mb, M["lack_innen"], box(-7.96, -1.33, 7.96, 1.33), 1.150, -1)          # Boden über den Drehgestellen


def _pin(mb, M, S, side, e):
    """Anhebepunkt mit Bolzen und Knebel in der länglichen Öffnung."""
    p = S.place(np.array([e * 7.490]), np.array([1.288]), -0.075)[0]; n = S.normal(np.array([e * 7.49]), np.array([1.288]))[0]; T = mat4(frame_from_axis(n), p); add_lathe(mb, M["hahn"], [(0.0, 0.052), (0.020, 0.052), (0.022, 0.044), (0.044, 0.042), (0.060, 0.036), (0.064, 0.0)], 24, T); add_box(mb, M["hahn"], (0.120, 0.012, 0.028), p + n * 0.056, r=0.004, rot=np.column_stack([[1, 0, 0], n, [0, 0, 1]]))


# ================================================================== Tür
def baue_tuer(M, side):
    """Führerraumtür des Endes +x als eigenes Netz in Lokkoordinaten; Rückgabe (Körper, Glas, Drehpunkt). Öffnet nach innen."""
    mb, gl = MeshBuilder(), MeshBuilder(); S = S_[side]; f = 0.0075; blatt = rrect(MA.TUER[0] + f, MA.TUER[2] + f, MA.TUER[1] - f, MA.TUER[3] - f, 0.048, 6); a, b, c, d = MA.TUERFENSTER; fen = rrect(a, c, b, d, 0.070, 6); sicht = rrect(a + 0.046, c + 0.050, b - 0.046, d - 0.046, 0.050, 6)
    region(mb, S, blatt.difference(fen), M["lack"], KEIN, KEIN, off=-0.001); laibung(mb, S, blatt, 0.046, M["gummi"], step=0.10, off0=-0.001); region(mb, S, fen.difference(sicht), M["gummi"], KEIN, KEIN, off=0.0035); laibung(mb, S, fen, -0.0045, M["gummi"], step=0.10, off0=0.0035); laibung(mb, S, sicht, 0.050, M["gummi"], step=0.10, off0=0.0035); region(gl, S, sicht, M["glas_tuer"], KEIN, KEIN, off=-0.012); region(mb, S, blatt.difference(sicht), M["tuer_innenseite"], KEIN, KEIN, off=-0.046, innen=True)
    region(mb, S, rand_innen(fen.buffer(-0.022), 0.0035), M["rahmen"], KEIN, KEIN, off=0.0042)
    at = lambda x, z, o: S.place(np.array([x]), np.array([z]), o)[0]; n = S.normal(np.array([6.99]), np.array([1.78]))[0]; ex = np.array([math.copysign(1, 1) * 1.0, 0, 0]); ex = ex - n * (ex @ n); ex /= np.linalg.norm(ex); R = np.column_stack([ex, n, [0, 0, 1.0]])
    K = M["hahn"]; g = rrect_c(0, 0, 0.044, 0.212, 0.018, 5); o = at(7.013, 1.786, -0.001); extrude_2d(mb, K, g, 0.010, plane_map(o, ex, (0, 0, 1), n)); cylinder(mb, K, at(7.013, 1.822, 0.0), at(7.013, 1.822, 0.046), 0.0125, 12); tube(mb, K, fillet_path(np.array([at(7.013, 1.822, 0.040), at(6.975, 1.812, 0.050), at(6.945, 1.795, 0.050), at(6.775, 1.795, 0.048)]), 0.02, 3), 0.0095, 9); add_lathe(mb, K, [(0.0, 0.026), (0.016, 0.026), (0.020, 0.020), (0.020, 0.0)], 16, mat4(frame_from_axis(n), at(7.005, 1.727, 0.008)))
    i = -n; cylinder(mb, K, at(7.000, 1.822, -0.046), at(7.000, 1.822, -0.092), 0.011, 12); tube(mb, K, np.array([at(7.000, 1.822, -0.088), at(6.870, 1.822, -0.090)]), 0.0095, 9); extrude_2d(mb, K, rrect_c(0, 0, 0.040, 0.180, 0.012, 4), 0.006, plane_map(at(7.000, 1.800, -0.046), ex, (0, 0, 1), i)); tube(mb, M["rahmen"], fillet_path(np.array([at(6.480, 1.92, -0.046), at(6.480, 1.92, -0.100), at(6.480, 2.36, -0.100), at(6.480, 2.36, -0.046)]), 0.02, 3), 0.010, 9)
    # Sonnenrollo innen vor dem Türfenster, ein Stück heruntergezogen
    c0, c1 = at(a + 0.012, d - 0.012, -0.066), at(b - 0.012, d - 0.012, -0.066); tube(mb, M["rollo_sand"], np.array([c0, c1]), 0.0165, 12); g = box(a + 0.022, d - 0.215, b - 0.022, d - 0.012); region(mb, S, g, M["rollo_sand"], KEIN, KEIN, off=-0.051); region(mb, S, g, M["rollo_sand"], KEIN, KEIN, off=-0.052, innen=True); tube(mb, M["hahn"], np.array([at(a + 0.018, d - 0.215, -0.0515), at(b - 0.018, d - 0.215, -0.0515)]), 0.005, 7); [add_box(mb, M["rahmen"], (0.012, 0.040, 0.044), q, r=0.003, rot=R) for q in (c0, c1)]
    return mb, gl, at(MA.TUER[0] + 0.004, 0.0, -0.046)


# ================================================================== Seitenteile am Ende +x
def _stange(mb, M, S, x):
    """Griffstange neben der Tür: Vierkantrohr, Enden gekröpft und mit zwei Schrauben an der Wand."""
    at = lambda a, z, o: S.place(np.array([a]), np.array([z]), o)[0]; zu, zo = MA.STANGEN[2] - 0.010, MA.STANGEN[3] - 0.010; v = 0.050; m = M["stange_tuer"]; n = S.normal(np.array([x]), np.array([2.0]))[0]
    P = np.array([at(x + v, zu, 0.012), at(x + v, zu + 0.110, 0.012), at(x, zu + 0.175, 0.066), at(x, zo - 0.175, 0.066), at(x + v, zo - 0.110, 0.012), at(x + v, zo, 0.012)]); P = fillet_path(P, 0.030, 3); tube(mb, m, P, 0.0125, 10)
    for za, zb in ((zu - 0.004, zu + 0.112), (zo - 0.112, zo + 0.004)): add_box(mb, m, (0.028, 0.012, zb - za), at(x + v, (za + zb) / 2, 0.007), r=0.003, rot=np.column_stack([np.cross(n, [0, 0, 1]), n, [0, 0, 1]])); [schraube(mb, M["schraube"], at(x + v, q, 0.022), n, 0.0085, 0.007) for q in (za + 0.028, zb - 0.040)]


def _kamera(mb, M, S):
    """Außenkamera hinter der Tür: runder Fuß, Gehäuse mit Blick nach hinten, darunter graues Schild."""
    x, z, r = MA.KAMERA; at = lambda a, b, o: S.place(np.array([a]), np.array([b]), o)[0]; n = S.normal(np.array([x]), np.array([z]))[0]; K = M["kamera"]; add_lathe(mb, K, [(0.0, 0.016), (r - 0.012, 0.014), (r, 0.004), (r, 0.0)], 28, mat4(frame_from_axis(n), at(x, z, 0.0))); g = Polygon([(-0.100, -0.030), (-0.080, 0.032), (0.020, 0.040), (0.052, 0.020), (0.052, -0.022), (0.020, -0.040)]).buffer(0.006); T = np.column_stack([[1, 0, 0], n, [0, 0, 1.0]]); extrude_2d(mb, K, g, 0.066, plane_map(at(x, z, 0.010), T[:, 0], T[:, 2], n)); c = at(x - 0.096, z, 0.044); add_lathe(mb, M["leuchte_dunkel"], [(0.0, 0.004), (0.019, 0.003), (0.024, 0.0), (0.025, -0.008)], 16, mat4(frame_from_axis((-1, 0, 0)), c)); region(mb, S, rrect_c(x + 0.002, z - 0.150, 0.092, 0.120, 0.008, 3), M["kamera"], KEIN, KEIN, off=0.004); laibung(mb, S, rrect_c(x + 0.002, z - 0.150, 0.092, 0.120, 0.008, 3), 0.005, M["kamera"], step=0.1, off0=0.004)


def _leiter(mb, M, S, side):
    """Aufstieg unter dem Trittfenster: zwei Wangen mit Haken und drei Roststufen; Rost im Fenster und unter der Tür."""
    m = M["dg"]; y = yw(6.72) - 0.020
    for x in (6.560, 6.905): add_box(mb, m, (0.012, 0.150, 0.470), (x, side * (y - 0.078), 0.770), r=0.002); add_box(mb, m, (0.040, 0.010, 0.470), (x + (0.014 if x < 6.7 else -0.014), side * (y - 0.004), 0.770), r=0.002); add_box(mb, m, (0.030, 0.016, 0.075), (x, side * (y + 0.016), 1.030), r=0.004); schraube(mb, M["schraube"], np.array([x, side * (y + 0.024), 1.045]), np.array([0, side * 1.0, 0]), 0.009, 0.006)
    for z in (0.560, 0.750, 0.940): _rost(mb, M, (6.732, side * (y - 0.075), z), 0.333, 0.150, side)
    _rost(mb, M, (6.735, side * (yw(6.73) - 0.052), 1.162), 0.350, 0.150, side); _rost(mb, M, (6.742, side * (yw(6.74) + 0.012), 1.575), 0.500, 0.060, side)


def _rost(mb, M, c, b, t, side, zahn=0.024):
    """Gitterroststufe mit gezackter Vorderkante: c Mitte, b Breite in x, t Tiefe in y."""
    m = M["gitterrost"]; x, y, z = c; add_box(mb, m, (b, t, 0.005), (x, y, z - 0.012), r=0.0); n = int(b / zahn); xs = x - b / 2 + np.arange(n * 2 + 1) * b / (2 * n); h = np.where(np.arange(n * 2 + 1) % 2, 0.012, 0.004)
    for yy in (y + side * t / 2, y + side * (t / 2 - 0.045), y - side * (t / 2 - 0.012)): P = np.array([[(q, yy, z - 0.030), (q, yy, z - 0.012 + k)] for q, k in zip(xs, h)]); netz(mb, P, m, (0, side * 1.0, 0)); netz(mb, P - [0, side * 0.003, 0], m, (0, -side * 1.0, 0))


# ================================================================== Eckaufstieg und Pufferblende
class Eckblech(_Karte):
    """Umlaufendes Blech: Blende über dem Puffer, runde Ecke, Seite des Aufstiegs. t = Weg im Grundriss ab der Innenkante, z Höhe."""
    X, Y0, Y1, R = 9.190, 0.642, 1.262, 0.070

    def __init__(self, side):
        self.side = side; self.a = self.Y1 - self.R - self.Y0; self.w = math.atan(MA.EINZUG); self.b = self.a + self.R * (math.pi / 2 - self.w); self.p1 = np.array([self.X - self.R + self.R * math.sin(self.w), self.Y1 - self.R + self.R * math.cos(self.w)]); self.e = np.array([-math.cos(self.w), math.sin(self.w)])

    def _grund(self, t):
        t = np.asarray(t, float); q = np.clip((t - self.a) / self.R, 0, math.pi / 2 - self.w); x = np.where(t < self.a, self.X, np.where(t < self.b, self.X - self.R + self.R * np.cos(q), self.p1[0] + (t - self.b) * self.e[0])); y = np.where(t < self.a, self.Y0 + t, np.where(t < self.b, self.Y1 - self.R + self.R * np.sin(q), self.p1[1] + (t - self.b) * self.e[1])); return x, y, np.cos(q), np.sin(q)

    def t_x(self, x): return self.b + (self.p1[0] - x) / math.cos(self.w)
    def surface(self, t, z): t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); x, y, _, _ = self._grund(t); return np.stack([x, self.side * y, z], -1)
    def normal(self, t, z): t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); _, _, c, s = self._grund(t); return np.stack([c, self.side * s, 0 * c], -1)


EB = {1: Eckblech(1), -1: Eckblech(-1)}
ZB = (1.261, 1.363)


def _eckblech_umriss():
    E = EB[1]; T = E.t_x(8.420); v = E.t_x(8.940); a = 1.109 - E.Y0; bog = glatt([(a + 0.02, 0.822), (E.a, 0.824), (E.b, 0.848), (E.t_x(9.02), 0.925), (v, 1.040)], 5); r = [(0.0, ZB[1]), (0.0, ZB[0]), (a - 0.040, ZB[0]), (a - 0.012, ZB[0] - 0.012), (a, ZB[0] - 0.040), (a, 0.822), *map(tuple, bog), (v, 0.545), (T, 0.545), (T, ZB[1])]; g = Polygon(r).buffer(0); o = [rrect(E.t_x(8.885), z0, E.t_x(8.485), z1, 0.018, 4) for z0, z1 in ((0.970, 1.170), (0.595, 0.790))]; return g.difference(unary_union(o)), unary_union(o)


def _ecke(mb, M, side):
    """Pufferblende, Eckaufstieg mit zwei Trittöffnungen, Füllkasten zum Langträger."""
    E = EB[side]; m = M["blocklack"]; g, o = _eckblech_umriss(); ga = np.linspace(E.a, E.b, 7); d = 0.010; region(mb, E, g, m, ga, KEIN); region(mb, E, g, M["lack_innen"], ga, KEIN, off=-d, innen=True); laibung(mb, E, g, d, m, step=0.10)
    # Deckel mit gezackter Trittkante
    t = np.concatenate([[0], np.linspace(E.a, E.b, 7), [E.t_x(8.42)]]); x, y, _, _ = E._grund(t); ebene_z(mb, m, Polygon([(a, side * b) for a, b in zip(x, y)] + [(8.42, side * E.Y0)]).buffer(0), ZB[1], 1); q = np.arange(0.010, E.t_x(8.60), 0.0065); P = E.place(q, np.full(len(q), ZB[1]), -0.0015); K = P.copy(); K[:, 2] += np.where(np.arange(len(q)) % 2, 0.0075, 0.001); netz(mb, np.stack([P, K], 1), M["gitterrost"], E.normal(q, q)[:, None]); netz(mb, np.stack([P, K], 1) - E.normal(q, q)[:, None] * 0.0012, M["gitterrost"], -E.normal(q, q)[:, None]); ebene_z(mb, m, Polygon([(9.18, side * E.Y0), (9.18, side * 1.10), (8.60, side * 1.10), (8.60, side * E.Y0)]), ZB[0], -1); ebene_y(mb, m, box(8.60, ZB[0], 9.19, ZB[1]), side * E.Y0, -side)
    # Trittkästen hinter den Öffnungen, Rückwand, Boden
    laibung(mb, E, o, 0.160, m, step=0.2, off0=-d); region(mb, E, o.buffer(0.004), M["unterflur_dunkel"], KEIN, KEIN, off=-0.165)
    for z in (0.972, 0.597): _rost(mb, M, (8.685, side * 1.205, z + 0.016), 0.385, 0.120, side)
    for z in (0.545,): ebene_z(mb, m, Polygon([(8.42, side * 1.10), (8.94, side * 1.10), (8.94, side * 1.265), (8.42, side * 1.295)]), z, -1)
    ebene_x(mb, m, box(*(sorted((side * 1.105, side * 1.268)) [0], 0.545), sorted((side * 1.105, side * 1.268))[1], 1.05), 8.9385, 1); ebene_y(mb, M["lack_innen"], box(8.42, 0.545, 8.94, 1.26), side * 1.10, -side)
    # Halter mit Reflektorfeld rechts oben an der Blende
    p = np.array([9.190, side * 1.130, 1.315]); add_box(mb, m, (0.020, 0.070, 0.066), p + [0.010, 0, 0], r=0.004); add_box(mb, M["fuge"], (0.012, 0.030, 0.050), p + [0.0155, -side * 0.012, 0], r=0.002)
    # Füllkasten zwischen Aufstieg und Langträger
    F = FL.Ebene((7.965, side * 1.316, 0), (1.0, -side * MA.EINZUG, 0), (0, 0, 1.0), (MA.EINZUG, side * 1.0, 0)); h = box(0.0, 0.815, 0.4540, 1.352); region(mb, F, h, m, KEIN, KEIN); laibung(mb, F, h, 0.060, m, step=0.5); region(mb, F, box(0.012, 1.318, 0.445, 1.3215), M["fuge"], KEIN, KEIN, off=0.0006)
    for z in (1.317, 1.082, 0.862): schraube(mb, M["schraube"], np.array([8.432, side * 1.300, z]), np.array([0.05, side * 1.0, 0]), 0.0125, 0.009)
    ebene_x(mb, M["rahmenlack"], box(*(-1.372, 0.815) if side < 0 else (0.0, 0.815), *(0.0, 1.375) if side < 0 else (1.372, 1.375)), XF, 1)


# ================================================================== Kopfstück
def _kopfstueck(mb, M):
    """Stirnseite zwischen und hinter den Puffern: Querträger, Zugführung, Hähne, Kästen. Schraubenkupplung und der Schlauch der
    Hauptluftleitung kommen aus kuppelteile(), weil sie frei und eingehängt verschieden liegen."""
    m, dk = M["kopfstueck"], M["lack_innen"]; ebene_x(mb, dk, box(-1.10, 0.80, 1.10, 1.375), 9.010, 1); ebene_z(mb, dk, box(7.96, -1.29, 9.012, 1.29), 1.372, 1); ebene_z(mb, dk, box(7.96, -1.10, 9.012, 1.10), 0.800, -1)
    quader(mb, m, (9.010, 9.105), (-0.600, 0.600), (1.128, 1.214), r=0.006); quader(mb, m, (9.010, 9.085), (-0.600, 0.600), (0.905, 1.010), r=0.006); quader(mb, m, (9.010, 9.070), (-0.330, 0.330), (0.990, 1.140), r=0.004); quader(mb, M["gitterrost"], (9.050, 9.170), (-0.230, 0.230), (1.332, 1.346), r=0.003)
    for s in (1, -1):
        quader(mb, m, (9.010, 9.140), (s * 0.640, s * 1.105), (0.860, 1.258), r=0.010); quader(mb, M["hahn"], (9.070, 9.092), (s * 0.200, s * 0.300), (1.066, 1.118), r=0.003); quader(mb, m, (9.012, 9.100), (s * 0.350, s * 0.600), (1.010, 1.128), r=0.004)
        for y, z in ((0.410, 1.170), (0.535, 1.170), (0.410, 0.955)): KU.bolzen_x(mb, M["schraube"], 9.105 if z > 1 else 9.085, s * y, z, 0.0175, 0.014)
        tube(mb, m, fillet_path(np.array([(9.150, s * 0.700, 0.900), (9.215, s * 0.700, 0.852), (9.215, s * 1.050, 0.852), (9.150, s * 1.050, 0.900)]), 0.030, 4), 0.0135, 9)          # Kupplergriff
        for y, f, bg in ((0.445, "rot", 0.03), (0.596, "gelb", 0.06)):
            p = np.array([9.150, s * y, 1.118]); cylinder(mb, m, p - [0.10, 0, 0], p - [0.05, 0, 0], 0.024, 12); q = KU.absperrhahn(mb, M, p, f, s=-1 if s > 0 else 1); e = np.array([9.170, s * (y - 0.030 + (0.02 if f == "gelb" else 0)), 0.590]); (s > 0 or f != "rot") and KU.schlauch(mb, M, _haenge(q, s, y, bg, e), f, kopfachse=(1, 0, 0)); tube(mb, m, np.array([(9.090, e[1], 0.905), (9.110, e[1], 0.640), e + [-0.036, 0, 0.0]]), 0.008, 7)
        quader(mb, m, (9.050, 9.130), (s * 0.475, s * 0.570), (0.755, 0.860), r=0.010); KU.bolzen_x(mb, M["schraube_dunkel"], 9.130, s * 0.522, 0.845, 0.010, 0.006); T = [(s * 0.522 - 0.022, 0.783), (s * 0.522 + 0.022, 0.783), (s * 0.522, 0.821)]; ebene_x(mb, M["gelb"], Polygon(T), 9.1312, 1)
        _dose(mb, M, s)
        KU.puffer(mb, M, MA.X_PUFFER, s * MA.Y_PUFFER, x_fuss=9.140)
        # Hinweistexte der Luftleitungen (kleine weiße Zeilen)
        for i in range(4): ebene_x(mb, M["weiss"], box(*sorted((s * 0.400, s * (0.480 - 0.012 * (i % 2)))) [:1], 1.090 - i * 0.017, *sorted((s * 0.400, s * (0.480 - 0.012 * (i % 2))))[1:], 1.096 - i * 0.017), 9.1008, 1)
    KU.zughaken(mb, M, MA.X_PUFFER); quader(mb, M["kupplung"], (9.070, 9.100), (-0.075, 0.075), (0.975, 1.135), r=0.012)


def _haenge(q, s, y, bg, e):
    """Weg eines abgelegten Bremsschlauchs vom Hahn q zum Halter e."""
    return [q, q + [0.022, s * 0.012, -0.090], q + [0.045, s * bg, -0.250], np.array([9.225, s * (y + bg * 0.8), 0.690]), np.array([9.205, s * (y + 0.004), 0.620]), e]


def kuppelteile(M, gekuppelt=False):
    """Schraubenkupplung und Schlauch der Hauptluftleitung (y < 0, wie an den Wagen) als eigenes Netz: abgelegt oder verbunden."""
    mb = MeshBuilder(); xp = MA.X_PUFFER; q = np.array([9.150, -0.445, 1.118]) + [0.034, 0, -0.098]
    if gekuppelt: KU.kupplung_fest(mb, M, xp); KU.schlauch_verbunden(mb, M, q, xp, s=-1)
    else: KU.kupplung_frei(mb, M, xp); KU.schlauch(mb, M, _haenge(q, -1, 0.445, 0.03, np.array([9.170, -0.415, 0.590])), "rot", kopfachse=(1, 0, 0))
    return mb


def _dose(mb, M, s):
    """Kupplungsdose der Vielfachsteuerung unter dem Kopfstück, roter Bügel."""
    y = s * 0.956; g = M["unterflur_dunkel"]; quader(mb, g, (9.020, 9.110), (y - 0.075, y + 0.075), (0.700, 0.830), r=0.012)
    for d in (-1, 1): extrude_2d(mb, g, Polygon([(9.030, 0.830), (9.110, 0.830), (9.130, 0.700), (9.120, 0.575), (9.080, 0.560), (9.050, 0.640)]), 0.008, plane_map((0, y + d * 0.078 - 0.004, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    add_lathe(mb, g, [(0.0, 0.060), (0.052, 0.060), (0.058, 0.050), (0.058, 0.0)], 20, mat4(frame_from_axis((1.0, 0, -0.25)), (9.080, y, 0.690))); cylinder(mb, M["hahn"], (9.128, y - 0.060, 0.742), (9.128, y + 0.060, 0.742), 0.009, 10); cylinder(mb, M["hahn_rot"], (9.110, y - 0.074, 0.568), (9.110, y + 0.074, 0.568), 0.0095, 10)


def _raeumer(mb, M):
    """Bahnräumer: blanke Räumbleche mit Langlöchern, darüber dunkles Leitblech."""
    bx = lambda y: 8.860 - 0.330 * abs(y)
    for s in (1, -1):
        a = np.array([bx(0), 0, 0.0]); e = np.array([bx(1) - bx(0), s * 1.0, 0]); L = np.linalg.norm(e); e = e / L; n = np.array([-e[1] * s * -1, 0, 0]); n = np.array([abs(e[1]), s * abs(e[0]), 0.0]); E = FL.Ebene(a, e, (0, 0, 1.0), n); g = Polygon([(0.006, 0.383), (0.912 * L, 0.422), (0.934 * L, 0.262), (0.925 * L, 0.236), (0.548 * L, 0.171), (0.536 * L, 0.262), (0.138 * L, 0.262), (0.120 * L, 0.140), (0.006, 0.140)]); lo = [rrect_c(u * L, 0.352 + 0.030 * u, 0.018, 0.052, 0.0085, 4) for u in (0.085, 0.470, 0.860)]; g = g.difference(unary_union(lo)); region(mb, E, g, M["raeumer"], KEIN, KEIN); region(mb, E, g, M["raeumer"], KEIN, KEIN, off=-0.008, innen=True); laibung(mb, E, g, 0.008, M["raeumer"], step=0.3)
        for u in (0.085, 0.470, 0.860): p = E.place(np.array([u * L]), np.array([0.360 + 0.030 * u]), 0.0)[0]; add_lathe(mb, M["schraube"], [(0.0, 0.016), (0.012, 0.016), (0.012, 0.006), (0.017, 0.005), (0.017, 0.0)], 12, mat4(frame_from_axis(n), p))
        y = np.array([0.0, 0.30, 0.60, 0.90, 1.00]); U = np.stack([bx(0) - 0.330 * y - 0.012, s * y, 0.330 + 0.043 * y], 1); O = np.stack([8.700 - 0.300 * y, s * np.array([0.0, 0.32, 0.65, 0.98, 1.085]), 0.585 + 0 * y], 1); netz(mb, np.stack([U, O], 1), M["unterflur_dunkel"], n + [0, 0, 0.6]); netz(mb, np.stack([U, O], 1) - n * 0.006, M["unterflur_dunkel"], -n); q = np.array([[U[-1], O[-1]], [(8.080, s * 1.095, 0.470), (8.080, s * 1.095, 0.600)]]); netz(mb, q, M["unterflur_dunkel"], (0, s * 1.0, 0)); netz(mb, q - [0, s * 0.006, 0], M["unterflur_dunkel"], (0, -s * 1.0, 0))
        for x in (8.45, 8.62): add_box(mb, M["unterflur_dunkel"], (0.050, 0.040, 0.330), (x, s * 0.62, 0.690), r=0.004)


def baue_ende(mbs, M):
    """Alles Feste am Ende +x außer dem Bug und den Kuppelteilen."""
    mb = mbs["kasten"]
    for side in (1, -1):
        S = S_[side]; [_stange(mb, M, S, x) for x in MA.STANGEN[:2]]; _kamera(mb, M, S); _leiter(mb, M, S, side); _ecke(mb, M, side)
    _kopfstueck(mb, M); _raeumer(mb, M)
