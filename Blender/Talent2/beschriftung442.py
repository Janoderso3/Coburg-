"""Beschriftungen und Zugzielanzeigen des Talent 2 (BR 442, Franken-Thüringen-Express) als Texturen, im Code gezeichnet nach den Fotos
442 270 (Zapfendorf 2017) und 442 769 (Schweinfurt 2012): Schilderatlas außen, Anzeigen als bernsteinfarbene LED-Punktmatrix
(vorn 184 x 24, seitlich 128 x 16 Punkte in einem Bild). Schilder in Metern (x nach rechts, y nach unten)."""
import os
import sys
import numpy as np
from PIL import Image

HIER = os.path.dirname(os.path.abspath(__file__))
for _p in ("../BR1440", "../BR612", "../DesiroHC"): sys.path.insert(1, os.path.join(HIER, _p))
import beschriftung as BS
import beschriftung612 as B6
import beschriftunghc as BH
import punktschrifthc as PS
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, SCHWARZ, GELB, text_schild, _beschneiden

HELL = (238, 240, 238)


def nvs():
    """Zeichen der Nahverkehrsservicegesellschaft Thüringen mit drei kleinen Textzeilen (Lage nach Foto 442 270, Kleintext angenommen)."""
    B = Blatt(0.46, 0.215, 1500); B.text(0.006, 0.098, "NVS", 0.088, WEISS, BS.FONT_BOLD, breite=0.215)
    for i, (s, b) in enumerate((("Nahverkehrsservicegesellschaft", 0.440), ("Thüringen mbH im Auftrag des", 0.405), ("Freistaats Thüringen", 0.285))): B.text(0.006, 0.133 + 0.033 * i, s, 0.0190, WEISS, BH.GROTESK_M, breite=b)
    return B


def wappen():
    """Landeswappen Thüringen (Originalgrafik von Wikimedia Commons)."""
    im = Image.open(os.path.join(HIER, "..", "DesiroHC", "logos", "Coat_of_arms_of_Thuringia.png")).convert("RGBA"); h = 0.150; B = Blatt(h * im.width / im.height, h, 1500); B.bild(im, 0, 0, B.w, h); return B


def nummer(n):
    """Fahrzeugnummer unter dem DB-Zeichen."""
    B = Blatt(0.374, 0.094, 1500); B.text(0.003, 0.0865, n, 0.0790, WEISS, DIN, breite=0.368); return B


def anschriften(n, end, wc):
    """Weiße Anschriften auf der unteren roten Fläche: Fahrzeugnummer, Halter, Heimat, Länge, Bremse (Aufteilung angenommen)."""
    q = BS.uic_pruefziffer("94800" + n.replace(" ", "")); B = Blatt(1.62, 0.200, 1000); a = B.text(0.006, 0.082, f"94 80 0{n}-{q} ", 0.068, WEISS, DIN, breite=0.700); b = B.text(0.006 + a, 0.082, "D", 0.068, WEISS, DIN); B.linie([(0.008 + a, 0.096), (0.004 + a + b, 0.096)], WEISS, 0.006); B.text(0.012 + a + b, 0.082, "-DB", 0.068, WEISS, DIN)
    for i, s in enumerate(("DB Regio AG", "Franken-Thüringen-Express", "Nürnberg")): B.text(1.010, 0.030 + 0.0265 * i, s, 0.0165, WEISS, DIN)
    B.rechteck(0.004, 0.122, 0.330, 0.192, None, rand=WEISS, b=0.0030); B.linie([(0.105, 0.122), (0.105, 0.192)], WEISS, 0.0026); B.linie([(0.105, 0.157), (0.330, 0.157)], WEISS, 0.0026); B.text(0.054, 0.170, "442", 0.030, WEISS, DIN, anker="m"); B.text(0.218, 0.149, "160 km/h", 0.019, WEISS, DIN, anker="m"); B.text(0.218, 0.184, "R + E + Mg", 0.019, WEISS, DIN, anker="m")
    B.linie([(0.375, 0.158), (0.420, 0.158)], WEISS, 0.004); B.linie([(0.375, 0.140), (0.375, 0.176)], WEISS, 0.004); t = "20,05 m" if end else "16,10 m"; c = B.text(0.436, 0.172, t, 0.031, WEISS, DIN); B.linie([(0.452 + c, 0.158), (0.497 + c, 0.158)], WEISS, 0.004); B.linie([(0.497 + c, 0.140), (0.497 + c, 0.176)], WEISS, 0.004)
    B.kreis(0.780, 0.157, 0.032, None, GELB, 0.0045); B.text(0.780, 0.1705, "D", 0.028, GELB, DIN_FETT, anker="m"); B.rechteck(0.830, 0.126, 0.930, 0.188, None, rand=WEISS, b=0.0030); B.text(0.880, 0.1665, "WC" if wc else "R 100", 0.022, WEISS, DIN, anker="m")
    for i in range(3): B.linie([(1.010, 0.135 + 0.022 * i), (1.010 + (0.42, 0.36, 0.24)[i], 0.135 + 0.022 * i)], (214, 208, 206), 0.0070)          # Untersuchungsraster, im Foto nicht lesbar
    return B


def bombardier():
    B = Blatt(0.215, 0.030, 2200); B.text(0.003, 0.0265, "BOMBARDIER", 0.0205, HELL, BS.FONT_BOLD, breite=0.208); return B


