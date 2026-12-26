"""Zeichnungen für den Führerstand des ICE T: Bildschirme, beleuchtete Tasten der Geräte, Schilder am Pult und die Schalttafel der Rückwand.

Alles ist selbst gezeichnet. Lage und Größe der Tasten sind aus zwei Fotos des Originalplatzes ausgemessen (README), Bildinhalte, Fahrplan
und Zugnummer sind ausgedacht. Jede Zeichnung benutzt die Koordinaten des Bauteils in Millimetern (a nach rechts, b nach oben)."""
import math
import os
import sys
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in ("BR1440", "BR612", "DesiroHC", "Dosto"):
    _p = os.path.join(os.path.dirname(HIER), _p)
    if _p not in sys.path: sys.path.append(_p)
from pultbilder import Bogen, Stift

W, PLATTE, TIEF = (222, 227, 232), (43, 53, 78), (20, 24, 33)          # Schrift, Gerätefront, Vertiefung
NACHT, BLAU, LINIE = (9, 13, 34), (28, 98, 214), (150, 160, 184)          # Bildschirmgrund, Balken, Linien
GELB, GRUEN, ROT, CYAN, GRAU = (250, 226, 74), (70, 205, 116), (232, 44, 52), (40, 176, 232), (120, 128, 146)
ORANGE = (255, 142, 30)

# Lage der Bildschirme und Tasten (mm) auf den Gerätefronten, aus den Fotos
SCHIRM_Q = (-100.5, -82.0, 110.5, 76.0)          # 10,4-Zoll-Schirm des linken und rechten Geräts
OBEN = [(-88, "O"), (-67, "H"), (-47, "K"), (-27, "S"), (-6.5, "i"), (23, "Störung"), (53.5, "V>0"), (74, "V=0"), (94, "UD")]; OBEN_B = 95.0
UNTEN = [-90, -69, -47, -25.5, -5, 16, 36, 56, 76, 94]; UNTEN_B = -98.5
RECHTS_A, RECHTS_B = 127.0, (56.0, 26.0, -17.0, -45.5)          # C, Pfeile waagerecht, Pfeile senkrecht, E
SCHIRME_H = ((-113.5, 18.0, -8.5, 197.0), (11.5, 18.0, 119.5, 197.0))          # zwei Hochformate in der Mitte
M_UNTEN = [-106, -84, -62, -39.5, -17, 22, 43.5, 65.5, 87, 109]; M_OBEN = [-102, -81, -60, -27, 23, 45, 67, 89, 111]; M_OBEN_B = 214.0; M_RECHTS = [168, 147, 125, 103, 81.5, 60]; M_RECHTS_A = 137.5
FUNK_Q = (-203.0, 135.0, -29.0, 198.0)
TABLET = (228.0, 142.0)


# ======================================================================= Tasten und Fronten (hell = nur die leuchtenden Teile)
def _zeichen(s, a, b, z, f, r=8.6):
    """Bild auf einer Taste."""
    if z == "O": s.bogen(a, b, r * .45, -230, 50, 1.0, f); s.linie([(a, b), (a, b + r * .6)], 1.0, f)
    elif z == "H": s.kreis(a, b, r * .26, f); [s.linie([(a + math.cos(t) * r * .38, b + math.sin(t) * r * .38), (a + math.cos(t) * r * .58, b + math.sin(t) * r * .58)], .8, f) for t in np.arange(8) * math.pi / 4]
    elif z == "K": s.kreis(a, b, r * .46, None, f, .9); s.vieleck([(a + r * .46 * math.cos(t), b + r * .46 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 12)], f)
    elif z in ("<", ">", "^", "v"): d = {"<": (-1, 0), ">": (1, 0), "^": (0, 1), "v": (0, -1)}[z]; q = (d[1], d[0]); s.linie([(a - d[0] * 3.6, b - d[1] * 3.6), (a + d[0] * 3.2, b + d[1] * 3.2)], 1.0, f); s.linie([(a + d[0] * .4 + q[0] * 2.8, b + d[1] * .4 + q[1] * 2.8), (a + d[0] * 3.6, b + d[1] * 3.6), (a + d[0] * .4 - q[0] * 2.8, b + d[1] * .4 - q[1] * 2.8)], 1.0, f)
    else: s.text(a, b, z, 9.0 if len(z) == 1 else 6.0, f)


