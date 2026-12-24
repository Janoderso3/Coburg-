"""Sitze des VT 650 der agilis: hohe Lehne mit abgesetztem Kopfteil im Vogelstoff, blaugraue Rückenschale mit flachem Feld, gelbgrüner
Griffbügel an der Gangseite, Armlehne mit Holzauflage, Klappsitze mit gerippter Unterschale. Umrisse aus den Innenfotos der OWS Weiden,
deren Kamera aus Leuchten, Fensterpfosten und Decke zurückgerechnet wurde; siehe README.

Sitzkoordinaten: u = Blickrichtung ab Lehnenrückseite, v = Abstand von der Wagenmitte, z über Boden; der Gang liegt bei kleinem v."""
import math
import numpy as np
from shapely.geometry import Polygon

import flaechen650          # setzt die Suchpfade
import innenbilder650 as IB
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, tube
from sitze612 import gitter

TEILUNG = 0.435                       # Abstand der Sitzmitten
V2, V3 = (0.685, 1.120), (0.250, 0.685, 1.120)          # Sitzmitten der Zweier- und Dreierreihen
TIEFE = 0.605                         # Lehnenrückseite bis Vorderkante Kissen
NAHT, OBEN = 1.070, 1.252             # Naht unter dem Kopfteil, Oberkante
_HW = [(.330, .2150), (.450, .2215), (.651, .2215), (.748, .2185), (.797, .2150), (.846, .2090), (.919, .1925), (.992, .1736), (1.070, .1480), (1.150, .1290), (1.200, .1170), (1.225, .1090), (1.240, .0980), (1.249, .0800), (1.252, .0600)]          # halbe Breite über Boden
_UF = [(.330, .205), (.450, .201), (.650, .186), (.850, .156), (1.050, .121), (1.150, .112), (1.200, .107), (1.225, .101), (1.240, .092), (1.249, .080), (1.252, .070)]          # Vorderseite
_UR = [(.330, .150), (.450, .130), (.650, .100), (.850, .065), (1.050, .031), (1.150, .030), (1.200, .033), (1.225, .038), (1.240, .045), (1.249, .054), (1.252, .060)]          # Rückseite
ZL = np.array([.330, .450, .580, .720, .850, .940, 1.002, 1.010, 1.064, 1.070, 1.076, 1.130, 1.190, 1.225, 1.240, 1.249, 1.252])
FELD_O, KOPF = 6, 9                   # Reihen: Oberkante des vertieften Felds, Beginn des Kopfteils
EV = np.array([-1, -.962, -.935, -.74, -.38, 0, .38, .74, .935, .962, 1.0]); ER = np.array([.965, .795, .765, 0, -.765, -.795, -.965])
_i = lambda z, p: float(np.interp(z, [q[0] for q in p], [q[1] for q in p]))
ur = lambda z: _i(z, _UR)


def _uv(a, b, ab): return np.stack([a / IB.STOFF_K + ab[0], b / IB.STOFF_K + ab[1]], -1)


