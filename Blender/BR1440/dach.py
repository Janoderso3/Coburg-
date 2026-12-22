"""Dachgeräte und Stromabnehmer des 1440 (nach den Seiten- und Schrägansichten von 1440 020, 027, 032,
038 und der Draufsicht von 1440 011).

Endwagen: hinter der Führerstandshaube eine lange Geräteverkleidung (Stromrichter) mit Schrägen und
seitlichen Lüftungsgittern, dahinter ein flaches Gerät mit Gitterdeckel (Bremswiderstand), ein Klimagerät
und am Wagenende die schwarzen Silikon-Isolatoren mit Dachleitung.
Stromabnehmerwagen: flache Verkleidung, Einholm-Stromabnehmer auf vier Stützisolatoren, Hauptschalter,
Isolatoren, Klimagerät.
Übrige Mittelwagen: Klimageräte.

Stromabnehmer als Gelenkkette (eigene Objekte, Pose über pose_stromabnehmer()):
  Stromabnehmer_Grund  -> Unterarm (dreht um y am Grundrahmen) -> Oberarm (dreht um y am Knie)
                       -> Wippe (bleibt waagerecht)
"""
import math
import numpy as np
import bau
from bau import MeshBuilder, add_box, cylinder, tube, add_lathe, mat4, rot_x, rot_y, rot_z, set_frame, fillet_path, sweep
import kasten as K

Z_DACH = K.Z_FIRST             # Dachmitte
L_UNTER = 1.50                 # Unterarm
L_OBER = 1.78                  # Oberarm
H_GELENK = 0.42                # Gelenkpunkt des Unterarms über der Dachmitte
WIPPE_B = 1.95                 # Wippenbreite (DB-Regelwippe 1950 mm)


def gehaeuse(mb, M, x0, x1, h, breite=2.10, schraeg=0.45, gitter=False, mat=None, z0=None, einzug=0.22):
    """Geräteverkleidung: Querschnitt ein Trapez (Seiten um `einzug` nach innen geneigt, oben flach mit
    gerundeten Kanten, Fotos 1440 011 von oben und 1440 020 von der Seite), Stirnseiten schräg.
    x0 < x1 (wagenlokal), h über der Dachmitte."""
    mat = mat or M["dachgeraet"]
    z0 = Z_DACH - 0.06 if z0 is None else z0
    b = breite / 2
    e = min(einzug, b * 0.4)
    r = 0.08
    bt = b - e                                   # halbe Breite oben
    prof = [(-b, 0.0), (b, 0.0), (bt + r * 0.2, h - r), (bt - r * 0.3, h - r * 0.2), (bt - r, h),
            (-bt + r, h), (-bt + r * 0.3, h - r * 0.2), (-bt - r * 0.2, h - r)]
    for xa, xb, fa, fb in ((x0, x0 + schraeg, 0.15, 1.0), (x0 + schraeg, x1 - schraeg, 1.0, 1.0), (x1 - schraeg, x1, 1.0, 0.15)):
        if xb - xa < 1e-3:
            continue
        ring_a = np.array([(xa, y, z0 + z * fa) for y, z in prof])
        ring_b = np.array([(xb, y, z0 + z * fb) for y, z in prof])
        n = len(prof)
        P = np.concatenate([ring_a, ring_b])
        F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        W = np.concatenate([np.column_stack([np.zeros(n), np.array(prof)[:, 0], np.array(prof)[:, 1] - h * 0.3])] * 2)
        mb.add(P, F, mat, flip_to=W)
    for xe, sg in ((x0, -1), (x1, 1)):
        P2, T2 = bau.triangulate_2d(bau.poly([(y, z * 0.15) for y, z in prof]))
        P3 = np.column_stack([np.full(len(P2), xe), P2[:, 0], z0 + P2[:, 1]])
        mb.add(P3, T2.tolist(), mat, flip_to=np.tile([sg, 0, 0], (len(P3), 1)))
    # Lüftungsgitter auf den schrägen Seiten: dunkles Feld mit hellen Lamellen
    th = math.atan2(e, h)                        # Neigung der Seite gegen die Senkrechte
    n_g = max(1, int((x1 - x0 - 2 * schraeg) / 1.1))
    for k in range(n_g):
        xc = x0 + schraeg + (k + 0.5) * (x1 - x0 - 2 * schraeg) / n_g
        for sgn in (-1, 1):
            Rg = rot_x(sgn * th)
            yc = sgn * (b - e * 0.45 + 0.004)
            zc = z0 + h * 0.45
            add_box(mb, M["schwarz"], (0.75, 0.01, h * 0.55), (xc, yc, zc), r=0.0, rot=Rg)
            for jj in range(4):
                dz = h * (-0.18 + 0.12 * jj)
                add_box(mb, M["dachgeraet_hell"], (0.75, 0.012, 0.014),
                        (xc, yc + sgn * 0.006 - sgn * dz * math.tan(th), zc + dz), r=0.0, rot=Rg)
    if gitter:
        add_box(mb, M["dachgeraet_hell"], (x1 - x0 - 2 * schraeg - 0.1, 2 * bt - 0.2, 0.02), ((x0 + x1) / 2, 0.0, z0 + h + 0.01), r=0.0)
        for jj in range(int((x1 - x0) / 0.25)):
            xg = x0 + schraeg + 0.06 + jj * 0.25
            if xg > x1 - schraeg - 0.06:
                break
            add_box(mb, M["schwarz"], (0.04, 2 * bt - 0.25, 0.01), (xg, 0.0, z0 + h + 0.021), r=0.0)


