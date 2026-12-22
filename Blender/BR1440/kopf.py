"""Kopf des 1440 (zweite Kopfform des Coradia Continental): Formen auf der Kopfhaut und Anbauteile.

Alle Umrisse der Front sind in der Frontansicht (y, z) angegeben, gemessen am Foto der
Überführungsfahrt an der Forstbrücke (1440 038) mit gelöster Kamera (Rückprojektion auf die
Frontebenen; Mittelwerte linke/rechte Seite):

  Frontscheibe   Oberkante z 3,47 (Mitte) .. 3,385 (Ecken y ±1,00), Seitenkanten bis (±0,77, 2,23)
  Kinnstück      grau, Oberkante 2,28 (y ±0,51), unten U-förmig bis 1,956 (Mitte), Alstom-Logo 2,12
  Leuchtenauge   schwarz, schräger Tropfen y 0,68..1,02, z 1,50..2,10; Leuchte (±0,78, 1,83)
  DB-Keks        Mitte 1,74, 0,40 x 0,28 m; Nummer 1,455..1,54
  Gesichtsbogen  über der Kupplungsnische: 1,407 (Mitte) .. 1,48 (y ±0,60)
  Band           hellgrau 0,93..1,17 (Front), Schürze darunter dunkelgrau bis 0,61
  Spitzenlicht   oben in der Haube: Gehäuse y ±0,15, z 3,57..3,80; Gitter z 3,82..3,98
  Haubenkante    seitlich z 3,66 (y ±1,36), Kopfnaht 2,95 hinter der Kupplungsebene
"""
import math
import numpy as np
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

import bau
from bau import MeshBuilder, tessellate, as_polys, densify_ring, mat4, add_lathe
import kasten as K

# ----------------------------------------------------------------- Umrisse (Frontansicht y, z)
SCHEIBE_OBEN = [(0.0, 3.467), (0.47, 3.457), (0.73, 3.43), (0.90, 3.405), (1.00, 3.385)]
SCHEIBE_SEITE = [(1.00, 3.385), (0.955, 3.10), (0.905, 2.80), (0.855, 2.50), (0.80, 2.30), (0.77, 2.225)]
FALTE = [(0.505, 2.275), (0.64, 2.25), (0.77, 2.225), (0.90, 2.19), (1.02, 2.14), (1.15, 2.07)]
KINN = [(0.505, 2.275), (0.48, 2.152), (0.42, 2.062), (0.31, 1.998), (0.16, 1.963), (0.0, 1.956)]
KINN_OBEN = [(0.0, 2.282), (0.25, 2.279), (0.40, 2.277), (0.505, 2.275)]
AUGE = [(1.00, 2.098), (0.90, 2.041), (0.80, 2.006), (0.70, 1.957), (0.665, 1.90), (0.657, 1.731),
        (0.657, 1.52), (0.678, 1.506), (0.729, 1.576), (0.786, 1.661), (0.858, 1.774), (0.930, 1.908), (0.988, 2.02)]
LAMPE = (0.775, 1.83)
LAMPE_R = 0.068
FERNLICHT = (0.862, 1.972)      # zweite, kleinere Linse oben außen im Auge
GESICHT_BOGEN = [(0.605, 1.478), (0.445, 1.438), (0.235, 1.413), (0.0, 1.407)]
NISCHE_Y = 0.605
BAND_FRONT = (0.93, 1.17)
BAND_SEITE = (0.95, 1.18)
HAUBE_KANTE_Z = 3.66
HAUBE_ECKE = (1.36, 3.66)
HLB_KANTE_Z = 3.36              # HLB: Oberkante des roten Bands seitlich am Kopf (Foto Bad Vilbel)
OBERLICHT = (0.15, 3.57, 3.80)        # halbe Breite, z unten, z oben
GITTER = [(-0.165, 3.822), (0.165, 3.822), (0.152, 3.975), (-0.152, 3.975)]


