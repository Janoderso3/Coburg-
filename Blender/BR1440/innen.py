"""Fahrgastraum des 1440: Fußboden (Niederflur 0,80 m, über den Drehgestellen erhöht mit Rampen),
Innenverkleidung, Decke mit Lichtbändern, Gepäckablagen, Sitzgruppen 2+2 vis-à-vis, Klappsitze und
Haltestangen in den Mehrzweckbereichen, Stirnwände mit Übergang, Fahrgastinfo-Bildschirme, Toilette
(im ersten Mittelwagen). Nach dem Innenfoto der HLB (Sitzschalen mit grauem Kopfteil, Klapptisch,
Armlehnen) und Fotos der DB-Fahrzeuge.

Die Sitze sind je Wagen zu wenigen Netzen zusammengefasst (wenige Draw-Calls im Spiel).
"""
import math
import numpy as np
import bau
from bau import MeshBuilder, add_box, cylinder, tube, add_lathe, mat4, rot_z, rot_x, rot_y, fillet_path, sweep
import kasten as K

Z_BODEN = 0.80                 # Niederflur
Z_HOCH = 1.18                  # Fußboden über den Drehgestellen
DECKE = 2.95                   # Deckenhöhe (Mitte)
WAND_Y = K.HB - 0.075          # Innenwand
SITZ_TEILUNG = 1.64            # Fensterteilung = Sitzgruppenteilung


def stoffe(lack):
    """Sitzbezug je Lackierung (DB: blau gemustert, HLB: rot-orange wie im Innenfoto)."""
    if lack == "hlb":
        return (0.55, 0.12, 0.03), (0.75, 0.32, 0.02)
    return (0.03, 0.06, 0.16), (0.10, 0.18, 0.40)


def stoff_bild(base, akzent, n=256, seed=3):
    rng = np.random.default_rng(seed)
    img = np.zeros((n, n, 3))
    img[:] = np.array(base)
    # diagonale Akzentstreifen und Sprenkel (Moquette-Anmutung)
    yy, xx = np.mgrid[0:n, 0:n]
    for k in range(14):
        a = rng.uniform(0, math.pi)
        c = rng.uniform(0, n)
        w = rng.uniform(2, 6)
        d = np.abs((xx * math.cos(a) + yy * math.sin(a) - c) % n - n / 2)
        img[d < w] = np.array(akzent) * rng.uniform(0.8, 1.2)
    img += rng.normal(0, 0.015, img.shape)
    img = np.clip(img, 0, 1) ** (1 / 2.2)
    return (img * 255).astype(np.uint8)


def materialien_innen(M, lack):
    base, akz = stoffe(lack)
    img = bau.image_from_array("Sitzstoff_" + lack, stoff_bild(base, akz))
    M["sitzstoff"] = bau.image_material("Sitzstoff", img, rough=0.95)
    M["sitzschale"] = bau.principled("Sitzschale", (0.55, 0.57, 0.6), rough=0.4)
    M["kopfteil"] = bau.principled("Sitz Kopfteil", (0.07, 0.075, 0.08), rough=0.5)
    M["armlehne"] = bau.principled("Armlehne Holz", (0.45, 0.30, 0.16), rough=0.45)
    M["wand_innen"] = bau.principled("Innenwand", (0.72, 0.70, 0.66), rough=0.5)
    M["decke"] = bau.principled("Decke", (0.80, 0.80, 0.78), rough=0.6)
    M["boden"] = bau.image_material("Fussboden", bau.image_from_array("Bodenbelag", _boden_bild()), rough=0.8)
    M["boden_einstieg"] = bau.principled("Boden Einstieg", (0.30, 0.31, 0.33), rough=0.7)
    M["kante_gelb"] = bau.principled("Stufenkante gelb", (0.85, 0.62, 0.02), rough=0.4)
    M["stange"] = bau.principled("Haltestange", (0.70, 0.71, 0.72), rough=0.2, metal=1.0)
    M["ablage"] = bau.principled("Gepaeckablage", (0.6, 0.62, 0.65), rough=0.3, metal=0.6)
    M["bildschirm"] = bau.principled("Fahrgastinfo", (0.02, 0.05, 0.10), rough=0.1, emit=(0.15, 0.35, 0.7), emit_strength=1.5)
    M["tuer_innen"] = bau.principled("Tuer innen", (0.55, 0.56, 0.58), rough=0.4, metal=0.3)
    M["wc"] = bau.principled("WC Modul", (0.78, 0.78, 0.76), rough=0.45)
    return M


