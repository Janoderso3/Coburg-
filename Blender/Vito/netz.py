"""Netzwerkzeug für den Vito: Dreiecksnetze mit Normalen und Bildkoordinaten, ganz ohne Blender (numpy + shapely).

Koordinaten wie in den OMSI-Dateien: x nach rechts, y nach vorn, z nach oben, Meter. Außenseiten gegen den Uhrzeigersinn."""
import math
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, GeometryCollection, box as sbox
from shapely.ops import unary_union
from shapely import prepared, constrained_delaunay_triangles
import shapely

A = np.asarray


# ---------------------------------------------------------------- Matrizen
def verschiebe(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def drehe(achse, grad):
    """Drehung um eine Achse ('x','y','z' oder Vektor), Rechte-Hand-Regel, Grad."""
    a = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}.get(achse, achse) if isinstance(achse, str) else achse
    a = A(a, float); a = a / np.linalg.norm(a); w = math.radians(grad); c, s = math.cos(w), math.sin(w); x, y, z = a
    m = np.eye(4)
    m[:3, :3] = [[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                 [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                 [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]]
    return m


def streck(x=1, y=1, z=1):
    return np.diag([x, y, z, 1.0])


def rahmen(o, ex, ey, ez=None):
    """Matrix mit den Spalten ex, ey, ez und dem Ursprung o; ex/ey werden rechtwinklig gemacht."""
    ex = A(ex, float); ex = ex / np.linalg.norm(ex); ey = A(ey, float)
    ez = np.cross(ex, ey) if ez is None else A(ez, float); ez = ez / np.linalg.norm(ez); ey = np.cross(ez, ex)
    m = np.eye(4); m[:3, 0] = ex; m[:3, 1] = ey; m[:3, 2] = ez; m[:3, 3] = o; return m


def um(punkt, m):
    """Matrix m um einen Punkt statt um den Ursprung."""
    return verschiebe(*punkt) @ m @ verschiebe(*(-A(punkt, float)))


def einheit(v):
    v = A(v, float); n = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.where(n < 1e-12, 1, n)


# ---------------------------------------------------------------- Netz
class Netz:
    def __init__(self):
        self._p, self._n, self._u, self._t, self._m = [], [], [], [], []; self.mats = []; self._z = 0

    # -- Aufbau
    def mat(self, name):
        if name not in self.mats: self.mats.append(name)
        return self.mats.index(name)

    def dazu(self, P, T, mat, N=None, U=None, winkel=35.0):
        """Punkte P (n,3), Dreiecke T (m,3). Ohne N werden die Normalen mit Knickwinkel berechnet. Gibt sich selbst zurück."""
        P = A(P, float).reshape(-1, 3); T = A(T, int).reshape(-1, 3)
        if len(T) == 0: return self
        U = np.zeros((len(P), 2)) if U is None else A(U, float).reshape(-1, 2)
        # entartete Dreiecke weg
        f = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); T = T[f > 1e-12]
        if len(T) == 0: return self
        if N is None: P, N, U, T = glaette(P, U, T, winkel)
        self._p.append(P); self._n.append(einheit(A(N, float))); self._u.append(U); self._t.append(T + self._z)
        self._m.append(np.full(len(T), self.mat(mat))); self._z += len(P); return self

    def _zus(self):
        if len(self._p) > 1:
            self._p = [np.concatenate(self._p)]; self._n = [np.concatenate(self._n)]; self._u = [np.concatenate(self._u)]
            self._t = [np.concatenate(self._t)]; self._m = [np.concatenate(self._m)]
        if not self._p:
            return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 3), int), np.zeros(0, int)
        return self._p[0], self._n[0], self._u[0], self._t[0], self._m[0]

    P = property(lambda s: s._zus()[0]); N = property(lambda s: s._zus()[1]); U = property(lambda s: s._zus()[2])
    T = property(lambda s: s._zus()[3]); M = property(lambda s: s._zus()[4])

    def __len__(self): return sum(len(t) for t in self._t)

    def setze(self, P=None, N=None, U=None, T=None, M=None):
        p, n, u, t, m = self._zus()
        self._p = [p if P is None else A(P, float)]; self._n = [n if N is None else A(N, float)]; self._u = [u if U is None else A(U, float)]
        self._t = [t if T is None else A(T, int)]; self._m = [m if M is None else A(M, int)]; self._z = len(self._p[0]); return self

    def __iadd__(self, o): return self.anhang(o)

    def anhang(self, o, mx=None, mat=None):
        """Anderes Netz (optional verschoben/gedreht, optional alles in einem Material) anhängen."""
        P, N, U, T, M = o._zus()
        if len(T) == 0: return self
        if mx is not None:
            r = mx[:3, :3]; P = P @ r.T + mx[:3, 3]; N = einheit(N @ np.linalg.inv(r))
            if np.linalg.det(r) < 0: T = T[:, [0, 2, 1]]
        k = np.array([self.mat(mat or a) for a in o.mats], int)
        self._p.append(P); self._n.append(N); self._u.append(U); self._t.append(T + self._z); self._m.append(k[M]); self._z += len(P); return self

    def kopie(self, mx=None, mat=None):
        return Netz().anhang(self, mx, mat)

    def gespiegelt(self):
        """An der Längsmitte gespiegelt (links/rechts)."""
        return self.kopie(streck(-1, 1, 1))

    def umgedreht(self):
        """Rückseite: Dreiecke und Normalen gewendet."""
        n = Netz(); P, N, U, T, M = self._zus()
        n.mats = list(self.mats); n._p, n._n, n._u, n._t, n._m, n._z = [P.copy()], [-N], [U.copy()], [T[:, [0, 2, 1]]], [M.copy()], len(P); return n

    def nur(self, *mats):
        P, N, U, T, M = self._zus(); w = np.isin(M, [self.mats.index(m) for m in mats if m in self.mats]); return self.auswahl(w)

    def ohne(self, *mats):
        P, N, U, T, M = self._zus(); w = ~np.isin(M, [self.mats.index(m) for m in mats if m in self.mats]); return self.auswahl(w)

    def auswahl(self, w):
        P, N, U, T, M = self._zus(); n = Netz(); T = T[w]; M = M[w]
        if len(T) == 0: return n
        k, inv = np.unique(T, return_inverse=True); n.mats = list(self.mats)
        n._p, n._n, n._u, n._t, n._m, n._z = [P[k]], [N[k]], [U[k]], [inv.reshape(-1, 3)], [M], len(k); return n

    def umbenannt(self, **k):
        n = self.kopie(); n.mats = [k.get(m, m) for m in n.mats]; return n

    def uv(self, f, mats=None):
        """Bildkoordinaten neu setzen: f(P,N) -> (n,2). Punkte, die zu mehreren Materialien gehören, bleiben gemeinsam."""
        P, N, U, T, M = self._zus()
        if len(T) == 0: return self
        if mats is None: self._u = [A(f(P, N), float)]; return self
        w = np.unique(T[np.isin(M, [self.mats.index(m) for m in mats if m in self.mats])])
        if len(w): U = U.copy(); U[w] = f(P[w], N[w]); self._u = [U]
        return self

    def kasten_uv(self, masstab, mats=None):
        """Bildkoordinaten per Würfelprojektion: masstab = Meter je Bildkachel. Jedes Dreieck bekommt eine Hauptrichtung."""
        P, N, U, T, M = self._zus()
        if len(T) == 0: return self
        w = np.ones(len(T), bool) if mats is None else np.isin(M, [self.mats.index(m) for m in mats if m in self.mats])
        g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); r = np.abs(g).argmax(1); r = np.where(w, r, 3)
        nP, nN, nU, nT, nM = [], [], [], [], []; z = 0
        for a in range(4):
            s = r == a
            if not s.any(): continue
            k, inv = np.unique(T[s], return_inverse=True); p = P[k]
            u = U[k] if a == 3 else {0: np.c_[p[:, 1], p[:, 2]], 1: np.c_[p[:, 0], p[:, 2]], 2: np.c_[p[:, 0], p[:, 1]]}[a] / masstab
            nP.append(p); nN.append(N[k]); nU.append(u); nT.append(inv.reshape(-1, 3) + z); nM.append(M[s]); z += len(k)
        self._p, self._n, self._u, self._t, self._m, self._z = [np.concatenate(nP)], [np.concatenate(nN)], [np.concatenate(nU)], [np.concatenate(nT)], [np.concatenate(nM)], z
        return self

    def kasten(self):
        P = self.P; return P.min(0), P.max(0)

    # -- Grundkörper
    def quader(self, mat, groesse, mitte, r=0.0, mx=None, seg=2):
        P, T, N = quader(groesse, r, seg); P = P + A(mitte, float); n = Netz().dazu(P, T, mat, N)
        return self.anhang(n, mx)

    def quader_mm(self, mat, lo, hi, r=0.0, mx=None, seg=2):
        lo, hi = A(lo, float), A(hi, float); return self.quader(mat, hi - lo, (lo + hi) / 2, r, mx, seg)

    def zylinder(self, mat, p0, p1, r0, r1=None, n=16, deckel=True, fase=0.0, mx=None, mat_deckel=None):
        """Zylinder/Kegel von p0 nach p1; fase = kleine Kantenbrechung."""
        r1 = r0 if r1 is None else r1; p0, p1 = A(p0, float), A(p1, float); L = np.linalg.norm(p1 - p0)
        pr = []
        if deckel: pr += [(0, 0)]
        pr += [(r0 - fase, 0), (r0, fase), (r1, L - fase), (r1 - fase, L)] if fase else [(r0, 0), (r1, L)]
        if deckel: pr += [(0, L)]
        return self.dreh(mat, pr, p0, p1 - p0, n, mx=mx)

    def dreh(self, mat, profil, ort=(0, 0, 0), achse=(0, 0, 1), n=24, a0=0.0, a1=360.0, winkel=30.0, mx=None, uv=False, wende=False):
        """Drehkörper: profil [(r, h)…] um die Achse; Profil von unten nach oben mit der Außenseite rechts."""
        pr = A(profil, float); voll = abs(a1 - a0 - 360) < 1e-6; k = n if voll else n + 1
        w = np.radians(a0 + (a1 - a0) * np.arange(k) / n); m = basis(achse); m[:3, 3] = ort
        P = np.stack([np.outer(pr[:, 0], np.cos(w)), np.outer(pr[:, 0], np.sin(w)), np.repeat(pr[:, 1:2], k, 1)], -1)
        T = gitter_t(len(pr), k, ring_v=voll); T = T if wende else T[:, [0, 2, 1]]; P = P.reshape(-1, 3); U = None
        if uv: rm = max(pr[:, 0].max(), 1e-9); U = .5 + .5 * P[:, :2] / rm
        P = P @ m[:3, :3].T + m[:3, 3]; q = Netz().dazu(P, T, mat, U=U, winkel=winkel); return self.anhang(q, mx)

    def rohr(self, mat, weg, r, n=10, deckel=True, mx=None):
        """Rundes Rohr entlang eines Weges (Liste von Punkten); r fest oder je Punkt."""
        W = A(weg, float); r = np.broadcast_to(r, len(W)); w = 2 * np.pi * np.arange(n) / n
        F = begleiter(W); P = W[:, None] + r[:, None, None] * (np.cos(w)[None, :, None] * F[:, None, 0] + np.sin(w)[None, :, None] * F[:, None, 1])
        T = gitter_t(len(W), n, ring_v=True)[:, [0, 2, 1]]; P = P.reshape(-1, 3)
        N = einheit((P.reshape(len(W), n, 3) - W[:, None]).reshape(-1, 3)); q = Netz().dazu(P, T, mat, N)
        if deckel:
            for e, s in ((0, -1), (len(W) - 1, 1)):
                c = P.reshape(len(W), n, 3)[e]; t = [(0, i + 1, i) if s < 0 else (0, i, i + 1) for i in range(1, n - 1)]
                q.dazu(c, t, mat, np.tile(s * F[e, 2], (n, 1)))
        return self.anhang(q, mx)

    def zug(self, mat, profil, weg, oben=(0, 0, 1), zu=True, deckel=True, winkel=35.0, mx=None, skala=None, dreh=None):
        """Profil [(a, b)…] entlang eines Weges ziehen. a = seitlich (rechts vom Weg), b = nach oben. zu = geschlossenes Profil."""
        W = A(weg, float); pr = A(profil, float); k = len(pr); F = begleiter(W, oben); s = np.ones(len(W)) if skala is None else A(skala, float)
        dr = np.zeros(len(W)) if dreh is None else np.radians(dreh)
        a = pr[None, :, 0] * np.cos(dr)[:, None] - pr[None, :, 1] * np.sin(dr)[:, None]; b = pr[None, :, 0] * np.sin(dr)[:, None] + pr[None, :, 1] * np.cos(dr)[:, None]
        P = W[:, None] + s[:, None, None] * (a[..., None] * F[:, None, 0] + b[..., None] * F[:, None, 1])
        fl = np.sum(pr[:, 0] * np.roll(pr[:, 1], -1) - np.roll(pr[:, 0], -1) * pr[:, 1]) if zu else 1
        T = gitter_t(len(W), k, ring_v=zu); T = T if fl > 0 else T[:, [0, 2, 1]]
        q = Netz(); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]; pu = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))]
        U = np.stack(np.broadcast_arrays(pu[None, :], L[:, None]), -1).reshape(-1, 2)
        Pf, Tf = P.reshape(-1, 3), T
        if deckel and zu:
            t2 = dreiecke(Polygon(pr))
            Q, T2 = t2; idx = np.array([np.argmin(((pr - q_) ** 2).sum(1)) for q_ in Q]); T2 = idx[T2]
            o0 = T2; o1 = T2[:, [0, 2, 1]] + (len(W) - 1) * k; Tf = np.concatenate([Tf, o0, o1])
        q.dazu(Pf, Tf, mat, U=U, winkel=winkel); return self.anhang(q, mx)

    def flaeche(self, mat, P, uv=None, wende=False, ring_u=False, ring_v=False, winkel=None, N=None, nach=None):
        """Gitterfläche P (nu,nv,3) als Dreiecke; Normalen aus Nachbarn (glatt) oder mit Knickwinkel.
        nach = Richtung, in die die Vorderseite zeigen soll ('aus' = weg von der Mitte); ersetzt wende."""
        P = A(P, float); nu, nv = P.shape[:2]; T = gitter_t(nu, nv, ring_u, ring_v)
        if nach is not None:
            q = P.reshape(-1, 3); g = np.cross(q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]]); d = q[T].mean(1) - q.mean(0) if isinstance(nach, str) else A(nach, float); wende = (g * d).sum() < 0
        T = T[:, [0, 2, 1]] if wende else T
        U = None if uv is None else A(uv, float).reshape(-1, 2)
        return self.dazu(P.reshape(-1, 3), T, mat, None if N is None else A(N).reshape(-1, 3), U, winkel=80 if winkel is None else winkel)

    def platte(self, mat, form, hoehe=0.0, mx=None, uv=None):
        """Ebene Form (shapely, x/y) in der Ebene z = hoehe, Vorderseite nach +z."""
        for f in polys(form):
            Q, T = dreiecke(f); P = np.c_[Q, np.full(len(Q), hoehe)]; n = np.tile([0., 0, 1], (len(Q), 1))
            self.anhang(Netz().dazu(P, T, mat, n, uv(Q) if uv else None), mx)
        return self

    def prisma(self, mat, form, h0, h1, fase=0.0, mx=None, mat_seite=None, unten=True, uv=None, winkel=30.0, stufen=2):
        """Form (x/y) von z=h0 bis z=h1, oben mit runder Kantenbrechung fase. Vorderseite nach +z."""
        for f in polys(form):
            q = Netz(); f = shapely.geometry.polygon.orient(f, 1.0)
            if fase > 0:
                ob = f.buffer(-fase, join_style=1, quad_segs=4)
                hs = []
                for i in range(stufen + 1):
                    w = math.pi / 2 * i / stufen; hs.append((f if i == 0 else f.buffer(-fase * (1 - math.cos(w)) - 1e-9, join_style=1, quad_segs=4), h1 - fase + fase * math.sin(w)))
                ringe = [(f, h0)] + hs
            else: ringe = [(f, h0), (f, h1)]; ob = f
            for (fa, ha), (fb, hb) in zip(ringe[:-1], ringe[1:]):
                if fa is fb or fa.equals(fb):
                    for ra in [fa.exterior] + list(fa.interiors):
                        c = A(ra.coords)[:, :2]; k = len(c); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
                        P = np.r_[np.c_[c, np.full(k, ha)], np.c_[c, np.full(k, hb)]]; T = [(i, i + 1, k + i + 1) for i in range(k - 1)] + [(i, k + i + 1, k + i) for i in range(k - 1)]
                        q.dazu(P, T, mat_seite or mat, U=np.r_[np.c_[L, np.zeros(k)], np.c_[L, np.full(k, hb - ha)]], winkel=winkel)
                else: bandring(q, mat, fa, ha, fb, hb)
            if not ob.is_empty: q.platte(mat, ob, h1, uv=uv)
            if unten:
                n = Netz().platte(mat_seite or mat, f, h0).umgedreht(); q.anhang(n)
            if fase > 0: q = neu_glatt(q, 48, True)
            self.anhang(q, mx)
        return self


