"""Setzt den Citaro C2 zu benannten, beweglichen und bedienbaren Teilen zusammen (Teileliste wie beim Vito, siehe ../Vito/bau.py).

Koordinaten: x rechts, y vorn, z hoch, Straße z = 0. Jedes Teil hat höchstens eine freie Achse; die Türflügel hängen an ihrer Drehsäule."""
import math
import numpy as np
from shapely.geometry import Point, box
import haut as H                                                # setzt den Pfad zu den gemeinsamen Modulen
from netz import Netz, verschiebe, drehe, rahmen, einheit, rrecht
import aussen as X, raeder as R, tueren as TU, anbau as B, innen as I, lenkrad as L, pult as P, platz as Q, tafeln as TA, schilder as SI, regen as RG
from stoffe import S, farb_uv, grund, ist_uni

A = np.asarray
AUGE = B.AUGE


class Teil:
    """Ein Objekt des Modells. sicht: 1 außen, 2 innen, 4 KI (Summe). anim: Liste aus dict(art 'rot'/'trans', ort, achse, var, faktor, …).
    sichtbar: (Variable, Wert). klick: Auslöser bei Mausklick. gruppe: feste Teile gleicher Gruppe werden ein Netz."""
    def __init__(s, name, netz, sicht=7, eltern=None, anim=(), sichtbar=None, klick=None, zusatz=None, gruppe=0, innen=False):
        s.name, s.netz, s.sicht, s.eltern, s.anim, s.sichtbar, s.klick, s.zusatz, s.gruppe, s.innen = name, netz, sicht, eltern, list(anim), sichtbar, klick, zusatz or {}, gruppe, innen


# ---------------------------------------------------------------- Lampen: Stoff → (Variable, leuchtender Stoff)
LAMPE = dict(Abblend=('Licht_Abblend', 'licht_w'), Fern=('Licht_Fern', 'licht_w'), Nebel=('Licht_Nebel_Vorn', 'licht_w'), Tag=('Licht_Tag_{}', 'licht_w'), Blinker=('Licht_Blink_{}', 'licht_o'), Blinker_hinten=('Licht_Blink_{}', 'licht_o'), Blinker_seite=('Licht_Blink_{}', 'licht_o'), Rueckfahr=('Licht_Rueckfahr', 'licht_w'), Nebelschluss=('Licht_Nebel', 'licht_r2'), Bremse=('Licht_Brems', 'licht_r2'), Bremse_oben=('Licht_Brems', 'licht_r2'), Schluss=('Licht_Schluss', 'licht_r'),
             Seite=('Licht_Schluss', 'licht_o'), Umriss_vorn=('Licht_Schluss', 'licht_w'), Kennzeichen=('Licht_Schluss', 'licht_w'), Tuertaster=('Leuchte_Tuertaster', 'licht_g'), Innen=('Leuchte_Innen', 'licht_w'), Fahrer=('Leuchte_Fahrer', 'licht_w'), Haltewunsch=('Leuchte_Halt', 'licht_r2'), Tuerwarnung=('Leuchte_Tuer{}', 'licht_r2'))


def zonen(n, grenzen):
    """Netz nach der Lage der Dreiecke in y aufteilen: [(Nummer, Netz)] von vorn nach hinten."""
    y = n.P[n.T][:, :, 1].mean(1); k = np.searchsorted(-A(grenzen, float), -y)
    for i in range(len(grenzen) + 1):
        if (k == i).any(): yield i + 1, n.auswahl(k == i)


