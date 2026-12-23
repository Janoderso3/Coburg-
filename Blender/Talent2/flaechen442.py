"""Flächen des Talent 2: Wagenrohr (Seitenwand als 6-m-Bogen, flaches Dach) und Kopf als Dreiecksnetz auf der Rechenform form442.

Die Kopfform liefert eine Funktion F(s, y, z); daraus entstehen drei Kartenflächen (Vorder-, Seiten- und Draufsicht) für Scheiben,
Leuchten und Kleinteile sowie das Grundnetz, das entlang der im Foto gemessenen Umrisse in Zonen zerschnitten wird."""
import math
import os
import sys
import numpy as np
import shapely
from shapely.geometry import Polygon

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HIER), n) for n in ("BR1440", "BR612", "DesiroHC")):
    if _p not in sys.path: sys.path.append(_p)
if HIER not in sys.path: sys.path.insert(0, HIER)
import bau
import form442 as FO
import masse442 as MA
from flaechen612 import Haut, laibung, glatt

FORM = FO.Form()
XV = MA.X_V
S_K = MA.S_KOPF
W = FO.W


# ===================================================================== Wagenrohr
_SS, _ZZ = np.linspace(2.70, 3.40, 29), np.linspace(0.30, 3.60, 166)
_TAB = FORM.y_seite(_SS[:, None], _ZZ[None])


def y_wand(s, z, end):
    """Halbe Breite der Seitenwand; im Endwagen mit dem Einzug zum Kopf hin (aus der Kopfform)."""
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float)); y = np.array(W(z))
    if end:
        m = s < _SS[-1]
        if m.any():
            a = np.clip((s[m] - _SS[0]) / (_SS[1] - _SS[0]), 0, len(_SS) - 1.001); b = np.clip((z[m] - _ZZ[0]) / (_ZZ[1] - _ZZ[0]), 0, len(_ZZ) - 1.001); i, j = a.astype(int), b.astype(int); u, v = a - i, b - j
            y[m] = _TAB[i, j] * (1 - u) * (1 - v) + _TAB[i + 1, j] * u * (1 - v) + _TAB[i, j + 1] * (1 - u) * v + _TAB[i + 1, j + 1] * u * v
    return y


class Seite:
    """Seitenwand über (x, z) bis zur Dachkante (z = 3,575 m)."""

    def __init__(self, side, end=False): self.side, self.end = side, end

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * y_wand(XV - x, z, self.end), z], -1)

    def normal(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); h = 4e-3; dz = (y_wand(XV - x, z + h, self.end) - y_wand(XV - x, z - h, self.end)) / (2 * h); k = 0.02; dx = (y_wand(XV - x - k, z, self.end) - y_wand(XV - x + k, z, self.end)) / (2 * k) if self.end else np.zeros_like(dz)
        n = np.stack([-dx, np.full(dz.shape, float(self.side)), -dz], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


Z_ROT = 3.575                                          # Oberkante der roten Seitenwand


def _dachprofil():
    y0 = float(W(Z_ROT)); p = glatt([(y0, Z_ROT), (y0 - 0.0055, 3.592), (y0 - 0.018, 3.6035), (y0 - 0.040, 3.6075), (y0 - 0.10, 3.610), (0.60, 3.618), (0.0, 3.620)], 8); p[-1] = (0.0, 3.620); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))]); return p[:, 0], p[:, 1], d[-1] - d


DY, DZ, DC = _dachprofil()
C_DACH = float(DC[0])


class Dach:
    """Flaches Dach über (x, c), c = Bogenlänge ab Dachmitte, c > 0 links."""

    def surface(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); a = np.abs(c); return np.stack([x, np.sign(c) * np.interp(a, DC[::-1], DY[::-1]), np.interp(a, DC[::-1], DZ[::-1])], -1)

    def normal(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); h = 3e-3; a = np.clip(np.abs(c), h, C_DACH - h); y = np.interp(a + h, DC[::-1], DY[::-1]) - np.interp(a - h, DC[::-1], DY[::-1]); z = np.interp(a + h, DC[::-1], DZ[::-1]) - np.interp(a - h, DC[::-1], DZ[::-1])
        n = np.stack([np.zeros(a.shape), np.sign(c) * -z, y], -1); n[np.abs(c) < h] = [0, 0, 1]; return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def place(self, x, c, off=0.0):
        off = np.asarray(off, float); return self.surface(x, c) + self.normal(x, c) * (off[..., None] if off.ndim else off)


