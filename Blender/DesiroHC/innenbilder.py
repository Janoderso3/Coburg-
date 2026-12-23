"""Bilder für den Innenraum des Desiro HC: Sitzstoffe, Bodenbelag, Lochblech, Luftschlitze, Zeichen und Aushänge,
Fahrgastbildschirme. Muster und Farben nach den Pressefotos der DB (IM2021110630 bis 632, p463) und den Commons-Fotos
„Franken-Thüringen-Express, Treppe“ und „Toilette“; Aushänge und Bildschirminhalte sind eigene Zeichnungen."""
import math
import numpy as np
from PIL import Image, ImageDraw

import flaechenhc          # setzt die Suchpfade
import bau
import beschriftung as BS
import beschriftung612 as B6
import beschriftunghc as BH
import sitze612 as S6
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, font

RAPPORT = 0.027                       # Teilung der kleinen Quadrate im Sitzstoff
STOFF_B, STOFF_H = 0.560, 4 * RAPPORT          # Kachel: volle Sitzbreite x vier Reihen
BODEN = 0.80                          # Kantenlänge der Bodenkachel


# ======================================================================= Kacheln
def stoff(klasse, w=512, h=128, seed=3):
    """Sitzstoff über die ganze Sitzbreite: hinten und vorn helle Mittelbahn mit neun Quadraten je Reihe, Seiten einfarbig."""
    r = np.random.default_rng(seed); x = ((np.arange(w) + 0.5) / w - 0.5) * STOFF_B; y = (np.arange(h) + 0.5) / h * STOFF_H; X, Y = np.meshgrid(x, y); q = lambda a: np.abs((a / RAPPORT + 0.5) % 1 - 0.5) * RAPPORT
    k = lambda d, b: np.clip((b - d) / 0.0012 + 0.5, 0, 1); bahn = k(np.abs(X), 0.1255); dx, dy = q(X), q(Y - RAPPORT / 2)
    if klasse == 2: seite, mitte, zeichen = (36, 38, 140), (56, 92, 214), (24, 30, 104); m = k(np.maximum(dx, dy), 0.0062)
    else: seite, mitte, zeichen = (54, 56, 62), (62, 64, 70), (150, 152, 157); m = k(np.maximum(dx, dy), 0.0066) - k(np.maximum(dx, dy), 0.0050)
    c = lambda t: np.array(t, float); A = c(seite) + (c(mitte) - c(seite)) * bahn[..., None]; A = A + (c(zeichen) - A) * (m * (np.abs(X) < 0.1225))[..., None]; naht = np.exp(-((np.abs(X) - 0.1275) / 0.0014) ** 2); A *= (1 - 0.35 * naht)[..., None]
    faden = 1 + 0.045 * ((np.add.outer(np.arange(h), np.arange(w)) % 2) * 2 - 1); return np.clip(A * faden[..., None] + r.normal(0, 3.0, (h, w, 1)), 0, 255).astype(np.uint8)


def boden(grund, hell, dunkel, dichte=2600, n=512, seed=5, gross=2):
    """Fugenloser Belag mit Einstreuung: kleine helle und dunkle Punkte, kachelbar."""
    r = np.random.default_rng(seed); A = np.ones((n, n, 3)) * np.array(grund, float); w = np.arange(n) / n * 2 * math.pi
    for f in (1, 2, 3): A *= (1 + 0.012 * np.sin(f * w + r.uniform(0, 6))[:, None] * np.cos(f * w + r.uniform(0, 6))[None])[..., None]
    for k in range(dichte):
        i, j = r.integers(0, n, 2); g = 1 if r.random() < 0.78 else gross; f = np.array(hell if r.random() < 0.62 else dunkel, float); a = r.uniform(0.35, 0.95); s = np.ix_((i + np.arange(g)) % n, (j + np.arange(g)) % n); A[s] = A[s] * (1 - a) + f * a
    return np.clip(A + r.normal(0, 1.6, (n, n, 1)), 0, 255).astype(np.uint8)


