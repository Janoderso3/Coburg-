"""Wagenkästen des ICE T: Seitenwände mit durchgehendem schwarzem Glasband, Streifen, Türen, Leisten, Schürze und Wanne, Dachhaut,
Wagenenden und Wellenbalg. Kartenraum der Seite: (x, z), der Wanne: (x, Bogenlänge ab Unterseite Mitte)."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

import flaechen411 as FL
import form411 as FO
import masse411 as MA
import dach411 as DA
import bau
from bau import MeshBuilder, add_lathe, add_box, mat4, rrect, empty, set_frame
from flaechen411 import laibung, region, rand_innen, stufe, XN, W, u_z
from kopfhc import schraube
from naht import naehte

GB = np.unique(np.round(np.concatenate([np.arange(0.93, 3.25, 0.14), np.arange(3.25, 3.56, 0.048)]), 4))
KEIN = np.array([])
Z_TEIL = 3.20                                          # bis hier reicht am Kopf die Seitenwand nach vorn bis zur Fuge
X_FUGE = XN - (FO.S_GFK + 0.005)
X_ROHR = XN - FL.S_ROHR
C = FL.C_DACH
U_SCH, U_KN = u_z(MA.Z_FUGE[0]), u_z(MA.Z_KNICK)
GU = np.unique(np.round(np.concatenate([-np.linspace(0, U_SCH, 20)[::-1], np.linspace(0, U_SCH, 20)]), 5))
BLATT = 0.052                                          # Dicke des Türblatts


def ga(w): return XN - np.linspace(5.10, 3.99, 10) if w.end else KEIN
def linie(pts, b): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)


# ====================================================================== Umrisse
def umriss(w):
    if w.end: return unary_union([box(w.x0, MA.Z_UK, X_FUGE, Z_TEIL), box(w.x0, Z_TEIL - 1e-6, X_ROHR, MA.Z_NAHT)])
    return box(w.x0, MA.Z_UK, w.x1, MA.Z_NAHT)


def tuer_polygon(t, m=0.0):
    """Türöffnung (oben stark, unten schwach gerundet), um m verkleinert."""
    x0, x1 = t[0] - t[1] / 2 - 0.022 + m, t[0] + t[1] / 2 + 0.022 - m; z0, z1 = MA.Z_TUER_U - 0.012 + m, MA.Z_TUER_O + 0.006 - m; ro, ru = 0.105 - m, 0.030; b = lambda cx, cz, r, a0: [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 7)]
    return Polygon(b(x1 - ru, z0 + ru, ru, -math.pi / 2) + b(x1 - ro, z1 - ro, ro, 0) + b(x0 + ro, z1 - ro, ro, math.pi / 2) + b(x0 + ru, z0 + ru, ru, math.pi))


def oval(x, m=0.0, n=40):
    """Türfenster: Überellipse, um m vergrößert."""
    a, b, z = MA.OVAL; t = np.linspace(0, 2 * math.pi, n, endpoint=False); p = 2 / 2.35; c, s = np.cos(t), np.sin(t); return Polygon(np.column_stack([x + (a + m) * np.sign(c) * np.abs(c) ** p, z + (b + m) * np.sign(s) * np.abs(s) ** p]))


def sichtfeld(w, q):
    """Durchsichtiger Teil einer Scheibe (Mitte x, Breite); im Lounge-Fenster reicht das Glas fast bis zum Rand."""
    r = 0.022 if w.end and q[0] > XN - 6.5 else MA.F_RAND; z0, z1 = MA.SICHT if r > 0.05 else (MA.SICHT[0] - 0.012, MA.SICHT[1] + 0.012); return rrect(q[0] - q[1] / 2 + r, z0, q[0] + q[1] / 2 - r, z1, 0.034, 4)


def band_polygon(w, side):
    p = []
    for a, b in w.band(side): p.append(box(a, MA.BAND[0], min(b, X_FUGE) if w.end else b, MA.BAND[1]))
    return unary_union(p)


def streifen(w, side):
    """Liste (Fläche, Material) der Streifenstücke."""
    z0, z1 = MA.STREIF; out = []
    if w.end:
        K = MA.STREIFEN_EW; f = XN; out.append((Polygon([(f - 3.99, z0), (f - 3.99, z1), (f - 4.232, z1), (f - 4.278, z0)]), "streifen_kopf"))
        for k, m in (("kopf", "streifen_kopf"), ("schild", "streifen_kopf"), ("rot", "streifen_rot")): out.append((box(f - K[k][1], z0, f - K[k][0], z1), m))
        return out
    a, b = -MA.X_KANTE, MA.X_KANTE; x = MA.DB_MW[w.name][0 if side > 0 else 1]; weg = [box(x - 0.335, 0, x + 0.335, 9)]
    if w.art == "rest" and side > 0: weg.append(box(MA.RESTAURANT_L[0], 0, MA.RESTAURANT_L[1], 9))
    return [(box(a, z0, b, z1).difference(unary_union(weg)), "streifen_rot")]


# ====================================================================== Seitenwand
def seitenwand(mbs, w, M, side):
    S = FL.Seite(side, w.end); mb, gl = mbs["kasten"], mbs["glas"]; U = umriss(w); A = ga(w); B = band_polygon(w, side); T = [tuer_polygon(t) for t in w.tuer(side)]; F = [sichtfeld(w, q) for q in w.fenster(side)]; tuer = unary_union(T)
    kante = [box(w.x0, 0, w.x0 + 0.008, 9)] + ([] if w.end else [box(w.x1 - 0.008, 0, w.x1, 9)]); xk = [XN - MA.S_KANTE] if w.end else [-MA.X_KANTE, MA.X_KANTE]; fg = unary_union([box(x - 0.004, 0, x + 0.004, 9) for x in xk] + [box(-50, MA.Z_NAHT - 0.0035, 50, MA.Z_NAHT)])
    # Lack, Fugen und Streifen
    wand = U.difference(unary_union([tuer, B])); region(mb, S, wand.intersection(fg), M["fuge"], A, GB, off=-0.0035); stufe(mb, S, wand.intersection(fg), 0.0035, M["fuge"], A, GB); rest = wand.difference(fg)
    for g, m in streifen(w, side) + ([(box(XN - MA.GELB_EW[1], MA.GELB_EW[2], XN - MA.GELB_EW[0], MA.GELB_EW[3]), "gelb_klasse")] if w.klasse == (1,) else gelb_mw(w)): region(mb, S, rest.intersection(g), M[m], A, GB); rest = rest.difference(g)
    region(mb, S, rest, M["lack"], A, GB)
    # Glasband: bündige schwarze Scheiben mit feinen Stoßfugen, Sichtfelder durchsichtig
    li = lueftung_band(w); stoss = unary_union([box(x - 0.003, MA.BAND[0], x + 0.003, MA.BAND[1]) for q in w.fenster(side) for x in (q[0] - q[1] / 2 - 0.013, q[0] + q[1] / 2 + 0.013)]).intersection(B); glas = unary_union(F); rand = unary_union([rand_innen(g, 0.004) for g in bau.as_polys(B)]); D = B.difference(unary_union([glas, stoss, rand] + li)); region(mb, S, D, M["band"], A, GB, off=-0.0015); fu = unary_union([stoss, rand]).difference(unary_union([glas] + li)); region(mb, S, fu, M["fuge"], A, GB, off=-0.004); stufe(mb, S, fu, 0.004, M["fuge"], A, GB)
    for g in F: region(gl, S, g, M["glas_hc"], A, GB, off=-0.0018); region(gl, S, g, M["glas_klar"], A, GB, off=-0.030, innen=True); stufe(mb, S, g, 0.046, M["rahmen"], A, GB, off0=-0.0015)
    for g in li: _lamellen(mb, M, S, g, A)
    for t, g in zip(w.tuer(side), T):
        stufe(mb, S, g, 0.115, M["tuer_rahmen"], A, GB); region(mb, S, g.difference(tuer_polygon(t, 0.012)), M["gummi"], A, GB, off=-0.012); rinne(mb, M, S, t)
    _unterkante(mb, w, M, S, side); _leisten(mb, w, M, S, side); _tuerumfeld(mbs, w, M, S, side)


def gelb_mw(w):
    """Gelber Streifen neben der Tür zur 1. Klasse im Wagen 411.1 (nur an der vorderen Tür)."""
    if w.klasse != (1, 2): return []
    x = 12.95 - 7.085; return [(box(x - 0.05, MA.GELB_EW[2], x + 0.05, MA.GELB_EW[3]), "gelb_klasse")]


def lueftung_band(w): return [rrect(XN - MA.LAMELLEN_EW[1], 2.075, XN - MA.LAMELLEN_EW[0], 2.650, 0.012, 2)] if w.end else []


def _lamellen(mb, M, S, g, A):
    a, z0, b, z1 = g.bounds; stufe(mb, S, g, 0.060, M["fuge"], A, GB, off0=-0.0015); region(mb, S, g, M["nische"], KEIN, KEIN, off=-0.060)
    for z in np.linspace(z0 + 0.045, z1 - 0.045, 7): add_box(mb, M["gitter"], (b - a, 0.006, 0.066), S.place(np.array([(a + b) / 2]), np.array([z]), -0.028)[0], r=0.0, rot=neigung(S, z) @ bau.rot_x(S.side * 0.62))


def neigung(S, z, x=0.0):
    """Drehmatrix für kleine Bauteile, die der Wandneigung in der Höhe z folgen."""
    n = S.normal(np.array([x]), np.array([z]))[0]; a = math.atan2(n[2], n[1] * S.side); return bau.rot_x(a * S.side)


def rinne(mb, M, S, t):
    """Flache Regenrinne über der Tür (Zeichnung: 10 cm breiter als die Tür)."""
    x = np.array([t[0] - t[1] / 2 - 0.125, t[0] + t[1] / 2 + 0.125]); z = 3.503; prof = [(-0.002, 0.018), (0.005, 0.016), (0.010, 0.006), (0.010, -0.004), (0.004, -0.006), (-0.002, -0.006)]; n = len(prof); P = np.concatenate([S.place(np.full(n, q), np.array([z + b for _, b in prof]), np.array([a for a, _ in prof])) for q in x]); m = P.reshape(2, n, 3).mean(1); V = P - np.repeat(m, n, 0); V[:, 0] = 0
    mb.add(P, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], M["lack"], flip_to=V)
    for i, d in ((0, -1.0), (1, 1.0)): mb.add(P[i * n:(i + 1) * n], [tuple(range(n))], M["lack"], flip_to=np.tile([d, 0, 0], (n, 1)))


def _unterkante(mb, w, M, S, side):
    """Unterkante der Wand: über den Drehgestellen bei z = 1,012, über der Wanne bis zur Fuge bei 0,972; Umkantung nach innen."""
    a, b = w.bauch; zf = MA.Z_FUGE[1]; T = [tuer_polygon(t) for t in w.tuer(side)]; ecke = 0.06; g = Polygon([(a, MA.Z_UK), (a + 0.01, zf + 0.012), (a + ecke, zf), (b - ecke, zf), (b - 0.01, zf + 0.012), (b, MA.Z_UK)]).difference(unary_union(T)); region(mb, S, g, M["lack"], KEIN, KEIN)
    kanten = [(w.x0, a, MA.Z_UK), (b, X_FUGE if w.end else w.x1, MA.Z_UK)]; m = [a + ecke] + [v for t in T for v in (t.bounds[0], t.bounds[2])] + [b - ecke]; m = sorted(m); kanten += [(m[i], m[i + 1], zf) for i in range(0, len(m), 2)]
    for x0, x1, z in kanten:
        x = np.linspace(x0, x1, max(2, int((x1 - x0) / 0.12) + 1) if w.end and x1 > X_ROHR else 2); P = S.surface(x, np.full(len(x), z)); Q = P.copy(); Q[:, 1] -= side * 0.050; n = len(x); mb.add(np.concatenate([P, Q]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["lack"], flip_to=np.tile([0, 0, -1.0], (2 * n, 1))); R = Q.copy(); R[:, 2] += 0.045; mb.add(np.concatenate([Q, R]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["schott"], flip_to=np.tile([0, side * 1.0, 0], (2 * n, 1)))


def _leisten(mb, w, M, S, side):
    """Vorstehende weiße Leisten mit runden Enden über den Drehgestellen."""
    L = [(XN - b, XN - a) for a, b in MA.LEISTE_S] if w.end else [(d - 1.10, d + 1.10) for d in (-MA.DZ / 2, MA.DZ / 2)]
    for a, b in L:
        z = 1.050; r = 0.036; k = 7; t = np.linspace(0, math.pi, k); X = np.concatenate([a + r - r * np.cos(np.linspace(0, math.pi / 2, 5)), np.linspace(a + r, b - r, 6)[1:-1], b - r + r * np.sin(np.linspace(0, math.pi / 2, 5))]); h = np.array([math.sqrt(max(1e-6, r * r - min(x - a - r, 0) ** 2 - max(x - b + r, 0) ** 2)) for x in X]); Y0 = S.surface(X, np.full(len(X), z)); n0 = S.normal(X, np.full(len(X), z)); up = np.cross(n0, [1.0, 0, 0]); up *= np.sign(up[:, 2:3]); P = np.concatenate([Y0 + n0 * (h * np.sin(q) * 0.62)[:, None] - up * (h * np.cos(q))[:, None] - n0 * 0.002 for q in t]); N = np.concatenate([n0 * (np.sin(q) * 1.6) - up * np.cos(q) for q in t]); m = len(X); mb.add(P, [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(k - 1) for i in range(m - 1)], M["lack"], normals=N / np.linalg.norm(N, axis=1, keepdims=True), flip_to=N)


def _tuerumfeld(mbs, w, M, S, side):
    """Tasterfeld, Notgriff und Leuchte neben jeder Tür; Haken in der Schürzenfuge."""
    mb = mbs["kasten"]; at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]
    for t in w.tuer(side):
        d = -t[3] if len(t) > 3 else -1; x = t[0] + d * (t[1] / 2 + MA.TASTER)          # auf der Seite, zu der das Blatt nicht schiebt
        n = S.normal(np.array([x]), np.array([1.6]))[0]; R = neigung(S, 1.60); add_box(mb, M["griff_rot"], (0.082, 0.008, 0.184), at(x, 1.600, 0.001), r=0.006, rot=R); add_box(mb, M["rahmen"], (0.056, 0.010, 0.150), at(x, 1.600, 0.003), r=0.006, rot=R); T = mat4(bau.frame_from_axis(n), at(x, 1.600, 0.006))          # rot gerahmtes Tasterfeld in Streifenhöhe
        add_lathe(mb, M["schraube"], [(0.0, 0.0085), (0.015, 0.0080), (0.018, 0.004)], 18, T); add_lathe(mb, M["rahmen"], [(0.025, 0.0065), (0.027, 0.005), (0.0275, 0.001)], 18, T); add_lathe(mbs["licht_taster"], M["licht_taster"], [(0.018, 0.0055), (0.021, 0.0072), (0.025, 0.0065)], 18, T)
        add_lathe(mbs["licht_tuersignal"], M["licht_tuersignal"], [(0.0, 0.007), (0.012, 0.005), (0.016, 0.0)], 14, mat4(bau.frame_from_axis(S.normal(np.array([x]), np.array([1.90]))[0]), at(x, 1.900, 0.0)))


# ====================================================================== Schürze und Wanne
def lueftungen(w):
    """Öffnungen der Wanne: (x0, x1, Art); Art 0 = senkrechte Lamellen, 1 = dunkles Gitter."""
    return [(XN - b, XN - a, k) for a, b, k in MA.LUEFTER_EW] if w.end else [(a, b, k) for a, b, k in MA.LUEFTER_MW] if w.name == "W2" else [(-b, -a, k) for a, b, k in MA.LUEFTER_MW]


def wanne(mbs, w, M):
    """Unterflurverkleidung: oben helle Klappen mit Stößen, darunter graue Wanne, Lüftungsöffnungen, Stirnschotte."""
    mb = mbs["kasten"]; Q = FL.Wanne(); a, b = w.bauch; U = box(a, -U_SCH, b, U_SCH); tr = [box(t[0] - 0.545, *sorted((s * u_z(MA.Z_TRITTKLAPPE[0]), s * (U_SCH + 0.01)))[:1], t[0] + 0.545, sorted((s * u_z(MA.Z_TRITTKLAPPE[0]), s * (U_SCH + 0.01)))[1]) for s in (1, -1) for t in w.tuer(s) if a < t[0] < b]
    LU = [(box(x0, min(s * u_z(0.401), s * u_z(0.801)), x1, max(s * u_z(0.401), s * u_z(0.801))), k, s) for x0, x1, k in lueftungen(w) for s in (1, -1)]; LU = [l for l in LU if not any(l[0].intersects(q.buffer(0.03)) for q in tr)]; st = [XN - s for s in MA.STOESSE_EW] if w.end else (list(MA.STOESSE_MW) if w.name == "W2" else [-x for x in MA.STOESSE_MW]); fg = unary_union([box(x - 0.003, -9, x + 0.003, 9) for x in st if a + 0.05 < x < b - 0.05]); weg = unary_union([l[0] for l in LU] + tr); R = U.difference(weg); hell = unary_union([box(a, -9, b, -U_KN), box(a, U_KN, b, 9)])
    region(mb, Q, R.intersection(fg), M["fuge"], KEIN, GU, off=-0.004); stufe(mb, Q, R.intersection(fg), 0.004, M["fuge"], KEIN, GU); region(mb, Q, R.difference(fg).intersection(hell), M["schuerze"], KEIN, GU); region(mb, Q, R.difference(fg).difference(hell), M["wanne"], KEIN, GU)
    for g, k, s in LU:
        laibung(mb, Q, g, 0.055, M["fuge"], step=0.10); region(mb, Q, g, M["nische"], KEIN, GU, off=-0.055); x0, _, x1, _ = g.bounds
        if k == 0:
            for x in np.arange(x0 + 0.030, x1 - 0.01, 0.0576): z = s * np.array([u_z(q) for q in np.linspace(0.410, 0.792, 5)]); _lamelle(mb, M, Q.place(np.full(5, x), z, -0.010), Q.place(np.full(5, x + 0.018), z, -0.040))
        else: gi = unary_union([box(x, -9, x + 0.006, 9) for x in np.arange(x0, x1, 0.045)] + [box(-50, v, 50, v + 0.006) for v in np.arange(*sorted((s * u_z(0.401), s * u_z(0.801))), 0.045)]).intersection(g); region(mb, Q, gi, M["gitter"], KEIN, GU, off=-0.008)
    # Oberkante der Schürze: Umkantung, dahinter die Fuge zur Seitenwand mit Haken
    for s in (1, -1):
        y, z = FO.kontur_u(U_SCH); frei = box(a, 0, b, 1).difference(unary_union([box(t[0] - 0.545, -1, t[0] + 0.545, 2) for t in w.tuer(s)] or [Polygon()]))
        for g in bau.as_polys(frei):
            x0, _, x1, _ = g.bounds; P = np.array([(x0, s * y, z), (x1, s * y, z), (x1, s * (y - 0.050), z), (x0, s * (y - 0.050), z)]); mb.add(P, [(0, 1, 2, 3)], M["schuerze"], flip_to=np.tile([0, 0, 1.0], (4, 1))); P = np.array([(x0, s * (y - 0.050), z - 0.02), (x1, s * (y - 0.050), z - 0.02), (x1, s * (float(W(0.98)) - 0.050), 1.03), (x0, s * (float(W(0.98)) - 0.050), 1.03)]); mb.add(P, [(0, 1, 2, 3)], M["schott"], flip_to=np.tile([0, s * 1.0, 0], (4, 1)))
            for x in np.arange(x0 + 0.20, x1 - 0.05, 0.47): add_box(mb, M["schraube_dunkel"], (0.045, 0.030, 0.052), (x, s * (y - 0.022), 0.946), r=0.004)
    for x, d in ((a, -1.0), (b, 1.0)): _schott(mb, M, x, d)


def _lamelle(mb, M, P, I):
    n = len(P); V = np.concatenate([P, I]); F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]; mb.add(V, F, M["gitter"], flip_to=np.tile([-1.0, 0, 0], (2 * n, 1))); mb.add(V + [0.004, 0, 0], F, M["gitter"], flip_to=np.tile([1.0, 0, 0], (2 * n, 1)))


def _schott(mb, M, x, d):
    """Schräges dunkles Stirnschott der Wanne zum Drehgestell hin."""
    u = np.linspace(-U_SCH, U_SCH, 41); y, z = FO.kontur_u(np.abs(u)); y = np.sign(u) * y; g = Polygon(np.column_stack([y, z])).union(Polygon([(-1.263, 0.90), (1.263, 0.90), (1.279, 1.00), (1.291, 1.012), (1.291, 1.068), (-1.291, 1.068), (-1.291, 1.012), (-1.279, 1.00)])).buffer(0); p, t = bau.triangulate_2d(g); mb.add(np.column_stack([np.full(len(p), x - d * 0.002), p]), t.tolist(), M["schott"], flip_to=np.tile([d, 0, 0], (len(p), 1)))


def unterboden(mb, w, M):
    """Untere Abdeckung des Kastens über den Drehgestellen (z = 1,065 m)."""
    z = 1.065
    for x0, x1 in ((w.x0 + 0.01, w.bauch[0]), (w.bauch[1], (XN - 2.40) if w.end else w.x1 - 0.01)):
        x = np.linspace(x0, x1, 12 if w.end and x1 > 7 else 2); y = np.array([float(FO.y_seite(np.array([XN - q]), np.array([1.02]))[0]) if w.end and XN - q < 5.1 else float(W(1.02)) for q in x]) - 0.045; g = Polygon(np.vstack([np.column_stack([x, y]), np.column_stack([x, -y])[::-1]])).difference(unary_union([box(t[0] - t[1] / 2 - 0.03, 1.108 if s > 0 else -9, t[0] + t[1] / 2 + 0.03, 9 if s > 0 else -1.108) for s in (1, -1) for t in w.tuer(s)])); p, f = bau.triangulate_2d(g); mb.add(np.column_stack([p, np.full(len(p), z)]), f.tolist(), M["schott"], flip_to=np.tile([0, 0, -1.0], (len(p), 1)))


# ====================================================================== Trittklappe
def baue_tritt(M, t, side):
    """Klapptritt unter der Tür: geschlossen Teil der Schürze, klappt um die Unterkante nach außen. Rückgabe Netz, Drehpunkt."""
    mb = MeshBuilder(); Q = FL.Wanne(); a, b = sorted((side * (u_z(MA.Z_TRITTKLAPPE[0]) + 0.004), side * U_SCH)); g = box(t[0] - 0.541, a, t[0] + 0.541, b); k = side * U_KN; hell = box(-99, k, 99, 9) if side > 0 else box(-99, -9, 99, k); region(mb, Q, g.intersection(hell), M["schuerze"], KEIN, GU); region(mb, Q, g.difference(hell), M["wanne"], KEIN, GU); region(mb, Q, g, M["riffelblech"], KEIN, GU, off=-0.028, innen=True)
    c = np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords); c = bau.densify_ring(c, 0.12); n = len(c); A, B = Q.place(c[:, 0], c[:, 1], 0.0), Q.place(c[:, 0], c[:, 1], -0.028); m = A.mean(0); V = A - m; mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["schuerze"], flip_to=np.concatenate([V, V])); y, z = FO.kontur_u(u_z(MA.Z_TRITTKLAPPE[0])); return mb, np.array([t[0], side * float(y), float(z)])


def trittkasten(mb, M, t, side):
    """Nische hinter der Trittklappe."""
    y0 = float(FO.kontur_u(u_z(MA.Z_TRITTKLAPPE[0]))[0]); x0, x1 = t[0] - 0.545, t[0] + 0.545; yi = 0.62; zu, zo = MA.Z_TRITTKLAPPE[0], 0.925; ya = float(W(0.915)); P = np.array([(x0, side * ya, zo), (x1, side * ya, zo), (x1, side * yi, zo), (x0, side * yi, zo), (x0, side * y0, zu), (x1, side * y0, zu), (x1, side * yi, zu), (x0, side * yi, zu)])
    for f, n in (((3, 2, 6, 7), (0, side, 0)), ((0, 1, 2, 3), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)), ((0, 3, 7, 4), (1, 0, 0)), ((1, 2, 6, 5), (-1, 0, 0))): mb.add(P, [f], M["nische"], flip_to=np.tile(np.array(n, float), (8, 1)))


def nischenhaut(mb, M, w, t, side):
    """Dunkle Außenseite der Trittnische; ohne sie wären ihre hellen Innenwände über dem Drehgestell und in der Schürzenfuge zu sehen."""
    h, yi, z = t[1] / 2 + 0.0235, 1.1065, np.linspace(0.9235, 1.066, 4); y = np.array([float(W(q)) for q in z]) - 0.002; x0, x1 = t[0] - h, t[0] + h
    for x, d in ((x0, -1.0), (x1, 1.0)): mb.add(np.array([(x, side * a, q) for a, q in zip(y, z)] + [(x, side * yi, q) for q in z]), [(i, i + 1, 5 + i, 4 + i) for i in range(3)], M["schott"], flip_to=np.tile([d, 0, 0], (8, 1)))
    if w.bauch[0] < t[0] < w.bauch[1]:          # über der Wanne reicht das; neben den schmalen Türen im Bordrestaurant dazu die Rückwand der Fuge bis an die Tür
        zf = MA.Z_FUGE[0]; ya, yb = float(W(zf)) - 0.050, float(W(0.98)) - 0.050
        for a, b in ((t[0] - 0.547, x0), (x1, t[0] + 0.547)):
            if b - a > 0.003: mb.add(np.array([(a, side * ya, zf - 0.02), (b, side * ya, zf - 0.02), (b, side * yb, 1.03), (a, side * yb, 1.03)]), [(0, 1, 2, 3)], M["schott"], flip_to=np.tile([0, side * 1.0, 0], (4, 1)))
        return
    platte = lambda xa, xb, ya, yb, q: mb.add(np.array([(xa, side * ya, q), (xb, side * ya, q), (xb, side * yb, q), (xa, side * yb, q)]), [(0, 1, 2, 3)], M["schott"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
    mb.add(np.array([(x0, side * yi, z[0]), (x1, side * yi, z[0]), (x1, side * yi, z[-1]), (x0, side * yi, z[-1])]), [(0, 1, 2, 3)], M["schott"], flip_to=np.tile([0, -side * 1.0, 0], (4, 1))); platte(x0, x1, yi, y[0], z[0]); ya = float(W(1.02)) - 0.040
    for a, b, c, d in ((x0 - 0.014, x0, yi - 0.014, ya), (x1, x1 + 0.014, yi - 0.014, ya), (x0, x1, yi - 0.014, yi)): platte(a, b, c, d, 1.0635)          # Rand unter der Abdeckung des Kastens


# ====================================================================== Türblatt
def tuerblatt(M, w, side, t):
    """Schwenkschiebetür (ein Blatt) in Wagenkoordinaten mit Streifen, ovalem Fenster, Griff. Rückgabe Netz, Tasterlicht."""
    S = FL.Seite(side, w.end); mb, li, gl = MeshBuilder(), MeshBuilder(), MeshBuilder(); g = tuer_polygon(t, 0.009); f, r = oval(t[0]), oval(t[0], 0.036); d = t[3] if len(t) > 3 else 1; xs = t[0] - d * (t[1] / 2 - 0.075); q = rrect(xs - 0.034, 1.500, xs + 0.034, 1.706, 0.033, 5); blatt = g.difference(r).difference(q); st = unary_union([p for p, _ in streifen(w, side)]); mat = "streifen_kopf" if w.end else "streifen_rot"; A = ga(w)
    region(mb, S, blatt.intersection(st), M[mat], A, GB); region(mb, S, blatt.difference(st), M["tuer"], A, GB); unten = box(-99, 0, 99, 1.066); region(mb, S, g.difference(f).difference(unten), M["tuer_innenseite"], A, GB, off=-BLATT, innen=True); region(mb, S, g.intersection(unten), M["schott"], A, GB, off=-BLATT, innen=True); stufe(mb, S, g, BLATT, M["gummi"], A, GB, aussen=True)
    fu = r.difference(oval(t[0], 0.030)); region(mb, S, fu, M["fuge"], A, GB, off=-0.002); stufe(mb, S, fu, 0.0025, M["fuge"], A, GB, off0=0.0005); region(mb, S, oval(t[0], 0.030).difference(f), M["tuer_rahmen"], A, GB, off=0.0005); stufe(mb, S, f, BLATT, M["rahmen"], A, GB, off0=0.0005); region(gl, S, f, M["glas_hc"], A, GB, off=-0.004); region(gl, S, f, M["glas_klar"], A, GB, off=-0.036, innen=True)
    at = lambda x, z, o=0.0: S.place(np.array([x]), np.array([z]), o)[0]; nrm = lambda x, z: S.normal(np.array([x]), np.array([z]))[0]
    n = nrm(t[0] + d * 0.30, 1.93); add_lathe(mb, M["fuge"], [(0.0, 0.0010), (0.013, 0.0010)], 12, mat4(bau.frame_from_axis(n), at(t[0] + d * 0.36, 1.930)), smooth=False)          # Vierkantverschluss
    stufe(mb, S, q, 0.026, M["griff_rot"], A, GB); region(mb, S, q, M["griff_rot"], A, KEIN, off=-0.026)          # rote Griffmulde des Nothandgriffs
    # innen: Griffstange, Taster
    zs = np.linspace(1.45, 2.25, 5); xg = t[0] - d * 0.40; P = S.place(np.full(5, xg), zs, -BLATT - 0.050); bau.tube(mb, M["edelstahl"], bau.fillet_path([at(xg, 1.45, -BLATT)] + list(P) + [at(xg, 2.25, -BLATT)], 0.03), 0.014, 8)
    return mb, gl, li


def baue_tueren(M, w, name, parent, coll=None):
    """Alle Türen und Trittklappen eines Wagens als eigene Objekte mit Öffnungswegen. Rückgabe [(Tür, Tritt, Türname)]."""
    out = []; nr = {}
    for side in (1, -1):
        for i, t in enumerate(w.tuer(side)):
            zus = "" if len(w.tuer(side)) == 1 else ("_vorn" if t[0] == max(q[0] for q in w.tuer(side)) else "_hinten"); tn = f"{name}_Tuer_{'L' if side > 0 else 'R'}{zus}"; mb, gl, li = tuerblatt(M, w, side, t); naehte([mb, gl]); mb.extend(gl); c = np.array([t[0], side * 1.36, 2.15]); mb.localize(c); ob = mb.build(tn, coll, parent); set_frame(ob, c); d = t[3] if len(t) > 3 else 1; ob["oeffnen_aus"] = [0.0, side * 0.075, 0.0]; ob["oeffnen_schieben"] = [d * (t[1] + 0.01), 0.0, 0.0]; tr = None
            if w.bauch[0] < t[0] < w.bauch[1]: q, p = baue_tritt(M, t, side); q.localize(p); tr = q.build(tn.replace("Tuer", "Tritt"), coll, parent); set_frame(tr, p); tr["drehen_x"] = -side * tritt_winkel()
            out.append((ob, tr, tn))
    return out


def tritt_winkel():
    """Drehwinkel, mit dem die Klappe waagerecht steht."""
    y0, z0 = FO.kontur_u(u_z(MA.Z_TRITTKLAPPE[0])); y1, z1 = FO.kontur_u(U_SCH); return math.atan2(float(z1 - z0), float(y1 - y0))


# ====================================================================== Dachhaut und Wagenenden
def dachhaut(mbs, w, M):
    """Glattes Dach in Wagenfarbe; im Endwagen hinten die Mulde für den Stromabnehmer."""
    D = FL.Dach(); mb = mbs["kasten"]; a, b = w.x0, (X_ROHR if w.end else w.x1); G = np.unique(np.round(np.concatenate([-np.linspace(0, C, 15), np.linspace(0, C, 15)]), 5)); xk = [XN - MA.S_KANTE] if w.end else [-MA.X_KANTE, MA.X_KANTE]; fg = unary_union([box(x - 0.004, -9, x + 0.004, 9) for x in xk]); U = box(a, -C, b, C)
    if w.end:
        s0, s1, zo, zb = MA.WANNE_DACH; c = FO.U_GES - u_z(zo); m = box(XN - s1, -c, XN - s0, c); U = U.difference(m); _mulde(mb, M, D, XN - s1, XN - s0, c, zo, zb)
    U = U.difference(unary_union([g for g, _ in DA.oeffnungen(w)])); region(mb, D, U.intersection(fg), M["fuge"], KEIN, G, off=-0.0035); stufe(mb, D, U.intersection(fg), 0.0035, M["fuge"], KEIN, G); region(mb, D, U.difference(fg), M["lack"], KEIN, G)


def _mulde(mb, M, D, x0, x1, c, zo, zb):
    """Mulde: Flanken innen, Boden, vorn und hinten Bogenschotte."""
    y = float(FO.kontur_u(FO.U_GES - c)[0]); yi = y - 0.045
    for s in (1, -1): P = np.array([(x0, s * y, zo), (x1, s * y, zo), (x1, s * yi, zo), (x0, s * yi, zo), (x0, s * yi, zb), (x1, s * yi, zb)]); mb.add(P, [(0, 1, 2, 3)], M["lack"], flip_to=np.tile([0, 0, 1.0], (6, 1))); mb.add(P, [(3, 2, 5, 4)], M["dachwanne"], flip_to=np.tile([0, -s * 1.0, 0], (6, 1)))
    mb.add(np.array([(x0, -yi, zb), (x1, -yi, zb), (x1, yi, zb), (x0, yi, zb)]), [(0, 1, 2, 3)], M["dachwanne"], flip_to=np.tile([0, 0, 1.0], (4, 1))); u = np.linspace(-c, c, 33); P = D.surface(np.zeros(33), u); g = Polygon(list(map(tuple, P[:, 1:])) + [(yi, zo), (yi, zb), (-yi, zb), (-yi, zo)][::1 if P[-1, 1] > 0 else -1]).buffer(0); p, t = bau.triangulate_2d(g)
    for x, d in ((x0, 1.0), (x1, -1.0)): mb.add(np.column_stack([np.full(len(p), x), p]), t.tolist(), M["dachwanne"], flip_to=np.tile([d, 0, 0], (len(p), 1)))


B_GANG, Z_GANG = 0.460, (1.250, 3.230)                 # halbe Breite und Höhe des Durchgangs
Z_BALG = (0.440, 3.420)


def gang(m=0.0, zu=None): return rrect(-B_GANG - m, (Z_GANG[0] if zu is None else zu) - m, B_GANG + m, Z_GANG[1] + m, 0.09 + m, 5)


def querschnitt(einzug=0.0, z0=MA.Z_UK):
    h = FL.halbprofil(z0, None, 50, einzug); return Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0)


def stirnwand(mbs, w, M, x, s):
    """Wagenende: Kante in Wagenfarbe nach innen gezogen, dunkle Stirnwand mit Durchgang, Schürzenstücke; s = Richtung nach außen."""
    mb = mbs["kasten"]; voll, kern = querschnitt(), querschnitt(0.040); tor = gang(0.02); platte = lambda g, xx, m: (lambda pt: mb.add(np.column_stack([np.full(len(pt[0]), xx), pt[0]]), pt[1].tolist(), M[m], flip_to=np.tile([float(s), 0, 0], (len(pt[0]), 1))))(bau.triangulate_2d(g))
    kern = kern.difference(box(-3, 0, 3, MA.Z_UK + 0.001)); platte(voll.difference(kern), x, "lack"); platte(kern.difference(tor), x - s * 0.045, "stirnwand"); c = np.asarray(shapely.geometry.polygon.orient(kern, 1.0).exterior.coords)[:-1]; n = len(c); V = np.array([0, 2.2]) - c; mb.add(np.concatenate([np.column_stack([np.full(n, x), c]), np.column_stack([np.full(n, x - s * 0.045), c])]), [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], M["stirnwand"], flip_to=np.tile(np.column_stack([np.zeros(n), V]), (2, 1)))
    # Schürzenstück am Wagenende (Zeichnung): unten geschlossene graue Wanne, darüber helle Klappe mit drei Steckdosendeckeln
    Q = FL.Wanne(); L = MA.S_SCHUERZE_H[1] - MA.S_SCHUERZE_H[0]; xa, xb = sorted((x - s * 0.012, x - s * (0.012 + L))); uo = u_z(0.974); hell = box(-99, U_KN, 99, 9).union(box(-99, -9, 99, -U_KN)); g = box(xa, -uo, xb, uo); xi = x - s * (0.012 + L); fg = unary_union([rand_innen(box(min(xi + s * p, xi + s * r), min(q * u_z(0.728), q * u_z(0.936)), max(xi + s * p, xi + s * r), max(q * u_z(0.728), q * u_z(0.936))).buffer(-0.018).buffer(0.018, quad_segs=3), 0.006) for p, r in ((0.030, 0.155), (0.165, 0.365), (0.375, 0.580)) for q in (1, -1)] + [box(xi + s * 0.600 - 0.003, -9, xi + s * 0.600 + 0.003, 9).intersection(hell)])
    zt = 0.912; T = [(t[0] - t[1] / 2 - 0.025, t[0] + t[1] / 2 + 0.025) for t in w.tuer(1) if xa - 0.6 < t[0] < xb + 0.6]; g = g.difference(unary_union([box(a, u_z(zt), b, 9).union(box(a, -9, b, -u_z(zt))) for a, b in T])) if T else g; fg = fg.intersection(g); innen = lambda q: any(a < q < b for a, b in T)          # unter der hinteren Tür niedriger, dort liegt die unterste Stufe
    region(mb, Q, fg, M["fuge"], KEIN, GU, off=-0.004); stufe(mb, Q, fg, 0.004, M["fuge"], KEIN, GU); region(mb, Q, g.intersection(hell).difference(fg), M["schuerze"], KEIN, GU); region(mb, Q, g.difference(hell).difference(fg), M["wanne"], KEIN, GU)
    prof = lambda h: (lambda y, z: Polygon(np.vstack([np.column_stack([y, z]), np.column_stack([-y, z])[::-1]])).buffer(0))(*FO.kontur_u(np.linspace(0, u_z(h), 40))); K = [xa] + sorted(q for t in T for q in t if xa < q < xb) + [xb]; hoch = lambda q: zt if innen(q) else 0.974
    for xx, d, h in [(xi, -s, hoch(xi)), (x - s * 0.012, s, 0.974)] + [(q, 1.0 if innen(q + 0.01) else -1.0, None) for q in K[1:-1]]: p2, t2 = bau.triangulate_2d(prof(h) if h else prof(0.974).difference(box(-3, 0, 3, zt))); mb.add(np.column_stack([np.full(len(p2), xx - d * 0.001), p2]), t2.tolist(), M["schott"], flip_to=np.tile([float(d), 0, 0], (len(p2), 1)))
    for a, b in zip(K[:-1], K[1:]): h = hoch((a + b) / 2); y = float(FO.kontur_u(np.array([u_z(h)]))[0][0]); mb.add(np.array([(a, -y, h), (b, -y, h), (b, y, h), (a, y, h)]), [(0, 1, 2, 3)], M["schott"], flip_to=np.tile([0, 0, 1.0], (4, 1)))
    [add_box(mb, M["schott"], (0.06, 0.30, 0.10), (xx, q * (0.92 if innen(xx) else 1.08), 0.99), r=0.0) for xx in (xa + 0.15, xb - 0.15) for q in (1, -1)]


def _rand(mb, Q, g, d, mat):
    c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords), 0.10); n = len(c); A, B = Q.place(c[:, 0], c[:, 1], 0.0), Q.place(c[:, 0], c[:, 1], -d); m = Q.surface(np.array([g.centroid.x]), np.array([g.centroid.y]))[0]; V = A - m; mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat, flip_to=np.concatenate([V, V]))


def balg(M):
    """Halber doppelter Wellenbalg eines Wagenendes: Wagenende bei x = 0, Trennebene bei x = +0,203; innen helle Falten, Boden mit Riffelblech."""
    mb = MeshBuilder(); L = MA.SPALT; h = FL.halbprofil(Z_BALG[0], None, 60, 0.085); g = Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0).intersection(box(-3, Z_BALG[0], 3, Z_BALG[1])).buffer(-0.10, join_style=1).buffer(0.10, quad_segs=5)

    def schlauch(g, xs, hs, mat, nach, zu=None):
        c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords)[:-1], 0.22); m = len(c); u = np.roll(c, -1, 0) - np.roll(c, 1, 0); nn = np.stack([u[:, 1], -u[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); P = np.array([np.column_stack([np.full(m, x), c + nn * a]) for x, a in zip(xs, hs)]); F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(xs) - 1) for j in range(m) if zu is None or max(c[j, 1], c[(j + 1) % m, 1]) > zu]; mb.add(P.reshape(-1, 3), F, mat, flip_to=np.tile(np.column_stack([np.zeros(m), nn * nach]), (len(xs), 1)))
    xs, hs = [-0.05], [-0.030]; k = 4; t = (L - 0.012 + 0.03) / k
    for i in range(k): a = -0.03 + t * i; xs += [a + t * .10, a + t * .36, a + t * .62, a + t * .90]; hs += [-0.045, 0.0, 0.0, -0.045]
    xs += [L - 0.010, L - 0.008, L]; hs += [-0.02, 0.018, 0.018]; schlauch(g, xs, hs, M["balg"], 1)
    schlauch(gang(0.015), [-0.06, 0.02] + [0.02 + 0.0305 * (i + 1) for i in range(6)], [0.0, 0.0] + [0.028 if i % 2 == 0 else 0.0 for i in range(6)], M["balg_innen"], -1, Z_GANG[0] + 0.002); ring = g.buffer(0.018, join_style=1).difference(gang(0.0)); p, tt = bau.triangulate_2d(ring); mb.add(np.column_stack([np.full(len(p), L - 0.0005), p]), tt.tolist(), M["balg"], flip_to=np.tile([1.0, 0, 0], (len(p), 1)))
    add_box(mb, M["riffelblech"], (L + 0.06, 2 * B_GANG + 0.02, 0.012), ((L - 0.06) / 2, 0, Z_GANG[0] - 0.006), r=0.0); add_box(mb, M["riffelblech"], (0.16, 2 * B_GANG - 0.04, 0.006), (L - 0.07, 0, Z_GANG[0] + 0.004), r=0.002)
    return mb


def baue_kasten(mbs, w, M):
    for s in (1, -1): seitenwand(mbs, w, M, s)
    dachhaut(mbs, w, M); wanne(mbs, w, M); unterboden(mbs["kasten"], w, M); stirnwand(mbs, w, M, w.x0, -1)
    if not w.end: stirnwand(mbs, w, M, w.x1, 1)
    for s in (1, -1):
        for t in w.tuer(s):
            if w.bauch[0] < t[0] < w.bauch[1]: trittkasten(mbs["kasten"], M, t, s)
            nischenhaut(mbs["kasten"], M, w, t, s)
