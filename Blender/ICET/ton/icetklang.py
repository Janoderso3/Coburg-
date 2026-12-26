"""Alle Geräusche des ICE T: Fahrmotoren mit Umrichter, Rollen und Fahrtwind, Türen, Neigetechnik, Bugklappen, Stromabnehmer, Pfeifen, Gong.
Alles gerechnet, keine Aufnahme.

    python icetklang.py [zielordner]          # Vorgabe: klaenge/ neben diesem Skript; braucht nur numpy

Schreibt WAV-Dateien (24 kHz, 16 Bit, mono), klang.json (Fahrgeräusch) und zusatz.json (einmalige Klänge). Einbetten mit BR193/ton/klang_glb.py,
abspielen mit icetklang.js. Die Zeiten passen zu den Animationen: Einstieg 3,0 s, Innentür 1,6 s, Stromabnehmer 4 s, Bugklappen mit
Kupplung 6 s, Wischer 2,4 s, Neigen 3 s.

Motorton: Der Umrichter wird Schaltflanke für Schaltflanke durchgerechnet. Aus den drei Strangspannungen folgt der Raumzeiger des Flusses, aus dessen
Quadrat die Kraft auf den Ständer, und die regt Eigenschwingungen des Gehäuses an. Unter 30 km/h pulst er mit fester Frequenz, danach 11-, 7-, 5- und
3-mal je Periode der Motorfrequenz und ab 130 km/h als Block: In jeder Stufe steigt der Ton mit dem Tempo und springt beim Umschalten zurück.
Je Stufe gibt es mehrere Schleifen, die im Gleichlauf liegen und ineinander übergehen; so bleiben die Eigenschwingungen fast stehen, während
der Ton steigt. Angenommen sind 0,54 Hz Motorfrequenz und 4,87 Hz Zahneingriff je km/h (Rad 890 mm, Winkelgetriebe an der Gelenkwelle), die
Pulsfrequenz, die Umschaltpunkte und die Eigenfrequenzen; gemessen am Vorbild ist davon nichts."""
import json
import os
import sys
import wave
import numpy as np

sys.dont_write_bytecode = True; HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HIER, "..", "..", "Dosto", "ton"))
import zusatzklang as Z
from zusatzklang import SR, klang, zeit, band, buckel, rausch, kurve, schlag, ton, puls, stumpf

F_JE_KMH, ZAHN_JE_KMH, DREH_JE_KMH, RAD_JE_KMH = .54, 4.87, .27, .0994          # Motor elektrisch, Zahneingriff, Motorwelle, Rad: Hz je km/h
F_PULS, F_VOLL = 262.0, 70.0          # feste Pulsfrequenz beim Anfahren; Motorfrequenz, ab der die volle Spannung anliegt (130 km/h)
STUFEN = [(0, 30, (1.5, 6, 12, 19, 27)), (11, 44, (31, 42)), (7, 69, (45, 55, 67)), (5, 96, (71, 92)), (3, 130, (99, 126)), (1, 999, (134, 168, 212))]          # Pulse je Periode (0 = feste Pulsfrequenz), Ende in km/h, Bezüge der Schleifen
GEHAEUSE = ((235, .22, .80), (560, .14, .90), (980, .12, .44), (1650, .11, .32), (2700, .11, .15))          # Eigenschwingungen: Hz, Dämpfung, Anteil
RIEGEL = ((132, .70, .040), (264, .75, .030), (560, .55, .019), (1320, .24, .008)); GUMMI = ((78, .80, .065), (152, .80, .050), (300, .42, .030))


# ------------------------------------------------------------------ Fahrgeräusch
def welle(x, saat, von, bis, stark):
    """Glatte Zufallswelle über die Schleife (x von 0 bis 1) mit ganzen Perioden von bis bis, Effektivwert stark."""
    r = np.random.default_rng(saat); k = np.arange(von, bis + 1); return stark * np.sqrt(2 / len(k)) * sum(np.sin(2 * np.pi * (q * x + r.random())) for q in k)


