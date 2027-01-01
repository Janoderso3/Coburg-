"""Bewegungen als benannte Spuren (im GLB je Spur eine Animation) und der Export.

Türen, Absenken („Kneeling“), Klapprampe an Tür 2, Wischer, Lenkung und Räder. Jede Spur beginnt in der Grundstellung;
„Lenkung“ läuft von geradeaus nach links (1 s), zurück, nach rechts (3 s) und zurück (4 s)."""
import math
import numpy as np
import bpy
from mathutils import Quaternion, Vector
import haut as H
import tueren as TU

FPS = 24
weich = lambda t: t * t * (3 - 2 * t)
teil = lambda t, a, b: min(1., max(0., (t - a) / (b - a)))
um = lambda achse, grad: Quaternion(Vector(achse), math.radians(grad))
KNIE = 2.05                                               # Neigung beim Absenken: 80 mm an der Türseite
EINSCHLAG = 38.                                           # kurveninneres Rad
LENKRAD = 810.                                            # Drehung am Lenkrad bis zum Anschlag


def spur(o, name, dauer, f, stufen=None):
    """Eine Spur für ein Objekt. f(t in s) → (Versatz in m, Drehung oder None)."""
    p0, r0 = o.location.copy(), (o.rotation_quaternion.copy() if o.rotation_mode == 'QUATERNION' else o.rotation_euler.to_quaternion()); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = r0; k = stufen or max(2, int(round(dauer * FPS / 2)))
    a = bpy.data.actions.new(f'{o.name}_{name}'); ad = o.animation_data or o.animation_data_create(); ad.action = a; alt = None
    for i in range(k + 1):
        t = dauer * i / k; v, q = f(t); fr = 1 + t * FPS
        if v is not None: o.location = p0 + Vector([float(x) for x in v]); o.keyframe_insert('location', frame=fr)
        if q is not None:
            q = q @ r0
            if alt is not None and alt.dot(q) < 0: q.negate()
            alt = q.copy(); o.rotation_quaternion = q; o.keyframe_insert('rotation_quaternion', frame=fr)
    tr = ad.nla_tracks.new(); tr.name = name; st = tr.strips.new(name, 1, ad.action); st.name = name; ad.action = None; o.location = p0; o.rotation_quaternion = r0


def bewegungen(O):
    for t in (1, 2):
        for s, vorn, spaet in (('v', True, 0.), ('h', False, .14)):
            k = lambda z, sp=spaet: weich(teil(z, sp, sp + 1.75)); fl = lambda z, v=vorn, t=t, k=k: (lambda d: (d[0], um((0, 0, 1), d[1])))(TU.flugbahn(t, v, k(z))); spur(O[f'Tuer_{t}{s}'], f'Tuer_{t}_auf', 1.9, fl); spur(O[f'Tuer_{t}{s}_Saeule'], f'Tuer_{t}_auf', 1.9, lambda z, v=vorn, k=k: (None, um((0, 0, 1), (-90 if v else 90) * k(z))))
    def knien(z):                                          # Aufbau kippt um die linke Radaufstandslinie, rechts 80 mm tiefer
        w = KNIE * weich(teil(z, 0, 2.2)); x = -1.05; r = math.radians(w); return (x - x * math.cos(r), 0, x * math.sin(r)), um((0, 1, 0), w)
    spur(O['Aufbau'], 'Kneeling', 2.2, knien)
    if 'Rampe' in O: spur(O['Rampe'], 'Rampe_auf', 3.0, lambda z: (None, um((0, 1, 0), O['Rampe']['winkel'] * weich(teil(z, 0, 3.0)))), 36)
    for s, w in (('R', -72.), ('L', 74.)):                  # Wischer: hin und zurück; Achse senkrecht zur Scheibe
        o = O['Wischer_' + s]; N = Vector(o['achse']); spur(o, 'Wischer', 1.5, lambda z, w=w, N=N: (None, Quaternion(N, math.radians(w * .5 * (1 - math.cos(2 * math.pi * z / 1.5))))), 24)
    inn = math.radians(EINSCHLAG); aus = math.atan(1 / (1 / math.tan(inn) + 2.1 / 5.875)); schlag = lambda z: math.sin(2 * math.pi * z / 4)      # geradeaus → links → geradeaus → rechts → geradeaus
    for s in 'RL':                                         # Ackermann: das kurveninnere Rad schlägt stärker ein
        def f(z, s=s): l = schlag(z); return None, Quaternion(Vector((0, 0, 1)), math.copysign(math.atan(abs(l) * math.tan(inn if (l > 0) == (s == 'L') else aus)), l))
        spur(O['Lenkung_V' + s], 'Lenkung', 4., f, 32)
    if 'Lenkrad' in O: spur(O['Lenkrad'], 'Lenkung', 4., lambda z: (None, Quaternion(Vector((0, 0, 1)), math.radians(schlag(z) * LENKRAD))), 96)
    for n in ('Rad_VR', 'Rad_VL', 'Rad_HR', 'Rad_HL'): spur(O[n], 'Raeder_rollen', 2., lambda z: (None, um((1, 0, 0), -180 * z)), 12)


def exportiere(datei, licht=False):
    for o in bpy.context.scene.objects: o.select_set(False)
    bpy.context.scene.render.fps = FPS; bpy.context.scene.frame_set(1)
    bpy.ops.export_scene.gltf(filepath=datei, export_format='GLB', export_yup=True, export_apply=False, export_extras=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_texcoords=True, export_normals=True, export_materials='EXPORT', export_image_format='AUTO', export_optimize_animation_size=True, export_vertex_color='ACTIVE' if licht else 'NONE')
