"""Maße des Siemens Desiro HC, Baureihen 1462 (vierteilig) und 4462 (sechsteilig), Franken-Thüringen-Express.

Wagenlokale Koordinaten (Meter): x nach vorn, y nach links, z nach oben, z = 0 Schienenoberkante (SO), Ursprung in der
Mitte zwischen den Drehzapfen. Endwagen: Führerstand bei +x. Mittelwagen: +x zeigt zum Endwagen mit der 1. Klasse.
In Zeichnungen und Fotos wird am Endwagen als xd ab der vordersten Stelle des Kastens gemessen: x = X_V - xd,
am Mittelwagen als xm ab dem Ende, das zur 1. Klasse zeigt: x = X_ME - xm.
"""
import numpy as np

# ------------------------------------------------------------------ Hauptmaße
L_EW, L_MW, L_FUGE = 26.226, 25.200, 0.800          # Endwagen über Kupplung, Mittelwagen, Spalt am Übergang
DZ_EW, DZ_MW = 18.580, 19.000                         # Drehzapfenabstand
X_V, X_H = 13.296, -12.390                            # Endwagen: Kastenvorderkante, Kastenende am Übergang
X_KUPPLUNG = 13.836; Z_KUPPLUNG = 0.998
X_ME = 12.600                                         # Mittelwagen: Kastenende (beidseitig)
R_RAD = 0.460; ACHSE_T, ACHSE_L = 2.600, 2.500        # Radstand Trieb- / Laufdrehgestell
SPUR = 1.435
Z_HF, Z_NF = 1.200, 0.800                             # Fußboden Endwagen: über den Drehgestellen, Niederflur (Einstieg 800 mm)
Z_ZW, Z_EIN, Z_UNTEN = 1.190, 0.730, 0.475            # Mittelwagen: Zwischenebene, Einstieg (730 mm), Unterdeck
Z_OBEN, Z_PODEST = 2.550, 2.650                       # Oberdeck und Podest an den Treppen
Z_DECKE_EW = 3.430

xe = lambda xd: X_V - xd
xm = lambda s: X_ME - s


def zugplan(teile):
    """(Name, Art, Mitte des Wagens im Zug, gedreht) von der 1. Klasse (vorn, +x) nach hinten."""
    n = teile - 2; p = []; halb = n * (L_MW + L_FUGE) / 2
    p.append(("A", "end", halb - X_H - L_FUGE / 2 + L_FUGE, False))
    for i in range(n): p.append((f"M{i + 1}", "mitte", halb - (i + 0.5) * (L_MW + L_FUGE), False))
    p.append(("B", "end", -(halb - X_H - L_FUGE / 2 + L_FUGE), True)); return p


# ------------------------------------------------------------------ Querschnitt (halbe Breite über Höhe)
# Seitenwand und Schulter: Foto p296 (Fuge am Wagenende), Breite 2,82 m
WAND_Z = [0.25, 0.55, 2.35, 2.60, 2.85, 3.118, 3.249, 3.320, 3.401, 3.502, 3.607, 3.714, 3.816, 3.907, 3.998, 4.084]
WAND_Y = [1.410, 1.410, 1.410, 1.407, 1.398, 1.383, 1.375, 1.366, 1.352, 1.329, 1.299, 1.261, 1.218, 1.171, 1.119, 1.058]
Z_SCHULTER = 4.084
HOCH_Y = [1.058, 1.005, 0.962, 0.905, 0.850, 0.804, 0.756, 0.684, 0.605, 0.500, 0.396, 0.283, 0.140, 0.0]
HOCH_Z = [4.084, 4.140, 4.182, 4.232, 4.277, 4.313, 4.357, 4.428, 4.500, 4.572, 4.614, 4.634, 4.640, 4.640]
Z_WANNE = 3.700                                       # Boden der Dachwanne am Endwagen und an den Enden des Mittelwagens
Y_WANNE = 1.020
X_HOCH = 9.602                                        # Doppelstockwagen: Hochdach von -X_HOCH bis +X_HOCH

