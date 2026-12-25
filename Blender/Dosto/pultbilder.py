"""Zeichnungen für den Führerstand des Steuerwagens: Schilderbogen (Pultplatten, Gerätefronten, Schaltertafel) und Bildschirme.

Alles ist selbst gezeichnet. Anordnung, Maße und Aufschriften sind nach Bildern des Originalplatzes vermessen (README). Jede Zeichnung
benutzt die Koordinaten des Bauteils in Millimetern, a nach rechts, b nach oben; der Bogen merkt sich die Lage für die Bildkoordinaten."""
import math
import numpy as np
from PIL import Image, ImageDraw

from fuehrerstand612 import _f

W, GRUND, TIEF = (233, 236, 234), (47, 53, 62), (22, 25, 30)          # Schrift, Platte, Vertiefung
NACHT, LINIE = (24, 31, 60), (196, 201, 212)          # Bildschirmgrund und -linien


# ======================================================================= Stift und Bogen
class Stift:
    """Zeichnet in Millimetern: a nach rechts, b nach oben."""

    def __init__(self, im, a0, b1, k): self.im, self.d, self.a0, self.b1, self.k = im, ImageDraw.Draw(im), a0, b1, k

    def q(self, a, b): return (a - self.a0) * self.k, (self.b1 - b) * self.k

    def w(self, mm): return max(1, int(round(mm * self.k)))

    def linie(self, pts, w=.5, f=W, zu=False, rund=True):
        P = [self.q(*p) for p in pts]; P = P + P[:1] if zu else P; self.d.line(P, fill=f, width=self.w(w), joint="curve"); r = self.w(w) / 2
        if rund and r > 1: [self.d.ellipse((x - r, y - r, x + r, y + r), fill=f) for x, y in (P[0], P[-1])]

    def vieleck(self, pts, f=W): self.d.polygon([self.q(*p) for p in pts], fill=f)

    def kreis(self, a, b, r, f=None, rand=None, w=.5): x, y = self.q(a, b); r *= self.k; self.d.ellipse((x - r, y - r, x + r, y + r), fill=f, outline=rand, width=self.w(w) if rand else 0)

    def bogen(self, a, b, r, w0, w1, w=.5, f=W): x, y = self.q(a, b); r *= self.k; self.d.arc((x - r, y - r, x + r, y + r), -w1, -w0, fill=f, width=self.w(w))          # Winkel in Grad, gegen den Uhrzeigersinn

    def feld(self, a, b, w, h, r=0.0, f=None, rand=None, d=.5): x0, y0 = self.q(a - w / 2, b + h / 2); x1, y1 = self.q(a + w / 2, b - h / 2); self.d.rounded_rectangle((x0, y0, x1, y1), r * self.k, fill=f, outline=rand, width=self.w(d) if rand else 0)

    def text(self, a, b, t, h, f=W, fett=True, anker="mm", zeile=1.25):
        """h = Schriftgröße in mm (Versalien etwa 0,73 h)."""
        z = t.split("\n"); s = _f(max(4, int(round(h * self.k))), fett)
        for i, q in enumerate(z): self.d.text(self.q(a, b + ((len(z) - 1) / 2 - i) * h * zeile), q, font=s, fill=f, anchor=anker)

    def schraube(self, a, b, r=4.6, hell=(150, 156, 163)): self.kreis(a, b, r, hell); self.kreis(a, b, r * .52, (58, 63, 70)); self.kreis(a, b, r * .30, (30, 33, 38))


class Bogen:
    """Packt Zeichnungen verschiedener Größe in ein Bild. frei: Liste freier Rechtecke (größte Rechtecke, kürzeste Restseite)."""

    def __init__(self, b=2048, h=2048, rand=3, grund=GRUND, ss=2): self.im = Image.new("RGB", (b, h), grund); self.frei = [(0, 0, b, h)]; self.lage = {}; self.rand, self.ss = rand, ss

    def _platz(self, w, h):
        best = None
        for x, y, b, t in self.frei:
            if w <= b and h <= t: q = (min(b - w, t - h), max(b - w, t - h)); best = (q, x, y) if best is None or q < best[0] else best
        if best is None: raise ValueError(f"Schilderbogen zu klein für {w} x {h}")
        self._sperren(best[1], best[2], w, h); return best[1], best[2]

    def _sperren(self, x, y, w, h):
        neu = []
        for fx, fy, fb, ft in self.frei:
            if x >= fx + fb or x + w <= fx or y >= fy + ft or y + h <= fy: neu.append((fx, fy, fb, ft)); continue
            if x > fx: neu.append((fx, fy, x - fx, ft))
            if x + w < fx + fb: neu.append((x + w, fy, fx + fb - x - w, ft))
            if y > fy: neu.append((fx, fy, fb, y - fy))
            if y + h < fy + ft: neu.append((fx, y + h, fb, fy + ft - y - h))
        self.frei = [q for i, q in enumerate(neu) if min(q[2:]) > 24 and not any(j != i and p[0] <= q[0] and p[1] <= q[1] and p[0] + p[2] >= q[0] + q[2] and p[1] + p[3] >= q[1] + q[3] and (p != q or j < i) for j, p in enumerate(neu))]

    def neu(self, name, a0, b0, a1, b1, k, zeichne, grund=GRUND, loch=()):
        """Zeichnung für den Bereich a0…a1, b0…b1 (mm) mit k Bildpunkten je mm; loch: Bereiche, die für andere Schilder frei bleiben."""
        w, h, s, r = int(round((a1 - a0) * k)), int(round((b1 - b0) * k)), self.ss, self.rand; im = Image.new("RGB", (w * s, h * s), grund); zeichne(Stift(im, a0, b1, k * s)); im = im.resize((w, h), Image.LANCZOS); x, y = self._platz(w + 2 * r, h + 2 * r); A = np.pad(np.asarray(im), ((r, r), (r, r), (0, 0)), mode="edge"); self.im.paste(Image.fromarray(A), (x, y)); self.lage[name] = (x + r, y + r, k, a0, b1, a1, b0)
        for p0, q0, p1, q1 in loch: X0, Y0, X1, Y1 = x + r + int(math.ceil((p0 - a0) * k)) + 2, y + r + int(math.ceil((b1 - q1) * k)) + 2, x + r + int((p1 - a0) * k) - 2, y + r + int((b1 - q0) * k) - 2; self.frei.append((X0, Y0, X1 - X0, Y1 - Y0))

    def bereich(self, name): _, _, _, a0, b1, a1, b0 = self.lage[name]; return a0, b0, a1, b1

    def uv(self, name, ab): x, y, k, a0, b1 = self.lage[name][:5]; ab = np.atleast_2d(np.asarray(ab, float)); B, H = self.im.size; return np.column_stack([(x + (ab[:, 0] - a0) * k) / B, 1 - (y + (b1 - ab[:, 1]) * k) / H])


# ======================================================================= Zeichen
def _wagen(s, a, b, n=4, w=4.2, h=3.0, d=.45):
    for i in range(n): s.feld(a + (i - (n - 1) / 2) * (w + .7), b, w, h, .4, None, W, d)
