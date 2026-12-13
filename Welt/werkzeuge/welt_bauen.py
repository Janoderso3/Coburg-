"""Spielwelt Coburg – Neustadt bei Coburg aus Kartendaten bauen.

    python welt_bauen.py ROHDATEN HOEHE.npz ZIELORDNER [--kachel 2000]

ROHDATEN: Ordner von overture_laden.py, HOEHE.npz: von gelaende_laden.py.
Ausgabe je Kachel (2 km × 2 km) eine glTF-Datei mit Gelände (Luftbild-artige Textur aus Landnutzung),
Straßen, Bahngleisen, Gewässern, Gebäuden (Satteldach bei Wohnhäusern, sonst Flachdach) und Haltestellen,
dazu welt.json mit Ursprung, Kacheln, Haltestellen und den Linienwegen über das Straßennetz.

Koordinaten (glTF): x = Osten, y = oben, z = Süden, in Metern; Ursprung Coburg Marktplatz, Höhe 280 m ü. NN = 0.
"""
import argparse
import base64
import hashlib
import heapq
import io
import json
import math
import os
import struct
from collections import defaultdict

import mapbox_earcut as earcut
import numpy as np
import pyarrow.parquet as pq
import shapely
import shapely.wkb as wkb
from PIL import Image, ImageDraw
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import substring

LON0, LAT0, H0 = 10.9646, 50.2582, 280.0        # Ursprung: Coburg, Marktplatz
RE = 6378137.0
KX = RE * math.cos(math.radians(LAT0)) * math.pi / 180
KY = RE * math.pi / 180


def to_local(g):
    return shapely.transform(g, lambda c: np.column_stack([(c[:, 0] - LON0) * KX, (c[:, 1] - LAT0) * KY]))


def lonlat(x, y):
    return LON0 + np.asarray(x) / KX, LAT0 + np.asarray(y) / KY


class Dem:
    """Höhe über NN an lokalen Koordinaten (bilinear aus dem Terrarium-Raster)."""

    def __init__(self, path):
        d = np.load(path)
        self.h, self.z, self.x0, self.y0 = d["h"].astype(np.float64), int(d["zoom"]), int(d["x0"]), int(d["y0"])

    def __call__(self, x, y):
        lon, lat = lonlat(x, y)
        n = 2 ** self.z * 256
        px = (lon + 180) / 360 * n - self.x0 - 0.5
        la = np.radians(lat)
        py = (1 - np.log(np.tan(la) + 1 / np.cos(la)) / np.pi) / 2 * n - self.y0 - 0.5
        i0 = np.clip(np.floor(py).astype(int), 0, self.h.shape[0] - 2)
        j0 = np.clip(np.floor(px).astype(int), 0, self.h.shape[1] - 2)
        fy, fx = np.clip(py - i0, 0, 1), np.clip(px - j0, 0, 1)
        h = self.h
        return (h[i0, j0] * (1 - fx) * (1 - fy) + h[i0, j0 + 1] * fx * (1 - fy) + h[i0 + 1, j0] * (1 - fx) * fy
                + h[i0 + 1, j0 + 1] * fx * fy)


class Surface:
    """Höhe der Geländeflächen-Dreiecke (Raster G, global an Vielfachen von G ausgerichtet), damit Straßen,
    Gebäude und Haltestellen genau auf dem sichtbaren Gelände sitzen und nicht darin versinken."""

    def __init__(self, dem, G):
        self.dem, self.G = dem, G

    def __call__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        G = self.G
        i, j = np.floor(x / G), np.floor(y / G)
        fx, fy = x / G - i, y / G - j
        X0, Y0 = i * G, j * G
        z00 = self.dem(X0, Y0)
        z10 = self.dem(X0 + G, Y0)
        z01 = self.dem(X0, Y0 + G)
        z11 = self.dem(X0 + G, Y0 + G)
        lo = fx + fy <= 1          # Diagonale (i+1, j) – (i, j+1), wie in terrain_tile
        return np.where(lo, z00 + fx * (z10 - z00) + fy * (z01 - z00),
                        z11 + (1 - fx) * (z01 - z11) + (1 - fy) * (z10 - z11))

    def at(self, x, y):
        return float(self(np.array([x]), np.array([y]))[0])


# ---------------------------------------------------------------- Netz (Positionen, Normalen, Farben)
class Mesh:
    def __init__(self):
        self.p, self.n, self.c, self.uv, self.i, self.nv = [], [], [], [], [], 0

    def add(self, p, n, c, idx, uv=None):
        p = np.asarray(p, np.float32)
        self.p.append(p)
        self.n.append(np.broadcast_to(np.asarray(n, np.float32), p.shape).copy())
        self.c.append(np.broadcast_to(np.asarray(c, np.float32), p.shape).copy())
        if uv is not None:
            self.uv.append(np.asarray(uv, np.float32))
        self.i.append(np.asarray(idx, np.uint32) + self.nv)
        self.nv += len(p)

    def empty(self):
        return self.nv == 0

    def arrays(self):
        out = dict(p=np.concatenate(self.p), n=np.concatenate(self.n), c=np.concatenate(self.c), i=np.concatenate(self.i))
        if self.uv:
            out["uv"] = np.concatenate(self.uv)
        return out


def gl(x, y, z):
    """lokal (Ost, Nord, Höhe NN) → glTF (x, y oben, z Süden)"""
    return np.column_stack([x, np.asarray(z) - H0, -np.asarray(y)])


def tri_normal(a, b, c):
    n = np.cross(b - a, c - a)
    L = np.linalg.norm(n)
    return n / L if L > 0 else np.array([0, 1, 0], np.float32)


def hexcol(s, default):
    try:
        s = s.lstrip("#")
        return tuple(int(s[k:k + 2], 16) / 255 for k in (0, 2, 4))
    except Exception:
        return default


def pick(seed, options):
    h = int(hashlib.md5(seed.encode()).hexdigest()[:8], 16)
    return options[h % len(options)]


def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ---------------------------------------------------------------- Straßen
ROAD_W = {"motorway": 11.0, "trunk": 9.0, "primary": 8.0, "secondary": 7.5, "tertiary": 6.5, "residential": 5.5,
          "living_street": 5.0, "unclassified": 5.0, "service": 3.5, "pedestrian": 4.0, "track": 3.0, "footway": 2.0,
          "sidewalk": 2.0, "crosswalk": 3.0, "cycleway": 2.0, "path": 1.6, "steps": 2.0, "bridleway": 1.6, "unknown": 4.0}
ROAD_RANK = {"motorway": 6, "trunk": 5, "primary": 5, "secondary": 4, "tertiary": 3, "residential": 2,
             "unclassified": 2, "living_street": 2, "service": 1, "pedestrian": 1}
ASPHALT = (0.33, 0.33, 0.34)
PFLASTER = (0.52, 0.49, 0.45)
FELDWEG = (0.58, 0.53, 0.43)
GLEIS = (0.40, 0.37, 0.34)
WASSER = (0.24, 0.36, 0.42)
BETON = (0.66, 0.65, 0.62)
GEHWEG = (0.53, 0.52, 0.50)
BORD = (0.64, 0.63, 0.61)


def runs(mask):
    """zusammenhängende True-Abschnitte als (Anfang, Ende exklusiv), mindestens 2 Punkte"""
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            if j - i >= 2:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def flags_whole(row, key, flag):
    for r in row.get(key) or []:
        if flag in (r.get("values") or []) and not r.get("between"):
            return True
    return False


def ribbon(mesh, xy, z, w, col, surf=None, lift=0.0):
    """Band der Breite w entlang der Linie xy (N×2). Mit surf: jede Kante auf Geländehöhe + lift
    (z ist dann eine Maske: NaN = Gelände folgen, sonst feste Höhe, z. B. auf Brücken)."""
    if len(xy) < 2:
        return
    d = np.diff(xy, axis=0)
    L = np.linalg.norm(d, axis=1, keepdims=True)
    L[L == 0] = 1
    t = d / L
    tv = np.vstack([t[:1], (t[:-1] + t[1:]) / 2, t[-1:]])
    tv /= np.maximum(np.linalg.norm(tv, axis=1, keepdims=True), 1e-9)
    nrm = np.column_stack([-tv[:, 1], tv[:, 0]])
    # Gehrung an Knicken begrenzen
    k = np.ones(len(xy))
    k[1:-1] = 1 / np.clip(np.einsum("ij,ij->i", tv[1:-1], t[:-1]), 0.5, 1)
    left = xy + nrm * (w / 2) * k[:, None]
    right = xy - nrm * (w / 2) * k[:, None]
    n = len(xy)
    if surf is not None:
        zl, zr = surf(left[:, 0], left[:, 1]) + lift, surf(right[:, 0], right[:, 1]) + lift
        if z is not None:
            fix = ~np.isnan(z)
            zl = np.where(fix, z, zl)
            zr = np.where(fix, z, zr)
    else:
        zl = zr = z
    P = np.vstack([gl(left[:, 0], left[:, 1], zl), gl(right[:, 0], right[:, 1], zr)])
    a = np.arange(n - 1)
    idx = np.column_stack([a, n + a, a + 1, n + a, n + a + 1, a + 1]).ravel()
    mesh.add(P, (0, 1, 0), col, idx)
    return left, right, zl, zr


def deck(mesh, left, right, zl, zr, col, depth=1.1):
    """Unterseite und Seitenflächen einer Brückenplatte unter einem Band."""
    n = len(left)
    if n < 2:
        return
    a = np.arange(n - 1)
    P = np.vstack([gl(left[:, 0], left[:, 1], zl - depth), gl(right[:, 0], right[:, 1], zr - depth)])
    mesh.add(P, (0, -1, 0), col, np.column_stack([a, a + 1, n + a, n + a, a + 1, n + a + 1]).ravel())
    for e, z, sgn in ((left, zl, 1), (right, zr, -1)):
        d = np.gradient(e, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        nr = sgn * np.column_stack([-d[:, 1], d[:, 0]])          # nach außen (lokal)
        N = np.column_stack([nr[:, 0], np.zeros(n), -nr[:, 1]])
        P = np.vstack([gl(e[:, 0], e[:, 1], z), gl(e[:, 0], e[:, 1], z - depth)])
        idx = (np.column_stack([a, a + 1, n + a + 1, a, n + a + 1, n + a]) if sgn > 0 else
               np.column_stack([a, n + a, a + 1, a + 1, n + a, n + a + 1]))
        mesh.add(P, np.vstack([N, N]), col, idx.ravel())


def piers(mesh, xy, z, ground, w, col, step=32.0):
    """Pfeiler unter Brücken, wo die Fahrbahn mehr als 3 m über dem Gelände liegt."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    if s[-1] < 20:
        return
    for a in np.arange(step / 2, s[-1] - 4, step):
        px, py = np.interp(a, s, xy[:, 0]), np.interp(a, s, xy[:, 1])
        zt, zg = np.interp(a, s, z) - 1.1, np.interp(a, s, ground) - 1.0
        if zt - zg < 3.0:
            continue
        k = min(len(xy) - 2, int(np.searchsorted(s, a)))
        d = xy[k + 1] - xy[k]
        d = d / max(np.hypot(*d), 1e-9)
        nrm = np.array([-d[1], d[0]])
        hx, hy = d * 0.9, nrm * max(1.2, w * 0.3)
        c = np.array([px, py])
        ring = [c - hx - hy, c + hx - hy, c + hx + hy, c - hx + hy, c - hx - hy]
        wall_quads(mesh, ring, zg, lambda p, zt=zt: zt, col)


def dashes(mesh, xy, surf, lift, w, col, on=3.0, period=9.0, jtree=None, gap=0.0):
    """Unterbrochene Linie (Mittelmarkierung) als einzelne Rechtecke; mit jtree nicht näher als gap an Kreuzungen."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    if s[-1] < period:
        return
    a = np.arange(period / 2, s[-1] - on, period)
    if jtree is not None:
        c = np.column_stack([np.interp(a + on / 2, s, xy[:, 0]), np.interp(a + on / 2, s, xy[:, 1])])
        a = a[~near_mask(c, jtree, None, gap + on / 2)]
        if len(a) == 0:
            return
    pa = np.column_stack([np.interp(a, s, xy[:, 0]), np.interp(a, s, xy[:, 1])])
    pb = np.column_stack([np.interp(a + on, s, xy[:, 0]), np.interp(a + on, s, xy[:, 1])])
    d = pb - pa
    L = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    nr = np.column_stack([-d[:, 1], d[:, 0]]) / L * (w / 2)
    q = np.stack([pa + nr, pb + nr, pb - nr, pa - nr], 1).reshape(-1, 2)
    z = surf(q[:, 0], q[:, 1]) + lift
    k = np.arange(len(a)) * 4
    idx = np.column_stack([k, k + 2, k + 1, k, k + 3, k + 2]).ravel()
    mesh.add(gl(q[:, 0], q[:, 1], z), (0, 1, 0), col, idx)


def ranges(r, flag, sign):
    """Abschnitte [a, b] (0..1 entlang des Segments) mit Brücke (sign=+1) bzw. Tunnel (sign=-1)."""
    out = []
    for f in r.get("road_flags") or []:
        if flag in (f.get("values") or []):
            out.append(tuple(f.get("between") or (0.0, 1.0)))
    for lv in r.get("level_rules") or []:
        v = lv.get("value") or 0
        if v * sign > 0:
            out.append(tuple(lv.get("between") or (0.0, 1.0)))
    return out


def profile(r, g, surf):
    """Linie in 8-m-Schritten, feste Höhen auf Brücken (sonst NaN) und Teilstücke ohne Tunnel."""
    gs = shapely.segmentize(g, 8.0)
    xy = np.asarray(gs.coords)[:, :2]
    L = g.length
    br = ranges(r, "is_bridge", +1)
    tu = ranges(r, "is_tunnel", -1)
    # Brücken- und Tunnelenden als Stützpunkte einfügen
    cuts = sorted({c for a, b in br + tu for c in (a, b) if 0 < c < 1})
    if cuts:
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]) / max(L, 1e-9)
        s_all = np.unique(np.concatenate([s, cuts]))
        xy = np.column_stack([np.interp(s_all, s, xy[:, 0]), np.interp(s_all, s, xy[:, 1])])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]) / max(L, 1e-9)
    zf = np.full(len(xy), np.nan)
    ground = surf(xy[:, 0], xy[:, 1])
    for a, b in br:
        pad = 6.0 / max(L, 1)            # Widerlager etwas außerhalb des markierten Abschnitts
        a2, b2 = max(0.0, a - pad), min(1.0, b + pad)
        za, zb = np.interp(a2, s, ground), np.interp(b2, s, ground)
        m = (s >= a2) & (s <= b2)
        lin = za + (zb - za) * (s[m] - a2) / max(b2 - a2, 1e-9)
        zf[m] = np.maximum(lin, ground[m] + 0.25)
    keep = np.ones(len(xy), bool)
    for a, b in tu:
        keep &= ~((s > a + 1e-6) & (s < b - 1e-6))
    pieces, cur = [], []
    for k in range(len(xy)):
        if keep[k]:
            cur.append(k)
        elif cur:
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    return [(xy[p], zf[p]) for p in pieces if len(p) >= 2], bool(br)


