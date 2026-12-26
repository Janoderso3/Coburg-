"""Beschriftung des ICE T als Texturen, im Code gezeichnet nach den Pressefotos DB169069, DB169092 und DB164680: Schilderatlas außen und die
Zugzielanzeigen neben den Türen (LED-Punktmatrix 96 x 48, eine Bildzeile je Ziel, eine Spalte je Wagen).
Schrift: Fira Sans Condensed (SIL OFL) anstelle der DB-Hausschrift.  Schilder in Metern (x nach rechts, y nach unten)."""
import os
import sys
import math
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in ("../BR1440", "../BR612", "../DesiroHC"):
    if os.path.join(HIER, _p) not in sys.path: sys.path.insert(1, os.path.join(HIER, _p))
import beschriftung as BS
import punktschrifthc as PS
from beschriftung612 import Blatt, _beschneiden

_S = lambda n: os.path.join(HIER, "schriften", n)
F5, F7, FI, FX, FB = _S("fira-sans-condensed-500.ttf"), _S("fira-sans-condensed-700.ttf"), _S("fira-sans-condensed-500i.ttf"), _S("fira-sans-extra-condensed-800.ttf"), _S("fira-sans-700.ttf")
WEISS, GRAU, DUNKEL, ROT, BLAU, GELB = (244, 246, 245), (116, 126, 130), (58, 62, 66), (200, 18, 26), (24, 60, 112), (244, 188, 28)


def db(ppm=950):
    im = BS.logo_bild("Deutsche_Bahn_AG-Logo.png"); h = 0.240; B = Blatt(h * im.width / im.height, h, ppm); a = np.asarray(im).astype(float); w = np.clip((a[..., 1] - 60) / 150, 0, 1)[..., None]; rgb = np.array(ROT) * (1 - w) + np.array(WEISS) * w; B.bild(Image.fromarray(np.dstack([rgb, a[..., 3]]).astype(np.uint8), "RGBA"), 0, 0, B.w, h); return B


def name():
    """„Coburg“ in grauer Schrägschrift, daneben ein vereinfachtes Wappenschild in Gold (ohne Wappenbild)."""
    B = Blatt(1.10, 0.225, 750); B.text(0.004, 0.182, "Coburg", 0.152, GRAU, FI, breite=0.735); q = lambda k: [(0.890 + 0.090 * x * k + 0.0, 0.110 + 0.105 * y * k) for x, y in [(-1, -0.94), (1, -0.94), (1, 0.05), (0.90, 0.42), (0.62, 0.74), (0.30, 0.92), (0, 1.02), (-0.30, 0.92), (-0.62, 0.74), (-0.90, 0.42), (-1, 0.05)]]
    B.flaeche(q(1.0), (70, 62, 40)); B.flaeche(q(0.90), (222, 172, 46)); B.flaeche([(0.890, 0.024), (0.890 + 0.079, 0.024), (0.890 + 0.079, 0.115), (0.890 + 0.055, 0.170), (0.890, 0.205)], (198, 148, 34)); return B


def ziffer(z):
    """Wagenklasse über der Anzeige; die 1 steht auf einem breiten Fuß (Foto DB169069)."""
    B = Blatt(0.225, 0.300, 800)
    if z == "1": B.flaeche([(0.075, 0.262), (0.075, 0.075), (0.028, 0.092), (0.020, 0.052), (0.092, 0.008), (0.140, 0.008), (0.140, 0.262), (0.205, 0.262), (0.205, 0.296), (0.012, 0.296), (0.012, 0.262)], WEISS)
    else: B.text(0.1125, 0.294, z, 0.284, WEISS, F7, anker="m", breite=0.176)
    return B


