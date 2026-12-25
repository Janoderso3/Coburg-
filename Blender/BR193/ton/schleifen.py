"""Macht aus der gesäuberten Aufnahme (saeubern.py) nahtlose Schleifen für ein Spiel und eine vollständige Anfahrt aus dem Stand.

    python schleifen.py ordner_sauber ordner_ziel

motor_<km/h>.wav   Fahrmotor samt Umrichtergeräusch bei fester Geschwindigkeit; Abspielrate = Geschwindigkeit / Bezug. Alle beginnen mit derselben
                   Phase des Grundtons und enthalten ganze Schwingungen: gleichzeitig gestartet bleiben sie beim Überblenden im Gleichlauf.
grund_stand.wav, grund_fahrt.wav   Lüfter und Rollgeräusch ohne Einzeltöne
pfeife_tief.wav, pfeife_hoch.wav   nachgebaut: Makrofon 370 Hz und 660 Hz (Tonhöhen nach EN 15153-2)
anfahrt.wav        saubere Aufnahme, davor die Anfahrt aus dem Stand aus den Schleifen gerechnet
klang.json         Bezugsgeschwindigkeiten, Pegel, Zuordnung

Tonhöhe und Geschwindigkeit: angenommen ist, dass der Grundton der Zahneingriff des Großrads mit 104,6 Zähnen ist (Raddurchmesser 1,25 m), also
7,4 Hz je km/h. Dann beschleunigt der Zug der Aufnahme anfangs mit 0,9 m/s², passend zu einer Vectron mit leichtem Reisezug."""
import json
import os
import sys
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d, median_filter, uniform_filter1d
from scipy.signal import butter, istft, sosfiltfilt, stft

HZ_JE_KMH = 7.4
STUFEN = [(5.85, 8.4), (8.1, 10.7), (10.5, 13.1), (13.0, 15.6), (18.3, 21.3), (21.8, 25.3), (32.3, 36.0), (48.2, 52.0), (63.0, 66.3)]          # Abschnitte der sauberen Aufnahme in Sekunden
RAND = .30
HOCH_MOTOR, HOCH_GRUND = .8, .5               # das Rauschen oberhalb 900 Hz gehört teils zum Umrichter, teils zum Rollen