def _lok(s, a, b, w=17, h=6.2, d=.7): s.vieleck([(a - w * .5, b), (a - w * .42, b + h * .55), (a - w * .30, b + h * .55), (a - w * .24, b + h), (a + w * .24, b + h), (a + w * .30, b + h * .55), (a + w * .42, b + h * .55), (a + w * .5, b)], W); s.linie([(a - w * .62, b - 1.6), (a + w * .62, b - 1.6)], d); s.kreis(a, b + h * .48, h * .36, GRUND); s.kreis(a, b + h * .48, h * .20, W)
def _stromabnehmer(s, a, b, h=9.0, d=.7): s.linie([(a + h * .30, b - h * .45), (a - h * .42, b), (a + h * .16, b + h * .42)], d); s.linie([(a - h * .42, b + h * .46), (a + h * .62, b + h * .46)], d * 1.2); s.linie([(a - h * .1, b - h * .46), (a + h * .5, b - h * .46)], d)
def _hs(s, a, b, h=11.0, d=.7): s.linie([(a, b + h * .5), (a, b + h * .18)], d); s.linie([(a - h * .24, b + h * .16), (a + h * .06, b - h * .26)], d * 1.2); s.linie([(a, b - h * .30), (a, b - h * .52)], d); s.vieleck([(a + h * .10, b - h * .34), (a - h * .06, b - h * .30), (a + h * .08, b - h * .16)], W); s.kreis(a, b + h * .20, d * .9, W)
def _luefter(s, a, b, r=7.2, d=.8):
    for w in (22, 202): c, t = math.cos(math.radians(w)), math.sin(math.radians(w)); s.vieleck([(a, b)] + [(a + r * (u * c - v * t), b + r * (u * t + v * c)) for u, v in ((.25, .16), (.80, .24), (1.0, .10), (1.0, -.10), (.80, -.12), (.25, -.05))], W)
    s.linie([(a, b), (a, b - r * 1.15)], d)
def _verdichter(s, a, b): s.feld(a, b + 6.0, 9.6, 9.0, .6, None, W, .8); [s.linie([(a - 4.6, b + 3.6 + i * 2.0), (a + 4.6, b + 3.6 + i * 2.0)], .6) for i in range(3)]; s.kreis(a, b - 5.6, 6.9, GRUND, W, .9); s.kreis(a, b - 5.6, 4.4, None, W, .8); s.kreis(a, b - 5.6, 1.4, W)
def _tuer(s, a, b, h=7.6, d=.6): [s.feld(a + i * 3.0, b, 2.3, h, .2, None, W, d) for i in (-1, 0, 1)]; [s.vieleck([(a + g * 9.4, b), (a + g * 6.2, b + 1.7), (a + g * 6.2, b - 1.7)], W) for g in (-1, 1)]
def _fernlicht(s, a, b, h=8.0, schraeg=0.0, voll=False):
    P = [(a + h * .95 * math.cos(t) * .62, b + h * .5 * math.sin(t)) for t in np.linspace(math.pi / 2, -math.pi / 2, 14)]; s.vieleck(P, W) if voll else s.linie(P, .7, zu=True); [s.linie([(a - 1.0, b + v * h), (a - h * .92, b + v * h - schraeg)], .75) for v in (.42, .14, -.14, -.42)]
def _lampe(s, a, b, r=3.0, d=.6): s.kreis(a, b, r, None, W, d); [s.linie([(a - r * .7 * g, b - r * .7), (a + r * .7 * g, b + r * .7)], d) for g in (-1, 1)]
def _birne(s, a, b, r=2.8, d=.6): s.kreis(a, b + r * .4, r, None, W, d); s.feld(a, b - r * .95, r * .95, r * .8, .2, W); [s.linie([(a + math.cos(t) * r * 1.4, b + r * .4 + math.sin(t) * r * 1.4), (a + math.cos(t) * r * 1.9, b + r * .4 + math.sin(t) * r * 1.9)], d) for t in np.radians([20, 90, 160])]
def _uhr(s, a, b, r=4.6, d=.8): s.kreis(a, b, r, None, W, d); s.linie([(a, b), (a + r * .55, b + r * .5)], d); s.kreis(a, b, r * .18, W)
def _platz(s, a, b, h=13.0, d=.7): s.linie([(a - 5.6, b - h * .5), (a - 3.4, b + h * .46), (a + 5.4, b + h * .46), (a + 5.4, b - h * .5)], d); s.kreis(a - .6, b + .6, 1.7, W); s.vieleck([(a - 2.6, b - 1.6), (a + 1.6, b - 1.6), (a + 1.2, b - 5.6), (a - 2.8, b - 5.6)], W); s.linie([(a + 1.4, b - 3.2), (a + 4.6, b - 1.2)], d * 1.3); s.linie([(a - 1.0, b + 4.0), (a + 2.2, b + 4.0)], 1.5)
def _bremse(s, a, b, h=8.0, n=3, d=.7): [s.linie([(a + (i - (n - 1) / 2) * 2.7, b + h / 2), (a + (i - (n - 1) / 2) * 2.7, b - h / 2)], 1.5, rund=False) for i in range(n)]; [s.vieleck([(a + g * (n * 1.35 + 1.0), b), (a + g * (n * 1.35 + 4.0), b + 2.3), (a + g * (n * 1.35 + 4.0), b - 2.3)], W) for g in (-1, 1)]
def _lautsprecher(s, a, b, h=6.0, f=W, d=.6): s.vieleck([(a - h * .7, b + h * .17), (a - h * .36, b + h * .17), (a, b + h * .46), (a, b - h * .46), (a - h * .36, b - h * .17), (a - h * .7, b - h * .17)], f); [s.bogen(a - h * .06, b, h * r, -46, 46, d, f) for r in (.36, .60, .84)]
def _horn(s, a, b, h=5.0, d=.6): s.vieleck([(a - h, b + .6), (a + h * .2, b + .6), (a + h, b + h * .5), (a + h, b - h * .5), (a + h * .2, b - .6), (a - h, b - .6)], W)
def _hoerer(s, a, b, w=9.0, f=W, d=1.6): s.linie([(a - w * .5, b), (a + w * .5, b)], d, f); [s.linie([(a + g * w * .5, b + 2.4), (a + g * w * .5, b - 2.4)], d, f) for g in (-1, 1)]
def _wischer(s, a, b, r=8.5, d=.8): s.linie([(a, b), (a - r * .72, b + r * .72)], d * 1.3); s.linie([(a - r * 1.02, b + r * .36), (a - r * .36, b + r * 1.02)], d); s.bogen(a, b, r, 40, 140, d * .7)
def _schnee(s, a, b, r=4.2, d=.7, f=(30, 34, 40)): [s.linie([(a - r * math.cos(t), b - r * math.sin(t)), (a + r * math.cos(t), b + r * math.sin(t))], d, f) for t in np.radians([0, 60, 120])]
def _thermo(s, a, b, f, h=11.0): s.linie([(a, b + h / 2), (a, b - h * .25)], 1.6, f); s.kreis(a, b - h * .36, 1.9, f)
def _propeller(s, a, b, r, f=(30, 34, 40)): [s.vieleck([(a, b)] + [(a + r * math.cos(math.radians(w + u)), b + r * math.sin(math.radians(w + u))) for u in (-20, 0, 24)], f) for w in (90, 210, 330)]
def _warm(s, a, b, h=6.5, f=(30, 34, 40)): [s.linie([(a + (i - 1) * 2.6 + .8 * math.sin(t * 6.28), b + (t - .5) * h) for t in np.linspace(0, 1, 9)], .7, f) for i in range(3)]


