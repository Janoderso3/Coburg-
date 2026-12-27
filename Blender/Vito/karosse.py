"""Außenhaut des Vito: aus den Grundflächen (form) werden an den Umrissen (umriss) die einzelnen Blechteile geschnitten.

Jede Funktion liefert Netze der rechten Seite (x > 0); links wird gespiegelt, wo nichts anderes steht.
Materialien: lack_s/lack_o/lack_h/lack_v = Lack mit Bildfeld Seite/oben/hinten/vorn, plaste = genarbter dunkler Kunststoff."""
import numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from netz import *
import form as F
import umriss as U

A = np.asarray
G = U.FUGE / 2
YZ = lambda P: P[:, 1:3]
XZ = lambda P: P[:, [0, 2]]
XY = lambda P: P[:, :2]
NAHT = lambda P: (np.abs(P[:, 1] - F.YN_V) > 2e-4) & (np.abs(P[:, 1] - F.YN_H) > 2e-4) & (P[:, 0] > 2e-3)      # keine Blechkante an den Nahtstellen und in der Mitte


def innen(n, form, q): return schneide(n, form, q)[0]
def aussen(n, form, q): return schneide(n, form, q)[1]


# ---------------------------------------------------------------- Rohflächen
def _auf(P, z, spalte):
    """Randspalte auf den Polygonzug einer anderen Fläche legen."""
    q = P.copy(); q[:, 0] = np.interp(z, spalte[:, 2], spalte[:, 0]); return q


def einlass(P):
    """Seitliche Lufteinlässe im Stoßfänger: C-förmige Kante, dahinter eingezogen."""
    x, z = np.abs(P[..., 0]), P[..., 2]; f = U.C_INNEN; pt = shapely.points(np.stack([x, z], -1)); d = np.where(shapely.contains(f, pt), shapely.distance(pt, LineString(U.C_KANTE)), 0)
    k = np.interp(x, [0, .36, .50, .72, .85], [.343, .345, .354, .371, .379]); o = np.interp(x, [.30, .50, .72], [.022, .085, .115]); t = np.interp(x, [0, .30, .50, .70], [.005, .007, .014, .016]) * F.stufe(.80, .70, x)      # Längskehle: darunter schaut der Lack nach oben
    kehle = t * np.where(z > k, F.stufe(1, 0, (z - k) / o), F.stufe(1, 0, (k - z) / np.interp(x, [.3, .6], [.020, .075])))
    return (.0045 * F.stufe(0, .007, d) + .019 * F.stufe(.004, .050, d)) * F.stufe(.55, .83, x) + kehle


def maul(P):
    """Einsatz zwischen den Scheinwerfern: Rippenfeld liegt etwas tiefer als das Kennzeichenfeld."""
    x, z = np.abs(P[..., 0]), P[..., 2]; g = np.interp(z, [.40, .44, .47, .50, .55, .60, .66, .72], [.10, .285, .345, .385, .425, .452, .478, .50]); return .009 * F.stufe(g - .004, g + .008, x) * F.stufe(.62, .54, z) + .009 * F.stufe(.456, .444, z) * F.stufe(g + .012, g - .012, x)


