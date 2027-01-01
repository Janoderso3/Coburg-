"""Zwei breite Innenschwenktüren mit je zwei Flügeln.

Bewegung wie beim Vorbild: Die Drehsäule steht am äußeren Rand der Tür und dreht ihre beiden Arme um 90° nach innen, der Flügel hängt mit seiner Mitte
an den Armen und dreht sich dabei doppelt so weit zurück. Offen steht er quer zur Wagenwand, die Haltestange zeigt zum Einstieg."""
import math
import numpy as np
from shapely.geometry import box as sbox
import haut as H
from haut import A, ort, normale, stueck, rand
from netz import Netz, rrecht, rundweg, einheit, rahmen, verschiebe
from aussen import TUER, TZ0, TZ1

XS = 1.190                                                          # Abstand der Drehsäule von der Wagenmitte
Z0, Z1, ZM = .312, 2.318, .482                                      # Flügel unten, oben, Unterkante der Scheibe
BLATT = {1: {'v': (4.934, 5.549), 'h': (4.194, 4.820)}, 2: {'v': (-.942, -.336), 'h': (-1.710, -1.101)}}


def tafel(mat, form, aussen, innen, mat_innen=None, mat_rand=None, fase=.002):
    """Platte zwischen zwei Abständen zur Haut (aussen > innen)."""
    n = stueck(mat, form, aussen); n += stueck(mat_innen or mat, form, innen).umgedreht(); n += rand(mat_rand or mat, form, [(0, innen), (0, aussen - fase), (fase * .4, aussen - fase * .3), (fase, aussen)] if fase else [(0, innen), (0, aussen)], .05); return n


