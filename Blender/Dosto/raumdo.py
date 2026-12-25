"""Bausteine für den Innenraum der Doppelstockwagen: Seitenverkleidung mit Fensterringen, Decken, Treppen, Wände, Übergangswand,
Gepäckablagen und Anzeigen. Etagenhöhen, Treppen und Trennwände nach der Maßzeichnung der DB, Lage und Farben von Treppenwange,
Handläufen und Pfosten nach Fotos durch die Fenster (README).

Die Bausteine eines Wagenendes gelten für das vordere Ende (+x). Dort liegt die Treppe ins Oberdeck links (y > 0) und die Treppe zum
Einstieg rechts. Das hintere Ende ist um 180 Grad gedreht (T180)."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

import flaechendo as FL
import bau
import massedo as MA
import raumhc as R
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, frame_from_axis, mat4, plane_map, rrect, tube
from raumhc import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, platte_x, platte_y, quader, senkrecht
from wagen import region
from wagendo import GB_FEIN, KEIN, ringpunkte

W, D = 1.332, .060                    # halbe Innenbreite, Dicke der Seitenwand
ZU, ZE, ZZ, ZO = MA.Z_UNTEN, MA.Z_EIN, MA.Z_ZWISCHEN, MA.Z_OBEN
DU, DT, DZ, DO = 2.390, 2.600, MA.Z_DECKE_Z, MA.Z_DECKE_O          # Decken: Unterdeck und Einstieg, über den Türen, Zwischendeck, Oberdeck
XG, XT, XO, XF, XA, XE = 5.700, 7.660, 7.710, 8.350, 8.900, 12.830          # Glaswand, Wand neben der Tür, Kante Oberdeck, Kante Zwischendeck, Fuß der Treppe, Übergangswand
XB, XH = 9.080, 7.290                 # Beginn der Deckenschräge, Kopffreiheit über der Treppe zum Einstieg
YA = .340                             # halbe Gangbreite an den Sitzpodesten
YM = .050                             # Mittelwand zwischen den Treppen: y von 0 bis YM
T180 = np.diag([-1.0, -1.0, 1.0, 1.0])
_o = FL.Seite(1).place(0.0, 4.060, -D)
OBEN_S = [(float(_o[1]), float(_o[2])), (.760, 4.255), (.560, 4.420), (.480, 4.462)]          # Dachschräge innen bis zum Lichtband
N_AUF, N_AB = 6, 4                    # Stufen zum Oberdeck, zum Einstieg
H_AUF, T_AUF = (ZO - ZZ) / N_AUF, (XA - XO) / (N_AUF - 1); H_AB, T_AB = (ZZ - ZE) / N_AB, .250
X_AB = [XF - i * T_AB for i in range(N_AB)]          # Vorderkanten der Stufen zum Einstieg, von oben
kante_auf = lambda x: ZZ + H_AUF + (XA - np.asarray(x, float)) / T_AUF * H_AUF          # Linie über die Stufenkanten


def yi(z):
    """Innenbreite in der Höhe z: Seitenwand, darüber die Dachschräge."""
    z = np.asarray(z, float); s = np.array(OBEN_S + [(0.0, DO)]); return np.where(z < s[0, 1], np.minimum(FL.breite(z) - D, W), np.interp(z, s[:, 1], s[:, 0]))


# ======================================================================= Seitenverkleidung
def seite(mb, M, side, geom, mat="innen_wand"):
    """Verkleidung der Seitenwand über (x, z), 60 mm innerhalb der Außenhaut."""
    region(mb, FL.Seite(side), geom, M[mat], KEIN, GB_FEIN[GB_FEIN > 3.0], off=-D, innen=True)


def fensterloch(q): return Polygon(ringpunkte(q, MA.F_R, .043, 4, 3 if q[2] > 3.15 else 0))


def fensterring(mb, M, side, q, breite=.052):
    """Rahmen eines Fensters von innen: Dichtung am Glas, flacher heller Ring."""
    S = FL.Seite(side); m = 3 if q[2] > 3.15 else 0; R_ = lambda d: ringpunkte(q, MA.F_R, d, 4, m); n = len(R_(0)); i = np.arange(n); j = (i + 1) % n
    for (d0, h0), (d1, h1), mat in (((.043, -D + .004), (.041, -D - .009), "innen_leiste"), ((.041, -D - .009), (.043 - breite + .008, -D - .009), "innen_leiste"), ((.043 - breite + .008, -D - .009), (.043 - breite, -D), "innen_leiste")):
        a, b = R_(d0), R_(d1); A, B = S.place(a[:, 0], a[:, 1], h0), S.place(b[:, 0], b[:, 1], h1); N = np.cross(np.roll(A, -1, 0) - np.roll(A, 1, 0), B - A); N /= np.linalg.norm(N, axis=1, keepdims=True); c = np.array([(q[0] + q[1]) / 2, 0, (q[2] + q[3]) / 2]); s = np.sign(N[:, 1].mean() * -side) if abs(N[:, 1].mean()) > .2 else np.sign(np.einsum("ij,ij->i", N, c - A * [1, 0, 1]).mean()); N = N * s; mb.add(np.vstack([A, B]), np.stack([i, j, n + j, n + i], 1).tolist(), M[mat], normals=np.vstack([N, N]), flip_to=np.vstack([N, N]))


def notfenster(mb, sm, M, sch, side, q):
    """Nothammer im roten Halter neben einem Notausstieg."""
    x, z = q[1] - .02, q[3] + .075; y = float(FL.breite(z)) - D; add_box(mb, M["rot_notruf"], (.150, .030, .050), (x - .10, side * (y - .016), z), r=.008, seg=1); add_box(mb, M["griff_rot"], (.050, .022, .090), (x - .05, side * (y - .040), z - .004), r=.005, seg=1)


# ======================================================================= Stufen
def stufen(mb, M, xs, y0, y1, zu, h, hoch):
    """Treppe quer über y0 … y1: xs = Vorderkanten in Laufrichtung nach oben, hoch = +1 steigt nach +x."""
    z = zu
    for i, x in enumerate(xs):
        ebene_x(mb, M["treppe_grau"], box(y0, z, y1, z + h), x, -hoch); z += h; x2 = xs[i + 1] if i + 1 < len(xs) else None
        if x2 is not None: a, b = sorted((x - hoch * .018, x2)); ebene_z(mb, M["boden_dunkel"], box(a, y0, b, y1), z, 1, .5)
        a, b = sorted((x - hoch * .018, x + hoch * .022)); quader(mb, M["innen_kante"], (a, b), (y0, y1), (z - .026, z + .0025))


def rohr(mb, M, pts, r=.017, ecke=.07, mat="handlauf"): tube(mb, M[mat], bau.fillet_path([tuple(p) for p in pts], ecke, 3), r, 8)


def halter(mb, M, p, q, r=.007): cylinder(mb, M["edelstahl"], p, q, r, 6, caps=False)


def mittelwand(hu, au, M):
    """Wand zwischen beiden Treppen: unten grau, darüber die cremefarbene Treppenwange, Handläufe auf beiden Seiten, Pfosten am Fuß."""
    k = lambda x, d: float(kante_auf(x)) + d; x0, x1 = XO, XA + .055; oben = [(x0, k(x0, .46)), (x1 - .10, k(x1 - .10, .46)), (x1, k(x1 - .10, .46) - .10)]; band = Polygon([(x0, k(x0, -.02))] + oben + [(x1, k(x1, .02))])
    zf = [(XT, ZE)] + [q for i in range(N_AB - 1, -1, -1) for q in ((X_AB[i], ZE + (N_AB - 1 - i) * H_AB), (X_AB[i], ZE + (N_AB - i) * H_AB))] + [(x1, ZZ)]; voll = Polygon([(XT, k(x0, .46))] + oben + [(x1, ZZ)] + zf[::-1]).buffer(0); rest = voll.difference(band)
    for y, n in ((0.0, -1), (YM, 1)):
        ebene_y(hu, M["treppe_grau"], rest if n < 0 else rest.difference(Polygon([(XT, 0), (x1, 0), (x1, k(x1, -H_AUF - .02)), (x0, k(x0, -H_AUF - .02))])), y, n); platte_y(hu, M["creme"], band.buffer(-.004, join_style=2), y, n * .012)
    P = np.array(oben); n = len(P); hu.add(np.vstack([np.column_stack([P[:, 0], np.full(n, -.012), P[:, 1]]), np.column_stack([P[:, 0], np.full(n, YM + .012), P[:, 1]])]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["innen_leiste"], flip_to=np.tile([.3, 0, 1.0], (2 * n, 1))); ebene_x(hu, M["creme"], box(-.012, ZZ, YM + .012, k(x1 - .10, .46) - .10), x1, 1)
    ebene_x(hu, M["innen_wand"], box(-.012, ZE, YM + .012, DU + .28), XT, -1); ebene_y(hu, M["treppe_grau"], box(X_AB[-1] - .002, ZE, XT, ZE + H_AB), 0.0, -1)
    for y, n in ((-.075, -1), (YM + .075, 1)):
        h = lambda x: k(x, .90); rohr(au, M, [(XO - .28, y, ZO + .92), (XO - .06, y, ZO + .92), (XA + .02, y, h(XA + .02)), (XA + .10, y, h(XA + .02) - .02), (XA + .10, y, h(XA + .02) - .10)]); xs = (XO + .12, (XO + XA) / 2 + .05, XA - .14); [halter(au, M, (x, y, h(x) - .012), (x, n * .012 + (YM if n > 0 else 0), k(x, .38))) for x in xs]
    for y in (-.030, YM + .030): cylinder(au, M["edelstahl"], (x1 + .034, y, ZZ), (x1 + .034, y, ZZ + 1.06), .021, 10); add_lathe(au, M["edelstahl"], [(.021, .010), (.040, .006), (.042, 0.0)], 12, mat4(np.eye(3), (x1 + .034, y, ZZ)))


def treppenhaus(hu, li, au, gl, sm, M, sch):
    """Beide Treppen eines Wagenendes mit Wänden, Handläufen, Schräge über dem Abgang und Trennwand zum Oberdeck."""
    stufen(hu, M, [XA - i * T_AUF for i in range(N_AUF)], YM, W, ZZ, H_AUF, -1); stufen(hu, M, [X_AB[-1 - i] for i in range(N_AB)], -W, 0.0, ZE, H_AB, 1); mittelwand(hu, au, M)
    # Handläufe an den Seitenwänden
    h = lambda x: float(kante_auf(x)) + .90; y = W - .070; rohr(au, M, [(XO - .10, W, ZO + .92), (XO - .10, y, ZO + .92), (XO + .02, y, ZO + .92), (XA - .05, y, h(XA - .05)), (XA + .10, y, h(XA - .05)), (XA + .10, W, h(XA - .05))]); g = lambda x: ZE + H_AB + (np.clip(x, X_AB[-1], X_AB[0]) - X_AB[-1]) / T_AB * H_AB + .90; rohr(au, M, [(X_AB[-1] + .02, -W, g(0)), (X_AB[-1] + .02, -y, g(0)), (X_AB[0], -y, g(9)), (X_AB[0] + .12, -y, g(9)), (X_AB[0] + .12, -W, g(9))])
    # Abgang: Unterseite der Schräge, Kante des Oberdecks, Trennwand mit Glas
    for x0, z0, y0, y1 in ((XH, DU, -1.0, 0.0), (XH + (DT - DU) / .300 * (XO - XH), DT, -W, -1.0)): P = np.array([(x0, y0, z0), (x0, y1, z0), (XO, y0, DU + .300), (XO, y1, DU + .300)]); hu.add(P, [(0, 1, 3, 2)], M["innen_wand"], flip_to=np.tile([0, 0, -1.0], (4, 1)))          # Schräge über der Treppe; neben der Tür erst ab der höheren Decke
    c, d = (XH, ZO), (XO - .04, ZO + .300); P = np.array([(c[0], y, c[1]) for y in (-W, YM)] + [(d[0], y, d[1]) for y in (-W, YM)]); hu.add(P, [(0, 1, 3, 2)], M["innen_wand"], flip_to=np.tile([-1.0, 0, 1.0], (4, 1)))
    ebene_y(hu, M["innen_wand"], Polygon([c, (XO, ZO), (XO, ZO + .30), d]), YM, 1); zs = np.array([3.10, 3.30, 3.50, 3.70, 3.90, 4.03]); q = [(-float(yi(z)), float(z)) for z in zs] + [(-u, v) for u, v in OBEN_S[1:]]; wand = Polygon([(-W, ZO + .28)] + q + [(0.0, DO), (YM, DO), (YM, ZO + .28)]); s = rrect(-1.13, 3.40, -.06, 4.02, .05, 3); s = s.intersection(Polygon([(-W, 2)] + [(u + .10, v) for u, v in q] + [(YM, DO), (YM, 2)])); platte_x(hu, M["holz"], wand.difference(s).intersection(box(-2, 0, 2, 3.33)), XO - .040, .040); platte_x(hu, M["innen_wand"], wand.difference(s).intersection(box(-2, 3.33, 2, 5)), XO - .040, .040)
    for n in (1, -1): ebene_x(gl, M["glas_innen"], s, XO - .020 + n * .004, n)
    # Wand unter der Treppe zum Einstieg, Feuerlöscherkasten
    platte_x(hu, M["innen_wand"], box(YM, ZE, W, DU).union(box(1.02, ZE, W, DT)), XT, -.010); platte_x(hu, M["holz"], box(YM + .03, ZE + .12, 1.00, 2.30), XT - .010, -.008); platte_x(hu, M["griff_rot"], rrect(.40, ZE + .62, .70, ZE + 1.26, .02, 2), XT - .018, -.006); sch.innen(sm, "loescher_r", (XT - .026, .55, ZE + 1.42), (0, -1, 0), Z_, (-1, 0, 0), .9)
    for x, s in ((XT - .019, .80),): platte_x(hu, M["innen_grau"], box(s - .012, ZE + .95, s + .012, ZE + 1.05), x, -.004)


def deckenschraege(hu, li, M):
    """Decke über der Treppe: Schräge vom Zwischendeck zum Oberdeck, seitliche Dachschrägen, Schräge in Fahrtrichtung."""
    x = lambda z: XB - (z - DZ) / (DO - DZ) * (XB - 7.800); zs = np.array([DZ, 3.70, 3.90, 4.030, 4.255, 4.420, 4.462, DO]); P = []
    for z in zs: y = float(yi(z)) if z < DO else 0.0; P += [(x(z), -y, z), (x(z), y, z)]
    P = np.array(P); F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(zs) - 2)] + [(2 * len(zs) - 4, 2 * len(zs) - 3, 2 * len(zs) - 1)]; hu.add(P, F, M["innen_decke"], flip_to=np.tile([-1.0, 0, -1.0], (len(P), 1)))
    for s in (1, -1):
        Q = np.array([(XO - .02, s * u, v) for u, v in OBEN_S + [(0.0, DO)]] + [(x(v), s * u, v) for u, v in OBEN_S + [(0.0, DO)]]); n = len(OBEN_S) + 1; hu.add(Q, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], M["innen_decke"], flip_to=np.tile([0, -s, -1.0], (2 * n, 1)))
    c = np.array([(x(3.84)), 0, 3.84]); r = np.array([XB - 7.8, 0, DZ - DO]); r /= np.linalg.norm(r); n = np.cross(Y_, r); n = -n if n[2] > 0 else n; o = c + n * .004; e = [(-.62, -.075), (.62, -.075), (.62, .075), (-.62, .075)]; li.add(np.array([o + Y_ * a + r * b for a, b in e]), [(0, 1, 2, 3)], M["innenlicht"], flip_to=np.tile(n, (4, 1))); o = c + n * .002; e = [(-.65, -.10), (.65, -.10), (.65, .10), (-.65, .10)]; hu.add(np.array([o + Y_ * a + r * b for a, b in e]), [(0, 1, 2, 3)], M["innen_grau"], flip_to=np.tile(n, (4, 1)))


# ======================================================================= Decken
def lichtband(hu, li, M, x0, x1, y, b, z, side, laenge=1.18, luecke=.18, rand=.12):
    """Lichtband in einer ebenen Decke: Leuchtfelder von laenge mit grauen Stegen."""
    y0, y1 = sorted((side * (y - b / 2), side * (y + b / 2))); ebene_z(hu, M["innen_grau"], box(x0 + rand - .02, y0 - .014, x1 - rand + .02, y1 + .014), z - .001, -1)
    for a, c in R.lichtfelder(x0 + rand, x1 - rand, laenge, luecke): ebene_z(li, M["innenlicht"], box(a, y0, c, y1), z - .003, -1)


def oberdecke(hu, li, M):
    """Decke des Oberdecks mit seitlichen Schrägen, Lichtbändern und Luftauslässen."""
    x1 = 7.800
    for s in (1, -1):
        bahn(hu, M["innen_decke"], OBEN_S, -x1, x1, s, von=(0, 3.2)); bahn(hu, M["innen_decke"], [OBEN_S[-1], (.250, 4.500), (0.0, DO)], -x1, x1, s, von=(0, 3.2)); a, b = np.array(OBEN_S[1]), np.array(OBEN_S[2]); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]); n = n if n[1] < 0 else -n; p, q = a + d * .055 + n * .004, b - d * .045 + n * .004; r = a + d * .035 + n * .002, b - d * .025 + n * .002; bahn(hu, M["innen_grau"], r, -7.10, 7.10, s, von=(0, 3.2))
        for u, v in R.lichtfelder(-7.05, 7.05, 1.18, .218): bahn(li, M["innenlicht"], [p, q], u, v, s, von=(0, 3.2))
        bahn(hu, M["lochblech"], [(.44, 4.4715), (.30, 4.4915)], -7.0, 7.0, s, von=(0, 3.2), uv=.048)
        for x in np.arange(-6.0, 6.1, 2.0): add_lathe(hu, M["innen_grau"], [(0.0, .005), (.050, .005), (.058, 0.0)], 12, mat4(np.column_stack([X_, -Y_, -Z_]), (x, 0, DO)), smooth=False) if s > 0 else None


def zwischendecke(hu, li, M, x0, x1):
    """Flache Decke des Zwischendecks (x0 < x1) bis an die Seitenwände."""
    y = float(yi(DZ)) + .030; ebene_z(hu, M["innen_decke"], box(x0, -y, x1, y), DZ, -1)
    for s in (1, -1): lichtband(hu, li, M, x0, x1, .43, .15, DZ, s); bahn(hu, M["lochblech"], [(.13, DZ - .002), (0, DZ - .002)], x0 + .2, x1 - .2, s, von=(0, 2), uv=.048)


# ======================================================================= Übergangswand, Ablagen, Anzeigen
def endwand(hu, au, sm, M, sch):
    """Wand am Wagenübergang (x = XE) mit Durchgang, Rahmen und Anzeige über der Tür."""
    zs = np.array([ZZ, 3.10, 3.30, DZ]); r = [(float(yi(z)), float(z)) for z in zs]; voll = Polygon(r + [(-a, b) for a, b in r[::-1]]); t = box(-.460, ZZ - .1, .460, 3.165); platte_x(hu, M["innen_wand"], voll.difference(t).intersection(box(-2, 3.165, 2, 4)), XE, .010); holz = voll.difference(t).intersection(box(-2, 0, 2, 3.165)); ebene_x(hu, M["holz"], holz, XE, -1, 1.0)
    platte_x(hu, M["alu"], t.buffer(.035, join_style=2).difference(t).intersection(box(-2, ZZ, 2, 5)), XE, -.012); [quader(hu, M["innen_grau"], (XE, 13.0), tuple(sorted((s * .460, s * .470))), (ZZ, 3.165)) for s in (1, -1)]; quader(hu, M["innen_grau"], (XE, 13.0), (-.47, .47), (3.165, 3.175)); ebene_z(hu, M["alu"], box(XE - .01, -.46, 13.0, .46), ZZ + .003, 1)
    anzeige(au, M, sch, (XE, 0, 3.330), (-1, 0, 0))
    sch.innen(sm, "notbremse", (XE - .002, -.70, 2.62), (0, -1, 0), Z_, (-1, 0, 0), 1.0); platte_x(au, M["griff_rot"], box(-.75, 2.68, -.65, 2.80), XE, -.014); quader(au, M["rot_notruf"], (XE - .036, XE - .014), (-.735, -.665), (2.70, 2.735), r=.006)


def anzeige(au, M, sch, o, n):
    """Anzeige mit Leuchtpunkten in schwarzem Gehäuse (Linie und Ziel wie außen)."""
    o, n = np.asarray(o, float), np.asarray(n, float); u = np.cross(Z_, n); R_ = np.column_stack([u, Z_, n]); add_box(au, M["monitor"], (.900, .150, .050), o + n * .025, r=.012, seg=1, rot=R_); sch.anzeige_innen(au, o + n * .0515, u, .800, .1067)


def ablage(au, gl, M, side, x0, x1, z, y=W):
    """Gepäckablage über den Fenstern: Rohr vorn, Stäbe, Konsolen."""
    t = .30; tube(au, M["alu"], np.array([[x0, side * (y - t), z], [x1, side * (y - t), z]]), .016, 8); [cylinder(au, M["alu"], (x0, side * (y - t + d), z - .004 - d * .06), (x1, side * (y - t + d), z - .004 - d * .06), .0065, 6, caps=False) for d in (.07, .14, .21)]
    for x in np.linspace(x0 + .06, x1 - .06, max(2, int(round((x1 - x0) / 1.1)) + 1)): extrude_2d(au, M["alu"], Polygon([(y - t - .010, z + .012), (y - t - .010, z - .012), (y, z - .090), (y, z - .020)]), .016, plane_map((x - .008, 0, 0), (0, side, 0), Z_, X_))


def sockel(mb, M, side, x0, x1, z, h=.20, t=.050):
    """Heizkanal am Fuß der Seitenwand mit dunklem Luftschlitz."""
    bahn(mb, M["innen_grau"], [(W, z + h), (W - t, z + h - .012), (W - t, z + .055)], x0, x1, side, von=(0, z + .6)); bahn(mb, M["innen_schwarz"], [(W - t, z + .055), (W - t + .012, z)], x0, x1, side, von=(0, z + .03)); g = Polygon([(side * W, z), (side * W, z + h), (side * (W - t), z + h - .012), (side * (W - t), z + .055), (side * (W - t + .012), z)]); [ebene_x(mb, M["innen_grau"], g, x, n) for x, n in ((x0, -1), (x1, 1))]


def saeule(hu, au, sm, M, sch, side, x0, x1, tief, z0, z1, d, art):
    """Türsäule zwischen x0 und x1 an der Seitenwand; d = Seite zur Tür. art: 'notruf' oder 'griff'."""
    quader(hu, M["innen_wand"], (x0, x1), (side * (W - tief), side * W), (z0, z1), r=.010); xt = x1 if d > 0 else x0; ym = W - tief / 2; b = min(tief * .42, .055); F = lambda a, c, e, f: box(*sorted((side * (ym + a), side * (ym + c)))[:1], e, sorted((side * (ym + a), side * (ym + c)))[1], f); n = np.array([d, 0, 0.0])
    if art == "notruf": platte_x(au, M["griff_rot"], F(-b, b, z0 + 1.42, z0 + 1.60), xt, d * .016); quader(au, M["rot_notruf"], (xt + d * .016, xt + d * .036), (side * (ym - b * .8), side * (ym + b * .8)), (z0 + 1.44, z0 + 1.475), r=.006); sch.innen(sm, "sprechstelle", (xt + d * .002, side * ym, z0 + 1.24), (0, d, 0), Z_, n, .9)
    else: platte_x(au, M["griff_rot"], F(-b, b, z0 + 1.36, z0 + 1.60), xt, d * .012); quader(au, M["rot_notruf"], (xt + d * .012, xt + d * .032), (side * (ym - b * .8), side * (ym + b * .8)), (z0 + 1.52, z0 + 1.555), r=.006)


def verschieben(mb, dx=0.0, dy=0.0, dz=0.0): mb.verts = [[x + dx, y + dy, z + dz] for x, y, z in mb.verts]; return mb
