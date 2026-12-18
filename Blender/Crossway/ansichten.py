"""Vergleichsansichten des Modells rendern (Cycles, ohne Oberfläche).

    python ansichten.py --blend crossway.blend --out renders --views front34,seite
"""
import os
import sys
import math
import argparse
import bpy
from mathutils import Vector

VIEWS = {
    # Name: (Kamera, Ziel, Brennweite mm)
    "front34": ((15.5, -8.6, 1.55), (1.6, 0.0, 1.45), 55),
    "front": ((26.0, 0.0, 1.55), (0.0, 0.0, 1.55), 95),
    "seite": ((0.0, -32.0, 1.6), (0.0, 0.0, 1.55), 65),
    "heck34": ((-14.0, -8.5, 2.2), (-1.8, 0.0, 1.35), 50),
    "front_nah": ((9.2, -2.4, 0.95), (6.0, 0.0, 0.75), 50),
    "oben": ((10.0, -14.0, 9.0), (0.0, 0.0, 1.2), 45),
    "heck_nah": ((-8.6, -4.2, 1.1), (-4.9, -1.2, 0.75), 40),
    "rad_nah": ((4.6, -3.4, 0.75), (3.3, -1.2, 0.52), 50),
    "licht_nah": ((7.6, -1.9, 0.85), (5.95, -0.82, 0.62), 60),
    "spiegel_nah": ((7.4, -3.3, 2.5), (5.85, -1.32, 2.62), 45),
    "fahrer": ((4.21, 0.05, 1.92), (5.08, 0.80, 0.95), 25),
    "fahrersicht": ((4.74, 0.60, 1.80), (8.5, 0.42, 1.05), 18),
    "innen": ((-4.6, 0.0, 2.45), (5.0, 0.0, 1.55), 18),
    "innen_hinten": ((4.05, -0.15, 1.95), (-5.0, 0.15, 1.25), 18),
}


def setup_world(studio=False):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Welt")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    if studio:
        bg.inputs["Color"].default_value = (0.9, 0.9, 0.92, 1)
        bg.inputs["Strength"].default_value = 1.0
    else:
        sky = nt.nodes.new("ShaderNodeTexSky")
        for t in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "NISHITA", "HOSEK_WILKIE"):
            try:
                sky.sky_type = t
                break
            except Exception:
                continue
        try:
            sky.sun_elevation = math.radians(38)
            sky.sun_rotation = math.radians(205)
        except Exception:
            pass
        nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.30
    # Sonne
    sun = bpy.data.lights.new("Sonne", "SUN")
    sun.energy = 3.2 if not studio else 2.0
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Sonne", sun)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(so)
    # Boden
    me = bpy.data.meshes.new("Boden")
    s = 200
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Boden", me)
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new("Asphalt")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.2, 0.2, 0.205, 1) if not studio else (0.75, 0.75, 0.77, 1)
    b.inputs["Roughness"].default_value = 0.85
    noise = m.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 400
    ramp = m.node_tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.145, 1) if not studio else (0.7, 0.7, 0.72, 1)
    ramp.color_ramp.elements[1].color = (0.27, 0.27, 0.275, 1) if not studio else (0.8, 0.8, 0.82, 1)
    m.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    m.node_tree.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    me.materials.append(m)


def camera(name, pos, target, lens):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.clip_start = 0.05
    ob = bpy.data.objects.new(name, cam)
    sc.collection.objects.link(ob)
    ob.location = pos
    d = Vector(target) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    return ob


def render(out, views, samples=64, res=(1280, 800), studio=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    sc.view_settings.look = "AgX - Medium High Contrast" if sc.view_settings.view_transform == "AgX" else "None"
    sc.view_settings.exposure = -1.6 if not studio else -0.6
    setup_world(studio)
    os.makedirs(out, exist_ok=True)
    for v in views:
        pos, tgt, lens = VIEWS[v]
        camera("Kamera_" + v, pos, tgt, lens)
        sc.render.filepath = os.path.join(out, v + ".png")
        bpy.ops.render.render(write_still=True)
        print("gerendert", sc.render.filepath, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True)
    ap.add_argument("--out", default="renders")
    ap.add_argument("--views", default="front34")
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default="1280x800")
    ap.add_argument("--studio", action="store_true")
    a = ap.parse_args(sys.argv[1:])
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    w, h = map(int, a.res.split("x"))
    render(a.out, a.views.split(","), a.samples, (w, h), a.studio)
