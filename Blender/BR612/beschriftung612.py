"""Beschriftungen und Anzeigen der BR 612 als Texturen, im Code gezeichnet nach Fotos (siehe README):
Schilderatlas (DB-Zeichen, Nummern, Klassenschilder, Anschriftentafel, Türaufkleber …), Zugzielanzeigen als
weiße LED-Punktmatrix und die Bildschirme innen.

Alle Schilder werden in Metern gezeichnet (x nach rechts, y nach unten); MASSE hält Breite und Höhe.
"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import beschriftung as BS

HIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schrift")
DIN = os.path.join(HIER, "D-DIN-PRO-500-Medium.otf"); DIN_FETT = os.path.join(HIER, "D-DIN-PRO-700-Bold.otf"); SANS = os.path.join(HIER, "source-sans-3-latin-700-normal.woff")
WEISS, SCHWARZ, ROT, GELB, BLAU = (244, 246, 245), (18, 19, 21), (206, 14, 16), (246, 190, 0), (22, 44, 120)
SS = 3
_F, _K = {}, {}


def font(datei, px):
    k = (datei, int(px)); _F.setdefault(k, ImageFont.truetype(datei, int(px))); return _F[k]


def kapital(datei):
    """Versalhöhe je Einheit Schriftgrad."""
    if datei not in _K: b = font(datei, 1000).getbbox("H"); _K[datei] = ((b[3] - b[1]) / 1000, b[1] / 1000)
    return _K[datei]


class Blatt:
    """Zeichenfläche in Metern mit Überabtastung."""

    def __init__(self, w, h, ppm=1000, grund=None):
        self.w, self.h, self.k = w, h, ppm * SS; self.px = (int(round(w * ppm)), int(round(h * ppm))); self.im = Image.new("RGBA", (self.px[0] * SS, self.px[1] * SS), (tuple(grund) + (255,)) if grund else (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)

    def _p(self, pts): return [(x * self.k, y * self.k) for x, y in pts]

    def rechteck(self, x0, y0, x1, y1, farbe=None, r=0.0, rand=None, b=0.002):
        self.d.rounded_rectangle([x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k], r * self.k, fill=farbe, outline=rand, width=max(1, int(round(b * self.k))) if rand else 0)

    def flaeche(self, pts, farbe): self.d.polygon(self._p(pts), fill=farbe)

    def linie(self, pts, farbe, b): self.d.line(self._p(pts), fill=farbe, width=max(1, int(round(b * self.k))), joint="curve")

    def kreis(self, x, y, r, farbe=None, rand=None, b=0.002):
        self.d.ellipse([(x - r) * self.k, (y - r) * self.k, (x + r) * self.k, (y + r) * self.k], fill=farbe, outline=rand, width=max(1, int(round(b * self.k))) if rand else 0)

    def bogen(self, x, y, r, a0, a1, farbe, b):
        q = np.radians(np.linspace(a0, a1, 40)); o, i = r + b / 2, r - b / 2; self.flaeche([(x + o * math.cos(t), y + o * math.sin(t)) for t in q] + [(x + i * math.cos(t), y + i * math.sin(t)) for t in q[::-1]], farbe)

    def text(self, x, y, s, hoehe, farbe=WEISS, datei=DIN, breite=None, anker="l", sperr=0.0):
        """Text mit Versalhöhe hoehe, Grundlinie y; breite erzwingt die Gesamtbreite. Rückgabe: Breite in m."""
        c, oben = kapital(datei); g = hoehe * self.k / c; f = font(datei, max(4, round(g))); n = f.getlength(s) + sperr * self.k * (len(s) - 1); W, H = int(n + g * 0.6), int(g * 1.8); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); q = g * 0.3
        if sperr:
            for ch in s: d.text((q, g * 0.3), ch, font=f, fill=tuple(farbe) + (255,)); q += f.getlength(ch) + sperr * self.k
        else: d.text((q, g * 0.3), s, font=f, fill=tuple(farbe) + (255,))
        z = 1.0
        if breite: z = breite * self.k / n; lay = lay.resize((max(1, int(W * z)), H), Image.LANCZOS)
        b = n * z / self.k; x0 = x - {"l": 0, "m": b / 2, "r": b}[anker]; self._auf(lay, x0 * self.k - g * 0.3 * z, y * self.k - g * 0.3 - (oben + c) * g); return b

    def _auf(self, lay, x, y):
        x, y = int(round(x)), int(round(y)); q = Image.new("RGBA", self.im.size, (0, 0, 0, 0)); q.paste(lay, (x, y)); self.im.alpha_composite(q); self.d = ImageDraw.Draw(self.im)

    def bild(self, im, x, y, w, h): self._auf(im.resize((max(1, int(w * self.k)), max(1, int(h * self.k))), Image.LANCZOS), x * self.k, y * self.k)

    def fertig(self): return self.im.resize(self.px, Image.LANCZOS)


# ======================================================================= DB-Zeichen
def db_zeichen(h, ppm):
    """DB-Zeichen, wie es auf roten Fahrzeugen klebt: Originallogo mit Rahmen in Wagenfarbe und feiner weißer Außenlinie."""
    logo = BS.logo_bild("Deutsche_Bahn_AG-Logo.png"); a = np.asarray(logo).astype(float); weiss = np.clip((a[..., 1] - 60) / 150, 0, 1)[..., None]; rgb = np.array(ROT) * (1 - weiss) + np.array(WEISS) * weiss; im = Image.fromarray(np.dstack([rgb, a[..., 3]]).astype(np.uint8), "RGBA")
    w = h * im.width / im.height; B = Blatt(w, h, ppm); B.bild(im, 0, 0, w, h); t = h * 0.022; B.rechteck(t * 0.3, t * 0.3, w - t * 0.3, h - t * 0.3, None, r=h * 0.155, rand=WEISS, b=t); return B


def regio_db():
    B = Blatt(1.62, 0.34, 800); B.text(0.0, 0.2945, "REGIO", 0.274, datei=SANS, breite=1.085); L = db_zeichen(0.34, 800); B.bild(L.im, 1.62 - L.w, 0, L.w, 0.34); return B


def bahnland():
    """„Wir fahren für das Bahnland Bayern“ mit den beiden Winkeln, nach Foto Burgkunstadt."""
    G = (206, 210, 208); B = Blatt(1.20, 0.60, 760); wm = BS.logo_bild("Bahnland_Bayern_logo.png"); a = np.asarray(wm).copy(); blau = (a[..., 2].astype(int) - a[..., 1]) > 50; blau &= a[..., 1] < 130; ys, xs = np.nonzero(blau & (a[..., 3] > 120)); m = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; mb = blau[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    al = np.where(mb | (m[..., 1] < 130), m[..., 3], 0); wort = Image.fromarray(np.dstack([np.full(al.shape + (3,), G, np.uint8), al.astype(np.uint8)]), "RGBA"); h = 0.235; w = h * wort.width / wort.height; B.bild(wort, 0.520, 0.183, w, h)
    B.text(0.435, 0.262, "Wir fahren", 0.060, G, SANS, anker="r"); B.text(0.435, 0.352, "für das", 0.060, G, SANS, anker="r")
    B.linie([(0.760, 0.128), (1.040, 0.004), (1.036, 0.152)], G, 0.022); B.linie([(0.640, 0.445), (0.668, 0.592), (1.092, 0.412), (1.066, 0.330)], G, 0.022); return B


# ======================================================================= Klassenschild, Piktogramme
def _zigarette(B, x, y, g):
    """Rauchverbot: dunkles Feld, weißer Kreis mit Schrägstrich, Zigarette."""
    B.rechteck(x, y, x + g, y + g, (52, 26, 32), rand=WEISS, b=0.0022); c = (x + g / 2, y + g / 2); B.kreis(*c, g * 0.40, WEISS); B.kreis(*c, g * 0.315, (52, 26, 32)); B.linie([(c[0] - g * 0.20, c[1] + 0.012), (c[0] + g * 0.22, c[1] + 0.012)], WEISS, g * 0.075); B.linie([(c[0] + g * 0.14, c[1] - 0.002), (c[0] + g * 0.18, c[1] - 0.020)], WEISS, g * 0.035); B.linie([(c[0] - g * 0.26, c[1] + g * 0.26), (c[0] + g * 0.26, c[1] - g * 0.26)], WEISS, g * 0.085)


def _fahrkarte(B, x, y, g):
    """Hand mit Fahrkarte."""
    D = (52, 26, 32); B.rechteck(x, y, x + g, y + g, D, rand=WEISS, b=0.0022); p = lambda u, v: (x + g * u, y + g * v); B.flaeche([p(.36, .10), p(.74, .10), p(.74, .56), p(.36, .56)], WEISS)
    for v in (.20, .29, .38): B.linie([p(.42, v), p(.68, v)], D, g * 0.030)
    B.flaeche([p(.14, .60), p(.40, .46), p(.52, .46), p(.52, .53), p(.42, .57), p(.86, .57), p(.86, .66), p(.80, .68), p(.80, .75), p(.72, .76), p(.72, .83), p(.40, .86), p(.14, .82)], WEISS); B.linie([p(.52, .665), p(.80, .665)], D, g * 0.018); B.linie([p(.52, .750), p(.74, .750)], D, g * 0.018)


def klasse(ziffer):
    B = Blatt(0.205, 0.745, 1000); B.text(0.010, 0.292, ziffer, 0.288, WEISS, BS.FONT_BOLD, breite=0.172); _zigarette(B, 0.003, 0.350, 0.094); _fahrkarte(B, 0.106, 0.350, 0.094)
    B.linie([(0.003, 0.655), (0.200, 0.655)], WEISS, 0.0045); B.text(0.004, 0.697, "Einstieg nur mit", 0.018, WEISS, DIN, breite=0.176); B.text(0.004, 0.731, "gültiger Fahrkarte", 0.018, WEISS, DIN, breite=0.194); return B


def wlan():
    """Funkzeichen mit drei Bögen über einem Punkt."""
    F = (205, 209, 214); B = Blatt(0.345, 0.360, 900); x, y = 0.1725, 0.305; B.kreis(x, y, 0.052, F)
    for r, b in ((0.112, 0.036), (0.189, 0.045), (0.280, 0.046)): B.bogen(x, y, r, -90 - 36, -90 + 36, F, b)
    return B


def rad():
    """Fahrrad wie am Zug (Foto Drehgestell VT 612, 289 Bildpunkte je Meter)."""
    k = 1 / 289.0; B = Blatt(208 * k, 126 * k, 1000); p = lambda u, v: ((u - 493) * k, (v - 87) * k); b = 7.6 * k
    for u in (534, 660): B.kreis(*p(u, 172), 39 * k, None, WEISS, b)
    for q in ([(562, 102), (588, 177)], [(566, 117), (533, 176)], [(530, 177), (590, 177)], [(566, 115), (640, 115)], [(588, 177), (641, 119)], [(616, 92), (634, 92), (643, 118), (660, 172)]): B.linie([p(*c) for c in q], WEISS, b)
    for c in ((660, 172), (588, 177), (530, 177), (616, 92)): B.kreis(*p(*c), b / 2, WEISS)
    B.flaeche([p(*c) for c in ((546, 93), (581, 93), (580, 101), (562, 106), (549, 105))], WEISS); return B


def rollstuhl(g=0.075):
    """Dunkles Quadrat: Rollstuhl auf Einstiegshilfe."""
    B = Blatt(g, g, 1400, (44, 46, 50)); p = lambda u, v: (g * u, g * v); B.rechteck(0.001, 0.001, g - 0.001, g - 0.001, None, rand=WEISS, b=0.0012); W = WEISS; B.kreis(*p(.55, .20), g * .065, W); B.linie([p(.55, .30), p(.55, .52), p(.72, .52), p(.79, .70)], W, g * .055); B.linie([p(.55, .38), p(.68, .38)], W, g * .040); B.bogen(*p(.55, .56), g * .165, 20, 235, W, g * .045); B.linie([p(.16, .80), p(.88, .80)], W, g * .035); B.linie([p(.20, .44), p(.20, .70)], W, g * .030); B.flaeche([p(.20, .36), p(.14, .46), p(.26, .46)], W); return B


def tuer_warnung(g=0.072):
    """Weißes Quadrat: schließende Tür mit gelbem Warndreieck."""
    B = Blatt(g, g, 1400, WEISS); p = lambda u, v: (g * u, g * v); B.rechteck(0.0006, 0.0006, g - 0.0006, g - 0.0006, None, rand=SCHWARZ, b=0.0018); N = (24, 34, 96)
    for a, c in ((.10, .40), (.60, .90)): B.flaeche([p(a, .12), p(c, .12), p(c, .82), p(a, .82)], N); B.flaeche([p(a + .05, .18), p(c - .05, .18), p(c - .05, .46), p(a + .05, .46)], (150, 190, 226))
    B.flaeche([p(.36, .60), p(.24, .52), p(.24, .68)], (222, 20, 30)); B.flaeche([p(.64, .60), p(.76, .52), p(.76, .68)], (222, 20, 30)); B.flaeche([p(.50, .32), p(.31, .66), p(.69, .66)], SCHWARZ); B.flaeche([p(.50, .37), p(.35, .635), p(.65, .635)], GELB); B.linie([p(.50, .45), p(.50, .55)], SCHWARZ, g * .035); B.kreis(*p(.50, .60), g * .018, SCHWARZ); return B


def tuer_taste(g=0.072):
    """Blaues Quadrat: Hand drückt den Türtaster."""
    B = Blatt(g, g, 1400, (24, 34, 96)); p = lambda u, v: (g * u, g * v); W = WEISS; B.rechteck(0.0006, 0.0006, g - 0.0006, g - 0.0006, None, rand=W, b=0.0010); B.kreis(*p(.40, .26), g * .150, None, W, g * .035); B.kreis(*p(.40, .26), g * .075, (0, 150, 90))
    B.flaeche([p(.35, .28), p(.45, .28), p(.46, .54), p(.54, .50), p(.62, .53), p(.70, .55), p(.77, .60), p(.78, .76), p(.72, .90), p(.42, .90), p(.33, .78), p(.22, .64), p(.28, .59), p(.36, .66)], W); return B


# ======================================================================= Anschriften
def anschriftentafel(nummer, gattung, wc, heimat=("DB Regio AG", "Region Bayern", "Hof")):
    """Weiße Anschriften auf dem Gerätekasten, Aufteilung nach dem Foto des 612 622 (650 Bildpunkte je Meter)."""
    k = 1 / 650.0; B = Blatt(2.20, 0.290, 900); X = lambda u: (u - 78) * k; Y = lambda v: (v - 592) * k; q = BS.uic_pruefziffer("95800" + nummer.replace(" ", "")); T = lambda u, v, s, h, **a: B.text(X(u), Y(v), s, h * k, **a)
    T(118, 668, f"9580 0 {nummer}-{q}", 46, breite=(605 - 118) * k); T(628, 668, "D-DB", 46, breite=120 * k); B.linie([(X(629), Y(674)), (X(650), Y(674))], WEISS, 4.5 * k)
    for i, s in enumerate(heimat): T(771, 630 + 33.5 * i, s, 18)
    B.flaeche([(X(u), Y(v)) for u, v in ((1129, 643), (1163, 616), (1198, 643), (1163, 670))], GELB); B.flaeche([(X(u), Y(v)) for u, v in ((1137, 643), (1163, 623), (1190, 643), (1163, 663))], (90, 96, 98)); T(1163, 653, "R", 21, farbe=GELB, datei=DIN_FETT, anker="m"); T(1210, 656, "KE-R-A-Mg-H", 25, breite=153 * k)
    B.kreis(X(1401), Y(640), 27 * k, None, GELB, 4.5 * k); T(1401, 655, "D", 30, farbe=GELB, datei=DIN_FETT, anker="m"); B.rechteck(X(1438), Y(613), X(1494), Y(668), None, rand=GELB, b=4.5 * k)          # gefederter Triebwagen / Motorzeichen
    B.rechteck(X(1452), Y(636), X(1480), Y(655), None, r=8 * k, rand=GELB, b=4 * k); B.linie([(X(1466), Y(636)), (X(1466), Y(624))], GELB, 4 * k); B.linie([(X(1455), Y(626)), (X(1477), Y(626))], GELB, 4 * k)
    B.rechteck(X(123), Y(697), X(587) if wc else X(511), Y(769), None, rand=WEISS, b=3 * k)
    for u in (221, 335) + ((510,) if wc else ()): B.linie([(X(u), Y(697)), (X(u), Y(769))], WEISS, 2.5 * k)
    B.linie([(X(221), Y(733)), (X(335), Y(733))], WEISS, 2 * k); B.linie([(X(296), Y(697)), (X(296), Y(769))], WEISS, 2 * k); B.linie([(X(257), Y(697)), (X(257), Y(733))], WEISS, 2 * k)
    T(143, 757, "UIC", 46, breite=64 * k); T(239, 726, "D", 20, anker="m"); T(316, 723, "CH*", 15, anker="m", breite=30 * k)
    for i, s in enumerate(("*Gemäß besond. Vereinbarung", "By special agreement", "Par accord spécial", "A seguito accordo speciale")): T(357 if i == 0 else 365, 717 + 13.2 * i, s, 9, breite=((135, 97, 84, 121)[i]) * k)
    if wc: T(547, 743, "(WC)", 20, anker="m", breite=46 * k)
    B.kreis(X(652), Y(731), 29 * k, None, WEISS, 3 * k); B.flaeche([(X(u), Y(v)) for u, v in ((643, 726), (650, 726), (662, 717), (662, 745), (650, 736), (643, 736))], WEISS); T(719 if wc else 694, 752, gattung, 48, breite=(76 if wc else 101) * k)
    for v, s1, w1, s2, w2, rot in ((724, "R+H+Mg", "114", "R+H", "93", True), (757, "R+Mg", "102", "R", "81", False)):
        T(1092, v, s1, 24, breite=(96 if rot else 63) * k); B.rechteck(X(1204), Y(v - 29), X(1265), Y(v + 1), WEISS); T(1262, v - 3, w1, 23, farbe=(196, 20, 24), datei=DIN_FETT, anker="r"); T(1270, v, "t", 22); T(1288, v, s2, 24)
        if rot: B.rechteck(X(1402), Y(v - 30), X(1463), Y(v - 1), WEISS); T(1460, v - 5, w2, 23, farbe=(196, 20, 24), datei=DIN_FETT, anker="r")
        else: T(1460, v, w2, 24, anker="r")
        T(1468, v, "t", 22)
    return B


def g1():
    """Umgrenzungsprofil G1 im weißen Rahmen (Foto Burgkunstadt, 612 480)."""
    B = Blatt(0.345, 0.195, 1200); b = 0.0050; B.rechteck(0.002, 0.002, 0.343, 0.193, None, rand=WEISS, b=b); B.linie([(0.029, 0.118), (0.030, 0.054), (0.062, 0.030), (0.190, 0.030), (0.221, 0.054), (0.222, 0.118)], WEISS, b)
    B.linie([(0.029, 0.124), (0.036, 0.144), (0.066, 0.165), (0.184, 0.165), (0.214, 0.144), (0.222, 0.124)], WEISS, b); B.text(0.1255, 0.121, "G1", 0.0465, WEISS, DIN, breite=0.078, anker="m"); return B


def leitung(name):
    """Schild unter den Öffnungen der Kopfschürze: weißes Feld und Kürzel der Luftleitung."""
    B = Blatt(0.140, 0.050, 1200); B.rechteck(0.002, 0.003, 0.053, 0.047, (226, 228, 226)); B.text(0.060, 0.046, name, 0.042, (226, 228, 226), DIN, breite=0.074); return B


def text_schild(zeilen, h, farbe, pitch=1.75, datei=DIN, ppm=1100, sperr=0.0):
    c = kapital(datei)[0]; w = max(font(datei, 1000).getlength(z) / 1000 * h / c for z in zeilen) + 2 * h * 0.12 + sperr * max(len(z) for z in zeilen); B = Blatt(w, h * (1.42 + pitch * (len(zeilen) - 1)), ppm)
    for i, z in enumerate(zeilen): B.text(h * 0.12, h * (1.12 + pitch * i), z, h, farbe, datei, sperr=sperr)
    return B


def hebemarke():
    """Anhebepunkt: Balken über Dreieck (Foto Drehgestell VT 612)."""
    B = Blatt(0.086, 0.044, 1000); B.linie([(0.002, 0.004), (0.084, 0.004)], SCHWARZ, 0.0065); B.flaeche([(0.043, 0.011), (0.027, 0.043), (0.059, 0.043)], SCHWARZ); return B


def achsstand():
    B = Blatt(0.30, 0.036, 1200); y = 0.018
    for x0, x1, s in ((0.004, 0.050, 1), (0.296, 0.250, -1)): B.linie([(x0, y), (x1 - s * 0.010, y)], WEISS, 0.0035); B.flaeche([(x1, y), (x1 - s * 0.018, y - 0.008), (x1 - s * 0.018, y + 0.008)], WEISS)
    B.text(0.150, 0.0305, "2,45 m", 0.025, WEISS, DIN, anker="m"); return B


# ======================================================================= Betankung (Foto Detail 612 122)
def grenzwertgeber():
    B = Blatt(0.116, 0.057, 1400, (248, 214, 0)); B.text(0.009, 0.0245, "Anschluß", 0.0125, (104, 100, 70), DIN); B.text(0.009, 0.0450, "Grenzwertgeber", 0.0125, (104, 100, 70), DIN, breite=0.098); return B


def diesel():
    B = Blatt(0.375, 0.031, 1300, (34, 38, 42)); B.text(0.004, 0.0238, "Dieselkraftstoff oder Heizöl A III", 0.0185, WEISS, DIN, breite=0.367); return B


def _flamme(B, x, y, g, farbe):
    B.flaeche([(x + g * u, y + g * v) for u, v in ((-.02, -.50), (.10, -.28), (.20, -.36), (.22, -.12), (.34, -.18), (.30, .16), (.16, .34), (-.16, .34), (-.30, .16), (-.34, -.14), (-.22, -.06), (-.16, -.30), (-.08, -.18))], farbe)


def feuer():
    B = Blatt(0.056, 0.050, 1500); B.flaeche([(0.028, 0.0005), (0.0005, 0.0495), (0.0555, 0.0495)], SCHWARZ); B.flaeche([(0.028, 0.0055), (0.0048, 0.0470), (0.0512, 0.0470)], GELB); _flamme(B, 0.028, 0.034, 0.028, SCHWARZ); return B


def kein_feuer():
    B = Blatt(0.056, 0.056, 1500); c = 0.028; B.kreis(c, c, 0.0275, (208, 16, 28)); B.kreis(c, c, 0.0215, WEISS); _flamme(B, c - 0.004, c - 0.003, 0.026, SCHWARZ); B.linie([(c - 0.012, c + 0.010), (c + 0.014, c - 0.004)], SCHWARZ, 0.0030); B.linie([(c - 0.0165, c - 0.0165), (c + 0.0165, c + 0.0165)], (208, 16, 28), 0.0056); return B


def tankuhr(wert):
    """Zifferblatt der Tankanzeige: L, 1/4, 1/2, 3/4, V."""
    B = Blatt(0.062, 0.062, 1500); c = 0.031; B.kreis(c, c, 0.0305, (232, 233, 228))
    for t, s in ((0, "L"), (0.25, "1/4"), (0.5, "1/2"), (0.75, "3/4"), (1, "V")):
        q = math.radians(-135 + 270 * t); u, v = math.sin(q), -math.cos(q); B.linie([(c + 0.0285 * u, c + 0.0285 * v), (c + 0.0235 * u, c + 0.0235 * v)], SCHWARZ, 0.0012); B.text(c + 0.0175 * u, c + 0.0175 * v + 0.0022, s, 0.0045, SCHWARZ, DIN, anker="m")
    q = math.radians(-135 + 270 * wert); u, v = math.sin(q), -math.cos(q); B.flaeche([(c + 0.022 * u, c + 0.022 * v), (c + 0.004 * v, c - 0.004 * u), (c - 0.011 * u, c - 0.011 * v), (c - 0.004 * v, c + 0.004 * u)], SCHWARZ); B.kreis(c, c, 0.0042, SCHWARZ); B.text(c, 0.0525, "G0396/1FM", 0.0028, SCHWARZ, DIN, anker="m"); return B


def typschild():
    B = Blatt(0.115, 0.075, 1100, (62, 64, 66)); B.rechteck(0.001, 0.001, 0.114, 0.074, None, rand=(190, 192, 190), b=0.0016)
    for i, (t, h) in enumerate((("Drehgestell 612", 0.0105), ("Baujahr 1999", 0.0075), ("Achsstand 2450 mm", 0.0075), ("Raddurchmesser 890 mm", 0.0075))): B.text(0.007, 0.019 + 0.0155 * i, t, h, (222, 224, 222), DIN)
    return B


def _beschneiden(A):
    """Atlas unten auf die nächste Zweierpotenz beschneiden und Felder umrechnen."""
    h = 256
    while h < A.y + A.row_h + 8: h *= 2
    if h < A.size: A.img = A.img.crop((0, 0, A.size, h)); f = A.size / h; A.felder = {k: (u0, 1 - (1 - v0) * f, u1, 1 - (1 - v1) * f, a) for k, (u0, v0, u1, v1, a) in A.felder.items()}


def baue_atlas(wagen):
    """Schilderatlas eines Triebzugs. Rückgabe (Atlas, Maße in Metern)."""
    G = (74, 80, 84); S = {"db": db_zeichen(0.211, 1300), "regio_db": regio_db(), "bahnland": bahnland(), "klasse1": klasse("1"), "klasse2": klasse("2"), "wlan": wlan(), "rad": rad(), "g1": g1(), "hbl": leitung("HBL"), "hll": leitung("HLL"), "rolli": rollstuhl(), "tuer_warnung": tuer_warnung(), "tuer_taste": tuer_taste(), "wc": text_schild(["WC"], 0.043, SCHWARZ), "hebemarke": hebemarke(), "achsstand": achsstand(),
                             "grenzwert": grenzwertgeber(), "diesel": diesel(), "feuer": feuer(), "kein_feuer": kein_feuer(), "uhr1": tankuhr(0.56), "uhr2": tankuhr(0.80), "typschild": typschild(), "mehrzweck": text_schild(["Mehrzweckabteil – bitte Plätze freigeben für", "Rollstühle, Kinderwagen und Fahrräder"], 0.0165, WEISS, 1.9)}
    for w in wagen:
        n = w.nummer.replace(" ", ""); B = Blatt(0.375, 0.106, 1300); b = B.text(0.004, 0.0965, "612", 0.0875, WEISS, DIN, breite=0.162); B.text(0.185, 0.0965, n[3:], 0.0875, WEISS, DIN, breite=0.180); S["nr_" + w.name] = B; S["klein_" + w.name] = text_schild([w.nummer], 0.046, G); S["tafel_" + w.name] = anschriftentafel(w.nummer, "Bpd" if w.name == "B" else "ABpd", w.name == "B")
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A)
    A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Schilder innen (Foto „Raucherabteil 612“, übrige nach üblichen Zeichen)
ROT_I, GRUEN_I, BLAU_I = (212, 46, 30), (0, 112, 74), (22, 28, 76)


def _tafel_i(w, h, farbe, rand=None, ppm=1500):
    B = Blatt(w, h, ppm, farbe)
    if rand: B.rechteck(0.0015, 0.0015, w - 0.0015, h - 0.0015, None, rand=rand, b=0.0022)
    return B, (lambda u, v: (w * u, h * v))


def pfeil_rot(g=0.060):
    B, p = _tafel_i(g, g, ROT_I); B.flaeche([p(.50, .12), p(.86, .50), p(.66, .50), p(.66, .86), p(.34, .86), p(.34, .50), p(.14, .50)], WEISS); return B


def loescher_rot(g=0.060):
    B, p = _tafel_i(g, g, ROT_I); W = WEISS; B.rechteck(*p(.30, .38), *p(.58, .90), W, r=g * .07); B.rechteck(*p(.38, .27), *p(.50, .40), W); B.linie([p(.26, .22), p(.62, .30)], W, g * .055); B.linie([p(.30, .33), p(.18, .27)], W, g * .04)
    B.bogen(*p(.52, .52), g * .27, -78, 62, W, g * .055); B.flaeche([p(.60, .72), p(.72, .72), p(.78, .90), p(.56, .90)], W); return B


def klasse_glas(z, g=0.068):
    B, p = _tafel_i(g, g, BLAU_I, WEISS); B.text(g * .5, g * .80, z, g * .60, WEISS, BS.FONT_BOLD, anker="m"); return B


def nichtraucher_glas(g=0.068):
    B, p = _tafel_i(g, g, (20, 22, 40), WEISS); W = WEISS; B.rechteck(*p(.12, .62), *p(.86, .74), W); B.rechteck(*p(.12, .62), *p(.24, .74), (120, 124, 140))
    for u in (.16, .26): B.linie([p(u, .56), p(u - .04, .47), p(u + .03, .38), p(u - .02, .28)], W, g * .030)
    B.linie([p(.12, .88), p(.88, .12)], (214, 30, 36), g * .085); return B


def notausstieg(w=0.120, h=0.056):
    """Notausstieg durch das Fenster: Mensch läuft zum offenen Fenster."""
    B, p = _tafel_i(w, h, GRUEN_I); W = WEISS; a = h / w; q = lambda u, v: p(.60 + u * a, v); B.kreis(*q(.10, .20), h * .085, W); B.linie([q(.06, .34), q(-.06, .60)], W, h * .15); B.linie([q(-.05, .58), q(.16, .70), q(.12, .92)], W, h * .085); B.linie([q(-.06, .60), q(-.18, .78), q(-.42, .82)], W, h * .085)
    B.linie([q(.05, .36), q(.26, .48), q(.38, .38)], W, h * .065); B.linie([q(.02, .36), q(-.22, .40), q(-.28, .56)], W, h * .065); B.rechteck(*p(.84, .12), *p(.955, .88), None, rand=W, b=h * .06); B.flaeche([p(.06, .50), p(.20, .22), p(.20, .40), p(.36, .40), p(.36, .60), p(.20, .60), p(.20, .78)], W); return B


def hammer(g=0.056):
    B, p = _tafel_i(g, g, GRUEN_I); W = WEISS; B.linie([p(.24, .84), p(.62, .34)], W, g * .10); B.flaeche([p(.36, .22), p(.50, .12), p(.90, .42), p(.78, .54), p(.60, .40), p(.50, .36)], W); B.linie([p(.72, .78), p(.86, .66)], W, g * .05); B.linie([p(.78, .90), p(.92, .80)], W, g * .05); return B


def nicht_oeffnen(w=0.090, h=0.056):
    B, p = _tafel_i(w, h, (188, 28, 34))
    for i, s in enumerate(("Notfenster: erst einschlagen,", "wenn der Zug hält.", "Break glass only when", "the train has stopped.")): B.text(0.006, 0.0145 + 0.0112 * i, s, 0.0050, WEISS, DIN)
    return B


def wc_innen(g=0.110):
    B, p = _tafel_i(g, g, BLAU_I, WEISS); W = WEISS; B.text(g * .5, g * .90, "WC", g * .20, W, BS.FONT_BOLD, anker="m")
    for u, rock in ((.30, False), (.70, True)):
        B.kreis(*p(u, .16), g * .062, W)
        if rock: B.flaeche([p(u - .06, .25), p(u + .06, .25), p(u + .15, .50), p(u - .15, .50)], W); B.linie([p(u - .04, .48), p(u - .04, .64)], W, g * .055); B.linie([p(u + .04, .48), p(u + .04, .64)], W, g * .055)
        else: B.rechteck(*p(u - .085, .25), *p(u + .085, .46), W, r=g * .03); B.linie([p(u - .04, .44), p(u - .04, .64)], W, g * .065); B.linie([p(u + .04, .44), p(u + .04, .64)], W, g * .065)
    B.linie([p(.50, .10), p(.50, .64)], W, g * .018); return B


def rad_innen(g=0.150):
    B, p = _tafel_i(g, g, BLAU_I, WEISS, 1100); r = rad(); w = g * .78; B.bild(r.fertig(), g * .11, g * .28, w, w * r.h / r.w); return B


def rolli_innen(g=0.150):
    B, p = _tafel_i(g, g, BLAU_I, WEISS, 1100); W = WEISS; B.kreis(*p(.44, .17), g * .062, W); B.linie([p(.45, .27), p(.47, .52), p(.68, .52), p(.78, .76), p(.86, .73)], W, g * .062); B.linie([p(.46, .38), p(.64, .38)], W, g * .045); B.bogen(*p(.46, .63), g * .215, 25, 238, W, g * .050); return B


def notbremse():
    B, p = _tafel_i(0.170, 0.052, (206, 22, 26)); B.text(0.085, 0.0245, "NOTBREMSE", 0.0150, WEISS, DIN_FETT, anker="m", sperr=0.0012); B.text(0.085, 0.0410, "Missbrauch wird bestraft", 0.0078, WEISS, DIN, anker="m"); return B


def sprechstelle():
    B, p = _tafel_i(0.150, 0.034, (24, 60, 134)); B.text(0.075, 0.0230, "Notsprechstelle", 0.0125, WEISS, DIN_FETT, anker="m"); return B


def tuer_auf():
    B, p = _tafel_i(0.070, 0.034, (24, 26, 28))
    for s in (-1, 1): B.flaeche([p(.5 + s * .10, .5 - .28), p(.5 + s * .34, .5), p(.5 + s * .10, .5 + .28)], WEISS)
    B.linie([p(.5, .16), p(.5, .84)], WEISS, 0.003); return B


def mehrzweck_innen():
    B, p = _tafel_i(0.40, 0.066, (238, 239, 236)); B.text(0.012, 0.0285, "Mehrzweckabteil", 0.0165, (24, 26, 30), DIN_FETT); B.text(0.012, 0.0500, "Bitte Plätze freigeben für Rollstühle, Kinderwagen und Fahrräder", 0.0085, (24, 26, 30), DIN); return B


# Lage der Bahnhöfe im schematischen Netzplan (Meter auf dem Blatt, x rechts, y unten) und Seite der Beschriftung
_NETZ = {"Bamberg": (.070, .330, "l"), "Lichtenfels": (.105, .225, "l"), "Coburg": (.080, .150, "l"), "Burgkunstadt": (.150, .205, "o"), "Kulmbach": (.196, .225, "u"), "Neuenmarkt-Wirsberg": (.236, .205, "r"), "Marktschorgast": (.262, .175, "r"), "Münchberg": (.292, .140, "r"), "Hof Hbf": (.325, .100, "r"), "Bayreuth Hbf": (.216, .300, "l"),
         "Kirchenlaibach": (.262, .345, "r"), "Marktredwitz": (.318, .300, "r"), "Cheb": (.375, .270, "o"), "Pegnitz": (.206, .410, "l"), "Hersbruck": (.170, .465, "l"), "Nürnberg Hbf": (.110, .515, "l")}
_LINIEN = [("RE 30", (226, 0, 26), ["Nürnberg Hbf", "Hersbruck", "Pegnitz", "Bayreuth Hbf", "Neuenmarkt-Wirsberg", "Marktschorgast", "Münchberg", "Hof Hbf"]), ("RE 31", (0, 126, 198), ["Nürnberg Hbf", "Hersbruck", "Pegnitz", "Kirchenlaibach", "Marktredwitz", "Hof Hbf"]), ("RE 32", (0, 148, 72), ["Nürnberg Hbf", "Hersbruck", "Pegnitz", "Bayreuth Hbf", "Neuenmarkt-Wirsberg", "Kulmbach", "Burgkunstadt", "Lichtenfels"]),
           ("RE 33", (240, 142, 0), ["Nürnberg Hbf", "Hersbruck", "Pegnitz", "Kirchenlaibach", "Marktredwitz", "Cheb"]), ("RE 35", (126, 60, 146), ["Bamberg", "Lichtenfels", "Burgkunstadt", "Kulmbach", "Neuenmarkt-Wirsberg", "Marktschorgast", "Münchberg", "Hof Hbf"]), ("RE 38", (120, 88, 48), ["Bamberg", "Lichtenfels", "Burgkunstadt", "Kulmbach", "Neuenmarkt-Wirsberg", "Bayreuth Hbf", "Pegnitz", "Hersbruck", "Nürnberg Hbf"])]


def netzplan():
    """Schematischer Plan der Linien aus der Zielliste (eigene Zeichnung)."""
    B = Blatt(0.42, 0.594, 1150, (246, 247, 246)); S = (28, 30, 34); B.rechteck(0, 0, 0.42, 0.058, (226, 0, 26)); B.text(0.020, 0.039, "Unterwegs in Oberfranken", 0.0190, WEISS, SANS)
    for i, (n, f, h) in enumerate(_LINIEN):
        o = (i - 2.5) * 0.0036; B.linie([(_NETZ[q][0] + o * .7, _NETZ[q][1] + o * .7) for q in h], f, 0.0030); B.rechteck(0.262, 0.408 + i * 0.0225, 0.292, 0.424 + i * 0.0225, f, r=0.003); B.text(0.277, 0.4197 + i * 0.0225, n, 0.0070, WEISS, DIN_FETT, anker="m"); B.text(0.298, 0.4197 + i * 0.0225, h[0].replace(" Hbf", "") + " – " + h[-1].replace(" Hbf", ""), 0.0070, S, DIN)
    B.linie([_NETZ["Lichtenfels"][:2], _NETZ["Coburg"][:2]], (150, 154, 158), 0.0024)
    for n, (x, y, k) in _NETZ.items():
        B.kreis(x, y, 0.0088, WEISS, S, 0.0020); d = {"l": (-0.013, 0.003, "r"), "r": (0.013, 0.003, "l"), "o": (0, -0.014, "m"), "u": (0, 0.022, "m")}[k]; B.text(x + d[0], y + d[1], n, 0.0078, S, DIN_FETT, anker=d[2])
    B.linie([(0.020, 0.560), (0.400, 0.560)], (150, 154, 158), 0.0008); B.text(0.020, 0.578, "Schematische Darstellung, nicht alle Halte", 0.0062, (90, 94, 98), DIN); L = db_zeichen(0.022, 1150); B.bild(L.im, 0.400 - L.w, 0.5655, L.w, 0.022); return B


def plakat():
    """Hinweisplakat im Rahmen."""
    B = Blatt(0.42, 0.594, 900, (226, 0, 26)); W = WEISS; B.text(0.034, 0.100, "Schön, dass", 0.034, W, SANS); B.text(0.034, 0.156, "Sie da sind.", 0.034, W, SANS); B.text(0.034, 0.212, "Bitte halten Sie Ihre", 0.0150, W, SANS); B.text(0.034, 0.238, "Fahrkarte bereit.", 0.0150, W, SANS); B.rechteck(0, 0.300, 0.42, 0.594, (240, 241, 239))
    x0, y0, k = 0.040, 0.400, 0.34 / 20; R, G = (206, 14, 16), (70, 76, 80); B.flaeche([(x0, y0 + 0.078), (x0, y0 + 0.012), (x0 + 0.026, y0), (x0 + 0.314, y0), (x0 + 0.340, y0 + 0.012), (x0 + 0.340, y0 + 0.078)], R); B.rechteck(x0, y0 + 0.070, x0 + 0.340, y0 + 0.080, (206, 210, 208)); B.rechteck(x0 + 0.010, y0 + 0.080, x0 + 0.330, y0 + 0.092, G)
    for i in range(14): B.rechteck(x0 + 0.036 + i * 0.0194, y0 + 0.022, x0 + 0.050 + i * 0.0194, y0 + 0.046, (40, 46, 52), r=0.0015)
    for q in (0.045, 0.075, 0.265, 0.295): B.kreis(x0 + q, y0 + 0.096, 0.0085, (44, 46, 48))
    L = db_zeichen(0.036, 900); B.bild(L.im, 0.386 - L.w, 0.538, L.w, 0.036); B.text(0.034, 0.566, "Regio Bayern", 0.0150, (40, 44, 48), SANS); return B


def baue_innenatlas():
    """Zeichen und Aushänge im Fahrgastraum. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(pfeil=pfeil_rot(), loescher=loescher_rot(), glas1=klasse_glas("1"), glas2=klasse_glas("2"), glas_nr=nichtraucher_glas(), notausstieg=notausstieg(), hammer=hammer(), nicht_oeffnen=nicht_oeffnen(), wc=wc_innen(), rad=rad_innen(), rolli=rolli_innen(), notbremse=notbremse(), sprechstelle=sprechstelle(), tuer_auf=tuer_auf(), mehrzweck=mehrzweck_innen(), netzplan=netzplan(), plakat=plakat(), tuer_warnung=tuer_warnung(0.090))
    A = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugziel (Punktmatrix 160 x 19)
