"""Bettet die Klänge (schleifen.py) in eine fertige GLB ein: Erweiterung KHR_audio_emitter (Khronos-Entwurf), WAV-Daten als bufferView.

    python klang_glb.py ein.glb klangordner aus.glb [Knoten]

Programme ohne diese Erweiterung überlesen den Ton; das Modell bleibt dasselbe. Am Knoten (Vorgabe: Lok) hängt ein räumlicher Sender mit allen
Schleifen. Welche Quelle wozu dient, steht zusätzlich in extensions.KHR_audio_emitter.extras.klang (Bezugsgeschwindigkeiten, Hz je km/h).
Nach gltfpack ausführen, denn das wirft fremde Erweiterungen weg."""
import json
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


def main(ein, ordner, aus, knoten="Lok"):
    j, b = lese(ein); K = json.load(open(f"{ordner}/klang.json")); E = dict(audio=[], sources=[], emitters=[]); nr = {}
    assert len(j["buffers"]) >= 1 and "uri" not in j["buffers"][0], "Puffer nicht eingebettet"
    dateien = [q["datei"] for q in K["motor"]] + [K["grund_stand"], K["grund_fahrt"]["datei"], *K["pfeifen"]]
    for f in dateien:
        w = open(f"{ordner}/{f}", "rb").read(); b += b"\0" * (-len(b) % 4); j["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=len(w), name=f)); b += w; nr[f] = len(E["sources"]); schleife = not f.startswith("pfeife"); E["audio"].append(dict(bufferView=len(j["bufferViews"]) - 1, mimeType="audio/wav", name=f)); E["sources"].append(dict(name=f[:-4], audio=nr[f], gain=1.0, loop=schleife, autoplay=False))
    E["emitters"].append(dict(name="Lok_Klang", type="positional", gain=1.0, sources=list(range(len(dateien))), positional=dict(shapeType="omnidirectional", distanceModel="inverse", refDistance=12.0, maxDistance=1500.0, rolloffFactor=1.0)))
    E["extras"] = dict(klang=dict(hz_je_kmh=K["hz_je_kmh"], motor=[dict(quelle=nr[q["datei"]], kmh=q["kmh"]) for q in K["motor"]], grund_stand=nr[K["grund_stand"]], grund_fahrt=dict(quelle=nr[K["grund_fahrt"]["datei"]], kmh=K["grund_fahrt"]["kmh"]), pfeifen=[nr[f] for f in K["pfeifen"]]))
    ziel = [i for i, n in enumerate(j["nodes"]) if n.get("name") == knoten]; assert ziel, f"Knoten {knoten} fehlt"; j["nodes"][ziel[0]].setdefault("extensions", {})["KHR_audio_emitter"] = dict(emitter=0); j.setdefault("extensions", {})["KHR_audio_emitter"] = E; j["extensionsUsed"] = sorted(set(j.get("extensionsUsed", [])) | {"KHR_audio_emitter"}); schreibe(aus, j, b); print(aus, len(b) // 1024, "KiB,", len(dateien), "Klänge am Knoten", knoten)


if __name__ == "__main__": main(*sys.argv[1:])
