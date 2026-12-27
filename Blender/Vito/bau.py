"""Baut alle Teile des Vito und fasst sie zu benannten, beweglichen Baugruppen zusammen."""
import numpy as np
from netz import *
import form as F, umriss as U, karosse as K, anbau as B, lampe as LA, texturen as X, zusatz as W
from stoffe import S, farb_uv, grund, ist_uni

A = np.asarray


class Teil:
    """Ein Objekt des Modells. sicht: 1 außen, 2 innen, 4 KI (Summe). anim: Liste aus dict(art 'rot'/'trans', ort, achse, var, faktor, …).
    sichtbar: (Variable, Wert). klick: Auslöser bei Mausklick."""
    def __init__(s, name, netz, sicht=7, eltern=None, anim=(), sichtbar=None, klick=None, licht=None, schatten=False, zusatz=None, gruppe=0, innen=False):
        s.name, s.netz, s.sicht, s.eltern, s.anim, s.sichtbar, s.klick, s.licht, s.schatten, s.zusatz, s.gruppe = name, netz, sicht, eltern, list(anim), sichtbar, klick, licht, schatten, zusatz or {}, gruppe; s.innen = innen


def uv_setzen(n, uni=True):
    """Bildkoordinaten: Lack nach Lage, einfarbige Stoffe auf ihre Zeile der Farbtafel (uni=False: dort steht schon das eingerechnete Licht)."""
    for m in list(n.mats):
        if m == 'lack_s': n.uv(X.lack_uv('s'), [m])
        elif m == 'lack_h': n.uv(X.lack_uv('h'), [m])
        elif m == 'lack_v': n.uv(X.lack_uv('v'), [m])
        elif m == 'lack_m': n.uv(X.lack_uv('m'), [m])
        elif m == 'lack_o': n.uv(X.lack_uv('d'), [m])
        elif m == 'rueckleuchte': n.uv(X.leuchte_uv, [m])
        elif m in S and ist_uni(m) and (uni or S[m]['leucht'] >= 1): u = farb_uv(m); n.uv(lambda P, N, u=u: np.tile(u, (len(P), 1)), [m])
    return n


def getrennt(n):
    """Punkte, die von mehreren Stoffen benutzt werden, verdoppeln (jeder Stoff bekommt eigene Bildkoordinaten)."""
    q = Netz()
    for m in n.mats:
        a = n.nur(m)
        if len(a): q += a.kopie()
    return q


