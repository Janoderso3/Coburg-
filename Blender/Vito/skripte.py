"""Erzeugt den Ordner Script/ des Vito: übersetzt skript/*.vsk, baut die Tastenauslöser, Variablenlisten und Festwerte und prüft alles gegeneinander."""
import ast, glob, os, re
import oscbau
from oscbau import Uebersetzer, Fehler, ordnung
from ausstattung import IVU

HIER = os.path.dirname(os.path.abspath(__file__))                     # darin liegt skript/; andere Fahrzeuge setzen HIER, VORSILBE, WAGEN, FELDER und TASTATUR um
VORSILBE, WAGEN = 'vito', 'Mercedes-Benz Vito Tourer (W447)'
FELDER = (('mb', 'MB'), ('ivu', 'IVU'))[:2 if IVU else 1]             # Berührungsfelder mit 6 × 8 Zellen
VORDEF = set('''Refresh_Strings Envir_Brightness StreetCond Spot_Select Colorscheme M_Wheel n_Wheel Throttle Brake Clutch Brakeforce Velocity Velocity_Ground tank_percent kmcounter_km kmcounter_m relrange
Driver_Seat_VertTransl Debug_0 Debug_1 Debug_2 Debug_3 Debug_4 Debug_5 A_Trans_X A_Trans_Y A_Trans_Z AI AI_Blinker_L AI_Blinker_R AI_Light AI_Interiorlight AI_Brakelight AI_Engine AI_target_index target_index_int
AI_Scheduled_AtStation GivenTicket humans_count FF_Vib_Period FF_Vib_Amp Snd_OutsideVol Snd_Microphone Snd_Radio Cabinair_Temp Cabinair_absHum Cabinair_relHum PrecipRate PrecipType Dirt_Norm DirtRate schedule_active
train_frontcoupling train_backcoupling train_me_reverse TrafficPriority wearlifespan'''.split()) | {f'{a}_{i}_{s}' for a in ('Wheel_Rotation', 'Wheel_RotationSpeed', 'Axle_Suspension', 'Axle_Steering', 'Axle_Springfactor', 'Axle_Brakeforce') for i in range(4) for s in 'LR'} | {f'PAX_{a}{i}_{b}' for a in ('Entry', 'Exit') for i in range(8) for b in ('Open', 'Req')}
VORTEXT = {'ident', 'number', 'act_route', 'act_busstop', 'SetLineTo', 'yard', 'file_schedule'}
VOM_SPIEL = {'PAX_Entry0_Busy', 'PAX_Exit0_Busy'}                     # nur in openOMSI beschrieben, in OMSI 2 bleiben sie 0
SYSVAR = set('Timegap GetTime NoSound Pause Time Day Month Year DayOfYear mouse_x mouse_y PrecipType PrecipRate coll_pos_x coll_pos_y coll_pos_z coll_energy Weather_Temperature Weather_AbsHum wearlifespan AutoClutch SunAlt'.split())

