"""GLB-Ausgabe mit Texturen, Knotenbaum und Drehachsen – für Ansicht und Weitergabe außerhalb von OMSI."""
import io, json, struct
import numpy as np
from PIL import Image
from stoffe import S, srgb, farb_uv, grund, ist_uni, farbtafel


def _q(m):
    """Drehmatrix → Quaternion (x, y, z, w)."""
    t = np.trace(m)
    if t > 0: s = np.sqrt(t + 1) * 2; return [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    i = int(np.argmax(np.diag(m))); j, k = (i + 1) % 3, (i + 2) % 3; s = np.sqrt(1 + m[i, i] - m[j, j] - m[k, k]) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s; return q


def schreibe(datei, teile, bilder, qual=90):
    """teile: [(name, Netz, dict mit eltern, ort, extras)]. bilder: {Texturname: PIL-Bild}. Achsen: x rechts, y vorn, z hoch → glTF x, z, -y."""
    J = dict(asset=dict(version='2.0', generator='Vito-Baukasten'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)], buffers=[]); B = bytearray()
    def puffer(b, ziel=None):
        while len(B) % 4: B.append(0)
        v = dict(buffer=0, byteOffset=len(B), byteLength=len(b))
        if ziel: v['target'] = ziel
        B.extend(b); J['bufferViews'].append(v); return len(J['bufferViews']) - 1
    def acc(a, typ, ct, ziel=None, mm=False):
        d = dict(bufferView=puffer(a.tobytes(), ziel), componentType=ct, count=len(a), type=typ)
        if mm: d['min'] = [float(v) for v in a.min(0)]; d['max'] = [float(v) for v in a.max(0)]
        J['accessors'].append(d); return len(J['accessors']) - 1
    tex, mat = {}, {}
    def textur(n, alpha):
        if (n, alpha) in tex: return tex[(n, alpha)]
        im = bilder[n]; f = io.BytesIO()
        if alpha: im.convert('RGBA').save(f, 'PNG', optimize=True); mime = 'image/png'
        else: im.convert('RGB').save(f, 'JPEG', quality=qual, subsampling=0); mime = 'image/jpeg'
        J['images'].append(dict(bufferView=puffer(f.getvalue()), mimeType=mime, name=n)); J['textures'].append(dict(sampler=0, source=len(J['images']) - 1)); tex[(n, alpha)] = len(J['textures']) - 1; return tex[(n, alpha)]
    def material(n):
        if n in mat: return mat[n]
        s = S[n]; pbr = dict(metallicFactor=s['metall'], roughnessFactor=s['rauh']); m = dict(name=n, pbrMetallicRoughness=pbr); a = s['alpha'] if s['durch'] == 2 else 1.
        if s['bild'] and s['bild'] in bilder: pbr['baseColorTexture'] = dict(index=textur(s['bild'], s['durch'] > 0 and bilder[s['bild']].mode == 'RGBA')); pbr['baseColorFactor'] = [1, 1, 1, 1]
        else: pbr['baseColorFactor'] = [float(v) for v in s['farbe']] + [a]
        if s['durch'] == 2: m['alphaMode'] = 'BLEND'
        if s['durch'] == 1: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = .5
        if s['leucht']:
            m['emissiveFactor'] = [1, 1, 1] if 'baseColorTexture' in pbr else [float(v) for v in s['farbe']]
            if 'baseColorTexture' in pbr: m['emissiveTexture'] = pbr['baseColorTexture']
        J['materials'].append(m); mat[n] = len(J['materials']) - 1; return mat[n]
    nr = {}
    for name, netz, d in teile:
        kn = dict(name=name); ort = np.asarray(d.get('ort', (0, 0, 0)), float)
        if netz is not None and len(netz):
            P, N, U, T, M = netz.P, netz.N, netz.U, netz.T, netz.M; pr = []; namen = [grund(m) for m in netz.mats]
            for g in sorted(set(namen)):
                w = np.isin(M, [i for i, m in enumerate(namen) if m == g]); t = T[w]
                if not len(t): continue
                k, inv = np.unique(t, return_inverse=True); p = P[k] - ort; q = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('<f4'); at = dict(POSITION=acc(q(p), 'VEC3', 5126, 34962, True), NORMAL=acc(q(N[k]), 'VEC3', 5126, 34962))
                if S[g]['bild']: at['TEXCOORD_0'] = acc(U[k].astype('<f4'), 'VEC2', 5126, 34962)
                idx = inv.reshape(-1); at_i = acc(idx.astype('<u4') if len(k) > 65535 else idx.astype('<u2'), 'SCALAR', 5125 if len(k) > 65535 else 5123, 34963); pr.append(dict(attributes=at, indices=at_i, material=material(g)))
            if pr: J['meshes'].append(dict(name=name, primitives=pr)); kn['mesh'] = len(J['meshes']) - 1
        el = d.get('eltern'); eo = np.asarray(nr[el][1] if el else (0, 0, 0), float); v = ort - eo
        if np.abs(v).max() > 1e-9: kn['translation'] = [float(v[0]), float(v[2]), float(-v[1])]
        if d.get('extras'): kn['extras'] = d['extras']
        J['nodes'].append(kn); i = len(J['nodes']) - 1; nr[name] = (i, ort)
        if el: J['nodes'][nr[el][0]].setdefault('children', []).append(i)
        else: J['scenes'][0]['nodes'].append(i)
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]; J = {k: v for k, v in J.items() if v or k in ('scene',)}; j = json.dumps(J, separators=(',', ':'), ensure_ascii=False).encode(); j += b' ' * (-len(j) % 4)
    with open(datei, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B))
    return sum(len(n) for _, n, _ in teile if n is not None), len(j) + len(B)
