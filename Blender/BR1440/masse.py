"""Maße und Varianten der Baureihe 1440 (Alstom Coradia Continental, zweite Kopfform).

Längen (Datenblätter DB/Alstom, nahverkehr-franken.de, mobil.nrw):
  3-teilig 56,9 m, 4-teilig 73,3 m, 5-teilig 89,7 m über Kupplung, Breite 2,92 m,
  Raddurchmesser 850 mm, Achsstand Enddrehgestell 2,44 m, Jakobsdrehgestell 2,70 m,
  Drehzapfenabstand Endwagen 15,55 m, Mittelwagen 16,4 m, Einstieg 800 mm über SO.
  Daraus: Endwagen Kupplungsebene bis Jakobs-Drehzapfen 20,25 m (2 x 20,25 + n x 16,4).

Fenster- und Türlagen der S-Bahn-Nürnberg-Ausführung (1440 0xx) aus dem Foto
"Alstom Coradia Continental S-Bahn Nürnberg 01" (Wikimedia Commons, CC BY-SA 4.0), gemessen über die
perspektivische Abbildung der Seitenebene (drei Wagenübergänge als Bezug, 16,4 m Teilung):
  Mittelwagen (symmetrisch, ab Wagenmitte): Fenster 0, ±1,64 m; Türen ±3,39 m; Fenster ±5,33, ±6,95 m
  Endwagen (ab Kupplungsebene): Tf-Tür -3,23 .. -3,86; Fenster -5,37, -7,00, -8,87, -10,50, -12,13,
  -13,76; Tür -15,44; Fenster -17,32, -19,00; Übergang -20,25.
  Fensterbreite 1,05 m (Endwagen) bzw. 1,08 m (Mittelwagen), Türöffnung außen 1,57 m.

Alle Längen in Metern. x wie in kasten.py: Wagenursprung in der Mitte zwischen den Drehzapfen,
Führerstand (Endwagen) bei +x.
"""
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

import kasten as K

# --------------------------------------------------------------- Höhen (über SO)
# vorläufig aus den Schrägansichten abgeschätzt; werden am Seitenfoto nachgemessen
Z_FENSTER_U = 1.62            # Unterkante Seitenfenster
Z_FENSTER_O = 2.47            # Oberkante Seitenfenster
Z_TUER_U = 0.78               # Unterkante Türflügel (Einstieg 0,80)
Z_TUER_O = 2.78               # Oberkante Türflügel
Z_BAND_U = 0.93               # hellgraues Band unten (Unterkante)
Z_BAND_O = 1.10               # hellgraues Band unten (Oberkante)
Z_STREIFEN_U = 2.93           # dünner hellgrauer Streifen oben (S-Bahn Nürnberg)
Z_STREIFEN_O = 2.98
Z_BODEN_HOCH = 1.18           # Fußboden über den Drehgestellen
FENSTER_R = 0.07              # Eckradius Seitenfenster


@dataclass
class Tuer:
    x: float                  # Mitte (wagenlokal)
    breite: float = 1.57      # Öffnung außen
    licht: float = 1.30       # lichte Weite


@dataclass
class Fenster:
    x: float
    breite: float = 1.06


@dataclass
class Wagen:
    name: str                 # z. B. "1440 032"
    art: str                  # "end" oder "mitte"
    laenge: float             # Drehzapfenabstand
    tueren: List[Tuer] = field(default_factory=list)
    fenster: List[Fenster] = field(default_factory=list)
    gedreht: bool = False     # Endwagen am Zugschluss: um z um 180° gedreht
    stromabnehmer: bool = False
    dach: str = "leer"        # Dachgeräte-Satz
    dach_gespiegelt: bool = False   # Dachgeräte und Stromabnehmer am hinteren Wagenende (HLB-Vierteiler)


@dataclass
class Variante:
    key: str
    titel: str
    wagen: List[Wagen]
    lackierung: str           # "db_sbahn", "db_regio", "hlb"
    ziel: str                 # Zugzielanzeige
    nummern: List[str]
    stadt: Optional[str] = None

    @property
    def laenge(self):
        return 2 * K.L_END + sum(w.laenge for w in self.wagen if w.art == "mitte")


