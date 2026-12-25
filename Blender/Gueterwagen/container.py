"""Seecontainer nach ISO 668 (20 Fuß, 40 Fuß High Cube) mit echten Sicken, Türen und Eckbeschlägen, dazu Tankcontainer im 20-Fuß-Rahmen.

Ursprung: Mitte der Grundfläche, Unterkante der Eckbeschläge z = 0. Die Türen liegen bei +x (tuer=1) oder -x (tuer=-1)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, ebene_x, ebene_y, ebene_z, u_profil
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, mat4, rot_y
import anschriften_gw as AN
import firmen as FI

B2 = 1.219          # halbe Breite
MASS = {"20": (6.058, 2.591), "40": (12.192, 2.896), "tank": (6.058, 2.591)}
SICKE = ((0.0, 1.2095), (.072, 1.2095), (.140, 1.1735), (.210, 1.1735))          # Teilung 278 mm, 36 mm tief


def _zug(a, b, stufen, teilung):
    """Streckenzug einer Sickenwand von a bis b, mittig ausgeteilt: Liste (Lage, Tiefe)."""
    n = int((b - a) // teilung); r = (b - a - n * teilung) / 2; P = [(a, stufen[0][1])]
    for i in range(n): P += [(a + r + i * teilung + u, t) for u, t in stufen]
    P += [(a + r + n * teilung, stufen[0][1]), (b, stufen[0][1])]; Q = [P[0]]
    for p in P[1:]:
        if p[0] - Q[-1][0] > 1e-6: Q.append(p)
    return Q


def _wand(mb, mat, P, z0, z1, setze, aussen):
    """Wand aus dem Streckenzug P; setze(lage, tiefe, z) -> Punkt, aussen = Richtung nach außen."""
    for (a, t), (b, u) in zip(P[:-1], P[1:]): mb.add(np.array([setze(a, t, z0), setze(b, u, z0), setze(b, u, z1), setze(a, t, z1)]), [(0, 1, 2, 3)], mat, flip_to=np.tile(aussen, (4, 1)))


def eckbeschlag(mb, mat, M, L, H):
    """Acht Gusskörper 178 x 162 x 118 mm mit Langlöchern oben, seitlich und an der Stirn."""
    lo = lambda w, h: bau.rrect_c(0, 0, w, h, min(w, h) * .49, 4); q = bau.shapely.affinity.translate; d = .012
    for sx in (1, -1):
        for sy in (1, -1):
            for z in (0.0, H - .118):
                x, y = sx * (L / 2 - .089), sy * (B2 - .081); quader(mb, M["gw_schwarz"], (x - sx * .089, x + sx * (.089 - d)), (y - sy * .081, y + sy * (.081 - d)), (z + (0 if z == 0 else 0), z + .118 - (d if z else 0)))
                quer(mb, mat, box(x - .089, z, x + .089, z + .118).difference(q(lo(.079, .062), x + sx * .002, z + .054)), sy * (B2 - d), sy * B2); laengs(mb, mat, box(min(y - sy * .081, y + sy * (.081 - d)), z, max(y - sy * .081, y + sy * (.081 - d)), z + .118).difference(q(lo(.052, .066), y - sy * .002, z + .054)), sx * (L / 2 - d), sx * L / 2)
                if z: hoch(mb, mat, box(x - .089, y - .081, x + .089, y + .081).difference(q(lo(.124, .063), x, y)), H - d, H)


def rahmen(mb, mat, M, L, H, oben=True):
    """Eckpfosten und Längsholme; der untere Holm der 20-Fuß-Container hat Staplertaschen."""
    x1 = L / 2 - .178
    for s in (1, -1):
        w = box(-x1, .0125, x1, .170); T = [box(c - .180, .030, c + .180, .145) for c in (1.025, -1.025)] if L < 7 else []
        for t in T: w = w.difference(t)
        quer(mb, mat, w, s * 1.207, s * 1.215); quader(mb, mat, (-x1, x1), (s * 1.160, s * 1.215), (.165, .170)); quader(mb, mat, (-x1, x1), (s * 1.160, s * 1.215), (.0125, .017))
        for e in (1, -1): quader(mb, mat, (e * L / 2, e * (L / 2 - .150)), (s * (B2 - .110), s * B2), (.118, H - .118)); quader(mb, mat, (e * (L / 2 - .008), e * (L / 2 - .060)), (s * (B2 - .150), s * (B2 - .100)), (.118, H - .118))
        if oben: quader(mb, mat, (-x1, x1), (s * (B2 - .064), s * (B2 - .004)), (H - .070, H - .010))
    for c in ((1.025, -1.025) if L < 7 else ()): r = box(c - .180, .030, c + .180, .145); quer(mb, M["gw_schwarz"], r.buffer(.004, join_style=2).difference(r), -1.206, 1.206)
    for e in (1, -1): quader(mb, mat, (e * (L / 2 - .004), e * (L / 2 - .060)), (-1.06, 1.06), (.0125, .150)); quader(mb, mat, (e * (L / 2 - .004), e * (L / 2 - .064)), (-1.06, 1.06), (H - .100, H - .010))


def boden(mb, M, L):
    ebene_z(mb, M["gw_schwarz"], box(-L / 2 + .1, -1.165, L / 2 - .1, 1.165), .150, -1); n = int((L - .6) / .60); [quader(mb, M["gw_schwarz"], (x - .022, x + .022), (-1.160, 1.160), (.028, .150)) for x in np.linspace(-L / 2 + .35, L / 2 - .35, n + 1) if L > 7 or abs(abs(x) - 1.025) > .21]


def tueren(mb, mat, M, L, H, e):
    """Zwei Türflügel mit waagerechten Sicken, vier Verschlussstangen, Scharnieren, Griffen und Dichtung am Ende e."""
    x = lambda t: e * (L / 2 - t); z0, z1 = .160, H - .108; z = M["gw_zink"]; ebene_x(mb, M["gw_gummi"], box(-1.065, z0 - .010, 1.065, z1 + .010), x(.058), e)
    for s in (1, -1):
        a, b = .008, 1.056; g = box(min(s * a, s * b), z0, max(s * a, s * b), z1); laengs(mb, mat, g.difference(g.buffer(-.075, join_style=2)), x(.056), x(.014)); y0, y1 = sorted((s * (a + .075), s * (b - .075))); u0, u1 = z0 + .075, z1 - .075; k = max(3, int((u1 - u0 - .62) / .30)); P = [(u0, .022)]
        for i in range(k): c = u0 + .060 + i * .30; P += [(c, .022), (c + .040, .046), (c + .150, .046), (c + .190, .022)]
        P += [(u1, .022)]; [mb.add(np.array([(x(t), y0, p), (x(t), y1, p), (x(q), y1, r), (x(q), y0, r)]), [(0, 1, 2, 3)], mat, flip_to=np.tile((e, 0, 0), (4, 1))) for (p, t), (r, q) in zip(P[:-1], P[1:])]
        for y in (.250, .800):
            y *= s; cylinder(mb, z, (x(-.010), y, z0 - .075), (x(-.010), y, z1 + .060), .0165, 8)
            for h in (z0 - .060, z1 + .045): quader(mb, z, (x(.004), x(-.022)), (y - .030, y + .030), (h - .020, h + .020))
            for h in (z0 + .30, z0 + 1.10, z1 - .30): quader(mb, z, (x(.016), x(-.030)), (y - .040, y + .040), (h - .028, h + .028))
            quader(mb, z, (x(.000), x(-.030)), (y, y + s * .30 * (1 if abs(y) < .5 else -1)), (z0 + .880, z0 + .908)); quader(mb, z, (x(.016), x(-.034)), (y + s * .22 * (1 if abs(y) < .5 else -1) - .024, y + s * .22 * (1 if abs(y) < .5 else -1) + .024), (z0 + .850, z0 + .940))
        for h in (z0 + .16, z0 + .80, z1 - .80, z1 - .16): quader(mb, mat, (x(.014), x(-.004)), (s * 1.010, s * 1.150), (h - .050, h + .050)); cylinder(mb, z, (x(-.003), s * 1.082, h - .060), (x(-.003), s * 1.082, h + .060), .012, 6)
    ebene_x(mb, M["gw_gummi"], box(-.009, z0, .009, z1), x(.013), e)


def container(mb, M, mat, art="20", tuer=1):
    """Trockenfrachtcontainer. Rückgabe: Sickenzug einer Längswand für die Beschriftung."""
    L, H = MASS[art]; eckbeschlag(mb, mat, M, L, H); rahmen(mb, mat, M, L, H); boden(mb, M, L); P = _zug(-L / 2 + .148, L / 2 - .148, SICKE, .278)
    for s in (1, -1): _wand(mb, mat, P, .168, H - .068, lambda a, t, z: (a, s * t, z), np.array([0, s, 0.0]))
    e = -tuer; Q = _zug(-1.112, 1.112, ((0.0, .012), (.110, .012), (.128, .057), (.232, .057)), .250); _wand(mb, mat, Q, .148, H - .098, lambda a, t, z: (e * (L / 2 - t), a, z), np.array([e, 0, 0.0])); tueren(mb, mat, M, L, H, tuer)
    a, b = -L / 2 + .180, L / 2 - .180; R = _zug(a + (.62 if tuer < 0 else .30), b - (.62 if tuer > 0 else .30), ((0.0, H - .008), (.069, H - .008), (.086, H - .028), (.192, H - .028)), .209); R = [(a, H - .008)] + R + [(b, H - .008)]
    for (p, t), (q, u) in zip(R[:-1], R[1:]):
        if q - p > 1e-6: mb.add(np.array([(p, -1.156, t), (q, -1.156, u), (q, 1.156, u), (p, 1.156, t)]), [(0, 1, 2, 3)], mat, flip_to=np.tile((0, 0, 1), (4, 1)))
    for s in (1, -1): ebene_y(mb, mat, box(a, H - .032, b, H - .008), s * 1.1555, -s)
    for e in (1, -1): hoch(mb, mat, box(min(e * (L / 2 - .004), e * (L / 2 - .182)), -1.06, max(e * (L / 2 - .004), e * (L / 2 - .182)), 1.06), H - .012, H - .008)
    return P


# ======================================================================= Beschriftung
KURZ = {"maersk": ("MSKU", .60, 3.60), "hapag": ("HLXU", .60, 3.30), "msc": ("MSCU", 1.35, None), "evergreen": ("EGHU", .56, 4.20), "cmacgm": ("CMAU", .85, None), "one": ("ONEU", 1.25, None), "cosco": ("CSNU", .60, 4.40), "hamburgsued": ("SUDU", .50, 4.40), "triton": ("TCNU", .42, None), "hoyer": ("HOYU", .52, None), "bertschi": ("BRTU", .34, 2.30), "stolt": ("SNTU", .50, None)}
FARBE = {"maersk": (196, 199, 199), "hapag": (232, 98, 10), "msc": (206, 158, 58), "evergreen": (0, 96, 56), "cmacgm": (14, 34, 88), "one": (222, 0, 122), "cosco": (0, 78, 146), "hamburgsued": (164, 20, 30), "triton": (112, 56, 42), "hoyer": (232, 234, 234), "bertschi": (232, 234, 234), "stolt": (232, 234, 234)}
DUNKEL = ("maersk", "hapag", "msc", "hoyer", "bertschi", "stolt")          # Firmen mit dunkler Schrift


def blaetter(T, firma, nr, art):
    """Firmenzeichen, Behälternummer (Seite, Tür, Dach) und Gewichtstafel in die Tafel legen."""
    f = AN.SCHWARZ if firma in DUNKEL else AN.WEISS; code = {"20": "22G1", "40": "45G1", "tank": "22T6"}[art]; n = AN.behaelternummer(KURZ[firma][0], nr); T.neu("logo_" + firma, getattr(FI, firma)()); T.neu("nr_" + nr, _nummer(n, code, f)); T.neu("zahl_" + art + ("d" if f == AN.SCHWARZ else "h"), _gewichte(art, f)); T.neu("csc", _csc()); return nr


def _nummer(n, code, f, ppm=330):
    a, z, p = n.split(); B = AN.Blatt(1.16, .270, ppm); w = B.text(.004, .110, f"{a} {z}", .096, f, AN.GROT); B.text(.004 + w + .046, .110, p, .096, f, AN.GROT); q = w + .030; B.rechteck(q, .002, q + .108, .122, None, rand=f, b=.007); B.text(.004, .250, code, .096, f, AN.GROT); return B


def _gewichte(art, f, ppm=300):
    Z = {"20": (("MAX. GROSS", "30.480 KGS", "67.200 LBS"), ("TARE", "2.200 KGS", "4.850 LBS"), ("NET", "28.280 KGS", "62.350 LBS"), ("CU. CAP.", "33,2 CU.M.", "1.172 CU.FT.")), "40": (("MAX. GROSS", "32.500 KGS", "71.650 LBS"), ("TARE", "3.820 KGS", "8.420 LBS"), ("NET", "28.680 KGS", "63.230 LBS"), ("CU. CAP.", "76,4 CU.M.", "2.700 CU.FT.")), "tank": (("MAX. GROSS", "36.000 KGS", "79.366 LBS"), ("TARE", "3.650 KGS", "8.047 LBS"), ("CAPACITY", "25.000 LTR", "6.604 US GAL"))}[art]
    B = AN.Blatt(.62, .124 * len(Z), ppm); [(B.text(.004, .046 + .124 * i, a, .032, f, AN.GROT), B.text(.616, .046 + .124 * i, b, .038, f, AN.GROT, anker="r"), B.text(.616, .098 + .124 * i, c, .038, f, AN.GROT, anker="r")) for i, (a, b, c) in enumerate(Z)]; return B


def _csc(ppm=420):
    B = AN.Blatt(.200, .260, ppm, (186, 188, 188)); g = (52, 54, 56); B.rechteck(.002, .002, .198, .258, None, rand=(120, 122, 124), b=.003); B.text(.100, .026, "CSC SAFETY APPROVAL", .0095, g, AN.GROT, anker="m", breite=.170); [B.linie([(.014, .044 + i * .0135), (.186 - (i % 3) * .030, .044 + i * .0135)], g, .0024) for i in range(15)]; return B


def beschrifte(T, mb, firma, nr, art, P, tuer=1):
    """Schilder auf beide Längswände, Tür und Dach."""
    L, H = MASS[art]; h, w = KURZ[firma][1:]; W, Q = T.M["logo_" + firma]; w = w or W * h / Q
    if art == "20": w = min(w, 4.4)
    f = "d" if firma in DUNKEL else "h"
    for s in (1, -1): Q = P if s < 0 else [(-a, d) for a, d in P[::-1]]; T.welle(mb, "logo_" + firma, Q, s, 0.0 if firma != "msc" else -L / 2 + 1.05, H * .56 if firma != "msc" else H * .60, w); T.welle(mb, "nr_" + nr, Q, s, L / 2 - .92, H - .34, .98)          # Sickenzug aus Sicht des Betrachters
    n = np.array([tuer, 0, 0.0]); u = np.array([0, tuer, 0.0]); x = lambda t: tuer * (L / 2 - t); o = lambda a, z, t=.0215: np.array([x(t), 0, z]) + u * a; T.flach(mb, "nr_" + nr, o(.532, H - .345), u, (0, 0, 1), n, .74); T.flach(mb, "zahl_" + art + f, o(.532, H - .72), u, (0, 0, 1), n, .46); T.flach(mb, "csc", o(-.532, .275), u, (0, 0, 1), n, .115)
    if w < 3.0: T.flach(mb, "logo_" + firma, o(-.532, H - .40), u, (0, 0, 1), n, min(.62, .40 * w / h))
    else: T.flach(mb, "logo_" + firma, o(-.532, H - .36), u, (0, 0, 1), n, .74)
    T.flach(mb, "nr_" + nr, (tuer * (L / 2 - .52), 0, H - .008), (0, tuer * 1.0, 0), (-tuer * 1.0, 0, 0), (0, 0, 1), 1.40)


# ======================================================================= Tankcontainer
def tankcontainer(mb, M, mat, T=None, firma=None, nr=None):
    """Isolierter Tank im 20-Fuß-Rahmen mit Laufsteg, Domdeckel, Leiter und Auslauf."""
    L, H = MASS["tank"]; r, zc = 1.150, 1.345; eckbeschlag(mb, mat, M, L, H); x1 = L / 2 - .178
    for s in (1, -1):
        for e in (1, -1): quader(mb, mat, (e * L / 2, e * (L / 2 - .150)), (s * (B2 - .100), s * B2), (.118, H - .118)); balken(mb, mat, (e * (L / 2 - .075), s * 1.10, .30), (e * (L / 2 - .075), s * .30, H - .16), .090, .090, (0, 1, 0)); balken(mb, mat, (e * (L / 2 - .10), s * 1.165, .14), (e * (L / 2 - 1.05), s * 1.04, .74), .080, .070)
        quader(mb, mat, (-x1, x1), (s * (B2 - .080), s * (B2 - .004)), (.020, .140)); quader(mb, mat, (-x1, x1), (s * (B2 - .064), s * (B2 - .004)), (H - .080, H - .010))
    for e in (1, -1): [quader(mb, mat, (e * (L / 2 - .012), e * (L / 2 - .110)), (-1.06, 1.06), z) for z in ((.020, .140), (H - .110, H - .010))]
    x2, R = L / 2 - .42, mat4(rot_y(math.pi / 2), (0, 0, zc)); add_lathe(mb, M["tank_mantel"], [(0.0, x2 + .285), (.40, x2 + .262), (.80, x2 + .180), (1.02, x2 + .080), (r, x2 - .040), (r, -x2 + .040), (1.02, -x2 - .080), (.80, -x2 - .180), (.40, -x2 - .262), (0.0, -x2 - .285)], 48, R, smooth=True)
    for x in (-x2 + .06, -1.30, 0.0, 1.30, x2 - .06): add_lathe(mb, M["gw_zink"], [(r + .004, x + .022), (r + .004, x - .022)], 48, R)
    for s in (1, -1): quader(mb, M["gw_zink"], (-L / 2 + .20, L / 2 - .20), (s * .30, s * .62) if False else ((.20, .62) if s > 0 else (-.62, -.20)), (H - .040, H - .014)); [ebene_z(mb, M["gw_schwarz"], box(x, min(s * .22, s * .60), x + .012, max(s * .22, s * .60)), H - .0132, 1) for x in np.arange(-L / 2 + .24, L / 2 - .22, .060)]
    add_lathe(mb, M["gw_zink"], [(0.0, .060), (.20, .055), (.235, .030), (.235, -.10)], 24, mat4(None, (0, 0, H - .090))); [cylinder(mb, M["gw_zink"], (.255 * math.cos(a), .255 * math.sin(a), H - .15), (.255 * math.cos(a), .255 * math.sin(a), H - .055), .014, 6) for a in np.linspace(0, 2 * math.pi, 7)[:-1]]; quader(mb, M["gw_zink"], (1.05, 1.45), (-.16, .16), (H - .14, H - .040), r=.01)
    x = L / 2 - .020; [quader(mb, M["gw_zink"], (x - .030, x), (y - .012, y + .012), (.14, H - .02)) for y in (.640, .960)]; [quader(mb, M["gw_zink"], (x - .030, x), (.640, .960), (z - .012, z + .012)) for z in np.arange(.38, H - .1, .30)]
    add_lathe(mb, M["gw_zink"], [(0.0, .10), (.085, .10), (.085, .07), (.052, .07), (.052, -.24)], 16, mat4(rot_y(math.pi / 2), (L / 2 - .17, 0, .300))); quader(mb, M["gw_zink"], (L / 2 - .40, L / 2 - .14), (-.20, .20), (.170, .185)); quader(mb, M["gw_zink"], (L / 2 - .150, L / 2 - .135), (-.090, .090), (.36, .52))
    if T is None: return
    h = KURZ[firma][1]; W, Q = T.M["logo_" + firma]; w = min(2.30, W * h / Q)
    for s in (1, -1): _rund(T, mb, "logo_" + firma, s, 0.0 if False else -.02, zc + .05, r + .001, zc, w); T.flach(mb, "nr_" + nr, (-s * (L / 2 - 1.10), s * (B2 - .004), H - .045), (-s * 1.0, 0, 0), (0, 0, 1), (0, s, 0), .22) if False else _rund(T, mb, "nr_" + nr, s, 1.72, zc + .62, r + .001, zc, .74); _rund(T, mb, "gz", s, -1.72, zc + .10, r + .001, zc, .354)
    T.flach(mb, "zahl_tankd", (L / 2 - .010 + .02, -.62, 1.62), (0, 1, 0), (0, 0, 1), (1, 0, 0), .50) if False else None


def _rund(T, mb, name, side, xv, z, r, zc, w, n=8):
    """Schild auf den liegenden Zylinder (Halbmesser r, Achse bei z = zc)."""
    W, H = T.M[name]; h = H * w / W; f = T.F[name]; a0 = math.asin((z - zc) / r); A = a0 + np.linspace(-h / 2, h / 2, n + 1) / r; ro = r + AN.OFF
    for i in range(n):
        q = [(xx, side * ro * math.cos(a), zc + ro * math.sin(a)) for xx, a in ((-side * (xv - w / 2), A[i]), (-side * (xv + w / 2), A[i]), (-side * (xv + w / 2), A[i + 1]), (-side * (xv - w / 2), A[i + 1]))]; N = np.array([(0, side * math.cos(a), math.sin(a)) for a in (A[i], A[i], A[i + 1], A[i + 1])]); v = [f[1] + (f[3] - f[1]) * k / n for k in (i, i + 1)]; mb.add(np.array(q), [(0, 1, 2, 3)], T.mat, normals=N, uvs=np.array([[f[0], v[0]], [f[2], v[0]], [f[2], v[1]], [f[0], v[1]]]), flip_to=N)
