"""Kopf des 1440 (zweite Kopfform des Coradia Continental): Formen auf der Kopfhaut und Anbauteile.

Alle Umrisse der Front sind in der Frontansicht (y, z) angegeben, gemessen am Foto der
Überführungsfahrt an der Forstbrücke (1440 038) mit gelöster Kamera (Rückprojektion auf die
Frontebenen; Mittelwerte linke/rechte Seite):

  Frontscheibe   Oberkante z 3,47 (Mitte) .. 3,385 (Ecken y ±1,00), Seitenkanten bis an die Kinnecken
                 (±0,505, 2,275); HLB-Fotos ET 270/348/350 und DB 1440 534 (2026 nachgemessen)
  Kinnstück      grau, Oberkante 2,28 (y ±0,51), unten U-förmig bis 1,956 (Mitte), Alstom-Logo 2,12
  Leuchtenauge   schwarz, schräger Tropfen y 0,62..1,00, z 1,47..2,09 (Innenkante bündig mit der Nische);
                 Leuchte (±0,78, 1,83)
  Fuge           dunkle Lackfuge von der Kinnecke nach außen (Falte), Fotos ET 270, 1440 534
  DB-Keks        Mitte 1,74, 0,40 x 0,28 m; Nummer 1,455..1,54
  Gesichtsbogen  über der Kupplungsnische: 1,39 (Mitte) .. 1,47 (y ±0,62)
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
# Seitenkanten laufen bis an die oberen Kinnecken (Fotos ET 270 frontal, ET 348, 1440 534): Scheibe und Kinn
# bilden ein durchgehendes dunkles Schild; Linie leicht nach außen gewölbt
SCHEIBE_SEITE = [(1.00, 3.385), (0.904, 3.108), (0.793, 2.830), (0.657, 2.553), (0.567, 2.386), (0.505, 2.275)]
FALTE = [(0.505, 2.275), (0.64, 2.25), (0.77, 2.225), (0.90, 2.19), (1.02, 2.14), (1.15, 2.07)]   # Fuge nach außen
KINN = [(0.505, 2.275), (0.48, 2.152), (0.42, 2.062), (0.31, 1.998), (0.16, 1.963), (0.0, 1.956)]
KINN_OBEN = [(0.0, 2.282), (0.25, 2.279), (0.40, 2.277), (0.505, 2.275)]
AUGE = [(1.00, 2.09), (0.90, 2.035), (0.80, 1.995), (0.70, 1.948), (0.632, 1.895), (0.622, 1.731),
        (0.622, 1.50), (0.645, 1.47), (0.705, 1.55), (0.772, 1.648), (0.852, 1.770), (0.928, 1.905), (0.988, 2.02)]
LAMPE = (0.775, 1.83)
LAMPE_R = 0.068
GESICHT_BOGEN = [(0.62, 1.468), (0.45, 1.42), (0.24, 1.395), (0.0, 1.39)]
NISCHE_Y = 0.62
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
    """Frontscheibe in (y, z): Oberkante, Seitenkanten bis zu den Kinnecken, Kinnoberkante."""
    oben = mirror_path(SCHEIBE_OBEN)                    # -1 .. +1
    seite_r = np.asarray(SCHEIBE_SEITE)                 # von der oberen Ecke bis zur Kinnecke (rechts, y > 0)
    kinn = np.asarray(KINN_OBEN)[::-1]                  # 0.505 -> 0
    right = np.vstack([seite_r[1:], kinn[1:]])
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


def fuge_poly_yz(breite=0.012):
    """Lackfuge von den Kinnecken nach außen (beide Seiten)."""
    from shapely.geometry import LineString
    f = np.asarray([p for p in FALTE if p[0] <= 1.03], float)       # endet an der Charakterlinie
    return unary_union([LineString(f * [s, 1]).buffer(breite / 2, cap_style=2) for s in (-1, 1)])


def unten_gelb_poly_yz(side):
    """HLB: gelbe untere Ecke außerhalb von Auge und Nische (Fotos ET 270, ET 348, ET 350)."""
    a = [(NISCHE_Y, -1.0), (NISCHE_Y, GESICHT_BOGEN[0][1])] + [p for p in AUGE if p[1] < 1.6 and p[0] > 0.63] + \
        [(0.705, 1.55), (0.772, 1.648), (0.852, 1.770), (0.928, 1.905), (0.988, 2.02), (1.00, 2.09), (2.6, 2.09), (2.6, -1.0)]
    a = np.asarray(a, float)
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
    oberlicht = yz_poly_to_uz(H, bau.rrect(-OBERLICHT[0], OBERLICHT[1], OBERLICHT[0], OBERLICHT[2], 0.035))
    gitter = yz_poly_to_uz(H, Polygon(GITTER))
    kappe = kappe_poly_uz(H).difference(scheibe)
    loecher = unary_union([scheibe, nische, oberlicht, gitter] + augen)
    band = box(-H.L, BAND_FRONT[0], H.L, BAND_FRONT[1] + 0.005)
    schuerze = box(-H.L, H.z_bot - 0.1, H.L, BAND_FRONT[0])
    rest = full.difference(loecher)
    fuge = yz_poly_to_uz(H, fuge_poly_yz(), 0.004)
    flaechen = [(fuge, M["schwarz"]), (kappe, M["haube"]), (kinn, M["haube"]), (band, M["band"]), (schuerze, M["schuerze"])]
    if L.get("hlb"):
        # HLB: rotes Gesicht und A-Säulen innerhalb der Charakterlinien, rotes Band oben ab 3,085 m
        # (Oberkante Gelb, Foto Bad Vilbel), gelbe Kopfseiten, dunkle Haube und Kinn, Schürze bis 1,06 m
        from wagen import HLB_GELB_O, HLB_SCHUERZE
        rot = H.front_zone().intersection(box(-H.L, 1.30, H.L, H.z_top + 1))
        oben = box(-H.L, HLB_GELB_O, H.L, H.z_top + 1)
        # unter den Augen und neben der Nische gelb (Fotos ET 270, ET 348, ET 350)
        gelb_unten = unary_union([yz_poly_to_uz(H, unten_gelb_poly_yz(s)) for s in (-1, 1)])
        rot = unary_union([rot, oben]).difference(gelb_unten)
        # dunkle Dachkante seitlich am Kopf ab 3,36 m (Foto Bad Vilbel: über dem roten Band dunkel,
        # Foto ET 350: dunkle Verkleidung hinter der Haube)
        u_e = abs(float(H.uz_front(HAUBE_ECKE[0], HLB_KANTE_Z)[0]))
        seitlich = unary_union([box(u_e, HLB_KANTE_Z, H.L + 0.1, H.z_top + 1),
                                box(-H.L - 0.1, HLB_KANTE_Z, -u_e, H.z_top + 1)])
        kappe = unary_union([kappe, seitlich.difference(scheibe)])
        flaechen = [(fuge, M["schwarz"]), (kappe, M["haube"]), (kinn, M["haube"]),
                    (box(-H.L, 0, H.L, HLB_SCHUERZE), M["schuerze"]), (rot, M["hlb_rot"]), (full, M["hlb_gelb"])]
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
    # schwarzer Siebdruck: 8,5 cm an Ober- und Seitenkanten, unten breiter bis z 2,42 (Fotos: unterer
    # Scheibenteil dunkel, Pult nicht zu sehen)
    klar = scheibe.buffer(-0.085).intersection(box(-H.L, 2.42, H.L, H.z_top))
    region(mbs["glas"], H, klar, M["glas_front"], gu, gz, off=-Z_GLAS_IN)
    region(mbs["glas"], H, scheibe.difference(klar), M["siebdruck"], gu, gz, off=-Z_GLAS_IN)
    # Leuchtenaugen: schwarze Mulde 6 cm tief
    for a in augen:
        laibung(mb, H, a, 0.06, M["schwarz_glanz"])
        region(mb, H, a, M["schwarz_glanz"], gu, gz, off=-0.06)
    # Oberlicht-Gehäuse und Gitter; vor der Leuchte eine hellgraue, durchscheinende Abdeckscheibe bündig zur
    # Haut (Fotos ET 348, ET 270, 1440 534)
    laibung(mb, H, oberlicht, 0.05, M["schwarz_glanz"])
    region(mb, H, oberlicht, M["schwarz_glanz"], gu, gz, off=-0.05)
    region(mbs["glas"], H, oberlicht, M["glas_oberlicht"], gu, gz, off=-0.006)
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
    # Leuchten in den Augen (Fotos ET 270, ET 348, ET 352): je Auge eine runde LED-Leuchte. Dunkles
    # Abschlussglas (immer sichtbar); davor eine weiße (Wk_Licht_Spitze) und eine rote Scheibe
    # (Wk_Licht_Schluss) gleicher Größe, von denen je Fahrtrichtung eine eingeblendet wird. Keine eigene
    # Fernlicht-Linse: das Fernlicht ist dieselbe Leuchte, heller (Extras "lichter": Licht_Spitze.staerke_fern).
    for s in (-1, 1):
        y, z = LAMPE[0] * s, LAMPE[1]
        u = float(H.uz_front(y, z)[0])
        P0 = H.place(np.array([u]), np.array([z]), -0.06 + 0.004)[0]
        n = H.normal(np.array([u]), np.array([z]))[0]
        R = bau.frame_from_axis(n)
        T = mat4(R, P0)
        add_lathe(mb, M["leuchte_glas"], [(0.0, 0.003), (0.068, 0.0)], 32, T)
        add_lathe(mb, M["leuchte_reflektor"], [(0.068, 0.0), (0.075, -0.004)], 32, T)
        add_lathe(mbs["licht_rot"], M["licht_schluss"], [(0.0, 0.007), (0.060, 0.006), (0.064, 0.004)], 32, T)
        add_lathe(mbs["licht_weiss"], M["licht_spitze"], [(0.0, 0.010), (0.060, 0.009), (0.064, 0.007)], 32, T)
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
    """Scharfenberg-Kupplung (Typ 10): dunkler Kopf mit Kegel (rechts) und Trichter (links), Abstand 0,24 m,
    E-Kontaktkästen außen mit gelben Warndreiecken, helles Abdeckblech oben, Entkupplungshebel unten,
    Schaft, Federtöpfe. Kupplungsebene bei x_k, Mitte 1,07 m über SO (Fotos 1440 038, ET 348, ET 270;
    Breite über alles rund 0,85 m)."""
    zc = 1.07
    x_k = x_k - 0.15             # Kupplungskopf steht im Foto etwas hinter der rechnerischen Kupplungsebene
    # Kupplungskopf (Gehäuse) und Stirnplatte – Vorderfläche in der Kupplungsebene
    bau.add_box(mb, M["kupplung"], (0.24, 0.42, 0.30), (x_k - 0.14, 0.0, zc), r=0.025)
    bau.add_box(mb, M["kupplung"], (0.03, 0.46, 0.34), (x_k - 0.015, 0.0, zc), r=0.02)
    # Kegel mit Haken (rechts, y < 0) und Trichter (links)
    T = mat4(bau.rot_y(math.pi / 2), (x_k, -0.12, zc))
    add_lathe(mb, M["stahl"], [(0.085, 0.0), (0.08, 0.035), (0.05, 0.08), (0.0, 0.09)], 24, T)
    bau.add_box(mb, M["kupplung"], (0.05, 0.03, 0.10), (x_k + 0.075, -0.12, zc), r=0.008)
    T2 = mat4(bau.rot_y(math.pi / 2), (x_k + 0.001, 0.12, zc))
    add_lathe(mb, M["schwarz"], [(0.0, -0.08), (0.04, -0.08), (0.085, 0.0)], 24, T2)
    add_lathe(mb, M["stahl"], [(0.085, 0.0), (0.10, 0.0)], 24, T2)
    # Abdeckblech oben (hell, über Kopf und E-Kontaktkästen)
    bau.add_box(mb, M["kupplung_blech"], (0.30, 0.82, 0.012), (x_k - 0.12, 0.0, zc + 0.182), r=0.004)
    # Entkupplungshebel unten (schräg hängend)
    bau.cylinder(mb, M["stahl"], (x_k - 0.03, 0.03, zc - 0.17), (x_k + 0.06, 0.11, zc - 0.43), 0.014, 10)
    # E-Kontaktkästen links und rechts (mit gelben Warndreiecken); eigenes Netz mb_e, damit sie beim
    # Kuppeln nach vorn fahren können (Animation Kupplung_vorn / Kupplung_hinten)
    me = mb_e if mb_e is not None else mb
    for s in (-1, 1):
        bau.add_box(me, M["kupplung"], (0.22, 0.13, 0.27), (x_k - 0.13, s * 0.33, zc + 0.01), r=0.015)
        # Warndreieck unten an der Stirnseite
        tri = mat4(bau.rot_y(math.pi / 2), (x_k - 0.019, s * 0.33 - 0.025 * s, zc - 0.085))
        add_lathe(me, M["gelb"], [(0.028, 0.0), (0.0, 0.0)], 3, tri, a0=math.pi, a1=3 * math.pi, smooth=False)
        # Kontaktleiste vorn (dunkel)
        bau.add_box(me, M["schwarz"], (0.012, 0.10, 0.17), (x_k - 0.016, s * 0.33, zc + 0.035), r=0.0)
    for s in (-1, 1):
        # Federtöpfe hinter dem Kopf
        bau.cylinder(mb, M["schwarz"], (x_k - 0.27, s * 0.18, zc - 0.02), (x_k - 0.57, s * 0.18, zc - 0.02), 0.06, 16)
    # Schaft in die Nische
    bau.cylinder(mb, M["kupplung"], (x_k - 0.22, 0.0, zc - 0.03), (x_k - 1.70, 0.0, zc - 0.05), 0.07, 18)
    # Luftleitungen; rechts ein roter Schlauchgriff (Foto ET 348)
    for s in (-1, 1):
        path = np.array([(x_k - 0.22, s * 0.12, zc - 0.16), (x_k - 0.37, s * 0.14, zc - 0.30), (x_k - 0.7, s * 0.2, zc - 0.32)])
        bau.tube(mb, M["gummi"], bau.fillet_path(path, 0.08), 0.018, 10)
    griff = np.array([(x_k - 0.10, 0.43, zc - 0.02), (x_k - 0.02, 0.47, zc - 0.12), (x_k - 0.04, 0.46, zc - 0.30),
                      (x_k - 0.12, 0.43, zc - 0.22)])
    bau.tube(mb, M["griff_rot"], bau.fillet_path(griff, 0.05), 0.011, 8)
    # Abdeckplatten unten in der Nische (Foto: helle Bleche unter der Kupplung)
    bau.add_box(mb, M["schuerze"], (0.45, 0.50, 0.02), (x_k - 0.98, -0.30, 0.66), r=0.0)
    bau.add_box(mb, M["schuerze"], (0.45, 0.50, 0.02), (x_k - 0.98, 0.30, 0.66), r=0.0)


def baue_wischer(H, M, nach_aussen=False):
    """Ein Scheibenwischer (Parkstellung schräg nach oben) als eigenes Netz. Drehpunkt unten in der Scheibe
    0,27 m links der Mitte (Fotos ET 348, 1440 534); Blatt bei der DB nach innen geneigt, bei der HLB
    (nach_aussen) leicht nach außen (Foto ET 348)."""
    mb = MeshBuilder()
    pivot = (0.27, 2.33)
    tip = (0.45, 3.17) if nach_aussen else (0.06, 3.30)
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