def speed_max(r):
    """Höchstgeschwindigkeit (km/h), die den größten Teil des Abschnitts abdeckt, ohne zeitliche Regeln; sonst None."""
    best = None
    for sl in r.get("speed_limits") or []:
        mx = sl.get("max_speed") or {}
        if sl.get("when") or mx.get("value") is None:
            continue
        v = mx["value"] * (1.609 if mx.get("unit") == "mph" else 1.0)
        a0, a1 = sl.get("between") or (0.0, 1.0)
        if best is None or a1 - a0 > best[0]:
            best = (a1 - a0, v)
    return best[1] if best else None


def junction_points(items):
    """Knoten mit mindestens drei Straßenarmen (Kfz-Straßen) als Punkte."""
    deg, pos = defaultdict(int), {}
    for r, g, sub, cls in items:
        if sub != "road" or cls not in CAR_CLASSES:
            continue
        cons = sorted((c["at"], c["connector_id"]) for c in (r.get("connectors") or []))
        for (a0, c0), (a1, c1) in zip(cons, cons[1:]):
            if c0 == c1:
                continue
            deg[c0] += 1
            deg[c1] += 1
            pos[c0] = g.interpolate(a0, normalized=True).coords[0][:2]
            pos[c1] = g.interpolate(a1, normalized=True).coords[0][:2]
    return [pos[c] for c, n in deg.items() if n >= 3]


def near_mask(xy, tree, pts, d):
    """True für Punkte von xy, die näher als d an einem der Punkte pts liegen."""
    if tree is None or len(xy) == 0:
        return np.zeros(len(xy), bool)
    idx = tree.query_nearest([Point(p) for p in xy], max_distance=d, return_distance=False, all_matches=False)
    m = np.zeros(len(xy), bool)
    m[idx[0]] = True
    return m


def solid_line(mesh, xy, surf, lift, width, col, offset, jtree, jpts, gap, step=4.0):
    """Durchgezogene Linie im Abstand offset (links positiv) neben der Mittellinie xy, an Kreuzungen unterbrochen."""
    ln = LineString(xy)
    off = ln.offset_curve(offset) if offset else ln
    for part in getattr(off, "geoms", [off]):
        if part.is_empty or part.length < 2:
            continue
        q = np.asarray(shapely.segmentize(part, step).coords)[:, :2]
        keep = ~near_mask(q, jtree, jpts, gap)
        for i0, i1 in runs(keep):
            if i1 - i0 >= 2:
                ribbon(mesh, q[i0:i1], None, width, col, surf, lift)


INNER_KLASSEN = {"trunk", "primary", "secondary", "tertiary", "residential", "unclassified"}
GEHWEG_BREITE = {"trunk": 2.5, "primary": 2.5, "secondary": 2.5, "tertiary": 2.2, "residential": 1.8, "unclassified": 1.8}


def build_roads(rows, surf, tiles, T, bpts):
    """Fahrbahnen, Gleise, Brücken und Markierungen; sammelt die Linien für Gehwege (WALK) und Schnittflächen (CUT).
    Innerorts: Tempolimit bis 60 km/h, ohne Angabe mindestens drei Gebäude im Umkreis von 40 m.
    Markierung: Leitlinie auf Straßen ab Kreisstraße (innerorts 3 m Strich / 6 m Lücke, außerorts 6 m / 12 m),
    außerorts Randlinien; beide 12 m bzw. 15 m vor Kreuzungen unterbrochen."""
    items = []
    for r in rows:
        g = to_local(wkb.loads(r["geometry"]))
        if g.geom_type != "LineString" or g.length < 0.5:
            continue
        items.append((r, g, r.get("subtype"), r.get("class") or "unknown"))
    jpts = junction_points(items)
    jtree = shapely.STRtree([Point(p) for p in jpts]) if jpts else None
    btree = shapely.STRtree([Point(p) for p in bpts]) if len(bpts) else None
    graph_edges, walk, cut = [], [], []
    for r, g, sub, cls in items:
        mid = g.interpolate(0.5, normalized=True)
        key = (int(math.floor(mid.x / T)), int(math.floor(mid.y / T)))
        if sub == "road":
            graph_edges.append((r, g, cls))         # Befahrbarkeit für Busse entscheidet der Router
        pieces, has_bridge = profile(r, g, surf)
        m = tiles[key]["farbig"]
        if sub == "rail":
            if cls in ("standard_gauge", "narrow_gauge", "light_rail", "tram", "unknown"):
                for xy, zf in pieces:
                    L_, R_, zl, zr = ribbon(m, xy, zf + 0.20, 3.4, GLEIS, surf, 0.20)
                    for i0, i1 in runs(~np.isnan(zf)):
                        deck(m, L_[i0:i1], R_[i0:i1], zl[i0:i1], zr[i0:i1], BETON, 1.6)
                        piers(m, xy[i0:i1], zf[i0:i1], surf(xy[i0:i1, 0], xy[i0:i1, 1]), 3.4, BETON)
                    if np.all(np.isnan(zf)):
                        cut.append((LineString(xy), 3.4))
                    for off in (-0.72, 0.72):
                        ln = LineString(xy).offset_curve(off)
                        if ln.is_empty or ln.geom_type != "LineString":
                            continue
                        q = np.asarray(ln.coords)
                        zq = np.interp(np.linspace(0, 1, len(q)), np.linspace(0, 1, len(zf)), zf) + 0.37
                        ribbon(m, q, zq, 0.10, (0.22, 0.21, 0.20), surf, 0.37)
            continue
        if sub != "road":
            continue
        w = ROAD_W.get(cls, 4.0)
        surfv = [x.get("value") for x in (r.get("road_surface") or [])]
        col = ASPHALT
        if cls in ("footway", "pedestrian", "living_street", "steps") or any(v in ("paving_stones", "sett", "cobblestone") for v in surfv if v):
            col = PFLASTER
        if cls in ("track", "path", "bridleway") or any(v in ("gravel", "dirt", "unpaved", "ground", "grass", "compacted", "fine_gravel") for v in surfv if v):
            col = FELDWEG
        rank = ROAD_RANK.get(cls, 0)
        lift = 0.12 + 0.02 * rank
        vmax = speed_max(r)
        if vmax is not None:
            inner = vmax <= 60
        else:
            inner = btree is not None and len(btree.query(mid.buffer(40.0))) >= 3
        link = any("is_link" in (f.get("values") or []) for f in (r.get("road_flags") or []))
        for xy, zf in pieces:
            L_, R_, zl, zr = ribbon(m, xy, zf + 0.02 * rank, w, col, surf, lift)
            for i0, i1 in runs(~np.isnan(zf)):
                deck(m, L_[i0:i1], R_[i0:i1], zl[i0:i1], zr[i0:i1], BETON, 1.1 if w > 3 else 0.5)
                piers(m, xy[i0:i1], zf[i0:i1], surf(xy[i0:i1, 0], xy[i0:i1, 1]), w, BETON)
            ground = np.all(np.isnan(zf))
            if ground:
                tiles[key]["roads"].append((xy, w))
                if cls in CAR_CLASSES or cls == "pedestrian":
                    cut.append((LineString(xy), w))
                if inner and cls in INNER_KLASSEN and not link:
                    walk.append((LineString(xy), w, GEHWEG_BREITE[cls]))
            if rank >= 3 and w >= 6.5 and ground and not link:
                on, per = (3.0, 9.0) if inner else (6.0, 18.0)
                dashes(m, xy, surf, lift + 0.03, 0.12, WEISS, on, per, jtree, 12.0)
                if not inner:
                    for sgn in (1, -1):
                        solid_line(m, xy, surf, lift + 0.03, 0.15, WEISS, sgn * (w / 2 - 0.35), jtree, jpts, 15.0)
    return graph_edges, walk, cut


# ---------------------------------------------------------------- Gebäude
FASSADE = [(0.93, 0.91, 0.86), (0.95, 0.94, 0.90), (0.90, 0.86, 0.78), (0.88, 0.88, 0.86), (0.92, 0.88, 0.80),
           (0.86, 0.84, 0.80), (0.94, 0.90, 0.84), (0.83, 0.80, 0.74)]
ZIEGEL = [(0.56, 0.23, 0.15), (0.47, 0.20, 0.15), (0.60, 0.30, 0.20), (0.36, 0.31, 0.29), (0.52, 0.26, 0.18)]
SMALL = {"garage", "garages", "carport", "shed", "hut", "roof", "kiosk", "toilets", "service", "transformer_tower"}
FLAT_CLS = {"commercial", "industrial", "retail", "warehouse", "office", "school", "university", "hospital", "supermarket",
            "parking", "hangar", "manufacture", "factory", "train_station", "sports_hall", "public", "civic", "college"}
GABLE_SHAPES = {"gabled", "hipped", "half-hipped", "half_hipped", "pyramidal", "gambrel", "mansard", "saltbox", "round", "skillion"}
# Die Kartendaten nennen Farben als Grundfarbnamen (rot, schwarz, grün …): auf übliche Baustofffarben abbilden
DACH_FARBE = {"#FF0000": (0.60, 0.27, 0.18), "#000000": (0.22, 0.22, 0.24), "#8B4513": (0.45, 0.25, 0.17),
              "#778899": (0.40, 0.42, 0.45), "#FFFFFF": (0.78, 0.78, 0.76), "#008000": (0.36, 0.52, 0.43),
              "#808080": (0.45, 0.45, 0.45)}
WAND_FARBE = {"#FFFFFF": (0.93, 0.92, 0.89), "#FFFF00": (0.93, 0.86, 0.60), "#778899": (0.64, 0.66, 0.68),
              "#008000": (0.66, 0.74, 0.62), "#8B4513": (0.64, 0.47, 0.34), "#0000FF": (0.62, 0.70, 0.80),
              "#FFC0CB": (0.93, 0.81, 0.80), "#FFA500": (0.92, 0.74, 0.48), "#FF0000": (0.64, 0.32, 0.25),
              "#808080": (0.66, 0.66, 0.65)}


def material_col(value, table, default):
    if not value:
        return default
    v = value.upper()
    if v in table:
        return table[v]
    c = hexcol(v, default)
    return tuple(0.5 * a + 0.5 * b for a, b in zip(c, default))      # unbekannte Farbe abmildern


def wall_quads(mesh, ring, zb, zt_fn, col, uv=False):
    """Wandflächen entlang eines Rings; mit uv: Fassadenkoordinaten in Metern für die Fenster im Betrachter."""
    pts = np.asarray(ring)[:-1]
    n = len(pts)
    u0 = 0.0
    for a in range(n):
        p0, p1 = pts[a], pts[(a + 1) % n]
        e = p1 - p0
        L = np.hypot(*e)
        if L < 0.05:
            continue
        nrm = np.array([e[1] / L, 0, e[0] / L])        # außen bei Ring gegen den Uhrzeigersinn: (dy, -dx) → glTF (x, ., -y)
        t0, t1 = zt_fn(p0), zt_fn(p1)
        P = np.vstack([gl([p0[0], p1[0]], [p0[1], p1[1]], [zb, zb]), gl([p1[0], p0[0]], [p1[1], p0[1]], [t1, t0])])
        if uv:
            mesh.add(P, nrm, col, [0, 1, 2, 0, 2, 3], [[u0, 0], [u0 + L, 0], [u0 + L, t1 - zb], [u0, t0 - zb]])
            u0 += L
        else:
            mesh.add(P, nrm, col, [0, 1, 2, 0, 2, 3])


