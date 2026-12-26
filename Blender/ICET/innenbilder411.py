"""Bilder und Innenstoffe des ICE T: Rippenteppich, Velours und Leder der Sitze, Kopfkissen, Buchenholz, Deckenrippen, Reservierungs-
anzeigen mit den Platznummern des Sitzplans, Laufschrift über den Türen, Bildzeichen, Aushänge und Speisekarten.
Farben und Muster nach den Innenfotos von bahn.de und SEAT61; alles hier ist selbst gezeichnet, kein Foto ist als Textur verwendet.
Netzplan, Hefte, Speisekarte und Reservierungen sind ausgedacht."""
import math
import numpy as np
from PIL import Image

import flaechen411          # setzt die Suchpfade
import bau
import masse411 as MA
import beschriftung as BS
import beschriftung411 as BE
import beschriftung612 as B6
import beschriftunghc as BHC
import punktschrifthc as PS
from beschriftung612 import Blatt

TEPPICH, VELOURS, RIPPE, HOLZ = 0.320, 0.096, 0.096, 0.60          # Kantenlängen der Kacheln in m
WEISS, NACHT, ROT, GRUEN, ANTHRAZIT = (246, 247, 246), (22, 30, 74), (200, 18, 26), (0, 128, 74), (52, 56, 62)
F5, F7, FI, FB, FX = BE.F5, BE.F7, BE.FI, BE.FB, BE.FX


# ======================================================================= Kacheln
def _rauschen(r, n, s): return r.normal(0, s, (n, n, 1))


def teppich(tief=(43, 46, 53), hoch=(76, 80, 88), n=256, seed=3):
    """Rippenteppich: Rippen quer zum Wagen (32 mm), dazwischen feine Schlingen."""
    r = np.random.default_rng(seed); x = (np.arange(n) + .5) / n * 10; w = .5 + .5 * np.sin(2 * math.pi * x); w = np.clip((w - .30) / .4, 0, 1); q = np.sin(2 * math.pi * np.arange(n) / 4) * .06; a = np.clip(w[None] + q[:, None], 0, 1)[..., None]
    A = np.array(tief, float) * (1 - a) + np.array(hoch, float) * a; return np.clip(A * (1 + r.normal(0, .07, (n, n, 1))), 0, 255).astype(np.uint8)


def velours(grund=(33, 31, 68), punkt=(112, 118, 168), n=192, seed=5):
    """Sitzbezug der 2. Klasse: dunkelblauer Velours mit versetzten hellen Pünktchen (12 mm)."""
    r = np.random.default_rng(seed); t = (np.arange(n) + .5) / n * 8; X, Y = np.meshgrid(t, t); d = np.minimum(np.hypot((X % 1) - .5, (Y % 1) - .5), np.hypot(((X + .5) % 1) - .5, ((Y + .5) % 1) - .5)); m = np.clip((.105 - d) * n / 8 + .5, 0, 1)[..., None]
    return np.clip(np.array(grund, float) * (1 - m * .85) + np.array(punkt, float) * m * .85 + _rauschen(r, n, 2.6), 0, 255).astype(np.uint8)


def leder(n=512, seed=7):
    """Lederbezug der 1. Klasse: linke Bildhälfte Lehne, rechte Hälfte Sitzkissen, mit abgesteppter Mittelbahn aus Feldern."""
    r = np.random.default_rng(seed); u = (np.arange(n // 2) + .5) / (n // 2) - .5; v = (np.arange(n) + .5) / n; U, V = np.meshgrid(u, v); A = np.ones((n, n // 2)); rille = lambda d, b=.007: np.exp(-(d / b) ** 2); breit = .245
    H = 1.0 - .62 * rille(np.abs(U) - breit) + .16 * rille(np.abs(U) - breit - .016, .010); M = np.abs(U) < breit; L, S = H.copy(), H.copy()
    for z in (.26, .44, .62): L -= .55 * rille(V - z) * M; L += .20 * rille(V - z - .013, .009) * M
    for z in (.36, .70): S -= .50 * rille(V - z) * M; S += .18 * rille(V - z - .013, .009) * M
    H = np.concatenate([L, S], 1); g = r.normal(0, 1, (n, n)); g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1)) / 3; return np.clip(np.array((37, 43, 52), float) * (H * (1 + .055 * g))[..., None], 0, 255).astype(np.uint8)


