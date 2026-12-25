"""Werkzeuge für die prozeduralen Modelle: Netzaufbau mit eigenen Normalen, 2D-Formen (shapely),
Drehkörper, Rohre, Prismen, abgerundete Quader, Bilder und Materialien.

Übernommen aus dem Crossway-Modell (Blender/Crossway/bau.py) und für den Zug erweitert:
Instanzen (gemeinsame Netze), Profilzüge (sweep) und Prismen in beliebigen Ebenen.
Koordinaten in Metern, z nach oben (Blender).
"""
import math
import numpy as np
import bpy
import shapely
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box
from shapely.ops import unary_union
import mapbox_earcut as earcut


# ====================================================================== Formen
def rrect(u0, z0, u1, z1, r, n=8):
    """Rechteck mit runden Ecken."""
    r = min(r, (u1 - u0) / 2 - 1e-4, (z1 - z0) / 2 - 1e-4)
    if r <= 1e-4:
        return box(u0, z0, u1, z1)
    return box(u0 + r, z0 + r, u1 - r, z1 - r).buffer(r, quad_segs=n)


def rrect_c(cu, cz, w, h, r, n=8):
    """Rechteck mit runden Ecken um die Mitte (cu, cz)."""
    return rrect(cu - w / 2, cz - h / 2, cu + w / 2, cz + h / 2, r, n)


def poly(pts):
    return Polygon(pts).buffer(0)


def smooth_poly(pts, r, n=6):
    """Polygon mit abgerundeten Ecken (r)."""
    p = Polygon(pts).buffer(0)
    return p.buffer(-r, quad_segs=n, join_style=1).buffer(r, quad_segs=n, join_style=1)


def as_polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        out = []
        for p in g.geoms:
            out += as_polys(p)
        return out
    return []


def union(*gs):
    return unary_union([g for g in gs if g is not None and not g.is_empty])


# ================================================================ Tessellierung
def tessellate(geom, ulines, zlines):
    """Zerlegt eine (u,z)-Fläche entlang eines Rasters in Dreiecke.
    Rückgabe: uv (N,2), tris (M,3)."""
    polys = as_polys(geom)
    if not polys:
        return np.zeros((0, 2)), np.zeros((0, 3), int)
    g = unary_union(polys)
    minx, miny, maxx, maxy = g.bounds
    ul = np.asarray(ulines, float)
    zl = np.asarray(zlines, float)
    ul = ul[(ul > minx) & (ul < maxx)]
    zl = zl[(zl > miny) & (zl < maxy)]
    ul = np.concatenate([[minx], ul, [maxx]])
    zl = np.concatenate([[miny], zl, [maxy]])
    U0, Z0 = np.meshgrid(ul[:-1], zl[:-1], indexing="ij")
    U1, Z1 = np.meshgrid(ul[1:], zl[1:], indexing="ij")
    cells = shapely.box(U0.ravel(), Z0.ravel(), U1.ravel(), Z1.ravel())
    shapely.prepare(g)
    hit = shapely.intersects(g, cells)
    cells = cells[hit]
    inter = shapely.intersection(cells, g)
    verts = {}
    vlist = []
    tris = []

    def vid(x, y):
        k = (round(x, 6), round(y, 6))
        i = verts.get(k)
        if i is None:
            i = len(vlist)
            verts[k] = i
            vlist.append(k)
        return i

    for geo in inter:
        for p in as_polys(geo):
            if p.area < 1e-10:
                continue
            p = shapely.geometry.polygon.orient(p, 1.0)
            rings = [np.asarray(p.exterior.coords)[:-1]]
            rings += [np.asarray(r.coords)[:-1] for r in p.interiors]
            pts = np.concatenate(rings)
            ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
            idx = earcut.triangulate_float64(pts, ends)
            ids = [vid(x, y) for x, y in pts]
            for a, b, c in np.asarray(idx).reshape(-1, 3):
                tris.append((ids[a], ids[b], ids[c]))
    uv = np.array(vlist, float).reshape(-1, 2)
    return uv, np.array(tris, int).reshape(-1, 3)


