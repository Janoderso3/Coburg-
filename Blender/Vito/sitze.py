"""Sitze des Vito Tourer: Fahrersitz, Beifahrer-Doppelsitz, Einzelsitze der hinteren Reihen mit Gurten.

Sitz-Koordinaten: x rechts, y nach vorn, z hoch; Ursprung auf dem Boden unter der Mitte des hinteren Kissenrandes."""
import numpy as np
from shapely.geometry import Polygon
from netz import *

A = np.asarray


def polster(b, l, h, wulst=.022, r=.035, einsatz=(.62, .06, .10), woelb=.012, nu=21, nv=17, spitz=0., stoff_rand='s_rand', stoff_mitte='s_mitte'):
    """Kissen b × l × h mit Seitenwülsten und abgesetztem Mittelteil. Unterseite z = 0, Länge entlang +y ab 0. spitz: Verjüngung nach vorn."""
    n = Netz(); eb, e0, e1 = einsatz; e = max(eb, 1e-3); m = max(3, nu // 5)
    u = np.r_[np.linspace(0, e, m + 1), (np.linspace(e, 1, 6)[1:] if e < .9 else [1])]; u = np.r_[-u[:0:-1], u]; nu = len(u); r1 = r * 1.0
    V = np.r_[0, r1 * .10, r1 * .30, r1 * .62, r1, np.linspace(max(e0, r1 * 1.2), l - max(e1, r1 * 1.2), max(4, nv - 10)), l - r1, l - r1 * .62, l - r1 * .30, l - r1 * .10, l]; V = np.unique(np.round(V, 6)); nv = len(V); P = np.zeros((nv, nu + 6, 3))
    for j, v in enumerate(V):
        a = min(v, l - v); k = np.sqrt(max(0, 1 - (1 - min(a / r, 1)) ** 2)); ein = r * .45 * (1 - k); B = b / 2 * (1 - spitz * v / l) - ein; H = h - r * (1 - k)
        x = u * (B - r * .30); t = np.abs(u); w = wulst * (np.clip((t - e) / (1 - e), 0, 1) ** .7) * k; w = w - .006 * np.exp(-((t - e) / .035) ** 2) * k + woelb * (1 - np.clip(t / e, 0, 1) ** 2) * np.sin(np.pi * np.clip(v / l, 0, 1)) ** .6
        w = w - .006 * k * (np.exp(-((v - e0) / .008) ** 2) + np.exp(-((v - (l - e1)) / .008) ** 2)) * (t < e); z = H + w - .35 * r * np.clip((t - .80) / .20, 0, 1) ** 2
        sx = np.r_[[-B * .97, -B, -B], x, [B, B, B * .97]]; sz = np.r_[[0, .012, z[0] - r * .70], z, [z[-1] - r * .70, .012, 0]]; P[j, :, 0], P[j, :, 1], P[j, :, 2] = sx, v, sz
    n.flaeche(stoff_rand, P, nach='aus', winkel=80)
    for j, s in ((0, -1), (nv - 1, 1)): n.flaeche(stoff_rand, np.stack([P[j], np.c_[P[j][:, 0], P[j][:, 1], np.minimum(P[j][:, 2], 0) * 0]], 0), nach=(0, s, 0), winkel=60)
    if stoff_mitte == stoff_rand or eb < .05: return n
    c = n.P[n.T].mean(1); B = b / 2 * (1 - spitz * c[:, 1] / l) - r * .30; m = (np.abs(c[:, 0]) < e * B) & (c[:, 1] > e0) & (c[:, 1] < l - e1) & (c[:, 2] > h * .55); g = n.auswahl(m).umbenannt(**{stoff_rand: stoff_mitte}); q = n.auswahl(~m); q += g; return q


def kopfstuetze(b=.250, h=.165, t=.085):
    """Kopfstütze mit zwei Stangen; Ursprung unten Mitte (Oberkante Lehne), Vorderseite nach +y."""
    n = Netz(); p = polster(b, h, t * .72, .006, .030, (.60, .02, .02), .006, 13, 13, .10, 's_rand', 's_rand'); n.anhang(p, rahmen((0, -t * .30, .035), (-1, 0, 0), (0, 0, 1), (0, 1, 0))); q = polster(b, h, t * .32, 0, .026, (.0, .02, .02), .004, 11, 13, .10, 's_rand', 's_rand'); n.anhang(q, rahmen((0, -t * .30, .035), (1, 0, 0), (0, 0, 1), (0, -1, 0)))
    for s in (-1, 1): n.zylinder('i_chrom', (s * .065, -t * .1, -.06), (s * .065, -t * .1, .06), .0055, n=10); n.zylinder('i_schwarz', (s * .065, -t * .1, -.004), (s * .065, -t * .1, .008), .012, n=12, fase=.002)
    return n


def lehne(b, l, t=.095, wulst=.030, stil=(.62, .10, .07), spitz=.10):
    """Rückenlehne: Kissen nach vorn, Schale hinten. Ursprung unten Mitte, steht entlang +z, Vorderseite +y."""
    n = Netz(); n.anhang(polster(b, l, t * .75, wulst, .035, stil, .012, 21, 19, spitz), rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 1, 0))); n.anhang(polster(b * .985, l * .99, t * .35, 0, .030, (.0, .02, .02), .004, 13, 17, spitz, 's_schale', 's_schale'), rahmen((0, 0, .004), (1, 0, 0), (0, 0, 1), (0, -1, 0))); return n


