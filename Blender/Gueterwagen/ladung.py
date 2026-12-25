"""Übrige Ladungen: Rundholzstapel, Schüttgut mit Böschung, Paletten im Schiebewandwagen. Rinde, Schnittflächen und Schüttgut sind berechnete
Bilder, keine Fotos."""
import math
import numpy as np
from shapely.geometry import MultiPoint, Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import quader, ebene_z
import bau
from bau import MeshBuilder


# ======================================================================= Rauschen
def _rauschen(h, w, skala, saat, okt=4, streck=(1, 1)):
    """Kachelbares Rauschen aus überlagerten, geglätteten Zufallsgittern, 0 bis 1."""
    r = np.random.default_rng(saat); A = np.zeros((h, w)); g = 1.0; s = 0.0
    for o in range(okt):
        a, b = max(2, int(round(h / (skala * streck[0]) * 2 ** o))), max(2, int(round(w / (skala * streck[1]) * 2 ** o))); G = r.random((a, b)); y, x = np.arange(h) * a / h, np.arange(w) * b / w; i, j = y.astype(int), x.astype(int); fy, fx = (y - i)[:, None], (x - j)[None, :]; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx); i1, j1 = (i + 1) % a, (j + 1) % b
        A += g * (G[i][:, j] * (1 - fy) * (1 - fx) + G[i1][:, j] * fy * (1 - fx) + G[i][:, j1] * (1 - fy) * fx + G[i1][:, j1] * fy * fx); s += g; g *= .5
    return A / s


def holzbild(art, saat=3):
    """Links Rinde (u um den Stamm, v längs), rechts vier Schnittflächen mit Jahrringen."""
    n = 512; B = np.zeros((n, n, 4), np.float32); B[..., 3] = 1; w = 256; y, x = np.mgrid[0:n, 0:w]
    eiche = art == "eiche"; f = _rauschen(n, w, 24 if eiche else 15, saat, 3, (3.2 if eiche else 1.5, 1)); g = _rauschen(n, w, 15, saat + 1, 3, (2.4, 1)); fein = _rauschen(n, w, 6, saat + 2, 2); r1, r2 = 1 - np.abs(2 * f - 1), 1 - np.abs(2 * g - 1); r1, r2 = ((q - q.min()) / (q.max() - q.min()) for q in (r1, r2)); t = np.clip(1.12 - .80 * r1 ** 5 - .52 * r2 ** 6, 0, 1) if eiche else np.clip(1.05 - .42 * r1 ** 4 - .30 * r2 ** 5, 0, 1); t = np.clip(t * (.62 + .62 * fein), 0, 1)
    a, b = (np.array([.120, .095, .070]), np.array([.520, .465, .375])) if eiche else (np.array([.230, .135, .090]), np.array([.600, .440, .320])); C = a + (b - a) * (t ** 1.1)[..., None]; m = np.clip(_rauschen(n, w, 90, saat + 7) * 2.2 - (.92 if eiche else 1.5), 0, 1)[..., None]; C = C * (1 - .50 * m) + np.array([.270, .315, .150]) * .50 * m * (.45 + .75 * t[..., None]); B[:, :w, :3] = C
    for k in range(4):
        i, j = divmod(k, 2); g = 128; yy, xx = (np.mgrid[0:g, 0:g] - g / 2 + .5) / (g / 2); q = np.random.default_rng(saat * 10 + k); cx, cy = q.uniform(-.14, .14, 2); r = np.hypot(xx - cx, yy - cy); W = np.arctan2(yy - cy, xx - cx); r2 = r * (1 + .035 * np.sin(3 * W + k) + .02 * np.sin(5 * W + 2 * k)); ring = .5 + .5 * np.sin(r2 * (62 if eiche else 78)); kern = np.clip((.62 - r2) * 5, 0, 1)[..., None]; C = (np.array([.74, .585, .385]) * (1 - kern) + np.array([.585, .400, .235]) * kern) if eiche else (np.array([.830, .680, .465]) * (1 - kern) + np.array([.775, .570, .355]) * kern); C = C * (1 - .13 * ring[..., None]) * (.90 + .18 * _rauschen(g, g, 26, saat + 20 + k)[..., None])
        for z in range(3): a0 = q.uniform(-math.pi, math.pi); d = np.abs(np.angle(np.exp(1j * (W - a0)))) * r; C[(d < .012) & (r < q.uniform(.45, .8))] *= .52
        C[r2 > .955] = np.array([.24, .17, .11]); B[256 * i + 64:256 * i + 64 + g, w + 128 * j:w + 128 * j + g, :3] = C
    return (np.clip(B[..., :3], 0, 1) * 255).astype(np.uint8)


