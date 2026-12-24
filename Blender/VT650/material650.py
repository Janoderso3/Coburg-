"""Materialien des VT 650 agilis (PBR, glTF-tauglich). Grundvorrat und Namen der Lichter wie bei den anderen Zügen; Lackfarben
nach Fotos der Wagen 650 725 und 650 728, verglichen mit der lichtgrauen Seitenwand als Bezug."""
import sys
import bpy
import flaechen650          # noqa: F401  setzt die Suchpfade
import bau                  # noqa: F401
from material import srgb

import materialhc as MH
from materialhc import neu, lichter_liste          # noqa: F401

_FERTIG = []


def materialien():
    if bpy.data.materials.get("Lack Verkehrsrot") and _FERTIG: return _FERTIG[0]
    alt = sys.modules.get("innenbilder"); sys.modules["innenbilder"] = None          # Bilder des Desiro-Innenraums nicht laden
    try: M, L = MH.materialien()
    finally:
        if alt is None: sys.modules.pop("innenbilder", None)
        else: sys.modules["innenbilder"] = alt
    P = neu
    M["lack"] = P("Lack lichtgrau", srgb(208, 210, 206), rough=0.30, coat=0.8, coat_rough=0.05)
    M["gruen"] = P("Lack gelbgruen", srgb(218, 227, 34), rough=0.30, coat=0.8, coat_rough=0.05)
    M["grau"] = P("Lack dunkelgrau", srgb(100, 109, 115), rough=0.32, coat=0.8, coat_rough=0.06)
    M["grau_matt"] = P("Schuerze dunkelgrau", srgb(66, 72, 78), rough=0.50, coat=0.25, coat_rough=0.25)
    M["lack_innen"] = P("Lack innen dunkel", srgb(48, 52, 56), rough=0.6)
    M["band"] = P("Fensterband schwarz", (0.0125, 0.0135, 0.0150), rough=0.10, coat=1.0, coat_rough=0.0)
    M["tuer"] = P("Lack Tuer gelbgruen", srgb(218, 227, 34), rough=0.28, coat=0.9, coat_rough=0.04)
    M["dach"] = P("Dach lichtgrau", srgb(198, 201, 198), rough=0.48, coat=0.3, coat_rough=0.15)
    M["dachgeraet"] = P("Klimageraet weissgrau", srgb(216, 219, 217), rough=0.42, coat=0.4, coat_rough=0.12)
    M["siebdruck"] = P("Scheibe Rand schwarz", (0.010, 0.012, 0.015), rough=0.08, coat=1.0, coat_rough=0.0)
    M["reflektor"] = P("Reflektor", (0.86, 0.87, 0.88), rough=0.09, metal=1.0)
    M["leuchte_dunkel"] = P("Leuchte dunkel", (0.020, 0.021, 0.023), rough=0.4)
    M["glas_hc"] = P("Glas Fenster", (0.015, 0.018, 0.019), rough=0.012, alpha=0.50, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_klar"] = P("Glas Fenster innen", (0.30, 0.33, 0.33), rough=0.02, alpha=0.07, spec=0.6)          # Innenscheibe: von innen fast klar, die getönte Außenscheibe ist nur von außen sichtbar
    M["glas_front"] = P("Glas Front", (0.030, 0.036, 0.040), rough=0.01, alpha=0.20, spec=0.9, coat=1.0, coat_rough=0.0)
    for k in ("glas_hc", "glas_klar", "glas_fst"): M[k].use_backface_culling = True
    M["jalousie"] = P("Jalousie schwarz", srgb(40, 42, 46), rough=0.32, metal=0.35)
    M["spiegel"] = P("Spiegelgehaeuse schwarz", (0.018, 0.019, 0.021), rough=0.26, coat=0.7, coat_rough=0.10)
    M["puffer"] = P("Puffer", srgb(74, 72, 70), rough=0.55, metal=0.45)
    M["pufferkasten"] = P("Pufferkasten Edelstahl", srgb(186, 184, 178), rough=0.30, metal=0.85)
    M["pufferteller"] = P("Pufferteller Gleitplatte", srgb(58, 57, 56), rough=0.42, metal=0.35)
    M["kupplung"] = P("Schraubenkupplung", srgb(62, 66, 72), rough=0.48, metal=0.45)
    M["schlauch"] = P("Bremsschlauch", (0.014, 0.014, 0.015), rough=0.62)
    M["hahn"] = P("Hahn Metall", srgb(168, 170, 170), rough=0.35, metal=0.85)
    M["drehgestell"] = P("Drehgestell", srgb(62, 64, 65), rough=0.62, metal=0.15)
    M["drehgestell_grau"] = P("Drehgestell Beschlag", srgb(84, 87, 88), rough=0.50, metal=0.40)
    M["daempfer_dunkel"] = P("Daempfer schwarz", srgb(34, 35, 37), rough=0.40, metal=0.15)
    M["rad"] = P("Rad Stahl", srgb(96, 94, 92), rough=0.50, metal=0.60)
    M["unterflur"] = P("Unterflur grau", srgb(88, 91, 92), rough=0.60, metal=0.10)
    M["unterflur_dunkel"] = P("Unterflur Kasten dunkel", srgb(46, 48, 50), rough=0.70)
    M["tank"] = P("Tank", srgb(104, 107, 107), rough=0.55, metal=0.25)
    M["druckluft"] = P("Druckluftbehaelter", srgb(78, 81, 82), rough=0.48, metal=0.20)
    M["motorblock"] = P("Motor", srgb(92, 94, 90), rough=0.55, metal=0.35)
    M["auspuff"] = P("Auspuff Edelstahl", srgb(176, 172, 164), rough=0.34, metal=0.90)
    M["federn"] = P("Schraubenfeder", srgb(48, 50, 52), rough=0.45, metal=0.2)
    M["orange_licht"] = P("Melder gelb", srgb(236, 176, 40), rough=0.25, coat=0.6)
    M["magnet"] = P("PZB-Magnet", srgb(66, 67, 68), rough=0.55, metal=0.1)
    M["tuer_rahmen"] = P("Tuerrahmen", srgb(120, 124, 126), rough=0.45, metal=0.3)
    M["tuer_innenseite"] = P("Tuer Innenseite", srgb(204, 206, 202), rough=0.40, coat=0.3, coat_rough=0.15)
    M["sperrholz"] = P("Innen Schaum", srgb(120, 122, 122), rough=0.8)
    def lebt(m):
        try: return bool(m.name)
        except ReferenceError: return False
    for k in [k for k, m in M.items() if not lebt(m)]: del M[k]          # Namen, deren Material oben ersetzt wurde
    try: import innenbilder650 as IB
    except ImportError: IB = None
    if IB: IB.materialien(M, P)
    _FERTIG[:] = [(M, L)]; return M, L