def _oberkante(th, fein):
    """Oberer Teil des Hecks ab z = 1,50: Strahlen je Spalte so verteilt, dass die Reihen der Kante Heck/Dach folgen."""
    O = A([0, F.YN_H, 1.50]); D = lambda ph: np.stack([np.sin(th) * np.cos(ph), -np.cos(th) * np.cos(ph), np.sin(ph)], -1)
    def g1(P): x = np.abs(P[..., 0]); b = F._yt(P[..., 2]) - .052 * np.minimum(x, 1.1) ** 2 - .108 * np.minimum(x, 1.1) ** 4; return F.smax(-P[..., 1] - b, x - F.seite(P[..., 1], P[..., 2]), .075)
    def g2(P): return P[..., 2] - F.dach(P[..., 0], P[..., 1]) - .004
    lo, hi = np.full(len(th), .3), np.full(len(th), 1.25)
    for _ in range(22):
        m = (lo + hi) / 2; d = D(m); r1 = np.linalg.norm(strahl(g1, O, d, .02, 1.6, 60)[0] - O, axis=-1); r2 = np.linalg.norm(strahl(g2, O, d, .02, 1.6, 60)[0] - O, axis=-1); w = r1 < r2; lo = np.where(w, m, lo); hi = np.where(w, hi, m)
    pe = (lo + hi) / 2; t = np.r_[np.linspace(.08, .72, int(7 / fein)), np.linspace(.77, .96, int(6 / fein)), 1.0]; o = np.r_[np.linspace(.05, .30, int(5 / fein)), .5, .75, 1.0]
    ph = np.r_[t[:, None] * pe, pe + o[:, None] * (np.radians(72) - pe)]; d = np.stack([np.sin(th) * np.cos(ph), -np.cos(th) * np.cos(ph), np.sin(ph)], -1); P, _ = strahl(F.f_heck, O, d, .02, 1.6, 80); return P, gradient(F.f_heck, P, 2e-3)


def rohflaechen(fein=1.0):
    """S Seite, V Front, H Heckklappe mit D-Säule, B Stoßfänger hinten: jeweils Netz der rechten Hälfte."""
    P, y, k1, k2 = F.netz_seite(fein); S = Netz()
    for a, b, N in F.normalen_gitter(P, wende=True, knick_v=(k1, k2)): S.flaeche('lack_s', P[:, a:b + 1], N=N, wende=True)
    sv, sh = P[0], P[-1]
    # Front
    z = np.unique(np.round(np.r_[np.arange(.178, .25, .012 * fein), np.arange(.25, .56, .0125 * fein), np.arange(.56, 1.2, .028 * fein), 1.20], 4))
    th = np.radians(np.r_[np.linspace(0, 34, int(12 / fein)), np.linspace(34, 74, int(38 / fein))[1:], np.linspace(74, 90, int(6 / fein))[1:]]); Pv, Nv = F.strahlen(F.f_vorn, F.YN_V, z, th, 1)
    e = einlass(Pv)[..., None] * 1.0; Pv = Pv - Nv * e
    if e.any(): Nv = np.where(e > 1e-6, einheit(np.cross(np.gradient(Pv, axis=1), np.gradient(Pv, axis=0))), Nv); Nv *= np.sign((Nv * [0, 1, 0]).sum(-1, keepdims=True) + (Nv * [1, 0, 0]).sum(-1, keepdims=True))
    Pv[:, -1] = _auf(Pv[:, -1], z, sv); V = Netz().flaeche('plaste', Pv, N=Nv)
    # Heckklappe und D-Säule
    zu = np.arange(.345, 1.50, .026 * fein); th = np.radians(np.r_[np.linspace(0, 58, int(15 / fein)), np.linspace(58, 90, int(20 / fein))[1:]]); Pu, Nu = F.strahlen(F.f_heck, F.YN_H, np.r_[zu, 1.50], th, -1); Po, No = _oberkante(th, fein)
    Ph = np.r_[Pu, Po]; Nh = np.r_[Nu, No]; H = Netz().flaeche('lack_h', Ph, N=Nh, wende=True)
    z = np.r_[.165, .172, np.arange(.18, .76, .018 * fein)]; th = np.radians(np.r_[np.linspace(0, 58, int(14 / fein)), np.linspace(58, 90, int(20 / fein))[1:]]); Pb, Nb = F.strahlen(F.f_stoss, F.YN_H, z, th, -1); Pb[:, -1] = _auf(Pb[:, -1], z, sh); B = Netz().flaeche('plaste', Pb, N=Nb, wende=True)
    return S, V, H, B


def klappenfuge(P):
    """y der Fuge zwischen Karosserie und Heckklappe/Rückleuchte: seitlich die D-Kante, oben quer über das Dach."""
    x = np.abs(P[:, 0]); s = np.interp(P[:, 2], U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0]); o = -2.505 + .046 * np.clip(x / .70, 0, 1) ** 2.4; w = F.stufe(1.62, 1.70, P[:, 2]) * F.stufe(.74, .69, x); return s * (1 - w) + o * w


