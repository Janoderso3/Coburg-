"""Zusammenbau, Animationen und Export des ICE T, Baureihe 411, siebenteilig (Tz 1176 „Coburg“, 411 076 / 411 576).

    python zug411.py --blend br411.blend --glb roh.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  BR411_ice_t                          Zugmitte auf Schienenhöhe
    W1 ... W7                          Wagen (Ursprung mitten zwischen den Drehzapfen; W7 um 180° gedreht)
      Wk_Neigung                       Drehpunkt der Neigetechnik (1,55 m über Schiene, dreht um x, bis ±8°)
        Wk_Kasten                      Wagenkoordinaten; darunter alle Teile des Kastens:
          Wk_Huelle, Wk_Glas, Wk_Schilder, Wk_Zugziel, Wk_Licht_...   feste Teile
          Wk_Tuer_<L|R>[_vorn|_hinten] Türblätter, Wk_Tritt_... Klapptritte
          Wk_Balg_vorn/_hinten         halber Faltenbalg des Wagenendes
          Wk_innen_...                 Fahrgastraum: Raum, Ausstattung, Sitze, Licht, Glas, Schilder, Reservierung, Laufschrift, Türen, WC
          W1/W7_Fst_...                Führerstand mit Hebeln (extras.bedienung), Glastür
          W1/W7_Klappe_<L|R>, _Kupplung (> _EKontakt), _Wischer_...
          W1/W7_Stromabnehmer_Schlitten > _Grund > _Unterarm > _Oberarm > _Wippe, _Koppel; der Schlitten dreht beim Neigen zurück
          W1/W7_Klimaschutz            grüner Stecker mit Schriftzug; W1/W7_Streifen_Luecke = Streifenstück der roten Ausführung (Größe 0)
      Wk_Drehgestell_vorn/_hinten      mit _Radsatz1/2 (drehen um y); neigen sich nicht
    Kupplung_vorn / Kupplung_hinten    Kuppelpunkte

Animationen: Tueren_links_auf, Tueren_rechts_auf (in Fahrtrichtung, mit Klapptritten), jede Tür einzeln Wk_Tuer_..._auf, Innentueren_auf und
jede Innentür einzeln, Neigen_links, Neigen_rechts, Stromabnehmer1_heben (W1), Stromabnehmer2_heben (W7), Wischer_vorn, Wischer_hinten,
Kupplung_vorn, Kupplung_hinten (Bugklappen öffnen, Kupplung fährt aus). Extras am Wurzelknoten: siehe README."""
import argparse
import math
import os
import re
import sys
import time
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import flaechen411 as FL          # setzt die Suchpfade der übrigen Baukästen
import bau
import masse411 as MA
import material411 as MT
import wagen411 as WG
import kopf411 as KF
import dach411 as DA
import drehgestell411 as DG
import unterflur411 as UF
import schilder411 as SH
import zughc as ZH
from naht import naehte
from zug import leeren, _nla, _key, exportiere

FPS, PI = 24, math.pi
ALLES = ("innen", "fst")
NAMEN = dict(kasten="Huelle", glas="Glas", licht_spitze="Licht_Spitze", licht_schluss="Licht_Schluss", licht_fern="Licht_Fern", licht_taster="Licht_Tuertaster", licht_tuersignal="Licht_Tuersignal")
Z_NEIGE, GRAD = DA.ZR_NEIG, 8.0


def zone(name):
    n = re.sub(r"^W\d_", "", name); return "Fuehrerstand" if n.startswith("Fst_") else "Fahrgastraum" if n.startswith("innen_") else "Aussen"


ZH.zone = zone          # Farbtafeln und Stoffgruppen mit den Bereichen dieses Zuges