def lochblech(n=64, k=4, grund=(226, 227, 226), loch=(96, 99, 102)):
    x = (np.arange(n) + 0.5) / n * k % 1 - 0.5; d = np.hypot(x[:, None], x[None]); m = np.clip((0.24 - d) * n / k + 0.5, 0, 1)[..., None]; return (np.array(grund) * (1 - m) + np.array(loch) * m).astype(np.uint8)


def schlitze(n=128, h=64, k=8):
    """Luftauslass: senkrechte Schlitze mit runden Enden im hellen Blech (Oberdeck, Foto p463)."""
    x = np.abs(((np.arange(n) + 0.5) / n * k) % 1 - 0.5); y = np.abs((np.arange(h) + 0.5) / h - 0.5); m = np.clip((0.24 - x) * n / k + 0.5, 0, 1)[None] * np.clip((0.36 - y) * h + 0.5, 0, 1)[:, None]; m = m[..., None]; return (np.array((216, 218, 218)) * (1 - m) + np.array((46, 48, 52)) * m).astype(np.uint8)


# ======================================================================= Zeichen
ROT_I, GRUEN_I, BLAU_I = (196, 30, 34), (0, 116, 72), (18, 42, 112)
_t = lambda w, h, farbe, ppm=1300: B6._tafel_i(w, h, farbe, None, ppm)


def notausgang(links=True):
    """Fluchtwegzeichen: Pfeil und laufende Person (Foto Treppe)."""
    B, p = _t(0.150, 0.075, GRUEN_I); m = (lambda u: u) if links else (lambda u: 1 - u); q = lambda u, v: p(m(u), v); W = WEISS
    B.flaeche([q(.05, .50), q(.24, .16), q(.24, .36), q(.44, .36), q(.44, .64), q(.24, .64), q(.24, .84)], W); f = lambda u, v: q(.74 + u * .5, v); B.kreis(*f(-.04, .19), 0.0065, W)
    for l, b in (([f(-.03, .33), f(.05, .58)], .0100), ([f(.04, .56), f(-.12, .72), f(-.10, .90)], .0058), ([f(.05, .58), f(.20, .74), f(.34, .76)], .0058), ([f(-.02, .35), f(-.20, .48), f(-.30, .38)], .0048), ([f(-.01, .35), f(.16, .42), f(.22, .58)], .0048)): B.linie(l, W, b)
    return B


def loescher(links=False):
    B, p = _t(0.075, 0.150, ROT_I); q = B6.loescher_rot(0.066); B.bild(q.im, 0.0045, 0.0045, 0.066, 0.066); W = WEISS; s = -1 if links else 1; f = lambda u, v: p(.5 + s * u, v); B.flaeche([f(.26, .90), f(-.10, .90), f(.02, .84), f(-.24, .69), f(-.12, .63), f(.13, .78), f(.26, .71)], W); return B


def ziffer(z):
    B = Blatt(0.13, 0.20, 1200); B.text(0.065, 0.185, z, 0.165, (246, 248, 248), BS.FONT_BOLD, anker="m"); return B


def glasband():
    """Streifenband auf den Glasscheiben: Reihe weißer Felder über einer Linie (Foto 1. Klasse)."""
    B = Blatt(0.56, 0.030, 1000); [B.rechteck(0.004 + i * 0.031, 0.0, 0.024 + i * 0.031, 0.030, (240, 243, 243)) for i in range(18)]; return B


def pfeil_boden():
    B = Blatt(0.24, 0.30, 500); W = (222, 224, 224); B.linie([(0.120, 0.290), (0.120, 0.030)], W, 0.034); B.linie([(0.018, 0.128), (0.120, 0.024), (0.222, 0.128)], W, 0.034); return B


def ladefeld():
    """Zeichen für die Ladestelle auf den Tischen der 1. Klasse."""
    B = Blatt(0.110, 0.066, 1100); G = (60, 62, 66)
    for i in range(12): a = 0.003 + i * 0.0088; B.linie([(a, 0.003), (a + 0.005, 0.003)], G, 0.0014); B.linie([(a, 0.063), (a + 0.005, 0.063)], G, 0.0014)
    for i in range(7): a = 0.003 + i * 0.0088; B.linie([(0.003, a), (0.003, a + 0.005)], G, 0.0014); B.linie([(0.107, a), (0.107, a + 0.005)], G, 0.0014)
    B.rechteck(0.040, 0.020, 0.052, 0.046, None, r=0.002, rand=G, b=0.0016); [B.bogen(0.058, 0.033, 0.006 + 0.005 * k, -48, 48, G, 0.0018) for k in range(3)]; B.flaeche([(0.028, 0.020), (0.022, 0.034), (0.027, 0.034), (0.024, 0.046), (0.034, 0.030), (0.029, 0.030), (0.032, 0.020)], G); return B