# ======================================================================= Pultplatten (Maße in mm, Lage siehe pultdo.py)
P_LINKS = [(6, -12), (6, -138), (104, -203), (366, -203), (373, -12)]
P_MITTE = [(-210, 52), (166, 52), (219, 1), (219, -86), (-206, -86)]
KIPP_LINKS = dict(verdichter=(33, -72), luefter=(70, -72), stromabnehmer=(233, -72), hauptschalter=(280, -72), frei=(150, -158), wachsam=(188, -158))
KIPP_MITTE = dict(zuglicht=(-107, -16), sand=(-67, -16), loesen=(-27.5, -16), helligkeit=(12, -16), spitzenlicht=(64, -16), pultlicht=(103, -16))


def _schlitz(s, a, b, w=20, h=44): s.feld(a, b, w + 7, h + 7, 1.2, None, (74, 81, 91), .6); s.feld(a, b, w, h, .8, TIEF, (30, 34, 40), .8)


def platte_links(s):
    [s.schraube(*p) for p in ((174, -21), (363, -46), (66, -170), (357, -187))]; [_schlitz(s, *p) for p in KIPP_LINKS.values()]
    s.text(47, -36, "I", 7); s.text(84, -36, "I", 7); _verdichter(s, 33, -112); s.text(70, -104, "0", 6.2); _luefter(s, 70, -117)
    _stromabnehmer(s, 252, -34, 9); _stromabnehmer(s, 256, -90, 9); _stromabnehmer(s, 221, -115, 9.5); s.text(231.5, -115, "+", 6); _lok(s, 246, -117, 15, 5.6); _hs(s, 280, -115); s.text(304, -75, "0", 7); s.text(353, -60, "START", 6.4)
    s.feld(325, -114, 8, 9, 1.6, W); s.linie([(326.4, -111), (323.8, -114.4), (326.2, -114.4), (323.8, -117.6)], .8, GRUND); _wagen(s, 325, -126, 5, 4.6, 3.6, .55); s.linie([(311, -130), (339, -130)], .8)
    s.text(112, -190, "PZB\nBefehl", 5.6); s.text(150, -190.5, "PZB\nFrei", 5.6); s.text(188, -190.5, "PZB\nWachsam", 5.6)


def platte_mitte(s):
    [s.schraube(*p) for p in ((-186, 40), (-9, 42), (-183, -78), (-8, -77), (163, -76))]; [_schlitz(s, *p) for p in KIPP_MITTE.values()]
    [s.vieleck([(-166 + g * 30, -20), (-166 + g * 25, -17), (-166 + g * 25, -23)], W) for g in (-1, 1)]; _tuer(s, -165, -68); _wagen(s, -107, 24, 5, 5.0, 4.0, .6); _lampe(s, -107, -53, 3.4, .8); _wagen(s, -107, -63, 5, 5.4, 4.2, .6); s.linie([(-122, -67.2), (-92, -67.2)], .8)
    _lok(s, -68, -59, 18, 6.6); [s.kreis(-55 + i * 1.5, -50 - i * 2.6, .8, W) for i in range(4)]; s.vieleck([(-58, -47), (-52, -47), (-55, -51)], W); _lok(s, -27.5, -59, 18, 6.6); [s.vieleck([(-27.5 + g * 15, -57), (-27.5 + g * 11, -54.6), (-27.5 + g * 11, -59.4)], W) for g in (-1, 1)]
    s.feld(3, 24, 6, 9, .6, W); s.feld(22, 24, 6, 9, .6, None, W, .8); _fernlicht(s, 14, -54, 9.0); _fernlicht(s, 40, 6, 8.0, 2.0, True); _fernlicht(s, 40, -12, 8.0, 0.0, True); _birne(s, 59, -51); _uhr(s, 70, -58)
    s.linie([(94, 22), (97, 34), (100, 42)], 1.0); s.vieleck([(94, 40), (101, 45), (104, 40), (97, 35)], W); _platz(s, 103, -57); s.vieleck([(140, -63), (145, -60.4), (145, -65.6)], W); s.linie([(145, -63), (150, -63)], .8); s.kreis(154, -63, 3.4, None, W, .8); _lautsprecher(s, 165, -63, 5.4)


def platte_gas(s): s.vieleck([(52, 48), (62, 48), (57.2, -46)], W); s.text(67.5, 44, "Z", 9); s.text(69, -52, "1", 7); s.text(70.5, -62, "0", 7); s.text(46, -62, "0", 7)


ZUGBREMSE = ((56, "FÜ"), (38, "FA"), (13, "1A"), (6.3, "1B"), (-.4, "2"), (-7, "3"), (-13.6, "4"), (-20.2, "5"), (-26.8, "6"), (-35, "VB"), (-62, "SB"))
EBREMSE = ((45, "0"), (13, "1A"), (6.3, "1B"), (-.4, "2"), (-7, "3"), (-13.6, "4"), (-20.2, "5"), (-27, "6"), (-37, "VB"))


def platte_bremse(marken, a0, a1):
    """Skala links neben dem Bremshebel; der Streifen läuft schräg mit dem Rand der Platte."""
    def z(s):
        for b, t in marken: a = a0 + (a1 - a0) * (b - 83) / -173; s.text(a + 6.4, b, t, 5.4, anker="rm"); s.feld(a + 11.6, b, 7.4, 1.6 if len(t) < 2 or t[0] == "1" else 2.2, 0, W)
    return z


def platte_direkt(s):
    for b, g, t in ((21, 1, "Lösen"), (-23, -1, "Bremsen")): s.linie([(-60.5, b - g * 12), (-60.5, b + g * 7)], 1.7, rund=False); s.vieleck([(-60.5, b + g * 14), (-64.2, b + g * 6), (-56.8, b + g * 6)], W); s.text(-58.4, b - g * 11.5, t, 4.0, anker="lm")


def platte_lzb(s): _bremse(s, 35, 22, 9.5, 4, .8); s.text(33, -4, "PZB\nLZB", 4.6); _bremse(s, 31, -25, 9.5, 3, .8)


def platte_wischer(s):
    _wischer(s, 26, 98, 8); s.linie([(40, 102), (54, 102)], 1.2); s.text(48, 80, "0", 7); s.text(66, 74, "I", 7); s.text(78, 60, "II", 7); [s.linie([(8 + i * 3.2, 58), (11 + i * 3.2, 66)], 1.1) for i in range(4)]; s.linie([(26 + 5 * math.sin(t), 74 + 3 * math.sin(2 * t)) for t in np.linspace(0, 6.3, 20)], .9); s.bogen(48, 34, 30, 30, 150, .6, (120, 126, 134))
    [s.kreis(14 + i * 4, 10 + (i % 2) * 5, 1.2, W) for i in range(4)]; s.schraube(5, 5, 2.6); s.schraube(91, 5, 2.6); s.schraube(5, 105, 2.6); s.schraube(91, 105, 2.6)


# ======================================================================= Gerätefronten
MFD_O = ((-108.7, "☼"), (-86.4, ""), (-64.6, "i"), (-31.6, "St"), (1.4, "V>0"), (23, "V=0"), (45.1, "o"), (67.2, "h"), (89.9, "UD"))
MFD_R = ((169.5, "C"), (147, "a"), (124.6, "v"), (91, "E"), (58.2, "q"))


