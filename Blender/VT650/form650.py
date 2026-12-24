"""Kopfform des Regio-Shuttle RS1 als Rechenfläche.

Zwei Flächen treffen sich in einer weichen Kante:
  Band   Front, Scheibe und Dach als ein Streifen entlang des Mittelschnitts (x, z), quer leicht gewölbt
         (Halbmesser 9,0 m an der Front, 5,7 m auf dem Dach)
  Seite  halbe Breite Y(x, z) = Kastenquerschnitt W(z) minus Einzug zum Bug hin minus Eckrundung an der Front
Die Kante liegt dort, wo sie Grundriss und Stirnansicht der Herstellerzeichnung zeigen. x zählt ab Wagenmitte, y >= 0.
"""
import numpy as np
import masse650 as MA


def W(z):
    """Halbe Breite des Wagenkastens in der Höhe z, von der Schürze bis zur Dachkante."""
    z = np.asarray(z, float); o, u = np.clip(z - 3.110, 0, 0.71), np.clip(0.805 - z, 0, 0.4895); return MA.B - (0.72 - np.sqrt(0.72 ** 2 - o * o)) - (0.49 - np.sqrt(0.49 ** 2 - u * u))


def _weich(P, sigma, schritt=0.004):
    """Punktfolge nach Bogenlänge abtasten und glätten; die Enden laufen gerade weiter."""
    P = np.asarray(P, float); a, b = P[0] - P[1], P[-1] - P[-2]; P = np.vstack([P[0] + a / np.linalg.norm(a) * 5 * sigma, P, P[-1] + b / np.linalg.norm(b) * 5 * sigma])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.arange(0, s[-1], schritt); Q = np.stack([np.interp(t, s, P[:, k]) for k in range(P.shape[1])], 1)
    n = int(4 * sigma / schritt); k = np.exp(-0.5 * (np.arange(-n, n + 1) * schritt / sigma) ** 2); k /= k.sum(); return np.stack([np.convolve(Q[:, i], k, "valid") for i in range(P.shape[1])], 1)


