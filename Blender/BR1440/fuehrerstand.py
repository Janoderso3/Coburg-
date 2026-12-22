"""Führerstand des 1440 nach dem Foto "L08 857 Bf Leipzig Hbf, Führerstand 1440 4xx" (Wikimedia Commons,
CC BY-SA 4.0): mittiger Tf-Platz, blaues, um den Fahrer gezogenes Pult, schwarze Instrumententafel mit
Bildschirmen (links ETCS/Diagnose mit gelbem Tastenrahmen, Tacho-Bildschirm, Mitte und rechts weitere
Anzeigen), zwei Druckmesser, roter Notaus-Pilz, Fahr-/Bremshebel mit schwarzem Knauf, Schalterfelder,
Schwanenhals-Mikrofon, Tf-Sitz mit grauem Stoff, Riffelblechboden. Dazu Rückwand mit Tür, Decke,
Sonnenblende und die Zugzielanzeige hinter der Frontscheibe.
"""
import math
import numpy as np
from shapely.geometry import Polygon
from PIL import Image, ImageDraw, ImageFont
import bau
from bau import MeshBuilder, add_box, cylinder, tube, add_lathe, mat4, rot_x, rot_y, rot_z, fillet_path, sweep
import beschriftung as BS

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
Z_BODEN_FS = 1.18              # Führerstandsboden


def _tacho_bild(n=320):
    """Geschwindigkeitsanzeige wie im Foto: blauer Grund, weiße Skala 0–160 km/h, Zeiger, Textband."""
    img = Image.new("RGB", (n, int(n * 1.25)), (14, 48, 160))
    d = ImageDraw.Draw(img)
    c, cy = n / 2, n * 0.50
    r = n * 0.40
    f = ImageFont.truetype(FONT, int(n * 0.055))
    for k in range(0, 33):
        a = math.radians(225 - k * 270 / 32)
        lang = k % 4 == 0
        r0 = r * (0.80 if lang else 0.88)
        d.line([(c + r0 * math.cos(a), cy - r0 * math.sin(a)), (c + r * math.cos(a), cy - r * math.sin(a))],
               fill=(235, 240, 250), width=3 if lang else 2)
        if lang:
            t = str(k * 5)
            rt = r * 0.66
            d.text((c + rt * math.cos(a) - n * 0.03, cy - rt * math.sin(a) - n * 0.03), t, font=f, fill=(235, 240, 250))
    a = math.radians(225 - 80 * 270 / 160)
    d.line([(c, cy), (c + r * 0.78 * math.cos(a), cy - r * 0.78 * math.sin(a))], fill=(255, 255, 255), width=6)
    d.ellipse((c - 12, cy - 12, c + 12, cy + 12), fill=(240, 240, 240))
    for k in range(4):
        y = n * 0.98 + k * n * 0.05
        d.line([(n * 0.12, y), (n * 0.88, y)], fill=(200, 210, 240), width=2)
    d.text((c - n * 0.12, cy + r * 0.38), "80 km/h", font=f, fill=(255, 255, 255))
    return img


def _etcs_bild(w=400, h=320):
    """Großer Diagnosebildschirm links (Foto): schwarz, gelb umrandete Softkeys links und rechts,
    farbige Statusleiste oben, graue Balken, gelbes Band unten."""
    img = Image.new("RGB", (w, h), (12, 13, 16))
    d = ImageDraw.Draw(img)
    for k in range(9):
        for x0 in (6, w - 34):
            d.rectangle((x0, 10 + k * 33, x0 + 28, 36 + k * 33), outline=(240, 175, 20), width=3)
    farben = [(240, 240, 240), (240, 150, 30), (70, 140, 230), (240, 240, 240), (60, 180, 90)]
    for k, fc in enumerate(farben):
        d.rectangle((50 + k * 58, 18, 100 + k * 58, 40), fill=fc)
    d.rectangle((50, 50, w - 50, 70), fill=(60, 80, 110))
    for k in range(18):
        x = 60 + k * 16
        d.rectangle((x, 130 + (k % 4) * 8, x + 8, 230), fill=(205, 205, 210))
    d.rectangle((50, 250, w - 50, 272), fill=(235, 200, 40))
    d.rectangle((50, 280, w - 150, 296), fill=(70, 75, 85))
    return img


