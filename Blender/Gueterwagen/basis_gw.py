"""Grundlagen der Güterwagen: Suchpfade, Kurzformen für Blech- und Profilteile, Stoffe.

Wagenkoordinaten: Ursprung Wagenmitte auf Schienenoberkante, +x zum vorderen Wagenende (Lokseite), y quer, z nach oben, Meter."""
import math
import os
import sys
import numpy as np
from shapely.geometry import Polygon, box

HIER = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HIER, "..", "BR193"), HIER):
    if p not in sys.path: sys.path.insert(0, p)
import flaechen193          # noqa: E402,F401  setzt die Suchpfade für die gemeinsamen Bausteine
import bau          # noqa: E402
from bau import MeshBuilder, add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_y, rot_z, tube          # noqa: E402,F401
from material import srgb          # noqa: E402
from materialhc import neu          # noqa: E402
from raumhc import ebene_x, ebene_y, ebene_z, quader, saeulenkoerper          # noqa: E402,F401

ROT = (214, 12, 12)          # Verkehrsrot der DB, wie an der Lok
GELB = (244, 178, 0)


# ======================================================================= Profile und Bleche
def laengs(mb, mat, geom, x0, x1, caps=True): extrude_2d(mb, mat, geom, abs(x1 - x0), plane_map((min(x0, x1), 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)), caps=caps)          # geom in (y, z)
def quer(mb, mat, geom, y0, y1, caps=True): extrude_2d(mb, mat, geom, abs(y1 - y0), plane_map((0, min(y0, y1), 0), (1, 0, 0), (0, 0, 1), (0, 1, 0)), caps=caps)          # geom in (x, z)
def hoch(mb, mat, geom, z0, z1, caps=True): saeulenkoerper(mb, mat, geom, z0, z1, caps)          # geom in (x, y)


def i_profil(y, z0, z1, b=.10, t=.014, s=.010):
    """Querschnitt eines I-Trägers in (y, z), Steg bei y."""
    return Polygon([(y - b / 2, z0), (y + b / 2, z0), (y + b / 2, z0 + t), (y + s / 2, z0 + t), (y + s / 2, z1 - t), (y + b / 2, z1 - t), (y + b / 2, z1), (y - b / 2, z1), (y - b / 2, z1 - t), (y - s / 2, z1 - t), (y - s / 2, z0 + t), (y - b / 2, z0 + t)])


def u_profil(y, z0, z1, b=.08, t=.012, nach=1):
    """Querschnitt eines U-Profils in (y, z): Steg bei y, Flansche nach nach."""
    n = nach; return Polygon([(y, z0), (y + n * b, z0), (y + n * b, z0 + t), (y + n * t, z0 + t), (y + n * t, z1 - t), (y + n * b, z1 - t), (y + n * b, z1), (y, z1)]).buffer(0)


def doppelt(pts):
    """Halber Umriss (x >= 0) um x = 0 gespiegelt, als Punktliste von links nach rechts."""
    p = [tuple(q) for q in pts]; return [(-a, b) for a, b in p[::-1] if a > 1e-9] + p


def rohr(mb, mat, pts, r=.0125, rr=.045, n=8, m=4): p = np.asarray(pts, float); tube(mb, mat, fillet_path(p, rr, m) if rr and len(p) > 2 else p, r, n)


def blech(mb, mat, p, d=.004):
    """Ebenes Viereck p (4 Punkte) als dünnes Blech, von beiden Seiten sichtbar."""
    p = np.asarray(p, float); n = np.cross(p[1] - p[0], p[2] - p[0]); n /= np.linalg.norm(n); a, b = p + n * d / 2, p - n * d / 2; mb.add(a, [(0, 1, 2, 3)], mat, flip_to=np.tile(n, (4, 1))); mb.add(b, [(0, 1, 2, 3)], mat, flip_to=np.tile(-n, (4, 1)))
    for i in range(4): j = (i + 1) % 4; m = (p[i] + p[j]) / 2 - p.mean(0); mb.add(np.array([a[i], a[j], b[j], b[i]]), [(0, 1, 2, 3)], mat, flip_to=np.tile(m, (4, 1)))


