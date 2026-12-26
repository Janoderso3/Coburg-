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
    return (.0045 * F.stufe(0, .007, d) + .019 * F.stufe(.004, .050, d)) * F.stufe(.55, .83, x)


def maul(P):
    """Einsatz zwischen den Scheinwerfern: Rippenfeld liegt etwas tiefer als das Kennzeichenfeld."""
    x, z = np.abs(P[..., 0]), P[..., 2]; g = np.interp(z, [.40, .44, .47, .50, .55, .60, .66, .72], [.10, .285, .345, .385, .425, .452, .478, .50]); return .009 * F.stufe(g - .004, g + .008, x) * F.stufe(.62, .54, z) + .009 * F.stufe(.456, .444, z) * F.stufe(g + .012, g - .012, x)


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
    zu = np.r_[np.arange(.345, 1.50, .026 * fein)]; m = int(13 / fein); z = np.r_[zu, np.full(m, 1.50)]; ph = np.radians(np.r_[np.zeros(len(zu)), np.linspace(5, 69, m)]); th = np.radians(np.r_[np.linspace(0, 58, int(15 / fein)), np.linspace(58, 90, int(20 / fein))[1:]])
    Ph, Nh = F.strahlen(F.f_heck, F.YN_H, z, th, -1, ph); H = Netz().flaeche('lack_h', Ph, N=Nh, wende=True)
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
def frontteile(V):
    D = {}; v = aussen(V, U.VORN_OBEN.buffer(.0015), YZ); v = aussen(v, U.BOGEN_V, YZ); v = aussen(v, U.KOTFL.buffer(G, join_style=2), YZ); v = innen(v, box(1.7, 0, 3, 3), YZ)
    lampe = innen(v, U.LAMPE.buffer(-.0010), XZ); v = aussen(v, U.LAMPE.buffer(.0030), XZ); D['lampe_glas'] = lampe.umbenannt(plaste='klarglas')
    m, st = schneide(v, U.MAUL, XZ)[:2]; D['grillflaeche'] = innen(m, U.GRILL, XZ); m = aussen(m, U.GRILL, XZ); P = m.P; m.setze(P=P - m.N * (.004 + maul(P))[:, None]); m = neu_glatt(m, 50)
    # Schlitze unter dem Kennzeichen und seitliche Rippen
    def bahn(z0, dick, x1, hoch=.030): x = np.linspace(0, x1, 14); u = z0 + hoch * (x / .45) ** 2.6; return Polygon(np.r_[np.c_[x, u - dick / 2], np.c_[x, u + dick / 2][::-1]])
    slots = [bahn(.4335, .0085, .430), bahn(.4110, .0150, .405), bahn(.3870, .0095, .352, .034)]; rip = [Polygon([(np.interp(z, [.44, .47, .50, .54], [.365, .392, .418, .436]), z), (np.interp(z, [.44, .47, .50, .54], [.447, .470, .492, .515]), z), (np.interp(z, [.44, .47, .50, .54], [.447, .470, .492, .515]), z + .0032), (np.interp(z, [.44, .47, .50, .54], [.365, .392, .418, .436]), z + .0032)]) for z in np.arange(.4585, .536, .0128)]
    D['maul'] = aussen(m, unary_union(slots + rip), XZ); D['maul_schlitze'] = slots; D['maul_rippen'] = rip
    a, st = schneide(st, U.SCHLITZ, XZ)[:2]; D['schlitzflaeche'] = a; rf, st = schneide(st, U.RIPPE, XZ)[:2]; D['rippenflaeche'] = rf
    D['stoss_v'] = st; return D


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
    b = aussen(B, U.KLAPPE_INNEN.buffer(G), XZ); b = innen(b, box(0, 0, 2, .7230), XZ); unten = Polygon(np.r_[U.NAHT_H, [(-1.80, .0), (-9, .0), (-9, .80), (-2.52, .80)]]); b = innen(b, unten.buffer(-G), YZ); b = aussen(b, U.BOGEN_H, YZ)
    return D, b


def stoss_seite(S, H):
    """Seitlicher Teil des hinteren Stoßfängers (gehört zur Seitenfläche, y > -2,42)."""
    unten = Polygon(np.r_[U.NAHT_H, [(-1.80, .0), (-9, .0), (-9, .725)]]); w = innen(S, unten.buffer(-G), YZ); return aussen(w, U.BOGEN_H, YZ).umbenannt(lack_s='plaste')


# ---------------------------------------------------------------- Haube, Scheibe, Dach
def _x_auf(f, y, z):
    y, z = np.broadcast_arrays(A(y, float), A(z, float)); O = np.stack([np.zeros_like(y), y, z], -1); P, _ = strahl(f, O, A([1., 0, 0]), .0, 1.2, 120); return P


def haube(nu=6, nv=5):
    hf = U.haubenfuge(); yo = np.interp; z = lambda y: np.interp(y, hf[:, 0], hf[:, 1])
    C = [(2.517, .893), (2.506, .922), (2.480, .953), (2.41, .998), (2.27, 1.055), (2.08, 1.119), (1.90, 1.168), (1.765, 1.193)]
    K = [(.500, 2.466, .888), (.505, 2.456, .905), (.516, 2.436, .921), (.556, 2.376, .948), (.640, 2.240, 1.008), (.722, 2.030, 1.074), (.772, 1.820, 1.119), (.797, 1.655, 1.186)]
    ye = [2.418, 2.404, 2.384, 2.33, 2.19, 1.98, 1.78, 1.6155]; E = _x_auf(F.f_vorn, ye, [float(z(q)) for q in ye]); N = []
    for (cy, cz), k, e in zip(C, K, E):
        k = A(k); c = A([0, cy, cz]); r = [c]
        for t in (.36, .70): r.append(A([t * k[0], cy + (k[1] - cy) * t ** 2, cz + (k[2] - cz) * t ** 2.4]))
        r.append(k); m = (k + e) / 2; q = einheit(np.cross(e - k, [0, 1, 0])); r.append(m + (q if q[2] > 0 else -q) * .0045); r.append(e); N.append(r)
    P, u, v = netzflaeche(N, nu, nv, knick_v=(3,), spiegel=True)
    # Rand genau auf die Fuge legen, Unterschied bis zur Haubensicke auslaufen lassen; Fugenbreite freilassen
    m = P.shape[1]; c = (m - 1) // 2; kn = c + 3 * nv; yk = P[:, -1, 1]; R = _x_auf(F.f_vorn, yk, z(yk)); NN = gradient(F.f_vorn, R, 3e-3); ta = np.gradient(R, axis=0); q = einheit(np.cross(ta, NN)); q = np.where((q[:, 2:] < 0), -q, q); R = R + q * .0020
    d = R - P[:, -1]; w = np.clip((np.arange(m) - kn) / (m - 1 - kn), 0, 1); P = P + d[:, None] * w[None, :, None]; dl = d * [-1, 1, 1]; P = P + dl[:, None] * w[::-1][None, :, None]; return P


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
