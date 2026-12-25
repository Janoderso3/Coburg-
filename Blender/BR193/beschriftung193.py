"""Anschriften und Zeichen der BR 193, gezeichnet nach den Fotos von 193 300, X4 E-642 und 193 802. Große Schriftzüge (RAILPOOL,
MRCE) sind Umrisse und werden als eigene Lackfelder in die Seitenwand geschnitten, alles Kleine liegt im Schilderatlas."""
import math
import os
import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import flaechen193          # noqa: F401  setzt die Suchpfade
import beschriftung as BS
from bau import rrect
from beschriftung612 import DIN, DIN_FETT, Blatt, _beschneiden, db_zeichen
from beschriftung650 import fuellen
from material193 import AUSFUEHRUNG

HIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schrift")
SERIF = os.path.join(HIER, "source-serif-4-latin-400-normal.woff"); GROT, GROT_FETT, GROT_NORMAL = (os.path.join(HIER, f"archivo-latin-{n}-normal.woff") for n in (700, 900, 400)); SCHMAL = os.path.join(HIER, "barlow-condensed-latin-600-normal.woff")
WEISS, SCHWARZ, GELB, ORANGE = (236, 238, 236), (24, 25, 27), (240, 178, 30), (222, 140, 34)


# ======================================================================= Schriftzüge als Umrisse
def _rr(x0, z0, x1, z1, r, ecken="alle"):
    """Rechteck mit gerundeten Ecken; ecken = Teilmenge aus lu, ru, ro, lo."""
    g = rrect(x0, z0, x1, z1, r, 8)
    if ecken == "alle": return g
    m = {"lu": box(x0, z0, x0 + r, z0 + r), "ru": box(x1 - r, z0, x1, z0 + r), "ro": box(x1 - r, z1 - r, x1, z1), "lo": box(x0, z1 - r, x0 + r, z1)}; return unary_union([g] + [v for k, v in m.items() if k not in ecken.split()])


def railpool():
    """RAILPOOL in Versalhöhe 1, Ursprung links auf der Grundlinie; Maße aus der entzerrten Seitenwand (199 Bildpunkte Höhe)."""
    H = 199.0; B = []
    bogen = _rr(0, 65, 165, 199, 46, "ru ro").difference(_rr(40, 97, 126, 167, 16, "ru ro")); bein = _rr(0, -60, 165, 89, 40, "ro").difference(_rr(40, -60, 126, 65, 18, "ro")).intersection(box(0, 0, 165, 99)); B.append(unary_union([box(0, 0, 40, 199), bogen, bein]))
    B.append(Polygon([(200, 0), (263, 199), (320, 199), (390, 0), (349, 0), (336, 37), (253, 37), (241, 0)]).difference(Polygon([(262, 65), (327, 65), (292.5, 166)])))
    B.append(box(426, 0, 466, 199)); B.append(unary_union([box(521, 0, 561, 199), box(521, 0, 655, 32)]))
    B.append(unary_union([box(688, 0, 728, 199), _rr(688, 64, 847, 199, 46, "ru ro").difference(_rr(728, 96, 807, 167, 16, "ru ro"))]))
    for a, b in ((884, 1055), (1096, 1267)): B.append(_rr(a, 0, b, 199, 58).difference(_rr(a + 40, 31, b - 40, 168, 26)))
    B.append(unary_union([box(1308, 0, 1348, 199), box(1308, 0, 1443, 32)])); return unary_union([affine_transform(g.buffer(0), [1 / H, 0, 0, 1 / H, 0, 0]) for g in B])