def _taste(s, a, b, w=19.0, h=19.0, t="", f=(150, 156, 164)):
    s.feld(a, b, w, h, 2.2, (50, 57, 67), f, .9); x, y = a - w / 2 + 3.0, b + h / 2 - 3.4
    if t in ("☼", "o"): s.kreis(x + 1.6, y - 1.4, 2.0, None, W, .5); [s.linie([(x + 1.6 + 2.6 * math.cos(q), y - 1.4 + 2.6 * math.sin(q)), (x + 1.6 + 3.4 * math.cos(q), y - 1.4 + 3.4 * math.sin(q))], .4) for q in np.arange(0, 6.2, .785)]
    elif t == "h": s.kreis(x + 1.8, y - 1.4, 2.6, None, W, .5); s.bogen(x + 1.8, y - 1.4, 1.4, 90, 270, 2.6)
    elif t in ("a", "v"): g = 1 if t == "a" else -1; s.vieleck([(a, b + g * 4.2), (a - 4.4, b - g * 3.0), (a + 4.4, b - g * 3.0)], W)
    elif t == "q": s.feld(a, b, 6.0, 6.0, .3, W)
    elif t: s.text(a - w / 2 + 2.4, b + h / 2 - 4.4, t, 4.6, anker="lm", fett=False)


def mfd(s):
    """Rahmen eines Modularen Führerraumanzeigegeräts mit Tasten; Schirm x -116…104, y 32…193."""
    s.feld(-6, 112.5, 226, 167, 1.5, (12, 14, 18), (30, 34, 40), 1.0)
    for a, t in MFD_O: _taste(s, a, 205.8, 41.5 if t == "St" else 19.0, 19.0, t)
    for b, t in MFD_R: _taste(s, 120, b, 19.0, 40.5 if t == "E" else 19.0, t)
    [_taste(s, -107.6 + i * 22.1, 14.8, 19.0, 19.0, str((i + 1) % 10)) for i in range(10)]; s.text(128, 24, "MFA", 4.2, (120, 128, 138), False)


def ebula(s):
    """Rahmen des EBuLa-Bordgeräts: kleine gerundete Tasten, Haltegriffe an beiden Seiten."""
    t = lambda a, b, w=11.6: (s.feld(a, b, w, 11.6, 2.8, (92, 90, 84), (232, 230, 220), 1.5), s.feld(a - w * .18, b + 1.6, 3.4, 3.0, .8, (232, 230, 220)))
    s.feld(-41.3, 121.5, 207, 157, 1.2, (12, 14, 18), (30, 34, 40), 1.0); [t(a, 210) for a in (-136.7, -114.3, -91.9, -32.3, -9.7, 13, 35.7, 58.3)]; t(-61, 210, 27.5); [t(83, b) for b in (189.4, 160.6, 131.1, 102.6, 73.9, 45.8)]; [t(-141 + i * 21.7, 30) for i in range(10)]; s.linie([(-198, 224), (-198, 14)], .8, (30, 34, 40))


def funk(s):
    """Front des Zugfunkgeräts (mittlerer, erhabener Teil)."""
    k = lambda a, b, t="", w=15.4: (s.feld(a, b, w, 15.4, .8, (40, 46, 54), W, 1.0), s.text(a, b, t, 8.2) if t else None)
    s.feld(-1, 54.5, 206, 83, 1.5, (12, 14, 18), (30, 34, 40), 1.0); [k(-115, b, t) for b, t in ((85, "11"), (68.6, "12"), (52.2, "13"), (35.8, "14"))]; [k(-142, b) for b in (71, 54.6, 38.2, 21.8)]; [k(-71 + i * 16.9, 3.6, str((i + 1) % 10)) for i in range(10)]; [k(119, b, t) for b, t in ((80, "R"), (23, "E"))]; k(119, 56.5); k(119, 40)
    s.vieleck([(119, 61.5), (113.8, 52.5), (124.2, 52.5)], W); s.vieleck([(119, 35), (113.8, 44), (124.2, 44)], W); s.text(-142, 71, "12", 6.4); [s.bogen(-142 + g * 8.2, 71, 5, 120 if g > 0 else -60, 240 if g > 0 else 60, .9) for g in (-1, 1)]; [s.linie([(-147, 58.2 - i * 2.4), (-137, 58.2 - i * 2.4)], .8) for i in range(4)]; _lautsprecher(s, -142, 38.2, 9); _hoerer(s, -142, 21.8); s.kreis(-139, 99, 13.5, (60, 20, 24))


