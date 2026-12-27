"""Lenkrad des Vito ab 2024: Lederkranz, Prallplatte mit Stern, glänzende Flügel mit Tastfeldern, doppelte untere Speiche, Lenksäulenverkleidung, Hebel.

Ebene des Lenkrads: u rechts, v oben, w zum Fahrer; Maße aus dem Pressefoto in dieser Ebene gemessen."""
import numpy as np
from shapely.geometry import Polygon, Point
from netz import *
import weich as W
from merk import gemerkt

A = np.asarray
XF = -.432
LR_NEIG = 26.5
LRO = A([XF, .800, 1.155])
LRM = rahmen(LRO, (1, 0, 0), (0, np.sin(np.radians(LR_NEIG)), np.cos(np.radians(LR_NEIG))))                    # w zeigt zum Fahrer
LR_ACHSE = LRM[:3, 2]
R = .1745                                   # Kranzmitte
NABE = (.0015, -.0195)                      # Mitte der Prallplatte


def spiegle(p): p = A(p, float); return np.r_[p, (p * [-1, 1])[::-1]]


FLUEGEL = [(0, .030), (-.0560, .0300), (-.0620, .0205), (-.0735, .0190), (-.0826, .0178), (-.1337, .0168), (-.1420, .0100), (-.1685, -.0270), (-.1672, -.0325), (-.1364, -.0366), (-.1080, -.0400), (-.0930, -.0470), (-.0820, -.0545), (-.0568, -.0745), (-.0275, -.0905), (0, -.0952)]
FELD_L = [(-.1325, .0150), (-.0832, .0155), (-.0862, .0060), (-.1030, -.0378), (-.1360, -.0350), (-.1650, -.0312), (-.1625, -.0250)]


def kranz_leder():
    """Kranz mit Daumenauflagen, Prallplatte und doppelte untere Speiche als eine weiche Form."""
    def kranz(x, y, z):
        q = np.hypot(x, y); w = np.degrees(np.arctan2(y, np.abs(x))); g = 1 + .055 * np.exp(-((w - 26) / 13) ** 4) + .03 * np.exp(-((w + 14) / 14) ** 4); a, b = (q - R) / (.0150 * g), (z + .0005) / (.0168 * g); k0 = np.sqrt(a * a + b * b); k1 = np.sqrt((a / (.0150 * g)) ** 2 + (b / (.0168 * g)) ** 2); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    daumen = W.gespiegelt(W.stab((-.1580, .046, -.003), (-.1360, .030, -.0070), .0135, .0100)); unten = W.gespiegelt(W.stab((-.168, -.020, -.006), (-.150, -.018, -.0100), .0095, .0060))
    f = W.plus(.046, kranz, daumen); f = W.plus(.024, f, unten)
    sp = W.vieleck(rund([(-.0300, -.074), (.0300, -.074), (.0285, -.125), (.0300, -.176), (-.0300, -.176), (-.0285, -.125)], [0, 0, .09, 0, 0, .09])); speiche = lambda x, y, z: W._zug(sp(x, y), z + .0060 - .0028 * np.exp(-((np.abs(x) - .0125) / .0055) ** 2), .0090, .0060)
    f = W.plus(.020, f, speiche); nut = W.vieleck(rund([(-.0078, -.060), (.0078, -.060), (.0066, -.1660), (-.0066, -.1660)], [0, 0, .0062, .0062])); f = W.minus(.0035, f, lambda x, y, z: W._zug(nut(x, y), z - .0105, .0115, .003))
    return f


def nabe():
    def f(x, y, z): r = np.hypot(x - NABE[0], y - NABE[1]); return W._zug(r - .0725, z + .0200 + 2.55 * r * r, .0350, .0170)
    return f