def trenne(n, g):
    """An der Fläche g(P) = 0 teilen: (g > 0, g < 0) mit halber Fugenbreite Abstand."""
    q = lambda P: np.c_[g(P), P[:, 2]]; return innen(n, box(G, -9, 9, 9), q), innen(n, box(-9, -9, -G, 9), q)


# ---------------------------------------------------------------- Seite
def seitenteile(S, V, H):
    """Blechteile einer Seite. Liefert dict: kotfluegel, tuer, tuerrahmen, tuerglas, rahmen_r (mit Schiebetür), rahmen_l, schiebe, tank, …"""
    D = {}; hk, _ = trenne(H, lambda P: P[:, 1] - klappenfuge(P)); hk = innen(hk, unary_union([box(.6995, 0, 2, 3), box(0, 0, 2, 1.60)]), XZ); hk = hk.umbenannt(lack_h='lack_s')
    bv, bh = U.BOGEN_V, U.BOGEN_H; w = Netz(); w += S; w += hk; w = aussen(w, unary_union([bv, bh]), YZ); v = V.umbenannt(plaste='lack_s'); v = aussen(v, bv, YZ)
    # Kotflügel: Teil der Seite und der Front
    kf = Netz(); fl = U.KOTFL.buffer(-G, join_style=2)
    kf += innen(w, fl, YZ); kf += innen(v, fl, YZ); kf = aussen(kf, U.BLINK.buffer(.002), YZ); D['kotfluegel'] = kf
    # Bereich hinter dem Kotflügel
    hinten = unary_union([U.DREIECK, box(-9, 0, 1.186, 3), box(1.10, 1.1893, 1.6201, 3)]); st = U.NAHT_H; unten = Polygon(np.r_[st, [(-1.80, .0), (-9, .0), (-9, .725)]]); w = aussen(w, unten.buffer(G), YZ); w = innen(w, box(-9, 0, 1.6149, 3), YZ)
    w = aussen(w, U.KOTFL.buffer(G, join_style=2), YZ)
    tuer, rest = schneide(w, U.TUER.buffer(-G), YZ)[:2]; rest = aussen(rest, U.TUER.buffer(G), YZ)
    # vordere Tür
    t2, blech = schneide(tuer, U.TFENSTER, YZ)[:2]; glas, rahmen = schneide(t2, U.TGLAS, YZ)[:2]; D['tuer'] = blech; D['tuerrahmen'] = rahmen.umbenannt(lack_s='glanz'); gl = innen(tuer, U.TGLAS.buffer(.004), YZ); D['tuerglas'] = gl.umbenannt(lack_s='glas')
    # Dreieckfenster
    d3 = innen(rest, U.DREIECK, YZ); rest = aussen(rest, U.DREIECK, YZ); a, b = schneide(d3, U.DREIECK.buffer(-.022), YZ)[:2]; D['dreieckglas'] = a.umbenannt(lack_s='glas'); D['dreieckrand'] = b.umbenannt(lack_s='glanz')
    # Fuge B-Säule nach oben, Naht oben
    bo = LineString([(.153, 1.72), (.150, 1.80)]).buffer(G, cap_style=2)
    def fenster(n, f, rand):
        g, k = schneide(n, f, YZ)[:2]; a, b = schneide(g, f.buffer(-rand, join_style=1), YZ)[:2]; return k, a.umbenannt(lack_s='glas'), b.umbenannt(lack_s='scheibenrand')
    # links: ein durchgehendes Seitenteil mit zwei Scheiben, Tankklappe in der Tür
    l = aussen(rest, bo, YZ); l, D['f1l_glas'], D['f1l_rand'] = fenster(l, U.F1, .034); l, D['f2l_glas'], D['f2l_rand'] = fenster(l, U.F2, .034); D['wand_l'] = l
    r = aussen(rest, bo, YZ); s, r = schneide(r, U.SCHIEB.buffer(-G), YZ)[:2]; r = aussen(r, U.SCHIEB.buffer(G), YZ); s, D['f1r_glas'], D['f1r_rand'] = fenster(s, U.F1, .034); r, D['f2r_glas'], D['f2r_rand'] = fenster(r, U.F2, .034); D['wand_r'] = r; D['schiebe'] = s
    # Laufschiene der Schiebetür: dunkle Nut rechts
    nut = Polygon([(-1.0, .934), (-2.050, .934), (-2.062, .940), (-2.062, .950), (-2.050, .956), (-1.0, .956)]); D['wand_r'] = aussen(D['wand_r'], nut, YZ); D['schiene_form'] = nut
    # Tankklappe links in der Tür: Fuge als schmaler Spalt
    tk = LineString(U.TANK).buffer(.0016, cap_style=2); D['tuer_l'] = aussen(D['tuer'], tk, YZ)
    return D


