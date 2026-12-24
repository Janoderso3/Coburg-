"""Bilder und Innenstoffe des VT 650 der agilis: Vogelstoff der Sitze, Bodenbelag, Lochblech, Leuchtenglas, Zeichen, Aushänge,
Fahrgastbildschirme und LED-Laufschrift. Muster und Farben sind nach den Innenfotos des Umbaus bei OWS Weiden gezeichnet; kein Foto ist
als Textur verwendet. Netzplan, Plakate, Aushänge und Bildschirminhalte sind eigene Zeichnungen."""
import math
import numpy as np
from PIL import Image, ImageDraw

import flaechen650          # setzt die Suchpfade
import bau
import masse650 as MA
import innenbilder as IB
import beschriftung as BS
import beschriftung612 as B6
import beschriftunghc as BHC
import beschriftung650 as BE
import ledschrift650 as LS
from beschriftung612 import Blatt, DIN, DIN_FETT, WEISS, font

STOFF_K = 0.900                                       # Kantenlänge der Stoffkachel
IB.STOFF_B, IB.STOFF_H = STOFF_K, STOFF_K
FIRA, FIRA_M = BE.FIRA, BE.FIRA_M
GG, GR = (212, 224, 58), (72, 86, 102)                # Gelbgrün und Grau der agilis für Drucksachen
HG = (247, 247, 242)


# ======================================================================= Vogelstoff
def _umrisse(): return [np.array(r, float) for r in BE.ZEICHEN["vogel"]]


