"""Klänge des Vito: alles selbst gerechnet (keine fremden Aufnahmen), dazu Sound/sound.cfg für OMSI 2.
Platzhalter, bis die Aufnahme des echten Wagens da ist: dann werden nur die WAV-Dateien ausgetauscht.
Aufruf über paket.py … klang; der Betrachter im Browser spielt dieselben Dateien nach denselben Regeln."""
import os, wave
import numpy as np
from ausstattung import IVU

R = 44100
zeit = lambda s: np.arange(int(round(s * R))) / R
wuerfel = np.random.default_rng


# ---------------------------------------------------------------- Bausteine
def eins(x, eff=1.0): return x * eff / max(np.sqrt(np.mean(x * x)), 1e-9)
def filt(x, tief=0, hoch=1e9, steil=2):
    """Bandfilter im Frequenzbereich: der Klang bleibt als Schleife nahtlos"""
    n = len(x); f = np.fft.rfftfreq(n, 1 / R); a = 1 / (1 + (f / hoch) ** (2 * steil))
    if tief > 0: a = a * (f / tief) ** (2 * steil) / (1 + (f / tief) ** (2 * steil))
    return np.fft.irfft(np.fft.rfft(x) * np.sqrt(a), n)
def rausch(n, tief, hoch, saat, steil=2): return eins(filt(wuerfel(saat).standard_normal(n), tief, hoch, steil))
def falte(x, ir): n = len(x); h = np.zeros(n); m = min(n, len(ir)); h[:m] = ir[:m]; return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h), n)
def klang(t, f, tau, a=1.0, ph=0.0): return a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / tau)
def weichein(x, s=.002): n = max(int(s * R), 1); x = x.copy(); x[:n] *= np.linspace(0, 1, n); return x
def weichaus(x, s=.02): n = min(max(int(s * R), 1), len(x)); x = x.copy(); x[-n:] *= np.linspace(1, 0, n) ** 2; return x
def dazu(x, ort, y, a=1.0): i = int(ort * R); m = min(len(y), len(x) - i); x[i:i + m] += a * y[:m]; return x
def kante(x, spitze=.92): return np.tanh(x / spitze) * spitze
def auf(x, spitze): return x * spitze / max(np.abs(x).max(), 1e-9)
def stoss(s, tief, hoch, tau, saat): t = zeit(s); return rausch(len(t), tief, hoch, saat) * np.exp(-t / tau)
def huelle(t, punkte): return np.interp(t, *zip(*punkte))


