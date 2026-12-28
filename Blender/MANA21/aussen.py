"""Außen: Blech, Scheiben, Leuchten, Dach und Kleinteile des MAN A21 in der Ausführung der SÜC.
Rückgabe von baue(): {Name: dict(netz=Netz, ort=Drehpunkt, eltern=Name)}. Alle Netze stehen in Fahrzeugkoordinaten."""
import math
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
import haut as H
from haut import A, SV, SH, ZG, ZS, ZD, RD, UF, UHK, U0, U1, U2, U3, U4, U5, U6, U7, U8, YV, YH, RAD, ort, normale, halb, stueck, rand, platte, mulde, feld, links, spiegeln, aus_front, aus_heck, aus_seite, u_front, u_heck, u_seite, zunten
from netz import Netz, polys, dreiecke, rrecht, kreis, rund, rundeck, rundweg, kurve, spline1, einheit, verschiebe, drehe, streck, rahmen, gitter_t, glaette

TUER = {1: (4.228, 5.579), 2: (-1.688, -.337)}; TZ0, TZ1 = .304, 2.221
FL = .0022                                                                  # halbe Fugenbreite
BOGEN = [(2.758, .20), (2.758, .493), (2.766, .606), (2.792, .71), (2.832, .802), (2.885, .882), (2.95, .947), (3.024, .996), (3.106, 1.027), (3.194, 1.037), (3.394, 1.037), (3.482, 1.027), (3.564, .996), (3.639, .947), (3.703, .882), (3.756, .802), (3.796, .71), (3.822, .606), (3.831, .493), (3.831, .20)]
FENSTER = {'r': [(-5.573, -4.947, 1.83, 2.329, .05), (-4.788, -3.502, 2.092, 2.298, .05), (-4.827, -3.463, 1.498, 2.014, .03), (-3.350, -1.807, 1.498, 2.329, .03), (-.216, 1.153, 1.29, 2.329, .03), (1.268, 2.638, 1.29, 2.329, .03), (2.749, 4.118, 1.29, 2.329, .03)],
           'l': [(-5.573, -4.947, 1.83, 2.329, .05), (-4.827, -3.463, 1.498, 2.329, .03), (-3.350, -1.748, 1.498, 2.329, .03), (-1.628, -.397, 1.29, 2.329, .03), (-.277, 1.153, 1.29, 2.329, .03), (1.268, 2.638, 1.29, 2.329, .03), (2.749, 4.030, 1.29, 2.329, .03)]}
FAHRERFENSTER = [(5.512, 1.135), (4.345, 1.130), (4.190, 1.262), (4.190, 2.329), (5.490, 2.329)]
MARKER = {'r': [4.0225, 2.563, -.150, -1.8675, -3.2875, -5.7505], 'l': [2.53, .313, -1.91, -3.304, -5.7505]}


def u_(y, s): return float(y) if s == 'r' else float(links(y))
def seite(y0, y1, z0, z1, s, r=0.0, n=5): return feld(y0, y1, z0, z1, s == 'r', r, n)
def strich(pts, b=FL): return LineString([tuple(map(float, p)) for p in pts]).buffer(b, cap_style=2, join_style=2)
def beide(f): return unary_union([f, spiegeln(f)])
def um_heck(f): return affinity.affine_transform(f, [-1, 0, 0, 1, 2 * UHK, 0])
def dicht(p, d=.03): return H.dicht(A(p, float), d)


# ---------------------------------------------------------------- Felder der Haut
def ganz():
    u = np.unique(np.round(np.r_[np.linspace(U0, U1, 60), np.linspace(U1, U4, 90), np.linspace(U4, U5, 60), np.linspace(U5, U8, 90)], 6)); return Polygon(np.r_[np.c_[u, zunten(u)], [(U8, ZD), (U0, ZD)]])
def bogen(s, yv): f = Polygon([(y - 3.2945 + yv, z) for y, z in BOGEN]); return f if s == 'r' else affinity.affine_transform(f, [-1, 0, 0, 1, U4 + SV, 0])
BY = {'v': 3.2945, 'h': -2.5785}


def front_schwarz():
    r = H.RANDV; e = abs(float(u_seite(5.618, 2.735)) - UF); d = [tuple(p) for p in r[r[:, 1] < 2.72]] + [(1.296, 2.724), (e - .004, 2.738), (e, 2.742), (e, ZD)]
    return Polygon([(UF + a, z) for a, z in d] + [(UF - a, z) for a, z in d[::-1]]).buffer(0)


