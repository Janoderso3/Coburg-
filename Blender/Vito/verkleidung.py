"""Vordere Türverkleidung des Vito ab 2024 als weiche Form (rechte Seite, links gespiegelt). Lagen aus dem Pressefoto gemessen; Umrisse in (y, z)."""
import numpy as np
from functools import lru_cache
from shapely.geometry import Polygon, box
from netz import *
import weich as W, form as F, umriss as U
from brett import bogen, stufe, verlauf, band, dicht
from merk import gemerkt

A = np.asarray
TI = U.TUER.buffer(-.024, join_style=1)
ZG = 1.136                                  # Oberkante der Verkleidung am Fensterschacht

_x0 = verlauf([.17, .30, .60, .90, 1.05, 1.20], [.842, .836, .832, .832, .838, .852])
_p = verlauf([.28, .36, .50, .66, .80, .90, .96, 1.00, 1.055, 1.075, 1.095, 1.113, 1.128, 1.140, 1.16], [.012, .003, 0, .006, .012, .008, .003, 0, 0, .002, .008, .018, .031, .046, .075])


def wand_x(y, z): return _x0(y) + _p(z)


AUGE = bogen([(1.022, 1.0330), (1.004, 1.0405), (.902, 1.0465), (.797, 1.0485), (.702, 1.0465), (.655, 1.0425), (.640, 1.0335), (.6415, 1.0200), (.653, 1.0020), (.678, .9820), (.731, .9655), (.815, .9535), (.909, .9440), (.960, .9455), (.993, .9590), (1.018, .9880), (1.027, 1.0150)])        # schwarzes Feld um den Türöffner
ARM = bogen([(1.150, .862), (1.095, .891), (1.032, .911), (.936, .934), (.838, .951), (.762, .960), (.698, .971), (.594, .990), (.500, 1.004), (.400, 1.012), (.300, 1.010), (.240, .990), (.216, .930), (.224, .850), (.290, .800), (.420, .788), (.70, .776), (.88, .786), (1.00, .780), (1.10, .782), (1.150, .805)])                    # Armlehne mit Bauch darunter
MULDE = A(rund([(.7600, .8170), (.470, .8190), (.458, .7760), (.715, .7730), (.742, .7850)], [.010, .012, .012, .02, .02]))              # Ziehmulde in der Armlehne (y, x)
STAU = bogen([(.736, .8755), (.7280, .8860), (.7110, .8925), (.6500, .9080), (.5780, .9250), (.4800, .9480), (.4100, .9640), (.3900, .9600), (.3860, .9480), (.4020, .9370), (.4800, .9220), (.6050, .8965), (.7000, .8755), (.7280, .8710)])      # schmale Ablage unter der Armlehne
RAHMEN = bogen([(.8270, .8680), (.8230, .8780), (.8060, .8860), (.6980, .9200), (.5440, .9600), (.4200, .9860), (.3700, .9900), (.3560, .9750), (.3560, .9450), (.3750, .9320), (.4400, .9200), (.6000, .8870), (.7300, .8635), (.8000, .8560), (.8230, .8590)])        # Einfassung darum
KASTEN = bogen([(1.150, .738), (1.110, .757), (1.040, .772), (.980, .7765), (.945, .7650), (.911, .7420), (.868, .7100), (.838, .7010), (.60, .692), (.330, .684), (.255, .674), (.236, .630), (.240, .400), (.270, .350), (.360, .334), (.90, .334), (.965, .352), (.985, .420), (1.000, .500), (1.040, .590), (1.095, .640), (1.140, .695)])  # Türfach
TASCHE = A(rund([(.930, .86), (.262, .86), (.262, .372), (.862, .372), (.885, .640), (.930, .752)], [.02, .02, .03, .05, .08, .05]))                      # Innenraum des Fachs (y, z)
LAUT = (1.092, .478, .072)                  # Lautsprecher: y, z, Radius
ARM_X = verlauf([.20, .26, .40, .90, 1.02, 1.15], [.785, .762, .748, .748, .758, .802])
KASTEN_X = verlauf([.22, .30, .85, 1.00, 1.18], [.796, .782, .782, .790, .812])


