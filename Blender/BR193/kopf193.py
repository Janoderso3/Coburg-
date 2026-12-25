"""Bug der BR 193 (GFK-Haube): Unterteil mit Frontklappe, Lüftungslatten und Scheinwerfern, umlaufende Fase, Scheibenpartie mit
Dachstück und drittem Spitzenlicht, Griffe, Wischer und Rangierleuchten. Gebaut für das Ende bei +x, das andere ist halb gedreht."""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen193 as FL
import bau
import masse193 as MA
import material193 as MT
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, rrect, tube
from flaechen193 import BD, UT, laibung, netz, glatt
from kopfhc import schraube
from wagen import region, rand_innen

KEIN = np.array([])
GU = np.unique(np.concatenate([s * np.concatenate([np.linspace(0, FL.U1, 9), np.linspace(FL.U1, FL.U2, 15), [2.0, 2.3]]) for s in (1, -1)]))
GZ = np.array([1.45, 1.55, 1.65, 1.75, 1.85, 1.95, 2.05, 2.15, 2.24, 2.283, 2.31])
GS, GY = np.linspace(0, BD.L, 30), np.linspace(-1.1, 1.1, 15)
W_U, W_O = 0.007, 0.022                                # halbe Breite der gerundeten Kanten: unten scharf, oben weich


def ring(pts, step=0.04): return bau.densify_ring(np.vstack([pts, pts[:1]]), step)


def karte(g, f, step=0.03):
    """Vieleck aus einer Ansicht in den Parameterraum einer Fläche übertragen; f(a, b) -> (a', b')."""
    out = []
    for p in bau.as_polys(g):
        r = [np.stack(f(*bau.densify_ring(np.asarray(q.coords), step).T), 1) for q in [p.exterior] + list(p.interiors)]; out.append(Polygon(r[0], r[1:]).buffer(0))
    return unary_union(out)


def uz(g, step=0.03): return karte(g, lambda y, z: (UT.u_aus_y(y, z), z), step)          # Stirnansicht -> Unterteil
def sy(g, step=0.03): return karte(g, lambda y, z: (BD.s_aus_z(z, y), y), step)          # Stirnansicht -> Scheibenpartie
def sp(g): return shapely.affinity.scale(g, -1, 1, origin=(0, 0))
def spy(g): return shapely.affinity.scale(g, 1, -1, origin=(0, 0))
def beide(g): return unary_union([g, sp(g)])
def linie(p, b): return LineString(p).buffer(b / 2, cap_style=2, join_style=2)


# ------------------------------------------------------------------ Umrisse im Unterteil (u, z), rechte Hälfte u > 0
def u_tafel(z): return np.interp(z, [MA.Z_BUG_U + 0.008, 2.283], [0.948, 1.050])          # Außenkante der Frontklappe
def y_v(z): return np.interp(z, [MA.V_KANTE[1][1], MA.V_KANTE[0][1]], [MA.V_KANTE[1][0], MA.V_KANTE[0][0]])


def _kante():
    """Untere Fasenkante im Unterteil, um W_U nach unten versetzt (für das Blech), und die Kante selbst."""
    _, q = FL.kante_unten(73); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1); n[n[:, 1] > 0] *= -1; n[-1] = [0, -1]; a = q + n * W_U; a[-1, 0] = q[-1, 0]; a[0, 0] = UT.u_aus_x(MA.X_KOPF + 0.005, a[0, 1]); return q, a


KU_Q, KU_A = _kante()


def umriss_unten():
    z = np.linspace(KU_A[0, 1], MA.Z_BUG_U, 12); h = np.stack([UT.u_aus_x(np.full(12, MA.X_KOPF + 0.005), z), z], 1); r = np.vstack([KU_A[::-1], h[1:]]); return Polygon(np.vstack([r, (r * [-1, 1])[::-1]])).buffer(0)


UMRISS = umriss_unten()


def _spalt(k):
    """Lüftungsspalt k (0 oben … 3 unten) zwischen den Latten."""
    ao, au, io, iu = MA.LATTEN[k]; t = np.linspace(0, 1, 9); f = lambda za, zi: zi + (za - zi) * t ** 1.35; o, u = f(ao, io), f(au, iu); uo, uu = u_tafel(ao) - 0.014, u_tafel(au) - 0.014; vo, vu = y_v(io), y_v(iu); return Polygon(np.vstack([np.stack([vo + (uo - vo) * t, o], 1), np.stack([vu + (uu - vu) * t, u], 1)[::-1]]))


