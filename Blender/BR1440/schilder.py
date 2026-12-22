"""Abziehbilder (Decals) auf Kopf und Seitenwänden: DB-Keks, Fahrzeugnummern, S-Bahn-Zeichen, Klassen-Zweier,
Piktogramme, UIC-Nummern, Verbundlogo. Alle Schilder eines Zuges teilen ein Atlas-Material ("Schilder").

Lagen nach den Fotos der S-Bahn Nürnberg (1440 027, 032, 038), siehe README.
"""
import numpy as np
import bau
import beschriftung as BS
import kasten as K
from wagen import SeiteXZ

OFF = 0.0025                   # Abstand über dem Lack (gegen Z-Fighting)
HLB_SEITE = BS.hlb_logo(200)    # nur für die Maße (Versalhöhe als Einheit)
HLB_FRONT = BS.hlb_logo(150, front=True)


class Schilder:
    def __init__(self, variante, lack):
        extras = []
        if lack.get("sbahn"):
            extras += ["vgn", "bahnland"]
        if variante.lackierung == "hlb":
            extras += ["hlb"]
        self.einheit = variante.nummern[0]          # Einheitsnummer (HLB: "ET 352" an beiden Fronten)
        self.variante = variante.key
        self.atlas = BS.baue_atlas(variante.lackierung, variante.nummern, variante.stadt, tuple(extras))
        img = bau.image_from_pil("Schilder", self.atlas.img)
        self.mat = bau.image_material("Schilder", img, rough=0.40, alpha_mode="CLIP", coat=0.3)
        self.F = self.atlas.felder

    def feld(self, name):
        return self.F[name]


def _grid(w, h, nu, nv):
    a = np.linspace(-w / 2, w / 2, nu)
    b = np.linspace(-h / 2, h / 2, nv)
    A, B = np.meshgrid(a, b, indexing="ij")
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):
            k = i * nv + j
            faces.append((k, k + nv, k + nv + 1, k + 1))
    return A.ravel(), B.ravel(), faces


def _uv(field, A, B, w, h, flip=False):
    u0, v0, u1, v1, _ = field
    s = (A + w / 2) / w
    if flip:
        s = 1 - s
    t = (B + h / 2) / h
    return np.stack([u0 + s * (u1 - u0), v0 + t * (v1 - v0)], 1)


def kopf(mb, H, SC, name, y, z, h, w=None, n=(8, 6)):
    """Schild auf der Front, mittig bei (y, z) in Frontansicht, Höhe h."""
    f = SC.feld(name)
    w = w or h * f[4]
    A, B, faces = _grid(w, h, *n)
    Y, Z = y + A, z + B
    U = H.uz_front(Y, Z)
    P = H.place(U, Z, OFF)
    N = H.normal(U, Z)
    mb.add(P, faces, SC.mat, normals=N, uvs=_uv(f, A, B, w, h), flip_to=N)


def kopf_seite(mb, H, SC, name, side, x, z, h, w=None, n=(6, 5)):
    """Schild auf der Kopfseite (Seitenansicht x, z). Teile hinter der Kopfnaht liegen auf der Seitenwand."""
    f = SC.feld(name)
    w = w or h * f[4]
    A, B, faces = _grid(w, h, *n)
    X, Z = x + A, z + B
    U = H.uz_side(X, Z, side)
    P = H.place(U, Z, OFF)
    N = H.normal(U, Z)
    hinten = X < H.x_naht
    if np.any(hinten):
        S = SeiteXZ(side)
        P[hinten] = S.place(X[hinten], Z[hinten], OFF)
        N[hinten] = S.normal(X[hinten], Z[hinten])
    mb.add(P, faces, SC.mat, normals=N, uvs=_uv(f, A, B, w, h, flip=side > 0), flip_to=N)


def seite(mb, SC, name, side, x, z, h, w=None, n=(4, 3)):
    """Schild auf der Seitenwand des Wagenkastens; Text läuft für den Betrachter von links nach rechts."""
    f = SC.feld(name)
    w = w or h * f[4]
    S = SeiteXZ(side)
    A, B, faces = _grid(w, h, *n)
    X, Z = x + A, z + B
    P = S.place(X, Z, OFF)
    N = S.normal(X, Z)
    mb.add(P, faces, SC.mat, normals=N, uvs=_uv(f, A, B, w, h, flip=side > 0), flip_to=N)


