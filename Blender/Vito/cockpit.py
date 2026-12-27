"""Führerhaus: Armaturenbrett, Kombiinstrument, Bildschirm, Lenkrad, Hebel, Taster, Pedale, Dachkonsole.

Maße aus einem Pressefoto (Kamera über die bekannte Karosserie eingerechnet). Jede bedienbare Taste ist ein eigenes Teil mit Klick-Auslöser."""
import numpy as np
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from shapely import affinity
from netz import *
import form as F, karosse as K, brett as B, weich as W
from merk import gemerkt
from volant import LRM, LRO, LR_ACHSE, LR_NEIG, FLH, lenkrad, lenksaeule, hebel_links, hebel_rechts, paddel

A = np.asarray
XF, XK = B.XF, B.XK                         # Längsachse des Fahrerplatzes, Mitte des Kombiinstruments


def FR(y, z=0., neig=0., x=0.):
    """Rahmen für nach hinten (zum Fahrer) zeigende Flächen: Form (x, z) relativ zu (x, z); neig > 0: oben weiter vorn."""
    t = np.radians(neig); return rahmen((x, y, z), (1, 0, 0), (0, np.sin(t), np.cos(t)))


def ring(form, b): return form.difference(form.buffer(-b, join_style=1))


def glatt_form(p, n=5): return Polygon(kurve(p, n, zu=True))


# ---------------------------------------------------------------- Einbauteile im Armaturenbrett
def futter(form, m, h0, h1, mat, boden=None):
    """Auskleidung einer Öffnung: Innenwand entlang der Form von h0 (vorn) bis h1 (tief) mit Boden."""
    f = form.buffer(-.0004); r = np.asarray(f.exterior.coords)[:-1]; P = np.stack([np.c_[r, np.full(len(r), h)] for h in (h0, h1)], 1); n = Netz().flaeche(mat, P, ring_u=True, winkel=50, nach='aus').umgedreht(); n.platte(boden or mat, f, h1); return n.kopie(m)


PL = rahmen((0, 1.012, 1.062), (1, 0, 0), (0, -.20, .98)) @ verschiebe(0, -1.062, 0)                       # Fläche links unten (alte Lage)
KP = rahmen((XK, 1.058, 1.150), (1, 0, 0), (0, .17, .985))                                                       # Fläche des Kombiinstruments
BP = FR(.9605)                                                                                                     # Platte um den Bildschirm
BX, BZ = .1205, .0452                                                                                              # halbe Größe des Bildschirms
BS = FR(.9588, 1.1976)                                                                                             # Bildschirmfläche
KY = lambda z: float(B.YK(z))
KM = FR(KY(1.0135) + .0035, 1.0135)                                                                                # Klimaleiste
DS = [FR(B.KNOPF_Y, B.DUESE[1], 0, s * B.DUESE[0]) for s in (1, -1)]


