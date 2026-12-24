"""Maße des Bombardier Talent 2, Baureihe 442, vierteilig, Franken-Thüringen-Express (442 270 / 442 770).

Wagenlokale Koordinaten (Meter): x nach vorn, y nach links, z nach oben, z = 0 Schienenoberkante.
Endwagen: Führerstand bei +x, Ursprung mitten zwischen den Drehpunkten. s = Abstand hinter der Kupplungsebene: x = X_V - s.
Mittelwagen: Ursprung in Wagenmitte, +x zeigt zum Endwagen 442 7xx; s = Abstand von der Übergangsmitte vorn: x = X_ME - s.
Der Zug ist ein Gliederzug: benachbarte Wagen teilen sich ein Jakobsdrehgestell unter dem Übergang.
"""
import numpy as np

# ------------------------------------------------------------------ Hauptmaße (Einsatzmerkblatt 442, Wikipedia; Seitenzeichnung 8442)
LAENGE, BREITE, HOEHE = 72.300, 2.925, 4.260
L_EW, L_MW = 20.050, 16.100                            # Kupplungsebene bis Jakobsdrehgestell, Abstand der Jakobsdrehgestelle
S_DG1 = 4.240                                          # Mitte des vorderen Drehgestells hinter der Kupplungsebene
DZ_EW, DZ_MW = L_EW - S_DG1, L_MW
X_V = S_DG1 + DZ_EW / 2                                # Kupplungsebene im Wagensystem des Endwagens
X_ME = L_MW / 2
L_FUGE = 0.520                                         # Spalt am Übergang
RADSTAND_T, RADSTAND_J = 2.300, 2.800                  # Triebdrehgestell, Jakobsdrehgestell
R_RAD_T, R_RAD_J = 0.420, 0.420                       # 840 mm neu an allen Radsätzen, abgefahren 770 mm (Fischer, Schienenfahrzeugtagung 2013)
SPUR = 1.435
Z_NF, Z_HF = 0.695, 1.250                              # Fußboden Niederflur, Hochflur hinter dem Führerstand
Z_EIN, Z_EIN_WC = 0.800, 0.598                         # Einstiegshöhe, Einstieg am Wagen mit WC
Z_KUPPLUNG = 1.000
Z_DACH, Z_TRAUF = 3.600, 3.500                         # Dach oben (flach), Beginn der Dachrundung

xe = lambda s: X_V - s
xm = lambda s: X_ME - s

WAGEN = [("W1", "end", 24.100 - 0.095, False), ("W2", "mitte", 8.050, False), ("W3", "mitte", -8.050, False), ("W4", "end", -(24.100 - 0.095), True)]
JAKOBS = [16.100, 0.0, -16.100]

