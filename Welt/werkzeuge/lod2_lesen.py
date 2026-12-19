#!/usr/bin/env python3
"""Amtliche 3D-Gebäude (LoD2, Bayerische Vermessungsverwaltung, CityGML 1.0) in eine kompakte Datei umwandeln.

Aufruf: lod2_lesen.py AUSGABE.npz KACHEL.gml [KACHEL.gml ...]

Je Gebäude: Grund-, Wand- und Dachflächen als 3D-Vielecke (nur Außenring) in lokalen Koordinaten
(Meter Ost, Meter Nord ab Coburg Marktplatz, Höhe über NN wie in den Daten), dazu Dachtyp,
Gebäudefunktion, Grund- und Traufhöhe. Gebäude, die in zwei Kacheln stehen, werden nur einmal übernommen.

Datenquelle: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, Lizenz CC BY 4.0.
"""
import math
import os
import re
import sys

import numpy as np
from lxml import etree
from pyproj import Transformer

LON0, LAT0 = 10.9646, 50.2582            # wie welt_bauen.py
RE = 6378137.0
KX = RE * math.cos(math.radians(LAT0)) * math.pi / 180
KY = RE * math.pi / 180

NS = {
    "bldg": "http://www.opengis.net/citygml/building/1.0",
    "gml": "http://www.opengis.net/gml",
    "gen": "http://www.opengis.net/citygml/generics/1.0",
}
B = "{%s}" % NS["bldg"]
G = "{%s}" % NS["gml"]
GEN = "{%s}" % NS["gen"]
ART = {B + "GroundSurface": 0, B + "WallSurface": 1, B + "RoofSurface": 2}
TR = Transformer.from_crs(25832, 4326, always_xy=True)


def lokal(P):
    lon, lat = TR.transform(P[:, 0], P[:, 1])
    return np.column_stack([(np.asarray(lon) - LON0) * KX, (np.asarray(lat) - LAT0) * KY, P[:, 2]])


def ring(lr):
    pl = lr.find(G + "posList")
    if pl is not None and pl.text:
        v = np.array(pl.text.split(), float)
    else:
        v = np.array([float(x) for p in lr.findall(G + "pos") for x in p.text.split()], float)
    if len(v) < 9 or len(v) % 3:
        return None
    P = v.reshape(-1, 3)
    if np.allclose(P[0], P[-1]):
        P = P[:-1]
    keep = np.ones(len(P), bool)                       # doppelte Punkte entfernen
    keep[1:] = np.any(np.abs(np.diff(P, axis=0)) > 1e-4, axis=1)
    P = P[keep]
    return P if len(P) >= 3 else None


def main():
    out, files = sys.argv[1], sys.argv[2:]
    seen = set()
    b_id, b_fn, b_dt, b_grund, b_traufe, b_dach, b_p0, b_np = [], [], [], [], [], [], [], []
    p_art, p_v0, p_nv, V = [], [], [], []
    nv = 0
    for fn in files:
        n0 = len(b_id)
        for _, el in etree.iterparse(fn, events=("end",), tag=B + "Building", huge_tree=True):
            gid = el.get(G + "id")
            if gid in seen:
                el.clear()
                continue
            seen.add(gid)
            attr = {}
            for sa in el.findall(GEN + "stringAttribute"):
                v = sa.find(GEN + "value")
                if v is not None:
                    attr[sa.get("name")] = v.text
            polys = []
            for bb in el.findall(B + "boundedBy"):
                for surf in bb:
                    art = ART.get(surf.tag)
                    if art is None:
                        continue
                    for lr in surf.iter(G + "LinearRing"):
                        if lr.getparent().tag != G + "exterior":
                            continue
                        P = ring(lr)
                        if P is not None:
                            polys.append((art, P))
            if polys:
                txt = lambda t: (el.findtext(B + t) or "").strip()
                fl = lambda k, d=float("nan"): float(attr[k]) if attr.get(k) not in (None, "") else d
                b_id.append(gid)
                b_fn.append(txt("function"))
                b_dt.append(int(txt("roofType") or 0))
                b_grund.append(fl("HoeheGrund"))
                b_traufe.append(fl("NiedrigsteTraufeDesGebaeudes"))
                b_dach.append(fl("HoeheDach"))
                b_p0.append(len(p_art))
                b_np.append(len(polys))
                for art, P in polys:
                    p_art.append(art)
                    p_v0.append(nv)
                    p_nv.append(len(P))
                    V.append(P)
                    nv += len(P)
            el.clear()
            while el.getprevious() is not None:
                del el.getparent()[0]
        print(f"{fn}: {len(b_id) - n0} Gebäude", flush=True)
    V = lokal(np.vstack(V))
    kacheln = []                                           # geladene Kacheln (km Ost, km Nord, Kantenlänge km)
    for fn in files:
        m = re.match(r"(\d+)_(\d+)\.gml$", os.path.basename(fn))
        if m:
            kacheln.append((int(m[1]), int(m[2]), 2))
    np.savez_compressed(out, b_id=np.array(b_id), b_fn=np.array(b_fn), b_dt=np.array(b_dt, np.int32),
                        b_grund=np.array(b_grund), b_traufe=np.array(b_traufe), b_dach=np.array(b_dach),
                        b_p0=np.array(b_p0, np.int64), b_np=np.array(b_np, np.int32),
                        p_art=np.array(p_art, np.int8), p_v0=np.array(p_v0, np.int64), p_nv=np.array(p_nv, np.int32), V=V,
                        kacheln=np.array(kacheln, np.int64).reshape(-1, 3))
    print(f"{len(b_id)} Gebäude, {len(p_art)} Flächen, {nv} Punkte → {out}")


if __name__ == "__main__":
    main()
