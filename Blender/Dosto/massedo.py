"""Maße der Doppelstockwagen des RE 19: DBpza 780.1, DABpza 785.2 und Steuerwagen DBpbzfa 766.0.

Wagenlokale Koordinaten in Metern: x nach vorn (am Steuerwagen liegt der Führerstand bei +x), y nach links, z nach oben, z = 0 ist
Schienenoberkante, Ursprung in der Mitte zwischen den Drehzapfen. Quellen: Maßzeichnungen der DB (Mittelwagen und Steuerwagen) und
ein gemeinsamer Ausgleich über zehn Fotos (README). Wo Zeichnung (jüngerer Typ) und Fotos sich unterscheiden, gelten die Fotos."""
import numpy as np

# ------------------------------------------------------------------ Hauptmaße
DREHZAPFEN, ACHSSTAND, R_RAD, SPUR = 20.000, 2.500, 0.460, 1.435
LUEP_M, LUEP_ST = 26.800, 27.270          # Länge über Puffer
X_E, X_WULST, X_PUFFER = 13.200, 13.480, 13.400          # Wagenkasten, Gummiwulst, Puffer am Übergangsende
X_PUFFER_ST = 13.870                      # Puffer vor dem Führerstand
BREIT, HOCH = 1.392, 4.631                # halbe Breite, Höhe

# ------------------------------------------------------------------ Querschnitt (halbe Breite über Höhe)
Z_U, Y_U, Z_KANTE = 0.2275, 1.013, 0.510          # Unterkante der Wanne, Knick zur Seitenwand
Z_BOGEN, R_BOGEN, Z_ROT, Y_ROT = 3.100, 1.653, 4.064, 1.082          # Beginn der Wölbung, Oberkante rot = Knick zum Dach
Z_FIRST, Y_FIRST = 4.586, 0.504           # Knick zur flachen Dachmitte

# ------------------------------------------------------------------ Lackflächen
STREIFEN = (3.013, 3.172)                 # lichtgrauer Streifen (1. Klasse: gelb)
BAND, BAND_T = (0.972, 1.222), (0.767, 1.035)          # lichtgraues Band über den Drehgestellen und zwischen den Türen
STUFE = [(7.970, 1.035), (8.100, 1.222)]  # Oberkante des Bands neben den Türen
WANNE = [(7.975, 0.515), (8.140, 0.767), (8.165, 0.800), (8.215, 0.862), (8.290, 0.924), (8.380, 0.960), (8.480, 0.972)]          # Unterkante der Seitenwand neben dem Drehgestell
ENDE = [(12.985, 0.972), (13.190, 1.222)]          # schräger Abschluss am Wagenende
GELB = (-7.90, 8.05)                      # 1.-Klasse-Streifen am 785, in Blickrichtung von links nach rechts

# ------------------------------------------------------------------ Türen und Fenster (Außenmaß mit Gummirahmen)
TUER = (6.085, 7.620, 0.598, 2.885); TUER_M = 6.852
TFENSTER = (0.340, 1.146, 2.515); TFENSTER_X = 0.354          # Türfenster: Breite, Höhe von/bis, Abstand von der Türmitte
RINNE = (1.720, 2.925)                    # Regenleiste über der Tür: Länge, Höhe
F_R = 0.115
OBEN = [(1.398 * k - 0.600, 1.398 * k + 0.600, 3.225, 4.022) for k in range(-5, 6)]
UNTEN = [(1.398 * (k - 3.5) - 0.622, 1.398 * (k - 3.5) + 0.622, 1.145, 2.055) for k in range(8)]
F_N, F_W, F_X, F_G = (8.830, 9.630), (9.778, 11.030), (11.378, 12.633), (11.443, 12.243)          # schmal, breit, drittes breites (Ecke W), schmal mit Gitter (Ecke G)
Z_F = (2.100, 3.015)
GITTER = (11.440, 12.330, 1.185, 2.045)   # Lüftungsgitter unter dem Fenster der Ecke G
KLAPPE_O, KLAPPE_U = (11.320, 13.015, 1.905, 3.168), (11.302, 13.003, 1.272, 1.845)          # Schaltschrank Ecke C
SCHLITZ = (11.432, 12.890, 2.008, 2.186)
NISCHE = [(7.752, 8.012), (8.354, 8.594)]; Z_NISCHE = (1.165, 1.500)          # Bremsabsperrhähne neben der Tür (rechte Seite vorn)
ANZEIGE = (-0.650, 0.650, 2.500, 2.815); ANZEIGE_FELD = (-0.570, 0.570, 2.565, 2.760)
FUGE_TUER = (5.700, 8.030, 3.128)         # Türmodul: senkrechte Fugen, Oberkante
KLIMA = (9.060, 11.030, 4.170, 4.575); KLIMA_FEIN = (11.205, 12.950, 4.135, 4.510)          # Dachschräge: offene Lamellen, feines Gitter

