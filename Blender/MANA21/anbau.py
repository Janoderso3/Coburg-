"""Spiegel, Scheibenwischer, Beschriftung, Kennzeichen und Zielanzeigen."""
import json
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, UF, UHK, ort, normale, stueck, platte, links, u_front, u_heck
from netz import Netz, rrecht, kreis, rundweg, einheit, rahmen, drehe, verschiebe, rund
import zeichen as Z


# ---------------------------------------------------------------- Außenspiegel (kurze eckige Gehäuse der SÜC-Wagen)
def glas(L, o=(0, 0, 0)):
    """Angaben für echte Spiegelbilder als Text: je Glas Stoff, Mitte, Achsen nach rechts und oben (vor dem Glas stehend), Breite, Höhe, Wölbungsradius (m)."""
    return json.dumps([dict(stoff=s, mitte=[round(float(v), 5) for v in (m @ A([*c, 1.]))[:3] - A(o)], x=[round(float(v), 5) for v in m[:3, 0]], y=[round(float(v), 5) for v in m[:3, 1]], b=b, h=h, r=r) for s, m, c, b, h, r in L])


AUGE = (-.735, 4.560, 1.860)                                    # Auge des Fahrers
SPIEGEL = {'R': ((1.300, 5.740, 2.150), (1.62, -9.0, .95)), 'L': ((-1.380, 5.625, 2.010), (-1.70, -9.0, .95))}     # Ort des Gehäuses, Punkt in der Mitte des Spiegelbilds
def spiegelwinkel(ort, ziel, auge=AUGE):
    """Schwenk und Neigung (Grad), bei denen der Fahrer den Punkt ziel in der Mitte des Spiegels sieht."""
    c = A(ort, float); n = einheit(A(auge) - c) + einheit(A(ziel) - c); n = einheit(n); return math.degrees(math.atan2(n[0], -n[1])), math.degrees(math.asin(-n[2]))
def spiegel(s):
    """Gehäuse mit Haupt- und Weitwinkelglas, Bügel an der A-Säule. Glas zeigt nach hinten innen."""
    (x, y, z), ziel = SPIEGEL[s]; w, g = spiegelwinkel((x, y, z + .04), ziel); v = 1 if s == 'R' else -1; n = Netz(); m = verschiebe(x, y, z) @ drehe('z', w) @ drehe('x', g); n.quader('spiegelhaus', (.200, .105, .385), (0, .012, 0), .030, m, 4); n.quader('gummi', (.186, .012, .371), (0, -.042, 0), .004, m)
    b = m @ rahmen((0, -.0485, 0), (1, 0, 0), (0, 0, 1)); ang = glas([(mat, b, (0, (z0 + z1) / 2, .0016), .174, z1 - z0, r) for z0, z1, mat, r in ((-.045, .180, 'spiegelglas', 1.6), (-.180, -.060, 'spiegelglas_weit', .38))], (x, y, z))
    for z0, z1, mat in ((-.045, .180, 'spiegelglas'), (-.180, -.060, 'spiegelglas_weit')):               # Bildkoordinaten 0…1 je Glas, damit ein Programm echte Spiegelbilder darauf legen kann
        g = rrecht(-.087, z0, .087, z1, .016); n.prisma('gummi', g, -.001, .0012, .001, b); n.platte(mat, g.buffer(-.0008), .0016, b, uv=lambda p, z0=z0, z1=z1: np.c_[(p[:, 0] + .087) / .174, (p[:, 1] - z0) / (z1 - z0)])
    # Bügel: zwei Rohre vom Gehäuse über die Ecke zur A-Säule
    P = lambda *q: (m @ A([*q, 1.0]))[:3]
    if s == 'R': fuss = [(1.168, 5.700, 2.478), (1.175, 5.745, 2.478)]; wege = [[P(-.03, .01, .19), P(-.03, .01, .315), (1.215, 5.745, 2.478), fuss[0]], [P(.03, .01, .19), P(.03, .01, .335), (1.235, 5.775, 2.478), fuss[1]]]
    else: wege = [[P(-.045, .01, .19), P(-.045, .01, .32), P(.045, .01, .32), P(.045, .01, .19)], [P(.045, .01, .30), (-1.255, 5.66, 2.345), (-1.185, 5.655, 2.385)]]
    for q in wege: n.rohr('spiegelhaus', rundweg(q, [0] + [.03] * (len(q) - 2) + [0], 6), .0125, 12)
    f = (1.170, 5.720, 2.478) if s == 'R' else (-1.192, 5.655, 2.385); n.quader('spiegelhaus', (.03, .12, .10), f, .010, verschiebe(*f) @ drehe('z', v * 24) @ verschiebe(*(-A(f)))); return n, A([x, y, z]), ang


