"""Baut das OMSI-2-Paket des Citaro C2. Aufruf: python paket.py <Zielordner> [modell] [texturen] [fahrzeug] [klang] (ohne Angabe: alles).
Gleicher Weg wie beim Vito (../Vito/paket.py): Teile → eingerechnetes Licht → .o3d und model.cfg, Texturen als .dds, Skripte, .bus, Hofdatei, Schriften, Klänge."""
import os, sys, time, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import haut                                                     # setzt den Pfad zu den gemeinsamen Modulen
from netz import Netz, verschiebe, einheit
import merk, omsi, licht, dds, skripte
import bau, busdatei, festwerte, leuchtschrift, regen, schilder, tafeln, texturen as TX
from stoffe import S, farbtafel

A = np.asarray
HIER = os.path.dirname(os.path.abspath(__file__)); WAGEN = 'MB_Citaro_C2'; FZ = os.path.join('Vehicles', WAGEN); BUS = 'Citaro_C2.bus'; HOF = 'coburg.hof'

# ---------------------------------------------------------------- Einstellungen der gemeinsamen Module
omsi.MIT_GLANZ = {'farben.dds': 1, **{f'c2_{n}.dds': 1 for n in ('glas', 'glasklar', 'glastuer', 'glasheck', 'glasziel', 'lampenglas', 'acryl', 'punktglas')}}
licht.AUGE = tuple(bau.AUGE); licht.KASTEN = (1.2, -1.10, 4.25, .30, 4.85, 2.55); licht.GLANZ_AB = 3.9; licht.ZEIGE = {}; licht.HAUT = ('boden', 'podest', 'sitzstoff', 'decke_loch', 'fsitz', 'riffel'); licht.HAUT_KANTE = .095
licht.DURCH = dict(glas=(.56, .62, .61), glas_front=(.88, .92, .91), glas_tuer=(.70, .76, .75), glas_heck=(.45, .50, .49), glas_dunkel=(.32, .34, .34), glas_ziel=(.7, .7, .7), glas_anzeige=(.7, .7, .7), glas_lampe=(.9, .9, .9), acryl=(.92, .94, .94), punktglas=(.84, .87, .87))
licht.kante_innen = lambda p: np.where(p[:, 1] > 4.3, .070, .140); licht.kante_aussen = lambda p: np.full(len(p), .260)
skripte.HIER, skripte.VORSILBE, skripte.WAGEN, skripte.FELDER = HIER, 'c2', 'Mercedes-Benz Citaro C2 (O 530)', ()
skripte.TASTATUR = {k: v for k, v in skripte.TASTATUR.items() if k not in ('wahl_p', 'gang_plus', 'gang_minus', 'beifahrertuer', 'heckklappe_umschalten', 'verriegeln_umschalten', 'tempomat_taste', 'ticket_taste')} | dict(
    schiebetuer_umschalten=['bus_dooraft', 'cp_taster_door2'], tuer1_umschalten=['bus_doorfront0', 'cp_taster_door0'], tuer2_umschalten=['bus_doorfront1', 'cp_taster_door1'], feststellbremse_taste=['parking_brake_toggle', 'kw_parkbremse_toggle'], haltebremse_taste=['haltestellenbremse_toggle', 'bus_20h-switch', 'bus_20h_switch'])


def teile():
    """Alle Teile mit eingerechnetem Licht, auf die Straße gestellt und um die Einfederung angehoben; dazu Textfelder und Lampen."""
    T, texte, flecke = bau.teile(); licht.anwenden(T); bau.strasse(T); h = verschiebe(0, 0, omsi.S0)
    for t in T:
        if any(a['var'].startswith(('Axle_', 'Wheel_')) for a in t.anim): continue
        t.netz = t.netz.kopie(h)
        for a in t.anim:
            if 'ort' in a: a['ort'] = tuple(A(a['ort']) + [0, 0, omsi.S0])
    return T, texte, flecke


