"""Fahrgastraum des Talent 2 als Franken-Thüringen-Express: Hochflur hinter dem Führerstand mit drei Stufen zum Türraum, Rampe
zum Niederflurteil, erhöhte Sitzgruppen über den Jakobsdrehgestellen (Rampen im Gang), 1. Klasse mit Glastür im Wagen 442 7xx,
barrierefreies WC und Rollstuhlplätze im Wagen 443 2xx. Bodenhöhen nach der Seitenzeichnung und den Beschreibungen des
Einstiegs; die Sitzteilung ist angenommen, weil kein Grundriss des FTX vorliegt (README). s = Abstand hinter der
Kupplungsebene bzw. dem vorderen Übergang; Sitzreihen: (s der Lehnenrückseite, Blickrichtung +1 = nach hinten)."""
import math
import numpy as np
import shapely.affinity
from shapely.geometry import Polygon, box

import flaechen442 as FL
import bau
import masse442 as MA
import raum442 as RA
import raumhc as R
import sitze442 as SI
import sitzehc as SH
import wagen442 as WA
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, set_frame, plane_map, extrude_2d
from raum442 import X_, Y_, Z_, bahn, ebene_x, ebene_y, ebene_z, quader, platte_x, senkrecht, wy
from sitze612 import gitter

NF, HF, EIN = MA.Z_NF, MA.Z_HF, MA.Z_EIN
GANG, PODEST = 0.905, 1.070           # Gang und Sitzpodest über den Jakobsdrehgestellen
S_RW, S_END, S_VORN = 4.500, 19.690, 0.360          # Rückwand Führerstand, Wagenende innen (Endwagen), Wagenende innen (Mittelwagen)
_GR = {}


def rund(z0): return float(wy(z0 + .295)) - .024          # Vorderkante der Trägerschiene über dem Boden z0


# ======================================================================= Einrichtung
def reihen(N, w, rows, z0, kl=2, tische=True):
    """Sitzreihen beidseits des Gangs mit Klapptischen und Fenstertischen. Rückgabe: Zahl der Plätze."""
    n = 0; wa = rund(z0)
    for i, (s, d) in enumerate(rows):
        hinten = any(abs(q - (s - d * .85)) < .14 and e == d for q, e in rows)
        for side in (1, -1):
            vs = SI.V_SITZ if kl == 2 else SI.V_ERSTE[side]; k = (kl, vs, round(wa, 3), hinten); g = _GR.get(k)
            if g is None: g = _GR[k] = SI.gruppe(N.M, kl, vs, wa, hinten)
            T = np.diag([-float(d), float(side), 1.0, 1.0]); T[:3, 3] = (w.f(s), 0, z0); N.sz.extend(g, T); n += len(vs)
    if tische:
        for (a, d), (b, e) in zip(rows[:-1], rows[1:]):
            if d == 1 and e == -1:
                for side in (1, -1): T = np.diag([1.0, float(side), 1.0, 1.0]); T[:3, 3] = (w.f((a + b) / 2), 0, z0); N.au.extend(SI.tisch(N.M, float(wy(z0 + .55))), T)
    return n


def klappsitze(N, w, s, side, z0):
    """Klappsitze längs an der Seitenwand."""
    k = _GR.setdefault("klapp", None) or SI.klappsitz(N.M); _GR["klapp"] = k; y = float(wy(z0 + .55))
    for q in s: T = np.eye(4); T[:3, :3] = np.column_stack([[0, -side, 0], [1, 0, 0], Z_]); T[:3, 3] = (w.f(q), side * (y - .012), z0); N.sz.extend(k, T)
    a, b = sorted((w.f(s[0] - .27), w.f(s[-1] + .27))); quader(N.hu, N.M["innen_unten"], (a, b), (side * (y - .010), side * (y + .05)), (z0 + .36, z0 + 1.10), r=.006); return len(s)


def loescher(N, x, y, z, nx, side):
    """Feuerlöscher mit Halter an einer Wand quer zum Wagen; nx = Richtung in den Raum."""
    M = N.M; o = (x + nx * .085, y); add_lathe(N.au, M["griff_rot"], [(.0, 0), (.060, 0), (.068, .012), (.068, .400), (.050, .445), (.022, .470), (.018, .500), (0, .500)], 16, mat4(np.eye(3), (*o, z))); add_box(N.au, M["innen_schwarz"], (.030, .110, .036), (o[0], y, z + .520), r=.006, seg=1); tube(N.au, M["innen_schwarz"], bau.fillet_path([(o[0], y, z + .50), (o[0], y - side * .085, z + .49), (o[0], y - side * .085, z + .16)], .05, 3), .010, 6)
    for h in (.12, .36): add_box(N.au, M["innen_schwarz"], (.030, .146, .022), (x + nx * .020, y, z + h))


