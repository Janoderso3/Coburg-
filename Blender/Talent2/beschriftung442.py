"""Beschriftungen und Zugzielanzeigen des Talent 2 (BR 442, Franken-Thüringen-Express) als Texturen, im Code gezeichnet nach den Fotos
442 270 (Zapfendorf 2017) und 442 769 (Schweinfurt 2012): Schilderatlas außen, Anzeigen als bernsteinfarbene LED-Punktmatrix
(vorn 184 x 24, seitlich 160 x 24, innen 128 x 16 Punkte in einem Bild). Schilder in Metern (x nach rechts, y nach unten)."""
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


KLAR = (214, 215, 209)


def _zeichentafel(B, x, y):
    """Zwei Bildfelder des Klassenschilds nach dem entzerrten Pressefoto 718134: Rauchverbot und Videoüberwachung (Bildpunkte / 5338 = Meter)."""
    k = 1 / 5338.0; q = lambda *P: [(x + u * k, y + v * k) for u, v in P]; F = KLAR
    for u0, u1 in ((33, 622), (677, 1258)): B.rechteck(x + u0 * k, y + 27 * k, x + u1 * k, y + 590 * k, None, r=0.0018, rand=F, b=0.0031)
    B.flaeche(q((515, 70), (574, 70), (236, 437), (180, 437)), F); B.flaeche(q((133, 434), (567, 434), (567, 490), (133, 490)), F); [B.flaeche(q((u, 434), (u + 17, 434), (u + 17, 490), (u, 490)), F) for u in (73, 101)]; [B.linie(q((84 + d, 250), (80 + d, 285), (95 + d, 320), (93 + d, 345), (82 + d, 378), (82 + d, 405)), F, 14 * k) for d in (0, 30)]
    B.flaeche(q((908, 158), (1062, 102), (1088, 145), (960, 192)), F); B.flaeche(q((848, 180), (902, 162), (958, 205), (1090, 158), (1099, 169), (1137, 156), (1147, 187), (1114, 200), (1120, 224), (884, 306), (852, 243)), F); B.flaeche(q((886, 315), (1122, 235), (1114, 262), (1010, 297), (1037, 320), (1210, 320), (1210, 340), (1028, 340), (1000, 303), (905, 334)), F)
    B.linie(q((1142, 170), (1165, 160), (1190, 163), (1208, 180), (1208, 202), (1188, 228), (1160, 252), (1153, 280), (1166, 304), (1192, 326)), F, 12 * k); B.flaeche(q((743, 260), (774, 247), (805, 348), (779, 357)), F); B.flaeche(q((783, 246), (818, 250), (846, 240), (872, 302), (838, 313), (815, 342)), F)
    D = (44, 48, 54); [B.kreis(x + u * k, y + v * k, 14 * k, D) for u, v in ((944, 254), (996, 234))]; [B.linie(q((1053 + 4 * i, 200 + 12 * i), (1086 + 4 * i, 188 + 12 * i)), D, 5 * k) for i in range(3)]


def klasse(z):
    """Klassenschild auf dem dunklen Fensterband: schmaler Rahmen, Ziffer, Strich, Bildfelder (Pressefoto 718134; Unterkante des Rahmens
    nach Foto 718912, der Hinweis auf die Fahrkarte im unteren Feld ist angenommen)."""
    F = KLAR; B = Blatt(0.285, 0.716, 1100); B.rechteck(0.002, 0.002, 0.283, 0.714, None, r=0.002, rand=F, b=0.0043)
    if z == "1": B.flaeche([(0.1705, 0.0283), (0.1430, 0.0283), (0.1385, 0.0400), (0.1280, 0.0520), (0.1100, 0.0620), (0.0900, 0.0668), (0.0674, 0.0682), (0.0674, 0.0996), (0.0950, 0.0970), (0.1150, 0.0920), (0.1310, 0.0852), (0.1310, 0.2745), (0.1705, 0.2745)], F)
    else: B.text(0.071, 0.2745, z, 0.2460, F, BS.FONT_BOLD, breite=0.143)
    B.rechteck(0.025, 0.2972, 0.267, 0.3030, F); _zeichentafel(B, 0.0245, 0.3195); B.rechteck(0.0307, 0.4430, 0.2602, 0.5500, None, r=0.0018, rand=F, b=0.0031); B.flaeche([(0.058, 0.468), (0.150, 0.468), (0.150, 0.526), (0.058, 0.526)], F); D = (44, 48, 54)
    for v, u in ((0.480, 0.140), (0.492, 0.128), (0.504, 0.134)): B.linie([(0.068, v), (u, v)], D, 0.0035)
    B.flaeche([(0.128, 0.520), (0.142, 0.505), (0.172, 0.500), (0.236, 0.500), (0.236, 0.532), (0.176, 0.534), (0.150, 0.530), (0.128, 0.530)], F); B.text(0.1425, 0.598, "Einstieg nur mit", 0.0200, F, DIN, breite=0.200, anker="m"); B.text(0.1425, 0.632, "gültiger Fahrkarte", 0.0200, F, DIN, breite=0.222, anker="m"); B.linie([(0.031, 0.660), (0.260, 0.660)], F, 0.0030); return B


