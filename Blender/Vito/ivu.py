"""Fahrscheindrucker nach dem Vorbild der IVU.ticket.box und kleine Zielanzeige auf dem Armaturenbrett.

Geräte-Koordinaten: u rechts, w zum Fahrer hin, v hoch (Netz: x = u, y = -w, z = v), Ursprung vorn unten Mitte."""
import numpy as np
from shapely.geometry import Polygon, Point, box
from shapely import affinity
from netz import *

A = np.asarray
B, L, H = .258, .284, .158                  # Breite, Tiefe, Höhe
K_ = .094                                   # Beginn der Schräge
IM = verschiebe(.300, .650, 1.030) @ drehe('z', -40) @ rahmen((0, 0, 0), (1, 0, 0), (0, 1, 0))          # Lage im Wagen, zum Fahrer gedreht
NEIG = np.degrees(np.arctan2(K_ - .004, H - .006))
SM = rahmen((0, .002 + (K_ - .004) / 2, .003 + (H - .006) / 2), (1, 0, 0), (0, K_ - .004, H - .006))                                                 # Ebene des Bildschirms (Mitte der Schräge)


def _hoehe(y): return np.where(y > K_, H, .004 + (H - .004) * np.clip(y / K_, 0, 1))


def gehaeuse():
    """Keilförmiges Gerät mit rundem Rücken, Deckel, Kundenanzeige und Leser."""
    n = Netz(); f = Polygon(rund([(-B / 2, 0), (B / 2, 0), (B / 2, L), (-B / 2, L)], [.004, .004, .085, .085], 10)); c = A(f.exterior.coords); e = [c[0]]
    for p, q in zip(c[:-1], c[1:]):
        if (p[1] - K_) * (q[1] - K_) < 0: e.append(p + (q - p) * (K_ - p[1]) / (q[1] - p[1]))
        e.append(q)
    c = A(e); h = _hoehe(c[:, 1]); d = .012; g = affinity.scale(f, .965, .965, origin=(0, L * .55)); wand_ = np.stack([np.c_[c, np.zeros(len(c))], np.c_[c, np.maximum(h - d, 0)]], 0); n.flaeche('ivu_grau', wand_, nach='aus', winkel=35)
    ce = A([0, L * .55]); inn = ce + (c - ce) * .955; n.flaeche('ivu_schwarz', np.stack([np.c_[c, np.maximum(h - d, 0) + .001], np.c_[ce + (c - ce) * .992, h - .005], np.c_[ce + (c - ce) * .975, h - .0012], np.c_[inn, _hoehe(inn[:, 1])]], 0), nach='aus', winkel=50)
    gi = Polygon(inn); fl = gi.intersection(box(-1, K_, 1, 1)); sl = gi.intersection(box(-1, -1, 1, K_)); n.platte('ivu_schwarz', fl, H)
    for p in polys(sl): Q, T = dreiecke(p); n.dazu(np.c_[Q, _hoehe(Q[:, 1])], T, 'ivu_schwarz')
    n.quader_mm('ivu_schwarz', (-.112, -.016, .001), (.112, .010, .018), .005)
    # runder Deckel der Papierrolle mit Schlitz
    m = Point(-.026, .190).buffer(.066, 28).union(box(-.026, .150, .060, .230)); m = m.buffer(-.01).buffer(.01); n.prisma('ivu_schwarz', m, H - .002, H + .0014, .0010, unten=False); n.platte('i_schwarz', box(.040, .158, .0445, .222), H + .0016)
    # Bildschirmtafel
    n.prisma('ivu_schwarz', rrecht(-.131, -.089, .131, .089, .013), .004, .016, .003, mx=SM, stufen=3); n.prisma('i_glanz', rrecht(-.1275, -.0855, .1275, .0855, .010), .0150, .0166, .0004, mx=SM, unten=False)
    # Kundenanzeige hinten rechts und Leser an der Seite
    k = rahmen((.118, .232, H + .004), (0, 1, 0), (-.94, 0, .34)); n.prisma('ivu_schwarz', rrecht(-.047, -.034, .047, .040, .010), -.030, .008, .003, mx=k, stufen=3); n.platte('i_glanz', rrecht(-.043, -.030, .043, .036, .006), .0084, mx=k)
    s = rahmen((.129, .232, .068), (0, 1, 0), (0, 0, 1), (1, 0, 0)); n.prisma('ivu_hell', rrecht(-.036, -.062, .036, .062, .006), -.010, .0085, .002, mx=s); n.dreh('ivu_blau', [(.0225, .0088), (.0260, .0088)][::-1], n=32, mx=s @ streck(.8, 1, 1)); n.quader('ivu_blau', (.012, .008, .0004), (0, 0, .0088), 0, s)
    for i in range(4): n.prisma('i_schwarz', Point(.008 + i * .007, .050).buffer(.0016, 6), .008, .0088, 0, mx=s, unten=False)
    return n


