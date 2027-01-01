"""Große Flächen feiner unterteilen, damit das vorab gerechnete Licht (je Punkt eine Beleuchtungsstärke) weich verläuft.

ebenen() vernetzt ebene Flächen neu mit gleichmäßigen Dreiecken, fein() halbiert danach alle Kanten, die noch zu lang sind. Umrisse bleiben unverändert."""
import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay, QhullError
from shapely.geometry import LineString
from shapely.ops import polygonize
from netz import Netz


def _netz(n, P, N, U, T, F):
    aus = Netz(); aus.mats = list(n.mats); aus._p, aus._n, aus._u, aus._t, aus._m = [P], [N], [U], [T], [F]; aus._z = len(P); return aus


def fein(n, kante, runden=9):
    """Neues Netz ohne Kanten länger als kante (m); gemeinsame Kanten werden auf beiden Seiten gleich geteilt, es entstehen keine Lücken."""
    P, N, U, T, F = n._zus(); T = np.asarray(T, np.int64); P, N, U = (np.asarray(a, float) for a in (P, N, U)); F = np.asarray(F)
    for _ in range(runden):
        K = np.stack([T, np.roll(T, -1, 1)], -1); K = np.sort(K, -1); m = np.linalg.norm(P[K[..., 0]] - P[K[..., 1]], axis=-1) > kante
        if not m.any(): break
        w = m.any(1); neu, art = [T[~w]], [F[~w]]; K, m, T0, F0 = K[w], m[w], T[w], F[w]; k = K[..., 0] * len(P) + K[..., 1]; ek, inv = np.unique(k[m], return_inverse=True); a, b = ek // len(P), ek % len(P); M = np.full(m.shape, -1, np.int64); M[m] = len(P) + inv
        q = N[a] + N[b]; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); P = np.r_[P, (P[a] + P[b]) / 2]; N = np.r_[N, q]; U = np.r_[U, (U[a] + U[b]) / 2]
        for code in range(1, 8):                                   # welche der drei Kanten geteilt werden
            s = (m @ [1, 2, 4]) == code
            if not s.any(): continue
            f = F0[s]; r = {1: 0, 2: 1, 4: 2, 3: 0, 6: 1, 5: 2, 7: 0}[code]; a_, b_, c_ = np.roll(T0[s], -r, 1).T; x, y, z = np.roll(M[s], -r, 1).T
            def d(*e): neu.append(np.stack(e, 1)); art.append(f)
            if code == 7: d(a_, x, z); d(x, b_, y); d(z, y, c_); d(x, y, z)
            elif code in (1, 2, 4): d(a_, x, c_); d(x, b_, c_)
            else:                                                   # zwei Kanten geteilt: Ecke b abschneiden, das Viereck über die kürzere Diagonale teilen
                d(x, b_, y); kurz = (np.linalg.norm(P[x] - P[c_], axis=1) < np.linalg.norm(P[a_] - P[y], axis=1))[:, None]; neu += [np.where(kurz, np.stack([a_, x, c_], 1), np.stack([a_, x, y], 1)), np.where(kurz, np.stack([x, y, c_], 1), np.stack([a_, y, c_], 1))]; art += [f, f]
        T, F = np.concatenate(neu), np.concatenate(art)
    return _netz(n, P, N, U, T, F)


