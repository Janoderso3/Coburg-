"""Alle bedienbaren Tasten, Schalter und Hebel. Jede Taste ist ein eigenes Teil mit Klick-Auslöser cp_<name>, bewegt sich beim Drücken
(Variable Taste_<name>) und trägt ein Symbol. Unsichtbare Klickflächen (Stoff 'klick') machen Hebel, Bildschirme und Griffe bedienbar."""
import numpy as np
from shapely.geometry import Polygon, Point, box
from shapely import affinity
from netz import *
import cockpit as C, innen as I, ivu as V, anzeigen as Z
from symbole import zelle_uv
from bau import Teil

A = np.asarray


def zeichen(sym, x, y, g, m, h=.0002, mat='symbol'):
    """Symbol g × g an (x, y) in der Ebene m, h über der Fläche."""
    u0, v0, u1, v1 = zelle_uv(sym); return Netz().platte(mat, box(x - g / 2, y - g / 2, x + g / 2, y + g / 2), h, mx=m, uv=lambda q: np.c_[u0 + (u1 - u0) * ((q[:, 0] - x) / g + .5), v0 + (v1 - v0) * (.5 - (q[:, 1] - y) / g)])


class Tasten:
    def __init__(s): s.T = []; s.symbole = {}; s.namen = []

    def sym(s, gruppe, sym, x, y, g, m, h):
        s.symbole.setdefault(gruppe, Netz()).anhang(zeichen(sym, x, y, g, m, h))

    def teil(s, name, netz, ausloeser=None, anim=(), eltern=None, sichtbar=None, sicht=2, zusatz=None):
        t = Teil(name, netz, sicht, eltern, anim, sichtbar, ausloeser, zusatz=zusatz); s.T.append(t); return t

    def taste(s, name, form, m, h=.0015, mat='c_mitte', sym=None, sg=.011, so=(0, 0), druck=.0012, gruppe='brett', eltern=None, led=None, fase=.0008, tief=.004, klick=None, sh=None):
        """Druckknopf: Umriss in der Ebene m. led = (dx, dy, Variable, Stoff)."""
        c = A(form.centroid.coords[0]); n = Netz().prisma(mat, form, -tief, h, fase, mx=m, unten=False, stufen=2); s.namen.append(name); k = klick or 'cp_' + name; w = m[:3, 2]
        t = s.teil('t_' + name, n, k, [dict(art='trans', achse=tuple(-w), var='Taste_' + name, faktor=druck)], eltern)
        if sym: s.sym(gruppe, sym, c[0] + so[0], c[1] + so[1], sg, m, (h if sh is None else sh) + .0002)
        if led: s.lampe(name, c[0] + led[0], c[1] + led[1], m, h + .0003, led[2], led[3] if len(led) > 3 else 'licht_o', eltern)
        return t

    def lampe(s, name, x, y, m, h, var, mat='licht_o', eltern=None, b=.0032, l=.0011):
        s.teil('led_' + name, Netz().platte(mat, rrecht(x - b, y - l, x + b, y + l, .0004), h, mx=m), None, (), eltern, (var, 1))

    def klick(s, name, netz, ausloeser=None, eltern=None, sicht=2):
        """Unsichtbare Klickfläche."""
        s.teil('k_' + name, netz.umbenannt(**{m: 'klick' for m in netz.mats}), ausloeser or 'cp_' + name, (), eltern, None, sicht)

    def feld(s, name, x0, y0, x1, y1, m, h, ausloeser=None, eltern=None):
        s.klick(name, Netz().platte('klick', box(x0, y0, x1, y1), h, mx=m), ausloeser, eltern)


