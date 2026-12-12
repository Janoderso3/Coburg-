"""Echte Linien und Fahrpläne aus den VGN-Open-Data (GTFS) ziehen.

Aufruf:  python fahrplan_laden.py GTFS.zip ../fahrplan/fahrplan.json

Quelle: https://www.vgn.de/opendata/GTFS.zip (VGN – Verkehrsverbund Großraum Nürnberg GmbH, Soll-Fahrplan),
Lizenz CC BY-SA 3.0 DE (https://www.vgn.de/opendata/Nutzungsbedingungen.txt); das Ergebnis steht unter derselben Lizenz.
Ergebnis: Haltestellen (Haltepunkte mit Lage), je Linie die Fahrwege (Varianten = Haltefolgen) und alle Fahrten mit
Ankunfts-/Abfahrtszeiten, dazu die Verkehrstage (Wochentage, Gültigkeit, Ausnahmetage).
"""
import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict

LINIEN = {   # Liniennummer → Kurzbeschreibung (Betreiber laut Fahrplanaushang ab 13.12.2026)
    "1452": "Coburg – Dörfles-Esbach – Rödental – Neustadt – Sonneberg (CoburgMobilBus)",
    "1403": "Stadtbus Coburg: Sändleinweg – Bahnhof ZOB – Stadtmitte – Aquaria – Cortendorf – Dörfles-Esbach (– Rödental Bf) (SÜC)",
    "1475": "Rödental – Neustadt (CoburgMobilBus)",
    "1481": "Stadtbus Rödental: Stadtzentrum – Bahnhof – Spittelstein – Blumenrod – Thierach – Kipfendorf – Rothenhof – Einberg – Mönchröden – Waldsachsen – Oeslau",
    "1482": "Stadtbus Rödental: Bahnhof – Froschgrund – Stadtzentrum – Oeslau – Rosenau – Einberg",
}
PREFIX = "71-"      # Coburger Linien im VGN-Datensatz


def table(z, name):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def sec(t):
    h, m, s = (int(v) for v in t.split(":"))
    return h * 3600 + m * 60 + s


def main(src, out):
    z = zipfile.ZipFile(src)
    routes = {r["route_id"]: r for r in table(z, "routes.txt")
              if r["route_short_name"] in LINIEN and r["route_id"].startswith(PREFIX)}
    trips = {t["trip_id"]: t for t in table(z, "trips.txt") if t["route_id"] in routes}
    st = defaultdict(list)
    for r in table(z, "stop_times.txt"):
        if r["trip_id"] in trips:
            st[r["trip_id"]].append((int(r["stop_sequence"]), r["stop_id"], sec(r["arrival_time"]), sec(r["departure_time"])))
    used = {s for v in st.values() for _, s, _, _ in v}
    stops = {s["stop_id"]: s for s in table(z, "stops.txt") if s["stop_id"] in used}
    services = {t["service_id"] for t in trips.values()}
    cal = {c["service_id"]: c for c in table(z, "calendar.txt") if c["service_id"] in services}
    exc = defaultdict(lambda: {"plus": [], "minus": []})
    for c in table(z, "calendar_dates.txt"):
        if c["service_id"] in services:
            exc[c["service_id"]]["plus" if c["exception_type"] == "1" else "minus"].append(c["date"])

    tage = ("mo", "di", "mi", "do", "fr", "sa", "so")
    verkehrstage = {}
    for sid in sorted(services):
        c = cal.get(sid)
        verkehrstage[sid] = {
            "wochentage": [tage[i] for i, k in enumerate(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"))
                           if c and c[k] == "1"],
            "von": c["start_date"] if c else None, "bis": c["end_date"] if c else None,
            "zusaetzlich": sorted(exc[sid]["plus"]), "entfaellt": sorted(exc[sid]["minus"]),
        }

    linien = []
    for nr in LINIEN:
        rids = [rid for rid, r in routes.items() if r["route_short_name"] == nr]
        var_index = {}
        varianten, fahrten = [], []
        for tid, t in sorted(trips.items(), key=lambda kv: min(x[3] for x in st[kv[0]])):
            if t["route_id"] not in rids:
                continue
            seq = sorted(st[tid])
            key = (t["direction_id"], tuple(s for _, s, _, _ in seq))
            if key not in var_index:
                var_index[key] = len(varianten)
                varianten.append({"richtung": int(t["direction_id"]), "halte": list(key[1]), "fahrten": 0})
            vi = var_index[key]
            varianten[vi]["fahrten"] += 1
            fahrten.append({"variante": vi, "ziel": t["trip_headsign"], "verkehrstage": t["service_id"],
                            "an": [a for _, _, a, _ in seq], "ab": [d for _, _, _, d in seq]})
        for v in varianten:
            ziele = Counter(f["ziel"] for f in fahrten if varianten[f["variante"]] is v)
            v["ziel"] = ziele.most_common(1)[0][0]
            v["start"] = stops[v["halte"][0]]["stop_name"]
        linien.append({"nr": nr, "name": LINIEN[nr], "gtfs_name": routes[rids[0]]["route_long_name"],
                       "varianten": varianten, "fahrten": fahrten})
        print(nr, len(varianten), "Fahrwege,", len(fahrten), "Fahrten")

    data = {
        "quelle": "VGN Open Data GTFS (www.vgn.de/opendata), Soll-Fahrplan; © VGN – Verkehrsverbund Großraum Nürnberg GmbH, "
                   "Lizenz CC BY-SA 3.0 DE",
        "stand": max(i.date_time for i in z.infolist()),
        "haltestellen": {sid: {"name": s["stop_name"], "breite": float(s["stop_lat"]), "laenge": float(s["stop_lon"]),
                               "station": s["parent_station"]} for sid, s in sorted(stops.items())},
        "verkehrstage": verkehrstage,
        "linien": linien,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print("geschrieben", out, len(stops), "Haltepunkte")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