def geraet(hell):
    """Front des Geräts mit 10,4-Zoll-Schirm: runde Tasten oben, rechts und unten."""
    def z(s):
        f = (206, 214, 222) if hell else W
        if not hell: s.feld(5, -3, 219, 166, 3, TIEF); [s.linie([(-300, y), (300, y)], .5, (36, 45, 67)) for y in (100.5, -121.5)]
        for a, t in OBEN:
            if t == "Störung": s.feld(a, OBEN_B, 34, 15.4, 7.6, None, f, 1.0); s.text(a, OBEN_B, t, 6.4, f)
            else: s.kreis(a, OBEN_B, 8.4, None, f, 1.0); _zeichen(s, a, OBEN_B, t, f)
        for i, a in enumerate(UNTEN): s.kreis(a, UNTEN_B, 8.4, None, f, 1.0); _zeichen(s, a, UNTEN_B, str((i + 1) % 10), f)
        A = RECHTS_A; c, w, v, e = RECHTS_B; s.kreis(A, c, 8.4, None, f, 1.0); _zeichen(s, A, c, "C", f); s.kreis(A, e, 8.4, None, f, 1.0); _zeichen(s, A, e, "E", f)
        for m, z2 in ((w, "><"), (v, "^v")): s.feld(A, m, 16.8, 37, 8.4, None, f, 1.0); _zeichen(s, A, m + 9.4, z2[0], f); _zeichen(s, A, m - 9.4, z2[1], f)
        s.kreis(-124, 95, 1.9, ORANGE if hell else (150, 84, 30)); s.kreis(-122, -93, 1.3, (20, 22, 28) if not hell else (0, 0, 0))
    return z


def mitte(hell):
    """Mittlere Front: zwei hochformatige Anzeigen, eckige Tasten, links zwei Umschalter und der blaue Taster, rechts ein Wippschalter."""
    def z(s):
        f = (206, 214, 222) if hell else W; t = lambda a, b, w=14.6: s.feld(a, b, w, 14.6, 1.2, None, f, 1.0)
        if not hell: s.feld(3, 107.5, 241, 187, 3, TIEF)
        for i, a in enumerate(M_UNTEN): t(a, 0); _zeichen(s, a, 0, str((i + 1) % 10), f, 7.4)
        for a, q in zip(M_OBEN, ("O", "H", "K", "Störung", "S", "i", "V>0", "V=0", "UD")): t(a, M_OBEN_B, 33 if q == "Störung" else 14.6); _zeichen(s, a, M_OBEN_B, q, f, 7.4) if q != "Störung" else s.text(a, M_OBEN_B, q, 6.0, f)
        for b, q in zip(M_RECHTS, "^v<>CE"): t(M_RECHTS_A, b); _zeichen(s, M_RECHTS_A, b, q, f, 7.4)
        for a, b, r in ((-134, 208, 1.9), (135, 208, 1.9)): s.kreis(a, b, r, ORANGE if hell else (150, 84, 30))
        if hell: s.kreis(-162, 84, 7.4, (50, 96, 255)); return
        for b, k in ((179, "MFA 1"), (136, "MFA 2")): s.text(-160.5, b + 21, k, 6.2, W); s.text(-160.5, b + 14.5, "Normal", 4.6, W, False); s.text(-184, b + 2, "Aus", 4.6, W, False); s.text(-139, b + 2, "Not", 4.6, W, False)
        s.text(-162, 69, "Quittieren", 4.6, W, False); s.text(163, 105, "GNT", 5.6, W); s.text(178, 91, "I", 5.6, W); s.text(178, 77, "0", 5.6, W); [s.kreis(a, b, 1.3, (16, 18, 24)) for a, b in ((-131, 30), (137, 29))]
    return z


