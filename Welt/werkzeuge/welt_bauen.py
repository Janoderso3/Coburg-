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


def dashes(mesh, xy, surf, lift, w, col, on=3.0, period=9.0):
    """Unterbrochene Linie (Mittelmarkierung) als einzelne Rechtecke."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
    if s[-1] < period:
        return
    a = np.arange(period / 2, s[-1] - on, period)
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


def build_roads(rows, surf, tiles, T):
    graph_edges = []
    for r in rows:
        g = to_local(wkb.loads(r["geometry"]))
        if g.geom_type != "LineString" or g.length < 0.5:
            continue
        sub, cls = r.get("subtype"), r.get("class") or "unknown"
        mid = g.interpolate(0.5, normalized=True)
        key = (int(math.floor(mid.x / T)), int(math.floor(mid.y / T)))
        if sub == "road" and cls not in ("footway", "sidewalk", "crosswalk", "cycleway", "path", "steps", "bridleway",
                                          "pedestrian", "track"):
            graph_edges.append((r, g, cls))
        pieces, has_bridge = profile(r, g, surf)
        m = tiles[key]["farbig"]
        if sub == "rail":
            if cls in ("standard_gauge", "narrow_gauge", "light_rail", "tram", "unknown"):
                for xy, zf in pieces:
                    L_, R_, zl, zr = ribbon(m, xy, zf + 0.20, 3.4, GLEIS, surf, 0.20)
                    for i0, i1 in runs(~np.isnan(zf)):
                        deck(m, L_[i0:i1], R_[i0:i1], zl[i0:i1], zr[i0:i1], BETON, 1.6)
                        piers(m, xy[i0:i1], zf[i0:i1], surf(xy[i0:i1, 0], xy[i0:i1, 1]), 3.4, BETON)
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
        for xy, zf in pieces:
            L_, R_, zl, zr = ribbon(m, xy, zf + 0.02 * rank, w, col, surf, lift)
            for i0, i1 in runs(~np.isnan(zf)):
                deck(m, L_[i0:i1], R_[i0:i1], zl[i0:i1], zr[i0:i1], BETON, 1.1 if w > 3 else 0.5)
                piers(m, xy[i0:i1], zf[i0:i1], surf(xy[i0:i1, 0], xy[i0:i1, 1]), w, BETON)
            if np.all(np.isnan(zf)):
                tiles[key]["roads"].append((xy, w))
            if rank >= 3 and w >= 6.5 and np.all(np.isnan(zf)):
                dashes(m, xy, surf, lift + 0.03, 0.12, (0.86, 0.86, 0.83))
    return graph_edges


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


COST = {"motorway": 9.0, "trunk": 0.85, "primary": 0.9, "secondary": 1.0, "tertiary": 1.1, "residential": 1.5,
        "unclassified": 1.3, "living_street": 3.0, "service": 2.5, "unknown": 2.0}

# Linienwege (Annahme nach Haltestellen und Hauptstraßen, nicht aus dem Fahrplan): Haltestellen als Wegpunkte
LINIEN = [
    {"name": "Coburg ZOB – Dörfles-Esbach – Rödental – Mönchröden – Neustadt Bahnhof", "farbe": "#d8262e",
     "wegpunkte": ["Bahnhof ZOB", "Theaterplatz", "Neustadter Straße", ("Coburger Straße", 10.988, 50.278),
                   "Dörfles-Esbach", "Dörfles-Esbach Sportland", "Rödental Schulze", "Rödental, Bahnhofsplatz",
                   "Rödental Annawerk", "Rödental Rathaus/Hallenbad", "Rödental, Abzweig Am Gründlein",
                   "Rödental, Gh. Wildpark", ("Coburger Straße", 11.1006, 50.3178), "Neustadt (Cob.) Coburger Str.",
                   ("Bahnhof", 11.1217, 50.3325)]},
    {"name": "Rödental Bahnhofsplatz – Mittelberg – Fischbach – Froschgrundsee", "farbe": "#1f6fd1",
     "wegpunkte": ["Rödental, Bahnhofsplatz", "Rödental Rathaus/Hallenbad", "Mittelberg", "Fischbach (b. Rödental)",
                   "Froschgrundsee"]},
]


def build_routes(edges, surf, stops):
    nodes = {}
    adj = defaultdict(list)
    geoms = []
    for r, g, cls in edges:
        cons = sorted([(c["at"], c["connector_id"]) for c in (r.get("connectors") or [])])
        if len(cons) < 2:
            continue
        for (a0, c0), (a1, c1) in zip(cons, cons[1:]):
            part = substring(g, a0, a1, normalized=True)
            if part.length <= 0:
                continue
            ei = len(geoms)
            geoms.append(part)
            w = part.length * COST.get(cls, 2.0)
            adj[c0].append((c1, w, ei))
            adj[c1].append((c0, w, (ei, True)))
            p0, p1 = part.coords[0], part.coords[-1]
            nodes.setdefault(c0, p0)
            nodes.setdefault(c1, p1)
    edge_tree = shapely.STRtree(geoms)
    edge_cls = []
    for r, g, cls in edges:
        cons = sorted([(c["at"], c["connector_id"]) for c in (r.get("connectors") or [])])
        for (a0, c0), (a1, c1) in zip(cons, cons[1:]):
            if substring(g, a0, a1, normalized=True).length > 0:
                edge_cls.append((cls, c0, c1))
    vcount = [0]
    vcache = {}
    degree = {k: len(v) for k, v in adj.items()}

    def nearest(p):
        if p in vcache:
            return vcache[p]
        vcache[p] = v = _nearest(p)
        return v

    def _nearest(p):
        """Wegpunkt auf die nächste befahrbare Kante legen (Hauptstraßen bevorzugt) und dort einen Knoten einfügen,
        damit der Weg nicht über eine Seitenstraße hin und zurück führt."""
        pt = Point(p)
        cand = edge_tree.query(pt.buffer(40))
        if len(cand) == 0:
            cand = [int(edge_tree.nearest(pt))]
        def score(k):
            cls_, e0, e1 = edge_cls[k]
            dead = degree.get(e0, 0) < 2 or degree.get(e1, 0) < 2          # Stich/Sackgasse meiden
            return geoms[k].distance(pt) + 15.0 * (2 - min(2, ROAD_RANK.get(cls_, 0))) + (60.0 if dead else 0.0)

        best = min(cand, key=score)
        g, (cls, c0, c1) = geoms[best], edge_cls[best]
        t = g.project(pt)
        vid = f"_v{vcount[0]}"
        vcount[0] += 1
        f = COST.get(cls, 2.0)
        adj[c0][:] = [x for x in adj[c0] if eid(x[2]) != best]
        adj[c1][:] = [x for x in adj[c1] if eid(x[2]) != best]
        q = g.interpolate(t)
        for end, part in ((c0, substring(g, 0, t)), (c1, substring(g, t, g.length))):
            if part.length <= 0.01:
                part = LineString([q.coords[0], q.coords[0]]) if end == c1 else LineString([q.coords[0], q.coords[0]])
            ei = len(geoms)
            geoms.append(part if end == c1 else LineString(list(part.coords)[::-1]))   # immer vom virtuellen Knoten weg
            adj[vid].append((end, part.length * f, ei))
            adj[end].append((vid, part.length * f, (ei, True)))
        return vid

    by_name = defaultdict(list)
    for s in stops:
        by_name[s["name"]].append(s)
    out = []
    for L in LINIEN:
        coords = []
        def find(w):
            if isinstance(w, tuple):
                nm, lon, lat = w
                x, y = (lon - LON0) * KX, (lat - LAT0) * KY
                return min(by_name[nm], key=lambda s: (s["x"] - x) ** 2 + (s["y"] - y) ** 2)
            return by_name[w][0]

        plen = lambda path: sum(geoms[eid(e)].length for e in path)
        node = lambda w: nearest((find(w)["x"], find(w)["y"]))
        wps, dropped = [L["wegpunkte"][0]], []
        cur, ban, legs = node(L["wegpunkte"][0]), None, []
        rest = list(L["wegpunkte"][1:])
        while rest:
            w = rest.pop(0)
            path = dijkstra(adj, cur, node(w), ban)
            if path is None:
                print("  kein Weg zu", w)
                dropped.append(w if isinstance(w, str) else w[0])
                continue
            if rest:          # lohnt sich der Halt? Weiterfahrt ohne Wenden gegen direkten Weg vergleichen
                nxt = dijkstra(adj, node(w), node(rest[0]), eid(path[-1]) if path else None)
                direct = dijkstra(adj, cur, node(rest[0]), ban)
                if nxt is None or (direct is not None and plen(path) + plen(nxt) - plen(direct) > 1500):
                    print("  Wegpunkt ausgelassen (nur mit Wenden/Umweg erreichbar):", w)
                    dropped.append(w if isinstance(w, str) else w[0])
                    continue
            legs.append(path)
            wps.append(w)
            cur, ban = node(w), (eid(path[-1]) if path else ban)
        for path in legs:
            for e in path:
                rev = isinstance(e, tuple)
                c = list(geoms[e[0] if rev else e].coords)
                if rev:
                    c = c[::-1]
                coords += c if not coords else c[1:]
        line = LineString(coords)
        forced = []
        for w in wps:
            st = find(w)
            forced.append((line.project(Point(st["x"], st["y"])), st["name"]))
        on = []
        for s in stops:
            pt = Point(s["x"], s["y"])
            if line.distance(pt) < 25 and s["name"] != "Haltestelle":
                pos = line.project(pt)
                if all(abs(pos - f) > 60 for f, _ in forced):
                    on.append((pos, s["name"]))
        on.sort()
        seq = sorted(forced)
        for pos, nm in on:
            if all(abs(pos - q) > 60 and not (nm == m2 and abs(pos - q) < 400) for q, m2 in seq):
                seq.append((pos, nm))
                seq.sort()
        line = shapely.segmentize(line, 10)
        c = np.asarray(line.coords)
        z = surf(c[:, 0], c[:, 1])
        out.append({"name": L["name"], "farbe": L["farbe"], "laenge_km": round(line.length / 1000, 2),
                    "weg": [[round(float(x), 1), round(float(zz - H0), 1), round(float(-y), 1)] for (x, y), zz in zip(c[:, :2], z)],
                    "halte": [{"name": nm, "km": round(pos / 1000, 2)} for pos, nm in seq],
                    "ausgelassen": dropped,
                    "hinweis": "Linienweg angenommen (Haltestellen als Wegpunkte, Hauptstraßen bevorzugt), nicht aus dem Fahrplan"})
    return out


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
    edges = build_roads(rd("segment"), surf, tiles, T)
    print("Straßen fertig", flush=True)
    nb = 0
    for r in rd("building"):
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
    # Haltestellen
    stops = []
    seen = set()
    for r in rd("infrastructure"):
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
    routes = build_routes(edges, surf, stops)
    print("Linien", [(r["name"], r["laenge_km"], len(r["halte"])) for r in routes], flush=True)

    # Landnutzung für die Geländetextur
    lc = [(to_local(wkb.loads(r["geometry"])), r.get("subtype")) for r in rd("land_cover")]
    lu = [(to_local(wkb.loads(r["geometry"])), r.get("class") or r.get("subtype")) for r in rd("land_use")]
    layers = [
        (lc, lambda s: LANDCOVER.get(s), None),
        (lu, lambda s: LANDUSE.get(s), None),
        (water_polys, lambda s: (70, 104, 124), None),
        (water_lines, lambda s: (70, 104, 124), lambda s: {"river": 8.0, "canal": 6.0, "stream": 2.5}.get(s, 1.5)),
    ]
    x0, y0 = (10.90 - LON0) * KX, (50.225 - LAT0) * KY
    x1, y1 = (11.16 - LON0) * KX, (50.36 - LAT0) * KY
    keys = {(i, j) for i in range(int(math.floor(x0 / T)), int(math.floor(x1 / T)) + 1)
            for j in range(int(math.floor(y0 / T)), int(math.floor(y1 / T)) + 1)}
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
        "orte": [],
        "quellen": "Kartendaten © OpenStreetMap-Mitwirkende (ODbL) über Overture Maps (Release 2026-11-18.0); "
                   "Gelände: Mapzen/Tilezen Terrain Tiles auf AWS (SRTM, EU-DEM u. a.)",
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
