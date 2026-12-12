"""Drehzahl- und Lastkurve aus einer Motoraufnahme (Reihensechszylinder, Viertakt).

    python drehzahl.py aufnahme.wav aufnahme.json [--zyl 6] [--min 450] [--max 2300]

Ausgabe wie Sound/c9_aufnahme.json: Drehzahl je 20 ms (0 = Stelle nicht verwenden) und Last 0 bis 9
als Zeichenkette. Der Prüfstand und das Spiel spielen die Aufnahme damit wie ein Tonband ab und stimmen
sie auf die gefahrene Drehzahl nach.

Gleiches Verfahren wie Sound/pruefstand/analyse.js (dort für den Browser auf ~2,4 kHz heruntergerechnet).

Verfahren: Die Zündfrequenz (Drehzahl / 60 * Zylinder / 2) wird je Fenster über den Mittelwert der
Teiltöne gesucht, Zwischentöne (halbe Ordnungen) zählen dagegen; so rastet die Suche nicht eine Oktave zu
tief ein. Ein Viterbi-Durchlauf verbindet die Fenster zu einer stetigen Kurve. Stellen ohne klaren Motorton
(Schaltpausen, Zischen, Knacken, Schnittstellen) bekommen 0. Last wie bei der Hand-Notierung: 9 beim
Hochdrehen unter Zug, 0 im Leerlauf und beim Abfallen, sonst 3 (lauter als bei gleicher Drehzahl üblich: 9).
Nur numpy und wave, keine weiteren Pakete.
"""
import argparse
import json
import wave

import numpy as np


def read_wav(path):
    w = wave.open(path)
    n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = w.readframes(n)
    if sw == 2:
        x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768
    elif sw == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        x = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        x = np.where(x >= 1 << 23, x - (1 << 24), x).astype(np.float64) / (1 << 23)
    elif sw == 4:
        x = np.frombuffer(raw, "<i4").astype(np.float64) / 2 ** 31
    else:
        x = (np.frombuffer(raw, np.uint8).astype(np.float64) - 128) / 128
    return x.reshape(-1, ch).mean(axis=1), sr


KMAX = 8                                                      # Teiltöne je Kandidat (gleich viele für alle)
WK = np.array([1.5, 1.0, 1.0, 1.0, 0.7, 0.6, 0.5, 0.5])  # Grundton zählt etwas mehr


