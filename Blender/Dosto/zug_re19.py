"""Zusammenbau und Export des RE 19 Franken-Thüringen-Express in zwei Reihungen:

    python zug_re19.py --zug wende  --blend zug.blend --glb zug_roh.glb   # Vectron 193 802, drei Doppelstockwagen, Steuerwagen
    python zug_re19.py --zug doppel --blend zug.blend --glb zug_roh.glb   # Vectron 193 802, fünf Doppelstockwagen, Vectron 193 801
    python zug_re19.py --nur wagen  --blend wagen.blend --glb wagen_roh.glb  # die vier Wagen mit Steuerwagen ohne Lok
    python zug_re19.py --nur lok    --blend lok.blend --glb lok_roh.glb      # nur die Lok

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter; Zugmitte auf Schienenhöhe):
  RE19
    Lok                                siehe BR193/lok193.py
    W1 ... W4 (W5)                     Wagen, Ursprung Wagenmitte; der Steuerwagen W4 ist um 180 Grad gedreht, bei zwei Loks fünf Wagen ohne Steuerwagen
      W<k>_Kasten                      Rohbau; darunter W<k>_Glas, _Dach, _Unterflur, _Schilder, _Zugziel, _Licht_... und
        W<k>_Tuer_<L|R><1|2>           L = links in Fahrtrichtung der Lok, 1 = vorn; darunter zwei Türblätter
        W<k>_Uebergang_<vorn|hinten>   Wagenende mit Gummiwulst, Puffern und Leitungen; _Innentuer_Uebergang_... = Schiebetür im Übergang
        W<k>_Innen_...                 Raumteile des Fahrgastraums
        W<k>_Innentuer_...             WC, Dienstraum, Führerstand
        W4_Fuehrerstand                Führerstand des Steuerwagens; W4_Fst_<Teil> = Hebel und Zeiger, drehen um die Achse in extras.bedienung
      W<k>_Drehgestell1/2              mit _Radsatz1/2 (drehen um y)
      W<k>_Kupplung_vorn/_hinten       Schraubenkupplung
    Lok2                               zweite Lok am Zugschluss (nur --zug doppel), Teile wie bei Lok mit der Vorsilbe Lok2_

Animationen: die der Lok (Stromabnehmer<n>_heben, Tueren_auf, Tuer_<L|R><1|2>_auf, Wischer; für die zweite Lok mit der Vorsilbe Lok2_),
W<k>_Tuer_<L|R><1|2>_auf, Tueren_links_auf, Tueren_rechts_auf, Innentueren_auf und jede Innentür einzeln, Wischer_Steuerwagen."""
import argparse
import math
import os
import re
import sys
import time
from collections import defaultdict
import numpy as np
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); [sys.path.insert(0, os.path.join(HIER, *p)) for p in (("..", "Gueterwagen"), ("..", "BR193"), ())]
import gueterzug as GZ          # setzt die Suchpfade, fasst Lacke zusammen
import flaechendo as FL
import bau
import masse193 as MA
import massedo as MD
import material193 as MT
import beschriftung193 as BE
import materialdo as MW
import materialhc as MH
import zughc as ZH
import lok193 as LK
import wagendo as WG
import endedo as EN
import drehgestelldo as DG
import innendo as IN
import fuehrerstanddo as FS
import kopfdo as KO
import schilderdo as SD
from bau import MeshBuilder
from zug import leeren, exportiere, _nla, _key

FPS, PI = 24, math.pi
SITZE = {"780.1": {"klasse2": 119}, "785.2": {"klasse1": 31, "klasse2": 63}, "766.0": {"klasse2": 91}}
AUS, SCHIEBEN = .075, .680            # Schwenkschiebetür: erst ausstellen, dann seitlich verschieben


def zone(name):
    n = re.sub(r"^(W\d+|Lok2)_", "", name)
    if n.startswith(("Fuehrerstand", "Licht_Fuehrerstand", "Fst_")): return "Fuehrerstand"
    return "Fahrgastraum" if n.startswith("Innen") else "Aussen"


