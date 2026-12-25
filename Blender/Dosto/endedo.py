"""Wagenende mit Übergang: Stirnwand mit Schlusslichtöffnungen, Gummiwulst, Übergangstür und -brücke, Puffer, Zughaken, Schraubenkupplung,
Bremsschläuche, Heiz- und Steuerleitungen. Ein Ende zeigt immer nach +x; das andere ist um 180 Grad gedreht."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import flaechendo as FL
import bau
import massedo as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rrect, rot_x, rot_y, tube
from basis_gw import hoch, laengs, quader, rohr
from flaechendo import laibung
from wagen import rand_innen, region
from wagendo import GB, KEIN, R_E, _randlinie, _schraube, fuge
import ende_gw as EN
import kupplung193 as KU

S = FL.Ebene((MA.X_E, 0, 0), (0, 1, 0), (0, 0, 1))
XK = 12.800          # Ebene der Pufferbohle
PORTAL = rrect(-.560, 1.300, .560, 3.200, .030, 3)
TUER = (-.460, .460, 1.345, 3.165)


def stirnwand(mb, M):
    """Rote Stirnwand, oben dachgrau, mit dem lichtgrauen Streifen bis zum Wulst."""
    P, N = _randlinie(MA.Z_STIRN); U = Polygon(P - N * R_E).buffer(0); L = [Point(s * MA.LAMPE[0], MA.LAMPE[1]).buffer(.112, 16) for s in (1, -1)]; w = U.difference(unary_union([PORTAL] + L)); zr = MA.Z_ROT - .010
    f = unary_union([fuge([(s * .84, 3.240), (s * 1.45, 3.240)], .006) for s in (1, -1)] + [fuge([(s * .905, MA.Z_STIRN), (s * .905, 3.240)], .004) for s in (1, -1)]); region(mb, S, w.intersection(f), M["fuge_rot"], KEIN, KEIN, off=-.003); w = w.difference(f); d = w.intersection(box(-2, zr, 2, 5)); region(mb, S, d, M["dach"], KEIN, KEIN); w = w.difference(d); d = w.intersection(unary_union([box(s * .760 if s > 0 else -2, MA.STREIFEN[0], 2 if s > 0 else -.760, MA.STREIFEN[1]) for s in (1, -1)])); region(mb, S, d, M["streifen"], KEIN, KEIN); region(mb, S, w.difference(d), M["lack"], KEIN, KEIN)
    for s, g in zip((1, -1), L):          # Schlusslicht: heller Ring, dunkle Vertiefung, Lampenglas
        y, z = s * MA.LAMPE[0], MA.LAMPE[1]; T = mat4(rot_y(math.pi / 2), (MA.X_E, y, z)); add_lathe(mb, M["band"], [(.112, -.004), (.112, .010), (.118, .014), (.138, .014), (.146, .008), (.147, 0.0)][::-1], 32, T); laibung(mb, S, g, .075, M["fuge"], step=.05); region(mb, S, g, M["nische"], KEIN, KEIN, off=-.074); add_lathe(mb, M["glas_rot"], [(0.0, -.030), (.050, -.034), (.090, -.046), (.100, -.060), (.100, -.074)], 24, T)
        for a in np.arange(4) * math.pi / 2 + .785: add_lathe(mb, M["schraube"], [(0.0, .0165), (.005, .0160), (.006, .014)], 8, mat4(rot_y(math.pi / 2), (MA.X_E, y + .128 * math.cos(a), z + .128 * math.sin(a))))
        add_box(mb, M["lack"], (.034, .052, .090), (MA.X_E + .016, s * 1.020, 1.560), r=.006); add_box(mb, M["fuge_rot"], (.006, .030, .012), (MA.X_E + .034, s * 1.020, 1.535)); quader(mb, M["lack"], (MA.X_E, MA.X_E + .040), tuple(sorted((s * .826, s * .842))), (1.262, 3.170))
    laengs(mb, M["lack_innen"], rand_innen(Polygon(P - N * R_E).buffer(0).intersection(box(-2, 1.2, 2, 1.32)), .012), MA.X_E - .050, MA.X_E - .002)


def _rolle(mb, m, p, L, r, achse, stauch, n=30):
    """Gummiwalze längs achse (1 = y, 2 = z) um p; stauch = Ebene x, an der sie flach gedrückt wird."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); q = 3 - achse; V, N = [], []
    for a in (-L / 2, L / 2):
        c = np.zeros((n, 3)); c[:] = p; c[:, 0] += r * np.cos(t); c[:, q] += r * np.sin(t); c[:, achse] += a; f = c[:, 0] > stauch; k = np.where(f, stauch - (c[:, 0] - stauch) * .02, c[:, 0]); c[:, q] += np.where(f, np.sin(t) * (c[:, 0] - stauch) * .30, 0); c[:, 0] = k; nn = np.zeros((n, 3)); nn[:, 0] = np.where(f, 1.0, np.cos(t)); nn[:, q] = np.where(f, 0.25 * np.sin(t), np.sin(t)); nn /= np.linalg.norm(nn, axis=1, keepdims=True); V.append(c); N.append(nn)
    mb.add(np.concatenate(V), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, normals=np.concatenate(N), flip_to=np.concatenate(N)); return V


