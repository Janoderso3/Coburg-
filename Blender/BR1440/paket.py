"""Mehrere GLB-Dateien zu einer zusammenfassen (eine Szene, ein Puffer).

    python paket.py -o modelle/br1440_hlb_voll.glb voll_hlb3.glb voll_hlb4.glb --abstand 6

Jede Eingabedatei bringt ihren Zug als eigenen Wurzelknoten mit (Extras und Materialien bleiben
unverändert). Die Wurzeln stehen nebeneinander auf parallelen Gleisen (Abstand quer zur Fahrtrichtung).
Knoten unter der Wurzel und Animationen bekommen die Variante als Vorsilbe (z. B. "hlb4_W1_Tuer1_La",
"hlb4_Tueren_links_auf"), damit alle Namen in jeder Engine eindeutig sind. Bilder werden nicht zusammengelegt: jeder Zug behält eigene
Texturen, damit Zugziel und Fahrgastinfo je Zug einzeln umschaltbar bleiben.
"""
import argparse
import json
import struct


def lies_glb(pfad):
    b = open(pfad, "rb").read()
    magic, version, laenge = struct.unpack("<III", b[:12])
    assert magic == 0x46546C67 and version == 2, pfad
    pos, J, BIN = 12, None, b""
    while pos < laenge:
        n, typ = struct.unpack("<II", b[pos:pos + 8])
        daten = b[pos + 8:pos + 8 + n]
        if typ == 0x4E4F534A:
            J = json.loads(daten)
        elif typ == 0x004E4942:
            BIN = daten
        pos += 8 + n
    return J, BIN