def bandring(q, mat, fa, ha, fb, hb):
    """Band zwischen zwei ineinander liegenden Formen auf verschiedenen Höhen (für runde Kanten)."""
    for ring in polys(fa.difference(fb.buffer(-1e-9)) if not fb.is_empty else fa):
        Q, T = dreiecke(ring)
        if fb.is_empty: h = np.full(len(Q), hb)
        else:
            d = shapely.distance(shapely.points(Q), fb.boundary); h = np.where(d < 1e-7, hb, ha)
        q.dazu(np.c_[Q, h], T, mat)


# ---------------------------------------------------------------- Hilfen
def basis(achse):
    """Rechtwinkliger Rahmen, dessen dritte Achse in die gegebene Richtung zeigt."""
    z = einheit(achse); h = A([1., 0, 0]) if abs(z[0]) < .9 else A([0., 1, 0]); x = einheit(h - z * h.dot(z)); y = np.cross(z, x)
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, z; return m


def gitter_t(nu, nv, ring_u=False, ring_v=False):
    """Dreiecke eines nu×nv-Gitters (Zeile u, Spalte v)."""
    i = np.arange(nu if ring_u else nu - 1); j = np.arange(nv if ring_v else nv - 1); I, J = np.meshgrid(i, j, indexing='ij'); I, J = I.ravel(), J.ravel()
    a = I * nv + J; b = ((I + 1) % nu) * nv + J; c = ((I + 1) % nu) * nv + (J + 1) % nv; d = I * nv + (J + 1) % nv
    return np.concatenate([np.stack([a, b, c], -1), np.stack([a, c, d], -1)])