def schlaufen(mb, M, x, richtung):
    """Schwarze Kabelschlaufen der Dachleitung am Wagenübergang (Fotos Bad Vilbel, 1440 020)."""
    for yy in (-0.28, 0.28):
        pts = [(x, yy, Z_DACH - 0.02), (x + richtung * 0.05, yy, Z_DACH + 0.30), (x + richtung * 0.32, yy, Z_DACH + 0.36),
               (x + richtung * 0.48, yy, Z_DACH + 0.12), (x + richtung * 0.40, yy, Z_DACH - 0.02)]
        tube(mb, M["schwarz"], fillet_path(np.array(pts), 0.12, 6), 0.035, 10)


def klimageraet(mb, M, xc, laenge=2.6, h=0.34, breite=2.0):
    gehaeuse(mb, M, xc - laenge / 2, xc + laenge / 2, h, breite, 0.35, gitter=False)
    # Ansauggitter oben
    for s in (-1, 1):
        add_box(mb, M["schwarz"], (laenge - 0.9, 0.42, 0.012), (xc, s * 0.32, Z_DACH - 0.06 + h + 0.005), r=0.0)
    # Lüfterkreise
    for dx in (-0.55, 0.55):
        add_lathe(mb, M["schwarz"], [(0.0, 0.0), (0.24, 0.0), (0.25, 0.01)], 24, mat4(None, (xc + dx, 0.0, Z_DACH - 0.06 + h + 0.002)))


