"""Sitze und Tische des ICE T: Doppelsitz 2. Klasse (dunkelblauer Velours, hellblaues Kopfkissen, graue Armlehnschalen), Leder-Einzel- und
-Doppelsitz 1. Klasse mit breitem Kopfteil, rote Bänke im Bordrestaurant, Tische aus Buche.  Lage und Grundmaße aus dem Sitzplan,
Höhen und Breiten aus den Innenfotos (Lehne 1,16 m über Boden, Kopfkissen 0,845 bis 1,09 m).
u = Blickrichtung ab der hintersten Stelle der Lehne, v = Abstand von der Wagenmitte, z über Fußboden."""
import math
import numpy as np
import shapely.affinity
from shapely.geometry import Polygon, box

import flaechen411          # setzt die Suchpfade
import bau
import innenbilder411 as IB
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, mat4, plane_map, tube
from sitze612 import gitter

TIEFE = 0.667                                          # Länge eines Sitzes im Plan
V2, V1D, V1E = (0.545, 1.040), (0.318, 0.978), (0.978,)          # Sitzmitten: 2. Klasse, 1. Klasse doppelt und einzeln
WAND = 1.318

#      z     halbe Breite  vorn  hinten
LEHNE = {2: [(.400, .213, .250, .160), (.470, .222, .258, .138), (.600, .225, .230, .102), (.740, .223, .196, .070), (.835, .219, .172, .050), (.850, .210, .160, .047), (.866, .224, .178, .044),
             (.950, .2285, .172, .028), (1.040, .2265, .156, .013), (1.105, .215, .134, .003), (1.142, .192, .106, .004), (1.160, .140, .068, .022)],
         1: [(.400, .232, .258, .160), (.470, .243, .266, .136), (.620, .247, .238, .096), (.760, .243, .204, .064), (.840, .238, .184, .048), (.856, .232, .172, .045), (.874, .262, .188, .042),
             (.940, .290, .186, .030), (1.030, .297, .172, .015), (1.110, .288, .150, .003), (1.165, .256, .116, .004), (1.196, .196, .072, .020)]}
