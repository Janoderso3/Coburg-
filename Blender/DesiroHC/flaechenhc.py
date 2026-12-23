"""Flächen des Desiro HC: Wagenrohr (Seite, Hochdach) und Bug.

Bug aus drei Teilen, die an der Wangenkante zusammenstoßen:
  Front   |y| < kante(z):  xd = bug(z) + Eckbogen + Rücksprung der schwarzen Maske          (Funktion von y, z)
  Wange   |y| > kante(z):  waagerechter Schnitt = Viertelellipse von der Kante bis zur Seitenwand (Funktion von xd, z)
  Haube   Dachkappe zwischen den roten Wangen: z = T(xd) - D(xd) * g(|y| / Kante)             (Funktion von xd, y)
Kurven aus der Seitenzeichnung, halbe Breiten aus dem Frontfoto, Rundungstiefe aus zwei Fotos ausgeglichen (README).
"""
import os
import sys
import numpy as np
import shapely
from shapely.geometry import Polygon

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HIER), "BR1440"), os.path.join(os.path.dirname(HIER), "BR612"), HIER):
    if _p not in sys.path: sys.path.insert(0, _p)
import bau
import massehc as MA
from form612 import pchip
from flaechen612 import Haut, laibung, glatt

XV = MA.X_V
wand = pchip(MA.WAND_Z, MA.WAND_Y)


