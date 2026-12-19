#!/usr/bin/env python3
"""Amtliche Open Data der Bayerischen Vermessungsverwaltung (CC BY 4.0) für die Welt laden.

  bayern_laden.py lod2 ZIELORDNER welt.json [--puffer 400]   3D-Gebäude (CityGML, 2-km-Kacheln) entlang der Linien
  bayern_laden.py dgm1 ZIELORDNER                            Geländemodell (GeoTIFF, 1-km-Kacheln) für die ganze Welt

Die Kachellisten kommen aus den Metalink-Dateien für die Stadt (09463) und den Landkreis Coburg (09473);
jede Datei wird mit ihrer SHA-256-Prüfsumme geprüft und nur geladen, wenn sie fehlt oder nicht stimmt.
Datenquelle: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de
"""
import argparse
import hashlib
import json
import math
import os
import re
import urllib.request

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

LON0, LAT0 = 10.9646, 50.2582            # wie welt_bauen.py
RE = 6378137.0
KX = RE * math.cos(math.radians(LAT0)) * math.pi / 180
KY = RE * math.pi / 180
KREISE = ("09463", "09473")
META = "https://geodaten.bayern.de/odd/a/{art}/meta/metalink/{kreis}.meta4"
ART = {"lod2": ("lod2/citygml", "gml", 2), "dgm1": ("dgm/dgm1", "tif", 1)}
WELT = (-6200, 14200, -4200, 12200)       # lokale Ausdehnung der Welt mit Rand (x0 x1 y0 y1)


def holen(url):
    with urllib.request.urlopen(url, timeout=600) as r:
        return r.read()


def kacheln(art):
    pfad, endung, _ = ART[art]
    out = {}
    for k in KREISE:
        s = holen(META.format(art=pfad, kreis=k)).decode()
        for m in re.finditer(r'<file name="(\d+)_(\d+)\.%s">\s*<size>(\d+)</size>\s*<hash type="sha-256">([0-9a-f]+)</hash>'
                             r'\s*<url>([^<]+)</url>' % endung, s):
            out[(int(m[1]), int(m[2]))] = (int(m[3]), m[4], m[5])
    return out


def utm(P):
    tr = Transformer.from_crs(4326, 25832, always_xy=True)
    e, n = tr.transform(LON0 + P[:, 0] / KX, LAT0 + P[:, 1] / KY)
    return np.column_stack([e, n])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("art", choices=sorted(ART))
    ap.add_argument("ziel")
    ap.add_argument("welt", nargs="?", help="welt.json (für lod2: Linienwege)")
    ap.add_argument("--puffer", type=float, default=400.0)
    a = ap.parse_args()
    km = ART[a.art][2]
    x0, x1, y0, y1 = WELT
    gebiet = Polygon(utm(np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)))
    if a.art == "lod2":
        w = json.load(open(a.welt))
        wege = [LineString(utm(np.array([[p[0], -p[2]] for p in l["weg"]], float))) for l in w["linien"]]
        gebiet = unary_union([g.buffer(a.puffer) for g in wege]).intersection(gebiet)
    alle = kacheln(a.art)
    wahl = {k: v for k, v in alle.items() if box(k[0] * 1000, k[1] * 1000, (k[0] + km) * 1000, (k[1] + km) * 1000).intersects(gebiet)}
    print(f"{a.art}: {len(wahl)} von {len(alle)} Kacheln, {sum(v[0] for v in wahl.values()) / 1e6:.0f} MB", flush=True)
    os.makedirs(a.ziel, exist_ok=True)
    for (e, n), (size, sha, url) in sorted(wahl.items()):
        f = os.path.join(a.ziel, f"{e}_{n}.{ART[a.art][1]}")
        for _ in range(3):
            if os.path.exists(f) and hashlib.sha256(open(f, "rb").read()).hexdigest() == sha:
                break
            data = holen(url)
            with open(f, "wb") as fh:
                fh.write(data)
        else:
            raise SystemExit(f"Prüfsumme stimmt nicht: {f}")
        print("ok", os.path.basename(f), flush=True)


if __name__ == "__main__":
    main()
