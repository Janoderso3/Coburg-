"""Außen: Blech, Scheiben, Front, Heck, Leuchten, Dach und Unterseite des Citaro C2 (Solo, zwei Doppeltüren) in der Ausführung der SÜC Coburg.

Alle Umrisse sind Maße aus der Seitenansicht des Herstellers und aus zurückgerechneten Pressefotos (Front links und rechts gemittelt)."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, SV, SH, ZG, ZS, ZD, ZF, UF, UHK, U0, U1, U2, U3, U4, U5, U6, U7, U8, YV, YH, RAD, QV, LV, ort, normale, halb, stufe, stueck, rand, platte, mulde, feld, links, spiegeln, u_front, u_heck, u_seite, nenn, zunten, gurt
from netz import Netz, polys, dreiecke, rrecht, kreis, rund, rundeck, rundweg, kurve, spline1, einheit, verschiebe, drehe, streck, rahmen, gitter_t

TUER = {1: (4.161, 5.584), 2: (-1.759, -.289)}; TZ0, TZ1 = .250, 2.340          # Türausschnitte mit Rahmen
FL = .0024                                                                     # halbe Fugenbreite
FENSTER = {'r': [(-5.700, -5.100, 1.362, 2.277, .05), (-4.980, -3.550, 1.308, 2.277, .02), (-3.420, -1.880, 1.308, 2.277, .02), (-.193, .811, 1.302, 2.278, .02), (.976, 2.330, 1.302, 2.278, .02), (2.472, 4.046, 1.302, 2.278, .02)],
           'l': [(-4.980, -3.600, 1.308, 2.277, .02), (-3.460, -1.960, 1.308, 2.277, .02), (-1.790, -.450, 1.302, 2.278, .02), (-.290, .745, 1.302, 2.278, .02), (.905, 2.275, 1.302, 2.278, .02), (2.440, 4.020, 1.302, 2.278, .02)]}
KIPP = {'r': [(-3.353, -1.943)], 'l': [(-3.425, -2.035), (2.459, 3.890)]}; KZ = (2.030, 2.262)      # Klappfenster
MARKER = {'r': [3.967, 1.008, -1.965, -3.353], 'l': [3.967, 1.008, -1.965, -3.353]}
MASKE = [(0, .9825), (.186, .982), (.335, .983), (.479, .986), (.600, .991), (.660, .9945), (.690, .9925), (.734, .971), (.771, .952), (.806, .941), (.845, .938), (.897, .947), (.976, .966), (1.042, .982), (1.069, .990), (1.092, 1.006), (1.108, 1.022), (1.117, 1.037)]
SAEULE_I = [(1.121, 1.060), (1.123, 1.094), (1.125, 1.160), (1.126, 1.500), (1.129, 1.900), (1.134, 2.250), (1.138, 2.421), (1.148, 2.522), (1.160, 2.614), (1.169, 2.713), (1.174, 2.800), (1.176, 2.860)]
SAEULE_A = [(1.272, 1.014), (1.261, 1.022), (1.247, 1.037), (1.226, 1.064), (1.215, 1.086), (1.205, 1.118), (1.200, 1.160), (1.197, 1.300), (1.1935, 1.700), (1.192, 2.100), (1.195, 2.298), (1.205, 2.423), (1.221, 2.556), (1.240, 2.665)]
LAMPE = [(.756, .491), (.771, .537), (.802, .604), (.822, .637), (.852, .668), (.897, .695), (.954, .721), (1.014, .742), (1.078, .756), (1.148, .766), (1.187, .766), (1.217, .756), (1.235, .741), (1.245, .718), (1.251, .690), (1.254, .664), (1.238, .633), (1.210, .595), (1.177, .560), (1.143, .533), (1.111, .519), (1.062, .513), (.930, .502), (.863, .498)]
TRAPEZ_O = [(0, .760), (.250, .758), (.450, .754), (.590, .747), (.697, .735)]; TRAPEZ_S = [(.697, .735), (.617, .658), (.540, .583)]
LAECHELN = [(0, .5085), (.129, .512), (.225, .526), (.323, .543), (.390, .552), (.425, .5585), (.478, .568), (.518, .579), (.540, .583)]
STOSSFUGE = [(.757, .493), (.744, .472), (.727, .431), (.713, .382), (.701, .341), (.690, .290)]
GRAT = [(0, .497), (.257, .513), (.393, .530), (.525, .547), (.585, .560), (.617, .583), (.647, .618), (.677, .658), (.706, .696), (.729, .728), (.757, .760), (.790, .781), (.836, .796), (.900, .812), (.990, .830)]
GRAT_U = [(.700, .290), (.716, .308), (.746, .336), (.764, .350), (.831, .363), (.897, .372), (.962, .377), (1.003, .387), (1.041, .415), (1.085, .459), (1.114, .489), (1.141, .521)]
NEBEL = (.9165, .437, .066, .0375)
HS_RAND = [(1.0885, 2.80), (1.088, 2.710), (1.080, 2.450), (1.060, 2.200), (1.030, 2.000), (1.005, 1.890), (.967, 1.795)]
KLAPPE_H = [(.967, 1.795), (1.030, 1.792), (1.076, 1.761), (1.100, 1.706), (1.103, 1.535), (1.090, 1.250), (1.071, 1.018), (1.055, .842)]
LAMPE_H = [(1.106, 1.533), (1.212, 1.532), (1.247, 1.495), (1.258, 1.435), (1.2635, 1.322), (1.2665, 1.062), (1.262, .955), (1.222, .893), (1.060, .847), (1.071, 1.018), (1.090, 1.250)]


def u_(y, s): return float(y) if s == 'r' else float(links(y))
def seite(y0, y1, z0, z1, s, r=0.0, n=5): return feld(y0, y1, z0, z1, s == 'r', r, n)
def strich(pts, b=FL): return LineString([tuple(map(float, p)) for p in pts]).buffer(b, cap_style=2, join_style=2)
def beide(f): return unary_union([f, spiegeln(f)])
def um_heck(f): return affinity.affine_transform(f, [-1, 0, 0, 1, 2 * UHK, 0])
def dicht(p, d=.03): return H.dicht(A(p, float), d)
def _bahn(pts, f):
    """Linie aus wirklichen Koordinaten (Vorder-, Heck- oder Seitenansicht) auf die Haut: (u, Nennhöhe)."""
    p = A(pts, float); z = p[:, 1].copy()
    for _ in range(4): u = f(p[:, 0], z); z = np.where(p[:, 1] > 2.5, nenn(u, np.minimum(p[:, 1], 9)), p[:, 1])
    return np.c_[u, z]
def vorn(pts, d=.02, lippe=True): return _bahn(dicht(pts, d), lambda x, z: u_front(x, z, lippe))
def heck_(pts, d=.02): return _bahn(dicht(pts, d), u_heck)
def seit(pts, s, d=.02): return _bahn(dicht(pts, d), lambda y, z: u_seite(y, z, s == 'r'))
def form_v(pts, r=0., d=.02, lippe=True): q = A(pts, float) if not np.any(r) else rund(pts, r); return Polygon(vorn(np.r_[q, q[:1]], d, lippe)).buffer(0)
def form_h(pts, r=0., d=.02): q = A(pts, float) if not np.any(r) else rund(pts, r); return Polygon(heck_(np.r_[q, q[:1]], d)).buffer(0)
def form_s(pts, s, r=0., d=.02): q = A(pts, float) if not np.any(r) else rund(pts, r); return Polygon(seit(np.r_[q, q[:1]], s, d)).buffer(0)


# ---------------------------------------------------------------- Blechbild der Front
def _formen():
    """Maskenlinie und Relief der Front an die Haut melden, bevor irgendetwas vernetzt wird."""
    m = vorn(MASKE, .02, False); a = np.abs(m[:, 0] - UF); o = np.argsort(a); H._lippe = (np.r_[a[o], a[o][-1] + .02, 3.], np.r_[m[o, 1], 1.10, 1.10])
    k = vorn(SAEULE_I, .02, False); ak = np.abs(k[:, 0] - UF); H.KANTE_A = np.interp([2.40, 2.52, 2.61, 2.71, 2.80], k[:, 1], ak).tolist()
    sp = lambda L: A(L, float) * [-1, 1]; zu = lambda L: Polygon(np.r_[A(L, float), sp(L)[::-1]]).buffer(0); O, S_, L_ = LineString(TRAPEZ_O + [(.72, .728)]), LineString(TRAPEZ_S), LineString(LAECHELN); G = LineString(GRAT); R = LineString(GRAT_U)
    T = zu(TRAPEZ_O + TRAPEZ_S[1:] + LAECHELN[::-1][1:]); W = Polygon(GRAT + [(1.5, .83), (1.5, .1), (-.5, .1), (-.5, .497)]).buffer(0)
    lu = [(1.111, .519), (1.062, .513), (.930, .502), (.863, .498), (.756, .491)]; N = Polygon(GRAT_U + lu + STOSSFUGE[1:]).buffer(0); lu_, sf = LineString(lu + [(1.143, .533)][::-1]) if False else LineString([(1.143, .533)] + lu), LineString(STOSSFUGE)
    P = zu([(0, .4735), (.262, .4725), (.286, .457), (.307, .412), (.345, .330), (.352, .20)]); [shapely.prepare(q) for q in (T, W, N, P)]
    def f(a, z):
        p = shapely.points(a, z); d = lambda g: shapely.distance(g, p); inn = lambda g: shapely.contains(g, p); oben = np.interp(a, *zip(*TRAPEZ_O)); unt = np.interp(a, *zip(*LAECHELN)); t = np.clip((z - unt) / np.maximum(oben - unt, .01), 0, 1)
        r = np.where(inn(T), -(.002 + .011 * t ** 1.3) * stufe(0, .006, d(O)) * stufe(0, .016, d(S_)) * stufe(0, .016, d(L_)), 0.)
        s = np.where(inn(W), 1, -1) * d(G); r = r + .0095 * stufe(-.010, .012, s) * (1 - stufe(.03, .15, s)) * (1 - stufe(.78, .98, a)) * stufe(-.02, .0, .83 - z)
        r = r + np.where(inn(N), -.026 * stufe(-.002, .024, d(R)) * stufe(0, .045, d(lu_)) * stufe(0, .060, d(sf)), 0.); return r + np.where(inn(P), -.008 * stufe(0, .012, d(P.exterior)), 0.)
    H._bild = H._tafel(f, (0., 1.32), (.28, .90), .0025)
_formen()


# ---------------------------------------------------------------- Felder der Haut
def ganz():
    u = np.unique(np.round(np.r_[np.linspace(U0, U1, 60), np.linspace(U1, U4, 90), np.linspace(U4, U5, 60), np.linspace(U5, U8, 90)], 6)); return Polygon(np.r_[np.c_[u, zunten(u)], [(U8, ZD), (U0, ZD)]])
def bogen(s, pts): f = Polygon(pts); return f if s == 'r' else affinity.affine_transform(f, [-1, 0, 0, 1, U4 + SV, 0])


def front_schwarz():
    """Schwarze Front: Windschutzscheibe mit Druckrand, unteres Feld mit den Wischern und Anzeigenhaube."""
    r = np.r_[vorn(MASKE, .02, False), vorn(SAEULE_I, .03, False)]; r = r[r[:, 1] < ZD - 1e-4]; e = r[-1, 0]; r = np.r_[r, [(e, ZD)]]; l = r * [-1, 1] + [2 * UF, 0]; return Polygon(np.r_[r, l[::-1]]).buffer(0)


def seite_schwarz(s):
    """Schwarzes Seitenband samt rundem Eckglas vorn, runder Oberkante vorn und hinten und Platz für die Dachleiste."""
    g = H.GURT_R if s == 'r' else H.GURT_L; u = [p for p in g if p[0] > -5.70]; yg = np.linspace(-5.66, 5.30 if s == 'r' else 5.50, 260); un = [(-5.723, 1.329)] + list(zip(yg, gurt(yg, s == 'r'))) + ([(5.45, .990), (5.58, 1.000), (5.66, 1.009)] if s == 'r' else [(5.562, .998), (5.66, 1.008)])
    ecke = vorn([(x if s == 'r' else -x, z) for x, z in SAEULE_A], .02); ob = seit([(5.672, 2.690), (5.640, 2.722), (5.597, 2.753), (5.565, 2.771), (5.530, 2.784), (5.45, 2.786), (-5.655, 2.786), (-5.700, 2.779), (-5.742, 2.757), (-5.770, 2.722), (-5.782, 2.675), (-5.781, 2.600), (-5.723, 1.329)], s, .04); q = np.r_[seit(un, s, .5), ecke, ob]
    if s == 'r': q[:, 0] = np.where(q[:, 0] > U7, q[:, 0] - H.UM, q[:, 0])
    return Polygon(q).buffer(0)


HS_UNTEN = [(0, 1.781), (.558, 1.781), (.590, 1.771), (.640, 1.742), (.665, 1.730), (.687, 1.726), (.710, 1.728), (.967, 1.795)]; FASE_H = [(0, 1.670), (.567, 1.700), (.651, 1.662), (.707, 1.653), (.827, 1.686), (.966, 1.723), (1.003, 1.784)]
def heck_schwarz():
    r = HS_RAND[::-1]; u = HS_UNTEN; hr = heck_(u + r[1:], .02); hl = hr * [-1, 1] + [2 * UHK, 0]; return Polygon(np.r_[hr, hl[::-1]]).buffer(0)


def _beidseits(L): return [(x, z) for x, z in L] + [(-x, z) for x, z in L[::-1]]
def fase_form(): return wickel(form_h([(-x, z) for x, z in HS_UNTEN[::-1]] + HS_UNTEN[1:] + [(1.003, 1.784)] + FASE_H[:-1][::-1] + [(-x, z) for x, z in FASE_H[1:]], 0, .02))
def klappenfase():
    """Obere Kante der Motorklappe: lackierte Fläche, die hinter die schwarze Scheibe zurückweicht."""
    f = form_h([(-x, z) for x, z in HS_UNTEN[::-1]] + HS_UNTEN[1:] + [(1.003, 1.784)] + FASE_H[:-1][::-1] + [(-x, z) for x, z in FASE_H[1:]], 0, .02); uv = lambda L: LineString(heck_([(-x, z) for x, z in L[::-1]] + L[1:], .02)); p, t = H.zerlege(f, np.linspace(UHK - 1.05, UHK + 1.05, 60), np.linspace(1.65, 1.80, 8)); q = shapely.points(p); a, b = shapely.distance(uv(HS_UNTEN), q), shapely.distance(uv(FASE_H), q); P = ort(p[:, 0], p[:, 1], -.024 * b / np.maximum(a + b, 1e-6)); g = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); return Netz().dazu(P, np.where((g[:, 1] > 0)[:, None], t[:, [0, 2, 1]], t), 'lack', winkel=40)
MULDE_K = [(.508, .7270), (.470, .657), (.437, .593), (.404, .5725), (.350, .560)]
def kennzeichenmulde(): return form_h(_beidseits(MULDE_K), 0, .03)
def rueckleuchte(v): return form_h([(v * x, z) for x, z in LAMPE_H], 0, .02)
def naht_post(s):
    """Hintere Blechkante der Seite zur Ecke."""
    return seit([(-5.640, .30), (-5.640, .368), (-5.694, .980), (-5.723, 1.329)], s, .05)


def fugen():
    """Alle Blechfugen als schmale Flächen auf der Haut."""
    f = []; V = lambda pts, b=FL: [f.append(strich(vorn([(v * x, z) for x, z in pts], .03), b)) for v in (1, -1)]; R = lambda pts, b=FL: [f.append(strich(heck_([(v * x, z) for x, z in pts], .03), b)) for v in (1, -1)]
    V([(1.042, 1.00), (1.038, .981), (.998, .735)], .0034); V(LAECHELN, .0032); V([(.540, .583), (.659, .5965), (.803, .606)], .0030); V(STOSSFUGE, .0034); V([(1.108, 1.030), (1.150, 1.043), (1.232, 1.060)], .0030); V([(1.130, 2.421), (1.212, 2.421)], .0022)
    for s in 'rl':
        S = lambda pts, b=FL: f.append(strich([(u_(y, s), z) for y, z in pts], b)); E = lambda pts, b=FL: f.append(strich(seit(pts, s, .03), b)); g = lambda y: float(gurt(y, s == 'r'))
        E([(5.752, .686), (5.739, 1.014)], .0020); E([(5.849, .664), (5.806, .677), (5.752, .686), (5.600, .688)] + ([(4.100, .690)] if s == 'l' else []), .0026); E([tuple(p) for p in [(-5.640, .30), (-5.640, .368), (-5.694, .980), (-5.723, 1.329)]], .0022)
        E([(-5.690, .980), (-5.845, .980)], .0020)
        for y in ((-5.022, -3.500, 2.404) if s == 'r' else (-4.715, -3.520, .285, 2.355, 4.100)): S([(y, .24), (y, g(y))], .0022)
        if s == 'l': S([(-3.520, .806), (-4.715, .806)], .0018); S([(4.100, .806), (4.100, .81)], .001)
        else: S([(2.460, .505), (2.612, .505), (2.612, .800), (2.460, .800), (2.460, .505)], .0018)
        E([(-5.785, 2.685), (-5.90, 2.685)], .0020)
    R([(1.086, 2.685), (1.235, 2.685)], .0020); R(KLAPPE_H, .0030); R([(.508, .7305), (.560, .7415), (.616, .7535), (1.055, .8395)], .0030); R([(0, .7265), (.460, .7275), (.508, .7305)], .0024); R([(1.030, .832), (1.052, .782), (1.046, .700), (1.020, .583), (.855, .502), (.805, .400)], .0026); R([(.218, .562), (.194, .400)], .0016)
    g = unary_union(f); return unary_union([g, affinity.translate(g, H.UM), affinity.translate(g, -H.UM)]).intersection(sbox(U0, 0, U8, ZD))


def _hinten(q): return np.where((q[:, :1] < U1) * [True, False], q + [H.UM, 0], q)      # Punkte der rechten Seite an das Ende der Abwicklung legen
def wickel(f): return unary_union([f, affinity.translate(f, H.UM), affinity.translate(f, -H.UM)]).intersection(sbox(U0, 0, U8, 9))


# ---------------------------------------------------------------- Blech, schwarzes Band, Scheiben
_ys = lambda a, b, n: np.linspace(a, b, n)
def _raster():
    """Feines Raster: Front mit Blechbild, Radläufe; sonst grob."""
    b = [_ys(y - .78, y + .72, 31) for y in (YV, YH)]; b = np.concatenate(b); return np.unique(np.round(np.r_[H.RU, b, links(b), np.arange(U1 + .10, U4 - .10, .025)], 6))
RUF = _raster(); RZF = np.unique(np.round(np.r_[H.RZ, np.arange(.30, 1.00, .0275), np.arange(1.0, 1.26, .03)], 5))


def blech():
    n = Netz(); G = ganz(); fu = fugen(); FS = front_schwarz(); HS = wickel(heck_schwarz()); SB = {s: seite_schwarz(s) for s in 'rl'}; band = wickel(unary_union(list(SB.values()))); tueren = unary_union([feld(a, b, 0, TZ1) for a, b in TUER.values()]); loch = unary_union([bogen(s, B) for s in 'rl' for B in (H.BOGEN_V, H.BOGEN_H)])
    lampen = [beide(form_v(LAMPE)), wickel(unary_union([rueckleuchte(1), rueckleuchte(-1)])), beide(nebelloch())]; aus = unary_union([tueren, loch, fase_form(), wickel(kennzeichenmulde())] + lampen)
    post = wickel(unary_union([Polygon(np.r_[heck_([(v * x, z) for x, z in HS_RAND if z < 2.69] + [(v * 1.030, 1.792), (v * 1.076, 1.761), (v * 1.100, 1.706), (v * 1.106, 1.533), (v * 1.212, 1.532), (v * 1.244, 1.50)], .03), _hinten(seit([(-5.86, 1.50), (-5.735, 1.50), (-5.781, 2.600), (-5.782, 2.683)], s, .05)), heck_([(v * 1.235, 2.683), (v * 1.0875, 2.683)], .03)]).buffer(0) for v, s in ((1, 'r'), (-1, 'l'))]))
    schwarz = unary_union([band, FS, HS, post]); lack = G.difference(unary_union([schwarz, aus, fu]))
    # Nähte des Blechbilds in das Netz schneiden, damit die Kanten scharf bleiben
    vz = sbox(U1 + .10, 0, U4 - .10, 1.06); n += stueck('lack', lack.difference(vz), ru=RUF, rz=RZF, innen=.004); rest = lack.intersection(vz)
    for k in teiler(): n += stueck('lack', rest.intersection(k), ru=RUF, rz=RZF, innen=.0025); rest = rest.difference(k)
    n += stueck('lack', rest, ru=RUF, rz=RZF, innen=.0025); n += stueck('fuge', fu.intersection(G).difference(unary_union([aus, schwarz])), -.005, ru=RUF, rz=RZF); n += klappenfase(); km = kennzeichenmulde(); n += rand('lack', km, [(0, 0), (.003, -.002), (.020, -.027), (.024, -.029)], .03); n += stueck('lack', km.buffer(-.024, join_style=2), -.029); n += rand('lack', unary_union([FS, band, HS, post]), [(0, -.026), (0, 0)], .03, wo=lambda p: p[:, 1] < ZD - .002).umgedreht()
    n += seitenband(band, tueren, fu); n += stueck('band', post.difference(unary_union([fu, band]))); n += front(FS); n += heck(HS, fu); kant = unary_union([tueren, loch]).intersection(G); n += rand('lack', kant, [(0, -.045), (0, -.003), (-.0015, -.0005), (-.003, 0)], .03, wo=lambda p: p[:, 1] > .262).umgedreht(); n += leuchten(); n += klappen(); return n


def teiler():
    """Flächen, deren Ränder Knicke im Blechbild der Front sind."""
    a = lambda L: [(x, z) for x, z in L]; T = TRAPEZ_O + TRAPEZ_S[1:] + LAECHELN[::-1][1:]; o = [(x, z - .006) for x, z in TRAPEZ_O]; o[-1] = (.688, .728); kern = o + [(.606, .652), (.530, .580)] + LAECHELN[::-1][1:]; f = lambda L: form_v(a(L) + [(-x, z) for x, z in L[::-1] if x > 0])
    oben = [(x, z + .012) for x, z in GRAT[:-1]]; unten = [(x, z - .010) for x, z in GRAT[:-1]]; streif = [form_v([(v * x, z) for x, z in oben + unten[::-1]]) for v in (1, -1)]; gu = [form_v([(v * x, z) for x, z in [(x - .006, z + .022) for x, z in GRAT_U[2:-1]] + GRAT_U[2:-1][::-1]]) for v in (1, -1)]; kz = [(.262, .4725), (.286, .457), (.307, .412), (.345, .330), (.352, .29)]; mulde_ = [form_v([(0, .4735)] + L + [(-x, z) for x, z in L[::-1]]) for L in ([(x - .014, z - (.012 if i == 0 else .004)) for i, (x, z) in enumerate(kz)], kz)]; return [f(kern), f(T)] + streif + gu + mulde_


def fahrerfenster():
    """Scheiben der Fahrerseite auf der Haut: vorderes Schiebefenster, unteres Glas, hinteres Fenster."""
    fl = lambda L, r: Polygon(seit(rund(L, r), 'l', .03)).buffer(0)
    return [fl([(5.500, 1.145), (4.580, 1.165), (4.562, 1.378), (5.520, 1.378)], .035), fl([(5.545, 1.470), (4.962, 1.470), (4.962, 2.262), (5.552, 2.262)], .030), fl([(4.880, 1.482), (4.366, 1.482), (4.371, 2.262), (4.880, 2.262)], .030)]
def eckglas(v):
    """Rundes Eckglas zwischen Seite und Frontscheibe (v = +1 rechts, −1 links)."""
    s = 'r' if v > 0 else 'l'; e = np.r_[seit([(5.635, 1.16), (5.655, 1.13)], s, .02), vorn([(v * 1.262, 1.115), (v * 1.240, 1.130), (v * 1.225, 1.165), (v * 1.216, 1.24), (v * 1.209, 1.70), (v * 1.207, 2.10), (v * 1.209, 2.285)], .03), seit([(5.685, 2.315), (5.655, 2.315)], s, .03)]; return Polygon(e).buffer(0).buffer(-.004).buffer(.004)


def seitenband(band, tueren, fu):
    """Glänzend schwarzes Band: Glas mit Druckrändern, Klappfenster, Anzeigen, senkrechte Stöße, Dachleiste."""
    n = Netz(); glas, kipp, an, pf, gitter = [], [], [], [], []
    for s in 'rl':
        for a, b, z0, z1, r in FENSTER[s]:
            q = seite(a, b, z0, z1, s, r); glas.append(q if a > -5.5 else Polygon(seit(rund([(-5.690, 1.365), (-5.100, 1.318), (-5.100, 2.277), (-5.720, 2.277)], [.08, .02, .02, .03]), s, .05)))
        for a, b in KIPP[s]: kipp.append(seite(a, b, *KZ, s, .035))
        for y in ((-5.022, -3.500, .893, 2.404) if s == 'r' else (-4.690, -3.535, -1.870, -.370, .825, 2.353, 4.129)): pf.append(strich([(u_(y, s), .9), (u_(y, s), ZS + .002)], .0022))
        for y in ((-1.759 + .004, -.289 - .004, 4.161 + .004) if s == 'r' else ()): pf.append(strich([(u_(y, s), TZ1 - .002), (u_(y, s), ZS + .002)], .0022))
        for a, b in (((.893, 5.584), (-1.755, -.293)) if s == 'r' else ((2.353, 4.129),)): pf.append(strich([(u_(a, s), 2.3415), (u_(b, s), 2.3415)], .0018))
    for a, b, s in ((2.614, 3.920, 'r'), (-5.180, -4.735, 'l')): an.append(seite(a, b, 2.433, 2.665, s, .012) if s == 'r' else seite(a, b, 2.560, 2.700, s, .012))
    # Fahrerseite: Schiebefenster, unteres Glas, rundes Eckglas; gegenüber das Eckglas vor Tür 1
    glas += fahrerfenster() + [eckglas(1), eckglas(-1)]; louv = [seite(4.155, 4.255, 1.215, 2.325, 'l', .004), seite(-5.690, -5.400, 1.480, 2.645, 'l', .006)]
    fest = unary_union(glas + an + louv); ki = unary_union(kipp); rahm = ki.difference(ki.buffer(-.011)); pf = unary_union(pf).difference(tueren); pf = wickel(pf)
    extra = unary_union([seite(4.126, 4.285, 1.176, 2.363, 'l').difference(seite(4.126 + .0035, 4.285 - .0035, 1.1795, 2.3595, 'l')), strich(seit([(5.556, 1.452), (4.948, 1.452), (4.948, 2.300)], 'l', .05), .0035), strich(seit([(5.585, .995), (5.585, 2.345), (5.585, 2.78)], 'l', .05), .0026), strich(seit([(5.585, 2.345), (5.66, 2.345), (5.76, 2.335)], 'l', .05), .0016)]); extra = extra.union(strich(seit([(5.592, 2.345), (5.66, 2.345), (5.76, 2.335)], 'r', .05), .0016))
    feld_ = band.difference(unary_union([tueren, fest, rahm, pf, extra])); n += stueck('band', feld_, innen=.014); n += stueck('bandfuge', unary_union([pf, extra]).intersection(band).difference(fest), -.004); klar = unary_union(glas).difference(rahm); n += stueck('glas', klar, -.0005); n += stueck('glas_anzeige', unary_union(an), -.0005)
    for q in glas + an: n += rand('band', q, [(0, -.018), (0, -.0008), (.0008, 0)], .08).umgedreht()
    n += stueck('gummi', rahm, -.006); n += rand('gummi', ki, [(0, -.006), (0, .0), (.002, .0012), (.009, .0012), (.011, -.004)], .05)
    # Lüftungsgitter hinter dem Fahrerfenster und links hinten: schmale Lamellen in dunkler Vertiefung
    for q, h, b in ((louv[0], .0185, .0055), (louv[1], .0555, .017)):
        n += mulde('bandfuge', q, .035, 'dunkel', .002); x0, z0, x1, z1 = q.bounds
        for z in np.arange(z0 + h * .7, z1 - h * .3, h): f = sbox(x0 + .004, z - b, x1 - .004, z + b); p, t = H.zerlege(f); k = (p[:, 1] - z) / b; n.dazu(ort(p[:, 0], p[:, 1], -.010 - .008 * k), t, 'plaste', winkel=30)
    for s in 'rl': n += dachleiste(s)
    return n


def dachleiste(s):
    """Schwarze Regenleiste zwischen Band und Dach; vorn steckt sie unter dem weißen Säulenkopf, hinten läuft sie rund in die Ecke."""
    y = np.r_[np.linspace(-5.70, -5.60, 5), np.arange(-5.4, 5.3, .5), np.linspace(5.30, 5.545, 6)]; u = y if s == 'r' else links(y); z = ZS + .004 + 0 * y; N = normale(u, np.full(len(u), 2.60)); b = np.c_[halb(z) * (1 if s == 'r' else -1), y, z]; b[:, 0] = ort(u, np.full(len(u), 2.70))[:, 0]
    pr = [(-.004, -.002), (.010, -.001), (.0155, .004), (.0155, .013), (.011, .0165), (.011, .022), (.0165, .026), (.0175, .050), (.014, .064), (.004, .0705), (-.012, .0715)]; n = Netz(); R = np.stack([b + N * [1, 1, 0] * a + [0, 0, h] for a, h in pr], 1); n.flaeche('leiste', R, nach=(1 if s == 'r' else -1, 0, .2), winkel=28)
    for e, w in ((0, -1), (-1, 1)): P = R[e]; n.dazu(np.r_[P, [b[e] - N[e] * .02 + [0, 0, .035]]], [(i, i + 1, len(P)) for i in range(len(P) - 1)] + [(i + 1, i, len(P)) for i in range(len(P) - 1)], 'leiste', winkel=10)
    return n


# ---------------------------------------------------------------- Front
ANZ = dict(x=1.045, z0=2.446, z1=2.832); LED = dict(x=.970, z0=2.541, z1=2.763, y=5.762)
def anzeigefenster(): return form_v([(-ANZ['x'], ANZ['z0']), (ANZ['x'], ANZ['z0']), (1.064, 2.790), (1.050, 2.832), (.600, 2.840), (0, 2.842), (-.600, 2.840), (-1.050, 2.832), (-1.064, 2.790)], [.010, .010, .02, .02, 0, 0, 0, .02, .02], .03, False)
def klarglas(): return form_v([(-1.075, 1.215), (-.55, 1.197), (0, 1.192), (.55, 1.197), (1.075, 1.215), (1.086, 2.325), (0, 2.338), (-1.086, 2.325)], [.05, 0, 0, 0, .05, .035, 0, .035], .03, False)
def standlicht(v): return form_v([(v * .912, 2.850), (v * 1.022, 2.845), (v * 1.018, 2.862), (v * .915, 2.867)], .005, .02, False)


def front(FS):
    n = Netz(); g = lambda *a, **k: stueck(*a, lippe=False, **k); naht = strich(vorn([(-1.16, ZF + .002), (1.16, ZF + .002)], .04, False), .0035).intersection(FS); klar, anz, st = klarglas(), anzeigefenster(), {v: standlicht(v) for v in (1, -1)}; rz = np.unique(np.r_[H.RZ, np.linspace(ZF + .01, ZD, 16)]); saum = FS.difference(FS.buffer(-.0045, join_style=2)).intersection(sbox(0, 1.04, 99, ZD - .001))
    ob = sbox(0, ZF + .002, 99, 9); ob_ = FS.intersection(ob).difference(unary_union([naht, anz, saum] + list(st.values()))); un = FS.difference(ob).difference(unary_union([naht, klar, saum])); n += g('frontkappe', ob_, rz=rz); n += g('frontdruck', un); n += g('fuge', naht, -.006); n += g('fuge', saum, -.004, rz=rz); n += g('glas_front', klar); n += g('glas_ziel', anz, rz=rz)
    for v, q in st.items(): n += g('Licht_Umriss_vorn', q, .0012, rz=rz); n += rand('chrom', q, [(0, -.002), (0, .001), (.0006, .0012)], .02, lippe=False)
    # Kasten der Zielanzeige: flache Tafel, dunkle Wände von der Scheibe nach hinten
    x, y = LED['x'], LED['y']; n += tafel_rahmen(anz); return n


def tafel_rahmen(anz):
    """Dunkles Gehäuse hinter der Anzeigenscheibe: Trichter vom Scheibenrand zur ebenen LED-Tafel."""
    n = Netz(); c = next(H.ringe(anz)); c = H.dicht(c, .05)[:-1]; P = ort(c[:, 0], c[:, 1], -.004, False); hinten = P.copy(); hinten[:, 1] = LED['y'] - .004; R = np.stack([P, hinten], 1); k = len(P); T = [t for i in range(k) for t in ((2 * i, 2 * ((i + 1) % k), 2 * ((i + 1) % k) + 1), (2 * i, 2 * ((i + 1) % k) + 1, 2 * i + 1))]; n.dazu(R.reshape(-1, 3), A(T)[:, [0, 2, 1]], 'led_grund', winkel=30)
    f = Polygon(P[:, [0, 2]]).buffer(0); tf = sbox(-LED['x'], LED['z0'], LED['x'], LED['z1']); q, t = dreiecke(f.difference(tf)); n.dazu(np.c_[q[:, 0], np.full(len(q), LED['y'] - .004), q[:, 1]], t[:, [0, 2, 1]], 'led_grund', np.tile([0, 1., 0], (len(q), 1))); return n


def nebelloch(v=1, r=0.): x, z, a, b = NEBEL; w = np.linspace(0, 2 * np.pi, 41)[:-1]; return Polygon(vorn([(v * (x + (a + r) * math.cos(t)), z + (b + r) * math.sin(t)) for t in np.r_[w, 0]], .05)).buffer(0)


# ---------------------------------------------------------------- Heck
HF = [(-.280, 2.300), (-.280, 2.570), (.546, 2.570), (.937, 2.397), (1.000, 2.304), (.934, 1.899), (-.255, 1.900)]
def heck(HS, fu):
    n = Netz(); klar = wickel(form_h(HF, [0, .045, .06, .10, .09, .05, .05])); pf = wickel(unary_union([strich(heck_([(-.360, 2.728), (-.360, 1.70)], .1), .0018), strich(heck_([(-1.10, 2.729), (0, 2.733), (.86, 2.736), (1.10, 2.690)], .05), .0022)])).intersection(HS); n += stueck('heckscheibe', HS.difference(unary_union([klar, pf]))); n += stueck('glas_heck', klar, -.0005); n += stueck('bandfuge', pf, -.003)
    # obere Kante der Motorklappe: lackierte Fase, die hinter die schwarze Scheibe läuft
    return n


# ---------------------------------------------------------------- Leuchten
def leuchten():
    """LED-Scheinwerfer, Nebelleuchten und Rückleuchten mit Innenleben."""
    n = Netz()
    for v, s in ((1, 'R'), (-1, 'L')):
        sp = (lambda f: f) if v > 0 else spiegeln; L = form_v(LAMPE); q = sp(L); inn = q.buffer(-.0085, join_style=1)
        n += rand('gummi', q, [(0, -.012), (0, -.001), (.0015, .0008), (.0075, .0008), (.0085, -.001), (.0085, -.03)], .02); n += stueck('glas_lampe', inn, .0015, ru=RUF, rz=RZF)
        n += lampe_innen(inn, v, s); x, z, a, b = NEBEL; lo = nebelloch(v); n += rand('gummi', lo, [(0, -.030), (0, -.002), (.002, .0015), (.0055, .0015), (.0075, -.004), (.0075, -.045)], .012); gl = lo.buffer(-.0075); n += stueck('glas_lampe', gl, -.006)
        u = float(u_front(v * x, z)); P0 = ort(u, z); N = einheit(normale(u, z) * [.45, 1, 0]); m = np.eye(4); m[:3, 0] = einheit(np.cross([0, 0, 1], N)); m[:3, 1] = [0, 0, 1]; m[:3, 2] = N; m[:3, 3] = P0 - N * .050
        n.dreh('reflektor', [(.010, 0), (.026, .008), (.040, .022), (.062, .044)], n=36, mx=m @ streck(1, .56, 1), wende=True); n.dreh('Licht_Nebel', [(.024, .012), (.020, .020), (.010, .025), (0, .026)], n=24, mx=m @ streck(1, .8, 1))
        for i in (-1, 1): n.quader('reflektor', (.004, .050, .016), (i * .022, 0, .026), .001, m)
        n += rueck(v, s)
    return n


def _ebene(x, z, tief, dreh=.55):
    """Rahmen hinter der Front am Punkt (x, z): Achse zeigt fast geradeaus nach vorn."""
    u = float(u_front(x, z)); P0 = ort(u, z); N = einheit(normale(u, z) * [dreh, 1, 0]); m = np.eye(4); m[:3, 0] = einheit(np.cross([0, 0, 1], N)); m[:3, 1] = [0, 0, 1]; m[:3, 2] = N; m[:3, 3] = P0 - N * tief; return m


def lampe_innen(inn, v, s):
    """Innenleben: silberne Schale, LED-Linse mit großem Ring außen, Fernlichtreflektor innen, Lichtleiste unten."""
    n = Netz(); X = lambda x, z: float(u_front(v * x, z)); n += rand('reflektor', inn, [(0, -.004), (.004, -.022), (.010, -.040), (.020, -.060)], .02); n += stueck('reflektor_grau', inn.buffer(-.019), -.060, ru=RUF, rz=RZF)
    # --- LED-Abblendlicht: Chromring Ø 20 cm, dunkler Trichter, fast quadratische Linse
    m = _ebene(v * 1.066, .628, .052, .40); n.dreh('reflektor', [(.062, .004), (.078, .010), (.092, .026), (.0985, .046), (.1005, .050), (.1015, .047), (.1015, .0)], n=56, mx=m, winkel=50, wende=False); n.dreh('lampe_dunkel', [(.040, .018), (.0455, .024), (.055, .026), (.062, .020), (.064, .002)], n=48, mx=m); n.dreh('reflektor', [(.0625, .019), (.067, .024), (.071, .0235), (.0735, .010)], n=48, mx=m)
    lin = lambda r, k=.86: [(r * math.copysign(abs(math.cos(w)) ** k, math.cos(w)), r * math.copysign(abs(math.sin(w)) ** k, math.sin(w))) for w in np.linspace(0, 2 * np.pi, 41)[:-1]]
    ring = lambda r, h: np.c_[A(lin(r)), np.full(40, h)]; n.flaeche('Licht_Abblend_' + s, np.array([ring(r, h) for r, h in ((.0400, .020), (.0375, .0275), (.0310, .0335), (.0200, .0375), (.0090, .0393), (.0005, .0397))]), ring_v=True, nach=(0, 0, 1), winkel=70, N=None) if False else n.anhang(Netz().flaeche('Licht_Abblend_' + s, np.array([ring(r, h) for r, h in ((.0400, .020), (.0375, .0275), (.0310, .0335), (.0200, .0375), (.0090, .0393), (.0005, .0397))]), ring_v=True, nach=(0, 0, 1), winkel=70), m)
    for z0, z1 in ((.052, .064), (-.064, -.052)): n.anhang(Netz().quader_mm('reflektor', (-.055, z0, .020), (.055, z1, .030), .002), m)
    # --- Fernlicht: Freiflächenreflektor mit Facetten
    m = _ebene(v * .915, .640, .058, .35); K = 9; rr = np.linspace(.012, .060, 5)
    for i in range(K):
        w0, w1 = 2 * np.pi * i / K, 2 * np.pi * (i + 1) / K
        for a, b in zip(rr[:-1], rr[1:]): h = lambda r: 9.5 * r * r - .002 * ((i + int(round(a * 1000)) // 12) % 2); P = A([(a * math.cos(w0), a * math.sin(w0), h(a)), (b * math.cos(w0), b * math.sin(w0), h(b) + .002), (b * math.cos(w1), b * math.sin(w1), h(b)), (a * math.cos(w1), a * math.sin(w1), h(a) + .002)]); n.anhang(Netz().dazu(P, [(0, 1, 2), (0, 2, 3)], 'reflektor', winkel=5), m)
    n.anhang(Netz().dreh('Licht_Fern_' + s, [(.0125, .002), (.0120, .012), (.008, .017), (0, .018)], n=24), m)
    # --- Tagfahrlicht und Blinker als Leiste unten: Chromrahmen, dunkle Kammer mit sechs LED-Feldern
    le = [(.800, .517), (.978, .5235), (.972, .566), (.832, .561)]; f = form_v([(v * x, z) for x, z in le], .008); n += platte('reflektor', f.buffer(.006), -.014, .002, -.05); n += stueck('lampe_dunkel', f, -.0136)
    for i in range(6): x = .828 + .0235 * i; n += stueck('Licht_Tag_' + s, form_v([(v * (x + .003 * 0), .5295), (v * (x + .0185), .5300), (v * (x + .0185), .5405), (v * x, .5400)], .002), -.0125); n += stueck('Licht_Blinker_' + s, form_v([(v * x, .5440), (v * (x + .0185), .5445), (v * (x + .0185), .5550), (v * x, .5545)], .002), -.0125)
    # --- klares Außenfeld mit feinen Linien
    for i in range(5): n += stueck('reflektor', form_v([(v * (1.178 + .011 * i), .600 + .012 * i), (v * (1.181 + .011 * i), .603 + .012 * i), (v * (1.181 + .011 * i), .742 - .008 * i), (v * (1.178 + .011 * i), .744 - .008 * i)]).intersection(inn.buffer(-.01)), -.022)
    return n


def rueck(v, s):
    """Rückleuchte: rote Haube mit drei Feldern (Blinker, Rückfahrlicht, Bremse/Schluss), läuft um die Ecke."""
    n = Netz(); q = wickel_r(rueckleuchte(v)); n += rand('gummi', q, [(0, -.010), (0, 0), (.0025, .0008), (.0040, -.001)], .03); i = q.buffer(-.004); f = lambda x0, x1, z0, z1, r=.006: form_h([(v * x0, z0), (v * x1, z0), (v * x1, z1), (v * x0, z1)], r)
    teile = [('Licht_Blinker_hinten_' + s, wickel_r(f(1.118, 1.206, 1.352, 1.404))), ('Licht_Blinker_hinten_' + s, wickel_r(f(1.118, 1.206, 1.272, 1.322))), ('Licht_Rueckfahr' if v > 0 else 'Licht_Nebelschluss', wickel_r(f(1.108, 1.196, 1.058, 1.130, .012))), ('Licht_Bremse', wickel_r(f(1.120, 1.200, 1.425, 1.462))), ('Licht_Bremse', wickel_r(f(1.120, 1.205, 1.165, 1.245)))]; w = unary_union([g for _, g in teile]); n += stueck('Licht_Schluss', i.difference(w.buffer(.0025)), .0032); n += rand('ruecklicht', i, [(0, -.004), (0, .001), (.002, .0032)], .03)
    for m, g in teile: g = g.intersection(i); n += stueck(m, g, .0012); n += rand('lampe_dunkel', g.buffer(.0025), [(0, .0032), (.0015, .0012), (.0025, .0012)], .03)
    for z in (1.338, 1.155, .975): g = wickel_r(form_h([(v * 1.095, z), (v * 1.262, z), (v * 1.262, z + .004), (v * 1.095, z + .004)])).intersection(i.buffer(-.006)); n += stueck('lampe_dunkel', g, .0040)
    return n
def wickel_r(f): return affinity.translate(f, -H.UM) if f.bounds[0] > U8 - .02 else f


# ---------------------------------------------------------------- Kleinteile an den Seiten
def _rahmen(y, z, s, ab=0.): u = u_(y, s); p, N = ort(u, z, ab), normale(u, z); m = np.eye(4); ex = einheit(np.cross([0, 0, 1.], N)); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, p; return m
def klappen():
    """Seitliche Markierungsleuchten, Blinker, Rückstrahler, Klappengriffe, Türknöpfe außen."""
    n = Netz()
    for s in 'rl':
        for y in MARKER[s]: m = _rahmen(y, .452, s); n.prisma('gummi', rrecht(-.064, -.022, .064, .022, .004), -.002, .0035, .001, m); n.prisma('Licht_Seite', rrecht(-.058, -.0175, .058, .0175, .004), .003, .0135, .004, m); n.quader('chrom', (.010, .006, .002), (0, .0, .0135), 0, m)
        m = _rahmen(4.018, .657, s); n.prisma('gummi', rrecht(-.056, -.033, .056, .033, .012), -.002, .008, .002, m); n.prisma('Licht_Blinker_' + s.upper(), rrecht(-.050, -.027, .050, .027, .011), .006, .031, .009, m); n.prisma('ruecklicht', rrecht(-.036, -.0125, .030, .0125, .005), .030, .0325, .001, m) if False else None
        for z, h, mat in ((.469, .055, 'Licht_Seite'),): q = form_s([(-5.712, z - h), (-5.668, z - h), (-5.668, z + h), (-5.712, z + h)], s, .004); q = wickel_r(q); n += platte('gummi', q, .003, .001, -.001); n += platte(mat, q.buffer(-.005), .012, .004, .001)
        q = wickel_r(form_s([(-5.697 + .022 * math.cos(w), .635 + .057 * math.sin(w)) for w in np.linspace(0, 2 * np.pi, 33)[:-1]], s)); n += platte('gummi', q, .003, .001, -.001); n += platte('rueckstrahler', q.buffer(-.0025), .006, .002, .001)
        for y, z in ((-5.45, 1.175), (-5.17, 1.145)) + (((.9, .30), (1.9, .30)) if s == 'l' else ((.3, .30), (1.9, .30))): m = _rahmen(y, z, s); n.dreh('dunkel', [(.0075, 0), (.0075, .0012), (.006, .002), (0, .002)], n=14, mx=m)
    # Türknöpfe hinter den Türen: schwarze Dose mit rotem Hahn, grün-weißer Taster
    for y, yk in ((3.980, 3.770), (-1.940, -2.100)):
        m = _rahmen(y, 1.378, 'r'); f = rrecht(-.061, -.066, .061, .066, .022); n.prisma('plaste', f, -.001, .010, .004, m); n.prisma('dunkel', f.buffer(-.016), .0098, .0102, 0, m); n.prisma('tasterrot', rundeck([(-.034, -.016), (.034, -.016), (.040, 0), (.030, .020), (-.030, .020), (-.040, 0)], .006), .010, .024, .005, m); n.prisma('schriftweiss', rrecht(-.030, -.040, .030, -.028, .002), .0102, .0108, 0, m)
        m = _rahmen(yk, 1.328, 'r'); n.dreh('grauchrom', [(.045, 0), (.045, .004), (.040, .0075), (.034, .0075), (.032, .005)], n=36, mx=m); n.dreh('Licht_Tuertaster', [(.032, .005), (.028, .0085), (.014, .0105), (0, .011)], n=32, mx=m); n.prisma('schriftweiss', rundeck([(-.013, -.004), (.002, -.004), (.002, -.012), (.014, 0), (.002, .012), (.002, .004), (-.013, .004)], .001), .0106, .0112, 0, m)
    # Griff der Klappe links hinten, Schloss der Motorklappe
    m = _rahmen(-4.10, .775, 'l'); n.prisma('dunkel', rrecht(-.055, -.012, .055, .012, .010), 0, .0006, 0, m); u = float(u_heck(.865, .940)); P, N = ort(u, .940), normale(u, .940); m = np.eye(4); ex = einheit(np.cross([0, 0, 1.], N)); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, P; n.prisma('lack', rrecht(-.075, -.011, .075, .011, .010), 0, .010, .004, m); return n


# ---------------------------------------------------------------- Dach
DK = .045                                                           # Wölbung des Dachs in der Mitte
def _dachhoehe(x, y):
    """Dachfläche: gewölbt, vorn steigt sie als weiße Haube zur Anzeige an."""
    x, y = np.broadcast_arrays(A(x, float), A(y, float)); a = np.abs(x); k = ZD + DK * np.clip(1 - (a / 1.19) ** 2, 0, 1); bv = H._haube(u_front(np.clip(x, -1.192, 1.192), np.full(x.shape, ZD), False)); w = stufe(.90, 1.19, a); s = np.where(y >= SV, 1., stufe(5.13, 5.56, y)); seite_ = np.where(y >= SV, 1., H._haube(np.minimum(y, SV)) / H._haube(A(SV))); return k * 1. + np.where(y > 5.0, bv * ((1 - w) * s + w * seite_), 0) - DK * np.clip(1 - (a / 1.19) ** 2, 0, 1) * stufe(5.13, 5.62, y)


def dach():
    """Dachhaut, Haube der Klimaanlage, Haube über dem Motorraum, Lüfter."""
    n = Netz(); u = np.unique(np.r_[np.linspace(U0, U1, 50), np.linspace(U1, U4, 160), np.linspace(U4, U5, 50), np.linspace(U5, U8, 60)]); P = ort(u[:-1], np.full(len(u) - 1, ZD), 0., False); form = Polygon(P[:, :2]).buffer(0); FS = front_schwarz()
    # schwarzer Streifen hinter der Oberkante der Anzeigenhaube, dahinter weiß
    e = [p for p in FS.exterior.coords if abs(p[1] - ZD) < 1e-6]; a = max(abs(p[0] - UF) for p in e); uu = np.linspace(UF - a, UF + a, 60); R = ort(uu, np.full(60, ZD), 0., False)[:, :2]; schw = Polygon(np.r_[R + [0, .05], (R - [0, .075])[::-1]]).buffer(0)
    rx = np.unique(np.r_[np.linspace(-1.2, 1.2, 25), -1.16, 1.16]); ry = np.unique(np.r_[np.arange(-6, 5.1, .5), np.linspace(5.10, 6.0, 31)])
    for mat, f in (('dach', form.difference(schw)), ('frontkappe', form.intersection(schw))):
        p, t = H.zerlege(f, rx, ry); z = _dachhoehe(p[:, 0], p[:, 1]); h = 2e-3; gx = (_dachhoehe(p[:, 0] + h, p[:, 1]) - _dachhoehe(p[:, 0] - h, p[:, 1])) / (2 * h); gy = (_dachhoehe(p[:, 0], p[:, 1] + h) - _dachhoehe(p[:, 0], p[:, 1] - h)) / (2 * h); n.dazu(np.c_[p, z], t, mat, einheit(np.c_[-gx, -gy, np.ones(len(p))]))
    n += heckhaube(); n += klimahaube(); n += luken(); return n


HZ = 3.095
def heckhaube():
    """Weiße Haube am Heck: setzt Heck und Ecken über die Dachkante fort, rundet rundum zur Oberseite und läuft vorn aus."""
    n = Netz(); ya = -4.42; r = np.r_[np.linspace(ya, -5.50, 14), np.linspace(-5.50, -5.76, 9)[1:]]; ur = r; xk = float(u_heck(1.0885, ZD) - UHK); uh = np.unique(np.r_[np.linspace(U5, U8, 90)[1:-1], UHK - xk, UHK + xk])[::-1]; ul = links(r[::-1]); U = np.r_[ur, uh, ul]; C = ort(U, np.full(len(U), ZD))[:, :2]
    hoch = lambda y: np.interp(y, [-6.07, -5.60, -5.20, -4.90, -4.70, -4.52, ya], [3.086, 3.095, 3.095, 3.082, 3.062, 3.030, 3.000]); Ho = hoch(C[:, 1]); f = np.r_[0., .35, .7, 1.0]; hi = stufe(0, .20, -5.76 - C[:, 1]) * (1 - stufe(.98, 1.20, np.abs(C[:, 0]))); rz = np.minimum(Ho - ZD, .135 - .080 * hi); E = np.c_[-.165 * C[:, 0] / 1.245 * (1 - .6 * hi), (.105 - .055 * hi) * stufe(0, .27, -5.76 - C[:, 1])]; S = []
    for w in np.linspace(0, np.pi / 2, 10): S.append(np.c_[C + E * (1 - math.cos(w)), Ho - rz + rz * math.sin(w)])
    R = np.array([np.c_[C, np.full(len(C), ZD - .004)]] + S); g = np.nonzero((C[:, 1] < -5.9) & (np.abs(C[:, 0]) < 1.0885 + 1e-4))[0]; i0, i1 = g[0], g[-1] + 1; n.flaeche('lack', R[:, :i0 + 1], nach='aus', winkel=60); n.flaeche('lack', R[:, i1 - 1:], nach='aus', winkel=60); k = len(R) - 3; n.flaeche('heckscheibe', R[:k + 1, i0:i1], nach=(0, -1, 0), winkel=60); n.flaeche('lack', R[k:, i0:i1], nach=(0, -1, .5), winkel=60)
    # schwarzer Streifen der Heckscheibe samt Linienanzeige läuft auf der Haube weiter
    o = S[-1]; f = Polygon(o[:, :2]).buffer(0); p, q = H.zerlege(f, np.linspace(-1.2, 1.2, 13), np.linspace(-6.1, -4.4, 12)); kr = lambda x: .022 * np.clip(1 - (x / 1.05) ** 2, 0, 1); z = hoch(p[:, 1]) + kr(p[:, 0]) * np.clip(shapely.distance(f.exterior, shapely.points(p)) / .25, 0, 1); n.dazu(np.c_[p, z], q, 'lack', winkel=60)
    # dunkles Vorderteil mit Lufteinlass
    yv_ = -3.960; xs = np.linspace(-1.0, 1.0, 21); prof = [(ya + .002, 3.000), (ya + .10, 2.985), (ya + .20, 2.968), (ya + .30, 2.935), (ya + .38, 2.890), (yv_, 2.835)]; X = np.array([[(x * (1.14 - .09 * i / 5), y, z + .015 * (1 - (x) ** 2)) for x in xs] for i, (y, z) in enumerate(prof)]); n.flaeche('haube_dunkel', X, nach=(0, 0, 1), winkel=40)
    for v in (1, -1): k = X[:, -1 if v > 0 else 0]; n.flaeche('haube_dunkel', np.stack([k, k * [1, 1, 0] + [v * .015, 0, 2.79]], 1), nach=(v, 0, 0), winkel=40)
    return n


def _haubenform(y0, y1, x0, x1, ecken, n_y=34, n_x=30, k=3.0):
    """Weiche Haube über einem Rechteck (Höhe 0…1), Ränder verschieden steil: ecken = (vorn, hinten, seitlich)."""
    lv, lh, ls = ecken; c = lambda m: 1 - np.cos(np.linspace(0, np.pi / 2, m)); yy = np.unique(np.r_[y0 + lh * c(9), np.linspace(y0 + lh, y1 - lv, n_y), y1 - lv * c(12)]); xx = np.unique(np.r_[x0 + ls * c(9), np.linspace(x0 + ls, x1 - ls, n_x // 3), x1 - ls * c(9)]); Y, X = np.meshgrid(yy, xx, indexing='ij'); f = lambda t: (1 - (1 - np.clip(t, 0, 1)) ** k) ** (1 / k); return X, Y, f((y1 - Y) / lv) * f((Y - y0) / lh) * f((X - x0) / ls) * f((x1 - X) / ls)


def klimahaube():
    """Klimaanlage: lange weiße Haube über der Vorderachse, Oberseite mit Lüftergittern."""
    n = Netz(); X, Y, g = _haubenform(1.240, 4.060, -1.08, 1.08, (.34, .30, .17)); z0 = 2.79; n.flaeche('dach', np.stack([X, Y, z0 + g * (3.118 - z0 - .020 * X ** 2)], -1), nach=(0, 0, 1), winkel=60)
    for y in (1.95, 2.65, 3.35):
        for x in (-.42, .42): n.dreh('plaste', [(.205, 3.100), (.205, 3.1215), (.195, 3.1235), (.188, 3.1185)], (x, y, 0), n=40); n.dreh('dunkel', [(.188, 3.1185), (.06, 3.1165), (0, 3.1165)], (x, y, 0), n=32); [n.dreh('plaste', [(r + .005, 3.117), (r + .005, 3.1215), (r, 3.1215), (r, 3.117)], (x, y, 0), n=32) for r in (.155, .122, .089, .056)]; n.dreh('plaste', [(.040, 3.117), (.040, 3.1225), (0, 3.1235)], (x, y, 0), n=20); [n.quader('plaste', (.376, .008, .004), (0, 0, 3.1195), 0, verschiebe(x, y, 0) @ drehe('z', w)) for w in (0, 60, 120)]
    return n


def luken():
    """Zwei Dachluken und die Antenne."""
    n = Netz()
    for y0, y1 in ((-.55, .30), (-3.45, -2.60)):
        f = rrecht(-.38, y0, .38, y1, .07); n.prisma('dach', f, 2.80, 2.862, .010); n.prisma('dach', f.buffer(-.022, join_style=1), 2.85, 2.892, .016); n.prisma('dach', f.buffer(-.085, join_style=1), 2.885, 2.899, .006)
        for v in (-1, 1): n.quader('gummi', (.05, .03, .012), (v * .39, (y0 + y1) / 2, 2.852), .004)
    n.dreh('plaste', [(.035, 2.84), (.033, 2.858), (.012, 2.872), (.004, 2.876), (.0025, 3.06), (0, 3.062)], (-.55, 4.62, 0), n=16); return n


# ---------------------------------------------------------------- Unterseite, Radkästen
def unten():
    """Radkästen, Bodenblech, Achsen und grobe Unterbauteile."""
    n = Netz()
    for B, yv in ((H.BOGEN_V, YV), (H.BOGEN_H, YH)):
        xi = .62 if yv > 0 else .50; B = A(B)
        for v in (1, -1):
            c = B.copy(); c[:, 0] = yv + (c[:, 0] - yv) * 1.02; c[:, 1] = np.where(c[:, 1] > .5, .5 + (c[:, 1] - .5) * 1.03, c[:, 1]); n.flaeche('radkasten', np.stack([np.c_[np.full(len(c), v * x), c] for x in (1.262, xi)], 1), nach=(0, 0, -1), winkel=60); f = Polygon(np.r_[c, [(c[-1, 0], .20)]]).buffer(0); n.platte('radkasten', affinity.scale(f, v, 1, origin=(0, 0)), 0, rahmen((v * xi, 0, 0), (0, v, 0), (0, 0, 1)))
            n.quader('unterbau', (.16, .22, .36), (v * (xi + .10), yv, .345), .04); n.zylinder('unterbau', (v * (xi + .05), yv, RAD), (v * .98, yv, RAD), .10, n=18, fase=.02)
        n.quader('unterbau', (2 * xi + .06, .18, .13), (0, yv, .245), .03)
    u = np.unique(np.r_[np.linspace(U0, U8, 360)]); u = u[:-1]; z = zunten(u); P = ort(u, z); K = P * [.975, .996, 1]; k = len(P); i = np.arange(k); frei = np.ones(k, bool)
    for a, b in ((2.70, 3.83), (-3.21, -2.10)): frei &= ~((P[:, 1] > a) & (P[:, 1] < b)) | (np.abs(P[:, 0]) < 1.1)
    for a, b in TUER.values(): frei &= ~((P[:, 1] > a) & (P[:, 1] < b) & (P[:, 0] > 1.1))
    i = i[frei & np.roll(frei, -1)]; j = (i + 1) % k; n.dazu(np.r_[P, K + [0, 0, .004]], np.r_[np.c_[i, k + j, j], np.c_[i, k + i, k + j]], 'unterbau', winkel=30)
    # schwarze Schürze unter dem Blech (4 cm)
    Q = K - [0, 0, .040]; n.dazu(np.r_[K, Q], np.r_[np.c_[i, k + j, j], np.c_[i, k + i, k + j]][:, [0, 1, 2]], 'unterbau', winkel=30)
    inn = Polygon(K[:, :2]).buffer(0); rad = [sbox(v * .56 if v > 0 else -1.4, y - .575, 1.4 if v > 0 else -.56, y + .575) for v in (1, -1) for y in (YV, YH)]; inn = inn.difference(unary_union(rad)); q, t = H.zerlege(inn, np.linspace(-1.2, 1.2, 5), np.r_[np.arange(-6, 6.1, .5)]); zz = np.interp(q[:, 1], H._zu[0], H._zu[1]) - .036; n.dazu(np.c_[q, zz], t[:, [0, 2, 1]], 'unterbau', winkel=20)
    n.zylinder('stahl', (.45, -5.62, .335), (.45, -5.98, .320), .055, n=20); return n


def baue():
    """Alle festen Außenteile in Fahrzeugkoordinaten."""
    n = blech(); n += dach(); n += unten(); return n
