"""Lenkrad des Citaro C2: dicker Kranz, vier Speichen, großer Prallkörper mit Stern, zwei Tastfelder; dazu Lenksäule und Hebel.

Ebene des Lenkrads: x nach rechts, y die Ebene hinauf nach vorn, z zum Fahrer. Umrisse in Zentimetern in dieser Ebene gemessen."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point
import haut
from haut import A
from netz import Netz, rund, rundeck, rahmen, verschiebe, drehe, einheit, kissen, kurve, polys
import weich as W
import zeichen as Z
from merk import gemerkt

LR, NL = (-.750, 5.362, 1.403), 28.                         # Mitte und Neigung gegen die Waagerechte
R, RA = .2095, .0155                                        # Kranzmitte, halbe Dicke
def lm(z=0.): c, s = math.cos(math.radians(NL)), math.sin(math.radians(NL)); return rahmen(LR, (1, 0, 0), (0, c, s)) @ verschiebe(0, 0, z)
cm = lambda p: A(p, float) / 100
def um(pts, r, n=5): return A(rundeck([tuple(q) for q in cm(pts)], [v / 100 for v in (r if np.ndim(r) else [r] * len(pts))], n).exterior.coords)[:-1]

# Umrisse: Körper mit Speichen, die drei Öffnungen, Prallkissen, Tastfelder
KOERPER = [(-20.5, 5.6), (-16.6, 5.4), (-14.9, 3.3), (-11.5, 2.45), (-4, 3.55), (3, 3.95), (9, 3.6), (14, 2.95), (16.2, 3.6), (17.6, 5.6), (20.5, 5.6), (20.5, -4), (15.5, -14.5), (10, -19), (0, -21), (-10, -19), (-15.5, -14.5), (-20.5, -4)]
LOCH_L = [(-18.75, -4.6), (-17.9, -2.9), (-16.4, -2.75), (-14.6, -3.3), (-13.2, -6.0), (-12.5, -9.6), (-12.3, -11.8), (-13.1, -13.2), (-14.7, -12.9), (-16.9, -9.6), (-18.3, -6.6)]
LOCH_U = [(-9.4, -11.6), (-10.2, -14.6), (-9.3, -17.3), (-6.0, -19.3), (0, -19.95), (6.0, -19.3), (8.3, -17.3), (8.6, -14.6), (8.1, -11.6)]
KISSEN = [(-9.5, -11.2), (-8.6, -6.6), (-6.7, -2.7), (-4.0, .25), (-1.2, 1.35), (1.4, 1.35), (3.9, .25), (5.6, -2.8), (6.9, -6.8), (7.8, -11.0), (7.2, -12.9), (4.6, -14.1), (0, -14.55), (-4.6, -14.1), (-8.3, -12.9)]
FELD_L = [(-14.6, 1.0), (-12.7, -.35), (-11.35, -1.9), (-11.15, -3.4), (-11.8, -5.0), (-12.9, -6.2), (-13.9, -4.4), (-15.1, -2.4), (-15.0, -.4)]
FELD_R = [(15.5, 1.25), (13.0, .35), (11.3, -1.35), (10.95, -2.9), (11.7, -4.5), (13.7, -6.1), (15.1, -4.2), (16.6, -2.0), (16.3, -.2)]
TASTEN_L = [(-13.55, -.35, 'haus'), (-14.15, -2.25, 'blatt'), (-12.15, -2.35, 'haus'), (-13.05, -4.2, 'blatt2')]; TASTEN_R = [(14.2, -.1, 'plus'), (12.0, -2.25, 'minus'), (15.05, -1.95, 'hoerer'), (13.5, -4.05, 'auflegen')]
STERN = (-.0015, -.0225, .0245)


def feld():
    """Kranz, Speichen und Körper als eine weiche Form."""
    k = W.vieleck(um(KOERPER, 2.2)); l = W.vieleck(um(LOCH_L, 1.1)); u = W.vieleck(um(LOCH_U, [.6, 2, 2, 2, 4, 2, 2, 2, .6])); r_ = W.vieleck(um([(-x - .15, y) for x, y in LOCH_L][::-1], 1.1))
    def kranz(x, y, z):
        q = np.hypot(x, y) - R; w = np.degrees(np.arctan2(y, np.abs(x))); g = 1 + .07 * np.exp(-((w - 24) / 10) ** 2) + .05 * np.exp(-((w + 46) / 14) ** 2); return np.sqrt((q / g) ** 2 + (z / (1.06 * g)) ** 2) - RA
    def platte(x, y, z):
        q = np.hypot(x, y); oben = .0052 - .010 * np.clip((q - .05) / .13, 0, 1) ** 2; dick = .030 - .016 * np.clip((q - .09) / .09, 0, 1); d2 = np.maximum(np.maximum(k(x, y), -l(x, y)), np.maximum(-u(x, y), -r_(x, y))); return W._zug(d2, z - oben + dick / 2, dick / 2, .0065)
    return W.plus(.016, kranz, platte)


@gemerkt('../CitaroC2/lenkrad')
def rad():
    """Alles, was mit dem Lenkrad dreht."""
    f = feld(); n = W.netzhaut(f, (-.236, -.236, -.036), (.236, .236, .024), .0032, 9500, 'lenkrad'); hoch = lambda x, y: .0052 - .010 * np.clip((np.hypot(x, y) - .05) / .13, 0, 1) ** 2
    # Prallkissen in der Mitte, von einer Fuge umgeben
    p = Polygon(um(KISSEN, [1.5, 3, 3, 2.5, 2, 2, 2.5, 3, 3, 1.5, 1.6, 2, 3, 2, 1.6])).buffer(0); n += kissen('dunkel', p.buffer(.0022), lambda x, y: hoch(x, y) + .0004, 0, -.006, .0004, .02, 1); n += kissen('lenkrad', p, lambda x, y: hoch(x, y) + .0062 * np.exp(-((y + .070) / .075) ** 2) + .0012, 0, -.010, .0050, .011, 3)
    # Stern im Ring
    sx, sy, sr = STERN; n += Z.stern(verschiebe(sx, sy, float(hoch(sx, sy)) + .0068), sr, .0034, 'chrom')
    # Nähte der Verkleidung: dunkle Fugen quer über die Speichen
    for L in ([(-15.2, 1.2), (-13.2, 2.2), (-11.0, 2.75)], [(-12.9, -9.9), (-10.8, -11.1), (-8.9, -12.2)], [(13.7, 3.05), (15.6, 1.4), (16.9, -1.6)], [(13.3, -9.7), (10.6, -10.6), (8.0, -11.9)]):
        w = A(kurve([(*cm(q), 0) for q in L], 6)); w[:, 2] = hoch(w[:, 0], w[:, 1]); w = W.anlegen(f, w, 6); n.rohr('dunkel', w, .0008, 5)
    # Tastfelder mit Aufdruck
    for F, T, v in ((FELD_L, TASTEN_L, 0), (FELD_R, TASTEN_R, 1)):
        g = Polygon(um(F, [.5, .8, 1, 1, .9, .5, 2, 1, .8])).buffer(0); n += kissen('dunkel', g.buffer(.0011), lambda x, y: hoch(x, y) + .0003, 0, -.004, .0003, .02, 1); n += kissen('tastfeld', g, lambda x, y: hoch(x, y) + .0016, 0, -.004, .0012, .012, 2)
        for i, (x, y, a) in enumerate(T):
            x, y = x / 100, y / 100; z0 = float(hoch(x, y)) + .0016; n.prisma('tastfeld', Point(x, y).buffer(.0056, 10), z0 - .001, z0 + .0010, .0005, unten=False); q = zeichen_(a)
            if q is not None: n.platte('schriftweiss', affinity.translate(affinity.scale(q, .0078, .0078, origin=(0, 0)), x, y), z0 + .00115)
    return n


def zeichen_(a):
    """Kleine Zeichen der Tasten im Einheitsquadrat (−0,5 … 0,5)."""
    from shapely.geometry import LineString, box
    from shapely.ops import unary_union as u
    l = lambda p, b=.06: LineString(p).buffer(b, cap_style=1)
    return {'plus': u([l([(-.34, 0), (.34, 0)]), l([(0, -.34), (0, .34)])]), 'minus': l([(-.34, 0), (.34, 0)]), 'haus': Polygon([(-.34, -.30), (.34, -.30), (.34, .05), (0, .36), (-.34, .05)]).difference(Polygon([(-.20, -.17), (.20, -.17), (.20, 0), (0, .18), (-.20, 0)])), 'blatt': u([box(-.34, -.34, .10, .24).difference(box(-.23, -.23, -.01, .13)), box(.02, -.10, .36, .36).difference(box(.12, 0, .26, .26))]), 'blatt2': u([box(-.10, -.34, .34, .24).difference(box(.01, -.23, .23, .13)), l([(-.38, .30), (-.30, .02)], .05)]),
            'hoerer': u([l([(-.30, -.14), (-.16, .12), (.16, .12), (.30, -.14)], .09), Point(-.28, -.16).buffer(.14), Point(.28, -.16).buffer(.14)]), 'auflegen': affinity.scale(u([l([(-.30, -.14), (-.16, .12), (.16, .12), (.30, -.14)], .09), Point(-.28, -.16).buffer(.14), Point(.28, -.16).buffer(.14)]), 1, -1, origin=(0, 0))}.get(a)


# ---------------------------------------------------------------- Lenksäule und Hebel (stehen fest)
@gemerkt('../CitaroC2/lenkrad')
def saeule():
    """Verkleidung unter dem Lenkrad, bis zum Armaturenbrett, mit Faltenbalg am Boden."""
    k = W.vieleck(um([(-9.0, 5.5), (9.0, 5.5), (10.0, -1), (8.0, -9), (-8.0, -9), (-10.0, -1)], 2.5)); oben = W._zug
    f = lambda x, y, z: W._zug(k(x * (1 + 1.4 * np.maximum(-z - .09, 0)), y + .10 * np.maximum(-z - .06, 0)), z + .120, .075, .020)
    n = W.netzhaut(f, (-.14, -.14, -.21), (.14, .12, -.03), .0045, 2600, 'pult_dunkel').kopie(lm()); n.zylinder('pult_dunkel', (A(lm()) @ [0, 0, -.19, 1])[:3], (LR[0], 5.640, .655), .062, .050, n=18); return n


def hebel(v):
    """Hebel an der Lenksäule, Drehpunkt im Ursprung: links (v = −1) Blinker und Wischer, rechts (v = +1) Dauerbremse."""
    n = Netz(); s = v; n.rohr('griffschwarz', [(0, 0, 0), (s * .050, .002, .004), (s * .105, .010, .010)], .0062, 10); g = rundeck([(.100, -.012), (.175, -.014), (.190, .002), (.184, .022), (.105, .022)], [.006, .010, .010, .010, .006]); g = g if s > 0 else affinity.scale(g, -1, 1, origin=(0, 0)); n.prisma('griffschwarz', g, .001, .019, .006, stufen=2)
    if v < 0: n.dreh('griffschwarz', [(.0112, -.012), (.0112, .010), (.0085, .0125), (0, .0125)], (s * .190, .004, .010), (s, 0, 0), 16)
    else: n.prisma('chrom', rundeck([(.116, .008), (.168, .008), (.168, .0115), (.116, .0115)], .0015), .0188, .0196, .0003)
    return n
HEBEL = {-1: lm(-.085) @ verschiebe(-.085, .012, 0) @ drehe('z', -8), 1: lm(-.095) @ verschiebe(.085, -.020, 0) @ drehe('z', -24)}