def heck_schwarz():
    r = [(0, 1.675), (.25, 1.6757), (.5, 1.679), (.70, 1.6855), (.85, 1.694), (.96, 1.7065), (1.02, 1.7185), (1.044, 1.735), (1.0525, 1.76), (1.054, 1.94), (1.052, 2.14), (1.043, 2.41), (1.027, 2.66), (1.020, 2.712), (1.004, 2.733)]
    return aus_heck([(-x, z) for x, z in r[:0:-1]] + r, d=.03)


def rueckleuchte():
    """Umriss der Rückleuchte in der Heckansicht (rechts), innen gebogen, außen bis auf die Ecke."""
    innen = [(1.030, 1.224), (.985, 1.205), (.950, 1.172), (.928, 1.130), (.914, 1.08), (.907, 1.02), (.903, .95), (.900, .88), (.898, .824)]; return Polygon(np.r_[dicht([(u_heck(x, z), z) for x, z in innen]), dicht([(u_heck(1.2355, .824), .824), (u_heck(1.2325, 1.224), 1.224)], .03)]).buffer(0)


SW = aus_front([(.880, .594), (1.186, .578), (1.187, .688), (.910, .703)], [.012, .012, .014, .02]); BL = aus_front([(.850, .434), (1.167, .424), (1.175, .509), (.857, .496)], [.012, .012, .012, .014])
KENN_V = aus_front([(-.262, .347), (.262, .347), (.262, .477), (-.262, .477)], .004)
OVAL = lambda: aus_seite([(-5.768 + .0905 * math.copysign(abs(math.cos(w)) ** (2 / 2.6), math.cos(w)), 1.7875 + .1555 * math.copysign(abs(math.sin(w)) ** (2 / 2.6), math.sin(w))) for w in np.linspace(0, 2 * np.pi, 49)[:-1]])
MULDE_H = [(-.443, .773), (.443, .773), (.487, .806), (.528, .815), (.528, .952), (-.528, .952), (-.528, .815), (-.487, .806)]


def fugen():
    """Alle Blechfugen als schmale Flächen auf der Haut."""
    f = []; F = lambda pts, art='v', b=FL: f.append(strich([(float(u_front(x, z)) if art == 'v' else float(u_heck(x, z)), z) for x, z in dicht(pts, .03)], b))
    for s in 'rl':
        U = lambda y: u_(y, s); S = lambda pts, b=FL: f.append(strich([(U(y), z) for y, z in pts], b)); f.append(strich([(float(u_seite(-5.6285, .8, s == 'r')), .30), (float(u_seite(-5.6285, .8, s == 'r')), ZD)], .003))
        S([(5.612, .30), (5.612, 2.742)], .0025)
        if s == 'r': S([(-4.886, .30), (-4.886, ZG)]); S([(1.247, .305), (1.247, .81), (2.655, .81), (2.655, .305)], .0018); S([(-4.488, .860), (-4.776, .860), (-4.776, 1.146), (-4.488, 1.146), (-4.488, .860)], .0016)
        else: S([(-3.45, .30), (-3.45, ZG)]); S([(-4.47, .30), (-4.47, ZG)]); S([(-3.45, 1.073), (-4.47, 1.073)]); S([(5.095, .305), (5.095, .802), (4.178, .802), (4.178, .305)], .0018); S([(5.095, .8035), (4.178, .8035)], .0045)
        o = [(float(u_seite(y, z, s == 'r')), z) for y, z in dicht([(5.612, .855), (5.700, .926), (5.790, .999)])]; f.append(strich(o))
    for v in (1, -1):
        F([(v * x, z) for x, z in [(.857, .9435), (.823, .885), (.745, .745), (.668, .603), (.617, .515), (.603, .503), (.545, .491), (.35, .483), (0, .479)]], b=.0028); F([(v * .612, .507), (v * .775, .507)]); F([(v * .773, .507), (v * .714, .345)])
        F([(v * .880, .806), (v * .880, .44)], 'h'); F([(v * 1.054, 1.735), (v * 1.048, 1.63), (v * 1.037, 1.30), (v * 1.031, 1.225)], 'h', .003); F([(v * .898, .8135), (v * .487, .8135), (v * .443, .773), (0, .773)], 'h', .003); F([(v * .898, .8135), (v * 1.236, .8135)], 'h', .0025)
    for s in 'rl':                                                       # Heckecke: Fuge über der Leuchte bis zum Band, untere Fuge zum Stoßfänger, ovale Klappe
        g = lambda pts: [(float(u_seite(y, z, s == 'r')), z) for y, z in dicht(pts)]
        f.append(strich(g([(-5.752, 1.2275), (-5.630, 1.2275)]), .0022)); f.append(strich(g([(-5.752, .8135), (-5.752, 1.226)]), .002)); f.append(strich(g([(-5.752, .8135), (-5.6305, .8135)]), .0018))
        o = OVAL(); o = o if s == 'r' else spiegeln(o)
        o = unary_union(polys(affinity.translate(o, H.UM if o.bounds[0] < U0 else 0))); f.append(o.buffer(.0018).difference(o.buffer(-.0018)))
    g = unary_union(f); w = affinity.translate(g, H.UM); return unary_union([g, w]).intersection(sbox(U0, 0, U8, ZD))


