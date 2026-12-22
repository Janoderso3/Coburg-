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
from fuehrerstand import _bildflaeche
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


def stoff_hlb(n=512, seed=7):
    """HLB-Bezug nach dem Innenfoto (Vierteiler, 2. Klasse): orange-roter Grund mit kurzen, schrägen
    Pinselstrichen in Gelborange, Rot, Dunkelrot und Grau; nahtlos kachelbar (sRGB-Bild)."""
    from PIL import Image, ImageDraw, ImageFilter
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (n, n), (214, 72, 34))
    d = ImageDraw.Draw(img)
    farben = [(238, 160, 40), (246, 186, 60), (190, 38, 30), (120, 28, 30), (150, 140, 150), (226, 96, 40)]
    gewichte = np.array([0.30, 0.14, 0.22, 0.10, 0.12, 0.12])
    for _ in range(420):
        f = farben[rng.choice(len(farben), p=gewichte / gewichte.sum())]
        x, y = rng.uniform(0, n, 2)
        a = rng.normal(math.radians(-55), 0.45)
        L_ = rng.uniform(40, 150)
        w = int(rng.uniform(6, 18))
        dx, dy = math.cos(a) * L_ / 2, math.sin(a) * L_ / 2
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.line([(x - dx + ox, y - dy + oy), (x + dx + ox, y + dy + oy)], fill=f, width=w)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    a = np.asarray(img).astype(float)
    a += rng.normal(0, 4, a.shape)
    return np.clip(a, 0, 255).astype(np.uint8)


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
    if lack == "hlb":
        img = bau.image_from_array("Sitzstoff_hlb", stoff_hlb())
        M["sitzstoff"] = bau.image_material("Sitzstoff HLB", img, rough=0.95)
    else:
        base, akz = stoffe(lack)
        img = bau.image_from_array("Sitzstoff_" + lack, stoff_bild(base, akz))
        M["sitzstoff"] = bau.image_material("Sitzstoff", img, rough=0.95)
    M["sitzschale"] = bau.principled("Sitzschale", (0.55, 0.57, 0.6), rough=0.4)
    M["rahmen"] = bau.principled("Sitzrahmen silber", (0.70, 0.71, 0.73), rough=0.28, metal=0.6)
    M["kopfteil"] = bau.principled("Sitz Kopfteil", (0.045, 0.048, 0.052), rough=0.45)
    # Holz (Buche) für Tischplatte und Armlehnen (Foto: helles Holz)
    M["armlehne"] = bau.principled("Holz Buche", (0.62, 0.38, 0.17), rough=0.4)
    # Wände: HLB cremeweiß (Innenfoto), DB hellgrau
    farbe = (0.80, 0.76, 0.68) if lack == "hlb" else (0.72, 0.70, 0.66)
    M["wand_innen"] = bau.principled("Innenwand", farbe, rough=0.5)
    M["fensterrahmen"] = bau.principled("Fensterrahmen innen", (0.86, 0.86, 0.84), rough=0.35)
    M["heizung"] = bau.principled("Heizungsverkleidung", (0.88, 0.88, 0.86), rough=0.4)
    M["lamellen"] = bau.principled("Lüftungslamellen", (0.30, 0.31, 0.33), rough=0.5)
    M["haken"] = bau.principled("Garderobenhaken", (0.25, 0.26, 0.28), rough=0.35, metal=0.5)
    # 1. Klasse (angenommen, kein Foto): dunkelgrauer Stoff mit feinen Linien, helle Kopfschoner
    img1 = bau.image_from_array("Sitzstoff_erste", stoff_bild((0.035, 0.038, 0.045), (0.09, 0.095, 0.11), seed=11))
    M["stoff_erste"] = bau.image_material("Sitzstoff 1. Klasse", img1, rough=0.9)
    M["kopfschoner"] = bau.principled("Kopfschoner", (0.62, 0.63, 0.64), rough=0.8)
    M["glas_innen"] = bau.principled("Glas Trennwand", (0.85, 0.9, 0.92), rough=0.05, alpha=0.25)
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
    """Doppelsitz (zwei Plätze) nach dem HLB-Innenfoto: dickes Sitzkissen, Lehnenpolster, dunkelgraue
    Kopfschale über dem oberen Drittel, helle Rückschale, silberne Seitenrahmen mit runder Gelenkkappe,
    Armlehnen als silberner Bügel mit Holzauflage (Gang und Fenster), Haltegriff am Gang.
    Blickrichtung +x, Gang-Ende auf y=0, Plätze bei y = 0,255 / 0,735; Ursprung Fußpunkt, Boden z = 0."""
    mb = MeshBuilder()
    R = rot_y(math.radians(-12))
    for yc in (0.255, 0.735):
        add_box(mb, M["sitzstoff"], (0.47, 0.45, 0.12), (0.03, yc, 0.45), r=0.05, uv_scale=0.6, seg=1)
        add_box(mb, M["sitzstoff"], (0.09, 0.44, 0.50), (-0.205, yc, 0.78), r=0.04, rot=R, uv_scale=0.6, seg=1)
        add_box(mb, M["kopfteil"], (0.15, 0.46, 0.30), (-0.288, yc, 1.15), r=0.06, rot=R, seg=1)
        add_box(mb, M["sitzschale"], (0.035, 0.46, 0.70), (-0.292, yc, 0.76), r=0.0, rot=R)
    # silberne Seitenrahmen an beiden Enden: Lehnenholm, Sitzholm, Gelenkkappe
    for yy in (0.012, 0.988):
        add_box(mb, M["rahmen"], (0.08, 0.024, 0.74), (-0.22, yy, 0.83), r=0.0, rot=R)
        add_box(mb, M["rahmen"], (0.52, 0.024, 0.09), (-0.01, yy, 0.40), r=0.0)
        cylinder(mb, M["rahmen"], (-0.20, yy - 0.022, 0.47), (-0.20, yy + 0.022, 0.47), 0.042, 8)
    # Armlehnen: Bügel mit Holzauflage
    for yy in (0.035, 0.965):
        add_box(mb, M["armlehne"], (0.30, 0.055, 0.028), (0.0, yy, 0.668), r=0.0)
        tube(mb, M["rahmen"], fillet_path(np.array([(-0.16, yy, 0.50), (-0.15, yy, 0.652), (0.13, yy, 0.652),
                                                    (0.15, yy, 0.56)]), 0.04, 2), 0.011, 5)
    # Haltegriff am Kopfteil (Gang)
    tube(mb, M["stange"], fillet_path(np.array([(-0.30, 0.0, 1.0), (-0.30, -0.02, 1.22), (-0.30, 0.15, 1.24)]), 0.05, 2), 0.012, 5)
    # Fuß (Kragträger zur Wand) und Sockel (unter dem Sitz, kantig)
    add_box(mb, M["sitzschale"], (0.30, 0.90, 0.05), (-0.02, 0.50, 0.34), r=0.0)
    add_box(mb, M["kopfteil"], (0.08, 0.10, 0.34), (-0.02, 0.12, 0.17), r=0.0)
    return mb


