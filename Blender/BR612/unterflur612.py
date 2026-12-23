"""Unterflur der BR 612: Bodenwanne, Gerätetröge mit Klappen, Motor mit Getriebe und Gelenkwelle, Kühler, Ansaugung,
Schalldämpfer, Trittstufen. Links und rechts verschieden (links Kühler, rechts Schalldämpfer)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import bau
from bau import add_box, add_lathe, cylinder, tube, mat4, rrect, rot_x, rot_y, fillet_path
import masse612 as MA
import flaechen612 as FL

TROG = (5.15, 10.50)           # beschriftete Gerätekästen (s)
TROG_Z = (0.885, 0.600, 0.375)  # Oberkante, Knick, Unterkante


def _quer(mb, mat, pts, x0, x1, deckel=True):
    """Profil in (y, z) von x0 nach x1 ziehen."""
    bau.extrude_2d(mb, mat, Polygon(pts).buffer(0), x1 - x0, bau.plane_map((x0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), caps=deckel)


def trog(mb, M, side, klappen, nische=None):
    """Gerätekästen unter dem Wagenboden; nische = (s0, s1) lässt Platz für den Tank."""
    x = MA.x; a, b = x(TROG[0]), x(TROG[1]); zo, zk, zu = TROG_Z; yo = float(FL.breite(0.88)) - 0.022; yk = yo - 0.018; yu = 1.075; T, D = M["trog"], M["trog_dunkel"]; vs = 0.24          # unten vorn weiter vor
    p = [(side * yo, zo + 0.03), (side * yk, zk), (side * yu, zu), (side * 0.36, zu), (side * 0.36, zo + 0.03)]; teile = [(TROG[0], nische[0]), (nische[1], TROG[1])] if nische else [TROG]
    y = lambda z: side * (yk + (yo - yk) * (z - zk) / (zo - zk) + 0.0015)
    for s0, s1 in teile: _quer(mb, T, p, x(s0), x(s1)); add_box(mb, M["fuge"], (s1 - s0, 0.004, 0.006), (x((s0 + s1) / 2), y(zk), zk + 0.004))
    # unteres schräges Teil ragt nach vorn und hinten über, spitz auslaufend
    for x0, d in ((b, vs), (a, -vs)):
        P = np.array([(x0, side * yk, zk - 0.002), (x0, side * yu, zu), (x0, side * 0.36, zu), (x0, side * 0.36, zk), (x0 + d * 0.45, side * (yk - 0.05), zk - 0.05), (x0 + d, side * yu, zu), (x0 + d, side * 0.36, zu), (x0 + d * 0.45, side * 0.36, zk - 0.05)]); n = np.array([d, side * 0.3, 0.2])
        mb.add(P, [(0, 1, 5, 4), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5)], T, flip_to=np.array([[0, side, -0.5], [0, side * 0.3, -1], [0, 0, -1], [0, 0, 1.0], n, n, n, n]))
    for s in klappen: add_box(mb, M["fuge"], (0.008, 0.004, zo - zk - 0.012), (x(s), y((zo + zk) / 2) - side * 0.001, (zo + zk) / 2 - 0.004), rot=rot_x(side * -0.06))
    for t0, t1 in teile:
        grenzen = [t0] + sorted(k for k in klappen if t0 < k < t1) + [t1]
        for s0, s1 in zip(grenzen[:-1], grenzen[1:]):          # Scharniere oben, Vierkantverschlüsse unten
            for s in np.linspace(s0 + 0.12, s1 - 0.12, max(2, int((s1 - s0) / 0.6))): add_box(mb, M["schwarz"], (0.055, 0.018, 0.020), (x(s), y(0.872), 0.878), r=0.004)
            for s in (s0 + 0.035, s1 - 0.035): add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.004), (0.011, 0.004), (0.014, 0.0)], 10, mat4(bau.frame_from_axis([0, side, 0]), (x(s), y(0.620), 0.620)))
    # Ablaufschlitze in der Schräge
    nk = np.array([0, side * (zk - zu), -(yk - yu)]); nk = nk / np.linalg.norm(nk); q = lambda t: np.array([0, side * (yk + (yu - yk) * t), zk + (zu - zk) * t])
    for s in (5.75, 6.55, 8.3, 9.45):
        for dx in (0.0, 0.24): c = q(0.45) + nk * 0.0015 + [x(s) + dx, 0, 0]; add_box(mb, M["fuge"], (0.030, 0.17, 0.004), c, rot=np.column_stack([[math.cos(0.5), side * math.sin(0.5) * 0.77, math.sin(0.5) * 0.64], np.cross(nk, [math.cos(0.5), side * math.sin(0.5) * 0.77, math.sin(0.5) * 0.64]), nk]))


# ------------------------------------------------------------------ Tank mit Anschlüssen (Foto Detail 612 122)
TANK_S, TANK_B = 7.55, 0.600
_TY = float(FL.breite(0.80)) - 0.085                       # Vorderfläche der Tankstirn
_tx = lambda d: MA.x(TANK_S) - d                          # Bildrichtung rechts = nach hinten (linke Wagenseite)


def tank_schilder():
    """Lage der Schilder an der Tankstirn: (Name, Mitte, rechts, oben, Normale)."""
    u, v, n = (-1, 0, 0), (0, 0, 1), (0, 1, 0); f = lambda k, d, z, o=0.0022: (k, (_tx(d), _TY + o, z), u, v, n)
    return [f("grenzwert", 0.029, 0.586), f("feuer", 0.1505, 0.606), f("kein_feuer", 0.227, 0.607), f("diesel", 0.069, 0.5426), f("uhr1", -0.158, 0.781, 0.0105), f("uhr2", 0.217, 0.783, 0.0105)]


def tank(mb, M):
    """Tankstirn auf der linken Seite: zwei Tankuhren im Schraubflansch, Steckdosen des Grenzwertgebers mit
    Wellschläuchen, zwei Schraubdeckel in der Schräge."""
    B, zk, zu = TANK_B, 0.518, 0.375; y = _TY; T, D = M["trog_dunkel"], M["schraube"]; T = M["tank"]; R = bau.frame_from_axis([0, 1.0, 0])
    stirn = rrect(-B / 2, zk - 0.2, B / 2, 0.890, 0.062, 8).intersection(box(-9, zk, 9, 9)); bau.extrude_2d(mb, T, stirn, 0.50, bau.plane_map((_tx(0), y - 0.50, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), caps=True)
    _quer(mb, T, [(y, zk + 0.001), (y - 0.105, zu), (0.36, zu), (0.36, zk + 0.001)], _tx(B / 2), _tx(-B / 2))
    for d, z in ((-0.158, 0.781), (0.217, 0.783)):
        add_lathe(mb, M["messing"], [(0.029, 0.006), (0.031, 0.013), (0.036, 0.013), (0.038, 0.009), (0.052, 0.008), (0.0535, 0.0)], 32, mat4(R, (_tx(d), y, z)))
        for k in range(8): a = math.radians(22.5 + 45 * k); add_lathe(mb, D, [(0.0, 0.0045), (0.0035, 0.0045), (0.0046, 0.003), (0.0046, 0.0)], 8, mat4(R, (_tx(d) + 0.045 * math.cos(a), y + 0.008, z + 0.045 * math.sin(a))))
    add_box(mb, T, (0.240, 0.012, 0.092), (_tx(0.031), y + 0.004, 0.706), r=0.003)
    for d, b, xo in ((-0.032, 0.070, 0.045), (0.090, 0.084, -0.020)):          # Steckdosen mit Deckel, Scharnier, Schlauch
        add_box(mb, T, (b, 0.048, 0.084), (_tx(d), y + 0.028, 0.707), r=0.010); add_box(mb, M["messing"], (b * 0.86, 0.006, 0.070), (_tx(d), y + 0.052, 0.707), r=0.003); cylinder(mb, D, (_tx(d) - b * 0.32, y + 0.046, 0.655), (_tx(d) + b * 0.32, y + 0.046, 0.655), 0.0075, 10)
        for q in (-1, 1): add_box(mb, D, (0.010, 0.020, 0.030), (_tx(d) + q * b * 0.36, y + 0.036, 0.655), r=0.002); add_lathe(mb, D, [(0.0, 0.004), (0.005, 0.004), (0.006, 0.0)], 8, mat4(R, (_tx(d) + q * (b / 2 + 0.010), y + 0.010, 0.722)))
        cylinder(mb, D, (_tx(d), y + 0.026, 0.745), (_tx(d), y + 0.026, 0.790), 0.0115, 14); P = fillet_path([(_tx(d), y + 0.026, 0.785), (_tx(d), y + 0.028, 0.850), (_tx(d + xo), y - 0.010, 0.925)], 0.05, 8); tube(mb, M["gummi"], P, 0.0095, 12)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        for t in np.arange(0.004, L[-1] - 0.004, 0.008): c = np.array([np.interp(t, L, P[:, k]) for k in range(3)]); e = np.array([np.interp(t + 0.002, L, P[:, k]) for k in range(3)]) - c; add_lathe(mb, M["gummi"], [(0.0095, -0.002), (0.0116, 0.0), (0.0095, 0.002)], 12, mat4(bau.frame_from_axis(e), c))
    n = np.array([0, zk - zu, -0.105]); n /= np.linalg.norm(n); F = bau.frame_from_axis(n)          # Deckel in der Schräge
    for d in (-0.142, 0.182):
        c = np.array([_tx(d), y - 0.0575, 0.4385]); add_lathe(mb, T, [(0.0, 0.020), (0.081, 0.020), (0.085, 0.016), (0.085, 0.0)], 32, mat4(F, c))
        for k in range(6): a = math.radians(90 + 60 * k); add_lathe(mb, D, [(0.0, 0.009), (0.0075, 0.009), (0.0085, 0.007), (0.0085, 0.0)], 6, mat4(F, c + F @ np.array([0.069 * math.cos(a), 0.069 * math.sin(a), 0.020])), smooth=False)


def kuehler(mb, M, side):
    """Kühler mit waagerechten Lamellen im hellen Rahmen."""
    x = MA.x; a, b = x(13.32), x(15.38); y = 1.300; z0, z1 = 0.355, 0.872; R = M["trog"]; add_box(mb, M["schwarz"], (b - a - 0.04, 0.30, z1 - z0 - 0.02), ((a + b) / 2, side * (y - 0.19), (z0 + z1) / 2))
    for z, h in ((z0 + 0.018, 0.036), (z1 - 0.012, 0.024)): add_box(mb, R, (b - a, 0.075, h), ((a + b) / 2, side * (y - 0.020), z), r=0.005)
    for q in (a + 0.018, b - 0.018): add_box(mb, R, (0.036, 0.075, z1 - z0), (q, side * (y - 0.020), (z0 + z1) / 2), r=0.005)
    for z in np.arange(z0 + 0.050, z1 - 0.030, 0.0185): add_box(mb, M["lamelle"], (b - a - 0.070, 0.034, 0.0035), ((a + b) / 2, side * (y - 0.026), z), rot=rot_x(side * 0.45))
    cylinder(mb, M["stahl"], (a - 0.09, side * 1.18, 0.40), (a - 0.09, side * 1.18, 0.88), 0.045, 16); cylinder(mb, M["stahl"], (b + 0.09, side * 1.18, 0.62), (b + 0.09, side * 1.25, 0.62), 0.042, 18)


def ansaugung(mb, M, side):
    """Ansauggeräuschdämpfer vor dem Kühler: gewellter Trichter und Faltenschlauch."""
    x = MA.x; y = side * 1.02; prof = [(0.12, -0.34)]
    for k in range(7): z = -0.30 + k * 0.085; r = 0.235 - 0.012 * abs(k - 3); prof += [(r - 0.022, z), (r, z + 0.022), (r, z + 0.050), (r - 0.022, z + 0.070)]
    prof += [(0.12, 0.32), (0.0, 0.32)]; T = mat4(rot_y(math.radians(90)) @ rot_x(side * math.radians(16)), (x(16.38), y, 0.625)); add_lathe(mb, M["trichter"], prof[::-1], 28, T)
    tube(mb, M["gummi"], fillet_path([(x(16.75), side * 1.12, 0.86), (x(16.86), side * 1.16, 0.66), (x(16.80), side * 1.12, 0.46), (x(16.45), side * 1.00, 0.40)], 0.10, 6), 0.052, 14)
    add_box(mb, M["gelb"], (0.055, 0.010, 0.060), (x(17.02), side * 1.17, 0.79)); add_box(mb, M["gelb"], (0.055, 0.010, 0.085), (x(17.10), side * 1.17, 0.61)); add_box(mb, M["trog_dunkel"], (0.16, 0.10, 0.44), (x(17.06), side * 1.11, 0.68), r=0.01)


def motor(mb, M):
    """Liegender Dieselmotor mit Strömungsgetriebe in der Wagenmitte, Tragrahmen, Gelenkwelle zum inneren Drehgestell."""
    x = MA.x; E, H = M["motor"], M["drehgestell_grau"]
    add_box(mb, E, (1.75, 1.35, 0.50), (x(13.75), -0.05, 0.68), r=0.06); add_box(mb, E, (1.70, 0.40, 0.22), (x(13.75), 0.75, 0.80), r=0.05)
    for k in range(6): add_box(mb, H, (0.23, 0.26, 0.14), (x(13.05 + 0.28 * k), -0.82, 0.74), r=0.03)
    add_box(mb, E, (1.60, 0.95, 0.14), (x(13.75), -0.05, 0.40), r=0.05); add_lathe(mb, H, [(0.0, 0.40), (0.30, 0.40), (0.42, 0.30), (0.46, 0.0), (0.0, 0.0)], 32, mat4(rot_y(-math.pi / 2), (x(12.86), 0, 0.68))); add_box(mb, H, (0.95, 0.80, 0.56), (x(12.05), 0.0, 0.66), r=0.09)
    for y in (-0.60, 0.60): add_box(mb, M["drehgestell"], (6.4, 0.10, 0.14), (x(13.9), y * 1.25, 0.97), r=0.01)
    for s in (11.6, 12.9, 14.7, 16.2): add_box(mb, M["drehgestell"], (0.09, 1.9, 0.12), (x(s), 0, 0.985), r=0.01)
    p0, p1 = np.array([x(11.58), 0.0, 0.60]), np.array([x(MA.S_DZ[0]) + 1.62, 0.0, 0.455]); cylinder(mb, M["stahl"], p0, p1, 0.062, 20)
    for p in (p0, p1): add_lathe(mb, H, [(0.0, 0.05), (0.105, 0.05), (0.105, 0.02), (0.075, 0.0), (0.075, -0.09)], 18, mat4(bau.frame_from_axis(p0 - p1), p))
    cylinder(mb, M["trog_dunkel"], (x(15.0), 0.35, 0.62), (x(16.9), 0.35, 0.62), 0.24, 24)          # Lichtmaschine / Klimaverdichter
    for y, z, r in ((0.95, 0.93, 0.026), (0.87, 0.93, 0.020), (-0.95, 0.93, 0.026), (-0.88, 0.94, 0.018)): cylinder(mb, H, (x(4.9), y, z), (x(17.2), y, z), r, 8)


def rechts(mb, M):
    """Rechte Seite: rundes Schalldämpfergehäuse, Behälter und Batteriekasten."""
    x = MA.x; s = -1; p = [(s * 1.300, 0.90), (s * 1.300, 0.62), (s * 1.255, 0.50), (s * 1.15, 0.41), (s * 1.00, 0.38), (s * 0.60, 0.38), (s * 0.60, 0.90)]; _quer(mb, M["trog"], p, x(11.25), x(12.25)); add_box(mb, M["trog"], (0.02, 0.76, 0.03), (x(11.75), s * 0.96, 0.375)); add_box(mb, M["fuge"], (1.0, 0.004, 0.008), (x(11.75), s * 1.301, 0.665))
    for q in (11.36, 12.14): add_box(mb, M["trog_dunkel"], (0.035, 0.010, 0.24), (x(q), s * 1.303, 0.76), r=0.004)
    cylinder(mb, M["auspuff"], (x(13.0), s * 1.02, 0.63), (x(15.5), s * 1.02, 0.63), 0.215, 28)
    for q in (13.35, 14.25, 15.15): cylinder(mb, M["trog_dunkel"], (x(q) - 0.02, s * 1.02, 0.63), (x(q) + 0.02, s * 1.02, 0.63), 0.223, 28)
    tube(mb, M["auspuff"], fillet_path([(x(13.05), s * 1.02, 0.63), (x(12.72), s * 0.98, 0.63), (x(12.60), s * 0.80, 0.74)], 0.12, 6), 0.075, 16); tube(mb, M["auspuff"], fillet_path([(x(15.45), s * 1.02, 0.63), (x(15.82), s * 1.02, 0.66), (x(15.90), s * 1.02, 1.0)], 0.12, 6), 0.075, 16)
    for q, r in ((16.25, 0.15), (16.62, 0.15)): cylinder(mb, M["trog_dunkel"], (x(q), s * 0.72, 0.64), (x(q), s * 1.20, 0.64), r, 22)
    add_box(mb, M["trog_dunkel"], (0.16, 0.10, 0.44), (x(17.06), s * 1.11, 0.68), r=0.01); add_box(mb, M["gelb"], (0.055, 0.010, 0.060), (x(17.02), s * 1.17, 0.79)); add_box(mb, M["gelb"], (0.055, 0.010, 0.085), (x(17.10), s * 1.17, 0.61))


def tritt(mb, M, side):
    """Trittstufe unter der vorderen Tür."""
    x = MA.x; a, b = x(17.62), x(18.92); add_box(mb, M["riffelblech"], (b - a, 0.26, 0.026), ((a + b) / 2, side * 1.165, 0.362), r=0.005); add_box(mb, M["trog_dunkel"], (b - a, 0.018, 0.150), ((a + b) / 2, side * 1.045, 0.430)); add_box(mb, M["gelb"], (b - a - 0.04, 0.022, 0.006), ((a + b) / 2, side * 1.283, 0.3765))
    for q in (a + 0.012, b - 0.012): bau.extrude_2d(mb, M["trog_dunkel"], Polygon([(side * 1.29, 0.352), (side * 1.29, 0.385), (side * 1.31, 0.525), (side * 1.02, 0.60), (side * 1.02, 0.352)]), 0.012, bau.plane_map((q - 0.006, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))


def boden(mb, M):
    """Unterseite des Wagenbodens zwischen den Seitenwänden mit Querträgern, über den Drehgestellen höher."""
    a, b = MA.x(MA.S_ENDE) + 0.03, MA.x(22.2); D = M["drehgestell"]
    troege = [(17.505, 18.70), (0.385, 1.58)]; g = box(a, -1.36, b, 1.36)          # Einstiegsstufen, siehe innen612.treppe
    for t0, t1 in troege: g = g.difference(box(MA.x(t0), 0.81, MA.x(t1), 2)).difference(box(MA.x(t0), -2, MA.x(t1), -0.81))
    P, T = bau.triangulate_2d(g); mb.add(np.column_stack([P, np.full(len(P), 1.075)]), T.tolist(), D, flip_to=np.tile([0, 0, -1.0], (len(P), 1)))
    for s in np.arange(1.0, 22.0, 1.25):
        if min(abs(s - q) for q in MA.S_DZ) > 0.4: add_box(mb, D, (0.06, 1.60 if any(p - 0.05 < s < q + 0.05 for p, q in troege) else 2.66, 0.055), (MA.x(s), 0, 1.050))
    for q in MA.S_DZ: add_box(mb, D, (0.62, 1.9, 0.09), (MA.x(q), 0, 1.035), r=0.01)


def baue_unterflur(mb, M, wg):
    boden(mb, M); motor(mb, M)
    trog(mb, M, 1, (9.2,) if wg.name == "A" else (8.9,), (7.245, 7.855)); trog(mb, M, -1, (6.9, 8.7)); tank(mb, M); kuehler(mb, M, 1); ansaugung(mb, M, 1); rechts(mb, M)
    _quer(mb, M["trog_dunkel"], [(1.26, 0.90), (1.26, 0.44), (0.80, 0.40), (0.80, 0.90)], MA.x(11.2), MA.x(12.85)); cylinder(mb, M["trog_dunkel"], (MA.x(12.95), 1.12, 0.60), (MA.x(13.15), 1.12, 0.60), 0.17, 22)
    for s in (1, -1): tritt(mb, M, s)