# ---------------------------------------------------------------- Motor OM 654: vier Zylinder, Zündfolge 1-3-4-2
def motor(n0, last, aussen, saat, sek=2.4):
    """Schleife bei fester Drehzahl. Jede Zündung: tiefer Druckstoß, Nageln, Einspritzticken; dazu Mechanik, Ansaugen und Stirnräder"""
    spiele = max(4, round(sek * n0 / 120)); n = int(round(spiele * 120 / n0 * R)); g = wuerfel(saat); T = n / (4 * spiele); hoch = n0 / 4000
    za, zt = 1 + g.normal(0, .075, 4), g.normal(0, .010, 4); druck, nagel, tick = np.zeros(n), np.zeros(n), np.zeros(n)
    def setz(x, p, a): i = int(np.floor(p)); f = p - i; x[i % n] += a * (1 - f); x[(i + 1) % n] += a * f
    for k in range(4 * spiele):
        z = k % 4; p = (k + zt[z] + g.normal(0, .006)) * T; a = za[z] * (1 + g.normal(0, .05)); setz(druck, p, a); setz(nagel, p + .0009 * R, za[z] * (1 + g.normal(0, .24)))
        for v, b in ((-.0032, .55), (-.0016, .7), (.0006, 1)): setz(tick, p + v * R * (750 / n0) ** .5, b * (1 + g.normal(0, .15)))
    t = zeit(.30); w = lambda f, tau, a: klang(t, f, tau, a, .3)
    if aussen: tief = w(58, .020, 1) + w(97, .016, .9) + w(151, .012, .8) + w(238, .009, .55) + w(395, .006, .35)
    else: tief = w(44, .032, 1.1) + w(71, .026, 1.1) + w(112, .018, .75) + w(168, .013, .42) + w(262, .009, .22)
    kn = sum(w(f, tau, a) for f, tau, a in ((610, .0050, .8), (930, .0042, 1), (1480, .0034, .95), (2150, .0028, .75), (2960, .0020, .5))) + .9 * eins(filt(g.standard_normal(len(t)), 700, 3400)) * np.exp(-t / .0032)
    ti = eins(filt(g.standard_normal(len(t)), 3200, 8200)) * np.exp(-t / .0009)
    x = eins(falte(druck, tief)) * (.62 + .75 * last) * (1 - .25 * hoch) + eins(falte(nagel, kn)) * (.50 - .20 * hoch + .12 * last) * (1.15 if aussen else .80) + eins(falte(tick, ti)) * (.16 - .09 * hoch) * (1 if aussen else .25)
    q = np.arange(n) / n; dreh = 2 * spiele; takt = 1 + .35 * np.cos(2 * np.pi * 2 * dreh * q) + .16 * np.cos(2 * np.pi * dreh * q + 1)
    x += rausch(n, 260, 1900, saat + 1) * takt * (.10 + .20 * hoch) + rausch(n, 90, 520, saat + 2) * (.05 + .30 * last * hoch) + rausch(n, 2200, 6500, saat + 3) * (.02 + .05 * hoch) * (1 if aussen else .4)
    for o, a in ((19, .035), (38, .018), (2, .30 * last + .10), (4, .16), (6, .10), (1, .08)): x += a * (1 + hoch) * np.sin(2 * np.pi * o * dreh * q + g.uniform(0, 6))
    x = filt(x, 26, 9000) if aussen else filt(x, 28, 1350, 1) + .20 * filt(x, 1100, 3600, 1)
    # Obertöne der tiefen Anteile: kleine Lautsprecher (Handy) geben unter 200 Hz nichts wieder, das Ohr ergänzt den Grundton
    ober = filt(np.tanh(2.6 * eins(filt(x, 30, 260))), 210, 1100); return kante(eins(eins(x) + (.42 if aussen else .50) * eins(ober), .19))


def lader():
    n = int(2.0 * R); q = np.arange(n) / R; x = np.zeros(n); g = wuerfel(3)
    for f, a in ((2300, 1), (2310, .5), (4600, .22), (1150, .18)): x += a * np.sin(2 * np.pi * f * q + .8 * np.sin(2 * np.pi * 3 * q) + g.uniform(0, 6))
    return eins(x + rausch(n, 1700, 3600, 4) * 1.2, .10)


# ---------------------------------------------------------------- Schleifen
def rollen(innen):
    n = int(3.6 * R); q = np.arange(n) / n; lang = 1 + .07 * np.sin(2 * np.pi * 2 * q) + .05 * np.sin(2 * np.pi * 5 * q + 1)
    if innen: x = rausch(n, 45, 170, 11) * 1.0 + rausch(n, 170, 620, 12) * .42 + rausch(n, 620, 1500, 13) * .13
    else: x = rausch(n, 90, 420, 14) * .55 + rausch(n, 500, 1500, 15) * .85 + rausch(n, 1500, 3800, 16) * .30
    return kante(eins(x * lang, .16))
def profil():
    n = int(2.0 * R); q = np.arange(n) / R; g = wuerfel(21); x = np.zeros(n)
    for k in range(1, 9): x += np.sin(2 * np.pi * 95 * k * q + g.uniform(0, 6)) / k ** .8 * (1 + .3 * np.sin(2 * np.pi * (3 + k % 3) * q))
    return eins(x + .5 * rausch(n, 200, 1100, 22), .12)