def cap(mesh, poly, z_fn, col):
    """Dachfläche (ebene Teilflächen) mit Earcut, Höhe je Punkt aus z_fn."""
    polys = poly.geoms if isinstance(poly, MultiPolygon) else [poly]
    for pg in polys:
        if pg.is_empty or pg.area < 0.2:
            continue
        pg = shapely.geometry.polygon.orient(pg, 1.0)
        rings = [np.asarray(pg.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in pg.interiors]
        verts = np.vstack(rings)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        try:
            tri = earcut.triangulate_float64(verts, ends)
        except Exception:
            continue
        if len(tri) == 0:
            continue
        z = np.array([z_fn(v) for v in verts])
        P = gl(verts[:, 0], verts[:, 1], z)
        a, b, c = P[tri[0]], P[tri[1]], P[tri[2]]
        nrm = tri_normal(a, b, c)
        if nrm[1] < 0:
            tri = tri.reshape(-1, 3)[:, ::-1].ravel()
            nrm = -nrm
        mesh.add(P, nrm, col, tri)


def build_building(mesh, fassade, r, surf):
    g = to_local(wkb.loads(r["geometry"]))
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda q: q.area)
    if g.geom_type != "Polygon" or g.area < 4 or r.get("is_underground"):
        return
    g = shapely.geometry.polygon.orient(g.simplify(0.25), 1.0)
    if not g.is_valid or g.is_empty or g.geom_type != "Polygon":
        return
    ext = np.asarray(g.exterior.coords)[:, :2]
    zg = surf(ext[:, 0], ext[:, 1])
    zb, zm = zg.min() - 0.4, zg.mean()
    cls = (r.get("class") or r.get("subtype") or "").lower()
    area = g.area
    seed = r["id"]
    floors, height, rshape = r.get("num_floors"), r.get("height"), (r.get("roof_shape") or "").lower()
    mrr = g.minimum_rotated_rectangle
    mc = np.asarray(mrr.exterior.coords)[:4]
    e1, e2 = mc[1] - mc[0], mc[2] - mc[1]
    L1, L2 = np.hypot(*e1), np.hypot(*e2)
    u = (e1 / L1) if L1 >= L2 else (e2 / L2)
    v = np.array([-u[1], u[0]])
    half = min(L1, L2) / 2
    rect_fill = area / max(mrr.area, 1e-6)
    small = area < 25 or cls in SMALL
    gable = (not small and area < 450 and cls not in FLAT_CLS and len(g.interiors) == 0 and rect_fill > 0.72
             and half < 9.5 and (not rshape or rshape in GABLE_SHAPES))
    if rshape == "flat":
        gable = False
    if cls in ("church", "chapel", "cathedral"):
        gable = len(g.interiors) == 0 and rect_fill > 0.6
    pitch = math.radians(45 if cls in ("church", "chapel", "cathedral") else 38)
    roof_h = half * math.tan(pitch) if gable else 0.0
    if height:
        eave = max(2.2, float(height) - (min(roof_h, float(height) * 0.45) if gable else 0))
        if gable:
            roof_h = min(roof_h, float(height) - eave)
    elif floors:
        eave = float(floors) * 2.9 + 0.4
    elif small:
        eave = 2.5
    elif cls in ("industrial", "warehouse", "manufacture", "factory", "hangar"):
        eave = 8.0
    elif cls in ("church", "chapel", "cathedral"):
        eave = 11.0
    elif cls in FLAT_CLS or area > 450:
        eave = 10.0
    else:
        eave = 6.2
    ze = zm + eave
    wall_c = material_col(r.get("facade_color"), WAND_FARBE, (0.78, 0.79, 0.80) if cls in ("industrial", "warehouse", "manufacture") else pick(seed, FASSADE))
    if small:
        wall_c = (0.70, 0.69, 0.67)
    no_win = {"garage", "garages", "roof", "carport", "greenhouse", "industrial", "warehouse", "manufacture", "factory",
              "hangar", "barn", "farm_auxiliary", "silo", "storage_tank", "transformer_tower", "parking"}
    walls, wuv = (mesh, False) if small or cls in no_win else (fassade, True)
    if not gable:
        roof_c = material_col(r.get("roof_color"), DACH_FARBE, (0.42, 0.42, 0.42) if not small else (0.38, 0.37, 0.36))
        wall_quads(walls, g.exterior.coords, zb, lambda p: ze, wall_c, wuv)
        for hole in g.interiors:
            wall_quads(walls, list(hole.coords)[::-1] if shapely.LinearRing(hole).is_ccw else hole.coords, zb, lambda p: ze, wall_c, wuv)
        cap(mesh, g, lambda p: ze, roof_c)
        return
    c0 = np.asarray(mrr.centroid.coords[0])
    k = math.tan(pitch)
    hz = lambda p: ze + max(0.0, min(roof_h, k * (half - abs(float(np.dot(np.asarray(p[:2]) - c0, v))))))
    # Ring an der Firstlinie teilen, damit die Giebelspitze in der Wand liegt
    ring = np.asarray(g.exterior.coords)[:, :2]
    pts = []
    for a in range(len(ring) - 1):
        p0, p1 = ring[a], ring[a + 1]
        pts.append(p0)
        d0, d1 = np.dot(p0 - c0, v), np.dot(p1 - c0, v)
        if d0 * d1 < 0:
            pts.append(p0 + (p1 - p0) * d0 / (d0 - d1))
    pts.append(pts[0])
    wall_quads(walls, pts, zb, hz, wall_c, wuv)
    roof_c = material_col(r.get("roof_color"), DACH_FARBE, pick(seed[::-1], ZIEGEL))
    big = 200.0
    pa = Polygon([c0 + u * big, c0 - u * big, c0 - u * big + v * big, c0 + u * big + v * big])
    pb = Polygon([c0 + u * big, c0 - u * big, c0 - u * big - v * big, c0 + u * big - v * big])
    poly = Polygon(pts)
    for half_poly in (poly.intersection(pa), poly.intersection(pb)):
        if not half_poly.is_empty:
            cap(mesh, half_poly, hz, roof_c)


# ---------------------------------------------------------------- Gelände und Textur
LANDCOVER = {"forest": (66, 92, 52), "shrub": (98, 116, 68), "grass": (122, 146, 82), "crop": (176, 170, 112),
             "barren": (160, 150, 130), "urban": (130, 131, 120), "wetland": (100, 120, 90), "moss": (110, 130, 90)}
LANDUSE = {"residential": (130, 140, 104), "industrial": (138, 136, 130), "commercial": (144, 140, 132),
           "retail": (144, 140, 132), "farmland": (180, 172, 112), "meadow": (128, 152, 86), "grass": (126, 150, 86),
           "forest": (64, 90, 50), "wood": (64, 90, 50), "orchard": (110, 140, 76), "vineyard": (120, 140, 80),
           "allotments": (122, 140, 84), "cemetery": (106, 128, 82), "park": (112, 146, 80), "garden": (112, 146, 80),
           "recreation_ground": (120, 150, 84), "pitch": (98, 142, 76), "playground": (150, 140, 110),
           "school": (140, 140, 120), "parking": (116, 116, 118), "railway": (124, 118, 108), "quarry": (170, 160, 140),
           "construction": (160, 150, 130), "brownfield": (150, 140, 120), "farmyard": (160, 150, 128),
           "village_green": (126, 150, 86), "stadium": (110, 140, 80), "golf_course": (110, 150, 80)}
TEX = 1024


def terrain_tile(mesh, key, T, dem, G, water):
    x0, y0 = key[0] * T, key[1] * T
    n = int(round(T / G)) + 1
    xs = np.linspace(x0, x0 + T, n)
    ys = np.linspace(y0, y0 + T, n)
    X, Y = np.meshgrid(xs, ys)
    Z = dem(X.ravel(), Y.ravel())
    for pg, lvl in water:                     # Gelände unter Seen/Flüssen unter die Wasserfläche legen
        inside = shapely.contains_xy(pg, X.ravel(), Y.ravel())
        if inside.any():
            Z = np.where(inside, np.minimum(Z, (lvl if lvl is not None else Z + 0.35) - 1.2), Z)
    P = gl(X.ravel(), Y.ravel(), Z)
    Zg = Z.reshape(n, n)
    dzdx = np.gradient(Zg, G, axis=1)
    dzdy = np.gradient(Zg, G, axis=0)
    N = np.column_stack([-dzdx.ravel(), np.ones(n * n), dzdy.ravel()])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    uv = np.column_stack([(X.ravel() - x0) / T, 1 - (Y.ravel() - y0) / T])
    jj, ii = np.meshgrid(np.arange(n - 1), np.arange(n - 1), indexing="ij")
    a = (jj * n + ii).ravel()
    idx = np.column_stack([a, a + 1, a + n, a + 1, a + n + 1, a + n]).ravel()
    mesh.p.append(P.astype(np.float32))
    mesh.n.append(N.astype(np.float32))
    mesh.c.append(np.ones_like(P, np.float32))
    mesh.uv.append(uv.astype(np.float32))
    mesh.i.append(np.asarray(idx, np.uint32) + mesh.nv)
    mesh.nv += len(P)


def texture_tile(key, T, layers):
    x0, y0 = key[0] * T, key[1] * T
    im = Image.new("RGB", (TEX, TEX), (130, 150, 88))
    d = ImageDraw.Draw(im)
    s = TEX / T

    def px(c):
        c = np.asarray(c)[:, :2]
        return [((x - x0) * s, (y0 + T - y) * s) for x, y in c]

    clip = box(x0 - 20, y0 - 20, x0 + T + 20, y0 + T + 20)
    for geoms, color_of, width in layers:
        if not geoms:
            continue
        tree = shapely.STRtree([g for g, _ in geoms])
        for k in sorted(tree.query(clip)):
            g, info = geoms[k]
            col = color_of(info)
            if col is None:
                continue
            gi = g.intersection(clip)
            parts = getattr(gi, "geoms", [gi])
            for q in parts:
                if q.is_empty:
                    continue
                if q.geom_type == "Polygon":
                    d.polygon(px(q.exterior.coords), fill=col)
                    for h in q.interiors:
                        d.polygon(px(h.coords), fill=(126, 148, 86))
                elif q.geom_type == "LineString" and width:
                    d.line(px(q.coords), fill=col, width=max(1, int(round(width(info) * s))))
    # leichte Körnung gegen flache Flächen
    a = np.asarray(im).astype(np.int16)
    rng = np.random.default_rng((key[0] + 500) * 1000 + key[1] + 500)
    a += rng.integers(-6, 7, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- glTF
def write_gltf(path, prims, tex_jpeg, embed):
    """prims: Liste (Material, Arrays); Materialien: gelaende (Textur), farbig (Vertexfarben), wasser."""
    bin_parts, views, accs, meshes_p = [], [], [], []

    def add_view(arr, target=None):
        b = arr.tobytes()
        off = sum(len(x) for x in bin_parts)
        pad = (-off) % 4
        if pad:
            bin_parts.append(b"\0" * pad)
            off += pad
        bin_parts.append(b)
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(b)}
        if target:
            v["target"] = target
        views.append(v)
        return len(views) - 1

    def add_acc(arr, typ, comp, target, minmax=False):
        vi = add_view(arr, target)
        a = {"bufferView": vi, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"] = arr.min(axis=0).tolist()
            a["max"] = arr.max(axis=0).tolist()
        accs.append(a)
        return len(accs) - 1

    mats = {"gelaende": 0, "farbig": 1, "wasser": 2, "fassade": 3}
    for mat, A in prims:
        attrs = {"POSITION": add_acc(A["p"], "VEC3", 5126, 34962, True), "NORMAL": add_acc(A["n"], "VEC3", 5126, 34962)}
        if mat in ("gelaende", "fassade"):
            attrs["TEXCOORD_0"] = add_acc(A["uv"], "VEC2", 5126, 34962)
        if mat != "gelaende":
            attrs["COLOR_0"] = add_acc(srgb2lin(A["c"]).astype(np.float32), "VEC3", 5126, 34962)
        ind = add_acc(A["i"].astype(np.uint32), "SCALAR", 5125, 34963)
        meshes_p.append({"attributes": attrs, "indices": ind, "material": mats[mat]})
    img_view = add_view(np.frombuffer(tex_jpeg, np.uint8)) if tex_jpeg else None
    blob = b"".join(bin_parts)
    blob += b"\0" * ((-len(blob)) % 4)
    doc = {
        "asset": {"version": "2.0", "generator": "Coburg welt_bauen.py",
                  "copyright": "Kartendaten © OpenStreetMap-Mitwirkende (ODbL), Overture Maps Foundation; Gelände: Mapzen/Tilezen Terrain Tiles"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": os.path.basename(path)}],
        "meshes": [{"primitives": meshes_p}],
        "materials": [
            {"name": "Gelaende", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 1}} if tex_jpeg
            else {"name": "Gelaende", "pbrMetallicRoughness": {"baseColorFactor": [0.25, 0.32, 0.15, 1], "metallicFactor": 0, "roughnessFactor": 1}},
            {"name": "Farbig", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.85}},
            {"name": "Wasser", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.15}},
            {"name": "Fassade", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.85},
             "extras": {"uv": "Meter entlang der Wand / über dem Wandfuß, für Fenster"}},
        ],
        "accessors": accs, "bufferViews": views,
        "buffers": [{"byteLength": len(blob)}],
    }
    if tex_jpeg:
        doc["images"] = [{"bufferView": img_view, "mimeType": "image/jpeg"}]
        doc["textures"] = [{"source": 0, "sampler": 0}]
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
    if embed:
        doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(blob).decode()
        with open(path, "w") as f:
            json.dump(doc, f, separators=(",", ":"))
        return
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((-len(js)) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(blob), 0x004E4942) + blob)