# ---------------------------------------------------------------- Blech, schwarzes Band, Scheiben
def blech():
    n = Netz(); G = ganz(); fu = fugen(); FS, HS = front_schwarz(), heck_schwarz(); band, loch, glas = [], [], []
    for s in 'rl':
        U = lambda y: u_(y, s); b = seite(-5.6262, 5.606 if s == 'r' else 5.556, ZG, ZS, s)
        if s == 'l': b = b.union(Polygon([(U(5.556), 1.082), (U(4.335), 1.079), (U(4.300), 1.086), (U(4.150), 1.205), (U(4.115), ZG), (U(4.0), ZG + .01), (U(5.556), ZG + .01)]).buffer(0))
        band.append(b); [loch.append(bogen(s, y)) for y in BY.values()]
        fe = [seite(a, c, z0, z1, s, r) for a, c, z0, z1, r in FENSTER[s]] + ([] if s == 'r' else [rundeck([(U(y), z) for y, z in FAHRERFENSTER], [.05, .03, .03, .05, .05])]); glas += fe
    tueren = [feld(a, b, 0, TZ1) for a, b in TUER.values()]; gr = [rrecht(-5.556, z - .0095, -4.957, z + .0095, .0095) for z in GITTER]; band = unary_union(band).difference(unary_union(tueren)); schwarz = unary_union([band, FS, HS])
    lampen = [beide(SW), beide(BL), rueckleuchte(), um_heck(rueckleuchte())]; k_h = aus_heck(MULDE_H, [.02, .02, .02, .02, .015, .015, .02, .02]); aus = unary_union(tueren + loch + lampen + [k_h] + gr)
    dach_naht = strich([(U0, ZS), (U1 + .02, ZS)], .0015).union(strich([(U4 - .02, ZS), (U5, ZS)], .0015))
    # Oberkante der weißen Frontmaske läuft als feiner Streifen an der schwarzen Blende entlang
    wulst = [-.030, -.019, -.011, -.006, -.0028, -.0010, 0.]; streif = Netz()
    for c in H.ringe(FS):
        c = c[:-1]; c = H.dicht(np.r_[c, c[:1]], .02); e1 = einheit(c[1:] - c[:-1]); e0 = np.roll(e1, 1, 0); m = einheit(e0 + e1); q = np.c_[-m[:, 1], m[:, 0]]; p = c[:-1]; w = (p[:, 1] < 1.30) & (np.abs(p[:, 0] - UF) < 1.40); k = np.nonzero(w & np.roll(w, -1))[0]; k = k[np.argsort((k - k[np.nonzero(np.diff(k) > 1)[0][0] + 1]) % len(p))] if (np.diff(k) > 1).any() else k; k = np.r_[k, (k[-1] + 1) % len(p)]
        R = np.array([ort(*(p[k] + q[k] * a).T) for a in wulst]); streif.flaeche('lack', R, nach=(0, 1, 0), winkel=70); saum = Polygon(np.r_[p[k] + q[k] * wulst[0], (p[k] + q[k] * .01)[::-1]]).buffer(0)
    lack = G.difference(unary_union([schwarz, aus, fu, saum])); n += stueck('lack', lack); n += streif
    n += stueck('fuge', fu.intersection(G).difference(unary_union([aus, FS, HS])), -.004)
    # schwarzes Band: vom Dach bis zur Gürtellinie, die Scheiben sitzen bündig darin
    pf = unary_union([strich([(u_(y, s), ZG), (u_(y, s), ZS)], .0018) for s in 'rl' for y in (-4.886, -3.407, -1.688 if s == 'l' else -1.74, -.337 if s == 'l' else -.28, 1.213, 2.692, 4.10 if s == 'l' else 4.17)]).difference(unary_union(tueren).buffer(.02)); an = [seite(2.0, 2.507, 2.417, 2.677, 'r', .012), seite(2.735, 4.045, 2.417, 2.677, 'r', .012), seite(3.140, 3.560, 2.425, 2.672, 'l', .012)]
    n += stueck('band', band.difference(unary_union(glas + gr + [pf] + an))); n += stueck('bandfuge', pf, -.002); [n.anhang(rand('band', g, [(0, -.028), (0, -.001), (.001, 0)]).umgedreht()) for g in glas]; n += stueck('glas', unary_union(glas), -.0005); n += stueck('glas_anzeige', unary_union(an), -.0005)
    # Blechkanten an Türen und Radläufen
    kant = unary_union(tueren + loch).intersection(G)
    n += rand('lack', kant, [(0, -.035), (0, -.003), (-.0015, -.0004), (-.003, 0)], .04, wo=lambda p: p[:, 1] > .312).umgedreht()
    # Motorgitter rechts hinten: Schlitze mit Lamellen dahinter
    for q, z in zip(gr, GITTER): m = 'lack' if z < ZG - .01 else 'band'; n += mulde(m, q, .022); n += stueck('dunkel', q, -.022)
    n += front(FS); n += heck(HS, k_h); n += leuchten(); n += klappen(); return n
