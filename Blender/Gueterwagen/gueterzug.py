"""Zusammenbau, Animationen und Export der drei Güterzüge: Lok BR 193 (DB Cargo, MRCE, Railpool) mit je zwölf Wagen, fest gekuppelt.

    python gueterzug.py --art db --blend zug.blend --glb roh.glb

Knotenbaum im glTF (y oben, x in Fahrtrichtung, Meter):
  Gueterzug_...                        Zugmitte auf Schienenhöhe
    Lok                                siehe lok193.py
    W1 ... W12                         Wagen, Ursprung Wagenmitte; der Taschenwagen besteht aus W<k>a und W<k>b
      W<k>_Kasten                      Untergestell und Aufbau; darunter W<k>_Schilder und alles, was sich bewegt oder ausblenden lässt:
        W<k>_Container<n>              Containertragwagen
        W<k>_Anhaenger<n>              Taschenwagen: Sattelanhänger, darunter _Aufbau und _Schilder
        W<k>_Holz                      Rungenwagen
        W<k>_Paletten                  Schiebewandwagen
        W<k>_Schiebewand_<L|R><1|2>    L = links in Fahrtrichtung, 1 = vordere Wagenhälfte
        W<k>_Klappe_<L|R><1|2>         Schüttgutwagen; W<k>_Schuettgut = Ladung, sinkt beim Öffnen
      W<k>_Drehgestell1/2(/3)          mit _Radsatz1/2 (drehen um y)
      W<k>_Kupplung_vorn/_hinten       Schraubenkupplung und Bremsschlauch
    Zugschluss                         zwei rückstrahlende Tafeln am letzten Wagen

Animationen: die der Lok (Stromabnehmer<n>_heben, Tueren_auf, Tuer_<L|R><1|2>_auf, Wischer), W<k>_Schiebewand_<L|R><1|2>_auf,
Schiebewaende_links_auf, Schiebewaende_rechts_auf (jeweils die vordere Wand aller Schiebewandwagen), W<k>_Klappen_auf, Klappen_auf."""
import argparse
import math
import os
import sys
import time
from collections import defaultdict
import bpy

HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import basis_gw as BG          # setzt die Suchpfade für die gemeinsamen Bausteine
import bau
import masse193 as MA
import material193 as MT
import materialhc as MH
import zughc as ZH
import lok193 as LK
import anschriften_gw as AN
import drehgestell_gw as DG
import ende_gw as EN
import container as CO
import trailer as TR
import ladung as LA
import falns as FA
import habb as HA
import kessel as KE
import sgns as SG
import snps as SN
import t3000 as T3
import zuege as ZU
from bau import MeshBuilder
from zug import leeren, _nla, _key, exportiere

FPS = 24
MODUL = dict(sgns=SG, kessel=KE, habb=HA, t3000=T3, falns=FA, snps=SN)
NAME = dict(sgns="Containertragwagen Sgns", kessel="Kesselwagen Zans", habb="Schiebewandwagen Habbiins", t3000="Taschenwagen Sdggmrss", falns="Schüttgutwagen Falns", snps="Rungenwagen Snps")
Z_TAFEL = dict(sgns=1.155, kessel=1.316, habb=1.185, t3000=1.155, falns=1.345, snps=1.280)          # Oberkante Kopfstück für die Schlusstafeln
PLATZ = {2: ((-3.075, -1), (6.150, 1)), 3: ((6.150, 1), (0.0, 1), (-6.150, -1))}          # Containermitten und Türseite
PI = math.pi


def zone(name): return "Fuehrerstand" if name.startswith("Fuehrerstand") else "Aussen"


ZH.zone = zone          # Farbtafeln und Stoffgruppen mit den Bereichen dieses Zuges


def nummer(z): p = AN.pruefziffer(z); return f"{z[:2]} {z[2:4]} {z[4:8]} {z[8:11]}-{p}"


