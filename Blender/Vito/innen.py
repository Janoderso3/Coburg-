"""Innenraum des Vito: Verkleidungen, Himmel, Boden, Radkästen, Türinnenseiten, Türfalze. Rechte Seite x > 0, links wird gespiegelt.

Stoffe: i_dunkel (dunkelgrauer Kunststoff), i_mittel, i_hell (hellgraue Säulen), i_himmel (Himmelstoff), i_boden (Gummiboden), i_teppich."""
import numpy as np
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from netz import *
from merk import gemerkt
import form as F, umriss as U

A = np.asarray
YZ = lambda P: P[:, 1:3]
ZB, ZH = .405, 1.703                       # Bodenhöhe, Himmel in der Mitte
Y_HI = -2.415                              # hintere Kante der Verkleidung


def _d(y, z):
    """Dicke von der Außenhaut bis zur Verkleidung."""
    z = A(z, float); y = A(y, float); s = F.zb(y)
    return .052 + .022 * F.stufe(s - .02, s - .10, z) + .012 * F.stufe(.75, .50, z) + .010 * F.stufe(1.45, 1.62, z)


def innenwand(y, z): return F.seite(y, z) - _d(y, z)


def _gitter(y0, y1, z0, z1, dy=.04, dz=.03):
    y = np.linspace(y0, y1, max(2, int(round(abs(y1 - y0) / dy)) + 1)); z = np.linspace(z0, z1, max(2, int(round((z1 - z0) / dz)) + 1)); Y, Z = np.meshgrid(y, z, indexing='ij'); return Y, Z


def wand(form, mat='i_mittel', fenster=(), dz=.03, tief=.042, dy=.04):
    """Verkleidungsstück der rechten Seite: Form in (y, z), Vorderseite nach innen, Fensteröffnungen mit Laibung bis zum Glas."""
    a, b, c, d = form.bounds; Y, Z = _gitter(a, c, b, d, dy, dz); n = Netz().flaeche(mat, np.stack([innenwand(Y, Z), Y, Z], -1), nach=(-1, 0, 0))
    n = schneide(n, form, YZ)[0]
    for f in fenster: n = schneide(n, f, YZ)[1]
    if fenster:
        k = kante(n, tief, .006, mat, wo=lambda P: np.any([np.abs(entfernung(P[:, 1:3], f)) < 2e-3 for f in fenster], 0)); n += k
    return n


def entfernung(q, f):
    import shapely
    return shapely.distance(shapely.points(A(q)), f.exterior)


ZW = 1.62                                   # Oberkante der Seitenverkleidung, darüber beginnt der Himmel
# Fensteröffnungen innen: etwas kleiner als die Scheibe
_o = lambda f, r=.030: f.buffer(-.040 - r, join_style=1).buffer(r, join_style=1)
OF1, OF2 = _o(U.F1), _o(U.F2)
OT = U.TGLAS.buffer(-.012 - .02).buffer(.02)


def seitenwaende():
    """Feste Seitenverkleidung: links ganze Länge, rechts hinter der Schiebetür. (links liegt gespiegelt auf x > 0)"""
    unten = lambda y0, y1: box(y0, ZB - .02, y1, 1.02)
    D = {}
    lf = box(Y_HI, ZB - .02, .150, ZW); rf = max(polys(box(Y_HI, ZB - .02, -.90, ZW).difference(U.SCHIEB.buffer(.004, join_style=1)).difference(box(-1.0, 0, 0, 9))), key=lambda p: p.area)
    def seite(f, fen):
        n = Netz(); a, b, c, d = f.bounds
        u = f.intersection(box(-9, 0, 9, 1.005)); o = f.intersection(box(-9, 1.005, 9, 9)); n += wand(u, 'i_dunkel', (), .04); n += wand(o, 'i_mittel', fen); return n
    D['links'] = seite(lf, [OF1, OF2]); D['rechts'] = seite(rf, [OF2]); return D


