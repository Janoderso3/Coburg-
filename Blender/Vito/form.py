"""Grundflächen der Karosserie Vito Tourer W447 (ab 2024), extralang 5.370 mm.

Alle Maße sind aus der Maßzeichnung von Mercedes-Benz abgenommen. Koordinaten: x rechts, y vorn, z hoch (Meter),
Längsnull in der Mitte zwischen den Achsen, z = 0 auf der Fahrbahn unter der Vorderachse, Karosserie waagerecht."""
import numpy as np
from netz import spline1, kurve, strahl, gradient, netzflaeche, Netz, einheit

A = np.asarray
YV, YH = 1.715, -1.715                     # Achsen
VORN, HINTEN = 2.612, -2.760               # Stoßfänger
RAD = .336                                 # Halbmesser 225/55 R17 (belastet)
ZRV, ZRH = .336, .262                      # Radmitten; hinten steht der Wagen etwas höher auf den Federn
SPV, SPH = 1.666, 1.646                    # Spurweiten
BOGEN = .395                               # Halbmesser der Radausschnitte
ZBV, ZBH = .330, .262                      # Mitte der Radausschnitte


def stufe(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def smax(a, b, k):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)


# ---------------------------------------------------------------- Leitlinien (Seitenansicht)
c1 = spline1([2.3, 1.65, 1.5, 1.2, .9, .6, .3, 0, -.4, -.8, -1, -1.5, -2, -2.6], [.850, .885, .895, .920, .940, .955, .968, .980, .990, .996, 1.0, 1.006, 1.009, 1.009])   # obere Sicke
c2 = spline1([2.3, 1.65, 1.2, .8, .5, .3, 0, -.3, -.6, -.9, -1.25, -2.6], [.380, .388, .402, .412, .420, .427, .435, .447, .455, .462, .470, .492])                        # untere Kante
zb = spline1([2.3, 1.65, 1.5, 1.2, .8, .4, .1, -.3, -1, -2.6], [1.03, 1.040, 1.045, 1.065, 1.085, 1.105, 1.125, 1.140, 1.143, 1.141])                                         # Fensterunterkante
_r1 = spline1([1.60, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0, .9, .8, .7, .6, .5, .3, 0, -.5, -1, -1.5, -2, -2.6],
              [(.835, 1.195), (.803, 1.250), (.789, 1.325), (.778, 1.390), (.767, 1.450), (.755, 1.507), (.743, 1.567), (.731, 1.630), (.719, 1.685), (.709, 1.725), (.703, 1.748), (.700, 1.762), (.700, 1.773),
               (.700, 1.780), (.700, 1.776), (.700, 1.766), (.700, 1.753), (.700, 1.736), (.700, 1.712)])      # Dachholm / A-Säule oben
_e = spline1([1.60, 1.615, 1.64, 1.68, 1.72, 1.80, 1.90, 2.0, 2.1, 2.2, 2.3], [(.835, 1.195), (.836, 1.190), (.842, 1.155), (.850, 1.10), (.860, 1.045), (.866, 1.005), (.860, .993), (.845, .984), (.820, .970), (.770, .950), (.695, .925)])   # Haubenfuge


def holm(y):
    """Oberkante der Seitenfläche: hinter der Haube der Dachholm, davor die Haubenfuge. (x, z)"""
    y = A(y, float); return np.where((y <= 1.60)[..., None], _r1(np.minimum(y, 1.60)), _e(np.maximum(y, 1.60)))


def verjuengung(y, z):
    """Wie weit die Seite vorn (Fensterbereich) und hinten eingezogen ist."""
    y = A(y, float); v = .030 * np.clip((y - .2) / 1.3, 0, 1) ** 1.6 * stufe(.85, 1.15, z); h = .036 * np.clip((-1.85 - y) / .70, 0, 2) ** 2; return v + h


def bogenwulst(y, z):
    """Leichte Ausstellung um die Radausschnitte."""
    dv = np.hypot(y - YV, z - ZBV) - BOGEN; dh = np.hypot(y - YH, z - ZBH) - BOGEN
    return .010 * (1 - stufe(0, .10, dv)) + .013 * (1 - stufe(-.01, .17, dh))


