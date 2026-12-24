"""Materialien des Talent 2 (PBR, glTF-tauglich), DB Regio Verkehrsrot, Franken-Thüringen-Express. Grundvorrat vom Desiro HC,
Farben des 442 aus den Fotos 442 270 und 442 769. Die Namen der Lichter sind dieselben wie bei den anderen Zügen."""
import sys
import bpy
import numpy as np
import flaechen442          # setzt die Suchpfade
import bau
from material import srgb

import materialhc as MH
from materialhc import neu, LICHTER, lichter_liste
_FERTIG = []
RAL7035 = srgb(203, 208, 204)


def materialien():
    if bpy.data.materials.get("Lack Verkehrsrot") and _FERTIG: return _FERTIG[0]
    alt = sys.modules.get("innenbilder"); sys.modules["innenbilder"] = None          # Bilder des Desiro-Innenraums nicht laden
    try: M, L = MH.materialien()
    finally:
        if alt is None: sys.modules.pop("innenbilder", None)
        else: sys.modules["innenbilder"] = alt
    P = neu
    M["maske"] = P("Lack Maske grau", srgb(98, 99, 101), rough=0.52, coat=0.12, coat_rough=0.35)
    M["siebdruck"] = P("Scheibe Rand anthrazit", srgb(58, 58, 60), rough=0.12, coat=1.0, coat_rough=0.0)
    M["band"] = P("Lack Fensterband dunkelgrau", srgb(58, 60, 62), rough=0.22, coat=1.0, coat_rough=0.02)
    M["leiste"] = P("Lack lichtgrau", RAL7035, rough=0.34, coat=0.6, coat_rough=0.08)
    M["verkleidung"] = P("Dachverkleidung lichtgrau", RAL7035, rough=0.42, coat=0.4, coat_rough=0.12)
    M["schuerze"] = M["leiste"]
    M["tuer"] = P("Lack Tuer lichtgrau", RAL7035, rough=0.28, coat=0.9, coat_rough=0.04)
    M["pflug"] = P("Lack Bahnraeumer grau", srgb(75, 80, 82), rough=0.55, coat=0.2, coat_rough=0.3)
    M["puffer"] = P("Aufkletterschutz", srgb(112, 112, 113), rough=0.45, metal=0.35)
    M["dach"] = P("Dach grau", srgb(118, 122, 124), rough=0.62, coat=0.1)
    M["dachgeraet"] = P("Dachgeraet", srgb(66, 70, 74), rough=0.55, metal=0.15)
    M["dachgeraet_hell"] = P("Dachgeraet hell", srgb(150, 154, 156), rough=0.45, metal=0.3)
    M["leuchte_gehaeuse"] = P("Leuchte Gehaeuse", srgb(92, 95, 98), rough=0.38, metal=0.3)
    M["leuchte_dunkel"] = P("Leuchte dunkel", (0.020, 0.021, 0.023), rough=0.4)
    M["reflektor"] = P("Reflektor", (0.86, 0.87, 0.88), rough=0.09, metal=1.0)
    M["rahmen_nische"] = M["nische"]
    M["glas_hc"] = P("Glas Fenster", (0.013, 0.015, 0.017), rough=0.012, alpha=0.60, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_klar"] = P("Glas Fenster innen", (0.30, 0.33, 0.33), rough=0.02, alpha=0.07, spec=0.6)          # Innenscheibe: von innen fast klar, die dunkle Außenscheibe ist nur von außen sichtbar
    for k in ("glas_hc", "glas_klar", "glas_fst"): M[k].use_backface_culling = True
    M["glas_front"] = P("Glas Front", (0.030, 0.033, 0.036), rough=0.01, alpha=0.30, spec=0.9, coat=1.0, coat_rough=0.0)
    M["schlauch"] = P("Schlauch braun", srgb(70, 58, 52), rough=0.75)
    M["klima_hell"] = P("Klimageraet hell", srgb(166, 169, 170), rough=0.42, metal=0.25)
    M["schlauch_hell"] = P("Schlauch hell", srgb(186, 184, 176), rough=0.6)
    M["stromabnehmer"] = P("Stromabnehmer", srgb(62, 65, 69), rough=0.42, coat=0.2)
    M["balg"] = P("Faltenbalg", srgb(70, 72, 75), rough=0.85)
    M["balg_innen"] = P("Faltenbalg innen", srgb(118, 121, 126), rough=0.75)
    M["tuer_innenseite"] = P("Tuer Innenseite rot", srgb(206, 20, 22), rough=0.36, coat=0.3)
    M["drehgestell"] = P("Drehgestell schwarz", srgb(40, 42, 44), rough=0.42, metal=0.10)          # Werksfoto Bombardier: alles schwarz lackiert
    M["drehgestell_grau"] = P("Drehgestell Beschlag", srgb(78, 81, 84), rough=0.45, metal=0.45)
    M["daempfer_dunkel"] = P("Daempfer schwarz", srgb(30, 31, 33), rough=0.36, metal=0.15)
    M["rad"] = P("Rad Stahl", srgb(96, 96, 98), rough=0.48, metal=0.65)
    M["motor"] = P("Fahrmotor schwarz", srgb(48, 50, 52), rough=0.50, metal=0.15)
    M["stirnwand"] = P("Stirnwand", srgb(58, 60, 63), rough=0.65)
    import innenbilder442 as IB; IB.materialien(M, P); _FERTIG[:] = [(M, L)]; return M, L