def himmelzeile(v):
    """Querschnitt des Dachhimmels bei y = v als (x, z), von der Mitte nach rechts."""
    zm = min(F._dz(np.clip(v, -2.9, .868)) - .080, ZH + .012 * np.cos(np.clip((v + .8) / 2.4, -1, 1) * np.pi / 2)); h = F.holm(min(v, 1.6))[1]; zr = min(zm, h - .052); za = min(ZW, zr - .07); a = float(innenwand(v, za)); p = [(0, zm), (.22, zm - .001), (.42, zm - .006), (.55, zm - .014)]
    return np.r_[p[:-1], kurve([(.55, zm - .014), (.64, zr - .016), (a - .055, (zr + za) / 2 + .010), (a, za)], 5)]


def himmel():
    """Dachhimmel ganze Breite: von der Seitenverkleidung mit großer Rundung in die Mitte, vorn mit rundem Übergang an die Frontscheibe."""
    y = np.r_[np.linspace(.795, .60, 6), np.linspace(.52, Y_HI, 34)]; R = np.stack([himmelzeile(v) for v in y], 0); n = Netz().flaeche('i_himmel', np.stack([R[..., 0], np.broadcast_to(y[:, None], R.shape[:2]), R[..., 1]], -1), nach=(0, 0, -1))
    import karosse as K; s = K.scheibe(8, 25); x = np.r_[0, .08, .15, .22, .30, .42, .50, .55, R[0, 4:, 0]]; x = x[x < .705]; z0 = np.interp(x, R[0, :, 0], R[0, :, 1]); P = np.zeros((8, len(x), 3))
    for j, (u, z) in enumerate(zip(x, z0)):
        q = np.array([[np.interp(u, r[:, 0], r[:, 1]), np.interp(u, r[:, 0], r[:, 2])] for r in s]); q = q[np.argsort(q[:, 1])]; zg = 1.678 - .015 * (u / .648) ** 2.1; yg = np.interp(zg, q[:, 1], q[:, 0]); e = A([yg - .0015, zg - .0030]); a = A([.795, z]); m = A([yg - .012, z + .20 * (zg - z)])
        for i, t in enumerate(np.linspace(0, 1, 8)): v = a * (1 - t) ** 2 + 2 * m * t * (1 - t) + e * t ** 2; P[i, j] = [u, v[0], v[1]]
    n += Netz().flaeche('i_himmel', P, nach=(0, 0, -1)); return n


def himmel_ganz():
    h = himmel(); q = Netz(); q += h; q += h.gespiegelt(); return verschweisse(q)


def saeule_a():
    """Verkleidung der A-Säule (rechts) nach dem Pressefoto: gewölbt zwischen Scheibe und Türausschnitt, oben bündig an den Himmel mit Fuge, Klappe des Kopfairbags."""
    import karosse as K; y = np.r_[np.linspace(1.545, 1.01, 15), np.linspace(.98, .7975, 10)]; r = F.holm(np.minimum(y, 1.6)); s = K.scheibe(8, 3)[:, -1]; o = np.argsort(s[:, 1]); sx, sz = np.interp(y, s[o, 1], s[o, 0]), np.interp(y, s[o, 1], s[o, 2]); m_ = 11
    k = himmelzeile(.795); k = k[k[:, 0] > .600]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k, axis=0), axis=1))]; la = np.interp(.664, k[:, 0], l); k = np.c_[np.interp(np.linspace(la, l[-1], m_), l, k[:, 0]), np.interp(np.linspace(la, l[-1], m_), l, k[:, 1])]; h0 = F.holm(.795); t = np.linspace(0, 1, m_); P = np.zeros((len(y), m_ + 1, 3))
    for i, v in enumerate(y):
        a = A([sx[i] - .028, sz[i] - .030]); zt = max(r[i, 1] - .105 - .02 * F.stufe(1.4, 1.0, v), 1.12); b = A([float(F.seite(v, zt)) - .045, zt]); d = einheit(A([-(b - a)[1], (b - a)[0]])); d = d if d[1] < 0 else -d; q = a + (b - a) * t[:, None] + d * (.0185 * (4 * t * (1 - t)) ** .75)[:, None]; w = float(F.stufe(.985, .815, v)); q = q * (1 - w) + (k + r[i] - h0 + [-.0010, -.0016]) * w; g = A([sx[i] - .018, sz[i] - .008])
        P[i, 1:, 0], P[i, 1:, 1], P[i, 1:, 2] = q[:, 0], v, q[:, 1]; P[i, 0] = [g[0], v + .03, g[1]]
    n = Netz().flaeche('i_hell', P, nach=(-1, 0, -.3)); e = P[-1, 1:]; n.flaeche('c_fuge', np.stack([e, e + [.0014, -.0010, .0045]], 0), nach=(0, -1, 0))
    # Fuge zum Himmel und Klappe „Airbag“
    f = P[-1, 1:] * .5 + P[-2, 1:] * .5; o_ = P[-6, 5]; tu, tv = einheit(P[-7, 5] - P[-5, 5]), einheit(P[-6, 7] - P[-6, 3]); w = einheit(np.cross(tu, tv)); w = w if w[0] < 0 else -w; tv = np.cross(w, tu); m = rahmen(tuple(o_ + w * .0004), tuple(tu), tuple(tv)); n.prisma('i_hell', rrecht(-.021, -.0085, .021, .0085, .0070), -.004, .0010, .0007, mx=m, unten=False); return n


