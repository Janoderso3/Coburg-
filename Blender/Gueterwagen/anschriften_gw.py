"""Anschriften der Güterwagen nach TSI und AVV: Fahrzeugnummer, Lastgrenzen, Längen, Eigengewicht, Bogenhalbmesser, Untersuchung, Bremse,
Halterzeichen. Alles selbst gesetzt (D-DIN), Werte aus den Datenblättern. Dazu die Beschriftung von Containern und Anhängern.

Ein Zug hat zwei Bildtafeln: 'Wagenschilder' (alles, was am Wagen steht) und 'Ladungsschilder' (Firmenzeichen, Behälternummern)."""
import math
import numpy as np

from basis_gw import *          # noqa: F401,F403
import bau
import beschriftung as BS
import firmen as FI
from beschriftung612 import DIN, DIN_FETT, Blatt, _beschneiden, db_zeichen
from beschriftung193 import GROT
from beschriftung650 import fuellen

WEISS, SCHWARZ, PPM = (238, 240, 238), (20, 21, 23), 430
OFF = .0025

# Gattung, Bauart, Länge über Puffer, Ladelänge, Drehzapfenabstand, Eigengewicht, kleinster Bogen, Lastgrenzen S, Sterne, Bremsart, Bremsgewicht
DATEN = {
    "sgns": dict(gattung="Sgns", bauart="696", lueb="19,64", lade="18,40", dz="14,20", eigen="18 700", bogen="75", rampe="2°30'", s=("45,0", "53,0", "63,0", "71,0"), sterne=3, bremse="KE-GP-A", gew="max 72 t"),
    "kessel": dict(gattung="Zans", bauart="", lueb="17,00", lade=None, dz="11,46", eigen="24 500", bogen="35", rampe="3°30'", s=("39,5", "47,5", "55,5", "65,5"), sterne=2, bremse="KE-GP-A", gew="max 58 t"),
    "habb": dict(gattung="Habbiins", bauart="344", lueb="23,90", lade="22,64", dz="18,36", eigen="27 000", bogen="60", rampe="2°30'", s=("37,0", "45,0", "55,0", "62,5"), sterne=2, bremse="KE-GP-A", gew="max 70 t", flaeche="63,8 m²", raum="170,0 m³"),
    "t3000": dict(gattung="Sdggmrss", bauart="738", lueb="34,20", lade="2 x 16,18", dz="2 x 14,20", eigen="34 800", bogen="75", rampe="2°30'", s=("61,0", "73,0", "85,0", "100,0"), sterne=3, bremse="KE-GP-A", gew="max 108 t"),
    "falns": dict(gattung="Falns", bauart="121", lueb="13,04", lade="12,12", dz="7,70", eigen="24 240", bogen="75", rampe="2°30'", s=("39,5", "47,5", "57,5", "65,5"), sterne=2, bremse="KE-GP-A", gew="max 58 t", raum="90,0 m³"),
    "snps": dict(gattung="Snps", bauart="719", lueb="20,84", lade="19,00", dz="15,80", eigen="24 990", bogen="35", rampe="3°30'", s=("39,0", "47,0", "57,0", "63,0"), sterne=2, bremse="KE-GP-A", gew="max 72 t", flaeche="52,0 m²"),
}


def pruefziffer(z):
    """Prüfziffer der zwölfstelligen Fahrzeugnummer (Verdoppeln jeder zweiten Stelle von links)."""
    return (10 - sum(sum(divmod(int(c) * (2 - i % 2), 10)) for i, c in enumerate(z)) % 10) % 10


def behaelternummer(code, nr):
    """Prüfziffer nach ISO 6346; Rückgabe 'MSKU 412345 7'."""
    W = {}; n = 10
    for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if n % 11 == 0: n += 1
        W[c] = n; n += 1
    s = code + nr; q = sum((W[c] if c.isalpha() else int(c)) * 2 ** i for i, c in enumerate(s)) % 11 % 10; return f"{code} {nr} {q}"


# ======================================================================= Einzelne Anschriften
def _kasten(B, w, h, f, b=.0055): B.rechteck(b / 2, b / 2, w - b / 2, h - b / 2, None, rand=f, b=b)


