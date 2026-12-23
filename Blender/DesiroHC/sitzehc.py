"""Sitze, Klappsitze, Tische und Gepäckregale des Desiro HC nach den Pressefotos der DB (2. Klasse IM2021110631, 1. Klasse
IM2021110630, Mehrzweckbereich IM2021110632, Oberdeck p463).

Sitzkoordinaten: u = Blickrichtung des Sitzenden ab der hintersten Stelle der Lehne, v = Abstand von der Wagenmitte (Gang
bei kleinem v, Wand bei 1,30), z über Fußboden. Der Grundriss nennt die Mitte des 0,62 m tiefen Umrisses (LU)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechenhc          # setzt die Suchpfade
import bau
import innenbilder as IB
from bau import MeshBuilder, add_box, cylinder, extrude_2d, plane_map, tube
from sitze612 import gitter

V_SITZ = (0.536, 1.019)               # Sitzmitten am Gang und an der Wand
LU, HOEHE = 0.31, 1.262
_i = lambda z, p: np.interp(z, [q[0] for q in p], [q[1] for q in p])
HW = {2: [(.42, .225), (.50, .235), (.62, .2375), (.74, .230), (.86, .212), (.95, .190), (1.00, .176), (1.08, .168), (1.16, .155), (1.21, .135), (1.245, .105), (1.262, .070)],
      1: [(.42, .225), (.50, .235), (.66, .2375), (.80, .222), (.93, .190), (1.04, .180), (1.13, .185), (1.19, .178), (1.225, .158), (1.248, .125), (1.262, .085)]}
UF = {2: [(.42, .232), (.50, .222), (.62, .200), (.80, .168), (.95, .132), (1.00, .120), (1.08, .108), (1.16, .098), (1.21, .084), (1.245, .062), (1.262, .038)],
      1: [(.42, .232), (.50, .222), (.62, .200), (.80, .168), (.93, .134), (1.04, .122), (1.13, .120), (1.19, .106), (1.225, .088), (1.248, .064), (1.262, .040)]}
UR = [(.42, .110), (.70, .062), (1.00, .020), (1.10, .006), (1.16, .002), (1.21, .004), (1.245, .014), (1.262, .030)]
ZL = {2: [.42, .52, .66, .80, .91, .995, 1.08, 1.16, 1.215, 1.245, 1.262], 1: [.42, .52, .66, .80, .93, 1.02, 1.11, 1.18, 1.22, 1.248, 1.262]}          # Reihen des Netzes
GRENZE = {2: 5, 1: 4}                 # Reihe, ab der das Lederkopfteil beginnt
ETA = np.array([-1, -.95, -.80, -.53, 0, .53, .80, .95, 1.0]); ETR = np.array([.95, .55, -.55, -.95])


def _stoff(M, kl): return M["stoff1" if kl == 1 else "stoff2"], M["kopf_erste" if kl == 1 else "kopf_leder"]


def lehne(mb, M, kl, vc):
    """Rückenlehne: vorn Stoff mit heller Mittelbahn und Seitenwangen, oben Lederkopfteil mit gebogener Naht, hinten graue Schale."""
    st, ko = _stoff(M, kl); G, R, zs = [], [], np.array(ZL[kl]); g = GRENZE[kl]; bogen = .042 if kl == 2 else .095
    for z in zs:
        w, f, r = _i(z, HW[kl]), _i(z, UF[kl]), _i(z, UR); m = r + min(.034, .35 * (f - r)); y = ETA * w; t = (1 - np.abs(ETA) ** 4.2) ** (1 / 4.2); wa = .015 * np.exp(-((np.abs(y) - .190) / .038) ** 2) * np.interp(z, [.45, .55, .85, .98], [.3, 1, 1, 0])
        if kl == 1: wa = wa + .030 * np.clip((np.abs(ETA) - .45) / .5, 0, 1) ** 1.4 * np.interp(z, [.95, 1.08, 1.18, 1.25], [0, 1, 1, 0])          # Ohren des Kopfteils
        u = m + (f - m) * t + wa * (np.abs(ETA) < .97); dz = bogen * _i(z, [(.72, 0), (zs[g], 1), (zs[g + 1], .55), (1.20, 0)]) * (1 - ETA ** 2); yb = ETR * w; ub = m - (m - r) * (1 - np.abs(ETR) ** 6) ** (1 / 6)
        P = np.column_stack([np.concatenate([u, ub]), vc + np.concatenate([y, yb]), np.concatenate([z + dz, np.full(4, z)])]); G.append(np.vstack([P, P[:1]]))
    G = np.array(G); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff([_i(z, UF[kl]) for z in zs]), np.diff(zs)))]); k = len(ETA) - 1; uv = np.stack([(G[..., 1] - vc) / IB.STOFF_B + .5, (s[:, None] + G[..., 2] - zs[:, None] + .009) / IB.STOFF_H], -1)
    gitter(mb, G, None, {st: uv, ko: uv, M["sitz_ruecken"]: uv}, (False, True), wahl=lambda i, j: ko if i >= g else st if j < k else M["sitz_ruecken"])
    D = G[-1][:-1]; mb.add(np.vstack([D, D.mean(0)]), [(i, (i + 1) % len(D), len(D)) for i in range(len(D))], ko, flip_to=np.tile([0, 0, 1.0], (len(D) + 1, 1)))
    # Tasche auf der Rückenschale
    q = lambda v, z, d=.0035: (_i(z, UR) - d, vc + v, z); P = np.array([q(-.150, .47), q(.150, .47), q(.140, .645), q(-.140, .645)]); mb.add(P, [(0, 1, 2, 3)], M["schale_dunkel"], flip_to=np.tile([-1.0, 0, 0], (4, 1))); P = np.array([q(-.142, .645, .006), q(.142, .645, .006), q(.142, .655, .006), q(-.142, .655, .006)]); mb.add(P, [(0, 1, 2, 3)], M["innen_schwarz"], flip_to=np.tile([-1.0, 0, 0], (4, 1)))


KISSEN = np.array([(.185, .432), (.32, .444), (.46, .459), (.560, .466), (.602, .456), (.620, .425), (.616, .372), (.585, .348), (.42, .326), (.24, .312), (.160, .336), (.120, .425)])


def kissen(mb, M, kl, vc):
    """Sitzkissen mit Stoff oben und vorn, darunter die graue Schale, die hinten in die Lehne übergeht."""
    st = _stoff(M, kl)[0]; c = KISSEN.mean(0); G = []; P = np.vstack([KISSEN, KISSEN[:1]]); vs = (-.228, -.214, .214, .228); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for v, e in zip(vs, (.93, 1, 1, .93)): Q = c + (P - c) * [1 - (1 - e) * .5, e]; G.append(np.column_stack([Q[:, 0], np.full(len(P), vc + v), Q[:, 1]]))
    G = np.array(G); uv = np.stack([np.tile(np.array(vs)[:, None], (1, len(P))) / IB.STOFF_B + .5, np.tile(s[None], (4, 1)) / IB.STOFF_H], -1); gitter(mb, G, None, {st: uv, M["armlehne_grau"]: uv}, (False, True), wahl=lambda i, j: st if j < 6 else M["armlehne_grau"])
    for k, w in ((0, -1.0), (-1, 1.0)):
        R = G[k][:-1]; mb.add(R[:7], [(0, 1, 2), (0, 2, 3), (0, 3, 6), (3, 4, 5), (3, 5, 6)], st, uvs=np.column_stack([np.full(7, .02), R[:7, 0] / IB.STOFF_H]), flip_to=np.tile([0, w, 0], (7, 1))); mb.add(R, [(0, 6, 7), (0, 7, 8), (0, 8, 9), (0, 9, 10), (0, 10, 11)], M["armlehne_grau"], flip_to=np.tile([0, w, 0], (len(R), 1)))


def _prof(mb, mat, pts, b, v): extrude_2d(mb, mat, Polygon(pts), b, plane_map((0, v - b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def armlehne(mb, M, v):
    _prof(mb, M["armlehne_grau"], [(.12, .582), (.13, .668), (.500, .672), (.552, .656), (.520, .634), (.25, .600)], .044, v); _prof(mb, M["armlehne"], [(.175, .670), (.508, .6725), (.500, .684), (.190, .684)], .048, v)


def griff(mb, M, v, d=-1):
    """Heller Haltebügel an der gangseitigen Schulter (d = Richtung zum Gang)."""
    p = lambda u, dv, z: (u, v + d * dv, z); tube(mb, M["sitz_griff"], np.array([p(.050, .150, 1.168), p(.050, .228, 1.166), p(.055, .258, 1.135), p(.072, .262, .955), p(.085, .200, .865)]), .0145, 6)


def traeger(mb, M, vs, wand=1.30):
    """Quertraverse unter dem Sitz: von der Seitenwand auskragend, schwarze Kappe am Gang, kein Fuß."""
    v0 = min(vs) - .195; cylinder(mb, M["sitz_fuss"], (.330, v0, .272), (.330, wand, .272), .036, 10, caps=False); cylinder(mb, M["innen_schwarz"], (.330, v0 - .022, .272), (.330, v0, .272), .040, 10)
    for v in vs: add_box(mb, M["sitz_fuss"], (.250, .060, .050), (.350, v, .305))
    add_box(mb, M["sitz_fuss"], (.200, .045, .200), (.330, wand - .022, .272))


def gruppe(M, kl=2, vs=V_SITZ, wand=1.30, arme=None, buegel=True):
    """Sitze nebeneinander auf gemeinsamem Träger; vs = Sitzmitten."""
    mb = MeshBuilder()
    for v in vs: lehne(mb, M, kl, v); kissen(mb, M, kl, v)
    for a in arme if arme is not None else [min(vs) - .2415] + [(a + b) / 2 for a, b in zip(vs, vs[1:])] + [min(max(vs) + .2415, wand - .036)]: armlehne(mb, M, a)
    if buegel: griff(mb, M, min(vs))
    traeger(mb, M, vs, wand); return mb


def bank(M, n, teilung=.480):
    """Längssitzbank im Oberdeck: n Sitze nebeneinander, v läuft längs der Wand (Mitte bei 0), auf einem Sockel."""
    mb = MeshBuilder(); vs = [(i - (n - 1) / 2) * teilung for i in range(n)]
    for v in vs: lehne(mb, M, 2, v); kissen(mb, M, 2, v)
    for a in [v - teilung / 2 for v in vs] + [vs[-1] + teilung / 2]: armlehne(mb, M, a)
    return mb


def klappsitz(M, b=.438):
    """Klappsitz, hochgeklappt; u = Abstand von der Wand zum Raum, v quer, z: Polster oben, graue Sitzschale mit blauer Kante."""
    mb = MeshBuilder(); st = M["stoff2"]; g = M["schale_dunkel"]
    def polster(u0, u1, z0, z1):
        P = np.array([(u1, v, z) for z in (z0, z1) for v in (-b / 2, b / 2)] + [(u0, v, z1) for v in (-b / 2, b / 2)] + [(u0, v, z0) for v in (-b / 2, b / 2)]); U = lambda i, t: np.column_stack([P[i, 1] / IB.STOFF_B + .5, np.array(t) / IB.STOFF_H]); d = z1 - z0
        for f, n, t in (((0, 1, 3, 2), (1, 0, 0), (0, 0, d, d)), ((2, 3, 5, 4), (0, 0, 1), (d, d, d + u1 - u0, d + u1 - u0)), ((6, 7, 1, 0), (0, 0, -1), (0, 0, .05, .05))): i = list(f); mb.add(P[i], [(0, 1, 2, 3)], st, uvs=U(i, t), flip_to=np.tile(np.array(n, float), (4, 1)))
        for i, n in (((0, 2, 4, 6), -1.0), ((1, 3, 5, 7), 1.0)): mb.add(P[list(i)], [(0, 1, 2, 3)], st, uvs=np.tile([[.03, 0], [.03, .5], [.06, .5], [.06, 0]], 1), flip_to=np.tile([0, n, 0], (4, 1)))
    polster(.0, .052, .825, 1.080); polster(.050, .092, .770, .812); add_box(mb, g, (.045, b, .370), (.0725, 0, .585), r=.010, seg=1); add_box(mb, M["schale"], (.050, b, .030), (.025, 0, .800)); add_box(mb, M["schale"], (.050, b + .008, .160), (.025, 0, .50)); return mb


# ======================================================================= Tische
def _platte(mb, M, g, z, d=.024):
    P, T = bau.triangulate_2d(g); H = lambda q: np.column_stack([P, np.full(len(P), q)]); up = np.tile([0, 0, 1.0], (len(P), 1)); mb.add(H(z), T.tolist(), M["holz_tisch"], uvs=P / .9, normals=up, flip_to=up); mb.add(H(z - d), T.tolist(), M["holz_kante"], flip_to=-up); extrude_2d(mb, M["holz_kante"], g, d, plane_map((0, 0, z - d), (1, 0, 0), (0, 1, 0), (0, 0, 1)), caps=False)


def tisch(M, b=.42, v0=.365, wand=1.30, z=.735):
    """Großer Tisch zwischen zwei Sitzgruppen: Buchenplatte, gangseitig gerundet, graue Wandkonsole mit Steckdosenleiste."""
    mb = MeshBuilder(); h = b / 2; g = bau.smooth_poly([(-h, wand), (-h + .035, v0), (h - .035, v0), (h, wand)], .045, 4).union(box(-h, wand - .08, h, wand)).buffer(0); _platte(mb, M, g, z)
    K = Polygon([(-.185, .335), (.185, .335), (.205, .365), (.205, .610), (.150, .700), (-.150, .700), (-.205, .610), (-.205, .365)]); extrude_2d(mb, M["konsole"], K, .055, plane_map((0, wand + .005, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0))); extrude_2d(mb, M["innen_grau"], Polygon([(-.120, .430), (.120, .430), (.120, .590), (-.120, .590)]), .006, plane_map((0, wand - .050, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)))
    for s in (-1, 1): extrude_2d(mb, M["konsole"], Polygon([(wand, .705), (.62, .711), (.62, .698), (wand - .04, .560), (wand, .560)]), .018, plane_map((s * .115 - .009, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    cylinder(mb, M["innen_dunkel"], (0, wand - .050, .385), (0, wand - .056, .385), .016, 10); add_box(mb, M["alu"], (.200, .075, .008), (0, wand - .045, z + .003), r=.003, seg=1); add_box(mb, M["innen_dunkel"], (.060, .022, .003), (0, wand - .050, z + .0075)); return mb


def ablagetisch(M, b=.255, t=.165, wand=1.335, z=.735):
    """Kleine Ablage an der Wand zwischen zwei Sitzen."""
    mb = MeshBuilder(); h = b / 2; g = bau.smooth_poly([(-h, wand - t), (h, wand - t), (h, wand), (-h, wand)], .040, 4).union(box(-h, wand - .05, h, wand)).buffer(0); _platte(mb, M, g, z, .020); add_box(mb, M["konsole"], (b * .62, t * .6, .055), (0, wand - t * .32, z - .046), r=.008, seg=1); return mb


def klapptisch(M, b=.47, v0=.760, v1=1.190, z=.735):
    """Tisch im Oberdeck: Mittelteil fest, zwei Flügel klappbar (Fugen), auf einer Wandkonsole."""
    mb = MeshBuilder(); h = b / 2; g = bau.smooth_poly([(-h, v0), (h, v0), (h, v1), (-h, v1)], .030, 3).union(box(-h, v1 - .05, h, v1)).buffer(0); _platte(mb, M, g, z)
    for s in (-1, 1): add_box(mb, M["fuge"], (.003, v1 - v0 - .008, .0015), (s * .135, (v0 + v1) / 2, z + .0002))
    add_box(mb, M["konsole"], (.200, .300, .040), (0, v1 - .150, z - .044), r=.006, seg=1); add_box(mb, M["konsole"], (.220, .035, .260), (0, v1 + .010, z - .140), r=.008, seg=1); return mb


# ======================================================================= Gepäckregal
def regal(M, l, t, boeden=(.36, .98), h=1.36, r=.0145, kasten=False):
    """Rohrregal: Pfosten und Bügel aus Edelstahlrohr, Böden und Rückseite aus Blechstreifen (Foto Mehrzweckbereich).
    l längs (x), t quer (v ab 0), offen zur Seite v = 0."""
    mb = MeshBuilder(); E = M["edelstahl"]; x0, x1 = -l / 2 + r, l / 2 - r
    for x in (x0, x1): tube(mb, E, bau.fillet_path([(x, t - r, .12), (x, t - r, h), (x, r, h), (x, r, .22), (x, t * .55, .12)], .06, 3), r, 8)
    for v, z in ((t - r, h), (r, h), (t - r, .12), (t * .55, .12)): cylinder(mb, E, (x0, v, z), (x1, v, z), r * .85, 8, caps=False)
    n = max(3, int(round(l / .085)))
    for z in boeden:
        for v in (r, t - r): cylinder(mb, E, (x0, v, z), (x1, v, z), r * .85, 8, caps=False)
        for i in range(n): add_box(mb, M["alu"], (.034, t - 2 * r, .005), (x0 + (i + .5) * (x1 - x0) / n, t / 2, z + .012))
    zs = sorted(boeden) + [h]
    for a, b in zip(zs, zs[1:]):
        k = max(1, int((b - a) / .20))
        for j in range(1, k + 1):
            z = a + (b - a) * j / (k + 1); add_box(mb, M["alu"], (l - 2 * r, .005, .034), (0, t - r, z))
            for x in (x0, x1): add_box(mb, M["alu"], (.005, t - 2 * r, .034), (x, t / 2, z))
    if kasten:          # graue Behälter unter dem Regal
        for i in range(3): add_box(mb, M["schale"], (l * .86, t / 3 - .012, .300), (0, (i + .5) * t / 3, .155), r=.018, seg=1)
    return mb


def flaechen(mb): return sum(len(f) - 2 for f in mb.faces)
