"""Weiche Formen für den Innenraum: Abstandsfelder, die rund ineinander übergehen, daraus Dreiecksnetze mit sauberen Normalen.

Ein Feld ist eine Funktion f(x, y, z) → Abstand in Metern (innen negativ); x, y, z sind Felder, die sich gegenseitig aufweiten lassen.
Formen aus Umrissen: ziehe_y(umriss in (x, z)), ziehe_x(umriss in (y, z)), ziehe_z(umriss in (x, y))."""
import numpy as np
from netz import Netz, einheit

A = np.asarray


# ---------------------------------------------------------------- ebene Umrisse
def _vieleck_genau(p, u, v):
    d = np.full(len(u), 1e9, np.float32); innen = np.zeros(len(u), bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0)):
        ex, ey = bx - ax, by - ay; wx, wy = u - ax, v - ay; t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - t * ex) ** 2 + (wy - t * ey) ** 2)
        if ey != 0: innen ^= ((ay > v) != (by > v)) & (u < ex * (v - ay) / ey + ax)
    d = np.sqrt(d); return np.where(innen, -d, d)


def vieleck(p, h=.001, rand=.05):
    """Vorzeichenbehafteter Abstand zu einem geschlossenen Vieleck: Funktion (u, v) → Abstand. Einmal auf einem feinen Raster gerechnet, danach nachgeschlagen."""
    from scipy.ndimage import map_coordinates, spline_filter
    p = A(p, float); w = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1) > 1e-7; p = p[w]; lo, hi = p.min(0) - rand, p.max(0) + rand; h = max(h, float((hi - lo).max()) / 700); n = np.ceil((hi - lo) / h).astype(int) + 1; gu, gv = np.meshgrid(lo[0] + h * np.arange(n[0]), lo[1] + h * np.arange(n[1]), indexing='ij'); R = _vieleck_genau(p, gu.ravel(), gv.ravel()).reshape(n); R = spline_filter(R.astype(np.float64), 2).astype(np.float64); hi = lo + h * (n - 1)
    def f(u, v):
        u, v = np.broadcast_arrays(A(u, float), A(v, float)); a, b = np.clip(u, lo[0], hi[0]), np.clip(v, lo[1], hi[1]); d = map_coordinates(R, [((a - lo[0]) / h).ravel(), ((b - lo[1]) / h).ravel()], order=2, prefilter=False, mode='nearest').reshape(u.shape); return d + np.hypot(u - a, v - b) * .9
    return f


def rundrecht(cx, cz, bx, bz, r):
    """Rechteck mit runden Ecken (Mitte, halbe Breiten, Radius)."""
    def f(u, v): a, b = np.abs(u - cx) - bx + r, np.abs(v - cz) - bz + r; return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
    return f


def scheibe(cx, cz, r): return lambda u, v: np.hypot(u - cx, v - cz) - r


# ---------------------------------------------------------------- Körper
def _zug(d2, w, h, r):
    """Umrissabstand d2, Lage w längs, halbe Länge h, Kantenrundung r."""
    a, b = d2 + r, np.abs(w) - h + r; return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r


def ziehe_y(um, y0, y1, r=0., bieg=None):
    """Umriss in (x, z), gezogen von y0 bis y1. bieg(x, z) verschiebt in y."""
    return lambda x, y, z: _zug(um(x, z), y - (y0 + y1) / 2 - (bieg(x, z) if bieg else 0), abs(y1 - y0) / 2, r)


def ziehe_x(um, x0, x1, r=0., bieg=None):
    """Umriss in (y, z), gezogen von x0 bis x1. bieg(x) → (dy, dz) verschiebt den Umriss entlang x."""
    def f(x, y, z):
        if bieg is None: return _zug(um(y, z), x - (x0 + x1) / 2, abs(x1 - x0) / 2, r)
        dy, dz = bieg(x); return _zug(um(y - dy, z - dz), x - (x0 + x1) / 2, abs(x1 - x0) / 2, r)
    return f


def ziehe_z(um, z0, z1, r=0.): return lambda x, y, z: _zug(um(x, y), z - (z0 + z1) / 2, abs(z1 - z0) / 2, r)


