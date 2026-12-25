"""Säubert eine Fahraufnahme mit durchlaufendem Fahrmotorton: Knacken und Knarzen raus, Motorton und Grundgeräusch getrennt.

    python saeubern.py aufnahme.wav ordner

Weg: Grundton f1(t) verfolgen (Teiltöne 1…10, Viterbi), über die Phase der Teiltöne auf Bruchteile eines Hertz genau machen, Knackstellen am
Pegel oberhalb 7,5 kHz erkennen (die Aufnahme selbst endet dort), dann jeden Teilton einzeln herauslösen. In den Knackstellen läuft jeder Teilton
mit Stärke und Phase der sauberen Ränder weiter, das Grundgeräusch kommt aus sauberen Stücken nebenan. Es entstehen motor.wav und grund.wav
(zusammen die saubere Aufnahme) sowie verlauf.npz mit t und f1."""
import os
import sys
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import butter, sosfiltfilt, resample_poly

DT = .01


def _bp(x, sr, lo, hi=None, n=4): return sosfiltfilt(butter(n, lo if hi is None else [lo, hi], "hp" if hi is None else "bp", fs=sr, output="sos"), x)


def grundton(x, sr, t0, t1, von=(230, 330), stuetz=()):
    """Grober Verlauf des Grundtons in 1-Hz-Stufen; stuetz = Zeitbereiche, in denen gemessen wird, dazwischen wird verbunden."""
    N, H = 8192, int(.01 * sr); W = np.hanning(N); T = np.arange(int(t0 * sr), int(t1 * sr) - N, H); F = np.arange(120, 900, 1.0); NF = 4 * N; S = []
    for a in T:
        L = 20 * np.log10(np.abs(np.fft.rfft(x[a:a + N] * W, NF)) + 1e-6); i = np.arange(0, len(L), 40); g = np.interp(np.arange(len(L)), i, [np.median(L[max(0, j - 160):j + 160]) for j in i]); D = np.clip(L - g, 0, 30); q = np.arange(len(D)) * sr / NF
        S.append(sum(w * np.interp(F * h, q, D) for h, w in zip(range(1, 11), (1.4, 1, 1, 1, 1, 1, .8, .8, .6, .6))) - .35 * sum(np.interp(F * h, q, D) for h in (1.5, 2.5, 3.5)))
    S = np.array(S); t = (T + N / 2) / sr; C = S[0].copy(); C[(F < von[0]) | (F > von[1])] = -1e9; B = np.zeros(S.shape, int); R = 3
    for i in range(1, len(S)):
        b = np.stack([np.r_[np.full(max(0, d), -1e9), C[max(0, -d):len(F) - max(0, d)], np.full(max(0, -d), -1e9)] - 2.0 * abs(d) for d in range(-R, R + 1)]); j = b.argmax(0); C = b.max(0) + S[i]; B[i] = np.arange(len(F)) - (j - R)
    p = [int(C.argmax())]
    for i in range(len(S) - 1, 0, -1): p.append(B[i][p[-1]])
    return t, F[np.array(p[::-1])]


def _bruecke(T, F, gut, rand=.35):
    """In längeren Lücken den Grundton als glatten Bogen zwischen den sauberen Seiten führen (Wert und Steigung aus je rand Sekunden)."""
    F = F.copy(); i = 0; n = len(T); r = int(rand / DT)
    while i < n:
        if gut[i]: i += 1; continue
        j = i
        while j < n and not gut[j]: j += 1
        if i > r and j < n - r and j - i > 12:
            a, b = np.polyfit(T[i - r:i] - T[i], F[i - r:i], 1), np.polyfit(T[j:j + r] - T[j], F[j:j + r], 1); h = T[j] - T[i]; u = (T[i:j] - T[i]) / h
            F[i:j] = (2 * u ** 3 - 3 * u ** 2 + 1) * a[1] + (u ** 3 - 2 * u ** 2 + u) * h * a[0] + (-2 * u ** 3 + 3 * u ** 2) * b[1] + (u ** 3 - u ** 2) * h * b[0]
        i = j
    return F


