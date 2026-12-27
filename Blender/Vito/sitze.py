"""Sitze des Vito Tourer: Fahrersitz, Beifahrer-Doppelsitz, Einzelsitze der hinteren Reihen mit Gurten. Polster als weiche Formen mit Nähten.

Sitz-Koordinaten: x rechts, y nach vorn, z hoch; Ursprung auf dem Boden unter der Mitte des hinteren Kissenrandes."""
import numpy as np
from functools import lru_cache
from shapely.geometry import Polygon, box
from netz import *
import weich as W
from brett import bogen, stufe, verlauf
from merk import gemerkt

A = np.asarray
SPALTE, REIHE = .01425, .0062               # Webmuster: Spaltenbreite, Reihenhöhe
KACHEL = (16 * SPALTE, 32 * REIHE)


def _feld(um, H, boden, k=.05, kb=.03, naht=None, tief=.0055, breit=.0062):
    """Polster: Umriss um(x, y), Oberseite H(x, y), Unterseite boden(x, y); naht(x, y) = Abstand zur Nahtlinie."""
    def f(x, y, z):
        h = H(x, y)
        if naht is not None: h = h - tief * np.exp(-(naht(x, y) / breit) ** 2)
        d = um(x, y) - .010 * np.exp(-((z - h * .5) / (.35 * np.maximum(h, .03))) ** 2); return W._min_max(W._min_max((z - h) * .88, d * .95, k), boden(x, y) - z, kb)
    return f


def _stoff(n, form, v, richt):
    """Mittelteil entlang der Naht ausschneiden und mit dem Webmuster belegen. v(P) = Weg längs, richt(N) = Seite, die zum Mittelteil gehören darf."""
    w = richt(n.N)[n.T].all(1); a, r = n.auswahl(w), n.auswahl(~w); m, q = schneide(a, form, lambda P: np.c_[P[:, 0], v(P)])[:2]; m = m.umbenannt(s_rand='s_mitte'); m.setze(U=np.c_[m.P[:, 0] / KACHEL[0] + .5, v(m.P) / KACHEL[1]]); r += q; r += m; return r


def kissen(b, l, h, wulst=.030, mitte=.200, lippe=.016, h_=.0065, ziel=2600, r=.055, tuch=True):
    """Sitzkissen b × l × h, Unterseite z = 0, Länge entlang +y; mitte = halbe Breite des Mittelteils."""
    um = W.rundrecht(0, l / 2, b / 2, l / 2, r); H = lambda x, y: h + wulst * stufe(mitte - .030, mitte + .030, np.abs(x)) + lippe * stufe(l * .40, l * .86, y) - .014 * stufe(l * .80, l, y) - .010 * np.exp(-((y - l * .34) / .12) ** 2) * (1 - stufe(0, mitte, np.abs(x)))
    pan = box(-mitte, .040, mitte, 9).buffer(-.03).buffer(.03); quer = lambda x, y: np.where(np.abs(x) < mitte, y - l * .60, 1.)
    naht = lambda x, y: np.minimum(np.abs(W.rundrecht(0, l, mitte, l - .040, .03)(x, y)), np.abs(quer(x, y))); f = _feld(um, H, lambda x, y: 0 * x, .060, .030, naht); n = W.netzhaut(f, (-b / 2 - .02, -.02, -.012), (b / 2 + .02, l + .025, h + wulst + lippe + .02), h_, ziel, 's_rand', lambda P: P[:, 2] > .012)
    ob = h + lippe - .014; v = lambda P: P[:, 1] + np.maximum(ob - .012 - P[:, 2], 0) * (P[:, 1] > l * .75); return _stoff(n, box(-mitte, .040, mitte, l + h - .055).buffer(-.02).buffer(.02), v, lambda N: (N[:, 2] > -.05) & (N[:, 1] > -.6)) if tuch else n