def sitz_erste(M, plaetze=2):
    """Sitzbank der 1. Klasse (2+1, angenommen): Plätze 0,58 m breit, dickere Polster, Lehne mit
    Kopfpolster und hellem Kopfschoner, Armlehnen an jedem Platz, silberne Rahmen.
    Blickrichtung +x, Gang-Ende auf y=0, Breite plaetze * 0,60 m; Ursprung Fußpunkt, Boden z = 0."""
    mb = MeshBuilder()
    R = rot_y(math.radians(-14))
    b = 0.60
    for k in range(plaetze):
        yc = 0.03 + b / 2 + k * b
        add_box(mb, M["stoff_erste"], (0.50, 0.54, 0.14), (0.03, yc, 0.45), r=0.05, uv_scale=0.6, seg=1)
        add_box(mb, M["stoff_erste"], (0.11, 0.54, 0.62), (-0.22, yc, 0.83), r=0.05, rot=R, uv_scale=0.6, seg=1)
        add_box(mb, M["stoff_erste"], (0.12, 0.40, 0.20), (-0.30, yc, 1.20), r=0.06, rot=R, seg=1)
        add_box(mb, M["kopfschoner"], (0.02, 0.34, 0.18), (-0.235, yc, 1.21), r=0.0, rot=R)
        add_box(mb, M["sitzschale"], (0.035, 0.56, 0.86), (-0.30, yc, 0.83), r=0.0, rot=R)
    for k in range(plaetze + 1):
        yy = 0.015 + k * b
        add_box(mb, M["stoff_erste"], (0.42, 0.06, 0.07), (-0.02, yy + (0.02 if k == 0 else -0.02 if k == plaetze else 0.0),
                0.66), r=0.025, uv_scale=0.6, seg=1)
        add_box(mb, M["rahmen"], (0.08, 0.024, 0.80), (-0.23, yy, 0.86), r=0.0, rot=R)
        add_box(mb, M["rahmen"], (0.54, 0.024, 0.09), (-0.01, yy, 0.40), r=0.0)
    add_box(mb, M["sitzschale"], (0.30, b * plaetze, 0.05), (-0.02, b * plaetze / 2, 0.34), r=0.0)
    add_box(mb, M["kopfteil"], (0.08, 0.10, 0.34), (-0.02, 0.12, 0.17), r=0.0)
    return mb


