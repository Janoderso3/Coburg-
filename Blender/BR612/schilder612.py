"""Schilder der BR 612 (dünne Flächen 2,5 mm über dem Lack) und die Zugzielanzeigen. Lagen aus den Fotos Burgkunstadt
(612 480 und Gegenwagen), Erfurt (612 684), Dachrieden (612 148) und Singen (612 122), s = Abstand vom Übergang."""
import math
import numpy as np

import bau
from bau import MeshBuilder
import beschriftung612 as B6
import flaechen612 as FL
import kopf612 as KF
import masse612 as MA
import material612 as MT
import unterflur612 as UF

OFF = 0.0025
TYP_Y = 1.2072                 # Vorderseite der Dämpferkonsole am Drehgestell


class Schilder:
    def __init__(self, M, wagen):
        self.M = M; A, self.masse = B6.baue_atlas(wagen); self.F = A.felder; self.mat = bau.image_material("Schilder", bau.image_from_pil("Schilder", A.img), rough=0.36, alpha_mode="CLIP", coat=0.35); L = MT.LICHTER
        self.ziel = bau.image_material("Zugziel", bau.image_from_pil("Zugziel", B6.zugziel_bild(MA.ZIELE)), rough=0.3, emit_strength=L["Zugziel"][1])
        t, self.sp, self.ze = B6.fahrgastinfo(MA.ZIELE); self.tft = bau.image_material("Licht_Fahrgastinfo", bau.image_from_pil("Fahrgastinfo", t), rough=0.25, emit_strength=L["Licht_Fahrgastinfo"][1]); self.led = bau.image_material("Licht_Innenanzeige", bau.image_from_pil("Innenanzeige", B6.innenanzeige(MA.ZIELE)), rough=0.4, emit_strength=L["Licht_Innenanzeige"][1]); self.zeilen = 2 * len(MA.ZIELE)
        B, self.masse_i = B6.baue_innenatlas(); self.F_i = B.felder; self.mat_i = bau.image_material("Schilder innen", bau.image_from_pil("Schilder_innen", B.img), rough=0.4, alpha_mode="CLIP")

    def extras(self):
        voll = [f"{l} {z}".strip() for l, z, _, _ in MA.ZIELE]
        return dict(zugziele=voll, zugziel_ueber=[u for _, _, u, _ in MA.ZIELE], fahrgastinfo_raster=[self.sp, self.ze], innenanzeige_zeilen=self.zeilen, fahrgastinfo_halte=[[h for h, _ in hs] for _, _, _, hs in MA.ZIELE])

    # ------------------------------------------------------------------ Flächen
    def flach(self, mb, name, o, u, v, n, w=None, h=None, mat=None, feld=None):
        """Ebenes Schild: Mitte o, u nach rechts und v nach oben (Einheitsvektoren aus Sicht des Betrachters)."""
        W, H = (w, h) if w else self.masse[name]; o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); f = feld or self.F[name]; P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2])
        mb.add(P, [(0, 1, 2, 3)], mat or self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def innen(self, mb, name, o, u, v, n, k=1.0):
        """Schild aus dem Innenatlas, Größe mal k."""
        w, h = self.masse_i[name]; self.flach(mb, None, o, u, v, n, w * k, h * k, self.mat_i, self.F_i[name])

    def bildschirm(self, mb, o, u, v, n, w, h):
        """Fahrgastinfo, Seite des ersten Ziels."""
        self.flach(mb, None, o, u, v, n, w, h, self.tft, (0.0008, 1 - 1 / self.ze + 0.0012, 1 / self.sp - 0.0008, 1 - 0.0012))

    def laufschrift(self, mb, o, u, v, n, w, h):
        """Zweizeilige LED-Anzeige innen, Seite 0."""
        self.flach(mb, None, o, u, v, n, w, h, self.led, (0.001, 1 - 1 / self.zeilen + 0.0003, 0.999, 1 - 0.0003))

    def _netz(self, name, w, h, dx, dz, flip):
        W, H = self.masse[name]; W, H = (w or W), (h or (H if not w else H * w / W)); a = np.linspace(-W / 2, W / 2, max(2, int(W / dx) + 2)); b = np.linspace(-H / 2, H / 2, max(2, int(H / dz) + 2)); A, B = np.meshgrid(a, b, indexing="ij"); n = len(b); F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(a) - 1) for j in range(n - 1)]
        u0, v0, u1, v1, _ = self.F[name]; s = (A.ravel() + W / 2) / W; s = 1 - s if flip else s; return A.ravel(), B.ravel(), F, np.stack([u0 + s * (u1 - u0), v0 + (B.ravel() + H / 2) / H * (v1 - v0)], 1)

    def seite(self, mb, name, side, s, z, w=None, h=None, off=OFF):
        """Schild auf Seitenwand oder Kopfseite, Mitte (s, z); Text läuft für den Betrachter von links nach rechts."""
        A, B, F, uv = self._netz(name, w, h, 0.12, 0.06, side > 0); X, Z = MA.x(s) + A, z + B; S = FL.Seite(side); P, N = S.place(X, Z, off), S.normal(X, Z); k = X > MA.x(MA.S_KOPF)
        if k.any(): K = FL.KopfSeite(side, MA.X_K); P[k] = K.place(X[k], Z[k], off); N[k] = K.normal(X[k], Z[k])
        mb.add(P, F, self.mat, normals=N, uvs=uv, flip_to=N)

    def front(self, mb, name, y, z, w=None, h=None):
        A, B, F, uv = self._netz(name, w, h, 0.03, 0.03, False); V = FL.KopfVorn(MA.X_K); P, N = V.place(y + A, z + B, OFF), V.normal(y + A, z + B); mb.add(P, F, self.mat, normals=N, uvs=uv, flip_to=N)

    # ------------------------------------------------------------------ Zugzielanzeigen
    def zielflaeche(self, mb, o, u, v, n, w, h, zeile=0):
        """Anzeige mit Zeile zeile der Zieltextur (0 = erstes Ziel)."""
        r = 1.0 / self.zeilen; e = 0.0004; self.flach(mb, None, o, u, v, n, w, h, self.ziel, (0.001, 1 - (zeile + 1) * r + e, 0.999, 1 - zeile * r - e))

    def wagen(self, w, name, parent):
        """Alle Schilder und Zielanzeigen eines Wagens als eigene Objekte unter dem Kastenknoten."""
        mb, zv = MeshBuilder(), MeshBuilder(); A = w.name == "A"; self.front(mb, "db", 0.0, 1.619); self.front(mb, "nr_" + w.name, 0.0, 1.4325)
        for side in (1, -1):
            sd = lambda n, s, z, **k: self.seite(mb, n, side, s, z, **k); sd("regio_db", 13.04 if A else 13.25, 1.665); sd("klasse1" if A else "klasse2", 20.925, 2.585); sd("bahnland", 24.02, 1.755); sd("wlan", 22.68, 2.590); sd("g1", 24.475, 0.797); [sd(n, MA.L_WAGEN + q + 0.02 * side, 0.629) for n, q in zip(("hbl", "hll"), sorted(KF.SCHUERZEN_SCHLITZE))]
            sd("klasse2", 15.90 if side > 0 or A else 15.93, 2.585); sd("klasse2", 3.92 if A or side > 0 else 3.70, 2.585) if A or side > 0 else None; sd("klein_" + w.name, 21.85, 3.320)
            for s in (d + e for d in MA.S_DZ for e in (-0.565, 0.565)): sd("hebemarke", s, 1.020)
            if A: sd("rad", 2.975, 1.400); sd("mehrzweck", 2.94, 2.045)
            else: sd("wc", 1.665, 1.000)
            for k, s in enumerate((MA.S_TUER_V, MA.S_TUER_E)):          # Aufkleber der Türen gehören zum Türblatt
                t = self._tuer(parent, f"{name}_Tuer{k + 1}_{'L' if side > 0 else 'R'}"); tb = MeshBuilder(); e = s - MA.TUER_B / 2; self.seite(tb, "tuer_taste", side, e + 0.062, 1.640); self.seite(tb, "tuer_warnung", side, e + 0.150, 1.640)
                if A and k: self.seite(tb, "rolli", side, e + 0.53, 1.945)
                if t is not None: tb.localize(np.array(t.location)); tb.build(t.name + "_Aufkleber", None, t)
            self._tafel(mb, w, side)
            if A:          # Seitenanzeige unter dem letzten Fenster
                S = FL.Seite(side); a = lambda o: S.place(np.array([MA.x(2.95)]), np.array([1.8075]), o)[0]; n = S.normal(np.array([0.0]), np.array([1.8075]))[0]; self.zielflaeche(zv, a(-0.024), [-side, 0, 0], np.cross(n, [-side, 0, 0]), n, 1.000, 0.1187)
        self._front_anzeige(mb, zv)
        for n, o, u, v, nn in UF.tank_schilder(): self.flach(mb, n, o, u, v, nn)
        mb.build(name + "_Schilder", None, parent); o = zv.build(name + "_Zugziel", None, parent); o["zugziel_zeilen"] = self.zeilen; return o

    @staticmethod
    def _tuer(parent, name):
        return next((c for c in parent.children if c.name == name), None)

    def _tafel(self, mb, w, side):
        """Anschriftentafel auf dem hinteren Gerätekasten."""
        yo = float(FL.breite(0.88)) - 0.022; zk, zo = 0.600, 0.885; W, H = self.masse["tafel_" + w.name]; b = 2.09 if side > 0 else 1.72; h = H * b / W; s = 5.165 + b / 2; z = zo - 0.004 - h / 2; y = lambda q: yo - 0.018 * (zo - q) / (zo - zk) + 0.0042; v = np.array([0, side * (y(z + h / 2) - y(z - h / 2)), h]); v /= np.linalg.norm(v); u = np.array([-side, 0, 0.0]); self.flach(mb, "tafel_" + w.name, (MA.x(s), side * y(z), z), u, v, np.cross(u, v), b, h)

    def _front_anzeige(self, mb, zv):
        """Zugzielanzeige hinter der Frontscheibe: dunkles Gehäuse und Matrix (Foto Burgkunstadt: Text z 3,356 bis 3,499 m)."""
        V = FL.KopfVorn(MA.X_K); z0, z1 = 3.302, 3.538; p = V.surface(np.array([0.0, 0.0]), np.array([z0, z1])); v = p[1] - p[0]; H = np.linalg.norm(v); v = v / H; n = np.cross([0, 1.0, 0], v); o = p.mean(0) - n * 0.085; b = 1.80; h = b * 19 / 160; m = o + v * 0.012
        bau.add_box(mb, self.M["tafel"], (0.10, 1.94, H + 0.050), o - n * 0.056, rot=np.column_stack([n, [0, 1.0, 0], v]), r=0.008); self.zielflaeche(zv, m, (0, 1, 0), v, n, b, h)

    # ------------------------------------------------------------------ Drehgestell
    def drehgestell(self, mb):
        """Achsstand- und Typschild an beiden Längsträgern (Koordinaten des Drehgestells)."""
        for s in (1, -1): self.flach(mb, "achsstand", (0.95, s * 1.0935, 0.733), (-s, 0, 0), (0, 0, 1), (0, s, 0)); self.flach(mb, "typschild", (0.310, s * TYP_Y, 0.612), (-s, 0, 0), (0, 0, 1), (0, s, 0))