def _anzeige_bild(w=320, h=240, farbe=(60, 90, 140)):
    """Mittlerer Bildschirm (Foto: hellblau mit Kopfzeile und Text)."""
    img = Image.new("RGB", (w, h), (200, 215, 232))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, 30), fill=farbe)
    f = ImageFont.truetype(FONT, 16)
    d.text((10, 6), "Willkommen", font=f, fill=(255, 255, 255))
    for k in range(5):
        d.rectangle((14, 46 + k * 34, w - 14 - (k % 3) * 40, 60 + k * 34), fill=(120, 135, 160))
    return img


def _tastatur_bild(w=320, h=240):
    """Rechter Bildschirm (Foto: Eingabe der Zugdaten mit Zifferntastatur)."""
    img = Image.new("RGB", (w, h), (226, 230, 236))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, 28), fill=(40, 45, 55))
    f = ImageFont.truetype(FONT, 15)
    d.text((10, 5), "Zugdaten", font=f, fill=(255, 255, 255))
    d.rectangle((12, 40, w - 12, 64), fill=(255, 255, 255), outline=(120, 120, 130))
    ziffern = "789456123 0 "
    for k in range(12):
        x = 70 + (k % 3) * 62
        y = 76 + (k // 3) * 38
        d.rectangle((x, y, x + 54, y + 32), fill=(250, 250, 252), outline=(110, 115, 125), width=2)
        if ziffern[k].strip():
            d.text((x + 21, y + 7), ziffern[k], font=f, fill=(20, 20, 30))
    for k in range(5):
        d.rectangle((w - 44, 76 + k * 30, w - 14, 100 + k * 30), fill=(60, 150, 80) if k == 4 else (90, 95, 110))
    return img


def _bild_mat(name, img, emit=0.6):
    im = bau.image_from_pil(name, img)
    return bau.image_material(name, im, rough=0.15, emit_strength=emit)


def _bildflaeche(mb, mat, c, ex, ey, w, h, uv=(0.0, 0.0, 1.0, 1.0)):
    """Rechteck mit UV (u0, v0, u1, v1) in der Ebene (ex Breite, ey Höhe), Mitte c."""
    c, ex, ey = (np.asarray(v, float) for v in (c, ex, ey))
    P = np.array([c - ex * w / 2 - ey * h / 2, c + ex * w / 2 - ey * h / 2, c + ex * w / 2 + ey * h / 2, c - ex * w / 2 + ey * h / 2])
    n = np.cross(ex, ey)
    u0, v0, u1, v1 = uv
    mb.add(P, [(0, 1, 2, 3)], mat, uvs=np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), flip_to=np.tile(n, (4, 1)))


def _halbbreite_innen(xk, x, z, rand=0.08):
    """Halbe Innenbreite unter der Kopfhaut (Kopfmodul) bzw. Seitenwand (dahinter) bei (x, z)."""
    import kasten as K
    H = _kopf_cache.get(xk)
    if H is None:
        H = _kopf_cache[xk] = K.Kopf(xk)
    if x >= H.x_naht:
        u = H.uz_side(np.array([x]), np.array([z]), 1)
        y = float(H.place(u, np.array([z]), 0.0)[0][1])
    else:
        y = float(K.w_side(np.array([z]))[0])
    return y - rand


_kopf_cache = {}


def _haut_x(xk, y, z):
    """x der Kopfhaut (Front) bei (y, z) in der Frontansicht."""
    import kasten as K
    H = _kopf_cache.get(xk)
    if H is None:
        H = _kopf_cache[xk] = K.Kopf(xk)
    u = H.uz_front(np.array([y]), np.array([z]))
    return float(H.place(u, np.array([z]), 0.0)[0][0])