ANLEITUNG = [          # steht als extras.anleitung in der GLB, damit auch ein anderes Programm (oder eine andere KI) sie benutzen kann
    "Meter, y oben, Fahrtrichtung +x, Ursprung in Zugmitte auf Schienenoberkante.",
    "Fahren: jedes Drehgestell aus extras.drehgestelle steht mit seinem Mittelpunkt auf dem Gleis, jeder Wagen folgt seinen zwei Drehgestellen; Knoten ..._Radsatz1/2 drehen um ihre z-Achse um Weg / radius (beim Wagen W7 mit umgekehrtem Vorzeichen, er steht um 180 Grad gedreht).",
    "Neigetechnik: Knoten aus extras.neigung.knoten um die x-Achse drehen, Winkel = Vorzeichen mal Neigung (höchstens 8 Grad); die Schlitten aus extras.neigung.gegen drehen um denselben Winkel zurück, damit der Stromabnehmer gerade steht. Oder die Animationen Neigen_links und Neigen_rechts anteilig benutzen.",
    "Animationen: *_auf öffnet, rückwärts abgespielt schließt; Stromabnehmer1_heben (W1) und Stromabnehmer2_heben (W7); im Betrieb ist einer gehoben. Wischer_vorn und Wischer_hinten in Schleife spielen.",
    "Lichter: Material mit dem Namen aus extras.lichter; an = Emission farbe mal staerke, aus = Emission 0. Vorn: Licht_Spitze an, Licht_Schluss_vorn aus; hinten: Licht_Schluss an, Licht_Spitze_hinten aus; andere Fahrtrichtung umgekehrt.",
    "Zugziele: Texturversatz v = Zeile / Anzahl (extras.zugziele) für die Materialien Zugziel und Laufschrift, Textur wiederholt sich.",
    "Streifen grün oder rot: extras.ausfuehrung nennt je Ausführung die Farbe des Materials Streifen_Kopf (linear) und die Knoten, die sichtbar (Größe 1) oder unsichtbar (Größe 0) sind.",
    "Führerstand: Knoten mit extras.bedienung drehen um die genannte Achse, Winkel im Bogenmaß von ... bis; beim Zeiger gehört skala_wert zu skala_winkel.",
]


def kopie(vorlage, mbs, tausch):
    """Kopfnetz in den zweiten Endwagen übernehmen; tausch = {Stoff vorn: Stoff hinten} für die Leuchten."""
    for k, m in vorlage.items():
        if not len(m): continue
        alt = m.mats; m.mats = [tausch.get(q.name, q) for q in alt]; mbs[k].extend(m, np.eye(4)); m.mats = alt


