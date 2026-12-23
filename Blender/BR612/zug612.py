"""Zusammenbau, Animationen und Export der Baureihe 612 (DB Regio, Verkehrsrot).

    python zug612.py --blend br612.blend --glb modelle/br612_db_voll.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  BR612_db                             Zugmitte auf Schienenhöhe
    W1, W2                             Wagen (Ursprung Mitte zwischen den Drehzapfen; W2 um 180° gedreht)
      Wk_Neige                         Drehpunkt der Neigetechnik (1,65 m über SO, dreht um x, bis ±8°)
        Wk_Kasten                      Wagenkoordinaten; darunter alle Teile des Kastens:
          Wk_Huelle, Wk_Glas, Wk_Innen ...  feste Teile
          Wk_Tuer<n>_<L|R>             Türblätter (1 = vordere Tür, 2 = Endtür)
          Wk_Glastuer1/2               Glasschiebetüren im Fahrgastraum
          Wk_FstTuer                   Tür zum Führerstand
          Wk_Wischer, Wk_EKontakt
          Wk_Licht_Spitze / _Schluss / _Fern   Scheiben der Leuchten (je Fahrtrichtung weiß oder rot einblenden)
          Wk_Zugziel                   Zugzielanzeigen (Front und Seite)
      DG<n>                            Drehgestelle (Ursprung Drehzapfen auf SO), neigen sich nicht
        DG<n>_Radsatz1/2               Radsätze (drehen um die lokale y-Achse; Radius 0,445 m)
    Uebergang_Neige                    Faltenbalg und Hülle zwischen den Wagen (neigen mit)
    Kupplung_vorn / Kupplung_hinten    Kuppelpunkte

Animationen: Neigen_links, Neigen_rechts (0 bis 8° in 3 s), Tueren_links_auf, Tueren_rechts_auf (in Fahrtrichtung),
jede Tür einzeln Wk_Tuer<n>_<L|R>_auf, W1/W2_FstTuer_auf, Glastueren_auf und
einzeln Wk_Glastuer<n>_auf, Wischer, Kupplung_vorn, Kupplung_hinten.
Extras am Wurzelknoten: siehe README.
"""
import os
import re
import sys
import math
import argparse
import importlib
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(os.path.dirname(HIER), "BR1440"), HIER): sys.path.insert(0, p)
import bau
import masse612 as MA
import material612 as MT
import kopf612 as KF
import wagen612 as WG
import dach612 as DA
import drehgestell612 as DG
import unterflur612 as UF
from zug import leeren, _nla, _key, exportiere

FPS = 24
ALLES = ("schilder", "innen", "fst", "dach", "dg", "unterflur")


def _optional(name):
    return importlib.import_module(name) if os.path.exists(os.path.join(HIER, name + ".py")) else None


