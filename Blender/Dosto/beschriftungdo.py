"""Anschriften und Anzeigen der Doppelstockwagen als Texturen, im Code gezeichnet nach den Fotos (README): Schilderatlas und
Zugzielanzeigen (vorn 124 x 20, seitlich 120 x 16 gelbgrüne Leuchtpunkte). Maße in Metern, x nach rechts, y nach unten."""
import math
import numpy as np
from PIL import Image

import flaechendo          # noqa: F401  setzt die Suchpfade
import beschriftung as BS
import beschriftung612 as B6
import beschriftunghc as BH
import punktschrifthc as PS
from beschriftung612 import Blatt, DIN, DIN_FETT, SANS, WEISS, SCHWARZ, GELB, text_schild, _beschneiden

HELL, DUNKEL, ORANGE, ROT = (226, 229, 227), (36, 38, 41), (236, 128, 28), (206, 14, 16)


# ======================================================================= Große Zeichen auf dem Lack
def regio():
    """Schriftzug REGIO mit einfarbigem DB-Zeichen."""
    B = Blatt(1.640, .325, 900); B.text(.012, .291, "REGIO", .260, HELL, BH.KURSIV, breite=1.092); z = BH.db_zeichen(.317, 1200); B.bild(z.fertig(), 1.197, .004, .317 * z.w / z.h, .317); return B


def rad(text=False):
    """Fahrradzeichen, am Mehrzweckbereich mit kleiner Zeile darunter."""
    r = BH.rad(.650, .420); B = Blatt(.660, .500 if text else .430, 900); B.bild(r.fertig(), .005, .004, .650, .420)
    if text: B.text(.330, .478, "Fahrradmitnahme begrenzt", .026, HELL, DIN, anker="m", breite=.440)
    return B


def _piktos(B, x, y, g):
    """Kleine Zeichen: Rauchen verboten, Glasflaschen verboten."""
    b = g * .055
    for i in (0, 1):
        x0 = x + i * g * 1.12; B.rechteck(x0, y, x0 + g, y + g, None, rand=HELL, b=b)
    B.rechteck(x + g * .18, y + g * .58, x + g * .72, y + g * .68, HELL); B.linie([(x + g * .74, y + g * .5), (x + g * .80, y + g * .36), (x + g * .72, y + g * .26)], HELL, b); B.linie([(x + g * .16, y + g * .86), (x + g * .86, y + g * .14)], HELL, b * 1.3); q = x + g * 1.12
    B.flaeche([(q + g * .42, y + g * .14), (q + g * .58, y + g * .14), (q + g * .58, y + g * .36), (q + g * .68, y + g * .50), (q + g * .68, y + g * .88), (q + g * .32, y + g * .88), (q + g * .32, y + g * .50), (q + g * .42, y + g * .36)], HELL); B.linie([(q + g * .16, y + g * .86), (q + g * .86, y + g * .14)], HELL, b * 1.3)


def klasse2():
    """Feld neben der Tür: Ziffer, Zeichen, Hinweis."""
    B = Blatt(.250, .722, 900); b = .0045; B.rechteck(.003, .003, .247, .719, None, rand=HELL, b=b); B.text(.125, .312, "2", .280, HELL, SANS, anker="m", breite=.176); B.linie([(.003, .330), (.247, .330)], HELL, b); _piktos(B, .022, .350, .092); B.linie([(.003, .612), (.247, .612)], HELL, b)
    for i, t in enumerate(("Mitfahrt nur", "mit gültiger", "Fahrkarte")): B.text(.022, .642 + i * .030, t, .0200, HELL, DIN)
    return B


def klasse1():
    B = Blatt(.250, .722, 900); b = .0045; B.rechteck(.003, .003, .247, .719, None, rand=HELL, b=b)
    for i, t in enumerate(("Mitfahrt nur", "mit gültiger", "Fahrkarte")): B.text(.022, .028 + i * .027, t, .0185, HELL, DIN)
    B.linie([(.003, .090), (.247, .090)], HELL, b); _piktos(B, .022, .112, .092); B.linie([(.003, .393), (.247, .393)], HELL, b); x = .125; B.flaeche([(x + d, y) for d, y in ((-.030, .420), (.026, .420), (.026, .660), (.070, .660), (.070, .700), (-.070, .700), (-.070, .660), (-.026, .660), (-.026, .482), (-.074, .500), (-.074, .458))], HELL); return B


