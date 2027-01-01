"""Fahrerplatz: Podest, Trennwand mit Scheibe, Kabinentür, Frontverkleidung, Dachschränke mit Leselampen, Fahrersitz, Pedale, Rollos, Mikrofon, Innenspiegel.
Das Pult mit Lenkrad steht in pult.py, die Bedienflächen links und rechts davon in konsole.py. Vorbild: Prospektbilder und Betriebsanleitung des Lion's City."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
import haut as H
from anbau import glas, spiegelwinkel
from haut import A, UF, ort, normale, stueck, rand, links
from netz import Netz, rrecht, kreis, rundeck, rundweg, kurve, einheit, verschiebe, drehe, rahmen, kissen, rund
from aussen import FAHRERFENSTER
from innen import B0, QS, rund_
import pult as PU, konsole as KO, tafeln as TA
from pult import XF, LR, NL, lenkrad, bildplatte, _mulde
from farben import S as STOFFE

BF = .620                                                     # Boden Fahrerplatz
G = (2048, 1024)


def innenhaut(mat, f, ab):
    """Innenverkleidung hinter der Frontblende (ohne die vorstehende Maske)."""
    p, t = H.zerlege(f); return Netz().dazu(ort(p[:, 0], p[:, 1], ab, False), t, mat, normale(p[:, 0], p[:, 1], lippe=False)).umgedreht() if len(t) else Netz()


# ---------------------------------------------------------------- Verkleidung vorn, Säulen, Decke
WEG = [(-.300, 4.20), (-.285, 4.78), (-.10, 5.08), (.06, 5.30), (.10, 5.45)]                     # Außenseite Kabinentür und Eckschrank
def _weg(): return A(rundweg([(*q, 0) for q in WEG], [0, .16, .12, .08, 0], 6))[:, :2]


def front():
    n = Netz()
    # A-Säulen und Rahmen um die Frontscheibe
    klar = H.aus_front([(-1.150, 1.176), (1.150, 1.176), (1.120, 2.104), (-1.120, 2.104)], [.06, .06, .035, .035], lippe=False); s = sbox(H.U1 - .018, 1.05, H.U4 + .11, 2.20).difference(klar); n += innenhaut('fahrerschwarz', s, -.030); n += rand('fahrerschwarz', klar, [(0, -.010), (0, -.030)], .05)
    # Wand unter der Scheibe; schwarze Ablage über Armaturen und Eckschrank in einem Stück
    w = A(rundweg([(*q, 0) for q in [(-1.10, 5.52), (-.36, 5.52), (.12, 5.42), (.30, 5.475), (1.115, 5.475)]], [0, .10, .10, .06, 0], 5))[:, :2]; n.flaeche('fahrerweiss', np.array([[(x, y, z) for x, y in w] for z in (B0, KO.ZT - .035)]), nach=(0, -1, 0), winkel=35); ab = [tuple(ort(u, 1.10, -.045)[:2]) for u in np.linspace(H.U1 + .10, H.U4 - .10, 46)]
    k = _weg(); t = einheit(np.gradient(k, axis=0)); a = k + np.c_[t[:, 1], -t[:, 0]] * .020; a = a[a[:, 1] > 4.802]; f = unary_union([Polygon([tuple(q) for q in w - [0, .022]] + ab).buffer(0), Polygon([(-.44, 4.804), (a[0][0], 4.804)] + [tuple(q) for q in a] + [(.12, 5.56), (-.44, 5.56)]).buffer(0)]).buffer(.012, join_style=1).buffer(-.012, join_style=1); n.prisma('haube', f, KO.ZT - .045, KO.ZT, .018, stufen=4); n += stueck('fahrerschwarz', sbox(H.U1 + .02, KO.ZT - .05, H.U4 - .02, 1.20).difference(klar), -.045).umgedreht()
    n.quader('dunkel', (.13, .004, .085), (.62, 5.4735, .78), .004); n.quader('fahrerschwarz', (.10, .006, .06), (.62, 5.4725, .78), .004)
    for x0, x1 in ((-.10, .28), (.34, .72), (.78, 1.06)): [n.quader('dunkel', (.050, .012, .004), (x, 5.80, KO.ZT + .0002), 0) for x in np.arange(x0, x1, .062)]                  # Entfrosterdüsen
    # Dach über dem Fahrer, Kasten der Zielanzeige, obere Blende
    q = [(x, z) for x, z in QS] + [(-x, z) for x, z in QS[-2::-1]]; n.flaeche('decke', np.array([[(x, y, z) for x, z in q] for y in (4.13, 4.8, 5.47)]), nach=(0, 0, -1), winkel=25)
    n.quader_mm('fahrergrau', (-1.135, 5.445, 2.135), (1.135, 5.475, 2.668), .012); n.quader_mm('fahrergrau', (-1.135, 5.465, 2.128), (1.135, 5.80, 2.150), .004); n.quader_mm('dunkel', (-1.12, 5.480, 2.195), (1.12, 5.486, 2.70)); n += innenhaut('dunkel', sbox(UF - 1.30, 2.150, UF + 1.30, 2.205), -.05); m = rahmen((0, 5.444, 0), (1, 0, 0), (0, 0, 1))
    for x in (-.80, -.40, .40, .80): n.prisma('fahrergrau', rrecht(x - .175, 2.19, x + .175, 2.60, .015), 0, .004, .002, m); n.dreh('dunkel', [(.010, .004), (.010, .007), (0, .007)], (x, 5.444, 2.225), (0, -1, 0), 14)
    for x in (.02, .14): n.prisma('dunkel', rrecht(x - .045, 2.42, x + .045, 2.51, .008), 0, .006, .002, m); [n.quader('fahrergrau', (.078, .003, .004), (x, 5.436, 2.435 + .014 * i)) for i in range(5)]
    return n


# ---------------------------------------------------------------- Kabine
def kabine():
    n = Netz(); xl = -1.196; w = _weg(); t = einheit(np.gradient(w, axis=0)); no = np.c_[-t[:, 1], t[:, 0]]
    bo = Polygon([(xl, 4.13), (-.30, 4.13)] + [tuple(q) for q in w] + [(xl, 5.50)]).buffer(0); n.prisma('boden', bo.buffer(.006), B0, BF, .004, mat_seite='boden'); n.uv(lambda P, N: np.where(np.abs(N[:, 2:3]) > .5, P[:, :2], np.c_[P[:, 1] + P[:, 0], P[:, 2]]) / .8, ['boden']); [n.prisma('kantenleiste', bo.buffer(a).difference(bo.buffer(a - .016)), z0, z1, .002) for a, z0, z1 in ((.0085, BF - .020, BF + .004), (.012, B0 - .002, B0 + .010))]
    n.prisma('fussmatte', rrecht(-1.030, 4.80, -.485, 5.330, .03), BF - .001, BF + .006, .003)
    # weiße Seitenwand: Kabinentür und Eckschrank, Fuge dazwischen, Griffmulde, Schloss, Lüftungsgitter im Podest
    n.flaeche('fahrerweiss', np.array([[(x, y, z) for x, y in w] for z in (BF - .01, KO.ZT - .035)]), nach=(1, 0, 0), winkel=35); k = w[w[:, 1] < 4.80]; n.flaeche('fahrerweiss', np.array([[(x, y, z) for x, y in k] for z in (KO.ZT - .035, KO.ZT + .010)]), nach=(1, 0, 0), winkel=35); i = w + no * .045; i = i[i[:, 1] < 4.84]; n.flaeche('fahrergrau', np.array([[(x, y, z) for x, y in i] for z in (BF, .985)]), nach=(-1, 0, 0), winkel=35); n.quader('dunkel', (.006, .0045, .366), (-.2840, 4.800, .803))
    def anwand(s, z):                                          # Rahmen auf der weißen Wand: x entlang der Wand nach vorn, z nach außen
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(w, axis=0), axis=1))]; p = A([np.interp(s, L, w[:, 0]), np.interp(s, L, w[:, 1])]); e = A([np.interp(s, L, t[:, 0]), np.interp(s, L, t[:, 1]), 0]); return rahmen((*p, z), e, (0, 0, 1))
    m = anwand(.700, .800); n.prisma('griffschwarz', rrecht(-.030, -.034, .030, .034, .005), -.002, .0035, .002, m); n.prisma('pultflaeche', rrecht(-.021, -.025, .021, .025, .003), .002, .0055, .002, m); n.quader('dunkel', (.030, .003, .001), (0, .010, .0056), 0, m)
    bildplatte(n, 'Licht_Tafeln', (-.026, -.0325, .026, .0325), TA.TF['loescher'], G, .0016, anwand(.93, .87)); n.dreh('chrom', [(.0110, 0), (.0110, .0040), (.0085, .0055), (0, .0050)], n=24, mx=anwand(.45, .925)); n.quader('dunkel', (.0016, .0085, .0008), (0, 0, .0054), 0, anwand(.45, .925))
    m = rahmen((-.2925, 4.50, .475), (0, 1, 0), (0, 0, 1)); n.prisma('dunkel', rrecht(-.17, -.055, .17, .055, .006), 0, .002, 0, m); [n.quader('podest', (.300, .0050, .003), (0, -.044 + .0125 * i, .0030), 0, m) for i in range(8)]; [n.quader('podest', (.004, .100, .003), (x, 0, .0032), 0, m) for x in (-.10, 0, .10)]
    bildplatte(n, 'Licht_Tafeln', (-.105, -.0156, .105, .0156), TA.TF['blick'], G, 0, rahmen((-.2665, 4.632, 1.090), (0, 1, 0), (0, 0, 1)), .003)
    # Trennwand hinter dem Fahrer: Scheibe mit schwarzem Rahmen, darunter Polster
    m = rahmen((0, 4.115, 0), (-1, 0, 0), (0, 0, 1)); wa = Polygon([(.30, B0), (1.19, B0), (1.175, 1.226), (1.140, 2.34), (1.08, 2.37), (.80, 2.60), (.62, 2.655), (.30, 2.668)]); fe = rrecht(.385, 1.33, 1.090, 2.12, .05); n.prisma('fahrergrau', wa.difference(fe), -.018, .018, .004, m); n.prisma('griffschwarz', fe.buffer(.012).difference(fe.buffer(-.022)), -.022, .022, .005, m); n.platte('acryldunkel', fe.buffer(-.02), 0, m); m = rahmen((0, 4.134, 0), (-1, 0, 0), (0, 0, 1)); n.prisma('haube', rrecht(.42, .66, 1.12, 1.26, .05), -.002, .022, .012, m, stufen=3)
    # Pfosten mit Griffen, Scheibe neben dem Zahltisch
    n.quader_mm('fahrerweiss', (-.345, 4.075, B0), (-.255, 4.195, 2.655), .022); n.quader_mm('fahrergrau', (-.40, 4.06, 2.36), (-.235, 4.23, 2.66), .030)
    for z0, z1 in ((.98, 1.30), (1.52, 1.98)): n.zug('taster', rund_(.016, .013), rundweg([(-.255, 4.135, z0), (-.185, 4.135, z0 + .04), (-.165, 4.135, (z0 + z1) / 2), (-.185, 4.135, z1 - .04), (-.255, 4.135, z1)], .09, 6), oben=(0, 1, 0)); [n.dreh('stange_gelb', [(.026, 0), (.026, .010), (.0235, .0135), (0, .0150)], (-.257, 4.135, z), (1, 0, .0), 28) for z in (z0, z1)]
    m = rahmen((-.300, 0, 0), (0, 1, 0), (0, 0, 1)); g = rundeck([(4.200, 1.056), (4.390, 1.064), (4.462, 1.180), (4.470, 1.98), (4.400, 2.30), (4.200, 2.34)], [.004, .06, .05, .10, .12, .01]); n.prisma('griffschwarz', g.difference(g.buffer(-.014)), -.0065, .0065, .003, m); n.prisma('acryl', g.buffer(-.012), -.003, .003, .001, m)
    # Rahmen des Fahrerfensters mit Schiebescheibe, Griff, Fensterbank
    fo = rundeck([(float(links(y)), z) for y, z in FAHRERFENSTER], [.05, .03, .03, .05, .05]); rk = lambda z0, z1: Polygon([(float(links(5.62)), z0), (float(links(5.62)), z1), (float(links(4.10)), z1), (float(links(4.10)), z0)]).buffer(0); n += stueck('fahrerschwarz', rk(1.02, 2.36).difference(fo), -.050).umgedreht(); n += rand('gummi', fo, [(0, -.012), (0, -.050)], .05); n += stueck('fahrergrau', rk(.60, 1.03), -.050).umgedreht()
    for y in (4.545, 4.965): n.dazu(np.array([ort(links(y + d), z, -.010 - e) for z in (1.13, 2.33) for d, e in ((-.014, 0), (.014, 0), (.014, .016), (-.014, .016))]), [(a, b, c) for i in range(4) for a, b, c in ((i, (i + 1) % 4, 4 + (i + 1) % 4), (i, 4 + (i + 1) % 4, 4 + i))], 'gummi')
    n.quader('griffschwarz', (.026, .034, .110), (-1.166, 4.945, 1.62), .006); n.quader('griffschwarz', (.016, .012, .075), (-1.148, 4.945, 1.62), .005); return n


# ---------------------------------------------------------------- Dachschränke, Leselampen, Uhr, Hammer, Mikrofon, Rollos
def dach():
    n = Netz(); y0, y1 = 4.135, 5.445; q = A(rund([(-.9400, 2.0800), (-.905, 2.0805), (-.735, 2.185), (-.735, 2.605)], [0, .040, .045, 0], 7)); n.flaeche('fahrergrau', np.array([[(x, y, z) for x, z in q] for y in (y0, y1)]), nach=(1, 0, -1), winkel=35)
    # Unterseite mit drei dreieckigen Mulden, darin Leselampen
    mu = lambda y, x, z=0.: rahmen((-1.055, y, 2.0835), (0, -1, 0), (-1, 0, .0)) @ verschiebe(-x, 0, z); loch = [rundeck([(c - .115, -.070), (c + .115, -.070), (c + .020, .055), (c - .020, .055)], [.014, .014, .012, .012], 5) for c in (-.40, -.10, .20)]; f = rrecht(-.655, -.115, .655, .115); n.platte('fahrergrau', f.difference(unary_union(loch)), 0, mu(4.79, 0)); p = mu(4.79, 0)
    for l in loch: _mulde(n, l, .030, 'fahrergrau', 'fahrergrau', p, .003); c = l.centroid; n.dreh('chrom', [(.0175, 0), (.0175, .008), (.0150, .011), (.0135, .008)], n=24, mx=p @ verschiebe(c.x, c.y - .015, -.030) @ drehe('x', -18)); n.dreh('Licht_Lese', [(.0136, .002), (.0136, .0070), (.009, .0095), (0, .0102)], n=22, mx=p @ verschiebe(c.x, c.y - .015, -.030) @ drehe('x', -18))
    n.prisma('griffschwarz', rrecht(.36, -.050, .56, .050, .012), -.001, .003, .002, p); [n.platte('dunkel', kreis(.385 + i * .0125, -.036 + j * .0120, .0036, 8), .0033, p) for i in range(13) for j in range(7)]                 # Lautsprecher
    # Klappen, Schlösser, Uhr, Nothammer
    m = rahmen((-.735, 0, 0), (0, 1, 0), (0, 0, 1))
    for a, b in ((4.150, 4.785), (4.795, 5.430)): n.prisma('fahrergrau', rrecht(a, 2.225, b, 2.592, .012), 0, .0055, .0025, m, stufen=3); n.dreh('chrom', [(.0125, .005), (.0125, .0100), (.0105, .0115), (0, .0110)], (-.735, (a + b) / 2, 2.258), (1, 0, 0), 22); n.quader('dunkel', (.0008, .0015, .0100), (-.7236, (a + b) / 2, 2.258))
    n.prisma('griffschwarz', rrecht(4.980, 2.400, 5.130, 2.470, .012), .004, .0110, .003, m, stufen=3); n.prisma('band', rrecht(4.990, 2.410, 5.120, 2.460, .006), .010, .0118, .0008, m); bildplatte(n, 'Licht_Anzeige', (5.022, 2.4220, 5.092, 2.4470), TA.FL['lcd_n'], (1024, 1024), .0122, m, .001)
    n.prisma('fahrerweiss', rrecht(5.290, 2.300, 5.362, 2.560, .008), .004, .0085, .002, m); n.quader('schildrot', (.018, .022, .150), (-.716, 5.326, 2.405), .008); n.quader('schildrot', (.024, .060, .034), (-.714, 5.326, 2.505), .008); [n.zylinder('chrom', (-.714, 5.326 + v * .030, 2.505), (-.714, 5.326 + v * .046, 2.505), .008, .0015, 12) for v in (1, -1)]; [n.quader('dunkel', (.020, .034, .008), (-.717, 5.326, z), .002) for z in (2.355, 2.440)]
    # Mikrofon am Schwanenhals neben der A-Säule
    w = kurve([(-1.085, 5.340, 2.085), (-1.088, 5.335, 1.98), (-1.080, 5.300, 1.86), (-1.055, 5.245, 1.76), (-1.035, 5.190, 1.700)], 6); n.dreh('griffschwarz', [(.018, 0), (.018, .010), (.010, .022), (.0075, .030)][::1], (-1.085, 5.340, 2.088), (0, 0, -1), 20); n.rohr('griffschwarz', w, .0048, 10); d = einheit(w[-1] - w[-2]); n.dreh('griffschwarz', [(.0060, -.010), (.0110, 0), (.0125, .010), (.0125, .034), (.0105, .042), (0, .046)], w[-1], d, 22); [n.dreh('dunkel', [(.0127, .012 + i * .006), (.0127, .0135 + i * .006)], w[-1], d, 22) for i in range(4)]
    # Rollos: vorn und seitlich mit Zugschnur
    n.zylinder('fahrergrau', (-1.12, 5.52, 2.120), (-.18, 5.52, 2.120), .020, n=18); n.quader_mm('rollo', (-1.146, 4.24, 1.990), (-1.142, 5.16, 2.080), .001); n.quader('alu', (.012, .92, .012), (-1.144, 4.70, 1.990), .004)
    for x, y, z0, z1 in ((-.15, 5.497, 2.120, 1.800), (-1.139, 5.08, 1.990, 1.825)): n.rohr('griffschwarz', kurve([(x, y, z0), (x - .002, y - .002, (z0 + z1) / 2), (x, y, z1)], 3), .0011, 6); n.dreh('griffschwarz', [(.0018, 0), (.0055, .007), (.0062, .018), (.0045, .026), (0, .028)], (x, y, z1), (0, 0, -1), 14)
    return n


def rollo():
    """Sonnenrollo vor der Frontscheibe: Tuch (wird nach unten länger) und Stab, Ursprung an der Wickelrolle."""
    m = verschiebe(-.65, 5.5035, 2.120); return {'Rollo_Tuch': (Netz().quader_mm('rollo', (-.47, -.0035, -.135), (.47, .0035, 0), .001), m, {}), 'Rollo_Stab': (Netz().quader('alu', (.94, .014, .012), (0, 0, 0), .004), m @ verschiebe(0, 0, -.135), {})}


# ---------------------------------------------------------------- Pedale
def pedale():
    n = Netz(); m = rahmen((XF, 5.300, BF + .006), (1, 0, 0), (0, .66, .75)); n.prisma('fussmatte', rrecht(-.300, .0, .245, .330, .02), -.030, .0, .006, m)
    for x, b, l, w, y in ((XF + .200, .062, .235, 44, 5.155), (XF + .078, .078, .150, 36, 5.150)):
        m = rahmen((x, y, BF + .022), (1, 0, 0), (0, math.cos(math.radians(w)), math.sin(math.radians(w)))); n.prisma('griffschwarz', rrecht(-b / 2, 0, b / 2, l, .012), -.012, .004, .004, m, stufen=3); [n.quader('gummi', (b * .82, .0045, .0050), (0, .018 + i * .0125, .0045), .0015, m) for i in range(int((l - .03) / .0125))]; n.quader('dunkel', (.024, .10, .020), (x, y + .030, BF + .016), .005); n.zylinder('stahl', (x - b / 2 - .006, y, BF + .020), (x + b / 2 + .006, y, BF + .020), .0060, n=12); n.rohr('dunkel', [(x, y + math.cos(math.radians(w)) * l * .6, BF + .01 + math.sin(math.radians(w)) * l * .6), (x, y + .20, BF + .16)], .009, 10)
    m = rahmen((XF - .185, 5.130, BF + .010), (1, 0, 0), (0, .80, .60)); n.prisma('griffschwarz', rrecht(-.055, 0, .055, .270, .014), -.020, .004, .004, m); [n.quader('gummi', (.090, .0060, .0050), (0, .022 + i * .016, .0045), .0015, m) for i in range(15)]; n.dreh('tasterrot', [(.0180, 0), (.0180, .010), (.0150, .013), (0, .013)], (XF - .080, 5.105, BF + .006), (0, 0, 1), 6); return n


# ---------------------------------------------------------------- Fahrersitz
def fahrersitz():
    n = Netz(); y0 = 4.545; z0 = BF + .455; an = lambda q, m: n.anhang(q, m)
    # Sockel, Faltenbalg, Sitzrahmen
    n.quader('griffschwarz', (.43, .47, .045), (XF, y0, BF + .022), .014)
    for i in range(7): s = .176 if i % 2 == 0 else .158; z = BF + .050 + i * .032; n.prisma('gummi', rrecht(-s, -s * 1.10, s, s * 1.10, .055), z, z + .032, .012, verschiebe(XF, y0, 0), stufen=2)
    n.quader('griffschwarz', (.470, .480, .060), (XF, y0, z0 - .128), .018)
    # Kissen: Seitenwangen dunkel, Mitte gemustert, Nähte
    c = rrecht(-.250, -.255, .250, .262, .080, 8); h = lambda x, y: .040 * np.clip((np.abs(x) - .130) / .115, 0, 1) ** 1.6 * np.clip((.27 - y) / .09, .25, 1) - .040 * np.clip((y - .11) / .150, 0, 1) ** 2; m = verschiebe(XF, y0, z0); an(kissen('fahrersitz', c, h, 0, -.098, .034, .026, 4), m); mi = rrecht(-.132, -.225, .132, .232, .030); an(kissen('fahrersitz_mitte', mi, h, .0040, -.006, .008, .026, 3), m); R = A(mi.buffer(.0015).exterior.coords); n.rohr('naht', np.c_[R, h(R[:, 0], R[:, 1]) + .0008] + [XF, y0, z0], .0022, 6, deckel=False)
    # Lehne mit angeformter Kopfstütze
    m = verschiebe(XF, y0 - .222, z0 + .012) @ drehe('x', 12) @ rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)); g = [(-.225, .0), (.225, .0), (.248, .12), (.256, .30), (.246, .44), (.205, .555), (.152, .625), (.136, .700), (.132, .790), (.105, .858), (0, .876), (-.105, .858), (-.132, .790), (-.136, .700), (-.152, .625), (-.205, .555), (-.246, .44), (-.256, .30), (-.248, .12)]; f = Polygon(kurve(g, 5, True)).buffer(0)
    hb = lambda x, y: .066 * np.clip((np.abs(x) - .115) / .125, 0, 1) ** 1.5 * np.clip((.600 - y) / .17, 0, 1) * np.clip((y + .05) / .15, 0, 1) + .020 * np.sin(np.clip(y / .42, 0, 1) * math.pi) + .024 * (lambda q: q * q * (3 - 2 * q))(np.clip((y - .580) / .11, 0, 1)); an(kissen('fahrersitz', f, hb, .036, -.050, .034, .026, 4), m); mi = Polygon(kurve([(-.110, .045), (.110, .045), (.122, .20), (.124, .36), (.108, .520), (.090, .585), (-.090, .585), (-.108, .520), (-.124, .36), (-.122, .20)], 4, True)).buffer(0); an(kissen('fahrersitz_mitte', mi, hb, .0400, .030, .008, .026, 3), m)
    for q in (mi, Polygon(kurve([(-.092, .655), (.092, .655), (.100, .740), (.080, .820), (0, .836), (-.080, .820), (-.100, .740)], 5, True)).buffer(0)): R = A(q.buffer(.0015).exterior.coords); an(Netz().rohr('naht', np.c_[R, hb(R[:, 0], R[:, 1]) + .0368], .0022, 6, deckel=False), m)
    an(kissen('griffschwarz', Polygon(kurve([(x * .965, y * .92 + .01) for x, y in g[:8] + g[12:]], 4, True)).buffer(0), lambda x, y: 0 * x, .018, -.108, .020, .04, 3), m @ verschiebe(0, 0, -.058) @ drehe('y', 180))
    # Seitenverkleidung mit Tasten, Gurtschloss, Hebeln
    for v in (1, -1):
        g = rundeck([(-.300, -.150), (.225, -.150), (.262, -.118), (.262, -.092), (.040, -.075), (-.110, -.010), (-.200, .050), (-.285, .055), (-.318, -.020)], [.04, .03, .012, .012, .06, .08, .05, .04, .05], 5); m = rahmen((XF + v * .262, y0, z0), (0, 1, 0), (0, 0, 1)); n.prisma('griffschwarz', g, -.020 if v > 0 else -.018, .018 if v > 0 else .020, 0, m); n.prisma('griffschwarz', g, .0, .026, .012, m, stufen=3) if v > 0 else None
    m = rahmen((XF + .262, y0 + .110, z0 - .0785), (0, -1, .075), (1, 0, 0)); n.prisma('griffschwarz', rrecht(-.078, -.024, .078, .024, .006), -.010, .006, .003, m); bildplatte(n, 'Licht_Tafeln', (-.071, -.0205, .071, .0205), TA.TF['sitz'], G, .0068, m, .003)
    n.quader('griffschwarz', (.034, .046, .100), (XF + .262, y0 - .140, z0 + .022), .010); n.quader('tasterrot', (.022, .030, .008), (XF + .262, y0 - .140, z0 + .0735), .003); [n.quader('tasthell', (.020, .062, .014), (XF + .286, y, z0 - .118), .006) for y in (y0 + .115, y0 + .205)]
    # Armlehne rechts, Gurt links
    m = verschiebe(XF + .295, y0 - .165, z0 + .195); n.quader('leder', (.056, .330, .048), (0, .125, .012), .020, m, seg=3); n.dreh('griffschwarz', [(.030, -.020), (.030, .014), (.024, .020), (0, .020)], (XF + .262, y0 - .165, z0 + .200), (1, 0, 0), 24); w = kurve([(XF - .175, y0 - .360, z0 + .610), (XF - .222, y0 - .300, z0 + .500), (XF - .268, y0 - .235, z0 + .300), (XF - .280, y0 - .190, z0 + .080), (XF - .276, y0 - .160, z0 - .090)], 5); n.zug('gurtband', [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)], w, oben=(1, 0, 0)); n.quader('griffschwarz', (.060, .036, .024), (XF - .182, y0 - .352, z0 + .616), .008); m = rahmen((XF - .283, y0 - .200, z0 + .130), (0, 1, 0), (0, 0, 1)); n.prisma('chromdunkel', rrecht(-.026, -.016, .026, .016, .004), -.003, .0005, 0, m); return n


# ---------------------------------------------------------------- Innenspiegel
def spiegelstange():
    n = Netz(); n.rohr('griffschwarz', [(-.95, 5.40, 2.075), (.55, 5.40, 2.075)], .0135, 14); [n.rohr('griffschwarz', [(x, 5.40, 2.075), (x, 5.45, 2.16)], .012, 12) for x in (-.93, .53)]; [n.quader('griffschwarz', (.050, .040, .040), (x, 5.398, 2.072), .010) for x in (.16, -.29)]; return n


SPIEGEL = {'Spiegel_Innen': ((.16, 5.345, 1.985), (.10, -6.0, 1.55)), 'Spiegel_Rund': ((-.29, 5.335, 2.010), (.95, -1.0, 1.15))}            # Ort, Punkt in der Mitte des Spiegelbilds (Fahrgastraum, Tür 2)
def spiegel():
    """Breiter Innenspiegel und runder Beobachtungsspiegel für Tür 2; x nach rechts, y nach oben, z zum Fahrer. Das Glas trägt Bildkoordinaten 0…1."""
    T = {}; m = lambda k: (lambda w, g: rahmen(k[0], (1, 0, 0), (0, 0, 1)) @ drehe('y', w) @ drehe('x', g))(*spiegelwinkel(*k))
    n = Netz(); f = rrecht(-.170, -.070, .170, .070, .045, 8); n.prisma('griffschwarz', f, -.026, .0030, .014, None, stufen=4); n.prisma('griffschwarz', f.difference(f.buffer(-.0095)), -.001, .0055, .003); n.platte('spiegelglas', f.buffer(-.0085), .0036, uv=lambda p: np.c_[p[:, 0] / .324 + .5, p[:, 1] / .124 + .5]); n.rohr('griffschwarz', [(0, .015, -.02), (0, .078, -.060)], .010, 12); T['Spiegel_Innen'] = (n, m(SPIEGEL['Spiegel_Innen']), dict(spiegel=glas([('spiegelglas', np.eye(4), (0, 0, .0036), .324, .124, 1.2)])))
    n = Netz(); n.dreh('griffschwarz', [(0, -.050), (.030, -.045), (.095, -.030), (.124, -.004), (.126, .004), (.1225, .0075), (.1175, .0065)], n=48); n.dreh('spiegelglas', [(.1180, .0045), (.100, .0075), (.080, .0110), (.055, .0142), (.028, .0160), (0, .0166)], n=48, winkel=60, uv=True); n.rohr('griffschwarz', [(0, .015, -.03), (0, .050, -.065)], .010, 12); T['Spiegel_Rund'] = (n, m(SPIEGEL['Spiegel_Rund']), dict(spiegel=glas([('spiegelglas', np.eye(4), (0, 0, .0045), .236, .236, .42)]))); return T


# ---------------------------------------------------------------- zusammen
def _narben(n):
    for bild, mass in (('narbe', PU.NARBE), ('stoff', .064)): k = [m for m in n.mats if STOFFE.get(m, {}).get('korn') and STOFFE[m]['korn'][0] == bild]; k and n.kasten_uv(mass, k)
    return n


def alles():
    n = front()
    for f in (kabine, dach, pedale, fahrersitz, spiegelstange, PU.fest, KO.links, KO.rechts): n += f()
    return _narben(n)


def teile():
    T = {}
    for d in (PU.teile(), PU.hebel(), KO.teile(), spiegel(), rollo()): T.update(d)
    return {k: (_narben(n), l, e) for k, (n, l, e) in T.items()}


def rad(): return _narben(lenkrad())
