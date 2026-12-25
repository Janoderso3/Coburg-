"""Containertragwagen Sgns 696 der DB Cargo: Länge über Puffer 19,64 m, Drehzapfenabstand 14,20 m, Ladelänge 18,40 m, Ladehöhe 1,155 m.
Form nach der Typzeichnung und dem Werkfoto; Aufsetzzapfen an den Plätzen für 3 x 20 Fuß, 40 Fuß, 45 Fuß und Wechselbehälter."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, doppelt, rohr, quader, balken, handrad, i_profil, u_profil, ebene_y
import bau
from bau import MeshBuilder, add_lathe, cylinder, extrude_2d, mat4, plane_map, rot_x
import ende_gw as EN

LUEP, DZ, XK, XP, Z_LADE = 19.640, 14.200, 9.200, 9.820, 1.155
Y_ST, Y_ACHSE, Z_ACHSE = 1.240, 1.312, 1.096          # Stegblech außen, Klappachse der Zapfen
UNTEN = [(9.200, .905), (5.370, .905), (3.330, .345), (0.0, .345)]
ZAPFEN = (9.077, 7.300, 5.993, 3.223, 2.927, 1.550)          # jeweils auch bei -x
SITZ = {"3x20": (9.077, 3.223, 2.927), "40+20": (9.077, 3.223, 2.927, -9.077), "45": (5.993,), "40": (5.993,)}


def z_unten(x):
    p = np.array(UNTEN[::-1]); return float(np.interp(abs(x), p[:, 0], p[:, 1]))


def _zapfen(M):
    """Klappbarer Aufsetzzapfen im Bild der Klappachse: a nach innen, h nach oben (Netz in x, a, h)."""
    mb = MeshBuilder(); g = M["gw_gelb"]; a0 = Y_ACHSE - 1.1295; quader(mb, g, (-.112, .112), (.052, .272), (.059, .073)); extrude_2d(mb, g, Polygon([(-.046, .073), (.046, .073), (.046, .142), (.022, .176), (-.022, .176), (-.046, .142)]), .058, plane_map((0, a0 - .029, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))); [ebene_y(mb, M["gw_schwarz"], bau.rrect_c(0, .128, .020, .020, .0099, 3), a0 + s * .0296, s) for s in (1, -1)]
    for s in (1, -1): quer(mb, g, Polygon([(s * .074 - .015, -.018), (s * .074 + .015, -.018), (s * .074 + .015, .073), (s * .074 - .015, .073)]), -.016, .060)
    cylinder(mb, g, (-.128, 0, 0), (.128, 0, 0), .0135, 8); return mb


def _setze_zapfen(mb, Z, x, s, oben):
    T = np.eye(4); T[:3, 3] = [x, s * Y_ACHSE, Z_ACHSE]; T[:3, 1], T[:3, 2] = ((0, -s, 0), (0, 0, 1)) if oben else ((0, 0, -1), (0, s, 0)); mb.extend(Z, T)


def wagen(M, la, sitz="3x20"):
    """Fahrgestell mit allen festen Teilen. sitz bestimmt, welche Zapfen hochgeklappt sind."""
    mb = MeshBuilder(); Z = _zapfen(M); W = doppelt([(0.0, Z_LADE)] + [(XK, Z_LADE)])[:0] or Polygon([(-XK, Z_LADE), (XK, Z_LADE)] + [(x, z) for x, z in UNTEN] + [(-x, z) for x, z in UNTEN[::-1]]).buffer(0); U = np.array([(-x, z) for x, z in UNTEN] + [(x, z) for x, z in UNTEN[::-1][1:]]); gurt = Polygon(np.vstack([U, (U + [0, .015])[::-1]])).buffer(0); auf = {round(a, 3) for q in (SITZ[sitz],) for a in (list(q) if sitz == "40+20" else [*q, *(-v for v in q)])}
    for s in (1, -1):
        quer(mb, la, W, s * (Y_ST - .011), s * Y_ST); quader(mb, la, (-XK, XK), (s * 1.085, s * 1.300), (Z_LADE - .015, Z_LADE)); quer(mb, la, gurt, s * 1.150, s * 1.310)
        for a in ZAPFEN:
            for x in (a, -a):
                oben = round(x, 3) in auf or round(-x if sitz != "40+20" else x, 3) in auf; _setze_zapfen(mb, Z, x, s, oben)
                for d in (-.045, .045): quer(mb, la, Polygon([(x + d - .006, .985), (x + d + .006, .985), (x + d + .006, 1.090), (x + d - .006, 1.090)]), s * Y_ST, s * (Y_ST + .085))
                if abs(x) < 3.25 and round(abs(x), 3) != 2.927: b = .150 if abs(x) > 3 else .052; xm = x if abs(x) < 3 else math.copysign(3.075, x); quader(mb, la, (xm - b, xm + b), (s * Y_ST, s * 1.300), (z_unten(xm) + .015, .985), r=.010)
        for x in (.62, -.62, 2.20, -2.20): quader(mb, la, (x - .0065, x + .0065), (s * Y_ST, s * 1.298), (z_unten(x) + .015, Z_LADE - .015))
        for x in (4.350, -4.350, 6.400, -6.400, 8.250, -8.250): quader(mb, la, (x - .0065, x + .0065), (s * Y_ST, s * 1.290), (z_unten(x) + .015, Z_LADE - .015))
    # Quer- und Längsverband, von oben sichtbar
    for x in (0.0, 1.550, 3.075, 4.500, 5.993): [laengs(mb, la, box(-1.232, .880, 1.232, 1.140).difference(box(-1.4, .892, 1.4, 1.128)), a - .045, a + .045) or quader(mb, la, (a - .006, a + .006), (-1.232, 1.232), (.892, 1.128)) for a in ({x, -x})]
    for e in (1, -1):
        quader(mb, la, (e * 6.850, e * 7.350), (-1.230, 1.230), (.905, 1.140), r=.004); add_lathe(mb, la, [(0.0, -.012), (.150, -.012), (.180, 0.0), (.180, .020)][::-1], 24, mat4(None, (e * 7.1, 0, .905))); [quader(mb, la, (e * 7.1 - .17, e * 7.1 + .17), (s * .780, s * .920), (.897, .910)) for s in (1, -1)]
        for s in (1, -1):
            laengs(mb, la, u_profil(s * .330, .905, 1.140, .085, .013, s), e * 7.350, e * (XK - .014)); laengs(mb, la, u_profil(s * .560, .940, 1.140, .070, .011, s), e * 3.120, e * 6.850); balken(mb, la, (e * 7.360, s * .420, 1.090), (e * (XK - .060), s * 1.180, 1.090), .090, .012); balken(mb, la, (e * 3.090, s * .580, 1.100), (e * 1.560, s * 1.220, 1.100), .080, .012)
        EN.kopfstueck(mb, la, e * XK, 1.300, .890, Z_LADE) if e > 0 else mb.extend(_kopf(la), np.diag([-1.0, -1, 1, 1]))
    _bremse(mb, M, la); K = _ende(M, la); mb.extend(K); mb.extend(K, np.diag([-1.0, -1, 1, 1])); return mb


def _kopf(la): m = MeshBuilder(); EN.kopfstueck(m, la, XK, 1.300, .890, Z_LADE); return m


def _ende(M, la):
    """Teile eines Wagenendes: Zug- und Stoßeinrichtung, Tritte, hoher Haltebügel, Seilhaken und Warnanstrich."""
    mb = MeshBuilder(); EN.zug_stoss(mb, M, la, XK, XP, zh=.895); EN.tritt(mb, M, la, XK + .070, 1, 1.340, .440, .890); EN.rost(mb, M, (XK - .010, XK + .220), (1.040, 1.330), .985); EN.bodengriff(mb, M, XK - .070, 1, 1.300, .900, 1.120)
    EN.rost(mb, M, (XK - .100, XK + .240), (-1.360, -1.060), .440); rohr(mb, M["gw_zink"], [(XK + .060, -1.085, .425), (XK + .060, -1.085, .700), (XK - .030, -1.200, .905)], .017, .06, 10); EN.griffbuegel(mb, M, XK + .045, -1.330, 1.215, 2.195, .230, .0165, 1, fuss=.780, la=la); quader(mb, la, (XK - .060, XK + .075), (-1.345, -1.285), (.905, 1.010))
    for s in (1, -1):
        x = 6.250 if s > 0 else 6.250; p = np.array([[x + .260, s * 1.300, 1.050], [x - .210, s * 1.300, 1.080], [x - .210, s * 1.385, .930], [x + .260, s * 1.385, .930]]); EN.seilhaken(mb, M, x - .150, s, 1.335, .905); _warnblech(mb, M, p, s); _warnstange(mb, M, np.array([x - .600, s * 1.372, .985]), np.array([x + .620, s * 1.372, .985])); [cylinder(mb, la, (x + d, s * 1.295, .985), (x + d, s * 1.372, .985), .010, 6) for d in (-.560, .580)]
    return mb


def _warnblech(mb, M, p, s, n=7):
    """Schräges Blech am Seilhaken mit gelb-schwarzen Streifen (p: innen hinten, innen vorn, außen vorn, außen hinten)."""
    blech(mb, M["gw_gelb"], p, .005); nn = np.cross(p[1] - p[0], p[2] - p[0]); nn /= np.linalg.norm(nn); nn = nn if nn[2] > 0 else -nn; q = lambda a, b: p[0] + (p[1] - p[0]) * a + (p[3] - p[0]) * b + nn * .0036
    for i in range(n): a = (i + .25) / n; mb.add(np.array([q(a, .06), q(a + .5 / n, .06), q(min(1, a + .5 / n + .06), .94), q(min(1, a + .06), .94)]), [(0, 1, 2, 3)], M["gw_schwarz"], flip_to=np.tile(nn, (4, 1)))


def _warnstange(mb, M, a, b, n=16):
    """Seilhalter: Rundstahl, abwechselnd gelb und schwarz."""
    t = np.linspace(0, 1, n + 1); [cylinder(mb, M["gw_gelb" if i % 2 == 0 else "gw_schwarz"], a + (b - a) * t[i], a + (b - a) * t[i + 1], .0125, 8, caps=i in (0, n - 1)) for i in range(n)]


def _bremse(mb, M, la):
    """Bremszylinder je Drehgestell, Luftbehälter, Steuerventil, Leitungen, Handbremsrad und Umstellhebel."""
    EN.luftbehaelter(mb, M, (-1.250, .520, .760), (.150, .520, .760), .165); EN.luftbehaelter(mb, M, (-1.250, -.520, .790), (-.250, -.520, .790), .135); EN.steuerventil(mb, M, .680, -.420, .800)
    for e in (1, -1): EN.bremszylinder(mb, M, e * 4.900, 0, .940 - .05, .150, .300, -e); cylinder(mb, M["gw_schwarz"], (e * 5.3, 0, .640), (e * 6.4, 0, .560), .018, 8)
    rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (7.55, -.250, 1.030), (3.2, -.250, 1.030), (.680, -.250, .870), (-3.2, .250, 1.030), (-7.55, .250, 1.030), (-XK + .02, .300, 1.052)], .0165, .10, 8)
    for s in (1, -1):
        handrad(mb, M["gw_gelb"], (-s * 2.560, s * 1.345, .760), (0, s, 0), .190); cylinder(mb, la, (-s * 2.560, s * 1.24, .760), (-s * 2.560, s * 1.300, .760), .045, 14); EN.umstellhebel(mb, M, la, s * -1.080 + 0, s, Y_ST + .002, .820, "gw_rot", 30); EN.loeseruf(mb, M, s, -s * .100, 1.300, .400)
        x = s * 1.050; [quader(mb, la, (x + d - .011, x + d + .011), (s * 1.244, s * 1.300), (.420, 1.060)) for d in (-.210, .210)]; [cylinder(mb, la, (x - .210, s * 1.286, z), (x + .210, s * 1.286, z), .0125, 8) for z in (.480, .720, .960)]


# (Name, Lage aus Sicht des Betrachters (linke Kante), Höhe der Mitte, Breite); wie am Werkfoto: Nummer in der Mitte, Zeichen rechts davon
SCHILDER = [("rampe", -8.760, 1.030, .22), ("bogen", -8.500, 1.030, .22), ("halter", -5.300, 1.010, .62), ("raster", -4.300, .800, .74), ("nr", -.440, .690, .90), ("eigen", 3.290, .880, .30), ("lueb", 3.680, .885, .34), ("lade", 3.680, .765, .34), ("dz", 3.290, .755, .32), ("rev", 4.420, .950, .44), ("bremse", 5.020, 1.020, .38), ("berg", 6.900, 1.020, .16), ("rampe", 8.300, 1.030, .22), ("bogen", 8.560, 1.030, .22), ("aufsetz", 5.500, 1.020, .13)]


def schilder(T, mb, k, nr, logo, hoehe=.40):
    """Anschriften an beiden Langträgern."""
    for s in (1, -1):
        for n, x, z, b in SCHILDER: T.seite(mb, nr if n == "nr" else k(n), s, x, z, Y_ST, b)
        W, H = T.M[logo]; T.seite(mb, logo, s, 1.930, .760, Y_ST, h=min(hoehe, .500 * H / W), anker="m"); T.seite(mb, "zettel", s, -2.560, .720, Y_ST, .300, anker="m"); T.seite(mb, "tafel", s, -1.900, .720, Y_ST, .400, anker="m")
