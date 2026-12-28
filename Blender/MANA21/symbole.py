"""Bildzeichen für Schalter, Kontrollleuchten und Anzeigen im Fahrerplatz: eigene Zeichnungen als Flächen (shapely) in einem Feld 1 × 1 um den Nullpunkt, y nach oben.
Bedeutung und Aufbau folgen der Betriebsanleitung, gezeichnet ist alles neu."""
import math
import numpy as np
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
from netz import rrecht, polys, kurve
import zeichen as Z

A = np.asarray; B = .042                                        # Strichhalbe
def li(p, b=B, rund=True): return LineString(p).buffer(b, cap_style=1 if rund else 2, join_style=1 if rund else 2)
def ring(x, y, r, b=B): return Point(x, y).buffer(r + b, 24).difference(Point(x, y).buffer(r - b, 24))
def bogen(x, y, r, a0, a1, b=B, n=18): w = np.radians(np.linspace(a0, a1, n)); return li(np.c_[x + r * np.cos(w), y + r * np.sin(w)], b)
def u(*g): return unary_union([q for q in g if q is not None])
def pfeil(p, q, b=B, k=.13):
    p, q = A(p, float), A(q, float); d = (q - p) / np.linalg.norm(q - p); s = A([-d[1], d[0]]); return u(li([p, q - d * k * .8], b, False), Polygon([q, q - d * k * 1.25 + s * k, q - d * k * 1.25 - s * k]))
def lage(g, x=0, y=0, k=1.0, w=0): return affinity.translate(affinity.scale(affinity.rotate(g, w, origin=(0, 0)), k, k, origin=(0, 0)), x, y)
def wort(t, h=.4, art='Bold', breit=1.0, x=0, y=0): return affinity.translate(Z.text(t, Z.INTER % art, h, breit, mitte=True), x, y - h / 2)
def welle(x0, x1, y, h=.035, n=2, b=B): x = np.linspace(x0, x1, 40); return li(np.c_[x, y + h * np.sin((x - x0) / (x1 - x0) * 2 * math.pi * n)], b)
def dampf(x, y0, y1, b=B * .8, k=True):
    y = np.linspace(y0, y1, 14); g = li(np.c_[x + .035 * np.sin((y - y0) / (y1 - y0) * 2 * math.pi), y], b); return u(g, Polygon([(x - .07, y1 - .03), (x + .07, y1 - .03), (x, y1 + .09)])) if k else g
def durch(g, w=.40): s = li([(-w, -w), (w, w)], B * 1.05); return u(g.difference(s.buffer(.05)), s)
def kreuz(g, w=.36): s = u(li([(-w, -w), (w, w)], B * .9), li([(-w, w), (w, -w)], B * .9)); return u(g.difference(s.buffer(.035)), s)


# ---------------------------------------------------------------- Grundformen
def klammer(inhalt=None): return u(ring(0, 0, .29), bogen(0, 0, .43, -48, 48), bogen(0, 0, .43, 132, 228), inhalt)
def bus(k=1., x=0, y=0, fenster=True):
    k_ = rrecht(-.42, -.14, .42, .24, .07); f = u(*[rrecht(-.35 + i * .17, .03, -.23 + i * .17, .17, .015) for i in range(4)], rrecht(.33, .0, .39, .17, .015)) if fenster else Polygon(); r = [Point(v, -.15).buffer(.085) for v in (-.24, .24)]; h = u(*[Point(v, -.15).buffer(.115) for v in (-.24, .24)]); return lage(u(k_.difference(f).difference(h), *r), x, y, k)
