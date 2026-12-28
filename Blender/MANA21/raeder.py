"""Räder 275/70 R 22,5 mit weißen SÜC-Radblenden (zehn Schlitze). Achse = x, Mitte = Ursprung, Außenseite +x."""
import math
import numpy as np
from shapely.geometry import Polygon
from netz import Netz, rahmen, einheit

R = .4785


def reifen(b=.276, x=0.0):
    n = Netz(); h = b / 2; m = rahmen((x, 0, 0), (0, 1, 0), (0, 0, 1)); s = [(.292, -.100), (.300, -.112), (.330, -.127), (.375, -.136), (.415, -.1375), (.440, -.134), (.456, -.127), (.468, -.115), (.4745, -.098)]
    lauf = []
    for q in (-.075, -.026, .026, .075): lauf += [(.4785 - 2.2 * (q - .007) ** 2 * .25, q - .0065), (.4665, q - .005), (.4665, q + .005), (.4785 - 2.2 * (q + .007) ** 2 * .25, q + .0065)]
    pr = s + lauf + [(r, -z) for r, z in s[::-1]]; n.dreh('reifen', pr, n=72, winkel=32, mx=m); [n.dreh('reifenlinie', [(r0, v * z0), (r1, v * z1)][::v], n=72, mx=m, wende=False) for v in (1,) for r0, z0, r1, z1 in ((.3995, .1385, .4015, .1387), (.3245, .1258, .3265, .1267))]; return n


def blende(x=.118, tief=0.0):
    """Radblende: gewölbte Scheibe mit zehn Schlitzen, Mittelfeld mit Ring."""
    n = Netz(); m = rahmen((x - tief, 0, 0), (0, 1, 0), (0, 0, 1)); prof = lambda r: np.interp(r, [0, .118, .121, .128, .170, .200, .222, .262, .276, .288, .296], [.034, .034, .0315, .0345, .0335, .026, .015, .006, .012, .012, .002])
    rr = [0, .06, .118, .121, .128, .150, .170, .188, .205]; ww = 2 * np.pi * np.arange(120) / 120; P = np.array([[(r * math.cos(w), r * math.sin(w), prof(r)) for w in ww] for r in rr]); n.flaeche('radblende', P, ring_v=True, nach=(0, 0, 1), winkel=25)
    # Schlitzring: 10 Felder
    r0, r1, nr = .205, .270, 9; rs = np.linspace(r0, r1, nr); aus = Netz()
    for k in range(10):
        for j in range(12):
            for i in range(nr - 1):
                pass
    from shapely.geometry import box as sbox
    from shapely.ops import unary_union
    from netz import rrecht, polys, dreiecke, ringpunkte
    import haut as H
    w0 = 2 * math.pi / 10; schlitz = rrecht(-.215, .2145, .215, .2625, .020); feld = sbox(-w0 / 2, r0, w0 / 2, r1); q, t = H.zerlege(feld.difference(_wk(schlitz)), np.linspace(-w0 / 2, w0 / 2, 13), rs); f = lambda a, r, dz=0.: np.c_[r * np.cos(a), r * np.sin(a), prof(r) + dz]
    for k in range(10):
        a = w0 * k; n.dazu(f(q[:, 0] + a, q[:, 1]), t[:, [0, 2, 1]] if _links(f, q, t, a) else t, 'radblende', winkel=25); c = A2(_wk(schlitz)); N = len(c); u = np.r_[f(c[:, 0] + a, c[:, 1]), f(c[:, 0] + a, c[:, 1], -.012)]; T = [t_ for i in range(N) for t_ in ((i, N + i, N + (i + 1) % N), (i, N + (i + 1) % N, (i + 1) % N))]; n.dazu(u, T, 'radblende', winkel=40)
    P = np.array([[(r * math.cos(w), r * math.sin(w), prof(r)) for w in ww] for r in (r1, .276, .288, .293, .296)]); n.flaeche('radblende', P, ring_v=True, nach=(0, 0, 1), winkel=30); n.dreh('felge', [(.288, -.03), (.303, -.012), (.3035, -.002), (.299, .003), (.294, .001)], n=60); n.dreh('dunkel', [(.29, -.022), (0, -.022)], n=36) if False else n.dreh('felgedunkel', [(.292, -.030), (.10, -.045), (0, -.045)], n=40); return Netz().anhang(n, _dreh(m))


def _wk(f):
    """Schlitz: x in Winkel umrechnen (gleiche Breite außen und innen)."""
    from shapely import affinity
    return affinity.scale(f, .82, 1, origin=(0, 0))
def A2(f): return np.asarray(f.exterior.coords)[:-1, :2]
def _links(f, q, t, a): P = f(q[:, 0] + a, q[:, 1]); g = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); return g[:, 2].sum() < 0
def _dreh(m): return m


def rad(aussen, hinten=False):
    """Vollständiges Rad für die Seite aussen (+1 rechts, −1 links)."""
    n = reifen(); n += blende(.108)
    if hinten: n += reifen(x=-.325)
    n.zylinder('unterbau', (-.42 if hinten else -.12, 0, 0), (.06, 0, 0), .16, n=28, fase=.01); n.zylinder('stahl', (-.15, 0, 0), (-.12, 0, 0), .215, n=36)
    return n if aussen > 0 else n.gespiegelt()
