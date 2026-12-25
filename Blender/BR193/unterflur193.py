"""Unterflur der BR 193: Transformator zwischen den Drehgestellen, Batterie- und Gerätekästen, Ölpumpe, Ventiltafel, Sandkästen,
Antennen. Seite -y nach dem Foto 193 300 und der Seitenzeichnung, Seite +y nach dem Foto einer Schwesterlok (rechte Seite)."""
import math
import numpy as np
from shapely.geometry import Polygon, box

import flaechen193          # noqa: F401  setzt die Suchpfade
import masse193 as MA
from bau import add_box, add_lathe, cylinder, extrude_2d, fillet_path, frame_from_axis, mat4, plane_map, rot_x, rot_z, rrect, tube
from kupplung193 import glatt3
from raumhc import ebene_z, platte_y, quader

ZR = MA.Z_RAHMEN_U                                     # Rahmenunterkante


def _mutter(mb, M, x, y, z, s, r=0.011, mat="schraube_dunkel"): cylinder(mb, M[mat], (x, y, z), (x, y + s * 0.010, z), r, 6)


def kasten(mb, M, x, y, z, s, mat="unterflur_dunkel", deckel=True, scharnier=True, r=0.012):
    """Gerätekasten mit abnehmbarem Deckel auf der Außenseite s: x, z = Grenzen, y = innere und äußere Tiefe."""
    m = M[mat]; quader(mb, m, x, tuple(sorted((s * y[0], s * (y[1] - 0.022)))), z, r=r)
    if deckel:
        platte_y(mb, m, rrect(x[0] - 0.006, z[0] - 0.004, x[1] + 0.006, z[1] - 0.012, 0.016, 3), s * (y[1] - 0.020), s * 0.020); [_mutter(mb, M, a, s * y[1], b, s) for a in (x[0] + 0.045, x[1] - 0.045) for b in (z[1] - 0.060,)]
    if scharnier:
        for a in (x[0] + 0.085, x[1] - 0.085): platte_y(mb, m, rrect(a - 0.055, z[0] - 0.020, a + 0.055, z[0] + 0.125, 0.010, 2), s * y[1], s * 0.007); cylinder(mb, M["schraube_dunkel"], (a - 0.062, s * (y[1] + 0.004), z[0] - 0.020), (a + 0.062, s * (y[1] + 0.004), z[0] - 0.020), 0.013, 12)
    for a in (x[0] + 0.05, x[1] - 0.05): quader(mb, m, (a - 0.022, a + 0.022), tuple(sorted((s * (y[0] + 0.05), s * (y[1] - 0.08)))), (z[1] - 0.002, ZR + 0.010), r=0.0)


