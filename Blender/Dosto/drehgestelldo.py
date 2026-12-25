"""Drehgestell Görlitz VIII der Doppelstockwagen: Achsstand 2,50 m, Räder 920 mm, Radsatzlenker mit Schraubenfedern, Luftfedern,
Schlingerdämpfer, Scheiben- und Magnetschienenbremse. Lage der Teile aus den Fotos gemessen, Verdecktes ergänzt.
Lokale Koordinaten: Ursprung am Drehzapfen auf Schienenoberkante, +x zeigt zum eigenen Wagenende."""
import math
import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

import flaechendo          # noqa: F401  setzt die Suchpfade
import bau
import massedo as MA
from bau import MeshBuilder, add_box, add_lathe, cylinder, mat4, rot_x, rot_y, tube
from basis_gw import doppelt, laengs, quader, quer, rohr
from drehgestell612 import bolzen, feder, platte, scheibe
from kupplung193 import glatt3

A, R, SI = MA.ACHSSTAND / 2, MA.R_RAD, .680
OBEN = [(0.0, .702), (.255, .702), (.330, .722), (.450, .782), (.560, .806), (1.300, .806), (1.560, .792), (1.700, .752), (1.750, .700)]
UNTEN = [(1.750, .640), (1.660, .618), (1.540, .640), (1.300, .668), (.780, .668), (.600, .632), (.440, .560), (.330, .538), (0.0, .538)]


def radsatz(M):
    """Radsatz um die Achsmitte mit zwei Wellenbremsscheiben."""
    mb = MeshBuilder(); r, l = M["rad"], M["lauf"]
    for s in (-1, 1):
        T = mat4(rot_x(-s * math.pi / 2), (0, s * SI, 0)); add_lathe(mb, r, [(.092, -.022), (.120, -.022), (.130, .002), (.165, .018), (.335, .040), (.388, .018), (.404, 0.0), (.470, 0.0)], 40, T, frei=True); add_lathe(mb, l, [(.470, 0.0), (.4855, .008), (.488, .016), (.485, .024), (.471, .031), (.4635, .040), (.461, .065), (.4595, .095), (.456, .128), (.451, .135)][::-1], 48, T); add_lathe(mb, r, [(.451, .135), (.417, .135), (.411, .129), (.390, .106), (.335, .084), (.170, .084), (.132, .116), (.114, .146), (.092, .146)], 40, T, frei=True); cylinder(mb, M["dg_dunkel"], (0, s * (SI + .140), 0), (0, s * .985, 0), .078, 18)
    for y in (-.300, .300):
        T = mat4(rot_x(-math.pi / 2), (0, y, 0)); add_lathe(mb, M["bremsscheibe"], [(.180, -.055), (.305, -.055), (.305, -.028), (.180, -.028)], 40, T, smooth=False); add_lathe(mb, M["bremsscheibe"], [(.180, .028), (.305, .028), (.305, .055), (.180, .055)], 40, T, smooth=False); add_lathe(mb, r, [(.092, -.060), (.170, -.050), (.184, -.030), (.184, .030), (.170, .050), (.092, .060)], 28, T)
        for j in range(12): a = j * math.pi / 6; add_box(mb, M["dg_dunkel"], (.110, .056, .010), (.245 * math.cos(a), y, .245 * math.sin(a)), rot=rot_y(-a))
    cylinder(mb, M["dg_dunkel"], (0, -.70, 0), (0, .70, 0), .086, 20, caps=False); return mb


