"""Beschriftungen und Anzeigen des VT 650 „Coburg“ als Texturen, im Code gezeichnet nach Fotos (siehe README): Schilderatlas mit dem
agilis-Zeichen (Umrisse aus der Vektorgrafik der Imagebroschüre), Wortmarke Bahnland Bayern, Anschriften, Piktogrammen und den
gelbgrünen LED-Anzeigen. Alle Schilder werden in Metern gezeichnet (x nach rechts, y nach unten)."""
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw

import flaechen650          # noqa: F401  setzt die Suchpfade
import beschriftung as BS
import beschriftunghc as BH
from beschriftung612 import Blatt, DIN, DIN_FETT, WEISS, SCHWARZ, _beschneiden
import ledschrift650 as LS
import masse650 as MA

HIER = os.path.dirname(os.path.abspath(__file__))
FIRA, FIRA_M = (os.path.join(HIER, "schrift", f"fira-sans-latin-{g}-normal.woff") for g in (400, 500))
ZEICHEN = json.load(open(os.path.join(HIER, "logos", "agilis.json"), encoding="utf-8"))
GRAU, GRUEN = (66, 74, 84), (218, 227, 34)                                       # Schriftgrau und Gelbgrün wie der Lack
BLAU, HELLBLAU = (34, 58, 104), (118, 176, 214)
PIKTO = (112, 118, 120)
HELL = (226, 229, 227)                                                           # weiße Anschriften am Langträger


# ======================================================================= Zeichen der agilis
def _ringe(ringe, k, farbe, x0, y0, w, h, ppm):
    """Gefüllte Umrisse (gerade-ungerade) mit vierfacher Überabtastung; k = Meter je Einheit."""
    q = 4 * ppm; W, H = int(round(w * ppm)), int(round(h * ppm)); m = Image.new("1", (W * 4, H * 4), 0)
    for r in ringe:
        e = Image.new("1", m.size, 0); ImageDraw.Draw(e).polygon([((u * k + x0) * q, (v * k + y0) * q) for u, v in r], fill=1); m = ImageChops.logical_xor(m, e)
    a = m.convert("L").resize((W, H), Image.LANCZOS); B = Blatt(w, h, ppm); im = Image.new("RGBA", (W, H), tuple(farbe) + (0,)); im.putalpha(a); B.fertig = lambda: im; B.px = (W, H); return B


def vogel(b, farbe, ppm):
    """Vogel allein, Breite b in Metern, schaut nach rechts."""
    k = b / 72.12; e = 0.02 * b; return _ringe(ZEICHEN["vogel"], k, farbe, e, 108.32 * k + e, b + 2 * e, 89.74 * k + 2 * e, ppm)


def wort(b, farbe, ppm):
    """Schriftzug „agilis“, Breite b."""
    k = b / 163.6; e = 0.01 * b; return _ringe(ZEICHEN["wort"], k, farbe, e, 56.15 * k + e, b + 2 * e, 69.98 * k + 2 * e, ppm)


VOGEL_HB, WORT_HB = 89.74 / 72.12, 69.98 / 163.6                                 # Höhe zu Breite


# ======================================================================= Bahnland Bayern
def bahnland():
    """„Wir fahren für das“ und Wortmarke mit den beiden Winkeln (Lage nach dem entzerrten Foto 650 728)."""
    B = Blatt(1.230, 0.680, 900); a = np.asarray(BS.logo_bild("Bahnland_Bayern_logo.png")).copy(); blau = (a[..., 2].astype(int) - a[..., 1] > 50) & (a[..., 1] < 130) & (a[..., 3] > 120); z = np.nonzero(blau.any(1))[0]
    schnitt = z[np.argmax(np.diff(z) > 3)] + 2 if (np.diff(z) > 3).any() else 139; c = a[..., 1].astype(int) < 170
    for y0, y1, x, w, u in ((0, schnitt, 0.610, 0.604, 0.297), (schnitt, z[-1] + 2, 0.588, 0.430, None)):          # erst „Bahnland“, dann „Bayern“ mit Unterlänge
        t = blau[y0:y1]; xs = np.nonzero(t.any(0))[0]; ys = np.nonzero(t.any(1))[0]; s = np.s_[y0 + ys[0]:y0 + ys[-1] + 1, xs[0]:xs[-1] + 1]; al = np.where(c[s], a[s][..., 3], 0).astype(np.uint8); im = Image.fromarray(np.dstack([np.full(al.shape + (3,), BLAU, np.uint8), al]), "RGBA"); h = w * im.height / im.width; B.bild(im, x, (u - h) if u else 0.426 - 0.0945, w, h)
    B.text(0.017, 0.295, "Wir fahren", 0.064, BLAU, BH.KURSIV, breite=0.484); B.text(0.148, 0.395, "für das", 0.064, BLAU, BH.KURSIV, breite=0.331)
    B.linie([(0.843, 0.142), (1.079, 0.014), (1.081, 0.164)], HELLBLAU, 0.0165); B.linie([(0.703, 0.502), (0.717, 0.664), (1.112, 0.453), (1.094, 0.364)], HELLBLAU, 0.0165); return B