@gemerkt('volant', 'brett', 'karosse', 'anbau')
def lenkrad():
    """Alles, was mit dem Lenkrad dreht, in der Ebene des Lenkrads."""
    f = kranz_leder(); n = W.netzhaut(f, (-.200, -.200, -.026), (.200, .200, .026), .0030, 9000, 'leder'); g = nabe(); q = W.netzhaut(g, (-.08, -.10, -.060), (.08, .06, .022), .0028, 2200, 'c_nabe'); q = q.auswahl(q.P[q.T].mean(1)[:, 2] > -.034); n += q
    # Nähte: ringsum an den Griffzonen und an der unteren Speiche
    for i, c in ((1, .107), (1, -.107), (0, .0305), (0, -.0305)):
        for s in ((1, -1) if i == 1 else (-1,)):
            o = A([s * np.sqrt(R * R - c * c), c, 0]) if i == 1 else A([c, -np.sqrt(R * R - c * c), 0]); e = A([1., 0, 0]) if i == 1 else A([0, 1., 0]); a = np.linspace(0, 2 * np.pi, 49)[:-1]; k = 1 / abs((o / R) @ e); P = o + np.outer(np.cos(a), e) * .0150 * k + np.outer(np.sin(a), (0, 0, 1.)) * .0168
            for _ in range(16): P = W.anlegen(f, P, 1); P[:, i] = c
            n += B_band(P, einheit(W.gradient(f, P)), .0011, 'c_fuge', .0003)
    # glänzende Flügel, die unter der Prallplatte durchlaufen
    fl = Polygon(rund(spiegle(FLUEGEL[1:-1]), [0, .006, 0, 0, .006, .010, .004, .004, .02, .02, .012, .02, .03, .04] + [.04, .03, .02, .012, .02, .02, .004, .004, .010, .006, 0, 0, .006, 0])).buffer(0); h = lambda x, y: -.0115 + .175 * np.maximum(np.abs(x) - .083, 0) - .010 * np.exp(-((np.abs(x) - .062) / .018) ** 2) * (y < .1)
    for q in polys(fl.difference(Point(*NABE).buffer(.0560, 24))): n += kissen('i_glanz', q, h, .0085, -.0060, .0036, .0070)
    # Tastfelder auf den Flügeln
    for s in (1, -1): p = rund(FELD_L, [.0045, .005, .02, .0035, .03, .0035, .006]); p = p if s > 0 else (p * [-1, 1])[::-1]; n += kissen('c_feld', Polygon(p).buffer(0), h, .0100, .0060, .0011, .0060)
    # Stern im Ring auf dunklem Grund
    o = (NABE[0] - .0015, -.0180); hs = .0130
    n.dreh('i_chrom', [(.0338, hs - .0030), (.0338, hs + .0012), (.0345, hs + .0024), (.0356, hs + .0028), (.0366, hs + .0022), (.0372, hs + .0006), (.0372, hs - .0040)], ort=(*o, 0), n=56, winkel=60); n.prisma('c_nabe', Point(*o).buffer(.0342, 24), hs - .004, hs - .0004, 0, unten=False)
    from anbau import stern
    n.anhang(stern(.0350, 0, 0, 'i_chrom', .0042), rahmen((*o, hs - .0004), (-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    return n


@gemerkt('volant', 'brett', 'karosse', 'anbau')
def griffleder(nu=15, nv=15):
    """Hauchdünne Lage mit den Löchern des Griffleders links und rechts zwischen den Nähten (Stoff 'leder_loch', Bild wiederholt sich alle 12 mm)."""
    f = kranz_leder(); w0 = np.arcsin(.1055 / R); n = Netz()
    for s in (1, -1):
        w = np.linspace(-w0, w0, nu); t = np.radians(np.linspace(-62, 206, nv)); q = np.stack([np.stack([s * np.cos(a) * (R + .0150 * np.cos(t)), np.sin(a) * (R + .0150 * np.cos(t)), .0168 * np.sin(t)], -1) for a in w]); P = W.anlegen(f, q.reshape(-1, 3), 8); N = einheit(W.gradient(f, P)); u, v = np.meshgrid(w * R / .012, t * .0160 / .012, indexing='ij'); n.flaeche('leder_loch', (P + N * .00022).reshape(nu, nv, 3), uv=np.stack([u, v], -1), nach=(0, 0, 1), winkel=80)
    return n


def B_band(P, N, b, mat, hoch): from brett import band; return band(P, N, b, mat, hoch, True)


FLH = lambda x: -.0115 + .175 * max(abs(x) - .083, 0) + .0068 + .0032      # Höhe der Tastfeldfläche über der Lenkradebene bei x


@gemerkt('volant', 'brett', 'karosse')
def lenksaeule():
    """Verkleidung der Lenksäule (steht fest): obere und untere Schale."""
    um = W.vieleck(rund([(-.0600, -.1330), (.0600, -.1330), (.0735, -.0800), (.0745, .0300), (.0560, .0480), (-.0560, .0480), (-.0745, .0300), (-.0735, -.0800)], [.018, .018, .05, .02, .02, .02, .02, .05])); f = lambda x, y, z: W._zug(um(x, y + .10 * (z + .05)), z + .155, .105, .014); n = W.netzhaut(f, (-.085, -.160, -.265), (.085, .080, -.045), .0045, 2600, 'c_mitte'); c = n.P[n.T].mean(1); n = n.auswahl(c[:, 2] > -.250)
    x = np.linspace(-.0755, .0755, 25); P = np.c_[x, np.full(25, -.0800), np.full(25, -.040)]
    for _ in range(60): P[:, 2] -= np.maximum(f(P[:, 0], P[:, 1], P[:, 2]), 0) * .8
    N = einheit(W.gradient(f, P)); n += __import__('brett').band(P[1:-1], N[1:-1], .0016, 'c_fuge', .0005); return n.kopie(LRM)


@gemerkt('volant', 'brett', 'karosse')
def hebel_links():
    """Kombihebel (Blinker, Fernlicht, Wischer): Netz, Drehpunkt. Schwarzer Schaft, silbergraue Spitze."""
    R_ = LRM[:3, :3]; o = LRO + R_ @ A([-.060, .030, -.068]); e = LRO + R_ @ A([-.166, .0335, -.054]); d = e - o; l = float(np.linalg.norm(d)); m = rahmen(o, d / l, LRM[:3, 1])
    fo = W.vieleck(rund([(0, -.0065), (.055, -.0075), (l - .02, -.0085), (l, -.0070), (l + .002, .0050), (l - .012, .0085), (.055, .0075), (0, .0065)], [0, .03, .02, .003, .004, .012, .03, 0])); f = lambda x, y, z: W._zug(fo(x, y), z, .0075 + 0 * x, .0055); c = l - .034; n = W.netzhaut(lambda x, y, z: np.maximum(f(x, y, z) + .0004, x - c + .0004), (.004, -.014, -.012), (l + .008, .014, .012), .0018, 700, 'c_unten'); n += W.netzhaut(lambda x, y, z: np.maximum(f(x, y, z), c + .0004 - x), (.004, -.014, -.012), (l + .008, .014, .012), .0018, 700, 'c_silber'); return n.kopie(m), o


@gemerkt('volant', 'brett', 'karosse')
def hebel_rechts():
    """DIRECT SELECT-Wählhebel rechts am Lenkrad: flacher grauer Hebel mit schräger Spitze."""
    R_ = LRM[:3, :3]; o = LRO + R_ @ A([.060, .030, -.068]); e = LRO + R_ @ A([.170, .0405, -.054]); d = e - o; l = float(np.linalg.norm(d)); m = rahmen(o, d / l, LRM[:3, 1])
    fo = W.vieleck(rund([(0, -.0070), (.055, -.0085), (l - .012, -.0100), (l + .004, .0085), (l - .010, .0100), (.055, .0080), (0, .0070)], [0, .03, .006, .003, .02, .03, 0])); f = lambda x, y, z: W._zug(fo(x, y), z, .0065, .0050); n = W.netzhaut(f, (.004, -.014, -.012), (l + .010, .014, .012), .0018, 1400, 'c_mitte'); return n.kopie(m), o


@gemerkt('volant', 'brett', 'karosse')
def paddel(s):
    """Schaltwippe hinter dem Lenkrad (dreht mit): s = 1 rechts (hoch), −1 links (runter)."""
    f = Polygon([(s * a, b) for a, b in rund([(.112, .026), (.138, .046), (.150, .036), (.150, .006), (.112, .002)], .007)]).buffer(0); return Netz().prisma('paddel', f, -.034, -.030, .001).kopie(LRM)