def schnitt(y):
    """Querschnitt der Seitenwand bei y: Punkte (x, z) von der Schwellerunterkante bis zum Dachholm und die Nummern der Kantenreihen."""
    a, b, g = float(c1(y)), float(c2(y)), float(zb(y)); xr, zr = holm(np.array([y]))[0]; st = float(1 - stufe(1.25, 1.65, y))   # Stärke der oberen Sicke
    s0 = [(.868, .181), (.900, .190), (.921, .212), (.9285, .240), (.9305, .275), (.9315, .32), (.9350, b - .055), (.9395, b - .018), (.9455, b)]
    s1 = [(.9455, b), (.9447, b + .045), (.9485, b + .11), (.9565, .64), (.9622, .73), (.9648, min(.80, a - .115)), (.9640, min(.855, a - .078)), (.9608, a - .045), (.9560, a - .020), (.9520 * st + .9545 * (1 - st), a)]
    s2 = [(.9520 * st + .9545 * (1 - st), a), (.9548, a + .014), (.9553, a + .034), (.9500, a + .058), (.9345, g - .040), (.9130, g)]
    if y > 1.0: s2[4] = (s2[4][0], max(s2[4][1], a + .075)); s2[5] = (s2[5][0], max(g, a + .115)); g = s2[5][1]
    h = .118 if y < .5 else .118 - .030 * min(1, (y - .5) / .5); zq = zr - h
    def T(z):
        s = z - 1.14; return .913 - .2206 * s + .077 * s * (.535 - s)
    def Tx(z): return T(z) if z > g + .06 else (.913 + (T(g + .06) - .913) * (z - g) / .06)
    if zq > g + .05:
        gz = np.linspace(g, zq, 7)[1:]; s2 += [(Tx(z), z) for z in gz]; xq = Tx(zq); d = (Tx(zq) - Tx(zq - .01)) / .01
        # Rundung zum Holm: quadratische Bezierkurve, Tangente unten entlang der Seitenwand
        zt = zr - .008 - .030 * float(stufe(.45, .95, y)); px, pz = xq + d * (zt - zq), zt
        for t in (.25, .5, .75, .9, 1): s2.append(((1 - t) ** 2 * xq + 2 * t * (1 - t) * px + t * t * xr, (1 - t) ** 2 * zq + 2 * t * (1 - t) * pz + t * t * zr))
    else:
        for t in np.linspace(0, 1, 12)[1:]: s2.append((.913 + (xr - .913) * t ** 1.5, g + (zr - g) * t))
    teile = [kurve(s0, 2), kurve(s1, 2), kurve(s2, 2)]; k1 = len(teile[0]) - 1; k2 = k1 + len(teile[1]) - 1
    q = np.concatenate([teile[0], teile[1][1:], teile[2][1:]]); q[:, 0] -= verjuengung(y, q[:, 1]); q[:, 0] += bogenwulst(y, q[:, 1])
    q[-1] = (xr - (verjuengung(y, zr) if y < 0 else 0), zr); return q, k1, k2


def kotfluegel(y, z):
    """Seitenfläche vor der Tür: oben runder Übergang in die Haubenfuge."""
    y = A(y, float); z = A(z, float); e = holm(y); xe, ze = e[..., 0], e[..., 1]; z0 = .80 - .10 * stufe(1.62, 1.85, y); q = np.clip((z - z0) / (ze - z0), 0, 1.6)
    x = .9590 - (.9590 - xe) * q ** 2.2; u = np.clip((.42 - z) / .24, 0, 1); x -= .085 * u ** 3 + .012 * np.clip((.6 - z) / .2, 0, 1); x -= .55 * np.clip(y - 2.02, 0, 1) ** 2
    return x + bogenwulst(y, z)


# Tabelle x = W(y, z) für die ganze Seite
_Y = np.linspace(-2.80, 2.60, 271); _Z = np.linspace(.12, 1.84, 345)


