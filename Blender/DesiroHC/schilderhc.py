"""Schilder des Desiro HC (dünne Flächen 2,5 mm über dem Lack) und die Zugzielanzeigen vorn und an den Seiten.

Lagen aus den Fotos 4462 505 (Endwagen A links), 1462 031 (Endwagen B links), 4462 003/005 (Endwagen B rechts) und der
Seitenzeichnung der DB-Steckbriefe; xd = Abstand von der Bugspitze, xm = Abstand vom vorderen Ende des Mittelwagens.
"""
import math
import numpy as np

import bau
from bau import MeshBuilder
import beschriftunghc as BH
import flaechenhc as FL
import innenbilder as IB
import kopfhc as KF
import massehc as MA
import materialhc as MT

OFF = 0.0025
FELD = (0.267, 0.029, 0.029)          # Rand des LED-Feldes in der Seitenanzeige


class Schilder:
    def __init__(self, M, wagen):
        self.M = M; self.wagen = wagen; A, self.masse = BH.baue_atlas(wagen); self.F = A.felder; self.mat = bau.image_material("Schilder", bau.image_from_pil("Schilder", A.img), rough=0.36, alpha_mode="CLIP", coat=0.35); L = MT.LICHTER
        self.ziel = bau.image_material("Zugziel", bau.image_from_pil("Zugziel", BH.zugziel_bild(MA.ZIELE)), rough=0.35, emit_strength=L["Zugziel"][1]); self.zeilen = 2 * len(MA.ZIELE)
        t, self.sp, self.ze = IB.fahrgastinfo(MA.ZIELE); self.tft = bau.image_material("Licht_Fahrgastinfo", bau.image_from_pil("Fahrgastinfo", t), rough=0.25, emit_strength=L["Licht_Fahrgastinfo"][1]); B, self.masse_i = IB.baue_innenatlas(); self.F_i = B.felder; self.mat_i = bau.image_material("Schilder innen", bau.image_from_pil("Schilder_innen", B.img), rough=0.4, alpha_mode="CLIP")

    def extras(self):
        return dict(zugziele=[f"{l} {z}".strip() for l, z, _, _ in MA.ZIELE], zugziel_ueber=[u for _, _, u, _ in MA.ZIELE], fahrgastinfo_raster=[self.sp, self.ze], fahrgastinfo_halte=[[h for h, _ in hs] for _, _, _, hs in MA.ZIELE])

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

    @staticmethod
    def _raster(W, H, dx, dz):
        a = np.linspace(-W / 2, W / 2, max(2, int(W / dx) + 2)); b = np.linspace(-H / 2, H / 2, max(2, int(H / dz) + 2)); A, B = np.meshgrid(a, b, indexing="ij"); n = len(b); return A.ravel(), B.ravel(), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(a) - 1) for j in range(n - 1)]

    def _uv(self, f, A, B, W, H, flip):
        s = (A + W / 2) / W; s = 1 - s if flip else s; return np.stack([f[0] + s * (f[2] - f[0]), f[1] + (B + H / 2) / H * (f[3] - f[1])], 1)

    def seite(self, mb, name, w, side, d, z, b=None, h=None, off=OFF, mat=None, feld=None):
        """Schild auf Seitenwand oder Kopfseite, Mitte (d = xd bzw. xm, z); Text läuft für den Betrachter von links nach rechts."""
        W, H = self.masse[name] if name else (b, h)
        if b and name: H, W = H * b / W, b
        x = w.f(d); kopf = w.art == "end" and d - W / 2 < MA.X_KOPF; A, B, F = self._raster(W, H, 0.06 if kopf else 0.30, 0.05); X, Z = x + A, z + B; S = FL.Seite(side); P, N = S.place(X, Z, off), S.normal(X, Z)
        if kopf:
            k = X > MA.xe(MA.X_KOPF); K = FL.KopfSeite(side)
            if k.any(): P[k] = K.place(X[k], Z[k], off); N[k] = K.normal(X[k], Z[k])
        mb.add(P, F, mat or self.mat, normals=N, uvs=self._uv(feld or self.F[name], A, B, W, H, side > 0), flip_to=N)

    def front(self, mb, name, y, z, b=None, h=None, off=OFF, mat=None, feld=None):
        W, H = self.masse[name] if name else (b, h); A, B, F = self._raster(W, H, 0.07 if name is None else 0.04, 0.04); V = FL.KopfVorn(); P, N = V.place(y + A, z + B, off), V.normal(y + A, z + B); mb.add(P, F, mat or self.mat, normals=N, uvs=self._uv(feld or self.F[name], A, B, W, H, False), flip_to=N)

    def _zielfeld(self, u, zeile=0):
        r = 1.0 / self.zeilen; e = 0.0002; return (u[0] + 0.0004, 1 - (zeile + 1) * r + e, u[1] - 0.0004, 1 - zeile * r - e)

    # ------------------------------------------------------------------ Wagen
    def baue(self, w, name, parent, coll=None):
        """Alle Schilder und Zielanzeigen eines Wagens als eigene Objekte unter dem Kastenknoten."""
        mb, zv = MeshBuilder(), MeshBuilder()
        for side in (1, -1):
            (self._endwagen if w.art == "end" else self._mittelwagen)(mb, w, side)
            for x0, x1, z0, z1 in w.anzeigen(side): self.seite(zv, None, w, side, (MA.X_V if w.art == "end" else MA.X_ME) - (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 2 * FELD[0], z1 - z0 - FELD[1] - FELD[2], -0.011, self.ziel, self._zielfeld(BH.FELD_SEITE))
        if w.art == "end":
            self.front(mb, "db_front", 0.0, 1.729); self.front(mb, "nr_" + w.name, 0.0, 1.5195); m = KF.MATRIX; self.front(zv, None, 0.0, (m[1] + m[3]) / 2, m[2] - m[0], m[3] - m[1], -0.043, self.ziel, self._zielfeld(BH.FELD_VORN)); self._kontaktkasten(mb)
        mb.build(name + "_Schilder", coll, parent); o = zv.build(name + "_Zugziel", coll, parent); o["zugziel_zeilen"] = self.zeilen; return o

    def _kontaktkasten(self, mb):
        """Schilder auf der gerundeten Stirn des Kontaktkastens über der Kupplung."""
        W, H = self.masse["schaku"]; f = self.F["schaku"]; zk = MA.Z_KUPPLUNG + 0.245; a = np.radians(np.linspace(22, 92, 8)); X = lambda d: MA.X_KUPPLUNG + d; P, N, U = [], [], []
        for i, t in enumerate(a):
            n = np.array([math.sin(t) / 0.055, 0, math.cos(t) / 0.048]); n /= np.linalg.norm(n); p = np.array([X(-0.02) + 0.055 * math.sin(t), 0.003, zk + 0.048 * math.cos(t)]) + n * 0.002
            for y, u in ((-W / 2, f[0]), (W / 2, f[2])): P.append(p + [0, y, 0]); N.append(n); U.append([u, f[3] + (f[1] - f[3]) * i / (len(a) - 1)])
        mb.add(np.array(P), [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(a) - 1)], self.mat, normals=np.array(N), uvs=np.array(U), flip_to=np.array(N))

    def _endwagen(self, mb, w, side):
        A = w.name == "A"; wc = not A and side == MA.WC_SEITE[w.typ]; q = "L" if side > 0 else "R"; k = "1" if A else "2"; sd = lambda n, d, z, **a: self.seite(mb, n, w, side, d, z, **a)
        # Gruppe hinter dem Führerstand: für den Betrachter immer „Bahnland Bayern“ links, „Freistaat Thüringen“ rechts
        g = lambda d: d if side > 0 else 5.02 - d
        sd("wir_fahren", g(2.425), 2.195); sd("bahnland", g(2.045), 1.8505); sd("freistaat", g(2.851), 1.8675); sd(f"klasse{k}k", 3.964, 2.3715)
        # Schriftzug, DB-Zeichen, Klassen zwischen den Türen
        z = 2.7505
        if wc and w.typ == 4462: sd("db_seite", 16.800, 2.7635); sd("fte", 14.100, 2.3355); zw = (11.720, 15.950)
        else: sd("db_seite", 10.013, 2.7635); sd("fte", 12.315, z); zw = (10.836, 15.245 if wc else 15.915)
        sd(f"klasse{k}", zw[0], 1.917); sd("klasse2", zw[1], 1.917 if not wc else 1.937); sd("rad", 18.835, 3.395)
        if not A: sd("rolli", 7.895, 3.420)
        # Anschriften auf dem hellen Band
        if wc and w.typ == 1462: sd("uic_" + w.name, 13.290, 0.753); sd("wc", 14.190, 0.722); sd("bogen", 16.855, 0.862); sd("bremse_kurz", 16.820, 0.752); sd("magnet", 10.700, 0.806); sd("bremse", 11.900, 0.806)
        elif wc: sd("uic_" + w.name, 11.475, 0.753); sd("wc", 12.560, 0.722); sd("bogen", 16.220, 0.862); sd("bremse_kurz", 16.220, 0.752); sd("magnet", 9.860, 0.806); sd("bremse", 14.750, 0.806); sd("heimat", 13.550, 0.812)
        else: sd("uic_" + w.name, 13.410, 0.753); sd("bogen", 16.880, 0.862); sd("bremse_kurz", 16.840, 0.752); sd("magnet", 11.000, 0.806); sd("bremse", 15.300, 0.806); sd("heimat", 12.250, 0.812)
        for c, a, b in ((4.006, 1, 2), (22.586, 3, 4)): sd(f"achse{a}{q}", c - 1.256, 1.119); sd(f"achse{b}{q}", c + 1.224, 1.119)
        sd("dz_ew", 3.640, 1.007); sd("lang", 4.560, 1.007); sd("siemens", 22.570, 1.007); sd("hebemarke_d", 20.440, 0.815)
        # Schürze und rote Fläche davor
        sd("seite_" + w.name, 1.500, 1.008); sd("feld2", 1.765, 0.858); sd("hebemarke", 1.585, 0.712); sd("hebemarke", 2.010, 0.838); sd("strich", 1.505, 0.6440); sd("strich", 2.020, 0.7845); sd("profil", 0.880, 0.765); sd("feld1", 1.055, 0.725)
        sd("feld_rot", 1.735, 1.555); sd("feld_rot", 1.440, 1.395, b=0.085); sd("klappe", 1.400, 1.485)
        sd("verbot", 25.320, 0.880); sd("trennen", 24.980, 0.880); sd("blitz", 25.330, 0.735, b=0.075); sd("strich", 24.400, 1.052)

    def _mittelwagen(self, mb, w, side):
        q = "L" if side > 0 else "R"; sd = lambda n, d, z, **a: self.seite(mb, n, w, side, d, z, **a)
        sd("db_seite", 13.639, 2.5845); sd("klasse2", 10.531, 1.591); sd("klasse2", 14.669, 1.591); sd("rad", 11.5665, 2.5995, b=0.653)
        sd("uic_" + w.name, 9.000, 0.805); sd("bogen", 16.450, 0.862); sd("bremse_kurz", 16.420, 0.752); sd("bremse", 13.000, 0.806); sd("heimat", 11.600, 0.812)
        for c, a, b in ((3.100, 1, 2), (22.100, 3, 4)): sd(f"achse{a}{q}", c - 1.180, 1.119); sd(f"achse{b}{q}", c + 1.180, 1.119)
        sd("dz_mw", 3.195, 1.000); sd("siemens", 22.005, 1.000); sd("hebemarke_d", 5.250, 0.815); sd("hebemarke_d", 19.950, 0.815)
        for d in (0.300, 24.900): sd("trennen", d, 0.880); sd("verbot", 0.480 if d < 1 else 24.720, 0.760)
