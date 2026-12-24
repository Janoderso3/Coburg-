"""Drehgestelle des VT 650 (Radstand 1,80 m, Räder 770 mm, beide Achsen angetrieben) nach der Stadler-Zeichnung und einem Werksfoto
eines gleichen Triebwagens: Außenrahmen, Achslager mit Schwinge, Luftfedern über der Rahmenmitte, senkrechte Dämpfer, Regelstange,
Radbremsen, Achsgetriebe mit Gelenkwelle. Nur das Drehgestell am Ende bei -x hat eine Magnetschienenbremse (Zeichnung).
Lokale Koordinaten: Mitte auf Schienenoberkante, +x zeigt zum eigenen Wagenende."""
import math
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

import flaechen650          # noqa: F401  setzt die Suchpfade
import bau
import masse650 as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, tube, mat4, rot_x, rot_y, rot_z, fillet_path
from drehgestell612 import platte, bolzen, scheibe
from flaechen650 import glatt

A, R = MA.RADSTAND / 2, MA.R_RAD
SI = 0.680                                             # halber Abstand der Radrückseiten
YI, YA = 0.858, 1.018                                  # Außenrahmen innen/außen


def radsatz(M):
    """Radsatz um die Achsmitte: Lauffläche blank, Radsteg mit Bremsscheibe und Bohrungen, weiße Kontrollstriche."""
    mb = MeshBuilder(); k = R - 0.385
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0)); add_lathe(mb, M["rad"], [(0.095, -0.03), (0.125, -0.03), (0.135, 0.0), (0.160, 0.012), (0.300, 0.012), (0.315, 0.004), (0.325, 0.0)][::-1], 40, T)
        add_lathe(mb, M["lauf"], [(0.325, 0.0), (0.4035, 0.0), (0.411, 0.008), (0.4135, 0.016), (0.4105, 0.024), (0.3965, 0.031), (0.389, 0.040), (0.3865, 0.065), (0.385, 0.095), (0.3815, 0.128), (0.3765, 0.135), (0.333, 0.135)][::-1], 48, T); add_lathe(mb, M["rad"], [(0.333, 0.135), (0.328, 0.128), (0.318, 0.112), (0.306, 0.106)], 40, T)
        add_lathe(mb, M["bremsscheibe"], [(0.306, 0.106), (0.304, 0.121), (0.172, 0.121), (0.170, 0.108)], 40, T, smooth=False); add_lathe(mb, M["rad"], [(0.170, 0.108), (0.145, 0.110), (0.135, 0.142), (0.122, 0.146), (0.088, 0.146)], 32, T); add_lathe(mb, M["drehgestell_grau"], [(0.075, 0.146), (0.075, 0.190), (0.0, 0.192)], 20, T)
        for j in range(8): a = (j + 0.5) * math.pi / 4; scheibe(mb, M["nische"], 0.238 * math.cos(a), 0.238 * math.sin(a), s * (SI + 0.1212), s, [(0.0, 0.0006), (0.013, 0.0006)], 12, smooth=False)
        for a in (0.62, 0.62 + math.pi): c, q = math.cos(a), math.sin(a); add_box(mb, M["weiss"], (0.060, 0.0015, 0.013), (0.336 * c, s * (SI + 0.1352), 0.336 * q), rot=rot_y(-a))
    cylinder(mb, M["drehgestell"], (0, -0.66, 0), (0, 0.66, 0), 0.080, 18, caps=False); return mb


# ------------------------------------------------------------------ Rahmen
_O = [(0, .470), (.470, .470), (.540, .492), (.630, .548), (1.080, .550), (1.130, .540)]
_U = [(0, .292), (.285, .292), (.330, .302), (.480, .418), (.560, .468), (.640, .512), (1.080, .514), (1.130, .512)]


def _sp(p): return [(-x, z) for x, z in p[:0:-1]] + list(p)