def fein(x, sr, T, F, gut):
    """Grundton über den Phasengang der Teiltöne 1…8 nachstellen."""
    n = np.arange(len(x)) / sr; ix = (T * sr).astype(int); F = _bruecke(T, F, gut)
    for bw in (14, 12, 10, 8, 6, 6):
        P = 2 * np.pi * np.cumsum(np.interp(n, T, F)) / sr; num = np.zeros(len(T)); den = np.zeros(len(T)); s = butter(3, bw, fs=sr, output="sos")
        for k in range(1, 9):
            z = x * np.exp(-1j * k * P); z = (sosfiltfilt(s, z.real) + 1j * sosfiltfilt(s, z.imag))[ix]; d = np.angle(z[1:] * np.conj(z[:-1])) / (2 * np.pi * DT) / k; a = np.abs(z); m = median_filter(a, 401, mode="nearest"); w = (a / (m + 1e-9)).clip(0, 2) ** 2 * k * k * gut; num += w * np.r_[d, d[-1]]; den += w
        F = gaussian_filter1d(F + np.clip(gaussian_filter1d(num, 14) / (gaussian_filter1d(den, 14) + 1e-3), -4, 4), 6); F = gaussian_filter1d(_bruecke(T, F, gut), 5)
    return F


def knackstellen(x, sr, ruhig=(9, 13), bis=23):
    """Zeitbereiche mit Knacken: Pegel oberhalb 7,5 kHz und um 5,5 kHz über dem ruhigen Untergrund."""
    T = np.arange(0, len(x) / sr - .02, DT); schlecht = np.zeros(len(T), bool)
    for lo, hi, ab in ((7600, min(15000, .48 * sr), 5), (4200, 6800, 6)):
        c = np.r_[0, np.cumsum(_bp(x, sr, lo, hi) ** 2)]; a, b = ((T - .01) * sr).astype(int).clip(0, len(x)), ((T + .01) * sr).astype(int).clip(0, len(x)); e = 10 * np.log10((c[b] - c[a]) / np.maximum(1, b - a) + 1e-12)
        r = np.median(e[(T > ruhig[0]) & (T < ruhig[1])]); g = median_filter(e, 801, mode="nearest"); g = np.where(T < bis, np.minimum(g, r + 2), g); schlecht |= e - g > ab
    R = []; i = 0
    while i < len(T):
        if schlecht[i]:
            j = i
            while j + 1 < len(T) and schlecht[j + 1:j + 8].any(): j += 1
            if j - i > 0: R.append([T[i] - .025, T[j] + .035])
            i = j
        i += 1
    M = []
    for a, b in R:
        if M and a - M[-1][1] < .10: M[-1][1] = b
        else: M.append([a, b])
    return M


