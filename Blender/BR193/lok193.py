"""Zusammenbau und Bewegungen der Lok BR 193 als Teilbaum; die Güterzüge hängen sie an die Spitze. Allein, zum Prüfen:
    python lok193.py --art db --blend lok.blend --glb lok.glb

Knotenbaum (x in Fahrtrichtung, Führerstand 1 vorn):
  Lok                                  Lokmitte auf Schienenhöhe
    Lok_Kasten                         Lok_Huelle, _Dach, _Unterflur, _Schilder
      Kopf1, Kopf2                     Lokenden, Kopf2 um 180° gedreht; darunter Kopf<n>_Huelle, _Glas, _Schilder, _Zugziel, _Dach,
                                       _Licht_Spitze, _Licht_Schluss, _Licht_Fern, _Kupplung, Wischer<n>_<L|R>_Blatt/_Arm1/_Arm2,
                                       Tuer_<L|R><n> (mit _Glas), Fuehrerstand<n>, Fuehrerstand<n>_Licht
      Stromabnehmer<n>_Grund           > _Unterarm > _Oberarm > _Wippe, _Kuppelstange
    Drehgestell1, Drehgestell2         mit _Radsatz1/2 (drehen um y)

Animationen: Stromabnehmer<n>_heben, Tueren_auf (alle vier) und einzeln Tuer_<L|R><1|2>_auf, Wischer."""
import argparse
import math
import os
import sys
import time
from collections import defaultdict
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import flaechen193 as FL          # setzt die Suchpfade für die gemeinsamen Bausteine
import bau
import masse193 as MA
import material193 as MT
import kopf193 as KO
import kasten193 as KA
import dach193 as DA
import drehgestell193 as DG
import unterflur193 as UF
import schilder193 as SL
import fuehrerstand193 as FS
import zughc as ZH
from naht import naehte
from zug import leeren, _nla, _key, exportiere

FPS = 24
NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", schild="Schilder", zugziel="Zugziel", dach="Dach", unterflur="Unterflur", fstdach="Dach")
TUER_AUF = math.radians(84)
WISCH_STUFEN = 9


def _kopie(o, name, parent):
    c = o.copy(); c.name = name; c.parent = parent; [q.objects.link(c) for q in o.users_collection]; return c


def _tausch(o, stoffe):
    """Eigenes Netz mit anderen Leuchtstoffen für das zweite Ende."""
    o.data = o.data.copy(); o.data.name = o.name
    for i, m in enumerate(o.data.materials):
        if m.name in stoffe: o.data.materials[i] = stoffe[m.name]