def rahmenseite(mb, M, s):
    """Trogförmiger Kastenträger vor den Rädern mit Gurten, Mittelkonsole und Aufnahme der Luftfeder."""
    G = M["drehgestell"]; o, u = _sp(_O), _sp(_U); platte(mb, G, Polygon(o + u[::-1]).buffer(0), s * (YI + .010), s * (YA - .012), fase=0)
    for l in (o, u): platte(mb, G, LineString(l).buffer(.0070, cap_style=2, join_style=2), s * YI, s * YA, fase=0)
    platte(mb, G, [(-.170, .505), (.170, .505), (.150, .470), (.075, .318), (.050, .300), (-.050, .300), (-.075, .318), (-.150, .470)], s * YA, s * (YA + .018), fase=.004); platte(mb, G, [(-.070, .395), (.080, .395), (.080, .480), (-.070, .480)], s * (YA + .018), s * (YA + .040), r=.006, fase=.004)
    bolzen(mb, M["messing"], .005, .418, s * (YA + .040), s, .010, .008); add_box(mb, G, (.280, .230, .022), (0, s * .930, .512), r=.004)
    for x in (-.120, .120): cylinder(mb, M["schraube_dunkel"], (x, s * 1.015, .523), (x, s * 1.015, .540), .016, 6)
    for x in (.400, -.190):          # Halter mit Langlöchern
        platte(mb, G, [(x - .040, .318), (x + .040, .318), (x + .040, .405), (x - .040, .405)], s * YA, s * (YA + .012), fase=0); platte(mb, G, [(x - .006, .245), (x + .006, .245), (x + .006, .400), (x - .006, .400)], s * (YA + .012), s * (YA + .030), fase=0); [bolzen(mb, M["schraube"], x + q, .378, s * (YA + .012), s, .012, .008) for q in (-.025, .025)]


def achslager(mb, M, e, s):
    """Achslagergehäuse mit vier Schrauben, unten angeschraubtes Unterteil, Schwinge zur Drehgestellmitte, Gummifeder am Schwingenende."""
    G, H, K = M["drehgestell"], M["drehgestell_grau"], M["schraube"]; x = lambda q: e * (A + q); p = lambda P: [(x(q), z) for q, z in P]; ya = 1.000
    platte(mb, G, p([(-.098, .305), (-.098, .475), (-.078, .505), (.078, .505), (.098, .475), (.098, .305), (.078, .285), (-.078, .285)]), s * .845, s * ya, fase=.008)
    if e > 0: scheibe(mb, H, x(0), R, s * ya, s, [(0.0, .030), (.078, .030), (.084, .024), (.086, .0)], 28); bolzen(mb, M["messing"], x(.068), R, s * (ya + .028), s, .010, .010)
    else:
        platte(mb, H, p([(-.048, .340), (.048, .340), (.048, .430), (-.048, .430)]), s * ya, s * (ya + .034), fase=.004); scheibe(mb, G, x(0), R, s * (ya + .034), s, [(0.0, .016), (.020, .016), (.026, .010), (.028, .0)], 16); [bolzen(mb, K, x(a), R + b, s * (ya + .034), s, .008, .006) for a in (-.033, .033) for b in (-.033, .033)]
        cylinder(mb, H, (x(-.050), s * (ya + .018), R), (x(-.125), s * (ya + .018), R), .016, 10); tube(mb, M["kabel"], fillet_path([(x(-.110), s * (ya + .018), R), (x(-.260), s * (ya + .020), R + .002), (x(-.355), s * (ya + .015), R + .045), (x(-.300), s * (ya + .010), .490), (x(-.120), s * (ya + .005), .520), (x(-.070), s * (ya - .05), .600)], .05), .0095, 7)
    for a in (-.075, .075):
        for z in (.310, .460): bolzen(mb, K, x(a), z, s * ya, s, .016, .012)
    for a in (-.114, .114): add_box(mb, H, (.024, .110, .170), (x(a), s * .930, .390), r=.004); [bolzen(mb, K, x(a), z, s * .985, s, .010, .008) for z in (.330, .450)]; [add_box(mb, G, (.028, .050, .014), (x(a), s * .960, z), r=.002) for z in (.298, .482)]
    u = Polygon(p([(-.120, .300), (-.108, .162), (.108, .162), (.120, .300)])).difference(box(*sorted((x(-.040), x(.040)))[:1], .182, sorted((x(-.040), x(.040)))[1], .262)); platte(mb, G, u, s * .865, s * (ya - .010), fase=.006); [bolzen(mb, K, x(a), .218, s * (ya - .010), s, .021, .016) for a in (-.080, .080)]; add_box(mb, M["nische"], (.080, .010, .080), (x(0), s * .900, .222))
    platte(mb, G, p([(-.105, .183), (-.105, .255), (-.440, .292), (-.478, .286), (-.478, .216), (-.440, .212)]), s * .890, s * .985, fase=.006)          # Schwinge
    T = mat4(None, (x(-.485), s * .940, 0)); add_lathe(mb, M["gummi"], [(0.0, .362), (.036, .362), (.036, .350), (.028, .343), (.036, .333), (.028, .323), (.036, .313), (.028, .303), (.036, .293), (.030, .283), (.030, .262)], 16, T); add_lathe(mb, G, [(0.0, .372), (.044, .372), (.044, .360), (0.0, .360)], 16, T); add_lathe(mb, K, [(0.0, .212), (.012, .212), (.014, .216), (.014, .262)], 8, T)
    add_box(mb, G, (.090, .100, .030), (x(-.485), s * .940, .385), r=.004)


