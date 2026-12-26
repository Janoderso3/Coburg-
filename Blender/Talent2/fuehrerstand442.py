"""Führerstand des Talent 2. Raum und Scheiben folgen der Kopfform; Boden 1,25 m. Das Pult ist nach dem Pressefoto aus einem
FTX-Zug (11.09.2012) und den beiden Führerstandsbildern im Handbuch zum BR 442 von Dovetail Games gebaut: durchgehend gebogene
blauviolette Tafel mit Wulst, darin von links Hörer, Zugfunk, Technikbildschirm, Fahrbildschirm, zwei Manometer, EBuLa und
Schalttafel, davor kombinierter Fahr-/Bremshebel links und Bremshebel rechts. Not-Aus-Pilz, Schränke und Schalttafel der Rückwand
nach den Einsatzmerkblättern der DB. Bildschirminhalte sind eigene Darstellungen; Maße einzelner Bedienteile sind geschätzt (README).

s = Abstand hinter der Kupplungsebene, y nach links, z über Schienenoberkante."""
import math
import numpy as np
import shapely
import shapely.affinity as SA
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box

import flaechen442 as FL
import bau
import beschriftung as BS
import innenbilder as IB
import kopf442 as KF
import masse442 as MA
import material442 as MT
import raum442 as RA
import raumhc as R
import sitzehc as SH
import wagen442 as WA
import fuehrerstandhc as FH
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, extrude_2d, plane_map, mat4, rrect, rot_y, rot_z, fillet_path
from flaechen442 import XV, FORM
from fuehrerstand612 import Feld, sitz as sitz612, MA as MA6, Z_FB as Z6

Z_FB = MA.Z_HF
S_RW = 4.450                   # Rückwand (Führerstandsseite)
S_AN = 2.340                   # Rückseite des Anzeigekastens, Beginn der Decke
T = RA.T
Z_DECKE = 3.360
KV = FL.KopfVorn()
X = lambda s: XV - s
_f = lambda px, fett=True: IB.font(BS.INTER + ("SemiBold" if fett else "Regular") + ".otf", px)
ZB = np.array([0.98, 2.00, 2.20, 2.30, 2.40, 2.60, 2.80, 3.00, 3.20, 3.36]); SB = np.array([1.30, 1.32, 1.36, 1.40, 1.46, 1.62, 1.78, 1.95, 2.12, 2.26])          # Stoß Front-/Seitenverkleidung
Z_LEISTE = 3.090          # Oberkante der Seitenverkleidung