def lehne(b, l, t=.105, wulst=.045, mitte=.150, schulter=.80, h_=.0065, ziel=3400, tuch=True, tasche=True):
    """Rückenlehne: x quer, y nach oben, z nach vorn (zum Sitzenden). Vorderseite gepolstert, Rücken glatt bezogen."""
    B = b / 2; um = W.vieleck(bogen([(-B * .90, .030), (-B * .97, .14), (-B, .30), (-B * .97, l * .68), (-B * .88, l * .84), (-B * schulter, l * .935), (-B * schulter * .72, l * .992), (0, l), (B * schulter * .72, l * .992), (B * schulter, l * .935), (B * .88, l * .84), (B * .97, l * .68), (B, .30), (B * .97, .14), (B * .90, .030), (B * .60, .004), (0, 0), (-B * .60, .004)], 6), .0015)
    ho = verlauf([0, .10, .30, .45, l], [.55, 1., 1., .60, .25]); H = lambda x, y: t * .62 + wulst * ho(y) * stufe(mitte - .035, mitte + .035, np.abs(x)) + .012 * np.exp(-((y - .16) / .10) ** 2) - .012 * stufe(l * .72, l, y) - .008 * np.exp(-((y - .40) / .12) ** 2) * (1 - stufe(0, mitte, np.abs(x)))
    pa = Polygon(A(rund([(-mitte, .030), (mitte, .030), (mitte, l * .70), (mitte * .80, l * .935), (-mitte * .80, l * .935), (-mitte, l * .70)], [.02, .02, .10, .03, .03, .10]))); pn = W.vieleck(A(pa.exterior.coords)[:-1], .0015); quer = lambda x, y: np.where(np.abs(x) < mitte, np.minimum(np.abs(y - .235), np.abs(y - l * .74)), 1.); naht = lambda x, y: np.minimum(np.abs(pn(x, y)), quer(x, y))
    ru = lambda x, y: -t * .38 + .010 * np.exp(-(x / (B * .8)) ** 4) * 0 + .018 * stufe(l * .6, l, y); f = _feld(um, H, ru, .050, .040, naht)
    if tasche: ta = W.rundrecht(0, .230, B * .66, .130, .03); f0 = f; f = lambda x, y, z: W._min(f0(x, y, z), W._zug(ta(x, y), z + t * .38 + .004, .010, .006), .010)
    n = W.netzhaut(f, (-B - .02, -.02, -t * .38 - .03), (B + .02, l + .02, t * .62 + wulst + .03), h_, ziel, 's_rand'); return _stoff(n, pa, lambda P: P[:, 1], lambda N: N[:, 2] > .05) if tuch else n


def kopfstuetze(b=.262, h=.170, t=.092, ziel=900):
    """Kopfstütze mit zwei Stangen: x quer, y nach oben, z nach vorn; Ursprung an der Oberkante der Lehne."""
    um = W.vieleck(bogen([(-b * .43, .040), (-b * .49, .075), (-b * .50, .13), (-b * .47, .040 + h * .82), (-b * .38, .040 + h * .97), (0, .040 + h), (b * .38, .040 + h * .97), (b * .47, .040 + h * .82), (b * .50, .13), (b * .49, .075), (b * .43, .040), (b * .30, .030), (0, .028), (-b * .30, .030)], 5), .0015); bi = lambda x, y: .10 * (y - .04) + .9 * x * x
    H = lambda x, y: t * .55 + bi(x, y) - .010 * stufe(.10, .04 + h, y); f = _feld(um, H, lambda x, y: -t * .45 + bi(x, y) * .8 + .012 * stufe(.10, .04 + h, y), .045, .045, lambda x, y: um(x, y) + .028, .0030, .005); n = W.netzhaut(f, (-b / 2 - .02, .01, -t * .45 - .02), (b / 2 + .02, .06 + h, t * .55 + .07), .006, ziel, 's_rand')
    for s in (-1, 1): n.zylinder('i_chrom', (s * .068, -.05, 0), (s * .068, .06, .004), .0058, n=12); n.zylinder('i_schwarz', (s * .068, -.012, 0), (s * .068, .007, 0), .0135, n=16, fase=.003)
    return n


AUFRECHT = rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1))                                    # Lehnen-Koordinaten → Sitz: y nach oben, z nach vorn


