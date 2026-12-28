"""Außenhaut des MAN Lion's City (A21, 12 m) als glatte Fläche P(u, z).

Maße aus der Seitenansicht im MAN-Prospekt (Vektorzeichnung, 1 mm genau), Front und Heck aus vier Prospektfotos zurückgerechnet.
Achsen wie beim Vito: x nach rechts (Türseite), y nach vorn, z nach oben, Meter; Nullpunkt auf der Fahrbahn in der Fahrzeugmitte.

u läuft von oben gesehen gegen den Uhrzeigersinn um den Bus und ist fast überall in Metern abgewickelt:
rechte Seite (u = y) → Ecke vorn rechts → Front → Ecke vorn links → linke Seite → Ecke hinten links → Heck → Ecke hinten rechts.
Von außen gesehen wächst u immer nach rechts. z ist die Höhe; nur oben am Dach hebt die Wölbung die Fläche in der Mitte um bis zu 3 cm."""
import os, sys
import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Vito'))
from netz import Netz, spline1, einheit, polys, dreiecke, glaette, gitter_t

A = np.asarray
LANG, BREIT = 11.98, 2.50
YV, YH = 3.298, -2.576                      # Achsen
RAD = .478                                  # 275/70 R 22,5
SV, SH = 5.60, -5.63                        # hier beginnen die runden Ecken
BV, BH, NE = .45, .32, 2.3                  # Eckrundung quer, Exponent
WOELB_V, WOELB_H = .012, .015               # Wölbung von Front und Heck im Grundriss
ZG, ZS, ZD = 1.226, 2.688, 2.765            # Gürtellinie, Oberkante schwarzes Band, Dachkante
RD = .075                                   # Dachrundung an der Seite
DACH = .031                                 # Dachwölbung

