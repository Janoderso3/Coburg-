"""Kartendaten für den Korridor Coburg – Neustadt bei Coburg aus Overture Maps laden.

    python overture_laden.py ZIELORDNER [--release 2026-11-18.0]

Overture Maps verteilt OpenStreetMap-Daten (Straßen, Gebäude, Haltestellen, Gewässer, Landnutzung) als
GeoParquet auf S3. Gelesen wird nur, was im Rechteck liegt: zuerst die Fußzeile jeder Datei, dann nur die
Zeilengruppen, deren Begrenzung das Rechteck schneidet (HTTP-Range-Anfragen, kein AWS-SDK nötig).
Lizenz der Daten: ODbL, © OpenStreetMap-Mitwirkende, Overture Maps Foundation.
"""
import argparse
import io
import os
import re
import ssl
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

BUCKET = "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com"
# Coburg (Westen) bis Neustadt bei Coburg (Osten), mit Dörfles-Esbach, Rödental und Froschgrund
BBOX = (10.90, 50.225, 11.16, 50.36)          # Länge min, Breite min, Länge max, Breite max
TYPES = {
    "segment": ("transportation", ["id", "geometry", "bbox", "subtype", "class", "names", "connectors", "road_surface",
                                    "road_flags", "speed_limits", "access_restrictions", "level_rules", "subclass_rules",
                                    "routes"]),
    "connector": ("transportation", ["id", "geometry", "bbox"]),
    "building": ("buildings", ["id", "geometry", "bbox", "subtype", "class", "names", "height", "num_floors",
                                "roof_shape", "roof_height", "min_height", "is_underground", "facade_color", "roof_color"]),
    "building_part": ("buildings", ["id", "geometry", "bbox", "building_id", "height", "num_floors", "min_height",
                                     "roof_shape", "roof_height", "min_floor"]),
    "infrastructure": ("base", ["id", "geometry", "bbox", "subtype", "class", "names", "level"]),
    "water": ("base", ["id", "geometry", "bbox", "subtype", "class", "names", "is_intermittent"]),
    "land_use": ("base", ["id", "geometry", "bbox", "subtype", "class", "names"]),
    "land_cover": ("base", ["id", "geometry", "bbox", "subtype"]),
    "division": ("divisions", ["id", "geometry", "bbox", "subtype", "class", "names", "population"]),
}

_ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
_opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_ctx))


def get(url, rng=None):
    req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
    for attempt in range(4):
        try:
            with _opener.open(req, timeout=120) as r:
                return r.read()
        except Exception:
            if attempt == 3:
                raise


def list_files(prefix):
    keys, token = [], None
    while True:
        url = f"{BUCKET}/?list-type=2&prefix={prefix}" + (f"&continuation-token={urllib.request.quote(token)}" if token else "")
        x = get(url).decode()
        keys += [(k, int(s)) for k, s in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", x)]
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m:
            return [k for k in keys if k[0].endswith(".parquet") or "part-" in k[0]]
        token = m.group(1)


class RangeFile(io.RawIOBase):
    """Datei über HTTP-Range-Anfragen, mit kleinem Zwischenspeicher (für pyarrow)."""

    def __init__(self, url, size):
        self.url, self.size, self.pos, self.cache = url, size, 0, {}

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b""
        key = (self.pos, n)
        if key not in self.cache:
            self.cache[key] = get(self.url, (self.pos, self.pos + n - 1))
        self.pos += n
        return self.cache[key]

    def readinto(self, b):
        d = self.read(len(b))
        b[:len(d)] = d
        return len(d)


def _rg_hits(md, rg, x0, y0, x1, y1):
    st = {}
    for c in range(md.num_columns):
        col = md.row_group(rg).column(c)
        if col.path_in_schema in ("bbox.xmin", "bbox.xmax", "bbox.ymin", "bbox.ymax") and col.statistics and col.statistics.has_min_max:
            st[col.path_in_schema] = (col.statistics.min, col.statistics.max)
    if len(st) < 4:
        return True
    return st["bbox.xmin"][0] <= x1 and st["bbox.xmax"][1] >= x0 and st["bbox.ymin"][0] <= y1 and st["bbox.ymax"][1] >= y0


def load_file(key, size, cols, bbox):
    x0, y0, x1, y1 = bbox
    f = pq.ParquetFile(RangeFile(f"{BUCKET}/{key}", size))
    md = f.metadata
    rgs = [i for i in range(md.num_row_groups) if _rg_hits(md, i, x0, y0, x1, y1)]
    if not rgs:
        return None
    have = set(f.schema_arrow.names)
    t = f.read_row_groups(rgs, columns=[c for c in cols if c in have])
    b = t.column("bbox")
    m = pc.and_(pc.and_(pc.less_equal(pc.struct_field(b, "xmin"), x1), pc.greater_equal(pc.struct_field(b, "xmax"), x0)),
                pc.and_(pc.less_equal(pc.struct_field(b, "ymin"), y1), pc.greater_equal(pc.struct_field(b, "ymax"), y0)))
    t = t.filter(m)
    return t if t.num_rows else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--release", default="2026-11-18.0")
    ap.add_argument("--types", default=",".join(TYPES))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for typ in a.types.split(","):
        theme, cols = TYPES[typ]
        files = list_files(f"release/{a.release}/theme={theme}/type={typ}/")
        with ThreadPoolExecutor(16) as ex:
            parts = [t for t in ex.map(lambda kv: load_file(kv[0], kv[1], cols, BBOX), files) if t is not None]
        if not parts:
            print(typ, "keine Daten")
            continue
        t = pa.concat_tables(parts, promote_options="permissive")
        pq.write_table(t, os.path.join(a.out, f"{typ}.parquet"))
        print(f"{typ}: {t.num_rows} Einträge aus {len(files)} Dateien", flush=True)


if __name__ == "__main__":
    sys.exit(main())