# ------------------------------------------------------------------ Lackflächen
STREIFEN = (3.118, 3.249)                             # lichtgrauer Streifen (Foto p289/p296)
STREIFEN_AB = 2.053                                   # xd
GELB = {1462: (2.053, 5.70), 4462: (2.053, 5.70)}       # 1.-Klasse-Streifen am Endwagen A (xd), Foto 4462 505 (die Zeichnung zeigt ihn länger)
BAND = (1.069, 1.319)                                 # lichtgraues Band an den Wagenenden
BAND_MITTE = (0.681, 0.930)                           # im Niederflurbereich abgesenkt
BAND_EW = [(-1.0, 1.319), (5.628, 1.319), (6.002, 0.930), (20.599, 0.930), (20.974, 1.319), (26.5, 1.319)]
SCHUERZE_EW = [(-1.0, 1.069), (5.507, 1.069), (5.878, 0.681), (20.724, 0.681), (21.094, 1.069), (26.5, 1.069)]
BAND_MW = [(-1.0, 1.319), (4.615, 1.319), (4.989, 0.930), (20.202, 0.930), (20.576, 1.319), (26.5, 1.319)]
SCHUERZE_MW = [(-1.0, 1.069), (4.494, 1.069), (4.864, 0.681), (20.327, 0.681), (20.697, 1.069), (26.5, 1.069)]
# Unterkante des Kastens (Zeichnung): Endwagen ab xd 1,328, Mittelwagen ab xm 0
UNTEN_EW = [(1.328, 0.560), (1.331, 0.588), (1.353, 0.619), (1.390, 0.631), (1.616, 0.631), (1.638, 0.686), (1.665, 0.721), (1.701, 0.748), (1.742, 0.765), (1.787, 0.771), (2.256, 0.771), (2.261, 0.981), (2.272, 1.015), (2.301, 1.036), (2.319, 1.039),
            (3.235, 1.039), (3.281, 1.024), (3.309, 0.985), (3.313, 0.945), (4.840, 0.945), (4.845, 0.993), (4.878, 1.038), (4.933, 1.056), (5.409, 1.056), (5.452, 1.045), (5.476, 1.027), (5.767, 0.743), (5.789, 0.710), (5.802, 0.653), (6.186, 0.647), (6.235, 0.635), (6.262, 0.615), (6.662, 0.615), (6.714, 0.602), (6.741, 0.580),
            (20.043, 0.580), (20.072, 0.620), (20.141, 0.647), (20.866, 0.647), (20.879, 0.710), (20.901, 0.743), (21.169, 1.027), (21.193, 1.045), (21.237, 1.056), (21.712, 1.056), (21.767, 1.038), (21.801, 0.993), (21.805, 0.945), (23.332, 0.945), (23.336, 0.985), (23.364, 1.024), (23.410, 1.039), (24.017, 1.039), (24.055, 1.029), (24.075, 1.013), (24.294, 0.771), (24.321, 0.722), (24.327, 0.641), (24.602, 0.641), (24.666, 0.570), (24.666, 0.560), (25.686, 0.560)]
_halb = [(0.0, 0.560), (0.860, 0.560), (0.862, 0.576), (0.878, 0.620), (0.902, 0.649), (0.927, 0.667), (0.956, 0.678), (1.229, 0.678), (1.275, 0.775), (1.350, 0.859), (1.444, 0.924), (1.549, 0.967), (1.653, 0.982), (2.422, 0.982), (2.459, 0.970), (2.481, 0.939), (2.485, 0.920),
         (3.904, 0.920), (3.916, 0.956), (3.947, 0.979), (3.967, 0.982), (4.465, 0.982), (4.532, 0.971), (4.590, 0.941), (4.636, 0.895), (4.666, 0.837), (4.677, 0.771), (4.677, 0.693), (5.170, 0.254)]
