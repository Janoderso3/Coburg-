"""Führerstand des Regio-Shuttle, gebaut für das Ende bei +x (das andere entsteht durch halbe Drehung).

Grundriss von Pult, Sitz, Schränken und Konsolen aus der Zeichnung im Stadler-Datenblatt. Aufteilung, Farben und Lage der Geräte auf
dem Pult aus dem Führerstandsfoto eines Regio-Shuttle der Bahn-Galerie, mit der Grundrisszeichnung entzerrt; die Höhen (Pult 2,215 m,
Tafeloberkante 2,43 bis 2,457 m) stimmen mit den Kanten überein, die man auf Fotos durch die Frontscheibe sieht. Verkleidung, Decke,
Schränke und Bildschirminhalte sind Annahmen."""
import math
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

import flaechen650 as FL
import bau
import masse650 as MA
import kopf650 as KO
import raum650 as RA
import innen650 as IN
import raumhc as R
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rrect, plane_map, extrude_2d, fillet_path, rot_y, rot_z
from raum650 import X_, Y_, Z_, ebene_x, ebene_y, ebene_z, quader, senkrecht
from fuehrerstand612 import Feld, sitz as sitz612, _f, Z_FB as Z6

FORM = FL.FORM
ZF, X0, T, ZD = MA.Z_FST, 9.965, .045, 3.300          # Fußboden, Rückwand, Dicke der Verkleidung, Decke
PA, PB, PC, PD = (np.array(q, float) for q in ((11.203, .855, 2.215), (11.548, .350, 2.245), (11.690, .400, 2.457), (11.440, .770, 2.430)))          # Ecken der linken Tafel
S_ = np.array([1.0, -1.0, 1.0])                       # Spiegelung auf die rechte Seite
PPM, PPP = 1800, 1000                                 # Bildpunkte je Meter: Tafeln, Platte
BLAU, TAFEL = (112, 133, 164), (62, 67, 73)


def _rahmen(a, b, c, d):
    """Rechtwinkliger Rahmen (Ursprung a, rechts, oben, Normale) der Fläche a-b (unten) c-d (oben)."""
    r = (b - a) / np.linalg.norm(b - a); n = np.cross(r, (c + d) / 2 - (a + b) / 2); n /= np.linalg.norm(n); return a, r, np.cross(n, r), n


F_L, F_R = Feld(_rahmen(PA, PB, PC, PD)), Feld(_rahmen(PB * S_, PA * S_, PD * S_, PC * S_))
F_M = Feld(_rahmen(PB, PB * S_, PC * S_, PC)); F_M.o = (PB + PB * S_) / 2
_k = np.array([.345, 0, .030]) / math.hypot(.345, .030); F_P = Feld((np.array([PA[0], 0, PA[2]]), np.array([0, -1.0, 0]), _k, np.array([-_k[2], 0, _k[0]])))
_l = lambda F, P: [((q - F.o) @ F.r, (q - F.o) @ F.u) for q in P]
G_L, G_R, G_M = Polygon(_l(F_L, (PA, PB, PC, PD))), Polygon(_l(F_R, (PB * S_, PA * S_, PD * S_, PC * S_))), Polygon(_l(F_M, (PB, PB * S_, PC * S_, PC)))
G_P = Polygon(_l(F_P, (PA, PA * S_, PB * S_, PB)))
REIHE = [(-.334, "rot"), (-.297, "aus"), (-.259, "rot"), (-.225, "rot"), (-.190, "rot"), (-.152, "blau"), (-.115, "blau"), (-.078, "cyan"), (.068, "weiss"), (.107, "gelb"), (.146, "blau"), (.181, "aus"), (.219, "dunkelrot"), (.257, "rot"), (.293, "rot"), (.330, "rot")]
FARBEN = dict(rot=(150, 34, 26), dunkelrot=(96, 26, 26), blau=(44, 62, 150), cyan=(96, 196, 206), weiss=(206, 206, 196), gelb=(222, 196, 48), aus=(44, 47, 52), creme=(238, 226, 170), orange=(240, 128, 28))


# ======================================================================= Bilder
class Blatt:
    """Gemeinsames Bild der Pulttafeln; jede Fläche hat ein Feld mit eigener Bezugsecke in Metern."""

    def __init__(self):
        self.F, x, y = {}, 0, 0
        for n, g, k, o in (("mitte", G_M, PPM, (0, 0)), ("links", G_L, PPM, (0, 466)), ("rechts", G_R, PPM, (1200, 466)), ("platte", G_P, PPP, (0, 932))): b = g.bounds; self.F[n] = (o, b, k)
        self.W, self.H = 2400, 1290; self.im = Image.new("RGB", (self.W, self.H), TAFEL); self.d = ImageDraw.Draw(self.im); self.n = "mitte"

    def px(self, a, b): (ox, oy), g, k = self.F[self.n]; return ox + (a - g[0]) * k, oy + (g[3] - b) * k

    def uv(self, n, q): (ox, oy), g, k = self.F[n]; q = np.asarray(q, float); return np.stack([(ox + (q[:, 0] - g[0]) * k) / self.W, 1 - (oy + (g[3] - q[:, 1]) * k) / self.H], 1)

    def kasten(self, a, b, w, h, farbe, rand=None, r=3, breite=2): p, q = self.px(a - w / 2, b + h / 2), self.px(a + w / 2, b - h / 2); self.d.rounded_rectangle((*p, *q), r, fill=farbe, outline=rand, width=breite)

    def text(self, a, b, t, px, farbe=(214, 216, 216), fett=True, anker="mm"): self.d.text(self.px(a, b), t, font=_f(px, fett), fill=farbe, anchor=anker)

    def tasten(self, a0, b0, da, db, zeilen, w, h, farbe=(36, 38, 42), px=13):
        for j, z in enumerate(zeilen):
            for i, t in enumerate(z):
                if t is None: continue
                f, t = (t[0], t[1:]) if t[:1] in "#!%&" else ("", t); c = {"#": (62, 120, 190), "!": (176, 40, 40), "%": (214, 170, 40), "&": (196, 200, 200)}.get(f, farbe); self.kasten(a0 + i * da, b0 - j * db, w, h, c, (150, 154, 156), 3, 1); self.text(a0 + i * da, b0 - j * db, t, px, (24, 26, 28) if f in ("%", "&") and f else (232, 234, 234))