def uebergang(mb, M, gedrueckt):
    """Gummiwulst aus zwei stehenden und einer liegenden Walze, Halteprofile, Brückenblech, Tür mit Portal."""
    g, xw = M["wulst"], MA.X_PUFFER - .0015 if gedrueckt else 99.0; xm = MA.X_WULST - MA.WULST_R; z0, z1 = MA.WULST_Z[0], 3.240
    for s in (1, -1):
        V = _rolle(mb, g, (xm, s * MA.WULST_Y, (z0 + z1) / 2), z1 - z0, MA.WULST_R, 2, xw); mb.add(V[0], [tuple(range(len(V[0])))], M["fuge"], flip_to=np.tile([0, 0, -1.0], (len(V[0]), 1)))
        for a, b, t in ((.556, .586, .115), (.790, .826, .075)): quader(mb, g, (MA.X_E, MA.X_E + t), tuple(sorted((s * a, s * b))), (z0 + .010, z1 - .010))
        rohr(mb, g, [(xm - .02, s * .545, z0 + .02), (xm - .02, s * .545, z1 - .06)], .026, 0, 10)
    V = _rolle(mb, g, (xm, 0, 3.310), 1.740, .130, 1, xw, 32)
    for s, c in ((-1, V[0]), (1, V[1])):          # offene Walzenenden
        m = c.mean(0); i = m + (c - m) * .82; t = i.copy(); t[:, 1] -= s * .22; n = len(c); mb.add(np.concatenate([c, i]), [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], g, flip_to=np.tile([0, float(s), 0], (2 * n, 1))); mb.add(np.concatenate([i, t]), [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], M["fuge"], flip_to=np.concatenate([m - i, m - i])); mb.add(t, [tuple(range(n))], M["fuge"], flip_to=np.tile([0, float(s), 0], (n, 1)))
    quader(mb, g, (MA.X_E, MA.X_E + .110), (-.860, .860), (3.250, 3.400)); quader(mb, M["edelstahl"], (MA.X_E, MA.X_E + .155), (-.900, .900), (3.446, 3.452)); quader(mb, M["dach"], (MA.X_E, MA.X_E + .010), (-.900, .900), (3.400, 3.480))
    # Brückenblech mit Riffelung
    x1 = MA.X_PUFFER - .004 if gedrueckt else MA.X_PUFFER + .030; quader(mb, M["edelstahl"], (MA.X_E - .02, x1), (-.440, .440), (1.312, 1.324)); [quader(mb, M["bauteil"], (x - .003, x + .003), (-.425, .425), (1.324, 1.3265)) for x in np.arange(MA.X_E + .012, x1 - .008, .022)]; [quader(mb, M["bauteil"], (MA.X_E, MA.X_E + .16), (y - .02, y + .02), (1.285, 1.313)) for y in (-.35, .35)]
    # Portal zwischen Stirnwand und Vorraum
    xi = MA.X_E - .200; laibung(mb, S, PORTAL, .200, M["stirnwand"], step=.5); a, b, c, d = TUER; T = FL.Ebene((MA.X_E - .085, 0, 0), (0, 1, 0), (0, 0, 1)); rahm = PORTAL.difference(box(a, c, b, d)); region(mb, T, rahm, M["stirnwand"], KEIN, KEIN); laibung(mb, T, box(a, c, b, d), .115, M["alu"], step=1.0)
    I = FL.Ebene((xi, 0, 0), (0, -1, 0), (0, 0, 1)); region(mb, I, rahm, M["innen_wand"], KEIN, KEIN); quader(mb, M["alu"], (xi, MA.X_E - .085), (a, b), (1.325, 1.345))
    for y in (.500, -.500): rohr(mb, M["kabel"], [(MA.X_E - .07, y, 2.90), (MA.X_E + .02, y, 2.72), (MA.X_E + .04, y, 2.30), (MA.X_E - .07, y, 2.05)], .010, .10, 7, 6); add_box(mb, M["bauteil"], (.05, .06, .09), (MA.X_E - .06, y, 2.95), r=.01)


