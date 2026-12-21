"""Wagenkästen bauen: Außenhaut mit Lackflächen, Fenster, Türöffnungen, Kopf mit Scheibe, Kinn,
Leuchten und Kupplungsnische, Wagenenden mit Übergang. Türflügel sind eigene Objekte (bewegliche Teile).

Wagenlokale Koordinaten: Ursprung in der Mitte zwischen den Drehzapfen, Führerstand bei +x.
Die Seitenwände werden über (x, z) beschrieben, der Kopf über (u, z) (siehe kasten.Kopf).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

import bau
from bau import (MeshBuilder, tessellate, as_polys, densify_ring, rrect, rrect_c, add_box, tube, cylinder,
                 extrude_2d, plane_map, set_frame, rot_z, rot_x, rot_y, mat4, add_lathe)
import kasten as K
import kopf as KF
import masse as MA

TUER_U = 0.762                 # Türflügel unten (gemessen 0,74..0,79)
TUER_O = 2.95                  # Türflügel oben (gemessen 2,946)
TUER_FLUEGEL_B = 0.74          # Breite eines Flügels (zwei Flügel = 1,48 m, lichte Weite 1,30 m)
TUER_RAHMEN = 0.045            # grauer Rahmen um die Türöffnung
TUER_FENSTER = (1.70, 2.59, 0.30)   # Türfenster unten, oben, Breite (Foto: 1,70..2,59)
FENSTER_U = 1.73
FENSTER_O = 2.605
FENSTER_R = 0.075
STREIFEN = (3.04, 3.15)        # S-Bahn Nürnberg: dünner lichtgrauer Streifen
BAND = (0.94, 1.175)           # hellgraues Band (Front 0,93..1,17, Seite 0,95..1,18)
TF_TUER = (0.63, 1.16, 2.92)   # Führerstandstür: Breite, Unterkante, Oberkante
Z_GLAS_IN = 0.012              # Glas hinter der Außenhaut
EB_R = 0.10                    # Rundung der senkrechten Wagenkastenkante am Übergang


# ======================================================================= Hilfen
class Flaeche:
    """Gemeinsame Schnittstelle: surface(a, b), normal(a, b), place(a, b, off)."""


class SeiteXZ:
    """Seitenwand über (x, z)."""

    def __init__(self, side):
        self.side = side
        self.S = K.Seite(side)

    def surface(self, x, z):
        return self.S.surface(x, z)

    def normal(self, x, z):
        return self.S.normal(x, z)

    def place(self, x, z, off=0.0):
        P = self.S.surface(x, z)
        N = self.S.normal(x, z)
        off = np.asarray(off, float)
        return P + N * (off[..., None] if off.ndim else off)


def region(mb, surf, geom, mat, ga, gb, off=0.0, uvmap=None, zone=None, innen=False):
    """Fläche geom (Parameterraum der Haut) auf die Haut legen. zone: Seite der Charakterlinie (Kopf).
    innen=True: Fläche zeigt nach innen (Verkleidung)."""
    if geom is None or geom.is_empty:
        return
    if zone is None and hasattr(surf, "front_zone"):
        fz = surf.front_zone()
        region(mb, surf, geom.intersection(fz), mat, ga, gb, off, uvmap, "front", innen)
        region(mb, surf, geom.difference(fz), mat, ga, gb, off, uvmap, "side", innen)
        return
    uv, tris = tessellate(geom, ga, gb)
    if len(tris) == 0:
        return
    kw = {"zone": zone} if zone else {}
    P = surf.place(uv[:, 0], uv[:, 1], off, **kw) if off else surf.surface(uv[:, 0], uv[:, 1])
    N = surf.normal(uv[:, 0], uv[:, 1], **kw)
    if innen:
        N = -N
    uvs = uvmap(uv) if uvmap else None
    mb.add(P, tris.tolist(), mat, normals=N, uvs=uvs, flip_to=N)


def laibung(mb, surf, geom, depth, mat, step=0.022, off0=0.0):
    """Laibung einer Öffnung geom (Parameterraum): Wände von der Haut (off0) bis depth nach innen.
    Die Wandnormalen zeigen in die Öffnung."""
    for p in as_polys(geom):
        p = shapely.geometry.polygon.orient(p, 1.0)
        for ring in [p.exterior] + list(p.interiors):
            c = densify_ring(np.asarray(ring.coords), step)
            n = len(c)
            if n < 3:
                continue
            outer = surf.place(c[:, 0], c[:, 1], off0)
            nrm = surf.normal(c[:, 0], c[:, 1])
            inner = outer - nrm * depth
            P = np.concatenate([outer, inner])
            faces, want = [], np.zeros((2 * n, 3))
            for i in range(n):
                j = (i + 1) % n
                faces.append((i, j, n + j, n + i))
                d = c[j] - c[i]
                perp = np.array([-d[1], d[0]])
                m = (c[i] + c[j]) / 2
                d3 = surf.surface(np.array([m[0] + perp[0] * 1e-3]), np.array([m[1] + perp[1] * 1e-3]))[0] - \
                    surf.surface(np.array([m[0]]), np.array([m[1]]))[0]
                for k in (i, j, n + i, n + j):
                    want[k] += d3
            mb.add(P, faces, mat, flip_to=want)


def rand_innen(geom, w):
    """Ring der Breite w innen an der Kante von geom."""
    return geom.difference(geom.buffer(-w, quad_segs=4))


# ======================================================================= Lage der Teile
def wagen_geometrie(wg):
    """x-Lagen eines Wagens (wagenlokal)."""
    if wg.art == "end":
        x_k = K.DZ_END / 2 + (K.L_END - K.DZ_END)              # Kupplungsebene  (+12,475)
        return dict(x_k=x_k, x_hinten=-K.DZ_END / 2 + K.SPALT, x_vorn=x_k - K.KOPFNAHT,
                    dg=[(K.DZ_END / 2, 1.80, "end"), (-K.DZ_END / 2, 1.95, "jakobs")])
    h = wg.laenge / 2
    return dict(x_k=None, x_hinten=-h + K.SPALT, x_vorn=h - K.SPALT,
                dg=[(h, 1.95, "jakobs"), (-h, 1.95, "jakobs")])


def seiten_umriss(G):
    """Umriss der Seitenwand in (x, z): Unterkante über den Drehgestellen höher, dazwischen Schürze
    mit schrägen Enden (Foto: Rampe ~0,45 m)."""
    x0, x1 = G["x_hinten"], G["x_vorn"]
    xp = np.linspace(x1, x0, 900)
    z = np.full_like(xp, K.Z_SCHUERZE)
    ramp = 0.45
    for xd, halb, art in G["dg"]:
        a, b = xd - halb, xd + halb
        inside = (xp > a) & (xp < b)
        z[inside] = K.Z_KASTEN_U
        for edge in (a, b):
            m = (np.abs(xp - edge) < ramp) & ~inside
            t = 1 - np.abs(xp[m] - edge) / ramp
            z[m] = np.maximum(z[m], K.Z_SCHUERZE + (K.Z_KASTEN_U - K.Z_SCHUERZE) * t)
    ring = [(x0, K.Z_DACHKANTE), (x1, K.Z_DACHKANTE)] + list(zip(xp, z))
    return Polygon(ring).buffer(0)


# ======================================================================= Seitenwände
def seitenwand(mbs, wg, G, M, L, side, oeffnungen):
    """Seitenwand mit Fenstern, Türöffnungen, Band, Schürze, Streifen. mbs: dict MeshBuilder je Teil."""
    S = SeiteXZ(side)
    mb = mbs["kasten"]
    umriss = seiten_umriss(G)
    ga = np.arange(G["x_hinten"] - 0.1, G["x_vorn"] + 0.1, 0.25)
    gb = K.grid_z_seite(0.12, 0.55)
    fenster = oeffnungen["fenster"]
    tueren = oeffnungen["tueren"]
    tf = oeffnungen.get("tf")
    loecher = unary_union([f for f in fenster] + [t for t in tueren] + ([tf] if tf is not None else []))
    wand = umriss.difference(loecher)
    # Lackflächen (Reihenfolge = Vorrang)
    teile = lack_seite(wg, G, M, L, side, tueren)
    rest = wand
    for g, mat in teile:
        gg = rest.intersection(g)
        region(mb, S, gg, mat, ga, gb)
        rest = rest.difference(g)
    region(mb, S, rest, M["kasten"], ga, gb)
    # Fenster: Laibung, Glas mit schwarzem Siebdruckrand
    for f in fenster:
        laibung(mb, S, f, Z_GLAS_IN + 0.004, M["schwarz_glanz"])
        laibung(mb, S, f.buffer(0.012, quad_segs=6), 0.07, M["wand_innen"], off0=-(Z_GLAS_IN + 0.004))
        region(mbs["glas"], S, f.buffer(-0.04, quad_segs=4), M["glas"], ga, np.arange(1.5, 3.0, 0.3), off=-Z_GLAS_IN)
        region(mbs["glas"], S, rand_innen(f, 0.04), M["siebdruck"], ga, np.arange(1.5, 3.0, 0.3), off=-Z_GLAS_IN)
    for t in tueren:
        laibung(mb, S, t, 0.10, M["tuer_rahmen"])
    if tf is not None:
        laibung(mb, S, tf, 0.06, M["wand_innen"])
    # Unterkante und Enden der Seitenwand: kleine Abkantung nach innen (Wandstärke)
    for p in as_polys(umriss):
        c = densify_ring(np.asarray(p.exterior.coords), 0.05)
        n = len(c)
        outer = S.surface(c[:, 0], c[:, 1])
        inner = outer.copy()
        inner[:, 1] -= side * 0.06
        P = np.concatenate([outer, inner])
        F = []
        W = np.zeros((2 * n, 3))
        cen = np.array([np.mean(c[:, 0]), 0, 2.0])
        for i in range(n - 1):
            j = i + 1
            # nur Unterkante (z < Dachkante) und senkrechte Enden
            if c[i, 1] >= K.Z_DACHKANTE - 1e-3 and c[j, 1] >= K.Z_DACHKANTE - 1e-3:
                continue
            F.append((i, j, n + j, n + i))
            mid = (outer[i] + outer[j]) / 2
            d = mid - np.array([np.mean(c[:, 0]), 0, 2.0])
            d[1] = 0
            for k in (i, j, n + i, n + j):
                W[k] += d
        mb.add(P, F, M["schuerze"] if True else M["kasten"], flip_to=W)


def lack_seite(wg, G, M, L, side, tueren):
    """Lackflächen der Seitenwand als [(Polygon (x, z), Material)] in Vorrangreihenfolge."""
    xa, xb = G["x_hinten"] - 1, G["x_vorn"] + 1
    teile = []
    rahmen = unary_union([t.buffer(TUER_RAHMEN, join_style=2).difference(t) for t in tueren])
    teile.append((rahmen, M["tuer_rahmen"]))
    if L.get("hlb"):
        rot = box(xa, 2.93, xb, K.Z_DACHKANTE + 0.1)
        if wg.art == "end":
            xk = G["x_k"]
            gelb = Polygon([(xk - 2.0, 0.0), (xk - 3.95, 0.0), (xk - 4.75, 3.35), (xk - 4.75, 5.0), (xk - 2.0, 5.0)])
            schraeg = Polygon([(xk - 3.95, 0.0), (xk - 4.85, 0.0), (xk - 5.65, 3.35), (xk - 4.75, 3.35)])
            teile.append((box(xa, 0, xb, 0.95), M["schuerze"]))
            teile.append((gelb, M["hlb_gelb"]))
            teile.append((schraeg, M["hlb_rot"]))
            x_lin = xk - 5.3
        else:
            x_lin = xb
        teile.append((rot, M["hlb_rot"]))
        teile.append((box(xa, 2.875, min(x_lin, xb), 2.905), M["hlb_blau"]))
        teile.append((box(xa, 2.840, min(x_lin, xb), 2.870), M["hlb_gruen"]))
        teile.append((box(xa, 0, xb, 0.95), M["schuerze"]))
        return teile
    if L["streifen_oben"]:
        if wg.art == "mitte":
            teile.append((box(xa, STREIFEN[0], xb, STREIFEN[1]), M["streifen"]))
        else:
            xk = G["x_k"]
            if L.get("erste_klasse"):
                teile.append((box(xk - 7.75, STREIFEN[0], xk - 4.845, STREIFEN[1]), M["gelb_klasse"]))
            teile.append((box(xa, STREIFEN[0], G["streifen_x1"], STREIFEN[1]), M["streifen"]))
    teile.append((box(xa, BAND[0], xb, BAND[1]), M["band"]))
    teile.append((box(xa, 0, xb, BAND[0]), M["schuerze"]))
    return teile


def oeffnungen_fuer(wg, G, side):
    """Fenster-, Tür- und Tf-Tür-Öffnungen als Polygone in (x, z)."""
    fen = [rrect(f.x - f.breite / 2, FENSTER_U, f.x + f.breite / 2, FENSTER_O, FENSTER_R, n=4) for f in wg.fenster]
    tue = [box(t.x - TUER_FLUEGEL_B, TUER_U, t.x + TUER_FLUEGEL_B, TUER_O) for t in wg.tueren]
    tf = None
    if wg.art == "end":
        xk = G["x_k"]
        xm = xk - 3.545
        tf = rrect(xm - TF_TUER[0] / 2, TF_TUER[1], xm + TF_TUER[0] / 2, TF_TUER[2], 0.04)
    return dict(fenster=fen, tueren=tue, tf=tf)


# ======================================================================= Dach
def dach(mbs, G, M):
    mb = mbs["kasten"]
    x0, x1 = G["x_hinten"], G["x_vorn"]
    w = K.W_DACHKANTE
    uvd, td = tessellate(box(x0, -w, x1, w), np.arange(x0, x1, 0.5), np.linspace(-w, w, 33))
    P = np.stack([uvd[:, 0], uvd[:, 1], K.dach_z(uvd[:, 1])], 1)
    N = np.zeros_like(P)
    t = np.clip(uvd[:, 1] / w, -1, 1)
    N[:, 1] = 2 * (K.Z_FIRST - K.Z_DACHKANTE) * t / w
    N[:, 2] = 1.0
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    mb.add(P, td.tolist(), M["dach"], normals=N, flip_to=N)


def querschnitt(z_lo=None, n=60):
    """Halber Querschnitt des Wagenkastens (y >= 0) von unten über die Dachkante bis zur Mitte."""
    z_lo = K.Z_SCHUERZE if z_lo is None else z_lo
    zs = np.concatenate([np.linspace(z_lo, K.Z_RUND, n), K.Z_RUND + (K.Z_DACHKANTE - K.Z_RUND) *
                         np.sin(np.linspace(0, math.pi / 2, 12))[1:]])
    side = np.stack([K.w_side(zs), zs], 1)
    ys = np.linspace(K.W_DACHKANTE, 0, 14)[1:]
    roof = np.stack([ys, K.dach_z(ys)], 1)
    return np.vstack([side, roof])


def wagenende(mbs, G, M, x_end, richtung, z_lo):
    """Stirnwand am Übergang (x_end, Richtung ±1 nach außen) mit Faltenbalg-Ansatz."""
    mb = mbs["kasten"]
    half = querschnitt(z_lo)
    full = np.vstack([half, (half[::-1] * [-1, 1])[1:]])
    # Stirnwand leicht nach innen versetzt (Rundung der Kante als Fase)
    poly = Polygon(full).buffer(0)
    inner = poly.buffer(-EB_R, join_style=1)
    # Fase: Ring zwischen Außenkontur (x_end - richtung*EB_R) und innerer Kontur (x_end)
    ring_o = densify_ring(np.asarray(poly.exterior.coords), 0.04)
    n = len(ring_o)
    # Kantenrundung als Viertelkreis in 4 Schritten
    steps = 4
    rings = []
    for k in range(steps + 1):
        a = k / steps * math.pi / 2
        inset = EB_R * (1 - math.cos(a))
        back = EB_R * (1 - math.sin(a))
        sh = Polygon(ring_o).buffer(-inset, join_style=1)
        rc = densify_ring(np.asarray(sh.exterior.coords), 0.04) if not sh.is_empty else ring_o
        # gleiche Punktzahl durch Projektion der Außenpunkte
        rr = np.array([np.asarray(sh.exterior.interpolate(sh.exterior.project(Point(p))).coords[0]) for p in ring_o])
        x = x_end - richtung * back
        rings.append(np.column_stack([np.full(n, x), rr[:, 0], rr[:, 1]]))
    P = np.concatenate(rings)
    F = []
    for k in range(steps):
        for i in range(n - 1):
            a0, a1 = k * n + i, k * n + i + 1
            F.append((a0, a1, a1 + n, a0 + n))
    want = np.tile([richtung, 0, 0], (len(P), 1)) + np.concatenate([np.column_stack([np.zeros(n), r[:, 1], r[:, 2] - 2.0]) * 0.5 for r in rings])
    mb.add(P, F, M["uebergang"] if "uebergang" in M else M["kasten"], flip_to=want)
    # Stirnfläche
    last = Polygon(rings[-1][:, 1:]).buffer(0)
    opening = rrect(-0.55, 0.85, 0.55, 2.95, 0.12)      # Übergangsöffnung (Balg)
    face = last.difference(opening)
    P2, T2 = bau.triangulate_2d(face)
    P3 = np.column_stack([np.full(len(P2), x_end), P2[:, 0], P2[:, 1]])
    mb.add(P3, T2.tolist(), M["kasten"], flip_to=np.tile([richtung, 0, 0], (len(P3), 1)))
    # Balgansatz: schwarzer Rahmen um die Öffnung, 0,12 m tief
    ring = densify_ring(np.asarray(opening.exterior.coords), 0.03)
    n2 = len(ring)
    a = np.column_stack([np.full(n2, x_end), ring])
    b = np.column_stack([np.full(n2, x_end + richtung * 0.17), ring * [1.12, 1.0] + [0, -0.06]])
    P4 = np.concatenate([a, b])
    F4 = [(i, i + 1, n2 + i + 1, n2 + i) for i in range(n2 - 1)]
    W4 = np.concatenate([np.column_stack([np.zeros(n2), -ring[:, 0], -(ring[:, 1] - 1.9)])] * 2)
    mbs["balg"].add(P4, F4, M["balg"], flip_to=-W4)


# ======================================================================= Türflügel
def tuerfluegel(M, x0, x1, side, fenster=True):
    """Ein Türflügel (Schwenkschiebetür) zwischen x0 und x1 auf der Seitenwand, mit Fenster.
    Rückgabe MeshBuilder in Wagenkoordinaten."""
    S = SeiteXZ(side)
    mb = MeshBuilder()
    a, b = min(x0, x1), max(x0, x1)
    geom = box(a + 0.004, TUER_U, b - 0.004, TUER_O - 0.004)
    xc = (a + b) / 2
    fen = rrect(xc - TUER_FENSTER[2] / 2, TUER_FENSTER[0], xc + TUER_FENSTER[2] / 2, TUER_FENSTER[1], TUER_FENSTER[2] / 2 - 0.01)
    ga = np.arange(a - 0.1, b + 0.1, 0.05)
    gb = np.arange(TUER_U - 0.05, TUER_O + 0.05, 0.08)
    blatt = geom.difference(fen) if fenster else geom
    region(mb, S, blatt, M["tuer"], ga, gb, off=0.0)
    # Rückseite und Kanten (Dicke 4 cm)
    region(mb, S, blatt, M["tuer"], ga, gb, off=-0.04)
    laibung(mb, S, geom, 0.04, M["gummi"])
    if fenster:
        laibung(mb, S, fen, 0.03, M["schwarz_glanz"])
        region(mb, S, fen.buffer(-0.025), M["glas_tuer"], ga, gb, off=-0.012)
        region(mb, S, rand_innen(fen, 0.025), M["siebdruck"], ga, gb, off=-0.012)
    # Griffleiste an der Schließkante: schwarzer Gummi
    return mb


# ======================================================================= Wagen
def baue_wagen(wg, M, L, name, SC=None, nummer=None, coll=None, parent=None):
    """Baut einen Wagenkasten (ohne Drehgestelle, Dach- und Innenausstattung). Rückgabe dict mit Objekten
    und Metadaten (Türen mit Öffnungsrichtung)."""
    import schilder
    G = wagen_geometrie(wg)
    if wg.art == "end":
        G["streifen_x1"] = G["x_k"] - 4.845
    mbs = {k: MeshBuilder() for k in ("kasten", "glas", "balg", "licht_weiss", "licht_rot", "schilder", "kupplung")}
    for side in (-1, 1):
        oe = oeffnungen_fuer(wg, G, side)
        seitenwand(mbs, wg, G, M, L, side, oe)
    dach(mbs, G, M)
    wagenende(mbs, G, M, G["x_hinten"], -1, K.Z_KASTEN_U)
    H = None
    if wg.art == "mitte":
        wagenende(mbs, G, M, G["x_vorn"], +1, K.Z_KASTEN_U)
    else:
        H = KF.baue_kopf(mbs, G["x_k"], M, L)
        KF.baue_kupplung(mbs["kupplung"], G["x_k"], M)
    if SC is not None:
        schilder.wagen_schilder(mbs["schilder"], wg, G, SC, L, nummer or wg.name, H)
    objs = {}
    for key, oname in (("kasten", "Kasten"), ("glas", "Glas"), ("balg", "Balg"), ("licht_weiss", "Licht_Spitze"),
                       ("licht_rot", "Licht_Schluss"), ("schilder", "Schilder"), ("kupplung", "Kupplung")):
        if len(mbs[key]):
            objs[key] = mbs[key].build(f"{name}_{oname}", coll, parent)
    if H is not None:
        mbw, Pp, nn = KF.baue_wischer(H, M)
        mbw.localize(Pp)
        ob = mbw.build(f"{name}_Wischer", coll, parent)
        set_frame(ob, Pp)
        ob["dreh_achse"] = [float(v) for v in nn]
        objs["wischer"] = ob
    # Türflügel (eigene Objekte, Ursprung an der Flügelmitte in Wagenkoordinaten)
    tueren = []
    for side in (-1, 1):
        for k, t in enumerate(wg.tueren):
            for leaf, (x0, x1, sgn) in enumerate(((t.x, t.x + TUER_FLUEGEL_B, +1), (t.x - TUER_FLUEGEL_B, t.x, -1))):
                mb = tuerfluegel(M, x0, x1, side)
                c = np.array([(x0 + x1) / 2, side * K.HB, 1.8])
                mb.localize(c)
                ob = mb.build(f"{name}_Tuer{k + 1}_{'L' if side > 0 else 'R'}{'ab'[leaf]}", coll, parent)
                set_frame(ob, c)
                ob["oeffnen_aus"] = [0.0, side * 0.055, 0.0]
                ob["oeffnen_schieben"] = [sgn * 0.70, 0.0, 0.0]
                tueren.append(ob)
        if wg.art == "end":
            # Führerstandstür: Drehtür, Scharnier an der vorderen Kante, öffnet nach außen
            xm = G["x_k"] - 3.545
            x0, x1 = xm - TF_TUER[0] / 2, xm + TF_TUER[0] / 2
            mb = tf_tuer(M, x0, x1, side, M["hlb_gelb"] if L.get("hlb") else M["kasten"])
            hinge = np.array([x1 - 0.01, side * (K.HB - 0.02), TF_TUER[1]])
            mb.localize(hinge)
            ob = mb.build(f"{name}_TfTuer_{'L' if side > 0 else 'R'}", coll, parent)
            set_frame(ob, hinge)
            ob["dreh_achse"] = [0.0, 0.0, 1.0]
            ob["dreh_winkel"] = float(-side * 95.0)
            tueren.append(ob)
    objs["tueren"] = tueren
    objs["G"] = G
    objs["H"] = H
    return objs


def tf_tuer(M, x0, x1, side, lack=None):
    """Führerstandstür mit zwei Fenstern (oben hoch, unten klein) nach den Fotos."""
    lack = lack or M["kasten"]
    S = SeiteXZ(side)
    mb = MeshBuilder()
    geom = rrect(x0 + 0.004, TF_TUER[1] + 0.004, x1 - 0.004, TF_TUER[2] - 0.004, 0.035)
    xc = (x0 + x1) / 2
    f1 = rrect(xc - 0.16, 2.20, xc + 0.16, 2.84, 0.07)
    f2 = rrect(xc - 0.16, 1.62, xc + 0.16, 2.06, 0.07)
    ga = np.arange(x0 - 0.1, x1 + 0.1, 0.05)
    gb = np.arange(TF_TUER[1] - 0.05, TF_TUER[2] + 0.05, 0.08)
    blatt = geom.difference(f1).difference(f2)
    region(mb, S, blatt, lack, ga, gb)
    region(mb, S, blatt, M["wand_innen"], ga, gb, off=-0.05)
    laibung(mb, S, geom, 0.05, M["gummi"])
    for f in (f1, f2):
        laibung(mb, S, f, 0.03, M["schwarz_glanz"])
        region(mb, S, f.buffer(-0.025), M["glas_tuer"], ga, gb, off=-0.012)
        region(mb, S, rand_innen(f, 0.025), M["siebdruck"], ga, gb, off=-0.012)
    # Griffmulde und Schloss
    xg = x0 + 0.08 if side > 0 else x1 - 0.08
    bau.add_box(mb, M["schwarz"], (0.03, 0.03, 0.12), S.place(np.array([xg]), np.array([1.85]), 0.005)[0], r=0.008)
    return mb
