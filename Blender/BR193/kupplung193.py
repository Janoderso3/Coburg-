"""Zug- und Stoßeinrichtung nach UIC für Lok und Wagen: Zughaken, Schraubenkupplung (abgelegt oder eingehängt), Puffer, Bremsschläuche.
Alles für ein Ende, das nach +x zeigt; Ursprung in Fahrzeugmitte auf Höhe Schienenoberkante, xp = Pufferebene."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import flaechen193          # noqa: F401  setzt die Suchpfade
import bau
from bau import add_box, add_lathe, arc_path, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rrect_c, tube
from drehgestell612 import bolzen, platte
from flaechen612 import glatt

Z = 1.060
HAKEN_R = 0.345                                        # Pufferebene bis Zuganlage des Hakens


def zughaken(mb, M, xp, z=Z, mat="kupplung"):
    """Zughaken mit Schaft und Augplatte; Zuganlage bei xp - HAKEN_R."""
    x = xp - HAKEN_R; P = glatt([(-0.120, 0.038), (-0.020, 0.040), (0.020, 0.052), (0.040, 0.100), (0.085, 0.124), (0.128, 0.098), (0.140, 0.040), (0.128, -0.030), (0.092, -0.080), (0.040, -0.092), (-0.020, -0.066), (-0.120, -0.056)], 4); M_ = glatt([(0.012, 0.046), (0.040, 0.018), (0.072, 0.020), (0.090, 0.050), (0.084, 0.078)], 4)
    aussen = Polygon([(-0.14, 0.045), (0.004, 0.047), *M_[1:-1].tolist(), (0.080, 0.092), (0.098, 0.104), (0.122, 0.092), (0.138, 0.045), (0.130, -0.025), (0.095, -0.078), (0.045, -0.094), (-0.015, -0.070), (-0.14, -0.058)]).buffer(0).buffer(0.006).buffer(-0.006); platte(mb, M[mat], np.asarray(aussen.exterior.coords)[:-1] + [x, z], -0.026, 0.026, fase=0.010); return x


def _lasche(mb, m, a, b, y, d=0.018, r=0.034):
    """Flachlasche mit runden Augen von a nach b (x, z) bei y."""
    a, b = np.asarray(a, float), np.asarray(b, float); g = unary_union([Point(a).buffer(r), Point(b).buffer(r), Polygon([*(a + n for n in (1,))] if False else [tuple(a + _q(a, b) * r * 0.72), tuple(b + _q(a, b) * r * 0.72), tuple(b - _q(a, b) * r * 0.72), tuple(a - _q(a, b) * r * 0.72)])]); extrude_2d(mb, m, g, d, plane_map((0, y - d / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def _q(a, b): d = b - a; d = d / np.linalg.norm(d); return np.array([-d[1], d[0]])


def _buegel(mb, m, fuss, kopf, b=0.062, r=0.0165):
    """Kupplungsbügel: zwei Schenkel vom Querstück (fuss) zum Bogen (kopf), beide (x, z)."""
    f, k = np.array([fuss[0], 0, fuss[1]]), np.array([kopf[0], 0, kopf[1]]); d = (k - f) / np.linalg.norm(k - f); c = k - d * 0.038; t = np.linspace(0, math.pi, 9); e = np.array([0, 1.0, 0]); bogen = [c + e * b * math.cos(q) + d * 0.038 * math.sin(q) for q in t]; tube(mb, m, np.array([f + e * b * 1.0, *bogen, f - e * b * 1.0]), r, 9)
    for s in (1, -1): cylinder(mb, m, f + e * s * (b - 0.022), f + e * s * (b + 0.022), 0.031, 14)


def kupplung_frei(mb, M, xp, z=Z):
    """Schraubenkupplung hängt am eigenen Haken herunter, Bügel nach oben eingehängt."""
    m = M["kupplung"]; x = xp - HAKEN_R; a = (x + 0.055, z - 0.045); n = (x + 0.095, z - 0.335); [_lasche(mb, m, a, n, s * 0.043) for s in (1, -1)]; cylinder(mb, m, (a[0], -0.066, a[1]), (a[0], 0.066, a[1]), 0.019, 14); cylinder(mb, m, (n[0], -0.085, n[1]), (n[0], 0.085, n[1]), 0.026, 14); add_box(mb, m, (0.062, 0.060, 0.070), (n[0], 0, n[1]), r=0.010)
    o = (x + 0.150, z - 0.110); _spindel(mb, M, n, o); _buegel(mb, m, o, (x + 0.075, z + 0.078)); h = np.array([n[0] + 0.012, 0.0, n[1] - 0.030]); tube(mb, m, np.array([h, h + [0.010, 0.0, -0.110], h + [0.018, 0.0, -0.250]]), 0.0135, 9); add_lathe(mb, m, [(0.0, 0.020), (0.020, 0.012), (0.022, -0.010), (0.013, -0.024)], 14, mat4(frame_from_axis((0.1, 0, -1)), h + [0.019, 0, -0.255]))


def _spindel(mb, M, a, b):
    """Gewindespindel zwischen zwei Querstücken (x, z)."""
    m = M["kupplung"]; p, q = np.array([a[0], 0, a[1]]), np.array([b[0], 0, b[1]]); cylinder(mb, m, p, q, 0.0165, 14); d = (q - p) / np.linalg.norm(q - p); L = np.linalg.norm(q - p); n = max(3, int(L / 0.012)); T = mat4(frame_from_axis(d), p); prof = [(0.0165 + (0.004 if i % 2 else 0.0), 0.03 + (L - 0.06) * i / (2 * n)) for i in range(2 * n + 1)]; add_lathe(mb, m, prof, 12, T); cylinder(mb, m, q - [0, 0.085, 0], q + [0, 0.085, 0], 0.026, 14)


def kupplung_fest(mb, M, xp, z=Z):
    """Eingehängte Kupplung: vom eigenen Haken bis in den Haken des Nachbarfahrzeugs (gespiegelt um die Pufferebene xp)."""
    m = M["kupplung"]; x0, x1 = xp - HAKEN_R, xp + HAKEN_R; a = (x0 + 0.055, z - 0.040); n = (x0 + 0.225, z - 0.095); o = (xp + 0.060, z - 0.070); k = (x1 - 0.030, z + 0.046); [_lasche(mb, m, a, n, s * 0.043) for s in (1, -1)]; cylinder(mb, m, (a[0], -0.066, a[1]), (a[0], 0.066, a[1]), 0.019, 14); cylinder(mb, m, (n[0], -0.085, n[1]), (n[0], 0.085, n[1]), 0.026, 14); add_box(mb, m, (0.062, 0.060, 0.070), (n[0], 0, n[1]), r=0.010); _spindel(mb, M, n, o); _buegel(mb, m, o, k)
    h = np.array([(n[0] + o[0]) / 2 - 0.02, 0.0, n[1] + 0.008]); add_box(mb, m, (0.050, 0.050, 0.050), h, r=0.012); tube(mb, m, np.array([h, h + [0.0, 0.0, -0.10], h + [0.0, 0.015, -0.260]]), 0.0135, 9); add_lathe(mb, m, [(0.0, 0.020), (0.020, 0.012), (0.022, -0.010), (0.013, -0.024)], 14, mat4(frame_from_axis((0, 0, -1)), h + [0, 0.015, -0.265]))


def puffer(mb, M, xp, y, z=Z, b=0.550, h=0.340, x_fuss=None, r=0.060, mat="puffer", teller="pufferteller", gross=True):
    """Puffer mit rechteckigem, leicht gewölbtem Teller; x_fuss = Ebene der Pufferbohle."""
    xf = x_fuss if x_fuss is not None else xp - 0.330; g = rrect_c(y, z, 0.440, 0.360, 0.060, 5) if gross else rrect_c(y, z, 0.400, 0.300, 0.040, 5); extrude_2d(mb, M[mat], g, 0.030, plane_map((xf, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); T = mat4(rot_y(math.pi / 2), (xf, y, z)); L = xp - xf; add_lathe(mb, M[mat], [(0.165, 0.030), (0.160, 0.050), (0.140, 0.062), (0.138, L * 0.58), (0.130, L * 0.60), (0.112, L * 0.60), (0.112, L - 0.045)], 28, T)
    for dy in (-1, 1):
        for dz in (-1, 1): bolzen_x(mb, M["schraube_dunkel"], xf + 0.030, y + dy * (0.178 if gross else 0.165), z + dz * (0.138 if gross else 0.112), 0.019, 0.020)
    f = rrect_c(0, 0, b, h, r, 6); c = np.asarray(f.exterior.coords)[:-1]; w = lambda q: -0.008 * ((q[:, 0] / (b / 2)) ** 2 + 0.4 * (q[:, 1] / (h / 2)) ** 2)
    P, F = bau.tessellate(f, np.linspace(-b / 2, b / 2, 7)[1:-1], np.linspace(-h / 2, h / 2, 3)[1:-1]); P = np.asarray(P); V = np.column_stack([xp + w(P), y + P[:, 0], z + P[:, 1]]); N = np.column_stack([np.ones(len(P)), 0.016 * P[:, 0] / (b / 2) ** 2, 0.0064 * P[:, 1] / (h / 2) ** 2]); N /= np.linalg.norm(N, axis=1, keepdims=True); mb.add(V, F, M[teller], normals=N, flip_to=N)
    n = len(c); i = np.arange(n); e = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-9); A = np.column_stack([xp + w(c), y + c[:, 0], z + c[:, 1]]); k = c * (1 + 0.006 / np.linalg.norm(c, axis=1, keepdims=True)); B = np.column_stack([xp + w(c) - 0.006, y + k[:, 0], z + k[:, 1]]); C_ = B.copy(); C_[:, 0] = xp - 0.034; D = C_.copy(); D[:, 1:] = [y, z] + k * 0.90; D[:, 0] = xp - 0.046; O = np.column_stack([0 * e[:, 0], e]); q = lambda a: [(j, (j + 1) % n, a + (j + 1) % n, a + j) for j in range(n)]
    for U, W, nn in ((A, B, O + [0.8, 0, 0]), (B, C_, O), (C_, D, O + [-1, 0, 0])): mb.add(np.concatenate([U, W]), q(n), M[mat], flip_to=np.concatenate([nn, nn]))
    mb.add(D, bau.triangulate_2d(Polygon(D[:, 1:]))[1] if False else [tuple(i[::-1])], M[mat], flip_to=np.tile([-1.0, 0, 0], (n, 1)))


def bolzen_x(mb, mat, x, y, z, r=0.016, h=0.014):
    """Sechskantkopf auf einer Fläche quer zur Fahrtrichtung."""
    p = np.array([x, y, z]); T = mat4(rot_y(math.pi / 2), p); add_lathe(mb, mat, [(0.0, h), (r * 0.86, h), (r, h * 0.8), (r, 0.0)], 6, T, smooth=False)


def absperrhahn(mb, M, p, farbe, s=1, auf=True):
    """Luftabsperrhahn mit Hebel; p = Mitte am Rohrende (x nach vorn)."""
    m = M[f"hahn_{farbe}"]; p = np.asarray(p, float); add_lathe(mb, m, [(0.0, 0.055), (0.024, 0.055), (0.034, 0.040), (0.040, 0.0), (0.034, -0.040), (0.024, -0.060), (0.024, -0.090)], 16, mat4(rot_y(math.pi / 2), p)); cylinder(mb, m, p, p + [0.030, 0, -0.075], 0.026, 14); cylinder(mb, M["hahn"], p + [0.030, 0, -0.072], p + [0.034, 0, -0.098], 0.021, 14); add_lathe(mb, m, [(0.0, 0.052), (0.017, 0.050), (0.021, 0.035), (0.026, 0.0)], 12, mat4(frame_from_axis((0, 0, 1)), p)); g = Polygon([(-0.012, 0.0), (0.012, 0.0), (0.011, 0.125), (0.0, 0.135), (-0.011, 0.125)]); extrude_2d(mb, m, g, 0.007, plane_map(p + [0.004, s * 0.036, 0.030], (0, 1, 0), (0, 0, 1), (1, 0, 0))); add_box(mb, m, (0.014, 0.046, 0.012), p + [0.004, s * 0.022, 0.046], r=0.003); return p + [0.034, 0, -0.098]


def schlauch(mb, M, pfad, farbe="rot", kopf=True, r=0.0195, kopfachse=None):
    """Bremsschlauch entlang pfad (geglättet), am Ende der Kupplungskopf."""
    P = glatt3(pfad, 6); tube(mb, M["schlauch"], P, r, 10); d = P[1] - P[0]; add_lathe(mb, M["hahn"], [(r + 0.004, 0.0), (r + 0.004, 0.022)], 12, mat4(frame_from_axis(d), P[0])); d = P[-1] - P[-2]; d /= np.linalg.norm(d); add_lathe(mb, M["hahn"], [(r + 0.004, -0.028), (r + 0.004, -0.004)], 12, mat4(frame_from_axis(d), P[-1]))
    if kopf: kupplungskopf(mb, M, P[-1], d, farbe, kopfachse)


def schlauch_verbunden(mb, M, q, xp, farbe="rot", tief=0.585, s=1):
    """Hälfte einer verbundenen Hauptluftleitung: vom Hahn q (Seite s) bis zur Pufferebene xp in Wagenmitte; die andere Hälfte liefert
    das Nachbarfahrzeug (halbe Drehung um die Mitte der Kupplung), dessen Hahn im eigenen Bild auf derselben Seite liegt."""
    q = np.asarray(q, float); m = np.array([xp, 0.0, tief]); d = np.array([0.55, -0.84 * s, 0.0]); d /= np.linalg.norm(d); k = m - d * 0.036; e = k - d * 0.060; a = e - d * 0.100 + [0, 0, 0.012]; schlauch(mb, M, [q, q + [0.012, -0.004 * s, -0.120], (q + [0.020, -0.030 * s, -0.300]) * 0.72 + a * 0.28 + [0, 0, -0.020], a, e + [0, 0, 0.001], k], farbe, kopf=False); m_ = M[f"hahn_{farbe}"]; R = np.column_stack([np.cross(d, Z_), Z_, d]); add_lathe(mb, m_, [(0.0, -0.004), (0.022, -0.004), (0.026, 0.006), (0.036, 0.014), (0.038, 0.030), (0.030, 0.0355), (0.0, 0.036)], 16, mat4(R, k)); add_box(mb, m_, (0.050, 0.012, 0.050), k + d * 0.030 + [0, 0, 0.036], r=0.004, rot=R)


Z_ = np.array([0, 0, 1.0])


def kupplungskopf(mb, M, p, d, farbe, quer=None):
    m = M[f"hahn_{farbe}"]; q = np.asarray(quer if quer is not None else (1.0, 0, 0), float); q = q - d * (q @ d); q /= np.linalg.norm(q); e = np.cross(d, q); R = np.column_stack([q, e, d]); add_lathe(mb, m, [(0.0, -0.004), (0.022, -0.004), (0.026, 0.010), (0.034, 0.030), (0.036, 0.052), (0.026, 0.066), (0.0, 0.070)], 16, mat4(R, p)); add_lathe(mb, m, [(0.0, 0.030), (0.028, 0.030), (0.031, 0.024), (0.031, 0.0)], 16, mat4(np.column_stack([e, d, q]), p + d * 0.036)); add_box(mb, m, (0.012, 0.030, 0.052), p + d * 0.070 + q * 0.012, r=0.004, rot=R)


def glatt3(pts, n=6):
    """Catmull-Rom durch Raumpunkte."""
    P = np.asarray(pts, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]; t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [P[-1:]])
