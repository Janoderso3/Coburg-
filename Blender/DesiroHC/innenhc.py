"""Fahrgastraum der Endwagen des Desiro HC: Hochflur über den Drehgestellen, zwei Stufen zum Niederflurteil mit den Türen,
1. Klasse und Mehrzweckbereich im Wagen A, barrierefreies WC im Wagen B. Sitzplan nach den Grundrissen der DB-Steckbriefe
(sitzplan.json), Formen nach den Pressefotos IM2021110630 bis 634. Bausteine in raumhc.py, Sitze in sitzehc.py."""
import json
import math
import os
import numpy as np
import shapely.affinity
from shapely.geometry import Polygon, box

import flaechenhc as FL
import bau
import massehc as MA
import raumhc as R
import sitzehc as SI
import wagenhc as WG
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, set_frame
from raumhc import W, X_, Y_, Z_, Z_D, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, platte_y

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sitzplan.json"), encoding="utf-8") as _f: PLAN = json.load(_f)
XK, XE = 9.900, -12.300               # Führerstandsrückwand, Wand am Übergang
XV, XR = 6.250, -6.420                # Podestkanten vorn und hinten
SAEULEN = [(4.27, 4.66, 1.070), (6.23, 6.05, .920), (-4.46, -4.85, 1.070), (-6.43, -6.25, .920)]          # (Seite zum Raum, Seite zur Tür, |y| der Innenkante)
HO, NI = MA.Z_HF, MA.Z_NF
KANTE = {HO: 2.885, NI: 2.485}        # Sturzkante unter der Gepäckablage
_NETZE = {}


def zb(x): return HO if x > XV or x < XR else NI


# ======================================================================= Einrichtung nach Plan (auch für die Mittelwagen)
def sitzreihen(sz, M, plan, boden, wand=lambda x: 1.30, filter=lambda s: True):
    """Alle Sitze eines Plans; nebeneinanderliegende Sitze werden als Gruppe mit gemeinsamem Träger gebaut."""
    G = {}; n = 0
    for x, y, r, k in plan["sitze"]:
        if filter((x, y, r, k)): G.setdefault((x, 1 if y > 0 else -1, r, k), []).append(abs(y))
    for (x, side, r, k), v in G.items():
        vs = tuple(SI.V_SITZ[0 if a < .8 else 1] for a in sorted(v)); q = (k, vs, wand(x)); _NETZE.setdefault(q, None); g = _NETZE[q] or SI.gruppe(M, k, vs, wand(x)); _NETZE[q] = g; d = -r; T = np.diag([d, side, 1.0, 1.0]); T[:3, 3] = (x - d * SI.LU, 0, boden(x)); sz.extend(g, T); n += len(vs)
    return n


def klappsitze(sz, M, plan, boden, quer=1, wand=1.285):
    n = 0; k = SI.klappsitz(M)
    for x, y, bx, by in plan["klapp"]:
        side = 1 if y > 0 else -1; T = np.eye(4); n += 1
        if bx > by: T[:3, :3] = np.column_stack([[0, -side, 0], [1, 0, 0], Z_]); T[:3, 3] = (x, side * wand, boden(x))
        else: T[:3, :3] = np.column_stack([[quer, 0, 0], [0, 1, 0], Z_]); T[:3, 3] = (x - quer * .092, y, boden(x))
        sz.extend(k, T)
    return n


def tische(au, M, plan, boden, wand=1.30):
    for x0, x1, y0, y1 in plan["tische"]:
        side = 1 if y0 + y1 > 0 else -1; T = np.diag([1.0, side, 1.0, 1.0]); T[:3, 3] = ((x0 + x1) / 2, 0, boden((x0 + x1) / 2)); au.extend(SI.tisch(M, x1 - x0, min(abs(y0), abs(y1)), wand) if y1 - y0 > .5 else SI.ablagetisch(M, x1 - x0, y1 - y0, wand + .005), T)