def wagen_schilder(mb, wg, G, SC, L, nummer, H=None):
    """Alle Schilder eines Wagens."""
    if H is not None:
        xk = G["x_k"]
        if L.get("hlb"):
            # Front (Foto ET 352, Kamera mit Frontpunkten gelöst): Wortmarke 0,51 m breit, Grundlinie 1,62 m;
            # Nummer "ET 352" links neben dem Alstom-Feld
            hf, mf = HLB_FRONT
            Cf = 0.09
            # Grundlinie 1,575 m, Nummer zwischen Auge und Fuge, 0,32 m breit (Fotos ET 270, ET 348)
            kopf(mb, H, SC, "hlb_front", 0.0, 1.575 - mf["grund"] * Cf + mf["hoehe"] * Cf / 2, mf["hoehe"] * Cf, n=(12, 6))
            kopf(mb, H, SC, "et_" + SC.einheit, -0.69, 2.095, 0.095)
        else:
            kopf(mb, H, SC, "db_logo", 0.0, 1.74, 0.28)
            kopf(mb, H, SC, "nr_" + nummer, 0.0, 1.497, 0.085)
        kopf(mb, H, SC, "alstom", 0.0, 2.115, 0.135)
        for side in (-1, 1):
            if L.get("sbahn"):
                kopf_seite(mb, H, SC, "vgn", side, xk - 2.42, 1.36, 0.16)
            if L.get("hlb"):
                # Wortmarke (Foto Bad Vilbel): H-Vorderkante 1,84 m hinter der Kupplung, Versalien 2,20..2,42 m
                C = 0.22
                hl, ml = HLB_SEITE
                kopf_seite(mb, H, SC, "hlb_seite", side, xk - 1.84 + ml["links"] * C - ml["breite"] * C / 2,
                           2.20 - ml["grund"] * C + ml["hoehe"] * C / 2, ml["hoehe"] * C, n=(14, 6))
                f_rmv = SC.feld("rmv")
                kopf_seite(mb, H, SC, "rmv", side, xk - 1.85, 1.29, 0.66 / f_rmv[4], n=(6, 3))
                if SC.variante == "hlb4":
                    # zweites Zeichen neben dem RMV-Logo (nur am Vierteiler, Foto Bad Vilbel)
                    kopf_seite(mb, H, SC, "pfeil", side, xk - 2.655, 1.275, 0.20, n=(5, 3))
            # Wartungsklappe unter dem Logo (Umriss), vordere Kante schräg
            kopf_seite(mb, H, SC, "klappe_l" if side > 0 else "klappe_r", side, xk - 2.39, 1.833, 0.34, n=(6, 4))
            kopf_seite(mb, H, SC, "datenfeld", side, xk - 2.25, 0.79, 0.11)
    for side in (-1, 1):
        if L.get("hlb"):
            hlb_seitenschilder(mb, wg, G, SC, side, nummer)
            continue
        # Klassen-Zweier und Piktogramme an den Türen (Foto: links neben der Tür auf Fensterhöhe)
        for t in wg.tueren:
            for sg in (-1, 1):
                xs = t.x + sg * (0.74 + 0.30)
                # nur auf der Seite zur Wagenmitte hin bzw. beide Seiten bei Mittelwagen
                seite(mb, SC, "klasse2", side, xs, 2.40, 0.15)
        if wg.art == "end":
            xk = G["x_k"]
            if L.get("sbahn"):
                seite(mb, SC, "bahnland", side, xk - 5.565, 1.40, 0.25)     # Foto S-Bahn Nürnberg 01
                seite(mb, SC, "sbahn", side, xk - 10.49, 1.46, 0.23)     # Foto S-Bahn Nürnberg 01: 1,08 m breit
            seite(mb, SC, "rad", side, xk - 13.76, 2.79, 0.17)
            seite(mb, SC, "uic_" + nummer, side, xk - 10.0, 0.82, 0.045)
        else:
            seite(mb, SC, "rad", side, 1.64, 2.79, 0.17)
            seite(mb, SC, "rolli", side, -1.64, 2.79, 0.15)
            seite(mb, SC, "uic_" + nummer, side, -1.2, 1.12, 0.045)
            if L.get("sbahn"):
                seite(mb, SC, "sbahn", side, 0.0, 1.46, 0.23)


def hlb_seitenschilder(mb, wg, G, SC, side, nummer):
    """HLB (Foto Bad Vilbel, auf die Seitenwand zurückprojiziert): große schwarze Klassenziffern mit
    Rauchverbotszeichen in den Fensterpfeilern (Schild 2,03..2,58 m), großes rotes Fahrrad (1,1 x 0,55 m)
    unter dem Fenster neben der Tür, UIC-Nummer auf der Schürze."""
    h_k = 0.55
    zk = 2.03 + h_k / 2
    if wg.art == "end":
        xk = G["x_k"]
        seite(mb, SC, "klasse1_hlb", side, xk - 7.935, zk, h_k)
        seite(mb, SC, "klasse2_hlb", side, xk - 12.945, zk, h_k)
        seite(mb, SC, "klasse2_hlb", side, xk - 18.16, zk, h_k)
        seite(mb, SC, "rad_hlb", side, xk - 13.70, 1.365, 0.55, n=(6, 3))
        seite(mb, SC, "uic_" + nummer, side, xk - 10.0, 1.12, 0.045)
        return
    fx = [f.x for f in wg.fenster]
    for t in wg.tueren:
        s = np.sign(t.x)
        mitte = sorted((x for x in fx if np.sign(t.x - x) == s), key=lambda x: abs(x - t.x))
        ende = sorted((x for x in fx if np.sign(x - t.x) == s), key=lambda x: abs(x - t.x))
        if mitte:
            seite(mb, SC, "rad_hlb", side, mitte[0], 1.365, 0.55, n=(6, 3))
            if len(mitte) > 1:
                seite(mb, SC, "klasse2_hlb", side, (mitte[0] + mitte[1]) / 2, zk, h_k)
        if len(ende) > 1:
            seite(mb, SC, "klasse2_hlb", side, (ende[0] + ende[1]) / 2, zk, h_k)
    seite(mb, SC, "uic_" + nummer, side, -1.2, 1.12, 0.045)
