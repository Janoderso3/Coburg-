"""Fahrgastraum des Talent 2 als Franken-Thüringen-Express nach den Pressefotos vom 11.09.2012 und weiteren Fotos der Baureihe:
Hochflur hinter dem Führerstand mit drei Stufen zum Türraum, kurze Rampe zum Niederflurteil, Sitzpodeste mit Rampe im Gang über den
Jakobsdrehgestellen, 1. Klasse mit Glastür im Wagen 442 7xx, barrierefreies WC mit runder Schiebetür, Rollstuhl- und Fahrradplätze im
Wagen 443 2xx. s = Abstand hinter der Kupplungsebene bzw. der Mitte des vorderen Übergangs; Sitzreihen: (s der Lehnenrückseite,
Blickrichtung +1 = nach hinten). Was gemessen und was angenommen ist, steht in der README."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen442 as FL
import bau
import masse442 as MA
import raum442 as RA
import raumhc as R
import sitze442 as SI
import sitzehc as SH
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, set_frame, plane_map, extrude_2d, fillet_path
from raum442 import X_, Y_, Z_, TIEF, HOCH, FST, Y_S, Y_ST, ebene_x, ebene_z, quader, platte_x, senkrecht, wy, yb
from sitze612 import gitter

NF, HF, EIN = MA.Z_NF, MA.Z_HF, MA.Z_EIN
GANG, PODEST, E_POD = RA.Z_GANG, 1.070, 2.950          # Gang und Sitzpodest über den Jakobsdrehgestellen, Vorderkante ab Übergangsmitte
S_RW, S_KANTE, E_WAND = 4.500, 10.500, 0.360          # Rückwand Führerstand, Blende über den Stufen, Endwand ab Übergangsmitte
TR = 0.900                            # Türmitte bis zu den Trennscheiben des Türraums
_GR = {}


def rund(z0): return float(wy(z0 + .295)) - .024          # Vorderkante der Trägerschiene über dem Boden z0


# ======================================================================= Einrichtung
def reihen(N, w, rows, z0, kl=2, seiten=(1, -1), stoff="stoff2", tisch=True):
    """Sitzreihen neben dem Gang mit Klapptischen, Tischen in den Sitzgruppen und Haltegriffen. Rückgabe: Zahl der Plätze."""
    n = 0; wa = rund(z0); M = N.M if stoff == "stoff2" else dict(N.M, stoff2=N.M[stoff])
    for s, d in rows:
        hinten = any(e == d and .6 < (s - q) * d < 1.0 for q, e in rows)          # Reihe dahinter: Klapptisch und Netz
        for side in seiten:
            k = (kl, stoff, round(wa, 3), hinten); g = _GR.get(k)
            if g is None: g = _GR[k] = SI.gruppe(M, kl, wa, hinten)
            T = np.diag([-float(d), float(side), 1.0, 1.0]); T[:3, 3] = (w.f(s), 0, z0); N.sz.extend(g, T); n += 2
    for (a, d), (b, e) in zip(rows[:-1], rows[1:]):
        if tisch and d == 1 and e == -1:
            for side in seiten: T = np.diag([1.0, float(side), 1.0, 1.0]); T[:3, 3] = (w.f((a + b) / 2), 0, z0); N.au.extend(SI.tisch(N.M, float(wy(z0 + .55))) if kl == 2 else SI.tisch_erste(N.M, float(wy(z0 + .55))), T)
    return n


def klappsitze(N, w, s, side, z0):
    """Klappsitze längs an der Seitenwand."""
    k = _GR.setdefault("klapp", None) or SI.klappsitz(N.M); _GR["klapp"] = k; y = float(wy(z0 + .55))
    for q in s: T = np.eye(4); T[:3, :3] = np.column_stack([[0, -side, 0], [1, 0, 0], Z_]); T[:3, 3] = (w.f(q), side * (y - .012), z0); N.sz.extend(k, T)
    a, b = sorted((w.f(s[0] - .225), w.f(s[-1] + .225))); quader(N.hu, N.M["sitz_rahmen"], (a, b), (side * (y - .010), side * (y + .05)), (z0 + .44, z0 + .92), r=.006); return len(s)


class Netze:
    def __init__(self, M): self.M = M; self.hu, self.li, self.sz, self.au, self.gl, self.sm, self.dm, self.zv = (MeshBuilder() for _ in range(8))


def baue_innen(w, M, name, ka, sch):
    """Fahrgastraum eines Wagens unter dem Kastenknoten ka. Rückgabe: bewegliche Innentüren."""
    N = Netze(M); tueren = []; n, k = (_endwagen if w.end else _wc_wagen if w.wc else _mittelwagen)(w, N, name, ka, sch, tueren)
    for nm, m in dict(Innen=N.hu, Innenlicht=N.li, Sitze=N.sz, Ausstattung=N.au, Innenglas=N.gl, Innenschilder=N.sm, Anzeigen_innen=N.dm, Innen_Laufschrift=N.zv).items():
        if len(m): o = m.build(f"{name}_{nm}", None, ka)
        if len(m) and nm == "Innen_Laufschrift": o["zugziel_zeilen"] = sch.zeilen
    print(f"  Innen {name}: {n} Sitze, {k} Klappsitze, Dreiecke {sum(SH.flaechen(m) for m in (N.hu, N.li, N.sz, N.au, N.gl, N.sm, N.dm, N.zv))} (Sitze {SH.flaechen(N.sz)}, Wände {SH.flaechen(N.hu)}, Ausstattung {SH.flaechen(N.au)})", flush=True); return tueren


# ======================================================================= gemeinsame Teile
def wandzug(N, w, side, z0, sa, sb, D=TIEF, sims=True):
    """Seitenwand von s = sa bis sb mit Fenstern, im Niederflurteil mit der Leiste über den Fenstern."""
    x0, x1 = sorted((w.f(sa), w.f(sb))); F = RA.abschnitt(N.hu, N.M, w, side, x0, x1, z0, D)
    if D is TIEF and sims: RA.sims(N.au, N.M, side, x0, x1)
    return F


def ablage_tief(N, w, side, felder):
    """Ablage über den Niederflurplätzen: Felder von 2,09 m, beginnend 2,1 m vor dem Übergang (Pressefoto)."""
    RA.ablage(N.au, N.M, side, [tuple(sorted((w.f(a), w.f(b)))) for a, b in felder], .890, 2.705, 1.250, 2.655)


def fensterzubehoer(N, w, sch, side, s):
    """Steckdose und Nothammer mit Hinweis an einem Fensterpfeiler (Pressefoto 1. Klasse)."""
    M = N.M; x = w.f(s); RA.steckdose(N.au, M, side, x - .16); z = 2.360; y = float(wy(z)); quader(N.au, M["griff_rot"], (x + .100, x + .150), (side * (y + .004), side * (y - .034)), (z - .085, z + .085), r=.008); quader(N.au, M["innen_schwarz"], (x + .092, x + .158), (side * (y + .002), side * (y - .026)), (z + .070, z + .110), r=.006)
    for k, h in (("hammer", -.150), ("notausstieg", -.215)): zz = z + h; sch.innen(N.sm, k, (x + .125, side * (float(wy(zz)) - .003), zz), (side, 0, 0), Z_, (0, -side, 0), .75)


def tuerraum(N, w, sch, la, lb, sa, sb):
    """Türraum: Schränke beidseits der Tür (la, lb = Tiefe nach vorn und nach hinten), Türkopf, Schwelle, Matten, Boden von s = sa bis sb.
    Notbremse, Notentriegelung und Sprechstelle sitzen am vorderen Schrank, am hinteren der gelbe Aufkleber."""
    M = N.M; x0, x1 = w.tuer; c = (x0 + x1) / 2; z0 = w.z_ein
    for side in (1, -1):
        RA.tuerschrank(N.hu, N.sm, M, sch, side, x1, 1, z0, la); RA.tuerschrank(N.hu, N.sm, M, sch, side, x0, -1, z0, lb, False); RA.tuerkopf(N.hu, N.li, M, side, x0 - .030, x1 + .030, w.tuer); RA.schwelle(N.hu, M, side, c, z0)
    y = float(FL.W(z0)) - .070; R.boden(N.hu, M, box(min(w.f(sa), w.f(sb)), -y, max(w.f(sa), w.f(sb)), y), z0, "boden_dunkel"); RA.matten(N.hu, M, x0 - .10, x1 + .10, z0)


def schrankseite(N, x, d, z0, D=TIEF, zo=None):
    """Cremefarbene Seite der Türschränke zum Sitzraum; d = Blickrichtung (x)."""
    for side in (1, -1): ebene_x(N.hu, N.M["innen_wand"], RA.querschnitt(side, Y_S, z0, D, 0.0, zo), x, d)


def stangenpaar(N, w, s1, s2, z1, z2, ys=(Y_ST, Y_ST), zg=(None, None)):
    """Haltestangen mit Glasscheiben an beiden Enden des Türraums, unter der Decke durch ein waagerechtes Rohr verbunden."""
    M = N.M
    for side in (1, -1):
        E = []
        for s, z, y0, g in ((s1, z1, ys[0], zg[0]), (s2, z2, ys[1], zg[1])): RA.glasstange(N.au, N.gl, M, w.f(s), side, z, TIEF, g, y0); p = RA.stangenlinie(z, TIEF, y0); E.append((w.f(s), side * float(np.interp(2.735, p[:, 1], p[:, 0])), 2.735))
        tube(N.au, M["stange"], np.array(E), .0155, 10)


def rampe_innen(N, w, s0, z0):
    """Kurze Rampe im Gang vom Türraum (z0) zum Niederflurboden, daneben liegt der Boden schon tief."""
    M, f = N.M, w.f; RA.rampe(N.hu, M, [(f(s0), .470, z0), (f(s0 + .720), .550, NF)], NF); RA.querleiste(N.hu, M, f(s0 + .012), .470, z0, .030)
    for side in (1, -1): senkrecht(N.hu, M["sockel"], [(f(s0), side * .470), (f(s0), side * yb(NF))], NF - .01, z0, (f(s0 + 5), side)); ebene_z(N.hu, M["innen_kante"], box(f(s0) - .002, min(side * .470, side * 1.3), f(s0) + .030, max(side * .470, side * 1.3)), z0 + .003, 1)


def lueftung(N, x0, x1):
    """Schräge Luftkästen in der Kehle vor der Blende über den Stufen mit dunklen Schlitzen (Pressefotos)."""
    M = N.M; p = [(.560, 3.215), (.590, 3.150), (.830, 2.895), (.850, 2.880), (.850, 3.200)]
    for side in (1, -1):
        g = Polygon([(side * a, b) for a, b in p]); extrude_2d(N.hu, M["innen_wand"], g, x1 - x0, plane_map((x0, 0, 0), Y_, Z_, X_)); a, b = np.array(p[1]), np.array(p[2]); t = (b - a) / np.linalg.norm(b - a); n = np.array([t[1], -t[0]]); n = n if n[1] < 0 else -n
        for i in range(4): q = a + (b - a) * (.20 + .20 * i) + n * .0008; add_box(N.hu, M["innen_schwarz"], (x1 - x0 - .08, .012, .001), ((x0 + x1) / 2, side * q[0], q[1]), rot=np.column_stack([X_, [0, side * t[0], t[1]], np.cross(X_, [0, side * t[0], t[1]])]))


# ======================================================================= Endwagen
def _endwagen(w, N, name, ka, sch, tueren):
    M, hu, au, f = N.M, N.hu, N.au, w.f; c = MA.S_TUER; sv, sh = c - TR, c + TR; pod, end = MA.L_EW - E_POD, MA.L_EW - E_WAND; sx = (sv - .600, sv - .300, sv); hb = (.420, .445, .470); n = k = 0
    # Böden: Hochflur mit Stufen und Sockeln, Türraum, Rampe, Niederflur, Podest
    R.boden(hu, M, box(f(S_KANTE), -yb(HF), f(S_RW - .05), yb(HF)).union(box(f(sx[0]), -Y_S - .01, f(S_KANTE) + .01, Y_S + .01)), HF); RA.stufen(hu, M, f, EIN, HF, sx, hb, Y_S + .01)
    for s in (1, -1): R.boden(hu, M, Polygon([(f(sx[0]) + .002, s * hb[0]), (f(sv), s * hb[2]), (f(sv), s * (Y_S + .01)), (f(sx[0]) + .002, s * (Y_S + .01))]), HF)
    tuerraum(N, w, sch, c - MA.TUER_B / 2 - S_KANTE, TR - MA.TUER_B / 2, sv - .06, sh); rampe_innen(N, w, sh, EIN); R.boden(hu, M, box(f(pod), -yb(NF), f(sh), yb(NF)), NF); RA.podest(hu, M, f(MA.L_EW), 1, NF, GANG, PODEST, False)
    # Decken, Blende, Wände
    xb = f(S_KANTE); RA.decke(hu, N.li, M, HOCH, xb, f(S_RW), kuppel=(f(7.55),)); RA.decke(hu, N.li, M, TIEF, f(end), xb - .055, [(f(end), w.tuer[0] - .030), (w.tuer[1] + .030, xb - .055)], (f(c), f(18.95)))
    RA.blende(hu, N.sm, M, sch, xb, zeichen="weg_wc" if w.erste else "weg_vorn"); lueftung(N, xb, f(10.050)); schrankseite(N, xb, 1, HF, HOCH, 2.870); schrankseite(N, f(sh), -1, NF); RA.laufschrift(au, N.zv, M, sch, xb - .090, 0, 2.927, -1, .86, 3.000)
    for side in (1, -1):
        wandzug(N, w, side, HF, S_RW, S_KANTE, HOCH); wandzug(N, w, side, NF, sh, pod); wandzug(N, w, side, PODEST, pod, end); ablage_tief(N, w, side, [(13.780, 15.870), (15.870, 17.960)]); g = [(4.620, 5.600), (5.600, 6.580), (6.580, 7.500), (7.500, 8.440)] if w.erste else [(4.620 + .944 * i, 4.620 + .944 * (i + 1)) for i in range(6)]
        for q, m in ((g, "ablage_hell"),) + ((([(8.620, 9.452), (9.452, 10.284)], "ablage_hell"),) if w.erste else ()): RA.ablage(au, M, side, [tuple(sorted((f(a), f(b)))) for a, b in q], .690, 3.062, 1.120, 2.972, .026, .011, m, None)
        for s in (15.255, 17.345): fensterzubehoer(N, w, sch, side, s)
        y = side * 1.060; [sch.innen(N.sm, q, (xb + .002, y + e, 2.600), (0, 1, 0), Z_ if q != "pfeil_rot" else (0, 0, 1), (1, 0, 0), .95) for q, e in (("pfeil_rot", -.040), ("loescher", .040))]
    # Stufen: graue Platten auf den Sockeln mit Abfallbehälter, Glas, Bildschirm rechts, Faltblätter links, Handlauf
    for side in (1, -1):
        g = RA.spiegel(box(.530, HF, Y_S + .004, 1.930), side); platte_x(hu, M["saeule"], g, f(sv) + .010, .022); a, b = sorted((side * .610, side * .840)); RA.eimer(au, N.sm, M, sch, f(sv) + .009, -1, a, b, 1.510, 1.920)
    stangenpaar(N, w, sv, sh, HF + .008, EIN, (.492, Y_ST), (1.900, None)); RA.monitor(au, N.dm, M, sch, (f(sv) - .006, -.735, 2.235), (-1, 0, 0)); RA.prospekte(au, M, f(sv) - .004, -1, .700, 2.180); p = [(f(sx[0]) - .020, -(hb[0] + .024), HF), (f(sx[0]) - .020, -(hb[0] + .024), HF + .620), (f(sx[0]) - .090, -(hb[0] + .030), HF + .800), (f(sx[0]) - .210, -(hb[0] + .036), HF + .760), (f(sv), -.492, HF + .520)]; tube(au, M["stange"], fillet_path(p, .075, 4), .0165, 10)
    # Wände quer: Führerstand, Klassentrennung, Wagenende
    tueren.append(fuehrerstandswand(N, w, sch, name, ka)); RA.endwand(hu, N.sm, M, sch, f(end), 1, GANG - .02)
    # Sitze
    if w.erste: n += reihen(N, w, [(4.560, 1), (6.500, -1)], HF, 1); n += reihen(N, w, [(6.540, 1), (8.480, -1)], HF, 1); n += reihen(N, w, [(8.580, 1), (10.340, -1)], HF); tueren.append(klassenwand(N, w, sch, name, ka, 8.530))
    else: n += reihen(N, w, [(4.560, 1), (5.360, 1), (6.160, 1), (7.920, -1), (8.720, -1), (9.520, -1), (10.320, -1)], HF)
    n += reihen(N, w, [(13.840, 1), (14.680, 1), (15.510, 1), (17.190, -1)], NF); n += reihen(N, w, [(17.150, 1), (18.780, -1), (19.650, -1)], PODEST); k += sum(klappsitze(N, w, [13.420], side, NF) for side in (1, -1)); return n, k


def fuehrerstandswand(N, w, sch, name, ka):
    """Rückwand des Führerstands: Drehtür mit Fenster, Laufschrift darüber, Bildschirm und Aushänge. Tür als eigenes Objekt."""
    M, hu = N.M, N.hu; x = w.f(S_RW); xk = w.f(S_RW - .050); zt = HF + 1.735; t = rrect(-.325, HF - .2, .325, zt, .05, 4); ebene_x(hu, M["innen_wand"], HOCH.umriss(HF).difference(t), x, -1); ebene_x(hu, M["tf_wand"], FST.umriss(HF - .22).buffer(.02).difference(t), xk, 1); ra = t.buffer(.026, join_style=1).difference(t).intersection(box(-9, HF, 9, 9)); platte_x(hu, M["saeule"], ra, x, -.014); platte_x(hu, M["saeule"], ra, xk, .012); extrude_2d(hu, M["saeule"], t.buffer(.0015).difference(t).intersection(box(-9, HF, 9, 9)), .050, plane_map((x, 0, 0), Y_, Z_, X_))
    mb = MeshBuilder(); g = rrect(-.321, HF + .010, .321, zt - .004, .046, 4); fe = rrect(-.180, HF + .980, .180, HF + 1.560, .04, 4); xm = (x + xk) / 2; extrude_2d(mb, M["innen_wand"], g.difference(fe), .036, plane_map((xm - .018, 0, 0), Y_, Z_, X_))
    for e in (1, -1): ebene_x(mb, M["innen_schwarz"], fe.buffer(.018).difference(fe), xm + e * .0186, e); ebene_x(mb, M["glas_hc"], fe, xm + e * .006, e)
    for e in (1, -1): add_box(mb, M["edelstahl"], (.008, .044, .200), (xm + e * .021, -.268, HF + .960), r=.003, seg=1); tube(mb, M["edelstahl"], np.array([(xm + e * .024, -.268, HF + .990), (xm + e * .060, -.268, HF + .990), (xm + e * .060, -.150, HF + .990)]), .0085, 8)
    c = np.array([xm, .318, HF]); mb.localize(c); o = mb.build(name + "_Fst_Tuer", None, ka); set_frame(o, c); o["drehen_z"] = math.radians(80); RA.laufschrift(N.au, N.zv, M, sch, x - .034, 0, 3.110, -1, .84); u, n = (0, -1, 0), (-1, 0, 0)          # öffnet in den Führerstand
    RA.monitor(N.au, N.dm, M, sch, (x - .002, -.640, 2.640), n); sch.innen(N.sm, "netzplan", (x - .002, .770, HF + 1.330), u, Z_, n, .80); sch.innen(N.sm, "nichtraucher", (x - .002, -.440, HF + .960), u, Z_, n, .9); sch.innen(N.sm, "kamera", (x - .002, -.560, HF + .960), u, Z_, n, .8); return o


def klassenwand(N, w, sch, name, ka, s):
    """Glastrennwand zwischen 1. und 2. Klasse mit Glas-Drehtür."""
    M = N.M; x = w.f(s); ya = .365
    for side in (1, -1):
        RA.trennwand(N.au, N.gl, M, x, side, ya, HF, HOCH)
        for e in (1, -1): u = (0, e, 0); sch.innen(N.sm, "eins", (x + e * .0055, side * .720, HF + 1.420), u, Z_, (e, 0, 0), 1.0); sch.innen(N.sm, "glasband", (x + e * .0055, side * .770, HF + 1.080), u, Z_, (e, 0, 0), 1.25)
    z = 3.170; add_box(N.au, M["alu"], (.034, 2 * ya, .046), (x, 0, z + .023), r=.004, seg=1); mb = MeshBuilder(); g = box(-ya + .035, HF + .030, ya - .030, z - .010)
    for e in (1, -1): ebene_x(mb, M["glas_innen"], g, x + e * .004, e)
    for a, b, zz, h in ((-ya + .030, ya - .025, HF + .022, .045), (-ya + .030, ya - .025, z - .045, .035)): add_box(mb, M["alu"], (.026, b - a, h), (x, (a + b) / 2, zz + h / 2), r=.003, seg=1)
    for e in (1, -1): tube(mb, M["stange"], fillet_path([(x + e * .008, -ya + .085, HF + .80), (x + e * .050, -ya + .085, HF + .80), (x + e * .050, -ya + .085, HF + 1.30), (x + e * .008, -ya + .085, HF + 1.30)], .025, 3), .0110, 8)
    c = np.array([x, ya - .022, HF]); mb.localize(c); o = mb.build(name + "_Glastuer", None, ka); set_frame(o, c); o["drehen_z"] = math.radians(-84); return o


# ======================================================================= Mittelwagen
def _wagenenden(N, w, sch, tuer_vorn, stufe):
    """Beide Wagenenden eines Mittelwagens: Podeste, Endwände, Wände darüber. tuer_vorn: das vordere Podest grenzt an den Türraum."""
    M, hu, f, e = N.M, N.hu, w.f, MA.L_MW
    for d, xg, tuer in ((-1, f(0.0), tuer_vorn), (1, f(e), not tuer_vorn)): RA.podest(hu, M, xg, d, w.z_ein if tuer else NF, GANG, PODEST, tuer, stufe if tuer else None); RA.endwand(hu, N.sm, M, sch, xg + d * E_WAND, d, GANG - .02)
    for side in (1, -1): wandzug(N, w, side, PODEST, E_WAND, E_POD + (.030 if tuer_vorn else 0)); wandzug(N, w, side, PODEST, e - E_POD - (0 if tuer_vorn else .030), e - E_WAND)


def _podestglas(N, w, sch, s, d, z=PODEST + .014):
    """Abfallbehälter, Bildschirm (rechts) und Faltblätter (links) an den Scheiben zwischen Podest und Türraum; d = Richtung (x) zum Türraum."""
    M = N.M; x = w.f(s)
    for side in (1, -1): a, b = sorted((side * .610, side * .840)); RA.eimer(N.au, N.sm, M, sch, x + d * .006, d, a, b, 1.420, 1.840)
    r = -1 if d < 0 else 1; RA.monitor(N.au, N.dm, M, sch, (x + d * .006, r * .735, 2.180), (d, 0, 0)); RA.prospekte(N.au, M, x + d * .006, d, -r * .720, 2.120)


def _mittelwagen(w, N, name, ka, sch, tueren):
    M, hu, au, f = N.M, N.hu, N.au, w.f; c = w.s_tuer; e = MA.L_MW; sp, sh = E_POD + .030, c + TR; pod = e - E_POD; x0, x1 = w.tuer; n = k = 0
    _wagenenden(N, w, sch, True, None); tuerraum(N, w, sch, c - MA.TUER_B / 2 - sp, TR - MA.TUER_B / 2, E_POD - .02, sh); rampe_innen(N, w, sh, EIN); R.boden(hu, M, box(f(pod), -yb(NF), f(sh), yb(NF)), NF); RA.decke(hu, N.li, M, TIEF, f(e - E_WAND), f(E_WAND), [(f(e - E_WAND), x0 - .030), (x1 + .030, f(E_WAND))], (f(1.05), f(c), f(9.45), f(e - 1.05)))
    schrankseite(N, f(sp), 1, PODEST); schrankseite(N, f(sh), -1, NF); stangenpaar(N, w, sp, sh, PODEST + .014, EIN); _podestglas(N, w, sch, sp, -1); RA.laufschrift(au, N.zv, M, sch, f(sh + .050), 0, 2.900, -1, .90, 3.000)
    for side in (1, -1):
        wandzug(N, w, side, NF, sh, pod); ablage_tief(N, w, side, [(5.640 + 2.090 * i, 7.730 + 2.090 * i) for i in range(4)]); k += klappsitze(N, w, [5.220], side, NF)
        for s in (7.065, 11.240): fensterzubehoer(N, w, sch, side, s)
    n += reihen(N, w, [(.400, 1), (1.300, 1), (2.945, -1)], PODEST); n += reihen(N, w, [(5.700 + .837 * i, 1) for i in range(8)] + [(13.240, -1)], NF); n += reihen(N, w, [(13.200, 1), (14.830, -1), (15.700, -1)], PODEST); return n, k


WA_, WE_ = 4.780, 6.900               # WC-Kabine von/bis (s)


def _wc_wagen(w, N, name, ka, sch, tueren):
    """Wagen 443 2xx: Sitzgruppen, WC links, Rollstuhlplatz hinter dem WC, Fahrradplätze gegenüber, tiefer Einstieg."""
    M, hu, au, f = N.M, N.hu, N.au, w.f; c = w.s_tuer; e = MA.L_MW; zt = w.z_ein; sv, sp = c - TR, e - E_POD - .030; x0, x1 = w.tuer; sr = sv - .700; n = k = 0
    _wagenenden(N, w, sch, False, .750); tuerraum(N, w, sch, TR - MA.TUER_B / 2, sp - c - MA.TUER_B / 2, sv, sp + .05); RA.decke(hu, N.li, M, TIEF, f(e - E_WAND), f(E_WAND), [(f(e - E_WAND), x0 - .030), (x1 + .030, f(E_WAND))], (f(1.05), f(8.40), f(c), f(e - 1.05)))
    R.boden(hu, M, box(f(sr), -yb(NF), f(E_POD), yb(NF)), NF); RA.rampe(hu, M, [(f(sr), yb(NF), NF), (f(sv), yb(zt), zt)], None, kante=False); RA.querleiste(hu, M, f(sr), 1.30, NF, .030); RA.querleiste(hu, M, f(sv), 1.30, zt, .030)
    schrankseite(N, f(sv), 1, zt); schrankseite(N, f(sp), -1, PODEST); stangenpaar(N, w, sv, sp, zt, PODEST + .014); _podestglas(N, w, sch, sp, 1); RA.laufschrift(au, N.zv, M, sch, f(4.660), 0, 2.900, 1, .90, 3.000); RA.laufschrift(au, N.zv, M, sch, f(sv - .050), 0, 2.900, 1, .90, 3.000)
    wandzug(N, w, -1, NF, E_POD, sv); wandzug(N, w, 1, NF, E_POD, WA_); wandzug(N, w, 1, NF, WE_, sv)
    for side in (1, -1): RA.wand(hu, M, side, f(sv), f(sr), zt - .02, NF + .02); y = float(wy(NF)) - .070; senkrecht(hu, M["heizkanal"], [(f(sr), side * y), (f(sv), side * y)], zt - .01, NF + .01, (f(sv), 0)); ablage_tief(N, w, side, [(2.100, 4.190), (4.190, 4.740)])
    [fensterzubehoer(N, w, sch, side, 2.780) for side in (1, -1)]; [fensterzubehoer(N, w, sch, side, 9.035) for side in (1, -1)]
    # Sitze: Podeste, Sitzgruppe vor dem WC, rechts davon die Gruppe für Kinder mit Spieltisch
    n += reihen(N, w, [(.400, 1), (1.270, 1), (2.900, -1)], PODEST); n += reihen(N, w, [(13.155, 1), (14.800, -1), (15.700, -1)], PODEST); g = [(2.860, 1), (4.540, -1)]; n += reihen(N, w, g, NF, 2, (1,)); n += reihen(N, w, g, NF, 2, (-1,), "stoff_kinder", False)
    T = np.diag([1.0, -1.0, 1.0, 1.0]); T[:3, 3] = (f(3.700), 0, NF); au.extend(SI.tisch_spiel(M, sch, N.sm, float(wy(NF + .55))), T); sch.innen(N.sm, "spieltisch", (f(3.700), -.985, NF + .6215), (1, 0, 0), (0, 1, 0), Z_, 1.0)
    tueren.append(wc(N, w, sch, name, ka))
    # Rollstuhlplatz hinter dem WC: Klappsitze, Anprallbrett, Rufsäule
    k += klappsitze(N, w, [7.170 + .470 * i for i in range(4)], 1, NF) + klappsitze(N, w, [9.240, 9.710], 1, NF) + klappsitze(N, w, [10.480], 1, NF); _brett(N, w, 8.900); _rufsaeule(N, w, sch, 10.090); y = float(wy(NF + 1.40)) - .003
    [sch.innen(N.sm, "rolli", (f(s), y, NF + 1.400), (1, 0, 0), Z_, (0, -1, 0), .60) for s in (8.890, 9.190)]; _stellplatz(N, w, sch, 1, 7.050, 8.800, .560, "rolli_boden", (7.95,))
    # Fahrradplätze gegenüber: Klappsitze neben dem WC, danach Anlehnbügel mit Gurten
    k += klappsitze(N, w, [5.200 + .470 * i for i in range(8)], -1, NF); _radbuegel(N, w, 8.900, 11.060); _stellplatz(N, w, sch, -1, 8.800, sr, .600, "rad_boden", (9.250, 10.050)); return n, k


def _brett(N, w, s, y0=.450, y1=1.200, z0=NF + .280, z1=NF + .850):
    """Anprallbrett am Rollstuhlplatz: hellgraue Platte im orangen Rohrrahmen mit vier Haltern, Stange bis zur Decke, zwei Arme zur Wand."""
    M = N.M; x = w.f(s); r = .070; g = np.asarray(rrect(y0, z0, y1, z1, r, 5).exterior.coords)[:-1]; m = len(g); t = np.roll(g, -1, 0) - np.roll(g, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); o = np.stack([t[:, 1], -t[:, 0]], 1); G = np.array([np.column_stack([np.full(m, x + .0165 * math.sin(a)), g + o * .0165 * math.cos(a)]) for a in np.linspace(0, 2 * math.pi, 9)]).transpose(1, 0, 2); gitter(N.au, np.concatenate([G, G[:1]]), M["stange"], None, (True, True)); platte_x(N.au, M["abfall"], rrect(y0 + .012, z0 + .012, y1 - .012, z1 - .012, r - .012, 4), x - .006, .012); a, b = (y0 + y1) / 2, (z0 + z1) / 2
    for p, q in (((a, z1), (a, z1 - .120)), ((a, z0), (a, z0 + .120)), ((y0, b), (y0 + .100, b)), ((y1, b), (y1 - .100, b))): cylinder(N.au, M["stange"], (x, *p), (x, *q), .0125, 8); add_lathe(N.au, M["stange"], [(0, -.016), (.013, -.014), (.018, 0), (.013, .014), (0, .016)], 10, mat4(bau.frame_from_axis(X_), (x, *q)))
    ys = .700; tube(N.au, M["stange"], np.array([(x, ys, NF), (x, ys, z0)]), .0165, 10); tube(N.au, M["stange"], np.array([(x, ys, z1), (x, ys, TIEF.z(ys) + .003)]), .0165, 10); add_lathe(N.au, M["stange"], [(.0165, .016), (.032, .011), (.034, 0.0)], 14, mat4(np.eye(3), (x, ys, NF))); add_lathe(N.au, M["stange"], [(.0165, .070), (.0245, .060), (.0245, .010), (.0165, 0.0)], 12, mat4(np.eye(3), (x, ys, z1)))
    for z in (z0 + .140, z1 - .120): tube(N.au, M["stange"], np.array([(x, y1, z), (x, float(wy(z)) + .004, z)]), .0150, 8)


def _rufsaeule(N, w, sch, s):
    """Hellgraue Rufsäule am Rollstuhlplatz: Rollstuhlzeichen, blauer Taster, Gegensprechstelle, SOS (Fotos SIGNAL und Fischer)."""
    M = N.M; x = w.f(s); y = float(wy(NF + .80)); t = .130; g = bau.smooth_poly([(x - .150, NF + .300), (x + .150, NF + .300), (x + .150, NF + 1.180), (x + .110, NF + 1.260), (x - .150, NF + 1.260)], .030, 3); P = plane_map((0, y - t, 0), X_, Z_, Y_); extrude_2d(N.hu, M["monitor_weiss"], g, t + .007, P); extrude_2d(N.hu, M["innen_schwarz"], bau.smooth_poly([(x - .110, NF + 1.255), (x + .080, NF + 1.255), (x + .060, NF + 1.300), (x - .090, NF + 1.300)], .015, 3), .090, plane_map((0, y - t + .015, 0), X_, Z_, Y_)); yo = y - t - .0015; u, n = (1, 0, 0), (0, -1, 0)
    sch.innen(N.sm, "rolli", (x - .070, yo, NF + 1.165), u, Z_, n, .62); sch.innen(N.sm, "sprechstelle", (x + .060, yo, NF + 1.090), u, Z_, n, .95); T = mat4(bau.frame_from_axis(n), (x - .070, y - t, NF + 1.030)); add_lathe(N.hu, M["innen_blau"], [(0, .010), (.030, .009), (.036, .004), (.040, 0.0)], 18, T); add_lathe(N.hu, M["alu"], [(.036, .004), (.046, .003), (.048, 0.0)], 18, T); T = mat4(bau.frame_from_axis(n), (x + .060, y - t, NF + 1.010)); add_lathe(N.hu, M["gruen"], [(0, .008), (.014, .007), (.018, 0.0)], 14, T); add_box(N.hu, M["innen_fuge"], (.285, .0012, .003), (x, y - t - .0004, NF + .900))


def _stellplatz(N, w, sch, side, sa, sb, y0, zeichen, lagen):
    """Bodenmarkierung: dunkles Feld, gestrichelte weiße Linie zum Gang, Zeichen."""
    M = N.M; a, b = sorted((w.f(sa), w.f(sb))); y1 = float(wy(NF)) - .100; lo, hi = sorted((side * y0, side * y1)); ebene_z(N.hu, M["boden_feld"], box(a, lo, b, hi), NF + .0015, 1); n = max(2, int(round((b - a) / .290))); l = (b - a) / n
    for i in range(n): ebene_z(N.hu, M["bodenzeichen"], box(a + i * l + .06, side * y0 - .022, a + i * l + .06 + .165, side * y0 + .022), NF + .0030, 1)
    for s in lagen: sch.innen(N.sm, zeichen, (w.f(s), side * (y0 + y1) / 2, NF + .0030), (0, 1, 0), (-1, 0, 0), Z_, .78)


def _radbuegel(N, w, sa, sb, z=NF + .980):
    """Anlehnbügel am Fahrradplatz: oranges Rohr unter der Fensterkante mit Bügeln zur Wand, schwarze Gurte (Foto DB, 1442)."""
    M = N.M; a, b = sorted((w.f(sa), w.f(sb))); y = float(wy(z)); v = y - .085; tube(N.au, M["stange"], fillet_path([(a, -y - .003, z), (a, -v, z), (b, -v, z), (b, -y - .003, z)], .050, 4), .0165, 10); m = 4
    for i in range(m):
        x = a + (b - a) * (i + .55) / m; tube(N.au, M["stange"], fillet_path([(x, -v, z), (x, -v, z - .420), (x - .060, -v - .010, z - .480), (x - .110, -float(wy(z - .490)) - .003, z - .490)], .045, 3), .0140, 8); cylinder(N.au, M["stange"], (x, -v, z - .110), (x, -float(wy(z - .110)) - .003, z - .110), .0110, 8); q = x + .160; h = z - .070; yy = float(wy(h)); quader(N.au, M["innen_schwarz"], (q - .024, q + .024), (-yy - .002, -yy + .034), (h - .036, h + .036), r=.006); tube(N.au, M["innen_schwarz"], fillet_path([(q + .018, -yy + .020, h - .02), (q + .020, -yy + .030, h - .190), (q - .030, -yy + .032, h - .200), (q - .034, -yy + .030, h - .120)], .02, 3), .0055, 6)


# ======================================================================= WC
def wc(N, w, sch, name, ka):
    """Barrierefreies WC links: gerade Wände, zum Rollstuhlplatz gerundet mit runder Schiebetür. Die Tür dreht um die Achse der Rundung
    in die Kabine. q = quer (y), s wie im Wagen; Winkel φ der Rundung von der Gangwand (0) zur hinteren Querwand (90 Grad)."""
    M = N.M; H, A, L = (MeshBuilder() for _ in range(3)); f = w.f; z0 = NF; zo = 3.020; zd = 2.640; zt = z0 + 2.030; d = .040; ro = .850; yg = -.470; cs, cy = WE_ - ro, yg + ro; sa = WA_; wi, wa = M["innen_wand"], M["wc_wand"]; bogen = lambda r, a, b, n: np.array([(f(cs + r * math.sin(t)), cy - r * math.cos(t)) for t in np.radians(np.linspace(a, b, n))]); p0, p1 = 11.0, 83.0; rk = .100
    ecke = lambda r: [(f(sa + rk - r * math.sin(t)), yg + rk - r * math.cos(t)) for t in np.linspace(math.pi / 2, 0, 6)]; voll = TIEF.umriss(z0); K = np.array(ecke(rk)); B0, B1, Bo = bogen(ro, 0, p0, 4), bogen(ro, p1, 90, 3), bogen(ro, p0, p1, 14)
    # außen: vordere Querwand, Ecke, Gangwand, Rundung mit Türsturz, hintere Querwand
    ebene_x(H, wi, voll.intersection(box(yg + rk, 0, 3, 9)), f(sa), 1); ebene_x(H, wi, voll.intersection(box(cy, 0, 3, 9)), f(WE_), -1)
    R.bogenwand(H, wi, K, z0, zo, _nach(K, (f(5.8), .4), -1)); senkrecht(H, wi, [(f(sa + rk), yg), (f(cs), yg)], z0, zo, (f(5.5), -9)); [R.bogenwand(H, wi, P, z0, zo, _nach(P, (f(cs), cy), -1)) for P in (B0, B1)]; R.bogenwand(H, wi, Bo, zt, zo, _nach(Bo, (f(cs), cy), -1))
    for P in (B0, B1): Q = P + (P - [f(cs), cy]) / ro * .0015; R.bogenwand(H, M["edelstahl"], Q, z0, z0 + .090, _nach(Q, (f(cs), cy), -1))
    for a in (p0, p1): P = np.vstack([bogen(ro, a, a, 1), bogen(ro - d, a, a, 1)]); senkrecht(H, M["alu"], P, z0, zt, tuple(bogen(ro, (p0 + p1) / 2, 0, 1)[0]))
    P, T2 = bau.triangulate_2d(Polygon(np.vstack([bogen(ro, p0, p1, 14), bogen(ro - d, p1, p0, 14)]))); H.add(np.column_stack([P, np.full(len(P), zt)]), T2.tolist(), M["alu"], flip_to=np.tile([0, 0, -1.0], (len(P), 1)))
    for a in (p0 - .4, p1 + .4): Q = bogen(ro + .0012, a - .16, a + .16, 2); R.bogenwand(H, M["fuge"], Q, z0, zo - .03, _nach(Q, (f(cs), cy), -1))
    # innen: helle Paneele, Boden, Decke mit Strahlern
    iv, ih = sa + d, WE_ - d; r2 = ro - d; yi = yg + d; zz = np.linspace(z0, zd, 9); ya = np.array([float(wy(min(z, 2.72))) - .020 for z in zz]); quer = lambda y: Polygon([(y, z0), (y, zd)] + [(a, z) for a, z in zip(ya[::-1], zz[::-1])]).buffer(0); ebene_x(H, wa, quer(yi), f(iv), -1); ebene_x(H, wa, quer(cy), f(ih), 1); senkrecht(H, wa, [(f(iv), yi), (f(cs), yi)], z0, zd, (f(5.5), 9)); C0, C1, Ci = bogen(r2, 0, p0, 4), bogen(r2, p1, 90, 3), bogen(r2, p0, p1, 14); [R.bogenwand(H, wa, P, a, zd, _nach(P, (f(cs), cy), 1)) for P, a in ((C0, z0), (C1, z0), (Ci, zt))]
    G = np.array([[(f(q), a, z) for a, z in zip(ya, zz)] for q in (iv, ih)]); H.add(G.reshape(-1, 3), [(i, i + 1, 9 + i + 1, 9 + i) for i in range(8)], wa, flip_to=np.tile([0, -1.0, 0], (18, 1))); form = lambda y: Polygon([(f(iv), y), (f(iv), yi)] + [tuple(p) for p in bogen(r2, 0, 90, 14)] + [(f(ih), y)]).buffer(0); ebene_z(H, M["boden_dunkel"], form(float(ya[0])).buffer(.006), z0 + .003, 1, .5); ebene_z(H, M["innen_decke"], form(float(ya[-1])).buffer(.004), zd, -1)
    for s, y in ((5.25, .10), (5.25, .80), (6.20, .10), (6.20, .80)): T = mat4(np.column_stack([X_, -Y_, -Z_]), (f(s), y, zd)); add_lathe(H, M["edelstahl"], [(.034, .001), (.044, .004), (.048, 0.0)], 18, T); add_lathe(L, M["innenlicht"], [(0, .002), (.034, .002)], 18, T)
    # Waschtisch an der Außenwand mit Stahlbecken, Spiegel, Spendern
    y1 = float(wy(z0 + .82)) - .020; g = bau.smooth_poly([(f(6.80), y1 + .03), (f(6.80), y1 - .430), (f(5.62), y1 - .430), (f(5.62), y1 + .03)], .080, 4); xb, bb = f(6.180), y1 - .235; b = Polygon([(xb + .205 * math.cos(t), bb + .145 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]); R.saeulenkoerper(A, M["wc_platte"], g.difference(b), z0 + .800, z0 + .838); R.saeulenkoerper(A, M["wc_wand"], g.buffer(-.045), z0 + .560, z0 + .800)
    k = [(1.0, .838), (.97, .815), (.86, .755), (.55, .722), (.12, .716)]; gitter(A, np.array([np.array([(xb + .205 * q * math.cos(t), bb + .145 * q * math.sin(t), z0 + h) for t in np.linspace(0, 2 * math.pi, 25)]) for q, h in k]), M["edelstahl"], None, (False, True), 0.0); tube(A, M["edelstahl"], fillet_path([(xb, y1 - .055, z0 + .836), (xb, y1 - .055, z0 + .960), (xb, y1 - .190, z0 + .945)], .035, 4), .0125, 10); zs = lambda z: float(wy(z)) - .020
    for a, c, h0, h1, m, t in ((6.780, 5.640, 1.060, 1.820, "spiegel", .010), (5.560, 5.300, 1.000, 1.420, "edelstahl", .110), (5.560, 5.300, .420, .860, "edelstahl", .090)): y = zs(z0 + (h0 + h1) / 2); quader(A, M[m], (f(a), f(c)), (y - t, y + .03), (z0 + h0, z0 + h1), r=0 if m == "spiegel" else .010)
    orange = dict(M, edelstahl=M["stange"]); y = zs(z0 + 1.0); R.handlauf(A, orange, [(f(6.780), y + .01, z0 + .955), (f(6.780), y - .060, z0 + .955), (f(5.660), y - .060, z0 + .955), (f(5.660), y + .01, z0 + .955)], .0150, ecke=.04)
    # Becken an der vorderen Querwand: Edelstahl mit orangem Deckel, klappbare Stützgriffe
    yk = .760; kl = MeshBuilder(); K_ = lambda s: np.array([(s * .200 * math.sin(t) * (1.0 if math.cos(t) < 0 else .92), -s * .29 * math.cos(t) * (1.0 if math.cos(t) > 0 else .80)) for t in np.linspace(0, 2 * math.pi, 17)]); ring = [(.70, .05), (.78, .16), (1.0, .40), (1.0, .435), (.95, .445), (.74, .445), (.70, .42), (.45, .22), (.20, .16)]; gitter(kl, np.array([np.column_stack([K_(s), np.full(17, z)]) for s, z in ring]), M["edelstahl"], None, (False, True), 0.0); gitter(kl, np.array([np.column_stack([K_(s), np.full(17, z)]) for s, z in ((1.02, .447), (1.02, .468), (.62, .480), (.05, .480))]), M["stange"], None, (False, True), 0.0); quader(kl, M["edelstahl"], (-.18, .18), (.20, .40), (.05, .445), r=.02)
    T = np.eye(4); T[:3, :3] = [[0, 1, 0], [-1, 0, 0], [0, 0, 1]]; T[:3, 3] = (f(iv + .400), yk, z0); A.extend(kl, T); quader(A, wa, (f(iv + .120), f(iv)), (yk - .45, float(wy(1.2)) - .03), (z0, z0 + 1.120), r=.006)
    for y in (yk - .330, yk + .330): z = z0 + .760; R.handlauf(A, orange, [(f(iv + .115), y, z), (f(iv + .820), y, z), (f(iv + .820), y, z - .150), (f(iv + .115), y, z - .150)], .0160, ecke=.050)
    for y, z, m in ((yk - .39, .98, "innen_blau"), (yk + .36, .98, "gruen"), (yk + .36, .55, "rot_notruf")): T = mat4(bau.frame_from_axis((-1, 0, 0)), (f(iv + .120), y, z0 + z)); add_lathe(A, M["alu"], [(.028, .004), (.040, .004), (.043, 0.0)], 16, T); add_lathe(A, M[m], [(0, .012), (.022, .011), (.028, .004)], 16, T)
    quader(A, M["edelstahl"], (f(iv + .180), f(iv + .118)), (yk - .100, yk + .100), (z0 + .820, z0 + .960), r=.010)
    for m, t in ((N.hu, H), (N.li, L), (N.au, A)): m.extend(t, np.eye(4))
    # Schilder und Taster an der hinteren Querwand, Aushänge an der Gangwand
    x = f(WE_) - .0018; sch.innen(N.sm, "wcschild", (x, cy + .085, z0 + 1.560), (0, -1, 0), Z_, (-1, 0, 0), 1.0); add_box(N.hu, M["monitor_weiss"], (.012, .090, .190), (f(WE_) - .005, cy + .085, z0 + 1.200), r=.005, seg=1)
    for z, m in ((1.240, "innen_blau"), (1.160, "gruen")): add_lathe(N.hu, M[m], [(0, .008), (.018, .007), (.022, 0.0)], 14, mat4(bau.frame_from_axis((-1, 0, 0)), (f(WE_) - .011, cy + .085, z0 + z)))
    n = (0, -1, 0); u = (1, 0, 0); sch.innen(N.sm, "netzplan", (f(5.250), yg - .0018, z0 + 1.480), u, Z_, n, .90); sch.innen(N.sm, "plakat", (f(5.760), yg - .0018, z0 + 1.480), u, Z_, n, .90); sch.innen(N.sm, "nichtraucher", (f(4.945), yg - .0018, z0 + 1.700), u, Z_, n, .85)
    # Türblatt: Zylinderschale, unten Stahlblech, innen und außen Griffmulde
    D = MeshBuilder(); a, b = p0 + .5, p1 - .5; ra, ri = ro - .001, ro - .034; Pa, Pi = bogen(ra, a, b, 16), bogen(ri, a, b, 16); R.bogenwand(D, wi, Pa, z0 + .100, zt - .012, _nach(Pa, (f(cs), cy), -1)); R.bogenwand(D, M["edelstahl"], Pa, z0 + .012, z0 + .100, _nach(Pa, (f(cs), cy), -1)); R.bogenwand(D, wa, Pi, z0 + .012, zt - .012, _nach(Pi, (f(cs), cy), 1))
    for e, o in ((0, -1), (-1, 1)): m = bogen(ro, (p0 + p1) / 2, 0, 1)[0]; senkrecht(D, M["alu"], [tuple(Pa[e]), tuple(Pi[e])], z0 + .012, zt - .012, tuple(np.array(Pa[e]) * 2 - m))
    for t in (a + 5.0,):
        for r, v in ((ra, 1), (ri, -1)): q = bogen(r, t, t, 1)[0]; nn = np.array([q[0] - f(cs), q[1] - cy, 0]) / r * v; add_box(D, M["edelstahl"], (.052, .200, .006), (*(q + nn[:2] * .002), z0 + 1.020), rot=np.column_stack([np.cross(Z_, nn), Z_, nn]), r=.002, seg=1); add_box(D, M["innen_schwarz"], (.024, .130, .002), (*(q + nn[:2] * .0055), z0 + 1.020), rot=np.column_stack([np.cross(Z_, nn), Z_, nn]))
    c = np.array([f(cs), cy, z0]); D.localize(c); o = D.build(name + "_WC_Tuer", None, ka); set_frame(o, c); o["drehen_z"] = math.radians(68); return o


def _nach(P, m, sinn):
    """Vorzeichen für bogenwand: sinn = +1, wenn die sichtbare Seite des Linienzugs P zum Punkt m zeigt, sonst -1."""
    i = len(P) // 2; t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; n = np.array([t[1], -t[0]]); return float(np.sign(n @ (np.asarray(m, float) - P[i]))) * sinn
