"""Bilder für den Innenraum des Talent 2: Sitzbezüge, Bodenbelag, Zeichen, Aushänge, Fahrgastbildschirme.
Zeichen und Lochbleche kommen vom Desiro HC (innenbilder); Aushänge und Bildschirminhalte sind eigene Zeichnungen."""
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
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, font

STOFF_B, STOFF_H = IB.STOFF_B, IB.STOFF_H          # Kachel des Sitznetzes: volle Sitzbreite x 108 mm


# ======================================================================= Kacheln
def stoff(n=9, px=16, seed=4):
    """Blauer Sitzstoff mit Raster kleiner hellerer Quadrate (12 mm Teilung)."""
    t = STOFF_H / n; w, h = int(round(STOFF_B / t * px)), n * px; r = np.random.default_rng(seed); X = (np.arange(w) + .5) / px; Y = (np.arange(h) + .5) / px; m = lambda q: np.clip((.24 - np.abs(q % 1 - .5)) * 9 + .5, 0, 1); A = m(Y)[:, None] * m(X)[None]
    k = r.uniform(.70, 1.10, (n, int(w / px) + 2)); H = k[Y.astype(int)[:, None], X.astype(int)[None]]; g, q = np.array([30, 41, 96.0]), np.array([92, 122, 186.0]); B = g + (q * H[..., None] - g) * A[..., None]; f = 1 + .05 * ((np.add.outer(np.arange(h), np.arange(w)) % 2) * 2 - 1)
    x = np.abs((np.arange(w) + .5) / w - .5) * STOFF_B; naht = np.exp(-((x - .168) / .0016) ** 2)[None, :, None]; return np.clip(B * f[..., None] * (1 - .45 * naht) + r.normal(0, 3.0, (h, w, 1)), 0, 255).astype(np.uint8)


def leder(farbe, w=512, h=128, seed=8, nahtlage=.150):
    """Glattes Leder mit feiner Narbung und zwei Längsnähten."""
    r = np.random.default_rng(seed); A = r.normal(0, 1, (h, w))
    for ax in (0, 1): A = (A + np.roll(A, 1, ax) + np.roll(A, -1, ax)) / 1.9
    x = np.abs((np.arange(w) + .5) / w - .5) * STOFF_B; naht = np.exp(-((x - nahtlage) / .0018) ** 2)[None, :, None]; return np.clip(np.array(farbe, float) * (1 + .035 * A[..., None]) * (1 - .45 * naht), 0, 255).astype(np.uint8)


# ======================================================================= Aushänge
_NETZ = {"Nürnberg Hbf": (.165, .500, "r"), "Fürth (Bay) Hbf": (.165, .460, "r"), "Erlangen": (.165, .420, "r"), "Forchheim": (.165, .380, "r"), "Bamberg": (.165, .330, "r"), "Haßfurt": (.120, .305, "u"), "Schweinfurt": (.082, .285, "o"), "Würzburg Hbf": (.050, .340, "u"),
         "Lichtenfels": (.215, .265, "r"), "Coburg": (.185, .205, "l"), "Sonneberg (Thür)": (.225, .150, "l"), "Kronach": (.270, .230, "r"), "Ludwigsstadt": (.298, .188, "r"), "Saalfeld (Saale)": (.288, .140, "r"), "Jena Saalbf": (.312, .100, "l")}
_STAMM = ["Nürnberg Hbf", "Fürth (Bay) Hbf", "Erlangen", "Forchheim", "Bamberg"]
_LINIEN = [((226, 0, 26), _STAMM + ["Lichtenfels", "Coburg", "Sonneberg (Thür)"]), ((0, 116, 176), _STAMM + ["Lichtenfels", "Kronach", "Ludwigsstadt", "Saalfeld (Saale)", "Jena Saalbf"]), ((240, 142, 0), _STAMM + ["Haßfurt", "Schweinfurt", "Würzburg Hbf"])]


def netzplan():
    """Schematischer Plan der Linien im Netz des Franken-Thüringen-Express bis 2023 (eigene Zeichnung)."""
    B = Blatt(0.42, 0.594, 1000, (246, 247, 246)); S = (28, 30, 34); B.rechteck(0, 0, 0.42, 0.058, (226, 0, 26)); B.text(0.020, 0.039, "Franken-Thüringen-Express", 0.0185, WEISS, SANS)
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


