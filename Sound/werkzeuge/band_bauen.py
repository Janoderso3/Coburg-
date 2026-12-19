"""Motor-Tonband aus mehreren Aufnahmen zusammensetzen.

    python band_bauen.py plan.json quellordner aus.wav aus.json

plan.json (Beispiel: Sound/werkzeuge/motor_plan.json) nennt die Teile der Reihe nach: Datei im Quellordner
(WAV, mono oder stereo), Notizen dazu (wie Sound/werkzeuge/drehzahl.py sie schreibt), Schnitt von/bis in
Sekunden, und Korrekturen der Notizen:

    "last": [[von, bis, 0..9], ...]   Last in diesem Bereich setzen
    "aus":  [[von, bis], ...]         Bereich nicht verwenden (Drehzahl 0)
    "glatt": true                     Lautstärke über die Zeit angleichen (Vorbeifahrt, Abstand zum Mikrofon)
    "dehnen": [[von, bis, faktor], ...]  Bereich zusätzlich zeitlich gedehnt anhängen (gleiche Tonhöhe)

Jedes Teil wird auf 32 kHz mono gebracht. Mit "glatt" folgt der Pegel danach einem festen Gesetz aus
Drehzahl und Last statt dem Abstand zum Mikrofon. Alle Teile werden im Klang zur Hälfte auf ihr gemeinsames
Mittel gezogen (Terzbänder, höchstens 8 dB leiser oder 4 dB lauter) und im Pegel einander angeglichen. Zwischen den Teilen liegen
0,2 s Stille, ihre Ränder sind in den Notizen gesperrt.

Dehnen (WSOLA): Die Aufnahmen drehen beim Anfahren im 1. Gang schnell hoch (500/min je Sekunde), das
Fahrmodell in den höheren Gängen viel langsamer. Ohne passendes Material müsste das Tonband dort ständig
springen. Gedehnte Abschnitte drehen um den Faktor langsamer hoch und behalten Klang und Tonhöhe: Das Signal
wird aus Fenstern von 40 ms zusammengesetzt, jedes so verschoben (höchstens ±15 ms), dass es mit dem
vorigen im Gleichtakt liegt.

Ausgabe: das Tonband (16 bit) und die Notizen {step, rpm, load, teile: [{name, quelle, von, bis}]}; von/bis
sind Zeiten im Tonband, quelle die Nummer der Aufnahme (gedehnte Abschnitte gehören zu ihrer Aufnahme). Nur numpy und wave.
"""
import json
import os
import sys
import wave

import numpy as np

SR, STEP = 32000, 0.02


def lies(path):
    w = wave.open(path)
    n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    if sw != 2:
        raise SystemExit(f"{path}: nur 16-bit-WAV")
    x = np.frombuffer(w.readframes(n), "<i2").astype(np.float64).reshape(-1, ch).mean(axis=1) / 32768
    if sr != SR:
        t = np.arange(int(len(x) * SR / sr)) / SR
        x = np.interp(t, np.arange(len(x)) / sr, x)
    return x


def pegel(x, rpm):
    """Effektivwert je Notizstelle (Fenster 0,1 s) in dB."""
    h = int(STEP * SR)
    e = np.empty(len(rpm))
    for i in range(len(rpm)):
        a = max(0, i * h - 2 * h)
        s = x[a:i * h + 3 * h]
        e[i] = 10 * np.log10(np.mean(s * s) + 1e-12) if len(s) else -120
    return e


def ziel(rpm, load):
    """Pegelgesetz: lauter mit Drehzahl und Last (dB, Leerlauf 600/min ohne Last = 0)."""
    return 16 * np.log10(np.maximum(rpm, 300) / 600) + 5 * load / 9


