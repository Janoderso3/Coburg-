"""Maße der Baureihe 612 (Bombardier RegioSwinger) und Aufteilung der beiden Wagen.

Quellen: Datenblätter (Länge über Kupplung 51,75 m, Drehzapfenabstand 17,50 m, Achsstand 2,45 m, Rad 890 mm,
Breite 2,852 m) und eigene Messung in Fotos mit gelösten Kameras (siehe README). Zählung der gemessenen Lagen:
s = Abstand von der Mitte des Wagenübergangs zum eigenen Führerstand hin; wagenlokal x = s - S0.
Ursprung eines Wagens: Mitte zwischen den Drehzapfen auf Schienenoberkante, Führerstand bei +x, y nach links.
"""
import math
from dataclasses import dataclass, field

L_ZUG = 51.75
L_WAGEN = 25.875
DZ = 17.50
S_DZ = (3.32, 20.82)           # Drehzapfen innen / außen
S0 = 12.07
X_K = L_WAGEN - S0             # Kupplungsebene wagenlokal: 13,805
S_ENDE = 0.215                 # Wagenkastenende (Spalt zwischen den Kästen 0,43 m)
S_KOPF = 22.39                 # Naht Rohr / Kopfnetz
ACHSSTAND = 2.45
R_RAD = 0.445
SPUR = 1.435
Z_BODEN = 1.29                 # Fußboden über SO
Z_NEIGE = 1.65                 # Drehachse der Neigung
NEIGE_GRAD = 8.0

# Fenster: außen (mit Rahmen) 1,10 breit, z 2,165..3,005
FENSTER_B, FENSTER_U, FENSTER_O, FENSTER_R = 1.10, 2.165, 3.005, 0.105
FENSTER_RAHMEN = 0.036
KIPP_Z = 2.690                 # Unterkante des Kippflügels
# Türen: Blatt 1,06 breit, z 0,52..3,37
TUER_B, TUER_U, TUER_O = 1.06, 0.52, 3.37
TUER_LEISTE = 0.095            # schwarze Schließkantenleiste
TUER_FEN_V = (0.62, 2.150, 3.010)      # Fenster der vorderen Tür: Breite, unten, oben
TUER_FEN_E = (0.80, 2.140, 2.990)      # Fenster der Endtür
S_TUER_V, S_TUER_E = 18.15, 1.03
# Lackhöhen
STREIFEN = (3.27, 3.37)
Z_ROT_U = 1.145                # rot / lichtgrau
Z_BAND_U = 0.880               # lichtgrau / dunkelgrau
S_STREIFEN_VORN = 23.30        # Streifen endet am Führerstand
S_GELB = (18.72, 22.52)        # gelber Streifen erste Klasse (nur Wagen A)
Y_DACHGRAU = 0.930             # Dach grau bis hier, außen rote Schultern
Z_TRAUF = 3.45                 # Fuge Seitenwand / Dach

# Unterkante des Kastens als Linienzug (s, z) von vorn nach hinten; Kopf bis zur Kupplungsebene extra
UNTERKANTE = [(23.10, 0.440), (22.78, 0.455), (22.70, 0.500), (22.44, 0.855), (22.34, 0.868), (22.30, 0.931), (21.21, 0.934),
              (21.18, 0.883), (20.74, 0.886), (20.67, 0.935), (19.02, 0.936), (18.99, 0.876), (18.95, 0.520),
              (17.58, 0.510), (17.29, 0.527), (17.27, 0.869), (5.15, 0.880), (4.78, 0.898), (4.73, 0.950),
              (3.17, 0.953), (3.15, 0.900), (2.69, 0.900), (2.65, 0.945), (1.62, 0.953), (1.585, 0.530), (0.215, 0.520)]


def x(s):
    return s - S0


@dataclass
class Fenster:
    s: float
    kipp: tuple = ()           # Seiten ("L", "R") mit Kippflügel


@dataclass
class Wagen:
    name: str                  # "A" (erste Klasse) oder "B" (WC)
    nummer: str
    links: list = field(default_factory=list)
    rechts: list = field(default_factory=list)
    gedreht: bool = False

    def fenster(self, side):
        return self.links if side > 0 else self.rechts


_A = [21.80, 20.05, 14.98, 13.10, 11.39, 9.68, 7.97, 6.26, 3.00]
_B = [21.80, 20.05, 14.97, 13.26, 11.55, 9.84, 8.13, 6.42, 4.71]
# Kippfenster nach Fotos: A links W8; A rechts und B rechts F1 und W3; B links W4 und W9
KIPP = {("A", 1): (6.26,), ("A", -1): (21.80, 14.98), ("B", 1): (14.97, 6.42), ("B", -1): (21.80, 14.97)}


def wagen(nummer=112):
    """Die beiden Wagen eines Triebzugs 612 0xx/1xx (A) + 612 5xx/6xx (B = A + 500)."""
    a = Wagen("A", f"612 {nummer:03d}", list(_A), list(_A))
    b = Wagen("B", f"612 {nummer + 500:03d}", _B + [3.00], list(_B), gedreht=True)
    return a, b


# ---------------------------------------------------------------- Dach (s, y), gemessen im Luftbild
PILZE = {("A", 1): (13.7, 7.2, 4.5), ("A", -1): (22.3, 13.5, 12.1, 6.9), ("B", -1): (22.6, 9.3, 6.7, 2.0), ("B", 1): (9.5, 7.0)}
PILZ_Y = 0.94
DACHGERAET = (15.95, 18.75)

# ---------------------------------------------------------------- Strecken und Zugziele (Netz Nordostbayern / Coburg-Umfeld)
# (Linie, Ziel, über, Halte mit Minuten)
ZIELE = [
    ("RE 57", "Würzburg Hbf", "Bamberg - Schweinfurt Hbf"),
    ("RE 38", "Bamberg", "Lichtenfels - Bad Staffelstein"),
]