class Sammler:
    """Nimmt Teile auf, trennt Lampen ab und setzt je Schaltvariable ein leuchtendes Netz knapp über die Streuscheibe."""
    def __init__(s): s.T, s.lampen, s.flecke = [], {}, {}

    def dazu(s, name, netz, **k):
        for m in [m for m in netz.mats if m.startswith('Licht_') and m[6:].rstrip('RL').rstrip('_') in LAMPE]: s._lampe(m, netz.nur(m).kopie(), k)
        netz = netz.kopie(); netz.mats = [grund(m) for m in netz.mats]; t = Teil(name, netz, **k); s.T.append(t); return t

    def fest(s, name, netz, grenzen=(), **k):
        for i, n in zonen(netz, grenzen) if grenzen else [(0, netz)]: s.dazu(f'{name}_{i}' if i else name, n, gruppe=i, **k)

    def _lampe(s, m, n, k):
        r = m[-1] if m.endswith(('_R', '_L')) else ''; a = m[6:-2] if r else m[6:]; var, stoff = LAMPE[a]; n.setze(P=n.P + n.N * .0012); n.mats = [stoff] * len(n.mats)
        if '{}' in var and a == 'Tuerwarnung':
            for i, q in zonen(n, (2.,)): s._merke(var.format(i), stoff, q, k, a, '')
        else: s._merke(var.format(r), stoff, n, k, a, r)

    def _merke(s, var, stoff, n, k, a, r):
        innen = k.get('innen', False); s.lampen.setdefault((var, innen, k.get('sicht', 7)), Netz()).anhang(n)
        if not innen:
            for v in (1, -1):
                c = n.P[n.T].mean(1)[:, 0] * v > 0
                if c.any(): s.flecke.setdefault((a, var, v), Netz()).anhang(n.auswahl(c))

    def fertig(s):
        for (var, innen, sicht), n in s.lampen.items(): s.T.append(Teil('an_' + var.lower() + ('_i' if innen else ''), n, sicht, sichtbar=(var, 1), innen=innen))
        return s.T


# ---------------------------------------------------------------- Spiegel: Bildkoordinaten aus dem wirklichen Strahlengang vom Fahrerauge
RUND = dict(spiegelglas=1.55, spiegelglas_weit=.42, innenspiegel=3.2)    # Krümmung der Gläser (m)
def _blick(pan, tilt): p, t = math.radians(pan), math.radians(tilt); f = A([math.sin(p) * math.cos(t), math.cos(p) * math.cos(t), math.sin(t)]); r = einheit(np.cross(f, [0, 0, 1.])); return f, r, np.cross(r, f)


def spiegelstrahl(n):
    """Gespiegelte Blickrichtung je Punkt; das Glas ist um seine Mitte leicht gewölbt."""
    P_ = n.P; N = np.zeros_like(P_)
    for i, m in enumerate(n.mats):
        w = np.unique(n.T[n.M == i])
        if len(w): q = P_[w]; c = (q.min(0) + q.max(0)) / 2; N[w] = einheit(einheit(n.N[w].mean(0)) + (q - c) / RUND[m])
    d = einheit(P_ - AUGE); return d - 2 * (d * N).sum(1)[:, None] * N


def spiegelkamera(n, rand=1.05):
    """(Ort, Öffnungswinkel, Schwenk, Neigung) der Kamera, deren quadratisches Bild alle Strahlen der Gläser enthält."""
    d = spiegelstrahl(n); o = (n.P.min(0) + n.P.max(0)) / 2; pan, tilt = [math.degrees(v) for v in (math.atan2(*(d.mean(0)[[0, 1]])), math.asin(d.mean(0)[2] / np.linalg.norm(d.mean(0))))]
    for _ in range(12):
        f, r, u = _blick(pan, tilt); a, b = d @ r / (d @ f), d @ u / (d @ f); pan += math.degrees(math.atan((a.max() + a.min()) / 2)); tilt += math.degrees(math.atan((b.max() + b.min()) / 2))
    f, r, u = _blick(pan, tilt); g = max(np.abs(d @ r / (d @ f)).max(), np.abs(d @ u / (d @ f)).max()) * rand; return tuple(o - [0, .03, 0]), 2 * math.degrees(math.atan(g)), pan % 360, tilt


def spiegelbild(n, kam):
    _, fov, pan, tilt = kam; f, r, u = _blick(pan, tilt); d = spiegelstrahl(n); t = math.tan(math.radians(fov / 2)); n.setze(U=np.c_[.5 + .5 * (d @ r) / (d @ f) / t, .5 - .5 * (d @ u) / (d @ f) / t]); return n


GLAS = ('spiegelglas', 'spiegelglas_weit')
def spiegelkameras():
    """Die vier Kameras in der Reihenfolge links, rechts, innen, Tür 2."""
    g = {s: B.spiegel(s)[0].nur(*GLAS) for s in 'LR'}; n, m = Q.innenspiegel(); return [spiegelkamera(g['L']), spiegelkamera(g['R']), spiegelkamera(n.kopie(m).nur('innenspiegel')), ((.20, -1.020, 2.560), 84., 90., -46.)]


