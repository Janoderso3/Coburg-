"""Materialien des Desiro HC (PBR, glTF-tauglich), DB Regio Verkehrsrot, Franken-Thüringen-Express. Die Namen der Lichter
sind dieselben wie bei den Modellen der BR 1440 und 612, damit ein Spiel alle Züge gleich ansteuern kann."""
import bpy
import numpy as np
import flaechenhc          # setzt die Suchpfade
import bau
import material as MT
from bau import principled
from material import srgb

bau.KANTEN_FEIN = 0.007


def neu(name, *a, **k):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    return principled(name, *a, **k)


ORANGE = (1.0, 0.33, 0.05)
# Schaltbare Lichter: Name -> (Leuchtfarbe oder "Textur", Stärke, an beim Export)
LICHTER = {
    "Licht_Spitze": ((1.0, 0.96, 0.88), 11.0, True),
    "Licht_Schluss": ((1.0, 0.03, 0.015), 7.0, True),
    "Licht_Fernlicht": ((1.0, 0.92, 0.74), 16.0, False),
    "Licht_Spitze_hinten": ((1.0, 0.96, 0.88), 11.0, False),
    "Licht_Schluss_vorn": ((1.0, 0.03, 0.015), 7.0, False),
    "Licht_Fernlicht_hinten": ((1.0, 0.92, 0.74), 16.0, False),
    "Innenlicht": ((1.0, 0.98, 0.94), 3.5, True),
    "Licht_Leselampen": ((1.0, 0.93, 0.80), 6.0, False),
    "Licht_Fuehrerstand": ((1.0, 0.97, 0.92), 3.0, False),
    "Licht_Tuertaster": ((0.20, 1.0, 0.30), 4.0, False),
    "Licht_Tuersignal": ((1.0, 0.45, 0.04), 5.0, False),
    "Zugziel": ("Textur", 3.0, True),
    "Licht_Fahrgastinfo": ("Textur", 1.0, True),
    "Licht_Anzeige_Tacho": ("Textur", 0.8, True),
    "Licht_Anzeige_EBuLa": ("Textur", 0.8, True),
    "Licht_Anzeige_Technik": ("Textur", 0.8, True),
    "Licht_Anzeige_Zugfunk": ("Textur", 0.8, True),
}

_FERTIG = []


def lichter_liste(): return {n: dict(farbe=list(f) if not isinstance(f, str) else f, staerke=s, an=an) for n, (f, s, an) in LICHTER.items()}