def saeule_b():
    """Mittelsäule rechts: Innenverkleidung mit Gurtumlenkung und lackierter Falz zwischen Tür und Schiebetür."""
    n = Netz(); z = np.linspace(ZB, ZW + .02, 34); y0, y1 = .098, .232; q = []
    for v in z: x = float(innenwand(.165, v)); q.append([(x + .050, y1 + .012, v), (x + .012, y1 + .004, v), (x - .006, y1 - .018, v), (x - .010, .165, v), (x - .006, y0 + .018, v), (x + .012, y0 - .004, v), (x + .050, y0 - .012, v)])
    n.flaeche('i_mittel', A(q), nach=(-1, 0, 0)); return n


def gurt_b(seite=1):
    """Gurtumlenker, Band und Schloss an der B-Säule."""
    n = Netz(); x = float(innenwand(.165, 1.46)) - .012; o = A([x, .165, 1.455]); n.quader('i_schwarz', (.018, .052, .085), o, .007); n.zylinder('i_schwarz', o + [-.012, 0, .012], o + [-.024, 0, .012], .013, n=14); x2 = float(innenwand(.165, .52)) - .016; weg = [o + [-.017, 0, -.035], (float(innenwand(.165, 1.0)) - .022, .165, 1.0), (x2, .165, .52)]
    n.zug('gurt', [(-.0235, -.0008), (.0235, -.0008), (.0235, .0008), (-.0235, .0008)], weg, oben=(-1, 0, 0)); n.quader('i_schwarz', (.03, .07, .05), (x2 + .004, .165, .50), .01); return n


def radkasten():
    """Abdeckung über dem Hinterrad (rechts)."""
    y0, y1 = F.YH - .435, F.YH + .435; x0 = .6025; y = np.r_[y0, y0 + .02, np.linspace(y0 + .06, y1 - .06, 9), y1 - .02, y1]; P = []
    def h(v): q = np.clip((np.abs(v - F.YH) / .435), 0, 1); return ZB + .262 * (1 - q ** 4.5)
    for v in y: t = h(v); xw = float(innenwand(v, max(t, ZB))) + .03; P.append([(x0 + .012, v, ZB - .01), (x0, v, ZB + .02 * (t > ZB + .03)), (x0, v, max(t - .035, ZB)), (x0 + .012, v, max(t - .010, ZB)), (x0 + .040, v, t), (xw, v, t + .004)])
    return Netz().flaeche('i_dunkel', A(P), nach=(-.6, 0, 1), winkel=70)


STUFE = Polygon([(.700, -.955), (.99, -.955), (.99, .118), (.700, .118)])       # Trittstufe an der Schiebetür (x, y)