def gurtschloss(n, x, y, z, rot=True):
    n.quader('i_schwarz', (.026, .030, .075), (x, y, z), .006); n.quader('i_rot' if rot else 'i_schwarz', (.020, .012, .010), (x, y + .008, z + .036), .003)


def sitz_hinten():
    """Einzelsitz der Fahrgastreihen (Breite 47 cm) auf Metallfuß, Gurt oben links an der Lehne."""
    n = Netz(); neig = 15; b = .462; n.anhang(polster(b, .500, .125, .020, .035, (.64, .05, .05), .012), verschiebe(0, 0, .268) @ drehe('x', 3)); ml = verschiebe(0, .050, .335) @ drehe('x', neig); n.anhang(lehne(b, .620), ml); n.anhang(kopfstuetze(.255, .150), ml @ verschiebe(0, .010, .628))
    # Fuß: zwei Blechstützen mit Querrohren, Schienenfuß
    for s in (-1, 1):
        f = Polygon(rund([(.045, 0), (.420, 0), (.440, .03), (.370, .265), (.085, .265), (.030, .03)], [.01, .01, .02, .03, .03, .02])); g = Polygon(rund([(.110, .055), (.365, .055), (.325, .215), (.130, .215)], .03)); n.prisma('s_fuss', f.difference(g), -.010, .010, .004, mx=rahmen((s * .165, 0, .004), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
        n.quader('i_schwarz', (.040, .43, .012), (s * .165, .235, .006), .004)
    n.zylinder('s_fuss', (-.17, .10, .245), (.17, .10, .245), .014, n=10); n.zylinder('s_fuss', (-.17, .36, .245), (.17, .36, .245), .014, n=10); n.quader('i_schwarz', (b * .92, .44, .03), (0, .24, .275), .01)
    # Gurt: Umlenkung an der Lehne, Band seitlich, Schloss
    o = lambda x, y, z: tuple((ml @ A([x, y, z, 1]))[:3]); n.quader('i_schwarz', (.060, .055, .035), o(-.165, .005, .612), .010); n.zug('gurt', [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)], [o(-.165, .040, .600), o(-.180, .098, .45), o(-.205, .108, .20), (-.236, .13, .40), (-.238, .10, .31)], oben=(0, 1, .2)); gurtschloss(n, .222, .13, .385); return n


def sitz_fahrer():
    """Fahrersitz (Komfortsitz) mit Armlehne rechts, Sitzkasten und Verstellhebeln."""
    n = Netz(); b = .505; n.anhang(polster(b, .520, .150, .034, .040, (.60, .06, .07), .012), verschiebe(0, 0, .285) @ drehe('x', 4)); ml = verschiebe(0, .060, .400) @ drehe('x', 16); n.anhang(lehne(b, .610, .115, .042, (.58, .12, .08), .14), ml); n.anhang(kopfstuetze(.262, .175, .095), ml @ verschiebe(0, .012, .622))
    n.quader_mm('i_dunkel', (-.225, .02, 0), (.225, .47, .175), .02); n.quader_mm('i_schwarz', (-.235, .00, .175), (.235, .49, .215), .012); f = Polygon(rund([(.00, .200), (.49, .215), (.50, .275), (.42, .330), (.03, .345), (-.03, .29)], .02))
    for s in (-1, 1): n.prisma('i_dunkel', f, -.012, .012, .006, mx=rahmen((s * .250, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    n.prisma('i_schwarz', rrecht(.30, .245, .42, .268, .010), .010, .020, .004, mx=rahmen((-.250, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)) @ drehe('y', 180) @ verschiebe(0, 0, 0)); n.zylinder('i_schwarz', (-.262, .06, .29), (-.292, .06, .29), .030, n=20, fase=.004); gurtschloss(n, .268, .05, .455); return n


def armlehne():
    """Klappbare Armlehne am Fahrersitz: Netz und Drehpunkt (Sitz-Koordinaten)."""
    n = Netz(); n.anhang(polster(.060, .330, .050, 0, .020, (.0, .02, .02), .004, 9, 11, .05, 's_rand', 's_rand'), verschiebe(.292, .060, .655)); n.zylinder('i_schwarz', (.258, .085, .682), (.328, .085, .682), .026, n=18, fase=.003); return n, A([.292, .085, .682])


def doppelsitz():
    """Beifahrer-Doppelsitz: eine Sitzbank, zwei Lehnen und Kopfstützen auf dem Sitzkasten."""
    n = Netz(); B = .780
    for s in (-1, 1):
        x = s * .195; n.anhang(polster(.386, .505, .140, .018, .036, (.62, .06, .07), .012), verschiebe(x, 0, .285) @ drehe('x', 4)); ml = verschiebe(x, .055, .385) @ drehe('x', 15); n.anhang(lehne(.382, .610, .100, .026, (.60, .12, .08), .10), ml); n.anhang(kopfstuetze(.245, .165, .090), ml @ verschiebe(0, .010, .620))
    n.quader_mm('i_dunkel', (-B / 2 + .02, .02, 0), (B / 2 - .02, .46, .265), .02); n.quader_mm('i_schwarz', (-B / 2 + .008, .005, .245), (B / 2 - .008, .475, .292), .012); gurtschloss(n, -.012, .07, .435); gurtschloss(n, .025, .07, .435); o = drehe('x', 15); n.quader('i_schwarz', (.055, .05, .035), tuple((verschiebe(-.195, .055, .385) @ o @ A([.13, -.005, .612, 1]))[:3]), .010); n.zug('gurt', [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)], [tuple((verschiebe(-.195, .055, .385) @ o @ A([a, b_, c, 1]))[:3]) for a, b_, c in ((.13, .040, .600), (.140, .092, .45), (.165, .100, .15))] + [(-.03, .12, .44)], oben=(0, 1, .2)); return n


# Anordnung: (x, y) des hinteren Kissenrandes auf dem Boden; Reihenfolge = Reihenfolge der Fahrgastplätze
ZB = .405
FAHRER = (-.432, .285)
DOPPEL = (.405, .285)
REIHE1 = [(-.500, -.690), (-.030, -.690), (.455, -.690)]
REIHE2 = [(-.478, -1.600), (.000, -1.600), (.478, -1.600)]
