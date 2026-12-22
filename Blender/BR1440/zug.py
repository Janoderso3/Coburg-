"""Zusammenbau und Export einer 1440-Variante.

    python zug.py --variante sbahn4 --blend br1440_sbahn4.blend --glb modelle/br1440_sbahn4.glb
    python zug.py --alle --glb-dir modelle

Varianten: hlb3 (HLB ET 352, 3-teilig), hlb4 (HLB, 4-teilig), sbahn4 (S-Bahn Nürnberg, 4-teilig),
regio3 (DB Regio, 3-teilig), regio5 (DB Regio, 5-teilig).

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  BR1440_<variante>                    Zugmitte auf Schienenhöhe
    W1 .. Wn                           Wagen (Ursprung Mitte zwischen den Drehzapfen; Endwagen am Zugschluss
                                       um 180° gedreht)
      Wk_Kasten, Wk_Glas, Wk_Innen ... feste Teile
      Wk_Tuer<n>_<L|R><a|b>            Türflügel (Schwenkschiebetür)
      Wk_TfTuer_<L|R>                  Führerstandstür
      Wk_Licht_Spitze / _Schluss       weiße bzw. rote Scheibe der Leuchten (je Fahrtrichtung eine einblenden);
                                       Fernlicht = Licht_Spitze mit staerke_fern
      Wk_Licht_Tuersignal              Signalleuchten über den Fahrgasttüren
      Wk_Zugziel                       LED-Zugzielanzeigen (Front, bei der HLB auch seitlich im Fenster)
      Wk_Stromabnehmer_Grund > _Unterarm > _Oberarm > _Wippe
    DG1 .. DGm                         Drehgestelle (Ursprung Drehzapfen auf SO)
      DGk_Radsatz1/2                   Radsätze (drehen um die lokale y-Achse; Radius 0,425 m)
Animationen: Tueren_links_auf, Tueren_rechts_auf, TfTueren_auf, Stromabnehmer_heben, Wischer, dazu jede Tür
einzeln: Wk_Tuer<n>_<L|R>_auf (beide Flügel einer Fahrgasttür) und Wk_TfTuer_<L|R>_auf; Kupplung_vorn und
Kupplung_hinten (E-Kontakte fahren zum Kuppeln vor).
Kuppelpunkte: leere Knoten Kupplung_vorn / Kupplung_hinten an den Kupplungsköpfen (Extras "kupplung").

Extras am Wurzelknoten:
  lichter   {Materialname: {farbe, staerke, an}}: alle schaltbaren Lichter (Licht_Spitze mit staerke_fern
            fürs Fernlicht, Licht_Schluss, Licht_Tuertaster, Licht_Tuersignal, Licht_Fuehrerstand,
            Licht_Anzeige_*, Innenlicht, Zugziel, Licht_Fahrgastinfo, Licht_Innenanzeige). Ausgeschaltete
            Lichter haben im glTF keine Leuchtfarbe; das Spiel setzt farbe x staerke.
  zugziele  Liste der Ziele in der Textur des Materials "Zugziel" (Ziel 0 = Ziel der Variante);
  zugziel_ueber  die zugehörigen Zwischenhalte ("über …", leer = keine).
            Die Textur hat je Ziel zwei Zeilen: 2j = Ziel, 2j+1 = "über …". Zeile r anzeigen:
            Texturversatz in v um r / (2 * len(zugziele)) (glTF-UV, v nach unten).
  innenanzeige_zeilen  Zeilen der LED-Innenanzeige (Material "Licht_Innenanzeige", gleiche Ordnung wie
            Zugziel: 2j = Ziel, 2j+1 = "Nächster Halt: …").
  fahrgastinfo_raster  [Spalten, Zeilen] der TFT-Seiten (Material "Licht_Fahrgastinfo"): Ziel j liegt im
            Rasterfeld (j % Spalten, j // Spalten); Versatz (u, v) = (Spalte / Spalten, Zeile / Zeilen).
  fahrgastinfo_halte  je Ziel die Halte der Fahrgastinformation (nächster Halt zuerst).
"""
import os
import sys
import math
import argparse
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bau
import kasten as K
import masse as MA
import material as MT
import wagen as WG
import drehgestell as DG
import dach as DA
import schilder as SH