def baue(G, M, name, parent):
    xk = G["x_k"]
    mb = MeshBuilder()
    # Farben nach dem Führerstandsfoto: königsblaues, glänzendes Pult, dunkelblaue Instrumententafel,
    # blaugrauer Sitzstoff
    pult = bau.principled("Fuehrerpult blau", (0.018, 0.045, 0.55), rough=0.22, coat=0.6, coat_rough=0.05)
    tafel = bau.principled("Instrumententafel", (0.022, 0.028, 0.065), rough=0.4)
    stoff = bau.principled("Tf-Sitz Stoff", (0.10, 0.12, 0.18), rough=0.95)
    riffel = bau.principled("Riffelblech", (0.45, 0.46, 0.47), rough=0.35, metal=0.9)
    wand = M.get("wand_innen") or bau.principled("Innenwand", (0.72, 0.70, 0.66), rough=0.5)
    zb = Z_BODEN_FS
    x_rueck = xk - 3.95
    x_pult = xk - 1.50                         # Vorderkante Pult (unter der Scheibe)
    # Boden (endet hinter der Kupplungsnische, Rückwand der Nische bei x_k - 1,75; Umriss 6 cm innerhalb der
    # Kopfhaut) und Rückwand
    x_boden = min(x_pult + 0.25, xk - 1.78)
    xs_b = np.linspace(x_rueck, x_boden, 10)
    ys_b = np.minimum(1.30, np.array([_halbbreite_innen(xk, x, zb, rand=0.06) for x in xs_b]))
    boden = Polygon(np.vstack([np.stack([xs_b, -ys_b], 1), np.stack([xs_b[::-1], ys_b[::-1]], 1)])).buffer(0)
    bau.extrude_2d(mb, riffel, boden, 0.04, bau.plane_map((0, 0, zb - 0.04), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    add_box(mb, wand, (0.05, 2.7, 2.2), (x_rueck, 0, zb + 1.1), r=0.0)
    add_box(mb, M["tuer_innen"] if "tuer_innen" in M else wand, (0.03, 0.75, 1.95), (x_rueck + 0.03, 0.0, zb + 0.98), r=0.01)
    # Decke (endet hinter der Frontscheibe; die Scheibe liegt auf 3,4 m bei rund 1,9 m hinter der Kupplung).
    # Umriss folgt der Kopfhaut 8 cm innen, damit die Ecken nicht durch die Haut stoßen.
    x_decke = xk - 2.10
    xs = np.linspace(x_rueck, x_decke, 14)
    ys = np.minimum(1.25, np.array([_halbbreite_innen(xk, x, 3.47) for x in xs]))
    decke = Polygon(np.vstack([np.stack([xs, -ys], 1), np.stack([xs[::-1], ys[::-1]], 1)])).buffer(0)
    bau.extrude_2d(mb, wand, decke, 0.04, bau.plane_map((0, 0, 3.43), (1, 0, 0), (0, 1, 0), (0, 0, 1)))
    # Deckenleuchte (schaltbar: Material "Licht_Fuehrerstand")
    if "licht_fuehrerstand" in M:
        add_box(mb, M["licht_fuehrerstand"], (0.62, 0.30, 0.014), ((x_decke + x_rueck) / 2 - 0.05, 0, 3.43 - 0.007), r=0.004)
    # Pult: um den Fahrer gezogen (Bogen in der Draufsicht)
    n = 24
    ang = np.linspace(-1.15, 1.15, n)
    R0 = 0.80                                   # Radius der Pultvorderkante um den Fahrerplatz
    cx = x_pult - R0 + 0.05
    top = 2.06
    for i in range(n - 1):
        a0, a1 = ang[i], ang[i + 1]
        for (ra, rb, za, zb_) in ((R0, R0 + 0.55, top, top), (R0 + 0.55, R0 + 0.62, top, top + 0.42)):
            pass
    # Pultoberfläche als Ring-Sektor
    P, F, Nn = [], [], []
    for i, a in enumerate(ang):
        for r in (0.42, R0):
            P.append((cx + r * math.cos(a), r * math.sin(a) * 1.2, top))
    for i in range(n - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    mb.add(np.array(P), F, pult, flip_to=np.tile([0, 0, 1.0], (len(P), 1)))
    # Pultfront (zum Fahrer, senkrecht bis zum Boden)
    P2 = []
    for a in ang:
        P2.append((cx + 0.42 * math.cos(a), 0.42 * math.sin(a) * 1.2, top))
        P2.append((cx + 0.42 * math.cos(a), 0.42 * math.sin(a) * 1.2, zb + 0.05))
    F2 = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)]
    mb.add(np.array(P2), F2, pult, flip_to=np.array([(-math.cos(a), -math.sin(a), 0) for a in ang for _ in (0, 1)]))
    # Instrumententafel: schräg ansteigend hinter der Pultoberfläche. Tiefe je Winkel so begrenzt, dass die
    # blaue Abdeckung mindestens 7 cm hinter der Kopfhaut bleibt (Scheibe endet unten an den Kinnecken).
    def tiefe(a):
        for k in np.linspace(1.0, 0.2, 33):
            r = R0 + 0.30 * k
            y = r * math.sin(a) * 1.2
            if cx + r * math.cos(a) < _haut_x(xk, y, top + 0.38) - 0.07:
                return k
        return 0.2
    kk = [tiefe(a) for a in ang]
    P3 = []
    for a, k in zip(ang, kk):
        P3.append((cx + R0 * math.cos(a), R0 * math.sin(a) * 1.2, top))
        P3.append((cx + (R0 + 0.22 * k) * math.cos(a), (R0 + 0.22 * k) * math.sin(a) * 1.2, top + 0.40))
    F3 = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)]
    mb.add(np.array(P3), F3, tafel, flip_to=np.array([(-math.cos(a), -math.sin(a), 0.6) for a in ang for _ in (0, 1)]))
    # Abdeckung oben (blau) bis zur Scheibe
    P4 = []
    for a, k in zip(ang, kk):
        P4.append((cx + (R0 + 0.22 * k) * math.cos(a), (R0 + 0.22 * k) * math.sin(a) * 1.2, top + 0.40))
        P4.append((cx + (R0 + 0.30 * k) * math.cos(a), (R0 + 0.30 * k) * math.sin(a) * 1.2, top + 0.38))
    mb.add(np.array(P4), F3, pult, flip_to=np.tile([0, 0, 1.0], (len(P4), 1)))
    # Bildschirme auf der Tafel
    def tafelpunkt(a, f):
        r = R0 + 0.22 * f * float(np.interp(a, ang, kk))
        return np.array([cx + r * math.cos(a), r * math.sin(a) * 1.2, top + 0.40 * f])
    # Anordnung wie im Foto (vom Fahrer aus): links der große Diagnosebildschirm, dann Tacho, Tastenfeld,
    # Mittelbildschirm, rechts die Zugdateneingabe, ganz rechts Druckmesser und Notaus (a > 0 = links)
    bilder = [(0.80, "Licht_Anzeige_ETCS", _etcs_bild(), 0.34, 0.27), (0.38, "Licht_Anzeige_Tacho", _tacho_bild(), 0.20, 0.25),
              (0.0, "Licht_Anzeige_Mitte", _anzeige_bild(), 0.26, 0.19),
              (-0.42, "Licht_Anzeige_rechts", _tastatur_bild(), 0.24, 0.18)]
    for a, nm, img, w, h in bilder:
        c = tafelpunkt(a, 0.55)
        t = tafelpunkt(a - 0.01, 0.55) - tafelpunkt(a + 0.01, 0.55)     # für den Fahrer nach rechts
        ex = t / np.linalg.norm(t)
        ey = tafelpunkt(a, 0.8) - tafelpunkt(a, 0.3)
        ey /= np.linalg.norm(ey)
        n = np.cross(ex, ey)
        _bildflaeche(mb, _bild_mat(nm, img), c + n * 0.005, ex, ey, w, h)
    # Reihe farbiger Leuchttasten oben in der Mitte und Tastenfeld zwischen Tacho und Mittelbildschirm (Foto)
    farben = [(0.85, 0.85, 0.85), (0.8, 0.05, 0.03), (0.85, 0.35, 0.02), (0.85, 0.35, 0.02), (0.05, 0.3, 0.8),
              (0.85, 0.85, 0.85), (0.05, 0.5, 0.1), (0.85, 0.6, 0.02)]
    for k, fc in enumerate(farben):
        a = 0.16 - 0.045 * k
        p = np.array([cx + (R0 + 0.25) * math.cos(a), (R0 + 0.25) * math.sin(a) * 1.2, top + 0.40])
        add_box(mb, bau.principled(f"Leuchttaste {k}", fc, rough=0.3, emit=fc, emit_strength=0.8), (0.024, 0.024, 0.012),
                p, r=0.003)
    for k in range(12):
        a = 0.22 - 0.035 * (k % 3)
        f = 0.50 + 0.09 * (k // 3)
        c = tafelpunkt(a, f)
        nrm = np.cross(tafelpunkt(a - 0.01, f) - tafelpunkt(a + 0.01, f), tafelpunkt(a, f + 0.1) - tafelpunkt(a, f - 0.1))
        nrm /= np.linalg.norm(nrm)
        fc = [(0.05, 0.3, 0.8), (0.85, 0.35, 0.02), (0.8, 0.05, 0.03), (0.85, 0.85, 0.85)][k % 4]
        add_box(mb, bau.principled(f"Taste {k % 4}", fc, rough=0.35), (0.022, 0.022, 0.012), c + nrm * 0.006,
                r=0.003, rot=bau.frame_from_axis(nrm))
    # Einlegeplatten auf der Pultfläche (dunkler, mit Schaltern), wie im Foto links und rechts
    for a in (0.62, -0.30):
        pp = np.array([cx + 0.61 * math.cos(a), 0.61 * math.sin(a) * 1.2, top + 0.006])
        add_box(mb, tafel, (0.30, 0.26, 0.012), pp, r=0.02, rot=rot_z(a))
    # Druckmesser und Notaus rechts
    for a, f in ((-0.78, 0.65), (-0.78, 0.35)):
        c = tafelpunkt(a, f)
        nrm = np.cross(tafelpunkt(a - 0.01, f) - tafelpunkt(a + 0.01, f), tafelpunkt(a, f + 0.1) - tafelpunkt(a, f - 0.1))
        nrm /= np.linalg.norm(nrm)
        add_lathe(mb, bau.principled("Druckmesser", (0.9, 0.9, 0.88), rough=0.2), [(0.0, 0.0), (0.045, 0.0), (0.05, 0.01)], 20,
                  mat4(bau.frame_from_axis(nrm), c))
    c = tafelpunkt(-0.98, 0.6)
    add_lathe(mb, bau.principled("Notaus", (0.6, 0.02, 0.02), rough=0.3), [(0.0, 0.035), (0.045, 0.03), (0.05, 0.0), (0.03, -0.03)], 20,
              mat4(None, c + np.array([0, 0, 0.0])))
    # Fahr-/Bremshebel links der Mitte, Schalter
    hp = np.array([cx + 0.62 * math.cos(0.45), 0.62 * math.sin(0.45) * 1.2, top])
    add_box(mb, tafel, (0.24, 0.16, 0.02), hp + [0, 0, 0.01], r=0.01)
    cylinder(mb, tafel, hp + [0, 0, 0.01], hp + [0.0, 0.0, 0.16], 0.012, 8)
    add_lathe(mb, tafel, [(0.0, -0.03), (0.035, -0.02), (0.035, 0.02), (0.0, 0.035)], 16, mat4(None, hp + [0, 0, 0.19]))
    for k in range(8):
        a = -0.1 - 0.06 * k
        p = np.array([cx + 0.66 * math.cos(a), 0.66 * math.sin(a) * 1.2, top + 0.005])
        add_lathe(mb, bau.principled("Taster", (0.85, 0.85, 0.82) if k % 3 else (0.7, 0.1, 0.05), rough=0.3),
                  [(0.0, 0.012), (0.014, 0.01), (0.016, 0.0)], 12, mat4(None, p))
    # Joystick mit gelbem Knopf (links)
    jp = np.array([cx + 0.62 * math.cos(0.85), 0.62 * math.sin(0.85) * 1.2, top])
    cylinder(mb, tafel, jp, jp + [0, 0, 0.08], 0.008, 8)
    add_lathe(mb, bau.principled("Knopf gelb", (0.9, 0.7, 0.02), rough=0.3), [(0.0, -0.015), (0.018, 0.0), (0.0, 0.016)], 12,
              mat4(None, jp + [0, 0, 0.09]))
    # Mikrofon (Schwanenhals)
    mp = tafelpunkt(-0.18, 1.0)
    tube(mb, tafel, fillet_path(np.array([mp, mp + [-0.05, 0, 0.18], mp + [-0.18, -0.02, 0.26]]), 0.08), 0.008, 8)
    # Tf-Sitz (Mitte)
    xs = cx - 0.30
    add_box(mb, stoff, (0.48, 0.50, 0.10), (xs, 0.0, zb + 0.55), r=0.04)
    add_box(mb, stoff, (0.12, 0.50, 0.62), (xs - 0.27, 0.0, zb + 0.92), r=0.05, rot=rot_y(math.radians(-10)))
    add_box(mb, tafel, (0.10, 0.30, 0.20), (xs - 0.33, 0.0, zb + 1.33), r=0.05)
    cylinder(mb, tafel, (xs, 0, zb), (xs, 0, zb + 0.5), 0.05, 12)
    add_box(mb, tafel, (0.55, 0.55, 0.04), (xs, 0, zb + 0.02), r=0.02)
    for s in (-1, 1):
        add_box(mb, tafel, (0.30, 0.05, 0.04), (xs + 0.02, s * 0.30, zb + 0.78), r=0.015)
    # Sonnenblende
    add_box(mb, bau.principled("Sonnenblende", (0.05, 0.05, 0.06), rough=0.3, alpha=0.6), (0.02, 0.80, 0.22),
            (xk - 2.15, 0.0, 3.22), r=0.0, rot=rot_y(math.radians(30)))
    ob = mb.build(name + "_Fuehrerstand", None, parent)
    # Zugzielanzeige hinter der Frontscheibe (oben), eigenes Objekt mit Material "Zugziel"
    return ob


def _dunkler_grund(mat, faktor):
    """Grundfarbe = Textur x faktor (glTF: baseColorFactor), Leuchten weiter mit voller Textur."""
    nt = mat.node_tree
    b = nt.nodes.get("Principled BSDF")
    lk = [l for l in nt.links if l.to_socket == b.inputs["Base Color"]]
    if not lk or lk[0].from_node.type != "TEX_IMAGE":
        return
    tex = lk[0].from_node
    nt.links.remove(lk[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs["A"])
    mix.inputs["B"].default_value = (faktor, faktor, faktor, 1.0)
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])