SPALTEN, ZEILEN, PUNKT = 160, 19, 5
_PS = {}


def _punkte(text, art="normal"):
    if not _PS:
        with open(os.path.join(HIER, "punktschrift.json"), encoding="utf-8") as f: _PS.update({a: {k: np.array([[c == "#" for c in z] for z in v.split("|")]) for k, v in t.items()} for a, t in json.load(f).items()})
    T = _PS[art]; n = np.zeros((ZEILEN, 1), bool); out = []
    for c in text: out += [T.get(c, T["-"]), n]
    return np.concatenate(out[:-1], 1) if out else np.zeros((ZEILEN, 0), bool)


def zielzeile(linie, text):
    """Eine Anzeigezeile als Punktfeld: Linie links, Ziel rechts daneben, Block mittig; lange Texte in Schmalschrift."""
    M = np.zeros((ZEILEN, SPALTEN), bool)
    if not text: return M
    for art in ("normal", "schmal"):
        a = _punkte(linie.replace(" ", ""), art) if linie else np.zeros((ZEILEN, 0), bool); b = _punkte(text, art); frei = SPALTEN - 4 - a.shape[1] - b.shape[1]
        if frei >= (8 if linie else 0): break
    else: b = b[:, :SPALTEN - 12 - a.shape[1]]; frei = 8
    lk = min(18, frei) if linie else 0; x = (SPALTEN - a.shape[1] - lk - b.shape[1]) // 2; M[:, x:x + a.shape[1]] = a; x += a.shape[1] + lk; M[:, x:x + b.shape[1]] = b; return M