def ftx():
    """Schriftzug unter dem DB-Zeichen (Foto 718912: Versalhöhe 101 mm, 1,96 m lang)."""
    B = Blatt(1.972, 0.146, 900); B.text(0.004, 0.110, "Franken-Thüringen-Express", 0.101, WEISS, SANS, breite=1.960); return B


def abstossen():
    """„Abstoßen und Ablaufenlassen verboten“ auf der hellen Schürze, daneben das Bildzeichen (Bogen zwischen zwei Sternen)."""
    D = (38, 42, 48); B = Blatt(0.870, 0.100, 1500); B.rechteck(0.002, 0.004, 0.552, 0.096, None, rand=D, b=0.0016); B.text(0.277, 0.044, "Abstoßen und Ablaufenlassen", 0.0245, D, DIN, breite=0.490, anker="m"); B.text(0.277, 0.082, "verboten", 0.0245, D, DIN, breite=0.300, anker="m", sperr=0.022)
    for x, d in ((0.708, 1), (0.808, -1)): B.linie([(x, 0.010), (x, 0.090)], D, 0.0110); B.linie([(x - 0.040, 0.050), (x + 0.040, 0.050)], D, 0.0110); B.linie([(x, 0.052), (x - d * 0.042, 0.090)], D, 0.0110)
    B.linie([(0.708 + 0.050 - 0.050 * np.cos(t), 0.040 - 0.032 * np.sin(t)) for t in np.linspace(0, np.pi, 15)], D, 0.0100); return B


def enfs():
    """Kleiner heller Aufkleber in der Scheibenecke (Pressefotos 442 305 und 442 769)."""
    G = (92, 98, 104); B = Blatt(0.146, 0.100, 1500, (232, 234, 232)); B.rechteck(0.003, 0.003, 0.143, 0.097, None, rand=G, b=0.0020); B.text(0.073, 0.044, "ENFS", 0.027, G, DIN, breite=0.082, anker="m"); B.text(0.073, 0.084, "V 33.3", 0.027, G, DIN, breite=0.092, anker="m"); return B


def db_tuer():
    """„DB BAHN“ auf dem vom Bahnsteig aus linken Türblatt (Pressefoto 718912, 27 cm breit; der graue Text ist im Foto nur als Form erkennbar)."""
    B = Blatt(0.274, 0.072, 1500); L = B6.db_zeichen(0.070, 1500); B.bild(L.im, 0.001, 0.001, L.w, 0.070); B.text(0.141, 0.0535, "BAHN", 0.0350, (92, 98, 104), DIN, breite=0.127); return B


def achsstand(t):
    """„2,30 m“ mit Pfeil und Drehgestellzeichen in Weiß am Querträger (Werksfoto Bombardier)."""
    B = Blatt(0.186, 0.054, 1600); w = (232, 234, 232); B.text(0.002, 0.0475, t, 0.0400, w, DIN, breite=0.112)
    B.linie([(0.128, 0.0150), (0.178, 0.0150)], w, 0.0050); B.linie([(0.140, 0.0040), (0.126, 0.0150), (0.140, 0.0260)], w, 0.0050); B.linie([(0.124, 0.0330), (0.182, 0.0330)], w, 0.0050)
    for x in (0.136, 0.170): B.kreis(x, 0.0400, 0.0042, w)
    B.flaeche([(0.153, 0.0360), (0.163, 0.0520), (0.143, 0.0520)], w); return B


