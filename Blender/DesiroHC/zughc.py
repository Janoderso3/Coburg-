"""Zusammenbau, Animationen und Export der Baureihen 1462 (vierteilig) und 4462 (sechsteilig), Franken-Thüringen-Express.

    python zughc.py --typ 1462 --blend br1462.blend --glb roh.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  BR1462_fte / BR4462_fte              Zugmitte auf Schienenhöhe
    W1 ... W4 / W6                     Wagen (Ursprung Mitte zwischen den Drehzapfen; der letzte um 180° gedreht)
      Wk_Kasten                        Wagenkoordinaten; darunter alle Teile des Kastens:
        Wk_Huelle, Wk_Glas, Wk_Schilder, Wk_Innen, Wk_Sitze, Wk_Ausstattung ...   feste Teile
        Wk_Tuer<n>_<L|R>[_vorn|_hinten]   Türblätter (1 = vordere Tür des Wagens)
        Wk_WC_Tuer, Wk_Fst_Tuer        Innentüren
        Wk_Stromabnehmer_Grund > _Unterarm > _Oberarm > _Wippe
        Wk_Wischer_Arm1 (> _Blatt), Wk_Wischer_Arm2, Wk_EKontakt
        Wk_Licht_Spitze, Wk_Licht_Schluss, Wk_Licht_Fern, Wk_Zugziel, Wk_Anzeigen_innen
      Wk_DG1, Wk_DG2                   Drehgestelle (Ursprung Drehzapfen auf SO) mit _Radsatz1/2 (drehen um y)
    Uebergang1 ...                     Faltenbälge zwischen den Wagen
    Kupplung_vorn / Kupplung_hinten    Kuppelpunkte

Animationen: Tueren_links_auf, Tueren_rechts_auf (in Fahrtrichtung), jede Tür einzeln Wk_Tuer<n>_<L|R>_auf, Innentueren_auf und
einzeln, Stromabnehmer_heben und einzeln Wk_Stromabnehmer_heben, Wischer, Kupplung_vorn, Kupplung_hinten.
Extras am Wurzelknoten: siehe README."""
import argparse
import math
import os
import re
import sys
import time
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(os.path.dirname(HIER), "BR612"), os.path.join(os.path.dirname(HIER), "BR1440"), HIER): sys.path.insert(0, p)
import flaechenhc
import bau
import massehc as MA
import materialhc as MT
import wagenhc as WG
import kopfhc as KF
import dachhc as DA
import drehgestellhc as DG
import unterflurhc as UF
import schilderhc as SH
from zug import leeren, _nla, _key, exportiere

FPS = 24
ALLES = ("innen", "fst")
NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", kupplung="Kupplung", ekontakt="EKontakt")


def lichtstoffe(M, hinten):
    """Leuchten je Zugende als eigene Stoffe: vorn weiß, hinten rot; für die Gegenrichtung lassen sie sich umschalten."""
    E = dict(M)
    for k, n in ((("licht_spitze", "Licht_Spitze_hinten"), ("licht_fern", "Licht_Fernlicht_hinten")) if hinten else (("licht_schluss", "Licht_Schluss_vorn"),)):
        m = bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
        E[k] = m
    return E