@gemerkt('brett', 'karosse', 'cockpit')
def armaturenbrett():
    """Alle festen Teile des Armaturenbretts."""
    n, _ = B.brett_netz(.004, 30000); X = Netz()
    # Trichter und schwarze Blende hinter den Instrumenten
    n += futter(Polygon(B.OEFF).buffer(-.0062), FR(0), -1.012, -1.0735, 'i_schwarz')
    # Fugen
    n += B.fuge(kurve(B.AIRBAG, 5)); n += B.fuge(rund([(-.1700, 1.0520), (-.1702, 1.0180), (-.1640, .9890), (-.1470, .9785), (.1500, .9785), (.1660, .9890), (.1720, 1.0180), (.1760, 1.0520)], [0, .03, .02, .02, .02, .02, .03, 0]))
    n += B.fuge(rund([(-.6640, .9045), (-.5950, .9070), (-.5935, .8655), (-.6630, .8645)], [.004] * 4), .0011, True); n += B.fuge([(-.7290, 1.0420), (-.7262, 1.0180), (-.7280, .90), (-.7295, .83)], .0020)
    n += B.fuge(B.DECKEL, .0044, True, hoch=.0003, glanz=False)      # Dichtung rund um den Handschuhfachdeckel
    # Luftschlitze und Fühler oben auf dem Deck
    f = B.koerper_()
    def oben(p, zu=False): q = B.dicht(p, .008, zu); P = np.c_[q, np.full(len(q), 1.36)]; P = W.auf(f, P, (0, 0, -1)); return P, einheit(W.gradient(f, P))
    for s in (1, -1):
        P, N = oben(kurve([(s * .150, 1.560), (s * .30, 1.545), (s * .45, 1.500), (s * .60, 1.420)], 6)); n += B.band(P, N, .0190, 'i_schwarz', .0007); n += B.band(P, N, .0012, 'c_mitte', .0012); [n.anhang(B.band(P + [0, v, 0], N, .0016, 'c_licht', .0010)) for v in (-.0105, .0105)]
        P, N = oben(kurve([(s * .515, 1.1080), (s * .555, 1.1230), (s * .600, 1.1180), (s * .612, 1.1020), (s * .585, 1.0900), (s * .535, 1.0930)], 4, zu=True)[:-1], True); m = P.mean(0); T = np.array([(len(P), i, (i + 1) % len(P)) for i in range(len(P))]); Q = np.r_[P + N * .0006, [m + N.mean(0) * .0006]]; w = (np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]) @ N.mean(0)) < 0; T[w] = T[w][:, [0, 2, 1]]; n.dazu(Q, T, 'i_schwarz', np.r_[N, [einheit(N.mean(0))]]); n += B.band(P, N, .0018, 'c_licht', .0009, True)
    P, _ = oben([(.285, 1.470)]); n.anhang(Netz().prisma('c_oben', affinity.scale(Point(0, 0).buffer(.034, 20), 1.7, .85), -.012, .0075, .0065, stufen=4), rahmen(P[0], (1, 0, 0), (0, 1, 0)))
    # Düsen außen mit Ablage
    for s in (1, -1):
        n += duese_rund(s); r = Polygon([(s * a, b) for a, b in B.FACH_K]).buffer(0); n += futter(r, FR(B.KNOPF_Y), -.0065, -.062, 'i_glanz')
        k = kurve(B.KAPSEL_I[::5], 4, zu=True)[:-1]; n += B.fuge(A(k) * [s, 1], .0010, True, glanz=False)
    # Mittelgehäuse: hohe Düsen, Bildschirmplatte, Tastenleiste
    for s in (1, -1): n += duese_hoch(s)
    pl = rrecht(-.1435, 1.0745, .1435, 1.2700, .0090); n.prisma('c_unten', pl.buffer(.0009), -.004, .0001, 0, mx=BP, unten=False); n.prisma('c_platte', pl, -.004, .0009, .0009, mx=BP, unten=False, stufen=2); n.prisma('i_glanz', rrecht(-BX - .0016, 1.1976 - BZ - .0016, BX + .0016, 1.1976 + BZ + .0016, .0022), 0, .0014, .0002, mx=BP, unten=False)
    n.platte('i_schwarz', Point(.0030, 1.1290).buffer(.0011, 8), .0013, mx=BP); n.platte('c_linie', ring(rrecht(-.1115, 1.0868, .1115, 1.1148, .0034), .0005), .0013, mx=BP)
    # Klimaleiste
    pi = W_pille(0); n += futter(pi, KM, .0, -.0125, 'i_glanz'); n.prisma('c_licht', ring(pi.buffer(.0008), .0010), -.004, .0005, .0004, mx=KM, unten=False); n.prisma('c_silber', ring(pi.buffer(-.0006), .0008), -.0125, -.0028, .0003, mx=KM, unten=False); q = pi.buffer(-.0022); ob = q.intersection(box(-1, .0012, 1, 1)); n.prisma('i_glanz', ob, -.0125, -.0022, .0005, mx=KM, unten=False)
    for z0, z1, h, mat in ((-.0009, .0003, -.0022, 'i_chrom'), (-.0062, -.0018, -.0040, 'i_glanz'), (-.0118, -.0070, -.0012, 'c_silber'), (-.0150, -.0126, -.0046, 'i_glanz')): n.prisma(mat, box(-.0935, z0, .0935, z1), -.0125, h, .0005, mx=KM, unten=False)
    # Ablage mit Schublade, USB-Platte, Haken
    ab = Polygon(B.ABLAGE); fa = Polygon(B.FACH); m = FR(KY(.90)); n += futter(ab, m, -.007, -.112, 'i_dunkel', 'gummi'); n += futter(fa, m, -.006, -.034, 'c_mitte'); ka = Polygon(rund([(-.0555, .9390), (.0580, .9390), (.0520, .9000), (-.0480, .9000)], [.004, .004, .006, .006])); n.prisma('c_platte', ka, -.034, -.0175, .0012, mx=m, unten=False)
    gm = rrecht(-.0360, .9035, .0375, .9235, .004); n.platte('i_schwarz', gm, -.0171, mx=m); n.prisma('c_mitte', rrecht(-.0320, .9050, .0340, .9170, .004), -.0190, -.0085, .0030, mx=m, unten=False, stufen=3); n.prisma('c_silber', rrecht(-.0305, .9164, .0325, .9176, .0005), -.0190, -.0083, .0003, mx=m, unten=False); n.platte('c_linie', ring(rrecht(-.006, .9285, .008, .9325, .0006), .0005), -.0171, mx=m)
    us = Polygon(rund([(.0830, .9130), (.1085, .9130), (.1050, .8560), (.0800, .8560)], .002)); n.prisma('c_platte', us, -.060, -.0030, .0010, mx=m, unten=False)
    for z in (.9010, .8680): n.prisma('i_schwarz', rrecht(.0890, z - .0022, .0985, z + .0022, .0021), -.0035, -.0027, 0, mx=m, unten=False); n.prisma('c_linie', ring(rrecht(.0878, z - .0034, .0997, z + .0034, .0033), .0006), -.0035, -.0026, 0, mx=m, unten=False)
    n.platte('c_linie', Polygon([(.0937, .8870), (.0951, .8842), (.0937, .8814), (.0923, .8842)]), -.0027, mx=m); hk = rrecht(-.0215, .6670, .0215, .7255, .0205); mh = FR(KY(.696)); n.prisma('c_mitte', hk.buffer(-.0010).difference(rrecht(-.0145, .6750, .0145, .7300, .0135)), -.020, .0010, .0028, mx=mh, unten=False, stufen=3)
    # Lichtfeld und Rahmen des Startknopfs, liegt auf der gewölbten Fläche
    n.prisma('c_fuge', LICHTFELD.buffer(.0010), -.004, .0004, 0, mx=LL, unten=False); n.prisma('c_mitte', LICHTFELD, -.004, .0022, .0012, mx=LL, unten=False); n.prisma('c_fuge', STARTFELD.buffer(.0010), -.006, .0004, 0, mx=SL, unten=False); n.prisma('c_mitte', STARTFELD, -.006, .0016, .0010, mx=SL, unten=False)
    # Abschluss nach unten und zur Spritzwand
    n.flaeche('i_schwarz', A([[(-.74, 1.09, .822), (-.74, 1.25, .81), (-.74, 1.56, .81)], [(.74, 1.09, .822), (.74, 1.25, .81), (.74, 1.56, .81)]]), nach=(0, -.5, -1)); return n