def brett(t):
    PL, FR = C.PL, C.FR
    # Startknopf
    f = Point(-.288, 1.003).buffer(.0190, 20); t.taste('start', f, PL, .0062, 'i_glanz', 'start', .027, fase=.0012, druck=.002, tief=0, led=None); t.teil('startring', Netz().prisma('i_chrom', C.ring(Point(-.288, 1.003).buffer(.0212, 24), .0022), .002, .0062, .0008, mx=PL, unten=False))
    # Lichtdrehschalter: Drehknopf mit Griffsteg, Symbole im Bogen
    m = PL @ verschiebe(-.604, .984, 0); n = Netz(); n.dreh('i_schwarz', [(.0215, .004), (.0205, .0125), (.0190, .0145), (0, .0150)], n=40, mx=m, winkel=40); n.dreh('i_chrom', [(.0232, .0040), (.0232, .0060), (.0215, .0066)], n=40, mx=m, winkel=40); n.prisma('c_mitte', rrecht(-.0042, -.0185, .0042, .0185, .004), .013, .0225, .0015, mx=m); n.prisma('symbol_w', rrecht(-.0006, .008, .0006, .0175, .0005), .0220, .0227, 0, mx=m, unten=False)
    o = tuple(m[:3, 3]); t.teil('t_licht', n, 'cp_licht', [dict(art='rot', ort=o, achse=tuple(m[:3, 2]), var='Lichtschalter_Dreh', faktor=-1)]); t.namen.append('licht')
    for w, sy in ((140, 'l_aus'), (107, 'l_auto'), (73, 'l_stand'), (40, 'l_abblend')): a = np.radians(w); t.sym('brett', sy, -.604 + .0282 * np.cos(a), .984 + .0282 * np.sin(a), .0098, PL, .0042)
    t.taste('parkbremse', rrecht(-.695, .990, -.645, 1.017, .003), PL, .0055, sym='parkbremse', sg=.018, druck=.0018, led=(.019, 0, 'Park_LED', 'licht_r2')); t.taste('nebel_h', rrecht(-.695, .960, -.645, .986, .003), PL, .0055, sym='nebel_h', sg=.017, druck=.0018, led=(.019, 0, 'Licht_Nebel'))
    # Leiste unter dem Bildschirm
    m = FR(.9775); 
    for n_, sy, x, z, led in (('eco', 'eco', -.0935, 1.0985, 'Eco_An'), ('assist', 'assist', -.0600, 1.0985, 'Assist_An'), ('kamera', 'kamera', -.0935, 1.0855, 'Kamera_Taste_LED'), ('home', 'home', -.0600, 1.0855, None), ('stumm', 'stumm', .0600, 1.0985, 'Radio_Stumm'), ('fahrzeug', 'fahrzeug', .0935, 1.0985, None), ('vol_minus', 'leiser', .0600, 1.0855, None), ('vol_plus', 'lauter', .0935, 1.0855, None)):
        t.taste(n_, rrecht(x - .0158, z - .0060, x + .0158, z + .0060, .0016), m, .0012, 'c_mitte', sy, .0098, led=(.0110, 0, led, 'licht_o') if led else None, druck=.0010)
    f = rrecht(-.0340, 1.0800, .0340, 1.1040, .0040); t.teil('warnrahmen', Netz().prisma('i_chrom', C.ring(f, .0016), -.002, .0018, .0006, mx=m, unten=False)); t.taste('warnblink', f.buffer(-.0018), m, .0014, 'i_glanz', 'warnblink', .0185, druck=.0012); t.lampe('warnblink', .0205, 1.092, m, .0018, 'Licht_Warn', 'licht_r2')
    # Klimaleiste: Kippschalter außen, Tastfelder innen
    m = FR(.975)
    for s, n_ in ((-1, 'temp_l'), (1, 'temp_r')):
        x = s * .1290; n = Netz(); f = rrecht(x - .0165, .9655, x + .0165, 1.0085, .006); t.teil('kipp_rahmen_' + n_, Netz().prisma('i_schwarz', f, -.008, -.004, 0, mx=m))
        for q, zz, su, sy in (('plus', .9985, 1, 'plus'), ('minus', .9755, -1, 'minus')):
            g = f.buffer(-.0014).intersection(box(-1, .9875 if su > 0 else 0, 1, 2 if su > 0 else .9865)); t.taste(n_ + '_' + q, g, m, .0040, 'i_chrom', None, tief=.006, druck=.0022, fase=.0010); t.symbole['brett'].anhang(zeichen('minus' if su < 0 else 'plus', x, zz, .0125, m, .0045, 'symbol_d'))
    x = np.linspace(-.0950, .0950, 9)
    for i, (n_, sy, led) in enumerate((('ac', 'ac', 'Klima_AC'), ('auto', 'auto', 'Klima_Auto'), ('luefter_minus', 'luefter_minus', None), ('luefter_plus', 'luefter_plus', None), ('luft', 'luft', None), ('front', 'front', 'Klima_Front'), ('heck', 'heck', 'Klima_Heck'), ('umluft', 'umluft', 'Klima_Umluft'), ('sitz_l', 'sitzheizung', 'Sitzheizung_L'))):
        t.taste(n_, rrecht(x[i] - .0108, .9665, x[i] + .0108, 1.0075, .002), m, -.0048, 'i_glanz', sy, .0145, so=(0, .002), druck=.0006, tief=.001, fase=.0003, led=(0, -.0145, led) if led else None)
    # Schaltfeld für den Linienverkehr unten an der Konsole
    m = FR(.990); t.teil('linienfeld', Netz().prisma('i_schwarz', rrecht(-.100, .706, .100, .762, .006), -.002, .0035, .0015, mx=m))
    for x_, n_, sy, led in ((-.075, 'schiebetuer', 'schiebetuer', ('Tuer_LED', 'licht_g')), (-.025, 'verriegeln', 'zu', ('Verriegelt', 'licht_r2')), (.025, 'innenlicht', 'innenlicht', ('Innenlicht_An', 'licht_g')), (.075, 'heckklappe', 'heckklappe', ('Heck_LED', 'licht_o'))):
        t.taste(n_, rrecht(x_ - .0215, .711, x_ + .0215, .757, .004), m, .0085, 'c_mitte', sy, .0270, so=(0, .0035), druck=.0022, led=(0, -.0165) + led, fase=.0015)
    # Bildschirm-Raster 8 × 6
    for j in range(6):
        for i in range(8): x0, y1 = -.12175 + i * .2435 / 8, .04565 - j * .0913 / 6; t.feld(f'mb_{j}{i}', x0, y1 - .0913 / 6, x0 + .2435 / 8, y1, C.BS, .0012)
    # Handschuhfach und Sonnenblenden
    n, o = C.handschuhfach(); t.teil('handschuhfach', n, 'cp_handschuhfach', [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Handschuhfach', faktor=62)]); t.teil('handschuhkasten', C.handschuhkasten())
    for s, q in ((-1, 'l'), (1, 'r')): n, o = C.sonnenblende(s); t.teil('blende_' + q, n, 'cp_blende_' + q, [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Blende_' + q.upper(), faktor=78)])


def lenkrad(t):
    """Teile, die mit dem Lenkrad drehen (Eltern 'lenkrad'), und die Hebel dahinter."""
    m = C.LRM; dreh = [dict(art='rot', ort=tuple(C.LRO), achse=tuple(C.LR_ACHSE), var='Lenkrad', faktor=1)]; t.teil('lenkrad', C.lenkrad().kopie(m), None, dreh)
    for s, q in ((1, 'plus'), (-1, 'minus')): n = C.paddel(s); t.teil('paddel_' + q, n, 'cp_gang_' + q, [dict(art='trans', achse=tuple(C.LR_ACHSE), var='Paddel_' + q.capitalize(), faktor=.005)], 'lenkrad')
    n = Netz().dreh('klick', [(.066, .020), (.052, .029), (0, .030)], n=24, mx=m, winkel=60); t.klick('hupe', n, 'cp_hupe', 'lenkrad')
    for x, y, b, n_, sy, g in ((-.142, .021, .020, 'tempo_ein', 'tempo', .013), (-.110, .021, .022, 'tempo_set_plus', 'set_plus', .021), (-.1430, .0035, .020, 'limiter', 'limit', .013), (-.110, .0035, .022, 'tempo_set_minus', 'set_minus', .021), (-.080, .021, .018, 'tempo_res', 'res', .014), (-.080, .0035, .018, 'seite_links', 'links', .011), (-.088, -.0125, .020, 'seite_rechts', 'rechts', .011),
                               (.142, .021, .020, 'lr_vol_plus', 'lauter', .013), (.110, .021, .022, 'mb_home', 'home', .013), (.1430, .0035, .020, 'lr_vol_minus', 'leiser', .013), (.110, .0035, .022, 'mb_zurueck', 'zurueck', .013), (.080, .021, .018, 'telefon', 'telefon', .013), (.080, .0035, .018, 'lr_stumm', 'stumm', .013), (.088, -.0125, .020, 'ansage', 'halt', .015)):
        t.taste(n_, rrecht(x - b * .62, y - .0078, x + b * .62, y + .0078, .002), m, .0050, 'i_glanz', sy, g, gruppe='lenkrad', eltern='lenkrad', druck=.0008, tief=.001, fase=.0004)
    # Kombihebel links: Blinker oben/unten, Fernlicht, Lichthupe, Wischerring, Waschtaste
    n, o = C.hebel_links(); w = tuple(C.LR_ACHSE); t.teil('hebel_achse', Netz().quader('i_schwarz', (.004, .004, .004), tuple(o)), None, [dict(art='rot', ort=tuple(o), achse=w, var='Hebel_L_Hoch', faktor=-9)]); t.teil('hebel_l', n, None, [dict(art='rot', ort=tuple(o), achse=tuple(C.LRM[:3, 1]), var='Hebel_L_Vor', faktor=7)], 'hebel_achse'); hz = lambda s_, x0, x1, z0, z1, y0=.030, y1=.075: Netz().quader_mm('klick', (x0, z0, -y1), (x1, z1, -y0), 0, C.LRM @ np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]))
    q = lambda a, b, z0, z1: (lambda P: P)(Netz().quader_mm('klick', (min(a, b), z0, -.082), (max(a, b), z1, -.036), 0, C.LRM))
    t.klick('blinker_r', q(-.100, -.158, .052, .078), 'cp_blinker_r', 'hebel_l'); t.klick('blinker_l', q(-.100, -.158, .026, .0515), 'cp_blinker_l', 'hebel_l'); t.klick('fernlicht', q(-.066, -.098, .046, .072), 'cp_fernlicht', 'hebel_l'); t.klick('lichthupe', q(-.066, -.098, .020, .0455), 'cp_lichthupe', 'hebel_l'); t.klick('wischer', q(-.160, -.186, .040, .092), 'cp_wischer', 'hebel_l'); t.klick('waschen', q(-.1865, -.205, .046, .086), 'cp_waschen', 'hebel_l')
    # DIRECT SELECT rechts: hoch R, runter D, Mitte N, Knopf P
    n, o = C.hebel_rechts(); t.teil('hebel_r', n, None, [dict(art='rot', ort=tuple(o), achse=w, var='Hebel_R_Hoch', faktor=8)]); t.klick('gang_r', q(.100, .176, .052, .080), 'cp_gang_r', 'hebel_r'); t.klick('gang_d', q(.100, .176, .024, .0515), 'cp_gang_d', 'hebel_r'); t.klick('gang_n', q(.064, .098, .026, .070), 'cp_gang_n', 'hebel_r'); t.klick('gang_p', q(.1765, .200, .040, .088), 'cp_gang_p', 'hebel_r')
    t.teil('lenksaeule', C.lenksaeule()); n, o = C.pedal_bremse(); t.teil('pedal_bremse', n, None, [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Brake', faktor=11)]); n, o = C.pedal_gas(); t.teil('pedal_gas', n, None, [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Throttle', faktor=13)])


KONTROLLE = [('k_blink_l', 'Kontr_Blink_L', -.0520, .0600, .0125), ('k_blink_r', 'Kontr_Blink_R', .0520, .0600, .0125), ('k_abblend', 'Kontr_Abblend', -.0890, .0610, .0095), ('k_fern', 'Kontr_Fern', -.0745, .0660, .0095), ('k_stand', 'Kontr_Stand', -.1035, .0560, .0095), ('k_nebel', 'Kontr_Nebel', -.1175, .0480, .0095),
             ('k_gurt', 'Kontr_Gurt', .0745, .0660, .0095), ('k_tuer', 'Kontr_Tuer', .0890, .0610, .0095), ('k_park', 'Kontr_Park', .1035, .0560, .0095), ('k_bremse', 'Kontr_Bremse', .1175, .0480, .0095), ('k_motor', 'Kontr_Motor', -.0240, .0800, .0090), ('k_batterie', 'Kontr_Batterie', -.0120, .0800, .0090), ('k_oel', 'Kontr_Oel', 0, .0800, .0090), ('k_abs', 'Kontr_ABS', .0120, .0800, .0090), ('k_esp', 'Kontr_ESP', .0240, .0800, .0090),
             ('k_airbag', 'Kontr_Airbag', -.0240, .0905, .0090), ('k_glueh', 'Kontr_Glueh', -.0120, .0905, .0090), ('k_tank', 'Kontr_Tank', 0, .0905, .0090), ('k_adblue', 'Kontr_AdBlue', .0120, .0905, .0090), ('k_halt', 'Kontr_Halt', .0240, .0905, .0090), ('k_tempo', 'Kontr_Tempo', -.0420, -.0480, .0100), ('k_hold', 'Kontr_Hold', .0420, -.0480, .0110), ('k_eco', 'Kontr_Eco', .0430, .0455, .0090)]


def instrumente(t):
    KP = C.KP; t.teil('kombi', C.kombi())
    for x, v, w0, w1, q in ((-C.TACHO_X, 'Anz_Tempo', Z.V_W0, Z.V_W1, 'tacho'), (C.TACHO_X, 'Anz_Drehzahl', Z.N_W0, Z.N_W1, 'drehzahl')):
        n, m = C.zeiger(x); t.teil('zeiger_' + q, n.kopie(m @ drehe('z', w0) @ np.linalg.inv(m)), None, [dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var=v, faktor=w1 - w0)])
    for x, v, q in ((-C.TACHO_X, 'Anz_Tank', 'tank'), (C.TACHO_X, 'Anz_Wasser', 'wasser')):
        m = KP @ verschiebe(x, C.TACHO_Z - .0385, 0); n = Netz().prisma('zeiger', Polygon([(-.004, -.0010), (.0165, -.0004), (.0165, .0004), (-.004, .0010)]), .0022, .0030, 0, mx=m @ drehe('z', Z.KLEIN_W0)); n.zylinder('i_schwarz', (0, 0, .0005), (0, 0, .0042), .0042, n=16, fase=.0006, mx=m); t.teil('zeiger_' + q, n, None, [dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var=v, faktor=Z.KLEIN_W1 - Z.KLEIN_W0)])
    for sy, var, x, y, g in KONTROLLE: t.teil('kontr_' + sy[2:], zeichen(sy, x, y, g, KP, .0024 if abs(x) < .04 and y > .07 else .0010, 'symbol_an'), None, (), None, (var, 1))
    for i in range(7): t.teil(f'tft_{i}', C.tft(), sichtbar=('TFT_Seite', i), zusatz=dict(seite=i))