# ======================================================================= Anschriften auf der Schürze
def _lang(t, h, datei=DIN): return B6.font(datei, 1000).getlength(t) / 1000 * h / B6.kapital(datei)[0]


def uic(nummer, gattung, bauart):
    """Wagennummer: Halterkürzel, Nummer mit unterstrichener Gattungszahl, Gattung mit hochgestellter Bauart."""
    h = .080; T = [("D-DB", h, 0, .046), (nummer, h, 0, .046), (gattung, h, 0, .010), (bauart, .036, .044, 0)]; B = Blatt(sum(_lang(t, k) + g for t, k, _, g in T) + .012, .124, 900); x = .006
    for t, k, hoch, g in T:
        l = B.text(x, .096 - hoch, t, k, HELL, DIN)
        if t == nummer: a, b = _lang(nummer[:6], h), _lang(nummer[:11], h); B.linie([(x + a, .114), (x + b, .114)], HELL, .0070)
        x += l + g
    return B


def bremstafel(w):
    """Bremsgewichte je Bremsstellung, rechts rot das Zeichen der Scheibenbremse."""
    g = {"785.2": ("122 t", "90 t", "84 t", "65 t"), "780.1": ("125 t", "93 t", "87 t", "67 t"), "766.0": ("125 t", "93 t", "87 t", "67 t")}[w.typ]; B = Blatt(1.580, .112, 900); b = .0036; B.rechteck(.002, .002, 1.445, .110, None, rand=HELL, b=b); X = [.002, .250, .565, .860, 1.150, 1.445]; [B.linie([(x, .002), (x, .110)], HELL, b) for x in X[1:-1]]; B.linie([(.250, .056), (1.445, .056)], HELL, b); B.text(.126, .084, "160", .058, HELL, DIN_FETT, anker="m")
    for i, (o, u) in enumerate((("<R>+Mg", g[0]), ("<R>", g[1]), ("R", g[2]), ("P", g[3]))): m = (X[i + 1] + X[i + 2]) / 2; B.text(m, .043, o, .029, HELL, DIN, anker="m"); B.text(m, .099, u, .031, HELL, DIN, anker="m")
    B.rechteck(1.462, .002, 1.578, .110, (196, 30, 34), r=.004); B.kreis(1.520, .056, .040, None, HELL, .0050); B.text(1.520, .075, "D", .038, HELL, DIN_FETT, anker="m"); return B


def zeilen(L, h=.019, f=HELL, abstand=1.62): return text_schild(list(L), h, f, abstand)


def orange():
    """Bremsbauart in Weiß und Orange mit ep-Bremse und Notbremsüberbrückung, dahinter kleine farbige Vermerke."""
    B = Blatt(1.340, .104, 900); B.kreis(.046, .046, .034, None, ORANGE, .0090); B.text(.046, .061, "R", .030, ORANGE, DIN_FETT, anker="m"); B.text(.092, .062, "KE-PR-A-Mg", .032, HELL, DIN, breite=.228); B.rechteck(.350, .006, .560, .084, ORANGE, r=.005); B.text(.455, .064, "ep", .040, DUNKEL, DIN_FETT, anker="m"); B.rechteck(.572, .006, .770, .084, ORANGE, r=.005); B.text(.671, .064, "NBÜ", .040, DUNKEL, DIN_FETT, anker="m"); B.text(.790, .038, "Mg", .028, HELL, DIN)
    B.flaeche([(.878, .066), (.904, .022), (.930, .066)], (206, 34, 38)); B.text(.985, .038, "ZWS", .026, (206, 34, 38), DIN_FETT); B.text(.985, .080, "ZDS", .026, (224, 190, 40), DIN_FETT); B.text(1.110, .038, "TB0", .026, HELL, DIN); B.rechteck(1.190, .012, 1.226, .042, None, rand=HELL, b=.0030); return B


def masse(lang):
    """Länge über Puffer und Drehzapfenabstand mit Pfeilen."""
    B = Blatt(.350, .106, 1000)
    for y, t in ((.030, lang), (.080, "20,00 m")):
        B.text(.175, y + .012, t, .030, HELL, DIN, anker="m"); l = _lang(t, .030) / 2 + .012
        for s in (-1, 1): B.linie([(.175 + s * l, y), (.175 + s * .150, y)], HELL, .0055); B.flaeche([(.175 + s * .173, y), (.175 + s * .145, y - .012), (.175 + s * .145, y + .012)], HELL)
    return B


