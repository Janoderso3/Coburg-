"""Außenhaut des Mercedes-Benz Citaro (C2, Solo, 12,135 m) als glatte Fläche P(u, z).

Maße: Herstellerdatenblatt (Länge, Breite, Radstand, Überhänge, Höhen) und Seitenansicht daraus; die Front ist aus zwei Pressefotos
gemeinsam zurückgerechnet (rund 50 Punkte, Restfehler etwa 2 mm), das Heck aus einem Foto mit denselben festen Maßen.
Achsen wie beim Vito: x nach rechts (Türseite), y nach vorn, z nach oben, Meter; Nullpunkt auf der Fahrbahn in der Fahrzeugmitte.

u läuft von oben gesehen gegen den Uhrzeigersinn um den Bus und ist fast überall in Metern abgewickelt:
rechte Seite (u = y) → Ecke vorn rechts → Front → Ecke vorn links → linke Seite → Ecke hinten links → Heck → Ecke hinten rechts.
Von außen gesehen wächst u immer nach rechts. z ist die Nennhöhe; vorn hebt die Fronthaube die oberen Zentimeter um bis zu 10 cm."""
import os, sys
import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Vito'))
from netz import Netz, spline1, einheit, polys, dreiecke, rund, rrecht

A = np.asarray
LANG, BREIT = 12.135, 2.55
YV, YH = 3.2625, -2.6375                    # Achsen: Überhang vorn 2,805, Radstand 5,900, hinten 3,430
RAD = .466                                  # 275/70 R 22,5 unter Last
SV, SH = 5.62, -5.76                       # hier beginnen die runden Ecken
ZG, ZS, ZD = 1.122, 2.712, 2.800            # Gürtellinie, Oberkante des schwarzen Bandes, Dachkante
RD = .050                                   # Dachrundung an der Seite
EV, EH = .200, .125                         # Eckrundung quer vorn und hinten
NV, NH = 3.2, 2.5                           # Exponenten der Ecken
ZF = 2.405                                  # Fuge zwischen Windschutzscheibe und Anzeigenhaube