def platz(t):
    """Strich, Sitzzeichen und Platznummern unter der Anzeige."""
    B = Blatt(0.360, 0.108, 900); B.rechteck(0.012, 0.006, 0.345, 0.0135, WEISS); f = WEISS; B.flaeche([(0.018, 0.040), (0.032, 0.040), (0.038, 0.076), (0.062, 0.076), (0.068, 0.098), (0.056, 0.098), (0.052, 0.087), (0.028, 0.087)], f); B.text(0.086, 0.097, t, 0.056, f, F5, breite=0.235); return B


def wlan():
    """Funkzeichen auf dem schwarzen Band: drei Bögen über Punkt und Fuß."""
    F = (96, 104, 114); B = Blatt(0.340, 0.330, 520); c = (0.170, 0.225)
    for r, b in ((0.070, 0.024), (0.120, 0.026), (0.170, 0.028)): B.bogen(*c, r, 215, 325, F, b)
    B.kreis(c[0], c[1] - 0.012, 0.021, F); B.flaeche([(c[0] - 0.011, c[1] + 0.016), (c[0] + 0.011, c[1] + 0.016), (c[0] + 0.011, 0.300), (c[0] - 0.011, 0.300)], (150, 74, 74)); return B


def klima():
    """Schriftzug im grünen Feld hinter dem DB-Zeichen."""
    B = Blatt(2.78, 0.170, 700); B.text(0.006, 0.133, "Deutschlands schnellster Klimaschützer", 0.112, WEISS, FX, breite=2.765); return B


def psst():
    """„Psst“ mit gezeichnetem Gesicht und Finger vor dem Mund (Strichzeichnung, frei nach dem Foto)."""
    G = (92, 100, 104); B = Blatt(0.560, 0.640, 480); b = 0.0085
    B.linie([(0.330, 0.010), (0.318, 0.060), (0.306, 0.085), (0.338, 0.150), (0.300, 0.170), (0.302, 0.188), (0.318, 0.198), (0.296, 0.214), (0.302, 0.236), (0.284, 0.262), (0.236, 0.300)], G, b); B.kreis(0.250, 0.075, 0.010, G); B.linie([(0.236, 0.300), (0.200, 0.352), (0.150, 0.400), (0.090, 0.428), (0.060, 0.480), (0.045, 0.630)], G, b)
    B.linie([(0.352, 0.156), (0.374, 0.152), (0.380, 0.176), (0.368, 0.300), (0.392, 0.330), (0.390, 0.420), (0.372, 0.480), (0.372, 0.630)], G, b); B.linie([(0.352, 0.156), (0.340, 0.300), (0.296, 0.330), (0.262, 0.385), (0.262, 0.450), (0.292, 0.520), (0.292, 0.630)], G, b); [B.linie([(0.300 + 0.02 * i, 0.352 + 0.034 * i), (0.372, 0.345 + 0.034 * i)], G, b * 0.8) for i in range(3)]; B.text(0.402, 0.196, "Psst", 0.072, G, FI, breite=0.150); return B


def nummer(n):
    """Fahrzeugnummer mit Prüfziffer: Hochgeschwindigkeitstriebzug 93, Deutschland 80."""
    q = BS.uic_pruefziffer("9380" + n.replace(" ", "")); B = Blatt(0.900, 0.080, 1000); a = B.text(0.004, 0.062, f"93 80 {n}-{q} ", 0.050, DUNKEL, F5, breite=0.560); b = B.text(0.004 + a, 0.062, "D", 0.050, DUNKEL, F5); B.linie([(0.005 + a, 0.071), (0.002 + a + b, 0.071)], DUNKEL, 0.004); B.text(0.008 + a + b, 0.062, "-DB", 0.050, DUNKEL, F5); return B