def glatt(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def lese(o):
    m, sr = sf.read(f"{o}/motor.wav"); g, _ = sf.read(f"{o}/grund.wav"); d = np.load(f"{o}/verlauf.npz"); n = np.arange(len(m)) / sr; return m, g, sr, np.interp(n, d["t"], d["f"]), d["Z"], int(d["D"])


def huelle_eben(y, sr, w=.6):
    """Langsames An- und Abschwellen herausnehmen, ringförmig."""
    k = int(w * sr); e = np.sqrt(np.convolve(np.r_[y[-k:], y, y[:k]] ** 2, np.hanning(k) / np.hanning(k).sum(), "same")[k:-k]); return y * np.clip(np.sqrt((y ** 2).mean()) / (e + 1e-9), .4, 2.5)


def motorschleife(m, g, sr, F, Z, D, a, b):
    """Abschnitt a…b auf festen Grundton bringen, Naht bei jedem Teilton über Stärke und Phase schließen."""
    i, j = int(a * sr), int(b * sr); f = float(np.exp(np.log(F[i:j]).mean())); ph = np.cumsum(F) / sr; q = int(RAND * sr); n0 = ph[i]; N = int(ph[j] - n0); laenge = N / f; L = int(round(laenge * sr)); u = np.arange(L) * laenge / L          # L Abtastwerte, N ganze Schwingungen
    t = np.interp(n0 + f * u, ph, np.arange(len(ph))); y = np.zeros(L); r = L - q; s = np.arange(q) / q; z1 = None
    for k, z in enumerate(Z, 1):
        zz = np.interp(t / D, np.arange(len(z)), z.real) + 1j * np.interp(t / D, np.arange(len(z)), z.imag); A0, A1 = zz[r - q // 3:r].mean(), zz[:q // 3].mean(); p0, p1 = zz[r - 1], zz[0]; d = np.angle(p1 * np.conj(p0)); la = np.log(np.abs(A0) + 1e-9), np.log(np.abs(A1) + 1e-9); zz[r:] = np.exp((1 - s) * la[0] + s * la[1]) * np.exp(1j * (np.angle(p0) + s * d))
        if k == 1: z1 = np.angle(zz.mean())
        y += np.real(zz * np.exp(1j * k * (2 * np.pi * f * u)))
    h = sosfiltfilt(butter(4, 900, "hp", fs=sr, output="sos"), g); ix = np.arange(len(h)); w = np.interp(t, ix, h); tv = np.interp(n0 + f * (u[r:] - laenge), ph, ix); v = np.interp(tv, ix, h); w[r:] = w[r:] * np.cos(s * np.pi / 2) + v * np.sin(s * np.pi / 2)
    y = huelle_eben(y, sr) + HOCH_MOTOR * huelle_eben(w, sr); v0 = int(round((-z1 / (2 * np.pi * f)) % (1 / f) * sr)); return np.roll(y, -v0), N * sr / L          # der Grundton, der in L Abtastwerten genau N Schwingungen macht


def grundschleife(g, sr, a, b):
    """Grundgeräusch ohne Einzeltöne: schmale Spitzen im mittleren Spektrum auf den Nachbarpegel senken, dann ringförmig überblenden."""
    x = g[int(a * sr):int(b * sr)]; N, H = 2048, 512; W = np.sqrt(np.hanning(N + 1)[:N]); X = np.array([np.fft.rfft(W * x[i:i + N]) for i in range(0, len(x) - N, H)]); P = gaussian_filter1d(np.abs(X) ** 2, 14, axis=0); M = median_filter(P, (1, 25), mode="nearest"); X *= np.sqrt(np.clip(1.25 * M / (P + 1e-15), .02, 3.0).clip(None, 1.6)); y = np.zeros(len(x)); c = np.zeros(len(x))
    for k, s in enumerate(X): i = k * H; y[i:i + N] += W * np.fft.irfft(s, N); c[i:i + N] += W * W
    y = (y / np.maximum(c, .2))[N:-N]; q = int(.6 * sr); s = np.arange(q) / q; r = len(y) - q; z = y[q:].copy(); z[-q:] = z[-q:] * np.cos(s * np.pi / 2) + y[:q] * np.sin(s * np.pi / 2)
    f = np.fft.rfftfreq(len(z), 1 / sr); return huelle_eben(np.fft.irfft(np.fft.rfft(z) * (HOCH_GRUND + (1 - HOCH_GRUND) / (1 + (f / 900) ** 6)), len(z)), sr, .5)


def standschleife(g, sr, a, b, dauer=5.0, seed=3):
    """Standgeräusch: gleichmäßiges Rauschen mit dem geglätteten Spektrum des Grundgeräuschs (keine Reste des Motortons), ringförmig aus der Fouriersumme."""
    x = g[int(a * sr):int(b * sr)]; N = 4096; W = np.hanning(N); P = np.mean([np.abs(np.fft.rfft(x[i:i + N] * W)) ** 2 for i in range(0, len(x) - N, N // 4)], 0) / (W ** 2).sum(); f = np.fft.rfftfreq(N, 1 / sr); k = np.arange(len(P)); P = np.array([np.median(P[max(0, i - int(2 + i * .22)):i + int(3 + i * .22)]) for i in k]) / .693; n = int(dauer * sr); q = np.fft.rfftfreq(n, 1 / sr); A = np.sqrt(np.interp(q, f, P) * n) * (HOCH_GRUND + (1 - HOCH_GRUND) / (1 + (q / 900) ** 6)); r = np.random.default_rng(seed); X = A * (r.standard_normal(len(q)) + 1j * r.standard_normal(len(q))) / np.sqrt(2); X[0] = 0; return np.fft.irfft(X, n)


def pfeife(sr, f0, dauer, rng):
    """Makrofon, nachgebaut: Membran mit reichem Obertonvorrat, kurzer Einschwinger, leichtes Rauschen der Luft."""
    n = np.arange(int(dauer * sr)); t = n / sr; f = f0 * (1 - .035 * np.exp(-t / .045)) * (1 + .0012 * np.sin(2 * np.pi * 5.3 * t)); p = 2 * np.pi * np.cumsum(f) / sr; y = np.zeros(len(t))
    for k in range(1, int(.45 * sr / f0)): fk = k * f0; H = (1 / (1 + (fk / 2600) ** 2)) * (1 + 1.3 * np.exp(-((fk - 1250) / 520) ** 2)) * (.55 if k == 1 else 1); y += H / k ** .55 * np.sin(k * p + 2.1 * k * k * .13) * (1 - np.exp(-t / (.012 + .02 / k)))
    r = np.convolve(rng.standard_normal(len(t)), np.ones(6) / 6, "same"); y = y / np.abs(y).max() + .02 * r; e = np.minimum(1, t / .02) * np.where(t > dauer - .28, np.exp(-(t - dauer + .28) / .06), 1); return .8 * y * e / np.abs(y * e).max()


def pegel(v, last=1.0):
    """Lautstärken wie im Spiel (klang193.js): Motor, Stand, Fahrt; last 1 = Ziehen, 0 = Rollen, −1 = Bremsen."""
    m = glatt(v / 42) ** .5 * (last * .68 + .32 if last >= 0 else .32 - last * .48); return m, max(.55, 1 - v / 160), min(2.2, (v / 100) ** 1.75)


def spiele(K, V, last, sr, phase0=0.0):
    """Rechnet den Klang für einen Geschwindigkeitsverlauf V(t) [km/h] genau wie klang193.js. K = (Bezug [km/h], Schleife)-Liste mit 'stand' und 'fahrt'."""
    M = K["motor"]; vb = np.array([q[0] for q in M]); ph = phase0 + np.cumsum(V) * HZ_JE_KMH / sr; y = np.zeros(len(V)); i = np.clip(np.searchsorted(vb, V) - 1, 0, len(vb) - 1); j = np.minimum(i + 1, len(vb) - 1); x = np.where((V <= vb[0]) | (i == j), 0, glatt((V - vb[i]) / np.maximum(1e-6, vb[j] - vb[i])))
    for k, (v, s) in enumerate(M):
        g = np.where(i == k, np.cos(x * np.pi / 2) ** 1.5, 0) + np.where((j == k) & (i != j), np.sin(x * np.pi / 2) ** 1.5, 0); f = v * HZ_JE_KMH; q = (ph / f * sr) % len(s); y += g * np.interp(q, np.arange(len(s) + 1), np.r_[s, s[0]])
    G = np.array([pegel(v, l) for v, l in zip(V[::240], last[::240])]); h = np.arange(len(V)) / 240; G = [np.interp(h, np.arange(len(G)), G[:, c]) for c in range(3)]; n = np.arange(len(V)); r = lambda s: s[n % len(s)]; return y * G[0] + r(K["stand"]) * G[1] + r(K["fahrt"]) * G[2], ph


def ruhig(x, sr, ueber=1.5):
    """Nimmt restliches Knarzen heraus: In jedem Teilband wird, was kurz mehr als ueber dB aus dem gleitenden Mittel ragt, auf das Mittel gesenkt.
    Die Motortöne ändern sich langsam und bleiben unberührt."""
    n = 512; f, t, Z = stft(x, sr, nperseg=n, noverlap=n * 3 // 4); P = np.abs(Z) ** 2; kanten = [200]; G = np.ones_like(P)
    while kanten[-1] < sr / 2: kanten.append(max(kanten[-1] * 1.22, kanten[-1] + 2.2 * f[1]))
    w = int(.7 / (t[1] - t[0])) | 1; M = []
    for a, b in zip(kanten[:-1], kanten[1:]):
        k = (f >= a) & (f < b); q = P[k].sum(0) + 1e-16; m = uniform_filter1d(median_filter(q, size=w), w // 3); g = np.sqrt(np.minimum(1, m * 10 ** (ueber / 10) / q)); M.append(((a * b) ** .5, uniform_filter1d(g, 3)))
    mitte = np.log([c for c, _ in M]); A = np.array([g for _, g in M])
    for i, q in enumerate(f):
        if q >= 200: j = np.clip(np.interp(np.log(q), mitte, np.arange(len(mitte))), 0, len(mitte) - 1); u = int(j); G[i] = A[u] * (1 - (j - u)) + A[min(u + 1, len(A) - 1)] * (j - u)
    return istft(Z * G, sr, nperseg=n, noverlap=n * 3 // 4)[1][:len(x)]


def main(quelle, ziel):
    os.makedirs(ziel, exist_ok=True); m, g, sr, F, Z, D = lese(quelle); rng = np.random.default_rng(7); K = dict(motor=[])
    for a, b in STUFEN: s, f = motorschleife(m, g, sr, F, Z, D, a, b); K["motor"].append((f / HZ_JE_KMH, s))
    K["stand"] = standschleife(g, sr, 5.9, 10.2) * .9; K["fahrt"] = grundschleife(g, sr, 46.6, 53.0)
    # Pegel der Aufnahme: Der Motor schwankt durch die Regelung des Telefons, deshalb auf eine glatte Linie über der Geschwindigkeit
    v = np.array([q[0] for q in K["motor"]]); L = np.array([20 * np.log10(q[1].std()) for q in K["motor"]]); p = np.polyfit(v, L, 1); K["motor"] = [(a, s * 10 ** ((np.polyval(p, a) * .75 + l * .25 - l) / 20)) for (a, s), l in zip(K["motor"], L)]; print("Motorschleifen:", " ".join(f"{a:.1f} km/h {l:.0f} dB {len(s) / sr:.2f} s" for (a, s), l in zip(K["motor"], L)))
    # Anfahrt: aus dem Stand mit den Schleifen, dann die Aufnahme selbst
    i0 = int(5.95 * sr); V1, dv = F[i0] / HZ_JE_KMH, (F[i0 + sr] - F[i0]) / HZ_JE_KMH; T = np.arange(0, 60, 1 / sr); a = dv * glatt(T / 1.6); V = np.cumsum(a) / sr; V = V[:np.searchsorted(V, V1) + 1]; ruhe = int(2.5 * sr); q = int(.8 * sr); V = np.r_[np.zeros(ruhe), V, F[i0:i0 + q] / HZ_JE_KMH]; y, ph = spiele(K, V, np.ones(len(V)), sr); voll = m + g; k = len(V) - q
    # auf gleiche Phase schieben: Phase des Grundtons der Aufnahme an der Nahtstelle gegen die Schleife
    ref = np.exp(-2j * np.pi * ph[k:]); f1 = np.angle((y[k:] * ref * np.hanning(q)).sum()); s0 = min(range(0, int(sr / F[i0]) + 1), key=lambda s: abs(np.angle((voll[i0 + s:i0 + s + q] * ref * np.hanning(q)).sum() * np.exp(-1j * f1)))); r = voll[i0 + s0:i0 + s0 + q]; y[k:] *= r.std() / y[k:].std() * .5 + .5; s = np.arange(q) / q; naht = y[k:] * np.cos(s * np.pi / 2) ** 1.3 + r * np.sin(s * np.pi / 2) ** 1.3; lauf = np.r_[y[:k], naht, voll[i0 + s0 + q:]]
    lauf = ruhig(ruhig(lauf, sr), sr); e = np.arange(len(lauf)) / sr; lauf *= np.minimum(1, e / .6) * np.clip((e[-1] - e) / 2.5, 0, 1) ** 1.2
    w = int(2.5 * sr); N = np.sqrt(np.convolve(np.pad(lauf ** 2, w, mode="edge"), np.hanning(w) / np.hanning(w).sum(), "same")[w:-w]); lauf = lauf * (.085 / (N + 1e-4)) ** .55 * 1.0; lauf *= .89 / np.abs(lauf).max() if np.abs(lauf).max() > .89 else 1
    # Schleifen gemeinsam auf brauchbaren Pegel
    top = max(np.abs(s).max() for _, s in K["motor"]); k = .8 / max(top, np.abs(K["fahrt"]).max(), np.abs(K["stand"]).max()); J = dict(hz_je_kmh=HZ_JE_KMH, motor=[], grund_stand="grund_stand.wav", grund_fahrt=dict(datei="grund_fahrt.wav", kmh=100), pfeifen=["pfeife_tief.wav", "pfeife_hoch.wav"])
    [os.remove(f"{ziel}/{f}") for f in os.listdir(ziel) if f.startswith("motor_")]
    for a, s in K["motor"]: n = f"motor_{a:03.0f}.wav"; sf.write(f"{ziel}/{n}", s * k, sr, subtype="PCM_16"); J["motor"].append(dict(datei=n, kmh=round(a, 8)))
    sf.write(f"{ziel}/grund_stand.wav", K["stand"] * k, sr, subtype="PCM_16"); sf.write(f"{ziel}/grund_fahrt.wav", K["fahrt"] * k, sr, subtype="PCM_16"); sf.write(f"{ziel}/anfahrt.wav", lauf, sr, subtype="PCM_16"); [sf.write(f"{ziel}/{n}", pfeife(sr, f, 1.7, rng), sr, subtype="PCM_16") for n, f in (("pfeife_tief.wav", 370), ("pfeife_hoch.wav", 660))]
    json.dump(J, open(f"{ziel}/klang.json", "w"), indent=1); print("Verstärkung", round(k, 1), "Anfahrt", round(len(lauf) / sr, 1), "s; Bytes", sum(os.path.getsize(f"{ziel}/{f}") for f in os.listdir(ziel) if f != "anfahrt.wav")); return K, sr


if __name__ == "__main__": main(*sys.argv[1:3])