def baue_atlas(wagen):
    """Schilderatlas des Zuges. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(db_front=B6.db_zeichen(0.285, 1350), regio=B6.regio_db(), nvs=nvs(), wappen=wappen(), bahnland=BH.bahnland(), klasse1=B6.klasse("1"), klasse2=B6.klasse("2"), rad=B6.rad(), rolli=BH.rollstuhl(), bombardier=bombardier(), schaku=BH.schaku(), blitz=BH.blitz(), trennen=BH.hinweis_kuppeln(), verbot=BH.verbot(), hebemarke=BH.hebemarke(BH.DUNKEL))
    for w in wagen:
        S["uic_" + w.name] = anschriften(w.nummer, w.end, w.wc)
        if w.end: S["nr_" + w.name] = nummer(w.nummer)
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugzielanzeigen
AMBER, AUS, GRUND = (255, 166, 34), (31, 30, 29), (12, 12, 12)
VORN, SEITE, ZEILE_PX, LUECKE = (184, 24, 4), (128, 16, 6), 96, 32          # Punkte breit, hoch, Bildpunkte je Punkt


_GROSS = {          # Zuggattung: 14 Punkte hoch, Striche drei Punkte breit (beide Fotos: 105 mm)
    "R": "#########./##########/##########/###....###/###....###/###....###/##########/#########./########../###..###../###...###./###...###./###....###/###....###",
    "E": "#########/#########/#########/###....../###....../########./########./########./###....../###....../###....../#########/#########/#########",
    "B": "#########./##########/##########/###....###/###....###/##########/#########./##########/###....###/###....###/###....###/##########/##########/#########.",
}


def gross(text):
    out = []
    for c in text: out += [np.array([[q == "#" for q in r] for r in _GROSS[c].split("/")]), np.zeros((14, 2), bool)]
    return np.concatenate(out[:-1], 1) if out else np.zeros((14, 0), bool)


def _setze(M, a, x, y):
    x = max(0, x); h, b = M.shape; a = a[:max(0, h - y), :max(0, b - x)]; M[y:y + a.shape[0], x:x + a.shape[1]] |= a


def _ueber(u, breite):
    """Kürzt den Zusatz „über …“, bis er in die Zeile passt."""
    if not u: return np.zeros((PS.HOEHE, 0), bool)
    for t in ("über " + u, "ü. " + u, "über " + u.split(" - ")[0]):
        a = PS.zeile(t, 1, False)
        if a.shape[1] <= breite: break
    return a


def vorn(linie, ziel, ueber=None):
    """Anzeige über der Frontscheibe: Zuggattung groß ganz links, Ziel oben, Mitte leicht rechts (beide Fotos); mit Zusatz zweizeilig."""
    b, h, _ = VORN; M = np.zeros((h, b), bool)
    if not ziel: return M
    l = gross(linie); x0 = l.shape[1] + 6 if linie else 0; _setze(M, l, 0, 5); mitte = 100 if linie else b // 2; lage = lambda a: int(np.clip(mitte - a.shape[1] // 2, x0, max(x0, b - a.shape[1])))
    for abstand, fett in ((2, True), (1, True), (1, False)):
        z = PS.zeile(ziel, abstand, fett)
        if z.shape[1] <= b - x0: break
    _setze(M, z, lage(z), 0 if ueber else 5)
    if ueber: a = _ueber(ueber, b - x0); _setze(M, a, lage(a), 12)
    return M


def seitlich(linie, ziel, ueber=None):
    b, h, _ = SEITE; M = np.zeros((h, b), bool)
    if not ziel: return M
    if ueber: a = _ueber(ueber, b); _setze(M, a, (b - a.shape[1]) // 2, 2); return M
    for abstand, fett in ((2, True), (1, True), (1, False)):
        l, z = PS.zeile(linie, abstand, fett), PS.zeile(ziel, abstand, fett); frei = b - l.shape[1] - z.shape[1]
        if frei >= (7 if linie else 0): break
    g = min(12, frei) if linie else 0; x = max(0, (frei - g) // 2); _setze(M, l, x, 2); _setze(M, z, x + l.shape[1] + g, 2); return M


ZIEL_BREITE = VORN[0] * VORN[2] + LUECKE + SEITE[0] * SEITE[2]
FELD_VORN = (0.0, VORN[0] * VORN[2] / ZIEL_BREITE); FELD_SEITE = ((VORN[0] * VORN[2] + LUECKE) / ZIEL_BREITE, 1.0)


def zugziel_bild(ziele):
    """Textur der Zugzielanzeigen: links das vordere, rechts das seitliche Feld; Zeile 2j Ziel, Zeile 2j+1 mit „über …“."""
    Z = []
    for l, z, u, _ in ziele:
        for t in (None, u or None): R = np.zeros((ZEILE_PX, ZIEL_BREITE, 3), np.uint8); R[:] = GRUND; a, b = (BH.matrixbild(m, p, AMBER, AUS, GRUND) for m, p in ((vorn(l, z, t), VORN[2]), (seitlich(l, z, t), SEITE[2]))); R[:, :a.shape[1]] = a; R[:, -b.shape[1]:] = b; Z.append(R)
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    import masse442 as MA
    aus = sys.argv[1]; A, m = baue_atlas(MA.wagen()); im = Image.new("RGB", A.img.size, (150, 40, 44)); im.paste(A.img, (0, 0), A.img); im.save(os.path.join(aus, "atlas442.png")); z = zugziel_bild(MA.ZIELE); z.save(os.path.join(aus, "zugziel442.png")); print(A.img.size, len(m), z.size)