def stufe(a, b, x): t = np.clip((A(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- Profile
def _heb(z): return stufe(2.40, ZD, z)                          # wie stark die Dachwölbung schon wirkt
_zz = np.linspace(2.3, ZD, 400)
def _nenn(z): return np.interp(z, _zz + DACH * _heb(_zz), _zz) if z > 2.3 else z        # Höhe in Fahrzeugmitte → Nennhöhe
_v = [(5.875, .300), (5.893, .345), (5.916, .354), (5.925, .370), (5.929, .400), (5.931, .45), (5.931, .55), (5.928, .75), (5.927, .90), (5.927, 1.208), (5.923, 1.45), (5.911, 1.692), (5.895, 1.927), (5.877, 2.145), (5.857, 2.338), (5.839, 2.496), (5.825, 2.611),
      (5.816, 2.674), (5.807, 2.705), (5.793, 2.732), (5.773, 2.753), (5.750, 2.769), (5.726, 2.781), (5.701, 2.789), (5.677, 2.794), (5.645, 2.796)]
_h = [(-5.90, .300), (-5.939, .442), (-5.950, .447), (-5.959, .455), (-5.967, .465), (-5.972, .478), (-5.977, .493), (-5.980, .511), (-5.983, .556), (-5.983, .613), (-5.982, .70), (-5.981, .765), (-5.979, .787), (-5.975, .804), (-5.971, .815), (-5.969, .822), (-5.969, 1.488),
      (-5.966, 1.659), (-5.958, 1.843), (-5.946, 2.030), (-5.933, 2.210), (-5.919, 2.374), (-5.905, 2.512), (-5.894, 2.616), (-5.886, 2.675), (-5.879, 2.706), (-5.867, 2.731), (-5.848, 2.752), (-5.823, 2.768), (-5.790, 2.780), (-5.746, 2.788), (-5.700, 2.793), (-5.665, 2.796)]
yv = spline1([_nenn(z) for y, z in _v], [y for y, z in _v]); yh = spline1([_nenn(z) for y, z in _h], [y for y, z in _h])


def halb(z):
    """Halbe Breite: unten 1,25 m, das Fensterband ist bis zum Dach um 5,3 cm eingezogen."""
    t = (A(z, float) - ZG) / (ZS - ZG); k = .02; return 1.25 - .053 * np.minimum(.5 * (t + np.sqrt(t * t + k * k)) , 1.06)


def _rund(z, z0, r): t = np.clip(A(z, float) - z0, 0, r); return r - np.sqrt(np.maximum(r * r - t * t, 0))


# ---------------------------------------------------------------- Ecken: Bogenlänge einer Superellipse
def _se(w): c, s = np.cos(w), np.sin(w); return np.abs(c) ** (2 / NE), np.abs(s) ** (2 / NE)
def _bogen(a, b):
    w = np.linspace(0, np.pi / 2, 4001); c, s = _se(w); L = np.r_[0, np.cumsum(np.hypot(np.diff(a * c), np.diff(b * s)))]; return L[-1], (L / L[-1], w)
LV, _wv = _bogen(.32, BV); LH, _wh = _bogen(.335, BH)            # von der Front-/Heckmitte zur Seite gezählt
QV, QH = 1.25 - BV, 1.25 - BH                                   # halbe gerade Breite von Front und Heck
U0 = SH; U1 = SV; U2 = U1 + LV; U3 = U2 + 2 * QV; U4 = U3 + LV; U5 = U4 + (SV - SH); U6 = U5 + LH; U7 = U6 + 2 * QH; U8 = U7 + LH; UM = U8 - U0
UF, UHK = (U2 + U3) / 2, (U6 + U7) / 2                          # Front- und Heckmitte
def rechts(y): return A(y, float)
def links(y): return U4 + SV - A(y, float)
def vorn(x): return UF - A(x, float)
def hinten(x): return UHK + A(x, float)


# ---------------------------------------------------------------- schwarze Frontblende
def _grund(u, z, lippe=True):
    """Punkt der Haut. lippe: die weiße Frontmaske steht unter der schwarzen Blende 4,8 cm vor."""
    u, z = np.broadcast_arrays(A(u, float), A(z, float)); form = u.shape; u = np.mod(u.ravel() - U0, UM) + U0; z = z.ravel().copy()
    w = halb(z) - _rund(z, ZD - RD, RD); fv = yv(z); fh = yh(z)
    if lippe: fv = fv + _vor(u, z)
    x = np.zeros_like(u); y = np.zeros_like(u); xv, xh = np.maximum(w - BV, .02), np.maximum(w - BH, .02); av, ah = np.maximum(fv - WOELB_V - SV, .004), np.maximum(SH - fh - WOELB_H, .004); bv, bh = w - xv, w - xh
    m = u <= U1; x[m] = w[m]; y[m] = u[m]
    m = (u > U1) & (u <= U2); c, s = _se(np.interp((U2 - u[m]) / LV, *_wv)); x[m] = xv[m] + bv[m] * s; y[m] = SV + av[m] * c
    m = (u > U2) & (u <= U3); t = (u[m] - UF) / QV; x[m] = -t * xv[m]; y[m] = fv[m] - WOELB_V * (1 - (1 - t * t) ** 2)
    m = (u > U3) & (u <= U4); c, s = _se(np.interp((u[m] - U3) / LV, *_wv)); x[m] = -(xv[m] + bv[m] * s); y[m] = SV + av[m] * c
    m = (u > U4) & (u <= U5); x[m] = -w[m]; y[m] = SV - (u[m] - U4)
    m = (u > U5) & (u <= U6); c, s = _se(np.interp((U6 - u[m]) / LH, *_wh)); x[m] = -(xh[m] + bh[m] * s); y[m] = SH - ah[m] * c
    m = (u > U6) & (u <= U7); t = (u[m] - UHK) / QH; x[m] = t * xh[m]; y[m] = fh[m] + WOELB_H * (1 - (1 - t * t) ** 2)
    m = u > U7; c, s = _se(np.interp((u[m] - U7) / LH, *_wh)); x[m] = xh[m] + bh[m] * s; y[m] = SH - ah[m] * c
    return np.stack([x, y, z + DACH * _heb(z) * np.clip(1 - (x / 1.15) ** 2, 0, 1)], -1).reshape(form + (3,))


def _suche(f, ziel, a, b, n=46):
    """Umkehrung einer monotonen Funktion f(u) = ziel auf [a, b] (vektorisiert)."""
    ziel = A(ziel, float); lo, hi = np.full(ziel.shape, float(a)), np.full(ziel.shape, float(b)); st = np.sign(f(hi) - f(lo))
    for _ in range(n): m = (lo + hi) / 2; k = (f(m) - ziel) * st < 0; lo = np.where(k, m, lo); hi = np.where(k, hi, m)
    return (lo + hi) / 2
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


_lippe = None
def _vor(u, z):
    if _lippe is None: return 0.
    d = np.interp(np.abs(u - UF), *_lippe) - z; s = np.clip(d / .12, 0, 1); k = 1 - .70 * stufe(QV + .10, QV + LV * .80, np.abs(u - UF)); g = stufe(QV + LV + .12, QV + LV * .75, np.abs(u - UF)); return .048 * k * g * (1 - (1 - s) ** 2) ** .70
_pf = [(5.892, .929), (5.880, .937), (5.864, .946), (5.850, .955), (5.837, .963), (5.825, .972), (5.814, .980), (5.804, .990), (5.795, 1.001), (5.786, 1.013), (5.772, 1.034), (5.758, 1.070), (5.743, 1.136), (5.728, 1.246), (5.714, 1.413), (5.700, 1.653), (5.689, 1.979), (5.680, 2.406), (5.680, 2.671), (5.676, 2.715), (5.665, 2.745), (5.648, 2.765)]


def _saeulenkante():
    """Unterkante und Seitenkante der schwarzen Frontblende von der Mitte zur A-Säule: (Abstand |u - UF|, z)."""
    p = [(0, .900), (.045, .900), (.075, .903), (.105, .911), (.135, .922), (.165, .933), (.195, .940), (.225, .9425), (.30, .943), (.60, .943), (.80, .9435)]
    for y, z in _pf:
        if z < .9437: continue
        zn = _nenn(z) if z > 2.3 else z; p.append((abs(float(u_seite(y, min(zn, ZD), True, False)) - UF), min(zn, ZD)))
    return A(p)
RANDV = _saeulenkante(); _i = np.r_[True, np.diff(np.maximum.accumulate(RANDV[:, 0])) > 1e-6]; _lippe = (np.maximum.accumulate(RANDV[:, 0])[_i], RANDV[_i, 1])


# ---------------------------------------------------------------- Lage und Richtung
def ort(u, z, ab=0.0, lippe=True):
    """Punkt auf der Haut, um ab entlang der Flächennormalen versetzt (ab > 0: nach außen). lippe=False: Fläche der schwarzen Blende, ohne die vorstehende Maske."""
    P = _grund(u, z, lippe); ab = A(ab, float); return P if not np.any(ab) else P + normale(u, z, lippe=lippe) * (ab[..., None] if ab.ndim else ab)


def normale(u, z, h=4e-4, lippe=True):
    u, z = np.broadcast_arrays(A(u, float), A(z, float)); f = lambda a, b: _grund(a, b, lippe); a = f(u + h, z) - f(u - h, z); zo, zu = np.minimum(z + h, ZD), np.maximum(z - h, .29); b = f(u, zo) - f(u, zu); n = einheit(np.cross(a, b))
    k = stufe(ZD - .004, ZD, z)[..., None]; return einheit(n * (1 - k) + k * A([0, 0, 1.]))


def zunten(u):
    """Unterkante der Karosserie über u: hinten steigt sie an, vorn ein wenig."""
    y = _grund(u, np.full(np.shape(u), .5))[..., 1]; return np.interp(y, [-5.95, -5.939, -4.884, 5.612, 5.939, 5.96], [.4435, .442, .304, .304, .345, .348])


# ---------------------------------------------------------------- Formen auf der Haut vernetzen
def raster_u():
    e = lambda a, b, n: np.linspace(a, b, n)
    return np.unique(np.round(np.r_[np.arange(U0, U1, .30), e(U1, U2, 34), e(U2, U3, 41), e(U3, U4, 34), np.arange(U4, U5, .30), e(U5, U6, 30), e(U6, U7, 41), e(U7, U8, 30)], 6))
def raster_z():
    return np.unique(np.round(np.r_[.300, .345, .355, .37, .40, .45, .48, .51, .56, .62, .70, .76, .785, .80, .815, .83, .85, .87, .89, .91, .93, .95, .97, .99, 1.01, 1.04, 1.08, 1.13, 1.18, ZG, 1.27, np.arange(1.35, 2.45, .11), 2.45, 2.52, 2.58, 2.63, 2.67, ZD - RD + RD * np.sin(np.linspace(0, np.pi / 2, 10))], 5))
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


GLATT = {'blende', 'frontdruck', 'glas_front', 'glas_ziel', 'frontkappe', 'scheibenlinie', 'anzeigegrund'}      # Stoffe hinter der vorstehenden Frontmaske
def stueck(mat, form, ab=0.0, uv=None, ru=None, rz=None):
    """Blech: Form auf die Haut legen."""
    p, t = zerlege(form, ru, rz); l = mat not in GLATT
    if not len(t): return Netz()
    return Netz().dazu(ort(p[:, 0], p[:, 1], ab, l), t, mat, normale(p[:, 0], p[:, 1], lippe=l), None if uv is None else uv(p))


def ringe(form):
    """Alle Ränder einer Form; das Material liegt links der Laufrichtung."""
    for f in polys(form):
        f = shapely.geometry.polygon.orient(f, 1.0)
        for r in [f.exterior] + list(f.interiors): yield A(r.coords)[:, :2]


def dicht(c, d):
    """Linienzug mit höchstens d langen Stücken."""
    P = []
    for a, b in zip(c[:-1], c[1:]): n = max(1, int(np.ceil(np.linalg.norm(b - a) / d))); P += [a + (b - a) * i / n for i in range(n)]
    return A(P + [c[-1]])


def rand(mat, form, profil, d=.03, winkel=40, wo=None):
    """Streifen entlang aller Ränder einer Form: profil = [(Abstand vom Rand nach innen, Höhe über der Haut), …], von außen nach innen gesehen von unten nach oben."""
    n = Netz()
    for c in ringe(form):
        c = dicht(c, d); t = einheit(np.roll(c[:-1], -1, 0) - np.roll(c[:-1], 1, 0)); e1 = einheit(c[1:] - c[:-1]); e0 = np.roll(e1, 1, 0); m = einheit(e0 + e1); q = np.c_[-m[:, 1], m[:, 0]]; k = 1 / np.maximum((m * e1).sum(1), .5); q = q * k[:, None]; p = c[:-1]
        R = [ort(*(p + q * a).T, np.full(len(p), h)) for a, h in profil]; N = len(p); P = np.concatenate(R); g = np.ones(N, bool) if wo is None else A(wo(p)) & np.roll(A(wo(p)), -1)
        T = [t for r in range(len(R) - 1) for i in np.nonzero(g)[0] for t in ((r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N), (r * N + i, (r + 1) * N + (i + 1) % N, (r + 1) * N + i))]
        n.dazu(P, T, mat, winkel=winkel)
    return n


def platte(mat, form, h, fase=.004, unten=-.002, uv=None, mat_rand=None, d=.03, ru=None, rz=None):
    """Aufgesetztes Teil: Deckfläche h über der Haut, Kante mit kleiner Fase."""
    innen = form.buffer(-fase, join_style=1, quad_segs=3) if fase else form; n = stueck(mat, innen, h, uv, ru, rz)
    n += rand(mat_rand or mat, form, [(0, unten), (0, h - fase * .7), (fase * .35, h - fase * .2), (fase, h)] if fase else [(0, unten), (0, h)], d); return n


def mulde(mat, form, tiefe, boden=None, fase=.003, d=.03, uv=None):
    """Vertiefung in einem Loch der Haut: Wand nach innen, auf Wunsch mit Boden."""
    n = rand(mat, form, [(-fase, 0), (-fase * .3, -fase * .3), (0, -fase), (0, -tiefe)], d).umgedreht()
    n = Netz()
    for c in ringe(form):
        c = dicht(c, d); e1 = einheit(c[1:] - c[:-1]); e0 = np.roll(e1, 1, 0); m = einheit(e0 + e1); q = np.c_[-m[:, 1], m[:, 0]]; p = c[:-1]; N = len(p)
        R = [ort(*(p + q * a).T, np.full(N, h)) for a, h in [(0, 0), (fase * .4, -fase * .4), (fase, -fase * 1.4), (fase, -tiefe)]]
        T = [t for r in range(len(R) - 1) for i in range(N) for t in ((r * N + i, r * N + (i + 1) % N, (r + 1) * N + (i + 1) % N), (r * N + i, (r + 1) * N + (i + 1) % N, (r + 1) * N + i))]; n.dazu(np.concatenate(R), T, mat, winkel=40)
    if boden: n += stueck(boden, form, -tiefe, uv)
    return n


def spiegeln(form):
    """Form an der Längsmitte spiegeln (rechte ↔ linke Seite, Front und Heck in sich)."""
    from shapely.affinity import affine_transform
    return affine_transform(form, [-1, 0, 0, 1, 2 * UF, 0])


def aus_front(pts, r=0.0, d=.02, lippe=True):
    """Vieleck aus der Vorderansicht (x, z) nach (u, z)."""
    from netz import rund
    p = A(pts, float) if not np.any(r) else rund(pts, r); p = dicht(np.r_[p, p[:1]], d)[:-1]; return Polygon(np.c_[u_front(p[:, 0], p[:, 1], lippe), p[:, 1]]).buffer(0)
def aus_heck(pts, r=0.0, d=.02):
    from netz import rund
    p = A(pts, float) if not np.any(r) else rund(pts, r); p = dicht(np.r_[p, p[:1]], d)[:-1]; return Polygon(np.c_[u_heck(p[:, 0], p[:, 1]), p[:, 1]]).buffer(0)
def aus_seite(pts, rechts_=True, r=0.0, d=.02):
    from netz import rund
    p = A(pts, float) if not np.any(r) else rund(pts, r); p = dicht(np.r_[p, p[:1]], d)[:-1]; return Polygon(np.c_[u_seite(p[:, 0], p[:, 1], rechts_), p[:, 1]]).buffer(0)
def feld(y0, y1, z0, z1, rechts_=True, r=0.0, n=5):
    """Rechteck auf der ebenen Seitenwand."""
    from netz import rrecht
    a, b = (y0, y1) if rechts_ else (float(links(y0)), float(links(y1))); return rrecht(min(a, b), z0, max(a, b), z1, r, n)
