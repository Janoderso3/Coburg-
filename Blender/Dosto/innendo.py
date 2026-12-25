"""Fahrgastraum der Doppelstockwagen: Einstiege mit Treppen, Zwischendecks, Unterdeck, Oberdeck, WC, Dienstraum und Mehrzweckbereich.

Jeder Raumteil ist ein eigenes Netz, damit gleiche Teile in mehreren Wagen dieselben Daten benutzen. Teile eines Wagenendes sind für das
vordere Ende gebaut (+x, Treppe ins Oberdeck links); hinten werden sie um 180 Grad gedreht (raumdo.T180), am Führerstandsende gespiegelt."""
import collections
import math
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

import flaechendo as FL
import bau
import innenbilder as IB
import massedo as MA
import raumdo as RD
import fuehrerstanddo as FS
import raumhc as R
import sitzedo as SD
from bau import MeshBuilder, add_box, add_lathe, cylinder, mat4, rrect, set_frame, tube
from raumdo import DO, DT, DU, DZ, OBEN_S, W, XA, XB, XE, XF, XG, XH, XO, XT, X_AB, YA, YM, ZE, ZO, ZU, ZZ
from raumhc import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, platte_x, platte_y, quader, senkrecht
from sitze612 import gitter

SPIEGEL = np.diag([1.0, -1.0, 1.0, 1.0])
WU = 1.225                            # Bodenbreite im Unterdeck, darunter läuft die Wanne schräg
XP, XR = 3.800, 4.500                 # Beginn der Sitzpodeste, Beginn der Rampe im Gang
YW = .420                             # Wand neben dem Gang im Zwischendeck (WC, Schränke)
XW = 11.110                           # Beginn von WC, Schrank und Dienstraum
OBEN_2 = [2.05 * k for k in range(-3, 4)]          # Mitten der Vierergruppen im Oberdeck, 2. Klasse
UNTEN_2 = [(-2.720, .54), (-.670, .54), (1.380, .54)]          # Mitten und Kniefreiheit im Unterdeck zwischen den Podesten
OBEN_1 = [-5.700, -3.200, -.700, 1.800, 4.300]          # 1. Klasse


class Satz(collections.defaultdict):
    """Netze eines Raumteils nach Aufgabe: hu Hülle, au Ausstattung, li Licht, gl Glas, sm Schilder, sz Sitze."""
    def __init__(self): super().__init__(MeshBuilder)

    def netz(self, T=None, ohne=()):
        mb = MeshBuilder(); [mb.extend(self[k], T) for k in ("hu", "au", "sz", "li", "sm", "gl") if k in self and k not in ohne]; return mb


def _fenster(w, side, f): return [q for q in w.fenster(side) if f(q)]


def _wand(q, M, side, geom, fen, sch=None):
    """Verkleidung mit Fensterlöchern und -rahmen."""
    fen = [f for f in fen if geom.intersects(box(f[0], f[2], f[1], f[3]))]; lo = [RD.fensterloch(f[:4]) for f in fen]; RD.seite(q["hu"], M, side, geom.difference(unary_union(lo)) if lo else geom)
    for f in fen:
        RD.fensterring(q["hu"], M, side, f[:4])
        if f[4] == "n" and sch is not None: z = f[3] - .080; o = FL.Seite(side).place((f[0] + f[1]) / 2, z, -.0150); n = FL.Seite(side).normal((f[0] + f[1]) / 2, z); u = np.array([side, 0.0, 0.0]); sch.innen(q["sm"], "hammer", o, u, np.cross(-n, u), None, .9)


def reihe(sz, netz, x, z, r, s, T=None):
    """Sitzgruppe: x = hinterste Stelle der Lehne, z = Fußboden, r = Blickrichtung, s = Wagenseite."""
    sz.extend(netz, np.array([[r, 0, 0, x], [0, s, 0, 0], [0, 0, 1.0, z], [0, 0, 0, 1.0]]))


def vierer(sz, au, netz, tisch, c, z, s, knie=.54):
    """Zwei Sitzreihen gegenüber mit Tisch am Fenster."""
    h = SD.TIEFE + knie / 2; reihe(sz, netz, c - h, z, 1, s); reihe(sz, netz, c + h, z, -1, s)
    if tisch is not None: au.extend(tisch, np.array([[1.0, 0, 0, c], [0, s, 0, 0], [0, 0, 1.0, z], [0, 0, 0, 1.0]]))