UNTEN_MW = _halb + [(25.200 - a, b) for a, b in _halb[::-1]]

# ------------------------------------------------------------------ Türen (Unter-/Oberkante der Öffnung, Lage des äußeren Rahmens)
TUER_U, TUER_O, TUER_R = 0.704, 3.045, 0.096
TUEREN = {(1462, "end"): [(7.074, 8.770), (17.980, 19.676)], (4462, "end"): [(7.074, 8.770), (17.989, 19.684)],
          (1462, "mitte"): [(5.759, 7.455), (17.701, 19.397)], (4462, "mitte"): [(5.845, 7.540), (17.633, 19.328)]}
BLATT = {1462: 2, 4462: 1}                            # 1462 zweiflüglig, 4462 einflüglig (druckertüchtigt)
TUERFENSTER = (1.506, 2.803)                          # Höhe; Breite je Flügel 0,533 (1462) bzw. 0,728 (4462)
TUERFENSTER_B = {1462: 0.533, 4462: 0.728}
TASTER_Z = (1.725, 1.430)                             # Türtaster (Foto 1462 031 und 4462 505)
RINNE = (1.993, 3.087)                                # Regenrinne über jeder Tür: Länge, Mitte z

# ------------------------------------------------------------------ Kleinteile der Seitenwand (Zeichnung; xd bzw. xm der Mitte, z)
KAMERA = {"A": [(9.520, 2.936), (17.238, 2.936)], "B": [(9.546, 2.888), (17.181, 2.888)], "mitte": [(9.022, 2.706), (16.184, 2.706)]}
KLAPPE = {"end": [(9.649, 1.197, 1), (17.188, 1.197, -1)], "mitte": [(8.820, 0.957, 1), (16.379, 0.957, -1)]}          # Notentriegelung 0,322 x 0,129; Richtung der Griffmulde
WC_SEITE = {1462: 1, 4462: -1}                        # Seite des barrierefreien WC im Endwagen B
WC_GITTER = {1462: (14.660, 15.000), 4462: (12.060, 12.400)}          # rotes Lüftungsgitter der WC-Zelle (xd), z 2,74 bis 3,085
WC_KLAPPE = {1462: (14.050, 14.760), 4462: (12.130, 12.840)}          # Doppelklappe Ver- und Entsorgung (xd), z 0,985 bis 1,290
DACHFUGEN = [6.066, 8.515, 10.963, 13.412, 15.861, 18.309, 20.758, 23.207]          # Stöße der Dachschulterbleche am Endwagen (xd)
SCHLITZE_MW = (2.067, 2.539, 3.672, 3.936)            # Lüftungsschlitze 3 x 4 in der Schulter an beiden Enden des Mittelwagens (xm, z)
TRITTE = {"end": [(7.096, 8.749), (18.001, 19.655)], "mitte": [(5.953, 7.350), (17.850, 19.247)]}          # Schiebetritte

# ------------------------------------------------------------------ Fenster (Außenmaß mit schwarzem Rand, Glas 50 mm innen)
F_RAND, F_RADIUS = 0.050, 0.110
Z_FH, Z_FN, Z_FU, Z_FO, Z_FT = (1.911, 2.809), (1.513, 2.411), (1.187, 2.085), (3.296, 4.045), (3.678, 4.028)          # Hochflur, Niederflur, Unterdeck, Oberdeck, Treppe
FST_FENSTER = (2.202, 2.386, 2.748, 3.030)            # Seitenfenster des Führerstands (xd, z)


