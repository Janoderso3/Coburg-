"""Schreibt die Teile des Vito als OMSI-2-Modell: Model/*.o3d und Model/model.cfg (Blöcke [mesh], [matl], [newanim], [visible] …).

Feste Teile gleicher Sichtbarkeit werden zusammengefasst; Kinder ohne eigene Bewegung wandern in das Netz ihrer Eltern. Reihenfolge der
Netze = Zeichenreihenfolge: erst deckend, dann Aufdrucke und Texte, zuletzt Glas und unsichtbare Klickflächen."""
import os
import numpy as np
from netz import *
from stoffe import S, ist_uni, farb_uv
import o3d

A = np.asarray
S0 = .12                                   # so weit sinkt der Wagen im Stand ein (Modell-Null = Räder ohne Last)
ENV = 'umgebung.dds'
SPIEGEL = dict(l=0, r=1, i=2, k=3)         # Nummer der Spiegelkamera


def zahl(v): s = f'{float(v):.6g}'; return '0' if s == '-0' else s


# ---------------------------------------------------------------- Stoffe
def stoffart(m, zusatz):
    """Stoffname → (Textur, Klasse). Klasse: fest, leucht, anzeige, aufdruck, druck_an, glas, text, klick, spiegel, maske."""
    s = S[m]; b = s['bild']
    if m == 'text': return b + '.dds', 'text'
    if m in ('spiegelglas', 'spiegelglas_weit', 'innenspiegel', 'kamera'): return f"reflexion{SPIEGEL[zusatz['spiegel']]}.bmp", 'spiegel'
    if m == 'klick': return b + '.dds', 'klick'
    if m == 'ziel': return b + '.dds', 'zieltext'
    if m == 'led_maske': return b + '.dds', 'maske'
    if m in ('symbol', 'symbol_d'): return ('vito_symbole.dds' if m == 'symbol' else 'vito_symbole_d.dds'), 'aufdruck'
    if m in ('symbol_an', 'halttext', 'linien'): return b + '.dds', 'druck_an'
    if m == 'schriftzug': return b + '.dds', 'schriftzug'
    if m in ('schatten', 'leder_loch'): return b + '.dds', 'schatten'
    if m.startswith('regen'): return b + '.dds', 'regen'
    if m in ('tft', 'mbux', 'ivu'): return f"{b}{zusatz.get('seite', 0)}.dds", 'anzeige'
    if s['durch'] == 2: return b + '.dds', 'druck_an' if s['leucht'] >= 1 else 'glas'
    if b is None: return 'farben.dds', 'leucht' if s['leucht'] >= 1 else 'fest'
    return b + '.dds', 'anzeige' if s['leucht'] >= 1 else 'fest'


RANG = dict(fest=0, spiegel=0, leucht=1, anzeige=1, schatten=2, aufdruck=3, schriftzug=3, druck_an=4, text=5, zieltext=5, maske=6, glas=7, regen=8, klick=9)
SATZ = dict(fest=((1, 1, 1, 1), (.10, .10, .10), (0, 0, 0), 25.), schatten=((0, 0, 0, 1), (0, 0, 0), (0, 0, 0), 0.), spiegel=((.25, .25, .25, 1), (0, 0, 0), (.75, .75, .75), 0.), leucht=((.0, .0, .0, 1), (0, 0, 0), (1, 1, 1), 0.), anzeige=((.12, .12, .12, 1), (0, 0, 0), (.86, .86, .86), 0.), aufdruck=((.90, .90, .90, 1), (0, 0, 0), (.16, .16, .16), 0.), schriftzug=((1, 1, 1, 1), (.4, .4, .4), (0, 0, 0), 30.),
            druck_an=((0, 0, 0, 1), (0, 0, 0), (1, 1, 1), 0.), text=((0, 0, 0, 1), (0, 0, 0), (1, 1, 1), 0.), zieltext=((0, 0, 0, 1), (0, 0, 0), (1, 1, 1), 0.), maske=((1, 1, 1, 1), (0, 0, 0), (0, 0, 0), 0.), glas=((1, 1, 1, 1), (.5, .5, .5), (0, 0, 0), 60.), regen=((1, 1, 1, 1), (.3, .3, .3), (0, 0, 0), 30.), klick=((1, 1, 1, 1), (0, 0, 0), (0, 0, 0), 0.))


def stoffzeilen(tex, art, nr, zusatz):
    z = ['[matl]', tex, str(nr), '']
    if art in ('fest', 'glas') and tex in MIT_GLANZ: z += ['[matl_envmap]', ENV, zahl(MIT_GLANZ[tex]), '']
    if art in ('schatten', 'aufdruck', 'druck_an', 'text', 'zieltext', 'maske', 'schriftzug', 'regen', 'klick', 'glas'): z += ['[matl_alpha]', '2', '']
    if art in ('schatten', 'aufdruck', 'druck_an', 'text', 'zieltext', 'maske', 'schriftzug', 'regen', 'klick'): z += ['[matl_noZwrite]', '']
    if art in ('text', 'zieltext'): z += ['[useTextTexture]', str(zusatz['nummer']), '']
    if art == 'zieltext': z += ['[texcoordtransX]', 'Ziel_Lauf', '']
    if art == 'spiegel' and zusatz['spiegel'] in 'lr': q = zusatz['spiegel'].upper(); z += ['[texcoordtransX]', f'Spiegel_{q}X', '', '[texcoordtransY]', f'Spiegel_{q}Y', '']
    if art == 'regen': z += ['[alphascale]', zusatz['regen'], '']
    return z


