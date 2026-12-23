"""Materialien des 612 (PBR, glTF-tauglich) in DB Verkehrsrot. Grundsatz und Namen der Lichter wie beim
Modell der BR 1440, damit ein Spiel beide Züge gleich ansteuern kann."""
import bpy
import numpy as np
import bau
import material as MT
from bau import principled
from material import srgb

bau.KANTEN_FEIN = 0.007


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
    "Zugziel": ("Textur", 3.0, True),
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
    _innen(M); _FERTIG[:] = [(M, L)]; return M, L


def _innen(M):
    """Fahrgastraum und Führerstand (Farben nach dem Foto „Raucherabteil 612“, Kunstlicht herausgerechnet)."""
    import sitze612 as SI
    P = neu; B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k)
    M["innen_wand"] = P("Innenwand 612", srgb(226, 221, 206), rough=0.55); M["innen_lippe"] = P("Innenwand Rahmen", srgb(231, 227, 214), rough=0.45); M["innen_paneel"] = P("Innenwand Paneel", srgb(218, 213, 198), rough=0.55); M["innen_decke"] = P("Decke 612", srgb(236, 234, 226), rough=0.6)
    M["innen_grau"] = P("Innen grau", srgb(150, 153, 150), rough=0.5); M["innen_dunkel"] = P("Innen dunkel", srgb(46, 47, 50), rough=0.6); M["lochblech"] = B("Heizung Lochblech", lochbild(), rough=0.5); M["sockel"] = P("Sockelleiste", srgb(70, 72, 76), rough=0.7)
    M["schale"] = P("Sitzschale 612", srgb(203, 199, 187), rough=0.5); M["sitz_grau"] = P("Sitzgestell", srgb(146, 148, 146), rough=0.45, metal=0.1); M["sitz_fuss"] = P("Sitzfuss", srgb(82, 87, 97), rough=0.45, metal=0.15); M["sitz_unten"] = P("Sitz Unterseite", srgb(58, 60, 64), rough=0.7); M["blaugrau"] = P("Abfallklappe", srgb(126, 138, 156), rough=0.35, metal=0.3)
    M["holz"] = P("Buche Armlehne", srgb(216, 160, 98), rough=0.35, coat=0.35, coat_rough=0.15); M["holz_kante"] = P("Buche Kante", srgb(232, 205, 150), rough=0.45); M["holz_tisch"] = B("Buche Tisch", SI.holzbild(), rough=0.38, coat=0.25); M["stoff"] = B("Sitzstoff 612", SI.stoffbild(), rough=0.95); M["stoff_lende"] = B("Sitzstoff Lende", SI.rippenbild(), rough=0.95)
    M["boden"] = B("Bodenbelag 612", bodenbild(), rough=0.62); M["boden_noppen"] = B("Bodenbelag Noppen", bodenbild(True), rough=0.6); M["alu"] = P("Aluminium innen", srgb(196, 195, 188), rough=0.34, metal=0.75); M["edelstahl"] = P("Edelstahl", srgb(172, 175, 178), rough=0.3, metal=0.9)
    M["glas_innen"] = P("Glas innen 612", (0.86, 0.92, 0.92), rough=0.02, alpha=0.10, spec=0.6); M["glas_matt"] = P("Glas geaetzt", srgb(226, 226, 218), rough=0.8, alpha=0.42); M["loescher_rot"] = P("Feuerloescher rot", srgb(206, 24, 22), rough=0.25, coat=0.6, coat_rough=0.05)
    M["taste_orange"] = P("Taster orange", srgb(255, 170, 30), rough=0.3, emit=(1.0, 0.45, 0.04), emit_strength=3.0); M["leselampe"] = P("Licht_Leselampen", srgb(240, 226, 186), rough=0.15, emit=LICHTER["Licht_Leselampen"][0], emit_strength=0.0); M["innenlicht"] = P("Innenlicht", (1.0, 1.0, 1.0), rough=0.3, emit=LICHTER["Innenlicht"][0], emit_strength=LICHTER["Innenlicht"][1])
    M["silber"] = P("Silber Kunststoff", srgb(186, 188, 189), rough=0.42, metal=0.25); M["stange"] = P("Haltestange 612", srgb(226, 180, 26), rough=0.35, coat=0.4)

    # Führerstand
    M["pult_blau"] = P("Fuehrerpult blau 612", srgb(42, 74, 134), rough=0.45, coat=0.2, coat_rough=0.3); M["pult_tafel"] = P("Fuehrerpult Tafel", srgb(58, 63, 72), rough=0.5); M["pult_platte"] = P("Fuehrerpult Platte", srgb(150, 157, 165), rough=0.45); M["stoff_tf"] = P("Tf-Sitz 612", srgb(38, 48, 78), rough=0.95); M["tf_wand"] = P("Fuehrerstand Wand", srgb(206, 208, 204), rough=0.55); M["rollo"] = P("Rollo", srgb(228, 220, 196), rough=0.8); M["punkt_gruen"] = P("Plakette gruen", srgb(24, 150, 78), rough=0.5)
    M["licht_fst"] = P("Licht_Fuehrerstand", (0.90, 0.90, 0.86), rough=0.3, emit=LICHTER["Licht_Fuehrerstand"][0], emit_strength=0.0)


def bodenbild(noppen=False, n=512, seed=6):
    """Blaugrauer Bodenbelag mit feinen Sprenkeln, 1 m Kantenlänge; an Einstieg und Gang mit flachen Noppen."""
    r = np.random.default_rng(seed); a = np.full((n, n, 3), (98, 101, 108.0)); a += r.normal(0, 3.5, (n, n, 1))
    for f, k in (((38, 41, 48), 5200), ((146, 150, 156), 2600), ((70, 84, 118), 1800)): i, j = r.integers(0, n, (2, k)); a[i, j] = f; a[(i + 1) % n, j] = (a[(i + 1) % n, j] + f) / 2
    if noppen:
        t = 512 // 32; y, x = np.mgrid[0:n, 0:n]; d = np.minimum(np.hypot((x % (2 * t)) - t, (y % (2 * t)) - t), np.hypot(((x + t) % (2 * t)) - t, ((y + t) % (2 * t)) - t)); a += np.where(d < 7.5, 5.0, 0)[..., None]; a[(d >= 7.5) & (d < 9.0)] *= 0.86
    return np.clip(a, 0, 255).astype(np.uint8)


def lochbild(n=64):
    """Heizungsabdeckung: graues Blech mit versetzten Langlöchern, Kachel 5 x 5 cm."""
    y, x = np.mgrid[0:n, 0:n]; k = n // 4; r = (y // k) % 2; u = np.abs((x + r * k) % (2 * k) - k) - k * 0.42; v = np.abs(y % k - k / 2 + 0.5); d = np.hypot(np.maximum(u, 0), v); m = np.clip(k * 0.17 - d + 0.5, 0, 1)[..., None]; return (np.array([152, 151, 144.0]) * (1 - m) + np.array([26, 27, 28.0]) * m).astype(np.uint8)
