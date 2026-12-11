"""GLB -> glTF-JSON mit eingebettetem Puffer (data-URI), z. B. für Hosts, die nur .json ausliefern.

    python glb2json.py crossway.glb crossway.gltf.json
"""
import base64
import json
import struct
import sys


def convert(src, dst):
    b = open(src, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", b, 0)
    assert magic == b"glTF" and version == 2, "keine GLB-2.0-Datei"
    off, doc, binary = 12, None, b""
    while off < length:
        clen, ctype = struct.unpack_from("<I4s", b, off)
        chunk = b[off + 8: off + 8 + clen]
        if ctype == b"JSON":
            doc = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            binary = chunk
        off += 8 + clen
    if doc.get("buffers"):
        doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(binary).decode("ascii")
        doc["buffers"][0]["byteLength"] = len(binary)
    with open(dst, "w") as f:
        json.dump(doc, f, separators=(",", ":"))


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