KOPF_AB = 5                                            # ab dieser Reihe Kopfteil
ETA = np.array([-1, -.93, -.68, -.34, 0, .34, .68, .93, 1.0]); RUECK = np.array([.88, .45, -.45, -.88])
_f = lambda kl, k: (lambda z: float(np.interp(z, [q[0] for q in LEHNE[kl]], [q[k] for q in LEHNE[kl]])))
SITZ = np.array([(.170, .425), (.330, .436), (.500, .455), (.590, .462), (.640, .450), (.664, .418), (.655, .372), (.560, .345), (.300, .330), (.190, .345)])
_hoch = lambda z: plane_map((0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1))
_prof = lambda mb, mat, pts, b, v: extrude_2d(mb, mat, pts if hasattr(pts, "exterior") else Polygon(pts), b, plane_map((0, v - b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))


def lehne(mb, M, kl, vc):
    """Rückenlehne als Netz über Höhe und Umfang: vorn gewölbter Bezug, Naht unter dem breiteren Kopfteil, hinten Schale; 1. Klasse mit Ohren."""
    L = LEHNE[kl]; bez = M["velours"] if kl == 2 else M["leder_1"]; ko = M["velours"] if kl == 2 else M["leder_glatt"]; sch = M["sitz_ruecken_i"]; G, UV = [], []; s = 0.0; vor = None; k = len(ETA) - 1; hoch = L[KOPF_AB][0] - L[0][0]
    for j, (z, w, f, r) in enumerate(L):
        y = ETA * w; t = (1 - np.abs(ETA) ** 5) ** .2; m = r + .50 * (f - r); wa = (.016 * np.clip((np.abs(ETA) - .30) / .5, 0, 1) if j < KOPF_AB else (.034 if kl == 1 else .010) * np.clip((np.abs(ETA) - .45) / .5, 0, 1) ** 1.5) * (np.abs(ETA) < .99); u = m + (f - m) * t + wa; yb = RUECK * w; ub = r + (m - r) * np.array([.42, 0, 0, .42])
        s += 0 if vor is None else math.hypot(f - vor[0], z - vor[1]); vor = (f, z); P = np.column_stack([np.concatenate([u, ub]), vc + np.concatenate([y, yb]), np.full(len(ETA) + 4, z)]); G.append(np.vstack([P, P[:1]]))
        UV.append(np.column_stack([(G[-1][:, 1] - vc) / IB.VELOURS, np.full(len(G[-1]), s / IB.VELOURS)]) if kl == 2 else np.column_stack([.25 + .235 * (G[-1][:, 1] - vc) / .25, np.full(len(G[-1]), .02 + .96 * min(1.0, (z - L[0][0]) / hoch))]))
    G, uv = np.array(G), np.array(UV); gitter(mb, G, None, {bez: uv, ko: uv, sch: uv}, (False, True), wahl=lambda i, j: sch if j >= k else ko if i >= KOPF_AB else bez)
    D = G[-1][:-1]; mb.add(np.vstack([D, D.mean(0) + [0, 0, .004]]), [(i, (i + 1) % len(D), len(D)) for i in range(len(D))], ko, uvs=np.vstack([uv[-1][:-1], uv[-1][:-1].mean(0)]), flip_to=np.tile([0, 0, 1.0], (len(D) + 1, 1)))


def kissen(mb, M, kl, vc):
    """Kopfkissen: gewölbtes, seitlich gerundetes Polster vor dem Kopfteil mit eingenähtem ICE-Schriftzug."""
    b, z0, z1, mat = (.217, .842, 1.082, M["kissen_2"]) if kl == 2 else (.268, .868, 1.118, M["kissen_1"]); F = _f(kl, 2); n = 22; t = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t); p = 2 / 3.0; ex, ez = np.sign(c) * np.abs(c) ** p, np.sign(s) * np.abs(s) ** p; P, N, UV = [], [], []; zm, h = (z0 + z1) / 2, (z1 - z0) / 2
    for r, d in ((0.0, .032), (.62, .028), (.90, .018), (1.0, -.012)):
        x, z = ex * r, ez * r; v = x * b * (1 - .10 * np.clip(-z, 0, 1)); q = zm + z * h; ohr = (.034 if kl == 1 else .010) * np.clip((np.abs(v) / (.29 if kl == 1 else .226) - .45) / .5, 0, 1) ** 1.5; u = np.array([F(a) for a in q]) + d + ohr
        if r == 0: v, q, u, x, z = v[:1], q[:1], u[:1], x[:1], z[:1]
        P.append(np.column_stack([u, vc + v, q])); UV.append(np.column_stack([.5 + .5 * x, .5 + .5 * z]))
    V = np.vstack(P); uv = np.vstack(UV); a = lambda k, i: 0 if k == 0 else 1 + (k - 1) * n + i % n; FA = [(0, a(1, i), a(1, i + 1)) for i in range(n)] + [(a(k, i), a(k + 1, i), a(k + 1, i + 1), a(k, i + 1)) for k in (1, 2) for i in range(n)]
    N = V - [F(zm) - .09, vc, zm]; N[:, 0] *= 2.2; N /= np.linalg.norm(N, axis=1, keepdims=True); mb.add(V, FA, mat, normals=N, uvs=uv, flip_to=N)


