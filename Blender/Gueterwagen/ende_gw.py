"""Wagenenden nach UIC: Puffer 450 x 340, Zughaken, Schraubenkupplung, Hauptluftleitung, Griffe und Tritte für die Rangierer.

Ein Ende zeigt immer nach +x; das andere ist um 180 Grad gedreht. Wie auf den Werkfotos hängt der Bremsschlauch vom Betrachter vor dem
Wagenende aus links neben dem Haken (y < 0)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from basis_gw import *          # noqa: F401,F403
from basis_gw import laengs, quer, hoch, doppelt, rohr, quader, blech, ebene_x
import bau
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rot_y, rot_z, tube
import kupplung193 as KU

Z, UEBER = 1.060, .620          # Pufferhöhe, Pufferebene vor dem Kopfstück
Y_HAHN = -.300


# ======================================================================= Zug- und Stoßeinrichtung
def zug_stoss(mb, M, la, xk, xp, b=.450, h=.340, gross=True, griffe=True, zh=.905):
    """Feste Teile am Kopfstück xk: Puffer, Zughaken mit Führung, Luftabsperrhahn, gelbe Kupplergriffe."""
    for s in (1, -1):
        KU.puffer(mb, M, xp, s * .875, b=b, h=h, x_fuss=xk, r=.050, gross=gross)
        if griffe: rohr(mb, M["gw_gelb"], [(xk - .010, s * .620, zh), (xk + .075, s * .720, zh - .120), (xk + .075, s * 1.000, zh - .120), (xk - .010, s * 1.100, zh)], .0125, .035, 8, 3)
    KU.zughaken(mb, M, xp); x = xp - KU.HAKEN_R; quader(mb, M["kupplung"], (xk - .100, x - .100), (-.030, .030), (Z - .046, Z + .034)); R = box(-.150, Z - .100, .150, Z + .100).difference(box(-.045, Z - .060, .045, Z + .055)); laengs(mb, la, R, xk, xk + .042); [KU.bolzen_x(mb, M["schraube_dunkel"], xk + .042, a * .115, Z + c * .070, .015, .013) for a in (1, -1) for c in (1, -1)]
    p = np.array([xk + .110, Y_HAHN, 1.052]); KU.absperrhahn(mb, M, p, "rot", s=-1); cylinder(mb, la, p - [.140, 0, 0], p - [.050, 0, 0], .022, 12); quader(mb, la, (xk, xk + .060), (Y_HAHN - .040, Y_HAHN + .040), (1.010, 1.022)); return p + [.034, 0, -.098]


def hahnauslauf(xk): return np.array([xk + .144, Y_HAHN, .954])


def kupplung_haengend(mb, M, xp, z=Z):
    """Unbenutzte Schraubenkupplung: hängt am Haken senkrecht herunter."""
    m = M["kupplung"]; x = xp - KU.HAKEN_R + .056; a, n, o, k = (x, z - .042), (x + .006, z - .250), (x + .010, z - .470), (x + .014, z - .690); [KU._lasche(mb, m, a, n, s * .043) for s in (1, -1)]; cylinder(mb, m, (a[0], -.066, a[1]), (a[0], .066, a[1]), .019, 14); cylinder(mb, m, (n[0], -.085, n[1]), (n[0], .085, n[1]), .026, 14); add_box(mb, m, (.060, .060, .062), (n[0], 0, n[1]), r=.010); KU._spindel(mb, M, n, o); KU._buegel(mb, m, o, k)
    h = np.array([(n[0] + o[0]) / 2, 0.0, (n[1] + o[1]) / 2]); add_box(mb, m, (.050, .050, .050), h, r=.012); tube(mb, m, np.array([h, h + [.0, -.100, .0], h + [.0, -.235, -.020]]), .0125, 8); add_lathe(mb, m, [(0.0, .020), (.020, .012), (.022, -.010), (.012, -.024)], 12, mat4(frame_from_axis((0, -1, -.1)), h + [0, -.240, -.021]))


def kuppelteile(M, xk, xp, art):
    """Bewegliche Teile eines Endes als eigenes Netz. art: 'fest' (Kupplung liegt im Haken des Nachbarn), 'gast' (der Nachbar hat
    gekuppelt, die eigene Kupplung hängt), 'frei' (Zugende, auch der Schlauch hängt)."""
    mb = MeshBuilder(); q = hahnauslauf(xk)
    if art == "fest": KU.kupplung_fest(mb, M, xp)
    else: kupplung_haengend(mb, M, xp)
    if art == "frei": KU.schlauch(mb, M, [q, q + [.016, -.006, -.110], q + [.030, -.010, -.260], q + [.028, -.004, -.400], q + [.018, .004, -.500]], "rot", kopfachse=(1, 0, 0))
    else: KU.schlauch_verbunden(mb, M, q, xp, s=-1)
    return mb


# ======================================================================= Griffe, Tritte, Signale
def rost(mb, M, x, y, z, d=.030):
    """Trittrost mit Rahmen und Querstäben; x, y = Bereiche."""
    m = M["gw_rost"]; x, y = sorted(x), sorted(y); r = box(x[0], y[0], x[1], y[1]); hoch(mb, m, r.difference(r.buffer(-.008, join_style=2)), z - d, z); n = max(3, int((x[1] - x[0]) / .034)); [quader(mb, m, (a - .0022, a + .0022), (y[0] + .006, y[1] - .006), (z - d + .004, z - .001)) for a in np.linspace(x[0], x[1], n + 1)[1:-1]]; k = max(2, int((y[1] - y[0]) / .090)); [quader(mb, m, (x[0] + .006, x[1] - .006), (b - .002, b + .002), (z - .016, z - .003)) for b in np.linspace(y[0], y[1], k + 1)[1:-1]]


def tritt(mb, M, la, x, s, y=1.300, z=.470, oben=.905, tief=.340, breit=.300):
    """Rangiertritt am Kopfstück: Rost an zwei gebogenen Flachstählen."""
    rost(mb, M, (x - tief / 2, x + tief / 2), (s * (y - breit), s * y), z)
    for e in (-1, 1): p = np.array([(x + e * tief * .30, s * (y - breit + .030), oben), (x + e * tief * .30, s * (y - breit + .030), z + .160), (x + e * tief * .42, s * (y - breit + .080), z - .020), (x + e * tief * .42, s * y, z - .036)]); rohr(mb, la, p, .015, .070, 8, 4)


def griffbuegel(mb, M, x, y, z0, z1, breit=.240, r=.0165, nach=-1, mat="gw_gelb", fuss=None, la=None):
    """Hoher Haltebügel (Schlaufe) neben dem Puffer auf einem Standrohr; nach = Seite der Schlaufe in x."""
    m = M[mat]; b = nach * breit; rohr(mb, m, [(x, y, z0), (x, y, z1), (x + b, y, z1), (x + b, y, z1 - .560), (x, y, z1 - .560)], r, .055, 10, 4)
    if la is not None and fuss is not None: cylinder(mb, la, (x, y, fuss), (x, y, z0 + .030), r + .008, 12)


def bodengriff(mb, M, x, s, y, z0=.930, z1=1.130, breit=.110):
    """Kleiner gelber Griff an der Wagenecke."""
    rohr(mb, M["gw_gelb"], [(x, s * y, z1), (x, s * (y + .070), z1), (x, s * (y + .070), z0), (x, s * y, z0)], .011, .030, 8, 3); rohr(mb, M["gw_gelb"], [(x - breit, s * y, z1), (x - breit, s * (y + .070), z1), (x - breit, s * (y + .070), z0), (x - breit, s * y, z0)], .011, .030, 8, 3) if breit < 0 else None


def seilhaken(mb, M, x, s, y, z=.920, mat="gw_gelb"):
    """Seilhaken am Langträger."""
    m = M[mat]; g = Polygon([(-.050, .080), (.050, .080), (.046, -.030), (.070, -.060), (.112, -.048), (.128, -.020), (.150, -.040), (.130, -.090), (.070, -.116), (.010, -.098), (-.030, -.050)]).buffer(.006).buffer(-.004); quer(mb, m, bau.shapely.affinity.translate(g, x, z), s * y, s * (y + .034))


def lampenhalter(mb, M, x, y, z, la):
    """Schlussscheibenhalter an der Ecke des Kopfstücks."""
    quader(mb, la, (x, x + .034), (y - .034, y + .034), (z - .050, z + .046)); quader(mb, M["gw_schwarz"], (x + .010, x + .024), (y - .020, y + .020), (z + .046, z + .048))


def zugschlusstafel(mb, M, x, y, z, b=.300, h=.200):
    """Zg 2: rückstrahlende Tafel, seitlich weiße, oben und unten rote Dreiecke; Halter auf der Rückseite."""
    quader(mb, M["gw_schwarz"], (x - .010, x), (y - b / 2, y + b / 2), (z - h / 2, z + h / 2)); quader(mb, M["gw_zink"], (x - .030, x - .010), (y - .018, y + .018), (z - h / 2 - .070, z)); q = [(y - b / 2 + .006, z - h / 2 + .006), (y + b / 2 - .006, z - h / 2 + .006), (y + b / 2 - .006, z + h / 2 - .006), (y - b / 2 + .006, z + h / 2 - .006)]
    for i in range(4): ebene_x(mb, M["zg2_rot" if i % 2 == 0 else "zg2_weiss"], Polygon([q[i], q[(i + 1) % 4], (y, z)]), x + .0012)


def kopfstueck(mb, la, xk, b, z0, z1, t=.014, tief=.120):
    """Pufferbohle als U-Profil, Rücken nach außen."""
    quader(mb, la, (xk - t, xk), (-b, b), (z0, z1)); quader(mb, la, (xk - tief, xk - t), (-b, b), (z1 - t, z1)); quader(mb, la, (xk - tief, xk - t), (-b, b), (z0, z0 + t))
    for s in (1, -1): quader(mb, la, (xk - .004, xk + .010), (s * .640, s * 1.110), (Z - .205, min(Z + .200, z1 - .002)))


# ======================================================================= Bremsausrüstung unter dem Wagen
def bremszylinder(mb, M, x, y, z, r=.165, l=.340, e=1, mat="gw_grau"):
    m = M[mat]; T = mat4(rot_y(e * math.pi / 2), (x, y, z)); add_lathe(mb, m, [(0.0, l), (r * .55, l), (r * .94, l - .030), (r, l - .070), (r, .012), (r + .018, .012), (r + .018, -.012), (r, -.012), (r * .96, -.060), (.060, -.100), (.034, -.110), (.034, -.220), (0.0, -.220)][::-1] if False else [(0.0, l), (r * .55, l), (r * .94, l - .030), (r, l - .070), (r, .012), (r + .018, .012), (r + .018, -.012), (r, -.012), (r * .96, -.060), (.060, -.100), (.034, -.110), (.034, -.220)], 22, T)


def luftbehaelter(mb, M, a, b, r=.170, mat="gw_grau"):
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); add_lathe(mb, M[mat], [(0.0, L), (r * .60, L - .012), (r * .93, L - .050), (r, L - .100), (r, .100), (r * .93, .050), (r * .60, .012), (0.0, 0.0)], 24, mat4(frame_from_axis(b - a), a)); d = (b - a) / L
    for t in (.24, .76): p = a + d * L * t; add_lathe(mb, M["gw_schwarz"], [(r + .004, .022), (r + .004, -.022)], 24, mat4(frame_from_axis(d), p))


def steuerventil(mb, M, x, y, z):
    """Steuerventil KE mit Ventilträger und Löseventil."""
    m = M["gw_grau"]; quader(mb, m, (x - .110, x + .110), (y - .070, y + .070), (z - .120, z + .130), r=.020); [add_lathe(mb, m, [(0.0, .100), (.052, .096), (.062, .080), (.062, 0.0)], 14, mat4(frame_from_axis((e, 0, 0)), (x + e * .110, y, z + d))) for e, d in ((1, .040), (-1, .040), (1, -.060))]; add_lathe(mb, m, [(0.0, .090), (.050, .086), (.060, .070), (.060, 0.0)], 14, mat4(frame_from_axis((0, 0, -1)), (x, y, z - .120)))


def umstellhebel(mb, M, la, x, s, y, z, farbe="gw_gelb", winkel=35):
    """Umstellhebel (G-P oder leer-beladen) vor seiner Tafel."""
    quader(mb, la, (x - .120, x + .120), (s * y, s * (y + .010)), (z - .085, z + .085)); a = math.radians(winkel); p = np.array([x, s * (y + .022), z]); cylinder(mb, M[farbe], (x, s * y, z), p + [0, s * .010, 0], .020, 12); cylinder(mb, M[farbe], p, p + np.array([math.sin(a), 0, -math.cos(a)]) * .150, .0105, 8); add_lathe(mb, M[farbe], [(0.0, .020), (.018, .012), (.020, 0.0), (.012, -.016)], 10, mat4(frame_from_axis((math.sin(a), 0, -math.cos(a))), p + np.array([math.sin(a), 0, -math.cos(a)]) * .155))


def loeseruf(mb, M, s, x, y, z):
    """Lösezug der Bremse: Drahtbügel am Langträger."""
    rohr(mb, M["gw_zink"], [(x - .09, s * (y - .10), z + .06), (x - .09, s * (y + .025), z), (x + .09, s * (y + .025), z), (x + .09, s * (y - .10), z + .06)], .0065, .030, 6, 3)
