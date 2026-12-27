"""Fahrzeugdateien für OMSI 2: vier .bus, Türen und Plätze (passengercabin.cfg), Laufwege (paths.cfg), Hofdatei (.hof) und Lackierungen (.cti)."""
import numpy as np
import bau, omsi, form as F, sitze as Z, zusatz as W
from festwerte import MOTOREN
from ausstattung import IVU

A = np.asarray
z = omsi.zahl


def H(x, y, h): return A(bau.punkt((x, y, h))) + [0, 0, omsi.S0]                                             # Aufbaukoordinate → Modell


def xyz(*p): return [z(round(float(v), 4)) for v in H(*p)]


# ---------------------------------------------------------------- .bus
KAMERA = [('Fahrersitz', (-.432, .30, 1.47), 58, 5, -6, ''), ('Instrumente und Zielanzeige', (-.420, .42, 1.42), 40, 1, -22, ''), ('Mittelkonsole und Bildschirm', (-.02, .42, 1.273), 46, 2, -29, ''), *([('IVU Fahrscheindrucker', (-.13, .42, 1.37), 38, 45, -30, '[view_ticketselling]')] if IVU else []), ('Fahrplan', (-.30, .40, 1.42), 46, 22, -26, '[view_schedule]'),
          ('Linker Spiegel', (-.432, .28, 1.45), 26, -49, -11, ''), ('Rechter Spiegel', (-.432, .28, 1.45), 26, 53, -11, ''), ('Blick zur Schiebetür', (-.36, .22, 1.47), 62, 128, -14, ''), ('Dachbedieneinheit', (-.01, .33, 1.353), 42, 0, 47, ''), ('Fahrertür und Lichtschalter', (-.64, .46, 1.153), 46, -8, -22, '')]
MITFAHRER = [('Beifahrer außen', (.60, .26, 1.45), 60, -8, -6), ('Beifahrer Mitte', (.21, .26, 1.45), 60, 0, -6)] + [(f'Reihe {r + 1} {n}', (x, y + .17, 1.44), 62, s, -5) for r, R in enumerate((Z.REIHE1, Z.REIHE2)) for (x, y), n, s in zip(R, ('links', 'Mitte', 'rechts'), (12, 0, -12))]
# Spiegel: 0 links, 1 rechts, 2 Innenspiegel, 3 Rückfahrkamera (Nummer = Textur reflexionN.bmp)
SPIEGEL = [((-1.03, 1.02, 1.17), 38, 191, -5), ((1.03, 1.02, 1.17), 38, 169, -5), ((0, 1.02, 1.62), 42, 180, -4), (W.KAM['ort'], W.KAM['fov'], 180, W.KAM['neig'])]


def bus(motor):
    m = MOTOREN[motor]; q = []
    def b(k, *w): q.extend([k, *map(str, w), ''])
    q += [f'Mercedes-Benz Vito Tourer {motor} CDI extralang (W447, Modelljahr 2024)', 'Eigenes Modell für OMSI 2. Marken und Zeichen gehören ihren Inhabern.', '']
    b('[friendlyname]', 'Mercedes-Benz', f'Vito Tourer {motor} CDI 9G-TRONIC extralang', 'OVR Rennsteig-Linie')
    q += ['[description]', f'Mercedes-Benz Vito Tourer {motor} CDI (Baureihe 447, zweite Modellpflege 2024), extralang 5,37 m, 8 Fahrgastplätze.', f'Motor OM 654 mit {m["kw"]} kW ({round(m["kw"] * 1.35962)} PS) und {m["nm"]} Nm, Neungang-Automatik 9G-TRONIC, Hinterradantrieb, Höchstgeschwindigkeit {m["vmax"]} km/h.',
          'Elektrische Schiebetür rechts, elektrische Heckklappe, Rückfahrkamera, ' + ('Fahrscheindrucker nach dem Vorbild der IVU.ticket.box, ' if IVU else '') + 'kleine LED-Zielanzeige auf dem Armaturenbrett.', 'Bedienung siehe ANLEITUNG.txt im Fahrzeugordner.', '[end]', '']
    b('[registration_free]'); b('[mass]', z((m['masse'] + 75) / 1000)); b('[momentofintertia]', '4.9', '5.3', '1.15'); b('[boundingbox]', '1.92', '5.36', '1.78', *[z(v) for v in (0, H(0, -.072, 0)[1], .12 + .20 + .89)]); b('[schwerpunkt]', '0.70'); b('[rollwiderstand]', '260'); b('[rot_pnt_long]', z(F.YH)); b('[inv_min_turnradius]', '0.247')
    for i, (y, sp, fe, dm, an) in enumerate(((F.YV, F.SPV, 51, 4.6, 0), (F.YH, F.SPH, 47, 4.4, 1))): b('[newachse]'); b('[achse_long]', z(y)); b('[achse_maxwidth]', z(sp + .215)); b('[achse_minwidth]', z(sp - .215)); b('[achse_raddurchmesser]', z(2 * F.RAD)); b('[achse_feder]', fe); b('[achse_maxforce]', 22); b('[achse_daempfer]', dm); b('[achse_antrieb]', an); b('[achse_inertia_inv]', '0.02')
    for n, p, fov, pan, tilt, extra in KAMERA:
        q += [n]; b('[add_camera_driver]', *xyz(*p), '-0.06', fov, pan, tilt)
        if extra: b(extra)
    b('[set_camera_std]', 0)
    for n, p, fov, pan, tilt in MITFAHRER: q += [n]; b('[add_camera_pax]', *xyz(*p), '-0.06', fov, pan, tilt)
    b('[set_camera_outside_center]', 0, 0, '1.05')
    for (p, fov, pan, tilt) in SPIEGEL: b('[add_camera_reflexion]', *xyz(*p), 0, fov, pan, tilt)
    b('[model]', 'Model\\model.cfg'); b('[sound]', 'Sound\\sound.cfg'); b('[paths]', 'Model\\paths.cfg'); b('[passengercabin]', 'Model\\passengercabin.cfg')
    return q


