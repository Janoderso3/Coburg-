"""Flächen des Regio-Shuttle: Wagenkasten (Seitenwand über (x, z), Dach über (x, Bogenlänge c)) und Kopf auf der Rechenform form650.

Der Kopf wird nur für das Ende bei +x beschrieben; das andere Ende entsteht durch halbe Drehung des fertigen Bauteils."""
import math
import os
import sys
import numpy as np
import shapely

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HIER), n) for n in ("BR1440", "BR612", "DesiroHC", "Talent2")):
    if _p not in sys.path: sys.path.append(_p)
if HIER not in sys.path: sys.path.insert(0, HIER)
import bau
import form650 as FO
import masse650 as MA
from flaechen612 import Haut, laibung, glatt          # noqa: F401  (werden von den anderen Modulen hier abgeholt)

FORM = FO.Form()
W = FO.W
Y_T, Z_T, R_D = MA.Y_TRAUF, MA.Z_TRAUF, MA.R_DACH
X_RUND = MA.SCHUERZE_E[1]                                                        # ab hier rundet sich die Schürze ein, davor steht die Wand senkrecht (Foto 650 728)


def wand_y(x, z):
    """Halbe Breite des Wagenkastens: senkrecht bis zur Unterkante, nur die Schürze vor dem Kopf ist unten eingezogen."""
    x, z = np.asarray(x, float), np.asarray(z, float); return W(np.where(np.abs(x) < X_RUND, np.maximum(z, 0.805), z))


def _winkel_seite(z, x=0.0):
    """Neigung der Seitenwand: Normalenwinkel über der Waagerechten."""
    h = 1.5e-3; z = np.minimum(np.asarray(z, float), Z_T - h); return np.arctan2(wand_y(x, z - h) - wand_y(x, z + h), 2 * h)


W_DACH = math.pi / 2 - math.asin(Y_T / R_D)                                      # Normalenwinkel des Dachs an der Kante
W_KANTE = (float(_winkel_seite(Z_T)) + W_DACH) / 2                               # gemeinsamer Winkel: Dachkante wirkt weich gerundet


class Seite:
    """Seitenwand über (x, z) bis zur Dachkante; side = +1 (y > 0) oder -1."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * wand_y(x, z), z], -1)

    def normal(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); a = _winkel_seite(z, x); t = FO.sanft((z - (Z_T - 0.035)) / 0.035); a = a * (1 - t) + W_KANTE * t; return np.stack([0 * a, self.side * np.cos(a), np.sin(a)], -1)

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


C_DACH = R_D * math.asin(Y_T / R_D)


class Dach:
    """Gewölbtes Dach (Halbmesser 5,7 m) über (x, c); c = Bogenlänge ab Dachmitte, c > 0 bei y > 0."""

    def surface(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); a = c / R_D; return np.stack([x, R_D * np.sin(a), MA.Z_DACH - R_D * (1 - np.cos(a))], -1)

    def normal(self, x, c):
        x, c = np.broadcast_arrays(np.asarray(x, float), np.asarray(c, float)); a = np.pi / 2 - np.abs(c) / R_D; t = FO.sanft((np.abs(c) - (C_DACH - 0.045)) / 0.045); a = a * (1 - t) + W_KANTE * t; return np.stack([0 * a, np.sign(c) * np.cos(a), np.sin(a)], -1)

    def place(self, x, c, off=0.0):
        off = np.asarray(off, float); return self.surface(x, c) + self.normal(x, c) * (off[..., None] if off.ndim else off)

    @staticmethod
    def z(y): return MA.Z_DACH - (R_D - np.sqrt(R_D ** 2 - np.asarray(y, float) ** 2))


GC = np.array([-C_DACH + 0.012, -C_DACH + 0.028, -C_DACH + 0.045, -1.05, -0.80, -0.55, -0.30, 0.0, 0.30, 0.55, 0.80, 1.05, C_DACH - 0.045, C_DACH - 0.028, C_DACH - 0.012])          # Teilung quer über das Dach
GB = np.concatenate([[0.33, 0.35, 0.38, 0.41, 0.45, 0.50, 0.56, 0.63, 0.71, 0.80], [1.30, 1.90, 2.50, 3.11], np.linspace(3.18, 3.50, 7), [3.517, 3.531, 3.543]])          # Teilung über die Höhe der Seitenwand


def halbprofil(z0=0.42, x=0.0):
    """Umriss (y, z) des Kastens an der Stelle x von unten bis zur Dachmitte."""
    z = np.concatenate([[z0], GB[(GB > z0 + 0.005)], [Z_T]]); c = np.concatenate([[C_DACH], GC[GC >= 0][::-1]]); a = c[1:] / R_D; return np.vstack([np.stack([wand_y(x, z), z], 1), np.stack([R_D * np.sin(a), MA.Z_DACH - R_D * (1 - np.cos(a))], 1)])


# ===================================================================== Kopf
class _Karte:
    def normal(self, a, b): return FORM.normale(self.surface(np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float))))

    def place(self, a, b, off=0.0):
        P = self.surface(a, b); off = np.asarray(off, float); return P + FORM.normale(P) * (off[..., None] if off.ndim else off)


class KopfVorn(_Karte):
    """Kopffläche in der Stirnansicht (y, z); vom Betrachter aus liegt +y rechts."""

    def surface(self, y, z):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return np.stack([FORM.x_vorn(y, z), y, z], -1)


class KopfSeite(_Karte):
    """Kopffläche in der Seitenansicht (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * FORM.y_seite(x, z), z], -1)