# ---------------------------------------------------------------- Front
LIPPE_H = .2150      # darunter bleiben die Stoßfänger immer dunkel


def frontteile(V):
    D = {}; v = aussen(V, U.VORN_OBEN.buffer(.0015), YZ); v = aussen(v, U.BOGEN_V, YZ); v = aussen(v, U.KOTFL.buffer(G, join_style=2), YZ); v = innen(v, box(1.7, 0, 3, 3), YZ)
    lampe = innen(v, U.LAMPE.buffer(-.0010), XZ); v = aussen(v, U.LAMPE.buffer(.0030), XZ); D['lampe_glas'] = lampe.umbenannt(plaste='klarglas')
    m, st = schneide(v, U.MAUL, XZ)[:2]; D['grillflaeche'] = innen(m, U.GRILL, XZ); m = aussen(m, U.GRILL, XZ); P = m.P; m.setze(P=P - m.N * (.004 + maul(P))[:, None]); m = neu_glatt(m, 50)
    # Schlitze unter dem Kennzeichen und seitliche Rippen
    def bahn(z0, dick, x1, hoch=.030): x = np.linspace(0, x1, 14); u = z0 + hoch * (x / .45) ** 2.6; return Polygon(np.r_[np.c_[x, u - dick / 2], np.c_[x, u + dick / 2][::-1]])
    slots = [bahn(.4335, .0085, .430), bahn(.4110, .0150, .405), bahn(.3870, .0095, .352, .034)]; rip = [Polygon([(np.interp(z, [.44, .47, .50, .54], [.365, .392, .418, .436]), z), (np.interp(z, [.44, .47, .50, .54], [.447, .470, .492, .515]), z), (np.interp(z, [.44, .47, .50, .54], [.447, .470, .492, .515]), z + .0032), (np.interp(z, [.44, .47, .50, .54], [.365, .392, .418, .436]), z + .0032)]) for z in np.arange(.4585, .536, .0128)]
    D['maul'] = aussen(m, unary_union(slots + rip), XZ); D['maul_schlitze'] = slots; D['maul_rippen'] = rip
    a, st = schneide(st, U.SCHLITZ, XZ)[:2]; D['schlitzflaeche'] = a; rf, st = schneide(st, U.RIPPE, XZ)[:2]; D['rippenflaeche'] = rf
    li, st = schneide(st, unary_union([U.LIPPE_V, U.SPANGE]), XZ)[:2]; st = st.umbenannt(plaste='lack_v'); st += li; D['stoss_v'] = st; return D


