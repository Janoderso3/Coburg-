"""Baut das OMSI-2-Paket des Vito. Aufruf: python paket.py <Zielordner> [modell] [texturen] [fahrzeug] (ohne Angabe: alles; farben = nur die Farbtafel)"""
import os, sys, time, pickle, shutil
import numpy as np
from PIL import Image
from netz import *
import bau, innenbau, tasten, omsi, licht, anbau as B, anzeigen, symbole, zusatz, dds, busdatei, festwerte, skripte, schriften, texturen as texturen_mod
from bau import Teil
from stoffe import S

A = np.asarray
FZ = os.path.join('Vehicles', 'MB_Vito_W447')


def teile():
    """Alle Teile, auf die Straße gestellt und um die Einfederung angehoben; dazu die Liste der Textfelder."""
    T1, o = bau.baue_aussen(); T2, t = innenbau.baue_innen(); T = T1 + T2; texte = []
    for name, n, var, schrift, (bw, tb, th), al, farbe, (sv, sw) in tasten.textfelder():
        i = len(texte); texte.append(dict(var=var, schrift=schrift, breite=tb, hoehe=th, bunt=0, farbe=farbe, lage={'m': 0, 'l': 1, 'r': 2}[al]))
        for j, w in enumerate(sw): T.append(Teil(name.lower() + (f'_{w}' if len(sw) > 1 else ''), n, 2, None, (), (sv, w), None, zusatz=dict(text=i, nummer=i), innen=True))
    # Kennzeichen vorn und hinten, Zielanzeige
    i = len(texte); texte.append(dict(var='Kennz_Text', schrift='Vito_Kennz_128', breite=1024, hoehe=128, bunt=1, farbe=(0, 0, 0), lage=0))
    for k, e in (('v', None), ('h', 'heckklappe')):
        q = next(t for t in T if t.name == 'kennz_' + k).netz; P, U = q.P, q.U; n = Netz(); u0, u1, b = 112 / 1024, 1008 / 1024, 128 / 216 * 1.0; X = lambda u, v: A([P[A(U)[:, 0].argmin()] * 0]) ; a = _ebene(P, U); qu = A([[a(u, v) for v in (.20, .20 + .72)] for u in (u0, u1)]); s = (u1 - u0) * .52 / (.72 * .110) * 128 / 1024; uv = A([[(.5 - s / 2, 0), (.5 - s / 2, 1)], [(.5 + s / 2, 0), (.5 + s / 2, 1)]]); nn = q.N.mean(0); n.flaeche('text', qu + nn * .0008, uv=uv, winkel=20, nach=tuple(nn)); T.append(Teil('kennz_text_' + k, n, 7, e, zusatz=dict(text=i, nummer=i)))
    i = len(texte); texte.append(dict(var='Ziel_Anzeige', schrift='Vito_LED_16', breite=512, hoehe=16, bunt=0, farbe=(200, 240, 60), lage=1)); z = next(t for t in T if t.name == 'zieltext'); z.zusatz = dict(text=i, nummer=i); z.netz.setze(U=z.netz.U * [96 / 512, 1])
    licht.anwenden(T); bau.strasse(T); h = verschiebe(0, 0, omsi.S0)
    for t in T:
        if any(a['var'].startswith(('Axle_', 'Wheel_')) for a in t.anim): continue
        t.netz = t.netz.kopie(h)
        for a in t.anim:
            if 'ort' in a: a['ort'] = tuple(A(a['ort']) + [0, 0, omsi.S0])
    return T, texte


def _ebene(P, U):
    """Affine Abbildung Bildkoordinate → Ort für ein ebenes Rechteck."""
    M, *_ = np.linalg.lstsq(np.c_[U, np.ones(len(U))], P, rcond=None); return lambda u, v: A([u, v, 1.]) @ M


