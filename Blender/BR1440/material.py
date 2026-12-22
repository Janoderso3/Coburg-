"""Materialien des 1440 (PBR, glTF-tauglich) und Lackierungen.

Farben als lineare RGB-Werte (Blender rechnet linear); die Kommentare nennen die sRGB-Werte bzw. RAL-Töne.
Leuchten und Anzeigen haben Emission; ihre Materialnamen sind fest, damit ein Spiel sie schalten kann
(siehe README: "Licht_Spitze", "Licht_Schluss", "Zugziel", "Innenlicht").
"""
import bau
from bau import principled, image_material, image_from_array, image_from_pil


def srgb(r, g, b):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


LACKIERUNGEN = {
    # DB Regio / S-Bahn Nürnberg (Fotos 1440 027, 032, 038): Verkehrsrot, Haube und Kinn grau,
    # hellgraues Band unten, dunkelgraue Schürze, lichtgraue Türen, dünner lichtgrauer Streifen oben
    "db_sbahn": dict(kasten=srgb(204, 16, 20), haube=srgb(122, 126, 131), band=srgb(203, 207, 205),
                     schuerze=srgb(74, 78, 82), tuer=srgb(196, 200, 200), tuer_rahmen=srgb(150, 154, 156),
                     streifen=srgb(203, 207, 205), dach=srgb(176, 180, 182), dachgeraet=srgb(96, 100, 106),
                     uebergang=srgb(204, 16, 20), streifen_oben=True, sbahn=True),
    "db_regio": dict(kasten=srgb(204, 16, 20), haube=srgb(122, 126, 131), band=srgb(203, 207, 205),
                     schuerze=srgb(74, 78, 82), tuer=srgb(196, 200, 200), tuer_rahmen=srgb(150, 154, 156),
                     streifen=srgb(203, 207, 205), dach=srgb(176, 180, 182), dachgeraet=srgb(96, 100, 106),
                     uebergang=srgb(204, 16, 20), streifen_oben=True, sbahn=False, erste_klasse=True),
    # HLB (Fotos ET 348, ET 350, ET 352, Vierteiler in Bad Vilbel): dunkle Haube und Kinn, rotes Gesicht,
    # gelbe Kopfseiten, roter Schrägstreifen hinter der Tf-Tür, silbergrauer Kasten mit rotem Dachband,
    # darunter weiße, türkisgrüne und dunkelblaue Linie, rote Türen, dunkelgraue Schürze
    "hlb": dict(kasten=srgb(208, 211, 214), haube=srgb(24, 30, 50), band=srgb(208, 211, 214),
                schuerze=srgb(58, 62, 68), tuer=srgb(226, 48, 28), tuer_rahmen=srgb(170, 34, 22),
                streifen=srgb(226, 48, 28), dach=srgb(62, 66, 76), dachgeraet=srgb(96, 100, 106),
                uebergang=srgb(208, 211, 214), streifen_oben=False, sbahn=False, hlb=True,
                rot=srgb(228, 46, 26), gelb=srgb(250, 208, 0), blau=srgb(4, 28, 104), gruen=srgb(0, 152, 140),
                weiss=srgb(246, 246, 240)),
}


# Schaltbare Lichter: Schlüssel -> (Materialname, Grundfarbe, Leuchtfarbe, Stärke eingeschaltet, an beim Export)
LICHTER = {
    "licht_tuertaster": ("Licht_Tuertaster", (0.08, 0.30, 0.12), (0.20, 1.0, 0.30), 4.0, False),
    "licht_tuersignal": ("Licht_Tuersignal", (0.35, 0.12, 0.02), (1.0, 0.42, 0.02), 5.0, False),
    "licht_fuehrerstand": ("Licht_Fuehrerstand", (0.92, 0.92, 0.90), (1.0, 0.96, 0.90), 3.0, False),
}
# Bildschirme im Führerstand (Name -> Stärke eingeschaltet), Textur bleibt
ANZEIGEN = {"Licht_Anzeige_ETCS": 0.6, "Licht_Anzeige_Tacho": 0.6, "Licht_Anzeige_Mitte": 0.6,
            "Licht_Anzeige_rechts": 0.6}