class Kopfteile:
    """Bewegliche Teile des Kopfes und Führerstand: Netze werden einmal gebaut und von beiden Endwagen benutzt."""

    def __init__(self, M, fst):
        self.d = {}; X = np.array([KF.XN, 0, 0]); k, e = bau.MeshBuilder(), bau.MeshBuilder(); KF.baue_kupplung(k, e, M); self.d["Kupplung"], self.d["EKontakt"] = k.mesh("Kupplung"), e.mesh("EKontakt")
        for s, n in ((1, "L"), (-1, "R")): q = KF.klappenhaelfte(M, s); q.localize(X); self.d["Klappe_" + n] = q.mesh("Klappe_" + n)
        self.wischer = [(n, m.mesh("Wischer_" + n), np.asarray(p, float)) for n, m, p, _ in KF.baue_wischer(M)]; self.F = None
        if fst:
            import fuehrerstand411 as FS
            F = FS.baue(M); self.F = dict(raum=[(n, F[k].mesh("Fst_" + n)) for k, n in (("raum", "Raum"), ("licht", "Licht"), ("glas", "Glas"))], teile=[(n, m.mesh("Fst_" + n), L, d) for n, m, L, d in F["teile"]], tuer=[m.mesh("Fst_" + n) for m, n in zip(F["tuer"][:2], ("Glastuer", "Glastuer_Glas"))], ort=F["tuer"][2])

    def stelle(self, n, ka, T):
        from mathutils import Matrix
        neu = lambda name, me, p=ka: bau.new_object(f"{n}_{name}", me, None, p); t = dict(name=n)
        for s, k in ((1, "L"), (-1, "R")): o = neu("Klappe_" + k, self.d["Klappe_" + k]); o.location = (KF.XN, 0, 0); t["Klappe_" + k] = (o, s)
        o = neu("Kupplung", self.d["Kupplung"]); o.location = (-KF.EINFAHREN, 0, 0); t["Kupplung"] = o; t["EKontakt"] = neu("EKontakt", self.d["EKontakt"], o); T["kupplung"].append(t); w = []
        for nm, me, p in self.wischer: o = neu("Wischer_" + nm, me); o.location = tuple(p); w.append((nm, o, p))
        T["wischer"].append((n, w))
        if not self.F: return
        [neu("Fst_" + k, me) for k, me in self.F["raum"]]; a, b = (neu("Fst_" + k, me) for k, me in zip(("Glastuer", "Glastuer_Glas"), self.F["tuer"])); a.location = tuple(self.F["ort"]); b.parent = a; a["oeffnen_drehen"] = -math.radians(86); T["innentueren"].append(a)
        for nm, me, (p, R), d in self.F["teile"]:          # Hebel und Zeiger: Anker mit der Achslage, darunter das Teil mit Drehung um die eigene Achse
            L = np.eye(4); L[:3, :3], L[:3, 3] = R, p; h = bau.empty(f"{n}_Fst_{nm}_Lage", None, ka, size=.02); h.matrix_local = Matrix(L.tolist()); o = neu("Fst_" + nm, me, h); x = d["achse"] == "x"; o.rotation_euler = (d["stand"], 0, 0) if x else (0, 0, d["stand"]); e = {k: v for k, v in d.items() if k not in ("skala", "stufen")}; e["achse"] = "x" if x else "y"
            for k in ("skala", "stufen"):
                if k in d: e[k + "_wert"], e[k + "_winkel"] = [float(v) for v, _ in d[k]], [float(v) for _, v in d[k]]
            o["bedienung"] = e