# ---------------------------------------------------------------- Haltestellen und Linien
def stop_mesh(mesh, x, y, z, ang):
    """Haltestellenmast mit gelbem H-Schild (grün umrandet)."""
    pole = []
    r, h = 0.04, 2.6
    for k in range(6):
        a0, a1 = 2 * math.pi * k / 6, 2 * math.pi * (k + 1) / 6
        q = np.array([[x + r * math.cos(a0), y + r * math.sin(a0), z], [x + r * math.cos(a1), y + r * math.sin(a1), z],
                      [x + r * math.cos(a1), y + r * math.sin(a1), z + h], [x + r * math.cos(a0), y + r * math.sin(a0), z + h]])
        nm = (math.cos((a0 + a1) / 2), 0, -math.sin((a0 + a1) / 2))
        mesh.add(gl(q[:, 0], q[:, 1], q[:, 2]), nm, (0.55, 0.56, 0.57), [0, 1, 2, 0, 2, 3])
    # Schild: Scheibe quer zur Straße, beidseitig
    cx, cy, cz = x, y, z + h + 0.1
    for rad, col, off in ((0.42, (0.10, 0.48, 0.25), 0.0), (0.36, (0.98, 0.80, 0.10), 0.01)):
        for side in (1, -1):
            ring = [(cx + side * off * math.cos(ang) - rad * math.sin(ang) * math.cos(t),
                     cy + side * off * math.sin(ang) + rad * math.cos(ang) * math.cos(t), cz + rad * math.sin(t))
                    for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
            q = np.vstack([[cx + side * off * math.cos(ang), cy + side * off * math.sin(ang), cz], ring])
            idx = []
            for k in range(24):
                idx += [0, 1 + k, 1 + (k + 1) % 24] if side > 0 else [0, 1 + (k + 1) % 24, 1 + k]
            mesh.add(gl(q[:, 0], q[:, 1], q[:, 2]), (side * math.cos(ang), 0, -side * math.sin(ang)), col, idx)


def eid(e):
    return e[0] if isinstance(e, tuple) else e


def dijkstra(adj, a, b, ban=None):
    """kürzester Weg; ban: Kante, über die der Bus angekommen ist (darf nicht sofort zurück befahren werden)"""
    dist, prev, pq_ = {a: 0.0}, {}, [(0.0, a)]
    while pq_:
        d, u = heapq.heappop(pq_)
        if u == b:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, w, e in adj[u]:
            if u == a and ban is not None and eid(e) == ban:
                continue
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v], prev[v] = nd, (u, e)
                heapq.heappush(pq_, (nd, v))
    if b not in dist:
        return None
    path, u = [], b
    while u != a:
        u, e = prev[u]
        path.append(e)
    return path[::-1]


COST = {"pedestrian": 1.3, "motorway": 9.0, "trunk": 0.85, "primary": 0.9, "secondary": 1.0, "tertiary": 1.1, "residential": 1.5,
        "unclassified": 1.3, "living_street": 3.0, "service": 2.5, "unknown": 2.0}

# ---------------------------------------------------------------- echte Linien (VGN-Fahrplan) und Betriebshof
FAHRPLAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fahrplan", "fahrplan.json")
LINIEN_FARBE = {"1452": "#d8262e", "1403": "#1f6fd1", "1475": "#2e9d4f", "1481": "#ef8a17", "1482": "#8e44ad"}
BBOX = (10.90, 50.225, 11.16, 50.36)          # Kartengebiet (Länge, Breite)
# Betriebshof: frei gewählte Fläche ohne Gebäude, Straßen, Gleise und Gewässer, rund 270 m südwestlich vom
# Bahnhofsplatz Rödental an der Zufahrt zum großen Parkplatz (Suche in den Kartendaten, lange Seite an der Straße).
# Der echte Standort des Betreibers ist nicht bekannt.
BETRIEBSHOF = {"name": "Betriebshof Rödental", "x": 4507.75, "y": 3204.52, "winkel": -58.2, "laenge": 80.0, "breite": 48.0}


def gtfs_stops_local(fp):
    out = {}
    for sid, h in fp["haltestellen"].items():
        out[sid] = {"name": h["name"], "x": (h["laenge"] - LON0) * KX, "y": (h["breite"] - LAT0) * KY,
                    "innen": BBOX[0] <= h["laenge"] <= BBOX[2] and BBOX[1] <= h["breite"] <= BBOX[3]}
    return out


def _sub(g, t0, t1):
    if t1 - t0 < 0.01:
        q = g.interpolate(t0).coords[0]
        return LineString([q, q])
    return substring(g, t0, t1)


CAR_CLASSES = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street",
               "service", "unknown"}
BUS_MODES = {"bus", "psv"}
ALL_MOTOR = {"motor_vehicle", "vehicle"}
# Iveco Crossway LE 12 m, voll besetzt (für Gewichts-, Höhen- und Breitenbeschränkungen)
BUS_MASSE = {"weight": (18.0, "t"), "height": (3.2, "m"), "width": (2.55, "m"), "length": (12.1, "m"), "axle_load": (11.5, "t")}


def _trifft_bus(vehicle):
    """Gilt eine Regel mit Fahrzeugmaßen (z. B. „über 2,5 t verboten“) für den Bus?"""
    for c in vehicle:
        val, unit = BUS_MASSE.get(c.get("dimension"), (None, None))
        if val is None or c.get("value") is None:
            return False
        v = float(c["value"]) * {"kg": 0.001, "lb": 0.000454, "st": 0.907, "lt": 1.016, "cm": 0.01, "ft": 0.3048,
                                 "in": 0.0254}.get(c.get("unit"), 1.0)
        ok = {"greater_than": val > v, "greater_than_equal": val >= v, "less_than": val < v,
              "less_than_equal": val <= v, "equal": abs(val - v) < 1e-6}.get(c.get("comparison"))
        if not ok:
            return False
    return True


def bus_access(r, cls, t):
    """Darf ein Linienbus den Abschnitt an der Stelle t (0…1 entlang der Geometrie) befahren?
    → (vorwärts, rückwärts, Kostenfaktor). Overture-Zugangsregeln:
    - Einbahnstraßen und ausdrückliche Bus-Sperren gelten streng; Freigaben für Bus/ÖPNV gehen vor (Busspuren,
      Fußgängerzonen mit „Bus frei“, Busbahnhof).
    - Allgemeine Sperren, Gewichts-, Höhen- und Breitengrenzen (nach den Maßen des Busses) machen den Abschnitt nur
      teuer: Ausnahmen wie „Linienverkehr frei“ fehlen oft in den Daten, und eine echte Haltestelle dahinter zeigt,
      dass der Bus dort fährt. Gibt es einen anderen Weg, meidet der Bus sie.
    - Fußgängerzonen ohne Busfreigabe ebenso (Coburg Theaterplatz).
    - Nur Freigaben mit Zweck (z. B. „Lieferverkehr frei“) und keine allgemeine: gesperrt für alle anderen, also teuer.
    Sonstige Regeln mit Uhrzeit oder Zweck bleiben außen vor."""
    base = 1.0 if cls in CAR_CLASSES else 3.5 if cls == "pedestrian" else 0.0
    fac = {"forward": base, "backward": base}
    bus = {}
    cond_ok = free_ok = False
    for a in r.get("access_restrictions") or []:
        w = a.get("when") or {}
        modes = set(w.get("mode") or [])
        motor = not modes or bool(modes & (ALL_MOTOR | BUS_MODES))
        if any(w.get(k) for k in ("during", "using", "recognized")):
            cond_ok |= a.get("access_type") in ("allowed", "designated") and motor
            continue
        free_ok |= a.get("access_type") in ("allowed", "designated") and motor
        if w.get("vehicle") and not _trifft_bus(w["vehicle"]):
            continue
        btw = a.get("between")
        if btw and not (btw[0] - 1e-6 <= t <= btw[1] + 1e-6):
            continue
        ok = a.get("access_type") in ("allowed", "designated")
        heads = [w["heading"]] if w.get("heading") else ["forward", "backward"]
        for h in heads:
            if modes & BUS_MODES:
                bus[h] = 1.0 if ok else 0.0
            elif not modes or (modes & ALL_MOTOR):
                if ok:
                    if cls in CAR_CLASSES:
                        fac[h] = 1.0
                elif w.get("heading"):
                    fac[h] = 0.0
                else:
                    fac[h] *= 3.0 if w.get("vehicle") else 4.0
    if cond_ok and not free_ok:
        fac = {h: v * 4.0 for h, v in fac.items()}
    f, b = (bus.get(h, fac[h]) for h in ("forward", "backward"))
    return f > 0, b > 0, max(f, b, 1.0)


class Router:
    """Straßengraph für Linienbusse aus den Overture-Abschnitten zwischen Verbindungspunkten, mit Einbahnstraßen und
    Busfreigaben. Alle Wegpunkte werden vorab auf eine Kante gelegt; liegen mehrere auf derselben Kante, wird sie der
    Reihe nach unterteilt (kein Hin und Zurück). adj: Fahrtrichtungen beachtet; adj_all: ohne Einbahnregeln (Notlösung)."""

    def __init__(self, edges):
        self.adj = defaultdict(list)
        self.adj_all = defaultdict(list)
        self.geoms, self.cls, self.ends, self.dirs = [], [], [], []
        for r, g, cls in edges:
            cons = sorted([(c["at"], c["connector_id"]) for c in (r.get("connectors") or [])])
            for (a0, c0), (a1, c1) in zip(cons, cons[1:]):
                fwd, bwd, fac = bus_access(r, cls, (a0 + a1) / 2)
                if not (fwd or bwd):
                    continue
                part = substring(g, a0, a1, normalized=True)
                if part.length > 0:
                    self._edge(c0, c1, part, cls, fwd, bwd, fac)
        self.n0 = len(self.geoms)
        self.tree = shapely.STRtree(self.geoms)
        self.degree = {k: len(v) for k, v in self.adj_all.items()}

    def _edge(self, a, b, geom, cls, fwd=True, bwd=True, fac=1.0):
        ei = len(self.geoms)
        self.geoms.append(geom)
        self.cls.append(cls)
        self.ends.append((a, b))
        self.dirs.append((fwd, bwd, fac))
        w = geom.length * COST.get(cls, 2.0) * fac
        if fwd:
            self.adj[a].append((b, w, ei))
        if bwd:
            self.adj[b].append((a, w, (ei, True)))
        self.adj_all[a].append((b, w * 3.0 if not fwd else w, ei))
        self.adj_all[b].append((a, w * 3.0 if not bwd else w, (ei, True)))

    def snap_all(self, pts, radius=35.0, kmax=4):
        """pts: {Schlüssel: (x, y)} → {Schlüssel: [(Knoten, Strafe)]}: bis zu kmax Straßenstücke in Reichweite
        (das nächste und alle, die höchstens 25 m weiter weg liegen). Welches davon der Bus nimmt, entscheidet erst der
        Linienweg (siehe build_lines). Strafe: Abstand plus Aufschlag für kleine Straßen und Sackgassen."""
        hits = defaultdict(list)
        out = defaultdict(list)
        for key, p in pts.items():
            pt = Point(p)
            cand = list(self.tree.query(pt.buffer(radius)))
            if not cand:
                cand = [int(self.tree.nearest(pt))]

            def score(k):
                a, b = self.ends[k]
                dead = self.degree.get(a, 0) < 2 or self.degree.get(b, 0) < 2
                return (self.geoms[k].distance(pt) + 6.0 * (2 - min(2, ROAD_RANK.get(self.cls[k], 0)))
                        + (20.0 if dead else 0.0))
            cand.sort(key=score)
            d0 = self.geoms[cand[0]].distance(pt)
            keep = [k for k in cand if self.geoms[k].distance(pt) <= d0 + 25.0][:kmax]
            for j, k in enumerate(keep):
                sub = f"{key}#{j}"
                hits[int(k)].append((self.geoms[k].project(pt), sub))
                out[key].append((sub, score(k)))
        nodes = {}
        for k, lst in hits.items():
            a, b = self.ends[k]
            g, cls, (fwd, bwd, fac) = self.geoms[k], self.cls[k], self.dirs[k]
            for adj in (self.adj, self.adj_all):
                adj[a][:] = [x for x in adj[a] if eid(x[2]) != k]
                adj[b][:] = [x for x in adj[b] if eid(x[2]) != k]
            lst.sort()
            prev, pt_ = a, 0.0
            for t, sub in lst:
                if prev != a and t - pt_ < 0.5:
                    nodes[sub] = prev
                    continue
                v = f"_v{k}_{len(nodes)}"
                self._edge(prev, v, _sub(g, pt_, t), cls, fwd, bwd, fac)
                nodes[sub] = v
                prev, pt_ = v, t
            self._edge(prev, b, _sub(g, pt_, g.length), cls, fwd, bwd, fac)
        return {key: [(nodes[sub], pen) for sub, pen in lst] for key, lst in out.items()}

    def coords(self, path):
        out = []
        for e in path:
            rev = isinstance(e, tuple)
            c = list(self.geoms[e[0] if rev else e].coords)
            out += (c[::-1] if rev else c)[0 if not out else 1:]
        return out

    def length(self, path):
        return sum(self.geoms[eid(e)].length for e in path)


def _quad(mesh, pts, col, nrm):
    """Viereck (4×3 lokal: Ost, Nord, Höhe), Vorderseite in Richtung nrm (lokal)."""
    pts = np.asarray(pts, float)
    q = gl(pts[:, 0], pts[:, 1], pts[:, 2])
    n = np.array([nrm[0], nrm[2], -nrm[1]], float)
    n /= np.linalg.norm(n)
    idx = [0, 1, 2, 0, 2, 3]
    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
        idx = [0, 2, 1, 0, 3, 2]
    mesh.add(q, n, col, idx)


def _box(mesh, P, a0, a1, b0, b1, z0, z1, col, top=True, roof=None):
    """Quader im Hofsystem P(a, b) → (x, y), Seiten nach außen, Dach oben."""
    cs = [P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)]
    cx, cy = np.mean([c[0] for c in cs]), np.mean([c[1] for c in cs])
    for k in range(4):
        (x0, y0), (x1, y1) = cs[k], cs[(k + 1) % 4]
        mx, my = (x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy
        _quad(mesh, [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)], col, (mx, my, 0.0))
    if top:
        _quad(mesh, [(x, y, z1) for x, y in cs], roof or col, (0, 0, 1))