# ---------------------------------------------------------------- Heck
def heckteile(H, B):
    D = {}; _, k = trenne(H, lambda P: P[:, 1] - klappenfuge(P)); klappe = innen(k, U.KLAPPE_INNEN.buffer(-G, join_style=1).union(box(-.1, .36, .01, 1.9)), XZ); rest = aussen(k, U.KLAPPE_INNEN.buffer(G), XZ)
    lampe = innen(rest, box(0, .7275, 2, 1.2), XZ); D['rueck_glas'] = lampe.umbenannt(lack_h='rueckglas')
    # Kennzeichenmulde und Quernaht der Klappe
    unten = innen(klappe, box(-1, 0, 2, .7222), XZ); oben = innen(klappe, box(-1, .7250, 2, 3), XZ); P = unten.P; x, z = np.abs(P[:, 0]), P[:, 2]; t = np.clip((.7222 - z) / .165, 0, 1); d = .026 * (1 - F.stufe(0, 1, t)) * (1 - F.stufe(.355 - .10 * t, .445 - .10 * t, x))
    unten.setze(P=P + np.c_[np.zeros(len(P)), d, np.zeros(len(P))]); unten = neu_glatt(unten, 60)
    glas, oben = schneide(oben, U.HFENSTER, XZ)[:2]; g, r = schneide(glas, U.HFENSTER.buffer(-.045), XZ)[:2]; D['heck_glas'] = g.umbenannt(lack_h='glas'); D['heck_rand'] = r.umbenannt(lack_h='scheibenrand')
    b3, oben = schneide(oben, U.BREMS3, XZ)[:2]; D['brems3'] = b3.umbenannt(lack_h='rotglas'); D['klappe_oben'] = oben; D['klappe_unten'] = unten
    # Stoßfänger
    b = aussen(B, U.KLAPPE_INNEN.buffer(G), XZ); b = innen(b, box(0, 0, 2, .7230), XZ); unten = Polygon(np.r_[U.NAHT_H, [(-1.80, .0), (-9, .0), (-9, .80), (-2.52, .80)]]); b = innen(b, unten.buffer(-G), YZ); b = aussen(b, U.BOGEN_H, YZ); return D, _lippe(b, 'lack_h')


def stoss_seite(S, H):
    """Seitlicher Teil des hinteren Stoßfängers (gehört zur Seitenfläche, y > -2,42)."""
    unten = Polygon(np.r_[U.NAHT_H, [(-1.80, .0), (-9, .0), (-9, .725)]]); w = innen(S, unten.buffer(-G), YZ); return _lippe(aussen(w, U.BOGEN_H, YZ).umbenannt(lack_s='plaste'), 'lack_s')


def _lippe(n, lack):
    """Hinterer Stoßfänger: oben Lack, unten dunkle Lippe."""
    li, st = schneide(n, box(-9, 0, 9, LIPPE_H), XZ)[:2]; st = st.umbenannt(plaste=lack); st += li; return st


# ---------------------------------------------------------------- Haube, Scheibe, Dach
def _x_auf(f, y, z):
    y, z = np.broadcast_arrays(A(y, float), A(z, float)); O = np.stack([np.zeros_like(y), y, z], -1); P, _ = strahl(f, O, A([1., 0, 0]), .0, 1.2, 120); return P


def _gap_x():
    hf = U.haubenfuge(); w = (hf[:, 0] > 2.0) & (hf[:, 1] > .87) & (hf[:, 0] < 2.45); P = _x_auf(F.f_vorn, hf[w, 0], hf[w, 1]); return P[:, :2]