GITTER = [.5605 + .03850 * i for i in range(22)]


def front(FS):
    """Schwarze Frontblende: Windschutzscheibe, Anzeigenscheibe, matter Wischerbereich, seitliche Druckränder."""
    n = Netz(); X = lambda x, z: float(u_front(x, z, False)); rahm = lambda x0, x1, zu, zo, ru, ro: aus_front([(-x0, zu), (x0, zu), (x1, zo), (-x1, zo)], [ru, ru, ro, ro], lippe=False)
    unten = [(-UF * 0 + UF + s * d, z) for s, L in ((-1, (1.262, 1.21, 1.10, .9, .6, .3)), (1, (0, .3, .6, .9, 1.10, 1.21, 1.262))) for d in L for z in [1.088 - .006 * (d / 1.2) ** 2 + (.016 * max(0, d - 1.05) / .2)]]
    wisch = FS.intersection(Polygon([(UF - 1.6, .8)] + [(UF - 1.6, 1.10)] + unten + [(UF + 1.6, 1.10), (UF + 1.6, .8)]).buffer(0)); klar = rahm(1.158, 1.128, 1.168, 2.112, .06, .035); oben = rahm(1.140, 1.105, 2.212, 2.640, .02, .03); naht = strich([(UF - 1.5, 2.192), (UF + 1.5, 2.192)], .004).intersection(FS); licht = rahm(1.150, 1.150, 2.126, 2.133, 0, 0)
    n += stueck('blende', wisch, 0); n += rand('blende', wisch.intersection(sbox(0, 1.0, 99, 2)), [(0, -.006), (0, 0)], .05, wo=lambda p: p[:, 1] > 1.05) if False else Netz(); rest = FS.difference(wisch); kappe = rest.intersection(sbox(0, 2.700, 99, 3)); rest = rest.difference(kappe)
    lampe = [kreis(X(v * 1.092, 2.515), 2.515, .0165, 20) for v in (1, -1)]; n += stueck('frontkappe', kappe); n += stueck('fuge', strich([(UF - 1.5, 2.700), (UF + 1.5, 2.700)], .0018).intersection(FS), .0004)
    n += stueck('frontdruck', rest.difference(unary_union([klar, oben, naht, licht] + lampe))); n += stueck('fuge', naht, -.004); n += stueck('glas_front', klar); n += stueck('glas_ziel', oben); n += stueck('scheibenlinie', licht)
    for q, s in zip(lampe, 'RL'): n += mulde('chrom', q, .012, 'Licht_Umriss_vorn'); n += stueck('glas_klar', q, -.001)
    return n