# ======================================================================= Einstieg mit Treppen
def ende(M, sch, w, spiegel=False):
    """Einstieg, beide Treppen und gemeinsamer Teil des Zwischendecks (vorderes Ende). spiegel: Ausführung am Führerstand (danach an y gespiegelt)."""
    q = Satz(); hu, li, au, gl, sm = (q[k] for k in ("hu", "li", "au", "gl", "sm")); xs = lambda z: XB - (z - DZ) / (DO - DZ) * (XB - 7.800); xe = MA.X_K if spiegel else XE
    # Einstieg: Boden, Decken, Türsäulen
    x1 = X_AB[-1]; ebene_z(hu, M["boden_dunkel"], unary_union([box(XG, -W, x1, W), box(x1 - .001, 0, XT, W)]), ZE, 1, .5); xd = XH + (DT - DU) / .300 * (XO - XH); ebene_z(hu, M["innen_decke"], unary_union([box(XG, -1.0, XH, 1.0), box(XH - .001, 0, XT, 1.0)]), DU, -1); ebene_z(hu, M["innen_decke"], box(XG, 1.0, XT, 1.352), DT, -1); ebene_z(hu, M["innen_decke"], box(XG, -1.352, xd, -1.0), DT, -1)
    ebene_y(hu, M["innen_wand"], box(XG, DU, XT, DT), 1.0, 1); ebene_y(hu, M["innen_wand"], Polygon([(XG, DU), (XH, DU), (xd, DT), (XG, DT)]), -1.0, -1)
    for s, art in ((1, "notruf"), (-1, "griff")): RD.saeule(hu, au, sm, M, sch, s, XG, MA.TUER[0] - .004, .105, ZE, DT, 1, art); quader(hu, M["innen_wand"], (MA.TUER[1] + .004, XT + (.050 if s < 0 else .012)), (s * (W - .105), s * (W + .010)), (ZE, DT))
    for s in (1, -1):
        c = MA.TUER_M; tube(au, M["edelstahl"], bau.fillet_path([(MA.TUER[0] - .030, s * (W - .100), ZE + .75), (MA.TUER[0] - .030, s * (W - .185), ZE + .75), (MA.TUER[0] - .030, s * (W - .185), ZE + 1.62), (MA.TUER[0] - .030, s * (W - .100), ZE + 1.62)], .05, 3), .016, 8)
        ebene_z(hu, M["alu"], box(MA.TUER[0] + .03, *sorted((s * 1.262, s * 1.330))[:1], MA.TUER[1] - .03, sorted((s * 1.262, s * 1.330))[1]), ZE + .002, 1); ebene_z(hu, M["innen_kante"], box(MA.TUER[0] + .03, *sorted((s * 1.200, s * 1.250))[:1], MA.TUER[1] - .03, sorted((s * 1.200, s * 1.250))[1]), ZE + .002, 1)
        T = mat4(np.column_stack([X_, -Y_, -Z_]), (c - .42, s * 1.16, DT)); add_lathe(hu, M["griff_rot"], [(.036, .012), (.058, .009), (.066, 0.0)], 16, T); add_lathe(li, M["licht_tuersignal"], [(0.0, .015), (.024, .015), (.036, .012)], 16, T); ebene_z(hu, M["innen_grau"], box(c - .11, s * 1.16 - .035, c + .11, s * 1.16 + .035), DT - .001, -1)
        y0, y1 = sorted((s * .500, s * .640)); ebene_z(hu, M["innen_grau"], box(XG + .20, y0 - .014, XH - .10, y1 + .014), DU - .001, -1); ebene_z(li, M["innenlicht"], box(XG + .22, y0, XH - .12, y1), DU - .003, -1)
    # Trennwand zum Unterdeck: unten Holz, oben Glas, Haltestange am Gang
    for s in (1, -1):
        y = lambda a, b: sorted((s * a, s * b)); a, b = y(YA + .080, W); platte_x(hu, M["holz"], box(a, ZE, b, ZE + .92), XG - .012, .024); a, b = y(YA + .115, W - .02); [ebene_x(gl, M["glas_innen"], box(a, ZE + .92, b, DU - .02), XG + n * .004, n) for n in (1, -1)]; quader(hu, M["alu"], (XG - .016, XG + .016), (s * (YA + .080), s * W), (ZE + .915, ZE + .945)); quader(hu, M["alu"], (XG - .013, XG + .013), (s * (YA + .080), s * W), (DU - .030, DU))
        tube(au, M["edelstahl"], np.array([[XG, s * (YA + .070), ZE], [XG, s * (YA + .070), DU]]), .019, 10); add_lathe(au, M["edelstahl"], [(.019, .012), (.036, .009), (.038, 0.0)], 12, mat4(np.eye(3), (XG, s * (YA + .070), ZE)))
        for z in (ZE + .30, ZE + 1.25, DU - .18): quader(au, M["alu"], (XG - .017, XG + .017), (s * (YA + .075), s * (YA + .150)), (z - .022, z + .022), r=.004)
    RD.treppenhaus(hu, li, au, gl, sm, M, sch); RD.deckenschraege(hu, li, M)
    # Zwischendeck: Boden, Decke, Seitenwände (Seite der Oberdecktreppe ganz, andere Seite bis zum Schrank)
    ebene_z(hu, M["boden"], unary_union([box(XF, -W, xe, 0.0), box(XA, -.001, xe, W)]), ZZ, 1, IB.BODEN); RD.zwischendecke(hu, li, M, XB, xe)
    sp = lambda f: f; fl, fr = _fenster(w, -1 if spiegel else 1, lambda f: f[0] > 8), _fenster(w, 1 if spiegel else -1, lambda f: f[0] > 8)
    _wand(q, M, 1, Polygon([(XO, 2.10), (XO, 4.060), (xs(4.060), 4.060), (XB, DZ + .045), (xe, DZ + .045), (xe, ZZ), (8.40, ZZ)]), fl, sch); _wand(q, M, -1, Polygon([(XT, ZE), (XT, DT + .05), (XO, DT + .20), (XO, 4.060), (xs(4.060), 4.060), (XB, DZ + .045), (xe if spiegel else XW, DZ + .045), (xe if spiegel else XW, ZZ), (XF, ZZ), (XF - .30, ZE)]), fr, sch)
    if not spiegel: RD.endwand(hu, au, sm, M, sch); quader(hu, M["innen_grau"], (7.700, 8.640), (-(W - .026), -(W + .010)), (1.100, 1.560), r=.004); quader(hu, M["schraube"], (8.560, 8.590), (-(W - .026), -(W - .030)), (1.300, 1.360))          # Klappe vor den Bremshähnen
    return q


