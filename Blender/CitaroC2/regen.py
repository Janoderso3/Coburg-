"""Regentropfen auf den Scheiben des Citaro C2: eine dünne, doppelseitige Haut vor jedem Glas, die Frontscheibe geteilt in Wischfeld und Rand."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import haut                                                     # setzt den Pfad zu den gemeinsamen Modulen
from netz import Netz, einheit
import anbau as B

A = np.asarray
WX, WZ0, WZ1 = 1.16, 1.02, 2.50             # Bereich der Frontscheibe im Regenbild (2048 × 1306 → 2048 × 1024 gestaucht)
KACHEL = .60


def wischfeld():
    """Von den beiden Wischern überstrichene Flächen in Bildpunkten des Regenbilds: Liste von Vielecken."""
    L = []
    for s in 'LR':
        d = B.WISCHER[s]; _, p, ax, w = B.wischer(s); a, b = (B._w(*q, .010) for q in d['blatt']); q = []
        for e, ww in ((a, np.linspace(0, w, 40)), (b, np.linspace(w, 0, 40))):
            for g in np.radians(ww): v = A(e) - p; q.append(p + v * math.cos(g) + np.cross(ax, v) * math.sin(g) + ax * (ax @ v) * (1 - math.cos(g)))
        q = A(q); L.append([tuple(p_) for p_ in np.c_[(q[:, 0] + WX) / (2 * WX) * 2048, (WZ1 - q[:, 2]) / (WZ1 - WZ0) * 1024]])
    return L


def _tropfen(w, h, je, px, py, keim, kachel=True):
    """Tropfenbild RGBA: je = Tropfen, px/py = Bildpunkte je Millimeter quer und hoch."""
    r = np.random.default_rng(keim); H = np.zeros((h, w), np.float32)
    for _ in range(je):
        g = (r.random() ** 2.6 * 3.2 + .8) * (1.0 if r.random() < .93 else 1.45); x, y = r.uniform(0, w), r.uniform(0, h); s = 1 + r.random() * .5; kx, ky = int(np.ceil(g * px)) + 2, int(np.ceil(g * s * py)) + 2; x0, y0 = int(x), int(y); yy, xx = np.mgrid[-ky:ky + 1, -kx:kx + 1]; fx, fy = (xx - (x - x0)) / px, (yy - (y - y0)) / py; t = np.sqrt(np.clip(1 - (fx / g) ** 2 - (fy / (g * s) + .18 * (fx / g) ** 2) ** 2, 0, 1)) * g; ix, iy = x0 + xx, y0 + yy
        if kachel: ix, iy = ix % w, iy % h
        else: m = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h); ix, iy, t = ix[m], iy[m], t[m]
        np.maximum.at(H, (iy, ix), t.astype(np.float32))
    gy, gx = np.gradient(H); gx, gy = np.clip(gx * px, -1.6, 1.6), np.clip(gy * py, -1.6, 1.6); da = np.clip(H / .55, 0, 1); hell = np.clip(gy * .75 + gx * .35, -1, 1); f = 118 + 95 * np.clip(hell, 0, 1) - 80 * np.clip(-hell, 0, 1); rand = np.clip(np.hypot(gx, gy) * .9, 0, 1); o = np.zeros((h, w, 4), np.uint8); o[..., 0] = np.clip(f * .97, 0, 255); o[..., 1] = np.clip(f, 0, 255); o[..., 2] = np.clip(f * 1.03, 0, 255); o[..., 3] = np.clip(da * (52 + 150 * rand), 0, 235); return o


def bilder():
    """c2_regen (Kachel 60 cm), c2_regen_w (Wischfeld der Frontscheibe), c2_regen_r (Rest der Frontscheibe)."""
    k = _tropfen(1024, 1024, 5200, 1024 / 600, 1024 / 600, 3); g = _tropfen(2048, 1024, 15000, 2048 / (2000 * WX), 1024 / (1000 * (WZ1 - WZ0)), 4, False); m = Image.new('L', (2048, 1024), 0); d = ImageDraw.Draw(m); [d.polygon(p, fill=255) for p in wischfeld()]; m = A(m.filter(ImageFilter.GaussianBlur(2.2))).astype(float) / 255; w, r = g.copy(), g.copy(); w[..., 3] = (g[..., 3] * m).astype(np.uint8); r[..., 3] = (g[..., 3] * (1 - m)).astype(np.uint8)
    return dict(c2_regen=Image.fromarray(k, 'RGBA'), c2_regen_w=Image.fromarray(w, 'RGBA'), c2_regen_r=Image.fromarray(r, 'RGBA'))


def haut_(glas, art, mat='regen', d=.0016):
    """Scheibe als doppelseitige Tropfenhaut knapp vor dem Glas. art: v Front, s Seite, h Heck."""
    q = Netz(); g = glas.kopie(); g.mats = [mat] * len(g.mats); g.setze(P=g.P + g.N * d); P = g.P; g.setze(U=np.c_[(P[:, 0] + WX) / (2 * WX), (WZ1 - P[:, 2]) / (WZ1 - WZ0)] if art == 'v' else np.c_[P[:, 1 if art == 's' else 0] / KACHEL, -P[:, 2] / KACHEL]); q += g; q += g.umgedreht(); return q
