"""Karosseriefläche des IVECO Crossway LE Line 12 m (Modell ab 2024, "Facelift").

Maße nach Iveco-Datenblatt (CROSSWAY LE Line, Diesel C9):
  Länge 12 050 mm, Breite 2 550 mm, Radstand 6 030 mm,
  Überhang vorn 2 725 mm / hinten 3 295 mm, Höhe 3 140 mm (3 210 mm über Klimaanlage).

Koordinaten (Meter): x nach vorn, y nach links, z nach oben, Ursprung Boden-Mitte.
Rechte Seite (Türseite) ist y < 0.

Die Außenhaut wird als glatte Fläche P(u, z) beschrieben:
  z  = Höhe über Boden,
  u  = abgewickelte Umfangskoordinate (gegen den Uhrzeigersinn von oben gesehen):
       rechte Seite      u = x                         (XR_C .. XF_C)
       Ecke vorn rechts  u = XF_C .. U2
       Front             u = U2 + (y + YC_F)           (U2 .. U3)
       Ecke vorn links   u = U3 .. U4
       linke Seite       u = U4 + (XF_C - x)           (U4 .. U5)
       Ecke hinten links u = U5 .. U6
       Heck              u = U6 + (YC_R - y)           (U6 .. U7)
       Ecke hinten rechts u = U7 .. U8
So lassen sich Fenster, Türen, Leuchten usw. als 2D-Formen in (u, z) beschreiben
und exakt auf die gekrümmte Haut legen.
"""
import numpy as np

# ---------------------------------------------------------------- Hauptmaße
LEN = 12.05
HW = 1.275                      # halbe Breite
X_FRONT = LEN / 2               # 6.025
X_REAR = -LEN / 2
AX_F = X_FRONT - 2.725          # Vorderachse  x = 3.300
AX_R = AX_F - 6.030             # Hinterachse  x = -2.730
WHEEL_R = 0.522                 # 295/80 R22.5
WHEEL_Z = 0.505                 # Radmitte (eingefedert)
ARCH_R = 0.615                  # Radausschnitt
Z_BOT = 0.30                    # Unterkante Schürze
Z_TOP = 3.08                    # Dachfläche (3.14 m mit Dachluken/Antenne, 3.21 m Klima)

# Ecken im Grundriss (Superellipsen)
XF_C = 5.45                     # Beginn Eckrundung vorn (auf der Seite)
XR_C = -5.70                    # Beginn Eckrundung hinten
AY_F = 0.32                     # Eckradius quer vorn
AY_R = 0.22                     # Eckradius quer hinten
N_F = 2.5                       # Superellipsen-Exponent
N_R = 2.6
BULGE_F = 0.055                 # Front im Grundriss gewölbt
BULGE_R = 0.03
YC_F = HW - AY_F                # 0.955
YC_R = HW - AY_R                # 1.055
CA_F = 0.55                     # Parameterlänge Ecke vorn
CA_R = 0.40

U_START = XR_C
U2 = XF_C + CA_F
U3 = U2 + 2 * YC_F
U4 = U3 + CA_F
U5 = U4 + (XF_C - XR_C)
U6 = U5 + CA_R
U7 = U6 + 2 * YC_R
U8 = U7 + CA_R
U_END = U8


def u_right(x):
    return x


def u_left(x):
    return U4 + (XF_C - x)


def u_front(y):
    return U2 + (y + YC_F)


def u_rear(y):
    return U6 + (YC_R - y)


# ---------------------------------------------------------------- Profile
def _pchip(xs, ys):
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


# Frontprofil in der Mitte (x über z): Stoßfänger, senkrechte Frontmaske, geneigte Scheibe
XF_OF_Z = _pchip(
    [0.30, 0.34, 0.40, 0.48, 0.60, 0.64, 0.80, 0.97, 1.00, 1.03, 1.15, 1.162, 1.30, 2.00, 2.60, 2.95, 3.08],
    [5.965, 6.008, 6.022, 6.025, 6.017, 6.016, 6.012, 6.000, 6.004, 6.000, 5.993, 5.980, 5.972, 5.895, 5.828, 5.785, 5.772])
# Heckprofil
XR_OF_Z = _pchip(
    [0.30, 0.40, 0.46, 0.60, 0.64, 1.40, 1.60, 2.20, 2.90, 3.08],
    [-5.93, -6.005, -6.025, -6.025, -6.012, -6.012, -6.010, -6.000, -5.985, -5.982])