def mrce():
    """MRCE-Zeichen in Seitenlänge 1: Quadrat, zwei Vierecke, Schriftzug mit rechts angeschnittenem E."""
    q = box(0, 0, 1, 1); gelb = unary_union([box(0.616, 0.815, 0.743, 0.9415), box(0.743, 0.690, 0.870, 0.815)]); h0, h1, w = 0.2540, 0.5024, 0.0375; k = dict(cap_style=2, join_style=2, mitre_limit=8); f = w / 2
    m = unary_union([box(0.127, h0, 0.127 + w, h1), box(0.372 - w, h0, 0.372, h1), Polygon([(0.127, h1), (0.127 + w * 1.12, h1), (0.2495, h0 + 0.052), (0.372 - w * 1.12, h1), (0.372, h1), (0.2495 + 0.0165, h0), (0.2495 - 0.0165, h0)])])
    r = unary_union([box(0.430, h0, 0.430 + w, h1), _rr(0.430, h0 + 0.108, 0.572, h1, 0.066, "ru ro").difference(_rr(0.430 + w, h0 + 0.108 + w * 0.9, 0.572 - w, h1 - w * 0.9, 0.034, "ru ro")), Polygon([(0.500, h0 + 0.112), (0.541, h0 + 0.112), (0.584, h0), (0.541, h0)])])
    mi, rx, rz = (0.714, (h0 + h1) / 2), 0.098, 0.1275; t = np.radians(np.linspace(42, 318, 50)); c = LineString([(mi[0] + (rx - f) * math.cos(a), mi[1] + (rz - f) * math.sin(a)) for a in t]).buffer(f, cap_style=2); e = unary_union([box(0.846, h0, 0.846 + w, h1), *[box(0.846, z, 1.0, z + w * 0.94) for z in (h0, (h0 + h1) / 2 - w * 0.42, h1 - w * 0.94)]]); return q, gelb, unary_union([g.buffer(0) for g in (m, r, c, e)]).intersection(q)


def setze(g, x, z, k, r=1):
    """Umriss g mit Maßstab k an (x, z) setzen; r = -1 spiegelt die Leserichtung für die Seite +y."""
    return affine_transform(g, [k * r, 0, 0, k, x, z])


def _zeichne(B, g, x, y, k, farbe):
    """Umriss auf ein Blatt zeichnen (y nach unten, Ursprung links unten)."""
    for p in getattr(g, "geoms", [g]):
        L = Blatt(B.w, B.h, B.k / 3); L.flaeche([(x + a * k, y - b * k) for a, b in p.exterior.coords], tuple(farbe) + (255,)); [L.flaeche([(x + a * k, y - b * k) for a, b in i.coords], (0, 0, 0, 0)) for i in p.interiors]; B._auf(L.im, 0, 0)


# ======================================================================= Anschriften
def ziffer(z, f): B = Blatt(0.070, 0.092, 1100); B.text(0.035, 0.086, z, 0.080, f, DIN_FETT, anker="m"); return B


def _pfeile(B, y, x0, x1, f, b=0.0040, nach_aussen=True, rand=False):
    """Maßpfeile links und rechts eines Textes."""
    for s, x in ((1, x0), (-1, x1)):
        B.linie([(x, y), (x + s * 0.026, y)], f, b); q = x if nach_aussen else x + s * 0.026; e = s if nach_aussen else -s; B.flaeche([(q, y), (q + e * 0.013, y - 0.0080), (q + e * 0.013, y + 0.0080)], f)
        if rand: B.linie([(x - s * 0.002, y - 0.014), (x - s * 0.002, y + 0.014)], f, b)


def lueb(f): B = Blatt(0.330, 0.054, 1300); B.text(0.165, 0.045, "18,98 m", 0.036, f, DIN_FETT, anker="m", breite=0.210); _pfeile(B, 0.027, 0.010, 0.320, f, rand=True); return B
def dzp(f): B = Blatt(0.290, 0.052, 1300); B.text(0.145, 0.044, "9,50 m", 0.036, f, DIN_FETT, anker="m", breite=0.176); _pfeile(B, 0.026, 0.006, 0.284, f, nach_aussen=False); return B
def achsstand(f): B = Blatt(0.300, 0.056, 1200); B.text(0.150, 0.047, "3,00 m", 0.037, f, DIN_FETT, anker="m", breite=0.180); _pfeile(B, 0.028, 0.006, 0.294, f, nach_aussen=False); return B