def triangulate_2d(geom):
    """Einfache Triangulierung einer 2D-Form ohne Raster. Rückgabe pts (N,2), tris (M,3)."""
    P, T = [], []
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        rings = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in p.interiors]
        pts = np.concatenate(rings)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        idx = np.asarray(earcut.triangulate_float64(pts, ends)).reshape(-1, 3)
        base = sum(len(x) for x in P)
        P.append(pts)
        T.append(idx + base)
    if not P:
        return np.zeros((0, 2)), np.zeros((0, 3), int)
    return np.concatenate(P), np.concatenate(T)


def densify_ring(coords, step):
    out = []
    c = np.asarray(coords)
    for i in range(len(c) - 1):
        a, b = c[i], c[i + 1]
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        for k in range(n):
            out.append(a + (b - a) * k / n)
    return np.array(out)


# ================================================================= Netzaufbau
NAHT = None          # Toleranz in Metern: Haarrisse beim Bauen jedes Netzes schließen (naht.py); None = aus


class MeshBuilder:
    """Sammelt Flächen mit Material und Normalen je Ecke (Loop)."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.fmat = []
        self.lnorm = []      # je Fläche: Liste von Normalen je Ecke
        self.uvs = []        # je Fläche: Liste von UVs je Ecke (optional)
        self.mats = []

    def __len__(self):
        return len(self.faces)

    def mat_index(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, pts, faces, mat, normals=None, uvs=None, flip_to=None):
        """pts (N,3); faces Liste von Index-Tupeln; normals (N,3) je Punkt oder None (flach).
        flip_to: (N,3) Sollrichtung – Flächen werden danach ausgerichtet."""
        base = len(self.verts)
        pts = np.asarray(pts, float)
        if len(pts) == 0:
            return
        self.verts.extend(pts.tolist())
        mi = self.mat_index(mat)
        for f in faces:
            f = list(f)
            if flip_to is not None and len(f) >= 3:
                a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
                fn = np.cross(b - a, c - a)
                if len(f) == 4 and np.linalg.norm(fn) < 1e-14:
                    fn = np.cross(c - a, pts[f[3]] - a)
                want = np.mean([flip_to[i] for i in f], axis=0)
                if np.dot(fn, want) < 0:
                    f = f[::-1]
            self.faces.append([base + i for i in f])
            self.fmat.append(mi)
            if normals is not None:
                self.lnorm.append([normals[i] for i in f])
            else:
                a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
                fn = np.cross(b - a, c - a)
                if len(f) == 4 and np.linalg.norm(fn) < 1e-14:
                    fn = np.cross(c - a, pts[f[3]] - a)
                ln = np.linalg.norm(fn)
                fn = fn / ln if ln > 1e-14 else np.array([0, 0, 1.0])
                self.lnorm.append([fn] * len(f))
            self.uvs.append([uvs[i] for i in f] if uvs is not None else None)

    def extend(self, other, T=None):
        """Netz eines anderen MeshBuilder übernehmen, optional mit 4x4-Transformation T."""
        base = len(self.verts)
        V = np.asarray(other.verts, float)
        flip = False
        if T is not None:
            T = np.asarray(T, float)
            V = V @ T[:3, :3].T + T[:3, 3]
            Rn = np.linalg.inv(T[:3, :3]).T
            flip = np.linalg.det(T[:3, :3]) < 0          # Spiegelung: Umlaufsinn umkehren
        self.verts.extend(V.tolist())
        for fi, f in enumerate(other.faces):
            ln = other.lnorm[fi]
            uv = other.uvs[fi]
            if T is not None:
                ln = [(np.asarray(n) @ Rn.T) / max(np.linalg.norm(np.asarray(n) @ Rn.T), 1e-12) for n in ln]
            if flip:
                f = f[::-1]
                ln = ln[::-1]
                uv = uv[::-1] if uv is not None else None
            self.faces.append([base + i for i in f])
            self.fmat.append(self.mat_index(other.mats[other.fmat[fi]]))
            self.lnorm.append(ln)
            self.uvs.append(uv)

    def transform(self, T):
        T = np.asarray(T, float)
        V = np.asarray(self.verts, float)
        self.verts = (V @ T[:3, :3].T + T[:3, 3]).tolist()
        Rn = np.linalg.inv(T[:3, :3]).T
        self.lnorm = [[(np.asarray(n) @ Rn.T) / max(np.linalg.norm(np.asarray(n) @ Rn.T), 1e-12) for n in fl]
                      for fl in self.lnorm]

    def localize(self, origin, R=None):
        """In ein lokales System umrechnen (Ursprung origin, Achsen = Spalten von R); danach das Objekt mit
        set_frame() wieder an seinen Platz setzen. Für bewegliche Teile mit eigenem Drehpunkt."""
        R = np.eye(3) if R is None else np.asarray(R, float)
        V = (np.asarray(self.verts, float) - np.asarray(origin, float)) @ R
        self.verts = V.tolist()
        self.lnorm = [[np.asarray(n, float) @ R for n in fl] for fl in self.lnorm]

    def mesh(self, name):
        """Blender-Netz (ohne Objekt) bauen."""
        if NAHT:
            from naht import naehte
            naehte([self], NAHT)
        V = np.asarray(self.verts, float)
        ok = np.ones(len(self.faces), bool)
        lens = np.array([len(f) for f in self.faces]) if self.faces else np.zeros(0, int)
        for n in np.unique(lens):
            idx = np.nonzero(lens == n)[0]
            F = np.array([self.faces[i] for i in idx])
            srt = np.sort(F, axis=1)
            dup = np.any(srt[:, 1:] == srt[:, :-1], axis=1)
            P = V[F]
            area = np.zeros(len(F))
            for k in range(1, n - 1):
                area += np.linalg.norm(np.cross(P[:, k] - P[:, 0], P[:, k + 1] - P[:, 0]), axis=1)
            ok[idx] = ~dup & (area > 1e-14)
        keep = np.nonzero(ok)[0].tolist()
        if len(keep) != len(self.faces):
            self.faces = [self.faces[i] for i in keep]
            self.fmat = [self.fmat[i] for i in keep]
            self.lnorm = [self.lnorm[i] for i in keep]
            self.uvs = [self.uvs[i] for i in keep]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.fmat)
        me.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        uvl = me.uv_layers.new(name="UVMap")
        if any(u is not None for u in self.uvs):
            arr = np.zeros((len(me.loops), 2))
            for fi, poly_ in enumerate(me.polygons):
                u = self.uvs[fi]
                if u is not None:
                    arr[poly_.loop_start:poly_.loop_start + poly_.loop_total] = u[:poly_.loop_total]
            uvl.data.foreach_set("uv", arr.ravel())
        me.validate(clean_customdata=False)
        if len(me.polygons) == len(self.faces):
            ln = []
            for fi, poly_ in enumerate(me.polygons):
                ln.extend(self.lnorm[fi][:poly_.loop_total])
            if len(ln) == len(me.loops):
                me.normals_split_custom_set([tuple(n) for n in ln])
        else:
            print(f"Warnung {name}: validate() hat {len(self.faces) - len(me.polygons)} Flächen entfernt")
        return me

    def build(self, name, coll=None, parent=None):
        me = self.mesh(name)
        return new_object(name, me, coll, parent)


def new_object(name, data, coll=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, coll=None, parent=None, loc=(0, 0, 0), size=0.3):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    ob.location = loc
    (coll or bpy.context.scene.collection).objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def set_frame(ob, origin, R=None):
    """Objekt an origin mit den Achsen R (3x3, Spalten) setzen (Gegenstück zu MeshBuilder.localize)."""
    from mathutils import Matrix
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = np.asarray(R, float)
    T[:3, 3] = np.asarray(origin, float)
    ob.matrix_basis = Matrix(T.tolist())


def mat4(R=None, t=(0, 0, 0)):
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = R
    T[:3, 3] = t
    return T


# ================================================================ Grundkörper
def lathe(profile, segs=48, a0=0.0, a1=2 * math.pi):
    """Drehkörper um die z-Achse. profile: Liste (r, z). Rückgabe pts, quads, normals."""
    prof = np.asarray(profile, float)
    m = len(prof)
    full = abs(a1 - a0 - 2 * math.pi) < 1e-9
    na = segs if full else segs + 1
    # Normalen in der Profilebene
    n2 = []
    for i in range(m):
        a = prof[max(i - 1, 0)]
        b = prof[min(i + 1, m - 1)]
        t = b - a
        nn = np.array([t[1], -t[0]])
        ln = np.linalg.norm(nn)
        n2.append(nn / ln if ln > 1e-12 else np.array([1.0, 0]))
    pts, nrm = [], []
    for k in range(na):
        a = a0 + (a1 - a0) * k / segs
        c, s = math.cos(a), math.sin(a)
        for (r, z), (nr, nz) in zip(prof, n2):
            pts.append((r * c, r * s, z))
            nrm.append((nr * c, nr * s, nz))
    faces = []
    for k in range(segs):
        k2 = (k + 1) % na if full else k + 1
        for i in range(m - 1):
            faces.append((k * m + i, k2 * m + i, k2 * m + i + 1, k * m + i + 1))
    return np.array(pts), faces, np.array(nrm)


DREH_AUSSEN = False      # Drehkörper selbst ausrichten: verkehrt herum aufgeschriebene Profile werden umgedreht


def _nach_aussen(profile):
    """Dreht ein Profil um, dessen Körper sonst umgestülpt wäre. Näpfe (Boden an der Achse, nach oben offen) bleiben, wie sie sind."""
    q = np.asarray(profile, float); r, z = q[:, 0], q[:, 1]
    if ((r[:-1] ** 2 + r[:-1] * r[1:] + r[1:] ** 2) * np.diff(z)).sum() >= -1e-12: return profile
    if (r[0] < 1e-6) != (r[-1] < 1e-6) and (z[0] < z[-1]) == (r[0] < 1e-6): return profile
    return profile[::-1]


def add_lathe(mb, mat, profile, segs=32, T=None, a0=0.0, a1=2 * math.pi, smooth=True, frei=False):
    """Drehkörper um die lokale z-Achse, mit T (4x4) in die Welt gesetzt. Profil (r, z) von innen
    nach außen so gerichtet, dass die Normale (dz, -dr) nach außen zeigt. frei: Richtung nie ändern (siehe DREH_AUSSEN)."""
    if DREH_AUSSEN and not frei: profile = _nach_aussen(profile)
    P, F, N = lathe(profile, segs, a0, a1)
    if T is not None:
        T = np.asarray(T, float)
        P = P @ T[:3, :3].T + T[:3, 3]
        N = N @ T[:3, :3].T
    if smooth:
        mb.add(P, F, mat, normals=N, flip_to=N)
    else:
        mb.add(P, F, mat, flip_to=N)


KANTEN_FEIN = 0.0        # Rundungen unter diesem Radius mit einer einzigen Fase statt mehrerer Stufen (spart Flächen)


def rounded_box(sx, sy, sz, r, seg=3):
    """Quader mit gerundeten Kanten, Mitte 0. Rückgabe Punkte, Vierecke, Normalen."""
    half = np.array([sx / 2, sy / 2, sz / 2])
    rr = np.minimum(np.broadcast_to(np.asarray(r, float), (3,)), half * 0.999)
    rr = np.maximum(rr, 1e-5)
    inner = half - rr

    def axis_grid(a):
        f = 1 - rr[a] / half[a]
        mid = [0.0] if seg > 1 and not KANTEN_FEIN else []
        return np.unique(np.round(np.concatenate([np.linspace(-1, -f, seg + 1), mid, np.linspace(f, 1, seg + 1)]), 9))

    grids = [axis_grid(a) for a in range(3)]

    def shape(p):
        q = p * half
        c = np.clip(q, -inner, inner)
        d = (q - c) / rr
        ln = np.linalg.norm(d)
        if ln < 1e-9:
            nrm = np.zeros(3)
            nrm[np.argmax(np.abs(p))] = np.sign(p[np.argmax(np.abs(p))])
            return q, nrm
        nd = d / ln
        pos = c + nd * rr
        nrm = nd / rr
        return pos, nrm / np.linalg.norm(nrm)

    P, N, F = [], [], []
    vmap = {}

    def vid(p):
        k = tuple(np.round(p, 7))
        if k not in vmap:
            pos, nrm = shape(np.array(p, float))
            vmap[k] = len(P)
            P.append(pos)
            N.append(nrm)
        return vmap[k]

    for axis in range(3):
        a1, a2 = [i for i in range(3) if i != axis]
        g1, g2 = grids[a1], grids[a2]
        for s in (-1, 1):
            for i in range(len(g1) - 1):
                for j in range(len(g2) - 1):
                    quad = []
                    for (di, dj) in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0.0, 0.0, 0.0]
                        p[axis] = s
                        p[a1] = g1[i + di]
                        p[a2] = g2[j + dj]
                        quad.append(vid(p))
                    F.append(quad)
    return np.array(P), F, np.array(N)


def add_box(mb, mat, size, center, r=0.0, rot=None, seg=2, uv_scale=None):
    """Quader (mit gerundeten Kanten, wenn r > 0). rot 3x3."""
    if KANTEN_FEIN and r < KANTEN_FEIN:
        seg = 1
    if KANTEN_FEIN and r <= 0:          # scharfer Quader: sechs Vierecke
        h = np.asarray(size, float) / 2
        P, N, UV = [], [], []
        for a in range(3):
            b, c = [i for i in range(3) if i != a]
            for s in (-1, 1):
                for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q, n = np.zeros(3), np.zeros(3)
                    q[a], q[b], q[c], n[a] = s * h[a], sb * h[b], sc * h[c], s
                    P.append(q), N.append(n), UV.append((q[b], q[c]))
        P, N = np.array(P), np.array(N)
        uvs = np.array(UV) / uv_scale if uv_scale else None
        if rot is not None:
            P, N = P @ np.asarray(rot).T, N @ np.asarray(rot).T
        mb.add(P + np.asarray(center), [tuple(range(k, k + 4)) for k in range(0, 24, 4)], mat, uvs=uvs, flip_to=N)
        return
    if r <= 0:
        r = 1e-4
        seg = 1
    P, F, N = rounded_box(size[0], size[1], size[2], r, seg)
    uvs = None
    if uv_scale:
        dom = np.argmax(np.abs(N), axis=1)
        other = np.array([[1, 2], [0, 2], [0, 1]])[dom]
        uvs = np.take_along_axis(P, other, axis=1) / uv_scale
    if rot is not None:
        R = np.asarray(rot)
        P = P @ R.T
        N = N @ R.T
    P = P + np.asarray(center)
    if seg == 1:
        mb.add(P, F, mat, uvs=uvs, flip_to=N)
    else:
        mb.add(P, F, mat, normals=N, flip_to=N, uvs=uvs)


def add_box_minmax(mb, mat, lo, hi, r=0.0, seg=2):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    add_box(mb, mat, hi - lo, (lo + hi) / 2, r=r, seg=seg)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def frame_from_axis(axis):
    """3x3-Matrix, deren dritte Spalte axis ist (z -> axis)."""
    z = np.asarray(axis, float)
    z = z / np.linalg.norm(z)
    a = np.array([0, 0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(a, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1)


def cylinder(mb, mat, p0, p1, r, segs=16, caps=True, cap_mat=None):
    """Zylinder von p0 nach p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    R = frame_from_axis(p1 - p0)
    prof = [(r, 0.0), (r, L)]
    if caps:
        prof = [(0.0, 0.0), (r, 0.0), (r, L), (0.0, L)]
        # harte Kanten: Deckel getrennt
        add_lathe(mb, mat, [(r, 0.0), (r, L)], segs, mat4(R, p0))
        add_lathe(mb, cap_mat or mat, [(0.0, 0.0), (r, 0.0)], segs, mat4(R, p0), smooth=False)
        add_lathe(mb, cap_mat or mat, [(r, L), (0.0, L)], segs, mat4(R, p0), smooth=False)
        return
    add_lathe(mb, mat, prof, segs, mat4(R, p0))


