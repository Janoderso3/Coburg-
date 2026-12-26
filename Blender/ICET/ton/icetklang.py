"""Alle Geräusche des ICE T: Fahrmotoren mit Umrichter, Rollen und Fahrtwind, Türen, Neigetechnik, Bugklappen, Stromabnehmer, Pfeifen, Gong.
Alles gerechnet, keine Aufnahme.

    python icetklang.py [zielordner]          # Vorgabe: klaenge/ neben diesem Skript; braucht nur numpy

Schreibt WAV-Dateien (24 kHz, 16 Bit, mono), klang.json (Fahrgeräusch) und zusatz.json (einmalige Klänge). Einbetten mit BR193/ton/klang_glb.py,
abspielen mit Dosto/ton/zugklang.js. Die Zeiten passen zu den Animationen: Einstieg 3,0 s, Innentür 1,6 s, Stromabnehmer 4 s, Bugklappen mit
Kupplung 6 s, Wischer 2,4 s, Neigen 3 s.

Motorton: Der Ständerstrom eines Asynchronmotors pulst mit einem festen Vielfachen n der Motorfrequenz f. Damit der Stromrichter nicht zu oft schalten
muss, springt n beim Beschleunigen von 15 auf 9, 5, 3 und 1; hörbar sind dann vor allem (n-1) f, (n+1) f und 2 n f. So entsteht das Singen mit
Tonsprüngen. Unter 17 km/h pulst er mit fester Frequenz. Angenommen sind 0,54 Hz Motorfrequenz und 4,87 Hz Zahneingriff je km/h (Rad 890 mm,
Winkelgetriebe an der Kardanwelle) und die Umschaltpunkte; gemessen am Vorbild ist davon nichts."""
import json
import os
import sys
import wave
import numpy as np

sys.dont_write_bytecode = True; HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HIER, "..", "..", "Dosto", "ton"))
import zusatzklang as Z
from zusatzklang import SR, klang, zeit, band, buckel, rausch, kurve, schlag, ton, puls, stumpf

F_JE_KMH, ZAHN_JE_KMH, DREH_JE_KMH = .54, 4.87, .27
MUSTER = [(0, 9.0, 17), (15, 25.0, 33), (9, 44.0, 55), (5, 72.0, 90), (3, 118.0, 148), (1, 190.0, 999)]          # Pulse je Periode (0 = feste Pulsfrequenz), Bezug und Umschaltpunkt in km/h
RIEGEL = ((132, .70, .040), (264, .75, .030), (560, .55, .019), (1320, .24, .008)); GUMMI = ((78, .80, .065), (152, .80, .050), (300, .42, .030))


# ------------------------------------------------------------------ Fahrgeräusch
def linien(n):
    """Tonzeilen als Vielfache der Motorfrequenz mit Stärke."""
    if n == 1: return {6: 1.0, 12: .55, 18: .26, 24: .13, 30: .07, 2: .14, 4: .16}
    q = {n - 1: .62, n + 1: .70, 2 * n: 1.0, 2 * n - 2: .36, 2 * n + 2: .38, n + 3: .16, 3 * n - 1: .30, 3 * n + 1: .30, 4 * n: .24, 4 * n - 2: .12, 4 * n + 2: .12, 5 * n - 1: .10, 5 * n + 1: .10, 6: .18}
    if n > 3: q[n - 3] = .16
    return q


def koerper(f): return .22 + 1.0 * np.exp(-.5 * (np.log2(f / 430) / .95) ** 2) + .45 * np.exp(-.5 * (np.log2(f / 1250) / .55) ** 2)          # Gehäuse und Wagenboden strahlen mittlere Töne am besten ab


