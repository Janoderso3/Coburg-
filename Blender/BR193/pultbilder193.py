"""Bilder für den Führerstand der BR 193: beschriftete Pulttafeln (eine gemeinsame Textur) und die Inhalte der vier Bildschirme.
Alles eigene Zeichnungen; die Aufteilung folgt dem Führerstandsfoto im Einsatzmerkblatt 193/X4E (11/2013)."""
import math
import numpy as np
from PIL import Image, ImageDraw

import flaechen193          # noqa: F401  setzt die Suchpfade
from fuehrerstand612 import _f

WEISS, GRAU, DUNKEL = (228, 230, 230), (150, 154, 156), (29, 30, 32)
RAHMEN = (103, 108, 117)                               # Bildschirmrahmen
GERAET, SCHIRM = (0.285, 0.222), (0.207, 0.155)        # Rahmen und sichtbares Bild der Bildschirme


class Blatt:
    """Eine Textur mit mehreren Feldern; jedes Feld hat eigene Koordinaten in Metern (a nach rechts, b nach oben)."""

    def __init__(self, w=2048, h=2048): self.W, self.H = w, h; self.im = Image.new("RGB", (w, h), DUNKEL); self.d = ImageDraw.Draw(self.im); self.F = {}; self.n = None

    def feld(self, n, ort, g, ppm, grund=DUNKEL): self.F[n] = (ort, g, ppm); self.n = n; self.d.rectangle((*ort, ort[0] + (g[2] - g[0]) * ppm, ort[1] + (g[3] - g[1]) * ppm), fill=grund)

    def px(self, a, b): (ox, oy), g, k = self.F[self.n]; return ox + (a - g[0]) * k, oy + (g[3] - b) * k

    def uv(self, n, q): (ox, oy), g, k = self.F[n]; q = np.asarray(q, float); return np.stack([(ox + (q[:, 0] - g[0]) * k) / self.W, 1 - (oy + (g[3] - q[:, 1]) * k) / self.H], 1)

    def kasten(self, a, b, w, h, farbe, rand=None, r=3, breite=2): p, q = self.px(a - w / 2, b + h / 2), self.px(a + w / 2, b - h / 2); self.d.rounded_rectangle((*p, *q), r, fill=farbe, outline=rand, width=breite)

    def text(self, a, b, t, px, farbe=WEISS, fett=False, anker="mm"): self.d.text(self.px(a, b), t, font=_f(px, fett), fill=farbe, anchor=anker)

    def linie(self, a0, b0, a1, b1, farbe=WEISS, breite=2): self.d.line((*self.px(a0, b0), *self.px(a1, b1)), fill=farbe, width=breite)

    def tasten(self, a0, b0, da, db, zeilen, w, h, farbe=(34, 36, 40), px=15, rand=(206, 209, 211)):
        for j, z in enumerate(zeilen):
            for i, t in enumerate(z):
                if t is not None: self.kasten(a0 + i * da, b0 - j * db, w, h, farbe, rand, 3, 2); self.text(a0 + i * da, b0 - j * db, t, px, rand, True)


