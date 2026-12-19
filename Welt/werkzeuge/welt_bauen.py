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

    def __init__(self, path, fein=None):
        d = np.load(path)
        self.h, self.z, self.x0, self.y0 = d["h"].astype(np.float64), int(d["zoom"]), int(d["x0"]), int(d["y0"])
        self.f = None
        if fein:                                                  # amtliches DGM (dgm_raster.py), lokal, mit Gewicht
            f = np.load(fein)
            W = f["w"].astype(np.float64)
            self.f = (f["h"].astype(np.float64) * W, W, float(f["x0"]), float(f["y0"]), float(f["schritt"]))

    def __call__(self, x, y):
        grob = self._grob(x, y)
        if self.f is None:
            return grob
        HW, W, x0, y0, st = self.f
        fx, fy = (np.asarray(x, float) - x0) / st, (np.asarray(y, float) - y0) / st
        j0 = np.clip(np.floor(fx).astype(int), 0, W.shape[1] - 2)
        i0 = np.clip(np.floor(fy).astype(int), 0, W.shape[0] - 2)
        ax, ay = np.clip(fx - j0, 0, 1), np.clip(fy - i0, 0, 1)
        bil = lambda A: (A[i0, j0] * (1 - ax) * (1 - ay) + A[i0, j0 + 1] * ax * (1 - ay) + A[i0 + 1, j0] * (1 - ax) * ay
                         + A[i0 + 1, j0 + 1] * ax * ay)
        w = bil(W)
        inside = (fx >= 0) & (fy >= 0) & (fx <= W.shape[1] - 1) & (fy <= W.shape[0] - 1)
        w = np.where(inside, w, 0.0)
        hf = bil(HW) / np.maximum(w, 1e-9)                     # ungültige Punkte (w = 0) zählen nicht
        return np.where(w > 1e-6, w * hf + (1 - w) * grob, grob)

    def _grob(self, x, y):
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
        self.p, self.n, self.c, self.uv, self.a, self.i, self.nv = [], [], [], [], [], [], 0

    def add(self, p, n, c, idx, uv=None, alpha=None):
        p = np.asarray(p, np.float32)
        self.p.append(p)
        self.n.append(np.broadcast_to(np.asarray(n, np.float32), p.shape).copy())
        self.c.append(np.broadcast_to(np.asarray(c, np.float32), p.shape).copy())
        if uv is not None:
            self.uv.append(np.asarray(uv, np.float32))
        if alpha is not None:
            self.a.append(np.full(len(p), alpha, np.float32))
        self.i.append(np.asarray(idx, np.uint32) + self.nv)
        self.nv += len(p)

    def empty(self):
        return self.nv == 0

    def arrays(self):
        out = dict(p=np.concatenate(self.p), n=np.concatenate(self.n), c=np.concatenate(self.c), i=np.concatenate(self.i))
        if self.uv:
            out["uv"] = np.concatenate(self.uv)
        if self.a:
            out["a"] = np.concatenate(self.a)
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
PLATZ = (0.55, 0.50, 0.44)            # Pflaster auf Plätzen und in der Fußgängerzone (Betrachter: Pflastermuster)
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
    graph_edges, walk, cut, carcut = [], [], [], []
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
                if cls in CAR_CLASSES:
                    carcut.append((LineString(xy), w))
                if inner and cls in INNER_KLASSEN and not link:
                    walk.append((LineString(xy), w, GEHWEG_BREITE[cls]))
            if rank >= 3 and w >= 6.5 and ground and not link:
                on, per = (3.0, 9.0) if inner else (6.0, 18.0)
                dashes(m, xy, surf, lift + 0.03, 0.12, WEISS, on, per, jtree, 12.0)
                if not inner:
                    for sgn in (1, -1):
                        solid_line(m, xy, surf, lift + 0.03, 0.15, WEISS, sgn * (w / 2 - 0.35), jtree, jpts, 15.0)
    return graph_edges, walk, cut, carcut


# ---------------------------------------------------------------- Gebäude
try:
    from compas_cgal import _straight_skeleton_2 as SKELETT      # Dachflächen über das gerade Skelett (CGAL)
except Exception:                                                # ohne die Bibliothek: nur Flachdächer
    SKELETT = None

SMALL = {"garage", "garages", "carport", "shed", "hut", "roof", "kiosk", "toilets", "service", "transformer_tower"}
GARAGEN = {"garage", "garages", "carport"}
SCHEUNEN = {"barn", "farm_auxiliary", "stable", "shed", "hut", "cowshed", "sty", "allotment_house", "cabin", "greenhouse"}
HALLEN = {"industrial", "warehouse", "manufacture", "factory", "hangar", "storage_tank", "silo", "digester", "transformer_tower",
          "parking"}
KIRCHEN = {"church", "chapel", "cathedral"}
GESCHAEFT = {"commercial", "retail", "office", "supermarket", "kiosk"}
OEFFENTLICH = {"school", "university", "college", "kindergarten", "hospital", "public", "civic", "government", "sports_hall"}
WOHNBLOCK = {"apartments", "residential", "dormitory"}
DACHFORM = {"gabled": "sattel", "saltbox": "sattel", "round": "sattel", "hipped": "walm", "half-hipped": "kruppelwalm",
            "half_hipped": "kruppelwalm", "pyramidal": "zelt", "skillion": "pult", "mansard": "mansard",
            "gambrel": "gambrel", "flat": "flach", "dome": "walm", "onion": "zelt"}

# Fassadenstile; die Nummern liest der Fassaden-Shader des Betrachters aus den Texturkoordinaten
PUTZ, ALTBAU, FACHWERK, LADEN, BLOCK, BUERO, HALLE, KLINKER, SANDSTEIN, KIRCHE, GLAS, SCHEUNE, GARAGE, RENAISSANCE, TURM = range(15)
ACHSE = (2.7, 3.2, 3.7, 4.5)          # Fensterachsen (m) je Klasse
GESCHOSS = (2.8, 3.1, 3.5, 4.2)       # Geschosshöhen (m) je Klasse
STIL_MASS = {PUTZ: (1, 0), ALTBAU: (2, 2), FACHWERK: (0, 0), LADEN: (2, 2), BLOCK: (1, 0), BUERO: (2, 2), HALLE: (3, 3),
             KLINKER: (1, 1), SANDSTEIN: (2, 3), KIRCHE: (3, 3), GLAS: (2, 2), SCHEUNE: (3, 3), GARAGE: (1, 0),
             RENAISSANCE: (2, 3), TURM: (3, 3)}
OHNE_FENSTER, GIEBEL = 1, 2           # Kennungen je Wandstück (Brandwand, Giebeldreieck)
TUER_ZELLE = 200                      # Achse mit der Haustür (Shader)

# Farben (sRGB): Putz in Coburger Tönen, Altstadt kräftiger, Sandstein, Klinker, Hallen, Holz
PUTZ_FARBEN = [(0.94, 0.92, 0.87), (0.96, 0.95, 0.91), (0.93, 0.88, 0.76), (0.90, 0.86, 0.80), (0.95, 0.90, 0.80),
               (0.88, 0.88, 0.86), (0.93, 0.84, 0.72), (0.90, 0.91, 0.86), (0.86, 0.89, 0.88), (0.95, 0.88, 0.84)]
ALT_FARBEN = [(0.93, 0.82, 0.58), (0.91, 0.73, 0.60), (0.82, 0.85, 0.74), (0.95, 0.92, 0.84), (0.88, 0.80, 0.70),
              (0.80, 0.84, 0.88), (0.92, 0.77, 0.72), (0.95, 0.90, 0.72), (0.87, 0.69, 0.54), (0.96, 0.95, 0.92),
              (0.84, 0.76, 0.62), (0.90, 0.86, 0.70)]
SANDSTEIN_FARBE = [(0.84, 0.76, 0.60), (0.80, 0.72, 0.58), (0.86, 0.80, 0.66)]
KLINKER_FARBEN = [(0.62, 0.33, 0.25), (0.55, 0.30, 0.24), (0.68, 0.42, 0.32)]
HALLEN_FARBEN = [(0.74, 0.76, 0.78), (0.80, 0.80, 0.78), (0.66, 0.70, 0.74), (0.84, 0.82, 0.76), (0.70, 0.73, 0.70)]
HOLZ_FARBEN = [(0.45, 0.33, 0.24), (0.52, 0.40, 0.30), (0.40, 0.30, 0.22)]
ZIEGEL = [(0.58, 0.24, 0.15), (0.49, 0.21, 0.15), (0.62, 0.31, 0.20), (0.53, 0.27, 0.18), (0.45, 0.22, 0.16)]
SCHIEFER = [(0.27, 0.27, 0.29), (0.33, 0.32, 0.32), (0.24, 0.25, 0.28)]
FLACHDACH = [(0.46, 0.46, 0.45), (0.40, 0.40, 0.40), (0.52, 0.51, 0.49), (0.34, 0.34, 0.35)]
# Die Kartendaten nennen Farben als Grundfarbnamen (rot, schwarz, grün …): auf übliche Baustofffarben abbilden
DACH_FARBE = {"#FF0000": (0.60, 0.27, 0.18), "#000000": (0.22, 0.22, 0.24), "#8B4513": (0.45, 0.25, 0.17),
              "#778899": (0.40, 0.42, 0.45), "#FFFFFF": (0.78, 0.78, 0.76), "#008000": (0.36, 0.52, 0.43),
              "#808080": (0.45, 0.45, 0.45)}
WAND_FARBE = {"#FFFFFF": (0.93, 0.92, 0.89), "#FFFF00": (0.93, 0.86, 0.60), "#778899": (0.64, 0.66, 0.68),
              "#008000": (0.66, 0.74, 0.62), "#8B4513": (0.64, 0.47, 0.34), "#0000FF": (0.62, 0.70, 0.80),
              "#FFC0CB": (0.93, 0.81, 0.80), "#FFA500": (0.92, 0.74, 0.48), "#FF0000": (0.64, 0.32, 0.25),
              "#808080": (0.66, 0.66, 0.65)}
TRAUFE = (0.36, 0.29, 0.23)           # Traufbrett
UNTERSICHT = (0.58, 0.53, 0.47)       # Dachuntersicht


def material_col(value, table, default):
    if not value:
        return default
    v = value.upper()
    if v in table:
        return table[v]
    c = hexcol(v, default)
    return tuple(0.5 * a + 0.5 * b for a, b in zip(c, default))      # unbekannte Farbe abmildern