def klappsitz(M):
    mb = MeshBuilder()
    add_box(mb, M["sitzstoff"], (0.40, 0.42, 0.08), (0.0, 0.0, 0.48), r=0.03, uv_scale=0.3, seg=1)
    add_box(mb, M["sitzschale"], (0.06, 0.42, 0.50), (-0.18, 0.0, 0.82), r=0.02, seg=1)
    return mb


def tisch(M):
    """Tisch am Fenster (Foto): helle Holzplatte mit runden Ecken, weißer Fuß an der Wand, grauer
    Abfallbehälter darunter. Ursprung: Tischmitte an der Wand-Innenkante (y nach innen), Boden z = 0."""
    mb = MeshBuilder()
    add_box(mb, M["armlehne"], (0.66, 0.38, 0.03), (0.0, 0.03, 0.745), r=0.05, seg=1)
    add_box(mb, M["heizung"], (0.20, 0.12, 0.40), (0.0, 0.16, 0.53), r=0.012, seg=1)
    add_box(mb, M["sitzschale"], (0.26, 0.10, 0.24), (0.0, 0.07, 0.56), r=0.02, seg=1)
    return mb


# --------------------------------------------------------------------- Raum
def trennwand(mb, M, x, zb):
    """Trennwand zwischen 1. und 2. Klasse: unten Wandfeld, oben Glas, in der Mitte 0,90 m Durchgang."""
    for sg in (-1, 1):
        y0, y1 = sg * 0.45, sg * WAND_Y
        yc, by = (y0 + y1) / 2, abs(y1 - y0)
        add_box(mb, M["wand_innen"], (0.04, by, 1.00), (x, yc, zb + 0.50), r=0.0)
        add_box(mb, M["glas_innen"], (0.012, by, 1.00), (x, yc, zb + 1.50), r=0.0)
        add_box(mb, M["rahmen"], (0.05, 0.04, 2.00), (x, y0, zb + 1.00), r=0.0)


