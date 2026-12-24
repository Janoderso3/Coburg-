"""Schilder des VT 650 (dünne Flächen 2,5 mm über dem Lack), Frontanzeige und Seitenanzeigen.

Lagen nach dem entzerrten Foto 650 728; r = Vorzeichen von x nach rechts aus Sicht des Betrachters (+1 auf der Seite y < 0). Was auf
beiden Seiten gleich zu lesen ist, wird mit r gespiegelt gesetzt; die Anschriften am Langträger und die Klappe liegen dagegen auf
beiden Seiten an derselben Stelle des Wagens."""
import numpy as np

import flaechen650 as FL
import bau
import beschriftung650 as BE
import masse650 as MA
import material650 as MT
import wagen650 as WA
from bau import add_box

OFF = 0.0025
_KOPF = {1: FL.KopfSeite(1), -1: FL.KopfSeite(-1)}
_VORN = FL.KopfVorn()


class Schilder:
    def __init__(self, M, innen=False):
        self.M = M; A, self.masse = BE.baue_atlas(); self.F = A.felder; self.mat = bau.image_material("Schilder", bau.image_from_pil("Schilder", A.img), rough=0.36, alpha_mode="BLEND", coat=0.35); L = MT.MH.LICHTER
        self.ziel = bau.image_material("Zugziel", bau.image_from_pil("Zugziel", BE.zugziel_bild(MA.ZIELE)), rough=0.35, emit_strength=L["Zugziel"][1]); self.zeilen = 2 * len(MA.ZIELE)
        if innen:
            import innenbilder650 as IB
            t, self.sp, self.ze = IB.fahrgastinfo(MA.ZIELE); self.tft = bau.image_material("Licht_Fahrgastinfo", bau.image_from_pil("Fahrgastinfo", t), rough=0.25, emit_strength=L["Licht_Fahrgastinfo"][1]); B, self.masse_i = IB.baue_innenatlas(); self.F_i = B.felder; self.mat_i = bau.image_material("Schilder innen", bau.image_from_pil("Schilder_innen", B.img), rough=0.4, alpha_mode="CLIP"); self.mat_i.use_backface_culling = True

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

    def _auf(self, mb, karte, name, a, b, r, B=None, H=None, off=OFF, dx=0.30, dz=0.05, spiegeln=False):
        """Schild auf eine Karte legen: Mitte (a, b), r = Vorzeichen der ersten Koordinate nach rechts, B Breite in Metern."""
        w, h = self.masse[name]; k = B / w if B else 1.0; w, h = w * k, H or h * k; A = np.linspace(-w / 2, w / 2, max(2, int(w / dx) + 2)); C = np.linspace(-h / 2, h / 2, max(2, int(h / dz) + 2)); U, V = (q.ravel() for q in np.meshgrid(A, C, indexing="ij")); n = len(C); f = self.F[name]
        F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(A) - 1) for j in range(n - 1)]; P, N = karte.place(a + r * U, b + V, off), karte.normal(a + r * U, b + V); s = 0.5 + U / w * (-1 if spiegeln else 1); mb.add(P, F, self.mat, normals=N, uvs=np.stack([f[0] + s * (f[2] - f[0]), f[1] + (V + h / 2) / h * (f[3] - f[1])], 1), flip_to=N)

    def seite(self, mb, name, side, x, z, B=None, **a): self._auf(mb, WA.S_[side], name, x, z, -side, B, **a)

    def kopf(self, mb, name, side, x, z, B=None, **a): self._auf(mb, _KOPF[side], name, x, z, -side, B, dx=0.06, **a)

    def front(self, mb, name, y, z, B=None, **a): self._auf(mb, _VORN, name, y, z, 1, B, dx=0.08, **a)

    def _zielfeld(self, f, zeile=0):
        """Texturfeld einer Anzeige: f = (u0, u1, Anteil oben, Anteil unten) der Zeile."""
        r = 1.0 / self.zeilen; e = 0.00012; return (f[0] + 0.0004, 1 - (zeile + f[3]) * r + e, f[1] - 0.0004, 1 - (zeile + f[2]) * r - e)

    # ------------------------------------------------------------------ Kopf (für das Ende bei +x, das andere Ende ist gedreht)
    def baue_kopf(self, mbs):
        """Nummer, Vogel und Leitungszeichen vorn, Vogelschwarm und Schriftzug an den Seiten, Frontanzeige."""
        mb = mbs["schild"]
        f = lambda n, y, z, **a: self.front(mb, n, y, z, **a); f("nummer", -0.395, 1.738); f("vogel_dunkel", -0.002, 1.5255, B=0.1435)
        for n, y in (("hbl", -0.639), ("hl", -0.4785), ("hl", 0.470), ("hbl", 0.6305)): f(n, y, 1.4300)
        f("aufgleisen", -0.888, 1.3215); f("aufgleisen", 0.8585, 1.3120)
        for s in (1, -1):
            for x, z, b in BE.ZEICHEN["schwarm"]: self._auf(mb, _KOPF[s], "vogel_gross", x, z, 1, b * 1.04, off=OFF, dx=0.05, dz=0.06)          # alle Vögel fliegen nach vorn
            K = _KOPF[s]; q = np.array([(11.948, 1.562), (11.877, 1.512), (11.970, 1.452)]); N = K.normal(q[:, 0], q[:, 1]); mb.add(K.place(q[:, 0], q[:, 1], OFF), [(0, 1, 2)], self.M["gruen"], normals=N, flip_to=N)
            self.kopf(mb, "wort_weiss", s, (11.975 + 11.320) / 2, 1.012 + (0.2303 - 0.0567) / 2); self.kopf(mb, "fenster", s, 10.752, 2.445)
        self._frontanzeige(mbs["kasten"], mbs["zugziel"])

    def _frontanzeige(self, mb, zv):
        """Zielanzeige hinter der Frontscheibe: schwarzer Kasten mit Rahmen, leuchtendes Feld leicht zurückgesetzt."""
        M = self.M; x = 12.044; b, z0, z1 = MA.ANZEIGE_KASTEN; y, u, o = MA.ANZEIGE; zm = (u + o) / 2; tief = 0.110; S, G = M["anzeige_feld"], M["rahmen"]
        add_box(mb, G, (tief, 2 * b, z1 - z0), (x - 0.012 - tief / 2, 0, (z0 + z1) / 2), r=0.004)
        for c, w, h in (((0, z1 - (z1 - o) / 2), 2 * b, z1 - o), ((0, z0 + (u - z0) / 2), 2 * b, u - z0), ((-(b + y) / 2, zm), b - y, o - u), (((b + y) / 2, zm), b - y, o - u)): add_box(mb, G, (0.012, w, h), (x - 0.006, c[0], c[1]), r=0.0)
        self.flach(mb, None, (x - 0.0115, 0, zm), (0, 1, 0), (0, 0, 1), (1, 0, 0), 2 * y, o - u, S, (0, 0, 1, 1)); p = 0.00725; self.flach(zv, None, (x - 0.0100, 0, zm), (0, 1, 0), (0, 0, 1), (1, 0, 0), BE.VORN[0] * p, BE.VORN[1] * p, self.ziel, self._zielfeld(BE.FELD_VORN))

    # ------------------------------------------------------------------ Wagenkasten
    def baue_kasten(self, mbs):
        """Alle Schilder der Seitenwände, Gehäuse der Seitenanzeigen und ihre Leuchtfelder."""
        mb = mbs["schild"]
        for side in (1, -1):
            r, L = -side, WA.links(side); sd = lambda n, x, z, **a: self.seite(mb, n, side, x, z, **a)
            # agilis-Zeichen, Netzadresse, Taufname
            sd("vogel_gross", -r * 0.7025, 3.1560); sd("wort_grau", -r * 0.0565, 2.8517); sd("tickets", -r * 0.012, 0.897); sd("taufname", r * 3.650, 2.950)
            # Wagenenden: Bahnland Bayern, Vögel, Zeichen im gelbgrünen Band
            sd("bahnland", L * 8.895, 3.095); sd("bahnland", -L * 7.865, 3.095)
            for e in (1, -1):
                for n, x, z, b in [("vogel_dunkel", *q) for q in ((10.440, 3.178, 0.104), (10.027, 3.004, 0.084), (9.667, 3.207, 0.133))] + [("vogel_gross", *q) for q in ((10.367, 3.278, 0.085), (9.356, 3.390, 0.145), (9.967, 3.256, 0.085), (10.389, 2.967, 0.125), (10.489, 2.851, 0.082), (10.178, 2.871, 0.085), (9.711, 3.056, 0.088))]: self._auf(mb, WA.S_[side], n, e * x, z, e, b * 1.04)
                sd("klasse_aussen", e * 6.7235, 2.058); sd("klasse_mitte", e * 4.5945, 2.058)
            for n, x, z in (("gruen", 10.140, 0.835), ("grau", 9.800, 0.832), ("abstossen", 9.050, 0.836), ("weiss", 8.680, 0.832), ("anhebepunkt", 8.555, 0.813), ("kasten_text", 9.860, 1.464)): sd(n, L * x, z)
            for n, x, z in (("weiss", 8.550, 0.832), ("anhebepunkt", 8.765, 0.813), ("abstossen", 9.020, 0.836), ("grau", 10.045, 0.832), ("weiss", 10.112, 0.832), ("gruen", 10.250, 0.835)): sd(n, -L * x, z)
            # Mehrzweckbereich und Klappe bei +x
            x = 3.412; sd("fahrrad", x, 1.233); sd("rad_text", x + r * 0.533, 1.235); sd("aufkleber", x - r * 0.556, 1.104); sd("winkel", x + r * 0.400, 1.093)
            # Anschriften am Langträger, auf beiden Seiten an derselben Stelle
            for n, x, z in (("heimat", -4.050, 0.565), ("uic", -3.000, 0.593), ("vmax", -1.840, 0.591), ("gewicht", -1.4625, 0.591), ("laengen", -1.085, 0.590), ("bremse", -0.526, 0.576), ("bremsgewichte", 0.095, 0.5685)): sd(n, x, z)
            for x, (_, z) in zip(WA.anzeigen(side), MA.ANZEIGE_SEITE): self._seitenanzeige(mbs["kasten"], mbs["zugziel"], side, x, z)

    def _seitenanzeige(self, mb, zv, side, x, z):
        """Schmaler schwarzer Kasten oben hinter dem Trapezfenster, an beiden Enden hängende Halter."""
        S = WA.S_[side]; n = S.normal(np.array([x]), np.array([z]))[0]; p = S.place(np.array([x]), np.array([z]), 0.0)[0]; u = np.array([-side * 1.0, 0, 0]); v = np.cross(n, u); v = v if v[2] > 0 else -v; ex = np.array([1.0, 0, 0]); R = np.stack([ex, np.cross(v, ex), v], 1); at = lambda a, c, d: p + u * a + v * c - n * d; M = self.M; G = M["rahmen"]; w, h = BE.SEITE[0] * 0.0072, BE.SEITE[1] * 0.0072
        add_box(mb, G, (w + 0.060, 0.046, 0.086), at(0, 0, 0.0555), r=0.003, rot=R)
        for q in (-1, 1): add_box(mb, G, (0.075, 0.030, 0.160), at(q * (w / 2 + 0.067), -0.036, 0.0475), r=0.006, rot=R)
        self.flach(mb, None, at(0, 0, 0.0318), u, v, n, w + 0.030, h + 0.012, M["anzeige_feld"], (0, 0, 1, 1)); self.flach(zv, None, at(0, 0, 0.0310), u, v, n, w, h, self.ziel, self._zielfeld(BE.FELD_SEITE))

    # ------------------------------------------------------------------ Türen, Dach, Drehgestelle
    def tuer(self, mb, S, side, x, teil, c):
        """Rundzeichen auf der Türscheibe."""
        self._auf(mb, S, "emblem", x, 1.671, -side, off=-0.0030)

    def dachnummer(self, mb, x, s):
        """Ordnungsnummer auf der schrägen Seitenfläche des Klimageräts."""
        a = np.array([0, s * -0.084, 0.195]); a /= np.linalg.norm(a); n = np.array([0, s * 0.195, 0.084]); n /= np.linalg.norm(n); self.flach(mb, "dachnummer", np.array([x, s * (1.084 - 0.084 * 0.56), 3.600 + 0.195 * 0.56]) + n * 0.003, (-s, 0, 0), a, n)

    def drehgestell(self, mb, ya):
        for s in (1, -1): self.flach(mb, "achsstand", (-s * -0.330, s * (ya - 0.0095), 0.392), (-s, 0, 0), (0, 0, 1), (0, s, 0), 0.150, 0.0367)
