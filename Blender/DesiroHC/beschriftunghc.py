"""Beschriftungen und Anzeigen des Desiro HC (BR 1462/4462, Franken-Thüringen-Express) als Texturen, im Code
gezeichnet nach Fotos (siehe README): Schilderatlas außen, Zugzielanzeigen als bernsteinfarbene LED-Punktmatrix
(vorn 160 x 16, seitlich 128 x 24 Punkte in einem Bild), Fahrgastbildschirme und Laufschrift.

Alle Schilder werden in Metern gezeichnet (x nach rechts, y nach unten).
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in ("../BR1440", "../BR612"): sys.path.insert(1, os.path.join(HIER, _p))
import beschriftung as BS
import beschriftung612 as B6
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, SCHWARZ, GELB, text_schild, _beschneiden
import punktschrifthc as PS

KURSIV = "/usr/share/fonts/opentype/inter/InterDisplay-BoldItalic.otf"
GROTESK, GROTESK_M = BS.INTER + "Regular.otf", BS.INTER + "Medium.otf"
KLASSE = (232, 235, 234)
PIKTO = (24, 34, 84)
ROT = (206, 14, 16)


# ======================================================================= Logos und Schriftzüge
def db_zeichen(h, ppm):
    """DB-Zeichen einfarbig weiß auf dem Lack: Rahmen und Buchstaben des Originallogos, Innenfläche offen (Foto 4462 505)."""
    logo = BS.logo_bild("Deutsche_Bahn_AG-Logo.png"); a = np.asarray(logo).astype(float); rot = np.clip((235 - a[..., 1]) / 200, 0, 1) * a[..., 3]; w = h * logo.width / logo.height; B = Blatt(w, h, ppm); B.bild(Image.fromarray(np.dstack([np.full(rot.shape + (3,), 246, np.uint8), rot.astype(np.uint8)]), "RGBA"), 0, 0, w, h); return B


def bahnland():
    """Wortmarke „Bahnland Bayern“ mit den beiden Winkeln in Weiß (Lage nach Foto 4462 505)."""
    B = Blatt(0.506, 0.487, 1100); wm = BS.logo_bild("Bahnland_Bayern_logo.png"); a = np.asarray(wm).copy(); blau = (a[..., 2].astype(int) - a[..., 1]) > 50; blau &= a[..., 1] < 130; ys, xs = np.nonzero(blau & (a[..., 3] > 120)); s = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; m, mb = a[s], blau[s]
    al = np.where(mb | (m[..., 1] < 130), m[..., 3], 0); wort = Image.fromarray(np.dstack([np.full(al.shape + (3,), 250, np.uint8), al.astype(np.uint8)]), "RGBA"); w = 0.480; h = w * wort.height / wort.width; B.bild(wort, 0.012, 0.150, w, h)
    B.linie([(0.210, 0.110), (0.394, 0.0095), (0.402, 0.115)], WEISS, 0.017); B.linie([(0.090, 0.361), (0.114, 0.4765), (0.430, 0.328), (0.410, 0.246)], WEISS, 0.017); return B


def freistaat():
    """Weißes Schild „Freistaat Thüringen“ mit dem Landeswappen (Originalgrafik von Wikimedia Commons)."""
    w, h = 0.758, 0.299; B = Blatt(w, h, 1050, (247, 248, 247)); B.text(w * 0.692, h * 0.35, "Freistaat", 0.040, (112, 118, 124), GROTESK, anker="r", breite=w * 0.273); B.text(w * 0.692, h * 0.64, "Thüringen", 0.0655, (46, 50, 56), GROTESK_M, anker="r", breite=w * 0.592)
    im = Image.open(os.path.join(HIER, "logos", "Coat_of_arms_of_Thuringia.png")).convert("RGBA"); bh = h * 0.53; bw = bh * im.width / im.height; B.bild(im, w * 0.8225 - bw / 2, h * 0.195, bw, bh); return B


def wir_fahren():
    B = Blatt(0.545, 0.085, 1300); B.text(0.010, 0.0665, "Wir fahren für:", 0.0525, WEISS, KURSIV, breite=0.522); return B


def fte():
    """Schriftzug „Franken-Thüringen-Express“."""
    B = Blatt(2.60, 0.215, 760); B.text(0.012, 0.158, "Franken-Thüringen-Express", 0.133, KLASSE, SANS, breite=2.570); return B


# ======================================================================= Klassen und Piktogramme
def _rahmen(B, x, y, g): B.rechteck(x, y, x + g, y + g, PIKTO, rand=WEISS, b=0.0034); return lambda u, v: (x + g * u, y + g * v)


def _nichtraucher(B, x, y, g):
    """Zigarette, Rauch und roter Querstrich auf dunkelblauem Grund."""
    p = _rahmen(B, x, y, g); B.rechteck(*p(.16, .56), *p(.70, .67), WEISS); B.rechteck(*p(.74, .56), *p(.80, .67), WEISS); B.linie([p(.72, .48), p(.76, .38), p(.70, .30), p(.74, .20)], WEISS, g * .045); B.linie([p(.18, .84), p(.84, .16)], (228, 28, 36), g * .085)


def _kamera(B, x, y, g):
    """Videoüberwachung."""
    p = _rahmen(B, x, y, g); B.flaeche([p(.20, .30), p(.68, .22), p(.74, .44), p(.26, .54)], WEISS); B.flaeche([p(.72, .27), p(.86, .22), p(.88, .44), p(.76, .42)], WEISS); B.linie([p(.38, .52), p(.42, .76), p(.18, .76)], WEISS, g * .070); B.linie([p(.18, .62), p(.18, .88)], WEISS, g * .070)


def _fahrkarte(B, x, y, g):
    """Hand mit Fahrkarte."""
    p = _rahmen(B, x, y, g); B.flaeche([p(.40, .14), p(.76, .20), p(.68, .56), p(.33, .50)], WEISS)
    for v in (.26, .35): B.linie([p(.46, v), p(.66, v + .035)], PIKTO, g * .032)
    B.flaeche([p(.12, .62), p(.34, .50), p(.48, .56), p(.60, .62), p(.88, .62), p(.88, .71), p(.76, .73), p(.74, .81), p(.62, .87), p(.34, .88), p(.12, .82)], WEISS); B.linie([p(.50, .725), p(.76, .725)], PIKTO, g * .022)


def klasse(ziffer, kurz=False):
    """Klassenziffer mit Piktogrammen, Strich und Text. kurz: am Führerstand nur das Fahrkartenzeichen."""
    B = Blatt(0.215, 0.80 if not kurz else 0.565, 1000); g = 0.095; x0 = 0.108
    if ziffer == "1": B.flaeche([(x0 + d, y) for d, y in ((-.024, .008), (.022, .008), (.022, .230), (.062, .230), (.062, .268), (-.062, .268), (-.062, .230), (-.024, .230), (-.024, .062), (-.066, .076), (-.066, .040))], KLASSE)
    else: B.text(x0, 0.268, ziffer, 0.260, KLASSE, SANS, breite=0.158, anker="m")
    if kurz: _fahrkarte(B, x0 - g / 2, 0.335, g); y = 0.462
    else: _nichtraucher(B, 0.006, 0.340, g); _kamera(B, 0.114, 0.340, g); _fahrkarte(B, 0.006, 0.450, g); y = 0.638
    B.linie([(0.006, y), (0.208, y)], KLASSE, 0.0045); B.text(0.006, y + 0.034, "Mitfahrt nur mit", 0.0170, KLASSE, DIN, breite=0.172); B.text(0.006, y + 0.066, "gültiger Fahrkarte", 0.0170, KLASSE, DIN, breite=0.186); return B


def rad(b=0.55, h=0.34):
    """Weißes Fahrrad wie über Tür 2 und an den Mehrzweckbereichen."""
    B = Blatt(b, h, 900); k = b / 0.55; q = 0.022 * k; p = lambda u, v: (u * k, h - 0.012 - v * k); r = 0.099
    for u in (0.111, 0.438): B.kreis(*p(u, r), (r + 0.004) * k, None, WEISS, q)
    for l in ([(0.111, r), (0.190, 0.232), (0.262, r), (0.111, r)], [(0.176, 0.196), (0.352, 0.232), (0.262, r)], [(0.190, 0.232), (0.176, 0.272)], [(0.438, r), (0.346, 0.262), (0.352, 0.290), (0.300, 0.290)]): B.linie([p(*c) for c in l], WEISS, q)
    B.flaeche([p(*c) for c in ((0.130, 0.292), (0.222, 0.292), (0.218, 0.272), (0.170, 0.262), (0.134, 0.274))], WEISS)
    for c in ((0.111, r), (0.262, r), (0.438, r), (0.300, 0.290)): B.kreis(*p(*c), q * 0.55, WEISS)
    return B


# ======================================================================= Anschriften auf Band und Schürze
DUNKEL = (40, 42, 45)


def uic(nummer):
    """Fahrzeugnummer auf dem hellen Band, Länderkürzel unterstrichen (Foto 1462 031)."""
    q = BS.uic_pruefziffer("9480" + nummer.replace(" ", "")); h = 0.078; B = Blatt(0.985, 0.118, 1000); a = B.text(0.008, 0.092, f"94 80 {nummer}-{q} ", h, DUNKEL, DIN, breite=0.755); b = B.text(0.008 + a, 0.092, "D", h, DUNKEL, DIN, breite=0.046); B.linie([(0.010 + a, 0.108), (0.004 + a + b, 0.108)], DUNKEL, 0.0070); B.text(0.008 + a + b + 0.008, 0.092, "-DB", h, DUNKEL, DIN, breite=0.130); return B


def bremse_kurz():
    """Kasten mit der Bremsbauart unter dem Bogenhalbmesser."""
    B = Blatt(0.345, 0.080, 1200); B.rechteck(0.002, 0.002, 0.343, 0.078, None, rand=DUNKEL, b=0.0036); B.text(0.014, 0.057, "KBR KBR II", 0.036, DUNKEL, DIN); return B


def wc_feld():
    B = Blatt(0.058, 0.058, 1300); B.rechteck(0.0015, 0.0015, 0.0565, 0.0565, None, rand=DUNKEL, b=0.0026); B.text(0.029, 0.0395, "WC", 0.0205, DUNKEL, DIN_FETT, anker="m"); return B


def magnet():
    """Zeichen der Magnetschienenbremse neben leerem Datenkasten (Foto 4462 505)."""
    B = Blatt(0.72, 0.150, 1000); B.rechteck(0.002, 0.004, 0.440, 0.146, None, rand=DUNKEL, b=0.0030); B.linie([(0.500, 0.146), (0.500, 0.100)], DUNKEL, 0.012); B.linie([(0.478, 0.146), (0.522, 0.146)], DUNKEL, 0.008); B.bogen(0.640, 0.080, 0.045, 180, 360, DUNKEL, 0.020); B.linie([(0.595, 0.078), (0.595, 0.128)], DUNKEL, 0.020); B.linie([(0.685, 0.078), (0.685, 0.128)], DUNKEL, 0.020); B.linie([(0.573, 0.134), (0.617, 0.134)], DUNKEL, 0.012); B.linie([(0.663, 0.134), (0.707, 0.134)], DUNKEL, 0.012); return B


def achse(text, rechts=False):
    """Achsbezeichnung mit kleinem Datenfeld über dem Rad; rechts: Bezeichnung hinter dem Feld."""
    B = Blatt(0.240, 0.075, 1300); B.text(0.004 if not rechts else 0.236, 0.062, text, 0.046, DUNKEL, DIN, anker="r" if rechts else "l"); x = 0.088 if not rechts else 0.004; B.rechteck(x, 0.010, x + 0.148, 0.066, (150, 152, 150), rand=(104, 106, 106), b=0.0014)
    for i in range(3): B.linie([(x + 0.008, 0.021 + 0.017 * i), (x + (0.138, 0.120, 0.132)[i], 0.021 + 0.017 * i)], (96, 98, 98), 0.0040)
    return B


def pfeilmass(text, enden=False):
    """Maß mit Pfeilen (Drehzapfenabstand) oder mit Endstrichen (Länge über Kupplung); Meter und Nachkommastellen kleiner."""
    ganz, rest = text.split(",") if enden else (text, ""); rest = "," + rest if rest else ""; k = 0.0490; c = B6.kapital(DIN)[0]; laenge = lambda t, h: B6.font(DIN, 1000).getlength(t) / 1000 * h / c
    w = laenge(ganz, k) + laenge(rest, k * 0.72); b = w + 0.100; B = Blatt(b, 0.070, 1200); y = 0.034; B.text(0.050, 0.0585, ganz, k, WEISS, DIN); B.text(0.050 + laenge(ganz, k), 0.0585, rest, k * 0.72, WEISS, DIN) if rest else None
    for s in (0, 1):
        X = lambda d: d if not s else b - d
        if enden: B.linie([(X(0.006), 0.010), (X(0.006), 0.0585)], WEISS, 0.006); B.linie([(X(0.006), y), (X(0.040), y)], WEISS, 0.006)
        else: B.flaeche([(X(0.004), y), (X(0.028), y - 0.011), (X(0.028), y + 0.011)], WEISS); B.linie([(X(0.026), y), (X(0.042), y)], WEISS, 0.006)
    return B


def hebemarke(W=WEISS):
    """Anhebepunkt: Balken mit zwei Füßen über Dreieck."""
    B = Blatt(0.100, 0.066, 1200); B.rechteck(0.002, 0.003, 0.098, 0.013, W)
    for x in (0.006, 0.082): B.flaeche([(x, 0.013), (x + 0.012, 0.013), (x + 0.006, 0.025)], W)
    B.flaeche([(0.050, 0.013), (0.028, 0.050), (0.040, 0.050), (0.040, 0.062), (0.060, 0.062), (0.060, 0.050), (0.072, 0.050)], W); return B


def profil():
    """Begrenzungslinie GC mit Zusätzen DE2 und GI2 im weißen Rahmen."""
    B = Blatt(0.205, 0.225, 1200); b = 0.0060; B.rechteck(0.003, 0.003, 0.202, 0.222, None, rand=WEISS, b=b, r=0.004); B.linie([(0.022, 0.205), (0.022, 0.062), (0.044, 0.024), (0.106, 0.024), (0.128, 0.062), (0.128, 0.205), (0.022, 0.205)], WEISS, b); B.text(0.075, 0.140, "GC", 0.040, WEISS, DIN, anker="m"); B.text(0.139, 0.082, "DE2", 0.027, WEISS, DIN, breite=0.052); B.text(0.139, 0.190, "GI2", 0.027, WEISS, DIN, breite=0.046); return B


def kasten_zeichen(b, h, zeilen=3, farbe=WEISS):
    """Kleines umrandetes Datenfeld (Bedienhinweis): Zeichen links, Textzeilen."""
    B = Blatt(b, h, 1200); B.rechteck(0.0015, 0.0015, b - 0.0015, h - 0.0015, None, rand=farbe, b=0.0030); B.kreis(h * 0.40, h * 0.42, h * 0.19, None, farbe, 0.0026); B.linie([(h * 0.40, h * 0.62), (h * 0.40, h * 0.84)], farbe, 0.0026)
    for i in range(zeilen): B.linie([(h * 0.80, h * (0.24 + 0.52 * i / max(1, zeilen - 1))), (b - h * (0.12 + 0.10 * (i % 2)), h * (0.24 + 0.52 * i / max(1, zeilen - 1)))], farbe, 0.0032)
    return B


def bogen(text="R 150 m"):
    """Kleinster befahrbarer Bogenhalbmesser."""
    B = Blatt(0.270, 0.100, 1200); B.rechteck(0.002, 0.002, 0.268, 0.098, None, rand=DUNKEL, b=0.0052); B.text(0.135, 0.0730, text, 0.048, DUNKEL, DIN, anker="m"); return B


def bremstafel(typ):
    """Gewichte und Bremsen zwischen den Türen, dunkle Schrift auf dem hellen Band."""
    B = Blatt(0.83, 0.115, 1100); g = {1462: ("199 t", "160 km/h"), 4462: ("287 t", "190 km/h")}[typ]; F = DUNKEL
    B.rechteck(0.002, 0.004, 0.262, 0.110, None, rand=F, b=0.0032); B.linie([(0.002, 0.057), (0.262, 0.057)], F, 0.0028); B.linie([(0.090, 0.004), (0.090, 0.110)], F, 0.0028); B.text(0.046, 0.044, "R", 0.030, F, DIN, anker="m"); B.text(0.046, 0.097, "P", 0.030, F, DIN, anker="m"); B.text(0.176, 0.044, "R+Mg", 0.028, F, DIN, anker="m"); B.text(0.176, 0.097, "KBR", 0.028, F, DIN, anker="m")
    B.text(0.290, 0.046, g[0], 0.032, F, DIN); B.text(0.290, 0.100, g[1], 0.032, F, DIN); B.kreis(0.565, 0.057, 0.046, None, F, 0.0044); B.text(0.565, 0.074, "D", 0.036, F, DIN_FETT, anker="m"); B.bogen(0.700, 0.082, 0.050, 180, 360, F, 0.016); B.linie([(0.650, 0.080), (0.650, 0.104)], F, 0.016); B.linie([(0.750, 0.080), (0.750, 0.104)], F, 0.016); return B


def strich():
    """Weiße Linie an der Unterkante der Schürze (Anhebestelle)."""
    return Blatt(0.215, 0.014, 1000, WEISS)


def klappe():
    """Kleines Hinweiszeichen auf der Klappe: Kasten mit Pfeil."""
    B = Blatt(0.062, 0.078, 1200); B.rechteck(0.0015, 0.0015, 0.0605, 0.0765, None, rand=WEISS, b=0.0026); B.flaeche([(0.031, 0.014), (0.014, 0.036), (0.048, 0.036)], WEISS); B.rechteck(0.024, 0.036, 0.038, 0.062, WEISS); return B


def heimat():
    B = Blatt(0.34, 0.082, 1200)
    for i, s in enumerate(("DB Regio AG", "Franken-Thüringen-Express", "Nürnberg")): B.text(0.004, 0.021 + 0.026 * i, s, 0.0165, DUNKEL, DIN)
    return B


def siemens():
    B = Blatt(0.205, 0.040, 1200); B.text(0.004, 0.0335, "SIEMENS", 0.027, (208, 212, 212), BS.FONT_BOLD, breite=0.196); return B


def hinweis_kuppeln():
    """Dreizeiliger weißer Hinweis am Übergang."""
    return text_schild(["Vor dem Trennen", "Übergang sichern,", "Kabel abziehen"], 0.0165, WEISS, 1.75)


def verbot():
    """Rot umrandetes Verbotszeichen: Aufsteigen verboten."""
    B = Blatt(0.090, 0.090, 1300); c = 0.045; B.kreis(c, c, 0.0435, (208, 16, 28)); B.kreis(c, c, 0.0345, WEISS); B.kreis(c + 0.004, 0.026, 0.0060, SCHWARZ); B.linie([(c + 0.002, 0.034), (c - 0.002, 0.050), (c + 0.010, 0.064)], SCHWARZ, 0.0070); B.linie([(c, 0.038), (c + 0.014, 0.044)], SCHWARZ, 0.0045); B.linie([(c - 0.002, 0.050), (c - 0.013, 0.064)], SCHWARZ, 0.0060); B.linie([(0.018, 0.018), (0.072, 0.072)], (208, 16, 28), 0.0085); return B


def blitz(g=0.100):
    """Gelbes Warndreieck Hochspannung."""
    h = g * 0.90; B = Blatt(g, h, 1300); B.flaeche([(g / 2, 0.0), (0.0, h), (g, h)], SCHWARZ); q = 0.085; B.flaeche([(g / 2, h * q * 1.9), (g * q, h * (1 - q * .62)), (g * (1 - q), h * (1 - q * .62))], GELB); B.flaeche([(g * u, h * v) for u, v in ((.555, .30), (.40, .62), (.50, .60), (.44, .86), (.62, .52), (.515, .54))], SCHWARZ); return B


def schaku():
    """Schilder auf dem Kontaktkasten der Kupplung: Verriegelungszeichen zwischen zwei Warndreiecken."""
    B = Blatt(0.30, 0.055, 1500); w = 0.046
    for x in (0.004, 0.250): B.flaeche([(x + w / 2, 0.004), (x, 0.047), (x + w, 0.047)], GELB); B.flaeche([(x + w * u, 0.004 + 0.043 * v) for u, v in ((.555, .32), (.42, .64), (.50, .62), (.45, .88), (.61, .56), (.515, .58))], SCHWARZ)
    B.rechteck(0.112, 0.006, 0.188, 0.047, (236, 238, 237), r=0.002); B.flaeche([(0.120, 0.012), (0.147, 0.0265), (0.120, 0.041)], SCHWARZ); B.flaeche([(0.180, 0.012), (0.153, 0.0265), (0.180, 0.041)], SCHWARZ); return B


def notklappe():
    """Umrandetes Hinweisschild neben der Notentriegelung der Tür."""
    B = Blatt(0.115, 0.075, 1300); B.rechteck(0.0015, 0.0015, 0.1135, 0.0735, None, rand=WEISS, b=0.0028); B.flaeche([(0.012, 0.050), (0.040, 0.030), (0.046, 0.038), (0.018, 0.058)], WEISS); B.flaeche([(0.062, 0.022), (0.092, 0.038), (0.062, 0.054)], WEISS); return B


def rollstuhl():
    """Weißes Rollstuhlzeichen über Tür 1 des barrierefreien Endwagens (Zeichnung DB-Steckbrief)."""
    B = Blatt(0.29, 0.345, 1000); W = WEISS; b = 0.026; B.kreis(0.115, 0.034, 0.030, W); B.linie([(0.118, 0.082), (0.126, 0.196), (0.212, 0.196), (0.244, 0.292), (0.278, 0.280)], W, b); B.linie([(0.122, 0.130), (0.196, 0.130)], W, b * .75); B.bogen(0.122, 0.232, 0.096, 18, 232, W, b * .85); return B


def baue_atlas(wagen):
    """Schilderatlas eines Triebzugs. Rückgabe (Atlas, Maße in Metern)."""
    typ = wagen[0].typ; lang = {1462: "105,25m", 4462: "157,25m"}[typ]
    S = dict(db_front=db_zeichen(0.202, 1500), db_seite=db_zeichen(0.279, 1100), bahnland=bahnland(), freistaat=freistaat(), wir_fahren=wir_fahren(), fte=fte(), klasse1=klasse("1"), klasse2=klasse("2"), klasse1k=klasse("1", True), klasse2k=klasse("2", True), rad=rad(), dz_ew=pfeilmass("18,58m"), dz_mw=pfeilmass("19,00m"), lang=pfeilmass(lang, True), hebemarke=hebemarke(), profil=profil(),
             feld1=kasten_zeichen(0.150, 0.110), feld2=kasten_zeichen(0.170, 0.120), feld_rot=kasten_zeichen(0.110, 0.062, 2), feld_d=kasten_zeichen(0.200, 0.100, 3, DUNKEL), bogen=bogen(), bremse=bremstafel(typ), bremse_kurz=bremse_kurz(), wc=wc_feld(), magnet=magnet(), heimat=heimat(), siemens=siemens(), strich=strich(), klappe=klappe(), hebemarke_d=hebemarke(DUNKEL), trennen=hinweis_kuppeln(), verbot=verbot(), blitz=blitz(), schaku=schaku(), notklappe=notklappe(), rolli=rollstuhl())
    for i in range(1, 5):          # Bezeichnung außen, Feld zur Drehgestellmitte: links am Wagen läuft xd nach rechts, rechts nach links
        for q in "LR": S[f"achse{i}{q}"] = achse(f"{i}{q}", (i % 2 == 0) == (q == "L"))
    for w in wagen:
        S["uic_" + w.name] = uic(w.nummer)
        if w.art == "end": n = w.nummer; B = Blatt(0.400, 0.092, 1500); B.text(0.005, 0.0855, n, 0.0790, WEISS, DIN, breite=0.390); S["nr_" + w.name] = B; S["seite_" + w.name] = text_schild([n], 0.094, WEISS)
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugzielanzeigen
AMBER, AUS, GRUND = (255, 148, 44), (30, 31, 33), (9, 10, 12)
VORN, SEITE, ZEILE_PX, LUECKE = (160, 16, 6), (128, 24, 4), 96, 32          # Punkte breit, hoch, Bildpunkte je Punkt


def vorn(linie, text):
    """Anzeige über der Frontscheibe: Linie links, Ziel daneben mit Abstand, Block mittig (Foto 4462 507)."""
    b, h, _ = VORN; M = np.zeros((h, b), bool)
    if not text: return M
    for abstand, fett in ((2, True), (1, True), (1, False)):
        a, z = PS.zeile(linie.replace(" ", ""), abstand, fett), PS.zeile(text, abstand, fett); frei = b - a.shape[1] - z.shape[1]
        if frei >= (8 if linie else 0): break
    lk = min(27, frei) if linie else 0; z = z[:, :b - a.shape[1] - lk]; x = (b - a.shape[1] - lk - z.shape[1]) // 2; M[3:3 + PS.HOEHE, x:x + a.shape[1]] = a; x += a.shape[1] + lk; M[3:3 + PS.HOEHE, x:x + z.shape[1]] = z; return M


def seitlich(linie, ziel, ueber, teil):
    """Seitenanzeige mit zwei Textzeilen in dünner Punktschrift: oben Linie und Ziel, unten „über …“ (zu lange Texte in zwei Teilen)."""
    b, h, _ = SEITE; M = np.zeros((h, b), bool); setze = lambda a, x, y: M.__setitem__((slice(y, y + a.shape[0]), slice(x, min(b, x + a.shape[1]))), a[:, :max(0, b - x)])
    if not ziel: return M
    if not linie: a = PS.zeile(ziel); setze(a, (b - a.shape[1]) // 2, 6); return M
    l = PS.zeile(linie.replace(" ", ""), 1, False); z = PS.zeile(ziel, 1, False); setze(l, 1, 1); setze(z, l.shape[1] + 6, 1)
    if ueber:
        t = "über " + ueber
        if PS.zeile(t, 1, False).shape[1] > b - 1: u = ueber.split(" - "); k = (len(u) + 1) // 2; t = ("über " + " - ".join(u[:k]) + " -") if teil == 0 else " - ".join(u[k:])
        setze(PS.zeile(t, 1, False), 1, 13 - 1)
    return M


def matrixbild(M, p, an=AMBER, aus=AUS, grund=GRUND):
    """Punktfeld als Bild: runde Leuchtdioden, dunkle Punkte gerade noch sichtbar."""
    q = 8; a = (np.arange(p * q) + 0.5) / q - p / 2; K = (np.hypot(a[:, None], a[None]) < 0.45 * p).astype(float).reshape(p, q, p, q).mean((1, 3)); h, w = M.shape
    F = np.kron(M, np.ones((p, p)))[..., None]; K = np.tile(K, (h, w))[..., None]; an, aus, grund = (np.array(c, float) for c in (an, aus, grund))
    return np.clip(np.where(F > 0, an * np.maximum(K, 0.20), aus * K + grund * (1 - K)), 0, 255).astype(np.uint8)


ZIEL_BREITE = VORN[0] * VORN[2] + LUECKE + SEITE[0] * SEITE[2]
FELD_VORN = (0.0, VORN[0] * VORN[2] / ZIEL_BREITE); FELD_SEITE = ((VORN[0] * VORN[2] + LUECKE) / ZIEL_BREITE, 1.0)


def zugziel_bild(ziele):
    """Textur der Zugzielanzeigen: links das vordere, rechts das seitliche Feld; Zeile 2j Ziel, Zeile 2j+1 „über …“."""
    Z = []
    for l, z, u, _ in ziele:
        for teil in (0, 1): R = np.zeros((ZEILE_PX, ZIEL_BREITE, 3), np.uint8); R[:] = GRUND; a = matrixbild(vorn(l, z) if teil == 0 or not u else vorn("", "über " + u), VORN[2]); b = matrixbild(seitlich(l, z, u, teil), SEITE[2]); R[:, :a.shape[1]] = a; R[:, -b.shape[1]:] = b; Z.append(R)
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    import massehc as MA
    aus = sys.argv[1]; W = MA.wagen(4462, 3) if len(sys.argv) > 2 else MA.wagen(1462, 31)
    A, m = baue_atlas(W); im = Image.new("RGB", A.img.size, (150, 60, 60)); im.paste(A.img, (0, 0), A.img); im.save(os.path.join(aus, "atlas.png")); zugziel_bild(MA.ZIELE).save(os.path.join(aus, "zugziel.png")); print(A.img.size, len(m))