def _smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def half_width(z):
    """Halbe Breite ohne Dach-/Bodenrundung: Fensterband leicht eingezogen."""
    z = np.asarray(z, float)
    return HW - 0.016 * _smooth(1.45, 2.86, z)


# Dachrundung: Startpunkt (z) und Radius je Richtung
ROOF_SIDE = (2.86, 0.22)
ROOF_FRONT = (2.93, 0.15)
ROOF_REAR = (2.93, 0.15)
BOT_R = (0.36, 0.06)            # Rundung zur Unterkante


def _round_off(z, zs, r):
    t = np.clip(np.asarray(z, float) - zs, 0, r)
    return r - np.sqrt(np.maximum(r * r - t * t, 0))


def _bot_off(z):
    zs, r = BOT_R
    t = np.clip(zs - np.asarray(z, float), 0, r)
    return r - np.sqrt(np.maximum(r * r - t * t, 0))


def rear_k(z):
    """Größe der hinteren Eckrundung (1 = volle Superellipse AX x AY_R). Heckfoto: unten (Leuchten,
    Stoßfänger) läuft das Heck fast flach bis an eine enge Ecke, oben am Fenster ist die Ecke runder."""
    return REAR_K_LOW + (REAR_K_HIGH - REAR_K_LOW) * _smooth(*REAR_K_Z, z)


REAR_K_LOW, REAR_K_HIGH = 0.2, 0.6      # Silhouette der linken Heckecke im Heckfoto (wm06)
REAR_K_Z = (1.75, 2.35)


def _rear_corner(s, axr, ayr, k):
    """Hintere Ecke als Weg vom Heckende (s = 0) zur Seite (s = 1): Heckfläche läuft um (1-k)*AY weiter,
    dann Superellipse k*AX x k*AY, dann die Seite um (1-k)*AX. Rückgabe (dx, dy) ab Heckende der Ecke
    (dx nach vorn, dy nach außen)."""
    ax, ay = k * axr, k * ayr
    a, c = (1 - k) * ayr, (1 - k) * axr
    arc = 0.80 * (ax + ay)                         # Bogenlänge der Superellipse (N ~ 2.6), genügt für die Teilung
    L = a + arc + c
    t = s * L
    dx = np.zeros_like(t)
    dy = np.zeros_like(t)
    m1 = t <= a
    dy[m1] = t[m1]
    m2 = (t > a) & (t <= a + arc)
    th = (t[m2] - a[m2]) / np.maximum(arc[m2], 1e-9) * np.pi / 2
    cc, ss = _se(th, N_R)
    dx[m2] = ax[m2] * (1 - cc)
    dy[m2] = a[m2] + ay[m2] * ss
    m3 = t > a + arc
    dx[m3] = ax[m3] + (t[m3] - a[m3] - arc[m3])
    dy[m3] = ayr[m3]
    return dx, dy


def _se(theta, n):
    c = np.cos(theta)
    s = np.sin(theta)
    return np.sign(c) * np.abs(c) ** (2 / n), np.abs(s) ** (2 / n)