def _latte(k):
    """Latte unter dem Spalt k."""
    o, u = np.asarray(_spalt(k).exterior.coords)[9:18][::-1], None
    if k < 3: u = np.asarray(_spalt(k + 1).exterior.coords)[:9]
    else: z = MA.Z_BUG_U + 0.008; u = np.stack([np.linspace(y_v(z), u_tafel(z) - 0.014, 9), np.full(9, z)], 1)
    return Polygon(np.vstack([o, u[::-1]])).buffer(0)


TAFEL = Polygon([(1.050, 2.283), (0.948, MA.Z_BUG_U + 0.008), (-0.948, MA.Z_BUG_U + 0.008), (-1.050, 2.283)])
SPALTE = [_spalt(k) for k in range(4)]; LATTEN = [_latte(k) for k in range(4)]
SPALTE[0] = unary_union([SPALTE[0], Polygon([(0.225, MA.LATTEN[0][3]), (0.300, MA.LATTEN[0][3]), (0.330, MA.LATTEN[0][2] - 0.001), (0.292, 1.9225)]).buffer(0)])          # gerundeter Übergang zum Mittelstück
LEUCHTE = Polygon(glatt([(1.030, 1.987), (1.120, 2.016), (1.250, 2.054), (1.370, 2.090)], 3).tolist() + [(1.398, 2.092), (1.405, 2.075), (1.409, 1.960), (1.408, 1.830), (1.402, 1.680), (1.395, 1.590), (1.383, 1.545), (1.355, 1.510), (1.310, 1.490), (1.200, 1.480), (0.974, 1.472)]).buffer(0)
KLAR = Polygon([(1.050, 1.963), (1.120, 1.985), (1.250, 2.023), (1.352, 2.050), (1.358, 1.900), (1.352, 1.700), (1.342, 1.590), (1.322, 1.552), (1.280, 1.530), (1.200, 1.520), (0.996, 1.512)]).buffer(0.012, join_style=1).buffer(-0.012, join_style=1)
LAMPE_O, LAMPE_U = (8.800, 1.147, 1.862, 0.082), (8.786, 1.160, 1.664, 0.096)          # Fernlicht oben, LED-Ring unten: x, y, z, Halbmesser


# ------------------------------------------------------------------ Umrisse in der Scheibenpartie (s, y)
def _halbe(z, y): return [(y, z)]


S_KN = BD.s_aus_z(np.full(41, MA.Z_KNICK), np.linspace(-1.046, 1.046, 41))
Y_KN = np.linspace(-1.046, 1.046, 41)
_so = BD.s_aus_x(np.full(21, MA.X_KOPF + 0.005), np.linspace(-1, 1, 21) * (FL.y_rand(0.02) - W_O))


def umriss_oben():
    """Dachstück, Scheibe, Brüstung: seitlich bis kurz vor die obere Fasenkante, unten bis zur umlaufenden Kante."""
    ys = np.linspace(-1, 1, 21) * (FL.y_rand(0.02) - W_O); s = np.linspace(float(_so[-1]), float(S_KN[-1]) - W_U, 60); r = np.stack([s, FL.y_rand(s) - W_O], 1); yu = np.linspace(1, -1, 41) * (r[-1, 1]); u = np.stack([BD.s_aus_z(np.full(41, MA.Z_KNICK), yu) - W_U, yu], 1); o = np.stack([_so, ys], 1); return Polygon(np.vstack([r, u[1:-1], (r * [1, -1])[::-1], o[1:-1]])).buffer(0)


UMRISS_O = umriss_oben()
_y0, _z0 = MA.SCHEIBE[0]; _y1, _z1 = MA.SCHEIBE[1]
SCHEIBE = sy(Polygon([(_y0, _z0), (_y1, _z1), (-_y1, _z1), (-_y0, _z0)]))
GLAS = [sy(Polygon(MA.GLAS).buffer(-0.012, join_style=1).buffer(0.012, join_style=1)), ]; GLAS.append(spy(GLAS[0]))
_b, _xu, _xo = MA.DACHLICHT[0][0], MA.DACHLICHT[0][1], MA.DACHLICHT[1][1]
LICHT = Polygon([(BD.s_aus_z(np.array([_z1 + 0.020]), np.array([0.0]))[0], -_b), (BD.s_aus_z(np.array([_z1 + 0.020]), np.array([0.0]))[0], _b), (BD.s_aus_x(np.array([_xo]), np.array([0.0]))[0], _b), (BD.s_aus_x(np.array([_xo]), np.array([0.0]))[0], -_b)])


