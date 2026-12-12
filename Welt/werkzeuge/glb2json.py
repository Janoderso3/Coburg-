"""GLB -> glTF-JSON mit eingebettetem Puffer 0 (die Artefakt-Seite lädt .json-Dateien; der Betrachter baut daraus wieder ein GLB im Speicher)."""
import base64, json, struct, sys, os
src, dst = sys.argv[1], sys.argv[2]
b = open(src, "rb").read()
L = struct.unpack("<I", b[12:16])[0]
doc = json.loads(b[20:20 + L])
o = 20 + L
BL = struct.unpack("<I", b[o:o + 4])[0]
blob = b[o + 8:o + 8 + BL]
doc["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(blob).decode()
doc["asset"]["copyright"] = "Kartendaten (c) OpenStreetMap-Mitwirkende (ODbL), Overture Maps Foundation; Gelaende: Terrain Tiles (Mapzen/AWS)"
open(dst, "w").write(json.dumps(doc, separators=(",", ":")))
