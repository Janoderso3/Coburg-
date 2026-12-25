"""Doppeltaschenwagen T3000e Sdggmrss 738: Länge über Puffer 34,20 m, Drehzapfenabstand 2 x 14,20 m, sechs Radsätze, gemeinsames
Drehgestell in der Mitte. Gebaut wird eine Wagenhälfte; die zweite ist dieselbe, um den mittleren Drehzapfen halb gedreht.

Koordinaten einer Hälfte: Ursprung mitten zwischen ihren Drehzapfen, Wagenende +x (Drehzapfen 7,10), Wagenmitte -x (Drehzapfen -7,10)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, blech, handrad, u_profil, ebene_x, ebene_y, ebene_z
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, frame_from_axis, mat4, plane_map, rot_x, rot_y, tube
import ende_gw as EN

LUEP, DZ, XK, XP, Z_OK = 34.200, 14.200, 9.380, 10.000, 1.155
Y_A, Y_I, Z_TASCHE, Z_WAND = 1.430, 1.350, .270, 1.010          # Wand außen, Taschenbreite halb, Taschenboden, Wandoberkante
X_BOCK, Z_BOCK, X_MITTE = 7.300, 1.388, -6.920          # Stützbock (Königszapfen), Ende der Hälfte an der Wagenmitte
OBEN = [(XK, Z_OK), (5.070, Z_OK), (4.600, Z_WAND), (-4.600, Z_WAND), (-5.070, Z_OK), (X_MITTE, Z_OK)]
KNICK = .620
UNTEN = [(X_MITTE, .800), (-5.950, .640), (-5.400, KNICK), (5.250, KNICK), (5.450, .560), (7.420, .520), (8.050, .870), (XK, .870)]
ZAPFEN = ((8.880, 1.1295), (6.020, 1.1295), (-6.320, 1.1295))


def _zapfen(mb, M, la, x, y):
    """Fester Zapfensockel mit gelbem Aufsetzzapfen auf dem Deck."""
    quader(mb, la, (x - .210, x + .210), (y - .125, y + .125), (Z_OK - .004, Z_OK + .058), r=.012); g = M["gw_gelb"]; extrude_2d(mb, g, Polygon([(x - .046, Z_OK + .056), (x + .046, Z_OK + .056), (x + .046, Z_OK + .126), (x + .022, Z_OK + .162), (x - .022, Z_OK + .162), (x - .046, Z_OK + .126)]), .056, plane_map((0, y - .028, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))); quader(mb, g, (x - .075, x + .075), (y - .060, y + .060), (Z_OK + .056, Z_OK + .068))


def _wand(mb, M, la):
    """Beide Seitenwände: senkrechter Obergurt, unten nach innen gekantet, Kopfprofil, Verstärkungen."""
    G = Polygon(OBEN + UNTEN).buffer(0); O = np.array(OBEN); d = .016
    for s in (1, -1):
        quer(mb, la, G, s * Y_A, s * (Y_A - .012)); quer(mb, la, Polygon([(5.070, Z_OK), (4.600, Z_WAND), (-4.600, Z_WAND), (-5.070, Z_OK), (-5.070, KNICK - .02), (5.070, KNICK - .02)]), s * Y_I, s * (Y_I + .010))
        # Kopfprofil und untere Kante
        for a, b in zip(O[:-1], O[1:]): L = np.linalg.norm(b - a); v = (b - a) / L; n = np.array([v[1], -v[0]]); n = n if n[1] > 0 else -n; quer(mb, la, Polygon([a, b, b - n * d, a - n * d]), s * (Y_I - .004), s * (Y_A + .014))
        U = np.array(UNTEN); [quer(mb, la, Polygon([a, b, b + [0, .014], a + [0, .014]]), s * (Y_A - .110), s * (Y_A + .004)) for a, b in zip(U[:-1], U[1:]) if not (a[1] == KNICK and b[1] == KNICK)]
        # gekanteter Unterteil der Tasche
        q = [(s * Y_A, KNICK + .004), (s * (Y_A - .165), Z_TASCHE - .020), (s * (Y_A - .175), Z_TASCHE - .020), (s * (Y_A - .012), KNICK)]; laengs(mb, la, Polygon(q), -5.000, 5.050); laengs(mb, la, Polygon([(s * (Y_A + .010), KNICK + .012), (s * (Y_A + .010), KNICK - .006), (s * (Y_A - .02), KNICK - .006), (s * (Y_A - .02), KNICK + .012)]), -5.40, 5.25)
        for x, e in ((5.050, 1), (-5.000, -1)): P = np.array([(x, s * Y_A, KNICK), (x + e * (.20 if e > 0 else .40), s * Y_A, KNICK), (x, s * (Y_A - .165), Z_TASCHE - .020)]); mb.add(P, [(0, 1, 2)], la, flip_to=np.tile((e * .5, s, -.3), (3, 1))); mb.add(np.array([(x, s * (Y_A - .165), Z_TASCHE - .020), (x + e * (.20 if e > 0 else .40), s * Y_A, KNICK), (x + e * (.20 if e > 0 else .40), s * .60, KNICK), (x, s * .60, Z_TASCHE - .020)]), [(0, 1, 2, 3)], la, flip_to=np.tile((e, 0, -1.0), (4, 1)))
        # Verstärkung vorn, Kragarme mit den hochstehenden Böcken neben dem Firmenzeichen
        quer(mb, la, Polygon([(5.320, .860), (4.160, .860), (4.160, .700), (3.980, .640), (5.320, .640)]), s * Y_A, s * (Y_A + .010))
        for x in (2.170, .370):
            extrude_2d(mb, la, Polygon([(s * (Y_I - .050), Z_WAND - .010), (s * (Y_I - .050), 1.128), (s * (Y_A + .020), 1.128), (s * (Y_A + .078), 1.080), (s * (Y_A + .078), .800), (s * (Y_A + .004), .690), (s * (Y_A - .004), .690), (s * (Y_A - .004), Z_WAND - .010)]), .185, plane_map((x - .0925, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); quader(mb, M["gw_schwarz"], (x - .030, x + .030), (s * (Y_I + .010), s * (Y_I + .058)), (1.1275, 1.1295))
            quader(mb, M["gw_gelb"], (x - .085, x - .010), (s * (Y_A + .004), s * (Y_A + .070)), (.640, .700), r=.008); balken(mb, M["gw_gelb"], (x - .02, s * (Y_A + .045), .665), (x + .150, s * (Y_A + .045), .625), .026, .014)
        for x in (3.55, -1.15, -2.65, -4.10): quer(mb, la, Polygon([(x - .05, KNICK + .012), (x + .05, KNICK + .012), (x + .035, Z_WAND - .016), (x - .035, Z_WAND - .016)]), s * Y_A, s * (Y_A + .012))
    return G


def _decks(mb, M, la):
    """Decks über den Drehgestellen, Querträger, Taschenboden und Stirnwände der Tasche."""
    for a, b, k in ((5.070, XK, 1), (X_MITTE, -5.070, -1)):
        D = box(a, -Y_I, b, Y_I); loch = [box(5.75, s * .38 - .30, 6.62, s * .38 + .30) for s in (1, -1)] + [box(8.10, s * .55 - .42, 8.78, s * .55 + .42) for s in (1, -1)] if k > 0 else [box(-6.45, s * .62 - .38, -5.62, s * .62 + .38) for s in (1, -1)]
        for l in loch: D = D.difference(l)
        hoch(mb, la, D, Z_OK - .014, Z_OK)
        for l in loch: r = l.buffer(.006, join_style=2).difference(l); hoch(mb, la, r, .930, Z_OK - .006)
    quader(mb, la, (5.060, 5.074), (-Y_I, Y_I), (.300, Z_OK - .002)); quader(mb, la, (-5.074, -5.060), (-Y_I, Y_I), (.300, Z_OK - .002)); quader(mb, la, (X_MITTE, X_MITTE + .014), (-Y_A + .02, Y_A - .02), (.820, Z_OK - .002))
    F = box(-5.0, -1.262, 5.05, 1.262).difference(box(2.55, -.55, 4.55, .55)).difference(box(-4.45, -.55, -2.35, .55)); hoch(mb, la, F, Z_TASCHE - .016, Z_TASCHE); [quader(mb, la, (-5.0, 5.05), (s * .575, s * .665), (Z_TASCHE, Z_TASCHE + .070)) for s in (1, -1)]; [quader(mb, la, (x - .06, x + .06), (-1.25, 1.25), (Z_TASCHE - .095, Z_TASCHE - .016)) for x in (-4.7, -2.2, -.35, 1.05, 2.40, 4.70)]
    for s in (1, -1): [quader(mb, M["gw_rost"], (a, b), (s * .85, s * 1.24), (Z_TASCHE, Z_TASCHE + .008)) for a, b in ((-3.2, 2.2),)]; rohr(mb, M["gw_gelb"], [(-1.62, s * (Y_I - .004), .86), (-1.62, s * (Y_I - .070), .86), (-1.62, s * (Y_I - .070), .70), (-1.50, s * (Y_I - .070), .70)], .011, .02, 6, 2)
    for e, xq in ((1, 7.1), (-1, None)):
        if e > 0: quader(mb, la, (6.76, 7.44), (-Y_I, Y_I), (.905, Z_OK - .012)); add_lathe(mb, la, [(0.0, -.012), (.150, -.012), (.180, 0.0), (.180, .020)][::-1], 24, mat4(None, (7.1, 0, .905))); [quader(mb, la, (7.1 - .17, 7.1 + .17), (s * .780, s * .920), (.897, .910)) for s in (1, -1)]
        else:
            quader(mb, la, (X_MITTE, -6.55), (-Y_I, Y_I), (.915, Z_OK - .012)); t = np.linspace(-math.pi / 2, math.pi / 2, 13); H = Polygon([(-7.1 + .21 * math.cos(a), .21 * math.sin(a)) for a in t]); hoch(mb, la, H.union(box(-7.1, -.21, X_MITTE + .01, .21)), .906, 1.090); [quader(mb, la, (X_MITTE - .12, X_MITTE), (s * .78, s * .92), (.906, 1.00)) for s in (1, -1)]
    for s in (1, -1): laengs(mb, la, u_profil(s * .330, .905, 1.140, .085, .013, s), 7.44, XK - .014); laengs(mb, la, u_profil(s * .330, .905, 1.140, .085, .013, s), 5.074, 6.76); laengs(mb, la, u_profil(s * .330, .920, 1.140, .085, .013, s), -6.55, -5.074)


def _bock(mb, M, la):
    """Höhenverstellbarer Stützbock mit schwarzer Aufliegeplatte und Verriegelung, Verschiebehebel."""
    x, z = X_BOCK, Z_BOCK; s_ = M["gw_schwarz"]; P = Polygon([(-.62, -.54), (.40, -.54), (.62, -.40), (.62, .40), (.40, .54), (-.62, .54)]).difference(box(-.75, -.030, .045, .030)); hoch(mb, M["bock_platte"], bau.shapely.affinity.translate(P, x, 0), z - .024, z); hoch(mb, s_, bau.shapely.affinity.translate(P.buffer(-.05), x, 0), z - .080, z - .024)
    for s in (1, -1):
        for e in (1, -1): balken(mb, la, (x + e * .46, s * .44, z - .060), (x + e * .72, s * .58, Z_OK), .080, .060, (1, 0, 0))
        quader(mb, la, (x - .86, x + .86), (s * .54, s * .66), (Z_OK - .002, Z_OK + .046), r=.006); rohr(mb, s_, [(x - .60, s * .30, z - .06), (x - 1.05, s * .30, Z_OK + .06), (x - 1.45, s * .30, Z_OK + .045)], .020, .06, 8)
        rohr(mb, M["gw_gelb"], [(6.62, s * 1.36, Z_OK + .030), (6.62, s * 1.20, Z_OK + .050), (5.60, s * 1.20, Z_OK + .050), (5.60, s * 1.36, Z_OK + .030)], .017, .05, 8); quader(mb, M["gw_gelb"], (6.36, 6.52), (s * 1.17, s * 1.24), (Z_OK, Z_OK + .075), r=.012)
    quader(mb, la, (x - .52, x + .52), (-.46, .46), (Z_OK - .002, Z_OK + .040)); quader(mb, s_, (x - .40, x - .10), (-.20, .20), (z - .150, z - .080), r=.012); cylinder(mb, s_, (x - .75, -.52, z - .10), (x - .75, .52, z - .10), .018, 8)


def _ende(M, la):
    mb = MeshBuilder(); EN.zug_stoss(mb, M, la, XK, XP, zh=.880); EN.kopfstueck(mb, la, XK, 1.330, .820, Z_OK - .016)
    EN.rost(mb, M, (XK - .100, XK + .240), (-1.360, -1.060), .420); quader(mb, M["gw_grau"], (XK - .020, XK + .012), (-1.135, -1.075), (.405, .860)); EN.griffbuegel(mb, M, XK + .045, -1.345, 1.300, 2.120, .230, .0165, 1, fuss=.560, la=M["gw_zink"]); quader(mb, la, (XK - .05, XK + .075), (-1.360, -1.300), (.900, 1.010)); quader(mb, la, (XK - .05, XK + .030), (-1.42, -1.32), (.560, .870))
    for z in (.760, .630): rohr(mb, la, [(XK + .030, .30, z), (XK + .030, 1.290, z), (XK - .10, 1.320, z)], .0125, .05, 8)          # Griffstangen unter dem Puffer
    rohr(mb, la, [(XK + .030, .72, .630), (XK + .030, .72, .470), (XK + .030, 1.04, .470), (XK + .030, 1.04, .630)], .0125, .03, 8); EN.luftbehaelter(mb, M, (XK - .19, -.88, .610), (XK - .19, .16, .610), .190, "bock_rot")
    for s in (1, -1):          # Kasten der Bremsumstellung, seitlich hinter dem Kopfstück
        quader(mb, la, (XK - .720, XK - .030), (s * (Y_A - .010), s * Y_A), (.480, .872)); quader(mb, M["gw_weiss"], (XK - .300, XK - .150), (s * Y_A, s * (Y_A + .006)), (.560, .680)); quader(mb, M["gw_weiss"], (XK - .620, XK - .400), (s * Y_A, s * (Y_A + .006)), (.560, .680)); [(add_lathe(mb, M[c], [(0.0, .046), (.030, .042), (.034, 0.0)], 12, mat4(rot_x(-s * math.pi / 2), (x, s * (Y_A + .006), .635))), balken(mb, M[c], (x, s * (Y_A + .040), .635), (x + dx, s * (Y_A + .052), .635 + dz), .030, .014, (0, s, 0))) for c, x, dx, dz in (("gw_rot", XK - .225, 0.0, -.170), ("gw_gelb", XK - .540, .110, .125))]
        add_lathe(mb, M["bock_rot"], [(0.0, .030), (.09, .024), (.145, .006), (.150, -.02), (.150, -.30)], 22, mat4(rot_x(-s * math.pi / 2), (XK - .90, s * (Y_A - .02), .580)))
        EN.seilhaken(mb, M, 6.420, s, Y_A + .012, .985); quader(mb, la, (6.33, 6.51), (s * Y_A, s * (Y_A + .050)), (.955, 1.070), r=.010); quader(mb, M["gw_gelb"], (XK + .006, XK + .040), (s * .640 - .030, s * .640 + .030), (Z_OK - .010, Z_OK + .055))
    return mb


def haelfte(M, la):
    """Eine Wagenhälfte mit allen festen Teilen."""
    mb = MeshBuilder(); _wand(mb, M, la); _decks(mb, M, la); _bock(mb, M, la); mb.extend(_ende(M, la)); [_zapfen(mb, M, la, x, s * y) for x, y in ZAPFEN for s in (1, -1)]
    for s in (1, -1): handrad(mb, M["gw_gelb"], (-5.72 if s > 0 else -5.72, s * (Y_A + .070), .900), (0, s, 0), .160) if s > 0 else None; EN.bremszylinder(mb, M, 5.42, s * .55, .75, .120, .26, -1)
    EN.steuerventil(mb, M, 8.62, .62, .66); rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (8.85, -.20, .88), (7.6, -.20, .88), (5.55, -.20, .90), (5.20, -.52, .40), (4.9, -.52, .20), (-4.9, -.52, .20), (-5.25, -.52, .60), (-6.4, -.25, .90), (-6.9, -.12, .88)], .0165, .10, 8)
    cylinder(mb, M["gw_grau"], (X_MITTE + .02, .55, .88), (X_MITTE - .16, .55, .88), .035, 10); return mb


def stoffe(M, rot): M["bock_platte"] = neu("GW Aufliegeplatte", srgb(26, 26, 27), rough=.42, metal=.35); M["bock_rot"] = rot; return M


# (Name, Lage aus Sicht des Betrachters gemessen vom Wagenende nach innen, Höhe, Breite)
SCHILDER_NAH = [("bogen", 8.92, 1.030, .22), ("rampe", 8.92, .940, .22), ("lade", 7.72, .900, .40), ("lueb", 7.24, .905, .36), ("aufsetz", 7.60, .700, .15), ("eigen", 6.10, .960, .29), ("raster", 5.72, .780, .64), ("berg", 5.30, 1.070, .18)]


def schilder(T, mb, k, nr, logo, ende, hoehe=.30):
    """Anschriften einer Hälfte. ende 'a': Nummer und Lastgrenzen, 'b': dieselben am anderen Wagenende."""
    f = k("bogen")
    for s in (1, -1):
        # aus Sicht des Betrachters: Seite s = 1 zeigt +x links, also xv = -x; Seite s = -1 xv = x
        xv = lambda x: -s * x; S = lambda n, x, z, b, y=Y_A: T.seite(mb, n, s, xv(x), z, y, b, anker="m")
        S(k("bogen"), 8.42, 1.040, .22); S(k("rampe"), 8.42, .945, .22); S(k("lade"), 7.62, .930, .40); S(k("lueb"), 7.12, .930, .36); S(k("aufsetz"), 7.42, .660, .15); S(k("dz"), 7.02, .720, .34); S(k("gewicht"), 5.95, .690, .30); S(k("bremse"), 5.98, .880, .38); S("zettel", 5.62, .930, .24); S(k("berg"), 5.32, 1.070, .17)
        S(logo, 1.270, .845, None) if False else T.seite(mb, logo, s, xv(1.270), .840, Y_A, h=min(hoehe, 1.02 * T.M[logo][1] / T.M[logo][0]), anker="m"); S(nr, -.520, .820, .62); S(k("raster"), -1.880, .835, .62); S(k("rev"), -3.340, .850, .46); S(k("eigen"), -3.340, .705, .28); S(k("halter"), -4.90, .750, .60); S("blitz", -6.35, 1.010, .12)


def aufstellen(anhaenger_x=X_BOCK): return anhaenger_x, Z_TASCHE