def W_pille(r=0.): x, z, a, b, q = B.PILLE; return rrecht(-a + r, -b + r, a - r, b - r, q - r, 10)


LL = B.lage(-.6320, .9870)                     # Ebene des Lichtfelds, Ursprung = Achse des Drehknopfs
SL = B.lage(-.2862, 1.0080)                    # Ebene des Startknopfs
LICHTFELD = Polygon(rund([(-.0640, .0220), (-.0530, .0355), (.0560, .0355), (.0655, .0265), (.0640, .0010), (.0310, -.0135), (.0125, -.0265), (-.0100, -.0285), (-.0245, -.0205), (-.0530, -.0200), (-.0640, -.0100)], [.009, .009, .008, .008, .012, .014, .016, .016, .012, .008, .010])).buffer(0)
STARTFELD = rrecht(-.0206, -.0212, .0206, .0246, .0075)


def duese_rund(s):
    """Runde Luftdüse: schmaler Ring, zwölf schwarze Lamellen mit silbernen Winkeln, ovaler Knopf."""
    m = DS[0] if s > 0 else DS[1]; n = Netz(); n.dreh('i_schwarz', [(.0426, -.004), (.0410, -.022), (.034, -.044), (0, -.046)][::-1], n=40, mx=m, winkel=50, wende=True); n.dreh('i_chrom', [(.0388, -.0060), (.0388, -.0030), (.0394, -.0014), (.0406, -.0008), (.0418, -.0014), (.0426, -.0034)][::-1], n=48, mx=m, winkel=60)
    for i in range(12):
        a = m @ drehe('z', i * 30 + 8); n.quader('i_glanz', (.0262, .0017, .0190), (.0258, 0, -.0150), 0, a @ um((.0258, 0, -.0150), drehe('x', 14))); n.quader('c_silber', (.0145, .0010, .0010), (.0275, .0007, -.0052), 0, a)
        t = np.radians(np.linspace(0, 13, 5)); q = Polygon(np.r_[np.c_[np.cos(t), np.sin(t)] * .0352, (np.c_[np.cos(t), np.sin(t)] * .0341)[::-1]]); n.prisma('c_silber', q, -.0062, -.0046, 0, mx=a, unten=False)
    e = lambda a, b: affinity.scale(Point(0, 0).buffer(1, 14), a, b); n.prisma('i_glanz', e(.0190, .0112), -.030, -.0030, .0020, mx=m, unten=False); n.prisma('c_silber', e(.0152, .0080), -.004, .0012, .0028, mx=m, unten=False, stufen=4); return n


