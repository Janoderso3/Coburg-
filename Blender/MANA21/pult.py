"""Instrumentenpult des Lion's City: glatter Körper wie ein Helm, um 40 Grad geneigte Tafel mit Rundinstrumenten, Fahrerdisplay, Schalterblöcken,
Lüfterdüsen, Lichtschalter, Gangwahl und Türtastern; dazu das Lenkrad mit Kombihebel. Lage der Teile aus Prospektfotos und Betriebsanleitung.

fest() = unbewegliches Netz; teile() = {Name: (Netz in eigenen Achsen, Lage 4 × 4, Angaben)} für alles, was sich bewegt."""
import math
import numpy as np
from scipy.interpolate import CubicSpline
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
import haut
from haut import A
from netz import Netz, rrecht, kreis, rundeck, rundweg, kurve, einheit, verschiebe, drehe, rahmen, dreiecke, kissen, rund
import tafeln as TA
import zeichen as Z

XF = -.735                                                    # Mitte Fahrer
PULT, NP = (-.720, 5.330, 1.155), 40.                         # Nullpunkt und Neigung der Tafel
LR, NL = (XF, 4.955, 1.330), 27.                              # Nabe und Neigung des Lenkrads
NARBE = .045                                                  # Meter je Kachel der Kunststoffnarbung


def pm(x=0., y=0., z=0., w=0., k=0.):
    """Lage auf der Tafel: x nach rechts, y die Tafel hinauf nach vorn, z zum Fahrer; w = Drehung in der Tafel, k = Kippung um die eigene x-Achse."""
    c, s = math.cos(math.radians(NP)), math.sin(math.radians(NP)); m = rahmen(PULT, (1, 0, 0), (0, c, s)) @ verschiebe(x, y, z); m = m @ drehe('z', w) if w else m; return m @ drehe('x', k) if k else m


def lm(z=0.): c, s = math.cos(math.radians(NL)), math.sin(math.radians(NL)); return rahmen(LR, (1, 0, 0), (0, c, s)) @ verschiebe(0, 0, z)


# ---------------------------------------------------------------- Umriss der Tafel (Tafelmaße) und Fuß des Körpers (Fahrzeugmaße), Punkt für Punkt zugeordnet
UMRISS = [(-.442, -.005), (-.424, -.066), (-.365, -.110), (-.25, -.143), (-.12, -.170), (.02, -.189), (.15, -.203), (.25, -.208), (.345, -.192), (.417, -.145), (.453, -.070), (.452, .012), (.412, .084), (.32, .136), (.18, .172), (0, .187), (-.18, .175), (-.31, .147), (-.400, .098), (-.438, .050)]
FUSS = [(-1.186, 5.345, .962), (-1.176, 5.262, .952), (-1.105, 5.214, .944), (-.970, 5.190, .938), (-.840, 5.170, .934), (-.700, 5.154, .932), (-.570, 5.143, .932), (-.470, 5.142, .932), (-.352, 5.160, .932), (-.258, 5.222, .934), (-.204, 5.318, .936), (-.193, 5.440, .938), (-.220, 5.560, .940), (-.302, 5.670, .942), (-.460, 5.748, .944), (-.665, 5.780, .944), (-.870, 5.766, .944), (-1.035, 5.706, .944), (-1.140, 5.595, .946), (-1.180, 5.468, .954)]
WULST = [(.026, .022), (.028, .020), (.032, .018), (.034, .016), (.034, .014), (.034, .014), (.034, .014), (.036, .015), (.042, .018), (.050, .024), (.055, .030), (.054, .036), (.050, .042), (.046, .046), (.044, .048), (.043, .048), (.041, .046), (.037, .042), (.031, .034), (.027, .027)]      # Breite und Höhe des Randes
KR = 140
def _ring(K, n=KR): K = A(K, float); k = len(K); return CubicSpline(np.arange(k + 1), np.r_[K, K[:1]], bc_type='periodic')(np.arange(n) / n * k)
def _aussen(p): t = einheit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); return np.c_[t[:, 1], -t[:, 0]]