MIT_GLANZ = {'farben.dds': 1, 'vito_lack.dds': 1, 'vito_leuchte.dds': 1, 'vito_glas.dds': 1, 'vito_glasklar.dds': 1, 'vito_lampenglas.dds': 1, 'vito_linse.dds': 1, 'vito_fern.dds': 1}


# ---------------------------------------------------------------- Bewegungen
def _nah(a, b): return np.abs(A(a, float) - A(b, float)).max() < 1e-6


def bewegung(anims):
    """Liste der Bewegungen → (Zeilen, Drehrahmen). Höchstens eine freie Achse je Netz: sie steht als Drehrahmen in der .o3d."""
    z, rahmen = [], None; q = [dict(a, achse=A(a['achse'], float) / np.linalg.norm(a['achse'])) for a in anims]
    frei = [a for a in q if not (a['art'] == 'trans' and abs(abs(a['achse'][0]) - 1) < 1e-9)]; rad = [a for a in q if a['var'].startswith('Wheel_')]
    if rad:                                 # Rad: erst drehen, dann lenken, dann einfedern; Drehrahmen = Radmitte ohne Drehung
        rahmen = o3d.drehrahmen(rad[0]['ort'], (1, 0, 0)); assert _nah(rahmen[:3, :3], np.eye(3))
        for a in sorted(q, key=lambda a: ('Wheel_', 'Axle_Steering', 'Axle_Suspension').index(next(k for k in ('Wheel_', 'Axle_Steering', 'Axle_Suspension') if a['var'].startswith(k)))): z += _achsteil(a)
        return z, rahmen
    if any(a['var'].startswith('Axle_') for a in q):
        l = [a for a in q if a['var'].startswith('Axle_Steering')]; rahmen = o3d.drehrahmen(l[0]['ort'] if l else (0, 0, 0), (1, 0, 0))
        for a in sorted(q, key=lambda a: a['var'].startswith('Axle_Susp')): z += _achsteil(a)
        return z, rahmen
    assert len(frei) <= 1, [(a['var'], a['achse']) for a in q]
    for a in q:
        if any(a is f for f in frei): rahmen = o3d.drehrahmen(a.get('ort', (0, 0, 0)), a['achse']); z += ['[newanim]', 'origin_from_mesh']; f = a['faktor'] if a['art'] == 'trans' else -a['faktor']
        else: z += ['[newanim]']; f = a['faktor'] * a['achse'][0]
        z += ['anim_' + a['art'], a['var'], zahl(f)]
        for k in ('offset', 'delay', 'maxspeed'):
            if k in a: z += [k, zahl(a[k])]
        z += ['']
    return z, rahmen


def _achsteil(a):
    """Räder und Bremsen: Achsen liegen genau in x oder z. Drehungen kehren in OMSI (linkshändig) das Vorzeichen um; origin_rot_y -90 stellt die x-Achse nach unten."""
    if a['var'].startswith('Wheel_'): return ['[newanim]', 'origin_from_mesh', 'anim_rot', a['var'], zahl(-a['faktor']), '']
    if 'Steering' in a['var']: return ['[newanim]', 'origin_from_mesh', 'origin_rot_y', '-90', 'anim_rot', a['var'], zahl(a['faktor']), '']
    return ['[newanim]', 'origin_rot_y', '-90', 'anim_trans', a['var'], zahl(-a['faktor']), '']


# ---------------------------------------------------------------- Teile ordnen
class Stueck:
    """Ein [mesh]: Netz, Klasse (Rang), Bewegungen, Verknüpfung."""
    def __init__(s, name, netz, sicht, anim=(), eltern=None, sichtbar=None, klick=None, zusatz=None, innen=False, licht=()): s.name, s.netz, s.sicht, s.anim, s.eltern, s.sichtbar, s.klick, s.zusatz, s.innen, s.licht = name, netz, sicht, list(anim), eltern, sichtbar, klick, zusatz or {}, innen, list(licht); s.ident = None