def heck(HS, k_h):
    n = Netz(); X = lambda x, z: float(u_heck(x, z)); klar = aus_heck([(-.952, 1.858), (0, 1.848), (.952, 1.858), (.915, 2.345), (.215, 2.345), (.155, 2.288), (-.155, 2.288), (-.215, 2.345), (-.915, 2.345)], [.03, 0, .03, .03, .02, .03, .03, .02, .03]); ziel = aus_heck([(-.222, 2.392), (.222, 2.392), (.218, 2.636), (-.218, 2.636)], .012)
    la = {(v, z): kreis(X(v * .928, z), z, .039, 28) for v in (1, -1) for z in (2.584, 2.461)}; n += stueck('heckscheibe', HS.difference(unary_union([klar, ziel] + list(la.values())))); n += stueck('glas_heck', klar); n += stueck('glas_ziel', ziel)
    for (v, z), q in la.items(): n += mulde('gummi', q, .006, None); n += stueck('Licht_Blinker_hinten_' + ('R' if v > 0 else 'L') if z > 2.5 else 'Licht_Bremse', q, -.004)
    # Kennzeichenmulde
    n += mulde('lack', k_h, .024, 'lack', .008); return n


def leuchten():
    """Scheinwerfer, Blinker/Nebellicht und Rückleuchten mit Innenleben."""
    n = Netz()
    for v, s in ((1, 'R'), (-1, 'L')):
        sp = (lambda f: f) if v > 0 else spiegeln
        # --- Scheinwerfer: dunkles Gehäuse, Projektionslinse innen, Freiflächenreflektor außen
        q = sp(SW); n += mulde('lampenrahmen', q, .050, 'lampenrahmen', .003); n += stueck('glas_klar', q.buffer(-.001), -.001)
        for x, z, r, mat in ((.969, .644, .042, 'Licht_Abblend_' + s), (1.092, .637, .038, 'Licht_Fern_' + s)):
            u = float(u_front(v * x, z)); P0 = ort(u, z); N = normale(u, z); N = einheit(N * [.35, 1, 0]); m = np.eye(4); m[:3, 0] = einheit(np.cross([0, 0, 1], N)); m[:3, 1] = [0, 0, 1]; m[:3, 2] = N; m[:3, 3] = P0 - N * .046
            f = rrecht(-.056, -.043, .056, .043, .012); n.prisma('reflektor', f.difference(kreis(0, 0, r)), 0, .018, .004, m); n.dreh('reflektor', [(r * .62, .001), (r * .86, .008), (r, .018), (r + .003, .024), (r + .005, .018)], n=32, mx=m); n.dreh(mat, [(0, .0225), (r * .35, .0215), (r * .62, .018), (r * .80, .012), (r * .86, .008)][::-1], n=32, mx=m, winkel=60)
        # Standlicht als schmale Leiste unter der Linse
        n += stueck('Licht_Stand', sp(aus_front([(.90, .5985), (1.03, .5925), (1.03, .598), (.901, .604)])), -.030)
        # --- unten: orange Blinker außen, klares Nebel-/Tagfahrlicht innen
        q = sp(BL); t = float(u_front(v * 1.030, .47)); teil = sbox(t, 0, 99, 3) if v < 0 else sbox(0, 0, t, 3); bl, ne = q.intersection(teil), q.difference(teil)
        n += mulde('lampenrahmen', q, .030, None, .003); n += stueck('reflektor', ne, -.030); n += stueck('Licht_Nebel', rrecht(*(lambda c: (c.x - .042, c.y - .016, c.x + .042, c.y + .016))(ne.centroid), .014), -.022); n += stueck('glas_klar', ne.buffer(-.0015), -.001); n += stueck('Licht_Blinker_' + s, bl.buffer(-.0015), -.0015)
        for i in range(5): n += stueck('lampensteg', sp(aus_front([(.875 + .033 * i, .442), (.878 + .033 * i, .442), (.880 + .033 * i, .490), (.877 + .033 * i, .490)])), -.018)
        # --- Rückleuchte: rot, weiß, rot; innen ein roter Bogen mit runder Leuchte
        q = rueckleuchte(); q = q if v > 0 else um_heck(q); n += mulde('gummi', q, .012, 'gummi', .003); hu = lambda x, z: float(u_heck(v * x, z)); kasten = lambda x0, x1, z0, z1: aus_heck([(v * x0, z0), (v * x1, z0), (v * x1, z1), (v * x0, z1)], .004)
        rk = kreis(hu(.9625, .886), .886, .037, 28); innen = q.buffer(-.003).intersection(aus_heck([(v * .80, .80), (v * 1.034, .80), (v * 1.034, 1.25), (v * .80, 1.25)])); n += stueck('Licht_Schluss', innen.difference(rk.buffer(.004)), .001); n += rand('ruecklicht', innen.difference(rk.buffer(.004)), [(0, -.01), (0, 0), (.001, .001)])
        n += mulde('chrom', rk, .010, None); n += stueck('Licht_Nebelschluss' if v < 0 else 'reflektor_dunkel', rk, -.008); n += stueck('glas_klar', rk, 0)
        for mat, z0, z1 in (('Licht_Bremse', 1.093, 1.222), ('Licht_Rueckfahr', .963, 1.085), ('Licht_Schluss', .826, .956)): k = q.buffer(-.003).intersection(kasten(1.042, 1.26, z0, z1)); n += stueck(mat, k, .003); n += rand('ruecklicht' if mat != 'Licht_Rueckfahr' else 'glas_weiss', k, [(0, -.01), (0, .001), (.002, .003)])
        k = q.intersection(kasten(1.062, 1.225, 1.045, 1.052)); n += stueck('lampensteg', k, .0036)
    return n


