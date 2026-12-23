"""Führerstand des 612. Durch die Frontscheiben der Fotos Burgkunstadt vermessen: mittiger Platz (Gesicht des
Fahrers y -0,11, z 2,67), blaue Pultabdeckung von der Scheibenunterkante bis zum Grat z 2,525, weiße Lüftungsschlitze,
cremefarbenes Rollo, grüner Punkt unten an der Scheibe. Die Belegung des Pults ist von den Fotos nicht zu sehen und
nach üblicher Anordnung (PZB, GNT, EBuLa, Zugfunk) angenommen.

xh = Abstand von der Kupplungsebene (negativ nach hinten), y nach links, z über Schienenoberkante."""
import math
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box, Point
import shapely.affinity as SA

import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, extrude_2d, plane_map, mat4, rot_x, rot_y, rot_z, fillet_path
import beschriftung as BS
import beschriftung612 as B6
import flaechen612 as FL
import innen612 as IN
import kopf612 as KF
import masse612 as MA
import material612 as MT
import sitze612 as SI
from wagen import region

Z_FB = 1.41                    # Boden am Fahrerplatz (Augenhöhe 2,67)
X = lambda xh: MA.X_K + xh
XH = -2.78                     # Rückwand
_d = lambda y: -np.interp(np.abs(y), [0, .40, .48, 1.02, 1.32], [0, 0, .018, .270, .345])          # Pult zieht sich um den Fahrer


# ======================================================================= Bildschirme
def _f(px, fett=True): return B6.font(BS.INTER + ("SemiBold" if fett else "Regular") + ".otf", px)


