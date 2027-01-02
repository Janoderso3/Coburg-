"""Packt Fahrzeugordner und Schriften für die Browser-Ansicht in eine Datei: Netze, Texte und Schriften gepackt (gzip), Texturen als WebP in kleinerer Größe.
Aufruf: python packe.py <OMSI-Ordner> <ziel.pak> [Fahrzeugordner]"""
import gzip, io, json, os, re, struct, sys, wave
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

GROSS = {'vito_lack': 3072, 'ovr_modern': 3072, 'ovr_alt': 2048, 'vito_kombi': 2048, 'vito_symbole': 2048, 'vito_symbole_d': 1024, 'vito_regen': 512, 'vito_regen_w': 1024, 'vito_regen_r': 1024, 'vito_linien': 2048,
         'c2_lack': 2048, 'c2_kombi': 2048, 'c2_tasten': 1024, 'c2_regen': 512, 'c2_schirm': 1024, 'c2_sitz': 1024}


def bild(auftrag):
    n, p = auftrag; im = Image.open(p); im.load(); b = os.path.splitext(os.path.basename(p))[0].lower(); g = GROSS.get(b, 1024); alpha = im.mode == 'RGBA' and im.getextrema()[3][0] < 255
    if max(im.size) > g: f = g / max(im.size); im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
    f = io.BytesIO(); im.convert('RGBA' if alpha else 'RGB').save(f, 'WEBP', **(dict(lossless=True) if b == 'farben' or b.endswith('_schatten') else dict(quality=88, alpha_quality=92)), method=5, exact=True); return n, f.getvalue(), im.size


def klang(p):
    """WAV auf die kleinste Abtastrate umrechnen, die 99,7 % der Energie behält (über das Spektrum: Schleifen bleiben nahtlos)"""
    with wave.open(p) as w: r = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)
    X = np.fft.rfft(x); E = np.cumsum(np.abs(X) ** 2); grenze = np.searchsorted(E, .997 * E[-1]) * r / len(x); takt = next(t for t in (12000, 16000, 24000, 32000, r) if t / 2.15 >= grenze or t == r)
    n = round(len(x) * takt / r); y = np.fft.irfft(X[:n // 2 + 1], n) * n / len(x); f = io.BytesIO()
    with wave.open(f, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(takt); w.writeframes(np.clip(np.round(y), -32768, 32767).astype('<i2').tobytes())
    return f.getvalue()


def baue(omsi, ziel, wagen='MB_Vito_W447'):
    fz = os.path.join(omsi, 'Vehicles', wagen); D, T = {}, []
    for o, _, fs in os.walk(fz):
        for f in sorted(fs):
            p = os.path.join(o, f); n = os.path.relpath(p, fz).replace(os.sep, '/').lower()
            if n.endswith('.dds'): T.append((n, p))
            else: D[n] = klang(p) if n.endswith('.wav') else open(p, 'rb').read()
    for f in sorted(os.listdir(os.path.join(omsi, 'Fonts'))): D['fonts/' + f.lower()] = open(os.path.join(omsi, 'Fonts', f), 'rb').read()
    grp = {'a': sorted(k for k in D if k.endswith('.o3d')), 'b': sorted(k for k in D if not k.endswith(('.o3d', '.wav'))), 'c': sorted(k for k in D if k.endswith('.wav'))}; J, teile, pos = dict(gruppen=[], bilder=[]), [], 0
    for k, l in grp.items():
        roh = b''.join(D[n] for n in l); z = gzip.compress(roh, 9, mtime=0); q, v = [], 0
        for n in l: q.append([n, v, len(D[n])]); v += len(D[n])
        J['gruppen'].append(dict(o=pos, l=len(z), dateien=q)); teile.append(z); pos += len(z)
    with ProcessPoolExecutor(4) as ex:
        for n, b, g in ex.map(bild, T): J['bilder'].append([n, pos, len(b), *g]); teile.append(b); pos += len(b)
    j = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode()
    with open(ziel, 'wb') as f: f.write(b'VITO' + struct.pack('<I', len(j)) + j); [f.write(t) for t in teile]
    print('Netze', len(grp['a']), f"{J['gruppen'][0]['l'] / 1e6:.1f} MB, Texte und Schriften {J['gruppen'][1]['l'] / 1e6:.2f} MB, Klänge {len(grp['c'])}: {J['gruppen'][2]['l'] / 1e6:.1f} MB, Bilder {len(T)}: {sum(b[2] for b in J['bilder']) / 1e6:.1f} MB, zusammen {os.path.getsize(ziel) / 1e6:.1f} MB")


if __name__ == '__main__': baue(*sys.argv[1:4])