def begleiter(W, oben=None):
    """Begleitender Rahmen entlang eines Weges: [k][0]=seitlich rechts, [k][1]=oben, [k][2]=Richtung."""
    W = A(W, float); d = np.zeros_like(W); e = einheit(np.diff(W, axis=0)); d[0], d[-1] = e[0], e[-1]; d[1:-1] = einheit(e[:-1] + e[1:])
    if np.linalg.norm(W[0] - W[-1]) < 1e-9: d[0] = d[-1] = einheit(e[0] + e[-1])
    F = np.zeros((len(W), 3, 3)); F[:, 2] = d
    if oben is not None:
        o = A(oben, float); o = np.broadcast_to(o, W.shape); s = np.cross(d, o); s = einheit(s); F[:, 0] = s; F[:, 1] = np.cross(s, d); return F
    u = basis(d[0])[:3, 0]
    for i in range(len(W)):
        if i:
            v = np.cross(d[i - 1], d[i]); s = np.linalg.norm(v)
            if s > 1e-9:
                w = math.atan2(s, d[i - 1].dot(d[i])); u = drehe(tuple(v / s), math.degrees(w))[:3, :3] @ u
        u = einheit(u - d[i] * u.dot(d[i])); F[i, 0] = u; F[i, 1] = np.cross(d[i], u)
    return F