class Wagenbau:
    """Baut jede Bauart, jede Ladung und jedes Schild nur einmal; alle Wagen teilen sich die Netze."""

    def __init__(self, M, zug, root):
        self.M, self.Z, self.root, self.netze = M, zug, root, {}; self.wagen, self.dgs, self.ladung, self.T = [], [], defaultdict(list), defaultdict(list); LA.stoffe(M, (zug["holz"],), zug["schutt"]); [m.stoffe(M) for m in (KE, HA, SN, FA)]; T3.stoffe(M, BG.lack(M, "Bock rot", BG.ROT)); TR.stoffe(M); M["tank_mantel"] = BG.lack(M, "Tankcontainer", (222, 224, 223), rough=.34, coat=.4); self._schilder()

    # ------------------------------------------------------------------ Schriftbilder
    def _schilder(self):
        T = self.S = AN.Tafel("Wagenschilder", 4096); AN.gemeinsame(T); KE.blaetter(T); self.k = {}
        for c in self.Z["wagen"]:
            t, h = c["t"], c["h"]; q = (t, h); f = self.lack(t, h)[2]; T.neu("nr_" + c["nr"], AN.uic(c["nr"], ZU.HALTER[h][0], AN.DATEN[t]["gattung"], AN.DATEN[t]["bauart"] if h == "db" else "", f)); dunkel = f == AN.WEISS and t not in ("habb", "kessel")
            if q not in self.k: self.k[q] = (AN.typschilder(T, t, f"{t}_{h}", f, list(ZU.HALTER[h][1]), ZU.HALTER[h][2]), T.neu(f"z_{h}_{int(dunkel)}", ZU.zeichen(h, dunkel)))
            if t == "falns": FA.blaetter(T, self.k[q][0], f)
        T.fertig(); L = self.L = AN.Tafel("Ladungsschilder", 4096); L.neu("gz", AN.gefahrzettel("3", ppm=300))
        for c in self.Z["wagen"]:
            if c["t"] == "sgns": [CO.blaetter(L, f, nr, a) for f, a, nr in c["last"]]
            if c["t"] == "t3000": [TR.blaetter(L, *q) for q in c["last"]]
        L.fertig(); self.D = DG.Drehgestelle(self.M, T)

    def lack(self, t, h): return ZU.LACK.get((h, t)) or ZU.LACK[h]

    # ------------------------------------------------------------------ Bausteine
    def netz(self, key, bauen):
        if key not in self.netze: mb = MeshBuilder(); r = bauen(mb); self.netze[key] = (r if isinstance(r, MeshBuilder) else mb).mesh(key)
        return self.netze[key]

    def teil(self, name, key, bauen, parent, ort=(0, 0, 0), dreh=0.0): o = bau.new_object(name, self.netz(key, bauen), None, parent); o.location = ort; o.rotation_euler = (0, 0, dreh); return o

    def kupplung(self, n, W, xk, vorn, art): return self.teil(f"{n}_Kupplung_{'vorn' if vorn else 'hinten'}", "Kupplung_" + art, lambda mb: EN.kuppelteile(self.M, 0.0, EN.UEBER, art), W, (xk if vorn else -xk, 0, 0), 0.0 if vorn else PI)

    def drehgestell(self, name, W, x, art, wagen): f, w = self.D.setze(name, W, x, art); self.dgs.append(dict(name=name, art="Y25" if art == "Y25" else "DB 665", x=round(W.location.x + x, 4), wagen=wagen, achsstand=DG.ACHSSTAND, radius=DG.RAD)); return f

    def merke(self, n, c, x, dz, dreh, zusatz=""): self.wagen.append(dict(name=n, nummer=nummer(c["nr"]), art=NAME[c["t"]] + zusatz, halter=ZU.HALTER[c["h"]][0], mitte=round(x, 4), drehzapfenabstand=dz, gedreht=bool(dreh)))

    # ------------------------------------------------------------------ Wagen
    def baue(self, k, c, x, letzter):
        """Wagen k mit der Mitte bei x."""
        t, h = c["t"], c["h"]; m = MODUL[t]; dreh = PI if c.get("dreh") else 0.0; lk = BG.lack(self.M, *self.lack(t, h)[:2]) if t != "kessel" else None
        if t == "t3000": return self._taschenwagen(k, c, x, letzter, lk)
        n = f"W{k}"; W = bau.empty(n, None, self.root, (x, 0, 0), .5); W["nummer"] = nummer(c["nr"]); W["bauart"] = NAME[t]; self.merke(n, c, x, m.DZ, dreh); K = getattr(self, "_" + t)(k, c, W, dreh, lk, *self.k[t, h]); art = "665" if t == "snps" else "Y25"
        for i, e in enumerate((1, -1)): self.drehgestell(f"{n}_Drehgestell{i + 1}", W, e * m.DZ / 2, art, [n])
        self.kupplung(n, W, m.XK, True, "gast"); self.kupplung(n, W, m.XK, False, "frei" if letzter else "fest"); return W, m.XK

    def _kasten(self, n, key, bauen, W, dreh): return self.teil(n + "_Kasten", key, bauen, W, dreh=dreh)

    def _sgns(self, k, c, W, dreh, lk, sk, logo):
        M, n = self.M, f"W{k}"; sitz = "40+20" if len(c["last"]) == 2 else "3x20"; K = self._kasten(n, f"Sgns_{c['h']}_{sitz}", lambda mb: SG.wagen(M, lk, sitz), W, dreh); self.teil(n + "_Schilder", n + "_Schilder", lambda mb: SG.schilder(self.S, mb, sk, "nr_" + c["nr"], logo), K)
        for i, ((f, art, nr), (x, tuer)) in enumerate(zip(c["last"], PLATZ[len(c["last"])]), 1):
            def bauen(mb, f=f, art=art, nr=nr):
                if art == "tank": CO.tankcontainer(mb, M, BG.lack(M, "Container " + f, CO.FARBE[f], rough=.40, coat=.5), self.L, f, nr); return
                P = CO.container(mb, M, BG.lack(M, "Container " + f, CO.FARBE[f], rough=.42, coat=.5), art, 1); CO.beschrifte(self.L, mb, f, nr, art, P, 1)
            o = self.teil(f"{n}_Container{i}", f"Container_{f}_{nr}", bauen, K, (x, 0, SG.Z_LADE), 0.0 if tuer > 0 else PI); self.ladung["Container"].append(o.name)
        return K

    def _snps(self, k, c, W, dreh, lk, sk, logo):
        M, n, a = self.M, f"W{k}", self.Z["holz"]; K = self._kasten(n, f"Snps_{c['h']}", lambda mb: SN.wagen(M, lk), W, dreh); self.teil(n + "_Schilder", n + "_Schilder", lambda mb: SN.schilder(self.S, mb, sk, "nr_" + c["nr"], logo), K); o = self.teil(n + "_Holz", f"Holz_{a}_{c['last']}", lambda mb: SN.holz(mb, M, a, c["last"]), K); self.ladung["Holz"].append(o.name); return K

    def _kessel(self, k, c, W, dreh, lk, sk, logo):
        M, n = self.M, f"W{k}"; q = self.lack("kessel", c["h"]); K = self._kasten(n, f"Kessel_{c['h']}", lambda mb: KE.wagen(M, BG.lack(M, q[0], q[1], rough=.34, coat=.45), BG.lack(M, "Fahrwerk dunkelgrau", ZU.FAHRWERK, rough=.45, coat=.3)), W, dreh); self.teil(n + "_Schilder", n + "_Schilder", lambda mb: KE.schilder(self.S, mb, sk, "nr_" + c["nr"], logo, min(1.65, .62 * self.S.M[logo][0] / self.S.M[logo][1])), K); return K

    def _habb(self, k, c, W, dreh, lk, sk, logo):
        M, n = self.M, f"W{k}"; K = self._kasten(n, f"Habbiins_{c['h']}", lambda mb: HA.kasten(M, lk), W, dreh); kt = BG.lack(M, "Karton", (178, 141, 99), rough=.80, coat=0.0); o = self.teil(n + "_Paletten", "Paletten", lambda mb: self._paletten(mb, kt), K); self.ladung["Paletten"].append(o.name)
        for s in (1, -1):
            for e in (1, -1):
                v = s * e; w = f"{n}_Schiebewand_{'L' if (s > 0) != bool(dreh) else 'R'}{1 if (e > 0) != bool(dreh) else 2}"; o = self.teil(w, f"Schiebewand_{'a' if v > 0 else 'b'}", lambda mb: HA.wand(M, v), K, dreh=0.0 if s > 0 else PI); o["oeffnen"] = [0.0, s * HA.OFFEN_Y, 0.0, -e * HA.OFFEN_X]; self.T["waende"].append(o)
                self.teil(w + "_Schilder", f"{n}_Wandschild_a" if v > 0 else f"Wandschild_b_{c['h']}", (lambda mb: HA.schilder_links(self.S, mb, sk, "nr_" + c["nr"], logo, min(.60, 3.6 * self.S.M[logo][1] / self.S.M[logo][0]))) if v > 0 else (lambda mb: HA.schilder_rechts(self.S, mb, sk)), o)
        return K

    def _paletten(self, mb, karton): h = MeshBuilder(); HA.ladung(h, self.M, karton); mb.extend(h); mb.extend(h, BG.np.diag([-1.0, -1, 1, 1]))

    def _falns(self, k, c, W, dreh, lk, sk, logo):
        M, n, S = self.M, f"W{k}", self.S; K = self._kasten(n, f"Falns_{c['h']}", lambda mb: FA.wagen(M, lk), W, dreh); G = []

        def aussen(mb): h = MeshBuilder(); FA.schilder_wand(S, h, logo); mb.extend(h); mb.extend(h, BG.np.diag([-1.0, -1, 1, 1]))
        self.teil(n + "_Schilder", f"Falns_Zeichen_{c['h']}", aussen, K); L = self.teil(n + "_Schuettgut", "Schuettgut_" + self.Z["schutt"], lambda mb: FA.ladung(mb, M), K, (0, 0, FA.Z_LAST)); self.ladung["Schuettgut"].append(L.name)
        for s in (1, -1):
            for e in (1, -1):
                w = f"{n}_Klappe_{'L' if (s > 0) != bool(dreh) else 'R'}{1 if (e > 0) != bool(dreh) else 2}"; o = self.teil(w, f"Falns_Klappe_{c['h']}", lambda mb: FA.klappe(M, lk), K, (e * FA.KM, s * FA.ACHSE[0], FA.ACHSE[1]), 0.0 if s > 0 else PI); G.append(o)
                self.teil(w + "_Schilder", f"{n}_Klappenschild_a" if s * e > 0 else f"Falns_Klappenschild_b_{c['h']}", (lambda mb: FA.schilder_links(S, mb, sk, "nr_" + c["nr"])) if s * e > 0 else (lambda mb: FA.schilder_rechts(S, mb, sk)), o)
        self.T["klappen"].append((n, G, L)); return K

    def _taschenwagen(self, k, c, x, letzter, lk):
        """Zwei Hälften mit eigenem Knoten; das mittlere Drehgestell trägt beide."""
        M, h = self.M, c["h"]; sk, logo = self.k["t3000", h]; a = T3.DZ / 2; n = [f"W{k}a", f"W{k}b"]; H = []
        for i, e in enumerate((1, -1)):
            W = bau.empty(n[i], None, self.root, (x + e * a, 0, 0), .5); W["nummer"] = nummer(c["nr"]); W["bauart"] = NAME["t3000"]; self.merke(n[i], c, x + e * a, T3.DZ, e < 0, ", vordere Hälfte" if e > 0 else ", hintere Hälfte"); K = self._kasten(n[i], f"T3000_{h}", lambda mb: T3.haelfte(M, lk), W, 0.0 if e > 0 else PI); self.teil(n[i] + "_Schilder", f"W{k}_Schilder", lambda mb: T3.schilder(self.S, mb, sk, "nr_" + c["nr"], logo, "a"), K); H.append(W)
            f, nr = c["last"][i]; g = self.teil(f"W{k}_Anhaenger{i + 1}", "Anhaenger_Fahrgestell", lambda mb: TR.fahrgestell(M), K, (T3.X_BOCK, 0, T3.Z_TASCHE)); pl, st = TR.FIRMEN[f][:2]; self.teil(g.name + "_Aufbau", "Anhaenger_" + f, lambda mb: TR.aufbau(mb, M, BG.lack(M, "Plane " + f, pl, rough=.40, coat=.25), BG.lack(M, "Stirnwand " + f, st, rough=.34, coat=.5)) and None, g); self.teil(g.name + "_Schilder", g.name + "_Schilder", lambda mb: TR.beschrifte(self.L, mb, f, nr, "krone" if i == 0 else "cargobull"), g); self.ladung["Sattelanhaenger"].append(g.name)
        self.drehgestell(f"W{k}_Drehgestell1", H[0], a, "Y25", n[:1]); self.drehgestell(f"W{k}_Drehgestell2", H[0], -a, "Y25", n); self.drehgestell(f"W{k}_Drehgestell3", H[1], -a, "Y25", n[1:]); self.kupplung(f"W{k}", H[0], T3.XK, True, "gast"); self.kupplung(f"W{k}", H[1], T3.XK, False, "frei" if letzter else "fest"); return H[1], T3.XK

    def zugschluss(self, W, xk, t):
        def bauen(mb): [EN.zugschlusstafel(mb, self.M, .062, s * 1.000, Z_TAFEL[t] + .170) for s in (1, -1)]
        return self.teil("Zugschluss", "Zugschluss", bauen, W, (-xk, 0, 0), PI)