def boden_h(x, y):
    """Höhe des Bodens vorn: Rampe zur Spritzwand, Mitteltunnel unter der Konsole, Radhäuser, Fußstütze links."""
    x, y = np.broadcast_arrays(A(x, float), A(y, float)); st = F.stufe; z = ZB + .100 * st(1.17, 1.52, y) + 2.4 * np.maximum(y - 1.500, 0) ** 1.12
    z = z + .042 * st(.60, .98, y) * st(-.190, -.060, x) * st(.302 + .116 * (y - 1.), .268 + .116 * (y - 1.), x)
    rad = .34 * st(.600, .800, np.abs(x)) * st(1.10, 1.46, y); fs = ZB - .012 + .56 * (y - 1.075) - 3. * np.maximum(-.600 - x, 0) * 0 - 6. * np.maximum(x + .590, 0); h = np.maximum(.05 - np.abs(z + rad - fs), 0) / .05; return np.maximum(z + rad, fs) + h ** 3 * .05 / 6


@gemerkt('innen')
def boden():
    """Gummiboden von der Spritzwand bis zur Heckklappe, Trittstufe rechts, Fußraum vorn hochgezogen."""
    import weich as W
    n = Netz(); yv = .560; y = np.linspace(-2.452, yv, 40); x = np.linspace(-.90, .90, 31); X, Y = np.meshgrid(x, y, indexing='ij'); xw = np.minimum(innenwand(Y, 0 * Y + ZB + .02) + .025, .90 + 0 * Y); X = np.clip(X, -xw, xw); g = Netz().flaeche('i_boden', np.stack([X, Y, 0 * Y + ZB], -1), nach=(0, 0, 1)); XY = lambda p: p[:, :2]
    g = schneide(g, STUFE, XY)[1]; n += g
    feld = lambda x, y, z: (z - boden_h(x, y)) * .62; v = W.netzhaut(feld, (-.915, yv - .012, ZB - .02), (.915, 1.590, .96), .011, 4200, 'i_boden', lambda P: P[:, 2] < .95); n += schneide(v, box(-.900, yv, .900, 1.60), XY)[0]
    # Stufe
    a, b, c, d = STUFE.bounds; zs = ZB - .082; xa = .905; n.flaeche('i_boden', A([[(a, b, ZB), (a, d, ZB)], [(a + .004, b, zs + .012), (a + .004, d, zs + .012)], [(a + .016, b, zs), (a + .016, d, zs)], [(xa, b, zs), (xa, d, zs)]]), nach=(.5, 0, 1), winkel=50)
    for v, s in ((b, 1), (d, -1)): n.flaeche('i_dunkel', A([[(a, v, zs), (xa, v, zs)], [(a, v, ZB), (xa, v, ZB)]]), nach=(0, s, 0))
    n.quader_mm('i_alu', (a - .030, b + .01, ZB - .001), (a + .002, d - .01, ZB + .0035), .001); n.quader_mm('i_gelb', (a - .012, b + .01, ZB + .0030), (a + .0025, d - .01, ZB + .0042), .0005)
    # Kante hinten und Einstiegsleisten vorn
    n.quader_mm('i_alu', (-.72, -2.470, ZB - .012), (.72, -2.425, ZB + .004), .003)
    for s in (1, -1): n.quader_mm('i_dunkel', (min(s * .845, s * .915), .215, ZB - .06), (max(s * .845, s * .915), 1.10, ZB + .012), .008)
    return n