def gurtschloss(n, x, y, z, rot=True):
    n.quader('i_schwarz', (.026, .030, .075), (x, y, z), .006); n.quader('i_rot' if rot else 'i_schwarz', (.020, .012, .010), (x, y + .008, z + .036), .003)


GURT = [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)]


@gemerkt('sitze', 'brett', 'karosse')
def sitz_hinten():
    """Einzelsitz der Fahrgastreihen (Breite 47 cm) auf Metallfuß, Gurt oben links an der Lehne."""
    n = Netz(); b = .462; n.anhang(kissen(b, .495, .118, .018, .188, .012, .010, 760, .05), verschiebe(0, .005, .268) @ drehe('x', 3)); ml = verschiebe(0, .060, .325) @ drehe('x', 15); n.anhang(lehne(b, .640, .100, .026, .155, .80, .010, 1250), ml @ AUFRECHT); n.anhang(kopfstuetze(.250, .150, .085, 420), ml @ verschiebe(0, .006, .622) @ AUFRECHT)
    # Fuß: zwei Blechstützen mit Querrohren, Schienenfuß
    for s in (-1, 1):
        f = Polygon(rund([(.045, 0), (.420, 0), (.440, .03), (.370, .265), (.085, .265), (.030, .03)], [.01, .01, .02, .03, .03, .02])); g = Polygon(rund([(.110, .055), (.365, .055), (.325, .215), (.130, .215)], .03)); n.prisma('s_fuss', f.difference(g), -.010, .010, .004, mx=rahmen((s * .165, 0, .004), (0, 1, 0), (0, 0, 1)))
        n.quader('i_schwarz', (.040, .43, .012), (s * .165, .235, .006), .004)
    n.zylinder('s_fuss', (-.17, .10, .245), (.17, .10, .245), .014, n=10); n.zylinder('s_fuss', (-.17, .36, .245), (.17, .36, .245), .014, n=10); n.quader('i_schwarz', (b * .90, .43, .03), (0, .245, .270), .01)
    # Gurt: Umlenkung an der Lehne, Band seitlich, Schloss
    o = lambda x, y, z: tuple((ml @ A([x, y, z, 1]))[:3]); n.quader('i_schwarz', (.060, .055, .035), o(-.165, .005, .600), .010); n.zug('gurt', GURT, [o(-.165, .040, .592), o(-.180, .094, .45), o(-.205, .104, .20), (-.236, .13, .40), (-.238, .10, .31)], oben=(0, 1, .2)); gurtschloss(n, .222, .13, .385); return n


@gemerkt('sitze', 'brett', 'karosse')
def sitz_fahrer():
    """Fahrersitz (Komfortsitz) mit Sitzkasten und Verstellhebeln."""
    n = Netz(); b = .520; n.anhang(kissen(b, .530, .140, .030, .205, .016, .0058, 3000), verschiebe(0, 0, .285) @ drehe('x', 4)); ml = verschiebe(0, .072, .392) @ drehe('x', 17); n.anhang(lehne(b, .640, .120, .046, .158, .80, .0062, 4200), ml @ AUFRECHT); n.anhang(kopfstuetze(.268, .178, .096, 1100), ml @ verschiebe(0, .010, .624) @ AUFRECHT)
    n.quader_mm('c_unten', (-.228, .012, -.01), (.228, .476, .206), .022); n.quader_mm('i_schwarz', (-.236, .020, .200), (.236, .470, .322), .010); n.prisma('i_schwarz', rrecht(-.165, .035, .165, .165, .018), -.004, .0015, .001, mx=rahmen((0, .476, 0), (-1, 0, 0), (0, 0, 1)), unten=False)
    # Seitenblenden mit Hebeln
    bl = bogen([(-.020, .245), (.010, .222), (.250, .214), (.470, .220), (.505, .245), (.500, .285), (.440, .322), (.240, .338), (.050, .352), (-.030, .332)], 5)
    for s in (-1, 1): f = W.ziehe_x(W.vieleck(bl), s * .242, s * .272, .010); n += W.netzhaut(f, (min(s * .23, s * .285), -.05, .20), (max(s * .23, s * .285), .53, .37), .007, 420, 'c_unten')
    for y0, y1, z in ((.300, .405, .262), (.165, .262, .268)): n.quader('c_mitte', (.018, y1 - y0, .022), (-.278, (y0 + y1) / 2, z), .008)
    n.zylinder('c_mitte', (-.268, .065, .292), (-.300, .065, .292), .029, n=24, fase=.005); gurtschloss(n, .272, .05, .455); return n


