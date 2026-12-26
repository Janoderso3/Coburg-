"""Flächen des ICE T: Wagenrohr (Seitenwand, Dach, Unterflurwanne) und Kopf auf der Rechenform form411.

Seite über (x, z), Dach und Wanne über (x, Bogenlänge); im Endwagen folgt die Seitenwand bis s = 5,1 m dem Kopfauslauf."""
import math
import os
import sys
import numpy as np
import shapely

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HIER), n) for n in ("BR1440", "BR612", "DesiroHC", "Dosto")):
    if _p not in sys.path: sys.path.append(_p)
if HIER not in sys.path: sys.path.insert(0, HIER)
import bau
import form411 as FO
import masse411 as MA
from flaechen612 import Haut, laibung, glatt
from wagen import region, rand_innen

XN = MA.X_N
W = FO.W
S_ROHR = 5.10                                          # ab hier volles Rohr
_SS, _ZZ = np.linspace(3.90, S_ROHR, 25), np.linspace(0.95, 3.56, 131)
_TAB = FO.y_seite(_SS[:, None], _ZZ[None]); _TAB[-1] = W(_ZZ)


def y_wand(s, z, end):
    """Halbe Breite der Seitenwand; im Endwagen vorn mit dem Auslauf der Kopfform."""
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float)); y = np.array(W(z))
    if end:
        m = s < _SS[-1]
        if m.any():
            a = np.clip((s[m] - _SS[0]) / (_SS[1] - _SS[0]), 0, len(_SS) - 1.001); b = np.clip((z[m] - _ZZ[0]) / (_ZZ[1] - _ZZ[0]), 0, len(_ZZ) - 1.001); i, j = a.astype(int), b.astype(int); u, v = a - i, b - j
            y[m] = _TAB[i, j] * (1 - u) * (1 - v) + _TAB[i + 1, j] * u * (1 - v) + _TAB[i, j + 1] * (1 - u) * v + _TAB[i + 1, j + 1] * u * v
    return y


class _Basis:
    def place(self, a, b, off=0.0):
        off = np.asarray(off, float); return self.surface(a, b) + self.normal(a, b) * (off[..., None] if off.ndim else off)