def duese_hoch(s):
    """Hohe schmale Luftdüse neben dem Bildschirm: schwarz glänzender Rahmen, feine Chromlinie, tiefschwarzer Schacht mit mittlerer Lamelle, Rändelrad unten."""
    m = FR(B.YG, 1.1665, 0, s * .1790); n = Netz(); f = rrecht(-.0245, -.0830, .0245, .0830, .0205, 10); n += futter(f, m, -.0020, -.0400, 'i_glanz', 'i_gitter'); g = f.buffer(-.0005); n.prisma('i_glanz', ring(g, .0036), -.0140, .0004, .0014, mx=m, unten=False, stufen=3); n.prisma('i_chrom', ring(g.buffer(-.0036), .0012), -.0140, -.0012, .0005, mx=m, unten=False, stufen=2); n.prisma('i_glanz', ring(g.buffer(-.0048), .0018), -.0200, -.0040, .0006, mx=m, unten=False)
    for z in np.linspace(-.0380, .0660, 9): n.quader('i_glanz', (.0350, .0016, .0220), (0, z, -.0240), .0005, m @ um((0, z, -.0240), drehe('x', 20)))
    n.quader('i_glanz', (.0024, .1160, .0090), (0, .0135, -.0095), .0010, m); n.quader('c_unten', (.0008, .1120, .0006), (0, .0135, -.0050), 0, m); n.prisma('c_silber', rrecht(-.0016, .0060, .0016, .0290, .0015), -.0080, -.0030, .0006, mx=m, unten=False)
    n.prisma('i_glanz', rrecht(-.0180, -.0760, .0180, -.0480, .0100), -.030, -.0055, .0010, mx=m, unten=False); w = rrecht(-.0112, -.0740, .0112, -.0530, .0030); n.prisma('i_chrom', ring(w, .0011), -.0070, -.0030, .0004, mx=m, unten=False); n.zylinder('i_schwarz', (-.0095, -.0635, -.0130), (.0095, -.0635, -.0130), .0098, n=28, mx=m)
    for k in range(14): a = np.radians(20 + k * 11); n.quader('c_unten', (.0190, .0008, .0012), (0, -.0635 - .0099 * np.cos(a), -.0130 + .0099 * np.sin(a)), 0, m)
    return n


# ---------------------------------------------------------------- Kombiinstrument
def kombi():
    """Grund, Ringe und Ziffernblätter (Bildfeld 'kombi' 1024 × 512 über 330 × 165 mm)."""
    n = Netz(); f = affinity.translate(Polygon(B.OEFF).buffer(-.0050), -XK, -1.150); n.platte('kombi', f, 0, mx=KP, uv=lambda q: np.c_[q[:, 0] / .330 + .5, .5 - (q[:, 1] - .020) / .165])
    for x in (-TACHO_X, TACHO_X): n.dreh('c_silber', [(.0528, 0), (.0528, .0028), (.0521, .0036), (.0513, .0028), (.0510, .0004)], n=72, mx=KP @ verschiebe(x, TACHO_Z, 0), winkel=60)
    return n


TACHO_X, TACHO_Z = .1000, -.0058


def zeiger(x):
    """Roter Zeiger mit Nabe, zeigt in Ruhe nach +u (rechts); Drehung um die Blattnormale."""
    m = KP @ verschiebe(x, TACHO_Z, 0); n = Netz(); n.prisma('zeiger', Polygon([(0, -.0011), (.0405, -.00055), (.0415, 0), (.0405, .00055), (0, .0011)]), .0040, .0050, 0, mx=m); n.zylinder('i_schwarz', (0, 0, .0015), (0, 0, .0062), .0062, n=24, fase=.0012, mx=m); return n, m