def strahlt(f):
    """Beschleunigung des Gehäuses je Kraft; tiefe Töne strahlt es schlecht ab, hohe dämpfen Schürze und Luft."""
    f = np.maximum(f, 1.0); return sum(w * f ** 2 / (m ** 2 - f ** 2 + 2j * d * m * f) for m, d, w in GEHAEUSE) * f ** 2 / (f ** 2 + 130 ** 2) / np.sqrt(1 + (f / 2300) ** 4)


def umrichter(n, perioden, laenge, grad, saat):
    """Klang der Ständerkraft einer Schleife mit so vielen Motorperioden; n Pulse je Periode, 0 = feste Pulsfrequenz."""
    m = laenge * 16; x = np.arange(m) / m; x = x + welle(x, saat, 1, 5, .00016); w = 2 * np.pi * perioden * x; d = np.exp(2j * np.pi / 3)
    if n == 1: S = [np.sign(np.cos(w - k * 2 * np.pi / 3)) for k in range(3)]
    else: drei = 2 / np.pi * np.arcsin(np.cos(n * w if n else 2 * np.pi * round(F_PULS * laenge / SR) * x)); S = [np.where(grad * 1.12 * (np.cos(w - k * 2 * np.pi / 3) - .16 * np.cos(3 * w)) > drei, 1.0, -1.0) for k in range(3)]
    U = np.fft.fft((S[0] + S[1] * d + S[2] * d * d) / 3); k = np.fft.fftfreq(m, 1 / m); k[0] = 1; U = U / (1j * k); U[0] = 0; p = np.fft.ifft(U); p /= np.sqrt((np.abs(p) ** 2).mean()); q = p * p
    K = np.fft.rfft(.8 * np.abs(p) ** 2 + .6 * q.real)[:laenge // 2 + 1] / 16; K[0] = 0; return np.fft.irfft(K * strahlt(np.arange(len(K)) * SR / laenge), laenge)


PEGEL_MOTOR = ((0, .42), (6, .62), (12, .80), (20, .95), (30, 1.0), (60, 1.0), (96, .95), (130, .84), (170, .62), (230, .50)); PEGEL_ZAHN = ((0, 0), (20, .04), (40, .13), (70, .28), (100, .42), (130, .52), (170, .66), (230, .80))
def pegel(tab, v): return float(np.interp(v, *zip(*tab)))


def motor(i, dauer=3.0):
    """Alle Schleifen einer Stufe: gleiche Strecke, gleiche Phasen, darum im Gleichlauf überblendbar. Rückgabe [(Klang, km/h)]."""
    n, bis, V = STUFEN[i]; per = 6 * round(dauer * F_JE_KMH * float(np.sqrt(V[0] * V[-1])) / 6); roh = []
    for v in V:
        if n: laenge = round(SR * per / (F_JE_KMH * v)); p = per
        else: laenge = round(SR * 2.6 / 24) * 24; p = max(3, round((F_JE_KMH * v + 1.1) * laenge / SR))
        v = v if not n else p * SR / (laenge * F_JE_KMH); roh.append((umrichter(n, p, laenge, min(1.0, F_JE_KMH * v / F_VOLL + .06), 411 + n), v, p, laenge))
    eff = [np.sqrt((y ** 2).mean()) for y, *_ in roh]; mitte = float(np.exp(np.mean(np.log(eff)))); aus = []
    for (y, v, p, laenge), e in zip(roh, eff):
        x = np.arange(laenge) / laenge; y = y / e * float(np.clip(e / mitte, .8, 1.25) if n else 1) * pegel(PEGEL_MOTOR, v); y *= 1 + welle(x, 5 + n, 1, 14, .09) + welle(x, 6 + n, 20, 70, .07)
        z = round(p * ZAHN_JE_KMH / F_JE_KMH); wo = x + welle(x, 411 + n, 1, 5, .00016); zahn = sum(a * np.sin(2 * np.pi * (k * z * wo + .37 * k * k)) * (abs(strahlt(np.array([k * z * SR / laenge]))[0]) + .35) for k, a in ((1, 1.0), (2, .42), (3, .16), (4, .07)) if k * z * SR / laenge < 7000)
        zahn *= 1 + .20 * np.sin(2 * np.pi * round(p * DREH_JE_KMH / F_JE_KMH) * x) + .22 * np.sin(2 * np.pi * round(p * RAD_JE_KMH / F_JE_KMH) * x + 1) + welle(x, 7 + n, 1, 9, .12); y = y + pegel(PEGEL_ZAHN, v) * zahn / np.sqrt((zahn ** 2).mean())
        y = y + (.20 + .12 * min(1, v / 100)) * rausch(laenge, terz((60, -8), (150, 0), (700, 0), (1500, -8), (4000, -24), (9000, -44)), 90 + n + int(v)) * (1 + welle(x, 8 + n, 2, 40, .15)); aus.append((.115 * y, v))
    return aus


def terz(*punkte):
    """Spektrum aus Terzpegeln: (Hz, dB) …, dazwischen gerade Linien über der logarithmischen Achse."""
    f, p = zip(*punkte); return lambda q: 10 ** (np.interp(np.log2(q), np.log2(f), p) / 20) / np.sqrt(q)


def stand(dauer=6.0):
    """Stehender Zug: Trafobrummen (16,7-Hz-Netz), Lüfter der Stromrichter, Klimageräte auf dem Dach."""
    m = int(dauer * SR); x = np.arange(m) / m; t = x * dauer; y = .9 * rausch(m, terz((40, -6), (120, 0), (400, 0), (900, -7), (2000, -16), (6000, -34)), 31) * (1 + welle(x, 1, 1, 9, .07)); y += sum(a * np.sin(2 * np.pi * round(f * dauer) / dauer * t + k) * (1 + welle(x, 60 + k, 1, 6, .15)) for k, (f, a) in enumerate(((33.33, .14), (66.67, .22), (100, .30), (133.3, .16), (200, .12), (300, .07), (292, .16), (584, .09), (341, .10), (682, .05))))
    return .042 * y / np.sqrt((y ** 2).mean())


def netz(dauer=3.0):
    """Netzstromrichter und Trafo unter Last: fester Ton, der im Takt der Leistung mit 33,3 Hz pulst."""
    m = int(dauer * SR); x = np.arange(m) / m; t = x * dauer; y = sum(a * np.cos(2 * np.pi * h * 1100 / 3 * t + h * h) * (1 + .75 * np.cos(2 * np.pi * 100 / 3 * t + .6 * h)) for h, a in ((1, 1.0), (2, .55), (3, .20), (4, .12), (6, .05))) + sum(a * np.sin(2 * np.pi * f * t + f) for f, a in ((100 / 3, .3), (200 / 3, .5), (100, .6), (200, .3), (300, .22))); y *= 1 + welle(x, 77, 1, 12, .08)
    return .040 * y / np.sqrt((y ** 2).mean())


def fahrt(dauer=7.0):
    """Fahrtwind bei 160 km/h."""
    m = int(dauer * SR); x = np.arange(m) / m; y = rausch(m, terz((30, -6), (70, 0), (250, 0), (700, -5), (1600, -12), (4000, -24), (9000, -44)), 32); return .078 * y * (1 + welle(x, 2, 1, 12, .10) + welle(x, 3, 20, 70, .05))


@klang("rollen_wagen", .48, True, "wagen", "Rollen der Räder bei 100 km/h, mit dem Tempo lauter und heller")
def rollen_wagen():
    m = int(9.0 * SR); x = np.arange(m) / m; rad = round(9.94 * 9) ; y = rausch(m, terz((40, -7), (90, -2), (250, 0), (900, 0), (1800, -6), (3500, -15), (9000, -38)), 33) * (1 + welle(x, 8, 2, 30, .13))
    for k in range(5): y += .30 * rausch(m, terz((90, -9), (240, 0), (800, 0), (1700, -9), (5000, -30)), 34 + k) * np.clip(np.cos(2 * np.pi * ((rad + k - 2) * x + .21 * k)), 0, 1) ** 3          # jedes Rad ist ein wenig unrund
    y += sum(w * rausch(m, buckel(f, .035), 45 + i) * (1 + welle(x, 70 + i, 3, 40, .35)) for i, (f, w) in enumerate(((46.3, .34), (92.6, .16), (535, .15), (1120, .10), (1930, .045))))          # Schwellen, singende Radscheiben
    return .052 * y / np.sqrt((y ** 2).mean())


@klang("innenraum", .13, True, "wagen", "Lüftung im Fahrgastraum")
def innenraum():
    m = int(6.0 * SR); x = np.arange(m) / m; y = rausch(m, terz((40, -4), (120, 0), (350, -1), (900, -9), (2000, -19), (6000, -38)), 36) * (1 + welle(x, 9, 1, 10, .05)) + .10 * np.sin(2 * np.pi * 600 * x) + .06 * np.sin(2 * np.pi * 1752 * x); return .024 * y / np.sqrt((y ** 2).mean())


# ------------------------------------------------------------------ Türen
def _laufen(n, a, b, saat):
    m = (a + b) / 2; h = kurve(n, (a, 0), (a + .25, .7), (m, 1), (b - .40, .65), (b, 0)); f = 96 + 38 * kurve(n, (a, 0), (m, 1), (b, .1)); return h * (rausch(n, lambda q: band(120, 700, 1.6)(q) + .28 * buckel(1700, .35)(q), saat) * .105 + ton(n, f, (1, .055), (2, .04), (3, .02), (6, .012)))


@klang("tuer_auf", .62, False, "wagen", "ein Einstieg geht auf: entriegeln, ausschwenken, schieben; die Trittstufe fährt mit aus; passend zu W<n>_Tuer_<L|R>…_auf")
def tuer_auf():
    n = len(zeit(3.35)); return .46 * schlag(n, .05, *RIEGEL) + .30 * schlag(n, .38, *RIEGEL) + rausch(n, band(1200, 7000, 1.4), 41) * kurve(n, (.36, 0), (.40, .15), (.75, .085), (1.2, .012), (1.6, 0)) + _laufen(n, .42, 2.98, 42) + .30 * schlag(n, .90, *GUMMI) + .36 * schlag(n, 2.98, *GUMMI)


@klang("tuer_zu", .66, False, "wagen", "ein Einstieg geht zu, passend zur rückwärts gespielten Animation")
def tuer_zu():
    n = len(zeit(3.55)); return _laufen(n, .04, 2.55, 43) + .30 * schlag(n, 2.10, *GUMMI) + .80 * schlag(n, 2.60, *GUMMI) + .55 * schlag(n, 2.93, *RIEGEL) + .28 * schlag(n, 3.02, *RIEGEL) + rausch(n, band(1300, 6500, 1.4), 44) * kurve(n, (2.90, 0), (2.94, .085), (3.12, .022), (3.4, 0))


@klang("tuer_warnton", .30, False, "wagen", "vor dem Schließen der Einstiege, 1,5 s; danach tuer_zu")
def tuer_warnton():
    n = len(zeit(1.62)); return ton(n, 1480., (1, 1.), (2, .16), (3, .07)) * sum(puls(n, .02 + i * .25, .13) for i in range(6))


@klang("tuer_freigabe", .26, False, "wagen", "zwei tiefe Töne, wenn die Einstiege aufgehen")
def tuer_freigabe():
    n = len(zeit(1.3)); return sum(ton(n, f, (1, 1.), (2, .14), (3, .05)) * puls(n, .02 + i * .42, .38, .02) * np.exp(-np.maximum(np.arange(n) / SR - .02 - i * .42, 0) / .24) for i, f in enumerate((988., 740., 988.)))


# ------------------------------------------------------------------ Neigetechnik, Bug, Wischer
@klang("neigen", .24, False, "wagen", "Neigezylinder: Ölpumpe und Ventile, 3 s; passend zu Neigen_links und Neigen_rechts")
def neigen():
    n = len(zeit(3.1)); h = kurve(n, (.02, 0), (.30, 1), (2.2, .85), (2.9, .15), (3.05, 0)); f = 148 + 26 * kurve(n, (0, 0), (.6, 1), (2.2, .9), (3.0, .2)); return h * (ton(n, f, (1, .10), (2, .09), (3, .05), (5, .028), (7, .02)) + rausch(n, lambda q: buckel(420, .8)(q) + .4 * buckel(2300, .6)(q), 45) * .10) + .20 * schlag(n, .04, (190, .7, .03), (610, .4, .014)) + .16 * schlag(n, 2.95, (150, .8, .04), (420, .4, .02))


@klang("kupplung", .60, False, "wagen", "Bugklappen schwenken nach innen, die Kupplung fährt aus, zuletzt der Kontaktkasten; 6 s, passend zu Kupplung_vorn und Kupplung_hinten")
def kupplung():
    n = len(zeit(6.4)); lauf = lambda a, b, s, st: kurve(n, (a, 0), (a + .15, 1), (b - .2, .9), (b, 0)) * (rausch(n, lambda q: band(160, 900, 1.5)(q) + .3 * buckel(2000, .4)(q), s) * .10 + ton(n, 122., (1, .05), (2, .05), (3, .02))) * st
    return .44 * schlag(n, .04, *RIEGEL) + lauf(.06, 3.0, 46, .8) + rausch(n, band(1300, 6800, 1.3), 47) * kurve(n, (.05, 0), (.1, .10), (.7, .03), (2.9, .016), (3.2, 0)) + .42 * schlag(n, 3.02, (92, .9, .07), (210, .6, .045), (600, .25, .02)) + lauf(3.05, 5.0, 48, 1.0) + .72 * schlag(n, 5.0, (104, .8, .08), (228, .9, .06), (590, .6, .032), (1450, .24, .012)) + lauf(5.05, 5.95, 49, .55) + .34 * schlag(n, 5.98, *RIEGEL)


@klang("wischer", .22, False, "wagen", "ein Hin und Her des Scheibenwischers, passend zu Wischer_vorn und Wischer_hinten")
def wischer():
    n = len(zeit(2.4)); h = kurve(n, (.10, 0), (.50, 1), (1.05, .3), (1.18, .05), (1.36, .3), (1.86, 1), (2.24, .15), (2.35, 0)); return h * rausch(n, band(450, 3300, 1.3), 50) * .11 + .05 * h * ton(n, 86., (1, 1.), (2, .5), (4, .2)) + .10 * schlag(n, 1.17, (130, .7, .03), (400, .3, .014))


# ------------------------------------------------------------------ Pfeifen, Gong
def _pfeife(f0, dauer=1.9):
    """Zwei Makrofone einer Stimmung, um ein Haar verstimmt: Membran mit vielen Obertönen, kurzer Einschwinger, Rauschen der Luft."""
    m = int(dauer * SR); t = np.arange(m) / SR; y = np.zeros(m)
    for ab, st in ((1.0, 1.0), (1.0065, .55)):
        f = f0 * ab * (1 - .03 * np.exp(-t / .05)) * (1 + .001 * np.sin(2 * np.pi * 4.7 * t + ab * 9)); w = 2 * np.pi * np.cumsum(f) / SR
        for k in range(1, int(9000 / f0)): fk = k * f0; H = (1 / (1 + (fk / 2300) ** 2)) * (1 + 1.1 * np.exp(-((fk - 1050) / 480) ** 2)) * (.6 if k == 1 else 1); y += st * H / k ** .55 * np.sin(k * w + 1.7 * k * k * .17 + ab * 40) * (1 - np.exp(-t / (.014 + .02 / k)))
    return (y / np.abs(y).max() + .018 * rausch(m, band(700, 5000), 51)) * np.minimum(1, t / .02) * np.where(t > dauer - .30, np.exp(-(t - dauer + .30) / .07), 1)


@klang("pfeife_tief", .80, False, "wagen", "tiefe Signalpfeife am führenden Endwagen, 370 Hz (Tonhöhe nach EN 15153-2)")
def pfeife_tief(): return _pfeife(370)


@klang("pfeife_hoch", .80, False, "wagen", "hohe Signalpfeife am führenden Endwagen, 660 Hz (Tonhöhe nach EN 15153-2)")
def pfeife_hoch(): return _pfeife(660)


@klang("gong", .42, False, "wagen", "eigener Ansagegong, drei aufsteigende Töne")
def gong():
    n = len(zeit(3.1)); g = lambda t0, f: schlag(n, t0, (f, .50, .70), (2 * f, .14, .36), (3.01 * f, .06, .16), (4.1 * f, .025, .07)); return (g(.02, 392.0) + g(.42, 523.25) + g(.82, 659.26)) * kurve(n, (0, 1), (2.7, 1), (3.08, 0))


# ------------------------------------------------------------------ Ausgabe
OHNE = ("tuer_lok_auf", "tuer_lok_zu")          # gibt es am Triebzug nicht


def _wav(pfad, x): d = (np.clip(x, -1, 1) * 32767 + np.random.default_rng(1).uniform(-.5, .5, len(x))).round().astype("<i2"); w = wave.open(pfad, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes()); w.close()


def main(ziel=None):
    ziel = ziel or os.path.join(HIER, "klaenge"); os.makedirs(ziel, exist_ok=True); [os.remove(os.path.join(ziel, f)) for f in os.listdir(ziel) if f.endswith((".wav", ".json"))]; J = dict(hz_je_kmh=ZAHN_JE_KMH, motor=[], grund_stand="grund_stand.wav", grund_fahrt=dict(datei="grund_fahrt.wav", kmh=160), netz="netz.wav", pfeifen=[])
    for i, (n, bis, _) in enumerate(STUFEN):
        for k, (x, v) in enumerate(motor(i)): f = f"motor_{n:02d}{'abcde'[k]}.wav" if n else f"motor_an{'abcde'[k]}.wav"; _wav(os.path.join(ziel, f), x); J["motor"].append(dict(datei=f, kmh=round(v, 6), stufe=i, bis=bis, **({} if n else dict(fest=True)))); print(f"{f:16s} Bezug {v:6.2f} km/h, {len(x) / SR:4.2f} s, Effektivwert {np.sqrt((x ** 2).mean()):.3f}, Spitze {np.abs(x).max():.2f}")
    for f, x in (("grund_stand.wav", stand()), ("grund_fahrt.wav", fahrt()), ("netz.wav", netz())): _wav(os.path.join(ziel, f), x)
    json.dump(J, open(os.path.join(ziel, "klang.json"), "w"), ensure_ascii=False, indent=1); aus = {}
    for name, q in Z.KLAENGE.items():
        if name in OHNE: continue
        s, p = Z.schreibe(os.path.join(ziel, q["datei"]), q["mache"](), q["schleife"]); aus[name] = {k: v for k, v in q.items() if k != "mache"} | dict(ort="wagen", dauer=round(s, 3)); print(f"{name:22s} {s:5.2f} s  Effektivwert {p:6.1f} dB")
    json.dump(dict(abtastrate=SR, klaenge=aus), open(os.path.join(ziel, "zusatz.json"), "w"), ensure_ascii=False, indent=1); print(len(aus), "Zusatzklänge,", len(J["motor"]) + 3, "Schleifen in", ziel, sum(os.path.getsize(os.path.join(ziel, f)) for f in os.listdir(ziel)) // 1024, "KiB")


if __name__ == "__main__": main(*sys.argv[1:])
