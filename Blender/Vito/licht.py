"""Eingerechnetes Licht: Himmelslicht durch die Fenster, Schatten in Ecken und Rückstrahlung, mit Blender Cycles je Punkt gerechnet.

Jeder Punkt eines einfarbigen Stoffs bekommt einen Helligkeitswert 0–1; er wandert als Bildkoordinate auf den Verlauf seiner Farbe in der
Farbtafel (stoffe.farbtafel). Das Spiel braucht dafür nichts Zusätzliches. Gemusterte Stoffe (Sitzbezug) bekommen eine hauchdünne, weich
durchsichtige Schattenhaut (Stoff 'schatten'). Drehende Teile (Lenkrad, Räder) werden über vier Stellungen gemittelt.
Im Innenraum kommen die weichen Glanzlichter dazu, wie sie der Fahrer von seinem Platz aus sieht (AUGE).
Das Ergebnis liegt im Zwischenspeicher (merk.ORT); neu gerechnet wird nur, wenn sich die Form ändert."""
import hashlib, math, os, sys, time
import numpy as np
from netz import *
from stoffe import S, ist_uni, farb_uv, F0, F1, HOCH
import merk

A = np.asarray
ZEIGE = dict(MB_Seite=2, TFT_Seite=2)       # Wert der Schaltvariablen beim Rechnen, sonst 0
OHNE = {'klick', 'text', 'ziel', 'led_maske', 'halttext', 'linien', 'symbol', 'symbol_d', 'symbol_an', 'regen', 'regen_w', 'regen_r', 'schriftzug', 'schatten', 'leder_loch', 'fuge'}
DREHT = ('Lenkrad', 'Wheel_Rotation')
BODEN = .30                                 # Rückstrahlung der Straße
AUGE = (-.432, .260, 1.480)                 # Auge des Fahrers; von hier aus gelten die Glanzlichter
BLENDE = 1 / .42                            # Belichtung der Glanzlichter
KASTEN = (1.5, -.70, -.70, .70, -.10, 1.555)  # Lichtkasten für die Glanzlichter: Stärke, x0, y0, x1, y1, Höhe
GLANZ_AB = -1.2                             # Glanzlichter nur für Punkte mit y > GLANZ_AB
HAUT = ('s_mitte',)                         # gemusterte Stoffe, die eine Schattenhaut bekommen
HAUT_KANTE = .055                           # größte Kantenlänge dieser Haut
DURCH = dict(glas=(.62, .68, .67), glasklar=(.88, .92, .91), klarglas=(.9, .9, .9), klarglas2=(.9, .9, .9), lampenglas_i=(.9, .9, .9))      # Scheiben: Farbe des durchgelassenen Lichts


def hell(m): return m == 'schatten' or (m in S and ist_uni(m) and S[m]['leucht'] < 1)


