"""Schilder der BR 193 (dünne Flächen 2,5 mm über dem Lack) und die großen Farbfelder der Lackierungen.

Lagen aus den zurückgerechneten Fotos 193 300 (DB), 193 850 (MRCE) und 193 802 (Railpool), Seite -y mit Führerstand 2 links. Die
Anschriften der Gegenseite liegen um die Hochachse halb gedreht; nur Railpools blaues Feld sitzt auf beiden Seiten am Führerstand 1."""
import math
import numpy as np
from shapely.geometry import box

import flaechen193 as FL
import bau
import beschriftung193 as BE
import dach193 as DA
import kasten193 as KA
import masse193 as MA
from flaechen193 import BD, UT

OFF = 0.0025

# (Name, x, z) auf der Seite -y; r80, bogen, blitz und die Bugziffer kommen an beiden Enden vor
SEITE = [("lueb", -5.1365, 1.2360), ("dzp", -4.4380, 1.2325), ("aufgleisen", -5.4515, 1.0850), ("aufgleisen", -4.7815, 1.0850), ("bremstafel", -3.0980, 1.2755), ("siemens", -1.2290, 1.2445), ("uic", -0.0110, 1.2440), ("vectron", 1.2290, 1.2450), ("rev", 2.6990, 1.2405), ("bremsart", 3.2875, 1.2430), ("raster", 4.1230, 1.2535), ("gewichte", 5.7000, 1.2425), ("gesamt", 5.3370, 1.2420), ("typ", 6.1355, 1.2680), ("karte4", -3.2800, 1.0855), ("karte4", -0.8450, 1.0850), ("karte5", 0.6360, 1.0975), ("karte6", 0.8200, 1.1080), ("karte5", 1.0440, 1.0975), ("hebe", 1.3620, 1.0750), ("karte4", 2.5200, 1.0850), ("karte4", 3.2100, 1.0800), ("aufgleisen", 4.0200, 1.0850), ("aufgleisen", 4.6300, 1.0850)]
ENDE = [("bogen", -7.7250, 0.9970), ("r80", -7.3920, 1.0170), ("karte1", -7.2975, 1.2965), ("karte2", -7.0245, 1.1080), ("karte3", -6.2775, 1.0900)]


