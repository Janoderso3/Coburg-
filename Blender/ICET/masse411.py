"""Maße des ICE T, Baureihe 411, 2. Bauserie, siebenteilig (Tz 1176 „Coburg“).

Quellen: Zeichnungen und Sitzplan im DB-Fahrzeuglexikon (411.0 und 411.1 maßstäblich, Grundriss aller sieben Wagen), DB-Pressefotos.
Wagenkoordinaten: x nach vorn (zum Wagen 411.0), y nach links, z über Schienenoberkante, Ursprung mitten zwischen den Drehzapfen.
Endwagen: s = Abstand hinter der Bugspitze, x = X_N - s;  Mittelwagen: x aus dem Grundriss."""
import numpy as np

L_EW, L_MW, SPALT = 27.45, 25.90, 0.203                # Wagenlängen, halber Abstand der Kästen
X_N = 14.56                                            # Bugspitze im Endwagen
DZ, ACHSSTAND, R_RAD = 19.0, 2.70, 0.445
LAENGE = 2 * L_EW + 5 * L_MW
S_ENDE = L_EW - SPALT
X_MW = L_MW / 2 - SPALT                                # halbe Kastenlänge Mittelwagen


def xe(s): return X_N - np.asarray(s, float) if np.ndim(s) else X_N - s


# --------------------------------------------------------------- Höhen
Z_NAHT = 3.539                                         # Dachnaht
Z_UK = 1.012                                           # Unterkante Seitenwand an den Drehgestellen
Z_FUGE = (0.915, 0.972)                                # Fuge zwischen Seitenwand und Schürze
Z_KNICK = 0.690                                        # Schürze: oben hell, darunter dunkler
Z_BAUCH = 0.330
BAND = (1.961, 2.761)
GLAS = (1.986, 2.736)
STREIF = (1.506, 1.756)
FB = 1.250                                             # Fußboden
Z_TUER_U, Z_TUER_O = 0.932, 3.462                      # Türöffnung
Z_TRITT = 0.930                                        # Schwelle
F_B = 1.440                                            # Fensterbreite (Scheibe mit schwarzem Druckrand)
SICHT = (2.025, 2.655)                                 # durchsichtiger Teil der Scheibe (Foto DB169069)
F_RAND = 0.095                                         # Druckrand links und rechts
OVAL = (0.300, 0.500, 2.350)                           # Türfenster: Halbachsen des Glases, Mittenhöhe
Z_TRITTKLAPPE = (0.530, 0.915)                         # Trittklappe unter der Tür
S_KANTE = 27.037                                       # Fuge vor dem Endrahmen
X_KANTE = 12.950 - 0.419                               # dasselbe im Mittelwagen
WANNE_DACH = (21.502, 26.853, 3.640, 3.500)            # Stromabnehmermulde: s vorn/hinten, Oberkante der Flanken, Boden