class Seite(_Basis):
    """Seitenwand über (x, z)."""

    def __init__(self, side, end=False): self.side, self.end = side, end

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * y_wand(XN - x, z, self.end), z], -1)

    def normal(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); h = 6e-3; dz = (y_wand(XN - x, z + h, self.end) - y_wand(XN - x, z - h, self.end)) / (2 * h); k = 0.03; dx = (y_wand(XN - x - k, z, self.end) - y_wand(XN - x + k, z, self.end)) / (2 * k) if self.end else np.zeros_like(dz)
        n = np.stack([-dx, np.full(dz.shape, float(self.side)), -dz], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


U_NAHT = float(FO.u_von_z(MA.Z_NAHT))
C_DACH = FO.U_GES - U_NAHT                             # Bogenlänge Dachnaht bis Dachmitte


class Dach(_Basis):
    """Dach über (x, c), c = Bogenlänge ab Dachmitte, c > 0 links."""

    def surface(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); y, z = FO.kontur_u(FO.U_GES - np.abs(c)); return np.stack([x, np.sign(c) * y, z], -1)

    def normal(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); h = 6e-3; a = np.abs(c); y1, z1 = FO.kontur_u(FO.U_GES - a - h); y0, z0 = FO.kontur_u(FO.U_GES - np.maximum(a - h, 0)); y0 = np.where(a < h, -FO.kontur_u(FO.U_GES - np.maximum(h - a, 0))[0], y0); z0 = np.where(a < h, FO.kontur_u(FO.U_GES - np.maximum(h - a, 0))[1], z0)
        n = np.stack([np.zeros(a.shape), np.where(c < 0, -1.0, 1.0) * (z0 - z1), y1 - y0], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Wanne(_Basis):
    """Unterflurwanne über (x, u), u = Bogenlänge ab Unterseite Mitte, u > 0 links."""

    def surface(self, x, u):
        x, u = np.broadcast_arrays(np.asarray(x, float), np.asarray(u, float)); y, z = FO.kontur_u(np.abs(u)); return np.stack([x, np.sign(u) * y, z], -1)

    def normal(self, x, u):
        x, u = np.broadcast_arrays(np.asarray(x, float), np.asarray(u, float)); h = 6e-3; a = np.abs(u); y1, z1 = FO.kontur_u(a + h); y0, z0 = FO.kontur_u(np.maximum(a - h, 0)); y0 = np.where(a < h, -FO.kontur_u(np.maximum(h - a, 0))[0], y0); z0 = np.where(a < h, FO.kontur_u(np.maximum(h - a, 0))[1], z0)
        n = np.stack([np.zeros(a.shape), np.where(u < 0, -1.0, 1.0) * (z1 - z0), -(y1 - y0)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


def u_z(z): return float(FO.u_von_z(z))


def halbprofil(z0=MA.Z_UK, z1=None, n=60, innen=0.0):
    """Umriss (y, z) des Kastens von z0 bis zur Dachmitte, um innen nach innen versetzt."""
    u = np.linspace(u_z(z0), FO.U_GES if z1 is None else u_z(z1), n); y, z = FO.kontur_u(u)
    if innen: N = Wanne().normal(0 * u, np.maximum(u, 1e-6)); y = np.maximum(y - innen * N[:, 1], 0); z = z - innen * N[:, 2]
    if z1 is None: y[-1] = 0.0
    return np.stack([y, z], 1)


# ===================================================================== Kopf
def n_kopf(P):
    """Flächennormale der Kopfform an Punkten P (N, 3) in Wagenkoordinaten."""
    P = np.asarray(P, float); q = P.reshape(-1, 3); s, y, z = XN - q[:, 0], q[:, 1], q[:, 2]; th = np.arctan2(z - FO.ZC, np.abs(y)); r = np.hypot(y, z - FO.ZC); R = FO.radius(th); ph = FO.winkel(r, th); n = np.zeros(q.shape); h = 3e-3
    k = (r < R * 0.9995) & (ph > 0.02)          # Kopf: aus den Ableitungen der Fläche in Polarwinkeln
    if k.any():
        a, b = ph[k], th[k]; pt = lambda p, t: _polar(p, t); d1 = pt(np.minimum(a + h, np.pi / 2), b) - pt(a - h, b); d2 = pt(a, b + h) - pt(a, b - h); m = np.cross(d1, d2); m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-15); m *= np.sign(np.einsum("ij,ij->i", m, np.stack([np.cos(a), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], 1)))[:, None]; m[:, 1] *= np.where(y[k] < 0, -1, 1); n[k] = m
    t = ph <= 0.02; n[t] = [1.0, 0, 0]; e = ~(k | t)
    if e.any(): u = FO.u_von_z(z[e]); g = Wanne().normal(0 * u, u); g[:, 1] = np.abs(g[:, 1]) * np.where(y[e] < 0, -1, 1); n[e] = g
    return n.reshape(P.shape)


def _polar(p, t):
    """Punkt in Wagenkoordinaten; t über +-90° hinaus wird gespiegelt."""
    a = np.where(t > np.pi / 2, np.pi - t, np.where(t < -np.pi / 2, -np.pi - t, t)); q = FO.punkt(p, a); q[..., 0] = XN - q[..., 0]; q[..., 1] = np.where(np.abs(t) > np.pi / 2, -q[..., 1], q[..., 1]); return q


class _Karte(_Basis):
    def normal(self, a, b): return n_kopf(self.surface(np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float))))

    def place(self, a, b, off=0.0):
        P = self.surface(a, b); off = np.asarray(off, float); return P + n_kopf(P) * (off[..., None] if off.ndim else off)


class KopfVorn(_Karte):
    """Kopffläche in der Vorderansicht (y, z)."""

    def surface(self, y, z): y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([XN - FO.s_vorn(y, z), y, z], -1)


class KopfSeite(_Karte):
    """Kopffläche in der Seitenansicht (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * FO.y_seite(XN - x, z), z], -1)


def flaeche(mb, surf, geom, mat, ga, gb, off=0.0, uvmap=None, innen=False):
    """Fläche geom (Kartenraum) auf eine Kopfkarte legen."""
    if geom is None or geom.is_empty: return
    uv, tris = bau.tessellate(geom, ga, gb)
    if len(tris) == 0: return
    P = surf.surface(uv[:, 0], uv[:, 1]); N = n_kopf(P) if isinstance(surf, _Karte) else surf.normal(uv[:, 0], uv[:, 1]); Q = P + N * off; N = -N if innen else N; mb.add(Q, tris.tolist(), mat, normals=N, uvs=uvmap(uv) if uvmap else None, flip_to=N)


PHI = np.radians(np.concatenate([[0, 1.2, 2.5, 4, 6], np.linspace(8, 90, 42)]))
THETA = np.radians(np.linspace(-90, 90, 81))


def kopfnetz():
    """Grundnetz des Kopfes: Polarnetz bis zum Rand, dann Rohr bis s = 5,10 m; beide Seiten."""
    G = FO.punkt(PHI[:, None], THETA[None]); T = []; u = FO.radius(THETA)
    for f in np.linspace(0, 1, 10)[1:]: K = G[-1].copy(); K[:, 0] += (S_ROHR - K[:, 0]) * f; T.append(K)
    G = np.concatenate([G, np.array(T)]); G = np.concatenate([(G * [1, -1, 1])[:, :0:-1][:, ::1], G], 1); G[..., 0] = XN - G[..., 0]; return gitter(G)


def gitter(G):
    """Punktfeld (a, b, 3) in Dreiecke zerlegen; entartete fallen weg, Umlaufsinn nach außen."""
    a, b = G.shape[:2]; V = G.reshape(-1, 3); I = np.arange(a * b).reshape(a, b); p, q, r, s = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); k = np.linalg.norm(V[p] - V[r], axis=1) <= np.linalg.norm(V[q] - V[s], axis=1)
    T = np.concatenate([np.stack([p, q, np.where(k, r, s)], 1), np.stack([np.where(k, p, q), r, s], 1)]); P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); T = T[np.linalg.norm(n, axis=1) > 1e-8]; P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); um = np.einsum("ij,ij->i", n, n_kopf(P.mean(1))) < 0; T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())


def stufe(mb, S, g, tiefe, mat, A, G, off0=0.0, aussen=False):
    """Wände längs der Ränder von g von der Lage off0 um tiefe nach innen, Normalen in g hinein (aussen=True: heraus). Geteilt wird an denselben
    Gitterlinien A, G wie die Flächen daneben, damit die Kanten auf der gewölbten Wand genau passen; sonst schiene nachts Innenlicht durch die Spalte."""
    for p in bau.as_polys(g):
        p = shapely.geometry.polygon.orient(p, 1.0)
        for ring in [p.exterior, *p.interiors]:
            r = np.asarray(ring.coords); c = []
            for a, b in zip(r[:-1], r[1:]):
                t = [0.0]
                for k, L in ((0, A), (1, G)):
                    if len(L) and abs(b[k] - a[k]) > 1e-7: q = (np.asarray(L) - a[k]) / (b[k] - a[k]); t += q[(q > 1e-5) & (q < 1 - 1e-5)].tolist()
                c += [a + (b - a) * q for q in sorted(t)]
            c = np.array(c); n = len(c)
            if n < 3: continue
            j = (np.arange(n) + 1) % n; d = c[j] - c; m = (c + c[j]) / 2; q = m + np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9) * 1e-3; w = (S.surface(q[:, 0], q[:, 1]) - S.surface(m[:, 0], m[:, 1])) * (-1.0 if aussen else 1.0); P = S.place(c[:, 0], c[:, 1], off0); Q = S.place(c[:, 0], c[:, 1], off0 - tiefe)
            for i in range(n): mb.add(np.array([P[i], P[j[i]], Q[j[i]], Q[i]]), [(0, 1, 2, 3)], mat, flip_to=np.tile(w[i], (4, 1)))
