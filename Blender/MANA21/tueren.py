"""Zwei Innenschwenktüren, je zwei Flügel. Jeder Flügel ist ein eigenes Objekt; Bewegung: die Flügelmitte läuft auf einem Kreis um die Drehsäule,
der Flügel dreht sich gegenläufig (Hebelverhältnis 1:1) und steht offen quer zur Wagenwand, die Haltestange zeigt dann zum Einstieg."""
import math
import numpy as np
from shapely.geometry import box as sbox, LineString
from shapely.ops import unary_union
import haut as H
from haut import A, ort, normale, stueck, rand, feld, halb
from netz import Netz, rrecht, kreis, rundweg, einheit, rahmen
from aussen import TUER, TZ0, TZ1

XS = 1.165                                         # Abstand der Drehsäule von der Wagenmitte
ZF0, ZF1 = .381, 2.178                             # Höhe der Flügelrahmen


def tafel(mat, form, aussen, innen, mat_innen=None, mat_rand=None, fase=.002):
    """Platte zwischen zwei Abständen zur Haut (aussen > innen)."""
    n = stueck(mat, form, aussen); n += stueck(mat_innen or mat, form, innen).umgedreht(); n += rand(mat_rand or mat, form, [(0, innen), (0, aussen - fase), (fase * .4, aussen - fase * .3), (fase, aussen)] if fase else [(0, innen), (0, aussen)], .05); return n


def fluegel(t, vorn, gelb=True):
    """Ein Türflügel in geschlossener Lage. Rückgabe Netz, Drehpunkt (Flügelmitte), Drehsäule, Vorzeichen der Drehung."""
    a, b = TUER[t]; m = (a + b) / 2; yr = (b - .031 - .572, b - .031) if vorn else (a + .031, a + .031 + .572); n = Netz(); s = 1 if vorn else -1
    r = rrecht(yr[0], ZF0, yr[1], ZF1, .022); gl = rrecht(yr[0] + .044, .446, yr[1] - .044, 2.113, .035); ya = yr[1] if vorn else yr[0]; bucht = kreis(ya - s * .166, 1.274, .097, 40).union(sbox(*sorted((ya - s * .166, ya - s * .03)), 0, 0) if False else sbox(min(ya - s * .166, ya - s * .03), 1.177, max(ya - s * .166, ya - s * .03), 1.371))
    gl = gl.difference(bucht); n += tafel('tuerrahmen', r.difference(gl), -.010, -.042); n += stueck('glas', gl, -.017); n += stueck('glas_innen', gl, -.030).umgedreht() if False else Netz()
    # Dichtungen: breite Fingerschutzgummis in der Mitte, schmale außen, Bürste unten
    mk = m - s * 0; g1 = sbox(min(mk + s * .003, yr[0] if vorn else yr[1]), ZF0 - .012, max(mk + s * .003, yr[0] if vorn else yr[1]), ZF1 + .005); n += tafel('gummi', g1, -.012, -.040, fase=.008); g2 = sbox(min(ya, ya + s * .024), ZF0, max(ya, ya + s * .024), ZF1); n += tafel('gummi', g2, -.018, -.036); n += tafel('gummi', sbox(yr[0], .330, yr[1], ZF0), -.016, -.026)
    # Griffmulde und Türöffner außen
    yg = ya - s * .185; n += stueck('dunkel', rrecht(yg - .025, 1.219, yg + .025, 1.330, .024), -.0092); yk = ya - s * .081; m4 = _r(yk, 1.276, -.010); n.dreh('chrom', [(.0205, 0), (.0205, .004), (.0165, .006), (.0155, .004)], n=28, mx=m4); n.dreh('Licht_Tuertaster', [(.0155, .003), (.012, .0045), (0, .005)], n=24, mx=m4)
    # innen: Haltestange, Schlosskasten
    x = lambda y, z, ab: ort(y, z, -.042 - ab); w = [x(yr[0] + .10 if vorn else yr[1] - .10, .56, 0), x(yr[0] + .10 if vorn else yr[1] - .10, .56, .055), x(yr[0] + .10 if vorn else yr[1] - .10, 1.22, .055), x(yr[0] + .19 if vorn else yr[1] - .19, 1.46, .055), x(ya - s * .16, 1.52, .055), x(ya - s * .055, 1.50, .055), x(ya - s * .055, 1.50, 0)]
    n.rohr('stange_gelb', rundweg(w, [0, .03, .22, .16, .10, .025, 0], 7), .015, 14); [n.dreh('chrom', [(.026, 0), (.026, .006), (.018, .010)], p, -normale(p[1], p[2]), 20) for p in (w[0], w[-1])]
    n.prisma('tuerrahmen', rrecht(-.03, -.05, .03, .05, .008), 0, .022, .004, _r(ya - s * .022, 1.02, -.042, innen=True)); c = ort(sum(yr) / 2 + 0, 1.0, -.026); return n, A([XS, (yr[0] + yr[1]) / 2, 1.25]), A([XS, ya + s * .0, 0]), s


def _r(y, z, ab, innen=False):
    N = normale(y, z); p = ort(y, z, ab); N = -N if innen else N; ex = einheit(np.cross([0, 0, 1.], N)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, p; return m


def saeule(t, vorn):
    """Drehsäule mit zwei Armen zur Flügelmitte (dreht sich entgegengesetzt zum Flügel)."""
    a, b = TUER[t]; s = 1 if vorn else -1; y = (b - .031) if vorn else (a + .031); n = Netz(); x = XS - .035; n.zylinder('stahl', (x, y, .36), (x, y, 2.25), .019, n=16)
    for z in (.47, 2.13): n.rohr('stahl', [(x, y, z), (x + .0, y - s * .05, z), (x + .015, y - s * .26, z)], .012, 10); n.zylinder('stahl', (x, y, z - .03), (x, y, z + .03), .027, n=16, fase=.004)
    return n, A([x, y, 0])


def rahmen_fest(t):
    """Fester Türrahmen in der Karosserie mit Regenleiste, Schwelle und Antriebskasten innen."""
    a, b = TUER[t]; n = Netz(); f = sbox(a, TZ0, b, TZ1); l = sbox(a + .012, TZ0 + .030, b - .012, TZ1 - .022); n += tafel('tuerrahmen', f.difference(l), -.004, -.075); n += H.platte('tuerrahmen', rrecht(a - .016, 2.219, b + .014, 2.262, .012), .024, .010, -.004)
    n += H.platte('schwelle', rrecht(a + .004, .306, b - .004, .330, .003), .003, .001, -.03); n.quader_mm('kantengelb', (1.165, a + .02, .3285), (1.232, b - .02, .334)); return n


def flugbahn(t, vorn, k):
    """Lage bei Öffnung k (0…1): Verschiebung der Flügelmitte, Drehwinkel um z (Grad)."""
    s = 1 if vorn else -1; w = math.radians(90 * k); r = .286; return A([-r * math.sin(w), s * r * (1 - math.cos(w)), 0]), s * 90 * k