# ======================================================================= Anschriften
def _text(w, h, ppm, zeilen, farbe=GRAU, datei=DIN):
    """Schild aus Textzeilen (x, Grundlinie, Text, Versalhöhe, Breite)."""
    B = Blatt(w, h, ppm)
    for x, y, t, k, b in zeilen: B.text(x, y, t, k, farbe, datei, breite=b)
    return B


def tickets(): return _text(3.260, 0.250, 480, [(0.018, 0.192, "Tickets unter www.agilis.de", 0.168, 3.224)], GRAU, FIRA)


def taufname():
    B = Blatt(0.640, 0.130, 800); B.text(0.320, 0.113, MA.TAUFNAME, 0.096, (74, 88, 108), FIRA_M, anker="m", sperr=0.012); return B


def uic():
    """Fahrzeugnummer am Langträger: Baureihe und Ordnungsnummer groß (Foto 650 728)."""
    n = MA.UIC; B = Blatt(1.480, 0.184, 900); g = 0.150; B.text(0.010, g, "95 80 0", 0.075, HELL, DIN, breite=0.335); B.text(0.352, g, "650 " + n[-5:-2], 0.145, HELL, DIN_FETT, breite=0.676); x = 1.040; x += B.text(x, g, n[-2:] + " ", 0.075, HELL, DIN, breite=0.096); b = B.text(x, g, "D", 0.075, HELL, DIN, breite=0.044); B.linie([(x, 0.169), (x + b, 0.169)], HELL, 0.0075); B.text(x + b + 0.006, g, "-AGIL", 0.075, HELL, DIN, breite=0.276); return B


def kasten_vmax():
    """Höchstgeschwindigkeit, geschlossenes WC-System, Türschließanlage."""
    B = Blatt(0.370, 0.134, 1200); b = 0.0030; B.rechteck(0.002, 0.002, 0.368, 0.132, None, rand=HELL, b=b); B.linie([(0.168, 0.002), (0.168, 0.132)], HELL, b); B.linie([(0.284, 0.002), (0.284, 0.132)], HELL, b); B.text(0.085, 0.104, "120", 0.076, HELL, DIN, anker="m", breite=0.138); B.text(0.226, 0.084, "(WC)", 0.036, HELL, DIN, anker="m", breite=0.094); B.flaeche([(0.312, 0.067), (0.342, 0.050), (0.342, 0.084)], HELL); return B


def kasten_gewicht():
    """Eigengewicht, Bremsgewicht, Sitzplätze."""
    B = Blatt(0.252, 0.134, 1200); b = 0.0030; B.rechteck(0.002, 0.002, 0.250, 0.132, None, rand=HELL, b=b); B.linie([(0.002, 0.069), (0.250, 0.069)], HELL, b); B.linie([(0.126, 0.002), (0.126, 0.069)], HELL, b); B.text(0.064, 0.054, "42 t", 0.036, HELL, DIN, anker="m"); B.text(0.188, 0.054, "49 t", 0.036, HELL, DIN, anker="m"); B.text(0.126, 0.119, "101 Pl", 0.036, HELL, DIN, anker="m"); return B


