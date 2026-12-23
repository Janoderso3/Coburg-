"""Wagenkästen des Desiro HC: einstöckiger Endwagen und Doppelstock-Mittelwagen. Seitenwände mit Fenstern, Türöffnungen,
Anzeigen und Kleinteilen, Hochdach, Wagenenden mit Übergang, Türen als eigene Objekte. Koordinaten siehe massehc.py."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechenhc as FL
import bau
import massehc as MA
import kopfhc as KF
from bau import MeshBuilder, add_box, add_lathe, mat4, rrect, set_frame
from flaechenhc import laibung
from wagen import region, rand_innen

GB = np.array([0.7, 1.1, 1.7, 2.35, 2.60, 2.85, 3.0, 3.118, 3.249, 3.320, 3.401, 3.502, 3.607, 3.660, 3.714, 3.765, 3.816, 3.862, 3.907, 3.953, 3.998, 4.041, 4.084])
GA = np.array([])
KEIN = np.array([])


def fuge(pts, b=0.007): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


# ------------------------------------------------------------------ Umrisse in der Seitenansicht (x, z)
def umriss(w):
    if w.art == "end":
        u = [(MA.xe(a), b) for a, b in MA.UNTEN_EW if a > MA.X_KOPF]; x1 = MA.xe(MA.X_KOPF); z1 = float(np.interp(MA.X_KOPF, [q[0] for q in MA.UNTEN_EW], [q[1] for q in MA.UNTEN_EW])); return Polygon([(x1, MA.Z_SCHULTER), (x1, z1)] + u + [(MA.X_H, MA.Z_SCHULTER)]).buffer(0)
    u = [(MA.xm(a), b) for a, b in MA.UNTEN_MW]; return Polygon([(MA.X_ME, MA.Z_SCHULTER)] + u + [(-MA.X_ME, MA.Z_SCHULTER)]).buffer(0)


def fenster_polygon(q): return rrect(q[0], q[2], q[1], q[3], MA.F_RADIUS if q[3] - q[2] > 0.5 else 0.07, 6)


def tuer_polygon(t, w=0.0):
    """Türöffnung; w > 0: um w kleineres Türblatt. Ecken oben 0,09, unten 0,06 gerundet."""
    x0, x1 = t[0] + w, t[1] - w; z0, z1 = MA.TUER_U + w, MA.TUER_O - w; o = rrect(x0, z0, x1, z1, 0.09 - w, 5); u = rrect(x0, z0, x1, z1, 0.055 - w * 0.6, 5); m = (z0 + z1) / 2; return unary_union([o.intersection(box(x0 - 1, m, x1 + 1, z1 + 1)), u.intersection(box(x0 - 1, z0 - 1, x1 + 1, m + 0.001))]).buffer(0)


def _unter(k): return Polygon([tuple(q) for q in k] + [(k[-1][0], -1.0), (k[0][0], -1.0)]).buffer(0)


def kippfenster(w, side, q):
    """Fenster mit Klappflügel (nur BR 1462, Fotos 1462 031 und 1462 039)."""
    if w.typ != 1462 or q[3] - q[2] < 0.5 or q[2] > 3: return False
    a = (MA.X_V - q[1]) if w.art == "end" else (MA.X_ME - q[1]); return any(abs(a - v) < 0.05 for v in ((4.156, 11.035, 15.450, 16.124, 23.036) if w.art == "end" else (0.565, 8.239, 12.749, 22.527, 22.559)))


def farbflaechen(w):
    """Lackflächen in Vorrangreihenfolge (Fläche, Material)."""
    f = w.f; k = lambda P: [(f(a), b) for a, b in P]; L = 40.0; out = []
    s, b = (MA.SCHUERZE_EW, MA.BAND_EW) if w.art == "end" else (MA.SCHUERZE_MW, MA.BAND_MW); out += [(_unter(k(s)), "schuerze"), (_unter(k(b)), "band")]
    if w.erste: g = MA.GELB[w.typ]; out.append((box(f(g[1]), MA.STREIFEN[0], f(g[0]), MA.STREIFEN[1]), "gelb_klasse"))
    out.append((box(-L, MA.STREIFEN[0], L, MA.STREIFEN[1]), "streifen")); return out


def seitenwand(mbs, w, M, side):
    S = FL.Seite(side); mb, gl = mbs["kasten"], mbs["glas"]; U = umriss(w); f = w.f; fen = [fenster_polygon(q) for q in w.fenster(side)]; tue = [tuer_polygon(t) for t in w.tueren]; anz = [rrect(q[0], q[2], q[1], q[3], 0.045, 5) for q in w.anzeigen(side)]; loch = lochfelder(w, side)
    wand = U.difference(unary_union(fen + tue + anz + loch)); nur = []
    if w.art == "end":
        fg = unary_union([box(MA.X_H, 3.583, MA.xe(MA.X_KOPF), 3.597)] + [box(MA.xe(a) - 0.003, 3.597, MA.xe(a) + 0.003, MA.Z_SCHULTER) for a in MA.DACHFUGEN]); nur.append((fg, "fuge"))
    else:
        fg = unary_union([fuge([(s * MA.X_ME, 3.607), (s * (MA.X_ME - 2.755), 3.607), (s * (MA.X_ME - 2.998), 3.855), (s * (MA.X_ME - 2.998), MA.Z_SCHULTER)], 0.013) for s in (1, -1)]); nur.append((fg, "fuge"))
    rest = wand
    for g, mat in nur: region(mb, S, rest.intersection(g), M[mat], GA, GB, off=-0.004); rest = rest.difference(g)
    for g, mat in farbflaechen(w): region(mb, S, rest.intersection(g), M[mat], GA, GB); rest = rest.difference(g)
    region(mb, S, rest, M["lack"], GA, GB)
    for p, q in zip(fen, w.fenster(side)): _fenster(mb, gl, M, S, p, q, kippfenster(w, side, q))
    for t, p in zip(w.tueren, tue):
        laibung(mb, S, p, 0.11, M["tuer_rahmen"], step=0.10); region(mb, S, p.difference(tuer_polygon(t, 0.020)), M["gummi"], GA, GB, off=-0.012)
        c = (t[0] + t[1]) / 2; KF.rinne(mb, M, S, np.linspace(c - MA.RINNE[0] / 2, c + MA.RINNE[0] / 2, 3), MA.RINNE[1])
    for p, q in zip(anz, w.anzeigen(side)): _anzeige(mb, gl, M, S, p, q)
    _umkantung(mb, M, S, U, side, w); _kleinteile(mbs, w, M, S, side); _lochfelder_fuellen(mb, w, M, S, side)


def _umkantung(mb, M, S, U, side, w):
    """Unterkante 60 mm nach innen gekantet; Wagenenden 45 mm."""
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(U, 1.0).exterior.coords), 0.6); n = len(c); a = S.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 1] -= side * 0.06; F, W = [], np.zeros((2 * n, 3)); xk = MA.xe(MA.X_KOPF) if w.art == "end" else 99
    for i in range(n):
        j = (i + 1) % n
        if c[i, 1] > 4.08 and c[j, 1] > 4.08 or c[i, 0] > xk - 1e-4 and c[j, 0] > xk - 1e-4: continue
        d = c[j] - c[i]; v = np.array([d[1], 0, -d[0]]); F.append((i, j, n + j, n + i))
        for k in (i, j, n + i, n + j): W[k] += v
    mb.add(np.concatenate([a, b]), F, M["schuerze"], flip_to=W)


def _fenster(mb, gl, M, S, p, q, kipp):
    """Bündig geklebtes Fenster: schwarzer Rand, Glas; Klappflügel oben in der Mitte mit eigenem Rahmen."""
    r = MA.F_RAND; laibung(mb, S, p, 0.004, M["gummi"], step=0.05); i = rrect(q[0] + r, q[2] + r, q[1] - r, q[3] - r, 0.075, 5) if q[3] - q[2] > 0.5 else rrect(q[0] + 0.208, q[2] + 0.087, q[1] - 0.208, q[3] - 0.087, 0.03, 4); glas = i
    region(mb, S, p.difference(i), M["rahmen"], GA, GB, off=-0.003)
    if kipp:
        c = (q[0] + q[1]) / 2; b = 0.60; k0 = box(c - b, q[3] - 0.440, c + b, q[3]).intersection(i); k1 = rrect(c - b + 0.055, q[3] - 0.405, c + b - 0.055, q[3] - 0.095, 0.012, 3); region(mb, S, k0.difference(k1), M["rahmen"], GA, GB, off=0.004); laibung(mb, S, k1, 0.010, M["rahmen"], step=0.2, off0=0.004)
        for g in (rand_innen(k1.buffer(0.012), 0.004), box(c - b, q[3] - 0.440, c + b, q[3] - 0.436)): region(mb, S, g, M["alu"], GA, GB, off=0.0052)
        glas = i.difference(k0).union(k1)
    region(gl, S, glas, M["glas_hc"], GA, GB, off=-0.0035); laibung(mb, S, i, 0.055, M["rahmen"], step=0.2, off0=-0.0035)


def _anzeige(mb, gl, M, S, p, q):
    """Zugzielanzeige in der Seitenwand: schwarze Platte mit Schrauben, vertieftes LED-Feld (Schrift: beschriftunghc)."""
    r = 0.267; f = box(q[0] + r, q[2] + 0.029, q[1] - r, q[3] - 0.029); laibung(mb, S, p, 0.006, M["gummi"], step=0.1); region(mb, S, p.difference(f), M["rahmen"], GA, GB, off=0.003); laibung(mb, S, f, 0.018, M["rahmen"], step=0.2, off0=0.003); region(mb, S, f, M["anzeige_feld"], GA, GB, off=-0.012); region(gl, S, f, M["glas_front"], GA, GB, off=-0.001)
    for a in (q[0] + 0.115, q[1] - 0.115):
        for b in (q[2] + 0.045, q[3] - 0.045): KF.schraube(mb, M["schraube"], S.place(np.array([a]), np.array([b]), 0.003)[0], np.array([0, S.side, 0.0]), 0.011, 0.002)


# ------------------------------------------------------------------ Lüftungsfelder in Schulter und Wand
def lochfelder(w, side):
    f = w.f; out = []
    if w.art == "end":
        if w.name == "B" and side == MA.WC_SEITE[w.typ]: a, b = MA.WC_GITTER[w.typ]; out.append(rrect(f(b), 2.740, f(a), 3.085, 0.03, 4))          # senkrechte Lamellen neben der Anzeige (Foto 1462 031)
        out += [box(a, b, c, d) for a, b, c, d in _schlitze(w, side)]
    else: out += [box(a, b, c, d) for a, b, c, d in _schlitze(w, side)]
    return out


def _schlitze(w, side):
    f = w.f
    if w.art == "mitte":
        a, b, c, d = MA.SCHLITZE_MW; return [tuple(sorted((s * (MA.X_ME - x0), s * (MA.X_ME - x0 - 0.135)))[k] if k < 2 else 0 for k in range(2))[:1] + (z0,) + tuple(sorted((s * (MA.X_ME - x0), s * (MA.X_ME - x0 - 0.135))))[1:] + (z1,) for s in (1, -1) for x0 in (2.067, 2.236, 2.405) for z0, z1 in ((3.672, 3.709), (3.733, 3.770), (3.793, 3.830), (3.861, 3.936))]
    q = (3.07, 2, 0.235) if side < 0 and w.name == "B" else (12.62, 4, 0.175) if side > 0 and w.name == "A" else None          # Fotos 1462 039 (rechts) und 4462 505 (links)
    if q is None: return []
    x0, n, dx = q; return [(f(x0 + i * dx + dx - 0.035), 3.655 + j * 0.064, f(x0 + i * dx), 3.655 + j * 0.064 + 0.034) for i in range(n) for j in range(5)]


def _lochfelder_fuellen(mb, w, M, S, side):
    f = w.f
    for a, b, c, d in _schlitze(w, side): p = box(a, b, c, d); laibung(mb, S, p, 0.03, M["lack_innen"], step=0.3); region(mb, S, p, M["nische"], GA, GB, off=-0.028)
    if w.art == "mitte":
        for s in (1, -1): x0, x1 = sorted((s * (MA.X_ME - 2.016), s * (MA.X_ME - 2.591))); region(mb, S, rand_innen(rrect(x0, 3.631, x1, 3.976, 0.016, 3), 0.005), M["fuge_rot"], GA, GB, off=0.0012)
    if w.name == "B" and side == MA.WC_SEITE[w.typ]:          # Lüftungsgitter der WC-Zelle mit schrägen Lamellen
        a, b = MA.WC_GITTER[w.typ]; g = rrect(f(b), 2.740, f(a), 3.085, 0.03, 4); laibung(mb, S, g, 0.03, M["lack_innen"], step=0.1); region(mb, S, g, M["fuge_rot"], GA, GB, off=-0.028); region(mb, S, rand_innen(g, 0.024), M["lack"], GA, GB, off=0.002)
        for x in np.linspace(f(b) + 0.045, f(a) - 0.045, 9): p = S.place(np.array([x]), np.array([2.9125]), -0.006)[0]; add_box(mb, M["lack"], (0.022, 0.010, 0.300), p, r=0.004, rot=bau.rot_z(math.radians(20)))


# ------------------------------------------------------------------ Kleinteile
def _kleinteile(mbs, w, M, S, side):
    mb = mbs["kasten"]; f = w.f; n = np.array([0.0, side, 0.0]); at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]
    for a, z in MA.KAMERA["mitte" if w.art == "mitte" else w.name]:          # Außenkamera
        p = at(f(a), z); add_box(mb, M["rahmen"], (0.097, 0.020, 0.097), p, r=0.006); add_lathe(mb, M["siebdruck"], [(0.0, 0.019), (0.020, 0.017), (0.030, 0.010), (0.034, 0.008)], 18, mat4(bau.frame_from_axis(n), p))
    for a, z, d in MA.KLAPPE[w.art]:          # Notentriegelung außen: rote Klappe mit dunkler Griffmulde
        g = rrect(f(a) - 0.161, z - 0.0645, f(a) + 0.161, z + 0.0645, 0.010, 3); region(mb, S, rand_innen(g, 0.006), M["fuge_rot"], GA, GB, off=0.0012); x = f(a) - d * 0.097; region(mb, S, box(x - 0.024, z - 0.034, x + 0.024, z + 0.034), M["fuge"], GA, GB, off=0.0014); add_box(mb, M["lack"], (0.15, 0.006, 0.095), at(f(a) + d * 0.045, z, 0.001), r=0.003)
    if w.name == "B" and side == MA.WC_SEITE[w.typ]:          # Ver- und Entsorgung des WC: Doppelklappe im Rahmen, gelber Hinweis, Vierkantschlösser (Foto 1462 031)
        a, b = MA.WC_KLAPPE[w.typ]; m = (a + b) / 2; region(mb, S, rand_innen(rrect(f(b), 0.985, f(a), 1.290, 0.035, 4), 0.008), M["fuge_rot"], GA, GB, off=0.0012)
        for q0, q1 in ((a + 0.045, m - 0.002), (m + 0.002, b - 0.035)): region(mb, S, rand_innen(box(f(q1), 1.030, f(q0), 1.245), 0.005), M["fuge_rot"], GA, GB, off=0.0014); x = f(q0 + 0.095); region(mb, S, box(x - 0.030, 1.043, x + 0.030, 1.078), M["fuge"], GA, GB, off=0.0016); KF.schraube(mb, M["schraube"], at(x + 0.012, 1.060, 0.002), n, 0.013, 0.006)
        x = f(m + 0.150); region(mb, S, box(x - 0.035, 1.125, x + 0.035, 1.185), M["gelb"], GA, GB, off=0.0018)
    if w.name == "B" and w.typ == 4462:          # Ruftaster neben den Türen (Foto 4462 003 und 005)
        for a, z in ((8.93, 1.440), (17.83, 1.790), (17.83, 1.440)): add_box(mb, M["lack"], (0.115, 0.034, 0.165), at(f(a), z, 0.008), r=0.012); add_box(mb, M["rahmen"], (0.085, 0.012, 0.085), at(f(a), z - 0.018, 0.026), r=0.010); add_lathe(mb, M["schraube"], [(0.0, 0.010), (0.026, 0.009), (0.031, 0.004), (0.032, 0.0)], 18, mat4(bau.frame_from_axis(n), at(f(a), z - 0.018, 0.032)))
    # Türschwelle und Schiebetritt
    for t in w.tueren: c = (t[0] + t[1]) / 2; add_box(mb, M["schraube_dunkel"], (1.665, 0.030, 0.054), (c, side * 1.405, 0.731), r=0.006); add_box(mb, M["riffelblech"], (1.60, 0.12, 0.012), (c, side * 1.335, 0.752), r=0.003)
    for a, b in MA.TRITTE[w.art]:
        c, L = (f(a) + f(b)) / 2, abs(b - a)
        if w.art == "end": add_box(mb, M["trog_dunkel"], (L, 0.42, 0.075), (c, side * 1.165, 0.535), r=0.008); add_box(mb, M["schraube_dunkel"], (L - 0.06, 0.05, 0.030), (c, side * 1.385, 0.545), r=0.006)
        else: add_box(mb, M["schraube_dunkel"], (L, 0.030, 0.050), (c, side * 1.405, 0.640), r=0.006)


# ------------------------------------------------------------------ Dach und Wagenenden
def hochdach(mbs, w, M):
    """Erhöhtes Dach des Mittelwagens und roter Bogen an beiden Enden."""
    D = FL.Hochdach(); mb = mbs["kasten"]; C = FL.C_HOCH; gc = np.linspace(-C, C, 35); r = 0.10; X = MA.X_HOCH; fg = unary_union([box(x - 0.003, -C, x + 0.003, C) for x in np.linspace(-X, X, 5)[1:-1]])
    region(mb, D, box(-X + r, -C, X - r, C).difference(fg), M["lack"], GA, gc); region(mb, D, fg, M["fuge_rot"], GA, gc, off=-0.002)
    c = np.linspace(-C, C, 45); y0, z0 = D.surface(0 * c, c)[:, 1], D.surface(0 * c, c)[:, 2]; N = D.normal(0 * c, c)
    for s in (1, -1):          # gerundete Kante, dann Stirnbogen bis zur Dachwanne
        P, NN = [], []
        for t in np.linspace(0, math.pi / 2, 5): P.append(np.stack([np.full(45, s * (X - r + r * math.sin(t))), y0 - N[:, 1] * r * (1 - math.cos(t)), z0 - N[:, 2] * r * (1 - math.cos(t))], 1)); NN.append(np.stack([np.full(45, s * math.sin(t)), N[:, 1] * math.cos(t), N[:, 2] * math.cos(t)], 1))
        q = P[-1].copy(); q[:, 1] *= 0.80; q[:, 2] = np.maximum(q[:, 2] - 0.30, MA.Z_WANNE); P.append(q); NN.append(np.tile([float(s), 0, 0], (45, 1))); P[-1][:, 2] = np.minimum(P[-1][:, 2], 4.20); k = len(P); F = [(i * 45 + j, i * 45 + j + 1, (i + 1) * 45 + j + 1, (i + 1) * 45 + j) for i in range(k - 1) for j in range(44)]; mb.add(np.concatenate(P), F, M["lack"], normals=np.concatenate(NN), flip_to=np.concatenate(NN))
        ring = [(a, b) for a, b in q[:, 1:]] + [(-0.86, MA.Z_WANNE), (0.86, MA.Z_WANNE)]; p2, t2 = bau.triangulate_2d(Polygon(ring).buffer(0)); mb.add(np.column_stack([np.full(len(p2), s * X), p2]), t2.tolist(), M["dachgeraet_dunkel"], flip_to=np.tile([float(s), 0, 0], (len(p2), 1)))


def dachwanne(mbs, w, M):
    """Boden der Dachwanne und Innenseiten der Dachschulter; am Mittelwagen nur an den Enden."""
    mb = mbs["kasten"]; teile = [(MA.X_H, MA.xe(3.0))] if w.art == "end" else [(MA.X_HOCH - 0.02, MA.X_ME), (-MA.X_ME, -MA.X_HOCH + 0.02)]
    for a, b in teile:
        P = np.array([(x, y, z) for x in (a, b) for y, z in ((-1.058, MA.Z_SCHULTER), (-1.040, MA.Z_SCHULTER + 0.004), (-MA.Y_WANNE, MA.Z_SCHULTER - 0.02), (-MA.Y_WANNE, MA.Z_WANNE), (MA.Y_WANNE, MA.Z_WANNE), (MA.Y_WANNE, MA.Z_SCHULTER - 0.02), (1.040, MA.Z_SCHULTER + 0.004), (1.058, MA.Z_SCHULTER))]); up = np.tile([(0, 0, 1), (0, 0, 1), (0, 1, 0.3), (0, 0.5, 1), (0, -0.5, 1), (0, -1, 0.3), (0, 0, 1), (0, 0, 1)], (2, 1)).astype(float)
        for i, m in ((0, "lack"), (1, "lack"), (2, "dachwanne"), (3, "dachwanne"), (4, "dachwanne"), (5, "lack"), (6, "lack")): mb.add(P, [(i, i + 1, 8 + i + 1, 8 + i)], M[m], flip_to=up)
        for y in np.arange(-0.9, 0.91, 0.3): add_box(mb, M["dachwanne"], (b - a - 0.05, 0.030, 0.012), ((a + b) / 2, y, MA.Z_WANNE + 0.006))


def stirnwand(mbs, w, M, x, s):
    """Wagenende am Übergang: dunkle Stirnwand, rote Kante, Türportal; s = Richtung nach außen (+1/-1)."""
    mb = mbs["kasten"]; h = FL.halbprofil(False, 0.58, 40); ring = np.vstack([h, [(1.02, MA.Z_SCHULTER - 0.01), (1.02, MA.Z_WANNE), (0.0, MA.Z_WANNE)]]); voll = Polygon(np.vstack([ring, ring[::-1] * [-1, 1]])).buffer(0); tuer = rrect(-0.50, 1.20, 0.50, 3.20, 0.10, 5); kern = voll.buffer(-0.045, join_style=2)
    P, T = bau.triangulate_2d(kern.difference(tuer)); mb.add(np.column_stack([np.full(len(P), x - s * 0.03), P]), T.tolist(), M["stirnwand"], flip_to=np.tile([float(s), 0, 0], (len(P), 1)))
    P, T = bau.triangulate_2d(voll.difference(kern)); mb.add(np.column_stack([np.full(len(P), x), P]), T.tolist(), M["lack"], flip_to=np.tile([float(s), 0, 0], (len(P), 1)))
    c = np.asarray(shapely.geometry.polygon.orient(kern, 1.0).exterior.coords)[:-1]; n = len(c); mb.add(np.concatenate([np.column_stack([np.full(n, x), c]), np.column_stack([np.full(n, x - s * 0.03), c])]), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], M["stirnwand"], flip_to=np.tile(np.column_stack([np.zeros(n), np.array([0, 2.3]) - c]), (2, 1)))
    for y in (-0.80, 0.80): bau.tube(mb, M["kabel"], bau.fillet_path([(x - s * 0.02, y, 3.45), (x + s * 0.10, y, 3.40), (x + s * 0.12, y * 1.05, 2.4), (x + s * 0.02, y * 1.1, 1.6)], 0.08), 0.016, 6)
    for y in (-0.95, 0.95): add_box(mb, M["trog_dunkel"], (0.05, 0.16, 0.24), (x + s * 0.01, y, 0.86), r=0.01)


def uebergang(M):
    """Übergang zwischen zwei Wagen, Mitte bei x = 0: zweiteiliger Faltenbalg, Kuppelstange, Leitungen, Brücke, innen helle Verkleidung."""
    mb = MeshBuilder(); L = MA.L_FUGE; n = 12; ring = bau.densify_ring(np.asarray(rrect(-1.02, 1.093, 1.02, 3.294, 0.20, 6).exterior.coords), 0.25); m = len(ring); u = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); nn = np.stack([u[:, 1], -u[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= np.sign(((ring - [0, 2.19]) * nn).sum(1))[:, None]
    prof = [(-L / 2 + 0.01, 0.0)]
    for h in (-1, 1):
        a = -0.390 if h < 0 else 0.007
        for k in range(6): prof += [(a + 0.0638 * k + 0.004, 0.0), (a + 0.0638 * k + 0.018, 0.050), (a + 0.0638 * k + 0.046, 0.050), (a + 0.0638 * k + 0.060, 0.0)]
        if h < 0: prof += [(-0.006, 0.062), (0.006, 0.062)]
    prof.append((L / 2 - 0.01, 0.0)); P = np.array([np.column_stack([np.full(m, x), ring + nn * h]) for x, h in prof]); k = len(prof); mb.add(P.reshape(-1, 3), [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(k - 1) for j in range(m)], M["balg"], flip_to=np.tile(np.column_stack([np.zeros(m), nn]), (k, 1)))
    bau.cylinder(mb, M["kupplung"], (-1.05, 0, 0.90), (1.05, 0, 0.90), 0.075, 14); add_box(mb, M["kupplung"], (0.34, 0.30, 0.24), (0, 0, 0.90), r=0.03)
    for y, z, r in ((-0.72, 0.50, 0.030), (0.72, 0.50, 0.030), (-0.52, 0.60, 0.018), (0.52, 0.60, 0.018), (-0.34, 0.62, 0.014), (0.34, 0.62, 0.014)): bau.tube(mb, M["kabel"], bau.fillet_path([(-L / 2 - 0.02, y, 0.88), (-L / 2 + 0.08, y, z + 0.08), (0.0, y, z), (L / 2 - 0.08, y, z + 0.08), (L / 2 + 0.02, y, 0.88)], 0.10), r, 8)
    for s in (1, -1):          # Dämpfer zwischen den Kästen, Dachleitungen
        bau.cylinder(mb, M["daempfer_dunkel"], (-0.40, s * 0.98, 1.02), (0.06, s * 0.98, 1.02), 0.036, 12); bau.cylinder(mb, M["schraube"], (0.05, s * 0.98, 1.02), (0.40, s * 0.98, 1.02), 0.018, 10)
        bau.tube(mb, M["kabel"], bau.fillet_path([(-L / 2 - 0.05, s * 0.60, 3.80), (-0.18, s * 0.60, 3.92), (0.18, s * 0.60, 3.92), (L / 2 + 0.05, s * 0.60, 3.80)], 0.10), 0.018, 8)
    # Innenverkleidung mit flachen Falten und Trittbleche
    q = np.asarray(shapely.geometry.polygon.orient(rrect(-0.500, 1.200, 0.500, 3.200, 0.10, 4), 1.0).exterior.coords)[:-1]; m = len(q); c = np.array([0, 2.2]); xs = np.concatenate([[-L / 2 - 0.045], np.linspace(-L / 2 + 0.01, L / 2 - 0.01, 17), [L / 2 + 0.045]]); f = np.array([0.0] + [0.0 if i % 2 == 0 else 0.022 for i in range(17)] + [0.0]); r = np.array([.50, 1.0])
    P = np.array([np.column_stack([np.full(m, x), q - np.sign(q - c) * h * (np.abs(q - c) > r - .02)]) for x, h in zip(xs, f)]); F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(xs) - 1) for j in range(m)]; mb.add(P.reshape(-1, 3), F, M["innen_grau"], flip_to=np.tile(np.column_stack([np.zeros(m), c - q]), (len(xs), 1)))
    for a, b, z in ((-L / 2 - 0.10, 0.05, 1.200), (-0.05, L / 2 + 0.10, 1.207)): add_box(mb, M["riffelblech"], (b - a, 0.94, 0.006), ((a + b) / 2, 0, z + 0.003))
    return mb


# ------------------------------------------------------------------ Untergestell
def boden(mbs, w, M):
    """Unterseite des Kastens: folgt der Unterkante, in der Mitte tief, über den Drehgestellen hochgezogen."""
    mb = mbs["kasten"]
    if w.art == "end": prof = [(MA.xe(1.42), 0.62), (MA.xe(2.02), 0.62), (MA.xe(2.10), 1.06), (MA.xe(6.05), 1.06), (MA.xe(6.35), 0.62), (MA.xe(20.45), 0.62), (MA.xe(20.75), 1.06), (MA.xe(24.45), 1.06), (MA.xe(24.75), 0.60), (MA.X_H + 0.03, 0.60)]
    else: q = [(12.57, 0.60), (11.70, 0.60), (11.35, 1.00), (8.30, 1.00), (7.90, 0.80), (7.43, 0.262)]; prof = q + [(-a, b) for a, b in q[::-1]]
    P = np.array([(x, y, z) for x, z in prof for y in (-1.36, 1.36)]); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]; mb.add(P, F, M["trog_dunkel"], flip_to=np.tile([0, 0, -1.0], (len(P), 1)))
    for a, b, z in (((2.12, 6.02, 1.055), (20.78, 24.42, 1.055)) if w.art == "end" else ((1.30, 4.25, 0.995), (20.95, 23.90, 0.995))): x0, x1 = sorted((w.f(a), w.f(b))); add_box(mb, M["trog_dunkel"], (x1 - x0, 0.62, z - 0.775), ((x0 + x1) / 2, 0, (z + 0.775) / 2), r=0.02)          # Leitungskanal über dem Drehgestell


# ------------------------------------------------------------------ Türen
def tuerblatt(mbg, M, w, t, side, teil):
    """Ein Türblatt in Wagenkoordinaten. teil: -1/+1 = hinteres/vorderes Blatt (zweiflüglig), 0 = einflüglig."""
    S = FL.Seite(side); mb = MeshBuilder(); c = (t[0] + t[1]) / 2; g = tuer_polygon(t, 0.014); b = MA.TUERFENSTER_B[w.typ]
    if teil: g = g.intersection(box(c + 0.005, 0, 99, 9) if teil > 0 else box(-99, 0, c - 0.005, 9)); xf = c + teil * 0.427
    else: xf = c
    f = rrect(xf - b / 2, MA.TUERFENSTER[0], xf + b / 2, MA.TUERFENSTER[1], 0.13, 7); i = f.buffer(-0.030, join_style=1); blatt = g.difference(f)
    region(mb, S, blatt, M["tuer"], GA, GB, off=-0.002); region(mb, S, blatt, M["tuer_innenseite"], GA, GB, off=-0.044, innen=True); laibung_aussen(mb, S, g, 0.042, M["gummi"], -0.002)
    region(mb, S, f.difference(i), M["rahmen"], GA, GB, off=0.000); region(mb, S, f.difference(i), M["rahmen"], GA, GB, off=-0.045, innen=True); laibung(mb, S, i, 0.044, M["rahmen"], step=0.12, off0=-0.001); region(mb, S, i, M["glas_hc"], GA, GB, off=-0.004)
    at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]; n = np.array([0.0, side, 0.0]); lichter = MeshBuilder()
    def taster(x, z, innen=False):
        q = -1 if innen else 1; T = mat4(bau.frame_from_axis(n * q), at(x, z, -0.045 if innen else -0.002)); add_box(mb, M["rahmen"], (0.076, 0.010, 0.100), at(x, z, -0.047 if innen else 0.0), r=0.02 * 0.9); add_lathe(mb, M["schraube"], [(0.0, 0.014), (0.020, 0.013), (0.022, 0.010)], 20, T); add_lathe(mb, M["schraube"], [(0.030, 0.010), (0.033, 0.009), (0.035, 0.004)], 20, T); add_lathe(lichter, M["licht_taster"], [(0.022, 0.010), (0.030, 0.0100)], 20, T, smooth=False)
    kante = c if teil else (t[0] + 0.014 if (t[0] + t[1]) / 2 > 0 else t[1] - 0.014); r = (1 if teil > 0 else -1) if teil else (1 if kante < c else -1)          # Schließkante und Richtung ins Blatt
    mit = (not teil) or teil == side          # Taster vom Betrachter aus links neben der Mittelfuge
    if mit:
        for z in MA.TASTER_Z: taster(kante + r * 0.055, z)
        taster(kante + r * 0.060, 1.30, True)
        if not teil: add_lathe(mb, M["band"], [(0.0, 0.006), (0.038, 0.005), (0.042, 0.0)], 20, mat4(bau.frame_from_axis(n), at(kante + r * 0.055, 1.815)))
    gx = kante + r * (0.055 if teil else 1.52); m = rrect(gx - 0.026, 1.20, gx + 0.026, 1.36, 0.012, 3); region(mb, S, rand_innen(m, 0.006), M["schraube_dunkel"], GA, GB, off=0.0005); region(mb, S, rrect(gx - 0.014, 1.215, gx + 0.014, 1.345, 0.010, 3), M["fuge"], GA, GB, off=-0.0008)          # Griffmulde
    if teil and teil != side: add_lathe(mb, M["fuge"], [(0.0, 0.0005), (0.013, 0.0005)], 12, mat4(bau.frame_from_axis(n), at(kante + r * 0.37, 1.30, 0.0)), smooth=False); add_lathe(mb, M["band"], [(0.0, 0.004), (0.034, 0.003), (0.036, 0.0)], 16, mat4(bau.frame_from_axis(n), at(kante + r * 0.055, 2.70)))
    bau.tube(mb, M["edelstahl"], bau.fillet_path([at(kante + r * 0.10, 1.10, -0.044), at(kante + r * 0.10, 1.10, -0.095), at(kante + r * 0.10, 1.95, -0.095), at(kante + r * 0.10, 1.95, -0.044)], 0.03), 0.014, 8)
    return mb, lichter


def laibung_aussen(mb, S, g, d, mat, off0):
    """Schmalseiten eines Blattes (Normalen nach außen)."""
    for p in bau.as_polys(g):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), 0.6); n = len(c); a = S.place(c[:, 0], c[:, 1], off0); b = S.place(c[:, 0], c[:, 1], off0 - d); q = np.roll(c, -1, 0) - np.roll(c, 1, 0); w = np.stack([q[:, 1], 0 * q[:, 0], -q[:, 0]], 1); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=np.concatenate([w, w]))


def baue_tueren(M, w, name, parent, coll=None):
    """Alle Türblätter eines Wagens als Objekte. Rückgabe [(Objekt, Tasterlicht-Objekt, Türname)]."""
    out = []
    for side in (1, -1):
        for k, t in enumerate(w.tueren):
            for teil in ((1, -1) if w.blatt == 2 else (0,)):
                mb, li = tuerblatt(None, M, w, t, side, teil); c = np.array([(t[0] + t[1]) / 2 + teil * 0.42, side * 1.40, 1.8]); mb.localize(c); li.localize(c) if len(li) else None; tn = f"{name}_Tuer{k + 1}_{'L' if side > 0 else 'R'}"; nm = tn + ({1: "_vorn", -1: "_hinten", 0: ""}[teil]); ob = mb.build(nm, coll, parent); set_frame(ob, c)
                d = teil if teil else (1 if c[0] > 0 else -1); ob["oeffnen_aus"] = [0.0, side * 0.075, 0.0]; ob["oeffnen_schieben"] = [d * (0.70 if teil else 1.42), 0.0, 0.0]; l = None
                if len(li): l = li.build(nm + "_Taster", coll, ob)
                out.append((ob, l, tn))
    return out


# ------------------------------------------------------------------ Zusammenbau der Außenhaut
def baue_kasten(mbs, w, M):
    for s in (1, -1): seitenwand(mbs, w, M, s)
    dachwanne(mbs, w, M); boden(mbs, w, M)
    if w.art == "end": stirnwand(mbs, w, M, MA.X_H, -1)
    else:
        hochdach(mbs, w, M)
        for s in (1, -1): stirnwand(mbs, w, M, s * MA.X_ME, s)