class Netze:
    def __init__(self, M): self.M = M; self.hu, self.li, self.sz, self.au, self.gl, self.sm, self.dm, self.zv = (MeshBuilder() for _ in range(8))


def baue_innen(w, M, name, ka, sch):
    """Fahrgastraum eines Wagens unter dem Kastenknoten ka. Rückgabe: bewegliche Innentüren."""
    N = Netze(M); tueren = []; n, k = (_endwagen if w.end else _mittelwagen)(w, N, name, ka, sch, tueren)
    for nm, m in dict(Innen=N.hu, Innenlicht=N.li, Sitze=N.sz, Ausstattung=N.au, Innenglas=N.gl, Innenschilder=N.sm, Anzeigen_innen=N.dm, Innen_Laufschrift=N.zv).items():
        if len(m): o = m.build(f"{name}_{nm}", None, ka)
        if len(m) and nm == "Innen_Laufschrift": o["zugziel_zeilen"] = sch.zeilen
    print(f"  Innen {name}: {n} Sitze, {k} Klappsitze, Dreiecke {sum(SH.flaechen(m) for m in (N.hu, N.li, N.sz, N.au, N.gl, N.sm, N.dm, N.zv))} (Sitze {SH.flaechen(N.sz)}, Wände {SH.flaechen(N.hu)}, Ausstattung {SH.flaechen(N.au)})", flush=True); return tueren


# ======================================================================= gemeinsame Teile
def wandzug(N, w, side, a, b, z0, sa, sb, z1=RA.Z_K, ablage=None):
    """Seitenwand von s = sa bis sb mit Ablage; a, b unbenutzt für Lücken."""
    x0, x1 = sorted((w.f(sa), w.f(sb))); F = RA.abschnitt(N.hu, N.M, w, side, x0, x1, z0, z1)
    if ablage:
        RA.ablage(N.au, N.gl, N.M, side, x0 + .03, x1 - .03, ablage)
        for q in F: [RA.haken(N.au, N.M, side, x, min(ablage - .16, q[3] - .02) if False else q[3] + .040) for x in (q[0] - .10, q[1] + .10) if x0 + .1 < x < x1 - .1 and q[3] + .1 < ablage]
    return F


def tuerraum(N, w, sch, z0, arten=("not", "ruf")):
    """Türraum: Säulen, Türkasten, Schwellen, Haltestangen, Wandstücke neben der Tür. arten = Ausstattung der (vorderen, hinteren) Säule."""
    M = N.M; x0, x1 = w.tuer; L = RA.SAEULE_L; c = (x0 + x1) / 2
    for side in (1, -1):
        for xt, d, art in ((x1, 1, arten[0]), (x0, -1, arten[1])): RA.saeule(N.hu, N.sm, M, sch, side, xt, d, z0, art)
        RA.tuerkopf(N.hu, N.li, M, side, x0 - L, x1 + L, w.tuer); RA.schwelle(N.hu, M, side, c, z0)
    y = float(FL.W(z0)) - .075; R.boden(N.hu, M, box(x0 - L, -y, x1 + L, y), z0, "boden_dunkel")


def ausgangszeichen(N, w, sch, side, s, z, richtung):
    """Fluchtwegzeichen an der Wand; richtung = +1 Pfeil nach hinten (+s)."""
    y = float(wy(z)) - .003; links = (richtung > 0) == (side > 0); sch.innen(N.sm, "ausgang_l" if links else "ausgang_r", (w.f(s), side * y, z), (side, 0, 0), Z_, (0, -side, 0), .9)


