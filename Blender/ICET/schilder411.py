"""Schilder des ICE T auf der gewölbten Haut (dünne Flächen 1,5 mm über dem Lack): DB- und ICE-Zeichen, Namen, Nummern, Klassenziffern,
Zugzielanzeigen, Bildzeichen.  „Klimaschutz“ (Stecker und Schriftzug am grünen Streifen) ist ein eigenes, abschaltbares Teil,
ebenso das rote Streifenstück, das bei der Ausführung mit rotem Streifen an seine Stelle tritt."""
import json
import math
import os
import numpy as np
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
import shapely.affinity

import flaechen411 as FL
import masse411 as MA
import material411 as MT
import dach411 as DA
import bau
from bau import MeshBuilder
import beschriftung411 as BE
import innenbilder411 as IB
from flaechen411 import region, XN

OFF = 0.0015
KEIN = np.array([])
ICE = {k: Polygon(v).buffer(0) for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ice_zeichen.json"))).items()}
ICE_B = 1.3463                                         # Breite des Schriftzugs in der Zeichnung


def _pil(n, im): return bau.image_from_pil(n, im)


class Schilder:
    def __init__(self, M, W):
        self.M, self.W = M, W; A, self.masse = BE.baue_atlas(W); self.F = A.felder; self.mat = bau.image_material("Schilder", _pil("Schilder", A.img), rough=0.32, alpha_mode="BLEND", coat=0.4)
        self.ziel = bau.image_material("Zugziel", _pil("Zugziel", BE.zugziel_bild(W)), rough=0.30, emit_strength=MT.LICHTER["Zugziel"][1]); self.zeilen = len(BE.ZIELE)

    # ------------------------------------------------------------------ Flächen
    def flach(self, mb, name, o, u, v, n, w=None, h=None, mat=None, feld=None):
        """Ebenes Schild: Mitte o, u nach rechts und v nach oben aus Sicht des Betrachters."""
        W, H = (w, h) if w else self.masse[name]; o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); f = feld or self.F[name]; P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2])
        mb.add(P, [(0, 1, 2, 3)], mat or self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def seite(self, mb, name, w, side, x, z, off=OFF, b=None, h=None, mat=None, feld=None, k=1.0):
        """Schild auf der Seitenwand, Mitte (x, z) in Wagenkoordinaten; der Text läuft für den Betrachter von links nach rechts."""
        W, H = (b, h) if b else [q * k for q in self.masse[name]]; kopf = w.end and x + W / 2 > XN - FL.S_ROHR; m = max(2, int(W / (0.08 if kopf else 9.0)) + 2); n = max(2, int(H / 0.09) + 2); a, c = np.meshgrid(np.linspace(-W / 2, W / 2, m), np.linspace(-H / 2, H / 2, n), indexing="ij"); a, c = a.ravel(), c.ravel(); X, Z = x + a, z + c; S = FL.Seite(side, w.end); P, N = S.place(X, Z, off), S.normal(X, Z); f = feld or self.F[name]; s = (a + W / 2) / W; s = 1 - s if side > 0 else s
        mb.add(P, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(m - 1) for j in range(n - 1)], mat or self.mat, normals=N, uvs=np.stack([f[0] + s * (f[2] - f[0]), f[1] + (c + H / 2) / H * (f[3] - f[1])], 1), flip_to=N)

    def front(self, mb, name, y, z0, z1, b):
        """Schild auf dem Bug (Mitte y, Höhen z0 bis z1), Leserichtung von vorn."""
        a, c = np.meshgrid(np.linspace(-b / 2, b / 2, 7), np.linspace(0, 1, 6), indexing="ij"); a, c = a.ravel(), c.ravel(); K = FL.KopfVorn(); P, N = K.place(y + a, z0 + c * (z1 - z0), OFF), K.normal(y + a, z0 + c * (z1 - z0)); f = self.F[name]
        mb.add(P, [(i * 6 + j, (i + 1) * 6 + j, (i + 1) * 6 + j + 1, i * 6 + j + 1) for i in range(6) for j in range(5)], self.mat, normals=N, uvs=np.stack([f[0] + (a / b + 0.5) * (f[2] - f[0]), f[1] + c * (f[3] - f[1])], 1), flip_to=N)

    def _zeichen(self, mb, w, side, x, z0, k, mat):
        """ICE-Schriftzug als Fläche: linke untere Ecke für den Betrachter, k = Maßstab."""
        S = FL.Seite(side, w.end); g = lambda p: shapely.affinity.translate(shapely.affinity.scale(p, xfact=(k if side < 0 else -k), yfact=k, origin=(0, 0)), x + (ICE_B * k / 2) * (1 if side > 0 else -1), z0)
        for p in ICE.values(): region(mb, S, g(p), mat, KEIN, np.arange(z0 + 0.12, z0 + 2.0, 0.12), off=OFF)

    # ------------------------------------------------------------------ Wagen
    def baue(self, w, name, parent, coll=None):
        """Rückgabe dict(ziel=Objekt der Anzeigen, klima=Objekt, luecke=Objekt)."""
        M = self.M; mb, zv = MeshBuilder(), MeshBuilder(); out = {}; F = lambda i: ((SP + 0.0) / 6 + 0.0004, 1 - 1 / self.zeilen + 0.0004, (SP + 1.0) / 6 - 0.0004, 1 - 0.0004); SP = BE.SPALTEN.index(w.name) if w.name in BE.SPALTEN else 0
        for side in (1, -1):
            for i, x in enumerate(w.anzeigen):
                z = "1" if (w.klasse == (1,) or (w.klasse == (1, 2) and x > 0)) else "2"; self.seite(mb, "k" + z, w, side, x, 2.582); pl = BE.PLAETZE[w.name]; self.seite(mb, f"pl_{w.name}_{i if len(pl) > i and pl[i] else 0}", w, side, x, 2.094)
                S = FL.Seite(side, w.end); region(mb, S, box(x - 0.2205, 2.180, x + 0.2205, 2.412).difference(box(x - 0.189, 2.202, x + 0.189, 2.391)), M["rahmen_anzeige"], KEIN, KEIN, off=0.0008); self.seite(zv, None, w, side, x, 2.2965, 0.0010, 0.378, 0.189, self.ziel, F(0))
            (self._ende if w.end else self._mitte)(mb, w, side); self._tueren(mb, w, side)
        if w.end: self.front(mb, "db", 0.0, 1.506, 1.668, 0.285)
        self._dach(mb, w); mb.build(name + "_Schilder", coll, parent); o = zv.build(name + "_Zugziel", coll, parent) if zv.verts else None
        if o: o["zugziel_zeilen"] = self.zeilen
        out["ziel"] = o
        if w.end: out.update(self._klimaschutz(w, name, parent, coll))
        return out

    def _db(self, mb, w, side, x): self.seite(mb, "db", w, side, x, 1.631)

    def _ende(self, mb, w, side):
        x = MA.xe; self._db(mb, w, side, x(sum(MA.DB_EW) / 2)); s0, s1, z0, z1 = MA.ICE_S; self._zeichen(mb, w, side, x((s0 + s1) / 2), z0, 1.0, self.M["schriftgrau"]); self.seite(mb, "name", w, side, x(11.75), 2.952); self.seite(mb, "psst", w, side, x(6.02), 3.165, off=OFF + 0.0015); self.seite(mb, "wlan", w, side, x(9.085), 2.375); self.seite(mb, "aufkleber", w, side, x(10.079), 2.610, k=0.9)
        self.seite(mb, "nr_" + w.name, w, side, x(14.35), 1.090); self.seite(mb, "an_" + w.name, w, side, x(16.10), 1.105); [self.seite(mb, "dreieck", w, side, x(s), 1.135) for s in (7.60, 21.20)]; k = "1" if w.klasse == (1,) else "2"; self.seite(mb, "k" + k, w, side, x(26.30), 2.360, k=0.62); self.seite(mb, "ruhe", w, side, x(26.30), 2.170, k=0.7)
        if w.klasse == (1,): self.seite(mb, "gelb1", w, side, x(sum(MA.GELB_EW[:2]) / 2), 2.900, off=OFF + 0.0008)

    def _mitte(self, mb, w, side):
        self._db(mb, w, side, MA.DB_MW[w.name][0 if side > 0 else 1]); self.seite(mb, "nr_" + w.name, w, side, 0.0, 1.090); self.seite(mb, "an_" + w.name, w, side, -1.9 if side > 0 or w.name == "W3" else 1.9, 1.105); [self.seite(mb, "dreieck", w, side, x, 1.135) for x in (-6.90, 6.90)]
        if w.name == "W3":
            if side > 0: self.seite(mb, "bord_l", w, side, sum(MA.RESTAURANT_L) / 2, 1.631)
            else: self._zeichen(mb, w, side, -1.95, 1.910, 1.22 / 0.634, self.M["schriftgrau_hell"]); self.seite(mb, "bord_r", w, side, -2.00, 2.550, off=OFF + 0.0010)
            return
        d = 1 if w.name == "W2" else -1; f = [q[0] for q in w.fenster(side)]; f = sorted(f, key=lambda q: -d * q); f = [q for q in f if abs(q) < 10.0 and d * q < 5.6]; self.seite(mb, "aufkleber", w, side, f[0], 2.610, k=0.9); self.seite(mb, "wlan", w, side, d * 5.500, 2.375); self.seite(mb, "psst", w, side, d * (-8.9 if side > 0 else -8.7), 3.165, off=OFF + 0.0015)

    def _tueren(self, mb, w, side):
        """Bildzeichen zwischen Fensterband und Tür, kleine Felder unter dem Notgriff."""
        for t in w.tuer(side):
            d = t[3]; xg = t[0] - d * (t[1] / 2 + MA.TASTER); a = "rolli" if w.name == "W6" and abs(t[0]) < 9 else "rad" if w.name == "W4" and abs(t[0]) < 9 else "kind" if w.name == "W3" else None; self.seite(mb, "notgriff", w, side, xg, 1.395)
            for i, n in enumerate(["restaurant", "kind"] if w.name == "W3" else ["ruhe", "gepaeck"] if w.end else [a, "gepaeck"] if a else ["gepaeck"]): self.seite(mb, n, w, side, xg, 2.690 - 0.135 * i if w.name != "W3" or side > 0 else 3.040 - 0.135 * i)

    def _dach(self, mb, w):
        """Warnzeichen auf dem Dach."""
        D = DA.D; z = lambda y: DA.zr(y) + 0.003
        for a, b, k in DA.klappen(w):
            for x, y, n in ((a + 0.35, -0.42, "betreten"), (b - 0.35, 0.42, "betreten"), (a - 0.28, 0.0, "hoch")):
                c = np.array([(-0.07, -0.07), (0.07, -0.07), (0.07, 0.07), (-0.07, 0.07)]); P = D.place(x + c[:, 0], y + c[:, 1], 0.0030); f = self.F[n]; N = D.normal(x + c[:, 0], y + c[:, 1]); mb.add(P, [(0, 1, 2, 3)], self.mat, normals=N, uvs=np.array([[f[0], f[3]], [f[0], f[1]], [f[2], f[1]], [f[2], f[3]]]), flip_to=N)

    def _klimaschutz(self, w, name, parent, coll):
        """Grüner Stecker mit weißem Feld und Schriftzug; daneben das Streifenstück der roten Ausführung (Größe 0 = aus)."""
        k, r = MeshBuilder(), MeshBuilder(); x = MA.xe; zm = 1.631; s0 = MA.STREIFEN_EW["schild"][1]; G = np.arange(1.30, 2.0, 0.09)
        for side in (1, -1):
            S = FL.Seite(side, True); m = 7; bogen = lambda b0, b1, h: Polygon([(s0 + b0, zm - h), (s0 + b0, zm + h)] + [(s0 + b0 - (b0 - b1) * math.sin(q) ** 0.8, zm + h * math.cos(q)) for q in np.linspace(0.32, math.pi - 0.32, 17)]).buffer(-0.012).buffer(0.012, quad_segs=3)          # D-Form, flache Seite nach hinten
            aussen, innen = bogen(0.440, -0.020, 0.270), bogen(0.385, 0.055, 0.205); st = [box(s0 + 0.420, zm + d - 0.038, s0 + 0.610, zm + d + 0.038) for d in (0.122, -0.128)]; um = lambda g: shapely.affinity.scale(shapely.affinity.translate(g, -XN), xfact=-1, origin=(0, 0)); region(k, S, um(unary_union([aussen] + st).difference(innen)), self.M["streifen_kopf"], KEIN, G, off=OFF + 0.0006); region(k, S, um(innen), self.M["lack"], KEIN, G, off=OFF)
            a, b = MA.STREIFEN_EW["schild"]; self.seite(k, "klima", w, side, x((a + 0.10 + 1.39)), zm - 0.006, off=OFF + 0.0010); region(r, S, box(x(MA.STREIFEN_EW["luecke"][1]), MA.STREIF[0], x(MA.STREIFEN_EW["luecke"][0]), MA.STREIF[1]), self.M["streifen_rot"], KEIN, G, off=0.0006)
        ko = k.build(name + "_Klimaschutz", coll, parent); ko["ausfuehrung"] = "gruen"; lo = r.build(name + "_Streifen_Luecke", coll, parent); lo["ausfuehrung"] = "rot"; lo.scale = (0.0, 0.0, 0.0); return dict(klima=ko, luecke=lo)

    # ------------------------------------------------------------------ innen
    def innenstoffe(self, paare):
        """Tafeln, Reservierungsanzeigen (paare = alle Platzgruppen des Zuges) und Laufschrift."""
        L = MT.LICHTER; A, self.masse_i = IB.baue_innenatlas(); self.Fi = A.felder; self.mat_i = bau.image_material("Innenschilder", _pil("Innenschilder", A.img), rough=0.35, alpha_mode="MASK", coat=0.3); t, self.Fr = IB.reservierungen(sorted(set(paare))); self.mat_r = bau.image_material("Reservierung", _pil("Reservierung", t), rough=0.25, emit_strength=L["Licht_Reservierung"][1]); self.mat_l = bau.image_material("Laufschrift", _pil("Laufschrift", IB.laufschrift()), rough=0.30, emit_strength=L["Licht_Fahrgastinfo"][1])

    def _eben(self, mb, o, u, v, n, W, H, f, mat): o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2]); mb.add(P, [(0, 1, 2, 3)], mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def innen(self, mb, name, o, u, v, n, k=1.0): W, H = self.masse_i[name]; self._eben(mb, o, u, v, n, W * k, H * k, self.Fi[name], self.mat_i)

    def innenwand(self, mb, name, S, x, z, k=1.0):
        """Tafel auf der Seitenverkleidung S (Innenwand)."""
        n = -S.normal(x, z)[0]; v = np.array([0, 0, 1.0]) - n * n[2]; v /= np.linalg.norm(v); self.innen(mb, name, S.place(x, z, -.0022)[0], np.cross(v, n), v, n, k)

    def reservierung(self, mb, o, u, v, n, paar): self._eben(mb, o, u, v, n, *IB.RES, self.Fr[tuple(paar)], self.mat_r)

    def lauf(self, mb, o, u, v, n): k = 1 / len(BE.ZIELE); self._eben(mb, o, u, v, n, *IB.LAUF, (.0004, 1 - k + .0004, .9996, .9996), self.mat_l)

    def extras(self): return dict(zugziele=[f"{a} {b}".strip() for a, b, _, _ in BE.ZIELE], zugziel_ueber=[u for _, _, u, _ in BE.ZIELE])