# ======================================================================= Zwischendecks
def zwischen_vorn(M, sch, w, G):
    """Vorderes Zwischendeck: rechts zwei Vierergruppen am breiten Fenster, links eine Vierergruppe und das Klimagerät mit Ablage darüber."""
    q = Satz(); hu, au, sz, sm = (q[k] for k in ("hu", "au", "sz", "sm")); _wand(q, M, -1, box(XW, ZZ, XE, DZ + .045), _fenster(w, -1, lambda f: f[0] > 11.2), sch)
    for c in (10.090, 11.930): vierer(sz, au, G["k2"], G["tisch"], c, ZZ, -1, .56)
    vierer(sz, au, G["k2"], G["tisch"], 10.180, ZZ, 1); RD.sockel(hu, M, -1, 9.20, XE, ZZ); RD.sockel(hu, M, 1, 9.10, 11.12, ZZ)
    # Klimagerät
    x0, z1 = 11.150, 2.060; ebene_y(hu, M["innen_wand"], box(x0, ZZ + .08, XE, z1), YW, -1); ebene_y(hu, M["innen_dunkel"], box(x0, ZZ, XE, ZZ + .08), YW + .010, -1); ebene_x(hu, M["innen_wand"], box(YW, ZZ, W, z1), x0, -1); ebene_z(hu, M["innen_grau"], box(x0, YW, XE, W), z1, 1); [quader(hu, M["fuge"], (x - .002, x + .002), (YW, YW - .001), (ZZ + .10, z1 - .02)) for x in (11.72, 12.28)]
    for x in (11.60, 12.16, 12.72): add_lathe(au, M["schraube"], [(0.0, .004), (.012, .003), (.014, 0.0)], 10, mat4(bau.frame_from_axis(-Y_), (x, YW, 1.72)), smooth=False)
    for i in range(6): quader(hu, M["innen_dunkel"], (12.36, 12.76), (YW, YW - .001), (1.46 + i * .030, 1.472 + i * .030))
    z = z1 + .17; tube(au, M["edelstahl"], bau.fillet_path([(x0 + .02, W - .03, z), (x0 + .02, YW + .02, z), (XE - .02, YW + .02, z)], .05, 3), .0135, 8); [cylinder(au, M["edelstahl"], (x, YW + .02, z1), (x, YW + .02, z), .010, 8, caps=False) for x in (x0 + .10, 11.99, XE - .10)]; sch.innen(sm, "gepaeck", (11.99, YW - .002, 1.90), X_, Z_, -Y_, .9)
    platte_x(hu, M["holz"], box(YW, z1, W, 2.60).union(box(YW, ZZ, YW + .05, 2.60)), x0 - .020, .020) if False else None; return q


def zwischen_hinten(M, sch, w, G, dienst=False):
    """Hinteres Zwischendeck in der Lage eines vorderen Endes: links (y > 0) drei Längssitze und WC oder Dienstraum, rechts Vierergruppe und Schaltschrank."""
    q = Satz(); hu, au, sz, li, sm = (q[k] for k in ("hu", "au", "sz", "li", "sm")); vierer(sz, au, G["k2"], G["tisch"], 10.120, ZZ, -1); L = G["bank3"]; sz.extend(L, np.array([[0, 1.0, 0, 10.360], [-1.0, 0, 0, W - .008], [0, 0, 1.0, ZZ], [0, 0, 0, 1.0]])); RD.sockel(hu, M, -1, 9.20, XW, ZZ); RD.sockel(hu, M, 1, 9.10, 9.60, ZZ)
    # Schaltschrank über die ganze Höhe
    ebene_y(hu, M["innen_wand"], box(XW, ZZ + .10, XE, DZ), -YW, 1); ebene_y(hu, M["innen_dunkel"], box(XW, ZZ, XE, ZZ + .10), -YW - .006, 1); ebene_x(hu, M["innen_wand"], box(-W, ZZ, -YW, DZ), XW, -1); [quader(hu, M["fuge"], (x - .002, x + .002), (-YW, -YW + .001), (ZZ + .12, 3.44)) for x in (11.52, 12.10, 12.68)]; [add_lathe(au, M["schraube"], [(0.0, .004), (.012, .003), (.014, 0.0)], 10, mat4(bau.frame_from_axis(Y_), (x, -YW, z)), smooth=False) for x in (11.58, 12.04, 12.62) for z in (1.75, 2.95)]
    sch.innen(sm, "plakat", (11.81, -YW + .002, 2.66), -X_, Z_, Y_, .80); platte_x(au, M["griff_rot"], rrect(-1.02, 1.72, -.74, 2.32, .02, 2), XW, -.012); sch.innen(sm, "loescher_l", (XW - .002, -.88, 2.52), -Y_, Z_, -X_, .85); sch.innen(sm, "netzplan", (XW - .002, .876, 2.72), -Y_, Z_, -X_, .62)
    (dienstraum if dienst else wc)(q, M, sch); return q


T0, T1 = XW + .075, XW + .725          # Türöffnung in der Wand neben dem Gang
ZT = ZZ + 1.980