def build_depot(depot, surf, tiles, T, road_lines):
    """Betriebshof: Hoffläche (Asphalt, eben), Abstellhalle mit vier Toren, Werkstatt/Büro, Tankdach, Stellplätze mit
    Markierung, Zaun mit Tor zur Straße und Zufahrt. Gibt Lage, Stellplätze und Ausfahrweg zurück."""
    cx, cy, ang = depot["x"], depot["y"], math.radians(depot["winkel"])
    L_, B_ = depot["laenge"], depot["breite"]
    u = np.array([math.cos(ang), math.sin(ang)])
    v = np.array([-u[1], u[0]])
    near = min(road_lines, key=lambda lw: lw[0].distance(Point(cx, cy)))[0]
    q = near.interpolate(near.project(Point(cx, cy)))
    if np.dot(np.array([q.x - cx, q.y - cy]), v) < 0:          # v zeigt zur Straße
        v = -v
    P = lambda a, b: (cx + a * u[0] + b * v[0], cy + a * u[1] + b * v[1])
    key = (int(math.floor(cx / T)), int(math.floor(cy / T)))
    m = tiles[key]["farbig"]
    ga, gb = np.meshgrid(np.linspace(-L_ / 2, L_ / 2, 41), np.linspace(-B_ / 2, B_ / 2, 25))
    gx, gy = cx + ga * u[0] + gb * v[0], cy + ga * u[1] + gb * v[1]
    zg = surf(gx.ravel(), gy.ravel())
    h0 = float(zg.max()) + 0.08
    zlo = float(zg.min()) - 0.6
    hb, he = -L_ / 2, L_ / 2
    bb, be = -B_ / 2, B_ / 2
    # Hoffläche mit Rand bis ins Gelände
    _box(m, P, hb, he, bb, be, zlo, h0, (0.30, 0.30, 0.31), roof=(0.27, 0.27, 0.285))
    # Abstellhalle (hinten), Tore zum Hof
    _box(m, P, -38, 6, -24, -4, h0, h0 + 7.5, (0.74, 0.75, 0.76), roof=(0.40, 0.41, 0.43))
    _box(m, P, -38.2, 6.2, -24.2, -3.8, h0 + 6.6, h0 + 7.2, (0.12, 0.25, 0.45), top=False)       # Farbband
    for k in range(4):
        a = -38 + 5.5 + 11 * k
        _box(m, P, a - 2.2, a + 2.2, -4.0, -3.92, h0, h0 + 4.6, (0.22, 0.24, 0.27))
    # Werkstatt und Büro
    _box(m, P, 24, 38, -24, -14, h0, h0 + 4.2, (0.80, 0.78, 0.72), roof=(0.38, 0.38, 0.40))
    for k in range(3):
        a = 26.5 + 4.2 * k
        _box(m, P, a - 1.2, a + 1.2, -14.0, -13.94, h0 + 1.1, h0 + 2.5, (0.15, 0.22, 0.30))
    # Tankdach mit vier Stützen und Zapfsäule
    _box(m, P, 11, 21, -21, -12, h0 + 4.8, h0 + 5.4, (0.85, 0.86, 0.88))
    for a_, b_ in ((11.5, -20.5), (20.5, -20.5), (11.5, -12.5), (20.5, -12.5)):
        _box(m, P, a_ - 0.15, a_ + 0.15, b_ - 0.15, b_ + 0.15, h0, h0 + 4.8, (0.6, 0.6, 0.62))
    _box(m, P, 15.4, 16.6, -16.9, -16.1, h0, h0 + 1.9, (0.80, 0.18, 0.15))
    # Stellplätze vor der Halle (Markierung), Busse stehen mit dem Heck zur Halle
    bays = []
    for k in range(9):
        a = -36 + 4.6 * k
        for edge in (a - 2.3, a + 2.3):
            _box(m, P, edge - 0.06, edge + 0.06, -2.5, 10.5, h0, h0 + 0.012, (0.92, 0.92, 0.90))
        bays.append(a)
    _box(m, P, -38.6, 6.0, 10.4, 10.55, h0, h0 + 0.012, (0.92, 0.92, 0.90))
    # Zaun mit Tor (Lücke an der Straßenseite)
    gate = (14.0, 28.0)
    posts = []
    for (a0, b0), (a1, b1) in (((hb, bb), (he, bb)), ((he, bb), (he, be)), ((he, be), (hb, be)), ((hb, be), (hb, bb))):
        n = max(2, int(math.hypot(a1 - a0, b1 - b0) / 3))
        for t in np.linspace(0, 1, n + 1):
            a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
            if abs(b - be) < 0.01 and gate[0] - 0.5 < a < gate[1] + 0.5:
                continue
            posts.append((a, b))
    for a, b in posts:
        _box(m, P, a - 0.05, a + 0.05, b - 0.05, b + 0.05, h0, h0 + 2.0, (0.35, 0.40, 0.36))
    for (a0, b0), (a1, b1) in (((hb, bb), (he, bb)), ((he, bb), (he, be)), ((hb, be), (hb, bb)),
                               ((hb, be), (gate[0], be)), ((gate[1], be), (he, be))):
        for zz in (0.9, 1.95):
            x0, y0 = P(a0, b0)
            x1, y1 = P(a1, b1)
            dx, dy = (x1 - x0), (y1 - y0)
            ln = math.hypot(dx, dy)
            nx, ny = -dy / ln * 0.03, dx / ln * 0.03
            _quad(m, [(x0 + nx, y0 + ny, h0 + zz), (x1 + nx, y1 + ny, h0 + zz), (x1 + nx, y1 + ny, h0 + zz + 0.05),
                      (x0 + nx, y0 + ny, h0 + zz + 0.05)], (0.35, 0.40, 0.36), (nx, ny, 0))
            _quad(m, [(x0 - nx, y0 - ny, h0 + zz), (x1 - nx, y1 - ny, h0 + zz), (x1 - nx, y1 - ny, h0 + zz + 0.05),
                      (x0 - nx, y0 - ny, h0 + zz + 0.05)], (0.35, 0.40, 0.36), (-nx, -ny, 0))
    # Zufahrt vom Tor zur Straße (Rampe auf Geländehöhe)
    gx_, gy_ = P((gate[0] + gate[1]) / 2, be)
    rp = near.interpolate(near.project(Point(gx_, gy_)))
    d = np.array([rp.x - gx_, rp.y - gy_])
    dl = float(np.linalg.norm(d))
    if dl > 0.5:
        d /= dl
        n = np.array([-d[1], d[0]]) * 4.5
        za, zb = h0, float(surf.at(rp.x, rp.y)) + 0.06
        _quad(m, [(gx_ + n[0], gy_ + n[1], za), (gx_ - n[0], gy_ - n[1], za), (rp.x - n[0], rp.y - n[1], zb),
                  (rp.x + n[0], rp.y + n[1], zb)], (0.30, 0.30, 0.31), (0, 0, 1))
    # Ausfahrt vom Stellplatz (Platz 9, nahe am Tor) bis an die Straße
    a_bay = bays[-1]
    yard = [P(a_bay, -1.0), P(a_bay, 4.0), P(a_bay + 1.0, 9.5), P(a_bay + 4.0, 13.0), P(14.0, 16.5),
            P(19.0, 19.5), P(21.0, 22.0), P(21.0, be)]
    yard_xyz = [(x, y, h0) for x, y in yard] + [(rp.x, rp.y, float(surf.at(rp.x, rp.y)))]
    stell = []
    for a in bays:
        x, y = P(a, 4.0)
        hx, hy = v
        stell.append({"x": round(x, 2), "y": round(h0 + 0.0 - H0, 2), "z": round(-y, 2),
                      "richtung": [round(float(hx), 4), 0, round(float(-hy), 4)]})
    c_ = P(0, 0)
    return {"name": depot["name"], "x": round(c_[0], 1), "y": round(h0 - H0, 2), "z": round(-c_[1], 1),
            "stellplaetze": stell, "anschluss": (rp.x, rp.y), "ausfahrt": yard_xyz,
            "flaeche_xy": [P(a, b) for a, b in ((hb, bb), (he, bb), (he, be), (hb, be))],
            "hinweis": "Lage frei gewählt (freie Fläche beim Bahnhof Rödental), nicht der echte Betriebshof"}


def dijkstra_multi(adj, a, targets, ban=None, limit=1e18):
    """kürzeste Wege von a zu mehreren Zielen (bricht ab, wenn alle gefunden sind oder die Kosten limit übersteigen)
    → {Ziel: (Kosten, Weg)}"""
    dist, prev, pq_ = {a: 0.0}, {}, [(0.0, a)]
    left = set(targets)
    while pq_ and left:
        d, u = heapq.heappop(pq_)
        if d > dist.get(u, 1e18):
            continue
        if d > limit:
            break
        left.discard(u)
        if not left:
            break
        for v, w, e in adj[u]:
            if u == a and ban is not None and eid(e) == ban:
                continue
            nd = d + w
            if nd < dist.get(v, 1e18):
                dist[v], prev[v] = nd, (u, e)
                heapq.heappush(pq_, (nd, v))
    out = {}
    for t in targets:
        if t in dist and t not in left:
            path, u = [], t
            while u != a:
                u, e = prev[u]
                path.append(e)
            out[t] = (dist[t], path[::-1])
    return out


WENDEN = 500.0          # Aufschlag (gewichtete Meter) fürs Wenden an einer Haltestelle statt einer Schleife
GEGEN_EINBAHN = 4000.0  # Notlösung, wenn es nur gegen eine Einbahnstraße weitergeht


def build_lines(router, surf, fp, gst, depot):
    """Linienwege über alle Haltepunkte der echten Fahrwege (VGN), Fahrten mit Soll-Zeiten, Leerfahrten vom
    Betriebshof zu allen Anfangshaltestellen. Jede Haltestelle hat bis zu vier mögliche Straßenstücke; der Weg einer
    Linie wählt sie gemeinsam (kürzester Gesamtweg, Wenden nur, wenn die Schleife deutlich länger wäre)."""
    use = {}
    for L in fp["linien"]:
        for v in L["varianten"]:
            for sid in v["halte"]:
                if gst[sid]["innen"]:
                    use[sid] = (gst[sid]["x"], gst[sid]["y"])
    use["_depot"] = depot["anschluss"]
    cands = router.snap_all(use)
    cache = {}

    def trans(src, ban, targets, limit):
        """von src (angekommen über Kante ban) zu den Zielen → {Ziel: (Kosten, Weg, Notlösung)}"""
        k = (src, ban, targets)
        if k not in cache:
            res = {}
            for t, (c, p) in dijkstra_multi(router.adj, src, targets, ban, limit).items():
                res[t] = (c, p, 0)
            if ban is not None:
                for t, (c, p) in dijkstra_multi(router.adj, src, targets, None, limit).items():
                    if t not in res or c + WENDEN < res[t][0]:
                        res[t] = (c + WENDEN, p, 1)
            miss = tuple(t for t in targets if t not in res)
            if miss:
                for t, (c, p) in dijkstra_multi(router.adj_all, src, miss, None, limit * 2).items():
                    res[t] = (c + GEGEN_EINBAHN, p, 2)
            cache[k] = res
        return cache[k]

    def to_weg(xyz_or_xy):
        c = np.asarray(xyz_or_xy, float)
        line = shapely.segmentize(LineString(c[:, :2]), 10)
        cc = np.asarray(line.coords)
        z = surf(cc[:, 0], cc[:, 1])
        return line.length, [[round(float(x), 1), round(float(zz - H0), 1), round(float(-y), 1)] for (x, y), zz in zip(cc, z)]

    routes, fahr_out, notes, missing, first_nodes = [], [], set(), 0, set()
    for L in fp["linien"]:
        idx = {}
        for vi, v in enumerate(L["varianten"]):
            inner = [i for i, sid in enumerate(v["halte"]) if gst[sid]["innen"]]
            # Viterbi über die Kandidaten aller Haltestellen: (Kosten, Ankunftskante, Vorgänger, Weg, Notlösung)
            rows = [[(pen, None, None, [], 0) for node, pen in cands[v["halte"][inner[0]]]]]
            for ia, ib in zip(inner, inner[1:]):
                a, b = v["halte"][ia], v["halte"][ib]
                tg = tuple(node for node, _ in cands[b])
                lim = 8.0 * math.dist(use[a], use[b]) + 5000.0
                row = []
                for node_b, pen_b in cands[b]:
                    best = (1e18, None, None, None, 0)
                    for ci, (cost, ban, _, _, _) in enumerate(rows[-1]):
                        if cost >= 1e18:
                            continue
                        r = trans(cands[a][ci][0], ban, tg, lim).get(node_b)
                        if r and cost + r[0] + pen_b < best[0]:
                            last = eid(r[1][-1]) if r[1] else ban
                            best = (cost + r[0] + pen_b, last, ci, r[1], r[2])
                    row.append(best)
                if all(x[0] >= 1e18 for x in row):          # kein Weg: Abschnitt überspringen
                    missing += 1
                    print("  kein Weg:", L["nr"], gst[a]["name"], "→", gst[b]["name"])
                    m0 = min(range(len(rows[-1])), key=lambda c: rows[-1][c][0])
                    row = [(rows[-1][m0][0] + 1e6, None, m0, [], 0) for _ in cands[b]]
                rows.append(row)
            ci = min(range(len(rows[-1])), key=lambda c: rows[-1][c][0])
            pick = [None] * len(rows)
            for r_ in range(len(rows) - 1, -1, -1):
                pick[r_] = ci
                ci = rows[r_][ci][2]
            first_nodes.add(cands[v["halte"][inner[0]]][pick[0]][0])
            coords, km, tot = [], {inner[0]: 0.0}, 0.0
            for n_, ib in enumerate(inner[1:], 1):
                _, _, _, p, how = rows[n_][pick[n_]]
                if how:
                    notes.add((how, gst[v["halte"][inner[n_ - 1]]]["name"], gst[v["halte"][ib]]["name"]))
                c = router.coords(p)
                if c:
                    coords += c if not coords else c[1:]
                tot += router.length(p)
                km[ib] = tot
            if len(coords) < 2:
                q = use[v["halte"][inner[0]]]
                coords = [q, (q[0] + 0.5, q[1])]
            length, weg = to_weg(coords)
            halte = [{"id": sid, "name": gst[sid]["name"], "km": round(km[i] / 1000, 3) if i in km else None}
                     for i, sid in enumerate(v["halte"])]
            idx[vi] = len(routes)
            routes.append({"nr": L["nr"], "variante": vi, "richtung": v["richtung"], "start": v["start"], "ziel": v["ziel"],
                           "name": f"{L['nr']} {v['start']} – {v['ziel']}", "farbe": LINIEN_FARBE.get(L["nr"], "#555"),
                           "fahrten": v["fahrten"], "laenge_km": round(length / 1000, 2), "weg": weg, "halte": halte,
                           "kartenrand": len(inner) < len(v["halte"]),
                           "_start_knoten": cands[v["halte"][inner[0]]][pick[0]][0]})
        fahr_out.append({"nr": L["nr"], "name": L["name"], "farbe": LINIEN_FARBE.get(L["nr"], "#555"),
                         "fahrten": [{"weg": idx[f["variante"]], "ziel": f["ziel"], "tage": f["verkehrstage"],
                                      "ab": f["ab"], "an": f["an"]} for f in L["fahrten"]]})
    # Leerfahrten vom Betriebshof zum Startpunkt jedes Fahrwegs (im Kartengebiet)
    dep = cands["_depot"][0][0]
    reach = dijkstra_multi(router.adj, dep, tuple(sorted(first_nodes)))
    miss = tuple(n for n in first_nodes if n not in reach)
    if miss:
        reach.update(dijkstra_multi(router.adj_all, dep, miss))
    xyz = np.asarray(depot["ausfahrt"], float)           # Hof (eben, Hofhöhe) bis an die Straße
    yard = shapely.segmentize(LineString(xyz[:-1, :2]), 2.0)
    yard_weg = [[round(float(x), 1), round(float(xyz[0, 2] - H0), 1), round(float(-y), 1)] for x, y in yard.coords]
    leer = {}
    for ri, r in enumerate(routes):
        node = r.pop("_start_knoten")
        if node not in reach:
            print("  keine Leerfahrt zu", r["name"])
            continue
        length, road = to_weg([tuple(xyz[-2, :2])] + router.coords(reach[node][1]))
        r["leerfahrt"] = {"laenge_km": round((length + yard.length) / 1000, 2), "weg": yard_weg + road[1:]}
    hof = {k: v for k, v in depot.items() if k not in ("anschluss", "ausfahrt", "flaeche_xy")}
    for how, a, b in sorted(notes):
        print("  ", ("", "wendet:", "gegen Einbahn:")[how], a, "→", b)
    print(f"  {len(routes)} Fahrwege, {sum(h == 1 for h, *_ in notes)} Abschnitte mit Wenden, "
          f"{sum(h == 2 for h, *_ in notes)} gegen Einbahnrichtung, {missing} ohne Weg, "
          f"{sum('leerfahrt' in r for r in routes)} Leerfahrten", flush=True)
    return routes, fahr_out, hof