def daten(eigen, platz):
    B = Blatt(.460, .084, 1000); B.rechteck(.002, .002, .458, .082, None, rand=HELL, b=.0036); B.linie([(.185, .002), (.185, .082)], HELL, .0034); B.text(.093, .056, eigen, .034, HELL, DIN, anker="m"); B.text(.320, .056, platz, .034, HELL, DIN, anker="m"); return B


def kasten(w, h, t, th=.036, dick=.0036):
    B = Blatt(w, h, 1000); B.rechteck(.002, .002, w - .002, h - .002, None, rand=HELL, b=dick); y = h / 2 + th * len(t) / 2 + (len(t) - 1) * .006
    for i, s in enumerate(t[::-1]): B.text(w / 2, y - i * (th + .012), s, th, HELL, DIN, anker="m")
    return B


def zettel():
    """Weißer Wartungszettel im Halter."""
    B = Blatt(.082, .122, 1100, (232, 234, 231)); B.rechteck(.001, .001, .081, .121, None, rand=(150, 152, 150), b=.002)
    for i in range(6): B.linie([(.010, .022 + .015 * i), (.010 + (.058, .044, .060, .038, .056, .050)[i], .022 + .015 * i)], (110, 112, 112), .0032)
    return B


def verbot():
    B = Blatt(.074, .074, 1300); B.kreis(.037, .037, .0355, (208, 16, 28)); B.kreis(.037, .037, .0265, WEISS); B.linie([(.037, .018), (.037, .036), (.050, .052)], SCHWARZ, .0065); B.linie([(.016, .016), (.058, .058)], (208, 16, 28), .0080); return B


def magnet(f=HELL):
    """Zeichen der Magnetschienenbremse."""
    B = Blatt(.190, .098, 1100); B.bogen(.095, .070, .044, 180, 360, f, .022); [B.linie([(x, .066), (x, .094)], f, .022) for x in (.051, .139)]; [B.linie([(a, .050), (b, .062)], f, .010) for a, b in ((.018, .024), (.172, .166))]; [B.linie([(a, .012), (b, .024)], f, .010) for a, b in ((.040, .050), (.150, .140))]; return B


# ======================================================================= Kleine Zeichen auf Band, Türen, Klappen
def tuerfuss():
    """Schlüsselloch, DB-Zeichen und BAHN unten auf dem linken Türblatt."""
    z = B6.db_zeichen(.066, 1600); B = Blatt(.390, .078, 1300); B.kreis(.020, .040, .0170, SCHWARZ); B.bild(z.fertig(), .076, .006, .066 * z.w / z.h, .066); B.text(.198, .062, "BAHN", .0420, SCHWARZ, DIN_FETT, breite=.150); return B


def tuerzeichen():
    """Schwarzes Feld mit weißem Türsymbol über dem Taster."""
    B = Blatt(.052, .070, 1500, (16, 16, 18)); B.rechteck(.008, .014, .023, .056, None, rand=WEISS, b=.0028); B.rechteck(.029, .014, .044, .056, None, rand=WEISS, b=.0028); return B


def tuerwarnung():
    B = Blatt(.040, .056, 1500); B.linie([(.006, .012), (.034, .012)], (70, 72, 74), .0040); B.linie([(.006, .024), (.030, .024)], (70, 72, 74), .0040); B.linie([(.006, .036), (.034, .036)], (70, 72, 74), .0040); return B


def notgriff():
    """Notentriegelung der Tür: Griff mit Drehpfeil."""
    B = Blatt(.076, .096, 1400); B.rechteck(.022, .034, .054, .088, SCHWARZ, r=.004); B.rechteck(.033, .046, .043, .076, (206, 208, 206)); B.bogen(.038, .036, .029, 195, 335, SCHWARZ, .0055); B.flaeche([(.062, .016), (.076, .026), (.060, .032)], SCHWARZ); return B


def anheben():
    """Anhebestelle: Dreieck unter Strich."""
    B = Blatt(.076, .058, 1400); B.linie([(.004, .005), (.072, .005)], DUNKEL, .0050); B.linie([(.012, .010), (.038, .052), (.064, .010), (.012, .010)], DUNKEL, .0050); return B


