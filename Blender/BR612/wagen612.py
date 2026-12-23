"""Wagenkästen der BR 612: Seitenwände mit Fenstern und Türöffnungen, Dach, Wagenende, Türen (eigene Objekte),
Wagenübergang. Wagenlokale Koordinaten (Ursprung Mitte zwischen den Drehzapfen, Führerstand bei +x)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union

import bau
from bau import MeshBuilder, add_box, add_lathe, mat4, rrect, set_frame
import masse612 as MA
import flaechen612 as FL
from flaechen612 import laibung
from wagen import region, rand_innen

X_H = MA.x(MA.S_ENDE)                      # hinteres Kastenende
X_V = MA.x(MA.S_KOPF)                      # Naht zum Kopf
GB = np.unique(np.concatenate([np.arange(0.4, 1.9, 0.12), [1.90, 1.94, 1.965, 1.99, 2.015, 2.04, 2.08], np.arange(2.2, 3.5, 0.12), [3.33, 3.39, 3.42]]))


def fenster_polygon(s):
    c = MA.x(s); return rrect(c - MA.FENSTER_B / 2, MA.FENSTER_U, c + MA.FENSTER_B / 2, MA.FENSTER_O, MA.FENSTER_R, n=6)


def _ecke(x0, z0, x1, z1, r):
    """Rechteck, nur die obere Ecke auf der Fensterseite (+x) gerundet."""
    return box(x0, z0, x1, z1).difference(box(x1 - r, z1 - r, x1 + 1, z1 + 1)).union(Point(x1 - r, z1 - r).buffer(r, quad_segs=8)).buffer(0)


def tuer_polygon(s):
    """Türöffnung in der Wand."""
    c = MA.x(s); return _ecke(c - MA.TUER_B / 2, MA.TUER_U, c + MA.TUER_B / 2, MA.TUER_O, 0.075)


def blatt_polygon(s):
    """Türblatt: ringsum schwarze Dichtung, an der Fensterseite 28 mm, oben 16 mm breit (Foto 612 122)."""
    c = MA.x(s); return _ecke(c - MA.TUER_B / 2 + 0.005, MA.TUER_U + 0.006, c + MA.TUER_B / 2 - 0.028, MA.TUER_O - 0.016, 0.052)


def leiste_polygon(s):
    """Schwarze Schließkantenleiste auf der zum Übergang bzw. zur Wagenmitte zeigenden Seite der Tür."""
    c = MA.x(s) - MA.TUER_B / 2; return box(c - MA.TUER_LEISTE, MA.TUER_U, c, MA.TUER_O)


def umriss():
    p = [(X_V, MA.Z_TRAUF), (X_V, float(np.interp(MA.S_KOPF, [22.34, 22.44], [0.868, 0.855])))] + [(MA.x(s), z) for s, z in MA.UNTERKANTE if s < MA.S_KOPF] + [(X_H, MA.Z_TRAUF)]
    return Polygon(p).buffer(0)


def seitenwand(mbs, wg, M, side):
    S = FL.Seite(side); mb, gl = mbs["kasten"], mbs["glas"]; x = MA.x; U = umriss(); fen = [fenster_polygon(s) for s in wg.fenster(side)]; tue = [tuer_polygon(s) for s in (MA.S_TUER_V, MA.S_TUER_E)]; lei = [leiste_polygon(s) for s in (MA.S_TUER_V, MA.S_TUER_E)]
    ga = np.arange(X_H, X_V + 0.5, 0.5); wand = U.difference(unary_union(fen + tue + lei + mulden(wg, side)))
    # Lackflächen in Vorrangreihenfolge
    zs = np.array([[X_H - 1, MA.Z_ROT_U], [x(20.0), MA.Z_ROT_U], [X_V + 0.2, 1.147]]); zb = np.array([[X_H - 1, 0.880], [x(18.6), 0.876], [X_V + 0.2, 0.869]])
    unter = lambda k: Polygon([tuple(q) for q in k] + [(k[-1][0], -1), (k[0][0], -1)])
    teile = [(unter(zb), M["schuerze"]), (unter(zs), M["band"])]
    if wg.name == "A": teile.append((box(x(MA.S_GELB[0]), MA.STREIFEN[0], X_V + 1, MA.STREIFEN[1]), M["gelb_klasse"]))
    teile.append((box(X_H - 1, MA.STREIFEN[0], X_V + 1, MA.STREIFEN[1]), M["streifen"])); rest = wand
    for g, mat in teile: region(mb, S, rest.intersection(g), mat, ga, GB); rest = rest.difference(g)
    region(mb, S, rest, M["lack"], ga, GB)
    for f, s in zip(fen, wg.fenster(side)): _fenster(mb, gl, M, S, f, s, s in MA.KIPP[(wg.name, side)])
    for t, l, s in zip(tue, lei, (MA.S_TUER_V, MA.S_TUER_E)):
        laibung(mb, S, t.union(l), 0.10, M["tuer_rahmen"], step=0.10); region(mb, S, t.difference(blatt_polygon(s).buffer(-0.006)), M["gummi"], ga, GB, off=-0.012); _leiste(mb, M, side, s)
        # Regenrinne über der Tür, darüber
        a, b = x(s) - 0.74, x(s) + 0.74; bau.tube(mb, M["lack"], S.place(np.linspace(a, b, 16), np.full(16, 3.555), 0.008), 0.011, 8)
    # Unterkante und hintere Stirnkante: 45 mm nach innen umgekantet
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(U, 1.0).exterior.coords), 0.25); n = len(c); a = S.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 1] -= side * 0.045; F, W = [], np.zeros((2 * n, 3))
    for i in range(n):
        j = (i + 1) % n
        if c[i, 1] > 3.44 and c[j, 1] > 3.44 or c[i, 0] > X_V - 1e-6 and c[j, 0] > X_V - 1e-6: continue
        d = c[j] - c[i]; w = np.array([d[1], 0, -d[0]]); F.append((i, j, n + j, n + i))
        for k in (i, j, n + i, n + j): W[k] += w
    mb.add(np.concatenate([a, b]), F, M["schuerze"], flip_to=W)
    _wandteile(mbs, wg, M, S, side)


def _fenster(mb, gl, M, S, f, s, kipp):
    """Fenster: schwarzer Gummirahmen leicht erhaben, Glas 6 mm zurück, ggf. Kippflügel mit Querholm."""
    ga, gb = np.arange(-12, 12, 0.25), GB; r = MA.FENSTER_RAHMEN; i = f.buffer(-r, join_style=1); region(mb, S, f.difference(i), M["rahmen"], ga, gb, off=0.004); laibung(mb, S, f.buffer(0.001), 0.006, M["rahmen"], step=0.05, off0=0.004)
    glas = i
    if kipp:
        z = MA.KIPP_Z; holm = i.intersection(box(-99, z - 0.018, 99, z + 0.030)); glas = i.difference(holm); region(mb, S, holm, M["rahmen"], ga, gb, off=0.003); ob = i.intersection(box(-99, z + 0.030, 99, 9)); fr = rand_innen(ob, 0.018); region(mb, S, fr, M["rahmen"], ga, gb, off=0.001); glas = glas.difference(fr)
    laibung(mb, S, f.difference(glas).buffer(0).union(f).difference(glas) if False else glas, 0.012, M["rahmen"], step=0.05, off0=0.003); region(gl, S, glas, M["glas_612"], ga, gb, off=-0.006)
    # Fensterlaibung innen (Wandstärke)
    laibung(mb, S, f, 0.085, M["rahmen_innen"], step=0.05, off0=-0.010)


def _leiste(mb, M, side, s):
    """Schwarze senkrechte Gummileiste neben der Tür, zweimal gekehlt."""
    S = FL.Seite(side); c = MA.x(s) - MA.TUER_B / 2 - MA.TUER_LEISTE; zs = np.concatenate([np.arange(MA.TUER_U + 0.002, 1.9, 0.10), [1.94, 1.99, 2.04], np.arange(2.12, MA.TUER_O, 0.10), [MA.TUER_O - 0.002]]); prof = [(0.0, -0.012), (0.006, 0.004), (0.030, 0.006), (0.040, -0.010), (0.050, 0.002), (0.078, 0.003), (0.088, -0.016), (MA.TUER_LEISTE, -0.016)]
    P = np.stack([S.place(np.full(len(zs), c + a), zs, o) for a, o in prof], 1); k = len(prof); F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(zs) - 1) for j in range(k - 1)]; mb.add(P.reshape(-1, 3), F, M["gummi"], flip_to=np.tile([0, float(side), 0], (len(zs) * k, 1)))


# ------------------------------------------------------------------ Mulden, Anzeigen, Türtaster
def mulden(wg, side):
    """Öffnungen in der Wand: Lüftungsfeld und Absperrhahnmulde hinter der vorderen Tür, Zugzielanzeige unter Fenster W9."""
    x = MA.x; out = []
    if side > 0: out.append(rrect(x(16.555), 2.175, x(17.205), 2.625, 0.02))
    out.append(rrect(x(16.62), 1.325, x(17.17), 1.595, 0.012))
    if wg.name == "A": out.append(rrect(x(2.36), 1.735, x(3.54), 1.880, 0.03))
    return out


def _wandteile(mbs, wg, M, S, side):
    mb = mbs["kasten"]; x = MA.x; ga, gb = np.arange(-12, 12, 0.25), GB; mu = mulden(wg, side); k = 0; Sx = np.array([1.0, 0, 0])
    if side > 0:
        g = mu[0]; k = 1; laibung(mb, S, g, 0.03, M["lack"], step=0.1); region(mb, S, g, M["fuge_rot"], ga, gb, off=-0.03); a, b = x(16.555) + 0.03, x(17.205) - 0.03          # Lamellen
        for z in np.arange(2.205, 2.61, 0.036): p = S.place(np.array([(a + b) / 2]), np.array([z]), -0.008)[0]; add_box(mb, M["lack"], (b - a, 0.022, 0.006), p, rot=bau.rot_x(side * math.radians(-38)))
        region(mb, S, g.difference(g.buffer(-0.03, join_style=2)), M["lack"], ga, gb, off=0.002)
    g = mu[k]; laibung(mb, S, g, 0.06, M["mulde_rot"], step=0.1); region(mb, S, g, M["mulde_rot"], ga, gb, off=-0.06)          # Mulde mit rot-weißem Griff
    p = S.place(np.array([x(16.83)]), np.array([1.46]), -0.030)[0]; R = bau.rot_y(math.radians(38 if side > 0 else -38)); add_box(mb, M["griff_rot"], (0.026, 0.018, 0.27), p, r=0.007, rot=R); add_box(mb, M["weiss"], (0.0265, 0.0185, 0.05), p, r=0.007, rot=R)
    add_lathe(mb, M["schraube"], [(0.0, 0.03), (0.022, 0.028), (0.024, 0.0)], 16, mat4(bau.frame_from_axis([0, side, 0]), S.place(np.array([x(17.00)]), np.array([1.40]), -0.058)[0]))
    if wg.name == "A":
        g = mu[k + 1]; laibung(mb, S, g, 0.030, M["rahmen"], step=0.05); region(mb, S, g.buffer(0.002), M["schwarz_glanz"], ga, gb, off=-0.028); region(mb, S, rrect(x(2.315), 1.655, x(3.635), 1.945, 0.09).difference(rrect(x(2.315), 1.655, x(3.635), 1.945, 0.09).buffer(-0.006)), M["fuge_rot"], ga, gb, off=0.0012)
        for sx in (2.62, 3.28): add_lathe(mb, M["schraube"], [(0.0, 0.004), (0.009, 0.003), (0.011, 0.0)], 10, mat4(bau.frame_from_axis([0, side, 0]), S.place(np.array([x(sx)]), np.array([1.700]), 0.0)[0]))
    # Signalleuchte im Streifen (Tür- und Störmelder)
    p = S.place(np.array([x(20.08)]), np.array([3.255]), 0.0)[0]; add_box(mb, M["rahmen"], (0.030, 0.034, 0.130), p, r=0.008); add_box(mbs["licht_tuersignal"], M["licht_tuersignal_glas"], (0.022, 0.044, 0.105), p, r=0.008)
    for s in (MA.S_TUER_V, MA.S_TUER_E): _bedienfeld(mbs, M, S, side, s)


def _bedienfeld(mbs, M, S, side, s):
    """Neben der Schließkante: grüner Türtaster; an der Endtür zusätzlich Griffleisten und gelber Nothandgriff."""
    mb = mbs["kasten"]; xc = MA.x(s) - MA.TUER_B / 2 - MA.TUER_LEISTE - 0.085; n = S.normal(np.array([xc]), np.array([1.60]))[0]; at = lambda z, o=0.0: S.place(np.array([xc]), np.array([z]), o)[0]
    T = mat4(bau.frame_from_axis(n), at(1.615)); add_lathe(mb, M["taster_gruen"], [(0.0, 0.012), (0.034, 0.012), (0.037, 0.008), (0.048, 0.007), (0.051, 0.0)], 28, T); add_lathe(mbs["licht_taster"], M["licht_taster"], [(0.036, 0.0095), (0.046, 0.0085)], 28, T, smooth=False)
    for d in (-1, 1): bau.tube(mb, M["weiss"], np.array([at(1.615, 0.0135) + bau.frame_from_axis(n) @ np.array([0, 0, 0]) + np.array([d * 0.007, 0, 0.011]), at(1.615, 0.0135) + np.array([d * 0.018, 0, 0.0]), at(1.615, 0.0135) + np.array([d * 0.007, 0, -0.011])]), 0.0016, 5)
    if s == MA.S_TUER_E:
        for z0, z1 in ((1.690, 2.225), (0.900, 1.300)):
            for z in np.arange(z0, z1, 0.0135): add_box(mb, M["rahmen"], (0.036, 0.007, 0.0065), S.place(np.array([xc]), np.array([z]), 0.002)[0])
            region(mb, S, rrect(xc - 0.021, z0 - 0.012, xc + 0.021, z1 + 0.006, 0.02), M["gummi"], np.array([]), GB, off=0.0012)
        add_box(mb, M["streifen"], (0.112, 0.014, 0.215), at(1.448, 0.002), r=0.006); add_box(mb, M["gelb"], (0.082, 0.026, 0.150), at(1.462, 0.012), r=0.010)
        for a in (-0.047, 0.047):
            for b in (-0.095, 0.095): add_lathe(mb, M["schraube"], [(0.0, 0.003), (0.005, 0.002), (0.006, 0.0)], 8, mat4(bau.frame_from_axis(n), at(1.448 + b, 0.009) + np.array([a, 0, 0])))


# ------------------------------------------------------------------ Dach
def dach(mbs, M):
    D = FL.Dach(); mb = mbs["kasten"]; cg = float(D.c_von_y(np.array([MA.Y_DACHGRAU]))[0]); cm = D.c_max; ga = np.append(np.arange(X_H, X_V, 0.75), X_V); gb = np.concatenate([np.linspace(-cm, -cg, 9), np.linspace(-cg, cg, 19)[1:-1], np.linspace(cg, cm, 9)])
    region(mb, D, box(X_H, -cg, X_V, cg), M["dach"], ga, gb)
    for s in (-1, 1): region(mb, D, box(X_H, min(s * cg, s * cm), X_V, max(s * cg, s * cm)), M["lack"], ga, gb)
    # Rinne in der Fuge zwischen Seitenwand und Dach
    for s in (-1, 1): p = FL.Seite(s).place(np.linspace(X_H, X_V, 30), np.full(30, MA.Z_TRAUF), 0.001); bau.tube(mb, M["fuge_rot"], p, 0.0032, 6)
    # flache Sicken: zwei Längsfugen neben der Dachmitte
    for y in (-0.42, 0.42): c = float(D.c_von_y(np.array([y]))[0]); region(mb, D, box(X_H + 0.05, c - 0.004, X_V - 0.5, c + 0.004), M["dach_fuge"], ga, np.array([]), off=0.0012)


# ------------------------------------------------------------------ Wagenende und Übergang
def ende(mbs, M):
    """Stirnwand am Übergang mit Rahmen des Faltenbalgs."""
    mb = mbs["kasten"]; m = FL.PZ >= 0.52; half = np.stack([FL.PY[m], FL.PZ[m]], 1)[::4]; half = np.vstack([half, [0.0, FL.PZ[-1]]]); full = Polygon(np.vstack([half, half[::-1] * [-1, 1]])).buffer(0)
    tuer = rrect(-0.62, 1.20, 0.62, 3.26, 0.10); P, T = bau.triangulate_2d(full.buffer(-0.02).difference(tuer)); mb.add(np.column_stack([np.full(len(P), X_H + 0.02), P]), T.tolist(), M["stirnwand"], flip_to=np.tile([-1.0, 0, 0], (len(P), 1)))
    c = np.asarray(shapely.geometry.polygon.orient(full, 1.0).exterior.coords)[:-1]; i = np.asarray([np.asarray(full.buffer(-0.02).exterior.interpolate(full.buffer(-0.02).exterior.project(Point(q))).coords[0]) for q in c]); n = len(c)
    mb.add(np.concatenate([np.column_stack([np.full(n, X_H), c]), np.column_stack([np.full(n, X_H + 0.02), i])]), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], M["stirnwand"], flip_to=np.tile([-1.0, 0, 0], (2 * n, 1)))


def uebergang(M):
    """Übergang zwischen den Wagen (zugfest, Mitte bei x = 0): innen Faltenbalg, außen Hülle in Wagenfarbe."""
    mb = MeshBuilder(); L = 2 * MA.S_ENDE; n = 7
    # Faltenbalg (sieben Falten), umlaufend
    prof = []
    for k in range(n):
        for a in np.linspace(0, math.pi, 7)[:-1]: prof.append((-L / 2 + L * (k + a / math.pi) / n, 0.055 * math.sin(a)))
    prof.append((L / 2, 0.0)); ring = bau.densify_ring(np.asarray(rrect(-0.86, 1.10, 0.86, 3.32, 0.16, 6).exterior.coords), 0.18); m = len(ring); ctr = np.array([0.0, 2.21]); u = np.gradient(np.vstack([ring[-1:], ring, ring[:1]]), axis=0)[1:-1]; nn = np.stack([u[:, 1], -u[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= np.sign(((ring - ctr) * nn).sum(1))[:, None]
    P = np.array([np.column_stack([np.full(m, x), ring + nn * h]) for x, h in prof]); k = len(prof); F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(k - 1) for j in range(m)]; mb.add(P.reshape(-1, 3), F, M["balg"], flip_to=np.tile(np.column_stack([np.zeros(m), nn]), (k, 1)))
    # äußere Hülle: 6 cm hinter der Wagenaußenhaut, Zonen wie am Wagen
    huelle = MeshBuilder(); z = FL.PZ; o = 0.055; sel = z >= 0.62; py, pz = FL.PY[sel], FL.PZ[sel]; t = np.stack([np.gradient(py), np.gradient(pz)], 1); t /= np.linalg.norm(t, axis=1, keepdims=True); hn = np.stack([t[:, 1], -t[:, 0]], 1); hy, hz = py - hn[:, 0] * o, pz - hn[:, 1] * o
    xs = np.linspace(-L / 2 + 0.005, L / 2 - 0.005, 7); woelb = 0.018 * np.cos(np.linspace(-math.pi / 2, math.pi / 2, 7))
    zonen = [(0.6, MA.Z_BAND_U, "wulst_dunkel"), (MA.Z_BAND_U, MA.Z_ROT_U, "wulst_hell"), (MA.Z_ROT_U, MA.STREIFEN[0], "wulst_rot"), (MA.STREIFEN[0], MA.STREIFEN[1], "wulst_hell"), (MA.STREIFEN[1], 9, "wulst_rot")]
    for z0, z1, mat in zonen:
        q = np.nonzero((hz >= z0) & (hz <= z1))[0]
        if len(q) < 2: continue
        q = np.unique(np.concatenate([[max(q[0] - 1, 0)], q[::5], [q[-1]]]))
        for sg in (-1, 1):
            G = np.array([np.column_stack([np.full(len(q), x), sg * (hy[q] + hn[q, 0] * w), hz[q] + hn[q, 1] * w]) for x, w in zip(xs, woelb)]); a, b = G.shape[:2]; F = [(i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j) for i in range(a - 1) for j in range(b - 1)]; N = np.tile(np.column_stack([np.zeros(b), sg * hn[q, 0], hn[q, 1]]), (a, 1)); huelle.add(G.reshape(-1, 3), F, M[mat], normals=N, flip_to=N)
    # Leitungen und Kuppelstange unten
    for y in (-0.62, 0.62): bau.tube(mb, M["gummi"], bau.fillet_path([(-L / 2, y, 0.80), (-L / 2 + 0.05, y, 0.55), (0.0, y * 0.98, 0.40), (L / 2 - 0.05, y, 0.55), (L / 2, y, 0.80)], 0.12), 0.030, 10)
    for y in (-0.42, 0.42): bau.tube(mb, M["gummi"], bau.fillet_path([(-L / 2, y, 0.86), (-L / 2 + 0.05, y, 0.66), (0.0, y, 0.55), (L / 2 - 0.05, y, 0.66), (L / 2, y, 0.86)], 0.10), 0.017, 8)
    bau.cylinder(mb, M["kupplung"], (-0.9, 0, 0.95), (0.9, 0, 0.95), 0.07, 16); add_box(mb, M["kupplung"], (0.30, 0.26, 0.22), (0, 0, 0.95), r=0.03)
    # Übergangsbrücke innen
    add_box(mb, M["riffelblech"], (L + 0.30, 1.10, 0.02), (0, 0, MA.Z_BODEN + 0.012), r=0.004)
    return mb, huelle


# ------------------------------------------------------------------ Türen
def tuer(M, s, side):
    """Ein Türblatt (Schwenkschiebetür) in Wagenkoordinaten: außen lichtgrau, unten dunkelgrau, großes Fenster."""
    S = FL.Seite(side); mb = MeshBuilder(); c = MA.x(s); vorn = s == MA.S_TUER_V; b, z0, z1 = MA.TUER_FEN_V if vorn else MA.TUER_FEN_E; g = blatt_polygon(s); f = rrect(c - b / 2, z0, c + b / 2, z1, 0.085, n=6); ga = np.arange(c - 0.6, c + 0.61, 0.2); zu = 0.885 if vorn else 0.905
    blatt = g.difference(f); region(mb, S, blatt.intersection(box(-99, zu, 99, 9)), M["tuer"], ga, GB); region(mb, S, blatt.intersection(box(-99, 0, 99, zu)), M["schuerze"], ga, GB); region(mb, S, blatt, M["tuer_innenseite"], ga, GB, off=-0.045, innen=True); laibung(mb, S, Polygon(g.exterior), 0.045, M["gummi"], step=0.12)
    r = 0.040; i = f.buffer(-r, join_style=1); region(mb, S, f.difference(i), M["rahmen"], ga, GB, off=0.005); laibung(mb, S, f.buffer(0.001), 0.007, M["rahmen"], step=0.05, off0=0.005); laibung(mb, S, i, 0.05, M["rahmen"], step=0.05, off0=0.004); region(mb, S, i, M["glas_612"], ga, GB, off=-0.008); region(mb, S, f.difference(i), M["rahmen"], ga, GB, off=-0.047, innen=True)
    n = S.normal(np.array([c]), np.array([1.4]))[0]; at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]; xs = c - MA.TUER_B / 2          # Schließkante
    m = rrect(xs + 0.030, 1.300, xs + 0.120, 1.445, 0.012); region(mb, S, m.difference(m.buffer(-0.010)), M["tuer_kante"], ga, GB, off=0.0025); region(mb, S, rrect(xs + 0.055, 1.325, xs + 0.095, 1.420, 0.012), M["fuge"], ga, GB, off=0.0015); add_box(mb, M["tuer"], (0.014, 0.010, 0.080), at(xs + 0.075, 1.372, 0.004), r=0.004)
    add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.004), (0.010, 0.005), (0.013, 0.004), (0.022, 0.003), (0.023, 0.0)], 18, mat4(bau.frame_from_axis(n), at(c + 0.36, 1.175)))
    # Innenseite: Griffstange und Taster
    bau.tube(mb, M["griff_innen"], bau.fillet_path([at(xs + 0.10, 1.95, -0.045), at(xs + 0.10, 1.95, -0.10), at(xs + 0.10, 2.65, -0.10), at(xs + 0.10, 2.65, -0.045)], 0.03), 0.014, 8)
    return mb


def baue_tueren(M, name, parent, coll=None):
    out = []
    for side in (1, -1):
        for k, s in enumerate((MA.S_TUER_V, MA.S_TUER_E)):
            mb = tuer(M, s, side); c = np.array([MA.x(s), side * 1.40, 1.8]); mb.localize(c); ob = mb.build(f"{name}_Tuer{k + 1}_{'L' if side > 0 else 'R'}", coll, parent); set_frame(ob, c)
            ob["oeffnen_aus"] = [0.0, side * 0.075, 0.0]; ob["oeffnen_schieben"] = [0.80 if s == MA.S_TUER_E else 0.82, 0.0, 0.0]; out.append(ob)
    return out
