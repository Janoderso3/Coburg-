"""Schriften und Zeichen als Flächen (shapely, Meter). Alles eigene Zeichnungen nach Fotos; Rechte an Marken und Zeichen liegen bei den Inhabern."""
import math, os
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from netz import rund, kurve, polys, kreis, rrecht

A = np.asarray; CARLITO = '/usr/share/fonts/truetype/crosextra/Carlito-%s.ttf'; INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'; _F = {}


class _Stift(BasePen):
    def __init__(s, g, n=5): super().__init__(g); s.k, s.n = [], n
    def _moveTo(s, p): s.k.append([p])
    def _lineTo(s, p): s.k[-1].append(p)
    def _curveToOne(s, a, b, c):
        p = A(s.k[-1][-1], float); a, b, c = map(lambda v: A(v, float), (a, b, c))
        for t in np.linspace(0, 1, s.n + 1)[1:]: s.k[-1].append(tuple((1 - t) ** 3 * p + 3 * t * (1 - t) ** 2 * a + 3 * t * t * (1 - t) * b + t ** 3 * c))


def text(t, datei, h, breit=1.0, sperr=0.0, schraeg=0.0, mitte=False):
    """Text als Form: Grundlinie y = 0, Versalhöhe h; breit streckt, sperr = zusätzlicher Abstand (Anteil von h), schraeg in Grad."""
    if datei not in _F: f = TTFont(datei); _F[datei] = (f, f.getGlyphSet(), f.getBestCmap(), f['hmtx'], getattr(f['OS/2'], 'sCapHeight', 0) or .7 * f['head'].unitsPerEm)
    f, gs, cm, hm, ch = _F[datei]; k = h / ch; x = 0; aus = []
    for c in t:
        n = cm.get(ord(c), '.notdef'); s = _Stift(gs); gs[n].draw(s); g = Polygon()
        for r in s.k:
            if len(r) > 2: g = g.symmetric_difference(Polygon(r).buffer(0))
        if not g.is_empty: aus.append(affinity.translate(g, x))
        x += hm[n][0] + sperr * ch
    g = unary_union(aus); g = affinity.scale(g, k * breit, k, origin=(0, 0)); g = affinity.skew(g, schraeg, origin=(0, 0)) if schraeg else g
    b = g.bounds; return affinity.translate(g, -(b[0] + b[2]) / 2 if mitte else -b[0])


def _glatt(p, n=4): return Polygon(kurve(p, n, True)).buffer(0)