def _lager(mb, M, e, s):
    """Achslager mit Lenker, Primärfeder am äußeren Ende, Senkrechtdämpfer und Erdungskabel."""
    G, D, B = M["dg_do"], M["dg_dunkel"], M["bauteil"]; x = e * A; X = lambda a: x + e * a
    # Lenker: Lagergehäuse, Arm nach innen zum Gelenk, Federteller nach außen
    g = unary_union([Point(x, R).buffer(.150, quad_segs=10), Polygon([(X(-.100), R + .118), (X(-.400), R + .150), (X(-.600), R + .110), (X(-.640), R + .035), (X(-.590), R - .030), (X(-.400), R - .035), (X(-.110), R - .110)]), Polygon([(X(.080), R + .070), (X(.150), R + .010), (X(.200), R - .036), (X(.440), R - .036), (X(.440), R - .078), (X(.180), R - .110), (X(.040), R - .140)])]).buffer(-.012, quad_segs=3).buffer(.012, quad_segs=3)
    platte(mb, G, g, s * .945, s * 1.115, r=.012, fase=.010); quer(mb, G, Polygon([(X(-.150), R + .070), (X(-.400), R + .096), (X(-.520), R + .078), (X(-.400), R + .020), (X(-.170), R - .040)]), s * 1.113, s * 1.128)
    scheibe(mb, B, x, R, s * 1.113, s, [(0.0, .070), (.070, .070), (.092, .064), (.104, .048), (.108, .012), (.132, .010), (.136, 0.0)], 30)
    for j in range(4): a = math.pi / 4 + j * math.pi / 2; bolzen(mb, M["schraube"], x + .120 * math.cos(a), R + .120 * math.sin(a), s * 1.122, s, .013, .012)
    bolzen(mb, M["schraube"], x, R, s * 1.182, s, .016, .010); scheibe(mb, D, X(-.590), R + .045, s * 1.110, s, [(0.0, .040), (.040, .040), (.052, .032), (.064, .030), (.070, 0.0)], 20); quer(mb, G, Polygon([(X(-.700), .560), (X(-.520), .560), (X(-.530), R + .010), (X(-.590), R - .040), (X(-.660), R + .000)]), s * .955, s * .985)
    # Schraubenfeder zwischen Lenker und Rahmenende
    xf, y = X(.310), s * 1.030; feder(mb, M["feder"], xf, y, R - .034, .640, .105, .0215, 3.4); cylinder(mb, D, (xf, y, R - .040), (xf, y, R - .022), .128, 22); cylinder(mb, D, (xf, y, .632), (xf, y, .668), .128, 22); cylinder(mb, D, (xf, y, R - .03), (xf, y, .64), .060, 12)
    # Senkrechtdämpfer mit weißem Schild
    xd, yd = X(.250), s * 1.205; cylinder(mb, B, (xd, yd, .545), (xd, yd, .735), .040, 16); cylinder(mb, D, (xd, yd, .400), (xd, yd, .560), .034, 16); quader(mb, M["weiss"], (xd - .013, xd + .013), (yd + s * .0385, yd + s * .0405), (.590, .680)); quader(mb, D, (xd - .055, xd + .055), (s * 1.100, s * 1.225), (.735, .762), r=.006); quader(mb, D, (xd - .050, xd + .050), (s * 1.085, s * 1.230), (.366, .396), r=.006); quader(mb, G, (xd - .045, xd + .045), (s * 1.060, s * 1.120), (.700, .775), r=.006)
    # Kabel des Gleitschutzes und Erdung
    tube(mb, M["kabel"], glatt3([(X(-.02), s * 1.150, R + .120), (X(-.10), s * 1.190, R + .150), (X(-.30), s * 1.190, R + .130), (X(-.36), s * 1.170, R + .260), (X(-.34), s * 1.130, .690)], 5), .0075, 6); tube(mb, M["kabel_hell"], glatt3([(X(-.36), s * 1.140, .650), (X(-.42), s * 1.190, .480), (X(-.36), s * 1.215, .370), (X(-.20), s * 1.200, .350), (X(-.06), s * 1.170, R - .070)], 5), .0095, 7)