# ======================================================================= Endwagen
def _endwagen(w, N, name, ka, sch, tueren):
    M, hu, au, f = N.M, N.hu, N.au, w.f; sp = MA.S_TUER; zt = EIN; L = RA.SAEULE_L; sv, sh = sp - MA.TUER_B / 2 - L, sp + MA.TUER_B / 2 + L          # Türraum 11,09 bis 13,17
    s1, s2 = 10.390, 10.740; sr = sh + .640; spod = 17.100; ys = .470; n = k = 0
    # Böden: Hochflur, drei Stufen, Türraum, Rampe, Niederflur, Podest
    bx = lambda a, b, y=RA.yb(NF): box(min(f(a), f(b)), -y, max(f(a), f(b)), y); R.boden(hu, M, bx(S_RW - .06, s1, RA.yb(HF)), HF); st = (HF - zt) / 3
    for i, (a, b) in enumerate(((s1, s2), (s2, sv))): R.boden(hu, M, bx(a, b, ys), HF - (i + 1) * st, "boden_dunkel")
    for i, a in enumerate((s1, s2, sv)): z = HF - i * st; senkrecht(hu, M["boden_dunkel"], [(f(a), -ys), (f(a), ys)], z - st, z, (f(a + 5), 0), .5); RA.kante(hu, M, f(a), -ys, ys, z, -1)
    R.boden(hu, M, bx(s1, 10.424, RA.yb(HF)).difference(box(-99, -ys, 99, ys)), HF)          # Hochflur neben der ersten Stufe bis an die Schränke
    RA.rampe(hu, M, f(sr), f(sh), NF, zt); R.boden(hu, M, bx(sr, spod), NF); RA.podeste(hu, M, f(spod), f(S_END), GANG, PODEST, auf=(f(spod), NF, f(spod + 1.240))); _podeststirn(hu, M, f(spod), 1, NF); tuerraum(N, w, sch, zt)
    # Wände und Decke
    RA.decke(hu, N.li, M, f(S_END), f(S_RW))
    for side in (1, -1):
        wandzug(N, w, side, 0, 0, HF, S_RW, 10.420, ablage=2.990); wandzug(N, w, side, 0, 0, NF, sh, spod, ablage=2.620); wandzug(N, w, side, 0, 0, PODEST, spod, S_END, ablage=2.800)
        RA.schrank(hu, M, f(10.420), f(sv - .005), side, ys, zt, HF + 1.02, -1, papier=side > 0); g = RA._querschnitt(side, ys + .03, HF + 1.05, 2.98); [ebene_x(N.gl, M["glas_innen"], g, f(10.440) + e * .004, e) for e in (1, -1)]; _wandstueck(hu, M, side, f(sv), f(10.420), HF + 1.02)
        for s, z in ((10.440, HF), (sv - .03, zt)): RA.stange_senkrecht(au, M, f(s), side * (ys + .02), z)
        tube(au, M["stange"], bau.fillet_path([(f(10.440), side * (ys + .02), HF + .92), (f(10.560), side * (ys - .035), HF + .92), (f(sv - .16), side * (ys - .035), zt + .92), (f(sv - .03), side * (ys + .02), zt + .92)], .05, 3), .0150, 8)
    tueren.append(fuehrerstandswand(N, w, sch, name, ka)); RA.endwand(hu, N.zv, N.sm, M, sch, f(S_END), 1, .850, GANG)
    # Sitze
    if w.erste:
        n += reihen(N, w, [(4.570, 1), (6.490, -1)], HF, 1); n += reihen(N, w, [(6.620, 1), (8.520, -1), (9.420, -1), (10.320, -1)], HF); tueren.append(klassenwand(N, w, sch, name, ka, 6.555))
    else: n += reihen(N, w, [(4.560, 1), (5.360, 1), (6.160, 1), (7.920, -1), (8.720, -1), (9.520, -1), (10.320, -1)], HF)
    n += reihen(N, w, [(17.150, 1), (18.850, -1), (19.630, -1)], PODEST)
    # Mehrzweckbereich mit Klappsitzen
    q = [14.080 + .505 * i for i in range(6)]
    for side in (1, -1):
        k += klappsitze(N, w, q, side, NF); RA.trennwand(au, N.gl, M, f(spod), side, GANG_Y, NF, NF + 1.18, 2.560); _anlehnstange(N, w, side, q[0] - .25, q[-1] + .25, NF); ausgangszeichen(N, w, sch, side, 16.90, 2.760, -1); ausgangszeichen(N, w, sch, side, 8.570, 2.420, 1)
    [sch.innen(N.sm, "mehrzweck", (f(15.255), q * (wy(2.76) - .003), 2.760), (q, 0, 0), Z_, (0, -q, 0), .8) for q in (1, -1)]; R.doppelmonitor(au, N.dm, M, sch, f(13.60), RA.Z_D - .006); R.schlaufen(au, M, f(16.60), 5, .50, RA.Z_D - .012); return n, k


GANG_Y = 0.330                        # halbe Gangbreite an Podesten und Trennwänden


def _podeststirn(hu, M, x, d, z0):
    """Stirnflächen der Podeste über dem Boden z0; d = Richtung (x) zur tieferen Seite."""
    yb = RA.yb(z0)
    for y0, y1, z in ((GANG_Y, yb, PODEST), (-yb, -GANG_Y, PODEST)): senkrecht(hu, M["boden_dunkel"], [(x, y0), (x, y1)], z0, z, (x + d * 5, (y0 + y1) / 2), .5)


def _wandstueck(hu, M, side, xa, xb, z0):
    a, b = sorted((xa, xb)); RA.wand(hu, M, side, a, b, z0)


def _anlehnstange(N, w, side, sa, sb, z0, z=.94):
    """Waagerechte Haltestange vor den Fenstern des Mehrzweckbereichs (über den Klappsitzen)."""
    y = float(wy(z0 + 1.12)); a, b = sorted((w.f(sa), w.f(sb))); zz = z0 + 1.155; tube(N.au, N.M["stange"], bau.fillet_path([(a, side * y, zz), (a, side * (y - .070), zz), (b, side * (y - .070), zz), (b, side * y, zz)], .045, 3), .0150, 8)
    for x in np.linspace(a, b, 4)[1:-1]: tube(N.au, N.M["stange"], np.array([(x, side * (y + .002), zz), (x, side * (y - .070), zz)]), .010, 6)


