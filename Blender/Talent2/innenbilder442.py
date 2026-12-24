"""Bilder und Innenstoffe des Talent 2: Sitzbezüge, Gitter, Ablageplatten, Zeichen, Aushänge, Fahrgastbildschirme. Muster und Farben sind
nach den Pressefotos des Franken-Thüringen-Express (11.09.2012) und des Regio-Netzes Dresden gezeichnet; kein Foto ist als Textur
verwendet. Aushänge, Spieltisch und Bildschirminhalte sind eigene Zeichnungen."""
import math
import numpy as np
from PIL import Image, ImageDraw

import flaechen442          # setzt die Suchpfade
import bau
import innenbilder as IB
import beschriftung as BS
import beschriftung612 as B6
import beschriftunghc as BHC
import sitze612 as S6
import beschriftung442 as BH
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, font

KARO = 0.031                          # Teilung der dunklen Quadrate im Sitzstoff (Pressefoto FTX: 14 mm Quadrat alle 31 mm)
STOFF_B, STOFF_H = 18 * KARO, 4 * KARO          # Kachel des Sitznetzes: volle Sitzbreite x vier Reihen
IB.STOFF_B, IB.STOFF_H = STOFF_B, STOFF_H          # sitzehc rechnet die Bildkoordinaten mit diesen Maßen
SITZBLAU, KAROBLAU = (47, 78, 196), (16, 22, 66)


# ======================================================================= Kacheln
def stoff(px=34, seed=4):
    """Leuchtend blauer Sitzstoff mit dunklen Quadraten (18 x 4 je Kachel), feines Gewebe."""
    w, h = 18 * px, 4 * px; r = np.random.default_rng(seed); q = lambda n: np.abs((np.arange(n) + .5) / px % 1 - .5) * KARO; k = lambda d: np.clip((.0072 - d) / .0010 + .5, 0, 1); A = (k(q(h))[:, None] * k(q(w))[None])[..., None]; B = np.array(SITZBLAU, float) * (1 - A) + np.array(KAROBLAU, float) * A
    f = 1 + .055 * ((np.add.outer(np.arange(h), np.arange(w)) % 2) * 2 - 1); return np.clip(B * f[..., None] + r.normal(0, 3.5, (h, w, 1)), 0, 255).astype(np.uint8)


def stoff_kinder(seed=11):
    """Bezug der Sitzgruppe für Kinder: bunte Buchstaben und Ziffern auf blauem Grund (eigene Zeichnung)."""
    from PIL import ImageFont
    k = 1100; w, h = int(STOFF_B * k), int(STOFF_H * k); im = Image.new("RGB", (w, h), (38, 64, 160)); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); F = [(250, 200, 30), (236, 64, 52), (90, 190, 80), (245, 245, 240), (244, 132, 30), (110, 190, 240)]; f = font(BS.FONT_BOLD, 50); z = list("ABCDEFGHKLMNPRSTUVXYZ23456789")
    for i in range(11):
        for j in range(3):
            x, y = (i + .5 + .5 * (j % 2)) * w / 11 % w, (j + .5) * h / 3; q = Image.new("RGBA", (90, 90), (0, 0, 0, 0)); ImageDraw.Draw(q).text((45, 45), str(r.choice(z)), font=f, fill=F[int(r.integers(len(F)))] + (255,), anchor="mm"); q = q.rotate(float(r.uniform(-32, 32)), Image.BICUBIC)
            for dx in (-w, 0, w):
                for dy in (-h, 0, h): im.paste(q, (int(x) + dx - 45, int(y) + dy - 45), q)
    return np.asarray(im)


def leder(farbe, w=512, h=128, seed=8, nahtlage=.150):
    """Glattes Leder mit feiner Narbung und zwei Längsnähten."""
    r = np.random.default_rng(seed); A = r.normal(0, 1, (h, w))
    for ax in (0, 1): A = (A + np.roll(A, 1, ax) + np.roll(A, -1, ax)) / 1.9
    x = np.abs((np.arange(w) + .5) / w - .5) * STOFF_B; naht = np.exp(-((x - nahtlage) / .0018) ** 2)[None, :, None]; return np.clip(np.array(farbe, float) * (1 + .035 * A[..., None]) * (1 - .45 * naht), 0, 255).astype(np.uint8)