def suec(breite=.30, stift=True):
    """SÜC-Schriftzug: (dunkel, rot, weiß) – hohe schmale Antiqua, rote Handschrift quer darüber, „Und mehr.“ darunter. Mitte x = 0, Grundlinie der Buchstaben y = 0."""
    um = lambda p: [((x - 95 - (y - 250) * .063) / 740, 1 - (y - 250 - (x - 95) * .075) / 740) for x, y in p]
    S = [(297, 458), (290, 350), (284, 263), (258, 262), (225, 254), (180, 251), (140, 270), (110, 315), (97, 375), (103, 430), (125, 490), (160, 555), (205, 620), (245, 680), (275, 735), (290, 790), (296, 850), (292, 905), (275, 950), (250, 965), (215, 950), (185, 905), (160, 840), (140, 770), (126, 690), (128, 760), (138, 860), (148, 978), (162, 972), (172, 952), (185, 955), (215, 978), (250, 986), (290, 975), (325, 935), (347, 885), (352, 830), (347, 775), (330, 715), (300, 655), (262, 590), (220, 520), (185, 455), (160, 395), (152, 345), (160, 295), (180, 268), (205, 263), (230, 275), (255, 320), (280, 400)]
    U = [(378, 268), (456, 272), (447, 285), (452, 400), (460, 520), (470, 660), (478, 800), (487, 900), (497, 960), (512, 985), (530, 990), (545, 982), (553, 955), (552, 880), (545, 760), (535, 600), (525, 440), (517, 330), (512, 295), (500, 278), (578, 284), (570, 298), (575, 420), (584, 560), (592, 700), (602, 820), (610, 900), (608, 950), (597, 985), (575, 1003), (540, 1010), (505, 1003), (470, 985), (447, 950), (435, 900), (428, 820), (420, 700), (410, 540), (402, 400), (393, 300)]
    C = [(835, 520), (828, 400), (820, 300), (800, 300), (775, 295), (738, 292), (712, 310), (690, 360), (672, 430), (667, 500), (672, 580), (680, 680), (695, 780), (715, 870), (740, 950), (770, 1005), (805, 1033), (835, 1033), (860, 1000), (873, 940), (875, 870), (868, 800), (862, 735), (843, 735), (850, 800), (856, 870), (857, 935), (848, 985), (830, 1010), (808, 1005), (785, 970), (765, 910), (752, 830), (742, 730), (732, 610), (724, 500), (718, 420), (714, 360), (722, 320), (738, 305), (760, 315), (785, 355), (810, 420), (825, 480)]
    P = [[(422, 92), (446, 94), (455, 166), (430, 164)], [(480, 96), (505, 98), (513, 171), (488, 169)]]
    ecken = lambda p, e: Polygon(np.concatenate([kurve(um(p[a:b + 1] if b < len(p) else p[a:] + p[:1]), 3)[:-1] for a, b in zip(e, e[1:] + [len(p)])])).buffer(0)
    dunkel = [ecken(S, [0, 2, 24, 27, 28, 29]), ecken(U, [0, 1, 19, 20]), ecken(C, [0, 2, 22, 23])] + [Polygon(um(p)) for p in P]
    Z = [[(245, 632), (222, 618), (192, 648), (205, 688), (236, 694), (198, 714), (180, 758), (205, 794), (250, 786), (302, 758)], [(272, 748), (300, 712), (328, 700), (334, 744), (368, 706), (394, 700), (420, 712), (450, 702), (478, 676), (452, 674), (440, 702), (470, 716), (506, 708), (524, 690), (560, 672), (592, 682)], [(642, 640), (612, 650), (606, 680), (640, 670), (662, 640), (652, 718), (636, 772), (630, 744), (682, 664), (692, 640), (700, 670), (724, 656), (745, 644), (784, 612), (778, 590), (750, 610), (750, 650), (790, 656), (838, 634)]]
    st = unary_union([LineString(kurve(um(p), 5)).buffer(.0085) for p in Z] + [Point(um([(716, 584)])[0]).buffer(.013)]); hof = st.buffer(.017)
    d = unary_union(dunkel); d = d.difference(hof) if stift else d; m = text('Und mehr.', CARLITO % 'Regular', .155, .98); m = affinity.translate(m, .505 - m.bounds[2] / 2, -.30); d = unary_union([d, m]); k = breite / 1.0
    fit = lambda g: affinity.scale(affinity.translate(g, -.505), k, k, origin=(0, 0)); return fit(d), (fit(st) if stift else Polygon()), (fit(hof.difference(st)) if stift else Polygon())


def man(b=.476, h=.087):
    """MAN-Schriftzug: breite, kantige Buchstaben. Mitte x = 0, Grundlinie 0."""
    k, s = h, .30; M = Polygon([(0, 0), (.36, 0), (.36, .52), (.86, 0), (1.10, 0), (1.60, .52), (1.60, 0), (1.96, 0), (1.96, 1), (1.56, 1), (.98, .42), (.40, 1), (0, 1)]); a = Polygon([(2.14, 0), (2.56, 0), (2.70, .20), (3.42, .20), (3.56, 0), (3.98, 0), (3.28, 1), (2.84, 1)]).difference(Polygon([(2.86, .44), (3.26, .44), (3.06, .74)])); N = Polygon([(4.16, 0), (4.52, 0), (4.52, .56), (5.30, 0), (5.66, 0), (5.66, 1), (5.30, 1), (5.30, .44), (4.52, 1), (4.16, 1)])
    g = unary_union([M, a, N]); return affinity.scale(affinity.translate(g, -2.83), b / 5.66, h, origin=(0, 0))


