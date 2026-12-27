"""OMSI-Modelldateien (.o3d, Version 1): schreiben, lesen, prüfen. Unsere Achsen: x rechts, y vorn, z hoch, Vorderseite gegen den Uhrzeigersinn;
in der Datei: X rechts, Y hoch, Z vorn (linkshändig), daher werden y/z getauscht und die Punktfolge gedreht."""
import struct
import numpy as np

A = np.asarray; MAX = 65000


def stoffsatz(tex, diffus=(1, 1, 1, 1), glanz=(0, 0, 0), leucht=(0, 0, 0), kraft=0.): return dict(tex=tex, diffus=tuple(diffus), glanz=tuple(glanz), leucht=tuple(leucht), kraft=kraft)


def drehrahmen(ort=(0, 0, 0), achse=(1, 0, 0)):
    """4 × 4 in Dateiachsen: Zeile 0 = Drehachse, Zeile 3 = Drehpunkt (für origin_from_mesh)."""
    t = lambda v: A([v[0], v[2], v[1]], float); u = t(achse) / np.linalg.norm(achse); h = A([0, 1., 0]) if abs(u[1]) < .9 else A([0, 0, 1.]); v = h - u * (h @ u); v /= np.linalg.norm(v); m = np.eye(4); m[0, :3] = u; m[1, :3] = v; m[2, :3] = np.cross(u, v); m[3, :3] = t(ort); return m


def schreibe(datei, P, N, U, T, M, stoffe, rahmen=None):
    """P, N (n,3), U (n,2), T (t,3) gegen den Uhrzeigersinn, M (t) Stoffnummer, stoffe = Liste von stoffsatz()."""
    n, t = len(P), len(T); assert 0 < n <= 65535 and 0 < t <= 65535, (datei, n, t); assert T.max() < n and M.max() < len(stoffe); v = np.empty((n, 8), '<f4'); v[:, 0:3] = P[:, [0, 2, 1]]; q = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9); v[:, 3:6] = q[:, [0, 2, 1]]; v[:, 6:8] = U; assert np.isfinite(v).all(), datei
    d = np.empty((t, 4), '<u2'); d[:, 0] = T[:, 0]; d[:, 1] = T[:, 2]; d[:, 2] = T[:, 1]; d[:, 3] = M; b = bytearray(b'\x84\x19\x01'); b += b'\x17' + struct.pack('<H', n) + v.tobytes() + b'\x49' + struct.pack('<H', t) + d.tobytes() + b'\x26' + struct.pack('<H', len(stoffe))
    for s in stoffe: nm = s['tex'].encode('cp1252'); b += struct.pack('<11f', *s['diffus'], *s['glanz'], *s['leucht'], s['kraft']) + bytes([len(nm)]) + nm
    b += b'\x79' + (np.eye(4) if rahmen is None else A(rahmen)).astype('<f4').tobytes()
    with open(datei, 'wb') as f: f.write(b)
    return len(b)


def lies(datei):
    """Datei wieder einlesen → dict mit P, N, U, T, M, stoffe, rahmen in unseren Achsen."""
    b = open(datei, 'rb').read(); assert b[:2] == b'\x84\x19' and b[2] == 1, datei; i = 3; r = dict(rahmen=None)
    while i < len(b):
        k = b[i]; i += 1
        if k == 0x17: n, = struct.unpack_from('<H', b, i); v = np.frombuffer(b, '<f4', n * 8, i + 2).reshape(n, 8); i += 2 + n * 32; r.update(P=v[:, [0, 2, 1]].astype(float), N=v[:, [3, 5, 4]].astype(float), U=v[:, 6:8].astype(float))
        elif k == 0x49: n, = struct.unpack_from('<H', b, i); d = np.frombuffer(b, '<u2', n * 4, i + 2).reshape(n, 4).astype(int); i += 2 + n * 8; r.update(T=d[:, [0, 2, 1]], M=d[:, 3])
        elif k == 0x26:
            n, = struct.unpack_from('<H', b, i); i += 2; r['stoffe'] = []
            for _ in range(n): f = struct.unpack_from('<11f', b, i); l = b[i + 44]; r['stoffe'].append(stoffsatz(b[i + 45:i + 45 + l].decode('cp1252'), f[:4], f[4:7], f[7:10], f[10])); i += 45 + l
        elif k == 0x79: r['rahmen'] = np.frombuffer(b, '<f4', 16, i).reshape(4, 4).astype(float); i += 64
        else: raise ValueError(f'{datei}: unbekannter Abschnitt {k:#x} bei {i - 1}')
    return r


def pruefe(datei):
    """Fehlerliste: Zählgrenzen, Normalen, Flächenrichtung, leere Dreiecke."""
    r = lies(datei); f = []; P, N, T = r['P'], r['N'], r['T']; k = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); a = np.linalg.norm(k, axis=1); g = a > 1e-10; s = (k * N[T].sum(1)).sum(1)[g] > 0
    if np.abs(np.linalg.norm(N, axis=1) - 1).max() > .01: f.append('Normalenlänge')
    if (a <= 1e-12).mean() > .02: f.append(f'{(a <= 1e-12).sum()} leere Dreiecke')
    if s.mean() < .97: f.append(f'nur {s.mean():.3f} der Flächen passen zur Normale')
    if r['rahmen'] is None or abs(np.linalg.det(r['rahmen'][:3, :3]) - 1) > 1e-4: f.append('Drehrahmen')
    return f, len(P), len(T)


def zerlege(P, N, U, T, M, grenze=MAX):
    """Zu große Netze in Stücke unter der Punktgrenze teilen; doppelte Punkte vorher zusammenfassen."""
    k = np.round(np.c_[P * 1e5, N * 200, U * 16384]).astype(np.int64); _, erst, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); P, N, U, T = P[erst], N[erst], U[erst], inv[T]; g = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, M = T[g], M[g]; aus = []; i = 0
    while i < len(T):
        j = min(len(T), i + grenze)
        while len(np.unique(T[i:j])) > grenze: j = i + int((j - i) * .8)
        q, iv = np.unique(T[i:j], return_inverse=True); aus.append((P[q], N[q], U[q], iv.reshape(-1, 3), M[i:j])); i = j
    return aus