# ---------------------------------------------------------------- Scheibenwischer: Arm mit Gelenk, Blatt fast waagerecht
WISCHER = {'R': dict(fuss=(.955, 1.030), knick=(.60, 1.128), blatt=((1.10, 1.142), (.02, 1.212))), 'L': dict(fuss=(-.925, 1.010), knick=(-.600, 1.236), blatt=((-.70, 1.250), (.55, 1.196)))}
def wischer(s):
    d = WISCHER[s]; n = Netz(); O = lambda x, z, ab: ort(float(u_front(x, z, False)), z, ab); p = O(*d['fuss'], 0); N = normale(float(u_front(d['fuss'][0], d['fuss'][1], False)), d['fuss'][1]); n.dreh('plaste', [(.030, -.002), (.030, .012), (.024, .022), (.010, .026), (0, .026)], p, N, 24)
    a, b = d['blatt']; mi = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); weg = [O(*d['fuss'], .022)] + [O(d['fuss'][0] + (d['knick'][0] - d['fuss'][0]) * t, d['fuss'][1] + (d['knick'][1] - d['fuss'][1]) * t, .034) for t in (.35, .7)] + [O(*d['knick'], .036), O(*mi, .034)]; n.zug('plaste', [(-.012, -.006), (.012, -.006), (.009, .006), (-.009, .006)], rundweg(weg, .04, 4), oben=N)
    q = [O(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .021) for t in np.linspace(0, 1, 15)]; n.zug('plaste', [(-.010, .001), (.010, .001), (.006, .010), (-.006, .010)], q, oben=N); g = [O(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, .010) for t in np.linspace(0, 1, 15)]; n.zug('gummi', [(-.004, -.008), (.004, -.008), (.005, .011), (-.005, .011)], g, oben=N)
    n.quader('plaste', (.075, .026, .026), O(*mi, .030), .006); return n, p, N


# ---------------------------------------------------------------- Beschriftung
def _setz(mat, f, u, z, ab=.0009, k=1.0): return stueck(mat, affinity.translate(affinity.scale(f, k, k, origin=(0, 0)), float(u), z), ab) if not f.is_empty else Netz()
def _relief(mat, f, u, z, h, fase=.0015): return platte(mat, affinity.translate(f, float(u), z), h, fase, -.001)