def _tabelle():
    W = np.zeros((len(_Y), len(_Z)))
    for i, y in enumerate(_Y):
        if y < 1.65:
            q, _, _ = schnitt(y); z = np.maximum.accumulate(q[:, 1] + np.arange(len(q)) * 1e-9); x = np.interp(_Z, z, q[:, 0]); u = _Z > z[-1]; x[u] = q[-1, 0] - (_Z[u] - z[-1]) * 6; u = _Z < z[0]; x[u] = q[0, 0] - (z[0] - _Z[u]) * 4
        if y > 1.40:
            zz = np.minimum(_Z, holm(np.array([y]))[0, 1] + .02 + .10 * float(stufe(1.95, 2.15, y))); k = kotfluegel(np.full(len(_Z), y), zz) - (_Z - zz) * 6
            w = stufe(1.40, 1.65, y); x = k if y >= 1.65 else x * (1 - w) + k * w
        W[i] = x
    return W


_W = _tabelle()


def seite(y, z):
    """Halbe Fahrzeugbreite x an der Stelle (y, z)."""
    y = np.clip(A(y, float), _Y[0], _Y[-1] - 1e-9); z = np.clip(A(z, float), _Z[0], _Z[-1] - 1e-9); fy = (y - _Y[0]) / (_Y[1] - _Y[0]); fz = (z - _Z[0]) / (_Z[1] - _Z[0]); i, j = fy.astype(int), fz.astype(int); u, v = fy - i, fz - j
    return (1 - u) * (1 - v) * _W[i, j] + u * (1 - v) * _W[i + 1, j] + (1 - u) * v * _W[i, j + 1] + u * v * _W[i + 1, j + 1]


# ---------------------------------------------------------------- Front
_yv = spline1([.170, .178, .186, .195, .21, .225, .25, .27, .30, .35, .42, .50, .60, .68, .76, .80, .855, .885, 1.0, 1.3],
              [2.33, 2.36, 2.39, 2.42, 2.48, 2.545, 2.592, 2.608, 2.606, 2.602, 2.604, 2.609, 2.611, 2.608, 2.600, 2.592, 2.572, 2.550, 2.548, 2.546])
_av = spline1([.17, .33, .50, .60, .66, .83, .88, 1.3], [.200, .180, .1835, .250, .300, .300, .200, .200]); _bv = spline1([.17, .33, .50, .60, .66, .83, .88, 1.3], [.320, .320, .285, .350, .400, .400, .600, .600])


def front(x, z):
    """Vorderste Lage y der Front bei (x, z)."""
    x = np.minimum(np.abs(x), 1.1); return _yv(z) - _av(z) * x ** 2 - _bv(z) * x ** 4


def f_vorn(P): return smax(P[..., 1] - front(P[..., 0], P[..., 2]), np.abs(P[..., 0]) - seite(P[..., 1], P[..., 2]), .055)


# ---------------------------------------------------------------- Heck
_yt = spline1([.10, .345, .48, .60, .725, .80, .90, .98, 1.05, 1.10, 1.16, 1.20, 1.30, 1.40, 1.50, 1.60, 1.66, 1.70, 1.74, 1.80],
              [2.700, 2.712, 2.716, 2.719, 2.726, 2.731, 2.735, 2.738, 2.729, 2.716, 2.709, 2.706, 2.695, 2.676, 2.654, 2.627, 2.609, 2.594, 2.576, 2.540])
_ys = spline1([.10, .165, .18, .20, .225, .30, .345, .40, .75], [2.50, 2.60, 2.68, 2.735, 2.757, 2.761, 2.758, 2.752, 2.742])
_dz = spline1([.868, .80, .70, .60, .50, .30, 0, -.5, -1, -1.5, -2, -2.3, -2.505, -2.9], [1.714, 1.738, 1.757, 1.772, 1.781, 1.790, 1.795, 1.792, 1.780, 1.765, 1.745, 1.730, 1.721, 1.700])


