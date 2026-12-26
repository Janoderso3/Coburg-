"""Materialien des ICE T (PBR, glTF-tauglich): Lichtgrau RAL 7035, Streifen Verkehrsrot, am Kopf Grün (seit 2019) oder Rot.
Grundvorrat vom Desiro HC; die Namen der schaltbaren Lichter sind dieselben wie bei den anderen Zügen."""
import sys
import bpy
import flaechen411          # setzt die Suchpfade
import bau
from material import srgb
import materialhc as MH
from materialhc import neu

_FERTIG = []
RAL7035 = srgb(208, 212, 209)
GRUEN, ROT = srgb(52, 160, 62), srgb(200, 18, 26)
LICHTER = dict(MH.LICHTER)
for _k in ("Licht_Anzeige_Tacho", "Licht_Anzeige_EBuLa", "Licht_Anzeige_Technik", "Licht_Anzeige_Zugfunk"): LICHTER.pop(_k, None)
LICHTER.update({
    "Licht_Reservierung": ("Textur", 2.2, True),          # Platznummern und Reservierungsanzeigen
    "Licht_Ablage": ((1.0, 0.94, 0.84), 2.5, True),          # Lichtband unter den Gepäckablagen
    "Licht_Restaurant": ((1.0, 0.86, 0.66), 5.0, True),          # Tisch- und Wandlampen im Bordrestaurant
    "Licht_WC_Anzeige": ("Textur", 1.5, True),
    "Licht_Pult": ("Textur", 0.9, True),          # Bildschirme im Führerstand
    "Licht_Pult_Tasten": ("Textur", 1.2, True)})


def lichter_liste(): return {n: dict(farbe=list(f) if not isinstance(f, str) else f, staerke=s, an=an) for n, (f, s, an) in LICHTER.items()}