def tachobild(w=512, h=600):
    """Tachometer bis 180 km/h, darunter Leuchtmelder von PZB, GNT, Sifa und Türen."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (15, 17, 20)); d = ImageDraw.Draw(im); c, m, r = w * k / 2, 236 * k, 214 * k; W = (236, 238, 236); d.ellipse((c - r - 8, m - r - 8, c + r + 8, m + r + 8), fill=(30, 33, 37)); d.ellipse((c - r, m - r, c + r, m + r), fill=(8, 9, 11)); a = lambda v: math.radians(225 - v * 270 / 180)
    for v in range(0, 181, 5):
        q = a(v); g = v % 20 == 0; r0 = r * (.84 if g else .90 if v % 10 == 0 else .93); d.line([(c + r0 * math.cos(q), m - r0 * math.sin(q)), (c + r * .97 * math.cos(q), m - r * .97 * math.sin(q))], fill=(230, 60, 40) if v > 160 else W, width=9 if g else 5)
        if g: d.text((c + r * .69 * math.cos(q), m - r * .69 * math.sin(q)), str(v), font=_f(48), fill=W, anchor="mm")
    d.text((c, m + r * .40), "km/h", font=_f(38, False), fill=(170, 176, 182), anchor="mm"); q = a(0); n = (math.sin(q), math.cos(q)); d.polygon([(c + r * .86 * math.cos(q), m - r * .86 * math.sin(q)), (c + 13 * n[0], m + 13 * n[1]), (c - 60 * math.cos(q), m + 60 * math.sin(q)), (c - 13 * n[0], m - 13 * n[1])], fill=(250, 214, 60)); d.ellipse((c - 34, m - 34, c + 34, m + 34), fill=(54, 58, 62))
    L = [[("85", (60, 120, 255), 1), ("70", (60, 120, 255), 0), ("55", (60, 120, 255), 0), ("1000 Hz", (255, 200, 30), 0), ("500 Hz", (255, 60, 50), 0), ("Befehl 40", (235, 235, 230), 0)], [("GNT Ü", (60, 120, 255), 1), ("GNT G", (255, 60, 50), 0), ("S", (255, 60, 50), 0), ("Sifa", (235, 235, 230), 0), ("Türen", (70, 220, 110), 1), ("Bremse", (255, 200, 30), 0)]]
    for j, z in enumerate(L):
        for i, (t, f, an) in enumerate(z): b = 154; x0, y0 = 24 + i * (b + 9), 936 + j * 124; d.rounded_rectangle((x0, y0, x0 + b, y0 + 108), 10, fill=f if an else tuple(int(q * .20 + 8) for q in f), outline=(70, 74, 80), width=3); d.text((x0 + b / 2, y0 + 54), t, font=_f(31 if len(t) > 5 else 40), fill=(12, 14, 18) if an else (150, 154, 158), anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def ebulabild(ziel, w=640, h=480):
    """Elektronischer Buchfahrplan (vereinfachte eigene Darstellung) für das erste Ziel."""
    linie, ziel, _, halte = ziel; im = Image.new("RGB", (w, h), (232, 234, 228)); d = ImageDraw.Draw(im); S = (18, 20, 24); d.rectangle((0, 0, w, 40), fill=(44, 74, 128)); d.text((12, 20), f"{linie}  {ziel}", font=_f(22), fill=(255, 255, 255), anchor="lm"); d.text((w - 12, 20), "14:32:10", font=_f(22), fill=(255, 255, 255), anchor="rm")
    for x, t in ((14, "km/h"), (92, "Betriebsstelle"), (w - 170, "an"), (w - 80, "ab")): d.text((x, 58), t, font=_f(17), fill=(80, 84, 90), anchor="lm")
    d.line((0, 74, w, 74), fill=S, width=2); d.line((76, 44, 76, 436), fill=(150, 154, 158), width=2); z = lambda m: f"{14 + (36 + m) // 60}:{(36 + m) % 60:02d}"
    for i, (n, m) in enumerate(halte[:9]):
        y = 96 + i * 38
        if i == 0: d.rectangle((78, y - 18, w, y + 18), fill=(250, 226, 120))
        d.text((92, y), n, font=_f(21, i == 0), fill=S, anchor="lm"); d.text((w - 170, y), z(m), font=_f(20, False), fill=S, anchor="lm"); d.text((w - 80, y), z(m + 1), font=_f(20, False), fill=S, anchor="lm"); d.text((38, y), ("120", "140", "160", "120", "110", "140", "160", "120", "100")[i], font=_f(20, False), fill=S, anchor="mm")
    for i, t in enumerate(("Zug", "Fahrplan", "La", "Zeit", "Tag/Nacht")): x0 = 8 + i * 126; d.rounded_rectangle((x0, h - 40, x0 + 118, h - 6), 5, fill=(196, 200, 204), outline=(110, 114, 120)); d.text((x0 + 59, h - 23), t, font=_f(16), fill=S, anchor="mm")
    return im


def technikbild(nr, w=640, h=480):
    """Fahrzeugdiagnose: Zug mit Türen, Motordaten, Neigetechnik."""
    im = Image.new("RGB", (w, h), (16, 30, 58)); d = ImageDraw.Draw(im); W, G, C = (236, 240, 244), (70, 214, 110), (120, 170, 226); d.rectangle((0, 0, w, 38), fill=(30, 58, 110)); d.text((12, 19), f"BR {nr}", font=_f(20), fill=W, anchor="lm"); d.text((w - 12, 19), "Betriebsbereit", font=_f(20), fill=G, anchor="rm")
    for s in (0, 1):
        x0 = 30 + s * 294; p = [(x0 + 22, 62), (x0 + 286, 62), (x0 + 286, 122), (x0, 122), (x0 + 4, 96)] if s == 0 else [(x0, 62), (x0 + 264, 62), (x0 + 282, 96), (x0 + 286, 122), (x0, 122)]; d.polygon(p, outline=W, fill=(28, 50, 90))
        for q in ((56, 262) if s == 0 else (8, 214)): d.rectangle((x0 + q, 70, x0 + q + 16, 118), fill=G)
        d.text((x0 + 145, 94), f"Wagen {s + 1}", font=_f(18), fill=W, anchor="mm")
        for i, (a, b) in enumerate((("Drehzahl", "600 1/min"), ("Kühlwasser", "82 °C"), ("Getriebeöl", "74 °C"), ("Kraftstoff", ("78 %", "76 %")[s]))): y = 164 + i * 34; d.text((x0, y), a, font=_f(18, False), fill=C, anchor="lm"); d.text((x0 + 280, y), b, font=_f(19), fill=W, anchor="rm")
    d.line((20, 296, w - 20, 296), fill=(70, 100, 150), width=2)
    for i, (a, b, c) in enumerate((("Neigetechnik", "EIN, 0,0°", G), ("Türen", "zu und verriegelt", G), ("Hauptluftbehälter", "9,6 bar", W))): y = 322 + i * 34; d.text((30, y), a, font=_f(20, False), fill=C, anchor="lm"); d.text((w - 34, y), b, font=_f(20), fill=c, anchor="rm")
    for i, t in enumerate(("Störung", "Klima", "Licht", "Zugziel", "Wartung")): x0 = 8 + i * 126; d.rounded_rectangle((x0, h - 42, x0 + 118, h - 8), 5, fill=(46, 76, 128), outline=C); d.text((x0 + 59, h - 25), t, font=_f(16), fill=W, anchor="mm")
    return im


def funkbild(w=320, h=160):
    im = Image.new("RGB", (w, h), (176, 200, 170)); d = ImageDraw.Draw(im); S = (18, 26, 20)
    for i, (t, p) in enumerate((("GSM-R  bereit", 24), ("RE 38  Zug 3038", 26), ("Tf 1  612 112", 24), ("Fdl      Wahl      Not", 21))): d.text((14, 24 + i * 38), t, font=_f(p), fill=S, anchor="lm")
    return im


# ======================================================================= Pult
class Pult:
    """Flächen des Pults als Kurven über y; Instrumente sitzen in lokalen Rahmen auf der Tafel oder der Platte."""

    def __init__(self):
        V = FL.KopfVorn(0.0); y = np.linspace(-1.14, 1.14, 39); xs = V.place(y, np.full(39, 2.420), -0.045)[:, 0]; self.scheibe = lambda q: np.interp(q, y, xs)

    def kurve(self, k, y):
        """Punkte (xh, y, z) der Kurve k bei y."""
        y = np.asarray(y, float); b = np.clip(np.abs(y) / 1.2, 0, 1.1) ** 2; d = _d(y)
        x, z = {"scheibe": (self.scheibe(y), 2.412 + 0 * y), "mitte": (-.90 + .35 * d, 2.490 - .030 * b), "grat": (-1.17 + .62 * d, 2.525 - .040 * b), "lippe": (-1.200 + .62 * d, 2.512 - .040 * b), "lippe_u": (-1.195 + .62 * d, 2.492 - .040 * b), "tafel_o": (-1.135 + .66 * d, 2.480 - .040 * b), "tafel_u": (-1.400 + d, 2.240 + 0 * y), "platte": (-1.790 + .92 * d, 2.165 + 0 * y), "kante": (-1.800 + .92 * d, 2.150 + 0 * y), "kante_u": (-1.785 + .92 * d, 2.118 + 0 * y), "unten": (-1.52 + d, 2.095 + 0 * y), "knie": (-1.30 + .5 * d, Z_FB + 0 * y)}[k]
        return np.stack([x + 0 * y, y, z + 0 * y], -1)

    def flaeche(self, mb, mat, a, b, ya, yb, n=34):
        t = np.linspace(-1, 1, n + 1); A, B = self.kurve(a, t * ya), self.kurve(b, t * yb); P = np.concatenate([A, B]) + [MA.X_K, 0, 0]; F = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]; m = np.cross(B[n // 2] - A[n // 2], [0, 1.0, 0]); self.w = m
        return P, F

    def rahmen(self, flaeche, y, t, w=0.0):
        """Lokaler Rahmen (Ursprung, rechts, oben, Normale) aus Sicht des Fahrers; t = 0 vorne/unten, 1 oben.
        w = Breite des Moduls: Der Rahmen wird so weit angehoben, dass die gewölbte Fläche nicht durchstößt."""
        a, b = {"tafel": ("tafel_u", "tafel_o"), "platte": ("platte", "tafel_u")}[flaeche]; P = lambda q, v=t: self.kurve(a, q) + (self.kurve(b, q) - self.kurve(a, q)) * v; e = max(.05, w * .5); o = P(y); r = P(y - e) - P(y + e); r /= np.linalg.norm(r); u = self.kurve(b, y) - self.kurve(a, y); u = u - r * (u @ r); u /= np.linalg.norm(u); n = np.cross(r, u)
        if w: o = o + n * max(float((P(y + k * w / 2, v) - o) @ n) for k in np.linspace(-1, 1, 9) for v in (max(0, t - .45), t, min(1, t + .45)))
        return o + [MA.X_K, 0, 0], r, u, n


class Feld:
    """Zeichenhilfe in einem lokalen Rahmen: a nach rechts, b nach oben, h aus der Fläche heraus."""

    def __init__(self, rahmen): self.o, self.r, self.u, self.n = rahmen; self.R = np.column_stack([self.r, self.u, self.n])

    def p(self, a, b, h=0.0): return self.o + self.r * a + self.u * b + self.n * h

    def kasten(self, mb, mat, a, b, w, h, t0, t1, r=0.0): add_box(mb, mat, (w, h, t1 - t0), self.p(a, b, (t0 + t1) / 2), rot=self.R, r=r)

    def dreh(self, mb, mat, a, b, prof, seg=20): add_lathe(mb, mat, prof, seg, mat4(self.R, self.p(a, b)))

    def bild(self, mb, mat, a, b, w, h, t):
        P = np.array([self.p(a - w / 2, b - h / 2, t), self.p(a + w / 2, b - h / 2, t), self.p(a + w / 2, b + h / 2, t), self.p(a - w / 2, b + h / 2, t)]); mb.add(P, [(0, 1, 2, 3)], mat, uvs=np.array([(0, 0), (1, 0), (1, 1), (0, 1.0)]), normals=np.tile(self.n, (4, 1)), flip_to=np.tile(self.n, (4, 1)))

    def schirm(self, mb, M, mat, a, b, w, h, tasten=0):
        self.kasten(mb, M["innen_dunkel"], a, b, w + .040, h + .044, -.02, .022, r=0.008); self.kasten(mb, M["schwarz_glanz"], a, b, w + .008, h + .008, .02, .0235); self.bild(mb, mat, a, b, w, h, .0245)
        for i in range(tasten): self.kasten(mb, M["innen_grau"], a - w / 2 + (i + .5) * w / tasten, b - h / 2 - .013, w / tasten - .006, .010, .02, .026, r=0.002)

    def taster(self, mb, M, a, b, farbe, r=.0095): self.dreh(mb, M["silber"], a, b, [(r + .004, 0.0), (r + .0035, .003), (r + .0005, .0035)], 14); self.dreh(mb, M[farbe], a, b, [(r, .002), (r, .008), (r * .8, .0095), (0.0, .0098)], 14)

    def drehschalter(self, mb, M, a, b, w=0.0): self.dreh(mb, M["innen_dunkel"], a, b, [(.017, 0.0), (.016, .004), (.0125, .005), (.0115, .016), (0.0, .0165)], 16); q = self.R @ rot_z(w); add_box(mb, M["weiss"], (.0022, .010, .0012), self.p(a, b, .0170) + q @ np.array([0, .005, 0]), rot=q)

    def manometer(self, mb, M, a, b, wert, r=.043):
        self.dreh(mb, M["innen_dunkel"], a, b, [(r + .007, 0.0), (r + .007, .012), (r + .001, .013), (r, .008)], 28); self.dreh(mb, M["weiss"], a, b, [(r, .008), (0.0, .008)], 28)
        for k in range(11): q = math.radians(225 - 27 * k); R = self.R @ rot_z(q - math.pi / 2); add_box(mb, M["fuge"], (.0016 if k % 2 else .0026, .008, .0006), self.p(a + math.cos(q) * (r - .007), b + math.sin(q) * (r - .007), .0083), rot=R)
        for w, f, l in wert: q = math.radians(225 - 270 * w); R = self.R @ rot_z(q - math.pi / 2); add_box(mb, M[f], (.0022, l, .0008), self.p(a + math.cos(q) * l * .42, b + math.sin(q) * l * .42, .0092 + .0004 * (f != "fuge")), rot=R)
        self.dreh(mb, M["innen_dunkel"], a, b, [(.0045, .008), (.004, .011), (0, .0112)], 12)


def pult(mb, bi, M, wg):
    P = Pult(); B, T, G, D = M["pult_blau"], M["pult_tafel"], M["pult_platte"], M["innen_dunkel"]
    for a, b, ya, yb, mat, w in (("scheibe", "mitte", 1.13, 1.19, B, (0, 0, 1)), ("mitte", "grat", 1.19, 1.28, B, (0, 0, 1)), ("grat", "lippe", 1.28, 1.29, B, (-.5, 0, 1)), ("lippe", "lippe_u", 1.29, 1.29, B, (-1, 0, 0)), ("lippe_u", "tafel_o", 1.29, 1.28, D, (0, 0, -1)), ("tafel_o", "tafel_u", 1.28, 1.335, T, (-1, 0, 1)), ("tafel_u", "platte", 1.335, 1.350, G, (0, 0, 1)), ("platte", "kante", 1.350, 1.350, D, (-1, 0, 1)), ("kante", "kante_u", 1.350, 1.350, D, (-1, 0, 0)), ("kante_u", "unten", 1.350, 1.345, D, (0, 0, -1)), ("unten", "knie", 1.345, 1.330, M["innen_grau"], (-1, 0, 0))):
        Q, F = P.flaeche(mb, mat, a, b, ya, yb); mb.add(Q, F, mat, flip_to=np.tile(np.array(w, float), (len(Q), 1)))
    # weiße Lüftungsschlitze auf dem Grat (Fotos 161428 und 161527)
    for y in np.linspace(-.45, .45, 19):
        q = P.kurve("mitte", y) + (P.kurve("grat", y) - P.kurve("mitte", y)) * .90; add_box(mb, M["weiss"], (.018, .034, .003), q + [MA.X_K, 0, .0025], rot=rot_y(math.radians(-7)))
    F = lambda fl, y, t, w=0.0: Feld(P.rahmen(fl, y, t, w))
    # ---- Tafel: links Manometer und Schalter, Mitte Tacho, rechts Diagnose, EBuLa, Zugfunk
    f = F("tafel", .285, .62, .22); f.manometer(mb, M, -.062, .012, [(.96, "griff_rot", .034), (.50, "fuge", .034)]); f.manometer(mb, M, .062, .012, [(.0, "fuge", .034)])
    for i, c in enumerate(("weiss", "gelb", "taster_gruen", "innen_dunkel", "griff_rot")): f.taster(mb, M, -.088 + i * .044, -.120, c)
    f = F("tafel", .025, .52); f.schirm(mb, M, bi["tacho"], 0, 0, .235, .275)
    f = F("tafel", -.285, .55, .26); f.schirm(mb, M, bi["technik"], 0, .010, .236, .177, 8)
    f = F("tafel", -.660, .55, .28); f.schirm(mb, M, bi["ebula"], 0, .010, .240, .180, 8)
    f = F("tafel", -.985, .55, .215); f.kasten(mb, D, 0, 0, .215, .250, -.03, .030, r=0.010); f.bild(mb, bi["funk"], 0, .070, .150, .075, .0306)
    for i in range(12): f.kasten(mb, M["sitz_grau"], -.045 + (i % 3) * .045, .010 - (i // 3) * .028, .034, .019, .028, .034, r=0.003)
    f.kasten(mb, M["griff_rot"], .083, .070, .020, .034, .028, .036, r=0.004)
    f = F("tafel", .660, .55, .320); f.kasten(mb, D, 0, 0, .340, .272, -.04, .0005, r=0.004); f.kasten(mb, M["silber"], 0, 0, .328, .260, -.01, .004, r=0.004)
    for i in range(10): f.drehschalter(mb, M, -.128 + (i % 5) * .064, .070 - (i // 5) * .075, math.radians((-35, 35, 0, 0, 90)[i % 5]))
    for i in range(6): f.taster(mb, M, -.130 + i * .052, -.092, ("weiss", "weiss", "gelb", "innen_dunkel", "taster_gruen", "griff_rot")[i], .011)
    f = F("tafel", .985, .55, .200); f.kasten(mb, D, 0, 0, .200, .240, -.03, .006, r=0.006); f.dreh(mb, M["silber"], 0, .045, [(.042, .006), (.041, .013), (.036, .013)], 24); f.dreh(mb, M["weiss"], 0, .045, [(.037, .010), (0, .010)], 24)          # Uhr
    for w, l in ((math.radians(-72), .018), (math.radians(168), .027)): R = f.R @ rot_z(w); add_box(mb, M["fuge"], (.003, l, .001), f.p(0, .045, .011) + R @ np.array([0, l / 2, 0]), rot=R)
    for i in range(3): f.taster(mb, M, -.05 + i * .05, -.055, ("taster_gruen", "weiss", "gelb")[i], .012)
    # ---- Platte: Fahr-/Bremshebel links, Führerbremsventil rechts, Tasterreihen, Buchfahrplan, Mikrofon
    for y, kn in ((.400, "innen_dunkel"), (-.420, "griff_rot")):
        f = F("platte", y, .52); f.kasten(mb, D, 0, 0, .110, .230, -.01, .010, r=0.006); f.kasten(mb, M["fuge"], 0, 0, .020, .180, .009, .0115); e = f.p(0, -.020, .145); tube(mb, M["edelstahl"], np.array([f.p(0, 0, .0), f.p(0, -.018, .130)]), .008, 10); add_lathe(mb, M[kn], [(0, -.004), (.012, -.002), (.018, .008), (.021, .024), (.018, .038), (.009, .045), (0, .046)], 18, mat4(f.R, f.p(0, -.020, .120)))
        for k in range(5): f.kasten(mb, M["weiss"], .040, -.080 + .040 * k, .016, .0022, .010, .0108)
    for y, n in ((.640, 5), (-.640, 5)):
        f = F("platte", y, .55, .26); f.kasten(mb, M["silber"], 0, 0, .260, .140, -.02, .003, r=0.003)
        for i in range(2 * n): f.taster(mb, M, (-.100 + (i % n) * .050), .034 - (i // n) * .062, ("weiss", "innen_dunkel", "taster_gruen", "gelb", "weiss", "innen_dunkel", "weiss", "griff_rot", "innen_dunkel", "weiss")[(i + (y < 0) * 3) % 10], .011)
    f = F("platte", .02, .50); add_box(mb, M["innen_dunkel"], (.330, .235, .010), f.p(0, .0, .012), rot=f.R, r=0.004); add_box(mb, M["weiss"], (.200, .205, .0015), f.p(0, .0, .018), rot=f.R)
    for i in range(9): add_box(mb, M["innen_grau"], (.160, .003, .0004), f.p(0, .080 - i * .019, .0191), rot=f.R)
    f = F("platte", .235, .82); tube(mb, D, fillet_path([f.p(0, 0, 0), f.p(0, 0, .16), f.p(-.03, -.10, .24)], .07), .0045, 8); add_lathe(mb, D, [(0, -.004), (.011, 0), (.012, .030), (.006, .036), (0, .037)], 12, mat4(bau.frame_from_axis(f.p(-.03, -.10, .24) - f.p(0, 0, .16)), f.p(-.03, -.10, .24)))
    # Hörer des Zugfunks rechts am Pult
    f = F("platte", -1.02, .60, .08); f.kasten(mb, D, 0, 0, .075, .230, -.01, .022, r=0.008); f.kasten(mb, D, 0, 0, .040, .190, .040, .064, r=0.010); [f.kasten(mb, D, 0, s * .080, .052, .052, .022, .058, r=0.012) for s in (-1, 1)]
    k = [f.p(.02, -.10, .02), f.p(.05, -.18, .0), f.p(.03, -.22, -.10), f.p(-.02, -.12, -.22)]; tube(mb, D, fillet_path(k, .05), .005, 8)
    # Fußraum: Fußstütze mit Sifa-Pedal
    add_box(mb, M["riffelblech"], (.34, .62, .020), (X(-1.50), 0, Z_FB + .085), rot=rot_y(math.radians(-20)), r=0.004); add_box(mb, D, (.24, .15, .020), (X(-1.51), -.02, Z_FB + .110), rot=rot_y(math.radians(-24)), r=0.006); add_box(mb, D, (.30, .60, .06), (X(-1.44), 0, Z_FB + .040), r=0.006)


# ======================================================================= Sitz und Raum
def sitz(mb, M, xh=-2.20, y=-.06):
    """Fahrersitz mit Kopfstütze und Armlehnen auf gefedertem Sockel."""
    S, D = M["stoff_tf"], M["innen_dunkel"]; o = lambda dx, dy, z: (X(xh + dx), y + dy, z); T = rot_y(math.radians(-12)); K = lambda size, p, mat, r, R=None, seg=3: add_box(mb, mat, size, p, r=r, rot=R, seg=seg)
    K((.50, .46, .115), o(0, 0, 1.815), S, .045, rot_y(math.radians(-4))); K((.46, .075, .10), o(-.01, .215, 1.845), S, .034, rot_y(math.radians(-4))); K((.46, .075, .10), o(-.01, -.215, 1.845), S, .034, rot_y(math.radians(-4))); K((.46, .44, .05), o(-.01, 0, 1.752), D, .012, None, 2)
    K((.115, .44, .640), o(-.275, 0, 2.165), S, .048, T); K((.10, .080, .54), o(-.240, .195, 2.130), S, .036, T); K((.10, .080, .54), o(-.240, -.195, 2.130), S, .036, T); K((.030, .42, .58), o(-.335, 0, 2.140), D, .012, T, 2); K((.085, .270, .185), o(-.372, 0, 2.605), S, .040, T)
    for s in (-1, 1): cylinder(mb, M["edelstahl"], o(-.345, s * .07, 2.44), o(-.372, s * .07, 2.56), .007, 8); K((.34, .058, .045), o(-.05, s * .305, 2.045), D, .018, rot_y(math.radians(-3)), 3); K((.035, .030, .26), o(-.225, s * .290, 1.960), D, .008, T, 2)
    for k in range(5): K((.34 - .02 * (k % 2), .34 - .02 * (k % 2), .040), o(0, 0, 1.560 + k * .036), D, .012, None, 2)
    K((.44, .40, .030), o(0, 0, 1.530), D, .008, None, 2); cylinder(mb, D, o(0, 0, Z_FB), o(0, 0, 1.53), .10, 20); K((.52, .46, .016), o(0, 0, Z_FB + .010), M["riffelblech"], .004, None, 2)


def raum(mb, li, M, x_k):
    """Verkleidung entlang der Kopfhaut (5 cm innen), Decke, Boden, Schränke, Rollo, grüner Punkt."""
    wd, dk, g = M["tf_wand"], M["innen_dunkel"], M["innen_grau"]; zs = [1.32, 2.40, 2.80, 3.10, 3.40, 3.52]; xs = [-.95, -1.00, -1.12, -1.28, -1.50, -1.62]; K0 = FL.KopfSeite(1, 0.0); ga, gb = np.arange(x_k - 2.8, x_k - .9, .12), np.arange(1.32, 3.6, .12)
    for s in (1, -1):
        K = FL.KopfSeite(s, x_k); f = SA.translate(KF.FST_FENSTER, x_k, 0); region(mb, K, Polygon([(X(XH - .01), 1.32), (X(XH - .01), 3.52)] + [(X(a), z) for a, z in zip(xs, zs)][::-1]).difference(f), wd, ga, gb, off=-.05, innen=True); FL.laibung(mb, K, f, .045, dk, step=.06, off0=-.008)
    zz = np.linspace(1.32, 3.52, 24); yy = K0.surface(np.interp(zz, zs, xs), zz)[:, 1] + .004; V = FL.KopfVorn(x_k); rand = Polygon([(a, z) for a, z in zip(yy, zz)] + [(-a, z) for a, z in zip(yy[::-1], zz[::-1])]).buffer(0); sch = KF.SCHEIBE.intersection(box(-2, KF.Z_TEIL - .01, 2, 9)); region(mb, V, rand.difference(sch).intersection(box(-2, 2.36, 2, 9)), dk, np.arange(-1.3, 1.31, .13), gb, off=-.05, innen=True); FL.laibung(mb, V, sch, .042, dk, step=.06, off0=-.010)
    zz2 = np.linspace(2.36, 3.46, 23); x2 = np.interp(zz2, zs, xs)
    for s in (1, -1):
        P = FL.KopfSeite(s, x_k).place(x2 + x_k, zz2, -.056); N = V.place(np.abs(P[:, 1]) * s, zz2, -.056); Q = P.copy(); Q[:, 0] = np.minimum(P[:, 0], N[:, 0]); tube(mb, dk, Q, .016, 10)
    # Decke mit Leuchte, vorn Abdeckung der Zielanzeige
    q = lambda P, mat, n: mb.add(np.array(P, float), [(0, 1, 2, 3)], mat, flip_to=np.tile(np.array(n, float), (4, 1))); a, b, c, e = X(XH), X(-1.56), X(-1.42), X(-1.10); q([(a, -1.27, 3.500), (b, -1.27, 3.500), (b, 1.27, 3.500), (a, 1.27, 3.500)], M["innen_decke"], (0, 0, -1)); q([(b, -1.22, 3.500), (c, -1.16, 3.275), (c, 1.16, 3.275), (b, 1.22, 3.500)], M["innen_decke"], (-1, 0, -.6)); q([(c, -1.16, 3.275), (e, -1.05, 3.262), (e, 1.05, 3.262), (c, 1.16, 3.275)], dk, (0, 0, -1))
    add_box(mb, g, (.17, .66, .020), (X(-2.05), 0, 3.492), r=0.005); add_box(li, M["licht_fst"], (.13, .60, .006), (X(-2.05), 0, 3.480)); add_box(mb, dk, (.10, .22, .05), (X(-1.62), .42, 3.455), r=0.010)          # Leuchte, Lautsprecher
    # Boden: Stufe hinter dem Fahrerplatz
    B, N = M["boden"], M["boden_noppen"]; u = lambda P: np.array(P, float)[:, :2]; P = [(X(XH - .02), -1.33, IN.H0), (X(-2.56), -1.33, IN.H0), (X(-2.56), 1.33, IN.H0), (X(XH - .02), 1.33, IN.H0)]; mb.add(np.array(P), [(0, 1, 2, 3)], B, uvs=u(P), flip_to=np.tile([0, 0, 1.0], (4, 1))); P = [(X(-2.56), -1.35, Z_FB), (X(-1.28), -1.35, Z_FB), (X(-1.28), 1.35, Z_FB), (X(-2.56), 1.35, Z_FB)]; mb.add(np.array(P), [(0, 1, 2, 3)], N, uvs=u(P), flip_to=np.tile([0, 0, 1.0], (4, 1)))
    q([(X(-2.56), -1.35, IN.H0), (X(-2.56), 1.35, IN.H0), (X(-2.56), 1.35, Z_FB), (X(-2.56), -1.35, Z_FB)], g, (-1, 0, 0)); add_box(mb, M["alu"], (.030, 2.66, .008), (X(-2.547), 0, Z_FB + .002), r=0.002)
    # Schränke: hinten beiderseits der Tür, niedrige Ablagen unter den Seitenfenstern
    for s, y0 in ((1, .34), (-1, .52)):
        y1 = 1.31; add_box(mb, wd, (.235, y1 - y0, 1.94), (X(XH + .1175), s * (y0 + y1) / 2, IN.H0 + .97), r=0.006); E = plane_map((X(XH + .235), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)); m = (y0 + y1) / 2
        for a, b in ((y0 + .02, m - .01), (m + .01, y1 - .05)): lo, hi = sorted((s * a, s * b)); IN.fugenrahmen(mb, M, E, lo, IN.H0 + .12, hi, IN.H0 + 1.90); cylinder(mb, M["edelstahl"], (X(XH + .235), s * (b - .05), IN.H0 + 1.10), (X(XH + .241), s * (b - .05), IN.H0 + 1.10), .012, 12)
        add_box(mb, wd, (.46, .30, .60), (X(-2.12), s * 1.20, Z_FB + .30), r=0.012); add_box(mb, dk, (.44, .27, .010), (X(-2.12), s * 1.195, Z_FB + .604), r=0.003)
    # Rollo an der Frontscheibe: Kassette, cremefarbene Bahn, Griffleiste
    V0 = FL.KopfVorn(x_k); p = [V0.place(np.array([0.0]), np.array([z]), -.075)[0] for z in (3.245, 3.060)]; cylinder(mb, M["alu"], (p[0][0] - .02, -.90, p[0][2]), (p[0][0] - .02, .90, p[0][2]), .026, 16); W = np.array([[p[0][0], -.87, p[0][2]], [p[0][0], .87, p[0][2]], [p[1][0], .87, p[1][2]], [p[1][0], -.87, p[1][2]]]); mb.add(W, [(0, 1, 2, 3)], M["rollo"], flip_to=np.tile([1.0, 0, 0], (4, 1))); cylinder(mb, M["alu"], (p[1][0], -.89, p[1][2]), (p[1][0], .89, p[1][2]), .009, 12); add_box(mb, dk, (.012, .10, .030), (p[1][0], 0, p[1][2] - .020), r=0.004)
    pk, n = V0.place(np.array([.72]), np.array([2.487]), -.012)[0], V0.normal(np.array([.72]), np.array([2.487]))[0]; T = mat4(bau.frame_from_axis(n), pk); add_lathe(mb, M["punkt_gruen"], [(.062, 0.0), (.0, .0)], 32, T, smooth=False); add_lathe(mb, M["weiss"], [(.055, .0006), (.052, .0006)], 32, T, smooth=False)


def eigene_stoffe(M):
    """Stoffe, die auch im Fahrgastraum vorkommen, als eigene Kopien: So lassen sich beide Räume getrennt beleuchten."""
    E = dict(M)
    for k in ("alu", "boden", "boden_noppen", "innen_decke", "edelstahl", "innen_dunkel", "innen_grau", "silber", "sitz_grau"):
        n = M[k].name + " Fst"; m = bau.bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n
        E[k] = m
    return E


def baue_fuehrerstand(wg, M, name, ka, sch):
    M = eigene_stoffe(M)
    L = MT.LICHTER; B = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=0.18, emit_strength=L[n][1]); bi = dict(tacho=B("Licht_Anzeige_Tacho", tachobild()), ebula=B("Licht_Anzeige_EBuLa", ebulabild(MA.ZIELE[0])), technik=B("Licht_Anzeige_Technik", technikbild(wg.nummer)), funk=B("Licht_Anzeige_Zugfunk", funkbild()))
    mb, li = MeshBuilder(), MeshBuilder(); pult(mb, bi, M, wg); sitz(mb, M); raum(mb, li, M, MA.X_K); mb.build(name + "_Fuehrerstand", None, ka); li.build(name + "_Licht_Fuehrerstand", None, ka); print(f"  Führerstand {wg.name}: {len(mb)} Flächen", flush=True)