def _enden(M, A, art, sch, ka, T, fst, hinten_gekuppelt, zug=None):
    """Beide Lokenden: einmal gebaut, das zweite mit denselben Netzen um 180° gedreht. Eigene Netze haben nur Leuchten und Kupplung."""
    V, H = ZH.lichtstoffe(M, False), ZH.lichtstoffe(M, True); mbs = defaultdict(bau.MeshBuilder); K = [bau.empty(f"Kopf{i}", None, ka, size=.3) for i in (1, 2)]; K[1].rotation_euler = (0, 0, math.pi); seite = {(1, 1): "L1", (1, -1): "R1", (2, 1): "R2", (2, -1): "L2"}
    KO.baue_kopf(mbs, M, A); KA.baue_ende(mbs, M); sch.baue_bug(mbs["schild"]); DA.baue_fst_dach(mbs["fstdach"], M, offen=fst); naehte([mbs[k] for k in ("kasten", "glas", "fstdach")])
    for k, m in mbs.items():
        if not len(m): continue
        o = m.build(f"Kopf1_{NAMEN[k]}", None, K[0])
        if k == "zugziel": o["zugziel_zeilen"] = [z.replace("|", " ") for z in A["zeilen"]]
        c = _kopie(o, f"Kopf2_{NAMEN[k]}", K[1])
        if k.startswith("licht"): _tausch(c, {M[q].name: H[q] for q in ("licht_spitze", "licht_schluss", "licht_fern")}); _tausch(o, {M[q].name: V[q] for q in ("licht_spitze", "licht_schluss", "licht_fern")})
    KA.kuppelteile(M, False).build("Kopf1_Kupplung", None, K[0]); KA.kuppelteile(M, hinten_gekuppelt).build("Kopf2_Kupplung", None, K[1])
    for s in (1, -1):          # Türen, öffnen nach innen
        mb, gl, p = KA.baue_tuer(M, s)
        if art != "railpool": sch._auf(mb, KA.S_[s], "tuer", 6.536 if s < 0 else 6.560, 1.697 if s < 0 else 1.703, -s, off=0.0015)
        naehte([mb, gl]); mb.localize(p); gl.localize(p); t = mb.build(f"Tuer_{seite[1, s]}", None, K[0]); t.location = p; g = gl.build(f"{t.name}_Glas", None, t); u = _kopie(t, f"Tuer_{seite[2, s]}", K[1]); _kopie(g, f"{u.name}_Glas", u)
        for q in (t, u): q["drehen_z"] = -s * TUER_AUF; T["tueren"].append(q)
    for s, blatt, arme in KO.baue_wischer(M):
        ko, R, a = KO.wischer_lage(s, 0.0)
        for e in (1, 2):
            n = f"Wischer{e}_{seite[e, s][0]}"
            if e == 1: teile = [blatt.build(f"{n}_Blatt", None, K[0])] + [m.build(f"{n}_Arm{i + 1}", None, K[0]) for i, m in enumerate(arme)]; erste = teile
            else: teile = [_kopie(o, o.name.replace(f"Wischer1_{seite[1, s][0]}", n), K[1]) for o in erste]
            bau.set_frame(teile[0], ko, R)
            for o, (p, m, q) in zip(teile[1:], a): bau.set_frame(o, p + m * 0.055, KO.arm_rahmen(q - p - m * 0.055, m))
            T["wischer"].append((s, teile))
    if fst:
        for o in FS.baue_fuehrerstand(M, art, K[0], "Fuehrerstand1", zug): _kopie(o, o.name.replace("Fuehrerstand1", "Fuehrerstand2"), K[1])


def baue_lok(art, parent=None, x=0.0, fst=True, hinten_gekuppelt=True, zug=None):
    """Lok unter dem Knoten parent, Mitte bei x. Rückgabe (Knoten, bewegliche Teile, Materialien, Ausführung)."""
    M, L, A = MT.materialien(art, MT.ANZEIGE_RE19 if zug == "re19" else None); T = defaultdict(list); lok = bau.empty("Lok", None, parent, (x, 0, 0), .5); lok["nummer"] = A["name"]; lok["halter"] = A["halter"]; lok["uic"] = A["nummer"]; ka = bau.empty("Lok_Kasten", None, lok, size=.3); sch = SL.Schilder(M, art); _enden(M, A, art, sch, ka, T, fst, hinten_gekuppelt, zug)
    mbs = defaultdict(bau.MeshBuilder); KA.baue_waende(mbs, M, SL.felder(art, M)); sch.baue_seiten(mbs["schild"]); DA.baue_dach(mbs["dach"], M, A["dach"]); UF.baue_unterflur(mbs["unterflur"], M); naehte([mbs[k] for k in ("kasten", "glas", "dach")])
    for k, m in mbs.items():
        if len(m): m.build(f"Lok_{NAMEN.get(k, k)}", None, ka)
    T["stromabnehmer"] = DA.alle_stromabnehmer(M, A["dach"], ka); [DA.pose(t, 0.0) for t in T["stromabnehmer"]]
    T["drehgestelle"] = DG.baue_drehgestelle(M, lok, None, sch); return lok, T, M, A


