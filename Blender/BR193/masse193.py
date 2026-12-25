"""Maße der Siemens Vectron BR 193 in Metern. Ursprung: Lokmitte auf Schienenoberkante, x zum Führerstand 1, y nach links, z nach oben.

Quellen: Maßzeichnung und Grundriss im Einsatzmerkblatt 193/X4E (11/2013), Siemens-Datenblätter, dazu ein rechtwinkliges Seitenbild
und Fotos mit zurückgerechnetem Kamerastandort (193 300, 193 802, X4 E-642). Der Bug ist an beiden Enden gleich (halbe Drehung)."""
import numpy as np

LAENGE = 18.980                                        # über Puffer
DREHZAPFEN = 4.750                                     # halber Drehzapfenabstand (9,50 m)
RADSTAND = 3.000
R_RAD = 0.625                                          # Raddurchmesser 1.250 mm neu
Z_PUFFER, Y_PUFFER, X_PUFFER = 1.060, 0.875, LAENGE / 2

# ------------------------------------------------------------------ Kasten
Y_WAND = 1.480                                         # halbe Breite des Maschinenraums
X_STOSS = 5.910                                        # Stoß Maschinenraum/Führerraum; ab hier läuft der Kasten zum Bug hin schmaler zu
X_KOPF = 7.970                                         # Fuge vor dem GFK-Bug
EINZUG = (1.480 - 1.372) / (X_KOPF - X_STOSS)
Z_RAHMEN_U, Z_RAHMEN_O = 1.015, 1.460                  # Langträger, zugleich Farbtrennung
Z_WAND = 3.300                                         # Oberkante der Führerraumwand
Z_LEISTE = (3.260, 3.330)                              # Schraubleiste unter den Dachteilen
TUER = (6.395, 7.045, 1.590, 3.260)                    # Führerraumtür x0, x1, z0, z1
TUERFENSTER = (6.470, 6.950, 2.550, 3.165)
STANGEN = (6.345, 7.095, 1.180, 2.905)                 # Griffstangen neben der Tür: x, x, z unten, z oben
KAMERA = (6.100, 3.035, 0.078)                         # Rückspiegelkamera
TRITTFENSTER = (6.540, 6.890, 1.150, 1.330)            # Öffnung im Langträger über der Leiter

# ------------------------------------------------------------------ Bug: Mittelschnitt (x, z) von der Dachfuge bis zur Unterkante
BUG = np.array([(7.970, 3.875), (8.100, 3.840), (8.200, 3.800), (8.300, 3.742), (8.400, 3.662), (8.500, 3.566), (8.600, 3.450), (8.700, 3.304), (8.800, 3.115), (8.900, 2.905), (9.000, 2.680), (9.060, 2.530), (9.096, 2.430), (9.113, 2.370), (9.120, 2.335)])
FRONT_X = np.array([(1.370, 8.983), (1.650, 9.029), (1.950, 9.074), (2.283, 9.118), (2.335, 9.120), (4.0, 9.120)])          # Vorderkante des Unterteils über z
R_QUER = 5.250                                         # Wölbung von Scheibe und Front im Grundriss
Y_ECKE = 0.950                                         # hier beginnt die Eckrundung des Unterteils
Z_KNICK = 2.335                                        # umlaufende Kante zwischen Unterteil und Scheibenpartie
KANTE_O = np.array([(7.970, 1.100), (8.200, 1.085), (8.480, 1.066), (8.700, 1.056), (8.980, 1.048), (9.020, 1.046)])          # Obere Fasenkante: halbe Breite über x
KANTE_U = np.array([(7.970, 3.302), (8.040, 3.300), (8.100, 3.286), (8.250, 3.203), (8.400, 3.052), (8.550, 2.848), (8.700, 2.612), (8.800, 2.452), (8.850, 2.392), (8.900, 2.357), (8.950, 2.341), (9.000, 2.336), (9.020, 2.335)])          # untere Fasenkante (x, z)
Z_BUG_U = 1.375                                        # Unterkante des Bugs

# Front (y, z) in der Stirnansicht
SCHEIBE = [(1.045, 2.520), (1.062, 3.462)]             # Außenecken des schwarzen Scheibenrands
GLAS = [(0.050, 2.553), (0.990, 2.555), (1.012, 3.396), (0.050, 3.406)]
TAFEL = [(1.030, 2.283), (0.958, 1.405)]               # Außenkante der Frontklappe oben, unten
LATTEN = [(1.989, 1.955, 1.922, 1.891), (1.843, 1.797, 1.795, 1.752), (1.684, 1.638, 1.659, 1.613), (1.522, 1.478, 1.522, 1.477)]          # Lüftungsspalte: außen oben/unten, innen oben/unten
V_KANTE = [(0.258, 1.880), (0.146, 1.400)]             # Rand des Mittelstücks
DACHLICHT = [(0.255, 8.585), (0.258, 8.250)]           # Glas des dritten Spitzenlichts: halbe Breite, x

# ------------------------------------------------------------------ Dach
Y_DACH, Y_LEISTE = 1.236, 1.425                        # Oberkante und Fuß der Dachfase im Maschinenraum
Z_DACH_A, Z_DACH_M = 3.670, 3.750                      # Dachteile außen und mitte
X_DACH_M = 1.895                                       # Stoß der Dachteile
Z_FST_DACH, Y_FST_DACH = 3.780, 1.115                  # Fasenkante des Führerraumdachs
Z_FST_MITTE = 3.812                                    # abgesenktes Mittelfeld
Z_MAX = 4.248