def fuehrerstandswand(N, w, sch, name, ka):
    """Rückwand des Führerstands: Drehtür mit Fenster, Laufschrift darüber, Aushänge. Tür als eigenes Objekt."""
    M, hu = N.M, N.hu; x = w.f(S_RW); xk = w.f(S_RW - .050); q = RA.deckenumriss(unten=HF); t = rrect(-.325, HF - .2, .325, HF + 1.900, .05, 4); ebene_x(hu, M["innen_wand"], q.difference(t), x, -1); ebene_x(hu, M["tf_wand"], RA.deckenumriss(unten=HF - .22).buffer(.02).difference(t), xk, 1); ra = t.buffer(.026, join_style=1).difference(t).intersection(box(-9, HF, 9, 9)); platte_x(hu, M["saeule"], ra, x, -.014); platte_x(hu, M["saeule"], ra, xk, .012); extrude_2d(hu, M["saeule"], t.buffer(.0015).difference(t).intersection(box(-9, HF, 9, 9)), .050, plane_map((x, 0, 0), Y_, Z_, X_))
    mb = MeshBuilder(); g = rrect(-.321, HF + .010, .321, HF + 1.896, .046, 4); fe = rrect(-.180, HF + 1.080, .180, HF + 1.700, .04, 4); xm = (x + xk) / 2; extrude_2d(mb, M["innen_wand"], g.difference(fe), .036, plane_map((xm - .018, 0, 0), Y_, Z_, X_))
    for e in (1, -1): ebene_x(mb, M["innen_schwarz"], fe.buffer(.018).difference(fe), xm + e * .0186, e); ebene_x(mb, M["glas_hc"], fe, xm + e * .006, e)
    for e in (1, -1): add_box(mb, M["edelstahl"], (.008, .044, .200), (xm + e * .021, -.268, HF + 1.02), r=.003, seg=1); tube(mb, M["edelstahl"], np.array([(xm + e * .024, -.268, HF + 1.05), (xm + e * .060, -.268, HF + 1.05), (xm + e * .060, -.150, HF + 1.05)]), .0085, 8)
    c = np.array([xm, .318, HF]); mb.localize(c); o = mb.build(name + "_Fst_Tuer", None, ka); set_frame(o, c); o["drehen_z"] = math.radians(80); RA.laufschrift(N.au, N.zv, M, sch, x - .026, 0, 3.252, -1, .92); u, n = (0, -1, 0), (-1, 0, 0)          # öffnet in den Führerstand
    sch.innen(N.sm, "netzplan", (x - .002, .770, HF + 1.36), u, Z_, n, .80); sch.innen(N.sm, "nichtraucher", (x - .002, -.440, HF + 1.62), u, Z_, n, .9); sch.innen(N.sm, "loescher_r" if w.erste else "loescher_l", (x - .002, -.560, HF + 1.60), u, Z_, n, .8); return o


def klassenwand(N, w, sch, name, ka, s):
    """Glastrennwand zwischen 1. und 2. Klasse mit Glas-Drehtür."""
    M = N.M; x = w.f(s); ya = .365
    for side in (1, -1):
        RA.trennwand(N.au, N.gl, M, x, side, ya, HF, HF + .02, 3.300)
        for e in (1, -1): u = (0, e, 0); sch.innen(N.sm, "eins", (x + e * .0055, side * .800, HF + 1.52), u, Z_, (e, 0, 0), 1.2); sch.innen(N.sm, "glasband", (x + e * .0055, side * .800, HF + 1.08), u, Z_, (e, 0, 0), 1.35)
    z = 3.240; add_box(N.au, M["alu"], (.034, 2 * ya, .050), (x, 0, z + .025), r=.004, seg=1); mb = MeshBuilder(); g = box(-ya + .035, HF + .030, ya - .030, z - .010)
    for e in (1, -1): ebene_x(mb, M["glas_innen"], g, x + e * .004, e)
    for a, b, zz, h in ((-ya + .030, ya - .025, HF + .022, .045), (-ya + .030, ya - .025, z - .045, .035)): add_box(mb, M["alu"], (.026, b - a, h), (x, (a + b) / 2, zz + h / 2), r=.003, seg=1)
    for e in (1, -1): tube(mb, M["stange"], bau.fillet_path([(x + e * .008, -ya + .085, HF + .80), (x + e * .050, -ya + .085, HF + .80), (x + e * .050, -ya + .085, HF + 1.30), (x + e * .008, -ya + .085, HF + 1.30)], .025, 3), .0110, 8); sch.innen(N.sm, "glasband", (x + e * .0050, 0, HF + 1.08), (0, e, 0), Z_, (e, 0, 0), 1e-3)
    c = np.array([x, ya - .022, HF]); mb.localize(c); o = mb.build(name + "_Glastuer", None, ka); set_frame(o, c); o["drehen_z"] = math.radians(-84); return o