def dach(t):
    m = C.DK; t.teil('dachkonsole', C.dachkonsole())
    for (q, s_), n in zip((('licht_fahrer', 1), ('licht_beifahrer', -1)), C.leselampen()): t.teil('leselampe_' + q[6:], n); g = n.kopie(verschiebe(*(m[:3, 2] * .0004))).umbenannt(lampenglas_i='licht_w'); t.teil('leselampe_an_' + q[6:], g, None, (), None, ('Lese_L' if s_ > 0 else 'Lese_R', 1))
    b = [('licht_fahrer', 'lese', .050, .018, None), ('licht_innen', 'innenlicht', .0165, .018, 'Innenlicht_An'), ('licht_tuer', 'tuerlicht', -.0165, .018, 'Licht_Tuerkontakt'), ('licht_beifahrer', 'lese', -.050, .018, None), ('dach_schiebetuer', 'schiebetuer', .046, -.024, 'Tuer_LED'), ('sos', 'sos', 0, -.024, 'SOS_An'), ('dach_verriegeln', 'zu', -.046, -.024, 'Verriegelt')]
    for n_, sy, x, y, led in b: t.taste(n_, rrecht(x - .0152 - (.004 if y < 0 else 0), y - .0145, x + .0152 + (.004 if y < 0 else 0), y + .0145, .003), m, .0195, 'i_schwarz', sy, .0165, so=(0, .001), gruppe='dach', druck=.0012, led=(0, -.0118, led, 'licht_g') if led else None)
    # Innenlicht hinten: zwei Leuchten im Himmel
    for i, y in enumerate((-.55, -1.70)): k = rahmen((0, y, 1.6985), (1, 0, 0), (0, -1, 0)); t.teil(f'innenleuchte_{i}', Netz().prisma('i_hell', rrecht(-.110, -.040, .110, .040, .012), -.01, .010, .004, mx=k).prisma('lampenglas_i', rrecht(-.095, -.028, .095, .028, .008), .008, .0125, .002, mx=k)); t.teil(f'innenleuchte_an_{i}', Netz().platte('licht_w', rrecht(-.092, -.025, .092, .025, .007), .0130, mx=k), None, (), None, ('Leuchte_Hinten', 1))
    # Anzeige „Wagen hält“ und Haltewunschtasten
    k = rahmen((.0, .235, 1.655), (-1, 0, 0), (0, -.10, .995)); t.teil('haltanzeige', Netz().prisma('i_schwarz', rrecht(-.105, -.024, .105, .024, .005), -.020, 0, .003, mx=k)); t.teil('haltanzeige_an', Netz().platte('halttext', box(-.096, -.018, .096, .018), .0006, mx=k, uv=lambda q: np.c_[(q[:, 0] + .096) / .192, (.018 - q[:, 1]) / .036]), None, (), None, ('Haltewunsch', 1))
    for i, (y, z) in enumerate(((.165, 1.06), (-1.075, 1.12))):
        for s, q in ((1, 'r'), (-1, 'l')):
            x = float(I.innenwand(y, z)) - .004; k = rahmen((s * x, y, z), (0, -s, 0), (0, 0, 1)); t.teil(f'haltetaste_{i}{q}', Netz().prisma('i_gelb', rrecht(-.022, -.034, .022, .034, .008), -.01, .012, .004, mx=k)); f = Point(0, .004).buffer(.0140, 14); t.taste(f'halt_{i}{q}', f, k, .0165, 'i_rot', 'halt', .0205, gruppe='raum', druck=.0025, tief=0, fase=.0015)


