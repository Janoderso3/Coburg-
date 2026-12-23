"""Fahrgastraum des 612: Verkleidung, Fensterringe, Gepäckablagen mit Leselampen, Decke mit Lichtbändern, Boden mit
Einstiegsstufen, Trennwände, Glastüren, Schränke am Gang, WC, Sitze und Anzeigen.

Aufteilung nach dem Datenblatt (146 Plätze) und dem Foto „Raucherabteil 612“, dessen Kamera gelöst wurde: vorn 16
Plätze (Wagen A: 1. Klasse), Einstieg, Gang zwischen Schränken, dann Wagen A: 8 Plätze, Glaswand, 40 Plätze,
Mehrzweckraum mit 6 Klappsitzen; Wagen B: 60 Plätze und WC. s = Abstand vom Übergang, Höhen h über Fußboden."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, extrude_2d, plane_map, mat4, rrect, set_frame
import flaechen612 as FL
import masse612 as MA
import sitze612 as SI
import wagen612 as WG
from wagen import region

H0, W, x = MA.Z_BODEN + 0.03, 0.095, MA.x                 # Boden: Fensterhöhe im Innenfoto liegt 3 cm tiefer über dem Belag als außen
Z_WAND = 3.42                                             # Oberkante der Seitenverkleidung
S_TF, S_VORN, S_GANG, S_ABTEIL, S_ENDWAND = 23.05, 19.15, (16.125, 17.44), 15.97, 0.30
S_GLAS_A, S_MEHR, S_HINTEN, S_WC = 14.02, 5.40, 2.08, 3.83
EINSTIEG = [(17.525, 18.68), (0.405, 1.56)]               # Türöffnungen samt Leiste
Y_STUFE = (0.83, 1.10)                                    # Kanten der beiden Innenstufen (Trittflächen z 0,945 und 0,60)
DECKE = [(1.150, 3.470), (1.020, 3.500), (0.640, 3.505), (0.620, 3.500), (0.460, 3.500), (0.440, 3.505), (0.0, 3.505)]
GBI = np.unique(np.concatenate([np.arange(1.41, Z_WAND, 0.12), [1.94, 1.965, 1.99, 2.015, 2.04]])); KEIN = np.array([])


def bi(z, s=10.0):
    """Halbe Innenbreite in der Höhe z."""
    z = np.asarray(z, float)
    if s <= MA.S_KOPF: return FL.breite(z) - W
    q = np.atleast_1d(z); y = FL.KopfSeite(1, MA.X_K).place(np.full(len(q), x(s)), q, -W)[:, 1]; return y if z.ndim else float(y[0])


def verkleidung(s=10.0):
    """Seitenverkleidung (y >= 0) als Punktfolge (y, z) vom Boden bis zur Decke, genau wie in seite()."""
    z = np.append(np.arange(H0, Z_WAND, 0.10), Z_WAND); S = FL.Seite(1) if s <= MA.S_KOPF else FL.KopfSeite(1, MA.X_K); P = S.place(np.full(len(z), x(s)), z, -W)[:, 1:]; P[0] = [bi(H0, s), H0]; return [(float(a), float(b)) for a, b in P]


def quer(s=10.0):
    """Innenquerschnitt (y, z) vom Boden bis zur Decke."""
    h = verkleidung(s) + DECKE; return Polygon(h + [(-a, b) for a, b in h[::-1]]).buffer(0)


def bahn(mb, mat, prof, sa, sb, side=1, von=(0.0, 2.6), uv=0.0):
    """Streifen längs des Wagens über ein offenes Querprofil [(y, z)], sichtbar vom Punkt von aus."""
    p = np.asarray(prof, float) * [side, 1]; w = np.asarray(von, float) * [side, 1]; l = 0.0
    for a, b in zip(p[:-1], p[1:]):
        d = b - a; n = np.array([0, d[1], -d[0]]); n = n if n[1:] @ (w - (a + b) / 2) > 0 else -n; e = np.linalg.norm(d); P = np.array([[x(sa), *a], [x(sb), *a], [x(sb), *b], [x(sa), *b]]); U = np.array([[x(sa), l], [x(sb), l], [x(sb), l + e], [x(sa), l + e]]) / uv if uv else None; l += e; mb.add(P, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1)), uvs=U)


def laengs(mb, mat, geom, sa, sb, side=1, caps=True):
    """Körper längs des Wagens aus einem Querschnitt (y >= 0, z)."""
    extrude_2d(mb, mat, geom, sb - sa, plane_map((x(sa), 0, 0), (0, side, 0), (0, 0, 1), (1, 0, 0)), caps=caps)


def quader(mb, mat, s, y, h, r=0.0):
    """Quader aus Bereichen (s0, s1), (y0, y1), Höhen (h0, h1) über Boden."""
    y0, y1 = min(y), max(y); add_box(mb, mat, (s[1] - s[0], y1 - y0, h[1] - h[0]), (x((s[0] + s[1]) / 2), (y0 + y1) / 2, H0 + (h[0] + h[1]) / 2), r=r)


# ======================================================================= Seitenverkleidung
def _ring(b, h, r, n=7):
    """Punkte und Normalen eines Rechtecks mit runden Ecken um 0."""
    P, N = [], []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for a in np.linspace(0, math.pi / 2, n) + k * math.pi / 2: q = np.array([math.cos(a), math.sin(a)]); P.append([sx * (b / 2 - r), sz * (h / 2 - r)] + q * r); N.append(q)
    return np.array(P), np.array(N)


FENSTERRING = ((-0.012, -0.012), (0.036, -W - 0.007), (0.040, -W - 0.011), (0.066, -W - 0.011), (0.082, -W + 0.001))          # (Abstand vom Glasrand, Tiefe)


def fensterring(mb, M, side, s):
    """Schwarzer, schräger Gummiring vom Glas zur Verkleidung mit cremefarbener Wulst."""
    S = FL.Seite(side); f = MA.FENSTER_RAHMEN; P, N = _ring(MA.FENSTER_B - 2 * f, MA.FENSTER_O - MA.FENSTER_U - 2 * f, MA.FENSTER_R - f); c = np.array([x(s), (MA.FENSTER_U + MA.FENSTER_O) / 2]); R = []
    for a, o in FENSTERRING: q = c + P + N * a * np.where((N[:, 1:] > 0) & (a > 0), 1 - 0.55 * N[:, 1:] ** 2, 1.0); R.append(S.place(q[:, 0], q[:, 1], o))
    G = np.array(R); G = np.concatenate([G, G[:, :1]], 1); vz = 1.0 if side > 0 else -1.0
    SI.gitter(mb, G[:2], M["gummi"], None, (False, True), vz); SI.gitter(mb, G[1:3], M["gummi"], None, (False, True), vz); SI.gitter(mb, G[2:], M["innen_lippe"], None, (False, True), vz)


def loch(s):
    a = FENSTERRING[-1][0] - 0.012; f = MA.FENSTER_RAHMEN; b, h = MA.FENSTER_B / 2 - f + a, (MA.FENSTER_O - MA.FENSTER_U) / 2 - f; c, z = x(s), (MA.FENSTER_U + MA.FENSTER_O) / 2; return rrect(c - b, z - h - a, c + b, z + h + a * 0.45, MA.FENSTER_R - f + a, n=6)


def seite(mb, M, wg, side):
    """Seitenverkleidung mit Fenstern; an Schränken und WC offen."""
    S = FL.Seite(side); lo = [loch(s) for s in wg.fenster(side)] + [WG.tuer_polygon(s).union(WG.leiste_polygon(s)) for s in (MA.S_TUER_V, MA.S_TUER_E)] + [box(x(S_GANG[0]), 0, x(S_GANG[1]), 9)] + ([box(x(S_HINTEN + 0.05), 0, x(S_WC - 0.05), 9)] if wg.name == "B" and side < 0 else []); lo = unary_union(lo)
    g = box(x(S_ENDWAND), H0, x(MA.S_KOPF), Z_WAND).difference(lo); region(mb, S, g, M["innen_wand"], KEIN, GBI, off=-W, innen=True); K = FL.KopfSeite(side, MA.X_K); region(mb, K, box(x(MA.S_KOPF), H0, x(S_TF), Z_WAND), M["innen_wand"], np.arange(x(MA.S_KOPF), x(S_TF), 0.11), GBI, off=-W, innen=True)
    for s in wg.fenster(side): fensterring(mb, M, side, s)
    for a, b in sitzbereiche(wg, side):
        o = lambda h, d: (float(bi(H0 + h)) - d, H0 + h)
        bahn(mb, M["innen_lippe"], [o(.768, 0), o(.764, .014), o(.722, .016), o(.716, .010)], a, b, side); bahn(mb, M["fuge"], [o(.716, .010), o(.703, .001)], a, b, side, von=(0, 1.3))          # Leiste unter den Fenstern
        bahn(mb, M["innen_paneel"], [o(.703, .003), o(.355, .003)], a, b, side); bahn(mb, M["fuge"], [o(.355, .003), o(.345, .0)], a, b, side, von=(0, 1.3)); bahn(mb, M["innen_grau"], [o(.345, .004), o(.235, .080)], a, b, side); bahn(mb, M["lochblech"], [(o(.235, .080)[0], H0 + .235), (1.215, H0 + .060)], a, b, side, uv=0.05); bahn(mb, M["innen_dunkel"], [(1.215, H0 + .060), (1.225, H0)], a, b, side)
        for s in np.arange(math.ceil(a / 1.71) * 1.71, b - 0.2, 1.71): bahn(mb, M["fuge"], [o(.700, .0045), o(.360, .0045)], s, s + 0.005, side)


def sitzbereiche(wg, side):
    """Bereiche mit Heizung, Leiste und Gepäckablage."""
    if wg.name == "A": return [(S_VORN + .05, S_TF), (S_GLAS_A + .02, S_ABTEIL), (S_MEHR + .02, S_GLAS_A - .02), (S_HINTEN + .04, S_MEHR - .02)]
    return [(S_VORN + .05, S_TF), ((S_HINTEN if side > 0 else S_WC) + .04, S_ABTEIL)]


# ======================================================================= Gepäckablage, Decke
ABLAGE = [(1.268, 2.992), (1.222, 3.003), (1.180, 3.036), (1.030, 3.078), (0.930, 3.110), (0.893, 3.130), (0.884, 3.148), (0.895, 3.166), (0.930, 3.174), (1.250, 3.184)]


def _auf_ablage(side, y, off=0.0):
    """Punkt und Normale (nach unten) auf der Unterseite der Ablage beim Wandabstand y."""
    p = np.array(ABLAGE[:5]); i = int(np.clip(np.searchsorted(-p[:, 0], -y) - 1, 0, 3)); a, b = p[i], p[i + 1]; t = (y - a[0]) / (b[0] - a[0]); q = a + t * (b - a); d = (b - a) / np.linalg.norm(b - a); n = np.array([d[1], -d[0]]); n = n if n[1] < 0 else -n; q = q + n * off; return np.array([0, side * q[0], q[1]]), np.array([0, side * n[0], n[1]])


def ablage(mb, M, wg, side, a, b):
    laengs(mb, M["innen_wand"], Polygon(ABLAGE), a, b, side)
    ys = 0.925; tube(mb, M["alu"], np.array([[x(a) + .01, side * ys, 3.240], [x(b) - .01, side * ys, 3.240]]), 0.011, 10)          # Reling
    for s in np.arange(a + 0.25, b - 0.1, 0.855): tube(mb, M["alu"], np.array([[x(s), side * ys, 3.170], [x(s), side * ys, 3.240]]), 0.007, 8)
    for y in (0.99, 1.05, 1.11, 1.17): bahn(mb, M["alu"], [(y - .012, 3.1855), (y + .012, 3.1860)], a + .02, b - .02, side, von=(1.0, 9))          # Rost


def ablage_teile(mb, sm, M, sch, side, s, zeichen=True, haken=(-0.72, 0.72)):
    """Je Fenster: zwei Gruppen aus Lampe, Taster, Taster, Lampe, dazwischen Lautsprechermulde und Zeichen."""
    o, n = _auf_ablage(side, 1.105, 0.0); u = np.array([-side, 0, 0.0]); v = np.cross(n, u); R = np.column_stack([u, v, n]); at = lambda ds, dy=0.0, d=0.0: np.array([x(s) + ds, 0, 0]) + o + v * dy + n * d
    for g in (-0.30, 0.30):
        for k in range(4):
            p = at(g + (k - 1.5) * 0.052); T = mat4(R, p); add_lathe(mb, M["silber"], [(0.0215, 0.0), (0.0205, 0.005), (0.0165, 0.006), (0.0145, 0.002)], 18, T)
            if k in (0, 3): add_lathe(mb, M["leselampe"], [(0.0145, 0.002), (0.008, 0.0045), (0.0, 0.005)], 14, T)
            else: add_lathe(mb, M["silber"], [(0.0145, 0.002), (0.012, 0.0045), (0.0, 0.0035)], 14, T)
    add_box(mb, M["innen_grau"], (0.085, 0.070, 0.004), at(0.0, 0, 0.001), rot=R, r=0.0015)
    for k in range(5): add_box(mb, M["fuge"], (0.070, 0.004, 0.0015), at(0.0, (k - 2) * 0.012, 0.0036), rot=R)
    if zeichen:
        f = -1 if side > 0 else 1
        for nm, d in (("notausstieg", 0.500), ("hammer", 0.125), ("nicht_oeffnen", -0.125)): sch.innen(sm, nm, at(f * d, 0, 0.002), u, v, n)
    for d in haken:          # Garderobenhaken
        z = H0 + 1.640; y = side * (float(bi(z)) - 0.004); quader(mb, M["innen_lippe"], (s + d - .012, s + d + .012), (y, y - side * .010), (z - H0 - .035, z - H0 + .035), r=0.004); tube(mb, M["innen_lippe"], bau.fillet_path([(x(s + d), y - side * .008, z - .012), (x(s + d), y - side * .042, z - .020), (x(s + d), y - side * .050, z + .012)], 0.012), 0.0065, 8)


def decke(mb, M, a, b, sa=S_ENDWAND, sb=S_TF):
    """Decke von sa bis sb; Lichtbänder zwischen a und b."""
    for side in (1, -1):
        bahn(mb, M["innen_decke"], verkleidung()[-1:] + DECKE[:3], sa, sb, side); bahn(mb, M["innen_grau"], DECKE[2:4], sa, sb, side); bahn(mb, M["innen_grau"], DECKE[4:6], sa, sb, side); bahn(mb, M["innen_decke"], DECKE[5:], sa, sb, side); bahn(mb, M["innenlicht"], [(.622, 3.4995), (.458, 3.4995)], a, b, side)
        for s in np.arange(a, b, 1.30): bahn(mb, M["innen_grau"], [(.624, 3.4975), (.456, 3.4975)], s - .012, s + .012, side)
        bahn(mb, M["innen_dunkel"], [(.330, 3.5035), (.300, 3.5035)], sa + .3, sb - .3, side)          # Luftschlitze


# ======================================================================= Boden und Einstieg
def boden(mb, M):
    g = box(x(S_ENDWAND - .09), -1.335, x(S_TF), 1.335).difference(unary_union([box(x(a), s * Y_STUFE[0], x(b), s * 2).envelope for a, b in EINSTIEG for s in (1, -1)])); nop = unary_union([box(x(S_ABTEIL), -2, x(S_VORN), 2), box(x(S_ENDWAND - .1), -2, x(S_HINTEN), 2)])
    for q, m in ((g.intersection(nop), "boden_noppen"), (g.difference(nop), "boden")): P, T = bau.triangulate_2d(q); mb.add(np.column_stack([P, np.full(len(P), H0)]), T.tolist(), M[m], uvs=P.copy(), normals=np.tile([0, 0, 1.0], (len(P), 1)), flip_to=np.tile([0, 0, 1.0], (len(P), 1)))


def treppe(mb, M, side, a, b):
    """Zwei Innenstufen mit gelben Kanten im geschlossenen Trog."""
    y0, y1 = Y_STUFE; ya = 1.325; X = lambda p, q: np.array([[x(a), side * p[0], p[1]], [x(b), side * p[0], p[1]], [x(b), side * q[0], q[1]], [x(a), side * q[0], q[1]]]); N = M["boden_noppen"]
    for p, q, m, n in (((y0, H0), (y0, .945), M["innen_grau"], (0, side, 0)), ((y0, .945), (y1, .945), N, (0, 0, 1)), ((y1, .945), (y1, .600), M["innen_grau"], (0, side, 0)), ((y1, .600), (ya, .600), N, (0, 0, 1))): P = X(p, q); mb.add(P, [(0, 1, 2, 3)], m, uvs=np.stack([P[:, 0], P[:, 1] + P[:, 2]], 1), flip_to=np.tile(np.array(n, float), (4, 1)))
    prof = Polygon([(y0, H0), (y0, .945), (y1, .945), (y1, .600), (ya, .600), (ya, H0)]); P, T = bau.triangulate_2d(prof)
    for s, n in ((a, 1.0), (b, -1.0)): mb.add(np.column_stack([np.full(len(P), x(s)), side * P[:, 0], P[:, 1]]), T.tolist(), M["innen_grau"], flip_to=np.tile([n, 0, 0], (len(P), 1)))
    for y, z in ((y0, H0), (y1, .945), (ya, .600)): add_box(mb, M["gelb"], (b - a - .01, 0.030, 0.006), (x((a + b) / 2), side * (y - .013), z + .002)); add_box(mb, M["gelb"], (b - a - .01, 0.004, 0.030), (x((a + b) / 2), side * (y + .001), z - .014))
    aussen = Polygon([(y0 - .02, H0 - .19), (y0 - .02, .915), (y1 - .02, .915), (y1 - .02, .570), (ya + .005, .570), (ya + .005, H0 - .19)]); extrude_2d(mb, M["trog_dunkel"], aussen, b - a + .04, plane_map((x(a) - .02, 0, 0), (0, side, 0), (0, 0, 1), (1, 0, 0)))
    for s, d in ((a + .05, 1), (b - .05, -1)):          # Griffstangen am Einstieg
        yo = side * (y0 + .02); tube(mb, M["stange"], bau.fillet_path([(x(s), yo, H0), (x(s), yo, H0 + 1.02), (x(s), side * 1.21, H0 + 1.02)], 0.06), 0.016, 12)


# ======================================================================= Wände und Türen
def wand(mb, mat, s, d, form):
    """Querwand der Dicke d ab s nach vorn."""
    extrude_2d(mb, mat, form, d, plane_map((x(s), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))


def sockel(mb, M, s, nx, y0, y1):
    """Fußleiste an einer Querwand; nx = Blickrichtung der Wandfläche."""
    add_box(mb, M["sockel"], (0.010, y1 - y0, 0.060), (x(s) + nx * 0.005, (y0 + y1) / 2, H0 + 0.030))


TUER_H = 1.98


def glastuer(M, sch, ziffer, griff):
    """Schiebetürblatt aus Glas in schmalem Rahmen; Ursprung Mitte unten, griff = Seite (y) der Griffplatte."""
    mb = MeshBuilder(); b, h, t = 0.700, 2.000, 0.032; r = box(-b / 2, .008, b / 2, h); g = box(-b / 2 + .06, .116, b / 2 - .06, h - .07); E = plane_map((-t / 2, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)); extrude_2d(mb, M["innen_paneel"], r.difference(g), t, E); bau.flat_shape(mb, M["glas_innen"], g, E, t / 2, normal=(1.0, 0, 0)); gu = g.buffer(.004, join_style=2).difference(g.buffer(-.004, join_style=2)); extrude_2d(mb, M["gummi"], gu, t + .002, plane_map((-t / 2 - .001, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    y = griff * (b / 2 - .030); add_box(mb, M["alu"], (t + .006, .046, .240), (0, y, 1.250), r=0.003); add_box(mb, M["fuge"], (t + .008, .016, .100), (0, y, 1.300)); add_box(mb, M["taste_orange"], (t + .012, .021, .021), (0, y, 1.210), r=0.002); add_box(mb, M["schraube"], (t + .008, .010, .010), (0, y, 1.155), r=0.002)
    for sx in (1, -1):
        n = (sx, 0, 0); u = (0, sx, 0); yk = lambda k: griff * (b / 2 - .110 - .086 * k); d = sx * 0.004
        for k in range(6):
            for z in (1.580, .770):
                if z > 1 and k in (1, 2): sch.innen(mb, "glas" + ziffer if k == 1 else "glas_nr", (d, yk(k), z), u, (0, 0, 1), n)
                elif sx > 0: P = np.array([[d, yk(k) + a * .034, z + c * .034] for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); mb.add(P, [(0, 1, 2, 3)], M["glas_matt"], flip_to=np.tile([1.0, 0, 0], (4, 1)))
    return mb


def tuerwand(mb, M, sch, s, yc, tuer_vorn, name, nr, ziffer, griff, parent):
    """Querwand mit Glasschiebetür; tuer_vorn: Blatt liegt auf der Seite des Führerstands."""
    q = quer(s); wand(mb, M["innen_wand"], s, .05, q.difference(box(yc - .34, 0, yc + .34, H0 + TUER_H))); r = box(yc - .365, H0, yc + .365, H0 + TUER_H + .025).difference(box(yc - .34, 0, yc + .34, H0 + TUER_H)); wand(mb, M["innen_lippe"], s - .004, .058, r); add_box(mb, M["alu"], (.10, .72, .008), (x(s) + (.05 if tuer_vorn else .0), yc, H0 + .003), r=0.002)
    ya = float(bi(H0 + .03, s))
    e = q.difference(q.buffer(-.045, join_style=2)).intersection(box(-9, H0 + .03, -1.0, 2.985).union(box(1.0, H0 + .03, 9, 2.985)))          # Eckleisten zur Seitenwand
    for p in (s - .028, s + .050): wand(mb, M["innen_lippe"], p, .028, e)
    for nx, p in ((-1, s), (1, s + .05)): sockel(mb, M, p, nx, yc + .365, ya); sockel(mb, M, p, nx, -ya, yc - .365)
    xo = x(s) + (.085 if tuer_vorn else -.035); xl = xo + (.022 if tuer_vorn else -.022); add_box(mb, M["alu"], (.030, 1.50, .050), (xl, yc - griff * .36, H0 + 2.030), r=0.004)
    o = glastuer(M, sch, ziffer, griff).build(f"{name}_Glastuer{nr}", None, parent); o.location = (xo, yc, H0); o["oeffnen_schieben"] = [0.0, -griff * 0.64, 0.0]; return o


def glaswand(mb, gl, M, s, y0=0.36, stange=True):
    """Trennwand neben dem Gang: unten geschlossen, oben Glas in Aluminiumrahmen, Haltestange am Gang."""
    q = quer(s)
    for side in (1, -1):
        h = q.intersection(box(min(side * y0, side * 9), 0, max(side * y0, side * 9), 9)); wand(mb, M["innen_wand"], s - .015, .030, h.intersection(box(-9, 0, 9, H0 + .80))); f = h.intersection(box(-9, H0 + .80, 9, H0 + 1.88)); wand(mb, M["alu"], s - .016, .032, f.difference(f.buffer(-.035, join_style=2))); bau.flat_shape(gl, M["glas_innen"], f.buffer(-.035, join_style=2), plane_map((x(s), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), 0.0, normal=(1.0, 0, 0))
        if stange: tube(mb, M["stange"], np.array([[x(s), side * (y0 - .02), H0], [x(s), side * (y0 - .02), 3.505]]), 0.017, 12)
        else: wand(mb, M["alu"], s - .020, .040, q.intersection(box(min(side * y0, side * (y0 + .03)), 0, max(side * y0, side * (y0 + .03)), 9)))
        for nx in (-1, 1): a, b = sorted((side * y0, side * float(bi(H0 + .03)))); sockel(mb, M, s + nx * .015, nx, a, b)


def fugenrahmen(mb, M, to3d, a0, b0, a1, b1):
    """Klappenfuge: dünner dunkler Rahmen auf einer Wandfläche."""
    g = box(a0, b0, a1, b1); bau.flat_shape(mb, M["fuge"], g.difference(g.buffer(-.004, join_style=2)), to3d, 0.0012)


def schraenke(mb, sm, M, sch):
    """Schränke beiderseits des Gangs; rechts Nische mit Abfallkasten und Feuerlöscher."""
    a, b = S_GANG; q = quer(); n0, n1 = 16.80, 17.385; yi = 0.350; L = q.intersection(box(yi, 0, 9, 9)); R = q.intersection(box(-9, 0, -yi, 9)); wand(mb, M["innen_paneel"], a, b - a, L); wand(mb, M["innen_paneel"], a, n0 - a, R); wand(mb, M["innen_paneel"], n1, b - n1, R); wand(mb, M["innen_paneel"], n0, n1 - n0, R.difference(box(-.62, H0 + .06, 0, H0 + 1.72)))
    for side in (1, -1): add_box(mb, M["alu"], (.022, .022, 2.215), (x(b) - .008, side * (yi + .008), H0 + 1.1075), r=0.008); add_box(mb, M["sockel"], (b - a, .010, .060), (x((a + b) / 2), side * (yi - .005), H0 + .030)); lo, hi = sorted((side * yi, side * float(bi(H0 + .03)))); sockel(mb, M, b, 1, lo, hi)
    for side in (1, -1):
        E = plane_map((0, side * yi, 0), (1, 0, 0), (0, 0, 1), (0, -side, 0))
        for s0, s1, z0, z1 in ([(16.17, 16.78, .10, 1.95), (16.80, 17.40, .10, 1.95)] if side > 0 else [(16.17, 16.78, .10, 1.95)]): fugenrahmen(mb, M, E, x(s0), H0 + z0, x(s1), H0 + z1); cylinder(mb, M["edelstahl"], (x(s1 - .05), side * yi, H0 + 1.05), (x(s1 - .05), side * (yi - .006), H0 + 1.05), .014, 14)
    quader(mb, M["edelstahl"], (16.86, 17.10), (-.362, -.62), (1.02, 1.335), r=0.012); quader(mb, M["innen_dunkel"], (16.885, 17.075), (-.356, -.38), (1.262, 1.315), r=0.004)
    loescher(mb, M, (x(17.225), -.445, H0 + .13)); sch.innen(sm, "loescher", (x(17.225), -.6185, H0 + .92), (-1, 0, 0), (0, 0, 1), (0, 1, 0)); add_box(mb, M["innen_dunkel"], (.10, .10, .05), (x(17.225), -.560, H0 + .42), r=0.004)
    F = x(b) + .002          # Stirnseite zum Einstieg: Notbremse, Sprechstelle, Sicherheitshinweis
    sch.innen(sm, "notbremse", (F, .66, H0 + 1.70), (0, 1, 0), (0, 0, 1), (1, 0, 0)); add_box(mb, M["griff_rot"], (.030, .120, .030), (F + .022, .66, H0 + 1.605), r=0.010); add_box(mb, M["edelstahl"], (.012, .160, .070), (F + .005, .66, H0 + 1.605), r=0.006)
    sch.innen(sm, "sprechstelle", (F, .66, H0 + 1.46), (0, 1, 0), (0, 0, 1), (1, 0, 0)); add_box(mb, M["edelstahl"], (.010, .150, .170), (F + .004, .66, H0 + 1.345), r=0.008); add_lathe(mb, M["taste_orange"], [(.016, 0), (.016, .008), (.0, .009)], 16, mat4(bau.frame_from_axis([1.0, 0, 0]), (F + .009, .66, H0 + 1.29)))
    for i in range(5): add_box(mb, M["fuge"], (.0015, .080, .004), (F + .0095, .66, H0 + 1.345 + i * .012))
    bilderrahmen(mb, sm, M, sch, "netzplan", (F, -.80, H0 + 1.33), 1)


def bilderrahmen(mb, sm, M, sch, name, o, nx):
    w, h = sch.masse_i[name]; o = np.array(o, float); g = box(-w / 2 - .018, -h / 2 - .018, w / 2 + .018, h / 2 + .018); extrude_2d(mb, M["alu"], g.difference(box(-w / 2, -h / 2, w / 2, h / 2)), .012, plane_map(o, (0, nx, 0), (0, 0, 1), (nx, 0, 0))); sch.innen(sm, name, o + [nx * .004, 0, 0], (0, nx, 0), (0, 0, 1), (nx, 0, 0))


def loescher(mb, M, o):
    """Feuerlöscher, 6 kg."""
    T = mat4(None, o); add_lathe(mb, M["loescher_rot"], [(0.0, .02), (.070, .02), (.078, .032), (.078, .400), (.066, .445), (.030, .470), (.018, .480)], 24, T); add_lathe(mb, M["gummi"], [(.074, .0), (.081, .004), (.081, .040), (.079, .042)], 24, T); add_lathe(mb, M["weiss"], [(.0785, .150), (.0785, .330)], 14, T, a0=math.radians(35), a1=math.radians(145)); X, Y, Z = o
    add_box(mb, M["innen_dunkel"], (.030, .044, .046), (X, Y, Z + .500), r=0.006); add_box(mb, M["loescher_rot"], (.018, .140, .014), (X, Y + .035, Z + .535), rot=bau.rot_x(math.radians(14)), r=0.004); add_box(mb, M["innen_dunkel"], (.018, .110, .012), (X, Y + .035, Z + .505), r=0.004); tube(mb, M["gummi"], bau.fillet_path([(X + .015, Y, Z + .495), (X + .105, Y, Z + .470), (X + .100, Y + .010, Z + .180)], .05), .010, 8)


def anzeigen(mb, dm, M, sch, s, nx, y_tft, led_y=None):
    """Fahrgastbildschirm und LED-Anzeige an einer Querwand; nx = Blickrichtung (+1 nach vorn)."""
    u, v, n = (0, nx, 0), (0, 0, 1), (nx, 0, 0); X = x(s)
    if y_tft is not None: add_box(mb, M["silber"], (.050, .450, .265), (X + nx * .025, y_tft, H0 + 1.405), r=0.012); add_box(mb, M["schwarz_glanz"], (.004, .424, .242), (X + nx * .051, y_tft, H0 + 1.405), r=0.0015); sch.bildschirm(dm, (X + nx * .0540, y_tft, H0 + 1.407), u, v, n, .409, .230)
    if led_y is not None: add_box(mb, M["schwarz_glanz"], (.050, .640, .180), (X + nx * .025, led_y, H0 + 2.105), r=0.008); sch.laufschrift(dm, (X + nx * .0510, led_y, H0 + 2.105), u, v, n, .608, .1444)


def fuehrerstandswand(mb, M, name, parent):
    """Rückwand des Führerstands mit Drehtür (Drückergarnitur, Scheibe oben)."""
    q = quer(S_TF); y0, y1 = -.42, .24; wand(mb, M["innen_wand"], S_TF, .045, q.difference(box(y0, 0, y1, H0 + 1.98))); r = box(y0 - .03, H0, y1 + .03, H0 + 2.01).difference(box(y0, 0, y1, H0 + 1.98)); wand(mb, M["alu"], S_TF - .006, .057, r); ya = float(bi(H0 + .03, S_TF)); sockel(mb, M, S_TF, -1, -ya, y0 - .03); sockel(mb, M, S_TF, -1, y1 + .03, ya)
    t = MeshBuilder(); b = y1 - y0 - .012; f = rrect(.13, 1.02, b - .13, 1.80, .05); E = plane_map((-.018, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)); extrude_2d(t, M["innen_paneel"], box(0, .010, b, 1.972).difference(f), .036, E); bau.flat_shape(t, M["glas_fst"], f, E, .018, normal=(-1.0, 0, 0)); extrude_2d(t, M["gummi"], f.buffer(.014).difference(f), .042, plane_map((-.021, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    for sx in (-1, 1): add_box(t, M["edelstahl"], (.004, .042, .200), (sx * .020, b - .062, .985), r=0.0015); tube(t, M["edelstahl"], bau.fillet_path([(sx * .018, b - .062, 1.045), (sx * .062, b - .062, 1.045), (sx * .062, b - .185, 1.045)], .016), .009, 10); cylinder(t, M["innen_dunkel"], (sx * .018, b - .062, .955), (sx * .024, b - .062, .955), .009, 12)
    o = t.build(name + "_FstTuer", None, parent); o.location = (x(S_TF) + .0225, y0 + .006, H0); o["dreh_winkel"] = -82.0; return o


def wagenende(mb, M):
    """Innenseite der Stirnwand mit Durchgang zum anderen Wagen."""
    q = quer(); d = rrect(-.52, H0 - .1, .52, H0 + 1.99, .06); wand(mb, M["innen_wand"], S_ENDWAND - .03, .03, q.difference(d)); r = d.buffer(.03).difference(d).intersection(box(-9, H0, 9, 9)); wand(mb, M["alu"], S_ENDWAND - .100, .106, r); ya = float(bi(H0 + .03))
    for side in (1, -1): lo, hi = sorted((side * .55, side * ya)); sockel(mb, M, S_ENDWAND, 1, lo, hi); tube(mb, M["stange"], bau.fillet_path([(x(S_ENDWAND), side * .60, H0 + .90), (x(S_ENDWAND) + .06, side * .60, H0 + .90), (x(S_ENDWAND) + .06, side * .60, H0 + 1.45), (x(S_ENDWAND), side * .60, H0 + 1.45)], .03), .013, 10)


def wc(mb, sm, M, sch):
    """WC-Kabine im Wagen B rechts, Tür zum Gang."""
    a, b = S_HINTEN, S_WC; q = quer(); yw = -.32; g = q.intersection(box(-9, 0, yw, 9)); wand(mb, M["innen_wand"], a, b - a, g); E = plane_map((0, yw, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)); t0, t1 = a + .62, a + 1.30
    fugenrahmen(mb, M, E, x(t0), H0 + .012, x(t1), H0 + 1.98); add_box(mb, M["alu"], (.70, .012, .030), (x((t0 + t1) / 2), yw + .004, H0 + 1.995), r=0.003); add_box(mb, M["edelstahl"], (.030, .018, .190), (x(t1 - .07), yw + .008, H0 + 1.05), r=0.006); tube(mb, M["edelstahl"], bau.fillet_path([(x(t1 - .07), yw, H0 + 1.09), (x(t1 - .07), yw + .055, H0 + 1.09), (x(t1 - .19), yw + .055, H0 + 1.09)], .014), .009, 10); add_box(mb, M["taster_gruen"], (.030, .004, .012), (x(t1 - .07), yw + .018, H0 + 1.00), r=0.001)
    sch.innen(sm, "wc", (x((t0 + t1) / 2), yw + .002, H0 + 1.62), (-1, 0, 0), (0, 0, 1), (0, 1, 0)); sch.innen(sm, "wc", (x(b) + .002, -.50, H0 + 1.78), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    add_box(mb, M["sockel"], (b - a, .010, .060), (x((a + b) / 2), yw + .005, H0 + .030)); ya = float(bi(H0 + .03)); sockel(mb, M, b, 1, -ya, yw); sockel(mb, M, a, -1, -ya, yw)


# ======================================================================= Einrichtung
def gruppen(wg, side):
    """Sitzgruppen (Mitte s, Länge) mit zwei Doppelsitzen und Tisch."""
    v = [((S_VORN + .055 + (S_TF - S_VORN - .06) * f), (S_TF - S_VORN - .06) / 2 - .01) for f in (.25, .75)]
    if wg.name == "A": return v + [((S_GLAS_A + S_ABTEIL) / 2 + .008, 1.915)] + [(s, 1.70) for s in (13.10, 11.39, 9.68, 7.97, 6.26)]
    return v + [(s, 1.70) for s in (14.97, 13.26, 11.55, 9.84, 8.13, 6.42, 4.71)] + ([(3.00, 1.70)] if side > 0 else [])


def einrichtung(sz, au, sm, M, sch, wg):
    ds, ti = SI.doppelsitz(M), SI.tisch(M); n = 0
    for side in (1, -1):
        for i, (s, l) in enumerate(gruppen(wg, side)):
            for r in (1, -1): T = np.diag([r, side, 1.0, 1.0]); T[:3, 3] = (x(s) - r * l / 2, 0, H0); sz.extend(ds, T); n += 2
            T = np.diag([1.0, side, 1.0, 1.0]); T[:3, 3] = (x(s), 0, H0); sz.extend(ti, T)
        for i, s in enumerate(wg.fenster(side)):
            if wg.name == "B" and side < 0 and s < S_WC: continue
            e = {i: g for i, g in ((0, (-.80, .77, .885)), (1, (-.78, -.66, .80)), (2, (.77, .885) if wg.name == "A" else (.70, .80)))}.get(i, (-.72, .72)); ablage_teile(au, sm, M, sch, side, s, i % 3 != 1, e)
        for a, b in sitzbereiche(wg, side): ablage(au, M, wg, side, a, b)
        if wg.name == "A":          # Mehrzweckraum: drei Klappsitze je Seite, Haltestange und Zeichen am Stellplatz
            ks = SI.klappsitz(M)
            for s in (5.03, 4.52, 4.01): T = np.eye(4); T[:3, :3] = np.column_stack([[0, -side, 0], [1, 0, 0], [0, 0, 1]]); T[:3, 3] = (x(s), side * (float(bi(H0 + .75)) - .016), H0); sz.extend(ks, T); n += 1
            y = side * (float(bi(H0 + .9)) - .06); tube(au, M["stange"], bau.fillet_path([(x(2.40), y + side * .06, H0 + .90), (x(2.40), y, H0 + .90), (x(3.62), y, H0 + .90), (x(3.62), y + side * .06, H0 + .90)], .03), .015, 10)
            u = (-side, 0, 0); yw = lambda h: side * (float(bi(H0 + h)) - .0035)
            for nm, s in (("rolli", 2.27), ("rad", 3.72)): sch.innen(sm, nm, (x(s), yw(1.35), H0 + 1.35), u, (0, 0, 1), (0, -side, 0), .82)
            o, nn = _auf_ablage(side, .985, .002); uu = np.array([-side, 0, 0.0]); sch.innen(sm, "mehrzweck", o + [x(4.52), 0, 0], uu, np.cross(nn, uu), nn)
    return n


def baue_innen(wg, M, name, ka, sch):
    """Fahrgastraum eines Wagens. Rückgabe: dict fst (Drehtür zum Führerstand), glas (Glasschiebetüren)."""
    A = wg.name == "A"; k = "1" if A else "2"; hu, sz, au, gl, sm, dm, li = (MeshBuilder() for _ in range(7))
    for side in (1, -1): seite(hu, M, wg, side); [treppe(hu, M, side, a, b) for a, b in EINSTIEG]
    boden(hu, M); decke(li, M, S_ENDWAND + .12, S_TF - .12); schraenke(hu, sm, M, sch); wagenende(hu, M)
    tueren = [tuerwand(hu, M, sch, S_VORN, -.02, False, name, 1, k, -1, ka), tuerwand(hu, M, sch, S_ABTEIL, .04, True, name, 2, "2", 1, ka)]
    if A: glaswand(hu, gl, M, S_GLAS_A, stange=False); glaswand(hu, gl, M, S_MEHR); glaswand(hu, gl, M, S_HINTEN + .02)
    else:
        wc(hu, sm, M, sch); q = quer().intersection(box(.36, 0, 9, 9)); wand(hu, M["innen_wand"], S_HINTEN, .03, q); sockel(hu, M, S_HINTEN, -1, .36, float(bi(H0 + .03)))
    # Anzeigen: über den Glastüren LED, daneben Bildschirme; hinten an Trennwand oder WC
    anzeigen(au, dm, M, sch, S_ABTEIL, -1, -.600, .04); anzeigen(au, dm, M, sch, S_VORN + .05, 1, .600, -.02); anzeigen(au, dm, M, sch, S_WC if not A else S_MEHR + .016, 1, -.62 if not A else None); bilderrahmen(au, sm, M, sch, "plakat", (x(S_VORN) - .001, -.690, H0 + 1.315), -1)
    for nm, y in (("pfeil", -.375), ("loescher", -.470)): sch.innen(sm, nm, (x(S_ABTEIL) - .002, y, H0 + 1.595), (0, -1, 0), (0, 0, 1), (-1, 0, 0))
    n = einrichtung(sz, au, sm, M, sch, wg); ft = fuehrerstandswand(hu, M, name, ka)
    for nm, m in (("Innen", hu), ("Decke", li), ("Sitze", sz), ("Ausstattung", au), ("Innenglas", gl), ("Innenschilder", sm), ("Anzeigen_innen", dm)):
        if len(m): m.build(f"{name}_{nm}", None, ka)
    print(f"  Wagen {wg.name}: {n} Plätze innen, Flächen Hülle {len(hu)}, Sitze {len(sz)}, Ausstattung {len(au)}", flush=True); return dict(fst=[ft], glas=tueren)