ZH.zone = zone


# ======================================================================= Lok
def lok_eintrag(lok, A, xl, gedreht=False): return dict(name=lok.name, nummer=A["name"], art="Siemens Vectron BR 193", halter=A["halter"], mitte=round(xl, 4), drehzapfenabstand=2 * MA.DREHZAPFEN, gedreht=gedreht, laenge=MA.LAENGE, steuerwagen=False)


def lok_drehgestelle(TL, xl, name="Lok", g=1): return [dict(name=f.name, art="SF4", x=round(xl + g * f.location.x, 4), wagen=[name], achsstand=MA.RADSTAND, radius=MA.R_RAD) for f, _ in TL["drehgestelle"]]


ZWEITE = dict(name="193 801-8", nummer="91 80 6193 801-8 D-Rpool")          # im RE 19 fuhren 193 801 und 802


def zweite_lok(lok, T, parent, x, A):
    """Zweite Lok am Zugschluss: dieselben Netze um 180 Grad gedreht, eigene Nummer, Lampen am freien Ende als Zugschluss geschaltet."""
    N = {}
    def kopie(o, eltern):
        c = o.copy(); c.name = "Lok2" if o is lok else "Lok2_" + o.name.removeprefix("Lok_"); c.parent = eltern; [q.objects.link(c) for q in o.users_collection]; N[o] = c; [kopie(k, c) for k in o.children]
    kopie(lok, parent); L = N[lok]; L.location = (x, 0, 0); L.rotation_euler = (0, 0, PI); A2 = {**A, **ZWEITE}; L["nummer"], L["uic"] = A2["name"], A2["nummer"]
    alt = {k: BE.AUSFUEHRUNG["railpool"][k] for k in ZWEITE}; F0 = BE.baue_atlas("railpool")[0]; BE.AUSFUEHRUNG["railpool"].update(ZWEITE)          # Schilderbogen mit der zweiten Nummer, Lage der Felder wie bei der ersten Lok
    try: F1 = BE.baue_atlas("railpool")[0]
    finally: BE.AUSFUEHRUNG["railpool"].update(alt)
    assert F0.felder == F1.felder, "Schilderbogen der zweiten Lok weicht ab"
    m2 = bau.image_material("Schilder Lok2", bau.image_from_pil("Schilder_Lok2", F1.img), rough=.36, alpha_mode="BLEND", coat=.35); q = bpy.data.materials; licht = {"Licht_Spitze": "Licht_Spitze_hinten", "Licht_Schluss_vorn": "Licht_Schluss", "Licht_Fernlicht": "Licht_Fernlicht_hinten"}
    for o in N.values():
        if o.type != "MESH" or o.name not in ("Lok2_Schilder", "Lok2_Kopf1_Schilder", "Lok2_Kopf2_Schilder", "Lok2_Kopf1_Licht_Spitze", "Lok2_Kopf1_Licht_Schluss", "Lok2_Kopf1_Licht_Fern"): continue
        o.data = o.data.copy(); o.data.name = o.name
        for i, m in enumerate(o.data.materials): o.data.materials[i] = m2 if m.name == "Schilder" else q[licht[m.name]] if m.name in licht and licht[m.name] in q else m
    n = lambda e: N[e] if isinstance(e, bpy.types.Object) else {k: n(v) for k, v in e.items()} if isinstance(e, dict) else type(e)(n(v) for v in e) if isinstance(e, (list, tuple)) else e; return L, {k: n(v) for k, v in T.items()}, A2


def lok_hinten_dunkel():
    """Leuchten am gekuppelten Lokende: eigene dunkle Stoffe, damit die Schlusslichter nur am Steuerwagen brennen."""
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith("Kopf2_Licht"): continue
        for i, m in enumerate(o.data.materials):
            if not m.name.startswith("Licht_"): continue
            n = "Leuchte aus " + m.name[6:].split("_")[0]; q = bpy.data.materials.get(n)
            if q is None: q = m.copy(); q.name = n; q.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
            o.data.materials[i] = q


