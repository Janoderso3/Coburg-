"""Wagenkasten des VT 650: Seitenwände aus drei Abschnitten mit schwarzen Fensterbändern, Türausschnitte, Lüftungsgitter, Klappen, Dachhaut.

Die beiden Wagenenden (|x| > 6,934) und die Türabschnitte sind drehsymmetrisch. Von außen gesehen liegen Jalousien und Lüftungsgitter
immer links, das Kühlergitter rechts; `links(side, ende)` sagt, welches Ende gerade links liegt."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen650 as FL
import bau
import masse650 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rrect, set_frame, smooth_poly, tube
from flaechen650 import GB, laibung, W
from kopfhc import schraube
from kopf650 import wulst
from wagen import region, rand_innen

KEIN = np.array([])
XR = FL.X_RUND
STUFE = np.array([-XR - 0.0025, -XR + 0.0025, XR - 0.0025, XR + 0.0025])          # Teilung am Absatz zwischen senkrechter Wand und gerundeter Schürze
GA = np.unique(np.concatenate([np.arange(-10.5, 10.6, 1.05), STUFE]))
S_ = {s: FL.Seite(s) for s in (1, -1)}
D_BLATT = 0.045                                        # Dicke der Türblätter
F1, F2, F3 = MA.FUGEN                                  # Kopfstoß, Tür/Ende, Tür/Mitte


def fuge(pts, b=0.006): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


def spx(g, d): return g if d > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))          # Umriss (x, z) auf das andere Wagenende spiegeln


def links(side): return 1 if side > 0 else -1          # Vorzeichen des Wagenendes, das von außen gesehen links liegt


def anzeigen(side): return links(side) * MA.ANZEIGE_SEITE[0][0], -links(side) * MA.ANZEIGE_SEITE[1][0]          # x der beiden Seitenanzeigen


def neigung(side, z):
    n = S_[side].normal(np.array([0.0]), np.array([z]))[0]; return rot_x(math.atan2(n[2], n[1] * side) * side)


# ------------------------------------------------------------------ Umrisse (x, z) für x >= 0
def nische(x, z=0.872):
    """Bogenförmige Nische des Einfüllstutzens."""
    r = 0.108; return unary_union([Point(x, z).buffer(r, quad_segs=10), box(x - r, z - 0.100, x + r, z)])


def _umriss():
    a, b = MA.SCHUERZE_E; g = [(0, 0.492), (F2 + 0.008, 0.492), (a, MA.Z_UNTEN_E), (b, MA.Z_UNTEN_E), (b + 0.012, 0.655)] + [(10.064 + 0.116 * math.sin(t), 0.535 + 0.120 * math.cos(t)) for t in np.linspace(0, math.pi / 2, 13)] + [(10.260 - 0.080 * math.cos(t), 0.385 - 0.067 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)] + [(F1 - 0.0095, 0.318), (F1 - 0.0095, FL.Z_T), (0, FL.Z_T)]; return Polygon(g)


HALB = _umriss()
UMRISS = unary_union([HALB, spx(HALB, -1), box(-0.001, 0.492, 0.001, FL.Z_T)])
BAND_E = box(F2 + 0.010, MA.BAND_E[0], F1 - 0.0095, MA.BAND_E[1])
BAND_M = box(-(F3 - 0.010), MA.BAND_M[0], F3 - 0.010, MA.BAND_M[1])


def tuer(m=0.0, d=1):
    c, b = MA.TUER_C, MA.TUER_B / 2 + MA.TUER_RAHMEN; r = 0.030; g = rrect(c - b - m, 0.40, c + b + m, MA.TUER_Z[1] + 0.023 + m, r + m, 4).intersection(box(0, MA.TUER_Z[0] - 0.06 - m, 99, 9)); return spx(g, d)


def _streifen(p, q, b): return LineString([p, q]).buffer(b / 2, cap_style=2)


def stoss(linie, z0, z1, d=1):
    """Schräger Scheibenstoß, verlängert bis zu den Bandkanten."""
    (xo, zo), (xu, zu) = linie; k = (xo - xu) / (zo - zu); return [(d * (xu + (z1 + 0.05 - zu) * k), z1 + 0.05), (d * (xu + (z0 - 0.05 - zu) * k), z0 - 0.05)]


def fenster_ende(d):
    """Klare Glasfelder und schwarze Flächen des Bandes am Wagenende (d = +1 oder -1)."""
    z0, z1 = MA.BAND_E; f0, f1 = F2 + 0.010 + 0.045, MA.X_BAND_E[1]; innen = box(f0, z0 + 0.045, f1 - 0.030, z1 - 0.045); post = unary_union([_streifen(*stoss(l, z0, z1), MA.PFOSTEN) for l in MA.FENSTER_E]); kasten = box(MA.SCHALTKASTEN[0] - 0.012, z0, 11, MA.SCHALTKASTEN[3] + 0.012); return [spx(smooth_poly(list(p.exterior.coords)[:-1], 0.018, 3), d) for p in bau.as_polys(innen.difference(post).difference(kasten))]


def fenster_mitte():
    z0, z1 = MA.BAND_M; e = F3 - 0.010 - 0.045; innen = box(-e, z0 + 0.045, e, z1 - 0.045); post = unary_union([_streifen(*stoss(l, z0, z1, d), MA.PFOSTEN) for l in MA.STOESSE_M for d in (1, -1)]); return [smooth_poly(list(p.exterior.coords)[:-1], 0.018, 3) for p in bau.as_polys(innen.difference(post))]


def kipp_felder(side=0):
    """Klappflügel in den Trapezfenstern: (Umriss des Feldes, z unten, z oben). In der Wagenmitte nur auf der Seite y > 0 (Foto OWS)."""
    out = [];
    for d in (1, -1): g = [p for p in fenster_ende(d) if abs(p.centroid.x) > 7.6 and abs(p.centroid.x) < 9.0]; out += [(p, *MA.KIPP_E) for p in g]
    for p in fenster_mitte():
        if 2.6 < abs(p.centroid.x) < 3.2 or abs(p.centroid.x) < 0.2: out.append((p, *MA.KIPP_M))
    return [q for q in out if abs(q[0].centroid.x) > 0.5 or side > 0]


# ------------------------------------------------------------------ Seitenwand
def seitenwand(mbs, M, side):
    S = S_[side]; mb = mbs["kasten"]; gg, go = MA.Z_GRUEN; L = links(side); wand = UMRISS.difference(unary_union([BAND_E, spx(BAND_E, -1), BAND_M, tuer(), tuer(d=-1), nische(L * MA.RUNDE[0][0]), nische(-L * 9.830)])); fg = _fugen(side); region(mb, S, wand.intersection(fg), M["fuge"], STUFE, GB, off=-0.004); rest = wand.difference(fg)
    for g, mat in ((box(-20, 0, 20, gg), "grau"), (box(-20, gg, 20, go), "gruen"), (box(-20, go, 20, 9), "lack")): region(mb, S, rest.intersection(g), M[mat], GA, GB)
    _hinterlegung(mb, M, S, wand); _kanten(mb, M, S, side); _baender(mbs, M, S, side)
    for d in (1, -1): _tuerumfeld(mb, M, S, side, d)
    region(mb, S, box(-6.935, 0.405, 6.935, 0.492).difference(unary_union([tuer(), tuer(d=-1)])), M["unterflur_dunkel"], GA, KEIN, off=-0.055); _kleinteile(mbs, M, S, side)


def _fugen(side):
    """Blechstöße: waagerecht unter und über den Fensterbändern, Türabschnitt, Schürzen."""
    f = []; b = MA.SCHUERZE_E
    for d in (1, -1):
        for z in (1.5525, 2.6525): f.append(fuge([(d * (F2 + 0.008), z), (d * (F1 - 0.009), z)], 0.009))
        f += [fuge([(d * (F2 + 0.008), 0.765), (d * (F1 - 0.009), 0.765)], 0.006), fuge([(d * b[0], 0.60), (d * b[0], 0.765)], 0.005), fuge([(d * b[1], 0.60), (d * b[1], 0.765)], 0.006), fuge([(d * (MA.TUER_C + MA.TUER_B / 2 + 0.03), MA.Z_FELD), (d * F2, MA.Z_FELD)], 0.007)]
        if d == links(side): f.append(fuge([(d * (F3 + 0.008), MA.Z_FELD - 0.02), (d * (F3 + 0.008), MA.Z_FELD - 0.02)], 0.004)) if False else None
        x0, x1 = sorted((d * F3, d * F2)); f.append(fuge([(x0, 2.978), (x1, 2.978)], 0.004))
    f += [fuge([(-F3 + 0.008, z), (F3 - 0.008, z)], 0.009) for z in (1.3925, 2.4940)]
    return unary_union([g for g in f if g is not None])


def _hinterlegung(mb, M, S, wand):
    """Zweite Lage 14 mm hinter der Haut: verdeckt feinste Nähte, durch die sonst Innenlicht scheint."""
    g = wand.buffer(-0.004, join_style=2); region(mb, S, g, M["lack_innen"], np.unique(np.concatenate([np.arange(-10, 10.1, 2.5), STUFE])), GB, off=-0.014)


def _kanten(mb, M, S, side):
    """Unterkanten nach innen gekantet."""
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(UMRISS, 1.0).exterior.coords), 0.5); n = len(c); a = S.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 1] -= side * 0.055; F = [i for i in range(n) if max(c[i, 1], c[(i + 1) % n, 1]) < 1.0 and abs(c[i, 0] - c[(i + 1) % n, 0]) + abs(c[i, 1] - c[(i + 1) % n, 1]) > 1e-6]; V = np.zeros((2 * n, 3)); fl = []
    for i in F: j = (i + 1) % n; d = c[j] - c[i]; v = np.array([d[1], 0, -d[0]]); fl.append((i, j, n + j, n + i)); V[[i, j, n + i, n + j]] += v
    mb.add(np.concatenate([a, b]), fl, M["grau"], flip_to=V)


def _baender(mbs, M, S, side):
    """Schwarze Fensterbänder: Glas mit Siebdruck, schräge Pfosten, Scheibenstöße, Klappflügel, Jalousien, Schaltkasten."""
    mb, gl = mbs["kasten"], mbs["glas"]; felder = [(BAND_E, 1), (spx(BAND_E, -1), -1), (BAND_M, 0)]; kipp = {id(g): (g, a, b) for g, a, b in kipp_felder(side)}
    for band, d in felder:
        laibung(mb, S, band, 0.030, M["gummi"], step=0.5); b = band.buffer(-0.0045, join_style=2); klar = fenster_mitte() if d == 0 else fenster_ende(d); z0, z1 = (MA.BAND_M if d == 0 else MA.BAND_E); region(mb, S, band.difference(b.buffer(-0.02)), M["gummi"], KEIN, GB, off=-0.008)
        st = [fuge(stoss(l, z0, z1, q), 0.0075) for l in (MA.STOESSE_M if d == 0 else MA.FENSTER_E) for q in ((1, -1) if d == 0 else (d,))] + ([fuge([(d * MA.X_BAND_E[1], z0 - 0.05), (d * MA.X_BAND_E[1], z1 + 0.05)], 0.0075)] if d else []); st = unary_union(st).intersection(b); jal = []
        if d == links(side): x0, x1, zz = MA.JALOUSIE; jal = [box(*sorted((d * x0, d * x1))[:1], a, sorted((d * x0, d * x1))[1], c) for a, c in zz]
        sch = MA.SCHALTKASTEN; kasten = [spx(rrect(sch[0], sch[2] - 0.030, sch[1], sch[3], 0.020, 4), d)] if d else []; dunkel = b.difference(unary_union(klar + [st] + jal + [k.buffer(-0.008) for k in kasten])); region(mb, S, dunkel, M["band"], GA, KEIN, off=-0.003); region(mb, S, st.buffer(0.008, join_style=2).intersection(b), M["gummi"], KEIN, KEIN, off=-0.0055)
        for p in klar: _scheibe(mb, gl, M, S, p, next(((a, c) for g, a, c in kipp.values() if g.equals(p)), None))
        for j in jal: _jalousie(mb, M, S, side, j)
        for k in kasten: _schaltkasten(mb, M, S, side, k, d)


def _scheibe(mb, gl, M, S, p, kipp):
    """Glasfeld: außen getönt, innen klar; schwarze Laibung. Klappflügel oben mit eigenem Rahmen."""
    glas = p
    if kipp:
        zu, zo = kipp; b = p.buffer(-0.012, join_style=1); fl = b.intersection(box(-99, zu + 0.012, 99, zo - 0.004)); fl = smooth_poly(list(fl.exterior.coords)[:-1], 0.010, 2); rahmen = p.intersection(box(-99, zu - 0.030, 99, 99)).difference(fl); region(mb, S, rahmen, M["rahmen"], KEIN, KEIN, off=0.003); laibung(mb, S, fl, 0.022, M["rahmen"], step=0.3, off0=0.003); region(mb, S, rahmen, M["rahmen"], KEIN, KEIN, off=-0.019, innen=True); glas = p.difference(rahmen)          # Rückseite des Rahmens, sonst Lichtspalt von innen
        zl = zu - 0.030; xs = sorted(q[0] for q in np.asarray(p.intersection(box(-99, zl, 99, zl + 0.001)).exterior.coords)); kante = np.array([(xs[0], zl), (xs[-1], zl)]); P = np.concatenate([S.place(kante[:, 0], kante[:, 1], o) for o in (0.003, -0.004)]); mb.add(P, [(0, 1, 3, 2)], M["rahmen"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
        for z in (zu - 0.002, zo + 0.012): region(mb, S, box(fl.bounds[0] - 0.02, z, fl.bounds[2] + 0.02, z + 0.004).intersection(p), M["alu"], KEIN, KEIN, off=0.0045)          # schmale Alukanten des Flügels (Foto 650 728)
        c = fl.centroid; at = S.place(np.array([c.x]), np.array([zu + 0.030]), 0.0)[0]
        if min(abs(c.x - x) for x in anzeigen(S.side)) > 0.3: add_box(mb, M["rahmen"], (0.070, 0.012, 0.022), at - [0, S.side * 0.034, 0], r=0.003)          # Griff; hinter den Anzeigen ist kein Platz
    region(gl, S, glas, M["glas_hc"], KEIN, KEIN, off=-0.004); region(gl, S, glas, M["glas_klar"], KEIN, KEIN, off=-0.026, innen=True); laibung(mb, S, p, 0.055, M["rahmen"], step=0.4, off0=-0.003)


def _jalousie(mb, M, S, side, g):
    """Lüftungsjalousie: senkrechte Lamellen in schmalem Rahmen."""
    x0, z0, x1, z1 = g.bounds; laibung(mb, S, g, 0.030, M["rahmen"], step=0.4); region(mb, S, g, M["nische"], KEIN, KEIN, off=-0.030); n = 17; t = (x1 - x0 - 0.020) / n; zs = np.array([z0 + 0.010, z1 - 0.010]); region(mb, S, g.difference(g.buffer(-0.010, join_style=2)), M["rahmen"], KEIN, KEIN, off=0.001)
    for i in range(n):
        a = x0 + 0.010 + t * i; P = np.concatenate([S.place(np.full(2, a + t * 0.15), zs, -0.002), S.place(np.full(2, a + t * 0.80), zs, -0.002), S.place(np.full(2, a + t * 0.80), zs, -0.026)]); mb.add(P, [(0, 1, 3, 2), (2, 3, 5, 4)], M["jalousie"], flip_to=np.array([[0, side, 0]] * 2 + [[0.7, side, 0]] * 2 + [[1.0, 0, 0]] * 2, float)); mb.add(P[:2].tolist() + (P[:2] - [0, side * 0.024, 0]).tolist(), [(0, 1, 3, 2)], M["gitter"], flip_to=np.tile([-1.0, 0, 0], (4, 1)))
    for x in (x0 + 0.005, x1 - 0.005):
        for z in (z0 + 0.012, (z0 + z1) / 2, z1 - 0.012): schraube(mb, M["hahn"], S.place(np.array([x]), np.array([z]), 0.001)[0], S.normal(np.array([x]), np.array([z]))[0], 0.0055, 0.002)


def _schaltkasten(mb, M, S, side, g, d):
    """Schwarzer Kasten unten im Fensterband mit Verschluss und Schildern."""
    region(mb, S, g, M["rahmen"], KEIN, KEIN, off=-0.001); x0, z0, x1, z1 = g.bounds; c = (x0 + x1) / 2; wulst(mb, S, g, 0.006, 0.005, M["rahmen"], n=2, step=0.1); region(mb, S, g.buffer(-0.006), M["rahmen"], KEIN, KEIN, off=0.004); q = rrect(c - 0.028, z0 + 0.045, c + 0.028, z1 - 0.050, 0.006, 2); region(mb, S, q, M["nische"], KEIN, KEIN, off=0.0045); region(mb, S, rrect(c - 0.022, z0 + 0.050, c + 0.022, z0 + 0.105, 0.003, 2), M["weiss"], KEIN, KEIN, off=0.005); add_box(mb, M["schraube_dunkel"], (0.030, 0.014, 0.050), S.place(np.array([c]), np.array([z1 - 0.090]), 0.008)[0], r=0.004)
    for x in (x0 + 0.018, x1 - 0.018):
        for z in (z0 + 0.018, (z0 + z1) / 2, z1 - 0.018): schraube(mb, M["hahn"], S.place(np.array([x]), np.array([z]), 0.004)[0], np.array([0, side * 1.0, 0]), 0.0055, 0.002)


# ------------------------------------------------------------------ Türumfeld
def _tuerumfeld(mb, M, S, side, d):
    t = tuer(d=d); c = d * MA.TUER_C; to = t.intersection(box(-99, 0.44, 99, 9)); laibung(mb, S, to, 0.050, M["gummi"], step=0.25); laibung(mb, S, to, 0.065, M["tuer_rahmen"], step=0.25, off0=-0.050)
    b2, ti = MA.TUER_B / 2 - 0.014, D_BLATT + 0.005; innen_ = rrect(c - b2, -1.0, c + b2, MA.TUER_Z[1] - 0.014, 0.014, 3).intersection(box(-99, 0.44, 99, 9)); ring = to.difference(innen_)          # umlaufende Gummidichtung, an der die geschlossenen Blätter anliegen
    region(mb, S, ring, M["gummi"], KEIN, GB, off=-ti); region(mb, S, ring, M["gummi"], KEIN, GB, off=-ti - 0.010, innen=True); laibung(mb, S, innen_, 0.010, M["gummi"], step=0.25, off0=-ti); z0, z1 = MA.RINNE; xa, xb = sorted((d * (F3 + 0.045), d * (F2 - 0.045)))
    # Regenrinne über dem ganzen Türabschnitt
    prof = [(-0.002, z1 + 0.012), (0.005, z1 + 0.010), (0.024, z0 + 0.012), (0.027, z0), (0.020, z0 - 0.002), (0.006, z0 + 0.006), (-0.002, z0 + 0.004)]; n = len(prof); xs = np.array([xa, c, xb]); P = np.concatenate([S.place(np.full(n, x), np.array([b for _, b in prof]), np.array([a for a, _ in prof])) for x in xs]); m = P.reshape(3, n, 3).mean(1); mb.add(P, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(2) for j in range(n)], M["lack"], flip_to=P - np.repeat(m, n, 0))
    for i, e in ((0, -1.0), (2, 1.0)): mb.add(P[i * n:(i + 1) * n], [tuple(range(n))], M["lack"], flip_to=np.tile([e, 0, 0], (n, 1)))
    region(mb, S, box(xa + 0.004, z0 - 0.012, xb - 0.004, z0 + 0.006), M["gummi"], KEIN, KEIN, off=0.0100); [schraube(mb, M["schraube"], S.place(np.array([x]), np.array([(z0 + z1) / 2 + 0.006]), 0.0165)[0], np.array([0, side * 0.9, 0.43]), 0.006, 0.002) for x in np.linspace(xa + 0.10, xb - 0.10, 6)]
    # Schwelle, Laufschiene und Kasten des Schiebetritts unter der Tür
    add_box(mb, M["riffelblech"], (MA.TUER_B, 0.150, 0.014), (c, side * (MA.B - 0.120), MA.Z_NF - 0.007), r=0.003); add_box(mb, M["fuge"], (MA.TUER_B + 0.05, 0.02, 0.140), (c, side * (MA.B - 0.205), 0.515)); add_box(mb, M["unterflur_dunkel"], (1.400, 0.110, 0.030), (c, side * (MA.B - 0.115), 0.387), r=0.004); add_box(mb, M["unterflur_dunkel"], (1.040, 0.420, 0.120), (c, side * 0.930, 0.284), r=0.010)
    for x in (c - 0.46, c + 0.46): add_box(mb, M["unterflur_dunkel"], (0.040, 0.300, 0.110), (x, side * 1.060, 0.400), r=0.004)


def _verschluss(mb, M, S, x, z):
    """Einfüllstutzen: Bogennische in Wagenfarbe, darin schwarze Drehscheibe mit Griff (Fotos 650 728 und Heros)."""
    g = nische(x, z); wulst(mb, S, g.buffer(0.030, join_style=1).difference(g), 0.020, 0.0035, M["gruen"], n=2, step=0.05) if False else None; laibung(mb, S, g, 0.055, M["gruen"], step=0.05); region(mb, S, g, M["gruen"], KEIN, KEIN, off=-0.050); region(mb, S, rand_innen(g.buffer(0.028, join_style=1), 0.0035).intersection(box(-99, 0.773, 99, 9)), M["fuge"], KEIN, KEIN, off=0.0006); p = S.place(np.array([x]), np.array([z]), -0.050)[0]; n = np.array([0, S.side * 1.0, 0]); T = mat4(frame_from_axis(n), p)
    add_lathe(mb, M["gummi"], [(0.0, 0.036), (0.056, 0.036), (0.066, 0.030), (0.069, 0.004), (0.076, 0.0)], 26, T); add_box(mb, M["gummi"], (0.150, 0.030, 0.040), p + n * 0.044, r=0.008); add_box(mb, M["hahn"], (0.050, 0.003, 0.010), p + n * 0.060, r=0.001)


def _gitter_oben(mb, M, S, x0, x1):
    z0, z1 = MA.GITTER_OZ; g = rrect(x0, z0, x1, z1, 0.010, 2); region(mb, S, g, M["nische"], KEIN, GB, off=0.0008); r = g.difference(box(x0 + 0.020, z0 + 0.018, x1 - 0.020, z1 - 0.018)); region(mb, S, r, M["lack"], KEIN, GB, off=0.004); wulst(mb, S, g.buffer(0.002), 0.002, 0.004, M["lack"], n=1, step=0.5); n = 25; t = (x1 - x0 - 0.040) / n; zs = np.linspace(z0 + 0.018, z1 - 0.018, 3)
    for i in range(n): a = x0 + 0.020 + t * (i + 0.18); P = np.concatenate([S.place(np.full(3, a), zs, 0.0012), S.place(np.full(3, a + t * 0.30), zs, 0.006), S.place(np.full(3, a + t * 0.62), zs, 0.0012)]); mb.add(P, [(j, j + 1, j + 4, j + 3) for j in (0, 1, 3, 4)], M["alu"], flip_to=np.tile([0, S.side * 1.0, 0.1], (9, 1)))


def _kleinteile(mbs, M, S, side):
    """Gitter, Lautsprecher, Schlüsselkästen, Einfüllstutzen, Klappen, Leuchtmelder, Griffmulden."""
    mb = mbs["kasten"]; L = links(side); at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]; nn = lambda z: S.normal(np.array([0.0]), np.array([z]))[0]; tx = lambda x, z, o=0.0: mat4(frame_from_axis(nn(z)), at(x, z, o))
    for a, b in MA.GITTER_O: _gitter_oben(mb, M, S, *sorted((L * a, L * b)))
    for x in (MA.LAUTSPRECHER[0][0], -MA.LAUTSPRECHER[0][0], -0.253 * -L):          # Außenlautsprecher: quadratischer Rahmen, rundes Gitter
        z, a = MA.LAUTSPRECHER[1], 0.060; q = rrect(x - a, z - a, x + a, z + a, 0.006, 2); region(mb, S, q.difference(Point(x, z).buffer(0.046)), M["lack"], KEIN, KEIN, off=0.003); wulst(mb, S, q.buffer(0.002), 0.002, 0.003, M["fuge"], n=1, step=0.2); add_lathe(mb, M["gewebe"], [(0.0, 0.006), (0.030, 0.005), (0.046, 0.001)], 18, tx(x, z, 0.0))
    for d in (1, -1):
        li = d == L          # linkes Wagenende von außen
        if li:
            for (a, b, c, e), innen in zip(MA.SCHLUESSEL, ("griff", "schloss")):
                q = spx(rrect(a, c, b, e, 0.010, 3), d); region(mb, S, rand_innen(q, 0.004), M["fuge"], KEIN, KEIN, off=0.0006); x = d * (a + b) / 2; z = (c + e) / 2
                if innen == "griff": region(mb, S, rrect(x - 0.030, z - 0.052, x + 0.030, z + 0.052, 0.010, 3), M["nische"], KEIN, KEIN, off=0.0009); add_box(mb, M["schraube_dunkel"], (0.040, 0.016, 0.060), at(x, z - 0.012, 0.010), r=0.005)
                else: add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.010), (0.013, 0.009), (0.016, 0.0)], 14, tx(x, z - 0.015)); add_box(mb, M["schraube_dunkel"], (0.016, 0.010, 0.045), at(x, z - 0.030, 0.008), r=0.003)
        _verschluss(mb, M, S, d * (MA.RUNDE[0][0] if li else 9.830), MA.RUNDE[0][1])
        if li: pass
        # Türabschnitt: Notentriegelung (orange), Griffmulde mit Vierkant
        x = d * 6.800; region(mb, S, box(x - 0.012, 1.165, x + 0.012, 1.225), M["orange_licht"], KEIN, KEIN, off=0.0012); region(mb, S, rrect(x - 0.022, 0.885, x + 0.022, 0.985, 0.004, 2), M["nische"], KEIN, KEIN, off=0.0009); add_box(mb, M["hahn"], (0.040, 0.012, 0.016), at(x, 0.892, 0.004), r=0.002)
        region(mb, S, rrect(d * 8.030 - 0.018, 0.900, d * 8.030 + 0.018, 0.960, 0.012, 3), M["nische"], KEIN, KEIN, off=0.0009)          # Handöffner
        # Leuchtmelder und Steckdose im Streifen über dem Drehgestell
        a, b, c, e = MA.MELDER; q = spx(box(a, c, b, e), d); region(mb, S, q, M["fuge"], KEIN, KEIN, off=0.0008); [region(mb, S, box(x - 0.012, c + 0.010, x + 0.012, e - 0.010), M["weiss"], KEIN, KEIN, off=0.0014) for x in (d * (a + 0.030), d * (b - 0.030))]
        for x in (d * 7.10, d * 7.72):
            for z in (0.720, 0.615): schraube(mb, M["schraube_dunkel"], at(x, z), nn(z), 0.0075, 0.002)
        for x in (d * 10.180, d * 10.500): add_box(mb, M["hahn"], (0.060, 0.006, 0.012), at(x, 0.752, 0.002), r=0.002)          # Klammern der Schürze am Kopfstoß
        add_box(mb, M["hahn"], (0.030, 0.012, 0.085), at(d * 10.330, 1.300, 0.0) - [0, side * 0.004, 0], r=0.003) if False else None
    a, b, c, e = MA.KLAPPE_M; q = rrect(a, c, b, e, 0.028, 4); region(mb, S, rand_innen(q, 0.005), M["fuge"], KEIN, GB, off=0.0008)
    for x in (a + 0.10, b - 0.10): region(mb, S, box(x - 0.050, e - 0.004, x + 0.050, e + 0.004), M["fuge"], KEIN, KEIN, off=0.0010)


# ------------------------------------------------------------------ Türblätter
def tuerblatt(M, side, d, teil, sch=None):
    """Ein Türblatt der Doppeltür bei x = d * 5,660; teil = +1 liegt bei größerem x. Rückgabe (Netz, Tasterlicht)."""
    S = S_[side]; mb, li, gl = MeshBuilder(), MeshBuilder(), None; c = d * MA.TUER_C; b2 = MA.TUER_B / 2; z0, z1 = MA.TUER_Z; h = MA.TUER_DICHTUNG / 2; g = rrect(c - b2, z0 - 0.05, c + b2, z1, 0.022, 4).intersection(box(-99, z0, 99, 9)).intersection(box(c, 0, 99, 9) if teil > 0 else box(-99, 0, c, 9)); x = lambda q: c + teil * q
    f0, f1, fz0, fz1 = MA.TUER_FENSTER; a, b = sorted((x(f0), x(f1))); f = rrect(a, fz0, b, fz1, 0.030, 4); i = rrect(a + 0.022, fz0 + 0.022, b - 0.022, fz1 - 0.022, 0.016, 3); gummi = box(*[v for p in [sorted((x(0), x(h)))] for v in (p[0], 0, p[1], 9)]).intersection(g); blatt = g.difference(f).difference(gummi)
    region(mb, S, blatt, M["tuer"], KEIN, GB, off=-0.002); region(mb, S, gummi, M["gummi"], KEIN, GB, off=-0.001); region(mb, S, g.difference(f), M["tuer_innenseite"], KEIN, GB, off=-D_BLATT, innen=True); _schmal(mb, S, g, D_BLATT - 0.002, M["gummi"], -0.002)
    region(mb, S, f.difference(i), M["rahmen"], KEIN, GB, off=-0.0005); region(mb, S, f.difference(i), M["rahmen"], KEIN, GB, off=-D_BLATT - 0.001, innen=True); laibung(mb, S, i, D_BLATT, M["rahmen"], step=0.4, off0=-0.0015); region(mb, S, i, M["glas_hc"], KEIN, GB, off=-0.005); region(mb, S, i, M["glas_klar"], KEIN, GB, off=-0.034, innen=True)
    at = lambda q, z, o=0.0: S.place(np.array([q]), np.array([z]), o)[0]; nrm = lambda z: S.normal(np.array([c]), np.array([z]))[0]

    def taster(z, innen=False):
        s = -1 if innen else 1; n = nrm(z) * s; o = -D_BLATT if innen else -0.002; T = mat4(frame_from_axis(n), at(x(0.118), z, o)); add_lathe(mb, M["hahn"], [(0.034, 0.010), (0.041, 0.012), (0.046, 0.008), (0.047, 0.0)], 22, T); add_lathe(mb, M["schraube_dunkel"], [(0.0, 0.0125), (0.018, 0.0120), (0.024, 0.0100)], 18, T); add_lathe(li, M["licht_taster"], [(0.024, 0.0100), (0.030, 0.0105), (0.034, 0.0100)], 20, T)
    if teil == (1 if side < 0 else -1): taster(1.310); taster(1.460); taster(1.310, True)          # rechtes Blatt von außen, zwei Taster (Foto 650 728)
    else: add_lathe(mb, M["fuge"], [(0.0, 0.0012), (0.011, 0.0012)], 12, mat4(frame_from_axis(nrm(1.30)), at(x(0.118), 1.300, -0.002)), smooth=False)
    zs = np.linspace(1.00, 1.90, 5); P = S.place(np.full(5, x(0.150)), zs, -D_BLATT - 0.050); tube(mb, M["stange_gelb"] if "stange_gelb" in M else M["edelstahl"], fillet_path([at(x(0.150), 1.00, -D_BLATT)] + list(P) + [at(x(0.150), 1.90, -D_BLATT)], 0.03), 0.014, 8)
    if sch: sch.tuer(mb, S, side, (a + b) / 2, teil, c)
    return mb, li


def _schmal(mb, S, g, t, mat, off0):
    for p in bau.as_polys(g):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), 0.30); n = len(c); a = S.place(c[:, 0], c[:, 1], off0); b = S.place(c[:, 0], c[:, 1], off0 - t); q = np.roll(c, -1, 0) - np.roll(c, 1, 0); w = np.stack([q[:, 1], 0 * q[:, 0], -q[:, 0]], 1); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=np.concatenate([w, w]))


OEFFNEN_AUS, OEFFNEN_SCHIEBEN = 0.070, 0.625


def baue_tueren(M, parent, coll=None, sch=None):
    """Acht Türblätter als eigene Objekte. Rückgabe [(Objekt, Tasterlicht, Türname, d, side)]."""
    out = []
    for side in (1, -1):
        for d in (1, -1):
            tn = f"Tuer_{'L' if side > 0 else 'R'}{'1' if d > 0 else '2'}"
            for teil in (1, -1):
                mb, li = tuerblatt(M, side, d, teil, sch); c = np.array([d * MA.TUER_C + teil * 0.408, side * 1.43, 1.65]); mb.localize(c); nm = tn + ("_vorn" if teil > 0 else "_hinten"); ob = mb.build(nm, coll, parent); set_frame(ob, c); ob["oeffnen_aus"] = [0.0, side * OEFFNEN_AUS, 0.0]; ob["oeffnen_schieben"] = [teil * OEFFNEN_SCHIEBEN, 0.0, 0.0]; l = None
                if len(li): li.localize(c); l = li.build(nm + "_Taster", coll, ob)
                out.append((ob, l, tn, d, side))
    return out


def baue_tritte(M, parent, coll=None):
    """Schiebetritte unter den Türen, eingefahren."""
    out = []
    for side in (1, -1):
        for d in (1, -1):
            mb = MeshBuilder(); z = 0.452; y = MA.B - 0.060; b = 1.360; add_box(mb, M["riffelblech"], (b, 0.300, 0.024), (0, -side * 0.150, 0), r=0.004); add_box(mb, M["gelb"], (b, 0.030, 0.002), (0, -side * 0.018, 0.0130)); add_box(mb, M["gummi"], (b, 0.010, 0.030), (0, 0, -0.001), r=0.003); o = mb.build(f"Schiebetritt_{'L' if side > 0 else 'R'}{'1' if d > 0 else '2'}", coll, parent); set_frame(o, np.array([d * MA.TUER_C, side * y, z])); o["ausfahren"] = [0.0, side * 0.215, 0.0]; out.append((o, f"Tuer_{'L' if side > 0 else 'R'}{'1' if d > 0 else '2'}"))
    return out


# ------------------------------------------------------------------ Dachhaut, schwarze Fugenringe
def dachhaut(mb, M):
    D = FL.Dach(); C = FL.C_DACH; stoss_ = unary_union([box(x - 0.004, -C, x + 0.004, C) for x in (-4.250, 0.0, 4.247)]); f = box(-(F1 - 0.0095), -C, F1 - 0.0095, C); region(mb, D, f, M["dach"], np.arange(-10, 10.1, 2.5), FL.GC); region(mb, D, stoss_, M["fuge"], KEIN, FL.GC, off=0.0012)
    for s in (1, -1): a = F1 - 0.0095; region(mb, D, box(-a, *sorted((s * (C - 0.014), s * C))[:1], a, sorted((s * (C - 0.014), s * C))[1]), M["dach"], np.arange(-10, 10.1, 2.5), KEIN, off=-0.004); region(mb, S_[s], box(-a, FL.Z_T - 0.014, a, FL.Z_T), M["dach"], np.arange(-10, 10.1, 2.5), KEIN, off=-0.004)          # Streifen hinter der Naht zwischen Dach und Seitenwand


def fugenringe(mb, M):
    """Schwarze Gummiprofile an den Stößen, laufen über das Dach (Kopfstoß 19 mm, Türabschnitte 16 mm)."""
    for x in [s * v for v in MA.FUGEN for s in (1, -1)]:
        h = FL.halbprofil(0.34, x); q = np.vstack([h, h[-2::-1] * [-1, 1]]); d = np.gradient(q, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.where((n * (q - [0, 2.0])).sum(1) < 0, -1, 1)[:, None]
        kopf = abs(abs(x) - F1) < 0.1; b = 0.0095 if kopf else 0.008; zu = 0.318 if kopf else 0.492; m = q[:, 1] >= zu - 0.03; Q, N = q[m], n[m]; r = len(Q)
        for off, bb, mat in ((-0.010, b + 0.002, "fuge"), (0.0012, b, "gummi")) if not kopf else ((-0.009, b + 0.030, "gummi"),):          # breiter als die Fuge, sonst sieht man schräg daran vorbei in den Wagen
            P = np.concatenate([np.column_stack([np.full(r, x + s * bb), Q + N * off]) for s in (-1, 1)]); mb.add(P, [(i, i + 1, r + i + 1, r + i) for i in range(r - 1)], M[mat], flip_to=np.tile(np.column_stack([np.zeros(r), N]), (2, 1)))


def baue_kasten(mbs, M):
    for s in (1, -1): seitenwand(mbs, M, s)
    dachhaut(mbs["dach"], M); fugenringe(mbs["dach"], M)