def baue_zug(teile=ALLES, nur=None):
    bau.NAHT = 4e-4; t0 = time.time(); M, L = MT.materialien(); W = MA.wagen(); root = bau.empty("BR411_ice_t", size=1.0); T = {k: [] for k in ("tueren", "innentueren", "wischer", "kupplung", "stromabnehmer", "neigen", "gegen")}; sch = SH.Schilder(M, W); lz = MA.LAENGE; dgs = []; vorlage = None
    root["titel"] = "ICE T, Baureihe 411, Triebzug 1176 „Coburg“"; root["anleitung"] = ANLEITUNG; root["laenge"] = lz; root["radius_rad"] = MA.R_RAD; root["neigung"] = dict(grad=GRAD, drehpunkt_hoehe=Z_NEIGE, knoten=[f"{w.name}_Neigung" for w in W], vorzeichen=[-1 if w.gedreht else 1 for w in W], gegen=["W1_Stromabnehmer_Schlitten", "W7_Stromabnehmer_Schlitten"])
    for k, v in sch.extras().items(): root[k] = v
    kt = Kopfteile(M, "fst" in teile); balg = WG.balg(M).mesh("Balg")
    if "innen" in teile: import innen411 as IN; sch.innenstoffe(IN.alle_paare()); lager, geteilt = IN.Lager(M), IN.Geteilt(M, sch)
    for i, w in enumerate(W):
        if nur and w.name not in nur: continue
        n = w.name; we = bau.empty(n, parent=root, loc=(w.mitte, 0, 0), size=.5); we.rotation_euler = (0, 0, PI if w.gedreht else 0.0); we["nummer"] = w.nummer if hasattr(w, "nummer") else w.reihe; ng = bau.empty(n + "_Neigung", parent=we, loc=(0, 0, Z_NEIGE), size=.4); ka = bau.empty(n + "_Kasten", parent=ng, loc=(0, 0, -Z_NEIGE), size=.3); T["neigen"].append((ng, -1 if w.gedreht else 1)); E = ZH.lichtstoffe(M, i > 0) if w.end else M; mbs = {k: bau.MeshBuilder() for k in NAMEN}
        if w.end:
            if vorlage is None: vorlage = {k: bau.MeshBuilder() for k in NAMEN}; KF.baue_kopf(vorlage, M); KF.wischerbock(vorlage["kasten"], M)
            kopie(vorlage, mbs, {M[k].name: E[k] for k in ("licht_spitze", "licht_schluss", "licht_fern")})
        WG.baue_kasten(mbs, w, E); sa = DA.baue(mbs["kasten"], w, E, None, ka); UF.baue(mbs["kasten"], w, E); naehte([mbs["kasten"], mbs["glas"]]); [m.build(f"{n}_{NAMEN[k]}", None, ka) for k, m in mbs.items() if len(m)]
        if sa: T["stromabnehmer"].append((n, sa)); T["gegen"].append((sa["schlitten"], -1 if w.gedreht else 1))
        T["tueren"] += [(d, tr, tn, w.gedreht) for d, tr, tn in WG.baue_tueren(E, w, n, ka)]; sch.baue(w, n, ka)
        for x, s in ((w.x0, -1),) + (() if w.end else ((w.x1, 1),)): o = bau.new_object(f"{n}_Balg_{'vorn' if s > 0 else 'hinten'}", balg, None, ka); o.location = (x, 0, 0); o.rotation_euler = (0, 0, 0 if s > 0 else PI)
        if w.end: kt.stelle(n, ka, T)
        if "innen" in teile: T["innentueren"] += [o for o, _, _ in IN.stelle(IN.baue_innen(w, M, sch, lager), M, sch, n + "_innen", ka, None, geteilt)]
        for o, rs in DG.stelle(w, M, we): dgs.append(dict(name=o.name, art=o["art"], x=round(w.mitte + o.location.x * (-1 if w.gedreht else 1), 4), wagen=[n], achsstand=MA.ACHSSTAND, radius=MA.R_RAD))
        print(f"{n} {w.reihe} fertig nach {time.time() - t0:.1f} s", flush=True)
    root["wagen"] = [dict(name=w.name, nummer=w.reihe, wagen_nr=w.wagen_nr, art="Endwagen" if w.end else "Mittelwagen", klasse=list(w.klasse), mitte=round(w.mitte, 4), drehzapfenabstand=MA.DZ, gedreht=bool(w.gedreht), laenge=MA.L_EW if w.end else MA.L_MW) for w in W]; root["drehgestelle"] = dgs
    for nm, s in (("Kupplung_vorn", 1), ("Kupplung_hinten", -1)): e = bau.empty(nm, parent=root, loc=(s * lz / 2, 0, KF.Z_KUPPLUNG), size=.2); e.rotation_euler = (0, 0, 0 if s > 0 else PI)
    root["kupplung"] = {"vorn": [lz / 2, KF.Z_KUPPLUNG, 0.0], "hinten": [-lz / 2, KF.Z_KUPPLUNG, 0.0], "laenge_ueber_kupplung": lz, "art": "Scharfenbergkupplung Typ 10 hinter Bugklappen"}
    ec = [w.name for w in W if w.end]; kl, lu = [n + "_Klimaschutz" for n in ec], [n + "_Streifen_Luecke" for n in ec]; f = lambda c: [round(float(q), 5) for q in c[:3]]; root["ausfuehrung"] = dict(gruen=dict(titel="Grüner Streifen, „Deutschlands schnellster Klimaschützer“", streifen_kopf=f(MT.GRUEN), sichtbar=kl, unsichtbar=lu), rot=dict(titel="Roter Streifen", streifen_kopf=f(MT.ROT), sichtbar=lu, unsichtbar=kl))
    print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = {k: q for k, q in MT.lichter_liste().items() if k in da}; root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); return root, T