def ziehe(um, m, h0, h1, r=0.):
    """Umriss in der Ebene der Matrix m (u, v), gezogen längs w von h0 bis h1."""
    R, o = A(m)[:3, :3], A(m)[:3, 3]
    def f(x, y, z): a, b, c = x - o[0], y - o[1], z - o[2]; return _zug(um(a * R[0, 0] + b * R[1, 0] + c * R[2, 0], a * R[0, 1] + b * R[1, 1] + c * R[2, 1]), a * R[0, 2] + b * R[1, 2] + c * R[2, 2] - (h0 + h1) / 2, (h1 - h0) / 2, r)
    return f


def kugel(o, r): return lambda x, y, z: np.sqrt((x - o[0]) ** 2 + (y - o[1]) ** 2 + (z - o[2]) ** 2) - r


def ei(o, a, b, c):
    """Ellipsoid (Näherung des Abstands)."""
    def f(x, y, z):
        u, v, w = x - o[0], y - o[1], z - o[2]; k0 = np.sqrt((u / a) ** 2 + (v / b) ** 2 + (w / c) ** 2); k1 = np.sqrt((u / a ** 2) ** 2 + (v / b ** 2) ** 2 + (w / c ** 2) ** 2); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return f


def stab(p, q, r0, r1=None):
    """Runder Stab von p nach q."""
    p, q = A(p, float), A(q, float); e = q - p; l2 = (e * e).sum(); r1 = r0 if r1 is None else r1
    def f(x, y, z): t = np.clip(((x - p[0]) * e[0] + (y - p[1]) * e[1] + (z - p[2]) * e[2]) / l2, 0, 1); return np.sqrt((x - p[0] - t * e[0]) ** 2 + (y - p[1] - t * e[1]) ** 2 + (z - p[2] - t * e[2]) ** 2) - (r0 + (r1 - r0) * t)
    return f