def hval(seed, k=0):
    """gleichverteilte Pseudozufallszahl 0–1 je Gebäude und Merkmal"""
    return int(hashlib.md5(f"{seed}/{k}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def wall_quads(mesh, ring, zb, zt_fn, col, uv=False):
    """Wandflächen entlang eines Rings (Brückenpfeiler, Hallen); mit uv: Meter entlang der Wand und Höhe."""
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
    """Ebene Fläche (Wasser, Flachdach) mit Earcut, Höhe je Punkt aus z_fn."""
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


QUAD = np.array([[0, 1, 2], [0, 2, 3]])
TRI = np.array([[0, 1, 2]])


def flaeche(mesh, P3, nrm, col, uv=None, alpha=None):
    """Ebenes Vieleck (lokal: Ost, Nord, Höhe) mit gegebener Normale (lokal); Dreiecke zur Normale hin gewendet."""
    P3 = np.asarray(P3, float)
    n = len(P3)
    if n == 3:
        t = TRI
    elif n == 4:
        t = QUAD
    else:
        ax = abs(nrm[0]), abs(nrm[1]), abs(nrm[2])
        k = ax.index(max(ax))
        keep = [j for j in range(3) if j != k]
        try:
            tri = earcut.triangulate_float64(np.ascontiguousarray(P3[:, keep]), np.array([n], np.uint32))
        except Exception:
            return
        if len(tri) == 0:
            return
        t = tri.reshape(-1, 3)
    A, B, C = P3[t[:, 0]], P3[t[:, 1]], P3[t[:, 2]]
    u, v = B - A, C - A
    cr = ((u[:, 1] * v[:, 2] - u[:, 2] * v[:, 1]) * nrm[0] + (u[:, 2] * v[:, 0] - u[:, 0] * v[:, 2]) * nrm[1]
          + (u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]) * nrm[2])
    t = np.where((cr < 0)[:, None], t[:, ::-1], t)
    mesh.add(gl(P3[:, 0], P3[:, 1], P3[:, 2]), (nrm[0], nrm[2], -nrm[1]), col, t.ravel(), uv, alpha)


def _newell(P):
    n = np.zeros(3)
    for a in range(len(P)):
        p, q = P[a], P[(a + 1) % len(P)]
        n += ((p[1] - q[1]) * (p[2] + q[2]), (p[2] - q[2]) * (p[0] + q[0]), (p[0] - q[0]) * (p[1] + q[1]))
    L = np.linalg.norm(n)
    return n / L if L > 1e-9 else None


class Umfeld:
    """Was ein Gebäude über seine Umgebung wissen muss: Nachbarn (Brandwände), Bebauungsdichte, Altstadt."""

    def __init__(self, bgeom):
        self.geoms = bgeom
        self.tree = shapely.STRtree(bgeom)
        C, k = 25.0, 2                                   # 25-m-Raster, Fenster 5 × 5 Zellen (125 m)
        ok = [g for g in bgeom if not g.is_empty]
        pts = np.array([g.centroid.coords[0][:2] for g in ok])
        area = np.array([g.area for g in ok])
        self.x0, self.y0 = pts.min(0) - 3 * C
        nx, ny = (np.ptp(pts, 0) / C).astype(int) + 7
        grid = np.zeros((ny, nx))
        ix = ((pts[:, 0] - self.x0) / C).astype(int)
        iy = ((pts[:, 1] - self.y0) / C).astype(int)
        np.add.at(grid, (iy, ix), area)
        S = np.pad(grid, ((k + 1, k), (k + 1, k))).cumsum(0).cumsum(1)
        w = 2 * k + 1
        self.d = (S[w:, w:] - S[:-w, w:] - S[w:, :-w] + S[:-w, :-w]) / (w * C) ** 2
        self.C = C

    def dichte(self, x, y):
        i = int(np.clip((y - self.y0) / self.C, 0, self.d.shape[0] - 1))
        j = int(np.clip((x - self.x0) / self.C, 0, self.d.shape[1] - 1))
        return float(self.d[i, j])

    @staticmethod
    def altstadt(x, y):
        """Coburger Altstadt innerhalb des Rings (Juden-, Spital-, Ketschentor, Ehrenburg)"""
        return ((x - 25) / 235) ** 2 + ((y + 55) / 290) ** 2 < 1

    def brandwand(self, idx, ring):
        """je Kante des Rings: liegt außen dicht ein anderes Gebäude an?"""
        P = np.asarray(ring)[:-1]
        Q = np.roll(P, -1, 0)
        e = Q - P
        L = np.maximum(np.hypot(e[:, 0], e[:, 1]), 1e-9)
        nrm = np.column_stack([e[:, 1] / L, -e[:, 0] / L])
        probe = []
        for f in (0.25, 0.5, 0.75):
            probe.append((P + e * f) + nrm * 0.6)
        pts = shapely.points(np.vstack(probe))
        hit = np.zeros(len(pts), bool)
        q = self.tree.query(pts, predicate="within")
        for a, b in zip(q[0], q[1]):
            if b != idx:
                hit[a] = True
        hit = hit.reshape(3, -1)
        return hit.sum(0) >= 2


def stil_waehlen(cls, sub, area, fl, dens, alt, dist, q):
    if cls in GARAGEN:
        return GARAGE
    if cls in SCHEUNEN or sub == "agricultural":
        return SCHEUNE
    if cls in KIRCHEN:
        return KIRCHE
    if cls in HALLEN or sub == "industrial":
        return KLINKER if q < 0.15 else HALLE
    if cls in ("train_station", "transportation"):
        return SANDSTEIN if area > 300 else PUTZ
    if alt:
        if cls in GESCHAEFT or q < 0.32:
            return LADEN
        if q < 0.72:
            return ALTBAU
        if q < 0.82:
            return FACHWERK
        return PUTZ
    if cls in GESCHAEFT or sub == "commercial":
        if area > 1500:
            return GLAS if q < 0.3 else BUERO
        return BUERO if area > 500 else (LADEN if dens > 0.3 else PUTZ)
    if cls in OEFFENTLICH or sub in ("education", "civic", "medical"):
        return BUERO if q < 0.45 else (KLINKER if q < 0.55 else (SANDSTEIN if q < 0.7 and dist < 1500 else PUTZ))
    if (cls in WOHNBLOCK and area > 250) or (fl or 0) >= 4:
        return ALTBAU if dens > 0.33 and dist < 1800 else BLOCK
    if dens > 0.30 and dist < 1600:
        return ALTBAU if q < 0.55 else (LADEN if q < 0.65 else PUTZ)
    if dens < 0.16 and q < 0.12:
        return FACHWERK
    if q < 0.04:
        return KLINKER
    return PUTZ


def geschosse(r, cls, area, dens, alt, small, seed):
    """(Geschosse, Gesamthöhe) aus den Daten oder aus Dichte, Lage und Nutzung geschätzt"""
    nf, h = r.get("num_floors"), r.get("height")
    if nf:
        return max(1, int(nf)), None
    if h and h > 0.5 and abs(h - round(h)) < 1e-6:
        return None, float(h)                                     # gemessene Gesamthöhe (OSM)
    if h and h > 0.5:                                             # geschätzte Höhe (Luftbild): liegt meist nahe der Traufe
        return max(1, min(15, round((h - 0.6) / 2.75))), None
    q = hval(seed, 3)
    if small or cls in SCHEUNEN or cls in GARAGEN:
        return 1, None
    if cls in HALLEN:
        return (2 if area > 1500 else 1), None
    if alt:
        return (2 if q < 0.12 else 3 if q < 0.62 else 4), None
    if cls in KIRCHEN:
        return 3, None
    if dens > 0.38:
        fl = 3 if q < 0.45 else 4 if q < 0.85 else 5
    elif dens > 0.25:
        fl = 2 if q < 0.45 else 3
    elif area < 180:
        fl = 1 if q < 0.35 else 2
    elif area < 400:
        fl = 2 if q < 0.6 else 3
    else:
        fl = 3 if q < 0.6 else 4
    if cls in WOHNBLOCK:
        fl = max(fl, 3 if area < 400 else 4 + (q > 0.6))
    if cls in GESCHAEFT and area > 600:
        fl = min(fl, 2)
    return fl, None


def dach_waehlen(cls, sub, area, alt, small, rshape, rect_fill, aspect, holes, q):
    """(Dachform, Neigung in Grad, größte Dachhöhe)"""
    form = DACHFORM.get(rshape)
    if cls in KIRCHEN:
        return form or "sattel", 56.0, 16.0
    if form == "flach":
        return "flach", 0.0, 0.0
    if small and cls in GARAGEN:
        return "flach", 0.0, 0.0
    if form is None:
        if small or cls in SCHEUNEN:
            form = "sattel"
        elif cls in HALLEN:
            form = "sattel" if area < 2500 and q < 0.4 else "flach"
        elif area > 3000 and not alt:
            form = "flach"
        elif cls in GESCHAEFT:
            form = "flach" if area > 800 or q < 0.4 else "walm"
        elif cls in OEFFENTLICH:
            form = "flach" if area > 1200 or q < 0.3 else ("walm" if q < 0.7 else "sattel")
        elif cls in WOHNBLOCK and area > 900:
            form = "flach" if q < 0.6 else "walm"
        elif alt:
            form = "sattel" if q < 0.84 else ("walm" if q < 0.94 else "mansard")
        else:
            form = ("sattel" if q < 0.66 else "walm" if q < 0.86 else "kruppelwalm" if q < 0.95 else "mansard")
            if form == "walm" and aspect < 1.2:
                form = "zelt"
    if holes and form in ("kruppelwalm", "mansard", "gambrel", "pult"):
        form = "walm"
    q2 = hval(str(q), 1)
    if cls in HALLEN:
        return form, 14.0, 3.5
    if small or cls in SCHEUNEN:
        return form, 32.0 + 10 * q2, 4.5
    if alt:
        return form, 50.0 + 6 * q2, 11.0
    if form in ("walm", "zelt"):
        return form, 28.0 + 8 * q2, 6.5
    if cls in WOHNBLOCK and area > 300:
        return form, 30.0 + 8 * q2, 6.5
    return form, 36.0 + 12 * q2, 7.5


def _skelett(P, H, ang, max_h, hole_ang=45.0):
    """Dach aus dem geraden Skelett: Liste der Flächen (je n × 3, lokal relativ, z = 0 an der Traufe)."""
    n = len(P)
    V = np.ascontiguousarray(np.column_stack([P, np.zeros(n)]), np.float64)
    HV = [np.ascontiguousarray(np.column_stack([h, np.zeros(len(h))]), np.float64) for h in H]
    sp = [[float(ang[(i - 1) % n]) for i in range(n)]]            # Geschwindigkeit i gilt für die Kante (i-1, i)
    for h in H:
        sp.append([float(hole_ang)] * len(h))
    v, f = SKELETT.extrude_straight_skeleton(V, HV, sp, True, float(max_h))
    v = np.asarray(v)
    return [v[list(face)] for face in f]


def _giebelkanten(P, form):
    """Kanten, die als senkrechte Giebel stehen bleiben: Flügelenden (beide Ecken konvex, kurz gegen die Nachbarn)"""
    n = len(P)
    e = np.roll(P, -1, 0) - P
    L = np.hypot(e[:, 0], e[:, 1])
    d = e / L[:, None]
    dp = np.roll(d, 1, 0)
    conv = dp[:, 0] * d[:, 1] - dp[:, 1] * d[:, 0] > 0.05                         # Ecke i (Ring gegen den Uhrzeigersinn)
    g = np.zeros(n, bool)
    if form == "pult":
        return g
    for i in sorted(range(n), key=lambda k: L[k]):
        a, b = (i - 1) % n, (i + 1) % n
        if not (conv[i] and conv[b]) or g[a] or g[b]:
            continue
        if abs(np.dot(d[a], d[i])) > 0.35 or abs(np.dot(d[b], d[i])) > 0.35:
            continue
        if L[i] <= 1.15 * min(L[a], L[b]) and L[i] < 24:
            g[i] = True
    if g.sum() == 0:                                              # quadratisch: zwei gegenüberliegende Seiten
        i = int(np.argmax(L))
        j = int(np.argmax([np.dot(d[k], d[i]) < -0.9 and L[k] for k in range(n)]))
        if conv[i] and conv[(i + 1) % n]:
            g[i] = True
        if j != i and conv[j] and conv[(j + 1) % n]:
            g[j] = True
    return g


def dach_flaechen(P, H, form, pitch, max_h):
    """Dachflächen für die Form; Kanten-Rolle je Außenkante (True = Giebel)."""
    n = len(P)
    gk = _giebelkanten(P, form) if form in ("sattel", "kruppelwalm", "gambrel", "pult") else np.zeros(n, bool)
    if form == "pult":                                            # Pultdach: die längste Kante ist die Traufe
        e = np.roll(P, -1, 0) - P
        L = np.hypot(e[:, 0], e[:, 1])
        i = int(np.argmax(L))
        ang = np.full(n, 90.0)
        ang[i] = pitch
        depth = max(1.0, float(np.max(np.abs((P - P[i]) @ np.array([-e[i, 1], e[i, 0]]) / L[i]))))
        return _skelett(P, H, ang, min(max_h, depth * math.tan(math.radians(pitch)))), ang >= 89.9
    if form in ("sattel", "walm", "zelt"):
        return _skelett(P, H, np.where(gk, 90.0, pitch), max_h, pitch), gk
    # zweistufig: Krüppelwalm, Mansard, Gambrel
    if form == "kruppelwalm":
        a1, a2 = np.where(gk, 90.0, pitch), np.where(gk, 62.0, pitch)
        full = _skelett(P, H, a1, max_h, pitch)
        h1 = 0.62 * max(f[:, 2].max() for f in full)
    else:                                                         # Mansard (ringsum) oder Gambrel (mit Giebeln)
        steil = 72.0
        a1 = np.where(gk, 90.0, steil)
        a2 = np.where(gk, 90.0, 26.0)
        h1 = min(2.9, 0.6 * max_h)
    lower = _skelett(P, H, a1, h1, pitch)
    out, tops = [], []
    for f in lower:
        if np.all(np.abs(f[:, 2] - h1) < 1e-4) and len(f) >= 3:
            tops.append(f)
        else:
            out.append(f)
    d0 = np.roll(P, -1, 0) - P
    d0 = d0 / np.hypot(d0[:, 0], d0[:, 1])[:, None]
    for t in tops:
        T2 = t[:, :2]
        if _newell(t) is not None and _newell(t)[2] < 0:
            T2 = T2[::-1]
        m = len(T2)
        e = np.roll(T2, -1, 0) - T2
        Le = np.hypot(e[:, 0], e[:, 1])
        if np.any(Le < 1e-6):
            keep = Le >= 1e-6
            T2 = T2[keep]
            m = len(T2)
            if m < 3:
                continue
            e = np.roll(T2, -1, 0) - T2
            Le = np.hypot(e[:, 0], e[:, 1])
        de = e / Le[:, None]
        ang2 = np.empty(m)
        for k in range(m):
            j = int(np.argmax(d0 @ de[k]))
            ang2[k] = a2[j]
        try:
            up = _skelett(T2, [], ang2, max(0.1, max_h - h1))
        except Exception:
            out.append(t)
            continue
        for f in up:
            f = f.copy()
            f[:, 2] += h1
            if np.all(np.abs(f[:, 2] - h1) < 1e-4):              # Boden der zweiten Stufe
                continue
            out.append(f)
    return out, gk


def _fac_code(stil, flag, seed):
    """Stilkennung im Alpha-Kanal der Vertexfarbe: Stil (0–15) + 16 × Kennung + 64 × Variante (0–3)"""
    return (stil + 16 * flag + 64 * (seed % 4)) / 255.0


def _fac_v(z, zref):
    return np.clip(np.asarray(z, float) - zref, -30.0, 97.0) + 30.0


def erdgeschoss(stil, fh):
    """Höhe des Erdgeschosses über dem Gelände (wie im Shader)."""
    if stil in (ALTBAU, LADEN, RENAISSANCE):
        return 4.0
    if stil in (BUERO, GLAS):
        return fh + 0.5
    return fh + 0.3


def fassade_ring(mesh, ring, zb, ze, zm, col, stil, seed, party, door, K):
    doors = set(door) if isinstance(door, (list, tuple, set)) else {door}
    """Wände eines Rings mit Fassadenkoordinaten: u = Meter mit Fensterachsen je Wand zentriert, v = Höhe + Stil."""
    pts = np.asarray(ring)[:-1]
    n = len(pts)
    ax = ACHSE[STIL_MASS[stil][0]]
    info = []
    for a in range(n):
        p0, p1 = pts[a], pts[(a + 1) % n]
        e = p1 - p0
        L = float(np.hypot(*e))
        if L < 0.05:
            info.append(None)
            continue
        cells = int(round(L / ax)) if L >= 1.7 else 0
        flag = OHNE_FENSTER if (cells == 0 or (party is not None and party[a])) else 0
        if cells and a in doors:
            Ke = TUER_ZELLE + 0.5 - cells / 2 if stil == TURM else TUER_ZELLE - cells // 2
        else:
            Ke = K
            K = (K + max(cells, 1) + 1) % 190
        scale = cells * ax / L if cells else 1.0
        u0 = Ke * ax
        nrm = np.array([e[1] / L, 0, e[0] / L])
        P = np.vstack([gl([p0[0], p1[0]], [p0[1], p1[1]], [zb, zb]), gl([p1[0], p0[0]], [p1[1], p0[1]], [ze, ze])])
        vb, vt = _fac_v([zb, ze], zm)
        mesh.add(P, nrm, col, [0, 1, 2, 0, 2, 3], [[u0, vb], [u0 + L * scale, vb], [u0 + L * scale, vt], [u0, vt]],
                 _fac_code(stil, flag, seed))
        info.append((p0, e / L, L, party is not None and bool(party[a])))
    return K, info


def giebel_flaeche(mesh, F, ring_info, ze, col, stil, seed, roof_h):
    """Senkrechte Dachfläche (Giebeldreieck) über einer Außenwand: Fassade mit Dachfenster in der Mitte."""
    lo = F[np.argsort(F[:, 2])[:2]]
    mid = lo[:, :2].mean(0)
    best, bd = None, 1e9
    for it in ring_info:
        if it is None:
            continue
        p0, d, L, _ = it
        s = float(np.dot(mid - p0, d))
        dist = abs(float(d[0] * (mid[1] - p0[1]) - d[1] * (mid[0] - p0[0])))
        if -0.5 <= s <= L + 0.5 and dist < bd:
            best, bd = it, dist
    if best is None:
        return
    p0, d, L, brand = best
    ax = ACHSE[STIL_MASS[stil][0]]
    s = (F[:, :2] - p0) @ d
    flag = GIEBEL if roof_h >= 2.8 and L >= 4.0 and not brand else OHNE_FENSTER
    u = 128 * ax + ax / 2 + (s - L / 2)
    v = _fac_v(F[:, 2], ze)
    nrm = np.array([d[1], -d[0], 0.0])
    flaeche(mesh, F, nrm, col, np.column_stack([u, v]), _fac_code(stil, flag, seed))


def _box3(mesh, c, d, hw, hd, z0, z1, col):
    """aufrechter Quader (Schornstein) um c, Ausrichtung d"""
    o = np.array([-d[1], d[0]])
    P = [c + d * sx * hw + o * sy * hd for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a in range(4):
        p0, p1 = P[a], P[(a + 1) % 4]
        e = p1 - p0
        L = np.hypot(*e)
        mesh.add(np.vstack([gl([p0[0], p1[0]], [p0[1], p1[1]], [z0, z0]), gl([p1[0], p0[0]], [p1[1], p0[1]], [z1, z1])]),
                 [e[1] / L, 0, e[0] / L], col, [0, 1, 2, 0, 2, 3])
    Q = np.array(P)
    mesh.add(gl(Q[:, 0], Q[:, 1], [z1] * 4), [0, 1, 0], tuple(0.6 * x for x in col), [0, 1, 2, 0, 2, 3])


def ueberstand(mesh, P, faces, o, roof_c, off, party=None):
    """Dachüberstand an Traufen (Fläche, Traufbrett, Untersicht) und Ortgängen (Fläche, Brett).
    P, faces relativ (z = 0 an der Traufe), off verschiebt in die Welt."""
    fl = lambda A, nrm, col: flaeche(mesh, np.asarray(A, float) + off, nrm, col)
    n = len(P)
    e = np.roll(P, -1, 0) - P
    L = np.hypot(e[:, 0], e[:, 1])
    d = e / L[:, None]
    nout = np.column_stack([d[:, 1], -d[:, 0]])
    nin = np.roll(nout, 1, 0)                                     # Normale der Kante vor dem Punkt
    m = (nin + nout) / np.maximum(1 + np.sum(nin * nout, 1), 0.3)[:, None]
    m *= np.minimum(1.0, 2.5 / np.maximum(np.hypot(m[:, 0], m[:, 1]), 1e-9))[:, None]
    Q = P + o * m
    key = {(round(P[i, 0], 3), round(P[i, 1], 3)): i for i in range(n)}
    eave = {}
    for f in faces:
        nf = _newell(f)
        if nf is None or nf[2] < 0.05 or nf[2] > 0.999:
            continue
        for a in range(len(f)):
            p, q = f[a], f[(a + 1) % len(f)]
            if abs(p[2]) < 1e-4 and abs(q[2]) < 1e-4:
                i = key.get((round(p[0], 3), round(p[1], 3)))
                j = key.get((round(q[0], 3), round(q[1], 3)))
                if i is not None and j == (i + 1) % n:
                    eave[i] = nf
    for i, nf in eave.items():
        j = (i + 1) % n
        if L[i] < 0.8 or (party is not None and party[i]):
            continue
        tan = math.hypot(nf[0], nf[1]) / nf[2]
        dz = o * tan
        A = np.array([[*P[i], 0.0], [*P[j], 0.0], [*Q[j], -dz], [*Q[i], -dz]])
        fl(A, nf, roof_c)
        B = np.array([[*Q[i], -dz], [*Q[j], -dz], [*Q[j], -dz - 0.2], [*Q[i], -dz - 0.2]])
        fl(B, [nout[i, 0], nout[i, 1], 0.0], TRAUFE)
        if L[i] >= 4.0 and o > 0.3:
            C = np.array([[*P[i], -dz - 0.2], [*Q[i], -dz - 0.2], [*Q[j], -dz - 0.2], [*P[j], -dz - 0.2]])
            fl(C, [0, 0, -1.0], UNTERSICHT)
    # Ortgang: obere Kanten der senkrechten Flächen nach außen versetzt
    for f in faces:
        nf = _newell(f)
        if nf is None or abs(nf[2]) > 0.02:
            continue
        g = np.array([nf[0], nf[1]])
        g = g / max(np.hypot(*g), 1e-9)
        if party is not None:                                     # Giebel auf einer Brandwand: kein Ortgang
            lo = [key.get((round(v[0], 3), round(v[1], 3))) for v in f if abs(v[2]) < 1e-4]
            lo = [i for i in lo if i is not None]
            if len(lo) >= 2:
                i0 = lo[0] if (lo[0] + 1) % n == lo[1] else lo[1] if (lo[1] + 1) % n == lo[0] else None
                if i0 is not None and party[i0]:
                    continue
        for a in range(len(f)):
            p, q = f[a], f[(a + 1) % len(f)]
            if p[2] < 1e-4 and q[2] < 1e-4:
                continue
            if abs(p[2] - q[2]) < 1e-3:
                continue
            sh = np.array([g[0] * o, g[1] * o, 0.0])
            A = np.array([p, q, q + sh, p + sh])
            nA = _newell(A)
            if nA is None:
                continue
            if nA[2] < 0:
                nA = -nA
            fl(A, nA, roof_c)
            B = np.array([p + sh, q + sh, q + sh - [0, 0, 0.2], p + sh - [0, 0, 0.2]])
            fl(B, [g[0], g[1], 0.0], TRAUFE)
            for r in (p, q):                                      # Ecke zwischen Traufe und Ortgang schließen
                if abs(r[2]) < 1e-4:
                    i = key.get((round(r[0], 3), round(r[1], 3)))
                    if i is None:
                        continue
                    for k in (i, (i - 1) % n):
                        if k in eave:
                            tan = math.hypot(eave[k][0], eave[k][1]) / eave[k][2]
                            Tq = np.array([[*P[i], 0.0], [*(P[i] + g * o), 0.0], [*Q[i], -o * tan]])
                            nT = _newell(Tq)
                            if nT is not None:
                                fl(Tq, nT if nT[2] > 0 else -nT, roof_c)


def gauben(mesh, faces, off, roof_c, wall_c, seed, prob, wd=1.7, hf=1.45, pk=0.8, z0=0.5, nmax=4, nur=None, fac=None):
    """Giebelgauben auf steilen Dachflächen: Front mit Fenster, Wangen, kleines Satteldach (z relativ zur Traufe).
    z0 = Höhe der Gaubenfront über der Traufe (0: Zwerchhaus in der Fassadenflucht); nur = Richtung der Traufe."""
    n = 0
    for fi, f in enumerate(faces):
        nf = _newell(f)
        if nf is None or not (0.25 < nf[2] < 0.82):
            continue
        eave = None
        for a in range(len(f)):
            p, q = f[a], f[(a + 1) % len(f)]
            if abs(p[2]) < 1e-4 and abs(q[2]) < 1e-4 and math.hypot(*(q - p)[:2]) > wd + 1.2:
                eave = (p, q)
                break
        if eave is None:
            continue
        p, q = eave
        d = (q - p)[:2]
        L = math.hypot(*d)
        d = d / L
        if nur is not None and np.dot(np.array([d[1], -d[0]]), nur) < 0.9:
            continue
        if nur is None and hval(seed, 20 + fi) > prob:
            continue
        nin = np.array([-d[1], d[0]])
        if np.dot(f[:, :2].mean(0) - p[:2], nin) < 0:
            nin = -nin
        t = math.hypot(nf[0], nf[1]) / nf[2]
        a0 = z0 / t
        if f[:, 2].max() < z0 + hf + pk + 0.5:
            continue
        try:
            area2 = shapely.Polygon(f[:, :2]).buffer(-0.2)
        except Exception:
            continue
        cnt = max(1, min(nmax, int((L - 1.0) // (wd + 2.0))))
        for k in range(cnt):
            c0 = p[:2] + d * (L * (k + 1) / (cnt + 1))
            C = c0 + nin * a0
            back = (hf + pk) / t
            rect = shapely.Polygon([C - d * wd / 2 + nin * 0.05, C + d * wd / 2 + nin * 0.05,
                                    C + d * wd / 2 + nin * back, C - d * wd / 2 + nin * back])
            if z0 > 0 and not area2.contains(rect):
                continue
            FL, FR = C - d * wd / 2, C + d * wd / 2
            zt, zk = z0 + hf, z0 + hf + pk
            BL, BR, CB = FL + nin * hf / t, FR + nin * hf / t, C + nin * back
            P3 = lambda xy, z: [xy[0], xy[1], z]
            fl_ = lambda A, nrm, col: flaeche(mesh, np.asarray(A, float) + off, nrm, col)
            out = [-nin[0], -nin[1], 0.0]
            if fac is not None:                                   # Zwerchhaus: Front mit den Fenstern des Hauses
                fmesh, stil, sn, dz = fac
                ax = ACHSE[STIL_MASS[stil][0]]
                cells = max(1, int(round(wd / ax)))
                sc = cells * ax / wd
                A = np.array([P3(FL, z0), P3(FR, z0), P3(FR, zt), P3(FL, zt)], float)
                uv = np.column_stack([(100 + np.array([0, wd, wd, 0]) * sc / ax) * ax, _fac_v(A[:, 2] + dz, 0.0)])
                flaeche(fmesh, A + off, out, wall_c, uv, _fac_code(stil, 0, sn))
                T = np.array([P3(FL, zt), P3(FR, zt), P3(C, zk)], float)
                uv = np.column_stack([(100 + np.array([0, wd, wd / 2]) * sc / ax) * ax, _fac_v(T[:, 2] + dz, 0.0)])
                flaeche(fmesh, T + off, out, wall_c, uv, _fac_code(stil, OHNE_FENSTER, sn))
                n += 1
                fl_([P3(FL, z0), P3(FL, zt), P3(BL, zt)], [-d[0], -d[1], 0.0], tuple(0.9 * x for x in roof_c))
                fl_([P3(FR, z0), P3(BR, zt), P3(FR, zt)], [d[0], d[1], 0.0], tuple(0.9 * x for x in roof_c))
                for A in ([P3(FL - d * 0.15 - nin * 0.15, zt - 0.15 * pk / (wd / 2)), P3(C - nin * 0.15, zk), P3(CB, zk), P3(BL, zt)],
                          [P3(FR + d * 0.15 - nin * 0.15, zt - 0.15 * pk / (wd / 2)), P3(BR, zt), P3(CB, zk), P3(C - nin * 0.15, zk)]):
                    nA = _newell(np.asarray(A, float))
                    if nA is not None:
                        fl_(A, nA if nA[2] > 0 else -nA, roof_c)
                continue
            fl_([P3(FL, z0), P3(FR, z0), P3(FR, zt), P3(C, zk), P3(FL, zt)], out, wall_c)
            fl_([P3(FL, z0), P3(FL, zt), P3(BL, zt)], [-d[0], -d[1], 0.0], tuple(0.9 * x for x in roof_c))
            fl_([P3(FR, z0), P3(BR, zt), P3(FR, zt)], [d[0], d[1], 0.0], tuple(0.9 * x for x in roof_c))
            for A in ([P3(FL - d * 0.15 - nin * 0.15, zt - 0.15 * pk / (wd / 2)), P3(C - nin * 0.15, zk), P3(CB, zk), P3(BL, zt)],
                      [P3(FR + d * 0.15 - nin * 0.15, zt - 0.15 * pk / (wd / 2)), P3(BR, zt), P3(CB, zk), P3(C - nin * 0.15, zk)]):
                nA = _newell(np.asarray(A, float))
                if nA is not None:
                    fl_(A, nA if nA[2] > 0 else -nA, roof_c)
            ww, wh = min(0.55, wd / 2 - 0.25), min(1.05, hf - 0.35)
            W0 = C - nin * 0.02
            fl_([P3(W0 - d * (ww + 0.07), z0 + 0.22), P3(W0 + d * (ww + 0.07), z0 + 0.22),
                 P3(W0 + d * (ww + 0.07), z0 + 0.29 + wh), P3(W0 - d * (ww + 0.07), z0 + 0.29 + wh)], out, (0.86, 0.86, 0.84))
            W1 = C - nin * 0.04
            fl_([P3(W1 - d * ww, z0 + 0.29), P3(W1 + d * ww, z0 + 0.29), P3(W1 + d * ww, z0 + 0.22 + wh),
                 P3(W1 - d * ww, z0 + 0.22 + wh)], out, (0.11, 0.13, 0.16))
            n += 1
    return n


def farben(r, seed, stil, flach, alt):
    """(Wandfarbe, Dachfarbe) aus den Kartendaten, sonst nach Stil und Lage"""
    if r.get("facade_color"):
        wall_c = material_col(r.get("facade_color"), WAND_FARBE, pick(seed, PUTZ_FARBEN))
    elif stil in (SANDSTEIN, KIRCHE, TURM):
        wall_c = pick(seed, SANDSTEIN_FARBE)
    elif stil == KLINKER:
        wall_c = pick(seed, KLINKER_FARBEN)
    elif stil == HALLE:
        wall_c = pick(seed, HALLEN_FARBEN)
    elif stil == SCHEUNE:
        wall_c = pick(seed, HOLZ_FARBEN)
    elif stil == FACHWERK:
        wall_c = (0.94, 0.92, 0.86)
    elif stil in (ALTBAU, LADEN):
        wall_c = pick(seed, ALT_FARBEN)
    elif stil == GARAGE:
        wall_c = (0.80, 0.79, 0.76)
    else:
        wall_c = pick(seed, PUTZ_FARBEN)
    if flach:
        roof_c = material_col(r.get("roof_color"), DACH_FARBE, pick(seed[::-1], FLACHDACH))
    elif r.get("roof_color"):
        roof_c = material_col(r.get("roof_color"), DACH_FARBE, pick(seed[::-1], ZIEGEL))
    elif alt or stil in (FACHWERK, SCHEUNE):
        roof_c = pick(seed[::-1], ZIEGEL)
    elif stil in (KIRCHE, SANDSTEIN, BLOCK, BUERO):
        roof_c = pick(seed[::-1], SCHIEFER) if hval(seed, 5) < 0.5 else pick(seed[::-1], ZIEGEL)
    else:
        roof_c = pick(seed[::-1], ZIEGEL) if hval(seed, 5) < 0.78 else pick(seed[::-1], SCHIEFER)
    return wall_c, roof_c


def build_building(mesh, fassade, r, surf, um, idx, ov=None):
    """Ein Gebäude aus seinem Grundriss; ov überschreibt einzelne Merkmale (Wahrzeichen, Türme, Erker)."""
    ov = ov or {}
    if "geom" in ov:
        g = shapely.geometry.polygon.orient(ov["geom"], 1.0)
        return _build(mesh, fassade, r, surf, um, idx, g, ov)
    nm = ((r.get("names") or {}).get("primary") or "")
    if nm in WAHRZEICHEN:
        g = to_local(wkb.loads(r["geometry"]))
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda q: q.area)
        if abs(g.centroid.x) < 2500 and abs(g.centroid.y) < 2500:
            return WAHRZEICHEN[nm](mesh, fassade, r, surf, um, idx, shapely.geometry.polygon.orient(g.simplify(0.15), 1.0))
    g = to_local(wkb.loads(r["geometry"]))
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda q: q.area)
    if g.geom_type != "Polygon" or g.area < 4 or r.get("is_underground"):
        return
    g = shapely.geometry.polygon.orient(g.simplify(0.25), 1.0)
    if not g.is_valid or g.is_empty or g.geom_type != "Polygon":
        return
    return _build(mesh, fassade, r, surf, um, idx, g, ov)


def _build(mesh, fassade, r, surf, um, idx, g, ov):
    ext = np.asarray(g.exterior.coords)[:, :2]
    zg = surf(ext[:, 0], ext[:, 1])
    zb, zm = zg.min() - 0.4, zg.mean()
    if "zm" in ov:
        zm = ov["zm"]
        zb = min(zb, zm - 0.4)
    if "ab" in ov:                                                # Erker: Wand beginnt über dem Erdgeschoss
        zb = zm + ov["ab"]
    cls = (r.get("class") or "").lower()
    sub = (r.get("subtype") or "").lower()
    area = g.area
    seed = r["id"] + ov.get("teil", "")
    sn = int(hashlib.md5(seed.encode()).hexdigest()[:6], 16)
    if "variante" in ov:
        sn = sn - sn % 4 + ov["variante"]
    c = g.centroid
    dens, alt = um.dichte(c.x, c.y), um.altstadt(c.x, c.y)
    dist = math.hypot(c.x, c.y)
    small = area < 25 or cls in SMALL
    q = hval(seed, 1)
    mrr = g.minimum_rotated_rectangle
    mc = np.asarray(mrr.exterior.coords)[:4]
    L1, L2 = np.hypot(*(mc[1] - mc[0])), np.hypot(*(mc[2] - mc[1]))
    aspect = max(L1, L2) / max(min(L1, L2), 0.1)
    rect_fill = area / max(mrr.area, 1e-6)
    fl, H = geschosse(r, cls, area, dens, alt, small, seed)
    stil = stil_waehlen(cls, sub, area, fl, dens, alt, dist, hval(seed, 2))
    form, pitch, cap_h = dach_waehlen(cls, sub, area, alt, small, (r.get("roof_shape") or "").lower(), rect_fill, aspect,
                                      len(g.interiors) > 0, hval(seed, 4))
    nm = ((r.get("names") or {}).get("primary") or "").lower()
    turm = area < 150 and ((H or 0) > 15 or "turm" in nm or cls == "tower") and not ov
    if "fl" in ov or "H" in ov:
        fl, H = ov.get("fl"), ov.get("H")
    stil = ov.get("stil", stil)
    form, pitch, cap_h = ov.get("form", form), ov.get("pitch", pitch), ov.get("cap_h", cap_h)
    if turm:
        form, pitch, cap_h = "zelt", 68.0, 30.0
        stil = TURM if stil in (PUTZ, ALTBAU, LADEN, BLOCK, SANDSTEIN) else stil
    if SKELETT is None or len(ext) > 400:
        form = "flach"
    if form != "flach" and "dachgrund" in ov:                     # Dach über einem anderen Umriss (ohne Erker)
        dg = shapely.geometry.polygon.orient(ov["dachgrund"], 1.0)
    else:
        dg = g
    fh = GESCHOSS[STIL_MASS[stil][1]]
    gf = erdgeschoss(stil, fh)
    if stil == GARAGE:
        eave_h = 2.7
    elif stil == SCHEUNE and small:
        eave_h = 2.6
    else:
        eave_h = gf + ((fl or 1) - 1) * fh + 0.3
    # Dach (z relativ zur Traufe)
    faces, gk, P = [], None, None
    if form != "flach":
        P = np.asarray(dg.exterior.coords)[:-1, :2] - [c.x, c.y]
        Hs = [np.asarray(h.coords)[:-1, :2][::-1] - [c.x, c.y] if shapely.LinearRing(h).is_ccw else
              np.asarray(h.coords)[:-1, :2] - [c.x, c.y] for h in dg.interiors]
        try:
            faces, gk = dach_flaechen(P, Hs, form, pitch, cap_h)
        except Exception:
            faces = []
        faces = [f for f in faces if len(f) >= 3]
        if not faces:
            form = "flach"
    roof_h = max((f[:, 2].max() for f in faces), default=0.0)
    if H:                                                         # gemessene Gesamthöhe: Traufe darunter
        if roof_h > 0.45 * H:
            s = 0.45 * H / roof_h
            faces = [f * [1, 1, s] for f in faces]
            roof_h *= s
        eave_h = max(2.5, H - roof_h)
    if "traufe" in ov:
        eave_h = ov["traufe"]
    ze = zm + eave_h
    # Farben
    wall_c, roof_c = farben(r, seed, stil, form == "flach", alt)
    wall_c = ov.get("wand", wall_c)
    roof_c = ov.get("dach", roof_c)
    # Wände: Brandwände ohne Fenster, Haustür an der längsten freien Wand
    party = um.brandwand(idx, g.exterior.coords) if idx is not None and not ov.get("frei") else None
    if ov.get("blind"):                                           # Mauern: ringsum ohne Fenster
        party = np.ones(len(ext) - 1, bool)
    e = np.diff(ext, axis=0)
    Ls = np.hypot(e[:, 0], e[:, 1])
    free = Ls * (1 - party) if party is not None else Ls
    door = int(np.argmax(free)) if len(free) and free.max() > 2.5 else -1
    if ov.get("tuer") is not None:
        door = ov["tuer"]
    top = ze + (0.7 if form == "flach" and stil not in (GARAGE, SCHEUNE) and not small else 0.0)
    K, info = fassade_ring(fassade, g.exterior.coords, zb, top, zm, wall_c, stil, sn, party, door, sn % 50)
    for hole in g.interiors:
        ring = list(hole.coords)[::-1] if shapely.LinearRing(hole).is_ccw else list(hole.coords)
        K, _ = fassade_ring(fassade, ring, zb, top, zm, wall_c, stil, sn, None, -1, K)
    if form == "flach":
        if top > ze:                                              # Attika: Innenseite der Brüstung
            rings = [np.asarray(g.exterior.coords)[::-1]]
            for h in g.interiors:
                hc = np.asarray(h.coords)
                rings.append(hc if shapely.LinearRing(h).is_ccw else hc[::-1])
            for ring in rings:
                wall_quads(mesh, ring, ze - 0.05, lambda p: top, tuple(0.8 * x for x in wall_c))
        cap(mesh, g, lambda p: ze, roof_c)
        return dict(ze=ze, zm=zm, roof_h=0.0, top=top, c=(c.x, c.y))
    # geneigtes Dach
    off = np.array([c.x, c.y, ze])
    glob = [f + off for f in faces]
    for F, Fl in zip(glob, faces):
        nf = _newell(Fl)
        if nf is None:
            continue
        if abs(nf[2]) <= 0.02:
            giebel_flaeche(fassade, F, info, ze, wall_c, stil, sn, roof_h)
        elif nf[2] > 0:
            flaeche(mesh, F, nf, roof_c)
    o = 0.25 if alt else 0.3 if stil in (HALLE, KIRCHE, SANDSTEIN, KLINKER) else 0.45
    if not small and stil != GARAGE and not turm and not ov.get("ohne_ueberstand"):
        ueberstand(mesh, P, faces, o, roof_c, off, party if dg is g else None)
    # Gauben: Altstadt und ältere Wohnhäuser
    pg = 0.0 if turm else ov.get("gauben", 0.65 if alt else 0.45 if stil in (ALTBAU, FACHWERK, RENAISSANCE) else
                0.22 if stil in (PUTZ, BLOCK, LADEN, KLINKER) and not small else 0.0)
    if pg > 0 and pitch >= 33 and roof_h >= 3.3:
        gauben(mesh, faces, off, roof_c, wall_c, seed, pg)
    for zw in ov.get("zwerch", []):                               # Zwerchhäuser in der Fassadenflucht
        gauben(mesh, faces, off, ov.get("zwerch_dach", roof_c), wall_c, seed, 1.0, nur=np.asarray(zw["richtung"]),
               wd=zw.get("breite", 4.5), hf=zw.get("hoehe", 3.6), pk=zw.get("spitze", 2.6), z0=0.0, nmax=zw.get("anzahl", 3),
               fac=(fassade, stil, sn, ze - zm))
    # Schornstein auf Wohnhäusern
    if stil in (PUTZ, ALTBAU, FACHWERK, LADEN, BLOCK, KLINKER) and not small and hval(seed, 6) < 0.7 and roof_h > 1.5:
        cand = [(f, _newell(f)) for f in faces]
        cand = [(f, n) for f, n in cand if n is not None and 0.2 < n[2] < 0.97]
        if cand:
            f, nf = max(cand, key=lambda t: shapely.Polygon(t[0][:, :2]).area if len(t[0]) >= 3 else 0)
            ctr = f[:, :2].mean(0)
            tp = f[np.argmax(f[:, 2]), :2]
            p = ctr + (0.45 + 0.3 * hval(seed, 7)) * (tp - ctr)
            zp = f[0, 2] - (nf[0] * (p[0] - f[0, 0]) + nf[1] * (p[1] - f[0, 1])) / nf[2]
            dd = np.array([-nf[1], nf[0]])
            dd = dd / max(np.hypot(*dd), 1e-9)
            ch = pick(seed + "k", [(0.47, 0.27, 0.21), (0.75, 0.73, 0.70), (0.32, 0.31, 0.31)])
            _box3(mesh, p + [c.x, c.y], dd, 0.3, 0.3, ze + zp - 0.5, ze + max(zp + 1.1, min(roof_h, zp + 2.5) + 0.5), ch)
    return dict(ze=ze, zm=zm, roof_h=roof_h, top=ze + roof_h, c=(c.x, c.y), faces=glob)


# ---------------------------------------------------------------- Amtliche 3D-Gebäude (LoD2 Bayern)
# Grundriss, Wände und Dachflächen aus den Daten der Bayerischen Vermessungsverwaltung (CC BY 4.0, lod2_lesen.py).
# Fenster, Türen, Brandwände, Giebelfenster, Dachüberstand, Gauben und Schornsteine ergänzt der Weltbauer wie sonst.
LOD2_ART = [  # Gebäudefunktion (ALKIS) → Art wie in den Kartendaten
    (("31001_1",), "residential"), (("31001_2463", "31001_2465"), "garage"), (("31001_2461",), "parking"),
    (("31001_25", "31001_26", "31001_27"), "service"), (("31001_2",), "commercial"),
    (("31001_3041", "31001_3042"), "church"), (("31001_3043", "31001_3044"), "chapel"),
    (("31001_302", "31001_3065"), "school"), (("31001_305",), "hospital"), (("31001_3",), "public"),
    (("51", "53"), "roof"),
]


def lod2_art(fn):
    for pre, cls in LOD2_ART:
        if fn.startswith(pre):
            return cls
    return ""


class Lod2:
    """Gebäude aus lod2.npz: je Gebäude Grundriss (lokal), Wände und Dächer (lokal x, y, Höhe NN)."""

    def __init__(self, path):
        z = np.load(path)
        d = {k: z[k] for k in z.files}                           # einmal entpacken (npz entpackt bei jedem Zugriff)
        V, art, v0, nv = d["V"], d["p_art"], d["p_v0"], d["p_nv"]
        self.kacheln = d["kacheln"] if "kacheln" in d else None
        self.b = []
        for k in range(len(d["b_id"])):
            p0, n = int(d["b_p0"][k]), int(d["b_np"][k])
            ground, walls, roofs = [], [], []
            for q in range(p0, p0 + n):
                P = V[v0[q]:v0[q] + nv[q]]
                (ground, walls, roofs)[art[q]].append(P)
            fp = []
            for P in ground:
                try:
                    pg = Polygon(P[:, :2])
                except Exception:
                    continue
                if not pg.is_valid:
                    pg = pg.buffer(0)
                if not pg.is_empty and pg.area > 0.5:
                    fp.append(pg)
            if not fp or not roofs:
                continue
            g = fp[0] if len(fp) == 1 else shapely.unary_union(fp)
            if g.geom_type == "MultiPolygon":
                g = max(g.geoms, key=lambda x: x.area)
            if g.geom_type != "Polygon" or g.area < 2.0:
                continue
            g = shapely.geometry.polygon.orient(Polygon(g.exterior.coords), 1.0)
            grund = float(d["b_grund"][k])
            if not np.isfinite(grund):
                grund = float(min(P[:, 2].min() for P in ground))
            self.b.append(dict(id=str(d["b_id"][k]), fn=str(d["b_fn"][k]), dt=int(d["b_dt"][k]), grund=grund,
                               g=g, walls=walls, roofs=roofs))

    def abdeckung(self):
        """Fläche, für die LoD2-Kacheln geladen sind (lokal)"""
        if self.kacheln is None:
            return shapely.unary_union([b["g"].buffer(40) for b in self.b])
        from pyproj import Transformer
        tr = Transformer.from_crs(25832, 4326, always_xy=True)
        out = []
        for e, n, km in self.kacheln:
            E = np.array([e, e + km, e + km, e]) * 1000.0
            N = np.array([n, n, n + km, n + km]) * 1000.0
            lon, lat = tr.transform(E, N)
            out.append(Polygon(np.column_stack([(np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY])))
        return shapely.unary_union(out)


def _wandgruppen(walls):
    """Wandflächen derselben Gebäudekante zusammenfassen (gleiche Richtung, gleiche Flucht)."""
    items = []
    for W in walls:
        n = _newell(W)
        if n is None or abs(n[2]) > 0.2:
            continue
        h = np.array([n[0], n[1]])
        h = h / max(np.hypot(*h), 1e-9)
        d = np.array([-h[1], h[0]])
        s = W[:, :2] @ d
        if np.ptp(s) < 0.05:
            continue
        items.append(dict(W=W, d=d, h=h, s=s, t=float((W[:, :2] @ h).mean())))
    par = list(range(len(items)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for a in range(len(items)):
        A = items[a]
        for b in range(a + 1, len(items)):
            Bq = items[b]
            if A["d"] @ Bq["d"] < 0.998 or abs(A["t"] - Bq["t"]) > 0.3:
                continue
            if Bq["s"].min() > A["s"].max() + 0.3 or A["s"].min() > Bq["s"].max() + 0.3:
                continue
            par[find(a)] = find(b)
    groups = defaultdict(list)
    for a in range(len(items)):
        groups[find(a)].append(items[a])
    return list(groups.values())


def build_lod2(mesh, fassade, b, r, surf, um, idx):
    g = b["g"]
    ext = np.asarray(g.exterior.coords)[:, :2]
    zg = surf(ext[:, 0], ext[:, 1])
    zm0 = float(zg.mean())
    dz = 0.0 if abs(zm0 - b["grund"]) < 2.5 else zm0 - b["grund"]     # Gelände weicht stark ab: Haus mitnehmen
    zref = b["grund"] + dz                                            # Fußboden Erdgeschoss
    zb = min(float(zg.min()) - 0.4, zref - 0.3)
    walls = [W + [0, 0, dz] for W in b["walls"]]
    roofs = []
    for R in b["roofs"]:
        R = R + [0, 0, dz]
        n = _newell(R)
        if n is None:
            continue
        if n[2] < 0:
            R, n = R[::-1], -n
        if n[2] < 0.03:                                               # senkrechte „Dachfläche“: wie eine Wand
            walls.append(R)
            continue
        roofs.append((R, n))
    if not roofs:
        return
    for W in walls:                                                   # Wandfuß bis unter das Gelände
        W[W[:, 2] <= zref + 0.05, 2] = zb
    zr = np.concatenate([R[:, 2] for R, _ in roofs])
    ze, ztop = float(zr.min()), float(zr.max())
    flach = all(n[2] > 0.99 for _, n in roofs)
    cls = (r.get("class") or "").lower() or lod2_art(b["fn"])
    sub = (r.get("subtype") or "").lower()
    seed = r.get("id") or b["id"]
    sn = int(hashlib.md5(seed.encode()).hexdigest()[:6], 16)
    c = g.centroid
    area = g.area
    dens, alt = um.dichte(c.x, c.y), um.altstadt(c.x, c.y)
    small = area < 25 or cls in SMALL
    hoch = ze - zref
    fl = max(1, int(round((hoch - 0.6) / 3.0)))
    stil = stil_waehlen(cls, sub, area, fl, dens, alt, math.hypot(c.x, c.y), hval(seed, 2))
    if small and stil not in (GARAGE, SCHEUNE):
        stil = GARAGE if cls in GARAGEN or hoch < 3.2 else stil
    turm = area < 150 and ztop - zref > 15 and ztop - zref > 2.2 * math.sqrt(area)
    if turm and stil in (PUTZ, ALTBAU, LADEN, BLOCK, SANDSTEIN):
        stil = TURM
    wall_c, roof_c = farben(r, seed, stil, flach, alt)
    flach_c = material_col(r.get("roof_color"), DACH_FARBE, pick(seed[::-1], FLACHDACH))
    ax = ACHSE[STIL_MASS[stil][0]]
    # Wände: je Kante gleiche Fensterachsen; Brandwände ohne Fenster; Haustür an der längsten freien Kante
    groups = _wandgruppen(walls)
    info = []
    for G in groups:
        d, h, t = G[0]["d"], G[0]["h"], G[0]["t"]
        s0 = min(it["s"].min() for it in G)
        s1 = max(it["s"].max() for it in G)
        L = s1 - s0
        zlo = min(it["W"][:, 2].min() for it in G)
        probe = [d * (s0 + f * L) + h * (t + 0.6) for f in (0.25, 0.5, 0.75)]
        q = um.tree.query(shapely.points(np.array(probe)), predicate="within")
        party = len({int(a) for a, k in zip(q[0], q[1]) if k != idx}) >= 2
        info.append(dict(G=G, d=d, h=h, t=t, s0=s0, L=L, party=party, unten=zlo <= zb + 0.1))
    free = [(it["L"] if it["unten"] and not it["party"] else 0.0) for it in info]
    door = int(np.argmax(free)) if free and max(free) > 2.5 else -1
    K = sn % 50
    gable_faces = []
    for gi, it in enumerate(info):
        L = it["L"]
        cells = int(round(L / ax)) if L >= 1.7 else 0
        flag = OHNE_FENSTER if (cells == 0 or it["party"] or stil == GARAGE) else 0
        if cells and gi == door:
            Ke = TUER_ZELLE + 0.5 - cells / 2 if stil == TURM else TUER_ZELLE - cells // 2
        else:
            Ke = K
            K = (K + max(cells, 1) + 1) % 190
        scale = cells * ax / L if cells else 1.0
        d, h, t = it["d"], it["h"], it["t"]
        nrm = (h[0], h[1], 0.0)

        def emit(poly, kind, zc=None):
            for pg in getattr(poly, "geoms", [poly]):
                if pg.geom_type != "Polygon" or pg.area < 0.04:
                    continue
                Q = np.asarray(pg.exterior.coords)[:-1]
                P3 = np.column_stack([d[0] * Q[:, 0] + h[0] * t, d[1] * Q[:, 0] + h[1] * t, Q[:, 1]])
                if kind == "wand":
                    uv = np.column_stack([Ke * ax + (Q[:, 0] - it["s0"]) * scale, _fac_v(Q[:, 1], zref)])
                    flaeche(fassade, P3, nrm, wall_c, uv, _fac_code(stil, flag, sn))
                else:
                    sm = 0.5 * (Q[:, 0].min() + Q[:, 0].max())
                    gw = np.ptp(Q[:, 0])
                    gf = GIEBEL if (Q[:, 1].max() - zc >= 2.8 and gw >= 4.0 and not it["party"] and stil != GARAGE) else OHNE_FENSTER
                    uv = np.column_stack([128 * ax + ax / 2 + (Q[:, 0] - sm), _fac_v(Q[:, 1], zc)])
                    flaeche(fassade, P3, nrm, wall_c, uv, _fac_code(stil, gf, sn))
                    gable_faces.append(P3)
        for w in it["G"]:
            W, s = w["W"], w["s"]
            S2 = np.column_stack([s, W[:, 2]])
            lo, hi = s.min(), s.max()
            zl = W[np.abs(s - lo) < 0.06, 2].max()
            zr_ = W[np.abs(s - hi) < 0.06, 2].max()
            zc = min(zl, zr_)
            zt = W[:, 2].max()
            if len(W) == 4 and zt - zc < 0.05:                       # Rechteck: so wie es ist
                emit(Polygon(S2), "wand")
                continue
            try:
                pg = Polygon(S2)
                if not pg.is_valid:
                    pg = pg.buffer(0)
            except Exception:
                continue
            if zt - zc < 0.3:
                emit(pg, "wand")
                continue
            emit(pg.intersection(box(lo - 1, W[:, 2].min() - 1, hi + 1, zc)), "wand")
            emit(pg.intersection(box(lo - 1, zc, hi + 1, zt + 1)), "giebel", zc)
    # Dachflächen
    for R, n in roofs:
        flaeche(mesh, R, n, flach_c if n[2] > 0.99 else roof_c)
    if flach or small or stil == GARAGE:
        return dict(ze=ze, zm=zref, roof_h=ztop - ze, top=ztop, c=(c.x, c.y))
    # Dachüberstand, Gauben, Schornstein (relativ zur niedrigsten Traufe)
    off = np.array([c.x, c.y, ze])
    faces = [R - off for R, n in roofs if n[2] <= 0.99]
    P = ext[:-1] - [c.x, c.y]
    party = um.brandwand(idx, g.exterior.coords)
    o = 0.25 if alt else 0.3 if stil in (HALLE, KIRCHE, SANDSTEIN, KLINKER) else 0.45
    if not turm:
        ueberstand(mesh, P, faces + [F - off for F in gable_faces], o, roof_c, off, party)
    pitch = max((math.degrees(math.acos(min(1.0, n[2]))) for R, n in roofs if n[2] <= 0.99), default=0.0)
    roof_h = ztop - ze
    pg = 0.0 if turm else 0.65 if alt else 0.45 if stil in (ALTBAU, FACHWERK, RENAISSANCE) else \
        0.22 if stil in (PUTZ, BLOCK, LADEN, KLINKER) else 0.0
    if pg > 0 and pitch >= 33 and roof_h >= 3.3:
        gauben(mesh, faces, off, roof_c, wall_c, seed, pg)
    if stil in (PUTZ, ALTBAU, FACHWERK, LADEN, BLOCK, KLINKER) and hval(seed, 6) < 0.7 and roof_h > 1.5:
        cand = [(f, _newell(f)) for f in faces]
        cand = [(f, nf) for f, nf in cand if nf is not None and 0.2 < nf[2] < 0.97]
        if cand:
            f, nf = max(cand, key=lambda t_: shapely.Polygon(t_[0][:, :2]).area if len(t_[0]) >= 3 else 0)
            ctr = f[:, :2].mean(0)
            tp = f[np.argmax(f[:, 2]), :2]
            p = ctr + (0.45 + 0.3 * hval(seed, 7)) * (tp - ctr)
            zp = f[0, 2] - (nf[0] * (p[0] - f[0, 0]) + nf[1] * (p[1] - f[0, 1])) / nf[2]
            dd = np.array([-nf[1], nf[0]])
            dd = dd / max(np.hypot(*dd), 1e-9)
            ch = pick(seed + "k", [(0.47, 0.27, 0.21), (0.75, 0.73, 0.70), (0.32, 0.31, 0.31)])
            _box3(mesh, p + [c.x, c.y], dd, 0.3, 0.3, ze + zp - 0.5, ze + max(zp + 1.1, min(roof_h, zp + 2.5) + 0.5), ch)
    return dict(ze=ze, zm=zref, roof_h=roof_h, top=ztop, c=(c.x, c.y))


# ---------------------------------------------------------------- Coburger Wahrzeichen
# Grundrisse aus den Kartendaten; Höhen, Dächer, Türme, Erker und Zwerchhäuser nach Fotos (Wikimedia Commons) und Augenmaß
MARKT = np.array([5.0, 5.0])                                       # Mitte des Marktplatzes (lokal)
SCHIEFER_DACH = (0.29, 0.30, 0.33)


def _zm(surf, g):
    ext = np.asarray(g.exterior.coords)[:, :2]
    return float(surf(ext[:, 0], ext[:, 1]).mean())


def _aussen_zu(g, ziel):
    """Außennormale der Wand, die am besten zum Ziel zeigt"""
    P = np.asarray(g.exterior.coords)[:, :2]
    best, bn = -2, None
    for a in range(len(P) - 1):
        e = P[a + 1] - P[a]
        L = math.hypot(*e)
        if L < 6:
            continue
        nrm = np.array([e[1], -e[0]]) / L
        m = (P[a] + P[a + 1]) / 2
        dz = ziel - m
        sc = float(np.dot(nrm, dz / max(math.hypot(*dz), 1e-9))) + L / 200
        if sc > best:
            best, bn = sc, nrm
    return bn


def _groesstes(g):
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda q: q.area)
    return shapely.geometry.polygon.orient(g, 1.0)


def _lm_einfach(**kw):
    def f(mesh, fassade, r, surf, um, idx, g):
        ov = dict(kw)
        ov["geom"] = g
        build_building(mesh, fassade, r, surf, um, idx, ov)
    return f


def _drehkoerper(mesh, cx, cy, z0, profil, col, n=8, rot=math.pi / 8, deckel=True):
    """Drehkörper aus einem Profil [(Radius, Höhe), …] von unten nach oben: Hauben, Helme, Laternen, Konsolen, Sockel"""
    a = rot + np.linspace(0, 2 * math.pi, n + 1)
    ca, sa = np.cos(a), np.sin(a)
    for (r0, h0), (r1, h1) in zip(profil[:-1], profil[1:]):
        for k in range(n):
            P = [(cx + r0 * ca[k], cy + r0 * sa[k], z0 + h0), (cx + r0 * ca[k + 1], cy + r0 * sa[k + 1], z0 + h0),
                 (cx + r1 * ca[k + 1], cy + r1 * sa[k + 1], z0 + h1), (cx + r1 * ca[k], cy + r1 * sa[k], z0 + h1)]
            if r1 < 1e-4:
                P = P[:3]
            elif r0 < 1e-4:
                P = [P[0], P[2], P[3]]
            nrm = _newell(np.asarray(P))
            if nrm is not None:
                flaeche(mesh, P, nrm, col)
    if deckel:
        for (r, h), up in ((profil[0], -1.0), (profil[-1], 1.0)):
            if r > 1e-4:
                flaeche(mesh, [(cx + r * ca[k], cy + r * sa[k], z0 + h) for k in range(n)], np.array([0.0, 0.0, up]), col)


def _profil(form, R, H=None):
    """Helmformen nach den Webcam-Bildern der Stadt Coburg (Radius R an der Traufe)"""
    if form == "spitz":
        return [(R, 0.0), (0.0, H or 2.6 * R)]
    if form == "zwiebel":
        return [(R, 0.0), (1.22 * R, 0.35 * R), (1.18 * R, 0.7 * R), (0.8 * R, 1.05 * R), (0.32 * R, 1.35 * R), (0.12 * R, 1.6 * R),
                (0.0, (H or 2.7 * R))]
    if form == "welsch":                                         # Welsche Haube: Glocke, Einschnürung, Laterne, kleine Zwiebel, Spitze
        return [(R, 0.0), (1.08 * R, 0.18 * R), (1.02 * R, 0.5 * R), (0.62 * R, 0.86 * R), (0.3 * R, 1.0 * R), (0.3 * R, 1.62 * R),
                (0.42 * R, 1.75 * R), (0.36 * R, 2.0 * R), (0.1 * R, 2.2 * R), (0.06 * R, 2.2 * R), (0.0, H or 3.6 * R)]
    if form == "glocke":
        return [(R, 0.0), (1.06 * R, 0.2 * R), (0.92 * R, 0.6 * R), (0.5 * R, 0.92 * R), (0.14 * R, 1.06 * R), (0.0, H or 1.9 * R)]
    raise ValueError(form)


def _achteck(ctr, rad):
    return Polygon([np.asarray(ctr) + rad * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8])


ROTER_SANDSTEIN = (0.58, 0.30, 0.26)
DUNKEL_SCHIEFER = (0.20, 0.21, 0.23)


def _erker(mesh, fassade, r, surf, um, idx, piece, k, wand, traufe, zm, helm, variante=None, ab=3.6):
    """Coburger Eckerker: achteckig auf einer Konsole über dem Erdgeschoss, mit Helm über die Traufe hinaus"""
    ctr = np.asarray(piece.centroid.coords[0])
    rad = max(1.5, math.sqrt(piece.area / math.pi) * 1.15)
    erk = _achteck(ctr, rad)
    ov = dict(geom=erk, teil=f"erker{k}", stil=RENAISSANCE, wand=wand, form="flach", H=traufe + 1.6, zm=zm, ab=ab,
              gauben=0.0, frei=True, ohne_ueberstand=True, dach=DUNKEL_SCHIEFER, tuer=-1)
    if variante is not None:
        ov["variante"] = variante
    res = build_building(mesh, fassade, r, surf, um, idx, ov)
    rr = rad / math.cos(math.pi / 8)
    _drehkoerper(mesh, ctr[0], ctr[1], zm + ab - 1.5, [(0.25, 0.0), (0.5 * rr, 0.6), (rr * 1.02, 1.5)], ROTER_SANDSTEIN)
    if res:
        _drehkoerper(mesh, ctr[0], ctr[1], res["ze"] - 0.05, [(rr * 1.06, 0.0), (rr * 1.06, 0.25)], ROTER_SANDSTEIN)
        _drehkoerper(mesh, ctr[0], ctr[1], res["ze"] + 0.2, _profil(helm, rr * 1.05, 2.9 * rr if helm == "spitz" else None),
                     DUNKEL_SCHIEFER)


def _lm_renaissance(wand, zwerch, dach, helm, variante=None, dachreiter=False):
    """Stadthaus und Rathaus am Markt (nach den Webcam-Bildern der Stadt Coburg): Putz mit Gewänden, steiles Dach,
    Zwerchhäuser bzw. Dreiecksgiebel zum Markt, achteckige Eckerker auf Konsolen mit Helm, beim Rathaus ein Dachreiter"""
    def f(mesh, fassade, r, surf, um, idx, g):
        zm = _zm(surf, g)
        haupt = _groesstes(g.buffer(-1.7, join_style=2).buffer(1.7, join_style=2)).simplify(0.2)
        ri = _aussen_zu(haupt, MARKT)
        zw = [dict(zwerch, richtung=ri)]
        traufe = 13.0
        ov = dict(geom=haupt, stil=RENAISSANCE, wand=wand, dach=dach, form="walm", pitch=58.0, cap_h=14.0,
                  traufe=traufe, zm=zm, gauben=0.35, zwerch=zw, zwerch_dach=dach, frei=False,
                  tuer=-1 if ri is None else None)
        if variante is not None:
            ov["variante"] = variante
        res = build_building(mesh, fassade, r, surf, um, idx, ov)
        if dachreiter and res and res.get("faces"):
            top = max(F[:, 2].max() for F in res["faces"])
            cx, cy = res["c"]
            _drehkoerper(mesh, cx, cy, top - 1.2, [(1.55, 0.0), (1.55, 3.6)], (0.86, 0.83, 0.75))
            _drehkoerper(mesh, cx, cy, top + 2.4, [(1.75, 0.0), (1.75, 0.3)], (0.86, 0.83, 0.75))
            _drehkoerper(mesh, cx, cy, top + 2.7, _profil("zwiebel", 1.5, 5.2), DUNKEL_SCHIEFER)
        rest = g.difference(haupt.buffer(0.05, join_style=2))
        for k, piece in enumerate(getattr(rest, "geoms", [rest])):
            if piece.geom_type != "Polygon" or piece.area < 2.0:
                continue
            _erker(mesh, fassade, r, surf, um, idx, piece, k, wand, traufe, zm, helm, variante)
    return f


def _albert(mesh, surf):
    """Prinz-Albert-Denkmal auf dem Markt: Bronzefigur auf Granitsockel, rundes Brunnenbecken"""
    x, y = 3.0, 9.0
    z = float(surf.at(x, y))
    q = math.sqrt(2)
    granit, hell, bronze = (0.50, 0.50, 0.49), (0.60, 0.59, 0.56), (0.21, 0.27, 0.23)
    _drehkoerper(mesh, x, y, z - 0.2, [(5.6, 0.0), (5.6, 0.62), (5.25, 0.62), (5.25, 0.42)], hell, n=28, rot=0.0, deckel=False)
    flaeche(mesh, [(x + 5.25 * math.cos(a), y + 5.25 * math.sin(a), z + 0.3) for a in np.linspace(0, 2 * math.pi, 29)[:-1]],
            np.array([0.0, 0.0, 1.0]), (0.30, 0.40, 0.45))
    _drehkoerper(mesh, x, y, z - 0.2, [(2.2 * q, 0.0), (2.2 * q, 0.75), (1.75 * q, 0.75), (1.75 * q, 1.1), (1.5 * q, 1.1), (1.5 * q, 1.6),
                                       (1.3 * q, 1.75), (1.3 * q, 4.6), (1.55 * q, 4.75), (1.55 * q, 5.1), (1.0 * q, 5.1), (1.0 * q, 5.6)],
                 granit, n=4, rot=math.pi / 4)
    fig = [(0.55, 0.0), (0.62, 0.25), (0.5, 1.2), (0.4, 1.7), (0.55, 1.95), (0.52, 2.2), (0.18, 2.35), (0.2, 2.45), (0.24, 2.7),
           (0.17, 2.9), (0.0, 3.0)]
    _drehkoerper(mesh, x, y, z + 5.4, fig, bronze, n=10)


def _lm_moriz(mesh, fassade, r, surf, um, idx, g):
    """St. Moriz (nach dem Webcam-Bild): Sandsteinkirche mit Schieferdach, zwei ungleiche Westtürme mit achteckigem
    Aufsatz: Nordturm mit Welscher Haube, Laterne und Spitze, Südturm niedriger mit glockenförmiger Haube"""
    zm = _zm(surf, g)
    stein = (0.66, 0.60, 0.52)
    build_building(mesh, fassade, r, surf, um, idx, dict(geom=g, stil=KIRCHE, wand=stein, form="sattel", pitch=58.0, cap_h=16.0,
                                                         traufe=14.5, zm=zm, gauben=0.0, dach=SCHIEFER_DACH, frei=True))
    mc = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]
    e1, e2 = mc[1] - mc[0], mc[2] - mc[1]
    if math.hypot(*e1) < math.hypot(*e2):
        mc = np.roll(mc, -1, 0)
        e1, e2 = e2, mc[2] - mc[1]
    # Ecken 0-1 und 2-3 sind die Langseiten; Westende = kurze Seite mit kleinerem x
    ends = [(mc[1], mc[2]), (mc[3], mc[0])]
    west = min(ends, key=lambda t: (t[0][0] + t[1][0]) / 2)
    a, b = west
    uin = (mc[0] + mc[1] + mc[2] + mc[3]) / 4 - (a + b) / 2
    uin /= math.hypot(*uin)
    vab = (b - a) / math.hypot(*(b - a))
    s = 8.6
    for k, (ecke, vin) in enumerate([(a, vab), (b, -vab)]):
        nord = ecke[1] >= (a[1] + b[1]) / 2
        schaft, acht = (40.0, 48.0) if nord else (30.0, 36.0)
        sq = Polygon([ecke + uin * 0.4 + vin * 0.4, ecke + uin * s + vin * 0.4, ecke + uin * s + vin * s, ecke + uin * 0.4 + vin * s])
        build_building(mesh, fassade, r, surf, um, idx,
                       dict(geom=sq, teil=f"turm{k}", stil=TURM, wand=stein, form="flach", H=schaft, zm=zm, gauben=0.0,
                            dach=SCHIEFER_DACH, frei=True, ohne_ueberstand=True, tuer=-1))
        ctr = np.asarray(sq.centroid.coords[0])
        rad = s / 2 - 0.55
        build_building(mesh, fassade, r, surf, um, idx,
                       dict(geom=_achteck(ctr, rad), teil=f"acht{k}", stil=TURM, wand=stein, form="flach", H=acht, zm=zm,
                            ab=schaft - 0.3, gauben=0.0, dach=SCHIEFER_DACH, frei=True, ohne_ueberstand=True, tuer=-1))
        rr = rad / math.cos(math.pi / 8)
        if nord:
            _drehkoerper(mesh, ctr[0], ctr[1], zm + acht + 0.6, _profil("welsch", rr * 1.02, 16.0), DUNKEL_SCHIEFER)
        else:
            _drehkoerper(mesh, ctr[0], ctr[1], zm + acht + 0.6, _profil("glocke", rr * 1.0, 8.5), DUNKEL_SCHIEFER)


# Veste Coburg: Bauten nach Namen; Ringmauern aus den Kartendaten (city_wall, wall, retaining_wall), Wald am Festungsberg
VESTE = np.array([1160.0, 640.0])
VESTE_WAND = (0.90, 0.86, 0.76)
VESTE_DACH = (0.56, 0.25, 0.17)


def _veste(fl, pitch=55.0, form="sattel", **kw):
    return _lm_einfach(stil=SANDSTEIN, wand=VESTE_WAND, dach=VESTE_DACH, form=form, pitch=pitch, cap_h=12.0, fl=fl,
                       gauben=0.25, frei=True, **kw)


def build_mauern(infra, surf, um, tiles, T):
    """Mauern der Veste: Stücke von 5 m (oben gestuft dem Hang nach), Ringmauern mit Zinnen außen"""
    n = 0
    for i, r in enumerate(infra):
        cls = r.get("class")
        if cls not in ("city_wall", "wall", "retaining_wall"):
            continue
        ln = to_local(wkb.loads(r["geometry"]))
        if ln.geom_type != "LineString" or ln.distance(Point(*VESTE)) > 280:
            continue
        h, d = {"city_wall": (10.0, 1.8), "wall": (6.0, 1.2), "retaining_wall": (1.2, 1.0)}[cls]
        L = ln.length
        m = max(1, int(round(L / 5.0)))
        for k in range(m):
            seg = substring(ln, k * L / m, (k + 1) * L / m)
            if seg.length < 0.5:
                continue
            poly = seg.buffer(d / 2, cap_style=2, join_style=2)
            if poly.geom_type != "Polygon" or poly.area < 0.5:
                continue
            P = np.asarray(poly.exterior.coords)[:, :2]
            zg = surf(P[:, 0], P[:, 1])
            zm = float(zg.max() if cls == "retaining_wall" else zg.mean())
            ctr = poly.centroid
            key = (int(math.floor(ctr.x / T)), int(math.floor(ctr.y / T)))
            rr = {"id": f"veste-{cls}-{i}-{k}", "class": "wall", "subtype": "", "names": {}}
            res = build_building(tiles[key]["farbig"], tiles[key]["fassade"], rr, surf, um, None,
                                 dict(geom=shapely.geometry.polygon.orient(poly, 1.0), stil=TURM, wand=(0.80, 0.76, 0.67),
                                      dach=(0.56, 0.54, 0.50), form="flach", H=h, zm=zm, frei=True, blind=True, tuer=-1,
                                      ohne_ueberstand=True, gauben=0.0))
            n += 1
            if cls != "city_wall" or not res:
                continue
            c0, c1 = np.asarray(seg.coords[0]), np.asarray(seg.coords[-1])
            e = c1 - c0
            le = math.hypot(*e)
            if le < 1.0:
                continue
            dd = e / le
            nrm = np.array([dd[1], -dd[0]])
            if np.dot(nrm, (c0 + c1) / 2 - VESTE) < 0:
                nrm = -nrm
            for t in np.arange(0.7, le - 0.4, 1.6):
                p = c0 + dd * t + nrm * (d / 2 - 0.25)
                _box3(tiles[key]["farbig"], p, dd, 0.42, 0.25, res["ze"] - 0.05, res["ze"] + 1.0, (0.80, 0.76, 0.67))
    return n


def festungswald(dem, bpolys, wohnen):
    """Wald am Festungsberg: Hang um die Veste über 70 m (350 m ü. NN) bis 650 m Abstand, ohne Burg, Häuser und Wohngebiete"""
    G = 10.0
    xs = np.arange(VESTE[0] - 600, VESTE[0] + 600, G)
    ys = np.arange(VESTE[1] - 600, VESTE[1] + 600, G)
    X, Y = np.meshgrid(xs, ys)
    Z = dem(X.ravel(), Y.ravel()).reshape(X.shape)
    m = (Z > 70.0) & (np.hypot(X - VESTE[0], Y - VESTE[1]) < 650)
    cells = [box(x - G / 2, y - G / 2, x + G / 2, y + G / 2) for x, y in zip(X[m], Y[m])]
    if not cells:
        return []
    wald = shapely.union_all(cells).buffer(4).buffer(-4)
    burg = Point(*VESTE).buffer(110)
    nah = [b for b in bpolys if b.distance(Point(*VESTE)) < 700]
    wald = wald.difference(burg)
    if nah:
        wald = wald.difference(shapely.union_all([b.buffer(8) for b in nah]))
    wo = [w for w in wohnen if w.distance(Point(*VESTE)) < 700]
    if wo:
        wald = wald.difference(shapely.union_all(wo))
    return [(q, None) for q in _polys(wald)]


def build_bahnsteige(infra, surf, tiles, T):
    """Bahnsteige (76 cm über dem Gelände) mit Kante; in Coburg mit Bahnsteigdach auf Stützen"""
    n = 0
    for r in infra:
        if r.get("class") != "platform":
            continue
        g = to_local(wkb.loads(r["geometry"]))
        if g.geom_type != "Polygon" or g.area < 20:
            continue
        g = shapely.geometry.polygon.orient(g.simplify(0.2), 1.0)
        ctr = g.centroid
        key = (int(math.floor(ctr.x / T)), int(math.floor(ctr.y / T)))
        if key not in tiles:
            continue
        m = tiles[key]["farbig"]
        P = np.asarray(g.exterior.coords)[:, :2]
        z0 = float(surf(P[:, 0], P[:, 1]).min())
        top = z0 + 0.76
        wall_quads(m, g.exterior.coords, z0 - 0.3, lambda p: top, BETON)
        cap(m, g, lambda p: top, (0.56, 0.55, 0.53))
        n += 1
        name = ((r.get("names") or {}).get("primary") or "")
        mrr = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]
        e1, e2 = mrr[1] - mrr[0], mrr[2] - mrr[1]
        if math.hypot(*e1) < math.hypot(*e2):
            mrr = np.roll(mrr, -1, 0)
            e1, e2 = e2, mrr[2] - mrr[1]
        lang, breit = math.hypot(*e1), math.hypot(*e2)
        if name != "Coburg" or lang < 30 or breit < 4:
            continue
        dd, dq = e1 / lang, e2 / breit
        mid = mrr[0] + e2 / 2
        a0, a1 = 6.0, lang - 6.0
        hw = min(3.2, breit / 2 - 0.3)
        roof = [mid + dd * a0 - dq * hw, mid + dd * a1 - dq * hw, mid + dd * a1 + dq * hw, mid + dd * a0 + dq * hw]
        rp = Polygon(roof)
        rp = shapely.geometry.polygon.orient(rp, 1.0)
        wall_quads(m, rp.exterior.coords, top + 3.6, lambda p: top + 3.9, (0.30, 0.32, 0.34))
        cap(m, rp, lambda p: top + 3.9, (0.42, 0.44, 0.46))
        for t in np.arange(a0 + 2, a1 - 1, 10.0):
            p = mid + dd * t
            _box3(m, p, dd, 0.13, 0.13, top, top + 3.6, (0.30, 0.32, 0.34))
    return n


TORTURM = dict(stil=TURM, wand=(0.90, 0.86, 0.77), form="zelt", pitch=70.0, cap_h=14.0, gauben=0.0, frei=True)


def _lm_tor(**kw):
    """Torturm: Durchfahrt auf den beiden Seiten, die zur Straße zeigen (längste Achse des Durchgangs)"""
    def f(mesh, fassade, r, surf, um, idx, g):
        P = np.asarray(g.exterior.coords)[:, :2]
        e = np.diff(P, axis=0)
        L = np.hypot(e[:, 0], e[:, 1])
        mrr = np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:3]
        ax_ = mrr[1] - mrr[0]
        ax_ = ax_ / max(math.hypot(*ax_), 1e-9)
        # Wände quer zur Straße: die zwei längsten, deren Richtung etwa quer zur kürzeren Rechteckseite liegt
        par = [abs(float(np.dot(e[k] / max(L[k], 1e-9), ax_))) for k in range(len(e))]
        cand = sorted(range(len(e)), key=lambda k: -L[k])
        a = cand[0]
        b = next((k for k in cand[1:] if float(np.dot(e[k], e[a])) < -0.8 * L[k] * L[a]), None)
        ov = dict(kw, geom=g, tuer=[a] if b is None else [a, b])
        build_building(mesh, fassade, r, surf, um, idx, ov)
    return f
WAHRZEICHEN = {
    "Sankt Moriz": _lm_moriz,
    "Stadthaus": _lm_renaissance((0.95, 0.94, 0.90), dict(anzahl=3, breite=5.2, hoehe=3.8, spitze=3.0), SCHIEFER_DACH, "spitz"),
    "Rathaus": _lm_renaissance((0.72, 0.78, 0.84), dict(anzahl=1, breite=11.0, hoehe=1.0, spitze=3.4), (0.55, 0.27, 0.18), "zwiebel",
                               variante=3, dachreiter=True),
    "Fürstenbau": _veste(3),
    "Steinerne Kemenate": _veste(3),
    "Herzogin-Bau": _veste(3, 52.0),
    "Carl-Eduard-Bau": _veste(3, 50.0),
    "Hohes Haus": _veste(4, 58.0),
    "Gedeckte Batterie": _veste(1, 40.0),
    "Burgschänke": _veste(2, 50.0),
    "Gästehaus": _veste(2, 50.0),
    "Lutherkapelle": _lm_einfach(stil=KIRCHE, wand=VESTE_WAND, dach=VESTE_DACH, form="sattel", pitch=55.0, cap_h=8.0, H=13.0,
                                 gauben=0.0, frei=True),
    "Schloss Ehrenburg": _lm_einfach(stil=SANDSTEIN, wand=(0.91, 0.85, 0.71), dach=SCHIEFER_DACH, form="walm", pitch=45.0,
                                     cap_h=9.0, fl=3, gauben=0.5, frei=True),
    "Landestheater Coburg": _lm_einfach(stil=SANDSTEIN, wand=(0.93, 0.89, 0.78), dach=SCHIEFER_DACH, form="walm", pitch=30.0,
                                        cap_h=6.0, fl=3, gauben=0.0),
    "Spitaltor": _lm_tor(H=34.0, dach=SCHIEFER_DACH, **TORTURM),
    "Ketschentor": _lm_tor(H=30.0, dach=ZIEGEL[0], **TORTURM),
    "Judentor": _lm_tor(H=24.0, dach=ZIEGEL[1], **TORTURM),
    "Hexenturm": _lm_einfach(H=18.0, dach=ZIEGEL[3], **TORTURM),
    "Blauer Turm": _lm_einfach(H=40.0, dach=(0.30, 0.36, 0.47), **dict(TORTURM, pitch=66.0)),
    "Roter Turm": _lm_einfach(H=40.0, dach=ZIEGEL[2], **dict(TORTURM, pitch=66.0)),
    "Bulgarenturm": _lm_einfach(H=40.0, dach=SCHIEFER_DACH, **dict(TORTURM, pitch=66.0)),
}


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
           "village_green": (126, 150, 86), "stadium": (110, 140, 80), "golf_course": (110, 150, 80),
           "plaza": (140, 134, 124), "pedestrian": (140, 134, 124)}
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
            col = srgb2lin(A["c"]).astype(np.float32)
            if "a" in A:                                   # Fassaden: Alpha = Stilkennung / 255 (siehe Betrachter)
                attrs["COLOR_0"] = add_acc(np.column_stack([col, A["a"]]).astype(np.float32), "VEC4", 5126, 34962)
            else:
                attrs["COLOR_0"] = add_acc(col, "VEC3", 5126, 34962)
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
             "extras": {"uv": "u: Meter entlang der Wand (Fensterachsen zentriert, Achse 200 = Tür), v: Höhe über Gelände + 30",
                        "farbe_alpha": "Stil + 16 × Kennung (1 fensterlos, 2 Giebel) + 64 × Variante, geteilt durch 255"}},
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