def isolator(mb, M, p0, p1, r=0.10, schirme=6):
    """Silikon-Isolator mit Schirmen zwischen p0 und p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    cylinder(mb, M["isolator"], p0, p1, r * 0.45, 14)
    for k in range(schirme):
        t = (k + 0.5) / schirme
        c = p0 + (p1 - p0) * t
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        cylinder(mb, M["isolator"], c - d * 0.008, c + d * 0.008, r, 18)


def dachleitung(mb, M, pts, r=0.022):
    tube(mb, M["isolator"], fillet_path(np.asarray(pts, float), 0.15, 6), r, 10)


def ausstattung(art, M, wagen_laenge, x_hinten, x_vorn, kopf_x=None):
    """Dachgeräte eines Wagens (ohne Stromabnehmer-Gelenkkette). Rückgabe MeshBuilder."""
    mb = MeshBuilder()
    if art == "end":
        # Aufteilung nach der Draufsicht von 1440 011 (Trier) und der Seitenansicht von 1440 020:
        # hinter der Haube ein flaches Gerätebündel mit Rohr, dann das große Klimagerät mit schrägen,
        # gelamellten Seiten, danach flache Kästen bis zum Übergang
        xs = kopf_x - 0.05                       # Beginn hinter der Kopfnaht
        gehaeuse(mb, M, xs - 2.6, xs - 0.1, 0.30, 1.90, 0.30)                     # Gerätebündel
        tube(mb, M["stahl"], fillet_path(np.array([(xs - 0.4, 0.55, Z_DACH + 0.30), (xs - 1.2, 0.20, Z_DACH + 0.36),
                                                    (xs - 2.2, -0.45, Z_DACH + 0.33)]), 0.2, 4), 0.035, 8)
        add_box(mb, M["dachgeraet_hell"], (0.6, 0.5, 0.12), (xs - 1.6, -0.45, Z_DACH + 0.30), r=0.02)
        klimageraet(mb, M, xs - 4.3, laenge=3.0, h=0.50, breite=2.2)               # Klimagerät
        gehaeuse(mb, M, xs - 7.9, xs - 6.0, 0.38, 2.1, 0.25)
        gehaeuse(mb, M, xs - 9.8, xs - 8.0, 0.36, 2.1, 0.25)
        add_box(mb, M["schwarz"], (0.55, 0.55, 0.10), (xs - 8.9, 0.15, Z_DACH + 0.33), r=0.02)  # schwarzer Lüfter
        gehaeuse(mb, M, xs - 11.8, xs - 10.0, 0.45, 2.1, 0.40, gitter=True)      # Bremswiderstand
        gehaeuse(mb, M, xs - 14.6, xs - 12.0, 0.25, 1.9, 0.25)
        # Isolatoren und Dachleitung zum Nachbarwagen
        xe = x_hinten + 0.55
        for s in (-0.35, 0.35):
            isolator(mb, M, (xe + 0.55, s, Z_DACH + 0.05), (xe + 0.05, s, Z_DACH + 0.05), 0.17, 7)
            add_box(mb, M["dachgeraet"], (0.7, 0.16, 0.08), (xe + 0.3, s, Z_DACH - 0.01), r=0.01)
        dachleitung(mb, M, [(xe + 0.6, 0.0, Z_DACH + 0.20), (xe - 0.2, 0.0, Z_DACH + 0.20), (x_hinten - 0.19, 0.0, Z_DACH + 0.25)])
        schlaufen(mb, M, x_hinten + 0.05, +1)
    elif art == "pant":
        xa, xb = x_hinten, x_vorn
        dachleitung(mb, M, [(xb + 0.19, 0.0, Z_DACH + 0.25), (xb - 0.6, 0.0, Z_DACH + 0.20), (xb - 1.4, 0.0, Z_DACH + 0.20)])
        schlaufen(mb, M, xb - 0.05, -1)
        gehaeuse(mb, M, xb - 2.3, xb - 0.15, 0.22, 2.0, 0.6)                # flache Verkleidung
        for s in (-0.35, 0.35):
            isolator(mb, M, (xb - 1.5, s, Z_DACH + 0.08), (xb - 2.0, s, Z_DACH + 0.08), 0.17, 7)
        # Hauptschalter und Erdungsschalter
        add_box(mb, M["dachgeraet"], (0.9, 0.7, 0.30), (xb - 7.2, 0.25, Z_DACH + 0.12), r=0.04)
        isolator(mb, M, (xb - 7.2, -0.35, Z_DACH + 0.02), (xb - 7.2, -0.35, Z_DACH + 0.42), 0.11, 6)
        dachleitung(mb, M, [(xb - 2.0, 0.0, Z_DACH + 0.20), (xb - 3.0, -0.2, Z_DACH + 0.12), (xb - 6.6, -0.35, Z_DACH + 0.30),
                            (xb - 7.2, -0.35, Z_DACH + 0.44)])
        klimageraet(mb, M, xa + 4.2)
        gehaeuse(mb, M, xa + 0.4, xa + 2.6, 0.30, 1.9, 0.3)
    else:
        klimageraet(mb, M, x_vorn - 3.0)
        klimageraet(mb, M, x_hinten + 3.0)
        gehaeuse(mb, M, -1.4, 1.4, 0.26, 1.8, 0.3)
    return mb


# ======================================================================= Stromabnehmer
def pantograph_ik(h, x_kopf=0.15):
    """Winkel (Unterarm, Oberarm) gegen die Waagerechte für Wippenhöhe h über dem Gelenkpunkt.
    Das Knie zeigt nach -x (hinten)."""
    H = np.array([x_kopf, h])
    d = np.linalg.norm(H)
    d = np.clip(d, abs(L_OBER - L_UNTER) + 1e-4, L_UNTER + L_OBER - 1e-4)
    # Kosinussatz: Winkel am Fuß zwischen H und Unterarm
    a = math.acos((L_UNTER ** 2 + d ** 2 - L_OBER ** 2) / (2 * L_UNTER * d))
    phi_h = math.atan2(H[1], H[0])
    phi_u = phi_h + a                        # Unterarm nach hinten-oben
    K = np.array([L_UNTER * math.cos(phi_u), L_UNTER * math.sin(phi_u)])
    v = H - K
    phi_o = math.atan2(v[1], v[0])
    return phi_u, phi_o, K, H


H_GESENKT = 0.30               # Wippe über dem Gelenkpunkt (gesenkt)
H_GEHOBEN = 1.45               # Arbeitshöhe im Modell (Fahrdraht ~5,5 m über SO)


def baue_stromabnehmer(M, name, x, coll=None, parent=None):
    """Einholm-Stromabnehmer bei x (wagenlokal). Rückgabe dict der Gelenkobjekte."""
    z0 = Z_DACH + H_GELENK
    # Grundrahmen auf vier Stützisolatoren
    mb = MeshBuilder()
    for dx in (-0.55, 0.55):
        for s in (-0.42, 0.42):
            isolator(mb, M, (x + dx, s, Z_DACH - 0.02), (x + dx, s, z0 - 0.12), 0.08, 4)
    for s in (-0.42, 0.42):
        add_box(mb, M["metall"], (1.4, 0.08, 0.08), (x, s, z0 - 0.08), r=0.01)
    for dx in (-0.55, 0.55):
        add_box(mb, M["metall"], (0.08, 0.92, 0.08), (x + dx, 0.0, z0 - 0.08), r=0.01)
    # Hubantrieb (Luftbalg) und Lagerböcke
    add_box(mb, M["schwarz"], (0.45, 0.25, 0.14), (x - 0.25, 0.0, z0 - 0.02), r=0.03)
    for s in (-0.25, 0.25):
        add_box(mb, M["metall"], (0.12, 0.06, 0.16), (x + 0.05, s, z0 - 0.02), r=0.01)
    grund = mb.build(name + "_Grund", coll, parent)
    # Unterarm (lokal: Ursprung im Gelenk, Arm entlang +x)
    mu = MeshBuilder()
    for s in (-0.22, 0.22):
        cylinder(mu, M["metall"], (0, s, 0), (L_UNTER, s * 0.3, 0), 0.035, 12)
    cylinder(mu, M["metall"], (0, -0.26, 0), (0, 0.26, 0), 0.05, 14)
    cylinder(mu, M["metall"], (L_UNTER * 0.5, -0.15, 0), (L_UNTER * 0.5, 0.15, 0), 0.025, 10)
    unter = mu.build(name + "_Unterarm", coll, grund)
    # Oberarm (lokal: Ursprung im Knie)
    mo = MeshBuilder()
    cylinder(mo, M["metall"], (0, 0, 0), (L_OBER, 0, 0), 0.03, 12)
    cylinder(mo, M["metall"], (0.05, 0, -0.04), (L_OBER * 0.9, 0, -0.01), 0.012, 8)   # Führungsstange
    cylinder(mo, M["metall"], (0, -0.08, 0), (0, 0.08, 0), 0.04, 12)
    ober = mo.build(name + "_Oberarm", coll, unter)
    # Wippe (lokal: Ursprung am Wippenlager, waagerecht)
    mw = MeshBuilder()
    for dx in (-0.16, 0.16):
        add_box(mw, M["kohle"], (0.06, WIPPE_B - 0.5, 0.03), (dx, 0.0, 0.10), r=0.005)
        add_box(mw, M["metall"], (0.07, WIPPE_B - 0.5, 0.03), (dx, 0.0, 0.07), r=0.005)
        for s in (-1, 1):
            path = np.array([(dx, s * (WIPPE_B / 2 - 0.25), 0.085), (dx, s * (WIPPE_B / 2 - 0.05), 0.07),
                             (dx, s * (WIPPE_B / 2 + 0.05), -0.02), (dx, s * (WIPPE_B / 2 + 0.08), -0.10)])
            tube(mw, M["metall"], fillet_path(path, 0.06, 5), 0.018, 8)
    add_box(mw, M["metall"], (0.36, 0.06, 0.05), (0.0, -0.40, 0.04), r=0.01)
    add_box(mw, M["metall"], (0.36, 0.06, 0.05), (0.0, 0.40, 0.04), r=0.01)
    cylinder(mw, M["metall"], (0, -0.42, 0.0), (0, 0.42, 0.0), 0.02, 10)
    wippe = mw.build(name + "_Wippe", coll, ober)
    teile = dict(grund=grund, unter=unter, ober=ober, wippe=wippe, x=x, z0=z0)
    pose_stromabnehmer(teile, 0.0)
    grund["stromabnehmer"] = True
    return teile


def pose_stromabnehmer(teile, t):
    """t = 0 gesenkt, 1 gehoben. Setzt die lokalen Drehungen (um y) der Gelenkkette."""
    h = H_GESENKT + (H_GEHOBEN - H_GESENKT) * t
    phi_u, phi_o, Kp, Hp = pantograph_ik(h)
    x, z0 = teile["x"], teile["z0"]
    # Unterarm: Ursprung im Gelenk; Blender-Drehung um y: positive Winkel senken +x nach unten -> Vorzeichen
    teile["unter"].location = (x + 0.05, 0.0, z0)
    teile["unter"].rotation_euler = (0.0, -phi_u, 0.0)
    teile["ober"].location = (L_UNTER, 0.0, 0.0)
    teile["ober"].rotation_euler = (0.0, -(phi_o - phi_u), 0.0)
    teile["wippe"].location = (L_OBER, 0.0, 0.0)
    teile["wippe"].rotation_euler = (0.0, phi_o, 0.0)
    return phi_u, phi_o