def baue_zug(typ=1462, nr=31, teile=ALLES):
    t0 = time.time(); M, L = MT.materialien(); W = MA.wagen(typ, nr); n_w = len(W); root = bau.empty(f"BR{typ}_fte", size=1.0); T = {k: [] for k in ("tueren", "innentueren", "wischer", "ekontakt", "stromabnehmer", "wagen", "dg")}; sch = SH.Schilder(M, W); lz = MA.laenge(typ)
    root["titel"] = f"BR {typ} Franken-Thüringen-Express {W[-1].nummer} / {W[0].nummer}"; root["laenge"] = lz; root["lichter"] = MT.lichter_liste(); root["radius_rad"] = DG.R
    for k, v in sch.extras().items(): root[k] = v
    root["wagen"] = [dict(name=f"W{i + 1}", nummer=w.nummer, art="Endwagen" if w.art == "end" else "Doppelstock-Mittelwagen", mitte=round(w.mitte, 4), drehzapfenabstand=w.dz, gedreht=bool(w.gedreht)) for i, w in enumerate(W)]; root["drehgestelle_je_wagen"] = [[f"W{i + 1}_DG1", f"W{i + 1}_DG2"] for i in range(n_w)]; netze = {}
    if "innen" in teile: import innenhc as IN, innendosto as ID
    if "fst" in teile: import fuehrerstandhc as FS
    for i, w in enumerate(W):
        n = f"W{i + 1}"; we = bau.empty(n, parent=root, loc=(w.mitte, 0, 0), size=.5); we.rotation_euler = (0, 0, math.pi if w.gedreht else 0.0); we["nummer"] = w.nummer; we["drehzapfenabstand"] = w.dz; ka = bau.empty(n + "_Kasten", parent=we, size=.3); E = lichtstoffe(M, i > 0) if w.art == "end" else M
        mbs = {k: bau.MeshBuilder() for k in NAMEN}; WG.baue_kasten(mbs, w, E); DA.baue_dach(mbs, w, E); UF.baue_unterflur(mbs, w, E)
        if w.art == "end": KF.baue_kopf(mbs, E, w); KF.baue_kupplung(mbs["kupplung"], mbs["ekontakt"], E)
        for k, m in mbs.items():
            if not len(m): continue
            o = m.build(f"{n}_{NAMEN[k]}", None, ka)
            if k == "ekontakt": o["kuppeln_vor"] = [0.10, 0.0, 0.0]; T["ekontakt"].append(o)
        T["tueren"] += [(o, tn, w.gedreht) for o, _, tn in WG.baue_tueren(E, w, n, ka)]; sch.baue(w, n, ka)
        if w.art == "end":
            sa = DA.baue_stromabnehmer(E, n + "_Stromabnehmer", ka); DA.pose(sa, 0.0); T["stromabnehmer"].append((n, sa)); P = {}
            for nm, m, pv, ax in KF.baue_wischer(E):
                o = m.build(f"{n}_Wischer_{nm}", None, ka if nm != "Blatt" else P["Arm1"]); o.location = pv if nm != "Blatt" else tuple(np.array(pv) - np.array(P["Arm1"].location)); P[nm] = o; o["dreh_achse"] = [float(q) for q in ax]; T["wischer"].append((o, 1 if nm != "Blatt" else -1))
        if "innen" in teile: T["innentueren"] += (IN.endwagen if w.art == "end" else ID.mittelwagen)(w, E, n, ka, sch)
        if "fst" in teile and w.art == "end": FS.baue_fuehrerstand(w, E, n, ka)
        T["dg"] += DG.baue_drehgestelle(E, w, n, we, None, netze); T["wagen"].append(we); print(f"{n} {w.nummer} fertig nach {time.time() - t0:.1f} s", flush=True)
    balg = WG.uebergang(M).mesh("Uebergang")
    for i, (a, b) in enumerate(zip(W, W[1:])): ea = a.mitte + a.x0; o = bau.new_object(f"Uebergang{i + 1}", balg, None, root); o.location = (ea - MA.L_FUGE / 2, 0, 0)
    for nm, s in (("Kupplung_vorn", 1), ("Kupplung_hinten", -1)): e = bau.empty(nm, parent=root, loc=(s * lz / 2, 0, MA.Z_KUPPLUNG), size=.2); e.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
    root["kupplung"] = {"vorn": [lz / 2, MA.Z_KUPPLUNG, 0.0], "hinten": [-lz / 2, MA.Z_KUPPLUNG, 0.0], "laenge_ueber_kupplung": lz}
    print("Palette:", palettiere(), flush=True); root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = stoffgruppen(); return root, T


# ======================================================================= weniger Zeichenaufrufe: einfarbige Stoffe in eine Farbtafel
def zone(name):
    n = re.sub(r"^W\d_", "", name)
    if n.startswith(("Fuehrerstand", "Licht_Fuehrerstand")): return "Fuehrerstand"
    return "Fahrgastraum" if re.match(r"Innen|Sitze|Ausstattung|Anzeigen_innen|WC_Tuer|Fst_Tuer", n) else "Aussen"


def _einfarbig(m, z):
    """(Farbe, Rauheit, Metall) eines Stoffs, der sich zusammenlegen lässt, sonst None."""
    if m.name.startswith(("Licht_", "Innenlicht", "Tuer Innenseite", "Fuehrerstand Wand")) or not m.use_nodes: return None
    b = m.node_tree.nodes.get("Principled BSDF")
    if b is None or any(q.is_linked for q in b.inputs) or b.inputs["Alpha"].default_value < .999 or b.inputs["Emission Strength"].default_value > 0: return None
    if z == "Aussen" and b.inputs["Coat Weight"].default_value > (.05 if m.name.startswith("Lack") else .41): return None
    return tuple(round(float(q), 4) for q in b.inputs["Base Color"].default_value[:3]) + (round(float(b.inputs["Roughness"].default_value), 3), round(float(b.inputs["Metallic"].default_value), 3))


