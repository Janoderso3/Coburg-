"""Armaturenbrett des Vito ab 2024 als weiche Form: Deck, Hutze, Mittelgehäuse, Beifahrerpolster, untere Schulter, Konsole, Düsenkapseln.

Alle Lagen aus einem Pressefoto gemessen (Kamera über die bekannte Karosserie eingerechnet). x rechts, y vorn, z hoch."""
import numpy as np
from netz import *
import weich as W, form as F, karosse as K
from merk import gemerkt

A = np.asarray
XF = -.432                                  # Längsachse des Fahrerplatzes
XK = -.421                                  # Mitte des Kombiinstruments


def bogen(p, n=5): return A(kurve(p, n, zu=True))[:-1]


def stufe(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def verlauf(x, y): x, y = A(x, float), A(y, float); from scipy.interpolate import PchipInterpolator as Pc; g = Pc(x, y); return lambda v: g(np.clip(v, x[0], x[-1]))


# ---------------------------------------------------------------- Umrisse und Leitlinien
HUTZE = bogen([(-.612, 1.040), (-.6135, 1.110), (-.610, 1.180), (-.594, 1.236), (-.556, 1.274), (-.500, 1.294), (-.430, 1.300), (-.355, 1.296), (-.290, 1.284), (-.240, 1.268), (-.205, 1.262), (-.205, 1.16), (-.205, 1.04), (-.42, 1.035)])
OEFF = bogen([(-.578, 1.030), (-.580, 1.100), (-.577, 1.158), (-.562, 1.208), (-.528, 1.243), (-.480, 1.261), (XK, 1.265), (-.362, 1.261), (-.314, 1.243), (-.280, 1.208), (-.265, 1.158), (-.262, 1.100), (-.264, 1.030), (XK, 1.025)])
KAPSEL = bogen([(.690, 1.0420), (.733, 1.0500), (.7530, 1.080), (.7580, 1.130), (.7540, 1.188), (.7340, 1.232), (.690, 1.2490), (.650, 1.2430), (.6340, 1.218), (.6320, 1.165), (.6360, 1.098), (.6540, 1.0540)])
KAPSEL_I = bogen([(.690, 1.0655), (.7255, 1.0720), (.7400, 1.095), (.7440, 1.135), (.7400, 1.188), (.7230, 1.2235), (.688, 1.2365), (.6560, 1.2310), (.6440, 1.2100), (.6425, 1.165), (.6460, 1.105), (.6600, 1.0745)])     # Fuge um die Blende
FACH_K = A(rund([(.7325, 1.1300), (.7140, 1.1315), (.6920, 1.1235), (.6700, 1.1305), (.6530, 1.1300), (.6560, 1.0770), (.7290, 1.0770)], [.008, .004, .028, .004, .008, .018, .018]))
KNOPF_Y = 1.004                             # Vorderfläche der Düsenkapseln
YG = .961                                   # Vorderfläche des Mittelgehäuses
YK = verlauf([.600, .630, .650, .680, .740, .800, .860, .900, .950, 1.0135, 1.060], [1.02, .994, .976, .957, .938, .923, .9145, .9125, .920, .935, .962])      # Vorderfläche der Mittelkonsole
KANTE = verlauf([-.76, -.62, -.30, -.17, 0, .17, .193, .232, .278, .35, .522, .642, .689, .76], [1.056, 1.050, 1.040, 1.040, 1.040, 1.040, 1.048, 1.064, 1.086, 1.090, 1.090, 1.079, 1.070, 1.068])              # Kehle zwischen oberem und unterem Teil
KONSOLE = A(rund([(-.215, 1.054), (.215, 1.054), (.214, .93), (.201, .80), (.176, .72), (.150, .658), (.105, .638), (0, .632), (-.105, .638), (-.150, .658), (-.176, .72), (-.201, .80), (-.214, .93)], [.02, .02, .1, .1, .1, .035, .05, .2, .05, .035, .1, .1, .1]))
BLENDE = A(rund([(-.1500, .9665), (.1500, .9665), (.1690, .9500), (.1690, .8930), (.1500, .8360), (-.1500, .8360), (-.1690, .8930), (-.1690, .9500)], [.018, .018, .018, .06, .018, .018, .06, .018]))      # vorstehender Rahmen um die Ablage
DUESE = (.6930, 1.1785)                     # Mitte der runden Düsen
PILLE = (0, 1.0135, .1410, .0205, .0195)    # Klimaleiste
ABLAGE = A(rund([(-.133, .846), (.133, .846), (.145, .878), (.145, .9185), (.112, .9185), (.083, .8850), (-.064, .8850), (-.088, .9145), (-.145, .9145), (-.145, .878)], [.018, .018, .02, .010, .016, .020, .020, .020, .012, .02]))
FACH = A(rund([(-.0670, .9555), (.0800, .9555), (.0690, .8890), (-.0570, .8890)], [.010, .010, .015, .015]))


def _scheibe():
    """Unterseite der Frontscheibe nahe dem Armaturenbrett als Fläche zweiten Grades z(|x|, y)."""
    s = K.scheibe(8, 41).reshape(-1, 3); s = s[(s[:, 1] > 1.15)]; M = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y, x ** 4], -1); c = np.linalg.lstsq(M(s[:, 0], s[:, 1]), s[:, 2], rcond=None)[0]; return lambda x, y: c[0] + c[1] * np.abs(x) + c[2] * y + c[3] * x * x + c[4] * np.abs(x) * y + c[5] * y * y + c[6] * x ** 4


