"""Geländehöhen für den Korridor aus den offenen Terrain-Kacheln auf AWS (Terrarium-Format) laden.

    python gelaende_laden.py ZIEL.npz [--zoom 14]

Höhe = (R * 256 + G + B / 256) - 32768 Meter. Quellen der Kacheln: u. a. SRTM, EU-DEM (Copernicus),
siehe https://github.com/tilezen/joerd/blob/master/docs/attribution.md.
Ausgabe: Höhenraster in Web-Mercator-Pixeln mit Zoom und Ursprung, zum Abtasten per Länge/Breite.
"""
import argparse
import io
import math
import os
import ssl
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from overture_laden import BBOX

URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
_ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)


def tile_xy(lon, lat, z):
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n


def fetch(z, x, y):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(URL.format(z=z, x=x, y=y), timeout=60, context=_ctx) as r:
                a = np.asarray(Image.open(io.BytesIO(r.read())).convert("RGB")).astype(np.float64)
            return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        except Exception:
            if attempt == 3:
                raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--zoom", type=int, default=14)
    a = ap.parse_args()
    z = a.zoom
    x0, y0 = (int(v) for v in tile_xy(BBOX[0], BBOX[3], z))
    x1, y1 = (int(v) for v in tile_xy(BBOX[2], BBOX[1], z))
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    with ThreadPoolExecutor(12) as ex:
        tiles = dict(zip(jobs, ex.map(lambda j: fetch(z, *j), jobs)))
    H = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
    for (x, y), t in tiles.items():
        H[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = t
    np.savez_compressed(a.out, h=H, zoom=z, x0=x0 * 256, y0=y0 * 256)
    print(f"{len(jobs)} Kacheln, Raster {H.shape}, Höhe {H.min():.0f} bis {H.max():.0f} m")


if __name__ == "__main__":
    main()
