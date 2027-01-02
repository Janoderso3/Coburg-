"""Armaturenbrett des Citaro C2: Haube mit Lederpolster, tief liegendes Kombiinstrument, rechter Flügel mit zwei Schalterreihen, Fahrstufen und
Türtastern, linkes Feld mit Düse und Lichtschalter, Schalterblock links. Lage und Neigung der Felder aus Pressefotos gemessen (Kamera über das
Lenkrad und die Schalterblöcke zurückgerechnet); alle Zeichen und Zifferblätter sind eigene Zeichnungen.

Jedes Feld hat eine eigene Ebene (Matrix): x die Reihe entlang nach rechts, y das Feld hinauf, z zum Fahrer. Maße in Metern."""
import math
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, Point, box as sbox
import haut
from haut import A
from netz import Netz, rrecht, kreis, rund, rundeck, rahmen, verschiebe, drehe, einheit, kissen, kurve, rundweg, spline1
import weich as W
from merk import gemerkt
import tafeln as TA

def _ebene(o, x, y): x = einheit(A(x, float)); z = einheit(np.cross(x, A(y, float))); return rahmen(o, x, np.cross(z, x))
# Die Felder sind an zwei Innenfotos gemessen; LAGE setzt das Messsystem so in den Bus, dass Fensterkanten (innen) und Haube (durch die Frontscheibe) passen.
LAGE = A([[.99321, -.09853, .06191, .26766], [.09516, .99393, .05529, .34970], [-.06698, -.04903, .99655, .29727], [0, 0, 0, 1]])
def bus(P): return A(P, float) @ LAGE[:3, :3].T + LAGE[:3, 3]
PO = LAGE @ _ebene((-.2909, 5.1800, 1.3679), (.8938, -.4265, .1388), (.0115, .3312, .9435))           # rechts oben: acht Wippen, Düse
PR = LAGE @ _ebene((-.2571, 5.0943, 1.2919), (.9004, -.4135, .1354), (.3001, .8156, .4947))           # rechts unten: neun Wippen, Taster
PK = _ebene((-.7740, 5.6210, 1.3030), (1, 0, 0), (0, .616, .788))                              # Kombiinstrument
PL = LAGE @ _ebene((-.8600, 5.2500, 1.3295), (.9537, .2308, -.1928), (0, .6412, .7674))               # links oben: Düse, Lichtschalter
PB = LAGE @ _ebene((-.9442, 5.1076, 1.2362), (.9783, .2073, -.0011), (-.1881, .8898, .4159))          # links unten: sechs Wippen
PD = _ebene((PR @ [-.0310, .0520, .0020, 1])[:3], LAGE[:3, :3] @ A([.8975, -.4200, .1370]), LAGE[:3, :3] @ A([.18, .62, .76]))  # Mulde mit Anzeige und Fahrstufen
def auf(m, x=0., y=0., z=0.): return m @ verschiebe(x, y, z)

# ---------------------------------------------------------------- Umrisse der Felder
U_O = [(-.118, .060), (-.020, .068), (.060, .060), (.115, .050), (.172, .036), (.198, .016), (.2035, -.012), (.190, -.040), (.160, -.056), (.090, -.064), (-.118, -.074)]
U_R = [(-.150, .024), (-.126, -.036), (-.104, -.088), (-.088, -.0985), (.085, -.0985), (.109, -.0925), (.1255, -.0735), (.1375, -.050), (.147, -.010), (.151, .035), (.146, .075), (-.150, .075)]
U_K = [(-.2270, -.1240), (-.2270, .0660), (-.2050, .1260), (.1970, .1260), (.2240, .0660), (.2240, -.1240)]
U_L = [(-.1265, -.002), (-.120, .022), (-.096, .036), (-.013, .056), (.090, .080), (.105, -.030), (.080, -.060), (-.060, -.0615), (-.106, -.050), (-.1245, -.026)]
U_B = [(-.018, .112), (-.060, .062), (-.0715, -.004), (-.0665, -.034), (-.0485, -.052), (.000, -.061), (.090, -.070), (.140, -.060), (.150, .090), (.060, .125)]
FENSTER = [(-.1970, -.0930), (-.2035, .0090), (-.1921, .0447), (-.1687, .0711), (-.0794, .0998), (.0495, .1008), (.1376, .0890), (.1757, .0790), (.1947, .0598), (.2046, .0381), (.2095, -.0740), (.1915, -.0915)]
HINTEN = bus([(-.967, 5.239, 1.381), (-.945, 5.258, 1.3755), (-.880, 5.292, 1.3735), (-.798, 5.314, 1.379), (-.711, 5.319, 1.389), (-.622, 5.308, 1.400), (-.537, 5.291, 1.411), (-.457, 5.271, 1.420), (-.381, 5.246, 1.429), (-.310, 5.218, 1.435), (-.244, 5.190, 1.438), (-.182, 5.161, 1.436), (-.126, 5.127, 1.431)])
VORNE = bus([(-.968, 5.246, 1.380), (-.930, 5.272, 1.382), (-.870, 5.306, 1.386), (-.800, 5.338, 1.390), (-.700, 5.366, 1.395), (-.600, 5.380, 1.400), (-.490, 5.374, 1.403), (-.390, 5.351, 1.405), (-.290, 5.317, 1.405), (-.200, 5.279, 1.403), (-.126, 5.241, 1.399)])