# ===================================================================== Wagenrohr
class Seite:
    """Seitenwand einschließlich Dachschulter über (x, z), z bis 4,084 m."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x = np.asarray(x, float); z = np.asarray(z, float); return np.stack([x, self.side * wand(z), z], -1)

    def normal(self, x, z):
        z = np.asarray(z, float); h = 1e-3; d = (wand(z + h) - wand(z - h)) / (2 * h); n = np.stack([np.zeros_like(z), np.full_like(z, self.side), -d], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


def _hoch():
    """Hochdach als dichte Punktfolge von der Schulter (c = c_max) zur Mitte (c = 0)."""
    y = np.array(MA.HOCH_Y); z = np.array(MA.HOCH_Z); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))]); t = np.linspace(0, s[-1], 240); fy, fz = pchip(s, y), pchip(s, z); P = np.stack([fy(t), fz(t)], 1)
    P[:, 1] = np.minimum(P[:, 1], MA.HOCH_Z[-1]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); return P[:, 0], P[:, 1], d[-1] - d


HY, HZ, HC = _hoch()
C_HOCH = float(HC[0])


class Hochdach:
    """Erhöhtes Dach des Doppelstockwagens über (x, c), c = Bogenlänge ab Dachmitte, c > 0 links."""

    def surface(self, x, c):
        x = np.asarray(x, float); c = np.asarray(c, float); a = np.abs(c); return np.stack([x, np.sign(c) * np.interp(a, HC[::-1], HY[::-1]), np.interp(a, HC[::-1], HZ[::-1])], -1)

    def normal(self, x, c):
        c = np.asarray(c, float); h = 4e-3; a = np.clip(np.abs(c), h, C_HOCH - h); y = np.interp(a + h, HC[::-1], HY[::-1]) - np.interp(a - h, HC[::-1], HY[::-1]); z = np.interp(a + h, HC[::-1], HZ[::-1]) - np.interp(a - h, HC[::-1], HZ[::-1])
        n = np.stack([np.zeros_like(a), np.sign(c) * -z, y], -1); n[np.abs(c) < h] = [0, 0, 1]; return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def place(self, x, c, off=0.0):
        off = np.asarray(off, float); return self.surface(x, c) + self.normal(x, c) * (off[..., None] if off.ndim else off)


def halbprofil(hoch=False, z0=0.55, n=60):
    """Umriss (y, z) von unten bis zur Schulter bzw. Dachmitte."""
    z = np.linspace(z0, MA.Z_SCHULTER, n); p = np.stack([wand(z), z], 1); return np.vstack([p, np.stack([HY[1:], HZ[1:]], 1)[::8], [[0.0, HZ[-1]]]]) if hoch else p


# ===================================================================== Bug
bug = pchip(MA.BUG_Z, MA.BUG_X)
kante = pchip(MA.KANTE_Z, MA.KANTE_Y)
wange_r = pchip(MA.WANGE_Z, MA.WANGE_R)
W = pchip(MA.WAND_Z + [4.150, 4.230, 4.280], MA.WAND_Y + [1.008, 0.966, 0.945])
first = pchip(MA.FIRST_X, MA.FIRST_Z)
_ht, _hd, _hg = pchip(MA.HAUBE_X, MA.HAUBE_T), pchip(MA.HAUBE_X, MA.HAUBE_D), pchip(MA.HAUBE_U, MA.HAUBE_G)
Y0 = MA.WANGE_Y0
RUECK = pchip([1.90, 2.05, 2.30, 3.50, 3.90, 4.10], [0.0, 0.004, 0.008, 0.012, 0.018, 0.028])


def _k(z): t = np.clip((np.asarray(z, float) - 2.0) / 0.3, 0, 1); return t * t * (3 - 2 * t)


def _e(z): q = np.clip((kante(z) - Y0) / (W(z) - Y0), 0, 0.999); return wange_r(z) * (1 - np.sqrt(1 - q * q))


def xd_front(y, z):
    """Tiefe der Frontfläche (rotes Stoßfängerfeld, schwarze Maske) hinter der Kastenvorderkante."""
    y = np.abs(np.asarray(y, float)); z = np.asarray(z, float); q = np.clip((y - Y0) / (W(z) - Y0), 0, 0.999); return bug(z) + (1 - _k(z)) * wange_r(z) * (1 - np.sqrt(1 - q * q)) + np.where(z > 1.9, RUECK(np.maximum(z, 1.9)), 0)


def xd_wange(y, z):
    y = np.abs(np.asarray(y, float)); z = np.asarray(z, float); q = np.clip((y - Y0) / (W(z) - Y0), 0, 1); return bug(z) + wange_r(z) * (1 - np.sqrt(1 - q * q)) - _k(z) * _e(z)


def y_wange(xd, z):
    xd = np.asarray(xd, float); z = np.asarray(z, float); r = wange_r(z); a = np.clip((r - (xd - bug(z) + _k(z) * _e(z))) / r, 0, 1); return Y0 + (W(z) - Y0) * np.sqrt(1 - a * a)


def z_haube(xd, y):
    xd = np.asarray(xd, float); y = np.abs(np.asarray(y, float)); t = np.clip((xd - 1.741) / 0.66, 0, 1); f = 0.028 * (1 - t * t * (3 - 2 * t)); return _ht(xd - f) - _hd(np.maximum(xd - f, 1.741)) * _hg(np.clip(y / y_kante_dach(xd), 0, 1))


def y_kante_dach(xd): return np.interp(xd, [1.741, 1.83, 3.10, 3.25, 3.905], [0.9442, 0.945, 0.955, 0.965, 1.058])


def n_front(P):
    P = np.asarray(P, float); y, z = P[..., 1], P[..., 2]; h = 2e-3; n = np.stack([np.ones_like(y), (xd_front(y + h, z) - xd_front(y - h, z)) / (2 * h), (xd_front(y, z + h) - xd_front(y, z - h)) / (2 * h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def n_haube(P):
    P = np.asarray(P, float); xd, y = XV - P[..., 0], P[..., 1]; h = 3e-3; n = np.stack([(z_haube(xd + h, y) - z_haube(xd - h, y)) / (2 * h), -(z_haube(xd, y + h) - z_haube(xd, y - h)) / (2 * h), np.ones_like(y)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _psi(x, ya, z):
    r = wange_r(z); a = np.clip((r - (XV - x - bug(z) + _k(z) * _e(z))) / r, 0, None); q = (ya - Y0) / (W(z) - Y0); return a * a + q * np.abs(q)


def n_wange(P):
    P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]; s = np.where(y < 0, -1.0, 1.0); ya = np.abs(y); h = 1.5e-3
    n = np.stack([_psi(x + h, ya, z) - _psi(x - h, ya, z), s * (_psi(x, ya + h, z) - _psi(x, ya - h, z)), _psi(x, ya, z + h) - _psi(x, ya, z - h)], -1); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


class KopfVorn:
    """Bugfläche in der Frontansicht (y, z): Front bis zur Wangenkante, außen die Wange."""

    def surface(self, y, z):
        y = np.asarray(y, float); z = np.asarray(z, float); return np.stack([XV - np.where(np.abs(y) <= kante(z), xd_front(y, z), xd_wange(y, z)), y, z], -1)

    def normal(self, y, z):
        y = np.atleast_1d(np.asarray(y, float)); z = np.atleast_1d(np.asarray(z, float)); P = self.surface(y, z); return np.where((np.abs(y) <= kante(z))[..., None], n_front(P), n_wange(P))

    def place(self, y, z, off=0.0):
        off = np.asarray(off, float); return self.surface(y, z) + self.normal(y, z) * (off[..., None] if off.ndim else off)


class KopfSeite:
    """Wange und Kopfseite in der Seitenansicht (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x = np.asarray(x, float); z = np.asarray(z, float); return np.stack([x, self.side * y_wange(XV - x, z), z], -1)

    def normal(self, x, z): return n_wange(self.surface(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(z, float))))

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


