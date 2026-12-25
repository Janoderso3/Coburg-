"""Zusatzklänge für den RE 19: Türen, Bremsen, Stromabnehmer, Hauptschalter, Rollen der Wagen, Schienenstoß, Gong. Alles gerechnet, keine Aufnahme.

    python zusatzklang.py [zielordner]          # Vorgabe: klaenge/ neben diesem Skript; braucht nur numpy

Schreibt WAV-Dateien (24 kHz, 16 Bit, mono) und zusatz.json mit Pegel, Schleife, Ort und Zweck. klang_glb.py (BR193/ton) bettet sie in die GLB ein,
zugklang.js spielt sie ab. Die Zeiten passen zu den Animationen: Einstieg 2,4 s, Lokführertür 1,8 s, Stromabnehmer 4 s, Innentür 1,6 s, Wischer 2,2 s.
Die Töne sind den Vorbildern nachempfunden, aber nicht dort gemessen."""
import json
import math
import os
import sys
import wave
import numpy as np

SR = 24000
KLAENGE = {}


def klang(datei, pegel, schleife, ort, wozu):
    def merke(f): KLAENGE[f.__name__] = dict(datei=datei + ".wav", pegel=pegel, schleife=schleife, ort=ort, wozu=wozu, mache=f); return f
    return merke


# ------------------------------------------------------------------ Bausteine
def zeit(s): return np.arange(int(round(s * SR))) / SR


def band(unten, oben, steil=2.0): return lambda f: 1 / np.sqrt((1 + (unten / f) ** (2 * steil)) * (1 + (f / oben) ** (2 * steil)))


def buckel(mitte, breite): return lambda f: np.exp(-.5 * (np.log2(f / mitte) / breite) ** 2)


def rausch(n, form, saat):
    """Rauschen mit gegebenem Spektrum, Effektivwert 1; über die Länge n periodisch, darum ohne Naht als Schleife."""
    r = np.random.default_rng(saat); f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1; z = (r.normal(size=len(f)) + 1j * r.normal(size=len(f))) * form(f) * (f > 28); z[0] = 0; x = np.fft.irfft(z, n); return x / np.sqrt((x ** 2).mean())