# ---------------------------------------------------------------- Textfelder: Lage in Bildpunkten eines Bildschirms
SCHRIFT = {'C2_Text_48': (48, 64), 'C2_Gross_96': (96, 128), 'C2_Gang_160': (160, 192)}      # Schriftgrad, Zeilenhöhe
LED = {'C2_LED_18': 26, 'C2_LED_18s': 26, 'C2_LED_14': 19, 'C2_LED_14s': 19, 'C2_LED_20': 26}   # Zeilen (= Leuchtpunkte)
def _hoch(v): return 2 ** math.ceil(math.log2(v - 1e-6))


class Schirm:
    """Rechteck x0, y0, x1, y1 in der Ebene m mit einem Bild aus B × H Punkten."""
    def __init__(s, m, x0, y0, x1, y1, B_, H_, h=.0003): s.m, s.x0, s.y0, s.x1, s.y1, s.B, s.H, s.h = m, x0, y0, x1, y1, B_, H_, h
    def viereck(s, mat, a, b, c, d, uv=(0, 0, 1, 1), h=None):
        """Bildpunkte a…c quer, b…d von oben nach unten."""
        fx, fy = (s.x1 - s.x0) / s.B, (s.y1 - s.y0) / s.H; X0, X1, Y0, Y1 = s.x0 + a * fx, s.x0 + c * fx, s.y1 - d * fy, s.y1 - b * fy; u0, v0, u1, v1 = uv; return Netz().platte(mat, box(X0, Y0, X1, Y1), s.h if h is None else h, mx=s.m, uv=lambda p: np.c_[u0 + (u1 - u0) * (p[:, 0] - X0) / (X1 - X0), v0 + (v1 - v0) * (Y1 - p[:, 1]) / (Y1 - Y0)])


class Texte:
    """Textfelder des Modells; gleiche Felder auf mehreren Schirmen teilen sich eine Textur."""
    def __init__(s, sammler): s.s, s.felder, s.netze, s.lage = sammler, [], {}, {}

    def feld(s, sch, var, x, y, b, em, al='l', schrift='C2_Text_48', farbe=(232, 236, 238), sichtbar=('Schirme', 1), sicht=2, innen=True):
        """Text var bei (x, y = Zeilenmitte) in Schriftgrad em, höchstens b Bildpunkte breit."""
        em0, z = SCHRIFT[schrift]; k = em / em0; px = b / k; tb = min(_hoch(px), 1024); px = min(px, tb); b = px * k; x0 = {'l': x, 'm': x - b / 2, 'r': x - b}[al]; u = {'l': (0, px / tb), 'm': (.5 - px / tb / 2, .5 + px / tb / 2), 'r': (1 - px / tb, 1)}[al]; s._netz(var, schrift, tb, _hoch(z), farbe, {'m': 0, 'l': 1, 'r': 2}[al], sch.viereck('text', x0, y - z * k / 2, x0 + b, y + z * k / 2, (u[0], 0, u[1], z / _hoch(z))), sichtbar, sicht, innen)

    def leuchten(s, sch, var, schrift, spalten, al='l', ab=0., sicht=7):
        """Zeile aus Leuchtpunkten über die ganze Anzeige."""
        z = LED[schrift]; tb = _hoch(spalten); u = (0, spalten / tb) if al == 'l' else (.5 - spalten / tb / 2, .5 + spalten / tb / 2); s._netz(var, schrift, tb, 32, (255, 128, 12), 1 if al == 'l' else 0, sch.viereck('text', 0, 0, sch.B, sch.H, (u[0], 0, u[1], z / 32)), None, sicht, False)

    def _netz(s, var, schrift, tb, th, farbe, lage, n, sichtbar, sicht, innen):
        k = (var, schrift, tb, th, farbe, lage)
        if k not in s.felder: s.felder.append(k)
        i = s.felder.index(k); s.netze.setdefault((i, sichtbar, sicht, innen), Netz()).anhang(n)

    def fertig(s):
        for (i, sichtbar, sicht, innen), n in s.netze.items(): s.s.T.append(Teil(f'text_{i}_{s.felder[i][0].lower()}' + ('' if sicht == 2 else '_a'), n, sicht, sichtbar=sichtbar, zusatz=dict(text=i, nummer=i), innen=innen))
        return [dict(var=v, schrift=f, breite=b, hoehe=h, bunt=0, farbe=c, lage=l) for v, f, b, h, c, l in s.felder]