def klappen():
    """Rundkappen, Tankklappe, seitliche Markierungsleuchten, Reflektoren, Riegel."""
    n = Netz(); mitte = lambda y, z, s, ab=0.: (lambda u: (ort(u, z, ab), normale(u, z)))(u_(y, s))
    def rahm(y, z, s): p, N = mitte(y, z, s); m = np.eye(4); ex = einheit(np.cross([0, 0, 1.], N)); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, np.cross(N, ex), N, p; return m
    for s in 'rl':
        for y in MARKER[s]:
            f = seite(y - .0605, y + .0605, .524, .568, s, .008); f = f if y > SH else (lambda g: g if s == 'r' else g)(aus_seite([(y - .0605, .524), (y + .0605, .524), (y + .0605, .568), (y - .0605, .568)], s == 'r')); f = affinity.translate(f, H.UM) if f.bounds[0] < U0 else f
            n += platte('gummi', f, .003, 0, uv=None); n += platte('Licht_Seite', f.buffer(-.004), .014, .005, .001)
        # runder Reflektor / Seitenblinker hinter der Fronttür bzw. am linken Radlauf
        y, z = ((4.028, .7665) if s == 'r' else (3.985, .765)); m = rahm(y, z, s); n.dreh('gummi', [(.0435, 0), (.0435, .006), (.040, .010), (.036, .010)], n=32, mx=m); n.dreh('Licht_Blinker_' + ('R' if s == 'r' else 'L'), [(.036, .008), (.034, .016), (.026, .021), (.012, .0235), (0, .024)], n=32, mx=m, winkel=60)
        if s == 'l': f = seite(3.94, 4.06, .518, .562, s, .008); n += platte('gummi', f, .003, 0); n += platte('Licht_Seite', f.buffer(-.004), .014, .005, .001)
        for y, z in (((-3.93, .40), (-5.05, .405), (4.60, .36)) if s == 'l' else ((-5.25, .455), (1.45, .355), (2.45, .355))): m = rahm(y, z, s); n.dreh('stahl', [(.014, 0), (.014, .001), (.012, .002), (0, .002)], n=20, mx=m); n.quader_mm('dunkel', (-.007, -.002, .0018), (.007, .002, .0024), mx=m)
    # Notventile (Nothahn) vorn und an Tür 2: schwarze Kappe mit Griffmulde
    for y, z in ((4.028, 1.0775), (.160, 1.0775)):
        m = rahm(y, z, 'r'); n.dreh('plaste', [(.0495, 0), (.0495, .004), (.046, .007), (.041, .007), (.039, .003), (0, .001)], n=36, mx=m); n.prisma('plaste', rrecht(-.036, -.010, .036, .010, .009), .001, .0085, .003, m)
    # Griff der Tankklappe
    f = rrecht(-4.532, .966, -4.496, 1.042, .012); n += stueck('dunkel', f, .0006)
    return n