def _seite(mb, M, s):
    """Langträger, Luftfeder, Schlingerdämpfer mit Halter am Kasten, Wankstütze, Magnetschienenbremse."""
    G, D, B = M["dg_do"], M["dg_dunkel"], M["bauteil"]; g = Polygon(doppelt(OBEN) + doppelt(UNTEN[::-1])[::-1]).buffer(0).buffer(-.02, quad_segs=3).buffer(.02, quad_segs=3); platte(mb, G, g, s * .965, s * 1.105, fase=.004); quer(mb, G, g.difference(g.buffer(-.012, join_style=2)), s * 1.103, s * 1.113)
    for x in (-1.02, 1.02): quader(mb, M["weiss"], (x - .055, x + .055), (s * 1.106, s * 1.108), (.722, .758))
    # Luftfeder: Zusatzbehälter im Rahmen, Balg, Deckplatte am Kasten
    T = mat4(None, (.040, s * 1.000, 0)); add_lathe(mb, D, [(0.0, .560), (.250, .560), (.250, .690), (.225, .712), (0.0, .712)][::-1], 26, T); add_lathe(mb, M["luftfeder"], [(.215, .712), (.300, .722), (.345, .752), (.362, .800), (.350, .850), (.310, .885), (.262, .900), (.262, .922)][::-1], 34, T); add_lathe(mb, M["luftfeder"], [(.352, .772), (.367, .782), (.367, .818), (.352, .828)][::-1], 34, T); add_lathe(mb, D, [(0.0, .918), (.300, .918), (.300, .940), (.200, .952), (.200, 1.012)][::-1], 28, T)
    cylinder(mb, B, (.470, s * 1.165, .640), (.470, s * 1.165, .960), .011, 8); add_box(mb, M["hahn_rot"], (.018, .016, .120), (.470, s * 1.170, .800), r=.003); [add_box(mb, D, (.040, .036, .044), (.470, s * 1.165, z), r=.008) for z in (.640, .965)]
    # Halter am Kasten und Schlingerdämpfer (Neigung nach den Fotos)
    h = Polygon([(-.760, 1.010), (-.270, 1.010), (-.290, .905), (-.360, .870), (-.420, .640), (-.440, .400), (-.500, .372), (-.600, .372), (-.655, .420), (-.665, .640), (-.735, .870)]).buffer(-.012).buffer(.012); platte(mb, G, h, s * 1.205, s * 1.235, fase=.003); quader(mb, G, (-.760, -.270), (s * 1.040, s * 1.245), (.985, 1.010)); [quer(mb, G, Polygon([(x - .006, .990), (x + .006, .990), (x + .006, .55), (x - .006, .55)]), s * 1.150, s * 1.206) for x in (-.640, -.440)]
    y = s * 1.275; p, q = np.array([-.535, y, .452]), np.array([.500, y, .356]); d = (q - p) / np.linalg.norm(q - p); m = lambda t: p + d * t; cylinder(mb, B, m(.085), m(.520), .0465, 22); cylinder(mb, D, m(.515), m(.530), .049, 22); cylinder(mb, B, m(.530), m(.860), .0375, 20); cylinder(mb, M["schraube"], m(.860), m(.990), .019, 12); cylinder(mb, D, m(.055), m(.090), .040, 16); quader(mb, M["weiss"], (.000, .060), (y + s * .0450, y + s * .0465), (.392, .412))
    for v in (p, q): cylinder(mb, D, v - [0, s * .055, 0], v + [0, s * .040, 0], .044, 18); bolzen(mb, M["schraube"], v[0], v[2], v[1] + s * .040, s, .018, .014)
    k = Polygon([(.390, .600), (.640, .640), (.660, .420), (.600, .285), (.480, .272), (.430, .330)]).buffer(-.014).buffer(.014); platte(mb, G, k, s * 1.085, s * 1.215, fase=.006)
    # Wankstütze unter dem Rahmen
    cylinder(mb, D, (-.230, s * 1.150, .300), (-.230, s * .20, .300), .030, 14); cylinder(mb, B, (-.230, s * 1.150, .300), (-.230, s * 1.150, .980), .014, 10); add_box(mb, D, (.060, .060, .070), (-.230, s * 1.150, .300), r=.012)
    # Magnetschienenbremse, hochgezogen
    platte(mb, M["trog_dunkel"], [(-.650, .240), (.650, .240), (.690, .170), (.650, .118), (-.650, .118), (-.690, .170)], s * .705, s * .800, fase=.004); [add_box(mb, D, (.092, .074, .040), (x, s * .7525, .100), r=.003) for x in np.linspace(-.58, .58, 11)]; [(cylinder(mb, B, (x, s * .7525, .235), (x, s * .7525, .470), .038, 14), add_box(mb, G, (.120, .330, .045), (x, s * .860, .490), r=.010)) for x in (-.440, .440)]


