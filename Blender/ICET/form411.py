"""Form des ICE T (Baureihe 411): Wagenkasten als geschlossene Kontur, Kopf als glatte Rechenfläche.

Koordinaten: s = Abstand hinter der Bugspitze (Kupplungsebene, nach hinten positiv), y halbe Breite, z über Schienenoberkante.
Beide Formen hängen an Winkeln um die Achse (y = 0, z = 0,95 m):  Kastenkontur R(theta);  Kopf s = S(phi, theta) mit
Abstand von der Achse r = c u + a sin(theta) u^2 + (R - c - a sin(theta)) u^3, u = sin(phi) (an der Spitze rund, am Rand die Kastenkontur).  phi = 0 ist die Bugspitze, bei phi = 90° geht der Kopf ohne Knick in den Kasten über.
Die Tafel kopfform411.json stammt aus einem Bündelausgleich dreier Pressefotos und der DB-Zeichnung (siehe README)."""
import json
import os
import numpy as np

_T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kopfform411.json"), encoding="utf-8"))
ZC = _T["mitte_z"]
S_GFK = 3.987                                          # Stoß GFK-Kopf / Aluminiumkasten
S_VOLL = 5.060                                         # ab hier volle Dachhöhe


def nullstelle(f, a, b, grob=5, fein=7):
    """Nullstelle zwischen a (f < 0) und b (f > 0): erst Halbierung, dann Illinois-Verfahren, feldweise."""
    a, b = np.array(a, float), np.array(b, float)
    for _ in range(grob): m = (a + b) / 2; g = f(m) > 0; b = np.where(g, m, b); a = np.where(g, a, m)
    fa, fb = f(a), f(b); seite = np.zeros(a.shape, int); d = fb - fa; m = np.where(np.abs(d) > 1e-15, a - fa * (b - a) / np.where(np.abs(d) > 1e-15, d, 1), (a + b) / 2)
    for _ in range(fein):
        g = f(m); p = g > 0; fa = np.where(p & (seite == 1), fa / 2, fa); fb = np.where(~p & (seite == -1), fb / 2, fb); b, fb = np.where(p, m, b), np.where(p, g, fb); a, fa = np.where(p, a, m), np.where(p, fa, g); seite = np.where(p, 1, -1)
        d = fb - fa; m = np.where(np.abs(d) > 1e-15, a - fa * (b - a) / np.where(np.abs(d) > 1e-15, d, 1), (a + b) / 2); m = np.where((m >= np.minimum(a, b)) & (m <= np.maximum(a, b)), m, (a + b) / 2)
    return m


def _bspline(A):
    """Koeffizienten des kubischen B-Splines durch die Werte A (Achse 0), Enden natürlich."""
    n = len(A); C = np.array(A, float); a = np.full(n, 1 / 6); b = np.full(n, 4 / 6); c = a.copy(); b[0] = b[-1] = 1; c[0] = a[-1] = 0
    for i in range(1, n): m = a[i] / b[i - 1]; b[i] -= m * c[i - 1]; C[i] = C[i] - m * C[i - 1]
    C[-1] /= b[-1]
    for i in range(n - 2, -1, -1): C[i] = (C[i] - c[i] * C[i + 1]) / b[i]
    return C


def _gew(t): return np.stack([(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t * t + 4) / 6, (-3 * t ** 3 + 3 * t * t + 3 * t + 1) / 6, t ** 3 / 6], -1)


# ------------------------------------------------------------------ Kastenkontur
_G = 6                                                 # gespiegelte Zusatzzeilen für die Splines
_R = np.array(_T["kontur"]); _NR = len(_R); _RP = np.concatenate([_R[1:_G + 1][::-1], _R, _R[-_G - 1:-1][::-1]]); _RC = _bspline(_RP)


def radius(theta):
    """Abstand der Kastenkontur von der Achse; theta von -90° (unten) bis +90° (Dachmitte)."""
    u = (np.clip(theta, -np.pi / 2, np.pi / 2) + np.pi / 2) / np.pi * (_NR - 1) + _G; i = np.floor(u).astype(int); w = _gew(u - i); return sum(_RC[i - 1 + k] * w[..., k] for k in range(4))


_TH = np.linspace(-np.pi / 2, np.pi / 2, 4001); _KY = radius(_TH) * np.cos(_TH); _KZ = ZC + radius(_TH) * np.sin(_TH); _KU = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_KY), np.diff(_KZ)))])
Z_UNTEN, Z_OBEN, U_GES = float(_KZ[0]), float(_KZ[-1]), float(_KU[-1])


