"""Fahrgastraum der Doppelstock-Mittelwagen: Zwischenebenen über den Drehgestellen, Einstiegsräume, Unterdeck, Oberdeck und
zwei gewendelte Treppen. Grundrisse und Treppenlinien aus den DB-Steckbriefen, Formen nach den Fotos „Franken-Thüringen-
Express, Treppe“ und „Toilette“ (Commons) und den Pressefotos p463, IM2021110635 und 636. Höhen aus Einstiegshöhe,
Fenstern und Treppenfoto abgeleitet (README). Das Treppenhaus bei -x ist das um 180 Grad gedrehte bei +x."""
import math
import numpy as np
import shapely.affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import flaechenhc as FL
import bau
import innenhc as IN
import massehc as MA
import raumhc as R
import sitzehc as SI
import wagenhc as WG
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, set_frame
from raumhc import W, X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, platte_y
from sitze612 import gitter
from wagen import region

ZW, ZE, ZU, ZO, ZP = MA.Z_ZW, MA.Z_EIN, MA.Z_UNTEN, MA.Z_OBEN, MA.Z_PODEST
XE, XT, XB = 12.500, 6.910, 9.300                     # Wand am Übergang, Kante des Oberdecks, Bogen zur Zwischenebene
KU = (3.400, 5.050)                                   # Rampe im Unterdeck
KO = (3.960, 5.750)                                   # Rampe im Oberdeck
KANTE_ZW, D_UNTEN, D_EIN = 2.875, 2.450, (2.570, 2.800)          # Sturzkante Zwischenebene, Decke Unterdeck, Decke Einstieg (Mitte, seitlich)
OFF = 0.100                                           # Abstand der Oberdeckverkleidung von der Außenhaut
OBEN = [(.880, 4.046), (.800, 4.095), (.553, 4.200)]          # Schräge über den Fenstern
OBEN2 = [(.545, 4.214), (.512, 4.350)]; OBEN3 = [(.440, 4.440), (.370, 4.480), (.300, 4.496), (.0, 4.500)]
T180 = np.diag([-1.0, -1.0, 1.0, 1.0])

zu = lambda x: float(np.interp(abs(x), KU, (ZU, ZE)))          # Boden Unterdeck und Einstieg
zo = lambda x: float(np.interp(abs(x), KO, (ZO, ZP)))          # Boden Oberdeck
yo = lambda z: FL.wand(z) - OFF                       # halbe Innenbreite oben

# Treppe (+x-Ende): Setzstufen von unten nach oben, äußere Wange, Linse zwischen Treppe und Abgang zum Einstieg
STUFEN = [[(9.13, -.43), (9.01, -.33), (8.83, -.20), (8.61, -.08), (8.41, -.01), (8.32, -.02), (8.25, -.05), (8.19, -.13)], [(8.91, -.84), (8.82, -.72), (8.68, -.56), (8.53, -.38), (8.37, -.22), (8.22, -.15)], [(8.52, -1.09), (8.18, -.16)],
          [(8.06, -1.15), (8.06, -.15)], [(7.78, -1.12), (7.78, -.12)], [(7.49, -1.07), (7.49, -.08)], [(7.20, -.99), (7.20, .00)], [(6.91, -.87), (6.91, .07)]]
WANGE = [(9.13, -.43), (9.07, -.61), (8.97, -.77), (8.91, -.84), (8.84, -.90), (8.73, -.99), (8.60, -1.06), (8.52, -1.09), (8.46, -1.12), (8.28, -1.15), (8.06, -1.15), (7.78, -1.12), (7.49, -1.07), (7.20, -.99), (6.91, -.87), (6.80, -.80), (6.71, -.74), (6.60, -.67), (6.50, -.60), (6.41, -.53), (6.35, -.48)]
LINSE_O = [(8.17, -.15), (7.99, -.145), (7.81, -.13), (7.62, -.10), (7.44, -.07), (7.14, .02), (6.91, .07), (6.78, .10)]
LINSE_U = [(8.12, -.10), (7.96, -.03), (7.78, .03), (7.60, .08), (7.42, .12), (7.11, .16), (6.78, .16)]
N_ST = len(STUFEN); H_ST = (ZP - ZW) / N_ST
AB = [7.45, 7.16, 6.87]                               # drei Stufen hinab zum Einstieg


def _lauf(x): return ZP + (XT - x) * H_ST * 4 / (8.06 - 6.91)          # Höhe der Trittkantenlinie über der geraden Treppe