# ======================================================================= Mittelwagen
def _mittelwagen(w, N, name, ka, sch, tueren):
    M, hu, au, f = N.M, N.hu, N.au, w.f; zt = w.z_ein; L = RA.SAEULE_L; sp = w.s_tuer; sv, sh = sp - MA.TUER_B / 2 - L, sp + MA.TUER_B / 2 + L; e = MA.L_MW; pv, ph = 2.910, e - 2.910; n = k = 0; bx = lambda a, b, y=RA.yb(NF): box(min(f(a), f(b)), -y, max(f(a), f(b)), y)
    RA.decke(hu, N.li, M, f(e - S_VORN), f(S_VORN)); z1 = zt + (GANG - zt) / 2; RA.podeste(hu, M, f(S_VORN), f(pv), GANG, PODEST, auf=(f(pv), NF, f(pv - 1.240)) if w.wc else (f(pv), zt, f(pv - .620))); RA.podeste(hu, M, f(ph), f(e - S_VORN), GANG, PODEST, auf=(f(ph), z1, f(ph + .910)) if w.wc else (f(ph), NF, f(ph + 1.240))); tuerraum(N, w, sch, zt); RA.endwand(hu, N.zv, N.sm, M, sch, f(S_VORN), -1, .850, GANG); RA.endwand(hu, N.zv, N.sm, M, sch, f(e - S_VORN), 1, .850, GANG)
    offen = lambda side: (4.780, 6.900) if w.wc and side < 0 else None
    for side in (1, -1): wandzug(N, w, side, 0, 0, PODEST, S_VORN, pv, ablage=2.800); wandzug(N, w, side, 0, 0, PODEST, ph, e - S_VORN, ablage=2.800)
    n += reihen(N, w, [(.420, 1), (1.190, 1), (2.860, -1)], PODEST); n += reihen(N, w, [(e - 2.860, 1), (e - 1.190, -1), (e - .420, -1)], PODEST)
    if not w.wc:
        sr = sh + .640; _podeststirn(hu, M, f(pv), -1, zt); _podeststirn(hu, M, f(ph), 1, NF); RA.rampe(hu, M, f(sr), f(sh), NF, zt); R.boden(hu, M, bx(sr, ph), NF); q = [5.930, 6.430, 6.930 - .02]
        for side in (1, -1): wandzug(N, w, side, 0, 0, NF, sh, ph, ablage=2.620); k += klappsitze(N, w, q, side, NF); _anlehnstange(N, w, side, q[0] - .25, q[-1] + .20, NF); RA.trennwand(au, N.gl, M, f(7.190), side, GANG_Y, NF, NF + 1.18, 2.560); RA.trennwand(au, N.gl, M, f(ph), side, GANG_Y, NF, PODEST + .02, 2.700); RA.trennwand(au, N.gl, M, f(pv), side, GANG_Y, PODEST, PODEST + .95, 2.760, zboden=zt)
        n += reihen(N, w, [(7.235, 1), (8.035, 1), (8.835, 1), (10.650, -1), (11.450, -1), (12.250, -1), (13.050, -1)], NF); R.doppelmonitor(au, N.dm, M, sch, f(5.450), RA.Z_D - .006); R.doppelmonitor(au, N.dm, M, sch, f(12.70), RA.Z_D - .006); [ausgangszeichen(N, w, sch, side, 7.080, 2.760, -1) for side in (1, -1)]; [ausgangszeichen(N, w, sch, side, 11.250, 2.760, -1) for side in (1, -1)]; loescher(N, f(sh) - .005, .985, zt + .10, -1, -1); sch.innen(N.sm, "loescher_r", (f(sh) - .0010, 1.045, zt + .86), (0, -1, 0), Z_, (-1, 0, 0), .55)
    else: n2, k2 = _wc_wagen(w, N, name, ka, sch, tueren, sv, sh, pv, ph, zt); n += n2; k += k2
    return n, k