@gemerkt('sitze', 'brett', 'karosse')
def armlehne():
    """Klappbare Armlehne am Fahrersitz: Netz und Drehpunkt (Sitz-Koordinaten)."""
    um = W.vieleck(bogen([(-.034, .030), (-.036, .12), (-.036, .30), (-.030, .352), (0, .366), (.030, .352), (.036, .30), (.036, .12), (.034, .030), (.022, -.018), (0, -.028), (-.022, -.018)], 5)); f = _feld(um, lambda x, y: .062 - .010 * stufe(.22, .36, y) - 3. * x * x, lambda x, y: .008 * stufe(.20, .36, y), .026, .026, lambda x, y: um(x, y) + .017, .0022, .004); n = W.netzhaut(f, (-.05, -.045, -.012), (.05, .385, .078), .0055, 900, 's_rand').kopie(verschiebe(.306, .085, .648)); n.zylinder('i_schwarz', (.262, .088, .680), (.274, .088, .680), .030, n=22, fase=.004); return n, A([.300, .088, .680])


@gemerkt('sitze', 'brett', 'karosse')
def doppelsitz():
    """Beifahrer-Doppelsitz: eine Sitzbank, zwei Lehnen und Kopfstützen auf dem Sitzkasten."""
    n = Netz(); B = .800; k = kissen(.396, .520, .132, .018, .158, .014, .0065, 1900, .050); le = lehne(.392, .640, .108, .028, .135, .84, .0068, 2700); ko = kopfstuetze(.250, .168, .092, 800)
    for s in (-1, 1): x = s * .199; n.anhang(k, verschiebe(x, 0, .285) @ drehe('x', 4)); ml = verschiebe(x, .068, .385) @ drehe('x', 16); n.anhang(le, ml @ AUFRECHT); n.anhang(ko, ml @ verschiebe(0, .008, .624) @ AUFRECHT)
    n.quader_mm('c_unten', (-B / 2 + .030, .012, -.01), (B / 2 - .030, .478, .286), .022); n.quader_mm('i_schwarz', (-B / 2 + .040, .025, .270), (B / 2 - .040, .465, .312), .008); r_ = rahmen((0, .478, 0), (-1, 0, 0), (0, 0, 1)); n.prisma('c_unten', rrecht(-.315, .035, .315, .245, .016), -.004, .0045, .0020, mx=r_, unten=False); n.prisma('i_schwarz', rrecht(-.045, .205, .045, .229, .008), .003, .0062, .001, mx=r_, unten=False); gurtschloss(n, -.012, .07, .435); gurtschloss(n, .025, .07, .435); o = verschiebe(-.199, .068, .385) @ drehe('x', 16); q = lambda a, b_, c: tuple((o @ A([a, b_, c, 1]))[:3]); n.quader('i_schwarz', (.055, .05, .035), q(.13, -.005, .612), .010); n.zug('gurt', GURT, [q(.13, .040, .602), q(.140, .090, .45), q(.165, .098, .15), (-.03, .12, .44)], oben=(0, 1, .2)); return n


# Anordnung: (x, y) des hinteren Kissenrandes auf dem Boden; Reihenfolge = Reihenfolge der Fahrgastplätze
ZB = .405
FAHRER = (-.432, .285)
DOPPEL = (.405, .285)
REIHE1 = [(-.500, -.690), (-.030, -.690), (.455, -.690)]
REIHE2 = [(-.478, -1.600), (.000, -1.600), (.478, -1.600)]