def _haube():
    """Rand und Körper: je Umfangspunkt ein Schnitt vom Tafelrand über den Wulst bis zum Fuß."""
    f = _ring(UMRISS); e, h = _ring(WULST).T; b = _ring(FUSS); o = _aussen(f); m = pm(); W = lambda q, z: np.c_[q, np.broadcast_to(z, len(q))] @ m[:3, :3].T + m[:3, 3]; R = [W(f + o * a, z) for a, z in ((0, 0 * h), (.002, h * .45), (.0045, h - .0085), (.0085, h - .0028), (.0145, h))]
    P0 = W(f + o * e[:, None], h); d0 = np.c_[o, np.zeros(KR)] @ m[:3, :3].T; ho = einheit(np.c_[d0[:, :2], np.zeros(KR)]); el = np.degrees(np.arcsin(np.clip(d0[:, 2], -1, 1))); e1 = np.radians(-8 - np.log1p(np.exp((-el - 8) / 6)) * 6); d1 = ho * np.cos(e1)[:, None] + np.c_[np.zeros((KR, 2)), np.sin(e1)]
    R.append(P0); p = P0
    for t in (.25, .5, .75, 1.): d = einheit(d0 * (1 - t) + d1 * t); p = p + d * .0065; R.append(p)
    hz = np.linalg.norm((b - p)[:, :2], axis=1); P1 = p + d1 * (.55 * hz + .008)[:, None]; P2 = b + np.c_[np.zeros((KR, 2)), .55 * np.abs(b[:, 2] - p[:, 2])]; return R, lambda s: (1 - s) ** 3 * p + 3 * (1 - s) ** 2 * s * P1 + 3 * (1 - s) * s * s * P2 + s ** 3 * b, b


def koerper():
    n = Netz(); R, B, b = _haube(); s0 = .15; oben = np.array(R + [B(s) for s in np.linspace(0, s0, 4)[1:]]); unten = [B(s) for s in np.linspace(s0, 1, 15)]; o = _aussen(b[:, :2]); mitte = oben.mean((0, 1)); q = Netz()
    for a, z in ((.004, .012), (.014, .022), (.030, .028)): unten.append(b + np.c_[-o * a, np.full(KR, -z)])
    unten = np.array(unten); fu = lambda S, a: S + einheit(S - mitte) * a
    q.flaeche('haube', oben, ring_v=True, nach='aus', winkel=70); q.flaeche('haube', np.r_[fu(unten[:1], -.0005), unten[1:]], ring_v=True, nach='aus', winkel=70)
    r = unten[-1]; Q, T = dreiecke(Polygon(r[:, :2])); i = A([np.argmin(((r[:, :2] - p) ** 2).sum(1)) for p in Q]); q.dazu(r[i], T[:, ::-1], 'haube', np.tile([0, 0, -1.], (len(i), 1))); n += q
    # Trennfuge zwischen Rand und Haube
    f = np.array([fu(oben[-1], .0007), fu(unten[1] * .06 + unten[0] * .94, .0007)]); n.flaeche('dunkel', f, ring_v=True, nach='aus'); return n


# ---------------------------------------------------------------- Tafel
FENSTER = Polygon(kurve([(-.176, -.0385), (-.10, -.0405), (0, -.041), (.10, -.0405), (.176, -.0385), (.1865, -.020), (.187, .035), (.181, .088), (.155, .127), (.105, .148), (0, .1575), (-.105, .148), (-.155, .127), (-.181, .088), (-.187, .035), (-.1865, -.020)], 5, True)).buffer(0)
BL = dict(ort=(-.289, -.028), w=-10., raster=(.0305, .0510), tasten=[['motorstart', 'motorstop', 'innenlicht', 'zahltisch', 'rollo'], ['birne', 'nebel', 'asr', 'retarder', 'warnblinker']])
BR = dict(ort=(.279, -.066), w=12., raster=(.0265, .0500), tasten=[['heben', 'senken', 'notheben', 'kneeling_auto', 'schulbus'], ['kneeling', 'tuerfreigabe', 'tuersperre', 'kinderwagen', 'rampe']])
DUESE = [(-.254, .087), (.262, .064)]; LICHT, GANG = (-.394, .001), (.401, -.044)
MULDEN = [rundeck([(-.308, .121), (-.300, .062), (-.330, .043), (-.392, .058), (-.372, .092)], [.010, .008, .008, .010, .012]), rundeck([(.309, .097), (.306, .026), (.330, .012), (.412, .034), (.372, .078)], [.010, .008, .010, .012, .012])]
TASTER = {'Taster_Tuer_1': ((.243, -.166), 'tuer1', 'Licht_Taster_1'), 'Taster_Tuer_2': ((.284, -.155), 'tuer2', 'Licht_Taster_2'), 'Taster_Tueren': ((.325, -.143), 'tuerzu', 'taste_weiss')}


