"""Zusammenbau und Export des RE 19 Franken-Thüringen-Express: Vectron 193 802 der Railpool, Doppelstockwagen und Steuerwagen.

    python zug_re19.py --nur lok --blend lok.blend --glb lok_roh.glb        # nur die Lok
"""
import argparse
import os
import sys
import time
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HIER, *p)) for p in (("..", "Gueterwagen"), ("..", "BR193"), ())]
import gueterzug as GZ          # setzt die Suchpfade, fasst Lacke zusammen
import bau
import masse193 as MA
import material193 as MT
import zughc as ZH
import lok193 as LK
from zug import leeren, exportiere

FPS = 24


def lok_eintrag(lok, A, xl): return dict(name="Lok", nummer=A["name"], art="Siemens Vectron BR 193", halter=A["halter"], mitte=round(xl, 4), drehzapfenabstand=2 * MA.DREHZAPFEN, gedreht=False)


def lok_drehgestelle(TL, xl): return [dict(name=f.name, art="SF4", x=round(xl + f.location.x, 4), wagen=["Lok"], achsstand=MA.RADSTAND, radius=MA.R_RAD) for f, _ in TL["drehgestelle"]]


def baue_zug(nur=None, fst=True):
    bau.NAHT = 4e-4; bau.DREH_AUSSEN = True; t0 = time.time(); allein = nur == "lok"; L = MA.LAENGE; root = bau.empty("RE19", size=1.0); x = L / 2; xl = x - MA.LAENGE / 2; lok, TL, M, A = LK.baue_lok("railpool", root, xl, fst, not allein, "re19"); print(f"  Lok nach {time.time() - t0:.1f} s", flush=True)
    root["titel"] = "RE 19 Franken-Thüringen-Express" if not allein else "Vectron 193 802 der Railpool, RE 19"; root["laenge"] = round(L, 3); root["wagen"] = [lok_eintrag(lok, A, xl)]; root["drehgestelle"] = lok_drehgestelle(TL, xl); root["kupplung"] = {"vorn": [L / 2, 1.060, 0.0], "hinten": [-L / 2, 1.060, 0.0], "laenge_ueber_kupplung": round(L, 3), "art": "Schraubenkupplung mit Puffern"}; root["zugziele"] = [z.replace("|", " ") for z in MT.ANZEIGE_RE19]
    for _, w in TL["drehgestelle"]:
        for q in w: q["radius"] = MA.R_RAD
    print("Lacke zusammengefasst:", GZ.gleiche_stoffe()); print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = GZ._lichter(da); _, root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); print(f"  gebaut nach {time.time() - t0:.1f} s", flush=True); return root, TL


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nur"); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne-fst", action="store_true"); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, TL = baue_zug(a.nur, not a.ohne_fst); LK.bewegungen(TL); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = 6 * FPS; sc.frame_set(1)
    ob = [o for o in bpy.data.objects if o.type == "MESH"]; dr = {o.data.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob}; print("Länge:", root["laenge"], "Dreiecke:", sum(dr[o.data.name] for o in ob), "in der Datei:", sum(dr.values()), "Zeichenaufrufe:", sum(len(o.data.materials) for o in ob), "Objekte:", len(bpy.data.objects), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
