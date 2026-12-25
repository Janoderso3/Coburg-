"""Materialien der BR 193 in drei Lackierungen: DB Cargo (193 300), MRCE (X4 E-642) und Railpool (193 802). Lichter heißen wie bei
den anderen Zügen. Farben nach den Fotos der drei Loks, verglichen mit RAL-Tafeln."""
import sys
import bpy
import flaechen193          # noqa: F401  setzt die Suchpfade
import bau
from material import srgb
import materialhc as MH
from materialhc import neu, lichter_liste          # noqa: F401

ROT, SCHWARZ, SILBER, WEISS = (218, 12, 12), (10, 10, 11), (166, 169, 175), (236, 238, 238)
GRAU = (58, 57, 55)                                    # Rahmen der DB-Lok (Schwarzgrau)

AUSFUEHRUNG = {
    "db": dict(name="193 300", halter="DB Cargo", nummer="91 80 6193 300-1 D-DB", dach="MS", anzeige=False, tafelfuge=False, steg_lack=True, rahmen=(False, False, True, False),
               farben=dict(lack=ROT, fase=ROT, dach_bug=ROT, bruestung=ROT, tafel_oben=ROT, tafel_v=ROT, latte1=WEISS, latte2=WEISS, latte3=ROT, latte4=ROT, latte_rand=WEISS, rahmenlack=GRAU, blocklack=GRAU, maschinendach=(74, 76, 79), griff_front=ROT, griff_seite=ROT, stange_tuer=(206, 208, 208), dg=(58, 58, 57), leiste=(52, 53, 55), kamera=(206, 208, 208))),
    "mrce": dict(name="X4 E-642", halter="MRCE", nummer="91 80 6193 642-6 D-DISPO", dach="MS", anzeige=False, tafelfuge=False, steg_lack=False, rahmen=(False, False, True, True),
                 farben=dict(lack=SCHWARZ, fase=SCHWARZ, dach_bug=SCHWARZ, bruestung=SCHWARZ, tafel_oben=WEISS, tafel_v=WEISS, latte1=WEISS, latte2=WEISS, latte3=(222, 22, 18), latte4=(222, 22, 18), latte_rand=WEISS, rahmenlack=SCHWARZ, blocklack=(13, 13, 14), maschinendach=(20, 21, 22), griff_front=SCHWARZ, griff_seite=SCHWARZ, stange_tuer=(210, 212, 212), dg=(26, 26, 27), leiste=(16, 16, 17), kamera=(206, 208, 208))),
    "railpool": dict(name="193 802-6", halter="Railpool", nummer="91 80 6193 802-6 D-Rpool", dach="AC", anzeige=True, tafelfuge=True, steg_lack=False, rahmen=(False,) * 4,
                     farben=dict(lack=SILBER, fase=SILBER, dach_bug=(20, 21, 24), bruestung=(32, 33, 38), tafel_oben=(30, 31, 34), tafel_v=SILBER, latte1=SILBER, latte2=SILBER, latte3=SILBER, latte4=SILBER, latte_rand=SILBER, rahmenlack=SILBER, blocklack=SILBER, maschinendach=(30, 31, 34), griff_front=(24, 25, 27), griff_seite=(186, 188, 192), stange_tuer=(200, 202, 204), dg=(64, 66, 69), leiste=(24, 25, 27), kamera=(200, 202, 204))),
}


def _lochblech(n=64):
    """Kachel mit versetzten runden Löchern (5 cm Kantenlänge)."""
    import numpy as np
    y, x = np.mgrid[0:n, 0:n] / n; a = np.zeros((n, n))
    for i in range(-1, 9):
        for j in range(-1, 8): cx, cy = (i + 0.5 * (j % 2)) / 8, (j + 0.5) / 7; a = np.maximum(a, ((x - cx) ** 2 + (y - cy) ** 2) < 0.044 ** 2)
    c = 46 * (1 - a) + 9 * a; return np.repeat(c[..., None], 3, 2).astype("uint8")