def _boden_bild(n=256, seed=5):
    rng = np.random.default_rng(seed)
    a = np.full((n, n, 3), 0.33)
    a += rng.normal(0, 0.03, (n, n, 1))
    pts = rng.integers(0, n, (2200, 2))
    for (i, j) in pts:
        a[i, j] = rng.uniform(0.15, 0.6)
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)


# --------------------------------------------------------------------- Sitze
def doppelsitz(M):
    """Doppelsitz (zwei Plätze), Blickrichtung +x, Mitte am Gang-Ende auf y=0; Plätze bei y = 0.25 / 0.72.
    Ursprung: Fußpunkt an der Gangseite, Boden z = 0."""
    mb = MeshBuilder()
    for yc in (0.255, 0.735):
        # Sitzkissen
        add_box(mb, M["sitzstoff"], (0.46, 0.44, 0.10), (0.02, yc, 0.44), r=0.035, uv_scale=0.3, seg=1)
        # Lehne (leicht geneigt)
        R = rot_y(math.radians(-12))
        add_box(mb, M["sitzstoff"], (0.10, 0.44, 0.52), (-0.21, yc, 0.76), r=0.04, rot=R, uv_scale=0.3, seg=1)
        # Kopfteil grau
        add_box(mb, M["kopfteil"], (0.11, 0.42, 0.20), (-0.28, yc, 1.12), r=0.05, rot=R, seg=1)
        # Schale hinten
        add_box(mb, M["sitzschale"], (0.04, 0.46, 0.78), (-0.28, yc, 0.78), r=0.02, rot=R, seg=1)
    # Seitenwangen und Armlehne am Gang
    for yy in (0.02, 0.98):
        add_box(mb, M["sitzschale"], (0.52, 0.03, 0.10), (-0.02, yy, 0.40), r=0.012, seg=1)
    add_box(mb, M["armlehne"], (0.30, 0.05, 0.03), (0.0, 0.03, 0.64), r=0.012, seg=1)
    cylinder(mb, M["sitzschale"], (0.12, 0.03, 0.42), (0.12, 0.03, 0.62), 0.015, 6)
    # Haltegriff am Kopfteil (Gang)
    tube(mb, M["stange"], fillet_path(np.array([(-0.30, 0.0, 1.0), (-0.30, -0.02, 1.22), (-0.30, 0.15, 1.24)]), 0.05, 3), 0.012, 6)
    # Fuß (Kragträger zur Wand) und Sockel
    add_box(mb, M["sitzschale"], (0.30, 0.90, 0.05), (-0.02, 0.50, 0.34), r=0.01, seg=1)
    add_box(mb, M["kopfteil"], (0.08, 0.10, 0.34), (-0.02, 0.12, 0.17), r=0.01, seg=1)
    return mb


def klappsitz(M):
    mb = MeshBuilder()
    add_box(mb, M["sitzstoff"], (0.40, 0.42, 0.08), (0.0, 0.0, 0.48), r=0.03, uv_scale=0.3, seg=1)
    add_box(mb, M["sitzschale"], (0.06, 0.42, 0.50), (-0.18, 0.0, 0.82), r=0.02, seg=1)
    return mb


def tisch(M):
    mb = MeshBuilder()
    add_box(mb, M["armlehne"], (0.30, 0.42, 0.03), (0.0, 0.0, 0.74), r=0.01, seg=1)
    add_box(mb, M["sitzschale"], (0.16, 0.10, 0.36), (0.0, 0.16, 0.55), r=0.01, seg=1)
    return mb


# --------------------------------------------------------------------- Raum
def bodenhoehe(x, G):
    """Fußbodenhöhe (wagenlokal x): über den Drehgestellen erhöht, Rampen 0,7 m."""
    z = np.full_like(np.asarray(x, float), Z_BODEN)
    for xd, halb, art in G["dg"]:
        d = np.abs(np.asarray(x) - xd)
        h = 1.85
        z = np.where(d < h, Z_HOCH, np.where(d < h + 0.7, Z_HOCH - (d - h) / 0.7 * (Z_HOCH - Z_BODEN), z))
    return z