def _zelle(q, M, wand, boden):
    """Kabine auf der Seite y > 0: Wände, Türrahmen, Decke, Licht."""
    hu, li = q["hu"], q["li"]; d = .040; a, b, zc = XW + d, XE - .012, 3.120; loch = box(T0, ZZ - 1, T1, ZT); ebene_y(hu, M["innen_wand"], box(XW, ZZ, XE, DZ).difference(loch), YW, -1); ebene_x(hu, M["innen_wand"], box(YW, ZZ, W, DZ), XW, -1); [quader(hu, M["fuge"], (x - .002, x + .002), (YW, YW - .001), (ZZ + .04, 3.44)) for x in (12.55,)]
    ebene_y(hu, M[wand], box(a, ZZ, b, zc).difference(loch), YW + d, 1); ebene_x(hu, M[wand], box(YW + d, ZZ, W, zc), a, 1); ebene_x(hu, M[wand], box(YW + d, ZZ, W, zc), b, -1); ebene_z(hu, M["innen_decke"], box(a, YW + d, b, W), zc, -1); ebene_z(li, M["innenlicht"], box(11.65, .72, 12.25, .92), zc - .002, -1); ebene_z(hu, M[boden], box(a, YW + d, b, W), ZZ + .002, 1, .5)
    for x, n in ((T0, 1), (T1, -1)): ebene_x(hu, M["alu"], box(YW, ZZ, YW + d, ZT), x, n)
    ebene_z(hu, M["alu"], box(T0, YW, T1, YW + d), ZT, -1); quader(hu, M["alu"], (T0 - .035, T1 + .70), (YW, YW - .055), (ZT + .030, ZT + .085)); return a, b, zc


def wc(q, M, sch):
    """WC am Wagenende neben dem Durchgang: Becken an der Stirnwand, Waschtisch neben der Tür, Milchglas im Fenster."""
    au, li, gl, sm, hu = (q[k] for k in ("au", "li", "gl", "sm", "hu")); xa, xb, _ = _zelle(q, M, "wc_wand", "wc_boden"); z0 = ZZ; g = MA.F_G; platte_y(gl, M["glas_milch"], RD.fensterloch(g + MA.Z_F).buffer(-.004), W + .012, .003)
    P = lambda s: np.array([(-s * .30 * math.cos(t) * (1.0 if math.cos(t) > 0 else .72), s * .195 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)]); C = np.array([xb - .365, .900]); ring = [(.80, 0.0), (.86, .14), (1.0, .36), (1.0, .412), (.95, .422), (.72, .422), (.68, .40), (.42, .22), (.16, .16)]; gitter(au, np.array([np.column_stack([C + P(s), np.full(17, z0 + z)]) for s, z in ring]), M["edelstahl"], None, (False, True), 0.0); quader(au, M["edelstahl"], (xb - .175, xb - .010), (.700, 1.100), (z0, z0 + .422), r=.012)
    t = np.linspace(0, 2 * math.pi, 17); gitter(au, np.array([np.column_stack([np.full(17, xb - .135 + dx), .900 + s * .175 * np.sin(t), z0 + .665 - s * .235 * np.cos(t)]) for s, dx in ((1.0, .030), (1.0, .0), (.72, -.010), (.70, .004), (.05, .006))]), M["keramik"], None, (False, True), 0.0)
    B = mat4(bau.frame_from_axis(-X_), (xb - .001, 1.180, z0 + .95)); add_lathe(au, M["innen_blau"], [(.028, .008), (.040, .006), (.044, 0.0)], 14, B); add_lathe(li, M["licht_taster"], [(0.0, .012), (.020, .011), (.028, .008)], 14, B)
    for p in ([(xb - .70, W - .002, z0 + .60), (xb - .70, W - .065, z0 + .60), (xb - .20, W - .065, z0 + .60), (xb - .20, W - .002, z0 + .60)], [(xb - .55, YW + .040, z0 + .80), (xb - .55, YW + .105, z0 + .80), (xb - .15, YW + .105, z0 + .80), (xb - .15, YW + .040, z0 + .80)]): R.handlauf(au, M, p, .0155, ecke=.045)
    quader(au, M["keramik"], (xa, xa + .300), (.860, W - .004), (z0 + .800, z0 + .842), r=.010); quader(au, M["innen_wand"], (xa, xa + .270), (.880, W - .004), (z0 + .02, z0 + .800)); bec = rrect(xa + .045, .930, xa + .250, 1.260, .07, 3); ebene_z(au, M["innen_grau"], bec, z0 + .8425, 1); ebene_z(au, M["keramik"], bec.buffer(-.012), z0 + .8432, 1); tube(au, M["edelstahl"], bau.fillet_path([(xa + .02, 1.09, z0 + .84), (xa + .02, 1.09, z0 + .97), (xa + .13, 1.09, z0 + .955)], .03, 3), .011, 8); platte_x(au, M["spiegel"], rrect(.880, z0 + 1.10, 1.300, z0 + 1.68, .015, 2), xa, .008); quader(au, M["edelstahl"], (xa, xa + .11), (.62, .82), (z0 + 1.05, z0 + 1.36), r=.012)
    sch.innen(sm, "wc", (12.20, YW - .002, z0 + 1.62), X_, Z_, -Y_, 1.0); sch.innen(sm, "nichtraucher", (12.20, YW - .002, z0 + 1.40), X_, Z_, -Y_, 1.0)