def daempfer_seite(mb, M, s):
    """Senkrechter Dämpfer mit Kastenkonsole, zweiter Dämpfer, Regelstange der Luftfeder."""
    D, H = M["daempfer_dunkel"], M["drehgestell_grau"]; y = s * 1.115; cylinder(mb, D, (.328, y, .505), (.328, y, .720), .0385, 20); cylinder(mb, D, (.328, y, .335), (.328, y, .510), .0335, 18); cylinder(mb, H, (.328, y - .030, .308), (.328, y + .030, .308), .030, 16); cylinder(mb, M["schraube"], (.328, s * YA, .308), (.328, y + s * .045, .308), .012, 8); add_box(mb, M["drehgestell"], (.110, .100, .024), (.300, s * 1.055, .330), r=.004)
    cylinder(mb, D, (-.470, y, .505), (-.470, y, .720), .026, 16); cylinder(mb, H, (-.470, y, .430), (-.470, y, .505), .012, 8); add_box(mb, M["drehgestell"], (.050, .130, .018), (-.470, s * 1.060, .438), r=.003); cylinder(mb, H, (-.470, y, .492), (-.470, y, .506), .030, 12)
    cylinder(mb, M["schraube"], (.475, s * 1.085, .330), (.475, s * 1.085, .720), .0075, 8); cylinder(mb, D, (.475, s * 1.085, .400), (.475, s * 1.085, .605), .0100, 8); add_box(mb, M["drehgestell"], (.040, .080, .030), (.475, s * 1.050, .345), r=.004)


def luftfeder(mb, M, s):
    T = mat4(None, (0, s * .930, 0)); add_lathe(mb, M["luftfeder"], [(.170, .602), (.196, .588), (.204, .565), (.196, .543), (.168, .530), (.120, .524)], 32, T); add_lathe(mb, M["drehgestell"], [(0.0, .612), (.182, .612), (.184, .600), (.150, .598)], 28, T); add_lathe(mb, M["drehgestell"], [(.130, .530), (.140, .520)], 24, T)