@lru_cache(None)
def feld():
    ti = W.vieleck(A(TI.intersection(box(0, 0, 9, ZG)).exterior.coords)[:-1], .0015); grund = lambda x, y, z: W._zug(ti(y, z), x - wand_x(y, z) - .030, .030, .007) * .85
    ar = W.vieleck(ARM, .0015); xi = lambda y, z: ARM_X(y) + .40 * np.maximum(.905 - z, 0) ** 1.0 * stufe(.905, .86, z) ** .5
    arm = lambda x, y, z: W._zug(ar(y, z + .34 * (.832 - x) * stufe(.86, .92, z)), x - (xi(y, z) + .90) / 2, (.90 - xi(y, z)) / 2, .023) * .88
    ka = W.vieleck(KASTEN, .0015); kasten = lambda x, y, z: W._zug(ka(y, z), x - (KASTEN_X(y) + .90) / 2, (.90 - KASTEN_X(y)) / 2, .013) * .95
    k = W.plus(.016, grund, arm); k = W.plus(.030, k, kasten)
    mu = W.vieleck(MULDE); mulde = lambda x, y, z: W._zug(mu(y, x), z - (.905 + 1.05) / 2, (1.05 - .905) / 2, .008)
    st = W.vieleck(STAU, .0015); stau = lambda x, y, z: W._zug(st(y, z), x - (.60 + .806) / 2, (.806 - .60) / 2, .005)
    ta = W.vieleck(TASCHE, .0015); tasche = lambda x, y, z: W._zug(ta(y, z), x - (KASTEN_X(y) + .011 + .836) / 2, (.836 - KASTEN_X(y) - .011) / 2, .010)
    au = W.vieleck(AUGE); auge = lambda x, y, z: np.maximum(au(y, z) - .0005, x - wand_x(y, z) - .034)
    k = W.minus(.010, k, mulde); k = W.minus(.006, k, stau); k = W.minus(.006, k, tasche); return W.minus(.003, k, auge)


def _auf(P, x0=.70):
    """(y, z) → Punkte und Normalen auf der Verkleidung, von innen geworfen."""
    P = A(P, float).reshape(-1, 2); f = feld(); Q = np.c_[np.full(len(P), x0), P]
    for _ in range(80): Q[:, 0] += np.maximum(f(Q[:, 0], Q[:, 1], Q[:, 2]), 0) * .85
    return Q, einheit(W.gradient(f, Q))


def naht(p, b=.0013, zu=False, mat='c_fuge', hoch=.0005, licht=True):
    P, N = _auf(dicht(p, zu=zu)); n = band(P, N, b, mat, hoch, zu)
    if licht: Q, M = _auf(dicht(A(p, float) + [0, -b * .85], zu=zu)); n += band(Q, M, b * .55, 'c_licht', hoch * .8, zu)
    return n


MUSCHEL = bogen([(.8420, .9900), (.8200, .9775), (.7800, .9750), (.7280, .9865), (.7010, 1.0060), (.6930, 1.0255), (.7040, 1.0330), (.7360, 1.0370), (.80, 1.0400), (.8400, 1.0300), (.8500, 1.0080)])


MUSCHEL_U = kurve([(.8440, .9935), (.8320, .9830), (.8100, .9765), (.7800, .9752), (.7520, .9800), (.7280, .9868), (.7090, .9985), (.6975, 1.0120), (.6930, 1.0250), (.6985, 1.0318), (.7070, 1.0335)], 4)