def aussen_links(hell):
    """Linkes Außenfeld: Zugfunk mit Anzeige, Zifferntasten, Kurzwahl und Notruf; darunter die Mulde des Handapparats."""
    def z(s):
        f = (150, 160, 172) if hell else W; r = 7.4
        for i in range(10): a = -200.2 + i * 17.2; s.kreis(a, 120, r, None, f, .9); _zeichen(s, a, 120, str((i + 1) % 10), f, 7)
        for b, t in ((175, "^"), (159, "v"), (143, "E")): s.kreis(-15.5, b, r, None, f, .9); _zeichen(s, -15.5, b, t, f, 7)
        for i, t in enumerate(("Fdl", "Zub", "Tf", "FIS")): s.kreis(-250.5, 190 - i * 19.5, r + .8, None, f, .9); s.text(-250.5, 190 - i * 19.5, t, 4.8, f)
        for i, t in enumerate(("Ls", "Ruf", "C", "S")): s.kreis(-226, 199 - i * 19.5, r + .8, None, f, .9); s.text(-226, 199 - i * 19.5, t, 4.8, f)
        s.kreis(-290, 186, 11.5, None, ROT if not hell else (190, 30, 36), 2.4); s.kreis(-290, 186, 7.4, (170, 26, 34) if not hell else (120, 16, 22))
        if not hell: s.text(-290, 168, "NOT", 6.0, W); s.feld(-116, 166.5, 182, 71, 3, TIEF); s.text(-196, 208, "GSM-R", 5.0, (150, 160, 178), anker="lm")
    return z


# Drehschalter der Rückwand: Spalte, Zeile, Aufschrift, Stellungen (links, oben, rechts), Stellung des Knebels in Grad
SCHALTER = [(0, 0, "SB-Ventil", ("", "Ein", "Aus"), 0), (1, 0, "SBS", ("", "Ein", "Aus"), 0), (2, 0, "BGS", ("", "Ein", "Aus"), 0), (3, 0, "FNB", ("", "Ein", "Aus"), 0), (4, 0, "FÜS", ("", "Ein", "Aus"), 0), (5, 0, "HS-Aus\nSchleife", ("", "Ein", "Aus"), 0), (6, 0, "Not-Aus\nSchleife", ("", "Ein", "Aus"), 0),
            (0, 1, "SIFA", ("", "Ein", "Aus"), 0), (1, 1, "PZB", ("", "Ein", "Aus"), 0), (2, 1, "LZB", ("", "Ein", "Aus"), 0), (3, 1, "GNT", ("", "Ein", "Aus"), 0), (4, 1, "Schlepp-\nfahrt", ("", "Aus", "Ein"), 0),
            (0, 2, "110 V-Vers.\nLeittechnik", ("", "Normal", "Not"), 0), (1, 2, "ZSG 1 + 2", ("1 Aus", "Normal", "2 Aus"), 0), (2, 2, "BSG", ("BSG 1", "Normal", "BSG 2"), 0), (3, 2, "ep-Bremse", ("", "Ein", "Aus"), 0), (4, 2, "Neige-\ntechnik", ("", "Ein", "Aus"), 0), (4, 3, "Batterie", ("Ein", "", "Aus"), -45)]
FELD = (40.0, 70.0)          # Teilung der Schalttafel


def tafel_ort(k, z): return (k - 3) * FELD[0], (1.5 - z) * FELD[1] - 8


def schalttafel(s):
    D = (32, 36, 42); L = (96, 110, 158); b, h = FELD
    s.feld(0, 0, 7 * b, 4 * h, 0, (204, 208, 210)); [s.linie([(-3.5 * b + i * b, -2 * h), (-3.5 * b + i * b, 2 * h)], .5, L) for i in range(1, 7)]; [s.linie([(-3.5 * b, -2 * h + i * h), (3.5 * b, -2 * h + i * h)], .5, L) for i in range(1, 4)]
    for k, z, t, (l, o, r), _ in SCHALTER:
        a, m = tafel_ort(k, z); s.text(a, m + 33 + (2 if "\n" in t else 0), t, 5.6, D, zeile=1.1); s.text(a, m + 21, o, 4.4, D, False); s.text(a - 15.5, m + 13, l, 4.0, D, False) if l else None; s.text(a + 15, m + 14, r, 4.4, D, False); s.linie([(a, m + 14.5), (a, m + 17.5)], .5, D); s.linie([(a + 10.5, m + 10.5), (a + 12.5, m + 12.5)], .5, D)
    a, m = tafel_ort(6, 2); s.text(a, m + 28, "Notschluss", 5.6, D); a, m = tafel_ort(5.5, 3); s.feld(a, m, 58, 46, 1, (24, 26, 30)); s.text(a, m + 33, "Erdungsschlüssel", 5.6, D); s.text(a - 17, m + 11, "Ein", 4.4, W); s.text(a, m + 16.5, "Aus", 4.4, W)