def anschriften(end, masse_t, plaetze):
    """Kleine technische Anschriften (Länge, Masse, Plätze, Bremse); Aufteilung angenommen, Zahlen aus dem Fahrzeuglexikon."""
    D = DUNKEL; B = Blatt(1.060, 0.150, 900); l = "27,45 m" if end else "25,90 m"; B.linie([(0.010, 0.030), (0.050, 0.030)], D, 0.004); B.linie([(0.010, 0.014), (0.010, 0.046)], D, 0.004); w = B.text(0.060, 0.042, l, 0.030, D, F5); B.linie([(0.070 + w, 0.030), (0.110 + w, 0.030)], D, 0.004); B.linie([(0.110 + w, 0.014), (0.110 + w, 0.046)], D, 0.004)
    B.text(0.010, 0.092, f"{masse_t} t", 0.030, D, F5); B.text(0.130, 0.092, f"{plaetze} Pl." if plaetze else "Restaurant", 0.030, D, F5); B.text(0.010, 0.140, "R + Mg   230 km/h", 0.030, D, F5); B.rechteck(0.360, 0.010, 0.700, 0.142, None, rand=D, b=0.0025); B.linie([(0.360, 0.054), (0.700, 0.054)], D, 0.0022); B.linie([(0.520, 0.054), (0.520, 0.142)], D, 0.0022); B.text(0.530, 0.043, "REV", 0.026, D, F5, anker="m")
    for i, t in enumerate(("DB Fernverkehr AG", "Bh Leipzig")): B.text(0.730, 0.042 + 0.045 * i, t, 0.028, D, F5)
    return B


def dreieck():
    B = Blatt(0.070, 0.062, 1200); B.flaeche([(0.035, 0.058), (0.004, 0.004), (0.066, 0.004)], (36, 38, 40)); return B


def _tafel(f=BLAU, g=0.120):
    B = Blatt(g, g, 850); B.rechteck(0.001, 0.001, g - 0.001, g - 0.001, f, r=0.012); return B


def rolli():
    B = _tafel(); W = WEISS; B.kreis(0.056, 0.024, 0.0095, W); B.linie([(0.055, 0.036), (0.058, 0.066), (0.082, 0.066), (0.092, 0.092), (0.101, 0.089)], W, 0.0085); B.linie([(0.057, 0.050), (0.078, 0.050)], W, 0.007); B.bogen(0.056, 0.078, 0.0235, 40, 262, W, 0.0065); return B


def rad():
    B = _tafel(); W = WEISS; [B.kreis(x, 0.076, 0.0215, None, W, 0.0055) for x in (0.033, 0.087)]; B.linie([(0.033, 0.076), (0.047, 0.048), (0.076, 0.048), (0.060, 0.076), (0.033, 0.076)], W, 0.0055); B.linie([(0.060, 0.076), (0.044, 0.040)], W, 0.0055); B.linie([(0.087, 0.076), (0.074, 0.036), (0.086, 0.036)], W, 0.0055); B.linie([(0.036, 0.040), (0.052, 0.040)], W, 0.006); return B


def ruhe():
    B = _tafel(); W = WEISS; B.flaeche([(0.060 + 0.030 * math.cos(t), 0.048 + 0.033 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 30)], W); B.linie([(0.060, 0.052), (0.060, 0.104)], BLAU, 0.022); B.linie([(0.060, 0.054), (0.060, 0.100)], W, 0.012); return B


def kind():
    B = _tafel(); W = WEISS; B.kreis(0.036, 0.026, 0.0100, W); B.linie([(0.036, 0.040), (0.036, 0.074)], W, 0.017); B.linie([(0.031, 0.074), (0.031, 0.104)], W, 0.008); B.linie([(0.041, 0.074), (0.041, 0.104)], W, 0.008); B.kreis(0.082, 0.052, 0.0085, W); B.linie([(0.082, 0.064), (0.082, 0.086)], W, 0.013); B.linie([(0.078, 0.086), (0.078, 0.104)], W, 0.006); B.linie([(0.086, 0.086), (0.086, 0.104)], W, 0.006); B.linie([(0.042, 0.048), (0.076, 0.070)], W, 0.006); return B