def halbprofil(z0=0.40, n=50):
    """Umriss (y, z) des Kastens von unten bis zur Dachmitte."""
    z = np.linspace(z0, Z_ROT, n); return np.vstack([np.stack([W(z), z], 1), np.stack([DY, DZ], 1)[1:]])


# ===================================================================== Kopf
def n_kopf(P):
    """Flächennormale der Kopfform an Punkten P (N, 3) in Wagenkoordinaten."""
    P = np.asarray(P, float); q = P.reshape(-1, 3); s, y, z = XV - q[:, 0], q[:, 1], q[:, 2]; h = 2.5e-3; F = FORM.F
    n = np.stack([F(s + h, y, z) - F(s - h, y, z), F(s, y - h, z) - F(s, y + h, z), F(s, y, z - h) - F(s, y, z + h)], -1); l = np.linalg.norm(n, axis=1, keepdims=True); n = np.where(l < 1e-12, [[1.0, 0, 0]], n / np.maximum(l, 1e-12)); return n.reshape(P.shape)


class _Karte:
    def normal(self, a, b): return n_kopf(self.surface(np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float))))

    def place(self, a, b, off=0.0):
        P = self.surface(a, b); off = np.asarray(off, float); return P + n_kopf(P) * (off[..., None] if off.ndim else off)


class KopfVorn(_Karte):
    """Kopffläche in der Vorderansicht (y, z)."""

    def surface(self, y, z):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([XV - FORM.s_vorn(np.abs(y), z), y, z], -1)