def laengen():
    """Drehzapfenabstand und Länge über Puffer mit Pfeilen."""
    B = Blatt(0.345, 0.112, 1200); y = (0.030, 0.082)
    for t, q in (("17,10 m", y[0]), ("25,50 m", y[1])): B.text(0.1725, q + 0.017, t, 0.034, HELL, DIN, anker="m")
    for s in (0, 1):
        X = lambda d: d if not s else 0.345 - d
        B.linie([(X(0.012), y[0]), (X(0.062), y[0])], HELL, 0.0045); B.flaeche([(X(0.076), y[0]), (X(0.052), y[0] - 0.010), (X(0.052), y[0] + 0.010)], HELL); B.linie([(X(0.028), y[1]), (X(0.074), y[1])], HELL, 0.0045); B.linie([(X(0.040), y[1] - 0.009), (X(0.027), y[1]), (X(0.040), y[1] + 0.009)], HELL, 0.0040); B.linie([(X(0.022), y[1] - 0.018), (X(0.012), y[1] - 0.012), (X(0.012), y[1] + 0.012), (X(0.022), y[1] + 0.018)], HELL, 0.0035)
    return B


def bremse():
    B = Blatt(0.460, 0.078, 1200); B.text(0.006, 0.052, "KB C-el-pn-P-A-H-Mg", 0.036, HELL, DIN, breite=0.352); o = (222, 128, 40); B.kreis(0.412, 0.038, 0.034, None, o, 0.0045); B.text(0.412, 0.053, "D", 0.030, o, DIN_FETT, anker="m"); return B


def bremsgewichte():
    """Umrahmte Tafel der Bremsgewichte."""
    B = Blatt(0.462, 0.134, 1200); b = 0.0030; B.rechteck(0.002, 0.002, 0.460, 0.132, None, rand=HELL, b=b); B.linie([(0.002, 0.067), (0.460, 0.067)], HELL, b); B.linie([(0.190, 0.002), (0.190, 0.132)], HELL, b)
    for y, l, t in ((0.050, "P", "60,0 t"), (0.116, "P+Mg", "81,0 t")): B.text(0.016, y, l, 0.034, HELL, DIN); B.text(0.440, y, t, 0.034, HELL, DIN, anker="r")
    return B


def heimat(): return _text(0.300, 0.100, 1200, [(0.004, 0.038, "agilis", 0.030, None), (0.004, 0.088, "Marktredwitz", 0.030, None)], HELL)


# ======================================================================= Piktogramme
def fahrrad():
    """Großes Strichfahrrad am Mehrzweckbereich (Foto 650 728)."""
    F = (92, 98, 100); w, h = 0.530, 0.300; B = Blatt(w, h, 950); X, Y = 3.147, 1.383; p = lambda x, z: (x - X, Y - z); s = 0.0082; L = lambda *q: B.linie([p(*c) for c in q], F, s)
    for c in ((3.245, 1.180), (3.572, 1.180)): B.kreis(*p(*c), 0.0865, None, F, s); B.kreis(*p(*c), 0.008, F)
    L((3.245, 1.180), (3.300, 1.330), (3.316, 1.366), (3.368, 1.372)); L((3.294, 1.312), (3.478, 1.312)); L((3.300, 1.300), (3.402, 1.182), (3.484, 1.352)); L((3.402, 1.182), (3.572, 1.180), (3.476, 1.306)); B.linie([p(3.462, 1.358), p(3.530, 1.361)], F, 0.015); B.kreis(*p(3.402, 1.182), 0.019, None, F, s); L((3.402, 1.182), (3.412, 1.110)); L((3.382, 1.108), (3.440, 1.108)); return B


def _pram(B, x, y, g, f):
    """Kinderwagen."""
    p = lambda u, v: (x + g * u, y + g * v); s = g * .050; q = np.radians(np.linspace(180, 360, 20)); B.linie([p(.50 + .30 * math.cos(a), .46 + .30 * math.sin(a)) for a in q], f, s); B.linie([p(.20, .46), p(.80, .46), p(.66, .66), p(.34, .66), p(.20, .46)], f, s); B.linie([p(.50, .46), p(.50, .16)], f, s * .7); B.linie([p(.80, .46), p(.93, .27)], f, s)
    for u in (.34, .66): B.kreis(*p(u, .78), g * .085, None, f, s)


def _rolli(B, x, y, g, f):
    p = lambda u, v: (x + g * u, y + g * v); s = g * .060; B.kreis(*p(.42, .15), g * .070, f); B.linie([p(.43, .27), p(.46, .54), p(.68, .54), p(.78, .80), p(.88, .77)], f, s); B.linie([p(.445, .38), p(.64, .38)], f, s); q = np.radians(np.linspace(-25, 215, 30)); B.linie([p(.44 + .25 * math.cos(a), .62 + .25 * math.sin(a)) for a in q], f, s)