def endwagen_layout():
    """Endwagen (S-Bahn Nürnberg) in wagenlokalen x (Mitte zwischen Drehzapfen; Kupplung bei +12,475)."""
    xk = K.DZ_END / 2 + (K.L_END - K.DZ_END)          # Kupplungsebene
    f = [-5.37, -7.00, -8.87, -10.50, -12.13, -13.76, -17.32, -19.00]
    fen = [Fenster(xk + v, 1.05) for v in f]
    tue = [Tuer(xk - 15.44)]
    return fen, tue


def endwagen_regional():
    """Endwagen der RE/RB-Ausführung (Fotos 1440 020, 234, 519): Tür vorn hinter zwei Fenstern,
    dahinter sechs Fenster bis zum Übergang (erste Klasse vorn, gelber Streifen)."""
    xk = K.DZ_END / 2 + (K.L_END - K.DZ_END)
    f = [-5.37, -7.00, -10.62, -12.20, -13.78, -15.36, -16.94, -18.52]
    fen = [Fenster(xk + v, 1.05) for v in f]
    tue = [Tuer(xk - 8.80)]
    return fen, tue


def mittelwagen_eintuer():
    """Mittelwagen mit einer Tür in der Mitte (RE-Ausführung, 5-teilig)."""
    fen = [Fenster(v, 1.08) for v in (2.55, -2.55, 4.19, -4.19, 5.83, -5.83, 7.0, -7.0)]
    tue = [Tuer(0.0)]
    return fen, tue


def mittelwagen_layout():
    fen = [Fenster(v, 1.08) for v in (0.0, 1.64, -1.64, 5.33, -5.33, 6.95, -6.95)]
    tue = [Tuer(3.39), Tuer(-3.39)]
    return fen, tue


def mittelwagen_hlb(tuer_hinten):
    """HLB-Vierteiler (Seitenfoto Bad Vilbel, Fugen als Maßstab): Mittelwagen mit nur einer Tür,
    3,40 m neben der Wagenmitte zum mittleren Übergang hin. Beide Türen liegen so je 4,80 m
    vom mittleren Jakobs-Drehgestell entfernt; auf der anderen Wagenhälfte folgen sechs Fenster."""
    s = -1.0 if tuer_hinten else 1.0
    seite_tuer = (5.31, 6.97)
    seite_frei = (1.75, 0.10, -1.53, -3.22, -5.10, -6.72)
    fen = [Fenster(s * v, 1.08) for v in seite_tuer] + [Fenster(s * v, 1.08) for v in seite_frei]
    tue = [Tuer(s * 3.40)]
    return fen, tue