def haube(nu=5, nv=4):
    """Motorhaube, rechte Hälfte als Gitter [vorn→hinten][Mitte→rechts]; der Außenrand liegt genau auf der Haubenfuge."""
    hf = U.haubenfuge(); z = lambda y: np.interp(y, hf[:, 0], hf[:, 1])
    C = [(2.517, .893), (2.506, .922), (2.480, .953), (2.41, .998), (2.27, 1.055), (2.08, 1.119), (1.93, 1.161), (1.835, 1.182), (1.765, 1.194)]
    K = [(.505, 2.472, .8585), (.5065, 2.463, .885), (.516, 2.440, .914), (.553, 2.376, .945), (.640, 2.235, 1.014), (.715, 2.030, 1.079), (.768, 1.860, 1.124), (.800, 1.740, 1.151), (.824, 1.640, 1.174)]
    ye = list(np.r_[np.interp([.575, .592, .613, .665], *(lambda q: (q[::-1, 0], q[::-1, 1]))(_gap_x())), 2.18, 1.98, 1.82, 1.70, 1.6155]); E = _x_auf(F.f_vorn, ye, [float(z(q)) for q in ye]); N = []
    for i, ((cy, cz), k, e) in enumerate(zip(C, K, E)):
        k = A(k); c = A([0, cy, cz]); r = [c]
        for t in (.36, .70, .90): r.append(A([t * k[0], cy + (k[1] - cy) * t ** 2, cz + (k[2] - cz) * (np.interp(t, [.36, .70, .90], [.03, .13, .36]) if i == 0 else t ** (4.2, 3.0)[i - 1] if i < 3 else t ** 2.4)]))      # vorn fällt die Kante erst an der Spitze ab
        r.append(k); m = (k + e) / 2; q = einheit(np.cross(e - k, [0, 1, 0])); r.append(m + (q if q[2] > 0 else -q) * .06 * np.linalg.norm(e - k)); r.append(e); N.append(r)
    P, u, v = netzflaeche(N, nu, nv, knick_v=(4,), spiegel=True)
    # Rand genau auf die Fuge legen, Unterschied bis zur Haubensicke auslaufen lassen; Fugenbreite freilassen
    m = P.shape[1]; kn = 4 * nv; yk = P[:, -1, 1]; R = _x_auf(F.f_vorn, yk, z(yk)); NN = gradient(F.f_vorn, R, 3e-3); ta = np.gradient(R, axis=0); q = einheit(np.cross(ta, NN)); q = np.where((q[:, 2:] < 0), -q, q); R = R + q * .0020
    d = R - P[:, -1]; w = np.clip((np.arange(m) - kn) / (m - 1 - kn), 0, 1); return P + d[:, None] * w[None, :, None]


def scheibe(nu=5, nv=18):
    """Frontscheibe als Gitter [Zeile unten→oben][Spalte Mitte→rechts]."""
    C = [(1.655, 1.222), (1.47, 1.343), (1.28, 1.477), (1.07, 1.614), (.880, 1.7105)]; E = [(.752, 1.572, 1.198), (.738, 1.400, 1.322), (.722, 1.165, 1.468), (.706, .955, 1.594), (.690, .790, 1.692)]; t = np.linspace(0, 1, nv); u = np.linspace(0, 4, 4 * nu + 1)
    c = kubisch(np.arange(5), A(C))(u); e = kubisch(np.arange(5), A(E))(u); P = np.zeros((len(u), nv, 3))
    P[..., 0] = e[:, :1] * t; P[..., 1] = c[:, :1] + (e[:, 1:2] - c[:, :1]) * t ** 2.3; P[..., 2] = c[:, 1:] + (e[:, 2:] - c[:, 1:]) * t ** 2.1; return P


def dachgitter(ny=44):
    """Dach zwischen den Kanälen: Gitter [vorn→hinten][Mitte→rechts] mit zwei Sickenpaaren."""
    s = scheibe(1, 25)[-1]; x = np.r_[np.linspace(0, .36, 7), .400, .410, .4185, .4365, .445, .455, .490, .520, .5285, .537, .557, .5655, .574, .620, .652, .662]; yv = np.interp(x, s[:, 0], s[:, 1]) - .010; yh = -2.505 + .046 * np.clip(x / .70, 0, 1) ** 2.4 + G; t = np.r_[0, .008, .02, .04, np.linspace(.07, .985, ny), 1]
    P = np.zeros((len(t), len(x), 3)); P[..., 0] = x; P[..., 1] = yv + (yh - yv) * t[:, None]; P[..., 2] = F.dach(P[..., 0], P[..., 1])
    si = lambda a: F.stufe(a - .0125, a - .006, x) * F.stufe(a + .0125, a + .006, x); y = P[..., 1]; lang = F.stufe(.47, .42, y) * F.stufe(-2.36, -2.30, y); P[..., 2] -= .0055 * (si(.4275) + si(.547)) * lang
    z0 = np.interp(x, s[:, 0], s[:, 2]); P[0, :, 2] = z0 - .004; P[1, :, 2] = np.minimum(P[1, :, 2], z0 + .004); return P