# ---------------------------------------------------------------- Lichtflecke
# Lampenart → Farbe, Größe (m), Stärke, innerer und äußerer Winkel, Zeitkonstante
FLECK = dict(Abblend=((255, 250, 238), .60, 1.0, 14, 62, .05), Fern=((255, 250, 240), .82, 1.0, 8, 50, .05), Nebel=((255, 248, 232), .34, .8, 20, 76, .05), Tag=((255, 252, 246), .26, .6, 30, 82, .02), Blinker=((255, 150, 30), .28, .8, 40, 90, .03), Blinker_hinten=((255, 140, 20), .30, .8, 40, 90, .03), Rueckfahr=((255, 250, 238), .30, .8, 30, 85, .03), Nebelschluss=((255, 30, 18), .42, 1.0, 30, 85, .03), Bremse=((255, 34, 20), .36, .85, 40, 90, .02), Bremse_oben=((255, 34, 20), .30, .75, 40, 90, .02), Schluss=((255, 30, 18), .20, .45, 40, 90, .03), Umriss_vorn=((255, 250, 238), .09, .5, 50, 90, .03))


def haufen(n, weit=.35):
    """Getrennt sitzende Lampen eines Netzes: Liste von Netzen"""
    c = n.P[n.T].mean(1); g = np.zeros(len(c), int); frei = np.ones(len(c), bool); k = 0
    while frei.any():
        k += 1; w = np.zeros(len(c), bool); w[np.flatnonzero(frei)[0]] = True
        while True:
            neu = frei & ~w & (np.abs(c[:, None] - c[w][None, ::max(1, w.sum() // 60)]).max(2).min(1) < weit)
            if not neu.any(): break
            w |= neu
        g[w] = k; frei &= ~w
    return [n.auswahl(g == i) for i in range(1, k + 1)]


def lampenflecke(flecke):
    """[light_enh_2] je Lampe: Mitte und Richtung aus der leuchtenden Fläche"""
    z, q = omsi.zahl, []
    for (art, var, _), netz in flecke.items():
        if art not in FLECK: continue
        rgb, gr, f, i, a, tc = FLECK[art]
        for n in haufen(netz):
            e = n.P[n.T]; k = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); fl = np.linalg.norm(k, axis=1); m = (e.mean(1) * fl[:, None]).sum(0) / fl.sum() + [0, 0, omsi.S0]; r = einheit(k.sum(0)); r = einheit(r * [.5 if abs(r[1]) > .5 else 1, 1, .2]); m = m + r * .03
            q += ['[light_enh_2]', *map(z, m), *map(z, r), '0', '0', '1', '0', '2', *map(str, rgb), z(gr), z(i), z(a), var, z(f), '0.12', '1', '0', z(tc), '', '']
    return q


def schreibe_text(datei, zeilen):
    """Windows-1252 mit CRLF."""
    t = zeilen if isinstance(zeilen, str) else '\n'.join(zeilen); os.makedirs(os.path.dirname(datei), exist_ok=True)
    with open(datei, 'wb') as f: f.write(t.replace('\r', '').replace('\n', '\r\n').encode('cp1252'))


def modell(T, texte, flecke, ziel):
    """Model/*.o3d und Model/model.cfg."""
    ordner = os.path.join(ziel, FZ, 'Model'); os.makedirs(ordner, exist_ok=True); [os.remove(os.path.join(ordner, f)) for f in os.listdir(ordner)]; z = ['Mercedes-Benz Citaro C2, Solobus 12 m mit zwei Türen - eigenes Modell', '']
    for i, t in enumerate(texte): z += [f'Textfeld {i}', '[texttexture_enh]', t['var'], t['schrift'], str(t['breite']), str(t['hoehe']), str(t['bunt']), *map(str, t['farbe']), str(t['lage']), '1', '']
    z += ['[LOD]', '0', '']; H = lambda *p: [omsi.zahl(v) for v in A(p) + [0, 0, omsi.S0]]; li = lampenflecke(flecke)
    for var, weit, farbe, ort in (('Innen_Vorn', 1.5, (255, 246, 230), (-.35, 5.05, 2.45)), ('Innen_Hinten', 2.5, (250, 246, 236), (0, 2.55, 2.42)), ('Innen_Hinten', 2.5, (250, 246, 236), (0, -.75, 2.42)), ('Innen_Hinten', 2.5, (250, 246, 236), (0, -4.05, 2.42))): li += ['[interiorlight]', var, str(weit), *map(str, farbe), *H(*ort), '']
    li += ['[spotlight]', *H(0, 5.95, .63), '0', '1', '-0.13', '255', '248', '234', '58', '20', '47', '', '[spotlight]', *H(0, 5.95, .64), '0', '1', '-0.04', '255', '250', '238', '150', '14', '34', '']
    L = omsi.ordne(T, {next(t.name for t in T if t.name.startswith('karosserie')): li}); q, zahl_ = omsi.schreibe_netze(L, ordner, (0, 1, 2, 3)); schreibe_text(os.path.join(ordner, 'model.cfg'), z + q); return zahl_, L


# ---------------------------------------------------------------- Texturen
def umgebung(n=256):
    """Kugelförmiges Spiegelbild der Umgebung: dunkler Boden, heller Horizont, Himmel (in Direct3D liegt der Himmel unten im Bild)."""
    y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1; r = np.clip(np.hypot(u, v), 0, 1); h = v * np.sqrt(np.clip(2 - r ** 2, 0, None)) * .72; w = sum(np.sin(u * a + v * b + c) * d for a, b, c, d in np.random.default_rng(2).uniform((2, 6, 0, .2), (9, 16, 6, 1), (9, 4)))
    hi = np.stack([np.interp(h, [0, .10, .45, 1], c) for c in ((226, 188, 134, 96), (232, 206, 168, 136), (236, 224, 206, 184))], -1); hi += (np.clip(w, 0, 3) * 13 * (h > .1))[..., None]; bo = np.stack([np.interp(h, [-1, -.25, -.03, 0], c) for c in ((34, 52, 74, 120), (35, 52, 74, 120), (37, 52, 72, 118))], -1); g = np.clip((h + .015) / .03, 0, 1)[..., None]; return Image.fromarray(np.clip(bo * (1 - g) + hi * g, 0, 255).astype(np.uint8), 'RGB').filter(ImageFilter.GaussianBlur(1.2))


def ledmaske(n=4, p=32):
    """Lochblende der Zielanzeigen: 4 × 4 Leuchtpunkte je Kachel, dazwischen dunkel"""
    y, x = np.mgrid[0:p, 0:p] + .5; r = np.hypot(x - p / 2, y - p / 2); m = np.zeros((n * p, n * p, 4), np.uint8); m[..., :3] = (9, 8, 7); m[..., 3] = np.tile(np.clip((r - p * .42) * .7 + .5, 0, 1) * 225, (n, n)).astype(np.uint8); return Image.fromarray(m, 'RGBA')


def stopbild():
    """Rotes Feld „STOP“ auf den Bildschirmen im Fahrgastraum (266 × 110 Bildpunkte des Schirms)"""
    im = Image.new('RGB', (532, 220), TX.HELL); d = ImageDraw.Draw(im); d.rounded_rectangle([1, 1, 530, 218], 32, fill=TX.ROT); d.text((266, 110), 'STOP', fill=(255, 255, 255), font=TX.F(132, 'Bold'), anchor='mm'); return im


def zweier(im):
    """Kanten auf Zweierpotenzen: kaum zu große Bilder etwas kleiner, alle anderen größer"""
    f = lambda v: next(2 ** k for k in range(3, 13) if 2 ** k * 1.10 >= v); g = (f(im.width), f(im.height)); return im if g == im.size else im.resize(g, Image.LANCZOS)


def bilder():
    """Alle Bilder des Pakets: Name → PIL-Bild. Bildschirme ohne Text, den schreiben die Textfelder."""
    leer = lambda: Image.new('RGBA', (8, 8), (255, 255, 255, 0)); B = TX.bilder(text=False); B.update(tafeln.bilder(text=False)); B.update(regen.bilder()); B.pop('c2_spiegel')
    B.update(c2_kennz=schilder.bilder()['c2_kennz'], c2_ledmaske=ledmaske(), c2_stop=stopbild(), c2_schatten=licht.schattenbild(), c2_text=leer(), c2_klick=leer(), umgebung=umgebung(), farben=farbtafel()); return {k: zweier(b) for k, b in B.items()}


def _dds(auftrag):
    datei, bild, alpha = auftrag; return datei, dds.schreibe_roh(datei, bild) if datei.endswith(('farben.dds', 'schatten.dds')) else dds.schreibe(datei, bild, alpha)


def texturen(ziel, prozesse=4):
    """Texture/*.dds: DXT1 ohne, DXT5 mit Alpha, Farbtafel und Schatten verlustfrei"""
    from concurrent.futures import ProcessPoolExecutor
    o = os.path.join(ziel, FZ, 'Texture'); shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    with ProcessPoolExecutor(prozesse) as ex: return dict(ex.map(_dds, [(os.path.join(o, k + '.dds'), b, b.mode == 'RGBA') for k, b in bilder().items()]))


# ---------------------------------------------------------------- Fahrzeugdateien
def fahrzeug(ziel):
    """Skripte, .bus, Wege, Hofdatei, Schriften. Liefert die Befunde des Skriptgenerators und fehlende oder überzählige Texturen."""
    o = os.path.join(ziel, FZ); m = open(os.path.join(o, 'Model', 'model.cfg'), encoding='cp1252').read().replace('\r', ''); kl = os.path.join(o, 'Sound', 'sound.cfg'); k = open(kl, encoding='cp1252').read() if os.path.exists(kl) else None
    namen = sorted({l[6:] for l in m.split('\n') if l.startswith('Taste_')} | {'licht'}); osc, b, u = skripte.baue(os.path.join(o, 'Script'), namen, festwerte.text(), m, k); w = lambda n, t: schreibe_text(os.path.join(o, n), t)
    w(BUS, busdatei.bus() + busdatei.bus_skripte(osc)); w('Model/paths.cfg', busdatei.wege()); w('Model/passengercabin.cfg', busdatei.kabine()); w(HOF, busdatei.hof()); leuchtschrift.alle(os.path.join(ziel, 'Fonts'))
    t = os.path.join(o, 'Texture')
    if os.path.isdir(t): da = set(os.listdir(t)); soll = {l for l in m.split('\n') if l.endswith('.dds')}; b = b + [f'Textur fehlt: {n}' for n in sorted(soll - da)] + [f'Textur unbenutzt: {n}' for n in sorted(da - soll)]
    return osc, b, u


if __name__ == '__main__':
    ziel, was = sys.argv[1], set(sys.argv[2:]) or {'modell', 'texturen', 'fahrzeug', 'klang'}; t0 = time.time(); zeit = lambda *a: print(*a, f'{time.time() - t0:.1f} s', flush=True)
    if 'klang' in was: n, s = __import__('klang').schreibe(os.path.join(ziel, FZ, 'Sound')); zeit('Klänge', n, f'{s:.0f} s')
    if 'modell' in was: T, texte, flecke = teile(); z, L = modell(T, texte, flecke, ziel); zeit('Teile', len(T), 'Texte', len(texte), z)
    if 'texturen' in was: g = texturen(ziel); zeit('Texturen', len(g), f'{sum(g.values()) / 1e6:.0f} MB')
    if 'fahrzeug' in was: osc, b, u = fahrzeug(ziel); zeit('Skripte', len(osc), 'Befunde', len(b)); print('\n'.join(b))