# ------------------------------------------------------------------ Stirnwand am Übergang (y, z)
Z_STIRN = 1.250; LAMPE = (1.020, 1.965, 0.140); STIRN_TUER = (0.300, 1.300, 3.160)
WULST_Y, WULST_R, WULST_Z = 0.680, 0.140, (1.290, 3.310)

# ------------------------------------------------------------------ Etagen (Zeichnung)
Z_OBEN, Z_UNTEN, Z_EIN, Z_ZWISCHEN = 2.490, 0.440, 0.600, 1.340
Z_DECKE_O, Z_DECKE_Z = 4.516, 3.500

# ------------------------------------------------------------------ Steuerwagen, Führerstandsende
F_ST = (8.720, 9.920), (8.390, 9.590)     # Fenster hinter dem Führerstand: rechts, links
Z_F_ST = (2.160, 3.055)
ST_LINKS = [(4.271, 5.515), (2.873, 4.117), (1.918, 2.720), (-1.155, 0.089), (-2.712, -1.905), (-4.117, -2.873), (-5.515, -4.271)]          # Fenster unten links, das behindertengerechte WC liegt in der Lücke
X_STREIFEN_ST = 10.515                    # hier endet der lichtgraue Streifen am Steuerwagen
X_K = 11.100                              # ab hier ersetzt die Kopffläche das Wagenrohr
KUEHLER = [(10.285, 3.395), (10.930, 3.395), (10.945, 3.975), (10.330, 3.990)]          # Klimagitter des Führerstands (x, z)
KLIMA_ST, KLIMA_FEIN_ST = (9.240, 11.030, 4.170, 4.575), (7.930, 9.000, 4.115, 4.350)          # Dachschräge am Führerstandsende; das feine Gitter gibt es nur links
SCHLITZE_ST = (10.545, 11.040, 2.885, 3.060)          # fünf Lüftungsschlitze am Ende des Streifens
SCHLITZE_WC = (-0.654, -0.407, 2.168, 2.357)          # Abluft des WC links unter der Zugzielanzeige
WC_DOSE = (-1.042, -0.884, 0.915, 1.030); WC_KLAPPEN = [(-1.150, -0.780, 0.625, 0.752), (-1.666, -1.467, 1.240, 1.420), (-1.657, -1.455, 0.795, 0.955)]          # Steckdose, Klappe auf der Schürze, Klappen für Frisch- und Abwasser
TASTER_ROLLI = (8.423, 1.619, 1.247)          # Taster über und unter dem Rollstuhlzeichen (x, z, z)
FUGE_ST = [(11.697, 3.122), (11.860, 3.100), (12.010, 3.020), (12.153, 2.885), (12.290, 2.682), (12.400, 2.447), (12.485, 2.165), (12.555, 1.890), (12.594, 1.600), (12.600, 1.330), (12.575, 1.170), (12.520, 1.060), (12.430, 0.975), (12.310, 0.930)]; X_FUGE_ST = 11.147          # Fuge zwischen Kasten und Kopfmodul: senkrecht vom Dach bis zum Seitenfenster, dann um das Fenster herum nach unten
FENSTER_FST = [(11.146, 3.053), (11.420, 3.053), (11.705, 3.048), (11.860, 3.012), (12.014, 2.909), (12.157, 2.738), (12.287, 2.503), (12.390, 2.156)]; Z_FENSTER_FST = 2.350; TEILUNG_FST = (11.766, 11.857)          # Seitenfenster des Führerstands: Oberkante, hintere untere Ecke, Mittelsteg
Z_SPALT, Z_BAND_K = 1.185, 0.914          # Unterkante des roten Kopfs, Unterkante des lichtgrauen Bands am Kopf
# Frontansicht (halbe Breite, Höhe): Scheibe mit Anzeige, Lampenträger, grauer Rahmen
SCHEIBE = [(0.0, 3.683), (0.500, 3.675), (0.965, 3.657), (0.900, 3.262), (0.747, 2.180)]; TRAEGER = [(0.747, 2.172), (0.712, 1.930), (0.680, 1.858), (0.615, 1.828), (0.300, 1.808), (0.0, 1.800)]
TEILER = (3.207, 3.266)                   # Steg zwischen Anzeige und Frontscheibe
LAMPEN = [(0.569, 2.002, 0.078), (0.374, 2.002, 0.078)]; TRAEGER_FUGE = [(0.264, 2.165), (0.234, 1.812)]
GRAU = [(0.0, 1.574), (0.690, 1.580), (0.745, 1.592), (0.785, 1.630), (0.806, 1.690), (0.838, 1.840), (0.872, 1.980), (0.902, 2.200), (0.936, 2.530), (0.985, 3.100), (1.022, 3.400), (1.043, 3.600), (1.042, 3.730), (1.028, 3.829), (1.018, 3.918)]          # rot/grau in der Frontansicht
GRAU_O = [(12.300, 3.918), (12.189, 3.968), (11.950, 4.012), (11.500, 4.042), (11.100, 4.052)]          # rot/grau in der Seitenansicht (x, z)
DACHLAMPE = [(0.146, 4.018), (0.126, 3.880), (0.097, 3.765)]; DACHLAMPE_M = (3.893, 0.072)
WISCHER = (-0.02, 1.945, 0.490, 2.645, 0.375)          # Drehpunkt (y, z), Gelenk des Blatts in Ruhe (y, z), halbe Blattlänge
DB_FRONT = (1.437, 0.202)                 # Höhe der Mitte, Höhe des Zeichens
MULDE = (0.560, 1.262)                    # Einbuchtung in der roten Unterkante über der Kupplung: halbe Breite, Höhe
PUFFER_ST = (0.900, 1.010)
# Silhouette des Kopfs in Wagenmitte (x, z), Rücksprung zur Seite, Halbachsen der gerundeten Ecke (Tiefe a, Breite b)
BUG = [(11.200, 4.631), (11.420, 4.612), (11.560, 4.556), (11.700, 4.480), (12.022, 4.289), (12.337, 4.041), (12.685, 3.638), (12.960, 3.222), (13.165, 2.832), (13.334, 2.396), (13.424, 1.960), (13.450, 1.624), (13.440, 1.200), (13.415, 0.940), (13.300, 0.600), (13.150, 0.230)]
BUG_Z = [0.23, 1.20, 1.50, 1.83, 2.20, 2.70, 3.25, 3.65, 4.05, 4.35, 4.631]; SAG = [0.0, 0.0, 0.010, 0.050, 0.090, 0.090, 0.060, 0.030, 0.020, 0.010, 0.0]
RUND_Z = [0.23, 1.20, 1.80, 2.40, 3.00, 3.60, 4.05, 4.30, 4.50, 4.586, 4.631]; RUND_A = [1.00, 1.04, 1.08, 1.06, 1.36, 1.55, 1.200, 0.880, 0.500, 0.380, 0.300]; RUND_B = [0.62, 0.62, 0.555, 0.555, 0.49, 0.29, 0.260, 0.210, 0.150, 0.120, 0.050]