def bremstafel(f):
    """Tafel der Bremsstellungen mit rot hinterlegten Feldern."""
    w, h = 0.964, 0.133; B = Blatt(w, h, 1100); b = 0.0030; B.rechteck(0.002, 0.002, w - 0.002, h - 0.002, None, rand=f, b=0.0036); B.text(0.028, 0.102, "D", 0.078, f, DIN_FETT, breite=0.050); X = np.linspace(0.158, 0.745, 10); B.linie([(0.158, 0.066), (0.745, 0.066)], f, b); rot = (196, 40, 36)
    for x in X: B.linie([(x, 0.012), (x, h - 0.012)], f, b * 0.7)
    for i, t in enumerate(("A", "C", "D", "R", "", "", "", "", "")):
        if t in "CDR" and t: B.rechteck(X[i] + 0.004, 0.016, X[i + 1] - 0.004, 0.062, rot)
        if t: B.text((X[i] + X[i + 1]) / 2, 0.054, t, 0.030, f, DIN_FETT, anker="m")
    for i, (a, c) in enumerate((("R", "160"), ("P", "120"), ("G", "100"), ("E", "240 kN"))): B.text(0.760, 0.034 + i * 0.0285, a, 0.0190, f, DIN_FETT); B.text(0.945, 0.034 + i * 0.0285, c, 0.0190, f, DIN, anker="r")
    return B


def wort_siemens(f, w=0.522, h=0.075): B = Blatt(w + 0.004, h + 0.010, 1200); B.text(0.002, h + 0.004, "SIEMENS", h, f, GROT, breite=w); return B
def wort_vectron(f): B = Blatt(0.440, 0.096, 1200); B.text(0.002, 0.090, "Vectron", 0.080, f, SERIF, breite=0.436); return B
def block_vectron(f): B = Blatt(0.250, 0.056, 1300); B.text(0.004, 0.051, "Vectron", 0.046, f, GROT, breite=0.240); return B


def uic(t, f):
    """Fahrzeugnummer; das Länderkürzel ist unterstrichen."""
    B = Blatt(1.356, 0.106, 1000); g = 0.090; t = t.replace("6193 ", "6193  "); v, h = t.rsplit(" ", 1); n = h.split("-")[0]; k = 1.352 / _breite(t, 0.086, DIN_FETT); x = B.text(0.002, g, v + " ", 0.086, f, DIN_FETT, breite=_breite(v + " ", 0.086, DIN_FETT) * k); b = B.text(0.002 + x, g, n, 0.086, f, DIN_FETT, breite=_breite(n, 0.086, DIN_FETT) * k); B.linie([(0.002 + x, g + 0.011), (0.002 + x + b, g + 0.011)], f, 0.0075); B.text(0.002 + x + b, g, h[len(n):], 0.086, f, DIN_FETT, breite=_breite(h[len(n):], 0.086, DIN_FETT) * k); return B


def _breite(t, h, datei):
    from beschriftung612 import font, kapital
    return font(datei, 400).getlength(t) / 400 * h / kapital(datei)[0]


def rev(t, f): B = Blatt(0.424, 0.070, 1200); B.rechteck(0.002, 0.002, 0.422, 0.068, None, rand=f, b=0.0034); B.text(0.212, 0.052, t, 0.036, f, DIN, anker="m", breite=0.386); return B


def bremsart(f):
    B = Blatt(0.640, 0.076, 1200); o = ORANGE; m = (0.038, 0.038); B.linie([(m[0] + 0.034 * a, m[1] + 0.034 * b) for a, b in ((0, -1), (1, 0), (0, 1), (-1, 0), (0, -1))], o, 0.0050); B.text(m[0], 0.053, "R", 0.030, o, DIN_FETT, anker="m"); B.text(0.092, 0.060, "KE-GPR-E mZ", 0.046, f, DIN_FETT, breite=0.530); return B


