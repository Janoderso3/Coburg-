"""Wagenkästen des Talent 2: Seitenwände mit Fensterband, Fenstern, Tür- und Führerstandstüröffnung, Unterflurkasten, Dachhaut,
Wagenenden, Faltenbalg, Türblätter als eigene Objekte. Maße: masse442 (Fotos 442 270, Zeichnungen 442 / 3442 / 8442)."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen442 as FL
import bau
import masse442 as MA
import kopf442 as KF
from bau import MeshBuilder, add_box, add_lathe, mat4, rrect, set_frame, smooth_poly
from flaechen442 import laibung, W, Z_ROT
from kopfhc import schraube
from wagen import region, rand_innen

GB = np.concatenate([np.arange(0.40, 3.45, 0.22), [3.45, 3.53]])
KEIN = np.array([])
D_BLATT = 0.046                                        # Dicke der Türblätter


def ga(w, fein=1):
    """Teilung längs: am Kopfstoß fein, sonst alle 1,25 m (kurze Dreiecke, damit in Grafikkarten keine Haarrisse entstehen)."""
    g = np.arange(-7.5, 7.6, 1.25)
    return np.sort(np.concatenate([g, MA.xe(np.arange(2.86, 3.30, 0.08 * fein))])) if w.end else g


def fuge(pts, b=0.008): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


# ------------------------------------------------------------------ Umrisse (x, z)
def umriss(w):
    """Seitenwand mit Unterkante: Drehgestellausschnitt vorn, Unterflurkasten, Schürze, Ausschnitt am Jakobsdrehgestell."""
    zr, zu = MA.ROT_N, MA.Z_SCHUERZE; a, b = MA.AUSSCHNITT_J; schraeg = lambda s0, d: [(s0 + d * b, zu), (s0 + d * (b - 0.07), zu + 0.03), (s0 + d * (a + 0.10), zr - 0.06), (s0 + d * a, zr)]
    if w.end:
        k = MA.KASTEN_UF; u = [(MA.S_KOPF, 0.896), (4.900, 0.898), (5.150, 0.950), (5.450, MA.Z_KASTEN_O), (k[0], MA.Z_KASTEN_O), (k[1], zu)] + schraeg(MA.L_EW, -1) + [(MA.L_EW - MA.L_FUGE / 2, zr)]
    else: h = MA.L_FUGE / 2; u = [(h, zr)] + schraeg(0.0, 1)[::-1] + schraeg(MA.L_MW, -1) + [(MA.L_MW - h, zr)]
    return Polygon([(w.f(u[0][0]), Z_ROT)] + [(w.f(p), q) for p, q in u] + [(w.f(u[-1][0]), Z_ROT)]).buffer(0)


def fenster_polygon(q): return rrect(q[0], q[2], q[1], q[3], MA.F_R, 6)


def tuer_polygon(w, m=0.0):
    x0, x1 = w.tuer; return rrect(x0 + m, w.tuer_u + m, x1 - m, MA.TUER_O - m, 0.045, 5)


def fst_polygon(m=0.0): a, b, c, d = MA.FST_TUER; return rrect(MA.xe(b) + m, c + m, MA.xe(a) - m, d - m, 0.055 - m * 0.5, 5)


def endkappe():
    """Dunkle Öffnung am hinteren Ende des Unterflurkastens (nur rechte Wagenseite, Foto 442 270)."""
    k = MA.KASTEN_UF; r, o, u = 0.090, 0.872, MA.Z_SCHUERZE; f = MA.xe; x = [(f(k[2]), u), (f(k[2]), o)] + [(f(k[3] - 0.012 - r + r * math.sin(t)), o - r + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)] + [(f(k[3] - 0.012), u)]; return Polygon(x).buffer(0)


def tuer_mitte(w): return (w.tuer[0] + w.tuer[1]) / 2


def farbflaechen(w):
    """Lackflächen in Vorrangreihenfolge (Fläche, Material)."""
    L = 40.0; out = [(box(-L, -1, L, MA.ROT_N), "leiste")]
    if w.end: xt = tuer_mitte(w); out += [(box(xt, MA.BAND_H[0], MA.xe(MA.S_KOPF) + 1, MA.BAND_H[1]), "band"), (box(-L, MA.BAND_N[0], xt, MA.BAND_N[1]), "band")]
    else: out.append((box(-L, MA.BAND_N[0], L, MA.BAND_N[1]), "band"))
    return out


# ------------------------------------------------------------------ Seitenwand
def seitenwand(mbs, w, M, side):
    S = FL.Seite(side, w.end); mb, gl = mbs["kasten"], mbs["glas"]; U = umriss(w); A = ga(w); fen = w.fenster(side); P = [fenster_polygon(q) for q in fen]; tue = tuer_polygon(w); weg = P + [tue]
    if w.end: weg += [fst_polygon()] + ([endkappe()] if side < 0 else [])
    wand = U.difference(unary_union(weg)); fg = fugen(w, side); region(mb, S, wand.intersection(fg), M["fuge"], A, GB, off=-0.004); rest = wand.difference(fg)
    for g, mat in farbflaechen(w): region(mb, S, rest.intersection(g), M[mat], A, GB); rest = rest.difference(g)
    region(mb, S, rest, M["lack"], A, GB); s = lambda q: q[4]; _hinterlegung(mb, w, M, S, U, fen, A)
    for q, p in zip(fen, P):
        k = w.art if w.end else w.name
        _fenster(mb, gl, M, S, q, p, any(abs(s(q) - v) < 0.02 for v in MA.KIPP[k]), abs(s(q) - MA.ANZEIGE[k]) < 0.02)
    laibung(mb, S, tue, 0.10, M["tuer_rahmen"], step=0.12); region(mb, S, tue.difference(tuer_polygon(w, 0.018)), M["gummi"], KEIN, GB, off=-0.016)
    _umkantung(mb, M, S, U, side, w); _tuerumfeld(mb, w, M, S, side); _kleinteile(mbs, w, M, S, side)
    if w.end: _unterflurkasten(mb, w, M, S, side); _fst_umfeld(mbs, w, M, S, side)


def _hinterlegung(mb, w, M, S, U, fen, A):
    """Zweite Lage 12 mm hinter der Haut in denselben Farben: verdeckt feinste Nähte, durch die sonst Innenlicht scheint."""
    m = 0.006; r = lambda g: box(g.bounds[0] - m, g.bounds[1] - m, g.bounds[2] + m, g.bounds[3] + m); weg = [box(q[0] - m, q[2] - m, q[1] + m, q[3] + m) for q in fen] + [r(tuer_polygon(w))] + ([r(fst_polygon())] + ([endkappe().buffer(m)] if S.side < 0 else []) if w.end else []); rest = U.buffer(-0.004, join_style=2).difference(unary_union(weg))
    for g, mat in farbflaechen(w) + [(U.buffer(1.0), "lack")]: region(mb, S, rest.intersection(g), M[mat], ga(w, 2), GB, off=-0.012); rest = rest.difference(g)
    a, _, b, _ = U.bounds; y = float(W(Z_ROT)); x = np.linspace(a + 0.002, b - 0.002, 15); P = np.array([(q, S.side * v, z) for v, z in ((y - 0.012, 3.552), (y - 0.016, 3.578), (y - 0.052, 3.598)) for q in x]); k = len(x)
    mb.add(P, [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(2) for i in range(k - 1)], M["lack"], flip_to=np.tile([0, S.side * 1.0, 0.5], (len(P), 1)))          # Streifen hinter der Dachkante


def fugen(w, side):
    """Klappen des Unterflurkastens: breite Fuge oben, senkrechte Fuge, hinten eine gerundete Ecke (Pressefoto 718912)."""
    if not w.end: return Polygon()
    f = MA.xe; k = MA.KASTEN_UF; o, r = MA.Z_KLAPPE, 0.115; e = k[3] - 0.004; bogen = [(f(e - r + r * math.sin(t)), o - r + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 9)]; s = MA.FUGE_UF[side]
    return unary_union([fuge([(f(5.46), o), (f(e - r), o)], 0.009), fuge(bogen, 0.006), fuge([(f(e), o - r + 0.001), (f(e), 0.30)], 0.004), fuge([(f(s), 0.30), (f(s), o)], 0.006)] + ([fuge([(f(7.900), 0.30), (f(7.900), o)], 0.004)] if side < 0 else []))


def _umkantung(mb, M, S, U, side, w):
    """Unterkante 60 mm und Wagenende 45 mm nach innen gekantet."""
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(U, 1.0).exterior.coords), 0.6); n = len(c); a = S.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 1] -= side * 0.06; xk = MA.xe(MA.S_KOPF) if w.end else 99
    for unten, mat in ((True, "leiste"), (False, "lack")):
        F, V = [], np.zeros((2 * n, 3))
        for i in range(n):
            j = (i + 1) % n; m = (c[i, 1] + c[j, 1]) / 2
            if m > Z_ROT - 1e-3 or c[i, 0] > xk - 1e-4 and c[j, 0] > xk - 1e-4 or (m < MA.ROT_N + 0.002) != unten: continue
            d = c[j] - c[i]; v = np.array([d[1], 0, -d[0]]); F.append((i, j, n + j, n + i))
            for q in (i, j, n + i, n + j): V[q] += v
        if F: mb.add(np.concatenate([a, b]), F, M[mat], flip_to=V)


def rundkante(mb, S, p, mat, r=0.0075, n=2):
    """Gerundete Blechkante um ein Fenster; spiegelt den Himmel als feine helle Linie (Pressefoto 718134)."""
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), 0.28); m = len(c); d = np.roll(c, -1, 0) - np.roll(c, 1, 0); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.stack([-d[:, 1], d[:, 0]], 1); N0 = S.normal(c[:, 0], c[:, 1]); q = S.surface(c[:, 0] + e[:, 0] * 1e-3, c[:, 1] + e[:, 1] * 1e-3) - S.surface(c[:, 0], c[:, 1]); q /= np.linalg.norm(q, axis=1)[:, None]; P, N = [], []
    for t in np.linspace(math.pi / 2, 0.12, n + 1): b = r * math.cos(t); P.append(S.place(c[:, 0] + e[:, 0] * b, c[:, 1] + e[:, 1] * b, -r * (1 - math.sin(t)))); N.append(q * math.cos(t) + N0 * math.sin(t))
    N = np.concatenate(N); mb.add(np.concatenate(P), [(k * m + i, k * m + (i + 1) % m, (k + 1) * m + (i + 1) % m, (k + 1) * m + i) for k in range(n) for i in range(m)], mat, normals=N, flip_to=N)


def _fenster(mb, gl, M, S, q, p, kipp, anzeige):
    """Bündig geklebtes Fenster mit schwarzem Siebdruckrand; Klappflügel oben mit eigenem Rahmen; Zugzielanzeige hinter dem oberen Glasrand."""
    r = MA.F_RAHMEN; x0, x1, z0, z1 = q[:4]; i = rrect(x0 + r, z0 + r, x1 - r, z1 - r, MA.F_R - 0.018, 5); rundkante(mb, S, p, M["band"]); region(mb, S, p.buffer(-0.003).difference(i), M["rahmen"], KEIN, GB, off=-0.0045); glas = i
    if kipp:
        zt = z1 - 0.300; k0 = box(x0, zt - 0.018, x1, z1).intersection(i); k1 = rrect(x0 + r + 0.030, zt + 0.022, x1 - r - 0.030, z1 - r - 0.026, 0.030, 4); region(mb, S, k0.difference(k1), M["rahmen"], KEIN, GB, off=0.004); laibung(mb, S, k1, 0.010, M["rahmen"], step=0.3, off0=0.004); laibung_aussen(mb, S, k0, 0.010, M["rahmen"], 0.004)
        for g in (rand_innen(k1.buffer(0.014, join_style=1), 0.004), box(x0 + r, zt - 0.018, x1 - r, zt - 0.013)): region(mb, S, g, M["alu"], KEIN, GB, off=0.0052)
        glas = i.difference(k0).union(k1)
    region(gl, S, glas, M["glas_hc"], KEIN, GB, off=-0.0035); region(gl, S, glas, M["glas_klar"], KEIN, GB, off=-0.024, innen=True); laibung(mb, S, i, 0.050, M["rahmen"], step=0.3, off0=-0.0035)
    if anzeige: a = anzeige_rechteck(q, S.side); g = box(a[0] - 0.030, a[2] - 0.026, a[1] + 0.030, z1 - r); region(mb, S, g.difference(box(a[0], a[2], a[1], a[3])), M["rahmen"], KEIN, GB, off=-0.030); region(mb, S, box(a[0], a[2], a[1], a[3]), M["anzeige_feld"], KEIN, GB, off=-0.036); region(mb, S, g, M["rahmen"], KEIN, GB, off=-0.095, innen=True); laibung_aussen(mb, S, g, 0.065, M["rahmen"], -0.030)


def anzeige_rechteck(q, side):
    """LED-Feld der seitlichen Zugzielanzeige (x0, x1, z0, z1), 0,80 x 0,12 m, vom Betrachter aus links im Fenster (Pressefoto 718134)."""
    x = q[1] - 0.898 if side > 0 else q[0] + 0.098; return (x, x + 0.800, q[3] - 0.205, q[3] - 0.085)


# ------------------------------------------------------------------ Tür: Regenrinne, Schwelle, Trittkästen
def _tuerumfeld(mb, w, M, S, side):
    c = tuer_mitte(w); L = MA.RINNE_L; xs = np.linspace(c - L / 2, c + L / 2, 3); rinne(mb, M, S, xs, MA.RINNE_Z, M["lack"]); at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]; zt = w.tuer_u
    # Schwelle nach Pressefoto 718912: dunkle Dichtung unter dem Türblatt, helle Kante, darunter der Schlitz des Schiebetritts
    add_box(mb, M["riffelblech"], (1.44, 0.135, 0.014), (c, side * (float(W(zt)) - 0.080), zt - 0.004), r=0.004); add_box(mb, M["schraube_dunkel"], (1.450, 0.012, 0.016), at(c, zt - 0.006, 0.001), r=0.003, rot=neigung(S, zt)); add_box(mb, M["alu"], (1.470, 0.010, 0.009), at(c, zt - 0.019, 0.002), r=0.002, rot=neigung(S, zt))
    for z, h in tritt_lagen(w): region(mb, S, rrect(c - 0.755, z - h / 2, c + 0.755, z + h / 2, 0.006, 3), M["fuge"], KEIN, GB, off=0.0008)          # Schlitze der ausfahrbaren Tritte
    if side != MA.NOT_SEITE[w.name]: return          # Notentriegelung außen je Wagen nur auf einer Seite (Einsatzmerkblatt 442, Bild 1)
    x = MA.xe(MA.KLAPPE_NOT["end"]) if w.end else MA.xm(MA.KLAPPE_NOT[w.name]); _notklappe(mb, M, S, x, 0.906)


def _notklappe(mb, M, S, x, z):
    """Notentriegelung außen: rote Schale mit vier Schrauben, links die Klappe, rechts die Griffmulde (Bild im Einsatzmerkblatt 442)."""
    b, h = 0.232, 0.114; n = S.normal(np.array([x]), np.array([z]))[0]; u = np.array([-S.side, 0.0, 0.0]); v = np.cross(n, u); v = v if v[2] > 0 else -v; o = S.surface(np.array([x]), np.array([z]))[0] + n * 0.0005; B = np.column_stack([u, v, n]); r = rrect(-b / 2, -h / 2, b / 2, h / 2, 0.010, 3); m = rrect(-b / 2 + 0.026, -h / 2 + 0.015, b / 2 - 0.020, h / 2 - 0.015, 0.008, 2)
    bau.extrude_2d(mb, M["griff_rot"], r.difference(m), 0.007, bau.plane_map(o, u, v, n)); bau.extrude_2d(mb, M["rot_notruf"], m, 0.0008, bau.plane_map(o, u, v, n)); add_box(mb, M["griff_rot"], (0.128, 0.076, 0.009), o + n * 0.0060 - u * 0.022, r=0.003, seg=1, rot=B)
    for i in (-1, 1):
        for j in (-1, 1): schraube(mb, M["schraube"], o + u * i * (b / 2 - 0.009) + v * j * (h / 2 - 0.009) + n * 0.0065, n, 0.005, 0.0015)
        add_box(mb, M["weiss"], (0.013, 0.007, 0.008), o - u * 0.079 + v * i * 0.0395 + n * 0.0055, r=0.002, seg=1, rot=B)


def tritt_lagen(w): return ((w.tuer_u - 0.044, 0.034), (w.tuer_u - 0.270, 0.034)) if not w.wc else ((w.tuer_u - 0.044, 0.034),)


def baue_tritte(M, w, name, parent, coll=None):
    """Ausfahrbare Trittstufen unter den Türen (Franken-Thüringen-Express: zwei je Tür, am niedrigen Einstieg eine), eingefahren."""
    out = []; c = tuer_mitte(w)
    for side in (1, -1):
        mb = MeshBuilder(); S = FL.Seite(side)
        for z, h in tritt_lagen(w):
            y = float(W(z)); p = S.place(np.array([c]), np.array([z]), 0.001)[0]; add_box(mb, M["riffelblech"], (1.46, 0.014, h - 0.012), p, r=0.003, rot=neigung(S, z)); add_box(mb, M["riffelblech"], (1.44, 0.300, 0.018), (c, side * (y - 0.155), z), r=0.003); add_box(mb, M["gelb"], (1.44, 0.030, 0.0015), (c, side * (y - 0.030), z + 0.0096))
        o = mb.build(f"{name}_Tritt_{'L' if side > 0 else 'R'}", coll, parent); o["ausfahren"] = [0.0, side * 0.240, 0.0]; out.append(o)
    return out


def neigung(S, z):
    """Drehmatrix für kleine Bauteile, die der Wandneigung in der Höhe z folgen."""
    n = S.normal(np.array([0.0]), np.array([z]))[0]; a = math.atan2(n[2], n[1] * S.side); return bau.rot_x(a * S.side)


def rinne(mb, M, S, xs, z, mat=None):
    """Regenrinne: Winkelprofil über der Tür, an den Fahrgasttüren rot (Pressefoto 718912)."""
    mat = mat or M["gummi"]
    prof = [(-0.004, 0.030), (0.004, 0.030), (0.026, 0.004), (0.030, -0.008), (0.022, -0.012), (0.004, -0.004), (-0.004, -0.004)]; n = len(prof); P = np.concatenate([S.place(np.full(n, x), np.array([z + b for _, b in prof]), np.array([a for a, _ in prof])) for x in xs]); m = P.reshape(len(xs), n, 3).mean(1); V = P - np.repeat(m, n, 0); V[:, 0] = 0
    mb.add(P, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n)], mat, flip_to=V)
    for i, d in ((0, -1.0), (len(xs) - 1, 1.0)): mb.add(P[i * n:(i + 1) * n], [tuple(range(n))], mat, flip_to=np.tile([d if xs[-1] > xs[0] else -d, 0, 0], (n, 1)))


# ------------------------------------------------------------------ Unterflurkasten vor der Tür
def _unterflurkasten(mb, w, M, S, side):
    f = MA.xe; k = MA.KASTEN_UF; o = MA.Z_KLAPPE
    for s in MA.RIEGEL[side]: _riegel(mb, M, S, f(s), o - 0.006)
    for s in (6.05, 7.05, 8.40, 9.75): schraube(mb, M["schraube_dunkel"], S.place(np.array([f(s)]), np.array([0.452]), 0.0)[0], S.normal(np.array([f(s)]), np.array([0.452]))[0], 0.014, 0.004)
    # flache Sicke in der roten Wand vor der Tür
    x = np.linspace(w.tuer[1] + 0.045, f(3.960), 8); prof = ((1.1505, 0.0), (1.1535, -0.0022), (1.1615, -0.0022), (1.1645, 0.0)); P = np.concatenate([S.place(x, np.full(8, z), 0.0008 + d) for z, d in prof]); mb.add(P, [(i * 8 + j, i * 8 + j + 1, i * 8 + j + 9, i * 8 + j + 8) for i in range(3) for j in range(7)], M["lack"], flip_to=np.tile([0, side, 0], (32, 1)))
    if side > 0:          # kleines Gitter vor dem Fahrmotorlüfter (Zeichnung 442)
        g = rrect(f(7.220), 0.600, f(6.980), 0.800, 0.015, 3); region(mb, S, g, M["nische"], KEIN, KEIN, off=0.0008)
        for z in np.arange(0.614, 0.780, 0.028): add_box(mb, M["gitter"], (0.222, 0.006, 0.014), S.place(np.array([f(7.100)]), np.array([z + 0.007]), 0.003)[0], r=0.0, rot=neigung(S, z))
        return
    g = endkappe(); laibung(mb, S, g, 0.030, M["fuge"], step=0.08); region(mb, S, g, M["nische"], KEIN, GB, off=-0.040)
    for z in np.arange(0.430, 0.850, 0.045):          # Lamellen der Öffnung
        q = box(f(k[3]) + 0.01, z, f(k[2]) - 0.01, z + 0.026).intersection(g.buffer(-0.012)); region(mb, S, q, M["gitter"], KEIN, KEIN, off=-0.012); laibung_aussen(mb, S, q, 0.022, M["gitter"], -0.012)
    region(mb, S, rrect(f(7.760), 0.876, f(6.870), 0.906, 0.012, 3), M["fuge"], KEIN, KEIN, off=0.0010); region(mb, S, rand_innen(rrect(f(7.780), 0.862, f(6.850), 0.920, 0.018, 3), 0.005), M["fuge_rot"], KEIN, KEIN, off=0.0012)          # Griffmulde


def _riegel(mb, M, S, x, z):
    """Drehriegel einer Klappe: verchromte Walze mit Vierkantschraube in dunkler Mulde unter der Klappenfuge."""
    l = 0.062; g = Polygon([(x - l, z), (x + l, z), (x + l, z - 0.030), (x + l * 0.55, z - 0.046), (x - l, z - 0.050)]); t = -1.0 if S.side > 0 else 1.0
    if t > 0: g = shapely.affinity.scale(g, xfact=-1, origin=(x, z))
    region(mb, S, g, M["fuge"], KEIN, KEIN, off=0.0009); R = neigung(S, z); p = lambda dx, dz, o: S.place(np.array([x + dx]), np.array([z + dz]), o)[0]
    bau.cylinder(mb, M["edelstahl"], p(-l + 0.008, -0.017, 0.0045), p(l - 0.012, -0.017, 0.0045), 0.0125, 12); add_box(mb, M["edelstahl"], (0.070, 0.004, 0.014), p(t * -0.012, -0.036, 0.0025), r=0.0015, rot=R); add_box(mb, M["schraube_dunkel"], (0.004, 0.012, 0.012), p(t * (l - 0.006), -0.017, 0.0045), r=0.002, rot=R)


# ------------------------------------------------------------------ Umfeld der Führerstandstür
def _fst_umfeld(mbs, w, M, S, side):
    """Öffnung der Führerstandstür, Regenrinne, Griffstangen, Trittbügel, Außenkamera."""
    mb = mbs["kasten"]; g = fst_polygon(); laibung(mb, S, g, 0.075, M["tuer_rahmen"], step=0.10); region(mb, S, g.difference(fst_polygon(0.012)), M["gummi"], ga(w), GB, off=-0.014); f = MA.xe; at = lambda s, z, o=0.0: S.place(np.array([f(s)]), np.array([z]), o)[0]
    rinne(mb, M, S, f(np.linspace(2.94, 3.81, 6)), 3.080); s0, s1, z0, z1 = MA.STANGEN
    for s in (s0, s1):
        zs = np.linspace(z0 + 0.03, z1 - 0.03, 9); P = S.place(np.full(9, f(s)), zs, 0.075); a, b = at(s, z0 + 0.03), at(s, z1 - 0.03); bau.tube(mb, M["edelstahl"], bau.fillet_path([a] + list(P) + [b], 0.030, 4), 0.0145, 10)
        for z in (z0 + 0.03, z1 - 0.03): n = S.normal(np.array([f(s)]), np.array([z]))[0]; add_box(mb, M["schraube_dunkel"], (0.062, 0.010, 0.080), at(s, z, 0.004), r=0.004, rot=neigung(S, z))
    # Trittbügel unter der Tür: zwei Sprossen aus blankem Stahl
    y = side * (float(W(0.62)) - 0.028); xs = (f(3.030), f(3.400))
    for x in xs: bau.tube(mb, M["edelstahl"], bau.fillet_path([(x, y - side * 0.05, 0.930), (x, y, 0.860), (x, y, 0.360)], 0.03), 0.013, 8)
    for z, t in ((0.612, 0.060), (0.366, 0.075)): add_box(mb, M["riffelblech"], (abs(xs[1] - xs[0]) + 0.03, t, 0.018), ((xs[0] + xs[1]) / 2, y - side * 0.012, z), r=0.004)
    kamera(mb, M, S, f(3.930), 2.960)


def kamera(mb, M, S, x, z):
    """Kleine Seitenkamera in schräger Halterung."""
    p = S.place(np.array([x]), np.array([z]), 0.0)[0]; n = S.normal(np.array([x]), np.array([z]))[0]; add_box(mb, M["rahmen"], (0.150, 0.026, 0.078), p + n * 0.010, r=0.010, rot=neigung(S, z)); T = mat4(bau.frame_from_axis(n), p + n * 0.020 + [0.025, 0, 0]); add_lathe(mb, M["siebdruck"], [(0.0, 0.020), (0.018, 0.017), (0.028, 0.009), (0.031, 0.0)], 16, T)


def _kleinteile(mbs, w, M, S, side):
    mb = mbs["kasten"]; f = w.f; at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]
    for s in ((18.95,) if w.end else (0.90, MA.L_MW - 0.90)): kamera(mb, M, S, f(s), 2.915 if w.end else 2.915)
    for s in ((11.02, 13.24, 17.55) if w.end else (2.52, 13.58)):          # Anhebestellen: kleine runde Deckel in der Schürze
        p, n = at(f(s), 0.520), S.normal(np.array([f(s)]), np.array([0.520]))[0]; add_lathe(mb, M["fuge"], [(0.030, 0.0006), (0.034, 0.0006)], 18, mat4(bau.frame_from_axis(n), p), smooth=False); schraube(mb, M["schraube"], p, n, 0.010, 0.002)
    if w.wc and side > 0:          # Ver- und Entsorgung des WC
        for x0, z0, x1, z1 in ((f(6.75), 0.480, f(6.35), 0.760), (f(6.27), 0.480, f(5.93), 0.760)): region(mb, S, rand_innen(rrect(x0, z0, x1, z1, 0.025, 4), 0.006), M["fuge"], KEIN, GB, off=0.0008); xm = (x0 + x1) / 2; schraube(mb, M["schraube"], at(xm, z1 - 0.045, 0.001), S.normal(np.array([xm]), np.array([z1]))[0], 0.012, 0.004)


def laibung_aussen(mb, S, g, d, mat, off0):
    """Schmalseiten eines Blattes oder einer Leiste (Normalen nach außen)."""
    for p in bau.as_polys(g):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), 0.6); n = len(c); a = S.place(c[:, 0], c[:, 1], off0); b = S.place(c[:, 0], c[:, 1], off0 - d); q = np.roll(c, -1, 0) - np.roll(c, 1, 0); w = np.stack([q[:, 1], 0 * q[:, 0], -q[:, 0]], 1); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=np.concatenate([w, w]))


# ------------------------------------------------------------------ Dachhaut und Wagenenden
def dachhaut(mbs, w, M):
    """Graues Dach zwischen den Dachkanten; Sicken und Kabelkanal längs."""
    D = FL.Dach(); C = FL.C_DACH; mb = mbs["kasten"]; a, b = w.x0, (MA.xe(MA.S_KOPF) if w.end else w.x1); gc = np.concatenate([-FL.DC, FL.DC[::-1]]); region(mb, D, box(a, -C, b, C), M["dach"], KEIN, np.unique(np.round(gc, 5)))
    for y in (-0.93, -0.80, 0.80, 0.93): add_box(mb, M["dach"], (b - a - 0.10, 0.030, 0.010), ((a + b) / 2, y, float(np.interp(abs(y), FL.DY[::-1], FL.DZ[::-1])) + 0.004), r=0.003)


def profilring(z0, zo, einzug, r=0.18):
    """Geschlossener Kastenquerschnitt (y, z): Seitenwände mit Einzug, oben gerade mit gerundeten Ecken."""
    z = np.linspace(z0, zo, 26); q = [(float(W(a)) - einzug, float(a)) for a in z]; g = Polygon(q + [(-a, b) for a, b in q[::-1]]); return smooth_poly(np.asarray(g.exterior.coords)[:-1], 0.001, 1) if r <= 0 else g.buffer(-r, join_style=1).buffer(r, quad_segs=6)


Z_GANG = 0.905                                         # Gangboden am Übergang
PORTAL = [(0.300, Z_GANG), (0.300, 1.180), (0.965, 1.800), (0.965, 2.500), (0.784, 2.807), (0.574, 2.870)]          # Durchgang (|y|, z), aus dem Pressefoto des FTX gemessen


def portal(m=0.0, zu=Z_GANG):
    """Umriss des Durchgangs am Übergang (y, z), allseits um m vergrößert, unten bei zu abgeschnitten."""
    p = [(PORTAL[0][0], zu - 0.5)] + PORTAL[1:]; g = smooth_poly([(-a, b) for a, b in p] + [(a, b) for a, b in p[::-1]], 0.050, 5); g = g.buffer(m, join_style=1) if m else g; return g.intersection(box(-3, zu, 3, 9))


def stirnwand(mbs, w, M, x, s):
    """Wagenende am Übergang: Kante in Wagenfarbe, dunkle Stirnwand mit Portal; s = Richtung nach außen."""
    mb = mbs["kasten"]; h = FL.halbprofil(MA.ROT_N, 40); voll = Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0); kern = voll.buffer(-0.050, join_style=2); tor = portal(0.030)
    P, T = bau.triangulate_2d(kern.difference(tor)); mb.add(np.column_stack([np.full(len(P), x - s * 0.05), P]), T.tolist(), M["stirnwand"], flip_to=np.tile([float(s), 0, 0], (len(P), 1)))
    ring = voll.difference(kern)
    for g, mat in ((ring.intersection(box(-2, 0, 2, Z_ROT)), "lack"), (ring.intersection(box(-2, Z_ROT, 2, 5)), "dach")): P, T = bau.triangulate_2d(g); mb.add(np.column_stack([np.full(len(P), x), P]), T.tolist(), M[mat], flip_to=np.tile([float(s), 0, 0], (len(P), 1)))
    c = np.asarray(shapely.geometry.polygon.orient(kern, 1.0).exterior.coords)[:-1]; n = len(c); mb.add(np.concatenate([np.column_stack([np.full(n, x), c]), np.column_stack([np.full(n, x - s * 0.05), c])]), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], M["stirnwand"], flip_to=np.tile(np.column_stack([np.zeros(n), np.array([0, 2.2]) - c]), (2, 1)))


def uebergang(M):
    """Faltenbalg zwischen zwei Wagen (Mitte bei x = 0) mit Mittelrahmen, innen helle Falten, Drehteller im Boden."""
    mb = MeshBuilder(); L = MA.L_FUGE; H = L / 2 + 0.05; g = profilring(0.800, 3.480, 0.085); ring = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords)[:-1], 0.24); m = len(ring); u = np.roll(ring, -1, 0) - np.roll(ring, 1, 0); nn = np.stack([u[:, 1], -u[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    prof = [(-H, -0.045)]; k = 5; t = (L - 0.05) / 2 / k
    for sg in (-1, 1):
        a = -L / 2 if sg < 0 else 0.025
        for i in range(k): prof += [(a + t * i + t * 0.12, -0.045), (a + t * i + t * 0.36, 0.0), (a + t * i + t * 0.64, 0.0), (a + t * i + t * 0.88, -0.045)]
        if sg < 0: prof += [(-0.022, -0.02), (-0.020, 0.014), (0.020, 0.014), (0.022, -0.02)]
    prof.append((H, -0.045)); P = np.array([np.column_stack([np.full(m, x), ring + nn * h]) for x, h in prof]); n = len(prof); F = lambda i0, i1: [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(i0, i1) for j in range(m)]; mb.add(P.reshape(-1, 3), F(0, n - 1), M["balg"], flip_to=np.tile(np.column_stack([np.zeros(m), nn]), (n, 1)))
    # innen: helle Zargen beider Wagen, dazwischen graue Falten; im Boden die geriefte Gummimatte
    zu = Z_GANG; HI = 0.105

    def schlauch(xs, h, mat):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(portal(0.012), 1.0).exterior.coords)[:-1], 0.35); m = len(c); u = np.roll(c, -1, 0) - np.roll(c, 1, 0); nn = np.stack([u[:, 1], -u[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn[c[:, 1] < zu + 0.002, 1] = 0
        P = np.array([np.column_stack([np.full(m, x), c + nn * a]) for x, a in zip(xs, h)]); F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(xs) - 1) for j in range(m) if max(c[j, 1], c[(j + 1) % m, 1]) > zu + 0.002]; mb.add(P.reshape(-1, 3), F, mat, flip_to=np.tile(np.column_stack([np.zeros(m), -nn]), (len(xs), 1)))
    for s in (-1, 1): schlauch([s * HI, s * HI, s * (H + 0.02)], [0.045, 0.0, 0.0], M["innen_wand"])
    schlauch(np.linspace(-HI, HI, 9), [0.018 if i % 2 else 0.045 for i in range(9)], M["balg_innen"]); b = PORTAL[0][0] + 0.012
    add_box(mb, M["matte_uebergang"], (0.760, 2 * b - 0.010, 0.016), (0, 0, zu + 0.006), r=0.004, uv_scale=0.12)
    for s in (-1, 1): add_box(mb, M["riffelblech"], (H + 0.02, 2 * b, 0.003), (s * (H + 0.02) / 2, 0, zu - 0.002)); add_box(mb, M["innen_schwarz"], (0.022, 2 * b, 0.018), (s * 0.391, 0, zu + 0.004))
    for y in (-0.95, -0.80, 0.80, 0.95): bau.tube(mb, M["kabel"], bau.fillet_path([(-H - 0.06, y, 0.80), (-0.16, y, 0.72), (0.16, y, 0.72), (H + 0.06, y, 0.80)], 0.10), 0.019, 8)
    return mb


# ------------------------------------------------------------------ Türen
def tuerblatt(M, w, side, teil, sch=None):
    """Ein Türblatt (teil +1 vorn, -1 hinten) in Wagenkoordinaten: lichtgrau, großes Fenster mit schwarzem Rand. Rückgabe: Netz, Tasterlicht."""
    S = FL.Seite(side); mb = MeshBuilder(); lichter = MeshBuilder(); c = tuer_mitte(w); g = tuer_polygon(w, 0.011); g = g.intersection(box(c + 0.004, 0, 99, 9) if teil > 0 else box(-99, 0, c - 0.004, 9)); x = lambda d: c + teil * d
    a, b = sorted((x(0.150), x(0.610))); f = rrect(a, 1.318, b, 2.872, 0.075, 6); i = rrect(a + 0.030, 1.348, b - 0.030, 2.842, 0.050, 5); gummi = box(*sorted((x(0), x(0.044)))[:1], 0, sorted((x(0), x(0.044)))[1], 9).intersection(g); blatt = g.difference(f).difference(gummi)
    region(mb, S, blatt, M["tuer"], KEIN, GB, off=-0.003); region(mb, S, gummi, M["gummi"], KEIN, GB, off=-0.001); region(mb, S, g.difference(f), M["tuer_innenseite"], KEIN, GB, off=-D_BLATT, innen=True); laibung_aussen(mb, S, g, D_BLATT - 0.003, M["gummi"], -0.003)
    region(mb, S, f.difference(i), M["rahmen"], KEIN, GB, off=-0.0005); region(mb, S, f.difference(i), M["rahmen"], KEIN, GB, off=-D_BLATT - 0.001, innen=True); laibung(mb, S, i, D_BLATT, M["rahmen"], step=0.3, off0=-0.0015); region(mb, S, i, M["glas_hc"], KEIN, GB, off=-0.005); region(mb, S, i, M["glas_klar"], KEIN, GB, off=-0.034, innen=True)
    if teil > 0: q = box(c - 0.020, 0, c + 0.008, 9).intersection(tuer_polygon(w, 0.013)); region(mb, S, q, M["gummi"], KEIN, GB, off=-0.013); region(mb, S, q, M["gummi"], KEIN, GB, off=-0.032, innen=True)          # Gummilippe greift hinter das andere Blatt
    at = lambda q, z, o=0.0: S.place(np.array([q]), np.array([z]), o)[0]; nrm = lambda z: S.normal(np.array([c]), np.array([z]))[0]

    def taster(q, z, innen=False):
        s = -1 if innen else 1; n = nrm(z) * s; o = -D_BLATT if innen else -0.003; T = mat4(bau.frame_from_axis(n), at(q, z, o)); add_box(mb, M["rahmen"], (0.090, 0.012, 0.122), at(q, z, o + 0.003 * s), r=0.012, rot=neigung(S, z)); add_lathe(mb, M["schraube"], [(0.0, 0.021), (0.021, 0.020), (0.025, 0.015)], 20, T); add_lathe(mb, M["rahmen"], [(0.036, 0.0175), (0.040, 0.016), (0.043, 0.006)], 20, T); add_lathe(lichter, M["licht_taster"], [(0.025, 0.0165), (0.031, 0.0190), (0.036, 0.0175)], 20, T)
    if teil == side:          # vom Bahnsteig aus linkes Blatt
        taster(x(0.098), 1.562); taster(x(0.098), 1.300, True)          # Pressefoto 718912: ein Taster je Tür, grüner Leuchtring
        if sch: sch.seite(mb, "db_tuer", w, side, w.s_tuer - teil * 0.415 if w.f(1.0) < w.f(0.0) else w.s_tuer + teil * 0.415, 1.040, off=-0.0015)
    else: add_lathe(mb, M["fuge"], [(0.0, 0.0012), (0.012, 0.0012)], 12, mat4(bau.frame_from_axis(nrm(1.18)), at(x(0.560), 1.180, -0.003)), smooth=False)          # Vierkant
    zs = np.linspace(1.10, 2.05, 5); P = S.place(np.full(5, x(0.105)), zs, -D_BLATT - 0.050)
    if teil != side: bau.tube(mb, M["edelstahl"], bau.fillet_path([at(x(0.105), 1.10, -D_BLATT)] + list(P) + [at(x(0.105), 2.05, -D_BLATT)], 0.03), 0.014, 8)
    return mb, lichter


def baue_tueren(M, w, name, parent, coll=None, sch=None):
    """Alle Türblätter eines Wagens. Rückgabe [(Objekt, Tasterlicht-Objekt, Türname)]."""
    out = []; c0 = tuer_mitte(w)
    for side in (1, -1):
        for teil in (1, -1):
            mb, li = tuerblatt(M, w, side, teil, sch); c = np.array([c0 + teil * 0.375, side * 1.42, 1.85]); mb.localize(c); tn = f"{name}_Tuer_{'L' if side > 0 else 'R'}"; nm = tn + ("_vorn" if teil > 0 else "_hinten"); ob = mb.build(nm, coll, parent); set_frame(ob, c); ob["oeffnen_aus"] = [0.0, side * 0.080, 0.0]; ob["oeffnen_schieben"] = [teil * 0.655, 0.0, 0.0]; l = None
            if len(li): li.localize(c); l = li.build(nm + "_Taster", coll, ob)
            out.append((ob, l, tn))
    return out


def fst_tuerblatt(M, w, side):
    """Führerstandstür (nach innen öffnend, Bänder vorn): rot mit Fensterband, Fenster, Griff, Zugring."""
    S = FL.Seite(side, True); mb = MeshBuilder(); g = fst_polygon(0.010); A = ga(w); s0, s1, z0, z1 = MA.FST_FENSTER; f = rrect(MA.xe(s1), z0, MA.xe(s0), z1, 0.055, 6); i = rrect(MA.xe(s1) + 0.028, z0 + 0.028, MA.xe(s0) - 0.028, z1 - 0.028, 0.034, 5); blatt = g.difference(f); D = 0.050
    band = box(-99, MA.BAND_H[0], 99, MA.BAND_H[1]); region(mb, S, blatt.intersection(band), M["band"], A, GB, off=-0.001); region(mb, S, blatt.difference(band), M["lack"], A, GB, off=-0.001); region(mb, S, blatt, M["tf_wand"], A, GB, off=-D, innen=True); laibung_aussen(mb, S, g, D - 0.001, M["gummi"], -0.001)
    region(mb, S, f.difference(i), M["gummi"], A, GB, off=0.001); region(mb, S, f.difference(i), M["rahmen"], A, GB, off=-D - 0.001, innen=True); laibung(mb, S, i, D, M["rahmen"], step=0.2, off0=0.001); region(mb, S, i, M["glas_fst"], A, GB, off=-0.006); region(mb, S, i, M["glas_klar"], A, GB, off=-0.036, innen=True); at = lambda s, z, o=0.0: S.place(np.array([MA.xe(s)]), np.array([z]), o)[0]; n = lambda s, z: S.normal(np.array([MA.xe(s)]), np.array([z]))[0]
    # Türgriff in schwarzem Schild, Schlüsselschild, Zugring; innen Drücker und Griffstange
    add_box(mb, M["rahmen"], (0.070, 0.014, 0.330), at(3.545, 1.470, 0.005), r=0.012, rot=neigung(S, 1.47)); bau.tube(mb, M["schraube_dunkel"], bau.fillet_path([at(3.545, 1.560, 0.006), at(3.545, 1.560, 0.055), at(3.545, 1.400, 0.055), at(3.545, 1.400, 0.006)], 0.02), 0.011, 8); add_lathe(mb, M["schraube"], [(0.0, 0.006), (0.014, 0.005), (0.016, 0.0)], 14, mat4(bau.frame_from_axis(n(3.545, 1.345)), at(3.545, 1.345, 0.011)))
    r = [at(3.085 + 0.050 * math.cos(t), 1.360 + 0.080 * math.sin(t), 0.030) for t in np.linspace(0, 2 * math.pi, 17)]; bau.tube(mb, M["edelstahl"], np.array(r), 0.008, 6, caps=False); add_box(mb, M["schraube_dunkel"], (0.030, 0.034, 0.050), at(3.085, 1.440, 0.012), r=0.005)
    add_box(mb, M["schraube_dunkel"], (0.045, 0.012, 0.180), at(3.545, 1.480, -D - 0.005), r=0.005); bau.tube(mb, M["edelstahl"], np.array([at(3.545, 1.500, -D), at(3.545, 1.500, -D - 0.055), at(3.430, 1.500, -D - 0.060)]), 0.010, 8); bau.tube(mb, M["edelstahl"], bau.fillet_path([at(3.300, 1.10, -D), at(3.300, 1.10, -D - 0.05), at(3.300, 1.95, -D - 0.05), at(3.300, 1.95, -D)], 0.03), 0.012, 8)
    return mb


def baue_fst_tueren(M, w, name, parent, coll=None):
    out = []
    for side in (1, -1):
        mb = fst_tuerblatt(M, w, side); s = MA.FST_TUER[0] + 0.012; c = np.array([MA.xe(s), side * float(FL.y_wand(np.array(s), np.array(1.9), True)) - side * 0.045, 1.9]); mb.localize(c); nm = f"{name}_Fuehrerstandstuer_{'L' if side > 0 else 'R'}"; ob = mb.build(nm, coll, parent); set_frame(ob, c); ob["drehen_z"] = side * -math.radians(82); out.append((ob, None, nm))
    return out


# ------------------------------------------------------------------ Zusammenbau der Außenhaut
def baue_kasten(mbs, w, M):
    for s in (1, -1): seitenwand(mbs, w, M, s)
    dachhaut(mbs, w, M); stirnwand(mbs, w, M, w.x0, -1)
    if not w.end: stirnwand(mbs, w, M, w.x1, 1)
