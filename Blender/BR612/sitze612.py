"""Sitze, Klappsitze und Tische des 612 nach dem Foto „Raucherabteil 612“ (Kamera gelöst, siehe README): einzeln
geformte Hochlehner in Dunkelblau mit hellem Quadratmuster, gerippter Lendenbereich, Armlehnen in Buche.

Sitzkoordinaten: u = Fahrt-/Blickrichtung des Sitzenden (0 = Ebene hinter den Lehnen), v = Abstand von der
Wagenmitte (Gang bei kleinem v, Fenster bei 1,32), z über Fußboden."""
import math
import numpy as np
import bau
from bau import MeshBuilder, add_box, extrude_2d, plane_map
from shapely.geometry import Polygon, box

V_SITZ = (0.548, 1.045)        # Sitzmitten
HOEHE = 1.287
_i = lambda z, *p: np.interp(z, [q[0] for q in p], [q[1] for q in p])
hw = lambda z: _i(z, (0.42, .243), (0.80, .245), (0.85, .243), (0.93, .230), (1.03, .200), (1.09, .184), (1.13, .182), (1.20, .172), (1.265, .150), (1.287, .132))
uf = lambda z: _i(z, (0.42, .240), (0.46, .235), (0.64, .205), (0.80, .175), (1.00, .137), (1.065, .118), (1.09, .124), (1.13, .152), (1.17, .157), (1.20, .152), (1.24, .130), (1.27, .098), (1.287, .052))
ur = lambda z: _i(z, (0.42, .100), (0.70, .055), (1.00, .022), (1.15, .012), (1.25, .020), (1.287, .050))
RAPPORT = 0.12                 # Kantenlänge der Stoffkachel


# ======================================================================= Bilder
def stoffbild(n=256, k=10, seed=4):
    """Dunkelblauer Stoff mit Raster kleiner graublauer Quadrate (12 mm Teilung), leicht unregelmäßig gewebt."""
    r = np.random.default_rng(seed); x = (np.arange(n) + 0.5) / n * k; f = x % 1; m = np.clip((0.25 - np.abs(f - 0.5)) * 9 + 0.5, 0, 1); M = m[:, None] * m[None]; h = r.uniform(0.72, 1.12, (k, k))[(x.astype(int))[:, None], (x.astype(int))[None]]
    g = np.array([31, 35, 56.0]); q = np.array([126, 136, 158.0]); A = g + (q * h[..., None] - g) * M[..., None]; w = 1 + 0.10 * np.sin(np.arange(n) * math.pi)[:, None] * np.cos(np.arange(n) * math.pi)[None]
    return np.clip(A * w[..., None] + r.normal(0, 3.2, (n, n, 1)), 0, 255).astype(np.uint8)


def rippenbild(n=64):
    """Lendenbereich: glatter dunkler Stoff mit waagerechten Steppnähten (Kachel = eine Rippe)."""
    v = (np.arange(n) + 0.5) / n; h = 0.55 + 0.45 * np.sin(np.pi * v) ** 0.5; h[(v < 0.09) | (v > 0.95)] = 0.34; r = np.random.default_rng(2)
    return np.clip(np.array([52, 54, 66.0]) * h[:, None, None] * np.ones((1, n, 1)) + r.normal(0, 2.0, (n, n, 1)), 0, 255).astype(np.uint8)


def holzbild(n=256, seed=9):
    """Helles Buchenholz: feine Maserung längs v."""
    r = np.random.default_rng(seed); k = np.arange(n) / n * 2 * math.pi; a = np.zeros((n, n)); X = np.arange(n) / n * 2 * math.pi
    for f in (1, 2, 3, 5, 8, 13, 21, 34): a += np.sin(f * X[None] + r.uniform(0, 6.28) + 0.9 * np.sin(k[:, None] * r.integers(1, 3) + r.uniform(0, 6.28))) / f ** 0.55
    a = (a - a.min()) / (a.max() - a.min()); c = np.array([230, 190, 138.0]) + (np.array([205, 158, 104.0]) - np.array([230, 190, 138.0])) * (a ** 1.8)[..., None] * 0.55; s = r.integers(0, n, (900, 2))
    for i, j in s: c[(i + np.arange(7)) % n, j] *= 0.93
    return np.clip(c + r.normal(0, 1.5, (n, n, 1)), 0, 255).astype(np.uint8)