def restaurant():
    B = _tafel(); W = WEISS; B.linie([(0.040, 0.018), (0.040, 0.104)], W, 0.008); [B.linie([(x, 0.018), (x, 0.044)], W, 0.005) for x in (0.030, 0.040, 0.050)]; B.linie([(0.030, 0.046), (0.050, 0.046)], W, 0.007); B.flaeche([(0.076, 0.018), (0.090, 0.030), (0.090, 0.066), (0.076, 0.066)], W); B.linie([(0.081, 0.060), (0.081, 0.104)], W, 0.009); return B


def aufkleber():
    """Dunkler Aufkleber oben in der Scheibe neben der Tür: Rauchverbot (roter Ring)."""
    B = Blatt(0.140, 0.088, 850); B.rechteck(0.0, 0.0, 0.140, 0.088, (30, 34, 42), r=0.006); B.kreis(0.044, 0.044, 0.031, (230, 232, 230), (190, 24, 30), 0.0075); B.linie([(0.028, 0.050), (0.058, 0.050)], (40, 40, 40), 0.007); B.linie([(0.024, 0.024), (0.064, 0.064)], (190, 24, 30), 0.0065); B.kreis(0.102, 0.044, 0.026, None, (210, 214, 214), 0.004); B.flaeche([(0.088, 0.036), (0.106, 0.036), (0.106, 0.054), (0.088, 0.054)], (210, 214, 214)); B.flaeche([(0.108, 0.044), (0.118, 0.036), (0.118, 0.054)], (210, 214, 214)); return B


def gelb1():
    """„1. Klasse“ am unteren Ende des gelben Streifens, senkrecht."""
    B = Blatt(0.230, 0.070, 900); B.text(0.115, 0.052, "1. Klasse", 0.036, (30, 30, 32), F7, breite=0.190, anker="m"); im = B.fertig().rotate(90, expand=True); C = Blatt(0.070, 0.230, 900); C.bild(im, 0, 0, 0.070, 0.230); return C


def notgriff():
    """Zwei kleine Bildfelder übereinander unter dem Tasterfeld: Drehpfeil (dunkel) und Ziehpfeil (hell)."""
    B = Blatt(0.078, 0.150, 1000); D, H = (30, 32, 34), (240, 242, 240); B.rechteck(0.002, 0.002, 0.076, 0.072, D); B.bogen(0.038, 0.042, 0.020, 200, 340, H, 0.007); B.flaeche([(0.064, 0.044), (0.049, 0.034), (0.066, 0.025)], H); B.rechteck(0.002, 0.078, 0.076, 0.148, H, rand=D, b=0.0022); B.linie([(0.014, 0.113), (0.048, 0.113)], D, 0.008); B.flaeche([(0.064, 0.113), (0.046, 0.102), (0.046, 0.124)], D); return B


def gepaeck():
    B = _tafel(); W = WEISS; B.rechteck(0.026, 0.046, 0.094, 0.100, W, r=0.006); B.linie([(0.047, 0.046), (0.047, 0.031), (0.073, 0.031), (0.073, 0.046)], W, 0.007); B.linie([(0.040, 0.049), (0.040, 0.097)], BLAU, 0.004); B.linie([(0.080, 0.049), (0.080, 0.097)], BLAU, 0.004); return B


def bordrestaurant(s, w, h, cap, ppm):
    B = Blatt(w, h, ppm); B.text(0.006, h * 0.5 + cap * 0.5, s, cap, ROT, FB, breite=w - 0.012); return B


def hochspannung():
    """Gelbes Warndreieck mit Blitz (Dach)."""
    B = Blatt(0.170, 0.150, 700); B.flaeche([(0.085, 0.004), (0.166, 0.146), (0.004, 0.146)], (30, 30, 30)); B.flaeche([(0.085, 0.020), (0.153, 0.139), (0.017, 0.139)], (246, 196, 24)); B.flaeche([(0.094, 0.044), (0.068, 0.096), (0.084, 0.094), (0.074, 0.132), (0.104, 0.080), (0.088, 0.082)], (30, 30, 30)); return B