def knackser(r, sr, stellen, von, bis, ab=(4.2, 4.2, 9.0)):
    """Feine Knackser und Pieptöne im Grundgeräusch: kurze Spitzen in 0,9–2,2 und 2,2–5 kHz sowie schmale Einzeltöne."""
    T = np.arange(von, bis, DT); aus = np.zeros(len(T), bool); [aus.__setitem__((T > a - .05) & (T < b + .05), True) for a, b in stellen]; schlecht = np.zeros(len(T), bool); g = {}
    for (lo, hi), s in zip(((900, 2200), (2200, 5000)), ab):
        c = np.r_[0, np.cumsum(_bp(r, sr, lo, hi) ** 2)]; a, b = ((T - .012) * sr).astype(int), ((T + .012) * sr).astype(int); e = 10 * np.log10((c[b.clip(0, len(r))] - c[a.clip(0, len(r))]) / (b - a) + 1e-12); m = e.copy(); m[aus] = np.nan; q = np.array([np.nanmedian(m[max(0, i - 120):i + 120]) for i in range(len(T))]); schlecht |= (e - q > s) & ~aus
    N = 1200; W = np.hanning(N); f = np.arange(N // 2 + 1) * sr / N; k = (f > 1500) & (f < 1900); M = np.array([np.abs(np.fft.rfft(r[int(t * sr) - N // 2:int(t * sr) + N // 2] * W))[k].max() for t in T[2:-2]]); M = np.r_[M[:2], M, M[-2:]]; schlecht |= (20 * np.log10(M / median_filter(M, 301)) > ab[2]) & ~aus
    R = []; i = 0
    while i < len(T):
        if schlecht[i]:
            j = i
            while j + 1 < len(T) and schlecht[j + 1:j + 5].any(): j += 1
            if j > i: R.append([T[i] - .02, T[j] + .03])
            i = j
        i += 1
    return R


def rampe(n): return .5 - .5 * np.cos(np.pi * (np.arange(n) + .5) / n)


def teiltoene(x, sr, F, maske, stellen, K=22, bw=22, oben=6800):
    """Teiltöne als langsam veränderliche komplexe Stärke; in den Knackstellen Stärke und Phase zwischen den Rändern verbunden."""
    P = 2 * np.pi * np.cumsum(F) / sr; s = butter(2, bw, fs=sr, output="sos"); D = 40; nm = sosfiltfilt(s, maske)[::D]; Z = []; ts = np.arange(0, len(x), D); tot = nm < .5
    for k in range(1, K + 1):
        c = np.exp(-1j * k * P); z = x * maske * c; z = 2 * (sosfiltfilt(s, z.real) + 1j * sosfiltfilt(s, z.imag))[::D] / np.maximum(nm, .5)
        z[F[::D] * k > oben] *= 0
        for a, b in stellen:
            i, j = np.searchsorted(ts, [a * sr, b * sr]); i -= 1
            if i < 8 or j > len(z) - 8: continue
            u = np.linspace(0, 1, j - i + 1); h = int(.05 * sr / D); za, zb = z[i], z[j]; A = np.sqrt((np.abs(z[max(0, i - h):i + 1]) ** 2).mean()), np.sqrt((np.abs(z[j:j + h]) ** 2).mean()); d = np.angle(zb * np.conj(za))
            z[i:j + 1] = np.exp((1 - u) * np.log(A[0] + 1e-9) + u * np.log(A[1] + 1e-9)) * np.exp(1j * (np.angle(za) + u * d))
        Z.append(z)
    return P, np.array(Z), D


def tonsumme(P, Z, D):
    n = np.arange(len(P)); y = np.zeros(len(P)); g = np.arange(Z.shape[1]) * D
    for k, z in enumerate(Z, 1): y += np.real((np.interp(n, g, z.real) + 1j * np.interp(n, g, z.imag)) * np.exp(1j * k * P))
    return y


def fuelle(r, sr, stellen, frei, rng, F, weit=4.0, stueck=.32):
    """Grundgeräusch in den Knackstellen aus sauberen Stücken der Nachbarschaft weben (gleiche Leistung in den Übergängen)."""
    y = r.copy(); q = int(.03 * sr); L = int(stueck * sr)
    for a, b in stellen:
        i, j = max(0, int(a * sr)), min(len(r), int(b * sr)); n = j - i; m = (a + b) / 2; Q = []
        w = weit
        while not Q:
            for u, v in frei:
                u, v = max(u, a - w, 0), min(v, b + w)
                if v - u > stueck + .02: Q.append((u, v))
            w *= 1.5
        neu = np.zeros(n + 2 * q); wg = np.zeros(n + 2 * q); p = -int(rng.uniform(0, L / 3))
        while p < n + 2 * q:
            g = np.array([(v - u) / (1 + abs((u + v) / 2 - m)) for u, v in Q]); u, v = Q[rng.choice(len(Q), p=g / g.sum())]; s = rng.uniform(u, v - stueck) * sr; h = np.clip(F[min(len(F) - 1, max(0, i - q + p + L // 2))] / F[min(len(F) - 1, int(s) + L // 2)], .85, 1.18); st = np.interp(s + np.arange(L) * h, np.arange(len(r)), r); f = np.minimum(1, np.minimum(np.arange(L), np.arange(L)[::-1]) / (L / 3)); f = np.sin(f * np.pi / 2)
            o, e = max(0, p), min(len(neu), p + L)
            if e > o: neu[o:e] += (st * f)[o - p:e - p]; wg[o:e] += (f * f)[o - p:e - p]
            p += int(L * 2 / 3)
        neu /= np.sqrt(np.maximum(wg, 1e-3)); f = np.r_[np.sin(rampe(q) * np.pi / 2), np.ones(n), np.cos(rampe(q) * np.pi / 2)]; i0, j0 = i - q, j + q; k0, k1 = max(0, -i0), len(neu) - max(0, j0 - len(r)); seg = slice(i0 + k0, i0 + k1); f = f[k0:k1]; y[seg] = r[seg] * np.sqrt(np.clip(1 - f * f, 0, 1)) + neu[k0:k1] * f
    return y


def main(quelle, ordner, von=2.95, bis=69.74):
    x, sr = sf.read(quelle); x = x.mean(1) if x.ndim > 1 else x; x = resample_poly(x, 1, 2) if sr == 48000 else x; sr = 24000 if sr == 48000 else sr; voll, vsr = sf.read(quelle); voll = voll.mean(1) if voll.ndim > 1 else voll
    st = knackstellen(voll, vsr); print(len(st), "Knackstellen,", round(sum(b - a for a, b in st), 1), "s"); t, f = grundton(x, sr, 8.8, bis, (270, 340)); T = np.arange(von, bis, DT)
    ok = t < 60.3; p = np.polyfit(t[(t > 50) & ok], f[(t > 50) & ok], 2); F = np.interp(T, t[ok], f[ok]); F = np.where(T > 60.3, np.polyval(p, T), F); s = np.polyfit(t[t < 12], f[t < 12], 1); F = np.where(T < t[0], np.polyval(s, T), F); F = gaussian_filter1d(F, 18)          # vor 8,8 s gerade zurück
    gut = np.ones(len(T)); [gut.__setitem__((T > a - .03) & (T < b + .03), 0) for a, b in st]; F = fein(x, sr, T, F, gut); n = np.arange(len(x)) / sr; Fn = np.interp(n, T, F); maske = np.ones(len(x)); maske[:int(von * sr)] = 0; maske[int(bis * sr):] = 0
    for a, b in st: maske[max(0, int(a * sr)):int(b * sr)] = 0
    P, Z, D = teiltoene(x, sr, Fn, maske, st); ton = tonsumme(P, Z, D); rest = (x - ton); frei = []; e = von
    for a, b in st + [[bis, bis]]:
        if a - e > .1: frei.append((e + .04, a - .04))
        e = b
    fst = knackser(rest, sr, st, 8.75, bis); print(len(fst), "feine Knackser,", round(sum(b - a for a, b in fst), 1), "s"); alle = sorted([list(q) for q in st + fst]); st = [alle[0]]
    for a, b in alle[1:]:
        if a - st[-1][1] < .08: st[-1][1] = max(b, st[-1][1])
        else: st.append([a, b])
    maske[int(von * sr):int(bis * sr)] = 1
    for a, b in st: maske[max(0, int(a * sr)):int(b * sr)] = 0
    P, Z, D = teiltoene(x, sr, Fn, maske, st); ton = tonsumme(P, Z, D); rest = x - ton; frei = []; e = von
    for a, b in st + [[bis, bis]]:
        if a - e > .1: frei.append((e + .03, a - .03))
        e = b
    rng = np.random.default_rng(193); rest = fuelle(rest, sr, st, [q for q in frei if q[0] > 8.6], rng, Fn); os.makedirs(ordner, exist_ok=True); i, j = int(von * sr), int(bis * sr)
    sf.write(f"{ordner}/motor.wav", ton[i:j].astype("f4"), sr, subtype="FLOAT"); sf.write(f"{ordner}/grund.wav", rest[i:j].astype("f4"), sr, subtype="FLOAT"); np.savez(f"{ordner}/verlauf.npz", t=T - von, f=F, stellen=np.array(st) - von, sr=sr, Z=Z[:, i // D:j // D], D=D); print("f1:", " ".join(f"{a}s={np.interp(a, T, F):.0f}" for a in (4, 6, 9, 15, 25, 40, 60, 69)))


if __name__ == "__main__": main(*sys.argv[1:3])