def lichter_liste():
    """Für die Extras des Zugs: alle schaltbaren Lichtmaterialien mit Einschaltwerten."""
    # Fernlicht: dieselbe weiße Leuchte heller (staerke_fern statt staerke)
    out = {"Licht_Spitze": dict(farbe=[1.0, 0.97, 0.90], staerke=8.0, staerke_fern=16.0, an=True),
           "Licht_Schluss": dict(farbe=[1.0, 0.02, 0.01], staerke=6.0, an=True),
           "Innenlicht": dict(farbe=[1.0, 0.97, 0.92], staerke=4.0, an=True),
           "Zugziel": dict(farbe="Textur", staerke=2.5, an=True),
           "Licht_Fahrgastinfo": dict(farbe="Textur", staerke=1.0, an=True),
           "Licht_Innenanzeige": dict(farbe="Textur", staerke=2.0, an=True)}
    for name, basis, farbe, staerke, an in LICHTER.values():
        out[name] = dict(farbe=list(farbe), staerke=staerke, an=an)
    for name, st in ANZEIGEN.items():
        out[name] = dict(farbe="Textur", staerke=st, an=True)
    return out


def materialien(lack="db_sbahn"):
    L = LACKIERUNGEN[lack]
    M = {}
    M["kasten"] = principled("Lack Kasten", L["kasten"], rough=0.34, coat=0.6, coat_rough=0.06)
    M["haube"] = principled("Lack Haube", L["haube"], rough=0.32, coat=1.0, coat_rough=0.05, metal=0.15)
    M["band"] = principled("Lack Band", L["band"], rough=0.32, coat=1.0, coat_rough=0.05)
    M["schuerze"] = principled("Lack Schuerze", L["schuerze"], rough=0.45, coat=0.6, coat_rough=0.1)
    M["tuer"] = principled("Lack Tuer", L["tuer"], rough=0.30, coat=1.0, coat_rough=0.05)
    M["tuer_rahmen"] = principled("Tuer Rahmen", L["tuer_rahmen"], rough=0.35, metal=0.3)
    M["streifen"] = principled("Lack Streifen", L["streifen"], rough=0.32, coat=1.0, coat_rough=0.05)
    M["dach"] = principled("Lack Dach", L["dach"], rough=0.55)
    M["dachgeraet"] = principled("Dachgeraet", L["dachgeraet"], rough=0.5, metal=0.2)
    M["dachgeraet_hell"] = principled("Dachgeraet hell", (0.42, 0.43, 0.44), rough=0.45, metal=0.4)
    M["schwarz"] = principled("Schwarz matt", (0.012, 0.012, 0.013), rough=0.7)
    M["schwarz_glanz"] = principled("Schwarz glanz", (0.006, 0.0065, 0.007), rough=0.15, coat=0.8, coat_rough=0.02)
    M["gummi"] = principled("Gummi", (0.015, 0.015, 0.016), rough=0.85, spec=0.3)
    M["glas"] = principled("Glas Seite", (0.010, 0.012, 0.013), rough=0.02, alpha=0.55, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_front"] = principled("Glas Front", (0.02, 0.025, 0.03), rough=0.01, alpha=0.38, spec=0.8, coat=1.0, coat_rough=0.0)
    M["glas_tuer"] = principled("Glas Tuer", (0.010, 0.012, 0.013), rough=0.02, alpha=0.55, spec=1.0, coat=1.0, coat_rough=0.0)
    M["siebdruck"] = principled("Glas Siebdruck", (0.006, 0.0065, 0.007), rough=0.08, coat=1.0, coat_rough=0.0)
    M["glas_oberlicht"] = principled("Glas Oberlicht", (0.42, 0.45, 0.48), rough=0.12, alpha=0.62, spec=0.8, coat=1.0,
                                     coat_rough=0.0)
    M["innen_schwarz"] = principled("Nische innen", (0.006, 0.006, 0.007), rough=0.9)
    M["wand_innen"] = principled("Innenwand", (0.72, 0.70, 0.66), rough=0.5)
    M["metall"] = principled("Metall grau", (0.30, 0.31, 0.32), rough=0.45, metal=0.8)
    M["tuer_innenseite"] = principled("Tuer Innenseite", (0.55, 0.56, 0.58), rough=0.4)
    M["stahl"] = principled("Stahl blank", (0.55, 0.56, 0.57), rough=0.25, metal=1.0)
    # Radscheiben dunkel (Bremsstaub, Fotos), nur die Lauffläche blank
    M["rad"] = principled("Rad", (0.075, 0.064, 0.058), rough=0.68, metal=0.45)
    M["lauf"] = principled("Radlauffläche", (0.62, 0.62, 0.63), rough=0.18, metal=1.0)
    M["drehgestell"] = principled("Drehgestell", (0.028, 0.029, 0.031), rough=0.6, metal=0.2)
    M["drehgestell_grau"] = principled("Drehgestell grau", (0.05, 0.052, 0.056), rough=0.6, metal=0.15)
    M["feder"] = principled("Feder", (0.035, 0.035, 0.038), rough=0.5, metal=0.5)
    M["rost"] = principled("Bremse", (0.12, 0.07, 0.045), rough=0.8, metal=0.5)
    M["gelb"] = principled("Warnfarbe gelb", srgb(240, 190, 0), rough=0.4)
    M["kupplung"] = principled("Kupplung", (0.075, 0.078, 0.082), rough=0.5, metal=0.5)
    M["kupplung_blech"] = principled("Kupplung Abdeckblech", (0.52, 0.53, 0.55), rough=0.35, metal=0.7)
    M["griff_rot"] = principled("Schlauchgriff rot", (0.55, 0.03, 0.03), rough=0.5)
    M["balg"] = principled("Faltenbalg", (0.018, 0.018, 0.02), rough=0.9)
    M["isolator"] = principled("Isolator", (0.02, 0.02, 0.022), rough=0.35, coat=0.3)
    M["kupfer"] = principled("Kupfer", (0.75, 0.42, 0.25), rough=0.3, metal=1.0)
    M["kohle"] = principled("Schleifleiste", (0.05, 0.05, 0.05), rough=0.6, metal=0.3)
    # Licht (Namen fest für das Spiel): Emission an, Stärke im Spiel schaltbar
    if L.get("hlb"):
        M["hlb_rot"] = principled("Lack HLB rot", L["rot"], rough=0.34, coat=0.6, coat_rough=0.06)
        M["hlb_gelb"] = principled("Lack HLB gelb", L["gelb"], rough=0.34, coat=0.6, coat_rough=0.06)
        M["hlb_blau"] = principled("Lack HLB blau", L["blau"], rough=0.30, coat=1.0, coat_rough=0.04)
        M["hlb_gruen"] = principled("Lack HLB gruen", L["gruen"], rough=0.30, coat=1.0, coat_rough=0.04)
        M["hlb_weiss"] = principled("Lack HLB weiss", L["weiss"], rough=0.30, coat=1.0, coat_rough=0.04)
    M["gelb_klasse"] = principled("Lack Erste Klasse", srgb(252, 200, 0), rough=0.30, coat=1.0, coat_rough=0.04)
    M["licht_spitze"] = principled("Licht_Spitze", (1.0, 0.98, 0.94), rough=0.1, emit=(1.0, 0.97, 0.90), emit_strength=8.0)
    M["licht_schluss"] = principled("Licht_Schluss", (0.6, 0.0, 0.0), rough=0.1, emit=(1.0, 0.02, 0.01), emit_strength=6.0)
    M["leuchte_glas"] = principled("Leuchte Glas", (0.7, 0.72, 0.75), rough=0.0, alpha=0.15, spec=1.0, coat=1.0)
    M["leuchte_reflektor"] = principled("Leuchte Reflektor", (0.55, 0.56, 0.58), rough=0.15, metal=1.0)
    M["leuchte_glas"] = principled("Leuchte Glas", (0.025, 0.026, 0.03), rough=0.08, coat=1.0, coat_rough=0.02)
    M["innenlicht"] = principled("Innenlicht", (1.0, 1.0, 1.0), rough=0.3, emit=(1.0, 0.97, 0.92), emit_strength=4.0)
    # zusätzliche schaltbare Lichter (Name fest, Anfangszustand und Einschaltwerte in LICHTER)
    for key, (name, basis, farbe, staerke, an) in LICHTER.items():
        M[key] = principled(name, basis, rough=0.2, emit=farbe, emit_strength=staerke if an else 0.0)
    return M, L