def uic(z, halter, gattung, bauart, f, tausch="TEN RIV", ppm=PPM):
    """z = elf Ziffern. Vier Zeilen wie am Wagen: Tauschcode, Land und Halter, Nummer, Gattung mit Bauart."""
    p = pruefziffer(z); B = Blatt(.96, .540, ppm); B.text(.006, .092, f"{z[:2]}  {tausch}".rstrip(), .074, f, DIN); B.text(.006, .198, f"{z[2:4]}  {halter}", .074, f, DIN); w = B.text(.006, .345, f"{z[4:8]} {z[8:11]}", .112, f, DIN); B.text(.006 + w + .004, .345, f"-{p}", .080, f, DIN); w = B.text(.006, .482, gattung, .096, f, DIN)
    if bauart: B.text(.006 + w + .008, .430, bauart, .044, f, DIN)
    return B


def raster(s, f, sterne=2, cm=None, ppm=PPM):
    """Lastgrenzraster mit den Streckenklassen A bis D und der Zeile für 120 km/h."""
    n = len(s); c, h, l = .128, .074, .076; w = l + n * c; B = Blatt(w + .006 + .050 * sterne, 3 * h + .006, ppm); b = .0045
    B.rechteck(l, .002, w, .002 + h, None, rand=f, b=b); B.rechteck(.002, .002 + h, w, .002 + 2 * h, None, rand=f, b=b); B.rechteck(.002, .002 + 2 * h, w, .002 + 3 * h, None, rand=f, b=b); [B.linie([(l + i * c, .002), (l + i * c, .002 + 2 * h)], f, b) for i in range(n)]; B.linie([(l, .002 + h), (l, .002 + 3 * h)], f, b)
    for i, (k, v) in enumerate(zip("ABCD" if n == 4 else ("A", "B1", "B2", "C", "D"), s)): B.text(l + (i + .5) * c, .002 + h * .80, k, .046, f, DIN, anker="m"); B.text(l + (i + .5) * c, .002 + h * 1.80, v, .046, f, DIN, anker="m", breite=c * .82 if len(v) > 3 else None)
    B.text(.002 + l / 2, .002 + h * 1.80, "S", .046, f, DIN, anker="m"); B.text(.002 + l / 2, .002 + h * 2.80, "120", .044, f, DIN, anker="m", breite=l * .80); B.text(l + n * c / 2, .002 + h * 2.80, "00,0 t", .046, f, DIN, anker="m")
    for i in range(sterne): x, y = w + .030 + .048 * i, .002 + h * 2.5; B.flaeche([(x + (.022 if k % 2 == 0 else .009) * math.sin(math.pi * k / 5), y - (.022 if k % 2 == 0 else .009) * math.cos(math.pi * k / 5)) for k in range(10)], f)
    return B


def raster_cm(k, v, f, ppm=PPM):
    """Zusätzliche Lastgrenzen der DB für die Klassen CM2 bis CM4 bei 100 km/h."""
    n = len(k); c, h, l = .140, .074, .110; w = l + n * c; B = Blatt(w + .006, 2 * h + .006, ppm); b = .0045; [B.rechteck(.002, .002 + i * h, w, .002 + (i + 1) * h, None, rand=f, b=b) for i in (0, 1)]; [B.linie([(l + i * c, .002), (l + i * c, .002 + 2 * h)], f, b) for i in range(n)]; B.text(l / 2, .002 + h * .80, "DB", .046, f, DIN, anker="m"); B.text(l / 2, .002 + h * 1.80, "100", .044, f, DIN, anker="m")
    for i in range(n): B.text(l + (i + .5) * c, .002 + h * .80, k[i], .044, f, DIN, anker="m", breite=c * .84); B.text(l + (i + .5) * c, .002 + h * 1.80, v[i], .046, f, DIN, anker="m", breite=c * .80)
    return B


def db_silber(h, ppm=430):
    """DB-Zeichen für helle Wagen: rotes Zeichen mit rotem Rahmen, ohne weiße Außenlinie."""
    im = BS.logo_bild("Deutsche_Bahn_AG-Logo.png"); w = h * im.width / im.height; B = Blatt(w, h, ppm); B.bild(im, 0, 0, w, h); return B


