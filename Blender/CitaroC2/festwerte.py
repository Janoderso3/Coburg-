"""Zahlen des Citaro C2 für die Skripte: Festwerte und Kennlinien. Herstellerangaben: 220 kW, 1200 Nm bei 1200 bis 1600/min, Reifen 275/70 R 22,5, Tank 260 l.
Übersetzungen des Voith-Getriebes, Hinterachse, Kennlinien und Leergewicht sind übliche Werte dieser Bauart und geschätzt."""
import math

ACHSE_I, RAD = 5.77, .465                   # Hinterachse, Rollhalbmesser
GANG = {-1: -2.10, 0: 0, 1: 1.65, 2: 1.36, 3: 1.00, 4: .73}
MASSE, MASSE_FAHRER = 11300, 75
VOLL = [(0, 150), (600, 560), (800, 760), (1000, 1010), (1200, 1200), (1600, 1200), (1800, 1120), (2000, 1040), (2200, 955), (2350, 700), (2500, 0)]
LINIEN = [140101, 140102, 140201, 140202, 140301, 140302, 140501, 140502, 140601, 140602, 141001, 141002]      # Linie mal 100 plus Route, siehe busdatei.hof()

FEST = dict(motor_nr=0, masse=MASSE, achse_i=ACHSE_I, rad=RAD, rad_kmh=RAD * 2 * math.pi / 60 * 3.6, motor_j=1.35, wandler_k=.00057, kupplung_d=9.0, m_rad_max=15000, v_max=82, cw_flaeche=4.9,
            brems_max=7.5, retarder_m=8600, federweg=.12, lenk_i=20.5, km_anfang=412638, hof_ziel=0, hof_halt=0, hof_ansage=3, linien_zahl=len(LINIEN), ziel_punkte=204, seite_punkte=140)
KURVEN = dict(
    motor_voll=VOLL, motor_schub=[(0, 0), (60, -95), (620, -85), (1200, -120), (1800, -170), (2400, -240), (3000, -420)], lader_n=[(600, .05), (800, .30), (1000, .62), (1200, .90), (1400, 1), (3000, 1)],
    gang_i=sorted(GANG.items()), gas_kennlinie=[(0, 0), (.04, .02), (.15, .15), (.3, .31), (.5, .53), (.7, .75), (.9, .95), (1, 1)],
    schalt_eins=[(0, 14.5), (.3, 16.5), (.6, 20), (1, 25)], schalt_hoch=[(0, 1150), (.3, 1250), (.6, 1500), (.85, 1800), (1, 2050)], schalt_runter=[(0, 780), (.3, 850), (.6, 1000), (.9, 1250), (1, 1400)],
    wandler_my=[(-1, 2.6), (0, 2.6), (.3, 2.0), (.6, 1.42), (.86, 1.0), (4, 1.0)], wandler_lambda=[(-1, 1.06), (0, 1.0), (.4, .98), (.65, .86), (.86, .58), (.95, .30), (1, 0), (1.06, -.30), (1.3, -.75), (3, -1.2)],
    brems_kennlinie=[(0, 0), (.04, .01), (.15, .10), (.35, .30), (.6, .55), (.85, .85), (1, 1.05)], ki_gang=[(0, 1), (16, 1), (20, 2), (34, 2), (38, 3), (50, 3), (56, 4)], linien=list(enumerate(LINIEN)))


def z(v): return f'{float(v):.9g}'


def text():
    """Inhalt der Festwertdatei"""
    q = ['Mercedes-Benz Citaro C2: OM 936 mit 220 kW und 1200 Nm, Voith-Viergangautomatik', '']
    for k, v in FEST.items(): q += ['[const]', k, z(v), '']
    for k, p in KURVEN.items():
        q += ['[newcurve]', k, '']
        for x, y in p: q += ['[pnt]', z(x), z(y), '']
    return '\n'.join(q)