def falz(ring, tief=.058, mat='lack_s', innen_=None):
    """Lackierter Türfalz am Aufbau (rechts): Ring aus dem Umriss (y, z) nach innen, mit umlaufender Dichtung."""
    from anbau import _dicht
    p = _dicht(A(ring), .035); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]; d = einheit(np.gradient(p, axis=0)); q = np.c_[-d[:, 1], d[:, 0]]; m = Polygon(ring).representative_point(); m = A([m.x, m.y]); q = np.where((((m - p) * q).sum(1) < 0)[:, None], -q, q)
    S = lambda v: F.seite(v[:, 0], np.minimum(v[:, 1], F.holm(np.minimum(v[:, 0], 1.6))[:, 1] - .004)); n = Netz()
    r = lambda a, t: np.stack([S(p) - t, (p + q * a)[:, 0], (p + q * a)[:, 1]], -1)
    n.flaeche(mat, np.stack([r(-.012, .013), r(.006, .013), r(.014, .018), r(.014, .026)], 0), nach=None, winkel=40); n.flaeche('i_schwarz', np.stack([r(.014, .026), r(.014, .040), r(.016, .043), r(.018, .050), r(.034, .049), r(.036, np.minimum(tief, _d(p[:, 0], p[:, 1]) + .003))], 0), nach=None, winkel=40)
    a = n.P[n.T]; g = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); n = n if (g[:, 0]).sum() > 0 else n.umgedreht()
    w = r(.030, .047); k = [(np.cos(t) * .0075, np.sin(t) * .0075) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]; n.zug('gummi', k, w[::2], oben=(1, 0, 0), winkel=70, deckel=False); return n


def tuerrand(ring, tief=.070, mat='lack_s'):
    """Schmalseite einer Tür (rechts): lackiertes Band vom Blech, innen schwarze Dichtung bis zur Verkleidung."""
    from anbau import _dicht
    p = _dicht(A(ring), .035); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]; d = einheit(np.gradient(p, axis=0)); q = np.c_[-d[:, 1], d[:, 0]]; m = Polygon(ring).representative_point(); m = A([m.x, m.y]); q = np.where((((m - p) * q).sum(1) < 0)[:, None], -q, q)
    S = lambda v: F.seite(v[:, 0], np.minimum(v[:, 1], F.holm(np.minimum(v[:, 0], 1.6))[:, 1] - .004)); r = lambda a, t: np.stack([S(p) - t, (p + q * a)[:, 0], (p + q * a)[:, 1]], -1)
    n = Netz(); P = np.stack([r(.0025, .010), r(.004, .030), r(.016, .036), r(.020, .040), r(.024, tief)], 0); n.flaeche(mat, P[:4], winkel=40); n.flaeche('i_schwarz', P[3:], winkel=40); a = n.P[n.T]; g = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); c = a.mean(1)[:, 1:] - m; return n if (g[:, 1:] * c).sum() > 0 else n.umgedreht()


# ---------------------------------------------------------------- Türinnenseiten
TI = U.TUER.buffer(-.024, join_style=1)
SI = U.SCHIEB.buffer(-.024, join_style=1)


def _tw(y, z):
    """Lage der Türverkleidung vorn (rechts): Brüstung, Armlehne, Kartentasche."""
    y, z = A(y, float), A(z, float); g = F.zb(y); d = .060 + .030 * F.stufe(g + .005, g - .07, z) + .016 * F.stufe(.97, .90, z); arm = F.stufe(.888, .872, z) * F.stufe(.70, .775, z); vor = F.stufe(1.13, 1.02, y) * F.stufe(.18, .26, y); d = d + .062 * arm * vor
    tasche = F.stufe(.66, .62, z) * F.stufe(.36, .40, z) * vor; return F.seite(y, z) - d - .022 * tasche