def tuer(t):
    """Schalterinsel in der Fahrertür und Klickflächen der Griffe."""
    r = I.schalterinsel(); o = r[:3, 3] * [-1, 1, 1]; m = rahmen(o, (1, 0, 0), (0, 1, 0)); f = rundeck([(-.030, -.170), (.034, -.170), (.034, .100), (-.022, .100)], [.014, .014, .012, .018]); t.teil('insel', Netz().prisma('i_schwarz', f, -.030, .004, .003, mx=m, stufen=2), None, (), 'tuer_l'); kw = dict(gruppe='tuer', eltern='tuer_l')
    for x, q in ((-.0125, 'l'), (.0175, 'r')):          # Fensterheber: vorn öffnen, hinten schließen
        for y, w, sy in ((-.1105, 'auf', None), (-.1345, 'zu', None)): t.taste(f'fenster_{q}_{w}', rrecht(x - .0118, y - .0112, x + .0118, y + .0112, .003), m, .0095 if w == 'auf' else .0125, 'c_mitte', 'fenster' if w == 'auf' else None, .0125, druck=.0020, fase=.0015, **kw)
    k = Point(.002, -.052); t.teil('spiegelfeld', Netz().prisma('c_mitte', k.buffer(.0245, 20), .002, .0062, .0012, mx=m), None, (), 'tuer_l')
    for w, sy, q in ((90, 'auf_p', 'auf'), (270, 'ab_p', 'ab'), (180, 'li_p', 'li'), (0, 're_p', 're')):
        a = np.radians(w); g = k.buffer(.0225, 20).difference(k.buffer(.0055)).intersection(Polygon([k.coords[0]] + [(k.x + .05 * np.cos(a + d), k.y + .05 * np.sin(a + d)) for d in (-.76, 0, .76)])); t.taste('spiegel_' + q, g, m, .0072, 'c_mitte', None, druck=.0012, fase=.0006, tief=.002, **kw); t.sym('tuer', sy, k.x + .0145 * np.cos(a), k.y + .0145 * np.sin(a), .0080, m, .0075)
    for x, y, q, sy, led in ((-.0140, -.012, 'spiegel_l', 'spiegel', 'Spiegelwahl_L'), (.0180, -.012, 'spiegel_r', 'spiegel', 'Spiegelwahl_R'), (.002, .014, 'spiegel_klappen', 'spiegel_klapp', None), (-.0115, .044, 'zv_zu', 'zu', 'Verriegelt'), (.0170, .044, 'zv_auf', 'auf', None), (.002, .076, 'tuer_heckklappe', 'heckklappe', 'Heck_LED')): b = .0118 if x != .002 else .0170; t.taste(q, rrecht(x - b, y - .0105, x + b, y + .0105, .003), m, .0085, 'c_mitte', sy, .0130, so=(0, .0012), druck=.0016, fase=.0012, led=(0, -.0078, led, 'licht_o') if led else None, **kw)
    # Griffe: innen und außen
    gr = Netz().quader('klick', (.05, .20, .07), (0, 0, 0)); x = float(I._tw(.70, .935)) - .01
    for s, q in ((1, 'r'), (-1, 'l')): t.klick('griff_' + q, gr.kopie(verschiebe(s * x, .70, .935)), 'cp_tuer_f' + q, 'tuer_' + q); t.klick('aussen_' + q, Netz().quader('klick', (.07, .26, .08), (s * .955, .38, 1.027)), 'cp_tuer_f' + q, 'tuer_' + q, 1)
    t.klick('griff_schiebe', Netz().quader('klick', (.06, .15, .07), (float(I.innenwand(-.04, .955)) - .02, -.04, .955)), 'cp_schiebetuer_griff', 'schiebetuer'); t.klick('aussen_schiebe', Netz().quader('klick', (.07, .26, .08), (.96, -.055, 1.040)), 'cp_schiebetuer_griff', 'schiebetuer', 1); t.klick('griff_heck', Netz().quader('klick', (.50, .08, .12), (0, -2.66, .72)), 'cp_heckklappe_griff', 'heckklappe', 1); t.klick('griff_haube', Netz().quader('klick', (.60, .14, .10), (0, 2.52, .93)), 'cp_haube', 'haube', 1)


