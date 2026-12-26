"""Zusammenbau, Animationen und Export des Talent 2, Baureihe 442, vierteilig, Franken-Thüringen-Express (442 770 / 442 270).

    python zug442.py --blend br442.blend --glb roh.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  BR442_ftx                            Zugmitte auf Schienenhöhe
    W1 ... W4                          Wagen (Ursprung mitten zwischen den Drehpunkten; W4 um 180° gedreht)
      Wk_Kasten                        Wagenkoordinaten; darunter alle Teile des Kastens:
        Wk_Huelle, Wk_Glas, Wk_Schilder, Wk_Innen, Wk_Sitze, Wk_Ausstattung ...   feste Teile
        Wk_Tuer_<L|R>_<vorn|hinten>    Türblätter, Wk_Tritt_<L|R> ausfahrbare Trittstufen
        W1/W4_Fuehrerstandstuer_<L|R>  Außentüren des Führerstands, Wk_..._Tuer Innentüren
        W1_Stromabnehmer_Grund > _Unterarm > _Oberarm > _Wippe, _Koppel
        Wk_Wischer_Arm1 (> _Blatt), Wk_Wischer_Arm2, Wk_EKontakt
        Wk_Licht_Spitze, Wk_Licht_Schluss, Wk_Licht_Fern, Wk_Zugziel, Wk_Anzeigen_innen
      W1_DG, W4_DG                     Triebdrehgestelle unter den Endwagen mit _Radsatz1/2 (drehen um y)
    Jakobsdrehgestell1 ... 3           gemeinsame Drehgestelle unter den Übergängen mit _Radsatz1/2
    Uebergang1 ... 3                   Faltenbälge mit Dachleitungen
    Kupplung_vorn / Kupplung_hinten    Kuppelpunkte

Animationen: Tueren_links_auf, Tueren_rechts_auf (in Fahrtrichtung), jede Tür einzeln Wk_Tuer_<L|R>_auf, Tritte_links_aus,
Tritte_rechts_aus, Fuehrerstandstueren_auf und einzeln, Innentueren_auf und einzeln, Stromabnehmer_heben, Wischer,
Kupplung_vorn, Kupplung_hinten. Extras am Wurzelknoten: siehe README."""
import argparse
import math
import os
import re
import sys
import time
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(os.path.dirname(HIER), n) for n in ("DesiroHC", "BR612", "BR1440")): sys.path.insert(0, p)
sys.path.insert(0, HIER)
import flaechen442
import bau
import masse442 as MA
import material442 as MT
import wagen442 as WA
import kopf442 as KF
import dach442 as DA
import drehgestell442 as DG
import unterflur442 as UF
import schilder442 as SH
import zughc as ZH
from naht import naehte
from zug import leeren, _nla, _key, exportiere

FPS = 24
ALLES = ("innen", "fst")
NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", kupplung="Kupplung", ekontakt="EKontakt")


def zone(name):
    n = re.sub(r"^W\d_", "", name)
    if re.match(r"Fuehrerstand$|Licht_Fuehrerstand", n): return "Fuehrerstand"
    return "Fahrgastraum" if re.match(r"Innen|Sitze|Ausstattung|Anzeigen_innen|WC_Tuer|Fst_Tuer|Glastuer", n) else "Aussen"


ZH.zone = zone          # Farbtafeln und Stoffgruppen des Desiro HC mit den Bereichen dieses Zuges


def kopf_kopie(vorlage, mbs, tausch):
    """Kopfnetz in den zweiten Endwagen übernehmen; tausch = {Stoff vorn: Stoff hinten} für die Leuchten."""
    for k, m in vorlage.items():
        if not len(m): continue
        alt = m.mats; m.mats = [tausch.get(q.name, q) for q in alt]; mbs[k].extend(m, np.eye(4)); m.mats = alt


