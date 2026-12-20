"""Wagenkasten und Kopf des Alstom Coradia Continental (DB-Baureihe 1440) als glatte Flächen.

Koordinaten (Meter, Blender): x nach vorn (Fahrtrichtung, Führerstand bei +x), y nach links,
z nach oben; z = 0 ist Schienenoberkante (SO). Jeder Wagen hat seinen Ursprung in der Mitte zwischen
seinen beiden Drehzapfen.

Wagenkasten (Stahl/Alu): Seitenwände als Fläche über (u, z) mit u = x (rechte Seite, y < 0) bzw.
u = -x (linke Seite), dazu eine gewölbte Dachfläche über der Dachkante.

Kopf (GFK-Kopfmodul vor der Kopfnaht): Fläche über (u, z):
  z = Höhe über SO,
  u = Umfangskoordinate im Grundriss, -L .. +L (0 = Frontmitte, -L = rechte Seite an der Kopfnaht,
      +L = linke Seite an der Kopfnaht), u/L = Bogenlänge auf der Kopfkontur der Höhe z.
  Für jede Höhe z ist die Kontur eine Superellipse (Frontmitte d_f(z) hinter der Kupplungsebene,
  Eckentiefe a(z), halbe Breite w_k(z), Exponent n(z)), die tangential in die gerade Seite übergeht.
  Über der Kopfkontur in Z_KOPF schließt eine gewölbte Haube an.
Formen auf der Front werden in der Frontansicht (y, z) beschrieben (uz_front), Formen auf der Seite
in (x, z) (u_side).

Maße: Datenblätter (Länge, Breite, Raddurchmesser, Achsstände) und zwei Fotos mit gelösten Kameras
(siehe abgleich.py und README): Seitenhöhen aus "S-Bahn Nürnberg 01", Front aus der Überführungsfahrt
an der Forstbrücke (1440 038).
"""
import math
import numpy as np

# ------------------------------------------------------------------- Hauptmaße (Datenblatt)
BREITE = 2.92                  # Wagenkastenbreite (Datenblatt)
HB = BREITE / 2
L_END = 20.25                  # Endwagen: Kupplungsebene bis Jakobs-Drehzapfen  (2 x 20,25 + 16,4 = 56,9 m)
L_MITTE = 16.40                # Mittelwagen: Drehzapfenabstand (73,3 - 56,9 = 16,4 m)
DZ_END = 15.55                 # Endwagen: Drehzapfenabstand Enddrehgestell - Jakobsdrehgestell
SPALT = 0.19                   # Wagenkastenende bis Drehzapfenebene (Übergang)
RAD_D = 0.85                   # Raddurchmesser neu
ACHS_END = 2.44                # Achsstand Enddrehgestell
ACHS_JAK = 2.70                # Achsstand Jakobsdrehgestell
EINSTIEG = 0.80                # Fußboden im Einstieg über SO
KOPFNAHT = 2.95                # Kopfnaht (Ende des Kopfmoduls) hinter der Kupplungsebene (Foto: 2,92..2,96)

# ------------------------------------------------------------------- Querschnitt (Seite)
Z_SCHUERZE = 0.66              # Unterkante Seitenschürze zwischen den Drehgestellen (Foto: 0,64..0,72)
Z_KASTEN_U = 0.95              # Unterkante Seitenwand über den Drehgestellen (= Bandunterkante)
Z_DACHKANTE = 3.54             # Ende der Seitenrundung (Übergang in die Dachfläche; Foto-Umriss 3,53)
Z_FIRST = 3.74                 # Dachmitte (Wagenkasten, ohne Dachgeräte)


def _smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pchip(xs, ys):
    """Monotone kubische Interpolation (Fritsch-Carlson), vektorisiert."""
    xs = np.asarray(xs, float)
    ys = np.asarray(ys, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0
        else:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x):
        x = np.clip(np.asarray(x, float), xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
        t = (x - xs[i]) / h[i]
        h00 = (2 * t + 1) * (1 - t) ** 2
        h10 = t * (1 - t) ** 2
        h01 = t * t * (3 - 2 * t)
        h11 = t * t * (t - 1)
        return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]
    return f