def ganz(n):
    """Rechte Hälfte um die gespiegelte linke ergänzen und in der Mitte verschweißen."""
    q = Netz(); q += n; q += n.gespiegelt(); return verschweisse(q)


def scheibenteile():
    """Frontscheibe: klares Glas, schwarzer Siebdruckrand, Leiste unten; ganze Breite."""
    P = scheibe(); n = Netz().flaeche('glas', P); Q = np.stack(np.meshgrid(np.linspace(0, 1, P.shape[0]), np.linspace(0, 1, P.shape[1]), indexing='ij'), -1).reshape(-1, 2)
    q = lambda p: np.c_[np.abs(p[:, 0]), p[:, 2]]; r = A([[.752, 1.198], [.738, 1.322], [.722, 1.468], [.706, 1.594], [.690, 1.692]])
    x = np.linspace(0, .92, 13); unten = np.c_[x * .707, 1.262 - .020 * x ** 2.1]; oben = np.c_[.14 + (.648 - .14) * x, 1.671 - .015 * ((.14 + .508 * x) / .648) ** 2.1]
    ecke = rund([oben[-1], (.650, 1.656), (.707, 1.2415), unten[-1]], [0, .030, .035, 0]); innen_ = Polygon(np.r_[[(0, 1.590), (.070, 1.590), (.094, 1.602), (.124, 1.664)], oben[:-1], ecke, unten[::-1][1:]])
    g, rand = schneide(n, innen_, q)[:2]; return ganz(g), ganz(rand.umbenannt(glas='scheibenrand'))


def dachkanal():
    """Kanal zwischen Dach und Seitenwand mit Leiste (rechts); vorn schwarz, dahinter in Wagenfarbe."""
    n = Netz(); y = np.r_[np.linspace(1.56, .80, 26), np.linspace(.72, -2.440, 36), -2.468]; s = scheibe(1, 25)[-1]; hr = F.holm(np.minimum(y, 1.60)); ob = np.interp(y, *(lambda e: (e[::-1, 1], e[::-1, 0]))(scheibe(6, 3)[:, -1])); zs = np.interp(y, *(lambda e: (e[::-1, 1], e[::-1, 2]))(scheibe(6, 3)[:, -1]))
    v = y > .79; xi = np.where(v, ob, .662); zi = np.where(v, zs, F.dach(.662, y)); xa = hr[:, 0] - F.verjuengung(y, hr[:, 1]) * (y < 0); za = hr[:, 1]
    t = .012; P = np.stack([np.stack([xi, y, zi], -1), np.stack([xi + .003, y, zi - t], -1), np.stack([xa - .003, y, za - t - .002], -1), np.stack([xa, y, za], -1)], 1)
    k = int(np.argmax(y < .35)) + 1; n.flaeche('glanz', P[:k], winkel=40); n.flaeche('lack_o', P[k - 1:], winkel=40); return n


def windlauf():
    """Schwarze Abdeckung zwischen Haube und Frontscheibe (ganze Breite)."""
    h = haube()[-1]; h = h[h[:, 0] >= -1e-9]; s = scheibe(1, len(h))[0]; x = h[:, 0]; sx = np.interp(np.linspace(0, 1, len(h)), np.linspace(0, 1, len(s)), s[:, 0]); a = h + [0, -.004, -.006]; f = lambda i: np.interp(x * .752 / .835, s[:, 0], s[:, i]); e = np.stack([x * .752 / .835, f(1), f(2)], -1)
    P = np.stack([a + [0, 0, -.03], a, a * .72 + e * .28 + [0, 0, -.020], a * .35 + e * .65 + [0, 0, -.018], e + [0, .010, -.004], e + [0, .002, .0015]], 0); n = Netz().flaeche('plaste', P, winkel=50); E = A([[(.700, 1.700, 1.165), (.836, 1.632, 1.170)], [(.735, 1.545, 1.190), (.836, 1.560, 1.196)]]); n.flaeche('plaste', E, nach=(0, 0, 1)); return ganz(n)