def baue_zug(nr=270, teile=ALLES):
    bau.NAHT = 4e-4; t0 = time.time(); M, L = MT.materialien(); W = MA.wagen(nr); root = bau.empty("BR442_ftx", size=1.0); T = {k: [] for k in ("tueren", "tritte", "fst_tueren", "innentueren", "wischer", "ekontakt", "stromabnehmer")}; sch = SH.Schilder(M, W, innen="innen" in teile); lz = MA.LAENGE
    root["titel"] = f"BR 442 Franken-Thüringen-Express {W[-1].nummer} / {W[0].nummer}"; root["laenge"] = lz; root["lichter"] = MT.lichter_liste(); root["radius_rad"] = [MA.R_RAD_T, MA.R_RAD_J]
    for k, v in sch.extras().items(): root[k] = v
    root["wagen"] = [dict(name=w.name, nummer=w.nummer, art="Endwagen" if w.end else "Mittelwagen", mitte=round(w.mitte, 4), drehzapfenabstand=round(MA.DZ_EW if w.end else MA.DZ_MW, 4), gedreht=bool(w.gedreht)) for w in W]; vorlage = None; wo = {}
    if "innen" in teile: import innen442 as IN
    if "fst" in teile: import fuehrerstand442 as FS
    for i, w in enumerate(W):
        n = w.name; we = bau.empty(n, parent=root, loc=(w.mitte, 0, 0), size=.5); we.rotation_euler = (0, 0, math.pi if w.gedreht else 0.0); we["nummer"] = w.nummer; wo[n] = we; ka = bau.empty(n + "_Kasten", parent=we, size=.3); E = ZH.lichtstoffe(M, i > 0) if w.end else M; mbs = {k: bau.MeshBuilder() for k in NAMEN}
        if w.end:
            if vorlage is None: vorlage = {k: bau.MeshBuilder() for k in NAMEN}; KF.baue_kopf(vorlage, M, w); KF.baue_kupplung(vorlage["kupplung"], vorlage["ekontakt"], M)
            kopf_kopie(vorlage, mbs, {M[k].name: E[k] for k in ("licht_spitze", "licht_schluss", "licht_fern")})
        WA.baue_kasten(mbs, w, E); DA.baue_dach(mbs, w, E); UF.baue_unterflur(mbs, w, E); naehte([mbs[k] for k in ("kasten", "glas") if len(mbs[k])])          # Haarrisse zwischen Blech und Glas
        for k, m in mbs.items():
            if not len(m): continue
            o = m.build(f"{n}_{NAMEN[k]}", None, ka)
            if k == "ekontakt": o["kuppeln_vor"] = [0.10, 0.0, 0.0]; T["ekontakt"].append(o)
        T["tueren"] += [(o, tn, w.gedreht) for o, _, tn in WA.baue_tueren(E, w, n, ka, sch=sch)]; T["tritte"] += [(o, w.gedreht) for o in WA.baue_tritte(E, w, n, ka)]; sch.baue(w, n, ka)
        if w.end:
            T["fst_tueren"] += [o for o, _, _ in WA.baue_fst_tueren(E, w, n, ka)]; P = {}
            for nm, m, pv, ax in KF.baue_wischer(E):
                o = m.build(f"{n}_Wischer_{nm}", None, ka if nm != "Blatt" else P["Arm1"]); o.location = pv if nm != "Blatt" else tuple(np.array(pv) - np.array(P["Arm1"].location)); P[nm] = o; o["dreh_achse"] = [float(q) for q in ax]; T["wischer"].append((o, 1 if nm != "Blatt" else -1))
        if w.erste: sa = DA.baue_stromabnehmer(E, n + "_Stromabnehmer", ka); DA.pose(sa, 0.0); T["stromabnehmer"].append((n, sa))
        if "innen" in teile: T["innentueren"] += IN.baue_innen(w, E, n, ka, sch)
        if "fst" in teile and w.end: FS.baue_fuehrerstand(w, E, n, ka)
        print(f"{n} {w.nummer} fertig nach {time.time() - t0:.1f} s", flush=True)
    for i, x in enumerate(MA.JAKOBS): m = WA.uebergang(M); DA.dachleitung(m, M, "spirale" if i == 1 else "bogen"); m.build(f"Uebergang{i + 1}", None, root).location = (x, 0, 0)
    dg = DG.baue_drehgestelle(M, {n: wo[n] for n in ("W1", "W4")}, root, sch=sch); root["drehgestelle"] = [dict(name=o.name, art=o["art"], x=round(float(q), 4), wagen=g, achsstand=round(o["achsstand"], 3), radius=r[0]["radius"]) for (o, r), q, g in zip(dg, [W[0].mitte + MA.DZ_EW / 2, W[3].mitte - MA.DZ_EW / 2] + MA.JAKOBS, [["W1"], ["W4"], ["W1", "W2"], ["W2", "W3"], ["W3", "W4"]])]
    for nm, s in (("Kupplung_vorn", 1), ("Kupplung_hinten", -1)): e = bau.empty(nm, parent=root, loc=(s * lz / 2, 0, MA.Z_KUPPLUNG), size=.2); e.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    root["kupplung"] = {"vorn": [lz / 2, MA.Z_KUPPLUNG, 0.0], "hinten": [-lz / 2, MA.Z_KUPPLUNG, 0.0], "laenge_ueber_kupplung": lz}
    print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = {k: q for k, q in MT.lichter_liste().items() if k in da}          # nur Lichter, die es im Zug gibt
    root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); return root, T


