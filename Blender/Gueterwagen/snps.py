"""Rungenwagen Snps 719 der DB Cargo: Länge über Puffer 20,84 m, Drehzapfenabstand 15,80 m, acht Paar Doppelrungen mit Zurrgurten,
Blattfeder-Drehgestelle der Bauart 665. Form nach dem Datenblatt und den Werkfotos (leer und mit Rundholz)."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, handrad, u_profil, ebene_x, ebene_y, ebene_z
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, mat4, rot_x, tube
import ende_gw as EN
import ladung as LA

LUEP, DZ, XK, XP = 20.840, 15.800, 9.800, 10.420
Z_OK, Z_BODEN, Z_RUNGE, Y_RUNGE, Y_ST = 1.170, 1.280, 3.280, 1.3615, 1.205          # Oberkante Langträger, Ladeschwellen, Rungen, lichte Weite, Steg
RUNGEN = (-7.900, -5.625, -3.375, -1.125, 1.125, 3.375, 5.625, 7.900)
STAPEL = (-6.7625, -2.250, 2.250, 6.7625)
UNTEN = [(9.800, .910), (6.200, .910), (4.200, .505), (0.0, .505)]


def _runge(mb, M, la, x, s):
    """Doppelrunge: zwei Hohlprofile mit Schrägkopf und Fuß, Bindebleche, weiße Schonleisten innen, Gurt, Kette und Spannhebel."""
    y0, y1 = Y_RUNGE, Y_RUNGE + .165
    for e in (1, -1):
        a, b = x + e * .045, x + e * .215; c = (a + b) / 2; T = np.array([(y0, 1.20), (y1, 1.20), (y1, Z_RUNGE - .105), (y1 - .095, Z_RUNGE), (y0 + .020, Z_RUNGE), (y0, Z_RUNGE - .020)]); g = Polygon([(s * p, z) for p, z in T]); laengs(mb, la, g, a, b)
        f = Polygon([(c - .085, 1.330), (c + .085, 1.330), (c + .085, 1.190), (c + .058, .900), (c - .058, .900), (c - .085, 1.190)]); q = Polygon([(c, 1.055), (c + .044, 1.150), (c + .036, 1.225), (c, 1.255), (c - .036, 1.225), (c - .044, 1.150)]).buffer(.006, quad_segs=2); quer(mb, la, f.difference(q), s * (y1 + .001), s * (y1 + .024)); ebene_y(mb, M["gw_schwarz"], q.buffer(.004), s * (y1 + .0025), s); add_lathe(mb, M["schraube_dunkel"], [(0.0, .020), (.017, .020), (.021, .012), (.021, 0.0)], 6, mat4(rot_x(-s * math.pi / 2), (c, s * (y1 + .002), 1.165)), smooth=False)
        quer(mb, la, Polygon([(c - .084, 1.200), (c + .084, 1.200), (c + .057, .905), (c - .057, .905)]), s * (y0 + .020), s * (y1 + .001)); [quader(mb, la, (c + d - .006, c + d + .006), (s * (y1 + .024), s * (y1 + .040)), (1.120, 1.420)) for d in (-.079, .079)]
        quader(mb, M["gw_weiss"], (c - .036, c + .036), (s * (y0 - .012), s * (y0 + .002)), (1.360, 3.140), r=.004); [add_lathe(mb, M["gw_grau"], [(0.0, .003), (.010, .003), (.011, 0.0)], 8, mat4(rot_x(s * math.pi / 2), (c, s * (y0 - .012), z))) for z in (1.45, 1.95, 2.55, 3.06)]
    for a, b in ((2.93, 3.05), (2.38, 2.56), (1.86, 2.04), (1.200, 1.420)): quader(mb, la, (x - .046, x + .046), (s * (y0 + .012), s * (y0 + .024)), (a, b))
    for z in (3.10, 2.70, 2.22): cylinder(mb, M["gw_grau"], (x - .047, s * (y0 + .085), z), (x + .047, s * (y0 + .085), z), .014, 8)
    quader(mb, M["gw_gurt"], (x - .025, x + .025), (s * (y0 + .092), s * (y0 + .099)), (2.62, 3.115)); add_box(mb, M["gw_zink"], (.050, .022, .060), (x, s * (y0 + .096), 2.60), r=.006); Z = np.arange(2.545, 1.75, -.052)
    for i, z in enumerate(Z): add_box(mb, M["gw_grau"], ((.030, .010, .050) if i % 2 else (.010, .030, .050)), (x, s * (y0 + .096), z), r=0)
    quader(mb, M["gw_schwarz"], (x - .018, x + .018), (s * (y0 + .070), s * (y0 + .110)), (.990, 1.755)); quader(mb, la, (x - .044, x + .044), (s * (y0 + .010), s * (y0 + .060)), (.930, 1.200))
    # Spannhebel neben der Runge, Spitze gelb
    h = -s; xa = x + h * .255; quader(mb, la, (x + h * .150, x + h * .330), (s * Y_ST, s * (y0 + .090)), (1.020, 1.150)); add_lathe(mb, M["gw_grau"], [(0.0, .030), (.055, .030), (.062, .018), (.062, 0.0)], 14, mat4(rot_x(-s * math.pi / 2), (xa + h * .035, s * (y0 + .090), 1.055))); p = [np.array([xa + h * a, s * (y0 + .112), z]) for a, z in ((.010, 1.130), (.115, 1.060), (.290, .790), (.325, .715))]; [balken(mb, la if i < 2 else M["gw_gelb"], p[i], p[i + 1], .052 - .008 * i, .014, (1, 0, 0)) for i in range(3)]


def _ende(M, la):
    mb = MeshBuilder(); EN.zug_stoss(mb, M, la, XK, XP, zh=.880); EN.kopfstueck(mb, la, XK, 1.330, .845, Z_OK); EN.rost(mb, M, (XK - .140, XK + .200), (-1.360, -1.060), .420); rohr(mb, la, [(XK + .030, -1.085, .405), (XK + .030, -1.085, .700), (XK - .040, -1.200, .850)], .017, .06, 10); EN.griffbuegel(mb, M, XK + .035, -1.345, 1.120, 1.900, .110, .0145, 1, fuss=.640, la=la); quader(mb, la, (XK - .06, XK + .065), (-1.385, -1.300), (.660, 1.100))
    EN.tritt(mb, M, la, XK + .060, 1, 1.340, .440, .860); EN.bodengriff(mb, M, XK - .300, 1, 1.330, .900, 1.090)
    for s in (1, -1):
        quer(mb, la, Polygon([(XK - .430, .845), (XK, .845), (XK, Z_OK), (XK - .430, Z_OK)]), s * 1.318, s * 1.332); quer(mb, la, Polygon([(XK - .430, .930), (XK - .430, 1.095), (XK - .600, 1.095), (XK - .800, 1.000), (XK - .800, .930)]), s * Y_ST, s * 1.330); EN.seilhaken(mb, M, XK - .850, s, 1.300, .945); EN.lampenhalter(mb, M, XK, s * 1.230, 1.120, la)
        quader(mb, la, (XK - .050, XK), (s * .20, s * 1.20), (Z_OK, Z_BODEN - .004), r=.006)
    return mb


def wagen(M, la):
    """Untergestell mit Boden, Ladeschwellen und allen Rungen."""
    mb = MeshBuilder(); U = np.array([(-x, z) for x, z in UNTEN] + [(x, z) for x, z in UNTEN[::-1][1:]]); W = Polygon([(-XK, Z_OK), (XK, Z_OK)] + [(x, z) for x, z in UNTEN] + [(-x, z) for x, z in UNTEN[::-1]]).buffer(0); gu = Polygon(np.vstack([U, (U + [0, .018])[::-1]])).buffer(0)
    for s in (1, -1):
        quer(mb, la, W, s * (Y_ST - .010), s * Y_ST); quader(mb, la, (-XK, XK), (s * 1.085, s * 1.330), (Z_OK - .018, Z_OK)); quer(mb, la, gu, s * 1.100, s * 1.325)
        for x in (*np.arange(-8.95, 9.0, 1.19),):
            if min(abs(x - r) for r in RUNGEN) > .42:
                z = float(np.interp(abs(x), [0, 4.2, 6.2, 9.8], [.505, .505, .910, .910])) + .018; quer(mb, la, Polygon([(x - .006, z), (x + .006, z), (x + .006, Z_OK - .018), (x - .006, Z_OK - .018)]), s * Y_ST, s * 1.310)
        for x in RUNGEN: quader(mb, la, (x - .220, x + .220), (s * Y_ST, s * (Y_RUNGE + .012)), (.935, 1.152))
    for x in RUNGEN: quader(mb, la, (x - .160, x + .160), (-Y_ST + .008, Y_ST - .008), (.935, Z_OK - .004)); quader(mb, M["gw_schwelle"], (x - .150 + .33, x + .150 + .33) if False else (x - .055 + .45, x + .055 + .45), (-1.275, 1.275), (Z_OK, Z_BODEN), r=.008); quader(mb, M["gw_schwelle"], (x - .055 - .45, x + .055 - .45), (-1.275, 1.275), (Z_OK, Z_BODEN), r=.008)
    ebene_z(mb, M["gw_boden"], box(-XK + .06, -1.200, XK - .06, 1.200), Z_OK - .003, 1); ebene_z(mb, la, box(-XK + .06, -1.200, XK - .06, 1.200), Z_OK - .012, -1)
    for a, b in ((-XK + .3, -8.2), (8.2, XK - .3), *((RUNGEN[i] + .56, RUNGEN[i + 1] - .56) for i in range(7))): [quader(mb, M["gw_rost"], (a, b), (y - .235, y + .235), (Z_OK - .003, Z_OK + .020)) for y in (-.72, 0, .72)]
    for x in np.arange(-3.6, 3.7, 1.2): quader(mb, la, (x - .006, x + .006), (-Y_ST + .008, Y_ST - .008), (.72, Z_OK - .02))
    for e in (1, -1):
        quader(mb, la, (e * 7.55, e * 8.25), (-Y_ST + .008, Y_ST - .008), (.930, Z_OK - .008)); add_lathe(mb, la, [(0.0, -.022), (.150, -.022), (.185, 0.0), (.185, .02)][::-1], 24, mat4(None, (e * 7.9, 0, .930))); [quader(mb, la, (e * 7.9 - .17, e * 7.9 + .17), (s * .78, s * .92), (.900, .932)) for s in (1, -1)]
        for s in (1, -1): laengs(mb, la, u_profil(s * .330, .905, 1.150, .085, .013, s), e * 8.25, e * (XK - .014)); balken(mb, la, (e * 8.26, s * .42, 1.05), (e * (XK - .06), s * 1.17, 1.05), .15, .012); laengs(mb, la, u_profil(s * .52, .80, 1.150, .080, .012, s), 0, e * 7.55)
    for x in RUNGEN: [_runge(mb, M, la, x, s) for s in (1, -1)]
    K = _ende(M, la); mb.extend(K); mb.extend(K, np.diag([-1.0, -1, 1, 1]))
    EN.luftbehaelter(mb, M, (-1.35, .62, .62), (.05, .62, .62), .160); EN.luftbehaelter(mb, M, (-1.25, -.62, .64), (-.25, -.62, .64), .130); EN.steuerventil(mb, M, .85, -.40, .66); rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (8.4, -.26, .87), (4.4, -.26, .70), (.85, -.25, .72), (-4.4, .26, .70), (-8.4, .26, .87), (-XK + .02, .300, 1.052)], .0165, .10, 8)
    for e in (1, -1): EN.bremszylinder(mb, M, e * 5.4, 0, .80, .150, .30, -e)
    for s in (1, -1): handrad(mb, M["gw_gelb"], (-s * 3.930, s * 1.375, .820), (0, s, 0), .185); cylinder(mb, la, (-s * 3.930, s * Y_ST, .820), (-s * 3.930, s * 1.330, .820), .040, 12); EN.umstellhebel(mb, M, la, s * 1.760, s, Y_ST + .002, .760, "gw_rot", 30); EN.loeseruf(mb, M, s, s * .35, 1.300, .560)
    return mb


def gurte(mb, M, K, x, z0):
    """Zurrgurt über den Stapel: von Runge zu Runge, liegt auf den obersten Stämmen auf."""
    q = LA.huelle(K, 2 * Y_RUNGE, 1.60); P = [(s * p, z) for s in (1,) for p, z in ((Y_RUNGE + .090, Z_RUNGE - .150),)]; q = q[np.abs(q[:, 0]) < Y_RUNGE - .02] + [0, z0]; o = q[q[:, 1] > 2.40] if (q[:, 1] > 2.40).any() else q; pts = np.vstack([[(Y_RUNGE + .088, 3.112)], o, [(-Y_RUNGE - .088, 3.112)]]); from shapely.geometry import MultiPoint
    h = np.array(MultiPoint(list(map(tuple, pts)) + [(Y_RUNGE + .088, 1.0), (-Y_RUNGE - .088, 1.0)]).convex_hull.exterior.coords[:-1]); h = h[h[:, 1] > 1.5]; h = h[np.argsort(-h[:, 0])]; d = .004
    for (y0, a), (y1, b) in zip(h[:-1], h[1:]): v = np.array([y1 - y0, b - a]); n = np.array([-v[1], v[0]]) / np.linalg.norm(v); n = n if n[1] > 0 else -n; A, B_ = np.array([y0, a]), np.array([y1, b]); g = Polygon([A, B_, B_ + n * d, A + n * d]); laengs(mb, M["gw_gurt"], g, x - .025, x + .025)


def holz(mb, M, art="eiche", saat=11):
    """Vier Holzstapel, jeder von zwei Rungenpaaren gehalten, mit Zurrgurten."""
    r = (.170, .345) if art == "eiche" else (.090, .165)
    for i, xm in enumerate(STAPEL):
        t = MeshBuilder(); K = LA.stapel(t, M["holz_" + art], 2 * Y_RUNGE - .050, 1.93, 4.36, *r, saat + i); T = np.eye(4); T[:3, 3] = (xm, 0, Z_BODEN + .003); mb.extend(t, T); [gurte(mb, M, K, x, Z_BODEN + .003) for x in RUNGEN if abs(x - xm) < 1.5]


def stoffe(M): M["gw_schwelle"] = neu("GW Ladeschwelle", srgb(74, 56, 42), rough=.85); M["gw_boden"] = neu("GW Boden Riffelblech", srgb(96, 98, 99), rough=.55, metal=.45); M["gw_gurt"] = neu("GW Zurrgurt", srgb(30, 32, 36), rough=.75); return M


# (Name, Lage aus Sicht des Betrachters, Höhe der Mitte, Breite)
SCHILDER = [("lueb", -9.02, 1.050, .36), ("rampe", -7.42, 1.060, .22), ("lade", -6.98, 1.045, .36), ("bogen", -6.44, 1.060, .22), ("eigen", -4.72, 1.000, .27), ("raster", -2.94, .900, .70), ("nr", -.42, .860, .72), ("bremse", .41, 1.000, .38), ("gewicht", .41, .860, .30), ("logo", 1.760, .860, None), ("rev", 2.420, .900, .46), ("dz", 4.880, 1.060, .32), ("halter", 2.430, .720, .60), ("berg", 4.560, 1.050, .17), ("aufsetz", 6.25, 1.070, .12)]


def schilder(T, mb, k, nr, logo, hoehe=.36):
    """Anschriften an beiden Langträgern; k gibt den Namen im Bild, logo das Zeichen des Halters."""
    for s in (1, -1):
        for n, x, z, b in SCHILDER:
            if n == "logo": T.seite(mb, logo, s, x, z, Y_ST, h=min(hoehe, .62 * T.M[logo][1] / T.M[logo][0]))
            else: T.seite(mb, nr if n == "nr" else k(n), s, x, z, Y_ST, b)
        for x in RUNGEN: T.seite(mb, "r", s, -s * x + .130, 1.700, Y_RUNGE + .165, .130, anker="m")
        T.seite(mb, "zettel", s, -5.23, .975, Y_ST, .24)