# ======================================================================= Netze
def gitter(mb, G, mat, uv=None, zu=(False, False), vz=0.0, wahl=None):
    """Glattes Netz über ein Punktgitter G (a, b, 3); zu: Richtung geschlossen (letzte = erste Reihe); vz: Vorzeichen der
    Außenseite (0 = weg von der Mitte jeder Reihe, für Ringe); wahl(i, j) -> Material je Feld."""
    a, b = G.shape[:2]
    def ab(ax, c):
        if c: H = np.concatenate([np.take(G, [-2], ax), G, np.take(G, [1], ax)], ax)
        else: H = np.concatenate([np.take(G, [0], ax), G, np.take(G, [-1], ax)], ax)
        return np.take(H, range(2, H.shape[ax]), ax) - np.take(H, range(0, H.shape[ax] - 2), ax)
    N = np.cross(ab(0, zu[0]), ab(1, zu[1])); N = N * (vz or (1.0 if (N * (G - G.mean(1, keepdims=True))).sum() > 0 else -1.0)); l = np.linalg.norm(N, axis=2, keepdims=True); N = np.where(l > 1e-12, N / np.maximum(l, 1e-12), 0)
    for i, j in zip(*np.nonzero(l[..., 0] <= 1e-12)):          # entartete Randpunkte: Mittel der Nachbarn
        q = N[max(i - 1, 0):i + 2, max(j - 1, 0):j + 2].reshape(-1, 3).sum(0); N[i, j] = q / max(np.linalg.norm(q), 1e-9)
    F = {}
    for i in range(a - 1):
        for j in range(b - 1): F.setdefault(wahl(i, j) if wahl else mat, []).append((i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j))
    for m, f in F.items(): mb.add(G.reshape(-1, 3), f, m, normals=N.reshape(-1, 3), uvs=None if uv is None else (uv[m] if isinstance(uv, dict) else uv).reshape(-1, 2), flip_to=N.reshape(-1, 3))


ETA = np.array([-1, -.985, -.93, -.82, -.66, -.49, -.25, 0, .25, .49, .66, .82, .93, .985, 1.0])          # Spalten vorn
ETR = np.array([.985, .90, .55, 0, -.55, -.90, -.985])                                                      # Spalten hinten
ZL = np.array([.42, .465, .50, .57, .645, .72, .80, .87, .94, 1.00, 1.045, 1.075, 1.10, 1.13, 1.165, 1.20, 1.235, 1.262, 1.279, 1.287])


def lehne(mb, M, vc):
    """Rückenlehne mit Kopfteil: Vorderseite Stoff mit Seitenwangen und gerippter Lendenpartie, Rückseite Schale."""
    G, U, R = [], [], []
    for z in ZL:
        w, f, r = hw(z), uf(z), ur(z); m = r + min(0.035, 0.35 * (f - r)); e = ETA.copy(); q = np.interp(z, [.42, .465, .645, .72], [.49, .49, .43, .47]); e[5], e[9] = -q, q; n = 5.0 if z < 1.07 else 3.4
        y = e * w; t = (1 - np.abs(e) ** n) ** (1 / n); wa = 0.014 * np.exp(-((np.abs(y) - 0.185) / 0.040) ** 2) * np.interp(z, [.45, .55, .88, 1.02], [0.3, 1, 1, 0]); u = m + (f - m) * t + wa * (np.abs(e) < 0.97)
        yb = ETR * w; ub = m - (m - r) * (1 - np.abs(ETR) ** 6) ** (1 / 6); G.append(np.column_stack([np.concatenate([u, ub, u[:1]]), vc + np.concatenate([y, yb, y[:1]]), np.full(len(e) + len(ETR) + 1, z)])); q = G[-1]; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]); R.append(l - l[7])
    G, R = np.array(G), np.array(R); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(uf(ZL)), np.diff(ZL)))])[:, None] * np.ones_like(R); uv = np.stack([R / RAPPORT, s / RAPPORT], -1); ul = np.stack([R / 0.1, (ZL[:, None] - .465) / 0.018 * np.ones_like(R)], -1); k = len(ETA) - 1
    gitter(mb, G, None, {M["stoff"]: uv, M["stoff_lende"]: ul, M["schale"]: uv}, (False, True), wahl=lambda i, j: M["stoff_lende"] if 1 <= i <= 3 and 5 <= j <= 8 else M["stoff"] if j < k else M["schale"])


