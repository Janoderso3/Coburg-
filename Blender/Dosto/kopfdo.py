"""Kopf des Steuerwagens DBpbzfa 766.0: Haut mit Farbzonen, Anzeige-, Scheiben- und Lampenfeld, Führerstandsfenster, Pufferkästen,
Zugvorrichtung, Bremsschläuche, Bugschürze mit Räumer und Scheibenwischer. Umrisse in massedo.py, Flächen in flaechendo.py."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechendo as FL
import bau
import massedo as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, rot_y, rrect_c, tube
from basis_gw import laengs, quader, rohr
from flaechendo import laibung
from wagen import region
import ende_gw as EN
import kupplung193 as KU

KV, KEIN = FL.KopfVorn(), np.array([])
def sp(p): p = [tuple(q) for q in p]; return Polygon(p + [(-a, b) for a, b in p[::-1] if a > 1e-9]).buffer(0)          # halber Umriss in der Frontansicht gespiegelt


EINHEIT = sp(MA.SCHEIBE + MA.TRAEGER)
GRAU = sp(MA.GRAU[:1] + [tuple(q) for q in FL.glatt(MA.GRAU[1:], 4)] + [(0.0, MA.GRAU[-1][1])])
GRAU_S = Polygon([tuple(q) for q in FL.glatt([(12.432, 3.829)] + MA.GRAU_O, 4)[4:]] + [(MA.X_K - .1, MA.GRAU_O[-1][1]), (MA.X_K - .1, 5.0), (14.0, 5.0), (14.0, MA.GRAU_O[0][1])])
_s = sp(MA.SCHEIBE + [(0.0, 2.180)]); RAND = .030
G_ANZEIGE = _s.buffer(-RAND, join_style=2).intersection(box(-2, MA.TEILER[1], 2, 5))
G_FRONT = _s.buffer(-RAND, join_style=2).intersection(box(-2, 2.212, 2, MA.TEILER[0])).difference(unary_union([box(s * .560 if s > 0 else -2, 2.0, 2 if s > 0 else -.560, 2.292) for s in (1, -1)]))
TRAEGER = sp(MA.TRAEGER).buffer(-.004)
FEN = Polygon(MA.FENSTER_FST + [(MA.FENSTER_FST[0][0], MA.Z_FENSTER_FST)])
_t0, _t1 = MA.TEILUNG_FST
FEN_V, FEN_H = FEN.buffer(-.046, join_style=2).intersection(box(_t1, 0, 14, 5)), FEN.buffer(-.046, join_style=2).intersection(box(FEN.bounds[0] + .082, 0, _t0, 5))
FUGE = [q for q in MA.FUGE_ST if q[1] > .99] + [(12.385, .972)]
HINTEN = Polygon([(MA.X_K - .2, 5.0), (MA.X_FUGE_ST, 5.0), (MA.X_FUGE_ST, 3.122)] + FUGE + [(MA.X_K - .2, .972)])
MULDE = sp([(MA.MULDE[0], 1.10), (MA.MULDE[0], MA.Z_SPALT), (MA.MULDE[0] - .045, MA.MULDE[1]), (0.0, MA.MULDE[1])])
OFFEN = unary_union([box(-.640, .4825, .640, MA.Z_SPALT + .008), box(-.950, .4825, .950, .862), MULDE])
DOSE = Polygon([(12.080, .888), (12.255, .884), (12.365, .665), (12.190, .690)])
DLAMPE = sp(MA.DACHLAMPE + [(.078, 3.748), (0.0, 3.744)])


# ======================================================================= Haut
def haut():
    """Kopfnetz mit allen Farb- und Glaszonen."""
    H = FL.kopfnetz(.25); vorn = lambda P, N: (N[:, 0] > 0) & (P[:, 0] > 12.0); alle = lambda P, N: np.abs(P[:, 1]) > -1; seite = lambda P, N: np.abs(P[:, 1]) > .55; ne = ["lack"]
    # Kasten hinter der Fuge, offene Bereiche
    H.zone((0, 2), HINTEN, "kasten", alle); H.zone((0, 2), LineString([(MA.X_FUGE_ST, 5.0), (MA.X_FUGE_ST, 3.122)] + FUGE).buffer(.0060, cap_style=2, join_style=1), "fuge", alle)
    H.zone((0, 2), Polygon([(MA.X_K - .1, 0), (12.215, 0), (12.170, .330), (11.905, .930), (11.905, .972), (MA.X_K - .1, .972)]), "weg", alle)
    # Kopfmodul: Spalt, Band, Schürze, Räumer
    z = MA.Z_SPALT; quer = lambda P, N: np.abs(N[:, 0]) > .9 * np.abs(N[:, 1]); laengs_ = lambda P, N: np.abs(N[:, 0]) <= .9 * np.abs(N[:, 1])
    for a, b, n in ((z - .010, z + .008, "spalt"), (z - .026, z - .010, "lack_u"), (MA.Z_BAND_K, z - .026, "band"), (.4825, MA.Z_BAND_K, "schuerze"), (.4770, .4825, "fuge_u"), (0, .4770, "raeumer")): H.zone((1, 2), box(-2, a, 2, b), n, quer, ne); H.zone((0, 2), box(11, a, 14, b), n, laengs_, ne)
    H.zone((0, 2), box(11, .9, 14, MA.BAND[1]), "band_h", alle, ["kasten"]); H.zone((0, 2), box(11, 1.101, 14, 1.105), "fuge_g", alle, ["band_h"]); H.zone((0, 2), DOSE, "dose", seite, ["schuerze", "band"])
    H.zone((1, 2), unary_union([box(s * .455 - .003, .2, s * .455 + .003, .477) for s in (1, -1)] + [box(s * .930 - .003, .2, s * .930 + .003, .477) for s in (1, -1)]), "fuge_u", vorn, ["raeumer"])
    # Bugöffnung über der Zugvorrichtung
    H.zone((1, 2), OFFEN, "weg", vorn)
    # Grau um das Scheibenfeld und auf dem Dach
    H.zone((1, 2), GRAU, "grau", vorn, ne); H.zone((0, 2), GRAU_S, "grau", alle, ["lack", "kasten"])
    # Scheibenfeld
    H.zone((1, 2), EINHEIT.buffer(.007, join_style=1), "fuge_e", vorn, ["grau"]); H.zone((1, 2), EINHEIT, "rand", vorn, ["fuge_e"]); H.zone((1, 2), G_ANZEIGE, "g_anzeige", vorn, ["rand"]); H.zone((1, 2), G_FRONT, "g_front", vorn, ["rand"]); H.zone((1, 2), box(-1, 2.171, 1, 2.181), "leiste", vorn, ["rand"]); H.zone((1, 2), TRAEGER, "traeger", vorn, ["rand"])
    f = unary_union([LineString([(s * a, b) for a, b in MA.TRAEGER_FUGE]).buffer(.0022, cap_style=2) for s in (1, -1)]); H.zone((1, 2), f, "fuge_t", vorn, ["traeger"]); H.zone((1, 2), unary_union([Point(s * y, z).buffer(r, 16) for y, z, r in MA.LAMPEN for s in (1, -1)]), "weg", vorn, ["traeger"])
    # Dachlampe
    H.zone((1, 2), DLAMPE.buffer(.006), "fuge_e", vorn, ["grau"]); H.zone((1, 2), DLAMPE, "d_rand", vorn, ["fuge_e"]); H.zone((1, 2), DLAMPE.buffer(-.014), "d_glas", vorn, ["d_rand"])
    # Seitenfenster
    for g, n, nur in ((FEN.buffer(.006, join_style=2), "fuge_f", None), (FEN, "rand", ["fuge_f"]), (FEN_V, "g_seite", ["rand"]), (FEN_H, "g_seite", ["rand"])): H.zone((0, 2), g, n, seite, nur or ["lack", "kasten", "fuge"])
    return H


def zonen(M): return {"lack": M["lack"], "kasten": M["lack"], "lack_u": M["lack"], "grau": M["dach"], "band": M["band"], "band_h": M["band"], "schuerze": M["schuerze"], "raeumer": M["schuerze"], "rand": M["rahmen_schwarz"], "leiste": M["streifen"], "traeger": M["traeger"], "d_rand": M["glas_leuchte_grau"]}


def innenflaeche(H, namen, tief):
    """Rückseite der genannten Zonen, um tief nach innen versetzt."""
    V, T, z = np.asarray(H.V), np.asarray(H.T), np.array(H.z); t = T[np.isin(z, namen)]; u, inv = np.unique(t, return_inverse=True); N = FL.kopf_normale(V[u]); return V[u] - N * tief, inv.reshape(-1, 3).tolist(), -N


def baue_haut(mbs, M, H):
    mb, gl = mbs["kasten"], mbs["glas"]; n = FL.kopf_normale; H.bauen(mb, zonen(M), n); H.bauen(mb, {"fuge": M["fuge"], "spalt": M["fuge"], "fuge_u": M["fuge"], "fuge_e": M["fuge"], "fuge_f": M["fuge"], "fuge_t": M["fuge_grau"], "fuge_g": M["fuge_grau"]}, n, off=-.004); H.bauen(gl, {"g_front": M["glas_front"], "g_anzeige": M["glas_front"], "g_seite": M["glas"], "d_glas": M["glas_leuchte"]}, n)
    P, F, N = innenflaeche(H, ["schuerze", "raeumer", "band", "fuge_u", "lack_u", "spalt"], .012); mb.add(P, F, M["trog_dunkel"], normals=N, flip_to=N)
    for g in (G_FRONT, G_ANZEIGE): laibung(mb, KV, g, .040, M["rahmen_schwarz"], step=.10)
    for s in (1, -1): [laibung(mb, FL.KopfSeite(s), g, .045, M["rahmen_schwarz"], step=.10) for g in (FEN_V, FEN_H)]


# ======================================================================= Lampen
def _pn(y, z, off=0.0): p = KV.place(np.array([float(y)]), np.array([float(z)]), off)[0]; return p, KV.normal(np.array([float(y)]), np.array([float(z)]))[0]


def lampen(mbs, M):
    """Lampenträger: außen Spitzen-/Schlusslicht, innen Fernlicht, oben drittes Spitzenlicht; Schrauben, Lampenglas."""
    mb, gl = mbs["kasten"], mbs["glas"]
    for s in (1, -1):
        for i, (y, z, r) in enumerate(MA.LAMPEN):
            p, n = _pn(s * y, z); x = np.array([1.0, 0, 0]); n = .35 * n + .65 * x; n /= np.linalg.norm(n); T = mat4(frame_from_axis(n), p); g = Point(s * y, z).buffer(r, 16); laibung(mb, KV, g, .050, M["rahmen_schwarz"], step=.05); add_lathe(mb, M["reflektor"], [(.018, -.074), (.034, -.068), (.052, -.052), (.066, -.030), (.074, -.008)], 28, T); add_lathe(mb, M["rahmen_schwarz"], [(.074, -.008), (.0785, -.004), (.0800, .000)], 28, T)
            if i == 0: add_lathe(mbs["licht"], M["licht_spitze_h"], [(0.0, -.060), (.024, -.0605), (.0335, -.066)], 20, T); add_lathe(mbs["licht"], M["licht_schluss_h"], [(.0365, -.0635), (.0500, -.0525), (.0510, -.0525)], 24, T); add_lathe(mb, M["rahmen_schwarz"], [(.0332, -.066), (.0350, -.0605), (.0368, -.0635)], 24, T)
            else: add_lathe(mbs["licht"], M["licht_fern_h"], [(0.0, -.058), (.020, -.0585), (.030, -.068)], 20, T)
            region(gl, KV, Point(s * y, z).buffer(r - .001, 16), M["glas_leuchte"], KEIN, KEIN, off=-.002)
        for y, z in ((.690, 2.150), (.500, 2.150), (.290, 2.150), (.728, 2.030), (.262, 2.000), (.660, 1.862), (.480, 1.836), (.262, 1.826)): p, n = _pn(s * y, z); add_lathe(mb, M["schraube"], [(0.0, .0035), (.0075, .0030), (.0095, 0.0)], 10, mat4(frame_from_axis(n), p))
    p, n = _pn(0.0, MA.DACHLAMPE_M[0], -.022); k = np.array([1.0, 0, .18]); k /= np.linalg.norm(k); T = mat4(frame_from_axis(k), p); add_lathe(mb, M["reflektor"], [(.018, -.070), (.036, -.064), (.054, -.046), (.066, -.022), (.070, -.004)], 26, T); add_lathe(mbs["licht"], M["licht_spitze_h"], [(0.0, -.054), (.022, -.0545), (.032, -.060)], 20, T); g = DLAMPE.buffer(-.014); laibung(mb, KV, g, .120, M["glas_leuchte_grau"], step=.06); region(mb, KV, g.difference(Point(0, MA.DACHLAMPE_M[0]).buffer(.050, 12)), M["dach"], KEIN, np.array([3.80, 3.85, 3.90, 3.95]), off=-.075)


def anzeigekasten(mb, M):
    """Dunkles Gehäuse um die Zugzielanzeige hinter der Scheibe."""
    laibung(mb, KV, G_ANZEIGE, .075, M["rahmen_schwarz"], step=.10); region(mb, KV, G_ANZEIGE, M["anzeige_grund"], KEIN, KEIN, off=-.074)


# ======================================================================= Pufferkasten
def _rechteck(y0, y1, z0, z1, r, n=6):
    g = bau.rrect(y0, z0, y1, z1, r, n); return np.asarray(g.exterior.coords)[:-1]


def pufferkasten(mb, M, s):
    """Stromlinienförmige Verkleidung mit trapezförmigem Pufferteller."""
    m = M["pufferkasten"]; Q = []
    for x, y0, y1, z0, z1, r in ((12.560, .800, 1.120, .880, 1.150, .05), (12.800, .720, 1.215, .830, 1.200, .06), (13.050, .680, 1.232, .812, 1.216, .07), (13.400, .672, 1.226, .812, 1.214, .07), (13.590, .690, 1.206, .826, 1.202, .07), (13.622, .712, 1.184, .846, 1.182, .06)): c = _rechteck(y0, y1, z0, z1, r); Q.append(np.column_stack([np.full(len(c), x), s * c[:, 0], c[:, 1]]))
    n = len(Q[0]); V = np.concatenate(Q); C = np.concatenate([np.tile(q.mean(0), (n, 1)) for q in Q]); W = V - C; W[:, 0] = 0; W[-n:, 0] = .12; mb.add(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(Q) - 1) for j in range(n)], m, flip_to=W); mb.add(Q[-1], [tuple(range(n))], m, flip_to=np.tile([1.0, 0, 0], (n, 1)))
    y, z = s * MA.PUFFER_ST[0], MA.PUFFER_ST[1]; T = mat4(rot_y(math.pi / 2), (13.600, y, z)); add_lathe(mb, M["puffer"], [(.150, 0.0), (.146, .030), (.120, .040), (.118, .220)], 28, T)
    t = Polygon([(.705, 1.196), (1.176, 1.196), (1.186, .846), (.602, .836)]).buffer(-.045).buffer(.045, quad_segs=5); t = t if s > 0 else affinity.scale(t, -1, 1, origin=(0, 0)); f = lambda d: t.buffer(-d); laengs(mb, M["puffer"], t, MA.X_PUFFER_ST - .040, MA.X_PUFFER_ST - .006); laengs(mb, M["pufferteller"], f(.006), MA.X_PUFFER_ST - .006, MA.X_PUFFER_ST)
    quader(mb, M["fuge"], (13.20, 13.28), tuple(sorted((s * .90, s * 1.00))), (1.2135, 1.2165))


# ======================================================================= Zugvorrichtung und Bug innen
def laibung_ab(mb, surf, geom, tiefe, mat, z0, step=.10):
    """Wie laibung, aber ohne die Wände unterhalb von z0 (dort ist die Öffnung frei)."""
    q = MeshBuilder(); laibung(q, surf, geom, tiefe, mat, step=step); V = np.array(q.verts); mb.add(V, [f for f in q.faces if V[f][:, 2].max() > z0 and V[f][:, 2].min() > z0 - .015], mat)


def bug(mb, M):
    """Dunkler Raum hinter der Bugöffnung, Zughaken mit hängender Kupplung, Schläuche, Räumer."""
    D, G = M["trog_dunkel"], M["unterflur"]; xp = MA.X_PUFFER_ST; quader(mb, D, (12.560, 12.600), (-1.10, 1.10), (.25, 1.30)); quader(mb, D, (12.60, 13.36), (-.70, .70), (1.268, 1.280)); quader(mb, D, (12.600, 13.05), (-1.10, 1.10), (.470, .480)); quader(mb, M["pufferkasten"], (13.150, 13.170), (-.700, .700), (.930, 1.270))
    laibung_ab(mb, KV, MULDE.union(box(-.640, 1.0, .640, MA.Z_SPALT + .008)), .10, M["lack_innen"], 1.02); quader(mb, G, (12.60, 13.20), (-.170, .170), (.930, 1.190), r=.012); quader(mb, G, (13.20, 13.235), (-.260, .260), (.900, 1.215), r=.006); [quader(mb, G, (12.60, 13.18), tuple(sorted((s * .560, s * .640))), (.560, 1.200)) for s in (1, -1)]; quader(mb, D, (13.10, 13.16), (-.62, .62), (.700, .860), r=.01)
    KU.zughaken(mb, M, xp); x = xp - KU.HAKEN_R; quader(mb, M["kupplung"], (13.20, x - .100), (-.032, .032), (1.012, 1.096)); EN.kupplung_haengend(mb, M, xp); quader(mb, M["weiss"], (13.236, 13.240), (-.245, -.195), (1.060, 1.170))
    for y, f in ((.330, "rot"), (.445, "gelb"), (-.330, "rot"), (-.445, "gelb")):
        s = 1 if y > 0 else -1; p = np.array([13.110, y, 1.010]); KU.absperrhahn(mb, M, p, f, s=s); cylinder(mb, G, p - [.120, 0, 0], p - [.050, 0, 0], .022, 12); q = p + [.034, 0, -.098]; KU.schlauch(mb, M, [q, q + [.130, s * .010, -.090], q + [.235, s * .030, -.270], q + [.180, s * .050, -.430], q + [.060, s * .075, -.450], q + [-.030, s * .100, -.380], q + [-.060, s * .110, -.270]], f, r=.0225, kopfachse=(1, 0, 0))
    for s in (1, -1):
        quader(mb, M["bauteil_dunkel"], (13.02, 13.17), tuple(sorted((s * .640, s * .800))), (.600, .760), r=.012); rohr(mb, M["kabel"], [(13.17, s * .720, .690), (13.30, s * .720, .680), (13.36, s * .720, .540), (13.24, s * .740, .500), (13.10, s * .760, .560)], .0265, .06, 10, 5)
        for z in (.560, .700, .840): quader(mb, G, (12.98, 13.14), tuple(sorted((s * .840, s * .930))), (z - .008, z))
        quader(mb, G, (12.98, 13.14), tuple(sorted((s * .932, s * .940))), (.540, .870))
        pufferkasten(mb, M, s)
        # Dose in der Schürze
        S = FL.KopfSeite(s); laibung(mb, S, DOSE, .090, M["trog_dunkel"], step=.06); region(mb, S, DOSE, M["trog_dunkel"], KEIN, KEIN, off=-.088); c = S.place(np.array([12.225]), np.array([.760]), -.052)[0]; n = S.normal(np.array([12.225]), np.array([.760]))[0]; R = np.column_stack([np.cross([0, 0, 1.0], n) * -1, n, [0, 0, 1.0]]); add_box(mb, M["bauteil"], (.110, .050, .100), c, r=.008, rot=R); add_box(mb, M["weiss"], (.060, .004, .034), c + n * .026 + [0, 0, .020], r=0.0, rot=R); add_box(mb, M["hahn_rot"], (.060, .004, .016), c + n * .026 + [0, 0, -.012], r=0.0, rot=R)


# ======================================================================= Scheibenwischer
def baue_wischer(M):
    """Zwei parallele Arme und das senkrechte Blatt: Liste (Name, Netz, Drehpunkt, Achse); Ruhelage links aus Sicht des Führers."""
    y0, z0, y1, z1, hl = MA.WISCHER; out = []; G = M["gummi"]; n0 = _pn((y0 + y1) / 2, 2.35)[1]; d = np.array([y1 - y0, z1 - z0]); q = np.array([-d[1], d[0]]) / np.linalg.norm(d) * .034
    for nm, v in (("Arm1", 1), ("Arm2", -1)):
        mb = MeshBuilder(); a, b = np.array([y0, z0]) + q * v, np.array([y1, z1]) + q * v; t = np.linspace(0, 1, 26); P = KV.place(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, np.interp(t, [0, .10, .45, 1], [.030, .055, .070, .058])); tube(mb, G, P[:16], .0115, 8); tube(mb, G, P[15:], .0065, 8); p, n = _pn(*a); add_lathe(mb, M["schraube_dunkel"], [(0.0, .050), (.013, .048), (.020, .038), (.022, 0.0)], 16, mat4(frame_from_axis(n), p)); e = P[-1]; add_lathe(mb, G, [(0.0, .012), (.012, .010), (.013, -.012), (0.0, -.014)], 12, mat4(frame_from_axis(_pn(*b)[1]), e)); mb.localize(p); out.append((nm, mb, p, n0))
    mb = MeshBuilder(); z = np.linspace(z1 - hl, z1 + hl, 24); y = np.full(24, y1); B, L = KV.place(y, z, .030), KV.place(y, z, .008); tube(mb, G, B, .0070, 6); tube(mb, M["fuge"], L, .0045, 6); [tube(mb, G, np.array([B[int(f * 23)], L[int(f * 23)]]), .0075, 6) for f in (.03, .2, .4, .6, .8, .97)]; g = KV.place(np.array([y1 - .045, y1, y1 + .045]), np.array([z1 + .030, z1, z1 - .030]), .058); tube(mb, G, g, .0105, 8); add_box(mb, G, (.040, .030, .090), KV.place(np.array([y1]), np.array([z1]), .043)[0], r=.006, rot=rot_y(math.radians(-22))); p = _pn(y1 + q[0], z1 + q[1], .058)[0]; mb.localize(p); out.append(("Blatt", mb, p, n0)); return out


# ======================================================================= Zusammenbau
def baue_kopf(mbs, M):
    H = haut(); baue_haut(mbs, M, H); lampen(mbs, M); anzeigekasten(mbs["kasten"], M); bug(mbs["bug"], M); mb = mbs["kasten"]; p = _pn(MA.WISCHER[0], MA.WISCHER[1] - .035)[0]; add_box(mb, M["rahmen_schwarz"], (.050, .190, .075), p + [.004, 0, 0], r=.012, rot=rot_y(math.radians(-6))); return H
