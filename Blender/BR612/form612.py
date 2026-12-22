"""Grundform der Baureihe 612: Wagenquerschnitt und Kopffläche.

Koordinaten eines Wagens (Meter): x nach vorn (Führerstand bei +x), y nach links, z nach oben, z = 0 ist
Schienenoberkante (SO). Hier wird x ab der Kupplungsebene gezählt (x <= 0, nach hinten negativ).

Querschnitt ("Rohr"): Seitenwand w(z) mit Knick in 1,99 m Höhe (beide Hälften ziehen leicht ein, Platz für die
Neigetechnik) und flach gewölbtes Dach mit runder Schulter.

Kopf: abgerundeter Schnitt aus einer schrägen Frontfläche x_f(y, z) und dem Rohr:
    rho(y, z)^N + (1 - d / A)^M = 1,   d = x_f(y, z) - x   (Tiefe hinter der Frontfläche)
rho ist der Anteil des Punktes am Querschnitt (0 = Mitte, 1 = Außenhaut), A die Tiefe der Rundung und N, M ihre
Völligkeit; A und N hängen von der Lage am Umfang ab (unten, Seite, Schulter, Dach).
Die Zahlen stammen aus einem gemeinsamen Ausgleich über fünf Fotos (siehe README).
"""
import math
import numpy as np

Z1 = 2.20                      # darüber zählt rho strahlenförmig um (0, Z1), darunter waagerecht