def tuer_vorn():
    """Innenverkleidung der vorderen Tür (rechts) mit Fensterrahmen, Griffmulde, Armlehne, Lautsprecher und Tasche."""
    n = Netz(); unten = TI.intersection(box(0, 0, 9, 1.092)); a, b, c, d = unten.bounds; y = np.linspace(a, c, 30); z = np.r_[np.linspace(b, .60, 8), .62, .64, .66, .70, .725, .74, .76, .78, .80, .82, .84, .86, .870, .874, .878, .882, .886, .890, .90, .92, .94, .97, 1.0, 1.02, 1.04, 1.055, 1.07, d]; Y, Z = np.meshgrid(y, z, indexing='ij'); g = Netz().flaeche('i_dunkel', np.stack([_tw(Y, Z), Y, Z], -1), nach=(-1, 0, 0)); g = schneide(g, unten, YZ)[0]
    oben = box(0, .955, 9, 1.2); h, u = schneide(g, oben, YZ)[:2]; n += h.umbenannt(i_dunkel='i_mittel'); mulde = rundeck([(.86, .985), (.845, .925), (.60, .895), (.565, .935), (.60, .975)], [.02, .03, .03, .03, .02])
    n = schneide(n, mulde, YZ)[1]; u = schneide(u, mulde, YZ)[1]; n += u
    m = schneide(g, mulde, YZ)[0]; m.setze(P=m.P + [.018, 0, 0]); n += neu_glatt(m, 60).umbenannt(i_dunkel='i_glanz'); lp = A(mulde.exterior.coords); rr = np.stack([np.stack([_tw(lp[:, 0], lp[:, 1]) + t, lp[:, 0], lp[:, 1]], -1) for t in (0, .018)], 0); g2 = Netz().flaeche('i_glanz', rr, winkel=60); mi = g2.P.mean(0); g2 = g2 if ((mi - g2.P) * g2.N)[:, 1:].sum() > 0 else g2.umgedreht(); n += g2
    # Fensterrahmen oben
    ra = TI.intersection(box(0, 1.080, 9, 9)).difference(OT); r = wand(ra, 'i_schwarz', (), .03, dy=.03); k = kante(r, .038, .004, 'i_schwarz', wo=lambda P: entfernung(P[:, 1:3], OT) < 2e-3); n += r; n += k
    # Zuziehgriff in Chrom, Schalterinsel auf der Armlehne
    x = float(_tw(.70, .935)) - .004; n.zug('i_chrom', [(-.006, -.010), (.006, -.010), (.006, .010), (-.006, .010)], kurve([(x + .018, .785, .955), (x - .002, .768, .9515), (x - .015, .735, .9435), (x - .018, .700, .9350), (x - .016, .665, .9265), (x - .002, .632, .9190), (x + .016, .615, .9155)], 4), oben=(0, 0, 1))
    la = kreis(0, 0, .072, 40); n.prisma('i_dunkel', la, 0, .010, .004, mx=rahmen((float(_tw(.98, .50)) + .002, .98, .50), (0, -1, 0), (0, 0, 1), (-1, 0, 0))); n.prisma('i_gitter', kreis(0, 0, .060, 40), .010, .0115, 0, mx=rahmen((float(_tw(.98, .50)) + .002, .98, .50), (0, -1, 0), (0, 0, 1), (-1, 0, 0)), unten=False)
    return n


def schalterinsel(links=True):
    """Lage der Schalterinsel auf der Armlehne der Tür (rechte Seite gerechnet): Ursprung, Matrix."""
    x = float(_tw(.90, .86)) - .001; return rahmen((x + .036, .90, .8880), (0, 1, 0), (1, 0, 0), (0, 0, 1))


def tuer_schiebe():
    """Innenverkleidung der Schiebetür mit Fensteröffnung, Griff und Falz."""
    n = Netz(); u = SI.intersection(box(-9, 0, 9, 1.005)); o = SI.intersection(box(-9, 1.005, 9, ZW + .03)); n += wand(u, 'i_dunkel', (), .04); n += wand(o, 'i_mittel', [OF1]); ob = SI.intersection(box(-9, ZW + .028, 9, 9)); n += wand(ob, 'i_mittel', (), .03)
    x = float(innenwand(.02, .99)) - .002; n.prisma('i_dunkel', rrecht(-.060, -.022, .060, .022, .015), 0, .010, .004, mx=rahmen((x, -.02, .955), (0, -1, 0), (0, 0, 1), (-1, 0, 0))); n.zug('i_schwarz', [(-.009, -.006), (.009, -.006), (.009, .006), (-.009, .006)], rundweg([(x - .008, .015, .955), (x - .040, .005, .955), (x - .040, -.085, .955), (x - .008, -.095, .955)], .012, 4), oben=(0, 0, 1))
    return n