def gitter(n=96, k=4):
    """Schwarzes Lüftungsgitter neben den Leuchten: quadratische Maschen, 26 mm Teilung (Foto 1. Klasse)."""
    q = np.abs((np.arange(n) + .5) / n * k % 1 - .5); m = np.clip((.36 - np.maximum(q[:, None], q[None])) * n / k + .5, 0, 1)[..., None]; return (np.array((44, 43, 44)) * (1 - m) + np.array((9, 9, 10)) * m).astype(np.uint8)


def ablageplatte(hell=False, n=64, h=160):
    """Platte der Gepäckablage (eine Teilung längs, ganze Tiefe quer) mit einem Schlitz; in der 1. Klasse scheint Licht hindurch."""
    x = np.abs((np.arange(n) + .5) / n - .5) * .140; y = np.abs((np.arange(h) + .5) / h - .5) * .340; d = np.hypot(np.maximum(y - .144, 0)[:, None], x[None]); m = np.clip((.0062 - d) / .0016 + .5, 0, 1)[..., None]; r = np.random.default_rng(3)
    return np.clip(np.array((176, 146, 128)) * (1 - m) + np.array((214, 196, 160) if hell else (52, 42, 38)) * m + r.normal(0, 2.0, (h, n, 1)), 0, 255).astype(np.uint8)


def rautennetz(n=48):
    """Schwarzes Netz der Tasche an der Rückenschale."""
    a = (np.arange(n) + .5) / n; u, v = np.add.outer(a, a) % 1, np.subtract.outer(a, a) % 1; m = np.minimum(np.abs(u - .5), np.abs(v - .5)) < .11; return np.where(m[..., None], (24, 24, 27), (82, 88, 98)).astype(np.uint8)


def noppen(n=64):
    """Braune Gummimatte im Übergang: Riefen längs mit Noppen."""
    a = (np.arange(n) + .5) / n * 4 % 1 - .5; d = np.hypot(a[:, None], a[None]); m = np.clip((.30 - d) * n / 4 + .5, 0, 1)[..., None]; return (np.array((86, 68, 55)) * (1 - m) + np.array((140, 113, 92)) * m).astype(np.uint8)


def lochreihe(n=64):
    """Blende des Heizkanals: eine Reihe kleiner Löcher im grauen Blech (Foto Fahrradplatz)."""
    a = (np.arange(n) + .5) / n; d = np.hypot((a - .5)[None], (a - .28)[:, None]); m = np.clip((.10 - d) * n + .5, 0, 1)[..., None]; return (np.array((142, 143, 143)) * (1 - m) + np.array((40, 41, 43)) * m).astype(np.uint8)


# ======================================================================= Aushänge
_NETZ = {"Nürnberg Hbf": (.165, .500, "r"), "Fürth (Bay) Hbf": (.165, .460, "r"), "Erlangen": (.165, .420, "r"), "Forchheim": (.165, .380, "r"), "Bamberg": (.165, .330, "r"), "Haßfurt": (.120, .305, "u"), "Schweinfurt": (.082, .285, "o"), "Würzburg Hbf": (.050, .340, "u"),
         "Lichtenfels": (.215, .265, "r"), "Coburg": (.185, .205, "l"), "Sonneberg (Thür)": (.225, .150, "l"), "Kronach": (.270, .230, "r"), "Ludwigsstadt": (.298, .188, "r"), "Saalfeld (Saale)": (.288, .140, "r"), "Jena Saalbf": (.312, .100, "l")}