KISSEN = [(.115, .425), (.22, .438), (.34, .446), (.46, .458), (.56, .466), (.615, .462), (.652, .445), (.672, .412), (.668, .372), (.640, .345), (.58, .336), (.40, .332), (.22, .330), (.115, .335)]


def kissen(mb, M, vc, b=0.482):
    """Sitzkissen: Profil in (u, z), seitlich gerundet; Mitte leicht eingesenkt."""
    P = np.array(KISSEN + KISSEN[:1]); c = np.array([.39, .395]); r = 0.030; q = np.array([0, .35, .70, 1.0]) * math.pi / 2; a, e = -b / 2 + r * (1 - np.cos(q)), r * (1 - np.sin(q)); vs = np.concatenate([a, [-.12, 0, .12], -a[::-1]]); d = np.concatenate([e, [0, 0, 0], e[::-1]]); G = []
    for v, dd in zip(vs, d): Q = c + (P - c) * (1 - dd / np.array([.28, .066]) * 0.9); Q[1:5, 1] -= 0.006 * (abs(v) < .10); G.append(np.column_stack([Q[:, 0], np.full(len(P), vc + v), Q[:, 1]]))
    G = np.array(G); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); uv = np.stack([np.tile(vs[:, None], (1, len(P))) / RAPPORT, np.tile(s[None], (len(vs), 1)) / RAPPORT], -1); gitter(mb, G, None, uv, (False, True), wahl=lambda i, j: M["stoff"] if j < 9 else M["sitz_unten"])
    for k, w in ((0, -1.0), (-1, 1.0)): R = G[k][:-1]; mb.add(np.vstack([R, R.mean(0)]), [(i, (i + 1) % len(R), len(R)) for i in range(len(R))], M["stoff"], uvs=np.vstack([R[:, [0, 2]], R[:, [0, 2]].mean(0)]) / RAPPORT, flip_to=np.tile([0, w, 0], (len(R) + 1, 1)))


