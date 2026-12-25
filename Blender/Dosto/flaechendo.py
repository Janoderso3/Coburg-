"""Flächen der Doppelstockwagen: Seitenwand mit Dachschräge über (x, z), Dachmitte über (x, y) und der Kopf des Steuerwagens.

Kopf: waagerechte Schnitte. In der Höhe z läuft die Front mit leichtem Rücksprung (SAG) nach außen und geht über eine Viertelellipse
(Halbachsen a, b) in die Seitenwand über; daraus x = kopf_x(y, z). Seiten- und Draufsicht lösen diese Gleichung nach y bzw. z."""
import math
import os
import sys
import numpy as np
from shapely.geometry import Polygon

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in ("BR1440", "BR612", "DesiroHC", "BR193", "Gueterwagen", "Dosto"):
    _q = os.path.join(os.path.dirname(HIER), _p)
    if _q not in sys.path: sys.path.insert(0, _q)
import bau          # noqa: E402
import massedo as MA          # noqa: E402
from form612 import pchip          # noqa: E402
from flaechen612 import Haut, laibung, glatt          # noqa: E402,F401


# ===================================================================== Querschnitt mit weichen Kanten
def _profil():
    """Halber Querschnitt y >= 0 von der Wannenunterkante bis zur Dachmitte: (y, z, Normale)."""
    zb = np.linspace(MA.Z_BOGEN, MA.Z_ROT, 40); bogen = np.stack([MA.halb(zb), zb], 1); u = np.linspace(1, 0, 12); kuppe = np.stack([MA.Y_FIRST * u, MA.HOCH - (MA.HOCH - MA.Z_FIRST) * u ** 2], 1)
    P = np.vstack([[(MA.Y_U, MA.Z_U), (MA.BREIT, MA.Z_KANTE)], bogen, kuppe]); voll = Polygon(np.vstack([P, (P * [-1, 1])[::-1]])).buffer(0); r = .10; g = voll.buffer(-r, join_style=1, quad_segs=48).buffer(r, quad_segs=48)
    c = np.asarray(g.exterior.coords)[:-1]; c = c[c[:, 0] > 1e-6]; w = np.arctan2(c[:, 0], -(c[:, 1] - 2.4)); c = c[np.argsort(w)]; c = np.vstack([c, [0.0, MA.HOCH]]); c = c[c[:, 1] > MA.Z_U + 1e-5]; c = c[np.concatenate([[True], np.linalg.norm(np.diff(c, axis=0), axis=1) > 1e-5])]
    d = np.diff(c, axis=0); n = np.stack([d[:, 1], -d[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); m = np.vstack([n[:1], n]) + np.vstack([n, n[-1:]]); m[-1] = [0, 1]; return c[:, 0], c[:, 1], m / np.linalg.norm(m, axis=1, keepdims=True)


PY, PZ, PN = _profil()
Z_T = 4.585                               # Grenze zwischen Seite (x, z) und Dachmitte (x, y), in der Rundung
Y_T = float(np.interp(Z_T, PZ, PY)); Z_UU = float(PZ[0]); Y_UU = float(PY[0])


_ob = PZ >= MA.Z_BOGEN + .002


def breite(z): return np.interp(np.asarray(z, float), PZ, PY)
def dach_z(y): return np.interp(np.abs(np.asarray(y, float)), PY[_ob][::-1], PZ[_ob][::-1])          # Höhe der Dachlinie über y
def _dach_n(y, k): return np.interp(np.abs(np.asarray(y, float)), PY[_ob][::-1], PN[_ob][::-1, k])


class _Flaeche:
    def place(self, a, b, off=0.0): off = np.asarray(off, float); return self.surface(a, b) + self.normal(a, b) * (off[..., None] if off.ndim else off)


class Seite(_Flaeche):
    """Seitenwand mit Wölbung, Dachschräge und Wannenkante über (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * breite(z), z], -1)

    def normal(self, x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); n = np.stack([np.interp(z, PZ, PN[:, 0]), np.interp(z, PZ, PN[:, 1])], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return np.stack([np.zeros_like(z), self.side * n[..., 0], n[..., 1]], -1)


class Oben(_Flaeche):
    """Flache Dachmitte über (x, y)."""

    def surface(self, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return np.stack([x, y, dach_z(y)], -1)

    def normal(self, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); n = np.stack([np.zeros_like(y), np.sign(y) * _dach_n(y, 0), _dach_n(y, 1)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Ebene(_Flaeche):
    """Ebene durch o mit den Richtungen u, v; Normale u x v."""

    def __init__(self, o, u, v): self.o, self.u, self.v = (np.asarray(q, float) for q in (o, u, v)); self.n = np.cross(self.u, self.v); self.n /= np.linalg.norm(self.n)

    def surface(self, a, b): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return self.o + a[..., None] * self.u + b[..., None] * self.v

    def normal(self, a, b): return np.broadcast_to(self.n, np.broadcast_shapes(np.shape(a), np.shape(b)) + (3,)).copy()


class Spiegel(_Flaeche):
    """Fläche f an der Ebene y = 0 gespiegelt."""

    def __init__(self, f): self.f = f

    def surface(self, a, b): return self.f.surface(a, b) * [1, -1, 1]

    def normal(self, a, b): return self.f.normal(a, b) * [1, -1, 1]


# ===================================================================== Kopf
def _bug():
    P = np.array(MA.BUG); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = np.linspace(0, t[-1], 1500); x, z = pchip(t, P[:, 0])(s), pchip(t, P[:, 1])(s); return z[::-1], x[::-1]


BZ, BX = _bug()
bug = lambda z: np.interp(z, BZ, BX)
sag, _ra, rb = pchip(MA.BUG_Z, MA.SAG), pchip(MA.RUND_Z, MA.RUND_A), pchip(MA.RUND_Z, MA.RUND_B)
ra = lambda z: np.minimum(_ra(z), np.maximum(bug(z) - MA.X_K, .02))


def kopf_x(y, z):
    """Tiefe der Kopffläche; außerhalb der halben Breite linear nach hinten fortgesetzt."""
    y = np.abs(np.asarray(y, float)); z = np.asarray(z, float); h = breite(z); b = np.minimum(rb(z), h * .9999); y0 = h - b; s = sag(z); q = np.clip((y - y0) / np.maximum(b, 1e-6), 0, 1); m = np.minimum(y, h); a = np.maximum(ra(z) - s * (h * h - y0 * y0) / .64, .02)
    return bug(z) - s * m * m / .64 - a * (1 - np.sqrt(np.maximum(1 - q * q, 0))) - np.maximum(y - h, 0) * 40


def kopf_normale(P):
    """Einheitsnormale der Kopffläche (Rohr und Kopf) aus der Differenz benachbarter Schnitte."""
    P = np.asarray(P, float); x, y, z = P[..., 0], P[..., 1], P[..., 2]; h = 2e-3; ya = np.abs(y); s = np.where(y < 0, -1.0, 1.0); g = lambda yy, zz: _abstand(x, yy, zz); f0 = lambda e: _abstand(x + e, ya, z)
    n = np.stack([f0(h) - f0(-h), s * (g(ya + h, z) - g(ya - h, z)), g(ya, z + h) - g(ya, np.maximum(z - h, .1))], -1); n[..., 1] = np.where(ya < 1e-6, 0, n[..., 1]); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def _abstand(x, y, z):
    """Glatte Schranke: 0 auf der Haut, außen > 0. Im Bereich der Ellipse als Ellipsenradius, vorn als Abstand zur Front."""
    h = breite(np.minimum(z, MA.HOCH)); b = np.minimum(rb(z), h * .9999); y0 = h - b; s = sag(z); a = np.maximum(ra(z) - s * (h * h - y0 * y0) / .64, .02); u = (x - (bug(z) - s * np.minimum(y, h) ** 2 / .64 - a)) / a; q = (y - y0) / np.maximum(b, 1e-6); ue, qe = np.maximum(u, 0), np.maximum(q, 0); over = np.maximum(z - MA.HOCH, 0) * 60
    return np.where((u > 0) | (q > 0), np.sqrt(ue * ue + qe * qe), np.maximum(u, q)) - 1 + over


class KopfVorn(_Flaeche):
    """Kopffläche in der Frontansicht (y, z)."""

    def surface(self, y, z): y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([kopf_x(y, z), y, z], -1)

    def normal(self, y, z): return kopf_normale(self.surface(np.atleast_1d(y), np.atleast_1d(z)))


def kopf_y(x, z):
    """Halbe Breite des Kopfs bei x in der Höhe z."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); lo, hi = np.zeros_like(x), breite(z)
    for _ in range(46): m = (lo + hi) / 2; g = kopf_x(m, z) >= x; lo, hi = np.where(g, m, lo), np.where(g, hi, m)
    return lo


class KopfSeite(_Flaeche):
    """Kopffläche in der Seitenansicht (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * kopf_y(x, z), z], -1)

    def normal(self, x, z): return kopf_normale(self.surface(np.atleast_1d(x), np.atleast_1d(z)))


def kopf_z(x, y):
    """Höhe der Kopffläche über (x, y) im oberen Teil."""
    x, y = np.broadcast_arrays(np.asarray(x, float), np.abs(np.asarray(y, float))); lo, hi = np.full(x.shape, 1.7), dach_z(y)
    for _ in range(46): m = (lo + hi) / 2; g = kopf_x(y, m) >= x; lo, hi = np.where(g, m, lo), np.where(g, hi, m)
    return lo


class KopfOben(_Flaeche):
    """Kopffläche in der Draufsicht (x, y)."""

    def surface(self, x, y): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return np.stack([x, y, kopf_z(x, y)], -1)

    def normal(self, x, y): return kopf_normale(self.surface(np.atleast_1d(x), np.atleast_1d(y)))


def gitter(G, richtung):
    """Dreiecksnetz aus einem Punktfeld (a, b, 3), Umlaufsinn nach richtung(Mitten)."""
    a, b = G.shape[:2]; V = G.reshape(-1, 3); I = np.arange(a * b).reshape(a, b); p, q, r, s = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); k = np.linalg.norm(V[p] - V[r], axis=1) <= np.linalg.norm(V[q] - V[s], axis=1)
    T = np.concatenate([np.stack([p, q, r], 1)[k], np.stack([p, r, s], 1)[k], np.stack([p, q, s], 1)[~k], np.stack([q, r, s], 1)[~k]]); P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); T = T[np.linalg.norm(n, axis=1) > 1e-9]; P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); um = np.einsum("ij,ij->i", n, richtung(P.mean(1))) < 0; T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())


def kopfnetz(z0=.94):
    """Grundnetz des Kopfs von X_K bis zur Front, beide Seiten in einem Feld."""
    zs = np.unique(np.concatenate([np.linspace(z0, 1.62, 9), np.linspace(1.62, 3.10, 25), np.linspace(3.10, 4.02, 14), PZ[(PZ > 4.02) & (PZ < 4.11)][::12], np.linspace(4.12, 4.52, 9), PZ[(PZ > 4.53) & (PZ < 4.625)][::12], [4.612, 4.622, 4.628, 4.631]])); zs = zs[np.concatenate([[True], np.diff(zs) > .0025])]; zs[-1] = MA.HOCH; R = []
    for z in zs:
        h = float(breite(z)); b = min(float(rb(z)), h * .9999); y0 = h - b; t = np.linspace(0, math.pi / 2, 19); y = np.concatenate([np.linspace(0, y0, 10)[:-1], y0 + b * np.sin(t)]); y[-1] = h; x = kopf_x(y, z); xe = x[-1]; f = np.linspace(0, 1, 9)[1:]; x = np.concatenate([x, xe + (MA.X_K - xe) * f]); y = np.concatenate([y, np.full(8, h)]); L = np.stack([x, y, np.full_like(x, z)], 1); R.append(np.vstack([(L * [1, -1, 1])[:0:-1], L]))
    return gitter(np.array(R), kopf_normale)


if __name__ == "__main__":
    print("Profil", len(PY), "Y_T", Y_T, "Z_UU", Z_UU, Y_UU); H = kopfnetz(); V = np.array(H.V); print("Kopf", len(V), len(H.T), V.min(0), V.max(0))