def materialien():
    if bpy.data.materials.get("Lack Lichtgrau ICE") and _FERTIG: return _FERTIG[0]
    alt = sys.modules.get("innenbilder"); sys.modules["innenbilder"] = None          # Bilder des Desiro-Innenraums nicht laden
    try: M, L = MH.materialien()
    finally:
        if alt is None: sys.modules.pop("innenbilder", None)
        else: sys.modules["innenbilder"] = alt
    P = neu
    # ---- außen
    M["lack"] = P("Lack Lichtgrau ICE", RAL7035, rough=0.24, coat=1.0, coat_rough=0.025)
    M["klappe_innen"] = P("GFK innen", srgb(150, 152, 150), rough=0.8)
    M["streifen_rot"] = P("Streifen Verkehrsrot", ROT, rough=0.24, coat=1.0, coat_rough=0.03)
    M["streifen_kopf"] = P("Streifen_Kopf", GRUEN, rough=0.24, coat=1.0, coat_rough=0.03)
    M["dach"] = P("Dach Lichtgrau ICE", srgb(200, 204, 202), rough=0.42, coat=0.4, coat_rough=0.12)
    M["schuerze"] = P("Schuerze Lichtgrau", srgb(196, 200, 198), rough=0.38, coat=0.5, coat_rough=0.10)
    M["wanne"] = P("Unterflurwanne grau", srgb(112, 119, 121), rough=0.48, coat=0.25, coat_rough=0.2)
    M["band"] = P("Glasband schwarz", (0.0105, 0.0125, 0.0155), rough=0.05, coat=1.0, coat_rough=0.0)
    M["siebdruck"] = P("Scheibe Rand schwarz", (0.010, 0.012, 0.015), rough=0.06, coat=1.0, coat_rough=0.0)
    M["steg_grau"] = P("Scheibensteg grau", srgb(120, 126, 132), rough=0.35, coat=0.5)
    M["rahmen_grau"] = P("Fensterrahmen grau", srgb(108, 113, 118), rough=0.38, metal=0.35)
    M["leuchte_weiss"] = P("Leuchte Druckrand", srgb(214, 219, 219), rough=0.12, coat=1.0, coat_rough=0.0)
    M["leuchte_innen"] = P("Leuchte innen", srgb(150, 150, 152), rough=0.30, metal=0.55)
    M["glas_scheinwerfer"] = P("Glas Scheinwerfer", (0.42, 0.29, 0.25), rough=0.02, alpha=0.11, spec=1.0, coat=1.0, coat_rough=0.0)          # bedampfte Heizscheibe, schimmert kupfern
    M["reflektor"] = P("Reflektor", (0.86, 0.87, 0.88), rough=0.09, metal=1.0)
    M["schriftgrau"] = P("Schrift ICE", srgb(134, 149, 152), rough=0.3, coat=0.8, coat_rough=0.05)
    M["schriftgrau_hell"] = P("Schrift ICE hell", srgb(172, 176, 176), rough=0.3, coat=0.8, coat_rough=0.05)
    M["rahmen_anzeige"] = P("Anzeige Rahmen", (0.022, 0.020, 0.026), rough=0.25, coat=0.6)
    M["gelb_klasse"] = P("Lack Streifen 1. Klasse", srgb(240, 182, 24), rough=0.30, coat=0.7, coat_rough=0.05)
    M["glas_hc"] = P("Glas Fenster", (0.013, 0.016, 0.019), rough=0.010, alpha=0.55, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_klar"] = P("Glas Fenster innen", (0.30, 0.33, 0.33), rough=0.02, alpha=0.06, spec=0.6)
    for k in ("glas_hc", "glas_klar"): M[k].use_backface_culling = True
    M["glas_fst"] = P("Glas Fuehrerstand Seite", (0.012, 0.015, 0.018), rough=0.010, alpha=0.50, spec=1.0, coat=1.0, coat_rough=0.0); M["glas_fst"].use_backface_culling = True
    M["glas_front"] = P("Glas Front", (0.022, 0.028, 0.034), rough=0.008, alpha=0.26, spec=0.9, coat=1.0, coat_rough=0.0)
    M["glas_oben"] = P("Glas Front oben", (0.010, 0.014, 0.022), rough=0.008, alpha=0.86, spec=1.0, coat=1.0, coat_rough=0.0); M["glas_oben"].use_backface_culling = True
    M["tuer"] = P("Lack Tuer ICE", RAL7035, rough=0.24, coat=1.0, coat_rough=0.03)
    M["tuer_innenseite"] = P("Tuer Innenseite", srgb(196, 201, 203), rough=0.45)
    M["tuer_rahmen"] = P("Tuerrahmen", srgb(158, 163, 165), rough=0.42, metal=0.3)
    M["pflug"] = P("Bahnraeumer grau", srgb(98, 102, 104), rough=0.55, coat=0.15)
    M["schott"] = P("Schott Drehgestell", srgb(74, 74, 72), rough=0.7)
    M["balg"] = P("Faltenbalg", srgb(46, 48, 51), rough=0.88)
    M["balg_innen"] = P("Faltenbalg innen", srgb(132, 137, 142), rough=0.75)
    M["stirnwand"] = P("Stirnwand", srgb(60, 63, 66), rough=0.65)
    # ---- Dach und Fahrwerk
    M["stromabnehmer"] = P("Stromabnehmer", srgb(66, 68, 66), rough=0.42, metal=0.45)
    M["stromabnehmer_rot"] = P("Stromabnehmer rot", srgb(150, 42, 44), rough=0.45, coat=0.3)
    M["isolator_rot"] = P("Isolator braunrot", srgb(112, 70, 64), rough=0.40, coat=0.4)
    M["isolator_hrot"] = P("Isolator hellrot", srgb(168, 62, 58), rough=0.45, coat=0.3)
    M["isolator_kopf"] = P("Isolator Kopf rosa", srgb(196, 104, 98), rough=0.5)
    M["isolator_hell"] = P("Isolator blaugrau", srgb(120, 128, 138), rough=0.45, coat=0.3)
    M["isolator_dunkel"] = P("Isolator dunkel", srgb(62, 58, 58), rough=0.45, coat=0.3)
    M["kabel_rot"] = P("Hochspannungskabel rot", srgb(150, 58, 54), rough=0.5)
    M["muldenkasten"] = P("Muldenkasten blaugrau", srgb(98, 105, 112), rough=0.5, coat=0.2, coat_rough=0.3)
    M["muldenpfosten"] = P("Muldenpfosten", srgb(98, 112, 120), rough=0.5)
    M["hebel"] = P("Laufrollenhebel", srgb(122, 120, 110), rough=0.55, metal=0.4)
    M["schlitten"] = P("Schlittenrahmen grau", srgb(172, 175, 172), rough=0.45, metal=0.2)
    M["wippe"] = P("Wippe", srgb(96, 94, 78), rough=0.45, metal=0.55)
    M["wendel"] = P("Leitungswendel", srgb(138, 134, 124), rough=0.45, metal=0.6)
    M["fuge_dach"] = P("Dachstoss", srgb(120, 124, 124), rough=0.7)
    M["anzeige_gruen"] = P("Typenschild gruen", srgb(30, 96, 72), rough=0.45)
    M["dachwanne"] = P("Dachwanne", srgb(96, 101, 104), rough=0.65, coat=0.1)
    M["dachgeraet"] = P("Dachgeraet", srgb(156, 160, 162), rough=0.5, metal=0.2)
    M["drehgestell"] = P("Drehgestell", srgb(70, 72, 73), rough=0.55, metal=0.12)
    M["drehgestell_grau"] = P("Drehgestell hell", srgb(102, 105, 107), rough=0.5, metal=0.25)
    M["daempfer_dunkel"] = P("Daempfer schwarz", srgb(34, 36, 38), rough=0.40, metal=0.2)
    M["konsole_dg"] = P("Konsole Neigetechnik", srgb(72, 78, 90), rough=0.42, coat=0.3)
    M["hydraulik"] = P("Neigezylinder", srgb(128, 132, 134), rough=0.35, metal=0.6)
    M["feder"] = P("Schraubenfeder", srgb(58, 60, 62), rough=0.45, metal=0.3)
    try:
        import innenbilder411 as IB; IB.materialien(M, P)
    except ImportError: pass
    for k in list(M):          # von neu() ersetzte Vorgänger
        try: M[k].name
        except ReferenceError: del M[k]
    _FERTIG[:] = [(M, L)]; return M, L