def stab(mb, mat, P, b, d, vc, n=10, ex=3.2):
    """Leiste entlang eines Pfads (u, z) mit gerundetem Querschnitt b (quer) x d (in der Ebene)."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); O = np.stack([-T[:, 1], T[:, 0]], 1); q = np.linspace(0, 2 * math.pi, n + 1); s = lambda a: np.sign(a) * np.abs(a) ** (2 / ex); G = []
    for p, o in zip(P, O): c = p + np.outer(s(np.sin(q)) * d / 2, o); G.append(np.column_stack([c[:, 0], vc + s(np.cos(q)) * b / 2, c[:, 1]]))
    G = np.array(G); gitter(mb, G, mat, None, (False, True))
    for k, w in ((0, -1), (-1, 1)): R = G[k][:-1]; mb.add(np.vstack([R, R.mean(0)]), [(i, (i + 1) % len(R), len(R)) for i in range(len(R))], mat, flip_to=np.tile([w * T[k][0], 0, w * T[k][1]], (len(R) + 1, 1)))


ARM = [(.205, .676), (.28, .680), (.37, .679), (.45, .672), (.52, .659), (.565, .642), (.590, .622), (.596, .608)]


def armlehne(mb, M, vc, wand=False):
    """Armlehne in Buche; am Gang mit klappbarer grauer Stütze, an der Wand auf einer grauen Wange."""
    stab(mb, M["holz"], ARM, 0.045, 0.030, vc, 12, 3.6)
    if wand: extrude_2d(mb, M["sitz_grau"], Polygon([(.10, .665), (.44, .660), (.55, .632), (.565, .600), (.40, .560), (.22, .470), (.10, .440)]), 0.014, plane_map((0, vc - 0.007, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    else:
        add_box(mb, M["sitz_grau"], (0.030, 0.038, 0.235), (.566, vc, .478), r=0.006); add_box(mb, M["sitz_grau"], (0.034, 0.043, 0.036), (.562, vc, .601), r=0.005); add_box(mb, M["sitz_grau"], (0.44, 0.016, 0.034), (.355, vc, .650), r=0.004)
        for k in (-1, 1): add_box(mb, M["sitz_unten"], (0.0355, 0.005, 0.020), (.562, vc + k * 0.011, .598))


def doppelsitz(M):
    """Zwei Sitze nebeneinander mit Gang- und Wandarmlehne auf einem Träger mit Fuß."""
    mb = MeshBuilder()
    for v in V_SITZ: lehne(mb, M, v); kissen(mb, M, v)
    armlehne(mb, M, 0.2850); armlehne(mb, M, 1.2985, wand=True); g = M["sitz_fuss"]
    add_box(mb, g, (0.42, 0.98, 0.030), (.37, .800, .318), r=0.006); extrude_2d(mb, g, Polygon([(.13, 0), (.475, 0), (.475, .020), (.455, .310), (.17, .310), (.13, .020)]), 0.070, plane_map((0, .555, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    for v in V_SITZ: add_box(mb, g, (0.030, 0.30, 0.22), (.110, v, .400), r=0.006)
    return mb


def tischform():
    """Tischplatte (Abstand t von der Fensterachse, v): an der Wand 52 cm, zum Gang 31 cm breit, Seiten leicht gewölbt."""
    a, b, v0, v1 = .2625, .153, .470, 1.322; k = np.linspace(0, 1, 11); s = [(a + (b - a) * t + 0.024 * math.sin(math.pi * t), v1 + (v0 - v1) * t) for t in k]; return bau.smooth_poly(s + [(-t, v) for t, v in s[::-1]], 0.030, 6)


def tisch(M):
    """Tisch zwischen zwei Sitzen mit Abfallbehälter; Koordinaten (t, v, z), t längs zur Wand."""
    mb = MeshBuilder(); eimer = box(-.095, 1.242, .095, 1.40); g = tischform().difference(eimer); z0, z1 = .712, .740; P, T = bau.triangulate_2d(g); H = lambda p, z: np.column_stack([p, np.full(len(p), z)])
    mb.add(H(P, z1), T.tolist(), M["holz_tisch"], uvs=np.stack([P[:, 0], P[:, 1]], 1) / 0.9, normals=np.tile([0, 0, 1.0], (len(P), 1)), flip_to=np.tile([0, 0, 1.0], (len(P), 1))); mb.add(H(P, z0), T.tolist(), M["holz_kante"], flip_to=np.tile([0, 0, -1.0], (len(P), 1)))
    extrude_2d(mb, M["holz_kante"], g, z1 - z0, plane_map((0, 0, z0), (1, 0, 0), (0, 1, 0), (0, 0, 1)), caps=False)
    add_box(mb, M["blaugrau"], (0.176, 0.072, 0.014), (0, 1.283, .741), r=0.006); add_box(mb, M["sitz_grau"], (0.196, 0.010, 0.030), (0, 1.247, .727), r=0.003)          # Klappe
    c = M["innen_grau"]; add_box(mb, c, (0.345, 0.095, 0.370), (0, 1.272, .533), r=0.010); add_box(mb, M["innen_wand"], (0.30, 0.012, 0.30), (0, 1.222, .520), r=0.005)
    for a, b in ((-.13, .40), (.13, .40), (-.13, .64), (.13, .64)): bau.cylinder(mb, M["schraube"], (a, 1.216, b), (a, 1.2125, b), 0.005, 8)
    extrude_2d(mb, c, Polygon([(1.32, .70), (.86, .712), (.86, .700), (1.23, .60), (1.32, .60)]), 0.022, plane_map((-.011, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); return mb


def klappsitz(M):
    """Klappsitz im Mehrzweckabteil, hochgeklappt; u = Abstand von der Wandebene zum Raum, v quer, z."""
    mb = MeshBuilder(); add_box(mb, M["schale"], (0.030, 0.44, 0.86), (.018, 0, .83), r=0.012); add_box(mb, M["stoff"], (0.055, 0.40, 0.40), (.052, 0, 1.02), r=0.022, uv_scale=RAPPORT); add_box(mb, M["schale"], (0.045, 0.42, 0.40), (.100, 0, .640), r=0.018); add_box(mb, M["stoff"], (0.050, 0.40, 0.38), (.066, 0, .640), r=0.020, uv_scale=RAPPORT)
    for s in (-1, 1): bau.cylinder(mb, M["sitz_grau"], (.075, s * .205, .455), (.075, s * .232, .455), 0.018, 12)
    return mb