def kurve(n, *punkte):
    """Hüllkurve durch (Zeit, Wert), Ecken über 24 ms gerundet."""
    t, w = zip(*punkte); y = np.interp(np.arange(n) / SR, t, w); k = np.hanning(int(.024 * SR) | 1); return np.convolve(np.pad(y, len(k) // 2, mode="edge"), k / k.sum(), "valid")


def schlag(n, t0, *moden):
    """Anschlag: abklingende Eigenschwingungen (Hz, Stärke, Abklingzeit in s), weich angesetzt."""
    t = np.arange(n) / SR - t0; an = np.clip(t / .0018, 0, 1) ** 2 * (3 - 2 * np.clip(t / .0018, 0, 1)); p = np.maximum(t, 0); return an * sum(a * np.exp(-p / d) * np.sin(2 * np.pi * f * p) for f, a, d in moden)


def ton(n, f, *ober):
    """Ton mit (auch gleitender) Frequenz f und Obertönen (Vielfaches, Stärke)."""
    w = 2 * np.pi * np.cumsum(np.broadcast_to(f, n)) / SR; return sum(a * np.sin(k * w) for k, a in ober)


def puls(n, t0, dauer, flanke=.006): t = np.arange(n) / SR - t0; g = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); return g(t / flanke) * g((dauer - t) / flanke)


def stumpf(x, oben):
    """Tiefpass ohne Phasendrehung."""
    f = np.fft.rfftfreq(2 * len(x), 1 / SR); return np.fft.irfft(np.fft.rfft(x, 2 * len(x)) / np.sqrt(1 + (f / oben) ** 6), 2 * len(x))[:len(x)]


# ------------------------------------------------------------------ Einstiege
RIEGEL = ((118, .60, .045), (236, .80, .034), (505, .62, .021), (1240, .26, .009)); GUMMI = ((84, .75, .060), (166, .85, .046), (322, .50, .030))


@klang("tuer_warnton", .34, False, "wagen", "vor dem Schließen der Einstiege, 1,5 s; danach tuer_zu")
def tuer_warnton():
    n = len(zeit(1.62)); return ton(n, 1900., (1, 1.), (2, .10), (3, .05)) * sum(puls(n, .02 + i / 8, .064) for i in range(12))


@klang("tuer_freigabe", .26, False, "wagen", "zwei ruhige Töne, wenn die Einstiege aufgehen")
def tuer_freigabe():
    n = len(zeit(1.5)); return sum(ton(n, f, (1, 1.), (2, .12)) * puls(n, .02 + i * .36, .30, .02) * np.exp(-np.maximum(np.arange(n) / SR - .02 - i * .36, 0) / .22) for i, f in enumerate((1760., 1320., 1760., 1320.)))


def _laufen(n, a, b, saat):
    m = (a + b) / 2; h = kurve(n, (a, 0), (a + .22, .75), (m, 1), (b - .35, .7), (b, 0)); f = 118 + 46 * kurve(n, (a, 0), (m, 1), (b, .1)); return h * (rausch(n, lambda q: band(130, 780, 1.6)(q) + .35 * buckel(1500, .35)(q), saat) * .115 + ton(n, f, (1, .05), (2, .035), (3, .02), (5, .008)))


@klang("tuer_auf", .62, False, "wagen", "ein Einstieg geht auf, passend zu W<n>_Tuer_<L|R><1|2>_auf")
def tuer_auf():
    n = len(zeit(2.75)); return .50 * schlag(n, .03, *RIEGEL) + rausch(n, band(1100, 7000, 1.4), 1) * kurve(n, (.03, 0), (.06, .13), (.35, .075), (.9, .014), (1.3, 0)) + _laufen(n, .22, 2.36, 2) + .34 * schlag(n, 2.36, *GUMMI)


@klang("tuer_zu", .66, False, "wagen", "ein Einstieg geht zu, passend zur rückwärts gespielten Türanimation")
def tuer_zu():
    n = len(zeit(2.95)); return _laufen(n, .05, 2.26, 3) + .72 * schlag(n, 2.27, *GUMMI) + .52 * schlag(n, 2.42, *RIEGEL) + .30 * schlag(n, 2.50, *RIEGEL) + rausch(n, band(1300, 6500, 1.4), 4) * kurve(n, (2.42, 0), (2.46, .075), (2.62, .022), (2.85, 0))


@klang("innentuer", .34, False, "wagen", "Innentür gleitet, passend zu W<n>_Innentuer_..._auf")
def innentuer():
    n = len(zeit(1.85)); return .16 * schlag(n, .03, (180, .8, .02), (640, .4, .01)) + rausch(n, lambda q: band(180, 900, 1.4)(q) + .3 * buckel(2100, .4)(q), 5) * kurve(n, (.05, 0), (.3, .085), (.9, .10), (1.35, .05), (1.55, 0)) + .30 * schlag(n, 1.56, (88, .9, .05), (190, .5, .03), (520, .16, .014))


# ------------------------------------------------------------------ Bremse, Lauf
@klang("bremse_loesen", .60, False, "wagen", "Druckluft entweicht beim Lösen der Bremse vor der Abfahrt")
def bremse_loesen():
    n = len(zeit(3.1)); t = zeit(3.1); h = kurve(n, (.02, 0), (.07, 1), (.35, .82), (3.0, .82), (3.08, 0)) * np.exp(-np.maximum(t - .3, 0) / .62); return h * (rausch(n, lambda q: band(900, 6200, 1.2)(q) + .5 * buckel(2600, .5)(q), 6) * .20 + rausch(n, band(160, 700, 1.4), 7) * .07) + .22 * schlag(n, .16, (118, .8, .06), (290, .5, .035), (760, .2, .016))


@klang("bremse_anlegen", .42, False, "wagen", "kurzes Zischen, wenn die Bremse anlegt")
def bremse_anlegen():
    n = len(zeit(1.7)); t = zeit(1.7); return rausch(n, band(600, 4200, 1.3), 8) * kurve(n, (.02, 0), (.10, 1), (.5, .8), (1.55, .8), (1.68, 0)) * np.exp(-np.maximum(t - .25, 0) / .36) * .17 + .16 * schlag(n, .20, (84, .9, .07), (205, .5, .04))


@klang("bremse_reiben", .34, True, "wagen", "Schleife: Bremsbeläge auf den Scheiben, laut mit Tempo mal Bremskraft")
def bremse_reiben(): n = len(zeit(3.2)); return rausch(n, lambda q: band(260, 1500, 2.2)(q) * (1 + .7 * buckel(900, .3)(q)), 9) * .17 * (1 + .10 * np.sin(2 * np.pi * 19 * np.arange(n) / n))


@klang("bremse_quietschen", .24, False, "wagen", "leises Singen der Scheiben auf den letzten Metern (unter 14 km/h)")
def bremse_quietschen():
    n = len(zeit(3.4)); f = 1980 - 170 * kurve(n, (0, 0), (2.6, .7), (3.4, 1)); w = 1 + .28 * stumpf(rausch(n, band(30, 60), 10), 14) ; return kurve(n, (.03, 0), (.7, .55), (1.8, 1), (2.8, .7), (3.3, 0)) * (ton(n, f, (1, .5), (2.003, .16), (3.01, .05)) * np.clip(w, .5, 1.5) + ton(n, f * 1.342, (1, .16)) + rausch(n, buckel(2000, .30), 11) * .07)


@klang("rollen_wagen", .60, True, "wagen", "Schleife: Rollen der Drehgestelle bei 100 km/h; Pegel mit (v/100)^1,6, Rate mit (v/100)^0,3")
def rollen_wagen():
    n = len(zeit(4.8)); t = np.arange(n) / n; x = rausch(n, lambda q: 1.0 * buckel(68, .55)(q) + .62 * buckel(240, .7)(q) + .30 * buckel(850, .75)(q) + .07 * buckel(2400, .7)(q), 12); return .20 * x * (1 + .04 * np.sin(2 * np.pi * 46 * t) + .05 * np.sin(2 * np.pi * 7 * t + 1))


@klang("innenraum", .40, True, "wagen", "Schleife: Lüftung im Fahrgastraum, nur drinnen zu hören")
def innenraum():
    n = len(zeit(5.0)); w = 2 * np.pi * np.arange(n) / SR; return rausch(n, lambda q: buckel(180, 1.1)(q) + .35 * buckel(900, .9)(q), 13) * .13 + .016 * np.sin(100 * w) + .010 * np.sin(200 * w + 1) + .005 * np.sin(300 * w)


@klang("schienenstoss", .70, False, "wagen", "eine Achse läuft über eine Weiche oder einen Isolierstoß")
def schienenstoss():
    n = len(zeit(.42)); return stumpf(.85 * schlag(n, .012, (62, .45, .055), (124, .72, .050), (248, .95, .036), (530, .60, .020), (1180, .20, .009)) + rausch(n, band(250, 1500, 2.0), 14) * kurve(n, (.006, 0), (.030, .11), (.08, .025), (.20, 0)), 2600)


@klang("wischer", .22, False, "wagen", "ein Hin und Her des Scheibenwischers, passend zur Animation Wischer_Steuerwagen")
def wischer():
    n = len(zeit(2.2)); h = kurve(n, (.10, 0), (.45, 1), (.95, .3), (1.08, .05), (1.25, .3), (1.70, 1), (2.05, .15), (2.15, 0)); return h * rausch(n, band(500, 3600, 1.3), 15) * .11 + .05 * h * ton(n, 92., (1, 1.), (2, .5), (4, .2)) + .10 * schlag(n, 1.07, (140, .7, .03), (420, .3, .014))


@klang("gong", .42, False, "wagen", "eigener Ansagegong, zwei Töne")
def gong():
    n = len(zeit(2.6)); g = lambda t0, f: schlag(n, t0, (f, .55, .62), (2 * f, .16, .34), (3.01 * f, .07, .16), (4.1 * f, .03, .07)); return (g(.02, 659.26) + g(.52, 523.25)) * kurve(n, (0, 1), (2.2, 1), (2.58, 0))


# ------------------------------------------------------------------ Lok
@klang("stromabnehmer_heben", .56, False, "lok", "Luft in den Antrieb, nach 4 s legt sich die Wippe an den Draht")
def stromabnehmer_heben():
    n = len(zeit(4.9)); return .34 * schlag(n, .03, (165, .8, .035), (420, .5, .022), (1100, .22, .010)) + rausch(n, band(1500, 7600, 1.3), 16) * kurve(n, (.03, 0), (.08, .11), (.6, .055), (3.4, .040), (3.95, .012), (4.2, 0)) + rausch(n, band(200, 900, 1.3), 17) * kurve(n, (.3, 0), (.9, .030), (3.6, .030), (4.0, 0)) + .60 * schlag(n, 4.0, (150, .8, .045), (395, .62, .034), (1020, .38, .022), (2250, .16, .012)) + .25 * schlag(n, 4.09, (150, .8, .04), (395, .5, .03), (1020, .3, .02)) + rausch(n, band(1800, 6500, 1.2), 18) * kurve(n, (4.00, 0), (4.015, .10), (4.06, .02), (4.14, 0))


@klang("stromabnehmer_senken", .56, False, "lok", "Luft entweicht, nach 4 s liegt der Stromabnehmer auf")
def stromabnehmer_senken():
    n = len(zeit(4.7)); return rausch(n, band(1100, 6400, 1.3), 19) * kurve(n, (.02, 0), (.06, .19), (.5, .10), (1.6, .03), (3.6, .012), (4.0, 0)) + rausch(n, band(200, 900, 1.3), 20) * kurve(n, (.2, 0), (.8, .032), (3.6, .028), (3.95, 0)) + .72 * schlag(n, 3.97, (108, .9, .070), (255, .62, .045), (690, .26, .020)) + .26 * schlag(n, 4.13, (108, .9, .06), (255, .6, .04))


@klang("hauptschalter", .72, False, "lok", "dumpfer Schlag des Hauptschalters auf dem Dach")
def hauptschalter(): n = len(zeit(.75)); return .9 * schlag(n, .02, (96, .55, .070), (212, .95, .052), (540, .80, .030), (1380, .38, .012)) + rausch(n, band(300, 3000, 1.3), 21) * kurve(n, (.015, 0), (.03, .09), (.09, .015), (.2, 0))


@klang("tuer_lok_auf", .50, False, "lok", "Klinke und Tür zum Führerstand, passend zu Tuer_<L|R><1|2>_auf")
def tuer_lok_auf(): n = len(zeit(1.5)); return .42 * schlag(n, .03, (240, .8, .022), (690, .5, .013), (1700, .18, .006)) + .34 * schlag(n, .19, (170, .8, .03), (480, .4, .018)) + rausch(n, band(200, 1100, 1.4), 22) * kurve(n, (.2, 0), (.5, .040), (1.0, .028), (1.4, 0))


@klang("tuer_lok_zu", .72, False, "lok", "Führerstandstür fällt nach 1,8 s ins Schloss")
def tuer_lok_zu(): n = len(zeit(2.5)); return rausch(n, band(200, 1100, 1.4), 23) * kurve(n, (.05, 0), (.6, .030), (1.5, .045), (1.8, 0)) + .95 * schlag(n, 1.80, (84, .60, .070), (168, .95, .055), (352, .75, .036), (840, .32, .015)) + .36 * schlag(n, 1.86, (240, .8, .024), (690, .5, .013))


@klang("schalter", .40, False, "lok", "Hebel oder Taster am Pult rastet ein")
def schalter(): n = len(zeit(.16)); return .8 * schlag(n, .006, (310, .6, .014), (980, .5, .008), (2300, .25, .004)) + .35 * schlag(n, .038, (420, .5, .010), (1300, .3, .006))


# ------------------------------------------------------------------ Ausgabe
def schreibe(pfad, x, schleife):
    x = x - x.mean()
    if not schleife: k = int(.004 * SR); r = np.sin(np.linspace(0, np.pi / 2, k)) ** 2; x[:k] *= r; k = int(.030 * SR); r = np.sin(np.linspace(np.pi / 2, 0, k)) ** 2; x[-k:] *= r
    s = np.abs(x).max(); x = x / s * .8; d = (x * 32767 + np.random.default_rng(1).uniform(-.5, .5, len(x))).round().astype("<i2")
    with wave.open(pfad, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
    return len(x) / SR, 20 * math.log10(np.sqrt((x ** 2).mean()))


def main(ziel=None):
    ziel = ziel or os.path.join(os.path.dirname(os.path.abspath(__file__)), "klaenge"); os.makedirs(ziel, exist_ok=True); aus = {}
    for name, q in KLAENGE.items(): s, p = schreibe(os.path.join(ziel, q["datei"]), q["mache"](), q["schleife"]); aus[name] = {k: v for k, v in q.items() if k != "mache"} | dict(dauer=round(s, 3)); print(f"{name:22s} {s:5.2f} s  Effektivwert {p:6.1f} dB")
    json.dump(dict(abtastrate=SR, klaenge=aus), open(os.path.join(ziel, "zusatz.json"), "w"), ensure_ascii=False, indent=1); print(len(aus), "Klänge in", ziel, sum(os.path.getsize(os.path.join(ziel, q["datei"])) for q in aus.values()) // 1024, "KiB")


if __name__ == "__main__": main(*sys.argv[1:])
