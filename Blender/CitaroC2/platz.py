"""Fahrerplatz des Citaro C2 rund um das Armaturenbrett: Podest, Kabinentür mit Kasse, Trennwand, Vorderteil mit Ablage, Seitenkonsole, Sitz, Dachkonsole,
Pedale, Bordrechner, Fahrscheindrucker, Mikrofon, Innenspiegel und Türmonitor. Lage der Teile aus drei Innenfotos und einem Außenfoto gemessen."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, ort, stueck, rand, links
from netz import Netz, rrecht, kreis, rund, rundeck, rundweg, kurve, rahmen, verschiebe, drehe, einheit, kissen
import weich as W
import zeichen as Z
import lenkrad as LK, pult as PU, tafeln as TA
from aussen import fahrerfenster, eckglas, klarglas, seite, seit, vorn, TUER
from anbau import AUGE, spiegelwinkel
from innen import B0, IW, bodenhoehe, YK
from merk import gemerkt

BF, XF = .620, LK.LR[0]                                                         # Boden der Kabine, Mitte des Fahrers
T0, T1 = A([-.265, 4.715]), A([.092, 5.425])                                    # Kabinentür: Scharnier und vordere Kante (Außenseite)
W0 = A([-.505, 4.200])                                                          # Trennwand hinter der Tür bis zur Rückwand
ET, EW = einheit(T1 - T0), einheit(T0 - W0); LT, LW = float(np.hypot(*(T1 - T0))), float(np.hypot(*(T0 - W0)))
def wand(p, e): return rahmen((*p, 0), (*e, 0), (0, 0, 1))                      # x entlang, y = Höhe, z zum Fahrgast
TM, WM = wand(T0, ET), wand(W0, EW)
def st(x, y, p=T0, e=ET): x, y = np.asarray(x) - p[0], np.asarray(y) - p[1]; return x * e[0] + y * e[1], x * -e[1] + y * e[0]      # entlang der Tür, nach innen
def punkt(s, t, p=T0, e=ET): return p + e * s + A([-e[1], e[0]]) * t
S_ = lambda a, b, x: H.stufe(a, b, x)
def nz(f, lo, hi, h, ziel, mat): return W.netzhaut(f, lo, hi, h, ziel, mat)
EBEN = np.eye(4)
SCHNITT = '../CitaroC2/platz'


# ---------------------------------------------------------------- Boden und Podest
VORN = [(.205, 5.655), (1.172, 5.655)]                                           # Rückseite des Vorderteils am Einstieg
def boden():
    n = Netz(); k = [(-1.215, YK), (-.530, YK), tuple(W0), tuple(T0), tuple(T1), (.100, 5.440), VORN[0]]; f = Polygon(k + [(.205, 5.86), (-1.00, 5.86), (-1.215, 5.60)]); n.platte('boden', f, BF, uv=lambda p: p / .8)
    # Stufe zum Fahrgastraum, Kantenleiste, Lüftungsschlitze unter der Tür
    for a, b in zip(k[:-1], k[1:]):
        a, b = A(a), A(b); L = np.hypot(*(b - a)); m = wand(a, einheit(b - a)); q = [(0, 0), (L / 2, 0), (L, 0)]; z = [float(bodenhoehe(*(a + einheit(b - a) * s))) - .012 for s, _ in q]; n.platte('podest', Polygon([(q[0][0], z[0]), (q[1][0], z[1]), (q[2][0], z[2]), (L, BF + .001), (0, BF + .001)]), 0, m, uv=lambda p: p / .8)
    for a, b in ((A(k[1]), W0), (W0, T0)): e = einheit(b - a); L = np.hypot(*(b - a)); n.quader('alu', (L + .012, .034, .030), (L / 2, BF - .008, .0045), .004, wand(a, e)); n.quader('schriftweiss', (L, .006, .0305), (L / 2, BF - .024, .0045), 0, wand(a, e))
    for s in (.34, .49):
        n.prisma('griffschwarz', rrecht(s - .055, .440, s + .055, .575, .006), -.001, .0035, .0015, TM); [n.platte('dunkel', rrecht(s - .040 + i * .016 - .0042, .455, s - .040 + i * .016 + .0042, .560, .003), .0037, TM) for i in range(6)]
    return n


# ---------------------------------------------------------------- Trennwand, Rückwand, Scharnier
def _wandhoehe(s): return 1.455 - .305 * S_(.02, .42, s)
@gemerkt(SCHNITT)
def _wandkoerper():
    """Grauer Körper der Trennwand: hinten hoch, zum Scharnier hin als Sattel auslaufend, unten über dem Podest."""
    P = [punkt(s, t, W0, EW) for s, t in ((-.060, -.004), (.20, .012), (LW - .012, .004), (LW - .004, .010), (LW - .010, .150), (LW - .16, .140), (LW - .28, .075), (-.060, .075))]; u = W.vieleck(A(rundeck([tuple(q) for q in P], [.004, .2, .03, .01, .035, .04, .08, .004], 5).exterior.coords)[:-1])
    k = W.ziehe(u, EBEN, BF + .004, 1.60, .006); oben = lambda x, y, z: (z - _wandhoehe(st(x, y, W0, EW)[0])) * .86; return nz(W.schnitt(.030, k, oben), (-.66, 4.12, .60), (-.22, 4.86, 1.49), .0055, 5200, 'kabine')


PFOSTEN = [(-.010, .055, BF + .01), (-.010, .055, 1.86), (-.030, .055, 2.04), (-.120, .055, 2.165), (-.270, .055, 2.235), (-LW - .010, .055, 2.262)]          # entlang der Trennwand vom Scharnier nach hinten, nach innen, Höhe
def trennwand():
    n = _wandkoerper().kopie(); w = [(*punkt(LW + s, t, W0, EW), z) for s, t, z in PFOSTEN]; w = A(rundweg(w, [0, .30, .25, .30, .50, 0], 8)); d = einheit(np.gradient(w, axis=0)); n.zug('fahrerschwarz', [(-.021, -.016), (.021, -.016), (.021, .016), (-.021, .016)], w, oben=(-EW[1], EW[0], 0), winkel=40)
    # dunkle Scheibe im schwarzen Rahmen
    q = [st(x, y, W0, EW)[0] for x, y, _ in w]; oben = [(float(s), float(z)) for s, z in zip(q, w[:, 2]) if z > 1.0]; s = np.linspace(LW - .010, -.01, 14); unten = [(float(a), float(_wandhoehe(a)) - .03) for a in s[::-1]]; g = Polygon(unten + oben).buffer(0); m = WM @ verschiebe(0, 0, -.055)
    n.prisma('glas_dunkel', g.buffer(-.004), -.003, .003, 0, m); rah = g.difference(g.buffer(-.020)).intersection(sbox(-1, 0, LW - .02, 3)); n.prisma('fahrerschwarz', rah, -.006, .006, .001, m); hin = sbox(-.022, 1.36, .030, 2.26); n.prisma('fahrerschwarz', hin, -.010, .010, .002, m)
    for z in (1.42, 1.72, 2.02): n.dreh('chrom', [(.0085, 0), (.0085, .003), (.006, .005), (0, .005)], (.012, z, .0105), (0, 0, 1), 14, mx=m)
    # Scharnier der Tür mit Schließarm
    o = A([*punkt(-.035, -.012), 0]); n.dreh('leistengrau', [(.038, 1.150), (.038, 1.176), (.027, 1.184), (.027, 1.318), (.038, 1.326), (.038, 1.352), (.030, 1.360), (.014, 1.360), (.014, 1.366), (0, 1.366)], o, n=26); n.quader('leistengrau', (.070, .050, .030), (.0, .05, 1.165), .008, verschiebe(*o) @ drehe('z', -25)); n.quader('leistengrau', (.070, .050, .030), (.0, .05, 1.338), .008, verschiebe(*o) @ drehe('z', -25))
    b = A([*punkt(LW - .46, -.050, W0, EW), 1.205]); a = o + [0, 0, 1.235]; n.rohr('griffschwarz', [a, a * .7 + b * .3, b], .0105, 12); n.quader('leistengrau', (.10, .030, .028), (0, 0, 0), .008, rahmen(tuple(a * .88 + b * .12), einheit(b - a), (0, 0, 1)))
    # Rückwand der Kabine: graue Säule mit Schlitzen, Kleiderhaken; Rückseite zum Fahrgastraum glatt
    q = rundeck([(-1.216, YK), (-.520, YK), (-.520, YK + .150), (-1.216, YK + .150)], [0, .045, .045, 0], 6); n.prisma('wand_oben', q, BF - .26, 2.640, 0, unten=False)
    f = rahmen((0, YK + .150, 0), (-1, 0, 0), (0, 0, 1))                          # Vorderseite, x nach links
    n.quader('dunkel', (.64, .003, .001), (.87, 1.445, .0002), 0, f); [n.platte('dunkel', rrecht(x, z, x + .008, z + .36, .004), .0006, f) for x in (1.105, 1.128, 1.151) for z in (1.56, 1.98)]; n.dreh('chrom', [(.011, 0), (.011, .004), (.0085, .006), (.0085, .0035), (0, .0035)], (.985, 1.735, 0), (0, 0, 1), 20, mx=f)
    n.rohr('chrom', [(f @ [*p, 1])[:3] for p in rundweg([(1.045, 2.085, 0), (1.045, 2.085, .030), (1.045, 2.065, .045), (1.045, 2.080, .058)], [0, .012, .012, 0], 4)], .0036, 8); n.quader('chrom', (.018, .050, .004), (1.045, 2.085, .002), .0015, f); return n


# ---------------------------------------------------------------- Kabinentür mit Kassentisch
TISCH = [(.155, .004), (LT - .020, .004), (LT - .008, .030), (.757, .105), (.673, .145), (.580, .205), (.520, .262), (.470, .300), (.395, .308), (.300, .262), (.170, .190)]         # Draufsicht: entlang der Tür, nach innen
KASSE = punkt(.487, .136); EK = einheit(A([.158, -.164]))                         # Mitte des Blechs, Längsrichtung (vom Fahrer zum Fahrgast)
ZK = 1.304
def _tischhoehe(s, t): return 1.172 + .118 * S_(.262, .300, s) + .045 * S_(.36, .70, s) - .10 * np.clip(.040 - t, 0, 1) - .22 * np.clip(t - .285, 0, 1)
@gemerkt(SCHNITT)
def _tischkoerper():
    u = W.vieleck(A(rundeck([tuple(punkt(*q)) for q in TISCH], [.02, .02, .03, .04, .05, .04, .03, .03, .05, .06, .05], 6).exterior.coords)[:-1]); k = W.ziehe(u, EBEN, .965, 1.50, .012); oben = lambda x, y, z: (lambda s, t: (z - _tischhoehe(s, t)) * .9)(*st(x, y)); f = W.schnitt(.020, k, oben)
    m = rahmen((*KASSE, ZK), (*EK, 0), (-EK[1], EK[0], 0)); f = W.minus(.006, f, W.ziehe(W.rundrecht(0, .0, .120, .0525, .028), m, -.006, .08, .003), W.ziehe(W.rundrecht(.0, -.0935, .122, .0375, .006), m, -.040, .08, .003)); d = punkt(.205, .105); f = W.minus(.006, f, W.ziehe(W.rundrecht(0, 0, .050, .038, .026), rahmen((*d, 1.172), (*ET, 0), (-ET[1], ET[0], 0)), -.018, .05, .006))
    return nz(f, (-.60, 4.72, .94), (.13, 5.47, 1.36), .0050, 13000, 'kabine')


def tuer():
    """Tür der Kabine, Ursprung im Bus: helle Füllung mit dunkler Griffmulde und Schriftzug, darauf der Kassentisch."""
    n = _tischkoerper().kopie(); z1 = lambda s: 1.120 - .012 * s / LT; z0 = lambda s: .640 - .036 * s / LT; a, b = .006, LT - .006
    f = rundeck([(a, z0(a)), (b, z0(b)), (b, z1(b) - .012), (b - .020, z1(b)), (a, z1(a))], [.008, .010, .012, .02, .006]); n.prisma('kabine', f, -.045, .012, .008, TM, stufen=3); n.prisma('kabine_dunkel', rrecht(.010, 1.116, LT - .020, 1.260, .01), -.022, -.006, 0, TM)
    for d in (.072, .078): n.zug('dunkel' if d == .072 else 'kabine_dunkel', [(-.0016, 0), (.0016, 0), (.0016, .0008), (-.0016, .0008)], [(TM @ [s, z0(s) + d, .0122, 1])[:3] for s in (.012, LT - .012)], oben=tuple(TM[:3, 2]))
    # Griffmulde mit Schriftzug
    g = Polygon([(.088, .985), (.690, .920), (.648, .842), (.112, .902)]); g = rundeck([tuple(p) for p in A(g.exterior.coords)[:-1]], .012); n.prisma('fahrerschwarz', g.buffer(-.004), .0122, .0128, 0, TM, unten=False); n.zug('kabine', [(0, 0), (.007, .0045), (.014, 0)], [(TM @ [x, y, .0118, 1])[:3] for x, y in A(g.exterior.coords)], oben=tuple(TM[:3, 2]), zu=False, deckel=False)
    w = math.degrees(math.atan2(-.065, .602)); n.platte('schriftgrau', affinity.translate(affinity.rotate(Z.mercedes(.030), w, origin=(0, 0)), .385, .9045), .0136, TM); n.dreh('leistengrau', [(.010, 0), (.010, .003), (.007, .0045), (0, .0045)], (.735, 1.045, .012), (0, 0, 1), 18, mx=TM); return n


def kasse():
    """Zahlteller aus Edelstahl, schwarze Fächer mit Münzsäulen, kleine Schale dahinter."""
    n = Netz(); m = rahmen((*KASSE, ZK), (*EK, 0), (-EK[1], EK[0], 0)); f = rrecht(-.118, -.050, .118, .050, .026, 7); d = lambda x, y: .0038 * np.clip(1 - np.minimum(.050 - np.abs(y), .118 - np.abs(x)) / .012, 0, 1) ** 2 - .0015; n.anhang(kissen('stahlblech', f, lambda x, y: d(x, y), 0, -.004, .0008, .006, 2), m)
    # Wechsler auf der Fahrerseite: Blechrahmen, sechs schwarze Fächer mit Zahlen, sechs Säulen Münzen
    q = m @ verschiebe(0, -.0935, 0); n.prisma('griffschwarz', rrecht(-.120, -.0355, .120, .0355, .004), -.038, -.026, 0, q); n.prisma('stahl', rrecht(-.121, -.0365, .121, .0365, .004).difference(rrecht(-.1165, -.0320, .1165, .0320, .003)), -.038, .0035, .0008, q); n.quader('stahl', (.232, .0030, .036), (0, .000, -.014), .0008, q)
    for i, w in enumerate(('2', '1', '50', '20', '10', '5')):
        x = -.0968 + i * .0387; i and n.quader('stahl', (.0016, .064, .030), (x - .0193, 0, -.016), 0, q); c = rahmen((x, .0165, -.0060), (1, 0, 0), (0, .93, .37)); n.prisma('griffschwarz', rrecht(-.0172, -.0135, .0172, .0135, .002), -.018, 0, .001, q @ c); n.platte('schriftweiss', affinity.translate(Z.text(w, Z.INTER % 'SemiBold', .0085, mitte=True), 0, -.004), .0004, q @ c)
        r = (.0128, .0116, .0121, .0111, .0099, .0106)[i]
        for k in range(5): n.dreh('muenze' if i > 1 else 'stahlblech', [(r, -.0011), (r, .0009), (r * .90, .0013), (r * .86, .0008), (0, .0008)], (x, -.0165, -.022 + k * .0044), (0, -.20, .98), 18, mx=q)
    n.quader('stahl', (.244, .0060, .010), (0, -.132, -.001), .002, m); [n.quader('stahl', (.010, .016, .012), (v * .122, -.131, .0), .003, m) for v in (1, -1)]
    d = punkt(.205, .105); k = rahmen((*d, 1.172), (*ET, 0), (-ET[1], ET[0], 0)); g = rrecht(-.048, -.036, .048, .036, .024, 7); n.anhang(kissen('stahlblech', g, lambda x, y: -.013 + .0155 * np.clip(1 - np.minimum(.036 - np.abs(y), .048 - np.abs(x)) / .014, 0, 1) ** 2, 0, -.016, .0008, .005, 2), k); return n


# ---------------------------------------------------------------- Vorderteil mit Ablage
RAND = [(-1.118, 5.800), (-.985, 5.893), (-.800, 5.915), (-.620, 5.905), (-.480, 5.865), (-.400, 5.800), (-.372, 5.730), (-.392, 5.655)]                         # Kante um das Armaturenbrett
def _scheibe(x, z=1.20): x = np.asarray(x, float); return np.array([ort(float(H.u_front(v, z, False)), z, -.030, False)[1] for v in np.atleast_1d(x)])
@gemerkt(SCHNITT)
def _vorbaukoerper():
    """Kasten zwischen Kabinentür, Einstieg und Frontscheibe: Rücken 1,28 m hoch, nach vorn fallend, mit der Mulde für die Matte."""
    xs = np.linspace(1.165, -.36, 12); v = list(zip(xs, _scheibe(xs) - .012)); u = W.vieleck(A(rundeck([(.100, 5.444), (.196, 5.650), (1.168, 5.650)] + [tuple(map(float, q)) for q in v[1:]] + [(-.372, 5.745), (-.398, 5.655), (-.358, 5.565), (-.196, 5.452)], [.02, .10, .01] + [.05] * (len(v) - 1) + [.06, .06, .05, .05], 5).exterior.coords)[:-1])
    def oben(x, y, z): yr = 5.625 + .060 * S_(-.20, .30, x); d = y - yr; return (z - (1.262 + .018 * S_(.35, -.10, x) - .27 * np.clip(d - .035, 0, 1) - .10 * np.clip(.030 - d, 0, 1))) * .92
    f = W.schnitt(.022, W.ziehe(u, EBEN, B0 - .02, 1.50, .012), oben); mu = W.vieleck(A(rundeck([(-.262, 5.795), (.640, 5.795), (.700, 5.860), (.690, 5.935), (-.05, 5.985), (-.262, 5.955)], [.02, .03, .03, .03, .05, .02], 5).exterior.coords)[:-1]); return nz(W.minus(.008, f, lambda x, y, z: np.maximum(mu(x, y), 1.155 - z)), (-.43, 5.41, .30), (1.20, 6.03, 1.32), .0070, 11000, 'kabine')


def vorbau():
    n = _vorbaukoerper().kopie(); g = rundeck([(-.256, 5.801), (.637, 5.801), (.693, 5.862), (.684, 5.930), (-.05, 5.979), (-.256, 5.949)], [.016, .026, .026, .026, .05, .016], 5); n.platte('griffschwarz', g, 1.1575)
    for y in np.arange(5.812, 5.975, .0105):
        q = g.buffer(-.006).intersection(LineString([(-1, y), (1, y)])); n.zug('gummi', [(-.0028, 0), (-.0014, .0024), (.0014, .0024), (.0028, 0)], [(*p, 1.1575) for p in A(q.coords)], zu=False, deckel=False) if q.geom_type == 'LineString' and q.length > .02 else None
    # Kante um das Armaturenbrett, dahinter dunkler Graben
    w = A(rundweg([(*p, 0) for p in RAND], [0, .25, .5, .4, .2, .10, .08, 0], 6)); s = np.r_[0, np.cumsum(np.hypot(*np.diff(w[:, :2], axis=0).T))]; s /= s[-1]; zo = 1.322 - .050 * S_(.0, .75, s) - .010 * S_(.8, 1, s); d = einheit(np.gradient(w, axis=0)); a = np.c_[-d[:, 1], d[:, 0], 0 * s]; R = [np.c_[w[:, :2] + (a * q)[:, :2], z] for q, z in ((.024, 1.10 + 0 * s), (.022, zo - .020), (.016, zo - .005), (.006, zo), (-.004, zo - .004), (-.009, zo - .016), (-.010, 1.10 + 0 * s))]; n.flaeche('kabine', np.array(R), nach='aus', winkel=50)
    for i in (0, -1): n.dazu(np.array([r[i] for r in R]), [(0, j, j + 1) if i else (0, j + 1, j) for j in range(1, len(R) - 1)], 'kabine', winkel=20)
    g = Polygon([(x, y) for x, y in RAND] + [(-.40, 5.60), (-1.12, 5.62)]).buffer(-.004); n.platte('dunkel', g, 1.085)
    x = np.linspace(-1.085, -.34, 14); y = _scheibe(x); n.flaeche('griffschwarz', np.array([np.c_[x, y - .002, 0 * x + 1.205], np.c_[x, y - .030, 0 * x + 1.196], np.c_[x, y - .060, 0 * x + 1.150], np.c_[x, y - .062, 0 * x + 1.090]]), nach=(0, -1, 1), winkel=40)
    n.flaeche('dunkel', np.array([[(x, 5.846, z) for x in (-1.19, .20)] for z in (BF - .01, 1.16)]), nach=(0, -1, 0))       # Stirnwand im Fußraum
    # Gerät unten in der Scheibenmitte (Kamera nach vorn)
    m = verschiebe(.004, float(_scheibe([0.])[0]) - .040, 1.155) @ drehe('x', 6); n.prisma('griffschwarz', rundeck([(-.036, 0), (.036, 0), (.030, .245), (-.030, .245)], [.004, .004, .022, .022], 6), -.020, .020, .008, m @ rahmen((0, 0, 0), (1, 0, 0), (0, 0, 1)), stufen=3); [n.dreh('chrom', [(.0045, 0), (.0045, .0015), (0, .002)], (0, z, .0202), (0, 0, 1), 10, mx=m @ rahmen((0, 0, 0), (1, 0, 0), (0, 0, 1))) for z in (.040, .215)]
    # Seite zum Fußraum: zwei Steckdosen, Fächer
    a, b = A([-.196, 5.452]), A([-.358, 5.565]); e = einheit(b - a); m = rahmen((*(a + b) / 2, 0), (*-e, 0), (0, 0, 1)) @ verschiebe(0, 0, .0005)
    for z in (1.120, 1.040): n.dreh('griffschwarz', [(.0165, 0), (.0165, .004), (.0135, .0055), (.0115, .0055), (.0110, .001)], (-.055, z, 0), (0, 0, 1), 22, mx=m); n.dreh('dunkel', [(.0112, .0015), (0, .0015)], (-.055, z, 0), (0, 0, 1), 18, mx=m)
    n.prisma('griffschwarz', rundeck([(-.020, 1.150), (.078, 1.150), (.078, .985), (-.020, 1.070)], .010), .0, .0028, .0012, m); n.platte('dunkel', rundeck([(-.014, 1.143), (.071, 1.143), (.071, .998), (-.014, 1.074)], .007), .0030, m); return n


# ---------------------------------------------------------------- linke Seite: Konsole, Seitenwand, Verkleidung
ZS_ = 1.168
WX = [-1.175 + (i - 1.5) * PU.WB for i in range(4)]                              # vier Wippen quer
KONSOLE = [(f'K{r * 4 + c + 1}', WX[c], y, b, k) for r, (y, L) in enumerate(((5.329, (('luefter', 'cp_luefter'), ('geblaese', 'cp_geblaese'), ('klima', 'cp_klima'), ('umluft', 'cp_umluft'))), (5.280, (('sitzheizung', None), ('luke', 'cp_luke'), ('', None), ('', None))), (5.231, (('ruecksperre', None), ('zahltisch', None), ('', None), ('', None))), (5.118, (('fenster_l', 'cp_fenster'), ('fenster_r', None), ('', None), ('', None))))) for c, (b, k) in enumerate(L)]
def auf_konsole(x, y, z=0.): return verschiebe(x, y, ZS_ + .0052 + z)
NISCHE = rahmen((-1.0965, 0, 0), (0, 1, 0), (0, 0, 1))                            # Ebene der Seitenwand, x nach vorn, y hoch, z zum Fahrer
def xi(y): return -1.114 + (5.42 - y) * .045                                     # innere Kante der Konsole, nach hinten etwas breiter
def konsole():
    n = Netz(); y0 = 4.285
    # Querschnitt: Deckplatte mit runder Kante, Wand mit Absatz zum Boden
    R = []
    for y, xa in ((y0, -1.236), (4.55, -1.236), (4.868, -1.236), (5.125, -1.236), (5.42, -1.236), (5.62, -1.236), (5.74, -1.222), (5.85, -1.178)): i = float(xi(y)); w = -1.098; q = rund([(xa, ZS_ + .010), (xa + .010, ZS_ + .002), (i, ZS_), (i + .002, ZS_ - .045), (w, ZS_ - .075), (w, .880), (w - .016, .850), (w - .016, BF)], [0, .006, .014, .02, .02, .010, .010, 0], 5); R.append([(x, y, z) for x, z in q])
    n.flaeche('kabine', np.array(R), nach=(1, 0, .6), winkel=35)
    # Bedienfeld: dunkle Platte im hellen Rahmen, zwei Becherhalter, Spiegelknopf
    bh = [(-1.152, 4.905, .0490), (-1.166, 5.013, .0420)]; loch = unary_union([Point(x, y).buffer(r, 20) for x, y, r in bh]); fp = rundeck([(-1.230, 4.835), (-1.096, 4.835), (-1.122, 5.442), (-1.230, 5.442)], .008, 4)
    n.prisma('kabine', fp.buffer(.0065).difference(fp), ZS_ - .002, ZS_ + .0066, .0025, unten=False); n.prisma('kabine_dunkel', fp.difference(loch), ZS_ - .004, ZS_ + .0040, .0012, unten=False)
    for x, y, r in bh:
        n.dreh('griffschwarz', [(r + .0045, .0), (r + .0035, .0022), (r, .0022), (r - .002, -.004), (r - .006, -.062), (0, -.062)], (x, y, ZS_ + .0040), n=36)
        for k in range(4): n.quader('gummi', (.018, .012, .0030), (r - .003, 0, ZS_ + .0060), .001, verschiebe(x, y, 0) @ drehe('z', 20 + 90 * k))
    for y in (5.329, 5.280, 5.231, 5.118): PU.rahmen_wippen(n, auf_konsole(0, y, -.0008), WX)
    for a, x, y, b, k in KONSOLE: k or n.anhang(PU.wippe(b), auf_konsole(x, y, -.0008))
    n.dreh('schalterrahmen', [(.0215, 0), (.0215, .003), (.0195, .0045), (.0155, .0045)], (-1.201, 5.176, ZS_ + .004), n=30); n.dreh('griffschwarz', [(.0128, .004), (.0120, .020), (.0100, .0235), (0, .0245)], (-1.201, 5.176, ZS_ + .004), n=26); n.dreh('kabine', [(.0205, 0), (.0205, .0016), (.0185, .0026), (0, .0026)], (-1.153, 5.171, ZS_ + .004), n=30)
    # Nische mit Parkbremse, Schild und NOT-AUS, drei Wippen
    w = NISCHE; g = rundeck([(5.056, 1.088), (5.392, 1.088), (5.392, .962), (5.290, .922), (5.056, .922)], .012); n.prisma('griffschwarz', g.difference(g.buffer(-.006)), .0, .0045, .002, w, unten=False); n.platte('dunkel', g.buffer(-.005), .0016, w)
    k = w @ rahmen((5.232, 1.006, .020), (1, 0, 0), (0, 1, 0)); n.prisma('schriftweiss', rrecht(-.030, -.040, .030, .040, .005), -.002, .0016, .0008, k); a, c, d, e = TA.zelle('park'); n.platte('tastenbild', rrecht(-.029, -.039, .029, .039, .004), .0018, k, uv=lambda p: np.c_[a + (p[:, 0] / .058 + .5) * (d - a), c + (.5 - p[:, 1] / .078) * (e - c)]); [n.quader('griffschwarz', (.006, .006, .020), (v * .024, .030, -.010), .001, k) for v in (1, -1)]
    for i in range(3): m = w @ verschiebe(5.149 - i * .0262, 1.008, .0045); PU.rahmen_wippen(n, m, [0.]); i and n.anhang(PU.wippe(('', 'warnschild', 'fahrerlicht')[i] if i == 2 else ''), m)
    # Griffmulde der Klappe, Fuge darüber
    n.prisma('kabine_dunkel', rrecht(5.290, .770, 5.372, .800, .014), .0, .0022, .001, rahmen((-1.1135, 0, 0), (0, 1, 0), (0, 0, 1)), unten=False); return n


def parkbremse():
    """Knopf der Feststellbremse, z zum Fahrer."""
    n = Netz(); n.dreh('griffschwarz', [(.0110, .0), (.0110, .020), (.0250, .023), (.0270, .030), (.0262, .040), (.0215, .046), (0, .047)], n=28); [n.quader('griffschwarz', (.006, .010, .018), (.0262, 0, .0325), .002, drehe('z', 30 * k)) for k in range(12)]; return n
def notaus():
    """Rote Klappe über dem Hauptschalter."""
    n = Netz(); f = rrecht(-.016, -.026, .016, .026, .003); n.prisma('taster_rot', f, -.004, .010, .003); a, c, d, e = TA.zelle('notaus'); n.platte('taster_rot_bild', rrecht(-.0135, -.0235, .0135, .0235, .002), .0101, uv=lambda p: np.c_[a + (.5 - p[:, 1] / .047) * (d - a), c + (.5 - p[:, 0] / .027) * (e - c)]); return n


def innenhaut():
    """Verkleidung der Kabine: linke Seitenwand, Säulen, Streifen über den Scheiben, rechte Säule an Tür 1."""
    n = Netz(); u = lambda y, s: float(y) if s == 'r' else float(links(y)); fe = fahrerfenster(); eL, eR, kl = eckglas(-1), eckglas(1), klarglas(); uA, uB = H.u_front(1.30, 1.7), H.u_front(-1.30, 1.7); scheiben = unary_union(fe + [eL, eR, kl])
    # linke Wand von der Rückwand bis zum Eckglas
    wl = seite(YK + .14, 5.600, 1.10, 2.420, 'l'); n += stueck('wand_oben', wl.difference(unary_union([f.buffer(.016) for f in fe])).difference(sbox(u(5.60, 'l'), 1.0, u(4.90, 'l'), 1.47).union(seite(4.33, 5.60, 1.10, 1.470, 'l'))), IW).umgedreht(); n += stueck('fahrerschwarz', seite(4.33, 5.600, 1.100, 1.474, 'l').difference(unary_union([f.buffer(.002) for f in fe])), -.034).umgedreht(); n.quader_mm('fahrerschwarz', (-1.236, 4.33, 1.452), (-1.212, 5.60, 1.480), .005)
    n += stueck('fahrerschwarz', seite(4.875, 4.967, 1.47, 2.28, 'l'), -.030).umgedreht()
    for i, f in enumerate(fe): T = -.034 if i == 0 else IW; n += rand('gummi', f, [(.006, -.014), (-.001, -.022), (-.003, T), (-.016, T - .001)], .06).umgedreht()
    # Heizdrähte und Griffleiste am vorderen Schiebefenster
    for y in np.arange(4.99, 5.54, .0245): a, b = ort(u(y, 'l'), A([1.480, 2.252]), -.014); n.zug('dunkel', [(-.0006, 0), (.0006, 0), (.0006, .0004), (-.0006, .0004)], [a, b], oben=(1, 0, 0))
    # Säulen und Rahmen rund um Eckglas und Frontscheibe
    v = Polygon(list(seit([(5.585, 1.05), (5.585, 2.40)], 'r', .2)) + list(vorn([(1.262, 2.400), (1.10, 2.400), (0, 2.400), (-1.10, 2.400), (-1.262, 2.400)], .05)) + list(seit([(5.585, 2.40), (5.585, 1.05)], 'l', .2)) + list(vorn([(-1.262, 1.05), (-1.10, 1.05), (0, 1.05), (1.10, 1.05), (1.262, 1.05)], .05))).buffer(0)
    n += stueck('fahrerschwarz', v.difference(scheiben.buffer(-.003)), -.026, lippe=False).umgedreht(); g = lambda y0, y1, s: seite(y0, y1, 1.05, 2.42, s); n += stueck('fahrerschwarz', g(5.560, 5.642, 'l'), IW).umgedreht(); n += stueck('wand_oben', g(5.586, 5.642, 'r'), IW).umgedreht()
    return n


# ---------------------------------------------------------------- Dachkonsole, Decke, Sonnenblenden
def dach():
    n = Netz(); y0, y1 = YK + .148, 5.640; q = A(rund([(-.700, 2.624), (-.912, 2.505), (-.948, 2.240), (-.985, 2.205), (-1.060, 2.205)], [0, .06, .05, .012, 0], 7)); n.flaeche('wand_oben', np.array([[(x, y, z) for x, z in q] for y in (y0, 4.9, y1)]), nach=(1, 0, -.5), winkel=35); n.flaeche('decke', np.array([[(x, y, z) for x, z in ((-.440, 2.6855), (-.560, 2.668), (-.700, 2.624))] for y in (YK, y1 - .10)]), nach=(0, 0, -1))
    # fünf offene Fächer über dem Fenster
    yy = np.linspace(y0 + .10, y1 - .08, 6); n.flaeche('wand_oben', np.array([[(x, y, z) for x, z in ((-1.060, 2.205), (-1.068, 2.235))] for y in (y0, y1)]), nach=(-1, 0, -1)); n.quader_mm('fahrerschwarz', (-1.215, y0, 2.300), (-1.066, y1, 2.306))
    for y in yy: n.quader('kabine_dunkel', (.150, .018, .100), (-1.140, y, 2.255), .005)
    n.flaeche('fahrerschwarz', np.array([[(-1.068, y, z) for z in (2.232, 2.302)] for y in (y0, y1)]), nach=(-1, 0, 0)); n.quader_mm('gummi', (-1.214, y0, 2.196), (-1.188, 5.56, 2.214), .004)
    # zwei Leseleuchten, Lautsprecher
    for y in (4.62, 5.06): n.dreh('chrom', [(.030, 0), (.030, .004), (.026, .007), (.022, .004)], (-1.020, y, 2.2052), (0, 0, -1), 26); n.dreh('Licht_Fahrer', [(.0225, .002), (.018, .0045), (0, .0052)], (-1.020, y, 2.2052), (0, 0, -1), 24)
    # Kasten an der Säule mit Klappe
    n.quader_mm('wand_oben', (-1.190, 5.530, 1.745), (-1.060, 5.642, 2.235), .012); m = rahmen((-1.0595, 5.586, 2.110), (0, 1, 0), (0, 0, 1)); n.prisma('griffschwarz', rrecht(-.034, -.046, .034, .046, .005), 0, .004, .0015, m); [n.quader('dunkel', (.050, .004, .002), (0, -.030 + i * .015, .0045), 0, m) for i in range(5)]
    # Haube hinter der Zielanzeige bis zur Scheibe
    x = np.linspace(-1.10, 1.10, 25); ys = np.array([ort(float(H.u_front(v, 2.352, False)), 2.352, -.032, False)[1] for v in x]); k = np.clip((np.abs(x) - .62) / .50, 0, 1) ** 1.5; P = [np.c_[x, 0 * x + y, z - k * dz] for y, z, dz in ((5.480, 2.688, .29), (5.560, 2.655, .27), (5.680, 2.545, .17), (5.790, 2.432, .075), (5.850, 2.382, .03))] + [np.c_[x, ys - .030, 0 * x + 2.356], np.c_[x, ys, 0 * x + 2.352]]; n.flaeche('wand_oben', np.array(P), nach=(0, -1, -1), winkel=40)
    for xx in (-.55, .55): n.quader('leistengrau', (.05, .006, .012), (xx, 5.735, 2.487), .002, verschiebe(xx, 5.735, 2.487) @ drehe('x', 43) @ verschiebe(-xx, -5.735, -2.487))
    # Sonnenblenden: schwarzes Lochtuch oben an der Scheibe und am Eckglas
    xs = np.linspace(-1.06, -.14, 14); yr = np.array([ort(float(H.u_front(v, 2.30, False)), 2.30, -.052, False)[1] for v in xs]); n.rohr('griffschwarz', np.c_[xs, yr - .004, 0 * xs + 2.318], .013, 10); n.flaeche('rollo', np.array([np.c_[xs, yr, 0 * xs + z] for z in (2.316, 2.175)]), nach=(0, -1, 0)); n.flaeche('rollo', np.array([np.c_[xs, yr + .0015, 0 * xs + z] for z in (2.316, 2.175)]), nach=(0, 1, 0)); n.rohr('alu', np.c_[xs, yr, 0 * xs + 2.172], .005, 8)
    n.quader_mm('rollo', (-1.186, 4.99, 2.150), (-1.184, 5.53, 2.205)); n.quader_mm('griffschwarz', (-1.192, 4.99, 2.140), (-1.178, 5.53, 2.152), .003); return n


# ---------------------------------------------------------------- Mikrofon, Bordrechner, Drucker, Monitor, Spiegel
def mikrofon():
    n = Netz(); w = kurve([(-1.085, 5.385, 2.200), (-1.092, 5.392, 2.02), (-1.105, 5.412, 1.82), (-1.130, 5.455, 1.64), (-1.150, 5.500, 1.500)], 8); n.dreh('griffschwarz', [(.020, 0), (.020, .012), (.011, .024), (.0075, .034)], (-1.085, 5.385, 2.204), (0, 0, -1), 20); n.rohr('griffschwarz', w, .0048, 10); d = einheit(A(w[-1]) - A(w[-2])); n.dreh('griffschwarz', [(.0060, -.012), (.0105, 0), (.0118, .006), (.0118, .040), (.0155, .052), (.0155, .070), (.0135, .078), (0, .080)], w[-1], d, 22)
    [n.dreh('dunkel', [(.0157, .054 + i * .0045), (.0157, .0555 + i * .0045)], w[-1], d, 22) for i in range(4)]; return n


def zum_auge(o, neig=0.): o = A(o, float); z = einheit(A(AUGE) - o); x = einheit(np.cross([0, 0, 1.], z)); return rahmen(tuple(o), x, np.cross(z, x)) @ drehe('x', neig)
RECHNER = (-1.055, 5.645, 1.566); RB, RH = .099, .062
def bordrechner():
    """(Gehäuse, Bildfläche): Schirm auf einem Arm über der linken Düse."""
    n = Netz(); b = Netz(); m = zum_auge(RECHNER); n.prisma('griffschwarz', rrecht(-RB - .012, -RH - .012, RB + .012, RH + .012, .009), -.032, .0035, .005, m, stufen=3); n.prisma('griffschwarz', rrecht(-RB * .7, -RH * .6, RB * .7, RH * .6, .01), -.048, -.030, .006, m); u = (m @ [0, -RH - .006, -.020, 1])[:3]; n.rohr('griffschwarz', kurve([tuple(u), tuple(u - [0, -.006, .030]), (RECHNER[0] - .012, RECHNER[1] + .012, 1.470)], 5), .011, 12); n.dreh('griffschwarz', [(.030, 0), (.030, .006), (.018, .012)], (RECHNER[0] - .012, RECHNER[1] + .012, 1.462), n=24)
    b.platte('bild_rechner', sbox(-RB, -RH, RB, RH), .0040, m, uv=lambda p: np.c_[p[:, 0] / (2 * RB) + .5, .5 - p[:, 1] / (2 * RH)]); return n, b


DRUCKER = (-.150, 5.610, 1.268); DB, DH = .050, .074
def drucker():
    """(Gehäuse, Tastenfeld, Lage): Fahrscheindrucker auf dem Vorderteil, schräges Bedienfeld zum Fahrer, Fahrschein oben im Schlitz."""
    n = Netz(); b = Netz(); x, y, z = DRUCKER; m = verschiebe(x, y, z) @ drehe('z', math.degrees(math.atan2(AUGE[0] - x, y - AUGE[1])) * .8); q = rundeck([(-.080, 0), (.078, 0), (.090, .040), (.030, .192), (-.050, .206), (-.080, .180)], [.004, .010, .012, .016, .016, .016], 5)
    s = rahmen((0, 0, 0), (0, -1, 0), (0, 0, 1)); n.prisma('griffschwarz', q, 0, .0675, .006, s, stufen=3); n.prisma('griffschwarz', Polygon([(-a, c) for a, c in q.exterior.coords]), 0, .0675, .006, rahmen((0, 0, 0), (0, 1, 0), (0, 0, 1)), stufen=3); n.prisma('kabine_dunkel', rrecht(-.074, -.086, .074, .086, .014), -.012, .016, .004, stufen=3); k = rahmen((.0678, -.004, .118), (0, 1, 0), (0, .0, 1)); n.prisma('schalterrahmen', rrecht(-.050, -.026, .050, .026, .005), -.002, .0024, .001, k, unten=False); b.platte('bild_preis', rrecht(-.046, -.022, .046, .022, .003), .0028, k, uv=lambda p: np.c_[p[:, 0] / .092 + .5, .5 - p[:, 1] / .044])
    f = rahmen((0, -.0605, .1160), (1, 0, 0), (0, .060, .152)); n.prisma('schalterrahmen', rrecht(-DB - .006, -DH - .006, DB + .006, DH + .006, .005), -.002, .0030, .0015, f, unten=False); b.platte('bild_drucker', rrecht(-DB, -DH, DB, DH, .002), .0034, f, uv=lambda p: np.c_[p[:, 0] / (2 * DB) + .5, .5 - p[:, 1] / (2 * DH)])
    # Schlitz und Fahrschein
    n.quader('dunkel', (.066, .005, .004), (0, .012, .2030), .001); n.flaeche('schriftweiss', np.array([[(x, .012 + .010 * k * k, .198 + .046 * k) for x in (-.029, .029)] for k in (0, .5, 1)]), nach=(0, -1, 0)); n.flaeche('schriftweiss', np.array([[(x, .0125 + .010 * k * k, .198 + .046 * k) for x in (-.029, .029)] for k in (0, .5, 1)]), nach=(0, 1, 0)); return n, b, m


MONITOR = (-.335, 5.560, 2.335); MB, MH = .090, .054
def monitor():
    """(Gehäuse, Bildfläche, Lage): Schirm der Kamera an Tür 2, hängt an der Haube über der Scheibe."""
    n = Netz(); b = Netz(); m = zum_auge(MONITOR); n.prisma('wand_oben', rrecht(-MB - .018, -MH - .030, MB + .018, MH + .016, .014, 5), -.046, .004, .008, stufen=3); n.prisma('griffschwarz', rrecht(-MB - .005, -MH - .005, MB + .005, MH + .005, .004), .002, .0052, .001, unten=False); b.platte('bild_monitor', sbox(-MB, -MH, MB, MH), .0056, uv=lambda p: np.c_[p[:, 0] / (2 * MB) + .5, p[:, 1] / (2 * MH) + .5])
    [n.prisma('griffschwarz', rrecht(x - .009, -MH - .0215, x + .009, -MH - .0125, .003), .003, .0060, .001) for x in np.linspace(-.072, .072, 5)]; u = np.linalg.inv(m); n.rohr('griffschwarz', [(u @ [MONITOR[0], MONITOR[1] + .030, MONITOR[2] + .04, 1])[:3], (u @ [MONITOR[0], MONITOR[1] + .060, MONITOR[2] + .30, 1])[:3]], .014, 12); return n, b, m


SPIEGEL_INNEN = dict(ort=(.085, 5.480, 2.135), b=.190, h=.078, ziel=(.05, -5.2, 1.45))
def innenspiegel():
    """(Gehäuse und Glas, Lage): breiter Spiegel in den Fahrgastraum; das Glas trägt Bildkoordinaten 0…1."""
    q = SPIEGEL_INNEN; sw, ne = spiegelwinkel(q['ort'], q['ziel']); m = verschiebe(*q['ort']) @ drehe('z', sw) @ drehe('x', ne) @ rahmen((0, 0, 0), (1, 0, 0), (0, 0, 1)); n = Netz(); f = rrecht(-q['b'], -q['h'], q['b'], q['h'], .040, 8); n.prisma('spiegelschwarz', f, -.028, .003, .014, stufen=4); n.prisma('spiegelschwarz', f.difference(f.buffer(-.009)), -.001, .0055, .003, unten=False)
    g = f.buffer(-.008); n.platte('innenspiegel', g, .0036, uv=lambda p: np.c_[p[:, 0] / (2 * q['b'] - .016) + .5, .5 - p[:, 1] / (2 * q['h'] - .016)]); u = np.linalg.inv(m); o = A(q['ort']); n.rohr('spiegelschwarz', rundweg([(u @ [*p, 1])[:3] for p in (o + [0, .024, .02], o + [0, .050, .09], o + [0, .060, .42])], [0, .04, 0], 5), .011, 12); return n, m


# ---------------------------------------------------------------- Pedale
def pedale():
    """(feste Teile, Gaspedal, Bremspedal); beide Pedale drehen um ihre Ferse."""
    n = Netz(); T = []; n.quader('kabine_dunkel', (.52, .020, .30), (0, 0, 0), .006, verschiebe(XF + .05, 5.800, BF + .15) @ drehe('x', -24))
    for x, b, l, w, y in ((XF + .215, .064, .250, 44, 5.455), (XF + .082, .084, .155, 38, 5.455)):
        o = Netz(); m = rahmen((0, 0, 0), (1, 0, 0), (0, math.cos(math.radians(w)), math.sin(math.radians(w)))); o.prisma('griffschwarz', rrecht(-b / 2, 0, b / 2, l, .012), -.012, .004, .004, m, stufen=3); [o.quader('gummi', (b * .82, .0045, .0050), (0, .018 + i * .0125, .0045), .0015, m) for i in range(int((l - .03) / .0125))]; T.append((o, verschiebe(x, y, BF + .022)))
        n.quader('dunkel', (.024, .10, .020), (x, y + .030, BF + .012), .005); n.zylinder('stahl', (x - b / 2 - .006, y, BF + .020), (x + b / 2 + .006, y, BF + .020), .0060, n=12)
    m = rahmen((XF - .195, 5.430, BF + .008), (1, 0, 0), (0, .80, .60)); n.prisma('griffschwarz', rrecht(-.060, 0, .060, .280, .014), -.020, .004, .004, m); [n.quader('gummi', (.096, .0060, .0050), (0, .022 + i * .016, .0045), .0015, m) for i in range(15)]; n.dreh('griffschwarz', [(.0190, 0), (.0190, .010), (.0160, .014), (0, .014)], (XF - .290, 5.420, BF + .002), n=18); return n, T[0], T[1]


# ---------------------------------------------------------------- Fahrersitz
SY, SZ = 5.005, 1.092                                                            # Mitte und Höhe des Kissens
def _stoff(n, m=.064): return n.uv(lambda P, N: P[:, :2] / m, ['fsitz'])
def fahrersitz():
    """Schwarzer Schwingsitz: breite Wangen, gemusterte Mitte, hohe Lehne mit Kopfstütze, Gurt am Sitz, hochgeklappte Armlehne."""
    n = Netz(); y0, z0 = SY, SZ; n.quader('griffschwarz', (.43, .47, .045), (XF, y0, BF + .022), .014)
    for i in range(8): s = .176 if i % 2 == 0 else .158; z = BF + .044 + i * .032; n.prisma('gummi', rrecht(-s, -s * 1.10, s, s * 1.10, .055), z, z + .032, .012, verschiebe(XF, y0, 0), stufen=2)
    n.quader('griffschwarz', (.470, .480, .060), (XF, y0, z0 - .128), .018)
    # Kissen
    c = rrecht(-.252, -.255, .252, .262, .080, 8); h = lambda x, y: .040 * np.clip((np.abs(x) - .130) / .115, 0, 1) ** 1.6 * np.clip((.27 - y) / .09, .25, 1) - .040 * np.clip((y - .11) / .150, 0, 1) ** 2; m = verschiebe(XF, y0, z0); n.anhang(kissen('sitzschwarz', c, h, 0, -.098, .034, .024, 4), m); mi = Polygon(kurve([(-.150, -.205), (.150, -.205), (.142, .0), (.165, .225), (-.165, .225), (-.142, .0)], 5, True)).buffer(0); n.anhang(_stoff(kissen('fsitz', mi, h, .0040, -.006, .008, .024, 3)), m); R = A(mi.buffer(.0015).exterior.coords); n.rohr('naht', np.c_[R, h(R[:, 0], R[:, 1]) + .0008] + [XF, y0, z0], .0020, 6, deckel=False)
    # Lehne mit angeformter Kopfstütze: unten breit, Schultern, schmaler Kopf
    m = verschiebe(XF, y0 - .222, z0 + .012) @ drehe('x', 12) @ rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)); g = [(-.225, .0), (.225, .0), (.250, .12), (.258, .30), (.252, .46), (.226, .580), (.188, .655), (.158, .715), (.140, .790), (.108, .858), (0, .878), (-.108, .858), (-.140, .790), (-.158, .715), (-.188, .655), (-.226, .580), (-.252, .46), (-.258, .30), (-.250, .12)]; f = Polygon(kurve(g, 5, True)).buffer(0)
    hb = lambda x, y: .070 * np.clip((np.abs(x) - .112) / .125, 0, 1) ** 1.5 * np.clip((.640 - y) / .19, 0, 1) * np.clip((y + .05) / .15, 0, 1) + .020 * np.sin(np.clip(y / .42, 0, 1) * math.pi) + .026 * (lambda q: q * q * (3 - 2 * q))(np.clip((y - .600) / .11, 0, 1)); n.anhang(kissen('sitzschwarz', f, hb, .036, -.050, .034, .024, 4), m)
    mi = Polygon(kurve([(-.128, .045), (.128, .045), (.112, .20), (.118, .36), (.112, .480), (.070, .560), (-.070, .560), (-.112, .480), (-.118, .36), (-.112, .20)], 4, True)).buffer(0); n.anhang(_stoff(kissen('fsitz', mi, hb, .0400, .030, .008, .024, 3)), m); R = A(mi.buffer(.0015).exterior.coords); n.anhang(Netz().rohr('naht', np.c_[R, hb(R[:, 0], R[:, 1]) + .0368], .0020, 6, deckel=False), m)
    for L in ([(-.150, .640), (-.06, .622), (.06, .622), (.150, .640)], [(0, .622), (0, .74), (0, .868)]): w = A(kurve(L, 5)); n.anhang(Netz().rohr('naht', np.c_[w, hb(w[:, 0], w[:, 1]) + .0364], .0018, 6, deckel=False), m)
    n.anhang(kissen('griffschwarz', Polygon(kurve([(x * .965, y * .92 + .01) for x, y in g[:8] + g[12:]], 4, True)).buffer(0), lambda x, y: 0 * x, .018, -.108, .020, .04, 3), m @ verschiebe(0, 0, -.058) @ drehe('y', 180))
    # Seitenverkleidung mit Drehgriff, Gurtschloss rechts
    for v in (1, -1):
        g = rundeck([(-.300, -.150), (.225, -.150), (.262, -.118), (.262, -.092), (.040, -.075), (-.110, -.010), (-.200, .050), (-.285, .055), (-.318, -.020)], [.04, .03, .012, .012, .06, .08, .05, .04, .05], 5); k = rahmen((XF + v * .266, y0, z0), (0, v, 0), (0, 0, 1)); q = g if v > 0 else Polygon([(-a, b) for a, b in g.exterior.coords]); n.prisma('griffschwarz', q, -.022, .024, .012, k, stufen=3); n.dreh('griffschwarz', [(.046, 0), (.046, .004), (.042, .007), (0, .007)], (XF + v * .290, y0 - .190, z0 - .030), (v, 0, 0), 30)
    n.quader('griffschwarz', (.034, .050, .110), (0, 0, 0), .010, verschiebe(XF + .276, y0 - .075, z0 + .035) @ drehe('x', -14)); n.quader('tasterrot', (.024, .034, .010), (0, 0, .056), .003, verschiebe(XF + .276, y0 - .075, z0 + .035) @ drehe('x', -14))
    # Armlehne rechts, hochgeklappt neben der Lehne
    a = m @ verschiebe(-.290, 0, -.010); n.prisma('griffschwarz', rundeck([(-.072, .030), (.050, .030), (.062, .120), (.060, .385), (.030, .440), (-.040, .440), (-.066, .380)], [.03, .03, .05, .05, .03, .03, .05], 5), -.030, .030, .014, a @ rahmen((0, 0, 0), (0, 0, 1), (0, 1, 0)), stufen=3); n.quader('leistengrau', (.010, .040, .085), (0, .0, .0), .006, a @ verschiebe(-.034, .392, .010) @ drehe('x', 90))
    # Gurt: graue Führung an der linken Schulter, Band hinunter zum Aufroller
    b = (m @ [.232, .560, .046, 1])[:3]; n.quader('leistengrau', (.070, .034, .060), (0, 0, 0), .010, verschiebe(*b) @ drehe('x', 12)); n.quader('dunkel', (.054, .036, .018), (0, 0, .004), .003, verschiebe(*b) @ drehe('x', 12)); w = kurve([tuple(b + [0, .020, -.002]), tuple(b + [-.030, .036, -.11]), (XF - .278, y0 - .130, z0 + .36), (XF - .290, y0 - .105, z0 + .14), (XF - .288, y0 - .105, z0 - .02)], 6); n.zug('griffschwarz', [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)], w, oben=(.5, 1, 0)); n.quader('griffschwarz', (.040, .070, .120), (XF - .288, y0 - .110, z0 - .01), .012); return n


# ---------------------------------------------------------------- zusammen
def fest():
    """Alles Unbewegliche des Fahrerplatzes in einem Netz."""
    n = Netz()
    for f in (boden, trennwand, tuer, kasse, vorbau, konsole, innenhaut, dach, mikrofon, fahrersitz): n += f()
    return n


def teile():
    """[(Name, Netz, Lage)] für das Prüfbild; bau.py setzt dieselben Teile mit Bewegung und Auslöser ein."""
    L = [('platz', fest(), None)]; r, b = bordrechner(); L += [('rechner', r, None), ('rechnerbild', b, None)]; n, b, m = drucker(); L += [('drucker', n, m), ('druckerbild', b, m)]; n, b, m = monitor(); L += [('monitor', n, m), ('monitorbild', b, m)]; L.append(('innenspiegel', *innenspiegel())); n, g, b = pedale(); L += [('pedalboden', n, None), ('gaspedal', *g), ('bremspedal', *b), ('parkbremse', parkbremse(), NISCHE @ verschiebe(5.322, 1.008, .002)), ('notaus', notaus(), NISCHE @ verschiebe(5.184, 1.008, .006))]
    return L + [('wippe_' + a, PU.wippe(b), auf_konsole(x, y, -.0008)) for a, x, y, b, k in KONSOLE if k]