def _r(y, z, ab, innen=False):
    """Rahmen auf dem Flügel: x waagerecht, y hoch, z vom Blech weg."""
    N = normale(y, z); p = ort(y, z, ab); N = -N if innen else N; ex = einheit(np.cross([0, 0, 1.], N)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, p; return m


def fluegel(t, seite):
    """Türflügel in geschlossener Lage: (Netz, Flügelmitte, Vorzeichen). seite 'v' = vorderer, 'h' = hinterer Flügel."""
    y0, y1 = BLATT[t][seite]; s = 1 if seite == 'v' else -1; ya, yf = (y1, y0) if s > 0 else (y0, y1); mitte = (BLATT[t]['v'][0] + BLATT[t]['h'][1]) / 2; n = Netz(); zz = lambda a, b: (min(a, b), max(a, b))      # ya = Säulenseite, yf = freie Kante
    ganz = rrecht(y0, ZM, y1, Z1, .012); klar = rrecht(y0 + .046, ZM + .050, y1 - .046, Z1 - .058, .020)
    n += stueck('band', ganz.difference(klar), -.0085); n += stueck('glas_tuer', klar, -.0085); n += rand('band', ganz, [(0, -.0145), (0, -.0095), (.0008, -.0085)], .05)
    rah = sbox(y0 + .003, ZM, y1 - .003, Z1 - .003).difference(klar.buffer(.004)); n += stueck('tuerrahmen', rah, -.044).umgedreht(); n += rand('tuerrahmen', klar.buffer(.004), [(0, -.044), (0, -.0088)], .05).umgedreht(); n += rand('tuerrahmen', sbox(y0 + .003, ZM, y1 - .003, Z1 - .003), [(0, -.044), (0, -.014)], .05)
    # unten: schwarzes Blech außen, innen der graue Kasten mit Schrauben und Kappe, darunter die Bürste
    u = rrecht(y0, Z0 + .030, y1, ZM - .004, .008); n += tafel('tuerrahmen', u, -.010, -.040, fase=.003); n += tafel('gummi', sbox(y0 + .004, Z0 - .004, y1 - .004, Z0 + .034), -.016, -.030, fase=0)
    q = rrecht(min(ya - s * .008, yf + s * .020), Z0 + .030, max(ya - s * .008, yf + s * .020), ZM - .012, .016); m = _r((y0 + y1) / 2, .40, -.040, True); b = abs(ya - yf) - .030; n.quader('tuerkasten', (b, .128, .062), (0, 0, .031), .010, m)
    for x in (-.13, .13): [n.dreh('chrom', [(.0055, 0), (.0055, .0012), (.004, .0022), (0, .0022)], n=10, mx=m @ verschiebe(x, h, .062)) for h in (-.034, .034)]
    n.dreh('tuerkasten', [(.028, 0), (.028, .003), (.020, .006), (0, .007)], n=24, mx=m @ verschiebe(.06, -.020, .062))
    # Fingerschutz in der Mitte, schmale Dichtung außen
    a, b = zz(mitte + s * .002, yf); n += tafel('gummi', sbox(a, Z0 + .004, b, Z1 - .004), -.011, -.036, fase=.010); a, b = zz(ya, ya + s * .026); n += tafel('gummi', sbox(a, Z0 + .010, b, Z1 - .006), -.018, -.034, fase=.004)
    # Haltestange: von der Säulenseite im Bogen hinauf zur freien Kante; dort das Gehäuse mit dem gelben Öffner
    x = lambda y, z, ab: ort(y, z, -.044 - ab); w = [x(ya - s * .045, .868, 0), x(ya - s * .045, .868, .050), x(ya - s * .100, 1.02, .058), x(ya - s * .170, 1.165, .060), x(ya - s * .285, 1.268, .060), x(ya - s * .42, 1.302, .058), x(yf + s * .030, 1.300, .055), x(yf + s * .030, 1.300, 0)]
    n.rohr('stange_gelb', rundweg(w, [0, .022, .25, .25, .25, .25, .022, 0], 6), .0155, 14); [n.dreh('chrom', [(.022, 0), (.022, .004), (.016, .008)], p, -normale(p[1], p[2]), 16) for p in (w[0], w[-1])]
    m = _r(yf + s * .058, 1.196, -.044, True); n.prisma('tuerkasten', rrecht(-.052, -.070, .052, .070, .010), 0, .030, .005, m); n.dreh('tuergelb', [(.027, 0), (.027, .006), (.023, .010), (.018, .010), (.016, .007), (0, .007)], n=28, mx=m @ verschiebe(0, .012, .030)); return n, A([XS, (y0 + y1) / 2 * 1., 1.3]), s


def saeule(t, seite):
    """Drehsäule mit zwei Armen zur Flügelmitte: (Netz, Drehachse)."""
    y0, y1 = BLATT[t][seite]; s = 1 if seite == 'v' else -1; h = (y1 - y0) / 2; y = y1 if s > 0 else y0; n = Netz(); x = XS - .060; n.zylinder('stahl', (x, y + s * .004, .33), (x, y + s * .004, 2.30), .020, n=16)
    for z in (.325, 2.292): n.rohr('stahl', [(x, y, z), (x - .012, y - s * .12, z), (x + .012, y - s * (h - .02), z)], .012, 10); n.zylinder('stahl', (x, y, z - .022), (x, y, z + .022), .028, n=16, fase=.004)
    return n, A([XS, y, 0])


def rahmen_fest(t):
    """Fester Türrahmen mit Schwelle: Alukante mit gelbem Streifen, innen schwarze Zarge."""
    a, b = TUER[t]; n = Netz(); f = sbox(a, TZ0, b, TZ1); l = sbox(a + .010, TZ0 + .050, b - .010, TZ1 - .012); n += tafel('tuerrahmen', f.difference(l), -.002, -.085)
    n += H.platte('schwelle', rrecht(a + .002, TZ0 + .004, b - .002, TZ0 + .052, .003), .004, .001, -.03); n.quader_mm('schwelle', (1.155, a + .012, .2965), (1.268, b - .012, .3045)); n.quader_mm('kantengelb', (1.205, a + .022, .3044), (1.226, b - .022, .3062)); return n


def lage(t, seite, k):
    """(Drehachse, Winkel der Säule, Flügelmitte, eigener Winkel des Flügels) bei Öffnung k = 0…1, Grad um z."""
    _, M, s = None, *(A([XS, sum(BLATT[t][seite]) / 2, 0]), 1 if seite == 'v' else -1); y0, y1 = BLATT[t][seite]; return A([XS, y1 if s > 0 else y0, 0]), -s * 90 * k, M, s * 180 * k
