"""Fahrzeugdateien des Citaro C2: .bus mit Kameras und Spiegeln, Laufwege (paths.cfg), Türen, Plätze und Stehplätze (passengercabin.cfg), Hofdatei mit Coburger Linien, Lackierungen (.cti)."""
import numpy as np
import haut
import omsi, bau, innen as I
from anbau import AUGE
from festwerte import MASSE, MASSE_FAHRER, LINIEN

A = np.asarray
z = omsi.zahl
VORN, HINTEN, SPUR_V, SPUR_H, RAD = 3.2625, -2.6375, 2.101, 1.834, .468         # Achsen ab Wagenmitte, Spurweiten, Halbmesser


def xyz(x, y, h): return [z(round(float(v), 4)) for v in (x, y, h + omsi.S0)]


# ---------------------------------------------------------------- .bus
AX, AY, AZ = (float(v) for v in AUGE)
KAMERA = [('Fahrersitz', (AX, AY, AZ), 60, 3, -9, ''), ('Instrumente', (AX - .01, AY + .24, AZ - .10), 40, 0, -34, ''), ('Türtaster, Gang und Drucker', (-.52, AY + .16, AZ - .02), 48, 20, -41, ''), ('Bordrechner', (-.92, AY + .28, AZ - .06), 34, -19, -18, '[view_schedule]'),
          ('Linker Spiegel', (AX, AY, AZ), 24, -42, 12, ''), ('Rechter Spiegel', (AX, AY, AZ), 24, 57, 11, ''), ('Blick zur Tür 1', (AX + .08, AY - .02, AZ + .04), 66, 88, -18, ''), ('Türmonitor und Innenspiegel', (AX + .04, AY + .02, AZ), 46, 38, 30, ''), ('Schalter an der Seitenkonsole', (-.86, AY + .06, AZ - .14), 44, -42, -52, ''), ('Blick in den Wagen', (-.02, 4.30, 1.98), 76, 180, -11, '')]
MITFAHRER = [('Erste Reihe rechts', (.54, 2.10, 1.60), 64, -6, -4), ('Zweite Reihe links', (-.54, 1.02, 1.60), 64, 8, -4), ('Gang, stehend', (.02, .35, 1.92), 68, 0, -6), ('Hinten rechts', (.54, -3.02, 1.90), 64, -8, -6), ('Rückbank Mitte', (.375, -5.28, 1.90), 64, 0, -6)]


def bus():
    q = []
    def b(k, *w): q.extend([k, *map(str, w), ''])
    q += ['Mercedes-Benz Citaro C2 (O 530), Solobus mit zwei Türen', 'Eigenes Modell. Marken und Zeichen gehören ihren Inhabern.', '']; b('[friendlyname]', 'Mercedes-Benz', 'Citaro C2, 2 Türen, Euro 6', 'SÜC Coburg')
    q += ['[description]', 'Mercedes-Benz Citaro C2 (ab 2011), 12,135 m, 31 Sitzplätze, zwei breite Doppeltüren, LED-Scheinwerfer.', 'Motor OM 936 mit 220 kW (299 PS) und 1200 Nm, Voith-Viergangautomatik DIWA.6 mit Retarder, Höchstgeschwindigkeit 82 km/h.', 'Absenken, Klapprampe, Fahrscheindrucker, Bordrechner, Bildschirme mit dem nächsten Halt, bernsteinfarbene Zielanzeigen.', '[end]', '']
    m = (MASSE + MASSE_FAHRER) / 1000; L = VORN - HINTEN; b('[registration_free]'); b('[mass]', z(m)); b('[momentofintertia]', '138', '145', '15'); b('[boundingbox]', '2.55', '12.13', '2.80', 0, 0, '1.69'); b('[schwerpunkt]', '1.05'); b('[rollwiderstand]', '950'); b('[rot_pnt_long]', z(HINTEN)); b('[inv_min_turnradius]', '0.161')
    # Federn so weich, dass der leere Wagen um S0 einsinkt; die Luftfederung hält ihn beladen gleich hoch (Skript tueren.osc)
    for y, sp, halb, last, dm, an in ((VORN, SPUR_V, .14, -HINTEN / L, 14, 0), (HINTEN, SPUR_H, .31, VORN / L, 17, 1)): b('[newachse]'); b('[achse_long]', z(y)); b('[achse_maxwidth]', z(sp + 2 * halb)); b('[achse_minwidth]', z(sp - 2 * halb)); b('[achse_raddurchmesser]', z(2 * RAD)); b('[achse_feder]', z(round(m * 9.81 * last / 2 / omsi.S0, 2))); b('[achse_maxforce]', 120); b('[achse_daempfer]', dm); b('[achse_antrieb]', an); b('[achse_inertia_inv]', '0.005')
    for n, p, fov, pan, tilt, extra in KAMERA:
        q += [n]; b('[add_camera_driver]', *xyz(*p), '-0.06', fov, pan, tilt)
        if extra: b(extra)
    b('[set_camera_std]', 0)
    for n, p, fov, pan, tilt in MITFAHRER: q += [n]; b('[add_camera_pax]', *xyz(*p), '-0.06', fov, pan, tilt)
    b('[set_camera_outside_center]', 0, 0, '1.55')
    for p, fov, pan, tilt in bau.spiegelkameras(): b('[add_camera_reflexion]', *xyz(*p), 0, z(round(float(fov), 2)), z(round(float(pan), 2)), z(round(float(tilt), 2)))
    b('[model]', 'Model\\model.cfg'); b('[sound]', 'Sound\\sound.cfg'); b('[paths]', 'Model\\paths.cfg'); b('[passengercabin]', 'Model\\passengercabin.cfg')
    return q