def quader(g, r=0.0, seg=2):
    """Quader um den Ursprung, optional mit runden Kanten (Radius r)."""
    g = A(g, float) / 2; r = min(r, g.min() * .999)
    if r <= 0:
        P, T, N = [], [], []
        for a in range(3):
            for s in (-1, 1):
                b, c = (a + 1) % 3, (a + 2) % 3; k = len(P)
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = np.zeros(3); p[a] = s * g[a]; p[b] = u * g[b]; p[c] = v * g[c]; P.append(p); n = np.zeros(3); n[a] = s; N.append(n)
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)] if s > 0 else [(k, k + 2, k + 1), (k, k + 3, k + 2)]
        return A(P), A(T), A(N)
    P, T, N = [], [], []; z = 0
    q = np.tan(np.linspace(0, np.pi / 4, seg + 1))                      # gleichmäßige Aufteilung der Rundung
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        def achse(h): return np.r_[-(h - r) - r * q[::-1], (h - r) + r * q] if h - r > 1e-9 else np.r_[-r * q[::-1], r * q[1:]]
        ub, uc = achse(g[b]), achse(g[c])
        for s in (-1, 1):
            B, C = np.meshgrid(ub, uc, indexing='ij'); p = np.zeros(B.shape + (3,)); p[..., a] = s * g[a]; p[..., b] = B; p[..., c] = C
            kern = np.clip(p, -(g - r), g - r); n = einheit(p - kern); p = kern + r * n; t = gitter_t(len(ub), len(uc)); t = t if s > 0 else t[:, [0, 2, 1]]
            P.append(p.reshape(-1, 3)); N.append(n.reshape(-1, 3)); T.append(t + z); z += p.size // 3
    return np.concatenate(P), np.concatenate(T), np.concatenate(N)


def glaette(P, U, T, winkel=35.0, flaechen=False):
    """Normalen je Dreiecksecke: gemittelt über Nachbarn, deren Fläche weniger als winkel abweicht. Teilt Punkte an Knicken."""
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); fe = einheit(fn)
    schl = np.round(P / 1e-6).astype(np.int64); _, ort = np.unique(schl, axis=0, return_inverse=True); ort = ort.reshape(-1)
    e = [P[T[:, (i + 1) % 3]] - P[T[:, i]] for i in range(3)]; w = np.zeros((len(T), 3))
    for i in range(3):
        a, b = einheit(e[i]), einheit(-e[(i + 2) % 3]); w[:, i] = np.arccos(np.clip((a * b).sum(1), -1, 1))
    ecke = ort[T].ravel(); fl = np.repeat(np.arange(len(T)), 3); gew = w.ravel(); gew = gew * np.repeat(np.linalg.norm(fn, axis=1), 3) if flaechen else gew
    o = np.argsort(ecke, kind='stable'); ek = ecke[o]; start = np.r_[0, np.nonzero(np.diff(ek))[0] + 1, len(ek)]; k = np.diff(start)
    # alle Paare innerhalb eines Punktes
    rep = np.repeat(k, k); erst = np.repeat(np.repeat(start[:-1], k), rep); i1 = np.repeat(np.arange(len(ek)), rep)
    lauf = np.arange(rep.sum()) - np.repeat(np.r_[0, np.cumsum(rep)[:-1]], rep); i2 = erst + lauf
    c1, c2 = o[i1], o[i2]; gut = (fe[fl[c1]] * fe[fl[c2]]).sum(1) > math.cos(math.radians(winkel))
    N = np.zeros((len(ecke), 3)); g = (fe[fl[c2]] * gew[c2][:, None])[gut]
    for a in range(3): N[:, a] = np.bincount(c1[gut], g[:, a], len(ecke))
    N = einheit(N); alt = T.ravel()
    key = np.concatenate([alt[:, None], np.round(N * 2000).astype(np.int64)], 1); _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return P[alt[idx]], N[idx], U[alt[idx]], inv.reshape(-1, 3)


