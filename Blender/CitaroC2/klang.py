"""Klänge des Citaro C2: alles selbst gerechnet, keine fremden Aufnahmen. Platzhalter, bis die Aufnahme des echten Busses da ist.
Sechszylinder-Diesel im Heck, heulender Anfahrwandler und Retarder des Voith-Getriebes, Druckluft (Bremsen, Türen, Absenken), Drucker, Münzen.
Die Bausteine (Filter, Rauschen, Klicks) stammen aus dem Modul des Vito."""
import importlib.util, os, wave
import numpy as np
import haut

_s = importlib.util.spec_from_file_location('klang_vito', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Vito', 'klang.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
R, zeit, wuerfel = V.R, V.zeit, V.wuerfel
eins, filt, rausch, falte, klang, weichein, weichaus, dazu, kante, auf, stoss, huelle = V.eins, V.filt, V.rausch, V.falte, V.klang, V.weichein, V.weichaus, V.dazu, V.kante, V.auf, V.stoss, V.huelle
klick, bums, doppel, surren, piep, glocke, emotor = V.klick, V.bums, V.doppel, V.surren, V.piep, V.glocke, V.emotor
SIN = lambda f, q, p=0.: np.sin(2 * np.pi * f * q + p)


# ---------------------------------------------------------------- Motor OM 936: sechs Zylinder in Reihe, drei Zündungen je Umdrehung
def motor(n0, last, aussen, saat, sek=2.6):
    """Schleife bei fester Drehzahl. Tiefe Druckstöße des großen Motors, gedämpftes Nageln, Steuertrieb, Kühlluft; innen hört man vor allem das Brummen der Motorklappe"""
    spiele = max(4, round(sek * n0 / 120)); n = int(round(spiele * 120 / n0 * R)); g = wuerfel(saat); T = n / (6 * spiele); hoch = n0 / 2200
    za, zt = 1 + g.normal(0, .055, 6), g.normal(0, .007, 6); druck, nagel, tick = np.zeros(n), np.zeros(n), np.zeros(n)
    def setz(x, p, a): i = int(np.floor(p)); f = p - i; x[i % n] += a * (1 - f); x[(i + 1) % n] += a * f
    for k in range(6 * spiele):
        z = k % 6; p = (k + zt[z] + g.normal(0, .004)) * T; a = za[z] * (1 + g.normal(0, .035)); setz(druck, p, a); setz(nagel, p + .0011 * R, za[z] * (1 + g.normal(0, .22)))
        for v, b in ((-.0030, .5), (.0007, 1)): setz(tick, p + v * R * (620 / n0) ** .5, b * (1 + g.normal(0, .15)))
    t = zeit(.34); w = lambda f, tau, a: klang(t, f, tau, a, .3)
    if aussen: tief = w(41, .026, 1) + w(68, .020, 1) + w(109, .015, .9) + w(172, .011, .7) + w(290, .007, .45) + w(430, .005, .25)
    else: tief = w(33, .040, 1.1) + w(52, .034, 1.2) + w(83, .024, .9) + w(126, .017, .55) + w(205, .011, .28)
    kn = sum(w(f, tau, a) for f, tau, a in ((430, .0070, .9), (690, .0056, 1), (1040, .0044, .85), (1560, .0034, .55), (2250, .0026, .30))) + .7 * eins(filt(g.standard_normal(len(t)), 500, 2400)) * np.exp(-t / .0042)
    ti = eins(filt(g.standard_normal(len(t)), 2600, 7000)) * np.exp(-t / .0010)
    x = eins(falte(druck, tief)) * (.66 + .70 * last) * (1 - .20 * hoch) + eins(falte(nagel, kn)) * (.40 - .14 * hoch + .14 * last) * (1.05 if aussen else .50) + eins(falte(tick, ti)) * (.11 - .05 * hoch) * (1 if aussen else .15)
    q = np.arange(n) / n; dreh = 2 * spiele; takt = 1 + .28 * np.cos(2 * np.pi * 3 * dreh * q) + .12 * np.cos(2 * np.pi * dreh * q + 1)
    x += rausch(n, 200, 1500, saat + 1) * takt * (.09 + .22 * hoch) + rausch(n, 70, 420, saat + 2) * (.06 + .30 * last * hoch) + rausch(n, 1800, 5200, saat + 3) * (.02 + .07 * hoch) * (1 if aussen else .25)
    for o, a in ((23, .030), (46, .014), (3, .26 * last + .12), (1.5, .11), (6, .12), (9, .06), (.5, .05)): x += a * (1 + hoch) * np.sin(2 * np.pi * o * dreh * q + g.uniform(0, 6))
    x = filt(x, 22, 7600) if aussen else filt(x, 24, 900, 1) + .14 * filt(x, 900, 2800, 1)
    ober = filt(np.tanh(2.6 * eins(filt(x, 26, 230))), 190, 950); return kante(eins(eins(x) + (.46 if aussen else .56) * eins(ober), .19))


# ---------------------------------------------------------------- Getriebe, Achse, Bremsen
def voith():
    """Anfahrwandler: heulender Ton mit Obertönen und Schwebung, Strömungsrauschen dazu"""
    n = int(2.0 * R); q = np.arange(n) / R; x = np.zeros(n); g = wuerfel(301)
    for f, a in ((240, .9), (480, 1), (482, .45), (720, .55), (960, .42), (1200, .18), (1440, .15)): x += a * np.sin(2 * np.pi * f * q + .35 * np.sin(2 * np.pi * 7 * q) + g.uniform(0, 6))
    return eins(x + .55 * rausch(n, 260, 1100, 302), .13)
def retarder():
    """Retarder: rauer, tiefer Heulton, der mit dem Tempo fällt"""
    n = int(2.0 * R); q = np.arange(n) / R; x = np.zeros(n); g = wuerfel(311)
    for f, a in ((310, 1), (312, .5), (620, .6), (930, .34), (155, .5)): x += a * np.sin(2 * np.pi * f * q + .5 * np.sin(2 * np.pi * 11 * q) + g.uniform(0, 6))
    return eins(x + .9 * rausch(n, 180, 900, 312), .13)
def achse():
    n = int(2.0 * R); q = np.arange(n) / R; x = np.zeros(n); g = wuerfel(321)
    for f, a in ((520, 1), (1040, .4), (521, .5), (260, .3)): x += a * np.sin(2 * np.pi * f * q + .25 * np.sin(2 * np.pi * 9 * q) + g.uniform(0, 6))
    return eins(x + .35 * rausch(n, 300, 1300, 322), .10)
def rollen(innen):
    n = int(3.6 * R); q = np.arange(n) / n; lang = 1 + .08 * SIN(2, q) + .05 * SIN(5, q, 1)
    x = rausch(n, 34, 130, 331) + rausch(n, 130, 480, 332) * .40 + rausch(n, 480, 1300, 333) * .10 if innen else rausch(n, 70, 340, 334) * .6 + rausch(n, 420, 1300, 335) * .85 + rausch(n, 1300, 3200, 336) * .28
    return kante(eins(x * lang, .16))
def klappern():
    """Haltestangen, Klappen und Scheiben, die auf Kopfsteinen und Querfugen leise scheppern"""
    n = int(4.2 * R); g = wuerfel(341); x = np.zeros(n); t = zeit(.07)
    for _ in range(46):
        i = int(g.uniform(0, n)); f = g.uniform(240, 1500); d = (klang(t, f, .010, 1) + klang(t, f * 2.3, .005, .5) + .6 * rausch(len(t), 300, 2600, int(g.integers(1e6))) * np.exp(-t / .006)) * g.uniform(.15, 1) ** 2; m = min(len(d), n - i); x[i:i + m] += d[:m]; x[:len(d) - m] += d[m:]
    return kante(eins(x, .08))
def kompressor():
    n = int(2.0 * R); q = np.arange(n) / R; x = np.zeros(n)
    for k in range(20): i = int((k + (.06 if k % 2 else 0)) / 20 * n); dazu(x, i / R, bums(72 if k % 2 else 64, .020, .09, 350 + k % 2, .5, .2), .8 if k % 2 else 1)
    return kante(eins(x + .25 * rausch(n, 200, 900, 352), .12))
def bremsreiben(): n = int(2.4 * R); q = np.arange(n) / R; return eins(rausch(n, 140, 620, 361) + .25 * rausch(n, 1500, 2400, 362) + .22 * SIN(588, q) * (1 + .5 * SIN(5, q)), .10)


# ---------------------------------------------------------------- Druckluft
def luft(s, tief, hoch, tau, saat, an=.010, knall=.5, ton=None):
    """Luft strömt aus: Knacken des Ventils, Rauschen, das mit dem Druck leiser und dumpfer wird"""
    t = zeit(s); u = np.exp(-t / tau); x = rausch(len(t), tief, hoch, saat, 1) * u + .6 * rausch(len(t), tief * .5, hoch * .45, saat + 1, 1) * np.sqrt(u) * .5
    if ton: x += .30 * np.sin(2 * np.pi * np.cumsum(ton * (.55 + .45 * u)) / R) * u
    x *= huelle(t, ((0, 0), (an, 1), (s * .9, 1), (s, 0))); return dazu(x, 0, klick(900, .005, .06, 1, saat + 2, .8), knall * 2.5)
def tuer_lauf(auf_, saat):
    """Zylinder, Drehsäulen und Rollen: leises Zischen, dumpfes Schieben, Anschlag kommt getrennt"""
    s = 1.95; t = zeit(s); h = huelle(t, ((0, 0), (.08, 1), (.5, .55), (1.5, .45), (s, 0))); x = rausch(len(t), 1100, 5200, saat) * h * .55 + rausch(len(t), 60, 260, saat + 1) * huelle(t, ((0, 0), (.3, .7), (1.5, 1), (s, .2))) * .7 + .15 * np.sin(2 * np.pi * np.cumsum(huelle(t, ((0, 190), (1.0, 240), (s, 170)))) / R) * h
    return dazu(eins(x, .15), 0, luft(.45, 900, 6000, .12, saat + 2), .22 if auf_ else .16)
def tuer_warn(): x = np.zeros(int(.72 * R)); [dazu(x, k * .24, piep(1480, .13, .34, .6)) for k in range(3)]; return x
def rampe_heben(): x = np.zeros(int(1.2 * R)); dazu(x, 0, klick(1300, .010, .2, 1, 371, .6), .8); dazu(x, .10, bums(150, .05, .3, 372, .9, .5), .7); t = zeit(.9); return auf(dazu(x, .2, rausch(len(t), 300, 1800, 373) * huelle(t, ((0, 0), (.1, 1), (.9, 0))), .10), .5)
def rampe_schlag(f, saat): x = bums(f, .060, .8, saat, 1.2, .8); t = zeit(.5); return auf(dazu(x, .004, sum(klang(t, a, b, c) for a, b, c in ((640, .06, .5), (1120, .04, .35), (1890, .03, .22))), .55), .85)
def senken(): x = luft(2.3, 700, 5200, 1.5, 381, .05, .6); return auf(x * (1 + .12 * SIN(11, np.arange(len(x)) / R)), .42)
def heben(): s = 2.4; t = zeit(s); return auf(dazu(rausch(len(t), 400, 2400, 385, 1) * huelle(t, ((0, 0), (.15, 1), (1.9, .8), (s, 0))) * .5 + rausch(len(t), 50, 190, 386) * huelle(t, ((0, 0), (.3, 1), (s, 0))) * .6, 0, klick(700, .006, .07, 1, 387, .8), 1.5), .36)


# ---------------------------------------------------------------- Ereignisse
def hupe():
    """Zweiklanghorn, tiefer als beim Pkw"""
    n = int(1.0 * R); q = np.arange(n) / R; x = np.zeros(n)
    for f, a in ((335, 1), (420, .95)):
        for k in range(1, 18): x += a * np.sin(2 * np.pi * f * k * q + k * k * .5) * (np.exp(-((f * k - 1900) / 1500) ** 2 * .7) + (.85 if k == 1 else .45 if k == 2 else 0))
    return kante(eins(np.tanh(eins(x) * .9), .32))
def anlasser():
    s = .95; t = zeit(s); f = np.interp(t, [0, .07, .5, s], [84, 150, 166, 215]); p = 2 * np.pi * np.cumsum(f) / R; m = 1 - .42 * np.maximum(0, np.sin(2 * np.pi * 8.4 * t - .6)); x = (np.sin(p) + .8 * np.sin(2 * p) + .6 * np.sin(3 * p + 1) + .35 * np.sin(6 * p) + .9 * rausch(len(t), 140, 1200, 391)) * m * huelle(t, ((0, 0), (.03, 1), (.74, .95), (s, 0)))
    for k in range(7): dazu(x, .08 + k * .119, bums(46, .040, .13, 392 + k, .3, 0), .9 + .1 * k)
    return kante(eins(dazu(x, 0, klick(620, .010, .10, 1, 399), 2.4), .18))
def anspringen(): x = np.zeros(int(1.0 * R)); [dazu(x, o, bums(44 + 4 * k, .050, .2, 400 + k, .6, .08), 1 - .07 * k) for k, o in enumerate(np.cumsum([0, .072, .062, .055, .049, .044, .040, .037, .035, .034]))]; return auf(weichaus(x, .35), .46)
def abstellen(): x = np.zeros(int(1.5 * R)); [dazu(x, o, bums(42 - 2 * k, .065, .28, 410 + k, .5, .05), .95 - .11 * k) for k, o in enumerate(np.cumsum([.02, .072, .084, .10, .125, .165, .21]))]; return auf(weichaus(x, .3), .48)
def zuendung(): x = np.zeros(int(1.0 * R)); dazu(x, 0, klick(1700, .0035, .07, .8, 420), 1); dazu(x, .07, klick(900, .0050, .08, .9, 421), .7); return auf(dazu(x, .18, piep(1480, .5, .16, .2), .6), .34)
def drucker():
    """Thermodrucker: Vorschub in schnellen Schritten, am Ende das Messer"""
    s = 1.3; t = zeit(s); x = np.zeros(int((s + .25) * R)); m = .55 + .45 * np.sign(SIN(37, t)); dazu(x, 0, (SIN(1480, t) * .35 + SIN(740, t) * .5 + rausch(len(t), 1200, 5200, 431) * .55) * m * huelle(t, ((0, 0), (.02, 1), (s - .05, 1), (s, 0)))); return auf(dazu(x, s + .03, doppel(klick(2600, .004, .06, 1, 432), klick(1500, .007, .09, 1, 433), .05, .2), 1.6), .34)
def muenzen():
    x = np.zeros(int(1.1 * R)); g = wuerfel(441); t = zeit(.35)
    for o in (.02, .11, .17, .29, .36, .52): f = g.uniform(3900, 6800); dazu(x, o, sum(klang(t, f * r, ta, a) for r, ta, a in ((1, .045, 1), (1.52, .030, .7), (2.21, .018, .4))) + .5 * klang(t, 820, .006, 1), g.uniform(.4, 1))
    return auf(x, .30)
def gong(): x = np.zeros(int(2.2 * R)); [dazu(x, o, glocke(f, 1.6, .46), a) for o, f, a in ((0, 587.3, 1), (.42, 440.0, 1))]; return x


def alle():
    """Name → (Klang, Spitzenwert oder None, wenn der Pegel schon stimmt)"""
    K = {}
    for n0, l in ((620, .30), (1000, 1), (1000, .12), (1500, 1), (1500, .10), (2100, 1)):
        for o in (False, True): K[f'motor_{"aussen" if o else "innen"}_{n0}{"" if n0 == 620 else "_zug" if l == 1 else "_schub"}'] = (lambda n0=n0, l=l, o=o: motor(n0, l, o, (4000 if o else 3000) + n0 + int(l * 10)), None)
    K |= {'voith': (voith, None), 'retarder': (retarder, None), 'achse': (achse, None), 'lader': (V.lader, None), 'rollen_innen': (lambda: rollen(True), None), 'rollen_aussen': (lambda: rollen(False), None), 'klappern': (klappern, None), 'wind_innen': (lambda: V.wind(True), None), 'wind_aussen': (lambda: V.wind(False), None), 'regen_innen': (lambda: V.regen(True), None), 'regen_aussen': (lambda: V.regen(False), None), 'naesse': (V.naesse, None), 'geblaese': (V.geblaese, None), 'kompressor': (kompressor, None), 'bremse': (bremsreiben, None), 'rollo': (lambda: emotor(212, 9, .7, 451, .10), None), 'hupe': (hupe, None)}
    K |= {'anlasser': (anlasser, None), 'motor_an': (anspringen, None), 'motor_aus': (abstellen, None), 'zuendung': (zuendung, None), 'schloss': (lambda: doppel(klick(1500, .0035, .07, .8, 461), klick(950, .0045, .07, .8, 462), .06, .16), .34), 'schalten': (lambda: bums(46, .050, .26, 463, .3, 0), .16),
          'blinker_an': (lambda: klick(1850, .0032, .06, .6, 464, .35), .42), 'blinker_aus': (lambda: klick(1280, .0036, .06, .7, 465, .30), .36), 'wippe': (lambda: doppel(klick(1500, .0028, .06, .8, 466, .6), klick(1050, .0030, .06, .7, 467, .4), .046, .13), .36), 'touch': (lambda: piep(1900, .05, .2, .1), .18), 'hebel': (lambda: doppel(klick(1050, .0050, .08, .9, 468, .6), klick(820, .0044, .07, .8, 469, .3), .020, .14), .42), 'drehschalter': (lambda: V.ratsche(1450, 2), .38),
          'bremse_los': (lambda: luft(.55, 900, 6200, .13, 471, .008, .25), .30), 'haltebremse': (lambda: luft(.42, 1100, 7000, .09, 472, .004, .6), .40), 'haltebremse_los': (lambda: luft(.75, 800, 6000, .20, 473, .006, .5), .44), 'parkbremse': (lambda: luft(1.3, 600, 6800, .34, 474, .004, 1.0), .72), 'parkbremse_los': (lambda: dazu(luft(.9, 400, 3200, .30, 475, .03, .8), .42, bums(74, .05, .35, 476, .6, .3), .8), .50), 'lufttrockner': (lambda: luft(1.5, 500, 7500, .30, 477, .003, 1.3, 1450), .85),
          'tuer_auf': (lambda: tuer_lauf(True, 481), None), 'tuer_offen': (lambda: doppel(bums(96, .045, .4, 482, .8, .35), luft(.3, 1500, 6500, .06, 483, .004, .2) * .25, .05, .5), .55), 'tuer_zu': (lambda: tuer_lauf(False, 484), None), 'tuer_dicht': (lambda: doppel(bums(68, .070, .6, 485, .8, .30), luft(.4, 900, 5000, .09, 486, .004, .4) * .3, .09, .7), .72), 'tuer_warn': (tuer_warn, .34),
          'senken': (senken, None), 'heben': (heben, None), 'rampe_heben': (rampe_heben, None), 'rampe_unten': (lambda: rampe_schlag(88, 491), None), 'rampe_oben': (lambda: rampe_schlag(118, 492), None), 'luke': (lambda: dazu(surren(150, 138, .9, 493, .10), .86, bums(130, .03, .2, 494, .5, .3), .5), .36), 'fenster': (lambda: doppel(auf(weichaus(weichein(rausch(int(.4 * R), 300, 2200, 495), .1), .15), .4), bums(140, .030, .25, 496, .7, .4), .36, .65), .42),
          'haltewunsch': (lambda: glocke(1174.7, 1.3, .32), .44), 'gong': (gong, .42), 'fehler': (lambda: doppel(piep(620, .12, .3), piep(520, .16, .3), .15, .33), None), 'drucker': (drucker, None), 'muenzen': (muenzen, None), 'funk': (lambda: weichaus(stoss(.3, 700, 2600, .14, 497)), .20), 'waschen': (V.pumpe, None), 'wischer_auf': (lambda: V.wischen(1), None), 'wischer_ab': (lambda: V.wischen(0), None)}
    return K


# ---------------------------------------------------------------- sound.cfg
MOTOR, GETRIEBE, ACHSE, T1, T2, TROCKNER = (-.45, -5.0, 1.0), (.1, -4.2, .8), (0, -2.64, .6), (1.15, 4.87, 1.5), (1.15, -1.02, 1.5), (1.0, 1.9, .5)
def cfg():
    q = ['Klänge des Mercedes-Benz Citaro C2. Selbst gerechnet, keine fremden Aufnahmen.', '']
    def e(datei, laut, schleife=None, ort=None, sicht=None, kurven=(), bed=(), ausl=None):
        name = datei + '.wav' if datei else '0'; q.extend(['[loopsound]', name, str(R), schleife[0], str(schleife[1]), str(round(laut, 3))] if schleife else ['[sound]', name, str(round(laut, 3))]); q.append('')
        if ort: q.extend(['[3d]', *map(str, ort), ''])
        if sicht: q.extend(['[viewpoint]', str(sicht), ''])
        for v, p in kurven: q.extend(['[volcurve]', v, '']); [q.extend(['[pnt]', str(a), str(b), '']) for a, b in p]
        for v, w, r in bed: q.extend(['[conditionSingle]', v, str(w), str(r), ''])
        if ausl: q.extend(['[trigger]', ausl, ''])
    # Motor im Heck: je Drehzahlstufe eine Schleife, weich überblendet; innen wird er zum Fahrerplatz hin leiser
    n6, n10, n15, n21 = ((150, 0), (420, 1), (760, 1), (900, .7), (1040, 0)), ((700, 0), (860, .72), (1000, 1), (1180, .92), (1300, .7), (1460, 0)), ((1120, 0), (1290, .72), (1500, 1), (1740, .92), (1860, .7), (2060, 0)), ((1680, 0), (1870, .72), (2100, 1), (2900, 1))
    zug, schub, an = ((0, .08), (.25, .55), (1, 1)), ((0, .85), (.45, .50), (1, .10)), [('Motor_n', 60, 3)]
    for art, ort, sicht, laut in (('innen', (*MOTOR, 5.5), 2, .95), ('aussen', (*MOTOR, 6), 1, .90)):
        e(f'motor_{art}_620', laut * .95, ('Motor_n', 620), ort, sicht, [('Motor_n', n6), ('Motor_Last', ((0, .8), (1, 1.15)))], an)
        for d, k, z in ((1000, n10, 'zug'), (1000, n10, 'schub'), (1500, n15, 'zug'), (1500, n15, 'schub'), (2100, n21, 'zug')): e(f'motor_{art}_{d}_{z}', laut * {1000: 1.0, 1500: 1.12, 2100: 1.25}[d], ('Motor_n', d), ort, sicht, [('Motor_n', k), ('Motor_Last', (zug if z == 'zug' else schub) if d < 2100 else ((0, .45), (1, 1)))], an)
    e('lader', .13, ('Motor_n', 1700), (*MOTOR, 5), None, [('Lader', ((0, 0), (.3, .2), (1, 1))), ('Motor_n', ((700, 0), (1300, 1)))], an)
    e('voith', .52, ('Voith_n', 900), (*GETRIEBE, 6), None, [('Voith_Laut', ((0, 0), (.1, .1), (1, 1)))]); e('retarder', .42, ('v_Rad', 38), (*GETRIEBE, 6), None, [('Retarder_Klang', ((0, 0), (.1, .1), (1, 1)))]); e('achse', .17, ('v_Rad', 45), (*ACHSE, 5), None, [('v_Rad', ((0, 0), (8, .1), (30, .6), (80, 1))), ('Motor_Last', ((0, .5), (1, 1)))])
    # Fahrgeräusche
    e('rollen_innen', .95, None, None, 2, [('v_Rad', ((0, 0), (5, .08), (25, .34), (50, .62), (85, 1)))]); e('rollen_aussen', .95, None, (0, 0, .3, 7), 1, [('v_Rad', ((0, 0), (5, .07), (35, .45), (85, 1)))]); e('klappern', .55, None, (0, -1, 1.6, 6), 2, [('v_Rad', ((0, 0), (4, .15), (30, .6), (70, 1)))]); e('wind_innen', .55, None, None, 2, [('v_Fzg', ((30, 0), (60, .30), (85, .8)))]); e('wind_aussen', .5, None, (0, 0, 1.6, 7), 1, [('v_Fzg', ((30, 0), (60, .3), (85, .7)))])
    e('naesse', .55, None, (0, 0, .3, 7), None, [('v_Rad', ((0, 0), (12, .15), (50, .8), (85, 1))), ('StreetCond', ((0, 0), (1, 1)))]); e('bremse', .34, None, (0, 0, .4, 6), None, [('Brems_Klang', ((0, 0), (.05, .15), (1, 1)))]); e('regen_innen', 1.0, None, None, 2, [('Regen', ((0, 0), (.15, .35), (1, 1)))]); e('regen_aussen', .55, None, None, 1, [('Regen', ((0, 0), (1, 1)))])
    e('geblaese', .58, None, None, 2, [('Luefter_Klang', ((0, 0), (.14, .12), (.5, .42), (1, 1)))]); e('kompressor', .22, ('Motor_n', 900), (*MOTOR, 5), None, [('Motor_n', ((300, 0), (600, 1)))], [('Kompressor', 1, 1)]); e('rollo', .40, None, (-.75, 5.6, 2.2, 1.6), None, (), [('Rollo_Laeuft', 1, 1)]); e('hupe', .9, None, (0, 5.9, .8, 12), None, (), [('Hupe', 1, 1)])
    # Ereignisse: (Auslöser, Datei, Lautstärke, Ort, Hörort)
    P, F = (-.5, 5.4, 1.35, 1.4), (0, 3.3, .5, 5)
    for a, d, l, o, s in (('anlasser', 'anlasser', .95, (*MOTOR, 6), None), ('motor_an', 'motor_an', .95, (*MOTOR, 6), None), ('motor_aus', 'motor_aus', .95, (*MOTOR, 6), None), ('zuendung', 'zuendung', .8, None, 2), ('schloss', 'schloss', .8, None, 2), ('schalten', 'schalten', .7, (*GETRIEBE, 5), None), ('blink_an', 'blinker_an', .75, None, 2), ('blink_aus', 'blinker_aus', .75, None, 2), ('taste', 'wippe', .8, None, 2), ('touch', 'touch', .8, None, 2), ('hebel', 'hebel', .8, None, 2), ('drehschalter', 'drehschalter', .8, None, 2),
        ('bremse_los', 'bremse_los', .55, F, None), ('haltebremse', 'haltebremse', .7, F, None), ('haltebremse_los', 'haltebremse_los', .7, F, None), ('parkbremse', 'parkbremse', .95, (*ACHSE, 8), None), ('parkbremse_los', 'parkbremse_los', .85, (*ACHSE, 8), None), ('lufttrockner', 'lufttrockner', .9, (*TROCKNER, 5), None), ('senken', 'senken', .85, F, None), ('heben', 'heben', .85, F, None),
        *((f'tuer{i}_{x}', 'tuer_' + x, l, (*o, 4.5), None) for i, o in ((1, T1), (2, T2)) for x, l in (('auf', .95), ('offen', .8), ('zu', .9), ('dicht', .95), ('warn', .7))), ('rampe_heben', 'rampe_heben', .9, (*T2, 4), None), ('rampe_unten', 'rampe_unten', .95, (1.8, -1.0, .2, 6), None), ('rampe_oben', 'rampe_oben', .95, (*T2, 5), None), ('luke', 'luke', .8, (0, 1.2, 2.6, 2.5), None), ('fenster', 'fenster', .8, None, 2),
        ('haltewunsch', 'haltewunsch', .9, None, 2), ('gong', 'gong', .9, None, 2), ('fehler', 'fehler', .7, None, 2), ('drucker', 'drucker', .9, (-.15, 5.6, 1.4, 1.6), None), ('muenzen', 'muenzen', .7, (-.1, 5.2, 1.3, 1.5), 2), ('funk', 'funk', .7, None, 2), ('waschen', 'waschen', .7, (0, 5.9, .8, 3), None), ('wischer_auf', 'wischer_auf', .9, None, 2), ('wischer_ab', 'wischer_ab', .9, None, 2)): e(d, l, None, o, s, (), (), 'ev_' + a)
    e('', 1.0, None, None, 2, (), (), 'ev_ansage'); return q      # Ansagen: die Datei nennt das Skript


def schreibe(ordner):
    """Alle Klänge als WAV (44,1 kHz, 16 Bit, mono) und sound.cfg"""
    os.makedirs(ordner, exist_ok=True); summe = 0; A = alle()
    for n, (f, spitze) in A.items():
        x = f(); x = auf(x, spitze) if spitze else x; m = np.abs(x).max()
        if m > .98: x = x * .98 / m
        with wave.open(os.path.join(ordner, n + '.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        summe += len(x) / R
    with open(os.path.join(ordner, 'sound.cfg'), 'w', encoding='cp1252', newline='\r\n') as d: d.write('\n'.join(cfg()) + '\n')
    return len(A), summe


if __name__ == '__main__':
    import sys
    print('%d Klänge, %.1f s' % schreibe(sys.argv[1]))
