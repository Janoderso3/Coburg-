"""Licht vorab rechnen: für jeden Punkt des Modells drei Beleuchtungsstärken – Tageslicht (Himmel und das von Boden und Flächen zurückgeworfene Sonnenlicht),
Lampen im Fahrgastraum, Lampen am Fahrerplatz. Der Betrachter mischt sie je nach Tageszeit und Schalterstellung; so entstehen weiche Schatten ohne Aufwand im Browser.

python backen.py bus.blend licht.npz [--spp 64] [--nur tag,innen,fahrer] [--teile Name,Name]      (bus.blend mit bus.py --fein bauen, sonst fehlen Punkte auf großen Flächen)
Ergebnis je Objekt: Feld (Punkte); 1,0 = freier Himmel über einer waagerechten Fläche. Dazu „frei“ = Anteil der Halbkugel, der auf 2 cm nicht verdeckt ist, und „weg“ = Dreiecke,
die in geschlossenen Hohlräumen liegen. anlegen() glättet die Werte, ergänzt verdeckte Punkte und streicht die verborgenen Dreiecke."""
import argparse, json, time, warnings
import numpy as np
import bpy
from scipy.sparse import coo_matrix
warnings.simplefilter('ignore', DeprecationWarning)

LAMPEN = {'tag': (), 'innen': ('Licht_Innen',), 'fahrer': ('Licht_Fahrer', 'Licht_Lese'), 'alles': ('Licht_Innen', 'Licht_Fahrer', 'Licht_Lese')}
SONNE = (9.5, 8.5, 12.)                                        # Richtung zur Sonne wie im Betrachter
NAHE = .020                                                    # bis zu diesem Abstand zählt ein Punkt als zugedeckt
FEST = ('Fahrerplatz', 'Innenraum', 'Karosserie', 'Unterboden')      # nur hier Verborgenes streichen, diese Teile bewegen sich nicht
laenge = lambda a: np.linalg.norm(a, axis=-1)
einheit = lambda a: a / np.maximum(laenge(a)[..., None], 1e-9)


def himmel():
    w = bpy.data.worlds.new('Himmel'); bpy.context.scene.world = w; w.light_settings.distance = NAHE; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ra = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], ra.inputs['Fac'])
    e = ra.color_ramp.elements; e[0].position, e[0].color = 0., (.30, .30, .30, 1); e[1].position, e[1].color = 1., (1, 1, 1, 1)
    for p, c in ((.14, .36), (.24, 1.10), (.55, 1.0)): e.new(p).color = (c, c, c, 1)                # Häuser und Bäume am Horizont dunkler, darüber heller Himmel
    nt.links.new(ra.outputs['Color'], bg.inputs['Color']); return bg