# ======================================================================= Bildschirme
def fahrbild(w=640, h=480):
    """Fahrbildschirm wie auf dem Pressefoto: links Tachometer mit Ziffernfeld in der Nabe, rechts Ring für Zug- und Bremskraft mit gelbem
    Feld, darunter blaue Leuchtmelder der PZB über einem Raster, unten rechts grünes und rotes Zeichenfeld."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (5, 6, 8)); d = ImageDraw.Draw(im); W, D, G = (236, 238, 238), (92, 98, 104), (168, 174, 178); P = lambda c, m, r, a: (c + r * math.cos(a), m - r * math.sin(a)); c, m, r = 158 * k, 158 * k, 132 * k; a = lambda v: math.radians(225 - 1.5 * v)
    for v in range(0, 181, 5): g = v % 20 == 0; d.line([P(c, m, r * (.86 if g else .91), a(v)), P(c, m, r * .99, a(v))], fill=W, width=8 if g else 4)
    for v in range(0, 181, 20): d.text(P(c, m, r * .70, a(v)), str(v), font=_f(32), fill=W, anchor="mm")
    v = 0; n = (math.sin(a(v)), math.cos(a(v))); q = P(c, m, r * .84, a(v)); d.polygon([q, (c + 11 * n[0], m + 11 * n[1]), (c - 11 * n[0], m - 11 * n[1])], fill=W); d.ellipse((c - 54, m - 54, c + 54, m + 54), fill=W); d.text((c, m), "0", font=_f(58), fill=(8, 10, 12), anchor="mm"); d.text((c, m + r * .74), "km/h", font=_f(30, False), fill=G, anchor="mm")
    c = 470 * k; d.arc((c - r, m - r, c + r, m + r), 135, 405, fill=W, width=24); d.arc((c - r, m - r, c + r, m + r), 200, 272, fill=(226, 206, 60), width=24)
    for i in range(0, 21): t = math.radians(225 - 13.5 * i); g = i % 4 == 0; d.line([P(c, m, r * .82, t), P(c, m, r * (.72 if g else .76), t)], fill=W, width=6 if g else 3)
    for i, t in enumerate(("100", "60", "20", "20", "60", "100")): d.text(P(c, m, r * .56, math.radians(225 - 54 * i)), t, font=_f(26), fill=W, anchor="mm")
    d.line([P(c, m, r * .10, math.pi / 2), P(c, m, r * .70, math.pi / 2)], fill=W, width=9); d.text((c, m + r * .20), "%", font=_f(34, False), fill=G, anchor="mm"); d.text((c, m + r * .78), "Bremse   Zug", font=_f(24, False), fill=G, anchor="mm")
    L = [("85", 1), ("70", 0), ("55", 0), ("PZB", 1), ("1000", 0), ("500", 0), ("Befehl", 0), ("Sifa", 0)]
    for i, (t, an) in enumerate(L): x0, y0 = (12 + i * 77) * k, 312 * k; d.rectangle((x0, y0, x0 + 73 * k, y0 + 42 * k), fill=(46, 92, 220) if an else (16, 18, 22), outline=D, width=3); d.text((x0 + 36 * k, y0 + 21 * k), t, font=_f(34 if len(t) < 5 else 28), fill=W if an else (74, 80, 88), anchor="mm")
    for j in range(3):
        for i in range(8): x0, y0 = (12 + i * 77) * k, (362 + j * 38) * k; d.rectangle((x0, y0, x0 + 73 * k, y0 + 34 * k), outline=(52, 57, 63), width=3)
    x0 = (12 + 7 * 77) * k; d.rectangle((x0, 362 * k, x0 + 73 * k, 396 * k), fill=(70, 180, 92)); d.text((x0 + 36 * k, 379 * k), "Tür", font=_f(34), fill=W, anchor="mm"); d.rectangle((x0, 400 * k, x0 + 73 * k, 434 * k), fill=(206, 40, 40)); d.text((x0 + 36 * k, 417 * k), "HBL", font=_f(34), fill=W, anchor="mm"); return im.resize((w, h), Image.LANCZOS)


def ebulabild(ziel, w=640, h=480):
    """Elektronischer Buchfahrplan im Aufbau des Pressefotos: heller Grund, Kopfzeilen in Kästen, Laufweg mit Zeiten, gelbe Fußzeile."""
    linie, ziel, _, halte = ziel; im = Image.new("RGB", (w, h), (226, 232, 224)); d = ImageDraw.Draw(im); S, G = (26, 30, 32), (120, 128, 128)
    for x0, x1, t in ((0, 130, "59391"), (130, 400, "Fahrplan gültig"), (400, 520, "24.12."), (520, w - 1, "14:32:10")): d.rectangle((x0, 0, x1, 34), outline=G, width=2); d.text(((x0 + x1) / 2, 17), t, font=_f(21), fill=S, anchor="mm")
    d.rectangle((0, 34, w - 1, 64), outline=G, width=2); d.text((12, 49), f"{linie}  Sonneberg (Thür) Hbf – {ziel}", font=_f(19), fill=S, anchor="lm"); z = lambda m: f"{14 + (36 + m) // 60}:{(36 + m) % 60:02d}"; [d.line((x, 64, x, 418), fill=G, width=2) for x in (92, 176, 446, 540)]
    for i, (n, m) in enumerate(halte[:8]):
        y = 398 - i * 42; d.text((46, y), ("120", "140", "160", "120", "110", "140", "160", "120")[i], font=_f(20, False), fill=S, anchor="mm"); d.text((134, y), f"{(108.4 - i * 7.9):.1f}".replace(".", ","), font=_f(18, False), fill=G, anchor="mm"); d.text((190, y), n, font=_f(20, i == 0), fill=S, anchor="lm"); d.text((493, y), z(m), font=_f(20, False), fill=S, anchor="mm"); d.text((588, y), z(m + 1), font=_f(20, False), fill=S, anchor="mm")
        if i == 0: d.polygon([(100, y - 9), (116, y), (100, y + 9)], fill=(30, 60, 170))
    d.rectangle((0, 418, w - 1, 448), fill=(238, 222, 120)); d.text((12, 433), "ZF GSM-R   Kanal B 72", font=_f(18), fill=S, anchor="lm")
    for i, t in enumerate(("Zug", "FSD", "La", "Zeit", "GW", "Tag")): d.rectangle((i * w / 6, 448, (i + 1) * w / 6 - 1, h - 1), outline=G, width=2); d.text(((i + .5) * w / 6, 464), t, font=_f(17), fill=S, anchor="mm")
    return im


def funkbild(nr, w=512, h=224):
    """Zugfunkgerät (GSM-R): helle, breite Anzeige."""
    im = Image.new("RGB", (w, h), (206, 224, 228)); d = ImageDraw.Draw(im); S = (20, 34, 44); d.rectangle((0, 0, 96, h), fill=(150, 200, 214)); [d.text((48, 28 + i * 56), t, font=_f(20), fill=S, anchor="mm") for i, t in enumerate(("Fdl", "Leitst.", "Zugbegl.", "Menü"))]; d.rectangle((352, 0, w, 74), fill=(226, 206, 84)); d.text((432, 37), "ZF bereit", font=_f(24), fill=S, anchor="mm")
    for y, a, b in ((30, "GSM-R  DB", ""), (104, "Zug", "59391"), (144, "Tfz", nr), (188, "14:32", "Nürnberg")): d.text((112, y), a, font=_f(24), fill=S, anchor="lm"); d.text((236, y), b, font=_f(24, False), fill=S, anchor="lm")
    return im


def technikbild(nr, w=640, h=480):
    """Leittechnik: vierteiliger Zug auf Jakobsdrehgestellen, Zustand von Türen, Fahrleitung und Bremse (eigene Darstellung)."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (30, 34, 40)); d = ImageDraw.Draw(im); W, G, C = (236, 239, 242), (70, 206, 104), (150, 164, 178); d.rectangle((0, 0, w * k, 40 * k), fill=(52, 60, 72)); d.text((14 * k, 20 * k), f"Talent 2   {nr}", font=_f(38), fill=W, anchor="lm"); d.text(((w - 14) * k, 20 * k), "14:32:10", font=_f(38), fill=W, anchor="rm"); o, u = 84 * k, 136 * k; L = [20.05, 16.1, 16.1, 20.05]; x = 20 * k; f = (w - 40) * k / sum(L); gel = [x + f * 4.24]
    for i, l in enumerate(L):
        x1 = x + l * f; e = 24 * k; p = [(x + e, o), (x1 - 4, o), (x1 - 4, u), (x, u), (x + 6 * k, o + 20 * k)] if i == 0 else [(x + 4, o), (x1 - e, o), (x1 - 6 * k, o + 20 * k), (x1, u), (x + 4, u)] if i == 3 else [(x + 4, o), (x1 - 4, o), (x1 - 4, u), (x + 4, u)]; d.polygon(p, fill=(70, 80, 94), outline=W, width=3); t = x + (12.13 if i == 0 else l - 12.13 if i == 3 else 3.95 if i == 1 else 12.15) * f; d.rectangle((t - 12, u - 48, t + 12, u - 4), fill=G); d.text(((x + x1) / 2 + (26 if i in (0, 1) else -26), (o + u) / 2), ("442.7", "443.7", "443.2", "442.2")[i], font=_f(26), fill=W, anchor="mm"); x = x1; gel.append(x)
    gel[-1] -= 4.24 * f
    for q in gel: [d.ellipse((q + v - 8, u + 4, q + v + 8, u + 20), fill=C) for v in (-16, 16)]
    q = gel[0] + 9 * f; d.line([(q - 26, o), (q + 24, o - 20), (q - 10, o - 42)], fill=G, width=5); d.line((q - 40, o - 42, q + 20, o - 42), fill=G, width=6); d.line((14 * k, 164 * k, (w - 14) * k, 164 * k), fill=(84, 94, 108), width=3)
    for i, (a, t, f) in enumerate((("Fahrleitung", "15,1 kV", W), ("Hauptschalter", "Ein", G), ("Türen", "geschlossen", G), ("Hauptluftleitung", "5,0 bar", W), ("Hauptluftbehälter", "9,4 bar", W), ("Batterie", "112 V", W), ("Klima Fahrgastraum", "21 °C", W))): y = (188 + i * 34) * k; d.text((30 * k, y), a, font=_f(36, False), fill=C, anchor="lm"); d.text(((w - 34) * k, y), t, font=_f(38), fill=f, anchor="rm")
    for i, t in enumerate(("Zug", "Türen", "Klima", "Licht", "FIS", "Störung")): x0 = (8 + i * 105) * k; d.rounded_rectangle((x0, (h - 42) * k, x0 + 98 * k, (h - 8) * k), 8, fill=(62, 72, 86), outline=C, width=3); d.text((x0 + 49 * k, (h - 25) * k), t, font=_f(32), fill=W, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


TAFEL_B, TAFEL_H = .470, .480
_SP, _ZE = (-.170, -.085, 0.0, .085, .170), (.150, .045, -.060, -.165)


def tafelbild(ppm=1300):
    """Beschriftete Schalttafel im Schrank der Rückwand; Texte nach dem Merkblattfoto, soweit lesbar."""
    w, h = int(TAFEL_B * ppm), int(TAFEL_H * ppm); im = Image.new("RGB", (w, h), (186, 188, 182)); d = ImageDraw.Draw(im); S = (40, 42, 44); t = lambda a, b, s, px=15: [d.text((w / 2 + a * ppm, h / 2 - b * ppm - (len(s) - 1 - i) * 17), z, font=_f(px, False), fill=S, anchor="mm") for i, z in enumerate(s)]
    t(.148, .195, ["Batteriespannung"], 17)
    for a, b, s in ((0.0, .045, ["PZB", "Störschalter"]), (.085, .045, ["energieoptimiert", "abgestellt"]), (.170, .045, ["Batterie"]), (-.170, .150, ["Sifa", "Störschalter"]), (-.085, .150, ["Türen", "Störschalter"]), (-.170, .045, ["Notbremse", "überbrückt"]), (-.085, .045, ["Stromabnehmer"]), (-.085, -.060, ["Schleppen"]), (-.170, -.165, ["Führerraum", "Licht"]), (-.085, -.165, ["Steckdosen"]), (.085, -.165, ["Prüfen"])): t(a, b + .042, s)
    for a, b in ((0.0, .045), (.170, .045), (-.085, -.060), (-.170, -.165), (-.085, -.165)): d.text((w / 2 + (a - .024) * ppm, h / 2 - (b + .024) * ppm), "Aus", font=_f(14, False), fill=S, anchor="mm"); d.text((w / 2 + (a + .024) * ppm, h / 2 - (b + .024) * ppm), "Ein", font=_f(14, False), fill=S, anchor="mm")
    x0, y0, x1, y1 = (w / 2 + (.148 - .042) * ppm, h / 2 - (.150 + .021) * ppm, w / 2 + (.148 + .042) * ppm, h / 2 - (.150 - .021) * ppm); d.rectangle((x0, y0, x1, y1), fill=(20, 21, 23)); d.rectangle((x0 + 7, y0 + 7, x1 - 7, y1 - 7), fill=(232, 234, 232)); d.text(((x0 + x1) / 2, y0 + 15), "V", font=_f(13), fill=S, anchor="mm")
    for i in range(16): q = x0 + 17 + i * (x1 - x0 - 34) / 15; d.line((q, y1 - (22 if i % 5 else 26), q, y1 - 15), fill=S, width=1)
    for i, z in enumerate(("0", "50", "100", "150")): d.text((x0 + 17 + i * (x1 - x0 - 34) / 3, y0 + 25), z, font=_f(9, False), fill=S, anchor="mm")
    q = x0 + 17 + 112 / 150 * (x1 - x0 - 34); d.line((q, y0 + 12, q, y1 - 12), fill=(20, 20, 20), width=2); return im


# ======================================================================= Bilder der Geräte (ein gemeinsames Bild)
_GERAET, _FUNK, _TAFEL = (.310, .240), (.300, .190), (.340, .235)


def geraetebild(fuehrerraum):
    """Gemeinsames Bild für Geräterahmen mit Tasten, Manometer, Schalttafel und Schilder. Rückgabe: Bild, Felder (u0, v0, u1, v1)."""
    W, H = 2048, 1024; im = Image.new("RGB", (W, H), (24, 25, 28)); d = ImageDraw.Draw(im); F = {}; L, G = (206, 210, 212), (62, 65, 70); k = 2000

    def feld(n, x, y, w, h, farbe=(24, 25, 28)): F[n] = (x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H); d.rectangle((x, y, x + w - 1, y + h - 1), fill=farbe)

    def taste(cx, cy, t="", b=26, h=26): d.rounded_rectangle((cx - b / 2, cy - h / 2, cx + b / 2, cy + h / 2), 6, fill=(34, 35, 39), outline=L, width=2); d.text((cx, cy), t, font=_f(16), fill=L, anchor="mm")

    b, h = (int(q * k) for q in _GERAET); feld("geraet", 0, 0, b, h); d.rounded_rectangle((6, 6, b - 7, h - 7), 14, outline=G, width=3); x = [58 + i * 56 for i in range(10)]
    for i, q in enumerate(x): taste(q, 36, ("◣", "▤", "▥", "▬", "▦", "▧", "▬", "☼", "◐", "U")[i] if False else ("S", "V", "A", "", "B", "D", "", "+", "-", "U")[i], 48 if i in (3, 6) else 26); taste(q, h - 34, str((i + 1) % 10))
    for y, t, hh in ((104, "C", 26), (160, "▲", 26), (212, "▼", 26), (286, "E", 74), (362, "i", 26)): taste(b - 38, y, t, 26, hh)
    b, h = (int(q * k) for q in _FUNK); feld("funk", 0, 490, b, h); d.rounded_rectangle((6, 496, b - 7, 490 + h - 7), 14, outline=G, width=3); [taste(38 + 40 * i, 490 + 70 + 52 * j, str(4 * i + j + 1)) for i in range(2) for j in range(4)]; [taste(140 + i * 46, 490 + h - 40, ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0")[i]) for i in range(10)]
    for n, x0, farbe, winkel, text in (("mano_o", 1330, (236, 206, 60), (.50, .47), "bar"), ("mano_u", 1550, (226, 56, 44), (.02, .02), "bar")):          # schwarze Zifferblätter
        feld(n, x0, 0, 210, 210, (10, 11, 12)); c, m, r = x0 + 105, 105, 98; d.ellipse((c - r, m - r, c + r, m + r), outline=(70, 73, 77), width=3)
        for i in range(0, 25): t = math.radians(225 - 270 * i / 24); g = i % 4 == 0; d.line([(c + r * (.74 if g else .82) * math.cos(t), m - r * (.74 if g else .82) * math.sin(t)), (c + r * .92 * math.cos(t), m - r * .92 * math.sin(t))], fill=L, width=4 if g else 2)
        [d.text((c + r * .56 * math.cos(math.radians(225 - 270 * i / 6)), m - r * .56 * math.sin(math.radians(225 - 270 * i / 6))), str(2 * i), font=_f(19), fill=L, anchor="mm") for i in range(7)]; d.text((c, m + r * .62), text, font=_f(17, False), fill=L, anchor="mm")
        for i, v in enumerate(winkel): t = math.radians(225 - 270 * v); d.line([(c - r * .16 * math.cos(t), m + r * .16 * math.sin(t)), (c + r * .80 * math.cos(t), m - r * .80 * math.sin(t))], fill=farbe if i == 0 else (250, 250, 250), width=6 - 2 * i)
        d.ellipse((c - 9, m - 9, c + 9, m + 9), fill=(150, 152, 154))
    b, h = (int(q * k) for q in _TAFEL); x0, y0 = 630, 0; feld("tafel", x0, y0, b, h, (74, 78, 84)); T = lambda a, c, t, g=15: d.text((x0 + b / 2 + a * k, y0 + h / 2 - c * k), t, font=_f(g, False), fill=L, anchor="mm")
    for (a0, c0), (a1, c1) in (((-.163, .110), (-.004, .058)), ((-.163, .052), (-.004, .030)), ((-.163, .024), (-.004, -.030)), ((-.163, -.036), (-.004, -.108)), ((.006, .110), (.070, -.108)), ((.080, .110), (.163, -.108))): d.rounded_rectangle((x0 + b / 2 + a0 * k, y0 + h / 2 - c0 * k, x0 + b / 2 + a1 * k, y0 + h / 2 - c1 * k), 12, outline=(120, 124, 128), width=2)
    for a, c, t in ((-.135, .062, "Lampen"), (-.084, .062, "Quitt."), (-.033, .062, "Klima"), (-.135, -.026, "Türen L"), (-.084, -.026, "Zwang"), (-.033, -.026, "Türen R"), (-.084, -.101, "Fahrgastinformation"), (.038, .063, "Bremsprobe"), (.038, .015, "Rangieren"), (.038, -.040, "Schleppen"), (.122, .101, "Licht Fahrgastraum"), (.122, .049, "Heizung"), (.122, -.005, "Lüfter"), (.122, -.059, "Temperatur")): T(a, c, t, 14)
    feld("si", 1330, 220, 70, 90, (236, 206, 40)); d.text((1365, 265), "Si", font=_f(44), fill=(30, 30, 26), anchor="mm"); feld("hinweis", 1410, 220, 330, 90, (244, 244, 240)); d.rectangle((1414, 224, 1735, 305), outline=(206, 40, 40), width=4); [d.text((1575, 246 + 19 * i), t, font=_f(16), fill=(196, 34, 34), anchor="mm") for i, t in enumerate(("Beachten: Vor dem Abrüsten", "Zug 30 s mit gelöster FSB", "Störungsanzeige prüfen"))]
    feld("vmax", 1330, 320, 330, 96, (222, 223, 218)); d.rectangle((1333, 323, 1656, 412), outline=(90, 92, 94), width=3); d.text((1495, 346), "Höchste zulässige Geschwindigkeit", font=_f(18, False), fill=(30, 32, 34), anchor="mm"); d.text((1495, 383), "160 km/h", font=_f(34), fill=(30, 32, 34), anchor="mm"); feld("raum", 1330, 424, 260, 66, (222, 223, 218)); d.rectangle((1333, 427, 1586, 486), outline=(90, 92, 94), width=3); d.text((1460, 457), f"Führerraum {fuehrerraum}", font=_f(32), fill=(30, 32, 34), anchor="mm")
    feld("blatt", 630, 480, 420, 540, (246, 246, 242)); d.text((660, 516), "Fahrplan für Zugmeldungen", font=_f(20), fill=(40, 42, 46), anchor="lm")
    for i in range(18): d.line((650, 548 + i * 25, 1030, 548 + i * 25), fill=(170, 174, 178), width=2)
    [d.line((x, 548, x, 548 + 17 * 25), fill=(170, 174, 178), width=2) for x in (650, 740, 850, 940, 1030)]; r = np.random.default_rng(5)
    for i in range(17): [d.line((x0 + 10, 561 + i * 25, x0 + 10 + int(r.integers(30, 70)), 561 + i * 25), fill=(96, 100, 108), width=4) for x0 in (650, 740, 850, 940) if r.random() < .8]
    return im, F


# ======================================================================= Pult
S_C, B_0, T_E = 2.720, .190, math.radians(79.0)          # Mitte des Bogens (Fahrerplatz), Zuschlag quer, halber Öffnungswinkel
RING = dict(sims=(1.105, 2.322), grat=(1.045, 2.346), lippe=(.985, 2.338), lippe_m=(.968, 2.322), lippe_u=(.982, 2.302), tafel_o=(1.030, 2.297), tafel_u=(.862, 2.046), platte=(.850, 2.032), kante=(.436, 2.004), kante_m=(.420, 1.990), kante_u=(.432, 1.962), unten=(.640, 1.944), knie=(.800, 1.250))          # Halbachse längs, Höhe


class Pult:
    """Gebogenes Pult: gleichlaufende Ellipsenbögen um den Fahrerplatz. Lage der Geräte als Bogenlänge q auf der Tafel (links positiv)."""

    def __init__(self):
        y = np.linspace(-1.20, 1.20, 41); ss = XV - KV.place(y, np.full(41, 2.300), -T)[:, 0]; self.scheibe = lambda q: np.interp(q, y, ss); t = np.linspace(-T_E, T_E, 400); a = .946; l = np.hypot(a * np.sin(t), (a + B_0) * np.cos(t)); q = np.concatenate([[0], np.cumsum((l[1:] + l[:-1]) / 2 * np.diff(t))]); q -= q[-1] / 2; self.t = lambda v: np.interp(v, q, t); self.laenge = q[-1]

    def kurve(self, k, t): a, z = RING[k]; t = np.asarray(t, float); return np.stack([X(S_C - a * np.cos(t)), (a + B_0) * np.sin(t), z + 0 * t], -1)

    def flaeche(self, mb, mat, a, b, wohin, n=34):
        t = np.linspace(-T_E, T_E, n + 1); P = np.concatenate([self.kurve(a, t), self.kurve(b, t)]); r = np.stack([np.cos(t), -np.sin(t), 0 * t], 1); N = -r * wohin[0] + np.array([0, 0, wohin[1]]); mb.add(P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, flip_to=np.vstack([N, N]))          # wohin = (zum Fahrer hin, nach oben)

    def rahmen(self, wo, q, v, w=0.0):
        """Lokaler Rahmen (Ursprung, rechts, oben, Normale) aus Sicht des Fahrers auf Tafel oder Platte; v = 0 vorn/unten, 1 hinten/oben; w hebt
        ein ebenes Gerät der Breite w so weit, dass seine Ränder auf der gewölbten Tafel aufliegen."""
        a, b = {"tafel": ("tafel_u", "tafel_o"), "platte": ("kante", "platte")}[wo]; P = lambda q_, v_=v: self.kurve(a, self.t(q_)) + (self.kurve(b, self.t(q_)) - self.kurve(a, self.t(q_))) * v_; e = max(.03, w * .5); o = P(q); r = P(q - e) - P(q + e); r /= np.linalg.norm(r); u = P(q, 1.0) - P(q, 0.0); u = u - r * (u @ r); u /= np.linalg.norm(u); n = np.cross(r, u)
        if w: o = o + n * max(float((P(q + k * w / 2, k2) - o) @ n) for k in np.linspace(-1, 1, 7) for k2 in (.06, v, .94))
        return o, r, u, n


def _bildfeld(f, mb, mat, F, a, b, w, h, t):
    P = np.array([f.p(a - w / 2, b - h / 2, t), f.p(a + w / 2, b - h / 2, t), f.p(a + w / 2, b + h / 2, t), f.p(a - w / 2, b + h / 2, t)]); mb.add(P, [(0, 1, 2, 3)], mat, uvs=np.array([(F[0], F[1]), (F[2], F[1]), (F[2], F[3]), (F[0], F[3])]), normals=np.tile(f.n, (4, 1)), flip_to=np.tile(f.n, (4, 1)))


def _oval(f, mb, mat, a, b, w, h, d=.0016): r = min(w, h) / 2 * .96; extrude_2d(mb, mat, rrect(a - w / 2, b - h / 2, a + w / 2, b + h / 2, r, 5), d, plane_map(f.p(0, 0, 0), f.r, f.u, f.n))


def _kipptaster(f, mb, M, a, b, w=0.0):
    """Kipphebel auf rundem Sockel mit Metallring."""
    f.dreh(mb, M["silber"], a, b, [(.0225, 0.0), (.0220, .004), (.0170, .005)], 18); f.dreh(mb, M["innen_dunkel"], a, b, [(.0170, .004), (.0130, .010), (0, .012)], 16); Q = f.R @ bau.rot_x(w); add_box(mb, M["innen_dunkel"], (.0185, .0085, .040), f.p(a, b, .010) + Q @ np.array([0, 0, .018]), rot=Q)


def _kugelhebel(f, mb, M, a, b, l=.034, r=.0125, farbe="innen_dunkel"): f.dreh(mb, M["silber"], a, b, [(.0225, 0.0), (.0220, .004), (.0170, .005)], 18); f.dreh(mb, M["innen_dunkel"], a, b, [(.0170, .004), (.0110, .012), (.0050, .014), (.0045, l - r * .6)], 14); f.dreh(mb, M[farbe], a, b, [(0, l - r), (r * .7, l - r * .7), (r, l), (r * .7, l + r * .7), (0, l + r)], 14)


def _leuchttaster(f, mb, M, a, b, farbe="weiss", r=.0125): f.dreh(mb, M["silber"], a, b, [(r + .0055, 0.0), (r + .0050, .004), (r + .0005, .0045)], 18); f.dreh(mb, M[farbe], a, b, [(r, .003), (r * .97, .0055), (0, .0060)], 16)


def _klammer(f, mb, M, a, b): D = M["innen_dunkel"]; f.kasten(mb, D, a, b, .058, .030, .002, .020, r=.004); f.kasten(mb, D, a, b - .020, .050, .016, .003, .010); f.kasten(mb, M["edelstahl"], a, b + .004, .030, .004, .020, .0215)


def _fahrhebel(f, mb, M, keil=1):
    """Hebel mit Kugelknauf in einem Schlitz, daneben die weiße Doppelkeil-Skala (keil = Seite)."""
    D = M["innen_dunkel"]; f.kasten(mb, D, 0, 0, .046, .175, -.004, .004, r=.004); f.kasten(mb, M["fuge"], 0, 0, .016, .150, .003, .0045); tube(mb, D, np.array([f.p(0, .000, .0), f.p(0, .004, .050), f.p(0, .012, .092)]), .0095, 8); f.kasten(mb, D, 0, .001, .024, .034, .002, .030, r=.004); c = f.p(0, .016, .112); add_lathe(mb, D, [(0, -.024), (.014, -.0195), (.0225, -.008), (.0240, .002), (.0200, .013), (.011, .0205), (0, .023)], 18, mat4(f.R, c)); a = keil * .052; f.kasten(mb, D, a, 0, .040, .170, -.002, .0022)
    for s in (1, -1): P = np.array([f.p(a, .004 * s, .0028), f.p(a - .014, .080 * s, .0028), f.p(a + .014, .080 * s, .0028)]); mb.add(P, [(0, 1, 2)], M["weiss"], flip_to=np.tile(f.n, (3, 1)))


def pult(mb, bi, M, nr):
    P = Pult(); B, D, G = M["pult"], M["innen_dunkel"], M["innen_grau"]; im, F = geraetebild(nr); gm = bau.image_material(f"Pultgeraete {nr}", bau.image_from_pil(f"Pultgeraete_{nr}", im), rough=.42)
    for a, b, mat, w in (("sims", "grat", B, (0, 1)), ("grat", "lippe", B, (.1, 1)), ("lippe", "lippe_m", B, (1, .4)), ("lippe_m", "lippe_u", B, (1, -.4)), ("lippe_u", "tafel_o", D, (0, -1)), ("tafel_o", "tafel_u", B, (1, .6)), ("tafel_u", "platte", B, (1, 1)), ("platte", "kante", B, (0, 1)), ("kante", "kante_m", B, (1, .6)), ("kante_m", "kante_u", B, (1, -.4)), ("kante_u", "unten", D, (0, -1)), ("unten", "knie", G, (1, 0))): P.flaeche(mb, mat, a, b, w)
    c = Polygon([RING[k] for k in RING] + [(1.105, Z_FB)]).buffer(0); Q, Tr = bau.triangulate_2d(c)          # Stirnflächen der beiden Enden
    for e in (1, -1): V = np.stack([X(S_C - Q[:, 0] * math.cos(T_E)), e * (Q[:, 0] + B_0) * math.sin(T_E), Q[:, 1]], 1); mb.add(V, Tr.tolist(), B, flip_to=np.tile([-math.sin(T_E), e * math.cos(T_E) * .2, 0], (len(V), 1)))
    # Ablage zwischen Wulst und Scheibe, drei Luftauslässe mit je zwei Schlitzen, Kugeldüsen
    ze = RING["sims"][1]; t = np.linspace(T_E, -T_E, 41); inn = P.kurve("sims", t); se = S_C - RING["sims"][0] * math.cos(T_E); y = np.linspace(-1.02, 1.02, 23); K = {s: FL.KopfSeite(s) for s in (1, -1)}; sq = np.linspace(1.42, se, 12); rand = {s: np.array([K[s].place(np.array([X(q)]), np.array([ze]), -T + .006)[0][:2] for q in sq]) for s in (1, -1)}; vorn = [(X(P.scheibe(q)) + .010, q) for q in y if abs(q) < abs(np.interp(X(P.scheibe(q)), rand[1][::-1, 0], rand[1][::-1, 1])) + .0]; g = Polygon(vorn + [tuple(q) for q in rand[1]] + [tuple(q[:2]) for q in inn] + [tuple(q) for q in rand[-1][::-1]]).buffer(0); R.ebene_z(mb, B, g if g.geom_type == "Polygon" else max(g.geoms, key=lambda q: q.area), ze, 1)
    for s in (1, -1): a, b = sorted((s * (RING["sims"][0] + B_0) * math.sin(T_E), rand[s][-1][1])); R.ebene_x(mb, B, box(a, Z_FB, b, ze), X(se), -1)
    for i in (-1, 0, 1):
        y0, y1 = i * .425 - .205, i * .425 + .205; q = np.linspace(y0, y1, 6); a = np.array([[X(P.scheibe(v) + .012), v, ze + .010] for v in q]); b = np.array([[X(P.scheibe(v) + .175), v, ze + .022] for v in q]); V = np.vstack([a, b, b - [0, 0, .030]]); mb.add(V, [(j, j + 1, 7 + j, 6 + j) for j in range(5)] + [(6 + j, 7 + j, 13 + j, 12 + j) for j in range(5)], B, flip_to=np.vstack([np.tile([0, 0, 1.0], (12, 1)), np.tile([-1.0, 0, 0.3], (6, 1))])); [mb.add(np.array([a[j], b[j], b[j] - [0, 0, .03], a[j] - [0, 0, .03]]), [(0, 1, 2, 3)], B, flip_to=np.tile([0, w, 0.0], (4, 1))) for j, w in ((0, -1.0), (-1, 1.0))]
        for w in (-.098, .098): v = i * .425 + w; e = (P.scheibe(v + .05) - P.scheibe(v - .05)) / .1; m = np.array([X(P.scheibe(v) + .095), v, ze + .0168]); Q = bau.rot_z(math.atan(e)) @ rot_y(math.radians(4.2)); add_box(mb, D, (.030, .172, .004), m, rot=Q); add_box(mb, M["alu"], (.014, .150, .0010), m + [0, 0, .0024], rot=Q); [add_box(mb, D, (.016, .0030, .0012), m + Q @ np.array([0, h, .0026]), rot=Q) for h in np.linspace(-.066, .066, 9)]
    for s in (1, -1):
        for sd, yd in ((1.700, .735), (1.800, .885)): T_ = mat4(np.eye(3), (X(sd), s * yd, ze)); add_lathe(mb, D, [(.056, 0.0), (.054, .008), (.046, .010), (.043, .004)], 24, T_); add_lathe(mb, D, [(.043, .004), (.034, .013), (.018, .018), (0, .019)], 20, T_); [add_box(mb, M["fuge"], (.066 - .02 * abs(j), .005, .004), (X(sd), s * yd + j * .015, ze + .0165 - .003 * abs(j)), rot=bau.rot_z(.3 * s)) for j in (-1, 0, 1)]
    TF = lambda q, v=.50, w=0.0: Feld(P.rahmen("tafel", q, v, w)); L = lambda q, v, w=0.0: Feld(P.rahmen("platte", q, v, w)); bw, bh = .213, .160

    def geraet(q, k): f = TF(q, .50, .31); f.kasten(mb, D, 0, 0, *_GERAET, -.03, .010, r=.006); _bildfeld(f, mb, gm, F["geraet"], 0, 0, _GERAET[0] - .010, _GERAET[1] - .010, .0104); f.bild(mb, bi[k], -.008, 0, bw, bh, .0112)
    geraet(0.0, "fahren"); geraet(.465, "technik"); geraet(-.590, "ebula")
    # dunkle Streifen: Richtungsschalter mit Rundknopf, drei Leuchttaster, roter Taster mit Si-Leuchte
    f = TF(.232, .50, .12); f.kasten(mb, D, 0, 0, .112, .236, -.02, .004); f.dreh(mb, M["silber"], .010, .082, [(.018, .004), (.0165, .016), (0, .017)], 20); f.dreh(mb, M["edelstahl"], 0, .020, [(.021, .004), (.019, .010), (.010, .012), (.009, .034), (0, .036)], 18); tube(mb, M["edelstahl"], np.array([f.p(0, .020, .030), f.p(-.020, -.030, .052), f.p(-.042, -.088, .066)]), .0052, 8); tube(mb, M["edelstahl"], np.array([f.p(-.022, .036, .030), f.p(.022, .004, .030)]), .0065, 8)
    f = TF(.678, .50, .09); f.kasten(mb, D, 0, 0, .084, .232, -.02, .004); [_leuchttaster(f, mb, M, 0, b, "weiss", .0150) for b in (.078, .008, -.062)]
    f = TF(-.222, .50, .10); f.kasten(mb, D, 0, 0, .086, .236, -.02, .004); _leuchttaster(f, mb, M, 0, .078, "griff_rot", .0125); f.kasten(mb, D, 0, -.002, .034, .050, .004, .010); _bildfeld(f, mb, gm, F["si"], 0, -.002, .026, .038, .0104)
    f = TF(-.350, .50, .12)
    for b, n in ((.058, "mano_o"), (-.054, "mano_u")): f.dreh(mb, D, 0, b, [(.053, -.01), (.053, .016), (.047, .019), (.043, .013)], 28); f.dreh(mb, M["silber"], 0, b, [(.0475, .0186), (.045, .0200), (.0432, .0180)], 28); _bildfeld(f, mb, gm, F[n], 0, b, .062, .062, .0126); f.dreh(mb, M["innen_schwarz"], 0, b, [(.0445, .0122), (0, .0122)], 24)
    # Zugfunk links, Hinweisschild, Hörer mit Wendelschnur
    f = TF(.885, .53, .30); f.kasten(mb, D, 0, 0, *_FUNK, -.03, .010, r=.006); _bildfeld(f, mb, gm, F["funk"], 0, 0, _FUNK[0] - .010, _FUNK[1] - .010, .0104); f.bild(mb, bi["funk"], .034, .018, .186, .082, .0112); f = L(.865, .985); f = TF(.865, .055, .12); _bildfeld(f, mb, gm, F["hinweis"], 0, 0, .100, .027, .0015)
    f = TF(1.125, .52, .10); f.kasten(mb, D, 0, 0, .070, .225, -.02, .016, r=.010); f.kasten(mb, D, 0, 0, .044, .190, .040, .066, r=.010); [f.kasten(mb, D, 0, s * .082, .054, .056, .020, .060, r=.012) for s in (-1, 1)]; o = f.p(0, -.118, .030); w = np.linspace(0, 9 * 2 * math.pi, 64); tube(mb, D, np.stack([o[0] - .012 * np.linspace(0, 1, 64) + .011 * np.cos(w), o[1] + .011 * np.sin(w), o[2] - .42 * np.linspace(0, 1, 64)], 1), .0030, 4, caps=False)
    # Schalttafel rechts: Leuchttaster, kleine Anzeigen, Schlüsselschalter, Steckdose, vier Drehschalter
    f = TF(-1.000, .50, .34); f.kasten(mb, M["pult_hell"], 0, 0, *_TAFEL, -.03, .006, r=.004); _bildfeld(f, mb, gm, F["tafel"], 0, 0, _TAFEL[0] - .006, _TAFEL[1] - .006, .0064); f.o = f.o + f.n * .0064; [_leuchttaster(f, mb, M, a, .084, "weiss", .0130) for a in (-.135, -.084, -.033)]; [f.kasten(mb, M["weiss"], a, .041, .017, .015, 0, .005) for a in (-.110, -.084, -.058)]; [_leuchttaster(f, mb, M, a, -.002, "weiss", .0130) for a in (-.135, -.084, -.033)]; [_leuchttaster(f, mb, M, a, -.070, "weiss", .0130) for a in (-.135, -.033)]; _leuchttaster(f, mb, M, .038, .085, "weiss", .0130)
    for b, w in ((.036, .5), (-.016, -.5)): f.dreh(mb, M["silber"], .038, b, [(.0185, 0), (.0180, .006), (.0140, .007)], 18); f.drehschalter(mb, M, .038, b, w)
    f.dreh(mb, M["silber"], .038, -.076, [(.0215, 0), (.0205, .010), (0, .012)], 20); [f.drehschalter(mb, M, .122, b, w) for b, w in ((.078, .9), (.026, .6), (-.028, 0.0), (-.082, -.6))]
    # Platte: Fahr-/Bremshebel links der Mitte, Bremshebel rechts, Bedienteile in dunklen ovalen Feldern entlang der Tafel
    V = M["pult_dunkel"]; f = L(.350, .50); _fahrhebel(f, mb, M, 1); f = L(-.455, .50); _fahrhebel(f, mb, M, -1); f = L(.865, .74); _oval(f, mb, V, 0, 0, .215, .070); _leuchttaster(f, mb, M, -.070, 0, "silber", .0140); _kipptaster(f, mb, M, 0, .002, .25); _kugelhebel(f, mb, M, .068, .002)
    f = L(.560, .82); _oval(f, mb, V, 0, 0, .140, .066); [_kipptaster(f, mb, M, a, 0, .2) for a in (-.036, .036)]; f = L(.560, .46); _oval(f, mb, V, 0, 0, .066, .056); _leuchttaster(f, mb, M, 0, 0, "silber", .0140); f = L(.205, .86); _oval(f, mb, V, 0, 0, .066, .062); _kipptaster(f, mb, M, 0, 0, .2)
    f = L(-.055, .87); _oval(f, mb, V, 0, 0, .290, .062); [_kipptaster(f, mb, M, a, 0, w) for a, w in ((-.108, .2), (-.036, .2), (.108, .2))]; _kugelhebel(f, mb, M, .036, 0, .036, .0150); _klammer(L(.115, .70), mb, M, 0, 0); _klammer(L(-.300, .70), mb, M, 0, 0); f = L(-.100, .36); _bildfeld(f, mb, gm, F["blatt"], 0, .010, .210, .270, .0030)
    f = L(-.545, .90); _oval(f, mb, V, 0, 0, .125, .052); [_leuchttaster(f, mb, M, a, 0, "weiss", .0145) for a in (-.032, .032)]; f = L(-.735, .72); extrude_2d(mb, V, bau.smooth_poly([(-.100, -.075), (.100, -.075), (.100, -.030), (.034, .078), (-.034, .078), (-.100, -.030)], .026, 4), .0016, plane_map(f.p(0, 0, 0), f.r, f.u, f.n)); f.kasten(mb, D, 0, .040, .032, .056, .001, .006); [f.kasten(mb, M["silber"], 0, .040 + s * .013, .024, .021, .005, .009) for s in (-1, 1)]; [_leuchttaster(f, mb, M, a, -.048, c, .0140) for a, c in ((-.062, "silber"), (0, "gelb_hell"), (.062, "silber"))]
    f = L(-.955, .84); _oval(f, mb, V, 0, 0, .180, .058); f.dreh(mb, M["silber"], -.058, 0, [(.0190, 0), (.0180, .010), (0, .012)], 18); f.drehschalter(mb, M, 0, 0, .8); _leuchttaster(f, mb, M, .058, 0, "griff_rot", .0125); f = L(-1.060, .20); f.drehschalter(mb, M, 0, 0, .3)
    # Schwanenhalsmikrofon vor der EBuLa
    f = L(-.785, .97); c = [f.p(0, 0, .0), f.p(-.005, .0, .120), f.p(-.050, -.050, .235), f.p(-.110, -.150, .255)]; f.dreh(mb, D, 0, 0, [(.020, 0), (.018, .012), (.007, .018)], 16); tube(mb, D, fillet_path([tuple(q) for q in c], .07, 4), .0050, 8); e = c[-1] - c[-2]; e = e / np.linalg.norm(e); add_lathe(mb, D, [(.006, -.012), (.011, -.004), (.0135, .012), (.0135, .036), (.009, .046), (0, .049)], 14, mat4(bau.frame_from_axis(e), c[-1]))
    add_lathe(mb, G, [(0, .004), (.085, .004), (.105, .300), (.112, .302), (.112, .310), (.100, .310), (.082, .030), (0, .030)], 20, mat4(np.eye(3), (X(2.50), .930, Z_FB))); notaus(mb, M, np.array([X(2.300), 1.228, 2.322])); add_box(mb, M["riffelblech"], (.34, .66, .020), (X(2.14), 0, Z_FB + .085), rot=rot_y(math.radians(-20)), r=.004); add_box(mb, D, (.24, .15, .020), (X(2.15), -.02, Z_FB + .110), rot=rot_y(math.radians(-24)), r=.006); add_box(mb, D, (.30, .64, .06), (X(2.08), 0, Z_FB + .040), r=.006); return gm, F          # Fußstütze mit Sifa-Pedal


def notaus(mb, M, o):
    """Not-Aus-Pilz auf gerundetem Sockel in Pultfarbe (Merkblatt 442, Foto Führerstand)."""
    q = [(.074, -.110), (.066, -.040), (.056, .040), (.052, .100), (.047, .116), (.036, .126), (0, .130)]; add_lathe(mb, M["pult"], q, 24, mat4(np.diag([1.25, 1.0, 1.0]), o)); add_lathe(mb, M["alu"], [(.036, .126), (.036, .136), (.030, .140)], 24, mat4(np.eye(3), o)); add_lathe(mb, M["griff_rot"], [(.030, .138), (.040, .146), (.041, .154), (.036, .161), (0, .163)], 24, mat4(np.eye(3), o))
    for k in range(3):          # weiße Drehpfeile
        a = np.linspace(0, math.radians(80), 7) + k * 2 * math.pi / 3; P = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(7, h)], 1) for r, h in ((.020, .1636), (.026, .1630))]) + o; mb.add(P, [(i, i + 1, 8 + i, 7 + i) for i in range(6)], M["weiss"], flip_to=np.tile([0, 0, 1.0], (14, 1))); e = a[-1]; s = np.array([[.0160 * math.cos(e), .0160 * math.sin(e), .1640], [.0300 * math.cos(e), .0300 * math.sin(e), .1630], [.0230 * math.cos(e + .42), .0230 * math.sin(e + .42), .1636]]) + o; mb.add(s, [(0, 1, 2)], M["weiss"], flip_to=np.tile([0, 0, 1.0], (3, 1)))