def leeren():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.actions):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)


def lagen(V):
    """Wagenursprünge und Drehzapfen im Zug (x, Zugmitte = 0)."""
    L = V.laenge
    xs, piv = [], []
    x_front = L / 2
    p = x_front - (K.L_END - K.DZ_END)            # Drehzapfen Enddrehgestell vorn
    piv.append(("end", p))
    for i, w in enumerate(V.wagen):
        if w.art == "end" and i == 0:
            xc = p - K.DZ_END / 2
            p = p - K.DZ_END
        elif w.art == "mitte":
            xc = p - w.laenge / 2
            p = p - w.laenge
        else:
            xc = p - K.DZ_END / 2
            p = p - K.DZ_END
        xs.append(xc)
        piv.append(("jakobs" if i < len(V.wagen) - 1 else "end", p))
    return xs, piv


def baue_zug(key, innen=True):
    V = MA.variante(key)
    M, L = MT.materialien(V.lackierung)
    M["_ziele"] = MA.zugziele(V.ziel)          # für Zugziel- und Fahrgastinfo-Texturen
    SC = SH.Schilder(V, L)
    root = bau.empty("BR1440_" + key, size=1.0)
    root["variante"] = key
    root["titel"] = V.titel
    root["laenge"] = V.laenge
    # für das Spiel: schaltbare Lichter (Materialname -> Einschaltwerte) und Zugziele (Zeilen der Textur)
    root["lichter"] = MT.lichter_liste()
    zz = MA.zugziele(V.ziel)
    root["zugziele"] = [z for z, u in zz]
    root["zugziel_ueber"] = [u for z, u in zz]
    xs, piv = lagen(V)
    teile = {"wagen": [], "drehgestelle": [], "stromabnehmer": [], "tueren": [], "tf_tueren": [], "wischer": [],
             "ekontakt": []}
    for i, (w, xc) in enumerate(zip(V.wagen, xs)):
        name = f"W{i + 1}"
        we = bau.empty(name, parent=root, loc=(xc, 0, 0), size=0.5)
        if w.gedreht:
            we.rotation_euler = (0, 0, math.pi)
        we["nummer"] = w.name
        we["art"] = w.art
        we["drehzapfenabstand"] = w.laenge
        objs = WG.baue_wagen(w, M, L, name, SC, w.name, parent=we)
        G = objs["G"]
        if innen:
            import innen as IN
            IN.baue_innen(w, G, M, L, name, we, objs)
        if w.art == "end":
            import fuehrerstand as FS
            FS.zugziel(V.ziel, name, G["x_k"], we, objs["H"],
                       seite_x=G["x_k"] - 12.13 if V.lackierung == "hlb" else None)
        # Dach
        mbd = DA.ausstattung(w.dach, M, w.laenge, G["x_hinten"], G["x_vorn"], G["x_vorn"] if w.art == "end" else None)
        if w.dach_gespiegelt:
            # Dachgeräte an der Wagenmitte spiegeln; Dachleitung zum vorderen Übergang ergänzen
            mbs_ = bau.MeshBuilder()
            mbs_.extend(mbd, np.diag([-1.0, 1.0, 1.0, 1.0]))
            mbd = mbs_
            DA.dachleitung(mbd, M, [(G["x_vorn"] + 0.19, 0.0, DA.Z_DACH + 0.25), (G["x_vorn"] - 0.6, 0.0, DA.Z_DACH + 0.20),
                                    (G["x_hinten"] + 2.0, 0.0, DA.Z_DACH + 0.20)])
        if len(mbd):
            mbd.build(name + "_Dachgeraete", None, we)
        if w.stromabnehmer:
            xs = (G["x_hinten"] + 4.6) if w.dach_gespiegelt else (G["x_vorn"] - 4.6)
            pa = DA.baue_stromabnehmer(M, name + "_Stromabnehmer", xs, parent=we)
            teile["stromabnehmer"].append(pa)
        for t in objs["tueren"]:
            (teile["tf_tueren"] if "TfTuer" in t.name else teile["tueren"]).append((t, we))
        if "wischer" in objs:
            teile["wischer"].append(objs["wischer"])
        if "ekontakt" in objs:
            teile["ekontakt"].append(objs["ekontakt"])
        teile["wagen"].append(we)
    # Kuppelpunkte: leere Knoten an den Stirnflächen der Kupplungsköpfe (0,15 m hinter der rechnerischen
    # Kupplungsebene, 1,07 m über SO); "hinten" zeigt nach hinten. Zum Kuppeln Punkt auf Punkt legen.
    L_ = V.laenge
    for nm, x, rz in (("Kupplung_vorn", L_ / 2 - 0.15, 0.0), ("Kupplung_hinten", -(L_ / 2 - 0.15), math.pi)):
        e = bau.empty(nm, parent=root, loc=(x, 0.0, 1.07), size=0.2)
        e.rotation_euler = (0, 0, rz)
    root["kupplung"] = {"vorn": [L_ / 2 - 0.15, 1.07, 0.0], "hinten": [-(L_ / 2 - 0.15), 1.07, 0.0],
                        "laenge_ueber_kupplung": L_ - 0.30}
    # Drehgestelle an den Drehzapfen
    for k, (art, xp) in enumerate(piv):
        ach = K.ACHS_END if art == "end" else K.ACHS_JAK
        ob, rs = DG.baue_drehgestell(M, f"DG{k + 1}", ach, art, parent=root)
        ob.location = (xp, 0, 0)
        if art == "end" and k > 0:
            ob.rotation_euler = (0, 0, math.pi)
        teile["drehgestelle"].append((ob, rs))
    if "_fgi_raster" in M:
        root["fahrgastinfo_raster"] = list(M["_fgi_raster"])
        root["innenanzeige_zeilen"] = 2 * len(zz)
        root["fahrgastinfo_halte"] = [MA.halte(z) for z, u in zz]
    # Standbilder (Blender): vorn weiß, hinten rot; im glTF sind beide Scheiben vorhanden
    leuchten = [o for o in root.children_recursive if o.name.endswith(("_Licht_Spitze", "_Licht_Schluss"))]
    for o in leuchten:
        vorn = o.parent is not None and o.parent.name == "W1"
        o.hide_render = o.name.endswith("_Licht_Schluss") if vorn else o.name.endswith("_Licht_Spitze")
    return root, teile, V