def wind(innen): n = int(4 * R); q = np.arange(n) / n; b = 1 + .22 * np.sin(2 * np.pi * 3 * q + 1) * np.sin(2 * np.pi * 7 * q); x = rausch(n, 160, 700 if innen else 1200, 31) + (.28 if innen else .5) * rausch(n, 900, 2400, 32); return kante(eins(x * b, .14))
def regen(innen):
    n = int(4 * R); g = wuerfel(41); x = np.zeros(n); t = zeit(.03)
    for _ in range(1500 if innen else 900):
        f = g.uniform(700, 2600) if innen else g.uniform(1800, 6500); d = klang(t, f, g.uniform(.0015, .005), g.uniform(.1, 1) ** 2 * 1.6) + (klang(t, g.uniform(140, 330), .008, g.uniform(0, .6)) if innen else 0); i = g.integers(0, n); m = min(len(d), n - i); x[i:i + m] += d[:m]; x[:len(d) - m] += d[m:]
    return kante(eins(eins(x) * .8 + rausch(n, 420 if innen else 1200, 2600 if innen else 6500, 42) * .75, .13))
def naesse(): n = int(3 * R); return eins(rausch(n, 1100, 4600, 51) + .5 * rausch(n, 300, 1100, 52), .13)
def geblaese(): n = int(3 * R); q = np.arange(n) / R; x = rausch(n, 150, 900, 61) + .32 * rausch(n, 900, 2800, 62) + .10 * np.sin(2 * np.pi * 212 * q) + .06 * np.sin(2 * np.pi * 424 * q); return eins(x, .12)
def emotor(f, laeufe, rauh, saat, eff=.13, sek=2.0):
    """Elektromotor mit Getriebe: Bürstenton, Zahneingriff und Laufgeräusch"""
    n = int(sek * R); q = np.arange(n) / R; g = wuerfel(saat); r = lambda v: round(v * sek) / sek; x = np.zeros(n); m = 1 + .18 * np.sin(2 * np.pi * r(laeufe) * q) + .10 * np.sin(2 * np.pi * r(laeufe * 2.6) * q + 1)
    for k, a in ((1, 1), (2, .55), (3, .42), (4, .2), (6, .12), (9, .06)): x += a * np.sin(2 * np.pi * r(f * k) * q + g.uniform(0, 6))
    return eins(x * m + rausch(n, 250, 1900, saat + 1) * rauh, eff)
def schiebelauf():
    n = int(2.4 * R); g = wuerfel(71); x = emotor(184, 11, .9, 72, 1, 2.4) * .55 + rausch(n, 60, 260, 73) * .65; t = zeit(.05)
    for k in range(26): i = int((k + g.uniform(-.2, .2)) / 26 * n) % n; d = klang(t, g.uniform(170, 420), .007, g.uniform(.4, 1.2)); m = min(len(d), n - i); x[i:i + m] += d[:m]
    return kante(eins(x, .15))
def hupe():
    n = int(1.0 * R); q = np.arange(n) / R; x = np.zeros(n)
    for f, a in ((415, 1), (510, .95)):
        for k in range(1, 16): x += a * np.sin(2 * np.pi * f * k * q + k * k * .5) * (np.exp(-((f * k - 2300) / 1700) ** 2 * .7) + (.75 if k == 1 else .35 if k == 2 else 0))
    return kante(eins(np.tanh(eins(x) * .9), .30))
def bremsreiben(): n = int(2.4 * R); return eins(rausch(n, 220, 850, 81) + .22 * rausch(n, 1900, 2900, 82), .10)


# ---------------------------------------------------------------- Ereignisse
def klick(f=2400, tau=.0022, s=.09, tiefer=.35, saat=1, rauh=.5):
    t = zeit(s); return weichaus(klang(t, f, tau) + klang(t, f * .47, tau * 1.8, tiefer) + klang(t, f * 1.7, tau * .6, .4) + rauh * stoss(s, 1200, 7000, tau * .7, saat))
def bums(f=78, tau=.055, s=.45, saat=5, hart=.5, tick=.35):
    """Tür fällt ins Schloss: Blech und Dichtung tief, Schloss hell"""
    t = zeit(s); fall = 1 + .35 * np.exp(-t / .018); x = np.sin(2 * np.pi * np.cumsum(f * fall) / R) * np.exp(-t / tau) + .55 * klang(t, f * 1.9, tau * .55) + .30 * klang(t, f * 3.3, tau * .32) + hart * stoss(s, 110, 900, tau * .35, saat) * .9 + tick * stoss(s, 900, 4200, .006, saat + 1)
    return weichaus(weichein(dazu(x, .021, klick(1650, .003, .06, .6, saat + 2), tick * 1.1), .0006), .06)