def _familie(B, x, y, g, f):
    """Bevorrechtigte Plätze: Sitzende mit Kind, Stock."""
    p = lambda u, v: (x + g * u, y + g * v); s = g * .055
    for u, k in ((.24, 1.0), (.64, 1.0)): B.kreis(*p(u, .20), g * .065, f); B.linie([p(u, .31), p(u, .56), p(u + .16, .56), p(u + .16, .82)], f, s * 1.3)
    B.kreis(*p(.38, .36), g * .045, f); B.linie([p(.37, .43), p(.37, .53)], f, s); B.linie([p(.90, .40), p(.90, .84)], f, s * .8); B.linie([p(.84, .40), p(.90, .40)], f, s * .8); B.linie([p(.12, .84), p(.12, .56)], f, s * .7)


def _rad_klein(B, x, y, g, f):
    p = lambda u, v: (x + g * u, y + g * v); s = g * .045
    for u in (.24, .76): B.kreis(*p(u, .62), g * .175, None, f, s)
    B.linie([p(.24, .62), p(.36, .36), p(.66, .36), p(.76, .62)], f, s); B.linie([p(.36, .40), p(.50, .62), p(.66, .36)], f, s); B.linie([p(.50, .62), p(.24, .62)], f, s); B.linie([p(.30, .30), p(.40, .30)], f, s * 1.4); B.linie([p(.66, .36), p(.63, .26), p(.72, .24)], f, s)


def _nichtraucher(B, x, y, g, f):
    p = lambda u, v: (x + g * u, y + g * v); s = g * .035; B.linie([p(.10, .60), p(.66, .60), p(.66, .72), p(.10, .72), p(.10, .60)], f, s); B.linie([p(.72, .60), p(.72, .72)], f, s); B.linie([p(.78, .60), p(.78, .72)], f, s); B.linie([p(.72, .52), p(.78, .42), p(.70, .34), p(.76, .22)], f, s); B.linie([p(.14, .90), p(.88, .10)], f, s * 1.5)


def _fahrkarte(B, x, y, g, f):
    p = lambda u, v: (x + g * u, y + g * v); s = g * .035; B.flaeche([p(.28, .42), p(.80, .28), p(.88, .54), p(.36, .70)], f); B.linie([p(.08, .60), p(.30, .52), p(.44, .74), p(.70, .72), p(.84, .64), p(.92, .70), p(.70, .88), p(.34, .92), p(.08, .84)], f, s)


def klasse(mitte):
    """Klassentafel neben den Türen: Ziffer 2, darunter die Piktogramme; zur Wagenmitte hin mit Rad, Kinderwagen, Rollstuhl."""
    w, h = 0.262, 0.708; B = Blatt(w, h, 1050); f = PIKTO; Z = 2.412; B.rechteck(0.002, 0.002, w - 0.002, h - 0.002, None, rand=(168, 171, 170), b=0.0022); B.text(w / 2, Z - 2.225, "2", 0.160, f, FIRA, anker="m", breite=0.113); B.linie([(0.016, Z - 2.198), (w - 0.016, Z - 2.198)], f, 0.0040); g = 0.108; x = (0.017, 0.137)
    reihen = [(_nichtraucher, _fahrkarte), (_rad_klein, _pram), (_rolli, _familie)][:3 if mitte else 1]
    for i, r in enumerate(reihen):
        y = Z - 2.178 + i * 0.1215
        for q, fn in zip(x, r): B.rechteck(q, y, q + g, y + g, None, rand=(168, 171, 170), b=0.0018); fn(B, q, y, g, f)
    B.linie([(0.016, Z - 1.798), (w - 0.016, Z - 1.798)], f, 0.0040)
    for i, t in enumerate(("Einstieg nur mit", "gültigem Fahrausweis")): B.text(0.018, Z - 1.768 + 0.024 * i, t, 0.0125, f, DIN)
    return B


def rad_text():
    B = Blatt(0.430, 0.066, 1500); f = (120, 124, 122)
    for i, t in enumerate(("Mehrzweckbereich für Fahrräder,", "Rollstühle und Kinderwagen")): B.text(0.004, 0.028 + 0.026 * i, t, 0.0155, f, DIN)
    _rolli(B, 0.330, 0.010, 0.046, f); _pram(B, 0.380, 0.010, 0.046, f); return B


def winkel():
    """Kleiner Winkel am Fahrradbereich."""
    B = Blatt(0.060, 0.136, 1200); B.linie([(0.008, 0.004), (0.008, 0.128), (0.052, 0.128)], (100, 104, 96), 0.0070); return B