def geraet(t):
    """Fahrscheindrucker und Zielanzeige."""
    M = V.IM; t.teil('ivu_geraet', V.gehaeuse().kopie(M)); t.teil('ivu_halter', V.halter()); [t.teil(f'ivu_schirm_{i}', V.schirm().kopie(M), sichtbar=('IVU_Seite', i), zusatz=dict(seite=i)) for i in range(7)]; t.teil('ivu_kunde', V.kundenanzeige().kopie(M), sichtbar=('IVU_An', 1)); w = tuple(M[:3, 2]); t.teil('fahrschein', V.fahrschein().kopie(M @ verschiebe(0, 0, -.072)), 'cp_fahrschein', [dict(art='trans', achse=w, var='IVU_Papier', faktor=.072)], None, ('IVU_Papier_Da', 1)); S = M @ V.SM
    for j in range(6):
        for i in range(8): x0, y1 = -.1085 + i * .217 / 8, .0700 - j * .136 / 6; t.feld(f'ivu_{j}{i}', x0, y1 - .136 / 6, x0 + .217 / 8, y1, S, .0190)
    t.teil('zielkasten', V.zielanzeige(), None, (), None, None, 7)


EBENE = dict(tft=(lambda: C.KP, -.0380, .0725, .0760, .110, .0008), mbux=(lambda: C.BS, -.12175, .04565, .2435, .0913, 0.), ivu=(lambda: V.IM @ V.SM, -.1085, .0700, .217, .136, .0170), kunde=(lambda: V.IM @ rahmen((.118, .232, V.H + .004), (0, 1, 0), (-.94, 0, .34)), -.037, .028, .074, .050, .0088))


