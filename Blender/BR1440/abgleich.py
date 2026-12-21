"""Abgleich mit Fotos: Kamera aus einem Foto in Blender nachstellen, das Modell aus genau dieser
Sicht rendern und über das Foto legen (Überblendung und Umrisslinien).

Die Fotos dienen nur zum Abmessen und liegen nicht im Repository. Kameras (gelöst aus gemessenen
Bildpunkten, siehe README):

  KAMERAS[name] = dict(pos=(x, y, z), yaw=Grad, pitch=Grad, roll=Grad, f_px=..., w=..., h=...)
  Koordinaten "ab Kupplung": x = 0 an der vorderen Kupplungsebene von Wagen 1, x nach vorn,
  y nach links, z über SO. yaw: Blickrichtung gegen die -x-Achse, positiv zur rechten Zugseite (-y).
"""
import math
import os
import numpy as np
import bpy
from mathutils import Matrix, Vector

KAMERAS = {
    # Alstom Coradia Continental S-Bahn Nürnberg 01.jpg (iPhone SE 2, 28 mm KB), 1280 x 960
    # gelöst aus drei Wagenübergängen (16,4 m Teilung), Fenster- und Türkanten; Tür-Unterkante 0,76 m
    "sbahn01": dict(pos=(5.96, 11.96, 2.41), yaw=35.7, pitch=1.18, roll=0.0, f_px=1040.0, w=1280, h=960,
                    seite=+1),
    # Triebzüge der Baureihe 1440 ... Forstbrücke bei Altengronau (1440 038, Canon EOS 7D, 50 mm, beschnitten),
    # 1920 x 1361; gelöst aus Fenster- und Türecken von Wagen 1 und 2 (mittlerer Fehler 1,4 px)
    "forst": dict(pos=(49.795, 9.939, 1.869), yaw=6.682, pitch=1.008, roll=-0.029, f_px=7362.6, w=1920, h=1361,
                  seite=+1),
    # 440.3DB 1440 (1440 352 A W).jpg (HLB ET 352 auf der Kaiserbrücke Mainz), 1280 x 721;
    # gelöst aus Tf-Tür, Fenstern, Fahrgasttür von Wagen 1 und vier Frontpunkten (mittlerer Fehler 3,9 px)
    "et352": dict(pos=(20.64, 9.24, 0.749), yaw=12.236, pitch=5.553, roll=-2.499, f_px=2165.9, w=1280, h=721,
                  seite=+1),
    # Bahnhof Bad Vilbel - Coradia Continental der HLB.jpg (HLB-Vierteiler fast von der Seite), 1280 x 958;
    # gelöst aus acht Fenstern und der Fahrgasttür des Endwagens (mittlerer Fehler 0,7 px). Die Lage entlang
    # des Zuges ist aus Punkten einer Ebene schwach bestimmt; die Unterkante der Fahrgasttür (0,76 m) bestätigt
    # diese Lösung. Die Nase am linken Bildrand liegt im Foto rund 15 px weiter rechts (Verzeichnung des
    # Weitwinkels am Bildrand).
    "badvilbel": dict(pos=(4.045, 28.368, 0.883), yaw=49.485, pitch=0.84, roll=-0.421, f_px=1095.72, w=1280,
                      h=958, seite=+1),
}


def kamera_matrix(k, x_kupplung):
    """Blender-Kameraobjekt-Matrix für eine Kamera aus KAMERAS (Kupplungsebene von Wagen 1 bei x_kupplung)."""
    th = math.radians(k["yaw"])
    pt = math.radians(k["pitch"])
    s = k.get("seite", 1)
    F = np.array([-math.cos(th) * math.cos(pt), -s * math.sin(th) * math.cos(pt), math.sin(pt)])
    up = np.array([0, 0, 1.0])
    R = np.cross(F, up)
    R /= np.linalg.norm(R)
    U = np.cross(R, F)
    rl = math.radians(k.get("roll", 0.0))
    R, U = R * math.cos(rl) + U * math.sin(rl), U * math.cos(rl) - R * math.sin(rl)
    M = np.eye(4)
    M[:3, 0] = R
    M[:3, 1] = U
    M[:3, 2] = -F
    p = np.array(k["pos"], float)
    p[0] += x_kupplung
    M[:3, 3] = p
    return Matrix(M.tolist())


def setze_kamera(name, x_kupplung):
    k = KAMERAS[name]
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("Abgleich_" + name)
    cam.sensor_fit = "HORIZONTAL"
    cam.sensor_width = 36.0
    cam.lens = k["f_px"] * 36.0 / k["w"]
    cam.clip_start = 0.1
    cam.clip_end = 500
    ob = bpy.data.objects.new("Abgleich_" + name, cam)
    sc.collection.objects.link(ob)
    ob.matrix_world = kamera_matrix(k, x_kupplung)
    sc.camera = ob
    sc.render.resolution_x = k["w"]
    sc.render.resolution_y = k["h"]
    sc.render.resolution_percentage = 100
    return ob


def render_ueberlagerung(name, foto, out, x_kupplung, samples=12, alpha=0.5):
    """Rendert das Modell aus der Fotokamera (durchsichtiger Hintergrund) und legt es über das Foto:
    out_blend.png (Überblendung), out_kante.png (Modellumrisse auf dem Foto)."""
    from PIL import Image, ImageFilter, ImageChops
    sc = bpy.context.scene
    setze_kamera(name, x_kupplung)
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    tmp = out + "_modell.png"
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    ph = Image.open(foto).convert("RGBA").resize((KAMERAS[name]["w"], KAMERAS[name]["h"]), Image.LANCZOS)
    md = Image.open(tmp).convert("RGBA")
    a = md.split()[3].point(lambda v: int(v * alpha))
    bl = ph.copy()
    bl.paste(md, (0, 0), a)
    bl.convert("RGB").save(out + "_blend.png")
    # Umrisse: Kanten des Alphakanals und Helligkeitssprünge des Renders
    g = md.convert("L").filter(ImageFilter.GaussianBlur(0.8))
    e1 = md.split()[3].filter(ImageFilter.FIND_EDGES)
    e2 = g.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 28 else 0)
    e = ImageChops.lighter(e1, e2).point(lambda v: 255 if v > 60 else 0)
    ed = ph.copy()
    col = Image.new("RGBA", ph.size, (0, 255, 255, 255))
    ed.paste(col, (0, 0), e)
    ed.convert("RGB").save(out + "_kante.png")
    return out + "_blend.png", out + "_kante.png"