def build_sidewalks(walk, cut, bpolys, extra, surf, tiles, T, keys, plaetze=(), carcut=()):
    """Gehwege innerorts: Streifen neben der Fahrbahn (Breite nach Straßenklasse) abzüglich Fahrbahnen, Plätze, Gleise,
    Gebäude, Gewässer und Betriebshof; Kanten als Bordstein bis unter das Gelände. Je Kachel zugeschnitten.
    Dazu Plätze und Fußgängerzonen als Pflaster in Gehweghöhe, nur Fahrstraßen schneiden sie."""
    if not walk:
        return 0
    wt = shapely.STRtree([l for l, _, _ in walk])
    ct = shapely.STRtree([l for l, _ in cut])
    cct = shapely.STRtree([l for l, _ in carcut]) if carcut else None
    pt = shapely.STRtree(list(plaetze)) if plaetze else None
    bt = shapely.STRtree(bpolys) if bpolys else None
    et = shapely.STRtree(extra) if extra else None
    tris = 0
    for key in sorted(keys):
        x0, y0, x1, y1 = key[0] * T, key[1] * T, (key[0] + 1) * T, (key[1] + 1) * T
        tb = box(x0, y0, x1, y1)
        wi = wt.query(tb.buffer(6.0))
        pi = pt.query(tb) if pt is not None else []
        if not len(wi) and not len(pi):
            continue
        S = shapely.union_all([walk[i][0].buffer(walk[i][1] / 2 + walk[i][2], quad_segs=3) for i in wi]).intersection(tb.buffer(1.0))
        U = shapely.union_all([cut[i][0].buffer(cut[i][1] / 2, quad_segs=3) for i in ct.query(tb.buffer(14.0))])
        S = S.difference(U)
        P = shapely.Polygon()
        if len(pi):
            P = shapely.union_all([plaetze[i] for i in pi]).intersection(tb.buffer(1.0))
            if cct is not None:
                P = P.difference(shapely.union_all([carcut[i][0].buffer(carcut[i][1] / 2, quad_segs=3) for i in cct.query(tb.buffer(14.0))]))
            S = S.difference(P)
        for part, farbe in ((S, GEHWEG), (P, PLATZ)):
            tris += _belag(part, farbe, key, bt, bpolys, et, extra, surf, tiles, T)
    return tris