def doppel(a, b, luecke, s): x = np.zeros(int(s * R)); dazu(x, 0, a); return dazu(x, luecke, b)
def schloss(saat, tiefer=1.0): return doppel(klick(980 * tiefer, .0055, .10, .9, saat, .9), klick(740 * tiefer, .008, .12, 1.0, saat + 1, .8), .034, .20)
def piep(f, s, a=.5, form=1): t = zeit(s); x = np.sin(2 * np.pi * f * t) + .25 * form * np.sin(2 * np.pi * 3 * f * t); return a * weichaus(weichein(x, .004), .010)
def glocke(f, s, tau): t = zeit(s); return weichaus(weichein(klang(t, f, tau) + klang(t, f * 2, tau * .5, .30) + klang(t, f * 3.98, tau * .22, .22) + klang(t, f * 1.003, tau * .9, .35), .0015), .1)
def gong(): x = np.zeros(int(2.1 * R)); [dazu(x, o, glocke(f, 1.5, .42), a) for o, f, a in ((0, 659.3, 1), (.36, 523.3, 1), (.72, 784.0, .85))]; return x
def surren(f0, f1, s, saat, eff=.12, rauh=.7):
    t = zeit(s); f = np.interp(t, [0, s * .16, s * .82, s], [f0 * .35, f0, f1, f1 * .45]); p = 2 * np.pi * np.cumsum(f) / R; x = np.sin(p) + .5 * np.sin(2 * p + 1) + .35 * np.sin(3 * p) + .15 * np.sin(5 * p) + rauh * rausch(len(t), 300, 1900, saat); return eins(x * huelle(t, ((0, 0), (s * .10, 1), (s * .85, .9), (s, 0))), eff)
def anlasser():
    s = .92; t = zeit(s); f = np.interp(t, [0, .06, .5, s], [120, 214, 232, 300]); p = 2 * np.pi * np.cumsum(f) / R; m = 1 - .38 * np.maximum(0, np.sin(2 * np.pi * 9.5 * t - .6)); x = (np.sin(p) + .7 * np.sin(2 * p) + .5 * np.sin(3 * p + 1) + .28 * np.sin(6 * p) + .9 * rausch(len(t), 180, 1500, 91)) * m * huelle(t, ((0, 0), (.03, 1), (.72, .95), (s, 0)))
    for k in range(6): dazu(x, .10 + k * .105, bums(62, .030, .10, 92 + k, .3, 0), .9 + .1 * k)
    return kante(eins(dazu(x, 0, klick(900, .006, .08, 1, 97), 2.2), .17))