def laenderraster():
    """Orange Zeichen der Bremsausrüstung: D im Kreis, ep in Rahmen, NBÜ."""
    B = Blatt(1.020, 0.090, 1100); o = ORANGE; b = 0.0050; x = 0.004
    for t, w in (("D", 0.080), ("ep", 0.105), ("ep", 0.105), ("ep▲", 0.150), ("ep", 0.105), ("▲", 0.110), ("NBÜ", 0.150), ("ep▲", 0.160)):
        if t == "D": B.kreis(x + 0.038, 0.045, 0.037, None, o, b); B.text(x + 0.038, 0.062, "D", 0.034, o, DIN_FETT, anker="m")
        else:
            B.rechteck(x, 0.008, x + w - 0.012, 0.082, None, r=0.010, rand=o, b=b); s = t.replace("▲", "")
            if s: B.text(x + 0.012, 0.062, s, 0.034, o, DIN_FETT, breite=min(w - 0.036, 0.034 * 0.66 * len(s) + 0.022))
            if "▲" in t: c = x + (w - 0.012) * (0.5 if not s else 0.74); B.linie([(c - 0.021, 0.064), (c, 0.026), (c + 0.021, 0.064), (c - 0.021, 0.064)], o, b * 0.9)
        x += w
    return B


def gewichte(f, ms=True):
    """Bremsgewichte: Zeilen mit Bremsstellung und Tonnen."""
    B = Blatt(0.430, 0.384, 900)
    for i, (a, c) in enumerate((("R+E 160", "163 t"), ("R+E 90", "148 t"), ("P+E", "118 t"), ("R", "128 t"), ("P", "90 t"), ("G", "68 t"), ("⊲", "45 t"))):
        y = 0.044 + i * 0.0545
        if a == "⊲": B.flaeche([(0.010, y - 0.016), (0.036, y - 0.030), (0.036, y - 0.002)], f); B.linie([(0.040, y - 0.016), (0.070, y - 0.016)], f, 0.004)
        else: B.text(0.006, y, a, 0.036, f, DIN_FETT)
        B.text(0.424, y, c, 0.036, f, DIN_FETT, anker="r")
    return B


def gesamt(t, f): B = Blatt(0.150, 0.064, 1100); B.text(0.146, 0.056, t, 0.050, f, DIN_FETT, anker="r"); return B
def typschild(j): B = Blatt(0.250, 0.106, 1200, (96, 98, 100)); B.rechteck(0.002, 0.002, 0.248, 0.104, None, rand=(176, 178, 178), b=0.003); B.text(0.125, 0.048, "SIEMENS", 0.032, (206, 208, 208), GROT, anker="m", breite=0.170); B.text(0.125, 0.090, str(j), 0.028, (206, 208, 208), DIN_FETT, anker="m"); return B


def gleisbogen(f):
    """Ablaufberg-Zeichen mit 250 m und Halbmesser-Kasten R 80 m."""
    B = Blatt(0.210, 0.160, 1100); t = np.radians(np.linspace(200, 340, 30)); m = (0.105, 0.098); B.linie([(m[0] + 0.078 * math.cos(a), m[1] + 0.078 * math.sin(a)) for a in t], f, 0.0125); B.linie([(0.008, 0.074), (0.048, 0.074)], f, 0.0125); B.linie([(0.162, 0.074), (0.202, 0.074)], f, 0.0125)
    for x, w in ((0.040, 0.5), (0.170, -0.5)): B.linie([(x - 0.020 * w, 0.040), (x + 0.028 * w, 0.090)], f, 0.0090)
    B.linie([(0.072, 0.092), (0.138, 0.092)], f, 0.0090); B.text(0.105, 0.154, "250 m", 0.040, f, DIN_FETT, anker="m", breite=0.150); return B


def bogenkasten(f): B = Blatt(0.286, 0.100, 1100); B.rechteck(0.003, 0.003, 0.283, 0.097, None, rand=f, b=0.0065); B.text(0.143, 0.079, "R  80 m", 0.058, f, DIN_FETT, anker="m", breite=0.220); return B


def aufgleisen(f):
    """Aufgleispunkt: Balken mit drei Winkeln."""
    B = Blatt(0.088, 0.046, 1400); B.rechteck(0.002, 0.002, 0.086, 0.011, f); B.flaeche([(0.030, 0.015), (0.058, 0.015), (0.044, 0.043)], f); B.linie([(0.008, 0.012), (0.020, 0.036)], f, 0.006); B.linie([(0.080, 0.012), (0.068, 0.036)], f, 0.006); return B