def _mass(B, x0, x1, y, f, h=.030, b=.0050, pfeil=True):
    """Maßlinie mit Endstrichen."""
    B.linie([(x0, y - h), (x0, y + h)], f, b); B.linie([(x1, y - h), (x1, y + h)], f, b)


def lueb(t, f, ppm=PPM): B = Blatt(.420, .074, ppm); w = B.text(.210, .058, t + " m", .044, f, DIN, anker="m"); [B.linie([(a, .037), (c, .037)], f, .005) for a, c in ((.006, .210 - w / 2 - .012), (.210 + w / 2 + .012, .414))]; _mass(B, .006, .414, .037, f); return B
def ladelaenge(t, f, ppm=PPM): B = Blatt(.420, .110, ppm); B.text(.210, .052, t + " m", .044, f, DIN, anker="m"); B.linie([(.006, .084), (.414, .084)], f, .005); _mass(B, .006, .414, .084, f, .022); return B
def drehzapfen(t, f, ppm=PPM): B = Blatt(.420, .092, ppm); B.text(.210, .050, t + " m", .044, f, DIN, anker="m"); B.linie([(.030, .070), (.390, .070)], f, .005); [B.kreis(x, .070, .017, None, f, .005) for x in (.026, .394)]; return B
def eigen(t, f, ppm=PPM): B = Blatt(.330, .078, ppm); _kasten(B, .330, .078, f); B.text(.165, .060, t + " kg", .044, f, DIN, anker="m"); return B
def bogen(t, f, ppm=PPM): B = Blatt(.250, .078, ppm); _kasten(B, .250, .078, f); B.text(.125, .060, f"R {t} m", .044, f, DIN, anker="m"); return B
def rampe(t, f, ppm=PPM): B = Blatt(.250, .078, ppm); _kasten(B, .250, .078, f); B.linie([(.066, .022), (.018, .056), (.066, .056)], f, .005); B.text(.152, .060, t, .042, f, DIN, anker="m"); return B
def gewicht(t, f, ppm=PPM): B = Blatt(.360, .160, ppm); _kasten(B, .360, .160, f); B.linie([(0, .080), (.360, .080)], f, .0045); B.text(.180, .062, t[0], .044, f, DIN, anker="m"); B.text(.180, .142, t[1], .044, f, DIN, anker="m"); return B


def flaeche(t, f, ppm=PPM):
    """Ladefläche im Sechseck."""
    B = Blatt(.330, .096, ppm); q = [(.004, .048), (.036, .004), (.294, .004), (.326, .048), (.294, .092), (.036, .092), (.004, .048), (.036, .004)]; B.linie(q, f, .005); B.text(.165, .069, t, .044, f, DIN, anker="m"); return B


def raum(t, f, ppm=PPM):
    """Laderaum im Quader."""
    B = Blatt(.370, .170, ppm); B.linie([(.004, .064), (.300, .064), (.300, .164), (.004, .164), (.004, .060)], f, .005); B.linie([(.004, .064), (.066, .004), (.364, .004), (.364, .104), (.300, .164)], f, .005); B.linie([(.300, .064), (.364, .004)], f, .005); B.text(.152, .134, t, .044, f, DIN, anker="m"); return B


def rev(werk, f, ppm=PPM):
    """Untersuchungsraster: Frist in Jahren, Werkstatt, Datum."""
    B = Blatt(.620, .150, ppm); _kasten(B, .620, .150, f); B.linie([(.150, 0), (.150, .150)], f, .0045); B.linie([(.150, .075), (.620, .075)], f, .0045); B.text(.075, .064, "REV", .040, f, DIN, anker="m"); B.text(.075, .132, "6", .044, f, DIN, anker="m"); B.text(.385, .058, werk, .040, f, DIN, anker="m"); B.text(.385, .134, "+ 3 M", .038, f, DIN, anker="m"); return B


def bremse(t, f, ppm=PPM):
    """Bremsart mit K-Sohle im Kreis."""
    B = Blatt(.460, .082, ppm); w = B.text(.004, .062, t, .050, f, DIN); B.kreis(w + .058, .040, .034, None, f, .0055); B.text(w + .058, .0595, "K", .040, f, DIN, anker="m"); return B