def regale(au, sm, M, sch, plan, boden, zeichen=True):
    for x0, x1, y0, y1 in plan["regale"]:
        side = 1 if y0 + y1 > 0 else -1; v0, v1 = sorted((abs(y0), abs(y1))); l, t = x1 - x0, v1 - v0; hoch = l * t > .3; T = np.diag([1.0, side, 1.0, 1.0]); T[:3, 3] = ((x0 + x1) / 2, side * v0, boden((x0 + x1) / 2)); au.extend(SI.regal(M, l, t, (.42, 1.02) if hoch else (.40, .92), 1.62 if hoch else 1.32, kasten=not hoch and side > 0), T)


# ======================================================================= Verkleidung
def podest(hu, M, x0, x1, d, z0=NI, z1=HO, tiefe=.31):
    """Hochflurpodest ab der Kante x0 bis x1 mit trapezförmig eingeschnittener Stufe im Gang (Foto Einstieg)."""
    zm = (z0 + z1) / 2; k = [(x0, .55), (x0 + d * tiefe, .35), (x0 + d * tiefe, -.35), (x0, -.55)]; n = Polygon(k); a, b = sorted((x0, x1)); R.boden(hu, M, box(a, -1.336, b, 1.336).difference(n), z1); R.boden(hu, M, n, zm); von = (x0 - d * 4, 0)
    l = [(x0, 1.336), (x0, .55)]; R.senkrecht(hu, M["boden_dunkel"], l, z0, z1, von, .5); R.senkrecht(hu, M["boden_dunkel"], [(x, -y) for x, y in l], z0, z1, von, .5); R.senkrecht(hu, M["boden_dunkel"], k, zm, z1, von, .5); R.senkrecht(hu, M["boden_dunkel"], [k[0], k[-1]], z0, zm, von, .5)
    p = l + k[1:3] + [(x0, -.55), (x0, -1.336)]; R.stufenkante(hu, M, p if d > 0 else p[::-1], z1); q = [k[0], k[-1]]; R.stufenkante(hu, M, q if d > 0 else q[::-1], zm)


def seite(hu, gl, M, w, side, x0, x1, z0, offen=()):
    """Seitenwand eines Abschnitts mit Fenstern, Fußleiste, oberer Verkleidung; offen = Bereiche ohne Wand (WC)."""
    kz = KANTE[z0]; fen = [q for q in w.fenster(side) if q[0] > x0 - .3 and q[1] < x1 + .3 and not any(a < (q[0] + q[1]) / 2 < b for a, b in offen)]; R.wand(hu, M, side, x0, x1, z0, kz, [R.fensterloch(q) for q in fen])
    for q in fen:
        R.fensterring(hu, M, side, q)
        if WG.kippfenster(w, side, q): R.kippfluegel(hu, M, side, q)
    for a, b in _frei(x0, x1, offen):
        R.sockel(hu, M, side, a, b, z0)
        for q in fen: [R.wandfuge(hu, M, side, x, z0 + .345, kz) for x in (q[0] - .10, q[1] + .10) if a + .05 < x < b - .05]


def _frei(x0, x1, weg):
    r = [(x0, x1)]
    for a, b in weg: r = [q for p, s in r for q in ((p, min(s, a)), (max(p, b), s)) if q[1] - q[0] > .05]
    return r