def baue_aussen():
    """Alle Außenteile. Liefert Liste von Teil."""
    T = []; dazu = lambda *a, **k: T.append(Teil(*a, **k)); S_, V, H, Bs = K.rohflaechen(); D = K.seitenteile(S_, V, H); E = K.frontteile(V); Hk, bh = K.heckteile(H, Bs); ss = K.stoss_seite(S_, H)
    def mit_kante(*q, t=.012, r=.0015):
        n = Netz()
        for a in q: n += a
        k = kante(n, t, r, wo=K.NAHT, tief='fuge'); n += k; return n
    beide = lambda n: (lambda m: (m.anhang(n), m.anhang(n.gespiegelt()), m)[2])(Netz())
    # feste Karosserie
    ka = Netz(); ka += beide(mit_kante(D['kotfluegel'])); ka += mit_kante(D['wand_r'], D['f2r_rand'], D['dreieckrand']); ka += mit_kante(D['wand_l'], D['f1l_rand'], D['f2l_rand'], D['dreieckrand']).gespiegelt(); dach = Netz().flaeche('lack_o', K.dachgitter()); ka += K.ganz(dach); dk = K.dachkanal(); ka += beide(dk); ka += B.schiene(); ka += beide(B.seitenblinker())
    st = mit_kante(bh, ss); fr = mit_kante(E['maul'], E['stoss_v']); ka += beide(st); ka += beide(fr); ka += beide(B.lufteinlass(E)); ka += beide(B.grill()); ka += B.stern_vorn(); ka += B.frontschild(); ka += B.front_sensoren(); ka += K.windlauf(); g, r = K.scheibenteile(); ka += r
    hd, yh = B.heck_details(bh); ka += hd; tr_ = np.r_[A(U.TUER.exterior.coords)]; ka += beide(B.dichtung_seite(tr_)); ka += B.dichtung_seite(A(U.SCHIEB.exterior.coords)); ka += beide(B.rahmen_heck()); ka += beide(B.dichtung_seite(U.D_KANTE[U.D_KANTE[:, 1] < 1.70], .05, .016)); ka += beide(B.nahtband(F.YN_H, .655, 1.700, 'lack_s')); ka += beide(B.nahtband(F.YN_H, .185, .632, 'plaste')); ka += beide(B.nahtband(F.YN_V, .735, 1.17, 'lack_s')); hf = U.haubenfuge(); ka += beide(B.dichtung_seite(hf[(hf[:, 0] < 2.02) & (hf[:, 0] > 1.70)], .05, .012)); dazu('karosserie', ka)
    # Haube
    hb = K.ganz(Netz().flaeche('lack_m', K.haube())); hb += kante(hb, .014, .0015, tief='fuge'); dazu('haube', hb, anim=[dict(art='rot', ort=(0, 1.74, 1.17), achse=(1, 0, 0), var='Haube', faktor=55)])
    # Türen vorn
    tr = mit_kante(D['tuer'], D['tuerrahmen']); tr += B.griff(.485, .275, 1.027, .008); tl = mit_kante(D['tuer_l'], D['tuerrahmen']); tl += B.griff(.485, .275, 1.027, .008); tl = tl.gespiegelt(); sp, sg, sb, mi, be = B.aussenspiegel()
    dr = dict(art='rot', ort=(.93, 1.205, .7), achse=(0, 0, 1), var='Tuer_FR', faktor=68); dl = dict(art='rot', ort=(-.93, 1.205, .7), achse=(0, 0, 1), var='Tuer_FL', faktor=-68)
    dazu('tuer_r', tr, anim=[dr]); dazu('tuer_l', tl, anim=[dl])
    for s, n in ((1, 'r'), (-1, 'l')):
        q = (lambda a: a) if s > 0 else (lambda a: a.gespiegelt()); kl = dict(art='rot', ort=(s * .90, 1.11, 1.12), achse=(0, 0, 1), var='Spiegel_Klappen', faktor=s * 62); dazu('spiegel_' + n, q(sp), eltern='tuer_' + n, anim=[kl]); dazu('spiegelblinker_' + n, q(sb), eltern='spiegel_' + n); dazu('spiegelglas_' + n, W.spiegelbild(q(sg), (1, 0, 0), (0, 0, 1)), eltern='spiegel_' + n, zusatz=dict(spiegel=n))
    # Schiebetür rechts: schwenkt 60 mm aus und läuft 0,86 m nach hinten
    sc = mit_kante(D['schiebe'], D['f1r_rand']); sc += B.griff(.055, -.165, 1.040, .004); sa = [dict(art='trans', achse=(1, 0, 0), var='Schiebetuer_Raus', faktor=.062), dict(art='trans', achse=(0, 1, 0), var='Schiebetuer_Weg', faktor=-.905)]; dazu('schiebetuer', sc, anim=sa)
    # Heckklappe
    kl = Netz(); k0 = Netz(); k0 += Hk['klappe_oben']; k0 += Hk['klappe_unten']; k0 += Hk['heck_rand']; k0 += kante(k0, .014, .0015, wo=K.NAHT, tief='fuge'); kl += beide(k0); y = float(B.hinten_y(0, .949)); sh = B.stern(.057, 0, .949); kl.anhang(sh, verschiebe(0, y - .001, 0) @ um((0, 0, 0), drehe('z', 180))); kl.quader('plaste', (.53, .012, .118), (0, yh - .006, .6355), .004)
    ha = [dict(art='rot', ort=(0, -2.485, 1.700), achse=(1, 0, 0), var='Heckklappe', faktor=-82)]; dazu('heckklappe', kl, anim=ha); dazu('kennz_h', B.schild(yh - .0125, .6355, False), eltern='heckklappe'); dazu('kennz_v', B.schild(float(B.vorn_y(0., .519)) + .0065, .518))
    b3 = beide(Hk['brems3'].kopie().umbenannt(rotglas='reflektor')); dazu('brems3', b3, eltern='heckklappe'); b4 = b3.kopie().umbenannt(reflektor='licht_r2'); b4.setze(P=b4.P + b4.N * .0010); dazu('licht_brems3', b4, eltern='heckklappe', sichtbar=('Licht_Brems', 1))
    # Leuchten
    fest, L1, orte = LA.scheinwerfer(E); glas = E['lampe_glas'].kopie(); rl, L2 = B.rueckleuchte(Hk['rueck_glas']); lam = beide(fest); lam += beide(rl); dazu('leuchten', lam); T_orte = orte
    for s, n in ((1, 'R'), (-1, 'L')):
        q = (lambda a: a) if s > 0 else (lambda a: a.gespiegelt())
        for k, v, var in (('abblend', L1['abblend'], 'Licht_Abblend'), ('fern', L1['fern'], 'Licht_Fern'), ('blinkv', L1['blink'], 'Licht_Blink_' + n), ('tfl', L1['tfl'], 'Licht_Tag_' + n), ('schluss', L2['schluss'], 'Licht_Schluss'), ('brems', L2['brems'], 'Licht_Brems'), ('blinkh', L2['blink'], 'Licht_Blink_' + n), ('rueck', L2['rueck'], 'Licht_Rueckfahr'), ('nebel', L2['nebel'], 'Licht_Nebel')):
            dazu(f'licht_{k}_{n.lower()}', q(v), sichtbar=(var, 1))
    # Räder und Bremsen
    r = B.rad(); bv, bh_ = B.bremse(), B.bremse(False)
    for i, (y, z, sw, q) in enumerate(((F.YV, F.ZRV, F.SPV, bv), (F.YH, F.ZRH, F.SPH, bh_))):
        for s, n in ((1, 'R'), (-1, 'L')):
            m = verschiebe(s * sw / 2, y, z) @ (np.eye(4) if s > 0 else drehe('z', 180)); fed = dict(art='trans', achse=(0, 0, 1), var=f'Axle_Suspension_{i}_{n}', faktor=1.0); le = [dict(art='rot', ort=(s * sw / 2, y, z), achse=(0, 0, 1), var=f'Axle_Steering_{i}_{n}', faktor=-57.29578)] if i == 0 else []; dazu(f'bremse_{i}{n.lower()}', q.kopie(verschiebe(s * sw / 2, y, z) if s > 0 else verschiebe(s * sw / 2, y, z) @ streck(-1, 1, 1)), anim=[fed] + le)
            dazu(f'rad_{i}{n.lower()}', r.kopie(m), anim=[fed] + le + [dict(art='rot', ort=(s * sw / 2, y, z), achse=(1, 0, 0), var=f'Wheel_Rotation_{i}_{n}', faktor=-57.29578)])
    ub = B.unterboden(); ub += beide(B.radhaus(True)); ub += beide(B.radhaus(False)); dazu('unterboden', ub)
    for i, (px, l, bl, w, f) in enumerate(((-.56, .62, .62, -6, 1.0), (.03, .64, .64, -2, .93))): n, o, nn = B.wischer_vorn(px, l, bl, w); dazu(f'wischer_{i}', n, anim=[dict(art='rot', ort=tuple(o), achse=tuple(nn), var='Wischer_Pos', faktor=92 * f)])
    hw, o, nn = B.heckwischer(); dazu('wischer_h', hw, eltern='heckklappe', anim=[dict(art='rot', ort=tuple(o), achse=tuple(nn), var='Heckwischer_Pos', faktor=-120)])
    # Glas zuletzt (durchsichtig)
    gl = Netz(); gl += beide(glas); dazu('lampenglas', gl); dazu('glas_vorn', g.umbenannt(glas='glasklar'))
    fe = Netz(); fe += D['f2r_glas']; fe += D['f1l_glas'].gespiegelt(); fe += D['f2l_glas'].gespiegelt(); dazu('glas_seite', fe); fe2 = beide(D['dreieckglas']).umbenannt(glas='glasklar'); dazu('glas_dreieck', fe2)
    dazu('glas_schiebe', D['f1r_glas'], eltern='schiebetuer'); dazu('glas_heck', beide(Hk['heck_glas']), eltern='heckklappe')
    for s, n in ((1, 'r'), (-1, 'l')): g2 = D['tuerglas'].umbenannt(glas='glasklar'); g2.setze(P=g2.P - g2.N * .006); dazu('glas_tuer_' + n, g2 if s > 0 else g2.gespiegelt(), eltern='tuer_' + n, anim=[dict(art='trans', achse=(0, 0, 1), var='Fenster_' + ('FR' if s > 0 else 'FL'), faktor=-.50)])
    # Regentropfen auf den Scheiben und Schriften am Heck
    rg = lambda n, netz, art, var, mat='regen', **k: dazu('regen_' + n, W.regenhaut(netz, art, mat), zusatz=dict(regen=var), **k); rg('wisch', g, 'v', 'Regen_Wisch', 'regen_w'); rg('rand', g, 'v', 'Regen_Rand', 'regen_r'); rg('seite', fe, 's', 'Regen_Seite'); rg('dreieck', fe2, 's', 'Regen_Seite'); rg('schiebe', D['f1r_glas'], 's', 'Regen_Seite', eltern='schiebetuer'); rg('heck', beide(Hk['heck_glas']), 'h', 'Regen_Heck', eltern='heckklappe')
    for t in [t for t in T if t.name.startswith('glas_tuer_')]: rg('tuer_' + t.name[-1], t.netz, 's', 'Regen_Seite', eltern=t.eltern, anim=t.anim)
    _, so = X.schriftzuege(); dazu('heckschrift', W.heckschrift('VITO TOURER', -.46, .872, .043, so), eltern='heckklappe')
    for i, m_ in enumerate(('114', '116', '119', '124')): dazu('heckschrift_' + m_, W.heckschrift(m_ + ' CDI', .52, .872, .043, so), eltern='heckklappe', sichtbar=('Motor_Nr', i))
    return T, dict(lampen=T_orte)