def dienstraum(q, M, sch):
    """Dienstabteil am hinteren Ende des Steuerwagens: Klapptisch, Sitz, Schrank."""
    au, hu, sz = q["au"], q["hu"], q["sz"]; xa, xb, zc = _zelle(q, M, "innen_wand", "boden_dunkel"); quader(au, M["tisch_do"], (11.95, 12.45), (.90, W), (ZZ + .72, ZZ + .75)); quader(au, M["sitz_fuss_do"], (12.18, 12.22), (1.00, W), (ZZ + .55, ZZ + .72)); quader(hu, M["innen_wand"], (xb - .34, xb), (YW + .04, W), (ZZ, 2.95)); quader(hu, M["fuge"], (xb - .341, xb - .340), (.874, .878), (ZZ + .05, 2.90)); sz.extend(SD.klappsitz(M), np.array([[1.0, 0, 0, xa], [0, 1.0, 0, 1.03], [0, 0, 1.0, ZZ], [0, 0, 0, 1.0]]))
    quader(au, M["monitor"], (12.05, 12.35), (W - .050, W - .030), (ZZ + .80, ZZ + 1.0), r=.008)


def schiebetuer(M, sch, dienst=False):
    """Schiebetür vor WC oder Dienstraum; Rückgabe Netz, Ankerpunkt."""
    T = MeshBuilder(); w = M["innen_wand"]; quader(T, w, (T0 - .035, T1 + .035), (YW - .012, YW - .044), (ZZ + .012, ZT + .025)); quader(T, M["edelstahl"], (T1 - .040, T1 - .015), (YW - .044, YW - .062), (ZZ + .90, ZZ + 1.14), r=.004); quader(T, M["innen_schwarz"], (T0 - .036, T0 - .030), (YW - .012, YW - .046), (ZZ + .012, ZT + .025)); B = mat4(bau.frame_from_axis(-Y_), (T1 - .115, YW - .044, ZZ + 1.02)); add_lathe(T, M["innen_grau" if dienst else "gruen"], [(0.0, .003), (.020, .003), (.024, 0.0)], 14, B, smooth=False); c = np.array([(T0 + T1) / 2, YW - .028, ZZ]); T.localize(c); return T, c


# ======================================================================= Unterdeck
def unterdeck(M, sch, w):
    """Hülle des Unterdecks: Podeste an den Enden, Rampen im Gang, Fensterwände, Lichtbänder, Ablagen, Anzeigen."""
    q = Satz(); hu, li, au, gl, sm = (q[k] for k in ("hu", "li", "au", "gl", "sm")); st = w.steuer; bod = M["boden"]; vorn = -XP if st else None
    podest = lambda e: not (st and e > 0)          # vor dem Mehrzweckbereich liegt eine Rampe über die ganze Breite
    mitte = [box(-XP, -WU, XP, WU)] + [box(*sorted((e * XP, e * XR))[:1], -YA, sorted((e * XP, e * XR))[1], YA) if podest(e) else box(XP, -WU, XR, WU) for e in (1, -1)]; ebene_z(hu, bod, unary_union(mitte), ZU, 1, IB.BODEN)
    for e in (1, -1):
        b = YA if podest(e) else WU; P = np.array([[e * x, y, z] for x, z in ((XR, ZU), (XG, ZE)) for y in (-b, b)]); hu.add(P, [(0, 1, 3, 2)], bod, uvs=P[:, :2] / IB.BODEN, flip_to=np.tile([0, 0, 1.0], (4, 1)))
        if not podest(e): continue
        for s in (1, -1):
            a, c = sorted((e * XP, e * XG)); y0, y1 = sorted((s * YA, s * W)); ebene_z(hu, bod, box(a, y0, c, y1), ZE, 1, IB.BODEN); ebene_x(hu, M["treppe_grau"], box(y0, ZU, y1, ZE), e * XP, -e); ebene_y(hu, M["treppe_grau"], Polygon([(e * XP, ZU), (e * XR, ZU), (e * XG, ZE), (e * XP, ZE)]), s * YA, -s); quader(hu, M["innen_kante"], (e * XP, e * (XG - .30)), (s * YA, s * (YA + .030)), (ZE - .020, ZE + .002)); quader(hu, M["innen_kante"], (e * XP, e * (XP + .030)), (s * YA, s * (W - .05)), (ZE - .020, ZE + .002))
    for s in (1, -1):
        fen = _fenster(w, s, lambda f: f[2] < 1.4); _wand(q, M, s, box(-XG, ZU - .02, XG, DU + .02), fen, sch); a = XP if podest(1) else XR; RD.sockel(hu, M, s, -XP, a, ZU, .22)
        for e in (1, -1): RD.sockel(hu, M, s, *sorted((e * (XP if podest(e) else XR), e * XG)), ZE, .20)
        RD.lichtband(hu, li, M, -XG, XG, .470, .150, DU, s); bahn(hu, M["lochblech"], [(.16, DU - .002), (0, DU - .002)], -XG + .2, XG - .2, s, von=(0, 1), uv=.048)
        for a, b in ([(-5.45, -.35), (.35, 5.45)] if not st else [(-5.45, -.35), (2.10, 5.45)] if s > 0 else [(-5.45, 5.45)]): RD.ablage(au, gl, M, s, a, b, 2.150)
    ebene_z(hu, M["innen_decke"], box(-XG, -W, XG, W), DU, -1)
    for e in (1, -1):          # Anzeigen an der Trennwand, Klassenzeichen, Nichtraucher
        RD.anzeige(au, M, sch, (e * (XG - .014), e * .885, 2.255), (-e, 0, 0)); sch.innen(sm, "zwei", (e * (XG - .013), -e * .620, ZE + .74), (0, -e, 0), Z_, (-e, 0, 0), .9); sch.innen(sm, "vorrang", (e * (XG - .013), -e * .950, ZE + .74), (0, -e, 0), Z_, (-e, 0, 0), .8)
    return q