# --------------------------------------------------------------- Kopf (Endwagen), Umrisse aus den Fotos
SCHEIBE = [(0.0, 2.084), (0.215, 2.084), (0.330, 2.090), (0.428, 2.100), (0.525, 2.119), (0.607, 2.145), (0.675, 2.180), (0.730, 2.222), (0.777, 2.270), (0.817, 2.321), (0.851, 2.375), (0.880, 2.438), (0.897, 2.500), (0.910, 2.567), (0.921, 2.630), (0.930, 2.693), (0.938, 2.755), (0.945, 2.817), (0.957, 2.936), (0.966, 3.047), (0.968, 3.110), (0.955, 3.165), (0.930, 3.212), (0.881, 3.262), (0.820, 3.302), (0.740, 3.340), (0.647, 3.373), (0.530, 3.406), (0.413, 3.432), (0.300, 3.450), (0.199, 3.461), (0.100, 3.4655), (0.0, 3.467)]
SCHEIBE_STEG = [(0.0, 3.118), (0.300, 3.112), (0.600, 3.075), (0.800, 3.020), (0.962, 2.945)]          # gebogener Steg unter dem getönten Oberteil
SPITZE = [(0.155, 3.506), (0.120, 3.508), (0.064, 3.511), (0.0, 3.512), (0.0, 3.777), (0.064, 3.775), (0.120, 3.772), (0.155, 3.770)]
LICHT = [(0.606, 1.822), (0.714, 1.866), (0.761, 1.875), (0.806, 1.878), (0.852, 1.878), (0.842, 1.831), (0.820, 1.716), (0.795, 1.592), (0.768, 1.464), (0.754, 1.398), (0.706, 1.418), (0.654, 1.432), (0.594, 1.446), (0.532, 1.457)]
GITTER = [(0.532, 1.457), (0.484, 1.464), (0.440, 1.469), (0.500, 1.763), (0.507, 1.777), (0.521, 1.788), (0.606, 1.822)]
LAMPEN = [(0.692, 1.740, 0.066), (0.660, 1.600, 0.068)]          # Mitte (y, z) und Halbmesser
LAMPE_O = (3.621, 0.066)
KLAPPE = [(0.0, 1.470), (0.208, 1.467), (0.329, 1.463), (0.451, 1.454), (0.565, 1.441), (0.668, 1.418), (0.733, 1.394), (0.785, 1.355), (0.817, 1.310), (0.838, 1.262), (0.848, 1.205), (0.852, 1.150), (0.853, 1.097), (0.848, 0.978), (0.830, 0.857), (0.803, 0.785), (0.768, 0.722), (0.701, 0.652), (0.640, 0.610), (0.560, 0.568), (0.483, 0.543), (0.363, 0.519), (0.240, 0.507), (0.115, 0.503), (0.0, 0.502)]
BANDSPITZE_O = [(1.330, 1.905), (1.552, 2.053), (1.795, 2.187), (2.039, 2.311), (2.292, 2.418), (2.555, 2.512), (2.826, 2.596), (3.107, 2.664), (3.391, 2.715), (3.684, 2.748), (3.900, 2.7605), (4.150, 2.761)]
BANDSPITZE_U = [(1.361, 1.857), (1.618, 1.890), (1.881, 1.913), (2.146, 1.933), (2.410, 1.947), (2.677, 1.957), (3.081, 1.961), (4.150, 1.961)]
STREIFEN_O = [(1.017, 1.663), (1.311, 1.686), (1.601, 1.705), (1.894, 1.719), (2.191, 1.731), (2.490, 1.742), (2.792, 1.749), (3.096, 1.753), (3.400, 1.756), (4.249, 1.756)]
STREIFEN_U = [(0.828, 1.475), (1.134, 1.479), (1.446, 1.484), (1.762, 1.490), (2.082, 1.494), (2.407, 1.498), (2.735, 1.502), (3.063, 1.504), (3.391, 1.506), (4.262, 1.506)]
KOPFFENSTER = dict(dreieck=1.735, steg1=((1.673, 2.104), (1.801, 1.915)), steg2=((2.465, 2.462), (2.747, 1.963)), klapp=(3.060, 3.788))
BUG_UNTEN = [(1.900, 0.10), (1.972, 0.397), (2.294, 0.397), (2.338, 0.460), (2.391, 0.527), (2.466, 0.607), (2.561, 0.694), (2.675, 0.778), (2.801, 0.851), (2.923, 0.910), (3.033, 0.956), (3.122, 0.987), (3.203, Z_UK)]
MULDE = (0.724, 3.06, 0.884, 0.973)
KAPPEN = [(0.738, 1.053), (1.171, 1.054), (1.605, 1.053), (2.040, 1.053), (2.475, 1.053), (2.910, 1.056)]
PFLUG = (0.690, 2.220, 0.323, 0.500)
STUTZEN = (0.060, 0.808, 0.060)                        # Loch in der linken Klappenhälfte für die Spitze des Führungshorns

# --------------------------------------------------------------- Drehgestellausschnitte und Schürzen
S_BAUCH = (7.058, 22.055)                              # Unterflurwanne des Endwagens
ENDW_ECKE = [(6.823, Z_UK), (6.900, 1.003), (6.963, 0.983), (7.034, 0.927), (7.058, 0.837)]
LEISTE_S = ((4.074, 6.277), (22.835, 25.038))          # vorstehende Leisten über den Drehgestellen
S_SCHUERZE_H = (26.035, 27.165)                        # Schürzenstück am hinteren Wagenende
STOESSE_EW = (10.323, 11.609, 12.279, 13.193, 13.915, 15.437, 16.962, 17.879, 19.157, 20.456, 21.253)
LUEFTER_EW = ((10.401, 11.553, 0), (12.350, 13.047, 1), (13.952, 15.401, 0), (15.472, 16.268, 1), (19.299, 20.059, 0))
# Mittelwagen in x (Zeichnung 411.1, x = 12,95 - s')
BAUCH_MW = (-7.494, 7.490)
STOESSE_MW = (4.109, 3.701, 2.778, 1.819, 0.818, -0.122, -0.690, -1.042, -1.410, -2.766, -3.444, -5.10, -6.40)
LUEFTER_MW = ((4.444, 5.087, 0), (-2.503, -2.123, 1), (-4.206, -3.791, 0), (-6.30, -5.35, 0))


class Wagen:
    """Ein Wagen des Zuges. tueren = [(x, Breite, Seiten, Schieberichtung)], fenster(side) = [(x Mitte, Breite)]."""

    def __init__(self, name, reihe, art, klasse, tueren, fen_l, fen_r, band_l, band_r, anzeigen, wagen_nr):
        self.name, self.reihe, self.art, self.klasse, self.tueren, self._f, self._b, self.anzeigen, self.wagen_nr = name, reihe, art, klasse, tueren, {1: fen_l, -1: fen_r}, {1: band_l, -1: band_r}, anzeigen, wagen_nr
        self.end = art == "end"; self.gedreht = False; self.mitte = 0.0
        self.x0, self.x1 = (-(S_ENDE - X_N), X_N) if self.end else (-X_MW, X_MW)
        self.bauch = (xe(S_BAUCH[1]), xe(S_BAUCH[0])) if self.end else BAUCH_MW

    def fenster(self, side): return self._f[side]
    def band(self, side): return self._b[side]
    def tuer(self, side): return [t for t in self.tueren if side in t[2]]


