"""Bettet die Klänge (schleifen.py) in eine fertige GLB ein: Erweiterung KHR_audio_emitter (Khronos-Entwurf), WAV-Daten als bufferView.

    python klang_glb.py ein.glb klangordner aus.glb [Knoten[,Knoten …]] [zusatzordner]

Programme ohne diese Erweiterung überlesen den Ton; das Modell bleibt dasselbe. An jedem genannten Knoten (Vorgabe: Lok) hängt ein räumlicher Sender
mit allen Schleifen; die Klangdaten liegen nur einmal in der Datei. Welche Quelle wozu dient, steht zusätzlich in
extensions.KHR_audio_emitter.extras.klang (Bezugsgeschwindigkeiten, Hz je km/h). Der Zusatzordner (zusatz.json, z. B. aus Dosto/ton/zusatzklang.py)
bringt einmalige Klänge für Türen, Bremsen, Stromabnehmer und Ansagen mit; sie hängen an Loks und Wagen. Klangordner "-" = nur Zusatzklänge. Sind die Motorwagen eines Triebzugs selbst
Wagen (W2,W3), teilen sich beide Arten von Quellen einen Sender.
Nach gltfpack ausführen, denn das wirft fremde Erweiterungen weg."""
import json
import re
import struct
import sys


def lese(p):
    d = open(p, "rb").read(); assert d[:4] == b"glTF", "keine GLB"; n = struct.unpack_from("<I", d, 8)[0]; i = 12; j = b = None
    while i < n:
        l, t = struct.unpack_from("<II", d, i); c = d[i + 8:i + 8 + l]; i += 8 + l
        if t == 0x4E4F534A: j = json.loads(c)
        elif t == 0x004E4942: b = bytearray(c)
    return j, b if b is not None else bytearray()


def schreibe(p, j, b):
    b = bytes(b) + b"\0" * (-len(b) % 4); j["buffers"][0]["byteLength"] = len(b); q = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode(); q += b" " * (-len(q) % 4); open(p, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(q) + len(b)) + struct.pack("<II", len(q), 0x4E4F534A) + q + struct.pack("<II", len(b), 0x004E4942) + b)


def main(ein, ordner, aus, knoten="Lok", zusatz=None):
    j, b = lese(ein); K = json.load(open(f"{ordner}/klang.json")) if ordner != "-" else dict(hz_je_kmh=7.4, motor=[], pfeifen=[]); E = dict(audio=[], sources=[], emitters=[]); nr = {}; namen = {n.get("name"): i for i, n in enumerate(j["nodes"])}
    assert len(j["buffers"]) >= 1 and "uri" not in j["buffers"][0], "Puffer nicht eingebettet"
    def ton(pfad, name):          # WAV einmal ablegen, Nummer des Klangs zurück
        if name not in nr:
            w = open(pfad, "rb").read(); b.extend(b"\0" * (-len(b) % 4)); j["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=len(w), name=name)); b.extend(w); nr[name] = len(E["audio"]); E["audio"].append(dict(bufferView=len(j["bufferViews"]) - 1, mimeType="audio/wav", name=name))
        return nr[name]
    def quelle(pfad, name, schleife, pegel=1.0, vor=""): E["sources"].append(dict(name=vor + name[:-4], audio=ton(pfad, name), gain=pegel, loop=schleife, autoplay=False)); return len(E["sources"]) - 1
    def sender(k, name, q, nah):
        E["emitters"].append(dict(name=name, type="positional", gain=1.0, sources=q, positional=dict(shapeType="omnidirectional", distanceModel="inverse", refDistance=nah, maxDistance=1500.0, rolloffFactor=1.0)))
        assert k in namen, f"Knoten {k} fehlt"; n = j["nodes"][namen[k]].setdefault("extensions", {})
        if "KHR_audio_emitter" in n: assert E["emitters"][n["KHR_audio_emitter"]["emitter"]]["name"] == name; E["emitters"].pop(); E["emitters"][n["KHR_audio_emitter"]["emitter"]]["sources"] += q
        else: n["KHR_audio_emitter"] = dict(emitter=len(E["emitters"]) - 1)
    dateien = [q["datei"] for q in K["motor"]] + ([K["grund_stand"], K["grund_fahrt"]["datei"], *K["pfeifen"], *([K["netz"]] if "netz" in K else [])] if K["motor"] else []); loks = knoten.split(","); Z = json.load(open(f"{zusatz}/zusatz.json"))["klaenge"] if zusatz else {}; lokton = {k: q for k, q in Z.items() if q["ort"] == "lok"}; tabelle = {}; wo = {}
    for i, k in enumerate(loks):
        vor = "" if i == 0 else k + "_"; q = [quelle(f"{ordner}/{f}", f, not f.startswith("pfeife"), 1.0, vor) for f in dateien]; q += [quelle(f"{zusatz}/{z['datei']}", z["datei"], z["schleife"], z["pegel"], vor) for z in lokton.values()]; sender(k, k + "_Klang", q, 12.0)
        if i == 0: wo = dict(zip(dateien, q)); tabelle.update({n: q[len(dateien) + m] for m, n in enumerate(lokton)})
    rest = {k: q for k, q in Z.items() if q["ort"] == "wagen"}; w = sorted((n for n in namen if n and re.fullmatch(r"W\d+", n)), key=lambda n: int(n[1:])) if rest else []
    for i, k in enumerate(w):
        q = [quelle(f"{zusatz}/{z['datei']}", z["datei"], z["schleife"], z["pegel"], k + "_") for z in rest.values()]; sender(k, k + "_Klang", q, 8.0)
        if i == 0: tabelle.update(dict(zip(rest, q)))
    E["extras"] = dict(klang=dict(hz_je_kmh=K["hz_je_kmh"], loks=loks, wagen=w, motor=[dict(quelle=wo[q["datei"]], **{k: v for k, v in q.items() if k != "datei"}) for q in K["motor"]], **({"netz": wo[K["netz"]]} if "netz" in K else {}), **(dict(grund_stand=wo[K["grund_stand"]], grund_fahrt=dict(quelle=wo[K["grund_fahrt"]["datei"]], kmh=K["grund_fahrt"]["kmh"])) if K["motor"] else {}), pfeifen=[wo[f] for f in K["pfeifen"]], zusatz={k: dict(quelle=tabelle[k], pegel=q["pegel"], schleife=q["schleife"], ort=q["ort"], wozu=q["wozu"]) for k, q in Z.items()}))
    j.setdefault("extensions", {})["KHR_audio_emitter"] = E; j["extensionsUsed"] = sorted(set(j.get("extensionsUsed", [])) | {"KHR_audio_emitter"}); schreibe(aus, j, b); print(aus, len(b) // 1024, "KiB,", len(E["audio"]), "Klänge,", len(E["sources"]), "Quellen,", len(E["emitters"]), "Sender an", ", ".join(loks + w))


if __name__ == "__main__": main(*sys.argv[1:])
