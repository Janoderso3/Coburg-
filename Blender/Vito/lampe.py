"""LED-Scheinwerfer (Modelljahr 2024): Einfassung, dunkles Gehäuse, dreifache Lichtleiste (Tagfahrlicht, Blinker), zwei Linsen mit Chromrahmen, Reflektor innen, Lichtkante unten.

Die Umrisse sind in der Vorderansicht (x, z) auf der Glasfläche angegeben, so wie man sie aus der Kamera KAM sieht; tief = Abstand hinter dem Glas.
fuss() rechnet daraus die Lage des Teils in seiner Tiefe, lege() biegt flach gebaute Teile auf die Glasfläche."""
import numpy as np, shapely
from scipy.interpolate import RectBivariateSpline
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from netz import *
from anbau import vorn_y
import umriss as U

A = np.asarray
KAM = A([1.595, 4.557, .634])                # Standort, von dem aus die Umrisse vermessen sind


# ---------------------------------------------------------------- Glasfläche
# Das Glas läuft um die Ecke. Als Höhenfeld ist es nur aus schräger Richtung gutmütig: a = Weg quer zur Blickrichtung W0, b = z, Höhe entlang W0.
PHI = np.radians(40); W0, U0 = A([np.sin(PHI), np.cos(PHI), 0]), A([np.cos(PHI), -np.sin(PHI), 0]); _F = None


def _front(x, z):
    """Punkte der Frontfläche in der Vorderansicht (dort sind die Umrisse abgelesen)."""
    y = vorn_y(x, z); g = np.isfinite(y); return np.stack([x, np.where(g, y, np.nanmin(y[g]) if g.any() else 2.2), z], -1)


def setze_glas(g):
    """Glasfläche als glattes Höhenfeld aus den Punkten des Glasnetzes, über den Rand hinaus fortgesetzt."""
    global _F
    from scipy.interpolate import RBFInterpolator
    P = np.unique(np.round(g.P, 5), axis=0); q = np.c_[P @ U0, P[:, 2]]; h = P @ W0; k = np.random.default_rng(1).permutation(len(q))[:900]; f = RBFInterpolator(q[k], h[k], neighbors=60, smoothing=3e-7, kernel='thin_plate_spline'); a = np.linspace(q[:, 0].min() - .03, q[:, 0].max() + .03, 90); b = np.linspace(q[:, 1].min() - .03, q[:, 1].max() + .03, 80); G = f(np.stack(np.meshgrid(a, b, indexing='ij'), -1).reshape(-1, 2)).reshape(90, 80); _F = RectBivariateSpline(a, b, G, kx=3, ky=3, s=len(a) * len(b) * 1.5e-8); return float(np.abs(_F.ev(*q.T) - h).max())


def flaeche(a, b):
    """Punkt und Normale der Glasfläche an der Stelle (a, b)."""
    a, b = A(a, float), A(b, float); h = _F.ev(a, b); n = einheit(W0 - _F.ev(a, b, dx=1)[..., None] * U0 - _F.ev(a, b, dy=1)[..., None] * A([0, 0, 1.])); return a[..., None] * U0 + h[..., None] * W0 + b[..., None] * A([0, 0, 1.]), n


def fuss(form, tief, vor=0.):
    """Umriss (x, z) aus der Kameraansicht in die Tiefe tief hinter dem Glas schieben: liefert die Fußpunkte (a, b) auf der Glasfläche. vor = Tiefe, in der gemessen wurde."""
    if isinstance(form, (Polygon, LineString)):
        f = lambda c: fuss(A(c)[:, :2], tief, vor); return Polygon(f(form.exterior.coords), [f(r.coords) for r in form.interiors]).buffer(0) if isinstance(form, Polygon) else LineString(f(form.coords))
    q = A(form, float); P = _front(q[:, 0], q[:, 1]) - [0, vor, 0]; v = einheit(P - KAM); tiefe = lambda P: (lambda S: ((S[0] - P) @ W0 * (S[1] @ W0), S[1]))(flaeche(P @ U0, P[:, 2]))
    for _ in range(8): d, n = tiefe(P); P = P + v * ((tief - d) / np.maximum(-(v * n).sum(1), .2))[:, None]
    f = np.c_[P @ U0, P[:, 2]]
    for _ in range(6): S, n = flaeche(f[:, 0], f[:, 1]); r = P - S + n * tief; f = f + np.c_[r @ U0, r[:, 2]]
    return f


