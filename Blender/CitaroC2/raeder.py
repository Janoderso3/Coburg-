"""Räder 275/70 R 22,5 mit hellen Radblenden (zehn Schlitze, wie an den Wagen der SÜC). Achse = x, Mitte = Ursprung, Außenseite +x."""
import math
import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely import affinity
import haut as H
from netz import Netz, rahmen, rrecht

R = .468                                                            # Halbmesser unter Last (Mitte liegt bei H.RAD)
PROF = ([0, .050, .054, .100, .106, .118, .160, .200, .222, .262, .276, .288, .296], [.052, .050, .044, .041, .0335, .0345, .0335, .026, .015, .006, .012, .012, .002])
prof = lambda r: np.interp(r, *PROF)


def reifen(b=.276, x=0.0):
    """Reifen mit vier Längsrillen und glatter Flanke."""
    n = Netz(); m = rahmen((x, 0, 0), (0, 1, 0), (0, 0, 1)); d = R - .4785; s = [(.292, -.100), (.300, -.112), (.330, -.127), (.375, -.136), (.415, -.1375), (.440, -.134), (.456 + d, -.127), (.468 + d, -.115), (.4745 + d, -.098)]; lauf = []
    for q in (-.075, -.026, .026, .075): lauf += [(R - .55 * (q - .007) ** 2, q - .0065), (R - .012, q - .005), (R - .012, q + .005), (R - .55 * (q + .007) ** 2, q + .0065)]
    n.dreh('reifen', s + lauf + [(r, -z) for r, z in s[::-1]], n=64, winkel=32, mx=m)
    for r0, z0, r1, z1 in ((.3995, .1385, .4015, .1387), (.3245, .1258, .3265, .1267)): n.dreh('reifenlinie', [(r0, z0), (r1, z1)], n=64, mx=m)
    return n


def blende(x=.112):
    """Radblende: gewölbte Scheibe mit zehn Schlitzen, in der Mitte die flache Nabenkappe."""
    n = Netz(); ww = 2 * np.pi * np.arange(80) / 80; ring = lambda rr: np.array([[(r * math.cos(w), r * math.sin(w), prof(r)) for w in ww] for r in rr]); r0, r1, w0 = .205, .270, 2 * math.pi / 10
    n.flaeche('radblende', ring([0, .050, .054, .100, .106, .118, .160, r0]), ring_v=True, nach=(0, 0, 1), winkel=25); schlitz = affinity.scale(rrecht(-.215, .2145, .215, .2625, .020), .82, 1, origin=(0, 0)); q, t = H.zerlege(sbox(-w0 / 2, r0, w0 / 2, r1).difference(schlitz), np.linspace(-w0 / 2, w0 / 2, 9), np.linspace(r0, r1, 5)); f = lambda a, r, dz=0.: np.c_[r * np.cos(a), r * np.sin(a), prof(r) + dz]; c = np.asarray(schlitz.exterior.coords)[:-1, :2]; N = len(c)
    for k in range(10):
        P = f(q[:, 0] + w0 * k, q[:, 1]); g = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); n.dazu(P, t[:, [0, 2, 1]] if g[:, 2].sum() < 0 else t, 'radblende', winkel=25); u = np.r_[f(c[:, 0] + w0 * k, c[:, 1]), f(c[:, 0] + w0 * k, c[:, 1], -.012)]; n.dazu(u, [e for i in range(N) for e in ((i, N + i, N + (i + 1) % N), (i, N + (i + 1) % N, (i + 1) % N))], 'radblende', winkel=40)
    n.flaeche('radblende', ring([r1, .276, .288, .293, .296]), ring_v=True, nach=(0, 0, 1), winkel=30); n.dreh('felge', [(.288, -.03), (.303, -.012), (.3035, -.002), (.299, .003), (.294, .001)], n=48); n.dreh('felgedunkel', [(.292, -.030), (.10, -.045), (0, -.045)], n=32); return Netz().anhang(n, rahmen((x, 0, 0), (0, 1, 0), (0, 0, 1)))


def rad(rechts_=True, hinten=False):
    n = reifen(); n += blende()
    if hinten: n += reifen(x=-.325)
    n.zylinder('unterbau', (-.42 if hinten else -.12, 0, 0), (.06, 0, 0), .16, n=24, fase=.01); n.zylinder('stahl', (-.15, 0, 0), (-.12, 0, 0), .215, n=32); return n if rechts_ else n.gespiegelt()


X = 1.118                                                           # Abstand der Radmitten von der Wagenmitte (außen)
def orte(): return {('v', 'R'): (X, H.YV, H.RAD), ('v', 'L'): (-X, H.YV, H.RAD), ('h', 'R'): (X, H.YH, H.RAD), ('h', 'L'): (-X, H.YH, H.RAD)}