def fuehrerstandswand(hu, au, dm, sm, M, sch, name, parent, B):
    """Rückwand des Führerstands mit Drehtür (dunkles Fenster) und Bildschirm; Tür als eigenes Objekt."""
    q = [(W, HO), (W, 2.900)] + R.DECKE + [(.57, 3.404)]; voll = Polygon(q + [(-a, b) for a, b in q[::-1]]).buffer(.03); t = box(-.355, HO, .355, HO + 2.03); ebene_x(hu, M["innen_wand"], voll.difference(t), XK, -1); ebene_x(hu, M["tf_wand"], Polygon([(1.36, 1.15), (1.36, 2.90), (1.325, 3.20), (1.290, 3.46), (-1.290, 3.46), (-1.325, 3.20), (-1.36, 2.90), (-1.36, 1.15)]).difference(t), XK + .040, 1)
    rahmen = t.buffer(.022, join_style=2).difference(t).intersection(box(-9, HO, 9, 9)); platte_x(hu, M["innen_grau"], rahmen, XK - .004, .050); platte_x(hu, M["tf_wand"], t.buffer(.024, join_style=2).difference(t.buffer(-.016, join_style=2)).intersection(box(-9, HO, 9, 9)), XK + .041, .012)
    mb = MeshBuilder(); f = rrect(-.20, HO + 1.18, .20, HO + 1.84, .03, 3); b = box(-.350, HO + .012, .350, HO + 2.025); platte_x(mb, M["innen_wand"], b.difference(f), XK + .002, .034); [ebene_x(mb, M["innen_dunkel"], f, XK + x, n) for x, n in ((.010, -1), (.028, 1))]
    for d, xs in ((-1, XK + .002), (1, XK + .036)): quader(mb, M["edelstahl"], (xs, xs + d * .010), (-.310, -.265), (HO + .92, HO + 1.10), r=.004); tube(mb, M["edelstahl"], np.array([(xs + d * .008, -.288, HO + 1.03), (xs + d * .045, -.288, HO + 1.03), (xs + d * .045, -.175, HO + 1.03)]), .0085, 6)
    c = np.array([XK + .020, .350, HO]); mb.localize(c); o = mb.build(name + "_Fst_Tuer", None, parent); set_frame(o, c); o["oeffnen_drehen"] = 82.0; sch.innen(sm, "nichtraucher", (XK - .002, -.52, HO + 1.86), (0, -1, 0), Z_, (-1, 0, 0), .9)
    if B: R.bildschirm(au, dm, M, sch, (XK, -.78, HO + 1.62), (-1, 0, 0))
    else: sch.innen(sm, "netzplan", (XK - .002, -.80, HO + 1.52), (0, -1, 0), Z_, (-1, 0, 0), .85)
    sch.innen(sm, "loescher_r", (XK - .002, .50, HO + 1.72), (0, -1, 0), Z_, (-1, 0, 0), .8); return o


def einstieg(hu, li, sm, M, sch, w, vorn):
    """Ein Einstiegsraum: abgesenkte Decken, vier Säulen, Fußmatten, Haltestangen."""
    (xi, xa, y0), (pi, pa, py) = SAEULEN[:2] if vorn else SAEULEN[2:]; a, b = sorted((xa, pa)); t = w.tueren[0 if vorn else 1]
    for side in (1, -1):
        R.tuerkopf(hu, li, M, side, a, b, t); R.saeule(hu, sm, M, sch, side, xi, xa, y0, NI, 3.395, "notruf" if side > 0 else "griff"); R.saeule(hu, sm, M, sch, side, pi, pa, py, NI, 3.395, "griff" if side > 0 else "notruf"); R.matte(hu, sm, M, sch, a + .02, b - .02, side, .050, 1.235, NI, -1 if vorn else 1)