def palettiere(sp=16, px=8):
    """Je Bereich (außen, Fahrgastraum, Führerstand) eine Farbtafel mit Rauheit/Metall; Flächen bekommen die UV-Mitte ihres Feldes."""
    netze = {}; stat = {}
    for o in bpy.data.objects:
        if o.type == "MESH": netze.setdefault(o.data.name, (o.data, zone(o.name)))
    T = {}
    for me, z in netze.values():
        for m in me.materials:
            q = _einfarbig(m, z)
            if q: T.setdefault(z, {}).setdefault(q, len(T[z]))
    S = {}
    for z, tab in T.items():
        ze = max(1, math.ceil(len(tab) / sp)); ze = 2 ** math.ceil(math.log2(ze)); A = np.zeros((ze * px, sp * px, 4)); A[..., 3] = 1; O = A.copy(); O[..., 0] = 1
        for q, k in tab.items(): c = np.array(q[:3]); c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055); i, j = divmod(k, sp); s = (slice(i * px, i * px + px), slice(j * px, j * px + px)); A[s][..., :3] = c; O[s][..., 1] = q[3]; O[s][..., 2] = q[4]
        S[z] = (_palettenstoff("Palette " + z, A, O), {q: ((k % sp + .5) / sp, (k // sp + .5) / ze) for q, k in tab.items()}); stat[z] = len(tab)
    for me, z in netze.values():
        if z not in S: continue
        mats = list(me.materials); q = [_einfarbig(m, z) for m in mats]
        if not any(q): continue
        n = len(me.polygons); mi = np.zeros(n, int); me.polygons.foreach_get("material_index", mi); ls, lt = np.zeros(n, int), np.zeros(n, int); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); uvl = me.uv_layers.active or me.uv_layers.new(name="UVMap"); uv = np.zeros(2 * len(me.loops)); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); fl = np.repeat(np.arange(n), lt); order = np.argsort(np.concatenate([np.arange(a, a + b) for a, b in zip(ls, lt)])) if n else np.zeros(0, int); fl = fl[order]
        neu, ziel = [], {}
        for k, (m, e) in enumerate(zip(mats, q)):
            if not (mi == k).any(): continue
            mm = S[z][0] if e else m
            if mm not in neu: neu.append(mm)
            ziel[k] = neu.index(mm)
            if e: uv[mi[fl] == k] = S[z][1][e]
        me.materials.clear(); [me.materials.append(m) for m in neu]; me.polygons.foreach_set("material_index", np.array([ziel[k] for k in mi], int)); uvl.data.foreach_set("uv", uv.ravel()); me.update()
    return stat


def _palettenstoff(name, A, O):
    def bild(n, D, farbe):
        h, w = D.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=False, is_data=not farbe); im.pixels.foreach_set(D.astype(np.float32).ravel()); im.update(); im.pack(); return im
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; a = nt.nodes.new("ShaderNodeTexImage"); a.image = bild(name + " Farbe", A, True); a.interpolation = "Closest"; o = nt.nodes.new("ShaderNodeTexImage"); o.image = bild(name + " Rauheit", O, False); o.interpolation = "Closest"; o.image.colorspace_settings.name = "Non-Color"; s = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"]); nt.links.new(o.outputs["Color"], s.inputs["Color"]); nt.links.new(s.outputs["Green"], b.inputs["Roughness"]); nt.links.new(s.outputs["Blue"], b.inputs["Metallic"]); return m


def stoffgruppen():
    """Materialien, die nur im Fahrgastraum oder nur im Führerstand vorkommen (zum Aufhellen bei Nacht)."""
    G = {"Aussen": set(), "Fahrgastraum": set(), "Fuehrerstand": set()}
    for o in bpy.data.objects:
        if o.type == "MESH": G[zone(o.name)] |= {m.name for m in o.data.materials}
    ok = lambda s: sorted(n for n in s if not n.startswith(("Licht_", "Innenlicht", "Glas")))
    return ok((G["Fahrgastraum"] | {n for n in G["Aussen"] if n.startswith("Tuer Innenseite")}) - (G["Aussen"] - {n for n in G["Aussen"] if n.startswith("Tuer Innenseite")}) - G["Fuehrerstand"] - {"Fuehrerstand Wand"}), ok((G["Fuehrerstand"] | {"Fuehrerstand Wand"}) - G["Aussen"])


# ======================================================================= Animationen
def animationen(T):
    sc = bpy.context.scene; sc.render.fps = FPS; f = lambda t: int(round(t * FPS)) + 1
    for t, tn, gedreht in T["tueren"]:
        p0 = tuple(t.location); a, s = t["oeffnen_aus"], t["oeffnen_schieben"]; p1 = tuple(p0[k] + a[k] for k in range(3)); p2 = tuple(p1[k] + s[k] for k in range(3)); links = tn.endswith("_L") != bool(gedreht); d = 2.4 if abs(s[0]) < 1 else 3.2
        act = _key(t, "location", [(1, p0), (f(.5), p1), (f(d), p2)], t.name + "_auf"); _nla(t, "Tueren_links_auf" if links else "Tueren_rechts_auf", act); _nla(t, tn + "_auf", act); t.location = p0
    for t in T["innentueren"]:
        if "oeffnen_drehen" in t: r0 = tuple(t.rotation_euler); act = _key(t, "rotation_euler", [(1, r0), (f(1.6), (r0[0], r0[1], r0[2] + math.radians(t["oeffnen_drehen"])))], t.name + "_auf")
        else: p0 = tuple(t.location); act = _key(t, "location", [(1, p0), (f(1.6), tuple(p0[k] + t["oeffnen_schieben"][k] for k in range(3)))], t.name + "_auf")
        _nla(t, "Innentueren_auf", act); _nla(t, t.name + "_auf", act)
        if "oeffnen_drehen" in t: t.rotation_euler = r0
        else: t.location = p0
    for n, sa in T["stromabnehmer"]:
        teile = [sa[k] for k in ("unter", "ober", "wippe")]; werte = {o.name: [] for o in teile}
        for k in range(17):
            u = k / 16; DA.pose(sa, .5 - .5 * math.cos(math.pi * u)); [werte[o.name].append((f(4.0 * u), tuple(o.rotation_euler))) for o in teile]
        for o in teile: act = _key(o, "rotation_euler", werte[o.name], f"Heben_{o.name}"); _nla(o, "Stromabnehmer_heben", act); _nla(o, f"{n}_Stromabnehmer_heben", act)
        DA.pose(sa, 0.0)
    for e, clip in zip(T["ekontakt"], ("Kupplung_vorn", "Kupplung_hinten")): p0 = tuple(e.location); d = e["kuppeln_vor"]; act = _key(e, "location", [(1, p0), (f(1.5), tuple(p0[k] + d[k] for k in range(3)))], f"{clip}_{e.name}"); _nla(e, clip, act); e.location = p0
    from mathutils import Quaternion
    for o, vz in T["wischer"]:          # einmal hin und zurück; das Blatt bleibt senkrecht (Parallelogramm)
        o.rotation_mode = "QUATERNION"; act = bpy.data.actions.new("Wischer_" + o.name); ad = o.animation_data or o.animation_data_create(); ad.action = act
        for k in range(17): u = k / 16; o.rotation_quaternion = Quaternion(list(o["dreh_achse"]), vz * math.radians(KF.WISCH_WINKEL) * (.5 - .5 * math.cos(2 * math.pi * u))); o.keyframe_insert("rotation_quaternion", frame=f(2.2 * u))
        _nla(o, "Wischer", act); o.rotation_quaternion = (1, 0, 0, 0)
    sc.frame_start = 1; sc.frame_end = f(4.0); sc.frame_set(1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--typ", type=int, default=1462); ap.add_argument("--nr", type=int); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne", default=""); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, T = baue_zug(a.typ, a.nr or (31 if a.typ == 1462 else 3), [t for t in ALLES if t not in a.ohne.split(",")]); bpy.context.scene["zug_laenge"] = MA.laenge(a.typ); animationen(T); me = {o.data.name: o.data for o in bpy.data.objects if o.type == "MESH"}; dr = {k: sum(len(p.vertices) - 2 for p in m.polygons) for k, m in me.items()}
    print("Dreiecke:", sum(dr[o.data.name] for o in bpy.data.objects if o.type == "MESH"), " Zeichenaufrufe:", sum(len(o.data.materials) for o in bpy.data.objects if o.type == "MESH"), " Objekte:", len(bpy.data.objects), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