def buche(farbe=(208, 148, 84), n=256, seed=9):
    """Buchenfurnier: feine Maserung längs v, kurze dunkle Spiegel."""
    r = np.random.default_rng(seed); k = np.arange(n) / n * 2 * math.pi; a = np.zeros((n, n))
    for f in (1, 2, 3, 5, 8, 13, 21, 34): a += np.sin(f * k[None] + r.uniform(0, 6.28) + .8 * np.sin(k[:, None] * r.integers(1, 3) + r.uniform(0, 6.28))) / f ** .55
    a = (a - a.min()) / (a.max() - a.min()); c = np.array(farbe, float) * (1.045 - .125 * (a ** 1.7)[..., None])
    for i, j in r.integers(0, n, (1000, 2)): c[(i + np.arange(6)) % n, j] *= .935
    return np.clip(c + _rauschen(r, n, 1.2), 0, 255).astype(np.uint8)


def rippen(grund=(226, 227, 225), linie=(196, 199, 199), n=64, k=8):
    """Feine Querrippen (12 mm) der Deckenmitte und der Blende unter der Ablage."""
    x = np.abs((np.arange(n) + .5) / n * k % 1 - .5); a = np.clip((x - .28) / .16, 0, 1)[None, :, None] * np.ones((n, 1, 1)); return (np.array(grund, float) * (1 - a) + np.array(linie, float) * a).astype(np.uint8)


def kissen(farbe, schrift, w=384, h=214, seed=4):
    """Kopfkissen mit aufgesetzter Mitte, Ziernähten und kleinem ICE-Schriftzug."""
    r = np.random.default_rng(seed); B = Blatt(.440, .245, w / .440); B.im.paste(tuple(farbe) + (255,), (0, 0) + B.im.size); f = tuple(int(c * .86) for c in farbe); h_ = tuple(min(255, int(c * 1.06)) for c in farbe)
    for y in (.078, .152): B.linie([(.075, y), (.365, y - .004)], f, .0016); B.linie([(.075, y + .002), (.365, y - .002)], h_, .0012)
    B.rechteck(.070, .040, .370, .205, None, r=.040, rand=f, b=.0018); B.text(.345, .196, "ICE", .0165, schrift, FB, anker="l"); A = np.asarray(B.fertig().convert("RGB")).astype(float); y, x = np.mgrid[0:A.shape[0], 0:A.shape[1]]
    q = sum(np.sin(x * a + y * b + p) * s for a, b, p, s in ((.021, .034, 1.0, 1.6), (.052, -.027, 2.2, 1.0), (-.035, .071, .4, .8))); return np.clip(A * (1 + .010 * q)[..., None] + r.normal(0, 1.5, A.shape), 0, 255).astype(np.uint8)


def riffel(n=64, k=4):
    """Schwarzer Gummibelag der Einstiegsstufen mit Längsrillen."""
    x = np.abs((np.arange(n) + .5) / n * k % 1 - .5); a = np.clip((x - .30) / .12, 0, 1)[:, None, None] * np.ones((1, n, 1)); return (np.array((44, 46, 50), float) * (1 - a) + np.array((24, 25, 28), float) * a).astype(np.uint8)


# ======================================================================= Bildzeichen (Tafeln in Metern)
def _tafel(w, h, farbe, ppm=900, r=.0):
    B = Blatt(w, h, ppm); B.rechteck(0, 0, w, h, farbe, r=r); return B


def _nichtraucher(B, x, y, g):
    p = lambda u, v: (x + u * g, y + v * g); B.rechteck(*p(.16, .60), *p(.80, .71), WEISS); [B.linie([p(u, .54), p(u - .04, .44), p(u + .02, .34)], WEISS, g * .035) for u in (.70, .78)]; B.linie([p(.14, .92), p(.88, .22)], (222, 34, 40), g * .10)


def fensterzeichen():
    """Drei Bildzeichen über dem Fenster: Rauchverbot, Fensterplatz mit Mülltrennung, WLAN (Foto 1. Klasse)."""
    g, h, l = .056, .070, .010; B = Blatt(3 * g + 2 * l, h, 1000); [B.rechteck(i * (g + l), 0, i * (g + l) + g, h, NACHT) for i in range(3)]; _nichtraucher(B, 0, .010, g); x = g + l; B.rechteck(x + .021, .012, x + .035, .026, WEISS, r=.003); B.flaeche([(x + .018, .030), (x + .038, .030), (x + .036, .060), (x + .020, .060)], WEISS); x = 2 * (g + l) + g / 2
    [B.bogen(x, .054, r, 218, 322, WEISS, .0050) for r in (.012, .022, .032)]; B.kreis(x, .053, .0042, WEISS); return B