def trafo(mb, M):
    """Transformatorkessel mit Rippen und schrägen Unterkanten, Ausdehnung über die ganze Breite."""
    T = M["trafo"]; X = 0.980; q = [(-1.250, 0.930), (1.250, 0.930), (1.250, 0.430), (1.120, 0.290), (-1.120, 0.290), (-1.250, 0.430)]; extrude_2d(mb, T, Polygon(q), 2 * X, plane_map((-X, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    for s in (1, -1):
        for x in (-0.86, -0.50, -0.14, 0.22, 0.58, 0.88): platte_y(mb, T, box(x - 0.006, 0.420, x + 0.006, 0.900), s * 1.249, s * 0.034)
        quader(mb, T, (-X - 0.02, X + 0.02), tuple(sorted((s * 1.180, s * 1.300))), (0.905, 0.945), r=0.004); [_mutter(mb, M, x, s * 1.300, 0.925, s) for x in np.linspace(-0.92, 0.92, 13)]
        for x in (-0.80, 0.80): quader(mb, M["dg"], (x - 0.10, x + 0.10), tuple(sorted((s * 1.05, s * 1.30))), (0.945, ZR + 0.06), r=0.006)
        for e in (1, -1):          # Ölleitungen zum Kühlturm
            tube(mb, M["unterflur_dunkel"], fillet_path(np.array([(e * 0.96, s * 0.72, 0.400), (e * 1.165, s * 0.72, 0.400), (e * 1.165, s * 0.72, 1.120)]), 0.100, 6), 0.046, 16); [cylinder(mb, M["unterflur_dunkel"], (e * 1.165, s * 0.72, z), (e * 1.165, s * 0.72, z + 0.028), 0.072, 18) for z in (0.590, 0.622)]; [cylinder(mb, M["schraube_dunkel"], (e * 1.165 + 0.060 * math.cos(a), s * 0.72 + 0.060 * math.sin(a), 0.582), (e * 1.165 + 0.060 * math.cos(a), s * 0.72 + 0.060 * math.sin(a), 0.658), 0.007, 6) for a in np.arange(6) * math.pi / 3]
    for x in (-0.70, 0.0, 0.70): quader(mb, T, (x - 0.03, x + 0.03), (-1.10, 1.10), (0.268, 0.292), r=0.004)
    add_lathe(mb, M["messing"], [(0.0, -0.030), (0.026, -0.028), (0.030, 0.0)], 12, mat4(None, (0.40, 0.30, 0.292)))


def pumpe(mb, M, x0, x1, y, z, r, krumm, s):
    """Ölpumpe: liegender Zylinder mit Flanschen und Krümmer; krumm = Seite des Krümmers in x."""
    m = M["dg"]; cylinder(mb, m, (x0, y, z), (x1, y, z), r, 28)
    for x in (x0, x0 + 0.16, x1 - 0.03): cylinder(mb, m, (x, y, z), (x + 0.030, y, z), r + 0.022, 28); [cylinder(mb, M["schraube"], (x - 0.012, y + (r + 0.010) * math.cos(a), z + (r + 0.010) * math.sin(a)), (x + 0.042, y + (r + 0.010) * math.cos(a), z + (r + 0.010) * math.sin(a)), 0.0075, 6) for a in np.arange(10) * math.pi / 5]
    xa = x0 if krumm < 0 else x1 + 0.03; tube(mb, m, fillet_path(np.array([(xa, y, z), (xa + krumm * 0.150, y, z), (xa + krumm * 0.170, y, z + 0.05), (xa + krumm * 0.170, y, 0.985)]), 0.080, 7), 0.058, 18); add_lathe(mb, m, [(0.058, 0.0), (r * 0.80, 0.055), (r, 0.075)], 26, mat4(frame_from_axis((-krumm * 1.0, 0, 0)), (xa + krumm * 0.075, y, z))); xb = x1 + 0.03 if krumm < 0 else x0; tube(mb, m, fillet_path(np.array([(xb, y, z), (xb - krumm * 0.09, y, z), (xb - krumm * 0.12, y - s * 0.28, z)]), 0.06, 6), 0.050, 16)
    quader(mb, m, (x0 + 0.20, x0 + 0.33), tuple(sorted((y - 0.05, y + 0.06))), (z - r - 0.085, z - r + 0.02), r=0.010); quader(mb, M["weiss"], (x0 + 0.235, x0 + 0.265), tuple(sorted((y + s * 0.0605, y + s * 0.0615))), (z - r - 0.055, z - r - 0.020), r=0.0)
    for x in (x0 + 0.06, x1 - 0.06): quader(mb, m, (x - 0.015, x + 0.015), (y - 0.06, y + 0.06), (z + r * 0.8, ZR + 0.010), r=0.0)


def sandkasten(mb, M, e, s):
    """Sandbehälter am Drehgestellende, unten schräg, mit Dosierer und Schlauch."""
    m = M["unterflur_dunkel"]; x0, x1 = 1.900, 2.230; g = Polygon([(e * x0, ZR + 0.02), (e * x1, ZR + 0.02), (e * x1, 0.810), (e * 2.140, 0.700), (e * 1.990, 0.700), (e * x0, 0.810)]); platte_y(mb, m, g, s * 1.060, s * 0.260); platte_y(mb, m, box(*sorted((e * 2.050, e * 2.080)), 0) if False else rrect(min(e * 2.045, e * 2.085), 0.760, max(e * 2.045, e * 2.085), 0.950, 0.012, 3), s * 1.320, s * 0.010); cylinder(mb, M["schraube"], (e * 2.065, s * 1.190, 0.630), (e * 2.065, s * 1.190, 0.705), 0.036, 14); quader(mb, M["schraube"], (e * 2.065 - 0.05, e * 2.065 + 0.05), (s * 1.190 - 0.03, s * 1.190 + 0.03), (0.610, 0.640), r=0.006); tube(mb, M["schlauch"], glatt3([(e * 2.065, s * 1.190, 0.630), (e * 2.090, s * 1.180, 0.500), (e * 2.200, s * 1.100, 0.360), (e * 2.330, s * 1.000, 0.300)], 5), 0.021, 9)


def schild_loescher(mb, M, x, y, z, s, b=0.130, h=0.110):
    """Rotes Feuerlöscherschild."""
    quader(mb, M["schild_rot"], (x - b / 2, x + b / 2), tuple(sorted((s * y, s * (y + 0.002)))), (z - h / 2, z + h / 2), r=0.0); quader(mb, M["weiss"], (x - 0.012, x + 0.012), tuple(sorted((s * (y + 0.002), s * (y + 0.0025)))), (z - 0.036, z + 0.020), r=0.0); quader(mb, M["weiss"], (x - 0.006, x + 0.030), tuple(sorted((s * (y + 0.002), s * (y + 0.0025)))), (z + 0.026, z + 0.034), r=0.0)


def warndreieck(mb, M, x, y, z, s, h=0.055):
    platte_y(mb, M["gelb"], Polygon([(x - h * 0.58, z - h / 2), (x + h * 0.58, z - h / 2), (x, z + h / 2)]), s * y, s * 0.0012); platte_y(mb, M["schraube_dunkel"], Polygon([(x + 0.002, z + 0.012), (x + 0.009, z - 0.002), (x + 0.003, z - 0.002), (x + 0.006, z - 0.018), (x - 0.008, z - 0.001), (x - 0.002, z - 0.001)]), s * (y + 0.0012), s * 0.0004)


def seite_links(mb, M):
    """Seite -y."""
    s = -1; D = M["unterflur_dunkel"]; kasten(mb, M, (-1.730, -1.130), (0.800, 1.360), (0.530, 0.975), s, "blech_grau"); quader(mb, M["weiss"], (-1.455, -1.380), (-1.3630, -1.3605), (0.735, 0.805), r=0.0); quader(mb, M["schraube_dunkel"], (-1.430, -1.405), (-1.3640, -1.3630), (0.757, 0.783), r=0.0); kasten(mb, M, (-1.120, -0.910), (0.950, 1.330), (0.730, 0.965), s, scharnier=False); schild_loescher(mb, M, -1.060, 1.332, 0.805, s); kasten(mb, M, (-2.380, -1.760), (0.780, 1.180), (0.570, 0.985), s, scharnier=False, deckel=False)
    g = Polygon([(-0.940, 0.955), (-0.130, 0.955), (-0.270, 0.630), (-0.530, 0.630), (-0.860, 0.790)]); platte_y(mb, D, g, s * 0.980, s * 0.380); platte_y(mb, D, g.buffer(-0.030, join_style=2), s * 1.360, s * 0.006)
    for a, b, z in ((-0.840, -0.620, 0.690), (-0.490, -0.280, 0.640)): platte_y(mb, M["tasche"], box(a, 0.390, b, z), s * 1.288, s * 0.010); quader(mb, D, (a - 0.012, b + 0.012), tuple(sorted((s * 1.250, s * 1.302))), (0.372, 0.390), r=0.0); [quader(mb, M["schraube_dunkel"], (a + 0.02 + i * 0.045, a + 0.045 + i * 0.045), tuple(sorted((s * 1.2980, s * 1.2986))), (q, q + 0.006), r=0.0) for q in np.linspace(0.44, z - 0.06, 5) for i in range(4 if a < -0.6 else 3)]
    pumpe(mb, M, 0.130, 0.580, s * 1.215, 0.755, 0.130, -1, s)
    # Ventiltafel mit Schauzeichen, weißem Kasten und Wasserabscheider
    quader(mb, M["blech_grau"], (0.780, 1.060), (-1.330, -1.100), (0.700, 0.990), r=0.008); quader(mb, M["ventil_braun"], (0.870, 1.000), (-1.362, -1.330), (0.760, 0.995), r=0.006); quader(mb, M["blech_grau"], (1.070, 1.390), (-1.340, -1.060), (0.560, 0.985), r=0.014); quader(mb, M["blech_grau"], (1.100, 1.360), (-1.352, -1.338), (0.760, 0.880), r=0.004)
    for x in (0.760, 1.165): quader(mb, M["blech_grau"], (x - 0.045, x + 0.045), (-1.368, -1.330), (0.860, 0.965), r=0.004); quader(mb, M["schau_rot"], (x - 0.030, x + 0.030), (-1.3705, -1.3680), (0.885, 0.940), r=0.0)
    quader(mb, M["schau_gruen"], (0.915, 0.955), (-1.3645, -1.3620), (0.880, 0.930), r=0.0); quader(mb, M["dach_hell"], (0.860, 1.040), (-1.405, -1.320), (0.610, 0.755), r=0.008); [cylinder(mb, M["schraube_dunkel"], (0.950, -1.405, z), (0.950, -1.409, z), 0.020, 14) for z in (0.650, 0.715)]
    cylinder(mb, M["glas_blau"], (1.110, -1.260, 0.440), (1.110, -1.260, 0.545), 0.052, 18); cylinder(mb, M["schraube"], (1.110, -1.260, 0.540), (1.110, -1.260, 0.585), 0.060, 18)
    for a in ([(0.860, -1.340, 0.620), (0.800, -1.350, 0.480), (0.980, -1.330, 0.420), (1.080, -1.270, 0.445)], [(1.330, -1.300, 0.570), (1.350, -1.300, 0.470), (1.560, -1.200, 0.480), (1.700, -1.100, 0.640), (1.720, -1.060, 0.980)], [(0.700, -1.240, 0.980), (0.690, -1.270, 0.880), (0.760, -1.300, 0.800), (0.790, -1.310, 0.760)]): tube(mb, M["schlauch"], glatt3(a, 5), 0.014, 8)


def seite_rechts(mb, M):
    """Seite +y: zwei Schaltkästen mit Warnzeichen, Ventile, Verdichterkühler."""
    s = 1; D = M["unterflur_dunkel"]
    for a, b in ((0.850, 1.560), (-2.050, -1.330)):
        kasten(mb, M, (a, b), (0.900, 1.365), (0.500, 0.970), s, "blech_grau", scharnier=False); [_mutter(mb, M, x, s * 1.366, 0.545, s) for x in (a + 0.045, b - 0.045)]; [warndreieck(mb, M, x, 1.3655, 0.735, s) for x in (a + 0.12, b - 0.12)]; quader(mb, M["weiss"], ((a + b) / 2 - 0.018, (a + b) / 2 + 0.018), (1.3655, 1.3665), (0.705, 0.765), r=0.0)
    quader(mb, M["blech_grau"], (0.480, 0.740), (1.120, 1.345), (0.720, 0.990), r=0.010); quader(mb, M["blech_grau"], (0.200, 0.440), (1.080, 1.330), (0.650, 0.990), r=0.012); quader(mb, M["dach_hell"], (0.530, 0.700), (1.260, 1.395), (0.560, 0.705), r=0.008); [cylinder(mb, M["schraube_dunkel"], (0.615, 1.395, z), (0.615, 1.399, z), 0.019, 14) for z in (0.600, 0.665)]; warndreieck(mb, M, 0.320, 1.3305, 0.820, s, 0.045)
    # Verdichter mit gerippten Zylindern
    pumpe(mb, M, -0.980, -0.560, 1.190, 0.745, 0.110, 1, s); [cylinder(mb, D, (x, 1.190, 0.745), (x + 0.010, 1.190, 0.745), 0.178, 28) for x in np.arange(-0.90, -0.62, 0.032)]; add_box(mb, M["schraube_dunkel"], (0.110, 0.080, 0.090), (-1.560, 1.400, 0.860), r=0.012); tube(mb, M["schlauch"], glatt3([(-1.560, 1.420, 0.820), (-1.500, 1.440, 0.760), (-1.420, 1.420, 0.840), (-1.380, 1.380, 0.985)], 5), 0.013, 8)
    kasten(mb, M, (-3.000 + 0.62, -2.100), (0.780, 1.180), (0.560, 0.985), s, scharnier=False, deckel=False); quader(mb, D, (1.620, 1.860), (0.880, 1.240), (0.620, 0.985), r=0.010)
    for a in ([(0.310, 1.250, 0.660), (0.300, 1.270, 0.520), (0.100, 1.280, 0.470), (-0.300, 1.270, 0.560), (-0.420, 1.240, 0.980)], [(0.640, 1.320, 0.570), (0.660, 1.330, 0.470), (0.820, 1.330, 0.460)]): tube(mb, M["schlauch"], glatt3(a, 5), 0.013, 8)


def baue_unterflur(mb, M):
    trafo(mb, M); seite_links(mb, M); seite_rechts(mb, M); D = M["unterflur_dunkel"]
    for e in (1, -1):
        for s in (1, -1): sandkasten(mb, M, e, s)
    # Antennenträger (PZB, ETCS) und Magnetsender hinter dem Transformator
    for e, s in ((1, -1), (-1, 1)):
        quader(mb, D, tuple(sorted((e * 1.240, e * 2.040))), tuple(sorted((s * 0.300, s * 0.360))), (0.400, 0.470), r=0.006); quader(mb, D, tuple(sorted((e * 1.240, e * 1.880))), tuple(sorted((s * -0.360, s * -0.300))), (0.400, 0.470), r=0.006); quader(mb, M["antenne_dunkel"], tuple(sorted((e * 1.230, e * 1.880))), (-0.300, 0.300), (0.205, 0.300), r=0.020); [quader(mb, D, tuple(sorted((e * x, e * (x + 0.05)))), (-0.340, 0.340), (0.295, 0.410), r=0.004) for x in (1.300, 1.760)]; [quader(mb, D, tuple(sorted((e * x, e * (x + 0.06)))), tuple(sorted((v * 0.300, v * 0.360))), (0.460, ZR + 0.10), r=0.004) for x in (1.260, 1.800) for v in (1, -1)]
    # Längsträger, Leitungen und Boden
    for s in (1, -1):
        quader(mb, D, (-2.700, 2.700), tuple(sorted((s * 0.480, s * 0.560))), (0.935, 1.150), r=0.0); [tube(mb, M["hahn"] if i == 1 else M["schlauch"], np.array([(-7.300, s * y, z), (-2.600, s * y, z), (2.600, s * y, z), (7.300, s * y, z)]), r, 8) for i, (y, z, r) in enumerate(((0.980, 1.115, 0.019), (1.060, 1.120, 0.013), (0.880, 1.118, 0.022)))]
    for x in np.linspace(-7.0, 7.0, 15): quader(mb, D, (x - 0.035, x + 0.035), (-1.330, 1.330), (1.125, 1.151), r=0.0)


def probe(mbs, M, A, root, doppelt, einfach): baue_unterflur(mbs["unterflur"], M); einfach("Unterflur_")