# ---------------------------------------------------------------- Ampeln
AMPEL_KLASSEN = {"motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street",
                 "unknown"}
GELB, ALLROT = 3, 2
WEISS = (0.86, 0.86, 0.83)


def _uf():
    par = {}

    def find(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def union(a, b):
        par[find(a)] = find(b)
    return find, union, par


def _frame(ln, t):
    """Punkt, Fahrtrichtung und linke Normale der Linie ln an der Stelle t."""
    p = np.array(ln.interpolate(t).coords[0][:2])
    a = np.array(ln.interpolate(max(0.0, t - 1.0)).coords[0][:2])
    b = np.array(ln.interpolate(min(ln.length, t + 1.0)).coords[0][:2])
    d = b - a
    d /= max(np.hypot(*d), 1e-9)
    return p, d, np.array([-d[1], d[0]])


def _crossline(mesh, ln, t, lo, hi, rank, surf, depth=0.5, on=None, off=0.0):
    """Querlinie zur Linie ln an der Stelle t, seitlich von lo bis hi (links positiv), depth breit in Fahrtrichtung;
    mit on/off unterbrochen (Wartelinie 0,5/0,25, Furt 0,5/0,2). Liefert Punkt, Richtung und linke Normale."""
    p, d, n = _frame(ln, t)
    segs = [(lo, hi)] if on is None else [(x, min(x + on, hi)) for x in np.arange(lo, hi - 0.05, on + off)]
    q = []
    for u0, u1 in segs:
        q += [p - d * depth / 2 + n * u0, p + d * depth / 2 + n * u0, p + d * depth / 2 + n * u1, p - d * depth / 2 + n * u1]
    q = np.array(q)
    z = surf(q[:, 0], q[:, 1]) + 0.12 + 0.02 * rank + 0.035
    k = np.arange(len(segs)) * 4                    # Ecken gegen den Uhrzeigersinn (lokal) → Vorderseite oben
    mesh.add(gl(q[:, 0], q[:, 1], z), (0, 1, 0), WEISS, np.column_stack([k, k + 1, k + 2, k, k + 2, k + 3]).ravel())
    return p, d, n


def _stopline(mesh, ln, t, lo, hi, rank, surf):
    """Haltlinie (0,5 m breit) quer zur Linie ln an der Stelle t, seitlich von lo bis hi (links positiv)."""
    return _crossline(mesh, ln, t, lo, hi, rank, surf)


def car_graph(edges):
    """Kfz-Straßennetz zwischen Verbindungspunkten: Kanten mit Geometrie, Klasse, Breite, Rang, Enden a/b,
    erlaubten Richtungen (für Busse, sonst beide) und Brückenmerker; inc: Knoten → Kanten; pos: Knoten → Lage."""
    E, inc, pos = [], defaultdict(list), {}
    for r, g, cls in edges:
        if cls not in CAR_CLASSES:
            continue
        brs = ranges(r, "is_bridge", +1) + ranges(r, "is_tunnel", -1)
        cons = sorted((c["at"], c["connector_id"]) for c in (r.get("connectors") or []))
        for (a0, c0), (a1, c1) in zip(cons, cons[1:]):
            if c0 == c1:
                continue
            part = substring(g, a0, a1, normalized=True)
            if part.length < 0.5:
                continue
            fwd, bwd, _ = bus_access(r, cls, (a0 + a1) / 2)
            if not (fwd or bwd):
                fwd = bwd = True
            k = len(E)
            E.append({"g": part, "cls": cls, "w": ROAD_W.get(cls, 4.0), "rank": ROAD_RANK.get(cls, 0), "a": c0, "b": c1,
                      "fwd": fwd, "bwd": bwd, "br": any(x0 < a1 and x1 > a0 for x0, x1 in brs)})
            inc[c0].append(k)
            inc[c1].append(k)
            pos[c0] = part.coords[0][:2]
            pos[c1] = part.coords[-1][:2]
    return E, inc, pos


def build_signals(graph, infra, surf, tiles, T):
    """Ampelanlagen an den Overture-Ampelpunkten (OSM highway=traffic_signals); die Daten nennen nur den Standort.
    - Kreuzungsampeln: ein Ampelpunkt gehört zum nächsten Knoten mit mindestens drei Straßenarmen, bis 15 m immer,
      bis 35 m, wenn er an einem der Arme liegt. Knoten mit Ampeln, die über kurze Kanten (zusammen < 45 m)
      verbunden sind, bilden eine Anlage (zweibahnige Straßen, versetzte Einmündungen).
    - Jede Zufahrt, auf der Fahrzeuge zur Kreuzung fahren dürfen, bekommt eine Haltlinie über die rechte Fahrbahnhälfte
      (Einbahnstraße: ganze Breite) und 2,5 m dahinter rechts einen Signalgeber. Haltlinie am Ampelpunkt, wenn einer auf der
      Zufahrt liegt, sonst 3,5 m hinter dem Rand der Querstraße. Wirtschaftswege und Zufahrten (service) nur mit Ampelpunkt.
    - Phasen: Zufahrten in Richtung der wichtigsten Straße bilden Gruppe 0, die übrigen Gruppe 1. Umlauf: Grün,
      Gelb 3 s, Alles-Rot 2 s (davon die letzte Sekunde Rot-Gelb für die nächste Gruppe). Hauptstraße 32 s, Nebenstraße
      18 s Grün, gleichrangige Straßen je 26 s. Versatz aus dem Ort (fest, aber je Anlage verschieden).
    - Ampelpunkte abseits von Kreuzungen: Fußgängerampeln, Haltlinien in beiden Richtungen 3 m vor der Furt,
      Fahrbahn 40 s Grün, dann 12 s für die Fußgänger.
    → {"anlagen": [...], "koepfe": [...]}, Koordinaten lokal (Ost, Nord); Haltlinien in die Kacheln gebaut."""
    E, inc, pos = graph
    other = lambda e, c: e["b"] if e["a"] == c else e["a"]
    junc = [c for c, l in inc.items() if len(l) >= 3]
    jtree = shapely.STRtree([Point(pos[c]) for c in junc])
    etree = shapely.STRtree([e["g"] for e in E])
    sig = []
    for r in infra:
        if r.get("class") == "traffic_signals":
            p = to_local(wkb.loads(r["geometry"]))
            if p.geom_type == "Point":
                sig.append(Point(p.x, p.y))
    owner = {}
    for i, p in enumerate(sig):
        cand = sorted((Point(pos[junc[k]]).distance(p), junc[k]) for k in jtree.query(p.buffer(35.0)))
        for d, c in cand:
            if d < 15 or any(E[k]["g"].distance(p) < 8 for k in inc[c]):
                owner[i] = c
                break
    find, union, par = _uf()
    sj = set(owner.values())
    for c in sj:
        find(c)
        for k in inc[c]:
            o, L1 = other(E[k], c), E[k]["g"].length
            if L1 > 45:
                continue
            if o in sj:
                union(c, o)
            for k2 in inc[o]:
                o2 = other(E[k2], o)
                if k2 != k and o2 in sj and o2 != c and L1 + E[k2]["g"].length < 45:
                    union(c, o)                    # Zwischenknoten gehört zur Anlage
                    union(c, o2)
    groups = defaultdict(set)
    for c in list(par):
        groups[find(c)].add(c)
    anlagen, koepfe = [], []

    def plan(rank0, rank1, ped=False):
        g0, g1 = (40, 12) if ped else (32, 18) if rank0 > rank1 else (26, 26)
        Tc = g0 + g1 + 2 * (GELB + ALLROT)
        return Tc, [[0, g0], [g0 + GELB + ALLROT, g1]]

    def offset(x, y, Tc):
        return int(hashlib.md5(f"{x:.0f},{y:.0f}".encode()).hexdigest(), 16) % Tc

    def head(ai, gi, ln, t, two_way, w, rank, art):
        """Haltlinie bei t auf der Linie ln (Fahrtrichtung zum Linienende) und Signalgeber rechts."""
        t = min(max(t, 0.5), ln.length - 0.5)
        lo, hi = (-w / 2, 0.0) if two_way else (-w / 2, w / 2)
        p0 = ln.interpolate(t).coords[0][:2]
        key = (int(math.floor(p0[0] / T)), int(math.floor(p0[1] / T)))
        p, d, n = _stopline(tiles[key]["farbig"], ln, t, lo, hi, rank, surf)
        if art == "k" and ln.length - t > 7.5:          # Fußgängerfurt zwischen Haltlinie und Kreuzung
            for tf in (t + 1.6, t + 5.6):
                _crossline(tiles[key]["farbig"], ln, tf, -w / 2, w / 2, rank, surf, 0.12, 0.5, 0.2)
        m = p + d * 2.5 - n * (w / 2 + 0.7)            # Signalgeber 2,5 m hinter der Haltlinie, damit er sichtbar bleibt
        koepfe.append({"a": ai, "g": gi, "x": round(float(m[0]), 2), "y": round(float(m[1]), 2),
                       "h": round(surf.at(m[0], m[1]) - H0 + 0.12 + 0.02 * rank, 2),
                       "r": round(math.atan2(d[1], d[0]), 4),
                       "lx": round(float(p[0] + n[0] * (lo + hi) / 2), 2), "ly": round(float(p[1] + n[1] * (lo + hi) / 2), 2),
                       "lb": round((hi - lo) / 2, 2), "art": art})

    for root, N in groups.items():
        mine = [i for i, c in owner.items() if c in N]
        apps = []
        for c in N:
            cross = max((E[k]["w"] for k in inc[c]), default=6.0)
            for k in inc[c]:
                e = E[k]
                o = other(e, c)
                if o in N or e["br"]:
                    continue
                into = e["fwd"] if e["b"] == c else e["bwd"]
                if not into:
                    continue
                ln = e["g"] if e["b"] == c else LineString(list(e["g"].coords)[::-1])
                L = ln.length
                ts = [ln.project(sig[i]) for i in mine if ln.distance(sig[i]) < 8]
                ts = [t for t in ts if L - 45 <= t <= L - 2]
                if not ts and e["cls"] not in AMPEL_KLASSEN:
                    continue
                wc = max([E[j]["w"] for j in inc[c] if j != k] or [cross])
                t = max(ts) - 0.5 if ts else L - (wc / 2 + 3.5)
                t = max(t, L * 0.2)
                a = ln.interpolate(max(0, t - 6)).coords[0]
                b = ln.interpolate(t).coords[0]
                apps.append({"ln": ln, "t": t, "e": e, "ang": math.atan2(b[1] - a[1], b[0] - a[0])})
        if not apps:
            continue
        main = max(apps, key=lambda a: (a["e"]["rank"], a["e"]["w"]))
        for a in apps:
            dif = abs(((a["ang"] - main["ang"]) + math.pi / 2) % math.pi - math.pi / 2)
            a["grp"] = 0 if dif < math.radians(40) else 1
        r0 = max(a["e"]["rank"] for a in apps if a["grp"] == 0)
        r1 = max([a["e"]["rank"] for a in apps if a["grp"] == 1] or [0])
        Tc, gr = plan(r0, r1)
        cx = float(np.mean([pos[c][0] for c in N]))
        cy = float(np.mean([pos[c][1] for c in N]))
        ai = len(anlagen)
        anlagen.append({"art": "kreuzung", "x": round(cx, 1), "y": round(cy, 1), "T": Tc, "off": offset(cx, cy, Tc),
                        "gruppen": gr, "punkte": len(mine)})
        for a in apps:
            e = a["e"]
            head(ai, a["grp"], a["ln"], a["t"], e["fwd"] and e["bwd"], e["w"], e["rank"], "k")
    # Fußgängerampeln
    rest = [i for i in range(len(sig)) if i not in owner]
    find2, union2, _ = _uf()
    for i in rest:
        find2(i)
        for j in rest:
            if j < i and sig[i].distance(sig[j]) < 30:
                union2(i, j)
    cl = defaultdict(list)
    for i in rest:
        cl[find2(i)].append(i)
    for idx in cl.values():
        c = Point(np.mean([sig[i].x for i in idx]), np.mean([sig[i].y for i in idx]))
        k = int(etree.nearest(c))
        e = E[k]
        if e["g"].distance(c) > 15 or e["br"]:
            continue
        tc = e["g"].project(c)
        Tc, gr = plan(1, 0, ped=True)
        ai = len(anlagen)
        anlagen.append({"art": "fussgaenger", "x": round(c.x, 1), "y": round(c.y, 1), "T": Tc, "off": offset(c.x, c.y, Tc),
                        "gruppen": gr, "punkte": len(idx)})
        two = e["fwd"] and e["bwd"]
        p0 = e["g"].interpolate(tc).coords[0]
        key = (int(math.floor(p0[0] / T)), int(math.floor(p0[1] / T)))
        for tf in (tc - 2.0, tc + 2.0):
            if 0.5 < tf < e["g"].length - 0.5:
                _crossline(tiles[key]["farbig"], e["g"], tf, -e["w"] / 2, e["w"] / 2, e["rank"], surf, 0.12, 0.5, 0.2)
        if e["fwd"]:
            head(ai, 0, e["g"], tc - 3.0, two, e["w"], e["rank"], "f")
        if e["bwd"]:
            rv = LineString(list(e["g"].coords)[::-1])
            head(ai, 0, rv, rv.length - tc - 3.0, two, e["w"], e["rank"], "f")
    nk = sum(1 for a in anlagen if a["art"] == "kreuzung")
    print(f"Ampeln: {len(sig)} Punkte, {nk} Kreuzungsanlagen, {len(anlagen) - nk} Fußgängerampeln, "
          f"{len(koepfe)} Signalgeber", flush=True)
    return {"anlagen": anlagen, "koepfe": koepfe}


# ---------------------------------------------------------------- Gehwege, Laternen, Vorfahrtschilder
GEHWEG_HOEHE = 0.34          # über dem Gelände: 0,12–0,18 m über der Fahrbahn (je nach Straßenrang)


def _polys(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    return [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]


def build_sidewalks(walk, cut, bpolys, extra, surf, tiles, T, keys):
    """Gehwege innerorts: Streifen neben der Fahrbahn (Breite nach Straßenklasse) abzüglich Fahrbahnen, Plätze, Gleise,
    Gebäude, Gewässer und Betriebshof; Kanten als Bordstein bis unter das Gelände. Je Kachel zugeschnitten."""
    if not walk:
        return 0
    wt = shapely.STRtree([l for l, _, _ in walk])
    ct = shapely.STRtree([l for l, _ in cut])
    bt = shapely.STRtree(bpolys) if bpolys else None
    et = shapely.STRtree(extra) if extra else None
    tris = 0
    for key in sorted(keys):
        x0, y0, x1, y1 = key[0] * T, key[1] * T, (key[0] + 1) * T, (key[1] + 1) * T
        tb = box(x0, y0, x1, y1)
        wi = wt.query(tb.buffer(6.0))
        if not len(wi):
            continue
        S = shapely.union_all([walk[i][0].buffer(walk[i][1] / 2 + walk[i][2], quad_segs=3) for i in wi]).intersection(tb.buffer(1.0))
        U = shapely.union_all([cut[i][0].buffer(cut[i][1] / 2, quad_segs=3) for i in ct.query(tb.buffer(14.0))])
        S = S.difference(U)
        if bt is not None:
            bi = bt.query(tb.buffer(2.0))
            if len(bi):
                S = S.difference(shapely.union_all([bpolys[i] for i in bi]))
        if et is not None:
            ei = et.query(tb.buffer(2.0))
            if len(ei):
                S = S.difference(shapely.union_all([extra[i] for i in ei]))
        S = S.buffer(-0.3, join_style="mitre").buffer(0.3, join_style="mitre")       # Splitter und Zwickel weg
        S = shapely.segmentize(shapely.simplify(S.intersection(tb), 0.25), 8.0)
        m = tiles[key]["farbig"]
        for pg in _polys(S):
            if pg.area < 4.0:
                continue
            pg = shapely.geometry.polygon.orient(pg, 1.0)
            rings = [np.asarray(pg.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in pg.interiors]
            verts = np.vstack(rings)
            ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
            try:
                tri = earcut.triangulate_float64(verts, ends)
            except Exception:
                continue
            if len(tri) == 0:
                continue
            zt = surf(verts[:, 0], verts[:, 1]) + GEHWEG_HOEHE
            P = gl(verts[:, 0], verts[:, 1], zt)
            a_, b_, c_ = P[tri[0]], P[tri[1]], P[tri[2]]
            if np.cross(b_ - a_, c_ - a_)[1] < 0:
                tri = tri.reshape(-1, 3)[:, ::-1].ravel()
            m.add(P, (0, 1, 0), GEHWEG, tri)
            tris += len(tri) // 3
            # Bordsteine: senkrechte Flächen entlang aller Kanten außer den Kachelrändern
            for ring in rings:
                q0, q1 = ring, np.roll(ring, -1, axis=0)
                on_edge = lambda q: (np.abs(q[:, 0] - x0) < 1e-3) | (np.abs(q[:, 0] - x1) < 1e-3) | \
                    (np.abs(q[:, 1] - y0) < 1e-3) | (np.abs(q[:, 1] - y1) < 1e-3)
                e = q1 - q0
                L = np.hypot(e[:, 0], e[:, 1])
                keep = (L > 0.05) & ~(on_edge(q0) & on_edge(q1))
                q0, q1, e, L = q0[keep], q1[keep], e[keep], L[keep]
                if not len(q0):
                    continue
                t0, t1 = surf(q0[:, 0], q0[:, 1]), surf(q1[:, 0], q1[:, 1])
                Q = np.stack([gl(q0[:, 0], q0[:, 1], t0 - 0.1), gl(q1[:, 0], q1[:, 1], t1 - 0.1),
                              gl(q1[:, 0], q1[:, 1], t1 + GEHWEG_HOEHE), gl(q0[:, 0], q0[:, 1], t0 + GEHWEG_HOEHE)], 1).reshape(-1, 3)
                nrm = np.column_stack([e[:, 1] / L, np.zeros(len(L)), e[:, 0] / L])
                k = np.arange(len(q0)) * 4
                m.add(Q, np.repeat(nrm, 4, axis=0), BORD, np.column_stack([k, k + 1, k + 2, k, k + 2, k + 3]).ravel())
                tris += 2 * len(q0)
    return tris


def _pole(mesh, x, y, z0, z1, r, col, sides=6):
    a = np.linspace(0, 2 * math.pi, sides + 1)
    for k in range(sides):
        q = np.array([[x + r * math.cos(a[k]), y + r * math.sin(a[k]), z0], [x + r * math.cos(a[k + 1]), y + r * math.sin(a[k + 1]), z0],
                      [x + r * math.cos(a[k + 1]), y + r * math.sin(a[k + 1]), z1], [x + r * math.cos(a[k]), y + r * math.sin(a[k]), z1]])
        am = (a[k] + a[k + 1]) / 2
        mesh.add(gl(q[:, 0], q[:, 1], q[:, 2]), (math.cos(am), 0, -math.sin(am)), col, [0, 1, 2, 0, 2, 3])


def _fan(mesh, pts, col, nrm):
    """Ebenes Vieleck (N×3 lokal), Vorderseite in Richtung nrm (lokal)."""
    pts = np.asarray(pts, float)
    q = gl(pts[:, 0], pts[:, 1], pts[:, 2])
    n = np.array([nrm[0], nrm[2], -nrm[1]], float)
    n /= np.linalg.norm(n)
    k = np.arange(1, len(pts) - 1)
    idx = np.column_stack([np.zeros_like(k), k, k + 1])
    if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
        idx = idx[:, ::-1]
    mesh.add(q, n, col, idx.ravel())


def _sign(mesh, x, y, z, f, art):
    """Verkehrszeichen 205 (Vorfahrt gewähren, Dreieck auf der Spitze) oder 206 (Halt, Achteck) am Mast;
    f: Blickrichtung des Schilds (lokal, zum ankommenden Verkehr)."""
    _pole(mesh, x, y, z - 0.1, z + 2.55, 0.035, (0.62, 0.63, 0.64))
    f = np.asarray(f, float) / np.hypot(*f)
    n = np.array([-f[1], f[0]])
    cz = z + 2.3
    if art == "give_way":
        shapes = [(0.90, (0.80, 0.10, 0.10), 0.03), (0.60, (0.95, 0.95, 0.93), 0.036)]
        mk = lambda s, off: [(x + f[0] * off + n[0] * u, y + f[1] * off + n[1] * u, cz + v)
                             for u, v in ((-s / 2, s * 0.2887), (0.0, -s * 0.5774), (s / 2, s * 0.2887))]
    else:
        shapes = [(0.40, (0.95, 0.95, 0.93), 0.03), (0.36, (0.80, 0.10, 0.10), 0.036)]
        mk = lambda s, off: [(x + f[0] * off + n[0] * s * math.cos(a), y + f[1] * off + n[1] * s * math.cos(a), cz + s * math.sin(a))
                             for a in np.arange(8) * math.pi / 4 + math.pi / 8]
    for sz, col, off in shapes:
        _fan(mesh, mk(sz, off), col, (f[0], f[1], 0))
    _fan(mesh, mk(shapes[0][0], 0.025), (0.55, 0.56, 0.57), (-f[0], -f[1], 0))


def _lamp(mesh, x, y, z, toward):
    """Straßenlaterne: Mast 6,5 m, Ausleger 1,2 m zur Straße, flache Leuchte."""
    col, glas = (0.30, 0.31, 0.32), (0.92, 0.92, 0.86)
    _pole(mesh, x, y, z - 0.1, z + 6.6, 0.07, col)
    d = np.asarray(toward, float) / max(np.hypot(*toward), 1e-9)
    n = np.array([-d[1], d[0]])
    P = lambda a, b: (x + d[0] * a + n[0] * b, y + d[1] * a + n[1] * b)
    _box(mesh, P, -0.05, 1.25, -0.04, 0.04, z + 6.5, z + 6.6, col)
    _box(mesh, P, 0.9, 1.55, -0.14, 0.14, z + 6.42, z + 6.56, col)
    _quad(mesh, [(*P(0.95, -0.11), z + 6.415), (*P(1.5, -0.11), z + 6.415), (*P(1.5, 0.11), z + 6.415), (*P(0.95, 0.11), z + 6.415)],
          glas, (0, 0, -1))


def build_furniture(graph, infra, cut, surf, tiles, T):
    """Straßenlaternen (OSM highway=street_lamp) und Vorfahrtregelung (give_way, stop): Laternen neben die Fahrbahn,
    Ausleger zur Straße; an Vorfahrt-gewähren- und Halt-Stellen Wartelinie bzw. Haltlinie über die rechte Hälfte der
    Zufahrt und das Schild rechts davor. Liefert Anzahlen."""
    E, inc, pos = graph
    other = lambda e, c: e["b"] if e["a"] == c else e["a"]
    ct = shapely.STRtree([l for l, _ in cut])
    etree = shapely.STRtree([e["g"] for e in E])
    n_lamp = n_sign = 0
    done = set()
    for r in infra:
        cls = r.get("class")
        if cls not in ("street_lamp", "give_way", "stop"):
            continue
        p = to_local(wkb.loads(r["geometry"]))
        if p.geom_type != "Point":
            continue
        key = (int(math.floor(p.x / T)), int(math.floor(p.y / T)))
        m = tiles[key]["farbig"]
        if cls == "street_lamp":
            k = ct.query_nearest(p, max_distance=15.0, return_distance=False)
            if not len(k):
                _lamp(m, p.x, p.y, surf.at(p.x, p.y), (1.0, 0.0))
                n_lamp += 1
                continue
            ln, w = cut[int(k[0])]
            q = ln.interpolate(ln.project(p))
            v = np.array([p.x - q.x, p.y - q.y])
            dist = np.hypot(*v)
            if dist < 0.05:
                t0, t1 = ln.interpolate(max(0, ln.project(p) - 1)), ln.interpolate(min(ln.length, ln.project(p) + 1))
                v = np.array([t0.y - t1.y, t1.x - t0.x])
                dist = 0.0
            v /= max(np.hypot(*v), 1e-9)
            if dist < w / 2 + 0.5:
                x, y = q.x + v[0] * (w / 2 + 0.7), q.y + v[1] * (w / 2 + 0.7)
            else:
                x, y = p.x, p.y
            _lamp(m, x, y, surf.at(x, y), -v)
            n_lamp += 1
            continue
        # Vorfahrt gewähren / Halt: Zufahrt zum nächsten Kreuzungsknoten
        best = None
        for k in etree.query(p.buffer(10.0)):
            e = E[k]
            tp = e["g"].project(p)
            for c, along in ((e["a"], tp), (e["b"], e["g"].length - tp)):
                if len(inc[c]) >= 3 and along <= 40 and (best is None or along < best[0]):
                    best = (along, k, c)
        if best is None:
            continue
        _, k, c = best
        e = E[k]
        if e["br"] or (k, c) in done or not (e["fwd"] if e["b"] == c else e["bwd"]):
            continue
        done.add((k, c))
        ln = e["g"] if e["b"] == c else LineString(list(e["g"].coords)[::-1])
        L = ln.length
        wc = max([E[j]["w"] for j in inc[c] if j != k] or [6.0])
        t = ln.project(p)
        if L - t < 3.0:
            t = L - (wc / 2 + 1.0)
        t = min(max(t, L * 0.2, 0.5), L - 0.5)
        w = e["w"]
        lo, hi = (-w / 2, 0.0) if (e["fwd"] and e["bwd"]) else (-w / 2, w / 2)
        p0 = ln.interpolate(t).coords[0]
        key = (int(math.floor(p0[0] / T)), int(math.floor(p0[1] / T)))
        m = tiles[key]["farbig"]
        if cls == "give_way":
            q, d, n = _crossline(m, ln, t, lo, hi, e["rank"], surf, 0.5, 0.5, 0.25)
        else:
            q, d, n = _crossline(m, ln, t, lo, hi, e["rank"], surf)
        sx, sy = q - d * 0.6 - n * (w / 2 + 0.6)
        _sign(m, sx, sy, surf.at(sx, sy), -d, cls)
        n_sign += 1
    return n_lamp, n_sign


# ---------------------------------------------------------------- Hauptablauf
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("dem")
    ap.add_argument("out")
    ap.add_argument("--kachel", type=float, default=2000.0)
    ap.add_argument("--raster", type=float, default=20.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    T = a.kachel
    dem = Dem(a.dem)
    rd = lambda n: pq.read_table(os.path.join(a.raw, n + ".parquet")).to_pylist()
    tiles = defaultdict(lambda: {"farbig": Mesh(), "fassade": Mesh(), "wasser": Mesh(), "roads": []})

    surf = Surface(dem, a.raster)
    brows = rd("building")
    bgeom = [to_local(wkb.loads(r["geometry"])) for r in brows]
    bgeom = [g if g.is_valid else g.buffer(0) for g in bgeom]
    bpts = np.array([g.centroid.coords[0][:2] for g in bgeom if not g.is_empty])
    edges, walk, cut = build_roads(rd("segment"), surf, tiles, T, bpts)
    print("Straßen fertig", flush=True)
    infra = rd("infrastructure")
    graph = car_graph(edges)
    ampeln = build_signals(graph, infra, surf, tiles, T)
    n_lamp, n_sign = build_furniture(graph, infra, cut, surf, tiles, T)
    print(f"Laternen {n_lamp}, Vorfahrtschilder {n_sign}", flush=True)
    nb = 0
    for r in brows:
        g = wkb.loads(r["geometry"])
        c = to_local(g.centroid)
        key = (int(math.floor(c.x / T)), int(math.floor(c.y / T)))
        build_building(tiles[key]["farbig"], tiles[key]["fassade"], r, surf)
        nb += 1
    print("Gebäude", nb, flush=True)
    # Gewässer: Seen mit fester Spiegelhöhe, Flussflächen dem Gefälle folgend, Bäche als Bänder
    water_polys, water_lines, water_cut = [], [], []
    for r in rd("water"):
        g = to_local(wkb.loads(r["geometry"]))
        cls = r.get("class") or ""
        if g.geom_type in ("Polygon", "MultiPolygon"):
            water_polys.append((g, cls))
            for pg in getattr(g, "geoms", [g]):
                if pg.area < 10:
                    continue
                pg = pg.simplify(0.5)
                b = np.asarray(pg.exterior.coords)
                zb = surf(b[:, 0], b[:, 1])
                c = pg.representative_point()
                key = (int(math.floor(c.x / T)), int(math.floor(c.y / T)))
                flowing = cls in ("river", "canal", "stream", "riverbank", "ditch", "drain")
                if flowing:
                    cap(tiles[key]["wasser"], pg, lambda p: surf.at(p[0], p[1]) - 0.35, WASSER)
                    water_cut.append((pg, None))
                else:
                    lvl = float(np.percentile(zb, 10)) - 0.3
                    cap(tiles[key]["wasser"], pg, lambda p, lvl=lvl: lvl, WASSER)
                    water_cut.append((pg, lvl))
        elif g.geom_type in ("LineString", "MultiLineString"):
            water_lines.append((g, cls))
            for ln in getattr(g, "geoms", [g]):
                ls = shapely.segmentize(ln, 8)
                xy = np.asarray(ls.coords)[:, :2]
                mid = ls.interpolate(0.5, normalized=True)
                key = (int(math.floor(mid.x / T)), int(math.floor(mid.y / T)))
                w = {"river": 8.0, "canal": 6.0, "stream": 2.5}.get(cls, 1.5)
                ribbon(tiles[key]["wasser"], xy, None, w, WASSER, surf, 0.06)
    wtree = shapely.STRtree([pg for pg, _ in water_cut]) if water_cut else None
    print("Gewässer fertig", flush=True)
    # Haltestellen (OSM) und Haltepunkte der echten Linien (VGN), die in den Kartendaten fehlen
    fp = json.load(open(FAHRPLAN, encoding="utf-8"))
    gst = gtfs_stops_local(fp)
    stops = []
    seen = set()
    for r in infra:
        if r.get("class") not in ("bus_stop", "bus_station"):
            continue
        g = to_local(wkb.loads(r["geometry"]).centroid)
        nm = (r.get("names") or {}).get("primary") or "Haltestelle"
        k = (nm, round(g.x / 15), round(g.y / 15))
        if k in seen:
            continue
        seen.add(k)
        stops.append({"name": nm, "x": round(g.x, 1), "y": round(g.y, 1), "z": round(surf.at(g.x, g.y) - H0, 2),
                      "art": r.get("class")})
    used = {sid for L in fp["linien"] for v in L["varianten"] for sid in v["halte"] if gst[sid]["innen"]}
    otree = shapely.STRtree([Point(s["x"], s["y"]) for s in stops])
    added = 0
    for sid in sorted(used):
        g = gst[sid]
        p = Point(g["x"], g["y"])
        if p.distance(otree.geometries[int(otree.nearest(p))]) > 30:
            stops.append({"name": g["name"], "x": round(g["x"], 1), "y": round(g["y"], 1),
                          "z": round(surf.at(g["x"], g["y"]) - H0, 2), "art": "bus_stop", "quelle": "VGN"})
            added += 1
    print("Haltepunkte aus dem Fahrplan ergänzt:", added, flush=True)
    # Mast neben die Fahrbahn stellen, Schild quer zur Straße
    road_lines = [(LineString(xy), w) for t in tiles.values() for xy, w in t["roads"]]
    rtree = shapely.STRtree([l for l, _ in road_lines])
    for s in stops:
        p = Point(s["x"], s["y"])
        ln, w = road_lines[int(rtree.nearest(p))]
        q = ln.interpolate(ln.project(p))
        d = q.distance(p)
        if d < 0.3:
            t0 = ln.interpolate(max(0, ln.project(p) - 2))
            t1 = ln.interpolate(min(ln.length, ln.project(p) + 2))
            ang = math.atan2(t1.y - t0.y, t1.x - t0.x) - math.pi / 2
        else:
            ang = math.atan2(s["y"] - q.y, s["x"] - q.x)
        if d < w / 2 + 1.2:                      # Haltepunkt liegt auf der Fahrbahn → an den Rand rücken
            px, py = q.x + math.cos(ang) * (w / 2 + 1.2), q.y + math.sin(ang) * (w / 2 + 1.2)
        else:
            px, py = s["x"], s["y"]
        key = (int(math.floor(px / T)), int(math.floor(py / T)))
        s["mast"] = [round(px, 1), round(py, 1)]
        stop_mesh(tiles[key]["farbig"], px, py, surf.at(px, py), ang + math.pi / 2)
    depot = build_depot(BETRIEBSHOF, surf, tiles, T, road_lines)
    routes, fahrplan, hof = build_lines(Router(edges), surf, fp, gst, depot)

    # Landnutzung für die Geländetextur
    lc = [(to_local(wkb.loads(r["geometry"])), r.get("subtype")) for r in rd("land_cover")]
    lu = [(to_local(wkb.loads(r["geometry"])), r.get("class") or r.get("subtype")) for r in rd("land_use")]
    layers = [
        (lc, lambda s: LANDCOVER.get(s), None),
        (lu, lambda s: LANDUSE.get(s), None),
        (water_polys, lambda s: (70, 104, 124), None),
        (water_lines, lambda s: (70, 104, 124), lambda s: {"river": 8.0, "canal": 6.0, "stream": 2.5}.get(s, 1.5)),
        ([(Polygon(depot["flaeche_xy"]), None)], lambda s: (92, 92, 95), None),     # Betriebshof: kein Wald, keine Bäume
    ]
    x0, y0 = (10.90 - LON0) * KX, (50.225 - LAT0) * KY
    x1, y1 = (11.16 - LON0) * KX, (50.36 - LAT0) * KY
    keys = {(i, j) for i in range(int(math.floor(x0 / T)), int(math.floor(x1 / T)) + 1)
            for j in range(int(math.floor(y0 / T)), int(math.floor(y1 / T)) + 1)}
    extra = [g for g, _ in water_polys if g.area > 1] + [Polygon(depot["flaeche_xy"]).buffer(1.0)]
    n = build_sidewalks(walk, cut, [g for g in bgeom if not g.is_empty], extra, surf, tiles, T, keys)
    print("Gehwege:", n, "Dreiecke", flush=True)
    index = []
    for key in sorted(keys):
        t = tiles[key]
        tb = box(key[0] * T, key[1] * T, (key[0] + 1) * T, (key[1] + 1) * T)
        wcut = [water_cut[k] for k in wtree.query(tb)] if wtree is not None else []
        terr = Mesh()
        terrain_tile(terr, key, T, dem, a.raster, wcut)
        tex = texture_tile(key, T, layers + [([(LineString(xy), w) for xy, w in t["roads"]], lambda w: (96, 96, 98), lambda w: w)])
        buf = io.BytesIO()
        tex.save(buf, "JPEG", quality=74)
        prims = [("gelaende", terr.arrays())]
        if not t["farbig"].empty():
            prims.append(("farbig", t["farbig"].arrays()))
        if not t["wasser"].empty():
            prims.append(("wasser", t["wasser"].arrays()))
        if not t["fassade"].empty():
            prims.append(("fassade", t["fassade"].arrays()))
        name = f"kachel_{key[0]}_{key[1]}.glb"
        write_gltf(os.path.join(a.out, name), prims, buf.getvalue(), False)
        tris = sum(len(A["i"]) // 3 for _, A in prims)
        index.append({"datei": name, "i": key[0], "j": key[1], "dreiecke": tris,
                      "bytes": os.path.getsize(os.path.join(a.out, name))})
        print(" ", name, tris, flush=True)
    meta = {
        "ursprung": {"laenge": LON0, "breite": LAT0, "hoehe_nn": H0},
        "achsen": "x = Osten, y = oben, z = Süden (Meter)",
        "kachel_m": T,
        "kacheln": index,
        "haltestellen": [{k: v for k, v in s.items()} for s in stops],
        "linien": routes,
        "fahrplan": {"quelle": fp["quelle"], "stand": fp["stand"], "verkehrstage": fp["verkehrstage"], "linien": fahrplan},
        "betriebshof": hof,
        "ampeln": ampeln,
        "orte": [],
        "quellen": "Kartendaten © OpenStreetMap-Mitwirkende (ODbL) über Overture Maps (Release 2026-11-18.0); "
                   "Gelände: Mapzen/Tilezen Terrain Tiles auf AWS (SRTM, EU-DEM u. a.); "
                   "Linien und Fahrpläne: VGN Open Data (GTFS), © VGN – Verkehrsverbund Großraum Nürnberg GmbH, CC BY-SA 3.0 DE",
    }
    for r in rd("division"):
        if r.get("subtype") in ("locality", "macrohood"):
            g = to_local(wkb.loads(r["geometry"]))
            if g.geom_type == "Point":
                z = surf.at(g.x, g.y)
                meta["orte"].append({"name": (r.get("names") or {}).get("primary"), "x": round(g.x, 1), "y": round(z - H0, 1),
                                     "z": round(-g.y, 1), "einwohner": r.get("population")})
    for s in meta["haltestellen"]:
        s["x"], s["y"], s["z"] = s["x"], s["z"], -s["y"]
        s["mast"] = [s["mast"][0], -s["mast"][1]] if "mast" in s else None
    with open(os.path.join(a.out, "welt.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, separators=(",", ":"))
    tot = sum(k["dreiecke"] for k in index)
    size = sum(k["bytes"] for k in index)
    print(f"{len(index)} Kacheln, {tot} Dreiecke, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
