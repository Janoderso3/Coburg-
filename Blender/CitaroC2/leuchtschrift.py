"""Bitmap-Schriften des Citaro C2 für OMSI 2 (.oft und Maskenbild): glatte Schrift für die Bildschirme, Leuchtpunktschrift für die Zielanzeigen.
Ein Bildpunkt der Leuchtpunktschrift ist ein Leuchtpunkt; die Zeichen kommen aus demselben Raster wie die Anzeigen der Bilder (schilder.punkttext)."""
import os
import numpy as np
from PIL import Image
import haut                                                     # setzt den Pfad zu den gemeinsamen Modulen
import schriften as VS, schilder as SI
import bau

WENIG = ''.join(c for c in VS.ZEICHEN if ord(c) < 127 or c in 'ÄÖÜäöüßéèàç„“–€·')
# Name → (Versalhöhe, Breite, Abstand) in Leuchtpunkten; schmale Fassungen für lange Ziele
PUNKTE = {'C2_LED_18': (18, .84, 2), 'C2_LED_18s': (18, .60, 1), 'C2_LED_14': (14, .84, 2), 'C2_LED_14s': (14, .60, 1), 'C2_LED_20': (20, .84, 2)}


def zeichen(c, kopf, z, breit):
    """Ein Zeichen als Punktfeld; bei Ä, Ö und Ü rückt der Buchstabe etwas zusammen, damit die Punkte Platz haben"""
    o = (z - kopf) // 2
    if c == ' ': return np.zeros((z, max(3, round(kopf * .36))), bool)
    if c not in 'ÄÖÜ': return SI.punkttext(c, kopf, z, o, breit)
    a = SI.punkttext({'Ä': 'A', 'Ö': 'O', 'Ü': 'U'}[c], kopf - 3, z, o + 3, breit * 1.08); b = a.shape[1]; d = 3 if b > 9 else 2; a[:o + 2] = False; a[o + 2] = False
    for x in (round(b * .28 - d / 2), b - d - round(b * .28 - d / 2)): a[o:o + 2, x:x + d] = True
    return a


def led(ordner, name):
    """Leuchtpunktschrift in der Zeilenzahl ihrer Anzeige"""
    kopf, breit, luecke = PUNKTE[name]; z = bau.LED[name]; L = []
    for c in VS.ZEICHEN:
        L.append((c, Image.fromarray(zeichen(c, kopf, z, breit).astype(np.uint8) * 255, 'L')))
    m, felder = VS._setze(L, z, 512); VS._oft(ordner, name, None, m, z, luecke, felder); return {c: g.width for c, g in L}


def alle(ordner):
    """Alle Schriften schreiben; liefert Name → Zeichenbreiten."""
    os.makedirs(ordner, exist_ok=True); B = {n: led(ordner, n) for n in PUNKTE}
    for (n, (em, h)), art, zeichen in zip(bau.SCHRIFT.items(), ('SemiBold', 'Bold', 'SemiBold'), (VS.ZEICHEN, WENIG, ' DNRP1234-')): B[n] = VS.umriss_schrift(ordner, n, VS.INTER % art, em, h, zeichen)
    return B


if __name__ == '__main__':
    import sys
    print({k: (len(v), v.get('H'), v.get('a')) for k, v in alle(sys.argv[1]).items()})
