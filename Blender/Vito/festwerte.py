"""Zahlen des Fahrzeugs für die Skripte: Festwerte und Kennlinien (constfile), je Motor eine eigene Datei. Quellen siehe README."""

ACHSE_I, RAD = 3.267, .336                  # Hinterachse (geschätzt), Rollhalbmesser 225/55 R17
GANG = {-1: -4.798, 0: 0, 1: 5.354, 2: 3.243, 3: 2.252, 4: 1.636, 5: 1.211, 6: 1.0, 7: .865, 8: .717, 9: .601}
MOTOREN = {
    # Leistung kW, bei 1/min, Drehmoment Nm, von, bis; Leergewicht kg; Vmax; Volllastlinie; größtes Moment an der Hinterachse (Regelung)
    '114': dict(kw=100, n=3800, nm=330, masse=2230, vmax=181, voll=[(0, 60), (800, 170), (1000, 250), (1200, 330), (2400, 330), (3000, 300), (3400, 277), (3800, 251.3), (4200, 216), (4500, 140), (4800, 0)], m_rad=3150, hoch=4120),
    '116': dict(kw=120, n=3800, nm=380, masse=2255, vmax=195, voll=[(0, 60), (800, 180), (1000, 265), (1200, 335), (1400, 380), (2400, 380), (3000, 350), (3400, 328), (3800, 301.6), (4200, 262), (4500, 170), (4800, 0)], m_rad=3600, hoch=4150),
    '119': dict(kw=140, n=3800, nm=440, masse=2268, vmax=205, voll=[(0, 60), (800, 190), (1000, 290), (1250, 390), (1500, 440), (2400, 440), (2800, 430), (3300, 394), (3800, 351.8), (4200, 304), (4500, 200), (4800, 0)], m_rad=3800, hoch=4150),
    # 124: im Kickdown gibt der Motor kurzzeitig 530 statt 500 Nm ab
    '124': dict(kw=174, n=4200, nm=500, masse=2294, vmax=220, voll=[(0, 60), (800, 200), (1000, 310), (1300, 450), (1600, 530), (2500, 530), (3000, 510), (3500, 465), (4200, 395.6), (4500, 352), (4700, 250), (4900, 0)], m_rad=4300, hoch=4480),
}
MEHR = {'114': 1.0, '116': 1.04, '119': 1.025, '124': 1.10}      # gemessene Motoren liegen meist etwas über der Angabe; so stimmen die ADAC-Werte 0-100
MASSE_FAHRER = 75

FEST = dict(achse_i=ACHSE_I, rad_kmh=RAD * 2 * 3.14159265 / 60 * 3.6, motor_j=.27, wandler_k=.000078, kupplung_d=2.6, cw_flaeche=1.02, lenk_i=14.6, km_anfang=12438, hof_ziel=0, hof_halt=0, hof_ansage=3)
KURVEN = dict(
    gang_i=sorted(GANG.items()), gang_aus_i=sorted((v, k) for k, v in GANG.items() if k > 0),
    gas_kennlinie=[(0, 0), (.04, .02), (.15, .23), (.3, .43), (.5, .66), (.7, .84), (.9, .97), (1, 1)], schalt_runter=[(0, 1000), (.15, 1060), (.3, 1190), (.5, 1450), (.7, 1850), (.9, 2350), (.97, 2500), (1, 2950)], schalt_gang=[(1, 1.24), (2, 1.08), (3, 1.0), (9, 1.0)],
    lader_n=[(700, .05), (1000, .35), (1300, .70), (1600, .92), (2000, 1), (4500, 1)], motor_schub=[(0, 0), (60, -30), (760, -26), (1500, -36), (2500, -52), (3500, -74), (4500, -100), (6000, -160)],
    wandler_my=[(-1, 1.9), (0, 1.9), (.5, 1.42), (.86, 1.0), (4, 1.0)], wandler_lambda=[(-1, 1.05), (0, 1.0), (.5, 1.0), (.75, .88), (.88, .62), (.95, .34), (1, 0), (1.06, -.30), (1.3, -.75), (3, -1.2)],
    brems_kennlinie=[(0, 0), (.04, .01), (.15, .10), (.35, .30), (.6, .55), (.85, .85), (1, 1.05)], schiebe_raus=[(0, 0), (.004, .35), (.012, .70), (.03, .93), (.05, 1)], ki_gang=[(0, 1), (12, 1), (22, 2), (32, 3), (44, 4), (55, 5), (68, 6), (80, 7), (95, 8), (110, 9)])


def z(v): return f'{float(v):.7g}'


def text(motor=None):
    """Inhalt einer Festwertdatei; ohne Motor die gemeinsamen Werte."""
    q = []
    if motor is None:
        for k, v in FEST.items(): q += ['[const]', k, z(v), '']
        K = KURVEN
    else:
        m = MOTOREN[motor]; q += [f'Vito {motor} CDI: {m["kw"]} kW bei {m["n"]}/min, {m["nm"]} Nm', '', '[const]', 'masse', z(m['masse']), '', '[const]', 'm_rad_max', z(m['m_rad']), '', '[const]', 'schalt_max', z(m['hoch'] + 90), '', '[const]', 'v_max', z(m['vmax']), '', '[const]', 'motor_nr', str(list(MOTOREN).index(motor)), '']; K = dict(motor_voll=[(n, round(v * MEHR[motor], 1)) for n, v in m['voll']], schalt_hoch=[(0, 1500), (.15, 1600), (.3, 1850), (.5, 2350), (.7, 3050), (.9, 3850), (1, m['hoch'])])
    for k, p in K.items():
        q += ['[newcurve]', k, '']
        for x, y in p: q += ['[pnt]', z(x), z(y), '']
    return '\n'.join(q)