# ======================================================================= Treppenhaus
def treppenhaus(hu, li, au, gl, sm, dm, M, sch, links):
    """Treppe, Wangen, Abgang zum Einstieg, Kopf des Oberdecks (Koordinaten des +x-Endes). links = mit Klappsitzen (kein Regal am Geländer)."""
    zi = [ZW + (i + 1) * H_ST for i in range(N_ST)]; innen = [LINSE_O[0], (8.19, -.13)]; w = LineString(WANGE); wp = np.array(WANGE)
    k = [WANGE.index(s[0]) for s in STUFEN]
    for i, s in enumerate(STUFEN):
        unten = zi[i] - H_ST; R.senkrecht(hu, M["boden_dunkel"], s, unten, zi[i], (9.6, .6) if i < 2 else (20, -.5), .5); R.stufenkante(hu, M, s, zi[i], .040)
        if i + 1 < N_ST: n = STUFEN[i + 1]; aus = [WANGE[j] for j in range(k[i + 1], k[i], -1)][1:]; R.boden(hu, M, Polygon(s + n[::-1] + aus).buffer(.004), zi[i])
    # äußere Wange: weiß bis 0,42 m, dunkelgrau bis 0,90 m über der Trittkantenlinie
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(wp, axis=0), axis=1))]); zs = np.interp(l, l[k], zi); oben = zs + np.where(wp[:, 0] > 6.90, .90, .425); weiss = zs + .42; t = np.gradient(wp, axis=0); nn = np.stack([-t[:, 1], t[:, 0]], 1); nn *= np.sign((nn * ([8.0, .3] - wp)).sum(1))[:, None]; nn /= np.linalg.norm(nn, axis=1, keepdims=True); N3 = np.column_stack([nn, 0 * nn[:, 0]]); m = len(wp); F = [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)]
    for a, b, mat in ((np.maximum(zs - .25, ZW), weiss, "innen_wand"), (weiss, oben, "treppe_grau")): hu.add(np.vstack([np.column_stack([wp, a]), np.column_stack([wp, b])]), F if mat == "innen_wand" else F[:list(wp[:, 0]).index(6.91)], M[mat], normals=np.vstack([N3, N3]), flip_to=np.vstack([N3, N3]))
    q = wp - nn * .035; hu.add(np.vstack([np.column_stack([wp, oben]), np.column_stack([q, oben + .004])]), F, M["innen_wand"], flip_to=np.tile([0, 0, 1.0], (2 * m, 1)))          # Oberkante
    sw = np.array([[x, -min(float(yo(z + .12)), W) - .01, z + .12] for x, z in zip(wp[:, 0], oben)]); nz = np.tile([0, .5, 1.0], (2 * m, 1)); j = list(wp[:, 0]).index(6.91); hu.add(np.vstack([np.column_stack([q, oben + .004]), sw]), F[:j], M["innen_wand"], flip_to=nz)          # Fläche hinter der Wange bis zur Seitenwand
    for x0, zt in ((9.17, ZW + H_ST + .90),): platte_x(hu, M["innen_wand"], box(-1.31, ZW, -.43, ZW + .50), x0 - .03, .06); platte_x(hu, M["treppe_grau"], box(-1.31, ZW + .50, -.43, zt), x0 - .03, .06); ebene_x(hu, M["schale_dunkel"], box(-1.05, ZW + .10, -.62, ZW + .42).difference(box(-1.045, ZW + .105, -.625, ZW + .415)), x0 + .0305, 1)
    # Brüstung auf dem Oberdeck um den Treppenkopf
    R.senkrecht(hu, M["innen_wand"], [tuple(p) for p in q[j:]], ZP, ZP + .425, (6.4, -1.4)); platte_x(hu, M["innen_wand"], box(-1.22, ZP, -.48, ZP + .425), 6.35, .035); ebene_z(hu, M["innen_wand"], Polygon([(6.35, -.48), (6.35, -1.22), (6.91, -1.22), (6.91, -.87)]), ZP + .425, 1)
    # Linse zwischen Treppe und Abgang
    lx = lambda p: np.array(p); O, U = lx(LINSE_O), lx(LINSE_U); zt = lambda x: float(_lauf(max(min(x, 8.06), 6.91))) + .42
    for P, von, z0 in ((O, -1.0, lambda x: max(_lauf(max(x, 6.91)) - .25, ZE)), (U, 1.0, lambda x: ZE)):
        t = np.gradient(P, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n *= np.sign(n[:, 1] * von)[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True); N3 = np.column_stack([n, 0 * n[:, 0]]); m = len(P); hu.add(np.vstack([np.column_stack([P, [z0(x) for x in P[:, 0]]]), np.column_stack([P, [zt(x) for x in P[:, 0]]])]), [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], M["innen_wand"], normals=np.vstack([N3, N3]), flip_to=np.vstack([N3, N3]))
    ring = np.vstack([O, U[::-1]]); P, T = bau.triangulate_2d(Polygon(ring).buffer(0)); hu.add(np.column_stack([P, [zt(x) for x in P[:, 0]]]), T.tolist(), M["innen_wand"], flip_to=np.tile([0, 0, 1.0], (len(P), 1))); R.senkrecht(hu, M["innen_wand"], [(8.17, -.15), (8.12, -.10)], ZW, zt(8.17), (9, .3))
    # Handläufe: je zwei Rohre an Wange und Linse
    g = [i for i in range(len(wp)) if 6.86 < wp[i, 0] < 9.10]; H = wp + nn * .055
    for dz, ex in ((.93, 1), (.50, 0)):
        p = [(*H[i], zs[i] + dz) for i in g]; p = [(9.155 + .06 * ex, -.47, p[0][2] - (.42 if ex else .20)), (9.155 + .06 * ex, -.47, p[0][2])] + p + ([(6.84, H[g[-1], 1] + .02, zs[g[-1]] + dz), (6.80, H[g[-1], 1] + .02, zs[g[-1]] + .55)] if ex else []); R.handlauf(au, M, p, .0175, 8, .05)
    M_ = (np.array([np.interp(np.linspace(0, 1, 7), np.linspace(0, 1, len(O)), O[:, a]) for a in (0, 1)]).T + np.array([np.interp(np.linspace(0, 1, 7), np.linspace(0, 1, len(U)), U[:, a]) for a in (0, 1)]).T) / 2
    for dz, dy in ((.92, 0.0), (.50, -.045)): p = [(x, y + dy, _lauf(max(min(x, 8.06), 6.91)) + dz) for x, y in M_]; p = [(8.24, p[0][1], ZW + .55 + (.38 if dz > .6 else 0)), (8.22, p[0][1], p[0][2] - .06)] + p[1:] + [(6.80, p[-1][1], p[-1][2])]; R.handlauf(au, M, p, .0175, 8, .06)
    for x in (7.9, 7.45, 7.0): i = int(np.argmin(abs(M_[:, 0] - x))); cylinder(au, M["edelstahl"], (*M_[i], zt(M_[i, 0]) - .01), (*M_[i], _lauf(max(M_[i, 0], 6.91)) + .92), .010, 8, caps=False)
    for n in (1, -1): ebene_y(gl, M["glas_innen"], Polygon([(6.80, zt(6.80)), (7.35, zt(7.35)), (7.35, 3.72), (6.80, 3.72)]), .115 + n * .004, n)
    # Abgang zum Einstieg: drei Stufen
    z = ZW
    for i, x in enumerate(AB):
        zn = z - (ZW - ZE) / 3; yi = float(np.interp(-x, [-p[0] for p in LINSE_U], [p[1] for p in LINSE_U])); R.senkrecht(hu, M["boden_dunkel"], [(x, yi - .01), (x, 1.336)], zn, z, (0, .6), .5); R.stufenkante(hu, M, [(x, yi - .01), (x, 1.336)], z, .040) if False else _kante_ab(hu, M, x, yi - .01, 1.09, z)
        if i < 2: R.boden(hu, M, Polygon([(x, yi - .02), (AB[i + 1], .12), (AB[i + 1], 1.336), (x, 1.336)]), zn)
        z = zn
    R.handlauf(au, M, [(7.62, 1.10, ZW + .60), (7.62, 1.04, ZW + .60), (7.62, 1.04, ZW + .92), (7.45, 1.04, ZW + .92), (6.98, 1.04, ZE + .98), (6.98, 1.04, ZE + .60), (6.98, 1.10, ZE + .60)], .0165, 8, .05); quader(hu, M["innen_wand"], (6.915, 7.310), (1.075, 1.32), (ZE, 2.30), r=.015)
    # Wand unter dem Oberdeckkopf zum Einstieg, Bildschirm und Abfallbehälter
    quader(hu, M["innen_wand"], (6.780, 6.902), (-1.32, .152), (ZE, 2.645)); R.bildschirm(au, dm, M, sch, (6.780, -.45, ZE + 1.56), (-1, 0, 0), .46); R.abfall(au, M, 6.780, -1, -1, .710, 1.050, ZE + .02, ZE + .72); sch.innen(sm, "loescher_l", (6.778, -.02, ZE + 1.50), (0, -1, 0), Z_, (-1, 0, 0), .8)
    # Kopf des Oberdecks über dem Abgang: Schrank, Bildschirme zur Treppe und zum Oberdeck, Glas und Stange
    quader(hu, M["innen_wand"], (6.630, 6.905), (.165, 1.30), (2.46, ZP + .47), r=.0); quader(hu, M["innen_kante"], (6.625, 6.915), (.160, 1.30), (ZP + .47, ZP + .485)); platte_x(hu, M["monitor"], rrect(.250, ZP + .035, .990, ZP + .445, .015, 2), 6.905, .012); sch.bildschirm(dm, (6.9185, .575, ZP + .245), (0, 1, 0), Z_, X_, .56, .315)
    for n in (1, -1): ebene_x(gl, M["glas_innen"], box(.30, ZP + .485, 1.10, 3.78), 6.860 + n * .004, n)
    tube(au, M["edelstahl"], np.array([(6.770, .300, ZP + .48), (6.770, .300, 4.49)]), .0175, 10); R.bildschirm(au, dm, M, sch, (6.750, .575, 4.020), (-1, 0, 0), .46); quader(au, M["alu"], (6.752, 6.772), (.29, .36), (3.98, 4.06))


def _kante_ab(hu, M, x, y0, y1, z): R.stufenkante(hu, M, [(x, y1), (x, y0)], z, .040)


def schacht(hu, li, M, sch, sm):
    """Raum über der Treppe zwischen Oberdeckkopf und Bogen: Seitenverkleidung bis zur Oberdeckdecke, Stirnwand mit Lichtkante."""
    zs = np.array([2.885, 3.118, 3.320, 3.502, 3.714, 3.907, 4.000]); p = [(float(yo(z)), float(z)) for z in zs] + OBEN[:2] + [(.660, 4.180), (.520, 4.320), (.400, 4.440), (.300, 4.485), (.150, 4.499), (.0, 4.500)]
    for s in (1, -1): glatt(hu, M["innen_wand"], p, XT - .02, XB, s)
    s = [(1.31, 2.60)] + p; voll = Polygon(s + [(-a, b) for a, b in s[::-1]]).buffer(0); b = [(1.31, 2.40), (1.225, 2.95), (1.205, 3.06), (1.13, 3.16), (.95, 3.225), (.70, 3.262), (.0, 3.285)]; loch = Polygon(b + [(-a, c) for a, c in b[::-1]]).buffer(0); rahmen = voll.union(Polygon([(-1.33, 2.6), (1.33, 2.6), (1.27, 3.42), (-1.27, 3.42)])).difference(loch)
    platte_x(hu, M["innen_wand"], rahmen, XB - .05, .10); quader(hu, M["innen_grau"], (XB - .049, XB + .049), (-.64, .64), (3.262, 3.300)); quader(li, M["innenlicht"], (XB - .040, XB + .040), (-.62, .62), (3.254, 3.2615))
    add_lathe(li, M["innenlicht"], [(0.0, .012), (.035, .011), (.045, .006)], 14, mat4(bau.frame_from_axis(-X_), (XB - .050, -.20, 3.95))); add_lathe(hu, M["innen_grau"], [(.045, .006), (.060, 0.0)], 14, mat4(bau.frame_from_axis(-X_), (XB - .050, -.20, 3.95))); add_lathe(hu, M["innen_schwarz"], [(0.0, .045), (.022, .038), (.036, .018), (.040, 0.0)], 12, mat4(np.column_stack([X_, -Y_, -Z_]), (XB - .35, 0, 4.500)))
    for y in (-.70, 0.0, .70): ebene_x(hu, M["fuge"], box(y - .002, 3.30, y + .002, 4.12 if y else 4.49), XB - .0508, -1)
    for y, z in ((-.62, 3.42), (.62, 3.42), (-.62, 4.05), (.62, 4.05), (.08, 3.42), (.08, 4.35)): add_lathe(hu, M["schraube"], [(0.0, .003), (.007, .002), (.009, 0.0)], 8, mat4(bau.frame_from_axis(-X_), (XB - .050, y, z)), smooth=False)
    d = Polygon([(float(yo(z)), float(z)) for z in np.linspace(ZP, 4.0, 9)] + OBEN + OBEN2 + OBEN3 + [(-a, b) for a, b in (OBEN + OBEN2 + OBEN3)[::-1]] + [(-float(yo(z)), float(z)) for z in np.linspace(4.0, ZP, 9)]).buffer(0); r = [(float(yo(z)) - .035, float(z)) for z in np.linspace(ZP - .3, 3.80, 8)] + [tuple(q) for q in _bogenlinie()]; e = Polygon(r + [(-a, b) for a, b in r[::-1]]).buffer(0)          # Portal am Ende des Oberdecks mit schwarzem Gummibogen
    for x, n in ((XT - .055, -1), (XT - .012, 1)): ebene_x(hu, M["innen_wand"], d.buffer(.03).difference(e).intersection(box(-2, ZP, 2, 5)), x, n)
    platte_x(hu, M["gummi"], e.buffer(.012).difference(e.buffer(-.020)).intersection(box(-2, ZP + .49, 2, 5)), XT - .060, .052)
    for s_ in (1, -1): sch.innen(sm, "ausgang_l" if s_ > 0 else "ausgang_r", (7.55, s_ * (float(yo(3.24)) - .004), 3.24), (-s_, 0, 0), Z_, (0, -s_, 0), .95)


def _bogenlinie():
    """Runder Übergang vom Fensterband zur Decke am Portal des Oberdecks."""
    a, b = float(yo(3.80)) - .035, .0; t = np.linspace(0, math.pi / 2, 14); return np.stack([a * np.cos(t) ** .80, 3.80 + .665 * np.sin(t) ** .95], 1)


def glatt(mb, mat, prof, x0, x1, side):
    """Längsbahn mit weichen Normalen über einem gerundeten Querprofil (|y|, z), sichtbar von innen."""
    p = np.asarray(prof, float); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); n *= np.sign((n * ([0, 2.9] - p)).sum(1))[:, None]; m = len(p); P = np.array([[x, side * y, z] for x in (x0, x1) for y, z in p]); N = np.array([[0, side * a, b] for _ in (0, 1) for a, b in n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, normals=N, flip_to=N)


# ======================================================================= Zwischenebene
def zwischenebene(hu, li, au, gl, M, w, s0, seiten):
    """Decke und Wände der Zwischenebene am Ende s0 (+1/-1) des Wagens; seiten: Bereich der Seitenwand je Wagenseite."""
    a, b = sorted((s0 * XB, s0 * XE)); X = lambda v: tuple(sorted((s0 * v[0], s0 * v[1])))
    for side, bereiche in seiten.items():
        for v in bereiche:
            x0, x1 = X(v); fen = [q for q in w.fenster(side) if 1.8 < q[2] < 2.0 and q[0] > x0 - .05 and q[1] < x1 + .05]; R.wand(hu, M, side, x0, x1, ZW - .5 if v[0] < 7.4 else ZW, KANTE_ZW + .012, [R.fensterloch(q) for q in fen])
            for q in fen:
                R.fensterring(hu, M, side, q); R.wandfuge(hu, M, side, q[0] - .08, ZW + .345, KANTE_ZW)
                if WG.kippfenster(w, side, q): R.kippfluegel(hu, M, side, q)
                [R.haken(au, M, side, x, KANTE_ZW - .034) for x in ((q[0] + .22, q[1] - .22) if q[1] - q[0] > 1.5 else ((q[0] + q[1]) / 2,))]
            p, q = max(x0, a) if s0 > 0 else x0, x1 if s0 > 0 else min(x1, b); R.sockel(hu, M, side, *( (max(x0, 7.47), x1) if s0 > 0 else (x0, min(x1, -7.47)) ), ZW)
    for side in (1, -1):
        R.deckenseite(hu, M, side, a, b, KANTE_ZW); bahn(hu, M["innen_decke"], [(.780, 3.385), (.560, 3.404)], a, b, side); bahn(hu, M["innen_grau"], [(.560, 3.404), (.545, 3.412)], a, b, side); bahn(hu, M["innen_decke"], [(.355, 3.412), (.330, 3.406)], a, b, side); bahn(hu, M["lochblech"], [(.330, 3.406), (.0, 3.410)], a, b, side, uv=.048)
        r = a
        for c, d in R.lichtfelder(a + .12, b - .12, 1.42, .10) + [(b, b)]:
            if c > r + .001: ebene_z(hu, M["innen_decke"], box(r, *sorted((side * .355, side * .545))[:1], c, sorted((side * .355, side * .545))[1]), 3.411, -1)
            if d > c: y0, y1 = sorted((side * .355, side * .545)); ebene_z(li, M["innenlicht"], box(c, y0, d, y1), 3.412, -1)
            r = d


# ======================================================================= Einstieg und Unterdeck
def einstieg(hu, li, au, sm, M, sch, w, s0):
    """Einstiegsraum am Ende s0: Säulen, Kassettendecke unter den Sitzbänken des Oberdecks, Fußmatten."""
    t = w.tueren[0 if s0 > 0 else 1]; X = lambda a, b: tuple(sorted((s0 * a, s0 * b))); x0, x1 = X(4.98, 6.78)
    for side in (1, -1):
        for xs, xt, y0, art in ((6.92, 6.69, 1.070, "griff" if side > 0 else "notruf"), (4.98, 5.29, .920, "notruf" if side > 0 else "griff")): R.saeule(hu, sm, M, sch, side, s0 * xs, s0 * xt, y0, ZE, D_EIN[1] + .02, art)
        y0, y1 = sorted((side * .460, side * 1.345)); ebene_z(hu, M["innen_wand"], box(x0, y0, x1, y1), D_EIN[1], -1); bahn(hu, M["innen_wand"], [(.460, D_EIN[1]), (.460, D_EIN[0])], x0, x1, side, von=(1.0, 2.6)); R.matte(hu, sm, M, sch, *X(5.33, 6.67), side, .050, 1.235, ZE, -s0)
        xm = s0 * 6.45; T = mat4(np.column_stack([X_, -Y_, -Z_]), (xm, side * 1.12, D_EIN[1])); add_lathe(hu, M["griff_rot"], [(.036, .012), (.058, .009), (.066, 0.0)], 18, T); add_lathe(li, M["licht_tuersignal"], [(0.0, .015), (.024, .015), (.036, .012)], 18, T); ebene_z(hu, M["lochblech"], box(xm - s0 * .55 - .07, side * 1.12 - .035, xm - s0 * .55 + .07, side * 1.12 + .035), D_EIN[1] - .0005, -1, .05)
    ebene_z(hu, M["innen_decke"], box(x0, -.460, x1, .460), D_EIN[0], -1); ebene_z(li, M["innenlicht"], box(*X(5.12, 6.60)[:1], -.13, X(5.12, 6.60)[1], .13), D_EIN[0] - .001, -1)
    k = unary_union([box(-1.345, 2.10, 1.345, D_EIN[1]).difference(box(-.46, D_EIN[0], .46, 9))]).difference(_schnitt_unten()); ebene_x(hu, M["innen_wand"], k.intersection(box(-9, D_UNTEN - .3, 9, 9)), s0 * 4.98, s0)


def _schnitt_unten():
    q = [(W, ZU - .2), (W, 2.170), (1.262, 2.290), (1.130, 2.405), (1.000, D_UNTEN)]; return Polygon(q + [(-a, b) for a, b in q[::-1]]).buffer(0)


def unterdeck(hu, li, au, gl, sm, M, sch, w):
    """Unterdeck mit Rampen zu den Einstiegen, gerundeten Deckenkanten und zwei Lichtbändern."""
    x1 = 4.98
    for a, b in ((-KU[1], -KU[0]), (KU[0], KU[1])): P = np.array([[x, y, zu(x)] for x in (a, b) for y in (-1.336, 1.336)]); hu.add(P, [(0, 1, 3, 2)], M["boden"], uvs=P[:, :2] / .80, flip_to=np.tile([0, 0, 1.0], (4, 1)))
    R.boden(hu, M, box(-KU[0], -1.336, KU[0], 1.336), ZU)
    for a, b in ((-XT + .10, -KU[1]), (KU[1], XT - .10)): R.boden(hu, M, box(a, -1.336, b, 1.336), ZE)
    for s in (1, -1):
        fen = [q for q in w.fenster(s) if q[2] < 1.4]; R.wand(hu, M, s, -x1, x1, ZU - .02, 2.170, [R.fensterloch(q) for q in fen]); glatt(hu, M["innen_wand"], [(W, 2.170), (1.262, 2.290), (1.130, 2.405), (1.000, D_UNTEN)], -x1, x1, s)
        for q in fen:
            R.fensterring(hu, M, s, q); [R.haken(au, M, s, x, 2.125) for x in ((q[0] + q[1]) / 2,)]
            if WG.kippfenster(w, s, q): R.kippfluegel(hu, M, s, q)
        for a, b in ((-x1, -KU[0]), (KU[0], x1)): _sockelrampe(hu, M, s, a, b)
        R.sockel(hu, M, s, -KU[0], KU[0], ZU); bahn(hu, M["innen_decke"], [(1.000, D_UNTEN), (.450, D_UNTEN)], -x1, x1, s); bahn(hu, M["lochblech"], [(.300, D_UNTEN), (.0, D_UNTEN)], -x1, x1, s, uv=.048); r = -x1; y0, y1 = sorted((s * .300, s * .450))
        for c, d in R.lichtfelder(-4.75, 4.75, 1.22, .23) + [(x1, x1)]:
            ebene_z(hu, M["innen_decke"], box(r, y0, c, y1), D_UNTEN, -1)
            if d > c: ebene_z(li, M["innenlicht"], box(c, y0, d, y1), D_UNTEN - .001, -1)
            r = d
    for x in (.400, -4.930):
        for s in (1, -1): R.glaswand(au, gl, M, x, s, .53, 1.255, zu(x), 2.05, D_UNTEN)
    for s0, xs in ((1, 4.98), (-1, 4.98)):
        for s in (1, -1):
            if s0 > 0: R.haltebuegel(au, M, s, s0 * xs, s0 * (xs - .12), .87, 1.02, .98, 2.25)
    lang = w.typ == 4462 and w.name in ("M1", "M4"); f = [(-1, 2.72, 4.72), (-1, .56, 2.60), (1, .56, 2.60) if not lang else (1, .56, 2.60), (1, 2.72, 4.72)]
    for s, a, b in f: R.stellfeld(hu, sm, M, sch, a, b, s, .36, 1.06, max(zu(a), zu(b)) if zu(a) == zu(b) else zu((a + b) / 2), k=.9) if abs(zu(a) - zu(b)) < .001 else _stellfeld_rampe(hu, sm, M, sch, a, b, s)


def _stellfeld_rampe(hu, sm, M, sch, a, b, s):
    q, m = MeshBuilder(), MeshBuilder(); R.stellfeld(q, m, M, sch, a, b, s, .36, 1.06, 0.0, k=.9)
    for mb, z in ((q, hu), (m, sm)): mb.verts = [[x, y, h + zu(x)] for x, y, h in mb.verts]; z.extend(mb)


def _sockelrampe(hu, M, s, a, b):
    q = MeshBuilder(); R.sockel(q, M, s, a, b, 0.0); q.verts = [[x, y, h + zu(x)] for x, y, h in q.verts]; hu.extend(q)


# ======================================================================= Oberdeck
def oberdeck(hu, li, au, gl, sm, M, sch, w):
    """Oberdeck: Boden mit flachen Rampen, geneigte Verkleidung mit Fenstern, Glasablagen, Luftschlitze, Lichtfelder."""
    x1 = XT - .015; R.boden(hu, M, box(-KO[0], -1.32, KO[0], 1.32), ZO)
    for s0 in (1, -1):
        a, b = sorted((s0 * KO[0], s0 * KO[1])); P = np.array([[x, y, zo(x)] for x in (a, b) for y in (-1.32, 1.32)]); hu.add(P, [(0, 1, 3, 2)], M["boden"], uvs=P[:, :2] / .80, flip_to=np.tile([0, 0, 1.0], (4, 1))); a, b = sorted((s0 * KO[1], s0 * XT)); R.boden(hu, M, box(a, -1.32, b, 1.32), ZP)
        for x, n in ((2.60, 2), (KO[0], 1)): [ebene_z(hu, M["innen_kante"], box(s0 * x + i * .035 - .010, -.29, s0 * x + i * .035 + .010, .29), zo(x) + .001, 1) for i in range(n)]
    gz = np.array([2.80, 3.05, 3.118, 3.249, 3.32, 3.401, 3.502, 3.607, 3.714, 3.816, 3.907, 3.96]); keins = np.array([]); f = lambda z: FL.wand(z) - OFF
    for s in (1, -1):
        S = FL.Seite(s); fen = [q for q in w.fenster(s) if q[2] > 3.0]; loch = [_fl(q) for q in fen]; region(hu, S, box(-x1, ZO - .02, x1, 4.000).difference(unary_union(loch)), M["innen_wand"], keins, gz, off=-OFF, innen=True)
        for q in fen: _ring_oben(hu, M, s, q, f)
        p0 = S.place(np.array([0.0]), np.array([4.000]), -OFF)[0]; bahn(hu, M["innen_oben"], [(abs(p0[1]), p0[2])] + OBEN, -x1, x1, s, von=(0, 3.3)); bahn(hu, M["innen_schwarz"], [OBEN[-1], OBEN2[0]], -x1, x1, s, von=(0, 3.3)); bahn(hu, M["innen_oben"], OBEN2, -x1, x1, s, von=(0, 3.3)); _schlitzband(hu, M, s, x1); bahn(hu, M["innen_oben"], OBEN3, -x1, x1, s, von=(0, 3.3))
        # Ablage aus Glas mit Aluminiumkante und dreieckigen Haltern
        p = np.array([[-x1 + .3, s * .553, 4.206], [x1 - .3, s * .553, 4.206], [x1 - .3, s * .405, 4.226], [-x1 + .3, s * .405, 4.226]]); [gl.add(p + [0, 0, .003 * n], [(0, 1, 2, 3)], M["glas_innen"], flip_to=np.tile([0, 0, n], (4, 1))) for n in (1.0, -1.0)]; tube(au, M["alu"], np.array([[-x1 + .3, s * .395, 4.231], [x1 - .3, s * .395, 4.231]]), .015, 8)
        for x in np.arange(-6.0, 6.1, 2.0): bau.extrude_2d(au, M["alu"], Polygon([(.395, 4.236), (.395, 4.222), (.555, 4.196), (.555, 4.208)]), .016, bau.plane_map((x - .008, 0, 0), (0, s, 0), Z_, X_)); bau.extrude_2d(au, M["innen_dunkel"], Polygon([(.400, 4.236), (.412, 4.230), (.520, 4.345), (.512, 4.352)]), .012, bau.plane_map((x - .006, 0, 0), (0, s, 0), Z_, X_))
        # Lichtfelder und kleine Lüftungsgitter
        for i in range(8):
            c = -5.075 + i * 1.45; y0, y1 = sorted((s * .212, s * .330)); ebene_z(li, M["innenlicht"], box(c - .61, y0, c + .61, y1), 4.4925, -1); quader(hu, M["innen_grau"], (c - .625, c + .625), (y0 - .012, y1 + .012), (4.4935, 4.500))
            if i % 2: ebene_z(hu, M["luftschlitz"], box(c - .725 - .055, y0 + .02, c - .725 + .055, y1 - .02), 4.4930, -1, .12)
        # Kabelkanal und Heizung an der Wand
        for a, b, z in ((-KO[0], KO[0], ZO), (KO[0], 4.24, ZO + .01), (-4.24, -KO[0], ZO + .01)): bahn(hu, M["innen_grau"], [(1.225, z), (1.225, z + .215)], a, b, s, von=(0, z + .1)); bahn(hu, M["alu"], [(1.225, z + .215), (1.230, z + .235), (1.300, z + .240)], a, b, s, von=(0, z + 1)); bahn(hu, M["innen_schwarz"], [(1.2245, z + .150), (1.2245, z + .185)], a, b, s, von=(0, z + .1))
        for x in np.arange(-5.8, 5.9, 2.9): bahn(hu, M["fuge"], [(OBEN[1][0] - .001, OBEN[1][1] - .0012), (OBEN[2][0], OBEN[2][1] - .0012)], x - .002, x + .002, s, von=(0, 3.3)); bahn(hu, M["fuge"], [(.370, 4.4788), (.300, 4.4948), (0, 4.4988)], x - .002, x + .002, s, von=(0, 3.3))
        for x in (-2.05, 0.0, 2.08): z = 3.92; n = S.normal(np.array([x]), np.array([z]))[0]; u = np.array([-s, 0, 0.0]); o = S.place(np.array([x]), np.array([z]), -OFF - .003)[0]; sch.innen(sm, "ausgang_l", o, u, np.cross(-n, u), -n, .62)


def _fl(q): r = MA.F_RAND - .046; return rrect(q[0] + r, q[2] + r, q[1] - r, q[3] - r, .115, 4) if q[3] - q[2] > .5 else rrect(q[0] + .165, q[2] + .046, q[1] - .165, q[3] - .046, .06, 4)


def _ring_oben(hu, M, s, q, f):
    """Fensterring im Oberdeck; die schmalen Treppenfenster haben eine kleinere Scheibe."""
    if q[3] - q[2] > .5: R.fensterring(hu, M, s, q, f)
    else: R.fensterring(hu, M, s, (q[0] + .158, q[1] - .158, q[2] + .037, q[3] - .037), f)


def _schlitzband(hu, M, s, x1):
    """Streifen mit Luftauslässen: Schlitzfelder von 2,1 m, dazwischen glatt."""
    a, b = OBEN2[1], OBEN3[0]; r = -x1; e = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); L = math.hypot(b[0] - a[0], b[1] - a[1]); bahn(hu, M["innen_oben"], [a, e(.28)], -x1, x1, s, von=(0, 3.3)); bahn(hu, M["innen_oben"], [e(.80), b], -x1, x1, s, von=(0, 3.3))
    for c in np.arange(-5.8, 5.9, 2.32):
        c0, c1 = c - 1.05, c + 1.05; bahn(hu, M["innen_oben"], [e(.28), e(.80)], r, c0, s, von=(0, 3.3)); p, q = np.array(e(.28)), np.array(e(.80)); P = np.array([[c0, s * p[0], p[1]], [c1, s * p[0], p[1]], [c1, s * q[0], q[1]], [c0, s * q[0], q[1]]]); hu.add(P, [(0, 1, 2, 3)], M["luftschlitz"], uvs=np.array([[0, 0], [17, 0], [17, 1], [0, 1.0]]), flip_to=np.tile([0, -s, -1.0], (4, 1))); r = c1
    bahn(hu, M["innen_oben"], [e(.28), e(.80)], r, x1, s, von=(0, 3.3))