SCHILDER = {"druck_l": "PZB\nBefehl", "kipp_1": "PZB Frei", "kipp_2": "PZB\nWachsam", "kipp_3": "Strom-\nabnehmer", "kipp_4": "Haupt-\nschalter", "vsoll": "V-Soll", "richtung": "Richtung", "fahren": "Fahren", "makro": "Makrofon", "pult": "Pultlicht", "sand": "Sanden", "raum": "Raumlicht", "bremse": "Zugbremse", "ep": "ep / Mg", "sifa": "Sifa", "wischer": "Wischer", "signal": "Signallicht", "scheibe": "Scheiben-\nheizung", "fern": "Fernlicht"}


def pultschild(t):
    n = t.count("\n") + 1; return lambda s: s.text(0, 0, t, 5.6, (52, 58, 70), zeile=1.05)


def druckmesser(s):
    """Doppelmanometer: Hauptluftleitung und Hauptluftbehälter."""
    s.kreis(0, 0, 40, (232, 233, 228)); D = (26, 28, 32)
    for i in range(0, 61): v = i / 5; q = math.radians(225 - 270 * v / 12); g = i % 5 == 0; s.linie([(math.cos(q) * (30 if g else 33), math.sin(q) * (30 if g else 33)), (math.cos(q) * 36.5, math.sin(q) * 36.5)], 1.0 if g else .5, D, rund=False); i % 10 == 0 and s.text(math.cos(q) * 23.5, math.sin(q) * 23.5, str(int(v)), 7.5, D)
    q = np.radians(np.linspace(225 - 270 * 5 / 12, 225 - 270 * 5 / 12 - 1.5, 3)); s.linie([(math.cos(q[1]) * 29, math.sin(q[1]) * 29), (math.cos(q[1]) * 38, math.sin(q[1]) * 38)], 1.8, ROT, rund=False); s.text(0, -13, "bar", 6.5, D, False); s.text(0, -24, "HLL  HBL", 5.0, D, False)


def zutritt(s):
    """Bildzeichen an der Glastür."""
    s.feld(0, 0, 60, 60, 4, (246, 205, 40)); s.feld(0, 0, 54, 54, 2, None, (20, 22, 26), 1.4); s.kreis(0, 6, 17, None, (20, 22, 26), 3.2); s.kreis(0, 13, 3.6, (20, 22, 26)); s.vieleck([(-5, 8), (5, 8), (4, -5), (-4, -5)], (20, 22, 26)); s.linie([(-12, 18), (12, -6)], 3.0, (20, 22, 26)); s.text(0, -20, "Kein Zutritt", 7.2, (20, 22, 26))


def tuertaster(auf):
    def z(s):
        s.kreis(0, 0, 15, (0, 142, 84) if auf else (196, 26, 34)); w = (236, 246, 240); s.text(0, 7.6, "TÜR", 6.2, w); s.text(0, -7.4, "AUF" if auf else "ZU", 6.2, w)
        for g in (1, -1): d = g if auf else -g; s.vieleck([(g * 9.4 + d * 2.4, 0), (g * 9.4 - d * 1.8, 3.6), (g * 9.4 - d * 1.8, -3.6)], w)
        s.kreis(0, 0, 2.4, w)
    return z


