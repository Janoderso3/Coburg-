"""Barrierefreies WC des VT 650 mit der flach gebogenen Schiebetür, Maße aus dem Grundriss im Stadler-Datenblatt.

Die Gangwand ist ein Kreisbogen um (3,45 / 5,35) m mit 5,605 m Halbmesser. Das Türblatt läuft hinter der Außenhaut auf demselben Bogen,
es dreht also um die Achse durch diesen Mittelpunkt (Eigenschaft 'drehen_z'). Einrichtung: Becken links, Stützgriffe, Waschtisch mit
Stahlbecken und Spiegel rechts, Spender und Abfallbehälter neben der Tür. Höhen, Farben und Taster sind Annahmen."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import bau
import masse650 as MA
import raum650 as RA
import raumhc as R
from bau import MeshBuilder, add_box, add_lathe, tube, cylinder, mat4, rrect, set_frame, fillet_path
from raum650 import X_, Y_, Z_, Y_W, MITTE, TUER, ebene_x, ebene_y, ebene_z, quader, platte_x, senkrecht
from sitze612 import gitter

NF = MA.Z_NF
CX, CY, RA_ = 3.450, 5.350, 5.605          # Achse und Halbmesser der Gangwand
XA, XE = 2.065, 4.845                      # Außenseiten der Querwände
XI, XJ = 2.720, 4.785                      # Innenseiten der Kabine
T0, T1 = -.0232, .1739                     # Türöffnung als Winkel im Bogen (x 3,32 bis 4,42)
WEG = -.1895                               # Drehwinkel des Türblatts beim Öffnen
ZT, ZD = NF + 2.010, 2.420                 # Oberkante der Öffnung, Kabinendecke


def P(r, a): return np.array([CX + r * math.sin(a), CY - r * math.cos(a)])


def bogen(r, a, b, n): return np.array([P(r, t) for t in np.linspace(a, b, n)])


def winkel(x, r=RA_): return math.asin((x - CX) / r)


def baue_wc(N, sch, parent):
    M, hu, au = N.M, N.hu, N.au; wa, wi = M["wc_aussen"], M["wc_wand"]; mi = (CX, CY); a0, a1 = winkel(2.130), winkel(4.780); at = winkel(RA.X_M + .005)
    aussen = lambda mat, Q, z0, z1: R.bogenwand(hu, mat, Q, z0, z1, _nach(Q, mi, -1)); innen = lambda mb, mat, Q, z0, z1: R.bogenwand(mb, mat, Q, z0, z1, _nach(Q, mi, 1)); zm, zt = MITTE.z(0) + .004, TUER.z(0) + .004
    # Außenwände: Querwand hinter den Sitzen, Ecken, Gangwand mit Türöffnung, Querwand am Türraum
    ebene_x(hu, wa, MITTE.umriss(NF).intersection(box(-.030, 0, 2, 9)), XA, -1); ebene_x(hu, wa, TUER.umriss(NF).intersection(box(-.030, 0, 1.112, 9)), XE, 1)
    E0 = np.array([(XA, -.030), (XA + .005, -.058), (XA + .021, -.080), (XA + .042, -.091), tuple(P(RA_, a0))]); E1 = np.array([tuple(P(RA_, a1)), (XE - .042, -.089), (XE - .021, -.079), (XE - .005, -.057), (XE, -.030)]); L, F, Q1, Q2 = bogen(RA_, a0, T0, 9), bogen(RA_, T0, T1, 9), bogen(RA_, T1, at, 4), bogen(RA_, at, a1, 2)
    for Q, a, b in ((E0, NF, zm), (L, NF, zm), (F, ZT, zm), (Q1, NF, zm), (Q2, NF, zt), (E1, NF, zt)): aussen(wa, Q, a, b)
    for Q in (E0, L, Q1, Q2, E1): d = Q - np.array(mi); aussen(M["sockel"], Q + d / np.linalg.norm(d, axis=1, keepdims=True) * .0014, NF, NF + .080)
    ebene_x(hu, M["sockel"], box(-.030, NF, Y_W, NF + .080), XA - .0014, -1); ebene_x(hu, M["sockel"], box(-.030, NF, 1.105, NF + .080), XE + .0014, 1)
    for x in (2.700, 3.180): Q = bogen(RA_ + .0010, winkel(x - .0015), winkel(x + .0015), 2); aussen(M["innen_fuge"], Q, NF + .08, zm - .02)
    # Laibung der Öffnung: Zargen mit Schlitz für das Türblatt, Sturz
    m = P(RA_, .07)
    for a, stuecke in ((T0, ((RA_, RA_ - .040), (RA_ - .080, RA_ - .100))), (T1, ((RA_, RA_ - .100),))): [senkrecht(hu, M["alu"], [tuple(P(r0, a)), tuple(P(r1, a))], NF, ZT, tuple(m)) for r0, r1 in stuecke]
    p, t = bau.triangulate_2d(Polygon(np.vstack([bogen(RA_, T0, T1, 9), bogen(RA_ - .100, T1, T0, 9)]))); hu.add(np.column_stack([p, np.full(len(p), ZT)]), t.tolist(), M["alu"], flip_to=np.tile([0, 0, -1.0], (len(p), 1)))
    # Kabine: Boden, Decke mit zwei Leuchten, Paneele
    yw = Y_W - .020; r2 = RA_ - .100; ti = winkel(XI, r2); ecke = np.array([tuple(P(r2, T1)), (4.462, -.005), (4.575, .105), (4.700, .285), (XJ, .285)]); form = Polygon(np.vstack([[(XI, yw)], bogen(r2, ti, T1, 12), ecke[1:], [(XJ, yw)]])); bod = form.union(Polygon(np.vstack([bogen(RA_ - .001, T0, T1, 9), bogen(r2 - .01, T1, T0, 9)]))); ebene_z(hu, M["boden_dunkel"], bod, NF + .003, 1, .5); ebene_z(hu, M["innen_decke"], form, ZD, -1)
    for x in (3.150, 4.150): quader(hu, M["leuchte_rahmen"], (x - .330, x + .330), (.420, .640), (ZD - .012, ZD + .01), r=.004); ebene_z(N.li, M["innenlicht"], rrect(x - .310, .440, x + .310, .620, .010, 3), ZD - .0128, -1, .060)
    ebene_x(hu, wi, box(float(P(r2, ti)[1]), NF, yw, ZD), XI, 1); ebene_x(hu, wi, box(.285, NF, yw, ZD), XJ, -1); ebene_y(hu, wi, box(XI, NF, XJ, ZD), yw, -1); innen(hu, wi, bogen(r2, ti, T0, 6), NF, ZD); innen(hu, wi, bogen(r2, T0, T1, 9), ZT, ZD); senkrecht(hu, wi, ecke, NF, ZD, (3.6, .5))
    for x in (3.420, 4.100): senkrecht(hu, M["innen_fuge"], [(x - .0015, yw - .0008), (x + .0015, yw - .0008)], NF, ZD, (x, 0))
    ebene_y(hu, M["wc_aussen"], box(XA, NF + .3, XE, 2.480), Y_W + .004, 1)          # helle Rückwand hinter den Fensterscheiben, von außen sichtbar
    # Becken mit Technikkasten, Stützgriffe
    quader(hu, wi, (XI, 3.305), (1.210, yw + .01), (NF, NF + 1.120), r=.006); K_ = lambda s: np.array([(s * .195 * math.sin(t) * (1.0 if math.cos(t) < 0 else .94), -s * .29 * math.cos(t) * (1.0 if math.cos(t) > 0 else .80)) for t in np.linspace(0, 2 * math.pi, 17)]); kl = MeshBuilder(); gitter(kl, np.array([np.column_stack([K_(s), np.full(17, z)]) for s, z in ((.70, .05), (.78, .16), (1.0, .40), (1.0, .435), (.95, .445), (.74, .445), (.70, .42), (.45, .22), (.20, .16))]), M["edelstahl"], None, (False, True), 0.0)
    gitter(kl, np.array([np.column_stack([K_(s), np.full(17, z)]) for s, z in ((1.02, .447), (1.02, .468), (.80, .474), (.70, .468), (.70, .447))]), M["keramik"], None, (False, True), 0.0); quader(kl, M["edelstahl"], (-.18, .18), (.19, .26), (.05, .445), r=.02); add_box(kl, M["keramik"], (.375, .022, .440), (0, .222, .690), r=.010, rot=bau.rot_x(-8)); T = np.eye(4); T[:3, 3] = (3.120, .962, NF); au.extend(kl, T)
    st = dict(M, edelstahl=M["stange"]); z = NF + .760; R.handlauf(au, st, [(XI, 1.140, z), (XI + .080, 1.140, z), (XI + .080, .515, z), (XI, .515, z)], .0160, ecke=.050); R.handlauf(au, st, [(XI, .830, z), (XI + .080, .830, z)], .0140, ecke=.01); R.handlauf(au, st, [(3.450, yw, z), (3.450, .665, z), (3.450, .665, z - .170), (3.450, yw, z - .170)], .0160, ecke=.060); quader(au, M["edelstahl"], (3.400, 3.500), (yw - .022, yw + .005), (z - .240, z + .070), r=.006)
    R.handlauf(au, st, [(XI + .010, -.060, NF + .980), (XI + .060, -.050, NF + .980), (3.220, -.105, NF + .980), (3.235, -.165, NF + .980)], .0160, ecke=.030)
    for y, z_, q in ((1.040, .980, "rot_notruf"), (.420, .980, "gruen")): T = mat4(bau.frame_from_axis((1, 0, 0)), (XI, y, NF + z_)); add_lathe(au, M["alu"], [(.028, .004), (.040, .004), (.043, 0.0)], 16, T); add_lathe(au, M[q], [(0, .012), (.022, .011), (.028, .004)], 16, T)
    T = mat4(bau.frame_from_axis((0, -1, 0)), (3.120, 1.210, NF + .960)); add_lathe(au, M["alu"], [(.030, .004), (.044, .004), (.047, 0.0)], 18, T); add_lathe(au, M["innen_schwarz"], [(0, .012), (.024, .011), (.030, .004)], 18, T)
    # Spender und Abfallbehälter neben der Tür
    quader(au, M["edelstahl"], (XI, XI + .125), (.350, .470), (NF + .620, NF + .760), r=.012); quader(au, M["edelstahl"], (XI, XI + .180), (-.030, .290), (NF + .180, NF + .780), r=.012); quader(au, M["edelstahl"], (XI, XI + .115), (-.010, .270), (NF + 1.080, NF + 1.420), r=.010); quader(au, M["innen_schwarz"], (XI + .020, XI + .1155), (.050, .210), (NF + 1.076, NF + 1.0795)); quader(au, M["innen_schwarz"], (XI + .1795, XI + .1812), (.030, .230), (NF + .690, NF + .725))
    # Waschtisch, Stahlbecken, Armatur, Spiegel
    g = Polygon(bau.smooth_poly([(4.225, yw + .01), (4.225, 1.300), (4.400, 1.250), (4.560, 1.100), (4.470, .960), (4.375, .800), (4.360, .660), (4.400, .490), (4.500, .350), (4.600, .286), (XJ, .286), (XJ, yw + .01)], .060, 4).exterior.coords); c = np.array([4.520, .690]); el = lambda s: np.array([(c[0] + .118 * s * math.cos(t), c[1] + .215 * s * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]); zw = NF + .850; R.saeulenkoerper(au, M["wc_platte"], g.difference(Polygon(el(1)[:-1])), zw - .036, zw); un = g.buffer(-.030); R.saeulenkoerper(au, M["wc_wand"], un, zw - .230, zw - .036)
    gitter(au, np.array([np.column_stack([el(s), np.full(25, zw + h)]) for s, h in ((1.0, 0), (.97, -.020), (.86, -.085), (.55, -.118), (.12, -.124))]), M["edelstahl"], None, (False, True), 0.0); tube(au, M["edelstahl"], fillet_path([(4.670, c[1], zw - .002), (4.670, c[1], zw + .150), (4.545, c[1], zw + .125)], .035, 4), .0125, 10); add_lathe(au, M["edelstahl"], [(.020, .012), (.026, .008), (.028, 0.0)], 14, mat4(np.eye(3), (4.670, c[1], zw)))
    quader(hu, wi, (4.700, XJ + .01), (.300, yw + .01), (zw, ZD + .01)); quader(au, M["spiegel_wc"], (4.692, 4.702), (.360, 1.060), (zw + .200, zw + 1.120)); quader(au, M["edelstahl"], (4.600, 4.702), (1.100, 1.290), (zw + .220, zw + .520), r=.010); quader(au, M["edelstahl"], (4.605, 4.702), (.310, .345), (zw + .260, zw + .440), r=.008)
    # Ecke neben der Tür: Heizgitter, Türtaster mit Drehriegel
    u = np.array([.113, .110, 0]) / math.hypot(.113, .110); n = np.array([-u[1], u[0], 0]); o = np.array([4.5185, .050, 0]); w = np.column_stack([u, Z_, n]); add_box(au, M["edelstahl"], (.100, .260, .008), o + n * .003 + Z_ * (NF + 1.040), r=.003, seg=1, rot=w)
    for h, q in ((1.120, "gruen"), (1.050, "innen_blau")): add_lathe(au, M[q], [(0, .010), (.018, .009), (.023, 0.0)], 14, mat4(bau.frame_from_axis(n), o + n * .007 + Z_ * (NF + h)))
    add_lathe(au, M["innen_schwarz"], [(0, .016), (.024, .015), (.027, 0.0)], 14, mat4(bau.frame_from_axis(n), o + n * .007 + Z_ * (NF + .965))); add_box(au, M["edelstahl"], (.011, .044, .014), o + n * .029 + Z_ * (NF + .965), r=.003, seg=1, rot=w)
    v = np.array([.125, .180, 0]) / math.hypot(.125, .180); nv = np.array([-v[1], v[0], 0]); q = np.array([4.6375, .195, 0]); w2 = np.column_stack([v, Z_, nv]); [add_box(au, M["innen_schwarz"], (.150, .012, .003), q + nv * .0014 + Z_ * (NF + .120 + .026 * i), rot=w2) for i in range(12)]; sch.innen(N.sm, "wcinnen", q + nv * .0016 + Z_ * (NF + 1.560), v, Z_, nv, 1.0)
    # Zeichen und Taster außen neben der Tür, Bildschirme an beiden Querwänden
    a = winkel(3.245); nn = np.array([math.sin(a), -math.cos(a), 0]); uu = np.cross(Z_, nn); o = np.array([*P(RA_, a), 0]); w = np.column_stack([uu, Z_, nn]); sch.innen(N.sm, "wctuer", o + nn * .0016 + Z_ * (NF + 1.560), uu, Z_, nn, 1.0); add_box(au, M["monitor_weiss"], (.090, .150, .012), o + nn * .005 + Z_ * (NF + 1.030), r=.005, seg=1, rot=w); add_lathe(au, M["alu"], [(.026, .004), (.032, .003), (.034, 0.0)], 18, mat4(bau.frame_from_axis(nn), o + nn * .011 + Z_ * (NF + 1.050))); add_lathe(au, M["gruen"], [(0, .009), (.020, .008), (.026, .004)], 18, mat4(bau.frame_from_axis(nn), o + nn * .011 + Z_ * (NF + 1.050)))
    RA.monitor(au, N.dm, M, sch, (XA, .300, 2.170), (-1, 0, 0)); RA.monitor(au, N.dm, M, sch, (XE, .524, 2.170), (1, 0, 0))
    # Türblatt: Zylinderschale mit Alukanten und senkrechten Griffen beiderseits
    D = MeshBuilder(); ro, ri = RA_ - .044, RA_ - .076; b0, b1 = T0 - .0100, T1 - .0010; A_, I_ = bogen(ro, b0, b1, 10), bogen(ri, b0, b1, 10); za, zb = NF + .012, ZT + .015; R.bogenwand(D, M["wc_tuer"], A_, za, zb, _nach(A_, mi, -1)); R.bogenwand(D, M["wc_tuer"], I_, za, zb, _nach(I_, mi, 1)); Q = A_ + (A_ - np.array(mi)) / ro * .0012; R.bogenwand(D, M["edelstahl"], Q, za, za + .100, _nach(Q, mi, -1))
    for e, k in ((0, -1), (-1, 1)): senkrecht(D, M["alu"], [tuple(A_[e]), tuple(I_[e])], za, zb, tuple(A_[e] * 2 - P(ro, .07)))
    for r, s, h in ((ro, 1, .052), (ri, -1, .060)):
        t = b1 - .0068; q = P(r, t); k = np.array([math.sin(t), -math.cos(t)]) * s; x = lambda d, z: (*(q + k * d), NF + z); tube(D, M["stange"], fillet_path([x(-.002, .820), x(h, .820), x(h, 1.280), x(-.002, 1.280)], .030, 4), .0125, 10)
    c = np.array([CX, CY, NF]); D.localize(c); o = D.build("WC_Tuer", None, parent); set_frame(o, c); o["drehen_z"] = WEG; return o


def _nach(Q, m, sinn):
    """Vorzeichen für bogenwand: sinn = +1, wenn die sichtbare Seite des Linienzugs Q zum Punkt m zeigt, sonst -1."""
    i = len(Q) // 2; t = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]; n = np.array([t[1], -t[0]]); return float(np.sign(n @ (np.asarray(m, float) - Q[i]))) * sinn