def fenster_end(name, typ, side):
    """Fenster eines Endwagens als (x0, x1, z0, z1) wagenlokal."""
    hoch = [(4.156, 6.300), (20.491, 22.635), (23.036, 25.180)]; nieder = [(9.390, 10.636), (11.035, 13.180), (13.578, 15.724), (16.124, 17.371)]
    if name == "B" and side == WC_SEITE[typ]: nieder = [(9.390, 10.636), (15.450, 17.371)] if typ == 1462 else [(9.390, 11.311), (16.124, 17.371)]          # WC-Seite (Fotos 1462 031 und 4462 003)
    return [(xe(b), xe(a), *Z_FH) for a, b in hoch] + [(xe(b), xe(a), *Z_FN) for a, b in nieder]


def fenster_mitte(typ, side):
    """Fenster eines Mittelwagens: (x0, x1, z0, z1)."""
    unten = [(8.239, 10.383), (10.681, 12.452), (12.749, 14.519), (14.817, 16.961)]; oben = [(8.600, 10.445), (10.653, 12.499), (12.707, 14.552), (14.761, 16.606)]; treppe = [(5.720, 7.705), (17.492, 19.477)]
    zf = (1.901, 2.799); q = [(xm(b), xm(a), *Z_FU) for a, b in unten] + [(xm(b), xm(a), *Z_FO) for a, b in oben] + [(xm(b), xm(a), *Z_FT) for a, b in treppe]
    if side > 0: q += [(xm(4.288), xm(3.065), *zf), (xm(24.663), xm(22.527), *zf)]
    else: q += [(xm(2.605), xm(0.565), *zf), (xm(22.050), xm(20.927), *zf), (xm(24.642), xm(22.559), *zf)]
    return q


# ------------------------------------------------------------------ Anzeigen an der Seite (schwarzes Feld; LED-Feld 0,27 m kürzer)
def anzeigen(art, name, side, typ=1462):
    if art == "end":
        a, b = (15.560, 16.973) if name == "B" and typ == 1462 and side > 0 else (13.944, 15.357); return [(xe(b), xe(a), 2.640, 2.863)] if name == "B" else [(xe(b), xe(a), 2.514, 2.737)]
    return [(xm(10.017), xm(8.605), 2.170, 2.393), (xm(16.606), xm(15.193), 2.170, 2.393)]


# ------------------------------------------------------------------ Dachgeräte des Endwagens (xd0, xd1, z0, z1)
DACHGERAETE = dict(stromrichter=(3.132, 8.861, 3.728, 4.219), kasten=(3.516, 3.886, 4.189, 4.310), klima=(9.538, 14.765, 3.728, 4.297), trafo_oben=(15.229, 17.528, 3.962, 4.555), trafo=(17.616, 20.104, 3.694, 4.169), schalter=(17.979, 20.104, 4.013, 4.418), stromabnehmer=(21.20, 24.00))
KLIMA_MW = (0.615, 2.996, 4.075, 4.462)

