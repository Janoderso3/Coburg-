"""Kopfform des Talent 2 (BR 442) als glatte Rechenfläche.

Koordinaten: s = Abstand hinter der Kupplungsebene (nach hinten positiv), y >= 0 halbe Breite, z über Schienenoberkante.
Aufbau:  Front/Dach  d1 = Abstand zur Mittellinie (Seitenriss) mit leichter Querwölbung kappa*y²
         Seite       d2 = Wagenbreite W(z) minus Einzug tau(s) zum Bug hin
         Ecke        elliptische Rundung zwischen beiden mit den Ausdehnungen a(z) (nach hinten) und b(z) (nach innen)
Unter den Scheinwerfern springt die Front an der geschwungenen Wulstkante zurück und läuft über den Stoßfänger aus.
Alle Zahlen stammen aus dem Bündelausgleich der Fotos 442 270 und 442 769 (siehe README) und der Seitenzeichnung.
"""
import numpy as np

R_WAND, Z_WAND, B_WAND = 6.0, 1.760, 1.4625            # Seitenwand: Bogen mit 6 m Radius, größte halbe Breite in 1,76 m Höhe


def W(z):
    z = np.asarray(z, float); return B_WAND - (R_WAND - np.sqrt(np.maximum(R_WAND ** 2 - (z - Z_WAND) ** 2, 0)))


def pchip(x, y):
    """Monotone kubische Interpolation, außerhalb linear fortgesetzt."""
    x = np.asarray(x, float); y = np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros_like(y); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(q):
        q = np.asarray(q, float); i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2); t = (q - x[i]) / h[i]; t2 = np.clip(t, 0, 1)
        r = (1 + 2 * t2) * (1 - t2) ** 2 * y[i] + t2 * (1 - t2) ** 2 * h[i] * m[i] + t2 ** 2 * (3 - 2 * t2) * y[i + 1] + t2 ** 2 * (t2 - 1) * h[i] * m[i + 1]
        return r + np.where(q < x[0], (q - x[0]) * m[0], 0) + np.where(q > x[-1], (q - x[-1]) * m[-1], 0)
    return f


