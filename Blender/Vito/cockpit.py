"""Führerhaus: Armaturenbrett, Kombiinstrument, Bildschirm, Lenkrad, Hebel, Taster, Pedale, Dachkonsole.

Maße aus einem Pressefoto (Kamera über die bekannte Karosserie eingerechnet). Jede bedienbare Taste ist ein eigenes Teil mit Klick-Auslöser."""
import numpy as np
from shapely.geometry import Polygon, LineString, box, Point
from shapely.ops import unary_union
from shapely import affinity
from netz import *
import form as F, karosse as K

A = np.asarray
XF = -.432                                  # Längsachse des Fahrerplatzes


def FR(y, z=0., neig=0., x=0.):
    """Rahmen für nach hinten (zum Fahrer) zeigende Flächen: Form (x, z) relativ zu (x, z); neig > 0: oben weiter vorn."""
    t = np.radians(neig); return rahmen((x, y, z), (1, 0, 0), (0, np.sin(t), np.cos(t)))


def ring(form, b): return form.difference(form.buffer(-b, join_style=1))


def glatt_form(p, n=5): return Polygon(kurve(p, n, zu=True))


# ---------------------------------------------------------------- Grundkörper
def armaturenbrett():
    """Alle festen Teile des Armaturenbretts."""
    n = Netz(); x = np.linspace(-.80, .80, 41)
    # Deck bis an die Scheibe
    s = K.scheibe(8, 41); sx, sy, sz = (s[..., i] for i in range(3)); yf = 1.612 - .125 * (np.abs(x) / .75) ** 2.4
    def glas(xx, yy):
        d = (sx - abs(xx)) ** 2 + (sy - yy) ** 2; i = np.argsort(d.ravel())[:4]; w = 1 / (d.ravel()[i] + 1e-6); return float((sz.ravel()[i] * w).sum() / w.sum())
    P = []
    for a, b in zip(x, yf):
        g = glas(min(abs(a), .74), b) - .010; h = 1.250 - .020 * np.clip((abs(a) - .60) / .2, 0, 1); P.append([(a, b, g), (a, b - .03, min(g + .012, h) - .002), (a, 1.44, h), (a, 1.30, h + .002), (a, 1.20, h)])
    n.flaeche('c_oben', A(P), nach=(0, 0, 1))
    # Defrosterschlitze
    for a, b in ((-.60, -.10), (.10, .60)): n.zug('i_schwarz', [(-.008, .0005), (.008, .0005), (.006, .0025), (-.006, .0025)], [(v, float(np.interp(v, x, yf)) - .075, 1.2505) for v in np.linspace(a, b, 9)], winkel=20)
    # Polster vor dem Beifahrer (Airbag)
    pr = [(1.21, 1.2495), (1.12, 1.253), (1.062, 1.250), (1.025, 1.238), (1.004, 1.215), (.995, 1.185), (.992, 1.150), (.985, 1.118), (.978, 1.100), (.978, 1.088), (.986, 1.076), (1.004, 1.068), (1.030, 1.064), (1.060, 1.063)]
    xs = np.r_[.215, .245, np.linspace(.28, .60, 9), .625, .650]; P = np.zeros((len(xs), len(pr), 3))
    wx = lambda v: .010 * F.stufe(.50, .62, v) - .012 * (1 - F.stufe(.22, .32, v))
    for i, v in enumerate(xs): w = wx(v); P[i, :, 0] = v; P[i, :, 1] = [a - w * (b < 1.24) for a, b in pr]; P[i, :, 2] = [b + .008 * (v - .4) * (b < 1.12) for a, b in pr]
    pol = [Netz().flaeche('c_oben', P[:, :8], nach=(0, -1, 1)), Netz().flaeche('c_oben', P[:, 7:], nach=(0, -1, -.3))]
    for q in pol: n += q
    li = kurve([(.262, 1.248), (.262, 1.17), (.275, 1.120), (.32, 1.108), (.45, 1.112), (.56, 1.118), (.602, 1.135), (.612, 1.18), (.600, 1.225), (.575, 1.249)], 6); yy = lambda z: np.interp(z, [b for a, b in pr[2:8]][::-1], [a for a, b in pr[2:8]][::-1]); W = np.c_[li[:, 0], yy(li[:, 1]) - wx(li[:, 0]) - .0008, li[:, 1]]; n.zug('i_schwarz', [(-.0008, 0), (.0008, 0), (.0008, .0010), (-.0008, .0010)], W, oben=(0, -1, .3), deckel=False)
    # Haube über den Instrumenten
    h = glatt_form([(-.616, 1.050), (-.6165, 1.120), (-.6145, 1.190), (-.598, 1.243), (-.553, 1.283), (-.490, 1.301), (-.43, 1.306), (-.36, 1.305), (-.29, 1.297), (-.245, 1.286), (-.215, 1.280), (-.215, 1.16), (-.215, 1.05), (-.42, 1.045)], 4); o = OEFFNUNG
    n.prisma('c_oben', h.difference(o), -.30, 0, .012, mx=FR(.985), mat_seite='c_oben', stufen=3)
    tr = ring(o.buffer(.0005), .010); n.prisma('i_schwarz', tr, -.075, -.010, .004, mx=FR(.985), unten=False)
    # Mittelkasten
    mk = rrecht(-.230, 1.066, .230, 1.284, .046, 8); feld = rrecht(-.232 + .018, 1.066 + .016, .232 - .018, 1.284 - .014, .036, 8)
    n.prisma('c_oben', mk.difference(feld), -.30, 0, .009, mx=FR(.970), stufen=3); n.prisma('c_mitte', feld, -.02, -.008, .001, mx=FR(.970), unten=False)
    # Kapseln außen mit runder Düse und Ablage
    for s in (1, -1):
        k = glatt_form([(s * a, b) for a, b in ((.622, 1.150), (.624, 1.205), (.640, 1.240), (.688, 1.252), (.738, 1.242), (.758, 1.205), (.762, 1.150), (.757, 1.095), (.735, 1.062), (.690, 1.054), (.647, 1.064), (.627, 1.100))], 5); d = Point(s * .690, 1.183).buffer(.0425, 24)
        ab = Polygon([(s * a, b) for a, b in rund([(.650, 1.134), (.672, 1.131), (.690, 1.129), (.708, 1.131), (.732, 1.134), (.738, 1.092), (.726, 1.076), (.656, 1.076), (.646, 1.092)], [.008, 0, 0, 0, .008, .012, .012, .012, .012])]).buffer(0)
        n.prisma('c_oben', k.difference(k.buffer(-.012)), -.30, -.004, .006, mx=FR(.968), stufen=3); n.prisma('c_mitte', k.buffer(-.0125).difference(d).difference(ab), -.05, 0, .003, mx=FR(.972), unten=False); n.platte('i_schwarz', ab.buffer(.002), -.045, mx=FR(.972)); n += duese_rund((s * .690, .970, 1.183))
    n.quader_mm('c_oben', (-.660, .990, 1.050), (-.5985, 1.27, 1.2515), .018)
    # unterer Teil links (Knieraum) und Handschuhfach
    li = Polygon(rund([(-.765, 1.062), (-.215, 1.062), (-.205, .93), (-.200, .815), (-.30, .800), (-.60, .800), (-.735, .815), (-.765, .90)], [.0, 0, 0, .02, 0, 0, .05, .05])); n.prisma('c_unten', li.difference(box(XF - .072, .97, XF + .072, 1.2)), -.16, 0, .018, mx=rahmen((0, 1.012, 1.062), (1, 0, 0), (0, -.20, .98)) @ verschiebe(0, -1.062, 0), stufen=3)
    n.prisma('c_unten', Polygon(rund([(.215, 1.066), (.765, 1.066), (.765, .90), (.735, .820), (.215, .800)], [0, 0, .05, .05, 0])), -.16, 0, .018, mx=rahmen((0, 1.020, 1.066), (1, 0, 0), (0, -.20, .98)) @ verschiebe(0, -1.066, 0), stufen=3)
    # Mittelteil unten
    st = Polygon(rund([(-.212, 1.072), (.212, 1.072), (.206, .93), (.190, .79), (.166, .71), (.142, .640), (.118, .618), (-.118, .618), (-.142, .640), (-.166, .71), (-.190, .79), (-.206, .93)], .02)); n.prisma('c_unten', st, -.24, 0, .020, mx=FR(.990), stufen=3)
    kl = rrecht(-.192, .948, .192, 1.058, .028); leiste = rrecht(-.150, .962, .150, 1.012, .016); n.prisma('c_mitte', kl.difference(leiste), -.03, 0, .004, mx=FR(.975)); n.prisma('i_chrom', ring(leiste, .0022), -.02, .0006, .0006, mx=FR(.975), unten=False); n.platte('i_glanz', leiste, -.006, mx=FR(.975))
    ta = rrecht(-.180, .787, .180, .941, .030); fach = Polygon(rund([(-.146, .806), (.146, .806), (.158, .838), (.158, .888), (.140, .894), (-.126, .894), (-.146, .880)], .014)); dose = rundeck([(-.075, .925), (.098, .925), (.084, .846), (.070, .836), (-.050, .836), (-.064, .846)], [.004, .004, .012, .01, .01, .012]); loch = fach.difference(dose.buffer(.0045))
    n.prisma('c_mitte', ta.difference(loch).difference(dose), -.09, 0, .006, mx=FR(.968), stufen=2); n.platte('i_schwarz', fach.union(dose), -.085, mx=FR(.968)); n.prisma('c_mitte', dose.difference(dose.buffer(-.009)), -.085, .002, .003, mx=FR(.968)); d2 = dose.buffer(-.009); n.prisma('i_schwarz', d2, -.085, -.030, 0, mx=FR(.968), unten=False)
    n.prisma('i_dunkel', rrecht(-.030, .862, .046, .886, .004), -.03, -.016, .002, mx=FR(.968)); n.prisma('i_chrom', ring(rrecht(-.030, .862, .046, .886, .004), .0015), -.02, -.0150, 0, mx=FR(.968), unten=False); usb = rrecht(.112, .822, .140, .884, .004); n.prisma('c_mitte', usb, -.085, -.004, .002, mx=FR(.968)); [n.prisma('i_schwarz', rrecht(.121, z, .131, z + .0045, .002), -.01, -.0032, 0, mx=FR(.968), unten=False) for z in (.834, .866)]
    # Haken an der Konsole
    n.prisma('i_schwarz', ring(rrecht(-.017, .640, .017, .690, .010), .005), 0, .006, .002, mx=FR(.990))
    # Spritzwand / Abschluss nach unten
    n.flaeche('i_schwarz', A([[(-.72, 1.09, .812), (-.72, 1.25, .80), (-.72, 1.56, .80)], [(.72, 1.09, .812), (.72, 1.25, .80), (.72, 1.56, .80)]]), nach=(0, -.5, -1))
    for s in (1, -1): n.flaeche('c_unten', A([[(s * .764, 1.02, .86), (s * .764, 1.50, .86)], [(s * .764, 1.02, 1.06), (s * .764, 1.50, 1.06)], [(s * .775, 1.20, 1.235), (s * .80, 1.50, 1.225)]]), nach=(s, 0, 0))
    # Lichtschalterfeld, Klappe der Diagnosedose
    n.prisma('c_mitte', LICHTFELD, 0, .004, .002, mx=PL); n.prisma('c_unten', ring(rrecht(-.662, .868, -.590, .912, .004), .0010), 0, .0035, 0, mx=PL)
    n.prisma('c_mitte', Point(-.288, 1.003).buffer(.0235, 20), 0, .003, .0015, mx=PL)
    return n