def hersteller():
    """Ovales Schild mit Zeile daneben (Text neutral)."""
    B = Blatt(.420, .098, 1200); B.d.ellipse([.002 * B.k, .004 * B.k, .190 * B.k, .094 * B.k], fill=(22, 23, 25), outline=(196, 198, 198), width=int(.0035 * B.k)); B.text(.096, .046, "GÖRLITZ", .0190, (214, 216, 214), DIN_FETT, anker="m"); B.text(.096, .071, "2004", .0150, (214, 216, 214), DIN, anker="m"); B.linie([(.216, .050), (.408, .050)], DUNKEL, .0170); return B


def text(t, h, f=DUNKEL, datei=DIN):
    b = B6.font(datei, 1000).getlength(t) / 1000 * h / B6.kapital(datei)[0]; B = Blatt(b + .008, h * 1.45, 1300); B.text(.004, h * 1.18, t, h, f, datei); return B


def lastfeld():
    B = Blatt(.190, .080, 1200); B.rechteck(.004, .006, .058, .074, None, rand=DUNKEL, b=.0030); B.linie([(.031, .018), (.031, .062)], DUNKEL, .0070); B.text(.078, .060, "20t", .0400, DUNKEL, DIN); return B


def linienschild():
    """Blaues Linienschild neben dem Führerstand (eigene Gestaltung)."""
    B = Blatt(1.170, .355, 900, (16, 88, 172)); B.flaeche([(0, .300), (1.170, .262), (1.170, .286), (0, .324)], (250, 204, 20)); B.text(.045, .118, "Franken-Thüringen-", .074, WEISS, SANS); B.text(.045, .222, "Express", .074, WEISS, SANS); B.text(1.125, .222, "RE 19", .074, (250, 204, 20), SANS, anker="r"); return B


def rollstuhl():
    """Weißes Rollstuhlzeichen zwischen den Tastern."""
    B = Blatt(.100, .124, 1200); r = BH.rollstuhl(); B.bild(r.fertig(), .002, .002, .096, .118); return B


def baue_atlas(wagen):
    """Atlas aller Schilder eines Zuges: (Atlas, Maße)."""
    S = dict(db_front=B6.db_zeichen(.202, 1800), regio=regio(), rad=rad(), rad_text=rad(True), klasse1=klasse1(), klasse2=klasse2(), orange=orange(), heimat=zeilen(("DB Regio AG, Region Bayern", "Standort Nürnberg", "Nürnberg"), .027, HELL, 1.55), rev=kasten(.250, .112, ("REV", "14.08.19"), .034), masse=masse("26,80 m"), masse_st=masse("27,27 m"), daten_7801=daten("50 t", "119 Pl."), daten_7852=daten("50 t", "94 Pl."), daten_7660=daten("52 t", "91 Pl."), leer=kasten(.265, .128, (), .02), klein=text("R 150", .034, HELL), tuernr=zeilen(("Tür", "1"), .042), zettel=zettel(), verbot=verbot(), magnet=magnet(), magnet_d=magnet(DUNKEL), tuerfuss=tuerfuss(), tuerzeichen=tuerzeichen(), tuerwarnung=tuerwarnung(), notgriff=notgriff(), anheben=anheben(), hersteller=hersteller(), lastfeld=lastfeld(), linienschild=linienschild(), rollstuhl=rollstuhl(), blitz=BH.blitz(.115), h4a1=zeilen(("H4", "A1"), .030, WEISS, 1.5), batterie=text("S2  7 PzV 385/24V", .034, WEISS), c2=text("C2", .040, WEISS, DIN_FETT), kabel=zeilen(("Fremdeinspeisung", "400 V 50 Hz"), .017, HELL, 1.5), nummer_dg=text("3878", .036, HELL), kc=text("KC", .020), wc=text("WC", .026), stirn=zeilen(("Vor dem Trennen", "Übergang sichern,", "Kabel abziehen"), .0150, WEISS, 1.7), bogen=text("R 150", .024), fahrwerk=text("Fahrwerk G VIII", .020), zugheizung=zeilen(("1000 V  16,7/50 Hz", "1500 V  50 Hz"), .017, WEISS, 1.6))
    for w in wagen: S["uic_" + w.nummer] = uic(w.nummer, w.bauart, w.typ); S["brems_" + w.typ] = bremstafel(w)
    A = BS.Atlas(4096, 8)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    _beschneiden(A); A.bleed(); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Zugzielanzeigen