# Umschaltbare Zeilen der Frontanzeige (Railpool); „|“ trennt die große Liniennummer vom Ziel. Vorbild: 193 801 und 802 im RE 19, Rödental und Sonneberg
ANZEIGE = ["RAILPOOL", "DGS 41857", "Güterzug", "RE19|Sonneberg Hbf", "RE19|Nürnberg Hbf", "Bitte nicht einsteigen"]          # im Güterzug
ANZEIGE_RE19 = ["RE19|Sonneberg Hbf", "RE19|Nürnberg Hbf", "RE19|Coburg", "RE29|Erfurt Hbf", "RAILPOOL", "Bitte nicht einsteigen"]          # im Franken-Thüringen-Express
ANZEIGE_FELD = (160, 24)                               # Leuchtpunkte breit, hoch
ORANGE = (255, 112, 34)                                # Farbe der Leuchtpunkte nach den Fotos


def _hoch(text, h=22):
    """Liniennummer über fast die ganze Feldhöhe: Punktschrift GROSS mit gestreckten Strichen, zwei Punkte breit."""
    import numpy as np
    import ledschrift650 as LS
    Z = []
    for c in text: A = LS.gross(c, True, True); z = np.round(np.arange(h) * (LS.H_GROSS - 1) / (h - 1)).astype(int); Z += [A[z], np.zeros((h, 2), bool)]
    return np.concatenate(Z[:-1], 1)


