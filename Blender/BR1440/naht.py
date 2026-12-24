"""Haarrisse zwischen Flächenstücken schließen.

Stoßen zwei Stücke aneinander, deren Randpunkte nicht übereinstimmen (T-Stöße), blitzt an der Naht einzelne Pixel weit der
Hintergrund durch. naehte() legt fast gleiche Randpunkte exakt aufeinander und fügt jeder Randkante die Randpunkte der
Nachbarn hinzu, die auf ihr liegen. Normalen und UV werden längs der Kante gemittelt; die Form ändert sich höchstens um tol."""
import numpy as np
from mathutils.kdtree import KDTree


def _dreiecke(f, n, uv):
    """Vieleck als Dreiecke; Vierecke an der kürzeren Diagonale geteilt wird nicht nötig, weil nur Kanten zählen."""
    for i in range(1, len(f) - 1): yield (f[0], f[i], f[i + 1]), (n[0], n[i], n[i + 1]), None if uv is None else (uv[0], uv[i], uv[i + 1])


def _baum(P):
    b = KDTree(len(P))
    for i, p in enumerate(P): b.insert(p, i)
    b.balance(); return b


def naehte(netze, tol=4e-4, gleich=3e-5, stueck=0.08):
    """netze = MeshBuilder im gleichen Bezugssystem. Rückgabe (eingefügte Punkte, zusätzliche Dreiecke)."""
    netze = [m for m in netze if len(m)]
    if not netze: return 0, 0
    P = np.concatenate([np.asarray(m.verts, float) for m in netze]); basis = np.cumsum([0] + [len(m.verts) for m in netze])

    def rand():
        """Punktnummern nach Lage, Randkanten als [(Netz, Fläche, Ecke, a, b)]"""
        _, w = np.unique(np.round(P, 7), axis=0, return_inverse=True); w = w.ravel(); A, B, O = [], [], []
        for k, m in enumerate(netze):
            z = np.array([len(f) for f in m.faces]); a = np.concatenate([np.asarray(f) for f in m.faces]) + basis[k]; ende = np.cumsum(z); s = np.arange(len(a)) + 1; s[ende - 1] = ende - z; A.append(a); B.append(a[s]); O.append(np.column_stack([np.full(len(a), k), np.repeat(np.arange(len(z)), z), np.arange(len(a)) - np.repeat(ende - z, z)]))
        A, B, O = np.concatenate(A), np.concatenate(B), np.concatenate(O); wa, wb = w[A], w[B]; ok = wa != wb; s = np.minimum(wa, wb).astype(np.int64) * len(P) + np.maximum(wa, wb); _, inv, zahl = np.unique(s, return_inverse=True, return_counts=True); r = ok & (zahl[inv.ravel()] == 1); return w, A[r], B[r], O[r]
    w, A, B, O = rand()
    if not len(A): return 0, 0
    # fast gleiche Randpunkte zusammenlegen
    rp = np.unique(np.concatenate([w[A], w[B]])); erst = np.zeros(w.max() + 1, int); erst[w[::-1]] = np.arange(len(P))[::-1]; Q = P[erst[rp]]; b = _baum(Q); ziel = np.arange(len(rp))
    for i, q in enumerate(Q):
        if ziel[i] != i: continue
        for _, j, d in b.find_range(q, gleich):
            if j > i and ziel[j] == j: ziel[j] = i
    neu = P[erst].copy(); neu[rp] = Q[ziel]; P = neu[w]
    w, A, B, O = rand(); rp = np.unique(np.concatenate([A, B])); _, i = np.unique(w[rp], return_index=True); rp = rp[i]; Q = P[rp]; b = _baum(Q); wq = w[rp]; plus = {}; punkte = 0
    for a, e, (k, f, c) in zip(A, B, O):
        p, q = P[a], P[e]; r = q - p; L = float(np.sqrt(r @ r))
        if L < 3 * tol: continue
        n = max(1, int(np.ceil(L / stueck))); fund = set()
        for j in range(n): fund.update(i for _, i, _ in b.find_range(p + r * ((j + .5) / n), L / n / 2 + tol))
        if len(fund) < 3: continue
        fund = np.fromiter(fund, int); fund = fund[(wq[fund] != w[a]) & (wq[fund] != w[e])]; d = Q[fund] - p; t = d @ r / (L * L); ab = np.linalg.norm(d - t[:, None] * r, axis=1); g = (ab < tol) & (t * L > tol) & ((1 - t) * L > tol)
        if not g.any(): continue
        o = np.argsort(t[g]); plus.setdefault((k, f), {})[c] = [(float(t_), Q[i_]) for t_, i_ in zip(t[g][o], fund[g][o])]; punkte += int(g.sum())
    # Punkte zurückschreiben, betroffene Flächen aufteilen
    mehr = 0
    for k, m in enumerate(netze):
        m.verts = P[basis[k]:basis[k + 1]].tolist(); teile = {f: v for (kk, f), v in plus.items() if kk == k}
        if not teile: continue
        F, X, N, U = [], [], [], []
        for fi, f in enumerate(m.faces):
            n, uv = m.lnorm[fi], m.uvs[fi]
            if fi not in teile: F.append(f); X.append(m.fmat[fi]); N.append(n); U.append(uv); continue
            z = len(f); T = teile[fi]; V = []           # Vieleck mit eingefügten Punkten je Kante: (Punkt, Normale, UV)
            ecke = lambda i: (f[i], np.asarray(n[i], float), None if uv is None else np.asarray(uv[i], float)); K = {}
            for c in range(z):
                l = []
                for t, q in T.get(c, ()):
                    a, e = ecke(c), ecke((c + 1) % z); nn = a[1] * (1 - t) + e[1] * t; nn = nn / max(np.linalg.norm(nn), 1e-12); m.verts.append(q.tolist()); l.append((len(m.verts) - 1, nn, None if uv is None else a[2] * (1 - t) + e[2] * t))
                K[c] = l
            dr = [((0, i, i + 1), (K[0] if i == 1 else [], K[i], K[z - 1] if i == z - 2 else [])) for i in range(1, z - 1)]; vorher = len(F); stapel = [([ecke(q) for q in e], list(l)) for e, l in dr]
            while stapel:
                e, l = stapel.pop(); j = next((i for i in range(3) if l[i]), None)
                if j is None: F.append([q[0] for q in e]); X.append(m.fmat[fi]); N.append([q[1] for q in e]); U.append(None if uv is None else [q[2] for q in e]); continue
                a, b_, c = e[j], e[(j + 1) % 3], e[(j + 2) % 3]; kette = [a] + l[j] + [b_]; bc, ca = l[(j + 1) % 3], l[(j + 2) % 3]; h = len(kette) - 1
                for i in range(h): stapel.append(([kette[i], kette[i + 1], c], [[], bc if i == h - 1 else [], ca if i == 0 else []]))
            mehr += len(F) - vorher - (z - 2)
        m.faces, m.fmat, m.lnorm, m.uvs = F, X, N, U
    return punkte, mehr