def tafeln():
    """Zwei gleich belegte Bogen: Fronten bei Tageslicht und nur die leuchtenden Tasten auf Schwarz."""
    B = []
    for hell in (False, True):
        g = (0, 0, 0) if hell else PLATTE; b = Bogen(2048, 2048, rand=4, grund=g); D = (lambda s: None) if hell else None
        b.neu("mitte", -222, -26, 224, 222, 2.7, mitte(hell), g, loch=SCHIRME_H); b.neu("geraet", -222, -126, 226, 106, 2.7, geraet(hell), g, loch=(SCHIRM_Q,)); b.neu("aussen", -376, -26, 26, 226, 2.2, aussen_links(hell), g, loch=(FUNK_Q,)); b.neu("schalttafel", -141, -141, 141, 141, 2.4, D or schalttafel, g)
        for k, t in SCHILDER.items(): b.neu(k, -17, -7.5, 17, 7.5, 3.4, D or pultschild(t), (0, 0, 0) if hell else (190, 196, 204))
        b.neu("druck", -42, -42, 42, 42, 3.6, D or druckmesser, (0, 0, 0) if hell else (40, 42, 46)); b.neu("zutritt", -31, -31, 31, 31, 3.0, D or zutritt, (0, 0, 0) if hell else (246, 205, 40)); b.neu("auf", -16, -16, 16, 16, 4.0, tuertaster(True), g); b.neu("zu", -16, -16, 16, 16, 4.0, tuertaster(False), g); B.append(b)
    return B


# ======================================================================= Bildschirme
HALTE = [("0,0", "160", "Erfurt Hbf", "", "14:35"), ("32,4", "230", "Ilmenau-Wolfsberg", "|", "14:46"), ("61,5", "230", "Goldisthal", "|", "14:54"), ("83,8", "230", "Theuern", "|", "15:00"), ("107,6", "160", "Coburg", "15:13", "15:15"), ("124,9", "230", "Bad Staffelstein West", "|", "15:23"), ("146,3", "160", "Bamberg", "15:35", "15:37"), ("184,8", "160", "Erlangen", "|", "15:58"), ("208,5", "", "Nürnberg Hbf", "16:11", "16:14")]          # ausgedachte Zeiten, kein amtlicher Fahrplan


def _tasten(s, b, texte, h=17.0):
    n = len(texte); s.linie([(0, h), (b, h)], .5, LINIE); [s.linie([(i * b / n, h), (i * b / n, 0)], .5, LINIE) for i in range(1, n)]; [s.text((i + .5) * b / n, h / 2, t, 4.2, W, False, zeile=1.1) for i, t in enumerate(texte) if t]


def ebulabild(s):
    """Elektronischer Buchfahrplan."""
    b, h = 211.0, 158.0; s.feld(b / 2, h - 5, b, 10, 0, (30, 40, 78)); s.text(3, h - 5, "ICE 1175", 6.0, anker="lm"); s.text(37, h - 5, "Berlin Hbf – München Hbf", 5.0, W, False, "lm"); s.text(168, h - 5, "26.12.2026", 4.8, W, False); s.text(198, h - 5, "14:33:07", 5.4)
    s.linie([(0, 141), (b, 141)], .5, LINIE); [s.text(x, 144.6, t, 4.0, (150, 170, 214), False) for x, t in ((20, "km/h"), (48, "km"), (112, "Betriebsstelle"), (171, "an"), (197, "ab"))]; [s.linie([(x, 148), (x, 17)], .5, LINIE) for x in (9, 32, 63, 158, 184)]
    s.vieleck([(63.4, 17.5), (157.6, 17.5), (157.6, 30.6), (63.4, 30.6)], (34, 58, 134))
    for i, (km, v, t, an, ab) in enumerate(HALTE): y = 24.2 + i * 13.4; halt = an not in ("", "|") or i == 0; s.text(66, y, t, 6.0, GELB if halt else W, halt, "lm"); s.text(61, y, km, 5.0, W, False, "rm"); s.text(20.5, y + 5.4, v, 5.6) if v else None; s.linie([(9, y - 1.4), (32, y - 1.4)], .4, LINIE) if v and i else None; s.text(171, y, an, 5.4, W, halt); s.text(197, y, ab, 5.4, W, halt)
    s.vieleck([(1.4, 20.6), (7.6, 24.2), (1.4, 27.8)], GELB); _tasten(s, b, ("Zug", "FSD", "La", "Fplo", "GW", "Zeit", "Halt", "", "Tag/\nNacht", "Info"))


