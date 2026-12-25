"""Schilder und Zugzielanzeigen der Doppelstockwagen: dünne Flächen 2,5 mm über dem Lack.

Lage auf der Seitenwand: u = Abstand von der Wagenmitte nach rechts aus Sicht des Betrachters, z = Höhe; gemessen in den entzerrten
Fotos (README). Damit liest sich jede Anschrift auf beiden Seiten von links nach rechts."""
import numpy as np

import flaechendo as FL
import bau
import beschriftungdo as BD
import innenbilder as IB
import massedo as MA
import materialhc as MH

OFF = .0025
ZIELE = [("RE19", "Sonneberg Hbf"), ("RE19", "Nürnberg Hbf"), ("RE19", "Coburg"), ("RE29", "Erfurt Hbf"), ("", ""), ("", "Nicht einsteigen")]          # Reihenfolge wie an der Lok
LED = .0095                               # Punktabstand der Seitenanzeige
LED_V = (.0130, 3.452)                    # vorn: Punktabstand, Höhe der Mitte


class Schilder:
    def __init__(self, M, wagen, ziele=ZIELE):
        A, self.masse = BD.baue_atlas(wagen); self.F = A.felder; self.n = len(ziele); self.ziele = ziele; self.mat = bau.image_material("Dosto Schilder", bau.image_from_pil("Dosto_Schilder", A.img), rough=.36, alpha_mode="CLIP", coat=.35)
        self.ziel = bau.image_material("Zugziel Wagen", bau.image_from_pil("Zugziel_Wagen", BD.zugziel_bild(ziele)), rough=.35, emit_strength=MH.LICHTER["Zugziel"][1])
        B, self.masse_i = IB.baue_innenatlas(); self.F_i = B.felder; self.mat_i = bau.image_material("Dosto Schilder innen", bau.image_from_pil("Dosto_Schilder_innen", B.img), rough=.4, alpha_mode="CLIP")

    def innen(self, mb, name, o, u, v, n=None, k=1.0):
        """Schild aus dem Innenatlas: Mitte o, u nach rechts und v nach oben aus Sicht des Betrachters."""
        W, H = self.masse_i[name]; o, u, v = (np.asarray(q, float) for q in (o, u, v)); self._flaeche(mb, FL.Ebene(o, u, v), 0.0, 0.0, None, (W * k, H * k), 0.0, self.mat_i, self.F_i[name], 1, 9)

    def anzeige_innen(self, mb, o, u, w, h):
        """Leuchtpunktanzeige im Fahrgastraum, Bildzeile des ersten Ziels."""
        e = .0006; r = 1 / self.n; self._flaeche(mb, FL.Ebene(np.asarray(o, float), np.asarray(u, float), np.array([0, 0, 1.0])), 0.0, 0.0, None, (w, h), 0.0, self.ziel, (BD.FELD_SEITE[0], 1 - r * BD.HOCH_SEITE + e, BD.FELD_SEITE[1], 1 - e), 1, 9)

    # ------------------------------------------------------------------ Flächen
    @staticmethod
    def _raster(W, H, dx, dz):
        a = np.linspace(-W / 2, W / 2, max(2, int(W / dx) + 2)); b = np.linspace(-H / 2, H / 2, max(2, int(H / dz) + 2)); A, B = np.meshgrid(a, b, indexing="ij"); n = len(b); return A.ravel(), B.ravel(), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(a) - 1) for j in range(n - 1)]

    def _flaeche(self, mb, S, a, z, name, k, off, mat, feld, m, dx, dz=9):
        """Schild auf der Fläche S, Mitte (a, z); m = +1: die erste Koordinate läuft für den Betrachter nach rechts."""
        W, H = self.masse[name] if name else k; W, H = (W * k, H * k) if name else (W, H); f = feld or self.F[name]; A, B, F = self._raster(W, H, dx, dz); P, N = S.place(a + m * A, z + B, off), S.normal(a + m * A, z + B)
        mb.add(P, F, mat or self.mat, normals=N, uvs=np.stack([f[0] + (A / W + .5) * (f[2] - f[0]), f[1] + (B / H + .5) * (f[3] - f[1])], 1), flip_to=N)

    def seite(self, mb, side, u, z, name=None, k=1.0, off=OFF, mat=None, feld=None):
        """Schild auf der Seitenwand; am Steuerwagen ab X_K auf dem Kopf."""
        x = -side * u; kopf = x > MA.X_K; S = FL.KopfSeite(side) if kopf else FL.Seite(side); self._flaeche(mb, S, x, z, name, k, off, mat, feld, -side, .08 if kopf else 9, .08 if kopf or z > MA.Z_BOGEN else 9)

    def front(self, mb, y, z, name=None, k=1.0, off=OFF, mat=None, feld=None): self._flaeche(mb, FL.KopfVorn(), y, z, name, k, off, mat, feld, 1, .05, .05)

    def flach(self, mb, name, o, u, v, k=1.0):
        """Ebenes Schild: Mitte o, u nach rechts, v nach oben."""
        o, u, v = (np.asarray(q, float) for q in (o, u, v)); self._flaeche(mb, FL.Ebene(o, u, v), 0.0, 0.0, name, k, 0.0, None, None, 1, 9)

    # ------------------------------------------------------------------ Türblatt
    def tuer(self, mb, t, side, teil):
        """Zeichen auf einem Türblatt (im Netz des Blatts)."""
        c = -side * (t[0] + t[1]) / 2; S = lambda u, z, n, off=-.0015: self.seite(mb, side, c + u, z, n, off=off)
        if teil == side: S(-.430, .957, "tuerfuss"); S(-.095, 1.667, "tuerzeichen", -.0005)
        else: S(.095, 1.672, "tuerwarnung", -.0012)

    # ------------------------------------------------------------------ Zugziel
    def zugziel(self, mb, w):
        """Leuchtfelder: seitlich beide, am Steuerwagen auch vorn; Bildzeile 0 = erstes Ziel."""
        e = .0006; r = 1 / self.n; f = MA.ANZEIGE_FELD
        for side in (1, -1): self.seite(mb, side, 0.0, (f[2] + f[3]) / 2, None, (BD.SEITE[0] * LED, BD.SEITE[1] * LED), -.0150, self.ziel, (BD.FELD_SEITE[0], 1 - r * BD.HOCH_SEITE + e, BD.FELD_SEITE[1], 1 - e))
        if w.steuer:
            V = FL.KopfVorn(); p, zm = LED_V; W, H = BD.VORN[0] * p, BD.VORN[1] * p; o = V.place(np.array([0.0]), np.array([zm]), -.052)[0]; oben, unten = (V.place(np.array([0.0]), np.array([zm + s * H / 2]), -.052)[0] for s in (1, -1)); v = (oben - unten) / np.linalg.norm(oben - unten)
            self._flaeche(mb, FL.Ebene(o - [.030, 0, 0], (0, 1, 0), v), 0.0, 0.0, None, (W, H), 0.0, self.ziel, (BD.FELD_VORN[0], 1 - r + e, BD.FELD_VORN[1], 1 - e), 1, 9)

    # ------------------------------------------------------------------ Wagen
    def baue(self, mb, w):
        """Alle Anschriften eines Wagens."""
        for side in (1, -1): self._seite(mb, w, side)
        for e in ((-1,) if w.steuer else (1, -1)): self._stirn(mb, w, e)
        if w.steuer: self._front(mb, w)

    def _seite(self, mb, w, side):
        S = lambda u, z, n, k=1.0: self.seite(mb, side, u, z, n, k); st = w.steuer
        S(-side * 2.092 if st else 2.092, 2.542, "regio")          # am Steuerwagen auf beiden Seiten vor der Wagenmitte
        for s in (1, -1):          # Klassen neben den Türen, auf der wagenmittigen Seite
            S(s * 5.857, 1.619, "klasse2")
            if w.erste: S(s * 5.880, 2.504, "klasse1")
        vorn = -side          # Seite des Führerstands aus Sicht des Betrachters
        if st: S(vorn * 4.880, 2.470, "rad")
        elif w.erste and side > 0: S(-4.900, 2.445, "rad_text")
        elif not w.erste and side > 0: S(4.865, 2.500, "rad")
        # Streifen auf der dunkelgrauen Schürze
        z = .684; S(-5.610, .672, "tuernr"); S(-3.700, z - .012, "uic_" + w.nummer); S(-2.080, z - .012, "brems_" + w.typ); S(-.630, z, "heimat"); S(.065, z - .004, "rev"); S(1.030, z, "orange"); S(1.945, z, "masse_st" if st else "masse"); S(2.450, z, "daten_" + w.typ.replace(".", "")); S(3.640, .682, "leer"); S(3.950, .684, "klein"); S(4.190, .688, "zettel", 1.24); S(4.410, .686, "verbot", 1.28); S(4.670, .684, "magnet"); S(5.350, .925, "notgriff")
        for e in (1, -1):          # e = +1: vordere Wagenecke; q = u-Richtung der Ecke
            c, q = w.ecke(side, e), -side * e
            if c == "S": self._ecke_s(mb, side, q); continue
            for x in (8.965, 11.415): S(q * x, 1.026, "anheben")
            S(q * 9.330, 1.048, "hersteller")
            P = lambda x, y, z, n, k=1.0: self.flach(mb, n, (-side * q * x, side * y, z), (-side, 0, 0), (0, 0, 1), k)          # auf Kästen unter dem Rahmen
            if c == "C": P(12.165, 1.2175, .712, "c2"); P(12.165, 1.2175, .628, "blitz", .78); P(12.695, 1.2575, .806, "kabel", .72); S(q * 12.740, 1.330, "batterie"); S(q * 12.810, 2.310, "blitz"); S(q * 12.925, 2.300, "h4a1", .72); S(q * 12.590, 1.041, "lastfeld", .92); S(q * 11.935, 1.018, "kc")
            else: P(12.860, 1.2385, .828, "blitz", .85); S(q * 11.970, 1.010, "fahrwerk", .85)

    def _ecke_s(self, mb, side, q):
        """Ecke am Führerstand: Rollstuhlzeichen, Schild der Region, Anhebestellen, Warndreiecke."""
        S = lambda u, z, n, k=1.0: self.seite(mb, side, q * u, z, n, k)
        for x in (8.965, 11.415): S(x, 1.026, "anheben")
        S(9.330, 1.048, "hersteller"); S(8.423, 1.433, "rollstuhl"); S(12.960, .795, "blitz", .80)
        if side > 0: self.linie(mb, side)

    def linie(self, mb, side):
        """Blaues Linienschild unter dem Seitenfenster des Führerstands."""
        self._flaeche(mb, FL.KopfSeite(side), 11.745, 1.750, "linienschild", 1.0, OFF, None, None, -side, .06, .06)

    def _stirn(self, mb, w, e):
        """Kleine Hinweise an der Stirnwand des Übergangsendes."""
        x = e * (MA.X_E + .003); u = np.array([0.0, float(e), 0.0]); v = (0, 0, 1.0); self.flach(mb, "stirn", (x, -e * 1.190, 1.780), u, v); self.flach(mb, "zugheizung", (x, e * 1.200, 2.560), u, v); self.flach(mb, "blitz", (x, -e * 1.190, 2.560), u, v, .85)

    def _front(self, mb, w):
        self.front(mb, 0.0, MA.DB_FRONT[0], "db_front")