def ebenen(n, kante):
    """Ebene, zusammenhängende Flächen gleichen Stoffs mit gleichmäßigen Dreiecken neu vernetzen; Randkanten werden wie in fein() durch Halbieren geteilt."""
    P, N, U, T, F = n._zus(); T = np.asarray(T, np.int64); F = np.asarray(F); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); l = np.linalg.norm(g, axis=1); g = g / np.maximum(l, 1e-15)[:, None]
    K = np.sort(np.stack([T, np.roll(T, -1, 1)], -1), -1).reshape(-1, 2); k = K[:, 0] * len(P) + K[:, 1]; o = np.argsort(k, kind='stable'); gl = k[o][1:] == k[o][:-1]; a, b = o[:-1][gl] // 3, o[1:][gl] // 3; eben = ((g[a] * g[b]).sum(1) > .999998) & (F[a] == F[b]); a, b = a[eben], b[eben]
    zahl, wer = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(T), len(T))), directed=False); lang = np.linalg.norm(P[K[:, 0]] - P[K[:, 1]], axis=1).reshape(-1, 3).max(1); gross = np.zeros(zahl); np.maximum.at(gross, wer, lang); menge = np.bincount(wer, minlength=zahl); od = np.argsort(wer, kind='stable'); anf = np.r_[0, np.cumsum(menge)]
    weg = np.zeros(len(T), bool); NP, NN, NU, NT, NF = [P], [N], [U], [], []; z = len(P); fehl = 0
    for r in np.nonzero((gross > kante) & (menge > 2))[0]:
        t = od[anf[r]:anf[r + 1]]; q = T[t]; ez = g[t[0]]; ex = P[q[0, 1]] - P[q[0, 0]]; ex = ex / np.linalg.norm(ex); ey = np.cross(ez, ex); o0 = P[q[0, 0]]; E = np.stack([q, np.roll(q, -1, 1)], -1).reshape(-1, 2); ks = np.sort(E, 1); kk = ks[:, 0] * len(P) + ks[:, 1]; _, i0, c = np.unique(kk, return_index=True, return_counts=True); R = ks[i0[c == 1]]
        if len(R) < 3: continue
        v = np.unique(q); p2 = (P[v] - o0) @ np.stack([ex, ey], 1); wo = np.searchsorted(v, R); L = np.linalg.norm(P[R[:, 0]] - P[R[:, 1]], axis=1); st = 2 ** np.maximum(0, np.ceil(np.log2(L / kante - 1e-9))).astype(int)
        A2 = np.c_[p2, np.ones(len(v))]; co = np.linalg.lstsq(A2, U[v], rcond=None)[0]
        if np.abs(A2 @ co - U[v]).max() > 1e-6 * (1 + np.abs(U[v]).max()): fehl += 1; continue
        rp, rn, seg = [p2], [N[v]], []; zz = len(v)
        for (i, j), s in zip(wo, st):
            if s == 1: seg.append((i, j)); continue
            f = (np.arange(1, s) / s)[:, None]; rp.append(p2[i] * (1 - f) + p2[j] * f); m = N[v[i]] * (1 - f) + N[v[j]] * f; rn.append(m / np.linalg.norm(m, axis=1, keepdims=True)); e = [i, *range(zz, zz + s - 1), j]; zz += s - 1; seg += list(zip(e[:-1], e[1:]))
        rp = np.concatenate(rp); rn = np.concatenate(rn); ring = list(polygonize([LineString((rp[i], rp[j])) for i, j in seg]))
        if not ring: fehl += 1; continue
        fl = l[t].sum() / 2; ring = [x for x in ring if shapely.contains_xy(x, *_drin(x))]; pol = shapely.union_all([x for x in ring if _innen(x, p2, q, v)])
        if abs(pol.area - fl) > 1e-6 + 1e-4 * fl: fehl += 1; continue
        x0, y0, x1, y1 = pol.bounds; h = kante * .88; hh = h * .866; G = np.array([(x + h / 2 * (j % 2), y) for j, y in enumerate(np.arange(y0 + hh / 2, y1, hh)) for x in np.arange(x0 + h / 4, x1, h)]).reshape(-1, 2); kern = pol.buffer(-kante * .42); G = G[shapely.contains_xy(kern, G[:, 0], G[:, 1])] if len(G) and not kern.is_empty else np.zeros((0, 2)); Q = np.r_[rp, G]
        try: D = Delaunay(Q).simplices.astype(np.int64)
        except QhullError: fehl += 1; continue
        c = Q[D].mean(1); D = D[shapely.contains_xy(pol, c[:, 0], c[:, 1])]; u, w = Q[D[:, 1]] - Q[D[:, 0]], Q[D[:, 2]] - Q[D[:, 0]]; kr = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; D = np.where((kr > 0)[:, None], D, D[:, [0, 2, 1]])[np.abs(kr) > 1e-12]
        if abs(np.abs(kr).sum() / 2 - fl) > 1e-6 + 1e-4 * fl: fehl += 1; continue
        e = np.sort(np.stack([D, np.roll(D, -1, 1)], -1).reshape(-1, 2), 1); da = set((e[:, 0] * len(Q) + e[:, 1]).tolist())
        if any(min(i, j) * len(Q) + max(i, j) not in da for i, j in seg): fehl += 1; continue
        weg[t] = True; NP.append(o0 + Q[:, :1] * ex + Q[:, 1:] * ey); NN.append(np.r_[rn, np.tile(ez, (len(G), 1))]); NU.append(np.c_[Q, np.ones(len(Q))] @ co); NT.append(D + z); NF.append(np.full(len(D), F[t[0]])); z += len(Q)
    ebenen.fehl = fehl; return _netz(n, np.concatenate(NP), np.concatenate(NN), np.concatenate(NU), np.concatenate([T[~weg], *NT]), np.concatenate([F[~weg], *NF]))


def _drin(x): p = x.representative_point(); return p.x, p.y
def _innen(x, p2, q, v):
    """Liegt der Ring x in der Fläche (und ist kein Loch)?"""
    a, b = _drin(x); t = p2[np.searchsorted(v, q)]; s = lambda i, j: (t[:, j, 0] - t[:, i, 0]) * (b - t[:, i, 1]) - (t[:, j, 1] - t[:, i, 1]) * (a - t[:, i, 0]); w = np.stack([s(0, 1), s(1, 2), s(2, 0)], 1); return bool(((w >= -1e-12).all(1) | (w <= 1e-12).all(1)).any())


def verfeinere(n, kante): return fein(ebenen(n, kante), kante * 1.02)