def grundflaeche():
    me = bpy.data.meshes.new('Boden'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new('Strasse'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (.20, .20, .20, 1); p['Roughness'].default_value = 1.; p['Specular IOR Level'].default_value = 0.; me.materials.append(m); o = bpy.data.objects.new('Boden', me); bpy.context.scene.collection.objects.link(o); return o


def lies(sammlung, feld, breite, art=np.float32): a = np.zeros(len(sammlung) * breite, art); sammlung.foreach_get(feld, a); return a.reshape(-1, breite) if breite > 1 else a
def netz(o):
    """Weltkoordinaten, Normalen und Dreiecke eines Objekts."""
    me = o.data; P = lies(me.vertices, 'co', 3).astype(float); T = lies(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3); L = lies(me.corner_normals, 'vector', 3); N = np.zeros((len(P), 3)); N[T.ravel()] = L; M = np.array(o.matrix_world); return P @ M[:3, :3].T + M[:3, 3], einheit(N @ M[:3, :3].T), T


def messpunkte(P, N, T):
    """Je Punkt eine Messstelle, etwas in die Fläche hinein und davor geschoben, damit Kanten und Berührungen nicht schwarz werden."""
    c = P[T].mean(1); S = np.zeros_like(P); z = np.zeros(len(P)); g = np.full(len(P), 1e9)
    for i in range(3): np.add.at(S, T[:, i], c); np.add.at(z, T[:, i], 1); np.minimum.at(g, T[:, i], laenge(c - P[T[:, i]]))
    d = S / np.maximum(z, 1)[:, None] - P; d -= N * (d * N).sum(1, keepdims=True); l = np.maximum(laenge(d), 1e-9); return P + d * (np.minimum(.22 * l, .012) / l)[:, None] + N * np.clip(np.where(g > 1e8, 0, g) * .10, .0007, .003)[:, None]


def messe(Q, N, spp, art='DIFFUSE'):
    """Beleuchtungsstärke an den Stellen Q mit Blickrichtung N: winzige weiße Dreiecke, die selbst niemand sieht."""
    a = einheit(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, [0, 0, 1.], [1., 0, 0]))); b = np.cross(N, a); V = np.stack([Q + .0005 * (np.cos(w) * a + np.sin(w) * b) for w in np.radians((90, 210, 330))], 1).reshape(-1, 3); assert ((np.cross(V[1::3] - V[::3], V[2::3] - V[::3]) * N).sum(1) > 0).mean() > .999
    me = bpy.data.meshes.new('Sonden'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(V)); me.loops.foreach_set('vertex_index', np.arange(len(V), dtype=np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, len(V), 3, dtype=np.int32)); me.update(); me.validate()
    m = bpy.data.materials.get('Sonde')
    if not m: m = bpy.data.materials.new('Sonde'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF'].inputs; p['Base Color'].default_value = (1, 1, 1, 1); p['Roughness'].default_value = 1.; p['Specular IOR Level'].default_value = 0.
    me.materials.append(m); k = me.color_attributes.new('E', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = k; o = bpy.data.objects.new('Sonden', me); bpy.context.scene.collection.objects.link(o)
    for v in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(o, 'visible_' + v, False)
    for q in bpy.context.scene.objects: q.select_set(q is o)
    bpy.context.view_layer.objects.active = o; bpy.context.scene.cycles.samples = spp; bpy.ops.object.bake(type=art, target='VERTEX_COLORS', use_clear=True, **(dict(pass_filter={'DIRECT', 'INDIRECT'}) if art == 'DIFFUSE' else {})); E = lies(me.color_attributes['E'].data, 'color', 4).reshape(-1, 3, 4)[:, :, :3].mean((1, 2)); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return E


def buehne():
    """Himmel, Boden, Sonne; Rückgabe stelle(was) schaltet Himmel und Lampen. Die Sonne trifft alles außer den Messstellen: nur ihr Rückwurf zählt."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 6; cy.diffuse_bounces = 5; cy.glossy_bounces = 1; cy.transparent_max_bounces = 24; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 6.; cy.blur_glossy = 1.; bg = himmel(); grundflaeche()
    K = {m: m.node_tree.nodes['Principled BSDF'].inputs for m in bpy.data.materials if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes}
    for m, e in K.items():                                         # Glas klarer als außen gesehen
        if m.name.startswith('glas'): e['Alpha'].default_value = .20
    from mathutils import Vector
    s = bpy.data.lights.new('Sonne', 'SUN'); s.angle = .05; so = bpy.data.objects.new('Sonne', s); sc.collection.objects.link(so); so.rotation_euler = Vector(SONNE).to_track_quat('Z', 'Y').to_euler(); alle = bpy.data.collections.new('Besonnt'); [alle.objects.link(o) for o in [*bpy.data.objects] if o.type == 'MESH']; so.light_linking.receiver_collection = alle
    def stelle(was):
        h = was in ('tag', 'alles'); bg.inputs['Strength'].default_value = float(h); s.energy = 3.2 * h
        for m, e in K.items(): e['Emission Strength'].default_value = float(m.get('staerke', 1.)) * (30. if was == 'alles' else 1.) if m.name in LAMPEN[was] else 0.
    return stelle


def verborgen(L, D, E, spp=16):
    """Dreiecke, an deren Ecken und an vier Stellen im Innern gar kein Licht ankommt – auch nicht mit allen Lampen –, sieht nie jemand."""
    B = np.array([(1, 1, 1), (4, 1, 1), (1, 4, 1), (1, 1, 4)], float); B /= B.sum(1, keepdims=True); kand, Q, M = [], [], []
    for o, (P, N, T), e in zip(L, D, E):
        k = np.nonzero((e[T] <= 0).all(1))[0] if o.name in FEST else np.zeros(0, int); kand.append(k); n = einheit(np.einsum('bi,kix->kbx', B, N[T[k]])); q = np.einsum('bi,kix->kbx', B, P[T[k]]) + n * .0015; Q.append(q.reshape(-1, 3)); M.append(n.reshape(-1, 3))
    e = messe(np.concatenate(Q), np.concatenate(M), spp).reshape(-1, 4).max(1); aus, z = [], 0
    for (P, N, T), k in zip(D, kand): w = np.zeros(len(T), bool); w[k] = e[z:z + len(k)] <= 0; z += len(k); aus.append(w)
    print('verborgen', sum(map(len, kand)), 'geprüft,', sum(w.sum() for w in aus), 'Dreiecke weg', flush=True); return aus


STUFEN = dict(tag=1.15, innen=.60, fahrer=.02)                 # Wert, der der vollen Farbe entspricht; gespeichert wird die Wurzel, damit dunkle Ecken fein abgestuft bleiben
def ausgleichen(P, N, T, E, frei, runden=3):
    """Messrauschen glätten und zugedeckte Punkte (unter einem anderen Teil, in einer Berührung) aus ihren freien Nachbarn ergänzen; sonst gäbe es dunkle Zacken an Kanten."""
    _, g = np.unique(np.c_[np.round(P / 2e-4), np.round(N * 3)].astype(np.int64), axis=0, return_inverse=True); g = g.ravel(); m = g.max() + 1; z = np.bincount(g, minlength=m)
    sammle = lambda a, w: np.stack([np.bincount(g, a[:, i] * w, m) for i in range(a.shape[1])], 1); c = np.clip((frei - .06) / .34, 0, 1) ** 2; C = np.bincount(g, c, m) / z; e = sammle(E, c + 1e-6) / np.bincount(g, c + 1e-6, m)[:, None]; p = sammle(P, np.ones(len(P))) / z[:, None]; n = einheit(sammle(N, np.ones(len(P))))
    K = np.sort(g[np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])], 1); K = K[K[:, 0] != K[:, 1]]; K = np.unique(K[:, 0].astype(np.int64) * m + K[:, 1]); a, b = K // m, K % m; d = laenge(p[a] - p[b]); l = (np.bincount(a, d, m) + np.bincount(b, d, m)) / np.maximum(np.bincount(a, minlength=m) + np.bincount(b, minlength=m), 1)
    w = np.clip((n[a] * n[b]).sum(1), 0, 1) ** 6 * np.exp(-(d / (1.5 * np.sqrt(l[a] * l[b]) + 1e-9)) ** 2) + 1e-6; A = coo_matrix((np.r_[w, w], (np.r_[a, b], np.r_[b, a])), shape=(m, m)).tocsr(); W = np.asarray(A.sum(1)).ravel() + 1e-12
    for _ in range(14): q = A @ C; e = np.where(q[:, None] > 1e-9, C[:, None] * e + (1 - C[:, None]) * (A @ (C[:, None] * e)) / np.maximum(q, 1e-12)[:, None], e); C = np.maximum(C, .4 * q / W)
    for _ in range(runden): e = .45 * e + .55 * (A @ e) / W[:, None]
    return e[g]


def ohne(me, weg):
    """Dasselbe Netz ohne die Dreiecke weg."""
    b = ~weg; T = lies(me.loops, 'vertex_index', 1, np.int32).reshape(-1, 3)[b]; k, i = np.unique(T, return_inverse=True); N = lies(me.corner_normals, 'vector', 3).reshape(-1, 3, 3)[b].reshape(-1, 3); q = bpy.data.meshes.new(me.name); q.vertices.add(len(k)); q.vertices.foreach_set('co', lies(me.vertices, 'co', 3)[k].ravel()); q.loops.add(T.size); q.loops.foreach_set('vertex_index', i.astype(np.int32).ravel()); q.polygons.add(len(T)); q.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype=np.int32))
    for m in me.materials: q.materials.append(m)
    q.polygons.foreach_set('material_index', lies(me.polygons, 'material_index', 1, np.int32)[b]); q.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    if me.uv_layers: q.uv_layers.new(name='UVMap').data.foreach_set('uv', lies(me.uv_layers[0].data, 'uv', 2).reshape(-1, 3, 2)[b].ravel())
    f = q.color_attributes.new('Licht', 'FLOAT_COLOR', 'POINT'); f.data.foreach_set('color', lies(me.color_attributes['Licht'].data, 'color', 4)[k].ravel()); q.update(); q.normals_split_custom_set(N); return q


def anlegen(datei):
    """Gerechnetes Licht als Punktfarbe an die Objekte hängen: R Tageslicht, G Fahrgastraum, B Fahrerplatz. Verborgene Dreiecke fallen weg."""
    d = np.load(datei); bpy.context.view_layer.update(); vorher = nachher = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        me = o.data; n = len(me.vertices); P, N, T = netz(o); E = np.stack([d[f'{o.name}|{w}'] for w in STUFEN], 1); assert len(E) == n, o.name; E = ausgleichen(P, N, T, E, d[f'{o.name}|frei']); c = np.ones((n, 4), np.float32); c[:, :3] = np.sqrt(np.clip(E / np.array([*STUFEN.values()]), 0, 1)); k = me.color_attributes.new('Licht', 'FLOAT_COLOR', 'POINT'); k.data.foreach_set('color', c.ravel()); weg = d[f'{o.name}|weg']; vorher += len(T); nachher += len(T) - weg.sum()
        if weg.any(): name = me.name; o.data = ohne(me, weg); me.name = name + '_alt'; o.data.name = name
        f = o.data.color_attributes; f.active_color = f['Licht']; f.render_color_index = f.active_color_index
        if 'NORMAL' in o: del o['NORMAL']
    print('Dreiecke', vorher, '→', nachher)
    for o in bpy.data.objects:
        if 'lichter' in o: o['lichtstufen'] = json.dumps(STUFEN)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('blend'); ap.add_argument('ziel'); ap.add_argument('--spp', type=int, default=64); ap.add_argument('--nur', default='tag,innen,fahrer'); ap.add_argument('--teile', default=''); a = ap.parse_args()
    bpy.ops.wm.open_mainfile(filepath=a.blend); L = [o for o in bpy.data.objects if o.type == 'MESH' and (not a.teile or o.name in a.teile.split(','))]; bpy.context.view_layer.update(); D = [netz(o) for o in L]; Q = np.concatenate([messpunkte(*d) for d in D]); N = np.concatenate([d[1] for d in D]); g = np.r_[0, np.cumsum([len(d[0]) for d in D])]; print(len(L), 'Teile', len(Q), 'Punkte', flush=True); stelle = buehne(); E = {}
    for w in [*a.nur.split(','), 'frei']:
        t = time.time(); stelle('tag' if w == 'frei' else w); E[w] = messe(Q, N, 32 if w == 'frei' else a.spp, 'AO' if w == 'frei' else 'DIFFUSE'); print(w, round(time.time() - t, 1), 's, Mittel', round(float(E[w].mean()), 4), 'p99', round(float(np.percentile(E[w], 99)), 4), flush=True)
    stelle('alles'); weg = verborgen(L, D, [sum(E[w] for w in a.nur.split(','))[g[i]:g[i + 1]] for i in range(len(L))]); np.savez_compressed(a.ziel, **{f'{o.name}|{w}': E[w][g[i]:g[i + 1]].astype(np.float32) for i, o in enumerate(L) for w in E}, **{f'{o.name}|weg': w for o, w in zip(L, weg)})