def unterdeck_sitze(M, G):
    """44 Sitze im Mittelwagen."""
    q = Satz(); sz, au = q["sz"], q["au"]
    for s in (1, -1):
        for c, k in UNTEN_2: vierer(sz, au, G["k2"], G["tisch"], c, ZU, s, k)
        reihe(sz, G["k2"], 3.745, ZU, -1, s); [vierer(sz, au, G["k2"], G["tisch"], e * 4.725, ZE, s) for e in (1, -1)]
    return q


def mehrzweck(M, sch, w, G):
    """Unterdeck des Steuerwagens: hinten 12 feste Sitze, in der Mitte links das große WC, davor Stellplätze mit Klappsitzen."""
    q = Satz(); hu, li, au, gl, sm, sz = (q[k] for k in ("hu", "li", "au", "gl", "sm", "sz"))
    for s in (1, -1): vierer(sz, au, G["k2"], G["tisch"], -4.725, ZE, s); reihe(sz, G["k2"], -3.05, ZU, -1, s) if False else reihe(sz, G["k2"], -3.730, ZU, 1, s)
    for s, xs in ((1, (2.45, 2.95, 3.45)), (-1, (1.35, 1.85, 2.35, 2.85, 3.35))): [sz.extend(G["klapp"], np.array([[0, 1.0, 0, x], [-s, 0, 0, s * (W - .055)], [0, 0, 1.0, ZU], [0, 0, 0, 1.0]])) for x in xs]
    # Stellflächen: Rollstuhl neben dem WC, Fahrräder vorn
    for s, a, b, n, k in ((-1, -1.55, -.05, "rolli_boden", .62), (-1, .20, 1.85, "rolli_boden", .62), (1, 2.15, 4.30, "rad_boden", .72), (-1, 2.15, 4.30, "rad_boden", .72)): R.stellfeld(hu, sm, M, sch, a, b, s, .42, 1.16, ZU, n, k, 1)
    for s, a, b in ((-1, .90, 4.40), (1, 2.10, 4.40)):          # Haltestange mit Gurten
        z = ZU + 1.16; tube(au, M["edelstahl"], bau.fillet_path([(a, s * W, z), (a, s * (W - .075), z), (b, s * (W - .075), z), (b, s * W, z)], .04, 3), .016, 8); [quader(au, M["griff_rot"], (x - .020, x + .020), (s * (W - .096), s * (W - .054)), (z - .20, z + .02), r=.004) for x in np.arange(a + .35, b - .1, .70)]
    [R.saeule for _ in ()]; [tube(au, M["edelstahl"], np.array([[x, s * .46, ZU], [x, s * .46, DU]]), .018, 10) for x, s in ((4.40, 1), (4.40, -1), (2.02, -1))]; sch.innen(sm, "mehrzweck", (XG - .013, .55, ZE + .74), (0, -1, 0), Z_, (-1, 0, 0), .8)
    return q


# WC für Rollstuhlfahrer: rechtwinklige Kabine links neben der Wagenmitte mit gerundeter Ecke und Schiebetür zum Mehrzweckbereich
WX, WYI = (.130, 1.880), -.200          # Kabine längs, Innenkante Richtung Gang
WT, WZT = (.760, 1.660), ZU + 1.880          # Tür in der Wand zum Gang