# ------------------------------------------------------------------ Bug: Kurven aus Zeichnung und Fotos (xd, z)
BUG_Z = [0.30, 0.52, 0.70, 1.00, 1.255, 1.406, 1.564, 1.730, 1.901, 2.076, 2.254, 2.354, 2.557, 2.751, 2.934, 3.106, 3.268, 3.419, 3.560, 3.689, 3.808, 3.916, 4.013, 4.100, 4.149, 4.191, 4.227, 4.257]
BUG_X = [0.000, 0.002, 0.006, 0.018, 0.032, 0.048, 0.068, 0.093, 0.124, 0.161, 0.204, 0.234, 0.302, 0.382, 0.474, 0.578, 0.691, 0.815, 0.948, 1.090, 1.241, 1.400, 1.567, 1.741, 1.858, 1.976, 2.094, 2.210]
KANTE_Z = [0.40, 1.20, 1.40, 1.60, 1.80, 1.975, 2.085, 2.280, 2.470, 2.670, 2.860, 3.060, 3.250, 3.450, 3.650, 3.850, 4.050, 4.107, 4.230]          # Wangenkante: halbe Breite über Höhe
KANTE_Y = [0.722, 0.745, 0.755, 0.770, 0.782, 0.788, 0.797, 0.813, 0.830, 0.843, 0.857, 0.870, 0.884, 0.899, 0.915, 0.927, 0.941, 0.945, 0.955]
WANGE_Z = [0.30, 1.30, 2.00, 2.45, 2.85, 3.20, 3.60, 3.85, 4.10, 4.25]          # Tiefe der Wangenrundung über Höhe
WANGE_R = [0.80, 0.80, 0.70, 0.74, 0.95, 1.50, 2.10, 2.28, 2.22, 2.05]
WANGE_Y0 = 0.60
X_KOPF = 4.02                                         # xd: ab hier reines Wagenrohr
FIRST_X = [1.741, 1.830, 1.950, 2.100, 2.400, 2.700, 3.000, 3.170, 3.250, 3.367, 3.511, 3.644, 3.760, 3.905]          # Oberkante der roten Wange auf dem Dach (xd -> z)
FIRST_Z = [4.100, 4.118, 4.140, 4.158, 4.184, 4.205, 4.222, 4.229, 4.222, 4.180, 4.136, 4.106, 4.091, 4.084]
HAUBE_X = [1.741, 1.858, 1.976, 2.094, 2.210, 2.324, 2.435, 2.540, 2.730, 2.884, 3.029, 3.060]          # Haube: Höhe in der Mitte, Abfall zum Rand
HAUBE_T = [4.100, 4.150, 4.195, 4.234, 4.268, 4.296, 4.319, 4.337, 4.362, 4.375, 4.380, 4.380]
HAUBE_D = [0.000, 0.040, 0.085, 0.108, 0.122, 0.133, 0.141, 0.148, 0.157, 0.163, 0.166, 0.166]
HAUBE_U = [0.0, 0.60, 0.70, 0.80, 0.87, 0.90, 0.95, 1.0]; HAUBE_G = [0.0, 0.008, 0.035, 0.13, 0.28, 0.42, 0.68, 1.0]
X_HAUBE = 3.050