def pultblatt():
    B = Blatt(); d = B.d; G = (170, 174, 176)
    # Mitte: Beschriftung der Melder, Manometer, Drehschalter
    for a, c in REIHE:
        if c != "aus": B.kasten(a, .211, .022, .0014, (112, 116, 120), None, 0)
    a, b, r = -.203, .107, .0395; p = B.px(a, b); k = r * PPM; d.ellipse((p[0] - k, p[1] - k, p[0] + k, p[1] + k), fill=(98, 106, 110))
    for i in range(61): w = math.radians(225 - 4.5 * i); q = k * (.80 if i % 5 == 0 else .88); d.line((p[0] + q * math.cos(w), p[1] - q * math.sin(w), p[0] + k * .94 * math.cos(w), p[1] - k * .94 * math.sin(w)), fill=(236, 238, 238), width=2 if i % 5 == 0 else 1)
    for i in range(0, 13, 2): w = math.radians(225 - 22.5 * i); d.text((p[0] + k * .62 * math.cos(w), p[1] - k * .62 * math.sin(w)), str(i), font=_f(13), fill=(236, 238, 238), anchor="mm")
    d.text((p[0], p[1] + k * .42), "bar", font=_f(11), fill=(236, 238, 238), anchor="mm"); B.text(-.203, .052, "HL    HB", 13); B.text(-.288, .020, "Quittieren", 11); B.text(.150, .060, "Leuchten", 12); B.text(.236, .058, "Fahrtrichtung", 11); B.text(.293, .066, "Hauptschalter", 11); B.text(.108, .018, "Info", 11); B.text(0, .024, "km/h", 12)
    for i, t in enumerate(("0", "1", "2", "3")): w = math.radians(210 - 60 * i); B.text(.150 + .029 * math.cos(w), .088 + .026 * math.sin(w), t, 11)
    # links: Bediengerät mit grünem Klartextfeld, Funkgerät
    B.n = "links"; B.kasten(.3745, .181, .313, .118, (40, 43, 48), (110, 114, 118), 6, 2); B.text(.240, .228, "PZB", 20, anker="lm"); B.kasten(.328, .194, .134, .050, (14, 16, 16), None, 3); B.tasten(.420, .228, .0245, .0205, (("7", "8", "9", "C"), ("4", "5", "6", "+"), ("1", "2", "3", "-"), ("0", ".", "!X", "%E")), .020, .0155); B.tasten(.242, .154, .0245, .0190, (("#F1", "#F2", "#F3", "#F4", "#F5", "!ST"), ("&V", "&B", "&Z", "&T", "&L", "&D")), .020, .0145)
    B.kasten(.4045, .054, .258, .080, (92, 97, 100), (150, 154, 156), 8, 2); B.kasten(.380, .056, .088, .046, (30, 33, 34), None, 3); B.tasten(.450, .078, .0215, .0165, (("1", "2", "3", "%A"), ("4", "5", "6", "%N"), ("7", "8", "9", "!S"), ("*", "0", "#", "%O")), .017, .0125, (206, 204, 178), 11); B.tasten(.296, .078, .0215, .0165, (("&", "&"), ("&", "&"), ("&", "&"), ("&", "&")), .014, .0110); B.text(.150, .088, "Hörer Zugfunk", 12)
    # rechts: Fahrzeugdisplay mit Tastenrand, Melder
    B.n = "rechts"; B.kasten(.200, .181, .312, .113, (24, 26, 30), (92, 96, 100), 8, 2); B.tasten(.062, .218, .0225, .0185, (("!", "S"), ("V>0", "V=0"), ("UD", "C"), ("i", "St")), .018, .0135, px=9); B.tasten(.126, .133, .0225, .02, (("1", "2", "3", "4", "5", "6", "7", "8", "9"),), .018, .0135, px=12); B.tasten(.336, .214, .02, .0205, (("E",), ("<",), (">",), ("^",)), .018, .0135, px=12)
    B.text(.412, .118, "Störung", 11); B.text(.402, .070, "Heizung   Klima", 10); B.text(.424, .052, "Motor 1   Motor 2", 10); B.text(.155, .088, "Hörer Fahrgastansprache", 12); B.text(.381, .222, "Mikrofon", 11)
    # Platte: feine Rahmen und Beschriftung der Schalterfelder
    B.n = "platte"; L = (74, 90, 116); Q = (58, 72, 96); d.rectangle((0, 932, 1720, 1290), fill=BLAU)
    for a, b, w, h in ((-.296, .172, .182, .086), (-.215, .284, .250, .062), (.060, .286, .190, .062), (.311, .166, .114, .083)): p, q = B.px(a - w / 2, b + h / 2), B.px(a + w / 2, b - h / 2); d.rounded_rectangle((*p, *q), 5, outline=L, width=1)
    for a, b, t in ((-.361, .144, "Sanden"), (-.300, .144, "Pfeife"), (-.262, .144, "Türen"), (-.224, .134, "Haltebremse"), (-.315, .262, "Licht"), (-.257, .262, "Fernlicht"), (-.180, .262, "Schluss"), (-.084, .262, "Innen"), (.028, .262, "Klima"), (.104, .262, "Wischer"), (.311, .138, "Fahren / Bremsen")): B.text(a, b, t, 9, Q)
    return B