def endwagen(w, M, name, ka, sch):
    """Fahrgastraum eines Endwagens. Rückgabe: bewegliche Innentüren."""
    B = w.name == "B"; plan = PLAN[f"{w.typ}_{w.name}"]; hu, li, sz, au, gl, sm, dm = (MeshBuilder() for _ in range(7)); wc = None; tueren = []
    if B: wc = (-1.61, 1.65, 1) if w.typ == 1462 else (-1.89, 1.56, -1)          # Bereich und Seite des WC mit Technikschrank
    offen = lambda s: [(wc[0] + .02, wc[1] - .02)] if wc and wc[2] == s else []
    # Boden, Wände, Decke
    podest(hu, M, XV, XK + .05, 1); podest(hu, M, XR, XE - .10, -1); R.boden(hu, M, box(XR, -1.336, XV, 1.336), NI)
    for s in (1, -1):
        seite(hu, gl, M, w, s, SAEULEN[1][0], XK, HO); seite(hu, gl, M, w, s, SAEULEN[2][0], SAEULEN[0][0], NI, offen(s)); seite(hu, gl, M, w, s, XE, SAEULEN[3][0], HO)
        R.deckenseite(hu, M, s, SAEULEN[1][1], XK, KANTE[HO]); [R.deckenseite(hu, M, s, a, b, KANTE[NI]) for a, b in _frei(SAEULEN[2][1], SAEULEN[0][1], offen(s))]; R.deckenseite(hu, M, s, XE, SAEULEN[3][1], KANTE[HO])
        for a, b, z in ((SAEULEN[1][0] + .02, XK - .02, 2.985), (XE + .02, SAEULEN[3][0] - .02, 2.985)): R.ablage(au, gl, M, s, a, b, z)
        for a, b in _frei(-4.40, 4.20, offen(s)): R.ablage(au, gl, M, s, a + .02, b - .02, 2.585)
        for q in w.fenster(s):
            if not any(a < (q[0] + q[1]) / 2 < b for a, b in offen(s)): z = KANTE[zb((q[0] + q[1]) / 2)] - .034; [R.haken(au, M, s, x, z) for x in ((q[0] + .22, q[1] - .22) if q[1] - q[0] > 1.5 else ((q[0] + q[1]) / 2,))]
    R.deckenmitte(hu, li, M, XE, XK, R.lichtfelder(XE + .25, XK - .25)); einstieg(hu, li, sm, M, sch, w, True); einstieg(hu, li, sm, M, sch, w, False)
    R.endwand(hu, dm, sm, M, sch, XE, 1, HO, R.DECKE + [(.570, 3.404), (.0, 3.44)], KANTE[HO] + .014); tueren.append(fuehrerstandswand(hu, au, dm, sm, M, sch, name, ka, B))
    # Glaswände, Stangen, Abfallbehälter
    for s in (1, -1):
        R.glaswand(au, gl, M, XV + .03, s, .50, .915, HO, 3.02); R.glaswand(au, gl, M, XR - .03, s, .50, .915, HO, 3.02)
        if not any(r[0] < -4.4 for r in plan["regale"]): R.haltebuegel(au, M, s, -4.46, -4.34)
    if not B: R.abfall(au, M, XV - .005, -1, -1, .570, .905, NI + .02, NI + .72)
    R.abfall(au, M, XR + .005, 1, 1, .570, .905, NI + .02, NI + .72)
    if not B:
        xk = 2.380 if w.typ == 1462 else -.625          # Klassentrennung mit offener Glastür
        for s in (1, -1):
            R.glaswand(au, gl, M, xk, s, .315, 1.295, NI, 2.90, Z_D); u = (0, -1, 0); o = (xk - .006, s * .80, NI + 1.40); sch.innen(sm, "eins", o, u, Z_, (-1, 0, 0), 1.5); sch.innen(sm, "eins", (xk + .006, s * .80, NI + 1.40), (0, 1, 0), Z_, X_, 1.5)
            for z in (NI + 1.02, NI + 1.78):
                for n in (-1, 1): sch.innen(sm, "glasband", (xk + n * .006, s * .82, z), (0, n, 0), Z_, (n, 0, 0), 1.45)
        t = MeshBuilder(); [ebene_x(t, M["glas_innen"], box(.33, NI + .05, 1.00, 2.86), xk - .045 + n * .005, n) for n in (1, -1)]; quader(t, M["alu"], (xk - .056, xk - .034), (.330, .365), (NI + .02, 2.88)); quader(t, M["alu"], (xk - .056, xk - .034), (.330, 1.00), (NI + .02, NI + .06)); quader(t, M["alu"], (xk - .066, xk - .020), (-.32, 1.02), (2.88, 2.95)); au.extend(t)
        if w.typ == 1462: [R.glaswand(au, gl, M, -.790, s, .51, 1.295, NI, 2.42) for s in (1, -1)]
        R.schlaufen(au, M, -4.10, 4); f = [(1, -4.32, -2.64), (1, -2.56, -.88), (-1, -4.32, -2.64)] if w.typ == 1462 else [(s, a, b) for s in (1, -1) for a, b in ((-4.32, -3.02), (-2.94, -1.68))]; [R.stellfeld(hu, sm, M, sch, a, b, s, .40, 1.15, NI, k=.9) for s, a, b in f]
        R.doppelmonitor(au, dm, M, sch, -.55 if w.typ == 1462 else -.90); R.doppelmonitor(au, dm, M, sch, 4.05); R.doppelmonitor(au, dm, M, sch, -6.10)
    else: _wagen_b(hu, li, au, gl, sm, dm, sz, M, sch, w, wc, name, ka, tueren)
    n = sitzreihen(sz, M, plan, zb); k = klappsitze(sz, M, plan, zb, 1 if w.typ == 1462 else -1); tische(au, M, plan, zb); regale(au, sm, M, sch, plan, zb); _zeichen(sm, au, M, sch, w, wc)
    netze = dict(Innen=hu, Innenlicht=li, Sitze=sz, Ausstattung=au, Innenglas=gl, Innenschilder=sm, Anzeigen_innen=dm)
    for nm, m in netze.items():
        if len(m): m.build(f"{name}_{nm}", None, ka)
    print(f"  Wagen {w.name}: {n} Sitze, {k} Klappsitze, Dreiecke innen " + ", ".join(f"{nm} {SI.flaechen(m)}" for nm, m in netze.items()), flush=True); return tueren