def zange(mb, M, e, s):
    """Bremszange an der Radbremsscheibe zur Drehgestellmitte hin."""
    G, H = M["drehgestell"], M["drehgestell_grau"]; x = lambda q: e * (A - q); p = lambda a, b, c, d: [(x(a), c), (x(b), c + .015), (x(b), d - .015), (x(a), d)]
    for y0, y1 in ((.812, .842), (.655, .685)): platte(mb, H, p(.300, .150, R - .090, R + .100), s * y0, s * y1, fase=0)
    add_box(mb, G, (.110, .230, .150), (x(.415), s * .745, R + .010), r=.018); cylinder(mb, G, (x(.430), s * .640, R + .030), (x(.430), s * .470, R + .030), .085, 18); platte(mb, G, p(.420, .240, R - .060, R + .070), s * .842, s * .856, fase=0); platte(mb, G, p(.420, .240, R - .060, R + .070), s * .620, s * .650, fase=0)


def antrieb(mb, M):
    """Achsgetriebe auf beiden Achsen, Gelenkwelle zwischen ihnen und zum Fahrmotor am Wagenende."""
    O, H = M["motorblock"], M["drehgestell_grau"]
    for e in (1, -1):
        scheibe(mb, O, e * A, R, -.150, 1, [(0.0, .300), (.150, .300), (.205, .270), (.225, .200), (.225, .100), (.205, .030), (.150, 0.0), (0.0, 0.0)], 26); add_box(mb, O, (.420, .200, .210), (e * A, 0.0, R + .030), r=.030); cylinder(mb, H, (e * A - .235, 0, R + .030), (e * A + .235, 0, R + .030), .085, 18); add_box(mb, O, (.110, .080, .260), (e * (A - .10), -.250, R + .060), r=.012)
    for a, b in ((-A + .235, A - .235), (A + .235, 1.560)):
        cylinder(mb, M["daempfer_dunkel"], (a + .09, 0, R + .030 + (.02 if a > 0 else 0)), (b - .09, 0, R + .030 + (.06 if a > 0 else 0)), .048, 18)
        for q in (a + .045, b - .045): cylinder(mb, H, (q - .030, 0, R + .030 + (.02 if a > 0 else 0)), (q + .030, 0, R + .030 + (.02 if a > 0 else 0)), .070, 14)


def magnetbremse(mb, M, s):
    """Magnetschienenbremse: acht Polschuhe, Endstücke, Träger, Tragzylinder (Zeichnung, linkes Drehgestell)."""
    G, D = M["drehgestell"], M["trog_dunkel"]; y = s * .7555; add_box(mb, D, (1.090, .090, .022), (0, y, .143), r=.003)
    for i in range(8): add_box(mb, G, (.088, .078, .118), (-.350 + .100 * i, y, .072), r=.004)
    for e in (-1, 1): platte(mb, G, [(e * .408, .010), (e * .500, .010), (e * .565, .050), (e * .565, .092), (e * .538, .142), (e * .408, .142)], y - .039, y + .039, fase=0); cylinder(mb, G, (e * .395, y, .250), (e * .395, y, .410), .034, 16); cylinder(mb, M["schraube"], (e * .395, y, .150), (e * .395, y, .260), .014, 8); add_box(mb, G, (.160, .120, .030), (e * .395, s * .830, .400), r=.006)
    add_box(mb, D, (.800, .110, .088), (.150, y + s * .010, .204), r=.006); add_box(mb, G, (.400, .012, .080), (.150, y + s * .068, .204), r=.004); [bolzen(mb, M["schraube"], x, z, y + s * .074, s, .007, .005) for x in (-.040, .340) for z in (.172, .236)]; tube(mb, M["kabel"], fillet_path([(.560, y + s * .02, .190), (.720, s * 1.010, .186), (.860, s * 1.030, .260), (1.030, s * 1.060, .470), (1.080, s * 1.080, .640)], .08), .014, 8)