def polster(mb, M, kl, vc):
    """Sitzkissen mit runder Vorderkante auf grauer Unterschale."""
    b = .226 if kl == 2 else .248; bez = M["velours"] if kl == 2 else M["leder_1"]; un = M["sitz_schale"] if kl == 2 else M["sitz_ruecken_i"]; P = np.vstack([SITZ, SITZ[:1]]); c = SITZ.mean(0); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); vs = (-b, -b + .020, 0, b - .020, b); G = []
    for v, e, h in zip(vs, (.92, 1, 1, 1, .92), (0, .004, -.006, .004, 0)): Q = c + (P - c) * [1 - (1 - e) * .35, e]; Q[:4, 1] += h; Q[-1] = Q[0]; G.append(np.column_stack([Q[:, 0], np.full(len(P), vc + v), Q[:, 1]]))
    G = np.array(G); uv = np.stack([np.tile(np.array(vs)[:, None], (1, len(P))), np.tile(s[None], (5, 1))], -1) / IB.VELOURS if kl == 2 else np.stack([np.tile(.75 + .235 * np.array(vs)[:, None] / .25, (1, len(P))), np.tile(np.clip(1 - s / .62, 0, 1)[None], (5, 1))], -1); gitter(mb, G, None, {bez: uv, un: uv}, (False, True), wahl=lambda i, j: bez if j < 6 else un)
    for k, w in ((0, -1.0), (-1, 1.0)): R = G[k][:-1]; n = len(R); V = np.vstack([R, R.mean(0)]); mb.add(V, [(i, (i + 1) % n, n) for i in range(n)], M["velours"] if kl == 2 else M["leder_glatt"], uvs=V[:, [0, 2]] / IB.VELOURS, flip_to=np.tile([0, w, 0], (n + 1, 1)))


ARM2 = [(.150, .300), (.500, .290), (.575, .318), (.592, .372), (.560, .418), (.440, .432), (.372, .470), (.362, .530), (.402, .580), (.520, .604), (.548, .626), (.530, .648), (.205, .652), (.160, .618), (.146, .470)]


def armlehne(mb, M, kl, v, art):
    """2. Klasse: graue Kunststoffschale in C-Form, dunkles Polster; 1. Klasse: dickes Lederpolster. art: 'gang', 'mitte' oder 'wand'."""
    if kl == 2:
        if art == "gang": _prof(mb, M["sitz_schale"], bau.smooth_poly(ARM2, .016, 2), .030, v)
        else: _prof(mb, M["sitz_schale"], [(.120, .560), (.150, .640), (.500, .646), (.530, .626), (.500, .604), (.240, .596), (.190, .520), (.140, .520)], .030, v)
        _prof(mb, M["armpolster"], bau.smooth_poly([(.200, .646), (.545, .640), (.562, .656), (.550, .684), (.215, .694)], .012, 2), .046, v)
    else:
        _prof(mb, M["armpolster_1"], bau.smooth_poly([(.170, .590), (.560, .574), (.612, .596), (.618, .634), (.590, .660), (.185, .676)], .024, 3), .066, v); _prof(mb, M["sitz_ruecken_i"], [(.140, .330), (.300, .330), (.330, .600), (.170, .600)] if art == "mitte" else [(.140, .330), (.520, .330), (.545, .380), (.360, .430), (.345, .600), (.170, .600)], .034, v)


def rueckseite(mb, M, kl, vc):
    """Hochgeklappter grauer Tisch mit Riegel und Zeitungsnetz an der Rückenschale."""
    R = _f(kl, 3); q = lambda z, d: np.array([R(z) - d, vc, z]); b = .172 if kl == 2 else .185
    for z0, z1, d, mat, w in ((.608, .838, .016, "klapptisch", b), (.415, .585, .010, "netz_i", b)):
        a, c = q(z0, 0), q(z1, 0); e = (c - a) / np.linalg.norm(c - a); n = np.array([-e[2], 0, e[0]]); m = (a + c) / 2 + n * d / 2; add_box(mb, M[mat], (2 * w, np.linalg.norm(c - a), d), m, r=.0, rot=np.column_stack([[0, 1.0, 0], e, n]))
    add_box(mb, M["sitz_schale"], (.022, .034, .020), q(.850, .010))


def gestell(mb, M, vs, side=1, wand=WAND):
    """Quertraverse von der Wand, ein Fuß nahe am Gang."""
    a = min(vs); f = M["sitz_fuss"]; add_box(mb, f, (.090, wand - a + .10, .050), (.400, side * (wand + a - .10) / 2, .300)); add_box(mb, f, (.060, .040, .278), (.400, side * (a + .02), .139)); add_box(mb, f, (.230, .070, .016), (.400, side * (a + .02), .008))