def _wc_wagen(w, N, name, ka, sch, tueren, sv, sh, pv, ph, zt):
    """Mittelteil des 443 2xx: Sitzgruppe, barrierefreies WC, Mehrzweckbereich mit zwei Rollstuhlplätzen, Einstieg in 0,6 m Höhe."""
    M, hu, au, f = N.M, N.hu, N.au, w.f; sr = sv - .620; bx = lambda a, b, y=RA.yb(NF): box(min(f(a), f(b)), -y, max(f(a), f(b)), y); n = k = 0; wa, we = 4.780, 6.900
    _podeststirn(hu, M, f(pv), -1, NF); R.boden(hu, M, bx(pv, sr), NF); RA.rampe(hu, M, f(sv), f(sr), zt, NF); z1 = zt + (GANG - zt) / 2; sa = sh - .150          # eine Stufe vom tiefen Einstieg, dann Rampe zum erhöhten Gang
    R.boden(hu, M, bx(sa, sh, 1.11), z1, "boden_dunkel"); senkrecht(hu, M["boden_dunkel"], [(f(sa), -1.11), (f(sa), 1.11)], zt, z1, (f(sa - 5), 0), .5); RA.kante(hu, M, f(sa), -1.11, 1.11, z1, 1);
    for side in (1, -1): hu.add(np.array([(f(sv) - .30, side * RA.yb(zt), zt - .01), (f(sv), side * RA.yb(zt), zt - .01), (f(sr), side * (RA.yb(NF) - .004), NF - .003), (f(sr), side * (RA.yb(NF) - .004), NF + .012), (f(sv) - .30, side * (RA.yb(NF) - .004), NF + .012)]), [(0, 1, 2, 3, 4)], M["boden_dunkel"], flip_to=np.tile([0, -side, 0.0], (5, 1)), uvs=np.array([(0, 0), (.6, 0), (1.8, .2), (1.8, .23), (0, .23)]))          # Sockel an der Rampe
    for side in (1, -1): senkrecht(hu, M["boden_dunkel"], [(f(sh), side * GANG_Y), (f(sh), side * RA.yb(zt))], zt, PODEST, (f(sh - 5), side), .5); RA.trennwand(au, N.gl, M, f(ph), side, GANG_Y, PODEST, PODEST + .95, 2.760, zboden=z1); RA.trennwand(au, N.gl, M, f(pv), side, GANG_Y, NF, PODEST + .02, 2.700)
    wandzug(N, w, 1, 0, 0, NF, pv, sv, ablage=None); RA.ablage(au, N.gl, M, 1, f(wa) + .03, f(pv) - .03, 2.620); wandzug(N, w, -1, 0, 0, NF, pv, wa, ablage=2.620); wandzug(N, w, -1, 0, 0, NF, we, sv)
    n += reihen(N, w, [(2.960, 1), (4.700, -1)], NF); tueren.append(wc(N, w, sch, name, ka, wa, we)); k += klappsitze(N, w, [5.330, 5.835, 6.340], 1, NF); q = [7.250 + .505 * i for i in range(6)]; k += klappsitze(N, w, q, 1, NF); _anlehnstange(N, w, 1, q[0] - .25, q[-1] + .25, NF); k += klappsitze(N, w, [9.420, 9.925], -1, NF); _anlehnstange(N, w, -1, 7.10, 10.18, NF)
    # Rollstuhlplätze: Zeichen, Sprechstelle, Bodenzeichen
    y = float(wy(NF + 1.55)) - .003
    for s in (7.120, 8.970): sch.innen(N.sm, "rolli", (f(s), -y, NF + 1.56), (-1, 0, 0), Z_, (0, 1, 0), 1.0)
    for s in (7.65, 8.60): sch.innen(N.sm, "rolli_boden", (f(s), -.83, NF + .002), (0, 1, 0), (-1, 0, 0), Z_, 1.0)
    ys = float(wy(NF + 1.10)); add_box(hu, M["innen_grau"], (.110, .016, .180), (f(8.970), -ys + .006, NF + 1.12), r=.006, seg=1); sch.innen(N.sm, "sprechstelle", (f(8.970), -ys + .0152, NF + 1.12), (-1, 0, 0), Z_, (0, 1, 0), .92); T = mat4(bau.frame_from_axis((0, 1, 0)), (f(8.970), -ys + .015, NF + 1.082)); add_lathe(hu, M["gruen"], [(0, .009), (.016, .008), (.020, 0.0)], 14, T)
    R.doppelmonitor(au, N.dm, M, sch, f(10.55), RA.Z_D - .006); R.doppelmonitor(au, N.dm, M, sch, f(3.83), RA.Z_D - .006); R.schlaufen(au, M, f(10.10), 5, .50, RA.Z_D - .012); sch.innen(N.sm, "mehrzweck", (f(9.035), wy(2.70) - .003, 2.700), (1, 0, 0), Z_, (0, -1, 0), .8); [ausgangszeichen(N, w, sch, side, 6.990, 2.700, 1) for side in (1,)]
    yw = float(wy(NF + 1.45)) - .003; sch.innen(N.sm, "netzplan", (f(6.690 - .02), yw, NF + 1.560), (1, 0, 0), Z_, (0, -1, 0), .85); sch.innen(N.sm, "plakat", (f(5.050), yw, NF + 1.560), (1, 0, 0), Z_, (0, -1, 0), .85); return n, k