def variante(key):
    fe, te = endwagen_layout()
    fr, tr = endwagen_regional()
    fm, tm = mittelwagen_layout()
    f1, t1 = mittelwagen_eintuer()
    if key == "sbahn4":
        nr = ["1440 032", "1441 032", "1441 532", "1440 532"]
        wagen = [Wagen(nr[0], "end", K.DZ_END, te, fe, dach="end"),
                 Wagen(nr[1], "mitte", K.L_MITTE, tm, fm, stromabnehmer=True, dach="pant"),
                 Wagen(nr[2], "mitte", K.L_MITTE, tm, fm, dach="mitte"),
                 Wagen(nr[3], "end", K.DZ_END, te, fe, gedreht=True, dach="end")]
        return Variante(key, "BR 1440 S-Bahn Nürnberg (4-teilig)", wagen, "db_sbahn", "S1 Bamberg", nr, "Nürnberg")
    if key == "regio3":
        nr = ["1440 311", "1441 811", "1440 811"]
        wagen = [Wagen(nr[0], "end", K.DZ_END, tr, fr, dach="end"),
                 Wagen(nr[1], "mitte", K.L_MITTE, tm, fm, stromabnehmer=True, dach="pant"),
                 Wagen(nr[2], "end", K.DZ_END, tr, fr, gedreht=True, dach="end")]
        return Variante(key, "BR 1440 DB Regio (3-teilig)", wagen, "db_regio", "RB33 Aachen Hbf", nr)
    if key == "regio5":
        nr = ["1440 234", "1441 234", "1441 434", "1441 734", "1440 734"]
        wagen = [Wagen(nr[0], "end", K.DZ_END, tr, fr, dach="end"),
                 Wagen(nr[1], "mitte", K.L_MITTE, tm, fm, stromabnehmer=True, dach="pant"),
                 Wagen(nr[2], "mitte", K.L_MITTE, t1, f1, dach="mitte"),
                 Wagen(nr[3], "mitte", K.L_MITTE, tm, fm, stromabnehmer=True, dach="pant"),
                 Wagen(nr[4], "end", K.DZ_END, tr, fr, gedreht=True, dach="end")]
        return Variante(key, "BR 1440 DB Regio (5-teilig)", wagen, "db_regio", "RE8 Mönchengladbach Hbf", nr)
    if key == "hlb3":
        # HLB ET 3xx (Fotos ET 348, ET 352): dreiteilig, Endwagen mit Tür hinten, Mittelwagen mit zwei Türen
        nr = ["1440 352", "1441 852", "1440 852"]
        wagen = [Wagen(nr[0], "end", K.DZ_END, te, fe, dach="end"),
                 Wagen(nr[1], "mitte", K.L_MITTE, tm, fm, stromabnehmer=True, dach="pant"),
                 Wagen(nr[2], "end", K.DZ_END, te, fe, gedreht=True, dach="end")]
        return Variante(key, "BR 1440 HLB ET 352 (3-teilig)", wagen, "hlb", "RB75 Wiesbaden Hbf", nr)
    if key == "hlb4":
        # HLB-Vierteiler (Foto Bad Vilbel): vier Türen je Seite, Mittelwagen mit je einer Tür am mittleren Übergang
        nr = ["1440 160", "1441 160", "1441 660", "1440 660"]
        f2, t2 = mittelwagen_hlb(tuer_hinten=True)
        f3, t3 = mittelwagen_hlb(tuer_hinten=False)
        wagen = [Wagen(nr[0], "end", K.DZ_END, te, fe, dach="end"),
                 # Stromabnehmer am hinteren Ende von Wagen 2, zur Zugmitte hin (Foto Bad Vilbel)
                 Wagen(nr[1], "mitte", K.L_MITTE, t2, f2, stromabnehmer=True, dach="pant", dach_gespiegelt=True),
                 Wagen(nr[2], "mitte", K.L_MITTE, t3, f3, dach="mitte"),
                 Wagen(nr[3], "end", K.DZ_END, te, fe, gedreht=True, dach="end")]
        return Variante(key, "BR 1440 HLB (4-teilig)", wagen, "hlb", "RB75 Wiesbaden Hbf", nr)
    raise KeyError(key)


VARIANTEN = ["hlb3", "sbahn4", "regio3", "regio5", "hlb4"]

# Zugziele der LED-Anzeigen (umschaltbar im Spiel): (Ziel, Zwischenhalte). Die Textur enthält je Ziel zwei
# Zeilen untereinander, das Ziel und "über …"; die Anzeige wechselt im Betrieb zwischen beiden. Das Ziel der
# Variante steht ganz oben.
ZUGZIELE = [
    # HLB: RB 75 Wiesbaden – Mainz – Darmstadt – Aschaffenburg, RB 11 Frankfurt-Höchst – Bad Soden
    ("RB75 Wiesbaden Hbf", "über Darmstadt, Mainz"), ("RB75 Aschaffenburg Hbf", "über Mainz, Darmstadt"),
    ("RB75 Darmstadt Hbf", "über Mainz, Groß-Gerau"), ("RB75 Mainz Hbf", "über Darmstadt, Groß-Gerau"),
    ("RB11 Bad Soden", "über Sulzbach (Taunus)"), ("RB11 Frankfurt-Höchst", "über Sulzbach (Taunus)"),
    # S-Bahn Nürnberg
    ("S1 Bamberg", "über Nürnberg Hbf, Erlangen"), ("S1 Hartmannshof", "über Nürnberg Hbf, Lauf"),
    ("S2 Roth", "über Nürnberg Hbf, Schwabach"), ("S2 Altdorf", "über Nürnberg Hbf, Feucht"),
    ("S3 Neumarkt (Opf)", "über Feucht"), ("S3 Nürnberg Hbf", "über Feucht"),
    ("S4 Ansbach", "über Stein, Roßtal"), ("S4 Nürnberg Hbf", "über Roßtal, Stein"),
    # DB Regio NRW
    ("RE8 Mönchengladbach Hbf", "über Köln Hbf, Grevenbroich"), ("RE8 Koblenz Hbf", "über Köln Hbf, Troisdorf"),
    ("RB27 Koblenz Hbf", "über Köln Hbf, Troisdorf"), ("RB33 Aachen Hbf", "über Mönchengladbach Hbf"),
    ("RB33 Duisburg Hbf", "über Mönchengladbach, Krefeld"),
    # Sonderanzeigen
    ("Nicht einsteigen", ""), ("Sonderfahrt", ""), ("", ""),
]