def auge():
    """Schwarz glänzendes Feld mit Chromrand, Griffschale; der Öffner selbst ist beweglich (oeffner)."""
    um = W.vieleck(AUGE); platte = lambda x, y, z: W._zug(um(y, z) + .0010, x - _x0(y) - .016, .0175, .0022); schale = W.ei((.8130, .8050, 1.0000), .0330, .1960, .0430); tief = W.ei((.8380, .7620, 1.0100), .0240, .0720, .0320)
    mu = W.vieleck(MUSCHEL); f = W.minus(.007, platte, schale); f = W.minus(.007, f, tief); f = W.minus(.0015, f, lambda x, y, z: W._zug(mu(y, z) + .0010, x - .831, .0300, .001)); n = W.netzhaut(f, (.812, .625, .925), (.875, 1.045, 1.066), .0024, 2800, 'i_glanz', lambda P: P[:, 0] < .8645)
    p = dicht(np.asarray(Polygon(AUGE).buffer(-.0012).exterior.coords)[:-1], .012, True); t = np.roll(p, -1, 0) - np.roll(p, 1, 0); hz = t[:, 0] / np.linalg.norm(t, axis=1); hz *= 1 if Polygon(p).exterior.is_ccw else -1; b = np.where(hz < 0, 1.15 - .95 * hz, 1.15 - .45 * hz); n.zug('i_alu', [(np.cos(a) * .0015, np.sin(a) * .0015) for a in np.linspace(0, 2 * np.pi, 7, endpoint=False)], np.r_[(q := np.c_[_x0(p[:, 0]) - .0010, p]), q[:1]], oben=(-1, 0, 0), skala=np.r_[b, b[:1]], winkel=60)
    # Griffmuschel: grauer Löffel als Sichel vom Fuß des Öffners nach hinten oben, Rand bündig in der Blende
    g = W.minus(.007, platte, schale); r = dicht(MUSCHEL_U, .005); t = einheit(np.gradient(r, axis=0)); o = np.c_[-t[:, 1], t[:, 0]]; m = A([.772, 1.018]); o *= np.sign(((r - m) * o).sum(1).mean()); P = []; k = np.clip(np.linspace(0, 1, len(r)) / .16, 0, 1) * np.clip(np.linspace(1, 0, len(r)) / .10, 0, 1)
    for s, d in ((-.075, .0010), (-.05, -.0010), (.0, -.0013), (.08, .0012), (.24, .0064), (.44, .0112), (.62, .0146)): q = r + (m - r) * (s * np.where(s > 0, .35 + .65 * k, 1))[:, None]; x = W.auf(g, np.c_[np.full(len(q), .80), q], (1, 0, 0))[:, 0]; P.append(np.c_[x + d * np.where(d > .0011, .3 + .7 * k, 1), q])
    n.flaeche('c_mitte', np.stack(P), winkel=70, nach=(-1, 0, 0)); return n


@gemerkt('verkleidung', 'brett', 'karosse', 'innen')
def oeffner():
    """Türöffner in Chrom: (Netz, Drehpunkt); die Achse steht senkrecht am vorderen Ende."""
    form = W.vieleck(A(rund([(.8700, 1.0290), (.7930, 1.0385), (.7710, 1.0010), (.7790, .9925), (.8200, .9905), (.8560, 1.0100)], [.008, .010, .006, .006, .016, .016]))); INNEN = A(rund([(.8570, 1.0245), (.8000, 1.0315), (.7850, 1.0040), (.8180, .9985), (.8460, 1.0130)], [.006, .007, .006, .010, .012])); innen = W.vieleck(INNEN)
    lage = lambda y: .8290 + .0040 * np.cos((y - .82) * 36); f = lambda x, y, z: W._zug(form(y, z), x - lage(y), .0034, .0024); g = W.minus(.0008, f, lambda x, y, z: np.maximum(innen(y, z), x - lage(y) + .0022)); n = W.netzhaut(g, (.814, .764, .984), (.844, .878, 1.045), .0014, 2200, 'i_chrom')
    m = n.P[n.T].mean(1); i, q = schneide(n, Polygon(INNEN).buffer(-.0006), lambda P: P[:, 1:3], m[:, 0] < lage(m[:, 1]) + .0010)[:2]; q += i.umbenannt(i_chrom='c_mitte'); return q, A([.834, .872, 1.018])


