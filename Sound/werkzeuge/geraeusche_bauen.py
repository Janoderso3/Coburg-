"""Einzelgeräusche für Prüfstand und Welt aus Freesound-Aufnahmen (alle CC0) zuschneiden.

    python geraeusche_bauen.py quellordner zielordner

Erwartet im Quellordner (Vorschau-MP3 von Freesound, mit ffmpeg zu 32 kHz mono 16 bit gewandelt):
    264409.wav  „bus_interior_highway“ von ivolipa          -> abrollen.wav
    379386.wav  „bus_engine_start_inside“ von 13FPanska_Sychra_Petr   -> anlassen.wav
    379389.wav  „bus_engine_shutdown_inside“ von 13FPanska_Sychra_Petr -> abstellen.wav

abrollen.wav: 16 s Innengeräusch bei Fahrt (Reifen, Fahrwerk, Klappern) als nahtlose Schleife. Die festen
Töne der fremden Maschine (20, 60, 125, 190, 420 Hz) werden herausgerechnet: Im Kurzzeitspektrum wird jeder
Betrag durch den Median seiner Nachbarn ersetzt, wo er deutlich darüber liegt. So bleibt nur das Rauschen und
Rumpeln, und es klingt nicht gegen den eigenen Motor.
anlassen.wav: Anlasser und Anspringen bis 3,4 s, am Ende ausgeblendet; danach übernimmt das Motor-Tonband.
abstellen.wav: Abstellen, ganz.
Nur numpy und wave.
"""
import os
import sys
import wave

import numpy as np

SR = 32000


def lies(path):
    w = wave.open(path)
    n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    assert sw == 2 and sr == SR, f"{path}: 16 bit, {SR} Hz erwartet"
    return np.frombuffer(w.readframes(n), "<i2").astype(np.float64).reshape(-1, ch).mean(axis=1) / 32768


def schreib(path, x, peak=0.89):
    x = x * min(1.0, peak / (np.max(np.abs(x)) + 1e-12))
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    w.close()
    print(f"{path}: {len(x) / SR:.2f} s")


def entbrummen(x, n=8192, hop=2048, breite=15, schwelle=1.3):
    win = np.hanning(n)
    pad = np.concatenate([np.zeros(n), x, np.zeros(n)])
    y = np.zeros_like(pad)
    norm = np.zeros_like(pad)
    for a in range(0, len(pad) - n, hop):
        X = np.fft.rfft(pad[a:a + n] * win)
        m = np.abs(X)
        p = np.pad(m, breite // 2, mode="edge")
        med = np.median(np.lib.stride_tricks.sliding_window_view(p, breite), axis=1)
        k = np.where(m > schwelle * med, schwelle * med / (m + 1e-12), 1.0)
        y[a:a + n] += np.fft.irfft(X * k, n) * win
        norm[a:a + n] += win * win
    return (y / np.maximum(norm, 1e-6))[n:n + len(x)]


def schleife(x, laenge, xf):
    """laenge Sekunden, deren Ende gleichmäßig (gleiche Leistung) in den Anfang überblendet."""
    L, F = int(laenge * SR), int(xf * SR)
    a = x[:L + F].copy()
    t = np.linspace(0, np.pi / 2, F)
    a[:F] = a[:F] * np.sin(t) + a[L:L + F] * np.cos(t)
    return a[:L]


def main():
    src, dst = sys.argv[1:3]
    os.makedirs(dst, exist_ok=True)
    r = lies(os.path.join(src, "264409.wav"))
    r = entbrummen(r[int(20 * SR):int(38 * SR)])
    r -= np.mean(r)
    schreib(os.path.join(dst, "abrollen.wav"), schleife(r, 16.0, 1.0), 0.7)
    s = lies(os.path.join(src, "379386.wav"))[:int(3.4 * SR)]
    f = int(0.6 * SR)
    s[-f:] *= np.cos(np.linspace(0, np.pi / 2, f)) ** 2
    schreib(os.path.join(dst, "anlassen.wav"), s)
    e = lies(os.path.join(src, "379389.wav"))
    f = int(0.05 * SR)
    e[-f:] *= np.linspace(1, 0, f)
    schreib(os.path.join(dst, "abstellen.wav"), e)


if __name__ == "__main__":
    main()