# ------------------------------------------------------------------ Seitenwand
S_KOPF = 2.800                                         # Stoß GFK-Kopf / Stahlkasten
WAND_E = 0.045                                         # Randabstand am Wagenende
BAND_H, BAND_N = (1.775, 3.000), (1.345, 2.570)        # dunkles Fensterband im Hochflur- und Niederflurbereich
BAND_VORN = [(1.524, 1.775), (1.601, 1.877), (1.698, 2.029), (1.801, 2.185), (1.915, 2.343), (2.030, 2.490), (2.150, 2.625), (2.302, 2.775), (2.440, 2.875), (2.590, 2.945), (2.760, 2.986), (2.960, 3.000)]          # Vorderkante des Bands auf der Kopfseite (Foto 442 270)
S_TUER = 12.130                                        # Türmitte im Endwagen
TUER_MW = {"W2": 3.950, "W3": 12.150}                  # Türmitte in den Mittelwagen (ab Übergang vorn), beide Seiten gleich
TUER_B = 1.500                                         # Rahmenbreite; Lichtraum 1,30 m
TUER_O = 3.020
TUER_U, TUER_U_WC = 0.765, 0.570
ROT_H, ROT_N = 0.985, 0.838                            # Unterkante der roten Fläche: vor der Tür, hinter der Tür
Z_SCHUERZE = 0.400
KASTEN_UF = (5.720, 5.900, 10.080, 10.420, 0.270)      # Unterflurkasten: Vorderkante oben/unten, Beginn der dunklen Öffnung (nur rechts, Foto 442 270), Ende, Unterkante des dunklen Gerätekastens (Zeichnung)
Z_KLAPPE, FUGE_UF = 0.974, {1: 7.724, -1: 6.800}         # Oberkante der Klappen, senkrechte Fuge links (Foto 718912) und rechts (Foto 442 270)
RIEGEL = {1: (6.050, 7.656, 7.847, 9.760), -1: (6.190, 6.690, 8.040, 9.930)}          # Verschlüsse der Klappen
Z_KASTEN_O = 0.985                                     # Unterkante des Langträgers über dem Drehgestell
AUSSCHNITT_J = (1.770, 2.250)                          # Ausschnitt über dem Jakobsdrehgestell: halbe Länge oben, unten
FENSTER_H = (1.820, 2.968); FENSTER_N = (1.362, 2.540); F_B = 1.495; F_R = 0.070; F_RAHMEN = 0.060
FENSTER_EW_H, FENSTER_EW_N = [5.440, 7.525, 9.615], [14.215, 16.298, 18.392]
FENSTER_MW = {"W2": [1.860, 6.020, 8.110, 10.200, 12.280, 14.360], "W3": [1.740, 3.820, 7.990, 10.080, 14.240]}          # W2 spiegelbildlich zu W3, ohne WC
WC_GEGEN = 5.905                                       # W3: Fenster gegenüber dem WC, nur rechte Wagenseite; links liegt dort das WC ohne Fenster (Zeichnungen 3442, 8442)
KIPP = {"end": [9.615, 14.215], "W2": [1.860, 14.360], "W3": [1.740, 14.240]}          # Klappflügel (Foto 442 270: 3. hohes und 1. tiefes Fenster)
ANZEIGE = {"end": 7.525, "W2": 8.110, "W3": 7.990}     # Fenster mit Zugzielanzeige im oberen Rand (Zeichnung 442)
RINNE_Z, RINNE_L = 3.055, 1.620
KLAPPE_NOT = {"end": 13.660, "W2": 5.480, "W3": 10.620}          # rote Notentriegelung neben der Tür, z 0,91
NOT_SEITE = {"W1": -1, "W2": 1, "W3": -1, "W4": -1}               # Wagenseite der Notentriegelung (+1 links); Ziffern 7 und (7) in Bild 1 des Einsatzmerkblatts

# ------------------------------------------------------------------ Kopf: Seitenansicht (s, z)
FUGE_SEITE = [(1.457, 2.231), (1.482, 2.150), (1.500, 2.060), (1.505, 1.970), (1.507, 1.878), (1.516, 1.764), (1.533, 1.612), (1.548, 1.495), (1.550, 1.381), (1.543, 1.267), (1.527, 1.115), (1.506, 1.002), (1.482, 0.875), (1.468, 0.752), (1.450, 0.600)]
FUGE_VORN = [(0.945, 2.432), (1.000, 2.430), (1.045, 2.421), (1.085, 2.405), (1.120, 2.383), (1.150, 2.358), (1.172, 2.332), (1.192, 2.300), (1.210, 2.264), (1.227, 2.226), (1.243, 2.190)]
TASCHE = (2.285, 1.370, 2.525, 1.615)
UNTEN_KOPF = [(0.00, 0.600), (1.20, 0.602), (1.50, 0.614), (1.75, 0.632), (1.961, 0.655), (2.190, 0.700), (2.260, 0.743), (2.526, 0.830), (2.760, 0.895), (2.900, 0.898), (4.900, 0.898), (5.150, 0.950), (5.450, 0.985)]
FST_TUER = (2.985, 3.610, 1.005, 3.010)                # Tür zum Führerstand
FST_FENSTER = (3.150, 3.455, 2.250, 2.905)
STANGEN = (2.955, 3.640, 0.985, 2.480)