# Seitenprofil: halbe Breite über der Höhe (ohne Dachrundung). Unten zieht die Schürze ein, das
# Fensterband ist leicht eingezogen (Fotos: Seitenwand unten senkrecht, oben leicht geneigt).
_W_SEITE = pchip(
    [0.36, 0.50, 0.66, 0.80, 1.00, 1.30, 1.80, 2.40, 2.80, 3.10, 3.40],
    [HB - 0.110, HB - 0.075, HB - 0.040, HB - 0.010, HB, HB, HB - 0.002, HB - 0.006, HB - 0.012, HB - 0.020, HB - 0.030])

DACH_R = 0.25                  # Radius der Dachrundung an der Seite
DACH_WINKEL = 72.0             # Rundung endet tangential in der gewölbten Dachfläche
Z_RUND = Z_DACHKANTE - DACH_R * math.sin(math.radians(DACH_WINKEL))   # Beginn der Rundung (~3,30)


def _round_in(z, zs, r, ang_end=DACH_WINKEL):
    """Einzug durch eine Kreisrundung ab zs mit Radius r (bis zum Endwinkel ang_end gegen die Senkrechte)."""
    t = np.clip(np.asarray(z, float) - zs, 0, r * math.sin(math.radians(ang_end)))
    return r - np.sqrt(np.maximum(r * r - t * t, 0))


def w_side(z):
    """Halbe Breite der Seitenwand des Wagenkastens inkl. Dachrundung."""
    z = np.asarray(z, float)
    return _W_SEITE(np.minimum(z, 3.40)) - np.where(z > 3.40, (z - 3.40) * 0.04, 0) - _round_in(z, Z_RUND, DACH_R)


W_DACHKANTE = float(w_side(Z_DACHKANTE))


def dach_z(y):
    """Dachfläche des Wagenkastens (gewölbt) über der Dachkante: Höhe in Abhängigkeit von |y|."""
    t = np.clip(np.abs(np.asarray(y, float)) / W_DACHKANTE, 0, 1)
    return Z_DACHKANTE + (Z_FIRST - Z_DACHKANTE) * (1 - t ** 2)