def neu_glatt(n, winkel=35.0, flaechen=False):
    """Normalen eines ganzen Netzes neu berechnen (Materialien bleiben). flaechen: große Flächen bestimmen die Richtung (bleiben eben)."""
    P, N, U, T, M = n._zus(); q = Netz(); q.mats = list(n.mats)
    if len(T) == 0: return q
    P2, N2, U2, T2 = glaette(P, U, T, winkel, flaechen); q._p, q._n, q._u, q._t, q._m, q._z = [P2], [N2], [U2], [T2], [M.copy()], len(P2); return q


def polys(g):
    """Alle Polygone einer shapely-Form."""
    if g is None or g.is_empty: return []
    if isinstance(g, Polygon): return [g] if g.area > 1e-12 else []
    if hasattr(g, 'geoms'): return [p for q in g.geoms for p in polys(q)]
    return []


def dreiecke(f):
    """Form in Dreiecke zerlegen (Delaunay mit Zwangskanten). Punkte (n,2), Dreiecke gegen den Uhrzeigersinn."""
    pts, tri, ind = [], [], {}
    for d in constrained_delaunay_triangles(f).geoms:
        c = A(d.exterior.coords)[:3, :2]
        if (c[1][0] - c[0][0]) * (c[2][1] - c[0][1]) - (c[1][1] - c[0][1]) * (c[2][0] - c[0][0]) < 0: c = c[::-1]
        t = []
        for p in c:
            k = (round(p[0], 9), round(p[1], 9))
            if k not in ind: ind[k] = len(pts); pts.append(p)
            t.append(ind[k])
        tri.append(t)
    return A(pts, float).reshape(-1, 2), A(tri, int).reshape(-1, 3)


def rrecht(x0, y0, x1, y1, r=0.0, n=6):
    """Rechteck mit runden Ecken."""
    x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); r = min(r, (x1 - x0) / 2 * .999, (y1 - y0) / 2 * .999)
    if r <= 0: return sbox(x0, y0, x1, y1)
    return sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=n)


def kreis(x, y, r, n=32):
    w = 2 * np.pi * np.arange(n) / n; return Polygon(np.c_[x + r * np.cos(w), y + r * np.sin(w)])


def rund(pts, r, n=6):
    """Vieleck mit gerundeten Ecken: r fest oder je Ecke. Gibt Punktliste zurück."""
    p = A(pts, float); k = len(p); r = np.broadcast_to(r, k); aus = []
    for i in range(k):
        a, b, c = p[i - 1], p[i], p[(i + 1) % k]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv
        w = math.acos(np.clip(u.dot(v), -1, 1)); ri = r[i]
        if ri <= 0 or w > math.pi - .02: aus.append(b); continue
        d = min(ri / math.tan(w / 2), lu * .499, lv * .499); ri = d * math.tan(w / 2); m = b + einheit(u + v) * ri / math.sin(w / 2)
        s, e = b + u * d - m, b + v * d - m; ws = math.atan2(s[1], s[0]); we = math.atan2(e[1], e[0]); dw = (we - ws + math.pi) % (2 * math.pi) - math.pi
        for t in np.linspace(0, 1, n + 1): aus.append(m + ri * A([math.cos(ws + dw * t), math.sin(ws + dw * t)]))
    return A(aus)


def rundeck(pts, r, n=6): return Polygon(rund(pts, r, n))


def rundweg(pts, r, n=6):
    """Offener Weg im Raum mit gerundeten Ecken."""
    p = [A(q, float) for q in pts]; aus = [p[0]]; r = np.broadcast_to(r, len(p))
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1], p[i], p[i + 1]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; w = math.acos(np.clip(u.dot(v), -1, 1))
        if w > math.pi - .02 or r[i] <= 0: aus.append(b); continue
        d = min(r[i] / math.tan(w / 2), lu * .499, lv * .499); ri = d * math.tan(w / 2); m = b + einheit(u + v) * ri / math.sin(w / 2); s = b + u * d - m; e = b + v * d - m
        g = math.acos(np.clip(einheit(s).dot(einheit(e)), -1, 1))
        for t in np.linspace(0, 1, n + 1): aus.append(m + (math.sin((1 - t) * g) * s + math.sin(t * g) * e) / math.sin(g))
    return A(aus + [p[-1]])


def kurve(pts, n=8, zu=False):
    """Glatte Kurve (Catmull-Rom, zentripetal) durch die Punkte; n Teile je Abschnitt. Geht in 2D und 3D."""
    p = A(pts, float); k = len(p)
    if zu: p = np.concatenate([p[-1:], p, p[:2]])
    else: p = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    aus = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]; t0 = 0; t1 = t0 + max(np.linalg.norm(b - a), 1e-9) ** .5; t2 = t1 + max(np.linalg.norm(c - b), 1e-9) ** .5; t3 = t2 + max(np.linalg.norm(d - c), 1e-9) ** .5
        t = np.linspace(t1, t2, n + 1)[:-1, None]; A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b; A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c; A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; aus.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    aus = np.concatenate(aus); return aus if zu else np.concatenate([aus, p[-2:-1]])


