"""Bedienflächen neben dem Fahrer. Links unter dem Fenster: Feststellbremse, Heizen/Lüften/Kühlen, Zusatzschalter, Spiegelverstellung, Dachluken, Zusatzheizung.
Rechts: schräge Gerätekonsole mit Fahrtschreiber und Funk, schwarzer Zahltisch auf der Kabinentür, Fahrscheindrucker, Bordrechner.

links() und rechts() = feste Netze; teile() = bewegliche Teile wie in pult.py."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point, box as sbox
import haut
from haut import A
from netz import Netz, rrecht, kreis, rundeck, rund, rundweg, kurve, einheit, verschiebe, drehe, rahmen, kissen
from pult import wippe, bildplatte, _mulde
import tafeln as TA
import symbole as SY

G = (2048, 1024); BF = .620


def leiste(n, mat, q, y0, y1, mx=None, r=.006):
    """Körper mit Querschnitt q (x, z) von y0 bis y1, Stirnkanten gerundet. q gegen den Uhrzeigersinn von hinten gesehen (x rechts, z hoch)."""
    f = Polygon(q).buffer(0); m = rahmen((0, y1, 0), (-1, 0, 0), (0, 0, 1)); g = affinity.scale(f, -1, 1, origin=(0, 0)); h = (y1 - y0) / 2; n.prisma(mat, g, -h, 0, r, (m if mx is None else mx @ m), stufen=3, unten=False); n.prisma(mat, f, -h, 0, r, rahmen((0, y0, 0), (1, 0, 0), (0, 0, 1)) if mx is None else mx @ rahmen((0, y0, 0), (1, 0, 0), (0, 0, 1)), stufen=3, unten=False); return n


# ---------------------------------------------------------------- links
L0, L1 = 4.335, 5.165; LS = 20.; LO = (-.988, 4.75, 1.020)                      # Länge in y, Neigung, Bezugspunkt an der Fahrerkante
def km(x=0., y=0., z=0., w=0., k=0.):
    """Lage auf der linken Bedienfläche: x nach vorn, y zum Fenster hinauf, z aus der Fläche; vom Fahrer aus lesbar."""
    c, s = math.cos(math.radians(LS)), math.sin(math.radians(LS)); m = rahmen(LO, (0, 1, 0), (-c, 0, s)) @ verschiebe(x, y, z); m = m @ drehe('z', w) if w else m; return m @ drehe('x', k) if k else m


KL = dict(klima=(-.012, .058, .250, .158), spiegel=(-.094, .064, -.042, .1446), heizung=(-.392, .062, -.272, .1207))
ZEILE = ['podest', 'spiegelheizung', 'dachluefter', 'mikrofon', 'frontscheibe', 'rueckwaerts', 'hupe', 'batterie']
BREMSE = (.330, .088)


def links():
    n = Netz(); q = rund([(-1.200, .840), (-1.02, .840), (-.976, .885), (-.973, 1.004), (-.988, 1.0195), (-1.150, 1.0785), (-1.200, 1.0785)], [0, .05, .03, .010, .010, .008, 0], 5); leiste(n, 'haube', q, L0, L1, r=.010); n.quader_mm('haube', (-1.200, 4.10, BF), (-1.055, 5.50, .855), .02)
    # Bedienfläche: aufgesetzte dunkle Platte mit Fasen
    n.prisma('pultflaeche', rrecht(-.408, .006, .404, .168, .012), -.002, .0030, .002, km()); m = km(0, 0, .0030); F = TA.TF; D = TA.FL
    # Heizen, Lüften, Kühlen
    k = KL['klima']; n.prisma('griffschwarz', rrecht(*k, .010).buffer(.0022), -.001, .0030, .0015, m); bildplatte(n, 'Licht_Tafeln', k, F['klima'], G, .0034, m, .009)
    # Schalterreihe an der Fahrerkante
    x0 = .119 - 3.5 * .0268; g = rrecht(x0 - .0148, .0095, x0 + 7 * .0268 + .0148, .0525, .004); n.prisma('griffschwarz', g.buffer(.003), -.001, .0018, .001, m); n.platte('dunkel', g, .0020, m)
    # Spiegelverstellung
    k = KL['spiegel']; n.prisma('griffschwarz', rrecht(*k, .006).buffer(.0015), -.001, .0026, .0012, m); bildplatte(n, 'Licht_Tafeln', k, F['spiegel'], G, .0028, m, .005)
    # Dachluken und Schalter mit roter Klappe
    for x in (-.127, -.160): g = rrecht(x - .0150, .076, x + .0150, .128, .004); n.prisma('griffschwarz', g, -.001, .0018, .001, m); n.platte('dunkel', g.buffer(-.002), .0020, m)
    for x in (-.206, -.238): g = rrecht(x - .0150, .076, x + .0150, .128, .004); n.prisma('griffschwarz', g, -.001, .0018, .001, m); n.platte('dunkel', g.buffer(-.002), .0020, m)
    # Zusatzheizung mit Uhr
    k = KL['heizung']; n.prisma('griffschwarz', rrecht(*k, .007).buffer(.002), -.001, .0042, .0018, m); bildplatte(n, 'Licht_Tafeln', k, F['heizung'], G, .0045, m, .006); b = (k[2] - k[0]) / 560; a = (k[0] + 40 * b, k[3] - 134 * b, k[0] + 330 * b, k[3] - 40 * b); bildplatte(n, 'Licht_Anzeige', a, D['heizung'], (1024, 1024), .0047, m)
    # Steckdose, Ablageschale, Schildchen
    n.dreh('griffschwarz', [(.0150, 0), (.0150, .0030), (.0135, .0042), (.0110, .0042), (.0108, .0005)], n=24, mx=m @ verschiebe(-.112, .031, 0)); n.platte('dunkel', kreis(0, 0, .0108, 20), .0008, m @ verschiebe(-.112, .031, 0)); n.dreh('chrom', [(.0030, .0008), (.0030, .0030), (0, .0032)], n=12, mx=m @ verschiebe(-.112, .031, 0))
    n.prisma('griffschwarz', rrecht(-.392, .014, -.150, .050, .010).difference(rrecht(-.388, .018, -.154, .046, .007)), -.001, .0036, .0015, m); n.platte('gummi', rrecht(-.388, .018, -.154, .046, .007), .0008, m)
    # Feststellbremse: schwarze Kuppel mit Schlitz
    mb = m @ verschiebe(*BREMSE, 0); n.dreh('griffschwarz', [(.0460, 0), (.0460, .0040), (.0440, .0060), (.0405, .0070), (.0385, .0150), (.0330, .0245), (.0235, .0315), (.0120, .0350), (0, .0360)], n=40, mx=mb); w = np.radians(np.linspace(38, 142, 18)); s = np.array([[(.0372 * math.cos(v) * 1.02, x, .0368 * math.sin(v) * 1.0 + .0002) for x in (-.0048, .0048)] for v in w]); n.anhang(Netz().flaeche('dunkel', s, nach=(0, 0, 1)), mb); n.platte('schriftweiss', affinity.scale(SY.form('parken'), .017, .017, origin=(0, 0)), .0008, m @ verschiebe(BREMSE[0] - .062, BREMSE[1] - .040, 0)); return n


# ---------------------------------------------------------------- rechts: Gerätekonsole
RO, RU = (-.366, .972), (-.472, .712); R0, R1 = 4.815, 5.440
def gm(y, h, z=0.):
    """Lage auf der schrägen Gerätefläche: h = Höhe auf der Schräge, y = Fahrzeugmaß; x zeigt nach hinten (vom Fahrer aus nach rechts)."""
    e = einheit(A([RO[0] - RU[0], 0, RO[1] - RU[1]])); return rahmen(A([RU[0], y, RU[1]]) + e * h, (0, -1, 0), e) @ verschiebe(0, 0, z)


def geraete():
    n = Netz(); q = [(-.290, BF), (-.452, BF), (-.476, BF + .05), (RU[0], RU[1]), (RO[0], RO[1]), (-.352, .980), (-.290, .980)]; q = rund(q[::-1], [0, .004, .012, .020, .03, .03, 0], 5); leiste(n, 'haube', q, R0, R1, r=.008); F = TA.TF; D = TA.FL; W, H = .094, .0276
    def din(y, h, feld): m = gm(y, h); n.prisma('griffschwarz', rrecht(-W - .003, -H - .003, W + .003, H + .003, .004), -.001, .0022, .0014, m); bildplatte(n, 'Licht_Tafeln', (-W, -H, W, H), feld, G, .0026, m, .002); return m
    m = din(5.045, .232, F['dtco']); b = 2 * W / 940; bildplatte(n, 'Licht_Anzeige', (-W + 44 * b, H - 158 * b, -W + 452 * b, H - 56 * b), D['tacho'], (1024, 1024), .0029, m); n.quader('tastegrau', (.0100, .0100, .0040), (W - 76 * b, H - 76 * b, .0030), .0016, m)
    m = din(5.045, .166, F['radio']); [n.dreh('griffschwarz', [(.0135, .0024), (.0135, .0120), (.0122, .0140), (0, .0142)], n=26, mx=m @ verschiebe(x, H - 137 * b, 0)) or n.quader('schriftweiss', (.0012, .0060, .0004), (x, H - 137 * b + .008, .0143), 0, m) for x in (-W + 112 * b, W - 122 * b)]
    m = gm(5.045, .100); n.prisma('griffschwarz', rrecht(-W - .003, -H - .003, W + .003, H + .003, .004), -.001, .0022, .0014, m); n.prisma('pultflaeche', rrecht(-W, -H, W, H, .002), .002, .0030, .0008, m); n.quader('dunkel', (.150, .0030, .0010), (0, .006, .0030), 0, m)
    # Leerfeld für neun Schalter
    m = gm(4.885, .200); n.prisma('griffschwarz', rrecht(-.047, -.052, .047, .052, .005), -.001, .0026, .0014, m); [n.quader('pultflaeche', (.0265, .0300, .0040), ((i - 1) * .0290, (j - 1) * .0325, .0032), .0014, m) for i in range(3) for j in range(3)]
    m = gm(5.225, .206); bildplatte(n, 'Licht_Tafeln', (-.040, -.031, .040, .031), F['schild'], G, .0006, m); m = gm(4.885, .110); bildplatte(n, 'Licht_Tafeln', (-.0290, -.0174, .0290, .0174), F['notruf'], G, .0006, m, .003)
    # Kabelkanal und Trittkante unten
    n.quader_mm('griffschwarz', (-.500, R0, BF), (-.44, R1, BF + .055), .012); return n


# ---------------------------------------------------------------- Zahltisch auf der Kabinentür
ZT = .978                                                       # Unterkante des schwarzen Aufsatzes
def zahltisch():
    n = Netz(); xa, xi = -.268, -.438; y0, y1 = 4.196, 4.798                          # außen (Fahrgast), innen (Fahrer)
    # Längsschnitt (y, z): hinten niedrig, nach vorn Kasten; über die Breite gezogen, Kanten rund
    q = rund([(y0, ZT), (y1, ZT), (y1, 1.176), (4.462, 1.176), (4.392, 1.060), (y0, 1.050)], [.004, .004, .018, .055, .060, .012], 7); g = Polygon(q); h = (xa - xi) / 2; n.prisma('haube', g, 0, h, .015, rahmen((xi + h, 0, 0), (0, 1, 0), (0, 0, 1)), stufen=4, unten=False); n.prisma('haube', affinity.scale(g, -1, 1, origin=(0, 0)), 0, h, .015, rahmen((xi + h, 0, 0), (0, -1, 0), (0, 0, 1)), stufen=4, unten=False)
    # Zahlteller: Platte mit Rand und Mulde, Münzfächer
    m = rahmen((-.353, 4.640, 1.1760), (1, 0, 0), (0, 1, 0)); n.prisma('griffschwarz', rrecht(-.070, -.130, .070, .140, .012), -.002, .0040, .002, m); n.prisma('zahlplatte', rrecht(-.063, -.123, .063, .060, .008), .003, .0052, .001, m); [n.dreh('dunkel', [(.0255, .0040), (.0215, .0046), (.0200, .0034), (.014, .0026), (0, .0024)], n=28, mx=m @ verschiebe(x, .102, 0)) for x in (-.034, .034)]; [n.quader('griffschwarz', (.006, .150, .0060), (v * .060, -.03, .0060), .002, m) for v in (1, -1)]
    # Leiste mit Fuge zur weißen Tür
    n.quader_mm('dunkel', (-.300, y0 + .004, ZT - .006), (xa - .014, y1 - .004, ZT + .004)); n.quader('griffschwarz', (.012, .110, .016), (xi - .003, 4.30, 1.000), .004); return n


def drucker():
    """Sockel mit Nase, zweistufiger Kasten, runder Drucker mit Kundenanzeige, Bordrechner zum Fahrer."""
    n = Netz(); xa, xi = -.262, -.448; q = rund([(4.802, ZT - .002), (4.880, ZT - .004), (5.120, 1.108), (5.128, 1.150), (5.090, 1.178), (4.802, 1.176)], [.004, .06, .025, .02, .02, .014], 6); g = Polygon(q); h = (xa - xi) / 2; n.prisma('haube', g, 0, h, .018, rahmen((xi + h, 0, 0), (0, 1, 0), (0, 0, 1)), stufen=4, unten=False); n.prisma('haube', affinity.scale(g, -1, 1, origin=(0, 0)), 0, h, .018, rahmen((xi + h, 0, 0), (0, -1, 0), (0, 0, 1)), stufen=4, unten=False)
    a = einheit(A([.93, -.36, 0])); s = np.cross([0, 0, 1.], a); M = lambda z: rahmen((-.352, 4.965, z), a, s); n.prisma('griffschwarz', rrecht(-.088, -.078, .088, .078, .010), 0, .036, .005, M(1.172)); n.prisma('griffschwarz', rrecht(-.084, -.070, .084, .070, .010), 0, .034, .006, M(1.210))
    m = rahmen((-.352, 4.965, 1.290), s, (0, 0, 1)) ; L = .118; n.dreh('griffschwarz', [(0, -L), (.044, -L), (.050, -L + .005), (.052, -L + .012), (.052, L - .016), (.0545, L - .014), (.0545, L - .002), (.0535, L)], n=44, mx=m)
    # Rundes Kundenfeld (weiß) mit Anzeige; Papierschacht oben
    n.dreh('schriftweiss', [(.0525, L - .001), (.0525, L + .0014), (.0515, L + .0024), (0, L + .0026)], n=44, mx=m); n.prisma('band', rrecht(-.030, -.004, .030, .024, .003), L + .002, L + .0036, .0006, m); n.platte('Licht_Kunde', rrecht(-.027, -.001, .027, .021, .001), L + .0038, m, uv=lambda p: np.c_[(p[:, 0] + .027) / .054, (p[:, 1] + .001) / .022]); n.prisma('Licht_Taste_gruen', kreis(0, -.026, .0095, 22), L + .002, L + .0034, .0005, m)
    mo = rahmen((-.352, 4.965, 1.3405), a, s); n.prisma('griffschwarz', rrecht(-.040, -.026, .050, .026, .006), 0, .0055, .003, mo); n.platte('dunkel', rrecht(-.030, -.003, .040, .003, .001), .0058, mo); W = kurve([(.005, 0, .004), (.005, .002, .014), (.005, .008, .024), (.005, .017, .031), (.005, .027, .033)], 3); P = np.array([[(x, p[1], p[2]) for x in (-.024, .032)] for p in W]); n.anhang(Netz().flaeche('papier', P, nach=(0, -1, 1)), mo); n.anhang(Netz().flaeche('papier', P, nach=(0, 1, -1)), mo)
    # Bordrechner: flacher Bildschirm mit Rand, dem Fahrer zugewandt
    n.dreh('griffschwarz', [(.046, 0), (.046, .006), (.040, .012), (.018, .016), (.0135, .030)], (-.092, 5.330, ZT), n=32); n.rohr('griffschwarz', kurve([(-.092, 5.330, ZT + .02), (-.092, 5.330, 1.085), (-.094, 5.318, 1.150), (-.100, 5.290, 1.185)], 4), .0125, 14); auge = A([-.735, 4.56, 1.82]); o = A([-.112, 5.262, 1.205]); z = einheit(auge - o); x = einheit(np.cross([0, 0, 1.], z)); m = rahmen(o, x, np.cross(z, x)); n.prisma('griffschwarz', rrecht(-.122, -.084, .122, .084, .010), -.030, .0040, .006, m, stufen=3); n.prisma('band', rrecht(-.115, -.077, .115, .077, .006), .003, .0046, .0008, m); n.platte('Licht_Bildschirm', rrecht(-.1035, -.066, .1035, .070, .002), .0050, m, uv=lambda p: np.c_[(p[:, 0] + .1035) / .207, (p[:, 1] + .066) / .136]); [n.quader('tastegrau', (.012, .0040, .0020), (-.090 + i * .024, -.0715, .0050), .0008, m) for i in range(8)]; n.dreh('griffschwarz', [(.030, -.030), (.030, -.044), (.018, -.050), (0, -.050)][::-1], n=22, mx=m); return n


def rechts(): n = geraete(); n += zahltisch(); n += drucker(); return n


# ---------------------------------------------------------------- bewegliche Teile
def _drehregler():
    n = Netz(); n.dreh('griffschwarz', [(.0185, 0), (.0185, .0060), (.0175, .0085), (.0150, .0095), (0, .0098)], n=30); n.anhang(kissen('griffschwarz', rrecht(-.0042, -.0170, .0042, .0170, .0040, 4), lambda x, y: 0 * x, .0160, .006, .0026, .004, 2), None); n.quader('schriftweiss', (.0014, .0110, .0005), (0, .0100, .0161), 0); return n


def teile():
    T = {}; m = lambda x, y, z=0., k=0.: km(x, y, .0030 + z, 0, k); x0 = .119 - 3.5 * .0268
    for i, t in enumerate(ZEILE): T['Taste_' + t] = (wippe(t, .0232, .0400), m(x0 + i * .0268, .031, .0010, 5), dict(kipp=-10.))
    for t, x in (('notaus', -.206), ('nothalt', -.238)):                                     # rote Kippschalter mit klarer Schutzklappe
        n = wippe(t, .0232, .0440); n.anhang(Netz().prisma('acrylrot', rrecht(-.0135, -.0245, .0135, .0245, .003), .0135, .0150, .0006)); [n.quader('tasterrot', (.0012, .0490, .0150), (v * .0141, 0, .0070), .0004) for v in (1, -1)]; n.rohr('tasterrot', [(-.0140, .0245, .0125), (.0140, .0245, .0125)], .0020, 8); T['Taste_' + t] = (n, m(x, .102, .0010), dict(kipp=0.))
    for i, x in enumerate((-.127, -.160)): T[f'Taste_luke_{i + 1}'] = (wippe('luke', .0232, .0440), m(x, .102, .0010), dict(kipp=-8.))
    k = KL['klima']; b = (k[2] - k[0]) / 1100
    for i, (t, w) in enumerate((('Luftweg', -40), ('Temperatur', -10), ('Geblaese', 35))): T['Knopf_' + t] = (_drehregler(), km(k[0] + (236, 490, 744)[i] * b, k[3] - 210 * b, .0066, w), dict(dreh=1))
    # Spiegelverstellung: kleiner Steuerknopf
    k = KL['spiegel']; n = Netz(); n.dreh('griffschwarz', [(.0125, 0), (.0110, .0030), (.0060, .0050), (.0052, .0120), (.0090, .0150), (.0098, .0175), (.0080, .0190), (0, .0186)], n=26); T['Knopf_Spiegel'] = (n, km((k[0] + k[2]) / 2, k[3] - 120 * (k[2] - k[0]) / 200, .0060), dict(dreh=0))
    # Feststellbremse: Hebel mit ovalem Knauf, Drehpunkt in der Kuppel; Ruhelage „angezogen“ (nach hinten)
    n = Netz(); n.zylinder('chromdunkel', (0, 0, .020), (0, 0, .074), .0042, n=14); n.dreh('griffschwarz', [(.0050, .064), (.0100, .067), (.0165, .076), (.0182, .088), (.0165, .099), (.0110, .107), (0, .110)], n=30); n.dreh('griffschwarz', [(.0085, .030), (.0085, .038), (.0050, .042)], n=20); T['Hebel_Feststellbremse'] = (n, km(*BREMSE, .0030) @ drehe('y', -38), dict(kipp=76.)); return T