def baue_innenatlas():
    """Alle Zeichen und Aushänge innen. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(ausgang_l=IB.notausgang(True), ausgang_r=IB.notausgang(False), loescher_l=IB.loescher(True), loescher_r=IB.loescher(False), eins=IB.ziffer("1"), zwei=IB.ziffer("2"), glasband=IB.glasband(), rolli_boden=BHC.rollstuhl(), rolli=_rolli(), wc=IB.wc(), wc_rolli=IB.wc(True), gepaeck=IB.gepaeck(), vorrang=IB.vorrang(), sprechstelle=IB.sprechstelle(), notbremse=IB.notbremse(), notausstieg=B6.notausstieg(), hammer=B6.hammer(),
             nicht_oeffnen=IB.notfenster(), nichtraucher=B6.nichtraucher_glas(0.075), mehrzweck=B6.mehrzweck_innen(), netzplan=netzplan(), plakat=plakat(), text_notbremse=_anweisung(("NOTBREMSE", "Griff nur bei Gefahr", "ziehen. Missbrauch", "wird bestraft.", "EMERGENCY BRAKE", "Pull handle only in", "case of emergency.")), text_nottuer=_anweisung(("NOTÖFFNUNG", "Nur bei Gefahr und", "Stillstand: Klappe", "öffnen, Hebel ziehen,", "Tür von Hand öffnen.", "EMERGENCY EXIT", "Pull lever, push door.")))
    A = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    B6._beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Fahrgastbildschirme
TFT = (640, 360)


def fahrgastinfo(ziele, spalten=4):
    """Bildschirmseiten je Ziel als Raster: dunkelblauer Kopf mit Zuggattung, Ziel und Uhrzeit, darunter die nächsten Halte."""
    w, h = TFT; I = BS.INTER; f = lambda n, g: font(I + n + ".otf", g); zeilen = (len(ziele) + spalten - 1) // spalten; A = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9)); BL, HE, W, R, T, G, Z = (12, 46, 108), (244, 246, 248), (255, 255, 255), (226, 0, 26), (24, 32, 46), (92, 104, 120), (222, 230, 240)
    for k, (linie, ziel, ueber, halte) in enumerate(ziele):
        im = Image.new("RGB", (w, h), HE); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, 92), fill=BL); d.rectangle((0, 92, w, 96), fill=R); x = 20
        if linie: b = d.textlength(linie, font=f("Bold", 34)); d.rectangle((x, 24, x + b + 24, 70), fill=R); d.text((x + 12 + b / 2, 47), linie, font=f("Bold", 34), fill=W, anchor="mm"); x += b + 40
        d.text((w - 18, 20), "14:32", font=f("Bold", 34), fill=W, anchor="ra"); kopf = ziel or "Willkommen"; d.text((x, 33 if ueber else 47), kopf, font=BS._passend(d, kopf, I + "Bold.otf", 36, w - x - 130), fill=W, anchor="lm")
        if ueber: d.text((x, 70), "über " + ueber.replace(" - ", ", "), font=f("Medium", 20), fill=(196, 210, 232), anchor="lm")
        if halte:
            folge = halte if len(halte) <= 5 else halte[:4] + [halte[-1]]; z0 = 14 * 60 + 36; zeit = lambda m: f"{(z0 + m) // 60 % 24}:{(z0 + m) % 60:02d}"; d.text((20, 106), "Nächster Halt", font=f("Medium", 17), fill=G); d.text((w - 20, 106), "Ankunft", font=f("Medium", 17), fill=G, anchor="ra")
            for i, (nm, m) in enumerate(folge):
                y = 152 + i * 44; e = i == 0
                if e: d.rectangle((0, y - 22, w, y + 22), fill=BL)
                elif i % 2 == 0: d.rectangle((0, y - 22, w, y + 22), fill=Z)
                if i == len(folge) - 1 and len(halte) > 5: d.line((20, y - 22, w - 20, y - 22), fill=G, width=2)
                d.text((20, y), nm, font=BS._passend(d, nm, I + ("Bold" if e else "Medium") + ".otf", 29 if e else 25, w - 150), fill=W if e else T, anchor="lm"); d.text((w - 20, y), zeit(m), font=f("Bold" if e else "Medium", 28 if e else 24), fill=W if e else T, anchor="rm")
        else: d.text((w / 2, 196), "Willkommen im", font=f("Medium", 28), fill=G, anchor="mm"); d.text((w / 2, 242), "Franken-Thüringen-Express", font=f("Bold", 36), fill=T, anchor="mm")
        A.paste(im, ((k % spalten) * w, (k // spalten) * h))
    return A, spalten, zeilen


# ======================================================================= Materialien
def materialien(M, P):
    """Innenstoffe des Talent 2. P = Materialfunktion (principled ohne Altlasten)."""
    from material import srgb
    B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k); boden = IB.boden
    M["stoff2"] = B("Sitzstoff 2. Klasse", stoff(), rough=0.92); M["stoff1"] = B("Sitzleder 1. Klasse", leder((50, 52, 58)), rough=0.48); M["kopf_leder"] = P("Kopfteil Kunstleder blau", srgb(38, 50, 104), rough=0.45); M["kopf_erste"] = P("Kopfteil 1. Klasse", srgb(54, 56, 62), rough=0.46)
    M["boden"] = B("Bodenbelag", boden((84, 92, 106), (150, 160, 174), (52, 58, 68)), rough=0.45); M["boden_dunkel"] = B("Bodenbelag dunkel", boden((46, 50, 57), (150, 154, 160), (24, 26, 30), 1200, 256, 8), rough=0.55); M["holz_tisch"] = P("Tisch hellgrau", srgb(196, 200, 202), rough=0.38, coat=0.3); M["holz_kante"] = P("Tischkante", srgb(92, 97, 102), rough=0.45)
    M["lochblech"] = B("Decke Lochblech", IB.lochblech(), rough=0.6); M["luftschlitz"] = B("Luftauslass", IB.schlitze(), rough=0.55); M["innen_oben"] = P("Decke Oberdeck", srgb(217, 219, 220), rough=0.45); M["innen_kante"] = P("Stufenkante", srgb(232, 214, 120), rough=0.45); M["innen_wand"] = P("Innenwand", srgb(219, 221, 219), rough=0.48); M["innen_decke"] = P("Decke", srgb(233, 234, 232), rough=0.55); M["innen_unten"] = P("Innenwand unten", srgb(160, 165, 169), rough=0.5)
    M["innen_fuge"] = P("Innenfuge", srgb(150, 152, 150), rough=0.6); M["sitz_ruecken"] = P("Sitzrueckenschale", srgb(118, 123, 128), rough=0.55); M["monitor"] = P("Monitorrahmen", srgb(14, 15, 17), rough=0.32, coat=0.4); M["monitor_weiss"] = P("Monitorhaube", srgb(206, 209, 209), rough=0.4); M["innen_schwarz"] = P("Innen schwarz", srgb(20, 21, 23), rough=0.5); M["keramik"] = P("Keramik weiss", srgb(240, 241, 239), rough=0.18, coat=0.6); M["spiegel"] = P("Spiegel", (0.86, 0.88, 0.89), rough=0.03, metal=1.0); M["bodenzeichen"] = P("Bodenzeichen", srgb(216, 218, 214), rough=0.6)
    M["saeule"] = P("Tuersaeule grau", srgb(150, 153, 157), rough=0.42, coat=0.2); M["stange"] = P("Haltestange", srgb(186, 189, 191), rough=0.26, metal=0.95); M["sitz_griff"] = P("Sitzgriff", srgb(66, 70, 76), rough=0.45); M["abfall"] = P("Abfallbehaelter", srgb(126, 131, 136), rough=0.45, coat=0.2)
    M["pult"] = P("Fuehrerpult blau", srgb(48, 50, 84), rough=0.5, coat=0.12, coat_rough=0.4); M["pult_hell"] = P("Fuehrerpult grau", srgb(84, 88, 98), rough=0.5); M["tf_wand"] = P("Fuehrerstand Wand", srgb(203, 200, 188), rough=0.5); M["tf_schrank"] = P("Fuehrerstand Schrank", srgb(186, 186, 178), rough=0.45)


if __name__ == "__main__":
    import sys, os
    import masse442 as MA
    z = sys.argv[1]; os.makedirs(z, exist_ok=True); Image.fromarray(stoff()).save(z + "/stoff2.png"); Image.fromarray(leder((50, 52, 58))).save(z + "/leder.png"); A, m = baue_innenatlas(); A.img.save(z + "/innenatlas.png"); print(A.img.size, len(m)); t, a, b = fahrgastinfo(MA.ZIELE); t.save(z + "/tft.png"); print(t.size, a, b)