# ======================================================================= Animationen
def _nla(ob, track, action):
    ad = ob.animation_data or ob.animation_data_create()
    tr = ad.nla_tracks.new()
    tr.name = track
    st = tr.strips.new(track, int(action.frame_range[0]), action)
    st.name = track
    ad.action = None


def _key(ob, path, frames_values, name, idx=None):
    act = bpy.data.actions.new(name)
    ad = ob.animation_data or ob.animation_data_create()
    ad.action = act
    for f, v in frames_values:
        if path == "location":
            ob.location = v
        elif path == "rotation_euler":
            ob.rotation_euler = v
        ob.keyframe_insert(path, frame=f)
    return act


def animationen(teile, fps=24):
    sc = bpy.context.scene
    sc.render.fps = fps
    # Türen: 0,4 s ausstellen, dann bis 2,6 s schieben
    for side, clip in ((1, "Tueren_links_auf"), (-1, "Tueren_rechts_auf")):
        for t, we in teile["tueren"]:
            if (t.name.split("_")[-1][0] == "L") != (side > 0):
                continue
            p0 = tuple(t.location)
            aus = t["oeffnen_aus"]
            sch = t["oeffnen_schieben"]
            p1 = (p0[0] + aus[0], p0[1] + aus[1], p0[2] + aus[2])
            p2 = (p1[0] + sch[0], p1[1] + sch[1], p1[2] + sch[2])
            act = _key(t, "location", [(1, p0), (int(0.4 * fps) + 1, p1), (int(2.6 * fps) + 1, p2)], f"{clip}_{t.name}")
            _nla(t, clip, act)
            # dieselbe Bewegung als eigener Clip je Tür (beide Flügel): z. B. "W1_Tuer1_L_auf"
            _nla(t, t.name[:-1] + "_auf", act)
            t.location = p0
    for t, we in teile["tf_tueren"]:
        r0 = tuple(t.rotation_euler)
        ang = math.radians(t["dreh_winkel"])
        act = _key(t, "rotation_euler", [(1, r0), (int(1.5 * fps) + 1, (r0[0], r0[1], r0[2] + ang))], f"TfTueren_auf_{t.name}")
        _nla(t, "TfTueren_auf", act)
        _nla(t, t.name + "_auf", act)                   # einzeln, z. B. "W1_TfTuer_L_auf"
        t.rotation_euler = r0
    # Kuppeln: E-Kontakte fahren in 1,5 s 0,10 m vor (vorderer und hinterer Endwagen getrennt)
    for k, e in enumerate(teile["ekontakt"]):
        p0 = tuple(e.location)
        d = e["kuppeln_vor"]
        p1 = (p0[0] + d[0], p0[1] + d[1], p0[2] + d[2])
        clip = "Kupplung_vorn" if k == 0 else "Kupplung_hinten"
        act = _key(e, "location", [(1, p0), (int(1.5 * fps) + 1, p1)], f"{clip}_{e.name}")
        _nla(e, clip, act)
        e.location = p0
    # Stromabnehmer heben (4 s)
    for pa in teile["stromabnehmer"]:
        frames = []
        for k in range(9):
            tt = k / 8
            DA.pose_stromabnehmer(pa, tt)
            frames.append((1 + int(tt * 4 * fps), {n: tuple(pa[n].rotation_euler) for n in ("unter", "ober", "wippe")}))
        for n in ("unter", "ober", "wippe"):
            ob = pa[n]
            act = bpy.data.actions.new(f"Stromabnehmer_heben_{ob.name}")
            ad = ob.animation_data or ob.animation_data_create()
            ad.action = act
            for f, vals in frames:
                ob.rotation_euler = vals[n]
                ob.keyframe_insert("rotation_euler", frame=f)
            _nla(ob, "Stromabnehmer_heben", act)
        DA.pose_stromabnehmer(pa, 0.0)
    # Wischer: einmal hin und zurück (2 s)
    for w in teile["wischer"]:
        r0 = tuple(w.rotation_euler)
        ax = np.array(w["dreh_achse"])
        # Drehung um die Flächennormale: als Euler-Näherung um die Hauptachse x (Normale zeigt nach vorn)
        wink = math.radians(float(w.get("wisch_winkel", -75.0)))
        act = _key(w, "rotation_euler", [(1, r0), (int(1.0 * fps) + 1, (r0[0] + wink * np.sign(ax[0] or 1), r0[1], r0[2])),
                                          (int(2.0 * fps) + 1, r0)], f"Wischer_{w.name}")
        _nla(w, "Wischer", act)
        w.rotation_euler = r0
    sc.frame_start = 1
    sc.frame_end = int(4 * fps) + 1


