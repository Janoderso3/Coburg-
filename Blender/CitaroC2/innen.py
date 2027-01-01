"""Fahrgastraum des Citaro C2 in der Ausführung der SÜC: Wände, Decke, Böden mit Podesten, 31 Sitze, gelbe Haltestangen, Stehplatz gegenüber
Tür 2, Trennscheiben, Klapprampe, Bildschirme. Höhen nach Datenblatt: Boden 370 mm, Einstieg 320 mm, Podest 310 mm darüber, Stehhöhe 2,31 m."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, UHK, YV, YH, ort, halb, stueck, rand, links, stufe
from netz import Netz, rrecht, kreis, rund, rundeck, rundweg, kurve, einheit, verschiebe, drehe, streck, rahmen, polys, kissen
from aussen import FENSTER, TUER, HF, seite
import zeichen as Z

B0, BE, BP = .370, .322, .680                                # Fußboden, Schwelle der Türen, Podest hinten
IW = -.055                                                   # Innenwand hinter der Außenhaut
YI, YK = -5.800, 4.020                                       # Innenraum von der Rückwand bis zur Wand hinter dem Fahrer
ZW, ZDK = 2.345, 2.690                                       # Oberkante Seitenwand, Decke Mitte
TURM = dict(x=-.345, y=-4.360)                               # stehender Motor hinten links
GANG = .335                                                  # halbe Gangbreite zwischen den Podesten
wx = lambda z: float(halb(z)) + IW


def _stab(n, mat, w, r=.0165, k=12, rad=None): n.rohr(mat, rundweg(w, rad, 7) if rad else w, r, k)
def _platte_innen(mat, f, d): n = stueck(mat, f, IW - d).umgedreht(); n += rand(mat, f, [(0, IW), (0, IW - d)], .08); return n


# ---------------------------------------------------------------- Wände
def waende():
    n = Netz()
    for s in 'rl':
        tl = [sbox(a - .035, 0, b + .035, 3) for a, b in TUER.values()] if s == 'r' else []; y1 = 4.155 if s == 'r' else YK; U = lambda y: float(y) if s == 'r' else float(links(y))
        fl = unary_union([seite(a, b, z, ZW, s) for a, b, z in ((-5.70, -1.84, BP - .02), (-1.86, y1, B0 - .02))]); fe = [seite(a - .004, c + .004, z0 - .004, z1 + .004, s, r) for a, c, z0, z1, r in FENSTER[s] if c < y1 + .1]; inn = fl.difference(unary_union(fe + tl))
        g = Polygon([(U(-5.70), 1.255), (U(y1), 1.255), (U(y1), 0), (U(-5.70), 0)]); n += stueck('wand_unten', inn.intersection(g), IW).umgedreht(); n += stueck('wand_oben', inn.difference(g), IW).umgedreht()
        for f in fe: n += rand('gummi', f, [(.005, -.020), (.005, -.036)], .08); n += rand('wand_oben', f, [(.005, -.036), (-.002, -.050), (-.006, IW)], .08); n += stueck('gummi', f.difference(f.buffer(-.016)), -.022).umgedreht()
        # Leiste unter den Fenstern, Heizkanal am Boden
        n += _platte_innen('leistengrau', seite(-5.66, -1.90 if s == 'r' else y1, 1.240, 1.268, s, .004), .012)
        if s == 'r': n += _platte_innen('leistengrau', seite(-.24, y1, 1.240, 1.268, s, .004), .012)
        for a, b in (((-.20, 1.15), (1.18, 2.66)) if s == 'r' else ((-1.80, -.40), (-.37, 1.15), (1.18, 2.24))):
            v = 1 if s == 'r' else -1; x = wx(.5); q = rundeck([(0, B0), (.082, B0), (.082, B0 + .150), (.066, B0 + .172), (0, B0 + .172)], [0, 0, .012, .012, 0]); m = rahmen((v * x, 0, 0), (-v, 0, 0), (0, 0, 1)); p = q if v > 0 else q; n.prisma('wand_oben', p, (a if v > 0 else -b), (b if v > 0 else -a), .003, m @ streck(1, 1, 1)) if False else n.quader_mm('wand_oben', (min(v * x, v * (x - .082)), a, B0), (max(v * x, v * (x - .082)), b, B0 + .172), .014)
            n.quader_mm('dunkel', (min(v * (x - .014), v * (x - .066)), a + .05, B0 + .168), (max(v * (x - .014), v * (x - .066)), b - .05, B0 + .1735))
        # rote Nothämmer und grüne Hinweise an den Säulen
        for y in ((-3.485, .893, 2.402) if s == 'r' else (-3.530, -.370, 2.358)):
            v = 1 if s == 'r' else -1; m = rahmen((v * (wx(2.12) - .001), y, 2.10), (0, v, 0), (0, 0, 1)); n.prisma('tasterrot', rrecht(-.030, -.058, .030, .058, .008), 0, .022, .004, m); n.prisma('griffschwarz', rrecht(-.010, -.045, .010, .030, .004), .020, .030, .003, m); n.platte('schildgruen', rrecht(-.028, .072, .028, .128, .004), .0012, m); n.platte('schriftweiss', rrecht(-.016, .084, .016, .116, .002), .0016, m)
    return n


# ---------------------------------------------------------------- Decke: Lochblech in der Mitte, Leuchtbänder, Dachklappen
QS = [(1.155, 2.335), (1.140, 2.368), (1.100, 2.392), (.722, 2.606), (.700, 2.624), (.685, 2.632), (.550, 2.664), (.530, 2.672), (.520, 2.684), (0, ZDK)]
def _quer(a, b): return [(x, z) for x, z in QS[a:b]]
def decke():
    """Querschnitt: Dachklappen seitlich, schräge Leuchtbänder, flache Mitte mit Lochblechfeldern."""
    n = Netz(); ys = np.r_[np.linspace(YI, YK, 9), 4.8, 5.50]
    for v in (1, -1):
        y = ys if v > 0 else ys[:9]; band = lambda mat, L: n.flaeche(mat, np.array([[(v * x, yy, z) for x, z in L] for yy in y]), nach=(-v * .3, 0, -1), winkel=25); band('wand_oben', QS[:3]); band('decke', QS[2:5]); band('gummi', [QS[4], (QS[5][0], QS[5][1])]); band('decke', QS[6:9]); band('decke', [QS[8], (.455, 2.6855)])
        # Leuchtband, in der Mitte der Felder unterbrochen
        a, b = A(QS[5]), A(QS[6]); e = np.linspace(YI + .15, 3.95, 8)
        for y0, y1 in zip(e[:-1], e[1:]): n.flaeche('Licht_Innen', np.array([[(v * p[0], yy, p[1]) for p in (a, b)] for yy in (y0 + .012, y1 - .012)]), nach=(0, 0, -1)); n.flaeche('leistengrau', np.array([[(v * p[0], yy, p[1] + .001) for p in (a, b)] for yy in (y1 - .012, y1 + .012)]), nach=(0, 0, -1))
        for y0, y1 in ((YI, YI + .162), (3.938, y[-1])): n.flaeche('decke', np.array([[(v * p[0], yy, p[1]) for p in (a, b)] for yy in (y0, y1)]), nach=(0, 0, -1))
        # Fugen und Schrauben der Dachklappen
        k0, k1 = A(QS[2]), A(QS[3]); d = einheit(k1 - k0); no = A([-d[1], d[0]]) * (-1 if d[0] < 0 else 1); no = no if no[1] < 0 else -no
        for yy in e: p = A([v * (k0 + k1)[0] / 2, yy, (k0 + k1)[1] / 2]); m = rahmen(p, (0, 1, 0), (v * no[0], 0, no[1])) ; n.dazu([(v * k0[0] + v * no[0] * .001, yy - .002, k0[1] + no[1] * .001), (v * k0[0] + v * no[0] * .001, yy + .002, k0[1] + no[1] * .001), (v * k1[0] + v * no[0] * .001, yy + .002, k1[1] + no[1] * .001), (v * k1[0] + v * no[0] * .001, yy - .002, k1[1] + no[1] * .001)], [(0, 1, 2), (0, 2, 3)] if v < 0 else [(0, 2, 1), (0, 3, 2)], 'dunkel', winkel=10)
    # Mitte: gelochte Felder zwischen Querstegen, zwei Dachluken
    lu = ((-.55, .30), (-3.45, -2.60)); e = [-5.70, -4.60, -3.52, -2.53, -1.50, -.62, .37, 1.35, 2.35, 3.35, 4.02, 4.80, 5.48]; n.flaeche('decke', np.array([[(x, yy, 2.6855 + .0045 * (1 - (x / .455) ** 2)) for x in (.455, .2, 0, -.2, -.455)] for yy in ys]), nach=(0, 0, -1), winkel=30)
    for a, b in zip(e[:-1], e[1:]):
        if any(a < (p + q) / 2 < b for p, q in lu): continue
        n.platte('decke_loch', affinity.scale(rrecht(-.425, a + .035, .425, b - .035, .02), 1, -1, origin=(0, 0)), 0, _unten(2.6838), uv=lambda p: p / .24); 
        for x in (-.438, .438): n.quader('leistengrau', (.012, b - a - .05, .006), (x, (a + b) / 2, 2.684))
        for x in (-.30, .30): n.dreh('leistengrau', [(.036, 0), (.034, .006), (.022, .008), (.020, .003), (0, .003)], (x, (a + b) / 2, 2.6835), (0, 0, -1), 20) if b - a > .8 and a < 3.4 else None
    for a, b in lu:
        m = _unten(2.684); g = lambda d: affinity.scale(rrecht(-.400 + d, a + d, .400 - d, b - d, .05), 1, -1, origin=(0, 0)); n.prisma('wand_oben', g(0).difference(g(.045)), -.012, .016, .006, m); n.platte('decke', g(.045), -.010, m); n.prisma('wand_oben', g(.10).difference(g(.115)), -.010, -.002, .002, m); n.quader('tasterrot', (.16, .030, .020), (0, a + .13, 2.680), .006)
    return n
def _unten(z): m = np.diag([1., -1., -1., 1.]); m[2, 3] = z; return m


# ---------------------------------------------------------------- Rückwand mit Heckfenster, Motorturm
def rueckwand():
    n = Netz(); m = rahmen((0, YI, 0), (-1, 0, 0), (0, 0, 1)); q = Polygon([(x, z) for x, z in QS] + [(-x, z) for x, z in QS[-2::-1]] + [(-1.18, BP), (1.18, BP)]).buffer(.002); fen = Polygon([(-x, z) for x, z in rund([(-.262, 1.905), (.915, 1.905), (.972, 2.300), (.915, 2.385), (.540, 2.540), (-.262, 2.540)], [.04, .05, .07, .08, .06, .03])]).buffer(0); n.platte('wand_oben', q.difference(fen), 0, m)
    c = H.dicht(A(fen.exterior.coords), .10); n.flaeche('wand_oben', np.array([[(-x, y, z) for x, z in c] for y in (YI, -6.035)]), nach=None, winkel=40); n.flaeche('wand_oben', np.array([[(-x, y, z) for x, z in c] for y in (YI, -6.035)]), nach=None, winkel=40, wende=True) if False else None
    n.quader_mm('wand_unten', (-.30, YI, 1.72), (1.15, YI + .020, 1.90), .008); return n


def turm():
    """Verkleidung des stehenden Motors: glatte graue Wand mit Klappe, Lüftungsgitter und gerundeter Kante."""
    n = Netz(); x, y = TURM['x'], TURM['y']; f = Polygon(rund([(-1.24, YI - .02), (x, YI - .02), (x, y), (-1.24, y)], [0, 0, .07, 0])); n.prisma('wand_oben', f, BP - .01, 2.655, 0); m = rahmen((0, y, 0), (-1, 0, 0), (0, 0, 1)); n.prisma('wand_oben', rrecht(.425, .76, 1.130, 1.62, .02), -.002, .006, .003, m); n.prisma('wand_oben', rrecht(.425, 1.66, 1.130, 2.34, .02), -.002, .006, .003, m); n.prisma('dunkel', rrecht(.50, 1.50, .58, 1.53, .008), .005, .0066, 0, m); n.prisma('dunkel', rrecht(.50, 1.74, .58, 1.77, .008), .005, .0066, 0, m)
    w = rahmen((x, 0, 0), (0, 1, 0), (0, 0, 1)); n.prisma('wand_oben', rrecht(-5.70, .78, -4.52, 1.78, .02), -.002, .006, .003, w)
    for i in range(9): n.platte('dunkel', rrecht(-5.34, 1.98 + i * .036, -4.80, 1.996 + i * .036, .007), .001, w)
    n.platte('schildrot', rrecht(.90, 1.70, 1.00, 1.80, .006), .0072, m); n.platte('schriftweiss', affinity.translate(affinity.scale(Polygon([(-.5, -.8), (.3, -.8), (.3, .5), (.0, .8), (-.3, .5), (-.5, .2)]), .035, .035, origin=(0, 0)), .95, 1.75), .0076, m); return n


# ---------------------------------------------------------------- Boden, Podeste, Radkästen
def gangform(): w = np.linspace(0, -np.pi, 21); return Polygon([(GANG, -1.70), (GANG, -3.85)] + [(GANG * math.cos(a), -3.85 + .235 * math.sin(a)) for a in w][1:-1] + [(-GANG, -3.85), (-GANG, -1.70)])
def bodenhoehe(x, y):
    """Höhe des begehbaren Bodens: Gang steigt hinter Tür 2 leicht an, an den Türen fällt er zur Schwelle ab."""
    x, y = np.broadcast_arrays(A(x, float), A(y, float)); z = B0 + .058 * np.clip(-1.86 - y, 0, 9)
    for (a, b), x0, e in ((TUER[1], .62, .30), (TUER[2], .318, .12)): z = z - (B0 - BE) * np.clip((x - x0) / (1.186 - x0), 0, 1) * stufe(a - e, a, y) * (1 - stufe(b, b + e, y))
    return z
def podestform(): g = gangform(); p = sbox(-1.215, -5.79, 1.215, -1.85).difference(g); return p.buffer(-.06).buffer(.06).intersection(sbox(-1.215, -5.79, 1.215, -1.85))


def boden():
    n = Netz(); uv = lambda P, N: P[:, :2] / .8; vorn = [ort(u, .5, -.075)[:2] for u in np.linspace(H.U1, H.U4, 40)]; niedrig = Polygon([(1.215, -1.85), (1.215, 5.58)] + [tuple(p) for p in vorn] + [(-1.215, 5.58), (-1.215, -1.85)]).buffer(0).union(gangform())
    arch = [sbox(min(v * .600, v * 1.3), 2.690, max(v * .600, v * 1.3), 3.845) for v in (1, -1)]; f = niedrig.difference(unary_union(arch + [sbox(-1.3, 2.25, -GANG, 2.72)])); p, t = H.zerlege(f, np.r_[np.linspace(-1.2, .3, 8), .45, .62, .75, .9, 1.05, 1.186], np.r_[np.arange(-4.1, -1.8, .25), np.linspace(-1.76, -.17, 9), np.arange(.3, 3.9, .6), np.linspace(3.86, 5.9, 14)]); n.dazu(np.c_[p, bodenhoehe(p[:, 0], p[:, 1])], t, 'boden', winkel=30)
    # Podest: Deckfläche, Seiten mit Hohlkehle, gelbe Kante am Gang
    pd = podestform(); n.platte('boden', pd, BP); g = pd.buffer(0)
    for c in H.ringe(g):
        c = H.dicht(c, .07); k = [(a + b) / 2 for a, b in zip(c[:-1], c[1:])]
        for (a, b), q in zip(zip(c[:-1], c[1:]), k):
            if abs(q[0]) > 1.20 or q[1] < -5.7: continue
            z0 = float(bodenhoehe(*q)) - .01; n.dazu([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], BP), (a[0], a[1], BP)], [(0, 1, 2), (0, 2, 3)], 'podest', winkel=40)
    n.verschmelze('podest') if hasattr(n, 'verschmelze') else None; kg = LineString([(GANG, -1.86)] + [q for q in gangform().exterior.coords if q[1] < -1.72 and q[1] > -9][1:-1] + [(-GANG, -1.86)]) if False else gangform().boundary.intersection(sbox(-.5, -4.2, .5, -1.90)); saum = kg.buffer(.036, cap_style=2).intersection(pd); n.prisma('kantengelb', saum, BP - .001, BP + .0032, .0012); inn = kg.buffer(.003).difference(pd.buffer(-.0005)); n.prisma('kantengelb', inn, BP - .035, BP + .0025, 0)
    for v in (1, -1): n.quader_mm('kantengelb', (min(v * GANG, v * .36), -1.853, BP - .030), (max(v * GANG, v * 1.19), -1.846, BP + .003)) if v > 0 else n.quader_mm('kantengelb', (-1.19, -1.853, BP - .030), (-GANG, -1.846, BP + .003))
    # Stufe hinter dem linken vorderen Radkasten
    st = Polygon(rund([(-1.215, 2.25), (-GANG, 2.25), (-GANG, 2.70), (-1.215, 2.70)], [0, .06, .02, 0])); n.prisma('podest', st, B0 - .01, BP - .002, 0); n.platte('boden', st, BP); n.prisma('kantengelb', st.difference(st.buffer(-.034)).intersection(sbox(-.45, 2.2, -.30, 2.69).union(sbox(-1.19, 2.2, -.3, 2.285))), BP - .001, BP + .003, .001)
    # Radkästen als gerundete Hauben
    for v in (1, -1):
        for yv, h, x0, z0 in ((YV, 1.045, .600, B0 - .02), (YH, 1.020, .470, BP - .02)):
            l = .578; pr = rundeck([(yv - l, z0), (yv - l + .01, z0 + (h - z0) * .45), (yv - .30, h), (yv + .30, h), (yv + l - .01, z0 + (h - z0) * .45), (yv + l, z0)], [0, .18, .20, .20, .18, 0], 5); m = rahmen((v * .5 * (x0 + 1.225), 0, 0), (0, v, 0), (0, 0, 1)); g = affinity.scale(pr, v, 1, origin=(0, 0)); n.prisma('podest', g, -.5 * (1.225 - x0), .5 * (1.225 - x0), .030, m, stufen=3)
    # Ablage mit Bügel auf dem rechten Radkasten, Feuerlöscher davor
    n.quader('wand_oben', (.56, .94, .016), (.905, YV, 1.052), .006); _stab(n, 'stange_gelb', [(.640, YV - .46, 1.05), (.640, YV - .46, 1.23), (.640, YV + .46, 1.23), (.640, YV + .46, 1.05)], .0145, 12, [0, .07, .07, 0]); _stab(n, 'stange_gelb', [(.640, YV - .46, 1.14), (.640, YV + .46, 1.14)], .009, 8)
    n.dreh('tasterrot', [(.052, 0), (.055, .01), (.055, .36), (.040, .40), (.018, .415), (.018, .44)], (1.02, 3.935, .78), n=20); n.quader('griffschwarz', (.05, .09, .035), (1.02, 3.935, 1.235), .008); n.uv(uv, ['boden']); n.uv(lambda P, N: np.where(np.abs(N[:, :1]) > .6, P[:, 1:], np.where(np.abs(N[:, 1:2]) > .6, P[:, [0, 2]], P[:, :2])) / .8, ['podest']); return n


# ---------------------------------------------------------------- Sitze: Schale mit breitem Rand, zwei Polster, Griffbügel oben
def _hohl(x, y, b=.2): return .012 * (1 - np.cos(np.clip(x / b, -1, 1) * math.pi)) * .5
def sitz(griff=True):
    """Ein Sitz, Blick nach +y: Oberseite des Polsters bei z = 0, Mitte im Ursprung."""
    n = Netz(); m = verschiebe(0, -.198, .028) @ drehe('x', 12); mr = m @ rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1))
    f = rundeck([(-.190, -.185), (.190, -.185), (.196, .190), (-.196, .190)], [.03, .03, .06, .06]); n += kissen('sitzstoff', f, lambda x, y: _hohl(x, y) - .026 * np.clip((y - .10) / .09, 0, 1) ** 2, 0, -.040, .018, .065, 3); g = f.buffer(.016); n.prisma('sitzschale', g, -.078, -.016, .012)
    lf = rundeck([(-.190, .020), (.190, .020), (.182, .580), (.120, .628), (-.120, .628), (-.182, .580)], [.02, .02, .07, .05, .05, .07]); n.anhang(kissen('sitzstoff', lf, lambda x, y: _hohl(x, y) * 1.1 - .008 * np.cos((y - .24) * 6), .034, .002, .016, .07, 3), mr); n.prisma('sitzschale', lf.buffer(.016), -.026, .012, .010, mr)
    if griff: w = [(-.168, .002, .56), (-.150, .000, .690), (-.085, -.004, .742), (.085, -.004, .742), (.150, .000, .690), (.168, .002, .56)]; n.zug('sitzschale', [(.0175 * math.cos(a), .0115 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], rundweg(w, [0, .05, .05, .05, .05, 0], 3), oben=(0, 1, 0), mx=m)
    n.quader('sitzschale', (.32, .09, .11), (0, -.190, -.022), .02); n.prisma('fahrerschwarz', rrecht(-.145, .09, .145, .47, .03), -.030, -.024, .002, mr @ streck(1, 1, 1)) if False else None
    return n.uv(lambda P, N: np.where(np.abs(N[:, 2:3]) > .6, P[:, :2], P[:, [0, 2]]) / .62 + [.31, .17], ['sitzstoff'])


def klappsitz_zu():
    """Hochgeklappter Sitz: graue Rückseite der Sitzschale nach vorn, darüber die Lehne."""
    n = Netz(); m = rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)); f = rundeck([(-.205, .0), (.205, .0), (.205, .385), (-.205, .385)], [.02, .02, .035, .035]); n.prisma('sitzschale', f, .035, .085, .016, m); n.prisma('leistengrau', rrecht(-.003, .06, .003, .34, .003), .084, .0862, .0005, m); lf = rundeck([(-.195, .41), (.195, .41), (.190, .70), (-.190, .70)], [.02, .02, .06, .06]); n.anhang(kissen('sitzstoff', lf, lambda x, y: 0 * x, .045, .010, .016, .09, 2), m); n.prisma('sitzschale', lf.buffer(.015), -.010, .022, .010, m); n.quader('griffschwarz', (.44, .05, .035), (0, .05, -.02), .008); return n.uv(lambda P, N: P[:, [0, 2]] / .62 + [.2, .1], ['sitzstoff'])


TIEF, HOCH = B0 + .455, BP + .430                             # Höhe der Sitzfläche unten und auf dem Podest
# (Mitte des Doppelsitzes |x|, y, Höhe der Sitzfläche, Blick vorwärts, Seite)
REIHEN = [(.762, 1.95, TIEF, True, 'r'), (.762, 1.17, TIEF, True, 'r'), (.762, .39, TIEF, True, 'r'), (.762, -2.45, HOCH, True, 'r'), (.762, -3.17, HOCH, True, 'r'), (.762, -3.89, HOCH, True, 'r'), (.762, -4.61, HOCH, True, 'r'),
          (.762, 3.02, HOCH, False, 'l'), (.762, 1.62, TIEF, True, 'l'), (.762, .87, TIEF, True, 'l'), (.762, -2.45, HOCH, True, 'l'), (.762, -3.17, HOCH, True, 'l'), (.762, -3.89, HOCH, True, 'l')]
BANK = [(-.075, -5.43), (.375, -5.43), (.825, -5.43)]
def plaetze():
    """Sitzplätze (x, y, Höhe der Sitzfläche, Blickrichtung in Grad)."""
    L = []
    for x, y, h, vor, q in REIHEN: v = 1 if q == 'r' else -1; L += [(v * x - v * .222, y, h, 0 if vor else 180), (v * x + v * .222, y, h, 0 if vor else 180)]
    return L + [(x, y, HOCH, 0) for x, y in BANK]
STEHPLAETZE = [(-.62, .25), (-.95, -.20), (-.55, -.62), (-.98, -1.05), (-.58, -1.45), (.05, .95), (-.08, 1.75), (.06, 2.55), (.02, 3.35), (.0, -2.35), (.03, -3.05), (.20, -.85), (.15, .15), (-.02, 4.05)]


def sitze():
    n = Netz(); s = sitz()
    for x, y, h, d in plaetze()[:-3]: n.anhang(s, verschiebe(x, y, h) @ drehe('z', d))
    for x, y in BANK: n.anhang(s, verschiebe(x, y, HOCH))
    for x, y, h, vor, q in REIHEN:                                                    # Träger zur Wand, Fuß am Gang
        v = 1 if q == 'r' else -1; e = -1 if vor else 1; n.quader_mm('stahl', (min(v * 1.20, v * .37), y - .15, h - .125), (max(v * 1.20, v * .37), y - .10, h - .080), .008); n.quader_mm('stahl', (min(v * 1.20, v * .37), y + .07, h - .125), (max(v * 1.20, v * .37), y + .12, h - .080), .008)
        if h == TIEF: n.zug('stahl', [(-.022, -.014), (.022, -.014), (.022, .014), (-.022, .014)], [(v * .52, y - .02, h - .09), (v * .60, y - .02, B0 + .004)], oben=(0, 1, 0)); n.quader('stahl', (.12, .16, .010), (v * .61, y - .02, B0 + .005), .003)
        # Armlehne mit Griff zum Gang hin an jeder zweiten Reihe
    n.quader_mm('podest', (-.335, -5.78, BP), (1.19, -5.30, BP + .34), .012)
    for x in (-.560, -1.000): n.anhang(klappsitz_zu(), verschiebe(x, -1.845, .600))      # zwei Klappsitze am Stehplatz
    n.quader_mm('wand_unten', (-1.20, -1.85, BP), (-.345, -1.815, 1.290), .010); return n.uv(lambda P, N: P[:, [0, 2]] / .8, ['podest'])


# ---------------------------------------------------------------- gelbe Haltestangen, Haltewunschtaster, Schlaufen
def stange(n, x, y, z0, v, bogen=.215, mat='stange_gelb', r=.0165):
    """Senkrechte Stange am Gang, die oben in einem weiten Bogen nach außen zur Decke läuft."""
    n.rohr(mat, rundweg([(v * x, y, z0), (v * x, y, 2.08), (v * (x + bogen * .45), y, 2.42), (v * (x + bogen), y, 2.660)], [0, .30, .30, 0], 6), r, 11); n.dreh(mat, [(.034, 0), (.034, .010), (.021, .017)], (v * x, y, z0), (0, 0, 1), 16)
def klemme(n, x, y, z, mat='stange_gelb'): n.quader(mat, (.046, .042, .046), (x, y, z), .016, seg=2)
def taster(n, x, y, z, dx=-1):
    """Haltewunschtaster um die Stange: graue Tropfenform mit rotem Knopf zum Gang."""
    n.dreh('taster', [(.0170, -.072), (.026, -.066), (.0335, -.035), (.036, 0), (.0335, .035), (.026, .066), (.0170, .072)], (x, y, z), n=18); m = rahmen((x + dx * .031, y, z), (0, -dx, 0), (0, 0, 1)); n.dreh('tasterring', [(.0245, -.008), (.0245, .006), (.0215, .008)], n=22, mx=m); n.dreh('Licht_Haltewunsch', [(.0210, .004), (.0200, .0095), (.012, .0125), (0, .013)], n=20, mx=m)
def schlaufe(n, x, y, z):
    n.quader('griffschwarz', (.038, .034, .032), (x, y, z - .012), .009); w = [(x, y - .012, z - .03), (x, y - .050, z - .16), (x, y - .044, z - .222), (x, y, z - .248), (x, y + .044, z - .222), (x, y + .050, z - .16), (x, y + .012, z - .03)]; n.zug('griffschwarz', [(.0085 * math.cos(a), .0055 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8)[:-1]], kurve(w, 2), oben=(1, 0, 0))


def stangen():
    n = Netz(); g = .352; z = []                                                     # Stangen stehen auf dem Boden oder wachsen aus dem Sitzgriff
    for v, L in ((1, [(1.665, B0, 1), (.885, 1.30, 0), (.105, 1.30, 1), (-2.735, 1.60, 1), (-3.455, 1.60, 0), (-4.175, 1.60, 1)]), (-1, [(3.290, 1.60, 1), (1.335, 1.30, 0), (.585, B0, 1), (-2.735, 1.60, 1), (-3.455, 1.60, 0), (-4.175, 1.60, 1)])):
        for y, z0, t in L: stange(n, g, y, z0, v); taster(n, v * g, y, 1.55 if z0 < 1.5 else 1.90, -v) if t else None; klemme(n, v * g, y, 1.33 if z0 < 1.5 else 1.61) if z0 > 1 else None
    # Deckenrohre mit Schlaufen
    for v, a, b in ((1, -4.175, 3.90), (-1, -4.175, 3.90)):
        n.rohr('stange_gelb', [(v * .505, a, 2.395), (v * .505, b, 2.395)], .0165, 11)
        for y in (a, -2.735, -1.02, .585, 2.35, b): n.rohr('stange_gelb', [(v * .505, y, 2.395), (v * .525, y, 2.52), (v * .535, y, 2.668)], .0135, 9); klemme(n, v * .505, y, 2.395)
        for y in ((-1.45, -.60, -.20, .25, 1.35, 2.75, 3.20, 3.60) if v > 0 else (-1.55, -1.25, -.75, -.45, -.10, .20, 1.10, 2.70, 3.60)): schlaufe(n, v * .505, y, 2.395)
    # Stehplatz: Anlehnpolster hinter der Sitzreihe, Handläufe und blauer Taster an der Wand
    y = .545; _stab(n, 'stange_gelb', [(-.352, y, 1.06), (-1.175, y, 1.06)]); [klemme(n, x, y, 1.06) for x in (-.352, -1.170)]; f = rundeck([(-.17, 0), (.17, 0), (.17, .78), (-.17, .78)], [.03, .03, .07, .07]); m = rahmen((-.86, y - .035, .72), (-1, 0, 0), (0, 0, 1)); n.anhang(kissen('sitzstoff', f, lambda x, yy: 0 * x, .034, 0, .018, .09, 2), m); n.prisma('sitzschale', f.buffer(.010), -.020, .006, .008, m); n.uv(lambda P, N: P[:, [0, 2]] / .62, ['sitzstoff'])
    xw = -wx(1.0) + .052
    for z0 in (1.10, .84): _stab(n, 'stange_gelb', [(xw - .05, .30, z0), (xw, .30, z0), (xw, -1.60, z0), (xw - .05, -1.60, z0)], .0155, 11, [0, .045, .045, 0])
    m = rahmen((-wx(.97) + .001, -.65, .97), (0, 1, 0), (0, 0, 1)); n.prisma('schildblau', rrecht(-.055, -.075, .055, .075, .012), 0, .012, .003, m); n.prisma('schriftweiss', affinity.translate(affinity.scale(Z.kinderwagen(), .060, .060, origin=(0, 0)), 0, .032), .0118, .0126, 0, m, unten=False); n.dreh('Licht_Haltewunsch', [(.021, .010), (.021, .016), (.014, .019), (0, .019)], n=20, mx=m @ verschiebe(0, -.038, 0)); return n


# ---------------------------------------------------------------- Türbereiche: Trennscheiben, Antriebe, Entwerter, Handlauf am Einstieg
def trennscheibe(n, y, x0, z0, s, mat='acryl'):
    """Scheibe quer zur Wand mit Stange am Gang und gebogenem Griff auf der Türseite (s = +1: Tür liegt vorn)."""
    g = rundeck([(x0, z0), (1.140, z0), (1.140, 1.98), (x0, 1.98)], [.02, .01, .01, .10]); m = rahmen((0, y, 0), (-1, 0, 0), (0, 0, 1)); n.prisma(mat, affinity.scale(g, -1, 1, origin=(0, 0)), -.004, .004, .001, m); [(klemme(n, .352, y, z), n.quader('stange_gelb', (.05, .020, .032), (.385, y, z), .006)) for z in (z0 + .22, 1.88)]; n.zylinder('leistengrau', (1.150, y, z0), (1.150, y, 2.0), .012, n=8)
    w = [(x0 + .30, y + .006 * s, 1.32), (x0 + .30, y + .060 * s, 1.32), (x0 + .46, y + .068 * s, 1.22), (x0 + .66, y + .060 * s, .88), (x0 + .66, y + .006 * s, .88)]; _stab(n, 'stange_gelb', w, .0135, 10, [0, .03, .12, .03, 0])
def tuerzone():
    n = Netz()
    for t, (a, b) in TUER.items():                                                   # Abdeckung der Türantriebe
        q = rundeck([(1.168, 2.322), (1.168, 2.440), (.985, 2.462), (.955, 2.440), (.955, 2.345), (.975, 2.322)], [0, 0, .02, .02, .015, .01]); n.prisma('wand_oben', Polygon([(-x, z) for x, z in A(q.exterior.coords)]), a - .05 if t == 2 else a - .03, b + .05 if t == 2 else min(b, 5.55), .006, rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)) @ np.diag([1., 1., 1., 1.])) if False else n.quader_mm('wand_oben', (.955, a - .05, 2.322), (1.168, min(b + .05, 5.56), 2.450), .018)
        m = rahmen((.9545, (a + b) / 2, 2.386), (0, -1, 0), (0, 0, 1)); n.dreh('tasterrot', [(.028, 0), (.028, .010), (.022, .016), (0, .016)], mx=m, n=22); n.platte('schriftweiss', rrecht(.050, -.018, .170, .018, .004), .0012, m); n.dreh('Licht_Tuerwarnung', [(.020, 0), (.020, .009), (.012, .014), (0, .014)], n=18, mx=m @ verschiebe(-.42, 0, 0)); n.quader('leistengrau', (.003, b - a - .02, .004), (.9540, (a + b) / 2, 2.345))
    stange(n, .352, -.235, B0, 1); taster(n, .352, -.235, 1.48, -1); stange(n, .352, -1.795, B0 - .01, 1); taster(n, .352, -1.795, 1.48, -1); stange(n, .352, -1.795, B0 - .01, -1); taster(n, -.352, -1.795, 1.48, 1)
    trennscheibe(n, -.235, .400, .50, -1, 'punktglas'); trennscheibe(n, -1.795, .400, .50, 1, 'punktglas')
    # Doppelbügel in der Mitte des Einstiegs, Entwerter an der Stange vor dem Radkasten
    e = lambda x, y: float(bodenhoehe(x, y)); _stab(n, 'stange_gelb', [(1.040, 4.872, e(1.04, 4.872)), (1.030, 4.872, 1.32), (.700, 4.872, 1.36), (.720, 4.872, e(.72, 4.872))], .0175, 13, [0, .15, .15, 0]); [n.dreh('stange_gelb', [(.040, 0), (.040, .010), (.024, .018)], (x, 4.872, e(x, 4.872)), n=18) for x in (1.040, .720)]
    stange(n, .560, 3.930, B0, 1, .08); taster(n, .560, 3.930, 1.18, -1); entwerter(n, .560, 3.930 + .055, 1.47); stange(n, .352, -.235, B0, 1) if False else None
    n.quader('schildgelb', (.045, .075, .140), (1.125, 4.085, 1.50), .012); n.dreh('Licht_Haltewunsch', [(.021, 0), (.021, .008), (.014, .012), (0, .012)], (1.102, 4.085, 1.51), (-1, 0, 0), 18); return n


def entwerter(n, x, y, z):
    """Fahrscheinentwerter: graues Gehäuse, Anzeige, Einsteckschlitz."""
    m = rahmen((x, y, z), (-1, 0, 0), (0, 0, 1)) @ drehe('x', -8); n.prisma('taster', rrecht(-.050, -.105, .050, .105, .014), -.040, .040, .010, m); n.prisma('fahrerschwarz', rrecht(-.040, .020, .040, .085, .005), .039, .0412, .001, m); n.platte('bild_entwerter', rrecht(-.034, .030, .034, .076, .001), .0416, m, uv=lambda p: np.c_[(p[:, 0] + .034) / .068, (.076 - p[:, 1]) / .046]); n.prisma('dunkel', rrecht(-.036, -.040, .036, -.030, .003), .0395, .0408, 0, m); n.dreh('Licht_Tuertaster', [(.006, .040), (.005, .043), (0, .0435)], n=12, mx=m @ verschiebe(-.030, .004, 0))


# ---------------------------------------------------------------- Bildschirme: nächster Halt
SCHIRM = [(0., 3.640, 2.512), (0., -1.930, 2.512)]; SB, SH_ = .470, .262                       # Mitte der Gehäuse (Blick nach hinten), halbe Breite, Höhe
def schirm(ort_):
    """Doppelbildschirm unter der Decke, Bildfläche zeigt nach hinten: (Gehäuse, Bildfläche)."""
    n = Netz(); b = Netz(); x, y, z = ort_; m = verschiebe(x, y, z) @ drehe('x', 8) @ rahmen((0, 0, 0), (1, 0, 0), (0, 0, 1)); f = rrecht(-SB - .020, -SH_ / 2 - .022, SB + .020, SH_ / 2 + .022, .018); n.prisma('fahrerschwarz', f, -.055, 0, .008, m); n.prisma('fahrerschwarz', rrecht(-SB + .03, -SH_ / 2 + .02, SB - .03, SH_ / 2 - .02, .02), -.085, -.05, .012, m); [n.quader('leistengrau', (.05, .06, .10), (x + v * .30, y + .035, z + .155), .010) for v in (1, -1)]
    b.platte('bild_schirm', sbox(-SB, -SH_ / 2, SB, SH_ / 2), .0008, m, uv=lambda p: np.c_[(p[:, 0] + SB) / (2 * SB), (SH_ / 2 - p[:, 1]) / SH_]); return n, b, m


# ---------------------------------------------------------------- Klapprampe an Tür 2
RAMPE = dict(y=(-1.430, -.620), x=(.330, 1.176)); RZ = lambda x: B0 - (B0 - BE) * np.clip((x - .318) / (1.186 - .318), 0, 1)
RDREH = (1.182, -1.025, BE + .010); RNEIG = math.degrees(math.atan2(B0 - BE, 1.186 - .318))
def _rampenlage(): x0, x1 = RAMPE['x']; return rahmen((RDREH[0], 0, RDREH[2] - .004), (math.cos(math.radians(RNEIG)), 0, -math.sin(math.radians(RNEIG))), einheit(np.cross([math.sin(math.radians(RNEIG)), 0, math.cos(math.radians(RNEIG))], [math.cos(math.radians(RNEIG)), 0, -math.sin(math.radians(RNEIG))])))
def _streifen(n, x0, x1, y0, y1, h, m):
    """Rot-weiße Warnstreifen an beiden Längsseiten."""
    b = .032; k = max(2, int(round((x1 - x0) / .07)))
    for y, s in ((y0, 1), (y1 - b, -1)):
        for i in range(k): a, c, d = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k, .018; f = Polygon([(a + d, y), (c + d, y), (c, y + b), (a, y + b)] if s > 0 else [(a, y), (c, y), (c + d, y + b), (a + d, y + b)]).intersection(sbox(x0, y, x1, y + b)); n.platte('schriftrot' if i % 2 else 'schriftweiss', f, h, m)
def rampe_fest():
    """Mulde unter der Rampe, nur ausgeklappt zu sehen, mit Aluminiumrahmen."""
    n = Netz(); m = _rampenlage(); (y0, y1), (x0, x1) = RAMPE['y'], RAMPE['x']; L = RDREH[0] - x0; f = sbox(-L, y0, -.006, y1); n.platte('dunkel', f, .0015, m); n.prisma('alu', f.buffer(.016, join_style=2).difference(f.buffer(.001)), 0, .0065, .001, m); return n
def rampe():
    """Bewegliche Platte, eingeklappt; dreht um die Türschwelle nach außen. Koordinaten wie im Bus."""
    n = Netz(); m = _rampenlage(); (y0, y1), (x0, x1) = RAMPE['y'], RAMPE['x']; L = RDREH[0] - x0; f = sbox(-L, y0, -.006, y1); n.prisma('alu', f, .0018, .0085, .001, m); n.platte('boden', f.buffer(-.012), .0089, m, uv=lambda p: p / .8); n.prisma('alu', rrecht(-L + .05, -1.075, -L + .125, -.975, .008), .0086, .0098, .0004, m); n.prisma('dunkel', rrecht(-L + .070, -1.050, -L + .105, -1.0, .006), .0097, .0101, 0, m)
    k = m @ np.diag([1., -1., -1., 1.]) @ verschiebe(0, 0, -.0016); q = sbox(-L, -y1, -.006, -y0); n.platte('riffel', q, 0, k, uv=lambda p: p / .12); _streifen(n, -L, -.006, -y1, -y0, .0006, k); n.platte('kantengelb', sbox(-L, -y1 + .032, -L + .045, -y0 - .032), .0007, k); n.zylinder('alu', (RDREH[0], y0, RDREH[2]), (RDREH[0], y1, RDREH[2]), .006, n=10); return n


def alles():
    n = waende()
    for f in (decke, rueckwand, turm, boden, sitze, stangen, tuerzone, rampe_fest): n += f()
    for o in SCHIRM: n += schirm(o)[0]
    return n
