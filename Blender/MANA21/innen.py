"""Fahrgastraum der SÜC-Ausführung: Wände, Decke, Böden mit Podesten, 36 Sitze, gelbe Haltestangen, Stehplatz gegenüber Tür 2, Türbereiche.
Vorbild: Innenaufnahme der SÜC und Prospektbilder; liegender Motor, daher Rückbank und Heckfenster in voller Breite."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, UHK, ort, normale, halb, stueck, rand, links, u_heck, aus_heck
from netz import Netz, rrecht, kreis, rundeck, rundweg, kurve, einheit, verschiebe, drehe, streck, rahmen, polys
from aussen import FENSTER, TUER, BOGEN, BY, seite
import zeichen as Z

B0, BP, BH = .345, .600, .800                               # Fußboden: Gang, Podest hinten, letzte Stufe
IW = -.052                                                   # Innenwand hinter der Außenhaut
YI, YK = -5.80, 4.13                                         # Innenraum von der Rückwand bis zur Fahrerwand
ZW, ZDK = 2.335, 2.672                                       # Oberkante Seitenwand, Decke Mitte
wx = lambda z: float(halb(z)) + IW


# ---------------------------------------------------------------- Wände
def waende():
    n = Netz(); tl = {s: ([sbox(a - .075, 0, b + .075, 3) for a, b in TUER.values()] if s == 'r' else []) for s in 'rl'}
    for s in 'rl':
        U = lambda y: float(y) if s == 'r' else float(links(y)); y1 = 4.155 if s == 'r' else 4.05; fl = unary_union([seite(a, b, z, ZW, s) for a, b, z in ((-5.62, -4.10, BH - .02), (-4.12, -1.80, BP - .02), (-1.84, y1, B0 - .015))]); fe = [seite(a - .004, c + .004, z0 - .004, z1 + .004, s, r) for a, c, z0, z1, r in FENSTER[s] if c < y1 + .1]
        innen = fl.difference(unary_union(fe + tl[s])); sill = lambda y: 1.47 if y < -1.72 else 1.262; zl = [(-5.62, 1.478), (-1.715, 1.478), (-1.715, 1.262), (y1, 1.262)]; g = Polygon([(U(y), z) for y, z in zl] + [(U(y1), 0), (U(-5.62), 0)]); n += stueck('wand_unten', innen.intersection(g), IW).umgedreht(); n += stueck('wand_oben', innen.difference(g), IW).umgedreht()
        # Fensterlaibung: schwarzes Gummi, dann grauer Rahmen
        for f in fe: n += rand('gummi', f, [(.006, -.022), (.006, -.040)], .06); n += rand('wand_oben', f, [(.006, -.040), (-.002, -.052)], .06); n += stueck('gummi', f.difference(f.buffer(-.016)), -.024).umgedreht()
        # Aluschiene unter den Fenstern und am Dachkanal, Heizkanal am Boden
        for a, b, z in ((-5.60, -1.86 if s == 'r' else -1.715, 1.462), (-.24 if s == 'r' else -1.715, y1, 1.246)): f = seite(a, b, z, z + .026, s, .004); n += _platte_innen('alu', f, .010)
        n += _platte_innen('alu', seite(-5.6, y1, ZW - .026, ZW - .004, s, .003), .016)
        for a, b in (((-.20, 1.95), (1.98, 2.68)) if s == 'r' else ((-1.80, .40), (.45, 2.68))): v = 1 if s == 'r' else -1; x = wx(.45); n.quader_mm('wand_oben', (min(v * x, v * (x - .085)), a, B0), (max(v * x, v * (x - .085)), b, B0 + .165), .012); n.quader_mm('dunkel', (min(v * (x - .012), v * (x - .070)), a + .04, B0 + .160), (max(v * (x - .012), v * (x - .070)), b - .04, B0 + .1665))
    return n


def _platte_innen(mat, f, d):
    """Aufgesetzte Leiste auf der Innenwand (steht d in den Raum)."""
    n = stueck(mat, f, IW - d).umgedreht(); n += rand(mat, f, [(0, IW), (0, IW - d)], .06); return n


# ---------------------------------------------------------------- Decke mit seitlichen Luftkanälen
QS = [(1.143, 2.330), (1.128, 2.352), (1.080, 2.366), (.805, 2.598), (.790, 2.612), (.768, 2.622), (.640, 2.651), (.600, 2.657), (.300, 2.668), (0, ZDK)]
def decke():
    n = Netz(); q = [(x, z) for x, z in QS] + [(-x, z) for x, z in QS[-2::-1]]; y = np.linspace(YI, YK, 12); P = np.array([[(x, yy, z) for x, z in q] for yy in y]); n.flaeche('decke', P, nach=(0, 0, -1), winkel=25)
    for v in (1, -1):
        t = einheit(A([.640 - .768, 0, 2.651 - 2.622])); no = A([-t[2] * -1, 0, 0]);
        for yy in (-4.95, -3.55, -2.15, -.75, .65, 2.05, 3.35):                    # Leuchtbänder
            m = rahmen((v * .704, yy, 2.6365), (0, -v, 0), (v * -.975, 0, .222)); n.prisma('alu', rrecht(-.60, -.052, .60, .052, .012), 0, .008, .003, m); n.prisma('Licht_Innen', rrecht(-.575, -.036, .575, .036, .012), .004, .016, .006, m)
        for yy in (-4.2, -2.8, -1.4, 0, 1.4, 2.8):                                   # Luftschlitze im Kanal
            m = rahmen((v * .945, yy, 2.480), (0, -v, 0), einheit(A([v * -(1.080 - .805), 0, .232])))
            for i in range(4):
                for j in range(9): n.platte('dunkel', rrecht(-.27 + j * .062, -.042 + i * .026, -.232 + j * .062, -.032 + i * .026, .004, 2), .0012, m)
        m = rahmen((v * .945, 0, 2.480), (0, -v, 0), einheit(A([v * -(1.080 - .805), 0, .232])))
        for yy in (-3.50, -.70, 1.98): n.platte('dunkel', sbox(-v * yy - .0015, -.176, -v * yy + .0015, .176), .0010, m)
    for y0, y1 in ((3.061, 3.987), (-3.041, -2.115)):                                  # Dachluken von innen
        f = rrecht(-.41, y0, .41, y1, .06); m = np.diag([1., -1., -1., 1.]); m[2, 3] = 2.664; g = affinity.scale(f, 1, -1, origin=(0, 0)); n.prisma('wand_oben', g, -.012, .022, .008, m); n.prisma('decke', g.buffer(-.07, join_style=1), .02, .012, 0, m) if False else n.platte('decke', g.buffer(-.055, join_style=1), .0235, m); n.quader('tasterrot', (.20, .024, .018), (0, y0 + .10, 2.632), .006); [n.quader('dunkel', (.012, .02, .02), (x, y0 + .10, 2.640)) for x in (-.09, .09)]
    # Querfugen der Deckenplatten
    for yy in (-4.25, -1.45, 1.35): n.quader('dunkel', (1.18, .003, .004), (0, yy, 2.6655))
    return n


# ---------------------------------------------------------------- Rückwand
def rueckwand():
    n = Netz(); m = rahmen((0, YI, 0), (-1, 0, 0), (0, 0, 1)); q = Polygon([(x, z) for x, z in QS] + [(-x, z) for x, z in QS[-2::-1]] + [(-1.16, 2.05), (1.16, 2.05)]).buffer(.002); fen = rundeck([(-1.02, 1.80), (1.02, 1.80), (.985, 2.352), (-.985, 2.352)], [.06, .06, .10, .10]); n.platte('decke', q.difference(fen), 0, m)
    # Fensterlaibung bis zur Heckscheibe, Blende mit MAN und Löwe
    c = H.dicht(np.r_[A(fen.exterior.coords)], .08); P = np.array([[(-x, y, z) for x, z in c] for y in (YI, -5.895)]); n.flaeche('wand_oben', P, nach=None, winkel=40); bl = affinity.scale(Polygon([(-.98, 0), (.98, 0), (.90, .20), (.70, .262), (.35, .287), (0, .293), (-.35, .287), (-.70, .262), (-.90, .20)]), 1, 1); n.prisma('wand_oben', affinity.translate(bl, 0, 2.362).buffer(.012).buffer(-.012), 0, .020, .008, m)
    n.prisma('schriftgrau', affinity.translate(Z.man(.30, .050), 0, 2.505), .019, .026, .003, m); [n.prisma('schriftgrau', affinity.translate(g, 0, 2.460), .019, .024, .002, m) for g in Z.loewe(.075, .046)]
    n.quader('dunkel', (.23, .09, .055), (0, YI + .045, 2.350), .015); n.dreh('dunkel', [(.018, 0), (.018, .012), (.012, .016), (0, .013)], (0, YI + .085, 2.335), (0, .9, -.45), 16)
    # Wand unter dem Heckfenster hinter der Rückbank, seitliche Eckverkleidung
    n.platte('wand_oben', sbox(-1.17, 1.10, 1.17, 2.06).difference(fen), .001, m)
    return n


# ---------------------------------------------------------------- Boden, Podeste, Radkästen
def boden():
    n = Netz(); inn = lambda z: wx(z) - .001; X = 1.196; uv = lambda P, N: np.c_[P[:, 0] + P[:, 1] * 0, P[:, 1]] / .8
    vorn = [ort(u, .5, -.06)[:2] for u in np.linspace(H.U1, H.U4, 40)]; gang = Polygon([(X, -1.97), (X, 5.58)] + [tuple(p) for p in vorn] + [(-X, 5.58), (-X, -1.97)]).buffer(0)
    frei = [sbox(min(v * .625, v * 1.3), 2.715, max(v * .625, v * 1.3), 3.875) for v in (1, -1)] + [sbox(-.335, -3, .335, -1.82)]; pod = [Polygon([(v * 1.196, -3.47), (v * .335, -3.47), (v * .335, -1.96)] + [(v * (.335 + .14 * (1 - math.cos(w))), -1.96 + .14 * math.sin(w)) for w in np.linspace(.2, math.pi / 2, 8)] + [(v * 1.196, -1.82)]).buffer(0) for v in (1, -1)]; podh = [p.buffer(-.004) for p in pod]
    g1 = gang.difference(unary_union(frei + podh)); n.platte('boden', g1, B0); n.dazu(np.array([[-.335, -2.02, B0], [.335, -2.02, B0], [.335, -3.46, B0 + .045], [-.335, -3.46, B0 + .045], [.335, -1.82, B0], [-.335, -1.82, B0]]), [(1, 0, 3), (1, 3, 2), (4, 5, 0), (4, 0, 1)], 'boden')
    # Podeste neben dem Gang hinten mit gerundeter Vorderkante, dann zwei Stufen quer
    for v in (1, -1):
        p = pod[0 if v > 0 else 1]; n.prisma('podest', p, B0 - .01, BP - .012, 0); n.prisma('boden', p, BP - .012, BP, .006); n.prisma('kantenleiste', p.difference(p.buffer(-.022)).intersection(sbox(-.60, -3.46, .60, -1.80)), BP - .008, BP + .0035, .002)
    f2 = sbox(-1.196, -4.12, 1.196, -3.46); f3 = Polygon([(-1.196, -5.60), (-1.10, -5.84), (1.10, -5.84), (1.196, -5.60), (1.196, -4.12), (-1.196, -4.12)]); n.platte('boden', f2, BP); n.platte('boden', f3, BH)
    for y, a, b, br in ((-3.46, B0 + .04, BP, .335), (-4.12, BP, BH, 1.196)): n.platte('podest', sbox(-br, a, br, b), 0, rahmen((0, y, 0), (-1, 0, 0), (0, 0, 1))); n.quader_mm('kantengelb', (-min(br, .335), y - .045, b - .002), (min(br, .335), y + .003, b + .0035), .0015)
    # Radkästen: vorn als Kasten mit Ablage, hinten unter den Sitzen
    for v in (1, -1):
        for yv, h, x0 in ((BY['v'], 1.095, .630), (BY['h'], 1.072, .515)):
            pr = Polygon([(yv - .575, B0 - .02), (yv - .575, .72), (yv - .52, .90), (yv - .42, 1.02), (yv - .28, h), (yv + .28, h), (yv + .42, 1.02), (yv + .52, .90), (yv + .575, .72), (yv + .575, B0 - .02)]) if yv < 0 else rundeck([(yv - .580, B0 - .02), (yv - .580, h), (yv + .580, h), (yv + .580, B0 - .02)], [0, .06, .06, 0]); m = rahmen((v * .5 * (x0 + 1.196), 0, 0), (0, v, 0), (0, 0, 1)); g = affinity.scale(pr, v, 1, origin=(0, 0)); n.prisma('podest', g, -.5 * (1.196 - x0), .5 * (1.196 - x0), .018, m, stufen=3)
    for v in (1, -1):                                                                 # Ablage auf dem vorderen Radkasten mit Bügel
        n.quader('boden', (.52, 1.02, .012), (v * .915, BY['v'], 1.100), .004); w = [(v * .665, BY['v'] - .52, 1.095), (v * .665, BY['v'] - .52, 1.250), (v * .665, BY['v'] + .52, 1.250), (v * .665, BY['v'] + .52, 1.095)]; n.rohr('stange_gelb', rundweg(w, [0, .06, .06, 0], 6), .0145, 12)
    n.uv(uv, ['boden']); return n


# ---------------------------------------------------------------- Sitze: Schalensitz mit Polster und schwarzem Griffbügel
def sitz(lehne=.60, griff=True):
    """Ein Sitz: Sitzfläche oben bei z = 0, Blick nach +y, Mitte des Polsters im Ursprung."""
    n = Netz(); ly = -.205; nei = 11; m = verschiebe(0, ly, .035) @ drehe('x', nei)
    q = Netz(); f = rrecht(-.205, -.20, .205, .205, .045); hx = lambda x, y: -.010 + .016 * np.cos(np.clip(x / .205, -1, 1) * math.pi) * -1 * .5 - .030 * np.clip((y - .09) / .115, 0, 1) ** 2; from_netz = __import__('netz').kissen; q += from_netz('sitzstoff', f, hx, .0, -.050, .022, .06, 3); q.prisma('sitzschale', f.buffer(.010), -.092, -.045, .012, unten=True)
    lf = rundeck([(-.205, .030), (.205, .030), (.205, lehne), (-.205, lehne)], [.02, .02, .075, .075]); hy = lambda x, y: .010 * (1 - np.cos(np.clip(x / .205, -1, 1) * math.pi)) * .8 - .006 * np.cos((y - .25) * 6); r = from_netz('sitzstoff', lf, hy, .038, .004, .018, .07, 3); mr = m @ rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)); n += q; n.anhang(r, mr); n.prisma('sitzschale', lf.buffer(.012), -.022, .010, .010, mr)
    if griff: w = [(-.200, -.008, lehne - .20), (-.200, -.010, lehne + .075), (.200, -.010, lehne + .075), (.200, -.008, lehne - .20)]; n.zug('griffschwarz', rund_(.016, .011), rundweg(w, [0, .065, .065, 0], 6), oben=(0, 1, 0), mx=m); [n.quader('griffschwarz', (.030, .035, .10), (v * .203, -.002, lehne - .17), .010, m) for v in (1, -1)]
    n.quader('sitzschale', (.30, .10, .12), (0, -.19, -.035), .02); return n.uv(lambda P, N: np.where(np.abs(N[:, 2:3]) > .6, P[:, :2], P[:, [0, 2]]) / .62 + [.31, .17], ['sitzstoff'])


def klappsitz():
    """Klappsitz an der Seitenwand, Blick zum Gang (+x), Wand bei x = 0."""
    n = Netz(); k = __import__('netz').kissen; h = lambda x, y: 0 * x; f = rrecht(-.19, -.17, .19, .17, .05); m = verschiebe(.235, 0, 0) @ drehe('z', -90); n.anhang(k('sitzstoff', f, h, 0, -.040, .018, .07, 3), m); n.prisma('sitzschale', f.buffer(.008), -.062, -.036, .010, m)
    b = rrecht(-.19, .10, .19, .50, .05); mb = rahmen((.012, 0, 0), (0, 1, 0), (0, 0, 1)); n.anhang(k('sitzstoff', b, h, .040, .006, .018, .07, 3), mb); n.prisma('sitzschale', b.buffer(.008), -.010, .012, .008, mb); [n.quader('stahl', (.10, .024, .075), (.055, v * .15, -.045), .008) for v in (1, -1)]; return n.uv(lambda P, N: np.where(np.abs(N[:, 2:3]) > .6, P[:, :2], P[:, 1:]) / .62 + .4, ['sitzstoff'])


def rund_(a, b, n=10): return [(a * math.cos(w), b * math.sin(w)) for w in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
# (Mitte des Doppelsitzes |x|, y, Sitzhöhe, Blick vorwärts, Seiten)
REIHEN = [(.748, 2.425, B0 + .455, False, 'rl'), (.748, 1.440, B0 + .455, True, 'rl'), (.748, .715, B0 + .455, True, 'rl'), (.748, -.010, B0 + .455, True, 'r'),
          (.748, -2.225, BP + .490, True, 'rl'), (.748, -2.930, BP + .490, False, 'rl'), (.748, -3.860, BP + .455, True, 'rl'), (.748, -4.590, BH + .455, True, 'rl')]
def sitze():
    n = Netz(); s = sitz(); z = 0
    for x, y, h, vor, seiten in REIHEN:
        for q in seiten:
            v = 1 if q == 'r' else -1
            for d in (-.226, .226): n.anhang(s, verschiebe(v * x + d, y, h) @ (np.eye(4) if vor else drehe('z', 180))); z += 1
            e = -1 if vor else 1; n.quader_mm('stahl', (min(v * 1.19, v * .36), y - .13, h - .125), (max(v * 1.19, v * .36), y - .08, h - .088), .008); n.quader_mm('stahl', (min(v * 1.19, v * .36), y + .08, h - .125), (max(v * 1.19, v * .36), y + .13, h - .088), .008)
            if h - B0 < .46: n.quader_mm('stahl', (min(v * .50, v * .56), y - .14, B0), (max(v * .50, v * .56), y + .14, h - .10), .012) if False else None
    bank = sitz(.62, False)
    for i in range(5): n.anhang(bank, verschiebe((i - 2) * .452, -5.485, BH + .455)); z += 1
    n.quader_mm('podest', (-1.19, -5.80, BH), (1.19, -5.36, BH + .36), .01)
    # Klappsitz an der Stehfläche
    n.anhang(klappsitz(), verschiebe(-wx(.9), -1.42, B0 + .455)); z += 1; assert z == 36, z; return n


# ---------------------------------------------------------------- gelbe Haltestangen
def stange(n, x, y, z0, v, oben=2.52, r=.0165):
    """Senkrechte Stange am Gang, die sich oben zum Dachkanal hin neigt."""
    n.rohr('stange_gelb', rundweg([(v * x, y, z0), (v * x, y, 2.02), (v * (x + .055), y, 2.26), (v * .690, y, oben + .10)], [0, .22, .30, 0], 7), r, 12); n.dreh('stange_gelb', [(.036, 0), (.036, .010), (.022, .018)], (v * x, y, z0), (0, 0, 1), 16)


def taster(n, x, y, z, v):
    """Haltewunschtaster: graue Halbscheibe mit rotem Knopf, sitzt an der Stange zum Gang hin."""
    f = Polygon([(0, -.075), (0, .075)] + [(.045 * math.sin(w), .075 * math.cos(w)) for w in np.linspace(0, math.pi, 16)][1:-1]); m = rahmen((x, y + .020, z), (-v, 0, 0), (0, 0, 1)); n.prisma('taster', f if True else f, -.040, .0, .008, m); n.dreh('Licht_Haltewunsch', [(.017, 0), (.017, .005), (.010, .008), (0, .008)], A([x - v * .018, y + .020, z]), (0, 1, 0), 18)


def klemme(n, x, y, z): n.quader('stange_gelb', (.050, .044, .050), (x, y, z), .018, seg=3)


def stangen():
    n = Netz(); xg = .345
    # am Gang hinter jeder Sitzreihe
    for v, ys in ((1, ((2.66, B0 + .46), (1.215, B0), (.49, B0 + .46), (-1.80, B0), (-2.577, BP), (-4.095, BP), (-4.83, BH))), (-1, ((2.66, B0 + .46), (1.215, B0), (.475, B0), (-1.80, B0), (-2.577, BP), (-4.095, BP), (-4.83, BH)))):
        for i, (y, z) in enumerate(ys): stange(n, xg, y, z, v); n.quader('stange_gelb', (.085, .036, .036), (v * (xg + .030), y, z + .012), .010) if z in (B0 + .46,) else None; taster(n, v * xg, y, z + 1.12 if z < BP else z + .95, v) if i % 2 == 0 or i == 3 else None
    stange(n, .345, -.290, B0, 1); taster(n, .345, -.290, B0 + 1.13, 1)
    # Deckenrohre mit Schlaufen
    for v in (1, -1):
        y0, y1 = (-4.80, 3.95) if v > 0 else (-4.80, 3.95); n.rohr('stange_gelb', [(v * .560, y0, 2.405), (v * .560, y1, 2.405)], .0165, 12)
        for y in (-4.80, -4.095, -2.577, -1.80, -.29 if v > 0 else .475, 1.215, 2.66, 3.95): n.rohr('stange_gelb', [(v * .560, y, 2.405), (v * .615, y, 2.50), (v * .655, y, 2.645)], .0145, 10); klemme(n, v * .560, y, 2.405)
        for y in ((-1.40, -1.05, -.70, .18, .85, 2.0, 3.2, 3.55) if v > 0 else (-1.50, -1.15, -.80, -.45, -.10, .20, .85, 2.0, 3.2, 3.55)): schlaufe(n, v * .560, y, 2.405)
    # Stehplatz gegenüber Tür 2: Anlehnstange mit schwarzem Polster, Rollstuhl-Rückenlehne, Handlauf am Fenster
    y = .335; n.rohr('stange_gelb', [(-.345, y + .14, B0 + .72), (-.345, y, B0 + .72), (-1.17, y, B0 + .72)], .0165, 12) if False else None
    n.rohr('stange_gelb', [(-.345, .475, 1.105), (-1.165, .475, 1.105)], .0165, 12); n.rohr('gummi', [(-.42, .475, 1.105), (-1.12, .475, 1.105)], .031, 14); n.rohr('stange_gelb', [(-.345, .475, .800), (-1.165, .475, .800)], .0165, 12); [klemme(n, x, .475, z) for x, z in ((-.345, 1.105), (-1.165, 1.105), (-.345, .800))]
    n.rohr('stange_gelb', rundweg([(-.62, .475, .80), (-.62, .475, 1.36), (-.62, .33, 1.36), (-.62, .30, .62)], [0, .07, .07, 0], 6), .0165, 12)
    f = rundeck([(-.165, 0), (.165, 0), (.165, .92), (-.165, .92)], [.05, .05, .15, .15]); m = rahmen((-.88, .335, .72), (-1, 0, 0), (0, 0, 1)) ; k = __import__('netz').kissen; h = lambda x, yy: 0 * x
    b = k('sitzstoff', f, h, .035, 0, .020, .07, 3); n.anhang(b.kopie(), m); n.anhang(b.kopie(), rahmen((-.88, .335, .72), (1, 0, 0), (0, 0, 1)) @ np.eye(4)); n.uv(lambda P, N: P[:, [0, 2]] / .62, ['sitzstoff']); n.rohr('stange_gelb', [(-.88, .335, B0), (-.88, .335, .74)], .0165, 12)
    xw = -wx(1.1) + .055; n.rohr('stange_gelb', rundweg([(xw - .05, .20, 1.13), (xw, .20, 1.13), (xw, -1.38, 1.13), (xw - .05, -1.38, 1.13)], [0, .05, .05, 0], 5), .0165, 12); n.rohr('stange_gelb', rundweg([(xw - .05, .20, .86), (xw, .20, .86), (xw, -1.38, .86), (xw - .05, -1.38, .86)], [0, .05, .05, 0], 5), .0145, 12); n.prisma('schildblau', rrecht(-.06, -.06, .06, .06, .012), 0, .012, .003, rahmen((-wx(1.0) + .001, -.30, .99), (0, 1, 0), (0, 0, 1)) @ np.eye(4)); n.dreh('Licht_Haltewunsch', [(.026, .010), (.026, .017), (.018, .021), (0, .021)], (-wx(1.0) + .001, -.30, .99), (1, 0, 0), 20)
    return n


def schlaufe(n, x, y, z):
    n.quader('griffschwarz', (.040, .036, .034), (x, y, z - .012), .010); w = [(x, y - .012, z - .03), (x, y - .050, z - .17), (x, y - .045, z - .235), (x, y, z - .262), (x, y + .045, z - .235), (x, y + .050, z - .17), (x, y + .012, z - .03)]; n.zug('schlaufe', rund_(.0085, .0055, 8), kurve(w, 3), oben=(1, 0, 0))


# ---------------------------------------------------------------- Türbereiche innen: Antriebskästen, Trennscheiben, Notentriegelung
def tuerzone():
    n = Netz()
    for t, (a, b) in TUER.items():
        n.quader_mm('wand_oben', (.905, a - .07, 2.236), (1.150, b + (.07 if t == 2 else .02), 2.420), .022); n.quader_mm('dunkel', (.915, a - .06, 2.232), (1.15, b + .06 if t == 2 else b, 2.238)); n.quader_mm('alu', (.9035, a - .02, 2.300), (.9055, b - .0, 2.304)); m = rahmen((.9045, (a + b) / 2, 2.345), (0, 1, 0) if False else (0, -1, 0), (0, 0, 1)); n.dreh('tasterrot', [(.030, 0), (.030, .012), (.024, .018), (0, .018)], mx=m, n=24); n.prisma('schriftweiss', rrecht(.05, -.02, .19, .02, .004), 0, .0015, 0, m); n.dreh('Licht_Tuerwarnung', [(.022, 0), (.022, .010), (.014, .016), (0, .016)], (.9045, a + .16, 2.345), (-1, 0, 0), 20); n.quader('Licht_Haltewunsch', (.006, .16, .045), (.9035, b - .22, 2.345), .004)
    # Trennscheiben an den Türen: Acryl zwischen Gangstange und Wand, heller Griffbügel
    for y, x0, z0, s in ((-.290, .395, B0 + .10, 1), (-1.800, .395, B0 + .10, -1), (4.055, .66, 1.12, -1)):
        if y > 4: continue
        g = rundeck([(x0, z0), (1.135, z0), (1.135, 1.98), (x0, 1.98)], [.03, .01, .01, .12]); m = rahmen((0, y, 0), (-1, 0, 0), (0, 0, 1)); gg = affinity.scale(g, -1, 1, origin=(0, 0)); n.prisma('acryl', gg, -.004, .004, .001, m); [klemme(n, .345, y, z) for z in (.75, 1.35, 1.90)]; [n.quader('stange_gelb', (.05, .022, .034), (.385, y, z), .006) for z in (.75, 1.35, 1.90)]
        n.rohr('chrom', rundweg([(x0 + .06, y + .008 * -s, .96), (x0 + .06, y - .045 * s * -1 * -1, .96), (x0 + .035, y - .045 * s, 1.40), (x0 + .10, y - .045 * s, 1.72), (x0 + .10, y, 1.72)], [0, .03, .25, .03, 0], 6), .008, 10)
    # Haltebügel in der Mitte der vorderen Tür, Rohr zwischen Tür und Frontscheibe
    n.rohr('stange_gelb', rundweg([(1.02, 4.905, B0), (.98, 4.905, 1.24), (.50, 4.905, 1.20), (.42, 4.905, B0)], [0, .16, .16, 0], 8), .0175, 14); n.rohr('stange_gelb', rundweg([(1.10, 5.62, .62), (1.02, 5.60, 1.32), (.62, 5.62, 1.32), (.50, 5.66, .95)], [0, .14, .14, 0], 8), .0165, 12)
    # Entwerter an der Stange hinter Tür 1
    stange(n, .565, 4.06, B0, 1); n.quader('taster', (.096, .075, .165), (.565, 4.012, 1.42), .012); n.quader('fahrerschwarz', (.080, .006, .060), (.565, 3.973, 1.455), .004); n.quader('dunkel', (.062, .008, .007), (.565, 3.972, 1.385)); n.quader('Licht_Taste_gruen', (.018, .004, .008), (.565, 3.969, 1.465), .002)
    # gelber Haltewunschkasten am vorderen Türpfosten, Deckenleuchte über dem Einstieg
    n.quader('stange_gelb', (.05, .075, .15), (1.085, 4.13, 1.48), .012); n.dreh('Licht_Haltewunsch', [(.021, 0), (.021, .008), (.014, .013), (0, .013)], (1.059, 4.13, 1.49), (-1, 0, 0), 20); n.dreh('alu', [(.062, 0), (.058, .008), (.046, .010)], (.42, 4.90, 2.6655), (0, 0, -1), 28); n.dreh('Licht_Innen', [(.045, .004), (.040, .009), (0, .011)], (.42, 4.90, 2.6655), (0, 0, -1), 28); return n


# ---------------------------------------------------------------- Klapprampe an Tür 2
RAMPE = dict(y=(-1.415, -.610), x=(.290, 1.186), dreh=(1.190, -1.0125, B0 + .0065))
def _rand_rotweiss(n, x0, x1, y0, y1, h, m=None):
    """Rot-weiße Streifen an beiden Längsseiten einer Platte."""
    b = .034; k = max(2, int(round((x1 - x0) / .062)))
    for y, s in ((y0, 1), (y1 - b, -1)):
        for i in range(k): a, c = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k; d = .018; f = Polygon([(a + d, y), (c + d, y), (c, y + b), (a, y + b)] if s > 0 else [(a, y), (c, y), (c + d, y + b), (a + d, y + b)]).intersection(sbox(x0, y, x1, y + b)); n.platte('schriftrot' if i % 2 else 'schriftweiss', f, h, m)


def rampe_fest():
    """Mulde unter der Rampe: schwarze Riffelfläche mit Warnrand, nur bei ausgeklappter Rampe zu sehen."""
    n = Netz(); (y0, y1), (x0, x1) = RAMPE['y'], RAMPE['x']; n.platte('dunkel', sbox(x0, y0, x1, y1), B0 + .0012); _rand_rotweiss(n, x0, x1, y0, y1, B0 + .0018); return n


def rampe():
    """Bewegliche Platte, eingeklappt im Türraum; Drehpunkt an der Türschwelle, dreht um die Längsachse nach außen."""
    n = Netz(); (y0, y1), (x0, x1) = RAMPE['y'], RAMPE['x']; f = sbox(x0, y0, x1, y1); n.prisma('alu', f, B0 + .0025, B0 + .0105, .001); n.platte('boden', f.buffer(-.012), B0 + .0109, uv=lambda p: p / .8); n.prisma('dunkel', rrecht(x0 + .05, -1.06, x0 + .075, -.965, .01), B0 + .0105, B0 + .0118, 0)
    m = rahmen((0, 0, B0 + .0022), (1, 0, 0), (0, -1, 0)); g = affinity.scale(f, 1, -1, origin=(0, 0)); n.platte('dunkel', g, 0, m); _rand_rotweiss(n, x0, x1, -y1, -y0, .0006, m); n.platte('kantengelb', sbox(x0, -y1 + .034, x0 + .045, -y0 - .034), .0006, m); n.platte('grauchrom', rrecht(x0 + .30, 1.05, x0 + .39, 1.10, .004), .0007, m); n.zylinder('alu', (RAMPE['dreh'][0], y0, B0 + .0065), (RAMPE['dreh'][0], y1, B0 + .0065), .006, n=10); return n


def alles():
    n = waende()
    for f in (decke, rueckwand, boden, sitze, stangen, tuerzone, rampe_fest): n += f()
    return n