def aufkleber():
    B = Blatt(0.100, 0.114, 1200, (196, 198, 192)); f = (108, 112, 110); B.rechteck(0.002, 0.002, 0.098, 0.112, None, rand=f, b=0.0018)
    for i, b in enumerate((0.080, 0.072, 0.080, 0.060, 0.076, 0.050)): B.linie([(0.010, 0.018 + 0.0155 * i), (0.010 + b, 0.018 + 0.0155 * i)], f, 0.0050)
    return B


def emblem():
    """Weißes Rundzeichen auf den Türscheiben: Vogel auf dem Kreis; der Text ist im Foto nicht lesbar und deshalb neutral gewählt."""
    B = Blatt(0.216, 0.262, 1100); W = (238, 240, 238); c = (0.108, 0.158); B.kreis(*c, 0.0960, None, W, 0.0048); v = vogel(0.066, W, 2200); B.bild(v.fertig(), 0.098, 0.002, v.w, v.h); B.text(c[0], 0.142, "Willkommen", 0.0205, W, FIRA_M, anker="m"); B.text(c[0], 0.174, "an Bord", 0.0205, W, FIRA_M, anker="m"); B.linie([(0.056, 0.192), (0.160, 0.192)], W, 0.0030); return B


def leitung(t): B = Blatt(0.084 if len(t) > 2 else 0.056, 0.046, 1700); B.text(B.w / 2, 0.040, t, 0.034, GRAU, DIN, anker="m"); return B


def nummer_front(): B = Blatt(0.530, 0.092, 1400); B.text(0.265, 0.081, f"VT 650.{MA.NUMMER}", 0.073, GRAU, DIN, anker="m", breite=0.510); return B


def aufgleisen():
    """Weißes Zeichen neben der Kuppelnische: schräger Balken auf zwei Rollen über einem Dreieck."""
    B = Blatt(0.104, 0.050, 1700); W = (232, 235, 233); B.linie([(0.006, 0.030), (0.090, 0.008)], W, 0.0090); B.kreis(0.026, 0.0385, 0.0075, W); B.kreis(0.066, 0.0270, 0.0065, W); B.flaeche([(0.080, 0.020), (0.070, 0.047), (0.098, 0.047)], W); return B


def abstossen():
    """„Abstoßen und Ablaufen verboten“: Bogen zwischen zwei Sternen (Foto 650 728)."""
    B = Blatt(0.200, 0.092, 1200); D = (30, 32, 30); b = 0.0100
    for x, d in ((0.045, 1), (0.155, -1)): B.linie([(x, 0.004), (x, 0.088)], D, b); B.linie([(x - 0.030, 0.052), (x + 0.030, 0.040)] if d > 0 else [(x - 0.030, 0.040), (x + 0.030, 0.052)], D, b); B.linie([(x + d * 0.012, 0.022), (x - d * 0.026, 0.086)], D, b)
    q = np.linspace(0, math.pi, 21); B.linie([(0.100 - 0.050 * math.cos(t), 0.040 - 0.032 * math.sin(t)) for t in q], D, b); return B


def anhebepunkt():
    """Kleines Zeichen der Abstützstelle: Strich mit drei Spitzen."""
    B = Blatt(0.082, 0.042, 1500); D = (40, 42, 38); B.linie([(0.004, 0.006), (0.078, 0.006)], D, 0.0060)
    for x in (0.018, 0.064): B.flaeche([(x - 0.009, 0.008), (x + 0.009, 0.008), (x, 0.022)], D)
    B.flaeche([(0.041, 0.016), (0.028, 0.039), (0.054, 0.039)], D); B.kreis(0.041, 0.032, 0.0042, HELL); return B


def feldschild(w, h, grund, farbe, zeilen):
    B = Blatt(w, h, 1300, grund); B.rechteck(0.001, 0.001, w - 0.001, h - 0.001, None, rand=farbe, b=0.0014)
    for i in range(zeilen): y = h * (0.20 + 0.62 * i / max(1, zeilen - 1)); B.linie([(w * 0.14, y), (w * (0.86 - 0.18 * (i % 2)), y)], farbe, 0.0034)
    return B


