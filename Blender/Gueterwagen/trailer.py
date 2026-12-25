"""Kranbarer Gardinenplanen-Sattelanhänger 13,60 x 2,55 x 4,00 m für den Taschenwagen (Greifkanten, Codenummer P 386).

Ursprung: Königszapfen, z = 0 Fahrbahn (Reifenaufstand), +x zur Stirnwand. Fahrgestell für alle gleich, Aufbau je Spedition gefärbt."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, rohr, quader, balken, blech, ebene_x, ebene_y, ebene_z, i_profil
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_x, tube
import anschriften_gw as AN
import firmen as FI

XV, XH, B2, ZB, ZD, Z_KP = 1.600, -12.000, 1.275, 1.160, 4.000, 1.120          # Stirn, Heck, halbe Breite, Boden, Dach, Aufliegeplatte
ACHSEN = (-6.350, -7.660, -8.970); RR = .535


def _rad(M):
    """Breitreifen 385/65 R 22,5 mit Felge, Achse in y, Außenseite +y."""
    mb = MeshBuilder(); T = mat4(frame_from_axis((0, 1, 0)), (0, 0, 0)); g = M["gw_gummi"]
    add_lathe(mb, g, [(.286, .150), (.330, .186), (.400, .194), (.470, .184), (.512, .160), (RR, .128), (RR, .072), (RR - .012, .066), (RR - .012, .054), (RR, .048), (RR, -.048), (RR - .012, -.054), (RR - .012, -.066), (RR, -.072), (RR, -.128), (.512, -.160), (.470, -.184), (.400, -.194), (.330, -.186), (.286, -.150)], 32, T, smooth=True)
    add_lathe(mb, M["felge"], [(.0, .072), (.085, .072), (.105, .050), (.112, -.010), (.175, -.022), (.205, .000), (.255, -.006), (.262, .060), (.262, .140), (.290, .152), (.290, .140)], 28, T, smooth=True); add_lathe(mb, M["felge"], [(.290, -.150), (.262, -.140), (.262, .0), (.10, .0)], 24, T)
    for k in range(10): a = 2 * math.pi * k / 10; p = np.array([.1675 * math.cos(a), 0, .1675 * math.sin(a)]); cylinder(mb, M["gw_zink"], p + [0, -.030, 0], p + [0, .016, 0], .015, 6)
    return mb


def fahrgestell(M):
    """Rahmen, Achsen, Räder, Stützen, Seitenschutz, Heckrahmen, Stirnwandinnenleben: gemeinsames Netz."""
    mb = MeshBuilder(); f, z = M["trailer_rahmen"], M["gw_zink"]
    for s in (1, -1):
        g = Polygon([(XV - .10, ZB), (XH + .10, ZB), (XH + .10, .900), (XH + .60, .790), (-2.90, .790), (-1.70, 1.040), (XV - .10, 1.040)]); quer(mb, f, g, s * .650 - .005, s * .650 + .005); quader(mb, f, (XV - .10, XH + .10), (s * .650 - .070, s * .650 + .070), (ZB - .014, ZB)); u = np.array([(XH + .10, .900), (XH + .60, .790), (-2.90, .790), (-1.70, 1.040), (XV - .10, 1.040)]); quer(mb, f, Polygon(np.vstack([u, (u + [0, .014])[::-1]])).buffer(0), s * .650 - .070, s * .650 + .070)
        quader(mb, M["trailer_kante"], (XH, XV - .10), (s * (B2 - .055), s * (B2 - .011)), (1.000, ZB)); quader(mb, f, (XH, XV - .10), (s * (B2 - .10), s * (B2 - .055)), (ZB - .030, ZB))
        # Stützwinden (eingezogen)
        quader(mb, f, (-2.46, -2.34), (s * .72, s * .84), (.380, 1.06)); quader(mb, z, (-2.445, -2.355), (s * .735, s * .825), (.250, .390)); quader(mb, z, (-2.53, -2.27), (s * .67, s * .89), (.235, .255)); balken(mb, f, (-2.40, s * .70, .52), (-3.10, s * .66, .86), .05, .05)
        # Seitenschutz aus Aluminium
        for h in (.560, .840): quader(mb, M["trailer_alu"], (-5.55, -2.75), (s * (B2 - .045), s * (B2 - .015)), (h - .055, h + .055), r=.008)
        [quader(mb, f, (x - .03, x + .03), (s * (B2 - .085), s * (B2 - .045)), (.52, 1.02)) for x in (-5.10, -3.20)]
        # Kotflügel, je Rad ein Bogen
        for x in ACHSEN:
            t = np.linspace(.32, math.pi - .32, 9); p = np.stack([x + .610 * np.cos(t), .530 + .560 * np.sin(t)], 1); ge = Polygon(np.vstack([p, (np.stack([x + .598 * np.cos(t), .530 + .548 * np.sin(t)], 1))[::-1]])); quer(mb, M["gw_schwarz"], ge, s * .83, s * 1.235)
        quader(mb, M["gw_schwarz"], (ACHSEN[2] - .62, ACHSEN[2] - .60), (s * .83, s * 1.235), (.28, .72))
        for x in ACHSEN: add_lathe(mb, M["gw_gummi"], [(0.0, .30), (.13, .30), (.155, .25), (.155, .06), (.10, 0.0)], 14, mat4(None, (x - .33, s * .60, .49))); quader(mb, f, (x - .40, x + .34), (s * .56, s * .64), (.41, .49)); balken(mb, f, (x + .30, s * .60, .45), (x + .42, s * .62, .79), .10, .06, (1, 0, 0)); rohr(mb, f, [(x - .10, s * .52, .50), (x - .22, s * .56, .88)], .032, 0, 8)
        # Rückleuchten und Kennzeichenträger
        quader(mb, M["gw_schwarz"], (XH - .02, XH + .07), (s * .62, s * 1.18), (.72, .87)); ebene_x(mb, M["leuchte_rot"], box(min(s * .84, s * 1.16), .740, max(s * .84, s * 1.16), .850), XH - .0215, -1); ebene_x(mb, M["leuchte_gelb"], box(min(s * .74, s * .83), .740, max(s * .74, s * .83), .850), XH - .0215, -1); ebene_x(mb, M["leuchte_weiss"], box(min(s * .64, s * .73), .740, max(s * .64, s * .73), .850), XH - .0215, -1); quader(mb, M["gw_gummi"], (XH - .075, XH), (s * 1.02, s * 1.17), (ZB - .17, ZB - .02), r=.01)
        [quader(mb, f, (XH + .05, XH + .13), (s * .50 - .04, s * .50 + .04), (.48, .90)) for _ in (0,)]
        for x in np.arange(-5.4, 1.4, 1.36): quader(mb, M["leuchte_gelb"], (x - .05, x + .05), (s * (B2 - .006), s * (B2 + .004)), (1.02, 1.06))
        for m in (-1.55, -6.426): quader(mb, M["gw_gelb"], (m - .40 - 0, m + .40), (s * (B2 - .115), s * (B2 - .004)), (.962, 1.000))          # Greifkanten im Raster 4876 mm
    quader(mb, f, (XH + .02, XH + .12), (-1.22, 1.22), (.44, .56)); quader(mb, M["leuchte_weiss"], (XH - .012, XH - .008), (-.26, .26), (.60, .71)); quader(mb, f, (XH, XH + .06), (-.62, .62), (.58, .87))
    for x in (*np.linspace(-11.6, -3.2, 12), -1.2, -.2, .9): quader(mb, f, (x - .035, x + .035), (-B2 + .10, B2 - .10), (ZB - .095, ZB - .015))
    quader(mb, f, (-.75, 1.05), (-.58, .58), (Z_KP, Z_KP + .012)); add_lathe(mb, z, [(.0445, 0.0), (.0445, -.030), (.0365, -.036), (.0365, -.062), (.0445, -.068), (.0445, -.084), (0.0, -.084)], 18, mat4(None, (0, 0, Z_KP)))
    ebene_z(mb, M["gw_holz"], box(XH + .06, -B2 + .03, XV - .06, B2 - .03), ZB + .002, -1); R = _rad(M)
    for x in ACHSEN:
        cylinder(mb, f, (x, -.86, RR), (x, .86, RR), .065, 14); [add_lathe(mb, f, [(0.0, .06), (.20, .06), (.20, -.10), (0.0, -.10)], 18, mat4(frame_from_axis((0, s, 0)), (x, s * .80, RR))) for s in (1, -1)]
        for s in (1, -1): T = np.eye(4); T[:3, :3] = np.diag([1.0, s, 1.0]); T[:3, 3] = (x, s * 1.050, RR); mb.extend(R, T)
    cylinder(mb, M["gw_grau"], (-4.9, .22, .70), (-3.7, .22, .70), .15, 18); cylinder(mb, M["gw_grau"], (-4.9, -.20, .70), (-3.9, -.20, .70), .13, 18)
    return mb


def aufbau(mb, M, plane, stirn, dach=None):
    """Gardinenplanen, Dach, Stirnwand und Hecktüren. plane = Stoff der Planen, stirn = Stoff von Stirnwand, Pfosten und Türen."""
    zg, zo = .985, 3.830; a = M["trailer_alu"]; n = 26; xs = np.linspace(XH + .20, XV - .16, n + 1)
    for s in (1, -1):
        # Plane mit leichten Falten zwischen den Spannern
        L = np.linspace(XH + .11, XV - .11, 105); y = B2 - .004 - .0035 * (1 - np.cos((L - xs[0]) / (xs[1] - xs[0]) * 2 * math.pi)) / 2; Z = [zg, 1.24, zo]; f = (1.0, .85, .0)
        for (z0, f0), (z1, f1) in zip(zip(Z[:-1], f[:-1]), zip(Z[1:], f[1:])):
            y0, y1 = B2 - .004 - (B2 - .004 - y) * f0, B2 - .004 - (B2 - .004 - y) * f1; P = np.array([(q, s * w, z0) for q, w in zip(L, y0)] + [(q, s * w, z1) for q, w in zip(L, y1)]); m = len(L); mb.add(P, [(i, i + 1, m + i + 1, m + i) for i in range(m - 1)], plane, normals=np.tile((0, s, 0), (2 * m, 1)), flip_to=np.tile((0, s, 0.0), (2 * m, 1)))
        for x in xs: quader(mb, M["gw_schwarz"], (x - .022, x + .022), (s * (B2 - .004), s * (B2 + .002)), (.955, 1.330)); quader(mb, a, (x - .026, x + .026), (s * (B2 - .004), s * (B2 + .014)), (1.120, 1.205))
        quader(mb, stirn, (XH, XV), (s * (B2 - .060), s * B2), (zo - .006, ZD - .020), r=.012); quader(mb, a, (XH + .02, XV - .02), (s * (B2 - .004), s * (B2 + .003)), (zo + .030, zo + .046))
        quader(mb, stirn, (XV - .115, XV), (s * (B2 - .110), s * B2), (1.000, ZD - .020), r=.030); quader(mb, stirn, (XH, XH + .115), (s * (B2 - .085), s * B2), (1.000, ZD - .020), r=.010); cylinder(mb, a, (XV - .125, s * (B2 - .012), zg), (XV - .125, s * (B2 - .012), zo), .014, 8); cylinder(mb, a, (XH + .130, s * (B2 - .012), zg), (XH + .130, s * (B2 - .012), zo), .014, 8)
    ebene_z(mb, dach or M["trailer_dach"], box(XH + .03, -B2 + .05, XV - .03, B2 - .05), ZD - .022, 1); [quader(mb, dach or M["trailer_dach"], (x - .020, x + .020), (-B2 + .06, B2 - .06), (ZD - .024, ZD - .012)) for x in np.linspace(XH + .7, XV - .7, 20)]
    quader(mb, stirn, (XV - .050, XV - .006), (-B2 + .10, B2 - .10), (1.000, ZD - .020)); [quader(mb, stirn, (XV - .010, XV + .004), (y - .10, y + .10), (1.28, 3.72), r=.006) for y in np.linspace(-.93, .93, 6)]; quader(mb, stirn, (XV - .06, XV + .010), (-B2 + .06, B2 - .06), (ZD - .20, ZD - .016), r=.012)
    # Stecker und Luftanschlüsse an der Stirnwand
    quader(mb, M["gw_schwarz"], (XV - .002, XV + .060), (-.42, .42), (1.03, 1.25), r=.01); [add_lathe(mb, M[c], [(0.0, .055), (.030, .050), (.036, .020), (.036, 0.0)], 12, mat4(frame_from_axis((1, 0, 0)), (XV + .058, y, 1.14))) for y, c in ((-.30, "gw_gelb"), (-.10, "gw_schwarz"), (.10, "gw_schwarz"), (.30, "gw_rot"))]
    for s in (1, -1):          # Hecktüren
        quader(mb, stirn, (XH - .002, XH + .034), (s * .006, s * (B2 - .088)), (1.170, ZD - .140)); ebene_x(mb, M["gw_gummi"], box(min(s * .0, s * .007), 1.170, max(s * .0, s * .007), ZD - .140), XH - .0025, -1)
        for y in (.30, .92): cylinder(mb, a, (XH - .022, s * y, 1.120), (XH - .022, s * y, ZD - .110), .0135, 8); [quader(mb, a, (XH - .036, XH), (s * y - .035, s * y + .035), (h - .025, h + .025)) for h in (1.30, 2.10, 2.90, 3.66)]; quader(mb, a, (XH - .034, XH - .018), (s * y, s * (y + (.26 if y < .5 else -.26))), (1.52, 1.55)); [quader(mb, a, (XH - .034, XH), (s * y - .024, s * y + .024), h) for h in ((1.105, 1.145), (ZD - .125, ZD - .085))]
        [quader(mb, stirn, (XH - .016, XH + .01), (s * 1.12, s * (B2 - .004)), (h - .045, h + .045)) for h in (1.36, 2.02, 2.70, 3.46)]
    quader(mb, stirn, (XH, XH + .115), (-B2, B2), (1.000, 1.165)); quader(mb, stirn, (XH, XH + .115), (-B2, B2), (ZD - .135, ZD - .020))
    q = M["reflex"]; [ebene_x(mb, q[0], g, XH - .0008, -1) for g in (box(-B2 + .02, 1.150, B2 - .02, 1.163),)]; [ebene_x(mb, q[0], box(min(s * (B2 - .020), s * (B2 - .070)), 1.25, max(s * (B2 - .020), s * (B2 - .070)), ZD - .16), XH - .0008, -1) for s in (1, -1)]


def stoffe(M):
    M["trailer_rahmen"] = lack(M, "trailerrahmen", (38, 40, 43), rough=.45, coat=.3); M["trailer_alu"] = neu("GW Aluprofil", srgb(188, 191, 193), rough=.34, metal=.75); M["trailer_kante"] = lack(M, "trailerkante", (62, 66, 70), rough=.42, coat=.3); M["trailer_dach"] = neu("GW Dachplane", srgb(222, 224, 222), rough=.55); M["felge"] = neu("GW Felge", srgb(196, 199, 201), rough=.32, metal=.55)
    M["leuchte_rot"] = neu("GW Rueckstrahler rot", srgb(170, 8, 10), rough=.18, coat=1.0); M["leuchte_gelb"] = neu("GW Rueckstrahler gelb", srgb(238, 138, 10), rough=.18, coat=1.0); M["leuchte_weiss"] = neu("GW Schild weiss", srgb(226, 228, 226), rough=.30); M["reflex"] = (neu("GW Konturband rot", srgb(196, 16, 20), rough=.30, coat=.6),); return M


# Farbe der Plane, von Stirnwand und Türen, Firmenzeichen (Breite, Mitte x, z)
FIRMEN = {"lkw_walter": ((22, 84, 152), (28, 62, 100), 7.60, -5.60, 2.55), "dhl": ((255, 204, 0), (214, 172, 8), 6.60, -5.20, 2.52), "schenker": ((234, 236, 235), (206, 208, 208), 6.00, -5.20, 2.60), "dsv": ((232, 234, 234), (0, 38, 100), 3.90, -5.20, 2.58)}


def blaetter(T, firma, nr):
    d = firma != "lkw_walter"; T.neu("logo_" + firma, getattr(FI, firma)()); T.neu("tr_" + nr, _nr(nr, AN.SCHWARZ if d else (243, 205, 30))); T.neu("krone", FI.krone()); T.neu("cargobull", FI.cargobull()); T.neu("code", _code()); T.neu("greif", _greif()); return nr


def _nr(t, f): B = AN.Blatt(1.10, .130, 240); B.text(.550, .112, t, .092, f, AN.GROT, anker="m"); return B
def _code(): B = AN.Blatt(.300, .220, 420, (250, 208, 0)); B.rechteck(.004, .004, .296, .216, None, rand=AN.SCHWARZ, b=.006); B.text(.150, .098, "P 386", .070, AN.SCHWARZ, AN.GROT, anker="m"); B.linie([(.004, .120), (.296, .120)], AN.SCHWARZ, .004); B.text(.150, .176, "80 D-UIC 4 13,60", .026, AN.SCHWARZ, AN.GROT, anker="m", breite=.240); return B
def _greif(): B = AN.Blatt(.340, .340, 260, (250, 208, 0)); s = AN.SCHWARZ; B.rechteck(.006, .006, .334, .334, None, rand=s, b=.008); B.rechteck(.060, .080, .280, .190, None, rand=s, b=.012); [B.linie([(x, .070), (x, .240), (x + d, .240)], s, .014) for x, d in ((.044, .050), (.296, -.050))]; B.text(.170, .302, "4876", .040, s, AN.GROT, anker="m"); return B


def beschrifte(T, mb, firma, nr, bauer="krone"):
    _, _, b, xm, zm = FIRMEN[firma]
    for s in (1, -1):
        # Betrachter vor der Seite s sieht +x links (s = 1) oder rechts (s = -1); xv = -s * x
        T.seite(mb, "logo_" + firma, s, -s * xm, zm, B2 - .0025, b, anker="m"); T.seite(mb, "tr_" + nr, s, -s * -.35, 1.62, B2 - .0035, 1.05, anker="m"); T.seite(mb, "code", s, -s * (XV - .42), 1.62, B2 - .0035, .28, anker="m"); [T.seite(mb, "greif", s, -s * x, 1.500, B2 - .0035, .30, anker="m") for x in (-1.55, -6.426)]
        T.flach(mb, bauer, (XH + 1.30, s * (B2 + .0005), 3.925), (-s * 1.0, 0, 0), (0, 0, 1), (0, s, 0), None, .115 if bauer == "krone" else .085)
    T.flach(mb, bauer, (XH + .0, 0, ZD - .078), (0, -1, 0), (0, 0, 1), (-1, 0, 0), None, .080); T.flach(mb, "tr_" + nr, (XH - .002, -.60, 3.30), (0, -1, 0), (0, 0, 1), (-1, 0, 0), .86); T.flach(mb, bauer, (XV + .010, 0, ZD - .108), (0, 1, 0), (0, 0, 1), (1, 0, 0), None, .100)
