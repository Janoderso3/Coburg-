#!/bin/bash
# Kacheln komprimieren (meshopt, 16-Bit-Positionen und -Texturkoordinaten) und für den Web-Betrachter umwandeln.
#   werkzeuge/packen.sh ROH_AUSGABE      (Ordner mit den .glb von welt_bauen.py)
# Ergebnis: kacheln/*.glb (für Unity/glTFast mit meshopt) und betrachter/kacheln/*.gltf.json, betrachter/welt.json
# gltfpack: npm install gltfpack (WASM-Ausgabe, keine weitere Installation nötig)
set -e
HIER="$(cd "$(dirname "$0")/.." && pwd)"
ROH="$1"
GP="${GLTFPACK:-npx --yes gltfpack}"
mkdir -p "$HIER/kacheln" "$HIER/betrachter/kacheln"
for f in "$ROH"/*.glb; do
  n=$(basename "$f" .glb)
  $GP -i "$f" -o "$HIER/kacheln/$n.glb" -cc -kn -km -kv -vtf -vt 16 -vp 16 >/dev/null
  python3 "$HIER/werkzeuge/glb2json.py" "$HIER/kacheln/$n.glb" "$HIER/betrachter/kacheln/$n.gltf.json"
done
cp "$ROH/welt.json" "$HIER/kacheln/welt.json"
cp "$ROH/welt.json" "$HIER/betrachter/welt.json"