def lehne(mb, M, vc, ab=(0, 0)):
    """Rückenlehne: vorn und an den Flanken Stoff mit Keder, Kopfteil ringsum bezogen, hinten Schale mit 4 mm tiefem Feld."""
    G, U = [], []; st, ke, ru, nu = M["stoff2"], M["sitz_keder"], M["sitz_ruecken"], M["sitz_nut"]; k = len(EV) - 1
    for i, z in enumerate(ZL):
        w, f, r = _i(z, _HW), _i(z, _UF), _i(z, _UR); n = .0045 if abs(z - NAHT) < 1e-6 else 0.0; w, f, r = w - n, f - n, r + (n if i >= KOPF else 0); m = r + (.42 if i >= KOPF else .36) * (f - r); t = (1 - np.abs(EV) ** 5) ** .2; wulst = .0022 * (np.abs(np.abs(EV) - .9485) < .02)
        polster = .006 * np.exp(-((z - .56) / .13) ** 2) * (1 - (EV / .8) ** 2).clip(0) - .008 * np.exp(-((z - .93) / .12) ** 2) * (1 - (EV / .8) ** 2).clip(0); u = m + (f - m) * t + wulst + polster; er = ER.copy()
        if i == FELD_O: er[[1, 2, 4, 5]] *= .94          # abgerundete obere Ecken des Felds
        tief = .004 * (np.abs(er) < .78) * (i <= FELD_O); ub = m - (m - r) * (1 - np.abs(er) ** 7) ** (1 / 7) + tief; P = np.column_stack([np.concatenate([u, ub]), vc + np.concatenate([EV * w, er * w]), np.full(len(EV) + len(er), z)]); P = np.vstack([P, P[:1]]); G.append(P); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]); U.append(s - s[k // 2])
    G = np.array(G); l = np.concatenate([[0], np.cumsum(np.hypot(np.diff([_i(z, _UF) for z in ZL]), np.diff(ZL)))]); uv = _uv(np.array(U), l[:, None] * np.ones(G.shape[1]), ab); d = {m: uv for m in (st, ke, ru, nu)}
    gitter(mb, G, None, d, (False, True), wahl=lambda i, j: (ke if j in (1, k - 2) else st) if j < k or i >= KOPF - 1 else nu if (j in (k + 2, k + 5) and i <= FELD_O) or (i == FELD_O and k + 2 <= j <= k + 5) else ru); D = G[-1][:-1]; q = np.vstack([D, D.mean(0) + [0, 0, .001]]); mb.add(q, [(i, (i + 1) % len(D), len(D)) for i in range(len(D))], st, uvs=_uv(q[:, 1], q[:, 0], ab), flip_to=np.tile([0, 0, 1.0], (len(q), 1)))
    D = G[0][:-1]; mb.add(D, [tuple(range(len(D)))], ru, flip_to=np.tile([0, 0, -1.0], (len(D), 1)))


_KI = np.array([(.196, .462), (.300, .447), (.430, .449), (.530, .455), (.575, .449), (.600, .428), (.605, .400), (.594, .372), (.568, .352), (.540, .344), (.196, .352)])          # Querschnitt des Kissens (u, z)


def kissen(mb, M, vc, ab=(0, 0), b=.2155):
    """Sitzkissen: Stoff oben, vorn und seitlich, unten hellgraue Schale."""
    c = _KI.mean(0); P = np.vstack([_KI, _KI[:1]]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); G, vs = [], (-b, -b + .007, -b + .030, 0, b - .030, b - .007, b)
    for v, e in zip(vs, (.72, .92, 1, 1, 1, .92, .72)): Q = c + (P - c) * [1 - (1 - e) * .30, e]; G.append(np.column_stack([Q[:, 0], np.full(len(P), vc + v), Q[:, 1]]))
    G = np.array(G); st, sr = M["stoff2"], M["sitz_rahmen"]; uv = _uv(np.array(vs)[:, None] * np.ones(len(P)), .45 - s[None] * np.ones((len(vs), 1)), ab); gitter(mb, G, None, {st: uv, sr: uv}, (False, True), wahl=lambda i, j: st if j < 9 else sr)
    for q, w in ((0, -1.0), (-1, 1.0)): R = np.vstack([G[q][:-1], G[q][:-1].mean(0)]); n = len(R) - 1; mb.add(R, [(i, (i + 1) % n, n) for i in range(n)], st, uvs=_uv(R[:, 0], R[:, 2], ab), flip_to=np.tile([0, w, 0], (n + 1, 1)))


_BUEGEL = [(.060, 1.287), (.133, 1.287), (.1845, 1.1236), (.175, 1.099), (.092, 1.097), (.0545, 1.231)]


def griff(mb, M, vc, d=-1, u=.018):
    """Geschlossener gelbgrüner Griffbügel hinter der Kante des Kopfteils an der Gangseite; zwei graue Kappen auf den Schrauben."""
    g = bau.smooth_poly(_BUEGEL, .030, 4); c = np.asarray(g.exterior.coords)[:-1]; c = c[np.concatenate([[True], np.linalg.norm(np.diff(c, axis=0), axis=1) > .005])]; n = len(c); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); o = np.stack([t[:, 1], -t[:, 0]], 1); G = []
    for k in np.linspace(0, 2 * math.pi, 9): a, b = math.cos(k) * .0160, math.sin(k) * .0155; G.append(np.column_stack([np.full(n, u) + b, vc + d * (c[:, 0] + o[:, 0] * a), c[:, 1] + o[:, 1] * a]))
    G = np.array(G).transpose(1, 0, 2); G = np.concatenate([G, G[:1]]); gitter(mb, G, M["sitz_griff"], None, (True, True))
    for v, z in ((.0565, 1.248), (.094, 1.0985)): add_lathe(mb, M["griff_kappe"], [(0, .0022), (.0085, .0018), (.0108, 0.0), (.0108, -.004)], 12, mat4(bau.frame_from_axis((-1, 0, 0)), (u - .0150, vc + d * v, z))); cylinder(mb, M["sitz_rahmen"], (u + .010, vc + d * v, z), (u + .034, vc + d * v, z), .009, 6)


def _prof(mb, mat, pts, b, v): extrude_2d(mb, mat, Polygon(pts).buffer(0), b, plane_map((0, v - b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def armlehne(mb, M, v, a=1):
    """Gerade Armlehne, heruntergeklappt: hellgrauer Körper mit runder Gelenkscheibe, Holzauflage läuft vorn um die Rundung."""
    koerper = [(.150, .596), (.156, .622), (.185, .637), (.300, .640), (.520, .642), (.548, .632), (.556, .614), (.546, .600), (.500, .595), (.300, .590), (.190, .578), (.165, .580)]; _prof(mb, M["sitz_rahmen"], koerper, .038, v); holz = [(.200, .6365), (.300, .6400), (.520, .6420), (.549, .6325), (.5575, .614), (.5650, .614), (.5560, .638), (.524, .650), (.300, .648), (.208, .645)]; _prof(mb, M["armlehne"], holz, .046, v)
    cylinder(mb, M["sitz_rahmen"], (.172, v - .024, .606), (.172, v + .024, .606), .030, 14); [add_lathe(mb, M["schraube"], [(0, .0012), (.0052, .0010), (.0058, 0.0)], 8, mat4(bau.frame_from_axis((0, -a, 0)), (u, v - a * .019, .617))) for u in (.250, .370, .490)]


def armbuegel(mb, M, v, a=1):
    """Feste Armlehne der Hochflurreihen: offener heller Bügel vom Lehnenfuß nach vorn bis zum Sitzträger, darauf die geschwungene Holzauflage."""
    p = [(.150, .560), (.215, .612), (.330, .640), (.440, .636), (.512, .606), (.545, .545), (.548, .440), (.540, .330)]; L = bau.fillet_path([(u, 0, z) for u, z in p], .060, 3) if hasattr(bau, "fillet_path") else np.array([(u, 0, z) for u, z in p]); c = np.asarray(L)[:, [0, 2]]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], 1); n = np.where(n[:, 1:] < -.2, -n, n); h = .0165; o = c + n * h; i = c - n * h; _prof(mb, M["sitz_rahmen"], np.vstack([o, i[::-1]]).tolist(), .030, v)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); m = (s > .075) & (s < .44); x = o[m]; y = (o + n * .0125)[m]; _prof(mb, M["armlehne"], np.vstack([y, x[::-1]]).tolist(), .044, v)


def gestell(mb, M, vs, wand):
    """Träger quer unter den Sitzen von der Wandschiene bis zum Gang, rechteckige Füße mit Schrauben."""
    f, d = M["sitz_fuss"], M["sitz_rahmen"]; v0 = vs[0] - TEILUNG / 2 + .030; add_box(mb, f, (.060, wand - v0, .050), (.340, (v0 + wand) / 2, .318), r=.0); add_box(mb, f, (.170, .030, .130), (.340, wand - .015, .300)); fuss = [vs[0] - .035] + ([vs[1] + TEILUNG / 2 - .02] if len(vs) > 2 else [])
    for v in vs: [add_box(mb, d, (.330, .026, .030), (.365, v + e * .150, .342)) for e in (-1, 1)]; add_box(mb, d, (.030, .260, .110), (.196, v, .330))
    for v in fuss: add_box(mb, f, (.075, .045, .298), (.340, v, .149), r=.0); add_box(mb, f, (.180, .080, .010), (.340, v, .005)); [add_lathe(mb, M["schraube"], [(0, .005), (.008, .004), (.009, 0.0)], 8, mat4(np.eye(3), (.340 + e * .068, v, .010))) for e in (-1, 1)]; [add_lathe(mb, M["schraube"], [(0, .003), (.007, .0024), (.008, 0.0)], 8, mat4(bau.frame_from_axis((0, -1, 0)), (.340, v - .0225, z))) for z in (.090, .235)]


def gruppe(M, vs, wand, buegel=False, versatz=0, griffe=True):
    """Sitzreihe aus zwei oder drei Sitzen. versatz verschiebt das Stoffbild, damit sich die Reihen nicht gleichen."""
    mb = MeshBuilder(); r = np.random.default_rng(100 + versatz)
    for v in vs: a, b = r.uniform(0, 1, 2), r.uniform(0, 1, 2); lehne(mb, M, v, a); kissen(mb, M, v, b)
    va = vs[0] - TEILUNG / 2 - .012; (armbuegel if buegel else armlehne)(mb, M, va)
    if griffe: griff(mb, M, vs[0])
    gestell(mb, M, vs, wand); return mb


# ======================================================================= Klappsitze
def _platte(mb, mat, w, z0, z1, u0, u1, r, ab=(0, 0), hinten=False):
    """Polsterplatte (halbe Breite w) mit gerundeter Kante nach vorn (u1)."""
    h = (z1 - z0) / 2; zc = (z0 + z1) / 2; e = min(.045, w * .5); ring = lambda d: np.asarray(bau.rrect(-w + d, -h + d, w - d, h - d, max(e - d, .004), 4).exterior.coords)[:-1]; S = [(0.0, u0), (0.0, u1 - r), (r * .3, u1 - r * .3), (r, u1)]; n = len(ring(0)); G = np.array([np.column_stack([np.full(n, u), ring(d)[:, 0], zc + ring(d)[:, 1]]) for d, u in S]); G = np.concatenate([G, G[:, :1]], 1); uv = _uv(G[..., 1] + 0, G[..., 2] + (G[..., 0] - u1), ab); gitter(mb, G, mat, uv, (False, True)); P, T = bau.triangulate_2d(Polygon(ring(r))); mb.add(np.column_stack([np.full(len(P), u1), P[:, 0], zc + P[:, 1]]), T.tolist(), mat, uvs=_uv(P[:, 0], zc + P[:, 1], ab), flip_to=np.tile([1.0, 0, 0], (len(P), 1)))


def klappsitz(M, b=.445, versatz=0):
    """Klappsitz, hochgeklappt: Rückenpolster, davor das Kissen mit der warmgrauen Schale und drei senkrechten Mulden.
    u = Abstand von der Wand, v quer, z über Boden."""
    mb = MeshBuilder(); r = np.random.default_rng(500 + versatz); w = b / 2 - .006; add_box(mb, M["sitz_rahmen"], (.022, 2 * w + .006, .480), (.011, 0, .690), r=.0); _platte(mb, M["stoff2"], w - .006, .470, .945, .020, .052, .014, r.uniform(0, 1, 2)); _platte(mb, M["stoff2"], w - .002, .462, .922, .058, .100, .012, r.uniform(0, 1, 2)); s = M["schale_dunkel"]
    ws, z0, z1 = w - .010, .458, .912; a = Polygon([(-ws, z0), (ws, z0), (ws, z1), (-ws, z1)]); a = bau.smooth_poly([(-ws, z0), (ws, z0), (ws, z1), (-ws, z1)], .040, 4); mulden = [bau.rrect(v - .021, z0 + .090, v + .021, z1 - .085, .0205, 4) for v in (-.092, 0.0, .092)]
    ring = np.asarray(a.exterior.coords)[:-1]; inn = np.asarray(a.buffer(-.012, quad_segs=4).exterior.coords)[:-1]; n = len(ring); vorn = .132; G = np.array([np.column_stack([np.full(n, .096), ring]), np.column_stack([np.full(n, vorn - .010), ring]), np.column_stack([np.full(n, vorn - .003), ring + (ring.mean(0) - ring) * .018]), np.column_stack([np.full(n, vorn), ring + (ring.mean(0) - ring) * .045])]); G = np.concatenate([G, G[:, :1]], 1); gitter(mb, G, s, None, (False, True)); f = Polygon(G[-1][:-1][:, 1:])
    for m in mulden: f = f.difference(m)
    P, T = bau.triangulate_2d(f); mb.add(np.column_stack([np.full(len(P), vorn), P]), T.tolist(), s, flip_to=np.tile([1.0, 0, 0], (len(P), 1)))
    for m in mulden:
        c = np.asarray(m.exterior.coords)[:-1]; k = len(c); c2 = c + (c.mean(0) - c) * [.35, .05]; V = np.vstack([np.column_stack([np.full(k, vorn), c]), np.column_stack([np.full(k, vorn - .008), c2])]); nn = np.vstack([np.column_stack([np.full(k, .5), c.mean(0) - c])] * 2); mb.add(V, [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], M["schale_nut"], flip_to=nn); mb.add(V[k:], [tuple(range(k))], s, flip_to=np.tile([1.0, 0, 0], (k, 1)))
    for e in (-1, 1): add_box(mb, M["sitz_rahmen"], (.095, .010, .090), (.055, e * (w + .001), .500), r=.0); cylinder(mb, M["schraube"], (.070, e * (w + .004), .490), (.070, e * (w + .009), .490), .010, 8)
    add_box(mb, M["sitz_fuss"], (.030, b * .55, .060), (.020, 0, .430)); return mb


def _teste(ziel):
    import bpy, sys
    import material650 as MT
    bpy.ops.wm.read_factory_settings(use_empty=True); M, L = MT.materialien(); g = gruppe(M, V3, 1.352, False, 1); ob = g.build("Dreier", bpy.context.scene.collection); print("Dreier", len(ob.data.loop_triangles) if ob.data.loop_triangles else sum(len(p.vertices) - 2 for p in ob.data.polygons)); g2 = gruppe(M, V2, 1.352, True, 2).build("Zweier", bpy.context.scene.collection); g2.location = (1.6, 0, 0); print("Zweier", sum(len(p.vertices) - 2 for p in g2.data.polygons))
    g3 = gruppe(M, V3, 1.352, False, 3).build("DreierHinten", bpy.context.scene.collection); g3.location = (-0.86, 0, 0); k = klappsitz(M).build("Klapp", bpy.context.scene.collection); k.location = (3.0, .5, 0); print("Klapp", sum(len(p.vertices) - 2 for p in k.data.polygons)); k2 = klappsitz(M, versatz=1).build("Klapp2", bpy.context.scene.collection); k2.location = (3.0, .95, 0); bpy.ops.wm.save_as_mainfile(filepath=ziel)


if __name__ == "__main__":
    import sys
    _teste(sys.argv[1])
