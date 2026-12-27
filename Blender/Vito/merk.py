"""Zwischenspeicher für teure Formen: gleiche Quelltexte und gleiche Werte → fertiges Netz von der Platte (Ordner VITO_MERK, sonst im Temp-Verzeichnis)."""
import functools, hashlib, os, pickle, tempfile

HIER = os.path.dirname(os.path.abspath(__file__)); ORT = os.environ.get('VITO_MERK') or os.path.join(tempfile.gettempdir(), 'vito_merk')


def gemerkt(*module):
    """Ergebnis einer Funktion merken, solange sich die genannten Module nicht ändern. Jeder Aufruf liefert eine eigene Kopie."""
    def deko(f):
        @functools.lru_cache(None)
        def roh(*a):
            h = hashlib.sha1()
            for m in ('netz', 'weich', 'form', 'umriss') + module:
                with open(os.path.join(HIER, m + '.py'), 'rb') as d: h.update(d.read())
            h.update(repr((f.__module__, f.__name__, a)).encode()); p = os.path.join(ORT, h.hexdigest() + '.pkl')
            if os.path.exists(p):
                with open(p, 'rb') as d: return d.read()
            r = pickle.dumps(f(*a), 5); os.makedirs(ORT, exist_ok=True); t = f'{p}.{os.getpid()}'
            with open(t, 'wb') as d: d.write(r)
            os.replace(t, p); return r
        return functools.wraps(f)(lambda *a: pickle.loads(roh(*a)))
    return deko
