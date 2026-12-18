"""Werkzeuge: Netze aus (u, z)-Formen auf der Karosseriehaut, Prägungen, Drehkörper, Materialien."""
import math
import numpy as np
import bpy
import shapely
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection, box, Point
from shapely.ops import unary_union
import mapbox_earcut as earcut

import karosserie as K


# ====================================================================== Formen
def rrect(u0, z0, u1, z1, r, n=8):
    """Rechteck mit runden Ecken in (u, z)."""
    r = min(r, (u1 - u0) / 2 - 1e-4, (z1 - z0) / 2 - 1e-4)
    if r <= 1e-4:
        return box(u0, z0, u1, z1)
    return box(u0 + r, z0 + r, u1 - r, z1 - r).buffer(r, quad_segs=n)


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


# ================================================================ Tessellierung
def tessellate(geom, ulines, zlines):
    """Zerlegt eine (u,z)-Fläche entlang eines Rasters in Dreiecke.
    Rückgabe: uv (N,2), tris (M,3)."""
    polys = as_polys(geom)
    if not polys:
        return np.zeros((0, 2)), np.zeros((0, 3), int)
    g = unary_union(polys)
    minx, miny, maxx, maxy = g.bounds
    ul = ulines[(ulines > minx) & (ulines < maxx)]
    zl = zlines[(zlines > miny) & (zlines < maxy)]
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
class MeshBuilder:
    """Sammelt Dreiecke mit Material und Normalen je Ecke (Loop)."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.fmat = []
        self.lnorm = []      # je Fläche: Liste von Normalen je Ecke
        self.uvs = []        # je Fläche: Liste von UVs je Ecke (optional)
        self.mats = []

    def mat_index(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add(self, pts, faces, mat, normals=None, uvs=None, flip_to=None):
        """pts (N,3); faces Liste von Index-Tupeln; normals (N,3) je Punkt oder None (flach).
        flip_to: (N,3) Sollrichtung – Flächen werden danach ausgerichtet."""
        base = len(self.verts)
        pts = np.asarray(pts, float)
        self.verts.extend(pts.tolist())
        mi = self.mat_index(mat)
        for f in faces:
            f = list(f)
            if flip_to is not None and len(f) >= 3:
                a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
                fn = np.cross(b - a, c - a)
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
                ln = np.linalg.norm(fn)
                fn = fn / ln if ln > 1e-12 else np.array([0, 0, 1.0])
                self.lnorm.append([fn] * len(f))
            self.uvs.append([uvs[i] for i in f] if uvs is not None else None)

    def localize(self, origin, R):
        """In ein lokales System umrechnen (Ursprung origin, Achsen = Spalten von R); danach das Objekt mit
        set_frame() wieder an seinen Platz setzen. Für bewegliche Teile mit eigenem Drehpunkt."""
        R = np.asarray(R, float)
        V = (np.asarray(self.verts, float) - np.asarray(origin, float)) @ R
        self.verts = V.tolist()
        self.lnorm = [[np.asarray(n, float) @ R for n in fl] for fl in self.lnorm]

    def build(self, name, coll=None, parent=None):
        # entartete Flächen vorher entfernen: validate() würde sie sonst löschen und damit die
        # Zuordnung der eigenen Normalen (lnorm je Fläche) verschieben
        V = np.asarray(self.verts, float)
        ok = np.ones(len(self.faces), bool)
        lens = np.array([len(f) for f in self.faces])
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
        if any(u is not None for u in self.uvs):
            uvl = me.uv_layers.new(name="UVMap")
            arr = np.zeros((len(me.loops), 2))
            for fi, poly_ in enumerate(me.polygons):
                u = self.uvs[fi]
                for k in range(poly_.loop_total):
                    if u is not None:
                        arr[poly_.loop_start + k] = u[k]
            uvl.data.foreach_set("uv", arr.ravel())
        me.validate(clean_customdata=False)
        ln = []
        for fi, poly_ in enumerate(me.polygons):
            ln.extend(self.lnorm[fi][:poly_.loop_total])
        if len(me.polygons) != len(self.faces):
            print(f"Warnung {name}: validate() hat {len(self.faces) - len(me.polygons)} Flächen entfernt, Normalen automatisch")
        elif len(ln) == len(me.loops):
            me.normals_split_custom_set([tuple(n) for n in ln])
        ob = bpy.data.objects.new(name, me)
        ob.shadow_terminator_geometry_offset = 0.4
        ob.shadow_terminator_shading_offset = 0.05
        (coll or bpy.context.scene.collection).objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def set_frame(ob, origin, R):
    """Objekt an origin mit den Achsen R (3x3, Spalten) setzen (Gegenstück zu MeshBuilder.localize)."""
    from mathutils import Matrix
    T = np.eye(4)
    T[:3, :3] = np.asarray(R, float)
    T[:3, 3] = np.asarray(origin, float)
    ob.matrix_basis = Matrix(T.tolist())


def skin_piece(mb, geom, mat, off=0.0, ulines=None, zlines=None, uvmap=None):
    """Legt eine (u,z)-Fläche auf die Haut (um off entlang der Normalen versetzt)."""
    if ulines is None:
        ulines = K.grid_lines_u()
    if zlines is None:
        zlines = K.grid_lines_z()
    uv, tris = tessellate(geom, ulines, zlines)
    if len(tris) == 0:
        return
    pts = K.place(uv[:, 0], uv[:, 1], off)
    nrm = K.normal(uv[:, 0], uv[:, 1])
    uvs = uvmap(uv) if uvmap else None
    mb.add(pts, tris.tolist(), mat, normals=nrm, uvs=uvs, flip_to=nrm)


def emboss(mb, geom, h, mat, side_mat=None, sink=0.003, step=0.02, cell=0.06, base=0.0):
    """Erhabenes Teil auf der Haut: Deckfläche in Höhe h, Seitenwände bis unter die Haut."""
    side_mat = side_mat or mat
    ul = np.arange(K.U_START, K.U_END + cell, cell)
    zl = np.arange(K.Z_BOT, K.Z_TOP + cell, cell)
    skin_piece(mb, geom, mat, off=base + h, ulines=np.union1d(ul, K.grid_lines_u()), zlines=np.union1d(zl, K.grid_lines_z()))
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            c = densify_ring(np.asarray(ring.coords), step)
            if len(c) < 3:
                continue
            n = len(c)
            lo = K.place(c[:, 0], c[:, 1], base - sink)
            hi = K.place(c[:, 0], c[:, 1], base + h)
            # Außenrichtung: rechte Senkrechte der Kante in (u,z)
            pts = np.concatenate([lo, hi])
            faces, want = [], np.zeros((2 * n, 3))
            for i in range(n):
                j = (i + 1) % n
                d = c[j] - c[i]
                perp = np.array([d[1], -d[0]])
                ln = np.linalg.norm(perp)
                if ln < 1e-9:
                    continue
                perp /= ln
                m = (c[i] + c[j]) / 2
                d3 = K.surface(m[0] + perp[0] * 1e-3, m[1] + perp[1] * 1e-3) - K.surface(m[0], m[1])
                faces.append((i, j, n + j, n + i))
                want[i] += d3
                want[j] += d3
                want[n + i] += d3
                want[n + j] += d3
            mb.add(pts, faces, side_mat, flip_to=want)


def recess(mb, geom, depth, mat, floor_mat=None, step=0.01):
    """Vertiefung in der Haut (geom ist als Loch aus der Haut genommen): Laibung bis depth nach innen,
    auf Wunsch ein Boden. Die Laibung zeigt zur Öffnung hin (Polygoninneres liegt links jeder Kante)."""
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            c = densify_ring(np.asarray(ring.coords), step)
            n = len(c)
            if n < 3:
                continue
            pts = np.concatenate([K.place(c[:, 0], c[:, 1], 0.0), K.place(c[:, 0], c[:, 1], np.full(n, -depth))])
            faces, want = [], np.zeros((2 * n, 3))
            for i in range(n):
                j = (i + 1) % n
                d = c[j] - c[i]
                perp = np.array([-d[1], d[0]])
                ln = np.linalg.norm(perp)
                if ln < 1e-9:
                    continue
                perp /= ln
                m = (c[i] + c[j]) / 2
                d3 = K.surface(m[0] + perp[0] * 1e-3, m[1] + perp[1] * 1e-3) - K.surface(m[0], m[1])
                faces.append((i, j, n + j, n + i))
                for k in (i, j, n + i, n + j):
                    want[k] += d3
            mb.add(pts, faces, mat, flip_to=want)
    if floor_mat is not None:
        skin_piece(mb, geom, floor_mat, off=-depth)


# ================================================================ Grundkörper
def lathe(profile, segs=48, axis="y"):
    """Drehkörper um die y-Achse. profile: Liste (r, y). Rückgabe pts, quads."""
    prof = np.asarray(profile, float)
    pts = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        for r, y in prof:
            pts.append((r * math.cos(a), y, r * math.sin(a)))
    faces = []
    m = len(prof)
    for k in range(segs):
        k2 = (k + 1) % segs
        for i in range(m - 1):
            faces.append((k * m + i, k * m + i + 1, k2 * m + i + 1, k2 * m + i))
    return np.array(pts), faces


def lathe_normals(profile, segs=48):
    """Glatte Normalen für einen Drehkörper (aus Profiltangenten)."""
    prof = np.asarray(profile, float)
    m = len(prof)
    n2 = []
    for i in range(m):
        a = prof[max(i - 1, 0)]
        b = prof[min(i + 1, m - 1)]
        t = b - a
        nn = np.array([t[1], -t[0]])
        ln = np.linalg.norm(nn)
        n2.append(nn / ln if ln > 1e-12 else np.array([1.0, 0]))
    out = []
    for k in range(segs):
        a = 2 * math.pi * k / segs
        for nr, ny in n2:
            out.append((nr * math.cos(a), ny, nr * math.sin(a)))
    return np.array(out)


def rounded_box(sx, sy, sz, r, seg=3):
    """Quader mit gerundeten Kanten, Mitte 0. Rückgabe Punkte, Vierecke, Normalen."""
    half = np.array([sx / 2, sy / 2, sz / 2])
    rr = np.minimum(np.full(3, r), half * 0.999)
    inner = half - rr

    def axis_grid(a):
        f = 1 - rr[a] / half[a]
        return np.unique(np.round(np.concatenate([np.linspace(-1, -f, seg + 1), [0.0], np.linspace(f, 1, seg + 1)]), 9))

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


def add_rounded_box(mb, mat, size, r, center, rot=None, seg=3, uv_scale=None):
    """uv_scale: Kachelgröße in Metern für eine Würfelprojektion der UVs (z. B. Stoffmuster)."""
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
    mb.add(P, F, mat, normals=N, flip_to=N, uvs=uvs)


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def tube(mb, mat, path, r, segs=12, closed=False):
    """Rohr entlang eines Pfades (N,3)."""
    path = np.asarray(path, float)
    n = len(path)
    pts, nrm = [], []
    up = np.array([0, 0, 1.0])
    for i in range(n):
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t)
        a = np.cross(t, up)
        if np.linalg.norm(a) < 1e-6:
            a = np.cross(t, np.array([1.0, 0, 0]))
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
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
    # Enden zu
    for i, sgn in ((0, -1), (n - 1, 1)):
        c = path[i]
        t = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t = t / np.linalg.norm(t) * sgn
        ring = pts[i * segs:(i + 1) * segs]
        P = np.vstack([ring, [c]])
        F = [(k, (k + 1) % segs, segs) for k in range(segs)]
        mb.add(P, F, mat, flip_to=np.tile(t, (segs + 1, 1)))


def extrude_2d(mb, mat, geom, depth, to3d, cell=None, side_mat=None):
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


def speckle_image(n=512, base=(118, 118, 122), seed=11):
    """Kachelbarer Bodenbelag (Sicherheitsbelag, Foto): mittelgrau, feine helle und dunkle Sprenkel,
    leicht wolkig. n Pixel = 0.5 m (1 px ~ 1 mm)."""
    rng = np.random.default_rng(seed)
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])

    def blur(a, sigma):                     # periodisch (FFT), damit die Kachel nahtlos bleibt
        return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * f * sigma) ** 2)))
    cloud = blur(rng.normal(0, 1, (n, n)), 14.0)
    cloud /= cloud.std()
    grain = blur(rng.normal(0, 1, (n, n)), 0.8)
    grain /= grain.std()
    g = 3.0 * cloud + 4.0 * grain
    for count, amp in ((7000, 75.0), (5000, -50.0), (1500, 120.0)):
        imp = np.zeros((n, n))
        ij = rng.integers(0, n, (count, 2))
        np.add.at(imp, (ij[:, 0], ij[:, 1]), rng.uniform(0.5, 1.0, count))
        g += blur(imp, 0.6) * amp * 2.0
    a = np.stack([np.full((n, n), c, float) for c in base], -1) + g[..., None]
    return np.clip(a, 0, 255).astype(np.uint8)


def image_from_array(name, arr):
    """Bild (uint8 RGB, Zeile 0 oben) als gepacktes Blender-Bild; gleicher Name -> vorhandenes Bild."""
    img = bpy.data.images.get(name)
    if img:
        return img
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[::-1].astype(np.float32) / 255.0
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def box_uv(ob, mats, scale=0.5):
    """Würfelprojektion in Weltkoordinaten (1 UV-Einheit = scale Meter) für Flächen mit den Materialien mats."""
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
    W = np.array(ob.matrix_basis)
    co = co @ W[:3, :3].T + W[:3, 3]
    lv = np.zeros(n, int)
    me.loops.foreach_get("vertex_index", lv)
    axes = ((1, 2), (0, 2), (0, 1))
    for p in me.polygons:
        if p.material_index not in idx:
            continue
        a, b = axes[int(np.argmax(np.abs(W[:3, :3] @ np.array(p.normal))))]
        for li in range(p.loop_start, p.loop_start + p.loop_total):
            c = co[lv[li]]
            uv[li] = (c[a] / scale, c[b] / scale)
    uvl.data.foreach_set("uv", uv.ravel())


# ================================================================== Materialien
def _principled(name, color, rough=0.5, metal=0.0, coat=0.0, coat_rough=0.03, alpha=1.0,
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
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
        m.use_backface_culling = False
    m.diffuse_color = (*color, alpha)
    return m


def outside_only_material(name, color, rough=0.16, coat=0.7):
    """Schwarz glänzend von außen, von innen durchsichtig (Rückseite: Alpha 0; im glTF einseitig)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = _principled(name, color, rough=rough, coat=coat)        # deckend; Cycles nutzt Alpha trotzdem
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    g = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(g.outputs["Backfacing"], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Alpha"])
    m.use_backface_culling = True
    return m


def image_material(name, img, rough=0.4, emit_strength=0.0, alpha=1.0, metal=0.0):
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
    if emit_strength:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    return m


def materials():
    M = {}
    M["lack"] = _principled("Lack Weiss", (0.86, 0.87, 0.87), rough=0.28, coat=1.0, coat_rough=0.02)
    M["schwarz"] = _principled("Schwarz Hochglanz", (0.006, 0.0065, 0.007), rough=0.16, coat=0.7, coat_rough=0.02)
    M["glas"] = _principled("Glas Seite getönt", (0.006, 0.007, 0.008), rough=0.02, alpha=0.80, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_front"] = _principled("Glas Front", (0.02, 0.025, 0.03), rough=0.01, alpha=0.22, spec=0.6, coat=0.6, coat_rough=0.0)
    # Siebdruckrand unten an der Frontscheibe: außen schwarz wie die Maske, innen vom Brett verdeckt
    M["glas_rand"] = outside_only_material("Glas Siebdruckrand", (0.006, 0.0065, 0.007))
    M["glas_fahrer"] = _principled("Glas Fahrerfenster", (0.008, 0.009, 0.01), rough=0.02, alpha=0.22, spec=0.25)
    M["glas_tuer"] = _principled("Glas Tür", (0.01, 0.012, 0.013), rough=0.02, alpha=0.8, spec=1.0, coat=1.0, coat_rough=0.0)
    M["gitter"] = _principled("Kunststoff Schwarz", (0.012, 0.012, 0.013), rough=0.55)
    M["kunststoff"] = _principled("Kunststoff Anthrazit", (0.035, 0.037, 0.04), rough=0.45)
    M["chrom"] = _principled("Chrom", (0.92, 0.93, 0.95), rough=0.06, metal=1.0)
    M["reflektor"] = _principled("Reflektor", (0.38, 0.39, 0.41), rough=0.22, metal=1.0)
    M["reflektor_dunkel"] = _principled("Reflektor dunkel", (0.16, 0.165, 0.18), rough=0.18, metal=1.0)
    M["chrom_logo"] = _principled("Chrom Logo", (0.42, 0.43, 0.45), rough=0.14, metal=1.0)
    M["logo_titan"] = _principled("Logo Titangrau", (0.18, 0.185, 0.195), rough=0.28, metal=1.0, coat=0.5)
    M["linse_dunkel"] = _principled("Projektorlinse", (0.03, 0.035, 0.045), rough=0.0, coat=1.0, spec=1.0)
    M["alu"] = _principled("Aluminium", (0.78, 0.79, 0.8), rough=0.25, metal=1.0)
    M["leuchte"] = _principled("Leuchte Gehäuse", (0.02, 0.022, 0.025), rough=0.08, metal=0.6)
    M["led"] = _principled("LED Weiss", (1, 1, 1), rough=0.2, emit=(1.0, 0.97, 0.92), emit_strength=6.0)
    M["led_aus"] = _principled("LED aus", (0.75, 0.76, 0.78), rough=0.1, metal=0.3)
    M["linse"] = _principled("Linse", (0.6, 0.62, 0.65), rough=0.0, alpha=0.05, spec=1.0, coat=1.0)
    M["gehaeuse"] = _principled("Scheinwerfer Innen", (0.2, 0.21, 0.22), rough=0.2, metal=0.9)
    M["rot"] = _principled("Rückleuchte Rot", (0.35, 0.0, 0.005), rough=0.05, coat=1.0, emit=(1, 0.02, 0.01), emit_strength=0.4)
    M["rot_glas"] = _principled("Rückleuchte Glas", (0.16, 0.004, 0.006), rough=0.03, coat=1.0, spec=0.8, emit=(1, 0.02, 0.01), emit_strength=0.12)
    M["orange"] = _principled("Blinker Orange", (0.9, 0.35, 0.0), rough=0.1, coat=1.0, emit=(1, 0.4, 0.0), emit_strength=0.3)
    M["gummi"] = _principled("Gummi Reifen", (0.010, 0.010, 0.011), rough=0.9, spec=0.25)
    M["felge"] = _principled("Felge Silber", (0.62, 0.63, 0.65), rough=0.35, metal=0.8)
    M["alu_felge"] = _principled("Alufelge poliert", (0.86, 0.87, 0.89), rough=0.09, metal=1.0)
    M["nabe"] = _principled("Nabenmitte Schwarz", (0.012, 0.012, 0.014), rough=0.2, coat=0.6)
    M["dunkel"] = _principled("Unterboden", (0.02, 0.02, 0.022), rough=0.9)
    M["innen_hell"] = _principled("Innen Hellgrau", (0.42, 0.44, 0.46), rough=0.5)
    M["innen_dunkel"] = _principled("Innen Dunkelgrau", (0.08, 0.085, 0.09), rough=0.55)
    M["boden"] = image_material("Boden Grau", image_from_array("Bodenbelag", speckle_image()), rough=0.75)
    M["sitz"] = _principled("Sitzbezug", (0.05, 0.07, 0.13), rough=0.9)
    M["sitzschale"] = _principled("Sitzschale Kunststoff", (0.03, 0.032, 0.036), rough=0.42)
    M["haltewunsch"] = _principled("Haltewunsch Rot", (0.55, 0.015, 0.015), rough=0.3, coat=0.4)
    M["rolli"] = _principled("Taster Blau", (0.01, 0.12, 0.45), rough=0.3, coat=0.4)
    M["gelb"] = _principled("Haltestange Gelb", (0.85, 0.6, 0.02), rough=0.3, coat=0.5)
    M["schild"] = _principled("Kennzeichen", (0.92, 0.92, 0.9), rough=0.35)
    M["schrift"] = _principled("Schrift Schwarz", (0.01, 0.01, 0.01), rough=0.4)
    M["licht"] = _principled("Innenlicht", (1, 1, 1), emit=(1, 0.98, 0.94), emit_strength=3.0)
    M["bremse"] = _principled("Bremsscheibe", (0.25, 0.22, 0.2), rough=0.5, metal=0.9)
    return M