def pfeilschild():
    """Grünes Hinweisschild mit weißem Pfeil."""
    B = Blatt(0.044, 0.070, 1500, (0, 112, 66)); W = (236, 240, 236); B.rechteck(0.0015, 0.0015, 0.0425, 0.0685, None, rand=W, b=0.0016); B.flaeche([(0.022, 0.012), (0.010, 0.028), (0.034, 0.028)], W); B.rechteck(0.018, 0.027, 0.026, 0.056, W); return B


def kasten_text():
    B = Blatt(0.146, 0.112, 1200); f = (150, 152, 146)
    for i, t in enumerate(("Schlüsselschalter", "Türfreigabe", "nur Betriebspersonal")): B.text(0.004, 0.026 + 0.034 * i, t, 0.0125, f, DIN)
    return B


def dachnummer(): B = Blatt(0.260, 0.118, 800); B.text(0.130, 0.105, str(MA.NUMMER), 0.092, (58, 66, 72), DIN, anker="m", breite=0.226); return B


def achsstand():
    """„1,80 m“ mit Pfeilen am Drehgestellrahmen."""
    B = Blatt(0.180, 0.044, 1400); w = (214, 217, 214); B.text(0.090, 0.036, "1,80 m", 0.028, w, DIN, anker="m")
    for s in (0, 1): X = (lambda d: d) if not s else (lambda d: 0.180 - d); B.linie([(X(0.004), 0.022), (X(0.026), 0.022)], w, 0.0035); B.flaeche([(X(0.036), 0.022), (X(0.020), 0.014), (X(0.020), 0.030)], w)
    return B


def einfuell(): return _text(0.150, 0.034, 1300, [(0.004, 0.026, "Motorenöl", 0.020, None)], HELL)


def motor():
    """Zweizeilige Angabe zu Motor und Getriebe über dem Kühlergitter (Lage wie an den Schwesterwagen der Heros Rail)."""
    return _text(0.620, 0.082, 1000, [(0.004, 0.032, "2 Iveco Cursor 8   265 kW", 0.0235, None), (0.004, 0.074, "2 Voith Diwabus-Getriebe", 0.0235, None)], (186, 191, 194))


def fuellen(im):
    """Durchsichtige Bildpunkte mit der Farbe der nächsten Zeichen füllen (Bildpyramide): keine farbigen Säume in verkleinerten Texturen."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255.0; E = [(a[..., :3] * al, al)]
    while min(E[-1][1].shape[:2]) > 1: c, m = E[-1]; f = lambda q: (q[0::2, 0::2] + q[1::2, 0::2] + q[0::2, 1::2] + q[1::2, 1::2]) / 4; E.append((f(c), f(m)))
    F = E[-1][0] / np.maximum(E[-1][1], 1e-6)
    for c, m in E[-2::-1]: F = np.repeat(np.repeat(F, 2, 0), 2, 1); t = np.clip(m * 4, 0, 1); F = c / np.maximum(m, 1e-6) * t + F * (1 - t)
    return Image.fromarray(np.concatenate([np.clip(np.where(al > 0, a[..., :3], F), 0, 255), a[..., 3:]], -1).astype(np.uint8), "RGBA")


def baue_atlas():
    """Schilderatlas des Wagens. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(vogel_gross=vogel(0.519, GRUEN, 760), vogel_dunkel=vogel(0.140, GRAU, 1100), wort_grau=wort(1.173, GRAU, 700), wort_weiss=wort(0.671, (240, 242, 240), 1000), bahnland=bahnland(), tickets=tickets(), taufname=taufname(), uic=uic(), vmax=kasten_vmax(), gewicht=kasten_gewicht(), laengen=laengen(), bremse=bremse(), bremsgewichte=bremsgewichte(), heimat=heimat(),
             fahrrad=fahrrad(), rad_text=rad_text(), winkel=winkel(), aufkleber=aufkleber(), klasse_aussen=klasse(False), klasse_mitte=klasse(True), emblem=emblem(), nummer=nummer_front(), hbl=leitung("HBL"), hl=leitung("HL"), aufgleisen=aufgleisen(), abstossen=abstossen(), anhebepunkt=anhebepunkt(), gruen=pfeilschild(), weiss=feldschild(0.044, 0.070, (226, 228, 222), (112, 116, 112), 4), grau=feldschild(0.050, 0.074, (186, 190, 190), (112, 116, 118), 2),
             kasten_text=kasten_text(), dachnummer=dachnummer(), achsstand=achsstand(), einfuell=einfuell(), motor=motor(), fenster=feldschild(0.082, 0.100, (128, 136, 141), (112, 120, 125), 0))
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.img = fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= LED-Anzeigen
AN, AUS, GRUND = (186, 236, 52), (30, 33, 30), (8, 9, 9)
VORN, SEITE, INNEN, ZEILE_PX, LUECKE = (160, 22, 4), (156, 9, 5), (128, 8, 5), 96, 32          # Punkte breit, hoch, Bildpunkte je Punkt


