"""Dateien, die der Betrachter für die lebenden Anzeigen braucht: python vorlagen.py
  viewer/modelle/leuchten.png     Mittelfeld der Instrumente, links alle Leuchten aus, rechts alle an
  viewer/modelle/anzeigen.json    Lage der Felder im Bild, Reihenfolge der Tasten, Haltestellen je Fahrziel
  viewer/lib/inter-*.woff         Schrift der Anzeigen (Auswahl der Zeichen)"""
import json, os, re
import haut                                                     # setzt den Pfad zu den Werkzeugen des Vito
import tafeln as TA, schilder as SC
from fontTools import subset

HIER = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HIER, 'viewer')
# Haltestellen je Linie und Ziel, auf die wichtigsten gekürzt (Liniennetz der SÜC, Stand 2024)
HALTE = {
    ('1402', 'Wüstenahorn'): 'Lauterer Straße|Neustadter Straße|Kasernenstraße|Steinweg|Landestheater|Mohrenstraße|Mohrenbrücke|Coburg ZOB|Ernstplatz|Schillerplatz|Marschberg|Am Teich|Wüstenahorn',
    ('1401', 'Klinikum'): 'Neuses|Rodacher Straße|Spittelleite|Bahnhof Nord|Kanonenweg|Coburg ZOB|Mohrenbrücke|Theaterplatz|Steinweg|Ernstplatz|Albertsplatz|Landgericht|Kongresshaus|Klinikum',
    ('1401', 'Neuses'): 'Klinikum|Marienberg|Kongresshaus|Landgericht|Albertsplatz|Ernstplatz|Theaterplatz|Hauptpost|Coburg ZOB|Kanonenweg|Bahnhof Nord|Rodacher Straße|Neuses',
    ('1402', 'Lauterer Höhe'): 'Wüstenahorn|Am Teich|Marschberg|Schillerplatz|Ernstplatz|Coburg ZOB|Mohrenbrücke|Theaterplatz|Steinweg|Kasernenstraße|Neustadter Straße|Lauterer Straße|Lauterer Höhe',
    ('1403', 'Scheuerfeld'): 'Cortendorf Mitte|Badweg|Aquaria|Rittersteich|Steinweg|Mohrenstraße|Coburg ZOB|Ernstplatz|Schillerplatz|Hofbräuhaus|Baumschulenweg|Hutstraße|Scheuerfeld',
    ('1403', 'Dörfles-Esbach'): 'Hutstraße|Baumschulenweg|Hofbräuhaus|Schillerplatz|Ernstplatz|Coburg ZOB|Mohrenbrücke|Theaterplatz|Rittersteich|Aquaria|Badweg|Cortendorf Mitte|Dörfles-Esbach',
    ('1405', 'Brandensteinsebene'): 'Coburg ZOB|Mohrenbrücke|Mohrenstraße|Theaterplatz|Ehrenburg|Friedhof|Obere Leopoldstraße|Pilgramsroth|Löbelstein|Brandensteinsebene',
    ('1406', 'Klinikum'): 'Heimatring|Sonneberger Straße|Pommernstraße|Plattenäcker|Coburg ZOB|Ernstplatz|Albertsplatz|Landgericht|Kongresshaus|Klinikum',
    ('1406', 'Heimatring'): 'Klinikum|Kongresshaus|Landgericht|Albertsplatz|Ernstplatz|Coburg ZOB|Plattenäcker|Pommernstraße|Sonneberger Straße|Heimatring',
    ('1408', 'Veste Coburg'): 'Landestheater|St. Augustin|Naturkundemuseum|Festungsstraße|Blaue Kehre|Veste Coburg',
    ('1406', 'Hirschfeld-Ring'): 'Coburg ZOB|Ernstplatz|Hirschfeld-Ring',
    ('1410', 'Theaterplatz'): 'Lauterer Höhe|Streifweg|Am Schießstand|Bahnhof Nord|Kanonenweg|Kalenderweg|Brückenstraße|Kanalstraße|Mohrenbrücke|Mohrenstraße|Theaterplatz',
    ('1410', 'Lauterer Höhe'): 'Theaterplatz|Mohrenstraße|Mohrenbrücke|Kanalstraße|Kalenderweg|Kanonenweg|Am Schießstand|Streifweg|Lauterer Höhe',
}


def felder():
    K = TA.KA; M = TA.MITTE; D = TA.DISPLAY; L = {}
    for i, z in enumerate(TA.LEUCHTEN):
        for j, n in enumerate(z):
            if n: x, y, q = (TA.LX[j] - M[0]) * K, (M[3] - TA.LY[i]) * K, TA.LG * K * .56; L[n] = [round(x - q), round(y - q), round(x + q), round(y + q)]
    for n in ('blink_l', 'blink_r', 'licht', 'abgas'): L[n] = list(TA.FL[n])
    return dict(leuchten=L, display=[round(v) for v in ((D[0] - M[0]) * K, (M[3] - D[3]) * K, (D[2] - M[0]) * K, (M[3] - D[1]) * K)], lcd=dict(uhr=TA.FL['lcd_n'], km=TA.FL['lcd_v'], tacho=TA.FL['tacho'], heizung=TA.FL['heizung']), tasten=TA.TASTEN, gang=dict(TA.GANGWINKEL), halte=[HALTE.get((l, z), f'Betriebshof|{z}').split('|') for l, z in SC.ZIELE])


if __name__ == '__main__':
    os.makedirs(os.path.join(V, 'modelle'), exist_ok=True); z = os.path.join(V, 'modelle', 'leuchten.png'); TA.vorlage().quantize(160, dither=0).save(z, optimize=True); print(z, os.path.getsize(z))
    z = os.path.join(V, 'modelle', 'anzeigen.json'); json.dump(felder(), open(z, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(z, os.path.getsize(z))
    for a in ('Medium', 'SemiBold', 'Bold'):
        o = subset.Options(); o.flavor = 'woff'; o.layout_features = ['kern', 'tnum']; o.hinting = False; o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]; q = TA.VS.INTER % a; f = subset.load_font(q, o); s = subset.Subsetter(o); s.populate(text=''.join(map(chr, range(32, 127))) + 'äöüÄÖÜß€±°–’„“…·→←'); s.subset(f); z = os.path.join(V, 'lib', f'inter-{a.lower()}.woff'); subset.save_font(f, z, o); print(z, os.path.getsize(z))