def tft(z=.0008): return Netz().platte('tft', rrecht(-.0380, -.0375, .0380, .0725, .001), z, mx=KP, uv=lambda q: np.c_[(q[:, 0] + .0380) / .0760, (.0725 - q[:, 1]) / .110])


def bildschirm(z=0.): return Netz().platte('mbux', rrecht(-BX, -BZ, BX, BZ, .0012), z, mx=BS, uv=lambda q: np.c_[(q[:, 0] + BX) / 2 / BX, (BZ - q[:, 1]) / 2 / BZ])


# ---------------------------------------------------------------- Pedale, Spiegel, Dachkonsole, Blenden
def pedal_bremse():
    """Breites Bremspedal der Automatik mit Riffelgummi: (Netz, Drehpunkt)."""
    n = Netz(); m = rahmen((-.346, 1.262, .583), (.998, -.02, -.055), (0, .50, .866)); f = Polygon(rund([(-.050, -.044), (.052, -.044), (.061, .030), (.055, .044), (-.055, .044), (-.061, .030)], [.012, .012, .02, .012, .012, .02])); n.prisma('c_unten', f, -.014, .0040, .0040, mx=m, stufen=3)
    for x in np.linspace(-.048, .048, 13): n.prisma('c_mitte', rrecht(x - .0022, -.036, x + .0022, .036, .0010), .0030, .0062, .0009, mx=m, unten=False)
    for y in np.linspace(-.030, .030, 5): n.prisma('i_schwarz', rrecht(-.053, y - .0010, .053, y + .0010, .0005), .0050, .0066, 0, mx=m, unten=False)
    n.zug('stahl', [(-.0070, -.013), (.0070, -.013), (.0070, .013), (-.0070, .013)], rundweg([(-.322, 1.286, .606), (-.322, 1.318, .690), (-.322, 1.275, .87)], .05, 6), oben=(0, 1, 0)); return n, A([-.322, 1.275, .87])


def pedal_gas():
    """Schmales Fahrpedal: Trittfläche mit Längsrillen, Hebel darüber: (Netz, Drehpunkt)."""
    n = Netz(); m = rahmen((-.199, 1.268, .600), (1, 0, 0), (0, .40, .917)); f = Polygon(rund([(-.017, -.046), (.017, -.046), (.0195, -.036), (.0195, .030), (.0140, .046), (.0130, .120), (-.0130, .120), (-.0140, .046), (-.0195, .030), (-.0195, -.036)], [.006, .006, .01, .012, .02, .003, .003, .02, .012, .01])); n.prisma('c_unten', f, -.012, .0040, .0036, mx=m, stufen=3)
    for x in np.linspace(-.0125, .0125, 6): n.prisma('i_schwarz', rrecht(x - .0012, -.038, x + .0012, .030, .0006), .0034, .0050, .0004, mx=m, unten=False)
    n.zug('c_unten', [(-.0110, -.006), (.0110, -.006), (.0110, .006), (-.0110, .006)], rundweg([(-.199, 1.310, .705), (-.199, 1.330, .760), (-.199, 1.300, .87)], .05, 5), oben=(0, 1, 0)); return n, A([-.199, 1.30, .87])


def innenspiegel():
    """Innenspiegel mit Arm und Kameragehäuse an der Frontscheibe: (Gehäuse, Glas)."""
    m = rahmen((0, .845, 1.568), (.985, -.17, 0), (0, 0, 1)) @ drehe('x', -6); f = Polygon(rund([(-.110, -.026), (-.105, -.034), (.105, -.034), (.112, -.026), (.116, .026), (.106, .035), (-.106, .035), (-.116, .026)], .010)); n = Netz(); n.prisma('i_schwarz', f, -.030, .002, .010, mx=m, stufen=3); n.quader('i_schwarz', (.012, .010, .012), tuple((m @ A([0, -.038, -.004, 1]))[:3]), .003)
    k = rahmen((0, .996, 1.6530), (1, 0, 0), (0, -.455, .8905)); g = Polygon(rund([(-.050, -.058), (.050, -.058), (.064, .010), (.096, .038), (-.096, .038), (-.064, .010)], [.018, .018, .03, .008, .008, .03])); n.prisma('i_schwarz', g, -.006, .030, .012, mx=k, unten=False, stufen=4); n.prisma('i_schwarz', rrecht(-.026, -.050, .026, .002, .020), .026, .044, .009, mx=k, unten=False, stufen=3)
    n.rohr('i_schwarz', rundweg([tuple((k @ A([0, -.024, .038, 1]))[:3]), (0, .925, 1.6010), (0, .868, 1.5830)], .022, 4), .0105, 12); n.zylinder('i_schwarz', (0, .876, 1.5850), (0, .862, 1.5790), .0170, n=16)
    g = Netz().platte('innenspiegel', f.buffer(-.005), .0024, mx=m, uv=lambda q: np.c_[(q[:, 0] + .115) / .23, (.034 - q[:, 1]) / .068]); return n, g