def _vogelmaske(b, px, winkel=0.0, spiegel=False, nur=None, ss=4):
    """Graustufenmaske des Vogels, Breite b (m), px Bildpunkte je Meter; nur = Auswahl der Umrisse."""
    k = b / 72.12 * px * ss; c, s = math.cos(math.radians(winkel)), math.sin(math.radians(winkel)); Q = [((r - [36, -63.4]) * [(-1 if spiegel else 1), 1] @ np.array([[c, s], [-s, c]])) * k for r in _umrisse()]
    g = np.abs(np.vstack(Q)).max() + 2 * ss; n = int(math.ceil(2 * g / ss)) * ss; m = np.zeros((n, n), bool)
    for q in (Q if nur is None else [Q[i] for i in nur]): im = Image.new("1", (n, n), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in q + n / 2], fill=1); m ^= np.asarray(im)
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((n // ss, n // ss), Image.LANCZOS)).astype(float) / 255


def stoff(n=1024, seed=21):
    """Sitzstoff: hellgrauer Rips, mittelgraue und große gelbgrüne Vögel, gesprenkelte Flecken, kleine dunkle Vögel, schwarze Strichlinien."""
    r = np.random.default_rng(seed); px = n / STOFF_K; A = np.ones((n, n, 3)) * np.array((181, 184, 183), float)

    def auf(m, x, y, farbe, a=1.0):          # Maske um (x, y) in Metern einblenden, an den Kanten umlaufend
        h, w = m.shape; i = (np.arange(h) + int(y * px) - h // 2) % n; j = (np.arange(w) + int(x * px) - w // 2) % n; s = np.ix_(i, j); q = (m * a)[..., None]; A[s] = A[s] * (1 - q) + np.array(farbe, float) * q

    def streu(k, abstand, versuche=60):          # Punkte mit Mindestabstand auf der umlaufenden Kachel
        P = []
        for _ in range(k):
            for _ in range(versuche):
                p = r.uniform(0, STOFF_K, 2)
                if all(np.hypot(*((p - q + STOFF_K / 2) % STOFF_K - STOFF_K / 2)) > abstand for q in P): P.append(p); break
        return P

    faden = lambda m: m * (.90 + .10 * (np.arange(m.shape[0]) % 2))[:, None]
    for x, y in streu(17, .150):          # mittelgraue Vögel, teils verwischt
        m = _vogelmaske(r.uniform(.070, .105), px, r.uniform(-40, 40), r.random() < .5); auf(m * (.62 + .38 * (r.random(m.shape) > .10)), x, y, (138, 150, 154), .72)
    for x, y in streu(5, .330):          # große gelbgrüne Vögel mit grauen Zeilen, Flügel als Raster
        w, sp, b = float(r.uniform(-22, 18)), r.random() < .45, float(r.uniform(.225, .270)); m = _vogelmaske(b, px, w, sp); h = m.shape[0]; z = np.ones(h)
        for i in range(2, h - 3, 9):
            if r.random() < .82: z[i:i + 1 + int(r.random() < .4)] = r.uniform(.25, .65)
        L = z[:, None] * np.ones(m.shape); br = r.random((h // 9 + 1, m.shape[1] // 24 + 1)) < .28; L = np.where(np.kron(br, np.ones((9, 24)))[:h, :m.shape[1]] > 0, 1.0, L); auf(m * L, x, y, (217, 221, 122), .93)
        f = _vogelmaske(b, px, w, sp, nur=(2,)); g = ((np.arange(h) % 5 < 2)[:, None] | (np.arange(m.shape[1]) % 5 < 2)[None]); auf(f * g, x, y, (150, 158, 150), .45)
    for x, y in streu(17, .130):          # gesprenkelte gelbgrüne Flecken: unregelmäßige Drei- und Vierecke
        k = int(r.integers(3, 5)); g = r.uniform(.030, .062); w0 = r.uniform(0, 6.28); Q = [(g * r.uniform(.7, 1.1) * math.cos(w0 + 6.283 * i / k), g * r.uniform(.7, 1.1) * math.sin(w0 + 6.283 * i / k)) for i in range(k)]; h = int(.14 * px); im = Image.new("L", (h, h), 0); ImageDraw.Draw(im).polygon([(a * px + h / 2, b * px + h / 2) for a, b in Q], fill=255); m = np.asarray(im) / 255.0; auf(m * (r.random((h, h)) < .66), x, y, (217, 222, 118), .95)
    for _ in range(150):          # schwarze, ausgefranste Strichlinien
        x, y, l = r.uniform(0, STOFF_K), r.uniform(0, STOFF_K), r.uniform(.030, .125); w = int(l * px); d = 1 + int(r.random() < .55); m = np.zeros((d + 2, w)); t = np.repeat(r.random(w // 3 + 1) < r.choice([.55, .78, .93]), 3)[:w]; m[1:1 + d] = t; m[0] = t & (r.random(w) < .16); m[-1] = t & (r.random(w) < .16); auf(m, x, y, (50, 50, 56), r.uniform(.70, .95))
    voegel = [(_vogelmaske(b, px, w, s), s) for b in (.034, .038) for w in (-30, -12, 6, 24) for s in (False, True)]
    for x, y in streu(104, .052): auf(voegel[int(r.integers(len(voegel)))][0], x, y, (56, 57, 62), .94)
    rips = 1 + .026 * np.where(np.arange(n) % 3 == 0, -1.0, .5) + r.normal(0, .010, n); A *= rips[None, :, None]; A += r.normal(0, 3.0, (n, n, 1)); return np.clip(A, 0, 255).astype(np.uint8)


# ======================================================================= Kacheln
def lochdecke(nx=128, ny=128, kx=8, ky=8):
    """Weiße Lochdecke neben den Leuchten: versetzte Langlöcher, 11 x 11 mm Teilung (Foto OWS)."""
    x = (np.arange(nx) + .5) / nx * kx; y = (np.arange(ny) + .5) / ny * ky; Y, X = np.meshgrid(y, x, indexing="ij"); z = np.floor(Y); u = np.abs((X + .5 * (z % 2)) % 1 - .5); v = np.abs(Y % 1 - .5); d = np.hypot(np.maximum(u - .12, 0), v); m = np.clip((.19 - d) * nx / kx + .5, 0, 1)[..., None]; return (np.array((230, 229, 224)) * (1 - m) + np.array((118, 114, 110)) * m).astype(np.uint8)


def feinloch(n=64, k=6):
    """Deckenklappen: feine Lochung im beigen Blech."""
    a = (np.arange(n) + .5) / n * k % 1 - .5; m = np.clip((.17 - np.hypot(a[:, None], a[None])) * n / k + .5, 0, 1)[..., None]; return (np.array((222, 216, 202)) * (1 - m) + np.array((150, 142, 128)) * m).astype(np.uint8)


def leuchtenglas(nx=32, ny=128):
    """Prismenscheibe der Lichtbänder: feine Querrillen, zum Rand etwas dunkler; dient als Leuchtbild."""
    y = np.abs((np.arange(ny) + .5) / ny - .5) * 2; rand = 1 - .20 * np.clip((y - .72) / .28, 0, 1) ** 1.6; x = (np.arange(nx) + .5) / nx * 4 % 1; A = 250 * rand[:, None] * (1 - .035 * (x < .28))[None]; return np.clip(np.stack([A, A * .995, A * .975], -1), 0, 255).astype(np.uint8)


def gitterrost(n=96):
    """Fußabstreifer im Türraum: Aluminiumstege mit dunklen Bürstenstreifen."""
    x = (np.arange(n) + .5) / n * 4 % 1; r = np.random.default_rng(9); a = np.where((x < .32)[None, :, None], np.array((150, 152, 152)), np.array((62, 63, 64))) + r.normal(0, 7, (n, n, 1)); return np.clip(a, 0, 255).astype(np.uint8)


def matt(n=256, seed=6, farbe=(236, 240, 238)):
    """Weiße Milchglasfolie der Windfänge mit feinen Querlinien."""
    r = np.random.default_rng(seed); A = np.ones((n, n, 3)) * np.array(farbe, float) + r.normal(0, 1.5, (n, n, 1)); return np.clip(A, 0, 255).astype(np.uint8)


# ======================================================================= Aushänge
_NETZ = {"Bamberg": (.052, .322, "l0"), "Breitengüßbach": (.062, .284, "l0"), "Ebern": (.030, .232, "o"), "Lichtenfels": (.118, .218, "r2"), "Coburg": (.094, .152, "l0"), "Bad Rodach": (.052, .104, "o"), "Hochstadt-Marktzeuln": (.150, .206, "o"), "Kulmbach": (.208, .232, "u"), "Neuenmarkt-Wirsberg": (.242, .218, "r2"), "Münchberg": (.292, .170, "l"), "Helmbrechts": (.262, .138, "l"), "Bayreuth Hbf": (.240, .308, "l"),
         "Weidenberg": (.286, .326, "r"), "Kirchenlaibach": (.292, .360, "r"), "Weiden (Oberpf)": (.330, .452, "u"), "Marktredwitz": (.352, .300, "r2"), "Selb-Plößberg": (.376, .222, "r3"), "Selb Stadt": (.392, .246, "r2"), "Rehau": (.362, .180, "r"), "Oberkotzau": (.336, .140, "r"), "Hof Hbf": (.330, .104, "r"), "Naila": (.290, .092, "l"), "Bad Steben": (.276, .066, "l"), "Forchheim (Oberfr)": (.062, .420, "u"), "Ebermannstadt": (.128, .402, "r")}
_LINIEN = [("RB18", (0, 128, 150), ["Coburg", "Bad Rodach"]), ("RB24", (0, 108, 178), ["Bamberg", "Breitengüßbach", "Lichtenfels", "Hochstadt-Marktzeuln", "Kulmbach", "Neuenmarkt-Wirsberg", "Bayreuth Hbf"]), ("RB24", (0, 108, 178), ["Coburg", "Lichtenfels"]), ("RB22", (150, 86, 150), ["Bamberg", "Forchheim (Oberfr)", "Ebermannstadt"]), ("RB26", (232, 128, 24), ["Breitengüßbach", "Ebern"]),
           ("RB34", (196, 40, 60), ["Bayreuth Hbf", "Weidenberg"]), ("RB34", (196, 40, 60), ["Bayreuth Hbf", "Kirchenlaibach", "Weiden (Oberpf)"]), ("RB39", (100, 160, 40), ["Kirchenlaibach", "Marktredwitz", "Selb-Plößberg", "Rehau", "Oberkotzau", "Hof Hbf"]), ("RB96", (240, 180, 20), ["Selb-Plößberg", "Selb Stadt"]), ("RB97", (90, 74, 150), ["Hof Hbf", "Naila", "Bad Steben"]), ("RB98", (150, 110, 70), ["Oberkotzau", "Münchberg", "Helmbrechts"]), ("RB99", (60, 150, 130), ["Neuenmarkt-Wirsberg", "Münchberg"])]


def _kopf(B, titel, h=.052):
    B.rechteck(0, 0, B.w, h, GG); B.text(.016, h * .68, titel, h * .30, GR, FIRA_M); w = BE.wort(h * 1.30, GR, 1400); B.bild(w.fertig(), B.w - w.w - .040, (h - w.h) / 2, w.w, w.h); v = BE.vogel(h * .46, GR, 1400); B.bild(v.fertig(), B.w - .034, (h - v.h) / 2, v.w, v.h)


def netzplan():
    """Schematischer Plan der agilis-Linien im Netz Nord (eigene Zeichnung)."""
    B = Blatt(.440, .520, 850, HG); S = (40, 46, 54); _kopf(B, "Unsere Linien in Oberfranken")
    for n, f, h in _LINIEN: B.linie([_NETZ[q][:2] for q in h], f, .0044)
    for n, (x, y, k) in _NETZ.items():
        B.kreis(x, y, .0052, WEISS, S, .0016); d = {"l": (-.009, .0030, "r"), "l0": (.009, .0030, "l"), "r": (.009, .0030, "l"), "r2": (.009, .0052, "l"), "r3": (.009, .0010, "l"), "o": (0, -.0090, "m"), "u": (0, .0150, "m")}[k]; B.text(min(max(x + d[0], .004), .436), y + d[1], n.replace(" (Oberfr)", "").replace(" (Oberpf)", ""), .0052, S, FIRA_M, anker=d[2])
    U = [("RB18", "Coburg – Bad Rodach"), ("RB22", "Bamberg – Ebermannstadt"), ("RB24", "Bamberg/Coburg – Bayreuth"), ("RB26", "Bamberg – Ebern"), ("RB34", "Bayreuth – Weiden"), ("RB39", "Bayreuth – Marktredwitz – Hof"), ("RB96", "Hof – Selb"), ("RB97", "Hof – Bad Steben"), ("RB98", "Hof – Helmbrechts"), ("RB99", "Hof – Bayreuth")]; F = {n: f for n, f, _ in _LINIEN}
    for i, (n, t) in enumerate(U): x, y = .016 + (i % 2) * .150, .444 + (i // 2) * .0135; B.rechteck(x, y, x + .024, y + .0100, F[n], r=.002); B.text(x + .012, y + .0074, n, .0048, WEISS, FIRA_M, anker="m"); B.text(x + .028, y + .0076, t, .0050, S, FIRA)
    B.text(.016, .514, "Schematische Darstellung, nicht alle Halte. Eigene Zeichnung.", .0042, (120, 126, 130), FIRA); return B


def _wagen(B, x, y, k, d=1):
    """Kleiner gezeichneter Regio-Shuttle, Länge k."""
    p = lambda u, v: (x + k * (u if d > 0 else 1 - u), y - k * v); L, S, G, D = (240, 241, 238), GR, GG, (42, 46, 52); B.flaeche([p(.012, .030), p(.020, .150), p(.060, .160), p(.940, .160), p(.980, .150), p(.988, .030)], L); B.flaeche([p(.012, .030), p(.013, .046), p(.987, .046), p(.988, .030)], G); B.rechteck(*sorted_((p(.05, .030), p(.95, .018))), S)
    for a, b, u, v in ((.076, .222, .062, .110), (.330, .670, .055, .104), (.778, .924, .062, .110)): B.rechteck(*sorted_((p(a, v), p(b, u))), D)
    for a in (.240, .700): B.rechteck(*sorted_((p(a, .118), p(a + .060, .024))), G); B.rechteck(*sorted_((p(a + .008, .102), p(a + .026, .050))), D); B.rechteck(*sorted_((p(a + .034, .102), p(a + .052, .050))), D)
    B.flaeche([p(.944, .080), p(.984, .076), p(.978, .142), p(.950, .142)], D); B.flaeche([p(.056, .080), p(.016, .076), p(.022, .142), p(.050, .142)], D)
    for a in (.130, .200, .800, .870): B.kreis(*p(a, .014), k * .0150, D)


def sorted_(p): (a, b), (c, d) = p; return min(a, c), min(b, d), max(a, c), max(b, d)


def plakat_a():
    """Plakat „Einsteigen in Coburg“ mit gezeichnetem Triebwagen und Vögeln."""
    B = Blatt(.320, .440, 900, GG); _t = lambda x, y, s, h, f=GR, d=FIRA_M: B.text(x, y, s, h, f, d); _t(.024, .070, "Einsteigen.", .030); _t(.024, .112, "Durchatmen.", .030); _t(.024, .154, "Ankommen.", .030); B.rechteck(0, .200, .320, .440, HG)
    B.flaeche([(0, .345), (.06, .300), (.13, .322), (.21, .276), (.32, .318), (.32, .372), (0, .372)], (176, 196, 120)); B.flaeche([(0, .360), (.10, .334), (.20, .350), (.32, .330), (.32, .380), (0, .380)], (142, 170, 92)); B.rechteck(0, .378, .320, .383, (120, 112, 100)); _wagen(B, .040, .378, .240)
    for x, y, b in ((.228, .236, .022), (.196, .224, .015), (.262, .252, .014)): v = BE.vogel(b, GR, 1600); B.bild(v.fertig(), x, y, v.w, v.h)
    _t(.024, .404, "Mit uns durch Oberfranken", .0100); _t(.024, .424, "Fahrplan und Tickets: www.agilis.de", .0074, GR, FIRA); w = BE.wort(.056, GR, 1500); B.bild(w.fertig(), .242, .402, w.w, w.h); return B


def plakat_b():
    """Plakat zum Fahrradfahren: gezeichnetes Rad auf einer Landkarte."""
    B = Blatt(.320, .440, 900, HG); _kopf(B, "Mit dem Rad im Zug", .046); B.flaeche([(0, .046), (.320, .046), (.320, .250), (0, .300)], (206, 220, 196)); B.linie([(0, .110), (.08, .140), (.15, .120), (.24, .170), (.32, .150)], (150, 190, 210), .010); B.linie([(0, .230), (.09, .205), (.18, .235), (.32, .200)], (236, 200, 120), .006); G = GR; s = .0056
    for x in (.100, .222): B.kreis(x, .232, .044, None, G, s); B.kreis(x, .232, .005, G)
    B.linie([(.100, .232), (.130, .164), (.194, .164), (.222, .232)], G, s); B.linie([(.130, .164), (.158, .232), (.194, .164)], G, s); B.linie([(.100, .232), (.158, .232)], G, s); B.linie([(.130, .164), (.124, .148)], G, s); B.linie([(.110, .146), (.140, .146)], G, s * 1.5); B.linie([(.194, .164), (.188, .136), (.208, .130)], G, s)
    for i, t in enumerate(("Räder gehören in den Mehrzweckbereich", "gegenüber dem WC. Dort bitte mit dem", "Gurt sichern. Rollstühle und Kinder-", "wagen haben Vorrang.")): B.text(.024, .334 + .0185 * i, t, .0092, G, FIRA)
    B.text(.024, .424, "www.agilis.de", .0084, G, FIRA_M); return B


def aushang(titel, zeilen, w=.210, h=.297):
    """Aushang im Hochformat: gelbgrüner Kopf, Text in Absätzen (eigene Kurzfassung, kein Abdruck)."""
    B = Blatt(w, h, 1000, HG); _kopf(B, titel, .034); y = .052
    for z in zeilen:
        if z.startswith("#"): B.text(.012, y + .004, z[1:], .0052, GR, FIRA_M); y += .0125
        elif z: B.text(.012, y, z, .0040, (64, 70, 78), FIRA); y += .0086
        else: y += .0060
    return B


_REGELN = ("#Gut unterwegs", "Bitte lösen Sie Ihre Fahrkarte vor der Fahrt", "oder im Zug beim Personal.", "", "#Mehrzweckbereich", "Rollstühle und Kinderwagen haben Vorrang.", "Fahrräder bitte mit dem Gurt sichern.", "", "#Türen", "Taster drücken, sobald er leuchtet.", "Die Trittstufe fährt selbsttätig aus.", "", "#Im Notfall", "Notbremse nur bei Gefahr ziehen.", "Feuerlöscher hängen an den Türräumen.", "Anweisungen des Personals befolgen.", "", "#Kontakt", "Telefon und Fundsachen: www.agilis.de")
_FAHRPLAN = ("#RB 24  Lichtenfels – Coburg", "Lichtenfels            stündlich", "Ebersdorf (b Coburg)      + 8 min", "Grub am Forst           + 11 min", "Niederfüllbach          + 14 min", "Coburg                  + 20 min", "", "#RB 18  Coburg – Bad Rodach", "Coburg                 stündlich", "Coburg-Neuses           + 4 min", "Meeder                  + 14 min", "Großwalbur              + 19 min", "Bad Rodach              + 25 min", "", "Beispiel zur Ansicht, kein gültiger Fahrplan.")


# ======================================================================= Zeichen
BLAU_I = (30, 60, 140)


def _weg(teile, g=.070):
    """Wegweiser: gelbgrünes Schild mit grauen Zeichen."""
    B = Blatt(g * len(teile) + .012, g + .012, 1100, GG)
    for i, t in enumerate(teile):
        x = .006 + i * g; p = lambda u, v: (x + g * u, .006 + g * v)
        if t == "links": B.flaeche([p(.12, .50), p(.48, .16), p(.48, .38), p(.88, .38), p(.88, .62), p(.48, .62), p(.48, .84)], GR)
        elif t == "rechts": B.flaeche([p(.88, .50), p(.52, .16), p(.52, .38), p(.12, .38), p(.12, .62), p(.52, .62), p(.52, .84)], GR)
        elif t == "WC": B.text(*p(.5, .66), "WC", g * .34, GR, FIRA_M, anker="m")
        elif t == "rad": BE._rad_klein(B, *p(.05, .02), g * .9, GR)
        elif t == "rolli": BE._rolli(B, *p(.06, .02), g * .9, GR)
        elif t == "pram": BE._pram(B, *p(.06, .04), g * .9, GR)
    return B


def _quadrat(fn, g=.110, grund=BLAU_I, farbe=WEISS, unten=None):
    """Blaues Zeichen mit weißem Piktogramm; unten = Textzeile."""
    B, p = IB._t(g, g, grund); k = .82 if unten else .92; fn(B, g * (1 - k) / 2, g * (.02 if unten else (1 - k) / 2), g * k, farbe)
    if unten: B.text(g / 2, g * .945, unten, g * .080, farbe, DIN_FETT, anker="m")
    return B


def _lplus():
    """Graues Quadrat mit weißem L und kleinem Plus am Fensterpfosten (Foto OWS)."""
    B = Blatt(.060, .060, 1300, (134, 136, 136)); W = (244, 245, 243); B.linie([(.0165, .012), (.0165, .046), (.040, .046)], W, .0052); B.linie([(.0405, .0105), (.0405, .0245)], W, .0034); B.linie([(.0335, .0175), (.0475, .0175)], W, .0034); return B


def _hammer():
    B, p = IB._t(.100, .100, (196, 30, 34)); W = WEISS; B.flaeche([p(.16, .30), p(.44, .14), p(.56, .34), p(.28, .50)], W); B.linie([p(.42, .36), p(.80, .88)], W, .0088); B.linie([p(.14, .62), p(.30, .70), p(.18, .84)], W, .0030); return B


def _notsitz():
    """Kleiner Hinweis an den Klappsitzen im Mehrzweckbereich."""
    B, p = IB._t(.120, .060, (238, 240, 236)); BE._rolli(B, .004, .004, .052, GR); BE._rad_klein(B, .062, .004, .052, GR); return B


def _tuerhinweis():
    B, p = IB._t(.090, .150, (240, 241, 238)); S = GR; B.kreis(.045, .036, .0190, None, (30, 140, 70), .0050); B.linie([(.034, .036), (.026, .036)], (30, 140, 70), .003); B.linie([(.056, .036), (.064, .036)], (30, 140, 70), .003)
    for i, t in enumerate(("Tür öffnen:", "grün leuchtenden", "Taster drücken.", "", "Press button", "to open door.")): B.text(.045, .074 + .0118 * i, t, .0058, S, FIRA_M if i in (0,) else FIRA, anker="m")
    return B


def _wctuer():
    """Zeichen an der Tür des WC (Tür öffnet selbsttätig mit grünem Taster)."""
    B = Blatt(.110, .190, 1200, (240, 241, 238)); BE._rolli(B, .012, .004, .086, GR); B.text(.055, .138, "WC", .034, GR, FIRA_M, anker="m"); B.text(.055, .162, "Taster drücken,", .0075, GR, FIRA, anker="m"); B.text(.055, .174, "Tür öffnet selbsttätig", .0075, GR, FIRA, anker="m"); return B


def _wcinnen():
    B = Blatt(.120, .160, 1200, (240, 241, 238))
    for i, t in enumerate(("Tür schließen:", "grünen Taster drücken,", "dann Riegel drehen.", "", "Kein Trinkwasser", "No drinking water", "", "Bitte nur Papier", "in das WC werfen.")): B.text(.010, .024 + .0145 * i, t, .0072, GR, FIRA_M if i in (0, 4) else FIRA)
    return B


def _leistung():
    """Schild am Schaltschrank."""
    B, p = IB._t(.080, .070, (244, 200, 28)); S = (24, 24, 26); B.flaeche([p(.54, .12), p(.30, .54), p(.48, .54), p(.38, .90), p(.72, .42), p(.53, .42), p(.66, .12)], S); return B


def baue_innenatlas():
    """Alle Zeichen und Aushänge innen. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(ausgang_l=IB.notausgang(True), ausgang_r=IB.notausgang(False), loescher_l=IB.loescher(True), loescher_r=IB.loescher(False), loescher=B6.loescher_rot(.070), hammer=_hammer(), nicht_oeffnen=IB.notfenster(), nichtraucher=B6.nichtraucher_glas(.075), rolli_boden=BHC.rollstuhl(), rad_boden=BHC.rad(.60, .37), rolli=_quadrat(BE._rolli), rad=_quadrat(BE._rad_klein), pram=_quadrat(BE._pram), vorrang=_quadrat(BE._familie, unten="Vorrangplatz"), klapp=_notsitz(),
             weg_wc_l=_weg(("links", "WC", "rolli")), weg_wc_r=_weg(("WC", "rolli", "rechts")), weg_rad_l=_weg(("links", "rad", "pram")), weg_rad_r=_weg(("rad", "pram", "rechts")), wlan=_lplus(), tuer=_tuerhinweis(), wctuer=_wctuer(), wcinnen=_wcinnen(), strom=_leistung(), netzplan=netzplan(), plakat_a=plakat_a(), plakat_b=plakat_b(), regeln=aushang("Hinweise", _REGELN), fahrplan=aushang("Fahrplan", _FAHRPLAN),
             text_notbremse=_anweisung(("NOTBREMSE", "Griff nur bei Gefahr", "ziehen. Missbrauch", "wird bestraft.", "EMERGENCY BRAKE", "Pull handle only in", "case of emergency.")), text_nottuer=_anweisung(("NOTÖFFNUNG", "Nur bei Gefahr und", "Stillstand: Klappe", "öffnen, Hebel ziehen,", "Tür von Hand öffnen.", "EMERGENCY EXIT", "Pull lever, push door.")), video=_kamera(), vogel=BE.vogel(.24, GG, 900))
    A = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    B6._beschneiden(A); A.img = BE.fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


def _anweisung(zeilen, w=.082, h=.120):
    """Rot-weißer Aufkleber neben Notbremse und Notentriegelung."""
    B, p = IB._t(w, h, (196, 30, 34)); [B.text(.006, .014 + .0098 * i, s, .0054, WEISS, DIN_FETT if i in (0, 4) else DIN) for i, s in enumerate(zeilen)]; return B


def _kamera():
    """Hinweis auf die Videoaufzeichnung (eigene Zeichnung)."""
    B, p = IB._t(.080, .105, (22, 24, 40)); W = WEISS; B.flaeche([p(.16, .16), p(.70, .26), p(.66, .46), p(.12, .36)], W); B.flaeche([p(.72, .29), p(.84, .25), p(.80, .49), p(.69, .43)], W); B.linie([p(.34, .42), p(.34, .56), p(.12, .56)], W, .0045); [B.text(.040, .076 + .0095 * i, t, .0056 if i == 0 else .0042, W, DIN_FETT if i == 0 else DIN, anker="m") for i, t in enumerate(("Videoaufzeichnung", "Video surveillance"))]; return B


# ======================================================================= Fahrgastbildschirme (neue Infobildschirme; Inhalt eigene Zeichnung im Stil der agilis-Drucksachen)
TFT = (512, 288)


def fahrgastinfo(ziele, spalten=4):
    """Bildschirmseiten je Ziel als Raster: gelbgrüner Kopf mit Linie und Ziel, nächster Halt groß, darunter die weiteren Halte."""
    w, h = TFT; f = lambda g, m=True: font(FIRA_M if m else FIRA, g); zeilen = (len(ziele) + spalten - 1) // spalten; A = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9)); G, D, W, H = GG, (52, 64, 78), (250, 251, 249), (232, 236, 230)
    for k, (linie, ziel, ueber, halte) in enumerate(ziele):
        im = Image.new("RGB", (w, h), W); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, 58), fill=G); z0 = 14 * 60 + 36; zeit = lambda m: f"{(z0 + m) // 60 % 24}:{(z0 + m) % 60:02d}"; d.text((w - 14, 29), "14:32", font=f(24), fill=D, anchor="rm"); x = 14
        if linie: b = d.textlength(linie, font=f(24)) + 18; d.rounded_rectangle((x, 13, x + b, 45), 6, fill=D); d.text((x + b / 2, 29), linie, font=f(24), fill=W, anchor="mm"); x += b + 14
        if halte:
            d.text((x, 30), ziel, font=BS._passend(d, ziel, FIRA_M, 30, w - x - 96), fill=D, anchor="lm"); nm, m = halte[0]; d.text((14, 70), "Nächster Halt", font=f(16, False), fill=(110, 120, 126)); d.text((14, 108), nm, font=BS._passend(d, nm, FIRA_M, 34, w - 120), fill=D, anchor="lm"); d.text((w - 14, 108), zeit(m), font=f(26), fill=D, anchor="rm"); d.rectangle((0, 136, w, h), fill=H); rest = halte[1:]; folge = rest if len(rest) <= 4 else rest[:3] + [rest[-1]]; y = lambda i: 158 + i * 34
            if len(folge) > 0: d.line((26, 136, 26, y(len(folge) - 1)), fill=D, width=5)
            for i, (nm, m) in enumerate(folge):
                d.ellipse((17, y(i) - 9, 35, y(i) + 9), fill=G if i == len(folge) - 1 else W, outline=D, width=4); d.text((50, y(i)), nm, font=BS._passend(d, nm, FIRA_M if i == len(folge) - 1 else FIRA, 22, w - 150), fill=D, anchor="lm"); d.text((w - 14, y(i)), zeit(m), font=f(21, False), fill=D, anchor="rm")
                if i == len(folge) - 1 and len(rest) > 4: d.rectangle((22, y(i) - 24, 30, y(i) - 11), fill=H); [d.ellipse((24, y(i) - 24 + 5 * q, 28, y(i) - 20 + 5 * q), fill=D) for q in range(3)]
        else: t = ziel or "Willkommen an Bord"; d.text((w / 2, 118), t, font=BS._passend(d, t, FIRA_M, 38, w - 40), fill=D, anchor="mm"); v = Image.fromarray((_vogelmaske(.09, 1000) * 255).astype(np.uint8)); im.paste(Image.new("RGB", v.size, (150, 170, 40)), (w // 2 - v.width // 2, 150), v)
        A.paste(im, ((k % spalten) * w, (k // spalten) * h))
    return A, spalten, zeilen


# ======================================================================= Materialien
def materialien(M, P):
    """Innenstoffe des VT 650, Farben nach den OWS-Fotos (warm entwickelt, hier neutral abgestimmt). P = Materialfunktion ohne Altlasten."""
    from material import srgb
    B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k)
    # Sitze
    M["stoff2"] = B("Sitzstoff Vogelmuster", stoff(), rough=.92); M["stoff1"] = M["stoff2"]; M["kopf_leder"] = M["stoff2"]; M["sitz_keder"] = P("Sitzkeder", srgb(150, 154, 152), rough=.8); M["sitz_ruecken"] = P("Sitzrueckenschale", srgb(116, 130, 132), rough=.50); M["sitz_nut"] = P("Sitzrueckenschale Nut", srgb(84, 96, 98), rough=.6); M["sitz_rahmen"] = P("Sitzrahmen hell", srgb(206, 210, 210), rough=.42); M["sitz_griff"] = P("Sitzgriff gelbgruen", srgb(206, 222, 44), rough=.32, coat=.35); M["griff_kappe"] = P("Sitzgriff Kappe", srgb(178, 182, 180), rough=.45)
    M["armlehne"] = P("Armlehne Holz", srgb(208, 128, 58), rough=.42, coat=.25); M["armlehne_grau"] = M["sitz_rahmen"]; M["sitz_fuss"] = P("Sitzfuss", srgb(188, 191, 190), rough=.45, metal=.25); M["schale_dunkel"] = P("Klappsitzschale", srgb(146, 144, 141), rough=.48); M["schale_nut"] = P("Klappsitzschale Nut", srgb(104, 103, 101), rough=.6)
    # Böden, Wände, Decke
    M["boden"] = B("Bodenbelag", IB.boden((150, 150, 142), (190, 190, 180), (104, 106, 104), 3200), rough=.45); M["boden_dunkel"] = B("Bodenbelag dunkel", IB.boden((92, 96, 98), (150, 154, 152), (58, 61, 64), 1600, 256, 8), rough=.55); M["abstreifer"] = B("Fussabstreifer", gitterrost(), rough=.6, metal=.2); M["sockel"] = P("Sockel grau", srgb(138, 142, 142), rough=.5); M["innen_kante"] = P("Bodenleiste Aluminium", srgb(200, 202, 202), rough=.38, metal=.5); M["stufe"] = P("Stufenkante gelbgruen", srgb(224, 230, 96), rough=.5)
    M["innen_wand"] = P("Innenwand", srgb(233, 231, 224), rough=.42); M["innen_unten"] = P("Innenwand unten", srgb(206, 207, 202), rough=.46); M["innen_decke"] = P("Decke creme", srgb(224, 219, 206), rough=.55); M["innen_beige"] = B("Deckenklappe", feinloch(), rough=.6); M["klappe"] = P("Deckenklappe Rahmen", srgb(214, 208, 194), rough=.55); M["innen_oben"] = M["innen_decke"]; M["lochdecke"] = B("Lochdecke", lochdecke(), rough=.6); M["innen_fuge"] = P("Innenfuge", srgb(120, 118, 110), rough=.7); M["leuchte_rahmen"] = P("Leuchtenprofil", srgb(208, 207, 202), rough=.36, metal=.15); M["leuchte_stueck"] = P("Leuchte Zwischenstueck", srgb(188, 189, 184), rough=.34, metal=.2)
    # Türraum und Ausstattung
    M["stange"] = P("Haltestange Edelstahl", srgb(196, 198, 198), rough=.28, metal=.85); M["stange_alu"] = P("Pfosten Aluminium", srgb(186, 189, 191), rough=.3, metal=.85); M["klemme"] = P("Haltestange Griff gelbgruen", srgb(206, 222, 44), rough=.32, coat=.35); M["glas_streifen"] = P("Glasband gelbgruen", srgb(212, 224, 62), rough=.35); M["abfall"] = P("Abfallbehaelter", srgb(172, 176, 176), rough=.42, coat=.15); M["monitor_weiss"] = P("Monitorgehaeuse", srgb(214, 215, 210), rough=.42); M["heizung"] = B("Heizkanal", IB.schlitze(), rough=.45, metal=.2)
    M["wc_wand"] = P("WC Wandpaneel", srgb(228, 230, 226), rough=.32, coat=.25); M["wc_aussen"] = P("WC Aussenwand", srgb(226, 223, 212), rough=.42); M["wc_tuer"] = P("WC Tuer", srgb(208, 214, 206), rough=.36, coat=.2); M["wc_platte"] = P("WC Waschtisch", srgb(128, 134, 138), rough=.35, coat=.3); M["spiegel_wc"] = P("Spiegel WC", (.86, .88, .89), rough=.03, metal=1.0)
    # Kleinteile
    M["lochblech"] = B("Lochblech", IB.lochblech(), rough=.6); M["monitor"] = P("Monitorrahmen", srgb(14, 15, 17), rough=.32, coat=.4); M["innen_schwarz"] = P("Innen schwarz", srgb(20, 21, 23), rough=.5); M["fenster_gummi"] = P("Fensterprofil schwarz", srgb(30, 30, 30), rough=.42, metal=.25); M["rollo_stoff"] = P("Rollo", srgb(232, 232, 228), rough=.7); M["keramik"] = P("Keramik weiss", srgb(240, 241, 239), rough=.18, coat=.6); M["bodenzeichen"] = P("Bodenzeichen", srgb(226, 228, 224), rough=.6); M["boden_feld"] = P("Bodenfeld gelbgruen", srgb(196, 208, 80), rough=.6); M["gurt"] = P("Gurt", srgb(40, 42, 46), rough=.8); M["hammer_rot"] = P("Nothammer", srgb(200, 30, 32), rough=.4)
    # Führerstand
    M["pult"] = P("Fuehrerpult blaugrau", srgb(104, 124, 142), rough=.50); M["pult_hell"] = P("Fuehrerpult grau", srgb(150, 158, 164), rough=.5); M["pult_dunkel"] = P("Fuehrerpult Felder", srgb(58, 62, 68), rough=.5); M["gelb_hell"] = P("Taster hellgelb", srgb(222, 206, 80), rough=.4); M["tf_wand"] = P("Fuehrerstand Wand", srgb(216, 215, 207), rough=.5); M["tf_schrank"] = P("Fuehrerstand Schrank", srgb(200, 199, 190), rough=.45); M["tf_boden"] = P("Fuehrerstand Boden", srgb(70, 74, 78), rough=.65); M["stoff_tf"] = P("Fuehrersitz Stoff", srgb(150, 154, 156), rough=.9)
    # Leuchtenscheibe: gleiches Leuchtbild auf allen Lichtbändern
    m = M["innenlicht"]; nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bau.image_from_array("Leuchtenglas", leuchtenglas()); nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])


if __name__ == "__main__":
    import sys, os
    z = sys.argv[1]; os.makedirs(z, exist_ok=True)
    for n, b in dict(stoff=stoff(), loch=lochdecke(), fein=feinloch(), leuchte=leuchtenglas(), rost=gitterrost()).items(): Image.fromarray(b).save(f"{z}/{n}.png")
    A, m = baue_innenatlas(); A.img.save(z + "/innenatlas.png"); print(A.img.size, len(m)); t, a, b = fahrgastinfo(MA.ZIELE); t.save(z + "/tft.png"); print(t.size, a, b)