def halter(z, f, ppm=PPM): B = Blatt(.900, .058 * len(z) + .010, ppm); [B.text(.004, .046 + i * .058, t, .034, f, DIN) for i, t in enumerate(z)]; return B
def tafel(ppm=330): B = Blatt(.400, .300, ppm, (28, 30, 32)); B.rechteck(.004, .004, .396, .296, None, rand=WEISS, b=.010); return B          # schwarze Kreidetafel
def zettelhalter(ppm=500):
    """Zettelkasten mit Drahtgitter."""
    B = Blatt(.260, .200, ppm, (188, 190, 188)); [B.linie([(x, .008), (x, .192)], (72, 74, 76), .0032) for x in np.arange(.016, .250, .0152)]; [B.linie([(.008, y), (.252, y)], (72, 74, 76), .0032) for y in np.arange(.016, .190, .0152)]; B.rechteck(.002, .002, .258, .198, None, rand=(120, 122, 122), b=.010); return B


def aufsetz(f, ppm=PPM):
    """Zeichen für das Anheben mit Aufgleisgerät."""
    B = Blatt(.150, .110, ppm); B.linie([(.010, .100), (.010, .060), (.060, .060), (.090, .030), (.140, .030)], f, .0055); B.linie([(.046, .100), (.046, .076)], f, .0055); B.flaeche([(.034, .080), (.058, .080), (.046, .064)], f); return B


def ablaufberg(f, ppm=PPM):
    """Kein Ablaufberg mit kleinerem Ausrundungshalbmesser (Gleisbogen mit Kreuz)."""
    B = Blatt(.230, .130, ppm); B.bogen(.105, .150, .110, 205, 335, f, .010); B.linie([(.180, .010), (.180, .060)], f, .008); B.linie([(.155, .035), (.205, .035)], f, .008); return B


def nicht_ablaufen(ppm=PPM):
    """Rot umrandetes Dreieck: Abstoßen und Ablaufenlassen verboten."""
    B = Blatt(.200, .180, ppm); B.flaeche([(.100, .004), (.196, .176), (.004, .176)], (206, 20, 18)); B.flaeche([(.100, .052), (.156, .152), (.044, .152)], WEISS); return B


def hochspannung(h=.150, ppm=PPM):
    """Warnschild vor der Oberleitung: schwarzer Blitz im gelben Dreieck."""
    w = h * 1.12; B = Blatt(w, h, ppm); B.flaeche([(w / 2, 0), (w, h), (0, h)], SCHWARZ); B.flaeche([(w / 2, h * .13), (w * .895, h * .940), (w * .105, h * .940)], (252, 205, 0)); k = h; B.flaeche([(w / 2 + q[0] * k, q[1] * k) for q in ((.055, .26), (-.095, .60), (.005, .575), (-.045, .80), (-.085, .775), (-.020, .915), (.075, .80), (.030, .800), (.105, .490), (.000, .520))], SCHWARZ); return B


def achse18(f, ppm=PPM): B = Blatt(.330, .062, ppm); w = B.text(.165, .050, "1,80 m", .042, f, DIN, anker="m"); [B.linie([(a, .029), (c, .029)], f, .005) for a, c in ((.006, .165 - w / 2 - .010), (.165 + w / 2 + .010, .324))]; [B.flaeche([(x, .029), (x + s * .022, .016), (x + s * .022, .042)], f) for x, s in ((.004, 1), (.326, -1))]; return B
def raddurch(f, ppm=PPM): B = Blatt(.300, .058, ppm); B.text(.150, .046, "max 920 mm", .036, f, DIN, anker="m"); return B
def signal_r(ppm=PPM): B = Blatt(.150, .150, ppm); B.kreis(.075, .075, .073, WEISS); B.text(.075, .107, "R", .066, SCHWARZ, DIN_FETT, anker="m"); return B
def oh(ppm=260): B = Blatt(.90, .56, ppm); B.kreis(.215, .280, .200, WEISS); [B.rechteck(x, .080, x + .110, .480, WEISS) for x in (.490, .760)]; B.rechteck(.590, .230, .770, .330, WEISS); return B          # Zeichen für Selbstentladewagen