def spline1(x, y):
    """Glatte, nicht überschwingende Kurve y(x) (PCHIP). x aufsteigend oder absteigend. y darf mehrere Spalten haben."""
    x = A(x, float); y = A(y, float); o = np.argsort(x); x, y = x[o], y[o]; eins = y.ndim == 1; y = y[:, None] if eins else y
    h = np.diff(x); d = np.diff(y, axis=0) / h[:, None]; m = np.zeros_like(y)
    if len(x) == 2: m[:] = d[0]
    else:
        w1 = (2 * h[1:] + h[:-1])[:, None]; w2 = (h[1:] + 2 * h[:-1])[:, None]; gl = d[:-1] * d[1:] > 0
        with np.errstate(divide='ignore', invalid='ignore'): m[1:-1] = np.where(gl, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
        def rand(h0, h1, d0, d1):
            v = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1); v = np.where(np.sign(v) != np.sign(d0), 0, v); return np.where((np.sign(d0) != np.sign(d1)) & (abs(v) > 3 * abs(d0)), 3 * d0, v)
        m[0] = rand(h[0], h[1], d[0], d[1]); m[-1] = rand(h[-1], h[-2], d[-1], d[-2])
    def f(q):
        q = A(q, float); s = q.shape; qq = q.ravel(); i = np.clip(np.searchsorted(x, qq, 'right') - 1, 0, len(x) - 2); t = np.clip((qq - x[i]) / h[i], 0, 1)[:, None]; H = h[i][:, None]
        v = (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * H * m[i] + (-2 * t ** 3 + 3 * t ** 2) * y[i + 1] + (t ** 3 - t ** 2) * H * m[i + 1]
        return v[:, 0].reshape(s) if eins else v.reshape(s + (y.shape[1],))
    return f


def kubisch(x, Y):
    """Natürlicher kubischer Spline durch die Stützstellen (für glatte Flächen). Y (n, …)."""
    x = A(x, float); Y = A(Y, float); n = len(x); form = Y.shape[1:]; Y = Y.reshape(n, -1); h = np.diff(x)
    if n == 2: M = np.zeros_like(Y)
    else:
        S = np.zeros((n, n)); b = np.zeros_like(Y); S[0, 0] = S[-1, -1] = 1
        for i in range(1, n - 1): S[i, i - 1], S[i, i], S[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
        M = np.linalg.solve(S, b)
    def f(q):
        q = A(q, float); s = q.shape; q = q.ravel(); i = np.clip(np.searchsorted(x, q, 'right') - 1, 0, n - 2); a = ((x[i + 1] - q) / h[i])[:, None]; b = 1 - a; H = h[i][:, None]
        v = a * Y[i] + b * Y[i + 1] + ((a ** 3 - a) * M[i] + (b ** 3 - b) * M[i + 1]) * H * H / 6; return v.reshape(s + form)
    return f


def netzflaeche(K, nu, nv, u=None, v=None, knick_u=(), knick_v=(), spiegel=False):
    """Glatte Fläche durch ein Netz von Stützpunkten K[i][j] (3D). nu/nv Teilungen (Zahl je Abschnitt oder Parameterliste).
    knick_u/knick_v: Indizes, an denen die Fläche einen Knick haben darf. spiegel: Spalte j=0 liegt auf der Längsmitte (x=0) und wird glatt gespiegelt fortgesetzt."""
    K = A(K, float); n, m = K.shape[:2]
    def param(D):
        d = np.linalg.norm(np.diff(K, axis=D), axis=2).mean(1 - D); return np.r_[0, np.cumsum(np.maximum(d, 1e-6))]
    u = param(0) if u is None else A(u, float); v = param(1) if v is None else A(v, float)
    def teile(p, k): return np.concatenate([np.linspace(p[i], p[i + 1], k + 1)[:-1] for i in range(len(p) - 1)] + [p[-1:]]) if np.isscalar(k) else A(k, float)
    U, V = teile(u, nu), teile(v, nv)
    def entlang(p, Y, q, knick):
        gr = [0] + sorted(knick) + [len(p) - 1]; aus = np.zeros((len(q),) + Y.shape[1:])
        for a, b in zip(gr[:-1], gr[1:]):
            w = (q >= p[a] - 1e-12) & (q <= p[b] + 1e-12); aus[w] = kubisch(p[a:b + 1], Y[a:b + 1])(q[w])
        return aus
    if spiegel:
        Ks = np.concatenate([K[:, :0:-1] * [-1, 1, 1], K], 1); vs = np.r_[-v[:0:-1], v]; kn = sorted([m - 1 - k for k in knick_v] + [m - 1 + k for k in knick_v])
        Z = entlang(vs, Ks.transpose(1, 0, 2), V, kn).transpose(1, 0, 2)
    else: Z = entlang(v, K.transpose(1, 0, 2), V, knick_v).transpose(1, 0, 2)
    return entlang(u, Z, U, knick_u), U, V


# ---------------------------------------------------------------- Schneiden
def schneide(n, form, Q, nur=None):
    """Netz an einer 2D-Form teilen. Q: (k,2) Koordinaten je Punkt (z. B. Seitenansicht) oder Funktion P->Q.
    Gibt (innen, aussen, Q_innen, Q_aussen). Neue Punkte liegen auf den alten Dreiecken, Normalen werden mitgenommen."""
    P, N, U, T, M = n._zus(); Q = A(Q(P), float) if callable(Q) else A(Q, float)
    if len(T) == 0: return Netz(), Netz(), np.zeros((0, 2)), np.zeros((0, 2))
    g = prepared.prep(form); rand = form.boundary; tq = Q[T]; lo, hi = tq.min(1), tq.max(1)
    tr = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1]))
    teile = [LineString([a, b]) for l in (rand.geoms if hasattr(rand, 'geoms') else [rand]) for a, b in zip(l.coords[:-1], l.coords[1:])]
    treff = np.unique(tr.query(teile, predicate='intersects')[1]) if teile else np.zeros(0, int); kant = np.zeros(len(T), bool); kant[treff] = True
    c = tq.mean(1); drin = shapely.contains_xy(form, c[:, 0], c[:, 1])
    if nur is not None: kant &= nur; drin &= nur
    netze = []
    fl = (tq[:, 1, 0] - tq[:, 0, 0]) * (tq[:, 2, 1] - tq[:, 0, 1]) - (tq[:, 1, 1] - tq[:, 0, 1]) * (tq[:, 2, 0] - tq[:, 0, 0])
    kant &= np.abs(fl) > 1e-14
    neu = ([], [], [], [], [], []), ([], [], [], [], [], []); z = [0, 0]
    for i in np.nonzero(kant)[0]:
        d = tq[i]; t = Polygon(d); s = 1 if fl[i] > 0 else -1; inn = t.intersection(form); aus = t.difference(form)
        for seite, teil in ((0, inn), (1, aus)):
            for p in polys(teil):
                if p.area < 1e-11: continue
                q, tt = dreiecke(p)
                if len(tt) == 0: continue
                # baryzentrisch
                b1 = ((q[:, 0] - d[0, 0]) * (d[2, 1] - d[0, 1]) - (q[:, 1] - d[0, 1]) * (d[2, 0] - d[0, 0])) / fl[i]
                b2 = ((d[1, 0] - d[0, 0]) * (q[:, 1] - d[0, 1]) - (d[1, 1] - d[0, 1]) * (q[:, 0] - d[0, 0])) / fl[i]; B = np.c_[1 - b1 - b2, b1, b2]
                L = neu[seite]; L[0].append(B @ P[T[i]]); L[1].append(B @ N[T[i]]); L[2].append(B @ U[T[i]]); L[3].append((tt if s > 0 else tt[:, [0, 2, 1]]) + z[seite]); L[4].append(np.full(len(tt), M[i])); L[5].append(q); z[seite] += len(q)
    aus = []
    for seite, w in ((0, drin & ~kant), (1, ~drin & ~kant)):
        k, inv = np.unique(T[w], return_inverse=True); L = neu[seite]; b = len(k)
        p = np.concatenate([P[k]] + L[0]); nn = np.concatenate([N[k]] + L[1]); u = np.concatenate([U[k]] + L[2]); q = np.concatenate([Q[k]] + L[5])
        t = np.concatenate([inv.reshape(-1, 3)] + [x + b for x in L[3]]).astype(int); m = np.concatenate([M[w]] + L[4]).astype(int)
        r = Netz(); r.mats = list(n.mats)
        if len(t):
            r._p, r._n, r._u, r._t, r._m, r._z = [p], [einheit(nn)], [u], [t], [m], len(p); r, q = verschweisse(r, q)
        aus.append((r, q))
    return aus[0][0], aus[1][0], aus[0][1], aus[1][1]


