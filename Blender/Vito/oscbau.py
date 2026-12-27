"""Übersetzt die Vito-Skripte (Rechenschreibweise mit Python-Syntax, Ordner skript/*.vsk) in OMSI-Skripte (.osc, umgekehrte polnische Schreibweise).

def init/frame/frame_ai → Hauptblöcke, def trigger_x → {trigger:x}, sonst {macro:x}. Namen sind Variablen; S.x = Systemvariable, C.x = Festwert,
F.x(y) = Kennlinie, V.x(…) = Systemmakro, klang('ev_x') = Klangauslöser. Über jeder Zeile steht die ursprüngliche Zeile als Kommentar."""
import ast, re

BIN = {ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Div: '/', ast.Mod: '%'}
VGL = {ast.Eq: '=', ast.Lt: '<', ast.Gt: '>', ast.LtE: '<=', ast.GtE: '>='}
EINS = dict(abs='abs', sqrt='sqrt', exp='exp', sin='sin', arcsin='arcsin', arctan='arctan', int='trunc', sgn='sgn', zufall='random', quad='sqr')
TEXTMAKRO = {'GetTerminusString', 'GetBusstopString', 'GetRouteBusstopIdent', 'GetTTLineString', 'GetTTBusstopName', 'GetTicketName', 'GetDepotStringGlobal'}
OHNE_WERT = {'GiveChangeCoin', 'STNewTex', 'STLock', 'STUnlock', 'STFilter', 'STSetColor', 'STDrawPixel', 'STDrawRect', 'STTextOut', 'STLoadTex'}
TEXTFUNKTION = {'text', 'ab', 'kuerze', 'links', 'rechts', 'mitte', 'trimm', 'kurz'}


class Fehler(Exception): pass