def kasten(lo, hi, r=0.):
    lo, hi = A(lo, float), A(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2 - r
    def f(x, y, z): a, b, d = np.abs(x - c[0]) - h[0], np.abs(y - c[1]) - h[1], np.abs(z - c[2]) - h[2]; return np.minimum(np.maximum(np.maximum(a, b), d), 0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2 + np.maximum(d, 0) ** 2) - r
    return f


def ebene(o, n): n = einheit(A(n, float)); return lambda x, y, z: (x - o[0]) * n[0] + (y - o[1]) * n[1] + (z - o[2]) * n[2]


# ---------------------------------------------------------------- Verknüpfen
def _min(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * h * k / 6


def _min_max(a, b, k): return -_min(-a, -b, k)


def plus(k, *f):
    """Vereinigung mit runder Kehle der Weite k."""
    def g(x, y, z):
        d = f[0](x, y, z)
        for q in f[1:]: d = _min(d, q(x, y, z), k)
        return d
    return g


def minus(k, a, *b):
    """a ohne b, Kante mit Weite k gerundet."""
    def g(x, y, z):
        d = a(x, y, z)
        for q in b: d = -_min(-d, q(x, y, z), k)
        return d
    return g


def schnitt(k, a, *b):
    def g(x, y, z):
        d = a(x, y, z)
        for q in b: d = -_min(-d, -q(x, y, z), k)
        return d
    return g


def rille(k, a, linie, breit, tief):
    """Kerbe in a entlang des Feldes linie (|linie| < breit/2), tief von der Oberfläche."""
    return lambda x, y, z: (lambda d: np.maximum(d, np.minimum(tief + d, breit / 2 - np.abs(linie(x, y, z)))) if k <= 0 else -_min(-d, -np.minimum(tief + d, breit / 2 - np.abs(linie(x, y, z))), k))(a(x, y, z))


def dicker(a, t): return lambda x, y, z: a(x, y, z) - t


def gespiegelt(a): return lambda x, y, z: a(np.abs(x), y, z)


def bewege(a, m):
    """Feld in der Lage der Matrix m (starr)."""
    R, o = A(m)[:3, :3], A(m)[:3, 3]
    def f(x, y, z): u, v, w = x - o[0], y - o[1], z - o[2]; return a(u * R[0, 0] + v * R[1, 0] + w * R[2, 0], u * R[0, 1] + v * R[1, 1] + w * R[2, 1], u * R[0, 2] + v * R[1, 2] + w * R[2, 2])
    return f


# ---------------------------------------------------------------- Netz
def gradient(f, P, e=8e-4):
    P = A(P, float); g = np.empty_like(P)
    for i in range(3): d = np.zeros(3); d[i] = e; a, b = P + d, P - d; g[:, i] = (f(a[:, 0], a[:, 1], a[:, 2]) - f(b[:, 0], b[:, 1], b[:, 2])) / (2 * e)
    return g


def anlegen(f, P, n=4, e=8e-4):
    """Punkte auf die Oberfläche f = 0 schieben."""
    P = A(P, float).copy()
    for _ in range(n): g = gradient(f, P, e); d = f(P[:, 0], P[:, 1], P[:, 2]); l2 = np.maximum((g * g).sum(1), .05); P -= np.clip(d / l2, -.004, .004)[:, None] * g
    return P


def gitter(f, lo, hi, h, grob=6, faeden=4):
    """Feldwerte auf dem Gitter; genau nur nahe der Oberfläche, sonst grob geschätzt."""
    from concurrent.futures import ThreadPoolExecutor
    lo, hi = A(lo, float), A(hi, float); m = np.ceil((hi - lo) / (h * grob)).astype(int); n = m * grob + 1; c = [lo[i] + h * grob * (np.arange(m[i]) + .5) for i in range(3)]; G = np.stack(np.meshgrid(*c, indexing='ij'), -1).reshape(-1, 3)
    def werte(P): return np.concatenate(list(topf.map(lambda q: np.asarray(f(q[:, 0], q[:, 1], q[:, 2]), np.float32), np.array_split(P, max(1, len(P) // 60000 + 1)))))
    with ThreadPoolExecutor(faeden) as topf:
        g = werte(G).reshape(m); nah = np.abs(g) < h * grob * .8661 * 1.6 + .004; V = np.empty(n, np.float32); i = [np.minimum(np.arange(n[k]) // grob, m[k] - 1) for k in range(3)]; V[:] = g[np.ix_(*i)]; w = np.zeros(n, bool)
        N = np.repeat(np.repeat(np.repeat(nah, grob, 0), grob, 1), grob, 2)
        for a in (0, 1):
            for b in (0, 1):
                for d in (0, 1): w[a:n[0] - 1 + a, b:n[1] - 1 + b, d:n[2] - 1 + d] |= N
        q = np.argwhere(w); V[w] = werte(lo + q * h)
    return V


def netzhaut(f, lo, hi, h=.004, ziel=None, mat='c_oben', nur=None, e=8e-4, agg=4.):
    """Dreiecksnetz der Oberfläche f = 0. ziel = gewünschte Dreieckszahl, nur(P) = Punkte, die gebraucht werden (Rest weg)."""
    from skimage.measure import marching_cubes
    import fast_simplification as fs
    V = gitter(f, lo, hi, h); P, T, _, _ = marching_cubes(V, 0., spacing=(h, h, h)); P = P + A(lo, float); T = T.astype(np.int64)
    g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); m = P[T].mean(1); s = gradient(f, m[::max(1, len(m) // 2000)], e); T = T if (g[::max(1, len(m) // 2000)] * s).sum() > 0 else T[:, [0, 2, 1]]
    P = anlegen(f, P, 3, e)
    if nur is not None: w = nur(P)[T].any(1); T = T[w]; k, i = np.unique(T, return_inverse=True); P, T = P[k], i.reshape(-1, 3)
    if ziel and len(T) > ziel: P, T = fs.simplify(P.astype(np.float32), T.astype(np.int32), 1 - ziel / len(T), agg=agg); P = anlegen(f, P.astype(float), 3, e); T = T.astype(np.int64)
    N = einheit(gradient(f, P, e)); a = P[T]; g = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); T = T[np.linalg.norm(g, axis=1) > 1e-10]
    return Netz().dazu(P, T, mat, N)


def auf(f, P, richtung=None, n=12):
    """Punkte auf die Oberfläche werfen: entlang einer Richtung (oder senkrecht)."""
    P = A(P, float).copy()
    if richtung is None: return anlegen(f, P, 6)
    r = einheit(A(richtung, float))
    for _ in range(n * 6): P += r * np.maximum(f(P[:, 0], P[:, 1], P[:, 2]), 0)[:, None] * .9
    return P