class Schilder:
    def __init__(self, M, art):
        self.M, self.art = M, art; A, self.masse = BE.baue_atlas(art); self.F = A.felder; self.bild = A.img; self.mat = bau.image_material("Schilder", bau.image_from_pil("Schilder", A.img), rough=0.36, alpha_mode="BLEND", coat=0.35)

    def flach(self, mb, name, o, u, v, n, w=None, h=None, mat=None, feld=None):
        """Ebenes Schild: Mitte o, u nach rechts und v nach oben (Einheitsvektoren aus Sicht des Betrachters)."""
        W, H = (w, h) if w else self.masse[name]; o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); f = feld or self.F[name]; P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2])
        mb.add(P, [(0, 1, 2, 3)], mat or self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def _auf(self, mb, karte, name, a, b, r, B=None, H=None, off=OFF, dx=0.30, dz=0.10):
        """Schild auf eine Karte legen: Mitte (a, b), r = Vorzeichen der ersten Koordinate nach rechts, B Breite in Metern."""
        w, h = self.masse[name]; k = B / w if B else 1.0; w, h = w * k, H or h * k; A = np.linspace(-w / 2, w / 2, max(2, int(w / dx) + 2)); C = np.linspace(-h / 2, h / 2, max(2, int(h / dz) + 2)); U, V = (q.ravel() for q in np.meshgrid(A, C, indexing="ij")); n = len(C); f = self.F[name]
        F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(A) - 1) for j in range(n - 1)]; P, N = karte.place(a + r * U, b + V, off), karte.normal(a + r * U, b + V); mb.add(P, F, self.mat, normals=N, uvs=np.stack([f[0] + (0.5 + U / w) * (f[2] - f[0]), f[1] + (V + h / 2) / h * (f[3] - f[1])], 1), flip_to=N)

    # ------------------------------------------------------------------ Seitenwände
    def baue_seiten(self, mb):
        """Anschriften am Langträger, Nummern, Zeichen; je Seite aus Sicht des Betrachters gleich."""
        for side in (1, -1):
            r = -side; S = KA.S_[side]; auf = lambda n, x, z, **a: self._auf(mb, S, n, r * x, z, r, **a)
            for n, x, z in SEITE: auf(n, x, z)
            for n, x, z in ENDE: auf(n, x, z); auf(n, -x, z)
            links, rechts = ("ziffer2", "ziffer1") if side < 0 else ("ziffer1", "ziffer2"); auf(links, -7.2965, 1.6950); auf(rechts, 7.2965, 1.6950)
            if self.art != "railpool": [auf("stufe", s * 6.7420, 1.3925) for s in (1, -1)]; [auf("pikto", s * 7.3400, 2.8850) for s in (1, -1)]
            if self.art == "db": auf("db_seite", -0.0240, 2.2880)
            if self.art == "railpool": self._auf(mb, S, "railpool_feld", 5.087, 2.400, r)
            for s in (1, -1): self._dreieck(mb, side, s * 6.190)

    def _dreieck(self, mb, side, x):
        """Warndreieck auf der Schräge des Führerraumdachs."""
        o, u = np.array([0, side * 1.1150, 3.7800]), np.array([0, side * float(FL.wand_y(x)), 3.3020]); d = o - u; d /= np.linalg.norm(d); n = np.array([0, d[2] * side, -d[1] * side]); n = n if n[2] > 0 else -n; m = u + (o - u) * 0.20; m[0] = x; self.flach(mb, "blitz", m + n * 0.0075, (-side * 1.0, 0, 0), d, n)

    # ------------------------------------------------------------------ Bug und Pufferblenden (Ende +x, das andere ist gedreht)
    def baue_bug(self, mb):
        f = lambda n, u, z, **a: self._auf(mb, UT, n, u, z, 1, dx=0.08, **a); g = lambda n, y, z: self.flach(mb, n, (KA.Eckblech.X + OFF, y, z), (0, 1, 0), (0, 0, 1), (1, 0, 0))
        if self.art == "db": f("nummer", 0.7720, 2.1560); f("db_vorn", 0.0, 1.7110)
        elif self.art == "mrce": f("nummer", 0.5140, 2.1330); f("mrce_vorn", -0.8740, 2.1360)
        else: f("nummer", 0.8385, 2.1825); f("railpool_vorn", -0.8230, 2.1895)
        g("block_siemens", -0.8850, 1.3050); g("block_vectron", 0.8885, 1.3050)
        for s in (1, -1):          # Rangierer-Zeichen am Füllkasten
            n = np.array([MA.EINZUG, s * 1.0, 0]); n /= np.linalg.norm(n); x = 8.314; self.flach(mb, "hebe", np.array([x, s * (1.316 - MA.EINZUG * (x - 7.965)), 0.916]) + n * OFF, (-s * n[1] * s * s, n[0], 0) if False else (np.array([-n[1], n[0], 0]) if s > 0 else np.array([-n[1], n[0], 0])), (0, 0, 1), n)

    def drehgestell(self, mb, ya=1.209):
        """Achsstand und Aufgleispunkt am Rahmen; das Drehgestell ist punktsymmetrisch."""
        for s in (1, -1): u = np.array([-s * 1.0, 0, 0]); self.flach(mb, "achsstand", (-s * 0.340, s * (ya + OFF), 0.500), u, (0, 0, 1), (0, s, 0)); self.flach(mb, "aufgl_hell", (-s * 0.060, s * (ya + OFF), 0.500), u, (0, 0, 1), (0, s, 0))


# ====================================================================== große Farbfelder
def felder(art, M):
    """Liefert die Funktion für kasten193.baue_waende(felder=…)."""
    if art == "db": return None
    if art == "railpool":
        g = BE.railpool(); k = 1.206; w = g.bounds[2] * k

        def f(side): return [(box(4.294, 0.5, 5.880, 3.5), M["feld_blau"], True), (BE.setze(g, -5.645, 1.685, k) if side < 0 else BE.setze(g, -5.645 + w, 1.685, k, -1), M["feld_schrift"], False)]
        return f
    q, y, s = BE.mrce()

    def f(side):
        r = -side; L = []
        for x, z, k in ((-5.580, 1.752, 1.364), (-7.717, 1.7465, 0.3635), (7.353, 1.7465, 0.3635)): t = lambda g: BE.setze(g, r * x, z, k, r); L += [(t(s), M["lack"], False), (t(y), M["feld_gelb"], False), (t(q), M["feld_grau"], False)]
        return L + [(box(*sorted((r * -5.573, r * 5.614)), 0) if False else box(min(r * -5.573, r * 5.614), 1.467, max(r * -5.573, r * 5.614), 1.583), M["feld_grau"], False)]
    return f