def bus_skripte(motor, osc):
    q = ['[varnamelist]', '1', 'Script\\vito_varlist.txt', '', '[stringvarnamelist]', '1', 'Script\\vito_stringvarlist.txt', '', '[script]', str(len(osc))] + ['Script\\' + n for n in osc] + ['', '[constfile]', '2', f'Script\\motor_{motor}.txt', 'Script\\vito_constfile.txt', '']; return q


# ---------------------------------------------------------------- Laufwege und Plätze
# Punkt: Name → (x, y, Fußhöhe über dem Wagenboden; None = Straße), Raumhöhe
SCHEIN, GELD = W.schein_ort(), W.teller_ort()   # Schein am Drucker, Zahlteller
YT = -.42                                  # Mitte der Schiebetür
WEG = dict(tuer=((1.02, YT, -.40), None), stufe=((.80, YT, -.082), 1.25), innen=((.42, YT, 0), 1.28), kasse=((.02, -.12, 0), 1.28), luecke=((-.05, .10, 0), 1.28), bank=((.22, .50, .0), 1.25), vorntuer=((1.06, .52, -.40), None), vorn=((.80, .52, .0), 1.20),
           r1l=((-.36, -.10, 0), 1.28), r1m=((-.03, -.14, 0), 1.28), r1r=((.45, -.14, 0), 1.28), gang=((.215, -.62, 0), 1.28), gang2=((.215, -1.02, 0), 1.28), r2l=((-.478, -1.04, 0), 1.28), r2m=((0, -1.04, 0), 1.28), r2r=((.478, -1.04, 0), 1.28))
KANTE = [('tuer', 'stufe'), ('stufe', 'innen'), ('innen', 'r1r'), ('r1r', 'r1m'), ('r1m', 'r1l'), ('innen', 'gang'), ('gang', 'gang2'), ('gang2', 'r2r'), ('gang2', 'r2m'), ('r2m', 'r2l'), ('r1m', 'kasse'), ('kasse', 'luecke'), ('luecke', 'bank'), ('vorntuer', 'vorn'), ('vorn', 'bank'), ('innen', 'kasse')]


def wege():
    n = list(WEG); q = ['Laufwege im Vito: 0 Schiebetür, 6 Beifahrertür', '']
    for i, k in enumerate(n):
        (x, y, h), r = WEG[k]
        if r: q += ['[next_roomheight]', z(r), '']
        q += [f'{i} {k}', '[pathpnt]', *xyz(x, y, Z.ZB + h), '']
    for a, b in KANTE: q += ['[pathlink]', str(n.index(a)), str(n.index(b)), '']
    return q