def scheibe(): return Polygon([(-.40, .20), (-.20, .27), (.20, .27), (.40, .20), (.27, -.16), (-.27, -.16)])
def rahmenform(g, b=B): return g.buffer(b, join_style=1).difference(g.buffer(-b, join_style=1))
def fuehler(): return u(li([(0, -.05), (0, .36)], .045), Point(0, -.10).buffer(.085), *[li([(.04, y), (.15, y)], .022) for y in (.08, .19, .30)], welle(-.34, -.12, -.12, .03, 1, .024), welle(.12, .34, -.12, .03, 1, .024), welle(-.34, .34, -.29, .03, 3, .024))
def ventilator(r=.20, x=0, y=0): return u(Point(x, y).buffer(.04), *[lage(Polygon(kurve([(0, 0), (.10, .05), (.13, .15), (.05, .20), (-.03, .12)], 4, True)), x, y, r / .20, w) for w in range(0, 360, 90)])
def strahlen(x, y, r0, r1, w, b=.022): return u(*[li([(x + r0 * math.cos(math.radians(a)), y + r0 * math.sin(math.radians(a))), (x + r1 * math.cos(math.radians(a)), y + r1 * math.sin(math.radians(a)))], b) for a in w])
def lampe(schraeg=0., nebel=False, rechts=False):
    k = Polygon([(.02, .24)] + [(.02 + .30 * math.cos(w), .24 * math.sin(w)) for w in np.linspace(math.pi / 2, -math.pi / 2, 16)] + [(.02, -.24)]); s = [li([(-.08, y), (-.40, y - schraeg)], .026) for y in ((.17, 0, -.17) if nebel else (.20, .10, 0, -.10, -.20))]; g = u(rahmenform(k, .032), *s)
    if nebel: y = np.linspace(-.30, .30, 20); g = u(g, li(np.c_[-.24 + .035 * np.sin(y * 16), y], .024))
    return affinity.scale(g, -1, 1, origin=(0, 0)) if rechts else g


def _kreispfeil(): w = math.radians(48); p = A([.30 * math.cos(w), .30 * math.sin(w)]); t = A([-math.sin(w), math.cos(w)]); n = A([math.cos(w), math.sin(w)]); return u(bogen(0, 0, .30, 125, 408), Polygon([p + t * .21, p + n * .14, p - n * .14]))


