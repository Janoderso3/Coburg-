"""Anbauteile außen: Kühlergrill, Stern, Scheinwerfer, Rückleuchten, Spiegel, Griffe, Wischer, Räder, Radhäuser, Unterboden, Schilder."""
import numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from netz import *
import form as F
import umriss as U
from merk import gemerkt

A = np.asarray


def vorn_y(x, z, f=None):
    """y der Frontfläche bei (x, z)."""
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); P, _ = strahl(f or F.f_vorn, np.stack([x, np.full_like(x, 1.2), z], -1), A([0, 1., 0]), 0, 1.5, 120); return P[..., 1]


def hinten_y(x, z, f=None):
    x, z = np.broadcast_arrays(A(x, float), A(z, float)); P, _ = strahl(f or F.f_heck, np.stack([x, np.full_like(x, -1.8), z], -1), A([0, -1., 0]), 0, 1.2, 120); return P[..., 1]


def flaeche_xz(mat, x, z, yf, d=0.0, vorn=True, winkel=40, uv=None):
    """Gitter in der Vorder-/Rückansicht auf die Fläche yf(x,z) gelegt; d = Abstand davor (+) oder dahinter (-)."""
    X, Z = np.meshgrid(x, z, indexing='xy') if np.ndim(x) == 1 else (x, z); Y = yf(X, Z) + (d if vorn else -d); return Netz().flaeche(mat, np.stack([X, Y, Z], -1), nach=(0, 1 if vorn else -1, 0), winkel=winkel, uv=uv)


# ---------------------------------------------------------------- Kühlergrill
def _breite_grill():
    e = A(U.GRILL.exterior.coords); w = e[:, 0] > .40; e = e[w]; o = np.argsort(e[:, 1]); return lambda z: np.interp(z, e[o, 1], e[o, 0])