def baue_zug(nummer=112, teile=ALLES, titel="BR 612 DB Regio"):
    M, L = MT.materialien(); wa = MA.wagen(nummer); root = bau.empty("BR612_db", size=1.0); T = {"tueren": [], "fst_tueren": [], "glastueren": [], "wischer": [], "ekontakt": [], "neigen": [], "wagen": [], "dg": []}
    root["titel"] = f"{titel} {wa[0].nummer} / {wa[1].nummer}"; root["laenge"] = MA.L_ZUG; root["lichter"] = MT.lichter_liste(); root["neigung"] = dict(grad=MA.NEIGE_GRAD, drehpunkt_hoehe=MA.Z_NEIGE); root["drehgestelle_je_wagen"] = [[0, 1], [2, 3]]; root["radius_rad"] = MA.R_RAD
    SC = _optional("schilder612") if "schilder" in teile else None; IN = _optional("innen612") if "innen" in teile else None; FS = _optional("fuehrerstand612") if "fst" in teile else None
    sch = SC.Schilder(M, wa) if SC else None; netze = {}
    if SC:
        for k, v in sch.extras().items(): root[k] = v
    for i, w in enumerate(wa):
        n = f"W{i + 1}"; we = bau.empty(n, parent=root, loc=((1 if i == 0 else -1) * MA.S0, 0, 0), size=0.5); we.rotation_euler = (0, 0, math.pi if i else 0.0); we["nummer"] = w.nummer; we["drehzapfenabstand"] = MA.DZ
        ng = bau.empty(n + "_Neige", parent=we, loc=(0, 0, MA.Z_NEIGE), size=0.4); ka = bau.empty(n + "_Kasten", parent=ng, loc=(0, 0, -MA.Z_NEIGE), size=0.3)
        mbs = {k: bau.MeshBuilder() for k in ("kasten", "glas", "licht_spitze", "licht_schluss", "licht_fern", "kupplung", "ekontakt", "licht_tuersignal", "licht_taster", "dach", "unterflur")}
        KF.baue_kopf(mbs, M, MA.X_K, w.name == "A"); KF.baue_kupplung(mbs["kupplung"], mbs["ekontakt"], M, MA.X_K); KF.baue_schlauch(mbs["kasten"], M, MA.X_K)
        for s in (1, -1): WG.seitenwand(mbs, w, M, s)
        WG.dach(mbs, M); WG.ende(mbs, M)
        if "dach" in teile: DA.baue_dach(mbs["dach"], M, w)
        if "unterflur" in teile: UF.baue_unterflur(mbs["unterflur"], M, w)
        T["tueren"] += [(o, i) for o in WG.baue_tueren(M, n, ka)]
        wi, p, nn = KF.baue_wischer(M, MA.X_K); o = wi.build(n + "_Wischer", None, ka); bau.set_frame(o, p); o["dreh_achse"] = [float(q) for q in nn]; T["wischer"].append(o)
        NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", kupplung="Kupplung", ekontakt="EKontakt", licht_tuersignal="Licht_Tuersignal", licht_taster="Licht_Tuertaster", dach="Dachgeraete", unterflur="Unterflur")
        for k, m in mbs.items():
            if not len(m): continue
            o = m.build(f"{n}_{NAMEN[k]}", None, ka)
            if k == "ekontakt": o["kuppeln_vor"] = [0.10, 0.0, 0.0]; T["ekontakt"].append(o)
            if k in ("licht_spitze", "licht_schluss"): o.hide_render = (k == "licht_schluss") == (i == 0)
        if sch: sch.wagen(w, n, ka)
        if IN: q = IN.baue_innen(w, M, n, ka, sch); T["fst_tueren"] += q["fst"]; T["glastueren"] += q["glas"]
        if FS: FS.baue_fuehrerstand(w, M, n, ka, sch)
        if "dg" in teile: T["dg"] += DG.baue_drehgestelle(M, we, (1, 2) if i == 0 else (4, 3), None, netze, sch)
        T["neigen"].append((ng, 1 if i == 0 else -1)); T["wagen"].append(we)
    ue = bau.empty("Uebergang_Neige", parent=root, loc=(0, 0, MA.Z_NEIGE), size=0.3); b, h = WG.uebergang(M)
    for nm, m in (("Uebergang_Balg", b), ("Uebergang_Huelle", h)): o = m.build(nm, None, ue); o.location = (0, 0, -MA.Z_NEIGE)
    T["neigen"].append((ue, 1))
    for nm, s in (("Kupplung_vorn", 1), ("Kupplung_hinten", -1)): e = bau.empty(nm, parent=root, loc=(s * MA.L_WAGEN, 0, KF.Z_KUPPLUNG), size=0.2); e.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    root["kupplung"] = {"vorn": [MA.L_WAGEN, KF.Z_KUPPLUNG, 0.0], "hinten": [-MA.L_WAGEN, KF.Z_KUPPLUNG, 0.0], "laenge_ueber_kupplung": MA.L_ZUG}
    root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = stoffgruppen()
    return root, T