GLAS = _scheibe()


def koerper():
    """Abstandsfeld des Armaturenbretts ohne Einbauteile."""
    deck = W.ziehe_x(W.vieleck(rund([(1.64, 1.10), (1.64, 1.236), (1.46, 1.246), (1.30, 1.2515), (1.16, 1.2515), (1.085, 1.244), (1.052, 1.222), (1.046, 1.10)], [0, .02, .2, .2, .1, .04, .02, 0])), -.785, .785, .012)
    _h = W.vieleck(HUTZE); hutze = lambda x, y, z: W._zug(_h(x, z + .150 * (y - .985) + .16 * np.maximum(y - 1.12, 0) ** 2), y - (.978 + 1.36) / 2 - .030 * ((x - XF) / .2) ** 2 * stufe(1.10, 1.28, z), .191, .0135)
    g2 = W.rundrecht(0, 1.1680, .2265, .1165, .046); gehaeuse = lambda x, y, z: W._zug(g2(x, z + .115 * np.maximum(y - YG - .02, 0)), y - (YG + 1.30) / 2, (1.30 - YG) / 2, .0200)
    # Polster vor dem Beifahrer: Querschnitt in (y, z), an den Enden groß gerundet
    pol = W.vieleck(bogen([(1.30, 1.258), (1.16, 1.2595), (1.085, 1.256), (1.037, 1.243), (1.006, 1.217), (.990, 1.182), (.982, 1.148), (.981, 1.120), (.990, 1.101), (1.012, 1.092), (1.06, 1.088), (1.14, 1.086), (1.30, 1.09)], 4))
    pz = lambda x: (.030 * stufe(.42, .66, x) + .010 * stufe(.30, .18, x), -.014 * stufe(.56, .68, x) + 0 * x)
    polster = W.ziehe_x(pol, .12, .680, .040, pz)
    # untere Schulter über die ganze Breite, in der Mitte nach hinten gezogen; davor Knieraum und Handschuhfach
    un = W.vieleck(rund([(1.034, 1.106), (1.004, 1.090), (.993, 1.066), (.992, 1.036), (.997, .985), (1.004, .930), (1.016, .870), (1.034, .822), (1.075, .806), (1.24, .800), (1.24, 1.106)], [.02, .024, .03, .06, .2, .2, .1, .028, .03, 0, 0]))
    def unten(x, y, z): a = np.abs(x); y1 = y + .040 * stufe(.38, .17, a) - .014 * stufe(.52, .76, a); z1 = z - (KANTE(x) - 1.090) * stufe(.86, 1.05, z); return W._zug(un(y1, z1), x, .768, .018)
    bl = W.vieleck(BLENDE); blende = lambda x, y, z: W._zug(bl(x, z), y - (YK(z) - .0045 + 1.0) / 2, (1.0 - YK(z) + .0045) / 2, .0040) * .92
    kon = W.vieleck(KONSOLE); konsole = lambda x, y, z: W._zug(kon(x, z), y - (YK(z) + 1.26) / 2, (1.26 - YK(z)) / 2, .020) * .92
    ka = W.vieleck(KAPSEL); kapsel = lambda x, y, z: W._zug(ka(np.abs(x), z), y - (KNOPF_Y + 1.26) / 2, (1.26 - KNOPF_Y) / 2, .013)
    oben = W.plus(.050, deck, polster); oben = W.plus(.034, oben, hutze); oben = W.plus(.030, oben, gehaeuse); oben = W.plus(.026, oben, kapsel, W.kasten((-.665, 1.040, 1.020), (-.580, 1.30, 1.246), .02))
    tief = W.plus(.006, W.plus(.050, unten, konsole), blende); return W.plus(.022, oben, tief)


