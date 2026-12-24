"""Schilder des Talent 2 (dünne Flächen 2,5 mm über dem Lack), Zugzielanzeigen vorn und seitlich, Fahrgastbildschirme.
Lagen nach Foto 442 270 (rechte Seite, Front) und der Zeichnung 3442 (Klassenschilder); s = Abstand hinter der Kupplungsebene bzw. dem Übergang."""
import math
import numpy as np

import flaechen442 as FL
import bau
from bau import MeshBuilder
import beschriftung442 as BH
import masse442 as MA
import material442 as MT
import wagen442 as WA

OFF = 0.0025


class Schilder:
    def __init__(self, M, wagen, innen=True):
        self.M = M; self.wagen = wagen; A, self.masse = BH.baue_atlas(wagen); self.F = A.felder; self.mat = bau.image_material("Schilder", bau.image_from_pil("Schilder", A.img), rough=0.36, alpha_mode="BLEND", coat=0.35); L = MT.LICHTER
        self.ziel = bau.image_material("Zugziel", bau.image_from_pil("Zugziel", BH.zugziel_bild(MA.ZIELE)), rough=0.35, emit_strength=L["Zugziel"][1]); self.zeilen = 2 * len(MA.ZIELE)
        if innen:
            import innenbilder442 as IB
            t, self.sp, self.ze = IB.fahrgastinfo(MA.ZIELE); self.tft = bau.image_material("Licht_Fahrgastinfo", bau.image_from_pil("Fahrgastinfo", t), rough=0.25, emit_strength=L["Licht_Fahrgastinfo"][1]); B, self.masse_i = IB.baue_innenatlas(); self.F_i = B.felder; self.mat_i = bau.image_material("Schilder innen", bau.image_from_pil("Schilder_innen", B.img), rough=0.4, alpha_mode="CLIP"); self.mat_i.use_backface_culling = True          # Zeichen auf Glas nur von vorn sichtbar

    def extras(self):
        d = dict(zugziele=[f"{l} {z}".strip() for l, z, _, _ in MA.ZIELE], zugziel_ueber=[u for _, _, u, _ in MA.ZIELE]); return d | (dict(fahrgastinfo_raster=[self.sp, self.ze], fahrgastinfo_halte=[[h for h, _ in hs] for _, _, _, hs in MA.ZIELE]) if hasattr(self, "sp") else {})

    # ------------------------------------------------------------------ Flächen
    def flach(self, mb, name, o, u, v, n, w=None, h=None, mat=None, feld=None):
        """Ebenes Schild: Mitte o, u nach rechts und v nach oben (Einheitsvektoren aus Sicht des Betrachters)."""
        W, H = (w, h) if w else self.masse[name]; o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); f = feld or self.F[name]; P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2])
        mb.add(P, [(0, 1, 2, 3)], mat or self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def innen(self, mb, name, o, u, v, n, k=1.0):
        w, h = self.masse_i[name]; self.flach(mb, None, o, u, v, n, w * k, h * k, self.mat_i, self.F_i[name])

    def bildschirm(self, mb, o, u, v, n, w, h):
        """Fahrgastinfo, Seite des ersten Ziels."""
        self.flach(mb, None, o, u, v, n, w, h, self.tft, (0.0008, 1 - 1 / self.ze + 0.0012, 1 / self.sp - 0.0008, 1 - 0.0012))

    @staticmethod
    def _raster(W, H, dx, dz):
        a = np.linspace(-W / 2, W / 2, max(2, int(W / dx) + 2)); b = np.linspace(-H / 2, H / 2, max(2, int(H / dz) + 2)); A, B = np.meshgrid(a, b, indexing="ij"); n = len(b); return A.ravel(), B.ravel(), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(a) - 1) for j in range(n - 1)]

    def _uv(self, f, A, B, W, H, flip):
        s = (A + W / 2) / W; s = 1 - s if flip else s; return np.stack([f[0] + s * (f[2] - f[0]), f[1] + (B + H / 2) / H * (f[3] - f[1])], 1)

    def seite(self, mb, name, w, side, s, z, b=None, h=None, off=OFF, mat=None, feld=None):
        """Schild auf der Seitenwand oder Kopfseite, Mitte (s, z); Text läuft für den Betrachter von links nach rechts."""
        W, H = self.masse[name] if name else (b, h)
        if b and name: H, W = H * b / W, b
        x = w.f(s); kopf = w.end and s - W / 2 < MA.S_KOPF; A, B, F = self._raster(W, H, 0.06 if kopf else 0.30, 0.05); X, Z = x + A, z + B; S = FL.Seite(side, w.end); P, N = S.place(X, Z, off), S.normal(X, Z)
        if kopf:
            k = X > MA.xe(MA.S_KOPF); K = FL.KopfSeite(side)
            if k.any(): P[k] = K.place(X[k], Z[k], off); N[k] = K.normal(X[k], Z[k])
        mb.add(P, F, mat or self.mat, normals=N, uvs=self._uv(feld or self.F[name], A, B, W, H, side > 0), flip_to=N)

    def front(self, mb, name, y, z, b=None, h=None, off=OFF, mat=None, feld=None):
        """Schild auf der Stirnfläche; Höhe h als Projektion auf die Senkrechte."""
        W, H = (b, h) if b else self.masse[name]; A, B, F = self._raster(W, H, 0.07 if name is None else 0.04, 0.04); V = FL.KopfVorn(); P, N = V.place(y + A, z + B, off), V.normal(y + A, z + B); mb.add(P, F, mat or self.mat, normals=N, uvs=self._uv(feld or self.F[name], A, B, W, H, False), flip_to=N)

    def _zielfeld(self, u, zeile=0):
        r = 1.0 / self.zeilen; e = 0.0002; return (u[0] + 0.0004, 1 - (zeile + 1) * r + e, u[1] - 0.0004, 1 - zeile * r - e)

    # ------------------------------------------------------------------ Wagen
    def baue(self, w, name, parent, coll=None):
        """Alle Schilder und Zielanzeigen eines Wagens als eigene Objekte unter dem Kastenknoten."""
        mb, zv = MeshBuilder(), MeshBuilder(); an = MA.ANZEIGE["end" if w.end else w.name]
        for side in (1, -1):
            (self._endwagen if w.end else self._mittelwagen)(mb, w, side)
            for q in w.fenster(side):
                if abs(q[4] - an) > 0.01: continue
                a = WA.anzeige_rechteck(q, side); self.seite(zv, None, w, side, (MA.X_V if w.end else MA.X_ME) - (a[0] + a[1]) / 2, (a[2] + a[3]) / 2, a[1] - a[0], a[3] - a[2], -0.0350, self.ziel, self._zielfeld(BH.FELD_SEITE))
        if w.end:
            y, u, o = MA.DB_FELD; self.front(mb, "db_front", 0.0, (u + o) / 2, 2 * y, o - u); y, u, o = MA.NUMMER; self.front(mb, "nr_" + w.name, 0.0, (u + o) / 2 - 0.001, 2 * y + 0.006, (o - u) * 1.19); self.front(mb, "bombardier", -0.467, 2.356, 0.215, 0.025, off=0.0012); self.front(mb, "enfs", 0.530, 2.460, off=0.0012)
            zf = [q[1] for q in MA.ANZEIGE_FELD]; self.front(zv, None, 0.0, sum(zf) / 2, BH.VORN[0] * 0.008, BH.VORN[1] * 0.008, -0.0485, self.ziel, self._zielfeld(BH.FELD_VORN)); self._deckel(mb)
        mb.build(name + "_Schilder", coll, parent); o = zv.build(name + "_Zugziel", coll, parent); o["zugziel_zeilen"] = self.zeilen; return o

    def _deckel(self, mb):
        """Warnschilder auf dem Klappdeckel des Kontaktkastens."""
        e = np.array([-0.62, 0, 0.785]); e /= np.linalg.norm(e); n = np.cross((0, 1, 0), e); o = np.array([MA.X_V - 0.130, 0.003, MA.Z_KUPPLUNG + 0.232 + 0.048]) + e * 0.042 + n * 0.0115; self.flach(mb, "schaku", o, (0, 1, 0), e, n, 0.38, 0.055)

    def _endwagen(self, mb, w, side):
        sd = lambda n, s, z, **a: self.seite(mb, n, w, side, s, z, **a)
        if w.erste:
            sd("bahnland", 1.960, 1.325, b=0.345); sd("klasse1", 6.4825, 2.390); self.seite(mb, None, w, side, 6.475, 3.052, 4.150, 0.090, mat=self.M["gelb"], feld=(0, 0, 1, 1))
        else: sd("nvs", 2.085, 1.300, b=0.430); sd("wappen", 1.725, 1.318)
        links = side > 0; sd("regio", 7.425 if links else 7.650, 1.527, b=1.358); sd("ftx", 8.674 if links else 6.404, 1.237); sd("abstossen", 8.840, 0.690); sd("klasse2", 8.570, 2.390); sd("klasse2", 15.2565, 1.960); sd("rad", 13.175, 2.330, b=0.400); sd("uic_" + w.name, 16.350, 1.090); sd("trennen", 19.250, 1.020); sd("blitz", 19.500, 1.030, b=0.075); sd("hebemarke", 6.350, 0.480); sd("hebemarke", 17.650, 0.480)

    def _mittelwagen(self, mb, w, side):
        sd = lambda n, s, z, **a: self.seite(mb, n, w, side, s, z, **a)
        if w.wc: sd("klasse2", 9.035, 1.960); sd("rolli", 11.120, 2.330); sd("rad", 13.190, 2.330, b=0.400); u = 7.000
        else: sd("klasse2", 7.065, 1.960); sd("rad", 4.985, 2.330, b=0.400); u = 9.200
        sd("uic_" + w.name, u, 1.090); sd("hebemarke", 2.480, 0.480); sd("hebemarke", 13.620, 0.480)
        for s in (0.560, 15.540): sd("trennen", s, 1.020)