def loewe(b=.12, h=.072):
    """Schreitender Löwe im Rahmen: (Rahmen, Löwe)."""
    L = [(.10, .30), (.17, .33), (.20, .24), (.16, .13), (.24, .13), (.29, .24), (.33, .36), (.44, .37), (.56, .35), (.60, .24), (.55, .13), (.63, .13), (.69, .23), (.71, .36), (.76, .42), (.77, .22), (.75, .13), (.83, .13), (.85, .25), (.86, .44), (.92, .50), (.97, .58), (.95, .68), (.89, .74), (.84, .82), (.75, .86), (.66, .82), (.60, .73), (.50, .68), (.36, .68), (.26, .66), (.18, .60), (.12, .66), (.11, .78), (.06, .84), (.05, .74), (.08, .62), (.13, .54), (.14, .44)]
    r = rrecht(0, 0, 1, 1, .12); f = lambda g: affinity.scale(affinity.translate(g, -.5, -.5), b, h, origin=(0, 0)); return f(r.difference(r.buffer(-.055))), f(affinity.scale(_glatt(L, 3), .86, .92))


def vgn(r=.115):
    """Verbundzeichen: (weiß, grün, schwarz)."""
    arm = []
    for w in (107, -13, 227):
        t = np.radians(np.linspace(w - 34, w - 122, 18)); a, i = 1.0, .62; p = [(a * math.cos(q), a * math.sin(q)) for q in t]; q = [(i * math.cos(v), i * math.sin(v)) for v in t]; ri = lambda g, l: (l * math.cos(math.radians(g)), l * math.sin(math.radians(g))); arm.append(Polygon([ri(w, 1.26), ri(w - 6, 1.24)] + p + q[::-1] + [ri(w - 22, .66), ri(w + 9, .92), ri(w + 9, 1.14)]).buffer(0))
    g = unary_union(arm); w = unary_union([g.buffer(.07), Point(0, 0).buffer(.9)]).buffer(.0); s = text('VGN', INTER % 'BoldItalic', .40, 1.0, mitte=True); f = lambda q: affinity.scale(q, r, r, origin=(0, 0)); return f(w), f(g), f(affinity.translate(s, 0, -.20))


# ---------------------------------------------------------------- Bildzeichen in einem Feld 1 × 1 (Mitte 0|0)
def _st(p, b=.05): return LineString(p).buffer(b)
def person_stock():
    return unary_union([Point(0, .335).buffer(.075), Polygon([(-.13, .23), (.13, .23), (.10, -.06), (.095, -.42), (.015, -.42), (0, -.10), (-.03, -.42), (-.115, -.42), (-.10, -.06)]).buffer(.012), _st([(.12, .20), (.20, .02), (.17, -.05)], .032), _st([(-.12, .20), (-.20, .02), (-.17, -.08)], .032), _st([(.19, -.02), (.255, -.42)], .012)])
def rollstuhl():
    ring = Point(-.03, -.18).buffer(.235).difference(Point(-.03, -.18).buffer(.175)).difference(Polygon([(-.03, -.18), (.0, .3), (.5, .3), (.5, -.12)])); return unary_union([Point(-.06, .36).buffer(.068), _st([(-.055, .24), (-.03, -.06), (.17, -.06), (.25, -.33), (.33, -.31)], .042), _st([(-.045, .12), (.14, .12)], .032), ring])
def hund():
    k = _glatt([(-.36, .02), (-.22, .08), (.02, .06), (.16, .16), (.20, .26), (.27, .30), (.40, .21), (.40, .15), (.29, .13), (.26, .02), (.22, -.12), (.22, -.36), (.14, -.36), (.13, -.14), (-.10, -.12), (-.20, -.18), (-.20, -.36), (-.28, -.36), (-.30, -.14), (-.34, -.06), (-.42, .10), (-.45, .09)], 2); return unary_union([k, _st([(.20, .16), (.02, .38), (-.34, .40)], .012)])
def kinderwagen(): return unary_union([Point(-.18, -.32).buffer(.07), Point(.16, -.32).buffer(.07), Polygon([(-.30, .02), (.28, .02), (.20, -.20), (-.20, -.20)]).buffer(.02), Polygon([(-.02, .06), (-.02, .36), (-.18, .32), (-.30, .18), (-.31, .06)]), _st([(.28, .04), (.40, .24)], .02)])