# ---------------------------------------------------------------- außen
def _ebene(n):
    """Rechteck einer Anzeige → (Rahmen mit Ursprung in der Mitte, halbe Breite, halbe Höhe)."""
    P_, U = n.P, n.U; M, *_ = np.linalg.lstsq(np.c_[U, np.ones(len(U))], P_, rcond=None); e = lambda u, v: A([u, v, 1.]) @ M; x, y = e(1, .5) - e(0, .5), e(.5, 0) - e(.5, 1); return rahmen(tuple(e(.5, .5)), tuple(einheit(x)), tuple(einheit(y))), np.linalg.norm(x) / 2, np.linalg.norm(y) / 2


ZONE = (2.2, -2.2)
def baue_aussen(s, t):
    """Kasten, Räder, Türen, Spiegel, Wischer, Beschriftung und Zielanzeigen."""
    k = X.baue(); k += B.beschriftung(); k += B.kennzeichen(); k += B.haubenleuchten()
    for i in (1, 2): k += TU.rahmen_fest(i)
    s.fest('karosserie', k, ZONE)
    for (q, r), o in R.orte().items():
        i = 0 if q == 'v' else 1; a = [dict(art='trans', achse=(0, 0, 1), var=f'Axle_Suspension_{i}_{r}', faktor=1.)]
        if i == 0: a.append(dict(art='rot', ort=o, achse=(0, 0, 1), var=f'Axle_Steering_{i}_{r}', faktor=-57.29578))
        s.dazu(f'rad_{i}{r.lower()}', R.rad(r == 'R', q == 'h').kopie(verschiebe(*o)), anim=a + [dict(art='rot', ort=o, achse=(1, 0, 0), var=f'Wheel_Rotation_{i}_{r}', faktor=-57.29578)])
    for i in (1, 2):
        for q in 'vh':
            P0, w0, M0, w1 = TU.lage(i, q, 1.); var = f'Tuer_{i}{q.upper()}'; s.dazu(f'saeule_{i}{q}', TU.saeule(i, q)[0], anim=[dict(art='rot', ort=tuple(P0), achse=(0, 0, 1), var=var, faktor=w0)]); a = [dict(art='rot', ort=tuple(M0), achse=(0, 0, 1), var=var, faktor=w1)]; n = TU.fluegel(i, q)[0]; s.dazu(f'tuer_{i}{q}', n, eltern=f'saeule_{i}{q}', anim=a)
            s.dazu(f'regen_tuer_{i}{q}', RG.haut_(n.nur('glas_tuer'), 's'), eltern=f'saeule_{i}{q}', anim=a, zusatz=dict(regen='Regen_Seite'))
    for q in 'RL':
        n = B.spiegel(q)[0]; g = n.nur(*GLAS).kopie(); s.dazu('spiegel_' + q.lower(), n.ohne(*GLAS)); s.dazu('spiegelglas_' + q.lower(), spiegelbild(g, spiegelkamera(g)), zusatz=dict(spiegel=q.lower()))
        n, p, ax, w = B.wischer(q); s.dazu('wischer_' + q.lower(), n, anim=[dict(art='rot', ort=tuple(p), achse=tuple(ax), var='Wischer_Pos', faktor=w)])
    # Zielanzeigen: dunkle Leuchtpunkte, darüber der Text, darüber die Lochmaske
    gr = dict(vorn=('ziel_v', SI.VORN), rechts=('ziel_s', SI.SEITE), links=('ziel_n', SI.NUMMER), heck=('ziel_n', SI.NUMMER)); ma = Netz()
    for a, n in B.anzeigen().items():
        mat, (sp, ze) = gr[a]; m, b, h = _ebene(n.nur(mat)); sch = Schirm(m, -b, -h, b, h, sp, ze, .0006); g = n.ohne(mat); g += sch.viereck('led_leer', 0, 0, sp, ze, h=.0002); s.dazu('anzeige_' + a, g); ma += sch.viereck('led_maske', 0, 0, sp, ze, (0, 0, sp / 4, ze / 4), .0010)
        if a == 'vorn': [t.leuchten(sch, 'Ziel_Anzeige' + e, 'C2_LED_18' + e.lower()[1:], sp) for e in ('', '_S')]
        elif a == 'rechts': [t.leuchten(sch, 'Ziel_Seite' + e, 'C2_LED_14' + e.lower()[1:], sp) for e in ('', '_S')]
        else: t.leuchten(sch, 'Ziel_Nummer', 'C2_LED_20', sp, 'm')
    s.dazu('ledmaske', ma)
    # Regen auf den festen Scheiben
    g = k.nur('glas_front'); v = g.N[g.T].mean(1)[:, 1] > .30; w = g.auswahl(v); [s.dazu('regen_' + n, RG.haut_(w, 'v', mat), zusatz=dict(regen=var)) for n, var, mat in (('wisch', 'Regen_Wisch', 'regen_w'), ('rand', 'Regen_Rand', 'regen_r'))]
    q = k.nur('glas'); q += g.auswahl(~v); s.dazu('regen_seite', RG.haut_(q, 's'), zusatz=dict(regen='Regen_Seite')); s.dazu('regen_heck', RG.haut_(k.nur('glas_heck'), 'h'), zusatz=dict(regen='Regen_Heck'))
    return s


