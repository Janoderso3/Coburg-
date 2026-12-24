"""Zusammenbau, Animationen und Export des Regio-Shuttle RS1, VT 650.720 „Coburg“ der agilis.

    python zug650.py --blend vt650.blend --glb roh.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  VT650_agilis                         Wagenmitte auf Schienenhöhe
    W1                                 Triebwagen
      W1_Kasten                        darunter alle Teile des Kastens:
        Kasten_Huelle, _Glas, _Dach, _Unterflur, _Schilder, _Zugziel ...         feste Teile
        Kopf1, Kopf2                   Wagenenden, Kopf2 um 180° gedreht; darunter Kopf<n>_Huelle, _Glas, _Schilder, _Zugziel,
                                       _Licht_Spitze, _Licht_Schluss, _Licht_Fern, Wischer<n>, Kupplung<n> > Kuppelbuegel<n>,
                                       Fuehrerstand<n>, Fuehrerstand<n>_Licht
        Tuer_<L|R><1|2>_<vorn|hinten>  Türblätter, L = links in Fahrtrichtung, 1 = vorderes Ende; Schiebetritt_<L|R><1|2>
        Fahrgastraum_Mitte             Mitte_*, WC_Tuer
        Fahrgastraum_1, Fahrgastraum_2 Ende<n>_*, Fst_Tuer<n>
      Drehgestell1, Drehgestell2       mit _Radsatz1/2 (drehen um y), Drehgestell1 vorn
    Kupplung_vorn / Kupplung_hinten    Kuppelpunkte (Ebene der Pufferteller)

Animationen: Tueren_links_auf, Tueren_rechts_auf, jede Tür einzeln Tuer_<L|R><1|2>_auf, Tritte_links_aus, Tritte_rechts_aus und
einzeln Tritt_<L|R><1|2>_aus, Fuehrerstandstueren_auf und einzeln Fst_Tuer<n>_auf, Innentueren_auf und WC_Tuer_auf, Wischer,
Kupplung_vorn, Kupplung_hinten. Extras am Wurzelknoten: siehe README."""
import argparse
import math
import os
import re
import sys
import time
from collections import defaultdict
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import flaechen650 as FL          # setzt die Suchpfade für die gemeinsamen Bausteine
import bau
import masse650 as MA
import material650 as MT
import wagen650 as WA
import kopf650 as KO
import dach650 as DA
import drehgestell650 as DG
import unterflur650 as UF
import schilder650 as SL
import zughc as ZH
from naht import naehte
from zug import leeren, _nla, _key, exportiere

FPS = 24
ALLES = ("innen", "fst")
NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", schild="Schilder", zugziel="Zugziel", dach="Dach", unterflur="Unterflur")
KUPPELN = (math.radians(-68.1), math.radians(-88.2))          # Kupplung und Bügel eingehängt in den Haken des Nachbarwagens (Pufferteller berühren sich)


def zone(name):
    if re.match(r"Fuehrerstand\d", name): return "Fuehrerstand"
    return "Fahrgastraum" if re.match(r"Mitte_|Ende\d_|WC_Tuer|Fst_Tuer", name) else "Aussen"


ZH.zone = zone          # Farbtafeln und Stoffgruppen des Desiro HC mit den Bereichen dieses Zuges


def _kopie(o, name, parent):
    c = o.copy(); c.name = name; c.parent = parent; [q.objects.link(c) for q in o.users_collection]; return c


def _tausch(o, stoffe):
    """Eigenes Netz mit anderen Leuchtstoffen für das zweite Ende."""
    o.data = o.data.copy(); o.data.name = o.name
    for i, m in enumerate(o.data.materials):
        if m.name in stoffe: o.data.materials[i] = stoffe[m.name]