def surface(u, z):
    """Punkt der Außenhaut für Parameter (u, z). Arrays gleicher Form -> (..., 3)."""
    u = np.asarray(u, float)
    z = np.asarray(z, float)
    u, z = np.broadcast_arrays(u, z)
    u = u.copy()
    # periodisch
    span = U_END - U_START
    u = np.where(u < U_START, u + span, u)
    u = np.where(u > U_END, u - span, u)

    ds = _round_off(z, *ROOF_SIDE)
    df = _round_off(z, *ROOF_FRONT)
    dr = _round_off(z, *ROOF_REAR)
    db = _bot_off(z)
    w = half_width(z) - ds - db
    xf = XF_OF_Z(z) - df - db
    xr = XR_OF_Z(z) + dr + db

    ycf = half_width(z) - AY_F                      # Eckmittelpunkt vorn (quer)
    ayf = np.maximum(w - ycf, 0.004)
    axf = np.maximum(xf - BULGE_F - XF_C, 0.004)
    ycr = half_width(z) - AY_R
    ayr = np.maximum(w - ycr, 0.004)
    axr = np.maximum(XR_C - (xr + BULGE_R), 0.004)

    x = np.zeros_like(u)
    y = np.zeros_like(u)

    m = u <= XF_C                                   # rechte Seite
    x[m] = u[m]
    y[m] = -w[m]

    m = (u > XF_C) & (u <= U2)                      # Ecke vorn rechts
    th = (1 - (u[m] - XF_C) / CA_F) * np.pi / 2
    c, s = _se(th, N_F)
    x[m] = XF_C + axf[m] * c
    y[m] = -(ycf[m] + ayf[m] * s)

    m = (u > U2) & (u <= U3)                        # Front
    t = (u[m] - U2) / (U3 - U2) * 2 - 1             # -1 .. 1
    y[m] = t * ycf[m]
    x[m] = xf[m] - BULGE_F * (1 - (1 - t * t) ** 2)

    m = (u > U3) & (u <= U4)                        # Ecke vorn links
    th = (u[m] - U3) / CA_F * np.pi / 2
    c, s = _se(th, N_F)
    x[m] = XF_C + axf[m] * c
    y[m] = ycf[m] + ayf[m] * s

    m = (u > U4) & (u <= U5)                        # linke Seite
    x[m] = XF_C - (u[m] - U4)
    y[m] = w[m]

    kr = rear_k(z)
    m = (u > U5) & (u <= U6)                        # Ecke hinten links
    dx, dy = _rear_corner(1 - (u[m] - U5) / CA_R, axr[m], ayr[m], kr[m])
    x[m] = XR_C - axr[m] + dx
    y[m] = ycr[m] + dy

    m = (u > U6) & (u <= U7)                        # Heck
    t = 1 - (u[m] - U6) / (U7 - U6) * 2             # 1 .. -1
    y[m] = t * ycr[m]
    x[m] = xr[m] + BULGE_R * (1 - (1 - t * t) ** 2)

    m = u > U7                                      # Ecke hinten rechts
    dx, dy = _rear_corner((u[m] - U7) / CA_R, axr[m], ayr[m], kr[m])
    x[m] = XR_C - axr[m] + dx
    y[m] = -(ycr[m] + dy)

    return np.stack([x, y, z], axis=-1)


def normal(u, z, eps=1e-4):
    """Außennormale (numerisch)."""
    u = np.asarray(u, float)
    z = np.asarray(z, float)
    pu = surface(u + eps, z) - surface(u - eps, z)
    zl = np.clip(z - eps, Z_BOT, Z_TOP)
    zh = np.clip(z + eps, Z_BOT, Z_TOP)
    pz = surface(u, zh) - surface(u, zl)
    n = np.cross(pu, pz)
    ln = np.linalg.norm(n, axis=-1, keepdims=True)
    bad = ln[..., 0] < 1e-12
    n = n / np.maximum(ln, 1e-12)
    if np.any(bad):
        n[bad] = [0, 0, 1]
    # an der Dachkante (z = Z_TOP) ist die Fläche waagrecht
    top = z >= Z_TOP - 1e-6
    if np.any(top):
        n[top] = [0, 0, 1]
    return n


def place(u, z, off=0.0):
    """Punkt auf der Haut, um off entlang der Normalen versetzt."""
    p = surface(u, z)
    off = np.asarray(off, float)
    if not np.any(off):
        return p
    return p + normal(u, z) * (off[..., None] if off.ndim else off)


def grid_lines_u():
    """Rasterlinien in u: fein in den Ecken, grob auf den geraden Seiten."""
    parts = [
        np.arange(U_START, XF_C, 0.25),
        np.linspace(XF_C, U2, 56),
        np.linspace(U2, U3, 64),
        np.linspace(U3, U4, 56),
        np.arange(U4, U5, 0.25),
        np.linspace(U5, U6, 40),
        np.linspace(U6, U7, 48),
        np.linspace(U7, U8, 40),
    ]
    v = np.unique(np.round(np.concatenate(parts + [[U_END]]), 6))
    return v


def grid_lines_z():
    parts = [np.linspace(Z_BOT, BOT_R[0], 12), np.arange(BOT_R[0], 1.40, 0.025), np.arange(1.40, 2.80, 0.05)]
    # Knickstellen im Frontprofil (Stufe in der schwarzen Maske, Kante über dem Logo)
    parts.append(np.array([0.955, 0.965, 0.975, 0.985, 0.995, 1.005, 1.015, 1.025, 1.035,
                           1.142, 1.148, 1.152, 1.156, 1.160, 1.164, 1.17]))
    for zs, r in (ROOF_SIDE, ROOF_FRONT, ROOF_REAR):
        phi = np.linspace(0, np.pi / 2, 22)
        parts.append(zs + r * np.sin(phi))
    v = np.unique(np.round(np.concatenate(parts + [[Z_TOP]]), 5))
    keep = [v[0]]
    for a in v[1:]:
        if a - keep[-1] > 0.0015:
            keep.append(a)
    keep[-1] = Z_TOP
    return np.array(keep)