def balken(mb, mat, a, b, h, w, hoch_=(0, 0, 1)):
    """Rechteckstab von a nach b, h in Richtung hoch_, w quer dazu."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d /= L; u = np.asarray(hoch_, float); u = u - d * (u @ d); u /= np.linalg.norm(u); add_box(mb, mat, (L, w, h), (a + b) / 2, rot=np.column_stack([d, np.cross(u, d), u]))


def handrad(mb, mat, m, n, r=.20, speichen=3, dicke=.012, nabe=.035, tief=.05):
    """Handbremsrad um den Punkt m, Achse n."""
    R = frame_from_axis(n); t = np.linspace(0, 2 * math.pi, 25); m = np.asarray(m, float); tube(mb, mat, m + (np.stack([r * np.cos(t), r * np.sin(t), 0 * t], 1) @ R.T), dicke, 7, caps=False); add_lathe(mb, mat, [(0.0, .030), (nabe, .025), (nabe, -tief)], 14, mat4(R, m))
    for k in range(speichen): a = math.pi / 2 + 2 * math.pi * k / speichen; cylinder(mb, mat, m, m + R @ np.array([r * math.cos(a), r * math.sin(a), 0]), dicke * .8, 6, caps=False)


def feder(mb, mat, x, y, z0, z1, r, draht, wind=5, n=10):
    """Schraubenfeder mit angelegten Enden, senkrecht."""
    k = int(wind * n) + 1; t = np.linspace(0, wind * 2 * math.pi, k); f = np.clip((t - 1.2 * math.pi) / (t[-1] - 2.4 * math.pi), 0, 1); z = z0 + draht + (z1 - z0 - 2 * draht) * (.08 * t / t[-1] + .92 * f); tube(mb, mat, np.stack([x + r * np.cos(t), y + r * np.sin(t), z], 1), draht, 5, caps=False)


class Fein:
    """Während der Wagen gebaut wird, bekommen kleine Kanten nur eine Fase (spart Flächen); danach gilt wieder der alte Wert."""
    def __enter__(self): self.alt = bau.KANTEN_FEIN; bau.KANTEN_FEIN = .030
    def __exit__(self, *a): bau.KANTEN_FEIN = self.alt


# ======================================================================= Stoffe
def stoffe(M):
    """Grundstoffe der Wagen zusätzlich zu denen der Lok (Puffer, Kupplung, Schläuche, Rad kommen von dort)."""
    P = lambda n, f, **k: neu("GW " + n, srgb(*f), **k); M = dict(M)
    M["gw_dg"] = P("Drehgestell", (34, 34, 35), rough=.56, metal=.12); M["gw_feder"] = P("Feder", (30, 30, 31), rough=.48, metal=.25); M["gw_rad"] = P("Radscheibe", (52, 50, 48), rough=.55, metal=.30); M["gw_achse"] = P("Radsatzwelle", (70, 66, 60), rough=.50, metal=.45); M["gw_klotz"] = P("Bremsklotz", (74, 66, 58), rough=.80)
    M["gw_gelb"] = P("Griff gelb", GELB, rough=.34, coat=.4); M["gw_rost"] = P("Gitterrost verzinkt", (160, 163, 163), rough=.42, metal=.75); M["gw_zink"] = P("Verzinkt", (172, 175, 176), rough=.38, metal=.80); M["gw_schwarz"] = P("Schwarz matt", (22, 22, 23), rough=.60); M["gw_grau"] = P("Bremsgeraet grau", (66, 67, 68), rough=.50, metal=.15); M["gw_weiss"] = P("Weiss", (234, 236, 234), rough=.40); M["gw_holz"] = P("Ladeschwelle Holz", (128, 98, 66), rough=.82); M["gw_gummi"] = P("Gummi", (20, 20, 21), rough=.80); M["gw_rot"] = P("Hebel rot", (206, 20, 18), rough=.35, coat=.4); M["zg2_rot"] = P("Schlusstafel rot", (222, 16, 14), rough=.22, coat=.4); M["zg2_weiss"] = P("Schlusstafel weiss", (240, 242, 240), rough=.22, coat=.4)
    return M


def lack(M, name, farbe, rough=.30, coat=.85, metal=0.0):
    """Wagenlack in einer Farbe; einmal je Name angelegt."""
    k = "gw_lack_" + name
    if k not in M: M[k] = neu("GW Lack " + name, srgb(*farbe), rough=rough, coat=coat, coat_rough=.07, metal=metal)
    return M[k]
