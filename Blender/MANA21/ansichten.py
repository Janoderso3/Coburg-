"""Bilder mit Cycles rechnen. Aufruf: python ansichten.py bus.blend ziel.png [ansicht] [--spp n] [--b breite] [--h hoehe] [--licht tag|nacht]
oder aus anderen Skripten: szene(...) und foto(...)."""
import argparse, math, os, sys
import numpy as np
import bpy
from mathutils import Vector

# Name: (Kameraort, Blickpunkt, Brennweite mm bei 36 mm Sensorbreite)
ANSICHTEN = {'vorn_rechts': ((7.2, 13.6, 1.70), (.10, .95, 1.36), 52), 'vorn_links': ((-7.0, 13.6, 1.75), (-.10, .95, 1.36), 52), 'vorn': ((0, 17.5, 1.7), (0, 6, 1.45), 70), 'hinten_rechts': ((7.0, -13.6, 1.9), (.1, -.95, 1.36), 52), 'hinten_links': ((-7.0, -13.6, 1.9), (-.1, -.95, 1.36), 52), 'rechts': ((22, 0, 1.5), (0, 0, 1.45), 58), 'links': ((-22, 0, 1.5), (0, 0, 1.45), 58), 'hinten': ((0, -17.5, 1.7), (0, -6, 1.45), 70), 'oben': ((4.5, 9.5, 8.5), (0, .5, 2.0), 38),
             'front_nah': ((1.6, 9.0, 1.5), (.35, 5.9, 1.05), 45), 'gesicht': ((-.9, 9.2, 1.25), (-.42, 5.9, .78), 55), 'seite_schrift': ((4.6, 4.3, 1.4), (1.2, 4.0, 1.5), 45), 'heck_nah': ((1.9, -9.0, 1.6), (.35, -5.9, 1.2), 45),
             'innen_hinten': ((.02, 3.85, 1.95), (0, -4.0, 1.42), 19), 'innen_vorn': ((0, -4.75, 2.25), (0, 3.0, 1.25), 19), 'fahrerplatz': ((.60, 3.55, 1.78), (-.62, 5.02, 1.12), 19), 'fahrerblick': ((-.735, 4.56, 1.86), (-.45, 6.2, 1.30), 19), 'pult': ((-.70, 4.62, 1.72), (-.68, 5.34, 1.14), 26), 'stehplatz': ((.55, 1.35, 1.95), (-.80, -.9, 1.05), 20), 'heckreihe': ((0, -2.4, 2.05), (0, -5.6, 1.35), 20), 'einstieg': ((1.02, 4.75, 1.80), (-.55, 4.85, 1.02), 18), 'klappsitz': ((.28, -.62, 1.62), (-1.1, -1.05, .85), 18), 'tuer1': ((3.4, 5.6, 1.7), (.2, 4.75, 1.2), 32)}
INNEN = {'innen_hinten', 'innen_vorn', 'fahrerplatz', 'fahrerblick', 'pult', 'stehplatz', 'heckreihe', 'einstieg', 'klappsitz'}