def ft95(s):
    """Bedienteil der Fahrgastinformation: grüne Anzeige, weiße Tasten."""
    T = lambda a, b, t, w=12.6, h=8.8: (s.feld(a, b, w, h, .5, (238, 236, 222)), s.text(a, b, t, 6.0, (28, 31, 36), False) if t else None)
    s.feld(94.5, 45.5, 95, 47, 2.5, (40, 46, 54), (24, 27, 32), 1.0); s.feld(94.2, 45.5, 77, 27.5, .6, (12, 14, 18)); B = (28, 31, 36); [T(34, b, t) for b, t in ((67.5, "L/R"), (56.7, ""), (45.9, ""), (35.1, ""), (24.3, "H"))]; s.kreis(34, 56.7, 2.9, None, B, .6); s.linie([(34, 56.9), (34, 60.4)], .7, B); s.linie([(29.6, 44.2), (34, 47.6), (38.4, 44.2)], .8, B); s.linie([(29.6, 36.8), (34, 33.4), (38.4, 36.8)], .8, B)
    for i, z in enumerate((("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("<", "0", "#"), ("C", "", "OK"))):
        for j, t in enumerate(z): a, b = 153.6 + j * 15.3, 64 - i * 10.95; T(a, b, "" if t in "<#" else t, 13.2, 9.4); s.linie([(a + 4, b), (a - 4, b), (a - 2, b + 1.6)], .7, B) if t == "<" else s.feld(a, b, 6.4, 4.2, .4, None, B, .6) if t == "#" else None


def drehschild(art):
    """Weiße Platte 54 x 52 mm eines Drehschalters am Unterschrank."""
    B = (30, 34, 40); w = (236, 237, 233)
    def z(s):
        s.feld(0, 0, 54, 52, 1.0, w, B, 1.4)
        if art == 0: s.text(0, 19.5, "0", 5.4, B); s.text(-19, 10, "I", 5.4, B); s.text(19, 10, "II", 5.4, B); s.text(-15, -20, "AUTO", 4.6, B); s.text(15, -20, "TEST", 4.6, B)
        elif art in (1, 2, 3): s.text(0, 19.5, "AUS", 4.8, B); s.text(-18.5, 11, "EIN", 4.6, B); s.text(17, 11, ("AUTO", "EIN", "EIN")[art - 1], 4.6, B); s.text(0, -21, ("Spiegelheizung", "Scheibenheizung", "Fußraumheizung")[art - 1], 4.0, B, False)
        elif art in (4, 5):
            s.bogen(0, -2, 20.5, 5, 175, .9, B); s.bogen(0, -2, 17.5, 5, 175, .5, B)
            if art == 4: _propeller(s, -20, -17, 2.6, B); _propeller(s, 19, -17, 5.4, B)
            else: _thermo(s, -20, -15, (60, 110, 190)); _thermo(s, 20, -15, (196, 40, 44))
        else: s.text(0, 19.5, "AUS", 4.8, B); _schnee(s, -18, 9); _warm(s, 18, 10); _propeller(s, 18, -8, 4.0, B); _warm(s, -18, -14, 5.0)
    return z


# ======================================================================= Schaltertafel hinter dem Führer (a vom Kasten nach vorn gezählt, b = Höhe über Boden der Reihe)
AUTOMATEN = [["Stromversorgung|DCPU1|22F01", "Stromversorgung|DCPU2|22F02", "FMZ / ZMS||22F20", "Batterieschütz||32F10", "Zugfunk||45F01", "Steuerung|Signalleuchten|51F01", "Beleuchtung|Führerraum|52F11", "Thermofach||42F21"], ["Steuerung|Sanden|73F02", "Steuerstrom||22F02", "DC/DC Wandler|Bus-Versorgung|32F01", "DC/DC Wandler|Bus-Versorgung|32F02", "Sifa||43F01", "Wasch-|anlage|71F01", "Makrofon||71F11", "Spurkranz-|schmierung|75F01"], ["PZB||44F01", "Ebula||45F10", "Fis||45F21", "Freigabe|DCPU1|22F11", "Freigabe|DCPU2|22F12", "PZB|Störschalter|44F10", "Überbrückung|Traktionssperre|46F07", "NPÜ / ep|Steuerung|46F11", "NPÜ / ep|Leistung|46F12"]]
LMITTE = (-1, -1, 3.5)          # Trennstelle der Schilderstreifen auf dem Bogen
MITTE_3 = [-127, -91, -55, -28, -10, 17, 44, 72, 107]          # Mitten der dritten Reihe, dort stehen vier schmale Automaten


def leiste(i):
    def z(s):
        for k, t in enumerate(AUTOMATEN[i]): a = -127 + 36 * k if i < 2 else MITTE_3[k]; q = t.split("|"); [s.text(a, b, u, 4.0 if len(u) < 13 else 3.3, fett=False) for b, u in zip((8.6, 3.4, -5.4), q) if u]
    return z


def drehplatte(art):
    def z(s):
        [s.kreis(a, b, 1.2, (18, 20, 24)) for a in (-30, 30) for b in (-28, 28)]
        if art == "signal": s.text(0, 25, "0", 6.4); s.kreis(-24, 23, 2.0, None, W, .7); s.kreis(-27, 16, 2.1, (206, 40, 44)); [s.kreis(a, b, 2.1, W) for a, b in ((24, 23), (20.5, 16.5), (27.5, 16.5))]; s.text(0, -27, "SIGNALLEUCHTEN", 4.8)
        elif art == "sifa": s.text(0, 27, "SIFA", 5.0); s.text(0, 20, "I", 6.0); s.text(24, 0, "0", 6.4)
        else: s.text(0, 27, "I", 7.0); s.text(32, 0, "0", 7.0); s.text(0, -29, "BATTERIEHAUPTSCHALTER", 4.8)
    return z


def spannung(s):
    """Voltmeter 0…40 V, Zeiger steht auf 25 V."""
    s.feld(0, 0, 66, 66, 2, (20, 23, 27)); s.feld(0, 0, 58, 58, 1, (30, 34, 39)); q = lambda v: math.radians(205 - 230 * v / 40)
    for v in range(0, 41): c, t = math.cos(q(v)), math.sin(q(v)); r = 17.5 if v % 10 == 0 else 19.2 if v % 5 == 0 else 20.4; s.linie([(r * c, 3 + r * t), (22 * c, 3 + 22 * t)], .5, rund=False); s.text(26 * c, 3 + 26 * t, str(v), 4.6) if v % 10 == 0 else None
    s.bogen(0, 3, 22.6, 205 - 230 * 30 / 40, 205 - 230 * 16.8 / 40, .9, (206, 40, 44)); s.linie([(0, 3), (20 * math.cos(q(25)), 3 + 20 * math.sin(q(25)))], .9, (238, 190, 60)); s.kreis(0, 3, 5, (30, 34, 39), W, .7); s.linie([(-2.4, 6), (2.4, 6), (-2.4, 0), (2.4, 0)], .7, zu=True); s.text(0, -14.5, "V DC", 4.6); s.text(-20, -23, "Kl. 1,5", 3.2, fett=False); s.text(16, -23, "24 V Bordnetz", 3.2, fett=False)


def kippschild(t1, t2, t3):
    def z(s): s.schraube(0, 27, 2.0); s.schraube(0, -27.5, 2.0); s.text(0, 21, t1, 3.6); s.text(0, -13, t2, 3.6) if t2 else None; s.text(0, -20, t3, 3.9)
    return z


def rangierkasten(rot):
    """Nebenbedienplatz am Seitenfenster: Kippschalter PZB, Taster, Horn."""
    def z(s):
        [s.schraube(a, b, 3.4, (92, 98, 106)) for a in (-50, 50) for b in (-155, 0, 155)]
        if not rot: s.text(-25, 62, "PZB\nWachsam", 7.0); s.text(27, 62, "PZB\nBefehl", 7.0); s.text(0, 38, "Frei", 7.0); _horn(s, 34, -66, 8); [s.kreis(-9 + i * 9, -112, 1.6, W) for i in range(3)]
        else: s.text(0, 108, "NOTHALT", 9.0); s.text(0, 0, "Tür", 7.6); s.text(0, -86, "Führerraum-\nbeleuchtung", 7.0)
    return z


def typenschild(s): s.feld(0, 0, 70, 34, 1.5, (196, 200, 203), (60, 64, 70), .7); B = (30, 34, 40); s.text(0, 10, "DBpbzfa 766", 7, B); s.text(0, 1, "50 80 86-81 043-1", 5, B); s.text(0, -9, "Führerraum", 4.4, B, False)


def aussentaster(s): s.kreis(0, 0, 17, (240, 241, 238)); s.kreis(0, 0, 14.6, None, (206, 209, 210), .7); _lautsprecher(s, 1.5, 4.6, 5.6, (70, 76, 84), .5); s.text(0, -3.8, "Außen", 5.6, (60, 66, 74))
def notknopf(s): s.kreis(0, 0, 13, (206, 30, 44)); s.feld(0, 1, 9.5, 9, 1.4, None, (255, 214, 214), .9); s.feld(0, 2.6, 6.8, 3.0, .5, (255, 214, 214)); [s.kreis(g * 2.8, -1.6, .9, (255, 214, 214)) for g in (-1, 1)]


def schilderbogen():
    """Alle festen Aufschriften des Führerstands auf einem Bogen; große Zeichnungen zuerst, kleine füllen die Lücken."""
    B = Bogen(2560, 2048); n = B.neu; hell, dkl = (236, 237, 233), (18, 20, 24); n("links", 0, -206, 376, -8, 3.0, platte_links); n("mitte", -212, -88, 221, 54, 3.0, platte_mitte); n("mfd", -150, 0, 150, 221, 3.0, mfd, loch=[(-114, 34, 102, 191)]); n("ebula", -170, 18, 96, 221, 3.0, ebula, loch=[(-140, 47, 58, 196)]); n("funk", -152, -5, 132, 114, 4.2, funk, loch=[(-98, 18, 96, 91)])
    n("rangier_l", -58, -166, 58, 166, 2.4, rangierkasten(False)); n("rangier_r", -58, -166, 58, 166, 2.4, rangierkasten(True)); n("ft95", 24, 15, 194, 76, 4.4, ft95, loch=[(58, 34, 130, 57)]); [n(f"leiste{i}{h}", a, -13, b, 14, 4.8, leiste(i), dkl) for i in range(3) for h, a, b in (("l", -146, LMITTE[i]), ("r", LMITTE[i], 143))]
    n("zugbremse", -112, -92, -88, 84, 3.6, platte_bremse(ZUGBREMSE, -107, -111)); n("ebremse", -40, -92, -13, 84, 3.6, platte_bremse(EBREMSE, -30, -36)); n("gas", 24, -72, 80, 58, 3.4, platte_gas); n("direkt", -68, -41, -40, 38, 4.6, platte_direkt); n("lzb", 19, -41, 48, 38, 4.6, platte_lzb); n("wischer", 0, 0, 96, 110, 3.0, platte_wischer)
    n("batterie", -42, -36, 42, 36, 4.0, drehplatte("batterie")); n("volt", -33, -33, 33, 33, 5.0, spannung); n("signal", -33, -31, 33, 31, 4.0, drehplatte("signal")); n("sifa", -31, -31, 31, 31, 4.0, drehplatte("sifa")); n("kipp0", -14, -30, 14, 30, 4.6, kippschild("+", "–", "Batterie\nprüfen")); n("kipp1", -14, -30, 14, 30, 4.6, kippschild("1", "2", "umschalten\nZSG"))
    [n(f"dreh{i}", -28, -27, 28, 27, 3.6, drehschild(i), hell) for i in range(7)]; n("typ", -36, -18, 36, 18, 3.6, typenschild, (196, 200, 203)); n("aussen", -17, -17, 17, 17, 5.0, aussentaster, (240, 241, 238)); n("rot", -13, -13, 13, 13, 5.0, notknopf, (206, 30, 44)); return B


# ======================================================================= Bildschirme
TACHO = (211.0, 159.5)          # Maße der Schirme in mm (10,4 Zoll)
KM0, KM_JE = 232.1, 284.3 / 180          # Skala des Tachos: Winkel bei 0, Grad je km/h
KN_JE = 1.95          # Grad je kN Zugkraft
TACHO_M, KRAFT_M = (64.1, 111.4), (161.8, 112.7)          # Mitten von Tacho und Kraftanzeige, von links unten


def _schirm(b, h, k, grund=NACHT, ss=2): im = Image.new("RGB", (int(b * k * ss), int(h * k * ss)), grund); return im, Stift(im, 0, h, k * ss)
def _fertig(im, ss=2): return im.resize((im.size[0] // ss, im.size[1] // ss), Image.LANCZOS)


def _fusszeile(s, texte, y=20.5, b=211.0):
    s.linie([(0, y), (b, y)], .6, LINIE); [s.linie([(i * b / 10, y), (i * b / 10, 1)], .6, LINIE) for i in range(1, 10)]; [s.text((i + .5) * b / 10, y / 2, t, 3.9, fett=False) for i, t in enumerate(texte) if t]


def tachobild():
    """Bediensicht des mittleren Geräts: Tacho bis 180 km/h, Zug-/Bremskraft, Meldefelder. Zeiger sind eigene Bauteile."""
    b, h = TACHO; im, s = _schirm(b, h, 4.85); L = LINIE
    # Zielentfernung links
    for i, (y, t) in enumerate(((129, "4000"), (122, "3000"), (115, "2000"), (108, "1000"), (101, "750"), (94, "500"), (87, "250"), (80, "100"))): s.text(12.5, y, t, 4.3, anker="rm"); s.linie([(13.5, y), (18.5, y)], .5, L)
    s.linie([(18.5, h), (18.5, 20.5)], .6, L); s.linie([(109.4, h), (109.4, 20.5)], .6, L); [s.linie([(x0, y), (x1, y)], .6, L) for x0, x1, y in ((0, b, 67), (18.5, 188.5, 51), (18.5, 188.5, 40.5), (18.5, 188.5, 30.5))]; [s.linie([(0, 60 - i * 8), (18.5, 60 - i * 8)], .6, L) for i in range(5)]; [s.linie([(18.5 + i * 13.1, 67), (18.5 + i * 13.1, 51)], .6, L) for i in range(1, 13)]
    # Tacho
    c, m = TACHO_M; r = 41.2; s.bogen(c, m, r, KM0 - 284.3, KM0, .75, W); q = lambda v: math.radians(KM0 - KM_JE * v)
    for v in range(0, 181, 10): C, S = math.cos(q(v)), math.sin(q(v)); r0 = r - (4.6 if v % 20 == 0 else 2.6); s.linie([(c + r0 * C, m + r0 * S), (c + r * C, m + r * S)], .8, W, rund=False); s.text(c + 31.4 * C, m + 31.4 * S, str(v), 6.2) if v % 20 == 0 and v else None
    s.text(c, m - 20.5, "km/h", 5.4, fett=False); s.text(106.5, h - 4.6, "14:32:07", 5.2, fett=False, anker="rm")
    # Kraftanzeige
    c, m = KRAFT_M; s.kreis(c, m, 41.6, (236, 234, 222)); s.kreis(c, m, 30.6, NACHT); k = (52 * math.cos(math.radians(55)), 52 * math.sin(math.radians(55))); s.vieleck([(c, m), (c + k[0], m - k[1]), (c - k[0], m - k[1])], NACHT)
    for i in range(-15, 16): w = math.radians(90 - i * 9.6); s.linie([(c + 30.4 * math.cos(w), m + 30.4 * math.sin(w)), (c + 41.8 * math.cos(w), m + 41.8 * math.sin(w))], .35, (120, 122, 124), rund=False)
    for i in range(0, 8): w = math.radians(90 - i * 19.5); s.text(c + 25.4 * math.cos(w), m + 25.4 * math.sin(w), str(i * 10), 4.8); w = math.radians(90 + i * 19.5); s.text(c + 25.0 * math.cos(w), m + 25.0 * math.sin(w), str(i * 20), 4.8) if i else None
    s.text(c, m, "kN", 7.4); s.linie([(c, m - 25), (c, m - 42)], 1.2, W, rund=False); s.text(c - 2, m - 39, "Bremsen", 4.4, anker="rm"); s.text(c + 2, m - 37, "Zugkraft\npro Lok", 3.8, anker="lm")
    # Leuchtmelder
    z = lambda i, t, f, sf=(16, 20, 40): (s.feld(18.5 + (i + .5) * 13.1, 59, 12.2, 15.0, .4, f), s.text(18.5 + (i + .5) * 13.1, 59, t, 4.6, sf)); z(2, "85", (66, 132, 255), W); z(9, "HS", (226, 230, 234)); z(10, "ep", (66, 132, 255), W)
    s.feld(199.8, 59, 22.4, 16.0, 0, (250, 232, 70)); s.text(199.8, 59, "Sifa", 6.0, (40, 38, 20)); s.feld(199.8, 43.6, 22.4, 14.8, 0, (238, 236, 224)); s.kreis(199.8, 43.6, 6.6, None, (32, 158, 98), 1.0); s.text(199.8, 43.6, "T", 7.4, (24, 28, 32)); s.feld(199.8, 28.4, 22.4, 15.6, 0, (238, 236, 224)); s.feld(199.8, 28.4, 19, 11.8, 1.6, None, (214, 24, 44), 1.4); s.text(199.8, 28.2, "DB", 8.6, (214, 24, 44))
    s.text(22, 45.8, "Zugdaten gültig   BRH 142   Zugart O", 4.6, fett=False, anker="lm"); s.text(22, 35.5, "Türen geschlossen", 4.6, (120, 230, 150), False, "lm"); s.text(113, 45.8, "Zug  RE 19", 4.6, fett=False, anker="lm"); _fusszeile(s, ("Zug", "Bremse", "", "PZB\nLZB", "", "Grund-\nbild", "Türen", "", "Stör-\nungen", "")); return _fertig(im)


def technikbild():
    """Linkes Gerät: Fahrdrahtspannung, Oberstrom, Uhr, Bedienfelder."""
    b, h = TACHO; im, s = _schirm(b, h, 3.8); L = LINIE; B = (40, 146, 246); s.linie([(30, 142), (30, 54)], .7, L); s.linie([(30, 142), (48, 142)], .7, L); s.text(20, 149, "kV", 5.6)
    for v, y in ((20, 142), (15, 104.5), (10, 67)): s.text(25, y, str(v), 5.2, anker="rm"); s.linie([(26.5, y), (30, y)], .7, L)
    y = 104.5 + .3 * 7.5; s.vieleck([(30, 55), (49, 55), (49, y), (30, y)], B); s.linie([(30, 65), (49, 65)], .5, NACHT); s.text(39.5, 60, "15,3 kV", 4.4)
    s.linie([(81, 142), (81, 54)], .7, L); s.linie([(81, 142), (99, 142)], .7, L); s.text(69, 149, "A", 5.6)
    for i in range(7): y = 54 + i * 13.4; s.text(76, y, str(i * 100), 5.2, anker="rm"); s.linie([(77.5, y), (81, y)], .7, L)
    s.vieleck([(81, 54), (98, 54), (98, 60), (81, 60)], B); s.text(89.5, 57, "42 A", 3.8)
    c, m = 187, 124; s.feld(c, m + 2, 54, 64, 0, None, L, .5); s.linie([(160, 148), (214, 148)], .5, L); s.text(c, 152, "Mo, 01.09.2025", 4.8, fett=False)
    for i in range(60): w = math.radians(6 * i); r = 21.5 if i % 15 == 0 else 23 if i % 5 == 0 else 24.6; s.linie([(c + r * math.cos(w), m - 2 + r * math.sin(w)), (c + 25.6 * math.cos(w), m - 2 + 25.6 * math.sin(w))], 1.1 if i % 15 == 0 else .5, L, rund=False)
    for w, r, d in ((90 - 30 * (14 + 32 / 60), 14, 1.7), (90 - 6 * 32, 21, 1.3), (90 - 6 * 7, 22.5, .5)): w = math.radians(w); s.linie([(c, m - 2), (c + r * math.cos(w), m - 2 + r * math.sin(w))], d)
    s.text(112, 106, "Wendezug", 5.6, anker="lm"); s.text(112, 97, "Lok 193 802", 4.8, fett=False, anker="lm"); s.text(112, 89, "Batterie 26 V", 4.8, fett=False, anker="lm"); s.text(112, 81, "Zugsammelschiene 1000 V", 4.8, (120, 230, 150), False, "lm"); s.text(112, 73, "Klima Automatik 21 °C", 4.8, fett=False, anker="lm")
    s.linie([(0, 37), (b, 37)], .7, L); [s.linie([(x, 37), (x, 20.5)], .6, L) for x in (46, 63, 80, 162)]; s.text(23, 28.7, "Zugkraftsperre  –", 4.3, fett=False); s.text(121, 28.7, "Keine Störung vorhanden", 4.6, (120, 230, 150), False); s.text(186.5, 28.7, "Tf 1", 4.6, fett=False); _fusszeile(s, ("Zug-\nliste", "Licht", "Klima", "Türen", "", "Ein-\ngabe", "ZSG", "", "Stör-\nungen", "Aus")); return _fertig(im)


FAHRPLAN = [("0,0", "160", "Nürnberg Hbf", "", "14:39"), ("7,6", "160", "Fürth (Bay) Hbf", "14:46", "14:47"), ("23,1", "160", "Erlangen", "14:55", "14:56"), ("38,9", "160", "Forchheim (Oberfr)", "15:05", "15:06"), ("62,4", "120", "Bamberg", "15:19", "15:22"), ("76,8", "160", "Breitengüßbach Nord", "|", "15:29"), ("108,5", "120", "Coburg", "15:46", "15:49"), ("122,6", "100", "Neustadt (b Coburg)", "16:02", "16:03"), ("130,1", "", "Sonneberg (Thür) Hbf", "16:10", "")]          # Beispielzeiten, kein amtlicher Fahrplan


def ebulabild():
    """EBuLa in Nachtdarstellung mit Beispielfahrplan des RE 19 (eigene Zeiten, kein amtlicher Fahrplan)."""
    b, h = 203.0, 153.0; im, s = _schirm(b, h, 4.0); L = LINIE; s.linie([(0, 143.5), (b, 143.5)], .7, L); s.linie([(0, 136), (b, 136)], .7, L); s.linie([(0, 20.5), (b, 20.5)], .7, L); [s.linie([(x, 136), (x, 20.5)], .7, L) for x in (13, 34, 69, 72, 155, 179)]; [s.linie([(x, h), (x, 143.5)], .6, L) for x in (32, 130, 172)]
    s.text(3, 148.2, "RE 19", 5.4, anker="lm"); s.text(35, 148.2, "Nürnberg Hbf – Sonneberg Hbf", 4.6, fett=False, anker="lm"); s.text(151, 148.2, "Mo, 01.09.2025", 4.4, fett=False); s.text(187.5, 148.2, "14:32:07", 4.6, fett=False); [s.text(x, 139.7, t, 3.8, (150, 170, 214), False) for x, t in ((23.5, "km/h"), (51.5, "km"), (113, "Betriebsstelle"), (167, "an"), (191, "ab"))]
    s.vieleck([(72.4, 22.5), (154.6, 22.5), (154.6, 34.5), (72.4, 34.5)], (54, 78, 150))
    for i, (km, v, t, an, ab) in enumerate(FAHRPLAN): y = 28.5 + i * 12.2; s.text(75, y, t, 5.6, W if i else (255, 240, 130), i == 0, "lm"); s.text(51.5, y, km, 4.8, fett=False); s.text(23.5, y + 5.2, v, 5.0) if v else None; s.linie([(13, y - 1.0), (34, y - 1.0)], .4, L) if v and i else None; s.text(167, y, an, 5.0, fett=False); s.text(191, y, ab, 5.0, fett=i == 0)
    s.linie([(71, 20.5), (71, 136)], .5, L); s.vieleck([(2, 28.5), (9, 32), (9, 25)], (255, 240, 130)); [s.linie([(i * b / 10, 20.5), (i * b / 10, 1)], .5, L) for i in range(1, 10)]; [s.text((i + .5) * b / 10, 10.5, t, 3.8, fett=False) for i, t in enumerate(("Zug", "FSD", "La", "Fplo", "GW", "Zeit", "Halt", "", "Tag", "Info"))]; return _fertig(im)


FUNK_B, FUNK_H = 198.0, 75.0          # Anzeige des Zugfunkgeräts in mm; daneben liegen Zieleingabe und Leuchttaster


def funkbild():
    """Gemeinsames Bild: Zugfunk, Anzeige der Zieleingabe (FT95) und Leuchttaster. Bereiche siehe FUNK_FELDER."""
    im = Image.new("RGB", (1024 * 2, 512 * 2), (8, 12, 20)); k = 1024 * 2 / 256; s = Stift(im, 0, 128, k); G = (170, 214, 240); s.vieleck([(0, 128), (198, 128), (198, 53), (0, 53)], (18, 34, 52))
    for i, (a, c) in enumerate((("GSM-R D", "14:32"), ("Zugnummer  RE 19", "Tf 1"), ("Fahrdienstleiter  bereit", ""))): y = 119 - i * 14; s.text(6, y, a, 9.4 if i else 8.0, G if i else (120, 170, 200), i == 1, "lm"); s.text(192, y, c, 8.0, G, False, "rm")
    s.linie([(4, 70), (194, 70)], .5, (80, 130, 160)); [s.text(12 + i * 36, 61.5, t, 7.0, G, False, "lm") for i, t in enumerate(("Fdl", "Zug", "Wahl", "Text", "Menü"))]
    s.vieleck([(0, 50), (76, 50), (76, 23), (0, 23)], (168, 226, 172)); D = (22, 52, 34); s.text(4, 43, "RE19  Sonneberg Hbf", 7.0, D, anker="lm"); s.text(4, 31, "Ziel 1901      Halt 01", 6.4, D, False, "lm")
    for a, f, t, h, c in ((94, (252, 244, 208), "Notruf", 5.6, (70, 60, 26)), (124, (252, 244, 208), "FIS", 7.0, (70, 60, 26)), (154, (54, 112, 236), "Ü", 15, W)): s.vieleck([(a - 14, 50), (a + 14, 50), (a + 14, 22), (a - 14, 22)], f); s.text(a, 36, t, h, c)
    s.vieleck([(172, 50), (198, 50), (198, 24), (172, 24)], (250, 246, 226)); s.vieleck([(202, 126), (254, 126), (254, 76), (202, 76)], (54, 112, 236)); s.vieleck([(202, 72), (254, 72), (254, 24), (202, 24)], (255, 214, 90)); s.vieleck([(0, 18), (60, 18), (60, 2), (0, 2)], (236, 238, 236)); return im.resize((1024, 512), Image.LANCZOS)


FUNK_FELDER = dict(funk=(0, 53, 198, 128), ziel=(0, 23, 76, 50), notruf=(81, 23, 107, 49), fis=(111, 23, 137, 49), ue=(141, 23, 167, 49), hell=(174, 26, 196, 48), blau=(204, 78, 252, 124), gelb=(204, 26, 252, 70), weiss=(4, 4, 56, 16))
feld_uv = lambda n, ab: (np.array(FUNK_FELDER[n][:2]) + np.atleast_2d(ab) * [FUNK_FELDER[n][2] - FUNK_FELDER[n][0], FUNK_FELDER[n][3] - FUNK_FELDER[n][1]]) / [256.0, 128.0]          # ab in 0…1


def bar_gross(p): return 215 - 25 * p if p <= 6 else 65 - 17 * (p - 6)          # Winkel der Skala des großen Druckmessers
def bar_klein(p): return 227 - 22.83 * p


def druckbild():
    """Zifferblätter der Druckmesser mit grünem Schein am Rand; rechts Farbfelder für die Zeiger."""
    n = 2; im = Image.new("RGB", (1024 * n, 640 * n), (10, 12, 14)); A = np.zeros((640 * n, 1024 * n, 3)); y, x = np.mgrid[0:640 * n, 0:1024 * n] / n
    for cx, cy, r in ((320, 320, 316), (836, 190, 186)): d = np.hypot(x - cx, y - cy) / r; g = np.clip((d - .52) / .48, 0, 1) ** 1.7 * (d <= 1.02); A += np.stack([20 + 150 * g, 24 + 196 * g, 26 + 58 * g], -1) * (d <= 1.02)[..., None]
    im = Image.fromarray(np.clip(A, 0, 255).astype("uint8")); U = ImageDraw.Draw(im)
    def skala(cx, cy, r, q, texte, gross):
        s = Stift(im, -cx, cy, n); R = (214, 44, 46); Y = (236, 208, 62)
        for i in range(0, 121): p = i / 10; w = math.radians(q(p)); r0 = r * (.86 if i % 10 == 0 else .90 if i % 5 == 0 else .92); f, d = (R, .030) if gross and i == 100 else (Y, .030) if gross and i == 50 else (W, .022 if i % 10 == 0 else .010); s.linie([(r0 * math.cos(w), r0 * math.sin(w)), (r * .985 * math.cos(w), r * .985 * math.sin(w))], d * r, f, rund=False)
        for p in range(13): w = math.radians(q(p)); s.text(r * .72 * math.cos(w), r * .72 * math.sin(w), str(p), r * (.155 if gross else .165))
        for b, t, h, f in texte: s.text(0, b * r, t, h * r, f)
    skala(320, 320, 300, bar_gross, ((-.46, "bar", .125, W), (-.62, "Hauptluftbehälterleitung", .083, (232, 84, 84)), (-.78, "Hauptluftleitung", .083, (236, 208, 62))), True); skala(836, 190, 176, bar_klein, ((-.50, "bar", .150, W), (-.80, "Bremszylinder", .115, W)), False)
    for i, f in enumerate(((220, 48, 50), (238, 212, 66), (240, 242, 240), (20, 22, 26))): U.rectangle((n * (680 + i * 84), n * 440, n * (680 + i * 84 + 78), n * 600), fill=f)
    return im.resize((1024, 640), Image.LANCZOS)


DRUCK_FELDER = dict(gross=(320, 320, 300), klein=(836, 190, 176))
druck_uv = lambda n, ab: np.column_stack([(DRUCK_FELDER[n][0] + np.atleast_2d(ab)[:, 0] * DRUCK_FELDER[n][2]) / 1024, 1 - (DRUCK_FELDER[n][1] - np.atleast_2d(ab)[:, 1] * DRUCK_FELDER[n][2]) / 640])          # ab in Radien
druck_farbe = lambda i, m: np.tile([(680 + i * 84 + 39) / 1024, 1 - 520 / 640], (m, 1))          # 0 rot, 1 gelb, 2 weiß, 3 schwarz


def stoffbild(n=512, seed=5):
    """Bezug des Führersitzes: dunkles Blauviolett mit feinen Streifen und kleinen bunten Rechtecken (eigenes Muster)."""
    g = np.random.default_rng(seed); A = np.zeros((n, n, 3)); A[:] = (44, 44, 100); A += np.repeat(g.normal(0, 7, (1, n, 1)), n, 0) + g.normal(0, 4, (n, n, 1)); im = Image.fromarray(np.clip(A, 0, 255).astype("uint8")); d = ImageDraw.Draw(im); F = ((74, 196, 190), (206, 118, 196), (150, 168, 226), (92, 104, 196), (28, 30, 74), (74, 196, 190), (120, 92, 190))
    for i in range(16):
        for j in range(16):
            if g.random() < .30: continue
            x, y = j * 32 + (16 if i % 2 else 0) + g.integers(-4, 5), i * 32 + g.integers(-4, 5); w, h = g.integers(7, 15), g.integers(8, 15); f = F[g.integers(0, len(F))]; [d.rectangle((x + u, y + v, x + u + w, y + v + h), fill=f) for u in (0, -n) for v in (0, -n)]
    return im


if __name__ == "__main__":
    import sys
    z = sys.argv[1]; B = schilderbogen(); B.im.save(z + "/bogen.png"); print("frei", sum(b * h for _, _, b, h in B.frei)); [f().save(z + "/" + n + ".png") for n, f in (("tacho", tachobild), ("technik", technikbild), ("ebula", ebulabild), ("funk", funkbild), ("druck", druckbild), ("stoff", stoffbild))]