# Tastatur: Auslöser aus OMSI 2 (keyboard.cfg) → Makro; unbekannte Namen schaden nicht
TASTATUR = {
    'taste_m': ['kw_m_enginestart'], 'motor_stopp': ['kw_m_engineshutdown', 'kw_m_enginestop'], 'taste_e': ['cp_batterietrennschalter_toggle', 'kw_zuendung_toggle'],
    'wahl_r': ['automatic_R'], 'wahl_n': ['automatic_N'], 'wahl_d': ['automatic_D'], 'wahl_p': ['automatic_P'], 'gang_plus': ['kw_s_plus', 'automatic_2', 'automatic_3'], 'gang_minus': ['kw_s_minus', 'automatic_1'],
    'schiebetuer_umschalten': ['bus_doorfront0', 'cp_taster_door0'], 'beifahrertuer': ['bus_doorfront1', 'cp_taster_door1'], 'heckklappe_umschalten': ['bus_dooraft', 'cp_taster_door2'], 'verriegeln_umschalten': ['bus_20h-switch', 'bus_20h_switch'],
    'blinker_links_setzen': ['blinker_left_set'], 'blinker_rechts_setzen': ['blinker_right_set'], 'blinker_aus': ['blinker_reset', 'blinker_off', 'blinker_cancel', 'blinker_none_set'], 'blinker_links': ['blinker_left_toggle'], 'blinker_rechts': ['blinker_right_toggle'], 'Taste_warnblink': ['kw_warnblinker_toggle', 'kw_warnblink_toggle', 'warnblinker_toggle', 'blinker_warn_toggle'],
    'licht_taste': ['kw_scheinwerfer_toggle'], 'standlicht_taste': ['kw_standlicht_toggle'], 'fernlicht_taste': ['kw_fernlicht_toggle'], 'Taste_nebel_h': ['kw_nebelschlussleuchte_toggle', 'kw_nebelschluss_toggle', 'kw_nebel_toggle', 'kw_nebelleuchte_toggle'],
    'Taste_licht_fahrer': ['cp_fahrerlicht_toggle', 'kw_fahrerlicht_toggle', 'kw_licht_fahrer_toggle'], 'Taste_innenlicht': ['cp_innenlicht_toggle', 'kw_innenlicht_toggle', 'kw_innenlicht1_toggle', 'kw_licht_innen1_toggle', 'kw_licht_innen_toggle'],
    'wischer_weiter': ['kw_wischer_toggle', 'kw_scheibenwischer_toggle', 'kw_wiper_toggle'], 'wischer_intervall': ['kw_wischer_int_toggle', 'kw_wischer_intervall_toggle', 'kw_scheibenwischer_intervall_toggle'],
    'feststellbremse_taste': ['parking_brake_toggle', 'kw_parkbremse_toggle', 'haltestellenbremse_toggle'], 'tempomat_taste': ['kw_tempomat_toggle', 'cp_tempomat', 'tempomat_toggle'], 'ticket_taste': ['ticket_give', 'kw_ticket_print'], 'haltewunsch_setzen': ['door_kinderwagenwunsch'], 'Taste_ansage': ['ibis_ansage', 'cp_ibis_ansage'],
}
if not IVU: TASTATUR.pop('ticket_taste')
HALTEN = {'hupe': ['horn', 'bus_horn', 'kw_hupe'], 'waschen': ['kw_waschen', 'kw_scheibenwaschen', 'kw_wascher'], 'lichthupe': ['kw_lichthupe', 'headlight_flash']}      # mit Loslassen


def tasten_quelle(namen, makros):
    """Quelltext der Auslöser für alle Tasten und Berührungsfelder."""
    z = ['"""Auslöser aller Tasten: Taste bewegen, Klick, Makro Taste_<name> aufrufen. Von skripte.py erzeugt."""', '']
    def aus(name, *zeilen): z.extend(['', f'def trigger_{name}():'] + ['    ' + q for q in zeilen] + [''])
    for n in namen:
        if n == 'licht': aus('cp_licht', 'Taste_licht()'); continue
        aus('cp_' + n, f'Taste_{n} = 1', "klang('ev_taste')", *([f'Taste_{n}()'] if f'Taste_{n}' in makros else [])); aus(f'cp_{n}_off', f'Taste_{n} = 0', *([f'Taste_{n}_los()'] if f'Taste_{n}_los' in makros else []))
    for a, b in FELDER:
        for j in range(6):
            for i in range(8): aus(f'cp_{a}_{j}{i}', f'{b}_Taste = {j * 10 + i}', f'{b}_Druck()')
    return '\n'.join(z)


