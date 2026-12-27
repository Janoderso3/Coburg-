"""Alle bedienbaren Tasten, Schalter und Hebel. Jede Taste ist ein eigenes Teil mit Klick-Auslöser cp_<name>, bewegt sich beim Drücken
(Variable Taste_<name>) und trägt ein Symbol. Unsichtbare Klickflächen (Stoff 'klick') machen Hebel, Bildschirme und Griffe bedienbar."""
import numpy as np
from shapely.geometry import Polygon, Point, box
from shapely import affinity
from netz import *
import cockpit as C, brett as B, innen as I, ivu as V, anzeigen as Z, verkleidung as Vk, volant
from ausstattung import IVU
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
    FR, LL, SL, KM = C.FR, C.LL, C.SL, C.KM
    # Startknopf: glänzend, in der abgerundeten Blende
    f = Point(0, .0035).buffer(.0160, 24); t.taste('start', f, SL, .0040, 'i_glanz', 'start', .0215, fase=.0012, druck=.002, tief=0, led=None); t.teil('startring', Netz().prisma('c_silber', C.ring(Point(0, .0035).buffer(.0182, 32), .0016), .0004, .0036, .0006, mx=SL, unten=False))
    # Lichtdrehschalter: Drehknopf mit Griffsteg, Symbole im Bogen
    m = LL; n = Netz(); n.dreh('c_mitte', [(.0205, .0015), (.0198, .0085), (.0184, .0100), (.0150, .0104), (0, .0104)], n=44, mx=m, winkel=40); n.dreh('c_silber', [(.0216, .0018), (.0216, .0030), (.0206, .0036)], n=44, mx=m, winkel=40); n.prisma('c_mitte', rrecht(-.0046, -.0176, .0046, .0176, .0042), .0090, .0200, .0024, mx=m, stufen=3); n.prisma('symbol_w', rrecht(-.0005, .0085, .0005, .0160, .0004), .0194, .0202, 0, mx=m, unten=False)
    o = tuple(m[:3, 3]); t.teil('t_licht', n, 'cp_licht', [dict(art='rot', ort=o, achse=tuple(m[:3, 2]), var='Lichtschalter_Dreh', faktor=-1)]); t.namen.append('licht')
    for w, sy in ((172, 'l_aus'), (133, 'l_auto'), (94, 'l_stand'), (55, 'l_abblend')): a = np.radians(w); t.sym('brett', sy, .0272 * np.cos(a), .0272 * np.sin(a), .0080, LL, .0024)
    t.taste('parkbremse', rrecht(-.0555, -.0125, -.0300, .0040, .0030), LL, .0036, 'i_schwarz', druck=.0014, tief=.001); t.teil('parkgriff', Netz().prisma('c_mitte', rrecht(-.0540, -.0112, -.0315, -.0040, .0024), .0034, .0056, .0010, mx=LL, unten=False), None, [dict(art='trans', achse=tuple(-LL[:3, 2]), var='Taste_parkbremse', faktor=.0014)]); t.sym('brett', 'parkbremse', -.0428, .0140, .0135, LL, .0024); t.lampe('parkbremse', -.0428, .0245, LL, .0026, 'Park_LED', 'licht_r2', None, .0024, .0008)
    t.taste('nebel_h', rrecht(.0300, .0040, .0560, .0215, .0030), LL, .0036, 'c_mitte', 'nebel_h', .0125, so=(0, .0010), druck=.0014, led=(0, -.0062, 'Licht_Nebel'))
    # Tastenleiste unter dem Bildschirm: glatte Fläche, nur Symbole
    m = C.BP; h = .0014
    for n_, sy, x, z, led in (('eco', 'eco', -.0975, 1.1075, 'Eco_An'), ('assist', 'assist', -.0680, 1.1075, 'Assist_An'), ('kamera', 'kamera', -.0975, 1.0940, 'Kamera_Taste_LED'), ('fahrzeug', 'fahrzeug', -.0680, 1.0940, None), ('home', 'home', .0680, 1.1075, None), ('karte', 'karte', .0975, 1.1075, None), ('radio', 'radio', .0680, 1.0940, None), ('linie', 'linie', .0975, 1.0940, None)):
        t.taste(n_, rrecht(x - .0136, z - .0062, x + .0136, z + .0062, .0014), m, h, 'c_platte', sy, .0088, led=(.0090, 0, led, 'licht_o') if led else None, druck=.0008, fase=.0003)
    f = rrecht(-.0225, 1.0998, .0225, 1.1112, .0030); t.taste('warnblink', f, m, .0044, 'i_glanz', 'warnblink', .0100, druck=.0016, fase=.0014); t.teil('warnrahmen', Netz().prisma('c_silber', C.ring(f.buffer(.0012), .0009), 0, .0020, .0004, mx=m, unten=False)); t.lampe('warnblink', .0125, 1.1055, m, .0047, 'Licht_Warn', 'licht_r2')
    for n_, sy, x in (('vol_minus', 'leiser', -.0160), ('stumm', 'stumm', 0), ('vol_plus', 'lauter', .0160)): t.taste(n_, rrecht(x - .0070, 1.0880, x + .0070, 1.0978, .0012), m, h, 'c_platte', sy, .0082, druck=.0008, fase=.0003, led=(0, -.0042, 'Radio_Stumm', 'licht_o') if n_ == 'stumm' else None)
    # Klimaleiste: Kippschalter außen (hoch/runter), Tastfelder oben
    for s, n_ in ((-1, 'temp_l'), (1, 'temp_r')):
        x = s * .1130; f = rrecht(x - .0158, -.0150, x + .0158, .0012, .0042); t.teil('kipp_rahmen_' + n_, Netz().prisma('i_schwarz', f.buffer(.0008), -.0125, -.0030, 0, mx=KM, unten=False))
        for q, zz, su in (('plus', -.0028, 1), ('minus', -.0110, -1)):
            g = f.intersection(box(-1, -.0068 if su > 0 else -1, 1, 1 if su > 0 else -.0071)); t.taste(n_ + '_' + q, g, KM, .0022 if su > 0 else .0010, 'c_silber', None, tief=.010, druck=.0022, fase=.0012); t.symbole.setdefault('brett', Netz()).anhang(zeichen('minus' if su < 0 else 'plus', x, zz, .0062, KM, .0026 if su > 0 else .0014, 'symbol_d'))
    x = np.linspace(-.1060, .1060, 9)
    for i, (n_, sy, led) in enumerate((('ac', 'ac', 'Klima_AC'), ('auto', 'auto', 'Klima_Auto'), ('luefter_minus', 'luefter_minus', None), ('luefter_plus', 'luefter_plus', None), ('luft', 'luft', None), ('front', 'front', 'Klima_Front'), ('heck', 'heck', 'Klima_Heck'), ('umluft', 'umluft', 'Klima_Umluft'), ('sitz_l', 'sitzheizung', 'Sitzheizung_L'))):
        t.taste(n_, rrecht(x[i] - .0118, .0020, x[i] + .0118, .0172, .0016), KM, -.0020, 'i_glanz', sy, .0112, so=(0, .0012), druck=.0005, tief=.001, fase=.0002, led=(0, -.0062, led) if led else None)
    # Schaltfeld für den Linienverkehr unter der Ablage
    m = B.lage(0, .7900) @ verschiebe(0, 0, .0004); t.teil('linienfeld', Netz().prisma('i_glanz', rrecht(-.0930, -.0190, .0930, .0190, .0070), -.004, .0030, .0014, mx=m, unten=False))
    for x_, n_, sy, led in ((-.0690, 'schiebetuer', 'schiebetuer', ('Tuer_LED', 'licht_g')), (-.0230, 'verriegeln', 'zu', ('Verriegelt', 'licht_r2')), (.0230, 'innenlicht', 'innenlicht', ('Innenlicht_An', 'licht_g')), (.0690, 'heckklappe', 'heckklappe', ('Heck_LED', 'licht_o'))):
        t.taste(n_, rrecht(x_ - .0205, -.0155, x_ + .0205, .0155, .0040), m, .0072, 'c_mitte', sy, .0200, so=(0, .0028), druck=.0022, led=(0, -.0112) + led, fase=.0016)
    # Bildschirm-Raster 8 × 6
    for j in range(6):
        for i in range(8): x0, y1 = -C.BX + i * C.BX / 4, C.BZ - j * C.BZ / 3; t.feld(f'mb_{j}{i}', x0, y1 - C.BZ / 3, x0 + C.BX / 4, y1, C.BS, .0012)
    # Handschuhfach und Sonnenblenden
    n, o = C.handschuhfach(); t.teil('handschuhfach', n, 'cp_handschuhfach', [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Handschuhfach', faktor=62)]); t.teil('handschuhkasten', C.handschuhkasten())
    for s, q in ((-1, 'l'), (1, 'r')): n, o = C.sonnenblende(s); t.teil('blende_' + q, n, 'cp_blende_' + q, [dict(art='rot', ort=tuple(o), achse=(1, 0, 0), var='Blende_' + q.upper(), faktor=78)])


PADX = .1250
PAD = {s: C.LRM @ rahmen((s * PADX, -.0100, C.FLH(PADX)), (1, 0, s * .175), (0, 1, 0)) for s in (1, -1)}      # Ebene der Tastfelder auf den Lenkradflügeln


def lenkrad(t):
    """Teile, die mit dem Lenkrad drehen (Eltern 'lenkrad'), und die Hebel dahinter."""
    m = C.LRM; dreh = [dict(art='rot', ort=tuple(C.LRO), achse=tuple(C.LR_ACHSE), var='Lenkrad', faktor=1)]; t.teil('lenkrad', C.lenkrad().kopie(m), None, dreh); t.teil('griffleder', volant.griffleder().kopie(m), None, (), 'lenkrad')
    for s, q in ((1, 'plus'), (-1, 'minus')): n = C.paddel(s); t.teil('paddel_' + q, n, 'cp_gang_' + q, [dict(art='trans', achse=tuple(C.LR_ACHSE), var='Paddel_' + q.capitalize(), faktor=.005)], 'lenkrad')
    n = Netz().dreh('klick', [(.069, .004), (.058, .012), (0, .018)], ort=(.0015, -.0195, 0), n=24, mx=m, winkel=60); t.klick('hupe', n, 'cp_hupe', 'lenkrad')
    # Tastfelder: drei Zeilen je Seite, dazwischen feine helle Linien
    for s, zeilen in ((-1, ((.0085, ((-.1235, .0170, 'tempo_ein', 'tempo', .0105), (-.0985, .0170, 'tempo_set_plus', 'set_plus', .0125))), (-.0085, ((-.1395, .0140, 'limiter', 'limit', .0105), (-.1210, .0140, 'tempo_res', 'res', .0105), (-.1020, .0150, 'tempo_set_minus', 'set_minus', .0125))), (-.0250, ((-.1435, .0170, 'seite_links', 'links', .0095), (-.1170, .0170, 'seite_rechts', 'rechts', .0095))))),
                      (1, ((.0085, ((.1235, .0170, 'lr_vol_plus', 'lauter', .0105), (.0985, .0170, 'mb_home', 'home', .0105))), (-.0085, ((.1395, .0140, 'lr_vol_minus', 'leiser', .0105), (.1210, .0140, 'telefon', 'telefon', .0100), (.1020, .0150, 'mb_zurueck', 'zurueck', .0105))), (-.0250, ((.1435, .0170, 'lr_stumm', 'stumm', .0100), (.1170, .0170, 'ansage', 'halt', .0125)))))):
        p = PAD[s]; k = np.hypot(1, .175); X_ = lambda x: (x - s * PADX) * k; L = Netz(); feld = Polygon([(X_(-s * x), y + .0100) for x, y in volant.FELD_L]).buffer(0).buffer(-.0050)
        for v, reihe in zeilen:
            for x, b, n_, sy, g in reihe: t.taste(n_, rrecht(X_(x) - b / 2, v + .0100 - .0070, X_(x) + b / 2, v + .0100 + .0070, .0016), p, .0006, 'c_feld', sy, g, gruppe='lenkrad', eltern='lenkrad', druck=.0006, tief=.001, fase=.0002)
        for v, x0, x1 in ((0, -.0385, .0330), (-.0168, -.0420, .0285)): q = [(x0, v + .0100), (x1, v + .0100)] if s < 0 else [(-x1, v + .0100), (-x0, v + .0100)]; L.platte('c_linie', box(q[0][0], q[0][1] - .00025, q[1][0], q[1][1] + .00025).intersection(feld), .0004, mx=p)
        t.teil('linien_lr_' + ('r' if s > 0 else 'l'), L, None, (), 'lenkrad')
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
        m = KP @ verschiebe(x, C.TACHO_Z - .0335, 0); n = Netz().prisma('zeiger', Polygon([(-.003, -.0008), (.0140, -.0003), (.0140, .0003), (-.003, .0008)]), .0022, .0030, 0, mx=m @ drehe('z', Z.KLEIN_W0)); n.zylinder('i_schwarz', (0, 0, .0005), (0, 0, .0036), .0034, n=16, fase=.0006, mx=m); t.teil('zeiger_' + q, n, None, [dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var=v, faktor=Z.KLEIN_W1 - Z.KLEIN_W0)])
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
    k = rahmen((.0, .235, 1.655), (1, 0, 0), (0, -.10, .995)); t.teil('haltanzeige', Netz().prisma('i_dunkel', rrecht(-.112, -.031, .112, .060, .012), -.030, 0, .009, mx=k, stufen=4).prisma('i_schwarz', rrecht(-.102, -.023, .102, .023, .004), -.002, .0004, .0003, mx=k, unten=False)); t.teil('haltanzeige_an', Netz().platte('halttext', box(-.096, -.018, .096, .018), .0006, mx=k, uv=lambda q: np.c_[(q[:, 0] + .096) / .192, (.018 - q[:, 1]) / .036]), None, (), None, ('Haltewunsch', 1))
    for i, (y, z) in enumerate(((.165, 1.06), (-1.075, 1.12))):
        for s, q in ((1, 'r'), (-1, 'l')):
            x = float(I.innenwand(y, z)) - .004; k = rahmen((s * x, y, z), (0, -s, 0), (0, 0, 1)); t.teil(f'haltetaste_{i}{q}', Netz().prisma('i_gelb', rrecht(-.022, -.034, .022, .034, .008), -.01, .012, .004, mx=k)); f = Point(0, .004).buffer(.0140, 14); t.taste(f'halt_{i}{q}', f, k, .0165, 'i_rot', 'halt', .0205, gruppe='raum', druck=.0025, tief=0, fase=.0015)


def tuer(t):
    """Schalterfeld in der Fahrertür, Fensterschalter der Beifahrertür, Türöffner und Klickflächen der Griffe."""
    r = Vk.insel(); sp = A([-1., 1, 1]); m = rahmen(r[:3, 3] * sp, -r[:3, 0] * sp, r[:3, 1] * sp); kw = dict(gruppe='tuer', eltern='tuer_l'); n = Netz().prisma('c_feld', rrecht(-.0300, -.1215, .0265, .0600, .0070), -.014, .0012, .0008, mx=m, unten=False)
    # Fensterheber in Silber: vorn drücken öffnet, hinten schließt; davor das schwarze Feld mit den Zeichen
    for x, q in ((-.0152, 'l'), (.0118, 'r')):
        for y0, y1, w, h in ((-.1035, -.0915, 'auf', .0062), (-.1170, -.1040, 'zu', .0088)): t.taste(f'fenster_{q}_{w}', rrecht(x - .0124, y0, x + .0124, y1, .0024), m, h, 'c_silber', None, druck=.0018, fase=.0016, **kw)
        t.sym('tuer', 'fenster', x, -.0810, .0125, m, .0014)
    for x, q, sy, led in ((-.0192, 'spiegel_l', 'spiegel', 'Spiegelwahl_L'), (-.0017, 'spiegel_klappen', 'spiegel_klapp', None), (.0158, 'spiegel_r', 'spiegel', 'Spiegelwahl_R')): t.taste(q, rrecht(x - .0081, -.0668, x + .0081, -.0510, .0020), m, .0034, 'i_schwarz', sy, .0118, so=(0, .0010), druck=.0012, fase=.0007, led=(0, -.0058, led, 'licht_o') if led else None, **kw)
    # Spiegelversteller: silberner Ring, vier Richtungen
    k = Point(-.0017, -.0205); n.prisma('c_silber', k.buffer(.0250, 28).difference(k.buffer(.0218, 28)), .0005, .0062, .0014, mx=m, unten=False, stufen=2); t.teil('insel', n, None, (), 'tuer_l')
    for w, sy, q in ((90, 'auf_p', 'auf'), (270, 'ab_p', 'ab'), (180, 'li_p', 'li'), (0, 're_p', 're')):
        a = np.radians(w); g = k.buffer(.0214, 24).difference(k.buffer(.0052)).intersection(Polygon([k.coords[0]] + [(k.x + .05 * np.cos(a + d), k.y + .05 * np.sin(a + d)) for d in (-.77, 0, .77)])); t.taste('spiegel_' + q, g, m, .0044, 'i_schwarz', None, druck=.0012, fase=.0006, tief=.002, **kw); t.sym('tuer', sy, k.x + .0140 * np.cos(a), k.y + .0140 * np.sin(a), .0080, m, .0046)
    for x, y, b, q, sy, led in ((-.0147, .0180, .0118, 'zv_zu', 'zu', 'Verriegelt'), (.0113, .0180, .0118, 'zv_auf', 'auf', None), (-.0017, .0420, .0248, 'tuer_heckklappe', 'heckklappe', 'Heck_LED')): t.taste(q, rrecht(x - b, y - .0092, x + b, y + .0092, .0024), m, .0036, 'i_schwarz', sy, .0130, so=(0, .0010), druck=.0014, fase=.0008, led=(0, -.0068, led, 'licht_o') if led else None, **kw)
    # Beifahrertür: ein silberner Schalter
    for y0, y1, w, h in ((-.0440, -.0320, 'auf', .0050), (-.0575, -.0445, 'zu', .0074)): t.teil('t_fenster_b_' + w, Netz().prisma('c_silber', rrecht(-.0100, y0, .0130, y1, .0024), -.004, h, .0016, mx=r, unten=False, stufen=2), 'cp_fenster_r_' + w, [dict(art='trans', achse=tuple(-r[:3, 2]), var='Taste_fenster_r_' + w, faktor=.0018)], 'tuer_r')
    # Türöffner aus Chrom, drehen sich beim Ziehen
    o, p = Vk.oeffner()
    for s, q in ((1, 'r'), (-1, 'l')): t.teil('oeffner_' + q, o if s > 0 else o.gespiegelt(), 'cp_tuer_f' + q, [dict(art='rot', ort=(s * p[0], p[1], p[2]), achse=(0, 0, 1), var='Griff_F' + q.upper(), faktor=-s * 24.)], 'tuer_' + q)
    # Griffe: innen und außen
    gr = Netz().quader('klick', (.05, .30, .085), (0, 0, 0)); x = .830
    for s, q in ((1, 'r'), (-1, 'l')): t.klick('griff_' + q, gr.kopie(verschiebe(s * x, .810, 1.000)), 'cp_tuer_f' + q, 'tuer_' + q); t.klick('aussen_' + q, Netz().quader('klick', (.07, .26, .08), (s * .955, .38, 1.027)), 'cp_tuer_f' + q, 'tuer_' + q, 1)
    t.klick('griff_schiebe', Netz().quader('klick', (.06, .15, .07), (float(I.innenwand(-.04, .955)) - .02, -.04, .955)), 'cp_schiebetuer_griff', 'schiebetuer'); t.klick('aussen_schiebe', Netz().quader('klick', (.07, .26, .08), (.96, -.055, 1.040)), 'cp_schiebetuer_griff', 'schiebetuer', 1); t.klick('griff_heck', Netz().quader('klick', (.50, .08, .12), (0, -2.66, .72)), 'cp_heckklappe_griff', 'heckklappe', 1); t.klick('griff_haube', Netz().quader('klick', (.60, .14, .10), (0, 2.52, .93)), 'cp_haube', 'haube', 1)


def geraet(t):
    """Fahrscheindrucker und Zielanzeige."""
    t.teil('zielkasten', V.zielanzeige(), None, (), None, None, 7)
    if not IVU: return
    M = V.IM; t.teil('ivu_geraet', V.gehaeuse().kopie(M)); t.teil('ivu_halter', V.halter()); [t.teil(f'ivu_schirm_{i}', V.schirm().kopie(M), sichtbar=('IVU_Seite', i), zusatz=dict(seite=i)) for i in range(7)]; t.teil('ivu_kunde', V.kundenanzeige().kopie(M), sichtbar=('IVU_An', 1)); w = tuple(M[:3, 2]); t.teil('fahrschein', V.fahrschein().kopie(M @ verschiebe(0, 0, -.072)), 'cp_fahrschein', [dict(art='trans', achse=w, var='IVU_Papier', faktor=.072)], None, ('IVU_Papier_Da', 1)); S = M @ V.SM
    for j in range(6):
        for i in range(8): x0, y1 = -.1085 + i * .217 / 8, .0700 - j * .136 / 6; t.feld(f'ivu_{j}{i}', x0, y1 - .136 / 6, x0 + .217 / 8, y1, S, .0190)


EBENE = dict(tft=(lambda: C.KP, -.0380, .0725, .0760, .110, .0008), mbux=(lambda: C.BS, -C.BX, C.BZ, 2 * C.BX, 2 * C.BZ, 0.), ivu=(lambda: V.IM @ V.SM, -.1085, .0700, .217, .136, .0170), kunde=(lambda: V.IM @ rahmen((.118, .232, V.H + .004), (0, 1, 0), (-.94, 0, .34)), -.037, .028, .074, .050, .0088))


def textfelder():
    """Ebene Flächen der Textfelder: Liste (Name, Netz, Textvariable, Schrift, (Breite, Höhe) der Textur, Ausrichtung, Farbe, Sichtbarkeit)."""
    L = []; SCHRIFT = {'sans': (32, 'Vito_Sans_32'), 'zahl': (120, 'Vito_Zahl_120')}
    for i, (d, var, x, y, sch, h, al, b, farbe, si) in enumerate(Z.TEXTE):
        if d in ('ivu', 'kunde') and not IVU: continue
        m, u0, v0, B, H, hoch = EBENE[d]; m = m(); W, Hh = Z.SEITE[d]; px, name = SCHRIFT[sch]; k = h / px * (.92 if sch == 'zahl' else 1.18); tb = 2 ** int(np.ceil(np.log2(b / k))); th = px if px in (32, 64, 128) else 128; bh = th * k; x0 = x if al == 'l' else x - b if al == 'r' else x - b / 2; ab = {'l': 0, 'm': (tb - b / k) / 2, 'r': tb - b / k}[al]      # Text steht links, mittig oder rechts in der Textur
        f = box(x0, y - bh / 2, x0 + b, y + bh / 2); X_ = lambda p: (p[:, 0] - u0) / B * W; g = Netz().platte('text', box(u0 + x0 / W * B, v0 - (y + bh / 2) / Hh * H, u0 + (x0 + b) / W * B, v0 - (y - bh / 2) / Hh * H), hoch + .0006, mx=m, uv=(lambda p, u0=u0, v0=v0, B=B, H=H, W=W, Hh=Hh, x0=x0, y=y, k=k, tb=tb, th=th, bh=bh, ab=ab: np.c_[(((p[:, 0] - u0) / B * W - x0) / k + ab) / tb, ((v0 - p[:, 1]) / H * Hh - (y - bh / 2)) / k / th]))
        L.append((f'text_{i:02d}_{var}', g, var, name, (int(round(b / k)), tb, th), al, farbe, si))
    return L


def alle():
    t = Tasten(); brett(t); lenkrad(t); instrumente(t); dach(t); tuer(t); geraet(t); return t