# ================================================================== Haut
def _kantenstreifen(mb, mat, A, B, K, NA, NB, k=0.45):
    """Gerundete Kante zwischen zwei Flächen: Randpunkte A und B, theoretische Kante K, Normalen der beiden Flächen."""
    m = (A + B) / 2; m = m + (K - m) * k; nm = NA + NB; nm /= np.linalg.norm(nm, axis=1, keepdims=True); q1 = (A + m) / 2 + (K - (A + m) / 2) * 0.12; q2 = (B + m) / 2 + (K - (B + m) / 2) * 0.12; n1 = NA + nm; n1 /= np.linalg.norm(n1, axis=1, keepdims=True); n2 = NB + nm; n2 /= np.linalg.norm(n2, axis=1, keepdims=True); P = np.stack([A, q1, m, q2, B], 1); N = np.stack([NA, n1, nm, n2, NB], 1); netz(mb, P, mat, N, N)


def fase_punkte(n=73):
    """Beide Fasenkanten mit gleicher Punktzahl, an der Dachfuge und an der Bugecke zusammengeführt."""
    P, q = FL.kante_unten(n); s0, s1 = float(BD.s_aus_x(np.array([MA.X_KOPF]), np.array([1.10]))[0]), float(BD.s_aus_z(np.array([MA.Z_KNICK]), np.array([1.046]))[0]); s = np.linspace(s0, s1, n); return BD.surface(s, FL.y_rand(s)), P, s, q


def _fase(mb, mbs, M):
    """Fase zwischen Dachrand/Scheibe und Seitenwand; läuft vorn in der umlaufenden Kante aus."""
    O, U, s, q = fase_punkte(); d = U - O; L = np.linalg.norm(d, axis=1, keepdims=True); d = d / np.maximum(L, 1e-9); wo, wu = np.minimum(W_O, L * 0.30), np.minimum(W_U, L * 0.20); A, B = O + d * wo, U - d * wu; t = np.linspace(0, 1, 9)[None, :, None]; wulst = np.interp(np.arange(len(s)), [0, 12, 34, 60, 72], [0.0, 0.004, 0.016, 0.022, 0.0])[:, None, None]
    P = A[:, None] * (1 - t) + B[:, None] * t; N0 = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N0 /= np.maximum(np.linalg.norm(N0, axis=-1, keepdims=True), 1e-9); N0 *= np.where((N0 * np.array([0.5, 1.0, 0.6])).sum(-1, keepdims=True) < 0, -1, 1); N0[-1] = N0[-2]; P = P + N0 * wulst * 4 * t * (1 - t); N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); N *= np.where((N * N0).sum(-1, keepdims=True) < 0, -1, 1); N[-2:] = N[-3]
    a = np.stack([s, FL.y_rand(s) - W_O], 1); PA, NA = BD.surface(a[:, 0], a[:, 1]), BD.normal(a[:, 0], a[:, 1]); b = KU_A if len(KU_A) == len(q) else None; PB, NB = UT.surface(b[:, 0], b[:, 1]), UT.normal(b[:, 0], b[:, 1])
    for sg in (1, -1):
        k = np.array([1, sg, 1.0]); netz(mb, P * k, M["fase"], N * k, N * k); _kantenstreifen(mb, M["fase"], PA * k, A * k, O * k, NA * k, N[:, 0] * k); _kantenstreifen(mb, M["fase"], B * k, PB * k, U * k, N[:, -1] * k, NB * k)
        i = np.arange(0, len(s), 4); Q = np.stack([PA[i] * k - NA[i] * k * 0.012, O[i] * k - (NA + N[:, 0])[i] * k * 0.010, P[i, 4] * k - N[i, 4] * k * 0.012, U[i] * k - (NB + N[:, -1])[i] * k * 0.010, PB[i] * k - NB[i] * k * 0.012], 1); netz(mb, Q, M["lack_innen"], -N[i][:, [0, 2, 4, 6, 8]] * k)          # Rückseite gegen Lichtspalte
    # umlaufende Kante vorn zwischen Brüstung und Unterteil
    y = np.linspace(-1, 1, 41) * float(a[-1, 1]); sk = BD.s_aus_z(np.full(41, MA.Z_KNICK), y); uk = UT.u_aus_y(y, np.full(41, MA.Z_KNICK)); PA, NA = BD.surface(sk - W_U, y), BD.normal(sk - W_U, y); PB, NB = UT.surface(uk, np.full(41, MA.Z_KNICK - W_U)), UT.normal(uk, np.full(41, MA.Z_KNICK - W_U)); K = (BD.surface(sk, y) + UT.surface(uk, np.full(41, MA.Z_KNICK))) / 2; _kantenstreifen(mb, M["bruestung"], PA, PB, K, NA, NB)
    netz(mb, np.stack([PA - NA * 0.012, PB - NB * 0.012], 1), M["lack_innen"], -NA[:, None])