OEFFNUNG = glatt_form([(-.582, 1.040), (-.585, 1.100), (-.582, 1.160), (-.566, 1.212), (-.530, 1.247), (-.480, 1.264), (XF, 1.268), (-.384, 1.264), (-.334, 1.247), (-.298, 1.212), (-.282, 1.160), (-.279, 1.100), (-.282, 1.040), (XF, 1.035)], 4)
PL = rahmen((0, 1.012, 1.062), (1, 0, 0), (0, -.20, .98)) @ verschiebe(0, -1.062, 0)                       # Fläche links unten
LICHTFELD = unary_union([rrecht(-.700, .955, -.566, 1.022, .010), Point(-.604, .984).buffer(.034, 16)])
KP = rahmen((XF, 1.058, 1.150), (1, 0, 0), (0, .17, .985))                                                       # Fläche des Kombiinstruments
BS = FR(.9775, 1.1925)                                                                                             # Bildschirmfläche


def duese_rund(ort):
    """Runde Luftdüse mit Speichen und Chromring."""
    m = FR(ort[1], ort[2], 0, ort[0]); n = Netz(); n.dreh('i_chrom', [(.0385, -.012), (.0385, .0010), (.0395, .0022), (.0412, .0022), (.0424, .0006), (.0424, -.004)][::-1], n=36, mx=m, winkel=40); n.dreh('i_schwarz', [(.0385, -.004), (.034, -.030), (.012, -.042), (0, -.042)][::-1], n=36, mx=m, winkel=50, wende=True)
    for i in range(12):
        a = drehe('z', i * 30 + 15); n.quader('i_glanz', (.0255, .0016, .018), (.0245, 0, -.013), 0, m @ a); n.quader('i_alu', (.0180, .0012, .0015), (.0270, 0, -.0035), 0, m @ a)
    n.dreh('i_glanz', [(.0145, -.018), (.0145, -.004), (.013, -.002)], n=24, mx=m); n.prisma('i_alu', affinity.scale(Point(0, 0).buffer(.0085, 12), 1.55, .72), -.010, .0015, .0015, mx=m); return n


