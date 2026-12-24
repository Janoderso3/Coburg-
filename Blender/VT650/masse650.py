"""Maße des Stadler Regio-Shuttle RS1, VT 650 der agilis (95 80 0650 720-5 D-AGIL „Coburg“).

Wagenkoordinaten (Meter): x längs ab Wagenmitte, y quer, z über Schienenoberkante. y < 0 ist die Seite mit dem Mehrzweckbereich
(in der Herstellerzeichnung vorn), y > 0 die Seite mit dem WC. Alle Zahlen sind aus der Seiten-, Stirn- und Grundrisszeichnung im
Stadler-Datenblatt „Regio-Shuttle RS1 Vogtlandbahn“ abgegriffen (geeicht an Kastenlänge, Achsstand, Raddurchmesser und Wagenbreite) und an
Fotos der agilis-Wagen 650 725 und 650 728 geprüft.
Der Wagen ist drehsymmetrisch: das Ende bei -x entsteht aus dem Ende bei +x durch eine halbe Drehung um die Hochachse. Die Bauteile der
Wagenenden werden deshalb einmal für +x gebaut und zweimal eingesetzt.
"""
import numpy as np

# ------------------------------------------------------------------ Hauptmaße
LAENGE, KASTEN, BREITE, HOEHE = 25.500, 24.460, 2.903, 4.041
DREHZAPFEN, RADSTAND, R_RAD, SPUR = 8.552, 1.800, 0.385, 1.435          # halber Drehzapfenabstand 17,104 m laut Zeichnung (Datenblatt 17,1 m)
X_PUFFER = LAENGE / 2
Z_NF, Z_HF, Z_POD, Z_FST = 0.597, 0.998, 1.163, 1.328                    # Fußböden: Niederflur, Hochflur, Podest vor dem Führerstand, Führerstand
X_NF = 6.310                                                             # Niederflur reicht von -6,31 bis +6,31
STUFEN = [(6.310, 0.732), (6.543, 0.866), (6.772, 0.998)]                # Vorderkante, Höhe der Stufen zum Hochflur
X_HF, X_POD = 9.742, 9.940                                               # Ende des Hochflurs, Ende des Podests

# ------------------------------------------------------------------ Kopf
KOPF_PROFIL = [(12.143, 0.163), (12.188, 0.314), (12.210, 0.600), (12.225, 0.768), (12.230, 0.892), (12.230, 1.011), (12.221, 1.259), (12.207, 1.474), (12.180, 1.658), (12.138, 1.887), (12.115, 1.997), (12.079, 2.162), (12.056, 2.249),
               (11.992, 2.451), (11.950, 2.570), (11.895, 2.713), (11.859, 2.795), (11.822, 2.882), (11.739, 3.047), (11.684, 3.153), (11.648, 3.212), (11.519, 3.433), (11.455, 3.515), (11.423, 3.547),
               (11.350, 3.602), (11.244, 3.657), (11.200, 3.680), (11.070, 3.703), (10.300, 3.703)]          # Mittelschnitt (x, z)
KOPF_KANTE = [(0.300, 1.100), (0.768, 1.120), (0.943, 1.117), (1.117, 1.117), (1.296, 1.121), (1.644, 1.139), (1.823, 1.153), (1.997, 1.167), (2.172, 1.190), (2.369, 1.217), (2.566, 1.240), (2.763, 1.260),
              (2.960, 1.277), (3.157, 1.289), (3.355, 1.296), (3.552, 1.300)]                               # Beginn der Eckrundung in der Stirnansicht (z, |y|)