# ======================================================================= Wagen
class Wagenbau:
    """Baut jedes Netz nur einmal; gleiche Wagen teilen sich die Daten."""

    def __init__(self, M, wagen, root, x0, doppel=False):
        self.doppel = doppel; self.M, self.root, self.x0, self.wagen = M, root, x0, wagen; self.netze = {}; self.S = SD.Schilder(M, wagen); self.G = IN.gemeinsam(M); self.dgs, self.eintraege = [], []; self.T = defaultdict(list); self.kopf = None

    def netz(self, key, bauen):
        if key not in self.netze: mb = MeshBuilder(); r = bauen(mb); r = r if isinstance(r, MeshBuilder) else mb; self.netze[key] = r.mesh(key) if len(r) else None
        return self.netze[key]

    def teil(self, name, key, bauen, parent, ort=(0, 0, 0), dreh=0.0):
        me = self.netz(key, bauen)
        if me is None: return None
        o = bau.new_object(name, me, None, parent); o.location = tuple(float(q) for q in ort); o.rotation_euler = (0, 0, dreh); return o

    # ------------------------------------------------------------------ Bauteile
    def kasten(self, w, n, W):
        typ = w.typ; mbs = defaultdict(MeshBuilder)
        if f"Kasten_{typ}" not in self.netze:
            WG.baue_kasten(mbs, w, self.M)
            if w.steuer: self.kopf = KO.baue_kopf(mbs, self.M); mbs["kasten"].extend(mbs.pop("bug"))
        ka = self.teil(f"{n}_Kasten", f"Kasten_{typ}", lambda mb: mbs["kasten"], W)
        for k, nm in (("glas", "Glas"), ("dach", "Dach")): self.teil(f"{n}_{nm}", f"{nm}_{typ}", lambda mb, k=k: mbs[k], ka)
        if w.steuer: self.teil(f"{n}_Licht_Kopf", "Licht_Kopf", lambda mb: mbs["licht"], ka)
        self.teil(f"{n}_Unterflur", f"Unterflur_{typ}", lambda mb: DG.unterflur(mb, self.M, w), ka); self.teil(f"{n}_Schilder", f"Schilder_{w.nummer}", lambda mb: self.S.baue(mb, w), ka); self.teil(f"{n}_Zugziel", "Zugziel_" + ("st" if w.steuer else "mw"), lambda mb: self.S.zugziel(mb, w), ka); return ka

    def _blatt(self, links):
        t = MD.TUER[:2]; teil = 1 if links else -1; a, b = WG.tuerblatt(self.M, t, 1, teil); self.S.tuer(a, t, 1, teil); a.extend(b); a.localize((MD.TUER_M, 0, 0)); return a

    def tueren(self, w, n, ka):
        """Vier Einstiege mit je zwei Blättern; die rechte Wagenseite benutzt die Blätter der linken, um 180 Grad gedreht."""
        g = -1 if w.gedreht else 1
        for side in (1, -1):
            for e in (1, -1):
                nm = f"{n}_Tuer_{'L' if side * g > 0 else 'R'}{1 if e * g > 0 else 2}"; h = bau.empty(nm, None, ka, (e * MD.TUER_M, 0, 0), .3)
                for teil in (1, -1): q = self.teil(f"{nm}_{'vorn' if teil * g > 0 else 'hinten'}", "Tuerblatt_" + ("links" if teil == side else "rechts"), lambda mb, l=teil == side: self._blatt(l), h, (0, 0, 0), 0.0 if side > 0 else PI); q["oeffnen_aus"] = [0.0, side * AUS, 0.0]; q["oeffnen_schieben"] = [teil * SCHIEBEN, 0.0, 0.0]; self.T["tueren"].append((nm, "links" if side * g > 0 else "rechts", q))

    def enden(self, w, n, W, ka, k):
        """Wagenübergänge mit Schiebetür, Kupplung; e = +1: vorderes Ende in Wagenkoordinaten."""
        for e in ((-1,) if w.steuer else (1, -1)):
            vorn = (e > 0) != w.gedreht; lok2 = self.doppel and w.letzter and not vorn; art = "lok" if (k == 1 and vorn) or lok2 else "wagen"; ku = "gast" if vorn or lok2 else "fest"; d = 0.0 if e > 0 else PI; nm = f"{n}_Uebergang_{'vorn' if vorn else 'hinten'}"; self.teil(nm, "Uebergang_" + art, lambda mb: EN.ende(self.M, art), ka, dreh=d)
            q = self.teil(f"{n}_Innentuer_Uebergang_{'vorn' if vorn else 'hinten'}", "Uebergangstuer", lambda mb: EN.tuer(self.M), ka, dreh=d); q["oeffnen_schieben"] = [0.0, e * .620, 0.0]; self.T["innentueren"].append(q)
            self.teil(f"{n}_Kupplung_{'vorn' if vorn else 'hinten'}", "Kupplung_" + ku, lambda mb: EN.kupplung(self.M, ku), W, dreh=d)

    def innen(self, w, n, ka):
        from mathutils import Matrix
        def teil(name, key, f, T): o = self.teil(f"{n}_Innen_{name}", "Innen_" + key, lambda mb: f(), ka); o.matrix_local = Matrix(np.asarray(T).tolist())
        IN.bauen(w, self.M, self.S, teil, self.G); st = w.steuer; nm = "Dienstraum" if st else "WC"; c = [None]; key = "Innentuer_" + nm; f = lambda mb: self._merke(key, IN.schiebetuer(self.M, self.S, st)); me = self.netz(key, f); c = np.asarray(self.T[key]); o = self.teil(f"{n}_Innentuer_{nm}", key, None, ka, (-c[0], -c[1], c[2]), PI); o["oeffnen_schieben"] = [-.62, 0.0, 0.0]; self.T["innentueren"].append(o)
        if not st: return
        q, D, c = IN.wc_rolli(self.M, self.S); self.teil(f"{n}_Innen_WC", "Innen_WC_gross", lambda mb: q.netz(), ka); o = self.teil(f"{n}_Innentuer_WC", "Innentuer_WC_gross", lambda mb: D, ka, c); o["oeffnen_schieben"] = [-.88, 0.0, 0.0]; self.T["innentueren"].append(o)
        a, b, F = FS.baue(self.M, self.kopf); self.teil(f"{n}_Fuehrerstand", "Fuehrerstand_St", lambda mb: a, ka); self.teil(f"{n}_Licht_Fuehrerstand", "Licht_Fuehrerstand_St", lambda mb: b, ka); a, c = FS.tuer(self.M, self.S); o = self.teil(f"{n}_Innentuer_Fuehrerstand", "Innentuer_Fuehrerstand", lambda mb: a, ka, c); o["oeffnen_drehen"] = -88.0; self.T["innentueren"].append(o)
        for name, m, (p, R), d in F:          # Hebel und Zeiger: Anker mit der Achslage, darunter das Teil mit Drehung um die eigene Achse
            L = np.eye(4); L[:3, :3], L[:3, 3] = R, p; h = bau.empty(f"{n}_Fst_{name}_Lage", None, ka, size=.02); h.matrix_local = Matrix(L.tolist()); o = self.teil(f"{n}_Fst_{name}", f"Fst_{name}", lambda mb, m=m: m, h); o.rotation_euler = (d["stand"], 0, 0) if d["achse"] == "x" else (0, 0, d["stand"]); e = {k: v for k, v in d.items() if k not in ("skala", "stufen")}
            for k in ("skala", "stufen"):
                if k in d: e[k + "_wert"], e[k + "_winkel"] = [float(v) for v, _ in d[k]], [float(v) for _, v in d[k]]
            o["bedienung"] = e
        self.T["wischer"] = [(nm, self.teil(f"{n}_Wischer_{nm}", "Wischer_" + nm, lambda mb, m=m: m, ka, p), np.asarray(p, float)) for nm, m, p, _ in KO.baue_wischer(self.M)]

    def _merke(self, key, r): self.T[key] = r[1]; return r[0]

    # ------------------------------------------------------------------ Wagen
    def baue(self, k, w):
        n = f"W{k}"; t0 = time.time(); x = self.x0 + w.mitte; W = bau.empty(n, None, self.root, (x, 0, 0), .8); W.rotation_euler = (0, 0, PI if w.gedreht else 0.0); W["art"] = f"{w.bauart} {w.typ}"; W["nummer"] = w.nummer; ka = self.kasten(w, n, W); self.tueren(w, n, ka); self.enden(w, n, W, ka, k); self.innen(w, n, ka)
        for o, rs in DG.baue(self.M, self.teil, n, W, w): self.dgs.append(dict(name=o.name, art="Görlitz VIII", x=round(x + o.location.x * (-1 if w.gedreht else 1), 4), wagen=[n], achsstand=MD.ACHSSTAND, radius=MD.R_RAD)); self.T["drehgestelle"].append((o, rs))
        self.eintraege.append(dict(name=n, nummer=w.nummer, art=f"{w.bauart} {w.typ}", halter="DB Regio", mitte=round(x, 4), drehzapfenabstand=MD.DREHZAPFEN, gedreht=w.gedreht, laenge=MD.LUEP_ST if w.steuer else MD.LUEP_M, sitze=SITZE[w.typ], steuerwagen=w.steuer)); print(f"  {n} {w.bauart} {w.typ} {w.nummer} nach {time.time() - t0:.1f} s", flush=True)