class KopfOben(_Karte):
    """Kopffläche in der Draufsicht (x, y)."""

    def surface(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return np.stack([x, y, FORM.z_oben(x, y)], -1)


def flaeche(mb, surf, geom, mat, ga, gb, off=0.0, uvmap=None, innen=False):
    """Fläche geom (Kartenraum) auf eine Karte legen."""
    if geom is None or geom.is_empty: return
    uv, tris = bau.tessellate(geom, ga, gb)
    if len(tris) == 0: return
    P = surf.surface(uv[:, 0], uv[:, 1]); N = FORM.normale(P) if isinstance(surf, _Karte) else surf.normal(uv[:, 0], uv[:, 1]); Q = P + N * off; N = -N if innen else N; mb.add(Q, tris.tolist(), mat, normals=N, uvs=uvmap(uv) if uvmap else None, flip_to=N)


def _netz(*G):
    """Punktfelder (a, b, 3) in Dreiecke zerlegen, Umlaufsinn nach außen."""
    V, T, o = [], [], 0
    for g in G:
        a, b = g.shape[:2]; I = np.arange(a * b).reshape(a, b) + o; v = g.reshape(-1, 3); o += a * b; V.append(v); p, q, r, s = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); w = lambda i: v[i - I[0, 0]]
        k = np.linalg.norm(w(p) - w(r), axis=1) <= np.linalg.norm(w(q) - w(s), axis=1); T.append(np.concatenate([np.stack([p, q, np.where(k, r, s)], 1), np.stack([np.where(k, p, q), r, s], 1)]))
    V, T = np.concatenate(V), np.concatenate(T); P = V[T]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); m = np.linalg.norm(n, axis=1) > 1e-10; T, P, n = T[m], P[m], n[m]; um = np.einsum("ij,ij->i", n, FORM.normale(P.mean(1))) < 0; T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())


NC, NY = 25, 25
_G = np.linspace(0, 1, NC) ** 1.75                                               # Spalten der Seite, an der Eckrundung dicht


def _band(s, b):
    """Querreihe des Bandes zur Bogenlänge s, von Kante zu Kante."""
    t = np.linspace(-1, 1, NY); y = b * np.sin(t * math.pi / 2 * 0.86) / math.sin(math.pi / 2 * 0.86); x, z = FORM._bei(np.full(NY, s), np.abs(y)); return np.stack([x, y, z], 1)


