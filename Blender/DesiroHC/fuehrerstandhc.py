"""Führerstand des Desiro HC. Raum und Scheiben folgen der Außenhaut, Sitz, Schränke, Klappsitz und Tür den Grundrissen der
DB-Steckbriefe; Rollo nach den Frontfotos. Vom Pult gibt es kein freies Foto: Vier Bildschirme (Fahren, Technik, EBuLa,
Zugfunk), Fahrbremshebel und Schalterfelder sind nach dem üblichen europäischen Einheitspult angenommen (README).

xh = Abstand von der Kastenvorderkante (negativ nach hinten), y nach links, z über Schienenoberkante."""
import math
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box
import shapely.affinity as SA

import flaechenhc as FL
import bau
import beschriftung as BS
import innenbilder as IB
import innenhc as IN
import kopfhc as KF
import massehc as MA
import materialhc as MT
import raumhc as R
import sitzehc as SI
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, extrude_2d, plane_map, mat4, rot_y, rot_z, fillet_path
from fuehrerstand612 import Feld, ebulabild, sitz as sitz612, MA as MA6, Z_FB as Z6
from wagen import region

Z_FB = 1.450                   # Boden am Fahrerplatz (angenommen: eine Stufe über dem Hochflur)
X = lambda xh: MA.X_V + xh
XH = -3.356                    # Rückwand (Führerstandsseite)
X_ST = -2.560                  # Stufe
_d = lambda y: -np.interp(np.abs(y), [0, .53, .62, 1.05, 1.32], [0, 0, .020, .370, .460])          # Seitenpulte ziehen sich um den Platz
_f = lambda px, fett=True: IB.font(BS.INTER + ("SemiBold" if fett else "Regular") + ".otf", px)