def materialien():
    if bpy.data.materials.get("Lack Verkehrsrot") and _FERTIG: return _FERTIG[0]
    M, L = MT.materialien("db_regio"); P = neu
    # Außenlack
    M["lack"] = P("Lack Verkehrsrot", srgb(208, 14, 16), rough=0.28, coat=0.9, coat_rough=0.04)
    M["lack_kante"] = P("Lack Wangenkante", srgb(214, 22, 24), rough=0.25, coat=1.0, coat_rough=0.03)
    M["lack_innen"] = P("Lack rot dunkel", srgb(120, 8, 10), rough=0.5)
    M["maske"] = P("Lack Maske schwarz", (0.0125, 0.0135, 0.0155), rough=0.22, coat=1.0, coat_rough=0.03)
    M["haube"] = P("Lack Haube schwarz", (0.016, 0.0175, 0.021), rough=0.26, coat=0.9, coat_rough=0.05)
    M["band"] = P("Lack Band lichtgrau", srgb(204, 207, 204), rough=0.32, coat=0.7, coat_rough=0.06)
    M["streifen"] = M["band"]
    M["schuerze"] = P("Lack Schuerze grau", srgb(80, 84, 89), rough=0.42, coat=0.4, coat_rough=0.12)
    M["gelb_klasse"] = P("Lack Streifen 1. Klasse", srgb(232, 176, 28), rough=0.32, coat=0.6, coat_rough=0.06)
    M["tuer"] = P("Lack Tuer lichtgrau", srgb(203, 206, 204), rough=0.30, coat=0.8, coat_rough=0.05)
    M["dachwanne"] = P("Dachwanne", srgb(74, 78, 83), rough=0.6, coat=0.1)
    M["dachgeraet"] = P("Dachgeraet", srgb(88, 93, 98), rough=0.55, metal=0.15)
    M["dachgeraet_dunkel"] = P("Dachgeraet dunkel", srgb(40, 43, 47), rough=0.6, metal=0.1)
    M["klima_haube"] = P("Klimageraet Haube", (0.022, 0.025, 0.031), rough=0.30, coat=0.7, coat_rough=0.08)
    M["lamelle"] = P("Dach Lamelle", srgb(54, 58, 62), rough=0.5, metal=0.4)
    M["fuge"] = P("Fuge", (0.010, 0.010, 0.011), rough=0.8)
    M["fuge_rot"] = P("Fuge rot", srgb(96, 6, 8), rough=0.6)
    M["rahmen"] = P("Fensterrahmen", (0.0135, 0.014, 0.0155), rough=0.34, spec=0.5, coat=0.4, coat_rough=0.1)
    M["gummi"] = P("Gummi", (0.014, 0.014, 0.015), rough=0.75)
    M["gitter"] = P("Gitter schwarz", (0.016, 0.017, 0.019), rough=0.55, metal=0.3)
    M["nische"] = P("Kupplungsnische", (0.009, 0.009, 0.010), rough=0.9)
    M["pflug"] = P("Lack Bahnraeumer schwarz", (0.018, 0.0185, 0.020), rough=0.42, coat=0.35, coat_rough=0.15)
    M["puffer"] = P("Aufprallelement", (0.017, 0.018, 0.020), rough=0.48, coat=0.2, coat_rough=0.2)
    M["schraube"] = P("Schraube", (0.45, 0.46, 0.47), rough=0.33, metal=0.9)
    M["schraube_dunkel"] = P("Schraube dunkel", (0.05, 0.052, 0.055), rough=0.45, metal=0.7)
    M["siebdruck"] = P("Scheibe Rand schwarz", (0.010, 0.012, 0.015), rough=0.06, coat=1.0, coat_rough=0.0)
    M["glas_front"] = P("Glas Front", (0.013, 0.017, 0.020), rough=0.01, alpha=0.30, spec=0.8, coat=1.0, coat_rough=0.0)
    M["glas_fst"] = P("Glas Fuehrerstand Seite", (0.012, 0.015, 0.017), rough=0.01, alpha=0.42, spec=0.9, coat=1.0, coat_rough=0.0)
    M["glas_hc"] = P("Glas Fenster", (0.011, 0.014, 0.016), rough=0.012, alpha=0.52, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_leuchte"] = P("Glas Leuchte", (0.10, 0.11, 0.12), rough=0.02, alpha=0.10, spec=1.0, coat=1.0, coat_rough=0.0)
    M["leuchte_gehaeuse"] = P("Leuchte Gehaeuse", (0.010, 0.0105, 0.012), rough=0.42)
    M["leuchte_platte"] = P("Leuchte Platine", (0.030, 0.032, 0.035), rough=0.5)
    M["led_aus"] = P("LED Linse", (0.62, 0.63, 0.62), rough=0.18, metal=0.35)
    M["licht_spitze"] = P("Licht_Spitze", (1.0, 0.98, 0.93), rough=0.1, emit=LICHTER["Licht_Spitze"][0], emit_strength=11.0)
    M["licht_schluss"] = P("Licht_Schluss", (0.55, 0.0, 0.0), rough=0.1, emit=LICHTER["Licht_Schluss"][0], emit_strength=7.0)
    M["licht_fern"] = P("Licht_Fernlicht", (0.62, 0.60, 0.54), rough=0.15, metal=0.3, emit=LICHTER["Licht_Fernlicht"][0], emit_strength=0.0)
    M["anzeige_feld"] = P("Anzeige Feld schwarz", (0.006, 0.0065, 0.007), rough=0.35)
    M["balg"] = P("Faltenbalg", (0.030, 0.031, 0.034), rough=0.85)
    M["kupplung"] = P("Kupplung", (0.060, 0.060, 0.061), rough=0.5, metal=0.6)
    M["kupplung_hell"] = P("Kupplung Stirnplatte", (0.30, 0.31, 0.32), rough=0.40, metal=0.8)
    M["kegel"] = P("Kupplung Kegel", (0.30, 0.33, 0.37), rough=0.42, metal=0.55)
    M["kontaktkasten"] = P("Kontaktkasten", (0.013, 0.014, 0.016), rough=0.35, coat=0.4)
    M["stahl"] = P("Stahl", (0.30, 0.29, 0.28), rough=0.4, metal=0.9)
    M["messing"] = P("Messing matt", srgb(142, 128, 88), rough=0.42, metal=0.75)
    M["kabel"] = P("Kabel", (0.012, 0.012, 0.013), rough=0.6)
    M["kabel_rot"] = P("Kabel rot", srgb(150, 60, 30), rough=0.5)
    M["griff_rot"] = P("Griff rot", srgb(196, 18, 20), rough=0.35, coat=0.4)
    M["weiss"] = P("Weiss", srgb(238, 239, 236), rough=0.4)
    M["gelb"] = P("Gelb Warnung", srgb(246, 200, 20), rough=0.4)
    M["gewebe"] = P("Makrofon Gitter", (0.20, 0.19, 0.17), rough=0.55, metal=0.6)
    M["tuer_rahmen"] = P("Tuerrahmen", srgb(150, 154, 156), rough=0.4, metal=0.3)
    M["tuer_innenseite"] = P("Tuer Innenseite", srgb(204, 22, 24), rough=0.40)
    M["taster_ring"] = P("Taster Ring", srgb(60, 63, 66), rough=0.4, metal=0.4)
    M["licht_taster"] = P("Licht_Tuertaster", (0.06, 0.26, 0.10), rough=0.2, emit=LICHTER["Licht_Tuertaster"][0], emit_strength=0.0)
    M["licht_tuersignal"] = P("Licht_Tuersignal", (0.45, 0.18, 0.03), rough=0.15, emit=LICHTER["Licht_Tuersignal"][0], emit_strength=0.0)
    M["stirnwand"] = P("Stirnwand", srgb(62, 66, 70), rough=0.6)
    M["riffelblech"] = P("Riffelblech", (0.36, 0.37, 0.38), rough=0.4, metal=0.8)
    M["isolator"] = P("Isolator grau", srgb(176, 180, 182), rough=0.45)
    M["isolator_rot"] = P("Isolator braunrot", srgb(120, 52, 42), rough=0.4, coat=0.4)
    M["kupfer"] = P("Kupferlitze", srgb(168, 104, 68), rough=0.4, metal=0.9)
    M["stromabnehmer"] = P("Stromabnehmer", srgb(44, 58, 92), rough=0.42, coat=0.3)
    M["kohle"] = P("Schleifleiste", (0.02, 0.02, 0.022), rough=0.7)
    # Drehgestelle und Unterflur
    M["drehgestell"] = P("Drehgestell", srgb(66, 69, 72), rough=0.60, metal=0.15)
    M["drehgestell_grau"] = P("Drehgestell hell", srgb(92, 96, 100), rough=0.55, metal=0.2)
    M["daempfer"] = P("Daempfer hell", srgb(196, 199, 200), rough=0.32, metal=0.35)
    M["daempfer_dunkel"] = P("Daempfer dunkel", srgb(52, 55, 58), rough=0.45, metal=0.2)
    M["luftfeder"] = P("Luftfeder", (0.018, 0.018, 0.020), rough=0.7)
    M["rad"] = P("Rad", srgb(92, 84, 76), rough=0.55, metal=0.55)
    M["lauf"] = P("Lauffläche", srgb(176, 176, 174), rough=0.22, metal=1.0)
    M["bremsscheibe"] = P("Bremsscheibe", (0.30, 0.29, 0.28), rough=0.32, metal=0.9)
    M["motor"] = P("Fahrmotor", srgb(58, 62, 66), rough=0.55, metal=0.25)
    M["trog"] = P("Unterflurkasten", srgb(84, 88, 92), rough=0.55, coat=0.15)
    M["trog_dunkel"] = P("Unterflur dunkel", srgb(40, 42, 45), rough=0.65)
    _innen(M); _FERTIG[:] = [(M, L)]; return M, L


def _innen(M):
    """Fahrgastraum und Führerstand (Farben nach den Pressefotos)."""
    try: import innenbilder as IB
    except ImportError: IB = None
    P = neu; B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k)
    M["innen_wand"] = P("Innenwand", srgb(222, 223, 221), rough=0.5); M["innen_decke"] = P("Decke", srgb(232, 233, 232), rough=0.55); M["innen_grau"] = P("Innen grau", srgb(150, 154, 157), rough=0.5); M["innen_dunkel"] = P("Innen dunkel", srgb(48, 51, 55), rough=0.55); M["innen_blau"] = P("Innen blau", srgb(36, 74, 132), rough=0.45)
    M["edelstahl"] = P("Edelstahl", srgb(182, 185, 187), rough=0.28, metal=0.95); M["alu"] = P("Aluminium innen", srgb(196, 198, 199), rough=0.35, metal=0.7); M["glas_innen"] = P("Glas innen", (0.70, 0.80, 0.82), rough=0.02, alpha=0.07, spec=0.5); M["glas_matt"] = P("Glas geaetzt", srgb(226, 230, 230), rough=0.7, alpha=0.40)
    M["schale"] = P("Sitzschale", srgb(168, 172, 175), rough=0.45); M["kopf_leder"] = P("Kopfteil Leder dunkelgrau", srgb(62, 64, 68), rough=0.6); M["kopf_erste"] = P("Kopfteil 1. Klasse", srgb(104, 118, 134), rough=0.6); M["sitz_griff"] = P("Sitzgriff hell", srgb(206, 209, 210), rough=0.4); M["armlehne"] = P("Armlehne", srgb(56, 59, 63), rough=0.55); M["sitz_fuss"] = P("Sitzfuss", srgb(120, 125, 129), rough=0.4, metal=0.3); M["armlehne_grau"] = P("Armlehne grau", srgb(142, 149, 152), rough=0.45); M["schale_dunkel"] = P("Sitzschale dunkel", srgb(96, 101, 103), rough=0.6); M["konsole"] = P("Tischkonsole", srgb(128, 138, 147), rough=0.5)
    M["innenlicht"] = P("Innenlicht", (1.0, 1.0, 1.0), rough=0.3, emit=LICHTER["Innenlicht"][0], emit_strength=LICHTER["Innenlicht"][1]); M["leselampe"] = P("Licht_Leselampen", srgb(240, 232, 208), rough=0.15, emit=LICHTER["Licht_Leselampen"][0], emit_strength=0.0)
    M["pult"] = P("Fuehrerpult anthrazit", srgb(52, 55, 60), rough=0.55); M["pult_hell"] = P("Fuehrerpult grau", srgb(150, 155, 159), rough=0.5); M["stoff_tf"] = P("Tf-Sitz", srgb(40, 46, 60), rough=0.95); M["rollo"] = P("Rollo", srgb(226, 228, 224), rough=0.8); M["tf_wand"] = P("Fuehrerstand Wand", srgb(198, 202, 203), rough=0.55)
    M["licht_fst"] = P("Licht_Fuehrerstand", (0.92, 0.92, 0.90), rough=0.3, emit=LICHTER["Licht_Fuehrerstand"][0], emit_strength=0.0)
    M["rot_notruf"] = P("Notbremse rot", srgb(206, 24, 22), rough=0.3, coat=0.5); M["gruen"] = P("Gruen", srgb(24, 150, 78), rough=0.45)
    if IB: IB.materialien(M, B, P)
