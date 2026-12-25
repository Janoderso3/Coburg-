"""Flächen der BR 193: Bug (Unterteil abgewickelt über (u, z), Scheiben- und Dachpartie über (s, y), Fase dazwischen als Netz)
und ebene Wände. Beschrieben ist das Ende bei +x; das andere entsteht durch halbe Drehung des fertigen Bauteils."""
import math
import os
import sys
import numpy as np

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HIER), n) for n in ("BR1440", "BR612", "DesiroHC", "Talent2", "VT650")):
    if _p not in sys.path: sys.path.append(_p)
if HIER not in sys.path: sys.path.insert(0, HIER)
import bau
import masse193 as MA
from flaechen612 import laibung, glatt          # noqa: F401

W_ = math.hypot(1, MA.EINZUG)
C0 = MA.Y_WAND + MA.EINZUG * MA.X_STOSS                # Seitenwand des Führerraums: y + EINZUG x = C0
A_S = math.atan(MA.EINZUG)                             # Neigung der Seitenwand im Grundriss


def wand_y(x): return MA.Y_WAND - MA.EINZUG * np.maximum(np.abs(np.asarray(x, float)) - MA.X_STOSS, 0)


class _Karte:
    def place(self, a, b, off=0.0):
        off = np.asarray(off, float); return self.surface(a, b) + self.normal(a, b) * (off[..., None] if off.ndim else off)