def wc_rolli(M, sch):
    """Kabine von etwa 1,75 x 1,5 m; Rückgabe Satz, Türnetz, Ankerpunkt der Tür."""
    q = Satz(); hu, li, au, sm = (q[k] for k in ("hu", "li", "au", "sm")); a, b = WX; y, d, r = WYI, .040, .16; iw, zc = M["innen_wand"], DU - .070; t = np.linspace(0, math.pi / 2, 6)
    e0 = [(a + r - r * math.cos(u), y + r - r * math.sin(u)) for u in t]; e1 = [(b - r + r * math.sin(u), y + r - r * math.cos(u)) for u in t]
    for e in (e0, e1): R.bogenwand(hu, iw, e, ZU, DU, 1.0)
    senkrecht(hu, iw, [(a, W), (a, y + r)], ZU, DU, (-3, 0)); senkrecht(hu, iw, [(b, y + r), (b, W)], ZU, DU, (5, 0)); loch = box(WT[0], 0, WT[1], WZT); ebene_y(hu, iw, box(a + r, ZU, b - r, DU).difference(loch), y, -1)
    g = M["wc_wand"]; A, B, Y = a + d, b - d, y + d; ebene_x(hu, g, box(Y, ZU, WU + .03, zc), A, 1); ebene_x(hu, g, box(Y, ZU, WU + .03, zc), B, -1); ebene_y(hu, g, box(A, ZU, B, zc).difference(loch), Y, 1); ebene_y(hu, g, box(A, ZU, B, zc), WU + .010, -1); ebene_z(hu, M["wc_boden"], box(A, Y, B, WU + .02), ZU + .002, 1, .5); ebene_z(hu, M["innen_decke"], box(A, Y, B, WU + .02), zc, -1); ebene_z(li, M["innenlicht"], box(.65, .35, 1.35, .57), zc - .002, -1)
    for x, n in ((WT[0], 1), (WT[1], -1)): ebene_x(hu, M["alu"], box(y, ZU, Y, WZT), x, n)
    ebene_z(hu, M["alu"], box(WT[0], y, WT[1], Y), WZT, -1); quader(hu, M["alu"], (a + .02, b - .02), (y, y - .055), (WZT + .030, WZT + .085))
    P = lambda s: np.array([(s * .195 * math.sin(u), -s * .30 * math.cos(u) * (1.0 if math.cos(u) > 0 else .72)) for u in np.linspace(0, 2 * math.pi, 17)]); C = np.array([.560, WU - .360]); ring = [(.80, 0.0), (.86, .16), (1.0, .42), (1.0, .465), (.95, .475), (.72, .475), (.68, .45), (.42, .25), (.16, .18)]; gitter(au, np.array([np.column_stack([C + P(s), np.full(17, ZU + z)]) for s, z in ring]), M["keramik"], None, (False, True), 0.0); quader(au, M["edelstahl"], (.36, .76), (WU - .165, WU + .008), (ZU, ZU + .475), r=.012)
    for x in (.215, .905): R.handlauf(au, M, [(x, WU + .008, ZU + .80), (x, WU - .62, ZU + .80), (x, WU - .62, ZU + .66), (x, WU + .008, ZU + .66)], .0155, ecke=.05)
    quader(au, M["keramik"], (1.12, 1.78), (WU - .46, WU + .008), (ZU + .790, ZU + .835), r=.012); quader(au, M["keramik"], (1.18, 1.72), (WU - .30, WU + .008), (ZU + .66, ZU + .79), r=.02); bec = rrect(1.22, WU - .41, 1.68, WU - .10, .09, 3); ebene_z(au, M["innen_grau"], bec, ZU + .8355, 1); ebene_z(au, M["keramik"], bec.buffer(-.014), ZU + .8362, 1); tube(au, M["edelstahl"], bau.fillet_path([(1.45, WU - .04, ZU + .83), (1.45, WU - .04, ZU + .97), (1.45, WU - .16, ZU + .955)], .03, 3), .011, 8)
    platte_y(au, M["spiegel"], rrect(1.16, ZU + 1.00, 1.74, ZU + 1.70, .015, 2), WU + .010, -.008); T = mat4(bau.frame_from_axis(X_), (A + .001, .45, ZU + .95)); add_lathe(au, M["innen_blau"], [(.028, .008), (.040, .006), (.044, 0.0)], 14, T); add_lathe(li, M["licht_taster"], [(0.0, .012), (.020, .011), (.028, .008)], 14, T); T = mat4(bau.frame_from_axis(X_), (A + .001, .62, ZU + .40)); add_lathe(au, M["rot_notruf"], [(0.0, .012), (.022, .010), (.030, 0.0)], 12, T)
    sch.innen(sm, "wc_rolli", (.440, y - .002, ZU + 1.55), X_, Z_, -Y_, 1.0); T = mat4(bau.frame_from_axis(-Y_), (1.770 - .02, y + .02, ZU + 1.02)); add_lathe(au, M["taster_ring"], [(.022, .010), (.034, .008), (.038, -.02)], 14, T); add_lathe(li, M["licht_taster"], [(0.0, .013), (.018, .012), (.022, .010)], 14, T)
    D = MeshBuilder(); quader(D, iw, (WT[0] - .035, WT[1] + .035), (y - .012, y - .044), (ZU + .012, WZT + .025)); quader(D, M["edelstahl"], (WT[1] - .085, WT[1] - .055), (y - .044, y - .085), (ZU + .80, ZU + 1.25), r=.008); c = np.array([(WT[0] + WT[1]) / 2, y - .028, ZU]); D.localize(c); return q, D, c


# ======================================================================= Oberdeck
def oberdeck(M, sch, w):
    """Hülle des Oberdecks: Boden, Fensterwände, Dachschrägen mit Lichtbändern, Kästen über den Türen, Anzeigen."""
    q = Satz(); hu, li, au, sm = (q[k] for k in ("hu", "li", "au", "sm")); b = unary_union([box(0, -W, XH, W), box(XH - .001, YM, XO, W)]); from_ = lambda e: b if e > 0 else __import__("shapely.affinity", fromlist=["rotate"]).rotate(b, 180, origin=(0, 0)); boden = unary_union([from_(1), from_(-1)])
    if w.steuer: boden = unary_union([from_(-1), box(-.01, -W, XH, W), box(XH - .001, -W, XO, -YM)])          # am Führerstandsende gespiegelt
    ebene_z(hu, M["boden"], boden, ZO, 1, IB.BODEN); RD.oberdecke(hu, li, M)
    for s in (1, -1):
        _wand(q, M, s, box(-XO, ZO, XO, 4.060), _fenster(w, s, lambda f: f[2] > 3.15), sch); RD.sockel(hu, M, s, -5.95, 5.95, ZO)
        for e in (1, -1): x0, x1 = sorted((e * 5.95, e * (XO - .005))); quader(hu, M["innen_grau"], (x0, x1), (s * 1.075, s * (W + .005)), (ZO, 2.895))
        for f in _fenster(w, s, lambda f: f[2] > 3.15):
            if f[4] == "n": sch.innen(sm, "notausstieg", ((f[0] + f[1]) / 2, s * (float(FL.breite(3.20)) - RD.D - .002), 3.165), (s, 0, 0), Z_, (0, -s, 0), .55)
    for e in (1, -1): RD.anzeige(au, M, sch, (e * 7.10, 0, 4.385), (-e, 0, 0)); [cylinder(au, M["alu"], (e * 7.125, y, 4.44), (e * 7.125, y, DO), .010, 8, caps=False) for y in (-.30, .30)]
    return q


