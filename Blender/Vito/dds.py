"""DDS-Schreiber (DXT1/DXT5 mit Mipmaps) und kleiner Leser zur Kontrolle, nur numpy."""
import struct
import numpy as np
from PIL import Image


def _bloecke(a):
    h, w = a.shape[:2]; return a.reshape(h // 4, 4, w // 4, 4, -1).transpose(0, 2, 1, 3, 4).reshape(-1, 16, a.shape[-1])


def _farbe(b):
    """b (n,16,3) float 0–255 → 8 Byte je Block. Endfarben entlang der Hauptrichtung, zweimal nachgebessert."""
    n = len(b); m = b.mean(1); d = b - m[:, None]; k = np.einsum('nij,nik->njk', d, d); v = np.ones((n, 3)) * [.6, .7, .4]
    for _ in range(4): v = np.einsum('nij,nj->ni', k, v); v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9
    t = np.einsum('nij,nj->ni', d, v); e0 = m + v * t.max(1, keepdims=True); e1 = m + v * t.min(1, keepdims=True)
    q = lambda e: (np.clip(np.round(e[:, 0] / 255 * 31), 0, 31).astype(np.uint16) << 11) | (np.clip(np.round(e[:, 1] / 255 * 63), 0, 63).astype(np.uint16) << 5) | np.clip(np.round(e[:, 2] / 255 * 31), 0, 31).astype(np.uint16)
    def auf(c): r, g, bl = (c >> 11) & 31, (c >> 5) & 63, c & 31; return np.stack([r * 255 / 31, g * 255 / 63, bl * 255 / 31], 1)
    for lauf in range(2):
        c0, c1 = q(e0), q(e1); t_ = c0 < c1; c0, c1 = np.where(t_, c1, c0), np.where(t_, c0, c1); a0, a1 = auf(c0), auf(c1); pal = np.stack([a0, a1, (2 * a0 + a1) / 3, (a0 + 2 * a1) / 3], 1); i = ((b[:, :, None] - pal[:, None]) ** 2).sum(3).argmin(2)
        if lauf == 0:
            w = np.array([1, 0, 2 / 3, 1 / 3])[i]; aa = (w * w).sum(1); bb = ((1 - w) ** 2).sum(1); ab = (w * (1 - w)).sum(1); det = aa * bb - ab * ab; x0 = (w[:, :, None] * b).sum(1); x1 = ((1 - w)[:, :, None] * b).sum(1); g = det > 1e-3; de = np.where(g, det, 1)[:, None]
            n0 = (x0 * bb[:, None] - x1 * ab[:, None]) / de; n1 = (x1 * aa[:, None] - x0 * ab[:, None]) / de; e0 = np.where(g[:, None], np.clip(n0, 0, 255), a0); e1 = np.where(g[:, None], np.clip(n1, 0, 255), a1)
    i = np.where((c0 == c1)[:, None], 0, i).astype(np.uint32); bits = (i << (2 * np.arange(16, dtype=np.uint32))).sum(1).astype('<u4'); aus = np.zeros((n, 8), np.uint8); aus[:, 0:2] = c0.astype('<u2').view(np.uint8).reshape(n, 2); aus[:, 2:4] = c1.astype('<u2').view(np.uint8).reshape(n, 2); aus[:, 4:8] = bits.view(np.uint8).reshape(n, 4); return aus


def _alpha(a):
    n = len(a); a0 = a.max(1); a1 = a.min(1); w = np.array([[7 - k, k] for k in range(1, 7)]) / 7; pal = np.concatenate([a0[:, None], a1[:, None], a0[:, None] * w[:, 0] + a1[:, None] * w[:, 1]], 1); i = np.abs(a[:, :, None] - pal[:, None]).argmin(2).astype(np.uint64); i = np.where((a0 == a1)[:, None], 0, i)
    bits = (i << (3 * np.arange(16, dtype=np.uint64))).sum(1).astype('<u8'); aus = np.zeros((n, 8), np.uint8); aus[:, 0] = np.round(a0); aus[:, 1] = np.round(a1); aus[:, 2:8] = bits.view(np.uint8).reshape(n, 8)[:, :6]; return aus


def packe(a, alpha, stueck=1 << 17):
    b = _bloecke(a.astype(np.float32)); teile = []
    for s in range(0, len(b), stueck):
        c = b[s:s + stueck]; f = _farbe(c[..., :3]); teile.append(np.concatenate([_alpha(c[..., 3]), f], 1) if alpha else f)
    return np.concatenate(teile).tobytes()


def schreibe(datei, bild, alpha=None):
    """Bild (PIL oder Feld) als DXT5 (mit alpha) oder DXT1 schreiben. Kanten müssen Zweierpotenzen sein."""
    bild = bild if isinstance(bild, Image.Image) else Image.fromarray(bild); alpha = (bild.mode == 'RGBA') if alpha is None else alpha; a = np.asarray(bild.convert('RGBA')).astype(np.float32); h, w = a.shape[:2]; assert w & (w - 1) == 0 and h & (h - 1) == 0, (w, h)
    st = []; k = a
    while True:
        hh, ww = k.shape[:2]; p = np.pad(k, ((0, -hh % 4), (0, -ww % 4), (0, 0)), 'edge'); st.append(packe(p, alpha))
        if hh == 1 and ww == 1: break
        if hh > 1: k = (k[0::2] + k[1::2]) / 2
        if ww > 1: k = (k[:, 0::2] + k[:, 1::2]) / 2
    kopf = struct.pack('<4sIIIIIII44xII4sIIIIIIIIII', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000, h, w, len(st[0]), 0, len(st), 32, 4, b'DXT5' if alpha else b'DXT1', 0, 0, 0, 0, 0, 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0); assert len(kopf) == 128, len(kopf)
    with open(datei, 'wb') as f: f.write(kopf); [f.write(s) for s in st]
    return len(kopf) + sum(map(len, st))


def schreibe_roh(datei, bild):
    """Bild ungepackt als A8R8G8B8 mit Mipmaps schreiben (für die Farbtafel: feine Verläufe ohne Stufen)."""
    a = np.asarray(bild.convert('RGBA')).astype(np.float32); h, w = a.shape[:2]; st = []; k = a
    while True:
        st.append(np.round(k[..., [2, 1, 0, 3]]).astype(np.uint8).tobytes()); hh, ww = k.shape[:2]
        if hh == 1 and ww == 1: break
        if hh > 1: k = (k[0::2] + k[1::2]) / 2
        if ww > 1: k = (k[:, 0::2] + k[:, 1::2]) / 2
    kopf = struct.pack('<4sIIIIIII44xIIIIIIIIIIIII', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x8, h, w, w * 4, 0, len(st), 32, 0x41, 0, 32, 0xff0000, 0xff00, 0xff, 0xff000000, 0x1000 | 0x8 | 0x400000, 0, 0, 0, 0); assert len(kopf) == 128, len(kopf)
    with open(datei, 'wb') as f: f.write(kopf); [f.write(q) for q in st]
    return len(kopf) + sum(map(len, st))