def technikbild(s):
    """Technik- und Diagnoseanzeige: Kraft der Triebköpfe, Fahrdraht, Zugbild mit Türen und Neigetechnik."""
    b, h = 211.0, 158.0; s.feld(b / 2, h - 5, b, 10, 0, (30, 40, 78)); s.text(3, h - 5, "Grundbild Fahren", 5.6, anker="lm"); s.text(150, h - 5, "ICE 1175   Tz 1176", 5.0, W, False); s.text(197, h - 5, "14:33", 5.4)
    for x, t, v, u, f, k in ((14, "Zugkraft", .42, "%", BLAU, (0, 50, 100)), (50, "Fahrdraht", .755, "kV", CYAN, (0, 10, 20)), (86, "Oberstrom", .22, "A", CYAN, (0, 150, 300))):
        s.text(x + 9, 141, t, 4.4, W, False); s.linie([(x, 52), (x, 134)], .6, LINIE); [(s.linie([(x - 2.4, 52 + 41 * i), (x, 52 + 41 * i)], .6, LINIE), s.text(x - 3.2, 52 + 41 * i, str(q), 4.4, W, False, "rm")) for i, q in enumerate(k)]; s.vieleck([(x + .6, 52), (x + 17, 52), (x + 17, 52 + 82 * v), (x + .6, 52 + 82 * v)], f); s.text(x + 9, 46.5, {"%": "42 %", "kV": "15,1 kV", "A": "66 A"}[u], 4.8)
    s.linie([(112, 148), (112, 40)], .5, LINIE)
    for i, (t, v, f) in enumerate((("Neigetechnik", "Ein", GRUEN), ("Türen", "geschlossen", GRUEN), ("Hauptschalter", "Ein", GRUEN), ("Stromabnehmer", "Wagen 28", W), ("ep-Bremse", "Ein", GRUEN), ("AFB V-Soll", "160 km/h", W), ("Batterie", "112 V", W))): y = 139 - 13.4 * i; s.text(118, y, t, 5.0, W, False, "lm"); s.text(207, y, v, 5.0, f, True, "rm"); s.linie([(114, y - 6.7), (b, y - 6.7)], .3, (60, 70, 104))
    s.linie([(0, 40), (b, 40)], .5, LINIE)
    for i, n in enumerate((28, 27, 26, 24, 23, 22, 21)):          # Zugbild
        x = 8 + i * 28; P = [(x, 22), (x, 33), (x + 26, 33), (x + 26, 22)]
        if i == 0: P = [(x, 22), (x, 25), (x + 6, 33), (x + 26, 33), (x + 26, 22)]
        if i == 6: P = [(x, 22), (x, 33), (x + 20, 33), (x + 26, 25), (x + 26, 22)]
        s.vieleck(P, (58, 72, 118)); s.linie(P, .6, W, True); s.text(x + 13, 27.6, str(n), 5.0)
    _tasten(s, b, ("Zug", "Bremse", "Türen", "Klima", "Neige-\ntechnik", "Licht", "Diag-\nnose", "", "Stör-\nungen", "Quitt"))


TACHO = (52.5, 128.0, 45.0)          # Mitte und Halbmesser des Tachos auf der linken Hochformatanzeige
KM_W = lambda v: 215.0 - 250.0 * v / 250.0          # Winkel der Zeigerstellung in Grad