def rahmen(M):
    """Alles Feste eines Drehgestells."""
    mb = MeshBuilder(); G, D, B = M["dg_do"], M["dg_dunkel"], M["bauteil"]
    for s in (1, -1): _seite(mb, M, s); [_lager(mb, M, e, s) for e in (1, -1)]
    for x in (-.300, .300): cylinder(mb, G, (x, -1.00, .600), (x, 1.00, .600), .085, 20)
    add_box(mb, G, (.700, 1.300, .120), (0, 0, .600), r=.030); cylinder(mb, D, (0, 0, .420), (0, 0, 1.010), .130, 22); add_box(mb, D, (.360, .560, .150), (0, 0, .500), r=.030); cylinder(mb, B, (0.0, -.200, .420), (.760, -.200, .420), .042, 12); cylinder(mb, B, (0.0, .200, .420), (-.760, .200, .420), .042, 12); cylinder(mb, B, (.10, -.560, .800), (.10, .200, .820), .040, 14)
    for e in (1, -1):          # Kopfträger mit Bremszangen
        cylinder(mb, G, (e * 1.700, -1.00, .690), (e * 1.700, 1.00, .690), .058, 16)
        for y in (-.300, .300): add_box(mb, D, (.240, .150, .170), (e * (A - .560), y, .560), r=.030); [add_box(mb, B, (.330, .032, .060), (e * (A - .330), y + v * .082, .500), r=.010, rot=bau.rot_z(-e * v * .04)) for v in (-1, 1)]; [add_box(mb, M["feder"], (.125, .026, .200), (e * (A - .215), y + v * .070, .490), r=.010) for v in (-1, 1)]; add_box(mb, G, (.160, .100, .090), (e * (A - .720), y, .600), r=.012)
    return mb


# ======================================================================= Geräte unter den Wagenenden
def _griff(mb, M, x, s, b=.150): rohr(mb, M["bauteil"], [(x - b / 2, s * 1.285, .985), (x - b / 2, s * 1.285, .800), (x + b / 2, s * 1.285, .800), (x + b / 2, s * 1.285, .985)], .0145, .040, 8, 4)