def sanft(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


class Form:
    """Rechnet zwischen den drei Ansichten des Kopfes um; alle Funktionen nehmen Felder."""

    def __init__(self):
        P = _weich(MA.KOPF_PROFIL, 0.075); P[:, 1] = np.minimum(P[:, 1], MA.Z_DACH); self.P = P; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); self.N = np.stack([T[:, 1], -T[:, 0]], 1)          # nach außen
        self.S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); z = P[:, 1]; k = np.interp(z, [1.20, 3.43, MA.Z_DACH], [1 / 17.92, 0.0800, 1 / (2 * MA.R_DACH)]); self.R = 1 / (2 * k)
        KZ, KY = np.array(MA.KOPF_KANTE).T; self._kz, self._ky = KZ, KY; b = np.interp(z, KZ, KY)
        for _ in range(12): b = np.interp(np.minimum(z - self.N[:, 1] * self.tiefe(b, self.R), MA.Z_TRAUF), KZ, KY)
        u = np.maximum(MA.B - 0.0 - W(np.maximum(z, 0.316)), 0) * (z < 0.80); self.b = b - u          # unter der Fuge läuft die Kante mit der Schürze nach innen
        d = self.tiefe(self.b, self.R); self.EX, self.EZ = P[:, 0] - self.N[:, 0] * d, z - self.N[:, 1] * d
        m = np.concatenate([[True], np.diff(np.maximum.accumulate(self.EZ)) > 1e-9]); m &= self.EZ < MA.Z_TRAUF + 1e-4; self._ez, self._ex, self._eb = self.EZ[m], self.EX[m], self.b[m]

    @staticmethod
    def tiefe(y, R): return R - np.sqrt(np.maximum(R * R - np.asarray(y, float) ** 2, 1e-9))

    # -------------------------------------------------------------- Seite
    def x_kante(self, z): return np.interp(z, self._ez, self._ex)

    def b_kante(self, z): return np.interp(z, self._ez, self._eb)

    @staticmethod
    def einzug(x, z): return 0.0729 * np.clip(np.asarray(x, float) - 10.600, 0, None) ** 2 * (1 - sanft((np.asarray(z, float) - 2.75) / 0.80))

    def Y(self, x, z):
        """Halbe Breite der Kopfseite an der Stelle (x, z), gültig bis zur Kante."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); xe, b = self.x_kante(z), self.b_kante(z); w = W(z); c = np.maximum(w - self.einzug(xe, z) - b, 0.0)
        L = np.interp(z, [0.3, 1.10, 1.70, 2.30, 2.60, 3.06, 3.55], [0.242, 0.242, 0.42, 0.62, 0.62, 0.42, 0.25]); t = np.clip((xe - x) / L, 0, 1); return w - self.einzug(np.minimum(x, xe), z) - c * (1 - t) ** 2.2

    # -------------------------------------------------------------- Band
    def _naechster(self, x, z):
        """Nächster Punkt des Mittelschnitts: Abstand (außen positiv) und Bogenlänge."""
        x, z = np.asarray(x, float).ravel(), np.asarray(z, float).ravel(); G = self.P[::12]; out = np.empty(len(x)); s = np.empty(len(x))
        for a in range(0, len(x), 6000):
            q = np.stack([x[a:a + 6000], z[a:a + 6000]], 1); i = np.argmin(((q[:, None] - G[None]) ** 2).sum(-1), 1) * 12; i = np.clip(i, 0, len(self.P) - 1); t = ((q - self.P[i]) * np.stack([-self.N[i, 1], self.N[i, 0]], 1)).sum(1)
            sm = self.S[i] + t; px = np.stack([np.interp(sm, self.S, self.P[:, k]) for k in (0, 1)], 1); n = np.stack([np.interp(sm, self.S, self.N[:, k]) for k in (0, 1)], 1); out[a:a + 6000] = ((q - px) * n).sum(1); s[a:a + 6000] = sm
        return out, s

    def _bei(self, s, y):
        """Punkt des Bandes zur Bogenlänge s und Querlage y: (x, z)."""
        d = self.tiefe(y, np.interp(s, self.S, self.R)); return np.interp(s, self.S, self.P[:, 0]) - np.interp(s, self.S, self.N[:, 0]) * d, np.interp(s, self.S, self.P[:, 1]) - np.interp(s, self.S, self.N[:, 1]) * d

    def _teilen(self, f, lo, hi, n=40):
        for _ in range(n): m = (lo + hi) / 2; g = f(m); lo = np.where(g, m, lo); hi = np.where(g, hi, m)
        return (lo + hi) / 2

    def x_vorn(self, y, z):
        """x der Kopffläche in der Stirnansicht."""
        y, z = np.broadcast_arrays(np.abs(np.asarray(y, float)), np.asarray(z, float)); s = self._teilen(lambda m: self._bei(m, y)[1] < z, np.zeros(y.shape), np.full(y.shape, self.S[-1])); x = self._bei(s, y)[0]
        seite = y > self.b_kante(z); xs = self._teilen(lambda m: self.Y(m, z) > y, np.full(y.shape, 10.55), self.x_kante(z)); return np.where(seite, xs, x)

    def y_seite(self, x, z):
        """halbe Breite der Kopffläche in der Seitenansicht."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); y = np.array(self.Y(x, z)); m = x > self.x_kante(z)
        if m.any(): d, s = self._naechster(x[m], z[m]); R = np.interp(s, self.S, self.R); y[m] = np.sqrt(np.maximum(R * R - (R + np.minimum(d, 0)) ** 2, 0))
        return y

    def z_oben(self, x, y):
        """Höhe der Kopffläche in der Draufsicht."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.abs(np.asarray(y, float))); s = self._teilen(lambda m: self._bei(m, y)[0] > x, np.zeros(x.shape), np.full(x.shape, self.S[-1])); z = self._bei(s, y)[1]
        zs = self._teilen(lambda m: self.Y(x, m) > y, np.full(x.shape, 2.5), np.full(x.shape, MA.Z_TRAUF)); return np.where(y > self.b_kante(np.minimum(z, MA.Z_TRAUF)), zs, z)

    def normale(self, P):
        """Flächennormale an Punkten (N, 3) auf der Kopffläche; an der Kante weich überblendet."""
        P = np.asarray(P, float); q = P.reshape(-1, 3); x, z = q[:, 0], q[:, 2]; sg = np.where(q[:, 1] < 0, -1.0, 1.0); y = np.abs(q[:, 1]); d, s = self._naechster(x, z); R = np.interp(s, self.S, self.R); n = np.stack([np.interp(s, self.S, self.N[:, k]) for k in (0, 1)], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True); a = np.stack([n[:, 0], y / np.sqrt(np.maximum(R * R - y * y, 1e-6)), n[:, 1]], 1); a /= np.linalg.norm(a, axis=1, keepdims=True); db = d + self.tiefe(y, R); h = 2.5e-3; zc = np.minimum(z, MA.Z_TRAUF - h)
        g = np.stack([self.Y(x - h, zc) - self.Y(x + h, zc), np.full(len(x), 2 * h), self.Y(x, zc - h) - self.Y(x, zc + h)], 1); g /= np.linalg.norm(g, axis=1, keepdims=True); ds = (y - self.Y(x, zc)) * g[:, 1]
        w = sanft(0.5 + (db - ds) / 0.028)[:, None]; m = w * a + (1 - w) * g; m /= np.linalg.norm(m, axis=1, keepdims=True); m[:, 1] *= sg; return m.reshape(P.shape)