# ======================================================================= Animationen
def animationen(T):
    sc = bpy.context.scene; sc.render.fps = FPS; f = lambda t: int(round(t * FPS)) + 1

    def weg(o, punkte, clips):
        """Verschiebung in Schritten [(Zeit, Versatz)] auf mehrere Clips legen."""
        p0 = tuple(o.location); act = _key(o, "location", [(f(t) if t else 1, tuple(p0[k] + d[k] for k in range(3))) for t, d in punkte], o.name + "_auf"); [_nla(o, c, act) for c in clips]; o.location = p0
    seite = lambda n, gedreht: "links" if ("_L" in n) != bool(gedreht) else "rechts"
    for t, tn, g in T["tueren"]: a, s = np.array(t["oeffnen_aus"]), np.array(t["oeffnen_schieben"]); weg(t, [(0, (0, 0, 0)), (.5, a), (2.6, a + s)], (f"Tueren_{seite(tn, g)}_auf", tn + "_auf"))
    for t, g in T["tritte"]: weg(t, [(0, (0, 0, 0)), (1.2, t["ausfahren"])], (f"Tritte_{seite(t.name, g)}_aus",))
    for t in T["fst_tueren"] + T["innentueren"]:
        clips = ("Fuehrerstandstueren_auf" if t in T["fst_tueren"] else "Innentueren_auf", t.name + "_auf")
        if "drehen_z" in t: r0 = tuple(t.rotation_euler); act = _key(t, "rotation_euler", [(1, r0), (f(1.6), (r0[0], r0[1], r0[2] + t["drehen_z"]))], t.name + "_auf"); [_nla(t, c, act) for c in clips]; t.rotation_euler = r0
        else: weg(t, [(0, (0, 0, 0)), (1.6, t["oeffnen_schieben"])], clips)
    for n, sa in T["stromabnehmer"]:
        teile = [sa[k] for k in ("unter", "ober", "wippe", "koppel")]; werte = {o.name: [] for o in teile}
        for k in range(17): u = k / 16; DA.pose(sa, .5 - .5 * math.cos(math.pi * u)); [werte[o.name].append((f(4.0 * u), tuple(o.rotation_euler))) for o in teile]
        for o in teile: act = _key(o, "rotation_euler", werte[o.name], f"Heben_{o.name}"); _nla(o, "Stromabnehmer_heben", act)
        DA.pose(sa, 0.0)
    for e, clip in zip(T["ekontakt"], ("Kupplung_vorn", "Kupplung_hinten")): weg(e, [(0, (0, 0, 0)), (1.5, e["kuppeln_vor"])], (clip,))
    from mathutils import Quaternion
    for o, vz in T["wischer"]:          # einmal hin und zurück; das Blatt bleibt senkrecht (Parallelogramm)
        o.rotation_mode = "QUATERNION"; act = bpy.data.actions.new("Wischer_" + o.name); ad = o.animation_data or o.animation_data_create(); ad.action = act
        for k in range(17): u = k / 16; o.rotation_quaternion = Quaternion(list(o["dreh_achse"]), vz * math.radians(KF.WISCH_WINKEL) * (.5 - .5 * math.cos(2 * math.pi * u))); o.keyframe_insert("rotation_quaternion", frame=f(2.2 * u))
        _nla(o, "Wischer", act); o.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_start = 1; sc.frame_end = f(4.0); sc.frame_set(1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nr", type=int, default=270); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne", default=""); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, T = baue_zug(a.nr, [t for t in ALLES if t not in a.ohne.split(",")]); bpy.context.scene["zug_laenge"] = MA.LAENGE; animationen(T); me = {o.data.name: o.data for o in bpy.data.objects if o.type == "MESH"}; dr = {k: sum(len(p.vertices) - 2 for p in m.polygons) for k, m in me.items()}
    print("Dreiecke:", sum(dr[o.data.name] for o in bpy.data.objects if o.type == "MESH"), " Zeichenaufrufe:", sum(len(o.data.materials) for o in bpy.data.objects if o.type == "MESH"), " Objekte:", len(bpy.data.objects), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