def bus_skripte(osc): return ['[varnamelist]', '1', 'Script\\c2_varlist.txt', '', '[stringvarnamelist]', '1', 'Script\\c2_stringvarlist.txt', '', '[script]', str(len(osc))] + ['Script\\' + n for n in osc] + ['', '[constfile]', '1', 'Script\\c2_constfile.txt', '']


# ---------------------------------------------------------------- Laufwege, Plätze
# Punkt: x, y; außen auf der Straße, sonst auf dem Boden des Wagens
WEG = dict(tuer1=(1.72, 4.87), stufe1=(1.02, 4.87), kasse=(.50, 4.96), vorn=(.16, 4.02), gang1=(.0, 3.20), gang2=(.0, 2.35), gang3=(.0, 1.56), gang4=(.0, .78), mitte=(-.02, -.30), platz=(-.62, -.72), tuer2i=(.42, -1.02), stufe2=(1.00, -1.02), tuer2=(1.72, -1.02), gang5=(.0, -1.72), gang6=(.0, -2.42), gang7=(.0, -3.14), gang8=(.0, -3.86), gang9=(.0, -4.58), bank=(.06, -5.02))
KANTE = [('tuer1', 'stufe1'), ('stufe1', 'kasse'), ('kasse', 'vorn'), ('vorn', 'gang1'), ('gang1', 'gang2'), ('gang2', 'gang3'), ('gang3', 'gang4'), ('gang4', 'mitte'), ('mitte', 'platz'), ('mitte', 'tuer2i'), ('platz', 'tuer2i'), ('tuer2i', 'stufe2'), ('stufe2', 'tuer2'), ('mitte', 'gang5'), ('tuer2i', 'gang5'), ('gang5', 'gang6'), ('gang6', 'gang7'), ('gang7', 'gang8'), ('gang8', 'gang9'), ('gang9', 'bank')]


def boden(x, y): return 0. if x > 1.3 else float(I.bodenhoehe(x, y))


def wege():
    n = list(WEG); q = ['Laufwege im Citaro C2: tuer1 und tuer2 liegen auf der Straße', '']
    for i, (k, (x, y)) in enumerate(WEG.items()):
        if x < 1.3: q += ['[next_roomheight]', '1.95', '']
        q += [f'{i} {k}', '[pathpnt]', *xyz(x, y, boden(x, y)), '']
    for a, b in KANTE: q += ['[pathlink]', str(n.index(a)), str(n.index(b)), '']
    return q