# ---------------------------------------------------------------- Fahrgastraum
IZONE = (.15, -2.60)
def baue_innen(s, t):
    """Wände, Decke, Boden, Sitze, Stangen, Rampe und die beiden Doppelbildschirme."""
    n = Netz()
    for f in (I.waende, I.decke, I.rueckwand, I.turm, I.boden, I.stangen, I.tuerzone, I.rampe_fest): n += f()
    s.fest('innen', n, IZONE, innen=True); s.fest('sitze', I.sitze(), IZONE, innen=True); s.dazu('rampe', I.rampe(), anim=[dict(art='rot', ort=tuple(I.RDREH), achse=(0, 1, 0), var='Rampe', faktor=187.)], innen=True)
    bild, stop = Netz(), Netz(); dunkel, grau = (20, 26, 36), (74, 82, 96)
    for i, o in enumerate(I.SCHIRM):
        g, b, m = I.schirm(o); s.dazu(f'schirm_{i}', g, gruppe=1 if o[1] > 0 else 2, innen=True); bild += b; sch = Schirm(m, -I.SB, -I.SH_ / 2, I.SB, I.SH_ / 2, 1792, 500, .0016); stop += sch.viereck('bild_stop', 930, 330, 1196, 440); an = ('Schirm_An', 1)
        t.feld(sch, 'Linie_Text', 72, 52, 88, 50, 'm', sichtbar=an, sicht=7); t.feld(sch, 'PI_Ziel', 142, 52, 720, 46, sichtbar=an, sicht=7); [t.feld(sch, f'Halt_{j}', 116, 150 + j * 92, 750, 48, farbe=dunkel if j == 0 else grau, sichtbar=an, sicht=7) for j in range(4)]; t.feld(sch, 'Halt_0', 930, 210, 840, 84, schrift='C2_Gross_96', farbe=dunkel, sichtbar=an, sicht=7)
    s.dazu('schirmbild', bild, sichtbar=('Schirm_An', 1), innen=True); s.dazu('schirm_stop', stop, sichtbar=('Schirm_Stop', 1), innen=True); return s


# ---------------------------------------------------------------- Fahrerplatz
LED_AN = {'haltebremse': ('Haltebremse', 'licht_o'), 'warnblink': ('Licht_Warn', 'licht_r2'), 'absenken': ('Kneeling_LED', 'licht_o'), 'heben': ('Heben_LED', 'licht_o'), 'fluegel': ('Fluegel_Sperre', 'licht_o'), 'kinderwagen': ('Kinderwagen', 'licht_g'), 'spurweite': ('ASR_Aus', 'licht_o'), 'scheibe': ('Scheibe_An', 'licht_o'), 'fahrerlicht': ('Leuchte_Fahrer', 'licht_g'), 'innenlicht': ('Innenlicht_An', 'licht_g'), 'nebel': ('Nebel_LED', 'licht_o'), 'spiegel': ('Spiegelheizung', 'licht_o'), 'klima': ('Klima_AC', 'licht_b'), 'umluft': ('Klima_Umluft', 'licht_o'), 'luefter': ('Dachluefter', 'licht_g'), 'geblaese': ('Geblaese_An', 'licht_g'), 'luke': ('Luke_Auf', 'licht_o'), 'rollo': None, 'fenster_l': None}


def klick(s, name, n, ausloeser, **k): s.T.append(Teil('k_' + name, n.umbenannt(**{m: 'klick' for m in n.mats}), 2, klick=ausloeser, innen=True, **k))
def _leiste(stoff): return Netz().platte(stoff, rrecht(-.0058, .0178, .0058, .0193, .0006), .0078)


