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

# ---------------------------------------------------------------- Strecken und Zugziele (DB Regio Bayern, Oberfranken)
# (Linie, Ziel, über, kommende Halte mit Minuten ab dem ersten). Halte und Fahrzeiten nach den Baufahrplänen der DB
# (VGN, 24.08.2021, 19.02.2022 und 01.04.2022). "Sonderzug Coburg" ist keine Planlinie, sondern fürs Spiel gedacht.
_S1 = [("Burgkunstadt", 0), ("Kulmbach", 10), ("Untersteinach", 15), ("Neuenmarkt-Wirsberg", 20)]
_S2 = [("Neuenmarkt-Wirsberg", 0), ("Untersteinach", 5), ("Kulmbach", 10), ("Burgkunstadt", 20), ("Lichtenfels", 28), ("Bad Staffelstein", 34), ("Bamberg", 50)]
_PEG = [("Creußen (Oberfr)", 0), ("Pegnitz", 8), ("Neuhaus (Pegnitz)", 15), ("Hersbruck (r Pegnitz)", 25), ("Nürnberg Hbf", 46)]
_ab = lambda h, m: [(n, t + m) for n, t in h]
ZIELE = [
    ("RE 38", "Nürnberg Hbf", "Kulmbach - Bayreuth", _S1 + [("Trebgast", 25), ("Bayreuth Hbf", 44)] + _ab(_PEG, 57)),
    ("RE 38", "Bamberg", "Kulmbach - Lichtenfels", [("Trebgast", 0)] + _ab(_S2, 5)),
    ("RE 35", "Hof Hbf", "Kulmbach - Münchberg", _S1 + [("Marktschorgast", 28), ("Münchberg", 49), ("Schwarzenbach (Saale)", 60), ("Hof Hbf", 71)]),
    ("RE 35", "Bamberg", "Kulmbach - Lichtenfels", [("Schwarzenbach (Saale)", 0), ("Münchberg", 9), ("Marktschorgast", 30)] + _ab(_S2, 38)),
    ("RE 32", "Bayreuth Hbf", "Lichtenfels - Kulmbach", [("Michelau (Oberfr)", 0), ("Hochstadt-Marktzeuln", 4), ("Burgkunstadt", 9), ("Mainleus", 16), ("Kulmbach", 20), ("Neuenmarkt-Wirsberg", 32), ("Trebgast", 37), ("Bayreuth Hbf", 53)]),
    ("RE 32", "Nürnberg Hbf", "Bayreuth - Pegnitz", list(_PEG)),
    ("RE 30", "Hof Hbf", "Pegnitz - Bayreuth", [("Hersbruck (r Pegnitz)", 0), ("Pegnitz", 27), ("Bayreuth Hbf", 45), ("Münchberg", 79), ("Hof Hbf", 97)]),
    ("RE 30", "Nürnberg Hbf", "Bayreuth - Pegnitz", [("Münchberg", 0), ("Bayreuth Hbf", 34), ("Pegnitz", 52), ("Hersbruck (r Pegnitz)", 79), ("Nürnberg Hbf", 94)]),
    ("RE 31", "Hof Hbf", "Marktredwitz", [("Hersbruck (r Pegnitz)", 0), ("Neuhaus (Pegnitz)", 13), ("Pegnitz", 21), ("Kirchenlaibach", 47), ("Marktredwitz", 63), ("Hof Hbf", 87)]),
    ("RE 31", "Nürnberg Hbf", "Marktredwitz", [("Marktredwitz", 0), ("Kirchenlaibach", 14), ("Pegnitz", 30), ("Neuhaus (Pegnitz)", 45), ("Hersbruck (r Pegnitz)", 57), ("Nürnberg Hbf", 72)]),
    ("RE 33", "Cheb", "Marktredwitz", [("Hersbruck (r Pegnitz)", 0), ("Pegnitz", 27), ("Kirchenlaibach", 48), ("Marktredwitz", 68), ("Schirnding", 84), ("Cheb", 96)]),
    ("RE 33", "Nürnberg Hbf", "Marktredwitz", [("Schirnding", 0), ("Marktredwitz", 16), ("Kirchenlaibach", 36), ("Pegnitz", 57), ("Hersbruck (r Pegnitz)", 84), ("Nürnberg Hbf", 99)]),
    ("", "Sonderzug Coburg", "Lichtenfels", [("Lichtenfels", 0), ("Coburg", 20)]),
    ("", "Sonderfahrt", "", []),
    ("", "Nicht einsteigen", "", []),
    ("", "", "", []),
]