# ======================================================================= Bildschirme
def fahrbild(typ, w=640, h=480):
    """Geschwindigkeitsanzeige bis 200 km/h, daneben Leuchtmelder der Zugsicherung und Türen."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (10, 13, 18)); d = ImageDraw.Draw(im); W, D = (236, 238, 236), (92, 100, 108); c, m, r = 226 * k, 226 * k, 196 * k; vm = 160 if typ == 1462 else 190; a = lambda v: math.radians(225 - 270 * v / 200); P = lambda v, q: (c + r * q * math.cos(a(v)), m - r * q * math.sin(a(v)))
    d.ellipse((c - r, m - r, c + r, m + r), fill=(18, 22, 28), outline=D, width=4)
    for v in range(0, 201, 5): g = v % 20 == 0; d.line([P(v, .84 if g else .89 if v % 10 == 0 else .93), P(v, .975)], fill=(236, 70, 48) if v > vm else W, width=9 if g else 5)
    for v in range(0, 201, 20): d.text(P(v, .69), str(v), font=_f(42), fill=W, anchor="mm")
    n = (math.sin(a(0)), math.cos(a(0))); d.polygon([P(0, .86), (c + 13 * n[0], m + 13 * n[1]), (c - 13 * n[0], m - 13 * n[1])], fill=W); d.ellipse((c - 74, m - 74, c + 74, m + 74), fill=(210, 214, 216)); d.text((c, m), "0", font=_f(78), fill=(12, 14, 18), anchor="mm"); d.text((c, m + r * .56), "km/h", font=_f(32, False), fill=(168, 176, 182), anchor="mm")
    L = [("85", (70, 130, 255), 1), ("70", (70, 130, 255), 0), ("55", (70, 130, 255), 0), ("1000 Hz", (255, 200, 40), 0), ("500 Hz", (255, 70, 56), 0), ("Bef. 40", W, 0), ("Sifa", W, 0), ("Türen zu", (76, 214, 110), 1), ("NBÜ", (255, 200, 40), 0), ("ETCS" if typ == 4462 else "LM frei", (76, 214, 110), 0)]
    for i, (t, f, an) in enumerate(L): x0, y0 = (452 + (i % 2) * 92) * k, (30 + (i // 2) * 62) * k; d.rounded_rectangle((x0, y0, x0 + 86 * k, y0 + 54 * k), 9, fill=f if an else tuple(int(q * .17 + 9) for q in f), outline=(66, 72, 80), width=3); d.text((x0 + 43 * k, y0 + 27 * k), t, font=_f(30), fill=(8, 10, 14) if an else tuple(int(q * .62) for q in f), anchor="mm")
    y = 446 * k; d.text((30 * k, y), "Zug-/Bremskraft", font=_f(30, False), fill=(168, 176, 182), anchor="lm"); d.rectangle((226 * k, y - 22, 430 * k, y + 22), outline=D, width=3); d.line((328 * k, y - 30, 328 * k, y + 30), fill=W, width=4); d.rectangle((262 * k, y - 18, 328 * k, y + 18), fill=(240, 176, 40)); d.text((632 * k, y), "PZB 90" + (" / ETCS" if typ == 4462 else ""), font=_f(30), fill=W, anchor="rm"); return im.resize((w, h), Image.LANCZOS)


def technikbild(typ, nr, w=640, h=480):
    """Leittechnik: Zugbild mit Türen und Stromabnehmern, Fahrleitung, Bremse, Batterie."""
    k = 2; im = Image.new("RGB", (w * k, h * k), (226, 230, 232)); d = ImageDraw.Draw(im); S, B, G = (22, 28, 34), (0, 92, 130), (40, 160, 76); d.rectangle((0, 0, w * k, 40 * k), fill=B); d.text((14 * k, 20 * k), f"ET {nr}", font=_f(40), fill=(255, 255, 255), anchor="lm"); d.text(((w - 14) * k, 20 * k), "Betriebsbereit   14:32", font=_f(36), fill=(255, 255, 255), anchor="rm")
    n = 4 if typ == 1462 else 6; b = (w - 40) / n
    for i in range(n):
        x0, x1 = (20 + i * b + 2) * k, (20 + (i + 1) * b - 2) * k; mitte = 0 < i < n - 1; o, u = (72 if mitte else 84) * k, 132 * k; e = 20 * k; d.polygon([(x0, o), (x1, o), (x1, u), (x0, u)] if mitte else [(x0 + e, o), (x1, o), (x1, u), (x0, u), (x0, o + e)] if i == 0 else [(x0, o), (x1 - e, o), (x1, o + e), (x1, u), (x0, u)], fill=(250, 251, 252), outline=S, width=3)
        if mitte: d.line((x0 + 8, (o + u) / 2, x1 - 8, (o + u) / 2), fill=(170, 176, 180), width=3)
        for q in (.28, .72): x = x0 + (x1 - x0) * q; d.rectangle((x - 9, u - 44, x + 9, u - 6), fill=G)
        d.text(((x0 + x1) / 2, u + 26), "AM1M2M3M4B"[0] if i == 0 else ("B" if i == n - 1 else f"M{i}"), font=_f(26), fill=S, anchor="mm")
        if not mitte: x = x1 - 46 * k if i == 0 else x0 + 46 * k; d.line([(x - 30, o), (x + 26, o - 22), (x - 12, o - 46)], fill=S, width=5); d.line((x - 44, o - 46, x + 20, o - 46), fill=S, width=6)
    d.line((14 * k, 164 * k, (w - 14) * k, 164 * k), fill=(160, 168, 172), width=3)
    for i, (a, t, f) in enumerate((("Fahrleitung", "15,1 kV  16,7 Hz", S), ("Hauptschalter", "EIN", G), ("Türen", "zu und verriegelt", G), ("Hauptluftleitung", "5,0 bar", S), ("Hauptluftbehälter", "9,6 bar", S), ("Batterie", "114 V", S), ("Innentemperatur", "21 °C", S))): y = (188 + i * 34) * k; d.text((30 * k, y), a, font=_f(36, False), fill=(70, 80, 88), anchor="lm"); d.text(((w - 34) * k, y), t, font=_f(38), fill=f, anchor="rm")
    for i, t in enumerate(("Zug", "Türen", "Klima", "Licht", "Info", "Störung")): x0 = (8 + i * 105) * k; d.rounded_rectangle((x0, (h - 42) * k, x0 + 98 * k, (h - 8) * k), 8, fill=(196, 204, 208), outline=(110, 120, 126), width=3); d.text((x0 + 49 * k, (h - 25) * k), t, font=_f(32), fill=S, anchor="mm")
    return im.resize((w, h), Image.LANCZOS)


def funkbild(typ, nr, w=480, h=360):
    """Bedienfeld des Zugfunks (GSM-R), vereinfachte eigene Darstellung."""
    im = Image.new("RGB", (w, h), (18, 40, 70)); d = ImageDraw.Draw(im); W, C = (240, 243, 246), (150, 190, 226); d.rectangle((0, 0, w, 40), fill=(36, 70, 116)); d.text((14, 20), "GSM-R  DB", font=_f(22), fill=W, anchor="lm"); d.text((w - 14, 20), "14:32", font=_f(22), fill=W, anchor="rm")
    for i, (a, b) in enumerate((("Zugnummer", "59391"), ("Fahrzeug", nr), ("Funktion", "Tf 1"), ("Netz", "Nürnberg–Bamberg"))): y = 72 + i * 42; d.text((18, y), a, font=_f(21, False), fill=C, anchor="lm"); d.text((w - 18, y), b, font=_f(23), fill=W, anchor="rm")
    for i, t in enumerate(("Fdl", "Leitstelle", "Zugbegleiter", "Durchsage", "Telefon", "Menü")): x0, y0 = 14 + (i % 3) * 154, 250 + (i // 3) * 52; d.rounded_rectangle((x0, y0, x0 + 144, y0 + 44), 6, fill=(52, 92, 142), outline=C, width=2); d.text((x0 + 72, y0 + 22), t, font=_f(20), fill=W, anchor="mm")
    return im


# ======================================================================= Pult
class Pult:
    """Flächen des Pults als Kurven über y; Instrumente sitzen in lokalen Rahmen auf Tafel oder Platte."""

    def __init__(self): y = np.linspace(-1.33, 1.33, 45); xs = KF.KV.place(y, np.full(45, 2.350), -0.050)[:, 0] - MA.X_V; self.scheibe = lambda q: np.interp(q, y, xs)

    def kurve(self, k, y):
        y = np.asarray(y, float); b = np.clip(np.abs(y) / 1.2, 0, 1.1) ** 2; d = _d(y)
        x, z = {"scheibe": (self.scheibe(y), 2.340 + 0 * y), "mitte": (-.640 + .30 * d, 2.385 - .025 * b), "grat": (-.900 + .66 * d, 2.420 - .035 * b), "lippe": (-.932 + .66 * d, 2.408 - .035 * b), "lippe_u": (-.928 + .66 * d, 2.388 - .035 * b), "tafel_o": (-.870 + .70 * d, 2.375 - .035 * b), "tafel_u": (-1.100 + d, 2.150 + 0 * y), "platte": (-1.470 + .92 * d, 2.085 + 0 * y), "kante": (-1.482 + .92 * d, 2.068 + 0 * y), "kante_u": (-1.466 + .92 * d, 2.040 + 0 * y), "unten": (-1.230 + d, 2.015 + 0 * y), "knie": (-1.020 + .5 * d, Z_FB + 0 * y)}[k]
        return np.stack([x + 0 * y, y, z + 0 * y], -1)

    def flaeche(self, mb, mat, a, b, ya, yb, wohin, n=36):
        t = np.linspace(-1, 1, n + 1); P = np.concatenate([self.kurve(a, t * ya), self.kurve(b, t * yb)]) + [MA.X_V, 0, 0]; mb.add(P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], mat, flip_to=np.tile(np.array(wohin, float), (len(P), 1)))

    def rahmen(self, flaeche, y, t, w=0.0):
        """Lokaler Rahmen (Ursprung, rechts, oben, Normale) aus Sicht des Fahrers; t = 0 vorne/unten, 1 oben; w = Breite des Moduls,
        um die der Rahmen angehoben wird, damit die gewölbte Fläche nicht durchstößt."""
        a, b = {"tafel": ("tafel_u", "tafel_o"), "platte": ("platte", "tafel_u")}[flaeche]; P = lambda q, v=t: self.kurve(a, q) + (self.kurve(b, q) - self.kurve(a, q)) * v; e = max(.05, w * .5); o = P(y); r = P(y - e) - P(y + e); r /= np.linalg.norm(r); u = self.kurve(b, y) - self.kurve(a, y); u = u - r * (u @ r); u /= np.linalg.norm(u); n = np.cross(r, u)
        if w: o = o + n * max(float((P(y + k * w / 2, v) - o) @ n) for k in np.linspace(-1, 1, 9) for v in (max(0, t - .45), t, min(1, t + .45)))
        return o + [MA.X_V, 0, 0], r, u, n


def pult(mb, bi, M):
    P = Pult(); B, G, D = M["pult"], M["pult_hell"], M["innen_dunkel"]; T = B
    for a, b, ya, yb, mat, w in (("scheibe", "mitte", 1.32, 1.32, B, (0, 0, 1)), ("mitte", "grat", 1.32, 1.32, B, (0, 0, 1)), ("grat", "lippe", 1.32, 1.32, B, (-.5, 0, 1)), ("lippe", "lippe_u", 1.32, 1.32, B, (-1, 0, 0)), ("lippe_u", "tafel_o", 1.32, 1.32, D, (0, 0, -1)), ("tafel_o", "tafel_u", 1.32, 1.35, T, (-1, 0, 1)), ("tafel_u", "platte", 1.35, 1.35, G, (0, 0, 1)), ("platte", "kante", 1.35, 1.35, D, (-1, 0, 1)), ("kante", "kante_u", 1.35, 1.35, D, (-1, 0, 0)), ("kante_u", "unten", 1.35, 1.35, D, (0, 0, -1)), ("unten", "knie", 1.35, 1.345, M["innen_grau"], (-1, 0, 0))): P.flaeche(mb, mat, a, b, ya, yb, w)
    for y in np.linspace(-.63, .63, 22): q = P.kurve("scheibe", y) + (P.kurve("mitte", y) - P.kurve("scheibe", y)) * .28; add_box(mb, D, (.055, .042, .003), q + [MA.X_V, 0, .0025], rot=rot_y(math.radians(7)))          # Defrosterschlitze
    F = lambda fl, y, t, w=0.0: Feld(P.rahmen(fl, y, t, w))
    # Tafel: vier Bildschirme vor dem Fahrer (von links EBuLa, Fahren, Technik, Zugfunk), außen Manometer und Schalter
    for y, k, tasten in ((.396, "ebula", 8), (.132, "fahren", 0), (-.132, "technik", 0), (-.396, "funk", 8)): f = F("tafel", y, .50, .24); f.schirm(mb, M, bi[k], 0, .004 if tasten else 0, .210, .1575, tasten)
    f = F("tafel", .700, .52, .24); f.kasten(mb, M["alu"], 0, 0, .250, .225, -.02, .003, r=.004); f.manometer(mb, M, -.062, .046, [(.50, "fuge", .034), (.96, "griff_rot", .034)]); f.manometer(mb, M, .062, .046, [(.0, "fuge", .034)])
    for i, c in enumerate(("weiss", "gelb", "taster_gruen", "innen_dunkel", "weiss")): f.taster(mb, M, -.088 + i * .044, -.066, c, .011)
    f = F("tafel", .985, .52, .20); f.kasten(mb, M["alu"], 0, 0, .205, .225, -.02, .003, r=.004); f.dreh(mb, M["gelb"], 0, .040, [(.050, .003), (.048, .006)], 24); f.dreh(mb, M["griff_rot"], 0, .040, [(.018, .004), (.018, .026), (.034, .030), (.036, .040), (.028, .048), (0, .050)], 24); [f.drehschalter(mb, M, x, -.066, math.radians(w)) for x, w in ((-.060, -35), (0, 0), (.060, 35))]          # Schnellbremstaster
    f = F("tafel", -.700, .52, .24); f.kasten(mb, M["alu"], 0, 0, .250, .225, -.02, .003, r=.004)
    for i in range(8): f.drehschalter(mb, M, -.090 + (i % 4) * .060, .066 - (i // 4) * .066, math.radians((-35, 35, 0, 0, 90, 0, -35, 0)[i]))
    for i in range(5): f.taster(mb, M, -.096 + i * .048, -.070, ("weiss", "gelb", "innen_dunkel", "taster_gruen", "griff_rot")[i], .011)
    f = F("tafel", -.985, .52, .20); f.kasten(mb, D, 0, 0, .205, .225, -.03, .008, r=.006); f.dreh(mb, M["alu"], 0, .050, [(.042, .008), (.041, .015), (.036, .015)], 24); f.dreh(mb, M["weiss"], 0, .050, [(.037, .012), (0, .012)], 24)          # Uhr
    for w, l in ((math.radians(-72), .018), (math.radians(168), .027)): Q = f.R @ rot_z(w); add_box(mb, M["fuge"], (.003, l, .001), f.p(0, .050, .013) + Q @ np.array([0, l / 2, 0]), rot=Q)
    for i in range(3): f.taster(mb, M, -.05 + i * .05, -.055, ("taster_gruen", "weiss", "gelb")[i], .012)
    # Platte: Fahrbremshebel rechts, Geschwindigkeitswähler links, Tasterfelder mit Türfreigabe, Unterlage, Mikrofon, Hörer
    for y, kn, l in ((-.375, "innen_dunkel", .118), (.375, "innen_dunkel", .078)):
        f = F("platte", y, .50); f.kasten(mb, D, 0, 0, .100, .235, -.01, .010, r=.006); f.kasten(mb, M["fuge"], 0, 0, .018, .185, .009, .0115); tube(mb, M["edelstahl"], np.array([f.p(0, 0, 0), f.p(0, -.016, l)]), .008, 10); q = f.p(0, -.018, l + .010); cylinder(mb, M[kn], q - f.r * .046, q + f.r * .046, .0165, 14); add_box(mb, M[kn], (.040, .030, .040), q - f.n * .012, rot=f.R, r=.008)
        for k in range(6): f.kasten(mb, M["weiss"], .038, -.085 + .034 * k, .014, .0022, .010, .0108)
    for y, s in ((.640, 1), (-.640, -1)):
        f = F("platte", y, .52, .24); f.kasten(mb, M["alu"], 0, 0, .235, .150, -.02, .003, r=.003)
        for i in range(8): f.taster(mb, M, -.084 + (i % 4) * .056, .036 - (i // 4) * .066, (("gelb", "gelb", "weiss", "innen_dunkel", "taster_gruen", "weiss", "innen_dunkel", "weiss") if s > 0 else ("weiss", "innen_dunkel", "gelb", "gelb", "innen_dunkel", "weiss", "griff_rot", "taster_gruen"))[i], .0125)
    f = F("platte", 0, .48); add_box(mb, D, (.330, .240, .008), f.p(0, 0, .008), rot=f.R, r=.004); add_box(mb, M["weiss"], (.200, .205, .0015), f.p(0, 0, .013), rot=f.R)
    for i in range(9): add_box(mb, M["innen_grau"], (.160, .003, .0004), f.p(0, .080 - i * .019, .0141), rot=f.R)
    f = F("platte", .235, .86); tube(mb, D, fillet_path([f.p(0, 0, 0), f.p(0, 0, .15), f.p(-.03, -.10, .22)], .07), .0045, 8); add_lathe(mb, D, [(0, -.004), (.011, 0), (.012, .030), (.006, .036), (0, .037)], 12, mat4(bau.frame_from_axis(f.p(-.03, -.10, .22) - f.p(0, 0, .15)), f.p(-.03, -.10, .22)))
    f = F("platte", -1.02, .55, .08); f.kasten(mb, D, 0, 0, .075, .230, -.01, .022, r=.008); f.kasten(mb, D, 0, 0, .040, .190, .040, .064, r=.010); [f.kasten(mb, D, 0, s * .080, .052, .052, .022, .058, r=.012) for s in (-1, 1)]
    add_box(mb, M["riffelblech"], (.34, .66, .020), (X(-1.30), 0, Z_FB + .085), rot=rot_y(math.radians(-20)), r=.004); add_box(mb, D, (.24, .15, .020), (X(-1.31), -.02, Z_FB + .110), rot=rot_y(math.radians(-24)), r=.006); add_box(mb, D, (.30, .64, .06), (X(-1.24), 0, Z_FB + .040), r=.006)          # Fußstütze mit Sifa-Pedal


# ======================================================================= Raum
def decke(xh): return float(np.interp(-xh, [.795, 1.450], [3.283, 3.420]))


def raum(mb, li, M, seite):
    """Verkleidung entlang der Kopfhaut, Decke, Boden mit Stufe, Schränke, Klappsitz (Wagenseite nach Plan), Rollo."""
    wd, dk, g = M["tf_wand"], M["innen_dunkel"], M["innen_grau"]; zs = [1.15, 2.40, 2.70, 3.00, 3.20, 3.34, 3.45]; xs = [-.95, -.95, -1.00, -1.08, -1.17, -1.24, -1.30]; ga, gb = np.arange(9.8, 12.6, .12), np.arange(1.15, 3.5, .12)
    for s in (1, -1):
        K = FL.KopfSeite(s); f = KF._fst(); region(mb, K, Polygon([(X(XH - .01), 1.15), (X(XH - .01), 3.45)] + [(X(a), z) for a, z in zip(xs, zs)][::-1]).difference(f), wd, ga, gb, off=-.055, innen=True); FL.laibung(mb, K, f, .050, dk, step=.06, off0=-.008)
    zz = np.linspace(2.30, 3.45, 24); yy = np.array([float(FL.y_wange(np.array(-np.interp(z, zs, xs)), np.array(z))) for z in zz]) + .004; V = KF.KV; rand = Polygon([(a, z) for a, z in zip(yy, zz)] + [(-a, z) for a, z in zip(yy[::-1], zz[::-1])]).buffer(0); sch = KF.SICHT.buffer(.014); region(mb, V, rand.difference(sch).difference(box(-.80, 3.300, .80, 9)), dk, np.arange(-1.45, 1.46, .13), gb, off=-.055, innen=True); FL.laibung(mb, V, sch, .050, dk, step=.06, off0=-.006)
    for s in (1, -1): x = np.interp(zz, zs, xs); P = FL.KopfSeite(s).place(X(x), zz, -.062); tube(mb, dk, P, .017, 8)
    # Decke mit Leuchte und Lautsprecher
    xx = np.array([XH, -2.9, -2.4, -1.9, -1.45, -1.12, -.795]); hb = np.array([float(FL.y_wange(np.array(-x), np.array(decke(x)))) - .035 for x in xx]); P = np.array([[X(x), s * h, decke(x)] for x, h in zip(xx, hb) for s in (-1, 1)]); mb.add(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(xx) - 1)], M["innen_decke"], flip_to=np.tile([0, 0, -1.0], (len(P), 1)))
    add_box(mb, g, (.17, .66, .020), (X(-2.10), 0, 3.412), r=.005); add_box(li, M["licht_fst"], (.13, .60, .006), (X(-2.10), 0, 3.400)); add_box(mb, dk, (.10, .22, .05), (X(-1.62), .42, 3.385), r=.010); add_lathe(mb, g, [(0.0, .004), (.075, .003), (.082, 0.0)], 20, mat4(np.column_stack([[1, 0, 0], [0, -1, 0], [0, 0, -1.0]]), (X(-2.80), 0, 3.420)), smooth=False)
    # Boden, Stufe
    B, N = "boden", "boden_dunkel"; R.boden(mb, M, box(X(XH - .02), -1.35, X(X_ST), 1.35), MA.Z_HF, B); R.boden(mb, M, box(X(X_ST), -1.35, X(-.95), 1.35), Z_FB, N); R.senkrecht(mb, g, [(X(X_ST), -1.35), (X(X_ST), 1.35)], MA.Z_HF, Z_FB, (X(-9), 0)); add_box(mb, M["alu"], (.030, 2.68, .008), (X(X_ST + .013), 0, Z_FB + .002), r=.002)
    # Schränke beiderseits der Tür, Klappsitz davor, niedrige Schränke unter den Seitenfenstern
    for s in (1, -1):
        q = Polygon([(.390, 1.20), (1.335, 1.20), (1.335, 2.90), (1.300, 3.20), (1.255, 3.42), (.390, 3.42)]); q = q if s > 0 else SA.scale(q, -1, 1, origin=(0, 0)); extrude_2d(mb, wd, q, .425, plane_map((X(XH), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))); xf = X(XH + .4255)
        for a, b in ((.400, .860), (.870, 1.300)): lo, hi = sorted((s * a, s * b)); ra = box(lo, 1.30, hi, 3.05); R.ebene_x(mb, M["fuge"], ra.difference(ra.buffer(-.004)), xf, 1); cylinder(mb, M["edelstahl"], (xf, s * (a + .06), 2.15), (xf + .007, s * (a + .06), 2.15), .013, 12)
        add_box(mb, wd, (.66, .32, .60), (X(-2.23), s * 1.195, Z_FB + .30), r=.012); add_box(mb, dk, (.64, .30, .010), (X(-2.23), s * 1.190, Z_FB + .604), r=.003)
    T = np.eye(4); T[:3, 3] = (X(XH + .428), seite * .735, MA.Z_HF); mb.extend(SI.klappsitz(M), T); add_box(mb, M["griff_rot"], (.13, .13, .42), (X(XH + .50), -seite * 1.02, MA.Z_HF + .27), r=.045)          # Feuerlöscher
    # Rollo: Kassette, weiße Bahn, Griffleiste
    p = [V.place(np.array([0.0]), np.array([z]), -.085)[0] for z in (3.300, 3.055)]; cylinder(mb, M["alu"], (p[0][0] - .015, -.74, p[0][2] - .010), (p[0][0] - .015, .74, p[0][2] - .010), .024, 14); W = np.array([[p[0][0], -.715, p[0][2]], [p[0][0], .715, p[0][2]], [p[1][0], .715, p[1][2]], [p[1][0], -.715, p[1][2]]]); [mb.add(W + [n * .0015, 0, 0], [(0, 1, 2, 3)], M["rollo"], flip_to=np.tile([float(n), 0, 0], (4, 1))) for n in (1, -1)]; cylinder(mb, M["alu"], (p[1][0], -.73, p[1][2]), (p[1][0], .73, p[1][2]), .009, 12)


EIGEN = ("alu", "boden", "boden_dunkel", "innen_decke", "edelstahl", "innen_dunkel", "innen_grau", "schale", "monitor", "riffelblech", "weiss", "gelb", "gruen", "griff_rot", "fuge", "sitz_fuss", "armlehne_grau", "innen_schwarz", "rot_notruf")


def eigene_stoffe(M):
    """Stoffe, die auch im Fahrgastraum vorkommen, als eigene Kopien: So lassen sich beide Räume getrennt beleuchten."""
    E = dict(M)
    for k in EIGEN:
        n = M[k].name + " Fst"; m = bau.bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n
        E[k] = m
    E.update(schwarz_glanz=E["monitor"], silber=E["alu"], taster_gruen=E["gruen"], sitz_grau=E["schale"], stoff2=M["stoff_tf"], stoff1=M["stoff_tf"]); return E


def baue_fuehrerstand(w, M, name, ka):
    E = eigene_stoffe(M); L = MT.LICHTER; B = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=.18, emit_strength=L[n][1]); nr = f"{w.typ} {w.zug:03d}" if not isinstance(w.zug, str) else str(w.zug)
    bi = dict(fahren=B("Licht_Anzeige_Tacho", fahrbild(w.typ)), ebula=B("Licht_Anzeige_EBuLa", ebulabild(MA.ZIELE[0])), technik=B("Licht_Anzeige_Technik", technikbild(w.typ, nr)), funk=B("Licht_Anzeige_Zugfunk", funkbild(w.typ, nr)))
    mb, li, s = MeshBuilder(), MeshBuilder(), MeshBuilder(); pult(mb, bi, E); sitz612(s, E, -1.86 + 0.0, 0.0); T = np.eye(4); T[:3, 3] = (MA.X_V - MA6.X_K, 0, Z_FB - Z6); mb.extend(s, T); raum(mb, li, E, 1 if (w.typ == 1462 and w.name == "B") else -1)
    mb.build(name + "_Fuehrerstand", None, ka); li.build(name + "_Licht_Fuehrerstand", None, ka); print(f"  Führerstand {w.name}: {SI.flaechen(mb)} Dreiecke", flush=True)