def ruhezone():
    g, h, l = .056, .070, .010; B = Blatt(2 * g + l, h, 1000); [B.rechteck(i * (g + l), 0, i * (g + l) + g, h, NACHT) for i in range(2)]; _nichtraucher(B, 0, .010, g); x = g + l; B.rechteck(x + .020, .012, x + .038, .058, WEISS, r=.004); B.rechteck(x + .023, .018, x + .035, .038, NACHT); B.linie([(x + .008, .060), (x + .050, .012)], (222, 34, 40), .0055); return B


def _laeufer(B, x, y, h, f=WEISS):
    """Laufende Person, Höhe h, Kopf oben bei (x, y)."""
    p = lambda u, v: (x + u * h, y + v * h); B.kreis(*p(.02, .10), h * .090, f); B.linie([p(-.02, .24), p(-.10, .52)], f, h * .16); B.linie([p(-.10, .50), p(.10, .66), p(.06, .92)], f, h * .09); B.linie([p(-.10, .52), p(-.20, .74), p(-.42, .80)], f, h * .09); B.linie([p(0, .26), p(.18, .40), p(.32, .32)], f, h * .07); B.linie([p(-.03, .26), p(-.24, .32), p(-.30, .48)], f, h * .07)


def fluchtweg(links=True):
    w, h = .150, .075; B = _tafel(w, h, GRUEN); m = (lambda x: x) if links else (lambda x: w - x); y = h / 2; B.flaeche([(m(.010), y), (m(.034), .014), (m(.034), .028), (m(.066), .028), (m(.066), .047), (m(.034), .047), (m(.034), .061)], WEISS); _laeufer(B, .108 if links else .046, .006, .064); return B


def notfenster():
    """Zwei grüne Tafeln neben dem Notfenster: Ausstieg und Scheibe einschlagen (Foto 2. Klasse)."""
    B = Blatt(.166, .072, 1000); B.rechteck(0, 0, .078, .072, GRUEN); B.rechteck(.088, 0, .166, .072, GRUEN); _laeufer(B, .026, .008, .056); B.rechteck(.046, .010, .070, .060, None, rand=WEISS, b=.003); B.linie([(.098, .058), (.124, .026)], WEISS, .0055); B.flaeche([(.112, .016), (.120, .009), (.142, .025), (.135, .034), (.126, .026), (.120, .024)], WEISS); [B.linie(q, WEISS, .003) for q in ([(.140, .046), (.156, .038)], [(.144, .054), (.158, .054)], [(.136, .040), (.146, .028)])]; return B


def hammerhinweis():
    B = _tafel(.048, .072, ROT); B.text(.024, .013, "Notfall-", .0075, WEISS, F7, anker="m"); B.text(.024, .024, "hammer", .0075, WEISS, F7, anker="m"); B.linie([(.012, .058), (.030, .038)], WEISS, .005); B.flaeche([(.022, .034), (.028, .029), (.041, .039), (.036, .046)], WEISS); return B


def loescher():
    g = .100; B = _tafel(g, g, ROT); B.rechteck(.034, .036, .062, .090, WEISS, r=.008); B.rechteck(.042, .024, .054, .038, WEISS); B.linie([(.030, .020), (.066, .028)], WEISS, .006); B.bogen(.052, .050, .026, -80, 60, WEISS, .005); B.flaeche([(.066, .070), (.076, .070), (.080, .088), (.062, .088)], WEISS); return B


def klasse(z):
    B = Blatt(.100, .130, 900); B.text(.050, .126, z, .118, WEISS, F7, anker="m"); return B


def _wc(rolli=False):
    w = .120 if not rolli else .190; B = _tafel(w, .120, NACHT, 900, .004); f = WEISS
    B.kreis(.034, .024, .0095, f); B.flaeche([(.022, .037), (.046, .037), (.045, .074), (.040, .074), (.040, .106), (.028, .106), (.028, .074), (.023, .074)], f); B.linie([(.060, .014), (.060, .108)], f, .0025); B.kreis(.086, .024, .0095, f); B.flaeche([(.080, .037), (.092, .037), (.104, .080), (.094, .080), (.094, .106), (.078, .106), (.078, .080), (.068, .080)], f)
    if rolli: B.bild(BHC.rollstuhl().fertig(), .126, .030, .056, .062)
    return B