# ======================================================================= Bewegungen
def wagen_bewegungen(T):
    f = lambda t: int(round(t * FPS)) + 1
    for nm, seite, o in T["tueren"]:
        p0 = tuple(o.location); a, b = o["oeffnen_aus"], o["oeffnen_schieben"]; p1 = tuple(p0[i] + a[i] for i in range(3)); p2 = tuple(p1[i] + b[i] for i in range(3)); act = _key(o, "location", [(1, p0), (f(.5), p1), (f(2.4), p2)], o.name + "_auf"); _nla(o, f"Tueren_{seite}_auf", act); _nla(o, nm + "_auf", act); o.location = p0
    for o in T["innentueren"]:
        if "oeffnen_drehen" in o: r = tuple(o.rotation_euler); act = _key(o, "rotation_euler", [(1, r), (f(1.6), (r[0], r[1], r[2] + math.radians(o["oeffnen_drehen"])))], o.name + "_auf"); o.rotation_euler = r
        else: p = tuple(o.location); act = _key(o, "location", [(1, p), (f(1.6), tuple(p[i] + o["oeffnen_schieben"][i] for i in range(3)))], o.name + "_auf"); o.location = p
        _nla(o, "Innentueren_auf", act); _nla(o, o.name + "_auf", act)
    if T["wischer"]: _wischen(T["wischer"], f)