def heck_innen():
    """Innenverkleidung der Heckklappe (ganze Breite) mit Fensteröffnung und Zuziehgriff."""
    from anbau import hinten_y
    f = U.KLAPPE_INNEN.union(box(-1, .347, .01, 1.9)).buffer(-.030, join_style=1).intersection(box(0, .38, .82, 1.66)); x = np.linspace(0, .82, 22); z = np.linspace(.36, 1.67, 45); X, Z = np.meshgrid(x, z, indexing='ij')
    y = hinten_y(X.ravel(), np.minimum(Z.ravel(), 1.62)).reshape(X.shape) + .050 + .02 * F.stufe(1.05, .95, Z); P = np.stack([X, y, Z], -1); n = Netz().flaeche('i_mittel', P, nach=(0, 1, 0)); XZ = lambda p: p[:, [0, 2]]; n = schneide(n, f, XZ)[0]; of = U.HFENSTER.buffer(-.085).buffer(.03); n = schneide(n, of, XZ)[1]; k = kante(n, .045, .006, 'i_mittel', wo=lambda p: entfernung(np.c_[np.abs(p[:, 0]), p[:, 2]], of) < 2e-3); n += k
    r = kante(n, .035, .003, 'i_mittel', wo=lambda p: (entfernung(np.c_[np.abs(p[:, 0]), p[:, 2]], of) > 2e-2) & (np.abs(p[:, 0]) > 1e-4)); n += r; n = verschweisse((lambda q: (q.anhang(n), q.anhang(n.gespiegelt()), q)[2])(Netz())); u, o = schneide(n, box(-2, 0, 2, 1.005), XZ)[:2]; n = u.umbenannt(i_mittel='i_dunkel'); n += o
    yg = float(hinten_y(0, .47)) + .070; n.prisma('i_schwarz', rrecht(-.10, -.022, .10, .022, .012), 0, .006, .003, mx=rahmen((0, yg, .47), (-1, 0, 0), (0, 0, 1), (0, 1, 0))); return n


def griffe():
    """Haltegriffe am Himmel und Kleiderhaken; Innenleuchten hinten."""
    n = Netz()
    for y0, y1 in ((-.12, -.36), (-1.15, -1.39)):
        for s in (1, -1):
            p = lambda v, d, h: (s * (float(innenwand(v, 1.60)) - d), v, 1.605 - h); n.zug('i_dunkel', [(-.008, -.006), (.008, -.006), (.010, .002), (.006, .007), (-.006, .007), (-.010, .002)], rundweg([p(y0, -.004, 0), p(y0 - .01, .045, .010), p(y1 + .01, .045, .010), p(y1, -.004, 0)], .018, 4), oben=(0, 0, 1))
    return n


def hecksaeule():
    """Verkleidung neben der Heckklappe (rechts): von der Seitenwand zur Klappenöffnung, von innen gesehen."""
    from anbau import hinten_y
    z = np.r_[np.linspace(ZB - .01, 1.10, 18), 1.14, 1.20, np.linspace(1.26, ZW, 9)]; e = A(U.KLAPPE_INNEN.exterior.coords); e = e[(e[:, 1] < 1.125) & (e[:, 1] > .355) & (e[:, 0] > .60)]; e = e[np.argsort(e[:, 1])]; P = []
    for v in z:
        a = A([float(innenwand(Y_HI, min(v, ZW))) + .002, Y_HI + .002]); xk = float(np.interp(v, e[:, 1], e[:, 0])) if v < 1.122 else float(F.seite(np.interp(v, U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0]), v)) - .052; yk = float(hinten_y(min(xk, .88), v)) + .055 if v < 1.122 else float(np.interp(v, U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0])) + .026; xk = min(xk + .012, a[0] - .004); yk = min(yk, Y_HI - .012); P.append([(a[0], a[1], v), (a[0] - .10 * min(1, (a[0] - xk) / .1), a[1] - .008, v), (xk + .012 * (a[0] - xk > .02), yk + .010, v), (xk, yk, v), (xk, yk - .035, v)])
    n = Netz().flaeche('i_dunkel', A(P), nach=(-.3, 1, 0), winkel=50); return n