# ======================================================================= Raum
def _tuer(): return WA.fst_polygon()


def _rand_s(z): return np.interp(z, ZB, SB)


def _verkleidung(mb, surf, geom, mat, ga, gb, off=-T, h=.13):
    """Innenverkleidung auf der Kopfkarte. Die Normalen kommen aus weiter Schrittweite, damit sich Knick und Wulst der Außenhaut innen nicht
    als Schatten abzeichnen; an der A-Säule wird einseitig gerechnet."""
    uv, tr = bau.tessellate(geom, ga, gb); u, v = uv[:, 0], uv[:, 1]; seite = isinstance(surf, FL.KopfSeite)

    def ort(a, b):
        if seite: a = np.minimum(a, X(_rand_s(b)) - .004)
        else: g = FORM.y_seite(_rand_s(b), b) - .004; a = np.clip(a, -g, g)
        return surf.surface(a, b)
    b0, b1 = np.maximum(v - h, .95), np.minimum(v + h, 3.36); n = np.cross(ort(u + h, v) - ort(u - h, v), ort(u, b1) - ort(u, b0)); n /= np.linalg.norm(n, axis=1)[:, None]; P = surf.surface(u, v); N = surf.normal(u, v); n *= np.sign((n * (np.array([0, surf.side, 0]) if seite else np.array([1.0, 0, 0]))).sum(1))[:, None]; mb.add(P + N * off, tr.tolist(), mat, normals=-n, flip_to=-n)


