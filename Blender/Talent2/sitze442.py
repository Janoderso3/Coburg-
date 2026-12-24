"""Sitze des Talent 2 im Franken-Thüringen-Express (Kiel „Match“): zur Wand auskragend mit einem Fuß am Gang. 2. Klasse blauer Stoff mit
dunklen Quadraten, trapezförmiges Kopfteil, geschlossener heller Haltegriff, Holzklapptisch und Netz an der Rückenschale; 1. Klasse
schwarzes Leder mit nach oben breiterem Kopfteil. Umrisse aus den entzerrten Pressefotos vom 11.09.2012 und dem Foto der 1. Klasse der
DB (Baureihe 1442). u = Blickrichtung ab Lehnenrückseite, v = Abstand von der Wagenmitte, z über Boden."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen442          # setzt die Suchpfade
import innenbilder442 as IB
import bau
import sitzehc as SH
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, tube
from sitze612 import gitter

V_SITZ = (0.620, 1.080)               # Sitzmitten am Gang und am Fenster (Pressefoto: Kopfteile bei 0,62 und 1,08 m)
B_SITZ = 0.228                        # halbe Teilung bis zur Armlehne am Gang
HW = {2: [(.42, .218), (.52, .228), (.66, .224), (.728, .219), (.832, .205), (.934, .186), (1.022, .166), (1.030, .168), (1.10, .149), (1.17, .126), (1.212, .110), (1.234, .094), (1.242, .070)],
      1: [(.42, .220), (.52, .230), (.66, .228), (.80, .212), (.934, .188), (1.012, .170), (1.020, .172), (1.10, .190), (1.18, .209), (1.232, .214), (1.262, .198), (1.280, .150)]}          # halbe Breite über Boden
UF = {2: [(.42, .226), (.50, .216), (.62, .196), (.80, .164), (.92, .138), (1.022, .118), (1.030, .130), (1.10, .128), (1.17, .114), (1.212, .098), (1.234, .076), (1.242, .052)],
      1: [(.42, .230), (.50, .222), (.62, .202), (.80, .168), (.92, .142), (1.012, .124), (1.020, .140), (1.10, .146), (1.18, .138), (1.232, .118), (1.262, .092), (1.280, .056)]}
UR = [(.42, .100), (.70, .056), (1.00, .016), (1.10, .004), (1.17, .000), (1.215, .004), (1.245, .018), (1.280, .036)]
ZL = {2: [.42, .52, .66, .80, .92, 1.022, 1.030, 1.050, 1.12, 1.18, 1.215, 1.234, 1.242], 1: [.42, .52, .66, .80, .92, 1.012, 1.020, 1.042, 1.11, 1.18, 1.235, 1.265, 1.280]}
GRENZE = 6                            # Reihe, ab der das Kopfteil beginnt
ETA = np.array([-1, -.95, -.80, -.53, 0, .53, .80, .95, 1.0]); ETR = np.array([.93, .55, -.55, -.93])
_i = lambda z, p: np.interp(z, [q[0] for q in p], [q[1] for q in p])
ur = lambda z: float(_i(z, UR))


def lehne(mb, M, kl, vc):
    """Rückenlehne: vorn Bezug, an den Seiten heller Rahmen, hinten graue Schale; Kopfteil mit gerader Naht abgesetzt."""
    st, ko = M["stoff1" if kl == 1 else "stoff2"], M["kopf_erste" if kl == 1 else "kopf_leder"]; G, zs = [], np.array(ZL[kl]); k = len(ETA) - 1
    for i, z in enumerate(zs):
        w, f, r = _i(z, HW[kl]), _i(z, UF[kl]), _i(z, UR); m = r + min(.040, .42 * (f - r)); y = ETA * w; t = (1 - np.abs(ETA) ** 4.2) ** (1 / 4.2); wa = .015 * np.exp(-((np.abs(y) - .180) / .038) ** 2) * np.interp(z, [.45, .55, .85, .98], [.3, 1, 1, 0])
        if kl == 1: wa = wa + .028 * np.clip((np.abs(ETA) - .45) / .5, 0, 1) ** 1.4 * np.interp(z, [1.02, 1.08, 1.20, 1.26], [0, 1, 1, 0])          # Ohren des Kopfteils
        u = m + (f - m) * t + wa * (np.abs(ETA) < .97); yb = ETR * w; ub = m - (m - r) * (1 - np.abs(ETR) ** 6) ** (1 / 6); P = np.column_stack([np.concatenate([u, ub]), vc + np.concatenate([y, yb]), np.full(len(ETA) + 4, z)]); G.append(np.vstack([P, P[:1]]))
    G = np.array(G); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff([_i(z, UF[kl]) for z in zs]), np.diff(zs)))]); uv = np.stack([(G[..., 1] - vc) / IB.STOFF_B + .5, s[:, None] / IB.STOFF_H * np.ones_like(G[..., 0])], -1); ra, ru = M["sitz_rahmen"], M["sitz_ruecken"]
    gitter(mb, G, None, {st: uv, ko: uv, ra: uv, ru: uv}, (False, True), wahl=lambda i, j: ko if i >= GRENZE - 1 else st if j < k else ra if j in (k, k + 4) else ru)
    D = G[-1][:-1]; mb.add(np.vstack([D, D.mean(0)]), [(i, (i + 1) % len(D), len(D)) for i in range(len(D))], ko, flip_to=np.tile([0, 0, 1.0], (len(D) + 1, 1)))


def rueckseite(mb, M, vc):
    """Rückenschale: Quernut, Holzklapptisch mit Riegel, Netz für Zeitungen darunter."""
    q = lambda v, z, d: (ur(z) - d, vc + v, z); f = lambda P, mat, uv=None: mb.add(np.array(P), [tuple(range(len(P)))], M[mat], uvs=uv, flip_to=np.tile([-1.0, 0, .1], (len(P), 1))); f([q(-.168, .961, .0012), q(.168, .961, .0012), q(.167, .967, .0012), q(-.167, .967, .0012)], "schale_dunkel")
    a, b = np.array(q(0, .702, .0)), np.array(q(0, .884, .0)); e = (b - a) / np.linalg.norm(b - a); n = np.array([-e[2], 0, e[0]]); h = np.linalg.norm(b - a); g = bau.smooth_poly([(-.176, h * .55), (-.170, h), (.170, h), (.176, h * .55)], .046, 2); g = Polygon([(-.180, 0.0), (.180, 0.0), (.176, h * .55)] + [tuple(p) for p in np.asarray(g.exterior.coords)[:-1] if p[1] > h * .56 and p[0] > 0][::1] + [tuple(p) for p in np.asarray(g.exterior.coords)[:-1] if p[1] > h * .56 and p[0] <= 0] + [(-.176, h * .55)]).convex_hull; W = lambda P, t: a + P[:, :1] * [0, -1.0, 0] + P[:, 1:] * e + n * t; c = np.asarray(g.exterior.coords)[:-1]; m = len(c); V = np.vstack([W(c, -.002), W(c, .016)]); l = (c - c.mean(0)) @ np.array([[0, -1.0, 0], e]); mb.add(V, [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], M["holz_kante"], flip_to=np.vstack([l, l])); P, T = bau.triangulate_2d(g); mb.add(W(P, .016), T.tolist(), M["holz_kante"], flip_to=np.tile(n, (len(P), 1))); P, T = bau.triangulate_2d(g.buffer(-.0045)); mb.add(W(P, .0166), T.tolist(), M["holz_tisch"], flip_to=np.tile(n, (len(P), 1)))
    add_box(mb, M["sitz_rahmen"], (.018, .024, .058), np.array(q(0, .906, .012))); [add_box(mb, M["sitz_rahmen"], (.022, .024, .038), np.array(q(v, .682, .006))) for v in (-.168, .168)]; W = [(-.186, .435), (.186, .435), (.180, .612), (0, .598), (-.180, .612)]; f([q(v, z, .006) for v, z in W], "sitz_netz", np.array(W) / .042); [add_box(mb, M["innen_schwarz"], (.010, .186, .010), np.array(q(v, .605, .006)), rot=bau.rot_x(w)) for v, w in ((-.092, .076), (.092, -.076))]


def griff(mb, M, vc, d=-1):
    """Geschlossener heller Haltegriff an der Gangseite des Kopfteils: schräges Oval, parallel zu dessen Flanke."""
    P = [(-.069, 1.239), (-.145, 1.242), (-.209, 1.078), (-.201, 1.040), (-.120, 1.040), (-.069, 1.142)]; g = bau.smooth_poly(P, .024, 2); c = np.asarray(g.exterior.coords)[:-1]; c = c[np.concatenate([[True], np.linalg.norm(np.diff(c, axis=0), axis=1) > .006])]; n = len(c); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); o = np.stack([t[:, 1], -t[:, 0]], 1); G = []
    for k in np.linspace(0, 2 * math.pi, 7): r = np.array([math.cos(k), math.sin(k)]) * .0168; G.append(np.column_stack([np.full(n, -.017) + r[1], vc - d * (c[:, 0] + o[:, 0] * r[0]), c[:, 1] + o[:, 1] * r[0]]))
    G = np.array(G).transpose(1, 0, 2); G = np.concatenate([G, G[:1]]); gitter(mb, G, M["sitz_griff"], None, (True, True)); add_box(mb, M["sitz_griff"], (.036, .030, .044), (.004, vc - d * -.076, 1.190))


def armlehne(mb, M, v, aussen=0, holz="armlehne"):
    """Armlehne: Holzauflage, nach vorn abfallend, auf hellgrauem Träger mit runder Gelenkscheibe; aussen = Seite des Sitzrahmens am Gang."""
    pr = lambda mat, pts, b: extrude_2d(mb, M[mat], Polygon(pts), b, plane_map((0, v - b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))); pr("sitz_rahmen", [(.120, .560), (.110, .604), (.150, .624), (.300, .612), (.470, .596), (.520, .574), (.515, .548), (.300, .556), (.180, .540)], .036); pr(holz, [(.186, .618), (.300, .609), (.468, .594), (.514, .572), (.524, .546), (.542, .552), (.530, .586), (.480, .610), (.300, .626), (.196, .634)], .046)
    cylinder(mb, M["sitz_griff"], (.148, v - .025, .590), (.148, v + .025, .590), .031, 10)
    if aussen: extrude_2d(mb, M["sitz_rahmen"], Polygon([(.110, .600), (.200, .560), (.330, .505), (.560, .470), (.575, .440), (.540, .405), (.300, .395), (.150, .430), (.105, .500)]), .020, plane_map((0, v + aussen * .012 - .010, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def gruppe(M, kl, wand, tisch=False, griffe=True, vs=V_SITZ):
    """Doppelsitz: zwei Sitze auf einem Träger an der Wand, Fuß unter dem Gangsitz; tisch = Klapptisch und Netz an der Rückseite."""
    mb = MeshBuilder()
    for v in vs:
        lehne(mb, M, kl, v); SH.kissen(mb, M, kl, v)
        if tisch and kl == 2: rueckseite(mb, M, v)
    h = "holz_erste" if kl == 1 else "armlehne"; armlehne(mb, M, vs[0] - B_SITZ - .008, 1, h); armlehne(mb, M, sum(vs) / 2, 0, h); armlehne(mb, M, min(vs[1] + B_SITZ, wand - .030), 0, h); [griff(mb, M, v) for v in (vs[:1] if kl == 2 else vs[:1]) if griffe]; f = M["sitz_fuss"]
    cylinder(mb, f, (.330, vs[0] - .150, .285), (.330, wand, .285), .034, 8); [add_box(mb, f, (.250, .070, .045), (.350, v, .318)) for v in vs]; add_box(mb, f, (.180, .040, .170), (.330, wand - .018, .285)); add_box(mb, f, (.052, .036, .285), (.330, vs[0] - .020, .1425)); add_box(mb, f, (.150, .070, .012), (.330, vs[0] - .020, .006)); return seitenstoff(mb, M)


def seitenstoff(mb, M):
    """Seitenflächen der Polster mit demselben Stoffraster belegen wie die Sitzflächen (sonst wäre das Bild dort verzerrt)."""
    st = [mb.mats.index(m) for m in (M["stoff1"], M["stoff2"]) if m in mb.mats]; V = np.asarray(mb.verts, float)
    for i, f in enumerate(mb.faces):
        if mb.fmat[i] not in st: continue
        P = V[f]; n = np.cross(P[1] - P[0], P[2] - P[0]); l = np.linalg.norm(n)
        if l > 1e-12 and abs(n[1]) > .70 * l: mb.uvs[i] = [(p[0] / IB.STOFF_B, p[2] / IB.STOFF_H) for p in P]
    return mb


# ======================================================================= Tische, Klappsitze
def _halbkreis(wand, r, n=14, a=1.0): return Polygon([(r * math.cos(t) * a, wand - r * math.sin(t)) for t in np.linspace(0, math.pi, n)] + [(-r * a, wand + .025), (r * a, wand + .025)]).buffer(0)


def tisch(M, wand, z=.700):
    """Kleiner halbrunder Tisch mit Metallrand über dem halbrunden Abfallbehälter einer Sitzgruppe (Beschreibung PRO BAHN 2013)."""
    mb = MeshBuilder(); hoch = lambda h: plane_map((0, 0, h), (1, 0, 0), (0, 1, 0), (0, 0, 1)); g = _halbkreis(wand, .205); extrude_2d(mb, M["holz_tisch"], g, .018, hoch(z - .018)); r = g.difference(_halbkreis(wand, .197)).buffer(0); extrude_2d(mb, M["stange_alu"], r, .030, hoch(z - .020)); k = _halbkreis(wand, .170); extrude_2d(mb, M["abfall"], k, .235, hoch(.410)); extrude_2d(mb, M["innen_schwarz"], _halbkreis(wand, .150), .030, hoch(.640), caps=False); extrude_2d(mb, M["abfall"], _halbkreis(wand, .172), .016, hoch(.660)); add_box(mb, M["schraube"], (.070, .008, .014), (0, wand - .171, .600)); return mb


def tisch_erste(M, wand, v0=.560, z=.715, b=.400):
    """Großer Holztisch der 1. Klasse mit Aluminiumfuß und Abfallbehälter an der Wand (Foto DB, Baureihe 1442)."""
    mb = MeshBuilder(); h = b / 2; hoch = lambda q: plane_map((0, 0, q), (1, 0, 0), (0, 1, 0), (0, 0, 1)); g = bau.smooth_poly([(-h, wand + .1), (-h, v0 + .06), (-h * .72, v0), (h * .72, v0), (h, v0 + .06), (h, wand + .1)], .050, 4).intersection(box(-1, 0, 1, wand + .010)); extrude_2d(mb, M["holz_erste"], g, .026, hoch(z - .026)); cylinder(mb, M["stange_alu"], (0, v0 + .130, .0), (0, v0 + .130, z - .024), .024, 14); add_lathe(mb, M["stange_alu"], [(.024, .020), (.070, .010), (.074, 0.0)], 20, mat4(np.eye(3), (0, v0 + .130, 0)))
    k = bau.smooth_poly([(-.130, wand + .02), (-.130, wand - .175), (.130, wand - .175), (.130, wand + .02)], .030, 3); extrude_2d(mb, M["abfall"], k, .290, hoch(.330)); extrude_2d(mb, M["innen_schwarz"], k.buffer(-.012), .040, hoch(.612), caps=False); extrude_2d(mb, M["abfall"], k, .014, hoch(.645)); return mb


def tisch_spiel(M, sch, sm, wand, z=.620):
    """Spieltisch der Kindergruppe. Rückgabe: Netz; das Spielfeld legt innen442 als Schild darauf."""
    mb = MeshBuilder(); hoch = lambda q: plane_map((0, 0, q), (1, 0, 0), (0, 1, 0), (0, 0, 1)); g = bau.smooth_poly([(-.235, wand + .1), (-.235, .600), (.235, .600), (.235, wand + .1)], .070, 5).intersection(box(-1, 0, 1, wand + .010)); extrude_2d(mb, M["holz_erste"], g, .024, hoch(z - .024)); cylinder(mb, M["stange_alu"], (0, .760, .0), (0, .760, z - .022), .026, 14); add_lathe(mb, M["stange_alu"], [(.026, .020), (.080, .010), (.084, 0.0)], 20, mat4(np.eye(3), (0, .760, 0))); return mb


def klappsitz(M, b=.445):
    """Klappsitz, hochgeklappt: blaue Lehne, davor die gerundete graue Sitzschale (Foto Mehrzweckbereich). u = Abstand von der Wand, v quer."""
    mb = MeshBuilder(); st = M["stoff2"]; h = b / 2 - .004; q = [(.050, .600), (.082, .615), (.066, .930), (.050, .952), (.004, .952)]; l = 0.0
    for (a, z), (c, y) in zip(q[:-1], q[1:]): d = math.hypot(c - a, y - z); P = np.array([[a, -h, z], [a, h, z], [c, h, y], [c, -h, y]]); mb.add(P, [(0, 1, 2, 3)], st, uvs=np.array([[-h / IB.STOFF_B + .5, l], [h / IB.STOFF_B + .5, l], [h / IB.STOFF_B + .5, l + d / IB.STOFF_H], [-h / IB.STOFF_B + .5, l + d / IB.STOFF_H]]), flip_to=np.tile([y - z + .001, 0, a - c + .001], (4, 1))); l += d / IB.STOFF_H
    for s in (-1, 1): P = np.array([[a, s * h, z] for a, z in q] + [[.004, s * h, .600]]); mb.add(P, [tuple(range(len(P)))], st, uvs=P[:, [0, 2]] / [IB.STOFF_B, IB.STOFF_H], flip_to=np.tile([0, s * 1.0, 0], (len(P), 1)))
    g = bau.smooth_poly([(-h, .275), (h, .275), (h, .645), (-h, .645)], .035, 3); extrude_2d(mb, M["schale_dunkel"], g, .042, plane_map((.076, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); extrude_2d(mb, M["sitz_fuss"], g.buffer(-.012), .010, plane_map((.066, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), caps=False); add_box(mb, M["sitz_fuss"], (.070, b - .05, .050), (.036, 0, .570)); [add_box(mb, M["sitz_fuss"], (.075, .024, .280), (.036, s * (h - .030), .460)) for s in (-1, 1)]; return mb