def laenge(c): return MODUL[c["t"]].LUEP


# ======================================================================= Zug
def baue_zug(art, fst=True, nur=None):
    """Ganzer Zug; nur = Liste von Wagennummern (1 bis 12) für schnelle Prüfungen."""
    bau.NAHT = 4e-4; bau.DREH_AUSSEN = True; t0 = time.time(); Z = dict(ZU.ZUEGE[art]); Z["wagen"] = [c for i, c in enumerate(Z["wagen"], 1) if nur is None or i in nur]; L = MA.LAENGE + sum(map(laenge, Z["wagen"])); root = bau.empty(Z["knoten"], size=1.0); x = L / 2; lok, TL, M, A = LK.baue_lok(art, root, x - MA.LAENGE / 2, fst, True); x -= MA.LAENGE; print(f"  Lok nach {time.time() - t0:.1f} s", flush=True)
    M = BG.stoffe(M); B = Wagenbau(M, Z, root); print(f"  Schriftbilder nach {time.time() - t0:.1f} s: {B.S.bild.size}, {B.L.bild.size}", flush=True); n = len(Z["wagen"])
    for k, c in enumerate(Z["wagen"], 1): l = laenge(c); W, xk = B.baue(k, c, x - l / 2, k == n); x -= l
    B.zugschluss(W, xk, c["t"]); print(f"  Wagen nach {time.time() - t0:.1f} s", flush=True)
    xl = lok.location.x; root["titel"] = Z["titel"]; root["laenge"] = round(L, 3); root["wagen"] = [dict(name="Lok", nummer=A["name"], art="Siemens Vectron BR 193", halter=A["halter"], mitte=round(xl, 4), drehzapfenabstand=2 * MA.DREHZAPFEN, gedreht=False)] + B.wagen
    root["drehgestelle"] = [dict(name=f.name, art="SF4", x=round(xl + f.location.x, 4), wagen=["Lok"], achsstand=MA.RADSTAND, radius=MA.R_RAD) for f, _ in TL["drehgestelle"]] + B.dgs; root["ladung"] = {k: v for k, v in B.ladung.items()}; root["kupplung"] = {"vorn": [L / 2, 1.060, 0.0], "hinten": [-L / 2, 1.060, 0.0], "laenge_ueber_kupplung": round(L, 3), "art": "Schraubenkupplung mit Puffern"}
    if art == "railpool": root["zugziele"] = [z.replace("|", " ") for z in MT.ANZEIGE]
    for _, w in TL["drehgestelle"]:
        for q in w: q["radius"] = MA.R_RAD
    print("Lacke zusammengefasst:", gleiche_stoffe()); print("Palette:", ZH.palettiere(), flush=True); da = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}; root["lichter"] = _lichter(da); _, root["stoffe_fuehrerstand"] = ZH.stoffgruppen(); print(f"  gebaut nach {time.time() - t0:.1f} s", flush=True); return root, TL, B