def stoffgruppen():
    """Materialien, die nur im Fahrgastraum oder nur im Führerstand vorkommen (zum Aufhellen bei Nacht)."""
    G = {"innen": set(), "fst": set(), "aussen": set(), "tuer": set()}
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        n = re.sub(r"^W\d_", "", o.name); g = "fst" if n.startswith(("Fuehrerstand", "Licht_Fuehrerstand")) else "innen" if re.match(r"Innen|Decke|Sitze|Ausstattung|Anzeigen_innen|Glastuer", n) else "tuer" if re.match(r"Tuer|FstTuer", n) else "aussen"
        G[g] |= {o.data.materials[i].name for i in {q.material_index for q in o.data.polygons}}
    ok = lambda s: sorted(n for n in s if not n.startswith(("Licht_", "Innenlicht", "Glas")))
    return ok((G["innen"] | {"Tuer Innenseite 612"}) - G["aussen"] - G["fst"]), ok(G["fst"] - G["aussen"] - G["innen"] - G["tuer"])


# ======================================================================= Animationen
def animationen(T):
    sc = bpy.context.scene; sc.render.fps = FPS; f = lambda t: int(round(t * FPS)) + 1
    for clip, vz in (("Neigen_links", 1), ("Neigen_rechts", -1)):          # links: Kasten legt sich nach links (Linksbogen)
        for ob, s in T["neigen"]:
            w = -vz * s * math.radians(MA.NEIGE_GRAD); act = _key(ob, "rotation_euler", [(f(k * 0.25), (w * (0.5 - 0.5 * math.cos(math.pi * k / 12)), 0, 0)) for k in range(13)], f"{clip}_{ob.name}"); _nla(ob, clip, act); ob.rotation_euler = (0, 0, 0)
    for t, i in T["tueren"]:
        p0 = tuple(t.location); a, s = t["oeffnen_aus"], t["oeffnen_schieben"]; p1 = tuple(p0[k] + a[k] for k in range(3)); p2 = tuple(p1[k] + s[k] for k in range(3)); links = t.name.endswith("_L") == (i == 0)          # W2 ist gedreht
        act = _key(t, "location", [(1, p0), (f(0.5), p1), (f(2.8), p2)], t.name + "_auf"); _nla(t, "Tueren_links_auf" if links else "Tueren_rechts_auf", act); _nla(t, t.name + "_auf", act); t.location = p0
    for t in T["fst_tueren"]:
        r0 = tuple(t.rotation_euler); act = _key(t, "rotation_euler", [(1, r0), (f(1.4), (r0[0], r0[1], r0[2] + math.radians(t["dreh_winkel"])))], t.name + "_auf"); _nla(t, t.name + "_auf", act); t.rotation_euler = r0
    for t in T["glastueren"]:
        p0 = tuple(t.location); act = _key(t, "location", [(1, p0), (f(1.6), tuple(p0[k] + t["oeffnen_schieben"][k] for k in range(3)))], t.name + "_auf"); _nla(t, "Glastueren_auf", act); _nla(t, t.name + "_auf", act); t.location = p0
    for e, clip in zip(T["ekontakt"], ("Kupplung_vorn", "Kupplung_hinten")):
        p0 = tuple(e.location); d = e["kuppeln_vor"]; act = _key(e, "location", [(1, p0), (f(1.5), tuple(p0[k] + d[k] for k in range(3)))], f"{clip}_{e.name}"); _nla(e, clip, act); e.location = p0
    from mathutils import Quaternion
    for w in T["wischer"]:          # einmal hin und zurück über die Scheibe
        w.rotation_mode = "QUATERNION"; act = bpy.data.actions.new("Wischer_" + w.name); ad = w.animation_data or w.animation_data_create(); ad.action = act
        for k in range(17): t = k / 16; w.rotation_quaternion = Quaternion(list(w["dreh_achse"]), math.radians(KF.WISCH_WINKEL) * (0.5 - 0.5 * math.cos(2 * math.pi * t))); w.keyframe_insert("rotation_quaternion", frame=f(2.0 * t))
        _nla(w, "Wischer", act); w.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_start = 1; sc.frame_end = f(3.0); sc.frame_set(1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nummer", type=int, default=112); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne", default="")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren(); root, T = baue_zug(a.nummer, [t for t in ALLES if t not in a.ohne.split(",")]); bpy.context.scene["zug_laenge"] = MA.L_ZUG; animationen(T)
    print("Flächen:", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__":
    main()