def beschriftung(nr='134'):
    n = Netz(); C, I = Z.CARLITO, Z.INTER; F = lambda x: float(u_front(x, .62)); d, r, w = Z.suec(.300); d2, r2, w2 = Z.suec(.134)
    # Front: MAN mit Löwe in Chrom, rechts daneben das SÜC-Zeichen, Wagennummern, Bildzeichen
    n += _relief('chromdunkel', Z.man(), F(0), .602, .009); a, b = Z.loewe(); n += _relief('chrom', a.union(b), F(0), .540, .004); n += stueck('grauchrom', affinity.translate(rrecht(-.058, -.034, .058, .034, .006), F(0), .540), .0006)
    u = float(u_front(-.452, .68)); n += _setz('schrift', d, u, .552); n += _setz('schriftrot', r, u, .552, .0016); n += _setz('schriftweiss', w, u, .552, .0012)
    for x in (1.158, -1.136): t = Z.text(nr, I % 'SemiBold', .076, .92, mitte=True); n += _setz('schrift', t, u_front(x, .80), .760)
    for x, bild in ((1.012, Z.person_stock()), (.873, Z.rollstuhl())): u = float(u_front(x, .807)); n += _setz('schriftweiss', kreis(0, 0, .0630, 40), u, .807, .0006); n += _setz('schildblau', kreis(0, 0, .0600, 40), u, .807); n += _setz('schriftweiss', bild, u, .807, .0013, .108)
    u = float(u_front(-.902, .862)); n += _setz('schriftweiss', kreis(0, 0, .055, 40), u, .872, .0006); n += _setz('schildblau', kreis(0, 0, .054, 40).difference(kreis(0, 0, .046, 40)), u, .872); n += _setz('schildblau', kreis(0, 0, .026, 30).difference(kreis(0, 0, .018, 30)).union(sbox(-.006, -.034, .006, -.014)), u, .876, .0010); n += _setz('schildblau', rrecht(-.062, -.018, .062, .018, .006), u, .806)
    # Heck: Wagennummer, SÜC-Zeichen, MAN auf dem Glas
    n += _setz('schrift', d, u_heck(.62, 1.35), 1.262); n += _setz('schriftrot', r, u_heck(.62, 1.35), 1.262, .0016); n += _setz('schriftweiss', w, u_heck(.62, 1.35), 1.262, .0012); n += _setz('schrift', Z.text(nr, I % 'SemiBold', .076, .92, mitte=True), u_heck(-.78, 1.55), 1.52)
    n += _setz('schriftgrau', Z.man(.205, .040), UHK, 1.765, .0008); n += _setz('schriftgrau', Z.loewe(.058, .036)[1], UHK, 1.733, .0008); n += _setz('schriftgrau', Z.text("Lion's City", I % 'BoldItalic', .030, 1.25), u_heck(-.92, 1.745), 1.745, .0008)
    # Seiten
    for s in 'rl':
        U = (lambda y: float(y)) if s == 'r' else (lambda y: float(links(y))); dirn = 1 if s == 'r' else -1
        # oben: „Lion's City“ und MAN mit Löwe auf dem schwarzen Band
        t = Z.text("Lion's City", I % 'BoldItalic', .033, 1.28); b = t.bounds[2]; ym = 5.165; um = U(ym); n += _setz('schriftgrau', Z.man(.272, .050), um, 2.553); n += _setz('schriftgrau', unary_union(Z.loewe(.074, .046)), um, 2.510); n += _setz('schriftgrau', t, um - .165 - b if s == 'r' else um + .165, 2.560)
        f = Z.text('SÜC Bus und Aquaria GmbH', C % 'Regular', .034, 1.0); f = affinity.scale(f, .513 / f.bounds[2], 1, origin=(0, 0)); yy = 3.194 if s == 'r' else 3.707; n += _setz('schrift', f, U(yy), 1.108)
        yl = 3.845 if s == 'r' else 3.05; [n.anhang(_setz(m, g, U(yl), 1.0575, ab)) for m, g, ab in (('schrift', d2, .0009), ('schriftrot', r2, .0016), ('schriftweiss', w2, .0012))]
        n += _setz('schrift', Z.text(nr, I % 'SemiBold', .060, .92, mitte=True), U(4.65 if s == 'l' else -4.05), 1.13)
        # Pfeil-Dreiecke für Reifendruck / Wagenheber
        for y in (2.70, -3.18): n += _setz('schrift', Polygon([(-.018, 0), (.018, 0), (0, .030)]), U(y), .36)
    n += _setz('schriftweiss', Z.vgn()[0], 4.53, 2.440, .0009); n += _setz('vgngruen', Z.vgn()[1], 4.53, 2.440, .0013); n += _setz('schrift', Z.vgn()[2], 4.53, 2.440, .0013)
    for x in (4.021, ): n += _setz('schriftgrau', rrecht(-.069, -.026, .069, .026, .004).difference(rrecht(-.066, -.023, .066, .023, .003)), x, 1.262); n += _setz('schriftgrau', Z.text('EEV', I % 'ExtraBold', .031, 1.35, mitte=True), x, 1.2465)
    # Aufkleber am ersten Fenster rechts und neben Tür 2
    def feld(u, z, art):
        q = rrecht(-.0375, -.0375, .0375, .0375, .007); m = Netz(); weiss = lambda f, ab=.0014: m.anhang(_setz('schriftweiss', f, u, z, ab)); m += _setz('schriftweiss', q, u, z, .0008)
        if art in ('stock', 'rolli', 'kind'): m += _setz('schildblau', q.buffer(-.0022), u, z, .0011); weiss(affinity.scale(dict(stock=Z.person_stock, rolli=Z.rollstuhl, kind=Z.kinderwagen)[art](), .066, .066, origin=(0, 0)))
        if art == 'hund': m += _setz('schrift', Z.hund(), u, z, .0012, .070)
        if art == 'essen': m += _setz('schrift', unary_union([Polygon([(-.30, .16), (-.06, .16), (-.12, -.34), (-.24, -.34)]), Point(-.18, .22).buffer(.13), Polygon([(.10, .05), (.13, .38), (.23, .38), (.26, .05), (.27, -.34), (.09, -.34)])]), u, z, .0012, .070); m += _setz('schildrot', LineString([(-.42, -.42), (.42, .42)]).buffer(.035), u, z, .0016, .075)
        if art == 'rauch':
            for dx in (-.0185, .0185): m += _setz('schildrot', affinity.translate(kreis(0, 0, .0155, 28).difference(kreis(0, 0, .0125, 28)), dx), u, z, .0014); m += _setz('schrift', affinity.translate(sbox(-.010, -.003, .010, .0015), dx), u, z, .0012); m += _setz('schildrot', affinity.translate(LineString([(-.0105, .0105), (.0105, -.0105)]).buffer(.0014), dx), u, z, .0016)
        if art == 'wlan': m += _setz('wlanblau', sbox(-.0355, -.0355, .0355, .002), u, z, .0011); m += _setz('schriftweiss', Z.text('WLAN', I % 'Bold', .013, mitte=True), u, z - .022, .0014); m += _setz('wlanblau', unary_union([Point(0, .009).buffer(r + .0022).difference(Point(0, .009).buffer(r)).intersection(Polygon([(0, .006), (-.04, .046), (.04, .046)])) for r in (.006, .013, .020)] + [Point(0, .010).buffer(.003)]), u, z, .0012)
        return m
    for y, z, a in ((4.040, 1.400, 'stock'), (3.955, 1.400, 'hund'), (4.040, 1.487, 'essen'), (4.040, 1.574, 'rauch'), (4.040, 1.661, 'wlan'), (-.135, 1.400, 'rolli'), (-.135, 1.487, 'kind'), (-.050, 1.400, 'stock')): n += feld(y, z, a)
    return n