class Uebersetzer:
    def __init__(s, textvariablen): s.tv = set(textvariablen); s.gelesen, s.geschrieben, s.rufe, s.makros, s.ausloeser, s.fest, s.kurven, s.klaenge, s.sysvar = {}, {}, [], {}, {}, set(), set(), set(), set()

    # -- Ausdrücke: liefern (Zeichenliste, 'f' Zahl oder 's' Text)
    def art(s, e):
        if isinstance(e, ast.Constant): return 's' if isinstance(e.value, str) else 'f'
        if isinstance(e, ast.Name): return 's' if e.id in s.tv else 'f'
        if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add): return 's' if 's' in (s.art(e.left), s.art(e.right)) else 'f'
        if isinstance(e, ast.IfExp): return s.art(e.body)
        if isinstance(e, ast.Call):
            if isinstance(e.func, ast.Name): return 's' if e.func.id in TEXTFUNKTION else 'f'
            if isinstance(e.func, ast.Attribute) and e.func.value.id == 'V': return 's' if e.func.attr in TEXTMAKRO else 'f'
        return 'f'

    def zwischen(s, z, art):
        """Zwischenwert in eine Hilfsvariable legen (Text und Zahl getrennt gezählt)."""
        s.nr[art] += 1; v = ('zw_f%d' if art == 'f' else 'zw_s%d') % s.nr[art]
        if art == 's': s.tv.add(v)
        s.geschrieben.setdefault(v, s.ort); s.vor.append(z + [f"(S.{'$' if art == 's' else 'L'}.{v})"]); return [f"(L.{'$' if art == 's' else 'L'}.{v})"]

    def aus(s, e):
        t = type(e); k = s.art(e)
        if t is ast.Constant:
            if isinstance(e.value, str):
                if '"' in e.value: raise Fehler(f'{s.ort}: Anführungszeichen im Text')
                return [f'"{e.value}"']
            return [s.zahl(e.value)]
        if t is ast.Name: s.gelesen.setdefault(e.id, s.ort); return [f"(L.{'$' if k == 's' else 'L'}.{e.id})"]
        if t is ast.Attribute and isinstance(e.value, ast.Name):
            if e.value.id == 'S': s.sysvar.add(e.attr); return [f'(L.S.{e.attr})']
            if e.value.id == 'C': s.fest.add(e.attr); return [f'(C.L.{e.attr})']
        if t is ast.UnaryOp:
            if isinstance(e.op, ast.USub): return ['-' + s.zahl(e.operand.value)] if isinstance(e.operand, ast.Constant) else s.aus(e.operand) + ['/-/']
            if isinstance(e.op, ast.Not): return s.aus(e.operand) + ['!']
        if t is ast.BinOp:
            if k == 's': return s.aus(e.left) + s.aus(e.right) + ['$+']
            return s.aus(e.left) + s.aus(e.right) + [BIN[type(e.op)]]
        if t is ast.BoolOp:
            z = s.aus(e.values[0])
            for v in e.values[1:]: z += s.aus(v) + ['&&' if isinstance(e.op, ast.And) else '||']
            return z
        if t is ast.Compare:
            z = []; l = e.left
            for i, (o, r) in enumerate(zip(e.ops, e.comparators)):
                if 's' in (s.art(l), s.art(r)): q = s.zwischen(s.aus(l) + s.aus(r) + ['$='] + (['!'] if isinstance(o, ast.NotEq) else []), 'f')
                else: q = s.aus(l) + s.aus(r) + (['=', '!'] if isinstance(o, ast.NotEq) else [VGL[type(o)]])
                z += q + (['&&'] if i else []); l = r
            return z
        if t is ast.IfExp:
            s.nr[k] += 1; v = ('zw_f%d' if k == 'f' else 'zw_s%d') % s.nr[k]; ins = f"(S.{'$' if k == 's' else 'L'}.{v})"
            if k == 's': s.tv.add(v)
            s.geschrieben.setdefault(v, s.ort); c = s.aus(e.test); a, b = s.aus(e.body), s.aus(e.orelse); s.vor.append(c + ['{if}'] + a + [ins, '{else}'] + b + [ins, '{endif}']); return [f"(L.{'$' if k == 's' else 'L'}.{v})"]
        if t is ast.Call: return s.ruf(e)
        raise Fehler(f'{s.ort}: nicht übersetzbar: {ast.dump(e)[:120]}')

    def zahl(s, v): v = float(v); r = repr(int(v)) if v == int(v) and abs(v) < 1e7 else ('%.7g' % v); r = r.lstrip('0') if r.startswith('0.') else r; return r if 'e' not in r else ('%.10f' % v).rstrip('0')

    def ruf(s, e):
        a = e.args
        if isinstance(e.func, ast.Attribute):
            r, n = e.func.value.id, e.func.attr
            if r == 'F': s.kurven.add(n); return s.aus(a[0]) + [f'(F.L.{n})']
            if r == 'V':
                z = sum((s.aus(x) for x in a), []) + [f'(M.V.{n})']; return z if n in OHNE_WERT else s.zwischen(z, 's' if n in TEXTMAKRO else 'f')
        n = e.func.id; w = [s.aus(x) for x in a]
        if n in EINS: return w[0] + [EINS[n]]
        if n == 'cos': return w[0] + ['90', '+', 'sin']
        if n in ('min', 'max'):
            z = w[0]
            for q in w[1:]: z += q + [n]
            return z
        if n == 'begrenze': return w[0] + w[1] + ['max'] + w[2] + ['min']
        if n == 'rund': return w[0] + ['.5', '+', 'trunc']
        if n == 'rampe': return w[1] + w[0] + ['-'] + w[2] + ['min'] + w[2] + ['/-/', 'max'] + w[0] + ['+']                 # rampe(Wert, Ziel, Schritt)
        if n == 'glatt': return w[1] + w[0] + ['-', '(L.S.Timegap)'] + w[2] + ['/', '1', 'min', '*'] + w[0] + ['+']           # glatt(Wert, Ziel, Zeitkonstante)
        if n == 'text': return w[0] + (['$IntToStr'] if len(a) == 1 else [f'"{a[1].value}"', '$IntToStrEnh'])
        if n in ('ab', 'kuerze'): return w[0] + w[1] + ['$cutBegin' if n == 'ab' else '$cutEnd']
        if n in ('links', 'rechts', 'mitte'): return w[0] + w[1] + ['$SetLength' + dict(links='L', rechts='R', mitte='C')[n]]
        if n == 'trimm': return w[0] + ['$RemoveSpaces']
        if n == 'kurz': return w[0] + w[1] + ['$SetLengthL', '$RemoveSpaces']                       # höchstens n Zeichen, ohne Leerzeichen am Rand
        if n == 'laenge': return s.zwischen(w[0] + ['$length'], 'f')
        if n == 'zahl': return s.zwischen(w[0] + ['$StrToFloat'], 'f')
        raise Fehler(f'{s.ort}: unbekannte Funktion {n}')

    # -- Anweisungen
    def block(s, k, tief):
        z = []
        for a in k: z += s.anweisung(a, tief)
        return z

    def anweisung(s, a, tief):
        s.vor = []; s.nr = dict(f=0, s=0); s.ort = f'{s.datei}:{a.lineno}'; ein = '\t' * tief; t = type(a); zeile = lambda z: ein + ' '.join(z)
        def fertig(z): v = [zeile(q) for q in s.vor]; [s.tiefe(q) for q in s.vor + [z]]; return v + [zeile(z)]
        if t is ast.Pass: return []
        if t is ast.Expr:
            if isinstance(a.value, ast.Constant): return ["'" + ' ' * (tief * 2) + q for q in a.value.value.split('\n')]
            c = a.value
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name):
                if c.func.id == 'klang':
                    if len(c.args) == 1: s.klaenge.add(c.args[0].value); return [zeile([f'(T.L.{c.args[0].value})'])]
                    s.klaenge.add(c.args[0].value); z = s.aus(c.args[1]) + [f'(T.F.{c.args[0].value})']; return fertig(z)
                if c.func.id == 'zeige':                # Textfeld nur schreiben, wenn es sich ändert (dann Texturen erneuern)
                    n = c.args[0].id; s.tv.add(n); s.geschrieben.setdefault(n, s.ort); s.gelesen.setdefault(n, s.ort); s.geschrieben.setdefault('Refresh_Strings', s.ort); s.tv.add('zw_neu'); s.geschrieben.setdefault('zw_neu', s.ort); z = s.aus(c.args[1])
                    if s.art(c.args[1]) != 's': raise Fehler(f'{s.ort}: zeige braucht Text')
                    return fertig(z + ['(S.$.zw_neu)', f'(L.$.{n})', '$=', '!', '{if}', '(L.$.zw_neu)', f'(S.$.{n})', '1', '(S.L.Refresh_Strings)', '{endif}'])
                if not c.args and c.func.id not in EINS: s.rufe.append((s.block_, c.func.id, s.ort)); return [zeile([f'(M.L.{c.func.id})'])]
            return fertig(s.aus(c))
        if t in (ast.Assign, ast.AugAssign):
            n = (a.targets[0] if t is ast.Assign else a.target).id; k = 's' if n in s.tv else 'f'; e = a.value if t is ast.Assign else ast.copy_location(ast.BinOp(ast.Name(n, ast.Load()), a.op, a.value), a)
            if t is ast.Assign and len(a.targets) != 1: raise Fehler(f'{s.ort}: nur ein Ziel')
            if s.art(e) != k: raise Fehler(f'{s.ort}: {n} ist {"Text" if k == "s" else "Zahl"}, Ausdruck nicht')
            z = s.aus(e) + [f"(S.{'$' if k == 's' else 'L'}.{n})"]; s.geschrieben.setdefault(n, s.ort); return fertig(z)
        if t is ast.If:
            z = s.aus(a.test) + ['{if}']; aus = fertig(z); aus += s.block(a.body, tief + 1)
            if a.orelse: aus += [ein + '{else}'] + s.block(a.orelse, tief + 1)
            return aus + [ein + '{endif}']
        raise Fehler(f'{s.ort}: Anweisung {t.__name__} geht nicht')

    def tiefe(s, z):
        """Stapelhöhe prüfen (8 Zahlen, 8 Texte)."""
        f = q = mf = mq = 0; zwei = {'+', '-', '*', '/', '%', '=', '<', '>', '<=', '>=', '&&', '||', 'min', 'max'}
        for w in z:
            if w in zwei: f -= 1
            elif w in ('{if}', '{else}', '{endif}'): f = 0 if w != '{if}' else f
            elif w == '$+': q -= 1
            elif w == '$=': q -= 2; f += 1
            elif w.startswith('"') or w.startswith('(L.$'): q += 1
            elif w.startswith('(M.V.'): pass
            elif w == '$IntToStr': f -= 1; q += 1
            elif w == '$IntToStrEnh': f -= 1
            elif w in ('$cutBegin', '$cutEnd'): f -= 1
            elif w in ('$length', '$StrToFloat'): f += 1
            elif w.startswith(('(L.', '(C.')) or re.fullmatch(r'-?[\d.]+|pi', w): f += 1
            mf, mq = max(mf, f), max(mq, q)
        if mf > 8 or mq > 8: raise Fehler(f'{s.ort}: Stapel {mf}/{mq} > 8')

    def datei_(s, quelle, name):
        """Eine Skriptdatei → Liste von (Blockkopf, Zeilen)."""
        s.datei = name; baum = ast.parse(quelle); zeilen = quelle.split('\n'); B = []
        for d in baum.body:
            if isinstance(d, ast.Expr): continue
            n = d.name; kopf = f'{{{n}}}' if n in ('init', 'frame', 'frame_ai') else f'{{trigger:{n[8:]}}}' if n.startswith('trigger_') else f'{{macro:{n}}}'; s.block_ = n; z = []
            for a in d.body:
                roh = zeilen[a.lineno - 1:a.end_lineno] if not isinstance(a, ast.If) else [zeilen[a.lineno - 1]]
                if not (isinstance(a, ast.Expr) and isinstance(a.value, ast.Constant)): z += ["' " + re.sub(r'^    ', '', r).rstrip() for r in roh]
                z += s.anweisung(a, 1)
            (s.ausloeser if kopf.startswith('{trigger') else s.makros)[n] = name; B.append((n, kopf, z))
        return B


def ordnung(bloecke, rufe):
    """Makros so sortieren, dass jeder Aufruf vor der Definition steht: Nummer je Makro (Aufrufer zuerst)."""
    kinder = {}
    for a, b, _ in rufe: kinder.setdefault(a, set()).add(b)
    nr, tief = {}, lambda n, weg=(): None
    def hoehe(n, weg):
        if n in weg: raise Fehler('Kreis: ' + ' → '.join(weg + (n,)))
        if n in nr: return nr[n]
        nr[n] = 1 + max((hoehe(k, weg + (n,)) for k in kinder.get(n, ())), default=0); return nr[n]
    [hoehe(n, ()) for n in bloecke]; return nr