def _zeichen(sm, au, M, sch, w, wc):
    """Fluchtwegzeichen an den Fensterpfeilern, Haken- und Notfensterzeichen, Aushänge."""
    for s in (1, -1):
        for x, z in ((8.00 if s > 0 else 9.35, 2.44), (-9.53, 2.44), (-7.05, 2.44)):
            if s < 0 and x == -7.05: continue
            sch.innen(sm, "ausgang_l", (x, s * (W - .002), z), (-s, 0, 0), Z_, (0, -s, 0), .9)
        for q in w.fenster(s):
            if wc and wc[2] == s and wc[0] < (q[0] + q[1]) / 2 < wc[1]: continue
            if q[1] - q[0] > 1.5 and not WG.kippfenster(w, s, q): x = (q[0] + q[1]) / 2; y = float(FL.wand(q[3])) - .012; quader(au, M["innen_schwarz"], (x - .032, x + .032), (s * y, s * (y - .030)), (q[3] - .125, q[3] - .060), r=.006); add_lathe(au, M["rot_notruf"], [(.010, .003), (.017, .003), (.019, 0.0)], 12, mat4(bau.frame_from_axis((0, -s, 0)), (x, s * (y - .030), q[3] - .092)), smooth=False)          # Notfenstergriff


# ======================================================================= Wagen B: WC, Rollstuhlplätze
def _wagen_b(hu, li, au, gl, sm, dm, sz, M, sch, w, wc, name, ka, tueren):
    a = w.typ == 1462
    for s in (1, -1): _podestschrank(hu, sm, M, s, XV, -1) if a else _podestschrank(hu, sm, M, s, XR, 1)
    x = 4.220 if a else -4.420          # Glaswände am Rollstuhlbereich
    for s in (1, -1): R.glaswand(au, gl, M, x, s, .51, 1.07, NI, 2.42)
    d = 1 if a else -1; ws = wc[2]; quader(hu, M["innen_wand"], (x + d * .02, x + d * .24), (ws * .50, ws * 1.20), (NI, NI + 1.18), r=.012); quader(hu, M["innen_kante"], (x + d * .015, x + d * .245), (ws * .495, ws * 1.205), (NI + 1.18, NI + 1.205)); R.abfall(au, M, x + d * .012, d, -ws, .630, .980, NI + .02, NI + .72)
    for s in (1, -1): R.stellfeld(hu, sm, M, sch, *((2.62, 3.86) if a else (-3.86, -2.62)), s, .34, 1.12, NI, "rolli_boden", 1.15, d)
    xs = 1.395 if a else -1.630; quader(hu, M["innen_wand"], (xs - .018, xs + .018), (-ws * .74, -ws * 1.27), (NI, NI + 1.10), r=.010)          # kleine Wand am einzelnen Klappsitz
    T = np.eye(4) if a else np.array([[-1, 0, 0, -.250], [0, -1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]]); tueren.append(wc_gross(hu, li, au, sm, M, sch, T, name, ka)); q = lambda x, y, z: (T @ [x, y, z, 1.0])[:3]; e = lambda v: T[:3, :3] @ v
    for y, k in ((-.243, "wc_rolli"),): sch.innen(sm, k, q(-.30, y, NI + 1.72), e(X_), Z_, e(-Y_), 1.2)
    sch.innen(sm, "plakat", q(-1.20, -.182, NI + 1.45), e(X_), Z_, e(-Y_), .85); R.doppelmonitor(au, dm, M, sch, 3.98 if a else -4.15); R.doppelmonitor(au, dm, M, sch, -6.10 if a else 5.90)
    for s in (1, -1): yy = s * 1.235; z = NI + .92; R.handlauf(au, M, [(d * 2.45, s * W, z), (d * 2.45, yy, z), (d * 3.95, yy, z), (d * 3.95, s * W, z)], .0155, ecke=.05)
    for s in (1, -1): sch.innen(sm, "rolli_boden", (d * 2.36 if a else -2.42, s * (W - .002), NI + 1.55), (-s, 0, 0), Z_, (0, -s, 0), .01)