def tuer(M):
    """Türblatt des Übergangs (zweiflügelig verglast wirkend): Glasfeld oben, helles Feld, dunkle Trittkante. Eigenes Netz."""
    mb = MeshBuilder(); a, b, c, d = TUER; x = MA.X_E - .145; g = box(a + .004, c + .006, b - .004, d - .004); f = rrect(-.300, 2.120, .300, 3.060, .060, 4); A, B = FL.Ebene((x + .018, 0, 0), (0, 1, 0), (0, 0, 1)), FL.Ebene((x - .018, 0, 0), (0, -1, 0), (0, 0, 1)); tritt = box(a, c, b, 1.560)
    for F, q in ((A, "band"), (B, "innen_wand")): region(mb, F, g.difference(f).difference(tritt), M[q], KEIN, KEIN); region(mb, F, g.intersection(tritt), M["edelstahl"], KEIN, KEIN); region(mb, F, f.buffer(.030, join_style=1).difference(f), M["rahmen"], KEIN, KEIN, off=.003); laibung(mb, F, f, .018, M["rahmen"], step=.2, off0=.0); region(mb, F, f, M["glas"], KEIN, KEIN, off=-.014)
    laibung(mb, FL.Ebene((x + .018, 0, 0), (0, 1, 0), (0, 0, 1)), g, .036, M["alu"], step=1.0) if False else [quader(mb, M["alu"], (x - .018, x + .018), q, (c + .006, d - .004)) for q in ((a + .002, a + .004), (b - .004, b - .002))]
    for s in (1, -1): p = x + s * .018; y = -.395; rohr(mb, M["edelstahl"], [(p, y, 2.260), (p + s * .045, y, 2.260), (p + s * .045, y, 1.980), (p, y, 1.980)], .010, .02, 8, 3); add_lathe(mb, M["taster_gruen"], [(0.0, .010), (.024, .009), (.030, 0.0)], 18, mat4(frame_from_axis((float(s), 0, 0)), (p, y, 2.400)))
    return mb


def kopfstueck(mb, M):
    """Pufferbohle, Puffer, Haken, Leitungshähne, Steckdosen unter der Stirnwand."""
    G, D = M["unterflur"], M["trog_dunkel"]; quader(mb, G, (XK - .016, XK), (-1.230, 1.230), (.870, 1.225)); quader(mb, G, (XK - .200, XK - .016), (-1.230, 1.230), (.870, .884)); quader(mb, D, (XK, MA.X_E - .012), (-1.330, 1.330), (1.226, 1.244)); quader(mb, D, (XK - .30, XK - .016), (-1.30, 1.30), (1.000, 1.226))
    for s in (1, -1): KU.puffer(mb, M, MA.X_PUFFER, s * .875, b=.550, h=.340, x_fuss=XK, r=.050); [quader(mb, G, (XK, XK + .10), (s * y - .006, s * y + .006), (.900, 1.215)) for y in (.560, 1.190)]
    KU.zughaken(mb, M, MA.X_PUFFER); x = MA.X_PUFFER - KU.HAKEN_R; quader(mb, M["kupplung"], (XK - .02, x - .100), (-.030, .030), (1.014, 1.094)); R = box(-.170, .950, .170, 1.170).difference(box(-.045, 1.000, .045, 1.115)); laengs(mb, G, R, XK, XK + .040); [KU.bolzen_x(mb, M["schraube_dunkel"], XK + .040, a * .130, 1.06 + c * .078, .016, .013) for a in (1, -1) for c in (1, -1)]
    for y, f in ((-.300, "rot"), (.300, "gelb"), (.420, "rot"), (-.420, "gelb")): p = np.array([XK + .110, y, 1.030]); KU.absperrhahn(mb, M, p, f, s=-1 if y < 0 else 1); cylinder(mb, G, p - [.120, 0, 0], p - [.050, 0, 0], .022, 12)
    for y in (-.420, .420): q = hahn(y); KU.schlauch(mb, M, [q, q + [.020, 0, -.120], q + [.020, y * .15, -.300], q + [-.030, y * .36, -.330], q + [-.085, y * .46, -.210]], "rot" if y > 0 else "gelb", kopfachse=(1, 0, 0)); quader(mb, D, (XK, XK + .075), (y * 1.46 - .03, y * 1.46 + .03), (.690, .705))
    for s in (1, -1):          # Zugsammelschiene (Dose mit Klappe), UIC-Dose an der Stirnwand
        quader(mb, M["bauteil_dunkel"], (XK, XK + .150), tuple(sorted((s * .560, s * .700))), (.690, .850), r=.012); quader(mb, M["bauteil"], (XK + .148, XK + .160), tuple(sorted((s * .570, s * .690))), (.700, .840), r=.004); add_box(mb, M["bauteil"], (.070, .110, .140), (MA.X_E + .036, s * .970, 1.345), r=.010); add_box(mb, D, (.012, .100, .070), (MA.X_E + .072, s * .970, 1.335), r=.004)