def fuellen(im):
    """Durchsichtige Bildpunkte mit der Farbe der nächsten Zeichen füllen (Bildpyramide): keine farbigen Säume in verkleinerten Texturen."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255.0; E = [(a[..., :3] * al, al)]; h, w = al.shape[:2]
    while min(E[-1][1].shape[:2]) > 1: c, m = E[-1]; f = lambda q: (q[0::2, 0::2] + q[1::2, 0::2] + q[0::2, 1::2] + q[1::2, 1::2]) / 4; E.append((f(c), f(m)))
    F = E[-1][0] / np.maximum(E[-1][1], 1e-6)
    for c, m in E[-2::-1]: F = np.repeat(np.repeat(F, 2, 0), 2, 1); t = np.clip(m * 4, 0, 1); F = c / np.maximum(m, 1e-6) * t + F * (1 - t)
    return Image.fromarray(np.concatenate([np.clip(np.where(al > 0, a[..., :3], F), 0, 255), a[..., 3:]], -1).astype(np.uint8), "RGBA")


def baue_atlas(wagen):
    """Schilderatlas des Zuges. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(db_front=B6.db_zeichen(0.285, 1350), regio=B6.regio_db(), nvs=nvs(), wappen=wappen(), bahnland=BH.bahnland(), klasse1=klasse("1"), klasse2=klasse("2"), ftx=ftx(), abstossen=abstossen(), enfs=enfs(), db_tuer=db_tuer(), dg230=achsstand("2,30m"), dg280=achsstand("2,80m"), rad=B6.rad(), rolli=BH.rollstuhl(), bombardier=bombardier(), schaku=BH.schaku(), blitz=BH.blitz(), trennen=BH.hinweis_kuppeln(), verbot=BH.verbot(), hebemarke=BH.hebemarke(BH.DUNKEL))
    for w in wagen:
        S["uic_" + w.name] = anschriften(w.nummer, w.end, w.wc)
        if w.end: S["nr_" + w.name] = nummer(w.nummer)
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.img = fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugzielanzeigen
AMBER, AUS, GRUND = (255, 166, 34), (31, 30, 29), (12, 12, 12)
VORN, SEITE, INNEN, ZEILE_PX, LUECKE = (184, 24, 4), (160, 24, 4), (128, 16, 6), 96, 32          # Punkte breit, hoch, Bildpunkte je Punkt; seitlich nach dem entzerrten Pressefoto 718134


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


def innen(linie, ziel, ueber=None):
    """Einzeilige Laufschrift im Fahrgastraum: Ziel, im Wechsel „über …“."""
    b, h, _ = INNEN; M = np.zeros((h, b), bool)
    if not ziel: return M
    if ueber: a = _ueber(ueber, b); _setze(M, a, (b - a.shape[1]) // 2, 2); return M
    for abstand, fett in ((2, True), (1, True), (1, False)):
        l, z = PS.zeile(linie, abstand, fett), PS.zeile(ziel, abstand, fett); frei = b - l.shape[1] - z.shape[1]
        if frei >= (7 if linie else 0): break
    g = min(12, frei) if linie else 0; x = max(0, (frei - g) // 2); _setze(M, l, x, 2); _setze(M, z, x + l.shape[1] + g, 2); return M


def seitlich(linie, ziel, ueber=None, j=0):
    """Seitenanzeige wie auf dem Pressefoto: oben Zuggattung links und Ziel rechts, unten „via:…“; die beiden Bilder wechseln den Unterwegshalt."""
    b, h, _ = SEITE; M = np.zeros((h, b), bool)
    if not ziel: return M
    for fett in (True, False):
        l, z = PS.zeile(linie, 1, fett), PS.zeile(ziel, 1, fett)
        if l.shape[1] + z.shape[1] + 6 <= b: break
    if linie: _setze(M, l, 0, 0); _setze(M, z, b - z.shape[1], 0)
    else: _setze(M, z, (b - z.shape[1]) // 2, 6)
    via = [q for q in (ueber or "").split(" - ") if q]
    if via:
        for fett in (True, False):
            v = PS.zeile("via:" + via[min(j, len(via) - 1)], 1, fett)
            if v.shape[1] <= b: break
        _setze(M, v, 0, 12)
    return M


_B = [q[0] * q[2] for q in (VORN, SEITE, INNEN)]; ZIEL_BREITE = sum(_B) + 2 * LUECKE; _X = [0, _B[0] + LUECKE, _B[0] + _B[1] + 2 * LUECKE]
FELD_VORN, FELD_SEITE, FELD_INNEN = (tuple(v / ZIEL_BREITE for v in (x, x + b)) for x, b in zip(_X, _B))


def zugziel_bild(ziele):
    """Textur der Zugzielanzeigen: Felder für vorn, seitlich und innen; Zeile 2j Ziel, Zeile 2j+1 mit „über …“."""
    Z = []
    for l, z, u, _ in ziele:
        for j, t in enumerate((None, u or None)):
            R = np.zeros((ZEILE_PX, ZIEL_BREITE, 3), np.uint8); R[:] = GRUND
            for x, m, p in zip(_X, (vorn(l, z, t), seitlich(l, z, u, j), innen(l, z, t)), (VORN[2], SEITE[2], INNEN[2])): a = BH.matrixbild(m, p, AMBER, AUS, GRUND); R[:, x:x + a.shape[1]] = a
            Z.append(R)
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    import masse442 as MA
    aus = sys.argv[1]; A, m = baue_atlas(MA.wagen()); im = Image.new("RGB", A.img.size, (150, 40, 44)); im.paste(A.img, (0, 0), A.img); im.save(os.path.join(aus, "atlas442.png")); z = zugziel_bild(MA.ZIELE); z.save(os.path.join(aus, "zugziel442.png")); print(A.img.size, len(m), z.size)