# ======================================================================= Animationen
def bewegungen(T, vor=""):
    """Bewegungen der Lok als NLA-Spuren; vor = Vorsilbe der gemeinsamen Spuren für eine zweite Lok im Zug."""
    f = lambda t: int(round(t * FPS)) + 1
    for t in T["tueren"]: r = tuple(t.rotation_euler); act = _key(t, "rotation_euler", [(f(1.8 * u), (r[0], r[1], r[2] + t["drehen_z"] * u)) for u in (0, .5, 1)], t.name + "_dreh"); [_nla(t, c, act) for c in (vor + "Tueren_auf", t.name + "_auf")]; t.rotation_euler = r
    for i, t in enumerate(T["stromabnehmer"], 1):          # Kinematik in zwölf Schritten, damit Kuppelstange und Wippe folgen
        W = []
        for k in range(13): DA.pose(t, k / 12); W.append({g: tuple(o.rotation_euler) for g, o in t.items()})
        DA.pose(t, 0.0)
        for g in ("Unterarm", "Oberarm", "Wippe", "Kuppelstange"): act = _key(t[g], "rotation_euler", [(f(4.0 * k / 12), w[g]) for k, w in enumerate(W)], f"{t[g].name}_heben"); _nla(t[g], f"{vor}Stromabnehmer{i}_heben", act); t[g].rotation_euler = W[0][g]
    _wischen(T["wischer"], f, vor + "Wischer")


def _wischen(wischer, f, spur="Wischer"):
    from mathutils import Matrix, Vector
    quat = lambda R: Matrix(np.asarray(R).tolist()).to_quaternion()
    for s, (blatt, *arme) in wischer:
        L = [KO.wischer_lage(s, .5 - .5 * math.cos(2 * math.pi * k / (2 * WISCH_STUFEN))) for k in range(2 * WISCH_STUFEN + 1)]; d0 = [q - p - m * 0.055 for p, m, q in L[0][2]]; R0 = [quat(KO.arm_rahmen(d, a[1])) for d, a in zip(d0, L[0][2])]
        for o in (blatt, *arme): o.rotation_mode = "QUATERNION"; ad = o.animation_data or o.animation_data_create(); ad.action = bpy.data.actions.new(o.name + "_wischen")

        def setze(ko, R, a):
            blatt.location = ko; blatt.rotation_quaternion = quat(R)
            for o, (p, m, q), d, r in zip(arme, a, d0, R0): v = q - p - m * 0.055; o.rotation_quaternion = Vector(d).rotation_difference(Vector(v)) @ r; o.scale = (np.linalg.norm(v) / np.linalg.norm(d), 1, 1)
        for k, z in enumerate(L):
            t = f(2.2 * k / (len(L) - 1)); setze(*z); blatt.keyframe_insert("location", frame=t); blatt.keyframe_insert("rotation_quaternion", frame=t)
            for o in arme: o.keyframe_insert("rotation_quaternion", frame=t); o.keyframe_insert("scale", frame=t)
        for o in (blatt, *arme): _nla(o, spur, o.animation_data.action)
        setze(*L[0])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--art", default="db"); ap.add_argument("--zug", help="re19: Reisezug mit Zugziel RE19 (Railpool)"); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne-fst", action="store_true"); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren(); bau.NAHT = 4e-4; bau.DREH_AUSSEN = True; t0 = time.time()
    root = bau.empty(f"BR193_{a.art}", size=1.0); lok, T, M, A = baue_lok(a.art, root, 0.0, not a.ohne_fst, False, a.zug); bewegungen(T); print(f"gebaut nach {time.time() - t0:.1f} s", flush=True)
    me = {o.data.name: o.data for o in bpy.data.objects if o.type == "MESH"}; dr = {k: sum(len(p.vertices) - 2 for p in m.polygons) for k, m in me.items()}; print("Dreiecke:", sum(dr[o.data.name] for o in bpy.data.objects if o.type == "MESH"), "in der Datei:", sum(dr.values()), "Objekte:", len(bpy.data.objects), flush=True); print(sorted(((v, k) for k, v in dr.items()), reverse=True)[:14])
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: print("Palette:", ZH.palettiere()); exportiere(a.glb, root); print("exportiert", os.path.getsize(a.glb) // 1024, "KiB")


if __name__ == "__main__": main()