def lautsprecher():
    y, z, r = LAUT; P, N = _auf([(y, z), (y - r, z), (y + r, z), (y, z - r), (y, z + r)]); w = einheit(N.mean(0)); v = einheit(np.cross(w, (0, -1., 0))); v = v if v[2] > 0 else -v; m = rahmen(P.mean(0) + w * (((P - P.mean(0)) * w).sum(1).max() + .0005), np.cross(v, w), v); n = Netz(); ri = kreis(0, 0, r + .005, 44).difference(kreis(0, 0, r - .001, 44)); n.prisma('c_unten', ri, -.004, .0030, .0012, mx=m); n.platte('i_gitter', kreis(0, 0, r, 44), .0010, mx=m)
    for i in range(1, 6): q = kreis(0, 0, r * i / 6 + .0016, 44).difference(kreis(0, 0, r * i / 6 - .0016, 44)); n.platte('c_unten', q, .0022, mx=m)
    return n


INSEL = A(rund([(1.055, .7900), (1.045, .8240), (.770, .8240), (.798, .7610), (.960, .7610), (1.030, .7700)], [.012, .012, .008, .010, .05, .03]))        # Schalterfeld (y, x)


@gemerkt('verkleidung', 'brett', 'karosse', 'innen')
def insel(y=.930, x=.7930):
    """Rahmen auf der Armlehne: u nach außen (+x), v nach vorn, w nach oben (rechte Seite)."""
    f = feld(); Q = np.array([[x, y, 1.05]])
    for _ in range(80): Q[:, 2] -= np.maximum(f(Q[:, 0], Q[:, 1], Q[:, 2]), 0) * .85
    n = einheit(W.gradient(f, Q))[0]; v = einheit(np.cross(n, (1., 0, 0))); return rahmen(Q[0], np.cross(v, n), v)


def _oben(p, z0=1.05):
    f = feld(); p = A(p, float); Q = np.c_[p[:, 1], p[:, 0], np.full(len(p), z0)]
    for _ in range(80): Q[:, 2] -= np.maximum(f(Q[:, 0], Q[:, 1], Q[:, 2]), 0) * .85
    return Q, einheit(W.gradient(f, Q))


@gemerkt('verkleidung', 'brett', 'karosse', 'innen')
def tuer_vorn(h=.005, ziel=9000):
    """Verkleidung der vorderen Tür (rechts) mit Schalterfeld, Öffnerfeld, Fächern, Lautsprecher und Fensterrahmen."""
    from innen import OT, wand, kante, entfernung
    f = feld(); a, b, c, d = TI.bounds; vorn = lambda P: (P[:, 0] < wand_x(P[:, 1], P[:, 2]) + .014) | (P[:, 0] < .84); n = W.netzhaut(f, (.735, a - .01, b - .01), (.945, c + .01, ZG + .008), h, ziel, 'c_oben', vorn); m = n.P[n.T].mean(1); u = m[:, 2] < .775 - .0 * m[:, 1]; q = n.auswahl(~u); q += n.auswahl(u).umbenannt(c_oben='c_unten'); n = q
    P, N = _oben(dicht(INSEL, zu=True)); n += band(P, N, .0014, 'c_fuge', .0005, True); n += naht(RAHMEN, .0012, True); n += auge(); n += lautsprecher()
    # Fensterrahmen oben mit Gummilippe zum Glas
    x0, _, x1, _ = OT.bounds; of = OT.union(box(x0, 1.05, x1, 1.20)); ra = TI.intersection(box(0, 1.098, 9, 9)).difference(of.buffer(.007)); r = wand(ra, 'c_mitte', (), .03, dy=.03); r.setze(P=r.P + [.022, 0, 0]); n += r; li = TI.intersection(box(0, 1.098, 9, 9)).intersection(of.buffer(.0085)).difference(of); l = wand(li, 'i_schwarz', (), .03, dy=.03); l.setze(P=l.P + [.0205, 0, 0]); n += l; n += kante(l, .018, .004, 'i_schwarz', wo=lambda P: entfernung(P[:, 1:3], of) < 2e-3)
    y = np.linspace(x0 - .004, x1 + .004, 26); xs = wand_x(y, ZG) + .004; n.flaeche('i_schwarz', np.stack([np.stack([xs - .006, y, 0 * y + ZG - .006], -1), np.stack([xs - .003, y, 0 * y + ZG + .0045], -1), np.stack([xs + .010, y, 0 * y + ZG + .0050], -1)], 0), nach=(-1, 0, 1), winkel=60); return n