def _enden(M, sch, ka, T, fst):
    """Beide Wagenenden: einmal gebaut, das zweite mit denselben Netzen um 180° gedreht; nur die Leuchten sind eigene Netze."""
    V, H = ZH.lichtstoffe(M, False), ZH.lichtstoffe(M, True); mbs = defaultdict(bau.MeshBuilder); KO.baue_kopf(mbs, M); sch.baue_kopf(mbs); KO.zughaken(mbs["kasten"], M); naehte([mbs[k] for k in ("kasten", "glas")]); kp, kb = KO.schraubenkupplung(M); K = [bau.empty(f"Kopf{i}", None, ka, size=.3) for i in (1, 2)]; K[1].rotation_euler = (0, 0, math.pi); teile = []
    for k, m in mbs.items():
        if not len(m): continue
        o = m.build(f"Kopf1_{NAMEN[k]}", None, K[0]); teile.append((k, o))
        if k == "zugziel": o["zugziel_zeilen"] = sch.zeilen
    k1 = kp.build("Kupplung1", None, K[0]); k1.location = KO.KUPPEL_DREH; b1 = kb.build("Kuppelbuegel1", None, k1); b1.location = (0, 0, KO.BUEGEL_Z); b1.rotation_euler = (0, KO.BUEGEL_RUHE, 0); w1 = []
    for n, m, p, a in KO.baue_wischer(M): m.localize(p); o = m.build(n + "1", None, K[0]); bau.set_frame(o, p); o["dreh_achse"] = [float(q) for q in a]; w1.append(o)
    k2 = _kopie(k1, "Kupplung2", K[1]); b2 = _kopie(b1, "Kuppelbuegel2", k2); T["kupplung"] = [(k1, b1), (k2, b2)]; T["wischer"] = w1 + [_kopie(o, o.name[:-1] + "2", K[1]) for o in w1]
    for k, o in teile:
        c = _kopie(o, o.name.replace("Kopf1", "Kopf2"), K[1])
        if k.startswith("licht"): _tausch(c, {M[q].name: H[q] for q in ("licht_spitze", "licht_schluss", "licht_fern")}); _tausch(o, {M[q].name: V[q] for q in ("licht_spitze", "licht_schluss", "licht_fern")})
    if fst:
        import fuehrerstand650 as FS
        for o in FS.baue_fuehrerstand(M, K[0], "Fuehrerstand1"): _kopie(o, o.name.replace("Fuehrerstand1", "Fuehrerstand2"), K[1])


def baue_zug(teile=ALLES):
    bau.NAHT = 4e-4; t0 = time.time(); M, L = MT.materialien(); root = bau.empty("VT650_agilis", size=1.0); T = defaultdict(list); sch = SL.Schilder(M, innen="innen" in teile); lz = MA.LAENGE
    root["titel"] = f"Regio-Shuttle RS1 VT 650.{MA.NUMMER} „{MA.TAUFNAME}“ agilis"; root["laenge"] = lz; root["radius_rad"] = [MA.R_RAD, MA.R_RAD]
    for k, v in sch.extras().items(): root[k] = v
    w = bau.empty("W1", parent=root, size=.5); w["nummer"] = f"650 {MA.NUMMER}"; ka = bau.empty("W1_Kasten", parent=w, size=.3); root["wagen"] = [dict(name="W1", nummer=f"650 {MA.NUMMER}", art="Triebwagen", mitte=0.0, drehzapfenabstand=round(2 * MA.DREHZAPFEN, 3), gedreht=False)]
    _enden(M, sch, ka, T, "fst" in teile); print(f"  Enden fertig nach {time.time() - t0:.1f} s", flush=True)
    mbs = defaultdict(bau.MeshBuilder); WA.baue_kasten(mbs, M); DA.baue_dach(mbs, M, sch); UF.baue_unterflur(mbs, M); sch.baue_kasten(mbs); naehte([mbs[k] for k in ("kasten", "glas", "dach")])
    for k, m in mbs.items():
        if not len(m): continue
        o = m.build(f"Kasten_{NAMEN.get(k, k)}", None, ka)
        if k == "zugziel": o["zugziel_zeilen"] = sch.zeilen
    T["tueren"] = [(o, tn, s) for o, _, tn, _, s in WA.baue_tueren(M, ka, None, sch)]; T["tritte"] = [(o, tn) for o, tn in WA.baue_tritte(M, ka)]
    if "innen" in teile:
        import innen650 as IN
        for o in IN.baue_innen(M, sch, ka): T["innentueren" if o.name.startswith("WC") else "fst_tueren"].append(o)
    dg = DG.baue_drehgestelle(M, w, None, sch); root["drehgestelle"] = [dict(name=o.name, art="Triebdrehgestell", x=round(float(o.location.x), 4), wagen=["W1"], achsstand=MA.RADSTAND, radius=MA.R_RAD) for o, _ in dg]
    for nm, s in (("Kupplung_vorn", 1), ("Kupplung_hinten", -1)): e = bau.empty(nm, parent=root, loc=(s * lz / 2, 0, MA.Z_KUPPLUNG if hasattr(MA, "Z_KUPPLUNG") else 1.050), size=.2); e.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    root["kupplung"] = {"vorn": [lz / 2, 1.050, 0.0], "hinten": [-lz / 2, 1.050, 0.0], "laenge_ueber_kupplung": lz, "art": "Schraubenkupplung mit Puffern"}
    print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = {k: q for k, q in MT.lichter_liste().items() if k in da}          # nur Lichter, die es im Zug gibt
    root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); print(f"  gebaut nach {time.time() - t0:.1f} s", flush=True); return root, T