def brett_feld(k=None):
    """Körper mit allen Öffnungen."""
    k = k or koerper(); oe = W.vieleck(OEFF); tr = lambda x, y, z: W._zug(oe(x, z) + .16 * np.maximum(y - .985, 0), y - (.90 + 1.0755) / 2, (1.0755 - .90) / 2, .004)
    lu = lambda x, z: W.rundrecht(.1790, 1.1665, .0245, .0830, .0205)(np.abs(x), z); luft = W.ziehe_y(lu, .90, 1.05, .002)
    kp = W.rundrecht(*PILLE); klima = lambda x, y, z: W._zug(kp(x, z), y - (.85 + YK(z) + .0165) / 2, (YK(z) + .0165 - .85) / 2, .003)
    ab = W.vieleck(ABLAGE); ablage = W.ziehe_y(ab, .85, 1.030, .004); fa = W.vieleck(FACH); fach = W.ziehe_y(fa, .85, .9125 + .036, .004)
    ra = W.vieleck(FACH_K); reste = W.ziehe_y(lambda u, v: ra(np.abs(u), v), .88, 1.070, .004); duese = W.ziehe_y(lambda u, v: np.hypot(np.abs(u) - DUESE[0], v - DUESE[1]) - .0425, .88, 1.07, .002)
    hk = W.rundrecht(0, .696, .0225, .0300, .0215); haken = lambda x, y, z: W._zug(hk(x, z), y - (.85 + YK(z) + .022) / 2, (YK(z) + .022 - .85) / 2, .004)
    f = W.minus(.008, k, tr); f = W.minus(.004, f, luft); f = W.minus(.005, f, klima); f = W.minus(.008, f, ablage, fach); f = W.minus(.006, f, reste); f = W.minus(.004, f, duese); f = W.minus(.008, f, haken); gl = GLAS
    return lambda x, y, z: np.maximum(f(x, y, z), (z - gl(x, y) + .010) * .8)


LO, HI = (-.80, .885, .612), (.80, 1.645, 1.325)


def brett_netz(h=.004, ziel=36000):
    f = fach_ausschnitt(feld_()); vorn = lambda P: ((P[:, 1] < 1.235) & (P[:, 1] < 1.10 + .3 * np.maximum(P[:, 2] - .80, 0))) | (P[:, 2] > 1.21) | ((np.abs(P[:, 0]) > .74) & (P[:, 2] > .85)); return W.netzhaut(f, LO, HI, h, ziel, 'c_oben', vorn), f


# ---------------------------------------------------------------- Handschuhfachdeckel, Fugen, Lagen auf der Oberfläche
from functools import lru_cache
DECKEL = bogen([(.2020, .845), (.2060, .920), (.2180, .9640), (.2480, .9890), (.2900, 1.0050), (.3970, 1.0225), (.5400, 1.0385), (.6600, 1.0440), (.7200, 1.0462), (.7330, 1.0400), (.7360, .980), (.7330, .880), (.7230, .8330), (.6900, .8250), (.45, .8210), (.2300, .8180), (.2060, .8230)], 5)
AIRBAG = [(.2700, 1.2580), (.2640, 1.2420), (.2600, 1.2090), (.2625, 1.1750), (.2705, 1.1450), (.2860, 1.1325), (.3300, 1.1312), (.3840, 1.1312), (.50, 1.1313), (.5830, 1.1318), (.6030, 1.1370), (.6090, 1.1500), (.6050, 1.1720), (.5930, 1.2010), (.5800, 1.2200), (.5600, 1.2470), (.5450, 1.2580)]