def fussraum():
    """Seitliche Verkleidung im Fußraum und Abschluss zwischen Armaturenbrett und Tür (rechts), Blende am Dreieckfenster."""
    n = Netz(); xw = .812; n.flaeche('i_dunkel', A([[(xw, 1.205, ZB - .02), (xw, 1.58, ZB - .02)], [(xw, 1.205, .90), (xw, 1.58, .90)]]), nach=(-1, 0, 0)); xs = lambda z: float(innenwand(1.205, z)) + .045
    zz = np.linspace(ZB - .03, 1.225, 14); n.flaeche('i_dunkel', A([[(xw if z < .885 else .755, 1.205, z), (max(xs(z), .84), 1.198, z)] for z in zz]), nach=(0, -1, 0)); n.flaeche('i_dunkel', A([[(.755, 1.205, .885), (.755, 1.55, .885)], [(xw + .002, 1.205, .885), (xw + .002, 1.55, .885)]]), nach=(0, 0, -1))
    yy = np.linspace(1.160, 1.56, 12); f = Polygon(np.r_[[(1.160, 1.04), (1.56, 1.04)], np.c_[yy, F.holm(yy)[:, 1] - .060][::-1]]).buffer(0); n += wand(f, 'i_schwarz', [U.DREIECK.buffer(-.030, join_style=1).buffer(.006)], .03, .040, .03); return n


def flansch(ring, a=-.046, b=.026, tief=.030, mat='i_schwarz'):
    """Schmaler dunkler Ring hinter einer Türfuge, von innen gesehen (schließt den Spalt zwischen Tür- und Wandverkleidung)."""
    from anbau import _dicht
    p = _dicht(A(ring), .04); p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-5]]; d = einheit(np.gradient(p, axis=0)); q = np.c_[-d[:, 1], d[:, 0]]; m = Polygon(ring).representative_point(); m = A([m.x, m.y]); q = np.where((((m - p) * q).sum(1) < 0)[:, None], -q, q); q = -q
    w = p[:, 1] < F.holm(np.minimum(p[:, 0], 1.6))[:, 1] - .10; i = int(np.argmin(w)) if not w.all() else 0; p, q, w = np.roll(p[:-1], -i, 0), np.roll(q[:-1], -i, 0), np.roll(w[:-1], -i); p, q = p[w], q[w]      # an der Dachkante deckt der Himmel ab
    S = lambda v: F.seite(v[:, 0], np.minimum(v[:, 1], F.holm(np.minimum(v[:, 0], 1.6))[:, 1] - .004)); r = lambda k: np.stack([S(p) - tief, (p + q * k)[:, 0], (p + q * k)[:, 1]], -1); return Netz().flaeche(mat, np.stack([r(a), r(b)], 0), nach=(-1, 0, 0), winkel=60)


def flansch_heck(mat='i_schwarz'):
    """Dasselbe für die Heckklappe (ganze Breite)."""
    from anbau import hinten_y
    f = U.KLAPPE_INNEN.union(box(-1, .347, .01, 1.9)); a = f.buffer(-.050, join_style=1); b = f.buffer(.030, join_style=1); g = b.difference(a).intersection(box(0, .30, .95, 1.125)); n = Netz()
    for p in polys(g): Q, T = dreiecke(p.segmentize(.05)); n.dazu(np.c_[Q[:, 0], hinten_y(np.minimum(Q[:, 0], .90), Q[:, 1]) + .036, Q[:, 1]], T, mat)
    n = n if n.N[:, 1].sum() > 0 else n.umgedreht(); z = np.linspace(1.10, 1.665, 16); y = np.interp(z, U.D_KANTE[::-1, 1], U.D_KANTE[::-1, 0]) + .020; xo = F.seite(y, z); n.flaeche(mat, np.stack([np.stack([xo - .085, y - .004, z], -1), np.stack([xo - .018, y, z], -1)], 0), nach=(0, 1, 0)); x = np.linspace(0, .70, 9); n.flaeche(mat, np.stack([np.stack([x, x * 0 - 2.462, x * 0 + 1.635], -1), np.stack([x, x * 0 - 2.468, x * 0 + 1.705], -1)], 0), nach=(0, 1, 0)); q = Netz(); q += n; q += n.gespiegelt(); return q