def _bahn(P):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; from scipy.interpolate import PchipInterpolator as Pc; f = Pc(s / s[-1], P); return f
H_, V_ = _bahn(HINTEN), _bahn(VORNE)
def feld_(u, r=.016): return W.vieleck(A(rundeck(u, r, 5).exterior.coords)[:-1])
def _block(u, m, h0, h1, r, kr=.016): return W.ziehe(feld_(u, kr), m, h0, h1, r)


def koerper():
    """Weicher Körper aus den Feldern, unter der Haube durch eine runde Kehle verbunden."""
    o = _block(U_O, PO, -.075, 0, .012, .020); r = _block(U_R, PR, -.030, 0, .0075, .024); k = _block(U_K, PK, -.045, .016, .010, .03); l = _block(U_L, PL, -.070, 0, .011, .022); b = _block(U_B, PB, -.030, 0, .0075, .018)
    t = np.linspace(.02, .97, 14); c = H_(t) * .80 + V_(t) * .20 - [0, 0, .031]; kehle = W.plus(.004, *[W.stab(p, q, .0255) for p, q in zip(c[:-1], c[1:])])
    f = W.plus(.050, W.plus(.030, k, kehle), W.plus(.030, l, kehle)); f = W.plus(.026, f, o); f = W.plus(.014, f, r); return W.plus(.016, f, b)


def deckel(luft=.0075):
    """Feld über dem Polster: nach oben offen, damit der Körper nicht durch die Haube sticht."""
    t = np.linspace(0, 1, 120); E, F = H_(t), V_(t); xE, xF = E[:, 0], F[:, 0]
    def f(x, y, z):
        ye, ze, yf, zf = np.interp(x, xE, E[:, 1]), np.interp(x, xE, E[:, 2]), np.interp(x, xF, F[:, 1]), np.interp(x, xF, F[:, 2]); s = np.clip((y - ye) / np.maximum(yf - ye, .004), 0, 1); return z - (ze + s * (zf - ze) - luft)
    return f


def brett_feld():
    f = W.schnitt(.004, koerper(), deckel()); fe = feld_(FENSTER, .012); f = W.minus(.004, f, lambda x, y, z, g=W.ziehe(lambda u, v: fe(u, v) - .004, PK, 0, .30, .002): g(x, y, z), W.ziehe(lambda u, v: fe(u, v) - .004, PK, -.004, .09, .002))
    for m, (x, y), r in ((PO, DUESE_R, .0425), (PL, DUESE_L, .0425), (PL, (0, 0), .0345)): f = W.minus(.0025, f, W.ziehe(W.scheibe(x, y, r), m, -.030, .05, .001))
    p = W.vieleck(A(rundeck(PILLE_A, .0179, 8).exterior.coords)[:-1]); i = W.vieleck(A(rundeck(PILLE_I, .0135, 8).exterior.coords)[:-1]); f = W.plus(.012, f, W.ziehe(p, PD, -.030, .0055, .004)); f = W.minus(.003, f, W.ziehe(i, PD, -.0045, .05, .002)); return f


