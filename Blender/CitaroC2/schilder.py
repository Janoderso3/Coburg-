"""Bilder: orangefarbene Zielanzeigen aus Leuchtpunkten, Kennzeichen. Eigene Zeichnungen."""
import importlib.util, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import haut                                                          # setzt den Pfad zu den gemeinsamen Modulen
import schriften as VS

_s = importlib.util.spec_from_file_location('schilder_a21', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'MANA21', 'schilder.py')); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m); kennzeichen = _m.kennzeichen
AN, AUS = np.array([255, 128, 12.]), np.array([30, 21, 13.]); VORN, SEITE, NUMMER = (208, 26), (144, 19), (40, 26)      # Leuchtpunkte je Anzeige (Spalten, Zeilen)


def punkttext(t, kopf, zeilen, oben, breit=.80, art='700-Bold', luecke=2):
    """Text auf Leuchtpunkte rastern: kopf = Versalhöhe in Punkten, oben = erste Zeile der Großbuchstaben. Ergebnis (Zeilen, Spalten) 0/1."""
    f = ImageFont.truetype(VS.DIN % art, 400); k = f.getbbox('H'); s = kopf / (k[3] - k[1]); sp = []
    for c in t:
        if c == ' ': sp.append(np.zeros((zeilen, max(3, round(kopf * .36))), bool)); continue
        b = f.getbbox(c); w = b[2] - b[0]; im = Image.new('L', (w, 1000)); ImageDraw.Draw(im).text((-b[0], 300), c, fill=255, font=f); B = max(2, int(round(w * s * breit))); y0 = 300 + k[1] - oben / s; a = np.asarray(im.crop((0, int(round(y0)), w, int(round(y0 + zeilen / s)))).resize((B * 4, zeilen * 4), Image.BOX), float).reshape(zeilen, 4, B, 4).mean((1, 3)) / 255; sp += [a > .47, np.zeros((zeilen, luecke), bool)]
    return np.concatenate(sp[:-1], 1) if sp else np.zeros((zeilen, 1), bool)


def passend(t, platz, kopf, zeilen, oben):
    for b, l in ((.92, 2), (.84, 2), (.76, 2), (.68, 2), (.60, 1), (.52, 1)):
        q = punkttext(t, kopf, zeilen, oben, b, luecke=l)
        if q.shape[1] <= platz: return q
    return q


def feld(linie, ziel, b, h, kopf):
    """Liniennummer links, Ziel daneben."""
    f = np.zeros((h, b), bool); o = (h - kopf) // 2; x = 0
    if linie: a = punkttext(linie, kopf, h, o, .84); a = a[:, :b]; f[:, :a.shape[1]] = a; x = a.shape[1] + max(5, b // 20)
    t = passend(ziel, b - x, kopf, h, o)[:, :b - x] if ziel else np.zeros((h, 1), bool); f[:, x:x + t.shape[1]] = t; return f


def matrix(f, p=6):
    """Punktfeld → Bild mit runden Leuchtpunkten."""
    n, m = f.shape; y, x = np.mgrid[0:p, 0:p]; k = np.clip(1.25 - np.hypot(x - (p - 1) / 2, y - (p - 1) / 2) / (p * .42), 0, 1) ** .8; q = np.where(f[..., None], AN, AUS); return Image.fromarray((np.repeat(np.repeat(q, p, 0), p, 1) * np.tile(k, (n, m))[..., None]).astype(np.uint8))


def nummer(t, b, h, kopf): a = punkttext(t, kopf, h, (h - kopf) // 2, .84)[:, :b]; f = np.zeros((h, b), bool); x = (b - a.shape[1]) // 2; f[:, x:x + a.shape[1]] = a; return f
def bilder(linie='2', ziel='Lauterer Höhe', kennz=('CO', 'W 146')): return dict(c2_zielv=matrix(feld(linie, ziel, *VORN, 18)), c2_ziels=matrix(feld(linie, ziel, *SEITE, 14), 5), c2_zieln=matrix(nummer(linie, *NUMMER, 20)), c2_kennz=kennzeichen(kennz))