# ---------------------------------------------------------------- Netz vorbereiten
def feiner(n, kante, schmal=.018):
    """Kanten halbieren, die länger sind als kante(Ort) (nur Stoffe mit eingerechnetem Licht, schmale Splitter bleiben ganz); eine geteilte Kante wird bei allen Nachbarn geteilt, es entstehen keine Spalten."""
    P, N, U, T, M = n._zus(); w = np.isin(M, [i for i, m in enumerate(n.mats) if hell(m)])
    for _ in range(10):
        Q = P[T]; e = np.roll(Q, -1, 1); l = np.linalg.norm(e - Q, axis=2); hoch = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) / np.maximum(l.max(1), 1e-9); k = (l > kante(((e + Q) / 2).reshape(-1, 3)).reshape(-1, 3)) & (w & (hoch > schmal))[:, None]
        if not k.any(): break
        o = np.unique(np.round(P / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); a, b = T, np.roll(T, -1, 1); g = lambda x, y: np.minimum(x, y).astype(np.int64) * len(P) + np.maximum(x, y); so = g(o[a], o[b]); k = np.isin(so, np.unique(so[k])); s = g(a, b); u, inv = np.unique(s[k], return_inverse=True); i, j = u // len(P), u % len(P); m = np.full(T.shape, -1); m[k] = len(P) + inv; P = np.r_[P, (P[i] + P[j]) / 2]; N = np.r_[N, einheit(N[i] + N[j])]; U = np.r_[U, (U[i] + U[j]) / 2]; z = k.sum(1); L, MM, W = [T[z == 0]], [M[z == 0]], [w[z == 0]]
        def rolle(q, r): return np.take_along_axis(q, (np.arange(3) + r[:, None]) % 3, 1)
        for z_ in (1, 2, 3):
            q = z == z_
            if not q.any(): continue
            r = k[q].argmax(1) if z_ == 1 else ((~k[q]).argmax(1) + 1) % 3 if z_ == 2 else np.zeros(q.sum(), int); t, h = rolle(T[q], r), rolle(m[q], r); v0, v1, v2 = t.T; h0, h1, h2 = h.T
            if z_ == 1: neu = [(v0, h0, v2), (h0, v1, v2)]
            elif z_ == 3: neu = [(v0, h0, h2), (h0, v1, h1), (h2, h1, v2), (h0, h1, h2)]
            else: c = np.linalg.norm(P[v0] - P[h1], axis=1) < np.linalg.norm(P[h0] - P[v2], axis=1); neu = [(h0, v1, h1), (v0, h0, np.where(c, h1, v2)), (np.where(c, v0, h0), h1, v2)]
            for d in neu: L.append(np.stack(d, 1)); MM.append(M[q]); W.append(w[q])
        T, M, w = np.concatenate(L), np.concatenate(MM), np.concatenate(W)
    r = Netz(); r.mats = list(n.mats); r._p, r._n, r._u, r._t, r._m, r._z = [P], [N], [U], [T], [M], len(P); return r


def kante_innen(p): return np.where(p[:, 1] > .25, .060, np.where(p[:, 1] > -.35, .100, .160))
def kante_aussen(p): return np.full(len(p), .220)


def getrennt(n):
    """Jeder Stoff bekommt eigene Punkte."""
    q = Netz()
    for m in n.mats:
        a = n.nur(m)
        if len(a): q += a.kopie()
    return q


def vorbereite(T):
    """Alle Teile nach Stoffen trennen, Sitzbezug mit Schattenhaut versehen, große Flächen fein genug teilen."""
    for t in T:
        n = getrennt(t.netz); h = [m for m in HAUT if m in n.mats]; s = n.nur(*h) if h else Netz()
        if len(s): s = s.kopie(mat='schatten'); s.setze(P=s.P + s.N * .0004); n += feiner(s, lambda p: np.full(len(p), HAUT_KANTE), .010)
        t.netz = getrennt(feiner(n, kante_innen if t.innen else kante_aussen))


# ---------------------------------------------------------------- Messpunkte
def drehung(t, D):
    """(Ort, Achse) des Lenkrads oder Rads, an dem das Teil hängt, sonst None."""
    while t is not None:
        for a in t.anim:
            if a['art'] == 'rot' and a['var'].startswith(DREHT): return tuple(np.round(A(a['ort'], float), 5)), tuple(np.round(einheit(A(a['achse'], float)), 5))
        t = D.get(t.eltern) if t.eltern else None
    return None


def proben(n):
    """Messpunkte: ein Stück vom Punkt zur Mitte der angrenzenden Dreiecke gerückt und etwas abgehoben."""
    P, N, U, T, M = n._zus(); w = np.isin(M, [i for i, m in enumerate(n.mats) if hell(m)]); v = np.zeros(len(P), bool); v[T[w].ravel()] = True; c = P[T].mean(1); k = np.bincount(T.ravel(), minlength=len(P)); s = np.stack([np.bincount(T.ravel(), np.repeat(c[:, i], 3), len(P)) for i in range(3)], 1) / np.maximum(k, 1)[:, None] - P; l = np.linalg.norm(s, axis=1); s = s * (np.minimum(l * .30, .006) / np.maximum(l, 1e-9))[:, None]; return v, P + s + N * .0015, N


# ---------------------------------------------------------------- Cycles
def _netz(bpy, name, P, T, M=None, mats=()):
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype=np.int32))
    for m in mats: me.materials.append(m)
    if M is not None: me.polygons.foreach_set('material_index', M.astype(np.int32))
    me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def _stoff(bpy, name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; q = S.get(name) or S[next(iter(S))]; aus = nt.nodes['Material Output']; nt.nodes.remove(nt.nodes['Principled BSDF'])
    if name in DURCH: b = nt.nodes.new('ShaderNodeBsdfTransparent'); b.inputs[0].default_value = (*DURCH[name], 1)
    else: b = nt.nodes.new('ShaderNodeBsdfDiffuse'); f = np.clip(A(q['farbe'], float) * (.8 if q['metall'] else 1), 0, .85); b.inputs[0].default_value = (*f, 1)
    nt.links.new(b.outputs[0], aus.inputs[0]); return m


def rechne(gruppen, proben_, spp=512, faeden=None, glanz=None):
    """gruppen: Liste (Dreh oder None, P, T, M, Stoffnamen); proben_: Liste (Dreh oder None, P, N). Liefert je Probe die Beleuchtungsstärke (freier Himmel = 1).
    glanz: (P, N, Rauheit) – Punkte, für die zusätzlich die gespiegelte Helligkeit vom Auge aus gerechnet wird; dann Ergebnis (Liste, Feld)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 7; c.diffuse_bounces = 5; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 0; sc.render.threads_mode = 'FIXED'; sc.render.threads = faeden or os.cpu_count(); dreh = []
    for i, (d, P, T, M, mats) in enumerate(gruppen):
        o = _netz(bpy, f'g{i}', P, T, M, [_stoff(bpy, m) for m in mats])
        if d is not None: dreh.append((o, d))
    st = bpy.data.materials.new('strasse'); st.use_nodes = True; st.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (BODEN,) * 3 + (1,); st.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1; q = 40.; _netz(bpy, 'strasse', A([(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)]) + [0, 0, .02], A([(0, 1, 2), (0, 2, 3)]), None, [st])
    m = bpy.data.materials.new('probe'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, 1, 1, 1); ti = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = ti
    def backe(P, N, mat, knoten, art, rau=None):
        """Je Punkt ein winziges Dreieck auf einem eigenen Bildpunkt."""
        W = int(math.ceil(math.sqrt(len(P)))); a = einheit(np.cross(N, np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]))); e = np.cross(N, a); r = .0012; V = np.stack([P + r * (a * math.cos(g) + e * math.sin(g)) for g in (-2.618, -.5236, 1.5708)], 1).reshape(-1, 3); o = _netz(bpy, 'proben', V, np.arange(len(V)).reshape(-1, 3), None, [mat])
        k = np.arange(len(P)); x, y = k % W, k // W; uv = np.stack([np.c_[x + .02, y + .10], np.c_[x + .98, y + .10], np.c_[x + .5, y + .98]], 1).reshape(-1, 2) / W; o.data.uv_layers.new(name='uv').data.foreach_set('uv', uv.astype(np.float32).ravel()); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
        if rau is not None: o.data.attributes.new('rau', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(rau, 3).astype(np.float32))
        im = bpy.data.images.new('l', W, W, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; knoten.image = im; [x_.select_set(False) for x_ in bpy.context.view_layer.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type=art, pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True); px = np.empty(W * W * 4, np.float32); im.pixels.foreach_get(px); v = px.reshape(-1, 4)[:len(P), :3].mean(1); bpy.data.objects.remove(o); bpy.data.images.remove(im); return v
    summe = [np.zeros(len(p[1])) for p in proben_]
    for lage in range(4):
        L = [i for i, p in enumerate(proben_) if len(p[1]) and (lage == 0 or p[0] is not None)]
        if not L: break
        for o, d in dreh: o.matrix_world = _matrix(d, lage)
        PP, NN = [], []
        for i in L: d, P, N = proben_[i]; R = np.eye(4) if d is None else A(_matrix(d, lage)); PP.append(P @ R[:3, :3].T + R[:3, 3]); NN.append(N @ R[:3, :3].T)
        v = backe(np.concatenate(PP), np.concatenate(NN), m, ti, 'DIFFUSE'); z = 0
        for i, p in zip(L, PP): summe[i] += v[z:z + len(p)]; z += len(p)
    summe = [s / (4 if p[0] is not None else 1) for s, p in zip(summe, proben_)]
    if glanz is None: return summe
    for o, d in dreh: o.matrix_world = _matrix(d, 0)
    ka = bpy.data.objects.new('auge', bpy.data.cameras.new('auge')); ka.location = AUGE; sc.collection.objects.link(ka); sc.camera = ka; sc.render.bake.view_from = 'ACTIVE_CAMERA'; c.samples = max(32, spp // 2)
    # weicher Lichtkasten unter dem Himmel, den nur die Glanzlichter sehen (wie das Dachlicht auf dem Werksfoto)
    k = bpy.data.materials.new('kasten'); k.use_nodes = True; nt = k.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = KASTEN[0]; nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0]); x0, y0, x1, y1, z_ = KASTEN[1:]; o = _netz(bpy, 'kasten', A([(x0, y0, z_), (x1, y0, z_), (x1, y1, z_), (x0, y1, z_)], float), A([(0, 2, 1), (0, 3, 2)]), None, [k]); o.visible_camera = o.visible_diffuse = o.visible_shadow = o.visible_transmission = False
    g = bpy.data.materials.new('glanz'); g.use_nodes = True; nt = g.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); b = nt.nodes.new('ShaderNodeBsdfAnisotropic'); b.inputs['Color'].default_value = (1, 1, 1, 1); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'rau'; nt.links.new(at.outputs['Fac'], b.inputs['Roughness']); nt.links.new(b.outputs[0], nt.nodes['Material Output'].inputs[0]); tj = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = tj
    return summe, backe(glanz[0], glanz[1], g, tj, 'GLOSSY', glanz[2])


def _matrix(d, lage):
    from mathutils import Matrix, Vector
    o = Vector(d[0]); return Matrix.Translation(o) @ Matrix.Rotation(math.pi / 2 * lage, 4, Vector(d[1])) @ Matrix.Translation(-o)


# ---------------------------------------------------------------- Glätten und Tonwert
def glaette(P, N, E, runden=2, weit=1.):
    """Rauschen wegmitteln: Nachbarn auf derselben Fläche (gleiche Richtung, gleiche Ebene); der Umkreis richtet sich nach dem Punktabstand."""
    from scipy.spatial import cKDTree
    k = min(24, len(P))
    if k < 8: return E
    d, i = cKDTree(P).query(P, k=k, distance_upper_bound=.09); g = i < len(P); i = np.where(g, i, 0); d = np.where(g, d, 1); r = np.clip(1.7 * d[:, 7], .012, .075)[:, None] * weit
    for _ in range(runden): v = P[i] - P[:, None]; w = np.exp(-2.2 * (d / r) ** 2) * np.clip((N[i] * N[:, None]).sum(2), 0, 1) ** 6 * (np.abs((v * N[:, None]).sum(2)) < .0022 + .06 * d) * g; E = (E[i] * w).sum(1) / np.maximum(w.sum(1), 1e-9)
    return E


def ton(E, N, innen):
    """Beleuchtungsstärke → Helligkeitsfaktor der Farbe (in Bildwerten)."""
    if innen: f = .04 + .96 * ((np.maximum(E, 0) + .012) / .30) ** .42; return np.where(f < .85, f, .85 + .30 * (1 - np.exp(-(f - .85) / .30)))
    frei = (1 + N[:, 2]) / 2 + BODEN * (1 - N[:, 2]) / 2; return .40 + .60 * np.clip(E / np.maximum(frei, .05), 0, 1) ** .8


def spiegelung(P, N, q):
    """Anteil des gespiegelten Lichts zum Auge (Fresnel, bei rauen Stoffen flacher); an streifenden Kanten weich auslaufend."""
    w = np.clip((einheit(A(AUGE) - P) * N).sum(1), 0, 1); r = q['rauh']; s = np.clip(w / .16, 0, 1); s = s * s * (3 - 2 * s)
    if q['metall'] > .3: return s * (.80 + .20 * (1 - w) ** 5)
    f0 = .045 if r > .35 else .012; return s * (f0 + (max(1 - r, f0) - f0) * (1 - w) ** 5 * (1 if r > .35 else .45)) * np.clip((1.02 - r) / .45, 0, 1)


def glanzlicht(name, f, s):
    """Helligkeitsfaktor f und gespiegeltes Licht s (linear) → Aufhellung im Bildwert."""
    from stoffe import srgb
    c = float(np.mean(S[name]['farbe'])); m = c * np.maximum(f, 0) ** 2.2; h = srgb(np.clip(m + s * BLENDE, 0, 1)) - srgb(np.clip(m, 0, 1)); return HOCH * (1 - np.exp(-h / HOCH))


def _rauh(n, v):
    r = np.ones(len(v)); r[n.T.ravel()] = np.repeat(A([S[m]['rauh'] if m in S else 1. for m in n.mats])[n.M], 3); return r[v]


def anwenden(T, spp=int(os.environ.get('VITO_LICHT', 512)), melde=print):
    """Teile (vor bau.strasse) vorbereiten und die Helligkeit als Bildkoordinate eintragen. Setzt t.hell = True."""
    vorbereite(T); D = {t.name: t for t in T}; h = hashlib.sha1(f'{spp} 5 {AUGE} {KASTEN} {sorted((m, S[m]["rauh"]) for m in S)}'.encode()); pr, wer, G = [], [], {}
    for t in T:
        if not len(t.netz): continue
        d = drehung(t, D); v, P, N = proben(t.netz)
        if v.any(): pr.append((d, P[v], N[v])); wer.append((t, v))
        n = t.netz.ohne(*OHNE); s = t.sichtbar; w = () if s is None else s[1] if isinstance(s[1], (tuple, list)) else (s[1],)
        if len(n) and (s is None or ZEIGE.get(s[0], 0) in w): G.setdefault(d, Netz()).anhang(n)
        P, N, U, F, M = t.netz._zus(); h.update(repr((t.name, d, t.netz.mats, t.sichtbar)).encode()); [h.update(np.ascontiguousarray(q).tobytes()) for q in (np.round(P, 5), np.round(N, 3), F, M)]
    p = os.path.join(merk.ORT, f'licht_{h.hexdigest()}.npz'); t0 = time.time()
    # Punkte im Innenraum, die der Fahrer sehen kann und die glänzen
    R = np.concatenate([_rauh(t.netz, v) for t, v in wer]); PG, NG = np.concatenate([q[1] for q in pr]), np.concatenate([q[2] for q in pr]); g = np.concatenate([np.full(v.sum(), bool(t.innen)) for t, v in wer]) & (R < .93) & (((A(AUGE) - PG) * NG).sum(1) > 0) & (PG[:, 1] > GLANZ_AB)
    if os.path.exists(p): E, G = (q := np.load(p))['E'], q['G']
    else:
        E, gg = rechne([(d, n.P, n.T, n.M, n.mats) for d, n in G.items()], pr, spp, None, (PG[g], NG[g], np.maximum(R[g], .20))); E = np.concatenate(E).astype(np.float32); G = np.zeros(len(E), np.float32); G[g] = gg; os.makedirs(merk.ORT, exist_ok=True); np.savez_compressed(p, E=E, G=G); melde('Licht gerechnet:', len(E), 'Punkte,', int(g.sum()), 'mit Glanz', f'{time.time() - t0:.0f} s')
    z = 0
    for (t, v), (d, P, N) in zip(wer, pr):
        e, gl = E[z:z + len(P)], G[z:z + len(P)]; z += len(P); e = glaette(P, N, e); gl = glaette(P, N, gl, 1, .8); f = np.ones(len(v)); f[v] = ton(e, N, t.innen); s = np.zeros(len(v)); s[v] = gl; O = np.zeros((len(v), 3)); O[v] = P; NN = np.zeros((len(v), 3)); NN[v] = N; n = t.netz; M = np.zeros(len(v), int); M[n.T.ravel()] = np.repeat(n.M, 3); U = n.U.copy()
        for i, m in enumerate(n.mats):
            q = (M == i) & v
            if not q.any(): continue
            if m == 'schatten': U[q] = schatten_uv(f[q]); continue
            k = .62 if t.innen and S[m]['metall'] > .3 else 1.; U[q] = farb_uv(m, f[q] * k, glanzlicht(m, f[q] * k, glaette(O[q], NN[q], s[q] * spiegelung(O[q], NN[q], S[m]), 2, 1.25)) if t.innen else 0)
        n.setze(U=U)
    for t in T: t.hell = True
    return T


def schatten_uv(f): return np.c_[np.clip(1 - f, 0, 1) * .96875 + .015625, np.full(len(f), .5)]


def schattenbild():
    """Schwarz, von links (durchsichtig) nach rechts (deckend); u = 1 − Helligkeit."""
    from PIL import Image
    a = np.zeros((16, 256, 4), np.uint8); a[..., 3] = np.round(np.clip((np.arange(256) + .5 - 4) / 248, 0, 1) * 255); return Image.fromarray(a, 'RGBA')


def lederbild(n=128, k=4):
    """Lochleder: k × k versetzte Löcher je Kachel, dazu feine Narbung; schwarz mit Alpha, wiederholbar."""
    from PIL import Image
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * k; r = np.random.default_rng(3); z = np.fft.irfft2(np.fft.rfft2(r.normal(0, 1, (n, n))) * np.exp(-((np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.rfftfreq(n), indexing='ij')) - .12) / .05) ** 2), (n, n)); z /= z.std(); a = .10 + .05 * z
    for v in (0, .5): d = np.hypot((x + v) % 1 - .5, (y + v) % 1 - .5); a = np.maximum(a, .62 * np.clip((.17 - d) / .06, 0, 1))
    b = np.zeros((n, n, 4), np.uint8); b[..., 3] = np.round(np.clip(a, 0, 1) * 255); return Image.fromarray(b, 'RGBA')