def hebezeichen(f):
    B = Blatt(0.110, 0.066, 1200); B.linie([(0.012, 0.054), (0.052, 0.016), (0.098, 0.016)], f, 0.010); B.linie([(0.060, 0.018), (0.060, 0.040)], f, 0.009); B.linie([(0.084, 0.018), (0.084, 0.034)], f, 0.009); B.flaeche([(0.004, 0.062), (0.010, 0.040), (0.028, 0.056)], f); return B


def karte(w, h, zeilen=3, bild="punkt"):
    """Weißes Hinweisschild mit angedeutetem Zeichen."""
    B = Blatt(w, h, 1300, (232, 234, 232)); g = (70, 74, 78); B.rechteck(0.0015, 0.0015, w - 0.0015, h - 0.0015, None, rand=(150, 154, 156), b=0.0014); c = (w / 2, h * 0.42); r = min(w, h) * 0.24
    if bild == "punkt": B.kreis(*c, r, None, g, r * 0.32); B.linie([(c[0] - r * 0.7, c[1] + r * 0.7), (c[0] + r * 0.7, c[1] - r * 0.7)], g, r * 0.30)
    elif bild == "wagen": B.rechteck(c[0] - r * 1.1, c[1] - r * 0.6, c[0] + r * 1.1, c[1] + r * 0.4, g); [B.kreis(c[0] + s * r * 0.6, c[1] + r * 0.7, r * 0.28, g) for s in (-1, 1)]
    else: B.flaeche([(c[0], c[1] - r), (c[0] + r, c[1] + r * 0.8), (c[0] - r, c[1] + r * 0.8)], g)
    for i in range(zeilen): B.linie([(w * 0.18, h * (0.76 + 0.07 * i)), (w * (0.82 - 0.12 * (i % 2)), h * (0.76 + 0.07 * i))], g, h * 0.022)
    return B


def stufe(): B = Blatt(0.242, 0.040, 1400, GELB); [B.text(0.121, 0.0155 + i * 0.0155, t, 0.0092, SCHWARZ, DIN_FETT, anker="m", breite=0.206) for i, t in enumerate(("ACHTUNG TRITTSTUFEN BEIM", "AUF- UND ABSTEIGEN BENUTZEN"))]; return B


def pikto():
    """Weiße Tafel neben der Führerraumtür: Zeilen mit Sinnbildern."""
    B = Blatt(0.258, 0.152, 1200, (226, 228, 226)); g = (76, 80, 84); B.linie([(0.012, 0.048), (0.246, 0.048)], g, 0.0014); B.linie([(0.012, 0.092), (0.246, 0.092)], g, 0.0014); [B.kreis(0.026 + i * 0.0187, 0.034, 0.0052, None, g, 0.0014) for i in range(12)]; [B.rechteck(0.020 + i * 0.0187, 0.102, 0.033 + i * 0.0187, 0.114, g) for i in range(12)]; B.text(0.129, 0.138, "Nur bei stillstehendem Fahrzeug öffnen", 0.0085, g, DIN, anker="m"); return B


def blitz(h=0.110):
    """Gelbes Warndreieck mit Blitz."""
    w = h * 1.14; B = Blatt(w, h, 1300); B.flaeche([(w / 2, 0.002), (w - 0.002, h - 0.002), (0.002, h - 0.002)], SCHWARZ); m = lambda k: [(w / 2, 0.002 + k * 1.9), (w - 0.002 - k * 1.65, h - 0.002 - k), (0.002 + k * 1.65, h - 0.002 - k)]; B.flaeche(m(0.0075), GELB); c = (w / 2, h * 0.64); q = h * 0.24; B.flaeche([(c[0] + q * a, c[1] + q * b) for a, b in ((0.10, -1.35), (0.36, -1.35), (0.14, -0.30), (0.42, -0.36), (0.02, 1.0), (0.10, 1.0), (-0.08, 1.35), (-0.22, 0.92), (-0.12, 0.98), (0.12, 0.02), (-0.20, 0.06))], SCHWARZ); return B