def _e(l): return [(xe(s), b) for s, b in l]


def wagen(tz=1176):
    n = tz - 1100; nr = lambda k: f"5411 {k}{n:02d}"; B = F_B; beide = (1, -1); W = []
    f0 = _e([(5.611, B), (10.079, B), (12.117, B), (14.155, B), (15.974, 0.999), (17.992, B), (20.230, B), (22.469, B)]); f5 = _e([(5.612, B), (10.091, B), (12.128, B), (14.167, B), (16.435, B), (18.471, B), (20.511, B), (22.547, B)])
    be = [(xe(26.93), xe(8.794)), (xe(7.292), xe(4.0))]
    W.append(Wagen("W1", nr(0), "end", (1,), [(xe(8.045), 1.050, beide, 1)], f0, f0, be, be, [xe(11.098)], 28))
    fm = [(-9.795, B), (-7.759, B), (-5.719, B), (-3.682, B), (-1.646, B), (0.394, B), (2.430, B), (4.470, B)]; bm = [(-11.096, 5.767), (7.260, 12.400)]
    W.append(Wagen("W2", nr(1), "mitte", (1, 2), [(6.512, 1.040, beide, 1), (-11.786, 1.008, beide, 1)], fm, fm, bm, bm, [3.434, -8.777], 27))
    l2 = [(-9.941, B), (-8.227, 0.826), (-6.171, B), (-4.135, B), (-2.095, B), (-0.059, B), (4.154, B), (6.194, B), (8.231, B), (10.270, B)]; r2 = [(-9.941, B), (-8.227, 0.826), (-6.171, B), (4.154, B), (6.194, B), (8.231, B), (10.270, B)]
    W.append(Wagen("W3", nr(2), "rest", (2,), [(2.388, 0.924, (1,), 1), (1.906, 0.989, (-1,), -1)], l2, r2, [(-12.400, 1.780), (2.990, 12.400)], [(-12.400, -5.330), (2.560, 12.400)], [], 26))
    fg = [(-a, b) for a, b in fm[::-1]]; bg = [(-b, -a) for a, b in bm[::-1]]; td = [(-6.512, 1.040, beide, -1), (11.786, 1.008, beide, -1)]
    W.append(Wagen("W4", nr(8), "mitte", (2,), td, fg, [(-8.556, B)] + fg, bg, bg, [-3.455, 8.775], 24))
    W.append(Wagen("W5", nr(7), "mitte", (2,), td, [(-8.426, 1.030)] + fg, [(-8.426, 1.030)] + fg, bg, bg, [-3.455, 8.775], 23))
    W.append(Wagen("W6", nr(6), "mitte", (2,), td, fg, [(-8.553, B)] + fg, bg, bg, [-3.455, 8.775], 22))
    W.append(Wagen("W7", nr(5), "end", (2,), [(xe(8.045), 1.050, beide, 1)], f5, f5, be, be, [xe(11.109)], 21)); W[-1].gedreht = True
    x = LAENGE / 2 - X_N; W[0].mitte = x
    for i in range(1, 6): W[i].mitte = LAENGE / 2 - L_EW - (i - 0.5) * L_MW
    W[6].mitte = -(LAENGE / 2 - X_N); return W


# Streifen (Vorbild: heutiges Aussehen mit grünem Bugteil); Endwagen in s, Mittelwagen in x
STREIFEN_EW = dict(vorn=(3.987, 4.255), kopf=(5.854, 12.840), schild=(13.500, 17.020), luecke=(17.020, 17.750), rot=(17.750, S_KANTE))
DB_EW = (12.840, 13.432)                               # Feld mit dem DB-Zeichen
DB_MW = {"W2": (1.395, -6.930), "W3": (9.240, -9.400), "W4": (6.930, -1.395), "W5": (6.930, -1.395), "W6": (6.930, -1.395)}          # x links, rechts (Zeichnung, Fotos DB169069 und DB175478)
RESTAURANT_L = (-3.475, -0.805)                        # Lücke im linken Streifen des 411.2 für „BordRestaurant“
ICE_S = (4.411, 5.757, 1.180, 1.820)                   # Schriftzug ICE am Endwagen
LAMELLEN_EW = (23.400, 23.900)                         # Lüftungsgitter im Glasband
GELB_EW = (8.644, 8.744, 2.780, 3.440)                 # gelber Streifen der 1. Klasse neben der Tür
TASTER = 0.155                                         # Abstand des Tasterfelds von der Türkante (Türmitte + halbe Breite + …)


UEBERGAENGE = [LAENGE / 2 - L_EW - i * L_MW for i in range(6)]          # Mitte der Wagenübergänge