def raum(mb, li, M, rollo, gm, F):
    """Seiten- und Frontverkleidung entlang der Kopfhaut, Decke, Boden mit Trittmulden, Schränke, Schalttafel, Rollo."""
    wd, dk, g = M["tf_wand"], M["innen_dunkel"], M["innen_grau"]; ga, gb = np.arange(7.6, 11.4, .15), np.arange(1.0, 3.4, .15)
    for s in (1, -1):
        K = FL.KopfSeite(s); p = [(X(S_RW + .01), .98), (X(S_RW + .01), Z_LEISTE), (X(S_AN + .060), Z_LEISTE), (X(S_AN + .060), 3.360)] + [(X(a), z) for a, z in zip(SB[::-1], ZB[::-1])]; h = Polygon(p).buffer(0).difference(_tuer()); _verkleidung(mb, K, h, wd, ga, gb); q = np.linspace(S_RW, S_AN, 25); tube(mb, wd, K.place(X(q), np.full(25, Z_LEISTE), -T - .002), .013, 6)          # Leiste am Übergang zur Decke
        for sf in (2.700, 3.880): FL.flaeche(mb, K, box(X(sf) - .003, 1.25, X(sf) + .003, Z_LEISTE), M["innen_fuge"], ga, gb, off=-T - .001, innen=True)          # senkrechte Fugen
        for sf, z in ((2.780, 2.200), (2.780, 2.860), (3.800, 1.600), (3.800, 2.300), (3.800, 2.860)): q, n = K.place(np.array([X(sf)]), np.array([z]), -T)[0], -K.normal(np.array([X(sf)]), np.array([z]))[0]; add_lathe(mb, M["weiss"], [(0, .003), (.012, .0028), (.015, 0.0)], 14, mat4(bau.frame_from_axis(n), q), smooth=False)          # weiße Stopfen
        zz = np.linspace(2.27, 3.34, 20); tube(mb, wd, K.place(X(np.interp(zz, ZB, SB)), zz, -T - .003), .016, 8)          # gerundete Kante der hellen A-Säule
        zz = np.linspace(2.300, 3.300, 16); ls = np.interp(zz, ZB, SB) + .300; tube(mb, M["innen_schwarz"], K.place(X(ls), zz, -T - .0045), .0065, 5)          # schwarze Fuge neben der A-Säule (Pressefoto)
        for z, d_ in ((2.42, .10), (2.42, .24), (2.86, .16), (2.86, .42), (3.02, .36)): sf = float(np.interp(z, ZB, SB)) + d_; q, n = K.place(np.array([X(sf)]), np.array([z]), -T - .003)[0], -K.normal(np.array([X(sf)]), np.array([z]))[0]; add_lathe(mb, g, [(0, .0032), (.010, .0028), (.0125, 0.0)], 12, mat4(bau.frame_from_axis(n), q), smooth=False)          # graue Stopfen
        if s < 0:          # Schilder an der rechten Seitenwand
            for k, z, b_, h_ in (("vmax", 2.700, .150, .044), ("raum", 2.625, .115, .029)): xs = X(2.330); q, n = K.place(np.array([xs]), np.array([z]), -T)[0], -K.normal(np.array([xs]), np.array([z]))[0]; r = np.cross(np.array([0, 0, 1.0]), n); r /= np.linalg.norm(r); _bildfeld(Feld((q, r, np.cross(n, r), n)), mb, gm, F[k], 0, 0, b_, h_, .0030)
        q = K.place(np.array([X(3.70)]), np.array([2.30]), -T)[0]; R.handlauf(mb, dict(M, edelstahl=M["edelstahl"]), [(q[0], q[1], 1.75), (q[0], q[1] - s * .06, 1.75), (q[0], q[1] - s * .10, 2.55), (q[0], q[1] - s * .035, 2.55)], .014, ecke=.03)
    zz = np.linspace(2.27, 3.35, 23); yy = np.array([float(FORM.y_seite(np.array(np.interp(z, ZB, SB)), np.array(z))) for z in zz]) + .004; rand = Polygon([(a, z) for a, z in zip(yy, zz)] + [(-a, z) for a, z in zip(yy[::-1], zz[::-1])]).buffer(0); sch = KF.SICHT.buffer(.008); _verkleidung(mb, KV, rand.difference(sch), wd, np.arange(-1.35, 1.36, .13), gb); FL.laibung(mb, KV, sch, T - .052, dk, step=.06, off0=-.052)
    # Kasten der Zugzielanzeige über der Scheibe
    y = np.linspace(-1.0, 1.0, 17); sv = XV - KV.place(y, np.full(17, 3.215), -T)[:, 0]; Q = np.concatenate([np.stack([X(sv), y, np.full(17, 3.215)], 1), np.stack([np.full(17, X(S_AN)), y * 1.22, np.full(17, 3.205)], 1)]); mb.add(Q, [(i, i + 1, 18 + i, 17 + i) for i in range(16)], g, flip_to=np.tile([0, 0, -1.0], (34, 1))); ebene = RA.FST.umriss(3.200); R.ebene_x(mb, g, ebene, X(S_AN), -1)
    # Decke mit Leuchten und Lautsprecher
    dp = np.array(RA.FST.linie); k = np.argsort(dp[:, 1]); dp = np.vstack([[np.interp(Z_LEISTE - .004, dp[k, 1], dp[k, 0]), Z_LEISTE - .004], dp[dp[:, 1] > Z_LEISTE + .004]])
    for s in (1, -1): RA.flaeche_glatt(mb, M["innen_decke"], dp, X(S_RW), X(S_AN), s, (0, 1.6))
    for q in (2.92, 3.72): add_box(mb, g, (.30, .30, .016), (X(q), 0, Z_DECKE - .012), r=.005, seg=1); add_box(li, M["licht_fst"], (.26, .26, .006), (X(q), 0, Z_DECKE - .022))
    add_lathe(mb, g, [(0.0, .004), (.075, .003), (.082, 0.0)], 20, mat4(np.column_stack([[1, 0, 0], [0, -1, 0], [0, 0, -1.0]]), (X(3.32), 0, Z_DECKE - .003)), smooth=False)
    # Boden mit Trittmulden an den Türen
    a, b, c, _ = MA.FST_TUER; ti = 1.120; mulden = [box(X(b), ti, X(a), 1.60), box(X(b), -1.60, X(a), -ti)]; q = np.linspace(S_RW + .02, 1.75, 12); u = np.minimum(1.40, FL.y_wand(q, Z_FB, True) - .045); R.boden(mb, M, Polygon([(X(e), v) for e, v in zip(q, u)] + [(X(e), -v) for e, v in zip(q[::-1], u[::-1])]).difference(mulden[0]).difference(mulden[1]), Z_FB, "boden_dunkel")
    for s in (1, -1):
        zt = c + .020; R.boden(mb, M, box(X(b), *sorted((s * ti, s * 1.36))[:1], X(a), sorted((s * ti, s * 1.36))[1]), zt, "boden_dunkel"); R.senkrecht(mb, g, [(X(b), s * ti), (X(a), s * ti)], zt, Z_FB, (X((a + b) / 2), s * 9)); [R.senkrecht(mb, g, [(X(q), s * ti), (X(q), s * 1.36)], zt, Z_FB, (X((a + b) / 2), s * 1.3)) for q in (a, b)]; add_box(mb, M["innen_kante"], (b - a, .035, .004), (X((a + b) / 2), s * (ti - .017), Z_FB + .002))
    schraenke(mb, M)
    # Rollo nach Foto: helle Bahn, dunkle Fallstange mit rundem Aufkleber
    V = lambda z, o=-.100: KV.place(np.array([0.0]), np.array([z]), o)[0]; p = [V(3.175), V(rollo + .082), V(rollo)]; cylinder(mb, M["alu"], (p[0][0], -.74, p[0][2]), (p[0][0], .74, p[0][2]), .022, 14)
    for (q, r), mat in zip(((p[0], p[1]), (p[1], p[2])), ("rollo", "pult_hell")):
        W = np.array([[q[0], -.690, q[2]], [q[0], .690, q[2]], [r[0], .690, r[2]], [r[0], -.690, r[2]]]); n = np.cross(W[1] - W[0], W[2] - W[1]); n /= np.linalg.norm(n); n = n if n[0] > 0 else -n
        for e in (1, -1): mb.add(W + n * e * .0015, [(0, 1, 2, 3)], M[mat], flip_to=np.tile(n * e, (4, 1)))
    cylinder(mb, M["pult_hell"], (p[2][0], -.70, p[2][2]), (p[2][0], .70, p[2][2]), .010, 10); q = (p[1] + p[2]) / 2 + n * .002; [add_lathe(mb, M[f], [(r, h), (0, h)], 20, mat4(bau.frame_from_axis(n), q)) for r, h, f in ((.020, .0006, "griff_rot"), (.011, .0012, "weiss"))]