def W(z):
    """Halbe Wagenbreite in der Höhe z."""
    return np.interp(np.asarray(z, float), _KZ, _KY)


def u_von_z(z): return np.interp(np.asarray(z, float), _KZ, _KU)


def kontur_u(u):
    """Punkt (y, z) der Kontur nach der Bogenlänge u ab Unterseite Mitte."""
    u = np.asarray(u, float); return np.interp(u, _KU, _KY), np.interp(u, _KU, _KZ)


# ------------------------------------------------------------------ Kopf
_CI, _AI = _T["innen"]


def abstand(phi, theta):
    """Abstand von der Achse zu den Polarwinkeln."""
    u = np.sin(phi); b = _AI * np.sin(theta); return _CI * u + b * u * u + (radius(theta) - _CI - b) * u ** 3


def winkel(r, theta):
    """phi zum Abstand r (Umkehrung von abstand)."""
    R = radius(theta); b = _AI * np.sin(theta); d = R - _CI - b; r = np.minimum(r, R); u = np.clip(r / R, 0, 1); lo, hi = np.zeros(np.shape(u)), np.ones(np.shape(u))
    for _ in range(26):          # Newton, eingegrenzt durch Halbierung
        f = _CI * u + b * u * u + d * u ** 3 - r; hi = np.where(f > 0, u, hi); lo = np.where(f > 0, lo, u); v = u - f / np.maximum(_CI + 2 * b * u + 3 * d * u * u, 1e-6); u = np.where((v > lo) & (v < hi), v, (lo + hi) / 2)
    return np.arcsin(u)


_S = np.array(_T["s"]); _NP, _NT = _S.shape
_P = np.concatenate([_S[1:_G + 1][::-1][:, ::-1], _S, 2 * _S[-1:] - _S[-_G - 1:-1][::-1]]); _P = np.concatenate([_P[:, 1:_G + 1][:, ::-1], _P, _P[:, -_G - 1:-1][:, ::-1]], 1); _C = _bspline(_bspline(_P).T).T


def S_pol(phi, theta):
    """Tiefe der Kopffläche in Polarwinkeln."""
    phi, theta = np.broadcast_arrays(np.asarray(phi, float), np.asarray(theta, float)); u = np.clip(phi, 0, np.pi / 2) / (np.pi / 2) * (_NP - 1) + _G; v = (np.clip(theta, -np.pi / 2, np.pi / 2) + np.pi / 2) / np.pi * (_NT - 1) + _G; i = np.floor(u).astype(int); j = np.floor(v).astype(int); a, b = _gew(u - i), _gew(v - j); o = 0
    for k in range(4):
        for l in range(4): o = o + _C[i - 1 + k, j - 1 + l] * a[..., k] * b[..., l]
    return o


def F(s, y, z):
    """> 0 innen, 0 auf der Haut (Kopf und Kasten)."""
    s, y, z = np.broadcast_arrays(np.asarray(s, float), np.abs(np.asarray(y, float)), np.asarray(z, float)); th = np.arctan2(z - ZC, y); r = np.hypot(y, z - ZC); d = s - S_pol(winkel(r, th), th); return np.minimum(d, 6 * (1 - r / radius(th)))


def s_vorn(y, z):
    """Tiefe s der Kopffläche an der Stelle (y, z) der Vorderansicht."""
    y, z = np.broadcast_arrays(np.abs(np.asarray(y, float)), np.asarray(z, float)); th = np.arctan2(z - ZC, y); return S_pol(winkel(np.hypot(y, z - ZC), th), th)


def y_seite(s, z):
    """Halbe Breite des Kopfes bei s in der Höhe z."""
    s, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float)); return nullstelle(lambda y: F(s, y, z), W(z) + 0.02, np.zeros(z.shape))


def z_oben(s, y):
    """Höhe der Kopffläche bei s im Abstand y von der Mitte."""
    s, y = np.broadcast_arrays(np.asarray(s, float), np.abs(np.asarray(y, float))); return nullstelle(lambda z: F(s, y, z), np.full(s.shape, Z_OBEN + 0.02), np.full(s.shape, 1.2))


def punkt(phi, theta):
    """Punkt (s, y, z) der Kopffläche nach Polarwinkeln."""
    r = abstand(phi, theta); return np.stack(np.broadcast_arrays(S_pol(phi, theta), r * np.cos(theta), ZC + r * np.sin(theta)), -1)