def tube(mb, mat, path, r, segs=12, caps=True):
    """Rohr entlang eines Pfades (N,3) mit parallel transportiertem Rahmen."""
    path = np.asarray(path, float)
    n = len(path)
    if n < 2:
        return
    T = np.zeros((n, 3))
    for i in range(n):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        T[i] = t / max(np.linalg.norm(t), 1e-12)
    a = np.cross(T[0], [0, 0, 1.0])
    if np.linalg.norm(a) < 1e-6:
        a = np.cross(T[0], [1.0, 0, 0])
    a /= np.linalg.norm(a)
    pts, nrm = [], []
    for i in range(n):
        if i > 0:
            a = a - T[i] * np.dot(a, T[i])
            a /= max(np.linalg.norm(a), 1e-12)
        b = np.cross(T[i], a)
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            d = a * math.cos(ang) + b * math.sin(ang)
            pts.append(path[i] + d * r)
            nrm.append(d)
    faces = []
    for i in range(n - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((i * segs + k, i * segs + k2, (i + 1) * segs + k2, (i + 1) * segs + k))
    pts = np.array(pts)
    nrm = np.array(nrm)
    mb.add(pts, faces, mat, normals=nrm, flip_to=nrm)
    if caps:
        for i, sgn in ((0, -1), (n - 1, 1)):
            c = path[i]
            t = T[i] * sgn
            ring = pts[i * segs:(i + 1) * segs]
            P = np.vstack([ring, [c]])
            F = [(k, (k + 1) % segs, segs) for k in range(segs)]
            mb.add(P, F, mat, flip_to=np.tile(t, (segs + 1, 1)))


def arc_path(center, r, a0, a1, n=12, plane="xz"):
    """Kreisbogen als Punktliste in einer Achsenebene."""
    c = np.asarray(center, float)
    out = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        if plane == "xz":
            out.append(c + [r * math.cos(a), 0, r * math.sin(a)])
        elif plane == "xy":
            out.append(c + [r * math.cos(a), r * math.sin(a), 0])
        else:
            out.append(c + [0, r * math.cos(a), r * math.sin(a)])
    return np.array(out)


def fillet_path(pts, r, n=6):
    """Polylinie mit gerundeten Ecken (Radius r)."""
    pts = np.asarray(pts, float)
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d1 = (a - b) / np.linalg.norm(a - b)
        d2 = (c - b) / np.linalg.norm(c - b)
        ang = math.acos(np.clip(np.dot(d1, d2), -1, 1))
        if ang > math.pi - 1e-3:
            out.append(b)
            continue
        t = r / math.tan(ang / 2)
        t = min(t, np.linalg.norm(a - b) * 0.5, np.linalg.norm(c - b) * 0.5)
        p1 = b + d1 * t
        p2 = b + d2 * t
        for k in range(n + 1):
            s = k / n
            # quadratische Bezierkurve als Näherung des Bogens
            out.append((1 - s) ** 2 * p1 + 2 * (1 - s) * s * b + s * s * p2)
    out.append(pts[-1])
    return np.array(out)


def extrude_2d(mb, mat, geom, depth, to3d, side_mat=None, caps=True):
    """Prismen aus einer 2D-Form (shapely) – to3d(xy (N,2), h) -> (N,3) mit h in [0, depth]."""
    side_mat = side_mat or mat
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        rings = [np.asarray(p.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in p.interiors]
        pts = np.concatenate(rings)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        idx = np.asarray(earcut.triangulate_float64(pts, ends)).reshape(-1, 3)
        top = to3d(pts, depth)
        bot = to3d(pts, 0.0)
        up = to3d(pts, depth + 1e-3) - top
        if caps:
            mb.add(top, idx.tolist(), mat, flip_to=up)
            mb.add(bot, idx.tolist(), mat, flip_to=-up)
        for ring in rings:
            n = len(ring)
            lo = to3d(ring, 0.0)
            hi = to3d(ring, depth)
            P = np.concatenate([lo, hi])
            F, W = [], np.zeros((2 * n, 3))
            for i in range(n):
                j = (i + 1) % n
                d = ring[j] - ring[i]
                perp = np.array([d[1], -d[0]])
                m = (ring[i] + ring[j]) / 2
                d3 = to3d(np.array([m + perp * 1e-3]), depth / 2)[0] - to3d(np.array([m]), depth / 2)[0]
                F.append((i, j, n + j, n + i))
                for q in (i, j, n + i, n + j):
                    W[q] += d3
            mb.add(P, F, side_mat, flip_to=W)


def plane_map(origin, ex, ey, ez):
    """to3d-Funktion für extrude_2d: 2D (a, b) in der Ebene origin + a*ex + b*ey, Höhe h entlang ez."""
    o, ex, ey, ez = (np.asarray(v, float) for v in (origin, ex, ey, ez))

    def f(ab, h):
        ab = np.asarray(ab, float)
        return o + ab[:, :1] * ex + ab[:, 1:2] * ey + np.asarray(h, float).reshape(-1, 1) * ez
    return f


def flat_shape(mb, mat, geom, to3d, h=0.0, normal=None, uv_fn=None):
    """Ebene 2D-Form (ohne Dicke) im Raum; uv_fn(ab) -> UV."""
    P2, T = triangulate_2d(geom)
    if len(T) == 0:
        return
    P = to3d(P2, h)
    n = to3d(P2, h + 1e-3) - P if normal is None else np.tile(normal, (len(P), 1))
    uvs = uv_fn(P2) if uv_fn else None
    mb.add(P, T.tolist(), mat, uvs=uvs, flip_to=n)


def sweep(mb, mat, profile, path, closed_profile=True, up=(0, 0, 1), scale=None, smooth=True, caps=False):
    """Profil (M,2) in der Ebene quer zum Pfad (N,3) entlangziehen. Profil-x = seitlich (rechts vom Pfad
    mit up als Oben), Profil-y = up."""
    path = np.asarray(path, float)
    prof = np.asarray(profile, float)
    n, m = len(path), len(prof)
    up = np.asarray(up, float)
    rings = []
    for i in range(n):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, up)
        side /= np.linalg.norm(side)
        u2 = np.cross(side, t)
        s = 1.0 if scale is None else scale[i]
        rings.append(path[i] + s * (prof[:, :1] * side + prof[:, 1:2] * u2))
    P = np.concatenate(rings)
    faces = []
    mm = m if closed_profile else m - 1
    for i in range(n - 1):
        for k in range(mm):
            k2 = (k + 1) % m
            faces.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k))
    # Normalen aus dem Profil
    c = prof.mean(axis=0)
    nrm2 = []
    for k in range(m):
        a = prof[(k - 1) % m] if closed_profile or k > 0 else prof[k]
        b = prof[(k + 1) % m] if closed_profile or k < m - 1 else prof[k]
        d = b - a
        nn = np.array([d[1], -d[0]])
        if np.dot(nn, prof[k] - c) < 0:
            nn = -nn
        nrm2.append(nn / max(np.linalg.norm(nn), 1e-12))
    nrm2 = np.array(nrm2)
    N = []
    for i in range(n):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        side = np.cross(t, up)
        side /= np.linalg.norm(side)
        u2 = np.cross(side, t)
        N.append(nrm2[:, :1] * side + nrm2[:, 1:2] * u2)
    N = np.concatenate(N)
    if smooth:
        mb.add(P, faces, mat, normals=N, flip_to=N)
    else:
        mb.add(P, faces, mat, flip_to=N)
    if caps and closed_profile:
        P2, T = triangulate_2d(Polygon(prof).buffer(0))
        for i, sg in ((0, -1), (n - 1, 1)):
            t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
            t /= np.linalg.norm(t)
            side = np.cross(t, up)
            side /= np.linalg.norm(side)
            u2 = np.cross(side, t)
            s = 1.0 if scale is None else scale[i]
            Q = path[i] + s * (P2[:, :1] * side + P2[:, 1:2] * u2)
            mb.add(Q, T.tolist(), mat, flip_to=np.tile(t * sg, (len(Q), 1)))