def tachobild(s):
    """Geschwindigkeit bis 250 km/h, darunter Zugsicherung und Bremsdruck; der Zeiger ist ein eigenes Bauteil."""
    b, h = 105.0, 179.0; c, m, r = TACHO; s.kreis(c, m, r + 3.4, (16, 22, 48)); s.bogen(c, m, r + 1.4, KM_W(160), KM_W(0), 1.6, GRUEN)
    for v in range(0, 251, 5): q = math.radians(KM_W(v)); g = v % 50 == 0; r0 = r - (7 if g else 5 if v % 10 == 0 else 3); s.linie([(c + r0 * math.cos(q), m + r0 * math.sin(q)), (c + r * math.cos(q), m + r * math.sin(q))], 1.0 if g else .5, W, rund=False); v % 50 == 0 and s.text(c + (r - 13) * math.cos(q), m + (r - 13) * math.sin(q), str(v), 6.6)
    s.text(c, m - 24, "km/h", 5.4, W, False); s.kreis(c, m, 11.6, (30, 40, 78), LINIE, .5); s.text(c, m - .4, "0", 9.5, GELB); s.text(c, m - 36, "V-Soll 160", 5.4, GRUEN)
    s.linie([(0, 76), (b, 76)], .5, LINIE)
    for i, (t, f, sf) in enumerate((("85", (40, 104, 236), W), ("70", (26, 34, 66), GRAU), ("55", (26, 34, 66), GRAU), ("1000", (26, 34, 66), GRAU), ("500", (26, 34, 66), GRAU), ("Bef", (26, 34, 66), GRAU))): s.feld(9 + i * 17.4, 67, 15.6, 13, 1, f); s.text(9 + i * 17.4, 67, t, 5.4, sf)
    for i, (t, f, sf) in enumerate((("B", (40, 104, 236), W), ("Ü", (26, 34, 66), GRAU), ("G", (26, 34, 66), GRAU), ("E40", (26, 34, 66), GRAU), ("Ende", (26, 34, 66), GRAU), ("S", (26, 34, 66), GRAU))): s.feld(9 + i * 17.4, 52, 15.6, 13, 1, f); s.text(9 + i * 17.4, 52, t, 5.4, sf)
    s.linie([(0, 42), (b, 42)], .5, LINIE)
    for y, t, v, x in ((33, "HLL", "5,0 bar", .5), (20, "HBL", "9,6 bar", .8), (7, "BZ", "3,8 bar", .38)): s.text(3, y, t, 5.2, anker="lm"); s.feld(44, y, 46, 7, 0, (26, 34, 66)); s.vieleck([(21, y - 3.5), (21 + 46 * x, y - 3.5), (21 + 46 * x, y + 3.5), (21, y + 3.5)], CYAN); s.text(102, y, v, 5.0, W, False, "rm")


def fuehrungsbild(s):
    """Rechte Hochformatanzeige: Zielentfernung, Zielgeschwindigkeit und Meldungen."""
    b, h = 108.0, 179.0; s.linie([(34, 172), (34, 62)], .7, LINIE); L = lambda e: 62 + 110 * math.log10(1 + e / 100) / math.log10(41)
    for e in (0, 100, 250, 500, 1000, 2000, 4000): y = L(e); s.linie([(29, y), (34, y)], .7, W); s.text(27, y, str(e), 5.4, W, False, "rm")
    s.vieleck([(35, 62), (45, 62), (45, L(2600)), (35, L(2600))], GELB); s.text(76, 166, "Ziel", 5.4, W, False); s.text(76, 154, "160", 15.0, GELB); s.text(76, 142, "km/h", 5.0, W, False); s.linie([(54, 134), (b - 4, 134)], .4, LINIE)
    for i, (t, f) in enumerate((("NeiTech aktiv", GRUEN), ("Türen zu", GRUEN), ("Sifa Ein", W), ("LZB bereit", W), ("GSM-R verb.", W))): s.kreis(57, 126 - i * 13, 2.2, f); s.text(62, 126 - i * 13, t, 5.4, W, False, "lm")
    s.linie([(0, 54), (b, 54)], .5, LINIE); s.text(4, 46, "14:33:07", 7.6, anker="lm"); s.text(b - 4, 46, "Sa 26.12.26", 5.4, W, False, "rm"); s.linie([(0, 38), (b, 38)], .5, LINIE); s.text(4, 30, "Nächster Halt", 5.4, (150, 170, 214), False, "lm"); s.text(4, 20, "Coburg", 8.4, GELB, anker="lm"); s.text(4, 8, "an 15:13   Gleis 3", 5.4, W, False, "lm")