DUESE_R, DUESE_L = (.1465, -.0072), (-.0795, -.0157)                                       # Düsen auf den Feldern PO und PL
PILLE_A = [(-.0770, -.0182), (.0770, -.0182), (.0770, .0182), (-.0770, .0182)]; PILLE_I = [(-.0715, -.0137), (.0715, -.0137), (.0715, .0137), (-.0715, .0137)]


@gemerkt('../CitaroC2/pult')
def _koerper(): return W.netzhaut(brett_feld(), (-1.225, 5.230, 1.150), (-.170, 5.800, 1.580), .0035, 24000, 'pult', lambda P: P[:, 1] < 5.735)


# ---------------------------------------------------------------- Haube und Vorderseite
def haube():
    """Lederpolster über dem Pult: schmale Spitze links, gerader Abschluss rechts; darunter dunkle Fuge, davor die helle Blende zur Scheibe."""
    n = Netz(); t = np.r_[0, .012, .03, np.linspace(.06, .965, 34), .985, .994, 1.]; E, F = H_(t), V_(t); q = F - E; b = np.linalg.norm(q, axis=1); d = q / np.maximum(b, 1e-6)[:, None]; l = np.gradient((E + F) / 2, axis=0); l = einheit(l); o = einheit(np.cross(l, d)); o = np.where(o[:, 2:] < 0, -o, o); voll = np.minimum(1, b / .045); ende = np.sqrt(np.clip(1 - np.clip((t - .965) / .035, 0, 1) ** 2, 0, 1)) * .35 + .65; ende[0] = .25; dick = .0155 * voll * ende; hoch = .0105 * np.minimum(1, b / .10) * ende
    S = [(.5, -1), (.08, -1), (.012, -.92), (-.020, -.62), (-.030, -.25), (-.020, .14), (.03, .40), (.12, .62), (.26, .85), (.42, .985), (.58, 1), (.74, .88), (.88, .62), (.97, .28), (1.005, -.10), (1.0, -.55), (.96, -.90)]
    P = np.array([[E[i] + d[i] * (b[i] * s if 0 <= s <= 1 else (s if s < 0 else b[i] + s - 1)) + o[i] * (dick[i] * h if h < 0 else hoch[i] * h) for s, h in S] for i in range(len(t))]); n.flaeche('haubenleder', P, ring_v=True, nach='aus', winkel=60)
    m = P[-1].mean(0); k = len(S); n.dazu(np.r_[P[-1], m[None]], [(i, (i + 1) % k, k) for i in range(k)] if np.cross(P[-1][0] - m, P[-1][4] - m) @ l[-1] > 0 else [((i + 1) % k, i, k) for i in range(k)], 'haubenleder', winkel=30)
    # dunkle Fuge unter dem Polster
    t2 = np.linspace(.01, .99, 30); E, F = H_(t2), V_(t2); n.flaeche('dunkel', np.array([E + (F - E) * s - [0, 0, h] for s, h in ((.05, .006), (.07, .022), (.5, .024), (.95, .022), (.985, .006))]), nach='aus')
    # Blende zur Scheibe hin: von der Vorderkante der Haube hinab, unten eingezogen
    t3 = np.linspace(.0, 1., 36); F = V_(t3); dF = einheit(np.gradient(F, axis=0)[:, :2]); a = np.c_[-dF[:, 1], dF[:, 0], np.zeros(len(F))]; a = np.where((a[:, 1:2] < 0), -a, a); tief = .05 + .075 * np.sin(np.clip(t3 * 1.15, 0, 1) * np.pi / 2); R = [F + a * s - np.c_[np.zeros((len(F), 2)), h * tief] for s, h in ((-.006, .05), (.004, .075), (.0075, .16), (.0085, .45), (.004, .80), (-.006, .97), (-.016, 1.0), (-.05, 1.0))]; n.flaeche('pult_hell', np.array(R), nach='aus', winkel=45)
    return n