def unterflur(mb, M, w):
    """Schränke, Dosen und Behälter zwischen Drehgestell und Wagenende."""
    G, D, B = M["unterflur"], M["trog_dunkel"], M["bauteil"]
    for s in (1, -1):
        for e in (1, -1):
            c = w.ecke(s, e); q = lambda a, b: tuple(sorted((e * a, e * b))); yy = lambda a, b: tuple(sorted((s * a, s * b)))
            if c == "S": continue
            quader(mb, G, q(11.560, 11.690), yy(1.150, 1.270), (.780, .985), r=.008); add_lathe(mb, B, [(0.0, .020), (.030, .018), (.034, 0.0)], 14, mat4(rot_x(-s * math.pi / 2), (e * 11.625, s * 1.270, .880)))
            if c == "C":          # Batterie- und Ladegeräteschränke
                g = Polygon([(.300, .240), (.900, .240), (.990, .330), (.990, .740), (.300, .740)]); g = g if s > 0 else bau.shapely.affinity.scale(g, -1, 1, origin=(0, 0)); laengs(mb, G, g, e * 11.770, e * 12.985)
                for x in (12.170, 12.580): quader(mb, D, q(x - .004, x + .004), yy(.986, .992), (.335, .735))
                for x in (11.90, 12.35, 12.86): quader(mb, D, q(x - .030, x + .030), yy(.700, .960), (.735, 1.000))
                quader(mb, M["bauteil_dunkel"], q(12.020, 12.310), yy(.985, 1.215), (.455, .770), r=.010); quader(mb, D, q(12.018, 12.312), yy(1.10, 1.106), (.453, .772)); scheibe(mb, B, e * 11.780, .690, s * 1.060, s, [(0.0, .110), (.074, .110), (.088, .102), (.092, .080), (.092, 0.0)], 24); quader(mb, M["bauteil_dunkel"], q(12.560, 12.830), yy(1.050, 1.255), (.700, .905), r=.012)
                for dx, dz, f in ((-.050, .855, "weiss"), (.045, .860, "weiss"), (-.060, .765, "hahn_rot"), (.050, .765, "hahn_rot"), (.000, .750, "weiss")): scheibe(mb, M[f], e * (12.690 + dx), dz, s * 1.254, s, [(0.0, .012), (.016, .011), (.021, 0.0)], 12)
                _griff(mb, M, e * 12.440, s)
            else:          # Druckluftbehälter, Bremssteuerung, Abwassertank
                quader(mb, G, q(11.900, 12.420), yy(.950, 1.245), (.770, .985), r=.010); scheibe(mb, B, e * 11.990, .870, s * 1.244, s, [(0.0, .016), (.018, .015), (.022, 0.0)], 14); quader(mb, M["weiss"], q(12.250, 12.390), yy(1.2445, 1.2465), (.812, .858)); _griff(mb, M, e * 12.580, s, .170); b = [(0.0, .620), (.090, .608), (.140, .570), (.150, .520), (.150, .100), (.140, .050), (.090, .012), (0.0, 0.0)]; add_lathe(mb, G, b, 24, mat4(rot_x(-s * math.pi / 2), (e * 12.640, s * .300, .640)))
                for y in (.45, .78): add_lathe(mb, D, [(.154, .025), (.154, -.025)], 24, mat4(rot_x(-s * math.pi / 2), (e * 12.640, s * y, .640))); quader(mb, D, q(12.610, 12.670), yy(y - .025, y + .025), (.780, 1.000))
                quader(mb, M["bauteil_dunkel"], q(12.790, 12.930), yy(1.120, 1.236), (.755, .900), r=.008)
                if c == "G": g = Polygon([(.260, .300), (.820, .300), (.930, .400), (.930, .900), (.260, .900)]); g = g if s > 0 else bau.shapely.affinity.scale(g, -1, 1, origin=(0, 0)); laengs(mb, G, g, e * 11.860, e * 12.440); quader(mb, D, q(12.10, 12.18), yy(.40, .86), (.895, 1.0))
                else: quader(mb, G, q(11.900, 12.430), yy(.420, .940), (.520, .900), r=.02)


# ======================================================================= Einbau
def baue(M, bau_teil, name, W, w):
    """Zwei Drehgestelle mit je zwei Radsätzen an den Wagen W hängen; bau_teil(name, Netzname, Bauer, Eltern, Ort, Drehung) teilt die Netze."""
    out = []
    for i, e in enumerate((1, -1)):
        o = bau_teil(f"{name}_Drehgestell{i + 1}", "GVIII_Rahmen", lambda mb: rahmen(M), W, (e * MA.DREHZAPFEN / 2, 0, 0), 0.0 if e > 0 else math.pi); o["art"] = "Görlitz VIII"; o["achsstand"] = MA.ACHSSTAND
        rs = [bau_teil(f"{name}_Drehgestell{i + 1}_Radsatz{j + 1}", "GVIII_Radsatz", lambda mb: radsatz(M), o, (x, 0, R), 0.0) for j, x in enumerate((A, -A))]
        for r in rs: r["radius"] = R
        out.append((o, rs))
    return out