def halter():
    """Tragplatte und Arm zur Mittelkonsole (Wagenkoordinaten)."""
    n = Netz(); n.quader_mm('i_schwarz', (-.095, .035, -.012), (.095, .235, -.001), .003, IM); p = lambda *a: tuple((IM @ A([*a, 1]))[:3]); n.rohr('i_schwarz', rundweg([p(0, .15, -.010), p(0, .15, -.085), (.20, 1.02, .860)], .05, 6), .0135, 12); n.zylinder('i_schwarz', p(0, .15, -.030), p(0, .15, -.010), .032, n=20, fase=.003); return n


def schirm(z=.0170): return Netz().platte('ivu', rrecht(-.1085, -.0660, .1085, .0700, .001), z, mx=SM, uv=lambda q: np.c_[(q[:, 0] + .1085) / .217, (.0700 - q[:, 1]) / .136])


def kundenanzeige(): k = rahmen((.118, .232, H + .004), (0, 1, 0), (-.94, 0, .34)); return Netz().platte('ivu_kunde', rrecht(-.037, -.022, .037, .028, .001), .0088, mx=k, uv=lambda q: np.c_[(q[:, 0] + .037) / .074, (.028 - q[:, 1]) / .050])


def fahrschein():
    """Papierfahrschein im Schlitz (steht hoch, leicht nach hinten gebogen)."""
    v = np.linspace(-.075, .062, 9); P = np.stack([np.stack([.0422 + .020 * np.clip(v / .062, 0, 2) ** 2, np.full(9, y), H + v], -1) for y in (.162, .218)], 0); n = Netz(); U = np.stack(np.meshgrid([0, 1], 1 - np.linspace(0, 1, 9), indexing='ij'), -1); n.flaeche('fahrschein', P, uv=U, nach=(-1, 0, 0)); a = n.umgedreht(); q = Netz(); q += n; q += a; return q


# ---------------------------------------------------------------- Zielanzeige
ZM = rahmen((.365, 1.432, 1.302), (-1, 0, 0), (0, -.10, .995))              # Vorderseite zeigt zur Scheibe (nach vorn)
ZB_, ZH_ = .432, .072                                                      # LED-Fläche 96 × 16 Punkte zu 4,5 mm


def zielanzeige():
    """Kleine LED-Zielanzeige hinter der Frontscheibe: Gehäuse mit Fuß, Rückseite mit Lüftungsschlitzen, Schrauben, Stecker und Kabel."""
    n = Netz(); f = rrecht(-.236, -.047, .236, .047, .010); n.prisma('c_mitte', f, -.028, 0, .003, mx=ZM); n.prisma('i_schwarz', f.difference(rrecht(-.222, -.0395, .222, .0395, .003)), 0, .004, .002, mx=ZM, unten=False); n.platte('led_grund', rrecht(-.222, -.0395, .222, .0395, .003), .0004, mx=ZM)
    R = ZM @ rahmen((0, 0, -.028), (-1, 0, 0), (0, 1, 0)); n.prisma('c_mitte', rrecht(-.224, -.037, .224, .037, .008), -.004, .0085, .0040, mx=R, unten=False, stufen=3)
    for x in np.linspace(-.060, .060, 13): n.prisma('c_fuge', rrecht(x - .0014, .004, x + .0014, .028, .0013), .0080, .0089, 0, mx=R, unten=False)
    for x in (-.212, .212):
        for y in (-.026, .026): n.zylinder('c_silber', (x, y, .0060), (x, y, .0094), .0030, n=10, mx=R)
    n.prisma('i_schwarz', rrecht(.150, -.030, .186, -.012, .002), .0070, .0190, .0015, mx=R, unten=False)
    for s in (-1, 1): n.quader_mm('c_mitte', (s * .16 - .022, -.062, -.034), (s * .16 + .022, -.044, .012), .005, ZM)
    n.rohr('i_schwarz', rundweg([tuple((R @ A([.168, -.021, .018, 1]))[:3]), tuple((R @ A([.172, -.030, .046, 1]))[:3]), tuple((R @ A([.215, -.056, .040, 1]))[:3]), (.62, 1.36, 1.2545), (.70, 1.42, 1.247)], .018, 4), .0030, 8); return n


def ziel_text(z=.0010): return Netz().platte('ziel', box(-ZB_ / 2, -ZH_ / 2, ZB_ / 2, ZH_ / 2), z, mx=ZM, uv=lambda q: np.c_[q[:, 0] / ZB_ + .5, .5 - q[:, 1] / ZH_])


def ziel_maske(): return Netz().platte('led_maske', box(-ZB_ / 2, -ZH_ / 2, ZB_ / 2, ZH_ / 2), .0018, mx=ZM, uv=lambda q: np.c_[(q[:, 0] / ZB_ + .5) * 96 / 8, (.5 - q[:, 1] / ZH_) * 16 / 8])