def kabine():
    """Sitzhöhe .44; 0 heißt Stehplatz (Höhe = Boden)"""
    n = list(WEG); t1, t2 = str(n.index('tuer1')), str(n.index('tuer2')); q = ['Türen, Sitz- und Stehplätze des Citaro C2', '', 'vorn einsteigen', '[entry]', t1, '{noticketsale}', '', 'Mitte: nur mit Kinderwagen oder Fahrschein', '[entry]', t2, '{noticketsale}', '{withbutton}', '', '[exit]', t2, '{withbutton}', '', '[exit]', t1, '']
    for i, (x, y, h, d) in enumerate(I.plaetze()): q += [f'Sitz {i + 1}', '[passpos]', *xyz(x, y + (.0 if d else .02), h), '0.44', z(d), '']
    for i, (x, y) in enumerate(I.STEHPLAETZE): q += [f'Stehplatz {i + 1}', '[passpos]', *xyz(x, y, boden(x, y)), '0', str((0, 90, 180, 270)[i * 7 % 4]), '']
    q += ['Fahrer', '[drivpos]', *xyz(AX, AY - .10, 1.115), '0.46', '0', '', '[illumination_interior]', '0', '1', '2', '3', '']; return q


# ---------------------------------------------------------------- Hofdatei: Coburger Linien (Halte in Auswahl)
ZIELE = [(1, 'Klinikum'), (2, 'Neuses'), (3, 'Wüstenahorn'), (4, 'Lauterer Höhe'), (5, 'Scheuerfeld'), (6, 'Dörfles-Esbach'), (7, 'Brandensteinsebene'), (8, 'Coburg ZOB'), (9, 'Heimatring'), (10, 'Theaterplatz'), (11, 'Betriebshof'), (12, 'Fahrschule'), (13, 'Sonderfahrt'), (14, 'Bitte nicht einsteigen')]
STADT, RING = ['Bahnhof ZOB', 'Audi BKK', 'Ernstplatz'], ['Mohrenbrücke', 'Mohrenstraße', 'Theaterplatz', 'Steinweg']
HIN = {'1401': (['Neuses', 'Rodacher Straße', 'Spittelleite', 'Bahnhof Nord', 'Bahnhof ZOB', *RING, 'Hauptpost', 'Ernstplatz', 'Albertsplatz', 'Landgericht', 'Kongresshaus', 'Marienhaus', 'Klinikum'], 1, 2), '1402': (['Lauterer Straße', 'Neustadter Straße', 'Heiligkreuzkirche', 'Steinweg', 'Landestheater', 'Mohrenbrücke', *STADT, 'Schillerplatz', 'Marschberg', 'Am Teich', 'Wüstenahorn'], 3, 4),
       '1403': (['Scheidmantel', 'Cortendorf Mitte', 'Aquaria', 'EsCo-Park', 'Rittersteich', 'Steinweg', 'Mohrenbrücke', *STADT, 'Schillerplatz', 'Hofbräuhaus', 'Sandstraße', 'Hutstraße', 'Am Lauersgraben'], 5, 6), '1405': (['Bahnhof ZOB', 'Mohrenbrücke', 'Mohrenstraße', 'Theaterplatz', 'Ehrenburg', 'Friedhof', 'Obere Leopoldstraße', 'Pilgramsroth', 'Löbelstein', 'Brandensteinsebene'], 7, 8),
       '1406': (['Heimatring', 'Sonneberger Straße', 'Pommernstraße', 'Plattenäcker', *STADT, 'Albertsplatz', 'Landgericht', 'Kongresshaus', 'Klinikum'], 1, 9), '1410': (['Streifweg', 'Am Schießstand', 'Bahnhof Nord', 'Kanonenweg', 'Kalenderweg', 'Brückenstraße', 'Mohrenbrücke', 'Mohrenstraße', 'Theaterplatz'], 10, 4)}


def hof():
    Z = dict(ZIELE); namen = sorted({h for L, _, _ in HIN.values() for h in L}); q = ['Hofdatei Coburg: Linien der Stadt mit einer Auswahl der Halte', '', '[name]', 'Coburg', '', '[servicetrip]', 'Betriebsfahrt', '', '[global_strings]', '1', 'Coburg', '', '[stringcount_terminus]', '3', '', '[stringcount_busstop]', '4', '', '[addterminus]', '0', *['Betriebsfahrt'] * 4, '']
    for c, n in ZIELE: q += ['[addterminus]', str(c), n, n, n, n, '']
    for n in namen: q += ['[addbusstop]', n, n, n, n, '', '']
    for c in LINIEN: L, a, b = HIN[str(c // 100)]; r = c % 100 == 2; ziel = Z[b if r else a]; q += ['[infosystem_trip]', str(c), ziel, ziel, str(c // 100), '', '[infosystem_busstop_list]', str(len(L)), *(L[::-1] if r else L), '']
    return q