# ---------------------------------------------------------------- Fahrzeug auf die Straße stellen
NEIGUNG = np.degrees(np.arctan2(F.ZRV - F.ZRH, F.YV - F.YH)); M_STR = um((0, F.YV, 0), drehe('x', -NEIGUNG))


def punkt(o): return tuple(M_STR[:3, :3] @ A(o, float) + M_STR[:3, 3])


def strasse(T):
    """Bildkoordinaten setzen, dann alles so drehen, dass beide Achsen auf z = 0 stehen."""
    p = lambda o: tuple(M_STR[:3, :3] @ A(o, float) + M_STR[:3, 3]); v = lambda a: tuple(M_STR[:3, :3] @ A(a, float))
    for t in T:
        t.netz = uv_setzen(t.netz, False) if getattr(t, 'hell', False) else uv_setzen(getrennt(t.netz)); t.netz.mats = [grund(m) for m in t.netz.mats]; t.netz = t.netz.kopie(M_STR)
        for a in t.anim:
            if 'ort' in a: a['ort'] = p(a['ort'])
            if a['var'].startswith(('Axle_', 'Wheel_')): continue
            a['achse'] = v(a['achse'])
    return T


def bilder(lack='ovr_neu', kennz=None):
    """Alle Texturen als PIL-Bilder (Name → Bild)."""
    from stoffe import farbtafel
    ein = lambda r, g, b, a: Image.new('RGBA', (16, 16), (r, g, b, a)); from PIL import Image as I; ein = lambda r, g, b, a: I.new('RGBA', (16, 16), (r, g, b, a)); s, orte = X.schriftzuege()
    return {'vito_lack': X.lackierung(lack), 'farben': farbtafel(), 'vito_leuchte': X.rueckleuchte(), 'vito_reifen': X.reifen_bild(), 'vito_kennz': X.kennzeichen(kennz), 'vito_schrift': s, 'vito_glas': ein(22, 28, 28, 118), 'vito_glasklar': ein(60, 74, 70, 46), 'vito_lampenglas': ein(210, 215, 222, 34), 'vito_linse': LA.linsenbild(), 'vito_rippen': ein(225, 228, 232, 90), 'vito_rad': I.new('RGB', (16, 16), (186, 188, 191)), 'vito_spiegel': I.new('RGB', (16, 16), (120, 130, 138))}