def block(B):
    """Ausschnitt eines Schalterblocks in Tafelmaßen."""
    rx, ry = B['raster']; return affinity.translate(affinity.rotate(rrecht(-2.5 * rx - .0015, -ry - .001, 2.5 * rx + .0015, ry + .001, .004), B['w'], origin=(0, 0)), *B['ort'])


def bildplatte(n, mat, feld, bereich, groesse, z, mx, r=0., rand=0.):
    """Rechteck feld (x0, y0, x1, y1) mit dem Bildausschnitt bereich (Bildpunkte, y nach unten)."""
    x0, y0, x1, y1 = feld; a, b, c, d = bereich; B, H = groesse; n.platte(mat, rrecht(x0 + rand, y0 + rand, x1 - rand, y1 - rand, r, 5), z, mx, uv=lambda p: np.c_[(a + (p[:, 0] - x0) / (x1 - x0) * (c - a)) / B, 1 - (d - (p[:, 1] - y0) / (y1 - y0) * (d - b)) / H]); return n


def _mulde(n, form, t, mat, boden, mx, r=.0015):
    """Vertiefung mit kleiner runder Kante; der Boden liegt um t unter der Tafel."""
    c = A(form.exterior.coords)[:-1, :2]; c = c if form.exterior.is_ccw else c[::-1]; o = _aussen(c); R = np.array([np.c_[c - o * a, np.full(len(c), z)] for a, z in ((0, 0), (r * .3, -r * .3), (r * .7, -r), (r * .9, -t))]); d = R[1:].mean((0, 1)); q = Netz(); q.flaeche(mat, R, ring_v=True, winkel=50, nach='aus'); q = q.umgedreht(); n.anhang(q, mx); n.platte(boden, Polygon(c - o * r * .9).buffer(0), -t, mx); return n