def lege(n):
    """Flach gebautes Netz (a, b, Höhe über dem Glas) auf die Glasfläche biegen."""
    P = n.P; e = 1e-4; f = lambda a, b, h: (lambda s: s[0] + s[1] * h[:, None])(flaeche(a, b)); a, b, h = P.T; Q = f(a, b, h); J = np.stack([(f(a + e, b, h) - f(a - e, b, h)) / (2 * e), (f(a, b + e, h) - f(a, b - e, h)) / (2 * e), flaeche(a, b)[1]], 1); N = einheit(np.einsum('nij,nj->ni', np.linalg.inv(J), n.N)); q = n.kopie(); q.setze(P=Q, N=N)
    q = q if np.linalg.det(J).mean() > 0 else q.umgedreht().setze(N=N); return q


def leiste(mitte, breite, enden=(0, 0)):
    """Streifen um eine Mittellinie; breite fest oder je Punkt."""
    m = kurve(mitte, 2); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]; g = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A(mitte), axis=0), axis=1))]; b = np.full(len(m), breite / 2) if np.isscalar(breite) else np.interp(t / t[-1], g / g[-1], A(breite) / 2); d = einheit(np.gradient(m, axis=0)); q = np.c_[-d[:, 1], d[:, 0]] * b[:, None]; o, u = m + q, m - q
    o[0] += d[0] * enden[0]; o[-1] += d[-1] * enden[1]; return Polygon(np.r_[u, o[::-1]]).buffer(0)


# ---------------------------------------------------------------- Umrisse
HOHL = Polygon(np.r_[kurve([(.5945, .8625), (.63, .8705), (.66, .8795), (.70, .8958), (.74, .9072), (.78, .9200), (.800, .9225), (.822, .9165), (.8475, .9020)], 4), kurve([(.8475, .9020), (.8478, .885), (.8482, .8715), (.8520, .866), (.8535, .855), (.8530, .843), (.8508, .8315), (.846, .8225)], 4)[1:], kurve([(.846, .8225), (.833, .8116), (.8148, .7969), (.7896, .7822), (.76, .7645), (.725, .7434), (.7002, .7342), (.6798, .7266), (.64, .7180), (.60, .7104), (.5755, .7066)], 4)[1:],
                     kurve([(.5755, .7066), (.5785, .7200), (.5835, .7380), (.5885, .7560), (.5925, .7710), (.5985, .7860), (.6000, .8020), (.5985, .8130), (.5935, .8270), (.5935, .8450), (.5945, .8625)], 4)[1:]]).buffer(0)