# ======================================================================= Rundholz
def packe(breit, hoch_, r0, r1, saat, luft=.004):
    """Kreise von unten nach oben in einen Trog der Breite breit legen; jeder neue Stamm sucht die tiefste Lage."""
    q = np.random.default_rng(saat); K = []; x0, x1 = -breit / 2, breit / 2
    for _ in range(400):
        r = q.uniform(r0, r1) if q.random() > .25 else q.uniform(r0, (r0 + r1) / 2); L = [(x, r) for x in np.linspace(x0 + r, x1 - r, 24)]
        for i, (a, b, s) in enumerate(K):
            R = r + s + luft
            for w in (x0 + r, x1 - r):
                d = R * R - (w - a) ** 2
                if d > 0: L.append((w, b + math.sqrt(d)))
            d = R * R - (r - b) ** 2
            if d > 0: L += [(a + math.sqrt(d), r), (a - math.sqrt(d), r)]
            for c, e, t in K[i + 1:]:
                S = r + t + luft; D = math.hypot(c - a, e - b)
                if 1e-6 < D < R + S:
                    u = (R * R - S * S + D * D) / (2 * D); h2 = R * R - u * u
                    if h2 >= 0: h = math.sqrt(h2); m = (a + u * (c - a) / D, b + u * (e - b) / D); L += [(m[0] - h * (e - b) / D, m[1] + h * (c - a) / D), (m[0] + h * (e - b) / D, m[1] - h * (c - a) / D)]
        L = [(x, z) for x, z in L if x0 + r - 1e-9 <= x <= x1 - r + 1e-9 and z >= r - 1e-9 and all(math.hypot(x - a, z - b) >= r + s for a, b, s in K)]
        if not L: break
        x, z = min(L, key=lambda p: (round(p[1], 4), q.random()))
        if z + r > hoch_: 
            if len(K) > 6 and q.random() > .5: break
            continue
        K.append((x, z, r))
    return K


def stapel(mb, mat, breit, hoch_, lang, r0, r1, saat, n=11, kronig=0.0):
    """Ein Holzstoß: Mitte x = 0, Unterkante z = 0. Rückgabe: Kreise (y, z, r)."""
    K = packe(breit, hoch_, r0, r1, saat); q = np.random.default_rng(saat + 99); a = np.linspace(0, 2 * math.pi, n + 1)
    for y, z, r in K:
        l = lang * q.uniform(.955, 1.0); m = q.uniform(-.5, .5) * (lang - l); dr = q.uniform(0, 2 * math.pi); kl = r * q.uniform(.90, .985); d = q.choice((1, -1)); X = (m - l / 2, m, m + l / 2); R = (kl, (r + kl) / 2, r)[::int(d)]; b = q.uniform(-.012, .012); P, N, U = [], [], []; u0 = q.random(); v = q.random()
        for i, (x, s) in enumerate(zip(X, R)):
            w = 1 + .030 * np.sin(2 * a + dr) + .02 * np.sin(3 * a + 2 * dr); w = w / w.max(); P += [(x, y + s * f * math.cos(t) + (b if i == 1 else 0), z + s * f * math.sin(t)) for t, f in zip(a, w)]; N += [(0, math.cos(t), math.sin(t)) for t in a]; U += [((u0 * .0 + t / (2 * math.pi)) * .5 * (.985) + .004, v + (x - X[0]) / 2.4) for t in a]
        P, N, U = np.array(P), np.array(N), np.array(U); U[:, 1] = U[:, 1] - np.floor(U[:, 1].min()); c = n + 1; mb.add(P, [(i * c + j, i * c + j + 1, (i + 1) * c + j + 1, (i + 1) * c + j) for i in range(2) for j in range(n)], mat, normals=N, uvs=U, flip_to=N)
        for i, e in ((0, -1), (2, 1)):
            k = q.integers(4); ui, uj = divmod(int(k), 2); cu, cv = .5 + .25 * (uj + .5) , 1 - (256 * ui + 64 + 64) / 512; Q = P[i * c:i * c + n]; dq = Q[:, 1:] - np.array([y, z]); mb.add(Q, [tuple(range(n))], mat, normals=np.tile((e, 0, 0), (n, 1)), uvs=np.stack([cu + dq[:, 0] * e / R[i] * .1235, cv + dq[:, 1] / R[i] * .1235], 1), flip_to=np.tile((float(e), 0, 0), (n, 1)))
    return K


def huelle(K, breit, zmin):
    """Oberer Umriss des Stapels für die Niederzurrung: Punkte von +y nach -y."""
    P = MultiPoint([(y + (r + .008) * math.cos(t), z + (r + .008) * math.sin(t)) for y, z, r in K for t in np.linspace(0, math.pi, 13)] + [(-breit / 2, zmin), (breit / 2, zmin)]).convex_hull; q = np.array(P.exterior.coords[:-1]); q = q[q[:, 1] > zmin - 1e-6]; return q[np.argsort(-q[:, 0])]