# ======================================================================= Animationen
def animationen(T):
    sc = bpy.context.scene; sc.render.fps = FPS; f = lambda t: int(round(t * FPS)) + 1

    def weg(o, punkte, clips):
        p0 = tuple(o.location); act = _key(o, "location", [(f(t) if t else 1, tuple(p0[k] + d[k] for k in range(3))) for t, d in punkte], o.name + "_weg"); [_nla(o, c, act) for c in clips]; o.location = p0

    def drehen(o, winkel, clips, dauer):
        """Drehung in Schritten; winkel = Folge von (x, y, z)."""
        r0 = tuple(o.rotation_euler); n = len(winkel); act = _key(o, "rotation_euler", [(f(dauer * i / (n - 1)) if i else 1, w) for i, w in enumerate(winkel)], o.name + "_dreh"); [_nla(o, c, act) for c in clips]; o.rotation_euler = r0
    seite = lambda n: "links" if re.search(r"_L\d", n) else "rechts"
    for t, tn, s in T["tueren"]: a, b = np.array(t["oeffnen_aus"]), np.array(t["oeffnen_schieben"]); weg(t, [(0, (0, 0, 0)), (.5, a), (2.6, a + b)], (f"Tueren_{seite(tn)}_auf", tn + "_auf"))
    for t, tn in T["tritte"]: weg(t, [(0, (0, 0, 0)), (1.2, t["ausfahren"])], (f"Tritte_{seite(tn)}_aus", tn.replace("Tuer", "Tritt") + "_aus"))
    for g, clip in (("fst_tueren", "Fuehrerstandstueren_auf"), ("innentueren", "Innentueren_auf")):
        for t in T[g]: r = tuple(t.rotation_euler); drehen(t, [(r[0], r[1], r[2] + t["drehen_z"] * u) for u in (0, .5, 1)], (clip, t.name + "_auf"), 1.8 if g == "fst_tueren" else 2.4)
    for (k, b), clip in zip(T["kupplung"], ("Kupplung_vorn", "Kupplung_hinten")): e = [.5 - .5 * math.cos(math.pi * i / 6) for i in range(7)]; drehen(k, [(0, KUPPELN[0] * u, 0) for u in e], (clip,), 2.0); drehen(b, [(0, KO.BUEGEL_RUHE + (KUPPELN[1] - KO.BUEGEL_RUHE) * u, 0) for u in e], (clip,), 2.0)
    from mathutils import Quaternion, Vector
    zd, ye, ze = MA.WISCHER; p = KO.px(KO.KV, .004, zd)[0]; sp = KO.px(KO.KV, ye, ze, .001)[0] - p; hub = 2 * math.atan2(ye - .004, ze - zd)
    for o in T["wischer"]:          # einmal hin und zurück; das Blatt folgt der gewölbten Scheibe
        n = Vector(o["dreh_achse"]).normalized(); o.rotation_mode = "QUATERNION"; act = bpy.data.actions.new(o.name + "_wischen"); ad = o.animation_data or o.animation_data_create(); ad.action = act
        for k in range(25): u = k / 24; q = Quaternion(n, hub * (.5 - .5 * math.cos(2 * math.pi * u)) * VZ); v = q @ Vector(sp); g = np.array([float(FL.FORM.x_vorn(p[1] + v.y, p[2] + v.z)) - (p[0] + v.x), 0, 0]) @ np.array(n) + .001; a = v.cross(n).normalized(); o.rotation_quaternion = Quaternion(a, g / v.length) @ q; o.keyframe_insert("rotation_quaternion", frame=f(2.4 * u))
        _nla(o, "Wischer", act); o.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_start = 1; sc.frame_end = f(3.0); sc.frame_set(1)


VZ = 1.0          # Drehsinn des Wischers um die nach außen zeigende Achse


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne", default=""); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, T = baue_zug([t for t in ALLES if t not in a.ohne.split(",")]); bpy.context.scene["zug_laenge"] = MA.LAENGE; animationen(T); me = {o.data.name: o.data for o in bpy.data.objects if o.type == "MESH"}; dr = {k: sum(len(p.vertices) - 2 for p in m.polygons) for k, m in me.items()}
    print("Dreiecke:", sum(dr[o.data.name] for o in bpy.data.objects if o.type == "MESH"), " Zeichenaufrufe:", sum(len(o.data.materials) for o in bpy.data.objects if o.type == "MESH"), " Objekte:", len(bpy.data.objects), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