class KopfSeite(_Karte):
    """Kopffläche in der Seitenansicht (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * FORM.y_seite(XV - x, z), z], -1)


class KopfOben(_Karte):
    """Kopffläche in der Draufsicht (x, y)."""

    def surface(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return np.stack([x, y, FORM.z_oben(XV - x, np.abs(y))], -1)


def flaeche(mb, surf, geom, mat, ga, gb, off=0.0, uvmap=None, innen=False):
    """Fläche geom (Kartenraum) auf eine Kopfkarte legen; wie region(), aber mit nur einer Nullstellensuche je Punkt."""
    if geom is None or geom.is_empty: return
    uv, tris = bau.tessellate(geom, ga, gb)
    if len(tris) == 0: return
    P = surf.surface(uv[:, 0], uv[:, 1]); N = n_kopf(P) if isinstance(surf, _Karte) else surf.normal(uv[:, 0], uv[:, 1]); Q = P + N * off; N = -N if innen else N; mb.add(Q, tris.tolist(), mat, normals=N, uvs=uvmap(uv) if uvmap else None, flip_to=N)


def _suche(P0, D, hi=2.6):
    """Abstand von P0 (innen) entlang D bis zur Kopffläche; P0, D als (s, y, z)."""
    def f(m): q = P0 + D * m[..., None]; return FORM.F(q[..., 0], q[..., 1], q[..., 2])
    n = D.shape[:-1]; return FO.nullstelle(f, np.full(n, hi), np.zeros(n))


PHI = np.radians(np.concatenate([np.linspace(0, 24, 10), np.linspace(24, 52, 17)[1:], np.linspace(52, 90, 11)[1:]]))
Z_MITTE, Z_UNTEN = 2.300, 0.560


def _reihen_unten():
    """Zeilen z(phi) unter 2,3 m: laufen entlang Knick und Wulstkante, dort verdichtet."""
    d = [0.004, 0.010, 0.018, 0.030]; nphi = len(PHI); D = np.stack([-np.cos(PHI), np.sin(PHI), 0 * PHI], -1); out = []

    def auf(zf):
        z = zf(np.zeros(nphi) + 1.0)
        for _ in range(14):
            r = _suche(np.stack([np.full(nphi, S_K), 0 * z, z], -1), D); z = 0.5 * z + 0.5 * zf(r * np.sin(PHI))
        return z
    zk = auf(lambda y: np.minimum(FORM.zk(y), 1.50)); zw = auf(lambda y: np.minimum(FORM.zs(y), 2.12))
    u = np.linspace(0, 1, 12)[:-1]; out += [Z_UNTEN + (zk - 0.034 - Z_UNTEN) * t for t in u] + [zk - a for a in d[::-1]] + [zk] + [zk + a for a in d]; a0, a1 = zk + 0.034, zw - 0.034; out += [a0 + (a1 - a0) * t for t in np.linspace(0, 1, 9)]
    out += [zw - a for a in d[::-1]] + [zw] + [zw + a for a in d]; out += [zw + 0.036 + (Z_MITTE - zw - 0.036) * t for t in np.linspace(0, 1, 12)]; return np.array(out)


def kopfnetz():
    """Grundnetz des Kopfes bis zum Stoß bei s = 2,80 m, beide Seiten."""
    Zr = _reihen_unten(); nphi = len(PHI); c, s = np.cos(PHI), np.sin(PHI); G = []; D = np.tile(np.stack([-c, s, 0 * s], -1), (len(Zr), 1, 1)); O = np.stack([np.full(Zr.shape, S_K), 0 * Zr, Zr], -1); r = _suche(O, D); G.append(O + D * r[..., None])
    psi = np.radians(np.linspace(0, 90, 38)[1:]); D = np.stack([-np.outer(np.cos(psi), c), np.outer(np.cos(psi), s), np.outer(np.sin(psi), np.ones(nphi))], -1); O = np.array([S_K, 0.0, Z_MITTE]); r = _suche(O, D); G.append(O + D * r[..., None]); G = np.concatenate(G)
    G = np.concatenate([(G * [1, -1, 1])[:, :0:-1], G], 1); G[..., 0] = XV - G[..., 0]; return _gitter(G)


def _gitter(G):
    """Punktfeld (a, b, 3) in Dreiecke zerlegen; entartete fallen weg, Umlaufsinn nach außen."""
    a, b = G.shape[:2]; V = G.reshape(-1, 3); I = np.arange(a * b).reshape(a, b); p, q, r, s = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); k = np.linalg.norm(V[p] - V[r], axis=1) <= np.linalg.norm(V[q] - V[s], axis=1)
    T = np.concatenate([np.stack([p, q, np.where(k, r, s)], 1), np.stack([np.where(k, p, q), r, s], 1)]); P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); T = T[np.linalg.norm(n, axis=1) > 1e-9]; P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); um = np.einsum("ij,ij->i", n, n_kopf(P.mean(1))) < 0; T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())


Y_KLIMA = 0.655                                        # Innenkante der Dachverkleidung neben der Klimaanlage


def verkleidungsnetz(side, ns=36, nt=24):
    """Hellgraue Dachverkleidung neben der Führerstandsklimaanlage: von der Dachkante (z = 3,575) bis zur Innenkante."""
    ss = np.linspace(MA.VERKLEIDUNG[0], MA.VERKLEIDUNG[1], ns); th = np.radians(np.linspace(0, 89, 70)); G = []
    for s in ss:
        O = np.array([s, 0.50, 3.45]); D = np.stack([0 * th, np.cos(th), np.sin(th)], -1); r = _suche(O, D, 1.2); P = O + D * r[:, None]; y, z = P[:, 1], P[:, 2]; i = int(np.argmax(z >= Z_ROT)); f = (Z_ROT - z[i - 1]) / (z[i] - z[i - 1]); A = P[i - 1] + (P[i] - P[i - 1]) * f; j = int(np.argmax(y <= Y_KLIMA)); f = (y[j - 1] - Y_KLIMA) / (y[j - 1] - y[j]); B = P[j - 1] + (P[j] - P[j - 1]) * f
        K = np.vstack([A, P[i:j], B]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]); t = np.linspace(0, d[-1], nt); G.append(np.stack([np.interp(t, d, K[:, k]) for k in range(3)], 1))
    G = np.array(G); G[..., 0] = XV - G[..., 0]; G[..., 1] *= side; return _gitter(G), G