def funkbild(s):
    b, h = FUNK_Q[2] - FUNK_Q[0], FUNK_Q[3] - FUNK_Q[1]; H = (196, 222, 255); s.feld(b / 2, h / 2, b, h, 0, (20, 44, 120)); s.text(5, h - 9, "ICE 1175", 9.0, H, anker="lm"); s.text(b - 5, h - 9, "14:33", 9.0, H, anker="rm"); s.linie([(0, h - 18), (b, h - 18)], .6, H); s.text(5, h - 27, "GSM-R D   Erfurt Fdl", 7.0, H, False, "lm"); s.text(5, h - 39, "Bereit für Ruf", 7.0, H, False, "lm"); s.linie([(0, 15), (b, 15)], .6, H); [s.text(b * (i + .5) / 5, 7, t, 5.4, H, False) for i, t in enumerate(("Reg", "Ruf", "Text", "Liste", "Menü"))]; [s.linie([(b * i / 5, 0), (b * i / 5, 15)], .5, H) for i in range(1, 5)]
    [s.vieleck([(b - 34 + i * 6, h - 31), (b - 30 + i * 6, h - 31), (b - 30 + i * 6, h - 27 + i * 2.4), (b - 34 + i * 6, h - 27 + i * 2.4)], H) for i in range(5)]


def tabletbild(s):
    b, h = TABLET; D = (38, 44, 54); s.feld(b / 2, h / 2, b, h, 0, (240, 242, 244)); s.feld(b / 2, h - 8, b, 16, 0, (36, 44, 64)); s.text(8, h - 8, "Unterlagen", 7.0, anker="lm"); s.text(b - 8, h - 8, "14:33", 6.0, W, False, "rm")
    for i, (t, u) in enumerate((("Fahrplan ICE 1175", "gültig 26.12.2026"), ("Langsamfahrstellen (La)", "Woche 52"), ("Betriebliche Mitteilungen", "2 neue"), ("Bremszettel", "Tz 1176 · 7 Wagen"), ("Bedienanleitung BR 411", ""))): y = h - 30 - i * 21; s.feld(14, y, 13, 13, 2, ((200, 18, 26), (236, 160, 30), (40, 104, 200), (0, 128, 74), (110, 118, 130))[i]); s.text(27, y + 3.4, t, 7.0, D, anker="lm"); s.text(27, y - 5, u, 5.2, (110, 118, 130), False, "lm") if u else None; s.linie([(6, y - 10.5), (b - 6, y - 10.5)], .4, (206, 210, 216))


def schirme():
    B = Bogen(2048, 2048, rand=4, grund=(0, 0, 0)); q = (211.0, 158.0)
    B.neu("technik", 0, 0, *q, 4.6, technikbild, NACHT); B.neu("ebula", 0, 0, *q, 4.6, ebulabild, NACHT); B.neu("tacho", 0, 0, 105, 179, 5.0, tachobild, NACHT); B.neu("fuehrung", 0, 0, 108, 179, 5.0, fuehrungsbild, NACHT); B.neu("funk", 0, 0, FUNK_Q[2] - FUNK_Q[0], FUNK_Q[3] - FUNK_Q[1], 4.4, funkbild, (20, 44, 120)); B.neu("tablet", 0, 0, *TABLET, 3.4, tabletbild, (240, 242, 244)); B.neu("nadel", 0, 0, 10, 10, 3, lambda s: s.feld(5, 5, 10, 10, 0, (255, 236, 92)), (255, 236, 92)); return B


if __name__ == "__main__":
    z = sys.argv[1]; os.makedirs(z, exist_ok=True); a, b = tafeln(); a.im.save(z + "/tafeln.png"); b.im.save(z + "/tafeln_hell.png"); c = schirme(); c.im.save(z + "/schirme.png"); print(a.im.size, [os.path.getsize(f"{z}/{n}.png") // 1024 for n in ("tafeln", "tafeln_hell", "schirme")], "KiB")