def baue_innen(wg, G, M, L, name, parent, objs):
    materialien_innen(M, L.get("lack", ""))
    lack = "hlb" if L["kasten"][0] > 0.8 and L["kasten"][1] > 0.8 else "db"
    if lack == "hlb":
        base, akz = stoffe("hlb")
        img = bau.image_from_array("Sitzstoff_hlb", stoff_bild(base, akz))
        M["sitzstoff"] = bau.image_material("Sitzstoff HLB", img, rough=0.95)
    x0, x1 = G["x_hinten"] + 0.15, G["x_vorn"] - 0.15
    if wg.art == "end":
        x1 = G["x_k"] - 3.95                    # Führerstandsrückwand
    raum = MeshBuilder()
    # Fußboden (Streifen in x mit Höhe nach bodenhoehe)
    xs = np.arange(x0, x1 + 0.05, 0.1)
    zb = bodenhoehe(xs, G)
    ys = np.array([-WAND_Y, -0.4, 0.4, WAND_Y])
    P, F, U = [], [], []
    for i, (x, z) in enumerate(zip(xs, zb)):
        for j, y in enumerate(ys):
            P.append((x, y, z))
            U.append((x / 0.5, y / 0.5))
    nj = len(ys)
    for i in range(len(xs) - 1):
        for j in range(nj - 1):
            F.append((i * nj + j, i * nj + j + 1, (i + 1) * nj + j + 1, (i + 1) * nj + j))
    raum.add(np.array(P), F, M["boden"], uvs=np.array(U), flip_to=np.tile([0, 0, 1.0], (len(P), 1)))
    # Stufenkanten an den Rampen (gelb)
    # Innenwände (einfache Fläche mit Fensteröffnungen) – Fenster: durchgehendes Fensterband
    for side in (-1, 1):
        y = side * WAND_Y
        # Brüstung
        _wandstreifen(raum, M["wand_innen"], x0, x1, y, 0.78, 1.70, side)
        # über den Fenstern bis Decke
        _wandstreifen(raum, M["wand_innen"], x0, x1, y * 0.985, 2.64, 2.80, side)
        # Pfeiler zwischen den Fenstern
        fen = sorted(f.x for f in wg.fenster)
        breiten = {f.x: f.breite for f in wg.fenster}
        tue = [t.x for t in wg.tueren]
        pos = x0
        grenzen = sorted([(f - breiten[f] / 2 - 0.03, f + breiten[f] / 2 + 0.03) for f in fen] +
                         [(t - 0.80, t + 0.80) for t in tue])
        for a, b in grenzen:
            if a > pos:
                _wandstreifen(raum, M["wand_innen"], pos, a, y, 1.70, 2.64, side)
            pos = max(pos, b)
        if pos < x1:
            _wandstreifen(raum, M["wand_innen"], pos, x1, y, 1.70, 2.64, side)
        # Gepäckablage (Glas/Metall) über den Sitzen
        for a, b in _sitzbereiche(wg, G, x0, x1):
            add_box(raum, M["ablage"], (b - a, 0.34, 0.025), ((a + b) / 2, side * (WAND_Y - 0.20), 2.30), r=0.008)
            add_box(raum, M["ablage"], (b - a, 0.025, 0.05), ((a + b) / 2, side * (WAND_Y - 0.36), 2.29), r=0.008)
    # Decke mit Lichtbändern (Material Innenlicht: im Spiel schaltbar)
    _decke(raum, M, x0, x1)
    # Stirnwände
    for xe, sg in ((x0, -1), (x1, 1)):
        add_box(raum, M["wand_innen"], (0.04, 2 * WAND_Y, 0.15), (xe, 0.0, 2.88), r=0.0)
        # Stirnwand links und rechts der Übergangsöffnung (Öffnung 1,10 m breit)
        b = WAND_Y - 0.60
        for sg2 in (-1, 1):
            add_box(raum, M["wand_innen"], (0.04, b, 2.15), (xe, sg2 * (0.60 + b / 2), 1.85), r=0.0)
    # Sitze
    sitze = MeshBuilder()
    ds = doppelsitz(M)
    for (a, b) in _sitzbereiche(wg, G, x0, x1):
        n = int((b - a + 0.05) // SITZ_TEILUNG)
        if n < 1:
            continue
        off = a + (b - a - n * SITZ_TEILUNG) / 2
        for k in range(n):
            xg = off + (k + 0.5) * SITZ_TEILUNG
            z = float(bodenhoehe(np.array([xg]), G)[0])
            for side in (-1, 1):
                for face in (-1, 1):
                    xs_ = xg - face * 0.52
                    # Spiegelungen statt Drehungen, damit Gang- und Fensterseite stimmen
                    Mx = np.diag([float(face), float(side), 1.0])
                    sitze.extend(ds, mat4(Mx, (xs_, side * 0.27, z)))
                # Tisch am Fenster
                sitze.extend(tisch(M), mat4(None, (xg, side * (WAND_Y - 0.21), z)))
    # Mehrzweckbereiche an den Türen: Klappsitze und Haltestangen
    st = MeshBuilder()
    for t in wg.tueren:
        for sg in (-1, 1):
            xp = t.x + sg * 0.80
            for side in (-1, 1):
                cylinder(st, M["stange"], (xp, side * 0.92, Z_BODEN), (xp, side * 0.92, DECKE - 0.05), 0.017, 12)
        for side in (-1, 1):
            for k in range(2):
                st.extend(klappsitz(M), mat4(rot_z(math.pi / 2 * -side), (t.x + 1.35 + 0.45 * k, side * (WAND_Y - 0.25), Z_BODEN)))
        # Haltestange quer an der Decke über dem Einstieg
        cylinder(st, M["stange"], (t.x - 0.8, 0.0, 2.25), (t.x + 0.8, 0.0, 2.25), 0.015, 10)
        # Gelbe Bodenkante am Einstieg
        for side in (-1, 1):
            add_box(st, M["kante_gelb"], (1.30, 0.05, 0.006), (t.x, side * (K.HB - 0.10), Z_BODEN + 0.003), r=0.0)
        # Fahrgastinfo-Bildschirm über der Tür (innen)
        for side in (-1, 1):
            add_box(st, M["bildschirm"], (0.55, 0.02, 0.18), (t.x, side * (WAND_Y - 0.02), 2.70), r=0.01)
    # Toilette im ersten Mittelwagen (Universal-WC) – als Modul an einer Wagenseite
    if wg.art == "mitte" and wg.stromabnehmer:
        xw = -6.6
        add_box(st, M["wc"], (2.0, 1.55, 2.10), (xw, -(WAND_Y - 0.78), Z_HOCH + 1.05), r=0.06)
        add_box(st, M["tuer_innen"], (0.03, 0.95, 1.95), (xw + 1.01, -(WAND_Y - 0.80), Z_HOCH + 0.98), r=0.01)
    obs = {}
    obs["innen"] = raum.build(name + "_Innen", None, parent)
    obs["sitze"] = sitze.build(name + "_Sitze", None, parent)
    obs["ausstattung"] = st.build(name + "_Ausstattung", None, parent)
    if wg.art == "end":
        import fuehrerstand
        obs["fuehrerstand"] = fuehrerstand.baue(G, M, name, parent)
    objs.update(obs)
    return obs


def _wandstreifen(mb, mat, xa, xb, y, za, zb, side):
    if xb - xa < 0.01:
        return
    P = np.array([(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)])
    mb.add(P, [(0, 1, 2, 3)], mat, flip_to=np.tile([0, -side, 0], (4, 1)))


def _decke(mb, M, x0, x1):
    w = WAND_Y
    prof = [(-w, 2.80), (-w + 0.30, 2.90), (-0.55, DECKE), (0.55, DECKE), (w - 0.30, 2.90), (w, 2.80)]
    for (ya, za), (yb, zb) in zip(prof[:-1], prof[1:]):
        P = np.array([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)])
        mb.add(P, [(0, 1, 2, 3)], M["decke"], flip_to=np.tile([0, 0, -1.0], (4, 1)))
    for yy in (-0.62, 0.62):
        add_box(mb, M["innenlicht"], (x1 - x0 - 0.3, 0.10, 0.012), ((x0 + x1) / 2, yy, DECKE - 0.035), r=0.0)


def _sitzbereiche(wg, G, x0, x1):
    """Abschnitte zwischen Türbereichen (Tür ± 1,9 m frei für Mehrzweck/Stehplätze)."""
    sperr = sorted([(t.x - 1.95, t.x + 1.95) for t in wg.tueren])
    out = []
    pos = x0 + 0.2
    for a, b in sperr:
        if a > pos + 1.0:
            out.append((pos, a))
        pos = max(pos, b)
    if x1 - 0.2 > pos + 1.0:
        out.append((pos, x1 - 0.2))
    return out