def gleiche_stoffe():
    """Lacke mit denselben Werten zu einem Stoff zusammenfassen: die Lok kommt mit weniger Zeichenaufrufen aus."""
    erste, ersatz = {}, {}
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes and m.name.startswith(("Lack ", "GW Lack ")) else None
        if b is None or any(n.type in ("TEX_IMAGE", "NORMAL_MAP", "BUMP") for n in m.node_tree.nodes): continue
        k = tuple(round(v, 4) for q in b.inputs if q.type in ("VALUE", "RGBA", "VECTOR") for v in (q.default_value if hasattr(q.default_value, "__len__") else (q.default_value,))); ersatz[m.name] = erste.setdefault(k, m)
    for me in {o.data for o in bpy.data.objects if o.type == "MESH"}:
        alt = list(me.materials); neu = [ersatz.get(m.name, m) if m else m for m in alt]
        if len(set(neu)) == len(neu): continue
        liste = list(dict.fromkeys(neu)); mi = BG.np.zeros(len(me.polygons), int); me.polygons.foreach_get("material_index", mi); tab = BG.np.array([liste.index(m) for m in neu]); me.materials.clear(); [me.materials.append(m) for m in liste]; me.polygons.foreach_set("material_index", tab[mi]); me.update()
    for me in {o.data for o in bpy.data.objects if o.type == "MESH"}:
        for i, m in enumerate(me.materials):
            if m and m.name in ersatz and ersatz[m.name] is not m: me.materials[i] = ersatz[m.name]
    return len(ersatz) - len(erste)


