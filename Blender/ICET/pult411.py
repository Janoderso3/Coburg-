"""Führerpult des ICE T: Platte, fünf geneigte Gerätefronten, Haube, Hebel, Schalter, Handapparat, Tablet, Unterbau mit Fußraum.

Lagen aus zwei Fotos des Originals (Zwei-Bild-Auswertung, README). Auf den Teilflächen wird in Millimetern gezeichnet: a nach rechts, b nach
oben (auf der Platte nach vorn), h aus der Fläche heraus; Zeichnungen dazu in pultbilder411.py."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

import flaechen411 as FL
import bau
import masse411 as MA
import pultbilder411 as PB
from bau import MeshBuilder, add_box, add_lathe, extrude_2d, mat4, plane_map, rot_x, rot_y, rot_z, rrect, tube
from pultdo import Fl, KUGEL, wendel
from raumhc import ebene_z, saeulenkoerper, senkrecht

FB = MA.FB
NEIG = math.radians(39.3)
UNTEN = np.array([(12.268, 0, 2.056), (12.266, .178, 2.055), (12.126, .513, 2.060), (11.867, .743, 2.043)])          # Knicke der Gerätefronten unten, links von der Mitte nach außen
OBEN = np.array([(12.413, 0, 2.233), (12.411, .207, 2.233), (12.246, .589, 2.234), (11.959, .872, 2.234)])
LIPPE = np.array([(12.270, 0, 2.378), (12.255, .18, 2.377), (12.232, .32, 2.372), (12.195, .45, 2.365), (12.155, .55, 2.356), (12.100, .65, 2.344), (12.035, .74, 2.333), (11.965, .81, 2.318), (11.880, .868, 2.299), (11.800, .905, 2.280)])          # Vorderkante der Haube
KANTE = np.array([(11.906, 0), (11.898, .12), (11.879, .20), (11.850, .33), (11.800, .44), (11.745, .51), (11.720, .547)])          # Vorderkante der Platte
ENDE = (11.865, .744)                 # hintere Ecke der Platte am Pultende
z_pl = lambda x: 2.048 + .014 * (np.asarray(x, float) - 12.1)


def kurve(P, n):
    """n Punkte gleichen Abstands auf einer glatten Kurve durch P."""
    Q = FL.glatt(np.asarray(P, float), 6); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); s = np.linspace(0, d[-1], n); return np.column_stack([np.interp(s, d, Q[:, k]) for k in range(Q.shape[1])])


def _spiegel(P): P = np.asarray(P, float); f = [1, -1, 1][:P.shape[1]]; return np.vstack([P[:0:-1], P * f]) if abs(P[0, 1]) < 1e-9 else np.vstack([P[::-1], P * f])          # von links (y > 0) nach rechts


def front(mb, o, w, s=1): w = math.radians(w); n = np.array([-math.cos(w) * math.cos(NEIG), -s * math.sin(w) * math.cos(NEIG), math.sin(NEIG)]); return Fl(mb, o, np.cross([0, 0, 1.0], n), n)
def mitte(mb): return front(mb, (12.274, 0, 2.067), 0)
def geraet(mb, s): return front(mb, (12.271, s * .381, 2.155), 22.2, s)
def aussen(mb, s): return front(mb, (12.126, s * .513, 2.060), 46, s)
def umriss(f, P): return Polygon([(float((np.array(p) - f.o) @ f.r) * 1000, float((np.array(p) - f.o) @ f.u) * 1000) for p in P]).buffer(0)


def auf(mb, x, y, w=0.0):
    """Zeichenfläche auf der Platte, a nach rechts, b nach vorn; w dreht nach links."""
    n = np.array([-.014, 0, 1.0]); f = Fl(mb, [x, y, float(z_pl(x))], [0, -1, 0], n); return f.neu(0, 0, 0, math.radians(w)) if w else f


# ======================================================================= Bauteile
def knebel(f, E, art="platt", neig=12, gross=1.0):
    """Kippschalter: Sockelring und Griff aus grauem Kunststoff; neig in Grad nach vorn."""
    G, S = E["griff_grau"], E["griff_dunkel"]; f.dreh(S, 0, 0, [(9.5, 0), (9.5, 1.6), (8, 2.4), (0, 2.4)], 14, False); R = f.R @ rot_x(-math.radians(neig)); c = lambda h: f.p(0, 0) + R @ np.array([0, 0, h / 1000])
    if art == "kugel": tube(f.mb, G, np.array([c(0), c(26)]), .0042, 8, caps=False); add_lathe(f.mb, G, [(r / 1000, h / 1000) for r, h in [(4.2, 0)] + KUGEL(10.5)], 14, mat4(R, c(21)))
    else: add_box(f.mb, G, (.0135 * gross, .0065, .034), c(18), r=.0022, seg=1, rot=R)


def drehknopf(f, E, art="grau", w=30, r=13.0):
    G = E["griff_grau"] if art != "schwarz" else E["griff_dunkel"]; f.dreh(E["pult_rand"], 0, 0, [(r + 4, 0), (r + 4, 1.4), (r + 2.6, 2.2), (0, 2.2)], 20, False); f.dreh(G, 0, 0, [(r, 2.2), (r - .6, 12), (r - 2.4, 14), (0, 14)], 20); g = f.neu(0, 0, 14, math.radians(w)); g.kasten(G, 0, 1, 7, 2 * r + 5, -6, 8, 2); g.kasten(E["weiss"], 0, r - 3, 1.8, 6, 7.9, 8.2)


def taster(f, E, mat="weiss", r=9.0):
    f.dreh(E["pult_rand"], 0, 0, [(r + 4.5, 0), (r + 4.5, 2.6), (r + 3, 4), (r + .6, 4), (r + .6, 2)], 20); f.dreh(E[mat], 0, 0, [(r, 2), (r, 5), (r - 1.4, 6.2), (0, 6.2)], 20)


def schild(f, E, name, a, b, w=0.0):
    g = f.neu(a, b, .5, math.radians(w)); q = box(-16.8, -7.3, 16.8, 7.3); g.flach(E["tafeln"], q, 0, lambda ab: E["bogen"].uv(name, ab))


def fahrhebel(f, E, name, stand, kopf=22.0, silber=False, **k):
    """Hebel auf einer Scheibe, deren Rücken aus der Platte ragt; Achse 23 mm unter der Platte, kegeliger Griff mit dunkler Kappe."""
    m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); S = E["silber"] if silber else E["griff_hell"]; b, r = 13.0, 61.0; R = rot_y(math.pi / 2)          # Scheibe quer zur Achse
    f.kasten(E["fuge"], 0, 0, 30, 118, 0, .5); add_lathe(m, S, [(0, -b / 1000), ((r - 1.5) / 1000, -b / 1000), (r / 1000, (-b + 1.5) / 1000), (r / 1000, (b - 1.5) / 1000), ((r - 1.5) / 1000, b / 1000), (0, b / 1000)], 40, mat4(R, (0, 0, 0)), smooth=False)
    if silber: [add_box(m, E["fuge"], (.026, .0014, .0010), np.array([0, math.sin(t) * (r + .1) / 1000, math.cos(t) * (r + .1) / 1000]), rot=rot_x(-t)) for t in np.radians(np.arange(-96, 7, 8))]
    g.dreh(E["silber"], 0, 0, [(10.5, r - 4), (10, r + 10), (8.3, 124)], 14); g.dreh(E["griff_kegel"], 0, 0, [(0, 121), (10.5, 121), (12, 123.5), (kopf, 154)], 20); g.dreh(E["griff_dunkel"], 0, 0, [(kopf, 154), (kopf + .3, 155.5), (kopf + .3, 159), (kopf - 3, 162), (0, 163)], 20); return name, m, (f.p(0, 0, -23), f.R), dict(achse="x", stand=stand, **k)


def klammer(f, E):
    """Papierklammer: heller, nach vorn gerollter Bügel."""
    w = np.radians(np.linspace(-90, 150, 9)); A = np.vstack([[(-7, 0)], np.column_stack([1.5 + 8 * np.cos(w), 8 + 8 * np.sin(w)])]); q = np.gradient(A, axis=0); q /= np.linalg.norm(q, axis=1, keepdims=True); I = A + np.column_stack([-q[:, 1], q[:, 0]]) * 2.2; g = Fl(f.mb, f.p(-8, 0, 0), f.u, f.r); g.koerper(E["klammer"], Polygon(np.vstack([A, I[::-1]])).buffer(0), 0, 16)


# ======================================================================= Körper
def koerper(mb, E):
    """Platte, Haube und Wangen."""
    P, H = E["pult_hell"], E["haube"]; K = _spiegel(kurve(KANTE, 15)); r = .020; q = np.gradient(K, axis=0); q /= np.linalg.norm(q, axis=1, keepdims=True); q = np.column_stack([q[:, 1], -q[:, 0]]); q *= np.where(q[:, :1] > 0, -1, 1)          # q zeigt zum Führer
    innen = K - q * r; hint = _spiegel(np.vstack([UNTEN[:, :2] + [.012, 0], [ENDE]])); g = Polygon(np.vstack([innen, hint[::-1]])).buffer(0); bau.flat_shape(mb, P, g, lambda ab, h: np.column_stack([ab, z_pl(ab[:, 0])]), normal=(0, 0, 1.0))
    z = z_pl(K[:, 0])[:, None]; R = [np.hstack([innen, z])] + [np.hstack([innen + q * r * math.sin(t), z - r + r * math.cos(t)]) for t in np.linspace(0, math.pi, 7)[1:]]; _netz(mb, R, P, (11.2, 0, 1.6)); u = np.vstack([innen, hint[::-1]]); bau.flat_shape(mb, E["pult_dunkel"], Polygon(u).buffer(0), lambda ab, h: np.column_stack([ab, z_pl(ab[:, 0]) - 2 * r]), normal=(0, 0, -1.0))
    for i, t in ((0, K[0] - K[1]), (-1, K[-1] - K[-2])): c = np.array([k[i] for k in R]); mb.add(c, [tuple(range(len(c)))], P, flip_to=np.tile([*t, 0], (len(c), 1)))
    for s in (1, -1):          # Stirnkante am Pultende
        a, b = np.array([innen[0], ENDE]) * [1, s]; V = np.array([[*a, z_pl(a[0])], [*b, z_pl(b[0])], [*b, z_pl(b[0]) - 2 * r], [*a, z_pl(a[0]) - 2 * r]]); mb.add(V, [(0, 1, 2, 3)], P, flip_to=np.tile([-1.0, s * .8, 0], (4, 1)))
    # Haube: dunkle Unterseite von der Lippe bis zu den Gerätefronten, Lippe
    L = _spiegel(kurve(LIPPE, 14)); o = np.vstack([OBEN, [(11.868, .893, 2.268)]]); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(kurve(LIPPE, 14), axis=0), axis=1))]); t = t / t[-1] * d[-1]; T = np.sort(np.concatenate([np.delete(t, [np.argmin(abs(t - k)) for k in d[1:-1]]), d[1:-1]])); O = _spiegel(np.column_stack([np.interp(T, d, o[:, k]) for k in range(3)])); L = _spiegel(np.column_stack([np.interp(T / d[-1], np.linspace(0, 1, 60), kurve(LIPPE, 60)[:, k]) for k in range(3)]))
    s_ = np.abs(L[:, 1]); h = np.interp(s_, [.80, .86], [.009, .021])[:, None] * [0, 0, 1.0]; U = L - h; _netz(mb, [O, O * .5 + U * .5 + [.006, 0, .004], U], H, (11.6, 0, 1.9)); i = np.nonzero(s_ <= .8501)[0]; _netz(mb, [U[i], L[i]], P, (11.2, 0, 2.3)); [_netz(mb, [U[j], L[j]], H, (11.2, 0, 2.3)) for j in (np.arange(0, i[0] + 1), np.arange(i[-1], len(L)))]; return L


def _netz(mb, G, mat, blick):
    from fuehrerstand411 import netz; netz(mb, np.array(G), mat, blick=blick)


W_TIEF = -83.0                        # die Wange liegt 83 mm hinter der äußeren Gerätefront (Zwei-Bild-Auswertung)
W_AUSSEN = [(12.030, .915), (12.136, .965), (12.290, 1.025), (12.510, 1.088), (12.620, 1.110), (12.720, 1.120)]          # Fuß der Seitenwand auf der Konsole


def wangen(mb, E, G):
    """Ende des Pultgehäuses: Rücksprung neben der äußeren Gerätefront, Wange mit heller Kante, Seitenwand unter der Ablage bis zur Verkleidung; G = Netz der Ablage."""
    e = G[:, -1]; ai = lambda b: 346 + (b - 20) * 9 / 235; af = lambda b: 346 + (b + 22) * 24 / 247; D = E["pult_unten"]
    for s in (1, -1):
        f = aussen(mb, s); p = lambda a, b, h=W_TIEF: f.p(-s * a, b, h); v = lambda P, mt, n: mb.add(np.array(P), [tuple(range(len(P)))], mt, flip_to=np.tile(np.asarray(n, float), (len(P), 1))); aus = -s * f.r
        v([p(af(-22), -22, 0), p(af(225), 225, 0), p(ai(258), 258), p(ai(-22), -22)], E["mulde"] if s < 0 else E["haube"], aus); v([p(af(-22), -22, 0), p(ai(-22), -22), p(ai(-130), -130)], D, aus)
        for b0, b1, hell in ((-130, 8, False), (8, 258, True)): v([p(ai(b0), b0), p(ai(b0) + 12, b0, W_TIEF + 3), p(ai(b1) + 12, b1, W_TIEF + 3), p(ai(b1), b1)], E["pult_rand"] if hell else D, f.n); v([p(ai(b0) + 12, b0, W_TIEF + 3), p(ai(b0) + 50, b0), p(ai(b1) + 50, b1), p(ai(b1) + 12, b1, W_TIEF + 3)], E["pult_wange"] if hell else D, f.n)
        x = np.array([w[0] for w in W_AUSSEN]); o = np.column_stack([x, np.interp(x, e[:, 0], e[:, 1]) - .010, np.interp(x, e[:, 0], e[:, 2]) - .024]) * [1, s, 1]; u = np.array([(a, s * b, 1.905) for a, b in W_AUSSEN]); O, U = np.vstack([p(ai(258) + 50, 258), o]), np.vstack([p(ai(-130) + 50, -130), u])
        for i in range(len(O) - 1): v([U[i], U[i + 1], O[i + 1], O[i]], E["tf_konsole"], aus)
        c = np.array([p(ai(-130), -130), U[0], U[1], (12.030, s * .879, 1.905), (12.000, s * .860, 1.905), (11.885, s * .690, 1.905)]); c[:, 2] = 1.9045; v(c, D, (0, 0, -1))


def _schirm(f, E, q, name, tief=3.0):
    """Bildschirm in der Front: Laibung und Bild; q = (a0, b0, a1, b1), Bild über die ganze Fläche."""
    a0, b0, a1, b1 = q
    for P, n in (([(a0, b0), (a1, b0)], (0, 1)), ([(a0, b1), (a1, b1)], (0, -1)), ([(a0, b0), (a0, b1)], (1, 0)), ([(a1, b0), (a1, b1)], (-1, 0))): W = np.array([f.p(*P[0], 0), f.p(*P[1], 0), f.p(*P[1], -tief), f.p(*P[0], -tief)]); f.mb.add(W, [(0, 1, 2, 3)], E["fuge"], flip_to=np.tile(f.r * n[0] + f.u * n[1], (4, 1)))
    c = E["schirmbogen"].bereich(name); f.flach(E["schirme"], box(*q), -tief, lambda ab: E["schirmbogen"].uv(name, np.asarray(ab, float) * 0 + np.column_stack([c[0] + (np.asarray(ab)[:, 0] - a0) / (a1 - a0) * (c[2] - c[0]), c[1] + (np.asarray(ab)[:, 1] - b0) / (b1 - b0) * (c[3] - c[1])])))


def fronten(mb, E, T):
    """Fünf Gerätefronten mit Bildschirmen und Tasten."""
    Z, S = E["tafeln"], E["griff_dunkel"]; uv = lambda n: (lambda ab: E["bogen"].uv(n, ab)); q3 = lambda s, i: (UNTEN[i] * [1, s, 1], OBEN[i] * [1, s, 1])
    # Mitte mit zwei Hochformaten
    f = mitte(mb); g = umriss(f, [q3(1, 1)[0], q3(-1, 1)[0], q3(-1, 1)[1], q3(1, 1)[1]]); f.flach(E["fuge"], g.buffer(3), -4); g = g.buffer(-1.2, join_style=2)
    for q in PB.SCHIRME_H: g = g.difference(box(*q))
    f.flach(Z, g, 0, uv("mitte")); [_schirm(f, E, q, n) for q, n in zip(PB.SCHIRME_H, ("tacho", "fuehrung"))]
    a0, b0, a1, b1 = PB.SCHIRME_H[0]; x, y, r = PB.TACHO; o = (a0 + x / 105 * (a1 - a0), b0 + y / 179 * (b1 - b0)); m = MeshBuilder(); h = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); w0 = math.radians(PB.KM_W(0)); c, s = math.cos(w0), math.sin(w0); hell = lambda ab: E["schirmbogen"].uv("nadel", np.full((len(ab), 2), 5.0)); h.flach(E["schirme"], affinity.affine_transform(Polygon([(12.5, 1.5), (34, 1.2), (43, .5), (43, -.5), (34, -1.2), (12.5, -1.5)]), [c, -s, s, c, 0, 0]), 0, hell); T.append(("Zeiger_Tacho", m, (f.p(*o, -2.2), f.R), dict(achse="z", skala=[[0.0, 0.0], [250.0, round(math.radians(PB.KM_W(250) - PB.KM_W(0)), 5)]], stand=0.0, wert=0.0, titel="Geschwindigkeit in km/h")))
    for b in (179, 136): f.dreh(S, -160.5, b, [(11.5, 0), (11.5, 2), (9.5, 3.4), (9, 13), (7.5, 14.5), (0, 14.5)], 18); f.kasten(E["weiss"], -160.5, b + 5, 1.6, 6, 14.4, 14.8)
    f.dreh(E["edelstahl"], -162, 84, [(10.5, 0), (10.5, 3), (8.6, 4)], 18); f.dreh(E["blau_licht"], -162, 84, [(8.4, 0), (8.4, 4.5), (7, 5.6), (0, 5.8)], 18); f.kasten(S, 163, 84, 17, 27, 0, 4, 1); f.kasten(S, 163, 84, 12, 21, 4, 8.5, 1.2, rot_x(.16))
    # linkes und rechtes Gerät
    for s, n in ((1, "technik"), (-1, "ebula")):
        f = geraet(mb, s); P = [q3(s, 2)[0], q3(s, 1)[0], q3(s, 1)[1], q3(s, 2)[1]]; g = umriss(f, P); f.flach(E["fuge"], g.buffer(3), -4); f.flach(Z, g.buffer(-1.2, join_style=2).difference(box(*PB.SCHIRM_Q)), 0, uv("geraet")); _schirm(f, E, PB.SCHIRM_Q, n)
    # außen links: Zugfunk, Handapparat in der Mulde
    f = aussen(mb, 1); g = umriss(f, [q3(1, 3)[0], q3(1, 2)[0], q3(1, 2)[1], q3(1, 3)[1]]).buffer(-1.2, join_style=2); mu = rrect(-322, 14, -52, 84, 22, 5); f.flach(Z, g.difference(box(*PB.FUNK_Q)).difference(mu), 0, uv("aussen")); _schirm(f, E, PB.FUNK_Q, "funk"); f.koerper(E["haube"], mu, -26, 0, deckel=False); f.flach(E["haube"], mu, -26); handapparat(f, E); f.flach(E["fuge"], g.buffer(3).difference(mu), -4)
    f.dreh(E["rot"], -290, 186, [(11.6, 0), (11.6, 4), (9, 5.4), (8.4, 3)], 18); f.dreh(S, -290, 186, [(8, 0), (8, 6), (6, 8), (0, 8.4)], 16)
    # außen rechts: schwarze Mulde mit Tablet in der Halterung
    f = aussen(mb, -1); g = umriss(f, [q3(-1, 2)[0], q3(-1, 3)[0], q3(-1, 3)[1], q3(-1, 2)[1]]).buffer(-1.2, join_style=2); f.flach(E["mulde"], g, 0); f.flach(E["fuge"], g.buffer(3), -4); h = Fl(mb, f.p(163.5, 6, 30), f.r, f.n * math.cos(.10) + f.u * math.sin(.10)); u = rrect(-127.5, 0, 127.5, 171, 9, 4); h.koerper(E["tablet"], u, 0, 7.5, deckel=False); w, k = PB.TABLET[0] / 2, 14.5; h.flach(E["tablet"], u.difference(box(-w, k, w, k + PB.TABLET[1])), 7.5); c = E["schirmbogen"]; h.flach(E["schirme"], box(-w, k, w, k + PB.TABLET[1]), 7.5, lambda ab: c.uv("tablet", np.asarray(ab) + [w, -k])); h.flach(E["mulde"], u, 0, None); h.dreh(E["silber"], 0, 6.5, [(4.5, 7.5), (4, 7.9), (0, 7.9)], 12, False)
    for a in (-60, 60): h.kasten(S, a, -3, 22, 12, -28, 12, 2); h.kasten(S, a, 168, 22, 14, -30, 11, 2)


def handapparat(f, E):
    """Hörer liegend in der Mulde, Wendelschnur zur Pultplatte."""
    S = E["griff_dunkel"]; a0, b0 = -187, 49; P = [(-118, 17, 10), (-112, 25, 15), (-92, 27, 17), (-72, 22, 13), (-50, 15.5, 10.5), (50, 15.5, 10.5), (72, 22, 13), (92, 27, 17), (112, 25, 15), (118, 17, 10)]; w = np.linspace(0, 2 * math.pi, 15); G = np.array([[f.p(a0 + a, b0 + u * np.sign(math.cos(t)) * abs(math.cos(t)) ** .7, (-4 if abs(a) > 60 else 3) + v * np.sign(math.sin(t)) * abs(math.sin(t)) ** .7) for t in w] for a, u, v in P]); M = G.mean(1, keepdims=True); G = np.concatenate([np.repeat(M[:1], 15, 1), G, np.repeat(M[-1:], 15, 1)]); from sitze612 import gitter; gitter(f.mb, G, S, None, (False, True), 0.0)
    e = f.p(a0 - 112, b0 - 22, -4); q = bau.fillet_path(np.array([e, e + [-.030, .000, -.012], f.p(a0 - 60, -10, 34), f.p(-150, -14, 26), f.p(-120, 3, 3)]), .03, 6); q[:, 2] = np.maximum(q[:, 2], z_pl(q[:, 0]) + .009); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); t = np.linspace(0, d[-1], 60); wendel(f.mb, S, np.column_stack([np.interp(t, d, q[:, k]) for k in range(3)]), .0062, .0017, .0075)


def bedienteile(mb, E, T):
    """Hebel, Schalter, Taster und Schilder auf der Platte, Lagen aus den Fotos."""
    A = lambda x, y, w=0.0: auf(mb, x, y, w); L = lambda x, y, n, a, b, w=0.0: schild(A(x, y, w), E, n, a, b)
    taster(A(11.849, .623), E); knebel(A(11.869, .575, 38), E); knebel(A(11.907, .544, 34), E, "kugel"); knebel(A(11.989, .551, 32), E); knebel(A(12.022, .513, 30), E); L(11.849, .623, "druck_l", 0, -21, 38); L(11.869, .575, "kipp_1", 0, -19, 38); L(11.907, .544, "kipp_2", 0, -20, 34); L(11.989, .551, "kipp_3", 0, -20, 32); L(12.022, .513, "kipp_4", 0, -20, 30)
    T.append(fahrhebel(A(11.9885, .3805), E, "AFB", .785, von=.785, bis=-.785, titel="AFB: Sollgeschwindigkeit, hinten 0, vorn 230 km/h")); L(11.934, .352, "vsoll", 4, -10)
    f = A(12.076, .348); f.dreh(E["pult_rand"], 0, 0, [(19, 0), (19, 1.6), (17, 2.6), (0, 2.6)], 22, False); m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.dreh(E["griff_dunkel"], 0, 0, [(15, 0), (14, 11), (12, 13), (0, 13)], 20); g.kasten(E["griff_dunkel"], 0, 4, 9, 36, 2, 20, 2.5); g.kasten(E["rot"], 0, 17, 9.2, 8, 6, 20.3, 1.5); T.append(("Richtungsschalter", m, (f.p(0, 0, 2.6), f.R), dict(achse="z", von=.8, bis=-.8, stand=0.0, stufen=[[-1, .8], [0, 0.0], [1, -.8]], titel="Richtungsschalter: rückwärts, 0, vorwärts"))); L(12.076, .348, "richtung", 0, -27)
    T.append(fahrhebel(A(12.0265, .233), E, "Fahrschalter", .785, von=.785, bis=-.785, titel="Zugkraftsteller: hinten 0, vorn volle Zugkraft")); L(11.974, .203, "fahren", 2, -12)
    for y, art, n in ((.105, "platt", "makro"), (.052, "platt", "pult"), (-.053, "kugel", "sand"), (-.108, "platt", "raum")): knebel(A(12.183, y), E, art); L(12.183, y, n, 0, -20)
    for y in (.145, 0.0, -.147): klammer(A(12.152, y), E)
    T.append(fahrhebel(A(12.0235, -.247), E, "Zugbremse", -.74, kopf=17.5, silber=True, von=-.74, bis=.80, titel="Führerbremshebel: vorn Fahren, hinten Voll- und Schnellbremse")); L(11.969, -.214, "bremse", 2, -14)
    drehknopf(A(12.142, -.283), E, "schwarz", 0, 10); taster(A(12.132, -.330), E, "weiss", 8.5); drehknopf(A(12.094, -.427, -24), E, "grau", 25); drehknopf(A(11.995, -.573, -38), E, "grau", -20); taster(A(11.959, -.607, -40), E, "weiss"); drehknopf(A(11.929, -.646, -42), E, "hell", 15); L(12.142, -.283, "ep", 0, -21); L(12.132, -.330, "sifa", 0, -20); L(12.094, -.427, "wischer", 0, -25, -24); L(11.995, -.573, "signal", 0, -25, -38); L(11.959, -.607, "scheibe", 0, -22, -40); L(11.929, -.646, "fern", 0, -25, -42)


# ======================================================================= Unterbau
YF = .255                             # halbe Breite des Fußraums


def unterbau(mb, E, T):
    """Dunkle Schrankfronten unter der Platte, zurückgesetzt; Fußraum mit Pedalplatte; Schubkästen mit Griffen."""
    D, F, S = E["pult_unten"], E["fuge"], E["edelstahl"]; zo = 2.020; K = kurve(KANTE, 40); q = np.gradient(K, axis=0); q /= np.linalg.norm(q, axis=1, keepdims=True); q = np.column_stack([-q[:, 1], q[:, 0]]); q *= np.where(q[:, :1] > 0, 1, -1); V = K + q * .100; V = V[V[:, 1] > YF - .02]
    for s in (1, -1):
        P = np.vstack([[(12.575, YF), (V[0, 0] + .018, YF)], V[1:], [(11.885, .690), (12.000, .860), (12.070, .950)]]) * [1, s]; P = bau.fillet_path(P, .018, 3); G = np.array([np.column_stack([P, np.full(len(P), z)]) for z in (FB, zo)]); _netz(mb, G, D, (11.0, s * .45, 1.7)) if False else senkrecht(mb, D, [tuple(p) for p in P], FB, zo, (11.55, s * .30))
        a, b = V[3] * [1, s], V[-1] * [1, s]; r = (b - a) if s < 0 else (a - b); l = np.linalg.norm(r) * 1000; r = r / np.linalg.norm(r); o = (a + b) / 2; n = np.array([-abs(r[1]), r[0] * np.sign(r[1]) * 1.0]); n = np.array([r[1], -r[0]]); n = n if n[0] < 0 else -n; f = Fl(mb, [o[0], o[1], FB], [r[0], r[1], 0], [n[0], n[1], 0])          # Schubkästen
        for b0, b1 in ((70, 340), (346, 560), (566, 735)): f.kasten(D, 0, (b0 + b1) / 2, l * .84, b1 - b0 - 6, 0, 16, 3); f.rohr(S, [(-45, b1 - 34, 16), (-45, b1 - 34, 40), (45, b1 - 34, 40), (45, b1 - 34, 16)], 4.5, 8)
    x0, x1 = 12.10, 12.575; mb.add(np.array([[x1, -YF, FB], [x1, YF, FB], [x1, YF, zo], [x1, -YF, zo]]), [(0, 1, 2, 3)], E["pult_dunkel"], flip_to=np.tile([-1.0, 0, 0], (4, 1))); mb.add(np.array([[12.18, -YF, 2.012], [12.18, YF, 2.012], [x1, YF, 2.012], [x1, -YF, 2.012]]), [(0, 1, 2, 3)], E["pult_dunkel"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
    w = math.radians(24); R = np.array([[0, -math.sin(w), -math.sin(w)]]); f = Fl(mb, [12.205, 0, FB + .040], [0, -1, 0], [-math.sin(w), 0, math.cos(w)]); f.kasten(E["riffel"], 0, 175, 470, 350, -14, 0, 4); [f.kasten(E["griff_dunkel"], a, 175, 6, 340, 0, 2) for a in np.arange(-220, 221, 22)]
    m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.kasten(E["griff_dunkel"], 0, -60, 190, 118, 0, 9, 2); g.kasten(S, 0, -124, 190, 10, 0, 11, 2); [g.kasten(E["pult_dunkel"], a, -60, 5, 108, 9, 10.5) for a in np.arange(-80, 81, 20)]; T.append(("Sifa_Pedal", m, (f.p(-40, 285, 8), f.R), dict(achse="x", von=0.0, bis=.10, stand=0.0, titel="Sifa-Pedal")))
    for a in (110, 190): f.dreh(E["griff_dunkel"], a, 215, [(26, 0), (26, 10), (22, 15), (0, 16)], 18)          # Fußtaster Makrofon und Sanden


def baue(mb, E):
    """Ganzes Pult; Rückgabe (Vorderkante der Haube, bewegliche Teile (Name, Netz, (Ort, Achsen), Angaben))."""
    T = []; L = koerper(mb, E); fronten(mb, E, T); bedienteile(mb, E, T); unterbau(mb, E, T); return L, T
