"""Führerstand des Talent 2. Raum und Scheiben folgen der Kopfform; Boden 1,25 m (Augenhöhe des Fahrplatzes im Foto 442 769 rund
2,55 m, Platz in Wagenmitte), Rollo mit dunkler Fallstange nach Foto 442 270. Aus den Merkblättern der DB: dunkelblaues Pult mit
Not-Aus-Pilz auf einem Sockel an der linken Wand, helle Wandverkleidung mit senkrechten Fugen, Schalttafel im Schrank der
Rückwand (Batteriespannung, PZB-Störschalter, energieoptimiert abgestellt, Batterie). Drei Bildschirme, PZB-Taster ganz links und
der gemeinsame Fahr-/Bremshebel stehen in Beschreibungen; die genaue Lage der übrigen Bedienteile ist angenommen (README).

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
from fuehrerstand612 import Feld, ebulabild, sitz as sitz612, MA as MA6, Z_FB as Z6

Z_FB = MA.Z_HF
S_RW = 4.450                   # Rückwand (Führerstandsseite)
S_AN = 2.340                   # Rückseite des Anzeigekastens, Beginn der Decke
T = RA.T
KV = FL.KopfVorn()
X = lambda s: XV - s
_d = lambda y: np.interp(np.abs(y), [0, .50, .60, 1.00, 1.30], [0, 0, .020, .390, .520])          # Seitenpulte ziehen sich um den Platz
_f = lambda px, fett=True: IB.font(BS.INTER + ("SemiBold" if fett else "Regular") + ".otf", px)
ZB = np.array([0.98, 2.00, 2.20, 2.30, 2.40, 2.60, 2.80, 3.00, 3.20, 3.36]); SB = np.array([1.30, 1.32, 1.36, 1.40, 1.46, 1.62, 1.78, 1.95, 2.12, 2.26])          # Stoß Front-/Seitenverkleidung


# ======================================================================= Bildschirme
def fahrbild(w=640, h=480):
    """Tachometer bis 180 km/h mit blauem Dreieck für die Sollgeschwindigkeit, darunter die Leuchtmelder der PZB."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (6, 8, 11)); d = ImageDraw.Draw(im); W, D = (238, 240, 238), (86, 94, 102); c, m, r = 250 * k, 196 * k, 178 * k; a = lambda v: math.radians(225 - 1.5 * v); P = lambda v, q: (c + r * q * math.cos(a(v)), m - r * q * math.sin(a(v)))
    d.ellipse((c - r, m - r, c + r, m + r), outline=D, width=4)
    for v in range(0, 181, 5): g = v % 20 == 0; d.line([P(v, .85 if g else .90 if v % 10 == 0 else .935), P(v, .98)], fill=(236, 70, 48) if v > 160 else W, width=9 if g else 5)
    for v in range(0, 181, 20): d.text(P(v, .70), str(v), font=_f(42), fill=W, anchor="mm")
    v = 0; n = (math.sin(a(v)), math.cos(a(v))); d.polygon([P(v, .82), (c + 14 * n[0], m + 14 * n[1]), (c - 14 * n[0], m - 14 * n[1])], fill=W); d.ellipse((c - 70, m - 70, c + 70, m + 70), fill=(216, 219, 220)); d.text((c, m), "0", font=_f(78), fill=(10, 12, 16), anchor="mm"); d.text((c, m + r * .60), "km/h", font=_f(32, False), fill=(166, 174, 180), anchor="mm"); q = 140; e = .030; d.polygon([P(q, 1.0), P(q - 1.6, 1.09), P(q + 1.6, 1.09)], fill=(60, 130, 255))
    x = 548 * k; d.rectangle((x - 34, 40 * k, x + 34, 330 * k), outline=D, width=3); d.line((x - 44, 185 * k, x + 44, 185 * k), fill=W, width=4); d.rectangle((x - 30, 185 * k, x + 30, 236 * k), fill=(240, 176, 40)); [d.text((x + 52, z * k), t, font=_f(26, False), fill=(166, 174, 180), anchor="lm") for z, t in ((44, "Zug"), (326, "Brems"))]
    L = [("85", (60, 124, 255), 1), ("70", (60, 124, 255), 0), ("55", (60, 124, 255), 0), ("Befehl 40", W, 0), ("1000 Hz", (255, 200, 40), 0), ("500 Hz", (255, 66, 52), 0), ("Sifa", W, 0), ("Türen", (76, 214, 110), 1)]
    for i, (t, f, an) in enumerate(L): x0, y0 = (14 + i * 77) * k, 400 * k; d.rounded_rectangle((x0, y0, x0 + 73 * k, y0 + 62 * k), 9, fill=f if an else tuple(int(q * .16 + 8) for q in f), outline=(64, 70, 78), width=3); d.text((x0 + 36.5 * k, y0 + 31 * k), t, font=_f(44 if len(t) < 3 else 28), fill=(8, 10, 14) if an else tuple(int(q * .62) for q in f), anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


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


# ======================================================================= Pult
class Pult:
    """Flächen des Pults als Kurven über y; Instrumente sitzen in lokalen Rahmen auf Tafel oder Platte."""

    def __init__(self): y = np.linspace(-1.20, 1.20, 41); ss = XV - KV.place(y, np.full(41, 2.285), -T)[:, 0]; self.scheibe = lambda q: np.interp(q, y, ss)

    def kurve(self, k, y):
        y = np.asarray(y, float); b = np.clip(np.abs(y) / 1.2, 0, 1.1) ** 2; d = _d(y)
        s, z = {"scheibe": (self.scheibe(y), 2.282 + 0 * y), "mitte": (1.500 + .36 * d, 2.338 - .022 * b), "grat": (1.730 + .66 * d, 2.366 - .030 * b), "lippe": (1.764 + .66 * d, 2.352 - .030 * b), "lippe_u": (1.760 + .66 * d, 2.332 - .030 * b), "tafel_o": (1.700 + .70 * d, 2.318 - .030 * b), "tafel_u": (1.930 + d, 2.092 + 0 * y), "platte": (2.300 + .92 * d, 2.028 + 0 * y), "kante": (2.314 + .92 * d, 2.012 + 0 * y), "kante_u": (2.298 + .92 * d, 1.984 + 0 * y), "unten": (2.060 + d, 1.958 + 0 * y), "knie": (1.850 + .5 * d, Z_FB + 0 * y)}[k]
        return np.stack([-(s + 0 * y), y, z + 0 * y], -1)

    def flaeche(self, mb, mat, a, b, ya, yb, wohin, n=36):
        t = np.linspace(-1, 1, n + 1); P = np.concatenate([self.kurve(a, t * ya), self.kurve(b, t * yb)]) + [XV, 0, 0]; mb.add(P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, flip_to=np.tile(np.array(wohin, float), (len(P), 1)))

    def rahmen(self, flaeche, y, t, w=0.0):
        """Lokaler Rahmen (Ursprung, rechts, oben, Normale) aus Sicht des Fahrers; t = 0 vorne/unten, 1 oben; w hebt das Modul über die Wölbung."""
        a, b = {"tafel": ("tafel_u", "tafel_o"), "platte": ("platte", "tafel_u"), "haube": ("grat", "mitte")}[flaeche]; P = lambda q, v=t: self.kurve(a, q) + (self.kurve(b, q) - self.kurve(a, q)) * v; e = max(.05, w * .5); o = P(y); r = P(y - e) - P(y + e); r /= np.linalg.norm(r); u = self.kurve(b, y) - self.kurve(a, y); u = u - r * (u @ r); u /= np.linalg.norm(u); n = np.cross(r, u)
        if w: o = o + n * max(float((P(y + k * w / 2, v) - o) @ n) for k in np.linspace(-1, 1, 9) for v in (max(0, t - .45), t, min(1, t + .45)))
        return o + [XV, 0, 0], r, u, n


def pult(mb, bi, M):
    P = Pult(); B, G, D = M["pult"], M["pult_hell"], M["innen_dunkel"]
    for a, b, ya, yb, mat, w in (("scheibe", "mitte", 1.13, 1.25, B, (0, 0, 1)), ("mitte", "grat", 1.25, 1.34, B, (0, 0, 1)), ("grat", "lippe", 1.34, 1.34, B, (-.5, 0, 1)), ("lippe", "lippe_u", 1.34, 1.34, B, (-1, 0, 0)), ("lippe_u", "tafel_o", 1.34, 1.34, D, (0, 0, -1)), ("tafel_o", "tafel_u", 1.34, 1.385, G, (-1, 0, 1)), ("tafel_u", "platte", 1.385, 1.40, B, (0, 0, 1)), ("platte", "kante", 1.40, 1.40, B, (-1, 0, 1)), ("kante", "kante_u", 1.40, 1.40, B, (-1, 0, 0)), ("kante_u", "unten", 1.40, 1.40, D, (0, 0, -1)), ("unten", "knie", 1.40, 1.385, M["innen_grau"], (-1, 0, 0))): P.flaeche(mb, mat, a, b, ya, yb, w)
    for y in np.linspace(-.66, .66, 23): q = P.kurve("scheibe", y) + (P.kurve("mitte", y) - P.kurve("scheibe", y)) * .35; add_box(mb, D, (.060, .042, .003), q + [XV, 0, .0025], rot=rot_y(math.radians(12)))          # Defrosterschlitze
    F = lambda fl, y, t, w=0.0: Feld(P.rahmen(fl, y, t, w))
    # Tafel: links EBuLa, Mitte Geschwindigkeit, rechts Leittechnik
    for y, k, tasten in ((.300, "ebula", 8), (0.0, "fahren", 0), (-.300, "technik", 0)): f = F("tafel", y, .50, .26); f.schirm(mb, M, bi[k], 0, .004 if tasten else 0, .228, .171, tasten)
    f = F("tafel", .640, .52, .26); f.kasten(mb, D, 0, 0, .270, .225, -.02, .003, r=.004); f.manometer(mb, M, -.066, .034, [(.50, "fuge", .034), (.94, "griff_rot", .034)]); f.manometer(mb, M, .066, .034, [(.0, "fuge", .034)]); [f.taster(mb, M, -.090 + i * .045, -.074, c, .010) for i, c in enumerate(("weiss", "gelb", "taster_gruen", "innen_dunkel", "weiss"))]
    f = F("tafel", .945, .52, .22); f.kasten(mb, D, 0, 0, .215, .225, -.03, .003, r=.004)          # PZB-Taster ganz links: Befehl, Frei, Wachsam
    for i, c in enumerate(("weiss", "gelb", "gelb")): f.kasten(mb, M["innen_schwarz"], -.062 + i * .062, .030, .050, .050, .002, .012, r=.004); f.kasten(mb, M[c], -.062 + i * .062, .030, .036, .036, .010, .018, r=.004); f.kasten(mb, M["weiss"], -.062 + i * .062, .066, .040, .010, .002, .0036)
    for i in range(3): f.drehschalter(mb, M, -.062 + i * .062, -.055, math.radians((-35, 0, 35)[i]))
    f = F("tafel", -.640, .52, .26); f.kasten(mb, D, 0, 0, .270, .225, -.02, .003, r=.004)
    for i in range(8): f.drehschalter(mb, M, -.096 + (i % 4) * .064, .066 - (i // 4) * .066, math.radians((-35, 35, 0, 0, 90, 0, -35, 0)[i]))
    for i in range(5): f.taster(mb, M, -.096 + i * .048, -.074, ("weiss", "gelb", "innen_dunkel", "taster_gruen", "griff_rot")[i], .010)
    f = F("tafel", -.945, .52, .22); f.schirm(mb, M, bi["funk"], 0, .012, .168, .126, 6)          # Zugfunk
    # Platte: Fahr-/Bremshebel rechts, indirekte Bremse und Tempomat links, Tasterfelder, Unterlage, Mikrofon, Hörer
    f = F("platte", -.385, .50); f.kasten(mb, D, 0, 0, .110, .250, -.01, .010, r=.006); f.kasten(mb, M["fuge"], 0, 0, .020, .205, .009, .0115); tube(mb, M["edelstahl"], np.array([f.p(0, .030, 0), f.p(0, .012, .118)]), .0085, 10); q = f.p(0, .010, .128); cylinder(mb, M["innen_dunkel"], q - f.r * .052, q + f.r * .052, .0175, 14); add_box(mb, M["innen_dunkel"], (.044, .032, .042), q - f.n * .014, rot=f.R, r=.008); [f.kasten(mb, M["weiss"], .042, -.095 + .032 * k, .016 if k in (3, 6) else .010, .0022, .010, .0108) for k in range(7)]; f.taster(mb, M, -.030, .108, "griff_rot", .008)
    f = F("platte", .385, .50); f.kasten(mb, D, 0, 0, .110, .220, -.01, .010, r=.006)
    for a, l, kn in ((-.026, .075, "innen_dunkel"), (.026, .095, "griff_rot")): f.kasten(mb, M["fuge"], a, 0, .012, .160, .009, .0115); tube(mb, M["edelstahl"], np.array([f.p(a, 0, 0), f.p(a, -.012, l)]), .006, 8); add_lathe(mb, M[kn], [(0, -.004), (.010, -.002), (.0145, .008), (.016, .020), (.013, .030), (0, .036)], 14, mat4(f.R, f.p(a, -.013, l - .006)))
    for y, farben in ((.650, ("gelb", "gelb", "weiss", "innen_dunkel", "taster_gruen", "weiss", "innen_dunkel", "weiss")), (-.650, ("weiss", "innen_dunkel", "gelb", "gelb", "innen_dunkel", "weiss", "griff_rot", "taster_gruen"))):
        f = F("platte", y, .52, .24); f.kasten(mb, D, 0, 0, .235, .150, -.02, .003, r=.003); [f.taster(mb, M, -.084 + (i % 4) * .056, .036 - (i // 4) * .066, c, .0125) for i, c in enumerate(farben)]
    f = F("platte", 0, .46); add_box(mb, D, (.330, .240, .008), f.p(0, 0, .008), rot=f.R, r=.004); add_box(mb, M["weiss"], (.200, .205, .0015), f.p(0, 0, .013), rot=f.R); [add_box(mb, M["innen_grau"], (.160, .003, .0004), f.p(0, .080 - i * .019, .0141), rot=f.R) for i in range(9)]
    f = F("platte", .235, .88); tube(mb, D, fillet_path([f.p(0, 0, 0), f.p(0, 0, .13), f.p(-.03, -.10, .19)], .06), .0045, 8); add_lathe(mb, D, [(0, -.004), (.011, 0), (.012, .030), (.006, .036), (0, .037)], 12, mat4(bau.frame_from_axis(f.p(-.03, -.10, .19) - f.p(0, 0, .13)), f.p(-.03, -.10, .19)))
    f = F("platte", -1.030, .55, .08); f.kasten(mb, D, 0, 0, .075, .230, -.01, .022, r=.008); f.kasten(mb, D, 0, 0, .040, .190, .040, .064, r=.010); [f.kasten(mb, D, 0, s * .080, .052, .052, .022, .058, r=.012) for s in (-1, 1)]
    notaus(mb, M, np.array([X(2.330), 1.215, 2.135])); add_box(mb, M["riffelblech"], (.34, .66, .020), (X(2.14), 0, Z_FB + .085), rot=rot_y(math.radians(-20)), r=.004); add_box(mb, D, (.24, .15, .020), (X(2.15), -.02, Z_FB + .110), rot=rot_y(math.radians(-24)), r=.006); add_box(mb, D, (.30, .64, .06), (X(2.08), 0, Z_FB + .040), r=.006)          # Fußstütze mit Sifa-Pedal


def notaus(mb, M, o):
    """Not-Aus-Pilz auf gerundetem Sockel in Pultfarbe (Merkblatt 442, Foto Führerstand)."""
    q = [(.074, -.110), (.066, -.040), (.056, .040), (.052, .100), (.047, .116), (.036, .126), (0, .130)]; add_lathe(mb, M["pult"], q, 24, mat4(np.diag([1.25, 1.0, 1.0]), o)); add_lathe(mb, M["alu"], [(.036, .126), (.036, .136), (.030, .140)], 24, mat4(np.eye(3), o)); add_lathe(mb, M["griff_rot"], [(.030, .138), (.040, .146), (.041, .154), (.036, .161), (0, .163)], 24, mat4(np.eye(3), o))
    for k in range(3):          # weiße Drehpfeile
        a = np.linspace(0, math.radians(80), 7) + k * 2 * math.pi / 3; P = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(7, h)], 1) for r, h in ((.020, .1636), (.026, .1630))]) + o; mb.add(P, [(i, i + 1, 8 + i, 7 + i) for i in range(6)], M["weiss"], flip_to=np.tile([0, 0, 1.0], (14, 1))); e = a[-1]; s = np.array([[.0160 * math.cos(e), .0160 * math.sin(e), .1640], [.0300 * math.cos(e), .0300 * math.sin(e), .1630], [.0230 * math.cos(e + .42), .0230 * math.sin(e + .42), .1636]]) + o; mb.add(s, [(0, 1, 2)], M["weiss"], flip_to=np.tile([0, 0, 1.0], (3, 1)))


# ======================================================================= Raum
def _tuer(): return WA.fst_polygon()


def raum(mb, li, M, rollo):
    """Seiten- und Frontverkleidung entlang der Kopfhaut, Decke, Boden mit Trittmulden, Schränke, Schalttafel, Rollo."""
    wd, dk, g = M["tf_wand"], M["innen_dunkel"], M["innen_grau"]; ga, gb = np.arange(7.6, 11.4, .15), np.arange(1.0, 3.4, .15)
    for s in (1, -1):
        K = FL.KopfSeite(s); p = [(X(S_RW + .01), .98), (X(S_RW + .01), 3.030), (X(2.90), 3.030), (X(2.75), 3.130), (X(S_AN + .02), 3.200), (X(S_AN + .02), 3.360)] + [(X(a), z) for a, z in zip(SB[::-1], ZB[::-1])]; h = Polygon(p).buffer(0).difference(_tuer()); FL.flaeche(mb, K, h, wd, ga, gb, off=-T, innen=True)
        for sf in (2.700, 3.880): FL.flaeche(mb, K, box(X(sf) - .003, 1.25, X(sf) + .003, 3.030), M["innen_fuge"], ga, gb, off=-T - .001, innen=True)          # senkrechte Fugen
        for sf, z in ((2.780, 2.200), (2.780, 2.860), (3.800, 1.600), (3.800, 2.300), (3.800, 2.860)): q, n = K.place(np.array([X(sf)]), np.array([z]), -T)[0], -K.normal(np.array([X(sf)]), np.array([z]))[0]; add_lathe(mb, M["weiss"], [(0, .003), (.012, .0028), (.015, 0.0)], 14, mat4(bau.frame_from_axis(n), q), smooth=False)          # weiße Stopfen
        zz = np.linspace(2.27, 3.34, 20); tube(mb, dk, K.place(X(np.interp(zz, ZB, SB)), zz, -T - .004), .017, 8); q = K.place(np.array([X(3.70)]), np.array([2.30]), -T)[0]; R.handlauf(mb, dict(M, edelstahl=M["edelstahl"]), [(q[0], q[1], 1.75), (q[0], q[1] - s * .06, 1.75), (q[0], q[1] - s * .10, 2.55), (q[0], q[1] - s * .035, 2.55)], .014, ecke=.03)
    zz = np.linspace(2.27, 3.35, 23); yy = np.array([float(FORM.y_seite(np.array(np.interp(z, ZB, SB)), np.array(z))) for z in zz]) + .004; rand = Polygon([(a, z) for a, z in zip(yy, zz)] + [(-a, z) for a, z in zip(yy[::-1], zz[::-1])]).buffer(0); sch = KF.SICHT.buffer(.008); FL.flaeche(mb, KV, rand.difference(sch), dk, np.arange(-1.35, 1.36, .13), gb, off=-T, innen=True); FL.laibung(mb, KV, sch, T - .052, dk, step=.06, off0=-.052)
    # Kasten der Zugzielanzeige über der Scheibe
    y = np.linspace(-1.0, 1.0, 17); sv = XV - KV.place(y, np.full(17, 3.215), -T)[:, 0]; Q = np.concatenate([np.stack([X(sv), y, np.full(17, 3.215)], 1), np.stack([np.full(17, X(S_AN)), y * 1.22, np.full(17, 3.205)], 1)]); mb.add(Q, [(i, i + 1, 18 + i, 17 + i) for i in range(16)], dk, flip_to=np.tile([0, 0, -1.0], (34, 1))); ebene = RA.deckenumriss(unten=3.200); R.ebene_x(mb, dk, ebene, X(S_AN), -1)
    # Decke mit Leuchten und Lautsprecher
    dp = np.vstack([RA.KEHLE, RA.LICHT, RA.MITTE])
    for s in (1, -1): RA.flaeche_glatt(mb, M["innen_decke"], dp, X(S_RW), X(S_AN), s, (0, 1.6))
    for q in (2.92, 3.72): add_box(mb, g, (.30, .30, .016), (X(q), 0, RA.Z_D - .012), r=.005, seg=1); add_box(li, M["licht_fst"], (.26, .26, .006), (X(q), 0, RA.Z_D - .022))
    add_lathe(mb, g, [(0.0, .004), (.075, .003), (.082, 0.0)], 20, mat4(np.column_stack([[1, 0, 0], [0, -1, 0], [0, 0, -1.0]]), (X(3.32), 0, RA.Z_D - .003)), smooth=False)
    # Boden mit Trittmulden an den Türen
    a, b, c, _ = MA.FST_TUER; ti = 1.120; mulden = [box(X(b), ti, X(a), 1.60), box(X(b), -1.60, X(a), -ti)]; R.boden(mb, M, box(X(S_RW + .02), -1.40, X(1.75), 1.40).difference(mulden[0]).difference(mulden[1]), Z_FB, "boden_dunkel")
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
        q = RA._querschnitt(s, .400, Z_FB, zo, .012); extrude_2d(mb, wd, q, t, plane_map((X(S_RW), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); lo, hi = sorted((s * .420, s * 1.215)); ra = box(lo, Z_FB + .06, hi, zo - .10); R.ebene_x(mb, M["fuge"], ra.difference(ra.buffer(-.004)), xf + .0008, 1); [cylinder(mb, M["edelstahl"], (xf, s * .455, z), (xf + .007, s * .455, z), .012, 12) for z in (1.62, 2.86)]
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
    E = FH.eigene_stoffe(M); E["sitz_grau"] = E["innen_grau"]; L = MT.LICHTER; B = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=.18, emit_strength=L[n][1])
    bi = dict(fahren=B("Licht_Anzeige_Tacho", fahrbild()), ebula=B("Licht_Anzeige_EBuLa", ebulabild(MA.ZIELE[0])), technik=B("Licht_Anzeige_Technik", technikbild(w.nummer)), funk=B("Licht_Anzeige_Zugfunk", FH.funkbild(442, w.nummer)))
    mb, li, s = MeshBuilder(), MeshBuilder(), MeshBuilder(); pult(mb, bi, E); sitz612(s, E, -2.720, 0.0); T_ = np.eye(4); T_[:3, 3] = (XV - MA6.X_K, 0, Z_FB - Z6); mb.extend(s, T_); raum(mb, li, E, 2.905 if w.erste else 2.815)          # Rollo wie auf den Fotos: 442 769 höher, 442 270 tiefer
    mb.build(name + "_Fuehrerstand", None, ka); li.build(name + "_Licht_Fuehrerstand", None, ka); print(f"  Führerstand {name}: {SH.flaechen(mb)} Dreiecke", flush=True)