def _wischen(teile, f, stufen=10, dauer=2.2):
    """Parallelogrammwischer: Das Blatt läuft auf der gewölbten Scheibe, die Arme folgen."""
    from mathutils import Matrix, Vector
    y0, z0, y1, z1, _ = MD.WISCHER; KV = KO.KV; q = np.array([-(z1 - z0), y1 - y0]) / math.hypot(y1 - y0, z1 - z0) * .034; L = math.hypot(y1 - y0, z1 - z0); a0 = math.atan2(y1 - y0, z1 - z0); quat = lambda R: Matrix(np.asarray(R).tolist()).to_quaternion()
    def lage(a, v, off=.058): d = np.array([math.sin(a), math.cos(a)]) * L; y, z = y0 + q[0] * v + d[0], z0 + q[1] * v + d[1]; return KV.place(np.array([y]), np.array([z]), off)[0], y, z
    def rahmen(y, z): n = KV.normal(np.array([y]), np.array([z]))[0]; t = KV.place(np.array([y]), np.array([z + .1]))[0] - KV.place(np.array([y]), np.array([z - .1]))[0]; t -= n * (t @ n); t /= np.linalg.norm(t); return np.column_stack([np.cross(t, n), t, n])
    D = {nm: (o, p) for nm, o, p in teile}; v = dict(Arm1=1, Arm2=-1, Blatt=1); s0 = {nm: lage(a0, v[nm]) for nm in D}; R0 = rahmen(*s0["Blatt"][1:])
    for nm, (o, p) in D.items(): o.rotation_mode = "QUATERNION"; ad = o.animation_data or o.animation_data_create(); ad.action = bpy.data.actions.new(o.name + "_wischen")
    for k in range(2 * stufen + 1):
        a = a0 * math.cos(math.pi * k / stufen); fr = f(dauer * k / (2 * stufen))
        for nm, (o, p) in D.items():
            e, y, z = lage(a, v[nm])
            if nm == "Blatt": o.location = p + (e - s0[nm][0]); o.rotation_quaternion = quat(rahmen(y, z) @ R0.T); o.keyframe_insert("location", frame=fr)
            else: g = lambda u: Vector((u[0] - p).tolist()); o.rotation_quaternion = g(s0[nm]).rotation_difference(g((e,)))
            o.keyframe_insert("rotation_quaternion", frame=fr)
    for nm, (o, p) in D.items(): act = o.animation_data.action; _nla(o, "Wischer_Steuerwagen", act); o.location = p; o.rotation_quaternion = (1, 0, 0, 0)