def gruppe(M, kl, vs, side=1, ruecken=True, wand=WAND):
    """Sitze nebeneinander auf gemeinsamem Gestell; side = Wagenseite (nicht gespiegelt, damit der Schriftzug lesbar bleibt)."""
    mb = MeshBuilder(); b = .2475 if kl == 2 else .330
    for v in vs:
        lehne(mb, M, kl, side * v); polster(mb, M, kl, side * v); kissen(mb, M, kl, side * v)
        if ruecken: rueckseite(mb, M, kl, side * v)
    armlehne(mb, M, kl, side * (min(vs) - b + (.004 if kl == 2 else .035)), "gang"); [armlehne(mb, M, kl, side * (p + q) / 2, "mitte") for p, q in zip(vs, vs[1:])]; armlehne(mb, M, kl, side * (max(vs) + b - (.012 if kl == 2 else .040)), "wand"); gestell(mb, M, vs, side, wand); return mb


# ======================================================================= Bordrestaurant
def bank(M, v0, v1):
    """Rote Sitzbank mit hoher Lehne, blaugrauer Sockel mit Klappe; v0 am Gang, v1 an der Wand; u ab Lehnenrückseite, Tiefe 0,563 m."""
    mb = MeshBuilder(); L = M["leder_rot"]; b = v1 - v0; m = (v0 + v1) / 2; lehne_ = bau.smooth_poly([(.030, .370), (.165, .370), (.150, .600), (.118, .930), (.092, .968), (.030, .968), (.006, .930), (.004, .400)], .022, 3); sitz = bau.smooth_poly([(.120, .345), (.555, .345), (.563, .400), (.545, .458), (.160, .444)], .024, 3)
    for g, (e0, e1) in ((lehne_, (.0, .0)), (sitz, (0.0, 0.0))): extrude_2d(mb, L, g, b, plane_map((0, v0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    if b > .9: [add_box(mb, M["leder_naht"], s, c, rot=r) for s, c, r in (((.003, .005, .480), (.1375, m, .700), bau.rot_y(-.098)), ((.385, .005, .003), (.352, m, .4530), bau.rot_y(-.036)))]
    add_box(mb, M["buche"], (.018, b - .02, .930), (-.010, m, .480)); add_box(mb, M["sockel_blau"], (.400, b - .060, .345), (.225, m + .020, .1725)); add_box(mb, M["schwarz_i"], (.030, .004, .012), (.300, v0 + .0485, .255)); return mb


def tisch_restaurant(M, v0, v1, l=.737):
    """Buchentisch mit heller Kante und verchromtem Fuß; Gangseite gerundet."""
    mb = MeshBuilder(); z = .735; h = l / 2; g = bau.smooth_poly([(-h, v1 + .1), (-h, v0 + .055), (-h + .055, v0), (h - .055, v0), (h, v0 + .055), (h, v1 + .1)], .060, 4).intersection(box(-1, -9, 1, v1)); platte(mb, M, g, z, "buche_platte", "buche_kante"); v = v0 + (v1 - v0) * .42
    cylinder(mb, M["ablage_rohr"], (0, v, 0), (0, v, z - .025), .030, 14, caps=False); add_lathe(mb, M["ablage_rohr"], [(.030, .024), (.115, .012), (.125, 0.0)], 20, mat4(np.eye(3), (0, v, 0))); add_box(mb, M["sitz_fuss"], (.34, .06, .020), (0, v, z - .036)); return mb


def platte(mb, M, g, z, oben, kante, d=.026, rand=.010):
    """Tischplatte: Furnier oben (Maserung quer zum Wagen), helle Kante, Unterseite dunkel."""
    P, T = bau.triangulate_2d(g.buffer(-rand)); up = np.tile([0, 0, 1.0], (len(P), 1)); mb.add(np.column_stack([P, np.full(len(P), z)]), T.tolist(), M[oben], normals=up, uvs=P / IB.HOLZ, flip_to=up); r = g.difference(g.buffer(-rand)); P, T = bau.triangulate_2d(r); up = np.tile([0, 0, 1.0], (len(P), 1)); mb.add(np.column_stack([P, np.full(len(P), z)]), T.tolist(), M[kante], normals=up, flip_to=up)
    extrude_2d(mb, M[kante], g, d, _hoch(z - d), caps=False); P, T = bau.triangulate_2d(g); mb.add(np.column_stack([P, np.full(len(P), z - d)]), T.tolist(), M["dunkel_i"], flip_to=np.tile([0, 0, -1.0], (len(P), 1)))


def lampe(mb, M, x, y, z):
    """Weiße, flammenförmige Tischlampe am Fenster."""
    add_lathe(mb, M["licht_restaurant"], [(.036, .012), (.046, .045), (.049, .085), (.044, .130), (.031, .170), (.014, .198), (0.0, .208)], 14, mat4(np.eye(3), (x, y, z))); add_lathe(mb, M["ablage_rohr"], [(.0, .014), (.040, .014), (.044, .008), (.044, 0.0)], 14, mat4(np.eye(3), (x, y, z)))


def menage(mb, M, x, y, z):
    """Salz und Pfeffer im Halter."""
    for d, f in ((-.021, "papier"), (.021, "dunkel_i")): cylinder(mb, M[f], (x + d, y, z), (x + d, y, z + .052), .015, 10); cylinder(mb, M["ablage_rohr"], (x + d, y, z + .052), (x + d, y, z + .070), .0155, 10)
    add_box(mb, M["ablage_rohr"], (.092, .040, .004), (x, y, z + .002))


# ======================================================================= Tische im Fahrgastraum
def tisch_2(M, v0=.260, v1=1.312, l=.490):
    """Großer Tisch der Vierergruppe: zum Gang bogenförmig, an der Wand grauer Halbmond, ein Fuß (Fotos 2. Klasse)."""
    mb = MeshBuilder(); h = l / 2; z = .730; t = np.linspace(-1, 1, 11); bogen = [(h * a, v0 + .115 * a * a) for a in t]; g = Polygon(bogen + [(h, v1), (-h, v1)]); mond = Polygon([(h * a, v1) for a in t[::-1]] + [(h * a, v1 - .030 - .085 * (1 - a * a)) for a in t]).buffer(0); platte(mb, M, g.difference(mond), z, "buche_tisch", "buche_kante", rand=.007)
    extrude_2d(mb, M["tisch_grau"], mond, .030, _hoch(z - .027)); v = v0 + .47; f = M["dunkel_i"]; extrude_2d(mb, f, Polygon([(-.030, v - .045), (.030, v - .045), (.030, v + .045), (-.030, v + .045)]), z - .030, _hoch(0)); add_box(mb, f, (.30, .11, .018), (0, v, .009)); add_box(mb, f, (.05, v1 - v + .02, .040), (0, (v1 + v) / 2, z - .046)); return mb


def tisch_1(M, v0, v1, l=.630):
    """Klapptisch der 1. Klasse: zwei Buchenplatten mit Metallscharnieren auf Wandkonsole (Foto Abteil)."""
    mb = MeshBuilder(); z = .725; h = l / 2; g = bau.smooth_poly([(-h, v1 + .1), (-h, v0), (h, v0), (h, v1 + .1)], .028, 3).intersection(box(-1, -9, 1, v1 - .055)); fuge = box(-.0016, -9, .0016, 9)
    for q in bau.as_polys(g.difference(fuge)): platte(mb, M, q, z, "buche_tisch", "buche_kante", .030, .005)
    for v in (v0 + .030, v1 - .110): add_box(mb, M["schwarz_i"], (.060, .040, .006), (0, v, z + .001)); add_box(mb, M["stahl_matt"], (.040, .030, .005), (0, v, z + .003))
    add_box(mb, M["stahl_matt"], (l * .92, .055, .050), (0, v1 - .028, z - .022), r=.008, seg=1); [cylinder(mb, M["stahl_matt"], (s * (l * .46 + .012), v1 - .028, z - .045), (s * (l * .46 - .01), v1 - .028, z - .045), .020, 10) for s in (-1, 1)]; v = v0 + (v1 - v0) * .45
    if v1 - v0 > .8: extrude_2d(mb, M["dunkel_i"], box(-.024, v - .050, .024, v + .050), z - .030, _hoch(0)); add_box(mb, M["dunkel_i"], (.26, .12, .016), (0, v, .008))
    else: add_box(mb, M["dunkel_i"], (.050, v1 - v0 - .08, .050), (0, (v0 + v1) / 2 + .02, z - .055))
    return mb


def regal(M, l, t, h=1.98, boeden=(.10, .74, 1.38), r=.015):
    """Gepäckregal: Rahmen aus Edelstahlrohr, Blechböden mit Reling; l längs (x), t quer (v ab 0 = Gangseite)."""
    mb = MeshBuilder(); E = M["ablage_rohr"]; n = max(2, int(round(l / .95)) + 1)
    for x in np.linspace(-l / 2 + r, l / 2 - r, n): tube(mb, E, bau.fillet_path([(x, r, 0), (x, r, h), (x, t - r, h), (x, t - r, 0)], .07, 3), r, 8)
    for z in boeden + (h - .02,):
        cylinder(mb, E, (-l / 2 + r, r, z), (l / 2 - r, r, z), .011, 8, caps=False)
        if z < h - .1: add_box(mb, M["grau_i"], (l - .03, t - .03, .018), (0, t / 2, z - .014)); cylinder(mb, E, (-l / 2 + r, r, z + .11), (l / 2 - r, r, z + .11), .008, 6, caps=False)
    return mb


def hocker(M, art="fahrer"):
    """Fahrersitz mit hoher Lehne, Kopfstütze und Armlehnen auf gefederter Säule."""
    mb = MeshBuilder(); S = M["fahrersitz"]; e = lambda g, b, m, r=.03: extrude_2d(mb, m, g, b, plane_map((0, -b / 2, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)))
    e(bau.smooth_poly([(.060, .460), (.520, .455), (.560, .490), (.545, .560), (.480, .578), (.150, .560), (.060, .540)], .035, 3), .480, S); e(bau.smooth_poly([(.060, .560), (.170, .550), (.120, .900), (.050, 1.160), (-.030, 1.165), (-.050, 1.120), (-.010, .800)], .032, 3), .440, S); e(bau.smooth_poly([(.040, 1.190), (.070, 1.210), (.040, 1.400), (-.040, 1.415), (-.066, 1.390), (-.050, 1.210)], .026, 3), .290, S); add_box(mb, M["dunkel_i"], (.020, .120, .100), (-.030, 0, 1.180)); add_box(mb, M["dunkel_i"], (.420, .440, .050), (.290, 0, .440), r=.012, seg=1)
    for s in (1, -1): _prof(mb, M["armpolster_1"], bau.smooth_poly([(.060, .740), (.400, .740), (.430, .765), (.400, .792), (.070, .796)], .014, 2), .060, s * .290); add_box(mb, M["dunkel_i"], (.040, .030, .250), (.080, s * .262, .660))
    add_lathe(mb, M["dunkel_i"], [(.070, .420), (.070, .200), (.090, .180), (.160, .050), (.230, .035), (.240, 0.0)], 20, mat4(np.eye(3), (.290, 0, 0))); [add_lathe(mb, M["schwarz_i"], [(.095 - .012 * (i % 2), .395 - .022 * i), (.095 - .012 * ((i + 1) % 2), .373 - .022 * i)], 20, mat4(np.eye(3), (.290, 0, 0))) for i in range(8)]; return mb


def dreiecke(mb): return sum(len(f) - 2 for f in mb.faces)


if __name__ == "__main__":
    class _M(dict):
        def __missing__(self, k): return k
    m = _M(); T = dict(doppel2=gruppe(m, 2, V2), doppel1=gruppe(m, 1, V1D), einzel1=gruppe(m, 1, V1E), bank_breit=bank(m, .04, 1.32), bank_schmal=bank(m, .674, 1.316), tisch_rest=tisch_restaurant(m, .04, 1.275), tisch2=tisch_2(m), tisch1=tisch_1(m, .05, 1.31), regal=regal(m, 1.05, .61), fahrer=hocker(m)); l = MeshBuilder(); lampe(l, m, 0, 0, 0); T["lampe"] = l
    for k, v in T.items(): print(f"{k:12s}{dreiecke(v):6d}")