_STAMM = ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg"]
_LINIEN = [((226, 0, 26), _STAMM + ["Lichtenfels", "Coburg", "Sonneberg (Thür)"]), ((0, 116, 176), _STAMM + ["Lichtenfels", "Kronach", "Ludwigsstadt", "Saalfeld (Saale)", "Jena Saalbf"]), ((240, 142, 0), _STAMM + ["Haßfurt", "Schweinfurt", "Würzburg Hbf"])]


def netzplan():
    """Schematischer Plan der Linien im Netz des Franken-Thüringen-Express bis 2023 (eigene Zeichnung)."""
    B = Blatt(0.42, 0.594, 930, (246, 247, 246)); S = (28, 30, 34); B.rechteck(0, 0, 0.42, 0.058, (226, 0, 26)); B.text(0.020, 0.039, "Franken-Thüringen-Express", 0.0185, WEISS, SANS)
    for i, (f, h) in enumerate(_LINIEN):
        o = (i - 1) * 0.0044; B.linie([(_NETZ[q][0] + o * .8, _NETZ[q][1] + o * .45) for q in h], f, 0.0036); y = 0.470 + i * 0.0270; B.rechteck(0.268, y, 0.294, y + 0.016, f, r=0.003); B.text(0.281, y + 0.0117, "RE", 0.0075, WEISS, DIN_FETT, anker="m"); B.text(0.301, y + 0.0117, "Nürnberg – " + h[-1].split(" (")[0].replace(" Hbf", ""), 0.0076, S, DIN)
    for n, (x, y, k) in _NETZ.items(): B.kreis(x, y, 0.0088, WEISS, S, 0.0020); d = {"l": (-0.015, 0.003, "r"), "r": (0.015, 0.003, "l"), "o": (0, -0.014, "m"), "u": (0, 0.022, "m")}[k]; B.text(x + d[0], y + d[1], n, 0.0078, S, DIN_FETT, anker=d[2])
    B.linie([(0.020, 0.560), (0.400, 0.560)], (150, 154, 158), 0.0008); B.text(0.020, 0.578, "Schematische Darstellung, nicht alle Halte", 0.0062, (90, 94, 98), DIN); L = B6.db_zeichen(0.022, 1000); B.bild(L.im, 0.400 - L.w, 0.5655, L.w, 0.022); return B


def plakat():
    """Hinweisplakat mit gezeichnetem Talent 2."""
    B = Blatt(0.42, 0.594, 800, (226, 0, 26)); W = WEISS; B.text(0.034, 0.096, "Einsteigen,", 0.034, W, SANS); B.text(0.034, 0.152, "ankommen.", 0.034, W, SANS); B.text(0.034, 0.208, "Von Nürnberg nach Coburg", 0.0150, W, SANS); B.text(0.034, 0.234, "und Sonneberg ohne Umsteigen", 0.0150, W, SANS); B.rechteck(0, 0.300, 0.42, 0.594, (240, 241, 239)); R, G, D = (206, 14, 16), (70, 76, 80), (44, 47, 52); y = 0.470
    B.flaeche([(0.0, y), (0.0, y - .078), (.300, y - .078), (.336, y - .070), (.364, y - .048), (.384, y - .020), (.392, y)], R); B.rechteck(0.0, y - .056, .318, y - .030, D); B.flaeche([(.300, y - .066), (.334, y - .064), (.358, y - .046), (.372, y - .028), (.318, y - .030)], D); B.rechteck(0.0, y - .078, .300, y - .073, (120, 124, 126)); B.rechteck(0.0, y - .008, .390, y + .004, (206, 210, 208)); B.rechteck(.020, y - .086, .110, y - .078, G); B.rechteck(.170, y - .086, .262, y - .078, G)
    for x in (.060, .206): B.rechteck(x, y - .060, x + .026, y, (206, 210, 208)); B.rechteck(x + .003, y - .052, x + .012, y - .022, D); B.rechteck(x + .014, y - .052, x + .023, y - .022, D)
    for x in (.006, .032, .100, .128, .246, .274): B.rechteck(x, y - .052, x + .021, y - .034, (92, 104, 118), r=.002)
    B.linie([(.137, y - .078), (.137, y + .004)], (30, 32, 34), .003); [B.kreis(x, y + .010, .0085, (40, 42, 44)) for x in (.122, .152, .306, .332)]; L = B6.db_zeichen(0.036, 800); B.bild(L.im, 0.386 - L.w, 0.538, L.w, 0.036); B.text(0.034, 0.566, "DB Regio Franken", 0.0150, (40, 44, 48), SANS); return B