# ======================================================================= Zug
def lichter(da):
    """Schaltbare Lichter mit Farbe, Stärke und Ausgangsstellung; dazu Anzeigen des Steuerwagens und Zugziele der Wagen."""
    d = {k: dict(q) for k, q in MH.lichter_liste().items() if k in da}
    for n in sorted(da):
        if n.startswith("Licht_") and n.endswith("_Steuerwagen"): d[n] = dict(farbe="Textur", staerke=MH.LICHTER.get(n.removesuffix("_Steuerwagen"), (0, 1.0))[1], an=True)
        if n == "Zugziel Wagen": d[n] = dict(farbe="Textur", staerke=MH.LICHTER["Zugziel"][1], an=True)
    return d


TITEL = dict(lok="Vectron 193 802 der Railpool, RE 19", wagen="Doppelstockwagen des RE 19 mit Steuerwagen", wende="RE 19 Franken-Thüringen-Express: Vectron und Doppelstockwagen mit Steuerwagen", doppel="RE 19 Franken-Thüringen-Express: Doppelstockwagen zwischen zwei Vectron")


ANLEITUNG = [          # steht als extras.anleitung in der GLB, damit auch ein anderes Programm (oder eine andere KI) sie benutzen kann
    "Meter, y oben, Fahrtrichtung der Lok +x, Ursprung in Zugmitte auf Schienenoberkante.",
    "Fahren: jedes Drehgestell aus extras.drehgestelle steht mit seinem Mittelpunkt auf dem Gleis, jeder Wagen folgt seinen zwei Drehgestellen; Knoten ..._Radsatz1/2 drehen um ihre z-Achse um Weg / radius (bei um 180 Grad gedrehten Fahrzeugen mit umgekehrtem Vorzeichen).",
    "Animationen: *_auf öffnet, rückwärts abgespielt schließt; Stromabnehmer<n>_heben hebt; Wischer und Wischer_Steuerwagen in Schleife spielen.",
    "Lichter: Material mit dem Namen aus extras.lichter; an = Emission farbe mal staerke, aus = Emission 0. Lok vorn: Licht_Spitze und Licht_Schluss an, Licht_Spitze_hinten und Licht_Schluss_vorn aus; andere Fahrtrichtung umgekehrt.",
    "Zugziele: Texturversatz v = Zeile / Anzahl (extras.zugziele) für die Materialien Zugziel und Zugziel Wagen, Textur wiederholt sich.",
    "Pult des Steuerwagens: Knoten mit extras.bedienung drehen um die genannte Achse, Winkel im Bogenmaß von ... bis; bei Zeigern gehört skala_wert zu skala_winkel.",
    "Klang: extensions.KHR_audio_emitter, Erklärung in extras.klang; Motorschleifen im Gleichlauf mit Abspielrate = Tempo / kmh, überblendet zwischen den zwei nächsten.",
]