def kopfnetz(z0=MA.Z_FUGE_U + 0.003):
    """Grundnetz des Kopfes von der waagerechten Fuge bis zum Dach, hinten bis zum Stoß am Wagenkasten."""
    F = FORM; zr = np.concatenate([np.linspace(z0, 1.392, 8), np.linspace(1.392, 3.20, 32)[1:], np.linspace(3.20, 3.50, 10)[1:], [3.516, 3.530, 3.541, 3.5485]]); m = np.concatenate([[True], np.diff(np.maximum.accumulate(F.EZ)) > 1e-9]) & (F.EZ < Z_T - 1e-4)
    sr = np.interp(zr, F.EZ[m], F.S[m]); xe = np.interp(sr, F.S, F.EX); be = np.interp(sr, F.S, F.b); x1 = 10.985; xo = x1 - _G * (x1 - MA.X_STOSS); so = np.interp(-xo, -F.EX[F.S > 3.0], F.S[F.S > 3.0])
    band = np.array([_band(s, b) for s, b in zip(sr, be)] + [_band(s, Y_T) for s in so]); seiten = []
    for sg in (1, -1):
        G = np.array([np.stack([xe[i] - _G * (xe[i] - MA.X_STOSS), 0 * _G, np.full(NC, zr[i])], 1) for i in range(len(zr))]); G[..., 1] = sg * F.Y(G[..., 0], G[..., 2]); o = np.stack([xo, np.full(NC, sg * Y_T), band[len(zr):, 0, 2]], 1); G[:, 0] = band[:len(zr), -1 if sg > 0 else 0]; seiten.append(np.concatenate([G, o[None]]))
    return _netz(band, *seiten)


Y_ECKE, Z_S1 = 1.033, MA.Z_FUGE_U - 0.003                                        # Außenkante der Frontschürze, Oberkante der Kopfschürze


def _anteil(z): return (np.maximum(W(z), Y_ECKE) - Y_ECKE) / (float(W(Z_S1)) - Y_ECKE)


class Kopfschuerze:
    """Seitliche Kopfschürze über (x, z): oben bündig mit dem Kopf, unten läuft sie auf eine gerade Unterkante bei y = 1,033 m zu,
    die bis an die Frontschürze reicht (Foto 650 728)."""

    def __init__(self, side): self.side = side

    @staticmethod
    def y(x, z): return Y_ECKE + (FORM.Y(x, np.full(np.shape(x), Z_S1)) - Y_ECKE) * _anteil(z)

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * self.y(x, z), z], -1)

    def normal(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); h = 2e-3; n = np.stack([self.y(x - h, z) - self.y(x + h, z), np.full(x.shape, 2 * h), self.y(x, z - h) - self.y(x, z + h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); n[..., 1] *= self.side; return n

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


def schuerze_ecke(side, x0=MA.SCHUERZE_X + 0.003):
    """Vordere Ecke der Kopfschürze als Punktfeld (Höhe, Umriss) mit Normalen: von der Fuge um die Rundung bis an die Frontschürze.
    Der Umriss an der Oberkante wird nach unten flacher, bis nur noch die gerade Unterkante bleibt."""
    F = FORM; xe, b = float(F.x_kante(Z_S1)), float(F.b_kante(Z_S1)); x = xe - np.linspace(1, 0, 40) ** 1.6 * (xe - x0); y = np.linspace(b, Y_ECKE, 8)[1:]; a = np.vstack([np.stack([x, F.Y(x, np.full(40, Z_S1))], 1), np.stack([F.x_vorn(y, np.full(7, Z_S1)), y], 1)])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); u = np.linspace(0, 1, 23) ** 0.8 * s[-1]; X, Y = np.interp(u, s, a[:, 0]), np.interp(u, s, a[:, 1]); t = (X - x0) / (X[-1] - x0); z = MA.SCHUERZE_Z + (Z_S1 - MA.SCHUERZE_Z) * np.linspace(1, 0, 17) ** 1.5
    P = lambda q: np.stack([X - 0.056 * (Z_S1 - q) * t, side * (Y_ECKE + (Y - Y_ECKE) * _anteil(q)), np.full(23, q)], 1); G = np.array([P(q) for q in z]); dz = np.array([P(q + 1e-3) - P(max(q - 1e-3, MA.SCHUERZE_Z)) for q in z]); N = np.cross(np.gradient(G, axis=1), dz); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); N *= np.where(N[..., 1:2] * side + N[..., :1] < 0, -1, 1); return G, N