def hahn(y): return np.array([XK + .144, y, .932])


def leitungen(mb, M, art):
    """Verbundene Leitungen bis zur Pufferebene; das Nachbarfahrzeug liefert die andere Hälfte. art 'lok': nur die Hauptluftleitung und eine Heizleitung."""
    KU.schlauch_verbunden(mb, M, hahn(-.300), MA.X_PUFFER, "rot", s=-1)
    if art != "lok": KU.schlauch_verbunden(mb, M, hahn(.300), MA.X_PUFFER, "gelb", tief=.470, s=1)
    else: q = hahn(.300); KU.schlauch(mb, M, [q, q + [.016, .006, -.110], q + [.030, .010, -.260], q + [.028, .004, -.400], q + [.018, -.004, -.500]], "gelb", kopfachse=(1, 0, 0))
    xp = MA.X_PUFFER
    for s in (1, -1):
        if art == "lok": rohr(mb, M["kabel"], [(XK + .160, s * .630, .770), (XK + .260, s * .630, .760), (XK + .310, s * .630, .560), (XK + .200, s * .610, .420), (XK + .060, s * .590, .520), (XK + .020, s * .590, .690)], .0265, .09, 10, 5); continue
        P = glatt([(XK + .155, s * .630, .770), (XK + .260, s * .632, .752), (XK + .400, s * .640, .560), (xp - .100, s * .645, .420), (xp, s * .645, .392)]); tube(mb, M["kabel"], P, .0265, 10); cylinder(mb, M["bauteil_dunkel"], P[0] - [.01, 0, 0], P[0] + (P[1] - P[0]) * 1.6, .040, 14)
        P = glatt([(MA.X_E + .070, s * .970, 1.330), (MA.X_E + .110, s * .972, 1.300), (MA.X_E + .150, s * .985, 1.180), (xp, s * .990, 1.120)]) if False else glatt([(MA.X_E + .070, s * .990, 1.345), (MA.X_E + .120, s * .996, 1.325), (xp - .030, s * 1.000, 1.262), (xp, s * 1.000, 1.256)]); tube(mb, M["kabel"], P, .0175, 9)


def glatt(p): return KU.glatt3(p, 6)


def kupplung(M, art):
    """Schraubenkupplung als eigenes Netz: 'fest' liegt im Haken des Nachbarn, 'gast' hängt herunter."""
    mb = MeshBuilder(); KU.kupplung_fest(mb, M, MA.X_PUFFER) if art == "fest" else EN.kupplung_haengend(mb, M, MA.X_PUFFER); return mb


def ende(M, art):
    """Komplettes Wagenende. art 'wagen' (gekuppelt mit einem Wagen) oder 'lok' (Wulst frei, Lok davor)."""
    mb = MeshBuilder(); stirnwand(mb, M); uebergang(mb, M, art != "lok"); kopfstueck(mb, M); leitungen(mb, M, art); return mb


def baue_enden(mbs, w, M):
    """Probe: alles in Wagenkoordinaten in einen Netzbauer."""
    import drehgestelldo as DG
    dreh = mat4(bau.rot_z(math.pi), (0, 0, 0)); a = ende(M, "lok" if w.erste else "wagen"); a.extend(tuer(M)); a.extend(kupplung(M, "gast")); b = ende(M, "wagen"); b.extend(tuer(M)); b.extend(kupplung(M, "fest"))
    if not w.steuer: mbs["ende"].extend(a)
    mbs["ende"].extend(b, dreh); DG.unterflur(mbs["unterflur"], M, w)
    for e in (1, -1):
        T = mat4(bau.rot_z(0.0 if e > 0 else math.pi), (e * MA.DREHZAPFEN / 2, 0, 0)); mbs["dg"].extend(DG.rahmen(M), T)
        for x in (DG.A, -DG.A): mbs["dg"].extend(DG.radsatz(M), T @ mat4(None, (x, 0, DG.R)))