def glaetten(v, n):
    k = np.ones(n) / n
    p = np.pad(v, (n // 2, n - 1 - n // 2), mode="edge")
    return np.convolve(p, k, mode="valid")


def fuellen(v, ok):
    """Werte an ungültigen Stellen linear aus den Nachbarn."""
    i = np.arange(len(v))
    return np.interp(i, i[ok], v[ok]) if ok.any() else np.zeros_like(v)


def terz(x, ok_samples):
    """Mittleres Spektrum in Terzbändern 31,5 Hz bis 10 kHz (dB, auf Gesamtleistung bezogen)."""
    n = 8192
    win = np.hanning(n)
    acc, cnt = np.zeros(n // 2 + 1), 0
    for a in range(0, len(x) - n, n // 2):
        if ok_samples[a:a + n].mean() < 0.9:
            continue
        acc += np.abs(np.fft.rfft(x[a:a + n] * win)) ** 2
        cnt += 1
    f = np.fft.rfftfreq(n, 1 / SR)
    mid = 31.5 * 2 ** (np.arange(26) / 3)
    out = np.array([acc[(f >= m / 2 ** (1 / 6)) & (f < m * 2 ** (1 / 6))].sum() for m in mid]) / max(cnt, 1)
    out = 10 * np.log10(out + 1e-20)
    return mid, out - 10 * np.log10(np.sum(10 ** (out / 10)))


def entzerren(x, mid, db):
    """Nullphasig mit glattem Frequenzgang (Terzwerte, dazwischen log-interpoliert)."""
    X = np.fft.rfft(x)
    f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)
    g = np.interp(np.log(f), np.log(mid), db, left=db[0], right=db[-1])
    return np.fft.irfft(X * 10 ** (g / 20), len(x))


def dehnen(x, f, n=1280, d=480):
    """Zeitlich dehnen um f (WSOLA): Fenster n, Hälfte überlappend, Suche ±d Abtastwerte."""
    hs = n // 2
    win = np.hanning(n + 1)[:n]
    m = int(len(x) * f)
    y = np.zeros(m + n)
    xp = np.concatenate([np.zeros(d), x, np.zeros(n + 2 * d)])
    prev = None
    for k in range(0, m // hs):
        nom = int(k * hs / f) + d
        if prev is None:
            pos = nom
        else:
            ref = xp[prev + hs:prev + hs + n]
            seg = xp[nom - d:nom + d + n]
            c = np.correlate(seg, ref, mode="valid")
            e = np.sqrt(np.convolve(seg * seg, np.ones(n), mode="valid") + 1e-12)
            pos = nom - d + int(np.argmax(c / e))
        y[k * hs:k * hs + n] += xp[pos:pos + n] * win
        prev = pos
    return y[:m]


def resample(x, sr0, sr1):
    """Bandbegrenzt über die FFT des ganzen Signals."""
    if sr0 == sr1:
        return x
    X = np.fft.rfft(x)
    m = int(round(len(x) * sr1 / sr0))
    Y = np.zeros(m // 2 + 1, complex)
    k = min(len(X), len(Y))
    Y[:k] = X[:k]
    return np.fft.irfft(Y, m) * (m / len(x))


def main():
    plan_p, src, out_wav, out_json = sys.argv[1:5]
    plan = json.load(open(plan_p))
    teile = []
    for t in plan["teile"]:
        x = lies(os.path.join(src, t["wav"]))
        nj = json.load(open(os.path.join(src, t["notizen"])))
        assert abs(nj["step"] - STEP) < 1e-9
        rpm = np.array(nj["rpm"], float)
        load = np.array([int(c) for c in nj["load"]], float)
        a, b = t.get("von", 0.0), t.get("bis", len(x) / SR)
        ia, ib = int(round(a / STEP)), min(int(round(b / STEP)), len(rpm))
        x = x[int(ia * STEP * SR):int(ib * STEP * SR)]
        rpm, load = rpm[ia:ib].copy(), load[ia:ib].copy()
        n = min(len(rpm), int(len(x) / (STEP * SR)))
        rpm, load, x = rpm[:n], load[:n], x[:int(n * STEP * SR)]
        tt = a + np.arange(n) * STEP
        for v0, v1, l in t.get("last", []):
            load[(tt >= v0 - 1e-9) & (tt < v1 - 1e-9)] = l
        for v0, v1 in t.get("aus", []):
            rpm[(tt >= v0 - 1e-9) & (tt < v1 - 1e-9)] = 0
        rpm[:3] = 0
        rpm[-3:] = 0
        ok = rpm > 0
        if t.get("glatt"):
            e = pegel(x, rpm)
            g = fuellen(ziel(rpm, load) - e, ok)
            g = glaetten(np.clip(g - np.median(g[ok]), -15, 15), 15)
            h = int(STEP * SR)
            gs = np.interp(np.arange(len(x)), np.arange(n) * h + h / 2, g)
            x = x * 10 ** (gs / 20)
        teile.append(dict(name=t["name"], x=x, rpm=rpm, load=load, ok=ok, dehnen=t.get("dehnen", []), von=a,
                          quelle=len(teile)))

    # Klang: jedes Teil zur Hälfte auf das gemeinsame Mittel ziehen
    h = int(STEP * SR)
    spek = []
    for p in teile:
        oks = np.repeat(p["ok"], h)[:len(p["x"])]
        mid, s = terz(p["x"], oks)
        spek.append(s)
    mittel = np.mean(spek, axis=0)
    for p, s in zip(teile, spek):
        d = np.clip(0.5 * (mittel - s), -8, 4)
        d = np.convolve(np.pad(d, 1, mode="edge"), np.ones(3) / 3, mode="valid")
        p["x"] = entzerren(p["x"], mid, d)
        print(f"{p['name']}: Klang {' '.join(f'{v:+.0f}' for v in d[::3])} dB")

    # Pegel: Abstand zum Gesetz im Median gleich machen
    ref = None
    for p in teile:
        e = pegel(p["x"], p["rpm"])
        off = np.median((e - ziel(p["rpm"], p["load"]))[p["ok"]])
        ref = off if ref is None else ref
        p["x"] *= 10 ** ((ref - off) / 20)
        print(f"{p['name']}: {len(p['x']) / SR:.2f} s, Pegel {ref - off:+.1f} dB, "
              f"{int(p['rpm'][p['ok']].min())}–{int(p['rpm'][p['ok']].max())}/min")

    # gedehnte Abschnitte anhängen (nach Klang und Pegel, damit sie wie ihr Teil klingen)
    for p in list(teile):
        for v0, v1, f in p["dehnen"]:
            i0, i1 = int(round((v0 - p["von"]) / STEP)), int(round((v1 - p["von"]) / STEP))
            x = dehnen(p["x"][i0 * h:i1 * h], f)
            m = int(len(x) / h)
            src_t = np.arange(m) * STEP / f
            rp = np.interp(src_t, np.arange(i1 - i0) * STEP, p["rpm"][i0:i1])
            bad = np.interp(src_t, np.arange(i1 - i0) * STEP, (p["rpm"][i0:i1] <= 0).astype(float)) > 0
            ld = np.round(np.interp(src_t, np.arange(i1 - i0) * STEP, p["load"][i0:i1]))
            rp[bad] = 0
            rp[:3] = 0
            rp[-3:] = 0
            teile.append(dict(name=f"{p['name']}, {v0:g}–{v1:g} s gedehnt ×{f:g}", x=x[:m * h], rpm=np.round(rp),
                              load=ld, ok=rp > 0, quelle=p["quelle"]))
            print(f"{teile[-1]['name']}: {m * STEP:.2f} s, {int(rp[rp > 0].min())}–{int(rp.max())}/min")

    # zusammensetzen
    gap = int(0.2 * SR)
    fade = int(0.03 * SR)
    xs, rp, ld, info, t0 = [], [], [], [], 0.0
    for p in teile:
        x = p["x"].copy()
        x[:fade] *= np.linspace(0, 1, fade)
        x[-fade:] *= np.linspace(1, 0, fade)
        xs += [x, np.zeros(gap)]
        rp += [int(v) for v in p["rpm"]] + [0] * int(round(0.2 / STEP))
        ld += [int(v) for v in p["load"]] + [0] * int(round(0.2 / STEP))
        info.append(dict(name=p["name"], quelle=p["quelle"], von=round(t0, 2), bis=round(t0 + len(p["rpm"]) * STEP, 2)))
        t0 += len(p["rpm"]) * STEP + 0.2
    y = np.concatenate(xs)
    sr_aus = int(plan.get("abtastrate", SR))
    y = resample(y, SR, sr_aus)
    pk = np.max(np.abs(y))
    y *= min(1.0, 0.89 / pk) if pk > 0 else 1
    w = wave.open(out_wav, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr_aus)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    w.close()
    rp = rp[:int(len(y) / (STEP * sr_aus))]
    ld = ld[:len(rp)]
    json.dump(dict(step=STEP, rpm=rp, load="".join(str(v) for v in ld), teile=info), open(out_json, "w"),
              separators=(",", ":"))
    print(f"{out_wav}: {len(y) / sr_aus:.1f} s, {sr_aus} Hz, Spitze {20 * np.log10(pk + 1e-12):+.1f} dBFS vor Normierung")


if __name__ == "__main__":
    main()