# ======================================================================= Schüttgut
def schuettbild(art, saat=5):
    n = 512; a, b, k = {"kohle": ((.012, .012, .013), (.110, .110, .115), 9), "schotter": ((.20, .20, .20), (.56, .55, .53), 11), "kalk": ((.50, .48, .44), (.84, .82, .78), 9), "erz": ((.125, .060, .042), (.42, .215, .150), 8)}[art]; f = _rauschen(n, n, k, saat, 3); g = _rauschen(n, n, k * 3.1, saat + 1, 2); q = np.random.default_rng(saat + 2); P = q.random((900, 2)) * n; t = q.random(900); y, x = np.mgrid[0:n, 0:n]; D = np.full((n, n), 9e9); E = D.copy(); W = np.zeros((n, n))
    for (py, px), w in zip(P, t):          # Körner als Voronoi-Zellen (nur die Umgebung jedes Punktes)
        r = 46; yi, xi = (np.arange(int(py) - r, int(py) + r) % n), (np.arange(int(px) - r, int(px) + r) % n); dy = (np.arange(int(py) - r, int(py) + r) - py)[:, None]; dx = (np.arange(int(px) - r, int(px) + r) - px)[None, :]; d = np.hypot(dy, dx); I = np.ix_(yi, xi); o = D[I]; nah = d < o; E[I] = np.where(nah, o, np.minimum(E[I], d)); D[I] = np.where(nah, d, o); W[I] = np.where(nah, w, W[I])
    fuge = np.clip((E - D) / 5.0, 0, 1); T = np.clip((.30 + .70 * W) * (.55 + .45 * fuge) * (.72 + .56 * f) * (.80 + .40 * g), 0, 1); B = np.ones((n, n, 4), np.float32); B[..., :3] = np.array(a) + (np.array(b) - np.array(a)) * T[..., None]; return (np.clip(B[..., :3], 0, 1) * 255).astype(np.uint8)


def haufen(mb, mat, x0, x1, b, zr, kuppen, hoehe, saat, nx=56, ny=13, tief=.10):
    """Schüttkegel im Trog: Fläche x0..x1, |y| <= b, am Rand tief unter zr; Kuppen an den x-Lagen."""
    X, Y = np.linspace(x0, x1, nx + 1), np.linspace(-b, b, ny + 1); XX, YY = np.meshgrid(X, Y, indexing="ij"); H = np.zeros_like(XX)
    for c in kuppen: H = np.maximum(H, hoehe - (np.sqrt(((XX - c) * .52) ** 2 + (YY * .98) ** 2 + .30 ** 2) - .30) * .74)
    r = _rauschen(nx + 1, ny + 1, 6, saat, 3); Z = zr - tief + np.maximum(H, 0) + (r - .5) * .075; rand = np.minimum(np.minimum(XX - x0, x1 - XX), b - np.abs(YY)); Z = np.where(rand < 1e-6, zr - tief - .02, Z); gx, gy = np.gradient(Z, X, Y); N = np.stack([-gx, -gy, np.ones_like(Z)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); P = np.stack([XX, YY, Z], -1).reshape(-1, 3); c = ny + 1; F = [(i * c + j, (i + 1) * c + j, (i + 1) * c + j + 1, i * c + j + 1) for i in range(nx) for j in range(ny)]; N = N.reshape(-1, 3); mb.add(P, F, mat, normals=N, uvs=P[:, :2] / 1.35, flip_to=N)


# ======================================================================= Paletten
def palette(mb, M, x, y, z, folie, karton, hoehe=1.55, quer_=False):
    """Euro-Palette 1200 x 800 mm (1,20 m quer zum Wagen) mit eingeschweißter Ware."""
    h = M["palette"]; q = lambda a, b, c, m=h, r=0.0: quader(mb, m, (x + a[0], x + a[1]), (y + b[0], y + b[1]), (z + c[0], z + c[1]), r=r)
    for a in (-.3275, -.0, .3275): q((a - .0725 + (0 if a else .0225), a + .0725 - (0 if a else .0225)), (-.60, .60), (.122, .144)); q((a - .05, a + .05), (-.60, .60), (0, .022))
    for a in (-.166, .166): q((a - .05, a + .05), (-.60, .60), (.122, .144))
    for b in (-.5275, 0, .5275): q((-.40, .40), (b - .0725, b + .0725), (.100, .122)); [q((a - .05, a + .05), (b - .0725 + .0, b + .0725), (.022, .100)) for a in (-.35, 0, .35)]
    q((-.385, .385), (-.585, .585), (.144, .144 + hoehe), karton); q((-.392, .392), (-.592, .592), (.158, .146 + hoehe + .004), folie, .022) if folie else None


def stoffe(M, holz=("eiche",), schutt="kohle"):
    for a in holz: M["holz_" + a] = bau.image_material("Rundholz " + a, bau.image_from_array("Rundholz_" + a, holzbild(a)), rough=.86)
    M["schutt"] = bau.image_material("Schuettgut " + schutt, bau.image_from_array("Schuettgut_" + schutt, schuettbild(schutt)), rough=.92); M["palette"] = neu("GW Palettenholz", srgb(172, 134, 88), rough=.85); return M