def _setze(M, a, x, y):
    x = max(0, x); h, b = M.shape; a = a[:max(0, h - y), :max(0, b - x)]; M[y:y + a.shape[0], x:x + a.shape[1]] |= a


def vorn(linie, text):
    """Frontanzeige: Linie fett, Ziel daneben; kurze Texte mit breiten, lange mit schmalen Buchstaben (Fotos 650 725 und 650 728)."""
    b, h, _ = VORN; M = np.zeros((h, b), bool)
    if not text: return M
    for breit, abstand in ((True, 2), (False, 2), (False, 1)):
        l = LS.zeile_gross(linie, True, True, 2) if linie else np.zeros((16, 0), bool); z = LS.zeile_gross(text, breit, False, abstand); g = 7 if linie else 0
        if l.shape[1] + g + z.shape[1] <= b - 6: break
    x = max(0, (b - l.shape[1] - g - z.shape[1]) // 2); _setze(M, l, x, 3); _setze(M, z, x + l.shape[1] + g, 3); return M


def _einzeilig(form, linie, ziel, ueber=None):
    b, h, _ = form; M = np.zeros((h, b), bool)
    if not ziel: return M
    if ueber: T = [("über " + ueber, True), ("über " + ueber, False), ("über " + ueber.split(" - ")[-1], True), ("über " + ueber.split(" - ")[-1], False)]
    else: T = [(f"{linie} {ziel}".strip(), True), (f"{linie} {ziel}".strip(), False)]
    for t, fett in T:
        a = LS.zeile_klein(t, fett)
        if a.shape[1] <= b: break
    _setze(M, a, (b - a.shape[1]) // 2, (h - LS.H_KLEIN + 1) // 2); return M


ZIEL_BREITE = VORN[0] * VORN[2] + LUECKE + SEITE[0] * SEITE[2]
FELD_VORN = (0.0, VORN[0] * VORN[2] / ZIEL_BREITE, 0.0, VORN[1] * VORN[2] / ZEILE_PX)                  # u0, u1 und Anteil der Zeile (von oben)
FELD_SEITE = ((VORN[0] * VORN[2] + LUECKE) / ZIEL_BREITE, 1.0, 0.0, SEITE[1] * SEITE[2] / ZEILE_PX)
FELD_INNEN = ((VORN[0] * VORN[2] + LUECKE) / ZIEL_BREITE, (VORN[0] * VORN[2] + LUECKE + INNEN[0] * INNEN[2]) / ZIEL_BREITE, 56 / ZEILE_PX, 1.0)


def zugziel_bild(ziele):
    """Textur der Anzeigen: je Ziel zwei Zeilen (Ziel, „über …“); links das vordere Feld, rechts oben das seitliche, rechts unten das innere."""
    Z = []; x1 = VORN[0] * VORN[2] + LUECKE
    for l, z, u, _ in ziele:
        for teil in (0, 1):
            R = np.zeros((ZEILE_PX, ZIEL_BREITE, 3), np.uint8); R[:] = GRUND; q = teil and u
            for bild, x, y in ((BH.matrixbild(vorn("", "über " + u) if q else vorn(l, z), VORN[2], AN, AUS, GRUND), 0, 0), (BH.matrixbild(_einzeilig(SEITE, l, z, u if q else None), SEITE[2], AN, AUS, GRUND), x1, 0), (BH.matrixbild(_einzeilig(INNEN, l, z, u if q else None), INNEN[2], AN, AUS, GRUND), x1, 56)): R[y:y + bild.shape[0], x:x + bild.shape[1]] = bild
            Z.append(R)
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    A, m = baue_atlas(); im = Image.new("RGB", A.img.size, (120, 128, 134)); im.paste(A.img, (0, 0), A.img); im.save(sys.argv[1] + "/atlas650.png"); z = zugziel_bild(MA.ZIELE); z.save(sys.argv[1] + "/zugziel650.png"); print(A.img.size, len(m), z.size)
