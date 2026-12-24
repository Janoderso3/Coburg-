"""Fahrgastraum des VT 650 der agilis, Zustand heute (nach dem Umbau mit WLAN und neuen Bildschirmen, ohne Fahrkartenautomat).

Mitte: Niederflur mit Sitzreihen 2+2 und 2+3, Mehrzweckbereich mit Klappsitzen an der Seite y < 0 gegenüber dem WC, Sitzgruppe vor dem WC.
Enden: Türraum mit Windfängen, zwei Stufen zum Hochflur, Sitzreihen 2+3, Trennwand zum Führerstand. Der Wagen ist drehsymmetrisch, deshalb
werden Türraum und Hochflur einmal für das Ende bei +x gebaut und um die Hochachse gedreht ein zweites Mal eingesetzt.

Sitzreihen des Mittelteils und des Endes bei -x sind aus dem OWS-Foto zurückgerechnet, der Mehrzweckbereich, das WC und die Klappsitze
im Türraum stammen aus dem Grundriss im Stadler-Datenblatt. x einer Reihe = Rückseite der Lehne, d = Blickrichtung (Vorzeichen von x)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen650 as FL
import bau
import masse650 as MA
import wagen650 as WA
import raum650 as RA
import raumhc as R
import sitze650 as SI
from naht import naehte
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, set_frame, plane_map, extrude_2d, fillet_path
from raum650 import X_, Y_, Z_, Y_W, MITTE, ENDE, TUER, X_FW, sp, ebene_x, ebene_y, ebene_z, quader, platte_x, platte_y, senkrecht
from sitze612 import gitter

NF, HF = MA.Z_NF, MA.Z_HF
V2, V3 = SI.V2, SI.V3
X_T, X_H = 4.775, 6.540               # Übergang Mitte / Türraum, Beginn des Hochflurs
X_G, X_P = 6.365, 6.527               # Glaswand vor den Dreierreihen, Trennwand hinter den Zweierreihen
GANG = (-.035, .470)                  # Gang am Ende bei +x (y): links Dreier-, rechts Zweierreihen
WC_X = (2.065, 4.845)                 # WC-Kabine
LEUCHTEN = [(-4.63, -3.27), (-2.87, -1.56), (-1.41, -.08), (.08, 1.41), (1.56, 2.87), (3.27, 4.63)]
STOESSE = (-3.07, -1.485, 0, 1.485, 3.07)
FALTEN = {-1: [-3.73, -2.59, -1.45, -.31, .83, 1.97, 3.11, 4.25], 1: [-4.64, -3.50, -2.36, -1.22, -.08, 1.06]}          # senkrechte Kanten der Falten im Gewölbe
HAKEN = [-4.20, -3.37, -2.54, -1.71, -.88, -.05, .78, 1.61]
FERN = [(.395, 1, V2), (-.375, 1, V2), (-1.165, 1, V3), (-2.065, 1, V3), (-2.965, 1, V3), (-3.865, 1, V3), (-4.715, 1, V3), (2.043, -1, V3)]          # y > 0
NAH = [(-.855, -1, V2), (-1.715, -1, V2), (-2.575, -1, V2), (-3.435, -1, V2)]          # y < 0
KLAPP_X = [.765 + .448 * i for i in range(9)]          # Klappsitze an der Wand im Mehrzweckbereich
ENDE_3 = [(7.320, -1, V3), (8.180, -1, V3), (9.040, -1, V3), (9.900, -1, V2)]          # Ende +x, y < 0: Blick zur Wagenmitte, letzte Reihe neben der Tür
ENDE_2 = [(6.560, 1, V2), (7.380, 1, V2), (8.200, 1, V2), (9.020, 1, V2)]          # Ende +x, y > 0: Blick zum Führerstand
_GR = {}


class Netze:
    TEILE = dict(hu="Innen", li="Innenlicht", sz="Sitze", au="Ausstattung", gl="Innenglas", sm="Innenschilder", dm="Anzeigen_innen", zv="Innen_Laufschrift")

    def __init__(self, M):
        self.M = M
        for k in self.TEILE: setattr(self, k, MeshBuilder())

    def zahl(self): return {t: sum(len(f) - 2 for f in getattr(self, k).faces) for k, t in self.TEILE.items()}

    def baue(self, name, parent, sch):
        """Objekte unter dem Knoten parent."""
        naehte([getattr(self, k) for k in ("hu", "li", "au", "gl")]); out = []
        for k, t in self.TEILE.items():
            m = getattr(self, k)
            if len(m):
                o = m.build(f"{name}_{t}", None, parent); out.append(o)
                if k == "zv": o["zugziel_zeilen"] = sch.zeilen
        return out


# ======================================================================= Sitze
def reihe(N, x, d, side, vs, z0, buegel=False, nr=0, griffe=True):
    """Sitzreihe an der Wagenseite side. Rückgabe: Zahl der Plätze."""
    k = (len(vs), buegel, griffe, nr % 3); g = _GR.get(k)
    if g is None: g = _GR[k] = SI.gruppe(N.M, vs, Y_W - .002, buegel, 7 * len(vs) + nr % 3, griffe)
    T = np.diag([float(d), float(side), 1.0, 1.0]); T[:3, 3] = (x, 0, z0); N.sz.extend(g, T); return len(vs)


def klappsitz(N, x, y, n, z0=NF, nr=0):
    """Klappsitz an einer senkrechten Fläche; (x, y) = Punkt auf der Fläche, n = Richtung in den Raum."""
    k = ("klapp", nr % 4); g = _GR.get(k)
    if g is None: g = _GR[k] = SI.klappsitz(N.M, versatz=nr % 4)
    n = np.array([*n, 0.0]); T = np.eye(4); T[:3, :3] = np.column_stack([n, np.cross(Z_, n), Z_]); T[:3, 3] = (x, y, z0); N.sz.extend(g, T); return 1


# ======================================================================= Hilfen
def kante(p, z):
    """x-Bereich eines Glasfeldes in der Höhe z."""
    b = p.intersection(box(-99, z, 99, z + .002)).bounds; return b[0], b[2]


def pfosten(F, z):
    """Mitten der weißen Fensterpfosten in der Höhe z."""
    F = sorted(F, key=lambda p: p.centroid.x); return [(kante(a, z)[1] + kante(b, z)[0]) / 2 for a, b in zip(F[:-1], F[1:])]


def beschnitten(F, x0, x1): return [q for p in F for q in bau.as_polys(p.intersection(box(x0, -9, x1, 9))) if q.area > .02]


def fensterzeile(N, side, F, x0, x1, z0, D, anzeige=None):
    """Seitenwand mit Fenstern und Klappflügeln; anzeige = (x, z) der Seitenanzeige hinter dem Glas."""
    M = N.M; f = beschnitten(F, x0, x1); RA.seitenwand(N.hu, M, side, x0, x1, z0, float(D.rand[0][1]) + .004, f); kipp = [(q.centroid.x, a, b) for q, a, b in WA.kipp_felder(side)]
    for p in f:
        voll = min(F, key=lambda q: abs(q.centroid.x - p.centroid.x)); k = next(((a, b) for x, a, b in kipp if abs(x - voll.centroid.x) < .02), None)
        if anzeige and p.bounds[0] < anzeige[0] < p.bounds[2]: RA.anzeigekasten(N.au, M, side, anzeige[0], float(D.rand[0][1]) - .008)
        elif k: RA.klappfenster(N.au, M, side, p, *k)
    return f


def schild(N, sch, name, x, y, z, n, k=1.0):
    """Aushang oder Zeichen auf einer senkrechten Fläche; n = Blickrichtung zum Betrachter."""
    n = np.array([*n, 0.0]); sch.innen(N.sm, name, np.array([x, y, z]) + n * .0015, np.cross(Z_, n), Z_, n, k)


# ======================================================================= Mittelteil
def mitte(N, sch):
    M, hu, au = N.M, N.hu, N.au; n = k = 0; F = WA.fenster_mitte(); xw = WC_X[0]
    # Boden, Wände, Fenster
    R.boden(hu, M, box(-X_T, -Y_W, X_T, Y_W).difference(box(xw + .02, -.05, 9, 9)), NF); xa = MA.ANZEIGE_SEITE[1]
    fn = {s: fensterzeile(N, s, F, -X_T, xw if s > 0 else X_T, NF, MITTE, (-s * xa[0], xa[1])) for s in (1, -1)}
    for s in (1, -1):
        x1 = xw if s > 0 else 4.600; RA.heizkanal(hu, M, s, -X_T, x1, NF); [senkrecht(hu, M["innen_fuge"], [(x - .0015, s * (Y_W - .0008)), (x + .0015, s * (Y_W - .0008))], NF + .24, 1.40, (x, 0)) for x in pfosten(fn[s], 1.46)]          # Stöße der Verkleidung unter den Pfosten
        RA.decke(hu, N.li, M, MITTE, -X_T, xw if s > 0 else X_T, s, [q for q in LEUCHTEN if s < 0 or q[1] < xw], FALTEN[s], HAKEN)
    RA.klappen(hu, M, MITTE, -X_T, X_T, STOESSE)
    for s, x in ((-1, pfosten(fn[-1], 2.05)[3]), (-1, pfosten(fn[-1], 2.05)[1])): schild(N, sch, "wlan", x, s * Y_W, 2.05, (0, -s))
    for s in (1, -1): xs = pfosten(fn[s], 1.94); x = xs[0] if s > 0 else xs[-1]; quader(au, M["hammer_rot"], (x - .024, x + .024), (s * (Y_W + .002), s * (Y_W - .034)), (1.860, 2.020), r=.008); quader(au, M["innen_schwarz"], (x - .032, x + .032), (s * (Y_W + .002), s * (Y_W - .026)), (2.000, 2.036), r=.005); schild(N, sch, "hammer", pfosten(fn[s], 1.78)[0 if s > 0 else -1], s * Y_W, 1.790, (0, -s), .62)
    # Sitzreihen, Tisch zwischen den gegenüberliegenden Reihen vor dem WC
    for i, (x, d, vs) in enumerate(FERN): n += reihe(N, x, d, 1, vs, NF, nr=i)
    for i, (x, d, vs) in enumerate(NAH): n += reihe(N, x, d, -1, vs, NF, nr=i + 1)
    wandtisch(N, 1, (FERN[0][0] + FERN[-1][0]) / 2, NF)
    # Mehrzweckbereich: neun Klappsitze längs, zwei Rücken an Rücken mit der ersten Reihe, Radgurte, Zeichen
    for i, x in enumerate(KLAPP_X): k += klappsitz(N, x, -Y_W, (0, 1), nr=i)
    a, b = KLAPP_X[0] - .235, KLAPP_X[-1] + .235; quader(au, M["sitz_rahmen"], (a, b), (-Y_W - .004, -Y_W + .006), (NF + .400, NF + .960)); xr = -.838
    for y in (-.685, -1.120): k += klappsitz(N, xr, y, (1, 0), nr=2 + int(y < -1))
    quader(au, M["sitz_rahmen"], (xr - .016, xr), (-.462, -1.343), (NF + .420, NF + .935), r=.004); [quader(au, M["sitz_fuss"], (xr - .032, xr - .006), (y - .022, y + .022), (NF, NF + .900)) for y in (-.520, -1.285)]
    for x in (1.660, 3.005):          # Haltegurte für Fahrräder und Kinderwagen
        quader(au, M["edelstahl"], (x - .030, x + .030), (-Y_W, -Y_W + .010), (NF + .985, NF + 1.045), r=.003); tube(au, M["gurt"], fillet_path([(x, -Y_W + .014, NF + 1.010), (x - .010, -Y_W + .034, NF + .900), (x + .012, -Y_W + .030, NF + .740), (x + .030, -Y_W + .016, NF + .985)], .03, 3), .008, 5)
    for x, q in ((.980, "rolli"), (1.115, "pram"), (1.250, "rad")): schild(N, sch, q, x, -Y_W, 1.315, (0, 1), .95)
    # Schrank am Türraum +x (Seite y < 0) mit Abfallbehälter, Trennwände am Türraum -x
    quader(hu, M["innen_wand"], (4.605, X_T + .004), (-1.105, -Y_W - .03), (NF + .080, 2.505), r=0); quader(hu, M["sockel"], (4.604, X_T + .004), (-1.104, -Y_W - .03), (NF, NF + .080)); eimer(N, 4.690, -1.105, (0, 1), 1.080)
    schild(N, sch, "regeln", 4.605, -1.232, 2.120, (-1, 0), .92); schild(N, sch, "fahrplan", 4.605, -1.232, 1.780, (-1, 0), .92)
    x = -X_T - .026; RA.windfang(au, N.gl, M, TUER, 1, .050, x, zb=1.360, rahmen=False); RA.windfang(au, N.gl, M, TUER, -1, .470, x, zb=1.360, rahmen=False)
    for i, y in enumerate((.300, .748)): k += klappsitz(N, x - .013, y, (-1, 0), nr=i)
    k += klappsitz(N, x - .013, -.790, (-1, 0), nr=3); return n, k


def wandtisch(N, side, x, z0):
    """Kleiner Wandtisch mit Abfallbehälter zwischen gegenüberliegenden Sitzen (Trapez wie im Grundriss)."""
    M, z = N.M, z0 + .690; g = bau.smooth_poly([(x - .255, Y_W + .002), (x + .255, Y_W + .002), (x + .100, Y_W - .190), (x - .100, Y_W - .190)], .022, 3); R.saeulenkoerper(N.au, M["sitz_rahmen"], R.gespiegelt(g, side), z, z + .026); quader(N.au, M["abfall"], (x - .115, x + .115), (side * (Y_W + .002), side * (Y_W - .120)), (z - .330, z - .004), r=.012); quader(N.au, M["innen_schwarz"], (x - .085, x + .085), (side * (Y_W - .116), side * (Y_W - .1212)), (z - .080, z - .030), r=.0)


def eimer(N, x, y, n, zo, b=.250, h=.420, t=.135):
    """Abfallbehälter mit schräger Klappe an einer senkrechten Fläche; zo = Oberkante über Schiene."""
    M = N.M; n = np.array([*n, 0.0]); u = np.cross(Z_, n); g = Polygon([(0, zo - h), (t - .010, zo - h), (t, zo - .085), (.028, zo), (0, zo)]); o = np.array([x, y, 0.0]) - u * b / 2; extrude_2d(N.au, M["abfall"], g, b, plane_map(o, n, Z_, u)); add_box(N.au, M["innen_schwarz"], (b - .012, .0035, .0016), np.array([x, y, zo - .096]) + n * t, rot=np.column_stack([u, Z_, n])); e = np.array([-(t - .028), .085]); e /= np.linalg.norm(e); add_box(N.au, M["innen_schwarz"], (b * .5, .030, .0015), np.array([x, y, zo - .045]) + n * ((t + .028) / 2 + .001), rot=np.column_stack([u, n * e[0] + Z_ * e[1], n * e[1] - Z_ * e[0]]))


# ======================================================================= Ende bei +x: Türraum, Stufen, Hochflur, Trennwand
def ende(N, sch):
    M, hu, au = N.M, N.hu, N.au; n = k = 0; y0, y1 = GANG; xt = MA.TUER_C; xs = MA.X_NF; F = WA.fenster_ende(1); ANZ = MA.ANZEIGE_SEITE[0]; Y_B = 1.256
    # Türraum: Boden mit Fußabstreifern, Decke, Türschränke
    a, b = xt - .640, xt + .640; mt = [box(*sorted((a, b))[:1], min(s * .800, s * 1.200), max(a, b), max(s * .800, s * 1.200)) for s in (1, -1)]
    R.boden(hu, M, box(X_T, -Y_B, xs, Y_B).union(box(xs - .01, y1, X_P, Y_B)).union(box(xs - .01, -Y_B, X_G, y0)).difference(mt[0].union(mt[1])), NF)
    for s in (1, -1): ebene_z(hu, M["abstreifer"], box(a + .012, min(s * .812, s * 1.188), b - .012, max(s * .812, s * 1.188)), NF - .001, 1, .100); ebene_z(hu, M["innen_kante"], box(a, min(s * .800, s * 1.200), b, max(s * .800, s * 1.200)).difference(box(a + .012, min(s * .812, s * 1.188), b - .012, max(s * .812, s * 1.188))), NF + .001, 1)
    for s in (1, -1): RA.tuerkopf(hu, N.li, M, s, X_T, X_H, xt)
    RA.klappen(hu, M, TUER, X_T, X_H, (xt,)); RA.absatz(hu, M["innen_decke"], TUER, MITTE, X_T, 1); RA.absatz(hu, M["innen_decke"], TUER, ENDE, X_H, -1); RA.absatz(hu, M["innen_decke"], ENDE, TUER, X_H, 1)
    for s, xa, xb, d, art in ((1, X_T + .003, 5.010, 1, "nottuer"), (1, 6.305, X_H, -1, "loescher"), (-1, X_T + .003, 5.010, 1, "brems"), (-1, 6.305, X_H, -1, "")): RA.tuerschrank(hu, N.sm, M, sch, s, xa, xb, NF, 2.752, d, art)
    # Stufen und Podeste, Windfänge, Laufschrift, Bildschirme, Klappsitze
    RA.stufen(hu, M, y0, y1, y0, y1); R.boden(hu, M, box(X_G, -Y_W, X_H, y0), HF); g = box(X_H, -Y_W, X_FW, y0).union(box(X_H, y1, X_FW, Y_W)).union(box(MA.STUFEN[2][0], y0 - .001, MA.X_HF, y1 + .001)).union(box(MA.X_HF - .001, y0 - .001, X_FW, -.370)).union(box(MA.X_HF - .001, .370, X_FW, y1 + .001)); R.boden(hu, M, g, HF)
    ebene_x(hu, M["sockel"], box(y1, NF, Y_W, HF), X_H - .002, -1); platte_x(au, M["alu"], box(y1, HF - .020, Y_W, HF + .012), X_H - .002, -.006)
    RA.windfang(au, N.gl, M, TUER, -1, -y0 + .015, X_G); RA.windfang(au, N.gl, M, TUER, 1, y1, X_P, rahmen=False); RA.laufschrift(au, N.zv, M, sch, xs, -1)
    k += klappsitz(N, X_G - .013, -.700, (-1, 0), nr=1) + klappsitz(N, X_P - .013, .780, (-1, 0), nr=2); RA.monitor(au, N.dm, M, sch, (X_P - .013, .872, 1.930), (-1, 0, 0)); RA.monitor(au, N.dm, M, sch, (X_P + .013, .872, 1.930 + .250), (1, 0, 0), .300); yk = lambda z: y1 + (z - 1.660) * .400 + .030; platte_x(au, M["innen_wand"], Polygon([(yk(1.672), 1.672), (yk(2.330), 2.330), (1.105, 2.330), (1.105, 1.672)]), X_P - .012, .024); eimer(N, 5.010, 1.232, (1, 0), 1.330); schild(N, sch, "rolli", 5.010, -1.232, 1.900, (1, 0), .9)
    # Hochflur: Wände, Decke, Sitze
    for s in (1, -1):
        f = fensterzeile(N, s, F, X_H, X_FW + .004, HF, ENDE, ANZ if s > 0 else None); RA.heizkanal(hu, M, s, X_H, X_FW, HF); RA.decke(hu, N.li, M, ENDE, X_H, X_FW + .004, s, [(6.720, 8.050), (8.200, 9.530)], (6.75, 7.89, 9.03) if s > 0 else (7.20, 8.34, 9.48), (6.95, 7.78, 8.61, 9.44))
        [senkrecht(hu, M["innen_fuge"], [(x - .0015, s * (Y_W - .0008)), (x + .0015, s * (Y_W - .0008))], HF + .24, 1.56, (x, 0)) for x in pfosten(f, 1.62)]
    RA.klappen(hu, M, ENDE, X_H, X_FW + .004, (8.125,))
    for i, (x, d, vs) in enumerate(ENDE_3): n += reihe(N, x, d, -1, vs, HF, True, i)
    for i, (x, d, vs) in enumerate(ENDE_2): n += reihe(N, x, d, 1, vs, HF, True, i + 1)
    # Podest vor der Tür zum Führerstand
    z = MA.Z_POD; x = MA.X_HF; h = .370; R.boden(hu, M, box(x, -h, X_FW + .02, h), z); ebene_x(hu, M["sockel"], box(-h, HF, h, z), x, -1); ebene_x(hu, M["stufe"], box(-h, z - .030, h, z), x - .0012, -1); ebene_z(hu, M["stufe"], box(x, -h, x + .040, h), z + .0012, 1)
    for s in (1, -1): ebene_y(hu, M["sockel"], box(x, HF, X_FW, z), s * h, s)
    trennwand(N, sch); return n, k


TUER_F = lambda m=0.0: bau.smooth_poly([(-.335 - m, MA.Z_POD - m), (.335 + m, MA.Z_POD - m), (.335 + m, 3.020 + m * .3), (.215 + m * .6, 3.126 + m), (-.215 - m * .6, 3.126 + m), (-.335 - m, 3.020 + m * .3)], .090, 5).union(box(-.335 - m, MA.Z_POD - m, .335 + m, MA.Z_POD + .3))          # Türöffnung zum Führerstand (y, z)


def trennwand(N, sch):
    """Rückwand des Führerstands: cremefarbenes Türportal, daneben helle Felder mit gelbgrünem Rahmen und gerahmten Aushängen (Foto OWS)."""
    M, hu, x = N.M, N.hu, X_FW; t = TUER_F(); ebene_x(hu, M["innen_wand"], ENDE.umriss(HF).difference(t), x, -1); por = TUER_F(.062).difference(t).intersection(box(-9, MA.Z_POD, 9, 9)); platte_x(hu, M["innen_decke"], por, x, -.030); extrude_2d(hu, M["innen_decke"], t.buffer(.0015).difference(t).intersection(box(-9, MA.Z_POD, 9, 9)), .055, plane_map((x - .030, 0, 0), Y_, Z_, X_))
    for s, q in ((1, "netzplan"), (-1, "plakat_a")):
        f = bau.smooth_poly([(.470, 1.800), (1.290, 1.800), (1.290, 2.610), (.900, 2.660), (.690, 2.820), (.470, 2.820)], .040, 4); f = f if s > 0 else sp(f, -1); platte_x(hu, M["glas_streifen"], f.difference(f.buffer(-.045)), x, -.006); ebene_x(hu, M["wc_wand"], f.buffer(-.045), x - .0015, -1); RA.bilderrahmen(N.au, N.sm, M, sch, q, (x - .002, s * .920, 2.215), (0, -1, 0), (-1, 0, 0), .84 if q == "netzplan" else 1.0)
    schild(N, sch, "nichtraucher", x, .560, 1.700, (-1, 0), .9); schild(N, sch, "video", x, .660, 1.700, (-1, 0), .9)


def fst_tuer(M):
    """Drehtür zum Führerstand mit großem Fenster und dunklem Rollo; Drehachse am Rand y = -0,325. Rückgabe: (Netz, Achse)."""
    mb = MeshBuilder(); x = X_FW + .012; t = TUER_F(-.004); g = t.difference(box(-9, 0, 9, MA.Z_POD + .012)); fe = bau.smooth_poly([(-.235, 1.980), (.235, 1.980), (.235, 2.940), (.160, 3.020), (-.160, 3.020), (-.235, 2.940)], .055, 4); extrude_2d(mb, M["innen_wand"], g.difference(fe), .034, plane_map((x - .017, 0, 0), Y_, Z_, X_))
    for e in (1, -1): ebene_x(mb, M["innen_schwarz"], fe.buffer(.020).difference(fe), x + e * .0176, e); ebene_x(mb, M["glas_innen"], fe, x + e * .005, e); add_box(mb, M["edelstahl"], (.007, .046, .190), (x + e * .0205, .272, 2.080), r=.003, seg=1); tube(mb, M["edelstahl"], fillet_path([(x + e * .022, .272, 2.110), (x + e * .062, .272, 2.110), (x + e * .062, .150, 2.110)], .012, 2), .0085, 8)
    ro = fe.intersection(box(-9, 2.700, 9, 9)).buffer(-.004); [ebene_x(mb, M["pult_dunkel"], ro, x + .010 + e * .001, e) for e in (1, -1)]; c = np.array([x, -.325, MA.Z_POD]); mb.localize(c); return mb, c


# ======================================================================= Zusammenbau
def baue_innen(M, sch, wurzel, ohne_wc=False):
    """Fahrgastraum unter dem Wagenknoten. Rückgabe: bewegliche Objekte (Türen)."""
    N = Netze(M); n, k = mitte(N, sch); km = bau.empty("Fahrgastraum_Mitte", None, wurzel); beweglich = []
    if not ohne_wc:
        import wc650
        beweglich.append(wc650.baue_wc(N, sch, km)); k += sum(klappsitz(N, WC_X[1], y, (1, 0), nr=i) for i, y in enumerate((.300, .748)))
    N.baue("Mitte", km, sch); E = Netze(M); n2, k2 = ende(E, sch); k1 = bau.empty("Fahrgastraum_1", None, wurzel); e1 = E.baue("Ende1", k1, sch); kn = bau.empty("Fahrgastraum_2", None, wurzel); kn.rotation_euler = (0, 0, math.pi)
    for o in e1:
        c = o.copy(); c.name = o.name.replace("Ende1", "Ende2"); c.parent = kn; [q.objects.link(c) for q in o.users_collection]
    tb, c = fst_tuer(M); t1 = tb.build("Fst_Tuer1", None, k1); set_frame(t1, c); t2 = t1.copy(); t2.name = "Fst_Tuer2"; t2.parent = kn; [q.objects.link(t2) for q in t1.users_collection]
    for t in (t1, t2): t["drehen_z"] = math.radians(-88); beweglich.append(t)
    print(f"  Innen: {n + 2 * n2} feste Sitze, {k + 2 * k2} Klappsitze; Mitte {sum(N.zahl().values())} {N.zahl()}, Ende {sum(E.zahl().values())} {E.zahl()}", flush=True); return beweglich


if __name__ == "__main__":
    import sys, bpy
    import material650 as MT, schilder650 as SL
    bpy.ops.wm.read_factory_settings(use_empty=True); M, L = MT.materialien(); sch = SL.Schilder(M, innen=True); w = bau.empty("VT650", None, None); baue_innen(M, sch, w, "ohnewc" in sys.argv); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
