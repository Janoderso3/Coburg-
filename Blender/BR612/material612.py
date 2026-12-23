"""Materialien des 612 (PBR, glTF-tauglich) in DB Verkehrsrot. Grundsatz und Namen der Lichter wie beim
Modell der BR 1440, damit ein Spiel beide Züge gleich ansteuern kann."""
import bpy
import material as MT
from bau import principled
from material import srgb


def neu(name, *a, **k):
    """Wie bau.principled, aber ein gleichnamiges Material der BR 1440 wird durch die Werte des 612 ersetzt."""
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    return principled(name, *a, **k)


# Schaltbare Lichter: Name -> (Leuchtfarbe oder "Textur", Stärke, an beim Export)
LICHTER = {
    "Licht_Spitze": ((1.0, 0.93, 0.78), 9.0, True),
    "Licht_Schluss": ((1.0, 0.03, 0.015), 6.0, True),
    "Licht_Fernlicht": ((1.0, 0.95, 0.84), 16.0, False),
    "Innenlicht": ((1.0, 0.96, 0.88), 4.0, True),
    "Licht_Leselampen": ((1.0, 0.90, 0.72), 6.0, False),
    "Licht_Fuehrerstand": ((1.0, 0.95, 0.88), 3.0, False),
    "Licht_Tuertaster": ((0.15, 1.0, 0.30), 4.0, False),
    "Licht_Tuersignal": ((1.0, 0.30, 0.03), 5.0, False),
    "Zugziel": ("Textur", 2.5, True),
    "Licht_Fahrgastinfo": ("Textur", 1.0, True),
    "Licht_Innenanzeige": ("Textur", 2.0, True),
    "Licht_Anzeige_Tacho": ("Textur", 0.8, True),
    "Licht_Anzeige_EBuLa": ("Textur", 0.8, True),
    "Licht_Anzeige_Technik": ("Textur", 0.8, True),
    "Licht_Anzeige_Zugfunk": ("Textur", 0.8, True),
}


_FERTIG = []


def lichter_liste():
    return {n: dict(farbe=list(f) if not isinstance(f, str) else f, staerke=s, an=an) for n, (f, s, an) in LICHTER.items()}


