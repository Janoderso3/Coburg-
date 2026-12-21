"""Ansichten des Zuges rendern (Cycles, ohne Oberfläche) – zum Vergleich mit Fotos.

    python ansichten.py --blend br1440.blend --out renders --views front34,seite
    python ansichten.py --blend br1440.blend --out renders --kamera "15,-9,1.6:0,0,1.8:50"

Kamera als "x,y,z:zx,zy,zz:brennweite" (Zug-Koordinaten, z oben, Zug fährt nach +x).
"""
import os
import sys
import math
import argparse
import bpy
from mathutils import Vector

# Zug-Koordinaten: x = 0 in der Zugmitte, Front von Wagen 1 bei +x (Länge/2)
VIEWS = {
    "front34": ((10.0, -7.5, 2.0), (0.0, 0.0, 1.9), 40, "front"),
    "front": ((22.0, 0.0, 1.9), (0.0, 0.0, 1.9), 70, "front"),
    "seite": ((0.0, -60.0, 2.0), (0.0, 0.0, 2.0), 50, "mitte"),
    "seite_kopf": ((-6.0, -16.0, 1.9), (-6.0, 0.0, 1.9), 45, "front"),
    "oben": ((14.0, -8.0, 12.0), (-2.0, 0.0, 2.5), 35, "front"),
    "dach": ((10.0, -10.0, 14.0), (-4.0, 0.0, 3.6), 40, "front"),
    "heck34": ((-10.0, -7.5, 2.0), (0.0, 0.0, 1.9), 40, "heck"),
    "drehgestell": ((-4.2, -5.0, 0.9), (-4.7, 0.0, 0.6), 35, "front"),
    "jakobs": ((-2.0, -5.5, 1.0), (0.0, 0.0, 0.7), 35, "joint"),
    "fuehrerstand": ((-3.55, 0.55, 2.75), (-1.4, -0.15, 2.05), 20, "front"),
    "tf_sicht": ((-2.85, 0.0, 2.85), (6.0, 0.0, 2.2), 24, "front"),
    "innen": ((-14.0, 0.0, 2.15), (0.0, 0.0, 1.6), 18, "front"),
    "innen_mitte": ((-4.0, 0.9, 2.1), (4.0, -0.4, 1.5), 16, "joint"),
}


def setup_world(studio=False, sun_rot=-35.0, sun_elev=50.0):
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
    sun = bpy.data.lights.new("Sonne", "SUN")
    sun.energy = 3.2 if not studio else 2.0
    sun.angle = math.radians(1.5)
    so = bpy.data.objects.new("Sonne", sun)
    so.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_rot))
    sc.collection.objects.link(so)
    # Boden: Schotter grob als Rauschen
    me = bpy.data.meshes.new("Boden")
    s = 300
    me.from_pydata([(-s, -s, -0.2), (s, -s, -0.2), (s, s, -0.2), (-s, s, -0.2)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Boden", me)
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new("Schotter")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.9
    noise = m.node_tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 300
    ramp = m.node_tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.10, 0.095, 0.09, 1)
    ramp.color_ramp.elements[1].color = (0.30, 0.29, 0.28, 1)
    m.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    m.node_tree.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    me.materials.append(m)


def gleis(x0=-60, x1=60):
    """Einfaches Gleis (Schienen, Schwellen) als Bezug im Bild."""
    sc = bpy.context.scene
    verts, faces = [], []

    def quad_box(x0_, x1_, y0, y1, z0, z1):
        b = len(verts)
        for x in (x0_, x1_):
            for y in (y0, y1):
                for z in (z0, z1):
                    verts.append((x, y, z))
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            faces.append(tuple(b + i for i in f))
    for s in (-1, 1):
        quad_box(x0, x1, s * 0.7175 - 0.035, s * 0.7175 + 0.035, -0.172, 0.0)
    x = x0
    while x < x1:
        quad_box(x - 0.13, x + 0.13, -1.3, 1.3, -0.4, -0.17)
        x += 0.6
    me = bpy.data.meshes.new("Gleis")
    me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new("Gleis", me)
    sc.collection.objects.link(ob)
    m = bpy.data.materials.new("Gleis")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.12, 0.1, 0.09, 1)
    b.inputs["Roughness"].default_value = 0.7
    b.inputs["Metallic"].default_value = 0.5
    me.materials.append(m)


def camera(name, pos, target, lens, sensor=36.0):
    sc = bpy.context.scene
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = sensor
    cam.clip_start = 0.05
    cam.clip_end = 500
    ob = bpy.data.objects.new(name, cam)
    sc.collection.objects.link(ob)
    ob.location = pos
    d = Vector(target) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    return ob


def bezug(view_anchor, zug_laenge):
    """Kamerapositionen sind relativ zu einem Bezugspunkt angegeben."""
    if view_anchor == "front":
        return Vector((zug_laenge / 2, 0, 0))
    if view_anchor == "heck":
        return Vector((-zug_laenge / 2, 0, 0))
    if view_anchor == "joint":
        return Vector((zug_laenge / 2 - 20.25, 0, 0))
    return Vector((0, 0, 0))


def render(out, views, samples=64, res=(1280, 800), studio=False, extra=None, zug_laenge=None):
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
    items = [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
    sc.view_settings.view_transform = "AgX" if "AgX" in items else "Filmic"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast" if sc.view_settings.view_transform == "AgX" else "None"
    except Exception:
        pass
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = -1.8 if not studio else -0.3
    setup_world(studio)
    gleis()
    if zug_laenge is None:
        zug_laenge = float(sc.get("zug_laenge", 73.3))
    os.makedirs(out, exist_ok=True)
    todo = []
    for v in views:
        pos, tgt, lens, anchor = VIEWS[v]
        a = bezug(anchor, zug_laenge)
        todo.append((v, a + Vector(pos), a + Vector(tgt), lens))
    for k, (pos, tgt, lens) in enumerate(extra or []):
        todo.append((f"kamera{k}", Vector(pos), Vector(tgt), lens))
    for name, pos, tgt, lens in todo:
        camera("Kamera_" + name, pos, tgt, lens)
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("gerendert", sc.render.filepath, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True)
    ap.add_argument("--out", default="renders")
    ap.add_argument("--views", default="front34")
    ap.add_argument("--kamera", action="append", default=[])
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default="1280x800")
    ap.add_argument("--studio", action="store_true")
    a = ap.parse_args(sys.argv[1:])
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    w, h = map(int, a.res.split("x"))
    extra = []
    for k in a.kamera:
        p, t, f = k.split(":")
        extra.append((tuple(map(float, p.split(","))), tuple(map(float, t.split(","))), float(f)))
    views = [v for v in a.views.split(",") if v]
    render(a.out, views, a.samples, (w, h), a.studio, extra)
