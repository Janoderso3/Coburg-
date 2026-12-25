"""Drehgestelle der Güterwagen: Y25 (Achsstand 1,80 m, Räder 920 mm) mit Schraubenfedern und die ältere DB-Bauart 665 mit
Blattfedern unter dem Rungenwagen. Umriss des Y25 aus den DB-Zeichnungen (Kesselwagen, Habbiins), Einzelheiten nach dem Werkfoto des
Sgns 696. Ursprung Drehzapfen auf Schienenoberkante."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, doppelt, rohr, feder, balken, quader
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, mat4, rot_x, tube

RAD, ACHSSTAND, YL = .460, 1.800, 1.000          # Laufkreisradius, Achsstand, Mitte der Achslager quer
SPUR_I = .680
OBEN = [(0.0, .895), (.250, .895), (.520, .878), (.900, .856), (1.200, .826), (1.470, .790)]
UNTEN = [(1.470, .685), (.690, .685), (.560, .640), (.260, .512), (.120, .490), (0.0, .487)]
FENSTER = [(.470, .762), (.420, .690), (.230, .578), (0.0, .560)]


# ======================================================================= Radsatz
def radsatz(M, klotz=True):
    """Radsatz um die Achsmitte: Vollräder nach EN 13979 (Laufkreis 920 mm), Welle, Wellenschenkel."""
    mb = MeshBuilder(); r, l = M["gw_rad"], M["lauf"]
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SPUR_I, 0)); add_lathe(mb, r, [(.092, -.020), (.122, -.020), (.132, .004), (.165, .020), (.335, .040), (.390, .018), (.405, 0.0)], 36, T, frei=True); add_lathe(mb, l, [(.405, 0.0), (.470, 0.0), (.4855, .008), (.488, .016), (.485, .024), (.471, .031), (.4635, .040), (.461, .065), (.4595, .095), (.456, .128), (.451, .135), (.417, .135)][::-1], 36, T); add_lathe(mb, r, [(.417, .135), (.411, .130), (.390, .108), (.335, .086), (.170, .086), (.132, .118), (.114, .148), (.092, .148)], 36, T, frei=True)
        cylinder(mb, M["gw_achse"], (0, s * (SPUR_I + .140), 0), (0, s * .930, 0), .075, 16)
    cylinder(mb, M["gw_achse"], (0, -.68, 0), (0, .68, 0), .080, 20, caps=False); return mb


# ======================================================================= Y25
def _y25_seite(mb, M, s):
    """Rahmenwange: Steg mit umlaufendem Flansch und Durchbruch in der Mitte."""
    m = M["gw_dg"]; y = s * YL; G = Polygon(doppelt(OBEN) + doppelt(UNTEN[::-1])[::-1]).buffer(0); G = G.buffer(-.030, quad_segs=2).buffer(.030, quad_segs=2); W = Polygon(doppelt([(0.0, .762)] + FENSTER[:1]) + doppelt(FENSTER[::-1])[::-1]).buffer(0).buffer(-.030, quad_segs=2).buffer(.030, quad_segs=2)
    quer(mb, m, G.difference(W), y - .011, y + .011); quer(mb, m, G.difference(G.buffer(-.021, join_style=2)), y - .078, y + .078); quer(mb, m, W.buffer(.017, quad_segs=2).difference(W), y - .045, y + .045)
    for x in (-.60, .60, -1.22, 1.22): a, b = (.665, .855) if abs(x) < 1 else (.700, .808); quader(mb, m, (x - .008, x + .008), (y - .070, y + .070), (a, b))


def _y25_lager(mb, M, x, s):
    """Radsatzlager mit Federtragarmen, zwei Federn, Lenoir-Dämpfer und Deckel mit den weißen Prüfstrichen."""
    m = M["gw_dg"]; y = s * YL; g = Polygon(doppelt([(0.0, .625), (.080, .625), (.125, .560), (.150, .420), (.175, .372), (.360, .362), (.372, .345), (.366, .318), (.180, .300), (.110, .285), (0.0, .285)])).buffer(0); g = bau.shapely.affinity.translate(g, x, 0); quer(mb, m, g, y - .085, y + .085)
    T = mat4(rot_x(-s * math.pi / 2), (x, y + s * .085, RAD)); add_lathe(mb, m, [(0.0, .088), (.070, .088), (.100, .078), (.112, .060), (.118, 0.0)], 24, T)
    for k in range(3): a = math.pi / 6 + k * 2 * math.pi / 3; add_lathe(mb, M["schraube_dunkel"], [(0.0, .100), (.011, .100), (.014, .094), (.014, .070)], 6, mat4(rot_x(-s * math.pi / 2), (x + .076 * math.cos(a), y + s * .085, RAD + .076 * math.sin(a))), smooth=False)
    for dz in (-.046, .046): quader(mb, M["gw_weiss"], (x - .0075, x + .0075), (y + s * .172, y + s * .1745), (RAD + dz - .024, RAD + dz + .024))
    for e in (-1, 1):
        xf = x + e * .262; feder(mb, M["gw_feder"], xf, y, .352, .655, .082, .0165, 4.6); add_lathe(mb, m, [(0.0, 0.0), (.104, 0.0), (.104, .020), (.080, .032)], 16, mat4(None, (xf, y, .652))); quader(mb, m, (xf - .050, xf + .050), (y - .055, y + .055), (.668, .705))
    e = -1 if x > 0 else 1; quader(mb, m, (x + e * .128, x + e * .176), (y - .075, y + .075), (.500, .640), r=.010); quader(mb, m, (x + e * .176, x + e * .200), (y - .050, y + .050), (.560, .690), r=.008)


def _y25_kopftraeger(mb, M, e):
    """Kopfträger, zur Mitte durchgebogen, damit die Schraubenkupplung Platz hat."""
    m = M["gw_dg"]; g = Polygon(doppelt([(0.0, .632), (.300, .660), (.600, .772), (1.075, .790)]) + doppelt([(1.075, .668), (.640, .660), (.330, .548), (0.0, .512)][::-1])[::-1]).buffer(0); laengs(mb, m, g.difference(g.buffer(-.014, join_style=2)), e * 1.470, e * 1.572); laengs(mb, m, g, e * 1.500, e * 1.512)
    for s in (1, -1): quader(mb, m, (e * 1.440, e * 1.572), (s * .922, s * 1.078), (.668, .790)); quader(mb, m, (e * 1.572, e * 1.600), (s * .950, s * 1.050), (.520, .780), r=.010)


def _y25_mitte(mb, M):
    """Hauptquerträger mit Drehpfanne und gefederten Gleitstücken."""
    m = M["gw_dg"]; quader(mb, m, (-.175, .175), (-.975, .975), (.545, .775)); quader(mb, m, (-.215, .215), (-.985, .985), (.775, .793)); quader(mb, m, (-.215, .215), (-.985, .985), (.530, .546)); add_lathe(mb, m, [(0.0, .830), (.155, .830), (.160, .905), (.195, .905), (.205, .860), (.205, .790)][::-1], 28, None)
    for s in (1, -1): quader(mb, m, (-.230, .230), (s * .790, s * .910), (.792, .850), r=.008); quader(mb, M["gw_feder"], (-.150, .150), (s * .800, s * .900), (.850, .905), r=.012)


def _y25_bremse(mb, M, e):
    """Klotzbremse, innen angeordnet: Sohlenpaare, Bremsdreieck, Hängeeisen und Zugstange."""
    m, k = M["gw_dg"], M["gw_klotz"]; x = e * .900
    for s in (1, -1):
        y = s * .755; t = np.radians(np.linspace(-23, 23, 7)); a, b = np.stack([-e * .464 * np.cos(t), .464 * np.sin(t)], 1), np.stack([-e * .512 * np.cos(t), .512 * np.sin(t)], 1); g = Polygon(np.vstack([a, b[::-1]])).buffer(0); quer(mb, k, bau.shapely.affinity.translate(g, x, RAD - .025), y - .040, y + .040); c, d = np.stack([-e * .512 * np.cos(t), .512 * np.sin(t)], 1), np.stack([-e * .548 * np.cos(t * .7), .548 * np.sin(t * .7)], 1); quer(mb, m, bau.shapely.affinity.translate(Polygon(np.vstack([c, d[::-1]])).buffer(0), x, RAD - .025), y - .022, y + .022); balken(mb, m, (x - e * .555, y - s * .045, .430), (x - e * .500, y - s * .045, .760), .016, .045, (1, 0, 0))
    cylinder(mb, m, (x - e * .565, -.800, .425), (x - e * .565, .800, .425), .024, 10); [balken(mb, m, (x - e * .565, s * .700, .425), (x - e * .690, 0, .425), .050, .014) for s in (1, -1)]
    balken(mb, m, (x - e * .690, 0, .425), (-e * .060, .030, .455), .046, .016)


def y25(M):
    """Rahmen mit allem Festen; die Radsätze werden getrennt eingehängt."""
    mb = MeshBuilder(); _y25_mitte(mb, M)
    for s in (1, -1): _y25_seite(mb, M, s); [_y25_lager(mb, M, x, s) for x in (-.9, .9)]
    for e in (1, -1): _y25_kopftraeger(mb, M, e); _y25_bremse(mb, M, e)
    return mb


# ======================================================================= DB-Bauart 665
def _blattfeder(mb, M, x, y, zo=.882, halb=.560, n=6):
    """Blattfeder über dem Radsatzlager: leicht nach oben gewölbt, kürzere Lagen unten, Federbund in der Mitte."""
    for i in range(n):
        l = halb * (1 - .125 * max(0, i - 1)); X = np.linspace(-l, l, 9); Z = zo - i * .0215 - .052 * (X / halb) ** 2; g = Polygon(np.vstack([np.stack([X, Z], 1), np.stack([X, Z - .0165], 1)[::-1]])); quer(mb, M["gw_feder"], bau.shapely.affinity.translate(g, x, 0), y - .060, y + .060)
    quader(mb, M["gw_feder"], (x - .046, x + .046), (y - .074, y + .074), (zo - n * .0215 - .030, zo + .022))


def _doppelschake(mb, M, x, y, e):
    """Zweigliedriges Gehänge am Federende: schräge Laschenpaare mit Bolzen, oben am Federbock."""
    m = M["gw_dg"]; a, b = np.array([x, y, .842]), np.array([x + e * .062, y, .640])
    for s in (1, -1): balken(mb, m, a + [-e * .012, s * .078, .030], b + [e * .010, s * .078, -.035], .072, .016, (1, 0, 0))
    for p in (a, (a + b) / 2, b): cylinder(mb, M["schraube_dunkel"], p + [0, -.096, 0], p + [0, .096, 0], .0165, 8)
    quader(mb, m, (b[0] - .045, b[0] + .045), (y - .062, y + .062), (.585, .690), r=.008)


def ba665(M):
    """Drehgestell DB 665 (Minden-Siegen): Pressblechwangen mit Achshaltern, Blattfedern über den Lagern, Achshaltersteg."""
    mb = MeshBuilder(); m = M["gw_dg"]; _y25_mitte(mb, M); ya = .930
    G = Polygon(doppelt([(0.0, .800), (.250, .800), (.420, .865), (1.360, .865), (1.480, .800), (1.500, .560), (1.470, .370), (1.330, .300)]) + doppelt([(1.330, .300), (.560, .300), (.420, .335), (0.0, .335)][::-1])[::-1]).buffer(0); F = [bau.shapely.affinity.translate(Polygon([(-.215, .372), (.215, .372), (.250, .500), (.235, .700), (.165, .775), (-.165, .775), (-.235, .700), (-.250, .500)]).buffer(-.025, quad_segs=2).buffer(.025, quad_segs=2), x, 0) for x in (-.9, .9)]; W = G.difference(unary_union(F)); u = np.array([(-1.495, .560), (-1.470, .370), (-1.330, .300), (-.560, .300), (-.420, .335), (.420, .335), (.560, .300), (1.330, .300), (1.470, .370), (1.495, .560)])
    for s in (1, -1):
        quer(mb, m, W, s * ya, s * (ya - .012)); quer(mb, m, Polygon(np.vstack([u, (u + [0, .014])[::-1]])).buffer(0), s * (ya - .012), s * (ya + .105)); quer(mb, m, unary_union([f.buffer(.014).difference(f) for f in F]), s * (ya - .012), s * (ya + .040)); quader(mb, m, (-1.360, 1.360), (s * (ya - .10), s * (ya + .020)), (.857, .871))
        for x in (-.9, .9):
            y = s * YL; g = bau.shapely.affinity.translate(Polygon([(-.185, .400), (.185, .400), (.185, .560), (.120, .640), (.060, .735), (-.060, .735), (-.120, .640), (-.185, .560)]).buffer(-.02).buffer(.02, quad_segs=2), x, 0); quer(mb, m, g, y - .090, y + .090); T = mat4(rot_x(-s * math.pi / 2), (x, y + s * .090, RAD)); add_lathe(mb, m, [(0.0, .078), (.085, .076), (.112, .058), (.120, .030), (.120, 0.0)], 26, T); [quader(mb, M["gw_weiss"], (x - .0075, x + .0075), (y + s * .1672, y + s * .1690), (RAD + d - .024, RAD + d + .024)) for d in (-.046, .046)]
            for k in range(4): a = math.pi / 4 + k * math.pi / 2; add_lathe(mb, M["schraube_dunkel"], [(0.0, .042), (.013, .042), (.016, .034), (.016, 0.0)], 6, mat4(rot_x(-s * math.pi / 2), (x + .142 * math.cos(a), y + s * .088, RAD + .142 * math.sin(a))), smooth=False)
            _blattfeder(mb, M, x, y); [_doppelschake(mb, M, x + e * .575, y, e) for e in (1, -1)]
        for x in (-.34, .34): quader(mb, m, (x - .007, x + .007), (s * ya, s * (ya + .095)), (.345, .800))
    for e in (1, -1): _y25_bremse(mb, M, e); quader(mb, m, (e * 1.440, e * 1.500), (-ya, ya), (.600, .690)); [balken(mb, m, (e * .180, s * .62, .66), (e * 1.44, s * .90, .66), .11, .012) for s in (1, -1)]
    return mb


# ======================================================================= Einbau
class Drehgestelle:
    """Baut jede Bauart nur einmal; alle Wagen teilen sich die Netze."""

    def __init__(self, M, sch=None): self.M, self.sch, self.netz = M, sch, {}

    def _netze(self, art):
        if art not in self.netz:
            mb = y25(self.M) if art == "Y25" else ba665(self.M)
            if self.sch: self.sch.drehgestell(mb, art)
            self.netz[art] = mb.mesh("Drehgestell_" + art), (self.netz.get("rad") or radsatz(self.M).mesh("Radsatz_920")); self.netz["rad"] = self.netz[art][1]
        return self.netz[art]

    def setze(self, name, parent, x, art="Y25"):
        """Drehgestell mit zwei Radsätzen bei x; Rückgabe (Rahmen, [Radsätze])."""
        ra, rs = self._netze(art); f = bau.new_object(name, ra, None, parent); f.location = (x, 0, 0); f["achsstand"] = ACHSSTAND; f["radius"] = RAD; w = []
        for i, e in enumerate((1, -1)): o = bau.new_object(f"{name}_Radsatz{i + 1}", rs, None, f); o.location = (e * ACHSSTAND / 2, 0, RAD); o["radius"] = RAD; w.append(o)
        return f, w