def fensterrahmen(mb, M, xc, b, side):
    """Weiße Fensterblende (Innenwand) mit runden Ecken und Laibung bis kurz vor das Glas."""
    from shapely.geometry import box as sbox
    from bau import rrect, triangulate_2d, densify_ring
    innen = rrect(xc - b / 2 + 0.005, 1.745, xc + b / 2 - 0.005, 2.59, 0.075, n=4)
    rahmen = sbox(xc - b / 2 - 0.07, 1.66, xc + b / 2 + 0.07, 2.68).difference(innen)
    P2, T2 = triangulate_2d(rahmen)
    y1 = side * (WAND_Y - 0.004)
    P3 = np.column_stack([P2[:, 0], np.full(len(P2), y1), P2[:, 1]])
    mb.add(P3, T2.tolist(), M["fensterrahmen"], flip_to=np.tile([0.0, -float(side), 0.0], (len(P3), 1)))
    ring = densify_ring(np.asarray(innen.exterior.coords), 0.05)
    y2 = side * (K.HB - 0.03)
    n = len(ring)
    P = np.concatenate([np.column_stack([ring[:, 0], np.full(n, y1), ring[:, 1]]),
                        np.column_stack([ring[:, 0], np.full(n, y2), ring[:, 1]])])
    c = np.array([xc, 0.0, (1.745 + 2.59) / 2])
    W = c - P
    W[:, 1] = 0
    F = [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]
    mb.add(P, F, M["fensterrahmen"], flip_to=W)


def bodenhoehe(x, G):
    """Fußbodenhöhe (wagenlokal x): über den Drehgestellen erhöht, Rampen 0,7 m."""
    z = np.full_like(np.asarray(x, float), Z_BODEN)
    for xd, halb, art in G["dg"]:
        d = np.abs(np.asarray(x) - xd)
        h = 1.85
        z = np.where(d < h, Z_HOCH, np.where(d < h + 0.7, Z_HOCH - (d - h) / 0.7 * (Z_HOCH - Z_BODEN), z))
    return z


def tft_monitor(mb, M, x, y, z_boden, richtung):
    """TFT-Monitor 19 Zoll (Bild 0,376 x 0,282 m) im hellgrauen Gehäuse 0,43 x 0,34 x 0,07 m mit Lüftungsschlitzen
    links und Sensor oben rechts, auf einer Säule vom Boden; Bildmitte 1,50 m über dem Boden. richtung: +1/-1
    = Bildschirm schaut nach +x/-x. UV: Rasterfeld 0 des Fahrgastinfo-Atlas (links oben)."""
    sp, ze = M["_fgi_raster"]
    zc = z_boden + 1.50
    add_box(mb, M["monitor_gehaeuse"], (0.07, 0.43, 0.34), (x, y, zc), r=0.018)
    n = np.array([float(richtung), 0.0, 0.0])
    ex = np.array([0.0, float(richtung), 0.0])             # für den Betrachter nach rechts (ex x ey = n)
    ey = np.array([0.0, 0.0, 1.0])
    vorn = np.array([x, y, zc]) + n * 0.036
    # Bildschirm (schwarzer Rand) und Bild
    _bildflaeche(mb, M["anzeige_innen_geh"], vorn, ex, ey, 0.39, 0.295)
    _bildflaeche(mb, M["fahrgastinfo"], vorn + n * 0.001, ex, ey, 0.376, 0.282, (0.0, 1.0 - 1.0 / ze, 1.0 / sp, 1.0))
    # Lüftungsschlitze links im Rahmen, Sensor oben rechts
    for k in range(7):
        _bildflaeche(mb, M["anzeige_innen_geh"], vorn - ex * 0.2 + ey * (-0.06 + 0.02 * k), ex, ey, 0.004, 0.012)
    _bildflaeche(mb, M["anzeige_innen_geh"], vorn + ex * 0.195 + ey * 0.155, ex, ey, 0.008, 0.008)
    # Säule vom Boden bis unter das Gehäuse (hinter dem Bildschirm)
    add_box(mb, M["monitor_gehaeuse"], (0.05, 0.08, zc - 0.17 - z_boden), (x - n[0] * 0.01, y, (zc - 0.17 + z_boden) / 2), r=0.01)