def baue_zug(nur=None, fst=True, art="wende"):
    bau.NAHT = 4e-4; bau.DREH_AUSSEN = True; t0 = time.time(); doppel = art == "doppel" and not nur; wagen, lw = MD.zug(doppel); mit_lok, mit_wagen = nur != "wagen", nur != "lok"; L = (MA.LAENGE if mit_lok else 0) + (lw if mit_wagen else 0) + (MA.LAENGE if doppel else 0); root = bau.empty("RE19", size=1.0); W, D, TL, TW, T2 = [], [], None, None, None
    if mit_lok:
        xl = L / 2 - MA.LAENGE / 2; lok, TL, M, A = LK.baue_lok("railpool", root, xl, fst, mit_wagen, "re19"); W.append(lok_eintrag(lok, A, xl)); D += lok_drehgestelle(TL, xl); print(f"  Lok nach {time.time() - t0:.1f} s", flush=True)
        if mit_wagen: lok_hinten_dunkel()
        for _, q in TL["drehgestelle"]:
            for r in q: r["radius"] = MA.R_RAD
    else: M, _, _ = MT.materialien("railpool", MT.ANZEIGE_RE19)
    if mit_wagen:
        B = Wagenbau(MW.stoffe(M), wagen, root, L / 2 - (MA.LAENGE if mit_lok else 0), doppel); [B.baue(k, w) for k, w in enumerate(wagen, 1)]; TW = B.T; W += B.eintraege; D += B.dgs
    if doppel: x2 = -L / 2 + MA.LAENGE / 2; l2, T2, A2 = zweite_lok(lok, TL, root, x2, A); W.append(lok_eintrag(l2, A2, x2, True)); D += lok_drehgestelle(T2, x2, "Lok2", -1)
    root["titel"] = TITEL[nur or art]; root["anleitung"] = ANLEITUNG; root["laenge"] = round(L, 3); root["wagen"] = W; root["drehgestelle"] = D; root["zugziele"] = [z.replace("|", " ") for z in MT.ANZEIGE_RE19] if mit_lok else [" ".join(z).strip() for z in SD.ZIELE]
    root["kupplung"] = {"vorn": [L / 2, 1.060, 0.0], "hinten": [-L / 2, 1.060, 0.0], "laenge_ueber_kupplung": round(L, 3), "art": "Schraubenkupplung mit Puffern", "zwischen": [round(q["mitte"] - q["laenge"] / 2, 4) for q in W[:-1]]}
    print("Lacke zusammengefasst:", GZ.gleiche_stoffe()); print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = lichter(da); root["stoffe_fahrgastraum"], root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); print(f"  gebaut nach {time.time() - t0:.1f} s", flush=True); return root, TL, TW, T2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nur", choices=("lok", "wagen")); ap.add_argument("--zug", choices=("wende", "doppel"), default="wende"); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne-fst", action="store_true"); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, TL, TW, T2 = baue_zug(a.nur, not a.ohne_fst, a.zug); sc = bpy.context.scene; sc.render.fps = FPS
    if TL: LK.bewegungen(TL)
    if T2: LK.bewegungen(T2, "Lok2_")
    if TW: wagen_bewegungen(TW)
    sc.frame_start = 1; sc.frame_end = 6 * FPS; sc.frame_set(1); ob = [o for o in bpy.data.objects if o.type == "MESH"]; dr = {o.data.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob}; print("Länge:", root["laenge"], "Dreiecke:", sum(dr[o.data.name] for o in ob), "in der Datei:", sum(dr.values()), "Zeichenaufrufe:", sum(len(o.data.materials) for o in ob), "Objekte:", len(bpy.data.objects), flush=True)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