def anzeige_bild(zeilen, q=5):
    """Textur der LED-Anzeige: je Zeile ein Text, orange Leuchtpunkte auf dunklem Grund. Linie links groß, Ziel rechts daneben unten bündig."""
    import numpy as np
    import beschriftunghc as BH
    import ledschrift650 as LS
    w, h = ANZEIGE_FELD; Z = []
    for t in zeilen:
        F = np.zeros((h, w), bool); linie, _, ziel = t.partition("|")
        if ziel:
            k = _hoch(linie); F[1:1 + k.shape[0], 1:1 + k.shape[1]] = k; k = LS.zeile_gross(ziel, fett=True, abstand=2); x = 53 + max(0, (w - 54 - k.shape[1]) // 6); F[22 - k.shape[0]:22, x:x + k.shape[1]] = k
        else: k = LS.zeile_gross(t, breit=len(t) < 12, fett=len(t) < 12, abstand=2 if len(t) < 14 else 1); k = k if k.shape[1] <= w else LS.zeile_klein(t); y, x = (h - k.shape[0]) // 2, (w - k.shape[1]) // 2; F[y:y + k.shape[0], x:x + k.shape[1]] = k
        Z.append(BH.matrixbild(F, q, ORANGE, (44, 38, 34), (14, 13, 12)))
    return np.concatenate(Z)


def materialien(art, zeilen=None):
    A = dict(AUSFUEHRUNG[art]); A["zeilen"] = list(zeilen or ANZEIGE); alt = sys.modules.get("innenbilder"); sys.modules["innenbilder"] = None
    try: M, L = MH.materialien()
    finally:
        if alt is None: sys.modules.pop("innenbilder", None)
        else: sys.modules["innenbilder"] = alt
    P = neu; met = art == "railpool"
    for k, f in A["farben"].items():
        silber = f == SILBER; dunkel = k in ("maschinendach", "leiste"); M[k] = P(f"Lack {k}", srgb(*f), rough=0.55 if dunkel else (0.34 if silber else 0.24), metal=0.55 if silber else (0.7 if k in ("stange_tuer", "kamera") else 0.0), coat=0.15 if dunkel else 0.9, coat_rough=0.05)
    M["kopfstueck"] = P("Lack Kopfstueck", srgb(*{"db": GRAU, "mrce": (17, 17, 18)}.get(art, (64, 66, 69))), rough=0.45, coat=0.25)
    M["dg"] = P("Lack Drehgestell", srgb(*A["farben"]["dg"]), rough=0.52, metal=0.10, coat=0.10)
    M["lack_kante"] = M["lack"]; M["lack_innen"] = P("Lack innen dunkel", srgb(34, 35, 37), rough=0.7)
    M["siebdruck"] = P("Scheibe Rand schwarz", (0.010, 0.011, 0.013), rough=0.10, coat=1.0, coat_rough=0.02)
    M["glas_front"] = P("Glas Front", (0.020, 0.028, 0.032), rough=0.01, alpha=0.24, spec=0.9, coat=1.0, coat_rough=0.0)
    M["glas_dachlicht"] = P("Glas Dachlicht", (0.05, 0.055, 0.06), rough=0.02, alpha=0.22, spec=1.0, coat=1.0, coat_rough=0.0)
    M["glas_tuer"] = P("Glas Fuehrerstand Seite", (0.05, 0.060, 0.062), rough=0.01, alpha=0.42, spec=0.9, coat=1.0, coat_rough=0.0)
    M["leuchte_silber"] = P("Leuchte Gehaeuse silber", srgb(168, 180, 178), rough=0.30, metal=0.35, coat=0.5, coat_rough=0.10)
    M["leuchte_dunkel"] = P("Leuchte dunkel", (0.020, 0.021, 0.023), rough=0.4)
    M["leuchte_platte"] = P("Leuchte Platine", srgb(206, 208, 206), rough=0.45)
    M["reflektor"] = P("Reflektor", (0.86, 0.87, 0.88), rough=0.09, metal=1.0)
    M["reflektor_rot"] = P("Rueckstrahler rot", srgb(168, 24, 20), rough=0.2, coat=0.8)
    M["kasten_front"] = P("Kameragehaeuse", srgb(60, 61, 64), rough=0.45, metal=0.15)
    M["gewebe_dunkel"] = P("Makrofon dunkel", (0.020, 0.021, 0.022), rough=0.6, metal=0.4)
    M["wischer"] = P("Wischer schwarz", (0.014, 0.0145, 0.0155), rough=0.38, coat=0.3)
    M["lochblech"] = bau.image_material("Lochblech Front", bau.image_from_array("Lochblech", _lochblech()), rough=0.55, metal=0.3)
    M["pufferteller"] = P("Pufferteller Gleitplatte", srgb(66, 66, 66), rough=0.46, metal=0.40)
    M["puffer"] = P("Puffer", srgb(46, 46, 47), rough=0.55, metal=0.30)
    M["kupplung"] = P("Schraubenkupplung", srgb(62, 64, 67), rough=0.48, metal=0.45)
    M["schlauch"] = P("Bremsschlauch", (0.014, 0.014, 0.015), rough=0.62)
    M["hahn_rot"] = P("Bremshahn rot", srgb(206, 20, 20), rough=0.35, coat=0.4); M["hahn_gelb"] = P("Bremshahn gelb", srgb(238, 190, 0), rough=0.35, coat=0.4)
    M["hahn"] = P("Hahn Metall", srgb(168, 170, 170), rough=0.35, metal=0.85)
    M["raeumer"] = P("Bahnraeumer blank", srgb(150, 146, 140), rough=0.42, metal=0.75)
    M["gitterrost"] = P("Gitterrost", srgb(150, 152, 152), rough=0.45, metal=0.8)
    M["rad"] = P("Rad Stahl", srgb(98, 86, 76), rough=0.50, metal=0.60)
    M["bremsscheibe"] = P("Radbremsscheibe", srgb(116, 108, 100), rough=0.42, metal=0.65)
    M["unterflur_dunkel"] = P("Unterflur Kasten dunkel", srgb(44, 44, 45), rough=0.62)
    M["trafo"] = P("Transformator", srgb(50, 50, 50), rough=0.55, metal=0.10)
    M["federn"] = P("Schraubenfeder", srgb(42, 42, 43), rough=0.45, metal=0.2)
    M["stromabnehmer"] = P("Stromabnehmer rot", srgb(198, 20, 20), rough=0.34, coat=0.5, coat_rough=0.08); M["stromabnehmer_alu"] = P("Stromabnehmer Alu", srgb(182, 184, 184), rough=0.34, metal=0.85)
    M["isolator"] = P("Isolator grau", srgb(186, 190, 192), rough=0.40, coat=0.3); M["isolator_blau"] = P("Isolator blau", srgb(38, 92, 178), rough=0.35, coat=0.5); M["isolator_gruen"] = P("Isolator gruen", srgb(48, 112, 62), rough=0.35, coat=0.5)
    M["dachboden"] = P("Dach rutschfest", srgb(52, 53, 56) if art != "mrce" else srgb(26, 27, 29), rough=0.82); M["dach_hell"] = P("Dach Platte hell", srgb(206, 208, 206), rough=0.5); M["gitter_dach"] = P("Dach Lueftungsgitter", srgb(26, 26, 27), rough=0.5, metal=0.4)
    M["lamelle_dach"] = P("Dach Lamelle", srgb(74, 75, 77) if art == "db" else srgb(40, 41, 43), rough=0.45, metal=0.5); M["lochblech_hell"] = bau.image_material("Lochblech Dach", bau.image_from_array("Lochblech_hell", 255 - (255 - _lochblech()) // 3 - 40), rough=0.55)
    M["dach_oben"] = M["fase"] if art != "railpool" else P("Dach Fuehrerraum", srgb(44, 45, 48), rough=0.62)
    M["regenleiste"] = M["gummi"] if art == "railpool" else M["lack"]
    M["antenne_weiss"] = P("Antenne weiss", srgb(228, 230, 230), rough=0.4); M["antenne_dunkel"] = P("Antenne dunkel", srgb(30, 31, 32), rough=0.5); M["unterlage"] = P("Unterlegscheibe", srgb(190, 150, 120), rough=0.45, metal=0.6); M["horn"] = P("Makrofon Trichter", srgb(24, 24, 25), rough=0.4, metal=0.3); M["schlauch_weiss"] = P("Luftschlauch weiss", srgb(214, 216, 214), rough=0.45)
    M["raeumer_rost"] = P("Schienenraeumer Fuss", srgb(84, 50, 44), rough=0.65, metal=0.2); M["daempfer_dunkel"] = P("Daempfer dunkel", srgb(46, 46, 47), rough=0.40, coat=0.2); M["daempfer"] = P("Daempfer grau", srgb(88, 90, 92) if art != "mrce" else srgb(58, 59, 60), rough=0.40, coat=0.2); M["kabel"] = P("Kabel", (0.016, 0.016, 0.017), rough=0.6)
    M["blech_grau"] = P("Geraetekasten grau", srgb(*{"db": (84, 85, 86), "mrce": (38, 38, 39)}.get(art, (88, 90, 92))), rough=0.50, coat=0.1); M["schild_rot"] = P("Schild rot", srgb(202, 22, 20), rough=0.35, coat=0.3); M["tasche"] = P("Schild weiss", srgb(226, 228, 226), rough=0.45); M["ventil_braun"] = P("Ventiltafel", srgb(82, 66, 54), rough=0.5, metal=0.4)
    M["schau_rot"] = P("Schauzeichen rot", srgb(214, 28, 24), rough=0.3, coat=0.5); M["schau_gruen"] = P("Schauzeichen gruen", srgb(110, 190, 40), rough=0.3, coat=0.5); M["glas_blau"] = P("Wasserabscheider", srgb(70, 96, 120), rough=0.15, coat=0.8)
    M["feld_grau"] = P("Feld MRCE grau", srgb(122, 117, 110), rough=0.28, coat=0.8, coat_rough=0.05); M["feld_gelb"] = P("Feld MRCE gelb", srgb(240, 168, 40), rough=0.28, coat=0.8, coat_rough=0.05); M["feld_blau"] = P("Feld Railpool blau", srgb(0, 98, 204), rough=0.24, coat=0.9, coat_rough=0.05); M["feld_schrift"] = P("Schriftzug Railpool", srgb(74, 78, 80), rough=0.32, metal=0.2, coat=0.8, coat_rough=0.05)
    M["rollo_sand"] = P("Rollo sand", srgb(208, 193, 156), rough=0.85)
    M["tuer_innenseite"] = P("Tuer Innenseite", srgb(196, 198, 194), rough=0.5)
    if A["anzeige"]: M["zugziel"] = bau.image_material("Zugziel", bau.image_from_array("Zugziel", anzeige_bild(A["zeilen"])), rough=0.35, emit_strength=MH.LICHTER["Zugziel"][1])
    for k in [k for k, m in M.items() if not _lebt(m)]: del M[k]
    return M, L, A


def _lebt(m):
    try: return bool(m.name)
    except ReferenceError: return False
