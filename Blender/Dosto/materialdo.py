"""Stoffe der Doppelstockwagen. Grundstock sind die Stoffe der Lok (material193); hier kommen Lack, Fahrgastraum und Anzeigen dazu."""
import bpy
import flaechendo          # noqa: F401  setzt die Suchpfade
import bau
from material import srgb
from materialhc import neu

ROT, HELL, DUNKEL, DACH = (203, 12, 19), (205, 208, 205), (82, 86, 90), (118, 123, 126)


def stoffe(M):
    """Ergänzte Kopie des Stoffverzeichnisses; Schlüssel gleich denen der anderen Züge, damit gemeinsame Bausteine passen."""
    D = dict(M); P = neu
    D["lack"] = P("Dosto Lack Verkehrsrot", srgb(*ROT), rough=0.27, coat=0.9, coat_rough=0.05); D["band"] = D["streifen"] = P("Dosto Lack lichtgrau", srgb(*HELL), rough=0.33, coat=0.7, coat_rough=0.07); D["schuerze"] = P("Dosto Lack dunkelgrau", srgb(*DUNKEL), rough=0.42, coat=0.4, coat_rough=0.12)
    D["dach"] = P("Dosto Lack Dach", srgb(*DACH), rough=0.42, coat=0.35, coat_rough=0.15); D["gelb_klasse"] = P("Dosto Streifen 1. Klasse", srgb(238, 180, 20), rough=0.33, coat=0.6, coat_rough=0.07); D["tuer"] = P("Dosto Lack Tuer", srgb(208, 211, 208), rough=0.30, coat=0.8, coat_rough=0.06)
    D["lack_innen"] = P("Dosto rot dunkel", srgb(112, 8, 9), rough=0.55); D["fuge_rot"] = P("Dosto Fuge rot", srgb(92, 5, 7), rough=0.6); D["fuge"] = P("Dosto Fuge", (0.010, 0.010, 0.011), rough=0.8); D["fuge_grau"] = P("Dosto Fuge grau", srgb(96, 100, 101), rough=0.6); D["fuge_dach"] = P("Dosto Fuge Dach", srgb(70, 74, 77), rough=0.6)
    D["rahmen"] = P("Dosto Fensterrahmen", (0.0135, 0.014, 0.0155), rough=0.36, coat=0.3, coat_rough=0.1); D["gummi"] = P("Dosto Fenstergummi", srgb(40, 43, 47), rough=0.55); D["klemmprofil"] = P("Dosto Klemmprofil", srgb(196, 200, 200), rough=0.35, metal=0.35, coat=0.2); D["rahmen_schwarz"] = P("Dosto Rahmen schwarz", (0.010, 0.0105, 0.012), rough=0.32, coat=0.5)
    D["glas_hc"] = D["glas"] = P("Glas Dosto Fenster", (0.018, 0.024, 0.026), rough=0.012, alpha=0.40, spec=1.0, coat=1.0, coat_rough=0.0); D["glas_front"] = P("Glas Dosto Front", (0.013, 0.017, 0.020), rough=0.01, alpha=0.26, spec=0.8, coat=1.0, coat_rough=0.0); D["glas_leuchte"] = P("Glas Dosto Leuchte", (0.10, 0.11, 0.12), rough=0.02, alpha=0.12, spec=1.0, coat=1.0, coat_rough=0.0)
    D["gitter"] = P("Dosto Gitter schwarz", (0.018, 0.019, 0.021), rough=0.5, metal=0.4); D["nische"] = P("Dosto Nische", (0.010, 0.010, 0.011), rough=0.9); D["wulst"] = P("Dosto Gummiwulst", (0.021, 0.022, 0.024), rough=0.62, coat=0.12, coat_rough=0.4); D["stirnwand"] = P("Dosto Stirnwand grau", srgb(150, 154, 155), rough=0.5)
    D["unterflur"] = P("Dosto Unterflur", srgb(56, 58, 60), rough=0.62); D["trog_dunkel"] = P("Dosto Unterboden", srgb(38, 40, 42), rough=0.7); D["dg_do"] = P("Dosto Drehgestell", srgb(74, 74, 73), rough=0.60, metal=0.12); D["dg_dunkel"] = P("Dosto Drehgestell dunkel", srgb(46, 46, 46), rough=0.62, metal=0.12)
    D["bauteil"] = P("Dosto Bauteil grau", srgb(104, 104, 102), rough=0.5, metal=0.2); D["luftfeder"] = P("Dosto Luftfeder", (0.020, 0.020, 0.022), rough=0.7); D["feder"] = P("Dosto Feder", srgb(44, 44, 45), rough=0.45, metal=0.2); D["rad"] = P("Dosto Rad", srgb(100, 90, 80), rough=0.50, metal=0.55); D["lauf"] = P("Dosto Laufflaeche", srgb(176, 176, 174), rough=0.22, metal=1.0); D["bremsscheibe"] = P("Dosto Bremsscheibe", (0.30, 0.29, 0.28), rough=0.32, metal=0.9)
    D["bauteil_dunkel"] = P("Dosto Bauteil dunkel", srgb(66, 67, 68), rough=0.55, metal=0.15); D["kabel_hell"] = P("Dosto Kabel hell", srgb(120, 118, 112), rough=0.6); D["glas_rot"] = P("Dosto Schlusslichtglas", (0.060, 0.004, 0.005), rough=0.10, coat=0.8, coat_rough=0.02); D["gitterlamelle"] = P("Dosto Gitter Lamelle", srgb(112, 116, 119), rough=0.45, metal=0.3); D["taster_gruen"] = P("Dosto Taster gruen", srgb(40, 160, 70), rough=0.35, coat=0.4); D["tuerlaibung"] = P("Dosto Tuerlaibung", srgb(150, 154, 155), rough=0.45, metal=0.2); D["rot_punkt"] = P("Dosto Punkt rot", srgb(214, 24, 24), rough=0.4)
    D["traeger"] = P("Dosto Lampentraeger", (0.0125, 0.013, 0.0145), rough=0.22, coat=0.7, coat_rough=0.03); D["glas_leuchte_grau"] = P("Dosto Dachlampe Rahmen", srgb(92, 97, 101), rough=0.30, coat=0.5); D["anzeige_grund"] = P("Dosto Anzeige Grund", srgb(26, 30, 26), rough=0.55)
    D["puffer"] = P("Dosto Puffer", srgb(52, 53, 54), rough=0.55, metal=0.25); D["pufferteller"] = P("Dosto Pufferteller", srgb(72, 71, 70), rough=0.48, metal=0.35); D["pufferkasten"] = P("Dosto Pufferverkleidung", srgb(70, 73, 76), rough=0.45, coat=0.25)
    D["weiss"] = P("Dosto weiss", srgb(238, 239, 236), rough=0.4); D["gelb"] = P("Dosto gelb", srgb(246, 196, 16), rough=0.4); D["kabel"] = P("Dosto Kabel", (0.014, 0.014, 0.015), rough=0.6); D["schraube"] = P("Dosto Schraube", (0.45, 0.46, 0.47), rough=0.33, metal=0.9); D["edelstahl"] = P("Dosto Edelstahl", srgb(184, 187, 188), rough=0.28, metal=0.95); D["alu"] = P("Dosto Aluminium", srgb(190, 193, 194), rough=0.35, metal=0.75)
    D["tuer_innen"] = P("Dosto Tuer innen", srgb(206, 208, 206), rough=0.45, coat=0.2)
    D["reflektor"] = M.get("reflektor") or P("Reflektor", (0.86, 0.87, 0.88), rough=0.09, metal=1.0)
    for k, n in (("licht_spitze", "Licht_Spitze_hinten"), ("licht_fern", "Licht_Fernlicht_hinten"), ("licht_schluss", None)):          # Zugende: weiß aus, rot an, umschaltbar
        m = M[k] if n is None else bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n; m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
        D[k + "_h"] = m
    return D