def _blau(g=0.105): return _t(g, g, BLAU_I, 1200)


def wc(rolli=False):
    B, p = _blau(); W = WEISS
    if rolli: r = BH.rollstuhl(); h = 0.074; B.bild(r.im, 0.0525 - h * r.w / r.h / 2, 0.006, h * r.w / r.h, h)
    else: q = B6.wc_innen(0.105); B.bild(q.im, 0, 0, 0.105, 0.105); return B
    B.text(0.0525, 0.099, "WC", 0.014, W, DIN_FETT, anker="m"); return B


def gepaeck():
    B, p = _blau(); W = WEISS; B.rechteck(*p(.16, .52), *p(.84, .88), W, r=.006); B.rechteck(*p(.40, .44), *p(.60, .56), None, r=.004, rand=W, b=.004); B.rechteck(*p(.12, .38), *p(.88, .415), W); B.rechteck(*p(.22, .16), *p(.52, .34), W, r=.004); B.rechteck(*p(.60, .20), *p(.80, .34), W, r=.004); return B


def vorrang():
    """Aufkleber für Plätze mit Vorrang."""
    B, p = _blau(0.090); W = WEISS; B.kreis(*p(.28, .17), .0058, W); B.linie([p(.28, .28), p(.30, .56), p(.52, .56), p(.56, .84)], W, .0070); B.linie([p(.18, .46), p(.12, .88)], W, .0036); B.linie([p(.29, .36), p(.18, .48)], W, .0040); B.linie([p(.66, .24), p(.86, .24)], W, .0052); B.linie([p(.76, .14), p(.76, .34)], W, .0052); B.text(*p(.72, .95), "Vorrang", .0070, W, DIN_FETT, anker="m"); return B


def sprechstelle():
    """Weiße Platte der Notsprechstelle: Lautsprecherlöcher, Leuchten, SOS (Foto Mehrzweckbereich)."""
    B, p = _t(0.082, 0.150, (240, 241, 240)); G = (120, 124, 127); D = (60, 63, 66)
    for r, n in ((.004, 1), (.010, 8), (.016, 13)):
        for i in range(n): a = 2 * math.pi * i / n; B.kreis(0.041 + (r if n > 1 else 0) * math.cos(a), 0.040 + (r if n > 1 else 0) * math.sin(a), .0016, G)
    for i, t in enumerate(("Ruf", "Bitte warten", "Sprechen")): B.kreis(0.022 + i * 0.019, 0.074, .0026, D); B.text(0.022 + i * 0.019, 0.083, t[:6], .0030, D, DIN, anker="m")
    B.text(0.041, 0.142, "SOS", .0080, (20, 110, 60), DIN_FETT, anker="m"); return B


def notfenster():
    B, p = _t(0.106, 0.056, (188, 28, 34)); [B.text(0.006, 0.0145 + 0.0112 * i, s, 0.0050, WEISS, DIN) for i, s in enumerate(("Notfenster: erst einschlagen,", "wenn der Zug hält.", "Break glass only when", "the train has stopped."))]; return B


def notbremse():
    B, p = _t(0.100, 0.030, (240, 241, 240)); B.text(0.050, 0.0135, "Notbremse", .0080, ROT_I, DIN_FETT, anker="m"); B.text(0.050, 0.0245, "Nur bei Gefahr ziehen", .0048, (40, 42, 46), DIN, anker="m"); return B