HAUPT = Polygon(np.r_[[(.6012, .8568)], kurve([(.6012, .8568), (.63, .8652), (.66, .8738), (.69, .8829), (.72, .8920), (.74, .8983), (.76, .9046), (.78, .9102), (.80, .9144), (.8090, .9162)], 3)[1:], [(.8145, .9146), (.8183, .9112), (.8178, .9085)], kurve([(.8100, .9068), (.80, .9051), (.78, .9004), (.76, .8948), (.74, .8893), (.72, .8841), (.69, .8745), (.66, .8652), (.63, .8558), (.6026, .8486)], 3)]).buffer(0)
UNTEN = leiste([(.5985, .8322), (.6060, .8340), (.6115, .8388), (.6165, .8440), (.6225, .8475), (.632, .8512), (.660, .8602), (.70, .8733), (.74, .8848), (.76, .8906), (.78, .8948), (.7905, .8955), (.80, .8938), (.8115, .8912), (.8204, .8906)], [.0024, .0026, .0028, .0028, .0028, .0030, .0032, .0042, .0044, .0042, .0044, .0048, .0058, .0046, .0014])
OBEN = leiste([(.5978, .8590), (.63, .8680), (.66, .8771), (.70, .8933), (.74, .9046), (.76, .9107), (.78, .9165)], [.0022, .0022, .0020, .0018, .0015, .0012, .0006]); LINKS = leiste([(.5978, .8595), (.5976, .8460), (.5980, .8318)], .0010); FEDER = leiste([(.8195, .8903), (.8330, .8950), (.8456, .8997)], [.0013, .0009, .0007])
FELD = Polygon([(.8198, .8918), (.8445, .9000), (.8360, .9050), (.8235, .9110), (.8190, .9085), (.8100, .9058), (.7960, .9034), (.7920, .9000), (.8010, .8975), (.8115, .8942)])
OBEN_AUSSEN = Polygon([(.8319, .9270), (.8351, .9298), (.8568, .9354), (.8589, .9340), (.8589, .9256), (.8484, .9211), (.8414, .9207), (.8379, .9228)])
AUSSEN = Polygon(np.r_[kurve([(.8498, .8808), (.8550, .8842), (.8605, .8862)], 3), kurve([(.8605, .8862), (.8631, .8808), (.8648, .8668), (.8655, .8528), (.8628, .8402), (.8565, .8304), (.8508, .8252)], 3)[1:], kurve([(.8508, .8252), (.8526, .8330), (.8544, .8430), (.8549, .8570), (.8535, .8680), (.8495, .8724)], 3)[1:]])
KANTE_U = leiste([(.5652, .7032), (.60, .7092), (.63, .7146), (.66, .7210), (.6900, .7290), (.725, .7422), (.76, .7634), (.7896, .7812), (.8148, .7959), (.833, .8106), (.8475, .8225)], .0014); FLANKE = leiste([(.6000, .7146), (.6198, .7168), (.639, .7220), (.6546, .7252), (.672, .7290)], [.0010, .0034, .0032, .0026, .0008])
WELLE = LineString(kurve([(.6190, .8375), (.6215, .8335), (.6205, .8265), (.6170, .8225), (.6110, .8190), (.6088, .8110), (.6075, .8022), (.6072, .7910)], 2)).buffer(.0014, cap_style=2)
FLUEGEL = Polygon(np.r_[kurve([(.5838, .8300), (.5830, .8082), (.5785, .7854), (.5715, .7650), (.5635, .7434), (.5585, .7290), (.5560, .7105)], 4), kurve([(.5730, .7098), (.5754, .7182), (.5808, .7350), (.5850, .7554), (.5905, .7698), (.5964, .7818), (.5985, .7950), (.5985, .8070), (.5962, .8130), (.5935, .8202), (.5900, .8290)], 4)])
ECKE = Polygon([(.6012, .7590), (.6078, .7314), (.5790, .7302), (.5895, .7578)]); BOGEN = LineString(kurve([(.8355, .8570), (.8318, .8525), (.8292, .8410), (.8236, .8240)], 4)).buffer(.0009, cap_style=2)
RIPPEN = [((.6915, .7910), (.6992, .7945)), ((.6887, .7840), (.7020, .7893)), ((.6859, .7763), (.7048, .7833)), ((.6831, .7693), (.7048, .7784)), ((.6803, .7623), (.7090, .7721))]
# Linsen: gemessen 30 mm hinter dem Glas; Linse, Chromsichel, dunkler Rahmen
AUSSENLINSE = dict(linse=[(.7258, .8480), (.7330, .8570), (.7426, .8605), (.7496, .8626), (.758, .8645), (.7706, .8596), (.7804, .8526), (.786, .8428), (.7881, .8302), (.7888, .819), (.786, .8064), (.779, .7987), (.7636, .7945), (.744, .7931), (.7335, .7950), (.7300, .8060), (.7275, .8230)],
                   sichel=[(.7167, .8491), (.7195, .8505), (.7258, .8428), (.7272, .8274), (.7293, .812), (.7320, .7973), (.7216, .7966), (.7188, .8078), (.7164, .826), (.716, .84)], rahmen=[(.7146, .84), (.7150, .815), (.7167, .7952), (.7223, .7861), (.737, .784), (.758, .7854), (.776, .7895), (.786, .7966), (.793, .8148), (.7930, .8270), (.7916, .84), (.7862, .8545), (.7762, .8638), (.758, .8680), (.7384, .8666), (.7202, .8568)], bild=0)