def analyse(x, sr, zyl=6, rmin=450, rmax=2300, step=0.02, win=0.36):
    hop, nw = int(round(step * sr)), int(round(win * sr))
    nfft = 1 << int(np.ceil(np.log2(sr / 0.25)))            # etwa 0,25 Hz Auflösung
    df = sr / nfft
    fac = zyl / 2 / 60                                        # Zündfrequenz je U/min
    f0s = np.arange(rmin * fac, rmax * fac, 0.25)
    flim = 900.0
    hann = np.hanning(nw)
    # Stelle i gehört zur Zeit i·step (Fenstermitte), wie die Notizen im Spiel
    nfr = max(1, len(x) // hop)
    xp = np.pad(x, (nw // 2, nw))
    # digitale Stille (Schnittstellen, Anfang/Ende) in 10-ms-Blöcken
    B = max(1, int(round(sr * 0.01)))
    nb = -(-len(x) // B)
    blk = 10 * np.log10(np.array([np.mean(x[b * B:(b + 1) * B] ** 2) for b in range(nb)]) + 1e-14)
    quiet = np.zeros(nfr, bool)
    for i in range(nfr):
        t0, t1 = i * step - 0.1, i * step + 0.1
        b0, b1 = max(0, int(t0 / 0.01)), min(nb - 1, int(t1 / 0.01))
        quiet[i] = t0 < 0 or t1 > len(x) / sr or (blk[b0:b1 + 1] < blk.max() - 70).any()
    S = np.full((nfr, len(f0s)), -9.0)
    lvl = np.zeros(nfr)
    for i in range(nfr):
        seg = xp[i * hop: i * hop + nw]
        lvl[i] = 10 * np.log10(np.mean(seg ** 2) + 1e-12)
        X = np.abs(np.fft.rfft(seg * hann, nfft))
        band = X[int(15 / df): int(flim / df)]
        if band.size == 0 or band.max() <= 0:
            continue
        L = np.log1p(X / (np.median(band) + 1e-12))
        for j, f0 in enumerate(f0s):
            k = np.arange(1, min(KMAX, int(flim / f0)) + 1)
            on = (L[np.round(k * f0 / df).astype(int)] * WK[:len(k)]).sum() / WK[:len(k)].sum()
            off = (L[np.round((k - 0.5) * f0 / df).astype(int)] * WK[:len(k)]).sum() / WK[:len(k)].sum()
            # liegen die ungeraden Teiltöne weit unter den geraden, ist der wahre Grundton doppelt so hoch
            h = L[np.round(k * f0 / df).astype(int)]
            odd, even = h[0::2].mean(), h[1::2].mean() if len(h) > 1 else h[0]
            S[i, j] = on - 0.4 * off - 2.0 * max(0.0, even - odd)
    # Viterbi: Sprünge in der Tonhöhe kosten (log-Verhältnis)
    lf = np.log(f0s)
    pen = 40.0 * np.abs(lf[:, None] - lf[None, :])
    D = S[0].copy()
    back = np.zeros((nfr, len(f0s)), np.int32)
    for i in range(1, nfr):
        M = D[:, None] - pen
        back[i] = np.argmax(M, axis=0)
        D = M[back[i], np.arange(len(f0s))] + S[i]
    path = np.zeros(nfr, np.int32)
    path[-1] = int(np.argmax(D))
    for i in range(nfr - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    f = f0s[path]
    conf = S[np.arange(nfr), path]
    rpm = f / fac
    # unklare Stellen (kein deutlicher Motorton) und sehr leise Stellen auslassen
    thr = np.percentile(conf, 20) * 0.5 + np.median(conf) * 0.5
    ok = (conf > min(thr, np.median(conf) * 0.6)) & (lvl > np.max(lvl) - 45) & ~quiet
    # kurze Lücken schließen, kurze Inseln entfernen
    ok = _clean(ok, 5) & ~quiet
    rpm = np.where(ok, rpm, 0.0)
    # Schaltvorgänge auslassen: wo die Drehzahl schneller als ~400 U/min je Sekunde fällt (Hochschalten),
    # samt 40 ms davor und 100 ms danach
    r = np.where(ok, rpm, 0.0)
    sm = np.full(nfr, np.nan)
    for i in range(nfr):
        w = [k for k in range(i - 2, i + 3) if 0 <= k < nfr and ok[k]]
        if len(w) >= 3:
            sm[i] = r[w].mean()
    drop = np.zeros(nfr, bool)
    for i in range(nfr - 3):
        if sm[i] - sm[i + 3] > 25:
            drop[max(0, i - 2): i + 8] = True
    # Schnitte (Drehzahl springt in 60 ms um mehr als 15 % nach oben – das schafft kein Motor)
    for i in range(nfr - 3):
        if ok[i] and ok[i + 3] and rpm[i + 3] > rpm[i] * 1.15:
            drop[max(0, i - 2): i + 7] = True
    ok &= ~drop
    rpm = np.where(ok, rpm, 0.0)
    # Last wie bei der Hand-Notierung: 9 beim Hochdrehen unter Zug, 0 im Leerlauf und beim Abfallen, sonst 3;
    # der Pegel über dem leisesten Pegel bei gleicher Drehzahl entscheidet bei gleichbleibender Drehzahl mit
    load = np.zeros(nfr)
    if ok.sum() > 10:
        idle = np.percentile(rpm[ok], 5)
        r = np.where(ok, rpm, np.nan)
        k = int(round(0.5 / step))
        slope = np.full(nfr, np.nan)
        for i in range(k, nfr - k):
            a_, b_ = r[i - k], r[i + k]
            if np.isfinite(a_) and np.isfinite(b_):
                slope[i] = (b_ - a_) / (2 * k * step)
        lr = np.log(rpm[ok])
        A = np.column_stack([np.ones_like(lr), lr])
        coef = np.linalg.lstsq(A, lvl[ok], rcond=None)[0]
        for _ in range(4):
            res = lvl[ok] - A @ coef
            w = res < np.percentile(res, 40)
            coef = np.linalg.lstsq(A[w], lvl[ok][w], rcond=None)[0]
        loud = lvl - (coef[0] + coef[1] * np.log(np.maximum(rpm, 1)))
        for i in range(nfr):
            if not ok[i]:
                continue
            sl = slope[i] if np.isfinite(slope[i]) else 0.0
            if rpm[i] < idle + 70 or sl < -40:
                load[i] = 0.0
            elif sl > 40 or loud[i] > 4:
                load[i] = 1.0
            else:
                load[i] = 1 / 3
    return rpm, load, conf


def _clean(ok, n):
    ok = ok.copy()
    i = 0
    while i < len(ok):
        j = i
        while j < len(ok) and ok[j] == ok[i]:
            j += 1
        if j - i < n and 0 < i and j < len(ok):
            ok[i:j] = not ok[i]
        i = j
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("out")
    ap.add_argument("--zyl", type=int, default=6)
    ap.add_argument("--min", type=float, default=450)
    ap.add_argument("--max", type=float, default=2300)
    a = ap.parse_args()
    x, sr = read_wav(a.wav)
    rpm, load, _ = analyse(x, sr, a.zyl, a.min, a.max)
    out = {"step": 0.02, "rpm": [int(round(r)) for r in rpm],
           "load": "".join(str(int(round(l * 9))) for l in load)}
    json.dump(out, open(a.out, "w"), separators=(",", ":"))
    v = rpm[rpm > 0]
    print(f"{len(rpm)} Stellen, {len(v)} verwendbar, Drehzahl {v.min():.0f} bis {v.max():.0f} U/min" if len(v) else "kein Motorton gefunden")


if __name__ == "__main__":
    main()