def pchip(xs, ys):
    """Monotone kubische Interpolation (Fritsch-Carlson), außerhalb linear fortgesetzt."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros_like(ys); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * h[i] + h[i - 1]; w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        x = np.asarray(x, float); xc = np.clip(x, xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, xc) - 1, 0, len(xs) - 2); t = (xc - xs[i]) / h[i]
        y = ((2 * t + 1) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
             + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
        return y + np.where(x < xs[0], (x - xs[0]) * m[0], 0) + np.where(x > xs[-1], (x - xs[-1]) * m[-1], 0)
    return f


# ------------------------------------------------------------------- Querschnitt
Z_KNICK = 1.99
SEITE_Z = [0.20, 0.40, 0.63, 1.00, 1.40, 1.70, 1.94, 1.99, 2.04, 2.30, 2.85, 3.33]
SEITE_W = [1.262, 1.305, 1.335, 1.368, 1.399, 1.417, 1.4255, 1.426, 1.4235, 1.407, 1.3705, 1.339]
DACH_Y = [1.339, 1.330, 1.305, 1.255, 1.165, 1.030, 0.85, 0.60, 0.30, 0.0]
DACH_Z = [3.330, 3.4206, 3.5215, 3.628, 3.735, 3.827, 3.902, 3.960, 3.991, 3.998]
Z_DACH = DACH_Z[-1]
SEITE_W_KOPF = [1.137, 1.230, 1.310] + SEITE_W[3:]      # Kopf: Schürze zieht unten stärker ein
W_SEITE = pchip(SEITE_Z, SEITE_W)

FRONT_Z = [0.28, 0.60, 0.90, 1.17, 1.43, 1.60, 1.75, 2.20, 3.00, 3.60]
FRONT_X = [-0.635, -0.362, -0.210, -0.181, -0.196, -0.236, -0.294, -0.506, -0.854, -1.228]
WOELB = [0.038, -0.017]        # Grundrisswölbung unten (z < 1,5) und an der Scheibe: x_f fällt mit WOELB * y^2
KEHLE = (0.036, 1.775, 0.105)  # flache Kehle zwischen Stoßfänger und Maske: Tiefe, Höhe, halbe Breite
# Stützstellen am Umfang: unten (z = 0,5), Seite (1,5), Seite (2,2), Schulter (60 Grad), Dachmitte (90 Grad)
RUND_A = [0.973, 1.036, 1.166, 0.272, 0.409]
RUND_N = [3.17, 4.52, 7.15, 6.34, 2.71]
RUND_M = 2.09


class Form:
    def __init__(self, front_x=None, woelb=None, a=None, n=None, m=None, dach_z=None, seite_w=None):
        self.xf0 = pchip(FRONT_Z, front_x if front_x is not None else FRONT_X)
        self.cw = woelb if woelb is not None else WOELB
        self.A = np.asarray(a if a is not None else RUND_A, float); self.N = np.asarray(n if n is not None else RUND_N, float)
        self.M = RUND_M if m is None else m
        self.w = pchip(SEITE_Z, SEITE_W_KOPF if seite_w is None else seite_w)
        dz = DACH_Z if dach_z is None else dach_z
        zs = np.linspace(Z1, SEITE_Z[-1], 40)
        P = np.vstack([np.stack([self.w(zs), zs], 1), np.stack([DACH_Y[1:], dz[1:]], 1)])
        psi = np.arctan2(P[:, 1] - Z1, P[:, 0]); self._rc = pchip(psi, np.hypot(P[:, 0], P[:, 1] - Z1))

    # Lage am Umfang als stetige Zahl q: z - Z1 (<= 0) unten, Winkel psi (0..pi/2) oben
    def _q(self, y, z):
        return np.where(z < Z1, z - Z1, np.arctan2(np.maximum(z - Z1, 0), np.maximum(np.abs(y), 1e-9)))

    _QK = np.array([0.5 - Z1, 1.5 - Z1, 0.0, math.radians(60), math.radians(90)])

    def rund(self, q):
        """A und N an der Umfangslage q (geglättet)."""
        i = np.clip(np.searchsorted(self._QK, q) - 1, 0, len(self._QK) - 2)
        t = np.clip((q - self._QK[i]) / (self._QK[i + 1] - self._QK[i]), 0, 1); t = t * t * (3 - 2 * t)
        return self.A[i] * (1 - t) + self.A[i + 1] * t, self.N[i] * (1 - t) + self.N[i + 1] * t

    def rand(self, q):
        """Punkt der Außenhaut (|y|, z) des Rohrs an der Umfangslage q."""
        q = np.asarray(q, float); r = self._rc(np.maximum(q, 0))
        return np.where(q < 0, self.w(q + Z1), r * np.cos(q)), np.where(q < 0, q + Z1, Z1 + r * np.sin(q))

    def rho(self, y, z):
        y = np.abs(np.asarray(y, float)); z = np.asarray(z, float)
        q = self._q(y, z)
        return np.where(z < Z1, y / self.w(z), np.hypot(y, z - Z1) / self._rc(np.maximum(q, 0))), q

    def front(self, y, z):
        """Unverrundete Frontfläche."""
        z = np.asarray(z, float); t = np.clip((z - 1.4) / 0.8, 0, 1); t = t * t * (3 - 2 * t)
        b = np.clip((1.02 - np.abs(y)) / 0.36, 0, 1); b = b * b * (3 - 2 * b)          # Absatz unter der Maske, läuft zu den Ecken aus
        return self.xf0(z) - (self.cw[0] * (1 - t) + self.cw[1] * t) * np.square(y) - KEHLE[0] * b * np.exp(-np.square((z - KEHLE[1]) / KEHLE[2]))

    def x_vorn(self, y, z):
        """x der Kopffläche in der Frontansicht (y, z); NaN außerhalb des Querschnitts."""
        rho, q = self.rho(y, z); A, N = self.rund(q)
        a = np.power(np.clip(1 - np.power(np.minimum(rho, 1), N), 0, None), 1 / self.M)
        return np.where(rho <= 1, self.front(y, z) - A * (1 - a), np.nan)

    def F(self, x, y, z):
        """Außen > 0, innen < 0 (stetig, für Schnitt mit Strahlen und für Normalen)."""
        rho, q = self.rho(y, z); A, N = self.rund(q); a = np.clip(1 - (self.front(y, z) - x) / A, 0, None)
        return np.power(np.power(rho, N) + np.power(a, self.M), 1 / N) - 1

    def netz(self, nq=130, nt=46, hinten=(-2.0, -2.6, -3.2)):
        """Punkte der Kopffläche (halbe Seite y >= 0) als Feld (nq, nt, 3) – für Umrisse."""
        q = np.concatenate([np.linspace(0.30 - Z1, 0, nq // 2, endpoint=False), np.linspace(0, math.pi / 2, nq - nq // 2)])
        yr, zr = self.rand(q); A, N = self.rund(q); t = np.linspace(0, math.pi / 2, nt)
        a = np.sin(t)[None, :] ** (2 / self.M); rho = np.power(np.clip(1 - np.power(a, self.M), 0, 1), 1 / N[:, None])
        y = rho * yr[:, None]; z = np.where(q[:, None] < 0, zr[:, None], Z1 + rho * (zr[:, None] - Z1)); x = self.front(y, z) - A[:, None] * (1 - a)
        P = np.stack([x, y, z], -1); H = [np.stack([np.full(nq, h), yr, zr], -1)[:, None] for h in hinten]
        return np.concatenate(H[::-1] + [P], 1)