def seite_normal(z, side):
    """Normale der Seitenwand (Querschnitt) bei Höhe z; side +1 links, -1 rechts."""
    e = 1e-4
    z = np.asarray(z, float)
    dw = (w_side(np.minimum(z + e, Z_DACHKANTE)) - w_side(np.maximum(z - e, Z_SCHUERZE - 0.4))) / (
        np.minimum(z + e, Z_DACHKANTE) - np.maximum(z - e, Z_SCHUERZE - 0.4))
    n = np.stack([np.zeros_like(z), side * np.ones_like(z), -dw], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


class Seite:
    """Seitenwand eines Wagenkastens zwischen x0 und x1 (x0 < x1); side +1 links, -1 rechts.
    u = side * -x ... einfacher: Fläche über (x, z)."""

    def __init__(self, side):
        self.side = side

    def surface(self, x, z):
        x = np.asarray(x, float)
        z = np.asarray(z, float)
        x, z = np.broadcast_arrays(x, z)
        return np.stack([x, self.side * w_side(z), z], axis=-1)

    def normal(self, x, z):
        x = np.asarray(x, float)
        z = np.asarray(z, float)
        x, z = np.broadcast_arrays(x, z)
        n = seite_normal(z, self.side)
        top = z >= Z_DACHKANTE - 1e-6
        if np.any(top):
            a = math.radians(90 - DACH_WINKEL)
            n[top] = (0, self.side * math.sin(a), math.cos(a))
        return n

    def place(self, x, z, off=0.0):
        return self.surface(x, z) + self.normal(x, z) * np.asarray(off, float)[..., None] if not np.isscalar(off) \
            else self.surface(x, z) + self.normal(x, z) * off


def grid_z_seite(step=0.05, z0=None):
    z0 = Z_SCHUERZE - 0.05 if z0 is None else z0
    lo = np.arange(z0, Z_RUND, step)
    top = Z_RUND + (Z_DACHKANTE - Z_RUND) * np.sin(np.linspace(0, math.pi / 2, 14))
    return np.unique(np.concatenate([lo, top]))


# ------------------------------------------------------------------- Kopf
Z_KOPF_U = 0.61                # Unterkante Kopfschürze (Foto 1440 038: 0,61)
Z_KOPF = 3.99                  # Oberkante der Kopfkontur (Haube darüber)
Z_HAUBE = 4.03                 # höchster Punkt der Haube (Gitter oben bei 3,975 auf der Haubenschräge)

# Frontmitte: Abstand hinter der Kupplungsebene über der Höhe (Fotos 1440 027/038):
#   Schürze, senkrechtes Gesicht mit DB-Keks (0,95), Kinn, um ~33° geneigte Scheibe, Haube.
KOPF_Z = [0.61, 0.70, 0.95, 1.20, 1.45, 1.70, 1.95, 2.10, 2.27, 2.60, 3.00, 3.30, 3.467, 3.57, 3.68, 3.80, 3.90, 3.96, 3.99]
KOPF_DF = [0.99, 0.965, 0.95, 0.95, 0.95, 0.96, 1.01, 1.06, 1.14, 1.36, 1.62, 1.82, 1.95, 2.02, 2.10, 2.20, 2.33, 2.48, 2.65]
# halbe Breite des Kopfes an der Naht: unten bündig mit dem Wagenkasten, oben höher und breiter
KOPF_WZ = [0.61, 0.80, 1.00, 1.30, 1.80, 2.40, 2.80, 3.10, 3.30, 3.45, 3.56, 3.66, 3.78, 3.86, 3.93, 3.99]
KOPF_W = [HB - 0.06, HB - 0.010, HB, HB, HB - 0.002, HB - 0.006, HB - 0.012, HB - 0.022, HB - 0.036,
          HB - 0.058, HB - 0.088, HB - 0.128, HB - 0.195, HB - 0.27, HB - 0.37, HB - 0.50]
# Eckentiefe (wie weit die Rundung im Grundriss nach hinten reicht) und Exponent
KOPF_AZ = [0.61, 1.00, 1.50, 2.00, 2.30, 2.80, 3.30, 3.60, 3.93]
KOPF_A = [0.95, 0.98, 1.00, 1.02, 1.02, 1.00, 1.02, 1.10, 1.25]
KOPF_N = [2.3, 2.35, 2.4, 2.4, 2.35, 2.3, 2.25, 2.2, 2.2]

_DF = pchip(KOPF_Z, KOPF_DF)
_WK = pchip(KOPF_WZ, KOPF_W)
_KA = pchip(KOPF_AZ, KOPF_A)
_KN = pchip(KOPF_AZ, KOPF_N)

# Charakterlinie: Knick vom Leuchtenauge schräg nach oben hinten bis zur Haubenkante (Fotos 1440 027/038).
# Lage in der Frontansicht (|y| über z) und Höhe des Grats (Auswölbung der Kontur an der Knickstelle).
KNICK_Z = [1.90, 2.08, 2.40, 2.90, 3.30, 3.50, 3.62, 3.70]
KNICK_Y = [0.96, 1.01, 1.10, 1.20, 1.26, 1.28, 1.29, 1.29]
KNICK_D = [0.0, 0.022, 0.034, 0.036, 0.030, 0.020, 0.008, 0.0]
KNICK_H = 0.38                 # halbe Breite des Grats entlang der Kontur
_KY = pchip(KNICK_Z, KNICK_Y)
_KD = pchip(KNICK_Z, KNICK_D)


def w_kopf(z):
    return _WK(z)


class Kopf:
    """Außenhaut des Kopfmoduls. x_k: Kupplungsebene (wagenlokal); der Kopf reicht bis zur Kopfnaht."""

    def __init__(self, x_k, nz=420, nt=640):
        self.x_k = x_k
        self.x_naht = x_k - KOPFNAHT
        self.L = 3.5                     # Parameterlänge des halben Kopfes
        self.z_bot = Z_KOPF_U
        self.z_top = Z_KOPF
        self._table(nz, nt)

    def _contour(self, z, m=2500):
        """Halbe Kontur (links, y >= 0) bei Höhe z von der Frontmitte bis zur Kopfnaht."""
        xf = self.x_k - _DF(z)
        a = _KA(z)
        n = _KN(z)
        w = _WK(z)
        th = np.linspace(0, math.pi / 2, m)
        p = 2.0 / n
        xe = (xf - a) + a * np.abs(np.cos(th)) ** p
        ye = w * np.abs(np.sin(th)) ** p
        x_end = xf - a
        if x_end > self.x_naht:
            xs = np.linspace(x_end, self.x_naht, max(2, int((x_end - self.x_naht) / 0.005)))[1:]
            xe = np.concatenate([xe, xs])
            ye = np.concatenate([ye, np.full(len(xs), w)])
        else:
            keep = xe >= self.x_naht
            xe, ye = np.append(xe[keep], self.x_naht), np.append(ye[keep], w)
        # Grat der Charakterlinie: Auswölbung (1 - |s - s_k|/h)^2 entlang der Normalen
        dmax = float(_KD(z)) if KNICK_Z[0] < z < KNICK_Z[-1] else 0.0
        self._knick_k = None
        if dmax > 1e-4:
            sarc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xe), np.diff(ye)))])
            yk = float(_KY(z))
            k = int(np.argmin(np.abs(ye - yk) + (ye > yk + 0.2) * 10))
            sk = sarc[k]
            tx = np.gradient(xe)
            ty = np.gradient(ye)
            ln = np.hypot(tx, ty)
            nx, ny = ty / ln, -tx / ln          # Außennormale (Kontur läuft von der Mitte nach +y/-x)
            if nx[0] < 0:
                nx, ny = -nx, -ny
            t = np.clip(1 - np.abs(sarc - sk) / KNICK_H, 0, 1)
            bump = dmax * t * t
            xe = xe + nx * bump
            ye = ye + ny * bump
            self._knick_k = k
        return xe, ye

    def _table(self, nz, nt):
        zs = np.concatenate([np.linspace(self.z_bot, 3.75, int(nz * 0.8)),
                             3.75 + (self.z_top - 3.75) * np.sin(np.linspace(0, math.pi / 2, nz - int(nz * 0.8) + 1))[1:]])
        self.tz = zs
        tt = np.linspace(0, 1, nt)
        X = np.zeros((len(zs), nt))
        Y = np.zeros((len(zs), nt))
        knick = np.full(len(zs), np.nan)
        for i, z in enumerate(zs):
            xe, ye = self._contour(z)
            d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xe), np.diff(ye)))])
            if self._knick_k is not None:
                knick[i] = d[self._knick_k] / d[-1]
            d /= d[-1]
            X[i] = np.interp(tt, d, xe)
            Y[i] = np.interp(tt, d, ye)
        self.tX, self.tY, self.tt = X, Y, tt
        self.tknick = knick

    def _lookup(self, t, z):
        zs = self.tz
        z = np.clip(z, zs[0], zs[-1])
        i = np.clip(np.searchsorted(zs, z) - 1, 0, len(zs) - 2)
        fz = np.clip((z - zs[i]) / (zs[i + 1] - zs[i]), 0, 1)
        nt = len(self.tt)
        tf = np.clip(t, 0, 1) * (nt - 1)
        j = np.clip(np.floor(tf).astype(int), 0, nt - 2)
        ft = tf - j

        def bl(T):
            return ((1 - fz) * ((1 - ft) * T[i, j] + ft * T[i, j + 1]) + fz * ((1 - ft) * T[i + 1, j] + ft * T[i + 1, j + 1]))
        return bl(self.tX), bl(self.tY)

    def surface(self, u, z):
        u = np.asarray(u, float)
        z = np.asarray(z, float)
        u, z = np.broadcast_arrays(u, z)
        x, y = self._lookup(np.abs(u) / self.L, z)
        return np.stack([x, np.sign(u) * y, z], axis=-1)

    def u_knick(self, z):
        """u-Lage der Charakterlinie (links, > 0) bei Höhe z; NaN, wo es keinen Knick gibt."""
        z = np.asarray(z, float)
        ok = ~np.isnan(self.tknick)
        out = np.interp(z, self.tz[ok], self.tknick[ok]) * self.L
        zmin, zmax = self.tz[ok].min(), self.tz[ok].max()
        return np.where((z >= zmin) & (z <= zmax), out, np.nan)

    def knick_linie(self, side, n=80):
        """Charakterlinie als Polylinie (u, z)."""
        ok = ~np.isnan(self.tknick)
        zs = np.linspace(self.tz[ok].min(), self.tz[ok].max(), n)
        return np.stack([side * self.u_knick(zs), zs], 1)

    def normal(self, u, z, eps=2e-4, zone=None):
        """zone: None (automatisch), 'front' oder 'side' – an der Charakterlinie einseitig ableiten."""
        u = np.asarray(u, float)
        z = np.asarray(z, float)
        u, z = np.broadcast_arrays(u, z)
        u_lo = np.clip(u - eps, -self.L, self.L)
        u_hi = np.clip(u + eps, -self.L, self.L)
        # einseitig an der Charakterlinie, damit der Knick scharf bleibt
        uk = self.u_knick(z)
        has = ~np.isnan(uk)
        if np.any(has):
            au = np.abs(u)
            near = has & (np.abs(au - np.where(has, uk, 0)) < 3 * eps)
            if zone == "front":
                front = near
            elif zone == "side":
                front = np.zeros_like(near)
            else:
                front = near & (au <= np.where(has, uk, 0))
            side_ = near & ~front
            sg = np.sign(u)
            sg[sg == 0] = 1
            # vorn: Stützstellen bei kleinerem |u|, seitlich bei größerem |u|
            u_lo = np.where(front & (sg > 0), u - 2 * eps, np.where(side_ & (sg < 0), u - 2 * eps, u_lo))
            u_hi = np.where(front & (sg > 0), u, np.where(side_ & (sg < 0), u, u_hi))
            u_lo = np.where(front & (sg < 0), u, np.where(side_ & (sg > 0), u, u_lo))
            u_hi = np.where(front & (sg < 0), u + 2 * eps, np.where(side_ & (sg > 0), u + 2 * eps, u_hi))
        du = (self.surface(u_hi, z) - self.surface(u_lo, z))
        zlo = np.maximum(z - eps, self.z_bot)
        zhi = np.minimum(z + eps, self.z_top)
        dz = self.surface(u, zhi) - self.surface(u, zlo)
        n = np.cross(du, dz)
        ln = np.linalg.norm(n, axis=-1, keepdims=True)
        return n / np.maximum(ln, 1e-12)

    def place(self, u, z, off=0.0, zone=None):
        P = self.surface(u, z)
        n = self.normal(u, z, zone=zone)
        off = np.asarray(off, float)
        return P + n * (off[..., None] if off.ndim else off)

    def front_zone(self):
        """Fläche (u, z) zwischen den beiden Charakterlinien (Front); außerhalb die Seiten."""
        if getattr(self, "_fz", None) is not None:
            return self._fz
        from shapely.geometry import Polygon
        l = self.knick_linie(1, 120)
        r = self.knick_linie(-1, 120)
        z0, z1 = l[0, 1], l[-1, 1]
        ring = np.vstack([r, l[::-1], [[l[0, 0], self.z_bot - 0.2], [r[0, 0], self.z_bot - 0.2]]])
        # oben und unten offen lassen: über z1 und unter z0 zählt alles zur Front (kein Knick)
        top = np.array([[r[-1, 0], self.z_top + 0.2], [l[-1, 0], self.z_top + 0.2]])
        ring = np.vstack([[[r[0, 0], self.z_bot - 0.2]], r, [[r[-1, 0], self.z_top + 0.2]], [[l[-1, 0], self.z_top + 0.2]],
                          l[::-1], [[l[0, 0], self.z_bot - 0.2]]])
        self._fz = Polygon(ring).buffer(0)
        return self._fz

    # ---------------------------------------------------------- Umrechnungen
    def uz_front(self, y, z):
        """Frontansicht (y, z) -> u (Umkehrung der Tabelle je Höhe)."""
        y = np.atleast_1d(np.asarray(y, float))
        z = np.atleast_1d(np.asarray(z, float))
        y, z = np.broadcast_arrays(y, z)
        out = np.empty(y.shape)
        tt = self.tt
        for k in np.ndindex(y.shape):
            _, Yrow = self._lookup(tt, np.full(len(tt), z[k]))
            ay = abs(y[k])
            t = np.interp(ay, Yrow, tt) if ay < Yrow[-1] else 1.0
            out[k] = math.copysign(t * self.L, y[k]) if y[k] != 0 else 0.0
        return out

    def uz_side(self, x, z, side):
        """Seitenansicht (x, z) auf dem Kopf -> u (über die Kontur je Höhe)."""
        x = np.atleast_1d(np.asarray(x, float))
        z = np.atleast_1d(np.asarray(z, float))
        x, z = np.broadcast_arrays(x, z)
        out = np.empty(x.shape)
        tt = self.tt
        for k in np.ndindex(x.shape):
            Xrow, _ = self._lookup(tt, np.full(len(tt), z[k]))
            # X fällt von der Frontmitte zur Naht monoton
            t = np.interp(-x[k], -Xrow, tt)
            out[k] = side * t * self.L
        return out

    def front_poly(self, coords, step=0.01):
        """Polygonzug (y, z) der Frontansicht -> Punkte (u, z)."""
        from bau import densify_ring
        c = densify_ring(np.asarray(coords, float), step)
        return np.stack([self.uz_front(c[:, 0], c[:, 1]), c[:, 1]], axis=1)

    def side_poly(self, coords, side, step=0.01):
        from bau import densify_ring
        c = densify_ring(np.asarray(coords, float), step)
        return np.stack([self.uz_side(c[:, 0], c[:, 1], side), c[:, 1]], axis=1)

    def grid_u(self, step=0.025):
        return np.arange(-self.L, self.L + 1e-9, step)

    def grid_z(self, step=0.04):
        lo = np.arange(self.z_bot, 3.75, step)
        top = 3.75 + (self.z_top - 3.75) * np.sin(np.linspace(0, math.pi / 2, 12))
        return np.unique(np.concatenate([lo, top]))

    def haube_kontur(self, n=400):
        """Kontur der Haube (oberste Kopfkontur) als (x, y)-Polygon, offen zur Naht."""
        u = np.linspace(-self.L, self.L, n)
        P = self.surface(u, np.full(n, self.z_top))
        return P[:, :2]

    def haube_z(self, x, y):
        """Haube über der obersten Kontur: Höhe über Abstand zum Rand (gewölbt)."""
        import shapely
        from shapely.geometry import Polygon, Point
        poly = Polygon(np.vstack([self.haube_kontur(), [[self.x_naht - 0.01, -2], [self.x_naht - 0.01, 2]]])).buffer(0)
        ring = shapely.geometry.LineString(self.haube_kontur())
        pts = shapely.points(np.stack([x, y], axis=-1))
        d = shapely.distance(pts, ring)
        w0 = 0.9
        f = 1 - np.clip(1 - d / w0, 0, 1) ** 2
        return Z_KOPF + (Z_HAUBE - Z_KOPF) * f