def anspringen(): t = zeit(.75); x = np.zeros(len(t)); [dazu(x, o, bums(56 + 5 * k, .040, .16, 100 + k, .6, .10), 1 - .07 * k) for k, o in enumerate(np.cumsum([0, .062, .055, .050, .046, .042, .040, .038]))]; return auf(weichaus(x, .3), .42)
def abstellen(): x = np.zeros(int(1.1 * R)); [dazu(x, o, bums(50 - 2 * k, .050, .2, 110 + k, .5, .06), .9 - .10 * k) for k, o in enumerate(np.cumsum([.02, .078, .092, .112, .14, .18]))]; return auf(dazu(x, .74, klick(620, .012, .15, 1, 117, .5), .22), .34)
def zuendung(): x = np.zeros(int(1.15 * R)); dazu(x, 0, klick(1500, .003, .08, .8, 120), .8); dazu(x, .09, klick(1150, .004, .08, .8, 121), .6); return auf(dazu(x, .16, surren(148, 152, .85, 122, .05, .9), 1), .20)
def feststell(an): s = .95 if an else .6; x = np.zeros(int((s + .25) * R)); dazu(x, .02, surren(*((238, 150) if an else (170, 246)), s, 130, .10, .9)); return kante(dazu(x, s - .02, klick(420, .012, .14, 1, 131), .35))
def wischen(auf_): s = .60; t = zeit(s); x = rausch(len(t), 420, 1600, 140 + auf_) * huelle(t, ((0, 0), (.08, .8), (.35, 1), (s, 0))) * .8 + .5 * np.sin(2 * np.pi * (96 if auf_ else 88) * t) * huelle(t, ((0, 0), (.05, 1), (.5, 1), (s, 0))) + .25 * rausch(len(t), 80, 300, 142); return eins(dazu(x, s - .06, stoss(.05, 120, 900, .010, 143), 2.0), .075)
def pumpe(): t = zeit(.9); return eins(np.sin(2 * np.pi * 305 * t + 2 * np.sin(2 * np.pi * 24 * t)) * .8 + rausch(len(t), 500, 3200, 150), .10) * huelle(t, ((0, 0), (.03, 1), (.8, .9), (.9, 0)))
def zuziehen(): x = np.zeros(int(.75 * R)); dazu(x, 0, klick(520, .012, .12, 1, 160), .5); return auf(dazu(x, .04, surren(205, 168, .66, 161, .16, .8)), .5)
def ratsche(f=1900, n=1): x = np.zeros(int((.05 + .03 * n) * R)); [dazu(x, .024 * k, klick(f * (1 - .06 * k), .0024, .05, .6, 170 + k), 1 - .2 * k) for k in range(n)]; return x