# ======================================================================= Zeichen an der Türsäule
def _rolli():
    """Blaues Zeichen für die Rollstuhlplätze."""
    B, R = Blatt(.130, .130, 1200, (18, 62, 134)), BHC.rollstuhl(); k = .104 / max(R.w, R.h); B.bild(R.im, (.130 - R.w * k) / 2, (.130 - R.h * k) / 2, R.w * k, R.h * k); return B


def _anweisung(zeilen, w=.082, h=.120):
    """Rot-weißer Aufkleber neben Notbremse und Notentriegelung."""
    B, p = IB._t(w, h, (196, 30, 34)); [B.text(.006, .014 + .0098 * i, s, .0054, WEISS, DIN_FETT if i == 0 else DIN) for i, s in enumerate(zeilen)]; return B


BLAU_I = (30, 48, 128)


def _leiste(teile, g=.078):
    """Reihe blauer Quadrate mit weißen Zeichen: Wegweiser an der Deckenblende (Foto 1. Klasse)."""
    B = Blatt(g * len(teile) + .008 * (len(teile) - 1), g, 1100); W = WEISS
    for i, t in enumerate(teile):
        x = i * (g + .008); p = lambda u, v: (x + g * u, g * v); B.rechteck(x, 0, x + g, g, BLAU_I, r=.004)
        if t == "auf": B.flaeche([p(.50, .14), p(.80, .46), p(.60, .46), p(.60, .86), p(.40, .86), p(.40, .46), p(.20, .46)], W)
        elif t == "rad": q = B6.rad(); k = .84 * g / q.w; B.bild(q.im, x + g * .08, (g - q.h * k) / 2, q.w * k, q.h * k)
        elif t == "rolli": q = BHC.rollstuhl(); k = .80 * g / max(q.w, q.h); B.bild(q.im, x + (g - q.w * k) / 2, (g - q.h * k) / 2, q.w * k, q.h * k)
        else: B.text(x + g / 2, g * (.79 if len(t) == 1 else .67), t, g * (.60 if len(t) == 1 else .34), W, DIN_FETT, anker="m")
    return B


def _kamera():
    """Hinweis auf die Videoaufzeichnung (eigene Zeichnung)."""
    B, p = IB._t(.080, .105, (22, 24, 40)); W = WEISS; B.flaeche([p(.16, .16), p(.70, .26), p(.66, .46), p(.12, .36)], W); B.flaeche([p(.72, .29), p(.84, .25), p(.80, .49), p(.69, .43)], W); B.linie([p(.34, .42), p(.34, .56), p(.12, .56)], W, .0045); [B.text(.040, .076 + .0095 * i, t, .0056 if i == 0 else .0042, W, DIN_FETT if i == 0 else DIN, anker="m") for i, t in enumerate(("Videoaufzeichnung", "Video surveillance"))]; return B


def _gelb(zeilen, w=.075, h=.150):
    """Gelber Aufkleber mit schwarzem Text."""
    B, p = IB._t(w, h, (244, 200, 28)); S = (24, 24, 26); [B.text(.006, .015 + .0110 * i, t, .0056, S, DIN_FETT if i == 0 else DIN) for i, t in enumerate(zeilen)]; return B


def _abfallzeichen():
    B, p = IB._t(.050, .050, (244, 200, 28)); S = (24, 24, 26); B.kreis(*p(.38, .22), .0050, S); B.linie([p(.38, .34), p(.36, .60), p(.24, .86)], S, .0062); B.linie([p(.36, .60), p(.48, .86)], S, .0062); B.linie([p(.38, .40), p(.62, .50)], S, .0045); B.rechteck(*p(.66, .58), *p(.86, .88), S, r=.002); return B