def _lichter(da):
    """Schaltbare Lichter; die Lok fährt vorn, daher sind ihre roten Schlusslichter hinten aus."""
    d = {k: dict(q) for k, q in MH.lichter_liste().items() if k in da}
    for n in ("Licht_Schluss",):
        if n in d: d[n]["an"] = False; bpy.data.materials[n].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    return d


# ======================================================================= Animationen
def bewegungen(B):
    f = lambda t: int(round(t * FPS)) + 1; weich = lambda u: .5 - .5 * math.cos(math.pi * u)
    for o in B.T["waende"]:          # erst ein Stück nach außen, dann vor die Nachbarwand
        _, y, _, x = o["oeffnen"]; act = _key(o, "location", [(1, (0, 0, 0)), (f(.4), (0, y * .5, 0)), (f(.8), (0, y, 0))] + [(f(.8 + 3.7 * i / 8), (x * weich(i / 8), y, 0)) for i in range(1, 9)], o.name + "_weg"); q = o.name.split("_")[-1]; [_nla(o, c, act) for c in [o.name + "_auf"] + ({"L1": ["Schiebewaende_links_auf"], "R1": ["Schiebewaende_rechts_auf"]}.get(q, []))]; o.location = (0, 0, 0)
    for n, G, L in B.T["klappen"]:
        for o in G: r = o.rotation_euler[2]; act = _key(o, "rotation_euler", [(f(1.6 * i / 6), (math.radians(FA.AUF) * weich(i / 6), 0, r)) for i in range(7)], o.name + "_dreh"); [_nla(o, c, act) for c in (n + "_Klappen_auf", "Klappen_auf")]; o.rotation_euler = (0, 0, r)
        act = bpy.data.actions.new(L.name + "_sinken"); (L.animation_data or L.animation_data_create()).action = act
        for i in range(11): u = i / 10; L.scale = (1, 1, max(.015, 1 - weich(u) * .985)); L.keyframe_insert("scale", frame=f(.5 + 4.5 * u))
        [_nla(L, c, act) for c in (n + "_Klappen_auf", "Klappen_auf")]; L.scale = (1, 1, 1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--art", default="db", choices=list(ZU.ZUEGE)); ap.add_argument("--blend"); ap.add_argument("--glb"); ap.add_argument("--ohne-fst", action="store_true"); ap.add_argument("--nur"); a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]); leeren()
    root, TL, B = baue_zug(a.art, not a.ohne_fst, [int(q) for q in a.nur.split(",")] if a.nur else None); LK.bewegungen(TL); bewegungen(B); sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = 6 * FPS; sc.frame_set(1)
    ob = [o for o in bpy.data.objects if o.type == "MESH"]; dr = {o.data.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob}; print("Länge:", root["laenge"], "Dreiecke:", sum(dr[o.data.name] for o in ob), "in der Datei:", sum(dr.values()), "Zeichenaufrufe:", sum(len(o.data.materials) for o in ob), "Objekte:", len(bpy.data.objects), "Netze:", len(dr), flush=True); print(sorted(((v, k) for k, v in dr.items()), reverse=True)[:16])
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: os.makedirs(os.path.dirname(os.path.abspath(a.glb)), exist_ok=True); exportiere(a.glb, root); print("exportiert", a.glb, os.path.getsize(a.glb) // 1024, "KiB", flush=True)


if __name__ == "__main__": main()