X_STOSS = 10.6065; FUGE = 0.019                                          # Stoß Kopf / Wagenkasten, Breite der Gummifuge
Z_FUGE_U = 0.765                                                         # waagerechte Fuge über der Schürze
SCHEIBE = [(1.0645, 1.800), (1.0820, 1.818), (1.1960, 3.352), (1.1880, 3.372), (0.980, 3.391), (0.587, 3.419), (0.392, 3.428), (0.0, 3.437)]          # Frontscheibe (|y|, z)
SICHT = [(1.0320, 1.850), (1.1330, 3.140)]                               # klarer Teil der Scheibe unten/oben
FRONT_U, FRONT_R = 1.392, 0.085                                          # Unterkante und Eckradius des gelbgrünen Frontfelds
SPITZE = (3.310, 0.085)                                                  # Spitzenlicht oben hinter der Scheibe: z, Halbmesser
ANZEIGE = (0.605, 1.880, 2.077); ANZEIGE_LED = (0.580, 1.897, 2.057); ANZEIGE_KASTEN = (0.650, 1.855, 2.105)
ANZEIGE_SEITE = [(8.4725, 2.483), (2.885, 2.325)]                        # Seitenanzeigen hinter den Trapezfenstern: |x|, z (Ende links, Mitte rechts von außen; Foto 650 728)
LAMPE = (0.9185, 1.620, 0.116, 0.086)                                    # runde Leuchte: |y|, z, Außen- und Glashalbmesser
FERN = (0.8265, 1.007, 1.405, 1.510)                                     # rechteckiger Scheinwerfer darunter: |y| innen/außen, z
GITTER_V = (-0.677, -0.218, 1.493, 1.672)                                # Lüftungsgitter: Lage vom Betrachter aus links der Mitte
NISCHE = (0.713, 0.768, 1.387, 0.045)                                    # Kuppelnische: halbe Breite, z unten/oben, Eckradius
PUFFER = (0.713, 1.105, 0.848, 1.240)                                    # Pufferkasten: |y| innen/außen, z
WISCHER = (1.677, 0.950, 2.665)                                          # Drehpunkt z, Blattspitze |y| und z (vom Betrachter aus rechts)
FST_FENSTER = [(10.795, 2.327), (11.590, 2.327), (11.593, 2.334), (11.515, 2.520), (11.473, 2.612), (11.382, 2.791), (11.230, 3.057), (11.207, 3.082), (11.162, 3.107), (10.795, 3.107)]
FST_PFOSTEN = (11.398, 11.436)                                           # Pfosten zwischen Dreieck und Schiebefenster (Foto; die Zeichnung zeigt ihn 8 cm weiter hinten)
KOPF_SCHILD = (10.780, 10.860, 1.430, 1.540)                             # kleiner Kasten (Notruf-/Schlüsselschalter) auf der Kopfseite
SCHUERZE_X = 11.8585                                                     # senkrechte Fuge der Kopfschürze
SCHUERZE_Z = 0.3205                                                      # gerade Unterkante der Kopfschürze
KUEHLER = (10.685, 11.780, 0.440, 0.725)                                 # Kühlergitter in der Kopfschürze (rechtes Wagenende von außen gesehen)

# ------------------------------------------------------------------ Kastenquerschnitt
B = 1.4515
Y_TRAUF, Z_TRAUF, Z_DACH, R_DACH = 1.300, 3.552, 3.703, 5.70

# ------------------------------------------------------------------ Seitenwand (|x|)
FUGEN = [10.6065, 6.934, 4.3885]                                         # Mitte der schwarzen Fugen, laufen über das Dach
FUGE_B = 0.016
BAND_E, BAND_M = (1.5525, 2.6525), (1.3925, 2.4940)                      # schwarzes Fensterband im Wagenende und in der Mitte
Z_UNTEN_M, Z_UNTEN_E = 0.425, 0.655                                      # Unterkante der Mitte, des Streifens über dem Drehgestell
SCHUERZE_E = (8.015, 10.063)                                             # Streifen über dem Drehgestell; davor die schräge Schürze bis 6,942 / 0,492
FENSTER_E = [((9.455, 2.648), (8.905, 1.557)), ((7.490, 2.648), (8.035, 1.557))]          # Scheibenstöße im Wagenende (oben, unten)
X_BAND_E = (6.944, 10.000)
KIPP_E, KIPP_M = (2.410, 2.608), (2.250, 2.446)                          # Klappflügel: Unter- und Oberkante
STOESSE_M = [((3.870, 2.490), (3.322, 1.397)), ((1.901, 2.490), (2.4475, 1.397)), ((0.9825, 2.490), (0.4375, 1.397))]          # Scheibenstöße in der Mitte, spiegelbildlich
PFOSTEN = 0.170                                                          # Breite der schrägen Pfosten hinter dem Glas
JALOUSIE = (10.090, 10.510, [(1.600, 2.295), (2.385, 2.585)])            # Lüftungsjalousien im Fensterband (nur linkes Wagenende von außen)
SCHALTKASTEN = (9.710, 9.920, 1.585, 1.797)                              # schwarzer Kasten unten im Band, beide Enden
TUER_C, TUER_B = 5.660, 1.632                                            # Türmitte, Breite beider Blätter
TUER_Z = (0.492, 2.850); TUER_RAHMEN = 0.026
TUER_FENSTER = (0.2130, 0.6240, 1.020, 2.488)                            # Fenster ab Türmitte, z
TUER_DICHTUNG = 0.078
RINNE = (2.920, 2.960)
Z_FELD = 1.117                                                           # kleine Fuge zwischen Tür und Wagenende
GITTER_O = [(7.450, 8.372), (2.947, 3.873)]; GITTER_OZ = (2.785, 3.015)  # Lüftungsgitter oben (von außen gesehen links)
LAUTSPRECHER = ([9.086, 0.0], 2.900, 0.138)
KLAPPE_M = (3.238, 4.195, 0.557, 0.869)                                  # Klappe in der Mitte, bei +x auf beiden Seiten
SCHLUESSEL = [(7.217, 7.307, 1.075, 1.205), (7.213, 7.312, 1.290, 1.392)]
RUNDE = [(9.600, 0.875), (7.250, 0.875)]                                 # runde Verschlüsse (Einfüllstutzen) in der Wand
MELDER = (8.255, 8.355, 0.662, 0.723)