def textfelder():
    """Ebene Flächen der Textfelder: Liste (Name, Netz, Textvariable, Schrift, (Breite, Höhe) der Textur, Ausrichtung, Farbe, Sichtbarkeit)."""
    L = []; SCHRIFT = {'sans': (32, 'Vito_Sans_32'), 'zahl': (120, 'Vito_Zahl_120')}
    for i, (d, var, x, y, sch, h, al, b, farbe, si) in enumerate(Z.TEXTE):
        m, u0, v0, B, H, hoch = EBENE[d]; m = m(); W, Hh = Z.SEITE[d]; px, name = SCHRIFT[sch]; k = h / px * (.92 if sch == 'zahl' else 1.18); tb = 2 ** int(np.ceil(np.log2(b / k))); th = px if px in (32, 64, 128) else 128; bh = th * k; x0 = x if al == 'l' else x - b if al == 'r' else x - b / 2; ab = {'l': 0, 'm': (tb - b / k) / 2, 'r': tb - b / k}[al]      # Text steht links, mittig oder rechts in der Textur
        f = box(x0, y - bh / 2, x0 + b, y + bh / 2); X_ = lambda p: (p[:, 0] - u0) / B * W; g = Netz().platte('text', box(u0 + x0 / W * B, v0 - (y + bh / 2) / Hh * H, u0 + (x0 + b) / W * B, v0 - (y - bh / 2) / Hh * H), hoch + .0006, mx=m, uv=(lambda p, u0=u0, v0=v0, B=B, H=H, W=W, Hh=Hh, x0=x0, y=y, k=k, tb=tb, th=th, bh=bh, ab=ab: np.c_[(((p[:, 0] - u0) / B * W - x0) / k + ab) / tb, ((v0 - p[:, 1]) / H * Hh - (y - bh / 2)) / k / th]))
        L.append((f'text_{i:02d}_{var}', g, var, name, (int(round(b / k)), tb, th), al, farbe, si))
    return L


def alle():
    t = Tasten(); brett(t); lenkrad(t); instrumente(t); dach(t); tuer(t); geraet(t); return t