# ======================================================================= Animationen
def animationen(T):
    sc = bpy.context.scene; sc.render.fps = FPS; f = lambda t: int(round(t * FPS)) + 1

    def weg(o, punkte, clips, art="location"):
        """Verschiebung oder Drehung in Schritten [(Zeit, Versatz)] auf mehrere Clips legen."""
        p0 = tuple(getattr(o, art)); act = _key(o, art, [(f(t) if t else 1, tuple(p0[k] + d[k] for k in range(3))) for t, d in punkte], f"{o.name}_{clips[0]}"); [_nla(o, c, act) for c in clips]; setattr(o, art, p0)
    seite = lambda n, gedreht: "links" if ("_Tuer_L" in n) != bool(gedreht) else "rechts"; O = (0.0, 0.0, 0.0)
    for t, tr, tn, g in T["tueren"]:
        a, s, cl = np.array(t["oeffnen_aus"]), np.array(t["oeffnen_schieben"]), (f"Tueren_{seite(tn, g)}_auf", tn + "_auf"); weg(t, [(0, O), (.4, O), (.9, a), (3.0, a + s)], cl)
        if tr: weg(tr, [(0, O), (.9, (tr["drehen_x"], 0, 0))], cl, "rotation_euler")
    for t in T["innentueren"]:
        cl = ("Innentueren_auf", t.name + "_auf")
        if "oeffnen_drehen" in t: weg(t, [(0, O), (1.6, (0, 0, t["oeffnen_drehen"]))], cl, "rotation_euler")
        else: weg(t, [(0, O), (1.6, t["oeffnen_schieben"])], cl)
    for clip, vz in (("Neigen_links", 1), ("Neigen_rechts", -1)):          # links: Kasten legt sich nach links (Linksbogen); der Stromabnehmer bleibt aufrecht
        for ob, s in [(o, s) for o, s in T["neigen"]] + [(o, -s) for o, s in T["gegen"]]: w = -vz * s * math.radians(GRAD); weg(ob, [(k * .25, (w * (.5 - .5 * math.cos(PI * k / 12)), 0, 0)) for k in range(13)], (clip,), "rotation_euler")
    for i, (n, sa) in enumerate(T["stromabnehmer"]):
        tl = [sa[k] for k in ("unter", "ober", "wippe", "koppel")]; werte = {o.name: [] for o in tl}
        for k in range(17): u = k / 16; DA.pose(sa, .5 - .5 * math.cos(PI * u)); [werte[o.name].append((f(4.0 * u), tuple(o.rotation_euler))) for o in tl]
        for o in tl: act = _key(o, "rotation_euler", werte[o.name], f"Heben_{o.name}"); _nla(o, f"Stromabnehmer{i + 1}_heben", act)
        DA.pose(sa, 0.0)
    for t in T["kupplung"]:
        clip = "Kupplung_vorn" if t["name"] == "W1" else "Kupplung_hinten"; zt = [0, .5, 1.0, 1.5, 3.2]
        for k in ("Klappe_L", "Klappe_R"): o, s = t[k]; weg(o, [(z, (x, s * y, 0)) for z, (_, x, y) in zip(zt, KF.KLAPPE_WEG)], (clip,)); weg(o, [(z, (0, 0, s * math.radians(w))) for z, (w, _, _) in zip(zt, KF.KLAPPE_WEG)], (clip,), "rotation_euler")
        weg(t["Kupplung"], [(0, O), (3.0, O), (5.0, (KF.EINFAHREN, 0, 0))], (clip,)); weg(t["EKontakt"], [(0, O), (5.0, O), (6.0, (.10, 0, 0))], (clip,))
    for n, w in T["wischer"]: _wischen(w, "Wischer_vorn" if n == "W1" else "Wischer_hinten", f)
    sc.frame_start = 1; sc.frame_end = f(6.0); sc.frame_set(1)