def _podestschrank(hu, sm, M, s, xe, d):
    """Grauer Schrank vor dem Podest beidseits der Stufen (Lage nach Grundriss, Höhe angenommen)."""
    a, b = sorted((xe + d * .012, xe + d * .455)); quader(hu, M["innen_wand"], (a, b), (s * .335, s * .925), (NI, NI + 1.02), r=.012); quader(hu, M["innen_kante"], (a, b + 0), (s * .330, s * .930), (NI + 1.02, NI + 1.045)); xf = xe + d * .4565
    platte_x(hu, M["innen_grau"], box(*sorted((s * .375, s * .885))[:1], NI + .10, sorted((s * .375, s * .885))[1], NI + .94), xf, d * .004); [add_lathe(hu, M["schraube"], [(0.0, .004), (.009, .003), (.011, 0.0)], 10, mat4(bau.frame_from_axis((d, 0, 0)), (xf + d * .004, s * .84, NI + z)), smooth=False) for z in (.25, .80)]


WC_M, WC_R, WC_A = np.array([.800, .540]), .860, (-111.0, 10.7)          # Kreisbogen der Schiebetür in der WC-Wand


def _bogen(r, a, b, n): t = np.radians(np.linspace(a, b, n)); return np.stack([WC_M[0] + r * np.cos(t), WC_M[1] + r * np.sin(t)], 1)