# ======================================================================= Export
def exportiere(glb, root):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bpy.data.objects:
        ob.select_set(True)
    kw = dict(filepath=glb, export_format="GLB", use_selection=False, export_yup=True, export_apply=False,
              export_extras=True, export_animations=True, export_animation_mode="NLA_TRACKS",
              export_force_sampling=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
              export_image_format="AUTO")
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop("export_animation_mode", None)
        bpy.ops.export_scene.gltf(**kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variante", default="sbahn4")
    ap.add_argument("--alle", action="store_true")
    ap.add_argument("--blend")
    ap.add_argument("--glb")
    ap.add_argument("--glb-dir")
    ap.add_argument("--ohne-innen", action="store_true")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    keys = MA.VARIANTEN if a.alle else [a.variante]
    for key in keys:
        leeren()
        root, teile, V = baue_zug(key, innen=not a.ohne_innen)
        bpy.context.scene["zug_laenge"] = V.laenge
        animationen(teile)
        if a.blend:
            bpy.ops.wm.save_as_mainfile(filepath=a.blend if not a.alle else a.blend.replace(".blend", f"_{key}.blend"))
        glb = a.glb if a.glb else (os.path.join(a.glb_dir, f"br1440_{key}.glb") if a.glb_dir else None)
        if glb:
            os.makedirs(os.path.dirname(os.path.abspath(glb)), exist_ok=True)
            exportiere(glb, root)
            print("exportiert", glb, os.path.getsize(glb) // 1024, "KiB", flush=True)


if __name__ == "__main__":
    main()