def mirror_path(pts):
    """Rechte Hälfte (y >= 0) zu einem symmetrischen Zug ergänzen (von -y nach +y). Die Hälfte darf von der
    Mitte nach außen oder von außen zur Mitte laufen."""
    p = np.asarray(pts, float)
    if abs(p[0, 0]) > abs(p[-1, 0]):
        p = p[::-1]
    left = p[::-1].copy()
    left[:, 0] *= -1
    if abs(p[0, 0]) < 1e-9:
        return np.vstack([left[:-1], p])
    return np.vstack([left, p])


def scheibe_poly_yz():
    """Frontscheibe in (y, z): Oberkante, Seitenkanten, Unterkante = Falte bis zum Kinn, Kinnoberkante."""
    oben = mirror_path(SCHEIBE_OBEN)                    # -1 .. +1
    seite_r = np.asarray(SCHEIBE_SEITE)                 # von der oberen Ecke nach unten (rechts, y > 0)
    unten_r = np.array([p for p in FALTE if p[0] <= 0.77])[::-1]      # 0.77 -> 0.505
    kinn = np.asarray(KINN_OBEN)[::-1]                  # 0.505 -> 0
    right = np.vstack([seite_r[1:], unten_r[1:], kinn[1:]])
    left = right[::-1].copy()
    left[:, 0] *= -1
    ring = np.vstack([oben, right, left[1:]])
    return Polygon(ring).buffer(0)


def kinn_poly_yz():
    top = mirror_path(KINN_OBEN)
    u = np.asarray(KINN)
    right = u[1:]
    left = right[::-1].copy()
    left[:, 0] *= -1
    ring = np.vstack([top, right, left[1:]])
    return Polygon(ring).buffer(0)


def auge_poly_yz(side):
    a = np.asarray(AUGE, float)
    a[:, 0] *= side
    return Polygon(a).buffer(0)


def nische_poly_yz():
    bogen = mirror_path(GESICHT_BOGEN)
    ring = np.vstack([[[-NISCHE_Y, K.Z_KOPF_U - 0.05]], bogen, [[NISCHE_Y, K.Z_KOPF_U - 0.05]]])
    return Polygon(ring).buffer(0)


def kappe_poly_uz(H):
    """Graue Haube auf der Kopfhaut (u, z): über der Scheibenoberkante, seitlich über HAUBE_KANTE_Z."""
    L = H.L
    # A-Säulen-Linie von der Scheibenecke zur Haubenecke (Frontansicht), dann seitlich waagerecht zur Naht
    yz_r = [(1.00, 3.385), (1.12, 3.48), (1.25, 3.58), HAUBE_ECKE]
    pts = []
    # rechte Seite (y < 0) von der Naht nach vorn
    u_ecke_r = float(H.uz_front(-HAUBE_ECKE[0], HAUBE_ECKE[1])[0])
    pts.append((-L, HAUBE_KANTE_Z))
    pts.append((u_ecke_r, HAUBE_KANTE_Z))
    for y, z in yz_r[::-1][1:]:
        pts.append((float(H.uz_front(-y, z)[0]), z))
    oben = mirror_path(SCHEIBE_OBEN)
    for y, z in oben[1:-1]:
        pts.append((float(H.uz_front(y, z)[0]), z))
    for y, z in yz_r:
        pts.append((float(H.uz_front(y, z)[0]), z))
    u_ecke_l = float(H.uz_front(HAUBE_ECKE[0], HAUBE_ECKE[1])[0])
    pts.append((u_ecke_l, HAUBE_KANTE_Z))
    pts.append((L, HAUBE_KANTE_Z))
    pts.append((L, H.z_top + 0.01))
    pts.append((-L, H.z_top + 0.01))
    # verdichten entlang der Frontteile: Polygon direkt (Punkte liegen dicht genug)
    return Polygon(pts).buffer(0)