# ---------------------------------------------------------------- Dach
def dach():
    """Dachhaut mit Wölbung, Klimaanlage nach den SÜC-Fotos (zwei Hutzen vorn, Teil mit Luftschlitzen dahinter), zwei Dachluken, Lüfter."""
    n = Netz(); u = np.linspace(U0, U8, 500)[:-1]; P = ort(u, np.full(len(u), ZD)); form = Polygon(P[:, :2]).buffer(0); hd = lambda x: ZD + H.DACH * np.clip(1 - (A(x) / 1.15) ** 2, 0, 1)
    schw = sbox(-2, 5.617, 2, 9); rx = np.linspace(-1.15, 1.15, 24); ry = np.r_[np.arange(-6, 6.01, .5)]
    for mat, f in (('dach', form.difference(schw)), ('frontkappe', form.intersection(schw))):
        p, t = H.zerlege(f, rx, ry); g = 2 * H.DACH * p[:, 0] / 1.15 ** 2; n.dazu(np.c_[p, hd(p[:, 0])], t, mat, einheit(np.c_[g, np.zeros(len(p)), np.ones(len(p))]))
    # --- Dachluken
    for y0, y1 in ((3.061, 3.987), (-3.041, -2.115)):
        f = rrecht(-.40, y0, .40, y1, .07); n.prisma('dach', f, 2.77, 2.815, .010); n.prisma('dach', f.buffer(-.022, join_style=1), 2.80, 2.846, .016); n.prisma('dach', f.buffer(-.085, join_style=1), 2.84, 2.853, .006)
        for v in (-1, 1): n.quader('gummi', (.05, .03, .012), (v * .41, (y0 + y1) / 2, 2.805), .004)
    # --- Lüfter hinten rechts
    f = rrecht(.39, -4.890, .65, -4.547, .03); n.prisma('dach', f, 2.77, 2.872, .012); n.dreh('dach', [(.098, 2.868), (.098, 2.892), (.086, 2.908), (.055, 2.916), (0, 2.918)], (.52, -4.718, 0), n=32); n.dreh('dunkel', [(.092, 2.871), (.092, 2.884)], (.52, -4.718, 0), n=32)
    n += klimaanlage(hd); n.quader('dach', (.10, .16, .035), (-.55, 4.75, 2.80), .015); n.dreh('plaste', [(.022, 2.80), (.018, 2.815), (.004, 2.83), (.0025, 2.95), (0, 2.951)], (-.55, 4.78, 0), n=12); return n