def raeumer(mb, M, s):
    """Schienenräumer mit Strebe und Sandrohr vor dem äußeren Radsatz."""
    G = M["drehgestell"]; y = s * .7555; add_box(mb, G, (.012, .170, .300), (1.408, y, .242), r=.003); add_box(mb, G, (.110, .150, .012), (1.445, y, .386), r=.003); platte(mb, G, [(1.412, .385), (1.445, .375), (1.476, .300), (1.412, .160)], y - .006, y + .006, fase=0); add_box(mb, G, (.012, .170, .230), (1.476, y, .200), r=.003)
    platte(mb, G, [(1.180, .052), (1.300, .052), (1.690, .160), (1.740, .200), (1.728, .270), (1.705, .270), (1.700, .215), (1.300, .092)], y - .045, y + .045, r=.004, fase=.004); [bolzen(mb, M["schraube"], 1.300 + q, .098 + q * .27, y + s * .046, s, .010, .008) for q in (0, .04)]; cylinder(mb, G, (1.476, y, .262), (1.720, y, .262), .018, 10)
    tube(mb, M["gummi"], fillet_path([(1.090, s * 1.130, .460), (1.090, s * 1.130, .300), (1.140, s * 1.060, .265), (1.290, s * .800, .255), (1.250, s * .760, .110)], .06), .0145, 8)


def rahmen(M, mg, sch=None, sm=None):
    mb = MeshBuilder(); G = M["drehgestell"]; antrieb(mb, M)
    for s in (1, -1):
        rahmenseite(mb, M, s); daempfer_seite(mb, M, s); luftfeder(mb, M, s); raeumer(mb, M, s)
        for e in (1, -1): achslager(mb, M, e, s); zange(mb, M, e, s)
        if mg: magnetbremse(mb, M, s)
        for x in (-.300, .300): add_box(mb, G, (.150, .420, .130), (x, s * .660, .395), r=.012)
        tube(mb, M["kabel"], fillet_path([(-.02, s * (YA + .030), .400), (.060, s * (YA + .045), .470), (.085, s * (YA + .050), .560), (.050, s * 1.060, .720)], .05), .010, 7); tube(mb, M["kabel"], fillet_path([(.700, s * 1.010, .590), (.620, s * 1.030, .520), (.250, s * 1.034, .455), (-.250, s * 1.034, .455), (-.560, s * 1.034, .490), (-.800, s * 1.020, .575)], .05), .0085, 6)
    add_box(mb, G, (.460, 1.500, .170), (0, 0, .400), r=.018); add_box(mb, G, (.300, .700, .060), (0, 0, .505), r=.010); add_lathe(mb, M["drehgestell_grau"], [(0.0, .800), (.110, .800), (.110, .560), (.170, .545), (.170, .500)], 24, None)
    for e in (1, -1): cylinder(mb, G, (e * 1.100, -.900, .528), (e * 1.100, .900, .528), .034, 14)
    if sch: sch.drehgestell(sm, YA)
    return mb


def baue_drehgestelle(M, parent, coll=None, sch=None):
    """Zwei Drehgestelle; das hintere ist um 180 Grad gedreht. Rückgabe [(Rahmenobjekt, [Radsätze])]."""
    rs = radsatz(M).mesh("Radsatz VT650"); out = []; import bpy
    for nr, (x, w, mg) in enumerate(((MA.DREHZAPFEN, 0.0, False), (-MA.DREHZAPFEN, math.pi, True)), 1):
        sm = MeshBuilder() if sch else None; ob = rahmen(M, mg, sch, sm).build(f"Drehgestell{nr}", coll, parent); ob.location = (x, 0, 0); ob.rotation_euler = (0, 0, w); saetze = []
        if sm is not None and len(sm): sm.build(f"Drehgestell{nr}_Schilder", coll, ob)
        for j, q in enumerate((A, -A), 1): r = bpy.data.objects.new(f"Drehgestell{nr}_Radsatz{j}", rs); (coll or bpy.context.scene.collection).objects.link(r); r.parent = ob; r.location = (q, 0, R); saetze.append(r)
        out.append((ob, saetze))
    return out