def tafel():
    n = Netz(); m = pm(); f = Polygon(_ring(UMRISS)).buffer(.0005); loecher = [FENSTER, block(BL), block(BR)] + MULDEN + [kreis(*p, .0318, 36) for p in DUESE]; n.platte('pultflaeche', f.difference(unary_union(loecher)), 0, m)
    # Kombiinstrument hinter Glas
    z = -.0165; _mulde(n, FENSTER, .0165, 'dunkel', 'dunkel', m); B = TA.FELD; n.platte('Licht_Instrumente', FENSTER.buffer(-.0014), z + .0006, m, uv=lambda p: np.c_[(p[:, 0] - B[0]) / (B[2] - B[0]), (p[:, 1] - B[1]) / (B[3] - B[1])]); n.prisma('randglanz', FENSTER.buffer(.0050).difference(FENSTER.buffer(.0002)), -.001, .0026, .0014, m); n.platte('glas_instrument', FENSTER, -.0012, m)
    for p in (TA.DREHZAHL, TA.TEMPO): mm = pm(*p, z); r = .0585; n.dreh('chrom', [(r, 0), (r, .0072), (r - .0007, .0086), (r - .0020, .0088), (r - .0034, .0070), (r - .0036, 0)], n=56, mx=mm); n.dreh('grauchrom', [(r - .0037, .0058), (r - .0046, .0040), (r - .0047, .0004)], n=56, mx=mm)
    for p in TA.KLEIN.values(): mm = pm(*p, z); r = .0216; n.dreh('chrom', [(r, 0), (r, .0050), (r - .0006, .0062), (r - .0013, .0062), (r - .0021, .0048), (r - .0023, 0)], n=36, mx=mm)
    # Mittelfeld mit Display und Leuchten, kleine Anzeigen
    g = (TA.AB, TA.AH); F = TA.FL; n.prisma('dunkel', rrecht(*TA.MITTE, .006), z, z + .0030, .001, m); bildplatte(n, 'Licht_Anzeige', TA.MITTE, F['mitte'], g, z + .0032, m, .0055)
    for (x, y), k in ((TA.DREHZAHL, 'lcd_n'), (TA.TEMPO, 'lcd_v')): bildplatte(n, 'Licht_Anzeige', (x - .0178, y - .0272, x + .0178, y - .0272 + .0127), F[k], g, z + .0010, m, .0012)
    for v, k in ((-1, 'blink_l'), (1, 'blink_r')): bildplatte(n, 'Licht_Anzeige', (v * .0665 - .0098, .1318, v * .0665 + .0098, .1478), F[k], g, z + .0011, m, .001)
    for (x, y), k in ((TA.DREHZAHL, 'licht'), (TA.TEMPO, 'abgas')): bildplatte(n, 'Licht_Anzeige', (x - .0076, y - .0428, x + .0076, y - .0428 + .0114), F[k], g, z + .0011, m, .001)
    for x in (-.159, -.139, .124, .144): n.quader('tastegrau', (.0135, .0082, .0040), (x, -.0480, .0010), .0014, m)
    # Lüfterdüsen: Ring, drehbarer Einsatz mit schrägen Lamellen
    for i, (x, y) in enumerate(DUESE):
        mm = pm(x, y, 0, 38 - 20 * i); n.dreh('silber', [(.0415, 0), (.0415, .0050), (.0400, .0085), (.0365, .0104), (.0335, .0098), (.0322, .0075), (.0318, .0030), (.0312, -.0240)], n=44, mx=mm); n.dreh('silber', [(.0300, .0010), (.0300, .0050), (.0286, .0062), (.0274, .0050), (.0270, -.006)], n=40, mx=mm); n.platte('dunkel', kreis(0, 0, .0315, 32), -.0238, mm)
        for j in range(-3, 4): y_ = j * .0076; b = 2 * math.sqrt(max(1e-6, .0276 ** 2 - y_ * y_)); n.quader('silber' if abs(j) % 2 == 0 else 'griffschwarz', (b, .0016, .0125), (0, 0, 0), .0006, mm @ verschiebe(0, y_, -.0030) @ drehe('x', 34))
        n.quader('griffschwarz', (.0050, .0520, .0060), (0, 0, .0012), .0018, mm); n.dreh('griffschwarz', [(.0062, 0), (.0062, .0062), (.0046, .0076), (0, .0080)], n=18, mx=mm)
    # Mulden: links leer, rechts mit Haltestellenbremse (der Hebel selbst ist beweglich)
    for f_ in MULDEN: _mulde(n, f_, .013, 'pultflaeche', 'pultflaeche', m)
    # Schalterblöcke: vertieftes Feld mit Rahmen
    for B in (BL, BR): g_ = block(B); _mulde(n, g_, .0060, 'dunkel', 'dunkel', m); n.prisma('griffschwarz', g_.buffer(.0040).difference(g_.buffer(.0002)), -.001, .0016, .0010, m)
    # Lichtschalter und Gangwahl: Skalenring
    T = (2048, 1024)
    for (x, y), k in ((LICHT, 'licht'), (GANG, 'gang')): mm = pm(x, y); n.dreh('griffschwarz', [(.0372, 0), (.0372, .0022), (.0360, .0034), (.0342, .0034), (.0338, .0020)], n=40, mx=mm); a, b, c, d = TA.TF[k]; n.platte('Licht_Tafeln', kreis(0, 0, .0340, 36), .0021, mm, uv=lambda p, a=a, b=b, c=c, d=d: np.c_[(a + (p[:, 0] / .070 + .5) * (c - a)) / T[0], 1 - (b + (.5 - p[:, 1] / .070) * (d - b)) / T[1]])
    # Türtaster: Fassungen
    for (x, y), _, _ in TASTER.values(): n.dreh('griffschwarz', [(.0192, 0), (.0192, .0034), (.0180, .0046), (.0164, .0046), (.0160, .0010)], n=30, mx=pm(x, y))
    n.dreh('chrom', [(.0052, 0), (.0052, .0018), (.0036, .0022), (0, .0020)], n=16, mx=pm(-.418, -.052)); return n