def ordne(T, licht=None):
    """Teile (nach bau.strasse) → geordnete Liste von Stueck. licht: Name des Teils → Zeilen mit Lampen."""
    licht = licht or {}; D = {t.name: t for t in T}; feste, L = {}, []
    def wurzel(t):
        """(eigene Bewegungen samt Zwischenstufen, Name des obersten bewegten Vorfahren)"""
        a, e = list(t.anim), t.eltern
        while e:
            v = D[e]
            if not v.eltern: return a, (e if v.anim else None)
            a += v.anim; e = v.eltern
        return a, None
    def teile_auf(n, zusatz):
        g = {}
        for m in n.mats:
            if (n.M == n.mats.index(m)).any(): g.setdefault(RANG[stoffart(m, zusatz)[1]], []).append(m)
        return {r: n.nur(*ms) for r, ms in g.items()}
    haupt = {}
    for t in T:
        if not t.anim: continue
        a, e = wurzel(t)
        for r, n in teile_auf(t.netz, t.zusatz).items(): s = Stueck(t.name if r == 0 or len(teile_auf(t.netz, t.zusatz)) == 1 else f'{t.name}_{r}', n.kopie(), t.sicht, a, e, t.sichtbar, t.klick, t.zusatz, t.innen); s.rang = r; L.append(s); haupt.setdefault(t.name, s)
        haupt[t.name].licht += licht.pop(t.name, [])
    for t in T:
        if t.anim: continue
        a, e = wurzel(t)
        for r, n in teile_auf(t.netz, t.zusatz).items():
            frei = not (t.sichtbar or t.klick or t.zusatz)
            if frei and t.eltern and t.eltern in haupt and r == 0 and haupt[t.eltern].rang == 0 and haupt[t.eltern].sicht == t.sicht and haupt[t.eltern].innen == t.innen and not haupt[t.eltern].sichtbar: haupt[t.eltern].netz += n; ziel = haupt[t.eltern]
            elif frei and not a and not e:
                k = (r, t.sicht, t.innen, t.gruppe); ziel = feste.get(k)
                if ziel is None: ziel = feste[k] = Stueck(f"fest_{'i' if t.innen else 'a'}{t.sicht}_{r}" + (f'_{t.gruppe}' if t.gruppe else ''), Netz(), t.sicht, innen=t.innen); ziel.rang = r; L.append(ziel)
                ziel.netz += n
            else: ziel = Stueck(t.name if r == min(teile_auf(t.netz, t.zusatz)) else f'{t.name}_{r}', n.kopie(), t.sicht, a, e, t.sichtbar, t.klick, t.zusatz, t.innen); ziel.rang = r; L.append(ziel)
            ziel.licht += licht.pop(t.name, [])
    assert not licht, licht.keys(); eltern = {s.eltern for s in L if s.eltern}
    for i, s in enumerate(L): s.ident = s.name if s.name in eltern else None; s.ort = (s.rang, 0 if s.ident else 1, i)
    L.sort(key=lambda s: s.ort); gesehen = set()
    for s in L:
        if s.ident: gesehen.add(s.ident)
        assert not s.eltern or s.eltern in gesehen, (s.name, s.eltern)
    return L


def schreibe_netze(L, ordner, lampen=(-1, -1, -1, -1), vorsilbe=''):
    """.o3d-Dateien und Zeilen für model.cfg. Liefert (Zeilen, Zählung)."""
    z, N_, F_, datei = [], 0, 0, 0
    for s in L:
        n = s.netz
        if not len(n): continue
        arten = {}; M = np.empty(len(n.T), int)
        for i, m in enumerate(n.mats):
            w = n.M == i
            if not w.any(): continue
            k = stoffart(m, s.zusatz); arten.setdefault(k, len(arten)); M[w] = arten[k]
        az, rahmen = bewegung(s.anim); stk = o3d.zerlege(n.P, n.N, n.U, n.T, M); namen = list(arten)
        for j, (P, N, U, T, Mj) in enumerate(stk):
            da = sorted(set(Mj)); um_ = {a: b for b, a in enumerate(da)}; saetze = [o3d.stoffsatz(namen[a][0], *SATZ[namen[a][1]]) for a in da]; f = f'{vorsilbe}{s.name}' + (f'_{j}' if len(stk) > 1 else ''); f = f.lower().replace('/', '_') + '.o3d'
            o3d.schreibe(os.path.join(ordner, f), P, N, U, T, A([um_[a] for a in Mj]), saetze, rahmen); datei += 1; N_ += len(P); F_ += len(T); z += ['[mesh]', f, '']
            if s.ident and j == 0: z += ['[mesh_ident]', vorsilbe + s.ident, '']
            z += ['[viewpoint]', str(s.sicht), '', '[illumination_interior]', *map(str, lampen if s.innen else (-1, -1, -1, -1)), '']
            if s.eltern: z += ['[animparent]', vorsilbe + s.eltern, '']
            if s.klick: z += ['[mouseevent]', s.klick, '']
            if s.sichtbar: z += ['[visible]', s.sichtbar[0], str(s.sichtbar[1]), '']
            z += az; zahl_ = {}
            for a in da: tex, art = namen[a]; k = zahl_.get(tex, 0); zahl_[tex] = k + 1; z += stoffzeilen(tex, art, k, s.zusatz)
            if j == 0: z += s.licht
    return z, dict(dateien=datei, punkte=N_, dreiecke=F_)