# ======================================================================= WC
def wc(N, w, sch, name, ka, sa, sb):
    """Barrierefreies WC zwischen s = sa und sb an der rechten Wagenseite; mechanische Schiebetür zum Mehrzweckbereich.
    Lokale Koordinaten: p längs (0 an sa, nach hinten), q quer (0 an der Außenwand), z über Schienenoberkante."""
    M = N.M; H, A, L = (MeshBuilder() for _ in range(3)); P, Q = sb - sa, 1.840; z0, zd = NF, 2.900; d = .040; yw = float(wy(1.9)); T = np.array([[-1.0, 0, 0, w.f(sa)], [0, 1.0, 0, -yw], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]); wi, wa = M["innen_wand"], M["innen_grau"]; q0, q1 = .930, 1.790; zt = z0 + 2.020          # Türöffnung q0 bis q1
    r = .09; ecke = [(P - r + r * math.sin(t), Q - r + r * math.cos(t)) for t in np.linspace(0, math.pi / 2, 7)]; zo = 3.300
    quer = lambda o, b, h: Polygon([(yw - float(wy(min(z, 3.20))) - o, z) for z in np.append(np.arange(z0, h, .10), h)] + [(b, h), (b, z0)]).buffer(0)          # Querschnitt bis knapp hinter die Wandverkleidung
    ebene_x(H, wi, quer(.012, Q, zo), 0, -1); senkrecht(H, wi, [(0, Q), (P - r + .002, Q)], z0, zo, (1, 9)); R.bogenwand(H, wi, np.array(ecke[:-1] + [ecke[-1]]), z0, zo, -1.0); ebene_x(H, wi, quer(.012, Q - r + .002, zo).difference(box(q0, z0 - 1, q1 - .04, zt)), P, 1)
    ii = [(d, .02), (d, Q - d), (P - d, Q - d), (P - d, .02)]; senkrecht(H, wa, ii[1:3], z0, zd, (P / 2, Q / 2)); ebene_x(H, wa, quer(.0, Q - d, zd), d, 1); ebene_x(H, wa, quer(.0, Q - d, zd).difference(box(q0, z0 - 1, q1 - .04, zt)), P - d, -1); qu, qd = yw - float(wy(z0)), yw - float(wy(zd)); form = Polygon(ii).buffer(0); ebene_z(H, M["boden_dunkel"], Polygon([(d, qu), (d, Q - d), (P, Q - d), (P, qu)]), z0 + .003, 1, .5); ebene_z(H, M["innen_decke"], Polygon([(d, qd), (d, Q - d), (P - d, Q - d), (P - d, qd)]), zd, -1); ebene_z(L, M["innenlicht"], box(P / 2 - .55, .95, P / 2 + .55, 1.15), zd - .004, -1)
    zz = np.linspace(z0, zd, 9); f = np.array([yw - float(wy(min(z, RA.Z_K))) for z in zz]); G = np.array([[(p, a + .010, z) for a, z in zip(f, zz)] for p in (d, P - d)]); H.add(G.reshape(-1, 3), [(i, i + 1, 9 + i + 1, 9 + i) for i in range(8)], wa, flip_to=np.tile([0, 1.0, 0], (18, 1)))          # Außenwand
    for a, b in (((P, q0), (P - d, q0)), ((P, q1 - .04), (P - d, q1 - .04))): senkrecht(H, M["alu"], [a, b], z0, zt, (P - d / 2, (q0 + q1) / 2))
    quader(H, M["alu"], (P - d, P), (q0, q1 - .04), (zt, zt + .012)); quader(H, M["alu"], (P + .004, P + .070), (.020, q1 + .010), (zt + .010, zt + .085), r=.006)          # Laufschiene
    # Becken an der Wand p = 0, Waschtisch an der Außenwand, Spiegel, Griffe
    kl = MeshBuilder(); K = lambda s: np.array([(s * .205 * math.sin(t) * (1.0 if math.cos(t) < 0 else .92), -s * .29 * math.cos(t) * (1.0 if math.cos(t) > 0 else .80)) for t in np.linspace(0, 2 * math.pi, 17)]); ring = [(.82, 0.0), (.86, .14), (1.0, .40), (1.0, .435), (.95, .445), (.74, .445), (.70, .42), (.45, .22), (.20, .16)]
    gitter(kl, np.array([np.column_stack([K(s), np.full(17, z)]) for s, z in ring]), M["edelstahl"], None, (False, True), 0.0); gitter(kl, np.array([np.column_stack([K(s), np.full(17, z)]) for s, z in ((.98, .449), (.98, .470), (.60, .478), (.05, .478))]), M["keramik"], None, (False, True), 0.0); quader(kl, M["edelstahl"], (-.19, .19), (.20, .37), (0, .445), r=.02)
    B = np.eye(4); B[:3, :3] = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]; B[:3, 3] = (d + .365, 1.050, z0); A.extend(kl, B); quader(A, wi, (d, d + .100), (.62, 1.48), (z0, z0 + 1.10), r=.006)
    g = bau.smooth_poly([(1.02, .03), (1.02, .420), (1.62, .420), (1.62, .03)], .06, 4).union(box(1.02, -.02, 1.62, .15)); bec = rrect(1.12, .110, 1.52, .360, .09, 4); R.saeulenkoerper(A, M["keramik"], g.difference(bec), z0 + .80, z0 + .845); R.saeulenkoerper(A, M["keramik"], g.buffer(-.030), z0 + .68, z0 + .80); ebene_z(A, M["keramik"], bec, z0 + .802, 1); tube(A, M["edelstahl"], bau.fillet_path([(1.32, .065, z0 + .84), (1.32, .065, z0 + .98), (1.32, .190, z0 + .965)], .03, 3), .012, 8)
    quader(A, M["spiegel"], (1.04, 1.60), (.050, .058), (z0 + 1.05, z0 + 1.80)); quader(A, M["edelstahl"], (1.68, 1.90), (.040, .150), (z0 + 1.05, z0 + 1.38), r=.012); quader(A, M["edelstahl"], (.66, .86), (.040, .130), (z0 + .78, z0 + 1.00), r=.012); quader(A, M["edelstahl"], (1.70, 1.96), (.045, .300), (z0 + .02, z0 + .52), r=.012)
    for p in ([(d + .10, .690, z0 + .78), (d + .80, .690, z0 + .78), (d + .80, .690, z0 + .64), (d + .10, .690, z0 + .64)], [(d + .10, 1.410, z0 + .78), (d + .80, 1.410, z0 + .78), (d + .80, 1.410, z0 + .64), (d + .10, 1.410, z0 + .64)], [(.98, .03, z0 + .92), (.98, .110, z0 + .92), (.98, .110, z0 + 1.45), (.98, .03, z0 + 1.45)]): R.handlauf(A, M, p, .0155, ecke=.045)
    C = mat4(bau.frame_from_axis(X_), (d + .100, 1.300, z0 + .98)); add_lathe(A, M["innen_blau"], [(.028, .008), (.040, .006), (.044, 0.0)], 16, C); C = mat4(bau.frame_from_axis((0, -1, 0)), (.95, Q - d, z0 + .50)); add_lathe(A, M["rot_notruf"], [(0.0, .012), (.022, .010), (.030, 0.0)], 14, C)
    for p in (1.50, 1.64): cylinder(A, M["schraube"], (p, Q - d, z0 + 1.65), (p, Q - d - .040, z0 + 1.65), .011, 8)
    for m, t in ((N.hu, H), (N.li, L), (N.au, A)): m.extend(t, T)
    e = np.array([w.f(sa) - P - .0015, 0, 0]); sch.innen(N.sm, "wc", e + [0, -yw + .62, z0 + 1.62], (0, -1, 0), Z_, (-1, 0, 0), 1.0); sch.innen(N.sm, "wc_rolli", e + [0, -yw + .62, z0 + 1.50], (0, -1, 0), Z_, (-1, 0, 0), 1.0); yo = -yw + Q + .0015; sch.innen(N.sm, "nichtraucher", (w.f(sa + .55), yo, z0 + 1.55), (-1, 0, 0), Z_, (0, 1, 0), 1.0); sch.innen(N.sm, "wc", (w.f(sb - .35), yo, z0 + 1.62), (-1, 0, 0), Z_, (0, 1, 0), 1.0)
    # Schiebetür: läuft außen vor der Wand zur Fahrzeugseite
    D = MeshBuilder(); xa = w.f(sa) - P; a, b = -yw + q0 - .035, -yw + q1 - .005; add_box(D, M["innen_wand"], (.030, b - a, 2.030), (xa - .026, (a + b) / 2, z0 + .014 + 1.015), r=.004, seg=1)
    for n in (1, -1): add_box(D, M["edelstahl"], (.006, .060, .180), (xa - .026 - n * .017, b - .075, z0 + 1.02), r=.003, seg=1); add_lathe(D, M["edelstahl"], [(0, .046), (.018, .044), (.023, .034), (.016, .022), (.010, .003)], 14, mat4(bau.frame_from_axis((-n, 0, 0)), (xa - .026 - n * .019, b - .075, z0 + 1.04)))
    c = np.array([xa - .026, (a + b) / 2, z0]); D.localize(c); o = D.build(name + "_WC_Tuer", None, ka); set_frame(o, c); o["oeffnen_schieben"] = [0.0, -.840, 0.0]; return o
