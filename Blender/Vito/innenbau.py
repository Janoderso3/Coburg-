"""Setzt Innenraum, Cockpit, Sitze, Tasten und Geräte zu Teilen zusammen."""
import numpy as np
from netz import *
import umriss as U, innen as I, cockpit as C, sitze as Z, ivu as V, tasten as Ta, zusatz as X
from bau import Teil
from shapely.geometry import box

A = np.asarray


def beide(n): q = Netz(); q += n; q += n.gespiegelt(); return q


def tuer_kleider():
    """Verkleidungen und Schmalseiten, die mit den Türen mitgehen: Name der Tür → Netz."""
    r = I.tuer_vorn(); r += I.tuerrand(A(U.TUER.exterior.coords)); s = I.tuer_schiebe(); s += I.tuerrand(A(U.SCHIEB.exterior.coords)); return dict(tuer_r=r, tuer_l=r.gespiegelt(), schiebetuer=s, heckklappe=I.heck_innen())


def baue_innen():
    """Alle Innenteile. Liefert (Teile, Tastenobjekt)."""
    T = []; dazu = lambda *a, **k: T.append(Teil(*a, **k)); W = I.seitenwaende(); k = Netz(); k += W['links'].gespiegelt(); k += W['rechts']; k += I.himmel_ganz(); sb = I.saeule_b(); sb += I.gurt_b(); k += beide(I.saeule_a()); k += beide(sb); k += beide(I.radkasten()); k += beide(I.hecksaeule()); k += beide(I.fussraum()); k += beide(I.flansch(A(U.TUER.exterior.coords))); k += I.flansch(A(U.SCHIEB.exterior.coords)); k += I.flansch_heck(); k += I.griffe(); dazu('kabine', k, 7); dazu('boden', I.boden(), 7)
    fa = beide(I.falz(A(U.TUER.exterior.coords))); fa += I.falz(A(U.SCHIEB.exterior.coords)); dazu('falz', fa, 7)
    for n, q in tuer_kleider().items(): dazu('innen_' + n, q, 7, n)
    se = Netz(); se += Z.sitz_fahrer().kopie(verschiebe(*Z.FAHRER, Z.ZB)); se += Z.doppelsitz().kopie(verschiebe(*Z.DOPPEL, Z.ZB)); sh = Z.sitz_hinten()
    for q in Z.REIHE1 + Z.REIHE2: se += sh.kopie(verschiebe(*q, Z.ZB))
    se.kasten_uv(.16, ['s_mitte']); dazu('sitze', se, 7); n, o = Z.armlehne(); m = verschiebe(*Z.FAHRER, Z.ZB); dazu('armlehne', n.kopie(m), 3, None, [dict(art='rot', ort=tuple(o + m[:3, 3]), achse=(1, 0, 0), var='Armlehne', faktor=78)], None, 'cp_armlehne')
    b = C.armaturenbrett(); b += C.duese_hoch(-.183); b += C.duese_hoch(.183); dazu('brett', b, 7); g, gl = C.innenspiegel(); dazu('innenspiegel', g, 3); dazu('innenspiegelglas', X.spiegelbild(gl, (1, 0, 0), (0, 0, 1)), 2, zusatz=dict(spiegel='i'))
    t = Ta.alle(); T += t.T; t.symbolteile = []
    E = dict(brett=None, lenkrad='lenkrad', dach=None, raum=None, tuer='tuer_l')
    for g_, q in t.symbole.items(): T.append(Teil('symbole_' + g_, q, 2, E[g_])); n = q.umbenannt(symbol='symbol_an', symbol_d='symbol_an'); n.setze(P=n.P + n.N * .00015); T.append(Teil('symbole_nacht_' + g_, n, 2, E[g_], (), ('Licht_Instrumente', 1)))
    T += [Teil(f'mbux_{i}', C.bildschirm(), 2, None, (), ('MB_Seite', i), zusatz=dict(seite=i)) for i in range(8)]; T.append(Teil('kamerabild', X.kamerabild(), 2, None, (), ('MB_Seite', 6), zusatz=dict(spiegel='k'))); T += [Teil(f'kameralinie_{i}', q, 2, None, (), ('Kamera_Linie', i)) for i, q in X.linien()]
    for d, seite, v in (('tft', (Ta.Z.TW / 2, 278, .96), 'TFT_Auf_'), ('mbux', (128, 192, .74), 'MB_Auf_')):
        m, u0, v0, B, H, hoch = Ta.EBENE[d]; T += [Teil(f'tuerbild_{d}_{k}', q, 2, None, (), (v + k, 1)) for k, q in X.tuerzeichen((m(), u0, v0, B, H), Ta.Z.SEITE[d], *seite, h=hoch + .0004).items()]
    T.append(Teil('zahlteller', X.zahlteller(), 3))
    T.append(Teil('zieltext', V.ziel_text(), 7)); T.append(Teil('zielmaske', V.ziel_maske(), 7))
    for q in T: q.innen = True
    return T, t