def oberdeck_2(M, G):
    q = Satz(); [vierer(q["sz"], q["au"], G["k2"], G["tisch"], c, ZO, s) for c in OBEN_2 for s in (1, -1)]; return q


def oberdeck_1(M, sch, G):
    """1. Klasse: links zu zweit, rechts einzeln; Gepäckregal am vorderen Ende."""
    q = Satz(); sz, au = q["sz"], q["au"]
    for c in OBEN_1: vierer(sz, au, G["k1d"], G["tisch"], c, ZO, 1, .84); vierer(sz, au, G["k1e"], G["tisch_e"], c, ZO, -1, .84)
    reihe(sz, G["k1e"], 5.440, ZO, 1, -1); au.extend(SD.regal(M, .95, .74), np.array([[1.0, 0, 0, 6.05], [0, 1.0, 0, W - .76], [0, 0, 1.0, ZO], [0, 0, 0, 1.0]])); return q


# ======================================================================= Führerstandsende
def zwischen_fst(M, sch, w, G):
    """Zwischendeck hinter dem Führerstand (ungespiegelt gebaut): je Seite eine Vierergruppe, rechts dahinter ein Technikschrank."""
    q = Satz(); hu, au, sz, sm = (q[k] for k in ("hu", "au", "sz", "sm")); vierer(sz, au, G["k2"], G["tisch"], 9.340, ZZ, 1); vierer(sz, au, G["k2"], G["tisch"], 10.160, ZZ, -1); RD.sockel(hu, M, 1, 8.42, 10.30, ZZ); RD.sockel(hu, M, -1, 9.10, 11.08, ZZ); x0, x1 = 10.320, MA.X_K
    ebene_y(hu, M["innen_wand"], box(x0, ZZ + .10, x1, DZ), YW, -1); ebene_y(hu, M["innen_dunkel"], box(x0, ZZ, x1, ZZ + .10), YW + .006, -1); ebene_x(hu, M["innen_wand"], box(YW, ZZ, W, DZ), x0, -1); quader(hu, M["fuge"], (10.708, 10.712), (YW, YW - .001), (ZZ + .12, 3.44)); sch.innen(sm, "netzplan", (x0 - .002, .876, 2.72), -Y_, Z_, -X_, .62); platte_x(au, M["griff_rot"], rrect(.74, 1.72, 1.02, 2.32, .02, 2), x0, -.012); FS.wand_aussen(hu, M); RD.anzeige(au, M, sch, (MA.X_K - .001, 0, 3.395), (-1, 0, 0))
    return q


# ======================================================================= Zusammenbau
def gemeinsam(M):
    """Netze, die mehrfach gesetzt werden."""
    return dict(k2=SD.gruppe(M, 2), k1d=SD.gruppe(M, 1, SD.V1D), k1e=SD.gruppe(M, 1, SD.V1E), tisch=SD.tisch(M), tisch_e=SD.tisch(M, .40, .50), bank3=SD.bank(M, 3), klapp=SD.klappsitz(M))


def bauen(w, M, sch, teil, G):
    """Alle Raumteile eines Wagens. teil(name, schluessel, bauer, T) setzt ein gemeinsames Netz ins Fahrzeug, T = Lage als 4x4-Matrix."""
    st = w.steuer; art = "st" if st else "mw"; I = np.eye(4); H = RD.T180; o = lambda f: (lambda: f().netz())
    teil("Oberdeck", "oberdeck_" + art, o(lambda: oberdeck(M, sch, w)), I)
    if w.erste: teil("Oberdeck_Sitze", "oben1", o(lambda: oberdeck_1(M, sch, G)), I)
    else: teil("Oberdeck_Sitze", "oben2", o(lambda: oberdeck_2(M, G)), I)
    teil("Unterdeck", "unterdeck_" + art, o(lambda: unterdeck(M, sch, w)), I); teil("Einstieg_hinten", "ende", o(lambda: ende(M, sch, _mittel())), H)
    if st:
        teil("Mehrzweck", "mehrzweck", o(lambda: mehrzweck(M, sch, w, G)), I); teil("Einstieg_vorn", "ende_st", lambda: _gespiegelt(ende(M, sch, w, True)), I); teil("Zwischendeck_vorn", "zwischen_st", o(lambda: zwischen_fst(M, sch, w, G)), I); teil("Zwischendeck_hinten", "zwischen_hd", o(lambda: zwischen_hinten(M, sch, w, G, True)), H)
    else: teil("Unterdeck_Sitze", "unten2", o(lambda: unterdeck_sitze(M, G)), I); teil("Einstieg_vorn", "ende", o(lambda: ende(M, sch, _mittel())), I); teil("Zwischendeck_vorn", "zwischen_v", o(lambda: zwischen_vorn(M, sch, w, G)), I); teil("Zwischendeck_hinten", "zwischen_h", o(lambda: zwischen_hinten(M, sch, w, G)), H)


def _mittel(): return MA.Wagen("780.1", "0")


def _gespiegelt(q): return q.netz(SPIEGEL)