def spline(x, y):
    """Natürlicher kubischer Spline (C2), außerhalb linear fortgesetzt."""
    x = np.asarray(x, float); y = np.asarray(y, float); n = len(x); h = np.diff(x); A = np.eye(n); r = np.zeros(n)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, r); m0 = (y[1] - y[0]) / h[0] - h[0] * M[1] / 6; m1 = (y[-1] - y[-2]) / h[-1] + h[-1] * M[-2] / 6

    def f(q):
        q = np.asarray(q, float); c = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, c) - 1, 0, n - 2); a = (x[i + 1] - c) / h[i]; b = 1 - a
        return a * y[i] + b * y[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * h[i] ** 2 / 6 + np.where(q < x[0], (q - x[0]) * m0, 0) + np.where(q > x[-1], (q - x[-1]) * m1, 0)
    return f


def nullstelle(f, a, b, grob=5, fein=7):
    """Nullstelle zwischen a (f < 0) und b (f > 0): erst Halbierung, dann Illinois-Verfahren, feldweise."""
    a, b = np.array(a, float), np.array(b, float)
    for _ in range(grob): m = (a + b) / 2; g = f(m) > 0; b = np.where(g, m, b); a = np.where(g, a, m)
    fa, fb = f(a), f(b); seite = np.zeros(a.shape, int); d = fb - fa; m = np.where(np.abs(d) > 1e-15, a - fa * (b - a) / np.where(np.abs(d) > 1e-15, d, 1), (a + b) / 2)
    for _ in range(fein):
        g = f(m); p = g > 0; fa = np.where(p & (seite == 1), fa / 2, fa); fb = np.where(~p & (seite == -1), fb / 2, fb); b, fb = np.where(p, m, b), np.where(p, g, fb); a, fa = np.where(p, a, m), np.where(p, fa, g); seite = np.where(p, 1, -1)
        d = fb - fa; m = np.where(np.abs(d) > 1e-15, a - fa * (b - a) / np.where(np.abs(d) > 1e-15, d, 1), (a + b) / 2); m = np.where((m >= np.minimum(a, b)) & (m <= np.maximum(a, b)), m, (a + b) / 2)
    return m


# Wulstkante unter den Scheinwerfern und Knick des Stoßfängers, Höhe über der halben Breite (Foto 442 769)
WULST_Y = [0.0, 0.50, 0.60, 0.70, 0.78, 0.83, 0.88, 0.93, 0.97, 1.01, 1.05, 1.10, 1.16, 1.25, 1.45]
WULST_Z = [1.664, 1.670, 1.676, 1.688, 1.705, 1.724, 1.754, 1.798, 1.850, 1.925, 2.020, 2.130, 2.230, 2.330, 2.420]
KNICK_Y = [0.0, 0.65, 0.80, 0.90, 0.97, 1.065, 1.125, 1.175, 1.225, 1.275, 1.300, 1.45]
KNICK_Z = [1.217, 1.221, 1.230, 1.239, 1.248, 1.269, 1.292, 1.317, 1.353, 1.402, 1.445, 1.60]

P0 = dict(
    prof_z=[1.6, 1.75, 1.95, 2.2, 2.5, 2.85, 3.2, 3.45, 3.65], prof_s=[0.839, 0.9061, 1.0062, 1.1482, 1.3677, 1.6277, 1.9195, 2.1491, 2.3669],
    dach_z=3.8922, dach_n=0.33, kappa=0.0329,
    ez=[0.8, 1.35, 1.9, 2.4, 3.0, 3.6], ea=[0.6302, 0.7334, 0.8364, 0.8364, 0.3652, 0.4409], eb=[0.396, 0.2596, 0.5114, 0.452, 0.4497, 0.4866],
    tau_c=0.0247, tau_s=3.2506, stoss=0.7137, stoss_k=0.0129, fuss=[0.0, 0.0131, 0.045], kerbe=0.010)
M_ECKE = 2.4                                           # Exponent der Eckrundung (> 2: krümmungsstetiger Auslauf)
S_KOPF = 2.80                                          # Stoß GFK-Kopf / Stahlkasten


class Form:
    def __init__(self, p=None):
        self.p = dict(P0); self.p.update(p or {}); q = self.p; self.c = spline(q["prof_z"], q["prof_s"])
        z = np.linspace(1.2, q["prof_z"][-1], 160); s = self.c(z); e = (self.c(q["prof_z"][-1]) - self.c(q["prof_z"][-1] - 1e-3)) / 1e-3; x0, z0 = s[-1], z[-1]; t = np.linspace(0, 1, 60)[1:]; x3, z3 = S_KOPF, q["dach_z"]
        L = np.hypot(x3 - x0, z3 - z0); d0 = np.array([e, 1.0]) / np.hypot(e, 1); d1 = np.array([1.0, q["dach_n"]]); d1 /= np.linalg.norm(d1); p0, p3 = np.array([x0, z0]), np.array([x3, z3]); p1, p2 = p0 + d0 * L * 0.36, p3 - d1 * L * 0.36
        T = t[:, None]; bez = lambda p0, p1, p2, p3: (1 - T) ** 3 * p0 + 3 * (1 - T) ** 2 * T * p1 + 3 * (1 - T) * T ** 2 * p2 + T ** 3 * p3; B = bez(p0, p1, p2, p3)
        p4 = np.array([3.70, 4.065]); E = np.vstack([bez(p3, p3 + d1 * 0.36, p4 - [0.36, 0.006], p4), p4 + np.array([1.0, 0.008]) * np.linspace(0.1, 2.0, 8)[:, None]])          # Dachverkleidung hinter der Maske
        self.K = np.vstack([np.stack([s, z], 1), B, E]); self.a = spline(q["ez"], q["ea"]); self.b = spline(q["ez"], q["eb"]); self.zs = pchip(WULST_Y, WULST_Z); self.zk = pchip(KNICK_Y, KNICK_Z)
        self.f = pchip([0.47, 0.78, 1.10, 1.30], [q["fuss"][2], q["fuss"][1], q["fuss"][0], q["fuss"][0]])

    def _dk(self, s, z):
        """Vorzeichenbehafteter Abstand zur Mittellinie im Seitenriss (innen positiv)."""
        s = np.asarray(s, float); z = np.asarray(z, float); sh = np.broadcast(s, z).shape; q = np.stack([np.broadcast_to(s, sh).ravel(), np.broadcast_to(z, sh).ravel()], 1); K = self.K; out = np.empty(len(q)); A, B = K[:-1], K[1:]; D = B - A; L2 = (D * D).sum(1)
        for i in range(0, len(q), 4000):
            r = q[i:i + 4000, None] - A[None]; t = np.clip((r * D).sum(2) / L2, 0, 1); e = r - t[..., None] * D; d = np.sqrt((e * e).sum(2)); j = d.argmin(1); k = np.arange(len(j)); c = D[j, 0] * r[k, j, 1] - D[j, 1] * r[k, j, 0]; out[i:i + 4000] = np.where(c < 0, d[k, j], -d[k, j])
        return out.reshape(sh)

    def _front(self, y, z):
        """Tiefe der Front unterhalb von etwa 2,6 m: obere Schale, Wulstkante, Stoßfänger (vor dem Verrunden)."""
        q = self.p; y = np.asarray(y, float); z = np.asarray(z, float); th = 0.44; kq = q["kappa"] * np.sqrt(1 + th ** 2) * y * y; oben = self.c(z) + kq; zs, zk = self.zs(y), self.zk(y)
        ss = self.c(zs) + kq; sk = q["stoss"] + q["stoss_k"] * y * y; v = np.clip((zs - z) / np.maximum(zs - zk, 1e-6), 0, 1); f = np.clip((y - 0.84) / 0.22, 0, 1); f = f * f * (3 - 2 * f)
        h = np.where(v < 0.32, v * v / 0.64 * 0.9, 0.0); h = np.where(v >= 0.32, 0.144 + (v - 0.32) * (1 - 0.144) / 0.68, h); g = (1 - f) * h + f * v
        mitte = ss + q["kerbe"] * (1 - f) * np.clip(v / 0.04, 0, 1) + (sk - ss) * g; return np.where(z >= zs, oben, np.where(z >= zk, mitte, sk + self.f(z) - self.f(1.2)))

    def front(self, y, z):
        """Front unterhalb von 2,6 m mit verrundeter Wulstkante und verrundetem Knick."""
        y = np.asarray(y, float); z = np.asarray(z, float); f = np.clip((y - 0.80) / 0.25, 0, 1); r = 0.013 + 0.055 * f * f * (3 - 2 * f); g = np.array([-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1.0]); w = (1 - g * g) ** 1 + 0.02; w /= w.sum(); o = 0
        for gi, wi in zip(g, w): o = o + wi * self._front(y, z + gi * r)
        return o

    def seite(self, s, z): return W(z) - self.p["tau_c"] * np.maximum(self.p["tau_s"] - np.asarray(s, float), 0) ** 2

    def F(self, s, y, z):
        """> 0 innen, 0 auf der Haut."""
        s, y, z = np.broadcast_arrays(np.asarray(s, float), np.abs(np.asarray(y, float)), np.asarray(z, float)); q = self.p; d1 = np.zeros(z.shape); t = np.clip((z - 2.50) / 0.25, 0, 1); t = t * t * (3 - 2 * t); u, o = t < 1, t > 0
        if u.any(): d1[u] += (1 - t[u]) * (s[u] - self.front(y[u], z[u])) * 0.88
        if o.any(): d1[o] += t[o] * (self._dk(s[o], z[o]) - q["kappa"] * y[o] ** 2)
        d2 = self.seite(s, z) - y; a, b = np.maximum(self.a(z), 0.1), np.maximum(self.b(z), 0.1); return 1 - (np.maximum(1 - d1 / a, 0) ** M_ECKE + np.maximum(1 - d2 / b, 0) ** M_ECKE) ** (1 / M_ECKE)

    def _suche(self, f, lo, hi): return nullstelle(f, lo, hi)

    def s_vorn(self, y, z):
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); return self._suche(lambda s: self.F(s, y, z), np.full(z.shape, 0.3), np.full(z.shape, 4.2))

    def y_seite(self, s, z):
        s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float)); return self._suche(lambda y: self.F(s, y, z), np.full(z.shape, 1.6), np.zeros(z.shape))

    def z_oben(self, s, y):
        s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); return self._suche(lambda z: self.F(s, y, z), np.full(s.shape, 4.3), np.full(s.shape, 2.3))