@lru_cache(None)
def koerper_(): return koerper()


@lru_cache(None)
def feld_(): return brett_feld(koerper_())


def auf_brett(P, ri=(0, 1, 0), y0=.86):
    """(x, z) → Punkte und Normalen auf der geschlossenen Oberfläche, von hinten (Fahrersicht) geworfen."""
    P = A(P, float).reshape(-1, 2); f = koerper_(); Q = np.c_[P[:, 0], np.full(len(P), y0), P[:, 1]]; r = einheit(A(ri, float))
    for _ in range(90): Q = Q + r * np.maximum(f(Q[:, 0], Q[:, 1], Q[:, 2]), 0)[:, None] * .85
    return Q, einheit(W.gradient(f, Q))


@gemerkt('brett', 'karosse')
def lage(x, z):
    """Rahmen auf der Oberfläche: u nach rechts, v nach oben, w nach außen (zum Fahrer)."""
    P, N = auf_brett([(x, z)]); n = N[0]; u = einheit(np.cross((0, 0, 1.), n)); return rahmen(P[0], u, np.cross(n, u))


def band(P, N, b, mat, hoch=.0004, zu=False):
    """Schmales Band der Breite b entlang der Punkte P mit Normalen N, hoch über der Fläche."""
    P, N = A(P, float), A(N, float); t = einheit((np.roll(P, -1, 0) - np.roll(P, 1, 0)) if zu else np.gradient(P, axis=0)); q = einheit(np.cross(t, N)); L, R = P + q * b / 2 + N * hoch, P - q * b / 2 + N * hoch; m = len(P); i = np.arange(m if zu else m - 1); j = (i + 1) % m; T = np.r_[np.c_[i, j, j + m], np.c_[i, j + m, i + m]]; Q = np.r_[L, R]; g = np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]); T = T if (g * N[T[:, 0] % m]).sum() > 0 else T[:, [0, 2, 1]]; return Netz().dazu(Q, T, mat, np.r_[N, N])


def dicht(p, d=.006, zu=False):
    """Linienzug mit höchstens d Abstand."""
    p = A(p, float); p = np.r_[p, p[:1]] if zu else p; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(2, int(np.ceil(s[-1] / d)) + 1); t = np.linspace(0, s[-1], n); q = np.stack([np.interp(t, s, p[:, i]) for i in range(p.shape[1])], 1); return q[:-1] if zu else q


def fuge(p, b=.0013, zu=False, mat='c_fuge', hoch=.0005, glanz=True):
    """Fuge auf dem Armaturenbrett entlang (x, z): dunkle Linie mit feiner heller Unterkante."""
    P, N = auf_brett(dicht(p, zu=zu)); n = band(P, N, b, mat, hoch, zu)
    if glanz: Q, M = auf_brett(dicht(A(p, float) + [0, -b * .85], zu=zu)); n += band(Q, M, b * .55, 'c_licht', hoch * .8, zu)
    return n


@gemerkt('brett', 'karosse')
def deckel():
    """Handschuhfachdeckel als Schale aus der Oberfläche: (Netz, Drehpunkt)."""
    k = koerper_(); um = W.vieleck(DECKEL); mu = W.vieleck(rund([(.2915, .9660), (.3800, .9705), (.3925, .9630), (.3880, .9450), (.3000, .9415), (.2890, .9480)], [.006, .010, .008, .008, .006, .006])); f = lambda x, y, z: -W._min(-W._min_max(k(x, y, z) - .0006, um(x, z) + .0012, .004), k(x, y, z) + .0120, .002)
    g = W.minus(.005, f, lambda x, y, z: np.maximum(mu(x, z), -(k(x, y, z) + .0090))); n = W.netzhaut(g, (.185, .90, .80), (.75, 1.12, 1.065), .004, 3600, 'c_oben'); return n, A([.47, 1.085, .826])


def fach_ausschnitt(f):
    """Öffnung des Handschuhfachs im Körper."""
    um = W.vieleck(DECKEL); return W.minus(.002, f, lambda x, y, z: np.maximum(um(x, z), y - 1.075 - 0 * x))
