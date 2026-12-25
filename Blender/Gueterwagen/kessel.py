"""Kesselwagen 95 m³ für Mineralöl (Zans): Länge über Puffer 17,00 m, Drehzapfenabstand 11,46 m, Kessel 14,93 m lang, 2,90 m dick und zur
Mitte hin um 1 Grad geneigt. Form nach der Typzeichnung im Güterwagenkatalog der DB Cargo und dem Werkfoto."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, blech, handrad, i_profil, u_profil, ebene_x, ebene_y, ebene_z
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, rot_y, tube
import anschriften_gw as AN
import ende_gw as EN

LUEP, DZ, XK, XP = 17.000, 11.460, 7.880, 8.500
R, ZA, TAN, XT = 1.450, 2.692, math.tan(math.radians(1.0)), 7.465          # Halbmesser, Achse in der Mitte, Neigung, Kesselende
BODEN = [(0.0, 0.0), (.36, .014), (.70, .058), (.98, .128), (1.18, .212), (1.31, .305), (1.395, .410), (1.437, .500), (R, .580)]
SATTEL = [(4.02, 1.700), (4.95, 1.470), (5.12, 1.430), (5.18, 1.380), (5.18, 1.250), (7.47, 1.250), (7.47, 1.330), (6.52, 1.500), (6.41, 1.545), (6.44, 1.605), (7.12, 1.860), (7.06, 1.930), (3.78, 1.805), (3.70, 1.760), (3.76, 1.700)]


def achse(x): return ZA + TAN * abs(x)


def _mantel(mb, mat, n=60):
    """Kessel mit gewölbten Böden als ein glatter Zug aus Ringen."""
    X = [-XT + t for _, t in BODEN] + [-5.0, -2.95, -.95, -.25, 0.0, .25, .95, 2.95, 5.0] + [XT - t for _, t in BODEN[::-1]]; Q = [r for r, _ in BODEN] + [R] * 9 + [r for r, _ in BODEN[::-1]]; a = np.linspace(0, 2 * math.pi, n + 1); P, N = [], []
    for i, (x, r) in enumerate(zip(X, Q)):
        j, k = max(0, i - 1), min(len(X) - 1, i + 1); dx, dr = X[k] - X[j], Q[k] - Q[j]; q = math.hypot(dx, dr); nx, nr = -dr / q, dx / q; st = 0 if x == 0 else math.copysign(TAN, x)
        if i == 0: nx, nr = -1.0, 0.0
        if i == len(X) - 1: nx, nr = 1.0, 0.0
        P += [(x, r * math.sin(t), achse(x) + r * math.cos(t)) for t in a]; N += [np.array([nx - nr * st * math.cos(t), nr * math.sin(t), nr * math.cos(t)]) for t in a]
    P, N = np.array(P), np.array(N); N /= np.linalg.norm(N, axis=1)[:, None]; c = n + 1; F = [(i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j) for i in range(1, len(X) - 2) for j in range(n)] + [(j, c + j, c + j + 1) for j in range(n)] + [((len(X) - 2) * c + j, (len(X) - 1) * c + j, (len(X) - 2) * c + j + 1) for j in range(n)]; mb.add(P, F, mat, normals=N, flip_to=N)


def _ring(mb, mat, x, n=60):
    """Verstärkungsring, leicht gewölbt aufgesetzt."""
    a = np.linspace(0, 2 * math.pi, n + 1); prof = [(-.052, -.004), (-.040, .026), (0.0, .038), (.040, .026), (.052, -.004)]; nn = [(-.9, .43), (-.55, .84), (0, 1), (.55, .84), (.9, .43)]; P = np.array([(x + d, (R + h) * math.sin(t), achse(x) + (R + h) * math.cos(t)) for d, h in prof for t in a]); N = np.array([(p, q * math.sin(t), q * math.cos(t)) for p, q in nn for t in a]); c = n + 1; mb.add(P, [(i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j) for i in range(4) for j in range(n)], mat, normals=N, flip_to=N)


def _auflage(mb, mat, x0, x1, s, w0, w1, d=.010):
    """Blech auf dem Kesselmantel zwischen den Winkeln w0 und w1 (Grad, 0 = oben, 180 = unten) auf der Seite s."""
    a = np.radians(np.linspace(w0, w1, 5)); X = np.linspace(x0, x1, 5); P = np.array([(x, s * (R + d) * math.sin(t), achse(x) + (R + d) * math.cos(t)) for x in X for t in a]); N = np.array([(0, s * math.sin(t), math.cos(t)) for _ in X for t in a]); mb.add(P, [(i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j) for i in range(4) for j in range(4)], mat, normals=N, flip_to=N)


def _leiter(mb, mat, x, y, z0, z1, s, breit=.34, teilung=.285):
    """Leiter an der Seite s: Holme in x-Richtung nebeneinander."""
    for d in (-breit / 2, breit / 2): quader(mb, mat, (x + d - .006, x + d + .006), (y - .025, y + .025), (z0, z1))
    [cylinder(mb, mat, (x - breit / 2, y, z), (x + breit / 2, y, z), .011, 6, caps=False) for z in np.arange(z0 + .06, z1 - .02, teilung)]


def _dom(mb, M, g):
    """Domdeckel, Lüftungsventile und Riffelblech-Bühne auf dem Scheitel."""
    z = ZA + R; add_lathe(mb, g, [(0.0, .075), (.200, .070), (.262, .050), (.275, .020), (.300, .020), (.300, -.06)], 28, mat4(None, (0, 0, z - .010))); [cylinder(mb, M["gw_zink"], (.285 * math.cos(a), .285 * math.sin(a), z), (.285 * math.cos(a), .285 * math.sin(a), z + .060), .013, 6) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]; quader(mb, M["gw_zink"], (-.05, .05), (-.36, -.24), (z + .02, z + .075), r=.008); rohr(mb, M["gw_zink"], [(-.12, .20, z + .06), (-.12, .30, z + .12), (.12, .30, z + .12), (.12, .20, z + .06)], .010, .03, 6, 2)
    for x in (-1.310, 1.120): q = achse(x) + R; add_lathe(mb, g, [(0.0, .130), (.075, .126), (.090, .100), (.090, .040), (.120, .034), (.120, -.03)], 18, mat4(None, (x, 0, q - .01))); handrad(mb, M["gw_zink"], (x, .26, q + .02), (0, .5, 1), .075, dicke=.007, nabe=.015, tief=.04)
    st = M["gw_rost"]
    for s in (1, -1):
        for a, b in ((-1.800, -.440), (.440, 1.800)): _rost(mb, M, a, b, s * .30, s * .72, z + .070)
        _rost(mb, M, -.440, .440, s * .36, s * .72, z + .070); [quader(mb, st, (x - .02, x + .02), (s * .40, s * .70), (z - .22, z + .045)) for x in (-1.72, -.60, .60, 1.72)]
        rohr(mb, M["wagen_grau"], [(-.880, s * (R + .055), 3.630), (-.880, s * (R + .110), 3.660), (.880, s * (R + .110), 3.660), (.880, s * (R + .055), 3.630)] if False else [(-.880, s * 1.115, 3.660), (-.880, s * 1.180, 3.660), (.880, s * 1.180, 3.660), (.880, s * 1.115, 3.660)], .017, .05, 8)


def _rost(mb, M, x0, x1, y0, y1, z, d=.028):
    m = M["gw_rost"]; y0, y1 = sorted((y0, y1)); r = box(x0, y0, x1, y1); hoch(mb, m, r.difference(r.buffer(-.006, join_style=2)), z - d, z); n = max(3, int((x1 - x0) / .062)); [quader(mb, m, (x - .003, x + .003), (y0 + .005, y1 - .005), (z - d + .004, z - .002)) for x in np.linspace(x0, x1, n + 1)[1:-1]]; [quader(mb, m, (x0 + .005, x1 - .005), (y - .002, y + .002), (z - .014, z - .004)) for y in np.linspace(y0, y1, 5)[1:-1]]


def _laufsteg(mb, M):
    """Laufsteg vom Dom zum Wagenende mit Leiter und Bühne für die Handbremse (nur ein Wagenende)."""
    z = 4.318; g = M["wagen_grau"]
    for a, b in ((1.86, 2.75), (2.75, 4.60), (4.60, 7.18)): _rost(mb, M, a, b, -.24, .24, z)
    for x in (2.70, 3.60, 4.62, 5.60, 6.72): [quader(mb, g, (x - .018, x + .018), (s * .20 - .02, s * .20 + .02), (achse(x) + R - .035, z - .02)) for s in (1, -1)]
    x = 7.580
    for s in (1, -1): rohr(mb, g, [(7.10, s * .20, z - .02), (7.24, s * .20, z), (x, s * .20, 3.740), (x, s * .20, 1.400)], .017, .10, 8); rohr(mb, g, [(6.35, s * .245, z), (6.35, s * .245, z + .10), (7.28, s * .245, z + .10), (x + .10, s * .245, 3.90), (x + .10, s * .245, 3.45), (x, s * .20, 3.40)], .011, .08, 6)
    [cylinder(mb, g, (x, -.20, h), (x, .20, h), .012, 6, caps=False) for h in np.arange(1.62, 3.75, .285)]; [cylinder(mb, g, (7.24 + (x - 7.24) * t, -.20, z + (3.74 - z) * t), (7.24 + (x - 7.24) * t, .20, z + (3.74 - z) * t), .012, 6, caps=False) for t in (.20, .62)]
    _rost(mb, M, 7.600, 8.160, -.62, .62, 1.420); [quader(mb, g, (7.60, 8.15), (s * .60 - .02, s * .60 + .02), (1.31, 1.395)) for s in (1, -1)]; [quader(mb, g, (7.86, 7.90), (s * .60 - .02, s * .60 + .02), (1.20, 1.33)) for s in (1, -1)]
    quader(mb, g, (8.085, 8.150), (-.045, .045), (1.40, 2.350)); rohr(mb, g, [(8.13, -.60, 1.42), (8.13, -.60, 2.38), (8.13, -.18, 2.38), (8.13, -.18, 1.42)], .0165, .06, 8); rohr(mb, g, [(8.13, .18, 1.42), (8.13, .18, 2.38), (8.13, .60, 2.38), (8.13, .60, 1.42)], .0165, .06, 8); add_lathe(mb, M["gw_grau"], [(0.0, .05), (.055, .05), (.06, 0.0), (.06, -.10)], 14, mat4(None, (8.115, 0, 2.38))); rohr(mb, M["gw_gelb"], [(8.115, 0, 2.43), (8.115, .19, 2.47), (8.115, .19, 2.60)], .013, .03, 8)


def _ventile(mb, M, g):
    """Bodenventil und Auslaufstutzen in Wagenmitte, zu beiden Seiten."""
    z = M["gw_grau"]; add_lathe(mb, g, [(.17, .30), (.17, .05), (.20, .05), (.20, 0.0), (.12, -.06), (.12, -.30), (0.0, -.30)][::-1], 20, mat4(None, (0, 0, 1.06))); quader(mb, g, (-.70, .10), (-.075, .075), (.700, .800), r=.02)
    for s in (1, -1):
        for x in (0.0, -.600):
            cylinder(mb, g, (x, 0, .740), (x, s * 1.02, .740), .060, 16); add_lathe(mb, z, [(.0, .20), (.050, .195), (.068, .17), (.078, .10), (.078, .05), (.105, .05), (.105, 0.0), (.06, 0.0)], 18, mat4(rot_x(-s * math.pi / 2), (x, s * 1.02, .740))); add_box(mb, z, (.030, .05, .03), (x + .085, s * 1.16, .74)); add_lathe(mb, z, [(.105, .012), (.105, -.030), (.06, -.030)], 18, mat4(rot_x(-s * math.pi / 2), (x, s * .84, .740)))
            quader(mb, g, (x - .055, x + .055), (s * .88, s * .98), (.66, .86), r=.012); balken(mb, M["gw_rot"], (x, s * .93, .87), (x + .26, s * .93, .905), .020, .010)
        balken(mb, g, (-.62, s * .70, .78), (-.62, s * .62, 1.06), .05, .05, (1, 0, 0)); balken(mb, g, (.05, s * .70, .78), (.05, s * .62, 1.06), .05, .05, (1, 0, 0))


def _ende(M, g):
    """Kopfstück, Pratzen und Tragkasten eines Wagenendes."""
    mb = MeshBuilder(); EN.zug_stoss(mb, M, g, XK, XP, zh=.900); EN.kopfstueck(mb, g, XK, 1.330, .880, 1.316); quader(mb, g, (XK - .014, XK - .002), (-.62, .62), (.800, .900)); K = Polygon([(5.180, 1.316), (XK, 1.316), (XK, .990), (5.400, .990), (5.180, 1.240)])
    for s in (1, -1):
        quer(mb, g, K, s * 1.240, s * 1.252); [quer(mb, g, Polygon(q), s * 1.150, s * 1.325) for q in ([(5.18, 1.304), (XK, 1.304), (XK, 1.316), (5.18, 1.316)], [(5.40, .990), (XK, .990), (XK, 1.002), (5.40, 1.002)])]
        quer(mb, g, Polygon(SATTEL), s * 1.015, s * 1.027); [quader(mb, g, (x - .006, x + .006), (s * .62, s * 1.24), (1.250, 1.310)) for x in (5.25, 6.4)]; _auflage(mb, M["tank"], 3.62, 7.02, s, 131.5, 137.5); [quer(mb, g, Polygon([(x - .006, 1.31), (x + .006, 1.31), (x + .006, 1.60 if x < 6.3 else 1.45), (x - .006, 1.60 if x < 6.3 else 1.45)]), s * .80, s * 1.015) for x in (5.30, 5.86, 6.62)]
        laengs(mb, g, i_profil(s * .420, .910, 1.197, .20, .016, .012), 0.0, XK - .014); EN.rost(mb, M, (XK - .02, XK + .235), (s * 1.050, s * 1.350), .560); quader(mb, g, (XK + .012, XK + .050), (s * 1.08, s * 1.12), (.545, .92)); quader(mb, g, (XK + .012, XK + .050), (s * 1.28, s * 1.32), (.545, .92)); EN.rost(mb, M, (XK - .02, XK + .235), (s * 1.050, s * 1.350), .900)
        rohr(mb, M["gw_warngelb"] if "gw_warngelb" in M else M["gw_gelb"], [(XK - .05, s * 1.340, 1.02), (XK - .05, s * 1.400, 1.02), (XK - .75, s * 1.400, 1.02), (XK - .75, s * 1.340, 1.02)], .0125, .03, 8); EN.seilhaken(mb, M, 6.10, s, 1.252, 1.040)
    quader(mb, g, (5.43, 6.03), (-1.24, 1.24), (.905, 1.300)); add_lathe(mb, g, [(0.0, -.012), (.150, -.012), (.180, 0.0), (.180, .020)][::-1], 24, mat4(None, (5.73, 0, .905))); [quader(mb, g, (5.73 - .17, 5.73 + .17), (s * .780, s * .920), (.897, .910)) for s in (1, -1)]; hoch(mb, g, box(6.03, -1.24, XK - .01, 1.24), 1.300, 1.312); hoch(mb, g, box(5.18, -1.24, 5.43, 1.24), 1.300, 1.312)
    # Anschriftentafel (Seite +y) mit Haltebügeln
    y = 1.345; quader(mb, M["tafel_grau"], (6.985, 7.700), (y - .010, y), (1.380, 2.480), r=.004); [quader(mb, g, (x - .02, x + .02), (y - .045, y - .010), (1.05, 2.44)) for x in (7.08, 7.60)]; [balken(mb, g, (x, y - .03, 1.90), (x, .98, 1.34), .03, .03, (0, 0, 1)) for x in (7.08, 7.60)]
    for d, z1 in ((.085, 2.470), (.235, 2.240)): rohr(mb, g, [(7.690, y - .030, z1), (7.690 + d + .10, y - .030, z1), (7.690 + d + .10, y - .030, 1.200)], .0145, .08, 8)
    rohr(mb, g, [(XK + .03, -1.300, .92), (XK + .03, -1.300, 1.95), (XK + .03, -1.02, 1.95), (XK + .03, -1.02, 1.32)], .0145, .07, 8); return mb


def wagen(M, tank, g):
    """Ganzer Kesselwagen; tank = Stoff des Kessels, g = Stoff des Untergestells."""
    M["tank"], M["wagen_grau"] = tank, g; mb = MeshBuilder(); _mantel(mb, tank); [_ring(mb, tank, s * x) for x in (.95, 2.95, 4.95) for s in (1, -1)]; K = _ende(M, g); mb.extend(K); mb.extend(K, np.diag([-1.0, -1, 1, 1])); _dom(mb, M, g); _laufsteg(mb, M); _ventile(mb, M, g)
    for s in (1, -1):
        _leiter(mb, g, s * .26 * 0 + .260, s * 1.500, .780, 3.660, s); quader(mb, g, (.05, .47), (s * 1.18, s * 1.50), (3.648, 3.672)); rohr(mb, g, [(.09, s * 1.500, 3.650), (.09, s * 1.42, 3.86), (.09, s * .74, 4.235)], .014, .10, 8); rohr(mb, g, [(.43, s * 1.500, 3.650), (.43, s * 1.42, 3.86), (.43, s * .74, 4.235)], .014, .10, 8); [cylinder(mb, g, (.09, s * a, b), (.43, s * a, b), .011, 6, caps=False) for a, b in ((1.27, 3.944), (1.03, 4.076))]; [quader(mb, g, (x - .012, x + .012), (s * .54, s * 1.50), (1.02, 1.05)) for x in (.09, .43)]
    for x in (-3.4, -1.7, 1.7, 3.4): quader(mb, g, (x - .05, x + .05), (-.42, .42), (.925, 1.180)); quader(mb, g, (x - .10, x + .10), (-.52, .52), (1.18, achse(x) - R + .06))
    EN.luftbehaelter(mb, M, (1.85, .72, .800), (3.05, .72, .800), .190); EN.luftbehaelter(mb, M, (1.85, -.72, .820), (2.75, -.72, .820), .165); EN.steuerventil(mb, M, 1.45, .70, .86); EN.umstellhebel(mb, M, g, 1.42, 1, .83, .86, "gw_rot", 30); EN.umstellhebel(mb, M, g, 1.42, -1, .83, .86, "gw_rot", 30); [balken(mb, g, (1.42, s * .50, .945), (1.42, s * .835, .880), .060, .060) for s in (1, -1)]
    for e in (1, -1): EN.bremszylinder(mb, M, e * 3.62, 0, .76, .150, .30, -e)
    rohr(mb, M["gw_grau"], [(XK - .02, -.300, 1.052), (6.4, -.24, .955), (1.4, -.24, .885), (-6.4, .24, .885), (-XK + .02, .300, 1.052)], .0165, .10, 8); return mb


def stoffe(M): M["tafel_grau"] = lack(M, "tafelgrau", (150, 153, 154), rough=.45, coat=.2); return M


def _text(z, f, ppm=300, h=.105): B = AN.Blatt(1.60, h * 1.35 * len(z) + .02, ppm); [B.text(.004, h * (1.10 + 1.35 * i), t, h, f, AN.DIN) for i, t in enumerate(z)]; return B


def blaetter(T, f=AN.SCHWARZ):
    T.neu("tank_text", _text(("95 000 l", "Mineralöl"), f)); T.neu("tank_code", _text(("LGBF", "GE Bh,s"), f, h=.075)); T.neu("warntafel", AN.warntafel("33", "1202")); T.neu("zettel3", AN.gefahrzettel("3")); T.neu("zettelu", AN.gefahrzettel("u"))


def schilder(T, mb, k, nr, logo, w_logo=1.65):
    """Tafel am Wagenende, Gefahrzettel, Warntafel, Halterzeichen am Kessel."""
    import container as CO
    y = 1.345
    for s in (1, -1):
        S = lambda n, x, z, b=None, h=None: T.seite(mb, n, s, x, z, y, b, h)          # Tafel liegt aus Sicht des Betrachters links
        S(nr, -7.660, 2.180, .56); S(k("eigen"), -7.660, 1.905, .24); S(k("bogen"), -7.390, 1.905, .185); S(k("raster"), -7.660, 1.745, .56); S(k("lueb"), -7.660, 1.595, .30); S(k("dz"), -7.340, 1.592, .30); S(k("rev"), -7.660, 1.475, .37); S(k("bremse"), -7.270, 1.478, .25)
        T.seite(mb, "warntafel", s, -6.900, 1.560, 1.262, .40); _tk(CO, T, mb, "zettel3", s, -6.30, 2.20, .350); _tk(CO, T, mb, "zettelu", s, -5.86, 2.22, .350); _tk(CO, T, mb, logo, s, -1.95, 3.02, w_logo); _tk(CO, T, mb, "tank_text", s, 3.95, 3.02, 1.30); _tk(CO, T, mb, "tank_code", s, 3.95, 2.60, 1.30); _tk(CO, T, mb, "blitz", s, .26, 3.36, .14) if False else T.seite(mb, "blitz", s, -s * .260 - .078, 2.72, 1.527, .155)
        T.seite(mb, k("halter"), s, -6.55, 1.155, 1.252, .62); T.seite(mb, k("rampe"), s, -5.35, 1.150, 1.252, .21)


def _tk(CO, T, mb, n, s, x, z, w): CO._rund(T, mb, n, s, x, z, R + .001, achse(x), w, 6)