def schraenke(mb, M):
    """Schränke beiderseits der Rückwandtür; rechts die Schalttafel nach dem Merkblattfoto, links Klappsitz und Feuerlöscher."""
    wd, g = M["tf_schrank"], M["innen_grau"]; t = .440; xf = X(S_RW) + t; zo = 3.10
    for s in (1, -1):
        q = RA.querschnitt(s, .400, Z_FB, RA.FST, .012, zo); extrude_2d(mb, wd, q, t, plane_map((X(S_RW), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); lo, hi = sorted((s * .420, s * 1.215)); ra = box(lo, Z_FB + .06, hi, zo - .10); R.ebene_x(mb, M["fuge"], ra.difference(ra.buffer(-.004)), xf + .0008, 1); [cylinder(mb, M["edelstahl"], (xf, s * .455, z), (xf + .007, s * .455, z), .012, 12) for z in (1.62, 2.86)]
    c = np.array([xf, -.815, 2.330]); f = Feld((c, np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), np.array([1.0, 0, 0]))); w, h = TAFEL_B, TAFEL_H          # von vorn gesehen liegt rechts bei +y
    for a, b, bw, bh in ((0, h / 2 + .018, w + .072, .036), (0, -h / 2 - .018, w + .072, .036), (w / 2 + .018, 0, .036, h), (-w / 2 - .018, 0, .036, h)): f.kasten(mb, wd, a, b, bw, bh, -.002, .014, r=.004)
    f.bild(mb, bau.image_material("Schalttafel Fst", bau.image_from_pil("Schalttafel_Fst", tafelbild()), rough=.45), 0, 0, w, h, .004); S, Z = _SP, _ZE; D = M["innen_schwarz"]
    dreh = lambda a, b, q: (f.dreh(mb, M["alu"], a, b, [(.0215, .004), (.021, .010), (.017, .011)], 20), f.dreh(mb, D, a, b, [(.0165, .010), (.016, .022), (0, .023)], 18), add_box(mb, D, (.010, .032, .014), f.p(a, b, .028), rot=f.R @ rot_z(q), r=.003, seg=1), add_box(mb, M["weiss"], (.0022, .012, .001), f.p(a, b, .0356) + f.R @ rot_z(q) @ np.array([0, .009, 0]), rot=f.R @ rot_z(q)))
    plomb = lambda a, b: (f.dreh(mb, M["alu"], a, b, [(.0240, .004), (.0235, .012), (0, .0125)], 20), add_box(mb, D, (.008, .026, .010), f.p(a, b, .0165), rot=f.R, r=.003, seg=1), [f.dreh(mb, M["edelstahl"], a, b + v, [(.005, .012), (.004, .018), (0, .019)], 8) for v in (-.028, .028)])
    stopf = lambda a, b: f.dreh(mb, D, a, b, [(.0205, .004), (.0195, .0070), (0, .0076)], 20)
    [plomb(S[i], Z[j]) for i, j in ((0, 0), (1, 0), (0, 1), (1, 1))]; f.dreh(mb, M["edelstahl"], S[2] + .010, Z[0], [(.0145, .004), (.0140, .013), (.009, .015)], 6); f.dreh(mb, D, S[2] + .010, Z[0], [(.009, .0145), (0, .0125)], 12); dreh(S[2], Z[1], math.radians(38)); dreh(S[4], Z[1], 0.0); f.dreh(mb, M["alu"], S[3], Z[1], [(.0215, .004), (.021, .011), (.0165, .012)], 20); f.dreh(mb, M["griff_rot"], S[3], Z[1], [(.0160, .011), (.0150, .0165), (0, .0172)], 18)
    [stopf(S[i], Z[2]) for i in (0, 2, 3, 4)]; dreh(S[1], Z[2], math.radians(38)); dreh(S[0], Z[3], math.radians(-38)); dreh(S[1], Z[3], math.radians(-38)); [stopf(S[i], Z[3]) for i in (2, 4)]; [f.dreh(mb, M["edelstahl"], S[3] + v, Z[3], [(.0095, .004), (.0085, .012), (.005, .013), (.0045, .021), (0, .022)], 12) for v in (-.019, .019)]
    T_ = np.eye(4); T_[:3, 3] = (xf + .003, .760, Z_FB); mb.extend(SH.klappsitz(M, .440), T_); add_lathe(mb, M["griff_rot"], [(0, 0), (.060, 0), (.066, .012), (.066, .360), (.048, .400), (.022, .420), (0, .440)], 16, mat4(np.eye(3), (xf + .080, -.560, Z_FB + .04))); add_box(mb, M["innen_schwarz"], (.03, .10, .036), (xf + .080, -.560, Z_FB + .49), r=.006, seg=1); [add_box(mb, M["innen_schwarz"], (.026, .142, .020), (xf + .012, -.560, Z_FB + z)) for z in (.14, .34)]
    v = np.array([xf, .800, 2.62]); add_box(mb, M["innen_schwarz"], (.090, .250, .180), v + [.045, 0, 0], r=.012); [add_box(mb, M["weiss"], (.002, *q), v + [.0905, 0, 0]) for q in ((.080, .026), (.026, .080))]          # Verbandkasten


def baue_fuehrerstand(w, M, name, ka):
    E = FH.eigene_stoffe(M); E["sitz_grau"] = E["innen_grau"]; E["pult_dunkel"] = M["pult_dunkel"]; E["gelb_hell"] = M["gelb_hell"]; L = MT.LICHTER; B = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=.18, emit_strength=L[n][1])
    bi = dict(fahren=B("Licht_Anzeige_Tacho", fahrbild()), ebula=B("Licht_Anzeige_EBuLa", ebulabild(MA.ZIELE[0])), technik=B("Licht_Anzeige_Technik", technikbild(w.nummer)), funk=B("Licht_Anzeige_Zugfunk", funkbild(w.nummer)))
    mb, li, s = MeshBuilder(), MeshBuilder(), MeshBuilder(); gm, F = pult(mb, bi, E, 2 if w.erste else 1); sitz612(s, E, -2.720, 0.0); T_ = np.eye(4); T_[:3, 3] = (XV - MA6.X_K, 0, Z_FB - Z6); mb.extend(s, T_); raum(mb, li, E, 2.905 if w.erste else 2.815, gm, F)          # Rollo wie auf den Fotos: 442 769 höher, 442 270 tiefer
    mb.build(name + "_Fuehrerstand", None, ka); li.build(name + "_Licht_Fuehrerstand", None, ka); print(f"  Führerstand {name}: {SH.flaechen(mb)} Dreiecke", flush=True)