def _texturen_verschieben(obj, d_tex):
    """Alle textureInfo-Verweise ("…Texture": {"index": n}) in einem Material um d_tex verschieben."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.endswith("Texture") and isinstance(v, dict) and "index" in v:
                v["index"] += d_tex
            _texturen_verschieben(v, d_tex)
    elif isinstance(obj, list):
        for v in obj:
            _texturen_verschieben(v, d_tex)


def zusammenfassen(eingaben, abstand=6.0):
    G = {"asset": {"version": "2.0", "generator": "BR1440 paket.py"}, "scene": 0, "scenes": [{"name": "BR1440", "nodes": []}],
         "nodes": [], "meshes": [], "materials": [], "textures": [], "images": [], "samplers": [], "accessors": [],
         "bufferViews": [], "buffers": [], "animations": [], "cameras": [], "skins": []}
    used, required = set(), set()
    puffer = bytearray()
    for k, pfad in enumerate(eingaben):
        J, BIN = lies_glb(pfad)
        d = {key: len(G[key]) for key in ("nodes", "meshes", "materials", "textures", "images", "samplers",
                                         "accessors", "bufferViews", "cameras", "skins")}
        # Pufferansichten: Daten in den gemeinsamen Puffer kopieren (4-Byte-Ausrichtung)
        for bv in J.get("bufferViews", []):
            daten = BIN[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
            while len(puffer) % 4:
                puffer.append(0)
            nb = dict(bv, buffer=0, byteOffset=len(puffer))
            puffer.extend(daten)
            G["bufferViews"].append(nb)
        for a in J.get("accessors", []):
            a = dict(a)
            if "bufferView" in a:
                a["bufferView"] += d["bufferViews"]
            if "sparse" in a:
                a["sparse"]["indices"]["bufferView"] += d["bufferViews"]
                a["sparse"]["values"]["bufferView"] += d["bufferViews"]
            G["accessors"].append(a)
        for im in J.get("images", []):
            im = dict(im)
            if "bufferView" in im:
                im["bufferView"] += d["bufferViews"]
            G["images"].append(im)
        G["samplers"].extend(J.get("samplers", []))
        for t in J.get("textures", []):
            t = dict(t)
            if "source" in t:
                t["source"] += d["images"]
            if "sampler" in t:
                t["sampler"] += d["samplers"]
            G["textures"].append(t)
        for m in J.get("materials", []):
            m = json.loads(json.dumps(m))
            _texturen_verschieben(m, d["textures"])
            G["materials"].append(m)
        for me in J.get("meshes", []):
            me = json.loads(json.dumps(me))
            for p in me["primitives"]:
                p["attributes"] = {n: i + d["accessors"] for n, i in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] += d["accessors"]
                if "material" in p:
                    p["material"] += d["materials"]
                if "targets" in p:
                    p["targets"] = [{n: i + d["accessors"] for n, i in t.items()} for t in p["targets"]]
            G["meshes"].append(me)
        G["cameras"].extend(J.get("cameras", []))
        for s in J.get("skins", []):
            s = dict(s)
            s["joints"] = [j + d["nodes"] for j in s["joints"]]
            if "skeleton" in s:
                s["skeleton"] += d["nodes"]
            if "inverseBindMatrices" in s:
                s["inverseBindMatrices"] += d["accessors"]
            G["skins"].append(s)
        for n in J.get("nodes", []):
            n = dict(n)
            if "children" in n:
                n["children"] = [c + d["nodes"] for c in n["children"]]
            for key in ("mesh", "camera", "skin"):
                if key in n:
                    n[key] += d[key + "es" if key == "mesh" else key + "s"]
            G["nodes"].append(n)
        szene = J["scenes"][J.get("scene", 0)]
        wurzeln = [w + d["nodes"] for w in szene["nodes"]]
        variante = None
        for w in wurzeln:
            variante = variante or G["nodes"][w].get("extras", {}).get("variante")
        vor = (variante or f"zug{k + 1}") + "_"
        for i in range(d["nodes"], len(G["nodes"])):
            if i not in wurzeln and G["nodes"][i].get("name"):
                G["nodes"][i]["name"] = vor + G["nodes"][i]["name"]
        for w in wurzeln:
            knoten = G["nodes"][w]
            if k > 0:
                # quer zur Fahrtrichtung versetzt (glTF: x Fahrtrichtung, y oben, z quer)
                t = knoten.get("translation", [0.0, 0.0, 0.0])
                knoten["translation"] = [t[0], t[1], t[2] - abstand * k]
        G["scenes"][0]["nodes"].extend(wurzeln)
        for an in J.get("animations", []):
            an = json.loads(json.dumps(an))
            an["name"] = vor + an.get("name", "Animation")
            for s in an["samplers"]:
                s["input"] += d["accessors"]
                s["output"] += d["accessors"]
            for c in an["channels"]:
                if "node" in c["target"]:
                    c["target"]["node"] += d["nodes"]
            G["animations"].append(an)
        used |= set(J.get("extensionsUsed", []))
        required |= set(J.get("extensionsRequired", []))
    while len(puffer) % 4:
        puffer.append(0)
    G["buffers"] = [{"byteLength": len(puffer)}]
    for key in ("cameras", "skins", "animations", "samplers", "textures", "images"):
        if not G[key]:
            del G[key]
    if used:
        G["extensionsUsed"] = sorted(used)
    if required:
        G["extensionsRequired"] = sorted(required)
    return G, bytes(puffer)


def schreibe_glb(pfad, J, BIN):
    js = json.dumps(J, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    BIN += b"\0" * ((4 - len(BIN) % 4) % 4)
    laenge = 12 + 8 + len(js) + 8 + len(BIN)
    with open(pfad, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, laenge))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(BIN), 0x004E4942))
        f.write(BIN)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--ausgabe", required=True)
    ap.add_argument("--abstand", type=float, default=6.0, help="Querabstand der Züge in m")
    ap.add_argument("eingaben", nargs="+")
    a = ap.parse_args()
    J, BIN = zusammenfassen(a.eingaben, a.abstand)
    schreibe_glb(a.ausgabe, J, BIN)
    print(f"{a.ausgabe}: {len(J['scenes'][0]['nodes'])} Züge, {len(J['nodes'])} Knoten, "
          f"{len(J.get('animations', []))} Animationen, {(12 + len(BIN)) / 1e6:.1f} MB")