def wc_gross(hu, li, au, sm, M, sch, T, name, parent):
    """Barrierefreies WC mit gebogener Vorderwand, Technikschrank dahinter; Aufbau in Koordinaten des 1462, T setzt es ins Fahrzeug."""
    H, A, L, S = (MeshBuilder() for _ in range(4)); z0, zt, zo = NI, NI + 2.00, 3.395; wi, wa = M["innen_wand"], M["innen_wand"]; t0, t1 = -105.0, -48.0
    aus = np.vstack([[(-1.61, W), (-1.61, -.170)], [(-.77, -.170), (-.77, -.240)], [(.40, -.240)], _bogen(WC_R, WC_A[0], t0, 3)]); R.senkrecht(H, wa, aus, z0, zo, (-.5, -3)); b = _bogen(WC_R, t1, WC_A[1], 12); R.bogenwand(H, wa, b, z0, zo, 1.0); R.senkrecht(H, wa, [tuple(b[-1]), (1.650, W)], z0, zo, (4, 1)); tb = _bogen(WC_R, t0, t1, 9); R.bogenwand(H, wa, tb, zt, zo, 1.0)
    d = .045; ri = WC_R - d; R.senkrecht(H, M["innen_grau"], [(-.74, W), (-.74, -.195), (.42, -.195)], z0, 3.05, (0, .6)); bi = _bogen(ri, t1, WC_A[1], 12); R.bogenwand(H, M["innen_grau"], bi, z0, 3.05, -1.0); R.senkrecht(H, M["innen_grau"], [tuple(_bogen(ri, WC_A[0], WC_A[0], 1)[0]), (.42, -.195)], z0, 3.05, (0, .6)); R.bogenwand(H, M["innen_grau"], _bogen(ri, WC_A[0], t0, 3), z0, 3.05, -1.0); R.bogenwand(H, M["innen_grau"], _bogen(ri, t0, t1, 9), zt, 3.05, -1.0); R.senkrecht(H, M["innen_grau"], [tuple(bi[-1]), (1.605, W)], z0, 3.05, (0, .6)); R.senkrecht(H, M["innen_grau"], [(-.74, 1.262), (1.605, 1.262)], z0, 2.70, (0, 0)); bahn(H, M["innen_grau"], [(1.262, 2.70), (1.05, 3.05)], -.74, 1.605, 1, von=(0, 1.5))
    for a in (t0, t1): p, q = _bogen(ri, a, a, 1)[0], _bogen(WC_R + .004, a, a, 1)[0]; e = 1 if a == t0 else -1; m = _bogen(WC_R - d / 2, a + e * 5, a + e * 5, 1)[0]; R.senkrecht(H, M["alu"], [tuple(p), tuple(q)], z0, zt, m)
    form = Polygon(np.vstack([[(-.74, 1.262), (-.74, -.195), (.42, -.195)], _bogen(ri, WC_A[0], WC_A[1], 24), [(1.605, 1.262)]])).buffer(0); ebene_z(H, M["boden_dunkel"], form, z0 + .002, 1, .5); ebene_z(H, M["innen_decke"], form, 3.05, -1); ebene_z(L, M["innenlicht"], box(-.10, .20, .90, .42), 3.047, -1); bb = _bogen((ri + WC_R) / 2, t0, t1, 9)
    ebene_z(H, M["alu"], Polygon(np.vstack([_bogen(ri, t0, t1, 9), _bogen(WC_R, t0, t1, 9)[::-1]])).buffer(0), z0 + .003, 1); platte_y(H, M["keramik"], box(-.74, z0, 1.605, z0 + .42), 1.262, -.020)
    for x in (-1.32, -1.05): R.senkrecht(H, M["fuge"], [(x - .003, -.1715), (x + .003, -.1715)], z0 + .05, 3.25, (0, -3))
    # Schüssel (schräg in der Ecke), Waschtisch, Spiegel, Griffe
    kl = MeshBuilder(); P = lambda s, dx=0.0: np.array([(dx + s * .205 * math.sin(t) * (1.0 if math.cos(t) < 0 else .92), -s * .29 * math.cos(t) * (1.0 if math.cos(t) > 0 else .80)) for t in np.linspace(0, 2 * math.pi, 17)]); ring = [(.82, 0.0), (.86, .14), (1.0, .40), (1.0, .435), (.95, .445), (.74, .445), (.70, .42), (.45, .22), (.20, .16)]
    from sitze612 import gitter
    G = np.array([np.column_stack([P(s), np.full(17, z)]) for s, z in ring]); gitter(kl, G, M["edelstahl"], None, (False, True), 0.0); D = np.array([np.column_stack([P(s) * [1, 1], np.full(17, z)]) for s, z in ((.98, .449), (.98, .470), (.60, .478), (.05, .478))]); gitter(kl, D, M["keramik"], None, (False, True), 0.0); quader(kl, M["edelstahl"], (-.19, .19), (.20, .37), (0, .445), r=.02)
    K = np.eye(4); c, s_ = math.cos(math.radians(72)), math.sin(math.radians(72)); K[:3, :3] = [[c, -s_, 0], [s_, c, 0], [0, 0, 1]]; K[:3, 3] = (-.385, .930, z0); A.extend(kl, K)
    g = bau.smooth_poly([(.17, 1.262), (.17, .920), (1.16, .920), (1.16, 1.262)], .05, 4).union(box(.17, 1.15, 1.16, 1.262)); bec = rrect(.44, .955, .90, 1.200, .09, 4); R.saeulenkoerper(A, M["keramik"], g.difference(bec), z0 + .80, z0 + .845); R.saeulenkoerper(A, M["keramik"], g.buffer(-.035), z0 + .70, z0 + .80); ebene_z(A, M["keramik"], bec, z0 + .805, 1); quader(A, M["innen_wand"], (.23, 1.10), (1.02, 1.262), (z0 + .42, z0 + .70)); tube(A, M["edelstahl"], bau.fillet_path([(.67, 1.225, z0 + .84), (.67, 1.225, z0 + .98), (.67, 1.105, z0 + .965)], .03, 3), .012, 8)
    platte_y(A, M["spiegel"], rrect(.34, z0 + 1.02, 1.00, z0 + 1.72, .02, 2), 1.262, -.008); quader(A, M["edelstahl"], (1.08, 1.34), (1.262, 1.150), (z0 + 1.05, z0 + 1.38), r=.012); quader(A, M["edelstahl"], (.10, .28), (1.262, 1.170), (z0 + 1.08, z0 + 1.30), r=.012)
    for p in ([(-.73, .40, z0 + .78), (-.66, .40, z0 + .78), (.02, .40, z0 + .78), (.02, .40, z0 + .64), (-.66, .40, z0 + .64), (-.73, .40, z0 + .64)], [(-.20, 1.26, z0 + .80), (-.20, 1.19, z0 + .80), (.10, 1.19, z0 + .80), (.10, 1.26, z0 + .80)], [(1.60, .85, z0 + .85), (1.54, .85, z0 + .85), (1.54, .85, z0 + 1.45), (1.60, .85, z0 + 1.45)]): R.handlauf(A, M, p, .0155, ecke=.045)
    B = mat4(bau.frame_from_axis(X_), (-.739, .72, z0 + .98)); add_lathe(A, M["innen_blau"], [(.028, .008), (.040, .006), (.044, 0.0)], 16, B); add_lathe(L, M["licht_taster"], [(0.0, .012), (.020, .011), (.028, .008)], 16, B); B = mat4(bau.frame_from_axis(X_), (-.739, .55, z0 + .50)); add_lathe(A, M["rot_notruf"], [(0.0, .012), (.022, .010), (.030, 0.0)], 14, B)
    for y in (.25, .10): cylinder(A, M["schraube"], (-.74, y, z0 + 1.65), (-.70, y, z0 + 1.65), .011, 8)
    for q, z in ((hu, H), (li, L), (au, A)): q.extend(z, T)
    # Schiebetür: Kreisbogen um WC_M, Öffnen durch Drehen um die Hochachse
    D = MeshBuilder(); r = WC_R + .022; p = _bogen(r, t0 - 1.5, t1 + 1.5, 10); q = _bogen(r - .024, t0 - 1.5, t1 + 1.5, 10); R.bogenwand(D, M["innen_wand"], p, z0 + .012, zt + .02, 1.0); R.bogenwand(D, M["innen_wand"], q, z0 + .012, zt + .02, -1.0)
    for i, m in ((0, _bogen(r, t0 - 9, t0 - 9, 1)[0]), (-1, _bogen(r, t1 + 9, t1 + 9, 1)[0])): R.senkrecht(D, M["alu"], [tuple(p[i]), tuple(q[i])], z0 + .012, zt + .02, m)
    a = math.radians(t0 + 6); n = np.array([math.cos(a), math.sin(a), 0]); o = np.array([*WC_M, 0]) + n * r + [0, 0, z0 + 1.02]; tube(D, M["edelstahl"], np.array([o + [0, 0, -.12], o + n * .040 + [0, 0, -.10], o + n * .040 + [0, 0, .10], o + [0, 0, .12]]), .010, 6); D.transform(T); c = (T @ [*WC_M, z0, 1.0])[:3]; D.localize(c); ob = D.build(name + "_WC_Tuer", None, parent); set_frame(ob, c); ob["oeffnen_drehen"] = 58.0; return ob
