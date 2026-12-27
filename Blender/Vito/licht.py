"""Eingerechnetes Licht: Himmelslicht durch die Fenster, Schatten in Ecken und Rückstrahlung, mit Blender Cycles je Punkt gerechnet.

Jeder Punkt eines einfarbigen Stoffs bekommt einen Helligkeitswert 0–1; er wandert als Bildkoordinate auf den Verlauf seiner Farbe in der
Farbtafel (stoffe.farbtafel). Das Spiel braucht dafür nichts Zusätzliches. Gemusterte Stoffe (Sitzbezug) bekommen eine hauchdünne, weich
durchsichtige Schattenhaut (Stoff 'schatten'). Drehende Teile (Lenkrad, Räder) werden über vier Stellungen gemittelt.
Das Ergebnis liegt im Zwischenspeicher (merk.ORT); neu gerechnet wird nur, wenn sich die Form ändert."""
import hashlib, math, os, sys, time
import numpy as np
from netz import *
from stoffe import S, ist_uni, farb_uv, F0, F1
import merk

A = np.asarray
ZEIGE = dict(MB_Seite=2, TFT_Seite=2)       # Wert der Schaltvariablen beim Rechnen, sonst 0
OHNE = {'klick', 'text', 'ziel', 'led_maske', 'halttext', 'linien', 'symbol', 'symbol_d', 'symbol_an', 'regen', 'regen_w', 'regen_r', 'schriftzug', 'schatten'}
DREHT = ('Lenkrad', 'Wheel_Rotation')
BODEN = .30                                 # Rückstrahlung der Straße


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
        n = getrennt(t.netz); s = n.nur('s_mitte') if 's_mitte' in n.mats else Netz()
        if len(s): s = s.kopie(mat='schatten'); s.setze(P=s.P + s.N * .0004); n += feiner(s, lambda p: np.full(len(p), .055), .010)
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
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; q = S.get(name) or S['lack']; aus = nt.nodes['Material Output']; nt.nodes.remove(nt.nodes['Principled BSDF'])
    if name in ('glas', 'glasklar', 'klarglas', 'klarglas2', 'lampenglas_i'): b = nt.nodes.new('ShaderNodeBsdfTransparent'); b.inputs[0].default_value = (*{'glas': (.62, .68, .67), 'glasklar': (.88, .92, .91)}.get(name, (.9, .9, .9)), 1)
    else: b = nt.nodes.new('ShaderNodeBsdfDiffuse'); f = np.clip(A(q['farbe'], float) * (.8 if q['metall'] else 1), 0, .85); b.inputs[0].default_value = (*f, 1)
    nt.links.new(b.outputs[0], aus.inputs[0]); return m