def unterteil():
    """Dunkler Körper unter dem Pult: schließt Flügel und Instrument nach unten, trägt alles auf einem Steg zur Vorderwand."""
    def f(x, y, z):
        r = _block([(-.140, .040), (-.116, -.034), (-.094, -.080), (-.080, -.088), (.080, -.088), (.103, -.080), (.128, -.045), (.140, .070), (-.140, .075)], PR, -.085, -.020, .020, .024)(x, y, z); k = W.kasten((-1.130, 5.560, 1.130), (-.330, 5.715, 1.225), .030)(x, y, z); l = _block([(-.010, .105), (-.050, .060), (-.062, -.004), (-.050, -.040), (.000, -.050), (.100, -.055), (.110, .100)], PB, -.060, -.018, .014, .018)(x, y, z); return W._min(W._min(r, k, .05), l, .03)
    return W.netzhaut(f, (-1.225, 5.250, 1.120), (-.200, 5.740, 1.450), .0055, 5200, 'pult_dunkel')
unterteil = gemerkt('../CitaroC2/pult')(unterteil)


# ---------------------------------------------------------------- Bedienteile
WB, WH = .0260, .0490                                         # Rastermaß einer Wippe
def rahmen_wippen(n, m, xs, y=0.):
    """Schwarzer Einbaurahmen für eine Reihe Wippen."""
    f = sbox(min(xs) - WB / 2, y - WH / 2, max(xs) + WB / 2, y + WH / 2); loch = [rrecht(x - .0108, y - .0222, x + .0108, y + .0222, .0025, 3) for x in xs]
    for g in loch: f = f.difference(g)
    n.prisma('schalterrahmen', f, -.002, .0016, .0005, m, unten=False); n.platte('dunkel', sbox(min(xs) - WB / 2, y - WH / 2, max(xs) + WB / 2, y + WH / 2), -.0015, m)


def wippe(name='', kipp=0.):
    """Eine Wippe im Ursprung, leicht gewölbt; das Bild aus c2_tasten liegt auf der ganzen Oberseite."""
    b, h = .0102, .0216; f = rrecht(-b, -h, b, h, .0034, 3); H = lambda x, y: .0052 + .0026 * (y / h) ** 2 - .0006 * (x / b) ** 2 - .0012 * np.cos(np.clip(y / h, -1, 1) * np.pi); n = kissen('tastenbild', f, H, 0, -.0075, .0016, .0062, 2)
    a, c, d, e = TA.zelle(name); k = drehe('x', kipp); n = n.kopie(k) if kipp else n; return n.uv(lambda P, N: np.c_[a + (np.clip(P[:, 0] / b, -1, 1) * .5 + .5) * (d - a), c + (.5 - np.clip(P[:, 1] / h, -1, 1) * .5) * (e - c)], ['tastenbild'])


def rundtaster(name='', rot=False):
    """Runder Taster mit schwarzem Kragen; rot = Türtaster mit beleuchteter Kappe."""
    n = Netz(); n.dreh('schalterrahmen', [(.0178, -.001), (.0178, .0016), (.0168, .0028), (.0152, .0030), (.0142, .0022), (.0138, -.001)], n=30)
    if rot: n.dreh('taster_rot', [(.0128, -.001), (.0128, .0062), (.0120, .0076), (.0105, .0080)], n=28); TA.scheibe(n, 'taster_rot_bild', name, .0107, .0080)
    else: n.dreh('pult_dunkel', [(.0139, .0016), (.0139, .0022), (.0125, .0024), (0, .0024)], n=28)
    return n


def duese():
    """Runde Luftdüse: glänzender Ring, dunkler Topf, Kugel mit breitem Steg zum Verstellen."""
    n = Netz(); n.dreh('duese', [(.0420, -.012), (.0420, .0045), (.0405, .0072), (.0375, .0080), (.0352, .0064), (.0340, .002), (.0335, -.020)], n=44, winkel=40); n.dreh('dunkel', [(.0336, -.019), (0, -.021)], n=28)
    for s, w in ((1, 10), (-1, -14)):
        f = Polygon([(x, y) for x, y in kreis(0, 0, .0318, 40).exterior.coords]).intersection(sbox(-.04, .0035, .04, .05) if s > 0 else sbox(-.04, -.05, .04, -.0070)); n.anhang(kissen('pult_dunkel', f.buffer(-.0012).buffer(.0012), lambda x, y: .004 - 3.2 * (x * x + y * y), 0, -.0035, .0014, .0075, 2), drehe('x', w))
    f = rundeck([(-.0325, -.0022), (.0325, -.0022), (.0300, .0070), (-.0300, .0070)], .003); n.anhang(kissen('pult', f, lambda x, y: .0070 - 2.2 * x * x, 0, -.006, .0016, .008, 2), drehe('x', 4)); return n


