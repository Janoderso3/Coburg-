"""Spiegel, Scheibenwischer, Beschriftung der SÜC, Kennzeichen und Zielanzeigen."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, UF, UHK, ort, normale, stueck, platte, rand, links, u_front, u_heck
from netz import Netz, rrecht, kreis, rundweg, einheit, rahmen, drehe, verschiebe, streck
from aussen import LED, form_h
import zeichen as Z

AUGE = (-.640, 4.580, 1.830)                                        # Auge des Fahrers


# ---------------------------------------------------------------- Außenspiegel
SPIEGEL = dict(R=dict(ort=(1.398, 6.215, 2.245), b=.215, h=.470, dreh=14., ziel=(1.62, -9.0, .95)), L=dict(ort=(-1.392, 5.612, 2.088), b=.215, h=.490, dreh=12., ziel=(-1.66, -9.0, .95)))      # Ort der Gehäuse aus zwei Pressefotos zurückgerechnet
def spiegelwinkel(ort_, ziel, auge=AUGE):
    """Schwenk und Neigung (Grad), bei denen der Fahrer den Punkt ziel in der Mitte des Spiegels sieht."""
    c = A(ort_, float); n = einheit(einheit(A(auge) - c) + einheit(A(ziel) - c)); return math.degrees(math.atan2(n[0], -n[1])), math.degrees(math.asin(-n[2]))


def spiegel(s):
    """Gehäuse mit Haupt- und Weitwinkelglas: (Netz, Ort, Lage des Glases). Rechts hängt es an einem langen Arm vor der Ecke, links sitzt es auf einem Fuß an der A-Säule."""
    q = SPIEGEL[s]; o = A(q['ort'], float); b, h = q['b'], q['h']; v = 1 if s == 'R' else -1; n = Netz(); m = verschiebe(*o) @ drehe('z', -v * q['dreh'])
    # Schale: hinten (Fahrtrichtung) gewölbt und nach unten schmaler, vorn ein schwarzer Rand
    def ring(k, y, r): w = np.linspace(0, 2 * np.pi, 49)[:-1]; e = .32; x = np.sign(np.cos(w)) * np.abs(np.cos(w)) ** e; z = np.sign(np.sin(w)) * np.abs(np.sin(w)) ** e; zz = z * h / 2 * k; br = b / 2 * k * (1 - .07 * np.clip(-z, 0, 1)); return np.c_[x * br, np.full(48, y), zz]
    lag = [(1.0, -.052, 0), (1.006, -.040, 0), (1.0, -.006, 0)]; n.flaeche('spiegelschwarz', np.array([ring(*l) for l in lag]), ring_v=True, nach='aus', winkel=50); sch = [(1.0, -.006, 0), (1.0, .010, 0), (.985, .032, 0), (.945, .050, 0), (.87, .062, 0), (.72, .0705, 0), (.45, .0755, 0), (.02, .0775, 0)]; n.flaeche('spiegelhaus', np.array([ring(*l) for l in sch]), ring_v=True, nach='aus', winkel=60)
    n.flaeche('spiegelschwarz', np.array([ring(*l) for l in ((1.0, -.052, 0), (.972, -.054, 0), (.955, -.047, 0), (.95, -.030, 0))]), ring_v=True, nach=(0, -1, 0), winkel=40); n.flaeche('dunkel', np.array([ring(*l) for l in ((.95, -.030, 0), (.02, -.030, 0))]), ring_v=True, nach=(0, -1, 0), winkel=40); n = Netz().anhang(n, m)
    # Glas: im Gehäuse so gedreht, dass der Fahrer an der Wagenseite entlang nach hinten sieht
    sw, ne = spiegelwinkel(o, q['ziel']); gm = verschiebe(*o) @ drehe('z', sw) @ verschiebe(0, -.046, 0) @ drehe('x', ne) @ rahmen((0, 0, 0), (1, 0, 0), (0, 0, 1)); gb = b * .445
    for z0, z1, mat in ((-.085, h / 2 - .022, 'spiegelglas'), (-h / 2 + .022, -.095, 'spiegelglas_weit')): g = rrecht(-gb, z0, gb, z1, .018); n.prisma('spiegelschwarz', g.buffer(.002), -.010, .0004, .001, gm); n.platte(mat, g, .0012, gm, uv=lambda p, z0=z0, z1=z1: np.c_[(p[:, 0] + gb) / (2 * gb), (z1 - p[:, 1]) / (z1 - z0)])
    if s == 'R':
        # Arm: vom Fuß am Säulenkopf nach vorn außen, im Bogen hinunter ins Gehäuse
        P = lambda *w: (m @ A([*w, 1.]))[:3]; oben = P(0, .012, h / 2 + .030); weg = [(1.214, 5.700, 2.492), (1.262, 5.800, 2.512), (1.330, 5.960, 2.545), (1.372, 6.085, 2.560), tuple(oben + [0, 0, .030]), tuple(P(0, .010, h / 2 - .030))]; w = rundweg([A(p, float) for p in weg], [0, .06, .10, .10, .08, 0], 7); n += _arm('spiegelhaus', w, [(0, .030, .056), (.35, .030, .050), (.75, .036, .040), (1, .060, .034)])
        f = [(1.196, 5.690, 2.478)]; n.quader('spiegelschwarz', (.050, .130, .205), f[0], .020, verschiebe(*f[0]) @ drehe('z', -10) @ verschiebe(*(-A(f[0]))))
    else:
        # Fuß: schwarze Schiene in voller Höhe an der Säule
        x = -1.262; n.quader('spiegelschwarz', (.060, .105, h - .020), (x, o[1] + .022, o[2]), .018, verschiebe(x, o[1], 0) @ drehe('z', 14) @ verschiebe(-x, -o[1], 0)); n.quader('spiegelschwarz', (.10, .050, .26), (x - .045, o[1] + .018, o[2]), .018)
    return n, o, gm


def _arm(mat, weg, dicke):
    """Flacher Arm mit ovalem Querschnitt; dicke: (Anteil des Wegs, halbe Breite quer, halbe Höhe)."""
    P = A(weg, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; l /= l[-1]; t = np.gradient(P, axis=0); t = einheit(t); a = np.interp(l, [d[0] for d in dicke], [d[1] for d in dicke]); c = np.interp(l, [d[0] for d in dicke], [d[2] for d in dicke]); s = einheit(np.cross(t, [0, 0, 1.])); s[~np.isfinite(s).all(1)] = (1, 0, 0)
    for i in range(1, len(s)): s[i] = s[i] - t[i] * (s[i] @ t[i]); s[i] = s[i] if np.linalg.norm(s[i]) > .35 else s[i - 1]; s[i] /= np.linalg.norm(s[i])
    o = np.cross(s, t); w = np.linspace(0, 2 * np.pi, 21)[:-1]; e = .62; x, y = np.sign(np.cos(w)) * np.abs(np.cos(w)) ** e, np.sign(np.sin(w)) * np.abs(np.sin(w)) ** e; return Netz().flaeche(mat, P[:, None] + s[:, None] * (a[:, None] * x)[..., None] + o[:, None] * (c[:, None] * y)[..., None], ring_v=True, nach='aus', winkel=55)


# ---------------------------------------------------------------- Scheibenwischer: Arm und flaches Blatt, Lage aus dem Pressefoto
WISCHER = dict(L=dict(fuss=(-.839, 1.065), knick=(-.676, 1.136), halt=(-.060, 1.287), blatt=((-.526, 1.280), (.411, 1.292)), hoch=-.900), R=dict(fuss=(.900, 1.082), knick=(.700, 1.126), halt=(.080, 1.177), blatt=((.545, 1.186), (-.388, 1.168)), hoch=.930))
def _w(x, z, ab): return ort(u_front(x, z, False), z, ab, False)
def wischer(s):
    """Wischer in Ruhelage: (Netz, Drehpunkt, Achse nach vorn, Winkel bis zur Endstellung am Scheibenrand in Grad)."""
    d = WISCHER[s]; n = Netz(); f = d['fuss']; N = normale(float(u_front(*f, False)), f[1], lippe=False); p = _w(*f, 0); n.dreh('plaste', [(.036, -.004), (.036, .010), (.030, .022), (.014, .028), (0, .028)], p, N, 24)
    weg = [_w(*f, .024), _w(*d['knick'], .036), *[_w(d['knick'][0] + (d['halt'][0] - d['knick'][0]) * t, d['knick'][1] + (d['halt'][1] - d['knick'][1]) * t, .040) for t in (.35, .7)], _w(*d['halt'], .036)]; n.zug('plaste', [(-.015, -.007), (.015, -.007), (.011, .007), (-.011, .007)], rundweg(weg[:3], .04, 4), oben=N); n.zug('plaste', [(-.008, -.004), (.008, -.004), (.006, .005), (-.006, .005)], weg[2:], oben=N)
    a, b = d['blatt']; L = lambda ab, k=19: [_w(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, ab) for t in np.linspace(0, 1, k)]; n.zug('plaste', [(-.011, .000), (.011, .000), (.005, .010), (-.005, .010)], L(.018), oben=N); n.zug('gummi', [(-.0035, -.008), (.0035, -.008), (.005, .010), (-.005, .010)], L(.009), oben=N); h = _w(*d['halt'], .030); n.quader('plaste', (.085, .026, .024), h, .006)
    # Drehachse senkrecht auf der Ebene, die Ruhelage und Endlage der Blattmitte enthält
    r = np.linalg.norm(_w(*d['halt'], .02) - p); z = f[1] + .5
    for _ in range(20): z += .9 * (r - np.linalg.norm(_w(d['hoch'], z, .02) - p))
    q0, q1 = (einheit(_w(*d['halt'], .02) - _w(*f, .012)), einheit(_w(d['hoch'], z, .02) - _w(*f, .012))); ax = einheit(np.cross(q0, q1)); w = math.degrees(math.acos(np.clip(q0 @ q1, -1, 1))); return n, p, (ax if ax[1] > 0 else -ax), (w if ax[1] > 0 else -w)


# ---------------------------------------------------------------- Beschriftung
NUMMER = '146'
def _setz(mat, f, u, z, ab=.0009, k=1.0): return stueck(mat, affinity.translate(affinity.scale(f, k, k, origin=(0, 0)), float(u), z), ab) if not f.is_empty else Netz()
def _rahmen_u(u, z, ab=0., lippe=True): p, N = ort(u, z, ab, lippe), normale(u, z, lippe=lippe); ex = einheit(np.cross([0, 0, 1.], N)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, p; return m
def _gerade(x, z, ab, heck=False):
    """Senkrechte Ebene vor Front oder Heck."""
    u = float(u_heck(x, z) if heck else u_front(x, z)); P = ort(u, z); N = A([0, -1., 0]) if heck else A([0, 1., 0]); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (-1 if not heck else 1, 0, 0), (0, 0, 1), N, P + N * ab; return m


def beschriftung(nr=NUMMER):
    n = Netz(); I = Z.INTER; F = lambda x, z: float(u_front(x, z))
    # Front: Stern, links daneben (vom Fahrer aus) das SÜC-Zeichen, Wagennummer über beiden Scheinwerfern, drei Bildzeichen, Markenzeichen unter der Scheibe
    n += Z.stern(_rahmen_u(UF, .633, -.001), .104, .016, grund='band'); d, r, w = Z.suec(.250); u = F(-.335, .68)
    for m, g, ab in (("schrift", d, .0009), ("schriftrot", r, .0016), ("schriftweiss", w, .0012)): n += _setz(m, g, u, .650, ab)
    for x in (1.155, -1.155): n += _setz('schrift', Z.text(nr, I % 'SemiBold', .078, .90, mitte=True), F(x, .90), .862)
    for x, b, k in ((.650, Z.kinderwagen(), .104), (.520, Z.person_stock(), .112), (.388, Z.rollstuhl(), .108)): u = F(x, .414); n += _setz('schriftweiss', kreis(0, 0, .0630, 40), u, .414, .0006); n += _setz('schildblau', kreis(0, 0, .0595, 40), u, .414, .0009); n += _setz('schriftweiss', b, u, .414, .0013, k)
    for q, ab in zip(Z.lorbeer(.039), (.0012, .0014)): n += stueck('schriftweiss', affinity.translate(q, UF, 1.055), ab, lippe=False)
    # Heck: CITARO, Stern und Mercedes-Benz auf der schwarzen Scheibe, Nummer weiß auf den Ecken, SÜC-Zeichen auf der Klappe
    c = Z.citaro(.040); k = .492 / (c.bounds[2] - c.bounds[0]); n += _setz('schriftgrau', affinity.scale(c, k, 1, origin=(0, 0)), u_heck(-.664, 1.840), 1.820, .0009); n += Z.stern(_rahmen_u(UHK, 1.862, -.0005), .056, .008); t = Z.mercedes(.046); k = .483 / (t.bounds[2] - t.bounds[0]); n += _setz('schriftgrau', affinity.scale(t, k, 1, origin=(0, 0)), u_heck(.661, 1.840), 1.824, .0009)
    for x in (1.166, -1.166): q = Z.text(nr, I % 'SemiBold', .078, .90, mitte=True); u = float(u_heck(x, 1.88)); n += _setz('schriftweiss', q, u - (H.UM if u > H.U8 - .1 else 0), 1.842)
    d, r, w = Z.suec(.300); u = float(u_heck(-.62, 1.25))
    for m, g, ab in (('schrift', d, .0009), ('schriftrot', r, .0016), ('schriftweiss', w, .0012)): n += _setz(m, g, u, 1.235, ab)
    # Seiten: kleines SÜC-Zeichen und Firmenname unter dem Fensterband, Zeichen neben den Türen
    d2, r2, w2 = Z.suec(.170)
    for s in 'rl':
        U = (lambda y: float(y)) if s == 'r' else (lambda y: float(links(y))); y = 1.60 if s == 'r' else 1.45
        for m, g, ab in (('schrift', d2, .0009), ('schriftrot', r2, .0016), ('schriftweiss', w2, .0012)): n += _setz(m, g, U(y), .905, ab)
        f = Z.text('SÜC Bus und Aquaria GmbH', Z.CARLITO % 'Regular', .036, 1.0, mitte=True); n += _setz('schrift', f, U(.45 if s == 'r' else .55), .965)
        for y in (2.52, -3.32): n += _setz('schrift', Polygon([(-.018, 0), (.018, 0), (0, .030)]), U(y), .335)
    for i, g in enumerate(Z.vgn(.100)): n += _setz(('schriftweiss', 'vgngruen', 'schrift')[i], g, 2.30, 2.545, (.0009, .0013, .0013)[i])
    for y, z, a in ((3.975, 1.560, 'stock'), (-.170, 1.380, 'rolli'), (-.170, 1.475, 'kind')): u = float(y); n += _setz('schriftweiss', rrecht(-.0395, -.0395, .0395, .0395, .007), u, z, .0008); n += _setz('schildblau', rrecht(-.0365, -.0365, .0365, .0365, .005), u, z, .0011); n += _setz('schriftweiss', dict(stock=Z.person_stock, rolli=Z.rollstuhl, kind=Z.kinderwagen)[a](), u, z, .0014, .068)
    return n


def kennzeichen():
    """Kennzeichen mit Halter vorn und hinten, hinten mit zwei kleinen Leuchten."""
    n = Netz()
    for m, heck in ((_gerade(0, .399, .010), False), (_gerade(0, .659, -.022, True), True)):
        n.prisma('plaste', rrecht(-.268, -.062, .268, .062, .006), -.012, .004, .002, m); n.prisma('plaste', rrecht(-.268, -.070, .268, -.054, .004), -.012, .010, .003, m); q = rrecht(-.260, -.055, .260, .055, .008); n.prisma('schriftweiss', q, .002, .0052, 0, m, unten=False); n.platte('kennzeichen', q, .0055, m, uv=lambda p: np.c_[(p[:, 0] + .26) / .52, (.055 - p[:, 1]) / .11])
        if heck:
            for v in (-1, 1): k = m @ verschiebe(v * .16, .066, .004); n.quader('plaste', (.060, .016, .030), (0, 0, .012), .004, k); n.quader('Licht_Kennzeichen', (.045, .003, .018), (0, -.009, .014), .001, k)
    return n


# ---------------------------------------------------------------- Zielanzeigen und Heckleuchten an der Haube
def _tafel(mat, m, b, h): n = Netz(); return n.platte(mat, sbox(-b / 2, -h / 2, b / 2, h / 2), 0, m, uv=lambda p: np.c_[(p[:, 0] + b / 2) / b, (h / 2 - p[:, 1]) / h])
def anzeigen():
    """Je Anzeige ein Netz mit Bildkoordinaten 0…1 (vorn, rechts, links hinten, Heck)."""
    aus = {}; m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (-1, 0, 0), (0, 0, 1), (0, 1, 0), (0, LED['y'], (LED['z0'] + LED['z1']) / 2); aus['vorn'] = _tafel('ziel_v', m, 2 * LED['x'], LED['z1'] - LED['z0'])
    def feld(u, z, b, h, mat, tief, rb=.05, rh=.03): m = _rahmen_u(u, z, -tief); n = _tafel(mat, m, b, h); n.platte('led_grund', sbox(-b / 2 - rb, -h / 2 - rh, b / 2 + rb, h / 2 + rh), -.003, m); return n
    aus['rechts'] = feld(3.267, 2.549, 1.200, .158, 'ziel_s', .022); aus['links'] = feld(float(links(-4.957)), 2.630, .175, .114, 'ziel_n', .022, .12, .010)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (1, 0, 0), (0, 0, 1), (0, -1, 0), (0, float(ort(UHK, H.ZD)[1]) - .004, 2.938); q = rrecht(-.262, -.100, .262, .100, .010); n = _tafel('ziel_n', m @ verschiebe(0, 0, .0012), .262, .170); n.prisma('led_grund', q, -.02, .0008, 0, m, unten=False); aus['heck'] = n; return aus


def haubenleuchten():
    """Zwei kleine quadratische Leuchten oben im schwarzen Heckfeld."""
    n = Netz()
    for v in (1, -1): u = float(u_heck(v * .955, H.ZD)); m = _rahmen_u(u, H.ZD - .001); m[:3, 1], m[:3, 3] = (0, 0, 1), ort(u, H.ZD) + [0, 0, .110]; m[:3, 2] = einheit(m[:3, 2] * [1, 1, 0]); n.prisma('gummi', rrecht(-.056, -.056, .056, .056, .010), -.02, .006, .002, m, unten=False); n.prisma('Licht_Bremse_oben', rrecht(-.049, -.049, .049, .049, .008), .004, .012, .004, m, unten=False)
    return n