def led_innenanzeige(mb, M, x, richtung):
    """LED-Innenanzeige (orange, 160 x 19 Punkte) quer unter der Decke in Gangmitte, an zwei Stangen
    abgehängt; richtung +1/-1 = Anzeige schaut nach +x/-x. UV: Zeile 0 des Innenanzeige-Atlas."""
    zeilen = 2 * M["_n_ziele"]
    zc = DECKE - 0.15
    w, h = 0.88, 0.88 * 19 / 160
    add_box(mb, M["anzeige_innen_geh"], (0.07, w + 0.08, h + 0.07), (x, 0.0, zc), r=0.012)
    n = np.array([float(richtung), 0.0, 0.0])
    ex = np.array([0.0, float(richtung), 0.0])
    ey = np.array([0.0, 0.0, 1.0])
    _bildflaeche(mb, M["innenanzeige"], np.array([x, 0.0, zc]) + n * 0.036, ex, ey, w, h, (0.0, 1.0 - 1.0 / zeilen, 1.0, 1.0))
    for yy in (-0.32, 0.32):
        cylinder(mb, M["stange"], (x, yy, zc + h / 2 + 0.03), (x, yy, DECKE + 0.02), 0.008, 8)


def baue_innen(wg, G, M, L, name, parent, objs):
    lack = "hlb" if L.get("hlb") else "db"
    materialien_innen(M, lack)
    if "_ziele" in M and "fahrgastinfo" not in M:
        # Fahrgastinformation: TFT-Seiten je Ziel als Raster (Material "Licht_Fahrgastinfo") und
        # LED-Innenanzeige mit zwei Zeilen je Ziel (Material "Licht_Innenanzeige")
        import beschriftung as BS
        atlas, sp, ze = BS.fahrgastinfo_seiten(M["_ziele"], lack)
        img = bau.image_from_pil("Fahrgastinfo_" + lack, atlas)
        M["fahrgastinfo"] = bau.image_material("Licht_Fahrgastinfo", img, rough=0.15, emit_strength=1.0)
        M["_fgi_raster"] = (sp, ze)
        led = bau.image_from_pil("Innenanzeige_" + lack, BS.innenanzeige_atlas(M["_ziele"]))
        M["innenanzeige"] = bau.image_material("Licht_Innenanzeige", led, rough=0.2, emit_strength=2.0)
        M["_n_ziele"] = len(M["_ziele"])
        M["monitor_gehaeuse"] = bau.principled("Monitorgehaeuse", (0.60, 0.61, 0.63), rough=0.45)
        M["anzeige_innen_geh"] = bau.principled("Innenanzeige Gehaeuse", (0.035, 0.035, 0.04), rough=0.5)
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
        # Fensterrahmen innen: weiße Blende und tiefe Laibung bis zum Glas (Innenfoto HLB)
        for f in wg.fenster:
            fensterrahmen(raum, M, f.x, f.breite, side)
        # Heizungsverkleidung unter den Fenstern (weiß, unten Lüftungsschlitze) und Garderobenhaken
        for f in wg.fenster:
            zf = float(bodenhoehe(np.array([f.x]), G)[0])
            yv = side * (WAND_Y - 0.03)
            add_box(raum, M["heizung"], (1.56, 0.06, 0.50), (f.x, yv, zf + 0.31), r=0.01, seg=1)
            add_box(raum, M["lamellen"], (1.50, 0.064, 0.07), (f.x, yv, zf + 0.12), r=0.004, seg=1)
        for fa, fb in zip(sorted(f.x for f in wg.fenster)[:-1], sorted(f.x for f in wg.fenster)[1:]):
            if fb - fa < 2.2:
                xh = (fa + fb) / 2
                add_box(raum, M["haken"], (0.025, 0.035, 0.07), (xh, side * (WAND_Y - 0.02), 2.58), r=0.006, seg=1)
                add_box(raum, M["haken"], (0.025, 0.06, 0.02), (xh, side * (WAND_Y - 0.05), 2.555), r=0.006, seg=1)
        # Gepäckablage (Glas/Metall) über den Sitzen
        for a, b in _sitzbereiche(wg, G, x0, x1):
            add_box(raum, M["ablage"], (b - a, 0.34, 0.025), ((a + b) / 2, side * (WAND_Y - 0.20), 2.71), r=0.008)
            add_box(raum, M["ablage"], (b - a, 0.025, 0.05), ((a + b) / 2, side * (WAND_Y - 0.36), 2.70), r=0.008)
    # Decke mit Lichtbändern (Material Innenlicht: im Spiel schaltbar)
    _decke(raum, M, x0, x1)
    # LED-Innenanzeigen über den Übergängen bzw. der Führerstandstür, zum Abteil gewandt
    if "innenanzeige" in M:
        led_innenanzeige(raum, M, x0 + 0.10, 1)
        led_innenanzeige(raum, M, x1 - 0.10, -1)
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
    e2, e1 = sitz_erste(M, 2), sitz_erste(M, 1)
    # 1. Klasse: vorderer Teil der Endwagen bis zur Trennwand am Schild "1" (2,40 m hinter Fenster 2)
    x_erste = G["x_k"] - 7.90 if wg.art == "end" else None
    if x_erste is not None:
        trennwand(raum, M, x_erste, float(bodenhoehe(np.array([x_erste]), G)[0]))
    for (a, b) in _sitzbereiche(wg, G, x0, x1):
        n = int((b - a + 0.05) // SITZ_TEILUNG)
        if n < 1:
            continue
        off = a + (b - a - n * SITZ_TEILUNG) / 2
        for k in range(n):
            xg = off + (k + 0.5) * SITZ_TEILUNG
            z = float(bodenhoehe(np.array([xg]), G)[0])
            if x_erste is not None and xg > x_erste + 0.6:
                # 2+1: Zweierbank rechts, Einzelsitz links, je vis-à-vis
                for face in (-1, 1):
                    xs_ = xg - face * 0.55
                    sitze.extend(e2, mat4(np.diag([float(face), -1.0, 1.0]), (xs_, -0.13, z)))
                    sitze.extend(e1, mat4(np.diag([float(face), 1.0, 1.0]), (xs_, WAND_Y - 0.66, z)))
                for side in (-1, 1):
                    sitze.extend(tisch(M), mat4(np.diag([1.0, float(side), 1.0]), (xg, side * (WAND_Y - 0.21), z)))
                continue
            for side in (-1, 1):
                for face in (-1, 1):
                    xs_ = xg - face * 0.52
                    # Spiegelungen statt Drehungen, damit Gang- und Fensterseite stimmen
                    Mx = np.diag([float(face), float(side), 1.0])
                    sitze.extend(ds, mat4(Mx, (xs_, side * 0.27, z)))
                # Tisch am Fenster
                sitze.extend(tisch(M), mat4(np.diag([1.0, float(side), 1.0]), (xg, side * (WAND_Y - 0.21), z)))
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
        # Fahrgastinformation (Foto 1440, Leipzig Hbf): je Abteilseite ein TFT-Monitor (19 Zoll, 4:3) im
        # hellgrauen Gehäuse auf einer Säule, rechts vom Durchgang (vom Einstieg aus gesehen), zum Einstieg
        # gewandt; darüber unter der Decke die orange LED-Innenanzeige, zum Abteil gewandt.
        if "fahrgastinfo" in M:
            for sg in (-1, 1):
                tft_monitor(st, M, t.x + sg * 0.90, -sg * (WAND_Y - 0.27), Z_BODEN, -sg)
                led_innenanzeige(st, M, t.x + sg * 0.93, sg)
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
