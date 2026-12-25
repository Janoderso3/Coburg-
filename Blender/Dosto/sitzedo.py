"""Sitze, Klappsitze, Tische und Gepäckregale der Doppelstockwagen.

Sitzkoordinaten: u = Blickrichtung des Sitzenden ab der hintersten Stelle der Lehne, v = Abstand von der Wagenmitte (Gang bei kleinem v,
Wand bei WAND), z über Fußboden. Klasse 2: vier Sitze je Reihe, Klasse 1: drei Sitze je Reihe, breiter und mit hellem Kopfpolster."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechendo          # noqa: F401  setzt die Suchpfade
import bau
from bau import MeshBuilder, add_box, cylinder, extrude_2d, plane_map, rrect, tube
from sitze612 import gitter

WAND, TIEFE = 1.332, 0.620            # halbe Innenbreite, Tiefe eines Sitzes
V2, V1D, V1E = (0.588, 1.062), (0.530, 1.052), (1.000,)          # Sitzmitten: 2. Klasse, 1. Klasse doppelt und einzeln
STOFF = 0.240                         # Kantenlänge der Stoffkachel
_i = lambda z, p: np.interp(z, [q[0] for q in p], [q[1] for q in p])

#        z      halbe Breite  vorn   hinten
LEHNE = {2: [(.425, .222, .224, .108), (.500, .230, .222, .092), (.640, .231, .200, .064), (.800, .228, .165, .040), (.905, .223, .143, .026), (.950, .216, .132, .021), (.962, .206, .112, .020), (.976, .206, .112, .019),
             (.990, .214, .130, .017), (1.060, .212, .124, .008), (1.140, .206, .118, .003), (1.200, .190, .104, .004), (1.232, .160, .082, .012), (1.246, .110, .052, .026)],
         1: [(.425, .238, .226, .108), (.500, .248, .224, .092), (.640, .250, .202, .064), (.800, .248, .166, .040), (.880, .244, .148, .028), (.925, .236, .136, .023), (.938, .224, .114, .022), (.952, .224, .114, .021),
             (.968, .234, .136, .018), (1.050, .234, .134, .008), (1.140, .228, .128, .003), (1.205, .212, .112, .004), (1.242, .180, .088, .012), (1.258, .120, .054, .026)]}
KOPF_AB = 6                           # ab dieser Reihe Kopfpolster
ETA = np.array([-1, -.90, -.55, 0, .55, .90, 1.0]); RUECK = np.array([.86, 0, -.86])


def _stoff(M, kl): return (M["sitz1"], M["kopf1"]) if kl == 1 else (M["sitz2"], M["kopf2"])


def lehne(mb, M, kl, vc):
    """Rückenlehne als Netz über Höhe und Umfang: vorn gewölbtes Polster, Naht, Kopfpolster mit seitlichen Wangen, hinten Schale."""
    st, ko = _stoff(M, kl); G, UV = [], []; L = LEHNE[kl]; s = 0.0; vor = None
    for j, (z, w, f, r) in enumerate(L):
        y = ETA * w; t = (1 - np.abs(ETA) ** 5) ** .5; m = r + .55 * (f - r); wange = (.026 if j > KOPF_AB + 1 else .012) * np.clip((np.abs(ETA) - .42) / .45, 0, 1) * (np.abs(ETA) < .97) * (0 if j in (KOPF_AB, KOPF_AB + 1) else 1); u = m + (f - m) * t + wange; yb = RUECK * w; ub = r + (m - r) * np.array([.30, 0, .30])
        s += 0 if vor is None else math.hypot(f - vor[0], z - vor[1]); vor = (f, z); P = np.column_stack([np.concatenate([u, ub]), vc + np.concatenate([y, yb]), np.full(len(ETA) + len(RUECK), z)]); G.append(np.vstack([P, P[:1]])); UV.append(np.column_stack([(G[-1][:, 1] - vc) / STOFF, np.full(len(G[-1]), s / STOFF)]))
    G, uv = np.array(G), np.array(UV); k = len(ETA) - 1; sch = M["sitz_schale"]; gitter(mb, G, None, {st: uv, ko: uv, sch: uv}, (False, True), wahl=lambda i, j: sch if j >= k else ko if i >= KOPF_AB else st)
    D = G[-1][:-1]; mb.add(np.vstack([D, D.mean(0) + [0, 0, .006]]), [(i, (i + 1) % len(D), len(D)) for i in range(len(D))], ko, flip_to=np.tile([0, 0, 1.0], (len(D) + 1, 1)))


KISSEN = np.array([(.165, .438), (.340, .452), (.500, .466), (.572, .464), (.606, .446), (.616, .410), (.600, .366), (.420, .340), (.200, .330), (.130, .380)])


def kissen(mb, M, kl, vc):
    st = _stoff(M, kl)[0]; b = .230 if kl == 2 else .250; c = KISSEN.mean(0); P = np.vstack([KISSEN, KISSEN[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); vs = (-b, -b + .022, b - .022, b); G = []
    for v, e in zip(vs, (.90, 1, 1, .90)): Q = c + (P - c) * [1 - (1 - e) * .4, e]; G.append(np.column_stack([Q[:, 0], np.full(len(P), vc + v), Q[:, 1]]))
    G = np.array(G); uv = np.stack([np.tile(np.array(vs)[:, None] / STOFF, (1, len(P))), np.tile(s[None] / STOFF, (4, 1))], -1); sch = M["sitz_schale"]; gitter(mb, G, None, {st: uv, sch: uv}, (False, True), wahl=lambda i, j: st if j < 6 else sch)
    for k, w in ((0, -1.0), (-1, 1.0)): R = G[k][:-1]; n = len(R); mb.add(np.vstack([R, R.mean(0)]), [(i, (i + 1) % n, n) for i in range(n)], st, uvs=np.column_stack([np.vstack([R, R.mean(0)])[:, 0], np.vstack([R, R.mean(0)])[:, 2]]) / STOFF, flip_to=np.tile([0, w, 0], (n + 1, 1)))


def _prof(mb, mat, pts, b, v): extrude_2d(mb, mat, Polygon(pts), b, plane_map((0, v - b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def armlehne(mb, M, v): _prof(mb, M["armlehne_do"], [(.115, .600), (.120, .668), (.470, .676), (.505, .660), (.480, .632), (.240, .606)], .046, v)


def haltegriff(mb, M, v, d=-1, z=1.205):
    """Heller Haltegriff an der gangseitigen Schulter."""
    p = lambda u, dv, h: (u, v + d * dv, h); tube(mb, M["sitz_griff_do"], np.array([p(.030, .110, z - .010), p(.030, .205, z + .004), p(.035, .243, z - .030), p(.050, .248, z - .150), p(.055, .205, z - .185)]), .0135, 5)


def gestell(mb, M, vs, wand):
    """Quertraverse von der Wand, geschlossener Fuß unter dem gangseitigen Sitz."""
    a = min(vs) - .15; quader = lambda x, y, z: add_box(mb, M["sitz_fuss_do"], (x[1] - x[0], y[1] - y[0], z[1] - z[0]), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2)); quader((.300, .372), (a, wand), (.262, .330)); quader((.312, .360), (a + .02, a + .07), (.012, .262)); quader((.200, .470), (a - .005, a + .095), (0, .014))


def gruppe(M, kl=2, vs=None, wand=WAND, griff=True):
    """Sitze nebeneinander auf gemeinsamem Gestell; vs = Sitzmitten."""
    vs = V2 if vs is None else vs; mb = MeshBuilder(); b = .2370 if kl == 2 else .2610
    for v in vs: lehne(mb, M, kl, v); kissen(mb, M, kl, v)
    for a in [min(vs) - b] + [(p + q) / 2 for p, q in zip(vs, vs[1:])] + ([] if max(vs) + b > wand - .05 else [max(vs) + b]): armlehne(mb, M, a)
    if griff: haltegriff(mb, M, min(vs), z=1.205 if kl == 2 else 1.215)
    gestell(mb, M, vs, wand); return mb


def bank(M, n, teilung=.478):
    """Längsbank: n Sitze nebeneinander, v läuft längs der Wand (Mitte bei 0)."""
    mb = MeshBuilder(); vs = [(i - (n - 1) / 2) * teilung for i in range(n)]
    for v in vs: lehne(mb, M, 2, v); kissen(mb, M, 2, v)
    for a in [v - teilung / 2 for v in vs] + [vs[-1] + teilung / 2]: armlehne(mb, M, a)
    add_box(mb, M["sitz_fuss_do"], (.30, n * teilung - .10, .33), (.20, 0, .165)); return mb


def klappsitz(M, b=.440):
    """Klappsitz, hochgeklappt; u = Abstand von der Wand zum Raum, v quer."""
    mb = MeshBuilder(); st = M["sitz2"]
    def polster(u0, u1, z0, z1):
        e = .012; a = np.array([(u0, z0), (u1 - e, z0), (u1, z0 + e), (u1, z1 - e), (u1 - e, z1), (u0, z1)]); n = len(a); P = np.array([(u, v, z) for v in (-b / 2, b / 2) for u, z in a]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); U = np.array([(v / STOFF, t / STOFF) for v in (-b / 2, b / 2) for t in s]); c = P.mean(0)
        mb.add(P, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], st, uvs=U, flip_to=P - c); [mb.add(P[k * n:(k + 1) * n], [tuple(range(n))], st, uvs=np.tile([.1, .1], (n, 1)), flip_to=np.tile([0, w, 0], (n, 1))) for k, w in ((0, -1.0), (1, 1.0))]
    polster(0, .055, .840, 1.120); polster(.045, .100, .420, .790); add_box(mb, M["sitz_schale"], (.030, b + .010, .420), (.115, 0, .600), r=.010, seg=1); add_box(mb, M["sitz_fuss_do"], (.060, b, .060), (.030, 0, .400)); return mb


# ======================================================================= Tisch, Regal
def tisch(M, b=.360, t=.460, wand=WAND, z=.715, eimer=True):
    """Kleiner Tisch am Fenster zwischen gegenüberliegenden Sitzen, darunter der Abfallbehälter."""
    mb = MeshBuilder(); h = b / 2; g = bau.smooth_poly([(-h, wand), (-h, wand - t), (h, wand - t), (h, wand)], .050, 4).union(box(-h, wand - .10, h, wand)).buffer(0); P, T = bau.triangulate_2d(g); up = np.tile([0, 0, 1.0], (len(P), 1)); H = lambda q: np.column_stack([P, np.full(len(P), q)]); d = .026
    mb.add(H(z), T.tolist(), M["tisch_do"], normals=up, flip_to=up); mb.add(H(z - d), T.tolist(), M["tisch_do"], flip_to=-up); extrude_2d(mb, M["tischkante_do"], g, d, plane_map((0, 0, z - d), (1, 0, 0), (0, 1, 0), (0, 0, 1)), caps=False)
    extrude_2d(mb, M["sitz_fuss_do"], Polygon([(wand, z - d), (wand - t * .72, z - d), (wand - t * .72, z - d - .018), (wand - .05, z - d - .150), (wand, z - d - .150)]), .024, plane_map((-.012, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    if eimer: add_box(mb, M["innen_grau"], (.250, .120, .300), (0, wand - .062, z - .360), r=.012, seg=1); add_box(mb, M["edelstahl"], (.254, .126, .030), (0, wand - .062, z - .200), r=.006, seg=1)
    return mb


def regal(M, l, t, boeden=(.38, .88), h=1.36, r=.0145):
    """Gepäckregal aus Edelstahlrohr mit Blechböden; l längs (x), t quer (v ab 0)."""
    mb = MeshBuilder(); E = M["edelstahl"]; x0, x1 = -l / 2 + r, l / 2 - r
    for x in (x0, x1): tube(mb, E, bau.fillet_path([(x, t - r, 0), (x, t - r, h), (x, r, h), (x, r, 0)], .06, 2), r, 6)
    for z in tuple(boeden) + (h,):
        for v in (r, t - r): cylinder(mb, E, (x0, v, z), (x1, v, z), r * .85, 6, caps=False)
    for z in boeden: add_box(mb, M["alu"], (l - .03, t - .03, .012), (0, t / 2, z + .012))
    for z in np.linspace(boeden[0], h, 6)[1:-1]:
        cylinder(mb, E, (x0, t - r, z), (x1, t - r, z), .006, 5, caps=False); [cylinder(mb, E, (x, r, z), (x, t - r, z), .006, 5, caps=False) for x in (x0, x1)]
    return mb


def dreiecke(mb): return sum(len(f) - 2 for f in mb.faces)


if __name__ == "__main__":
    class _M(dict):
        def __missing__(self, k): return k
    for k in (1, 2): print(k, dreiecke(gruppe(_M(), k)), "Dreiecke je Sitzpaar")
    print("Klappsitz", dreiecke(klappsitz(_M())), "Tisch", dreiecke(tisch(_M())), "Regal", dreiecke(regal(_M(), .7, .8)))
