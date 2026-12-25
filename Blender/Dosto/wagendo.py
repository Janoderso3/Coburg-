"""Wagenkasten der Doppelstockwagen: Seitenwände mit Fenstern, Türöffnungen, Klappen und Farbstreifen, Dach mit Klimagittern, gerundete
Wagenenden, Unterboden; Türblätter als eigene Objekte. Koordinaten und Maße in massedo.py."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechendo as FL
import bau
import massedo as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rrect, set_frame
from flaechendo import laibung
from wagen import region, rand_innen

R_E = 0.050                               # Rundung der senkrechten Kante am Wagenende
X_S = MA.X_E - R_E                        # bis hier läuft die ebene Seitenwand
KEIN = np.array([])


def _stufen(grad=2.6):
    """Höhen, an denen die Haut geteilt wird, damit die Wölbung rund bleibt."""
    w = np.arctan2(FL.PN[:, 1], FL.PN[:, 0]); out = [float(FL.PZ[0])]; a = w[0]
    for z, b in zip(FL.PZ, w):
        if abs(b - a) > math.radians(grad): out.append(float(z)); a = b
    return np.array([z for z in out if z < FL.Z_T])


GB = np.unique(np.concatenate([_stufen(), [.70, 1.6, 2.1, 2.6, 3.0]])); GB_FEIN = _stufen(5.0)
O = FL.Oben()
YT = FL.Y_T
GY = np.array([-.47, -.44, -.40, -.30, -.15, 0, .15, .30, .40, .44, .47])


def fuge(pts, b=0.006): return LineString(pts).buffer(b / 2, cap_style=2, join_style=2)
def at(S, a, b, off=0.0): return S.place(np.array([float(a)]), np.array([float(b)]), off)[0]
def nn(S, a, b): return S.normal(np.array([float(a)]), np.array([float(b)]))[0]


# ======================================================================= Rahmen als gezogenes Profil
def ringpunkte(q, r, d, n=5, m=0, mo=0):
    """Rechteck q = (x0, x1, z0, z1) mit Eckradius r, um d nach innen versetzt; immer gleich viele Punkte. m, mo = Zwischenpunkte."""
    x0, x1, z0, z1 = q; r = max(r - d, .003); out = []; E = [(x1 - d - r, z1 - d - r, 0), (x0 + d + r, z1 - d - r, 90), (x0 + d + r, z0 + d + r, 180), (x1 - d - r, z0 + d + r, 270)]
    for k, (cx, cz, a) in enumerate(E):
        for i in range(n + 1): t = math.radians(a + 90 * i / n); out.append((cx + r * math.cos(t), cz + r * math.sin(t)))
        cx2, cz2, a2 = E[(k + 1) % 4]; p = np.array(out[-1]); s = np.array([cx2 + r * math.cos(math.radians(a2)), cz2 + r * math.sin(math.radians(a2))]); z = m if k % 2 else mo
        for i in range(z): out.append(tuple(p + (s - p) * (i + 1) / (z + 1)))
    return np.array(out)


def gezogen(mb, S, ringe, mat, zu=True):
    """Streifen zwischen Ringen gleicher Punktzahl [(Punkte (n, 2), Höhe über der Haut)]; Normalen längs glatt, quer kantig."""
    P = [S.place(c[:, 0], c[:, 1], h) for c, h in ringe]; n = len(P[0]); i = np.arange(n if zu else n - 1); j = (i + 1) % n
    for A, B in zip(P, P[1:]):
        t = np.roll(A, -1, 0) - np.roll(A, 1, 0)
        if not zu: t[0], t[-1] = A[1] - A[0], A[-1] - A[-2]
        N = np.cross(t, B - A); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); nr = S.normal(ringe[0][0][:, 0], ringe[0][0][:, 1]); v = np.einsum("ij,ij->i", N, nr); s = np.sign(np.median(v)) if abs(np.median(v)) > .02 else 1.0; mb.add(np.concatenate([A, B]), np.stack([i, j, n + j, n + i], 1).tolist(), mat, normals=np.concatenate([N, N]) * s, flip_to=np.concatenate([N, N]) * s)


def loch(q, r=MA.F_R, n=5): return Polygon(ringpunkte(q, r, 0.0, n))


def fenster(mb, gl, M, S, q, r=MA.F_R, punkt=False):
    """Fenster mit Gummirahmen, hellem Klemmprofil und zurückliegender Scheibe."""
    m = 5 if q[2] > 3.15 else 0; R = lambda d: ringpunkte(q, r, d, 5, m); G = [(0.0, -.002), (.002, .005), (.007, .009), (.017, .009), (.022, .003)]; gezogen(mb, S, [(R(d), h) for d, h in G], M["gummi"]); gezogen(mb, S, [(R(d), h) for d, h in ((.022, .003), (.0235, .0058), (.0345, .0058), (.036, .002))], M["klemmprofil"]); gezogen(mb, S, [(R(d), h) for d, h in ((.036, .002), (.043, -.006), (.043, -.012))], M["gummi"])
    s = Polygon(R(.043)); region(gl, S, s, M["glas"], KEIN, GB, off=-.009); laibung(mb, S, s, .045, M["rahmen"], step=.12 if m else .5, off0=-.012)
    if punkt: x, z = (q[0] + q[1]) / 2, q[3] - .085; punktmarke(mb, M, S, x, z)


def punktmarke(mb, M, S, x, z):
    """Einschlagpunkt eines Notausstiegsfensters: weißer Punkt mit rotem Ring auf schwarzem Feld."""
    region(mb, S, box(x - .048, z - .045, x + .048, z + .060), M["rahmen"], KEIN, KEIN, off=-.0078); region(mb, S, Point(x, z).buffer(.026, 8), M["weiss"], KEIN, KEIN, off=-.0070); region(mb, S, Point(x, z).buffer(.0125, 6), M["rot_punkt"], KEIN, KEIN, off=-.0064)


# ======================================================================= Seitenwand
def umriss(w):
    """Seitenwand in der Seitenansicht: zwischen den Türen bis zur Wannenunterkante, über den Drehgestellen bis zum Band."""
    z1 = FL.Z_T; zs = MA.ENDE[0][1] + (X_S - MA.ENDE[0][0]) / (MA.ENDE[1][0] - MA.ENDE[0][0]) * (MA.ENDE[1][1] - MA.ENDE[0][1]); u = [(MA.WANNE[0][0], FL.Z_UU)] + MA.WANNE; h = u + [MA.ENDE[0], (X_S, zs), (X_S, z1)]; v = u + [(MA.X_K, MA.BAND[0]), (MA.X_K, z1)] if w.steuer else h
    return Polygon(v + [(-a, b) for a, b in h[::-1]]).buffer(0)


def _band():
    """Lichtgraues Band einschließlich der Stufe neben den Türen (beide Wagenhälften)."""
    s, a = MA.STUFE, MA.BAND_T; r = [(s[0][0], a[1]), s[1], (20.0, MA.BAND[1]), (20.0, .5), (8.6, .5), (8.6, .9), (8.165, .80), (8.141, a[0])]; return Polygon(r + [(-x, z) for x, z in r[::-1]]).buffer(0)


BAND = _band()


def farbflaechen(w, side):
    """Lackflächen in Vorrangreihenfolge (Fläche, Stoff)."""
    L = 40.0; out = [(box(-L, 0, L, MA.BAND_T[0]).intersection(box(-8.142, 0, 8.142, 9)), "schuerze"), (BAND, "band"), (box(-L, MA.Z_ROT - .010, L, 9), "dach")]; s = MA.STREIFEN
    if w.erste: a, b = sorted(-side * q for q in MA.GELB); out.append((box(a, s[0], b, s[1]), "gelb_klasse"))          # GELB zählt nach rechts aus Sicht des Betrachters
    out.append((box(-L, s[0], MA.X_STREIFEN_ST if w.steuer else L, s[1]), "streifen")); return out


def tuer_loch(t, w=0.0): return box(t[0] + w, MA.TUER[2] + w, t[1] - w, MA.TUER[3] - w)


def fugen(w, side):
    """Feine Fugen: Türmodule, Bandnaht, Klappen."""
    out = []; f0, f1, zo = MA.FUGE_TUER
    for e in (1, -1):
        out += [fuge([(e * f0, MA.Z_KANTE), (e * f0, zo), (e * f1, zo), (e * f1, MA.BAND_T[1])], .0045)]
        c = w.ecke(side, e); zm = 1.103; k = [(e * 8.165, zm - .020), (e * 8.36, zm)]
        out.append((fuge(k + [(e * MA.X_K, zm)], .004) if c == "S" else fuge(k + [(e * 12.965, zm), (e * 13.060, MA.BAND[1])], .004)))
    return unary_union(out)


def _klappen(w, side):
    return [e for e in (1, -1) if w.ecke(side, e) == "C"]


def seitenwand(mbs, w, M, side):
    S = FL.Seite(side); mb, gl = mbs["kasten"], mbs["glas"]; U = umriss(w); fen = w.fenster(side); tue = w.tueren(); lo = [loch(q[:4]) for q in fen] + [tuer_loch(t) for t in tue] + [rrect(MA.ANZEIGE[0], MA.ANZEIGE[2], MA.ANZEIGE[1], MA.ANZEIGE[3], .012, 2)] + [box(a, c, b, d) for a, b, c, d in w.nischen(side)]; ausschnitt = _gitterloecher(w, side); lo += [g for g, _ in ausschnitt]
    wand = U.difference(unary_union(lo)); kl = []
    for e in _klappen(w, side):
        for q in (MA.KLAPPE_O, MA.KLAPPE_U): a, b = sorted((e * q[0], e * q[1])); kl.append(rrect(a, q[2], b, q[3], .012, 2))
    fg = unary_union([fugen(w, side)] + [g.difference(g.buffer(-.012, join_style=2)) for g in kl]); fk = unary_union([g.difference(g.buffer(-.012, join_style=2)) for g in kl]) if kl else Polygon(); band = unary_union([BAND, box(-20, MA.STREIFEN[0], 20, MA.STREIFEN[1])]); rest = wand
    if kl: region(mb, S, rest.intersection(fk), M["fuge"], KEIN, GB, off=-.010); rest = rest.difference(fk)
    dg = box(-30, MA.BAND_T[0], 30, 9)
    for g, mat in ((fg.intersection(band).intersection(dg), "fuge_grau"), (fg.difference(band).intersection(dg), "fuge_rot"), (fg.difference(dg), "fuge")): region(mb, S, rest.intersection(g), M[mat], KEIN, GB, off=-.003)
    rest = rest.difference(fg)
    for g, mat in farbflaechen(w, side): region(mb, S, rest.intersection(g), M[mat], KEIN, GB); rest = rest.difference(g)
    region(mb, S, rest, M["lack"], KEIN, GB)
    for q in fen: fenster(mb, gl, M, S, q[:4], punkt=q[4] == "n")
    for t in tue: tuerrahmen(mb, M, S, t)
    anzeige(mb, gl, M, S)
    for q in w.nischen(side): _nische(mb, M, S, q)
    for g, fuell in ausschnitt: fuell(mb, M, S, g)
    for e in _klappen(w, side): _schaltschrank(mb, M, S, e)
    if w.steuer: [_taster(mb, M, S, MA.TASTER_ROLLI[0], z) for z in MA.TASTER_ROLLI[1:]]
    if w.steuer and side > 0: _wc_klappen(mb, M, S)
    _kanten(mb, M, S, U, side, w)
    for e in (1, -1):
        if w.ecke(side, e) != "S": _bandkasten(mbs, M, S, e, w.ecke(side, e))


def tuerrahmen(mb, M, S, t):
    """Türöffnung mit Gummidichtung, Regenleiste darüber und Schwelle."""
    p = tuer_loch(t); laibung(mb, S, p, .095, M["tuerlaibung"], step=1.0); q = (t[0], t[1], MA.TUER[2], MA.TUER[3]); gezogen(mb, S, [(ringpunkte(q, .004, d, 1), h) for d, h in ((-.006, .0005), (-.004, .004), (.006, .004), (.010, -.006))], M["gummi"]); c = (t[0] + t[1]) / 2; L, z = MA.RINNE; xs = np.array([c - L / 2, c - L / 2 + .012, c + L / 2 - .012, c + L / 2]); r = .021; a = np.linspace(-math.pi / 2, math.pi / 2, 9); s = np.array([0.0, 1, 1, 0])
    V = np.array([S.place(np.full(9, x), z + r * np.sin(a), .046 * k * np.cos(a)) for x, k in zip(xs, s)]); n = S.normal(np.zeros(9), z + r * np.sin(a)); N = n * np.cos(a)[:, None] + np.array([0, 0, 1.0]) * np.sin(a)[:, None]; mb.add(V.reshape(-1, 3), [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(3) for j in range(8)], M["lack"], normals=np.tile(N, (4, 1)), flip_to=np.tile(N, (4, 1)))
    add_box(mb, M["edelstahl"], (t[1] - t[0] - .02, .050, .022), S.surface(c, MA.TUER[2] - .012) + S.normal(c, 1.0) * -.012, r=.004)


def anzeige(mb, gl, M, S):
    """Zugzielanzeige in der Seitenwand: Rahmen in Wagenfarbe, dunkles Glas, Feld dahinter."""
    q = MA.ANZEIGE; f = MA.ANZEIGE_FELD; p = rrect(q[0], q[2], q[1], q[3], .012, 2); i = rrect(f[0] - .035, f[2] - .022, f[1] + .035, f[3] + .022, .010, 2); region(mb, S, p.difference(i), M["lack"], KEIN, KEIN, off=.0025); gezogen(mb, S, [(ringpunkte(q, .012, d, 2), h) for d, h in ((-.004, 0.0), (0.0, .0025))], M["fuge_rot"]); laibung(mb, S, i, .020, M["rahmen"], step=.4, off0=.0025); region(mb, S, i, M["rahmen_schwarz"], KEIN, KEIN, off=-.017); region(gl, S, i, M["glas_front"], KEIN, KEIN, off=-.004)


def _nische(mb, M, S, q):
    """Vertiefter Kasten mit Bremsabsperrhahn und Anschriftentafel, von außen offen."""
    g = box(q[0], q[2], q[1], q[3]); laibung(mb, S, g, .041, M["fuge_grau"], step=1.0); region(mb, S, g, M["unterflur"], KEIN, KEIN, off=-.040); region(mb, S, rand_innen(g, .010), M["fuge_rot"], KEIN, KEIN, off=.0008); c, z = (q[0] + q[1]) / 2, (q[2] + q[3]) / 2; n = nn(S, c, z); add_box(mb, M["weiss"], (.105, .004, .150), at(S, c - .02, z + .055, -.037), r=.002); innen = abs(c) > 8.1
    p = at(S, c + .015, z - .030, -.026); cylinder(mb, M["gelb" if innen else "alu"], p + [0, 0, -.115], p + [0, 0, .030], .014, 10); add_lathe(mb, M["gelb" if innen else "alu"], [(0, .022), (.024, .018), (.030, .008), (.030, -.010), (.018, -.012)], 14, mat4(frame_from_axis(n), p)); add_box(mb, M["hahn_rot"], (.018, .010, .105), p + n * .019 + [.028, 0, -.028], r=.004, rot=bau.rot_y(math.radians(-32)))


# ----------------------------------------------------------------------- Gitter in Wand und Dachschräge
def _gitterloecher(w, side):
    """Ausschnitte mit zugehöriger Füllung: Klimagitter in der Dachschräge, Lüftungsgitter, Führerstandsklima."""
    out = []
    for e in (1, -1):
        c = w.ecke(side, e); s = lambda q: tuple(sorted((e * q[0], e * q[1]))) + tuple(q[2:]); q = s(MA.KLIMA_ST if c == "S" else MA.KLIMA); out.append((box(q[0], q[2], q[1], q[3]), lambda mb, M, S, g, q=q: _klima(mb, M, S, q)))
        if c in "CG" or c == "S" and side > 0: q = s(MA.KLIMA_FEIN if c != "S" else MA.KLIMA_FEIN_ST); out.append((rrect(q[0], q[2], q[1], q[3], .02, 3), lambda mb, M, S, g, q=q: _feingitter(mb, M, S, g, q)))
        if c == "G": q = s(MA.GITTER); out.append((box(q[0], q[2], q[1], q[3]), lambda mb, M, S, g, q=q: _lueftung(mb, M, S, g, q)))
        if c == "S": out.append((Polygon(MA.KUEHLER), _kuehler)); out += [(box(a, z0 + 2 * k * (z1 - z0) / 9, b, z0 + (2 * k + 1) * (z1 - z0) / 9), _schlitz) for a, b, z0, z1 in ((MA.SCHLITZE_ST, MA.SCHLITZE_WC) if side > 0 else (MA.SCHLITZE_ST,)) for k in range(5)]
    return out


def _wc_klappen(mb, M, S):
    """Versorgungsklappen des WC links am Steuerwagen: Steckdose im Band, Klappe auf der Schürze, Füll- und Entleerungsklappe."""
    a, b, z0, z1 = MA.WC_DOSE; g = rrect(a, z0, b, z1, .006, 2); region(mb, S, g.buffer(.008, join_style=1), M["fuge_grau"], KEIN, KEIN, off=.002); region(mb, S, g, M["nische"], KEIN, KEIN, off=.003)
    for (a, b, z0, z1), f, t in zip(MA.WC_KLAPPEN, ("fuge", "fuge_rot", "fuge_grau"), ("schuerze", "lack", "band")):
        g = rrect(a, z0, b, z1, .010, 2); region(mb, S, rand_innen(g, .008), M[f], KEIN, KEIN, off=.0012); region(mb, S, g.buffer(-.008), M[t], KEIN, KEIN, off=.0016); _schraube(mb, M["schraube"], S, (a + b) / 2, z0 + .035, .0016, .012, .003)


def _taster(mb, M, S, x, z): T = mat4(frame_from_axis(nn(S, x, z)), at(S, x, z)); add_lathe(mb, M["rahmen"], [(.030, .010), (.037, .007), (.040, 0.0)], 20, T); add_lathe(mb, M["taster_gruen"], [(0.0, .013), (.022, .012), (.030, .009)], 20, T)


def _schlitz(mb, M, S, g): laibung(mb, S, g, .030, M["lack_innen"], step=.6); region(mb, S, g, M["nische"], KEIN, KEIN, off=-.028)


def _stab(mb, mat, S, x0, x1, z, b=.012, d=.022, off=-.004, kipp=.35):
    """Waagerechte Lamelle zwischen x0 und x1 auf der Haut."""
    c = (x0 + x1) / 2; n = nn(S, c, z); t = np.cross(n, [1.0, 0, 0]); t = t if t[2] > 0 else -t; a = math.cos(kipp) * n + math.sin(kipp) * t; u = np.cross(a, [1.0, 0, 0]); add_box(mb, mat, (abs(x1 - x0), d, b), at(S, c, z, off - d / 2), r=.0, rot=np.column_stack([[1.0, 0, 0], a, u if u[2] > 0 else -u]))


def _klima(mb, M, S, q):
    """Offene Luftansaugung des Klimageräts: drei Lamellenfelder, darunter fünf Klappen mit Schnappern."""
    x0, x1, z0, z1 = q; e = 1 if x0 > 0 else -1; m = M["dach"]; g = box(x0, z0, x1, z1); laibung(mb, S, g, .080, m, step=.4); region(mb, S, g, M["nische"], KEIN, GB_FEIN, off=-.078); region(mb, S, g.buffer(.022, join_style=2).difference(g), m, KEIN, GB_FEIN, off=.006); laibung(mb, S, g.buffer(.022, join_style=2), .006, m, step=.5, off0=.006); a = lambda d: x0 + d if e > 0 else x1 - d; b3 = (x1 - x0) / 1.97; F = [(.020, .635 * b3), (.675 * b3, 1.255 * b3), (1.295 * b3, x1 - x0 - .020)]; zl = z0 + .112
    for f in F:
        u, v = sorted((a(f[0]), a(f[1])))
        for z in np.linspace(zl + .022, z1 - .022, 8): _stab(mb, m, S, u, v, z, b=.010, d=.034, off=.004, kipp=-.55)
    for d in (.0, .645 * b3, 1.265 * b3, x1 - x0 - .010): u = a(d + .005); _steg(mb, m, S, u, zl, z1, .030)
    _steg_quer(mb, m, S, x0, x1, zl, .022)
    n = 5; b = (x1 - x0) / n
    for k in range(n):
        u, v = x0 + k * b + .006, x0 + (k + 1) * b - .006; h = box(u, z0 + .006, v, zl - .012); region(mb, S, h, m, KEIN, KEIN, off=-.004); laibung(mb, S, h, .012, M["fuge_dach"], step=.6, off0=-.004)
        for t in (.5,): c = u + (v - u) * t; add_box(mb, M["rahmen"], (.034, .024, .060), at(S, c, z0 + .034, .004), r=.005, rot=_rahmen(S, c, z0 + .034)); add_box(mb, M["rahmen"], (.070, .010, .014), at(S, c, z0 + .070, .006), r=.003, rot=_rahmen(S, c, z0 + .070))


def _rahmen(S, x, z):
    """Drehmatrix: x längs, y nach außen, z die Haut hinauf."""
    n = nn(S, x, z); t = np.cross([1.0, 0, 0], n); t = t if t[2] > 0 else -t; return np.column_stack([[1.0, 0, 0] if np.dot(np.cross([1.0, 0, 0], n), t) > 0 else [-1.0, 0, 0], n, t])


def _steg(mb, m, S, x, z0, z1, b):
    a, c = at(S, x, z0), at(S, x, z1); n = nn(S, x, (z0 + z1) / 2); d = c - a; L = np.linalg.norm(d); d /= L; add_box(mb, m, (b, .040, L), (a + c) / 2 - n * .014, r=.003, rot=np.column_stack([np.cross(n, d), n, d]))


def _steg_quer(mb, m, S, x0, x1, z, b): add_box(mb, m, (x1 - x0, .040, b), at(S, (x0 + x1) / 2, z, -.014), r=.003, rot=_rahmen(S, (x0 + x1) / 2, z))


def _feingitter(mb, M, S, g, q):
    """Feines Gitter aus stehenden Lamellen im verschraubten Rahmen (Fortluft)."""
    x0, x1, z0, z1 = q; m = M["dach"]; laibung(mb, S, g, .040, m, step=.4); region(mb, S, g, M["nische"], KEIN, GB_FEIN, off=-.038); a = g.buffer(.030, join_style=1); region(mb, S, a.difference(g), m, KEIN, GB_FEIN, off=.004); laibung(mb, S, a, .004, M["fuge_dach"], step=.5, off0=.004)
    n = nn(S, 12, (z0 + z1) / 2); p0, p1 = at(S, 0, z0 + .002, -.009), at(S, 0, z1 - .002, -.009); d = p1 - p0; L = np.linalg.norm(d); d /= L; c = (p0 + p1) / 2; k = round((x1 - x0) / .0388); t = (x1 - x0) / k; R = np.column_stack([np.cross(n, d), n, d])
    for i in range(k): add_box(mb, M["gitterlamelle"], (t * .46, .014, L), c + [x0 + (i + .5) * t, 0, 0], r=0.0, rot=R)
    for x in np.linspace(x0, x1, 6):
        for z in (z0 - .015, z1 + .015): _schraube(mb, M["schraube"], S, x, z, .004)
    for x in (x0 - .015, x1 + .015):
        for z in np.linspace(z0 + .08, z1 - .08, 2): _schraube(mb, M["schraube"], S, x, z, .004)


def _schraube(mb, mat, S, x, z, off=0.0, r=.009, h=.003): add_lathe(mb, mat, [(0.0, h), (r * .75, h), (r, 0.0)], 8, mat4(frame_from_axis(nn(S, x, z)), at(S, x, z, off)))


def _lueftung(mb, M, S, g, q):
    """Lüftungsgitter der Ecke G: roter Rahmen mit stehenden Stäben vor dunklem Grund."""
    x0, x1, z0, z1 = q; m = M["lack"]; laibung(mb, S, g, .045, M["lack_innen"], step=1.0); region(mb, S, g, M["lack_innen"], KEIN, KEIN, off=-.043); a = g.buffer(.028, join_style=2); region(mb, S, a.difference(g), m, KEIN, KEIN, off=.004); laibung(mb, S, a, .004, M["fuge_rot"], step=1.0, off0=.004); n = nn(S, x0, 1.6); c = at(S, 0, (z0 + z1) / 2, -.012)
    for x in np.arange(x0 + .022, x1 - .010, .0365): add_box(mb, m, (.0135, .022, z1 - z0), c + [x, 0, 0], r=0.0)
    for z in np.linspace(z0, z1, 4)[1:-1]: add_box(mb, m, (x1 - x0, .012, .016), at(S, (x0 + x1) / 2, z, -.030), r=0.0)
    for x in np.linspace(x0, x1, 5):
        for z in (z0 - .014, z1 + .014): _schraube(mb, M["lack"], S, x, z, .004, .008)


def _kuehler(mb, M, S, g):
    """Klimagitter des Führerstands: aufgesetzter roter Rahmen mit zwei Scharnieren und stehenden Lamellen."""
    m = M["lack"]; P = np.array(MA.KUEHLER); a = g.buffer(.055, join_style=2); laibung(mb, S, g, .050, M["lack_innen"], step=.10); region(mb, S, g, M["nische"], KEIN, GB, off=-.048); region(mb, S, a.difference(g), m, KEIN, GB, off=.014); laibung(mb, S, a, .014, m, step=.10, off0=.014); laibung(mb, S, g, .014, m, step=.10, off0=.014)
    for t in np.linspace(0, 1, 22)[1:-1]:
        p, q = P[0] + (P[1] - P[0]) * t, P[3] + (P[2] - P[3]) * t; zz = np.linspace(0, 1, 7); X, Z = p[0] + (q[0] - p[0]) * zz, p[1] + (q[1] - p[1]) * zz; A, B = S.place(X - .0075, Z, -.004), S.place(X + .0075, Z, -.012); N = S.normal(X, Z); mb.add(np.concatenate([A, B]), [(i, i + 1, 7 + i + 1, 7 + i) for i in range(6)], m, normals=np.concatenate([N, N]), flip_to=np.concatenate([N, N]))
    for x in (P[3][0] + .10, P[2][0] - .10): c = at(S, x, P[3][1] + .045, .016); add_box(mb, M["rahmen"], (.120, .040, .032), c, r=.006, rot=_rahmen(S, x, P[3][1] + .045))
    for t in (.12, .5, .88): x = P[0][0] + (P[1][0] - P[0][0]) * t; _schraube(mb, M["fuge_rot"], S, x, P[0][1] - .030, .014, .010)


def _schaltschrank(mb, M, S, e):
    """Ecke C: Griffmulden, Lüftungsschlitz und Schrauben der beiden Klappen."""
    for x, z in ((11.77, 2.73), (12.56, 2.73), (11.76, 1.725), (12.56, 1.725)):
        x *= e; g = rrect(x - .073, z - .045, x + .073, z + .045, .010, 2); region(mb, S, g, M["fuge"], KEIN, KEIN, off=.0006); region(mb, S, rand_innen(g, .013), M["alu"], KEIN, KEIN, off=.0030); add_box(mb, M["alu"], (.095, .012, .028), at(S, x, z - .012, .004), r=.004)
    a, b, z0, z1 = MA.SCHLITZ; a, b = sorted((e * a, e * b)); g = box(a, z0, b, z1); r = box(a - .055, z0 - .078, b + .055, z1 + .064); region(mb, S, r.difference(g), M["lack"], KEIN, KEIN, off=.009); laibung(mb, S, r, .009, M["fuge_rot"], step=1.0, off0=.009); laibung(mb, S, g, .009, M["lack_innen"], step=1.0, off0=.009); region(mb, S, g, M["nische"], KEIN, KEIN, off=.0010)
    for x in np.arange(a + .010, b, .0190): add_box(mb, M["gitter"], (.0055, .004, z1 - z0), at(S, x, (z0 + z1) / 2, .004), r=0.0)
    for x in np.linspace(a - .02, b + .02, 13): _schraube(mb, M["lack"], S, x, z0 - .055, .009, .006, .002)
    for x, z in ((11.47, 3.115), (12.17, 3.105), (12.86, 3.105), (11.37, 2.84), (12.97, 2.83), (11.37, 2.33), (12.965, 2.32), (11.52, 1.800), (12.17, 1.800), (12.80, 1.800)): _schraube(mb, M["schraube"], S, e * x, z, .0005, .013, .004)


def _bandkasten(mbs, M, S, e, ecke):
    """Fremdstromsteckdose mit weißem Leuchtfeld im Band der Ecke C, sonst nur der Abschluss."""
    if ecke != "C": return
    mb = mbs["kasten"]; a, b = sorted((e * 12.760, e * 12.968)); g = rrect(a, .995, b, 1.180, .010, 2); region(mb, S, rand_innen(g, .016), M["alu"], KEIN, KEIN, off=.004); laibung(mb, S, g, .004, M["fuge_grau"], step=.5, off0=.004); region(mb, S, g.buffer(-.016), M["weiss"], KEIN, KEIN, off=.0025); [_schraube(mb, M["schraube"], S, x, z, .004, .005, .002) for x in np.linspace(a + .008, b - .008, 4) for z in (1.003, 1.172)]


def _kanten(mb, M, S, U, side, w):
    """Umgekantete Unterkante der Seitenwand: Blechdicke nach innen."""
    c = np.asarray(shapely.geometry.polygon.orient(U, 1.0).exterior.coords)[:-1]; n = len(c); F, W = [], np.zeros((2 * n, 3)); a = S.surface(c[:, 0], c[:, 1]); b = a.copy(); b[:, 1] -= side * .050; mats = {}
    for i in range(n):
        j = (i + 1) % n
        if max(c[i, 1], c[j, 1]) > 1.30 or min(c[i, 1], c[j, 1]) < MA.Z_KANTE - .01 and abs(c[i, 0] - c[j, 0]) > 1: continue
        d = c[j] - c[i]; v = np.array([d[1], 0, -d[0]]); k = "lack" if abs(c[i, 0]) > 12.9 and abs(c[j, 0]) > 12.9 else "band" if min(c[i, 1], c[j, 1]) > .9 else "schuerze"; mats.setdefault(k, []).append((i, j, n + j, n + i))
        for q in (i, j, n + i, n + j): W[q] += v
    for k, F in mats.items(): mb.add(np.concatenate([a, b]), F, M[k], flip_to=W)


# ======================================================================= Dach
def dach(mbs, w, M):
    """Flache Dachmitte mit Quernähten, Blechstößen und kleinen Aufbauten."""
    mb = mbs["dach"]; x1 = MA.X_K if w.steuer else X_S; g = box(-X_S, -YT, x1, YT); nx = [x for x in np.arange(-11.2, 11.3, 2.8)]; fg = unary_union([box(x - .003, -YT, x + .003, YT) for x in nx]); region(mb, O, g.difference(fg), M["dach"], KEIN, GY); region(mb, O, g.intersection(fg), M["fuge_dach"], KEIN, GY, off=-.002)
    for s in (1, -1):          # Anschlagpunkte an der Dachkante
        S = FL.Seite(s)
        for x in ((7.14,) if s > 0 else (8.50, 7.98)) if w.steuer else (9.05,): _stutzen(mb, M, S, x, 4.465)
        if w.steuer and s > 0: _antenne(mb, M, S)
        if not w.steuer: _stutzen(mb, M, S, -9.05, 4.465)


def _stutzen(mb, M, S, x, z):
    p, n = at(S, x, z), nn(S, x, z); T = mat4(frame_from_axis(n), p); add_lathe(mb, M["alu"], [(0.0, .066), (.020, .064), (.026, .050), (.026, .012), (.040, .008), (.042, 0.0)], 14, T); add_box(mb, M["fuge_dach"], (.110, .008, .085), p + n * .003, r=.003, rot=_rahmen(S, x, z))


# ======================================================================= Wagenende: gerundete Kante
def _antenne(mb, M, S):
    """Schräg nach hinten geneigter Stab zwischen den Gittern der linken Dachschräge."""
    p, n = at(S, 8.930, 4.465), nn(S, 8.930, 4.465); q = p + np.array([-.130, 0.0, .150]); add_box(mb, M["fuge_dach"], (.095, .070, .016), p + n * .006, r=.004, rot=_rahmen(S, 8.930, 4.465)); cylinder(mb, M["rahmen"], p, q, .0135, 12); add_lathe(mb, M["rahmen"], [(0.0, .012), (.009, .010), (.0135, 0.0)], 12, mat4(frame_from_axis((q - p) / np.linalg.norm(q - p)), q))


def _randlinie(z0):
    """Umriss des Querschnitts von rechts unten über das Dach nach links unten: Punkte (y, z), Normalen."""
    zs = np.unique(np.concatenate([[z0, MA.BAND[1], MA.STREIFEN[0], MA.STREIFEN[1], MA.Z_ROT - .010], GB[GB > z0], [FL.Z_T]])); y, z = FL.breite(zs), zs; yo = np.array([v for v in GY if 0 < v][::-1] + [0.0]); P = np.vstack([np.stack([y, z], 1), np.stack([yo, FL.dach_z(yo)], 1)]); N = np.vstack([np.stack([np.interp(zs, FL.PZ, FL.PN[:, 0]), np.interp(zs, FL.PZ, FL.PN[:, 1])], 1), np.stack([FL._dach_n(yo, 0), FL._dach_n(yo, 1)], 1)]); N /= np.linalg.norm(N, axis=1, keepdims=True); return np.vstack([P * [-1, 1], P[-2::-1]]), np.vstack([N * [-1, 1], N[-2::-1]])


def wagenende(mbs, w, M, e):
    """Viertelrunde Kante zwischen Seitenwand/Dach und Stirnwand."""
    mb = mbs["kasten"]; zu = MA.ENDE[0][1] + (X_S - MA.ENDE[0][0]) / (MA.ENDE[1][0] - MA.ENDE[0][0]) * (MA.ENDE[1][1] - MA.ENDE[0][1]); P, N = _randlinie(MA.Z_STIRN); t = np.linspace(0, math.pi / 2, 6); V, NN = [], []
    for a in t: q = P - N * R_E * (1 - math.cos(a)); V.append(np.column_stack([np.full(len(q), e * (X_S + R_E * math.sin(a))), q])); NN.append(np.column_stack([np.full(len(q), e * math.sin(a)), N * math.cos(a)]))
    n = len(P); z = (P[:-1, 1] + P[1:, 1]) / 2; art = np.where(z > MA.Z_ROT - .011, "dach", np.where((z > MA.STREIFEN[0]) & (z < MA.STREIFEN[1]), "streifen", "lack")); V, NN = np.concatenate(V), np.concatenate(NN)
    for k in ("dach", "streifen", "lack"): j = np.nonzero(art == k)[0]; mb.add(V, [(i * n + a, i * n + a + 1, (i + 1) * n + a + 1, (i + 1) * n + a) for i in range(len(t) - 1) for a in j], M[k], normals=NN, flip_to=NN)
    for s in (1, -1):          # Zwickel unter der Stirnkante: schräger Abschluss der Seitenwand
        q = np.array([[e * X_S, s * MA.BREIT, zu], [e * X_S, s * MA.BREIT, MA.Z_STIRN], [e * MA.X_E, s * (MA.BREIT - R_E), MA.Z_STIRN], [e * (X_S + .02), s * (MA.BREIT - .004), zu + .03]]); mb.add(q, [(0, 1, 2, 3)], M["lack"], flip_to=np.tile([float(e) * .5, float(s), 0], (4, 1)))


# ======================================================================= Unterboden
def boden(mbs, w, M):
    """Unterseite: tiefe Wanne zwischen den Drehgestellen, darüber hinaus hochgezogen."""
    mb = mbs["kasten"]; W = [(MA.WANNE[0][0], FL.Z_UU)] + [(MA.WANNE[0][0], z) for z in (.30, .42)] + MA.WANNE; z0 = MA.BAND[0] + .035
    for e in (1, -1):          # Stirnseiten der Wanne
        P = np.array([(e * x, s * (float(FL.breite(z)) - .004), z) for x, z in W for s in (-1, 1)]); mb.add(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(W) - 1)], M["schuerze"], flip_to=np.tile([float(e), 0, -.4], (len(P), 1)))
        x1 = 11.90 if w.steuer and e > 0 else 12.95; P = np.array([(e * x, y, z) for x, z in ((8.40, z0), (x1, z0)) for y in (-1.36, 1.36)]); mb.add(P, [(0, 1, 3, 2)], M["trog_dunkel"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
        for y in (-.42, .42): add_box(mb, M["trog_dunkel"], (x1 - 8.5, .10, .09), (e * (8.5 + x1) / 2, y, z0 - .03), r=0.0)
    P = np.array([(x, y, FL.Z_UU) for x in (-MA.WANNE[0][0], MA.WANNE[0][0]) for y in (-FL.Y_UU, FL.Y_UU)]); mb.add(P, [(0, 1, 3, 2)], M["trog_dunkel"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
    for x in np.arange(-7.2, 7.3, 1.2): add_box(mb, M["unterflur"], (.05, 1.90, .012), (x, 0, FL.Z_UU - .004), r=0.0)


# ======================================================================= Türen
TUER_VOR = .014                           # so weit steht das Türblatt vor der Seitenwand


class Versetzt(FL._Flaeche):
    """Fläche f um d nach außen versetzt."""

    def __init__(self, f, d): self.f, self.d = f, d

    def surface(self, a, b): return self.f.place(a, b, self.d)

    def normal(self, a, b): return self.f.normal(a, b)


def tuerblatt(M, t, side, teil):
    """Ein Türblatt in Wagenkoordinaten; teil = +1 vorderes, -1 hinteres Blatt. Rückgabe (Blatt, Tasterlicht)."""
    S = Versetzt(FL.Seite(side), TUER_VOR); mb, li = MeshBuilder(), MeshBuilder(); c = (t[0] + t[1]) / 2; f = .003; g = box(c + f, MA.TUER[2] + .012, t[1] - .012, MA.TUER[3] - .012) if teil > 0 else box(t[0] + .012, MA.TUER[2] + .012, c - f, MA.TUER[3] - .012); b, z0, z1 = MA.TFENSTER; xf = c + teil * MA.TFENSTER_X; q = (xf - b / 2, xf + b / 2, z0, z1); r = b / 2 - .002; blatt = g.difference(Polygon(ringpunkte(q, r, 0.0, 9))); zb = box(-30, 0, 30, MA.BAND_T[0]); kante = box(c - .030, 0, c + .030, 9); G = [(blatt.intersection(kante), "gummi"), (blatt.difference(kante).intersection(zb), "schuerze"), (blatt.difference(kante).difference(zb), "tuer")]
    for a, k in G: region(mb, S, a, M[k], KEIN, KEIN, off=-.003); region(mb, S, a, M["gummi" if k == "gummi" else "tuer_innen"], KEIN, KEIN, off=-.048, innen=True)
    for p in bau.as_polys(g):          # Schmalseiten
        d = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]; n = len(d); A, B = S.place(d[:, 0], d[:, 1], -.003), S.place(d[:, 0], d[:, 1], -.048); v = np.stack([d[:, 0] - (g.bounds[0] + g.bounds[2]) / 2, 0 * d[:, 0], (d[:, 1] - 1.7) * .3], 1); mb.add(np.concatenate([A, B]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["gummi"], flip_to=np.concatenate([v, v]))
    if teil > 0: bau.add_box(mb, M["gummi"], (.012, .012, MA.TUER[3] - MA.TUER[2] - .028), at(S, c - .001, (MA.TUER[2] + MA.TUER[3]) / 2, -.026))          # Dichtlippe, greift in das andere Blatt
    R = lambda d: ringpunkte(q, r, d, 9); gezogen(mb, S, [(R(d), h) for d, h in ((0.0, -.003), (.003, .002), (.018, .002), (.024, -.004), (.024, -.012))], M["rahmen"]); s = Polygon(R(.024)); region(mb, S, s, M["glas"], KEIN, KEIN, off=-.009); laibung(mb, S, s, .038, M["rahmen"], step=.4, off0=-.010); region(mb, S, Polygon(ringpunkte(q, r, -.012, 9)).difference(s), M["rahmen"], KEIN, KEIN, off=-.0495, innen=True)
    n = np.array([0.0, side, 0.0]); links = teil == side          # vom Bahnsteig aus linkes Blatt
    x = c + teil * .095; g2 = rrect(x - .030, 1.298, x + .030, 1.458, .012, 2); region(mb, S, g2, M["klemmprofil"], KEIN, KEIN, off=-.0005); region(mb, S, rrect(x - .013, 1.315, x + .013, 1.441, .010, 2), M["fuge"], KEIN, KEIN, off=.0003)          # Griffleiste
    if links:
        region(mb, S, rrect(x - .026, 1.632, x + .026, 1.702, .006, 2), M["fuge"], KEIN, KEIN, off=-.0012); add_lathe(mb, M["rahmen"], [(0.0, .010), (.026, .010), (.036, .006), (.041, 0.0)], 20, mat4(frame_from_axis(n), at(S, x, 1.575, -.003))); add_lathe(li, M["licht_taster"], [(0.0, .0135), (.014, .013), (.022, .0102)], 18, mat4(frame_from_axis(n), at(S, x, 1.575, -.003)))
    else: add_lathe(mb, M["fuge"], [(0.0, .001), (.017, .001)], 14, mat4(frame_from_axis(n), at(S, c + teil * .47, .905, -.003)), smooth=False); region(mb, S, box(x - .016, 1.650, x + .016, 1.695), M["fuge_grau"], KEIN, KEIN, off=-.0015)
    y = -n; xg = c + teil * .115; P = [at(S, xg, 1.02, -.048), at(S, xg, 1.02, -.100), at(S, xg, 1.88, -.100), at(S, xg, 1.88, -.048)]; bau.tube(mb, M["edelstahl"], bau.fillet_path(P, .03), .013, 8)          # Haltestange innen
    if links: add_lathe(mb, M["rahmen"], [(0.0, .012), (.030, .011), (.038, .004), (.040, 0.0)], 18, mat4(frame_from_axis(y), at(S, c + teil * .060, 1.44, -.048))); add_lathe(li, M["licht_taster"], [(0.0, .0155), (.016, .015), (.022, .0125)], 18, mat4(frame_from_axis(y), at(S, c + teil * .060, 1.44, -.048)))
    return mb, li


# ======================================================================= Zusammenbau der Außenhaut
def baue_kasten(mbs, w, M):
    for s in (1, -1): seitenwand(mbs, w, M, s)
    dach(mbs, w, M); boden(mbs, w, M); [wagenende(mbs, w, M, e) for e in ((-1,) if w.steuer else (1, -1))]