def stufe(a, b, x): t = np.clip((A(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- Profile in der Fahrzeugmitte
_v = [(6.030, .300), (6.042, .325), (6.054, .360), (6.062, .42), (6.065, .52), (6.066, .64), (6.064, .76), (6.059, .88), (6.050, .98), (6.036, 1.10), (6.024, 1.28), (5.998, 1.58), (5.977, 1.79), (5.949, 1.99), (5.925, 2.16), (5.904, 2.31), (5.896, 2.405), (5.896, 2.52), (5.901, 2.64), (5.905, 2.73), (5.902, 2.755), (5.886, 2.780), (5.855, 2.793), (5.800, 2.800)]
_h = [(-6.030, .300), (-6.045, .36), (-6.056, .44), (-6.062, .55), (-6.066, .70), (-6.067, .90), (-6.0675, 1.3), (-6.0675, 2.3), (-6.066, 2.60), (-6.062, 2.800)]
yv = spline1([z for y, z in _v], [y for y, z in _v]); yh = spline1([z for y, z in _h], [y for y, z in _h])


def halb(z):
    """Halbe Breite: bis zur Gürtellinie 1,275 m, das Fensterband neigt sich bis zum Dach um 3 cm nach innen."""
    t = (A(z, float) - ZG) / (ZS - ZG); k = .03; return 1.275 - .030 * np.minimum(.5 * (t + np.sqrt(t * t + k * k)), 1.06)


def woelb_v(z): return .073 + .017 * stufe(1.0, 2.3, z)           # Wölbung der Front im Grundriss: y = Mitte - k x²
WOELB_H = .010
def _rund(z, z0, r): t = np.clip(A(z, float) - z0, 0, r); return r - np.sqrt(np.maximum(r * r - t * t, 0))


# ---------------------------------------------------------------- Ecken: Bogenlänge einer Superellipse
def _se(w, n): c, s = np.cos(w), np.sin(w); return np.abs(c) ** (2 / n), np.abs(s) ** (2 / n)
def _bogen(a, b, n):
    w = np.linspace(0, np.pi / 2, 4001); c, s = _se(w, n); L = np.r_[0, np.cumsum(np.hypot(np.diff(a * c), np.diff(b * s)))]; return L[-1], (L / L[-1], w)
LV, _wv = _bogen(.28, EV, NV); LH, _wh = _bogen(.29, EH, NH)     # von der Front-/Heckmitte zur Seite gezählt
QV, QH = 1.275 - EV, 1.275 - EH                                 # halbe gerade Breite von Front und Heck
U0 = SH; U1 = SV; U2 = U1 + LV; U3 = U2 + 2 * QV; U4 = U3 + LV; U5 = U4 + (SV - SH); U6 = U5 + LH; U7 = U6 + 2 * QH; U8 = U7 + LH; UM = U8 - U0
UF, UHK = (U2 + U3) / 2, (U6 + U7) / 2                          # Front- und Heckmitte
def rechts(y): return A(y, float)
def links(y): return U4 + SV - A(y, float)
def vorn(x): return UF - A(x, float)
def hinten(x): return UHK + A(x, float)


# ---------------------------------------------------------------- Haube über der Anzeige, Maske unter der Scheibe
def _haube(u):
    """So weit hebt die Fronthaube die Dachkante: in der Mitte 11,5 cm, über den weißen Ecken 7 cm, an der Seitenwand 0."""
    d = np.abs(u - UF); return .115 - .045 * stufe(.55, QV + .03, d) - .070 * stufe(QV + .04, QV + LV + .30, d)
def _tafel(f, a, z, h):
    """Funktion f(a, z) auf einem Gitter tabellieren und linear dazwischen rechnen; außerhalb null."""
    ga, gz = np.arange(a[0], a[1] + h, h), np.arange(z[0], z[1] + h, h); G = f(*np.meshgrid(ga, gz, indexing='ij'))
    def g(x, y):
        x, y = np.broadcast_arrays(A(x, float), A(y, float)); i = (x - a[0]) / h; j = (y - z[0]) / h; gut = (i >= 0) & (j >= 0) & (i < len(ga) - 1) & (j < len(gz) - 1); i, j = np.where(gut, i, 0), np.where(gut, j, 0)
        k, l = i.astype(int), j.astype(int); p, q = i - k, j - l; return np.where(gut, (G[k, l] * (1 - p) + G[k + 1, l] * p) * (1 - q) + (G[k, l + 1] * (1 - p) + G[k + 1, l + 1] * p) * q, 0.)
    return g
def abstand(form, x, y): return shapely.distance(form, shapely.points(x, y))


# ---------------------------------------------------------------- Radläufe: Öffnung, Gürtelschwung darüber, ausgestellter Rand
BOGEN_V = [(2.721, .20), (2.721, .298), (2.748, .625), (2.795, .775), (2.871, .898), (2.935, .958), (3.008, 1.002), (3.085, 1.026), (3.172, 1.034), (3.270, 1.031), (3.363, 1.018), (3.463, .985), (3.554, .939), (3.630, .878), (3.691, .802), (3.740, .705), (3.773, .597), (3.800, .450), (3.814, .310), (3.818, .20)]
BOGEN_H = [(-3.200, .20), (-3.200, .297), (-3.181, .625), (-3.145, .735), (-3.099, .816), (-3.045, .885), (-2.976, .939), (-2.885, .975), (-2.785, .985), (-2.660, .983), (-2.539, .974), (-2.440, .944), (-2.348, .898), (-2.270, .837), (-2.211, .761), (-2.170, .668), (-2.143, .570), (-2.120, .430), (-2.110, .310), (-2.108, .20)]
def _rundlauf(L, d=.03):
    """Gemessene Punkte eines Radlaufs mit einer glatten Kurve verbinden."""
    L = A(L, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; q = np.linspace(0, t[-1], int(t[-1] / d) + 1); return [tuple(p) for p in np.c_[spline1(t, L[:, 0])(q), spline1(t, L[:, 1])(q)]]
BOGEN_V, BOGEN_H = _rundlauf(BOGEN_V), _rundlauf(BOGEN_H)
GURT_R = [(-5.723, 1.329), (-5.381, 1.288), (-5.004, 1.242), (-4.698, 1.204), (-4.288, 1.163), (-3.878, 1.130), (-3.495, 1.116), (-3.420, 1.116), (-3.358, 1.122), (-3.276, 1.149), (-3.195, 1.193), (-3.126, 1.220), (-3.031, 1.234), (-2.900, 1.232), (-2.785, 1.226), (-2.511, 1.204), (-2.293, 1.190), (-2.184, 1.176), (-2.102, 1.149), (-2.020, 1.126), (-1.950, 1.122),
          (2.480, 1.122), (2.540, 1.128), (2.598, 1.147), (2.680, 1.187), (2.748, 1.216), (2.844, 1.231), (2.953, 1.235), (3.172, 1.226), (3.445, 1.198), (3.664, 1.163), (3.814, 1.116), (3.910, 1.054), (3.992, 1.008), (4.080, .990), (4.200, .985), (5.300, .985)]
GURT_L = GURT_R[:23] + [(2.598, 1.147), (2.680, 1.190), (2.748, 1.222), (2.844, 1.238), (2.953, 1.243), (3.319, 1.238), (3.745, 1.216), (4.131, 1.176), (4.281, 1.157), (4.420, 1.130), (4.522, 1.104), (4.600, 1.082), (4.680, 1.058), (4.753, 1.026), (4.823, .992), (4.880, .973), (4.940, .965), (5.085, .965), (5.368, .981), (5.562, .998)]
_gr, _gl = spline1(*zip(*GURT_R)), spline1(*zip(*GURT_L))
def gurt(y, rechts_=True): return (_gr if rechts_ else _gl)(np.clip(y, -5.723, 5.562))
def _ausstellung(rechts_):
    """Blech über den Radläufen: am Ausschnitt 2,4 cm vor der Wand, läuft nach 30 cm aus; an der Gürtellinie rundet es zum Glas hin ab."""
    B = [Polygon(BOGEN_V), Polygon(BOGEN_H)]; [shapely.prepare(b) for b in B]
    def f(y, z): d = np.minimum(abstand(B[0], y, z), abstand(B[1], y, z)); e = np.clip((gurt(y, rechts_) - z) / .030, 0, 1); return .024 * (1 - stufe(.02, .31, d)) * np.sqrt(np.maximum(1 - (1 - e) ** 2, 0))
    return _tafel(f, (-3.7, 4.3), (.20, 1.28), .008)
_ausr, _ausl = _ausstellung(True), _ausstellung(False)


_lippe = None
_bild = None                                # Blechbild der Front (Fläche um das Trapez, Nebelleuchten, Kennzeichen), gesetzt in aussen.py
def _vor(u, z):
    """Lackierte Frontmaske steht unter der schwarzen Scheibe 2,2 cm vor und läuft oben rund an sie heran."""
    if _lippe is None: return 0.
    a = np.abs(u - UF); d = np.interp(a, *_lippe) - z; s = np.clip(d / .045, 0, 1); k = 1 - stufe(QV - .02, QV + LV * .55, a); return .022 * k * (1 - (1 - s) ** 2) ** .6


def _haubenrand(u, z):
    """Die schwarze Anzeigenhaube fällt an den weißen Säulen gerundet 1,4 cm zurück."""
    a = np.abs(u - UF); k = np.interp(z, [2.40, 2.52, 2.61, 2.71, 2.80], KANTE_A); e = np.clip((k - a) / .060, 0, 1); return -.014 * (1 - np.sqrt(np.maximum(1 - (1 - e) ** 2, 0))) * stufe(ZF - .004, ZF + .004, z)
KANTE_A = [1.150, 1.163, 1.180, 1.196, 1.206]                     # halbe abgewickelte Breite der schwarzen Front oben, wird in aussen.py genau gesetzt


def _grund(u, z, lippe=True):
    """Punkt der Haut in Nennhöhe z. lippe=False: Fläche der schwarzen Scheibe, ohne die vorstehende Maske."""
    u, z = np.broadcast_arrays(A(u, float), A(z, float)); form = u.shape; u = np.mod(u.ravel() - U0, UM) + U0; z = z.ravel().copy()
    r_ = _rund(z, ZD - RD, RD); hint = np.minimum(np.abs(u - U0), np.abs(u - U5)); hint = np.where((u < U1) | ((u > U4) & (u <= U5)), stufe(.10, .34, hint), np.where(u > U5, 0., 1.)); w = halb(z) - r_ * hint; fv = yv(z) - .022 * stufe(1.10, .90, z) * (1. if _lippe is not None else 0.); fh = yh(z)
    if lippe: fv = fv + _vor(u, z)
    else: fv = fv + _haubenrand(u, z)
    if lippe and _bild is not None: fv = fv + _bild(np.abs(u - UF), z)
    x = np.zeros_like(u); y = np.zeros_like(u); k = woelb_v(z); xv, xh = w - EV, w - EH; par = lambda x, m: fv[m] - k[m] * x * x; av = np.maximum(fv - k * w * w - SV, .004); ah = np.maximum(SH - fh - WOELB_H, .004)
    m = u <= U1; x[m] = w[m] + _ausr(u[m], z[m]); y[m] = u[m]
    for m, v, t in (((u > U1) & (u <= U2), 1, lambda m: (U2 - u[m]) / LV), ((u > U3) & (u <= U4), -1, lambda m: (u[m] - U3) / LV)): c, s = _se(np.interp(t(m), *_wv), NV); X = xv[m] + EV * s; x[m] = v * X; y[m] = par(X, m) - av[m] * (1 - c)
    m = (u > U2) & (u <= U3); X = -(u[m] - UF) / QV * xv[m]; x[m] = X; y[m] = par(X, m)
    m = (u > U4) & (u <= U5); y[m] = SV - (u[m] - U4); x[m] = -w[m] - _ausl(y[m], z[m])
    for m, v, t in (((u > U5) & (u <= U6), -1, lambda m: (U6 - u[m]) / LH), (u > U7, 1, lambda m: (u[m] - U7) / LH)): c, s = _se(np.interp(t(m), *_wh), NH); x[m] = v * (xh[m] + EH * s); y[m] = SH - ah[m] * c
    m = (u > U6) & (u <= U7); t = (u[m] - UHK) / QH; x[m] = t * xh[m]; y[m] = fh[m] + WOELB_H * t * t
    return np.stack([x, y, z + _haube(u) * stufe(2.56, ZD, z)], -1).reshape(form + (3,))


def _suche(f, ziel, a, b, n=46):
    """Umkehrung einer monotonen Funktion f(u) = ziel auf [a, b] (vektorisiert)."""
    ziel = A(ziel, float); lo, hi = np.full(ziel.shape, float(a)), np.full(ziel.shape, float(b)); st = np.sign(f(hi) - f(lo))
    for _ in range(n): m = (lo + hi) / 2; k = (f(m) - ziel) * st < 0; lo = np.where(k, m, lo); hi = np.where(k, hi, m)
    return (lo + hi) / 2
def nenn(u, z):
    """Nennhöhe zur wirklichen Höhe z an der Stelle u."""
    u, z = np.broadcast_arrays(A(u, float), A(z, float)); return _suche(lambda q: _grund(u, q)[..., 2], z, .2, ZD)
def u_front(x, z, lippe=True):
    """u eines Punktes der Front (auch in den Ecken) aus der Vorderansicht (x, z)."""
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); return _suche(lambda u: _grund(u, z, lippe)[..., 0], x, U1, U4)
def u_heck(x, z):
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); return _suche(lambda u: _grund(u, z)[..., 0], x, U5, U8)
def u_seite(y, z, rechts_=True, lippe=True):
    """u eines Punktes der rechten (linken) Seite aus der Seitenansicht (y, z), auch in den Ecken."""
    y, z = np.broadcast_arrays(A(y, float), A(z, float))
    v = _suche(lambda u: _grund(u, z, lippe)[..., 1], y, U1 - .5, U2 - 1e-4); h = _suche(lambda u: _grund(u, z)[..., 1], y, U7 + 1e-4 - UM, U0 + .5); r = np.where(y > SV, v, np.where(y < SH, h, y))
    return r if rechts_ else 2 * UF - r


# ---------------------------------------------------------------- Lage und Richtung
def ort(u, z, ab=0.0, lippe=True):
    """Punkt auf der Haut, um ab entlang der Flächennormalen versetzt (ab > 0: nach außen)."""
    P = _grund(u, z, lippe); ab = A(ab, float); return P if not np.any(ab) else P + normale(u, z, lippe=lippe) * (ab[..., None] if ab.ndim else ab)


def normale(u, z, h=4e-4, lippe=True):
    u, z = np.broadcast_arrays(A(u, float), A(z, float)); f = lambda a, b: _grund(a, b, lippe); a = f(u + h, z) - f(u - h, z); zu = np.clip(z - h, .29, ZD - h); zo = np.minimum(np.maximum(z, .29) + h, ZD); b = f(u, zo) - f(u, zu); n = einheit(np.cross(a, b))
    k = stufe(ZD - .004, ZD, z)[..., None]; return einheit(n * (1 - k) + k * A([0, 0, 1.]))


_zu = ([-6.1, -6.03, -5.70, -5.02, -4.90, 5.60, 5.90, 6.1], [.428, .424, .365, .262, .256, .256, .300, .318])
def zunten(u):
    """Unterkante der Karosserie über u: hinten steigt sie ab der letzten Klappe an, vorn am Stoßfänger ein wenig."""
    y = _grund(u, np.full(np.shape(u), .5))[..., 1]; return np.interp(y, *_zu)


# ---------------------------------------------------------------- Formen auf der Haut vernetzen
def raster_u():
    e = lambda a, b, n: np.linspace(a, b, n); return np.unique(np.round(np.r_[np.arange(U0, U1, .30), e(U1, U2, 26), e(U2, U3, 41), e(U3, U4, 26), np.arange(U4, U5, .30), e(U5, U6, 22), e(U6, U7, 29), e(U7, U8, 22)], 6))
def raster_z(): return np.unique(np.round(np.r_[.256, .30, .325, .36, .42, .50, .58, .66, .74, .82, .88, .92, .95, .98, 1.01, 1.04, 1.08, ZG, 1.18, np.arange(1.28, 2.40, .11), ZF, 2.50, 2.56, 2.60, 2.64, 2.68, ZS, ZD - RD + RD * np.sin(np.linspace(0, np.pi / 2, 9))], 5))
RU, RZ = raster_u(), raster_z()


def zerlege(form, ru=None, rz=None):
    """(u, z)-Form entlang des Rasters in Dreiecke zerlegen: Punkte (n, 2), Dreiecke."""
    ru = RU if ru is None else A(ru); rz = RZ if rz is None else A(rz); g = unary_union(polys(form))
    if g.is_empty: return np.zeros((0, 2)), np.zeros((0, 3), int)
    x0, y0, x1, y1 = g.bounds; a = np.r_[x0, ru[(ru > x0 + 1e-6) & (ru < x1 - 1e-6)], x1]; b = np.r_[y0, rz[(rz > y0 + 1e-6) & (rz < y1 - 1e-6)], y1]
    Xa, Ya = np.meshgrid(a[:-1], b[:-1], indexing='ij'); Xb, Yb = np.meshgrid(a[1:], b[1:], indexing='ij'); z = shapely.box(Xa.ravel(), Ya.ravel(), Xb.ravel(), Yb.ravel()); shapely.prepare(g); z = z[shapely.intersects(g, z)]; voll = shapely.contains_properly(g, z)
    ind, P, T = {}, [], []
    def nr(p):
        k = (round(p[0], 7), round(p[1], 7))
        if k not in ind: ind[k] = len(P); P.append(k)
        return ind[k]
    for q, v in zip(z, voll):
        if v: x, y, X, Y = q.bounds; i = [nr(p) for p in ((x, y), (X, y), (X, Y), (x, Y))]; T += [(i[0], i[1], i[2]), (i[0], i[2], i[3])]; continue
        for f in polys(q.intersection(g)):
            if f.area < 1e-10: continue
            p, t = dreiecke(f); i = [nr(k) for k in p]; T += [(i[a], i[b], i[c]) for a, b, c in t]
    T = A(T, int).reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; return A(P, float).reshape(-1, 2), T


GLATT = {'scheibenrand', 'glas_front', 'anzeigeglas', 'led_grund'}      # Stoffe hinter der vorstehenden Frontmaske
def _nach_innen(form, p, d):
    """Stellen, an denen die Richtung der Fläche gelesen wird: am Rand um d nach innen gerückt, damit ein Knick auf dem Rand nicht stört."""
    k = form.buffer(-d, join_style=2)
    if k.is_empty: return p
    shapely.prepare(k); q = p.copy(); pt = shapely.points(p); a = np.nonzero(~shapely.contains(k, pt))[0]; e = shapely.get_coordinates(shapely.shortest_line(pt[a], k))[1::2]; nah = np.hypot(*(e - p[a]).T) < 3 * d; q[a[nah]] = e[nah]; return q


def stueck(mat, form, ab=0.0, uv=None, ru=None, rz=None, lippe=None, innen=0.):
    """Blech: Form auf die Haut legen. innen: Abstand vom Rand, ab dem die Flächenrichtung gelesen wird."""
    p, t = zerlege(form, ru, rz); l = mat not in GLATT if lippe is None else lippe
    if not len(t): return Netz()
    q = _nach_innen(form, p, innen) if innen else p; return Netz().dazu(ort(p[:, 0], p[:, 1], ab, l), t, mat, normale(q[:, 0], q[:, 1], lippe=l), None if uv is None else uv(p))


def ringe(form):
    """Alle Ränder einer Form; das Material liegt links der Laufrichtung."""
    for f in polys(form):
        f = shapely.geometry.polygon.orient(f, 1.0)
        for r in [f.exterior] + list(f.interiors): yield A(r.coords)[:, :2]


def dicht(c, d=.03):
    """Linienzug mit höchstens d langen Stücken."""
    c = A(c, float); P = []
    for a, b in zip(c[:-1], c[1:]): n = max(1, int(np.ceil(np.linalg.norm(b - a) / d))); P += [a + (b - a) * i / n for i in range(n)]
    return A(P + [c[-1]])


def rand(mat, form, profil, d=.03, winkel=40, wo=None, lippe=True):
    """Streifen entlang aller Ränder einer Form: profil = [(Abstand vom Rand nach innen, Höhe über der Haut), …]."""
    n = Netz()
    for c in ringe(form):
        c = dicht(c, d); e1 = einheit(c[1:] - c[:-1]); e0 = np.roll(e1, 1, 0); m = einheit(e0 + e1); q = np.c_[-m[:, 1], m[:, 0]]; k = 1 / np.maximum((m * e1).sum(1), .5); q = q * k[:, None]; p = c[:-1]
        R = [ort(*(p + q * a).T, np.full(len(p), h), lippe) for a, h in profil]; N = len(p); g = np.ones(N, bool) if wo is None else A(wo((p + np.roll(p, -1, 0)) / 2))
        T = [t for r in range(len(R) - 1) for i in np.nonzero(g)[0] for t in ((r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N), (r * N + i, (r + 1) * N + (i + 1) % N, (r + 1) * N + i))]
        n.dazu(np.concatenate(R), T, mat, winkel=winkel)
    return n


def platte(mat, form, h, fase=.004, unten=-.002, uv=None, mat_rand=None, d=.03, ru=None, rz=None):
    """Aufgesetztes Teil: Deckfläche h über der Haut, Kante mit kleiner Fase."""
    innen = form.buffer(-fase, join_style=1, quad_segs=3) if fase else form; n = stueck(mat, innen, h, uv, ru, rz)
    n += rand(mat_rand or mat, form, [(0, unten), (0, h - fase * .7), (fase * .35, h - fase * .2), (fase, h)] if fase else [(0, unten), (0, h)], d); return n


def mulde(mat, form, tiefe, boden=None, fase=.003, d=.03, uv=None):
    """Vertiefung in einem Loch der Haut: Wand nach innen, auf Wunsch mit Boden."""
    n = rand(mat, form, [(0, 0), (fase * .4, -fase * .4), (fase, -fase * 1.4), (fase, -tiefe)], d)
    if boden: n += stueck(boden, form, -tiefe, uv)
    return n


def spiegeln(form):
    """Form an der Längsmitte spiegeln (rechte ↔ linke Seite, Front und Heck in sich)."""
    from shapely.affinity import affine_transform
    return affine_transform(form, [-1, 0, 0, 1, 2 * UF, 0])


def _form(pts, r, d, f): p = A(pts, float) if not np.any(r) else rund(pts, r); p = dicht(np.r_[p, p[:1]], d)[:-1]; return Polygon(np.c_[f(p[:, 0], p[:, 1]), p[:, 1]]).buffer(0)
def aus_front(pts, r=0.0, d=.02, lippe=True): return _form(pts, r, d, lambda x, z: u_front(x, z, lippe))
def aus_heck(pts, r=0.0, d=.02): return _form(pts, r, d, u_heck)
def aus_seite(pts, rechts_=True, r=0.0, d=.02): return _form(pts, r, d, lambda y, z: u_seite(y, z, rechts_))
def feld(y0, y1, z0, z1, rechts_=True, r=0.0, n=5):
    """Rechteck auf der ebenen Seitenwand."""
    a, b = (y0, y1) if rechts_ else (float(links(y0)), float(links(y1))); return rrecht(min(a, b), z0, max(a, b), z1, r, n)