def _wcschild():
    """Schild neben der Tür des WC: Rollstuhl und WC untereinander."""
    B = Blatt(.090, .190, 1200); W = WEISS
    for i, t in enumerate(("r", "WC")):
        B.rechteck(0, i * .100, .090, i * .100 + .090, BLAU_I, r=.004)
        if t == "r": q = BHC.rollstuhl(); k = .072 / max(q.w, q.h); B.bild(q.im, (.090 - q.w * k) / 2, (.090 - q.h * k) / 2, q.w * k, q.h * k)
        else: B.text(.045, i * .100 + .058, t, .027, W, DIN_FETT, anker="m")
    return B


def spieltisch():
    """Spielplan auf dem Tisch der Kindergruppe: Bahnstrecke mit Feldern von Bamberg nach Sonneberg (eigene Zeichnung)."""
    B = Blatt(.420, .340, 900, (232, 238, 226)); G = (120, 176, 96); [B.kreis(x, y, r, G) for x, y, r in ((.05, .06, .035), (.37, .29, .045), (.20, .17, .040), (.33, .05, .028), (.08, .28, .030))]; P = [(.030, .300), (.130, .310), (.215, .265), (.190, .190), (.100, .165), (.060, .110), (.120, .045), (.225, .060), (.275, .130), (.350, .180), (.390, .110), (.380, .040)]
    from shapely.geometry import LineString
    l = LineString([tuple(q) for q in _kurve(P)]); q = [l.interpolate(t, normalized=True) for t in np.linspace(0, 1, 80)]; B.linie([(a.x, a.y) for a in q], (90, 90, 96), .0150); B.linie([(a.x, a.y) for a in q], (236, 236, 232), .0105); F = [(226, 0, 26), (250, 200, 30), (36, 92, 190), (60, 160, 80)]
    for i, t in enumerate(np.linspace(0, 1, 22)): a = l.interpolate(t, normalized=True); B.kreis(a.x, a.y, .0098, F[i % 4], WEISS, .0016); B.text(a.x, a.y + .0032, str(i + 1), .0066, WEISS, DIN_FETT, anker="m")
    B.text(.030, .333, "Start", .0085, (40, 42, 46), DIN_FETT, anker="m"); B.text(.380, .024, "Ziel", .0085, (40, 42, 46), DIN_FETT, anker="m"); B.text(.210, .332, "Mit dem Zug nach Sonneberg", .0100, (200, 20, 30), DIN_FETT, anker="l"); return B


def _kurve(P):
    from flaechen612 import glatt
    return glatt(P, 8)