def alle():
    """Name → (Klang, Spitzenwert oder None, wenn der Pegel schon stimmt)"""
    K = {}
    for n0, l in ((750, .30), (1500, .15), (1500, 1), (2600, .1), (2600, 1), (4000, 1)): K[f'motor_innen_{n0}{"" if n0 == 750 else "_zug" if l == 1 else "_schub"}'] = (lambda n0=n0, l=l: motor(n0, l, False, 1000 + n0 + int(l * 10)), None)
    for n0, l in ((750, .30), (1500, 1), (1500, .15), (2600, 1), (4000, 1)): K[f'motor_aussen_{n0}{"" if n0 == 750 else "_zug" if l == 1 else "_schub"}'] = (lambda n0=n0, l=l: motor(n0, l, True, 2000 + n0 + int(l * 10)), None)
    K |= {'lader': (lader, None), 'rollen_innen': (lambda: rollen(True), None), 'rollen_aussen': (lambda: rollen(False), None), 'reifenprofil': (profil, None), 'wind_innen': (lambda: wind(True), None), 'wind_aussen': (lambda: wind(False), None), 'regen_innen': (lambda: regen(True), None), 'regen_aussen': (lambda: regen(False), None), 'naesse': (naesse, None),
          'geblaese': (geblaese, None), 'schiebetuer_lauf': (schiebelauf, None), 'fensterheber': (lambda: emotor(128, 7, .8, 74), None), 'spiegelmotor': (lambda: emotor(262, 17, .5, 76, .10), None), 'heckklappe_lauf': (lambda: emotor(156, 9, .9, 78), None), 'hupe': (hupe, None), 'bremse': (bremsreiben, None)}
    K |= {'anlasser': (anlasser, None), 'motor_an': (anspringen, None), 'motor_aus': (abstellen, None), 'zuendung': (zuendung, None), 'blinker_an': (lambda: klick(2150, .0030, .06, .5, 2, .35), .42), 'blinker_aus': (lambda: klick(1480, .0034, .06, .6, 3, .30), .36), 'taste': (lambda: doppel(klick(1900, .0020, .05, .6, 4, .6), klick(1350, .0022, .05, .6, 5, .4), .052, .12), .30), 'touch': (lambda: klick(760, .0060, .06, .8, 6, .05), .22), 'hebel': (lambda: doppel(klick(1250, .0042, .07, .9, 7, .6), klick(960, .0036, .06, .8, 8, .3), .018, .12), .42), 'drehschalter': (lambda: ratsche(1700, 2), .36), 'paddel': (lambda: doppel(klick(2300, .0026, .05, .7, 9, .5), klick(1700, .0030, .06, .7, 10, .3), .060, .14), .40),
          'waehlhebel': (lambda: doppel(klick(900, .0060, .09, .9, 11, .4), klick(690, .0050, .08, .9, 12, .3), .045, .16), .38), 'parksperre': (lambda: doppel(klick(640, .011, .15, 1, 13, .6), bums(92, .030, .2, 14, .4, .1), .05, .30), .46), 'schalten': (lambda: bums(58, .040, .22, 15, .25, 0), .16), 'parkbremse_an': (lambda: feststell(True), None), 'parkbremse_los': (lambda: feststell(False), None),
          'tuer_auf': (lambda: doppel(schloss(16), bums(120, .030, .2, 18, .3, .1), .05, .32), .50), 'tuer_zu': (lambda: bums(74, .070, .55, 20, .60, .38), .85), 'haube_auf': (lambda: doppel(schloss(23, .8), klick(410, .016, .2, 1, 25, .3), .12, .40), .45), 'haube_zu': (lambda: bums(92, .060, .5, 26, .9, .6), .78), 'fach': (lambda: doppel(klick(820, .0060, .08, 1, 29, .6), bums(140, .025, .2, 30, .4, .1), .07, .32), .34), 'griff': (lambda: doppel(klick(1100, .0045, .06, .9, 32, .6), klick(720, .0070, .10, 1, 33, .5), .070, .22), .36), 'blende': (lambda: bums(150, .022, .2, 34, .35, .08), .26),
          'schiebetuer_entriegeln': (lambda: doppel(schloss(36, .85), surren(240, 210, .30, 38, .10), .07, .46), .52), 'schiebetuer_offen': (lambda: bums(88, .050, .45, 39, .7, .30), .55), 'schiebetuer_zuziehen': (zuziehen, None), 'schiebetuer_zu': (lambda: bums(66, .078, .6, 42, .75, .42), .80), 'warnton': (lambda: piep(2050, .13, .30), None), 'heckklappe_auf': (lambda: doppel(schloss(45, .8), surren(180, 160, .35, 47, .09), .09, .5), .45), 'heckklappe_zu': (lambda: bums(70, .080, .6, 48, .85, .45), .82),
          'verriegeln': (lambda: doppel(schloss(51), schloss(53, .9), .055, .30), .52), 'entriegeln': (lambda: doppel(schloss(55, 1.12), schloss(57), .040, .28), .48), 'fehlton': (lambda: doppel(piep(620, .12, .3), piep(520, .16, .3), .15, .33), None), 'gong': (gong, .42), 'haltewunsch': (lambda: glocke(1046.5, 1.2, .30), .40), 'hinweis': (lambda: glocke(880, .9, .22), .26), 'sos': (lambda: doppel(piep(980, .18, .3), piep(980, .18, .3), .28, .48), None), 'waschen': (pumpe, None), 'wischer_auf': (lambda: wischen(1), None), 'wischer_ab': (lambda: wischen(0), None), 'funk': (lambda: weichaus(stoss(.25, 700, 2600, .12, 60)), .20)}
    return K


# ---------------------------------------------------------------- sound.cfg
MOTOR, HECK, SCHIEBE, FTL, FTR, HAUBE = (0, 2.05, .78), (0, -2.75, .9), (1.0, -.95, .8), (-1.0, .75, .85), (1.0, .75, .85), (0, 2.4, 1.0)

