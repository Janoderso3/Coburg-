"""Führerstand des Steuerwagens DBpbzfa 766.0: Raum, Rückwand, Schränke, Sitz, Konsolen. Das Pult steht in pultdo.py, die Zeichnungen in pultbilder.py.

Rückwand, ebener Fußboden und die zum Zwischendeck öffnende Drehtür nach der Zeichnung im DB-Einsatzmerkblatt; Pult, linker Schaltschrank mit
Automatentafel, Fensterrahmen, Nebenbedienplatz und Dachkonsole aus Bildern des Originalplatzes ausgemessen; Farben und Rollo nach Fotos durch
die Scheiben. Der Schrank hinter dem rechten Fenster ist auf keinem Bild zu sehen und frei ergänzt (README)."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon, box

import flaechendo as FL
import bau
import kopfdo as KO
import massedo as MA
import materialhc as MH
import pultbilder as PB
import pultdo as PU
import raumdo as RD
import raumhc as R
import sitzedo as SD
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, rot_y, rot_z, rrect, tube
from material import srgb
from pultdo import TIEF, Fl, Z_B, auf_platte, innenriss
from raumhc import X_, Y_, Z_, ebene_x, ebene_y, ebene_z, platte_x, quader, senkrecht
from sitze612 import gitter
from wagen import region

XR0, XR1 = 10.426, 10.499             # Rückwand: Fahrgastseite, Führerstandsseite
TUER, ZTF = (-.345, .345), Z_B + 1.930          # Tür zum Zwischendeck
XS, YS = 11.180, .975                 # Schränke neben der Rückwand: Vorderkante, Flucht
DECKE = [(-1.34, 3.205), (-1.10, 3.420), (-.90, 3.460), (.90, 3.460), (1.10, 3.420), (1.34, 3.205)]          # Decke quer (y, z)
XD, ZD, STEIL = 12.080, 3.070, .198          # Dachkonsole: Hinterkante, Unterkante dort, Anstieg nach vorn
zd = lambda y: np.interp(y, [q[0] for q in DECKE], [q[1] for q in DECKE])


# ======================================================================= Stoffe
def stoffe(M):
    """Eigene Stoffe des Führerstands; Kopien der auch im Fahrgastraum benutzten, damit sich beide Räume getrennt beleuchten lassen."""
    P = lambda n, *a, **k: MH.neu("Dosto " + n + " Fst", *a, **k); E = dict(M)
    for k in ("alu", "boden_dunkel", "innen_decke", "edelstahl", "innen_dunkel", "innen_grau", "monitor", "riffelblech", "weiss", "gelb", "gruen", "griff_rot", "fuge", "innen_kante", "schwarz_glanz", "sitz2", "sitz_schale", "sitz_fuss_do"):
        n = M[k].name + " St"; m = bau.bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n
        E[k] = m
    E["tf_wand"] = P("Wand creme", srgb(218, 215, 203), rough=.55); E["pult_blau"] = P("Pult blau", srgb(62, 76, 146), rough=.48, coat=.15, coat_rough=.35); E["pult_tafel"] = P("Pult Tafel", srgb(54, 60, 69), rough=.52); E["pult_geraet"] = P("Pult Geraet", srgb(47, 53, 62), rough=.5); E["griff_schwarz"] = P("Griff schwarz", srgb(23, 24, 27), rough=.42); E["griff_grau"] = P("Griff hell", srgb(208, 209, 203), rough=.4)
    E["schrank_grau"] = P("Schrank grau", srgb(116, 129, 142), rough=.5); E["nische_grau"] = P("Nische grau", srgb(88, 99, 110), rough=.6); E["konsole"] = P("Konsole hellgrau", srgb(178, 183, 186), rough=.5); E["leuchte_matt"] = P("Leuchte matt", srgb(236, 234, 222), rough=.35); E["gummi_rippen"] = P("Gummi Rippen", srgb(33, 34, 36), rough=.8); E["silber"] = P("Silber", srgb(182, 185, 187), rough=.38, metal=.45); E["rollo"] = P("Rollo", srgb(214, 212, 196), rough=.8)
    E["automat"] = P("Automat", srgb(220, 220, 213), rough=.45); E["tafel_hell"] = P("Schalttafel hell", srgb(196, 200, 201), rough=.5); E["taster_gruen"] = P("Taster gruen", srgb(0, 132, 82), rough=.35, coat=.4); E["bogen"] = B = PB.schilderbogen(); bild = lambda n, im, **k: bau.image_material(n, bau.image_from_pil(n, im), **k)
    E["schilder"] = bild("Schilder Fuehrerstand", B.im, rough=.5); E["stoff_tf"] = bild("Fahrersitz Dosto Bezug", PB.stoffbild(), rough=.95)
    for k, n, f in (("tacho", "Tacho", PB.tachobild), ("technik", "Technik", PB.technikbild), ("ebula", "EBuLa", PB.ebulabild), ("funk", "Zugfunk", PB.funkbild), ("druck", "Druckmesser", PB.druckbild)): n = f"Licht_Anzeige_{n}"; E[k] = bild(n + "_Steuerwagen", f(), rough=.18, emit_strength=MH.LICHTER.get(n, (0, 1.0))[1])
    return E


# ======================================================================= Verkleidung, Fensterrahmen
def schale(mb, E, H):
    """Verkleidung: Rückseite der Kopfhaut ohne Fenster, vom Boden bis zur Decke; Laibungen der Scheiben."""
    V, T, z = np.asarray(H.V), np.asarray(H.T), np.array(H.z); weg = ("g_front", "g_anzeige", "g_seite", "d_glas", "d_rand", "fuge_e"); m = V[T].mean(1); g = ~np.isin(z, weg) & (m[:, 0] > MA.X_K - .02) & (m[:, 2] > Z_B - .08) & (m[:, 2] < 3.36) & ~((m[:, 0] > 12.40) & (m[:, 2] < 2.10)); g |= (z == "weg") & (m[:, 2] > 2.10); t = T[g]; u, inv = np.unique(t, return_inverse=True); N = FL.kopf_normale(V[u]); mb.add(V[u] - N * TIEF, inv.reshape(-1, 3).tolist(), E["tf_wand"], normals=-N, flip_to=-N)
    KO.laibung(mb, KO.KV, KO.G_FRONT, .020, E["tf_wand"], step=.10, off0=-.038)
    for s in (1, -1): [KO.laibung(mb, FL.KopfSeite(s), q, .016, E["fuge"], step=.10, off0=-.042) for q in (KO.FEN_V, KO.FEN_H)]


GA, GB = np.arange(11.10, 12.70, .10), np.arange(1.40, 3.30, .12)


def auflage(mb, S, geom, mat, d, tief=TIEF):
    """Aufgesetztes Blech oder Rahmen der Dicke d auf der Verkleidung; geom in (x, z) der Wagenseite."""
    region(mb, S, geom, mat, GA, GB, off=-tief - d, innen=True)
    for p in bau.as_polys(geom):
        for ring, w in [(p.exterior, 1.0)] + [(q, -1.0) for q in p.interiors]:
            c = bau.densify_ring(np.asarray(ring.coords)[::1 if ring.is_ccw else -1], .10); n = len(c); a, b = S.place(c[:, 0], c[:, 1], -tief), S.place(c[:, 0], c[:, 1], -tief - d); e = np.roll(c, -1, 0) - np.roll(c, 1, 0); q = S.surface(c[:, 0] + e[:, 1] * 1e-2, c[:, 1] - e[:, 0] * 1e-2) - S.surface(c[:, 0], c[:, 1]); j = (np.arange(n) + 1) % n; mb.add(np.vstack([a, b]), [(i, int(j[i]), n + int(j[i]), n + i) for i in range(n)], mat, flip_to=np.vstack([q, q]) * w)


def seitenwand(mb, E, s):
    """Rahmen der Seitenfenster, untere Wandbleche, Lichtschalter, Griff des Übersetzfensters."""
    S = FL.KopfSeite(s); g = KO.FEN_H.buffer(.042).intersection(box(11.12, 2, 11.8195, 4)); auflage(mb, S, g.difference(KO.FEN_H.buffer(.002)), E["griff_schwarz"], .016); v = KO.FEN_V.buffer(.060).intersection(box(11.8225, 2.236, 13, 4)); auflage(mb, S, v.difference(KO.FEN_V.buffer(.004)), E["konsole"], .010)
    q = lambda x, z, h: S.place(np.array([x]), np.array([z]), -TIEF - h)[0]; nor = lambda x, z: -S.normal(np.array([x]), np.array([z]))[0]; fl = lambda x, z, h=0.0: Fl(mb, q(x, z, h), np.cross(Z_, nor(x, z)), nor(x, z))
    r = np.asarray(v.buffer(-.022).exterior.coords)
    for t in (.06, .30, .48, .62, .74): x, z = LineString(r).interpolate(t, normalized=True).coords[0]; z > 2.28 and not KO.FEN_V.contains(Point(x, z)) and fl(x, z, .010).schraube(E["silber"], 0, 0, 5)
    f = fl(11.47, 2.992, .016); f.kasten(E["griff_schwarz"], 0, 0, 84, 34, 0, 10, 2); f.kasten(E["griff_schwarz"], 0, -6, 70, 9, 10, 30, 3)
    p = bau.smooth_poly([(11.20, 1.44), (11.87, 1.44), (11.87, 1.886), (11.20, 1.886)], .03, 3); auflage(mb, S, p, E["tf_wand"], .008); p = Polygon([(11.20, 1.912), (11.87, 1.912), (11.87, 2.160)] + [(11.80 + .07 * math.cos(t), 2.13 + .07 * math.sin(t)) for t in np.linspace(.4, math.pi / 2, 5)] + [(11.20, 2.290)]).buffer(0); auflage(mb, S, p, E["tf_wand"], .008); p = bau.smooth_poly([(11.905, 1.44), (12.36, 1.44), (12.36, 1.90), (11.905, 1.90)], .03, 3); auflage(mb, S, p, E["tf_wand"], .008)
    f = fl(12.055, 2.045); f.kasten(E["weiss"], 0, 0, 82, 82, 0, 11, 2); f.kasten(E["weiss"], 0, 0, 58, 58, 11, 15, 2)
    auflage(mb, S, box(11.12, Z_B - .02, 12.40, Z_B + .075), E["innen_dunkel"], .010)


def nebenpult(mb, E, s):
    """Kasten mit den Bediengeräten am Seitenfenster: links PZB und Horn, rechts Nothalt, Tür und Licht."""
    S = FL.KopfSeite(s); x = np.array([12.455]); z = np.array([2.745]); n = -S.normal(x, z)[0]; f = Fl(mb, S.place(x, z, -TIEF)[0], np.cross(Z_, n), n); q = lambda P: [(float(((np.array(p) * [1, s, 1]) - f.o) @ f.r) * 1000, float(((np.array(p) * [1, s, 1]) - f.o) @ f.u) * 1000) for p in P]; g = bau.smooth_poly(q([(12.335, 1.25, 2.957), (12.533, 1.203, 2.95), (12.582, 1.265, 2.536), (12.374, 1.314, 2.548)]), 32, 4); T = 56
    W = E["tf_wand"]; t = 9; f.koerper(W, g, -26, T - t, deckel=False)
    a = np.asarray(g.exterior.coords)[:-1]; e = np.roll(a, -1, 0) - np.roll(a, 1, 0); e /= np.linalg.norm(e, axis=1, keepdims=True); q_ = np.column_stack([e[:, 1], -e[:, 0]]) * (1 if g.exterior.is_ccw else -1); G = np.array([f.to(a - q_ * t * (1 - math.cos(u)), np.full(len(a), T - t + t * math.sin(u))) for u in (0.0, .5, 1.05, math.pi / 2)]); G = np.concatenate([G, G[:, :1]], 1); gitter(mb, G, W, None, (False, True), 1.0 if np.cross(G[1, 0] - G[0, 0], G[0, 1] - G[0, 0]) @ (f.r * q_[0, 0] + f.u * q_[0, 1]) > 0 else -1.0); f.flach(W, Polygon(a - q_ * t).buffer(0), T)
    p = np.array(q([(12.352, 1.2, 2.898), (12.463, 1.173, 2.896), (12.499, 1.223, 2.572), (12.392, 1.249, 2.573)])); c = p.mean(0); v = p[0] + p[1] - p[2] - p[3]; w = math.atan2(-v[0], v[1]); h = Fl(mb, f.p(c[0], c[1], T), f.R @ rot_z(w) @ X_, f.n); h.koerper(E["pult_geraet"], box(-58, -166, 58, 166), 0, 3, deckel=False); h.schild(E, "rangier_l" if s > 0 else "rangier_r", box(-58, -166, 58, 166), 3); K, D = E["griff_schwarz"], E["innen_dunkel"]
    def taster(a, b, mat, r, hoch): h.dreh(K, a, b, [(r + 5, 3), (r + 5, 7), (r + 1, 8)], 18); h.dreh(mat, a, b, [(r, 7), (r, hoch - 2), (r - 2, hoch), (0, hoch)], 18)
    if s > 0: h.dreh(K, 0, 100, [(17, 3), (17, 7), (13, 9), (0, 9)], 18); PU.kipp(h, E, 0, 100, "platt", 0); taster(0, 16, K, 10, 12); h.dreh(K, 0, -66, [(17, 3), (17, 7), (13, 9), (0, 9)], 18); PU.kipp(h, E, 0, -66, "platt", 0)
    else: h.dreh(K, 0, 66, [(20, 3), (20, 16), (14, 18)], 18); h.dreh(E["griff_rot"], 0, 66, [(13, 16), (13, 26), (24, 28), (25, 33), (20, 40), (0, 42)], 22); taster(-18, -30, E["taster_gruen"], 11, 13); taster(18, -30, E["griff_rot"], 11, 13); PU.kipp(h, E, 0, -128, "platt", 12)


# ======================================================================= Decke, Dachkonsole, Rollo
def xi(y, z):
    """Verkleidung in der Frontansicht: Lage in x."""
    y, z = np.atleast_1d(np.asarray(y, float)), np.atleast_1d(np.asarray(z, float)); x = FL.kopf_x(y, z); n = FL.kopf_normale(np.column_stack([x, y, z])); return x - TIEF / np.maximum(n[:, 0], .15)


def dach(mb, li, E):
    """Decke mit Leuchte und Dachkonsole über der Frontscheibe."""
    y = np.array([q[0] for q in DECKE]); xx = np.array([XR1, XS, 11.60, XD, 12.30]); hb = np.array([1.34, 1.33, 1.318, 1.278, 1.236]); Q = np.array([[(x, q * min(1.0, h / 1.34) if abs(q) > 1.2 else q, float(zd(q))) for q in y] for x, h in zip(xx, hb)]); k = len(y); mb.add(Q.reshape(-1, 3), [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(xx) - 1) for j in range(k - 1)], E["innen_decke"], flip_to=np.tile([0, 0, -1.0], (Q.size // 3, 1)))
    for s in (1, -1):          # zwei Deckenleuchten, Lüftungsgitter
        a, b = sorted((s * .38, s * .62)); quader(mb, E["innen_grau"], (11.20, 11.86), (a, b), (3.444, 3.462), r=.006); ebene_z(li, E["licht_fst"], rrect(11.225, a + .022, 11.835, b - .022, .015, 2), 3.4435, -1); quader(mb, E["innen_grau"], (10.62, 10.94), (a, b), (3.452, 3.462)); [quader(mb, E["fuge"], (10.635 + i * .029, 10.650 + i * .029), (a + .015, b - .015), (3.4512, 3.453)) for i in range(10)]
    add_lathe(mb, E["innen_grau"], [(0.0, .007), (.050, .006), (.058, 0.0)], 18, mat4(np.column_stack([X_, -Y_, -Z_]), (11.55, 0, 3.460)), smooth=False)
    # Konsole: Hinterkante mit schrägen Ecken, Unterseite steigt bis über die Scheibe
    hint = lambda q: XD + max(abs(q) - 1.0, 0) * .17 / .15; zu = lambda x: ZD + (x - XD) * STEIL; ye = np.concatenate([np.linspace(0, 1.0, 9), np.linspace(1.03, 1.26, 9)]); vo = []
    for q in ye:
        x = 12.8
        for _ in range(14): x = .5 * x + .5 * float(xi(q, zu(x))[0])
        vo.append(x + .012)
    hi = np.array([hint(q) for q in ye]); vo = np.array(vo); n = int(np.argmax(vo < hi)) if (vo < hi).any() else len(ye); t = (vo[n - 1] - hi[n - 1]) / ((vo[n - 1] - hi[n - 1]) - (vo[n] - hi[n])) if n < len(ye) else 1.0; yk = ye[n - 1] + (ye[min(n, len(ye) - 1)] - ye[n - 1]) * t; ye = np.append(ye[:n], yk); vo = np.append(vo[:n], hint(yk)); hi = np.append(hi[:n], hint(yk)); ye, vo, hi = [np.concatenate([w * q[:0:-1], q]) for q, w in ((ye, -1), (vo, 1), (hi, 1))]; k = len(ye); r = .014; G = np.array([np.column_stack([hi, ye, zd(ye) + .012]), np.column_stack([hi, ye, zu(hi) + r]), np.column_stack([hi + r * .3, ye, zu(hi) + r * .3]), np.column_stack([hi + r, ye, zu(hi + r)]), np.column_stack([np.maximum(vo, hi + r), ye, zu(np.maximum(vo, hi + r))])]); gitter(mb, G, E["tf_wand"], None, (False, False), 1.0 if np.cross(G[1, 5] - G[0, 5], G[0, 6] - G[0, 5])[0] < 0 else -1.0)
    F, S = E["fuge"], E["edelstahl"]; f = Fl(mb, [XD, 0, 0], [0, -1, 0], [-1, 0, 0])          # Klappen in der Hinterseite, Lautsprecher, Gitter, Leseleuchten
    for a in (-330, 330): f.kasten(F, a, 3262, 2.4, 372, 0, .5)
    for a in (-665, 665): f.koerper(E["innen_grau"], rrect(a - 160, 3180, a + 160, 3330, 14, 3), 0, 5); [f.kasten(F, a, 3200 + i * 15.5, 280, 7, 5, 5.6) for i in range(8)]
    f.dreh(E["innen_grau"], 0, 3300, [(62, 0), (60, 6), (52, 8), (0, 8)], 24); [f.dreh(F, 34 * math.cos(w) * k, 3300 + 34 * math.sin(w) * k, [(3.4, 8), (0, 8.6)], 6, False) for k, m in ((.35, 6), (.75, 12), (1.12, 18)) for w in np.linspace(0, 2 * math.pi, m, endpoint=False)]
    for a in (-250, 250): f.dreh(S, a, 3120, [(10, 0), (10, 3), (8, 4), (0, 4)], 14)
    g = Fl(mb, [12.38, 0, zu(12.38)], [0, 1, 0], [STEIL, 0, -1.0])
    for a in (-230, 230): g.dreh(E["griff_schwarz"], a, 0, [(36, 0), (35, 7), (27, 9), (25, 4)], 20); Fl(li, g.p(a, 0, 4.4), g.r, g.n).flach(E["licht_fst"], Point(0, 0).buffer(25, 5))
    # Rollo an der Frontscheibe
    p = [KO.KV.place(np.array([0.0]), np.array([z]), -.100)[0] for z in (3.170, 3.045)]; al = E["alu"]; cylinder(mb, al, (p[0][0] - .012, -.70, p[0][2]), (p[0][0] - .012, .70, p[0][2]), .024, 14); W = np.array([[p[0][0], -.655, p[0][2]], [p[0][0], .655, p[0][2]], [p[1][0], .655, p[1][2]], [p[1][0], -.655, p[1][2]]]); [mb.add(W + [q * .0012, 0, 0], [(0, 1, 2, 3)], E["rollo"], flip_to=np.tile([float(q), 0, 0], (4, 1))) for q in (1, -1)]; cylinder(mb, al, (p[1][0], -.68, p[1][2]), (p[1][0], .68, p[1][2]), .009, 12)


# ======================================================================= Rückwand, Schränke, Konsolen
def rueckwand(mb, E):
    wd, al = E["tf_wand"], E["alu"]; loch = box(TUER[0], Z_B - .1, TUER[1], ZTF); ebene_x(mb, wd, box(-YS - .01, Z_B, YS + .01, 3.47).difference(loch), XR1, 1); platte_x(mb, al, loch.buffer(.032, join_style=2).difference(loch).intersection(box(-2, Z_B, 2, 5)), XR1, .010); [quader(mb, al, (XR0, XR1), tuple(sorted((s * .345, s * .352))), (Z_B, ZTF)) for s in (1, -1)]; quader(mb, al, (XR0, XR1), (-.352, .352), (ZTF, ZTF + .008)); quader(mb, al, (XR0 - .003, XR1 + .003), (-.345, .345), (Z_B - .030, Z_B + .003))
    f = Fl(mb, [XR1, 0, 0], [0, 1, 0], [1, 0, 0])          # Blick zurück: links ist die rechte Wagenseite
    f.kasten(E["konsole"], 660, 3000, 330, 34, 0, 14, 2)
    for a in (550, 660, 770): f.rohr(E["edelstahl"], [(a, 3000, 14), (a, 2996, 52), (a, 3014, 58)], 6, 8); f.dreh(E["edelstahl"], a, 3000, [(13, 14), (11, 18), (0, 18)], 12)
    f.kasten(E["weiss"], 470, 2420, 82, 82, 0, 12, 2); f.kasten(E["weiss"], 470, 2420, 58, 58, 12, 16, 2); f.kasten(E["griff_schwarz"], 640, 1640, 300, 210, 0, 60, 6); f.kasten(E["konsole"], 640, 1748, 310, 12, 0, 66, 3)          # Lichtschalter, Ablage für Unterlagen
    # Feuerlöscher rechts neben der Tür
    a = -650; f.kasten(E["griff_schwarz"], a, 1880, 60, 260, 0, 12, 3); o = f.p(a, 0, 88); z0 = Z_B + .24; add_lathe(mb, E["griff_rot"], [(0, 0), (.060, .004), (.070, .018), (.070, .395), (.062, .430), (.040, .458), (.024, .468)], 24, mat4(np.eye(3), (o[0], o[1], z0))); add_lathe(mb, E["griff_schwarz"], [(.024, .466), (.024, .500), (.017, .506), (0, .506)], 14, mat4(np.eye(3), (o[0], o[1], z0))); [add_lathe(mb, E["edelstahl"], [(.0715, h), (.0725, h + .003), (.0725, h + .019), (.0715, h + .022)], 24, mat4(np.eye(3), (o[0], o[1], z0))) for h in (.09, .31)]
    add_box(mb, E["griff_schwarz"], (.030, .024, .012), (o[0], o[1], z0 + .512), r=.003); add_box(mb, E["edelstahl"], (.024, .120, .007), (o[0], o[1] - .035, z0 + .528), r=.002, rot=rot_x(.16)); add_box(mb, E["edelstahl"], (.024, .100, .006), (o[0], o[1] - .035, z0 + .508), r=.002, rot=rot_x(-.10)); tube(mb, E["griff_schwarz"], bau.fillet_path([(o[0], o[1] + .012, z0 + .490), (o[0] + .02, o[1] + .085, z0 + .480), (o[0] + .015, o[1] + .092, z0 + .30), (o[0] + .01, o[1] + .088, z0 + .10)], .04, 4), .009, 8); add_lathe(mb, E["weiss"], [(.0706, .19), (.0706, .29)], 10, mat4(rot_z(-.75), (o[0], o[1], z0)), a0=0.0, a1=1.5)


def schrank(mb, E, s):
    """Schrank neben der Rückwand vom Boden bis zur Decke; Rückgabe Zeichenfläche der Front (a = x - 10,847 m bzw. gespiegelt, b = z)."""
    r = .018; t = np.linspace(0, math.pi / 2, 4); P = [(XR1, YS)] + [(XS - r + r * math.sin(q), YS + r - r * math.cos(q)) for q in t] + [(XS, 1.345)]; f = Fl(mb, [10.847, s * YS, 0], [s, 0, 0], [0, -s, 0]); wd = E["tf_wand"]; senkrecht(mb, wd, [(x, s * y) for x, y in P[1:]], Z_B, 3.47, (12.5, 0)); return f


def drehgriff(f, E, a, b, h, r=14, w=0.0):
    """Knebel eines Drehschalters."""
    S = E["griff_schwarz"]; f.dreh(S, a, b, [(r + 5, h), (r + 5, h + 3), (r, h + 5), (r, h + 9), (0, h + 9)], 18); g = f.neu(a, b, h + 9, math.radians(w)); g.kasten(S, 0, 0, 10, 2 * r + 4, 0, 15, 3); g.kasten(E["weiss"], 0, r - 4, 2.2, 8, 14.9, 15.3)


def schraenke(mb, E):
    F, S, D, W = E["fuge"], E["griff_schwarz"], E["pult_geraet"], E["edelstahl"]; wd = E["tf_wand"]
    # ---- links: Automatentafel hinter dem Fenster
    f = schrank(mb, E, 1); x0, x1 = (XR1 - 10.847) * 1000, (XS - .018 - 10.847) * 1000; innen, aus = rrect(-197, 2210, 213, 3045, 10, 3), rrect(-237, 2170, 243, 3090, 14, 3); f.flach(wd, box(x0, Z_B * 1000, x1, 3470).difference(innen)); f.koerper(E["alu"], aus.difference(innen), 0, 11); ti = -58; f.koerper(E["tafel_hell"], innen, ti, 0, deckel=False); f.flach(E["tafel_hell"], innen, ti); h = ti + 4
    f.kasten(E["tafel_hell"], 8, 2840, 366, 264, ti, ti + 24, 3); q = ti + 24; f.koerper(D, rrect(-172, 2714, 178, 2962, 4, 2), q, q + 3); q += 3
    for n, a, b, (u, v), w in (("signal", -136, 2915, (33, 31), 0), ("sifa", 137, 2919, (31, 31), 0), ("batterie", -126, 2772, (42, 36), 90)): f.schild(E, n, box(a - u, b - v, a + u, b + v), q + .3, (a, b)); drehgriff(f, E, a, b + (4 if n != "batterie" else 0), q, 13 if n != "batterie" else 16, w)
    a, b = -27, 2773; f.kasten(S, a, b, 70, 70, q, q + 8, 1.5); f.schild(E, "volt", box(a - 33, b - 33, a + 33, b + 33), q + 8.4, (a, b))
    for i, a, b in ((0, 66, 2762), (1, 141, 2762)): f.schild(E, f"kipp{i}", box(a - 14, b - 30, a + 14, b + 30), q + .3, (a, b)); f.dreh(E["silber"], a, b + 3, [(8.5, q), (8.5, q + 3), (6, q + 5), (5, q + 8), (0, q + 8)], 12); g = f.neu(a, b + 3, q + 6); g.dreh(E["silber"], 0, 0, [(3.0, 0), (4.2, 20), (3.4, 24), (0, 25)], 10, R=rot_x(-.30 if i else .30))
    for i, b in enumerate((2621, 2472, 2316)):
        f.kasten(S, -1.5, b, 296, 54, ti, h - 1); m = PB.MITTE_3 if i == 2 else [-127 + 36 * k for k in range(8)]
        for k, a in enumerate(m): br = 17 if i == 2 and k in (3, 4, 5, 6) and len(m) > 8 else 34; aus_ = i == 2 and k == 4; f.kasten(E["automat"], a, b, br, 46, h - 1, h + 9); f.kasten(E["automat"], a, b, br, 27, h + 9, h + 19, 1); f.kasten(S, a, b + (-5 if aus_ else 5), br * .62, 9, h + 19, h + 30, 1.5)
        for t, u, v in (("l", -146, PB.LMITTE[i]), ("r", PB.LMITTE[i], 143)): f.schild(E, f"leiste{i}{t}", box(u, b + 45 - 13, v, b + 45 + 14), h + 1.6, (0, b + 45))
        f.kasten(S, -1.5, b + 45.5, 291, 28, ti, h + 1)
    f.schild(E, "typ", box(-36, 2222, 36, 2258), ti + .6, (0, 2240)); [f.schraube(E["silber"], a, b, 5, 11) for a in (-217, 228) for b in (2190, 2630, 3068)]
    f.kasten(E["konsole"], -307, 2395, 40, 60, 0, 30, 4); f.kasten(E["konsole"], -307, 1880, 40, 40, 0, 30, 4); f.rohr(E["konsole"], [(-307, 1790, 42), (-307, 2400, 42)], 19, 14)          # Köcher für Signalfahnen
    _tuerblatt(f, E, -300, 1440, 285, 2120)
    # ---- rechts: Geräteschrank mit Lüftungsschlitzen, davor der Klappsitz
    f = schrank(mb, E, -1); x0, x1 = -x1, -x0; f.flach(wd, box(x0, Z_B * 1000, x1, 3470)); _tuerblatt(f, E, -285, 1440, 300, 2510); _tuerblatt(f, E, -285, 2535, 300, 3330); [f.kasten(E["fuge"], 7, 2700 + i * 22, 380, 9, 0, 1.2) for i in range(12)]; mb.extend(SD.klappsitz(E), np.array([[0, -1.0, 0, 10.847], [1.0, 0, 0, -YS + .002], [0, 0, 1.0, Z_B], [0, 0, 0, 1.0]]))
    f.schild(E, "typ", box(-36, 2592, 36, 2628), 1.4, (0, 2610))


def _tuerblatt(f, E, a, b, c, d):
    """Klappe im Schrank: umlaufende Fuge und zwei Vierkantschlösser."""
    f.flach(E["fuge"], box(a, b, c, d).difference(box(a + 3, b + 3, c - 3, d - 3)), .5)
    for y in (b + (d - b) * .22, d - (d - b) * .22): f.dreh(E["edelstahl"], c - 34, y, [(15, 0), (15, 2.4), (12, 4), (7, 4), (6.5, 1.8), (0, 1.8)], 16); f.kasten(E["edelstahl"], c - 34, y, 6.5, 6.5, 1.8, 3.8)


def konsole(mb, E, s):
    """Seitenkonsole zwischen Pultende und Wagenwand; stößt an die Außenseite der blauen Wange."""
    xk = 12.110; o, d, e = PU.pultende(s); a = o + e * .097; ya = abs(a[1] + (xk - .012 - a[0]) / d[0] * d[1]); yi = abs(PU.SCHRANK_AUSSEN[s][-1][1]); g = innenriss(2.250, TIEF - .010).intersection(box(xk - .008, min(0, s * 1.4), 12.70, max(0, s * 1.4))).difference(Polygon([a - 2 * d, a + 2 * d, a + 2 * d - 2 * e, a - 2 * d - 2 * e]))
    ebene_z(mb, E["konsole"], g, 2.250, 1); w = [float(FL.kopf_y(np.array(xk), np.array(z))) - TIEF + .012 for z in (Z_B, 2.25)]; ebene_x(mb, E["schrank_grau"], Polygon([(s * yi, Z_B), (s * w[0], Z_B), (s * w[1], 2.236), (s * yi, 2.236)]), xk, -1); quader(mb, E["konsole"], (xk - .012, xk + .002), (s * ya, s * w[1]), (2.232, 2.250), r=.004)


# ======================================================================= Führersitz
STOFF = .26                           # Kantenlänge des Bezugsmusters


def polster(mb, mat, U, prof, T, wulst=lambda p: 0.0, s=STOFF, ringe=(.72, .40)):
    """Polster über einem geschlossenen Umriss U (Meter): prof = Liste (Einzug, Höhe) von der Unterkante zur Oberseite; wulst(p) hebt die Oberseite an."""
    U = np.asarray(U, float); n = len(U); e = np.roll(U, -1, 0) - np.roll(U, 1, 0); N = np.column_stack([e[:, 1], -e[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True); N = -N if Polygon(U).exterior.is_ccw is False else N; c = U.mean(0); pr = np.asarray(prof, float); bl = np.concatenate([np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1)[::-1])[::-1], [0]]); hm = pr[-1, 1]; G, W = [], []
    for (d, h), b in zip(pr, bl): p = U - N * d; f = np.clip((h - pr[0, 1]) / max(hm - pr[0, 1], 1e-9), 0, 1); G.append(np.column_stack([p, h + f * np.array([wulst(q) for q in p])])); W.append((p + N * b) / s)
    q = U - N * pr[-1, 0]
    for k in ringe + (.001,): p = c + (q - c) * k; G.append(np.column_stack([p, [hm + wulst(v) for v in p]])); W.append(p / s)
    G, W = np.array(G), np.array(W); G, W = np.concatenate([G, G[:, :1]], 1), np.concatenate([W, W[:, :1]], 1); G = G @ T[:3, :3].T + T[:3, 3]; m = np.cross(G[3, 1] - G[3, 0], G[4, 0] - G[3, 0]); gitter(mb, G, mat, W, (False, True), 1.0 if np.cross(G[-2, 0] - G[-3, 0], G[-3, 1] - G[-3, 0]) @ T[:3, 2] > 0 else -1.0)


def _umriss(b0, b1, l, r0, r1, n=4):
    """Trapez mit runden Ecken: Breite b0 bei v = 0, b1 bei v = l; Punkte (v, y)."""
    g = bau.smooth_poly([(0, -b0 / 2), (l, -b1 / 2), (l, b1 / 2), (0, b0 / 2)], min(r0, r1), n); return bau.densify_ring(np.asarray(g.exterior.coords), .11)


def sitz(mb, E, x=11.70, y=0.0):
    """Führersitz: gefederter Fuß, Sitzkissen, Lehne mit Seitenwangen, Kopfstütze und zwei Armlehnen. x = Vorderkante der Lehne."""
    S, D, K = E["stoff_tf"], E["griff_schwarz"], E["innen_dunkel"]; rund = [(.022, 0.0), (.006, .010), (0.0, .030), (0.0, .066), (.006, .088), (.022, .104), (.050, .112)]; w = lambda q: .020 * np.clip((abs(q[1]) - .150) / .07, 0, 1) - .012 * np.clip(1 - ((q[0] - .24) / .22) ** 2, 0, 1) - .020 * np.clip((q[0] - .42) / .09, 0, 1) ** 2
    T = mat4(rot_y(math.radians(-3)), (x - .010, y, 1.862)); polster(mb, S, _umriss(.46, .50, .510, .06, .09), rund, T, w); add_box(mb, D, (.470, .440, .050), (x + .225, y, 1.846), r=.014, rot=rot_y(math.radians(-3)))
    a = math.radians(12); L = np.column_stack([[-math.sin(a), 0, math.cos(a)], [0, 1.0, 0], [math.cos(a), 0, math.sin(a)]]); q = lambda h: .034 * np.clip((abs(h[1]) - .110) / .10, 0, 1) - .030 * np.clip((h[0] - .50) / .16, 0, 1) ** 2 + .012 * math.exp(-((h[0] - .16) / .10) ** 2)          # Lendenstütze, Seitenwangen
    T = mat4(L, (x - .090, y, 1.930)); polster(mb, S, _umriss(.470, .400, .660, .07, .07), [(.024, 0.0), (.006, .010), (0.0, .030), (0.0, .050), (.008, .070), (.024, .086), (.055, .094)], T, q); add_box(mb, D, (.600, .420, .030), (np.array([x - .090, y, 1.930]) + L @ [.320, 0, -.012]), r=.012, rot=L); T = mat4(L, np.array([x - .090, y, 1.930]) + L @ [.690, 0, -.004]); polster(mb, S, _umriss(.270, .250, .170, .05, .05), [(.020, 0.0), (.004, .010), (0.0, .028), (0.0, .046), (.008, .064), (.024, .078), (.045, .084)], T, ringe=(.5,)); [cylinder(mb, E["edelstahl"], np.array([x - .090, y + s * .06, 1.930]) + L @ [.610, 0, .020], np.array([x - .090, y + s * .06, 1.930]) + L @ [.740, 0, .020], .007, 8) for s in (1, -1)]
    for s in (1, -1):          # Armlehnen
        add_box(mb, S, (.300, .056, .046), (x + .085, y + s * .292, 2.150), r=.014, rot=rot_y(math.radians(-4)), uv_scale=1 / STOFF); add_box(mb, D, (.085, .060, .050), (x + .270, y + s * .292, 2.163), r=.016, rot=rot_y(math.radians(-4))); add_box(mb, D, (.060, .030, .060), (x - .080, y + s * .266, 2.140), r=.010); add_lathe(mb, D, [(.030, 0), (.030, .008), (.022, .012), (0, .012)], 16, mat4(frame_from_axis(Y_ * s), (x - .075, y + s * .280, 2.140)))
    for i in range(5): k = .330 - .024 * (i % 2); add_box(mb, K, (k, k, .044), (x + .200, y, 1.590 + i * .042), r=.012, seg=2)
    add_box(mb, D, (.420, .400, .030), (x + .205, y, 1.808), r=.008); add_box(mb, D, (.400, .380, .034), (x + .200, y, 1.552), r=.008); cylinder(mb, D, (x + .200, y, Z_B), (x + .200, y, 1.54), .085, 20); add_box(mb, E["riffelblech"], (.560, .460, .014), (x + .200, y, Z_B + .008), r=.004); quader(mb, D, (x + .02, x + .40), (y - .245, y - .215), (1.800, 1.850), r=.008); add_box(mb, D, (.016, .060, .016), (x + .33, y - .262, 1.826), r=.005); add_box(mb, D, (.016, .060, .016), (x + .22, y - .262, 1.826), r=.005)


# ======================================================================= Tür, Wand zum Fahrgastraum
def wand_aussen(mb, M):
    """Rückwand von der Fahrgastseite aus, gehört zum Zwischendeck."""
    zs = np.array([Z_B, 3.10, 3.30, 3.50]); r = [(float(RD.yi(z)) + .02, float(z)) for z in zs]; voll = Polygon(r + [(-a, b) for a, b in r[::-1]]); loch = box(TUER[0], Z_B - .1, TUER[1], ZTF); ebene_x(mb, M["innen_wand"], voll.difference(loch), XR0, -1); platte_x(mb, M["alu"], loch.buffer(.035, join_style=2).difference(loch).intersection(box(-2, Z_B, 2, 5)), XR0, -.012)


def tuer(M, sch):
    """Drehtür zum Führerstand mit Schild, öffnet zum Zwischendeck; Rückgabe Netz, Drehpunkt."""
    T = MeshBuilder(); a, b = XR0 + .006, XR0 + .046; quader(T, M["innen_wand"], (a, b), (TUER[0] + .003, TUER[1] - .003), (Z_B + .012, ZTF - .004)); c = np.array([a + .006, TUER[1], Z_B])
    for x, n in ((a, -1), (b, 1)): tube(T, M["edelstahl"], bau.fillet_path([(x, -.285, Z_B + 1.02), (x + n * .045, -.285, Z_B + 1.02), (x + n * .045, -.175, Z_B + 1.02)], .015, 3), .009, 8); platte_x(T, M["alu"], rrect(-.312, Z_B + .90, -.258, Z_B + 1.10, .010, 2), x, n * .004)
    for z in (Z_B + .25, Z_B + 1.00, Z_B + 1.70): cylinder(T, M["edelstahl"], (a - .002, TUER[1] - .004, z - .05), (a - .002, TUER[1] - .004, z + .05), .009, 10)
    sch.innen(T, "nicht_oeffnen", (a - .0005, 0, Z_B + 1.38), -Y_, Z_, -X_, .8); T.localize(c); return T, c


def baue(M, H):
    """Führerstand: (Raum mit Pult und Sitz, Leuchten, bewegliche Teile)."""
    E = stoffe(M); mb, li = MeshBuilder(), MeshBuilder(); schale(mb, E, H); dach(mb, li, E); rueckwand(mb, E); schraenke(mb, E); sitz(mb, E)
    for s in (1, -1): seitenwand(mb, E, s); nebenpult(mb, E, s); konsole(mb, E, s)
    ebene_z(mb, E["boden_dunkel"], innenriss(Z_B + .02, TIEF - .02).union(box(XR1 - .005, -1.356, 11.05, 1.356)).intersection(box(XR1 - .005, -2, 12.70, 2)), Z_B, 1, .5); T = PU.baue(mb, E); return mb, li, T