def _wischen(teile, clip, f, stufen=10, dauer=2.4):
    """Parallelogrammwischer: Das Blatt läuft auf der gewölbten Scheibe und behält seine Schräglage, die Arme folgen."""
    from mathutils import Matrix, Vector
    KV = KF.KV; D = {nm: (o, p) for nm, o, p in teile}; m = dict(Arm1=KF.W_ACHSEN[1], Arm2=KF.W_ACHSEN[0]); e0 = dict(Arm1=(.598, 2.496), Arm2=(.562, 2.492)); m["Blatt"], e0["Blatt"] = m["Arm1"], e0["Arm1"]; quat = lambda R: Matrix(np.asarray(R).tolist()).to_quaternion(); k0 = np.array([.218, .683]); k0 /= np.linalg.norm(k0)          # Richtung des Blatts auf der Scheibe
    def lage(nm, a, off=.052): d = np.array(e0[nm]) - m[nm]; c, s = math.cos(a), math.sin(a); y, z = np.array(m[nm]) + [c * d[0] - s * d[1], s * d[0] + c * d[1]]; return KV.place(np.array([y]), np.array([z]), off)[0], y, z
    def rahmen(y, z): n = KV.normal(np.array([y]), np.array([z]))[0]; t = KV.place(np.array([y + .1 * k0[0]]), np.array([z + .1 * k0[1]]))[0] - KV.place(np.array([y - .1 * k0[0]]), np.array([z - .1 * k0[1]]))[0]; t -= n * (t @ n); t /= np.linalg.norm(t); return np.column_stack([np.cross(t, n), t, n])
    s0 = {nm: lage(nm, 0.0) for nm in D}; R0 = rahmen(*s0["Blatt"][1:])
    for nm, (o, p) in D.items(): o.rotation_mode = "QUATERNION"; ad = o.animation_data or o.animation_data_create(); ad.action = bpy.data.actions.new(o.name + "_wischen")
    for k in range(2 * stufen + 1):
        a = math.radians(KF.WISCH_WINKEL) * (.5 - .5 * math.cos(PI * k / stufen)); fr = f(dauer * k / (2 * stufen))
        for nm, (o, p) in D.items():
            q, y, z = lage(nm, a)
            if nm == "Blatt": o.location = p + (q - s0[nm][0]); o.rotation_quaternion = quat(rahmen(y, z) @ R0.T); o.keyframe_insert("location", frame=fr)
            else: g = lambda u: Vector((u - p).tolist()); o.rotation_quaternion = g(s0[nm][0]).rotation_difference(g(q))
            o.keyframe_insert("rotation_quaternion", frame=fr)
    for nm, (o, p) in D.items(): act = o.animation_data.action; _nla(o, clip, act); o.location = p; o.rotation_quaternion = (1, 0, 0, 0)


def zaehle():
    """Dreiecke, Netze, Zeichenaufrufe des Zuges und die größten Netze."""
    ob = [o for o in bpy.data.objects if o.type == "MESH"]; dr = {o.data.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob}; g = {}
    for o in ob: n = re.sub(r"^W\d_", "", o.name); k = "Drehgestell" if n.startswith("Drehgestell") else n; g[k] = g.get(k, 0) + dr[o.data.name]
    return sum(dr[o.data.name] for o in ob), sum(dr.values()), sum(len(o.data.materials) for o in ob), sorted(g.items(), key=lambda q: -q[1])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne", default=""); ap.add_argument("--nur", default=""); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, T = baue_zug([t for t in ALLES if t not in a.ohne.split(",")], a.nur.split(",") if a.nur else None); bpy.context.scene["zug_laenge"] = MA.LAENGE; animationen(T); d, e, z, g = zaehle(); print("Dreiecke:", d, " in der Datei:", e, " Zeichenaufrufe:", z, " Objekte:", len(bpy.data.objects), "\n ", ", ".join(f"{k} {v}" for k, v in g[:24]), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