def tachobild(w=512):
    """Geschwindigkeitsmesser 0 bis 140 km/h, helle Schrift auf grauem Grund."""
    im = Image.new("RGB", (w, w), (74, 80, 84)); d = ImageDraw.Draw(im); c, k = w / 2, w / 2; S = (236, 238, 236); W = lambda v: math.radians(225 - 270 * v / 140)
    for v in range(0, 141, 2): q = .80 if v % 20 == 0 else .84 if v % 10 == 0 else .89; a = W(v); d.line((c + q * k * math.cos(a), c - q * k * math.sin(a), c + .95 * k * math.cos(a), c - .95 * k * math.sin(a)), fill=S, width=6 if v % 20 == 0 else 4 if v % 10 == 0 else 2)
    for v in range(0, 141, 20): a = W(v); d.text((c + .64 * k * math.cos(a), c - .64 * k * math.sin(a)), str(v), font=_f(44), fill=S, anchor="mm")
    d.rectangle((c - 34, c + 96, c + 34, c + 132), fill=(30, 32, 34)); d.text((c, c + 114), "650", font=_f(26), fill=S, anchor="mm"); d.text((c, c + 172), "km/h", font=_f(34), fill=S, anchor="mm"); return im


def _lcd(zeilen, w, h, grund, schrift, px):
    im = Image.new("RGB", (w, h), grund); d = ImageDraw.Draw(im)
    for i, z in enumerate(zeilen): y = h * (i + .5) / len(zeilen); [d.text((16 + s * (w - 32) / 2, y), t, font=_f(px), fill=schrift, anchor="lm") for s, t in enumerate(z)]
    return im


def fahrzeugbild(w=640, h=280):
    """Fahrzeugdisplay: beide Antriebsanlagen, Luft, Türen; dunkler Grund, blaue Schrift."""
    im = Image.new("RGB", (w, h), (10, 16, 30)); d = ImageDraw.Draw(im); C, G = (120, 190, 240), (70, 104, 140); d.text((14, 20), "VT 650.720", font=_f(22), fill=C, anchor="lm"); d.text((w - 14, 20), "14:32:08", font=_f(22), fill=C, anchor="rm"); d.line((0, 38, w, 38), fill=G, width=2)
    for i, (n, v) in enumerate((("Motor 1", (.42, .30, .62)), ("Motor 2", (.40, .30, .60)))):
        x = 20 + i * 210; d.text((x, 58), n, font=_f(20), fill=C, anchor="lm")
        for j, (q, t) in enumerate(zip(v, ("n", "p", "T"))): y = 90 + j * 40; d.text((x, y), t, font=_f(18), fill=G, anchor="lm"); d.rectangle((x + 24, y - 11, x + 180, y + 11), outline=G, width=2); d.rectangle((x + 27, y - 8, x + 27 + 150 * q, y + 8), fill=C)
    for j, t in enumerate(("HB  8,6 bar", "Türen zu", "PZB  90", "Tank 78 %")): d.text((446, 62 + j * 36), t, font=_f(20), fill=C, anchor="lm")
    for i in range(9): d.rectangle((8 + i * 70, h - 40, 70 + i * 70, h - 8), outline=G, width=2)
    return im


# ======================================================================= Hilfen
def _vieleck(mb, mat, P, von): P = np.array(P, float); mb.add(P, [tuple(range(len(P)))], mat, flip_to=np.tile(np.asarray(von, float), (len(P), 1)))


def _tafel(mb, mat, B, f, name, g, h):
    p, t = bau.triangulate_2d(g); V = np.array([f.p(a, b, h) for a, b in p]); mb.add(V, t.tolist(), mat, uvs=B.uv(name, p), normals=np.tile(f.n, (len(V), 1)), flip_to=np.tile(f.n, (len(V), 1)))


def _scheibe(mb, mat, f, a, b, r, h, n=36):
    w = np.linspace(0, 2 * math.pi, n + 1)[:-1]; mb.add(np.array([f.p(a, b, h)] + [f.p(a + r * math.cos(q), b + r * math.sin(q), h) for q in w]), [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], mat, uvs=np.array([(.5, .5)] + [(.5 + .5 * math.cos(q), .5 + .5 * math.sin(q)) for q in w]), normals=np.tile(f.n, (n + 1, 1)), flip_to=np.tile(f.n, (n + 1, 1)))


def _kipp(f, mb, M, a, b, w=0.0, lage=.35):
    """Kleiner schwarzer Kipphebelschalter."""
    q = f.R @ rot_z(w); D = M["innen_schwarz"]; add_box(mb, D, (.016, .034, .006), f.p(a, b, .003), rot=q, r=.002, seg=1); e = np.array([0, math.sin(lage), math.cos(lage)]); c = f.p(a, b, .004) + q @ (e * .012); add_box(mb, D, (.011, .010, .026), c, rot=q @ bau.rot_x(-lage), r=.0025, seg=1)


def _melder(f, mb, M, a, b, mat, wh=(.031, .0165), w=0.0): q = f.R @ rot_z(w); add_box(mb, M["innen_schwarz"], (wh[0] + .004, wh[1] + .004, .003), f.p(a, b, .0015), rot=q); add_box(mb, mat, (*wh, .006), f.p(a, b, .003), rot=q, r=.0015, seg=1)


def _hoerer(f, mb, M, a0, a1, b):
    """Handapparat quer in seiner Halterung."""
    D = M["innen_schwarz"]; m, l = (a0 + a1) / 2, a1 - a0; f.kasten(mb, D, m, b, l * .62, .036, 0, .016, r=.004); f.kasten(mb, D, m, b, l * .60, .034, .030, .052, r=.010); [f.kasten(mb, D, m + e * l * .385, b, l * .23, .052, .012, .054, r=.012) for e in (1, -1)]