def matrixbild(M, p=PUNKT, an=(250, 252, 255), aus=(20, 21, 24), grund=(7, 7, 8)):
    """Punktfeld als Bild: runde weiße Leuchtdioden auf Schwarz, dunkle Punkte gerade noch sichtbar."""
    q = 8; a = (np.arange(p * q) + 0.5) / q - p / 2; K = (np.hypot(a[:, None], a[None]) < 0.46 * p).astype(float).reshape(p, q, p, q).mean((1, 3)); h, w = M.shape
    F = np.kron(M, np.ones((p, p)))[..., None]; K = np.tile(K, (h, w))[..., None]; an, aus, grund = (np.array(c, float) for c in (an, aus, grund))
    return Image.fromarray(np.clip(np.where(F > 0, an * np.maximum(K, 0.22), aus * K + grund * (1 - K)), 0, 255).astype(np.uint8), "RGB")


def zugziel_bild(ziele):
    """Zugzieltextur für Front und Seite in weißer LED-Schrift: Zeile 2j Ziel, Zeile 2j+1 „über …“."""
    return matrixbild(np.concatenate([zielzeile(l, t) for l0, z, u, _ in ziele for l, t in ((l0, z), ("", "über " + u) if u else (l0, z))]))


# ======================================================================= Bildschirme innen (Foto Kempten)
TFT = (640, 360)