_NETZ = {"Nürnberg Hbf": (.150, .505, "r"), "Fürth (Bay) Hbf": (.150, .465, "r"), "Erlangen": (.150, .425, "r"), "Forchheim": (.150, .385, "r"), "Bamberg": (.150, .335, "r"), "Haßfurt": (.105, .310, "u"), "Schweinfurt": (.072, .290, "o"), "Würzburg Hbf": (.045, .345, "u"), "Lichtenfels": (.205, .270, "r"), "Coburg": (.180, .215, "l"),
         "Sonneberg (Thür)": (.225, .170, "l"), "Erfurt Hbf": (.090, .100, "o"), "Kronach": (.262, .235, "r"), "Ludwigsstadt": (.292, .180, "r"), "Saalfeld (Saale)": (.275, .120, "r")}
_LINIEN = [("RE 14", (0, 132, 200), ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg", "Lichtenfels", "Kronach", "Ludwigsstadt", "Saalfeld (Saale)"]), ("RE 19", (226, 0, 26), ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg", "Coburg", "Sonneberg (Thür)"]),
           ("RE 20", (240, 142, 0), ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg", "Haßfurt", "Schweinfurt", "Würzburg Hbf"]), ("RE 28", (126, 60, 146), ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg", "Lichtenfels", "Coburg", "Sonneberg (Thür)"]), ("RE 29", (0, 148, 72), ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg", "Coburg", "Erfurt Hbf"])]


def netzplan():
    """Schematischer Plan der fünf Linien (eigene Zeichnung)."""
    B = Blatt(0.42, 0.594, 1000, (246, 247, 246)); S = (28, 30, 34); B.rechteck(0, 0, 0.42, 0.058, (226, 0, 26)); B.text(0.020, 0.039, "Franken-Thüringen-Express", 0.0185, WEISS, SANS)
    for i, (n, f, h) in enumerate(_LINIEN):
        o = (i - 2) * 0.0036; B.linie([(_NETZ[q][0] + o * .8, _NETZ[q][1] + o * .45) for q in h], f, 0.0031); y = 0.385 + i * 0.0250; B.rechteck(0.262, y, 0.292, y + 0.016, f, r=0.003); B.text(0.277, y + 0.0117, n, 0.0070, WEISS, DIN_FETT, anker="m"); B.text(0.298, y + 0.0117, "Nürnberg – " + h[-1].split(" (")[0].replace(" Hbf", ""), 0.0070, S, DIN)
    for n, (x, y, k) in _NETZ.items(): B.kreis(x, y, 0.0088, WEISS, S, 0.0020); d = {"l": (-0.015, 0.003, "r"), "r": (0.015, 0.003, "l"), "o": (0, -0.014, "m"), "u": (0, 0.022, "m")}[k]; B.text(x + d[0], y + d[1], n, 0.0078, S, DIN_FETT, anker=d[2])
    B.linie([(0.020, 0.560), (0.400, 0.560)], (150, 154, 158), 0.0008); B.text(0.020, 0.578, "Schematische Darstellung, nicht alle Halte", 0.0062, (90, 94, 98), DIN); L = B6.db_zeichen(0.022, 1000); B.bild(L.im, 0.400 - L.w, 0.5655, L.w, 0.022); return B


def plakat():
    """Hinweisplakat im Rahmen mit gezeichnetem Doppelstockzug."""
    B = Blatt(0.42, 0.594, 800, (226, 0, 26)); W = WEISS; B.text(0.034, 0.096, "Oben sitzen,", 0.033, W, SANS); B.text(0.034, 0.150, "weiter schauen.", 0.033, W, SANS); B.text(0.034, 0.206, "Der Doppelstockwagen", 0.0150, W, SANS); B.text(0.034, 0.232, "im Franken-Thüringen-Express", 0.0150, W, SANS); B.rechteck(0, 0.300, 0.42, 0.594, (240, 241, 239)); R, G, D = (206, 14, 16), (70, 76, 80), (38, 44, 52); y = 0.480
    B.flaeche([(0.000, y), (0.000, y - 0.074), (0.108, y - 0.074), (0.108, y)], R); B.flaeche([(0.114, y), (0.114, y - 0.082), (0.300, y - 0.082), (0.300, y)], R); B.flaeche([(0.306, y), (0.306, y - 0.074), (0.362, y - 0.074), (0.388, y - 0.052), (0.398, y - 0.022), (0.398, y)], R); B.rechteck(0.0, y - 0.008, 0.398, y, (206, 210, 208)); B.rechteck(0.0, y, 0.394, y + 0.008, G); B.flaeche([(0.366, y - 0.064), (0.384, y - 0.050), (0.391, y - 0.034), (0.374, y - 0.034)], D)
    for i in range(5): B.rechteck(0.140 + i * 0.027, y - 0.066, 0.163 + i * 0.027, y - 0.048, D, r=.002); B.rechteck(0.140 + i * 0.027, y - 0.034, 0.163 + i * 0.027, y - 0.015, D, r=.002)
    for x in (0.010, 0.040, 0.070, 0.322): B.rechteck(x, y - 0.050, x + 0.024, y - 0.028, D, r=.002)
    for x in (0.020, 0.046, 0.128, 0.150, 0.264, 0.286, 0.326, 0.350): B.kreis(x, y + 0.011, 0.0075, (44, 46, 48))
    L = B6.db_zeichen(0.036, 800); B.bild(L.im, 0.386 - L.w, 0.538, L.w, 0.036); B.text(0.034, 0.566, "Regio Bayern", 0.0150, (40, 44, 48), SANS); return B


def baue_innenatlas():
    """Alle Zeichen und Aushänge innen. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(ausgang_l=notausgang(True), ausgang_r=notausgang(False), loescher_l=loescher(True), loescher_r=loescher(False), eins=ziffer("1"), zwei=ziffer("2"), glasband=glasband(), pfeil=pfeil_boden(), rad_boden=BH.rad(0.60, 0.37), rolli_boden=BH.rollstuhl(), lade=ladefeld(), wc=wc(), wc_rolli=wc(True), gepaeck=gepaeck(), vorrang=vorrang(), sprechstelle=sprechstelle(),
             notbremse=notbremse(), notausstieg=B6.notausstieg(), hammer=B6.hammer(), nicht_oeffnen=notfenster(), nichtraucher=B6.nichtraucher_glas(0.075), mehrzweck=B6.mehrzweck_innen(), tuer_auf=B6.tuer_auf(), netzplan=netzplan(), plakat=plakat())
    A = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    B6._beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Fahrgastbildschirme (Foto Treppe: blauer Kopf, Linie im roten Feld, Perlenkette)
TFT = (640, 360)


def fahrgastinfo(ziele, spalten=4):
    """Bildschirmseiten je Ziel als Raster: Kopf mit Linie, Ziel und Uhrzeit, darunter Perlenkette der nächsten Halte."""
    w, h = TFT; I = BS.INTER; f = lambda n, g: font(I + n + ".otf", g); zeilen = (len(ziele) + spalten - 1) // spalten; A = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9)); BL, HE, W, R, T, G = (0, 128, 204), (236, 243, 248), (255, 255, 255), (214, 16, 40), (28, 46, 66), (96, 116, 134)
    for k, (linie, ziel, ueber, halte) in enumerate(ziele):
        im = Image.new("RGB", (w, h), HE); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, 104), fill=BL); d.text((w - 18, 10), "14:32", font=f("SemiBold", 28), fill=W, anchor="ra"); d.text((w - 110, 14), "23.12.2026", font=f("Regular", 21), fill=W, anchor="ra"); x = 20
        if linie: b = d.textlength(linie, font=f("Bold", 25)); d.rounded_rectangle((x, 10, x + b + 22, 43), 16, fill=R, outline=W, width=3); d.text((x + 11 + b / 2, 27), linie, font=f("Bold", 25), fill=W, anchor="mm")
        kopf = ziel or "Willkommen"; t = BS._passend(d, kopf, I + "Bold.otf", 44, w - 40); d.text((x, 74), kopf, font=t, fill=W, anchor="lm")
        if halte:
            folge = halte if len(halte) <= 5 else halte[:4] + [halte[-1]]; n = len(folge); z0 = 14 * 60 + 36; zeit = lambda m: f"{(z0 + m) // 60 % 24}:{(z0 + m) % 60:02d}"; d.text((66, 116), "Nächster Halt", font=f("Medium", 18), fill=G); y = lambda i: 156 + i * 44; d.line((36, y(0), 36, y(n - 1)), fill=(92, 176, 226), width=6); d.line((36, 106, 36, y(0)), fill=R, width=6)
            for i, (nm, m) in enumerate(folge):
                e = i in (0, n - 1); yy = y(i); d.ellipse((25, yy - 11, 47, yy + 11), fill=W, outline=R if i == 0 else (92, 176, 226), width=5)
                if i == 0: d.ellipse((31, yy - 5, 41, yy + 5), fill=R)
                if i == n - 1 and len(halte) > 5: d.rectangle((30, y(i) - 32, 42, y(i) - 22), fill=HE); d.line((30, y(i) - 22, 42, y(i) - 27), fill=(92, 176, 226), width=3); d.line((30, y(i) - 28, 42, y(i) - 33), fill=(92, 176, 226), width=3)
                d.text((66, yy), nm, font=BS._passend(d, nm, I + ("Bold" if e else "Medium") + ".otf", 30 if i == 0 else 25, w - 190), fill=T, anchor="lm"); d.text((w - 20, yy), zeit(m), font=f("Bold" if e else "Medium", 28 if i == 0 else 24), fill=T if e else G, anchor="rm")
        else: d.text((w / 2, 206), "Willkommen im", font=f("Medium", 28), fill=G, anchor="mm"); d.text((w / 2, 250), "Franken-Thüringen-Express", font=f("Bold", 36), fill=T, anchor="mm")
        A.paste(im, ((k % spalten) * w, (k // spalten) * h))
    return A, spalten, zeilen


# ======================================================================= Materialien
def materialien(M, B, P):
    from material import srgb
    M["stoff2"] = B("Sitzstoff 2. Klasse", stoff(2), rough=0.92); M["stoff1"] = B("Sitzstoff 1. Klasse", stoff(1), rough=0.92); M["boden"] = B("Bodenbelag", boden((99, 106, 115), (168, 174, 180), (62, 67, 73)), rough=0.42); M["boden_dunkel"] = B("Bodenbelag dunkel", boden((37, 39, 42), (172, 174, 172), (18, 19, 21), 900, 256, 8), rough=0.55)
    M["holz_tisch"] = B("Tisch Buche", S6.holzbild(), rough=0.45, coat=0.3); M["holz_kante"] = P("Tischkante", srgb(172, 176, 178), rough=0.4); M["lochblech"] = B("Decke Lochblech", lochblech(), rough=0.6); M["luftschlitz"] = B("Luftauslass", schlitze(), rough=0.55); M["innen_oben"] = P("Decke Oberdeck", srgb(217, 219, 220), rough=0.45); M["innen_kante"] = P("Stufenkante", srgb(206, 206, 200), rough=0.38, metal=0.35)
    M["sitz_ruecken"] = P("Sitzrueckenschale", srgb(112, 117, 118), rough=0.6); M["monitor"] = P("Monitorrahmen", srgb(14, 15, 17), rough=0.32, coat=0.4); M["monitor_weiss"] = P("Monitorhaube", srgb(226, 228, 226), rough=0.4); M["innen_schwarz"] = P("Innen schwarz", srgb(20, 21, 23), rough=0.5); M["keramik"] = P("Keramik weiss", srgb(240, 241, 239), rough=0.18, coat=0.6); M["spiegel"] = P("Spiegel", (0.86, 0.88, 0.89), rough=0.03, metal=1.0); M["treppe_grau"] = P("Treppenwange grau", srgb(66, 70, 75), rough=0.5); M["bodenzeichen"] = P("Bodenzeichen", srgb(216, 218, 214), rough=0.6)


if __name__ == "__main__":
    import sys, os
    import massehc as MA
    z = sys.argv[1]; os.makedirs(z, exist_ok=True)
    for n, b in dict(stoff2=stoff(2), stoff1=stoff(1), boden=boden((99, 106, 115), (168, 174, 180), (62, 67, 73)), dunkel=boden((37, 39, 42), (172, 174, 172), (18, 19, 21), 900, 256, 8), loch=lochblech(), schlitz=schlitze()).items(): Image.fromarray(b).save(f"{z}/{n}.png")
    A, m = baue_innenatlas(); A.img.save(z + "/innenatlas.png"); print(A.img.size, len(m)); t, a, b = fahrgastinfo(MA.ZIELE); t.save(z + "/tft.png"); print(t.size, a, b)