# ================================================================== Bilder
def image_from_array(name, arr, alpha=False):
    """Bild (uint8 RGB/RGBA, Zeile 0 oben) als gepacktes Blender-Bild; gleicher Name -> vorhandenes Bild."""
    img = bpy.data.images.get(name)
    if img:
        return img
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    a = arr[::-1].astype(np.float32) / 255.0
    rgba[..., :a.shape[2]] = a
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    img.alpha_mode = "STRAIGHT" if alpha else "NONE"
    return img


def image_from_pil(name, pil_img):
    arr = np.asarray(pil_img.convert("RGBA" if pil_img.mode in ("RGBA", "LA", "P") else "RGB"))
    return image_from_array(name, arr, alpha=arr.shape[2] == 4)


# ================================================================== Materialien
def principled(name, color, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.03, alpha=1.0,
               emit=None, emit_strength=0.0, ior=1.5, spec=0.5, transmission=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Alpha"].default_value = alpha
    b.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = spec
    if transmission:
        b.inputs["Transmission Weight"].default_value = transmission
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
        m.use_backface_culling = False
    m.diffuse_color = (*color, alpha)
    return m


def image_material(name, img, rough=0.4, emit_strength=0.0, metal=0.0, alpha_mode=None, coat=0.0,
                   emit_color_img=True):
    """alpha_mode: None (deckend), 'CLIP' (Maske) oder 'BLEND' (durchscheinend) – Alpha aus dem Bild."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    t.interpolation = "Linear"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emit_strength:
        if emit_color_img:
            nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha_mode:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        if alpha_mode == "CLIP":
            # glTF: alphaMode MASK (der Exporter erkennt den Rundungsknoten)
            rnd = nt.nodes.new("ShaderNodeMath")
            rnd.operation = "ROUND"
            nt.links.new(t.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], b.inputs["Alpha"])
        try:
            m.surface_render_method = "DITHERED" if alpha_mode == "CLIP" else "BLENDED"
        except Exception:
            pass
    return m


def box_uv(ob, mats, scale=0.5):
    """Würfelprojektion in Objektkoordinaten (1 UV-Einheit = scale Meter) für Flächen mit den Materialien mats."""
    me = ob.data
    names = {m.name for m in mats}
    idx = {i for i, m in enumerate(me.materials) if m is not None and m.name in names}
    if not idx:
        return
    uvl = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    n = len(me.loops)
    uv = np.zeros(n * 2)
    uvl.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lv = np.zeros(n, int)
    me.loops.foreach_get("vertex_index", lv)
    axes = ((1, 2), (0, 2), (0, 1))
    for p in me.polygons:
        if p.material_index not in idx:
            continue
        a, b = axes[int(np.argmax(np.abs(np.array(p.normal))))]
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            c = co[lv[li]]
            uv[li] = (c[a] / scale, c[b] / scale)
    uvl.data.foreach_set("uv", uv.ravel())