GRUEN, AUS, GRUND = (196, 226, 58), (33, 37, 31), (15, 18, 15)
VORN, SEITE, LUECKE = (124, 20, 7), (120, 16, 7), 28          # Punkte breit, hoch, Bildpunkte je Punkt
ZEILE_PX = VORN[1] * VORN[2]


HOCH = [0, 1, 1, 2, 2, 3, 4, 5, 5, 6, 7, 7, 8, 9, 10]          # Zeilen der Punktschrift auf 13 Punkte Versalhöhe gestreckt; verdoppelt sind nur Zeilen ohne waagerechte Striche


def _hoch(t, abstand=2): return PS.zeile(t, abstand, False)[HOCH]


def _gross(t):
    """Liniennummer über die volle Höhe der Anzeige."""
    M = PS.zeile(t, 1, True)[:9]; z = np.floor((np.arange(20) + .5) * 9 / 20).astype(int); s = np.floor((np.arange(int(M.shape[1] * 1.5)) + .5) / 1.5).astype(int); return M[z][:, s]


def _setze(M, a, x, y): h, w = M.shape; a = a[:max(0, h - y), :max(0, w - x)]; M[y:y + a.shape[0], x:x + a.shape[1]] |= a.astype(bool)


def vorn(linie, ziel):
    """Kurzes Ziel: Liniennummer in voller Höhe daneben; langes Ziel: beide gleich hoch, wie „RE19 Sonneberg Hbf“ am Wagen in Coburg."""
    b, h, _ = VORN; M = np.zeros((h, b), bool)
    if not ziel: return M
    z = _hoch(ziel)
    if not linie: _setze(M, z, (b - z.shape[1]) // 2, 3); return M
    a = _gross(linie)
    if a.shape[1] + z.shape[1] + 10 > b: a = _hoch(linie); _setze(M, a, 3, 3); _setze(M, z, b - z.shape[1] - 2, 3)
    else: _setze(M, a, 3, 0); f = 3 + a.shape[1]; _setze(M, z, f + (b - f - z.shape[1]) // 2 + 2, 3)
    return M


def seitlich(linie, ziel):
    b, h, _ = SEITE; M = np.zeros((h, b), bool)
    if not ziel: return M
    a = PS.zeile(f"{linie} {ziel}".strip(), 1, False); _setze(M, a, max(0, (b - a.shape[1]) // 2), (h - a.shape[0]) // 2); return M


BREITE = VORN[0] * VORN[2] + LUECKE + SEITE[0] * SEITE[2]
FELD_VORN = (0.0, VORN[0] * VORN[2] / BREITE); FELD_SEITE = ((VORN[0] * VORN[2] + LUECKE) / BREITE, 1.0); HOCH_SEITE = SEITE[1] * SEITE[2] / ZEILE_PX


def zugziel_bild(ziele):
    """Eine Bildzeile je Ziel: links das vordere, rechts das seitliche Feld (oben bündig)."""
    Z = []
    for l, z in ziele: R = np.zeros((ZEILE_PX, BREITE, 3), np.uint8); R[:] = GRUND; a = BH.matrixbild(vorn(l, z), VORN[2], GRUEN, AUS, GRUND); b = BH.matrixbild(seitlich(l, z), SEITE[2], GRUEN, AUS, GRUND); R[:a.shape[0], :a.shape[1]] = a; R[:b.shape[0], -b.shape[1]:] = b; Z.append(R)
    return Image.fromarray(np.concatenate(Z), "RGB")


if __name__ == "__main__":
    import sys
    import massedo as MA
    W, _ = MA.zug(); A, m = baue_atlas(W); im = Image.new("RGB", A.img.size, (120, 60, 60)); im.paste(A.img, (0, 0), A.img); im.save(sys.argv[1] + "/atlas.png"); zugziel_bild([("RE19", "Sonneberg Hbf"), ("RE19", "Nürnberg Hbf"), ("RE19", "Coburg"), ("RE29", "Erfurt Hbf"), ("", ""), ("", "Nicht einsteigen")]).save(sys.argv[1] + "/ziel.png"); print(A.img.size, len(m))