def bild_quadrat(art):
    """Dunkelblaue Tafeln 105 x 105 mm für die Einstiegsräume."""
    g = .105; B = _tafel(g, g, NACHT, 900, .003); f = WEISS; p = lambda u, v: (u * g, v * g)
    if art == "restaurant": [B.linie([p(u, .16), p(u, .36)], f, .0032) for u in (.24, .31, .38)]; B.linie([p(.24, .38), p(.38, .38)], f, .006); B.linie([p(.31, .38), p(.31, .84)], f, .006); B.flaeche([p(.62, .16), p(.72, .22), p(.74, .50), p(.66, .52)], f); B.linie([p(.65, .16), p(.65, .84)], f, .006)
    elif art == "gepaeck": B.rechteck(*p(.18, .40), *p(.82, .82), f, r=.006); B.rechteck(*p(.38, .24), *p(.62, .44), None, r=.004, rand=f, b=.006); [B.linie([p(u, .40), p(u, .82)], NACHT, .003) for u in (.32, .68)]
    elif art == "kind": B.kreis(*p(.36, .26), .0125, f); B.linie([p(.36, .40), p(.36, .66)], f, .014); [B.linie(q, f, .007) for q in ([p(.36, .44), p(.16, .54)], [p(.36, .44), p(.58, .50)], [p(.36, .64), p(.24, .88)], [p(.36, .64), p(.48, .88)])]; B.kreis(*p(.72, .60), .013, (238, 170, 40)); B.kreis(*p(.72, .60), .013, None, rand=f, b=.003)
    elif art == "telefon": B.linie([p(.22, .30), p(.36, .56), p(.70, .80)], f, .016); B.kreis(*p(.24, .28), .011, f); B.kreis(*p(.74, .80), .011, f); [B.bogen(*p(.44, .44), r, -80, 10, f, .004) for r in (.020, .031)]
    elif art == "dienst": B.kreis(*p(.50, .28), .0135, f); B.rechteck(*p(.34, .15), *p(.66, .24), f, r=.002); B.flaeche([p(.26, .46), p(.74, .46), p(.78, .90), p(.22, .90)], f); B.linie([p(.50, .48), p(.50, .88)], NACHT, .0035)
    elif art == "rad": B.bild(BHC.rad(0.60, 0.37).fertig(), *p(.14, .27), .72 * g, .46 * g)
    elif art == "rolli": B.bild(BHC.rollstuhl().fertig(), *p(.22, .16), .56 * g, .68 * g)
    elif art == "strom": B.kreis(*p(.50, .50), .034, None, rand=f, b=.0045); [B.kreis(*p(u, .50), .0050, f) for u in (.36, .64)]; [B.rechteck(*p(.46, v), *p(.54, v + .06), f) for v in (.20, .74)]
    return B


def notbremse():
    B = _tafel(.090, .120, ROT, 1000); B.text(.045, .021, "Notbremse", .0100, WEISS, F7, anker="m"); y = .036
    for t in ("Griff nur bei Gefahr ziehen.", "Missbrauch wird bestraft.", "", "Emergency brake", "Pull only in case of danger.", "", "Frein d'urgence"): B.text(.045, y, t, .0050, WEISS, F5, anker="m"); y += .0118
    return B


def nottuer():
    B = _tafel(.090, .120, GRUEN, 1000); B.text(.045, .020, "Notöffnung Tür", .0088, WEISS, F7, anker="m"); y = .036
    for t in ("Nur bei Stillstand!", "1  Klappe öffnen", "2  Griff ziehen", "3  Tür aufdrücken", "", "Emergency exit", "Only when train has stopped"): B.text(.045, y, t, .0048, WEISS, F5, anker="m"); y += .0118
    return B


def tuerhinweis():
    B = _tafel(.090, .060, WEISS, 1000, .003); B.rechteck(0, 0, .090, .014, ROT); B.text(.045, .0105, "Achtung · Attention", .0066, WEISS, F7, anker="m"); y = .025
    for t in ("Türen schließen selbsttätig", "Doors close automatically", "Stufe fährt aus"): B.text(.045, y, t, .0050, (30, 34, 40), F5, anker="m"); y += .0118
    return B


# ----------------------------------------------------------------------- Drucksachen
def _gericht(B, x, y, r, farben, seed):
    """Teller von oben mit ein paar farbigen Flächen."""
    q = np.random.default_rng(seed); B.kreis(x, y, r, (236, 236, 232)); B.kreis(x, y, r * .80, (250, 250, 248))
    for f in farben: a, d = q.uniform(0, 6.28), q.uniform(.10, .42) * r; B.kreis(x + d * math.cos(a), y + d * math.sin(a), r * q.uniform(.20, .36), f)