def _wendel(mb, mat, P, r=.0075, d=.0024, dichte=95):
    """Wendelschnur entlang der Punktfolge P."""
    P = np.array(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = int(s[-1] * dichte * 6); t = np.linspace(0, s[-1], n); C = np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1); T_ = np.gradient(C, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); u = np.cross(T_, [.3, .9, .1]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(T_, u); w = t * dichte * 2 * math.pi; tube(mb, mat, C + u * (r * np.cos(w))[:, None] + v * (r * np.sin(w))[:, None], d, 4, caps=False)


# ======================================================================= Pult
def pult(mb, bi, M):
    B_, D, G = M["pult_blau"], M["pult_dunkel"], M["innen_schwarz"]; B = pultblatt(); im = bau.image_material("Pulttafeln", bau.image_from_pil("Pulttafeln", B.im), rough=.42); m = lambda q: np.asarray(q, float) * S_
    # Platte mit gerundeter Vorderkante, Tafeln im blauen Rahmen, schmale Oberkante, Rückseite zur Scheibe
    _tafel(mb, im, B, F_P, "platte", G_P, 0); prof = [(11.2032, 2.2150), (11.1950, 2.2120), (11.1895, 2.2030), (11.1890, 2.1780), (11.1930, 2.1680), (11.2030, 2.1630), (11.2900, 2.1630)]; n = len(prof); V = np.array([(x, y, z) for y in (-PA[1] - .004, PA[1] + .004) for x, z in prof]); N = np.array([(-.2, 0, 1), (-.7, 0, .7), (-1, 0, .3), (-1, 0, -.3), (-.7, 0, -.7), (-.2, 0, -1), (0, 0, -1.0)] * 2); N /= np.linalg.norm(N, axis=1, keepdims=True); mb.add(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], B_, normals=N, flip_to=N)
    for f, g, k in ((F_L, G_L, "links"), (F_M, G_M, "mitte"), (F_R, G_R, "rechts")): p, t = bau.triangulate_2d(g); V = np.array([f.p(a, b) for a, b in p]); mb.add(V, t.tolist(), B_, flip_to=np.tile(f.n, (len(V), 1))); _tafel(mb, im, B, f, k, g.buffer(-.013, join_style=2), .0018)
    rd, rc, qd, qc, q0 = (np.array(q, float) for q in ((11.500, .788, 2.436), (11.748, .414, 2.463), (11.862, .859, 2.163), (11.905, .450, 2.163), (11.925, 0, 2.163)))
    for s in (1, -1):
        w = (lambda q: q) if s > 0 else m; _vieleck(mb, B_, [w(PD), w(PC), w(rc), w(rd)], (0, 0, 1)); _vieleck(mb, B_, [w(rd), w(rc), w(qc), w(qd)], (1, 0, .4)); _vieleck(mb, B_, [w(rc), (rc + m(rc)) / 2, q0, w(qc)], (1, 0, .4)); _vieleck(mb, B_, [w(PA), w(PD), w(rd)], (0, s, .5)); _vieleck(mb, B_, [w(PA), w(rd), w(qd)], (0, s, .5)); ebene_y(mb, B_, Polygon([(11.189, 2.163), (11.189, 2.205), (11.203, 2.215), (11.862, 2.163)]), s * (PA[1] + .004), s)
        tube(mb, B_, np.array([w(PA), w(PD), w(PC)]), .0085, 6); tube(mb, B_, np.array([w(PD), w(rd), w(rc)]), .0060, 6); tube(mb, B_, np.array([w(PB), w(PC)]), .0070, 6)
    _vieleck(mb, B_, [PC, m(PC), m(rc), rc], (0, 0, 1)); tube(mb, B_, np.array([PC, m(PC)]), .0085, 6)
    # Mitte: Melder, Manometer, Geschwindigkeitsmesser, Schalter
    f, L = F_M, {k: M["melder_" + k] for k in FARBEN}
    for a, c in REIHE: _melder(f, mb, M, a, .227, L[c])
    for a, b, c in ((-.150, .198, "weiss"), (-.114, .198, "dunkelrot"), (-.077, .198, "gelb"), (.217, .199, "dunkelrot"), (.106, .142, "creme"), (.144, .143, "orange")): _melder(f, mb, M, a, b, L[c])
    _melder(f, mb, M, -.303, .187, L["creme"], (.018, .017)); _melder(f, mb, M, -.283, .187, L["weiss"], (.018, .017)); _melder(f, mb, M, -.291, .147, L["rot"], (.040, .018)); _melder(f, mb, M, .108, .039, L["weiss"], (.024, .022))
    for a, b, r, zeiger in ((-.203, .107, .0400, ((205, .030, "weiss"), (214, .028, "griff_rot"))), (0, .107, .0675, ((225, .054, "orange_licht"),))):
        f.dreh(mb, G, a, b, [(r + .0075, .001), (r + .0070, .012), (r + .0015, .0135), (r, .006)], 36)
        for w, l, k in zeiger: q = f.R @ rot_z(math.radians(w - 90)); add_box(mb, M[k], (.0034, l * 1.25, .0012), f.p(a, b, .0085) + q @ np.array([0, l * .40, 0]), rot=q)
        f.dreh(mb, G, a, b, [(.0085, .006), (.0075, .0105), (0, .011)], 14)
    _scheibe(mb, bi["tacho"], f, 0, .107, .0675, .0060)
    tube(mb, M["edelstahl"], np.array([f.p(-.350, .190, .014), f.p(-.344, .176, .030), f.p(-.328, .140, .038), f.p(-.305, .108, .040), f.p(-.285, .088, .040)]), .0062, 8); f.dreh(mb, G, -.352, .192, [(.012, .001), (.012, .018), (.008, .024), (0, .025)], 14); c = f.p(-.280, .079, .040); add_lathe(mb, G, [(0, .018), (.010, .016), (.0155, .006), (.0150, -.006), (.009, -.016), (0, -.018)], 14, mat4(f.R, c)); f.dreh(mb, M["edelstahl"], -.288, .045, [(.0110, .001), (.0105, .012), (.0085, .0145), (0, .015)], 16)
    f.drehschalter(mb, M, .150, .088, .6); _kipp(f, mb, M, .198, .080); f.kasten(mb, G, .236, .093, .020, .040, 0, .024, r=.004); f.kasten(mb, G, .236, .118, .030, .014, 0, .012, r=.003); f.dreh(mb, M["edelstahl"], .291, .090, [(.0120, .001), (.0115, .006), (.005, .0065), (.0045, .003), (0, .003)], 16); t = np.linspace(0, 2 * math.pi, 15); tube(mb, M["edelstahl"], np.array([f.p(.294 + .013 * math.cos(q), .170 + .013 * math.sin(q), .008) for q in t]), .0016, 5); f.kasten(mb, M["gruen"], .291, .132, .017, .046, .006, .010, r=.003); f.kasten(mb, G, -.005, .252, .080, .010, .0, .018, r=.004)
    # links: Bediengerät, Funkgerät, Hörer mit Wendelschnur
    f = F_L; f.bild(mb, bi["ebula"], .328, .194, .124, .0415, .0030); f.bild(mb, bi["funk"], .380, .056, .076, .036, .0030)
    for a, b, w, h in ((.3745, .181, .313, .118), (.4045, .054, .258, .080)):
        for e in (1, -1): f.kasten(mb, G, a, b + e * h / 2, w + .006, .004, .001, .0060); f.kasten(mb, G, a + e * w / 2, b, .004, h, .001, .0060)
    for a, b in ((.226, .234), (.523, .234), (.226, .128), (.523, .128), (.283, .087), (.526, .087), (.283, .021), (.526, .021)): f.dreh(mb, M["schraube"], a, b, [(.0036, .002), (.0030, .0036), (0, .0038)], 8)
    _hoerer(f, mb, M, .050, .270, .047); o = f.p(.052, .040, .030); _wendel(mb, G, [o, o + [-.030, .030, -.020], o + [-.055, .050, -.110], o + [-.060, .045, -.330], o + [-.045, .020, -.430], o + [-.030, .010, -.330], o + [-.020, .010, -.150]], dichte=70)
    # rechts: Fahrzeugdisplay, Hörer, Melder, Schalter, Schwanenhalsmikrofon
    f = F_R; f.kasten(mb, M["monitor"], .200, .181, .318, .119, -.01, .0012, r=.003); f.bild(mb, bi["technik"], .218, .184, .176, .077, .0030); [f.kasten(mb, G, .218, .184 + e * .0405, .184, .004, .001, .005) for e in (1, -1)]; [f.kasten(mb, G, .218 + e * .090, .184, .004, .084, .001, .005) for e in (1, -1)]; _hoerer(f, mb, M, .030, .290, .052)
    for a, b, c in ((.396, .141, "orange"), (.429, .141, "orange"), (.406, .033, "orange"), (.440, .032, "orange"), (.470, .086, "dunkelrot"), (.471, .061, "dunkelrot"), (.474, .035, "dunkelrot")): _melder(f, mb, M, a, b, L[c], (.027, .0165))
    _kipp(f, mb, M, .401, .095); _kipp(f, mb, M, .431, .096); f.kasten(mb, G, .520, .078, .050, .042, 0, .024, r=.006); f.dreh(mb, G, .520, .078, [(.012, .024), (.011, .036), (0, .037)], 14); f.dreh(mb, M["edelstahl"], .381, .195, [(.0125, .001), (.0120, .007), (.006, .008), (0, .008)], 16); p = f.p(.286, .046, .046); q = f.p(.030, .060, .045); _wendel(mb, G, [q, q + [.01, .02, -.030], (q + p) / 2 + [-.055, .012, -.018], p + [-.035, .010, -.030], p], .0065, .0022, 75)
    c = [f.p(.381, .195, .006), f.p(.385, .188, .050), f.p(.372, .160, .100), f.p(.345, .110, .125)]; tube(mb, G, fillet_path([tuple(q) for q in c], .03, 4), .0038, 7); e = (c[-1] - c[-2]) / np.linalg.norm(c[-1] - c[-2]); add_lathe(mb, G, [(.005, -.010), (.011, 0), (.0125, .014), (.011, .030), (0, .036)], 12, mat4(bau.frame_from_axis(e), c[-1]))
    # Platte: Kippschalter in zwei Reihen, Hebel, Fahr- und Bremshebel, Leuchttaster, Pilztaster
    f = F_P; [_kipp(f, mb, M, a, .291, 0, .30) for a in (-.315, -.257, -.180, -.084, .028, .104)]; [_kipp(f, mb, M, a, .181, 0, .30) for a in (-.361, -.300, -.262)]
    for a in (-.125, .141): f.kasten(mb, G, a, .272, .014, .056, 0, .010, r=.002); f.kasten(mb, G, a, .276, .010, .048, .008, .052, r=.004)
    for a, b, h, r in ((-.224, .168, .062, .0165), (.314, .161, .105, .0230)): f.kasten(mb, G, a, b, .016, .050, 0, .004, r=.001); p, q = f.p(a, b, 0), f.p(a, b + .018, h); cylinder(mb, M["edelstahl"], p, q, .0050, 10); add_lathe(mb, G, [(r * math.sin(t), -r * math.cos(t)) for t in np.linspace(0, math.pi, 9)][::-1], 16, mat4(f.R, q))
    f.kasten(mb, M["edelstahl"], .311, .166, .100, .070, .0002, .0014); f.kasten(mb, G, .314, .166, .012, .050, .0012, .0030); w = math.radians(29.6); f.dreh(mb, G, -.607, .124, [(.0170, 0), (.0160, .004)], 18); f.dreh(mb, M["griff_rot"], -.607, .124, [(.0135, .002), (.0130, .012), (.010, .0145), (0, .015)], 18)
    for a, b, c in ((-.543, .159, "creme"), (-.505, .172, "creme"), (-.473, .188, "gelb"), (-.443, .205, "weiss"), (-.413, .225, "aus")): _melder(f, mb, M, a, b, L[c], (.028, .019), w)
    _kipp(f, mb, M, -.514, .211, w, .5); [_kipp(f, mb, M, a, b, -w, .3) for a, b in ((.450, .225), (.484, .206), (.516, .185), (.549, .167))]; f.dreh(mb, G, .593, .134, [(.0210, 0), (.0200, .006), (.012, .008), (.012, .020)], 18); f.dreh(mb, M["griff_rot"], .593, .134, [(.012, .018), (.0215, .024), (.0225, .031), (.0180, .037), (0, .039)], 20)
    unterbau(mb, M); return B