# ------------------------------------------------------------------ Linien des Franken-Thüringen-Express: (Linie, Ziel, über, [(Halt, Minute)…])
# Fahrzeiten: VGN-Fahrplantabelle RE 14/RE 19/RE 28/RE 29, März bis Juni 2025 (RE 20 ab Bamberg: gerundete Annahme)
_NB = [("Fürth (Bay) Hbf", 5), ("Erlangen", 15), ("Forchheim (Oberfr)", 24), ("Hirschaid", 36), ("Bamberg", 43)]
_BN = [("Bamberg", 0), ("Hirschaid", 9), ("Forchheim (Oberfr)", 18), ("Erlangen", 26), ("Fürth (Bay) Hbf", 39), ("Nürnberg Hbf", 47)]
_CS = [("Coburg Nord", 2), ("Dörfles-Esbach", 5), ("Rödental", 8), ("Rödental Mitte", 10), ("Mönchröden", 12), ("Neustadt (b Coburg)", 17), ("Sonneberg (Thür) Hbf", 21)]
_BL = [("Breitengüßbach", 7), ("Zapfendorf", 12), ("Ebensfeld", 17), ("Bad Staffelstein", 21), ("Lichtenfels", 25)]
_ab = lambda hs, m: [(h, z + m) for h, z in hs]
_ohne = lambda hs, *n: [q for q in hs if q[0] not in n]
ZIELE = [
    ("RE 19", "Sonneberg (Thür)", "Bamberg - Coburg", _NB + [("Coburg", 71)] + _ab(_CS, 84)),
    ("RE 29", "Erfurt Hbf", "Bamberg - Coburg", _ohne(_NB, "Hirschaid") + [("Coburg", 71), ("Erfurt Hbf", 113)]),
    ("RE 14", "Saalfeld (Saale)", "Lichtenfels - Kronach", _NB + _ab(_BL, 42) + [("Küps", 78), ("Kronach", 82), ("Stockheim (Oberfr)", 90), ("Pressig-Rothenkirchen", 94), ("Steinbach am Wald", 104), ("Ludwigsstadt", 116), ("Probstzella", 123), ("Saalfeld (Saale)", 149)]),
    ("RE 28", "Sonneberg (Thür)", "Lichtenfels - Coburg", _NB + _ab(_BL, 44) + [("Coburg", 101)] + _ab(_CS, 102)),
    ("RE 20", "Würzburg Hbf", "Bamberg - Schweinfurt", _NB + [("Haßfurt", 68), ("Schweinfurt Hbf", 85), ("Würzburg Hbf", 111)]),
    ("RE 19", "Nürnberg Hbf", "Coburg - Bamberg", [("Neustadt (b Coburg)", 4), ("Mönchröden", 9), ("Rödental Mitte", 11), ("Rödental", 13), ("Dörfles-Esbach", 16), ("Coburg Nord", 19), ("Coburg", 21)] + _ab(_BN, 54)),
    ("RE 29", "Nürnberg Hbf", "Coburg - Bamberg", [("Coburg", 36)] + _ab(_BN, 69)),
    ("RE 14", "Nürnberg Hbf", "Lichtenfels - Bamberg", [("Probstzella", 21), ("Ludwigsstadt", 28), ("Steinbach am Wald", 34), ("Pressig-Rothenkirchen", 44), ("Stockheim (Oberfr)", 48), ("Kronach", 55), ("Küps", 59), ("Lichtenfels", 69), ("Bad Staffelstein", 77)] + _ab(_BN, 95)),
    ("RE 20", "Nürnberg Hbf", "Schweinfurt - Bamberg", [("Schweinfurt Hbf", 26), ("Haßfurt", 43)] + _ab(_BN, 68)),
    ("RE 19", "Coburg", "Erlangen - Bamberg", _NB + [("Coburg", 71)]),
    ("RE 14", "Lichtenfels", "Erlangen - Bamberg", _NB + _ab(_BL, 42)),
    ("", "Pressefahrt", "", []), ("", "Sonderzug", "", []), ("", "Nicht einsteigen", "", []), ("", "", "", []),
]


class Wagen:
    def __init__(self, typ, zug, name, art, mitte, gedreht, nummer):
        self.typ, self.zug, self.name, self.art, self.mitte, self.gedreht, self.nummer = typ, zug, name, art, mitte, gedreht, nummer
        self.x0, self.x1 = (X_H, X_V) if art == "end" else (-X_ME, X_ME); self.dz = DZ_EW if art == "end" else DZ_MW
        f = xe if art == "end" else xm; self.f = f
        self.tueren = sorted([(f(b), f(a)) for a, b in TUEREN[(typ, art)]], reverse=True); self.blatt = BLATT[typ]
        self.erste = name == "A"

    def fenster(self, side): return fenster_end(self.name, self.typ, side) if self.art == "end" else fenster_mitte(self.typ, side)

    def anzeigen(self, side): return anzeigen(self.art, self.name, side, self.typ)


def wagen(typ, nr):
    """Wagenreihung mit Wagennummern: Endwagen A 1462.5xx (1./2. Klasse), Endwagen B 1462.0xx (WC barrierefrei)."""
    teile = 4 if typ == 1462 else 6; out = []
    for i, (n, art, m, g) in enumerate(zugplan(teile)):
        if n == "A": nm = f"{typ} {500 + nr:03d}"
        elif n == "B": nm = f"{typ} {nr:03d}"
        else: k = int(n[1:]) - 1; nm = f"{1862 if typ == 1462 else 4862} {[500, 0, 800, 300][k] + nr:03d}"          # Mittelwagen: Annahme
        out.append(Wagen(typ, nr, n, art, m, g, nm))
    return out


def laenge(typ): return 2 * (zugplan(4 if typ == 1462 else 6)[0][2] + X_KUPPLUNG)
