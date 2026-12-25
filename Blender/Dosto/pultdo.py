"""Führerpult des Steuerwagens DBpbzfa 766.0: Platte, fünf geneigte Tafeln, Abdeckung, Geräte, Hebel, Unterschränke und Fußraum.

Alle Lagen stammen aus einer Zwei-Bild-Auswertung von Bildern des Originalplatzes (Maßstab aus den 10,4-Zoll-Schirmen); die Höhe des Grats
ist auf Außenfotos abgestimmt (2,53 m über Schienenoberkante). Koordinaten im Wagen: x nach vorn, y nach links, z nach oben, Meter.
Auf den Teilflächen wird in Millimetern gezeichnet: a nach rechts, b nach oben (auf der Platte nach vorn), h aus der Fläche heraus."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

import flaechendo as FL
import bau
import massedo as MA
import pultbilder as PB
from bau import MeshBuilder, add_box, add_lathe, extrude_2d, flat_shape, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, tube
from sitze612 import gitter

Z_ = np.array([0, 0, 1.0])
Z_B = 1.340                           # Fußboden, eben bis nach vorn (DB-Zeichnung)
KAMERA = np.array([11.6305, -.0147, 2.8034])          # Standpunkt der Vorlage, von dort sind Punkte der Platte eingemessen
Z_PL, STEIG = 2.239, .042             # Höhe der Platte an der Vorderkante, Anstieg nach vorn
ECKEN = np.array([(12.0578, 1.0541), (12.6219, .4984), (12.7768, .2232), (12.7764, -.2050), (12.5554, -.5874), (12.1929, -.8198)])          # Unterkanten der Tafeln im Grundriss, links nach rechts
TAFELN = dict(radio=(0, 605), links=(1, 158), mitte=(2, 224), ebula=(3, 231), mano=(4, 181))          # Nummer, Abstand der Mitte a = 0 von der linken Ecke in mm
Z_T, H_T, TAU = 2.280, .229, math.radians(22.967)          # Tafeln: Unterkante, Höhe in der Fläche, Neigung
Z_GRAT, Z_RAND, TIEF = 2.531, 2.293, .056          # Grat, Rand an der Scheibe, Abstand der Verkleidung von der Kopfhaut
KANTE = [(12.0365, 1.0325), (12.074, .940), (12.112, .840), (12.142, .760), (12.162, .697), (12.190, .622), (12.206, .575), (12.218, .516), (12.237, .424), (12.253, .353), (12.269, .254), (12.283, .097), (12.283, -.010), (12.282, -.117), (12.276, -.222), (12.268, -.325), (12.252, -.424), (12.233, -.516), (12.213, -.604), (12.188, -.685), (12.1660, -.750), (12.1580, -.7760)]
BLENDE = [(1.04, 100), (.69, 98), (.61, 95), (.515, 86), (.415, 72), (.26, 64), (.10, 58), (0, 51), (-.17, 55), (-.28, 59), (-.34, 70), (-.44, 77), (-.49, 84), (-.54, 90), (-.63, 98), (-.80, 98)]          # Höhe der Blende unter der Platte in mm über y
D_KEHLE = [.030, .012, .010, .010, .014, .045]          # Abstand der Kehle vor den Tafelunterkanten


def z_platte(x): return Z_PL + STEIG * (np.asarray(x, float) - 12.28)


def auf_platte(x, y):
    """Punkt der geneigten Platte zu einer Messung auf der Höhe Z_PL (gleiche Sichtlinie der Vorlage)."""
    c = KAMERA; h = c[2] - Z_PL; t = (h + STEIG * (12.28 - c[0])) / (h + STEIG * (x - c[0])); q = c[:2] + t * (np.array([x, y], float) - c[:2]); return np.array([q[0], q[1], float(z_platte(q[0]))])


class Fl:
    """Zeichenfläche in Millimetern auf einer Ebene mit Ursprung o, Richtung r (rechts) und Normale n."""

    def __init__(self, mb, o, r, n): self.mb, self.o = mb, np.asarray(o, float); self.n = np.asarray(n, float) / np.linalg.norm(n); r = np.asarray(r, float); r = r - self.n * (r @ self.n); self.r = r / np.linalg.norm(r); self.u = np.cross(self.n, self.r); self.R = np.column_stack([self.r, self.u, self.n]); self.to = plane_map(self.o, self.r / 1000, self.u / 1000, self.n / 1000)

    def p(self, a, b, h=0.0): return self.o + (self.r * a + self.u * b + self.n * h) / 1000

    def neu(self, a, b, h=0.0, w=0.0, mb=None): R = self.R @ rot_z(w); return Fl(mb or self.mb, self.p(a, b, h), R[:, 0], self.n)

    def kasten(self, mat, a, b, w, hh, t0, t1, r=0.0, dreh=None): add_box(self.mb, mat, (w / 1000, hh / 1000, (t1 - t0) / 1000), self.p(a, b, (t0 + t1) / 2), r=r / 1000, rot=self.R if dreh is None else self.R @ dreh)

    def dreh(self, mat, a, b, prof, seg=16, glatt=True, R=None, h=0.0): add_lathe(self.mb, mat, [(q / 1000, t / 1000) for q, t in prof], seg, mat4(self.R if R is None else self.R @ R, self.p(a, b, h)), smooth=glatt)

    def flach(self, mat, geom, h=0.0, uv=None): flat_shape(self.mb, mat, geom, self.to, h, normal=self.n, uv_fn=uv)

    def koerper(self, mat, geom, t0, t1, seite=None, deckel=True):
        """Prisma ohne Rückseite."""
        q = lambda P, h: self.to(P, np.asarray(h, float) + t0); extrude_2d(self.mb, seite or mat, geom, t1 - t0, q, caps=False)
        if deckel: self.flach(mat, geom, t1)

    def schild(self, E, name, geom, h, versatz=(0, 0)): self.flach(E["schilder"], geom, h, lambda ab: E["bogen"].uv(name, np.asarray(ab) - versatz))

    def schraube(self, mat, a, b, r=4.6, h=0.0): self.dreh(mat, a, b, [(0, 1.0 + h), (r * .8, 1.0 + h), (r, h)], 10, False)

    def rohr(self, mat, pts, r, seg=8, caps=True): tube(self.mb, mat, np.array([self.p(*q) for q in pts]), r / 1000, seg, caps=caps)


# ======================================================================= Kurven
def _rechts(i): d = ECKEN[i + 1] - ECKEN[i]; return d / np.linalg.norm(d)
def _hin(r): return np.array([r[1], -r[0]])          # waagerechte Richtung zum Führer


def ecken_versetzt(d):
    """Tafelecken im Grundriss um d (je Ecke) zum Führer hin versetzt."""
    d = np.broadcast_to(np.asarray(d, float), (6,)); P = []
    for i in range(6):
        a, b = _hin(_rechts(max(i - 1, 0))), _hin(_rechts(min(i, 4))); m = (a + b) / np.linalg.norm(a + b); P.append(ECKEN[i] + m * d[i] / (m @ a))
    return np.array(P)


def tafel(mb, name):
    """Zeichenfläche einer Tafel, a = 0 an der eingemessenen Mitte, b = 0 an der Unterkante."""
    i, a0 = TAFELN[name]; r = _rechts(i); h = _hin(r); n = np.array([*(h * math.cos(TAU)), math.sin(TAU)]); return Fl(mb, [*(ECKEN[i] + r * a0 / 1000), Z_T], [*r, 0], n)


def umriss_tafel(name, fuge=1.6):
    """Umriss in mm: An den Knicken laufen die Tafeln nach oben auseinander."""
    i, a0 = TAFELN[name]; l = np.linalg.norm(ECKEN[i + 1] - ECKEN[i]) * 1000; H = H_T * 1000 + 6; w = lambda k: 0.0 if k in (0, 5) else math.tan(.5 * math.acos(np.clip(_rechts(k - 1) @ _rechts(k), -1, 1))) * math.sin(TAU); return Polygon([(-a0 + fuge, 0), (l - a0 - fuge, 0), (l - a0 - fuge + H * w(i + 1), H), (-a0 + fuge - H * w(i), H)])


def _bogenlaenge(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def teile(P, n):
    """n Punkte gleichen Abstands auf einem Linienzug."""
    P = np.asarray(P, float); t = _bogenlaenge(P); s = np.linspace(0, t[-1], n); return np.column_stack([np.interp(s, t, P[:, k]) for k in range(P.shape[1])])


def _quer(P):
    """Einheitsrichtung quer zum Linienzug im Grundriss, zum Führer hin (Zug läuft von links nach rechts)."""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); return np.column_stack([d[:, 1], -d[:, 0]])


def vorderkante(n=64):
    P = np.array(KANTE); t = _bogenlaenge(P); s = np.linspace(0, t[-1], n); from form612 import pchip; return np.column_stack([pchip(t, P[:, 0])(s), pchip(t, P[:, 1])(s)])


def innenriss(z, tief=TIEF):
    """Umriss der Verkleidung im waagerechten Schnitt."""
    y = np.linspace(0, 1, 60) ** .6 * float(FL.breite(z)); x = FL.kopf_x(np.minimum(y, float(FL.breite(z)) - 1e-4), np.full(60, z)); P = np.column_stack([x, y]); P = np.vstack([P, [[11.0, P[-1, 1]]]]); return Polygon(np.vstack([P, (P * [1, -1])[::-1]])).buffer(0).buffer(-tief)


def grat(n=56):
    """Vorderkante des Grats im Grundriss, geglättet; am linken Ende steht er weiter vor der Tafel (Mulde für den Handapparat)."""
    T = ecken_versetzt(-H_T * math.sin(TAU) + np.array([.042, .012, .010, .010, .010, .012])); return teile(bau.fillet_path(T, .30, 8), n)


def abdeckung():
    """Punktfeld der blauen Abdeckung: je Spalte Lippe, Grat und Abfall bis zur Verkleidung unter der Scheibe."""
    R = grat(); D = -_quer(R); G = innenriss(Z_RAND, TIEF - .006).exterior; Q = []
    for p, d in zip(R, D):
        s = G.intersection(LineString([p, p + d * 1.5])); L = min(np.linalg.norm(np.array(q.coords[0]) - p) for q in getattr(s, "geoms", [s])); f = np.linspace(0, 1, 9)[1:]; b = np.column_stack([(1 - f) ** 3, 3 * f * (1 - f) ** 2, 3 * f * f * (1 - f), f ** 3]); s0 = .050; K = np.array([(s0, Z_GRAT - .0015), (s0 + .34 * (L - s0), Z_GRAT - .012), (s0 + .70 * (L - s0), Z_RAND + .075), (L, Z_RAND)]); S = np.vstack([[(.060, 2.4885), (.008, 2.4885), (.0015, 2.4910), (0, 2.4970), (0, 2.5070), (.0045, 2.5190), (.015, 2.5275), (.031, Z_GRAT), (s0, Z_GRAT - .0015)], b @ K]); Q.append(np.column_stack([p + S[:, :1] * d, S[:, 1]]))
    return R, D, np.array(Q)


def _seitlich(x, y, z):
    """Seitenlage höchstens bis knapp hinter die Verkleidung, damit nichts im Seitenfenster steht."""
    g = float(FL.kopf_y(np.array(x), np.array(z))) - TIEF + .006 if abs(y) > 1.0 else 9.0; return min(g, max(-g, y))


def pultende(s):
    """Oberer Endpunkt des Grats, Richtung nach vorn und nach außen am linken (s = 1) oder rechten (-1) Pultende, im Grundriss."""
    k = 0 if s > 0 else -1; R = grat(); d = -_quer(R)[k]; return R[k], d, np.array([d[1], -d[0]]) * -s


# ======================================================================= Blauer Körper
def wange(mb, mat, C, e, dicke, naht, r=.020, r1=.008):
    """Abgerundete Wange am Pultende. C: Randlinie in der Endebene (n, 3), e: Richtung nach außen, dicke(z) in Metern, naht: Punkte, an denen die Abdeckung anstößt."""
    e = np.asarray(e, float); d = np.gradient(C, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); q = np.cross(d, e); m = C.mean(0); q = -q if ((m - C) * q).sum() < 0 else q; w = np.maximum(dicke(C[:, 2]) - r, .012)[:, None]
    F = np.array([C + q * r1 * (1 - math.sin(t)) + e * r1 * (1 - math.cos(t)) for t in (0.0, .8, math.pi / 2)] + [C + e * w + q * r * (1 - math.cos(t)) + e * r * math.sin(t) for t in (0.0, .5, 1.05, math.pi / 2)]); k = len(C) // 2; gitter(mb, F, mat, None, (False, False), 1.0 if np.cross(F[2, k] - F[0, k], d[k]) @ (C[k] - m) > 0 else -1.0)
    for v in (1.0, -1.0): gitter(mb, np.array([C[naht], F[0][naht]]), mat, None, (False, False), v)          # Grund der Fuge zwischen Abdeckung und Wange
    for P, n in ((F[0], -e), (F[-1], e)):          # Stirnflächen
        x = P[-1] - P[0]; x[2] = 0; x /= np.linalg.norm(x); eb = np.column_stack([(P - P[0]) @ x, P[:, 2]]); flat_shape(mb, mat, Polygon(eb), lambda ab, h, P=P, eb=eb: P[np.linalg.norm(eb[None] - ab[:, None], axis=2).argmin(1)], normal=n)


def koerper(mb, E):
    """Platte, Kehle, Tafeln, Grat, Abdeckung, Blende und Wangen."""
    B = E["pult_blau"]; K = ecken_versetzt(D_KEHLE); V = vorderkante(); q = _quer(V); n_pl = np.array([-STEIG, 0, 1.0]) / math.hypot(1, STEIG)
    # Platte bis zur Rundung an der Vorderkante, Kehle zu den Tafeln hinauf
    r = .012; innen = V - q * r; g = Polygon(np.vstack([K, innen[::-1]])).buffer(0); flat_shape(mb, B, g, lambda ab, h: np.column_stack([ab, z_platte(ab[:, 0])]), normal=n_pl)
    for i in range(5):
        t = np.linspace(0, 1, 9 if i in (0, 4) else 4)[:, None]; a, b = K[i] + (K[i + 1] - K[i]) * t, ECKEN[i] + (ECKEN[i + 1] - ECKEN[i]) * t; h = _hin(_rechts(i)); z = z_platte(a[:, 0]); Q = np.array([np.column_stack([a + h * .007, z]), np.column_stack([a + h * .002, z + .0022]), np.column_stack([a - (a - b) * .20, z + .010]), np.column_stack([b + h * .0015, np.full(len(b), Z_T - .004)]), np.column_stack([b, np.full(len(b), Z_T)])]); gitter(mb, Q, B, None, (False, False), 1.0 if np.cross(Q[1, 0] - Q[0, 0], Q[0, 1] - Q[0, 0]) @ [*h, .5] > 0 else -1.0)
    # Tafeln mit schwarzen Stoßfugen
    for k in TAFELN: f = tafel(mb, k); u = umriss_tafel(k); f.flach(E["pult_tafel"], u); f.flach(E["fuge"], u.buffer(4, join_style=2), -2.0)
    # Blende: Rundung, senkrechte Fläche, untere Rundung, Unterseite
    z = z_platte(V[:, 0]); h = np.interp(V[:, 1], [a for a, _ in BLENDE][::-1], [b for _, b in BLENDE][::-1]) / 1000; z = z[:, None]; h = h[:, None]; G = [np.hstack([innen, z])] + [np.hstack([V - q * r * (1 - math.sin(t)), z - r * (1 - math.cos(t))]) for t in (.5, 1.05, math.pi / 2)] + [np.hstack([V, z - h * .5]), np.hstack([V - q * .001, z - h + .010]), np.hstack([V - q * .004, z - h + .003]), np.hstack([V - q * .012, z - h]), np.hstack([V - q * .060, z - h + .002])]; G = np.array(G); m = len(V) // 2; gitter(mb, G, B, None, (False, False), 1.0 if np.cross(G[4, m] - G[3, m], G[3, m + 1] - G[3, m]) @ [*q[m], 0] > 0 else -1.0)
    # halbrunde Lasche unter der Blende rechts
    i = int(np.argmin(np.abs(V[:, 1] + .445))); u = [(56 * math.cos(t), -17 * math.sin(t)) for t in np.linspace(0, math.pi, 15)]; Fl(mb, [*V[i], float(z[i, 0] - h[i, 0])], [*(V[i + 1] - V[i]), 0], [*q[i], 0]).koerper(B, Polygon([(56, 6)] + u + [(-56, 6)]), -16, .4)
    # Abdeckung mit Grat; Wangen führen den Querschnitt an beiden Enden bis zur Blende hinunter
    R, D, Q = abdeckung(); Q[..., 1] = [[_seitlich(*p) for p in q_] for q_ in Q]; m = len(R) // 2; gitter(mb, Q, B, None, (False, False), 1.0 if np.cross(Q[m + 1, 8] - Q[m, 8], Q[m, 9] - Q[m, 8])[2] > 0 else -1.0)
    for k, s, ub in ((0, -1, -.090), (-1, 1, -.146)):
        d = np.array([*D[k], 0]); e = np.array([d[1], -d[0], 0]) * s; o = np.array([*R[k], 0]); lippe = Q[k, 3:]; zu = 2.128; hint = [(ub, zu), (ub - .002, 2.170), (ub, 2.225), (ub * .86, 2.285), (ub * .45, 2.390), (ub * .12, 2.468)]; C = np.vstack([[o + d * u + Z_ * z for u, z in hint], lippe, [o + d * ((lippe[-1] - o) @ d) + Z_ * zu]]); i0 = len(mb.verts); wange(mb, B, C, e, lambda z: np.interp(z, [2.128, 2.24, 2.50], [.115, .105, .056]), slice(len(hint), -1))
        for v in mb.verts[i0:]: v[1] = _seitlich(*v)
    # Unterseite der Platte
    g = Polygon(np.vstack([innen, [(12.60, -1.0), (13.0, -.6), (13.0, .6), (12.60, 1.1)]])).buffer(0); flat_shape(mb, E["innen_dunkel"], g, lambda ab, h: np.column_stack([ab, np.full(len(ab), 2.186)]), normal=(0, 0, -1.0))


# ======================================================================= Schalter und Hebel
KUGEL = lambda r, n=7: [(r * math.sin(t), r - r * math.cos(t)) for t in np.linspace(.35, math.pi, n)]


def kipp(f, E, a, b, art="platt", neig=16):
    """Kippschalter im Rahmen: platter Griff, breiter Quergriff oder Kugelgriff; neig in Grad nach vorn."""
    S = E["griff_schwarz"]; R = rot_x(-math.radians(neig)); c = lambda h: f.p(a, b) + f.R @ (R @ np.array([0, 0, h / 1000])); [f.kasten(E["innen_dunkel"], a + u, b + v, w, h, 0, 2.6) for u, v, w, h in ((-12.4, 0, 2.6, 48), (12.4, 0, 2.6, 48), (0, 23.4, 24, 2.4), (0, -23.4, 24, 2.4))]
    if art == "kugel": tube(f.mb, S, np.array([c(-4), c(34)]), .0046, 8); add_lathe(f.mb, S, [(r / 1000, h / 1000) for r, h in [(5, 0)] + KUGEL(14.5)], 14, mat4(f.R @ R, c(27)))
    elif art == "quer": add_box(f.mb, S, (.010, .006, .034), c(12), r=.0015, rot=f.R @ R); add_box(f.mb, S, (.030, .010, .026), c(38), r=.003, rot=f.R @ R)
    else: add_box(f.mb, S, (.0125, .0065, .046), c(17), r=.0018, rot=f.R @ R)


def trommel(f, mat, a, l, hoch, b=0.0, w=18):
    """Fester Schlitzbogen eines Hebels: Kreisabschnitt der Länge l, der um hoch über die Platte ragt. Rückgabe Tiefe der Drehachse."""
    R = ((l / 2) ** 2 + hoch ** 2) / (2 * hoch); d = R - hoch; t0 = math.asin(l / 2 / R); t = np.linspace(-t0, t0, 13); g = Polygon([(R * math.sin(q), R * math.cos(q) - d) for q in t]); o = f.p(a - w / 2, b); extrude_2d(f.mb, mat, g, w / 1000, plane_map(o, f.u / 1000, f.n / 1000, f.r)); return d


def hebel(f, E, a, b, tiefe, lang, art, name, von, bis, stand, **k):
    """Beweglicher Hebel: Drehachse tiefe mm unter der Platte. Rückgabe (Name, Netz, Achsrahmen, Angaben)."""
    m = MeshBuilder(); o = f.p(a, b, -tiefe); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); S = E["griff_schwarz"]; r0 = tiefe - 6; g.rohr(E["edelstahl"], [(0, 0, r0), (0, 0, lang - 4)], k.get("dick", 5.4), 10)
    if art == "kugel": r = k.get("r", 21); g.dreh(S, 0, 0, [(7.5, lang - 9), (7.5, lang)] + [(q, h + lang - 2) for q, h in KUGEL(r, 9)], 20)
    else: P, F = _griff(lang); m.add(P, F, S, flip_to=P - P.mean(0))
    return name, m, (o, f.R), dict(achse="x", von=von, bis=bis, stand=stand, **{q: v for q, v in k.items() if q in ("titel", "stufen")})


def _griff(l):
    """Kantiger Griff des E-Bremshebels: unten schmal, oben breit mit schräger Kante; Punkte, Flächen."""
    R = [(10, 8, l - 14), (13, 10, l - 6), (18, 11, l + 34), (17, 9, l + 41)]; P = np.array([[s * x, t * y, z] for x, y, z in R for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float) / 1000; F = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(3) for j in range(4)] + [(12, 13, 14, 15), (3, 2, 1, 0)]; return P, F


def zeiger(n, f, a, b, h, mat, uv, form, name, skala, stand, **k):
    """Zeiger als eigenes Bauteil: form = Umrisse (mm) in Richtung +a bei Wert 0; skala = [[Wert, Winkel]] relativ zur Nullstellung."""
    m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); w0 = math.radians(n); c, s = math.cos(w0), math.sin(w0)
    for q in form: q = affinity.affine_transform(q, [c, -s, s, c, 0, 0]); g.flach(mat, q, 0, lambda ab: uv(len(ab)))
    return name, m, (f.p(a, b, h), f.R), dict(achse="y", skala=[[float(v), round(math.radians(w), 5)] for v, w in skala], stand=round(math.radians(np.interp(stand, [v for v, _ in skala], [w for _, w in skala])), 5), wert=stand, **k)


# ======================================================================= Schaltplatten auf der Platte
def _auf(mb, x, y, ex):
    """Zeichenfläche auf der Pultplatte mit Ursprung an der eingemessenen Stelle."""
    n = np.array([-STEIG, 0, 1.0]); return Fl(mb, auf_platte(x, y), [ex[0], ex[1], 0], n)


def platte_oben(mb, E, T):
    D, S, G = E["pult_geraet"], E["griff_schwarz"], E["silber"]; 
    def plan(f, name, pts, t=2.2): g = Polygon(pts); u = box(*E["bogen"].bereich(name)); f.koerper(D, g, -1, t, deckel=False); f.schild(E, name, g.intersection(u), t); q = g.difference(u.buffer(1e-6)); q.area > 1 and f.flach(D, q, t)
    def rund(f, a, b, feld, r=12.5, seg=18, h=12):          # Leuchttaster mit Bild aus dem Anzeigenbogen
        f.dreh(S, a, b, [(r + 1.6, 2), (r + 1.6, h - 1), (r, h)], seg); f.flach(E["funk"], Point(a, b).buffer(r, 6), h, lambda ab: PB.feld_uv(feld, (np.asarray(ab) - (a, b)) / (2 * r) + .5))
    # ---- linke Schalterplatte
    f = _auf(mb, 12.330, .797, (.5439, -.8391)); plan(f, "links", PB.P_LINKS); K = PB.KIPP_LINKS; [kipp(f, E, *K[k], art, n) for k, art, n in (("verdichter", "platt", 18), ("luefter", "platt", 18), ("stromabnehmer", "quer", 20), ("hauptschalter", "platt", 20), ("frei", "platt", 6), ("wachsam", "kugel", 8))]
    f.kasten(S, 111, -146, 32, 34, 2, 7, 1.5); f.dreh(S, 111, -146, [(0, 13), (10.5, 12.6), (12.5, 10), (12.5, 7)], 18); f.dreh(S, 325, -72, [(20.5, 2), (20.5, 6), (18, 8), (0, 8)], 20); g = f.neu(325, -72, 8, math.radians(-38)); g.kasten(S, 0, 1, 11, 38, 0, 17, 2.5); g.kasten(E["weiss"], 0, 12, 8, 14, 16.9, 17.4)
    # ---- mittlere Schalterplatte mit Türwahlschalter, Leuchttastern und den beiden Fahrplanhaltern
    f = _auf(mb, 12.700, -.060, (0, -1)); plan(f, "mitte", PB.P_MITTE); K = PB.KIPP_MITTE; [kipp(f, E, *K[k], art, n) for k, art, n in (("zuglicht", "platt", 16), ("sand", "kugel", 14), ("loesen", "platt", 14), ("helligkeit", "platt", 14), ("spitzenlicht", "platt", 24), ("pultlicht", "platt", 22))]
    f.dreh(S, -166, -20, [(23, 2), (22, 5), (15, 7), (0, 7)], 22); g = f.neu(-166, -20, 7, math.radians(4)); g.kasten(S, 0, 4, 9, 66, 0, 16, 3); f.kasten(S, 153, 7, 37, 88, 2, 5, 1.5); rund(f, 153, 31, "notruf"); rund(f, 153, -17, "fis"); f.kasten(S, 197, -22, 30, 44, 2, 5, 1.5); f.dreh(S, 197, -17, [(13.5, 5), (13.5, 10), (12, 11)], 18); f.flach(E["funk"], Point(197, -17).buffer(12, 6), 11.2, lambda ab: PB.feld_uv("blau", np.full((len(ab), 2), .5)))
    for a in (-139.5, 44.5): f.kasten(S, a, -66, 30, 22, 2, 9); f.kasten(S, a, -88, 30, 66, 9, 11.4, .8); f.kasten(S, a, -120.4, 30, 2.4, 3, 11.4, .8)
    # ---- Fahrschalter, Blinddeckel, Richtungsschalter
    f = _auf(mb, 12.500, .270, (0, -1)); plan(f, "gas", [(25, 57), (74, 57), (78, -70), (32, -70)]); f.koerper(D, Polygon([(-110, 53), (-63, 53), (-55, -70), (-103, -70)]).buffer(-3).buffer(3, quad_segs=2), -1, 2); d = trommel(f, S, 34, 122, 18, -6, 17); T.append(hebel(f, E, 34, -6, d, d + 62, "kugel", "Fahrschalter", -.52, .40, .36, r=20, titel="Fahrschalter: vorn volle Zugkraft (Z), hinten 0"))
    f = _auf(mb, 12.690, .210, (0, -1)); [f.schraube(G, a, b, 4.6) for a in (-34, 34) for b in (-28, 28)]; f.dreh(S, 0, 0, [(26, 0), (26, 3), (23.5, 5.5), (20, 6), (0, 6)], 24); f.dreh(G, 0, 0, [(24.6, 3.6), (24.2, 5.2), (22.8, 5.6)], 24); m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.dreh(S, 0, 0, [(17, 0), (16, 12), (13, 14), (0, 14)], 20); g.kasten(S, 0, 9, 9, 34, 4, 17, 2.5); g.kasten(E["weiss"], 0, 20, 2.4, 9, 16.9, 17.3); T.append(("Fahrtrichtung", m, (f.p(0, 0, 6), f.R), dict(achse="y", von=.96, bis=-.96, stand=0.0, stufen=[[-1, .96], [0, 0.0], [1, -.96]], titel="Richtungsschalter: rückwärts, 0, vorwärts")))
    # ---- Führerbremshebel und E-Bremshebel
    f = _auf(mb, 12.500, -.400, (0, -1))
    for name, a0, a1, e0, e1, hx, ti, art, st in (("Zugbremse", -106, -111, -61, -78, -77, "Führerbremshebel: vorn Füllen und Fahren, hinten Vollbremse und Schnellbremse", "kugel", -.33), ("EBremse", -30, -37, 24, -3, 0, "Hebel der elektrischen Bremse: vorn 0, hinten Vollbremse", "griff", -.36)):
        plan(f, name.lower(), [(a0, 83), (e0, 83), (e1, -90), (a1, -90)]); w = math.atan2(e0 - e1, 173) * .5; g = f.neu(hx, -4, 0, -w); d = trommel(g, S, 0, 164, 24, 0, 18); T.append(hebel(g, E, 0, 0, d, d + 108, art, name, -.40, .52, st, r=19.5, titel=ti))
    f.dreh(G, 31, -78, [(17, 0), (17, 2.5), (15.5, 3.6), (10.5, 3.6), (10, 1.5)], 22); f.dreh(S, 31, -78, [(10, 1.5), (0, 1.5)], 14); f.dreh(S, 82, -72, [(22, 0), (22, 2.5), (19, 4.5), (12, 5)], 22); f.dreh(E["edelstahl"], 82, -72, [(12, 4), (11.5, 7), (0, 7)], 16); g = f.neu(82, -72, 7, math.radians(-25)); g.kasten(E["edelstahl"], 0, 0, 3, 15, 0, 26, .8); g.dreh(E["edelstahl"], 0, 0, [(0, -2.0), (11, -2.0), (11, 2.0), (0, 2.0)], 14, False, R=rot_y(math.pi / 2), h=32)
    # ---- Zusatzbremse und LZB/PZB-Schalter
    f = _auf(mb, 12.330, -.580, (0, -1)); plan(f, "direkt", [(-63, 37), (-20, 37), (-24, -40), (-67, -40)]); d = trommel(f, S, -29, 74, 14, -1, 15); T.append(hebel(f, E, -29, -1, d, d + 92, "kugel", "Zusatzbremse", -.52, .52, -.50, r=20, titel="Zusatzbremse: vorn lösen, hinten bremsen"))
    plan(f, "lzb", [(26, 38), (47, 38), (43, -40), (20, -40)]); f.koerper(D, box(44, -26, 60, 24), -1, 1.4); m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.kasten(E["griff_grau"], 0, 0, 9, 11, 4, 30, 2); g.kasten(E["griff_grau"], 0, 0, 13, 13, 28, 72, 3.5); T.append(("LZB", m, (f.p(52, -4, 0), f.R @ rot_y(math.radians(14))), dict(achse="x", von=-.42, bis=.42, stand=-.36, stufen=[[0, -.36], [1, .36]], titel="Störschalter PZB/LZB")))


# ======================================================================= Geräte auf den Tafeln
def _rahmen(f, E, name, aus, schirm, bild, t=11, versatz=(0, 0), r=2.0):
    """Gerät mit Front aus dem Schilderbogen und eingelassenem Schirm."""
    v = np.array(versatz); g = rrect(aus[0], aus[1], aus[2], aus[3], 3, 2); s = box(*schirm); q = lambda x: affinity.translate(x, *v); f.koerper(E["pult_geraet"], q(g), 0, t, deckel=False); f.schild(E, name, q(g.difference(s)), t, v); a0, b0, a1, b1 = schirm; a0, a1, b0, b1 = a0 + v[0], a1 + v[0], b0 + v[1], b1 + v[1]
    for P, n in (([(a0, b0), (a1, b0)], (0, 1)), ([(a0, b1), (a1, b1)], (0, -1)), ([(a0, b0), (a0, b1)], (1, 0)), ([(a1, b0), (a1, b1)], (-1, 0))): W = np.array([f.p(*P[0], t), f.p(*P[1], t), f.p(*P[1], t - 2.2), f.p(*P[0], t - 2.2)]); f.mb.add(W, [(0, 1, 2, 3)], E["fuge"], flip_to=np.tile(f.r * n[0] + f.u * n[1], (4, 1)))
    f.flach(bild[0], box(a0, b0, a1, b1), t - 2.2, (lambda ab: (np.asarray(ab) - (a0, b0)) / (a1 - a0, b1 - b0)) if bild[1] is None else (lambda ab: PB.feld_uv(bild[1], (np.asarray(ab) - (a0, b0)) / (a1 - a0, b1 - b0))))


def tafeln(mb, E, T):
    D, S = E["pult_geraet"], E["griff_schwarz"]; W = E["edelstahl"]
    # ---- linkes Anzeigegerät
    f = tafel(mb, "links"); _rahmen(f, E, "mfd", (-150, 1, 150, 221), (-116, 32, 104, 193), (E["technik"], None), 12)
    # ---- mittleres Anzeigegerät mit Zeigern, blauer Leuchttaster links daneben
    f = tafel(mb, "mitte"); v = (12, 6); sx, sy = -104, 38; _rahmen(f, E, "mfd", (-150, 1, 150, 218), (-116, 32, 95.5, 192), (E["tacho"], None), 12, v); o = np.array([-116 + v[0], 32 + v[1]]); k = np.array([211.5 / PB.TACHO[0], 160 / PB.TACHO[1]]); tm, km = o + np.array(PB.TACHO_M) * k, o + np.array(PB.KRAFT_M) * k; hell = lambda n: np.tile([(PB.KRAFT_M[0] - 36 * .7071) / PB.TACHO[0], (PB.KRAFT_M[1] + 36 * .7071) / PB.TACHO[1]], (n, 1))
    T.append(zeiger(PB.KM0, f, *tm, 10.4, E["tacho"], hell, [Polygon([(8, 2.0), (27, 1.7), (37, .7), (37, -.7), (27, -1.7), (8, -2.0)]), Point(0, 0).buffer(9.4, 7)], "Zeiger_Tacho", [(0, 0), (180, -PB.KM_JE * 180)], 0.0, titel="Geschwindigkeit in km/h")); T.append(zeiger(90, f, *km, 10.4, E["tacho"], hell, [Polygon([(42.4, 0), (45.6, 2.4), (45.6, -2.4)])], "Zeiger_Zugkraft", [(-140, 136.5), (0, 0), (70, -136.5)], 0.0, titel="Kraft je Lok in kN: positiv Zugkraft, negativ Bremskraft"))
    f.kasten(S, -198, 111, 34, 34, 0, 8, 1.2); f.dreh(S, -198, 111, [(12.8, 8), (12.8, 11), (11.6, 12)], 18); f.flach(E["funk"], Point(-198, 111).buffer(11.6, 6), 12, lambda ab: PB.feld_uv("ue", (np.asarray(ab) - (-198, 111)) / 26 + .5))
    # ---- EBuLa in seiner Halterung, Außentaster, Schwanenhalsmikrofon
    f = tafel(mb, "ebula"); f.koerper(D, rrect(-200, 14, 116, 224, 4, 2), 0, 8); _rahmen(f, E, "ebula", (-170, 18, 96, 221), (-143, 45, 60, 198), (E["ebula"], None), 14); [f.dreh(E["weiss"], a, b, [(0, 11), (5, 10.6), (6.5, 8)], 10, False) for a, b in ((-187, 217), (-190, 34), (107, 213), (104, 28))]
    f.kasten(S, -184, 186, 9, 38, 8, 16, 2); f.koerper(S, Polygon([(-194, 166), (-184, 166), (-173, 152), (-173, 86), (-184, 70), (-194, 70)]), 8, 20); f.kasten(S, 105.5, 188, 11, 36, 8, 16, 2); f.kasten(S, 105.5, 104, 7, 118, 8, 12, 1)
    f.dreh(E["weiss"], 164.5, 87.4, [(17.5, 0), (17.5, 5), (16.2, 6.5)], 24); f.schild(E, "aussen", Point(164.5, 87.4).buffer(16.2, 7), 6.5, (164.5, 87.4)); f.dreh(S, 177.4, 161.5, [(13.5, 0), (13.5, 4), (8, 8), (6, 14)], 16)
    p0, p1, p2 = f.p(177.4, 161.5, 10), f.p(177.4, 161.5, 75), np.array([12.500, -.372, 2.795]); t = np.linspace(0, 1, 26)[:, None]; c = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * (p1 + [-.010, .02, .09]) + t * t * p2; rippe = np.array([(4.9 if i % 2 else 3.9) for i in range(40)]) / 1000; hals = teile(c[:15], 40); _schlauch(mb, S, hals, rippe, 8); q = teile(c[14:], 8); _schlauch(mb, S, q, np.array([6, 8.6, 9, 9, 9.4, 12, 12.5, 8]) / 1000, 12, True)
    # ---- Druckmesser, Drehknopf, Zieleingabe
    f = tafel(mb, "mano"); Q = PB.druck_farbe
    for a, b, r, n in ((-74.6, 116.5, 64, "gross"), (72.6, 150.3, 33.5, "klein"), (184.6, 147.8, 33.5, "klein")):
        k = 1.0 if n == "gross" else .66; f.dreh(S, a, b, [(r + 14 * k, 0), (r + 14 * k, 3), (r + 9.5 * k, 4.5), (r + 9 * k, 9 * k + 2), (r + 5 * k, 12 * k + 2), (r + 1.6, 11 * k + 2), (r, 3.5)], 36 if n == "gross" else 26); f.flach(E["druck"], Point(a, b).buffer(r, 10 if n == "gross" else 7), 3.5, lambda ab, a=a, b=b, r=r, n=n: PB.druck_uv(n, (np.asarray(ab) - (a, b)) / r))
    def nadel(r, s=1.0): return [Polygon([(0, 1.5 * s), (r * .55, 1.1 * s), (r * .93, .35 * s), (r * .93, -.35 * s), (r * .55, -1.1 * s), (0, -1.5 * s)]), Polygon([(0, 1.5 * s), (0, -1.5 * s), (-r * .30, -r * .125), (-r * .36, -r * .06), (-r * .37, 0), (-r * .36, r * .06), (-r * .30, r * .125)])]
    G = [(p, PB.bar_gross(p) - PB.bar_gross(0)) for p in (0, 6, 12)]; L = [(0, 0), (12, -22.83 * 12)]; T.append(zeiger(PB.bar_gross(0), f, -74.6, 116.5, 6.0, E["druck"], lambda n: Q(1, n), nadel(62), "Zeiger_HLL", G, 5.0, titel="Hauptluftleitung in bar")); T.append(zeiger(PB.bar_gross(0), f, -74.6, 116.5, 7.6, E["druck"], lambda n: Q(0, n), nadel(62), "Zeiger_HBL", G, 9.4, titel="Hauptluftbehälterleitung in bar")); f.dreh(E["griff_rot"], -74.6, 116.5, [(0, 11), (3, 10.6), (4, 8), (4, 3.5)], 10)
    for i, a, b, w in ((1, 72.6, 150.3, 0.0), (2, 184.6, 147.8, 0.0)): T.append(zeiger(PB.bar_klein(0), f, a, b, 6.0, E["druck"], lambda n: Q(1, n), nadel(32, .75), f"Zeiger_Bremszylinder{i}", L, w, titel=f"Bremszylinder Drehgestell {i} in bar")); f.dreh(E["gelb"], a, b, [(0, 9), (2.4, 8.6), (3, 6.4), (3, 3.5)], 10)
    f.dreh(S, -29.5, 17.1, [(17.5, 0), (17.5, 13), (15, 17), (0, 18)], 12, False); f.kasten(D, 109, 45.5, 176, 66, 0, 14, 5); f.schild(E, "ft95", box(24, 15, 194, 76).difference(box(56, 32, 132, 59)), 14.2); f.flach(E["funk"], box(56, 32, 132, 59), 14.1, lambda ab: PB.feld_uv("ziel", (np.asarray(ab) - (56, 32)) / (76, 27)))
    # ---- Zugfunkgerät
    f = tafel(mb, "radio"); f.koerper(D, rrect(-172, -4, 153, 113, 4, 2), 0, 10); _rahmen(f, E, "funk", (-152, -4, 132, 113), (-100, 16, 98, 93), (E["funk"], "funk"), 20); [f.schraube(W, a, b, 5, 10) for a, b in ((-163, 88), (-163, 20), (144, 88), (144, 18))]; f.dreh(E["griff_rot"], -139, 99, [(12.6, 20), (12.6, 24), (11.6, 25)], 18); f.schild(E, "rot", Point(-139, 99).buffer(11.6, 6), 25, (-139, 99))


def _schlauch(mb, mat, P, r, seg=8, zu=False):
    """Rohr mit veränderlichem Halbmesser."""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d, [0, 1.0, .1]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(d, a); w = np.linspace(0, 2 * math.pi, seg + 1); G = P[:, None] + r[:, None, None] * (a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]); G = np.concatenate([G, np.repeat(P[-1:, None], seg + 1, 1)]) if zu else G; gitter(mb, G, mat, None, (False, True), 0.0)


def handapparat(mb, E):
    """Hörer mit Halterung links neben dem Zugfunkgerät und Wendelschnur, die über die Pultkante hängt."""
    f = tafel(mb, "radio"); S = E["griff_schwarz"]; a = -268; f.kasten(E["pult_geraet"], a, 40, 74, 205, 0, 14, 4); f.kasten(S, a, 122, 52, 26, 14, 34, 4); f.kasten(S, a, -30, 52, 22, 14, 30, 4)
    P = [(118, 44, 29), (104, 47, 31), (82, 40, 26), (60, 27, 22), (0, 25, 21), (-34, 27, 22), (-58, 38, 26), (-80, 44, 30), (-94, 40, 27)]; w = np.linspace(0, 2 * math.pi, 15); G = np.array([[f.p(a + u * .78 * np.sign(math.cos(t)) * abs(math.cos(t)) ** .6, b, (52 if abs(b) < 70 else 46) + v * .62 * np.sign(math.sin(t)) * abs(math.sin(t)) ** .6) for t in w] for b, u, v in P]); M = G.mean(1, keepdims=True); G = np.concatenate([M[:1] + (G[:1] - M[:1]) * .55 + f.u * .009, G, M[-1:] + (G[-1:] - M[-1:]) * .55 - f.u * .009]); G = np.concatenate([np.repeat(G[:1].mean(1, keepdims=True), 15, 1), G, np.repeat(G[-1:].mean(1, keepdims=True), 15, 1)]); gitter(mb, G, S, None, (False, True), 0.0)
    e = f.p(a, -104, 46); Q = [e, e + [-.012, -.004, -.030]]
    for s, y in ((0, .885), (1, .840)): c = np.array([[*e], [12.135 - .010 * s, y + .055, 2.262], [12.062 - .006 * s, y, 2.225], [12.040, y - .010, 2.120], [12.050, y - .050, 1.985], [12.070, .815, 1.930]]); wendel(mb, S, teile(bau.fillet_path(c, .07, 6), 200), .0092, .0024, .0082)


def wendel(mb, mat, P, r, d, gang):
    """Wendelschnur entlang einer Linie."""
    t = _bogenlaenge(P); n = int(t[-1] / gang); s = np.linspace(0, t[-1], n * 7 + 1); C = np.column_stack([np.interp(s, t, P[:, k]) for k in range(3)]); v = np.gradient(C, axis=0); v /= np.linalg.norm(v, axis=1, keepdims=True); a = np.cross(v, [.3, .9, .2]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(v, a); w = 2 * math.pi * s / gang; tube(mb, mat, C + r * (a * np.cos(w)[:, None] + b * np.sin(w)[:, None]), d, 4)


# ======================================================================= Unterbau
E_L = np.array([.5121, -.8589])          # Richtung der linken Schrankfläche im Grundriss, von außen zur Mitte
L_0 = np.array([12.302, .543])
YK = .295                             # halbe Breite des Fußraums
SCHRANK_AUSSEN = {1: [(12.1484, .8007), (12.110, .915)], -1: [(12.1996, -.7148), (12.187, -.790), (12.110, -.838)]}          # Grundriss der äußeren Schrankwände links und rechts


def schrankflaeche(mb, s):
    """Zeichenfläche der Schrankfront links (s = 1) oder rechts (-1); b = Höhe über Schienenoberkante in mm."""
    e = E_L * [1, s]; return Fl(mb, [L_0[0], s * L_0[1], 0], [*(e * s), 0], [-abs(e[1]), -s * e[0], 0])


def unterbau(mb, E, T):
    G, F, S, W = E["schrank_grau"], E["fuge"], E["griff_schwarz"], E["edelstahl"]; zo = 2186; zu = Z_B * 1000
    # ---- Fronten; rechts mit Nische für Wischerventil und Notbremse
    nische = Polygon([(-40, 1968), (72, 1968), (94, 1946), (94, 1588), (-160, 1588), (-182, 1610), (-182, 1775), (-62, 1954)]); f = schrankflaeche(mb, 1); f.flach(G, box(-300, zu, 254, zo)); r = schrankflaeche(mb, -1); innen = nische.buffer(-10, join_style=1); r.flach(G, box(-254, zu, 200, zo).difference(innen))
    for P in SCHRANK_AUSSEN.values():          # äußere Schrankwände: hinter der Pultkante zurückgesetzt bis zur Wand der Seitenkonsole
        for a, b in zip(P, P[1:]): V = np.array([(*a, Z_B), (*b, Z_B), (*b, zo / 1000), (*a, zo / 1000)]); mb.add(V, [(0, 1, 2, 3)], G, flip_to=np.tile([-1.0, -np.sign(a[1]) * .2, 0], (4, 1)))
    for g, st, (a, b, h) in ((f, (-53, 237, 242), (-300, -53, 2075)), (r, (118, -227, -232), (118, 200, 2089))): [g.kasten(F, q, (zu + zo) / 2, 1.6, zo - zu, 0, .5) for q in st]; g.kasten(F, (a + b) / 2, h, b - a, 1.6, 0, .5)          # Fugen der Klappen
    f.kasten(F, -4, 2076, 98, 5, 0, .8); r.kasten(F, 68, 2090, 100, 5, 0, .8)
    for g, L in ((f, ((-95, 2024), (-1, 2025))), (r, ((66, 2038), (160, 2037)))):
        for a, b in L: g.dreh(W, a, b, [(19, 0), (19, 2.4), (16.5, 3.8), (10, 3.8), (9, 1.6), (0, 1.6)], 20); g.kasten(W, a, b, 8.5, 8.5, 1.6, 3.6)
    # ---- links: sieben Drehschalter, runde Leuchte, zwei Steckdosen
    for i, (a, b, w) in enumerate(((96, 1967, 125), (31, 1849, 180), (101, 1849, 180), (171, 1852, 180), (33, 1733, 140), (103, 1735, 140), (170, 1736, -130))):
        f.kasten(S, a, b + 1, 57, 58, 0, 6, 1); f.schild(E, f"dreh{i}", box(a - 27, b - 26, a + 27, b + 26), 6.2, (a, b)); f.dreh(S, a, b - 2, [(16.5, 6), (16, 18), (13, 20), (0, 20)], 16); g = f.neu(a, b - 2, 20, math.radians(w)); g.kasten(S, 0, 6, 11, 30, -10, 3, 2); g.kasten(E["weiss"], 0, 12, 3.4, 10, 2.9, 3.3)
    f.dreh(S, 168, 1945, [(41, 0), (40, 22), (33, 26), (30, 20)], 24); f.dreh(E["leuchte_matt"], 168, 1945, [(30, 20), (18, 25), (0, 27)], 18)
    for a, b in ((102, 1628), (36, 1624)): f.kasten(S, a, b, 32, 40, 0, 14, 3); f.dreh(E["innen_dunkel"], a, b, [(11, 14), (10, 11), (0, 11)], 14)
    # ---- rechts: Nische mit Dichtwulst, Wischerplatte, Notbremshahn
    c = np.asarray(nische.exterior.coords)[:-1]; ti = 92; q = np.asarray(innen.exterior.coords)[:-1]; r.koerper(E["nische_grau"], innen, -ti, 0, deckel=False); r.flach(E["nische_grau"], innen, -ti); k = bau.fillet_path([tuple(x) for x in np.vstack([c, c[:2]])], 20, 4); k = np.vstack([k[3:-3], k[3:4]]); tube(mb, S, np.array([r.p(a, b, 3) for a, b in k]), .0085, 6, caps=False)
    r.kasten(S, -27, 1897, 98, 112, -ti, -ti + 6); r.schild(E, "wischer", box(-75, 1842, 21, 1952), -ti + 6.2, (-75, 1842)); r.dreh(W, -25, 1872, [(18, -ti + 6), (18, -ti + 34), (16, -ti + 37), (0, -ti + 37)], 20); r.kasten(W, -8, 1898, 5, 30, -ti + 12, -ti + 17, 1, rot_z(-.7)); r.dreh(S, 4, 1908, [(9, -ti + 6), (8, -ti + 24), (0, -ti + 26)], 12); r.dreh(S, -59, 1862, [(9, -ti + 6), (8, -ti + 28), (0, -ti + 30)], 12)
    r.dreh(E["griff_rot"], -27, 1793, [(33, -ti), (33, -ti + 22), (30, -ti + 26), (0, -ti + 26)], 22); m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.dreh(E["griff_rot"], 0, 0, [(26, 0), (26, 13), (22, 17), (0, 17)], 20); g.koerper(E["griff_rot"], Polygon([(-14, -10), (14, -10), (9, -128), (0, -136), (-9, -128)]), 0, 12); g.dreh(W, 0, 0, [(9, 17), (8.5, 20), (0, 20.5)], 12, False); T.append(("Notbremse", m, (r.p(-27, 1765, -ti + 27), r.R), dict(achse="y", von=0.0, bis=1.45, stand=0.0, stufen=[[0, 0.0], [1, 1.45]], titel="Notbremshahn")))
    # ---- gerundete Kanten zum Fußraum, Seitenwände, Rückwand, Fußstütze mit Sifa-Pedal
    for s in (1, -1):
        a = L_0 * [1, s] + E_L * [1, s] * .254; P = bau.fillet_path([(*(a - E_L * [1, s] * .03), 0), (12.462, s * YK, 0), (13.02, s * YK, 0)], .05, 5)[:, :2]; n = np.gradient(P, axis=0); n = np.column_stack([-n[:, 1], n[:, 0]]) * -s; n /= np.linalg.norm(n, axis=1, keepdims=True); gitter(mb, np.array([np.column_stack([P, np.full(len(P), z)]) for z in (Z_B, zo / 1000)]), G, None, (False, False), 1.0 if (np.cross([0, 0, 1.0], np.append(P[1] - P[0], 0)) @ np.append(n[0], 0)) > 0 else -1.0)
    X = lambda x: Z_B + .121 + (x - 12.56) * .205; ebene = Fl(mb, [12.56, 0, X(12.56)], [0, -1, 0], [-.205, 0, 1.0]); N = E["gummi_rippen"]; l = 1000 * .46 / math.cos(math.atan(.205)); ebene.flach(N, box(-YK * 1000, 0, YK * 1000, l)); [ebene.kasten(N, a, l / 2, 5, l, 0, 2.2) for a in np.arange(-285, 290, 19)]; V = np.array([[12.56, -YK, Z_B], [12.56, YK, Z_B], [12.56, YK, X(12.56)], [12.56, -YK, X(12.56)]]); mb.add(V, [(0, 1, 2, 3)], E["innen_dunkel"], flip_to=np.tile([-1.0, 0, 0], (4, 1))); V = np.array([[13.02, -YK, Z_B], [13.02, YK, Z_B], [13.02, YK, 2.19], [13.02, -YK, 2.19]]); mb.add(V, [(0, 1, 2, 3)], E["innen_dunkel"], flip_to=np.tile([-1.0, 0, 0], (4, 1)))
    b = lambda x: (x - 12.56) * 1000 * math.hypot(1, .205); o = box(-184, b(12.628), 146, b(12.803)); i = box(-155, b(12.656), 118, b(12.778)); ebene.koerper(W, o.difference(i), 2, 8); [ebene.schraube(W, a, y, 4.2, 8) for a in np.linspace(-171, 132, 6) for y in (b(12.642), b(12.7905))]; [ebene.schraube(W, a, b(12.7165), 4.2, 8) for a in (-171, 132)]; ebene.koerper(W, box(180, b(12.650), 225, b(12.776)).difference(box(192, b(12.668), 213, b(12.758))), 2, 7); ebene.kasten(W, 202.5, b(12.713), 19, 84, 4, 12, 2)
    m = MeshBuilder(); g = Fl(m, (0, 0, 0), (1, 0, 0), (0, 0, 1)); g.kasten(N, 0, -58, 224, 76, 0, 5, 1); g.kasten(W, 0, -103, 224, 14, 0, 9, 2); g.kasten(W, 0, -14, 224, 10, 0, 6, 1); [g.kasten(N, a, -58, 5, 72, 5, 6.4) for a in np.arange(-100, 101, 20)]; T.append(("Sifa", m, (ebene.p(-19, b(12.773), 6), ebene.R), dict(achse="x", von=0.0, bis=.10, stand=0.0, titel="Sifa-Pedal")))


def baue(mb, E):
    """Ganzes Pult; Rückgabe Liste beweglicher Teile (Name, Netz, (Ort, Achsen), Angaben)."""
    T = []; koerper(mb, E); platte_oben(mb, E, T); tafeln(mb, E, T); handapparat(mb, E); unterbau(mb, E, T); return T
