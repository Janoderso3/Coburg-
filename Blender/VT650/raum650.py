"""Bausteine für den Fahrgastraum des VT 650: Seitenwände mit den weißen schrägen Fensterpfosten, Klappflügel, Rollos, dreiteilige
Decke mit Lochblech, Lichtbändern und cremefarbenem Gewölbe, Türschränke und Türköpfe, Windfänge mit schrägen Haltestangen, Stufen.

Wagenkoordinaten (x, y, z), side = +1 (y > 0) oder -1; Querprofile sind Folgen (|y|, z). Höhen und Breiten der Decke, der Leuchten,
Pfosten, Anzeigen und Windfänge sind aus den Innenfotos der OWS Weiden zurückgerechnet, Lagen im Grundriss aus dem Stadler-Datenblatt."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

import flaechen650 as FL
import bau
import masse650 as MA
import wagen650 as WA
import beschriftung650 as BE
import raumhc as R
from bau import add_box, add_lathe, tube, cylinder, mat4, rrect, plane_map, extrude_2d, fillet_path
from raumhc import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, platte_y, senkrecht, bogenwand, saeulenkoerper
from flaechen650 import laibung
from sitze612 import gitter
from wagen import region

T = 0.0965                            # Verkleidung hinter der Außenhaut (Vorderkante der weißen Pfosten)
Y_W = MA.B - T                        # halbe Innenbreite 1,355 m
KEIN = np.array([])
X_M, X_S, X_E = 4.770, 6.308, 6.540   # Ende des Mittelteils, Schrank am Aufstieg, Beginn des Hochflurs
X_FW = MA.X_FSTWAND                   # Rückwand des Führerstands


def sp(g, side): return g if side > 0 else shapely.affinity.scale(g, -1, 1, origin=(0, 0))          # Form (y, z) auf die andere Seite spiegeln


# ======================================================================= Decke
class Decke:
    """Querschnitt ab der Wandoberkante: Randleiste, Lochblech, Leuchte, Profil, Gewölbe, Mitte (|y|, z)."""

    def __init__(self, rand, loch, profil, gewoelbe, mitte): self.rand, self.loch, self.profil, self.gew, self.mitte = (np.array(q, float) for q in (rand, loch, profil, gewoelbe, mitte)); self.linie = np.vstack([self.rand, self.loch[1:], self.profil, self.gew[1:], self.mitte[1:]])

    def z(self, y): l = self.linie[::-1]; return float(np.interp(abs(y), l[:, 0], l[:, 1]))

    def umriss(self, unten=0.5, rand=0.0): l = self.linie; h = np.vstack([[l[0, 0], unten], l]); return Polygon(np.vstack([h, h[::-1] * [-1, 1]])).buffer(-rand if rand else 0)


_gl = lambda p, n=3: FL.glatt(p, n)
MITTE = Decke([(Y_W, 2.492), (1.225, 2.520)], [(1.225, 2.520), (.960, 2.556)], [(.778, 2.537), (.766, 2.543), (.762, 2.585)], _gl([(.762, 2.585), (.735, 2.657), (.685, 2.735), (.610, 2.806), (.510, 2.860), (.400, 2.886)]), [(.400, 2.886), (0, 2.892)])
ENDE = Decke([(Y_W, 2.655), (1.225, 2.683)], [(1.225, 2.683), (.960, 2.722)], [(.778, 2.704), (.766, 2.710), (.762, 2.752)], _gl([(.762, 2.752), (.742, 2.830), (.702, 2.918), (.630, 3.018), (.530, 3.112), (.400, 3.190)]), [(.400, 3.190), (0, 3.212)])
TUER = Decke([(Y_W, 2.735), (1.150, 2.745)], [(1.150, 2.745), (.960, 2.764)], [(.778, 2.772), (.766, 2.778), (.762, 2.820)], _gl([(.762, 2.820), (.742, 2.885), (.700, 2.962), (.630, 3.045), (.530, 3.125), (.400, 3.190)]), [(.400, 3.190), (0, 3.212)])


def glatt_bahn(mb, mat, prof, x0, x1, side, von=(0.0, 1.8)):
    """Längsbahn über ein glattes Querprofil mit weichen Normalen, sichtbar vom Punkt von = (|y|, z) aus."""
    p = np.asarray(prof, float); t = np.gradient(p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); v = np.asarray(von, float) - p; n = np.where((np.einsum("ij,ij->i", n, v) < 0)[:, None], -n, n); m = len(p)
    P = np.array([[x, side * a, b] for x in (x0, x1) for a, b in p]); N = np.array([[0, side * a, b] for _ in (0, 1) for a, b in n]); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], mat, normals=N, flip_to=N)


class Gewoelbe:
    """Gewölbter Teil der Decke als Karte (x, s); s = Bogenlänge ab dem Leuchtenprofil."""

    def __init__(self, D, side): self.p, self.side = D.gew, side; self.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))]); t = np.gradient(self.p, axis=0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); self.n = np.where((n @ [0, 1.0] > 0)[:, None], -n, n); self.L = self.s[-1]

    def _i(self, s, q): return np.stack([np.interp(s, self.s, q[:, 0]) * self.side, np.interp(s, self.s, q[:, 1])], -1)

    def surface(self, x, s): x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float)); q = self._i(s, self.p); return np.stack([x, q[..., 0], q[..., 1]], -1)

    def normal(self, x, s): x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float)); q = self._i(s, self.n); return np.stack([0 * x, q[..., 0], q[..., 1]], -1)

    def place(self, x, s, off=0.0): return self.surface(x, s) + self.normal(x, s) * off


def gewoelbe(mb, M, D, x0, x1, side, falten=()):
    """Cremefarbenes Gewölbe mit schrägen Falten (Foto OWS): an der senkrechten Kante x 35 mm vertieft, nach 0,2 bis 0,33 m wieder bündig.
    Die Spitze zeigt auf der Seite y < 0 nach -x, auf der anderen nach +x (drehsymmetrisch)."""
    G = Gewoelbe(D, side); f = box(x0, 0, x1, G.L); d = side; mat = M["innen_decke"]; loch = []; H = .265; S = np.unique(np.concatenate([[0, .030, .046, H], G.s[(G.s > 1e-6) & (G.s < H - 1e-6)]])); n = len(S); tief = .035 * np.interp(S, [0, .046, H], [1, 1, 0])
    for x in falten:
        xk, xs = np.interp(S, [0, .030, .046, H], [x, x, x + d * .012, x + d * .330]), np.interp(S, [0, H], [x + d * .190, x + d * .330]); loch.append(Polygon(np.vstack([np.column_stack([xk, S]), np.column_stack([xs, S])[-2::-1]])).buffer(0)); O, U, W_ = G.place(xk, S), G.place(xk, S, -tief[:, None]), G.place(xs, S); Q = [(i, i + 1, n + i + 1, n + i) for i in range(n - 2)] + [(n - 2, n - 1, 2 * n - 2)]
        l = W_ - U; q = np.gradient((U + W_) / 2, axis=0); N = np.cross(l, q); N[-1] = N[-2]; N /= np.linalg.norm(N, axis=1, keepdims=True); nk = G.normal(xk, S); N *= np.where((N * nk).sum(1) < 0, -1.0, 1.0)[:, None]
        mb.add(np.vstack([U, W_]), Q, mat, normals=np.vstack([N, N]), flip_to=np.vstack([nk, nk])); mb.add(np.vstack([O, U]), Q, mat, flip_to=np.tile([float(d), 0, 0], (2 * n, 1)))
    region(mb, G, f.difference(unary_union(loch)) if loch else f, mat, KEIN, G.s[1:-1])
    if loch: region(mb, G, unary_union([box(*sorted((x - d * .03, x + d * .37))[:1], 0, sorted((x - d * .03, x + d * .37))[1], H + .02) for x in falten]).intersection(f), M["innen_fuge"], KEIN, G.s[1:-1], off=-.042)          # dunkler Grund hinter den Falten


def leuchtband(mb, li, M, D, x0, x1, side, lampen):
    """Durchlaufender, nach unten gewölbter Streifen: Prismenscheiben der Leuchten, dazwischen blanke graue Stücke (Foto OWS)."""
    a, b = D.loch[-1], D.profil[0]; t = np.linspace(0, 1, 8)[:, None]; q = a + (b - a) * t; q[:, 1] -= .034 * (1 - (2 * t[:, 0] - 1) ** 2); l = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); l /= l[-1]
    def stueck(m, mat, xa, xb, uv): G = np.array([np.column_stack([np.full(8, x), side * q[:, 0], q[:, 1]]) for x in (xa, xb)]); N = np.cross(G[1, 3] - G[0, 3], G[0, 4] - G[0, 3]); gitter(m, G, mat, np.array([np.column_stack([np.full(8, (x - xa) / .060), l]) for x in (xa, xb)]) if uv else None, (False, False), -1.0 if N[2] > 0 else 1.0)
    for xa, xb in lampen: stueck(li, M["innenlicht"], xa, xb, True)
    kappe = Polygon(np.column_stack([side * q[:, 0], q[:, 1]])); [ebene_x(mb, M["leuchte_stueck"], kappe, x, n) for x, n in ((x0 + .002, -1), (x1 - .002, 1))]
    k = [x0] + [x for q_ in lampen for x in q_] + [x1]; [stueck(mb, M["leuchte_stueck"], xa + .002, xb - .002, False) for xa, xb in zip(k[::2], k[1::2]) if xb - xa > .02]


def haken(mb, M, side, x, D, n=3):
    """Drei Kleiderhaken aus hellem Kunststoff an der Randleiste über einem Fensterpfosten."""
    y, z = D.rand[0]; p = lambda a, b: (side * (y - a), z + b)
    for i in range(n): X = x + (i - (n - 1) / 2) * .036; quader(mb, M["leuchte_rahmen"], (X - .012, X + .012), (side * (y - .030), side * (y - .110)), (z + .002, z + .010)); tube(mb, M["leuchte_rahmen"], np.array([(X, *p(.045, .006)), (X, *p(.034, -.016)), (X, *p(.046, -.030)), (X, *p(.062, -.020))]), .0055, 5)


def decke(mb, li, M, D, x0, x1, side, lampen, falten=(), haken_=()):
    """Eine Deckenhälfte vom Fensterband bis zum Gewölbe; lampen = [(x0, x1), …]."""
    c = (.6, 1.6); r, l, p = D.rand, D.loch, D.profil; bahn(mb, M["innen_wand"], [r[0], r[0] + [-.004, .010], r[1] + [.004, -.004], r[1]], x0, x1, side, von=c); bahn(mb, M["lochdecke"], l, x0, x1, side, von=c, uv=.088); leuchtband(mb, li, M, D, x0, x1, side, lampen); bahn(mb, M["leuchte_rahmen"], p, x0, x1, side, von=(0, 2.4)); gewoelbe(mb, M, D, x0, x1, side, falten)
    for a, b in list(zip([q[1] for q in lampen[:-1]], [q[0] for q in lampen[1:]])):          # Stoß im Lochblech mit Riegel
        x = b if side * (a + b) < 0 else a; bahn(mb, M["innen_fuge"], l - [0, .0012], x - .0018, x + .0018, side, von=c)
        for f in (.52, .06): q = l[0] * (1 - f) + l[1] * f; quader(mb, M["innen_wand"], (x - .055, x + .055), (side * (q[0] - .010), side * (q[0] + .010)), (q[1] - .010, q[1] - .001), r=.003)
    for x in haken_: haken(mb, M, side, x, D)


def klappen(mb, M, D, x0, x1, teilung):
    """Deckenmitte: gelochte Klappen mit glattem Rand, schwarze Fugen, je zwei Vorreiber; teilung = Lagen der Fugen."""
    g, h = D.mitte; xs = [x0] + sorted(x for x in teilung if x0 + .1 < x < x1 - .1) + [x1]; c = (0, 1.6)
    for s in (1, -1): bahn(mb, M["innen_schwarz"], [g + [.028, .004], h + [0, .004]], x0, x1, s, von=c)
    for a, b in zip(xs[:-1], xs[1:]):
        a, b = a + .003, b - .003
        for s in (1, -1): e = (h - g) / np.linalg.norm(h - g); i = g + e * .035; bahn(mb, M["klappe"], [g + e * .004, i], a, b, s, von=c); bahn(mb, M["innen_beige"], [i, h], a + .035, b - .035, s, von=c, uv=.075); [bahn(mb, M["klappe"], [i, h], *q, s, von=c) for q in ((a, a + .035), (b - .035, b))]
        if b - a > .5: [add_lathe(mb, M["schraube"], [(0, .003), (.012, .0025), (.014, 0.0)], 12, mat4(np.column_stack([X_, -Y_, -Z_]), (x, -.372, D.z(.372) - .0005))) for x in (a + .16, b - .16)]


def absatz(mb, mat, A, B, x, n, unten=2.2):
    """Senkrechte Fläche zwischen zwei Deckenprofilen: überall dort, wo A höher ist als B, sichtbar von der Seite n."""
    ebene_x(mb, mat, A.umriss(unten).difference(B.umriss(unten).buffer(.0005)).buffer(-.0005).buffer(.0005), x, n)


# ======================================================================= Seitenwände
def felder(side, ende=False):
    """Glasfelder (x, z) des Mittelteils bzw. des Wagenendes bei +x."""
    return WA.fenster_ende(1) if ende else WA.fenster_mitte()


def seitenwand(mb, M, side, x0, x1, z0, z1, F):
    """Verkleidung mit Fensteröffnungen, die bis an die Randleiste der Decke reichen; zwischen den Öffnungen bleiben die weißen schrägen
    Pfosten stehen. Über dem Glas ein schwarzer Streifen wie beim Vorbild."""
    S = WA.S_[side]; g = box(x0, z0, x1, z1); Q = [unary_union([p, shapely.affinity.translate(p, 0, z1 - p.bounds[3])]).convex_hull for p in F]; ebene_y(mb, M["innen_wand"], g.difference(unary_union(Q)) if Q else g, side * Y_W, -side)
    for p, q in zip(F, Q): laibung(mb, S, q, T - .054, M["innen_wand"], step=.5, off0=-.054); region(mb, S, q.difference(p.buffer(-.002)), M["fenster_gummi"], KEIN, KEIN, off=-.0545, innen=True)
    return F


def heizkanal(mb, M, side, x0, x1, z0):
    """Schmaler Heizkanal am Boden: Sockelprofil mit geschlitzter Oberseite."""
    h = lambda *p: [(Y_W - a, z0 + b) for a, b in p]; bahn(mb, M["innen_unten"], h((0, .235), (.060, .215)), x0, x1, side, von=(.3, z0 + 1)); bahn(mb, M["heizung"], h((.060, .215), (.072, .130)), x0, x1, side, von=(.3, z0 + .5), uv=.085); bahn(mb, M["innen_unten"], h((.072, .130), (.072, .050)), x0, x1, side, von=(.3, z0 + .1)); bahn(mb, M["sockel"], h((.072, .050), (.060, .046), (.060, 0)), x0, x1, side, von=(.3, z0 + .03))
    for x, n in ((x0, -1), (x1, 1)): ebene_x(mb, M["innen_unten"], sp(Polygon([(Y_W, z0), (Y_W, z0 + .235), (Y_W - .060, z0 + .215), (Y_W - .072, z0 + .130), (Y_W - .072, z0)]), side), x, n)


def klappfenster(mb, M, side, p, zu, zo):
    """Klappflügel von innen: schwarzer Rahmen, darunter die breite doppelte Griffleiste (Foto OWS)."""
    y = MA.B - .058; oben = p.intersection(box(-99, zu + .030, 99, 99)); fl = p.buffer(-.030, join_style=2).intersection(box(-99, zu + .066, 99, zo - .004)); platte_y(mb, M["fenster_gummi"], oben.difference(fl), side * y, -side * .022); kante = lambda z: sorted(q[0] for q in np.asarray(p.intersection(box(-99, z, 99, z + .002)).exterior.coords)); k = kante(zu + .02); xa, xb = k[0] + .004, k[-1] - .004; m = (xa + xb) / 2
    prof = [(y + .002, .068), (y - .034, .068), (y - .046, .062), (y - .047, .048), (y - .036, .043), (y - .036, .022), (y - .052, .016), (y - .060, .006), (y - .061, -.010), (y - .050, -.020), (y + .002, -.020)]; extrude_2d(mb, M["fenster_gummi"], sp(Polygon([(u, zu + v) for u, v in prof]), side), xb - xa, plane_map((xa, 0, 0), Y_, Z_, X_))
    for e in (-1, 1): quader(mb, M["innen_schwarz"], (m + e * (xb - xa) * .36 - .032, m + e * (xb - xa) * .36 + .032), (side * (y - .022), side * (y - .044)), (zo - .046, zo - .020), r=.004)


def anzeigekasten(mb, M, side, x, zo, l=.720):
    """Rückseite der Seitenanzeige: schwarz glänzender Kasten über die ganze Fensterbreite, Stirnplatten mit vier Schrauben (Foto OWS)."""
    y0, y1 = 1.270, 1.386; zu = zo - .176; q = [(y1, zo), (y0 + .006, zo), (y0, zo - .020), (y0 + .006, zu + .006), (y0 + .014, zu), (y1, zu)]; extrude_2d(mb, M["monitor"], sp(Polygon(q), side), 2 * l - .020, plane_map((x - l + .010, 0, 0), Y_, Z_, X_)); quader(mb, M["alu"], (x - l + .010, x + l - .010), (side * (y0 - .002), side * (y0 + .010)), (zu - .004, zu + .008), r=.002)
    for e in (-1, 1):
        platte_x(mb, M["innen_schwarz"], sp(box(y0 - .008, zu - .008, y1, zo + .002), side), x + e * (l - .010), e * .010); c = np.array([(y0 + y1) / 2 - .012, (zu + zo) / 2])
        for u, v in ((0, .052), (0, -.052), (.050, 0), (-.046, 0)): add_lathe(mb, M["schraube"], [(0, .005), (.006, .004), (.008, 0.0)], 10, mat4(bau.frame_from_axis((e, 0, 0)), (x + e * l, side * (c[0] + u), c[1] + v)))


# ======================================================================= Türraum
def tuerkopf(mb, li, M, side, x0, x1, xt):
    """Decke über der Tür: Kasten des Türantriebs mit Türsignal und Lautsprecher, Leuchte, Gewölbe. xt = Türmitte."""
    D = TUER; decke(mb, li, M, D, x0, x1, side, [(xt - .60, xt + .60)]); R_ = np.column_stack([X_, -Y_, -Z_]); z = 2.7395; T_ = mat4(R_, (xt, side * 1.240, z)); add_lathe(mb, M["leuchte_rahmen"], [(.030, .012), (.048, .009), (.056, 0.0)], 18, T_); add_lathe(li, M["licht_tuersignal"], [(0, .016), (.018, .015), (.030, .012)], 18, T_)
    T_ = mat4(R_, (xt - .46, side * 1.240, z)); add_lathe(mb, M["leuchte_rahmen"], [(.050, .0035), (.056, .0030), (.058, 0.0)], 18, T_, smooth=False); ebene_z(mb, M["lochblech"], Polygon([(xt - .46 + .050 * math.cos(t), side * 1.240 + .050 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 19)[:-1]]), z - .0030, -1, .05)


def tuerschrank(mb, sm, M, sch, side, xa, xb, z0, z1, n, art="", y0=1.105):
    """Schrank neben der Tür zwischen |y| = y0 und Wand; n = Blickrichtung (x) zur Tür. art: 'brems' (Notbremse am Gang, Feuerlöscher-
    zeichen), 'nottuer' (Notentriegelung), '' (glatt). Haltestange an der Türkante."""
    g = Polygon([(xa, Y_W + .040), (xa, y0 + .030), (xa + .030, y0), (xb - .030, y0), (xb, y0 + .030), (xb, Y_W + .040)]); g = bau.smooth_poly(list(g.exterior.coords)[:-1], .012, 2) if False else g; saeulenkoerper(mb, M["innen_wand"], R.gespiegelt(g, side), z0 + .080, z1, caps=False); saeulenkoerper(mb, M["sockel"], R.gespiegelt(g.buffer(.001, join_style=2), side), z0, z0 + .080, caps=True); xt = xb if n > 0 else xa; ym = (y0 + Y_W) / 2 + .010; F = lambda a, b, c, e: box(min(side * (ym + a), side * (ym + b)), c, max(side * (ym + a), side * (ym + b)), e); u, nn = np.array([0, n, 0.0]), np.array([n, 0, 0.0]); at = lambda q, z, o=0.0: np.array([xt + n * o, side * (ym + q), z])
    p = [(xt - n * .055, side * (y0 + .004), z0 + .600), (xt - n * .010, side * (y0 - .040), z0 + .600), (xt - n * .010, side * (y0 - .040), z0 + 1.850), (xt - n * .055, side * (y0 + .004), z0 + 1.850)]; tube(mb, M["stange"], fillet_path(p, .030, 3), .0150, 10); [cylinder(mb, M["klemme"], (xt - n * .010, side * (y0 - .040), z0 + a), (xt - n * .010, side * (y0 - .040), z0 + b), .0195, 14) for a, b in ((1.000, 1.140),)]
    if art == "brems":          # Notbremse an der Gangseite
        z = z0 + 1.915; x = (xa + xb) / 2; yy = side * y0; quader(mb, M["hammer_rot"], (x - .045, x + .045), (yy, yy - side * .020), (z - .070, z + .070), r=.006); quader(mb, M["gelb"], (x - .046, x + .046), (yy, yy - side * .016), (z - .088, z - .071), r=.003); tube(mb, M["rot_notruf"], fillet_path([(x - .028, yy - side * .018, z + .010), (x - .028, yy - side * .046, z - .026), (x + .028, yy - side * .046, z - .026), (x + .028, yy - side * .018, z + .010)], .012, 2), .0065, 6); s = -side; sch.innen(sm, "text_notbremse", (x, yy - side * .0015, z - .165), (side, 0, 0), Z_, (0, s, 0), .85)
    if art == "nottuer":
        platte_x(mb, M["griff_rot"], F(-.052, .052, z0 + 1.590, z0 + 1.790), xt, n * .012); ebene_x(mb, M["rot_notruf"], F(-.034, .034, z0 + 1.612, z0 + 1.735), xt + n * .0125, n); quader(mb, M["rot_notruf"], (xt + n * .012, xt + n * .034), (side * (ym - .036), side * (ym + .036)), (z0 + 1.735, z0 + 1.768), r=.008); sch.innen(sm, "text_nottuer", at(0, z0 + 1.500, .0012), u, Z_, nn, .95)
    if art == "loescher":
        platte_x(mb, M["innen_grau"], F(-.085, .085, z0 + .300, z0 + .900).buffer(-.02).buffer(.02, quad_segs=3), xt, n * .004); platte_x(mb, M["griff_rot"], F(-.070, .070, z0 + .315, z0 + .885).buffer(-.02).buffer(.02, quad_segs=3), xt + n * .004, n * .002); sch.innen(sm, "loescher", at(0, z0 + 1.000, .0012), u, Z_, nn, 1.2)
    sch.innen(sm, "tuer", at(0, z0 + 1.320, .0012), u, Z_, nn, .80)


def windfang(mb, gl, M, D, side, y_gang, x, z0=MA.Z_NF, zb=1.660, rahmen=True, y1=1.105, z1=2.742):
    """Trennwand am Aufstieg: unten geschlossene Platte, darüber Glas mit gelbgrünem Druckrahmen, am Gang die schräge Edelstahlstange bis
    zur Decke D mit gelbgrünen Klemmen (Foto OWS). y_gang = |y| der Stange unten."""
    k = .400; ys = lambda z: y_gang + max(z - zb, 0) * k; z_dach = D.z(y_gang)
    for _ in range(12): z_dach = D.z(ys(z_dach))
    platte_x(mb, M["innen_wand"], sp(box(y_gang + .020, z0, y1 + .010, zb), side), x - .012, .024); quader(mb, M["alu"], (x - .016, x + .016), (side * (y_gang + .020), side * y1), (zb - .004, zb + .018), r=.004); g = Polygon([(ys(zb) + .045, zb + .012), (ys(z1) + .045, z1), (y1 + .006, z1), (y1 + .006, zb + .012)])
    for e in (1, -1): ebene_x(gl, M["glas_innen"], sp(g, side), x + e * .004, e)
    if rahmen:
        r = rrect(.560, 2.270, 1.060, 2.732, .030, 4).intersection(g.buffer(-.012)); r = r.difference(r.buffer(-.066, join_style=1)); [ebene_x(mb, M["glas_streifen"], sp(r, side), x + e * .0052, e) for e in (1, -1)]
    p = [(x, side * y_gang, z0 + .010), (x, side * y_gang, zb), (x, side * ys(z_dach), z_dach)]; tube(mb, M["stange"], fillet_path(p, .120, 5), .0175, 12); add_lathe(mb, M["stange"], [(.0175, .014), (.036, .010), (.038, 0.0)], 14, mat4(np.eye(3), (x, side * y_gang, z0)))
    for z in (zb + .100, 2.090, 2.600):
        if z < z1 - .05: y = ys(z); quader(mb, M["klemme"], (x - .013, x + .013), (side * (y + .010), side * (y + .110)), (z - .020, z + .020), r=.007); cylinder(mb, M["klemme"], (x, side * ys(z - .034), z - .034), (x, side * ys(z + .034), z + .034), .0235, 14)


def stufen(mb, M, y0, y1, ya, yb):
    """Aufstieg am Ende bei +x: Trittstufe über die ganze Öffnung (ya…yb), zweite Stufe im Gang (y0…y1); gelbgrüne Kanten."""
    z = [MA.Z_NF] + [q[1] for q in MA.STUFEN]; x = [q[0] for q in MA.STUFEN]; s = M["sockel"]
    for i, (a, b) in enumerate(((ya, yb), (y0, y1), (y0, y1))): ebene_x(mb, s, box(a, z[i], b, z[i + 1]), x[i], -1); ebene_x(mb, M["stufe"], box(a, z[i + 1] - .030, b, z[i + 1]), x[i] - .0012, -1); ebene_z(mb, M["stufe"], box(x[i], a, x[i] + .040, b), z[i + 1] + .0012, 1)
    R.boden(mb, M, box(x[0], ya, x[1], yb), z[1]); R.boden(mb, M, box(x[1], y0, x[2], y1), z[2])
    for y, n in ((ya, -1), (yb, 1)): ebene_y(mb, s, box(x[0], z[0], x[1], z[1]), y, n)
    for y, n in ((y0, 1), (y1, -1)): ebene_y(mb, s, box(x[1] - .003, z[1], x[2], z[3]), y, n)


def laufschrift(mb, zv, M, sch, x, n, z0=2.878, z1=3.212, b=.385, zl=2.953):
    """Cremefarbener Kasten unter der Decke mit schwarzem Schlitz und LED-Zeile; n = Blickrichtung (x)."""
    quader(mb, M["innen_decke"], (x, x - n * .110), (-b, b), (z0, z1 + .02), r=.006); ebene_x(mb, M["innen_schwarz"], rrect(-.335, zl - .034, .335, zl + .034, .006, 2), x + n * .0010, n); w = .628; h = w * BE.INNEN[1] / BE.INNEN[0]; sch.flach(zv, None, (x + n * .0022, 0, zl), (0, n, 0), Z_, (n, 0, 0), w, h, sch.ziel, sch._zielfeld(BE.FELD_INNEN))


def monitor(mb, dm, M, sch, o, n, b=.400):
    """Infobildschirm 16:9 im schmalen dunklen Rahmen, o = Mitte der Rückseite, n = Blickrichtung."""
    R.bildschirm(mb, dm, M, sch, o, n, b, .016, .036)


def bilderrahmen(mb, sm, M, sch, name, o, u, n, k=1.0):
    """Aushang hinter Klarsichtscheibe im schmalen Aluminiumrahmen."""
    w, h = (q * k for q in sch.masse_i[name]); o, u, n = (np.asarray(q, float) for q in (o, u, n)); R_ = np.column_stack([u, Z_, n]); add_box(mb, M["innen_wand"], (w + .012, h + .012, .006), o + n * .003, rot=R_)
    for a, c in ((np.array([w / 2 + .008, 0]), (.014, h + .030)), (np.array([0, h / 2 + .008]), (w + .030, .014))): [add_box(mb, M["alu"], (c[0], c[1], .014), o + n * .007 + e * (u * a[0] + Z_ * a[1]), r=.002, seg=1, rot=R_) for e in (1, -1)]
    sch.innen(sm, name, o + n * .0068, u, Z_, n, k)