def betreten():
    """Rotes Verbotszeichen „nicht betreten“ (Dachklappen)."""
    B = Blatt(0.130, 0.130, 700); B.kreis(0.065, 0.065, 0.062, (240, 240, 238), (196, 26, 32), 0.013); B.linie([(0.058, 0.030), (0.058, 0.090), (0.080, 0.098)], (40, 40, 40), 0.014); B.linie([(0.025, 0.025), (0.105, 0.105)], (196, 26, 32), 0.012); return B


def fuellen(im):
    """Durchsichtige Bildpunkte mit der Farbe der nächsten Zeichen füllen (Bildpyramide): keine farbigen Säume in verkleinerten Texturen."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255.0; E = [(a[..., :3] * al, al)]
    while min(E[-1][1].shape[:2]) > 1: c, m = E[-1]; f = lambda q: (q[0::2, 0::2] + q[1::2, 0::2] + q[0::2, 1::2] + q[1::2, 1::2]) / 4; E.append((f(c), f(m)))
    F = E[-1][0] / np.maximum(E[-1][1], 1e-6)
    for c, m in E[-2::-1]: F = np.repeat(np.repeat(F, 2, 0), 2, 1); t = np.clip(m * 4, 0, 1); F = c / np.maximum(m, 1e-6) * t + F * (1 - t)
    return Image.fromarray(np.concatenate([np.clip(np.where(al > 0, a[..., :3], F), 0, 255), a[..., 3:]], -1).astype(np.uint8), "RGBA")


PLAETZE = {"W1": ("11–86", None), "W2": ("11–26", "61–118"), "W4": ("11–98", None), "W5": ("11–98", None), "W6": ("11–98", None), "W7": ("11–88", None)}
DATEN = {"W1": (53, 41), "W2": (54, 49), "W3": (52, 0), "W4": (45, 63), "W5": (54, 62), "W6": (54, 56), "W7": (53, 61)}          # Masse angenommen (zusammen etwa 368 t), Plätze nach dem Sitzplan


def baue_atlas(W):
    S = dict(db=db(), name=name(), k1=ziffer("1"), k2=ziffer("2"), wlan=wlan(), klima=klima(), psst=psst(), dreieck=dreieck(), rolli=rolli(), rad=rad(), ruhe=ruhe(), gepaeck=gepaeck(), kind=kind(), restaurant=restaurant(), aufkleber=aufkleber(), gelb1=gelb1(), notgriff=notgriff(), bord_r=bordrestaurant("Bordrestaurant", 5.06, 0.46, 0.365, 380), bord_l=bordrestaurant("BordRestaurant", 2.56, 0.26, 0.205, 700), hoch=hochspannung(), betreten=betreten())
    for w in W:
        S["nr_" + w.name] = nummer(w.reihe); S["an_" + w.name] = anschriften(w.end, *DATEN[w.name])
        for i, t in enumerate(PLAETZE.get(w.name, ())):
            if t: S[f"pl_{w.name}_{i}"] = platz(t)
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.img = fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugzielanzeigen
AMBER, AUS, GRUND = (255, 168, 40), (34, 31, 32), (13, 12, 14)
ZIELE = [          # Zug, Ziel, über, Halte (Name, Minuten); Zugnummern ausgedacht, Laufwege nach den Linien, auf denen der ICE T fährt
    ("ICE 1175", "München Hbf", "Erfurt - Coburg - Nürnberg", [("Berlin Hbf", 0), ("Berlin Südkreuz", 6), ("Halle (Saale) Hbf", 74), ("Erfurt Hbf", 108), ("Coburg", 152), ("Bamberg", 174), ("Nürnberg Hbf", 210), ("Ingolstadt Hbf", 243), ("München Hbf", 281)]),
    ("ICE 1176", "Hamburg-Altona", "Coburg - Erfurt - Berlin", [("München Hbf", 0), ("Nürnberg Hbf", 66), ("Bamberg", 101), ("Coburg", 124), ("Erfurt Hbf", 170), ("Halle (Saale) Hbf", 206), ("Berlin Hbf", 280), ("Hamburg Hbf", 389), ("Hamburg-Altona", 403)]),
    ("ICE 1178", "Berlin Gesundbrunnen", "Coburg - Erfurt - Halle", [("München Hbf", 0), ("Nürnberg Hbf", 66), ("Bamberg", 101), ("Coburg", 124), ("Erfurt Hbf", 170), ("Halle (Saale) Hbf", 206), ("Berlin Südkreuz", 272), ("Berlin Hbf", 280), ("Berlin Gesundbrunnen", 288)]),
    ("ICE 91", "Wien Hbf", "Nürnberg - Passau - Linz", [("Frankfurt (Main) Hbf", 0), ("Würzburg Hbf", 71), ("Nürnberg Hbf", 129), ("Regensburg Hbf", 184), ("Plattling", 222), ("Passau Hbf", 255), ("Wels Hbf", 318), ("Linz/Donau Hbf", 333), ("Wien Hbf", 411)]),
    ("ICE 1557", "Dresden Hbf", "Fulda - Erfurt - Leipzig", [("Frankfurt (Main) Hbf", 0), ("Fulda", 55), ("Eisenach", 107), ("Erfurt Hbf", 135), ("Leipzig Hbf", 182), ("Riesa", 217), ("Dresden-Neustadt", 249), ("Dresden Hbf", 257)]),
    ("ICE 1550", "Frankfurt (Main) Hbf", "Leipzig - Erfurt - Fulda", [("Dresden Hbf", 0), ("Dresden-Neustadt", 7), ("Riesa", 40), ("Leipzig Hbf", 77), ("Erfurt Hbf", 126), ("Eisenach", 153), ("Fulda", 206), ("Frankfurt (Main) Hbf", 262)]),
    ("", "Nicht einsteigen", "", []), ("", "", "", [])]
SPALTEN = ("W1", "W2", "W4", "W5", "W6", "W7")
NB, NH, PX = 96, 48, 4


def anzeige(zug, ziel, ueber, nr):
    """LED-Feld 96 x 48: Zugnummer, Ziel, unten der Wagen."""
    M = np.zeros((NH, NB), bool)

    def setze(t, y, x=2, mitte=False):
        a = PS.zeile(t)
        if a.shape[1] > NB - 4: a = PS.zeile(t, 1)
        if a.shape[1] > NB - 4: a = PS.zeile(t, 1, False)
        if a.shape[1] > NB - 4: a = a[:, :NB - 4]
        x = (NB - a.shape[1]) // 2 if mitte else x; M[y:y + a.shape[0], x:x + a.shape[1]] |= a[:NH - y]
    ziel = {"Berlin Gesundbrunnen": "B-Gesundbrunnen", "Frankfurt (Main) Hbf": "Frankfurt/M Hbf"}.get(ziel, ziel)
    if zug: setze(zug, 2); setze(ziel, 18); setze(f"Wagen {nr}", 34)
    elif ziel: a, b = ziel.split(" ", 1); setze(a, 10, mitte=True); setze(b, 26, mitte=True)
    return M


def zugziel_bild(W):
    nr = {w.name: w.wagen_nr for w in W}; Z = []; import beschriftunghc as BH
    for z, t, u, _ in ZIELE: Z.append(np.concatenate([BH.matrixbild(anzeige(z, t, u, nr[n]), PX, AMBER, AUS, GRUND) for n in SPALTEN], 1))
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    import masse411 as MA
    aus = sys.argv[1]; A, m = baue_atlas(MA.wagen()); im = Image.new("RGB", A.img.size, (120, 150, 140)); im.paste(A.img, (0, 0), A.img); im.save(os.path.join(aus, "atlas411.png")); z = zugziel_bild(MA.wagen()); z.save(os.path.join(aus, "zugziel411.png")); print(A.img.size, len(m), z.size)