ZEICHEN = {}
def _z(n, f): ZEICHEN[n] = f
_z('asr', lambda: durch(klammer(wort('ASR', .17)), .34)); _z('retarder', lambda: kreuz(klammer(wort('R', .26)), .30)); _z('motorstart', lambda: _kreispfeil()); _z('motorstop', lambda: kreuz(_kreispfeil(), .15))
_z('rollo', lambda: u(rahmenform(scheibe(), .030), Point(.12, .10).buffer(.06), strahlen(.12, .10, .085, .13, range(0, 360, 45), .014), li([(-.30, .05), (-.05, .05)], .02), li([(-.27, -.05), (-.05, -.05)], .02))); _z('nebel', lambda: u(lage(lampe(.10, True), -.24, .10, .55), lage(lampe(0, True, True), .24, -.10, .55)))
_z('innenlicht', lambda: u(li([(-.34, -.26), (-.34, .24), (.34, .24), (.34, -.26)], .034, False), rrecht(-.12, .12, .12, .20, .02), strahlen(0, .10, .08, .24, (-150, -120, -90, -60, -30), .02))); _z('zahltisch', lambda: u(li([(-.36, -.24), (.36, -.24)], .034), Polygon([(.17 * math.cos(w), .06 + .15 * math.sin(w)) for w in np.linspace(0, math.pi, 16)]), strahlen(0, .06, .11, .26, (-160, -125, -90, -55, -20), .02)))
_z('birne', lambda: u(ring(0, .03, .14, .028), rrecht(-.07, -.22, .07, -.12, .02), li([(-.05, .03), (0, -.02), (.05, .03)], .016), strahlen(0, .03, .23, .36, range(-45, 226, 45), .024))); _z('warnblinker', lambda: u(rahmenform(Polygon([(-.40, -.28), (.40, -.28), (0, .40)]), .034), rahmenform(Polygon([(-.20, -.17), (.20, -.17), (0, .17)]), .028)))
_z('heben', lambda: u(bus(.86, 0, .12), pfeil((-.12, -.42), (-.12, -.16), .034, .09), pfeil((.12, -.42), (.12, -.16), .034, .09))); _z('senken', lambda: u(bus(.86, 0, .12), pfeil((-.12, -.14), (-.12, -.42), .034, .09), pfeil((.12, -.14), (.12, -.42), .034, .09))); _z('kneeling', lambda: u(affinity.rotate(bus(.86, 0, .12), -9, origin=(0, .1)), pfeil((.24, -.12), (.24, -.42), .036, .10), li([(-.40, -.44), (.42, -.44)], .024)))
_z('kneeling_auto', lambda: u(affinity.rotate(bus(.80, 0, .16), -9, origin=(0, .1)), pfeil((.26, -.10), (.26, -.38), .034, .09), wort('A', .28, x=-.14, y=-.28))); _z('notheben', lambda: u(bus(.86, .04, .12), pfeil((.04, -.44), (.04, -.14), .045, .12), wort('!', .30, x=-.42, y=.12)))
_z('schulbus', lambda: u(*[u(Point(x, .22).buffer(.10), Polygon([(x - .11, .08), (x + .11, .08), (x + .06, -.12), (x + .10, -.38), (x + .02, -.38), (x, -.16), (x - .04, -.38), (x - .11, -.38), (x - .07, -.12)]).buffer(.012)) for x in (-.17, .17)]))
def _tuer(x): return rahmenform(rrecht(x - .15, -.32, x + .15, .32, .03), .026)
_z('tuersperre', lambda: u(_tuer(-.18), _tuer(.18), li([(.06, -.24), (.30, .24)], .026), li([(.06, .24), (.30, -.24)], .026))); _z('tuerfreigabe', lambda: u(lage(_tuer(-.18), 0, 0, .8), lage(_tuer(.18), 0, 0, .8), Polygon([(-.34, .10), (-.34, -.10), (-.47, 0)]), Polygon([(.34, .10), (.34, -.10), (.47, 0)]))); _z('tuer1', lambda: u(_tuer(-.18), _tuer(.18)))
_z('kinderwagen', Z.kinderwagen); _z('kinderwagen_aus', lambda: kreuz(Z.kinderwagen(), .34)); _z('rollstuhl', Z.rollstuhl); _z('rampe', lambda: u(lage(Z.rollstuhl(), -.10, .10, .72), li([(-.42, -.30), (.05, -.30), (.42, -.42)], .034)))
_z('podest', lambda: u(li([(-.36, .30), (-.36, -.30), (.36, -.30)], .034), ventilator(.20, .06, .04))); _z('spiegelheizung', lambda: u(rahmenform(rrecht(-.38, -.27, .38, .27, .06), .030), *[dampf(x, -.17, .12, .022) for x in (-.18, 0, .18)])); _z('dachluefter', lambda: u(bus(.80, 0, -.14), ventilator(.14, 0, .28)))
_z('mikrofon', lambda: u(Polygon(kurve([(-.40, -.32), (-.38, .10), (-.22, .30), (-.02, .22), (.02, .06), (.08, -.02), (.02, -.08), (.02, -.18), (-.10, -.22), (-.10, -.34)], 3, True)), *[bogen(.02, -.06, r, -28, 28, .026) for r in (.18, .28, .38)])); _z('frontscheibe', lambda: u(rahmenform(scheibe(), .030), *[dampf(x, -.36, .08, .022) for x in (-.15, 0, .15)]))
_z('rueckwaerts', lambda: wort('R', .56)); _z('hupe', lambda: u(rrecht(-.40, -.06, .02, .06, .02), Polygon([(0, -.08), (.30, -.24), (.30, .24), (0, .08)]), li([(-.34, -.06), (-.20, -.17), (-.06, -.06)], .024))); _z('batterie', lambda: u(rahmenform(rrecht(-.36, -.24, .36, .18, .03), .032), rrecht(-.26, .18, -.12, .27), rrecht(.12, .18, .26, .27), li([(-.24, -.02), (-.10, -.02)], .024), li([(.10, -.02), (.24, -.02)], .024), li([(.17, -.09), (.17, .05)], .024)))
_z('bremse', lambda: klammer(u(li([(0, .16), (0, -.02)], .040), Point(0, -.145).buffer(.042)))); _z('parken', lambda: klammer(wort('P', .30))); _z('halt', lambda: klammer(wort('H', .28))); _z('abs', lambda: klammer(wort('ABS', .16))); _z('asrlampe', lambda: klammer(wort('ASR', .16)))
_z('belag', lambda: u(bogen(0, 0, .43, -48, 48), bogen(0, 0, .43, 132, 228), *[bogen(0, 0, .29, a, a + 26, .036, 5) for a in range(0, 360, 45)], li([(0, .13), (0, -.03)], .036), Point(0, -.13).buffer(.038))); _z('warnung', lambda: u(rahmenform(Polygon([(-.40, -.30), (.40, -.30), (0, .40)]), .036), li([(0, .14), (0, -.06)], .036), Point(0, -.18).buffer(.040)))
_z('ecas', lambda: u(bus(.78, .08, .06), pfeil((.0, -.40), (.0, -.14), .026, .07), pfeil((.18, -.14), (.18, -.40), .026, .07), wort('!', .30, x=-.40, y=.06))); _z('vorgluehen', lambda: u(*[bogen(x, .04, .10, -35, 215, .034) for x in (-.21, .0, .21)], li([(-.40, -.20), (-.32, -.02)], .034), li([(.40, -.20), (.32, -.02)], .034)))
_z('oel', lambda: u(Polygon([(-.26, -.16), (.18, -.16), (.24, .06), (.08, .06), (.0, .13), (-.12, .13), (-.18, .06), (-.26, .06)]), li([(.20, .0), (.42, .16)], .032), li([(-.26, .04), (-.42, .10)], .032), Polygon([(.42, .04), (.47, -.08), (.42, -.12), (.37, -.08)]))); _z('oelstand', lambda: u(lage(ZEICHEN['oel'](), 0, .10, .92), welle(-.34, .34, -.28, .035, 3, .028)))
_z('bustuer', lambda: u(bus(.78, .08, .02), wort('!', .30, x=-.40, y=.02), li([(-.24, .30), (.40, .30)], .024))); _z('fernlicht', lambda: lampe()); _z('abblendlicht', lambda: lampe(.12)); _z('standlicht', lambda: u(*[u(Polygon([(v * .06, .13), (v * .06, -.13), (v * .20, -.13), (v * .20, .13)]).buffer(.03), strahlen(v * .24, 0, .06, .20, ([-40, 0, 40] if v > 0 else [140, 180, 220]), .024)) for v in (-1, 1)]))
_z('klima', lambda: u(*[lage(u(li([(0, 0), (0, .38)], .026), li([(-.10, .30), (0, .20), (.10, .30)], .024)), 0, 0, 1, w) for w in range(0, 360, 60)])); _z('anhaenger', lambda: u(*[affinity.scale(rahmenform(Polygon([(.20, .07), (.30, .07), (.30, .17), (.46, 0), (.30, -.17), (.30, -.07), (.20, -.07)]), .022), v, 1, origin=(0, 0)) for v in (1, -1)], wort('1', .30)))
_z('luke', lambda: u(li([(-.36, -.22), (.36, -.22)], .034), li([(-.30, -.14), (.26, .22)], .034), pfeil((.10, -.10), (.10, .06), .022, .06))); _z('haltewunsch', lambda: u(ring(-.24, 0, .15, .030), wort('H', .17, x=-.24), rahmenform(rrecht(-.06, -.09, .42, .09, .02), .028))); _z('tempo', lambda: wort('T', .50))
_z('gurt', lambda: u(Point(0, .30).buffer(.09), Polygon([(-.17, .16), (.17, .16), (.20, -.30), (-.20, -.30)]).buffer(.03).difference(li([(-.17, .16), (.19, -.26)], .034)))); _z('waschwasser', lambda: u(rahmenform(lage(scheibe(), 0, -.10, .95), .030), *[bogen(x, .16, .10, a, b, .020) for x, a, b in ((-.12, 20, 170), (.12, 10, 160))], li([(0, .12), (0, .30)], .020)))
_z('getriebe', lambda: u(ring(0, 0, .24, .034), *[lage(rrecht(-.045, .27, .045, .38), 0, 0, 1, w) for w in range(0, 360, 45)], li([(0, .12), (0, -.03)], .034), Point(0, -.12).buffer(.036))); _z('motor', lambda: u(rahmenform(Polygon([(-.22, .16), (.12, .16), (.18, .08), (.28, .08), (.28, -.18), (.16, -.18), (.10, -.26), (-.16, -.26), (-.22, -.18)]), .030), li([(-.10, .24), (.08, .24)], .030), li([(-.01, .24), (-.01, .16)], .024), li([(-.36, .06), (-.36, -.14)], .030), li([(-.36, -.04), (-.22, -.04)], .024), li([(.38, .10), (.38, -.20)], .030), li([(-.02, .08), (-.07, -.05), (.05, -.05), (0, -.18)], .022)))
_z('filter', lambda: u(lage(rahmenform(rrecht(-.26, -.09, .06, .09, .03), .030), 0, .02, 1, -28), lage(rahmenform(rrecht(.10, -.12, .30, .12, .03), .030), 0, .02, 1, -28))); _z('kuehlmittel', fuehler); _z('kraftstoff', lambda: u(rrecht(-.26, -.36, .10, .36, .04).difference(rrecht(-.18, .08, .02, .28, .02)), li([(-.32, -.36), (.16, -.36)], .034), li([(.10, -.02), (.20, -.02), (.20, -.22), (.30, -.22), (.32, .10), (.22, .26)], .030)))
_z('partikel', lambda: u(li([(-.40, .0), (-.10, .0)], .026), li([(-.40, .12), (-.20, .12)], .026), li([(0, .30), (0, .02)], .040), Point(0, -.12).buffer(.045), *[Point(x, y).buffer(r) for x, y, r in ((.16, .10, .05), (.28, -.02, .06), (.18, -.16, .045), (.34, .16, .04))]))
_z('links', lambda: Polygon([(-.42, 0), (-.02, .34), (-.02, .15), (.38, .15), (.38, -.15), (-.02, -.15), (-.02, -.34)])); _z('rechts', lambda: affinity.scale(ZEICHEN['links'](), -1, 1, origin=(0, 0))); _z('auf', lambda: Polygon([(-.26, -.16), (.26, -.16), (0, .22)])); _z('ab', lambda: Polygon([(-.26, .16), (.26, .16), (0, -.22)])); _z('uhr', lambda: u(ring(0, 0, .30, .034), li([(0, .17), (0, 0), (.12, -.06)], .028))); _z('flamme', lambda: u(*[dampf(x, -.18, .26, .030, False) for x in (-.18, 0, .18)], li([(-.32, -.32), (.32, -.32)], .030)))
_z('notaus', lambda: kreuz(ring(0, 0, .32, .040), .20)); _z('nothalt', lambda: durch(klammer(wort('H', .26)), .32)); _z('spiegel', lambda: u(rahmenform(rrecht(-.22, -.32, .22, .32, .08), .032), Polygon([(-.09, 0), (.0, .09), (0, -.09)]), Polygon([(.09, 0), (.0, .09), (0, -.09)]))); _z('leer', lambda: Polygon()); _z('ventilator', lambda: lage(ventilator(.20), 0, 0, 1.7))