def warntafel(o, u, ppm=520):
    """Orange Warntafel mit Gefahrnummer und Stoffnummer."""
    B = Blatt(.400, .300, ppm, (240, 110, 14)); B.rechteck(.003, .003, .397, .297, None, rand=SCHWARZ, b=.014); B.linie([(0, .150), (.400, .150)], SCHWARZ, .014); B.text(.200, .125, o, .100, SCHWARZ, DIN_FETT, anker="m"); B.text(.200, .272, u, .100, SCHWARZ, DIN_FETT, anker="m"); return B


def gefahrzettel(klasse="3", ppm=480):
    """Großzettel Klasse 3 (entzündbare Flüssigkeiten) oder Umweltzeichen."""
    g = .250 * math.sqrt(2); B = Blatt(g, g, ppm); c = g / 2; q = lambda r: [(c, c - r), (c + r, c), (c, c + r), (c - r, c)]; umw = klasse == "u"; B.flaeche(q(c), SCHWARZ if umw else WEISS); B.flaeche(q(c * .975), WEISS if umw else (222, 18, 24)); B.linie(q(c * .90) + q(c * .90)[:2], SCHWARZ if umw else WEISS, .006)
    if umw: B.linie([(c - .105, c + .050), (c + .110, c + .050)], SCHWARZ, .008); B.flaeche([(c - .020, c + .050), (c - .010, c + .050), (c - .014, c - .100), (c - .024, c - .100)], SCHWARZ); [B.linie([(c - .016, c - .030 - i * .025), (c - .016 + s * .040, c - .060 - i * .025)], SCHWARZ, .008) for i, s in ((0, 1), (1, -1), (1.6, 1))]; B.flaeche([(c + .010, c + .020), (c + .050, c - .004), (c + .090, c + .014), (c + .110, c - .006), (c + .110, c + .040), (c + .090, c + .026), (c + .050, c + .044)], SCHWARZ)
    else:
        F = [(0, -.118), (.020, -.080), (.046, -.056), (.052, -.016), (.036, .012), (-.036, .012), (-.054, -.014), (-.046, -.050), (-.026, -.040), (-.022, -.078)]; B.flaeche([(c + x, c + y) for x, y in F], SCHWARZ); B.flaeche([(c + x * .46, c + .006 + (y + .010) * .46) for x, y in F], (222, 18, 24)); B.rechteck(c - .070, c + .022, c + .070, c + .032, SCHWARZ); B.text(c, c + .118, "3", .052, SCHWARZ, DIN_FETT, anker="m")
    return B