# ------------------------------------------------------------------ Kopf: Vorderansicht (y, z), linke Hälfte
SCHEIBE_L = [(0.655, 2.226), (0.856, 3.504)]; SCHEIBE_ZM = (2.196, 3.567)
ANZEIGE_FELD = [(0.757, 3.237), (0.777, 3.460)]; SICHT = [(0.608, 2.305), (0.756, 3.193)]
MASKE_L = [(0.655, 2.226), (0.700, 2.236), (0.771, 2.261), (0.850, 2.309), (0.910, 2.370), (0.955, 2.435), (1.000, 2.560), (1.034, 2.700), (1.067, 2.870), (1.096, 3.040), (1.121, 3.220), (1.147, 3.390), (1.172, 3.560)]
SPITZE_KASTEN = [(-0.152, 3.570), (-0.140, 3.640), (-0.124, 3.695), (-0.100, 3.745), (-0.063, 3.780), (0.0, 3.797), (0.063, 3.780), (0.100, 3.745), (0.124, 3.695), (0.140, 3.640), (0.152, 3.570)]
SPITZE_LAMPE = (3.683, 0.106)
LICHT = [(0.645, 2.200), (0.540, 1.730), (0.600, 1.732), (0.660, 1.743), (0.706, 1.760), (0.752, 1.787), (0.797, 1.829), (0.831, 1.883), (0.855, 1.943), (0.875, 2.012), (0.892, 2.075), (0.897, 2.138), (0.880, 2.180), (0.855, 2.203), (0.800, 2.212), (0.720, 2.207)]
LAMPE_O, LAMPE_U = (0.757, 2.089, 0.064), (0.712, 1.878, 0.082)
KLAPPE = [(0.652, 2.222), (0.528, 1.690), (0.505, 1.658), (0.470, 1.648), (0.0, 1.640)]
SCHRAUBE = (0.506, 2.059)
MULDE = [(0.236, 2.215), (0.236, 2.193), (0.195, 2.075), (0.158, 2.038), (0.0, 2.036)]
DB_FELD = (0.203, 1.734, 1.978)
NUMMER = (0.184, 1.477, 1.556)
SCHLITZE = [(0.229, 0.500, 1.575), (0.229, 0.488, 1.511), (0.229, 0.470, 1.448)]; SCHLITZ_H = 0.034
NISCHE = (0.625, 1.394, 0.25)                          # halbe Breite, Oberkante, Tiefe der roten Seitenwände (Foto 442 270: unten offen)
KLEMM = (0.708, 1.055, 0.774, 1.120); S_KLEMM = 0.575   # Aufkletterschutz: y, z; Vorderkante der Rippen
Z_ROT_V, Z_NUT, Z_LEISTE = 0.784, 0.733, 0.600        # helle Stoßleiste: Oberkante, Nut, Unterkante (442 270; bei 442 769 reichte sie 2012 bis 0,49 m)
PFLUG_O, PFLUG_U = (1.255, 0.555), (1.030, 0.215)

# ------------------------------------------------------------------ Dach (s): Lage nach den Zeichnungen 442 / 3442 / 8442, Querschnitt nach Foto 442 270
VERKLEIDUNG = (2.800, 4.880)                           # hellgraue Dachverkleidung neben der Führerstandsklimaanlage
KLIMA_FST = (2.855, 4.850)
GERAET_B, GERAET_ZS, GERAET_BO = 0.880, 3.955, 0.560   # halbe Breite an der Schulter, Schulterhöhe, halbe Breite der Oberseite
STROMRICHTER = {"W1": (4.920, 8.700), "W4": (4.920, 8.700), "W2": (11.550, 15.400)}          # im Endwagen ab Kupplung, im W2 ab Übergang vorn
ZUSATZ = (9.720, 11.020)                               # dunkler Kasten vor dem Klimagerät (Foto 442 270)
KLIMA = {"W1": (11.240, 15.280, 1), "W4": (11.240, 15.280, 1), "W2": (7.000, 11.040, 1), "W3": (13.050, 9.010, -1)}          # glatter Teil zuerst, Lamellenteil zuletzt
STROMABNEHMER = (19.280, 4.000)                        # W1: Fußgelenk (s, z); Knie nach vorn (Zeichnung 8442)
SA_ARME = (1.680, 1.962, 0.290)                        # Unterarm, Oberarm, Wippe hinter dem Fußgelenk
SA_HUB = (0.130, 1.370)                                # Wippenlager über dem Fußgelenk: gesenkt, gehoben (Fahrdraht 5,50 m)
LUFT = (3.150, 4.600)                                  # W3: Drucklufterzeugung
ANTENNEN = {"W4": [17.350], "W2": [2.250], "W3": [2.250, 13.850]}