DK = rahmen((0, .610, 1.690), (-1, 0, 0), (0, 1, .035))      # Dachkonsole: u nach links, v nach vorn, w nach unten


BLZ = (1.6380, 1.6520)                         # Höhe der Sonnenblende vorn und hinten


def sonnenblende(s):
    """Sonnenblende (s = −1 Fahrer, 1 Beifahrer): Netz und Drehpunkt; weich gepolstert, hochgeklappt am Himmel, außen Gelenk, innen Clip."""
    x0, x1 = .128, .578; f = Polygon(rund([(s * x0, 0), (s * x1, 0), (s * (x1 - .006), -.150), (s * (x0 + .018), -.158)], [.016, .020, .045, .045])).buffer(0); m = rahmen((0, .812, BLZ[0]), (1, 0, 0), (0, .16, BLZ[0] - BLZ[1])); n = Netz(); n.prisma('i_hell', f, -.0095, .0095, .0090, mx=m, stufen=5)
    b = lambda v: -.016 * np.clip((np.abs(v[:, 0]) - .15) / .43, 0, 1) ** 2; n.setze(P=n.P + np.c_[np.zeros((len(n.P), 2)), b(n.P)]); o = (m @ A([0, -.010, 0, 1]))[:3]
    for a, l in ((x1 + .006, .030), (x0 - .010, .022)): c = (m @ A([s * a, -.010, 0, 1]))[:3]; c[2] += b(c[None])[0]; n.zylinder('i_dunkel', (c[0] - l / 2, c[1], c[2]), (c[0] + l / 2, c[1], c[2]), .0062, n=14)
    return n, o


def dachkonsole():
    """Bedieneinheit am Himmel: Leuchten, Tasten, SOS."""
    n = Netz(); f = rrecht(-.120, -.085, .120, .095, .030); n.prisma('i_hell', f, -.02, .016, .012, mx=DK, stufen=5); n.prisma('i_dunkel', rrecht(-.075, -.050, .075, .040, .010), .012, .0170, .001, mx=DK); return n


def leselampen():
    """Zwei Leseleuchten (Gläser) als eigene Netze: links, rechts."""
    return [Netz().prisma('lampenglas_i', rrecht(s * .098 - .016, -.045, s * .098 + .016, .035, .010), .014, .0185, .002, mx=DK) for s in (1, -1)]


def handschuhfach():
    """Deckel des Handschuhfachs mit Griffmulde und Schloss: Netz, Drehpunkt."""
    n, o = B.deckel(); m = B.lage(.3110, .9545); n.zylinder('c_fuge', (0, 0, -.0085), (0, 0, -.0045), .0100, n=24, mx=m); n.zylinder('c_silber', (0, 0, -.0085), (0, 0, -.0032), .0085, n=24, fase=.0010, mx=m); n.zylinder('i_schwarz', (0, 0, -.0040), (0, 0, -.0030), .0050, n=16, mx=m); n.quader('c_silber', (.0012, .0060, .0010), (0, 0, -.0028), 0, m); m = B.lage(.3580, .9565); n.prisma('c_mitte', rrecht(-.0260, -.0100, .0220, .0095, .0080), -.0095, -.0045, .0020, mx=m, unten=False); return n, o


def handschuhkasten():
    """Innenraum des Handschuhfachs (sichtbar bei offenem Deckel)."""
    n = Netz(); n.quader_mm('i_teppich', (.215, 1.030, .832), (.728, 1.290, 1.030), .01); return n.umgedreht()