def lichtschalter():
    """Feste Scheibe mit Zeichen; der Griff ist ein eigenes Teil."""
    n = Netz(); n.dreh('schalterrahmen', [(.0340, -.006), (.0340, .0020), (.0325, .0034), (.0300, .0036)], n=44); TA.scheibe(n, 'tastenbild', 'lichtschalter', .0302, .0036); return n
def lichtgriff(): n = Netz(); n.dreh('schalterrahmen', [(.0165, .0030), (.0160, .0085), (.0150, .0096), (0, .0100)], n=32); n += kissen('schalterrahmen', rundeck([(-.0042, -.0160), (.0042, -.0160), (.0034, .0162), (-.0034, .0162)], .0022), lambda x, y: .0195 + 0 * x, 0, -.012, .0016, .005, 2); n.prisma('schriftweiss', rrecht(-.0007, .002, .0007, .0145, .0004), .0193, .0198, 0, unten=False); return n


def fahrstufe(k):
    """Taste D, N oder R."""
    b, h = .0086, .0112; n = kissen('tastenbild', rrecht(-b, -h, b, h, .0016, 3), lambda x, y: .0060 + .0012 * (y / h) ** 2, 0, -.009, .0010, .006, 2); a, c, d, e = TA.zelle('gang_' + k); return n.uv(lambda P, N: np.c_[a + (np.clip(P[:, 0] / b, -1, 1) * .5 + .5) * (d - a), c + (.5 - np.clip(P[:, 1] / h, -1, 1) * .5) * (e - c)], ['tastenbild'])


# ---------------------------------------------------------------- Kombiinstrument
K0, K1 = TA.FELD[:2], TA.FELD[2:]
def kombi():
    """Anzeigefläche mit gedruckten Zifferblättern, dunkler Saum bis zum Ausschnitt."""
    n = Netz(); f = rundeck(FENSTER, .012, 5).buffer(.0045); n.platte('kombi', f, .0006, PK, uv=lambda p: np.c_[(p[:, 0] - K0[0]) / (K1[0] - K0[0]), (K1[1] - p[:, 1]) / (K1[1] - K0[1])])
    n.prisma('pult_dunkel', rundeck([(-.0477, -.0600), (.0563, -.0600), (.0563, -.0505), (-.0477, -.0505)], .0044), .0006, .0036, .0010, PK, unten=False); n.platte('schriftweiss', kreis(.0500, -.0553, .0021, 14).difference(sbox(.0500, -.07, .06, -.04)), .0038, PK); return n


def zeiger(l, b=.0022):
    """Zeiger im Ursprung nach +x; die Kappe sitzt auf der Achse."""
    n = Netz(); n.prisma('zeiger', rundeck([(.006, -b / 2), (l, -b * .32), (l, b * .32), (.006, b / 2)], .0004), .0052, .0066, .0003); n.dreh('schalterrahmen', [(.0092, .0010), (.0090, .0072), (.0078, .0086), (0, .0090)], n=26); return n