def cfg():
    q = ['Klänge des Mercedes-Benz Vito (W447). Selbst gerechnet, keine fremden Aufnahmen.', '']
    def e(datei, laut, schleife=None, ort=None, sicht=None, kurven=(), bed=(), ausl=None):
        name = datei + '.wav' if datei else '0'; q.extend(['[loopsound]', name, str(R), schleife[0], str(schleife[1]), str(round(laut, 3))] if schleife else ['[sound]', name, str(round(laut, 3))]); q.append('')
        if ort: q.extend(['[3d]', *map(str, ort), ''])
        if sicht: q.extend(['[viewpoint]', str(sicht), ''])
        for v, p in kurven:
            q.extend(['[volcurve]', v, '']); [q.extend(['[pnt]', str(a), str(b), '']) for a, b in p]
        for v, w, r in bed: q.extend(['[conditionSingle]', v, str(w), str(r), ''])
        if ausl: q.extend(['[trigger]', ausl, ''])
    # Motor: je Drehzahlstufe eine Schleife, weich überblendet, Zug und Schub getrennt
    n750, n15, n26, n40 = ((250, 0), (550, 1), (980, 1), (1250, .72), (1500, 0)), ((950, 0), (1220, .72), (1500, 1), (1850, .95), (2150, .7), (2450, 0)), ((1750, 0), (2120, .72), (2500, 1), (3000, .95), (3350, .7), (3750, 0)), ((2950, 0), (3350, .72), (3800, 1), (5000, 1))
    zug, schub, an = ((0, .10), (.25, .55), (1, 1)), ((0, .85), (.45, .50), (1, .12)), [('Motor_n', 60, 3)]
    for art, ort, sicht, laut in (('innen', None, 2, .62), ('aussen', (*MOTOR, 5), 1, .85)):
        e(f'motor_{art}_750', laut * .95, ('Motor_n', 750), ort, sicht, [('Motor_n', n750), ('Motor_Last', ((0, .8), (1, 1.15)))], an)
        for d, k, z in ((1500, n15, 'zug'), (1500, n15, 'schub'), (2600, n26, 'zug'), (2600, n26, 'schub'), (4000, n40, 'zug')):
            if art == 'aussen' and (d, z) == (2600, 'schub'): continue
            e(f'motor_{art}_{d}_{z}', laut * {1500: 1.0, 2600: 1.15, 4000: 1.3}[d], ('Motor_n', d), ort, sicht, [('Motor_n', k), *([('Motor_Last', zug if z == 'zug' else schub)] if d < 4000 else [('Motor_Last', ((0, .45), (1, 1)))])], an)
    e('lader', .16, ('Motor_n', 2600), (*MOTOR, 4), None, [('Lader', ((0, 0), (.25, .2), (1, 1))), ('Motor_n', ((900, 0), (1800, 1)))], an)
    # Fahrgeräusche
    e('rollen_innen', .95, None, None, 2, [('v_Rad', ((0, 0), (6, .07), (30, .28), (70, .62), (120, 1)))]); e('rollen_aussen', .9, None, (0, 0, .3, 6), 1, [('v_Rad', ((0, 0), (6, .06), (40, .40), (100, 1)))]); e('reifenprofil', .22, ('v_Rad', 60), None, None, [('v_Rad', ((0, 0), (10, .15), (50, .7), (100, 1)))])
    e('wind_innen', .8, None, None, 2, [('v_Fzg', ((35, 0), (70, .20), (110, .60), (160, 1)))]); e('wind_aussen', .5, None, (0, 0, 1.2, 6), 1, [('v_Fzg', ((35, 0), (80, .3), (160, 1)))]); e('naesse', .55, None, (0, 0, .3, 7), None, [('v_Rad', ((0, 0), (15, .15), (60, .8), (100, 1))), ('StreetCond', ((0, 0), (1, 1)))]); e('bremse', .28, None, (0, 0, .4, 5), None, [('Brems_Klang', ((0, 0), (.05, .15), (1, 1)))])
    e('regen_innen', 1.0, None, None, 2, [('Regen', ((0, 0), (.15, .35), (1, 1)))]); e('regen_aussen', .55, None, None, 1, [('Regen', ((0, 0), (1, 1)))])
    # Hilfsantriebe
    e('geblaese', .62, None, None, 2, [('Luefter_Klang', ((0, 0), (.14, .12), (.5, .42), (1, 1)))]); e('schiebetuer_lauf', .62, ('Schiebe_Klang', .9), (*SCHIEBE, 3.5), None, [('Schiebe_Klang', ((0, 0), (.1, .5), (.6, 1)))]); e('fensterheber', .42, None, (-.9, .8, .8, 2), None, (), [('Fenster_Laeuft', 1, 1)]); e('spiegelmotor', .30, None, (-1.0, 1.1, 1.1, 1.8), None, (), [('Spiegel_Laeuft', 1, 1)]); e('heckklappe_lauf', .60, None, (0, -2.5, 1.7, 3.5), None, (), [('Heck_Laeuft', 1, 1)]); e('hupe', .85, None, (0, 2.6, .6, 9), None, (), [('Hupe', 1, 1)])
    # Ereignisse: (Auslöser, Datei, Lautstärke, Ort, Hörort)
    for a, d, l, o, s in (('anlasser', 'anlasser', .9, (*MOTOR, 5), None), ('motor_an', 'motor_an', .9, (*MOTOR, 5), None), ('motor_aus', 'motor_aus', .9, (*MOTOR, 5), None), ('zuendung', 'zuendung', .8, None, 2), ('blink_an', 'blinker_an', .75, None, 2), ('blink_aus', 'blinker_aus', .75, None, 2), ('taste', 'taste', .8, None, 2), ('touch', 'touch', .8, None, 2), ('hebel', 'hebel', .8, None, 2), ('drehschalter', 'drehschalter', .8, None, 2), ('paddel', 'paddel', .8, None, 2), ('wahl', 'waehlhebel', .8, None, 2), ('wahl_p', 'parksperre', .9, None, 2), ('schalten', 'schalten', .8, None, 2),
        ('parkbremse', 'parkbremse_an', .75, (*HECK, 3), None), ('parkbremse_los', 'parkbremse_los', .7, (*HECK, 3), None), ('tuer_auf', 'tuer_auf', .9, (*FTL, 3), None), ('tuer_zu', 'tuer_zu', 1.0, (*FTL, 5), None), ('haube_auf', 'haube_auf', .8, (*HAUBE, 3), None), ('haube_zu', 'haube_zu', 1.0, (*HAUBE, 5), None), ('fach', 'fach', .8, None, 2), ('griff', 'griff', .8, (*FTL, 2), None), ('blende', 'blende', .8, None, 2), ('schiebe_entriegeln', 'schiebetuer_entriegeln', .85, (*SCHIEBE, 3), None), ('schiebe_offen', 'schiebetuer_offen', .85, (*SCHIEBE, 3), None), ('schiebe_zuziehen', 'schiebetuer_zuziehen', .8, (*SCHIEBE, 3), None), ('schiebe_zu', 'schiebetuer_zu', 1.0, (*SCHIEBE, 4), None), ('schiebe_piep', 'warnton', .55, (1.0, -.4, 1.6, 2), None),
        ('heck_auf', 'heckklappe_auf', .8, (*HECK, 3), None), ('heck_zu', 'heckklappe_zu', 1.0, (*HECK, 5), None), ('verriegeln', 'verriegeln', .8, None, None), ('entriegeln', 'entriegeln', .8, None, None), ('verriegelt', 'fehlton', .7, None, 2), ('gong', 'gong', .9, None, 2), ('haltewunsch', 'haltewunsch', .9, None, 2), ('hold', 'hinweis', .6, None, 2), ('sos', 'sos', .7, None, 2), ('waschen', 'waschen', .7, (0, 2.3, .8, 3), None), ('wischer_auf', 'wischer_auf', .9, None, 2), ('wischer_ab', 'wischer_ab', .9, None, 2), *([('funk', 'funk', .7, None, 2)] if IVU else [])): e(d, l, None, o, s, (), (), 'ev_' + a)
    e('', 1.0, None, None, 2, (), (), 'ev_ansage')   # Ansagen: die Datei nennt das Skript
    return q


def schreibe(ordner):
    """Alle Klänge als WAV (44,1 kHz, 16 Bit, mono) und sound.cfg"""
    os.makedirs(ordner, exist_ok=True); summe = 0
    for n, (f, spitze) in alle().items():
        x = f(); x = auf(x, spitze) if spitze else x; m = np.abs(x).max()
        if m > .98: x = x * .98 / m
        with wave.open(os.path.join(ordner, n + '.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        summe += len(x) / R
    with open(os.path.join(ordner, 'sound.cfg'), 'w', encoding='cp1252', newline='\r\n') as d: d.write('\n'.join(cfg()) + '\n')
    return len(alle()), summe


if __name__ == '__main__':
    import sys
    print('%d Klänge, %.1f s' % schreibe(sys.argv[1]))
