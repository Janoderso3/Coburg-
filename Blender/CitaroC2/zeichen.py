"""Schriften und Zeichen als Flächen (shapely, Meter). Alles eigene Zeichnungen nach Fotos; Rechte an Marken und Zeichen liegen bei den Inhabern."""
import importlib.util, math, os
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
import haut                                                          # setzt den Pfad zu den gemeinsamen Modulen
from netz import Netz, kurve, kreis, rrecht, einheit

# Schriftzug der SÜC, Verbundzeichen und Bildzeichen sind dieselben wie am MAN A21 der SÜC
_s = importlib.util.spec_from_file_location('zeichen_a21', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'MANA21', 'zeichen.py')); _z = importlib.util.module_from_spec(_s); _s.loader.exec_module(_z)
text, suec, vgn, person_stock, rollstuhl, kinderwagen, hund, CARLITO, INTER = _z.text, _z.suec, _z.vgn, _z.person_stock, _z.rollstuhl, _z.kinderwagen, _z.hund, _z.CARLITO, _z.INTER
A = np.asarray; CALADEA = '/usr/share/fonts/truetype/crosextra/Caladea-%s.ttf'


def citaro(h):
    """Schriftzug CITARO: breite, geneigte Großbuchstaben mit offenem A. Mitte x = 0, Grundlinie 0."""
    d = .24; st = lambda *p: LineString(p).buffer(d / 2, cap_style=2, join_style=1)
    C = _bogen([(1.28, .88), (.34, .88), (.12, .62), (.12, .36), (.34, .12), (1.24, .12)], d); I = sbox(1.52, 0, 1.52 + .27, 1); T = unary_union([sbox(1.98, 1 - d, 3.22, 1), sbox(2.47, 0, 2.74, 1)]); A_ = unary_union([Polygon([(3.10, 0), (3.40, 0), (4.02, .78), (4.02, 1), (3.86, 1)]), Polygon([(3.90, 1), (4.16, 1), (4.52, 0), (4.24, 0)]), sbox(3.55, .18, 4.34, .36)])
    R = unary_union([sbox(4.76, 0, 5.03, .52), _bogen([(4.76, .88), (5.78, .88), (5.95, .74), (5.95, .58), (5.78, .46), (4.90, .46)], d), Polygon([(5.28, .46), (5.60, .46), (6.06, 0), (5.70, 0)])]); O = _bogen([(6.52, .88), (7.30, .88), (7.54, .64), (7.54, .36), (7.30, .12), (6.52, .12), (6.28, .36), (6.28, .64)], d, True)
    g = unary_union([C, I, T, A_, R, O]); g = affinity.skew(g, 20, origin=(0, 0)); b = g.bounds; return affinity.scale(affinity.translate(g, -(b[0] + b[2]) / 2), h, h, origin=(0, 0))


def _bogen(p, d, zu=False):
    from netz import rund
    q = rund(p, .17) if zu else None
    if zu: return Polygon(q).buffer(d / 2).difference(Polygon(q).buffer(-d / 2))
    return LineString(p).buffer(d / 2, cap_style=2, join_style=1)


def mercedes(h): return text('Mercedes-Benz', CALADEA % 'Regular', h, 1.12, mitte=True)


def stern(mx, r, tief=.010, chrom='chrom', grund=None, mitte=.30):
    """Dreizackiger Stern im Ring als Körper auf der Ebene mx (z vom Blech weg); grund = Stoff der Scheibe dahinter."""
    n = Netz(); t = r * .085; n.dreh(chrom, [(r - 2 * t, .001), (r - 1.85 * t, tief * .75), (r - t, tief), (r - .15 * t, tief * .75), (r, .001)], n=56, mx=mx)
    if grund: n.platte(grund, kreis(0, 0, r - t, 48), .0012, mx)
    C = (0, 0, tief * .95)
    for k in range(3):
        a = math.pi / 2 + k * 2 * math.pi / 3; sp = (math.cos(a) * (r - 1.5 * t), math.sin(a) * (r - 1.5 * t), tief * .55); li, re = ((math.cos(a + v * math.pi / 3) * r * .165, math.sin(a + v * math.pi / 3) * r * .165, .0015) for v in (1, -1)); b1, b2 = ((math.cos(a + v * .035) * (r - 1.5 * t), math.sin(a + v * .035) * (r - 1.5 * t), .0015) for v in (1, -1)); P = A([C, sp, li, re, b1, b2], float); n.anhang(Netz().dazu(P, [(0, 1, 4), (0, 4, 2), (0, 3, 5), (0, 5, 1)], chrom, winkel=8), mx)
    return n


def lorbeer(r):
    """Rundes Markenzeichen an der Scheibe: weißer Ring mit kleinem Stern."""
    return kreis(0, 0, r, 40).difference(kreis(0, 0, r * .72, 36)), unary_union([Polygon([(0, .66 * r), (-.10 * r, .06 * r), (0, 0), (.10 * r, .06 * r)])] and [affinity.rotate(Polygon([(0, .66 * r), (-.11 * r, .065 * r), (0, 0), (.11 * r, .065 * r)]), 120 * k, origin=(0, 0)) for k in range(3)])