def front_nummer(art):
    if art == "db": B = Blatt(0.414, 0.092, 1300); B.text(0.207, 0.087, "193 300", 0.082, WEISS, DIN_FETT, anker="m", breite=0.406); return B
    if art == "mrce": B = Blatt(0.866, 0.130, 1000); B.text(0.433, 0.122, "X4 E - 642", 0.115, SCHWARZ, DIN_FETT, anker="m", breite=0.852); return B
    B = Blatt(0.280, 0.056, 1500); B.text(0.140, 0.052, AUSFUEHRUNG["railpool"]["name"], 0.048, (204, 206, 208), DIN_FETT, anker="m", breite=0.270); return B


def front_railpool(h=0.0485, f=(204, 206, 208)): g = railpool(); w = g.bounds[2] * h; B = Blatt(w + 0.004, h + 0.004, 1500); _zeichne(B, g, 0.002, h + 0.002, h, f); return B
def feld_railpool(f=(112, 106, 98)): h = 0.150; g = railpool(); w = g.bounds[2] * h; B = Blatt(w + 0.010, 0.340, 900); _zeichne(B, g, 0.005, 0.158, h, f); B.text(0.005, 0.320, "FLEXIBILITY FOR RENT", 0.105, f, GROT_NORMAL, breite=w); return B


def front_mrce():
    q, y, s = mrce(); B = Blatt(0.172, 0.200, 1300, (42, 38, 37)); _zeichne(B, y, 0.0, 0.186, 0.172, GELB); _zeichne(B, s, 0.0, 0.186, 0.172, WEISS); return B


def baue_atlas(art):
    """Schilderatlas einer Lok. Rückgabe (Atlas, Maße in Metern)."""
    A = AUSFUEHRUNG[art]; f = SCHWARZ if art == "railpool" else (WEISS if art == "db" else (222, 224, 224)); jahr = {"db": 2017, "mrce": 2016, "railpool": 2014}[art]
    S = dict(ziffer1=ziffer("1", f), ziffer2=ziffer("2", f), lueb=lueb(f), dzp=dzp(f), bremstafel=bremstafel(f), siemens=wort_siemens(f), vectron=wort_vectron(f), uic=uic(A["nummer"], f), rev=rev({"db": "REV MMAL 20.11.17", "mrce": "REV MMAL 14.12.16", "railpool": "REV MMAL 28.03.14"}[art], f), bremsart=bremsart(f), raster=laenderraster(), gewichte=gewichte(f), gesamt=gesamt("90 t" if A["dach"] == "MS" else "87 t", f), typ=typschild(jahr), bogen=gleisbogen(f), r80=bogenkasten(f), aufgleisen=aufgleisen(f), hebe=hebezeichen(f), karte1=karte(0.061, 0.073), karte2=karte(0.059, 0.078, 4, "wagen"), karte3=karte(0.061, 0.056, 2, "wagen"), karte4=karte(0.053, 0.053, 2), karte5=karte(0.134, 0.080, 2, "drei"), karte6=karte(0.106, 0.100, 3, "wagen"), achsstand=achsstand((206, 208, 206)), aufgl_hell=aufgleisen((206, 208, 206)), blitz=blitz(), nummer=front_nummer(art), block_siemens=wort_siemens(SCHWARZ if art == "railpool" else (198, 200, 200), 0.324, 0.047), block_vectron=block_vectron(SCHWARZ if art == "railpool" else (198, 200, 200)))
    if art != "railpool": S.update(stufe=stufe(), pikto=pikto(), tuer=karte(0.121, 0.048, 0, "wagen"))
    if art == "db": S.update(db_seite=db_zeichen(0.440, 900), db_vorn=db_zeichen(0.224, 1300))
    if art == "mrce": S["mrce_vorn"] = front_mrce()
    if art == "railpool": S.update(railpool_vorn=front_railpool(), railpool_feld=feld_railpool())
    T = BS.Atlas(2048, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): T.add(n, b.fertig())
    _beschneiden(T); T.img = fuellen(T.img); return T, {n: (b.w, b.h) for n, b in S.items()}