def duese_hoch(x):
    """Hohe schmale Luftdüse neben dem Bildschirm."""
    m = FR(.978, 1.1625, 0, x); n = Netz(); f = rrecht(-.0215, -.0840, .0215, .0840, .0115, 6); n.prisma('i_chrom', ring(f, .0026), -.02, .0035, .0012, mx=m, unten=False); n.prisma('i_glanz', ring(f.buffer(-.0026), .0036), -.03, .0015, .0010, mx=m, unten=False); g = f.buffer(-.0060); n.platte('i_schwarz', g, -.030, mx=m)
    for z in np.linspace(-.046, .072, 9): n.quader('i_glanz', (.029, .0022, .020), (0, z, -.013), .0008, m @ um((0, z, -.013), drehe('x', 22)))
    n.quader('i_alu', (.0016, .118, .006), (0, .013, -.004), .0006, m); n.prisma('i_alu', rrecht(-.0135, -.0735, .0135, -.0535, .004), -.02, .0020, .0012, mx=m); n.prisma('i_schwarz', rrecht(-.0100, -.0700, .0100, -.0570, .003), .001, .0026, 0, mx=m, unten=False); return n


# ---------------------------------------------------------------- Kombiinstrument
def kombi():
    """Grund, Ringe und Ziffernblätter (Bildfeld 'kombi' 1024 × 512 über 330 × 165 mm)."""
    n = Netz(); f = affinity.translate(OEFFNUNG.buffer(.004), -XF, -1.150); n.platte('kombi', f, 0, mx=KP, uv=lambda q: np.c_[q[:, 0] / .330 + .5, .5 - (q[:, 1] - .020) / .165])
    for x in (-TACHO_X, TACHO_X): n.dreh('i_alu', [(.0595, 0), (.0595, .0040), (.0583, .0052), (.0568, .0040), (.0562, .0006)], n=60, mx=KP @ verschiebe(x, TACHO_Z, 0), winkel=40)
    n.prisma('i_schwarz', ring(rrecht(-.0405, -.040, .0405, .075, .003), .0025), 0, .002, .0005, mx=KP, unten=False); return n