def _unterteil(mbs, M, A):
    """Haut des Unterteils mit Frontklappe, Lüftungslatten und Ausschnitten der Scheinwerfer."""
    mb = mbs["kasten"]; L2 = beide(LEUCHTE); fuge = 0.0055; rand = TAFEL.buffer(fuge, join_style=2).intersection(UMRISS); ober = Polygon([(-1.2, 2.283), (1.2, 2.283), (1.2, 2.2945), (-1.2, 2.2945)]).intersection(TAFEL.buffer(0.012, join_style=2)); loch = unary_union([rand, ober]); haut_ = UMRISS.difference(unary_union([loch, L2])); streif = box(-1.056, 2.2945, 1.056, 2.60); region(mb, UT, haut_.difference(streif), M["lack"], GU, GZ); region(mb, UT, haut_.intersection(streif), M["bruestung"], GU, GZ)
    region(mb, UT, loch.difference(TAFEL.buffer(-0.006)), M["fuge"], GU, GZ, off=-0.016); laibung(mb, UT, unary_union([loch, L2]), 0.018, M["lack_kante"], step=0.10); sp4 = unary_union([beide(s) for s in SPALTE]); la = [beide(l) for l in LATTEN]; v = Polygon([(-1, 1.918), (1, 1.918), (1, 1), (-1, 1)]); rest = TAFEL.buffer(-0.0015).difference(unary_union([sp4] + la)); vstueck = rest.intersection(v).intersection(box(-0.34, 1, 0.34, 1.918)); steg = rest.intersection(v).difference(vstueck); oben = rest.difference(v)
    if A["tafelfuge"]: region(mb, UT, box(-0.29, 1.9155, 0.29, 1.9185), M["fuge"], GU, KEIN, off=0.0004)
    region(mb, UT, oben, M["tafel_oben"], GU, GZ); region(mb, UT, vstueck, M["tafel_v"], GU, GZ); region(mb, UT, steg, M["tafel_oben"] if not A["steg_lack"] else M["lack"], GU, GZ); laibung(mb, UT, TAFEL.buffer(-0.0015), 0.014, M["fuge"], step=0.2)
    for k, l in enumerate(la):
        r = A["rahmen"][k]; region(mb, UT, l if not r else l.buffer(-0.0060, join_style=2), M[f"latte{k + 1}"], GU, GZ)
        if r: region(mb, UT, l.difference(l.buffer(-0.0060, join_style=2)), M["latte_rand"], GU, GZ)
    # Spalte: schräge Lamellenkante, dahinter Lochblech
    laibung(mb, UT, sp4, 0.030, M["fuge"], step=0.10); region(mb, UT, sp4, M["lochblech"], GU, KEIN, off=-0.022, uvmap=lambda q: q / 0.05); region(mb, UT, UMRISS.difference(L2.buffer(0.002)), M["lack_innen"], GU[::2], GZ[::3], off=-0.040, innen=True)
    for u, z in ((0.970, 2.250), (0.328, 2.250), (-0.328, 2.250), (-0.970, 2.250)): p, n = UT.place(np.array([u]), np.array([z]), 0.0)[0], UT.normal(np.array([u]), np.array([z]))[0]; region(mb, UT, Point(u, z).buffer(0.0165), M["fuge"], KEIN, KEIN, off=0.0007); region(mb, UT, unary_union([Point(u, z).buffer(0.0125, quad_segs=6)]), M["schraube_dunkel"], KEIN, KEIN, off=0.0010); schraube(mb, M["schraube_dunkel"], p, n, 0.0085, 0.005)
    # Unterkante der Haube
    c = np.asarray(UMRISS.exterior.coords); u = np.linspace(-c[:, 0].max() + 0.02, c[:, 0].max() - 0.02, 60); z = np.full(60, MA.Z_BUG_U); P, N = UT.surface(u, z), UT.normal(u, z); netz(mb, np.stack([P, P - N * 0.055], 1), M["lack_kante"], (0, 0, -1.0))