def halb(z):
    """Halbe Wagenbreite in der Höhe z (Kanten scharf; gerundet in flaechendo)."""
    z = np.asarray(z, float); u = Y_U + (z - Z_U) / (Z_KANTE - Z_U) * (BREIT - Y_U); b = BREIT - R_BOGEN + np.sqrt(np.maximum(R_BOGEN ** 2 - (np.clip(z, Z_BOGEN, Z_ROT) - Z_BOGEN) ** 2, 0)); s = Y_ROT + (z - Z_ROT) / (Z_FIRST - Z_ROT) * (Y_FIRST - Y_ROT)
    return np.where(z < Z_KANTE, u, np.where(z <= Z_BOGEN, BREIT, np.where(z <= Z_ROT, b, s)))


# ------------------------------------------------------------------ Wagen des Zuges
BAUART = {"780.1": "DBpza", "785.2": "DABpza", "766.0": "DBpbzfa"}


class Wagen:
    """Ein Wagen: Bauart, Nummer und die Lage aller Öffnungen in der Seitenwand. side = +1 links (y > 0), -1 rechts."""

    def __init__(self, typ, nummer, mitte=0.0, gedreht=False, letzter=False):
        self.typ, self.nummer, self.mitte, self.gedreht, self.letzter = typ, nummer, mitte, gedreht, letzter; self.steuer = typ == "766.0"; self.bauart = BAUART[typ]; self.erste = typ == "785.2"

    def ecke(self, side, e):
        """Ausführung der Wagenecke: C Schaltschrank, G Fenster mit Lüftungsgitter, W drittes breites Fenster, S Führerstand."""
        if self.steuer and e > 0: return "S"
        return {(1, 1): "G", (1, -1): "C", (-1, 1): "W", (-1, -1): "G"}[side, e]

    def fenster(self, side):
        """[(x0, x1, z0, z1, Art)]: oben, unten, zwischen; Art n = Notausstieg mit Einschlagpunkt."""
        out = [q + ("n" if k in (1, 5, 9) else "f",) for k, q in enumerate(OBEN)]
        unten = [(a, b, UNTEN[0][2], UNTEN[0][3]) for a, b in ST_LINKS] if self.steuer and side > 0 else UNTEN; out += [q + ("n" if q[1] - q[0] > 1 and k in (1, len(unten) - 2) else "f",) for k, q in enumerate(unten)]
        for e in (1, -1):
            c = self.ecke(side, e); s = lambda q: tuple(sorted((e * q[0], e * q[1])))
            if c == "S": out.append(F_ST[0 if side < 0 else 1] + Z_F_ST + ("f",)); continue
            out += [s(F_N) + Z_F + ("f",), s(F_W) + Z_F + ("n" if c != "W" else "f",)]
            if c == "W": out.append(s(F_X) + Z_F + ("n",))
            if c == "G": out.append(s(F_G) + Z_F + ("f",))
        return out

    def tueren(self): return [TUER[:2], (-TUER[1], -TUER[0])]

    def nischen(self, side): return [q + Z_NISCHE for q in NISCHE] if side < 0 else []


def zug(doppel=False):
    """Reihung des RE 19 hinter der Lok; mitte = x im Zug mit der Lokpufferebene bei 0, nach hinten negativ. Mit Steuerwagen vier Doppelstockwagen,
    doppel = zwischen zwei Loks fünf ohne Steuerwagen."""
    W, x = [], 0.0; R = [("785.2", "50 80 36-81 031"), ("780.1", "50 80 26-81 084"), ("780.1", "50 80 26-81 091")] + ([("780.1", "50 80 26-81 097"), ("780.1", "50 80 26-81 088")] if doppel else [("766.0", "50 80 86-81 043")])
    for typ, nr in R:
        st = typ == "766.0"; vorn = X_PUFFER; W.append(Wagen(typ, mit_pruefziffer(nr), x - vorn, st, len(W) == len(R) - 1)); x -= LUEP_ST if st else LUEP_M
    return W, -x


def mit_pruefziffer(nr):
    """UIC-Nummer mit Prüfziffer (Verfahren nach Luhn)."""
    z = [int(c) for c in nr if c.isdigit()]; s = sum(sum(divmod(d * (2 if i % 2 == 0 else 1), 10)) for i, d in enumerate(z)); return f"{nr}-{(10 - s % 10) % 10}"