def unterbau(mb, M):
    """Schränke unter dem Pult, Knieraum mit Fußstütze und Sifa-Pedal, seitliche Konsolen, Ablage zur Scheibe."""
    D, G, S = M["pult_dunkel"], M["innen_schwarz"], M["schraube"]; x0, x1, zo = 11.285, 11.860, 2.163
    for s in (1, -1): quader(mb, D, (x0, x1), (s * .290, s * .857), (ZF, zo - .001), r=.004)
    X = lambda mat, y0, y1, z0, z1, d=.0015: quader(mb, mat, (x0 - d, x0 + .001), (y0, y1), (z0, z1))
    for y in (.470, .800): X(G, y - .001, y + .001, ZF + .05, zo - .02)
    for z in (1.560, 2.050): X(G, .330, .470, z - .001, z + .001); X(G, .470, .800, z - .001, z + .001)
    X(G, .345, .405, 1.830, 1.870, .003); X(G, .600, .660, 1.470, 1.495, .003); X(M["weiss"], .312, .352, 2.075, 2.125, .006); X(G, .324, .340, 2.082, 2.118, .012)
    for y, z in ((.320, 2.02), (.450, 2.02), (.320, 1.60), (.450, 1.60), (.490, 2.02), (.780, 2.02), (.490, 1.60), (.780, 1.60)): add_lathe(mb, S, [(.006, 0), (.005, .003), (0, .0035)], 8, mat4(bau.frame_from_axis((-1, 0, 0)), (x0, y, z)))
    X(G, -.640, -.350, 1.700, 2.060, .006); X(D, -.630, -.360, 1.710, 1.800, .008); X(G, -.790, -.540, 1.930, 2.120, .014); X(M["alu"], -.680, -.560, 2.085, 2.095, .016); X(M["alu"], -.625, -.612, 1.980, 2.110, .020)
    for i, k in enumerate(("griff_rot", "weiss", "gelb_hell", "weiss", "griff_rot")): X(M[k], -.400 - i * .045, -.386 - i * .045, 1.850 + .03 * (i % 2), 1.864 + .03 * (i % 2), .014)
    for i in range(12): X(G, -.845, -.800, 1.520 + i * .032, 1.532 + i * .032, .0025)
    ebene_x(mb, M["innen_grau"], box(-.290, ZF, .290, zo), 11.790, -1); ebene_z(mb, G, box(x0, -.290, 11.79, .290), zo - .002, -1); R_ = rot_y(math.radians(24)); add_box(mb, D, (.340, .560, .030), (11.560, 0, ZF + .120), rot=R_, r=.006); add_box(mb, M["riffelblech"], (.300, .520, .006), (11.553, 0, ZF + .137), rot=R_); add_box(mb, G, (.190, .200, .018), (11.560, -.02, ZF + .150), rot=rot_y(math.radians(18)), r=.005); quader(mb, D, (11.42, 11.74), (-.27, .27), (ZF, ZF + .06))
    yw = lambda x, z=2.0: float(FORM.y_seite(np.array([x]), np.array([z]))[0]) - T + .004
    for s in (1, -1):          # seitliche Konsolen
        g = Polygon([(11.370, s * .861), (11.370, s * yw(11.370)), (11.600, s * yw(11.600)), (11.860, s * yw(11.860)), (11.860, s * .861)]); R.saeulenkoerper(mb, D, g, ZF, 2.095, caps=False); R.saeulenkoerper(mb, M["pult_blau"], g.buffer(.003, join_style=2), 2.095, 2.115); add_lathe(mb, G, [(.050, 0), (.048, .007), (.040, .009), (.036, .004), (.012, .012), (0, .012)], 20, mat4(np.eye(3), (11.640, s * 1.090, 2.115)))
    # Ablage hinter der Scheibe mit sieben Luftschlitzen, darunter dunkle Wand um das Anzeigegehäuse
    y1 = float(FORM.b_kante(2.162)) - .050; y = np.linspace(-y1, y1, 33); v = np.stack([FORM.x_vorn(y, np.full(33, 2.162)) - .058, y], 1); a = [(11.862, yw(11.862, 2.16)), (11.862, .859), (11.905, .450), (11.925, 0), (11.905, -.450), (11.862, -.859), (11.862, -yw(11.862, 2.16))]; ebene_z(mb, M["pult_hell"], Polygon(list(map(tuple, v)) + a).buffer(0), 2.162, 1); R.bogenwand(mb, M["pult_hell"], v, 2.104, 2.162, 1.0 if _vorn(v) else -1.0)
    for k in range(-3, 4): q = np.array([k * .245 - .05, k * .245 + .05]); xq = FORM.x_vorn(q, np.full(2, 2.162)) - .058; add_box(mb, G, (.004, .165, .011), (float(xq.mean()) + .0005, k * .245, 2.138), rot=rot_z(math.atan2(-(xq[1] - xq[0]), .1)))
    bw = lambda z: float(FORM.b_kante(z)) - .070; rand = lambda z, d: (lambda y: np.stack([FORM.x_vorn(y, np.full(27, z)) - d, y], 1))(np.linspace(-bw(z), bw(z), 27)); w = rand(1.95, .150); w[:, 0] = np.minimum(w[:, 0], 11.945); R.bogenwand(mb, G, w, 1.780, 2.106, 1.0 if _vorn(w) else -1.0); [ebene_z(mb, G, Polygon(np.vstack([w - [.03, 0], rand(q, .045)[::-1]])).buffer(0), z, n) for z, q, n in ((1.790, 1.80, 1), (2.103, 2.11, -1))]