# ---------------------------------------------------------------- bewegliche Teile der Tafel
def wippe(name, b=.0220, h=.0440, mat='Licht_Tasten'):
    """Wipptaste mit Aufdruck in eigenen Achsen; kippt um x."""
    i = TA.TASTEN.index(name); u0, v0 = i % 8 / 8, 1 - (i // 8 + 1) / 4; n = kissen(mat, rrecht(-b / 2, -h / 2, b / 2, h / 2, .0022, 3), lambda x, y: .0030 * np.abs(2 * y / h) ** 1.5, .0062, -.0062, .0014, .0046, 2); return n.uv(lambda P, N: np.c_[u0 + (.03 + .94 * np.clip(P[:, 0] / b + .5, 0, 1)) / 8, v0 + (.01 + .98 * np.clip(P[:, 1] / h + .5, 0, 1)) / 4])


def _knopf(griff=True):
    """Drehknopf mit Griffsteg und weißem Strich; dreht um z."""
    n = Netz(); n.dreh('griffschwarz', [(.0215, .0024), (.0215, .0060), (.0205, .0082), (.0175, .0098), (.0100, .0104), (0, .0104)], n=32); n.anhang(kissen('griffschwarz', rrecht(-.0062, -.0200, .0062, .0200, .0060, 5), lambda x, y: .004 * (1 - (y / .020) ** 2), .0190, .006, .0036, .004, 3)); n.quader('schriftweiss', (.0016, .0100, .0006), (0, .0135, .0216), 0); return n


def _zeiger(l, b, r, zurueck):
    n = Netz(); n.prisma('Licht_Zeiger', Polygon([(-zurueck, -b), (l * .86, -b * .55), (l, 0), (l * .86, b * .55), (-zurueck, b)]), .0030, .0040, .0003); n.dreh('zeigernabe', [(r, .0012), (r, .0046), (r * .8, .0060), (0, .0066)], n=28); return n


def teile():
    T = {}; z = -.0162
    for n, p, w in (('Zeiger_Drehzahl', TA.DREHZAHL, TA.W_N(1.8)), ('Zeiger_Tempo', TA.TEMPO, TA.W_V(0))): T[n] = (_zeiger(.0475, .0013, .0088, .013), pm(*p, z, w), dict(winkel=float(w)))
    for n, k in (('Tank', .72), ('Kuehl', .50), ('Luft1', .80), ('Luft2', .78)): x, y = TA.KLEIN[n]; w = TA.W_K(k); T['Zeiger_' + n] = (_zeiger(.0205, .0008, .0046, .004), pm(x, y - TA.KN * TA.UHR_L, z, w), dict(winkel=float(w), stand=k))
    for B in (BL, BR):
        m = pm(*B['ort'], -.0004, B['w']); rx, ry = B['raster']
        for i, zeile in enumerate(B['tasten']):
            for j, t in enumerate(zeile): T['Taste_' + t] = (wippe(t, rx - .0035, ry - .0050), m @ verschiebe((j - 2) * rx, (.5 - i) * ry, 0) @ drehe('x', 5), dict(kipp=-10.))
    T['Knopf_Licht'] = (_knopf(), pm(*LICHT, 0, -70), dict(grad=-70.)); T['Knopf_Gang'] = (_knopf(), pm(*GANG, 0, 35), dict(grad=35.))
    # Haltestellenbremse: kleiner Hebel mit runder Kappe
    n = Netz(); n.dreh('griffschwarz', [(.0120, -.012), (.0120, -.004), (.0100, .001), (.0060, .004), (.0052, .016), (.0080, .021), (.0105, .027), (.0105, .032), (.0085, .0365), (0, .0385)], n=26); n.dreh('Licht_HSB', [(.0060, .0372), (.0055, .0386), (0, .0392)], n=20); T['Hebel_Haltestellenbremse'] = (n, pm(.341, .046, 0, 0), dict(hub=-.006))
    G = (2048, 1024)
    for k, ((x, y), feld, mat) in TASTER.items():
        a, b, c, d = TA.TF[feld]; n = Netz(); r = .0156; n.dreh(mat, [(r, .001), (r, .0105), (r - .0012, .0128), (r - .0036, .0140), (0, .0146)], n=30); n.uv(lambda P, N, a=a, b=b, c=c, d=d: np.c_[(a + (np.clip(P[:, 0] / (2 * r + .003), -.5, .5) + .5) * (c - a)) / G[0], 1 - (b + (.5 - np.clip(P[:, 1] / (2 * r + .003), -.5, .5)) * (d - b)) / G[1]]); T[k] = (n, pm(x, y), dict(hub=-.005))
    return T


# ---------------------------------------------------------------- Lenkrad und Hebel
RL = .240                                                       # Halbmesser des Lenkrads
def _oeffnungen():
    l = rundeck([(-.2085, -.052), (-.112, -.050), (-.096, -.072), (-.100, -.148), (-.121, -.171), (-.164, -.148), (-.2005, -.104)], [.016, .020, .018, .018, .018, .10, .10], 5); r = affinity.scale(l, -1, 1, origin=(0, 0)); w = np.radians(np.linspace(-111.5, -68.5, 14)); u = Polygon(np.r_[.2065 * np.c_[np.cos(w), np.sin(w)], [(.060, -.138), (.044, -.126), (-.044, -.126), (-.060, -.138)]]).buffer(-.008, join_style=1).buffer(.008, join_style=1)
    w = np.radians(np.linspace(0, 180, 40)); o = Polygon(np.r_[.2065 * np.c_[np.cos(w), np.sin(w)], kurve([(-.2065, -.012), (-.176, .004), (-.115, .037), (-.045, .054), (.045, .054), (.115, .037), (.176, .004), (.2065, -.012)], 5)]).buffer(-.012, join_style=1).buffer(.012, join_style=1); return [l, r, u, o]


def lenkrad():
    """Vier breite Speichen als eine Schale mit vier Öffnungen, Kranz mit genarbtem Griff, Markenschild; eigene Achsen, Drehung um z."""
    n = Netz(); w = np.linspace(0, 2 * math.pi, 19); n.dreh('lenkradkranz', [(RL + .0155 * math.cos(v), .0168 * math.sin(v)) for v in w], n=88, winkel=60)
    s = Point(0, 0).buffer(RL - .006, 48); tief = lambda x, y: (lambda q: -.036 * (1 - q * q * (3 - 2 * q)))(np.clip((np.hypot(x, y) - .085) / (RL - .012 - .085), 0, 1)) + .008 * np.exp(-(x / .10) ** 4 - ((y + .005) / .066) ** 4); f = s
    for o in _oeffnungen(): f = f.difference(o)
    n += _schale('lenkradplaste', f, tief, .0065, -.0125, .0065, .0125)
    # Markenschild: Schrift und Löwe auf dunklem Grund mit hellem Rand
    q = rundeck([(-.040, .036), (.040, .036), (.0465, .018), (.043, -.026), (.034, -.032), (-.034, -.032), (-.043, -.026), (-.0465, .018)], [.006, .006, .012, .010, .008, .008, .010, .012], 5); h = -.036 + .0085 + .0065; n.prisma('griffschwarz', q.buffer(.003), h - .010, h + .0012, .002); n.prisma('chrom', q.difference(q.buffer(-.0017)), h, h + .0026, .0006); n.platte('band', q.buffer(-.0015), h + .0016); n.prisma('chrom', affinity.translate(Z.man(.060, .0150), 0, .014), h + .0014, h + .0026, .0004); n.prisma('chrom', affinity.translate(affinity.scale(Z.loewe(.040, .024)[1], 1.25, 1.25, origin=(0, 0)), 0, -.0140), h + .0014, h + .0024, .0003)
    # Nabe nach unten
    n.dreh('lenkradplaste', [(0, -.090), (.040, -.090), (.046, -.084), (.051, -.060), (.052, -.046), (0, -.046)], n=32); return n


def _schale(mat, form, h, oben, unten, fase, d):
    """Platte mit Öffnungen, deren Höhe h(x, y) folgt, alle Kanten rund."""
    from scipy.spatial import Delaunay
    import shapely
    from shapely.geometry.polygon import orient
    f = orient(form, 1.0); n = Netz(); grad = lambda q: einheit(np.c_[-(h(q[:, 0] + 1e-4, q[:, 1]) - h(q[:, 0] - 1e-4, q[:, 1])) / 2e-4, -(h(q[:, 0], q[:, 1] + 1e-4) - h(q[:, 0], q[:, 1] - 1e-4)) / 2e-4, np.ones(len(q))]); innen = []
    def gleich(c):
        c = A(c)[:, :2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; k = max(12, int(round(L[-1] / (d * .55)))); s = np.arange(k) / k * L[-1]; return np.c_[np.interp(s, L, c[:, 0]), np.interp(s, L, c[:, 1])]
    for ring in [f.exterior, *f.interiors]:
        p = gleich(ring.coords); t = einheit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); o = np.c_[t[:, 1], -t[:, 0]]; P, N = [], []
        for w in np.linspace(-1, 1, 9):
            a = math.radians(90 * w); q = p - o * (fase * (1 - math.cos(a))); m_ = (oben + unten) / 2; hh = (oben - unten) / 2 - fase; z = m_ + (hh if w > 0 else -hh if w < 0 else 0) + fase * math.sin(a); P.append(np.c_[q, h(q[:, 0], q[:, 1]) + z]); g = grad(q); N.append(einheit(np.c_[o, np.zeros(len(o))] * math.cos(a) + g * math.sin(a)))
        k = len(p); T = np.concatenate([[(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k) for i in range(k)] + [(r * k + i, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for i in range(k)] for r in range(len(P) - 1)]); n.dazu(np.concatenate(P), T, mat, np.concatenate(N)); innen.append(P[-1][:, :2])
    g = Polygon(innen[0], innen[1:]).buffer(0); x0, y0, x1, y1 = g.bounds; hh = d * .866; G = A([(x + d / 2 * (j % 2), y) for j, y in enumerate(np.arange(y0 + hh / 2, y1, hh)) for x in np.arange(x0, x1, d)]); G = G[shapely.contains_xy(g.buffer(-d * .5), G[:, 0], G[:, 1])]; Q = np.r_[np.concatenate(innen), G]; T = Delaunay(Q).simplices; c = Q[T].mean(1); T = T[shapely.contains_xy(g, c[:, 0], c[:, 1])]; a = Q[T]; u, v = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; kr = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; T = np.where((kr > 0)[:, None], T, T[:, [0, 2, 1]])[np.abs(kr) > 1e-10]
    z = h(Q[:, 0], Q[:, 1]); N = grad(Q); n.dazu(np.c_[Q, z + oben], T, mat, N); n.dazu(np.c_[Q, z + unten], T[:, ::-1], mat, -N); return n


def saeule():
    """Verkleidung der Lenksäule vom Boden bis unter das Lenkrad."""
    n = Netz(); m = lm(); W = kurve([(XF, 5.335, .60), (XF, 5.300, .80), (XF, 5.215, .97), (XF, 5.105, 1.100), (XF, 5.020, 1.190)], 6); n.zug('haube', rund([(-.080, -.062), (.080, -.062), (.080, .062), (-.080, .062)], .030, 4), W, oben=(0, 1, 0), skala=np.interp(np.arange(len(W)), [0, 8, len(W) - 1], [1.25, 1.12, .82])); n.prisma('haube', rrecht(-.066, -.060, .066, .062, .026), -.205, -.096, .012, m, stufen=3); n.dreh('griffschwarz', [(.052, -.098), (.052, -.092), (.044, -.088)], n=28, mx=m); return n


def hebel():
    """Kombihebel links (Blinker, Fernlicht, Wischer, Hupe) und Retarderhebel rechts, je in eigenen Achsen: nach außen gebaut, z zum Fahrer."""
    n = Netz(); w = kurve([(0, 0, 0), (.040, .004, .004), (.085, .010, .010)], 4); n.rohr('griffschwarz', w, np.linspace(.0085, .0105, len(w)), 14); mm = rahmen((.085, .010, .010), (1, .085, .12), (0, 1, 0)) @ drehe('y', 90)
    n.dreh('griffschwarz', [(.0108, 0), (.0142, .003), (.0150, .010), (.0150, .040), (.0140, .043), (.0134, .044), (.0134, .046), (.0140, .047), (.0150, .050), (.0150, .076), (.0138, .080), (.0128, .081)], n=24, mx=mm); n.dreh('tasthell', [(.0126, .080), (.0126, .087), (.0112, .0905), (.0070, .0920), (0, .0924)], n=24, mx=mm)
    for i in range(12): n.quader('griffschwarz', (.0012, .0026, .022), (.0152 * math.cos(i * math.pi / 6), .0152 * math.sin(i * math.pi / 6), .063), .0004, mm)
    r = Netz(); w = kurve([(0, 0, 0), (.045, .004, .004), (.095, .012, .012)], 4); r.rohr('griffschwarz', w, np.linspace(.0085, .0075, len(w)), 14); mm = rahmen((.092, .0115, .0115), (1, .10, .10), (0, 1, 0)) @ drehe('y', 90); r.dreh('griffschwarz', [(.0076, 0), (.0110, .004), (.0135, .012), (.0140, .030), (.0128, .050), (.0100, .060), (.0050, .0655), (0, .0665)], n=22, mx=mm)
    return {'Hebel_Kombi': (n.gespiegelt(), lm() @ verschiebe(-.060, .012, -.120), dict(hebel=1)), 'Hebel_Retarder': (r, lm() @ verschiebe(.060, .010, -.120), dict(hebel=1))}


def fest():
    n = koerper(); n += tafel(); n += saeule(); return n