def yz_poly_to_uz(H, poly, step=0.01):
    """shapely-Polygon (y, z) -> Polygon (u, z) über uz_front (Ring für Ring)."""
    out = []
    for p in as_polys(poly):
        ext = densify_ring(np.asarray(p.exterior.coords), step)
        e = np.stack([H.uz_front(ext[:, 0], ext[:, 1]), ext[:, 1]], 1)
        holes = []
        for r in p.interiors:
            c = densify_ring(np.asarray(r.coords), step)
            holes.append(np.stack([H.uz_front(c[:, 0], c[:, 1]), c[:, 1]], 1))
        out.append(Polygon(e, holes).buffer(0))
    return unary_union(out)


# ====================================================================== Kopf bauen
def baue_kopf(mbs, x_k, M, L):
    """Kopfhaut mit Lackflächen, Frontscheibe, Kinn, Leuchtenaugen, Kupplungsnische, Haube, Oberlicht und
    Gitter. Leuchten als eigene Teile in mbs['licht'] (Spitzenlicht/Schlusslicht getrennt)."""
    import kasten as K
    from wagen import region, laibung, rand_innen, Z_GLAS_IN
    H = K.Kopf(x_k)
    mb = mbs["kasten"]
    gu = H.grid_u(0.06)
    gz = H.grid_z(0.06)
    full = box(-H.L, H.z_bot, H.L, H.z_top)
    scheibe = yz_poly_to_uz(H, scheibe_poly_yz())
    kinn = yz_poly_to_uz(H, kinn_poly_yz())
    augen = [yz_poly_to_uz(H, auge_poly_yz(s)) for s in (-1, 1)]
    nische = yz_poly_to_uz(H, nische_poly_yz())
    oberlicht = yz_poly_to_uz(H, box(-OBERLICHT[0], OBERLICHT[1], OBERLICHT[0], OBERLICHT[2]))
    gitter = yz_poly_to_uz(H, Polygon(GITTER))
    kappe = kappe_poly_uz(H).difference(scheibe)
    loecher = unary_union([scheibe, nische, oberlicht, gitter] + augen)
    band = box(-H.L, BAND_FRONT[0], H.L, BAND_FRONT[1] + 0.005)
    schuerze = box(-H.L, H.z_bot - 0.1, H.L, BAND_FRONT[0])
    rest = full.difference(loecher)
    flaechen = [(kappe, M["haube"]), (kinn, M["haube"]), (band, M["band"]), (schuerze, M["schuerze"])]
    if L.get("hlb"):
        # HLB: rotes Gesicht und A-Säulen innerhalb der Charakterlinien, rotes Band oben ab 3,085 m
        # (Oberkante Gelb, Foto Bad Vilbel), gelbe Kopfseiten, dunkle Haube und Kinn, Schürze bis 1,06 m
        from wagen import HLB_GELB_O, HLB_SCHUERZE
        rot = H.front_zone().intersection(box(-H.L, 1.38, H.L, H.z_top + 1))
        oben = box(-H.L, HLB_GELB_O, H.L, H.z_top + 1)
        nische_rand = yz_poly_to_uz(H, box(-0.62, 0.95, 0.62, 1.45))
        # dunkle Dachkante seitlich am Kopf ab 3,36 m (Foto Bad Vilbel: über dem roten Band dunkel,
        # Foto ET 350: dunkle Verkleidung hinter der Haube)
        u_e = abs(float(H.uz_front(HAUBE_ECKE[0], HLB_KANTE_Z)[0]))
        seitlich = unary_union([box(u_e, HLB_KANTE_Z, H.L + 0.1, H.z_top + 1),
                                box(-H.L - 0.1, HLB_KANTE_Z, -u_e, H.z_top + 1)])
        kappe = unary_union([kappe, seitlich.difference(scheibe)])
        flaechen = [(kappe, M["haube"]), (kinn, M["haube"]), (nische_rand, M["hlb_rot"]),
                    (box(-H.L, 0, H.L, HLB_SCHUERZE), M["schuerze"]),
                    (unary_union([rot, oben]), M["hlb_rot"]), (full, M["hlb_gelb"])]
    for g, mat in flaechen:
        gg = rest.intersection(g)
        region(mb, H, gg, mat, gu, gz)
        rest = rest.difference(g)
    region(mb, H, rest, M["kasten"], gu, gz)
    # Innenverkleidung des Führerstands (hellgrau, nach innen gerichtet), ohne Scheibe und Nische
    region(mb, H, full.difference(scheibe.buffer(0.02)).difference(nische).intersection(box(-H.L, 1.15, H.L, H.z_top)),
           M["wand_innen"], H.grid_u(0.12), H.grid_z(0.12), off=-0.07, innen=True)
    # Frontscheibe: Glas leicht hinter der Haut, schwarzer Siebdruckrand, Laibung
    laibung(mb, H, scheibe, Z_GLAS_IN + 0.004, M["schwarz_glanz"])
    region(mbs["glas"], H, scheibe.buffer(-0.06), M["glas_front"], gu, gz, off=-Z_GLAS_IN)
    region(mbs["glas"], H, rand_innen(scheibe, 0.06), M["siebdruck"], gu, gz, off=-Z_GLAS_IN)
    # Leuchtenaugen: schwarze Mulde 6 cm tief
    for a in augen:
        laibung(mb, H, a, 0.06, M["schwarz_glanz"])
        region(mb, H, a, M["schwarz_glanz"], gu, gz, off=-0.06)
    # Oberlicht-Gehäuse und Gitter
    laibung(mb, H, oberlicht, 0.05, M["schwarz_glanz"])
    region(mb, H, oberlicht, M["schwarz_glanz"], gu, gz, off=-0.05)
    laibung(mb, H, gitter, 0.03, M["haube"])
    region(mb, H, gitter, M["haube"], gu, gz, off=-0.03)
    # Gitterschlitze: fünf schräge dunkle Schlitze im Gitterfeld
    for k in range(5):
        yc = -0.12 + 0.06 * k
        sl = Polygon([(yc - 0.012, 3.84), (yc + 0.012, 3.84), (yc + 0.028, 3.955), (yc + 0.004, 3.955)])
        sl_uz = yz_poly_to_uz(H, sl, 0.005)
        region(mb, H, sl_uz, M["schwarz"], gu, gz, off=-0.029)
    # Kupplungsnische: Kasten nach hinten (schwarz)
    laibung(mb, H, nische, 0.75, M["innen_schwarz"])
    xr = x_k - 1.75
    add_box_world(mb, M["innen_schwarz"], (xr, -NISCHE_Y, H.z_bot - 0.05), (xr + 0.02, NISCHE_Y, 1.50))
    # Kopfhaube oben
    kont = H.haube_kontur()
    poly = Polygon(np.vstack([kont, [[H.x_naht, kont[-1, 1]], [H.x_naht, kont[0, 1]]]])).buffer(0)
    uvr, tr = tessellate(poly, np.arange(H.x_naht - 0.2, x_k, 0.06), np.arange(-1.6, 1.6, 0.06))
    zr = H.haube_z(uvr[:, 0], uvr[:, 1])
    mb.add(np.stack([uvr[:, 0], uvr[:, 1], zr], 1), tr.tolist(), M["haube"], flip_to=np.tile([0, 0, 1.0], (len(uvr), 1)))
    # Stufe an der Kopfnaht (Kopf höher als der Wagenkasten): Fläche zwischen Kopf- und Kastenquerschnitt
    import wagen as W
    zs = np.linspace(H.z_bot, H.z_top, 120)
    us = np.full(len(zs), H.L)
    kp = H.surface(us, zs)
    ys = np.linspace(kp[-1, 1], 0, 20)[1:]
    top = np.stack([ys, H.haube_z(np.full(len(ys), H.x_naht + 0.01), ys)], 1)
    halbk = np.vstack([kp[:, 1:], top])
    kopfq = Polygon(np.vstack([halbk, (halbk[::-1] * [-1, 1])[1:]])).buffer(0)
    hq = W.querschnitt(H.z_bot)
    kastenq = Polygon(np.vstack([hq, (hq[::-1] * [-1, 1])[1:]])).buffer(0)
    stufe = kopfq.difference(kastenq)
    P2, T2 = bau.triangulate_2d(stufe)
    if len(T2):
        P3 = np.column_stack([np.full(len(P2), H.x_naht), P2])
        mb.add(P3, T2.tolist(), M["haube"], flip_to=np.tile([-1.0, 0, 0], (len(P3), 1)))
    # Leuchten in den Augen: runde Linse, innen weiß (Spitzenlicht), außen roter Ring (Schlusslicht)
    for s in (-1, 1):
        y, z = LAMPE[0] * s, LAMPE[1]
        u = float(H.uz_front(y, z)[0])
        P0 = H.place(np.array([u]), np.array([z]), -0.06 + 0.004)[0]
        n = H.normal(np.array([u]), np.array([z]))[0]
        R = bau.frame_from_axis(n)
        T = mat4(R, P0)
        add_lathe(mbs["licht_weiss"], M["licht_spitze"], [(0.0, 0.012), (0.040, 0.010), (0.044, 0.006)], 24, T)
        add_lathe(mbs["licht_rot"], M["licht_schluss"], [(0.046, 0.006), (0.064, 0.004), (0.068, 0.0)], 24, T)
        add_lathe(mb, M["leuchte_reflektor"], [(0.068, 0.0), (0.075, -0.004)], 24, T)
        # Fernlicht: kleinere Linse oben außen im Auge (schaltbar: Objekt Wk_Licht_Fern, Material "Licht_Fern")
        yf, zf = FERNLICHT[0] * s, FERNLICHT[1]
        uf = float(H.uz_front(yf, zf)[0])
        Pf = H.place(np.array([uf]), np.array([zf]), -0.06 + 0.004)[0]
        Tf = mat4(bau.frame_from_axis(H.normal(np.array([uf]), np.array([zf]))[0]), Pf)
        add_lathe(mbs["licht_fern"], M["licht_fern"], [(0.0, 0.010), (0.034, 0.008), (0.038, 0.004)], 20, Tf)
        add_lathe(mb, M["leuchte_reflektor"], [(0.038, 0.004), (0.044, -0.002)], 20, Tf)
    # Oberlicht: runde Linse
    u = float(H.uz_front(0.0, 3.685)[0])
    P0 = H.place(np.array([u]), np.array([3.685]), -0.05 + 0.004)[0]
    n = H.normal(np.array([u]), np.array([3.685]))[0]
    add_lathe(mbs["licht_weiss"], M["licht_spitze"], [(0.0, 0.012), (0.045, 0.010), (0.05, 0.005)], 24,
              mat4(bau.frame_from_axis(n), P0))
    return H