def tafeln():
    """Pultplatte, drei Tafeln, Bildschirmrahmen, Funkgerät, Schalttafel im Schrank und Schilder."""
    B = Blatt(); kl = 13
    # ---- Pultplatte: a = -y, b = x - 7,50
    B.feld("platte", (4, 4), (-0.24, 0.02, 1.28, 0.62), 1330)
    for a, b, t in ((0.015, 0.150, "Lok"), (0.050, 0.185, "Zug"), (0.102, 0.209, "Spitzenlicht"), (0.055, 0.289, "Sanden"), (0.106, 0.320, "Heizung"), (0.143, 0.350, "Lüfter"), (-0.110, 0.045, "Notbremse"), (0.500, 0.561, "Hauptschalter aus"), (0.547, 0.511, "Quittieren"), (0.630, 0.509, "Stromabn."), (0.675, 0.500, "Hauptsch."), (0.730, 0.509, "Zugsammels."), (0.780, 0.500, "Bremse"), (0.590, 0.432, "Makrofon"), (0.820, 0.396, "Wischer"), (1.055, 0.261, "PZB Wachsam"), (1.125, 0.300, "PZB Frei"), (1.120, 0.395, "PZB Befehl"), (1.055, 0.405, "Sifa"), (1.110, 0.176, "Zusatzbremse"), (1.170, 0.166, "Licht")): B.text(a, b, t, kl, GRAU)
    for a, li in ((0.290, 1), (0.430, 1), (0.915, -1)):          # Skalen neben den Hebeln
        s = a + li * 0.050; B.linie(s, 0.285, s, 0.415, WEISS, 2)
        for i in range(9): q = 0.285 + i * 0.01625; B.linie(s, q, s + li * (0.012 if i % 4 == 0 else 0.007), q, WEISS, 2)
    for b, t in ((0.407, "V"), (0.350, "0"), (0.293, "R")): B.text(0.290 + 0.074, b, t, 18, WEISS, True)
    for b, t in ((0.407, "+"), (0.350, "0"), (0.293, "E")): B.text(0.430 + 0.074, b, t, 18, WEISS, True)
    for b, t in ((0.407, "Fahren"), (0.350, "1"), (0.293, "Schnellbr.")): B.text(0.915 - 0.070, b, t, 14, WEISS, False, "rm")
    # ---- Tafeln: a entlang der Fußlinie, b schräg nach oben
    k = 1600; B.feld("links", (4, 812), (-0.02, 0.0, 0.80, 0.285), k); B.feld("mitte", (4, 1276), (-0.35, 0.0, 0.35, 0.285), k); B.feld("rechts", (1330, 812), (-0.03, 0.0, 0.425, 0.285), k)
    B.n = "links"; B.linie(0.402, 0.012, 0.402, 0.272, (12, 12, 13), 3); B.linie(0.122, 0.150, 0.402, 0.150, (12, 12, 13), 3); B.linie(0.122, 0.012, 0.122, 0.272, (12, 12, 13), 3)
    B.kasten(0.262, 0.083, 0.256, 0.122, (26, 27, 29), (70, 73, 77), 8, 3); B.kasten(0.252, 0.092, 0.152, 0.082, (12, 13, 14), None, 2)
    B.tasten(0.1465, 0.112, 0.0165, 0.0158, (("1", "F1"), ("2", "F2"), ("3", "F3"), ("4", "F4"), ("5", "F5")), 0.0138, 0.0125, px=13); B.tasten(0.181, 0.034, 0.0168, 0.016, (("1", "2", "3", "4", "5", "6", "7", "8", "9", "0"),), 0.0145, 0.0135, px=15); B.tasten(0.3440, 0.124, 0.0, 0.0165, (("▲",), ("▼",), ("C",), ("OK",), ("i",), ("P",)), 0.0175, 0.0135, px=13)
    B.text(0.262, 0.136, "Zugfunk  GSM-R", 14, GRAU); B.text(0.262, 0.232, "Not-Aus", 15, WEISS); B.text(0.262, 0.182, "Funkstörung", 13, GRAU); B.kasten(0.372, 0.214, 0.040, 0.086, (44, 43, 34), (16, 16, 17), 2, 2); B.kasten(0.372, 0.161, 0.040, 0.014, (90, 138, 178), None, 2); B.kasten(0.372, 0.161, 0.026, 0.008, (222, 226, 228), None, 1)
    B.n = "rechts"; B.text(0.350, 0.086, "Lampen", 13, GRAU)
    # ---- Bildschirmrahmen mit Tastenrand
    b, h = GERAET; k = 1800; B.feld("geraet", (1140, 1276), (-b / 2, -h / 2, b / 2, h / 2), k, RAHMEN); L = (214, 217, 219); dk = (88, 93, 102)
    for y, z in ((h / 2 - 0.016, ("S", "V>0", "V=0", "UD", "☼", "◐", "St", "i", "C", "E")), (-h / 2 + 0.016, ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0"))): B.tasten(-0.0945, y, 0.0210, 0, (z,), 0.0170, 0.0165, dk, 15, L)
    for x, z in ((-b / 2 + 0.018, ("F1", "F2", "F3", "F4", "F5", "F6", "F7")), (b / 2 - 0.018, ("▲", "▶", "▼", "◀", "OK", "↔", "?"))): B.tasten(x, 0.063, 0, 0.0210, tuple((t,) for t in z), 0.0170, 0.0165, dk, 14, L)
    B.kasten(0, 0, SCHIRM[0] + 0.006, SCHIRM[1] + 0.006, (16, 17, 18), None, 4)
    # ---- Schalttafel im Schrank hinter dem Führer (Werkfoto) und Schilder
    B.feld("schrank", (4, 1740), (-0.21, -0.23, 0.21, 0.23), 660, (24, 25, 27))
    for a, bb, t in ((-0.140, 0.055, "Batterie"), (-0.048, 0.055, "Not-Aus"), (0.044, 0.055, "Bereit"), (0.136, 0.055, "Prüfen"), (0.136, 0.152, "Störung")): B.text(a, bb - 0.062, t, 15, WEISS)
    for a, w in ((-0.185, "0"), (-0.095, "1")): B.text(a, 0.080, w, 15, WEISS, True)
    B.feld("aushang", (300, 1740), (0, 0, 0.21, 0.297), 1000, (238, 238, 232)); B.kasten(0.105, 0.276, 0.180, 0.020, (196, 40, 36), None, 1); B.text(0.105, 0.276, "Hinweise zur Bedienung", 13, WEISS, True)
    for i in range(24): B.linie(0.018, 0.255 - i * 0.0098, 0.018 + (0.172 if i % 5 else 0.095), 0.255 - i * 0.0098, (120, 124, 126), 2)
    B.feld("loescher", (520, 1740), (-0.05, -0.05, 0.05, 0.05), 1400, (200, 24, 22)); B.kasten(0, 0, 0.094, 0.094, (200, 24, 22), WEISS, 2, 3); B.kasten(0.006, -0.010, 0.026, 0.056, WEISS, None, 8); B.kasten(0.006, 0.024, 0.010, 0.012, WEISS, None, 1); B.linie(-0.006, 0.030, 0.022, 0.034, WEISS, 5); B.d.arc((*B.px(-0.026, 0.032), *B.px(0.004, -0.010)), 180, 300, fill=WEISS, width=5)
    B.feld("maschinenraum", (680, 1740), (-0.12, -0.04, 0.12, 0.04), 1200, (240, 196, 20)); B.kasten(0, 0, 0.234, 0.074, (240, 196, 20), (20, 20, 20), 4, 3); B.text(0.022, 0.015, "Maschinenraum", 24, (20, 20, 20), True); B.text(0.022, -0.014, "Nur mit gesenktem Stromabnehmer öffnen", 9, (20, 20, 20)); p = [B.px(-0.098, 0.022), B.px(-0.122 + 0.006, -0.018), B.px(-0.080, -0.018)]; B.d.polygon(p, outline=(20, 20, 20), width=3); q = [B.px(x, y) for x, y in ((-0.096, 0.012), (-0.103, -0.003), (-0.098, -0.003), (-0.101, -0.015), (-0.092, 0.001), (-0.097, 0.001))]; B.d.polygon(q, fill=(20, 20, 20))
    return B


# ======================================================================= Bildschirme
def fahrbild(vmax=200, w=640, h=480):
    """Fahrbildschirm (Führerbremse, Zugkraft, Zugbeeinflussung): links Tachometer, rechts Ringanzeige für Zug- und Bremskraft, darunter blaues Meldefeld."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (7, 8, 11)); d = ImageDraw.Draw(im); W, G = (236, 238, 240), (150, 156, 162); P = lambda c, m, r, a: (c + r * math.cos(a), m - r * math.sin(a))
    c, m, r = 176 * k, 190 * k, 150 * k; a = lambda v: math.radians(228 - 276 * v / vmax)
    for v in range(0, vmax + 1, 5): g = v % 20 == 0; d.line([P(c, m, r * (0.86 if g else 0.92), a(v)), P(c, m, r * 0.99, a(v))], fill=W, width=7 if g else 3)
    for v in range(0, vmax + 1, 20): d.text(P(c, m, r * 0.70, a(v)), str(v), font=_f(34), fill=W, anchor="mm")
    v = 100; d.arc((c - r * 1.06, m - r * 1.06, c + r * 1.06, m + r * 1.06), -math.degrees(a(0)), -math.degrees(a(v)), fill=(196, 200, 60), width=10); v = 0; n = (math.sin(a(v)), math.cos(a(v))); q = P(c, m, r * 0.84, a(v)); d.polygon([q, (c + 12 * n[0], m + 12 * n[1]), (c - 12 * n[0], m - 12 * n[1])], fill=W); d.ellipse((c - 58, m - 58, c + 58, m + 58), fill=W); d.text((c, m), "0", font=_f(62), fill=(8, 10, 12), anchor="mm"); d.text((c, m + r * 0.80), "km/h", font=_f(30, False), fill=G, anchor="mm")
    c, m, r = 476 * k, 140 * k, 112 * k; d.arc((c - r, m - r, c + r, m + r), 130, 410, fill=(120, 126, 134), width=30); d.arc((c - r, m - r, c + r, m + r), 218, 270, fill=(226, 206, 60), width=30)
    for i in range(0, 25): t = math.radians(230 - 280 * i / 24); g = i % 4 == 0; d.line([P(c, m, r * 0.82, t), P(c, m, r * (0.70 if g else 0.76), t)], fill=W, width=5 if g else 3)
    for i, t in enumerate(("300", "200", "100", "0", "100", "200", "300")): d.text(P(c, m, r * 0.54, math.radians(230 - 280 * i / 6)), t, font=_f(23), fill=W, anchor="mm")
    d.text((c, m + r * 0.06), "kN", font=_f(30, False), fill=G, anchor="mm"); d.text((c, m + r * 0.86), "Bremse    Zug", font=_f(24, False), fill=G, anchor="mm")
    d.rectangle((360 * k, 278 * k, 560 * k, 342 * k), fill=(52, 60, 196)); [d.text((372 * k, y * k), t, font=_f(30), fill=W, anchor="lm") for y, t in ((296, "PZB  aktiv   O 85"), (324, "Zugart  G   Mbr 90 %"))]
    for i, (t, an) in enumerate((("85", 1), ("70", 0), ("55", 0), ("1000 Hz", 0), ("500 Hz", 0), ("Befehl", 0), ("Sifa", 0), ("ETCS 0", 1))): x0 = (6 + i * 79) * k; d.rectangle((x0, 366 * k, x0 + 75 * k, 404 * k), fill=(40, 96, 216) if an else (20, 22, 27), outline=(84, 90, 98), width=3); d.text((x0 + 37 * k, 385 * k), t, font=_f(27 if len(t) < 5 else 23), fill=W if an else (96, 102, 110), anchor="mm")
    for i, (t, f) in enumerate((("15 kV", (62, 168, 84)), ("HS", (62, 168, 84)), ("SA 2", (62, 168, 84)), ("HL 5,0", (32, 36, 42)), ("C 0,0", (32, 36, 42)), ("HB 9,6", (32, 36, 42)), ("Tür", (32, 36, 42)), ("FspBr", (206, 44, 40)))): x0 = (6 + i * 79) * k; d.rectangle((x0, 412 * k, x0 + 75 * k, 446 * k), fill=f, outline=(84, 90, 98), width=3); d.text((x0 + 37 * k, 429 * k), t, font=_f(25), fill=W, anchor="mm")
    d.text((8 * k, 464 * k), "25.12.   14:32:08", font=_f(26, False), fill=G, anchor="lm")
    for i in range(7): x0, y0 = 586 * k, (10 + i * 48) * k; d.rectangle((x0, y0, x0 + 48 * k, y0 + 42 * k), outline=(84, 90, 98), width=3); d.text((x0 + 24 * k, y0 + 21 * k), ("▲", "▼", "E", "P", "C", "↔", "i")[i], font=_f(28), fill=G, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def technikbild(name, w=640, h=480):
    """Leittechnikbild: hellgrauer Grund, Zustand der Lok, roter Meldebalken und Säulen für Spannung, Strom und Zugkraft."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (190, 194, 198)); d = ImageDraw.Draw(im); S, G = (22, 24, 28), (96, 100, 106); d.rectangle((0, 0, w * k, 40 * k), fill=(64, 72, 84)); d.text((14 * k, 20 * k), f"Lok  {name}", font=_f(38), fill=(240, 242, 244), anchor="lm"); d.text(((w - 14) * k, 20 * k), "14:32:08", font=_f(36), fill=(240, 242, 244), anchor="rm")
    p = [(28, 108), (40, 78), (66, 66), (334, 66), (360, 78), (372, 108), (366, 134), (34, 134)]; d.polygon([(x * k, y * k) for x, y in p], fill=(224, 226, 228), outline=S, width=4); [d.ellipse(((x - 15) * k, 130 * k, (x + 15) * k, 160 * k), fill=(120, 124, 130), outline=S, width=4) for x in (84, 136, 264, 316)]
    for x, auf in ((96, 1), (304, 0)): d.line([(x * k, 66 * k), ((x + 26) * k, (52 if auf else 62) * k), ((x + (-4 if auf else 52)) * k, (44 if auf else 58) * k)], fill=(24, 140, 60) if auf else G, width=7)
    for i, t in enumerate(("SR 1", "SR 2", "Trafo", "HBU", "Klima")): x0 = (56 + i * 58) * k; d.rectangle((x0, 84 * k, x0 + 50 * k, 122 * k), fill=(70, 176, 96), outline=S, width=3); d.text((x0 + 25 * k, 103 * k), t, font=_f(24), fill=(250, 250, 250), anchor="mm")
    for i, (a, t) in enumerate((("Fahrleitung", "15,2 kV  16,7 Hz"), ("Hauptschalter", "Ein"), ("Stromabnehmer", "2"), ("Hauptluftbehälter", "9,6 bar"), ("Hauptluftleitung", "5,0 bar"), ("Batterie", "112 V"), ("Trafoöl", "46 °C"))): y = (186 + i * 27) * k; d.text((18 * k, y), a, font=_f(32, False), fill=S, anchor="lm"); d.text((372 * k, y), t, font=_f(32), fill=S, anchor="rm"); d.line((14 * k, y + 14 * k, 376 * k, y + 14 * k), fill=(166, 170, 174), width=2)
    d.rectangle((10 * k, 378 * k, 380 * k, 410 * k), fill=(196, 34, 34)); d.text((20 * k, 394 * k), "1  Federspeicherbremse angelegt", font=_f(31), fill=(250, 250, 250), anchor="lm")
    for i, (t, f, v, e) in enumerate((("U", (222, 200, 40), 0.76, "kV"), ("I", (44, 60, 206), 0.18, "A"), ("Z", (62, 160, 78), 0.0, "kN"), ("B", (44, 60, 206), 0.46, "kN"))): x0 = (408 + i * 57) * k; d.rectangle((x0, 62 * k, x0 + 36 * k, 372 * k), fill=(214, 216, 218), outline=S, width=3); d.rectangle((x0 + 4, (368 - 300 * v) * k, x0 + 36 * k - 4, 370 * k), fill=f); [d.line((x0 - 6 * k, (370 - 30 * j) * k, x0, (370 - 30 * j) * k), fill=S, width=3) for j in range(11)]; d.text((x0 + 18 * k, 390 * k), t, font=_f(32), fill=S, anchor="mm"); d.text((x0 + 18 * k, 410 * k), e, font=_f(24, False), fill=G, anchor="mm")
    for i, t in enumerate(("Lok", "Antrieb", "Bremse", "Hilfsb.", "Zug", "Störung", "Wartung")): x0 = (6 + i * 90) * k; d.rounded_rectangle((x0, (h - 46) * k, x0 + 86 * k, (h - 8) * k), 8, fill=(214, 217, 220), outline=S, width=3); d.text((x0 + 43 * k, (h - 27) * k), t, font=_f(27), fill=S, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def ebulabild(zug, w=640, h=480, fuss="Tfz 193   Mbr 65   100 km/h   ZF GSM-R"):
    """Elektronischer Buchfahrplan (eigene Darstellung): zug = (Nummer, Laufweg, [(km, Ort, Ankunft, Abfahrt, V)])."""
    im = Image.new("RGB", (w, h), (228, 232, 226)); d = ImageDraw.Draw(im); S, G = (24, 28, 30), (124, 130, 130)
    for x0, x1, t in ((0, 130, zug[0]), (130, 400, "Fahrplan gültig"), (400, 520, "25.12."), (520, w - 1, "14:32:08")): d.rectangle((x0, 0, x1, 34), outline=G, width=2); d.text(((x0 + x1) / 2, 17), t, font=_f(20), fill=S, anchor="mm")
    d.rectangle((0, 34, w - 1, 64), outline=G, width=2); d.text((12, 49), zug[1], font=_f(18), fill=S, anchor="lm"); [d.line((x, 64, x, 418), fill=G, width=2) for x in (92, 176, 446, 540)]
    for i, (km, ort, an, ab, v) in enumerate(zug[2][:8]):
        y = 398 - i * 42; d.text((46, y), v, font=_f(20, False), fill=S, anchor="mm"); d.text((134, y), km, font=_f(18, False), fill=G, anchor="mm"); d.text((190, y), ort, font=_f(19, i == 0), fill=S, anchor="lm"); d.text((493, y), an, font=_f(19, False), fill=S, anchor="mm"); d.text((588, y), ab, font=_f(19, False), fill=S, anchor="mm")
        if i == 0: d.polygon([(100, y - 9), (116, y), (100, y + 9)], fill=(30, 60, 170))
    d.rectangle((0, 418, w - 1, 448), fill=(238, 222, 120)); d.text((12, 433), fuss, font=_f(18), fill=S, anchor="lm")
    for i, t in enumerate(("Zug", "FSD", "La", "Zeit", "GW", "Tag")): d.rectangle((i * w / 6, 448, (i + 1) * w / 6 - 1, h - 1), outline=G, width=2); d.text(((i + .5) * w / 6, 464), t, font=_f(17), fill=S, anchor="mm")
    return im


def funkbild(zug, name, w=480, h=260):
    """Zugfunkgerät (GSM-R): heller Grund mit Zugnummer, Loknummer und Betriebsart."""
    im = Image.new("RGB", (w, h), (196, 214, 220)); d = ImageDraw.Draw(im); S = (18, 30, 40); d.rectangle((0, 0, w, 42), fill=(60, 86, 110)); d.text((14, 21), "GSM-R  DB", font=_f(24), fill=(240, 244, 246), anchor="lm"); d.text((w - 14, 21), "14:32", font=_f(24), fill=(240, 244, 246), anchor="rm")
    for i, (a, t) in enumerate((("Zug", zug), ("Tfz", name), ("Kanal", "GSM-R"), ("Fdl", "bereit"))): y = 72 + i * 36; d.text((16, y), a, font=_f(25, False), fill=S, anchor="lm"); d.text((130, y), t, font=_f(27), fill=S, anchor="lm")
    for i, t in enumerate(("Fdl", "Leitst.", "Notruf", "Menü")): x0 = 6 + i * 118; d.rectangle((x0, h - 44, x0 + 112, h - 8), fill=(206, 40, 36) if t == "Notruf" else (150, 176, 188), outline=S, width=2); d.text((x0 + 56, h - 26), t, font=_f(20), fill=(250, 250, 250) if t == "Notruf" else S, anchor="mm")
    return im


# Zugnummern und Fahrzeiten sind erfunden, die Reihenfolge der Bahnhöfe stimmt; Kilometer gerundet
ZUEGE = {"db": ("GA 41857", "GA 41857   Maschen Rbf – Nürnberg Rbf", [("62,4", "Bamberg", "", "14.36", "100"), ("55,1", "Strullendorf", "", "14.41", "100"), ("51,2", "Hirschaid", "", "14.44", "100"), ("44,6", "Eggolsheim", "", "14.49", "100"), ("38,8", "Forchheim", "", "14.53", "100"), ("30,8", "Baiersdorf", "", "14.58", "100"), ("23,6", "Erlangen", "", "15.03", "90"), ("0,0", "Nürnberg Rbf", "15.21", "", "60")]),
         "mrce": ("DGS 42117", "DGS 42117   Hamburg Hafen – München Riem", [("", "Würzburg Hbf", "", "14.38", "80"), ("", "Rottendorf", "", "14.45", "100"), ("", "Kitzingen", "", "14.55", "100"), ("", "Iphofen", "", "15.02", "100"), ("", "Neustadt (Aisch)", "", "15.14", "100"), ("", "Siegelsdorf", "", "15.26", "100"), ("", "Fürth (Bay)", "", "15.32", "80"), ("", "München Riem", "17.55", "", "60")]),
         "railpool": ("DGS 41857", "DGS 41857   Bremerhaven – Passau", [("31,9", "Lichtenfels", "", "14.35", "90"), ("25,2", "Bad Staffelstein", "", "14.40", "100"), ("19,1", "Ebensfeld", "", "14.45", "100"), ("13,9", "Zapfendorf", "", "14.50", "100"), ("8,2", "Breitengüßbach", "", "14.54", "100"), ("62,4", "Bamberg", "", "15.00", "80"), ("38,8", "Forchheim", "", "15.21", "100"), ("", "Passau", "18.40", "", "60")]),
         "re19": ("RE 4989", "RE 4989   Nürnberg Hbf – Sonneberg (Thür) Hbf", [("0,0", "Nürnberg Hbf", "", "14.37", "80"), ("7,6", "Fürth (Bay) Hbf", "14.43", "14.44", "160"), ("23,6", "Erlangen", "14.51", "14.52", "160"), ("38,8", "Forchheim", "14.59", "15.00", "160"), ("62,4", "Bamberg", "15.12", "15.14", "160"), ("", "Coburg", "15.44", "15.48", "120"), ("", "Neustadt (b Coburg)", "16.02", "16.03", "120"), ("", "Sonneberg (Thür) Hbf", "16.09", "", "60")])}