def rechne(gruppen, proben_, spp=512, faeden=None):
    """gruppen: Liste (Dreh oder None, P, T, M, Stoffnamen); proben_: Liste (Dreh oder None, P, N). Liefert je Probe die Beleuchtungsstärke (freier Himmel = 1)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 7; c.diffuse_bounces = 5; c.transparent_max_bounces = 12; c.sample_clamp_indirect = 0; sc.render.threads_mode = 'FIXED'; sc.render.threads = faeden or os.cpu_count(); dreh = []
    for i, (d, P, T, M, mats) in enumerate(gruppen):
        o = _netz(bpy, f'g{i}', P, T, M, [_stoff(bpy, m) for m in mats])
        if d is not None: dreh.append((o, d))
    st = bpy.data.materials.new('strasse'); st.use_nodes = True; st.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (BODEN,) * 3 + (1,); st.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1; q = 40.; _netz(bpy, 'strasse', A([(-q, -q, 0), (q, -q, 0), (q, q, 0), (-q, q, 0)]) + [0, 0, .02], A([(0, 1, 2), (0, 2, 3)]), None, [st])
    m = bpy.data.materials.new('probe'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, 1, 1, 1); ti = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = ti
    summe = [np.zeros(len(p[1])) for p in proben_]
    for lage in range(4):
        L = [i for i, p in enumerate(proben_) if len(p[1]) and (lage == 0 or p[0] is not None)]
        if not L: break
        for o, d in dreh: o.matrix_world = _matrix(d, lage)
        PP, NN = [], []
        for i in L: d, P, N = proben_[i]; R = np.eye(4) if d is None else A(_matrix(d, lage)); PP.append(P @ R[:3, :3].T + R[:3, 3]); NN.append(N @ R[:3, :3].T)
        P, N = np.concatenate(PP), np.concatenate(NN); W = int(math.ceil(math.sqrt(len(P)))); a = einheit(np.cross(N, np.where(np.abs(N[:, :1]) < .8, [[1., 0, 0]], [[0, 1., 0]]))); e = np.cross(N, a); r = .0012; V = np.stack([P + r * (a * math.cos(g) + e * math.sin(g)) for g in (-2.618, -.5236, 1.5708)], 1).reshape(-1, 3); o = _netz(bpy, 'proben', V, np.arange(len(V)).reshape(-1, 3), None, [m])
        k = np.arange(len(P)); x, y = k % W, k // W; uv = np.stack([np.c_[x + .02, y + .10], np.c_[x + .98, y + .10], np.c_[x + .5, y + .98]], 1).reshape(-1, 2) / W; o.data.uv_layers.new(name='uv').data.foreach_set('uv', uv.astype(np.float32).ravel()); o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
        im = bpy.data.images.new('l', W, W, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; ti.image = im; [x_.select_set(False) for x_ in bpy.context.view_layer.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True); px = np.empty(W * W * 4, np.float32); im.pixels.foreach_get(px); v = px.reshape(-1, 4)[:len(P), :3].mean(1); z = 0
        for i, p in zip(L, PP): summe[i] += v[z:z + len(p)]; z += len(p)
        bpy.data.objects.remove(o); bpy.data.images.remove(im)
    return [s / (4 if p[0] is not None else 1) for s, p in zip(summe, proben_)]


def _matrix(d, lage):
    from mathutils import Matrix, Vector
    o = Vector(d[0]); return Matrix.Translation(o) @ Matrix.Rotation(math.pi / 2 * lage, 4, Vector(d[1])) @ Matrix.Translation(-o)


# ---------------------------------------------------------------- Glätten und Tonwert
def glaette(P, N, E):
    """Rauschen wegmitteln: Nachbarn auf derselben Fläche (gleiche Richtung, gleiche Ebene); der Umkreis richtet sich nach dem Punktabstand."""
    from scipy.spatial import cKDTree
    k = min(24, len(P))
    if k < 8: return E
    d, i = cKDTree(P).query(P, k=k, distance_upper_bound=.09); g = i < len(P); i = np.where(g, i, 0); d = np.where(g, d, 1); r = np.clip(1.7 * d[:, 7], .012, .075)[:, None]
    for _ in range(2): v = P[i] - P[:, None]; w = np.exp(-2.2 * (d / r) ** 2) * np.clip((N[i] * N[:, None]).sum(2), 0, 1) ** 6 * (np.abs((v * N[:, None]).sum(2)) < .0022 + .06 * d) * g; E = (E[i] * w).sum(1) / np.maximum(w.sum(1), 1e-9)
    return E


def ton(E, N, innen):
    """Beleuchtungsstärke → Helligkeitsfaktor der Farbe (in Bildwerten)."""
    if innen: return .06 + .94 * (np.maximum(E, 0) / .42) ** .45
    frei = (1 + N[:, 2]) / 2 + BODEN * (1 - N[:, 2]) / 2; return .40 + .60 * np.clip(E / np.maximum(frei, .05), 0, 1) ** .8


def anwenden(T, spp=int(os.environ.get('VITO_LICHT', 512)), melde=print):
    """Teile (vor bau.strasse) vorbereiten und die Helligkeit als Bildkoordinate eintragen. Setzt t.hell = True."""
    vorbereite(T); D = {t.name: t for t in T}; h = hashlib.sha1(f'{spp} 3'.encode()); pr, wer, G = [], [], {}
    for t in T:
        if not len(t.netz): continue
        d = drehung(t, D); v, P, N = proben(t.netz)
        if v.any(): pr.append((d, P[v], N[v])); wer.append((t, v))
        n = t.netz.ohne(*OHNE); s = t.sichtbar; w = () if s is None else s[1] if isinstance(s[1], (tuple, list)) else (s[1],)
        if len(n) and (s is None or ZEIGE.get(s[0], 0) in w): G.setdefault(d, Netz()).anhang(n)
        P, N, U, F, M = t.netz._zus(); h.update(repr((t.name, d, t.netz.mats, t.sichtbar)).encode()); [h.update(np.ascontiguousarray(q).tobytes()) for q in (np.round(P, 5), np.round(N, 3), F, M)]
    p = os.path.join(merk.ORT, f'licht_{h.hexdigest()}.npz'); t0 = time.time()
    if os.path.exists(p): E = np.load(p)['E']
    else:
        E = np.concatenate(rechne([(d, n.P, n.T, n.M, n.mats) for d, n in G.items()], pr, spp)).astype(np.float32); os.makedirs(merk.ORT, exist_ok=True); np.savez_compressed(p, E=E); melde('Licht gerechnet:', len(E), 'Punkte', f'{time.time() - t0:.0f} s')
    z = 0
    for (t, v), (d, P, N) in zip(wer, pr):
        e = E[z:z + len(P)]; z += len(P); e = glaette(P, N, e); f = np.ones(len(v)); f[v] = ton(e, N, t.innen); n = t.netz; M = np.zeros(len(v), int); M[n.T.ravel()] = np.repeat(n.M, 3); U = n.U.copy()
        for i, m in enumerate(n.mats):
            q = (M == i) & v
            if q.any(): U[q] = schatten_uv(f[q]) if m == 'schatten' else farb_uv(m, f[q])
        n.setze(U=U)
    for t in T: t.hell = True
    return T


def schatten_uv(f): return np.c_[np.clip(1 - f, 0, 1) * .96875 + .015625, np.full(len(f), .5)]


def schattenbild():
    """Schwarz, von links (durchsichtig) nach rechts (deckend); u = 1 − Helligkeit."""
    from PIL import Image
    a = np.zeros((16, 256, 4), np.uint8); a[..., 3] = np.round(np.clip((np.arange(256) + .5 - 4) / 248, 0, 1) * 255); return Image.fromarray(a, 'RGBA')