def lampenflecke(T):
    """Lichtflecke [light_enh_2] und Lichtkegel aus den leuchtenden Teilen: Name des Trägerteils → Zeilen."""
    F = dict(licht_abblend=('Licht_Abblend', (255, 246, 226), .62, 1.0, 14, 60), licht_fern=('Licht_Fern', (255, 248, 232), .85, 1.0, 8, 50), licht_tfl=('Licht_Tag_{}', (255, 252, 244), .20, .55, 30, 80), licht_blinkv=(None, (255, 150, 30), .30, .8, 40, 90), licht_schluss=('Licht_Schluss', (255, 30, 18), .20, .45, 40, 90), licht_brems=('Licht_Brems', (255, 34, 20), .36, .85, 40, 90), licht_blinkh=(None, (255, 140, 20), .30, .8, 40, 90), licht_rueck=('Licht_Rueckfahr', (255, 250, 235), .30, .8, 30, 85), licht_nebel=('Licht_Nebel', (255, 30, 18), .42, 1.0, 30, 85))
    aus = {'karosserie': [], 'heckklappe': []}; z = omsi.zahl
    def fleck(t, var, rgb, gr, f, i, a, tc):
        n = t.netz; q = n.P[n.T]; k = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); fl = np.linalg.norm(k, axis=1); m = (q.mean(1) * fl[:, None]).sum(0) / fl.sum(); r = k.sum(0) / np.linalg.norm(k.sum(0)); r = r * [.4, 1, .2]; r /= np.linalg.norm(r); m = m + r * .03
        return ['[light_enh_2]', *map(z, m), *map(z, r), '0', '0', '1', '0', '2', *map(str, rgb), z(gr), z(i), z(a), var, z(f), '0.12', '1', '0', z(tc), '', '']
    for t in T:
        for k, (var, rgb, gr, f, i, a) in F.items():
            if t.name.startswith(k + '_') or t.name == k: s = t.name[-1].upper(); aus['karosserie'] += fleck(t, (var or 'Licht_Blink_{}').format(s), rgb, gr, f, i, a, .02 if 'tfl' in k else .06)
        if t.name == 'licht_brems3': aus['heckklappe'] += fleck(t, 'Licht_Brems', (255, 34, 20), .22, .6, 40, 90, .02)
    return aus


def modell(T, texte, ziel):
    """Model/*.o3d und Model/model.cfg."""
    ordner = os.path.join(ziel, FZ, 'Model'); os.makedirs(ordner, exist_ok=True); [os.remove(os.path.join(ordner, f)) for f in os.listdir(ordner)]; z = ['Mercedes-Benz Vito Tourer (W447, Modelljahr 2024), extralang - eigenes Modell', '', '[CTC]', 'Colorscheme', 'Texture\\Anstriche', '0', '', '[CTCTexture]', 'Lack', 'vito_lack.dds', '']
    for i, t in enumerate(texte): z += [f'Textfeld {i}', '[texttexture_enh]', t['var'], t['schrift'], str(t['breite']), str(t['hoehe']), str(t['bunt']), *map(str, t['farbe']), str(t['lage']), '1', '']
    z += ['[LOD]', '0', '']; li = lampenflecke(T); H = lambda *p: [omsi.zahl(v) for v in A(bau.punkt(p)) + [0, 0, omsi.S0]]
    li['karosserie'] += ['[interiorlight]', 'Innen_Vorn', '1.6', '255', '238', '214', *H(0, .60, 1.60), '', '[interiorlight]', 'Innen_Hinten', '2.2', '255', '238', '214', *H(0, -.55, 1.58), '', '[interiorlight]', 'Innen_Hinten', '2.2', '255', '238', '214', *H(0, -1.70, 1.58), '', '[interiorlight]', 'Innen_Glimm', '0.35', '150', '180', '255', *H(0, .70, 1.45), '',
                         '[spotlight]', *H(0, 2.50, .82), '0', '1', '-0.18', '255', '244', '222', '55', '20', '46', '', '[spotlight]', *H(0, 2.50, .84), '0', '1', '-0.05', '255', '248', '232', '140', '14', '34', '']
    L = omsi.ordne(T, li); q, zahl_ = omsi.schreibe_netze(L, ordner, (0, 1, 2, 3)); z += q; schreibe_text(os.path.join(ordner, 'model.cfg'), z); return zahl_, L


def schreibe_text(datei, zeilen):
    """Windows-1252 mit CRLF, keine Leerzeichen am Rand von Schlüsselwörtern."""
    t = zeilen if isinstance(zeilen, str) else '\n'.join(zeilen); os.makedirs(os.path.dirname(datei), exist_ok=True)
    with open(datei, 'wb') as f: f.write(t.replace('\r', '').replace('\n', '\r\n').encode('cp1252'))


