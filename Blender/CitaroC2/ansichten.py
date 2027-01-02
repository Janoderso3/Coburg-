"""Kontrollbilder mit Blender Cycles: Netze mit den Stoffen aus stoffe.py in eine Szene setzen und aus festen Blickwinkeln rechnen (nur zum Prüfen)."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Matrix, Vector
from stoffe import S, grund

A = np.asarray
# Name: (Kameraort, Blickpunkt, Brennweite mm bei 36 mm Sensorbreite)
SICHT = dict(vorn_links=((-7.0, 13.6, 1.75), (-.10, .95, 1.42), 50), vorn_rechts=((7.2, 13.6, 1.70), (.10, .95, 1.42), 50), hinten_links=((-7.0, -13.6, 2.3), (-.1, -.95, 1.42), 50), hinten_rechts=((7.0, -13.6, 2.3), (.1, -.95, 1.42), 50), rechts=((26, 0, 1.6), (0, 0, 1.5), 68), links=((-26, 0, 1.6), (0, 0, 1.5), 68), vorn=((0, 18, 1.6), (0, 6, 1.5), 78), hinten=((0, -18, 1.7), (0, -6, 1.5), 78), oben=((5.5, 11, 8.5), (0, 1.0, 1.8), 38), front_nah=((-1.9, 9.0, 1.5), (-.45, 5.9, .95), 42), heck_nah=((-2.2, -9.2, 1.9), (-.35, -5.9, 1.4), 38),
             lampe=((-1.75, 7.3, .95), (-1.0, 5.95, .58), 60), ecke_oben=((-3.2, 8.6, 2.6), (-1.05, 5.7, 2.35), 60), radlauf=((3.4, 5.6, 1.1), (1.25, 3.0, .7), 40), tuer1=((3.6, 6.2, 1.7), (.6, 4.85, 1.3), 30), gang=((-.1, 3.6, 1.95), (.1, -2.0, 1.15), 18), zurueck=((.15, -4.3, 2.15), (-.1, 2.0, 1.25), 18), stehplatz=((.05, 1.2, 1.85), (-.35, -2.6, .95), 18), tuer2=((-.95, -.1, 1.75), (1.0, -1.4, .9), 18), einstieg=((.35, 3.2, 1.8), (.75, 5.3, .85), 18),
             fahrer=((-.750, 4.870, 1.870), (-.52, 5.80, 1.62), 15), kabine=((.95, 4.55, 1.95), (-.45, 5.15, 1.30), 17), cockpit=((-.20, 4.60, 2.13), (-.70, 5.48, 1.33), 22))
INNEN = set()


def szene(tag=True, spp=40):
    sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = True; c.use_adaptive_sampling = True; c.max_bounces = 8; c.transparent_max_bounces = 24; c.samples = spp; c.caustics_reflective = c.caustics_refractive = False; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .4 if tag else 0
    w = bpy.data.worlds.new('Himmel'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ra = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sp.inputs[0]); ma = nt.nodes.new('ShaderNodeMapRange'); ma.inputs['From Min'].default_value = -.1; nt.links.new(sp.outputs['Z'], ma.inputs['Value']); nt.links.new(ma.outputs['Result'], ra.inputs['Fac'])
    st = [(0, (.16, .16, .155)), (.085, (.17, .175, .17)), (.10, (.23, .25, .25)), (.135, (.36, .40, .42)), (.17, (.86, .92, .98)), (.35, (.52, .68, .92)), (1, (.18, .34, .72))] if tag else [(0, (.004, .004, .005)), (.12, (.010, .011, .014)), (.3, (.006, .008, .016)), (1, (.002, .003, .008))]; e = ra.color_ramp.elements; e[0].position, e[0].color = st[0][0], (*st[0][1], 1); e[1].position, e[1].color = st[-1][0], (*st[-1][1], 1)
    for p, q in st[1:-1]: k = e.new(p); k.color = (*q, 1)
    nt.links.new(ra.outputs['Color'], bg.inputs['Color'])
    if tag: s = bpy.data.lights.new('Sonne', 'SUN'); s.energy = 3.2; s.angle = .02; s.color = (1, .95, .87); o = bpy.data.objects.new('Sonne', s); o.rotation_euler = (math.radians(50), 0, math.radians(142)); sc.collection.objects.link(o)
    me = bpy.data.meshes.new('Boden'); me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)]); b = bpy.data.objects.new('Boden', me); m = bpy.data.materials.new('Asphalt'); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (.17, .17, .172, 1); p.inputs['Roughness'].default_value = .85; me.materials.append(m); sc.collection.objects.link(b); return sc


def material(name, bilder, an):
    k = name + ('*' if name in an else ''); m = bpy.data.materials.get(k)
    if m: return m
    q = S[grund(name)]; m = bpy.data.materials.new(k); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; aus = nt.nodes['Material Output']; p.inputs['Base Color'].default_value = (*q['farbe'], 1); p.inputs['Roughness'].default_value = q['rauh']; p.inputs['Metallic'].default_value = q['metall']
    if q['glanz'] > .04 and not q['metall']: p.inputs['Coat Weight'].default_value = min(1, q['glanz'] * 5); p.inputs['Coat Roughness'].default_value = min(q['rauh'], .1)
    b = bilder.get(q['bild']) if q['bild'] and not (q['durch'] == 2 and q['glanz'] >= .8) else None
    if b is not None:
        im = bpy.data.images.new(q['bild'], b.width, b.height, alpha=True); im.pixels.foreach_set((A(b.convert('RGBA'), np.float32)[::-1] / 255).ravel()); im.pack(); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        if q['durch']: nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
        if q['leucht'] or name in an: nt.links.new(t.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = max(q['leucht'], .8)
    elif q['leucht'] or name in an: f = {'linse': (1, .96, .88), 'led_aus': (1, .97, .92), 'blink_aus': (1, .36, .02), 'rueck_orange': (1, .36, .02), 'orange': (1, .36, .02), 'rueck_weiss': (1, .96, .88), 'taster_gruen': (.1, 1, .2), 'leuchte_aus': (1, .97, .92)}.get(grund(name), q['farbe'] if q['leucht'] else (1, .02, .012)); p.inputs['Emission Color'].default_value = (*f, 1); p.inputs['Emission Strength'].default_value = an.get(name, 1.) if isinstance(an, dict) else 1.
    if q['durch'] == 2 and q['glanz'] >= .8 and not q['metall']:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); d = 1 - q['alpha']; tr.inputs[0].default_value = (d, d * 1.02, d * 1.01, 1); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .01; lw = nt.nodes.new('ShaderNodeLayerWeight'); hoch = nt.nodes.new('ShaderNodeMath'); hoch.operation = 'POWER'; hoch.inputs[1].default_value = 5; nt.links.new(lw.outputs['Facing'], hoch.inputs[0]); fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'MULTIPLY_ADD'; fr.inputs[1].default_value = .9; fr.inputs[2].default_value = .045; nt.links.new(hoch.outputs[0], fr.inputs[0]); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], aus.inputs[0])
    return m


def setze(name, n, bilder=None, an=(), mx=None):
    P, N, U, T, M = n._zus()
    if not len(T): return None
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(len(T) * 3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T) * 3, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); [me.materials.append(material(m, bilder or {}, an)) for m in n.mats]; me.polygons.foreach_set('material_index', M.astype(np.int32)); uv = me.uv_layers.new(name='uv'); q = U[T.ravel()].astype(np.float32); q[:, 1] = 1 - q[:, 1]; uv.data.foreach_set('uv', q.ravel()); me.update(); me.normals_split_custom_set_from_vertices(N.astype(np.float32).tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mx is not None: o.matrix_world = Matrix(A(mx).tolist())
    return o


def kamera(ort, ziel, f=50):
    c = bpy.data.objects.get('Kamera') or bpy.data.objects.new('Kamera', bpy.data.cameras.new('Kamera'))
    if c.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(c)
    c.location = ort; d = Vector(ziel) - Vector(ort); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.data.lens = f; c.data.sensor_width = 36; c.data.clip_start = .02; c.data.clip_end = 500; bpy.context.scene.camera = c; s = bpy.data.objects.get('Sonne')
    if s is not None: s.rotation_euler[2] = math.atan2(-d.x, d.y) + math.radians(28 if d.x * d.y > 0 else -28)
    return c


def foto(datei, b=1200, h=800): r = bpy.context.scene.render; r.resolution_x, r.resolution_y, r.resolution_percentage = b, h, 100; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93; r.filepath = os.path.abspath(datei); bpy.ops.render.render(write_still=True)