# ---------------------------------------------------------------- Kennzeichen und Anzeigen (Bilder aus schilder.py)
def _bildfeld(mat, u0, z0, b, h, ab, feld=(0, 0, 1, 1)):
    """Rechteck auf der Haut mit Bildkoordinaten."""
    f = sbox(u0 - b / 2, z0 - h / 2, u0 + b / 2, z0 + h / 2); uv = lambda p: np.c_[feld[0] + (p[:, 0] - u0 + b / 2) / b * (feld[2] - feld[0]), feld[1] + (p[:, 1] - z0 + h / 2) / h * (feld[3] - feld[1])]; return stueck(mat, f, ab, uv, ru=np.r_[H.RU, np.linspace(u0 - b / 2, u0 + b / 2, 8)])


def kennzeichen():
    n = Netz()
    for u, z in ((UF, .412), (UHK, .872)):
        P = ort(u, z); N = einheit(normale(u, z) * [1, 1, 0]); ex = einheit(np.cross([0, 0, 1.], N)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = ex, [0, 0, 1], N; m[:3, 3] = P + N * (.004 if u == UF else -.020)
        n.prisma('plaste', rrecht(-.268, -.063, .268, .063, .008), -.004, .006, .002, m); n.prisma('plaste', rrecht(-.268, -.074, .268, -.056, .004), -.004, .013, .003, m); q = rrecht(-.260, -.055, .260, .055, .008); n.platte('kennzeichen', q, .0075, m, uv=lambda p: np.c_[(p[:, 0] + .26) / .52, (p[:, 1] + .055) / .11]); n.prisma('schriftweiss', q, .006, .0072, 0, m, unten=False)
        if u != UF:
            for v in (-1, 1): p = ort(float(u_heck(v * .16, .945)), .945, -.004); n.quader('plaste', (.07, .035, .018), p, .005); n.quader('Licht_Kennzeichen', (.05, .02, .004), p - A([0, 0, .010]), .001)
    return n


ANZEIGEN = {'Zielanzeige_vorn': (UF, 2.4080, 1.920, .240, 'Licht_Ziel_vorn', -.020), 'Zielanzeige_rechts': (3.390, 2.547, 1.220, .158, 'Licht_Ziel_seite', -.012), 'Zielanzeige_links': (float(links(3.350)), 2.560, .345, .166, 'Licht_Ziel_nummer', -.012), 'Zielanzeige_hinten': (UHK, 2.514, .390, .186, 'Licht_Ziel_nummer', -.016)}
def anzeigen():
    """Jede Anzeige ein eigenes Netz; das Bild hat je Ziel eine Zeile (Bildkoordinate v läuft über eine Zeile)."""
    import schilder as S
    aus = {}
    for name, (u, z, b, h, mat, ab) in ANZEIGEN.items():
        k = 1 / S.ZEILEN; n = _bildfeld(mat, u, z, b, h, ab, (0, 1 - k, 1, 1)); a = 'Licht_Ziel'; n += stueck('anzeigegrund', sbox(u - b / 2 - .04, z - h / 2 - .025, u + b / 2 + .04, z + h / 2 + .025), ab - .004); aus[name] = n
    return aus
