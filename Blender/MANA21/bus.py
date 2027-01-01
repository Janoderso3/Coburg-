"""MAN Lion's City A21 der SÜC Bus und Aquaria GmbH, Coburg – alles zusammen: Netze bauen, in Blender setzen, bewegen, ausgeben.
Volle Datei:              python bus.py --glb man_a21_suec_voll.glb [--blend datei]
Mit gerechnetem Licht:    python bus.py --fein --blend fein.blend; python backen.py fein.blend licht.npz; python bus.py --aus fein.blend --licht licht.npz --glb betrachter.glb"""
import argparse, json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haut as H, aussen as AU, tueren as TU, raeder as RA, anbau as AB, schilder as SC, farben
from netz import Netz, verschiebe

NAME = 'MAN_A21_SUEC'


FEIN = {'Innenraum': (.14, .60), 'Fahrerplatz': (.05, .25), 'Karosserie': (.30, 1.0), 'Unterboden': (.30, 1.0), 'Tuerrahmen_1': (.20, .6), 'Tuerrahmen_2': (.20, .6), 'Rampe': (.12, .4)}      # Kantenlänge ebener und übriger Flächen, wenn Licht eingerechnet wird


def netze(innen=True, fein=False):
    """Alle Teile als {Name: (Netz, Drehpunkt, Eltern)}. Eltern „Aufbau“ = federt und kniet, „Bus“ = bleibt auf der Straße."""
    T = {}; k = AU.blech(); k += AU.dach(); k += AB.beschriftung(); k += AB.kennzeichen(); T['Karosserie'] = (k, (0, 0, 0), 'Aufbau'); T['Unterboden'] = (AU.unten(), (0, 0, 0), 'Aufbau')
    for t in (1, 2):
        T[f'Tuerrahmen_{t}'] = (TU.rahmen_fest(t), (0, 0, 0), 'Aufbau')
        for v, s in ((True, 'v'), (False, 'h')):
            n, o, _, _ = TU.fluegel(t, v); T[f'Tuer_{t}{s}'] = (n, o, 'Aufbau'); n, o = TU.saeule(t, v); T[f'Tuer_{t}{s}_Saeule'] = (n, o, 'Aufbau')
    for s in 'RL':
        n, o, a = AB.spiegel(s); T['Spiegel_' + s] = (n, o, 'Aufbau', dict(spiegel=a)); n, o, a = AB.wischer(s); T['Wischer_' + s] = (n, o, 'Aufbau', dict(achse=[float(v) for v in a]))
        x = 1.105 * (1 if s == 'R' else -1); v = 1 if s == 'R' else -1; T['Lenkung_V' + s] = (Netz(), (x, H.YV, H.RAD), 'Bus'); T['Rad_V' + s] = (RA.rad(v).kopie(verschiebe(x, H.YV, H.RAD)), (x, H.YV, H.RAD), 'Lenkung_V' + s); T['Rad_H' + s] = (RA.rad(v, True).kopie(verschiebe(x, H.YH, H.RAD)), (x, H.YH, H.RAD), 'Bus')
    for n, q in AB.anzeigen().items(): T[n] = (q, (0, 0, 0), 'Aufbau')
    if innen:
        import innen as IN, fahrerplatz as FP
        T['Innenraum'] = (IN.alles(), (0, 0, 0), 'Aufbau'); T['Fahrerplatz'] = (FP.alles(), (0, 0, 0), 'Aufbau'); T['Lenksaeule'] = (Netz(), FP.LR, 'Aufbau', dict(neigung=float(FP.NL))); T['Lenkrad'] = (FP.rad().kopie(verschiebe(*FP.LR)), FP.LR, 'Lenksaeule')
        for n, (q, l, x) in FP.teile().items(): T[n] = (q.kopie(verschiebe(*l[:3, 3])), l[:3, 3], 'Aufbau', x, l[:3, :3])      # bewegliche Teile in eigenen Achsen
        d = IN.RAMPE['dreh']; w = 180 + math.degrees(math.asin((d[2] - .155) / (d[0] - IN.RAMPE['x'][0]))); T['Rampe'] = (IN.rampe(), d, 'Aufbau', dict(winkel=w))
    if fein:
        import teilen as TE
        for n, (a, b) in FEIN.items():
            if n in T: T[n] = (TE.fein(TE.ebenen(T[n][0], a), b), *T[n][1:])
    return T


def baue(innen=True, laut=True, fein=False):
    import nachblender as NB
    from mathutils import Matrix
    t = time.time(); T = netze(innen, fein); d = sum(len(e[0]) for e in T.values()); laut and print('Netze', round(time.time() - t, 1), 's,', d, 'Dreiecke', flush=True)
    NB.leeren(); br = SC.bilder()
    if innen: import tafeln as TA; br.update(TA.bilder())
    namen = {m for e in T.values() for m in e[0].mats}; fehlt = namen - set(farben.S); assert not fehlt, fehlt; M = NB.stoffe(br, namen); root = NB.leer(NAME); auf = NB.leer('Aufbau', root); O = {'Bus': root, 'Aufbau': auf}
    for n, e in T.items():
        O[n] = o = NB.objekt(n, e[0], M, O[e[2]], e[1])
        for k, v in (e[3] if len(e) > 3 else {}).items(): o[k] = v
        if len(e) > 4: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix([[float(v) for v in z] for z in e[4]]).to_quaternion()
    if innen: O['Lenksaeule'].rotation_euler = (math.radians(O['Lenksaeule']['neigung']), 0, 0)      # das Lenkrad dreht um die eigene z-Achse
    angaben(root, M); laut and print('Blender', round(time.time() - t, 1), 's', flush=True); return O, M


def angaben(root, M):
    """Zusatzangaben am Wurzelknoten: schaltbare Lichter, Ziele, Maße, Kamerapunkte (Fahrzeugkoordinaten x rechts, y vorn, z oben)."""
    L = {}
    for n, m in M.items():
        if n.startswith('Licht_'): s = farben.S[n]; L[n] = dict(farbe=[1, 1, 1] if s['licht'] == 'bild' else [round(float(v), 4) for v in s['licht']], staerke=float(s['stark']), an=bool(s['an']))
    root['lichter'] = json.dumps(L, ensure_ascii=False); root['ziele'] = json.dumps([list(z) for z in SC.ZIELE], ensure_ascii=False); root['zielzeilen'] = len(SC.ZIELE)
    root['masse'] = json.dumps(dict(laenge=11.98, breite=2.50, hoehe=2.88, radstand=5.875, rad=H.RAD, achse_vorn=H.YV, achse_hinten=H.YH)); root['auge'] = [-.735, 4.56, 1.86]


if __name__ == '__main__':
    import bpy
    import bewegung as BW
    ap = argparse.ArgumentParser(); [ap.add_argument(q) for q in ('--blend', '--glb', '--nur', '--aus', '--licht')]; ap.add_argument('--fein', action='store_true'); a = ap.parse_args()
    if a.aus: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.aus))
    else: O, M = baue(a.nur != 'aussen', fein=a.fein); BW.bewegungen(O)
    if a.licht: import backen; backen.anlegen(a.licht)
    if a.blend: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    if a.glb: BW.exportiere(os.path.abspath(a.glb), bool(a.licht)); print('GLB', round(os.path.getsize(a.glb) / 1e6, 1), 'MB')