INNENLINSE = dict(linse=[(.6124, .791), (.6138, .798), (.6173, .8064), (.6264, .8123), (.6404, .8162), (.6474, .8148), (.653, .8102), (.6586, .8032), (.6621, .7952), (.6628, .784), (.66, .7714), (.653, .763), (.6376, .7581), (.6222, .7574), (.6152, .7644), (.6124, .777)],
                  sichel=[(.6054, .8078), (.6103, .8036), (.6117, .791), (.6131, .777), (.618, .7644), (.6215, .7602), (.6082, .7609), (.6033, .77), (.6012, .784), (.6019, .7966)], rahmen=[(.6005, .7966), (.6005, .780), (.6019, .7644), (.6082, .7518), (.618, .7469), (.632, .7477), (.646, .7504), (.6614, .763), (.6680, .774), (.6698, .784), (.6690, .797), (.6656, .8078), (.653, .8218), (.6418, .8246), (.6236, .8211), (.611, .8134)], bild=1)
SPIEGELWAND = Polygon([(.6726, .8134), (.6831, .8155), (.6841, .8078), (.6835, .791), (.681, .7784), (.6754, .7658), (.6684, .756), (.6628, .7532), (.6684, .7658), (.6712, .7784), (.6719, .7966)])


# ---------------------------------------------------------------- Linsen
def linse(L, boden, tief=.030, w=(.10, 1., -.02), hoch=.0085, k=30):
    """Linsenmodul: gewölbte Linse, Chromsichel und dunkler Rahmen in einer nach vorn gerichteten Ebene; ein Trichter schließt an das Gehäuse (Tiefe boden) an. Liefert (Netz, leuchtende Haut, Ort, Loch im Gehäuse)."""
    def eben(q): q = A(q, float); return _front(q[:, 0], q[:, 1]) - [0, tief, 0]
    m3 = eben(L['linse']).mean(0); w = einheit(A(w, float)); u = einheit(np.cross((0, 0, 1.), w)) * -1; v = np.cross(w, u) * -1; u, v = (u if u[0] > 0 else -u), (v if v[2] > 0 else -v)
    def auf(q): P = eben(q); r = einheit(P - KAM); s = ((m3 - P) @ w) / (r @ w); P = P + r * s[:, None] - m3; return np.c_[P @ u, P @ v]
    mitte = A(L['linse']).mean(0)
    def runde(q):       # gleiche Winkelschritte um die Mitte der Linse
        c = Polygon(kurve(q, 4, zu=True)).exterior; a = np.linspace(0, 2 * np.pi, k, endpoint=False); return A([(lambda s: A((s.geoms[0] if hasattr(s, 'geoms') else s).coords)[0])(LineString([mitte, mitte + .2 * A([np.cos(b), np.sin(b)])]).intersection(c)) for b in a])
    welt = lambda q, h: m3 + q[:, :1] * u + q[:, 1:2] * v + np.broadcast_to(A(h, float).reshape(-1, 1), (len(q), 1)) * w
    lm, rm = runde(L['linse']), runde(L['rahmen']); li, ra = auf(lm), auf(rm); n = Netz(); x0, x1, z0, z1 = li[:, 0].min(), li[:, 0].max(), li[:, 1].min(), li[:, 1].max(); s = A([1, .90, .70, .40]); P = np.stack([welt(li * a, hoch * (1 - a ** 2.4) - .001) for a in s]); uv = lambda q: np.c_[(np.clip((q[:, 0] - x0) / (x1 - x0), 0, 1) * .94 + .03 + L['bild']) / 2, .03 + .94 * np.clip((z1 - q[:, 1]) / (z1 - z0), 0, 1)]
    dr = np.cross(P[-1][0] - m3, P[-1][1] - m3) @ w
    def kappe(mat, vor): q = Netz(); q.flaeche(mat, P + w * vor, uv=np.stack([uv(li * a) for a in s]), ring_v=True, nach=tuple(w), winkel=80); q.dazu(np.r_[P[-1], [m3 + w * (hoch - .001)]] + w * vor, [(i, (i + 1) % k, k) if dr > 0 else ((i + 1) % k, i, k) for i in range(k)], mat, np.tile(w, (k + 1, 1)), np.r_[uv(li * s[-1]), uv(np.zeros((1, 2)))]); return q
    n += kappe('linse', 0); lf = fuss(mitte + (rm - mitte) * 1.035, boden, tief); S, N = flaeche(lf[:, 0], lf[:, 1]); R = [S - N * boden, welt(ra * .995, -.0012), welt(ra * .960, .0010), welt(ra * .60 + li * .40, .0006), welt(li * 1.035, -.0010), welt(li * .995, -.0040)]; n.flaeche('lampenschwarz', np.stack(R), ring_v=True, nach=tuple(w), winkel=60)
    si = Polygon(auf(kurve(L['sichel'], 2, zu=True))).buffer(0).buffer(-.0003).simplify(.0002); si = max(polys(si), key=lambda f: f.area); q = kissen('lichtleiter', si, lambda a, b: 0 * a, .0040, -.001, .0024, .010, 2); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = u, v, w, m3; q = q.kopie(M); n += q if (np.cross(q.P[q.T[:, 1]] - q.P[q.T[:, 0]], q.P[q.T[:, 2]] - q.P[q.T[:, 0]]) * q.N[q.T[:, 0]]).sum() > 0 else q.umgedreht().setze(N=q.N); return n, kappe, m3 + w * (hoch + .03), Polygon(lf).buffer(0)