# ------------------------------------------------------------------ Linien im Netz des Franken-Thüringen-Express: (Linie, Ziel, über, [(Halt, Minute) …])
_NB = [("Fürth (Bay) Hbf", 7), ("Erlangen", 17), ("Forchheim (Oberfr)", 26), ("Hirschaid", 36), ("Bamberg", 44)]
_BN = [("Bamberg", 0), ("Hirschaid", 8), ("Forchheim (Oberfr)", 17), ("Erlangen", 26), ("Fürth (Bay) Hbf", 36), ("Nürnberg Hbf", 45)]
_CS = [("Coburg Nord", 2), ("Dörfles-Esbach", 5), ("Rödental", 8), ("Rödental Mitte", 10), ("Mönchröden", 12), ("Neustadt (b Coburg)", 17), ("Sonneberg (Thür) Hbf", 21)]
_BL = [("Breitengüßbach", 7), ("Zapfendorf", 12), ("Ebensfeld", 17), ("Bad Staffelstein", 21), ("Lichtenfels", 25)]
_LB = [("Bad Staffelstein", 5), ("Ebensfeld", 9), ("Zapfendorf", 14), ("Breitengüßbach", 19), ("Bamberg", 27)]
_LS = [("Küps", 9), ("Kronach", 13), ("Stockheim (Oberfr)", 21), ("Pressig-Rothenkirchen", 25), ("Steinbach am Wald", 35), ("Ludwigsstadt", 47), ("Probstzella", 54), ("Saalfeld (Saale)", 80)]
_ab = lambda hs, m: [(h, z + m) for h, z in hs]
ZIELE = [
    ("RE", "Nürnberg Hbf", "Bamberg - Erlangen", [("Coburg", 0), ("Lichtenfels", 20)] + _ab(_LB, 24) + _ab(_BN[1:], 54)),
    ("RE", "Coburg", "Bamberg - Lichtenfels", _NB + _ab(_BL, 45) + [("Coburg", 96)]),
    ("RE", "Sonneberg (Thür) Hbf", "Lichtenfels - Coburg", _NB + _ab(_BL, 45) + [("Coburg", 96)] + _ab(_CS, 99)),
    ("RE", "Saalfeld (Saale)", "Lichtenfels - Kronach", _NB + _ab(_BL, 45) + _ab(_LS, 72)),
    ("RE", "Würzburg Hbf", "Bamberg - Schweinfurt", _NB + [("Haßfurt", 70), ("Schweinfurt Hbf", 87), ("Würzburg Hbf", 113)]),
    ("RE", "Bamberg", "Erlangen - Forchheim", _NB),
    ("RE", "Lichtenfels", "Bamberg - Zapfendorf", _NB + _ab(_BL, 45)),
    ("RE", "Jena Saalbf", "Kronach - Saalfeld", _NB + _ab(_BL, 45) + _ab(_LS, 72) + [("Rudolstadt (Thür)", 162), ("Jena Paradies", 186), ("Jena Saalbf", 190)]),
    ("RE", "Kronach", "Bamberg - Lichtenfels", _NB + _ab(_BL, 45) + _ab(_LS[:2], 72)),
    ("RB", "Coburg", "Sonneberg - Neustadt", [(h, 21 - m) for h, m in _CS[::-1]][1:] + [("Coburg", 23)]),
    ("", "Nicht einsteigen", "", []), ("", "Sonderzug", "", []), ("", "", "", []),
]


class Wagen:
    """Ein Wagen des Zuges mit seinen Maßen in Wagenkoordinaten."""

    def __init__(self, name, art, mitte, gedreht, nummer):
        self.name, self.art, self.mitte, self.gedreht, self.nummer = name, art, mitte, gedreht, nummer; self.end = art == "end"; self.f = xe if self.end else xm; h = L_FUGE / 2
        self.x0 = xe(L_EW) + h if self.end else -X_ME + h; self.x1 = X_V if self.end else X_ME - h; self.wc = name == "W3"; self.erste = name == "W1"
        self.s_tuer = S_TUER if self.end else TUER_MW[name]; self.tuer_u = TUER_U_WC if self.wc else TUER_U; self.z_ein = Z_EIN_WC if self.wc else Z_EIN

    @property
    def tuer(self): c = self.f(self.s_tuer); return (c - TUER_B / 2, c + TUER_B / 2)

    def fenster(self, side):
        """[(x0, x1, z0, z1, s_mitte)] der Außenmaße mit schwarzem Rahmen."""
        if self.end: q = [(s, FENSTER_H) for s in FENSTER_EW_H] + [(s, FENSTER_N) for s in FENSTER_EW_N]
        else: q = [(s, FENSTER_N) for s in FENSTER_MW[self.name] + ([WC_GEGEN] if self.wc and side < 0 else [])]
        return [(self.f(s) - F_B / 2, self.f(s) + F_B / 2, *z, s) for s, z in sorted(q)]


def wagen(nr=270):
    n = [f"442 {500 + nr}", f"443 {500 + nr}", f"443 {nr}", f"442 {nr}"]; return [Wagen(*w, k) for w, k in zip(WAGEN, n)]