def kabine():
    n = list(WEG); q = ['Türen, Kasse und Plätze des Vito Tourer (8 Fahrgäste)', '', 'Schiebetür rechts', '[entry]', str(n.index('tuer')), *([] if IVU else ['{noticketsale}']), '', 'Beifahrertür (nur wer nichts kaufen muss)', '[entry]', str(n.index('vorntuer')), '{noticketsale}', '{withbutton}', '', '[exit]', str(n.index('tuer')), '', '[exit]', str(n.index('vorntuer')), '{withbutton}', '']
    if IVU: q += ['Fahrscheinverkauf: Fahrgast steht zwischen den Vordersitzen, Schein am Drucker, Geld auf dem Zahlteller', '[ticket_sale]', str(n.index('kasse')), *xyz(*SCHEIN), '', '[ticket_sale_money_point]', *xyz(*GELD), '0.03', '0.03', '', '[ticket_sale_change_point]', *xyz(*GELD), '0.02', '0.02', '']
    def platz(t, x, y, h, dreh=0): q.extend([t, '[passpos]', *xyz(x, y, h), '0.44', str(dreh), ''])
    platz('Beifahrer Mitte', .215, .39, Z.ZB + .43); platz('Beifahrer außen', .60, .39, Z.ZB + .43)
    for r, R in enumerate((Z.REIHE1, Z.REIHE2)):
        for (x, y), s in zip(R, ('links', 'Mitte', 'rechts')): platz(f'Reihe {r + 1} {s}', x, y + .12, Z.ZB + .42)
    q += ['Fahrer', '[drivpos]', *xyz(Z.FAHRER[0], Z.FAHRER[1] + .13, Z.ZB + .46), '0.40', '0', '', '[illumination_interior]', '0', '1', '2', '3', '']; return q


# ---------------------------------------------------------------- Hofdatei mit eigenen Beispiellinien
HALTE = [('Probstzella Bf', 'Probstzella, Bahnhof'), ('Probstzella Markt', 'Probstzella, Markt'), ('Marktgölitz Kirche', 'Marktgölitz, Kirche'), ('Gabe Gottes', 'Gabe Gottes'), ('Unterloquitz Schule', 'Unterloquitz, Schule'), ('Schaderthal Ort', 'Schaderthal, Ort'), ('Lichtentanne Dorf', 'Lichtentanne, Dorfplatz'), ('Lehesten Markt', 'Lehesten, Markt'), ('Schmiedebach', 'Schmiedebach, Abzweig'), ('Ludwigsstadt Bf', 'Ludwigsstadt, Bahnhof')]
ZIELE = [(100, 'Lichtentanne'), (101, 'Probstzella'), (102, 'Lehesten'), (103, 'Ludwigsstadt'), (104, 'Unterloquitz'), (900, 'Rennsteig-Linie'), (901, 'Schülerverkehr'), (902, 'Rufbus')]
LINIEN = [(73501, '735', 100, [0, 1, 2, 3, 4, 5, 6]), (73502, '735', 101, [6, 5, 4, 3, 2, 1, 0]), (73201, '732', 102, [0, 1, 6, 8, 7]), (73202, '732', 101, [7, 8, 6, 1, 0]), (74001, '740', 103, [0, 7, 9]), (74002, '740', 101, [9, 7, 0])]


def hof():
    q = ['Kleine Hofdatei mit Beispiellinien (zum Testen auf jeder Karte). Für eine Karte die passende .hof des Kartenautors in diesen Ordner kopieren.', '', '[name]', 'OVR Rennsteig (Beispiel)', '', '[servicetrip]', 'Betriebsfahrt', '', '[global_strings]', '1', 'Vito_OVR', '', '[stringcount_terminus]', '3', '', '[stringcount_busstop]', '4', '']
    q += ['[addterminus]', '0', 'Betriebsfahrt', 'Betriebsfahrt', 'Betriebsfahrt', 'Betriebsfahrt', '']
    for c, n in ZIELE: q += ['[addterminus]', str(c), n, n, n, n, '']
    for n, l in HALTE: q += ['[addbusstop]', n, l, l, l, '', '']
    for c, l, ziel, h in LINIEN: q += ['[infosystem_trip]', str(c), dict(ZIELE)[ziel], dict(ZIELE)[ziel], l, '', '[infosystem_busstop_list]', str(len(h))] + [HALTE[i][0] for i in h] + ['']
    return q


# ---------------------------------------------------------------- Lackierungen
LACKE = [('OVR Rennsteig-Linie', 'vito_lack.dds', 'ovr_neu'), ('OVR modern', 'ovr_modern.dds', 'ovr_modern'), ('OVR ältere Lackierung', 'ovr_alt.dds', 'ovr_alt'), ('Arktikweiß', 'weiss.dds', 'uni:236,238,236,40'), ('Obsidianschwarz', 'schwarz.dds', 'uni:14,15,17,60'), ('Hightechsilber', 'silber.dds', 'uni:168,172,175,60'), ('Selenitgrau', 'grau.dds', 'uni:84,88,92,60'), ('Jupiterrot', 'rot.dds', 'uni:150,16,22,48'), ('Stahlblau', 'blau.dds', 'uni:38,66,104,52')]


def cti(name, datei): return ['[item]', name, 'Lack', datei, '']