def motor(n, v, dauer=3.2):
    """Eine Motorschleife beim Bezug v (km/h); alle Zeilen gehen glatt in der Schleifenlänge auf."""
    m = int(dauer * SR); t = np.arange(m) / SR; raster = 1 / dauer; r = np.random.default_rng(411 + n); f = max(raster, round(F_JE_KMH * v / raster) * raster); v = f / F_JE_KMH; x = np.zeros(m); rund = lambda q: round(q / raster) * raster
    wog = lambda k, tiefe: 1 + tiefe * np.sin(2 * np.pi * (k * raster * t + r.random()))
    if n: L = {rund(k * f): a for k, a in linien(n).items()}
    else: p = rund(262.0); L = {rund(k * p + s * f): a * b for k, a in ((1, .75), (2, 1.0), (3, .35), (4, .30)) for s, b in (((-2, .55), (2, .55), (0, .25), (-4, .22), (4, .22)) if k % 2 else ((0, 1.0), (-1, .30), (1, .30), (-6, .16), (6, .16)))}
    for g, a in L.items(): x += a * koerper(g) * np.sin(2 * np.pi * (g * t + r.random())) * wog(1 + int(r.integers(4)), .18)
    x /= np.sqrt((x ** 2).mean()); z = rund(ZAHN_JE_KMH * v); d = rund(DREH_JE_KMH * v); s = min(1.0, (v / 110) ** .7); g = sum(a * np.sin(2 * np.pi * (k * z * t + r.random())) for k, a in ((1, .55), (2, .26), (3, .10)) if k * z < 5200) * (1 + .22 * np.sin(2 * np.pi * d * t)) * wog(2, .15)
    rau = rausch(m, lambda q: buckel(520, 1.0)(q) + .4 * buckel(1900, .7)(q), 90 + n); y = x + .62 * s * g + .30 * rau; return .098 * y / np.sqrt((y ** 2).mean()), v


def stand(dauer=5.0):
    """Stehender Zug: Trafobrummen (16,7-Hz-Netz), Lüfter der Stromrichter, Klimageräte auf dem Dach."""
    m = int(dauer * SR); t = np.arange(m) / SR; raster = 1 / dauer; q = lambda f: round(f / raster) * raster; y = .5 * rausch(m, lambda f: buckel(210, 1.0)(f) + .45 * buckel(950, .9)(f) + .12 * buckel(2900, .6)(f), 31); y += sum(a * np.sin(2 * np.pi * q(f) * t + k) for k, (f, a) in enumerate(((33.4, .20), (66.8, .24), (100.2, .20), (133.6, .12), (200.4, .07), (292, .12), (584, .06), (341, .08), (876, .03))))
    return .046 * y / np.sqrt((y ** 2).mean())


def fahrt(dauer=5.4):
    """Rollen und Fahrtwind bei 160 km/h."""
    m = int(dauer * SR); t = np.arange(m) / m; y = rausch(m, lambda f: buckel(75, .6)(f) + .75 * buckel(300, .8)(f) + .55 * buckel(1050, .85)(f) + .16 * buckel(3200, .7)(f), 32); return .165 * y * (1 + .05 * np.sin(2 * np.pi * 6 * t) + .05 * np.sin(2 * np.pi * 47 * t + 1))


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
@klang("neigen", .34, False, "wagen", "Neigezylinder: Ölpumpe und Ventile, 3 s; passend zu Neigen_links und Neigen_rechts")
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
    ziel = ziel or os.path.join(HIER, "klaenge"); os.makedirs(ziel, exist_ok=True); [os.remove(os.path.join(ziel, f)) for f in os.listdir(ziel) if f.endswith((".wav", ".json"))]; J = dict(hz_je_kmh=ZAHN_JE_KMH, motor_voll=13, motor=[], grund_stand="grund_stand.wav", grund_fahrt=dict(datei="grund_fahrt.wav", kmh=160), pfeifen=[])
    for n, v, bis in MUSTER: x, v = motor(n, v); f = f"motor_{n:02d}.wav" if n else "motor_anfahren.wav"; _wav(os.path.join(ziel, f), x); J["motor"].append(dict(datei=f, kmh=round(v, 6), bis=bis, **({} if n else dict(fest=True)))); print(f"{f:22s} Bezug {v:6.2f} km/h bis {bis}, Spitze {np.abs(x).max():.2f}")
    _wav(os.path.join(ziel, "grund_stand.wav"), stand()); _wav(os.path.join(ziel, "grund_fahrt.wav"), fahrt()); json.dump(J, open(os.path.join(ziel, "klang.json"), "w"), ensure_ascii=False, indent=1); aus = {}
    for name, q in Z.KLAENGE.items():
        if name in OHNE: continue
        s, p = Z.schreibe(os.path.join(ziel, q["datei"]), q["mache"](), q["schleife"]); aus[name] = {k: v for k, v in q.items() if k != "mache"} | dict(ort="wagen", dauer=round(s, 3)); print(f"{name:22s} {s:5.2f} s  Effektivwert {p:6.1f} dB")
    json.dump(dict(abtastrate=SR, klaenge=aus), open(os.path.join(ziel, "zusatz.json"), "w"), ensure_ascii=False, indent=1); print(len(aus), "Zusatzklänge,", len(J["motor"]) + 2, "Schleifen in", ziel, sum(os.path.getsize(os.path.join(ziel, f)) for f in os.listdir(ziel)) // 1024, "KiB")


if __name__ == "__main__": main(*sys.argv[1:])