def _haube(y0, y1, x0, x1, hoch, ecken, n_y=40, n_x=36, k=3.2):
    """Weiche Haube über einem Rechteck: Höhe aus Randabständen (vorn, hinten, seitlich verschieden steil)."""
    lv, lh, ls = ecken; s = lambda a, b, t: np.sin(np.linspace(0, np.pi / 2, t)) ; yy = np.unique(np.r_[y0 + lh * (1 - np.cos(np.linspace(0, np.pi / 2, 9))), np.linspace(y0 + lh, y1 - lv, n_y), y1 - lv * (1 - np.cos(np.linspace(0, np.pi / 2, 12)))]); xx = np.unique(np.r_[x0 + ls[0] * (1 - np.cos(np.linspace(0, np.pi / 2, 8))), np.linspace(x0 + ls[0], x1 - ls[1], n_x // 3), x1 - ls[1] * (1 - np.cos(np.linspace(0, np.pi / 2, 8)))])
    Y, X = np.meshgrid(yy, xx, indexing='ij'); a = np.clip((y1 - Y) / lv, 0, 1); b = np.clip((Y - y0) / lh, 0, 1); c = np.clip((X - x0) / ls[0], 0, 1); d = np.clip((x1 - X) / ls[1], 0, 1); f = lambda t: (1 - (1 - t) ** k) ** (1 / k); g = f(a) * f(b) * f(c) * f(d); return X, Y, g


def klimaanlage(hd):
    """Klimagerät der SÜC-Wagen: hinten ein breiter Kasten mit zwei Luftschlitzen je Seite, davor zwei Buckel und dazwischen das tiefer liegende dunkle Lüfterfeld."""
    n = Netz(); z0 = 2.772; X, Y, g = _haube(-.47, 1.66, -1.0, 1.0, 0, (.12, .17, (.075, .075))); n.flaeche('dach', np.stack([X, Y, z0 + g * (2.987 - z0 - .012 * X ** 2)], -1), nach=(0, 0, 1), winkel=50)
    for v in (-1, 1):
        for z, a, b in ((2.905, -.16, 1.47), (2.850, -.30, 1.33)): m = rahmen((v * 1.0005, 0, z), (0, v, 0), (0, 0, 1)); n.prisma('dunkel', rrecht(min(v * a, v * b), -.008, max(v * a, v * b), .008, .008), -.03, .0012, mx=m)
        X, Y, g = _haube(1.18, 2.70, .315, 1.025, 0, (.62, .55, (.11, .40)), 20, 26, 2.6); n.flaeche('dach', np.stack([v * X, Y, z0 + g * (3.022 - z0)], -1), nach=(0, 0, 1), winkel=70)
    n.quader('dunkel', (.66, .92, .15), (0, 1.98, 2.838), .012); n.quader('dach', (.66, .10, .05), (0, 2.46, 2.80), .02)
    for y in (1.79, 2.17): n.dreh('plaste', [(.172, 2.912), (.172, 2.920), (.160, 2.922), (.158, 2.914)], (0, y, 0), n=36); [n.dreh('plaste', [(r, 2.914), (r, 2.919), (r - .004, 2.919), (r - .004, 2.914)], (0, y, 0), n=30) for r in (.14, .115, .09, .065)]; n.dreh('plaste', [(.045, 2.913), (.045, 2.920), (.03, 2.923), (0, 2.924)], (0, y, 0), n=24)
    return n


# ---------------------------------------------------------------- Unterseite, Radkästen
def unten():
    """Schürzeninnenseite, Radkästen, Bodenblech, Achsen und grobe Unterbauteile."""
    n = Netz(); B = [(y - 3.2945, z) for y, z in BOGEN]
    for yv in BY.values():
        xi = .535 if yv < 0 else .650                                                   # Innenseite des Radkastens, hinten Platz für Zwillingsreifen
        for v in (1, -1):
            c = A([(y * 1.03 + yv, .20 if z < .21 else .493 + (z - .493) * 1.035 if z > .493 else z) for y, z in B]); n.flaeche('radkasten', np.stack([np.c_[np.full(len(c), v * x), c] for x in (1.235, xi)], 1), nach=(0, 0, -1), winkel=60)
            f = Polygon(np.r_[c, [(c[-1, 0], .20)]]).buffer(0); n.platte('radkasten', affinity.scale(f, v, 1, origin=(0, 0)), 0, rahmen((v * xi, 0, 0), (0, v, 0), (0, 0, 1)))
            n.quader('unterbau', (.16, .20, .36), (v * (xi + .09), yv, .345), .04); n.zylinder('unterbau', (v * (xi + .05), yv, RAD), (v * 1.0, yv, RAD), .09, n=18, fase=.02)
        n.quader('unterbau', (2 * xi + .06, .17, .13), (0, yv, .235), .03)                # Portalachse unter dem Gang
    # Boden: Ränder folgen der Unterkante
    u = np.linspace(U0, U8, 400)[:-1]; z = zunten(u); P = ort(u, z); K = P * [.985, .996, 1]; k = len(P); i = np.arange(k); ym = P[:, 1]; frei = np.ones(k, bool)
    for y in BY.values(): frei &= (np.abs(ym - y) > .535) | (np.abs(P[:, 0]) < 1.1)
    i = i[frei & np.roll(frei, -1)]; j = (i + 1) % k; n.dazu(np.r_[P, K + [0, 0, .004]], np.r_[np.c_[i, k + j, j], np.c_[i, k + i, k + j]], 'unterbau', winkel=30)
    inn = Polygon(K[:, :2]).buffer(0); rad = [sbox(v * .60 if v > 0 else -1.4, y - .56, 1.4 if v > 0 else -.60, y + .56) for v in (1, -1) for y in BY.values()]; inn = inn.difference(unary_union(rad)); q, t = H.zerlege(inn, np.linspace(-1.2, 1.2, 5), np.r_[-4.884, np.arange(-6, 6.1, .5), 5.612]); zz = np.interp(q[:, 1], [-5.95, -5.939, -4.884, 5.612, 5.939, 5.96], [.4435, .442, .304, .304, .345, .348]) + .004; m = Netz().dazu(np.c_[q, zz], t[:, [0, 2, 1]], 'unterbau', winkel=20); n += m
    n.quader('unterbau', (1.5, 1.3, .20), (0, -4.6, .33), .03); n.zylinder('unterbau', (-.55, -.9, .215), (-.55, .9, .215), .095, n=20, fase=.02); n.quader('unterbau', (.6, 1.1, .16), (.55, .3, .25), .02); n.zylinder('stahl', (.35, -5.5, .36), (.35, -5.97, .36), .055, n=20); return n