class Wand(_Karte):
    """Seitenwand (Kasten und Führerraum) über (x, z)."""

    def __init__(self, side): self.side = side

    def surface(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return np.stack([x, self.side * wand_y(x), z], -1)

    def normal(self, x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); s = np.where(np.abs(x) > MA.X_STOSS + 1e-4, np.sign(x) * MA.EINZUG, 0.0); n = np.stack([s, np.full(x.shape, self.side * 1.0), 0 * x], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Ebene(_Karte):
    """Ebene Fläche: Ursprung o, Achsen a, b, Normale n."""

    def __init__(self, o, a, b, n): self.o, self.a, self.b, self.n = (np.asarray(v, float) for v in (o, a, b, n)); self.n = self.n / np.linalg.norm(self.n)

    def surface(self, a, b): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return self.o + a[..., None] * self.a + b[..., None] * self.b

    def normal(self, a, b): a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return np.broadcast_to(self.n, a.shape + (3,)).copy()


# ===================================================================== Unterteil des Bugs
U1, U2 = 0.955, 1.600                                  # Abwicklung: Front bis U1, Eckrundung bis U2, danach Seitenwand
A_E = math.asin(MA.Y_ECKE / MA.R_QUER)


def _ecke(z):
    """Mitte und Halbmesser der Eckrundung in der Höhe z."""
    x0 = np.interp(z, MA.FRONT_X[:, 0], MA.FRONT_X[:, 1]); ex = x0 - (MA.R_QUER - math.sqrt(MA.R_QUER ** 2 - MA.Y_ECKE ** 2)); nx, ny = math.cos(A_E), math.sin(A_E); r = (C0 - MA.Y_ECKE - MA.EINZUG * ex) / (W_ - ny - MA.EINZUG * nx); return x0, ex - r * nx, MA.Y_ECKE - r * ny, r


class Unterteil(_Karte):
    """Bug unterhalb der umlaufenden Kante, abgewickelt: u = Weg von der Mitte über die Front, um die Ecke und an der Seite entlang; u < 0 liegt bei y < 0."""

    def _plan(self, u, z):
        s = np.where(u < 0, -1.0, 1.0); u = np.abs(u); x0, cx, cy, r = _ecke(z); w = np.minimum(u, U1) / U1 * A_E; x = x0 - MA.R_QUER * (1 - np.cos(w)); y = MA.R_QUER * np.sin(w); nx, ny = np.cos(w), np.sin(w)
        t = np.clip((u - U1) / (U2 - U1), 0, 1); a = A_E + t * (math.pi / 2 - A_S - A_E); e = u > U1; x = np.where(e, cx + r * np.cos(a), x); y = np.where(e, cy + r * np.sin(a), y); nx = np.where(e, np.cos(a), nx); ny = np.where(e, np.sin(a), ny)
        d = np.maximum(u - U2, 0); x = x - d * math.cos(A_S); y = y + d * math.sin(A_S); return x, s * y, nx, s * ny

    def surface(self, u, z):
        u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float)); x, y, _, _ = self._plan(u, z); return np.stack([x, y, z], -1)

    def normal(self, u, z):
        u, z = np.broadcast_arrays(np.asarray(u, float), np.asarray(z, float)); _, _, nx, ny = self._plan(u, z); h = 0.02; dx = (np.interp(z + h, MA.FRONT_X[:, 0], MA.FRONT_X[:, 1]) - np.interp(z - h, MA.FRONT_X[:, 0], MA.FRONT_X[:, 1])) / (2 * h); g = np.clip((U2 - np.abs(u)) / (U2 - U1), 0, 1); n = np.stack([nx, ny, -dx * nx * g], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def u_aus_x(self, x, z):
        """Abwicklung zu einer Stelle x der Seitenansicht (y > 0)."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); lo, hi = np.full(x.shape, U1 * 0.5), np.full(x.shape, 2.9)
        for _ in range(45): m = (lo + hi) / 2; g = self._plan(m, z)[0] > x; lo = np.where(g, m, lo); hi = np.where(g, hi, m)
        return (lo + hi) / 2

    def u_aus_y(self, y, z):
        """Abwicklung zu einer Stelle y der Stirnansicht."""
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); s = np.where(y < 0, -1.0, 1.0); y = np.abs(y); lo, hi = np.zeros(y.shape), np.full(y.shape, U2)
        for _ in range(45): m = (lo + hi) / 2; g = np.abs(self._plan(m, z)[1]) < y; lo = np.where(g, m, lo); hi = np.where(g, hi, m)
        return s * (lo + hi) / 2


# ===================================================================== Scheiben- und Dachpartie
def _weich(P, sigma, schritt=0.004):
    P = np.asarray(P, float); a, b = P[0] - P[1], P[-1] - P[-2]; P = np.vstack([P[0] + a / np.linalg.norm(a) * 5 * sigma, P, P[-1] + b / np.linalg.norm(b) * 5 * sigma]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.arange(0, s[-1], schritt); Q = np.stack([np.interp(t, s, P[:, k]) for k in (0, 1)], 1); n = int(4 * sigma / schritt); k = np.exp(-0.5 * (np.arange(-n, n + 1) * schritt / sigma) ** 2); k /= k.sum(); return np.stack([np.convolve(Q[:, i], k, "valid") for i in (0, 1)], 1)


class Band(_Karte):
    """Dachstück, Scheibe und Brüstung über (s, y): s = Bogenlänge des Mittelschnitts ab der Dachfuge, y quer; quer gleichmäßig gewölbt."""

    def __init__(self):
        P = _weich(MA.BUG, 0.030); i0 = np.argmin(np.abs(P[:, 0] - MA.X_KOPF) + (P[:, 1] < 3.5) * 9); i1 = np.argmin(np.abs(P[:, 1] - MA.Z_KNICK) + (P[:, 0] < 8.9) * 9); P = P[i0:i1 + 1]; P[0] = MA.BUG[0]; P[-1] = MA.BUG[-1]; self.P = P; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); self.N = np.stack([-T[:, 1], T[:, 0]], 1); self.S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); self.L = float(self.S[-1])

    @staticmethod
    def tiefe(y): return MA.R_QUER - np.sqrt(MA.R_QUER ** 2 - np.asarray(y, float) ** 2)

    def _mitte(self, s): return [np.interp(s, self.S, a) for a in (self.P[:, 0], self.P[:, 1], self.N[:, 0], self.N[:, 1])]

    def surface(self, s, y):
        s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); x, z, nx, nz = self._mitte(s); d = self.tiefe(y); return np.stack([x - nx * d, y, z - nz * d], -1)

    def normal(self, s, y):
        s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); _, _, nx, nz = self._mitte(s); c = np.sqrt(MA.R_QUER ** 2 - y * y) / MA.R_QUER; n = np.stack([nx * c, y / MA.R_QUER, nz * c], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def s_aus_z(self, z, y):
        z, y = np.broadcast_arrays(np.asarray(z, float), np.asarray(y, float)); lo, hi = np.zeros(z.shape), np.full(z.shape, self.L)
        for _ in range(45): m = (lo + hi) / 2; g = self.surface(m, y)[..., 2] > z; lo = np.where(g, m, lo); hi = np.where(g, hi, m)
        return (lo + hi) / 2

    def s_aus_x(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); lo, hi = np.zeros(x.shape), np.full(x.shape, self.L)
        for _ in range(45): m = (lo + hi) / 2; g = self.surface(m, y)[..., 0] < x; lo = np.where(g, m, lo); hi = np.where(g, hi, m)
        return (lo + hi) / 2


UT, BD = Unterteil(), Band()
_sb = np.linspace(0, BD.L, 400); _yb = np.full(400, 1.06)
for _ in range(12): _yb = np.interp(BD.surface(_sb, _yb)[:, 0], MA.KANTE_O[:, 0], MA.KANTE_O[:, 1])


def y_rand(s): return np.interp(s, _sb, _yb)          # halbe Breite der Scheibenpartie


def kante_oben(n=61):
    """Punkte der oberen Fasenkante (n, 3) auf der Seite y > 0 und ihre s-Werte."""
    s = np.linspace(0, BD.L, n); return BD.surface(s, y_rand(s)), s


def kante_unten(n=61):
    """Punkte der unteren Fasenkante (n, 3) auf dem Unterteil und ihre (u, z)-Werte, von der Dachfuge bis zur Bugecke."""
    K = glatt(MA.KANTE_U, 8); u = UT.u_aus_x(K[:, 0], K[:, 1]); e = float(UT.u_aus_y(y_rand(BD.L), MA.Z_KNICK)); m = u > e + 0.02; Q = np.vstack([np.stack([u, K[:, 1]], 1)[m], [e, MA.Z_KNICK]]); P = UT.surface(Q[:, 0], Q[:, 1]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.linspace(0, s[-1], n); q = np.stack([np.interp(t, s, Q[:, k]) for k in (0, 1)], 1); return UT.surface(q[:, 0], q[:, 1]), q


def netz(mb, P, mat, aussen, N=None, uvs=None):
    """Gitter P (n, m, 3) mit glatten Normalen; aussen: Richtung(en), in die die Fläche zeigt."""
    n, m = P.shape[:2]
    if N is None: N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-12)
    A = np.broadcast_to(np.asarray(aussen, float), P.shape); N = N * np.where((N * A).sum(-1, keepdims=True) < 0, -1, 1); mb.add(P.reshape(-1, 3), [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)], mat, normals=N.reshape(-1, 3), flip_to=N.reshape(-1, 3), uvs=None if uvs is None else uvs.reshape(-1, 2))
