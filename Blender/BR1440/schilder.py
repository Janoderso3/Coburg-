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


class Schilder:
    def __init__(self, variante, lack):
        extras = []
        if lack.get("sbahn"):
            extras += ["vgn", "bahnland"]
        if variante.lackierung == "hlb":
            extras += ["hlb"]
        self.atlas = BS.baue_atlas(variante.lackierung, variante.nummern, variante.stadt, tuple(extras))
        img = bau.image_from_pil("Schilder", self.atlas.img)
        self.mat = bau.image_material("Schilder", img, rough=0.35, alpha_mode="CLIP", coat=0.8)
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
    """Schild auf der Kopfseite (Seitenansicht x, z)."""
    f = SC.feld(name)
    w = w or h * f[4]
    A, B, faces = _grid(w, h, *n)
    X, Z = x + A, z + B
    U = H.uz_side(X, Z, side)
    P = H.place(U, Z, OFF)
    N = H.normal(U, Z)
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
            kopf(mb, H, SC, "hlb_front", 0.0, 1.60, 0.13)
            kopf(mb, H, SC, "et_" + nummer, -0.72, 2.12, 0.085)
        else:
            kopf(mb, H, SC, "db_logo", 0.0, 1.74, 0.28)
            kopf(mb, H, SC, "nr_" + nummer, 0.0, 1.497, 0.085)
        kopf(mb, H, SC, "alstom", 0.0, 2.115, 0.135)
        for side in (-1, 1):
            if L.get("sbahn"):
                kopf_seite(mb, H, SC, "vgn", side, xk - 2.42, 1.36, 0.16)
            if L.get("hlb"):
                kopf_seite(mb, H, SC, "hlb_seite", side, xk - 2.35, 2.30, 0.36)
                kopf_seite(mb, H, SC, "rmv", side, xk - 2.3, 1.12, 0.10)
            kopf_seite(mb, H, SC, "datenfeld", side, xk - 2.25, 0.79, 0.11)
    for side in (-1, 1):
        # Klassen-Zweier und Piktogramme an den Türen (Foto: links neben der Tür auf Fensterhöhe)
        for t in wg.tueren:
            for sg in (-1, 1):
                xs = t.x + sg * (0.74 + 0.30)
                # nur auf der Seite zur Wagenmitte hin bzw. beide Seiten bei Mittelwagen
                seite(mb, SC, "klasse2", side, xs, 2.40, 0.15)
        if wg.art == "end":
            xk = G["x_k"]
            if L.get("sbahn"):
                seite(mb, SC, "bahnland", side, xk - 5.30, 1.32, 0.14)
                seite(mb, SC, "sbahn", side, xk - 11.55, 1.40, 0.11)
            seite(mb, SC, "rad", side, xk - 13.76, 2.79, 0.17)
            seite(mb, SC, "uic_" + nummer, side, xk - 10.0, 0.82, 0.045)
        else:
            seite(mb, SC, "rad", side, 1.64, 2.79, 0.17)
            seite(mb, SC, "rolli", side, -1.64, 2.79, 0.15)
            seite(mb, SC, "uic_" + nummer, side, -1.2, 0.82, 0.045)
            if L.get("sbahn"):
                seite(mb, SC, "sbahn", side, 0.0, 1.40, 0.11)