def linsenbild(g=256):
    """Eigene Zeichnung für beide Linsen (nebeneinander): Rippen, Abdeckung, Spiegelfläche."""
    from PIL import Image, ImageDraw, ImageFilter
    s = 4; n = g * s; rng = np.random.default_rng(5); T = []
    def feld(x0, x1, z0, z1): return lambda p: [((.03 + .94 * (a - x0) / (x1 - x0)) * n, (.03 + .94 * (z1 - b) / (z1 - z0)) * n) for a, b in p]
    def rippen(im, form, staerke, breite):
        a = np.asarray(im, float); r = np.repeat(rng.normal(0, 1, n // breite + 1), breite)[:n]; m = Image.new('L', (n, n), 0); ImageDraw.Draw(m).polygon(form, fill=255); m = np.asarray(m, float)[..., None] / 255; return Image.fromarray(np.clip(a + m * r[None, :, None] * staerke, 0, 255).astype(np.uint8))
    # außen: Abblendlicht
    f = feld(.7258, .7888, .7931, .8645); im = Image.new('RGB', (n, n), (44, 45, 49)); d = ImageDraw.Draw(im); im = rippen(im, [(0, 0), (n * .27, 0), (n * .27, n), (0, n)], 13, 26); d = ImageDraw.Draw(im)
    d.polygon(f([(.7418, .870), (.795, .870), (.795, .8228), (.7418, .8228)]), fill=(158, 160, 166)); d.polygon(f([(.7418, .8600), (.7480, .8640), (.7520, .8420), (.7525, .8250), (.7428, .8240)]), fill=(240, 241, 244)); d.polygon(f([(.7525, .8440), (.7590, .8440), (.7600, .8240), (.7525, .8240)]), fill=(200, 202, 207)); d.polygon(f([(.7520, .8510), (.7720, .8540), (.7722, .8520), (.7520, .8492)]), fill=(236, 237, 240)); d.polygon(f([(.7510, .8485), (.7680, .8495), (.7660, .8455), (.7510, .8450)]), fill=(108, 109, 116)); im = rippen(im, f([(.7418, .870), (.795, .870), (.795, .8228), (.7418, .8228)]), 9, 11); d = ImageDraw.Draw(im)
    d.rectangle([*f([(.7385, .8228)])[0], *f([(.795, .8150)])[0]], fill=(84, 85, 91)); im = rippen(im, f([(.7385, .8228), (.795, .8228), (.795, .8150), (.7385, .8150)]), 16, 9); d = ImageDraw.Draw(im); d.polygon(f([(.72, .8150), (.795, .8150), (.795, .785), (.72, .785)]), fill=(166, 168, 174)); d.polygon(f([(.72, .8150), (.795, .8150), (.795, .8138), (.72, .8138)]), fill=(196, 198, 203)); d.polygon(f([(.755, .7960), (.795, .8080), (.795, .785), (.755, .785)]), fill=(196, 197, 202)); T.append(im)
    # innen: Fernlicht
    f = feld(.6124, .6628, .7574, .8162); im = Image.new('RGB', (n, n), (176, 178, 184)); d = ImageDraw.Draw(im); k = lambda x, z, r, c, e=1.: d.ellipse([f([(x - r * e, z + r)])[0], f([(x + r * e, z - r)])[0]], fill=c)
    d.polygon(f([(.600, .7835), (.670, .7835), (.670, .75), (.600, .75)]), fill=(206, 207, 212)); k(.6205, .7965, .0125, (142, 144, 150)); k(.6215, .7885, .0060, (92, 94, 101)); k(.6190, .7820, .0032, (112, 113, 120)); k(.6500, .7990, .0042, (96, 98, 105)); k(.6540, .7930, .0030, (128, 130, 136)); d.polygon(f([(.6300, .8120), (.6345, .8135), (.6335, .7700), (.6305, .7700)]), fill=(214, 215, 220)); k(.6320, .7760, .0022, (150, 152, 158)); d.polygon(f([(.6210, .7842), (.6600, .7842), (.6600, .7830), (.6210, .7830)]), fill=(150, 151, 157)); d.polygon(f([(.6480, .8200), (.6650, .8100), (.6650, .7700), (.6585, .7800), (.6560, .7950)]), fill=(190, 191, 197)); T.append(im)
    # Rand abdunkeln, weich zeichnen
    y, x = np.mgrid[0:n, 0:n] / n * 2 - 1; r = (np.abs(x) ** 3.2 + np.abs(y) ** 3.2) ** (1 / 3.2); a = np.clip(1 - .62 * np.clip((r - .80) / .20, 0, 1) ** 1.6, .2, 1)[..., None]; B = Image.new('RGBA', (2 * g, g))
    for i, im in enumerate(T): q = np.asarray(im.filter(ImageFilter.GaussianBlur(n / 210)), float) * a; q = Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).resize((g, g), Image.LANCZOS); q.putalpha(90); B.paste(q, (i * g, 0))
    return B


# ---------------------------------------------------------------- Zusammenbau
def gefuellt(form, d):
    """Fläche mit Löchern gleichmäßig in Dreiecke teilen: (Punkte, Dreiecke)."""
    from scipy.spatial import Delaunay
    r = [ringpunkte(Polygon(c), d) for c in [form.exterior, *form.interiors]]; x0, y0, x1, y1 = form.bounds; h = d * .866; g = A([(x + d / 2 * (j % 2), y) for j, y in enumerate(np.arange(y0 + h / 2, y1, h)) for x in np.arange(x0, x1, d)]); g = g[shapely.contains_xy(form.buffer(-d * .55), g[:, 0], g[:, 1])]; P = np.r_[np.concatenate(r), g]; T = Delaunay(P).simplices; q = P[T]; c = q.mean(1); u, v = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; k = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; o = shapely.contains_xy(form, c[:, 0], c[:, 1]) & (np.abs(k) > 1e-9); T = np.where((k > 0)[:, None], T, T[:, [0, 2, 1]])[o]; return P, T


def wand(mat, ring, hoehen, innen=False):
    """Umlaufende Wand über einem Ring (x, z): hoehen = [(Rückzug nach innen, Höhe über dem Glas) …]."""
    t = einheit(np.roll(ring, -1, 0) - np.roll(ring, 1, 0)); o = np.c_[t[:, 1], -t[:, 0]] * (-1 if innen else 1); P = np.stack([np.c_[ring - o * a, np.full(len(ring), h)] for a, h in hoehen]); n = Netz().flaeche(mat, P, ring_v=True, winkel=50); m = P.reshape(-1, 3)[:len(ring)]; k = len(ring); a, b, c = n.P[n.T[0]]; f = np.cross(b - a, c - a); return n if f[:2] @ o[n.T[0][0] % k] * 1. > 0 else n.umgedreht()


def scheinwerfer(E):
    """Rechter Scheinwerfer. Liefert (fest, dict der leuchtenden Teile, Orte der Lichter)."""
    n = Netz(); g = E['lampe_glas']; setze_glas(g); null = lambda a, b: 0 * a; TB = .034
    def teil(mat, form, tief, dick, fase=.0008, d=.014, stufen=1, vor=0., h=null):
        r = Netz()
        for f in polys(fuss(form, tief, vor).simplify(.00012)): r += lege(kissen(mat, f, lambda a, b: h(a, b) - tief, 0., -dick, fase, d, stufen))
        return r
    # Einfassung hinter dem Glas mit gerundeter Kante zum dunklen Gehäuse
    um_ = max(polys(unary_union([Polygon(t) for t in np.stack([g.P @ U0, g.P[:, 2]], -1)[g.T]]).buffer(1e-5)), key=lambda f: f.area); um_ = Polygon(um_.exterior).buffer(-.0004).simplify(.00025); ho = fuss(HOHL, .0055).simplify(.0002); D = .0055
    P, T = gefuellt(um_.difference(ho.buffer(.0020)), .013); n += lege(Netz().dazu(np.c_[P, np.full(len(P), -D)], T, 'lampenrand', winkel=80)); n += lege(wand('schwarz', ringpunkte(um_, .012), [(0, -.012), (0, .0004)], True))
    r = ringpunkte(ho.buffer(.0020), .011); n += lege(wand('lampenrand', r, [(0, -D), (.0012, -D - .0004), (.0020, -D - .0022), (.0022, -D - .0050)], False)); n += lege(wand('lampenschwarz', r, [(.0022, -D - .0050), (.0030, -TB - .001)], False))
    # Linsen und Gehäuseboden mit Löchern dafür
    a, ka, oa, la = linse(AUSSENLINSE, TB); b, kb, ob, lb = linse(INNENLINSE, TB, w=(.06, 1., -.02)); n += a; n += b
    P, T = gefuellt(Polygon(ho.buffer(.0005).exterior).difference(unary_union([la, lb])).buffer(0), .014); n += lege(Netz().dazu(np.c_[P, np.full(len(P), -TB)], T, 'lampenschwarz', winkel=80))
    # Lichtleisten
    leit = [(HAUPT, .0120), (UNTEN, .0140), (OBEN, .0085), (OBEN_AUSSEN, .0040), (AUSSEN, .0045)]; leucht = [teil('lichtleiter', f, t, .005) for f, t in leit]
    for x in leucht: n += x
    n += teil('lichtleiter', LINKS, .0100, .006, .0003); n += teil('chrom', FEDER, .0130, .004, .0003); n += teil('lampengrau', FELD, .0170, .004); haut = lambda k, mat, vor: (lambda s: s.setze(P=s.P + s.N * vor))(leucht[k].kopie().umbenannt(lichtleiter=mat))
    # untere Lichtkante, Reflektor innen mit Zähnen, Kleinteile
    n += teil('chrom', KANTE_U, .0046, .004, .0004, .020); n += teil('chrom', FLANKE, .0050, .004, .0006); n += teil('chrom', WELLE, .0160, .010, .0006); n += teil('lampensilber', FLUEGEL, .0044, .006, .0016, .013); n += teil('lampengrau', ECKE, .0170, .010, .0010); n += teil('lampengrau', BOGEN, .0240, .010, .0004); n += teil('chrom', SPIEGELWAND, .0250, .016, .0016)
    li = lambda z: np.interp(z, [.7730, .7890, .8010, .8130, .8200], [.5892, .5880, .5888, .5900, .5912]); re = lambda z: np.interp(z, [.7730, .7818, .7950, .8070, .8130, .8200], [.5925, .5962, .5984, .5984, .5962, .5936])
    for z in np.arange(.7735, .8195, .0042): n += teil('lichtleiter', Polygon([(li(z), z), (re(z), z + .0004), (re(z + .0030), z + .0030), (li(z), z + .0032)]), .0032, .002, .0004, .02)
    for (x0, z0), (x1, z1) in RIPPEN: n += teil('lampengrau', LineString([(x0, z0), (x1, z1)]).buffer(.0006, cap_style=2), .0300, .008, .0002, .03, 1, .03)
    L = dict(abblend=ka('licht_w', .0008), fern=kb('licht_w', .0008)); t = Netz()
    for k in range(5): t += haut(k, 'licht_w', .0005)
    o = haut(0, 'licht_o', .0010); o += haut(1, 'licht_o', .0010); o += haut(2, 'licht_o', .0010); L['tfl'] = t; L['blink'] = o; m = lambda f: tuple(_front(*A(f.centroid.coords).T)[0] + [0, .01, 0]); return n, L, dict(abblend=tuple(oa), fern=tuple(ob), blink=m(HAUPT), tfl=m(HAUPT))