def verschweisse(n, Q=None, tol=2e-5):
    """Punkte mit gleicher Lage, Normale und Bildkoordinate zusammenlegen."""
    P, N, U, T, M = n._zus()
    if len(P) == 0: return (n, Q) if Q is not None else n
    k = np.concatenate([np.round(P / tol), np.round(N * 200), np.round(U * 1e4)], 1).astype(np.int64); _, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    T = inv[T]; gut = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, M = T[gut], M[gut]; b, inv2 = np.unique(T, return_inverse=True); i = i[b]
    r = Netz(); r.mats = list(n.mats); r._p, r._n, r._u, r._t, r._m, r._z = [P[i]], [N[i]], [U[i]], [inv2.reshape(-1, 3)], [M], len(i)
    return (r, Q[i]) if Q is not None else r


def raender(n, tol=2e-5):
    """Offene Ränder als Ketten von Punktnummern (Netz liegt links der Kette)."""
    P, N, U, T, M = n._zus(); k = np.round(P / tol).astype(np.int64); _, erst, ort = np.unique(k, axis=0, return_index=True, return_inverse=True); ort = ort.reshape(-1); t = ort[T]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); src = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); G = int(ort.max()) + 1
    vor = e[:, 0] * G + e[:, 1]; rueck = e[:, 1] * G + e[:, 0]; off = ~np.isin(vor, rueck) & (e[:, 0] != e[:, 1])
    nach = {}
    for (a, b), (sa, sb) in zip(e[off], src[off]): nach.setdefault(a, []).append((b, sa, sb))
    ketten = []
    while nach:
        a = next(iter(nach)); kette = []; st = a
        while a in nach:
            b, sa, sb = nach[a].pop()
            if not nach[a]: del nach[a]
            kette.append(sa); a = b
            if a == st: break
        ketten.append((kette + ([kette[0]] if a == st else [sb]), a == st))
    return ketten


def kante(n, tiefe=.012, rund_=.0015, mat=None, wo=None, richtung=None, tief=None):
    """Den offenen Rand eines Blechs nach innen umlegen (Blechdicke, sichtbar in Fugen und Fensterausschnitten).
    wo(P)->bool wählt Randpunkte; richtung: fester Vektor statt der negativen Normalen; tief: eigener Stoff hinter der Rundung (dunkle Fuge)."""
    aus = Netz(); P, N = n.P, n.N
    if len(P) == 0: return aus
    M = {}; T = n.T
    for i, m in zip(T.ravel(), np.repeat(n.M, 3)): M[i] = m
    for k, zu in raender(n):
        k = A(k); p, nn = P[k], N[k]
        if zu:
            ta = einheit(np.roll(p[:-1], -1, 0) - np.roll(p[:-1], 1, 0)); ta = np.r_[ta, ta[:1]]
        else: ta = np.gradient(p, axis=0); ta = einheit(ta)
        q = einheit(np.cross(ta, nn))                                    # zeigt aus dem Blech heraus
        innen = -nn if richtung is None else np.broadcast_to(einheit(richtung), p.shape)
        r = rund_; ringe = [p, p + q * r * .3 + innen * r * .3, p + q * r * .5 + innen * r * 1.2, p + q * r * .5 + innen * tiefe]; nor = [nn, einheit(nn + q), q, q]
        if r <= 0: ringe = [p, p + innen * tiefe]; nor = [q, q]
        g = np.ones(len(p) - 1, bool)
        if wo is not None: w = A(wo(p)); g = w[:-1] & w[1:]
        if not g.any(): continue
        m = mat or n.mats[M[k[0]]]; kk = len(p); R = len(ringe); PP = np.concatenate(ringe); NN = np.concatenate(nor); teil = lambda a: [t for i in np.nonzero(g)[0] for x, y in [(a * kk + i, a * kk + i + 1)] for t in ((x, x + kk, y + kk), (x, y + kk, y))]
        if tief and R > 2: aus.dazu(PP[:-kk], sum((teil(a) for a in range(R - 2)), []), m, NN[:-kk]); T2 = A(teil(R - 2)) - (R - 2) * kk; aus.dazu(PP[-2 * kk:], T2, tief, NN[-2 * kk:])
        else: aus.dazu(PP, sum((teil(a) for a in range(R - 1)), []), m, NN)
    return aus


