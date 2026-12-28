"""Netze (numpy) → Blender-Objekte: Stoffe, Bilder, eigene Normalen, Knotenbaum."""
import numpy as np
import bpy
import farben

LICHT_AN = {}


def leeren():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bild(name, im):
    a = np.asarray(im.convert('RGBA'), np.float32)[::-1] / 255; b = bpy.data.images.new(name, im.width, im.height, alpha=im.mode in ('RGBA', 'LA')); b.pixels.foreach_set(a.ravel()); b.pack(); return b


def stoffe(bilder, namen=None):
    """Alle Stoffe anlegen, die gebraucht werden. Rückgabe {Name: Material}."""
    M = {}; B = {}
    for n, s in farben.S.items():
        if namen is not None and n not in namen: continue
        m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; e = p.inputs
        e['Base Color'].default_value = (*s['farbe'], 1); e['Roughness'].default_value = s['rauh']; e['Metallic'].default_value = s['metall']; e['Coat Weight'].default_value = s['lack']; e['Coat Roughness'].default_value = .02; e['Alpha'].default_value = s['alpha']
        if s['bild'] and s['bild'] in bilder:
            if s['bild'] not in B: B[s['bild']] = bild(s['bild'], bilder[s['bild']])
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = B[s['bild']]; t.location = (-400, 200)
            if s['licht'] != 'bild' or s['grund']: nt.links.new(t.outputs['Color'], e['Base Color'])
            else: e['Base Color'].default_value = (0, 0, 0, 1)
            if s['licht'] == 'bild': nt.links.new(t.outputs['Color'], e['Emission Color'])
            if bilder[s['bild']].mode == 'RGBA' and s['alpha'] == 1.: nt.links.new(t.outputs['Alpha'], e['Alpha']); m.surface_render_method = 'BLENDED'
        if s['korn'] and s['korn'][0] in bilder:                           # Narbung als Normalenbild
            k = s['korn'][0]
            if k not in B: B[k] = bild(k, bilder[k]); B[k].colorspace_settings.name = 'Non-Color'
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = B[k]; t.location = (-700, -200); q = nt.nodes.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value = s['korn'][1]; q.location = (-350, -200); nt.links.new(t.outputs['Color'], q.inputs['Color']); nt.links.new(q.outputs['Normal'], e['Normal'])
        if s['licht'] is not None:
            if s['licht'] != 'bild': e['Emission Color'].default_value = (*s['licht'], 1)
            e['Emission Strength'].default_value = s['stark'] if s['an'] else 0.
            m['licht'] = 1; m['staerke'] = float(s['stark']); m['an'] = int(s['an'])
        if s['alpha'] < 1: m.surface_render_method = 'BLENDED'
        m.use_backface_culling = False; m.diffuse_color = (*s['farbe'], s['alpha']); M[n] = m
    return M


def leer(name, eltern=None, ort=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .3; bpy.context.scene.collection.objects.link(o); return haengen(o, eltern, ort)


def haengen(o, eltern, ort):
    """Drehpunkt in Fahrzeugkoordinaten setzen; Eltern sind nie gedreht."""
    ort = np.asarray(ort, float); o['_ort'] = [float(v) for v in ort]
    if eltern is not None: o.parent = eltern; ort = ort - np.asarray(eltern['_ort'], float)
    o.location = ort; return o


def objekt(name, netz, M, eltern=None, ort=(0, 0, 0)):
    P, N, U, T, F = netz._zus()
    if not len(T): return leer(name, eltern, ort)
    # Dreiecke ohne Fläche und Punkte ohne Dreieck weglassen
    g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); w = (np.linalg.norm(g, axis=1) > 1e-13) & (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, F = T[w], F[w]; k, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3); P, N, U = P[k] - np.asarray(ort, float), N[k], U[k]
    n = np.linalg.norm(N, axis=1); N = np.where(n[:, None] < 1e-6, [0, 0, 1.], N)
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.astype(np.int32).ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype=np.int32))
    benutzt = [i for i in range(len(netz.mats)) if (F == i).any()]; um = {i: j for j, i in enumerate(benutzt)}
    for i in benutzt: me.materials.append(M[netz.mats[i]])
    me.polygons.foreach_set('material_index', np.array([um[i] for i in F], np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    if np.abs(U).max() > 0: uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', U[T.ravel()].astype(np.float32).ravel())
    me.update(); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return haengen(o, eltern, ort)