def tastatur_bloecke():
    """Fertige OMSI-Blöcke für die Tastaturnamen (manche enthalten Bindestriche)."""
    B, rufe = [], []
    for m, namen in TASTATUR.items():
        for n in namen: B.append((f'trigger_{n}', f'{{trigger:{n}}}', [f'\t(M.L.{m})'])); rufe.append((f'trigger_{n}', m, 'tastatur'))
    for m, namen in HALTEN.items():
        for n in namen:
            for e in ('', '_off'): k = f'{m}_los' if e else f'{m}_an'; B.append((f'trigger_{n}{e}', f'{{trigger:{n}{e}}}', [f'\t(M.L.{k})'])); rufe.append((f'trigger_{n}{e}', k, 'tastatur'))
    return B, rufe


def textvariablen(baeume):
    """Welche Namen sind Texte? Aus den Zuweisungen erschlossen."""
    u = Uebersetzer(VORTEXT); alt = -1
    while alt != len(u.tv):
        alt = len(u.tv)
        for b in baeume:
            for k in ast.walk(b):
                if isinstance(k, ast.Assign) and isinstance(k.targets[0], ast.Name) and u.art(k.value) == 's': u.tv.add(k.targets[0].id)
                if isinstance(k, ast.Call) and isinstance(k.func, ast.Name) and k.func.id == 'zeige': u.tv.add(k.args[0].id)
    return u.tv