# ------------------------------------------------------------------ Dach
KLIMA = (4.393, 7.692, 4.575, 7.537, 1.080, 0.970, 3.868)                # Klimagerät: unten x0/x1, oben x0/x1, halbe Breite unten/oben, Höhe
HEIZUNG_X, AUSPUFF_X = 7.160, 10.268
ANTENNE = -9.862

# ------------------------------------------------------------------ Grundriss
WC = (2.065, 4.845)
X_FSTWAND = 9.951

# ------------------------------------------------------------------ Farben der agilis nach der Imagebroschüre (sRGB)
GRUEN, GRAU = (0.827, 0.882, 0.337), (0.282, 0.345, 0.408)
Z_GRUEN = (0.765, 1.079)                                                 # gelbgrünes Band der Seitenwand (Foto 650 728)

# ------------------------------------------------------------------ Linien im Netz Nord: (Linie, Ziel, über, [(Halt, Minute) …])
_ab = lambda hs, m: [(h, z + m) for h, z in hs]
_RODACH = [("Coburg", 0), ("Coburg-Neuses", 4), ("Bertelsdorf (b Coburg)", 6), ("Beiersdorf (b Coburg)", 9), ("Meeder", 14), ("Kleinwalbur", 17), ("Großwalbur", 19), ("Bad Rodach", 25)]
_COLIF = [("Coburg", 0), ("Niederfüllbach", 6), ("Grub am Forst", 9), ("Ebersdorf (b Coburg)", 12), ("Lichtenfels", 20)]
_LIFBT = [("Lichtenfels", 0), ("Michelau (Oberfr)", 5), ("Hochstadt-Marktzeuln", 9), ("Burgkunstadt", 14), ("Mainleus", 22), ("Kulmbach", 27), ("Untersteinach (b Stadtsteinach)", 34), ("Neuenmarkt-Wirsberg", 40), ("Trebgast", 45), ("Harsdorf", 49), ("Bayreuth Hbf", 60)]
_BALIF = [("Bamberg", 0), ("Breitengüßbach", 7), ("Zapfendorf", 12), ("Ebensfeld", 17), ("Bad Staffelstein", 21), ("Lichtenfels", 26)]
_BAEBE = [("Forchheim (Oberfr)", 0), ("Pinzberg", 5), ("Gosberg", 7), ("Wiesenthau", 10), ("Kirchehrenbach", 13), ("Pretzfeld", 17), ("Ebermannstadt", 21)]
_BAEBN = [("Bamberg", 0), ("Breitengüßbach", 7), ("Baunach", 13), ("Reckendorf", 18), ("Rentweinsdorf", 23), ("Ebern", 28)]
_BTWEI = [("Bayreuth Hbf", 0), ("Bayreuth Sankt Georgen", 3), ("Seybothenreuth", 14), ("Kirchenlaibach", 19), ("Kemnath-Neustadt", 27), ("Trabitz", 35), ("Pressath", 41), ("Schwarzenbach (b Pressath)", 45), ("Parkstein-Hütten", 50), ("Weiden (Oberpf)", 58)]
_BTHOF = [("Bayreuth Hbf", 0), ("Kirchenlaibach", 19), ("Marktredwitz", 44), ("Selb-Plößberg", 62), ("Rehau", 74), ("Oberkotzau", 83), ("Hof Hbf", 90)]
_STEBEN = [("Hof Hbf", 0), ("Köditz", 7), ("Selbitz", 17), ("Naila", 24), ("Marxgrün", 31), ("Höllenthal", 34), ("Bad Steben", 41)]
_HELM = [("Hof Hbf", 0), ("Oberkotzau", 6), ("Schwarzenbach (Saale)", 12), ("Münchberg", 24), ("Ahornberg-Straas", 29), ("Wüstenselbitz", 33), ("Helmbrechts", 38)]
_zur = lambda hs: [(h, hs[-1][1] - m) for h, m in hs[::-1]]
ZIELE = [
    ("RB24", "Coburg", "Lichtenfels", _zur(_LIFBT) + _ab(_zur(_COLIF)[1:], 64)),
    ("RB18", "Bad Rodach", "Meeder", _RODACH),
    ("RB18", "Coburg", "Meeder", _zur(_RODACH)),
    ("RB24", "Bayreuth Hbf", "Lichtenfels - Kulmbach", _COLIF + _ab(_LIFBT[1:], 24)),
    ("RB24", "Lichtenfels", "Ebersdorf", _COLIF),
    ("RB24", "Bamberg", "Bad Staffelstein", _zur(_BALIF)),
    ("RB22", "Ebermannstadt", "Bamberg - Forchheim", [("Bamberg", 0), ("Hirschaid", 9), ("Forchheim (Oberfr)", 20)] + _ab(_BAEBE[1:], 24)),
    ("RB26", "Ebern", "Baunach", _BAEBN),
    ("RB34", "Weiden (Oberpf)", "Kirchenlaibach - Pressath", _BTWEI),
    ("RB34", "Weidenberg", "Bayreuth", [("Bayreuth Hbf", 0), ("Bayreuth Sankt Georgen", 3), ("Friedrichsthal", 7), ("Untersteinach (b Bayreuth)", 13), ("Weidenberg", 18)]),
    ("RB39", "Marktredwitz", "Kirchenlaibach", _BTHOF[:3]),
    ("RB39", "Hof Hbf", "Marktredwitz", _BTHOF),
    ("RB95", "Selb-Plößberg", "Marktredwitz", [("Marktredwitz", 0), ("Arzberg (Oberfr)", 8), ("Schirnding", 14), ("Selb-Plößberg", 30)]),
    ("RB96", "Selb Stadt", "Rehau", [("Hof Hbf", 0), ("Oberkotzau", 6), ("Rehau", 15), ("Schönwald (Oberfr)", 23), ("Selb-Plößberg", 28), ("Selb Nord", 33), ("Selb Stadt", 36)]),
    ("RB97", "Bad Steben", "Naila", _STEBEN),
    ("RB98", "Helmbrechts", "Münchberg", _HELM),
    ("RB99", "Hof Hbf", "Münchberg", [("Bayreuth Hbf", 0), ("Neuenmarkt-Wirsberg", 20), ("Marktschorgast", 29), ("Stammbach", 38), ("Münchberg", 45), ("Schwarzenbach (Saale)", 57), ("Oberkotzau", 63), ("Hof Hbf", 69)]),
    ("", "Dienstfahrt", "", []), ("", "Bitte nicht einsteigen", "", []), ("", "agilis", "", []), ("", "", "", []),
]
NUMMER, TAUFNAME = 720, "COBURG"


def pruefziffer(n):
    """Kontrollziffer der zwölfstelligen Fahrzeugnummer (Luhn)."""
    s = 0
    for i, c in enumerate(reversed(str(n))): d = int(c) * (2 if i % 2 == 0 else 1); s += d // 10 + d % 10
    return (10 - s % 10) % 10


UIC = f"95 80 0650 {NUMMER}-{pruefziffer('958006507' + str(NUMMER)[1:])}"