TACHO_X, TACHO_Z = .1000, -.008


def zeiger(x):
    """Roter Zeiger mit Nabe, zeigt in Ruhe nach +u (rechts); Drehung um die Blattnormale."""
    m = KP @ verschiebe(x, TACHO_Z, 0); n = Netz(); n.prisma('zeiger', Polygon([(-.012, -.0014), (.046, -.0007), (.0480, 0), (.046, .0007), (-.012, .0014)]), .0050, .0062, 0, mx=m); n.zylinder('i_schwarz', (0, 0, .002), (0, 0, .0085), .0085, n=20, fase=.0015, mx=m); return n, m


def tft(z=.0008): return Netz().platte('tft', rrecht(-.0380, -.0375, .0380, .0725, .001), z, mx=KP, uv=lambda q: np.c_[(q[:, 0] + .0380) / .0760, (.0725 - q[:, 1]) / .110])


def bildschirm(z=0.): return Netz().platte('mbux', rrecht(-.12175, -.04565, .12175, .04565, .0012), z, mx=BS, uv=lambda q: np.c_[(q[:, 0] + .12175) / .2435, (.04565 - q[:, 1]) / .0913])


# ---------------------------------------------------------------- Lenkrad
LR_NEIG = 26.5
LRO = A([XF, .800, 1.155])
LRM = rahmen(LRO, (1, 0, 0), (0, np.sin(np.radians(LR_NEIG)), np.cos(np.radians(LR_NEIG))))                    # w zeigt zum Fahrer
LR_ACHSE = LRM[:3, 2]