def dach(x, y):
    """Dachhöhe z bei (x, y) zwischen den Dachkanälen."""
    y = A(y, float); q = np.clip(np.abs(x) / .662, 0, 1.6); zc = _dz(np.clip(y, -2.9, .868)); return zc - (zc - (holm(np.minimum(y, 1.5))[..., 1] - .006)) * q ** 2.2


def f_heck(P):
    x = np.abs(P[..., 0]); b = _yt(P[..., 2]) - .052 * np.minimum(x, 1.1) ** 2 - .108 * np.minimum(x, 1.1) ** 4
    return smax(smax(-P[..., 1] - b, x - seite(P[..., 1], P[..., 2]), .075), P[..., 2] - dach(x, P[..., 1]) - .004, .030)


def f_stoss(P):
    x = np.abs(P[..., 0]); b = _ys(P[..., 2]) - .050 * np.minimum(x, 1.1) ** 2 - .125 * np.minimum(x, 1.1) ** 4
    return smax(-P[..., 1] - b, x - seite(P[..., 1], P[..., 2]), .085)


# ---------------------------------------------------------------- Flächennetze (rechte Seite, x > 0)
YN_V, YN_H = 1.65, -2.42                   # Nahtstellen Seite/Front und Seite/Heck


def teile_y(a, b, d, fein=()):
    """Stützstellen von a nach b mit Weite d; in feinen Bereichen (von, bis, weite) dichter."""
    y = [a]; r = 1 if b > a else -1
    while (b - y[-1]) * r > 1e-9:
        w = d
        for u, v, k in fein:
            if min(u, v) <= y[-1] <= max(u, v): w = min(w, k)
        y.append(y[-1] + r * w)
    y = A(y); return a + (y - a) * (b - a) / (y[-1] - a)


def netz_seite(fein=1.0):
    """Seitenwand zwischen den Nahtstellen: (Punkte, Normalen, Reihen der Kanten)."""
    y = teile_y(YN_V, YN_H, .045 * fein, ((-2.42, -1.0, .034 * fein),)); q = [schnitt(v) for v in y]; k1, k2 = q[0][1], q[0][2]; n = min(len(a[0]) for a in q); assert n == max(len(a[0]) for a in q), {len(a[0]) for a in q}
    P = np.zeros((len(y), n, 3))
    for i, (a, _, _) in enumerate(q):
        x = a[:, 0].copy(); w = stufe(1.40, 1.65, y[i])
        if w > 0: x = x * (1 - w) + kotfluegel(np.full(n, y[i]), a[:, 1]) * w
        P[i, :, 0], P[i, :, 1], P[i, :, 2] = x, y[i], a[:, 1]
    return P, y, k1, k2


def normalen_gitter(P, wende=False, knick_v=()):
    """Normalen eines Punktgitters (nu,nv,3) aus den Nachbarn; an den Knickreihen getrennt. Liefert Liste von (v0, v1, N)."""
    gr = [0] + list(knick_v) + [P.shape[1] - 1]; aus = []
    for a, b in zip(gr[:-1], gr[1:]):
        Q = P[:, a:b + 1]; du = np.gradient(Q, axis=0, edge_order=1); dv = np.gradient(Q, axis=1, edge_order=2 if b - a > 1 else 1); N = np.cross(du, dv); aus.append((a, b, einheit(-N if wende else N)))
    return aus


def strahlen(f, y0, z, th, vor=1, phi=None):
    """Fläche f=0 über Strahlen von der Längsmitte (0, y0, z) in Richtung th (0 = nach vorn/hinten, 90° = quer)."""
    Z, TH = np.meshgrid(z, th, indexing='ij'); ph = np.zeros_like(Z) if phi is None else np.broadcast_to(A(phi)[:, None], Z.shape)
    O = np.stack([np.zeros_like(Z), np.full_like(Z, y0), Z], -1); D = np.stack([np.sin(TH) * np.cos(ph), vor * np.cos(TH) * np.cos(ph), np.sin(ph)], -1); P, ok = strahl(f, O, D, .02, 1.6, 80); return P, gradient(f, P, 2e-3)