# ---------------------------------------------------------------- Liste aller Bedienteile
# (Name, Feld, x, y, Bild, Auslöser)
REIHE_R = [(i - 4) * WB for i in range(9)]; REIHE_O = [(i - 3.5) * WB for i in range(8)]; REIHE_B = ([(i - .5) * WB for i in range(3)], [.0263 + (i - .5) * WB for i in range(3)])
WIPPEN = [(f'R{i + 1}', 'PR', x, 0., b, k) for i, (x, b, k) in enumerate(zip(REIHE_R, ('haltebremse', 'heben', 'absenken', '', 'warnblink', 'fluegel', '', 'kinderwagen', ''), ('cp_haltebremse', 'cp_heben', 'cp_kneeling', None, 'cp_warnblink', 'cp_fluegel', None, 'cp_kinderwagen', None)))] + \
         [(f'O{i + 1}', 'PO', x, 0., b, k) for i, (x, b, k) in enumerate(zip(REIHE_O, ('', 'spurweite', '', '', '', '', '', 'rollo'), (None, 'cp_asr', None, None, None, None, None, 'cp_rollo')))] + \
         [(f'B{i + 1}', 'PB', x, 0., b, k) for i, (x, b, k) in enumerate(zip(REIHE_B[0], ('scheibe', 'fahrerlicht', 'innenlicht'), ('cp_scheibenheizung', 'cp_fahrerlicht', 'cp_innenlicht')))] + \
         [(f'B{i + 4}', 'PB', x, .0567, b, k) for i, (x, b, k) in enumerate(zip(REIHE_B[1], ('', 'nebel', 'spiegel'), (None, 'cp_nebel', 'cp_spiegelheizung')))]
TASTER = [('Tuer0', -.0550, '', None), ('Tuer1', -.0130, 'tuer1', 'cp_tuer1'), ('Tuer2', .0291, 'tuer2', 'cp_tuer2'), ('Tuer3', .0712, '', None)]; TY = -.0462
STUFEN = [('D', .0010, 'cp_gang_d'), ('N', .0198, 'cp_gang_n'), ('R', .0386, 'cp_gang_r')]
FELDER = dict(PR=PR, PO=PO, PB=PB, PL=PL, PK=PK, PD=PD)


def schalter_fest():
    """Rahmen, blinde Tasten, Düsen, Mulde mit Anzeige."""
    n = Netz(); rahmen_wippen(n, PR, REIHE_R); rahmen_wippen(n, PO, REIHE_O); rahmen_wippen(n, PB, REIHE_B[0]); rahmen_wippen(n, PB, REIHE_B[1], .0567)
    for _, f, x, y, b, k in WIPPEN:
        if k is None: n.anhang(wippe(b), auf(FELDER[f], x, y))
    for _, x, b, k in TASTER:
        if k is None: n.anhang(rundtaster(), auf(PR, x, TY))
    n.anhang(duese(), auf(PO, *DUESE_R, .002)); n.anhang(duese(), auf(PL, *DUESE_L, .002)); n.anhang(lichtschalter(), auf(PL))
    n.platte('dunkel', rundeck(PILLE_I, .0135, 6).buffer(.002), -.0040, PD); n.prisma('fahrerschwarz', rrecht(-.0700, -.0118, -.0120, .0118, .003), -.004, .0010, .0006, PD); n.prisma('schalterrahmen', rrecht(-.0095, -.0125, .0490, .0125, .002), -.004, .0005, .0005, PD); return n


def teile():
    """[(Name, Netz, Lage)] für das Prüfbild; bau.py setzt dieselben Teile mit Bewegung und Auslöser ein."""
    L = [('pult', _koerper(), None), ('haube', haube(), None), ('unterteil', unterteil(), None), ('schalter', schalter_fest(), None), ('kombi', kombi(), None)]
    L += [('wippe_' + a, wippe(b), auf(FELDER[f], x, y)) for a, f, x, y, b, k in WIPPEN if k]; L += [('taster_' + a, rundtaster(b, True), auf(PR, x, TY)) for a, x, b, k in TASTER if k]; L += [('stufe_' + a, fahrstufe(a), auf(PD, x, 0)) for a, x, k in STUFEN]
    t = Netz(); x0, y0, x1, y1 = TA.TFT; t.platte('bild_tft', sbox(x0, y0, x1, y1), .0012, PK, uv=lambda p: np.c_[(p[:, 0] - x0) / (x1 - x0), (y1 - p[:, 1]) / (y1 - y0)]); L.append(('tft', t, None))
    L += [('lichtgriff', lichtgriff(), auf(PL)), ('nadel_v', zeiger(.0365), auf(PK, *TA.TACHO) @ drehe('z', TA.W_V(0))), ('nadel_n', zeiger(.0385), auf(PK, *TA.DREH) @ drehe('z', TA.W_N(0)))]; return L