def lenkrad():
    """Dreispeichenlenkrad 380 mm mit Prallplatte, Stern und glänzenden Tastenfeldern."""
    n = Netz(); w = np.linspace(0, 2 * np.pi, 73); R = .175; a = np.linspace(0, 2 * np.pi, 15)[:-1]; P = np.zeros((72, 14, 3))
    for i, t in enumerate(w[:-1]):
        g = 1 + .10 * np.exp(-((np.degrees(t) - 35) / 12) ** 2) + .10 * np.exp(-((np.degrees(t) - 145) / 12) ** 2); r = R + .0150 * g * np.cos(a); P[i] = np.stack([r * np.cos(t), r * np.sin(t), .0165 * g * np.sin(a)], -1)
    n.flaeche('leder', P, ring_u=True, ring_v=True, nach=None); n = n if np.sum(n.N * (n.P - einheit(n.P * [1, 1, 0]) * R)) > 0 else n.umgedreht()
    for t in (22, 158, 235, 305): c = A([np.cos(np.radians(t)), np.sin(np.radians(t)), 0]); n.dreh('i_schwarz', [(.0168, -.0006), (.0171, 0), (.0168, .0006)], ort=c * R, achse=(-c[1], c[0], 0), n=16)
    # Prallplatte
    n.dreh('i_mittel', [(.0560, -.030), (.0700, -.022), (.0715, -.004), (.0690, .010), (.0600, .0195), (.045, .0245), (.025, .0268), (.0, .0275)], n=48, winkel=60)
    n.dreh('i_chrom', [(.0402, .0200), (.0402, .0282), (.0392, .0296), (.0374, .0296), (.0364, .0284), (.0364, .0240)], n=48, winkel=45); n.prisma('i_schwarz', Point(0, 0).buffer(.0366, 24), .020, .0282, 0, unten=False)
    from anbau import stern
    n.anhang(stern(.0395, 0, 0, 'i_chrom', .0035), rahmen((0, 0, .0272), (-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    # Seitenspeichen mit Tastenfeld
    for s in (1, -1):
        f = Polygon([(s * a_, b) for a_, b in rund([(.060, .036), (.140, .037), (.1615, .026), (.1655, .004), (.152, -.014), (.095, -.022), (.060, -.040)], [0, .01, .012, .012, .02, .03, 0])]).buffer(0); n.prisma('i_mittel', f.buffer(.003), -.016, -.004, .006); n.prisma('i_glanz', f.buffer(-.0010), -.005, .0045, .0025, stufen=3)
    f = Polygon(rund([(-.034, -.060), (.034, -.060), (.029, -.120), (.030, -.166), (-.030, -.166), (-.029, -.120)], [0, 0, .04, 0, 0, .04])); n.prisma('i_mittel', f, -.014, .004, .007, stufen=3); n.prisma('i_alu', Polygon([(-.010, -.075), (.010, -.075), (.007, -.158), (-.007, -.158)]), .003, .0052, .0008)
    return n


def lenksaeule():
    """Verkleidung der Lenksäule und Nabe (steht fest)."""
    n = Netz(); m = LRM; q = []
    for h, b, o_, u in ((-.030, .050, .040, -.048), (-.052, .066, .046, -.060), (-.12, .070, .050, -.068), (-.24, .072, .054, -.074)): q.append([np.r_[p, h] for p in rund([(-b, u), (b, u), (b, o_), (-b, o_)], .022, 4)])
    P = A(q); n.flaeche('c_mitte', P, ring_v=True, nach='aus'); n.platte('i_schwarz', Polygon(P[0][:, :2]), -.030); return Netz().anhang(n, m)


def hebel_links():
    """Kombihebel (Blinker, Fernlicht, Wischer): Netz, Drehpunkt."""
    o = LRO + LRM[:3, :3] @ A([-.060, .040, -.068]); e = LRO + LRM[:3, :3] @ A([-.190, .066, -.050]); n = Netz(); W = np.stack([o + (e - o) * t for t in np.linspace(0, 1, 6)]); n.zug('i_schwarz', [(np.cos(t) * .0125, np.sin(t) * .0085) for t in np.linspace(0, 2 * np.pi, 15)[:-1]], W, oben=LR_ACHSE, skala=[.8, .9, 1, 1.05, 1.0, .85], winkel=60); d = einheit(e - o); n.zylinder('c_mitte', e - d * .032, e - d * .004, .0125, n=18, fase=.002); n.zylinder('i_schwarz', e - d * .004, e + d * .006, .0095, n=16, fase=.002); return n, o


def hebel_rechts():
    """DIRECT SELECT-Wählhebel rechts am Lenkrad."""
    o = LRO + LRM[:3, :3] @ A([.060, .040, -.068]); e = LRO + LRM[:3, :3] @ A([.186, .064, -.050]); n = Netz(); W = np.stack([o + (e - o) * t for t in np.linspace(0, 1, 6)]); n.zug('i_schwarz', [(np.cos(t) * .0120, np.sin(t) * .0075) for t in np.linspace(0, 2 * np.pi, 15)[:-1]], W, oben=LR_ACHSE, skala=[.8, .9, 1, 1.1, 1.15, 1.0], winkel=60); d = einheit(e - o); n.zylinder('i_alu', e - d * .003, e + d * .007, .0085, n=16, fase=.002); return n, o


def paddel(s):
    """Schaltwippe hinter dem Lenkrad (dreht mit): s = 1 rechts (hoch), −1 links (runter)."""
    f = Polygon([(s * a, b) for a, b in rund([(.118, .030), (.146, .052), (.157, .040), (.154, .008), (.118, .008)], .007)]).buffer(0); return Netz().prisma('paddel', f, -.030, -.026, .001).kopie(LRM)


# ---------------------------------------------------------------- Pedale, Spiegel, Dachkonsole, Blenden
def pedal_bremse():
    n = Netz(); m = rahmen((-.350, 1.262, .560), (1, 0, 0), (0, .50, .866)); n.prisma('gummi', rrecht(-.052, -.036, .052, .036, .012), -.012, .006, .003, mx=m)
    for x in np.linspace(-.036, .036, 7): n.prisma('i_schwarz', rrecht(x - .0028, -.028, x + .0028, .028, .002), .005, .0085, .0008, mx=m)
    n.zug('stahl', [(-.006, -.012), (.006, -.012), (.006, .012), (-.006, .012)], rundweg([(-.350, 1.272, .570), (-.350, 1.31, .66), (-.350, 1.27, .84)], .05, 5), oben=(0, 1, 0)); return n, A([-.350, 1.27, .84])


def pedal_gas():
    n = Netz(); m = rahmen((-.202, 1.270, .610), (1, 0, 0), (0, .42, .907)); n.prisma('gummi', rundeck([(-.019, -.062), (.019, -.062), (.017, .062), (-.017, .062)], .008), -.008, .005, .003, mx=m)
    for z in np.linspace(-.048, .048, 9): n.prisma('i_schwarz', rrecht(-.013, z - .002, .013, z + .002, .001), .004, .0068, .0006, mx=m)
    n.zug('i_schwarz', [(-.006, -.010), (.006, -.010), (.006, .010), (-.006, .010)], rundweg([(-.202, 1.296, .650), (-.202, 1.320, .72), (-.202, 1.29, .84)], .05, 5), oben=(0, 1, 0)); return n, A([-.202, 1.29, .84])


def innenspiegel():
    """Innenspiegel mit Fuß: (Gehäuse, Glas)."""
    m = rahmen((0, .845, 1.568), (.985, -.17, 0), (0, 0, 1)) @ drehe('x', -6); f = Polygon(rund([(-.110, -.026), (-.105, -.034), (.105, -.034), (.112, -.026), (.116, .026), (.106, .035), (-.106, .035), (-.116, .026)], .010)); n = Netz(); n.prisma('i_schwarz', f, -.030, .002, .010, mx=m, stufen=3); n.zylinder('i_schwarz', (0, .872, 1.585), (0, .925, 1.632), .010, n=12); n.quader('i_schwarz', (.055, .040, .030), (0, .935, 1.640), .010); n.quader('i_schwarz', (.012, .010, .012), tuple((m @ A([0, -.038, -.004, 1]))[:3]), .003)
    g = Netz().platte('innenspiegel', f.buffer(-.005), .0024, mx=m, uv=lambda q: np.c_[(q[:, 0] + .115) / .23, (.034 - q[:, 1]) / .068]); return n, g


DK = rahmen((0, .610, 1.690), (-1, 0, 0), (0, 1, .035))      # Dachkonsole: u nach links, v nach vorn, w nach unten


def dachkonsole():
    """Bedieneinheit am Himmel: Leuchten, Tasten, SOS."""
    n = Netz(); f = rrecht(-.120, -.085, .120, .095, .030); n.prisma('i_hell', f, -.02, .016, .008, mx=DK, stufen=3); n.prisma('i_dunkel', rrecht(-.075, -.050, .075, .040, .010), .012, .0170, .001, mx=DK); return n


def leselampen():
    """Zwei Leseleuchten (Gläser) als eigene Netze: links, rechts."""
    return [Netz().prisma('lampenglas_i', rrecht(s * .098 - .016, -.045, s * .098 + .016, .035, .010), .014, .0185, .002, mx=DK) for s in (1, -1)]


BLZ = (1.633, 1.656)                           # Höhe der Sonnenblende vorn und hinten


def sonnenblende(s):
    """Sonnenblende (s = −1 Fahrer, 1 Beifahrer): Netz und Drehpunkt; hochgeklappt am Himmel."""
    x0, x1 = .115, .560; f = Polygon(rund([(s * x0, 0), (s * x1, 0), (s * (x1 - .01), -.150), (s * (x0 + .02), -.160)], [.01, .02, .03, .03])).buffer(0); m = rahmen((0, .775, BLZ[0]), (1, 0, 0), (0, .16, BLZ[0] - BLZ[1])); n = Netz(); n.prisma('i_hell', f, -.008, .008, .006, mx=m, stufen=2); n.rohr('i_dunkel', [tuple((m @ A([s * a, -.006, 0, 1]))[:3]) for a in (x0 - .02, x1 + .03)], .0055, n=8); return n, (m @ A([0, -.006, 0, 1]))[:3]


def handschuhfach():
    """Deckel des Handschuhfachs mit Griff und Schloss: Netz, Drehpunkt."""
    f = Polygon(np.r_[kurve([(.236, .925), (.262, .952), (.300, .976), (.360, 1.002), (.450, 1.020), (.560, 1.032), (.755, 1.046)], 5), rund([(.755, 1.046), (.757, .90), (.728, .838), (.245, .815), (.236, .925)], [0, .05, .05, .02, 0])[1:-1]]).buffer(0); m = rahmen((0, 1.0195, 1.066), (1, 0, 0), (0, -.20, .98)) @ verschiebe(0, -1.066, 0); g = rrecht(.318, .938, .408, .962, .010); n = Netz(); n.prisma('c_unten', f.difference(g), -.012, .0025, .0015, mx=m); n.platte('i_schwarz', g, -.010, mx=m); n.prisma('i_dunkel', rrecht(.350, .940, .405, .960, .008), -.010, -.001, .002, mx=m); n.zylinder('i_chrom', tuple((m @ A([.335, .950, -.008, 1]))[:3]), tuple((m @ A([.335, .950, .0015, 1]))[:3]), .0085, n=18, fase=.001); return n, (m @ A([.5, .815, 0, 1]))[:3]


def handschuhkasten():
    """Innenraum des Handschuhfachs (sichtbar bei offenem Deckel)."""
    n = Netz(); n.quader_mm('i_teppich', (.25, 1.045, .83), (.74, 1.30, 1.02), .01); return n.umgedreht()