def szene(licht='tag'):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.film_transparent = False
    w = bpy.data.worlds.new('Himmel'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ra = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'], sp.inputs[0]); ma = nt.nodes.new('ShaderNodeMapRange'); ma.inputs['From Min'].default_value = -.1; ma.inputs['From Max'].default_value = 1.; nt.links.new(sp.outputs['Z'], ma.inputs['Value']); nt.links.new(ma.outputs['Result'], ra.inputs['Fac'])
    e = ra.color_ramp.elements; tag = licht == 'tag'; stufen = [(0, (.16, .16, .155)), (.085, (.17, .175, .17)), (.10, (.23, .25, .25)), (.135, (.36, .40, .42)), (.17, (.86, .92, .98)), (.35, (.52, .68, .92)), (1, (.18, .34, .72))] if tag else [(0, (.004, .004, .005)), (.12, (.010, .011, .014)), (.3, (.006, .008, .016)), (1, (.002, .003, .008))]
    e[0].position, e[0].color = stufen[0][0], (*stufen[0][1], 1); e[1].position, e[1].color = stufen[-1][0], (*stufen[-1][1], 1)
    for p, c in stufen[1:-1]: k = e.new(p); k.color = (*c, 1)
    # Kamera sieht einen ruhigen hellen Hintergrund, Spiegelungen sehen Himmel, Baumreihe und Straße
    lp = nt.nodes.new('ShaderNodeLightPath'); r2 = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(ma.outputs['Result'], r2.inputs['Fac']); f = r2.color_ramp.elements; f[0].position, f[0].color = .09, ((.50, .53, .56, 1) if tag else (.006, .007, .010, 1)); f[1].position, f[1].color = .55, ((.30, .42, .60, 1) if tag else (.002, .003, .008, 1))
    mi = nt.nodes.new('ShaderNodeMix'); mi.data_type = 'RGBA'; nt.links.new(lp.outputs['Is Camera Ray'], mi.inputs['Factor']); nt.links.new(ra.outputs['Color'], mi.inputs['A']); nt.links.new(r2.outputs['Color'], mi.inputs['B']); nt.links.new(mi.outputs['Result'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0 if tag else .8
    if tag: s = bpy.data.lights.new('Sonne', 'SUN'); s.energy = 3.4; s.angle = .02; s.color = (1, .95, .87); o = bpy.data.objects.new('Sonne', s); o.rotation_euler = (math.radians(50), 0, math.radians(142)); sc.collection.objects.link(o)
    else:
        for x, y in ((9, 9), (-9, 2), (9, -9)): s = bpy.data.lights.new('Laterne', 'AREA'); s.energy = 420; s.size = 1.2; s.color = (1, .80, .55); o = bpy.data.objects.new('Laterne', s); o.location = (x, y, 6.5); sc.collection.objects.link(o)
    me = bpy.data.meshes.new('Boden'); me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)]); b = bpy.data.objects.new('Boden', me); m = bpy.data.materials.new('Asphalt'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value = .85; no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 90; no.inputs['Detail'].default_value = 6; r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[0].color = (.13, .131, .134, 1); r.color_ramp.elements[1].position = .7; r.color_ramp.elements[1].color = (.21, .21, .21, 1); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], no.inputs['Vector']); nt.links.new(no.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], p.inputs['Base Color'])
    # Boden läuft in der Ferne in den Hintergrund aus
    cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs['From Min'].default_value = 14; mr.inputs['From Max'].default_value = 70; em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.50, .53, .56, 1) if tag else (.006, .007, .010, 1); mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(cd.outputs['View Distance'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], mx.inputs['Fac']); nt.links.new(p.outputs['BSDF'], mx.inputs[1]); nt.links.new(em.outputs['Emission'], mx.inputs[2]); nt.links.new(mx.outputs['Shader'], nt.nodes['Material Output'].inputs['Surface'])
    me.materials.append(m); sc.collection.objects.link(b); sc.view_settings.exposure = .45 if tag else 0.; return sc


def kamera(ort, ziel, f=50, rolle=0.):
    c = bpy.data.objects.get('Kamera') or bpy.data.objects.new('Kamera', bpy.data.cameras.new('Kamera'))
    if c.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(c)
    c.location = ort; c.rotation_euler = (Vector(ziel) - Vector(ort)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = f; c.data.sensor_width = 36; c.data.clip_start = .02; c.data.clip_end = 400; bpy.context.scene.camera = c
    # Sonne steht immer schräg hinter der Kamera
    s = bpy.data.objects.get('Sonne')
    if s is not None: d = Vector(ziel) - Vector(ort); s.rotation_euler[2] = math.atan2(-d.x, d.y) + math.radians(28 if d.x * d.y > 0 else -28)
    return c


def lichter(an=(), aus=()):
    """Schaltbare Lichter an- oder ausschalten (Namen ohne „Licht_“, Anfang genügt)."""
    for m in bpy.data.materials:
        if m.name.startswith('Licht_') and 'staerke' in m:
            k = m.name[6:]; e = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
            if any(k.startswith(a) for a in an): e.default_value = m['staerke']
            if any(k.startswith(a) for a in aus): e.default_value = 0


def foto(datei, b=1200, h=800, spp=48):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = b, h, 100; sc.cycles.samples = spp; sc.render.image_settings.file_format = 'PNG' if datei.endswith('.png') else 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = os.path.abspath(datei); bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('blend'); ap.add_argument('ziel'); ap.add_argument('ansicht', nargs='*'); ap.add_argument('--spp', type=int, default=48); ap.add_argument('--b', type=int, default=1200); ap.add_argument('--h', type=int, default=800); ap.add_argument('--licht', default='tag'); ap.add_argument('--an', default=''); ap.add_argument('--aus', default=''); a = ap.parse_args(); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend)); szene(a.licht); lichter([x for x in a.an.split(',') if x], [x for x in a.aus.split(',') if x]); ex = bpy.context.scene.view_settings.exposure
    for v in a.ansicht or ['vorn_rechts']: kamera(*ANSICHTEN[v]); lichter(['Innen'], []) if v in INNEN else None; bpy.context.scene.view_settings.exposure = ex + (.9 if v in INNEN else 0); foto(a.ziel.replace('%', v), a.b, a.h, a.spp)