def fahrgastinfo(ziele, spalten=4):
    """Bildschirmseiten je Ziel als Raster: Datum und Uhr, Zug und Ziel, nächster Halt mit Plan- und Istzeit."""
    w, h = TFT; I = BS.INTER; f = lambda n, g: font(I + n + ".otf", g); zeilen = (len(ziele) + spalten - 1) // spalten; A = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9)); GE, W, R, G = (255, 204, 0), (245, 246, 248), (236, 60, 50), (178, 184, 192)
    for k, (linie, ziel, ueber, halte) in enumerate(ziele):
        if not ziel: continue
        im = Image.new("RGB", (w, h), (17, 20, 26)); d = ImageDraw.Draw(im); d.text((w - 24, 8), "14:32", font=f("SemiBold", 26), fill=W, anchor="ra"); d.text((w - 118, 10), "Mi 23.12.2026", font=f("Regular", 22), fill=G, anchor="ra")
        d.ellipse((22, 42, 66, 86), fill=GE); d.rounded_rectangle((35, 51, 53, 73), 4, fill=(17, 20, 26)); d.rectangle((38, 55, 50, 63), fill=GE); d.line((36, 79, 40, 73), fill=(17, 20, 26), width=3); d.line((52, 79, 48, 73), fill=(17, 20, 26), width=3)
        x = 80
        if linie: d.text((x, 64), linie, font=f("SemiBold", 30), fill=W, anchor="lm"); x += d.textlength(linie, font=f("SemiBold", 30)) + 14; d.polygon([(x, 54), (x + 14, 64), (x, 74)], fill=GE); x += 26
        t = BS._passend(d, ziel, I + "SemiBold.otf", 30, w - x - 20); d.text((x, 64), ziel, font=t, fill=W, anchor="lm"); d.rectangle((22, 95, w - 22, 98), fill=GE)
        if halte:
            d.text((22, 106), "Nächste Station / Next stop", font=f("Regular", 20), fill=G); d.text((w - 22, 106), "Geplant / Scheduled", font=f("Regular", 20), fill=G, anchor="ra"); z0 = 14 * 60 + 36
            zeit = lambda m: f"{(z0 + m) // 60 % 24}:{(z0 + m) % 60:02d}"; t = BS._passend(d, halte[0][0], I + "Bold.otf", 40, w - 170); d.text((22, 154), halte[0][0], font=t, fill=W, anchor="lm"); d.text((w - 22, 154), zeit(halte[0][1]), font=f("Bold", 38), fill=W, anchor="rm")
            folge = halte[1:]; folge = folge if len(folge) <= 4 else folge[:3] + [folge[-1]]; n = len(folge); y0 = 192
            if n: d.line((36, y0 + 6, 36, y0 + (n - 1) * 34 + 6), fill=R, width=5); d.polygon([(28, y0 + (n - 1) * 34 + 2), (44, y0 + (n - 1) * 34 + 2), (36, y0 + (n - 1) * 34 + 14)], fill=R)
            for i, (nm, m) in enumerate(folge):
                y = y0 + i * 34 + 6; end = i == n - 1
                if not end: d.ellipse((29, y - 7, 43, y + 7), fill=(17, 20, 26), outline=W, width=3)
                d.text((62, y), nm, font=f("Bold" if end else "Medium", 24), fill=W, anchor="lm"); d.text((w - 22, y), zeit(m), font=f("Medium", 24), fill=W if end else G, anchor="rm")
        else: d.text((w / 2, 210), ziel, font=f("Bold", 46), fill=W, anchor="mm")
        d.rectangle((22, h - 24, w - 22, h - 21), fill=GE); A.paste(im, ((k % spalten) * w, (k // spalten) * h))
    return A, spalten, zeilen


def innenanzeige(ziele):
    """Zweizeilige weiße LED-Anzeige über den Glastüren: Seite 2j „Linie Ziel / über …“, Seite 2j+1 „Nächster Halt: / Name“."""
    S = []
    for l, z, u, h in ziele: S += [zielzeile(l, z), zielzeile("", "über " + u if u else ""), zielzeile("", "Nächster Halt:" if h else z), zielzeile("", h[0][0] if h else "")]
    return matrixbild(np.concatenate(S), 3)