def baenke(sz, au, hu, M, plan):
    """Längsbänke über den Einstiegen auf einem Sockel; Regal neben der Treppe bei +x."""
    n = 0
    for xs, side in (((4.53, 5.01, 5.485, 5.96, 6.44), 1), ((4.53, 5.02, 5.51), -1), ((-4.53, -5.01, -5.485, -5.96, -6.44), -1), ((-4.53, -5.01), 1), ((-5.60, -6.08), 1)):
        m = len(xs); c = sum(xs) / m; T = np.eye(4); T[:3, :3] = np.column_stack([[0, -side, 0], [1, 0, 0], Z_]); T[:3, 3] = (c, side * 1.075, ZP); sz.extend(SI.bank(M, m), T); n += m; a, b = min(xs) - .235, max(xs) + .235; quader(hu, M["innen_wand"], (a, b), (side * .555, side * 1.22), (ZP - .06, ZP + .312)); quader(hu, M["innen_wand"], (a, b), (side * 1.080, side * 1.27), (ZP, ZP + .80)); quader(hu, M["innen_kante"], (a, b), (side * 1.075, side * 1.27), (ZP + .80, ZP + .815))
    return n


# ======================================================================= WC am +x-Ende
def wc_klein(hu, li, au, sm, M, sch, name, parent):
    """WC-Zelle und Technikschrank auf der linken Seite der Zwischenebene (Foto „Toilette“)."""
    y0, y1, xa, xb, z0, z1 = .345, 1.300, 10.030, 11.140, ZW, 3.42; t0, t1 = 10.060, 10.690; zt = z0 + 1.98; f = 9.735; w, g = M["innen_wand"], M["innen_grau"]
    ecke = [(f + .04 - .04 * math.cos(a), y0 + .04 - .04 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)]; R.bogenwand(hu, w, ecke, z0, z1, 1.0); R.senkrecht(hu, w, [(f, y1), (f, y0 + .04)], z0, z1, (9, .8)); ebene_y(hu, w, box(f + .04, z0, XE, z1).difference(box(t0, z0 - 1, t1, zt)), y0, -1); [ebene_y(hu, M["fuge"], box(x - .002, z0 + .04, x + .002, 3.36), y0 - .001, -1) for x in (11.20, 11.84)]
    d = .040; ebene_y(hu, g, box(xa, z0, xb, z1).difference(box(t0, z0 - 1, t1, zt)), y0 + d, 1); ebene_x(hu, g, box(y0 + d, z0, y1, z1), xa, 1); ebene_x(hu, g, box(y0 + d, z0, y1, z1), xb, -1); ebene_y(hu, g, box(xa, z0, xb, 2.76), 1.262, -1); bahn(hu, g, [(1.262, 2.76), (1.04, 3.10)], xa, xb, 1, von=(0, 1.5)); ebene_z(hu, M["innen_decke"], box(xa, y0 + d, xb, 1.10), 3.10, -1); ebene_z(li, M["innenlicht"], box(10.30, .55, 10.86, .73), 3.098, -1)
    for x, n in ((t0, 1), (t1, -1)): ebene_x(hu, M["alu"], box(y0, z0, y0 + d, zt), x, n)
    ebene_z(hu, M["alu"], box(t0, y0, t1, y0 + d), zt, -1); ebene_z(hu, M["boden_dunkel"], box(xa, y0 + d, xb, 1.27), z0 + .002, 1, .5); platte_y(hu, M["keramik"], box(xa, z0, xb, z0 + .42), 1.262, -.045); quader(hu, M["schale"], (xa, xb), (1.205, 1.217), (z0, z0 + .05))
    # Becken, Deckel, Spülknopf, Griffe, Waschtisch
    P = lambda s: np.array([(-s * .30 * math.cos(t) * (1.0 if math.cos(t) > 0 else .72), s * .195 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)]); C = np.array([10.775, .815]); ring = [(.80, 0.0), (.86, .14), (1.0, .36), (1.0, .412), (.95, .422), (.72, .422), (.68, .40), (.42, .22), (.16, .16)]; G = np.array([np.column_stack([C + P(s), np.full(17, z0 + z)]) for s, z in ring]); gitter(au, G, M["edelstahl"], None, (False, True), 0.0); quader(au, M["edelstahl"], (10.965, 11.120), (.615, 1.015), (z0, z0 + .422), r=.012)
    D = np.array([np.column_stack([np.full(17, 11.005 + dx), .815 + s * .175 * np.sin(np.linspace(0, 2 * math.pi, 17)), z0 + .665 - s * .235 * np.cos(np.linspace(0, 2 * math.pi, 17))]) for s, dx in ((1.0, .030), (1.0, .0), (.72, -.010), (.70, .004), (.05, .006))]); gitter(au, D, M["keramik"], None, (False, True), 0.0)
    B = mat4(bau.frame_from_axis(-X_), (xb - .001, 1.06, z0 + .80)); add_lathe(au, M["innen_blau"], [(.028, .008), (.040, .006), (.044, 0.0)], 16, B); add_lathe(li, M["licht_taster"], [(0.0, .012), (.020, .011), (.028, .008)], 16, B)
    for p in ([(10.42, 1.262, z0 + .82), (10.42, 1.20, z0 + .82), (10.42, 1.20, z0 + 1.17), (10.42, 1.262, z0 + 1.17)], [(10.62, 1.262, z0 + .80), (10.62, 1.20, z0 + .80), (10.93, 1.20, z0 + .80), (10.93, 1.262, z0 + .80)]): R.handlauf(au, M, p, .0155, ecke=.045)
    for x, z in ((10.52, 1.42), (10.66, 1.68)): cylinder(au, M["schraube"], (x, 1.262, z0 + z), (x, 1.228, z0 + z), .011, 8)
    quader(au, M["keramik"], (xa, xa + .285), (.560, 1.217), (z0 + .800, z0 + .842), r=.010); quader(au, w, (xa, xa + .255), (.580, 1.217), (z0 + .02, z0 + .800)); bec = rrect(xa + .045, .72, xa + .235, 1.06, .07, 3); ebene_z(au, M["schale"], bec, z0 + .8425, 1); ebene_z(au, M["keramik"], bec.buffer(-.012), z0 + .8432, 1); tube(au, M["edelstahl"], bau.fillet_path([(xa + .02, .89, z0 + .84), (xa + .02, .89, z0 + .97), (xa + .13, .89, z0 + .955)], .03, 3), .011, 8); platte_x(au, M["spiegel"], rrect(.66, z0 + 1.10, 1.14, z0 + 1.66, .015, 2), xa, .008); quader(au, w, (xa, xa + .10), (.62, 1.18), (z0 + .985, z0 + 1.065), r=.008)
    for z in (.30, .58): add_lathe(au, M["schraube"], [(0.0, .004), (.009, .003), (.011, 0.0)], 10, mat4(bau.frame_from_axis(X_), (xa + .255, .63, z0 + z)), smooth=False)
    sch.innen(sm, "wc", (10.90, y0 - .002, z0 + 1.62), X_, Z_, -Y_, 1.0); sch.innen(sm, "plakat", (12.17, y0 - .002, z0 + 1.42), X_, Z_, -Y_, .80)
    # Schiebetür vor der Wand
    T = MeshBuilder(); quader(T, w, (t0 - .035, t1 + .035), (y0 - .012, y0 - .044), (z0 + .012, zt + .025)); quader(T, M["edelstahl"], (t1 - .035, t1 - .012), (y0 - .044, y0 - .058), (z0 + .92, z0 + 1.12), r=.004); quader(T, M["innen_schwarz"], (t0 - .036, t0 - .030), (y0 - .012, y0 - .046), (z0 + .012, zt + .025)); B = mat4(bau.frame_from_axis(-Y_), (t1 - .10, y0 - .044, z0 + 1.02)); add_lathe(T, M["gruen"], [(0.0, .003), (.020, .003), (.024, 0.0)], 14, B, smooth=False); quader(hu, M["alu"], (t0 - .04, t1 + .70), (y0, y0 - .055), (zt + .030, zt + .085)); c = np.array([(t0 + t1) / 2, y0 - .028, z0]); T.localize(c); o = T.build(name + "_WC_Tuer", None, parent); set_frame(o, c); o["oeffnen_schieben"] = [.62, 0.0, 0.0]; return o