# ======================================================================= Tafel eines Zuges
class Tafel:
    """Sammelt Blätter, legt sie in ein Bild und setzt sie als dünne Flächen 2,5 mm über die Oberfläche."""

    def __init__(self, name, groesse=2048): self.name, self.groesse, self.B, self.F = name, groesse, {}, None

    def neu(self, name, blatt):
        if name not in self.B: self.B[name] = blatt
        return name

    def fertig(self, rough=.36, coat=.35):
        T = BS.Atlas(self.groesse, 5)
        for n, b in sorted(self.B.items(), key=lambda q: -q[1].px[1]): T.add(n, b.fertig())
        _beschneiden(T); T.img = fuellen(T.img); self.F, self.bild = T.felder, T.img; self.M = {n: (b.w, b.h) for n, b in self.B.items()}; self.mat = bau.image_material(self.name, bau.image_from_pil(self.name, T.img), rough=rough, alpha_mode="BLEND", coat=coat); return self

    def flach(self, mb, name, o, u, v, n, w=None, h=None, off=OFF):
        """Ebenes Schild mit Mitte o; u nach rechts, v nach oben, n nach außen."""
        W, H = self.M[name]; H = h or (H * w / W if w else H); W = w or (W * h / self.M[name][1] if h else W); o, u, v, n = (np.asarray(q, float) for q in (o, u, v, n)); f = self.F[name]; o = o + n * off; P = np.array([o - u * W / 2 - v * H / 2, o + u * W / 2 - v * H / 2, o + u * W / 2 + v * H / 2, o - u * W / 2 + v * H / 2]); mb.add(P, [(0, 1, 2, 3)], self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[f[0], f[1]], [f[2], f[1]], [f[2], f[3]], [f[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def seite(self, mb, name, side, xv, z, y, w=None, h=None, n=None, anker="l"):
        """Auf die Seitenwand: xv = Lage aus Sicht des Betrachters (nach rechts positiv), linke Kante oder Mitte (anker 'm'); y = Betrag."""
        W, H = self.M[name]; W = w or (W * h / H if h else W); m = xv + (W / 2 if anker == "l" else 0); n = np.array([0, side * 1.0, 0]) if n is None else np.asarray(n, float); u = np.array([-side * 1.0, 0, 0]); self.flach(mb, name, (-side * m, side * y, z), u, np.cross(n, u), n, w, h)

    def welle(self, mb, name, profil, side, xv, z, w=None):
        """Auf eine Wand mit Sicken: profil = Liste (Lage aus Sicht des Betrachters, Betrag y); das Bild folgt den Knicken."""
        W, H = self.M[name]; H = H * w / W if w else H; W = w or W; P = np.asarray(profil, float); a, b = xv - W / 2, xv + W / 2; X = np.unique(np.concatenate([[a, b], P[(P[:, 0] > a) & (P[:, 0] < b), 0]])); Y = np.interp(X, P[:, 0], P[:, 1]); f = self.F[name]
        for i in range(len(X) - 1):
            d = np.array([X[i + 1] - X[i], Y[i + 1] - Y[i]]); nn = np.array([-d[1], d[0]]) / np.linalg.norm(d); n = np.array([-side * nn[0], side * nn[1], 0]); Q = np.array([[-side * X[k], side * Y[k], q] for k, q in ((i, z - H / 2), (i + 1, z - H / 2), (i + 1, z + H / 2), (i, z + H / 2))]) + n * OFF; u = [f[0] + (X[k] - a) / W * (f[2] - f[0]) for k in (i, i + 1)]; mb.add(Q, [(0, 1, 2, 3)], self.mat, normals=np.tile(n, (4, 1)), uvs=np.array([[u[0], f[1]], [u[1], f[1]], [u[1], f[3]], [u[0], f[3]]]), flip_to=np.tile(n, (4, 1)))

    def drehgestell(self, mb, art):
        """Achsstand und Raddurchmesser auf den Rahmenwangen."""
        for s in (1, -1):
            if art == "Y25": self.seite(mb, "achse18", s, 0, .5265, 1.011, .165, anker="m"); [self.seite(mb, "rad920", s, x, .764, 1.011, .205, anker="m") for x in (-.915, .915)]
            else: self.seite(mb, "achse18", s, 0, .640, .930, .300, anker="m"); self.seite(mb, "rad920", s, 0, .480, .930, .270, anker="m")


def typschilder(T, typ, kennung, f, halterzeilen, werk):
    """Alle für einen Wagentyp gleichen Anschriften; kennung trennt Farben und Halter."""
    D = DATEN[typ]; k = lambda n: f"{kennung}.{n}"; T.neu(k("raster"), raster(D["s"], f, D["sterne"])); T.neu(k("lueb"), lueb(D["lueb"], f)); T.neu(k("eigen"), eigen(D["eigen"], f)); T.neu(k("bogen"), bogen(D["bogen"], f)); T.neu(k("rampe"), rampe(D["rampe"], f)); T.neu(k("dz"), drehzapfen(D["dz"], f)); T.neu(k("bremse"), bremse(D["bremse"], f)); T.neu(k("gewicht"), gewicht((D["gew"], "24 t"), f)); T.neu(k("rev"), rev(werk, f)); T.neu(k("halter"), halter(halterzeilen, f)); T.neu(k("aufsetz"), aufsetz(f)); T.neu(k("berg"), ablaufberg(f))
    if D.get("lade"): T.neu(k("lade"), ladelaenge(D["lade"], f))
    if D.get("flaeche"): T.neu(k("flaeche"), flaeche(D["flaeche"], f))
    if D.get("raum"): T.neu(k("raum"), raum(D["raum"], f))
    return k


def gemeinsame(T):
    hell = (206, 208, 206); T.neu("achse18", achse18(hell)); T.neu("rad920", raddurch(hell)); T.neu("dg_heben", aufsetz(hell)); T.neu("tafel", tafel()); T.neu("zettel", zettelhalter()); T.neu("blitz", hochspannung()); T.neu("r", signal_r()); T.neu("ablauf", nicht_ablaufen())