def baue_innenatlas():
    """Alle Zeichen und Aushänge innen. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(ausgang_l=IB.notausgang(True), ausgang_r=IB.notausgang(False), loescher_l=IB.loescher(True), loescher_r=IB.loescher(False), pfeil_rot=B6.pfeil_rot(.070), loescher=B6.loescher_rot(.070), eins=IB.ziffer("1"), glasband=IB.glasband(), rolli_boden=BHC.rollstuhl(), rad_boden=BHC.rad(0.60, 0.37), rolli=_rolli(), wcschild=_wcschild(), vorrang=IB.vorrang(), sprechstelle=IB.sprechstelle(), notausstieg=B6.notausstieg(), hammer=B6.hammer(),
             nicht_oeffnen=IB.notfenster(), nichtraucher=B6.nichtraucher_glas(0.075), mehrzweck=B6.mehrzweck_innen(), netzplan=netzplan(), plakat=plakat(), text_notbremse=_anweisung(("NOTBREMSE", "Griff nur bei Gefahr", "ziehen. Missbrauch", "wird bestraft.", "EMERGENCY BRAKE", "Pull handle only in", "case of emergency.")), text_nottuer=_anweisung(("NOTÖFFNUNG", "Nur bei Gefahr und", "Stillstand: Klappe", "öffnen, Hebel ziehen,", "Tür von Hand öffnen.", "EMERGENCY EXIT", "Pull lever, push door.")),
             weg_vorn=_leiste(("auf", "1", "2")), weg_vorn2=_leiste(("auf", "2")), weg_wc=_leiste(("auf", "WC", "rolli", "rad")), kamera=_kamera(), abfall=_abfallzeichen(), gelb=_gelb(("Bitte zurücktreten", "Tür öffnet und", "schließt selbsttätig.", "Trittstufe fährt aus.", "", "Please stand back", "Doors open and", "close automatically.")), spieltisch=spieltisch())
    A = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    B6._beschneiden(A); A.img = BH.fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Fahrgastbildschirme
TFT = (512, 384)
_AB = {"Nürnberg Hbf": "Sonneberg (Thür) Hbf", "Bamberg": "Nürnberg Hbf", "Jena Saalbf": "Nürnberg Hbf"}          # Startbahnhof, sonst Nürnberg


def fahrgastinfo(ziele, spalten=4):
    """Bildschirmseiten je Ziel als Raster, aufgebaut wie auf den Pressefotos vom September 2012: blauer Kopf mit Gattung und Laufweg,
    helles Feld mit der nächsten Station, darunter die weiteren Stationen als Perlenkette."""
    w, h = TFT; I = BS.INTER; f = lambda n, g: font(I + n + ".otf", g); zeilen = (len(ziele) + spalten - 1) // spalten; A = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9)); BL, HE, W, T = (42, 50, 140), (222, 232, 238), (250, 251, 253), (74, 84, 118)
    for k, (linie, ziel, ueber, halte) in enumerate(ziele):
        im = Image.new("RGB", (w, h), BL); d = ImageDraw.Draw(im); ab = _AB.get(ziel, "Nürnberg Hbf") if linie != "RB" else "Sonneberg (Thür) Hbf"; kopf = f"{ab.replace(' Hbf', '') if ziel.endswith('Hbf') else ab} – {ziel}" if halte else ziel or "Franken-Thüringen-Express"; d.text((w - 12, 12), "14:32", font=f("Medium", 17), fill=W, anchor="ra")
        if linie: d.text((22, 11), linie, font=f("Bold", 30), fill=W)
        d.text((22, 62), kopf, font=BS._passend(d, kopf, I + "SemiBold.otf", 24, w - 40), fill=W, anchor="lm"); d.rectangle((0, 90, w, 188), fill=HE); z0 = 14 * 60 + 36; zeit = lambda m: f"{(z0 + m) // 60 % 24}:{(z0 + m) % 60:02d}"
        if halte:
            nm, m = halte[0]; d.text((132, 96), "Nächste Station", font=f("Medium", 19), fill=T); d.text((132, 138), nm, font=BS._passend(d, nm, I + "SemiBold.otf", 32, w - 146), fill=T, anchor="lm"); d.text((132, 161), f"noch {m + 4} Minuten", font=f("Medium", 19), fill=T); d.text((22, 138), zeit(m), font=f("SemiBold", 28), fill=T, anchor="lm"); rest = halte[1:]; folge = rest if len(rest) <= 5 else rest[:4] + [rest[-1]]
            if rest: d.text((132, 194), "Weitere Stationen:", font=f("Medium", 19), fill=W); y = lambda i: 233 + i * 30; d.line((104, 188, 104, y(len(folge) - 1)), fill=W, width=4)
            for i, (nm, m) in enumerate(folge):
                d.rounded_rectangle((95, y(i) - 9, 113, y(i) + 9), 5, fill=BL, outline=W, width=4); d.text((132, y(i)), nm, font=BS._passend(d, nm, I + "SemiBold.otf", 24, w - 146), fill=W, anchor="lm"); d.text((22, y(i)), zeit(m), font=f("SemiBold", 23), fill=W, anchor="lm")
                if i == len(folge) - 1 and len(rest) > 5: d.rectangle((99, y(i) - 22, 109, y(i) - 10), fill=BL); [d.ellipse((102, y(i) - 21 + 5 * q, 106, y(i) - 17 + 5 * q), fill=W) for q in range(2)]
        else: d.text((w / 2, 139), "Willkommen an Bord", font=f("SemiBold", 32), fill=T, anchor="mm"); d.text((w / 2, 280), "DB Regio Franken", font=f("SemiBold", 28), fill=W, anchor="mm")
        A.paste(im, ((k % spalten) * w, (k // spalten) * h))
    return A, spalten, zeilen


# ======================================================================= Materialien
def materialien(M, P):
    """Innenstoffe des Talent 2, Farben nach den Pressefotos des FTX (11.09.2012). P = Materialfunktion (principled ohne Altlasten)."""
    from material import srgb
    B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k); boden = IB.boden
    # Sitze
    M["stoff2"] = B("Sitzstoff 2. Klasse", stoff(), rough=0.90); M["stoff_kinder"] = B("Sitzstoff Kindergruppe", stoff_kinder(), rough=0.90); M["stoff1"] = B("Sitzleder 1. Klasse", leder((36, 38, 46)), rough=0.42); M["kopf_leder"] = P("Kopfteil Kunstleder blau", srgb(58, 57, 98), rough=0.5); M["kopf_erste"] = P("Kopfteil 1. Klasse", srgb(34, 36, 43), rough=0.40)
    M["sitz_ruecken"] = P("Sitzrueckenschale", srgb(112, 120, 134), rough=0.48); M["sitz_rahmen"] = P("Sitzrahmen hell", srgb(176, 184, 194), rough=0.42); M["sitz_griff"] = P("Sitzgriff", srgb(206, 208, 206), rough=0.34, coat=0.3); M["armlehne"] = P("Armlehne Holz", srgb(206, 124, 58), rough=0.42, coat=0.25); M["armlehne_grau"] = M["sitz_rahmen"]; M["sitz_fuss"] = P("Sitzfuss", srgb(84, 90, 98), rough=0.5, metal=0.2); M["schale_dunkel"] = P("Sitzschale dunkel", srgb(96, 99, 104), rough=0.5); M["sitz_netz"] = B("Sitztasche Netz", rautennetz(), rough=0.8)
    M["holz_tisch"] = P("Tisch Holz braun", srgb(140, 78, 58), rough=0.40, coat=0.3); M["holz_kante"] = P("Tischkante", srgb(214, 132, 62), rough=0.42); M["holz_erste"] = P("Tisch Holz 1. Klasse", srgb(222, 168, 104), rough=0.38, coat=0.3)
    # Böden, Wände, Decke
    M["boden"] = B("Bodenbelag", boden((78, 84, 95), (138, 146, 158), (50, 55, 64)), rough=0.42); M["boden_dunkel"] = B("Bodenbelag dunkel", boden((52, 54, 60), (140, 144, 150), (28, 30, 34), 1200, 256, 8), rough=0.55); M["matte_uebergang"] = B("Gummimatte Uebergang", noppen(), rough=0.7); M["sockel"] = P("Sockel blaugrau", srgb(101, 107, 120), rough=0.5); M["innen_kante"] = P("Bodenleiste Aluminium", srgb(200, 202, 202), rough=0.38, metal=0.5)
    M["innen_wand"] = P("Innenwand", srgb(231, 228, 217), rough=0.46); M["innen_decke"] = P("Decke", srgb(236, 235, 229), rough=0.5); M["innen_unten"] = M["innen_wand"]; M["innen_fuge"] = P("Innenfuge", srgb(142, 141, 134), rough=0.6); M["innen_oben"] = M["innen_decke"]; M["leuchte_rahmen"] = P("Leuchte Zwischenstueck", srgb(164, 172, 184), rough=0.32, metal=0.55); M["decke_gitter"] = B("Lueftungsgitter", gitter(), rough=0.6); M["heizkanal"] = B("Heizkanal", lochreihe(), rough=0.42, metal=0.35)
    M["ablage"] = B("Gepaeckablage Platte", ablageplatte(), rough=0.5); M["ablage_hell"] = B("Gepaeckablage Platte hell", ablageplatte(True), rough=0.5); M["ablage_rohr"] = P("Gepaeckablage Rohr", srgb(208, 208, 203), rough=0.36, coat=0.2); M["ablage_flosse"] = P("Gepaeckablage Buegel", srgb(150, 140, 126), rough=0.45)
    # Türraum
    M["saeule"] = P("Tuerschrank silbergrau", srgb(158, 163, 172), rough=0.40, coat=0.15); M["saeule_hell"] = P("Tuerschrank Mulde", srgb(196, 198, 198), rough=0.34, coat=0.3); M["portal"] = P("Portal olivgrau", srgb(122, 121, 104), rough=0.45); M["stange"] = P("Haltestange orange", srgb(238, 124, 24), rough=0.33, coat=0.35); M["stange_gelb"] = P("Griffstange gelborange", srgb(246, 158, 28), rough=0.33, coat=0.35); M["stange_alu"] = P("Pfosten Aluminium", srgb(186, 189, 191), rough=0.3, metal=0.85); M["abfall"] = P("Abfallbehaelter", srgb(196, 199, 200), rough=0.42, coat=0.15); M["monitor_weiss"] = P("Monitorgehaeuse", srgb(204, 204, 198), rough=0.42)
    M["wc_wand"] = P("WC Wandpaneel", srgb(226, 228, 224), rough=0.32, coat=0.25); M["wc_platte"] = P("WC Waschtisch", srgb(120, 124, 128), rough=0.35, coat=0.3)
    # Kleinteile
    M["lochblech"] = B("Lochblech", IB.lochblech(), rough=0.6); M["monitor"] = P("Monitorrahmen", srgb(14, 15, 17), rough=0.32, coat=0.4); M["innen_schwarz"] = P("Innen schwarz", srgb(20, 21, 23), rough=0.5); M["keramik"] = P("Keramik weiss", srgb(240, 241, 239), rough=0.18, coat=0.6); M["spiegel"] = P("Spiegel", (0.86, 0.88, 0.89), rough=0.03, metal=1.0); M["bodenzeichen"] = P("Bodenzeichen", srgb(226, 228, 224), rough=0.6); M["boden_feld"] = P("Bodenfeld dunkel", srgb(48, 51, 58), rough=0.55)
    # Führerstand
    M["pult"] = P("Fuehrerpult blau", srgb(66, 70, 126), rough=0.48, coat=0.12, coat_rough=0.4); M["pult_hell"] = P("Fuehrerpult grau", srgb(84, 88, 98), rough=0.5); M["pult_dunkel"] = P("Fuehrerpult Felder", srgb(34, 38, 74), rough=0.5); M["gelb_hell"] = P("Taster hellgelb", srgb(222, 226, 150), rough=0.4); M["tf_wand"] = P("Fuehrerstand Wand", srgb(216, 216, 211), rough=0.5); M["tf_schrank"] = P("Fuehrerstand Schrank", srgb(190, 190, 183), rough=0.45)


if __name__ == "__main__":
    import sys, os
    import masse442 as MA
    z = sys.argv[1]; os.makedirs(z, exist_ok=True)
    for n, b in dict(stoff2=stoff(), kinder=stoff_kinder(), leder=leder((36, 38, 46)), gitter=gitter(), ablage=ablageplatte(), netz=rautennetz(), noppen=noppen(), loch=lochreihe()).items(): Image.fromarray(b).save(f"{z}/{n}.png")
    A, m = baue_innenatlas(); A.img.save(z + "/innenatlas.png"); print(A.img.size, len(m)); t, a, b = fahrgastinfo(MA.ZIELE); t.save(z + "/tft.png"); print(t.size, a, b)
