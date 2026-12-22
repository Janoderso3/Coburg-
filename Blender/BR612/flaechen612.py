"""Flächen des 612 zum Belegen mit Zonen: Seitenwand (x, z), Dach (x, c), Kopf in Vorder-, Seiten- und
Draufsicht, dazu ein Dreiecksnetz, das sich entlang projizierter Umrisse in Zonen zerschneiden lässt.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon

import bau
import form612 as FO
import masse612 as MA

FORM = FO.Form()


# ===================================================================== Wagenrohr
def _profil():
    """Halbprofil y >= 0 als dichte Punktfolge von unten (z = 0,30) bis zur Dachmitte: (y, z, Bogenlänge ab Mitte)."""
    zs = np.unique(np.concatenate([np.linspace(0.30, FO.SEITE_Z[-1], 260), [1.94, 1.965, 1.99, 2.015, 2.04]]))
    seite = np.stack([FO.W_SEITE(zs), zs], 1)
    q0 = math.atan2(FO.SEITE_Z[-1] - FO.Z1, FO.W_SEITE(FO.SEITE_Z[-1])); q = np.linspace(q0, math.pi / 2, 160)[1:]
    y, z = FORM.rand(q); P = np.vstack([seite, np.stack([y, z], 1)])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return P[:, 0], P[:, 1], d[-1] - d


PY, PZ, PC = _profil()


def breite(z):
    """Halbe Breite des Rohrs in der Höhe z (Seitenwand und Dachschulter)."""
    return np.interp(np.asarray(z, float), PZ, PY)


def _tangente(i_frei, wert):
    """Einheitsnormale (ny, nz) des Halbprofils an der Stelle wert der Laufgröße i_frei."""
    t = np.stack([np.gradient(PY), np.gradient(PZ)], 1); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1)
    o = np.argsort(i_frei); return np.stack([np.interp(wert, i_frei[o], n[o, 0]), np.interp(wert, i_frei[o], n[o, 1])], -1)


class Seite:
    """Seitenwand über (x, z) mit konstantem Querschnitt."""

    def __init__(self, side):
        self.side = side

    def surface(self, x, z):
        x = np.asarray(x, float); z = np.asarray(z, float)
        return np.stack([x, self.side * breite(z), z], -1)

    def normal(self, x, z):
        n = _tangente(PZ, np.asarray(z, float)); n = n / np.linalg.norm(n, axis=-1, keepdims=True)
        return np.stack([np.zeros_like(n[..., 0]), self.side * n[..., 0], n[..., 1]], -1)

    def place(self, x, z, off=0.0):
        off = np.asarray(off, float); return self.surface(x, z) + self.normal(x, z) * (off[..., None] if off.ndim else off)


class Dach:
    """Dach über (x, c): c = Bogenlänge von der Dachmitte, c > 0 nach links (y > 0)."""
    c_max = float(np.interp(MA.Z_TRAUF, PZ, PC))

    @staticmethod
    def c_von_y(y):
        o = np.argsort(PY[PZ > 3.4]); m = PZ > 3.4; return np.sign(y) * np.interp(np.abs(y), PY[m][o], PC[m][o])

    def surface(self, x, c):
        x = np.asarray(x, float); c = np.asarray(c, float); a = np.abs(c)
        return np.stack([x, np.sign(c) * np.interp(a, PC[::-1], PY[::-1]), np.interp(a, PC[::-1], PZ[::-1])], -1)

    def normal(self, x, c):
        c = np.asarray(c, float); n = _tangente(PC, np.abs(c)); n = n / np.linalg.norm(n, axis=-1, keepdims=True)
        return np.stack([np.zeros_like(n[..., 0]), np.sign(c) * n[..., 0], n[..., 1]], -1)

    def place(self, x, c, off=0.0):
        off = np.asarray(off, float); return self.surface(x, c) + self.normal(x, c) * (off[..., None] if off.ndim else off)


# ===================================================================== Kopf
def kopf_normale(P):
    """Flächennormale der Kopffläche an Punkten P (N,3), x ab Kupplungsebene."""
    P = np.asarray(P, float); h = 2e-3; g = np.zeros_like(P)
    for k in range(3):
        d = np.zeros(3); d[k] = h; a, b = P + d, P - d
        g[:, k] = FORM.F(*a.T) - FORM.F(*b.T)
    g = np.nan_to_num(g); g[np.linalg.norm(g, axis=1) < 1e-12] = [1, 0, 0]
    return g / np.linalg.norm(g, axis=1, keepdims=True)


class _Kopfsicht:
    def __init__(self, x_k=0.0):
        self.xk = np.array([x_k, 0.0, 0.0])

    def surface(self, a, b):
        return self._p(np.asarray(a, float), np.asarray(b, float)) + self.xk

    def normal(self, a, b):
        return kopf_normale(self._p(np.atleast_1d(np.asarray(a, float)), np.atleast_1d(np.asarray(b, float))))

    def place(self, a, b, off=0.0):
        off = np.asarray(off, float); return self.surface(a, b) + self.normal(a, b) * (off[..., None] if off.ndim else off)


class KopfVorn(_Kopfsicht):
    """Kopffläche in der Frontansicht (y, z)."""

    def _p(self, y, z):
        x = FORM.x_vorn(y, z); return np.stack([np.where(np.isfinite(x), x, -2.2), y, z], -1)


class KopfSeite(_Kopfsicht):
    """Kopffläche in der Seitenansicht (x, z), x ab Kupplungsebene (<= 0)."""

    def __init__(self, side, x_k=0.0):
        super().__init__(x_k); self.side = side

    def _p(self, x, z):
        x = x - self.xk[0]; lo = np.zeros_like(x); hi = np.full_like(x, 1.6)
        for _ in range(42):
            m = (lo + hi) / 2; f = np.nan_to_num(FORM.F(x, m, z), nan=1.0); hi = np.where(f > 0, m, hi); lo = np.where(f > 0, lo, m)
        return np.stack([x, self.side * lo, z], -1)


class KopfOben(_Kopfsicht):
    """Kopffläche in der Draufsicht (x, y)."""

    def _p(self, x, y):
        x = x - self.xk[0]; lo = np.full_like(x, FO.Z1); hi = np.full_like(x, 4.2)
        for _ in range(42):
            m = (lo + hi) / 2; f = np.nan_to_num(FORM.F(x, y, m), nan=1.0); hi = np.where(f > 0, m, hi); lo = np.where(f > 0, lo, m)
        return np.stack([x, y, lo], -1)


# ===================================================================== Netz mit Zonen
class Haut:
    """Dreiecksnetz, dessen Dreiecke Namen (Zonen) tragen. zone() schneidet entlang eines projizierten Polygons."""

    def __init__(self, V, T, name="lack"):
        self.V = [tuple(v) for v in np.asarray(V, float)]; self.T = [tuple(t) for t in T]; self.z = [name] * len(self.T); self._k = {}
        for i, v in enumerate(self.V): self._k.setdefault(tuple(round(c, 6) for c in v), i)

    def _vid(self, p):
        k = tuple(round(float(c), 6) for c in p); i = self._k.get(k)
        if i is None: i = len(self.V); self._k[k] = i; self.V.append(tuple(float(c) for c in p))
        return i

    def zone(self, achsen, geom, name, wahl=None, nur=None):
        """achsen: zwei Koordinatenindizes der Projektion; wahl(Mitten, Normalen) -> Maske; nur: erlaubte Zonen."""
        V = np.asarray(self.V); T = np.asarray(self.T); P = V[T]; q = P[:, :, list(achsen)]
        x0, y0, x1, y1 = geom.bounds; m = (q[..., 0].max(1) >= x0) & (q[..., 0].min(1) <= x1) & (q[..., 1].max(1) >= y0) & (q[..., 1].min(1) <= y1)
        if wahl is not None:
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15); m &= wahl(P.mean(1), n)
        if nur is not None: m &= np.isin(np.array(self.z), list(nur))
        idx = np.nonzero(m)[0]
        if len(idx) == 0: return
        ar = np.abs((q[idx, 1, 0] - q[idx, 0, 0]) * (q[idx, 2, 1] - q[idx, 0, 1]) - (q[idx, 1, 1] - q[idx, 0, 1]) * (q[idx, 2, 0] - q[idx, 0, 0])); idx = idx[ar > 1e-10]
        D = shapely.polygons(np.concatenate([q[idx], q[idx][:, :1]], 1)); shapely.prepare(geom); innen = shapely.contains(geom, D); trifft = shapely.intersects(geom, D) & ~innen
        for i in idx[innen]: self.z[i] = name
        neuT, neuz, weg = [], [], set()
        for i, d in zip(idx[trifft], D[trifft]):
            a = d.intersection(geom)
            if a.area < 1e-9: continue
            b = d.difference(geom)
            if b.area < 1e-9: self.z[i] = name; continue
            Q = q[i]; M = np.array([Q[1] - Q[0], Q[2] - Q[0]]).T; Mi = np.linalg.inv(M); weg.add(i)
            for g, nm in ((a, name), (b, self.z[i])):
                for p in bau.as_polys(g):
                    if p.area < 1e-10: continue
                    p2, t2 = bau.triangulate_2d(p); uv = (p2 - Q[0]) @ Mi.T; p3 = P[i, 0] + uv[:, :1] * (P[i, 1] - P[i, 0]) + uv[:, 1:] * (P[i, 2] - P[i, 0]); ids = [self._vid(v) for v in p3]
                    for t in t2:
                        k = (ids[t[0]], ids[t[1]], ids[t[2]])
                        if len(set(k)) == 3: neuT.append(k); neuz.append(nm)
        self.T = [t for i, t in enumerate(self.T) if i not in weg] + neuT; self.z = [z for i, z in enumerate(self.z) if i not in weg] + neuz

    def bauen(self, mb, mats, normale, x_k=0.0, off=0.0, uv=None):
        """Zonen mit Materialien (dict Zone -> Material; fehlende Zonen fallen weg) in den MeshBuilder legen."""
        V = np.asarray(self.V); T = np.asarray(self.T); z = np.array(self.z); N = normale(V)
        for nm, mat in mats.items():
            t = T[z == nm]
            if len(t) == 0: continue
            u, inv = np.unique(t, return_inverse=True); Q = V[u] + N[u] * off + [x_k, 0, 0]
            mb.add(Q, inv.reshape(-1, 3).tolist(), mat, normals=N[u], flip_to=N[u], uvs=None if uv is None else uv(V[u]))


def kopfnetz(x_hinten, q_teil=None, nt=20):
    """Grundnetz des Kopfes von x_hinten (ab Kupplungsebene, < -2) bis zur Front, beide Seiten."""
    F = FORM; q_u = q_teil if q_teil is not None else np.unique(np.concatenate([np.linspace(0.28, 1.05, 14), np.linspace(1.05, 1.36, 7), np.linspace(1.36, 1.86, 17), np.linspace(1.86, 2.06, 6), np.linspace(2.06, FO.Z1, 4)])) - FO.Z1
    q_o = np.linspace(0, math.pi / 2, 40)[1:]; q = np.concatenate([q_u, q_o]); nq = len(q)          # rechte Halbseite von unten bis Dachmitte
    yr, zr = F.rand(q); A, N = F.rund(q); t0 = 1.12; t = np.linspace(0, t0, nt); ap = np.sin(t)[None] ** (2 / F.M); rho = np.power(np.clip(1 - np.power(ap, F.M), 0, 1), 1 / N[:, None])
    y = rho * yr[:, None]; z = np.where(q[:, None] < 0, zr[:, None], FO.Z1 + rho * (zr[:, None] - FO.Z1)); x = F.front(y, z) - A[:, None] * (1 - ap)
    x0 = x[:, 0]; H = []
    for k in range(7): f = k / 7; H.append(np.stack([x_hinten + (x0 - x_hinten) * f, yr, zr], -1))
    rim = np.concatenate([np.stack(H, 1), np.stack([x, y, z], -1)], 1)          # (nq, n, 3)
    n = rim.shape[1]; V, T = [], []; off = 0

    def gitter(G, dreh):
        nonlocal off
        a, b = G.shape[:2]; V.append(G.reshape(-1, 3)); I = np.arange(a * b).reshape(a, b) + off; off += a * b
        for i in range(a - 1):
            for j in range(b - 1):
                p, q_, r, s = I[i, j], I[i + 1, j], I[i + 1, j + 1], I[i, j + 1]; W = G.reshape(-1, 3)
                d1 = np.linalg.norm(G[i, j] - G[i + 1, j + 1]); d2 = np.linalg.norm(G[i + 1, j] - G[i, j + 1])
                T.extend([(p, q_, r), (p, r, s)] if d1 <= d2 else [(p, q_, s), (q_, r, s)])
    for sg in (1, -1): gitter(rim * [1, sg, 1], sg)
    # Kernfläche: Randkurve rho(t0) beidseitig, Zeilen waagerecht bis zur Schulter, darüber Fächer zur Dachmitte
    R = rim[:, -1]; ks = int(np.searchsorted(q, math.radians(50))); nk = 2 * (nq - 1 - ks)          # Spalten = Dachteilung
    Li = R[:ks + 1]; oben = np.concatenate([R[ks:], (R[ks:-1] * [1, -1, 1])[::-1]])          # von links (y>0) nach rechts
    u = np.linspace(0, 1, nk + 1); yo = oben[:, 1]; zo = oben[:, 2]; uo = (yo[0] - yo) / (yo[0] - yo[-1]); Y = np.zeros((ks + 1, nk + 1)); Zk = np.zeros_like(Y); zb, zt = Li[0, 2], Li[-1, 2]
    for i in range(ks + 1):
        v = (Li[i, 2] - zb) / (zt - zb); w = v ** 3; ui = (1 - w) * u + w * uo; Y[i] = Li[i, 1] * (1 - 2 * ui); Zk[i] = Li[i, 2] + w * (zo - zt)
    Xk = F.x_vorn(Y, Zk); K = np.stack([Xk, Y, Zk], -1); K[:, 0] = Li; K[:, -1] = Li * [1, -1, 1]; K[-1] = oben
    gitter(K, 1)
    V = np.concatenate(V); T = np.array(T); P = V[T]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); um = np.einsum("ij,ij->i", fn, kopf_normale(P.mean(1))) < 0
    T[um] = T[um][:, ::-1]; return Haut(V, T.tolist())          # alle Dreiecke mit Umlaufsinn nach außen


def laibung(mb, surf, geom, depth, mat, step=0.022, off0=0.0):
    """Wände einer Öffnung geom (Parameterraum) von der Haut (off0) bis depth nach innen, Normalen in die Öffnung."""
    for p in bau.as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            c = bau.densify_ring(np.asarray(ring.coords), step); n = len(c)
            if n < 3: continue
            outer = surf.place(c[:, 0], c[:, 1], off0); inner = outer - surf.normal(c[:, 0], c[:, 1]) * depth; d = np.roll(c, -1, 0) - c; m = (c + np.roll(c, -1, 0)) / 2; q = m + np.stack([-d[:, 1], d[:, 0]], 1) * 1e-3
            d3 = surf.surface(q[:, 0], q[:, 1]) - surf.surface(m[:, 0], m[:, 1]); w = d3 + np.roll(d3, 1, 0); j = (np.arange(n) + 1) % n
            mb.add(np.concatenate([outer, inner]), [(i, int(j[i]), n + int(j[i]), n + i) for i in range(n)], mat, flip_to=np.concatenate([w, w]))


def glatt(pts, n=6):
    """Kurve durch die Punkte (Catmull-Rom, zentripetal genug für kleine Schritte)."""
    p = np.asarray(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        for k in range(n): t = k / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])