def add_box_world(mb, mat, lo, hi):
    bau.add_box_minmax(mb, mat, lo, hi)


# ====================================================================== Kupplung, Wischer
def baue_kupplung(mb, x_k, M, mb_e=None):
    """Scharfenberg-Kupplung (Typ 10) vereinfacht: Kopf mit Kegel und Trichter, E-Kontaktkästen, Schaft,
    Federtöpfe. Kupplungsebene bei x_k, Mitte 1,07 m über SO (Foto 1440 038)."""
    zc = 1.07
    x_k = x_k - 0.15             # Kupplungskopf steht im Foto etwas hinter der rechnerischen Kupplungsebene
    # Kupplungskopf (Gehäuse) – Vorderfläche in der Kupplungsebene
    bau.add_box(mb, M["kupplung"], (0.22, 0.34, 0.30), (x_k - 0.11, 0.0, zc), r=0.02)
    # Kegel (rechts) und Trichter (links) auf der Stirnfläche
    T = mat4(bau.rot_y(math.pi / 2), (x_k, -0.075, zc))
    add_lathe(mb, M["stahl"], [(0.055, 0.0), (0.05, 0.03), (0.025, 0.07), (0.0, 0.075)], 20, T)
    T2 = mat4(bau.rot_y(math.pi / 2), (x_k + 0.001, 0.075, zc))
    add_lathe(mb, M["schwarz"], [(0.0, -0.06), (0.03, -0.06), (0.06, 0.0)], 20, T2)
    add_lathe(mb, M["stahl"], [(0.06, 0.0), (0.075, 0.0)], 20, T2)
    # E-Kontaktkästen links und rechts (mit gelben Warnschildern); eigenes Netz mb_e, damit sie beim
    # Kuppeln nach vorn fahren können (Animation Kupplung_vorn / Kupplung_hinten)
    me = mb_e if mb_e is not None else mb
    for s in (-1, 1):
        bau.add_box(me, M["kupplung"], (0.20, 0.10, 0.22), (x_k - 0.12, s * 0.23, zc + 0.01), r=0.015)
        bau.add_box(me, M["gelb"], (0.002, 0.04, 0.035), (x_k - 0.019, s * 0.23, zc - 0.07), r=0.0)
        # Kontaktleiste vorn (dunkel, mit Stiften)
        bau.add_box(me, M["schwarz"], (0.012, 0.08, 0.16), (x_k - 0.016, s * 0.23, zc + 0.02), r=0.0)
    for s in (-1, 1):
        # Federtöpfe hinter dem Kopf
        bau.cylinder(mb, M["schwarz"], (x_k - 0.25, s * 0.18, zc - 0.02), (x_k - 0.55, s * 0.18, zc - 0.02), 0.06, 16)
    # Schaft in die Nische
    bau.cylinder(mb, M["kupplung"], (x_k - 0.20, 0.0, zc - 0.03), (x_k - 1.70, 0.0, zc - 0.05), 0.07, 18)
    # Luftleitungen
    for s in (-1, 1):
        path = np.array([(x_k - 0.20, s * 0.12, zc - 0.16), (x_k - 0.35, s * 0.14, zc - 0.30), (x_k - 0.7, s * 0.2, zc - 0.32)])
        bau.tube(mb, M["gummi"], bau.fillet_path(path, 0.08), 0.018, 10)
    # Abdeckplatten unten in der Nische (Foto: helle Bleche unter der Kupplung)
    bau.add_box(mb, M["schuerze"], (0.45, 0.50, 0.02), (x_k - 0.98, -0.30, 0.66), r=0.0)
    bau.add_box(mb, M["schuerze"], (0.45, 0.50, 0.02), (x_k - 0.98, 0.30, 0.66), r=0.0)