class KopfOben:
    """Haube in der Draufsicht (x, y)."""

    def surface(self, x, y):
        x = np.asarray(x, float); y = np.asarray(y, float); return np.stack([x, y, z_haube(XV - x, y)], -1)

    def normal(self, x, y): return n_haube(self.surface(np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))))

    def place(self, x, y, off=0.0):
        off = np.asarray(off, float); return self.surface(x, y) + self.normal(x, y) * (off[..., None] if off.ndim else off)


def _gitter(G, richtung):
    """Dreiecksnetz aus einem Punktfeld (a, b, 3); entartete Dreiecke fallen weg; richtung = Funktion Normale."""
    a, b = G.shape[:2]; V = G.reshape(-1, 3); I = np.arange(a * b).reshape(a, b); T = []
    for i in range(a - 1):
        for j in range(b - 1):
            p, q, r, s = I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]; T += [(p, q, r), (p, r, s)] if np.linalg.norm(V[p] - V[r]) <= np.linalg.norm(V[q] - V[s]) else [(p, q, s), (q, r, s)]
    T = np.array(T); P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); T = T[np.linalg.norm(n, axis=1) > 1e-10]; P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); um = np.einsum("ij,ij->i", n, richtung(P.mean(1))) < 0; T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())


ZR = np.unique(np.concatenate([np.linspace(0.44, 1.34, 13), np.linspace(1.34, 2.10, 14), np.linspace(2.10, 3.30, 18), np.linspace(3.30, 4.10, 20)]))


def netz_front():
    y = np.sign(np.linspace(-1, 1, 25)) * np.abs(np.linspace(-1, 1, 25)) ** 0.85; G = np.array([[(XV - xd_front(t * kante(z), z), t * kante(z), z) for t in y] for z in ZR]); return _gitter(G, n_front)


def _erste_schraege():
    """Vorderer und hinterer Ast der Dachkante der Wange: xd als Funktion von z."""
    x = np.array(MA.FIRST_X); z = np.array(MA.FIRST_Z); k = int(np.argmax(z)); xs = np.linspace(x[0], x[k], 80); xr = np.linspace(x[k], x[-1], 80); zv, zr = first(xs), first(xr); return (zv, xs), (zr[::-1], xr[::-1])


def netz_wange(side):
    V, H = _erste_schraege(); zo = np.array([4.084, 4.092, 4.100, 4.112, 4.126, 4.142, 4.158, 4.174, 4.190, 4.205, 4.217, 4.2285]); rows = np.concatenate([ZR[ZR < 4.08], zo]); G = []
    for z in rows:
        r = float(wange_r(z)); f = float(bug(z)); e = float(_e(z)); k = float(_k(z)); xa = f + (1 - k) * e; xb = MA.X_KOPF
        if z > 4.100: xa = float(np.interp(z, *V))
        if z > 4.084: xb = float(np.interp(z, H[0], H[1]))
        x1 = min(f - k * e + r, xb - 0.12 * (xb - xa)); a0 = np.arccos(np.clip((r - (xa - f + k * e)) / r, -1, 1)); a1 = np.arccos(np.clip((r - (x1 - f + k * e)) / r, -1, 1)); th = a0 + (a1 - a0) * np.linspace(0, 1, 19); xs = np.concatenate([f - k * e + r * (1 - np.cos(th)), np.linspace(x1, xb, 8)[1:]]); xs[0] = xa
        ys = y_wange(xs, np.full_like(xs, z)); G.append(np.stack([XV - xs, side * ys, np.full_like(xs, z)], 1))
    return _gitter(np.array(G), n_wange)


def netz_haube():
    xs = np.concatenate([np.linspace(1.769, 2.4, 16), np.linspace(2.4, MA.X_HAUBE, 10)[1:]]); u = np.sign(np.linspace(-1, 1, 41)) * (1 - (1 - np.abs(np.linspace(-1, 1, 41))) ** 1.25); G = np.array([[(XV - x, t * float(y_kante_dach(x)), float(z_haube(x, t * y_kante_dach(x)))) for t in u] for x in xs]); return _gitter(G, n_haube)


def kantenlinie(side, z0=1.30, n=60):
    """Raumkurve der Wangenkante (Wulst) von unten bis zum hinteren Ende auf dem Dach."""
    z = np.linspace(z0, 4.10, n); f = bug(z) + (1 - _k(z)) * _e(z); P = np.stack([XV - f, side * kante(z), z], 1); xs = np.linspace(1.76, 3.90, 40); zz = first(xs); return np.vstack([P, np.stack([XV - xs, side * y_wange(xs, zz), zz], 1)])