def speisekarte(variante=0):
    """Tischset im Bordrestaurant: Speisen mit Preisen, eigene Zeichnung."""
    w, h = .420, .297; B = _tafel(w, h, (250, 250, 247), 560); B.rechteck(0, 0, w * .46, .030, ROT if variante == 0 else (40, 110, 60)); B.text(.012, .021, ("Unser Frühstück", "Warm und deftig")[variante], .0125, WEISS, F7); DU = (52, 54, 58)
    essen = [("Käse und Schinken", (238, 202, 80), (222, 140, 130)), ("Müsli mit Obst", (180, 130, 70), (190, 40, 60)), ("Rührei mit Speck", (244, 206, 70), (170, 80, 60)), ("Croissant", (206, 140, 60), (222, 170, 90))] if variante == 0 else [("Currywurst", (190, 70, 30), (226, 160, 50)), ("Linsensuppe", (150, 96, 44), (90, 140, 60)), ("Rouladen mit Klößen", (112, 60, 36), (232, 214, 160)), ("Gemüsecurry", (232, 170, 40), (80, 150, 70))]
    for i, (t, a, b) in enumerate(essen): x, y = (.052 + .215 * (i % 2)), (.088 + .120 * (i // 2)); _gericht(B, x, y, .040, (a, b, a, b, (110, 160, 70)), i + 7 * variante); B.text(x + .050, y - .012, t, .0068, DU, F7); B.text(x + .050, y + .002, "mit Brot und Butter" if variante == 0 else "frisch aus der Bordküche", .0050, (110, 112, 116), F5); B.text(x + .050, y + .020, ("6,90 €", "5,40 €", "7,80 €", "2,90 €")[i], .0080, ROT, F7)
    B.text(.012, .286, "Bordrestaurant · Guten Appetit!", .0080, DU, F5); B.bild(BS.logo_bild("Deutsche_Bahn_AG-Logo.png"), w - .052, h - .036, .040, .028); return B


def heft(k):
    """Titelseiten von Heften in den Haltern (ausgedacht)."""
    w, h = .150, .210; bunt = [((228, 60, 66), "unterwegs", "Dezember"), ((44, 120, 168), "Ihr Reiseplan", "ICE 1175"), ((64, 142, 84), "Bahn & Natur", "Heft 4")][k]; B = _tafel(w, h, (250, 250, 248), 620); B.rechteck(0, .046, w, h - .026, bunt[0]); B.text(.010, .034, bunt[1], .0165, (30, 32, 38), F7, breite=min(.128, .012 * len(bunt[1]))); r = np.random.default_rng(k)
    for i in range(7): B.kreis(r.uniform(.02, .13), r.uniform(.07, .17), r.uniform(.008, .026), tuple(int(c) for c in r.integers(120, 255, 3)))
    B.text(.010, h - .010, bunt[2], .0080, (80, 84, 90), F5); return B


def netz():
    """Streckenschema der ICE-T-Linien, eigene Zeichnung."""
    w, h = .594, .420; B = _tafel(w, h, (250, 251, 251), 620); B.rechteck(0, 0, w, .044, ROT); B.text(.016, .031, "ICE-T-Linien im Überblick", .0185, WEISS, F7); D = (40, 44, 50)
    P = {"Hamburg": (.170, .080), "Berlin": (.350, .115), "Halle": (.300, .172), "Leipzig": (.360, .180), "Dresden": (.470, .195), "Erfurt": (.245, .205), "Fulda": (.165, .225), "Frankfurt": (.095, .255), "Wiesbaden": (.050, .235), "Coburg": (.262, .245), "Bamberg": (.250, .272), "Würzburg": (.165, .275), "Nürnberg": (.272, .300), "Regensburg": (.350, .325), "Passau": (.430, .345), "Linz": (.480, .355), "Wien": (.552, .350), "Ingolstadt": (.290, .345), "München": (.300, .385)}
    for f, l in (((200, 18, 26), ("Hamburg", "Berlin", "Halle", "Erfurt", "Coburg", "Bamberg", "Nürnberg", "Ingolstadt", "München")), ((24, 92, 168), ("Wiesbaden", "Frankfurt", "Fulda", "Erfurt", "Leipzig", "Dresden")), ((46, 138, 70), ("Frankfurt", "Würzburg", "Nürnberg", "Regensburg", "Passau", "Linz", "Wien"))): B.linie([P[o] for o in l], f, .0052)
    for o, (x, y) in P.items(): B.kreis(x, y, .0052, WEISS, rand=D, b=.0018); B.text(x + .009, y - .004, o, .0076 if o != "Coburg" else .0100, D, F7 if o == "Coburg" else F5)
    return B


def hinweisblatt(k):
    w, h = .210, .297; t = [("Ruhebereich", ("Bitte telefonieren Sie", "in den Einstiegsräumen.", "Vielen Dank!")), ("Reservieren", ("Ihr Platz ist sicher:", "Reservierung im Internet", "oder am Schalter."))][k]; B = _tafel(w, h, (250, 251, 251), 620, .002); B.rechteck(0, 0, w, .100, (24, 60, 112) if k == 0 else ROT); B.text(.016, .070, t[0], .026, WEISS, F7, breite=.178); y = .140
    for z in t[1]: B.text(.016, y, z, .0115, (44, 48, 56), F5); y += .024
    B.bild(BS.logo_bild("Deutsche_Bahn_AG-Logo.png"), w - .070, h - .058, .054, .038); return B


def baue_innenatlas():
    """Alle Zeichen und Drucksachen innen. Rückgabe (Atlas, Maße in Metern)."""
    S = dict(fensterzeichen=fensterzeichen(), ruhezone=ruhezone(), flucht_l=fluchtweg(True), flucht_r=fluchtweg(False), notfenster=notfenster(), hammerhinweis=hammerhinweis(), loescher=loescher(), kl1=klasse("1"), kl2=klasse("2"), wc=_wc(), wc_rolli=_wc(True), notbremse=notbremse(), nottuer=nottuer(), tuerhinweis=tuerhinweis(), karte0=speisekarte(0), karte1=speisekarte(1), netz=netz(), blatt0=hinweisblatt(0), blatt1=hinweisblatt(1))
    for a in ("restaurant", "gepaeck", "kind", "telefon", "dienst", "rad", "rolli", "strom"): S["q_" + a] = bild_quadrat(a)
    for k in range(3): S[f"heft{k}"] = heft(k)
    A = BS.Atlas(1024, 6)
    for n, b in sorted(S.items(), key=lambda q: -q[1].px[1]): A.add(n, b.fertig())
    B6._beschneiden(A); A.img = BE.fuellen(A.img); return A, {n: (b.w, b.h) for n, b in S.items()}


# ======================================================================= Reservierungsanzeigen
RES = (0.210, 0.0394)                                  # Breite und Höhe des Fensters der Anzeige
RES_PX, RES_SP = (128, 24), 8
_FAHRT = ("Nürnberg-Berlin", "München-Erfurt", "Bamberg-Halle", "Coburg-Berlin", "Erfurt-Hamburg", "ggf. reserviert", "München-Hamburg", "Nürnberg-Halle")


def reservierungen(gruppen):
    """Anzeigen über den Sitzen: links die gedruckten Platznummern untereinander, rechts rote Leuchtschrift. gruppen = Liste von
    Nummernpaaren. Rückgabe Bild, {Paar: (u0, v0, u1, v1)}."""
    from PIL import ImageDraw
    r = np.random.default_rng(1176); b, h = RES_PX; n = len(gruppen); ze = 1
    while ze * RES_SP < n: ze *= 2
    A = Image.new("RGB", (b * RES_SP, h * ze), (5, 5, 7)); d = ImageDraw.Draw(A); f = B6.font(F7, 11); F = {}
    for k, g in enumerate(gruppen):
        x, y = b * (k % RES_SP), h * (k // RES_SP); F[g] = ((k % RES_SP) / RES_SP + .002, 1 - (k // RES_SP + 1) / ze + .002, (k % RES_SP + 1) / RES_SP - .002, 1 - (k // RES_SP) / ze - .002)
        for i, q in enumerate(g[:2]):
            yy = y + (1 if i == 0 else 12) + (0 if len(g) > 1 else 5); d.text((x + 3, yy - 1), str(q), font=f, fill=(196, 200, 206)); t = _FAHRT[int(r.integers(len(_FAHRT)))] if r.random() < .55 else ""; a = PS.zeile(t, 1, False) if t else None
            if a is not None:
                a = a[:11, :b - 30]
                for i_, j_ in zip(*np.nonzero(a)): A.putpixel((x + 27 + int(j_), yy + int(i_)), (255, 46, 30))
    return A, F


# ======================================================================= Laufschrift über den Türen
LAUF = (1.080, 0.0900); LAUF_N = (144, 12)


KURZ = {"Berlin Gesundbrunnen": "Berlin Gesundbr.", "Frankfurt (Main) Hbf": "Frankfurt(M) Hbf"}


def laufschrift():
    """Rote Leuchtschrift über den Durchgängen: je Zugziel eine Bildzeile (gleiche Reihenfolge wie die Zugzielanzeigen außen)."""
    Z = []
    for zug, ziel, _, halte in BE.ZIELE:
        M = np.zeros((LAUF_N[1], LAUF_N[0]), bool); t = f"{zug} {KURZ.get(ziel, ziel)}".strip() if halte else (ziel or "Willkommen im ICE T"); a = PS.zeile(t, 1)
        if a.shape[1] > LAUF_N[0] - 2: a = PS.zeile(t, 1, False)
        a = a[:LAUF_N[1], :LAUF_N[0] - 2]; x = (LAUF_N[0] - a.shape[1]) // 2; M[(LAUF_N[1] - a.shape[0]) // 2:][:a.shape[0], x:x + a.shape[1]] |= a; Z.append(BHC.matrixbild(M, 4, (255, 52, 30), (44, 10, 9), (10, 6, 7)))
    return Image.fromarray(np.concatenate(Z), "RGB")


# ======================================================================= Materialien
def materialien(M, P):
    """Innenstoffe des ICE T. P = Materialfunktion (principled ohne Altlasten)."""
    from material import srgb
    B = lambda name, bild, **k: bau.image_material(name, bau.image_from_array(name, bild), **k)
    # Böden
    M["teppich"] = B("Teppich", teppich(), rough=.95); M["teppich_blau"] = B("Teppich Restaurant", teppich((30, 36, 54), (58, 66, 88), seed=4), rough=.95); M["linie_blau"] = P("Teppich Linie blau", srgb(40, 62, 190), rough=.8); M["gummiboden"] = B("Einstieg Gummibelag", riffel(), rough=.6); M["trittkante"] = P("Trittkante gelb", srgb(236, 186, 30), rough=.5); M["wc_boden"] = P("WC Boden", srgb(74, 78, 86), rough=.55)
    # Wände und Decke
    M["wand_i"] = P("Innenwand creme", srgb(224, 223, 217), rough=.42, coat=.15, coat_rough=.3); M["wand_leibung"] = P("Fensterleibung", srgb(216, 216, 211), rough=.36, coat=.25, coat_rough=.25); M["fuge_i"] = P("Innenfuge", srgb(118, 119, 118), rough=.7); M["sockel_i"] = P("Wandsockel", srgb(70, 74, 82), rough=.6); M["haken_i"] = P("Mantelhaken", srgb(226, 226, 220), rough=.3, coat=.4)
    M["blende_i"] = B("Blende gerippt", rippen((205, 204, 201), (184, 183, 181)), rough=.5); M["decke_rippe"] = B("Decke gerippt", rippen(), rough=.5); M["decke_i"] = P("Decke creme", srgb(230, 230, 225), rough=.45); M["band_rot"] = P("Deckenband rot", srgb(232, 92, 84), rough=.4, coat=.2); M["band_orange"] = P("Deckenband orange", srgb(244, 150, 60), rough=.4)
    M["ablage_glas"] = P("Ablage Milchglas", srgb(203, 212, 202), rough=.22, coat=.5, coat_rough=.08); M["ablage_rohr"] = P("Ablage Rohr", srgb(206, 208, 210), rough=.14, metal=1.0); M["ablage_steg"] = P("Ablage Steg", srgb(50, 54, 64), rough=.35, metal=.4); M["rollo"] = P("Rollo", srgb(66, 68, 74), rough=.8); M["rolloschiene"] = P("Rolloschiene", srgb(150, 153, 156), rough=.35, metal=.7)
    # Holz
    M["buche"] = B("Buche Wand", buche((198, 128, 72)), rough=.36, coat=.35); M["buche_tisch"] = B("Buche Tisch", buche((216, 160, 92), seed=11), rough=.28, coat=.5); M["buche_kante"] = P("Tischkante hell", srgb(228, 186, 122), rough=.34, coat=.4); M["buche_erste"] = B("Buche Trennwand", buche((190, 112, 60), seed=13), rough=.34, coat=.4); M["buche_platte"] = B("Buche Restaurant", buche((206, 142, 88), seed=17), rough=.30, coat=.45)
    M["wulst"] = B("Trennwand Polster", rippen((190, 188, 180), (166, 164, 157), k=5), rough=.75); M["stahl_blank"] = P("Edelstahl blank", srgb(196, 198, 200), rough=.10, metal=1.0); M["stahl_matt"] = P("Edelstahl matt", srgb(178, 181, 184), rough=.34, metal=.95)
    # Sitze
    M["velours"] = B("Sitzbezug 2. Klasse", velours(), rough=.92); M["leder_1"] = B("Sitzbezug 1. Klasse", leder(), rough=.38, coat=.15); M["leder_glatt"] = P("Leder schwarzblau", srgb(37, 43, 52), rough=.40, coat=.15, coat_rough=.35); M["kissen_2"] = B("Kopfkissen 2. Klasse", kissen((132, 164, 226), (52, 92, 176)), rough=.85); M["kissen_1"] = B("Kopfkissen 1. Klasse", kissen((126, 134, 140), (206, 210, 212)), rough=.80)
    M["sitz_schale"] = P("Sitzschale grau", srgb(152, 156, 164), rough=.42, coat=.2); M["sitz_ruecken_i"] = P("Sitzruecken dunkel", srgb(62, 65, 76), rough=.55); M["armpolster"] = P("Armlehne Polster", srgb(58, 60, 78), rough=.6); M["armpolster_1"] = P("Armlehne Leder", srgb(34, 39, 46), rough=.42, coat=.2); M["sitz_fuss"] = P("Sitzfuss", srgb(66, 69, 74), rough=.45, metal=.4); M["klapptisch"] = P("Klapptisch grau", srgb(136, 141, 150), rough=.4, coat=.2); M["netz_i"] = P("Sitztasche", srgb(28, 30, 40), rough=.9); M["tisch_grau"] = P("Tisch Einsatz grau", srgb(176, 180, 180), rough=.4)
    M["leder_rot"] = P("Restaurant Leder rot", srgb(146, 24, 31), rough=.40, coat=.2, coat_rough=.3); M["leder_naht"] = P("Restaurant Leder Naht", srgb(98, 13, 20), rough=.6); M["sockel_blau"] = P("Banksockel blaugrau", srgb(48, 58, 78), rough=.5, coat=.1); M["fahrersitz"] = P("Fahrersitz Stoff", srgb(34, 38, 52), rough=.85)
    # Einbauten
    M["grau_i"] = P("Einbau hellgrau", srgb(188, 192, 194), rough=.42, coat=.15); M["dunkel_i"] = P("Einbau anthrazit", srgb(52, 55, 62), rough=.5); M["schwarz_i"] = P("Innen schwarz", srgb(18, 19, 22), rough=.45); M["anzeige_i"] = P("Anzeige Gehaeuse", srgb(16, 17, 20), rough=.25, coat=.5); M["rot_i"] = P("Notgriff rot", srgb(206, 24, 30), rough=.35, coat=.4); M["keramik"] = P("Keramik weiss", srgb(238, 240, 239), rough=.16, coat=.6); M["spiegel"] = P("Spiegel", (.86, .88, .89), rough=.03, metal=1.0); M["wc_wand"] = P("WC Wand", srgb(222, 226, 226), rough=.32, coat=.3); M["wc_blau"] = P("WC Waschtisch", srgb(62, 92, 140), rough=.3, coat=.4); M["papier"] = P("Papier", srgb(240, 240, 236), rough=.8)
    M["glas_i"] = P("Glas innen klar", (.62, .68, .67), rough=.02, alpha=.13, spec=.8); M["glas_satin"] = P("Glas satiniert", (.80, .86, .85), rough=.35, alpha=.55, spec=.6)
    # Licht
    from material411 import LICHTER as L
    licht = lambda n: P(n, tuple(L[n][0]), rough=.4, emit=tuple(L[n][0]), emit_strength=L[n][1])
    M["licht_ablage"] = licht("Licht_Ablage"); M["licht_restaurant"] = licht("Licht_Restaurant"); M["taster_blau"] = P("Taster blau", srgb(70, 110, 255), rough=.4, emit=(.12, .25, 1.0), emit_strength=3.0)


if __name__ == "__main__":
    import sys, os
    z = sys.argv[1]; os.makedirs(z, exist_ok=True)
    for n, b in dict(teppich=teppich(), blau=teppich((30, 36, 54), (58, 66, 88)), velours=velours(), leder=leder(), buche=buche(), buche1=buche((190, 112, 60)), rippen=rippen(), k2=kissen((132, 164, 226), (52, 92, 176)), k1=kissen((126, 134, 140), (206, 210, 212)), riffel=riffel()).items(): Image.fromarray(b).save(f"{z}/{n}.png")
    A, m = baue_innenatlas(); A.img.save(z + "/innenatlas.png"); print(A.img.size, len(m)); laufschrift().save(z + "/lauf.png"); t, F = reservierungen([(k, k + 2) for k in range(11, 115, 4)]); t.save(z + "/res.png"); print(t.size)