# Fahrgastinformation innen: nächster Halt und folgende Halte bis zum Ziel ("…" = weitere Halte dazwischen).
# S-Bahn Nürnberg nach den Linienfahrplänen des VGN (Jahresfahrplan 2027); HLB und DB Regio NRW nur
# sichere Halte, Lücken mit "…" (bitte bei Bedarf ergänzen).
HALTE = {
    "RB75 Wiesbaden Hbf": ["Klein-Gerau", "Groß-Gerau", "Nauheim", "Mainz-Bischofsheim", "…", "Wiesbaden Hbf"],
    "RB75 Aschaffenburg Hbf": ["Darmstadt Hbf", "Darmstadt Nord", "Darmstadt-Kranichstein", "Messel", "…",
                               "Aschaffenburg Hbf"],
    "RB75 Darmstadt Hbf": ["Groß-Gerau", "Klein-Gerau", "Weiterstadt", "Darmstadt Hbf"],
    "RB75 Mainz Hbf": ["Nauheim", "Mainz-Bischofsheim", "…", "Mainz Hbf"],
    "RB11 Bad Soden": ["Frankfurt-Unterliederbach", "Sulzbach (Taunus)", "…", "Bad Soden (Taunus)"],
    "RB11 Frankfurt-Höchst": ["Frankfurt-Unterliederbach", "Frankfurt-Höchst"],
    "S1 Bamberg": ["Fürth Hbf", "Fürth Klinikum", "Vach", "Erlangen-Eltersdorf", "…", "Bamberg"],
    "S1 Hartmannshof": ["Nürnberg Dürrenhof", "Nürnberg Ostring", "Nürnberg-Mögeldorf", "Nürnberg Rehhof", "…",
                        "Hartmannshof"],
    "S2 Roth": ["Nürnberg-Steinbühl", "Nürnberg Sandreuth", "Nürnberg-Eibach", "Nürnberg-Reichelsdorf", "…", "Roth"],
    "S2 Altdorf": ["Nürnberg Dürrenhof", "Nürnberg-Gleißhammer", "Nürnberg-Dutzendteich", "Nürnberg Frankenstadion",
                   "…", "Altdorf"],
    "S3 Neumarkt (Opf)": ["Feucht", "Feucht Ost", "Ochenbruck", "Mimberg", "…", "Neumarkt (Opf)"],
    "S3 Nürnberg Hbf": ["Nürnberg-Fischbach", "Nürnberg Frankenstadion", "Nürnberg-Dutzendteich",
                        "Nürnberg-Gleißhammer", "Nürnberg Dürrenhof", "Nürnberg Hbf"],
    "S4 Ansbach": ["Nürnberg-Schweinau", "Nürnberg-Stein", "Unterasbach", "Oberasbach", "…", "Ansbach"],
    "S4 Nürnberg Hbf": ["Roßtal", "Anwanden", "Oberasbach", "Unterasbach", "…", "Nürnberg Hbf"],
    "RE8 Mönchengladbach Hbf": ["Köln Hbf", "…", "Grevenbroich", "…", "Mönchengladbach Hbf"],
    "RE8 Koblenz Hbf": ["Köln Hbf", "…", "Troisdorf", "…", "Koblenz Hbf"],
    "RB27 Koblenz Hbf": ["Köln Hbf", "…", "Troisdorf", "…", "Koblenz Hbf"],
    "RB33 Aachen Hbf": ["Mönchengladbach Hbf", "…", "Aachen Hbf"],
    "RB33 Duisburg Hbf": ["Krefeld Hbf", "…", "Duisburg Hbf"],
}


def halte(ziel):
    """Halte für die Fahrgastinformation zu einem Zugziel (nächster Halt zuerst); [] bei Sonderanzeigen."""
    return list(HALTE.get(ziel, []))


def zugziele(standard):
    """Zielliste einer Variante als [(Ziel, über …)]: ihr Ziel zuerst, dann alle anderen."""
    paare = dict(ZUGZIELE)
    return [(standard, paare.get(standard, ""))] + [(z, u) for z, u in ZUGZIELE if z != standard]