# ---------------------------------------------------------------- Texturen
def bilder():
    """Alle Bilder des Pakets: Name → PIL-Bild."""
    leer = lambda: Image.new('RGBA', (8, 8), (255, 255, 255, 0)); B = bau.bilder(); [B.pop(k) for k in ('vito_rad', 'vito_spiegel')]; B.update(anzeigen.alle()); t = symbole.tafel(); B['vito_symbole'] = t; d = Image.new('RGBA', t.size, (10, 10, 12, 0)); d.putalpha(t.getchannel('A')); B['vito_symbole_d'] = d
    B.update(zusatz.regenbilder()); B.update(vito_schatten=licht.schattenbild(), vito_leder=licht.lederbild(), vito_linien=zusatz.linienbild(), vito_halt=zusatz.halttext().resize((512, 128), Image.LANCZOS), umgebung=zusatz.umgebung(), vito_klick=leer(), vito_text=leer(), vito_ziel=leer(), vito_kennz=B['vito_kennz'].resize((1024, 256), Image.LANCZOS)); return B


def _dds(auftrag):
    datei, bild, alpha = auftrag; return datei, dds.schreibe_roh(datei, bild) if os.path.basename(datei) in ('farben.dds', 'vito_schatten.dds') else dds.schreibe(datei, bild, alpha)


def texturen(ziel, prozesse=4):
    """Texture/*.dds und Texture/Anstriche/* (Lackierungen mit .cti). DXT1 ohne, DXT5 mit Alpha."""
    from concurrent.futures import ProcessPoolExecutor
    o = os.path.join(ziel, FZ, 'Texture'); a = os.path.join(o, 'Anstriche'); shutil.rmtree(o, ignore_errors=True); os.makedirs(a); L = [(os.path.join(o, k + '.dds'), b, b.mode == 'RGBA') for k, b in bilder().items()]
    for name, datei, art in busdatei.LACKE[1:]:
        b = texturen_mod.lackierung(art); b = b.resize((64, 64), Image.BOX) if art.startswith('uni') else b; L.append((os.path.join(a, datei), b, True)); schreibe_text(os.path.join(a, datei[:-4] + '.cti'), busdatei.cti(name, datei))
    with ProcessPoolExecutor(prozesse) as ex: g = dict(ex.map(_dds, L))
    return g


# ---------------------------------------------------------------- Fahrzeugdateien
def fahrzeug(ziel):
    """Skripte, .bus, Türen, Wege, Hofdatei, Schriften. Liefert die Befunde des Skriptgenerators."""
    o = os.path.join(ziel, FZ); m = open(os.path.join(o, 'Model', 'model.cfg'), encoding='cp1252').read(); kl = os.path.join(o, 'Sound', 'sound.cfg'); k = open(kl, encoding='cp1252').read() if os.path.exists(kl) else None; namen = sorted({l[6:] for l in m.replace('\r', '').split('\n') if l.startswith('Taste_')} | {'licht'})
    osc, b, u = skripte.baue(os.path.join(o, 'Script'), namen, festwerte.text() + '\n' + festwerte.text('116'), m, k); w = lambda n, t: schreibe_text(os.path.join(o, n), t); w('Script/vito_constfile.txt', festwerte.text())
    for q in festwerte.MOTOREN: w(f'Script/motor_{q}.txt', festwerte.text(q)); w(f'Vito_{q}CDI.bus', busdatei.bus(q) + busdatei.bus_skripte(q, osc))
    w('Model/paths.cfg', busdatei.wege()); w('Model/passengercabin.cfg', busdatei.kabine()); w('OVR_Rennsteig.hof', busdatei.hof()); schriften.alle(os.path.join(ziel, 'Fonts')); return osc, b, u


if __name__ == '__main__':
    ziel, was = sys.argv[1], set(sys.argv[2:]) or {'modell', 'texturen', 'fahrzeug', 'klang'}; t0 = time.time(); zeit = lambda *a: print(*a, f'{time.time() - t0:.1f} s', flush=True)
    if 'modell' in was: T, texte = teile(); z, L = modell(T, texte, ziel); zeit('Teile', len(T), 'Texte', len(texte), z)
    if 'farben' in was: dds.schreibe_roh(os.path.join(ziel, FZ, 'Texture', 'farben.dds'), __import__('stoffe').farbtafel()); zeit('Farbtafel')
    if 'texturen' in was: g = texturen(ziel); zeit('Texturen', len(g), f'{sum(g.values()) / 1e6:.0f} MB')
    if 'fahrzeug' in was: osc, b, u = fahrzeug(ziel); zeit('Skripte', len(osc), 'Befunde', len(b)); print('\n'.join(b))
    if 'klang' in was: n, s = __import__('klang').schreibe(os.path.join(ziel, FZ, 'Sound')); zeit('Klänge', n, f'{s:.0f} s')