def _leuchten(mbs, M):
    """Scheinwerfer: schwarz bedruckte Abdeckscheibe, silbernes Gehäuse mit zwei verschnittenen Töpfen, oben Fernlicht, unten LED-Ring."""
    mb, gl = mbs["kasten"], mbs["glas"]; T = 0.045
    for s in (1, -1):
        um = (lambda g: g) if s > 0 else sp; g, k = um(LEUCHTE), um(KLAR); region(mb, UT, g.buffer(-0.004, join_style=1).difference(k), M["siebdruck"], GU, GZ, off=-0.0015); region(mb, UT, g.difference(g.buffer(-0.010, join_style=1)), M["gummi"], GU, GZ, off=-0.006); region(gl, UT, k, M["glas_leuchte"], GU, GZ, off=-0.0015); laibung(mb, UT, k.buffer(0.004), T, M["leuchte_silber"], step=0.03, off0=-0.004)
        toepfe = unary_union([Point(s * LAMPE_O[1], LAMPE_O[2]).buffer(0.104, quad_segs=10), Point(s * LAMPE_U[1], LAMPE_U[2]).buffer(0.112, quad_segs=10)]); loch = karte(toepfe, lambda y, z: (UT.u_aus_y(y, z), z), 0.02).intersection(k.buffer(0.006)); region(mb, UT, k.buffer(0.006).difference(loch), M["leuchte_silber"], np.unique(np.concatenate([GU, np.linspace(-1.42, -0.98, 18), np.linspace(0.98, 1.42, 18)])), np.linspace(1.5, 2.06, 20), off=-T)
        for p in bau.as_polys(loch):          # Topfwände laufen gerade nach hinten bis zur Lampenebene
            c = bau.densify_ring(np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords), 0.02); a = UT.place(c[:, 0], c[:, 1], -T); b = a.copy(); b[:, 0] = np.minimum(8.772, a[:, 0] - 0.002); m = np.array([8.8, s * 1.153, 0]); w = np.stack([0 * a[:, 0] + 0.15, 0 * a[:, 0], 0 * a[:, 0]], 1); n = len(c)
            zm = np.where(a[:, 2] > 1.765, LAMPE_O[2], LAMPE_U[2]); w[:, 1] = m[1] - a[:, 1]; w[:, 2] = zm - a[:, 2]; w /= np.linalg.norm(w, axis=1, keepdims=True); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["leuchte_silber"], normals=np.concatenate([w, w]), flip_to=np.concatenate([w, w]))
        extrude_2d(mb, M["leuchte_silber"], toepfe.buffer(0.002).difference(unary_union([Point(s * l[1], l[2]).buffer(l[3] - 0.002) for l in (LAMPE_O, LAMPE_U)])), 0.003, plane_map((8.770, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
        x, y, z, r = LAMPE_O; T1 = mat4(rot_y(math.pi / 2), (8.772, s * y, z)); add_lathe(mb, M["schraube"], [(r - 0.010, 0.004), (r - 0.007, 0.012), (r - 0.002, 0.014), (r + 0.002, 0.010), (r + 0.003, 0.0)], 32, T1); add_lathe(mb, M["reflektor"], [(0.012, -0.050), (r * 0.45, -0.044), (r * 0.75, -0.026), (r - 0.006, 0.004)], 32, T1); add_lathe(mbs["licht_fern"], M["licht_fern"], [(0.0, -0.022), (0.014, -0.026), (0.020, -0.034), (0.022, -0.048)], 18, T1); add_lathe(mb, M["reflektor"], [(0.0, -0.008), (0.018, -0.010), (0.023, -0.016), (0.024, -0.024)], 16, T1); add_lathe(gl, M["glas_leuchte"], [(0.0, 0.020), (r * 0.5, 0.017), (r - 0.006, 0.008)], 28, T1)
        x, y, z, r = LAMPE_U; T2 = mat4(rot_y(math.pi / 2), (8.772, s * y, z)); add_lathe(mb, M["schraube"], [(r - 0.004, 0.008), (r, 0.011), (r + 0.004, 0.006), (r + 0.005, 0.0)], 32, T2); add_lathe(mb, M["leuchte_platte"], [(0.0, 0.004), (r - 0.004, 0.004)], 32, T2, smooth=False); add_lathe(mb, M["leuchte_dunkel"], [(0.0, 0.0125), (0.020, 0.0120), (0.026, 0.0080), (0.027, 0.004)], 20, T2)
        for j, (q, m_, ph) in enumerate(((0.037, 12, 0.0), (0.050, 17, 0.2), (0.063, 22, 0.0), (0.076, 27, 0.1), (0.087, 31, 0.0))):          # LED-Punkte: weiß, jeder vierte rot
            for i in range(m_):
                a = 2 * math.pi * (i + ph) / m_; rot = (i + j) % 4 == 2; ziel, mat = (mbs["licht_schluss"], M["licht_schluss"]) if rot else (mbs["licht_spitze"], M["licht_spitze"]); add_lathe(ziel, mat, [(0.0, 0.0022), (0.0040, 0.0)], 6, T2 @ mat4(None, (q * math.cos(a), q * math.sin(a), 0.0046)), smooth=False)
        add_lathe(gl, M["glas_leuchte"], [(0.0, 0.014), (r - 0.004, 0.009)], 28, T2)


def _scheibenpartie(mbs, M, A):
    """Dachstück, schwarzer Scheibenrand, zwei Scheiben mit Mittelpfosten, Brüstung."""
    mb, gl = mbs["kasten"], mbs["glas"]; f = 0.0035; sch = SCHEIBE; gr = unary_union(GLAS); dach = UMRISS_O.difference(unary_union([sch.buffer(f, join_style=2), LICHT.buffer(f, join_style=2)])); m = box(-1, -2, float(sch.centroid.x), 2); region(mb, BD, dach.intersection(m), M["dach_bug"], GS, GY); br = dach.difference(m); region(mb, BD, br, M["bruestung"], GS, GY)
    region(mb, BD, unary_union([sch.buffer(f, join_style=2), LICHT.buffer(f, join_style=2)]).difference(unary_union([sch.buffer(-0.004), LICHT.buffer(-0.004)])), M["fuge"], GS, GY, off=-0.007); laibung(mb, BD, unary_union([sch.buffer(f, join_style=2), LICHT.buffer(f, join_style=2)]), 0.010, M["fuge"], step=0.10)
    region(mb, BD, sch.buffer(-0.0005).difference(gr), M["siebdruck"], GS, GY, off=-0.001); region(gl, BD, gr, M["glas_front"], GS, GY, off=-0.001); laibung(mb, BD, gr, 0.022, M["fuge"], step=0.10, off0=-0.002); region(mb, BD, sch.buffer(0.03).difference(gr), M["fuge"], GS[::2], GY, off=-0.023, innen=True)
    region(mb, BD, dach.buffer(0.004), M["lack_innen"], GS[::2], GY[::2], off=-0.014, innen=True)
    k = box(float(sch.bounds[2]) + 0.030, -1.02, float(sch.bounds[2]) + 0.0335, 1.02).intersection(br); region(mb, BD, k, M["fuge"], GS, GY, off=0.0004)          # feine Fuge unter der Scheibe


def _dachlicht(mbs, M):
    """Drittes Spitzenlicht: Kasten hinter trapezförmigem Glas, Ringleuchte mit Blick nach vorn."""
    mb, gl = mbs["kasten"], mbs["glas"]; region(gl, BD, LICHT, M["glas_dachlicht"], GS, GY, off=-0.001); r = LICHT.difference(LICHT.buffer(-0.016, join_style=2)); region(mb, BD, r, M["siebdruck"], GS, GY, off=-0.0025); laibung(mb, BD, LICHT, 0.020, M["fuge"], step=0.1, off0=-0.002)
    c = bau.densify_ring(np.asarray(LICHT.buffer(-0.002).exterior.coords), 0.08)[:-1]; a = BD.place(c[:, 0], c[:, 1], -0.020); xw = 8.300; b = np.stack([np.full(len(c), xw), a[:, 1], np.clip(a[:, 2], 3.440, 3.690)], 1); n = len(c); m = np.array([8.45, 0, 3.56]); mb.add(np.concatenate([a, b]), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], M["leuchte_silber"], flip_to=np.concatenate([m - a, m - b]))
    extrude_2d(mb, M["leuchte_silber"], box(-0.262, 3.435, 0.262, 3.700), 0.004, plane_map((xw - 0.002, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); T = mat4(rot_y(math.pi / 2 - 0.10), (xw + 0.006, 0, 3.570)); add_lathe(mb, M["leuchte_dunkel"], [(0.0, 0.030), (0.030, 0.028), (0.034, 0.012)], 22, T); add_lathe(mb, M["reflektor"], [(0.034, 0.012), (0.050, 0.014), (0.066, 0.034)], 30, T); add_lathe(mb, M["schraube"], [(0.066, 0.034), (0.071, 0.038), (0.076, 0.034), (0.078, 0.0)], 30, T)
    for i in range(16): t = 2 * math.pi * i / 16; add_lathe(mbs["licht_spitze"], M["licht_spitze"], [(0.0, 0.003), (0.0062, 0.0)], 8, T @ mat4(None, (0.050 * math.cos(t), 0.050 * math.sin(t), 0.0165)), smooth=False)


# ================================================================== Anbauteile
def bd(s, y, o=0.0): return BD.place(np.array([s]), np.array([y]), o)[0], BD.normal(np.array([s]), np.array([y]))[0]
def bz(z, y, o=0.0): return bd(float(BD.s_aus_z(np.array([z]), np.array([y]))[0]), y, o)
def ut(u, z, o=0.0): return UT.place(np.array([u]), np.array([z]), o)[0], UT.normal(np.array([u]), np.array([z]))[0]


def _griffe(mb, M):
    """Drei Griffstangen unter der Scheibe, seitliche Griffe am Bug, Kameragehäuse, Makrofon, Aufkleberfelder."""
    for ya, yb in ((-1.012, -0.592), (-0.206, 0.226), (0.592, 1.012)):
        ys = np.linspace(ya, yb, 7); q = np.array([bz(2.425, y, 0.0)[0] + np.array([0.052, 0, 0.030]) for y in ys]); a, b = bz(2.418, ya, -0.004)[0], bz(2.418, yb, -0.004)[0]; tube(mb, M["griff_front"], fillet_path(np.vstack([[a], q, [b]]), 0.030, 4), 0.0095, 10)
        for y in (ya, yb): p, n = bz(2.418, y); add_lathe(mb, M["griff_front"], [(0.0, 0.008), (0.015, 0.008), (0.018, 0.0)], 14, mat4(frame_from_axis(n), p))
    for s in (1, -1):
        o, u = np.array(ut(s * 1.500, 2.318)[0]), np.array(ut(s * 1.520, 1.470)[0]); a = np.array([8.640, s * 1.408, 2.320]); b = np.array([8.500, s * 1.412, 1.560]); tube(mb, M["griff_seite"], fillet_path(np.array([o, [8.735, s * 1.400, 2.322], [8.727, s * 1.404, 2.250], [8.600, s * 1.412, 1.600], [8.585, s * 1.392, 1.500], u]), 0.020, 4), 0.0125, 10)
        for p_, u_, z_ in ((o, 1.500, 2.318), (u, 1.520, 1.470)): n = ut(s * u_, z_)[1]; add_lathe(mb, M["griff_seite"], [(0.0, 0.007), (0.020, 0.007), (0.024, 0.0)], 14, mat4(frame_from_axis(n), p_))
        p, n = ut(s * 1.622, 1.887); T = mat4(frame_from_axis(n), p); add_lathe(mb, M["rahmen"], [(0.030, 0.004), (0.040, 0.010), (0.047, 0.008), (0.050, 0.0)], 28, T); add_lathe(mb, M["gewebe_dunkel"], [(0.0, 0.0035), (0.031, 0.0035)], 24, T, smooth=False)          # Makrofon
        for w in range(6): add_box(mb, M["rahmen"], (0.0035, 0.062, 0.0035), p + n * 0.006 + np.array([0, 0, (w - 2.5) * 0.0105]), r=0.0, rot=frame_from_axis(n)[:, [2, 0, 1]])
        # Gehäuse unter der Scheibe
        p, n = bz(2.430, s * 0.325); R = np.column_stack([n, np.cross([0, 0, 1.0], n) / np.linalg.norm(np.cross([0, 0, 1.0], n)), [0, 0, 0]]); R[:, 2] = np.cross(R[:, 0], R[:, 1]); add_box(mb, M["kasten_front"], (0.070, 0.088, 0.142), p + n * 0.036, r=0.010, rot=R); add_box(mb, M["fuge"], (0.030, 0.104, 0.110), p + n * 0.012, r=0.006, rot=R); add_box(mb, M["reflektor_rot"], (0.003, 0.060, 0.013), p + n * 0.0715 + R[:, 2] * -0.014, r=0.0, rot=R); [schraube(mb, M["schraube_dunkel"], p + n * 0.071 + R[:, 1] * a + R[:, 2] * b, n, 0.0045, 0.002) for a in (-0.034, 0.034) for b in (-0.058, 0.058)]
        for w, m in ((0.012, "schraube_dunkel"),): add_lathe(mb, M[m], [(0.0, 0.010), (0.010, 0.010), (0.013, 0.0)], 12, mat4(frame_from_axis(n), p + n * 0.070 + R[:, 2] * 0.034))


WISCH = dict(achse=(0.529, 2.383), achse2=(0.466, 2.381), kopf=(0.092, 3.030), blatt=(2.610, 3.370))          # Lage des ruhenden Wischers (y, z), linke Seite gespiegelt


def wischer_lage(s, w):
    """Lage des Wischers auf der Seite s bei Ausschlag w (0 = Ruhelage an der Mittelsäule, 1 = außen); die Arme bilden ein Parallelogramm,
    das Blatt bleibt senkrecht. Der Bogen ist so weit abgeflacht, dass das Blatt auf der Scheibe bleibt; die Arme gleichen das in der
    Länge aus. Rückgabe (Kopfpunkt, Rahmen des Blatts, [(Achspunkt, Normale, Armende)])."""
    (y1, z1), (y2, z2), (yk, zk) = WISCH["achse"], WISCH["achse2"], WISCH["kopf"]; L = math.hypot(yk - y1, zk - z1); a = math.atan2(yk - y1, zk - z1) * (1 - 2 * w); y, z = y1 + L * math.sin(a), zk + 0.42 * (z1 + L * math.cos(a) - zk); k, n = bz(z, s * y); ko = k + n * 0.085
    e = bz(WISCH["blatt"][1] + z - zk, s * (y + 0.016))[0] - bz(WISCH["blatt"][0] + z - zk, s * (y + 0.016))[0]; e /= np.linalg.norm(e); n = n - e * (n @ e); n /= np.linalg.norm(n); R = np.column_stack([n, np.cross(e, n), e]); arme = []
    for (ya, za), d in (((y1, z1), -0.016), ((y2, z2), 0.016)): p, m = bz(za, s * ya); arme.append((p, m, ko + R @ np.array([0, s * d * 1.2, d * 0.4])))
    return ko, R, arme


def arm_rahmen(e, n):
    """Achsen eines Wischerarms: x längs, z ungefähr entlang der Scheibennormalen."""
    e = e / np.linalg.norm(e); z = n - e * (n @ e); z /= np.linalg.norm(z); return np.column_stack([e, np.cross(z, e), z])


def baue_wischer(M):
    """Zwei Wischer mit Parallelogramm-Armen. Rückgabe [(Seite, Blattnetz im Rahmen des Kopfpunkts, [Armnetze im Rahmen arm_rahmen])]."""
    out = []; K = M["wischer"]; G = M["gummi"]
    for s in (1, -1):
        mb = MeshBuilder(); ko, R, arme = wischer_lage(s, 0.0); yk, zk = WISCH["kopf"]; an = []
        for p, n, q in arme:
            am = MeshBuilder(); a = p + n * 0.055; add_lathe(am, K, [(0.0, 0.064), (0.014, 0.064), (0.022, 0.056), (0.024, 0.026), (0.030, 0.022), (0.030, 0.0)], 18, mat4(frame_from_axis(n), p)); r = q - a; e = r / np.linalg.norm(r); m = a + r * 0.36; tube(am, K, np.array([a, a + r * 0.18, m]), 0.0125, 8); tube(am, K, np.array([m - e * 0.01, q]), 0.0062, 8); am.localize(a, arm_rahmen(e, n)); an.append(am)
        add_box(mb, K, (0.030, 0.085, 0.022), ko, r=0.005, rot=rot_x(-s * 0.35)); zs = np.linspace(*WISCH["blatt"], 9); yb = s * (yk + 0.016); ob = [bz(z, yb, 0.030) for z in zs]; un = [bz(z, yb, 0.0015) for z in zs]; tube(mb, K, np.array([p for p, _ in ob[1:-1]]), 0.0065, 6); tube(mb, K, np.array([ko, bz(zk, yb, 0.034)[0]]), 0.010, 8)
        P = np.array([[u[0] + [0, -0.003, 0], u[0] + [0, 0.003, 0], u[0] + u[1] * 0.017 + [0, 0.005, 0], u[0] + u[1] * 0.017 + [0, -0.005, 0]] for u in un]); n = len(zs); mb.add(P.reshape(-1, 3), [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j) for i in range(n - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(4 * (n - 1) + j for j in range(4))], G, flip_to=(P - P.mean(1, keepdims=True)).reshape(-1, 3))
        mb.localize(ko, R); out.append((s, mb, an))
    return out


def _anzeige(mbs, M, zeilen):
    """LED-Zugzielanzeige im Frontklappenfeld (nur Railpool)."""
    mb, zv = mbs["kasten"], mbs["zugziel"]; g = uz(Polygon([(-0.634, 2.203), (-0.604, 1.975), (0.604, 1.975), (0.634, 2.203)]).buffer(-0.02, join_style=1).buffer(0.02, join_style=1)); region(mb, UT, g, M["siebdruck"], GU, GZ, off=0.0008); region(mb, UT, rand_innen(g, 0.004), M["fuge"], GU, GZ, off=0.0014)
    u = np.linspace(-0.580, 0.580, 21); z = np.array([1.990, 2.170]); U, Z = np.meshgrid(u, z, indexing="ij"); P, N = UT.place(U.ravel(), Z.ravel(), 0.0016), UT.normal(U.ravel(), Z.ravel()); zv.add(P, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(20)], M["zugziel"], normals=N, flip_to=N, uvs=np.stack([(U.ravel() + 0.58) / 1.16, 1 - (1 - (Z.ravel() - 1.99) / 0.18) / zeilen], 1))


def baue_kopf(mbs, M, A):
    """Alles Feste am Bug. A = Ausführung (material193.AUSFUEHRUNG)."""
    mb = mbs["kasten"]; _unterteil(mbs, M, A); _leuchten(mbs, M); _scheibenpartie(mbs, M, A); _dachlicht(mbs, M); _fase(mb, mbs, M); _griffe(mb, M)
    if A["anzeige"]: _anzeige(mbs, M, len(A["zeilen"]))