def grill():
    """Kühlergrill rechts: drei Lamellen, Schlitze mit Stegen, dunkler Hintergrund. Oberfläche ganz leicht hinter der Einfassung."""
    n = Netz(); xe = _breite_grill(); t = np.r_[np.linspace(0, .90, 13), .94, .97, 1.0]; fy = lambda x, z: vorn_y(x, z) - .010
    B = [[(-.004, .8885), (-.002, .872), (-.001, .850), (.0015, .8425), (.0015, .8375), (-.004, .831), (-.026, .8135), (-.060, .8115)],
         [(-.060, .7835), (-.030, .7815), (-.017, .768), (-.007, .748), (-.0010, .7355), (.0005, .7310), (-.003, .7250), (-.020, .7200), (-.060, .7185)],
         [(-.060, .6900), (-.030, .6880), (-.017, .675), (-.007, .656), (-.0010, .6435), (.0005, .6390), (-.003, .6330), (-.020, .6285), (-.060, .6270)]]
    for b in B:
        b = A(b); X = xe(b[:, 1])[:, None] * t - .0015 * (t > .99); zz = np.repeat(b[:, 1:2], len(t), 1); Y = fy(X, np.full_like(X, b[len(b) // 2, 1])) + b[:, :1]; n.flaeche('grill', np.stack([X, Y, zz], -1), nach=(0, 1, 0), winkel=38)
    # Zierkanten der Lamellen
    for z0, z1 in ((.8370, .8432), (.7305, .7360), (.6385, .6440)):
        x = np.linspace(.09, .455, 14); y = fy(x, np.full_like(x, (z0 + z1) / 2)) + .0022; h = np.interp(x, [.09, .12, .40, .455], [1, 1, 1, .15]); m = (z0 + z1) / 2
        P = np.stack([np.stack([x, y - .003, m + h * (z1 - z0) / 2 + .0008], -1), np.stack([x, y + .0004, m + h * (z1 - z0) / 2 - .0004], -1), np.stack([x, y + .0004, m - h * (z1 - z0) / 2 + .0004], -1), np.stack([x, y - .003, m - h * (z1 - z0) / 2 - .0008], -1)], 0); n.flaeche('grillkante', P, winkel=25, nach=(0, 1, 0))
    # Stege in den Schlitzen
    for z0, z1 in ((.780, .815), (.687, .7205), (.598, .6285)):
        for x in (.130, .245, .365, .455):
            y = float(fy(x, (z0 + z1) / 2)); n.quader_mm('grill', (x - .0016, y - .055, z0 - .004), (x + .0016, y - .012, z1 + .004))
    # unterer Rand und Hintergrund (Kühler)
    x = np.linspace(0, .50, 8); n.flaeche('schwarz', np.stack([np.stack([x, fy(x, x * 0 + .75) - .064, np.full(8, z)], -1) for z in (.8825, .585)], 0), nach=(0, 1, 0))
    x = np.linspace(.44, .66, 6); n.flaeche('schwarz', np.stack([np.stack([x, vorn_y(x, x * 0 + .86) - .050, np.full(6, z)], -1) for z in (.893, .82)], 0), nach=(0, 1, 0)); return n


def stern(r=.107, y=None, z=.737, mat='chrom', dick=.010):
    """Stern im Ring (Ansicht von vorn, Mitte x = 0). Liefert Netz in Fahrzeugkoordinaten mit Vorderseite nach +y."""
    n = Netz(); ri = r * .885; w = np.linspace(-.5, 1.5, 9) * np.pi; rm, rr = (r + ri) / 2, (r - ri) / 2
    ring = [(rm - rr * np.cos(a), .004 + rr * .85 * np.sin(a)) for a in np.linspace(-.2, np.pi + .2, 7)][::-1]; n.dreh(mat, ring, n=48, winkel=60)
    q = r * .125; h = dick
    P = [(0, 0, h)]; T = []
    for k in range(3):
        a = np.radians(90 + 120 * k); b = np.radians(90 + 120 * k + 60); P += [(ri * 1.02 * np.cos(a), ri * 1.02 * np.sin(a), .0035), (q * np.cos(b), q * np.sin(b), .0008)]
    for k in range(3): s0, s1, sv = 1 + 2 * k, 2 + 2 * k, 2 + 2 * ((k - 1) % 3); T += [(0, s0, s1), (0, sv, s0)]
    n.dazu(P, T, mat, winkel=5); m = rahmen((0, 0, 0), (-1, 0, 0), (0, 0, 1)); m[:3, 3] = (0, y or 0, z); return n.kopie(m)


def stern_vorn():
    """Stern vorn mit Trägerscheibe und Kragen."""
    z = .737; y = float(vorn_y(0., z)) - .004; n = Netz(); m = (0, y, z); a = (0, 1, 0)
    n.dreh('grill', [(.1235, -.070), (.1235, -.018), (.1205, -.006), (.1125, .0005), (.1075, .0015), (.1070, -.002)], m, a, 48, winkel=35); n.dreh('glanz', [(.108, .0005), (.095, .0015), (.05, .0040), (0, .0048)], m, a, 48, winkel=60); n += stern(.1070, y + .0030, z, 'chrom', .013)
    n.quader('grill', (.040, .05, .030), (0, y - .030, .6135), .006); n.zylinder('schwarz', (0, y - .012, .6135), (0, y - .0035, .6125), .0085, n=16); n.zylinder('glanz', (0, y - .006, .6135), (0, y - .0030, .6125), .0055, n=14); return n


def frontschild():
    """Kennzeichenträger vorn; das Schild selbst ist ein eigenes Teil."""
    y = float(vorn_y(0., .519)); n = Netz(); n.quader('plaste', (.530, .016, .122), (0, y - .002, .518), .004); return n


def schild(y, z, vorn=True, dz=0.0):
    """Kennzeichen 520 × 110 mm, Bild 0–1."""
    P = A([[(-.26, 0, -.055), (.26, 0, -.055)], [(-.26, 0, .055), (.26, 0, .055)]]); uv = A([[(0, 1), (1, 1)], [(0, 0), (1, 0)]], float); s = -1 if vorn else 1; P = P * [s, 1, 1] if vorn else P
    P[..., 1] += P[..., 2] * dz; n = Netz().flaeche('kennzeichen', P + [0, y, z], uv=uv, winkel=20, nach=(0, 1 if vorn else -1, 0)); return n


def lufteinlass(E):
    """Gitter hinter den Schlitzen von Stoßfänger und Einsatz sowie die seitlichen Rippen (rechts)."""
    n = Netz(); r = lambda q, d, m: q.kopie().umbenannt(plaste=m).setze(P=q.P - q.N * d)
    x = np.linspace(0, .425, 10); f = lambda x, z: vorn_y(x, z)
    n += flaeche_xz('schwarz', x, A([.262, .345]), f, -.055); n += flaeche_xz('schwarz', x * 1.06, A([.360, .475]), f, -.050)
    for xs in (.135, .27): 
        y = float(f(xs, .30)); n.quader_mm('plaste', (xs - .002, y - .05, .282), (xs + .002, y - .010, .328)); y = float(f(xs, .41)); n.quader_mm('plaste', (xs - .0018, y - .05, .372), (xs + .0018, y - .014, .452))
    # Rippenfeld im seitlichen Einlass
    rf = E['rippenflaeche']; g = r(rf, .016, 'schwarz'); n += g; c = U.RIPPE; q = lambda P: P[:, [0, 2]]
    for z in np.arange(.318, .492, .0165):
        st = box(.5, z, 1.0, z + .0085); a, _ = schneide(rf, st, q)[:2]
        if len(a): b = a.kopie(); n += b.setze(P=b.P - b.N * .0045); n += kante(b, .012, .001)
    return n


# ---------------------------------------------------------------- Scheinwerfer
ABBLEND = Polygon(kurve([(.792, .884), (.745, .862), (.693, .836), (.6985, .790), (.712, .729), (.752, .742), (.803, .775), (.846, .806), (.840, .850)], 5, zu=True))
FERN = kreis(.6335, .7520, .0610, 40)
BLINKSTREIF = Polygon(np.r_[kurve([(.5775, .872), (.60, .8835), (.64, .8995), (.695, .9205), (.76, .945), (.838, .972)], 4), kurve([(.838, .972), (.848, .952), (.840, .930), (.80, .910), (.742, .887), (.690, .860), (.640, .832), (.605, .800), (.5650, .7600)], 4)[1:]])
F_LINSE = lambda x, z: vorn_y(x, z)


def _schale(n, mat, form, mitte, tiefe, d0, ringe=6, seg=24, winkel=12, versatz=(0, 0)):
    """Spiegelschale: vom Formrand zur Mitte hin tiefer, mit Facetten."""
    c = A(mitte); L = form.exterior; t = np.linspace(0, 1, seg + 1)[:-1]; R = A([L.interpolate(a, normalized=True).coords[0] for a in t]); s = np.linspace(1, .14, ringe); P = np.zeros((ringe, seg, 3)); y0 = F_LINSE(R[:, 0], R[:, 1]) - d0; ym = y0.mean()
    for i, a in enumerate(s): q = c + (R - c) * a; P[i, :, 0], P[i, :, 2] = q[:, 0] + versatz[0] * (1 - a), q[:, 1] + versatz[1] * (1 - a); P[i, :, 1] = (y0 * a + ym * (1 - a)) - tiefe * (1 - a ** 2) ** .8
    n.flaeche(mat, P, ring_v=True, nach=(0, 1, 0), winkel=winkel); return P[-1].mean(0)


def scheinwerfer(E):
    """Rechter Scheinwerfer: Glas, Gehäuse, Fern- und Abblendspiegel, Blinkerstreifen mit Birne. Liefert (fest, dict der leuchtenden Teile, Orte)."""
    n = Netz(); g = E['lampe_glas']; q = lambda P: P[:, [0, 2]]; gl = g.kopie(); n_glas = Netz(); n_glas += gl
    geh = g.kopie().umbenannt(klarglas='lampengrau'); geh.setze(P=geh.P - geh.N * .030); fl = unary_union([ABBLEND, FERN]); a = schneide(geh, unary_union([fl, BLINKSTREIF.buffer(-.003)]), q)[1]; n += a; n += kante(a, .045, .002)
    m1 = _schale(n, 'spiegel', ABBLEND, (.765, .805), .070, .032, 6, 22, 8); m2 = _schale(n, 'spiegel', FERN, (.6335, .752), .060, .032, 6, 20, 8)
    st = g.kopie().umbenannt(klarglas='spiegel'); st.setze(P=st.P - st.N * .016); st = schneide(st, BLINKSTREIF, q)[0]; n += st; n += kante(st, .02, .001)
    # Rippen im Blinkerstreifen
    r = g.kopie().umbenannt(klarglas='klarglas2'); r.setze(P=r.P - r.N * .008); n_glas += schneide(r, BLINKSTREIF, q)[0]
    L = {}
    def birne(mat, p, r=.010): return Netz().dreh(mat, [(0, -r), (r * .75, -r * .7), (r, 0), (r * .75, r * .7), (0, r)], p, (0, 1, 0), 12, winkel=60)
    n += birne('birne', m1 + [0, .020, 0], .009); n += birne('birne', m2 + [0, .020, 0], .009); pb = A([.684, float(F_LINSE(.684, .874)) - .012, .876]); n += birne('orange', pb, .011)
    def leucht(form, d, mat): k = g.kopie().umbenannt(klarglas=mat); k.setze(P=k.P - k.N * d); return schneide(k, form, q)[0]
    L['abblend'] = leucht(ABBLEND.buffer(.002), .0295, 'licht_w'); L['fern'] = leucht(FERN.buffer(.002), .0295, 'licht_w')
    teil = LineString([(.755, .80), (.715, .99)]); vorn_ = BLINKSTREIF.intersection(Polygon([(.50, .70), (.735, .70), (.735, 1.02), (.50, 1.02)])); hint = BLINKSTREIF.difference(vorn_)
    L['blink'] = leucht(vorn_, .0150, 'licht_o'); L['tfl'] = leucht(hint, .0150, 'licht_w')
    # dunkles Dreieck innen und Dichtrand
    n += kante(g, .012, .0008, mat='schwarz')
    orte = dict(abblend=tuple(m1 + [0, .075, 0]), fern=tuple(m2 + [0, .065, 0]), blink=(.660, float(F_LINSE(.660, .870)) + .004, .870), tfl=(.79, float(F_LINSE(.79, .935)) + .004, .935)); return n, n_glas, L, orte


# ---------------------------------------------------------------- Rückleuchte
def rueckleuchte(H):
    """Rechte Rückleuchte: Felder rot/weiß/rot, leicht gestuft. H = Fläche der Leuchte (Material rueckglas)."""
    q = lambda P: P[:, [0, 2]]; n = Netz(); felder = [('r_kappe', 1.030, 1.20), ('r_schluss', .8805, 1.0265), ('r_weiss', .8105, .8775), ('r_unten', .700, .8070)]; T = {}
    for name, a, b in felder: k = schneide(H, box(0, a, 2, b), q)[0].umbenannt(rueckglas='rueckleuchte'); T[name] = k; n += k; n += kante(k, .006, .0012)
    g = H.kopie().umbenannt(rueckglas='schwarz'); g.setze(P=g.P - g.N * .0055); n += g
    def lz(form, d, mat): k = H.kopie().umbenannt(rueckglas=mat); k.setze(P=k.P + k.N * d); return schneide(k, form, q)[0]
    def feld(z0, z1, x0=.5, x1=1.2, r=.008): return rrecht(x0, z0, x1, z1, r)
    L = {}; e = .0012
    L['schluss'] = lz(unary_union([box(.5, .990, 1.2, 1.0245), box(.5, .940, 1.2, .965), box(.5, .886, 1.2, .912)]), e, 'licht_r'); L['brems'] = lz(box(.5, .883, 1.2, 1.0245), e * 1.6, 'licht_r2')
    L['blink'] = lz(box(.835, .8125, 1.2, .8755), e, 'licht_o'); L['rueck'] = lz(box(.5, .8125, .8335, .8755), e, 'licht_w'); L['nebel'] = lz(box(.5, .735, .8335, .802), e, 'licht_r2'); return n, L


# ---------------------------------------------------------------- Spiegel
SP_T = np.arctan(.477); SP_M = rahmen((1.0135, .9707, 1.1800), (np.cos(SP_T), -np.sin(SP_T), 0), (0, 0, 1))       # Ebene der Spiegelöffnung: u nach außen, v hoch, w nach hinten
_sp = lambda p: np.c_[(A(p)[:, 0] - 1.0135) / np.cos(SP_T), A(p)[:, 1] - 1.1800]
SP_RAND = _sp([(.9047, 1.2540), (.9140, 1.2630), (.9527, 1.2660), (1.001, 1.2612), (1.0499, 1.2490), (1.0813, 1.2325), (1.1015, 1.2105), (1.1165, 1.1825), (1.1225, 1.1563), (1.1175, 1.1330), (1.0963, 1.1010), (1.0870, 1.0975), (1.0362, 1.0977), (.966, 1.1002), (.9400, 1.1065), (.9290, 1.1190), (.9166, 1.1862)])
SP_GLAS = _sp([(.9205, 1.2455), (.9265, 1.2512), (.9603, 1.2506), (1.0207, 1.2445), (1.0480, 1.2385), (1.0671, 1.2270), (1.0815, 1.2000), (1.0911, 1.1710), (1.0920, 1.1480), (1.0836, 1.1310), (1.0730, 1.1190), (1.0650, 1.1157), (1.0042, 1.1140), (.9553, 1.1155), (.9465, 1.1235), (.9346, 1.1726)])


@gemerkt('anbau', 'brett', 'karosse')
def aussenspiegel():
    """Rechter Außenspiegel nach dem Pressefoto: Gehäuse mit Fuß und Fuge, Glas (eigenes Teil), Blinkleuchte. Liefert (gehaeuse, glas, blinker, mitte, Grenzen)."""
    import weich as W; from brett import bogen, stufe, band, dicht
    ra, gl_ = W.vieleck(bogen(SP_RAND, 4)), W.vieleck(bogen(SP_GLAS, 4)); R, o = SP_M[:3, :3], SP_M[:3, 3]
    def lokal(x, y, z): a, b, c = x - o[0], y - o[1], z - o[2]; return a * R[0, 0] + b * R[1, 0] + c * R[2, 0], a * R[0, 1] + b * R[1, 1] + c * R[2, 1], a * R[0, 2] + b * R[1, 2] + c * R[2, 2]
    def kappe(x, y, z): u, v, w = lokal(x, y, z); t = np.clip(-w / .118, 0, 1.4); enger = .058 * t ** 2 * stufe(-.110, .030, u) - .050 * t * stufe(.0, -.110, u); return W._min_max(W._min_max(ra(u, v) + enger + .010 * t ** 2, -w - .118 + .30 * np.maximum(-u - .02, 0), .070), w, .007) * .93
    fuss = W.plus(.020, W.stab((.845, 1.108, 1.105), (.930, 1.062, 1.128), .024, .030), W.stab((.845, 1.075, 1.112), (.930, 1.050, 1.128), .022, .028))
    loch = lambda x, y, z: (lambda u, v, w: W._zug(gl_(u, v) - .0035, w - .043, .055, .002))(*lokal(x, y, z)); f = W.minus(.003, W.plus(.018, kappe, fuss), loch); n = W.netzhaut(f, (.835, .870, 1.070), (1.150, 1.160, 1.300), .0036, 3200, 'spiegelkappe', lambda P: P[:, 0] > .850)
    m = n.P[n.T].mean(1); u, v, w = lokal(m[:, 0], m[:, 1], m[:, 2]); k, q = schneide(n, Polygon(bogen(SP_GLAS, 4)).buffer(.0036), lambda P: np.stack(lokal(P[:, 0], P[:, 1], P[:, 2])[:2], -1), w > -.016)[:2]; q += k.umbenannt(spiegelkappe='schwarz'); n = q
    p = dicht(bogen(SP_RAND, 4), .010, True); P = W.anlegen(f, o + np.c_[p * 1.0, np.full(len(p), -.021)] @ R.T, 8); n += band(P, einheit(W.gradient(f, P)), .0024, 'schwarz', .0006, True)
    # Glas mit Knicklinie und Zeichen des Totwinkel-Warners
    fs = Polygon(bogen(SP_GLAS, 4)).buffer(.0010).simplify(.0004); gl = Netz().platte('spiegelglas', fs, -.0085, mx=SP_M); li = _sp([(1.0512, 1.2360), (1.0563, 1.198), (1.0555, 1.1698), (1.0491, 1.1160)]); li = LineString(kurve(li, 5)).buffer(.0005).intersection(fs); n.platte('schwarz', li, -.0080, mx=SP_M); d = _sp([(1.0650, 1.1590), (1.0596, 1.1445), (1.0710, 1.1445)]); d = Polygon(d); n.platte('blinkhell', d, -.0080, mx=SP_M)
    # LED-Blinkleuchte außen an der Kappe
    u = np.linspace(-.030, .104, 20); Q = W.auf(f, o + np.c_[u, -.006 + .10 * u, np.full(20, -.24)] @ R.T, R[:, 2]); b = band(Q, einheit(W.gradient(f, Q)), .0105, 'blinkhell', .0011); e = np.c_[gl.P[:, 0], gl.P[:, 2]]; return n, gl, b, gl.P.mean(0), (e[:, 0].min(), e[:, 0].max(), e[:, 1].min(), e[:, 1].max())


# ---------------------------------------------------------------- Griffe, Leuchte, Schiene
def griff(y0, y1, z, dz=.0):
    """Bügelgriff rechts mit Mulde (dunkel) zwischen y0 (vorn) und y1 (hinten) auf Höhe z."""
    n = Netz(); y = np.linspace(y0, y1, 15); t = np.linspace(0, 1, 15); zz = z + dz * (t - .5); h = .0125 + .0035 * np.sin(np.pi * t); x = F.seite(y, zz); a = .034 * np.sin(np.pi * np.clip(t * 1.0, 0, 1)) ** .45
    weg = np.stack([x + a - .006, y, zz], -1); pr = [(.0085 * np.cos(w), 1.0 * np.sin(w)) for w in np.linspace(0, 2 * np.pi, 15)[:-1]]
    P = np.stack([np.stack([weg[:, 0] + .0088 * np.sign(np.cos(w)) * abs(np.cos(w)) ** .7, weg[:, 1], weg[:, 2] + h * np.sign(np.sin(w)) * abs(np.sin(w)) ** .8], -1) for w in np.linspace(0, 2 * np.pi, 15)[:-1]], 1); n.flaeche('griff', P, ring_v=True, winkel=50, nach='aus')
    for e, s in ((0, 1), (-1, -1)): n.dazu(np.r_[P[e], [P[e].mean(0)]], [(i, (i + 1) % 14, 14) if s > 0 else ((i + 1) % 14, i, 14) for i in range(14)], 'griff')
    # Mulde: flache dunkle Schale dahinter
    ym = (y0 + y1) / 2; yy = np.linspace(ym + .085, ym - .085, 13); zz = np.linspace(z - .042, z + .042, 7); Y, Z = np.meshgrid(yy, zz, indexing='ij'); d = np.clip(1 - ((Y - ym) / .085) ** 2 - ((Z - z) / .042) ** 2, 0, 1); X = F.seite(Y, Z) + .0012 - .0 * d; f = ((Y - ym) / .085) ** 2 + ((Z - z) / .042) ** 2 <= 1.0
    el = np.linspace(0, 2 * np.pi, 33)[:-1]; ri = A([(ym + .083 * c * np.cos(w), z + .040 * c * np.sin(w)) for c in (1, .72, .36) for w in el]).reshape(3, 32, 2); P = np.zeros((3, 32, 3)); P[..., 1:] = ri; P[..., 0] = F.seite(ri[..., 0], ri[..., 1]) + A([.0014, .0010, .0006])[:, None]; P = np.concatenate([P, np.tile(P[-1].mean(0), (1, 32, 1))]); n.flaeche('schwarz', P, ring_v=True, winkel=60, nach=(1, 0, 0))
    return n


def seitenblinker():
    """Kleine Leuchte am Kotflügel."""
    f = U.BLINK.buffer(.0015); e = A(f.exterior.coords)[:-1]; c = A([1.315, .747]); P = []
    for s, d in ((1, -.002), (.96, .0035), (.62, .0062), (.2, .0070)): q = c + (e - c) * s; P.append(np.c_[F.seite(q[:, 0], q[:, 1]) + d, q])
    P = A(P); n = Netz().flaeche('blinkhell', P, ring_v=True, winkel=60, nach=(1, 0, 0)); return n


def schiene():
    """Laufschiene der Schiebetür in der rechten Seitenwand: Nut mit dunklem Grund und Kante."""
    n = Netz(); y = np.linspace(-1.02, -2.062, 24); x = F.seite(y, np.full(24, .945)); pr = [(-.0005, .9335), (-.014, .9365), (-.032, .9375), (-.032, .9525), (-.010, .9535), (-.0005, .9565)]
    P = np.stack([np.stack([x + a, y, np.full(24, b)], -1) for a, b in pr], 1); n.flaeche('schwarz', P, winkel=30, nach=(1, 0, 0)); return n


# ---------------------------------------------------------------- Wischer
def wischer_vorn(px, laenge, blatt, winkel0):
    """Frontwischer in Ruhelage; Arm liegt auf der Scheibe. px = Drehpunkt x, winkel0 = Lage in der Scheibenebene (Grad, 0 = nach rechts). Liefert (netz, ort, achse)."""
    import karosse as K
    s = K.scheibe(4, 41); k = Netz().flaeche('x', s)
    o = A([px, 1.700 - .10 * (abs(px) / .75) ** 2, 1.196 - .010 * (abs(px) / .75) ** 2]); nn = einheit([0, .588, .809]); ex = A([1., 0, 0]); ey = np.cross(nn, ex); n = Netz(); w = np.radians(winkel0); d = ex * np.cos(w) + ey * np.sin(w); q = np.cross(nn, d)
    def aufsitz(p):   # auf die Scheibe loten
        a = abs(p[0]); c = s[:, :, 0]; j = np.clip(np.searchsorted(s[0, :, 0], a), 1, s.shape[1] - 1); sp = np.array([[np.interp(a, s[i, :, 0], s[i, :, m]) for m in (1, 2)] for i in range(s.shape[0])]); t = sp @ [ey[1], ey[2]]; h = sp @ [nn[1], nn[2]]; u = p[1] * ey[1] + p[2] * ey[2]; i = np.argsort(t); return np.interp(u, t[i], h[i])
    ho = lambda p: aufsitz(p) - (p[1] * nn[1] + p[2] * nn[2])
    n.zylinder('schwarz', o - nn * .030, o + nn * .016, .013, n=16, fase=.002); n.zylinder('schwarz', o + nn * .014, o + nn * .020, .016, .013, n=16)
    L = laenge; pts = [o + nn * .012, o + d * .08 + nn * .016]; e = o + d * (L - blatt * .5); e = e + nn * (ho(e) + .020); pts += [o + d * .24 + nn * (.5 * ho(o + d * .24) + .5 * .016 + .012), e]; br = [.011, .010, .008, .005]
    W = kurve(pts, 5); b = np.interp(np.linspace(0, 1, len(W)), [0, .3, .6, 1], br); P = np.stack([np.stack([W + q * (s1 * b)[:, None] + nn * h for s1, h in ((-1, -.003), (-1, .002), (-.5, .0055), (.5, .0055), (1, .002), (1, -.003))], 1)], 0)[0]; n.flaeche('schwarz', P, ring_v=True, winkel=35, nach='aus')
    # Wischblatt
    t = np.linspace(-.5, .5, 17) * blatt; B = [];
    for a in t: p = o + d * (L - blatt * .5 + a); p = p + nn * (ho(p) + .0015); B.append(p)
    B = A(B); h = .013 * (1 - (2 * t / blatt) ** 4 * .75); P = np.stack([B + q * .0012, B + q * .0045 + nn * .006, B + q * .0045 + nn * (h[:, None] * .75), B + nn * h[:, None], B - q * .0045 + nn * (h[:, None] * .75), B - q * .0045 + nn * .006, B - q * .0012], 1); n.flaeche('gummi', P, ring_v=True, winkel=35, nach='aus'); n.quader('schwarz', (.05, .014, .012), (0, 0, 0), .003, mx=rahmen(e - nn * .004, d, q)); return n, o, nn


def heckwischer():
    """Heckwischer in Ruhelage (zeigt nach links). Liefert (netz, ort, achse)."""
    z0 = 1.118; x0 = .02; o = A([x0, float(hinten_y(x0, z0)), z0]); nn = einheit([0, -1, .10]); n = Netz(); n.zylinder('schwarz', o - nn * .01, o + nn * .030, .022, .017, n=18, fase=.003); x = np.linspace(x0, x0 - .30, 9); y = hinten_y(np.abs(x), np.full(9, z0) + .012) - np.interp(x, [x0 - .3, x0 - .1, x0], [.016, .026, .026]); z = z0 + .004 + (x0 - x) * .055
    P = np.stack([np.stack([x, y - b, z + a], -1) for a, b in ((-.011, 0), (-.009, .006), (.009, .006), (.011, 0))], 1); n.flaeche('schwarz', P, winkel=35, nach=(0, -1, 0)); x = np.linspace(x0 - .15, x0 - .53, 15); z = z0 + .010 + (x0 - x) * .045; y = hinten_y(np.abs(x), z)
    P = np.stack([np.stack([x, y - b, z + a], -1) for a, b in ((-.0015, .001), (-.006, .008), (-.005, .014), (.005, .014), (.006, .008), (.0015, .001))], 1); n.flaeche('gummi', P, winkel=35, nach=(0, -1, 0)); n.quader('schwarz', (.045, .014, .018), (x0 - .33, float(hinten_y(.31, z0 + .025)) - .014, z0 + .025), .004); return n, o, nn


# ---------------------------------------------------------------- Räder
def rad(kappe=True):
    """Rad 225/55 R17 um den Ursprung, Achse = x, Außenseite nach +x. Reifen 225 breit, Halbmesser 340."""
    n = Netz(); R, b = .3400, .1125; rf = .2205; pr = [(rf - .006, -.095), (rf + .004, -.101), (.250, -.1105), (.285, -.1125), (.312, -.108), (.330, -.098), (.3375, -.085), (R, -.070)]; N = 56
    W = pr + [(R, -.052), (R - .0075, -.0515), (R - .0075, -.0445), (R, -.044), (R, -.0085), (R - .0075, -.008), (R - .0075, .008), (R, .0085), (R, .044), (R - .0075, .0445), (R - .0075, .0515), (R, .052)] + [(a, -h) for a, h in pr[::-1]]
    P = Netz().dreh('reifen', W, (0, 0, 0), (-1, 0, 0), N, winkel=28); 
    # Bild: u um den Umfang, v über das Profil (Abwicklung)
    a = np.arctan2(P.P[:, 2], P.P[:, 1]) / (2 * np.pi); r = np.hypot(P.P[:, 1], P.P[:, 2]); x = P.P[:, 0]; fl = r > .3315; v = np.where(fl, .5 + x / .225 * .5, np.clip((r - .2145) / .12, 0, 1) * .24 + .005); P.uv(lambda p, q: np.c_[p[:, 1] / .70 + .5, .5 - p[:, 2] / .70]); n += P
    # Felge
    fe = [(.2125, .094), (.2215, .099), (.2230, .094), (.2150, .078), (.2050, .060), (.1980, .030), (.1960, -.02), (.2050, -.070), (.2150, -.092), (.2225, -.097), (.2190, -.100)]; n.dreh('stahl', fe, (0, 0, 0), (1, 0, 0), 40, winkel=35); n.dreh('stahl', [(.198, .032), (.186, .040), (.150, .030), (.100, .022), (.075, .034), (0, .036)], (0, 0, 0), (1, 0, 0), 40, winkel=40)
    if kappe:
        # Radblende mit 20 Schlitzen
        prof = lambda r: np.interp(r, [0, .040, .048, .060, .075, .170, .190, .205, .2165], [.060, .060, .066, .070, .072, .083, .088, .092, .088]); k = 20; form = kreis(0, 0, .2165, 120); lo = []
        for i in range(k):
            w = 2 * np.pi * i / k; c, s = np.cos(w), np.sin(w); q = rund([(.0830, -.0040), (.1650, -.0125), (.1810, -.0105), (.1810, .0105), (.1650, .0125), (.0830, .0040)], [.003, .02, .006, .006, .02, .003], 3); lo.append(Polygon(np.c_[q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c]))
        fl = form.difference(unary_union(lo)); ri = [0, .030, .044, .052, .062, .078, .100, .130, .158, .172, .186, .198, .208]; m = Netz()
        for a, c in zip(ri, ri[1:] + [.2166]):
            rg = kreis(0, 0, c, 120 if c > .07 else 60).difference(kreis(0, 0, a, 120 if a > .07 else 60)) if a else kreis(0, 0, c, 60); m.platte('radblende', fl.intersection(rg))
        p = m.P; m.setze(P=np.c_[p[:, :2], prof(np.hypot(p[:, 0], p[:, 1]))]); m = neu_glatt(verschweisse(m), 32); m += kante(m, .016, .0012); g = Netz(); g += m
        # Kappe mit Stern
        g.dreh('glanz', [(.0385, .0575), (.0385, .0615), (.036, .0635), (0, .0645)], n=32); st = stern(.0300, 0, 0, 'chrom', .004); g.anhang(st, verschiebe(0, 0, .0638) @ drehe('x', 90) @ np.eye(4)); g.uv(lambda p, q: p[:, :2] / .4333 + .5, ['radblende']); n.anhang(g, rahmen((0, 0, 0), (0, 1, 0), (0, 0, 1)))
    return n


def bremse(vorn=True):
    """Bremsscheibe mit Sattel, Achse x, Außenseite +x (dreht nicht mit)."""
    n = Netz(); r = .150 if vorn else .145; n.dreh('stahl', [(r, .010), (r, .032), (.092, .032), (.085, .055), (0, .056)], (0, 0, 0), (1, 0, 0), 36, winkel=30); n.dreh('stahl', [(0, .008), (r, .010)][::1], (0, 0, 0), (1, 0, 0), 36); s = Netz()
    f = Polygon(np.r_[[(np.cos(a) * .165, np.sin(a) * .165) for a in np.radians(np.linspace(-24, 24, 9))], [(np.cos(a) * .098, np.sin(a) * .098) for a in np.radians(np.linspace(24, -24, 9))]]); s.prisma('guss', f, -.02, .052, .004); m = rahmen((0, 0, 0), (0, -1 if vorn else 1, 0), (0, 0, 1 if not vorn else -1), (1, 0, 0)); m = np.eye(4); m[:3, 0] = (0, -1 if vorn else 1, 0); m[:3, 2] = (1, 0, 0); m[:3, 1] = np.cross(m[:3, 2], m[:3, 0]); n.anhang(s, m); return n


def radhaus(vorn=True):
    """Innenschale des rechten Radhauses."""
    yr, zr = (F.YV, F.ZBV) if vorn else (F.YH, F.ZBH); r = F.BOGEN + .010; w = np.radians(np.linspace(-14 if vorn else -8, 186 if vorn else 188, 27)); xi = .560 if vorn else .6025; n = Netz(); xa = F.seite(yr + r * np.cos(w), np.maximum(zr + r * np.sin(w), .20)) - .010; P = np.stack([np.stack([x_, yr + r * np.cos(w), zr + r * np.sin(w)], -1) for x_ in (xa, np.full(27, .80), np.full(27, xi))], 1); n.flaeche('filz', P, winkel=60, nach=(0, 0, -1))
    c = A([xi, yr, zr]); ri = P[:, -1]; n.dazu(np.r_[ri, [[xi, yr, zr - .10]]], [(i, i + 1, 27) for i in range(26)], 'filz', winkel=20); return n


def unterboden():
    """Unterboden ganze Breite: Bodenblech, Längsträger, Motorwanne, Getriebe, Kardanwelle, Hinterachse, Tank, Auspuff, Schweller."""
    n = Netz(); p = 'unterboden'; n.quader_mm(p, (-.86, -1.22, .335), (.86, 1.22, .352)); n.quader_mm(p, (-.55, -2.62, .355), (.55, -1.20, .372)); n.quader_mm(p, (-.55, 1.20, .30), (.55, 2.40, .315))
    for s in (-1, 1):
        n.quader_mm(p, (s * .47 - .045, -2.55, .225), (s * .47 + .045, 2.30, .34), .012); n.quader_mm('plaste', (s * .885 - .035, -1.26, .188), (s * .885 + .035, 1.26, .262), .014)
        # Querlenker und Federbein vorn, Längslenker und Dämpfer hinten
        n.zug(p, [(-.03, -.012), (.03, -.012), (.03, .012), (-.03, .012)], [(s * .38, 1.63, .27), (s * .70, 1.70, .235)]); n.zug(p, [(-.02, -.012), (.02, -.012), (.02, .012), (-.02, .012)], [(s * .38, 1.90, .27), (s * .70, 1.73, .235)]); n.zylinder('stahl', (s * .685, 1.70, .26), (s * .60, 1.69, .84), .026, n=12); n.zylinder(p, (s * .640, 1.695, .55), (s * .60, 1.69, .82), .060, n=14)
        n.zug(p, [(-.035, -.022), (.035, -.022), (.035, .022), (-.035, .022)], [(s * .42, -1.25, .30), (s * .60, -1.55, .255), (s * .72, -1.72, .245)]); n.zylinder('stahl', (s * .655, -1.86, .27), (s * .645, -1.95, .60), .024, n=12); n.zylinder(p, (s * .50, -1.70, .28), (s * .50, -1.70, .392), .058, n=14); n.rohr(p, [(s * .12, -1.715, .270), (s * .74, -1.715, .262)], .028, 10)
    n.quader_mm(p, (-.36, 1.45, .195), (.36, 2.28, .30), .03); n.quader_mm(p, (-.20, .62, .215), (.20, 1.48, .34), .05); n.rohr('stahl', [(0, .64, .27), (0, -1.52, .275)], .036, 12); n.quader('guss', (.24, .28, .18), (0, -1.70, .272), .05); n.rohr(p, [(-.40, -1.62, .315), (.40, -1.62, .315)], .045, 10)
    n.quader_mm('schwarz', (.10, -1.10, .205), (.42, .20, .335), .04)
    aus = rundweg([(-.10, 1.45, .26), (-.18, .60, .245), (-.22, -.20, .245), (-.22, -1.25, .25), (-.38, -1.45, .30), (-.40, -1.95, .30), (-.10, -2.25, .27), (.15, -2.28, .27)], .12, 4); n.rohr('stahl', aus, .029, 10); n.quader_mm('stahl', (-.32, -.90, .20), (-.12, -.10, .32), .045); n.zylinder('stahl', (-.52, -2.36, .275), (.38, -2.36, .275), .088, n=20, fase=.012); er = rundweg([(.36, -2.36, .275), (.55, -2.36, .27), (.60, -2.52, .235), (.60, -2.665, .205)], .08, 5); n.rohr('stahl', er, .026, 12, deckel=False)
    n.quader_mm(p, (-.45, -2.66, .23), (.45, -2.56, .33), .01); x = np.linspace(-.66, .66, 15); y = F.front(x, .20) - .055; n.flaeche('schwarz', np.stack([np.stack([x, y - .02, np.full(15, .200)], -1), np.stack([x, y, np.full(15, .183)], -1), np.stack([x, y - .012, np.full(15, .160)], -1), np.stack([x * .96, y - .25, np.full(15, .172)], -1)], 0), nach=(0, .5, -1), winkel=40); return n


def heck_details(stoss):
    """Reflektoren (auf der Stoßfängerfläche), Sensoren, Haken-Abdeckung, Lage der Kennzeichenmulde."""
    n = Netz(); fs = lambda x, z: hinten_y(x, z, F.f_stoss); re = schneide(stoss, U.REFLEKTOR, lambda P: P[:, [0, 2]])[0].umbenannt(plaste='reflektor', lack_s='reflektor', lack_h='reflektor'); r2 = re.kopie(); r2.setze(P=r2.P + r2.N * .0030); r2 += kante(r2, .006, .0008); n += r2; n += r2.gespiegelt()
    for s in (-1, 1):
        for x, z in ((.255, .298), (.73, .300)): y = float(fs(x, z)); n.zylinder('glanz', (s * x, y + .004, z), (s * x, y - .0012, z), .0105, n=16)
    x = np.linspace(-.215, .215, 9); P = np.stack([np.stack([x, fs(np.abs(x), np.full(9, max(z, .182))) - .0035, np.full(9, z)], -1) for z in (.176, .200, .2225)], 0); P[-1, [0, -1], 0] *= .93; n.flaeche('schwarz', P, winkel=50, nach=(0, -1, 0))
    y = float(hinten_y(0, .6355)) + .026 * (1 - F.stufe(0, 1, (.7222 - .6355) / .165)); return n, y


def front_sensoren():
    n = Netz()
    for s in (-1, 1): y = float(vorn_y(.315, .532)); n.zylinder('glanz', (s * .315, y - .012, .532), (s * .315, y - .0030, .532), .0105, n=16)
    return n


# ---------------------------------------------------------------- Dichtungen hinter den Fugen
def _band2d(linie, b, n=None):
    """Zwei Randlinien links/rechts eines Linienzuges in 2D."""
    p = A(linie, float); d = np.gradient(p, axis=0); d = einheit(d); q = np.c_[-d[:, 1], d[:, 0]]; return p - q * b / 2, p + q * b / 2


def _dicht(p, schritt=.03):
    """Linienzug gleichmäßig verfeinern."""
    p = A(p, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.unique(np.r_[L, np.arange(0, L[-1], schritt)]); return np.stack([np.interp(t, L, p[:, i]) for i in range(p.shape[1])], -1)


def dichtung_seite(ring, b=.044, tiefe=.0135, mat='gummi'):
    """Dunkles Band hinter einer Türfuge (rechte Seite), ring = Umriss in (y, z)."""
    p = _dicht(A(ring)); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]; a, c = _band2d(p, b); P = np.stack([np.stack([F.seite(q[:, 0], np.minimum(q[:, 1], F.holm(np.minimum(q[:, 0], 1.6))[:, 1] - .004)) - tiefe, q[:, 0], q[:, 1]], -1) for q in (a, c)], 0); return Netz().flaeche(mat, P, nach=(1, 0, 0), winkel=60)


def rahmen_heck():
    """Ausschnitt der Heckklappe: lackierter Rahmen mit Dichtung (rechts), sichtbar bei offener Klappe."""
    n = Netz(); e = A(U.KLAPPE_INNEN.exterior.coords); e = e[(e[:, 1] < 1.10) & (e[:, 0] > 1e-6)]; e = e[np.argsort(-e[:, 1])]; u = _dicht(np.r_[[(.905, 1.128)], e, [(0, .3485)]], .03); z = np.r_[np.linspace(1.66, 1.14, 18)]; x = np.interp(z, U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0]); xs = F.seite(x, z) - .010; oben = np.c_[xs, z]; dk = [(0, 1.690), (.30, 1.688), (.55, 1.682), (.66, 1.674)]; w = _dicht(np.r_[dk, oben, u], .04)
    y = np.where(w[:, 1] > 1.13, np.interp(w[:, 1], U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0]) + .004, hinten_y(np.minimum(w[:, 0], .90), w[:, 1]) + .018); y[w[:, 1] > 1.672] = -2.490; y = np.minimum(y, -2.44)
    d = einheit(np.gradient(w, axis=0)); q = np.c_[d[:, 1], -d[:, 0]]; q = np.where(((A([0, .95]) - w) * q).sum(1)[:, None] < 0, -q, q)
    def ring(a, t): v = w + q * a; yy = y + t; x_ = np.where(v[:, 1] > .725, np.minimum(v[:, 0], F.seite(yy, np.minimum(v[:, 1], 1.70)) - .013), v[:, 0]); return np.stack([np.maximum(x_, 0), yy, v[:, 1]], -1)
    n.flaeche('gummi', np.stack([ring(-.026, .006), ring(-.006, .004)], 0), nach=(0, -1, 0), winkel=60); n.flaeche('lack_h', np.stack([ring(-.006, .004), ring(.022, .012), ring(.030, .016), ring(.036, .075)], 0), nach=(0, -1, 0), winkel=40)
    r = [(a * np.cos(b) * .009, a * np.sin(b) * .009) for a in (1,) for b in np.linspace(0, 2 * np.pi, 9)[:-1]]; n.zug('gummi', r, ring(.012, .002)[::2], oben=(0, 1, 0), winkel=70, deckel=False); return n


def nahtband(y0, z0, z1, mat, b=.02, tiefe=.0011):
    """Schmales Band in Wagenfarbe hinter der Nahtstelle zweier Grundflächen (rechts)."""
    z = np.arange(z0, z1 + 1e-6, .018); y = A([y0 + b, y0, y0 - b]); Y, Z = np.meshgrid(y, z, indexing='ij'); return Netz().flaeche(mat, np.stack([F.seite(Y, Z) - tiefe, Y, Z], -1), nach=(1, 0, 0), winkel=80)