def strahl(f, O, D, r0=0.0, r1=3.0, n=60, fein=30):
    """Erster Nulldurchgang von f(P)>0 entlang O + r D (vektorisiert): grobe Suche, dann Halbierung."""
    O, D = np.broadcast_arrays(A(O, float), A(D, float)); form = O.shape[:-1]; O, D = O.reshape(-1, 3), D.reshape(-1, 3); r = np.linspace(r0, r1, n); lo = np.full(len(O), r0); hi = np.full(len(O), r1); fest = np.zeros(len(O), bool)
    for a, b in zip(r[:-1], r[1:]):
        w = ~fest
        if not w.any(): break
        v = f(O[w] + b * D[w]) > 0; i = np.nonzero(w)[0][v]; lo[i], hi[i] = a, b; fest[i] = True
    for _ in range(fein): m = (lo + hi) / 2; v = f(O + m[:, None] * D) > 0; hi = np.where(v, m, hi); lo = np.where(v, lo, m)
    return (O + ((lo + hi) / 2)[:, None] * D).reshape(form + (3,)), fest.reshape(form)


def gradient(f, P, h=1e-3):
    P = A(P, float); g = np.zeros_like(P)
    for a in range(3): d = np.zeros(3); d[a] = h; g[..., a] = f(P + d) - f(P - d)
    return einheit(g)


def richtung(n):
    """Anteil der Dreiecke, deren Umlaufsinn zu den Normalen passt (muss 1 sein)."""
    P, N, U, T, M = n._zus()
    if len(T) == 0: return 1.0
    g = einheit(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); return float(((g * N[T].mean(1)).sum(1) > 0).mean())


# ---------------------------------------------------------------- gleichmäßig vernetzte Platten
def ringpunkte(form, d):
    """Rand einer Form (nur außen) in gleichmäßigen Schritten d; Ecken bleiben erhalten. Gegen den Uhrzeigersinn, ohne doppelten Endpunkt."""
    c = A(shapely.geometry.polygon.orient(form, 1.0).exterior.coords)[:, :2]; P = []
    for a, b in zip(c[:-1], c[1:]): l = np.linalg.norm(b - a); k = max(1, int(np.ceil(l / d - .2))); P += [a + (b - a) * i / k for i in range(k)] if l > 1e-7 else []
    return A(P)


def fuellung(rand, d):
    """Fläche in einem Ring aus Randpunkten gleichmäßig füllen: (Punkte, Dreiecke); die ersten Punkte sind der Rand."""
    from scipy.spatial import Delaunay
    f = Polygon(rand).buffer(0); x0, y0, x1, y1 = f.bounds; h = d * .866; g = A([(x + d / 2 * (j % 2), y) for j, y in enumerate(np.arange(y0 + h / 2, y1, h)) for x in np.arange(x0, x1, d)]).reshape(-1, 2); g = g[shapely.contains_xy(f.buffer(-d * .55), g[:, 0], g[:, 1])]; P = np.r_[rand, g]; T = Delaunay(P).simplices; c = P[T].mean(1); T = T[shapely.contains_xy(f, c[:, 0], c[:, 1])]; a = P[T]; u, v = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; k = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; T = np.where((k > 0)[:, None], T, T[:, [0, 2, 1]]); return P, T[np.abs(k) > 1e-10]


def kissen(mat, form, h, oben, unten, fase, d=.006, stufen=3):
    """Platte mit runder Kante, deren Höhe der Fläche h(x, y) folgt: oben = Dicke über h, unten = Tiefe darunter. Gleichmäßige Dreiecke, glatte Normalen."""
    p = ringpunkte(form, d); t = einheit(np.roll(p, -1, 0) - np.roll(p, 1, 0)); o = np.c_[t[:, 1], -t[:, 0]]; hoch = lambda q: einheit(np.c_[-(h(q[:, 0] + 1e-4, q[:, 1]) - h(q[:, 0] - 1e-4, q[:, 1])) / 2e-4, -(h(q[:, 0], q[:, 1] + 1e-4) - h(q[:, 0], q[:, 1] - 1e-4)) / 2e-4, np.ones(len(q))]); P, N = [], []
    for w, z in [(0, unten)] + [(w, oben - fase + fase * np.sin(w)) for w in np.linspace(0, np.pi / 2, stufen + 1)]: q = p - o * (fase * (1 - np.cos(w))); P.append(np.c_[q, h(q[:, 0], q[:, 1]) + z]); N.append(einheit(np.c_[o, np.zeros(len(o))] * np.cos(w) + hoch(q) * np.sin(w)))
    n = Netz(); k = len(p); T = np.concatenate([[(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k) for i in range(k)] + [(r * k + i, (r + 1) * k + (i + 1) % k, (r + 1) * k + i) for i in range(k)] for r in range(len(P) - 1)]); n.dazu(np.concatenate(P), T, mat, np.concatenate(N)); q, T = fuellung(P[-1][:, :2], d); return n.dazu(np.c_[q, h(q[:, 0], q[:, 1]) + oben], T, mat, hoch(q))