# ---------------------------------------------------------------- in ein Bild zeichnen
_g = {}
def form(n):
    if n not in _g: g = ZEICHEN[n]() if n in ZEICHEN else wort(n, .5); _g[n] = g if g.is_empty else g.buffer(0)
    return _g[n]


def male(im, g, mx, my, k, farbe, ss=4):
    """Fläche g (y nach oben) mit Maßstab k Bildpunkte je Einheit um (mx, my) weich ins Bild setzen."""
    if g.is_empty: return
    b = g.bounds; x0, y0, x1, y1 = int(mx + b[0] * k) - 2, int(my - b[3] * k) - 2, int(mx + b[2] * k) + 3, int(my - b[1] * k) + 3; m = Image.new('L', ((x1 - x0) * ss, (y1 - y0) * ss), 0); d = ImageDraw.Draw(m); um = lambda c: [((mx + x * k - x0) * ss, (my - y * k - y0) * ss) for x, y in c]
    for p in polys(g):
        d.polygon(um(p.exterior.coords), fill=255); [d.polygon(um(r.coords), fill=0) for r in p.interiors]
    im.paste(Image.new(im.mode, (x1 - x0, y1 - y0), farbe), (x0, y0), m.resize((x1 - x0, y1 - y0), Image.LANCZOS))


def zeichen(im, n, mx, my, k, farbe): male(im, form(n), mx, my, k, farbe)


if __name__ == '__main__':
    import sys
    L = list(ZEICHEN); im = Image.new('RGB', (10 * 150, ((len(L) + 9) // 10) * 170), (58, 61, 65)); d = ImageDraw.Draw(im)
    for i, n in enumerate(L): x, y = 75 + i % 10 * 150, 75 + i // 10 * 170; zeichen(im, n, x, y, 118, (236, 238, 238)); d.text((x, y + 78), n, fill=(190, 194, 196), anchor='mm')
    im.save(sys.argv[1]); print(len(L), im.size)