def materialien():
    if bpy.data.materials.get("Lack Verkehrsrot") and _FERTIG: return _FERTIG[0]
    M, L = MT.materialien("db_regio")
    P = neu
    M["lack"] = P("Lack Verkehrsrot", srgb(206, 14, 16), rough=0.30, coat=0.8, coat_rough=0.05)
    M["lack_innen"] = P("Lack Leuchtengehaeuse", srgb(176, 14, 16), rough=0.42)
    M["maske"] = P("Lack Haube grau", srgb(134, 140, 147), rough=0.36, metal=0.25, coat=0.5, coat_rough=0.12)
    M["band"] = P("Lack Band lichtgrau", srgb(204, 208, 206), rough=0.32, coat=0.7, coat_rough=0.06)
    M["streifen"] = M["band"]
    M["schuerze"] = P("Lack Schuerze grau", srgb(84, 91, 97), rough=0.42, coat=0.4, coat_rough=0.12)
    M["dach"] = P("Lack Dach grau", srgb(132, 141, 148), rough=0.5, coat=0.15)
    M["dachgeraet"] = P("Dachgeraet", srgb(88, 95, 103), rough=0.5, metal=0.2)
    M["tuer"] = P("Lack Tuer lichtgrau", srgb(206, 210, 208), rough=0.30, coat=0.8, coat_rough=0.05)
    M["tuer_unten"] = M["schuerze"]
    M["fuge"] = P("Fuge", (0.010, 0.010, 0.011), rough=0.8)
    M["fuge_rot"] = P("Fuge rot", srgb(110, 8, 10), rough=0.6)
    M["tafel"] = P("Fronttafel schwarz", (0.013, 0.014, 0.016), rough=0.26, coat=0.5, coat_rough=0.1)
    M["glas_front"] = P("Glas Front 612", (0.014, 0.018, 0.020), rough=0.01, alpha=0.30, spec=0.8, coat=1.0, coat_rough=0.0)
    M["glas_fst"] = P("Glas Fuehrerstand Seite", (0.012, 0.015, 0.016), rough=0.01, alpha=0.40, spec=0.9, coat=1.0, coat_rough=0.0)
    M["glas_612"] = P("Glas Fenster", (0.012, 0.017, 0.016), rough=0.015, alpha=0.50, spec=1.0, coat=1.0, coat_rough=0.0)
    M["rahmen"] = P("Fensterrahmen", (0.016, 0.0165, 0.018), rough=0.55, spec=0.4)
    M["gitter"] = P("Gitter schwarz", (0.02, 0.02, 0.022), rough=0.65, metal=0.4)
    M["nische"] = P("Kupplungsnische", (0.010, 0.010, 0.011), rough=0.92)
    M["pflug"] = P("Lack Bahnraeumer", srgb(80, 85, 90), rough=0.48, coat=0.3, coat_rough=0.15)
    M["schraube"] = P("Schraube", (0.42, 0.43, 0.44), rough=0.35, metal=0.9)
    M["schraube_dunkel"] = P("Schraube dunkel", (0.05, 0.052, 0.055), rough=0.45, metal=0.7)
    M["leuchte_ring"] = P("Leuchte Ring", (0.018, 0.018, 0.02), rough=0.35)
    M["leuchte_spiegel"] = P("Leuchte Spiegel", (0.80, 0.81, 0.83), rough=0.10, metal=1.0)
    M["leuchte_linse"] = P("Leuchte Linse", (0.75, 0.78, 0.80), rough=0.04, alpha=0.22, spec=1.0, coat=1.0, coat_rough=0.0)
    M["licht_spitze"] = P("Licht_Spitze", (1.0, 0.97, 0.90), rough=0.1, emit=LICHTER["Licht_Spitze"][0], emit_strength=9.0)
    M["licht_schluss"] = P("Licht_Schluss", (0.55, 0.0, 0.0), rough=0.1, emit=LICHTER["Licht_Schluss"][0], emit_strength=6.0)
    M["licht_fern"] = P("Licht_Fernlicht", (0.62, 0.64, 0.66), rough=0.1, metal=0.6, emit=LICHTER["Licht_Fernlicht"][0], emit_strength=0.0)
    M["balg"] = P("Faltenbalg 612", (0.035, 0.036, 0.040), rough=0.85)
    M["wulst_rot"] = P("Uebergang Huelle rot", srgb(150, 12, 16), rough=0.55)
    M["wulst_hell"] = P("Uebergang Huelle hell", srgb(176, 180, 179), rough=0.6)
    M["wulst_dunkel"] = P("Uebergang Huelle dunkel", srgb(66, 71, 76), rough=0.6)
    M["auspuff"] = P("Auspuff", (0.10, 0.092, 0.085), rough=0.6, metal=0.7)
    M["kupplung"] = P("Kupplung 612", (0.085, 0.084, 0.083), rough=0.5, metal=0.6)
    M["kupplung_hell"] = P("Kupplung Stirnplatte", (0.26, 0.25, 0.23), rough=0.42, metal=0.8)
    M["kegel"] = P("Kupplung Kegel", (0.33, 0.32, 0.30), rough=0.34, metal=0.85)
    M["kontaktkasten"] = P("Kontaktkasten", (0.055, 0.058, 0.063), rough=0.55, metal=0.2)
    M["rahmen_innen"] = P("Fensterlaibung innen", srgb(214, 208, 194), rough=0.5)
    M["weiss"] = P("Weiss", srgb(238, 239, 236), rough=0.4)
    M["mulde_rot"] = P("Mulde rot", srgb(74, 8, 10), rough=0.6)
    M["taster_gruen"] = P("Taster gruen", srgb(0, 132, 82), rough=0.35, coat=0.4)
    M["licht_taster"] = P("Licht_Tuertaster", (0.06, 0.26, 0.10), rough=0.2, emit=LICHTER["Licht_Tuertaster"][0], emit_strength=0.0)
    M["licht_tuersignal_glas"] = P("Licht_Tuersignal", (0.40, 0.05, 0.02), rough=0.15, emit=LICHTER["Licht_Tuersignal"][0], emit_strength=0.0)
    M["dach_fuge"] = P("Dach Fuge", srgb(96, 104, 110), rough=0.6)
    M["stirnwand"] = P("Stirnwand", srgb(70, 74, 78), rough=0.6)
    M["riffelblech"] = P("Riffelblech", (0.36, 0.37, 0.38), rough=0.4, metal=0.8)
    M["tuer_kante"] = P("Tuer Griffmulde", srgb(168, 173, 172), rough=0.4)
    M["griff_innen"] = P("Griffstange", srgb(232, 190, 30), rough=0.35)
    M["tuer_innenseite"] = P("Tuer Innenseite 612", srgb(214, 209, 196), rough=0.45)
    # Drehgestelle, Dach, Unterflur
    M["drehgestell"] = P("Drehgestell 612", srgb(62, 65, 68), rough=0.62, metal=0.15)
    M["drehgestell_grau"] = P("Drehgestell 612 hell", srgb(82, 86, 90), rough=0.58, metal=0.2)
    M["daempfer"] = P("Daempfer", srgb(96, 108, 124), rough=0.42, metal=0.15)
    M["feder"] = P("Feder 612", srgb(58, 60, 63), rough=0.5, metal=0.4)
    M["bremsscheibe"] = P("Bremsscheibe", (0.30, 0.29, 0.28), rough=0.32, metal=0.9)
    M["magnet"] = P("Magnetschienenbremse", srgb(48, 50, 53), rough=0.6, metal=0.4)
    M["pilz"] = P("Dachluefter", srgb(52, 57, 62), rough=0.55)
    M["trog"] = P("Geraetekasten", srgb(118, 124, 126), rough=0.5, coat=0.2, coat_rough=0.2)
    M["trog_dunkel"] = P("Geraet Unterflur", srgb(58, 61, 64), rough=0.6)
    M["tank"] = P("Tank", srgb(92, 95, 95), rough=0.68)
    M["messing"] = P("Messing matt", srgb(142, 128, 88), rough=0.42, metal=0.75)
    M["lamelle"] = P("Kuehler Lamelle", srgb(70, 74, 78), rough=0.45, metal=0.5)
    M["trichter"] = P("Ansaugtrichter", srgb(128, 129, 126), rough=0.7)
    M["motor"] = P("Motor", srgb(64, 70, 74), rough=0.55, metal=0.25)
    _FERTIG[:] = [(M, L)]; return M, L