def baue_wischer(H, M):
    """Ein Scheibenwischer (rechts, Parkstellung schräg nach oben) als eigenes Netz."""
    mb = MeshBuilder()
    # Lage in Frontansicht (Foto 1440 038): Drehpunkt unten rechts neben dem Kinn, Blatt schräg nach oben links
    pivot = (0.60, 2.32)
    tip = (0.22, 3.28)
    n = 24
    ys = np.linspace(pivot[0], tip[0], n)
    zs = np.linspace(pivot[1], tip[1], n)
    U = H.uz_front(ys, zs)
    P = H.place(U, zs, 0.035)
    bau.tube(mb, M["schwarz"], P, 0.008, 8)
    # Blatt (schmale Leiste) etwas versetzt
    ys2 = np.linspace(pivot[0] - 0.02, tip[0] - 0.03, n)
    zs2 = np.linspace(pivot[1] + 0.12, tip[1] + 0.02, n)
    U2 = H.uz_front(ys2, zs2)
    P2 = H.place(U2, zs2, 0.015)
    bau.tube(mb, M["gummi"], P2[4:], 0.006, 6)
    # Lagerkappe
    Pp = H.place(H.uz_front(np.array([pivot[0]]), np.array([pivot[1]])), np.array([pivot[1]]), 0.0)[0]
    nn = H.normal(H.uz_front(np.array([pivot[0]]), np.array([pivot[1]])), np.array([pivot[1]]))[0]
    add_lathe(mb, M["schwarz"], [(0.03, 0.0), (0.028, 0.03), (0.0, 0.04)], 16, mat4(bau.frame_from_axis(nn), Pp))
    return mb, Pp, nn
