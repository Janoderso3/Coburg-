"""Bausteine für den Fahrgastraum des Talent 2: gewölbte Seitenwände mit Fensterrahmen, Deckenkehle mit zwei Lichtbändern,
Türsäulen, Türkopf, Glaswände, Ablagen, Podeste, Stufen und Rampen. Wagenkoordinaten (x, y, z), side = +1 links, -1 rechts.

Die Verkleidung liegt T = 75 mm hinter der Außenhaut und folgt deren 6-m-Bogen; Löcher und Fensterrahmen werden mit derselben
Abbildung (Seite.place) gelegt und passen deshalb genau aufeinander. Formen nach den Merkblattfotos (Türsäule) und der
Seitenzeichnung (Böden); wo Fotos fehlen, sind sie angenommen (README)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flaechen442 as FL
import bau
import masse442 as MA
import raumhc as R
from bau import add_box, add_lathe, tube, cylinder, mat4, rrect, plane_map, extrude_2d
from raumhc import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, senkrecht, gespiegelt, _ring
from sitze612 import gitter
from wagen import region

T = 0.075                             # Verkleidung hinter der Außenhaut
_zs = np.linspace(0.45, 3.30, 190); _dw = (FL.W(_zs + 3e-3) - FL.W(_zs - 3e-3)) / 6e-3; _nl = np.hypot(1.0, _dw); _ZI, _YI = _zs + T * _dw / _nl, FL.W(_zs) - T / _nl          # Innenfläche: Höhe und halbe Breite
Z_K = float(np.interp(3.020, _zs, _ZI))          # Oberkante der Seitenwand, Beginn der Deckenkehle
Z_D = 3.360                           # Deckenmitte
GB = np.arange(0.62, 3.00, 0.17)
KEIN = np.array([])


def wy(z): return np.interp(z, _ZI, _YI)


def yb(z): return float(wy(z)) + .015          # halbe Breite eines Bodens in Höhe z: bis knapp hinter die Verkleidung, nie durch die Außenhaut


def za(z): return np.interp(z, _ZI, _zs)          # Höhe auf der Außenhaut, deren Innenpunkt in Höhe z liegt


KEHLE = FL.glatt([(float(wy(Z_K)), Z_K), (1.243, 3.068), (1.215, 3.135), (1.150, 3.200), (1.040, 3.255), (.940, 3.290), (.880, 3.305)], 3)
LICHT = ((.872, 3.309), (.652, 3.337))
MITTE = [(.644, 3.334), (.580, 3.344), (.300, 3.356), (0.0, Z_D)]
SEITEN = {(s, e): FL.Seite(s, e) for s in (1, -1) for e in (False, True)}


def flaeche_glatt(mb, mat, prof, x0, x1, side, von=(0.0, 2.2)):
    """Längsbahn über ein glattes Querprofil (|y|, z) mit weichen Normalen, sichtbar vom Punkt von = (|y|, z) aus."""
    p = np.asarray(prof, float); t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); v = np.asarray(von, float) - p; n = np.where((np.einsum("ij,ij->i", n, v) < 0)[:, None], -n, n); m = len(p)
    P = np.array([[x, side * a, b] for x in (x0, x1) for a, b in p]); N = np.array([[0, side * a, b] for _ in (0, 1) for a, b in n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, normals=N, flip_to=N)


# ======================================================================= Seitenwand und Fenster
def fensterloch(q):
    r = MA.F_RAHMEN - .030; return rrect(q[0] + r, q[2] + r, q[1] - r, q[3] - r, MA.F_R + .012, 5)


def fensterrahmen(mb, M, side, q):
    """Innenrahmen: schwarze Dichtung am Glasrahmen (50 mm tief), gerundete helle Laibung bis zur Verkleidung."""
    S = SEITEN[side, False]; f = MA.F_RAHMEN; P, N = _ring(q[1] - q[0] - 2 * f, q[3] - q[2] - 2 * f, MA.F_R - .018, 5); c = np.array([(q[0] + q[1]) / 2, (q[2] + q[3]) / 2]); G = []
    for a, d in ((-.002, .046), (.004, .053), (.012, .067), (.022, .0735), (.029, T), (.033, T - .0008)):          # letzter Punkt liegt 3 mm hinter dem Wandausschnitt
        p = c + P + N * a; G.append(S.place(p[:, 0], p[:, 1], -d))
    G = np.array(G); G = np.concatenate([G, G[:, :1]], 1); vz = 1.0 if side > 0 else -1.0; gitter(mb, G[:2], M["gummi"], None, (False, True), vz); gitter(mb, G[1:], M["innen_wand"], None, (False, True), vz)


def wand(mb, M, side, x0, x1, z0, z1=Z_K, loecher=(), mat="innen_wand"):
    g = box(x0, float(za(z0)), x1, float(za(z1))); g = g.difference(unary_union(list(loecher))) if len(loecher) else g; region(mb, SEITEN[side, False], g, M[mat], KEIN, GB, off=-T, innen=True)


def wandfuge(mb, M, side, x, z0, z1): region(mb, SEITEN[side, False], box(x - .002, float(za(z0)), x + .002, float(za(z1))), M["innen_fuge"], KEIN, GB, off=-T - .0010, innen=True)


def leiste(mb, mat, side, x0, x1, pts, von=(0.0, 2.2)):
    """Längsleiste vor der Wand; pts = Folge (Abstand vor der Wand, z)."""
    bahn(mb, mat, [(float(wy(z)) - a, z) for a, z in pts], x0, x1, side, von=von)


def sockel(mb, M, side, x0, x1, z0):
    """Heizkanal am Boden mit Luftschlitz, darüber die Trägerschiene der freitragenden Sitze."""
    h = lambda *p: [(a, z0 + b) for a, b in p]; leiste(mb, M["innen_unten"], side, x0, x1, h((.0, .205), (.055, .185), (.060, .060))); leiste(mb, M["innen_schwarz"], side, x0, x1, h((.060, .060), (.040, .052), (.040, 0.0)), von=(0, z0 + .02)); leiste(mb, M["innen_schwarz"], side, x0, x1, h((.0212, .1975), (.0412, .1903)), von=(0, 9))
    leiste(mb, M["alu"], side, x0, x1, h((0, .335), (.024, .328), (.024, .262), (0, .255)))


def abschnitt(mb, M, w, side, x0, x1, zb, z1=Z_K, unten=.62):
    """Seitenwand eines Abschnitts mit Fenstern, Paneelfugen und Sockel; zb = Bodenhöhe (Zahl)."""
    F = [q for q in w.fenster(side) if x0 - .02 < (q[0] + q[1]) / 2 < x1 + .02 and not (w.wc and side < 0 and q[4] == MA.WC_BLIND)]; L = [fensterloch(q) for q in F]; zu = zb + unten
    wand(mb, M, side, x0, x1, zu, z1, L); wand(mb, M, side, x0, x1, zb, zu, L, "innen_unten"); zf = float(za(zu)); region(mb, SEITEN[side, False], box(x0, zf - .004, x1, zf + .004), M["alu"], KEIN, KEIN, off=-T - .003, innen=True); sockel(mb, M, side, x0, x1, zb)
    for q in F:
        fensterrahmen(mb, M, side, q)
        for x in (q[0] - .10, q[1] + .10):
            if x0 + .06 < x < x1 - .06: wandfuge(mb, M, side, x, zu, z1)
    return F


# ======================================================================= Decke
def decke(mb, li, M, x0, x1, felder=1.20):
    """Kehle, zwei Lichtbänder und Deckenmitte über die ganze Länge."""
    n = max(1, int(round((x1 - x0) / felder))); l = (x1 - x0) / n
    for s in (1, -1):
        flaeche_glatt(mb, M["innen_decke"], KEHLE, x0, x1, s, (0, 1.6)); flaeche_glatt(mb, M["innen_decke"], MITTE, x0, x1, s, (0, 1.6)); a, b = np.array(KEHLE[-1]), np.array(MITTE[0]); bahn(mb, M["alu"], [tuple(a), LICHT[0]], x0, x1, s, von=(.4, 3.0)); bahn(mb, M["alu"], [LICHT[1], tuple(b)], x0, x1, s, von=(1.2, 3.0))
        p = np.array(LICHT); bahn(mb, M["innen_grau"], [(LICHT[0][0] + .012, LICHT[0][1] + .004), (LICHT[1][0] - .012, LICHT[1][1] + .004)], x0, x1, s, von=(0, 1.6))
        for i in range(n):
            u, v = x0 + i * l + .012, x0 + (i + 1) * l - .012; bahn(li, M["innenlicht"], p, u, v, s, von=(0, 1.6)); bahn(mb, M["innen_grau"], p, v, v + .024 if i < n - 1 else x1, s, von=(0, 1.6))
            if i == 0: bahn(mb, M["innen_grau"], p, x0, u, s, von=(0, 1.6))
    k = max(1, int((x1 - x0) / 3.2))
    for i in range(k): x = x0 + (i + .5) * (x1 - x0) / k; add_lathe(mb, M["innen_grau"], [(0.0, .0035), (.060, .0035), (.066, 0.0)], 18, mat4(np.column_stack([X_, -Y_, -Z_]), (x, 0, Z_D - .001)), smooth=False)          # Lautsprecher


def deckenumriss(n=1, unten=None):
    """Querschnitt des Innenraums als Polygon (y, z) ab der Höhe unten."""
    z = np.linspace(unten, Z_K, 12); h = np.vstack([np.stack([wy(z), z], 1), KEHLE[1:], [LICHT[0], LICHT[1]], MITTE]); return Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(0)


def ablage(mb, gl, M, side, x0, x1, z, tief=.300, teilung=1.04):
    """Gepäckablage: Aluminiumprofil vorn, Glasboden, Konsolen an der Wand; z = Höhe der Vorderkante."""
    ya = float(wy(z)); yv = ya - tief; tube(mb, M["alu"], np.array([[x0, side * yv, z + .012], [x1, side * yv, z + .012]]), .015, 8); bahn(mb, M["alu"], [(yv, z - .004), (yv + .034, z - .008)], x0, x1, side, von=(1.0, 0)); bahn(mb, M["alu"], [(yv, z + .006), (yv + .034, z + .002)], x0, x1, side, von=(1.0, 9)); p = np.array([[x0, side * (yv + .030), z - .001], [x1, side * (yv + .030), z - .001], [x1, side * (ya - .012), z - .024], [x0, side * (ya - .012), z - .024]])
    for n in (1.0, -1.0): gl.add(p + [0, 0, .003 * n], [(0, 1, 2, 3)], M["glas_innen"], flip_to=np.tile([0, 0, n], (4, 1)))
    k = max(2, int(round((x1 - x0) / teilung)) + 1)
    for x in np.linspace(x0 + .05, x1 - .05, k): extrude_2d(mb, M["alu"], Polygon([(yv, z + .012), (yv, z - .012), (ya + .004, z - .034), (ya + .004, z + .130), (ya - .022, z + .130), (ya - .050, z + .030)]), .016, plane_map((x - .008, 0, 0), (0, side, 0), Z_, X_))


def haken(mb, M, side, x, z):
    y = float(wy(z)); quader(mb, M["alu"], (x - .016, x + .016), (side * (y + .004), side * (y - .010)), (z - .022, z + .022), r=.004); tube(mb, M["alu"], np.array([[x, side * (y - .008), z - .004], [x, side * (y - .036), z - .014], [x, side * (y - .042), z + .010]]), .005, 5)


# ======================================================================= Böden
def rampe(mb, M, x0, x1, z0, z1, y=None, mat="boden_dunkel"):
    """Geneigter Boden von (x0, z0) nach (x1, z1)."""
    a, b = (y, y) if y else (yb(z0), yb(z1)); P = np.array([[x0, -a, z0], [x1, -b, z1], [x1, b, z1], [x0, a, z0]]); mb.add(P, [(0, 1, 2, 3)], M[mat], flip_to=np.tile([0, 0, 1.0], (4, 1)), uvs=P[:, :2] / .5)


def kante(mb, M, x, y0, y1, z, d):
    """Trittkante quer zum Wagen; d = Richtung (x) zur tieferen Seite."""
    m = (y0 + y1) / 2; b = abs(y1 - y0); add_box(mb, M["innen_kante"], (.045, b, .004), (x - d * .0205, m, z + .0018)); add_box(mb, M["innen_kante"], (.004, b, .032), (x + d * .0012, m, z - .0150))


def podeste(mb, M, x0, x1, zg, zp, yg=.330, auf=None):
    """Erhöhte Sitzpodeste beidseits des Gangs (Höhe zp) mit Gangboden zg; auf = (x, z, x_oben): Der Gang steigt als Rampe von
    der Höhe z am offenen Ende bis zg bei x_oben (Rampen an den Wagenübergängen beim FTX)."""
    a, b = sorted((x0, x1))
    if auf: xo, zo, xr = auf; xe = a if xo > xr else b; R.boden(mb, M, box(min(xe, xr), -yg, max(xe, xr), yg), zg); rampe(mb, M, xo, xr, zo, zg, yg); lauf = [(xo, zo), (xr, zg), (xe, zg)]
    else: R.boden(mb, M, box(a, -yg, b, yg), zg); lauf = [(a, zg), (b, zg)]
    for s in (1, -1): R.boden(mb, M, box(a, *sorted((s * yg, s * yb(zp)))[:1], b, sorted((s * yg, s * yb(zp)))[1]), zp); [mb.add(np.array([(p, s * yg, u), (q, s * yg, v), (q, s * yg, zp), (p, s * yg, zp)]), [(0, 1, 2, 3)], M["boden_dunkel"], flip_to=np.tile([0, -s, 0.0], (4, 1)), uvs=np.array([(p, u), (q, v), (q, zp), (p, zp)]) / .5) for (p, u), (q, v) in zip(lauf[:-1], lauf[1:])]; bahn(mb, M["alu"], [(yg - .001, zp - .020), (yg - .003, zp + .002), (yg + .022, zp + .003)], a, b, s, von=(0, zp + .5))


# ======================================================================= Türraum
SAEULE_L = 0.290                      # Länge der Türsäule im Wagen
Y_S = 1.110                           # Innenkante der Säule


def saeule(mb, sm, M, sch, side, xt, d, z0, art):
    """Graue Türsäule neben der Tür; xt = Türkante, d = Richtung (x) von der Tür weg, z0 = Boden. Mulde mit Haltestange an der
    Tür, Feld mit roter Klappe der Notentriegelung (Merkblattfoto) und darüber Notbremse oder Sprechstelle."""
    n = np.array([0, -side, 0.0]); u = np.array([side, 0, 0.0]); zo = 3.215; a = lambda q: xt + d * q
    q = Polygon([(a(.006), 1.42), (a(.006), 1.235), (a(.098), 1.235), (a(.112), Y_S), (a(SAEULE_L), Y_S), (a(SAEULE_L), 1.42)]); zs = np.append(np.arange(z0, 2.90, .30), [2.90, 3.00, 3.08, 3.15, zo]); c = np.asarray(shapely.geometry.polygon.orient(q, 1.0).exterior.coords)[:-1]
    for i in range(len(c)):
        p, r = c[i], c[(i + 1) % len(c)]
        if p[1] > 1.40 and r[1] > 1.40: continue
        f = lambda v, z: np.array([v[0], side * min(v[1], float(FL.W(z)) - .030), z]); w = np.array([r[1] - p[1], -(r[0] - p[0])]); w = w if w @ ((p + r) / 2 - np.array([a(.16), 1.30])) > 0 else -w
        for z1, z2 in zip(zs[:-1], zs[1:]): P = np.array([f(p, z1), f(r, z1), f(r, z2), f(p, z2)]); mb.add(P, [(0, 1, 2, 3)], M["saeule"], flip_to=np.tile([w[0], side * w[1], 0.0], (4, 1)))
    b = [(a(.050), side * 1.232, z0 + .72), (a(.050), side * 1.165, z0 + .72), (a(.050), side * 1.165, z0 + 1.92), (a(.050), side * 1.232, z0 + 1.92)]; tube(mb, M["stange"], bau.fillet_path(b, .045, 4), .0160, 10); m = a(.200); o = lambda z, h=0.0, v=0.0: np.array([m + d * v, side * Y_S, z]) + n * h
    B = np.column_stack([u, Z_, n]); add_box(mb, M["fuge"], (.150, .0012, .0012), o(z0 + .300, .0004), rot=B); add_lathe(mb, M["schraube"], [(0.0, .004), (.010, .003), (.012, 0.0)], 12, mat4(bau.frame_from_axis(n), o(z0 + .92, 0)), smooth=False)          # Vierkantschloss
    if art == "not":          # rote Klappe der Notentriegelung mit Rahmen, darüber Notbremsgriff
        nottuer(mb, M, B, o, z0 + 1.255); add_box(mb, M["rot_notruf"], (.098, .150, .030), o(z0 + 1.560, .015), r=.010, seg=2, rot=B); add_box(mb, M["innen_schwarz"], (.066, .044, .004), o(z0 + 1.522, .0302), rot=B); tube(mb, M["griff_rot"], bau.fillet_path([o(z0 + 1.545, .028, -.030), o(z0 + 1.518, .046, -.030), o(z0 + 1.518, .046, .030), o(z0 + 1.545, .028, .030)], .012, 3), .0065, 6); add_box(mb, M["weiss"], (.070, .020, .001), o(z0 + 1.603, .0305), rot=B)
        [sch.innen(sm, k, (a(SAEULE_L) + d * .0010, side * (Y_S + .070), z0 + h), (0, d, 0), Z_, (d, 0, 0), .95) for k, h in (("text_notbremse", 1.560), ("text_nottuer", 1.290))]
    else: sch.innen(sm, "sprechstelle", o(z0 + 1.360, .0070), u, Z_, n, 1.0); add_box(mb, M["innen_grau"], (.094, .162, .006), o(z0 + 1.360, .0030), rot=B); T_ = mat4(bau.frame_from_axis(n), o(z0 + 1.318, .007)); add_lathe(mb, M["gruen"], [(.011, .006), (.019, .006), (.022, 0.0)], 14, T_); add_lathe(mb, M["schraube"], [(0.0, .008), (.010, .007), (.011, .004)], 12, T_)


def nottuer(mb, M, B, o, z):
    """Rote Klappe der Türnotentriegelung: Rahmen mit vier Schrauben, tiefe Mulde oben, Klappe (Merkblatt 442, Foto innen)."""
    w, h = .115, .230; ra = rrect(-w / 2, -h / 2, w / 2, h / 2, .010, 3); mu = rrect(-w / 2 + .016, -h / 2 + .022, w / 2 - .016, h / 2 - .018, .008, 2); u, n = B[:, 0], B[:, 2]; ur = o(z); extrude_2d(mb, M["griff_rot"], ra.difference(mu), .010, plane_map(ur, u, Z_, n)); extrude_2d(mb, M["griff_rot"], mu, .0012, plane_map(ur, u, Z_, n))
    add_box(mb, M["griff_rot"], (w - .042, h - .092, .012), ur + n * .0085 - Z_ * .024, r=.003, seg=1, rot=B); add_box(mb, M["rot_notruf"], (w - .036, .038, .004), ur + n * .0022 + Z_ * .070, rot=B)
    for a in (-1, 1):
        for b in (-1, 1): add_lathe(mb, M["schraube"], [(0.0, .0020), (.0045, .0016), (.0055, 0.0)], 8, mat4(bau.frame_from_axis(n), ur + u * a * (w / 2 - .009) + Z_ * b * (h / 2 - .010) + n * .010), smooth=False)
        cylinder(mb, M["weiss"], ur + u * a * (w / 2 - .020) - Z_ * (h / 2 - .031) + n * .004, ur + u * a * (w / 2 - .020) - Z_ * (h / 2 - .031) + n * .017, .005, 8)


def tuerkopf(mb, li, M, side, x0, x1, tuer):
    """Abgesenkter Türantriebskasten zwischen den Säulen mit Türsignal, Lautsprecher und Blende."""
    x0, x1 = x0 + .006, x1 - .006; p = FL.glatt([(1.285, 3.030), (1.080, 3.030), (1.035, 3.040), (1.005, 3.075), (.975, 3.200), (.952, 3.292)], 3); flaeche_glatt(mb, M["innen_wand"], p, x0, x1, side, (0, 1.4)); k = Polygon([tuple(q) for q in p] + [(.952, 3.32), (1.218, 3.32), (1.250, 3.20)]).buffer(0); k = k if side > 0 else shapely.affinity.scale(k, -1, 1, origin=(0, 0)); ebene_x(mb, M["innen_wand"], k, x0, -1); ebene_x(mb, M["innen_wand"], k, x1, 1); xm = (tuer[0] + tuer[1]) / 2
    v = np.array([(1.075, 3.028), (1.034, 3.0385), (1.0035, 3.074), (.9735, 3.199), (.951, 3.290)]); [bahn(mb, M["innen_fuge"], v, xm + s * .42 - .0015, xm + s * .42 + .0015, side, von=(0, 1.4)) for s in (-1, 1)]
    A = mat4(np.column_stack([X_, -Y_, -Z_]), (xm - .30, side * 1.160, 3.030)); add_lathe(mb, M["griff_rot"], [(.030, .010), (.046, .008), (.052, 0.0)], 18, A); add_lathe(li, M["licht_tuersignal"], [(0.0, .013), (.020, .013), (.030, .010)], 18, A); ebene_z(mb, M["lochblech"], box(xm + .20, side * 1.160 - .035, xm + .34, side * 1.160 + .035), 3.0295, -1, .05)


def schwelle(mb, M, side, c, z):
    """Boden bis an die Tür: Aluminiumschwelle mit gelber Kante."""
    y = float(FL.W(z)) - .075; add_box(mb, M["alu"], (1.40, .070, .006), (c, side * (y - .030), z + .001)); add_box(mb, M["gelb"], (1.40, .040, .004), (c, side * (y - .088), z + .002)); senkrecht(mb, M["alu"], [(c - .72, side * (y + .004)), (c + .72, side * (y + .004))], z - .06, z + .003, (c, side * 9))


# ======================================================================= Trennwände, Stangen, Schränke
def _querschnitt(side, ya, z0, z1, rand=.004, n=8):
    """Fläche quer zum Wagen zwischen |y| = ya und der gewölbten Wand (y, z)."""
    z = np.linspace(z0, min(z1, Z_K), n); p = [(ya, z0)] + [(float(wy(q)) - rand, float(q)) for q in z]
    if z1 > Z_K: k = KEHLE[(KEHLE[:, 1] < z1) & (KEHLE[:, 0] > ya)]; p += [(a - rand, b) for a, b in k]
    g = Polygon(p + [(max(ya, 0), min(z1, p[-1][1] if z1 > Z_K else z1))]).buffer(0); return g if side > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))


def trennwand(mb, gl, M, x, side, ya, z0, zb, z1, stange=True, dick=.028, zboden=None):
    """Brüstung (z0 bis zb) mit Glasscheibe darüber (bis z1) und Haltestange am Gang bis zur Decke."""
    if zb > z0: extrude_2d(mb, M["innen_wand"], _querschnitt(side, ya + .012, z0, zb), dick, plane_map((x - dick / 2, 0, 0), Y_, Z_, X_)); add_box(mb, M["alu"], (dick + .006, float(wy(zb)) - ya - .012, .012), (x, side * (float(wy(zb)) + ya + .012) / 2, zb + .004), r=.003, seg=1)
    if z1 > zb:
        g = _querschnitt(side, ya + .030, zb + .008, z1)
        for n in (1, -1): ebene_x(gl, M["glas_innen"], g, x + n * .004, n)
    if stange: stange_senkrecht(mb, M, x, side * ya, z0 if zboden is None else zboden); [quader(mb, M["alu"], (x - .014, x + .014), (side * (ya + .006), side * (ya + .060)), (z - .018, z + .018), r=.004) for z in ((zb + z1) / 2 + .25, zb + .12)]


def stange_senkrecht(mb, M, x, y, z0, z1=None, r=.0165):
    z1 = float(np.interp(abs(y), [q[0] for q in MITTE[::-1]] + [LICHT[1][0], LICHT[0][0]], [q[1] for q in MITTE[::-1]] + [LICHT[1][1], LICHT[0][1]])) if z1 is None else z1; tube(mb, M["stange"], np.array([[x, y, z0], [x, y, z1 + .004]]), r, 10)
    for z, s in ((z0, 1), (z1, -1)): add_lathe(mb, M["stange"], [(r, .014), (.032, .010), (.034, 0.0)], 14, mat4(np.column_stack([X_, s * Y_, s * Z_]), (x, y, z)))


def schrank(mb, M, x0, x1, side, ya, z0, z1, d, klappe=True, papier=False):
    """Schrank an der Seitenwand zwischen Gang (|y| = ya) und Wand; d = Richtung (x) der Vorderseite."""
    a, b = sorted((x0, x1)); extrude_2d(mb, M["innen_wand"], _querschnitt(side, ya, z0, z1, .002), b - a, plane_map((a, 0, 0), Y_, Z_, X_)); xf = b if d > 0 else a; add_box(mb, M["innen_grau"], (b - a + .010, float(wy(z1)) - ya + .004, .022), ((a + b) / 2, side * (float(wy(z1)) + ya) / 2, z1 + .009), r=.004, seg=1)
    g = box(*sorted((side * (ya + .040), side * (float(wy(z0)) - .06)))[:1], z0 + .10, sorted((side * (ya + .040), side * (float(wy(z0)) - .06)))[1], z1 - .06)
    if klappe: ebene_x(mb, M["fuge"], g.difference(g.buffer(-.004)), xf + d * .0008, d); [add_lathe(mb, M["schraube"], [(0.0, .003), (.009, .0025), (.011, 0.0)], 10, mat4(bau.frame_from_axis((d, 0, 0)), (xf, side * (ya + .075), z)), smooth=False) for z in (z0 + .30, z1 - .20)]
    if papier: ym = side * (ya + (float(wy(z0)) - ya) * .45); zt = z1 - .20; ebene_x(mb, M["innen_dunkel"], rrect(ym - .13, zt - .060, ym + .13, zt + .035, .012, 3), xf + d * .0012, d); platte_x(mb, M["edelstahl"], box(ym - .14, zt + .036, ym + .14, zt + .046), xf, d * .014)


def laufschrift(mb, zv, M, sch, x, y, z, d, b=.98):
    """Einzeilige Laufschriftanzeige mit Bernsteinpunkten; zeigt das Zugziel der Seitenanzeige."""
    import beschriftung442 as BH
    h = b * BH.SEITE[1] / BH.SEITE[0]; add_box(mb, M["monitor"], (.050, b + .060, h + .036), (x, y, z), r=.008, seg=1); sch.flach(zv, None, (x + d * .0262, y, z), (0, d, 0), Z_, (d, 0, 0), b, h, sch.ziel, sch._zielfeld(BH.FELD_SEITE))


# ======================================================================= Wagenende
def endwand(mb, zv, sm, M, sch, x, d, z0, zg):
    """Wand am Übergang mit offenem Durchgang (Portal), grauem Rahmen und Laufschrift; d = Richtung in den Raum, zg = Gangboden."""
    from wagen442 import PORTAL
    b, zu, zo = PORTAL; tor = rrect(-b, zu - .3, b, zo, .14, 5); voll = deckenumriss(unten=z0); ebene_x(mb, M["innen_wand"], voll.difference(tor), x, d); ra = tor.buffer(.035, join_style=1).difference(tor).intersection(box(-9, zg, 9, 9)); platte_x(mb, M["saeule"], ra, x, d * .016); extrude_2d(mb, M["saeule"], tor.buffer(.0015).difference(tor).intersection(box(-9, zg, 9, 9)), .110, plane_map((x, 0, 0), Y_, Z_, X_ * -d)); laufschrift(mb, zv, M, sch, x + d * .026, 0, 3.130, d)
    for s in (1, -1): tube(mb, M["stange"], bau.fillet_path([(x, s * (b + .090), zg + .75), (x + d * .055, s * (b + .090), zg + .75), (x + d * .055, s * (b + .090), zg + 1.45), (x, s * (b + .090), zg + 1.45)], .035, 3), .0140, 8)