def baue(ordner, namen, festwerte, modell=None, klang=None):
    """Schreibt Script/. namen = Tasten, festwerte = Text der Festwertdatei. Liefert (Dateilisten, Bericht)."""
    q = {os.path.basename(f)[3:-4]: open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(HIER, 'skript', '*.vsk')) + (glob.glob(os.path.join(HIER, 'skript', 'ivu', '*.vsk')) if IVU else []))}; q['haupt'] = '\n'.join(z for z in q['haupt'].split('\n') if IVU or not z.endswith('# IVU')); baum = {k: ast.parse(v) for k, v in q.items()}; makros = {d.name for b in baum.values() for d in b.body if isinstance(d, ast.FunctionDef)}
    q = {'haupt': q.pop('haupt'), 'tasten': tasten_quelle(namen, makros), 'sonstiges': q.pop('sonstiges'), **({'mbux': q.pop('mbux')} if 'mbux' in q else {}), **({'ivu': q.pop('ivu')} if IVU else {}), **q}; tv = textvariablen([ast.parse(v) for v in q.values()]); u = Uebersetzer(tv); D = {}
    for k, v in q.items(): D[k] = u.datei_(v, k)
    B, r = tastatur_bloecke(); D['sonstiges'] += B; u.rufe += r; u.ausloeser.update({b[0]: 'sonstiges' for b in B})
    alle = [b[0] for d in D.values() for b in d]; doppelt = {n for n in alle if alle.count(n) > 1}; fehler = [f'doppelt: {n}' for n in doppelt]; def_ = {n for n in alle if not n.startswith('trigger_')}
    fehler += [f'Makro fehlt: {b} ({o})' for a, b, o in u.rufe if b not in def_]
    if fehler: raise Fehler('\n'.join(fehler))
    h = ordnung(set(alle), u.rufe); rang = lambda n: (0, 0) if n in ('init', 'frame', 'frame_ai') else (1, 0) if n.startswith('trigger_') else (2, -h[n])
    for k in D: D[k].sort(key=lambda b: rang(b[0]))
    # Makros, die nach ihrer Definition noch gerufen würden, wandern ans Ende (hilfen.osc)
    D['hilfen'] = []; reihe = lambda: {b[0]: (i, j) for i, d in enumerate(D.values()) for j, b in enumerate(d)}
    while True:
        o = reihe(); weg = {b for a, b, _ in u.rufe if o[a] >= o[b]}
        if not weg: break
        neu = []
        for k in D: neu += [b for b in D[k] if b[0] in weg]; D[k] = [b for b in D[k] if b[0] not in weg]
        D['hilfen'] += neu; D['hilfen'].sort(key=lambda b: rang(b[0]))
    os.makedirs(ordner, exist_ok=True); [os.remove(os.path.join(ordner, f)) for f in os.listdir(ordner)]; osc = []
    def schreib(n, z): open(os.path.join(ordner, n), 'wb').write('\r\n'.join(z).encode('cp1252') + b'\r\n')
    TITEL = dict(hilfen='Makros, die von mehreren Baugruppen gerufen werden (müssen in OMSI hinter ihren Aufrufern stehen).')
    for k, d in D.items():
        t = TITEL.get(k) or (ast.get_docstring(ast.parse(q[k])) or k); z = ["'" + '=' * 78] + ["' " + s for s in t.split('\n')] + [f"' {WAGEN} - eigenes Skript, erzeugt aus skript/*.vsk; die deutsche Zeile steht je über dem OMSI-Befehl.", "'" + '=' * 78, '']
        for n, kopf, zz in d: z += [kopf] + zz + ['{end}', '']
        schreib(k + '.osc', z); osc.append(k + '.osc')
    # Variablen
    gr = {**u.gelesen, **u.geschrieben}; klein = {}
    for n in gr: klein.setdefault(n.lower(), set()).add(n)
    bericht = [f'Schreibweise uneinheitlich: {v}' for v in klein.values() if len(v) > 1]; vd = {n.lower() for n in VORDEF | VORTEXT}; zahlen = sorted(n for n in gr if n not in u.tv and n.lower() not in vd); texte = sorted(n for n in gr if n in u.tv and n.lower() not in vd)
    bericht += [f'nie geschrieben: {n} ({o})' for n, o in u.gelesen.items() if n not in u.geschrieben and n.lower() not in vd and n not in VOM_SPIEL]; bericht += [f'Systemvariable unbekannt: {n}' for n in u.sysvar if n not in SYSVAR]
    fw = set(re.findall(r'\[const\]\s+(\S+)', festwerte)); kv = set(re.findall(r'\[newcurve\]\s+(\S+)', festwerte)); bericht += [f'Festwert fehlt: {n}' for n in u.fest - fw] + [f'Kennlinie fehlt: {n}' for n in u.kurven - kv] + [f'Festwert unbenutzt: {n}' for n in fw - u.fest] + [f'Kennlinie unbenutzt: {n}' for n in kv - u.kurven]
    if modell:
        m = modell.replace('\r', '').split('\n'); ev = {m[i + 1] for i, l in enumerate(m) if l == '[mouseevent]'}; va = {m[i + 1] for i, l in enumerate(m) if l in ('[visible]', 'anim_rot', 'anim_trans', '[alphascale]', '[texcoordtransX]', '[texcoordtransY]', '[interiorlight]', '[matl_change]')}; lw = {l for i, l in enumerate(m) if i > 17 and m[i - 18] == '[light_enh_2]'}
        bericht += [f'Klick ohne Skript: {e}' for e in sorted(ev) if 'trigger_' + e not in u.ausloeser]; bericht += [f'Modellvariable nie geschrieben: {v}' for v in sorted(va) if v not in u.geschrieben and v.lower() not in vd and v not in VORDEF]; tx = {m[i + 1] for i, l in enumerate(m) if l in ('[texttexture_enh]', '[texttexture]')}; bericht += [f'Textfeld nie geschrieben: {v}' for v in sorted(tx) if v not in u.geschrieben]
        bericht += [f'Taste ohne Klickfläche: {n}' for n in namen if 'cp_' + n not in ev]
    if klang:
        kl = set(re.findall(r'\[trigger\]\s+(\S+)', klang)); bericht += [f'Klang fehlt: {n}' for n in sorted(u.klaenge - kl)] + [f'Klang nie ausgelöst: {n}' for n in sorted(kl - u.klaenge)]
    schreib(VORSILBE + '_varlist.txt', zahlen); schreib(VORSILBE + '_stringvarlist.txt', texte); schreib(VORSILBE + '_constfile.txt', festwerte.split('\n')); return osc, bericht, u