def zugziel(text, name, xk, parent, H=None, seite_x=None):
    """Zugzielanzeige als eigenes Objekt (Material "Zugziel", Textur austauschbar): Front oben hinter der
    Scheibe, mit seite_x zusätzlich je Seite eine Anzeige oben im Fenster bei x = seite_x (HLB, Foto Bad
    Vilbel: Fenster 5 des Endwagens). Rückgabe Objekt."""
    import masse as MA
    ziele = MA.zugziele(text)
    img = BS.zugziel_atlas(ziele)
    im = bau.image_from_pil("Zugziel_" + name, img)
    mat = bau.image_material("Zugziel", im, rough=0.2, emit_strength=2.5)
    _dunkler_grund(mat, 0.08)                   # ausgeschaltet: dunkle Anzeige statt oranger Schrift
    zeilen = 2 * len(ziele)                             # je Ziel: Ziel und "über …"
    zeile = (0.0, 1.0 - 1.0 / zeilen, 1.0, 1.0)         # Zeile 0 (oben im Bild)
    mb = MeshBuilder()
    # Lage: oberer Rand der Frontscheibe, Mitte (Foto: "S4 Ansbach" über ~60 % der Breite)
    w, h = 1.10, 0.13
    zc = 3.33
    if H is not None:
        u = H.uz_front(np.array([0.0]), np.array([zc]))
        P = H.place(u, np.array([zc]), -0.06)[0]
        n = H.normal(u, np.array([zc]))[0]
    else:
        P = np.array([xk - 1.86, 0, zc])
        n = np.array([0.85, 0, 0.5])
    ey = np.array([0, 0, 1.0]) - n * n[2]
    ey /= np.linalg.norm(ey)
    ex = np.cross(ey, n)
    ex /= np.linalg.norm(ex)
    _bildflaeche(mb, mat, P, ex, ey, w, h, zeile)
    # Gehäuse
    gehaeuse = bau.principled("Anzeigegehaeuse", (0.02, 0.02, 0.02), rough=0.6)
    add_box(mb, gehaeuse, (0.04, w + 0.03, h + 0.03), P - n * 0.03, r=0.0, rot=np.column_stack([n, ex, ey]))
    # helle Leiste darüber (Unterkante der Rollokassette; auf allen Fotos als heller Strich über der Anzeige)
    leiste = bau.principled("Rolloleiste", (0.70, 0.71, 0.73), rough=0.3, metal=0.6)
    add_box(mb, leiste, (0.025, w + 0.12, 0.012), P + ey * (h / 2 + 0.032) - n * 0.02, r=0.0,
            rot=np.column_stack([n, ex, ey]))
    if seite_x is not None:
        from wagen import SeiteXZ, FENSTER_O
        ws = 0.90
        hs = ws * 19 / 160                       # Seitenverhältnis der LED-Textur
        zs = FENSTER_O - 0.07 - hs / 2
        for side in (-1, 1):
            S = SeiteXZ(side)
            Ps = S.place(np.array([seite_x]), np.array([zs]), -0.035)[0]
            ns = np.array([0.0, float(side), 0.0])
            exs = np.array([-float(side), 0.0, 0.0])      # Text läuft für den Betrachter von links nach rechts
            eys = np.array([0.0, 0.0, 1.0])
            _bildflaeche(mb, mat, Ps, exs, eys, ws, hs, zeile)
            add_box(mb, gehaeuse, (ws + 0.04, 0.03, hs + 0.05), Ps - ns * 0.017, r=0.0)
    ob = mb.build(name + "_Zugziel", None, parent)
    ob["zugziel_text"] = text
    ob["zugziel_liste"] = [z for z, u in ziele]
    ob["zugziel_ueber"] = [u for z, u in ziele]
    ob["zugziel_zeilen"] = zeilen
    return ob