def baue_cockpit(s, t):
    """Lenkrad, Pult, Schalter, Zeiger, Bildschirme, Pedale und Klickflächen."""
    dazu = lambda name, n, m=None, **k: s.dazu(name, n.kopie(m) if m is not None else n, innen=True, **k); nacht = Netz()
    # Lenkrad und Hebel
    m = L.lm(); z = tuple(m[:3, 2]); dazu('rad_lenk', L.rad(), m, anim=[dict(art='rot', ort=tuple(L.LR), achse=z, var='Lenkrad', faktor=-1.)]); dazu('lenksaeule', L.saeule(), gruppe=4)
    for v, var, f in ((-1, 'Hebel_L_Hoch', -8.), (1, 'Hebel_R', -22.)): h = L.HEBEL[v]; dazu('hebel_' + ('l' if v < 0 else 'r'), L.hebel(v), h, sicht=2, anim=[dict(art='rot', ort=tuple(h[:3, 3]), achse=tuple(h[:3, 2]), var=var, faktor=f)])
    klick(s, 'hupe', Netz().zylinder('klick', tuple(L.lm(.0)[:3, 3]), tuple(L.lm(.05)[:3, 3]), .062, n=16), 'cp_hupe'); h = L.HEBEL[-1]; [klick(s, n, Netz().quader('klick', (b, q, .06), (x, y, .008), mx=h), c) for n, b, q, x, y, c in (('blinker_r', .12, .045, -.100, .034, 'cp_blinker_r'), ('blinker_l', .12, .045, -.100, -.020, 'cp_blinker_l'), ('wischer', .050, .060, -.190, .004, 'cp_wischer'))]; klick(s, 'retarder', Netz().quader('klick', (.20, .06, .06), (.10, .004, .008), mx=L.HEBEL[1]), 'cp_retarder')
    # Pult mit Wippen, Tastern, Fahrstufen
    F = {a: (P.auf(P.FELDER[f], x, y), b, c) for a, f, x, y, b, c in P.WIPPEN if c}; F.update({a: (Q.auf_konsole(x, y, -.0008), b, c) for a, x, y, b, c in Q.KONSOLE if c})
    for name, n, m in P.teile() + Q.teile():
        if name.startswith('wippe_'):
            m, b, c = F[name[6:]]; var = 'Taste_' + c[3:]; dazu('t_' + c[3:], n, m, sicht=2, klick=c, anim=[dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 0]), var=var, faktor=7.)]); q = n.umbenannt(tastenbild='tastenbild_an'); q.setze(P=q.P + q.N * .0003); nacht.anhang(q, m)
            if LED_AN.get(b): v, st = LED_AN[b]; dazu('led_' + c[3:], _leiste(st), m, sicht=2, sichtbar=(v, 1))
        elif name.startswith('taster_'):
            i = name[-1]; q = n.ohne('taster_rot', 'taster_rot_bild'); dazu('kragen_' + i, q, m, sicht=2, gruppe=4); q = n.nur('taster_rot', 'taster_rot_bild'); a = [dict(art='trans', achse=tuple(-m[:3, 2]), var='Taste_tuer' + i, faktor=.0030)]; dazu('t_tuer' + i, q, m, sicht=2, klick='cp_tuer' + i, anim=a); q = n.nur('taster_rot_bild').umbenannt(taster_rot_bild='tastenbild_an'); q.setze(P=q.P + q.N * .0003); dazu('led_tuer' + i, q, m, sicht=2, sichtbar=('Tuertaste_' + i, 1), anim=a)
        elif name.startswith('stufe_'):
            k = name[-1].lower(); a = [dict(art='trans', achse=tuple(-m[:3, 2]), var='Taste_gang_' + k, faktor=.0022)]; dazu('t_gang_' + k, n, m, sicht=2, klick='cp_gang_' + k, anim=a); q = n.umbenannt(tastenbild='tastenbild_an'); q.setze(P=q.P + q.N * .0003); dazu('led_gang_' + k, q, m, sicht=2, sichtbar=('Stufe_' + k.upper(), 1), anim=a)
        elif name == 'lichtgriff': dazu('t_licht', n, m, sicht=2, klick='cp_licht', anim=[dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var='Lichtschalter_Dreh', faktor=-1.)])
        elif name.startswith('nadel_'): v = name[-1] == 'v'; dazu(name, n, m, sicht=2, anim=[dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var='Anz_Tempo' if v else 'Anz_Drehzahl', faktor=-2.067 if v else -.0798)])
        elif name in ('gaspedal', 'bremspedal'): g = name[0] == 'g'; dazu(name, n, m, sicht=2, anim=[dict(art='rot', ort=tuple(m[:3, 3]), achse=(1, 0, 0), var='Gas_Pedal' if g else 'Brake', faktor=-14. if g else -12.)])
        elif name == 'parkbremse': dazu('t_parkbremse', n, m, sicht=2, klick='cp_parkbremse', anim=[dict(art='trans', achse=tuple(m[:3, 2]), var='Park_Knopf', faktor=.012)])
        elif name == 'notaus': dazu('t_notaus', n, m, sicht=2, klick='cp_notaus', anim=[dict(art='trans', achse=tuple(-m[:3, 2]), var='Taste_notaus', faktor=.004)])
        elif name == 'tft': dazu('tft', n, m, sicht=2, sichtbar=('Schirme', 1))
        elif name == 'rechnerbild': dazu(name, n, m, sicht=7, sichtbar=('Schirme', 1))
        elif name == 'druckerbild': dazu(name, n, m, sicht=7, sichtbar=('Schirme', 1))
        elif name == 'monitorbild': dazu('monitorbild', n.umbenannt(bild_monitor='kamera'), m, sicht=2, sichtbar=('Kamera_An', 1), zusatz=dict(spiegel='k'))
        elif name == 'innenspiegel': g = n.kopie(m).nur('innenspiegel'); dazu('innenspiegel', n.ohne('innenspiegel'), m, sicht=7, gruppe=4); dazu('innenspiegelglas', spiegelbild(g, spiegelkamera(g)), sicht=2, zusatz=dict(spiegel='i'))
        elif name == 'drucker':
            sch = n.kopie().auswahl(_nur(n, 'schriftweiss')); dazu('drucker', n.ohne('schriftweiss'), m, gruppe=4); dazu('fahrschein', sch, m, sicht=2, sichtbar=('Schein_Da', 1), anim=[dict(art='trans', achse=(0, 0, 1), var='Schein_Weg', faktor=-.046)])
        else: dazu(name, n, m, gruppe=4)
    q = Netz()
    for name in 'DNR': pass
    dazu('tasten_nacht', nacht, sicht=2, sichtbar=('Licht_Instrumente', 1))
    # Kontrollleuchten im Kombiinstrument
    KL = ('Licht_Blink_L', 'Licht_Fern', 'Kontr_Nebel', 'Kontr_Tuer', 'Kontr_Park', 'Kontr_Halte', 'Kontr_Knie', 'Kontr_Wunsch', 'Kontr_Warnung', 'Licht_Blink_R')
    for i, (x, v) in enumerate(zip(TA.LX, KL)): g = .0046; dazu('kontr_' + str(i), Netz().platte('kombileuchte', box(x - g, TA.LY - g, x + g, TA.LY + g), .0011, mx=P.PK, uv=lambda p, x=x, i=i: np.c_[(i + .5 + (p[:, 0] - x) / (2 * g)) / 10, .5 - (p[:, 1] - TA.LY) / (2 * g)]), sicht=2, sichtbar=(v, 1))
    # Texte auf den drei Schirmen am Fahrerplatz
    x0, y0, x1, y1 = TA.TFT; f = Schirm(P.PK, x0, y0, x1, y1, 768, 610, .0015); grau = (190, 204, 220); t.feld(f, 'Uhr_Text', 28, 44, 200, 50); t.feld(f, 'TFT_Aussen', 740, 44, 220, 46, 'r'); t.feld(f, 'TFT_Gang', 150, 200, 230, 190, 'm', 'C2_Gang_160'); t.feld(f, 'TFT_Km', 728, 168, 420, 50, 'r', farbe=grau); t.feld(f, 'TFT_Luft', 728, 240, 300, 50, 'r', farbe=grau); t.feld(f, 'TFT_Halt', 50, 436, 670, 62, schrift='C2_Gross_96'); t.feld(f, 'TFT_Meldung', 130, 564, 610, 44, farbe=(150, 220, 160))
    f = Schirm(Q.zum_auge(Q.RECHNER), -Q.RB, -Q.RH, Q.RB, Q.RH, 1024, 640, .0044); blau = (150, 176, 208); t.feld(f, 'Linie_Text', 62, 54, 100, 60, 'm'); t.feld(f, 'PI_Ziel', 124, 54, 640, 56); t.feld(f, 'Uhr_Text', 998, 54, 190, 60, 'r'); t.feld(f, 'RE_Gut', 26, 172, 560, 60, farbe=(120, 226, 150)); t.feld(f, 'RE_Spaet', 26, 172, 560, 60, farbe=(255, 196, 70)); t.feld(f, 'RE_Kurs', 998, 172, 380, 44, 'r', farbe=blau)
    for j, (y, c) in enumerate(((294, (232, 236, 238)), (404, (176, 190, 208)), (482, (176, 190, 208)))): t.feld(f, f'Halt_{j}', 50, y, 740, 54, farbe=c); t.feld(f, f'Zeit_{j}', 974, y, 170, 50, 'r', farbe=c)
    _, b, m = Q.drucker(); m = m @ rahmen((0, -.0605, .1160), (1, 0, 0), (0, .060, .152)); f = Schirm(m, -Q.DB, -Q.DH, Q.DB, Q.DH, 512, 768, .0040); t.feld(f, 'DR_Summe', 492, 31, 200, 34, 'r', farbe=(255, 232, 150)); m = Q.drucker()[2] @ rahmen((.0678, -.004, .118), (0, 1, 0), (0, 0, 1)); f = Schirm(m, -.046, -.022, .046, .022, 384, 184, .0032); t.feld(f, 'PR_Art', 20, 44, 340, 44, farbe=(160, 186, 216), sicht=7); t.feld(f, 'PR_Preis', 364, 122, 340, 92, 'r', 'C2_Gross_96', (255, 226, 130), sicht=7)
    # Zündschloss mit Schlüssel rechts an der Säulenverkleidung, Klickflächen für Bordrechner, Drucker und Kasse
    m = P.auf(P.PR, -.1020, -.0520) @ verschiebe(0, 0, -.004); n = Netz().dreh('chrom', [(.0150, 0), (.0150, .0050), (.0125, .0068), (.0060, .0068)], n=28, mx=m); dazu('zuendschloss', n, sicht=2, gruppe=4); n = Netz().prisma('griffschwarz', rrecht(-.0035, -.0135, .0035, .0135, .0030), .012, .030, .002, mx=m); n.quader('stahlblech', (.0022, .009, .016), (0, 0, .008), mx=m); dazu('t_start', n, sicht=2, klick='cp_start', anim=[dict(art='rot', ort=tuple(m[:3, 3]), achse=tuple(m[:3, 2]), var='Schluessel', faktor=-1.)]); klick(s, 'start', Netz().zylinder('klick', tuple(m[:3, 3]), tuple((m @ [0, 0, .032, 1])[:3]), .018, n=12), 'cp_start')
    m = Q.zum_auge(Q.RECHNER); x = lambda px: -Q.RB + px / 1024 * 2 * Q.RB; [klick(s, n, Netz().platte('klick', box(x(14 + i * 202), -Q.RH, x(202 + i * 202), -Q.RH + .019), .0052, mx=m), 'cp_' + n) for i, n in enumerate(('re_linie', 're_ziel', 're_halt', 'ansage', 're_funk'))]; m = Q.drucker()[2] @ rahmen((0, -.0605, .1160), (1, 0, 0), (0, .060, .152)); klick(s, 'drucken', Netz().platte('klick', box(-Q.DB, -Q.DH, Q.DB, Q.DH), .0050, mx=m), 'cp_drucken')
    klick(s, 'rampe', Netz().quader('klick', (.84, .80, .03), (.752, -1.025, .375)), 'cp_rampe', sichtbar=('Rampe_Zu', 1)); return s


def _nur(n, *mats): return np.isin(n.M, [i for i, m in enumerate(n.mats) if m in mats])


def teile():
    """(Teile, Textfelder, Lampen für die Lichtflecke)."""
    s = Sammler(); t = Texte(s); baue_aussen(s, t); baue_innen(s, t); baue_cockpit(s, t); texte = t.fertig(); return s.fertig(), texte, s.flecke


# ---------------------------------------------------------------- Bildkoordinaten auf der Farbtafel
def uv_setzen(n, uni=True):
    for m in list(n.mats):
        if m in S and ist_uni(m) and (uni or S[m]['leucht'] >= 1): u = farb_uv(m); n.uv(lambda P_, N, u=u: np.tile(u, (len(P_), 1)), [m])
    return n


def getrennt(n):
    """Jeder Stoff bekommt eigene Punkte (und damit eigene Bildkoordinaten)."""
    q = Netz()
    for m in n.mats:
        a = n.nur(m)
        if len(a): q += a.kopie()
    return q


def strasse(T):
    """Farben eintragen; der Wagen steht schon auf z = 0."""
    for t in T: t.netz = uv_setzen(t.netz, False) if getattr(t, 'hell', False) else uv_setzen(getrennt(t.netz))
    return T