# ======================================================================= Zusammenbau
def mittelwagen(w, M, name, ka, sch):
    """Fahrgastraum eines Doppelstockwagens. Rückgabe: bewegliche Innentüren."""
    pu, po = IN.PLAN[f"{w.typ}_{w.name}u"], IN.PLAN[f"{w.typ}_{w.name}o"]; lang = w.typ == 4462
    if lang: pu = IN.PLAN["4462_M1u"]          # alle Mittelwagen des Sechsteilers mit 49 festen Plätzen unten (Summe laut Steckbrief)
    hu, li, sz, au, gl, sm, dm = (MeshBuilder() for _ in range(7)); tueren = []
    for T, links in ((np.eye(4), True), (T180, False)):          # beide Treppenhäuser
        q = [MeshBuilder() for _ in range(6)]; treppenhaus(*q[:1], q[1], q[2], q[3], q[4], q[5], M, sch, links); schacht(q[0], q[1], M, sch, q[4]); [z.extend(a, T) for z, a in zip((hu, li, au, gl, sm, dm), q)]
    weg = unary_union([Polygon(WANGE[:16] + [(6.80, .10)] + LINSE_O[::-1] + [(8.19, -.13)] + STUFEN[0][::-1]).buffer(.003), Polygon(WANGE[:15] + [(6.91, -1.4), (9.20, -1.4), (9.20, -.43)]).buffer(.003), Polygon(LINSE_O + LINSE_U[::-1]).buffer(.003)]); zb = box(AB[0], -1.336, XE + .06, 1.336).difference(weg); R.boden(hu, M, zb, ZW); R.boden(hu, M, shapely.affinity.rotate(zb, 180, origin=(0, 0)), ZW)
    zwischenebene(hu, li, au, gl, M, w, 1, {1: [(6.92, 9.735)], -1: [(6.92, XE)]}); zwischenebene(hu, li, au, gl, M, w, -1, {1: [(6.92, XE)], -1: [(6.92, XE)]})
    for s0, side, a, b in ((1, -1, 9.86, 12.45), (-1, 1, 9.86, 12.45), (-1, -1, 9.42, 12.45)): x0, x1 = sorted((s0 * a, s0 * b)); R.ablage(au, gl, M, side, x0, x1, 2.965)
    decke = R.DECKE + [(.560, 3.404), (.0, 3.412)]; R.endwand(hu, dm, sm, M, sch, -XE, 1, ZW, decke, KANTE_ZW + .014); R.endwand(hu, dm, sm, M, sch, XE, -1, ZW, decke, KANTE_ZW + .014, monitor=None, tuer=(-.30, .35 - .02))
    for s0 in (1, -1): einstieg(hu, li, au, sm, M, sch, w, s0)
    unterdeck(hu, li, au, gl, sm, M, sch, w); oberdeck(hu, li, au, gl, sm, M, sch, w); tueren.append(wc_klein(hu, li, au, sm, M, sch, name, ka))
    # Einrichtung
    bu = lambda x: ZW if abs(x) > 7.44 else zu(x); n = IN.sitzreihen(sz, M, pu, bu) + IN.sitzreihen(sz, M, po, zo, lambda x: 1.285, lambda s: abs(s[0]) < 4.2) + baenke(sz, au, hu, M, po); k = IN.klappsitze(sz, M, pu, bu); IN.tische(au, M, pu, bu); IN.regale(au, sm, M, sch, dict(regale=[r for r in pu["regale"]]), bu)
    for x0, x1, y0, y1 in po["tische"]: side = 1 if y0 > 0 else -1; T = np.diag([1.0, side, 1, 1]); T[:3, 3] = ((x0 + x1) / 2, 0, zo(x0)); au.extend(SI.klapptisch(M, x1 - x0, min(abs(y0), abs(y1)), max(abs(y0), abs(y1))), T)
    T = np.diag([1.0, -1.0, 1, 1]); T[:3, 3] = (6.08, -.45, ZP); au.extend(SI.regal(M, .50, .53, (.36, .82), 1.12), T); T = np.diag([-1.0, 1.0, 1, 1]); T[:3, 3] = (-6.62, .50, ZP); quader(hu, M["innen_wand"], (-6.90, -6.36), (.50, 1.27), (ZP, ZP + .425))
    tube(au, M["edelstahl"], np.array([(-5.30, .62, ZP + .31), (-5.30, .62, 4.21)]), .0165, 8); R.bildschirm(au, dm, M, sch, (4.300, -.76, 3.98), (1, 0, 0), .44); tube(au, M["edelstahl"], np.array([(4.285, -.50, ZO), (4.285, -.50, 4.215)]), .0165, 8)
    for x, d in ((9.52, 1), (-9.52, -1)): R.doppelmonitor(au, dm, M, sch, x + d * .10, 3.41) if False else None
    R.bildschirm(au, dm, M, sch, (3.05, 0, 2.30), (1, 0, 0), .42) if False else None; _doppel_unten(au, dm, M, sch, 4.10); _doppel_unten(au, dm, M, sch, -4.10)
    netze = dict(Innen=hu, Innenlicht=li, Sitze=sz, Ausstattung=au, Innenglas=gl, Innenschilder=sm, Anzeigen_innen=dm)
    for nm, m in netze.items():
        if len(m): m.build(f"{name}_{nm}", None, ka)
    print(f"  Wagen {w.name}: {n} Sitze, {k} Klappsitze, Dreiecke innen " + ", ".join(f"{nm} {SI.flaechen(m)}" for nm, m in netze.items()), flush=True); return tueren


def _doppel_unten(au, dm, M, sch, x):
    """Flacher Doppelbildschirm unter der Decke des Unterdecks, quer über dem Gang."""
    z = D_UNTEN - .155; g = rrect(-.265, z - .135, .265, D_UNTEN + .01, .03, 3); platte_x(au, M["monitor_weiss"], g, x - .05, .10)
    for d in (1, -1): platte_x(au, M["monitor"], rrect(-.245, z - .118, .245, z + .140, .015, 2), x + d * .05, d * .003); sch.bildschirm(dm, (x + d * .0542, 0, z + .010), (0, d, 0), Z_, (d, 0, 0), .400, .225)
