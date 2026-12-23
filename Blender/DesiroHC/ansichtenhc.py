"""Bilder des Desiro HC: Gleis mit Schotter und Schwellen, Himmel mit Verlauf, Sonne und freie Kamera (Cycles auf der CPU)."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from shapely.geometry import Polygon

import bau
from bau import MeshBuilder, add_box


def _rauschen(name, farben, skala, rau=0.95, beule=0.0, voronoi=False, skala2=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; c = nt.nodes.new("ShaderNodeTexCoord"); r = nt.nodes.new("ShaderNodeValToRGB"); b.inputs["Roughness"].default_value = rau; b.inputs["Specular IOR Level"].default_value = 0.25
    if voronoi: t = nt.nodes.new("ShaderNodeTexVoronoi"); aus = t.outputs["Color"]; hoehe = t.outputs["Distance"]
    else: t = nt.nodes.new("ShaderNodeTexNoise"); t.inputs["Detail"].default_value = 6; aus = t.outputs["Fac"]; hoehe = t.outputs["Fac"]
    t.inputs["Scale"].default_value = skala; nt.links.new(c.outputs["Object"], t.inputs["Vector"]); nt.links.new(aus, r.inputs["Fac"]); e = r.color_ramp.elements; e[0].position, e[1].position = 0.25, 0.75; e[0].color, e[1].color = (*farben[0], 1), (*farben[1], 1); nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    if beule: k = nt.nodes.new("ShaderNodeBump"); k.inputs["Strength"].default_value = 1.0; k.inputs["Distance"].default_value = beule; k.invert = voronoi; nt.links.new(hoehe, k.inputs["Height"]); nt.links.new(k.outputs["Normal"], b.inputs["Normal"])
    return m


def _himmel():
    w = bpy.data.worlds.new("Himmel"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; c = nt.nodes.new("ShaderNodeTexCoord"); s = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB"); m = nt.nodes.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1, 1; nt.links.new(c.outputs["Generated"], s.inputs[0]); nt.links.new(s.outputs["Z"], m.inputs["Value"]); nt.links.new(m.outputs["Result"], r.inputs["Fac"])
    e = r.color_ramp.elements; e[0].position, e[0].color = 0.0, (0.10, 0.10, 0.085, 1); e[1].position, e[1].color = 1.0, (0.10, 0.24, 0.60, 1)
    for p, f in ((0.485, (0.17, 0.18, 0.13, 1)), (0.503, (0.50, 0.60, 0.72, 1)), (0.56, (0.36, 0.53, 0.80, 1)), (0.72, (0.17, 0.36, 0.74, 1))): e.new(p).color = f
    # Wolken: gestrecktes Rauschen
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.2; n.inputs["Detail"].default_value = 7; q = nt.nodes.new("ShaderNodeMapping"); q.inputs["Scale"].default_value = (1, 1, 3.4); nt.links.new(c.outputs["Generated"], q.inputs["Vector"]); nt.links.new(q.outputs["Vector"], n.inputs["Vector"]); k = nt.nodes.new("ShaderNodeValToRGB"); k.color_ramp.elements[0].position = 0.52; k.color_ramp.elements[1].position = 0.70; nt.links.new(n.outputs["Fac"], k.inputs["Fac"])
    g = nt.nodes.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value, g.inputs["From Max"].default_value = 0.02, 0.16; nt.links.new(s.outputs["Z"], g.inputs["Value"]); u = nt.nodes.new("ShaderNodeMath"); u.operation = "MULTIPLY"; nt.links.new(k.outputs["Color"], u.inputs[0]); nt.links.new(g.outputs["Result"], u.inputs[1])
    x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; nt.links.new(u.outputs[0], x.inputs["Factor"]); nt.links.new(r.outputs["Color"], x.inputs["A"]); x.inputs["B"].default_value = (0.86, 0.89, 0.93, 1); nt.links.new(x.outputs["Result"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.95


def gleis(laenge=420.0, gleise=(0.0, -4.5)):
    """Schotterbett, Schwellen und Schienen (Schienenoberkante z = 0)."""
    schotter = _rauschen("Schotter", ((0.10, 0.088, 0.075), (0.36, 0.33, 0.30)), 17.0, beule=0.05, voronoi=True); gras = _rauschen("Gras", ((0.055, 0.080, 0.022), (0.160, 0.170, 0.060)), 1.6, beule=0.10); beton = _rauschen("Schwelle", ((0.27, 0.26, 0.24), (0.42, 0.41, 0.38)), 9.0, 0.9)
    stahl = bau.principled("Schienenkopf", (0.55, 0.55, 0.56), 0.22, 1.0) if hasattr(bau, "principled") else None; rost = _rauschen("Schienensteg", ((0.105, 0.050, 0.028), (0.170, 0.085, 0.050)), 6.0, 0.9); L = laenge / 2; mb = MeshBuilder()
    yb = [min(gleise) - 2.2, max(gleise) + 2.2]; pr = [(yb[0] - 0.95, -0.80), (yb[0], -0.235), (yb[1], -0.235), (yb[1] + 0.95, -0.80)]; P = np.array([(x, y, z) for x in (-L, L) for y, z in pr]); n = len(pr); mb.add(P, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], schotter, flip_to=np.tile([0, 0, 1.0], (2 * n, 1)))
    G = 400.0; mb.add(np.array([(-G, -G, -0.72), (G, -G, -0.72), (G, G, -0.72), (-G, G, -0.72)]), [(0, 1, 2, 3)], gras, flip_to=np.tile([0, 0, 1.0], (4, 1)))
    for y0 in gleise:
        for x in np.arange(-L, L, 0.60): add_box(mb, beton, (0.26, 2.60, 0.20), (x, y0, -0.285), r=0.0)
        for s in (-1, 1):
            c = y0 + s * 0.7535
            for b, z0, z1, m in ((0.075, -0.186, -0.172, rost), (0.0165 / 2, -0.172, -0.045, rost), (0.0365, -0.045, -0.002, rost)): add_box(mb, m, (laenge, 2 * b, z1 - z0), (0, c, (z0 + z1) / 2))
            add_box(mb, stahl or rost, (laenge, 0.060, 0.003), (0, c, -0.0015))
    return mb.build("Gleis", None, None)


def szene(sonne=(118.0, 40.0), staerke=3.3, belichtung=0.0, samples=32, gleise=(0.0, -4.5)):
    """Bildszene anlegen. sonne: Richtung (Azimut, aus der das Licht kommt, von +x gegen den Uhrzeigersinn) und Höhe in Grad."""
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.samples = samples; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = belichtung; _himmel()
    l = bpy.data.lights.new("Sonne", "SUN"); l.energy = staerke; l.angle = math.radians(1.0); l.color = (1.0, 0.95, 0.87); o = bpy.data.objects.new("Sonne", l); a, h = math.radians(sonne[0]), math.radians(sonne[1]); d = Vector((-math.cos(a) * math.cos(h), -math.sin(a) * math.cos(h), -math.sin(h))); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o); gleis(gleise=gleise)


def bild(datei, pos, ziel, brennweite=50, groesse=(1600, 900), samples=None):
    sc = bpy.context.scene; c = bpy.data.cameras.new("K"); c.lens = brennweite; c.clip_end = 2000; o = bpy.data.objects.new("K", c); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(ziel) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = groesse; sc.render.resolution_percentage = 100
    if samples: sc.cycles.samples = samples
    sc.render.filepath = datei; bpy.ops.render.render(write_still=True)