def _vorn(P): t = P[len(P) // 2 + 1] - P[len(P) // 2 - 1]; return t[1] > 0


# ======================================================================= Raum
def raum(mb, li, M):
    W_, S, G, F = M["tf_wand"], M["tf_schrank"], M["innen_schwarz"], M["innen_fuge"]; ga, gb = np.arange(9.9, 12.3, .12), np.arange(1.2, 3.4, .12); K = {s: FL.KopfSeite(s) for s in (1, -1)}; zz = np.linspace(ZF - .01, ZD, 24); xk = FORM.x_kante(zz)
    yw = lambda x, z: float(FORM.y_seite(np.array([x]), np.array([z]))[0]) - T
    # Seitenwände mit Fensterausschnitt, Säulen und Feld über der Scheibe, Decke
    for s in (1, -1):
        FL.flaeche(mb, K[s], Polygon([(X0, ZF - .01), *zip(xk, zz), (X0, ZD)]).difference(KO.FENSTER.buffer(.004)), W_, ga, gb, off=-T, innen=True)
        for x in (10.780, ): FL.flaeche(mb, K[s], box(x - .0015, ZF, x + .0015, ZD), F, ga, gb, off=-T - .0008, innen=True)
        q = np.linspace(10.800, 11.200, 5); P = K[s].place(q, np.full(5, 3.170), -T - .030); tube(mb, M["pult_hell"], P, .022, 10); [add_box(mb, G, (.016, .050, .060), K[s].place(np.array([x]), np.array([3.170]), -T - .022)[0], r=.004, seg=1) for x in (10.790, 11.210)]          # Rollo über dem Seitenfenster
    b = FORM.b_kante(zz); front = Polygon([*zip(b, zz), *zip(-b[::-1], zz[::-1])]).buffer(0).intersection(box(-2, 1.76, 2, ZD)); FL.flaeche(mb, KO.KV, front.difference(KO.SICHT.buffer(.034)), W_, np.arange(-1.4, 1.41, .1), gb, off=-T - .004, innen=True)
    x = np.linspace(X0, float(FORM.x_kante(ZD)), 14); y = np.linspace(float(FORM.b_kante(ZD)), 0, 9); r = [(a, yw(a, ZD)) for a in x[:-1]] + [(float(FORM.x_vorn(np.array([c]), np.array([ZD]))[0]) - T - .002, max(c - T * (c > 1.0), 0)) for c in y]; decke = Polygon(r + [(a, -c) for a, c in r[::-1]]).buffer(0); ebene_z(mb, W_, decke.buffer(.004), ZD, -1); xs = float(FORM.x_vorn(np.array([0.0]), np.array([3.31]))[0]); quader(mb, W_, (xs - .215, xs - .040), (-.130, .130), (3.175, ZD + .02), r=.012)
    for a in (10.780, ): ebene_z(mb, F, decke.intersection(box(a - .0015, -2, a + .0015, 2)), ZD - .0008, -1)
    quader(mb, M["alu"], (10.930, 11.250), (-.075, .075), (ZD - .014, ZD + .01), r=.004); ebene_z(li, M["licht_fst"], rrect(10.945, -.060, 11.235, .060, .008, 3), ZD - .0146, -1)
    for s in (1, -1): T_ = mat4(np.column_stack([X_, -Y_, -Z_]), (11.080, s * .620, ZD)); add_lathe(mb, G, [(.050, 0), (.049, .005), (.040, .007), (.034, .003), (.010, .008), (0, .008)], 20, T_)          # Luftauslässe
    # Rückwand mit Türöffnung, Boden mit Stufe und Klappen
    t = IN.TUER_F(); ebene_x(mb, W_, box(-yw(X0, 2.0), ZF, yw(X0, 2.0), ZD).difference(t), X0, 1); extrude_2d(mb, M["alu"], t.buffer(.010).difference(t).intersection(box(-1, MA.Z_POD, 1, 9)), .018, plane_map((X0 - .014, 0, 0), Y_, Z_, X_)); P = [(a, yw(a, 1.4)) for a in np.linspace(X0, 11.86, 12)]; g = Polygon(P + [(a, -c) for a, c in P[::-1]]).difference(box(9.9, -.335, 9.990, .335)); ebene_z(mb, M["tf_boden"], g, ZF, 1, .5); ebene_x(mb, M["sockel"], box(-.335, MA.Z_POD, .335, ZF), 9.990, -1); ebene_z(mb, M["tf_boden"], box(9.945, -.336, 9.990, .336), MA.Z_POD, 1, .5); ebene_x(mb, M["stufe"], box(-.335, ZF - .030, .335, ZF), 9.9885, -1); ebene_z(mb, M["stufe"], box(9.990, -.335, 10.030, .335), ZF + .0012, 1)
    for q in ([(10.80, .36), (11.12, .36), (11.20, .46), (11.20, .74), (10.80, .74)], [(10.80, -.36), (11.12, -.36), (11.20, -.46), (11.20, -.74), (10.80, -.74)]): p = Polygon(q); ebene_z(mb, G, p.difference(p.buffer(-.016)), ZF + .0012, 1); [add_lathe(mb, M["schraube"], [(.009, .001), (.008, .003), (0, .0032)], 10, mat4(np.eye(3), (a * .88 + p.centroid.x * .12, b * .88 + p.centroid.y * .12, ZF))) for a, b in (q[0], q[2])]
    # Schränke hinter dem Fahrersitz
    for s in (1, -1):
        y0, x1 = .812, 10.735; g = Polygon([(X0 - .002, s * y0), (x1 - .020, s * y0), (x1, s * (y0 + .020)), (x1, s * (yw(x1, 2.3) + .01)), (X0 - .002, s * (yw(X0, 2.3) + .01))]); R.saeulenkoerper(mb, S, g, ZF + .080, ZD + .002, caps=False); R.saeulenkoerper(mb, M["sockel"], g.buffer(-.004), ZF, ZF + .080, caps=False); ebene_z(mb, M["sockel"], g.buffer(-.003), ZF + .081, 1)
        for z0, z1 in ((ZF + .110, 2.240), (2.250, 3.270)):          # Türen an der Gangseite und zum Sitz hin
            r = rrect(10.020, z0, 10.690, z1, .006, 2); ebene_y(mb, F, r.difference(r.buffer(-.0025)), s * (y0 - .0008), -s); r = rrect(*sorted((s * .860, s * 1.330))[:1], z0, sorted((s * .860, s * 1.330))[1], z1, .006, 2); ebene_x(mb, F, r.difference(r.buffer(-.0025)), x1 + .0008, 1)
            for z in (z0 + .15, z1 - .15): add_lathe(mb, M["edelstahl"], [(.016, 0), (.015, .004), (.007, .0045), (.006, .001), (0, .001)], 14, mat4(bau.frame_from_axis((0, -s, 0)), (10.650, s * y0, z))); add_lathe(mb, M["edelstahl"], [(.016, 0), (.015, .004), (.007, .0045), (.006, .001), (0, .001)], 14, mat4(bau.frame_from_axis((1, 0, 0)), (x1, s * .900, z)))
        for i in range(10): quader(mb, G, (x1 - .001, x1 + .0014), (s * .960, s * 1.240), (2.960 + i * .024, 2.969 + i * .024))
    quader(mb, M["pult_hell"], (9.990, 10.045), (-.780, .780), (3.232, ZD - .001), r=.010); cylinder(mb, M["alu"], (10.018, -.770, 3.226), (10.018, .770, 3.226), .006, 8)          # Rollo vor der Tür
    for y in (.480, .560): add_lathe(mb, M["edelstahl"], [(.017, 0), (.016, .004), (.006, .006), (.006, .030), (.011, .034), (.010, .042), (0, .044)], 14, mat4(bau.frame_from_axis((1, 0, 0)), (X0, y, 2.980)))          # Kleiderhaken
    # Sonnenschutz: graue Bahn vor dem oberen Teil der Scheibe mit Zugstange
    o = -T - .045; FL.flaeche(mb, KO.KV, box(-.820, 2.985, .820, 3.165), M["rollo_grau"], np.arange(-.8, .81, .2), np.arange(2.9, 3.2, .1), off=o); FL.flaeche(mb, KO.KV, box(-.820, 2.985, .820, 3.165), M["rollo_grau"], np.arange(-.8, .81, .2), np.arange(2.9, 3.2, .1), off=o - .001, innen=True); y = np.linspace(-.830, .830, 13); tube(mb, M["pult_hell"], KO.KV.place(y, np.full(13, 2.981), o), .008, 8); tube(mb, M["pult_hell"], KO.KV.place(y, np.full(13, 3.185), o), .024, 10)


def fahrersitz(mb, M):
    """Fahrersitz mit hellgrauem Stoff; Lage nach dem Grundriss, Sitzfläche 0,55 m über dem Boden."""
    s = MeshBuilder(); sitz612(s, M, 0.0, 0.0); P = np.asarray(s.verts, float); T_ = np.eye(4); T_[:3, 3] = (11.235 - P[:, 0].max(), 0, ZF - Z6 + .090); mb.extend(s, T_); quader(mb, M["innen_dunkel"], (10.70, 11.16), (-.21, .21), (ZF, ZF + .096), r=.010)


# ======================================================================= Zusammenbau
def stoffe(M):
    from bau import principled          # noqa: F401
    from materialhc import neu, srgb
    E = dict(M); E["pult_blau"] = neu("Pult blau RS1", srgb(*BLAU), rough=.42); E["innen_dunkel"] = M["innen_schwarz"]; E["rollo_grau"] = neu("Sonnenschutz grau", srgb(120, 126, 130), rough=.8)
    for k, c in FARBEN.items(): E["melder_" + k] = neu("Pultmelder " + k, srgb(*c), rough=.35, coat=.3)
    return E


def baue_fuehrerstand(M, parent, name="Fuehrerstand1"):
    """Führerstand unter dem Knoten parent. Rückgabe: Liste der Objekte."""
    import material650 as MT
    E = stoffe(M); L = MT.MH.LICHTER; B = lambda n, im: bau.image_material(n, bau.image_from_pil(n, im), rough=.18, emit_strength=L[n][1]); gr, dk = (158, 176, 50), (34, 44, 12)
    bi = dict(tacho=B("Licht_Anzeige_Tacho", tachobild()), technik=B("Licht_Anzeige_Technik", fahrzeugbild()), ebula=B("Licht_Anzeige_EBuLa", _lcd((("Zugart  U", "BRH 128"), ("Zug  84512", "BRA  38"), ("PZB 90 aktiv", "120 km/h")), 496, 166, gr, dk, 34)), funk=B("Licht_Anzeige_Zugfunk", _lcd((("GSM-R  ZF bereit",), ("Zug 84512",), ("Fdl Coburg",)), 380, 180, (142, 176, 60), dk, 34)))
    mb, li = MeshBuilder(), MeshBuilder(); pult(mb, bi, E); raum(mb, li, E); fahrersitz(mb, E); out = [mb.build(name, None, parent), li.build(name + "_Licht", None, parent)]; print(f"  Führerstand: {sum(len(f) - 2 for f in mb.faces)} Dreiecke", flush=True); return out


if __name__ == "__main__":
    import sys, bpy
    import material650 as MT
    bpy.ops.wm.read_factory_settings(use_empty=True); M, L = MT.materialien(); w = bau.empty("VT650", None, None); baue_fuehrerstand(M, w)
    if "kopf" in sys.argv:
        import collections; mbs = collections.defaultdict(MeshBuilder); KO.baue_kopf(mbs, M); [m.build("Kopf_" + k, None, w) for k, m in mbs.items()]
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[1])
