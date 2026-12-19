#!/usr/bin/env python3
"""Amtliches Geländemodell (DGM1 Bayern, GeoTIFF 1 km × 1 km, 1 m, UTM32) auf ein lokales Raster der Welt bringen.

Aufruf: dgm_raster.py ORDNER_MIT_TIF AUSGABE.npz [--schritt 10] [--rand 300]

Ausgabe: h (Höhe NN je Rasterpunkt), w (Gewicht 0–1: wie weit man dem DGM trauen soll; fällt zum Rand der
Datenabdeckung hin ab, damit die Welt dort weich in die alten Höhen übergeht), x0, y0, schritt (lokal, Meter).
Zuerst wird jedes 1-m-Raster auf 5 m gemittelt, dann bilinear an den lokalen Rasterpunkten abgegriffen.

Datenquelle: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, Lizenz CC BY 4.0.
"""
import argparse
import glob
import math
import os
import warnings

import numpy as np
import tifffile
from pyproj import Transformer
from scipy import ndimage

LON0, LAT0 = 10.9646, 50.2582            # wie welt_bauen.py
RE = 6378137.0
KX = RE * math.cos(math.radians(LAT0)) * math.pi / 180
KY = RE * math.pi / 180
B = 5                                    # Mittelung 1 m → 5 m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ordner")
    ap.add_argument("out")
    ap.add_argument("--schritt", type=float, default=10.0)
    ap.add_argument("--rand", type=float, default=300.0)
    ap.add_argument("--box", type=float, nargs=4, default=(-6400, 14400, -4400, 12400), help="x0 x1 y0 y1 lokal")
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(a.ordner, "*.tif")))
    keys = [tuple(int(v) for v in os.path.basename(f)[:-4].split("_")) for f in files]
    e0, e1 = min(k[0] for k in keys), max(k[0] for k in keys) + 1
    n0, n1 = min(k[1] for k in keys), max(k[1] for k in keys) + 1
    px = 1000 // B
    M = np.full(((n1 - n0) * px, (e1 - e0) * px), np.nan, np.float32)       # Zeile 0 = Norden
    for f, (e, n) in zip(files, keys):
        p = tifffile.TiffFile(f).pages[0]
        tie = p.tags["ModelTiepointTag"].value
        sc = p.tags["ModelPixelScaleTag"].value
        assert abs(sc[0] - 1) < 1e-6 and abs(sc[1] - 1) < 1e-6, f
        a_ = p.asarray().astype(np.float32)
        a_[a_ < -1000] = np.nan
        r_, c_ = int(round((n + 1) * 1000 - tie[4])), int(round(tie[3] - e * 1000))   # Randkacheln sind beschnitten
        h = np.full((1000, 1000), np.nan, np.float32)
        h[r_:r_ + a_.shape[0], c_:c_ + a_.shape[1]] = a_[:1000 - r_, :1000 - c_]
        blk = h.reshape(px, B, px, B)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            m = np.nanmean(blk, axis=(1, 3))
        r0 = (n1 - n - 1) * px
        c0 = (e - e0) * px
        M[r0:r0 + px, c0:c0 + px] = m
    print(f"{len(files)} Kacheln, Mosaik {M.shape}, gültig {np.isfinite(M).mean():.1%}", flush=True)
    x0, x1, y0, y1 = a.box
    st = a.schritt
    nx, ny = int(round((x1 - x0) / st)) + 1, int(round((y1 - y0) / st)) + 1
    X, Y = np.meshgrid(x0 + st * np.arange(nx), y0 + st * np.arange(ny))
    tr = Transformer.from_crs(4326, 25832, always_xy=True)
    E, N = tr.transform(LON0 + X.ravel() / KX, LAT0 + Y.ravel() / KY)
    col = (np.asarray(E) - e0 * 1000) / B - 0.5
    row = (n1 * 1000 - np.asarray(N)) / B - 0.5
    j = np.floor(col).astype(int)
    i = np.floor(row).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < M.shape[0] - 1) & (j < M.shape[1] - 1)
    i, j = np.clip(i, 0, M.shape[0] - 2), np.clip(j, 0, M.shape[1] - 2)
    fx, fy = col - j, row - i
    H = (M[i, j] * (1 - fx) * (1 - fy) + M[i, j + 1] * fx * (1 - fy) + M[i + 1, j] * (1 - fx) * fy
         + M[i + 1, j + 1] * fx * fy)
    H[~ok] = np.nan
    H = H.reshape(ny, nx)
    valid = np.isfinite(H)
    d = ndimage.distance_transform_edt(valid) * st                          # Abstand zum Rand der Abdeckung
    t = np.clip(d / a.rand, 0, 1)
    w = (t * t * (3 - 2 * t)).astype(np.float32)
    H = np.where(valid, H, 0).astype(np.float32)
    np.savez_compressed(a.out, h=H, w=w, x0=x0, y0=y0, schritt=st)
    print(f"Raster {ny} × {nx} je {st} m, Abdeckung {valid.mean():.1%}, volle Gewichtung {(w > 0.999).mean():.1%} → {a.out}")


if __name__ == "__main__":
    main()