def _belag(S, farbe, key, bt, bpolys, et, extra, surf, tiles, T):
    """Gehweg- oder Platzfläche einer Kachel in Gehweghöhe mit Bordsteinkanten"""
    if S.is_empty:
        return 0
    tris = 0
    if True:
        x0, y0, x1, y1 = key[0] * T, key[1] * T, (key[0] + 1) * T, (key[1] + 1) * T
        tb = box(x0, y0, x1, y1)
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
            m.add(P, (0, 1, 0), farbe, tri)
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
def lod2_einpassen(lod, brows, bgeom):
    """Gebäude aus den Kartendaten im LoD2-Gebiet durch die amtlichen ersetzen. Wahrzeichen bleiben (eigener Nachbau);
    die amtlichen Gebäude übernehmen Art, Kennung und Farben des Kartengebäudes, das sie am meisten überdecken."""
    cov = lod.abdeckung()
    shapely.prepare(cov)
    cx = np.array([g.centroid.x if not g.is_empty else 1e9 for g in bgeom])
    cy = np.array([g.centroid.y if not g.is_empty else 1e9 for g in bgeom])
    drin = shapely.contains_xy(cov, cx, cy)
    keep_r, keep_g, lm = [], [], []
    for r, g, inn in zip(brows, bgeom, drin):
        if g.is_empty:
            continue
        nm = ((r.get("names") or {}).get("primary") or "")
        if nm in WAHRZEICHEN and abs(g.centroid.x) < 2500 and abs(g.centroid.y) < 2500:
            lm.append(g)
        elif inn:
            continue
        keep_r.append(r)
        keep_g.append(g)
    tree = shapely.STRtree(bgeom)
    lm_tree = shapely.STRtree(lm) if lm else None
    out_b, out_r = [], []
    for b in lod.b:
        g = b["g"]
        if lm_tree is not None and any(g.intersection(lm[j]).area > 0.3 * g.area for j in lm_tree.query(g)):
            continue
        best, ba = None, 0.0
        for j in tree.query(g):
            try:
                a = g.intersection(bgeom[j]).area
            except Exception:
                continue
            if a > ba:
                best, ba = j, a
        r = brows[best] if best is not None and ba > 0.3 * min(g.area, bgeom[best].area) else {}
        out_b.append(b)
        out_r.append(r)
    print(f"LoD2: {len(out_b)} amtliche Gebäude, {len(keep_r)} aus den Kartendaten (außerhalb oder Wahrzeichen), "
          f"{sum(1 for r in out_r if r)} mit Kartenmerkmalen", flush=True)
    return keep_r, keep_g, out_b, out_r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("dem")
    ap.add_argument("out")
    ap.add_argument("--kachel", type=float, default=2000.0)
    ap.add_argument("--raster", type=float, default=20.0)
    ap.add_argument("--dgm", default=None, help="amtliches Geländeraster (dgm_raster.py)")
    ap.add_argument("--lod2", default=None, help="amtliche 3D-Gebäude (lod2_lesen.py)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    T = a.kachel
    dem = Dem(a.dem, a.dgm)
    rd = lambda n: pq.read_table(os.path.join(a.raw, n + ".parquet")).to_pylist()
    tiles = defaultdict(lambda: {"farbig": Mesh(), "fassade": Mesh(), "wasser": Mesh(), "roads": []})

    surf = Surface(dem, a.raster)
    brows = rd("building")
    bgeom = [to_local(wkb.loads(r["geometry"])) for r in brows]
    bgeom = [g if g.is_valid else g.buffer(0) for g in bgeom]
    lod_b, lod_r = [], []
    if a.lod2:
        brows, bgeom, lod_b, lod_r = lod2_einpassen(Lod2(a.lod2), brows, bgeom)
    alle = [g for g in bgeom if not g.is_empty] + [b["g"] for b in lod_b]
    bpts = np.array([g.centroid.coords[0][:2] for g in alle])
    edges, walk, cut, carcut = build_roads(rd("segment"), surf, tiles, T, bpts)
    print("Straßen fertig", flush=True)
    infra = rd("infrastructure")
    graph = car_graph(edges)
    ampeln = build_signals(graph, infra, surf, tiles, T)
    n_lamp, n_sign = build_furniture(graph, infra, cut, surf, tiles, T)
    print(f"Laternen {n_lamp}, Vorfahrtschilder {n_sign}", flush=True)
    nb = 0
    um = Umfeld([g if not g.is_empty else Point(0, 0).buffer(0.01) for g in bgeom] + [b["g"] for b in lod_b])
    for idx, r in enumerate(brows):
        g = wkb.loads(r["geometry"])
        c = to_local(g.centroid)
        key = (int(math.floor(c.x / T)), int(math.floor(c.y / T)))
        build_building(tiles[key]["farbig"], tiles[key]["fassade"], r, surf, um, idx)
        nb += 1
    for k, (b, r) in enumerate(zip(lod_b, lod_r)):
        c = b["g"].centroid
        key = (int(math.floor(c.x / T)), int(math.floor(c.y / T)))
        try:
            build_lod2(tiles[key]["farbig"], tiles[key]["fassade"], b, r, surf, um, len(bgeom) + k)
        except Exception as ex:
            print("LoD2-Gebäude", b["id"], "übersprungen:", ex, flush=True)
        nb += 1
    print("Gebäude", nb, "Dachskelett:", "CGAL" if SKELETT else "fehlt (Flachdächer)", flush=True)
    _albert(tiles[(0, 0)]["farbig"], surf)
    print("Veste-Mauern:", build_mauern(infra, surf, um, tiles, T), "Stücke; Bahnsteige:", build_bahnsteige(infra, surf, tiles, T), flush=True)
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
    wald_veste = festungswald(dem, alle,
                              [g for g, c in lu if c == "residential" and g.geom_type in ("Polygon", "MultiPolygon")])
    layers = [
        (lc, lambda s: LANDCOVER.get(s), None),
        (lu, lambda s: LANDUSE.get(s), None),
        (wald_veste, lambda s: LANDCOVER["forest"], None),
        (water_polys, lambda s: (70, 104, 124), None),
        (water_lines, lambda s: (70, 104, 124), lambda s: {"river": 8.0, "canal": 6.0, "stream": 2.5}.get(s, 1.5)),
        ([(Polygon(depot["flaeche_xy"]), None)], lambda s: (92, 92, 95), None),     # Betriebshof: kein Wald, keine Bäume
    ]
    x0, y0 = (10.90 - LON0) * KX, (50.225 - LAT0) * KY
    x1, y1 = (11.16 - LON0) * KX, (50.36 - LAT0) * KY
    keys = {(i, j) for i in range(int(math.floor(x0 / T)), int(math.floor(x1 / T)) + 1)
            for j in range(int(math.floor(y0 / T)), int(math.floor(y1 / T)) + 1)}
    extra = [g for g, _ in water_polys if g.area > 1] + [Polygon(depot["flaeche_xy"]).buffer(1.0)]
    plaetze = [g.buffer(0) for g, c in lu if c in ("plaza", "pedestrian") and g.geom_type in ("Polygon", "MultiPolygon")]
    n = build_sidewalks(walk, cut, alle, extra, surf, tiles, T, keys, plaetze, carcut)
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
                   "Gelände und 3D-Gebäude (DGM1, LoD2): Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, CC BY 4.0; "
                   "außerhalb Bayerns Gelände: Mapzen/Tilezen Terrain Tiles auf AWS (SRTM, EU-DEM u. a.); "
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
