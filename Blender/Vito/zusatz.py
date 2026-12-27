"""Kleinere Zusatzteile: Regentropfen auf den Scheiben, Hilfslinien der Rückfahrkamera, Türbild in den Anzeigen, Heckschriften, Zahlteller, Spiegelbilder."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely.geometry import Polygon, box
from netz import *
from shapely.ops import unary_union
import form as F, karosse as K, anbau as B, ivu as V, cockpit as C, anzeigen as Z, texturen as X

A = np.asarray


# ---------------------------------------------------------------- Spiegelbilder
FENSTER = .74                               # Ausschnitt der Spiegeltextur; der Rest ist Reserve zum Verstellen


def spiegelbild(n, u, v, fenster=FENSTER, mitte=(.5, .5)):
    """Seitenverkehrte Bildkoordinaten: u zeigt für den Fahrer nach rechts, v nach oben (Richtungen im Wagen); die längere Seite füllt den Ausschnitt."""
    P = n.P; a, b = P @ einheit(A(u, float)), P @ einheit(A(v, float)); g = max(np.ptp(a), np.ptp(b)) / fenster; am, bm = (a.min() + a.max()) / 2, (b.min() + b.max()) / 2; n.setze(U=np.c_[mitte[0] - (a - am) / g, mitte[1] - (b - bm) / g]); return n


# ---------------------------------------------------------------- Regen
WX, WZ0, WZ1 = .76, 1.225, 1.685            # Bereich der Frontscheibe im Regenbild (2048 × 1024)
WISCHER = ((-.56, .62, .62, -6, 1.0), (.03, .64, .64, -2, .93))      # wie in bau.py: Drehpunkt, Länge, Blatt, Ruhelage, Anteil von 92 Grad
KACHEL = .60


def wischfeld():
    """Von den Wischern überstrichene Fläche in Bildpunkten des Regenbilds: Liste von Vielecken."""
    L = []
    for px, l, bl, w0, f in WISCHER:
        o = A([px, 1.700 - .10 * (abs(px) / .75) ** 2, 1.196 - .010 * (abs(px) / .75) ** 2]); q = []; w = np.radians(np.linspace(w0, w0 - 92 * f, 40)); r1, r0 = l, max(l - bl, .06)
        for r, ww in ((r1, w), (r0, w[::-1])):
            for a in ww: q.append((o[0] + r * np.cos(a), o[2] - r * np.sin(a) * .588))
        q = A(q); L.append([tuple(p) for p in np.c_[(q[:, 0] + WX) / (2 * WX) * 2048, (WZ1 - q[:, 1]) / (WZ1 - WZ0) * 1024]])
    return L


def _tropfen(w, h, je, px, keim, kachel=True):
    """Tropfenbild RGBA: je = Tropfen, px = Bildpunkte je Millimeter."""
    r = np.random.default_rng(keim); H = np.zeros((h, w), np.float32); n = je
    for i in range(n):
        g = (r.random() ** 2.6 * 3.0 + .75) * px * (1.0 if r.random() < .93 else 1.45); x, y = r.uniform(0, w), r.uniform(0, h); s = 1 + r.random() * .5; k = int(np.ceil(g * s)) + 2; x0, y0 = int(x), int(y); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]; fx, fy = xx - (x - x0), yy - (y - y0); d = 1 - (fx / g) ** 2 - (fy / (g * s) + .18 * (fx / g) ** 2) ** 2; t = np.sqrt(np.clip(d, 0, 1)) * g
        ix, iy = (x0 + xx), (y0 + yy)
        if kachel: ix, iy = ix % w, iy % h
        else: m = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h); ix, iy, t = ix[m], iy[m], t[m]
        np.maximum.at(H, (iy, ix), t.astype(np.float32))
    gy, gx = np.gradient(H); gx, gy = np.clip(gx, -1.6, 1.6), np.clip(gy, -1.6, 1.6); da = np.clip(H / (px * .55), 0, 1); hell = np.clip((gy * .75 + gx * .35), -1, 1); f = 118 + 95 * np.clip(hell, 0, 1) - 80 * np.clip(-hell, 0, 1); rand = np.clip(np.hypot(gx, gy) * .9, 0, 1); a = da * (52 + 150 * rand); o = np.zeros((h, w, 4), np.uint8); o[..., 0] = np.clip(f * .97, 0, 255); o[..., 1] = np.clip(f, 0, 255); o[..., 2] = np.clip(f * 1.03, 0, 255); o[..., 3] = np.clip(a, 0, 235); return o


def regenbilder():
    """vito_regen (Kachel 60 cm), vito_regen_w (Wischfeld der Frontscheibe), vito_regen_r (Rest der Frontscheibe)."""
    k = _tropfen(1024, 1024, 5200, 1024 / 600, 3); g = _tropfen(2048, 1024, 9000, 2048 / 1520, 4, False); m = Image.new('L', (2048, 1024), 0); d = ImageDraw.Draw(m); [d.polygon(p, fill=255) for p in wischfeld()]; m = A(m.filter(ImageFilter.GaussianBlur(2.2))).astype(float) / 255; w, r = g.copy(), g.copy(); w[..., 3] = (g[..., 3] * m).astype(np.uint8); r[..., 3] = (g[..., 3] * (1 - m)).astype(np.uint8); return {'vito_regen': Image.fromarray(k, 'RGBA'), 'vito_regen_w': Image.fromarray(w, 'RGBA'), 'vito_regen_r': Image.fromarray(r, 'RGBA')}


def regenhaut(glas, art, mat='regen', d=.0014):
    """Scheibe als doppelseitige Tropfenhaut knapp vor dem Glas. art: v Front, s Seite, h Heck."""
    q = Netz(); g = glas.kopie(); g.mats = [mat] * len(g.mats); g.setze(P=g.P + g.N * d); P = g.P; g.setze(U=np.c_[(P[:, 0] + WX) / (2 * WX), (WZ1 - P[:, 2]) / (WZ1 - WZ0)] if art == 'v' else np.c_[P[:, 1] / KACHEL, -P[:, 2] / KACHEL] if art == 's' else np.c_[P[:, 0] / KACHEL, -P[:, 2] / KACHEL * 1.02]); q += g; q += g.umgedreht(); return q


# ---------------------------------------------------------------- Rückfahrkamera
KAM = dict(ort=(0, -2.752, .748), fov=104, neig=-27)       # Ort im Aufbau, Öffnung in Grad, Neigung
KB = (-.0975, .0975, -.0315, .0435)                         # Bildfeld auf dem Mittelbildschirm
STUFEN, LENK_MAX = 15, 35.                                  # Lenkstufen −7 … 7, Radeinschlag in Grad bei Anschlag


def kamerabild():
    """Fläche für das Bild der Rückfahrkamera im Mittelbildschirm."""
    x0, x1, z0, z1 = KB; b, h = x1 - x0, z1 - z0; return Netz().platte('kamera', box(x0, z0, x1, z1), .0004, mx=C.BS, uv=lambda q: np.c_[1 - (q[:, 0] - x0) / b, .5 - ((q[:, 1] - z0) / h - .5) * h / b])


def _bildpunkt(x, s):
    """Straßenpunkt (x rechts, s Meter hinter der Kamera) → (u, v) im Bildfeld 0–1 (rechts, unten)."""
    n = np.radians(-KAM['neig']); t = np.tan(np.radians(KAM['fov'] / 2)); h = KAM['ort'][2]; zc = s * np.cos(n) + h * np.sin(n); yc = s * np.sin(n) - h * np.cos(n); asp = (KB[3] - KB[2]) / (KB[1] - KB[0]); return .5 + x / (2 * zc * t), .5 - yc / (2 * zc * t) / asp


def linienbild():
    """Atlas 2048 × 1024 mit 4 × 4 Feldern: Fahrspur je Lenkstufe (gelb), Abstandslinien rot/gelb."""
    G = Image.new('RGBA', (2048, 1024), (255, 200, 0, 0)); radst = F.YV - F.YH; hinten = F.YH - KAM['ort'][1]
    for i in range(STUFEN):
        w = (i - STUFEN // 2) / (STUFEN // 2) * LENK_MAX; k = np.tan(np.radians(w)) / radst; b = Image.new('RGBA', (1536, 768), (255, 200, 0, 0)); d = ImageDraw.Draw(b)
        def ort(q, s):                      # q seitlich, s hinter der Kamera; Wagen fährt rückwärts auf dem Kreis um die Hinterachse (Lenkung rechts = +)
            l = s + hinten
            if abs(k) < 1e-4: return q, s
            R = 1 / k; a = l / abs(R); return R - (R - q) * np.cos(a), abs(R - q) * np.sin(a) - hinten
        def zug(p, farbe, dick):
            q = [(u * 1536, v * 768) for u, v in p if -1 < u < 2 and -1 < v < 2]
            if len(q) > 1: d.line(q, fill=(10, 12, 14, 150), width=dick + 5, joint='curve'); d.line(q, fill=farbe, width=dick, joint='curve')
        gelb, rot = (255, 206, 30, 255), (240, 44, 30, 255); st = np.linspace(.30, 3.6, 60)
        for q in (-1.02, 1.02): zug([_bildpunkt(*ort(q, s)) for s in st], gelb, 9)
        for s, f, br in ((.45, rot, 1.02), (1.2, gelb, 1.02), (3.6, gelb, 1.02)): zug([_bildpunkt(*ort(q, s)) for q in np.linspace(-br, br, 25)], f, 9 if s < 2 else 6)
        G.paste(b.resize((512, 256), Image.LANCZOS), (i % 4 * 512, i // 4 * 256))
    return G


def linien():
    """Je Lenkstufe eine durchsichtige Fläche über dem Kamerabild: Liste (Nummer, Netz)."""
    x0, x1, z0, z1 = KB; e = 1.5 / 2048; L = []
    for i in range(STUFEN): u, v = i % 4 / 4, i // 4 / 4; L.append((i, Netz().platte('linien', box(x0, z0, x1, z1), .0008, mx=C.BS, uv=lambda q: np.c_[u + e + (q[:, 0] - x0) / (x1 - x0) * (.25 - 2 * e), v + 2 * e + (z1 - q[:, 1]) / (z1 - z0) * (.25 - 4 * e)])))
    return L


# ---------------------------------------------------------------- Türbild
def tuerzeichen(ebene, seite, x, y, k, h=.0007):
    """Offene Türen im Bild von oben: Name → Netz. ebene = (Matrix, u0, v0, Breite, Höhe) der Seite, x, y, k wie bei anzeigen.draufsicht."""
    m, u0, v0, Br, Ho = ebene; W, Hh = seite; p = lambda q: Polygon([(u0 + (x + a * k) / W * Br, v0 - (y + b * k) / Hh * Ho) for a, b in q]); s = lambda q: [(-a, b) for a, b in q]
    fl = [(-55, -84), (-98, -60), (-95, -53), (-55, -73)]; hk = [(-46, 157), (46, 157), (38, 190), (-38, 190)]; mh = [(-39, -155), (39, -155), (33, -184), (-33, -184)]; ti = [(-55, -84), (-49, -84), (-49, -46), (-55, -46)]; so = [(49, -46), (55, -46), (55, 32), (49, 32)]; sb = [(61, 30), (69, 30), (69, 108), (61, 108)]
    q = lambda *g: Netz().platte('licht_r2', unary_union([p(a) for a in g]), h, mx=m); return dict(fl=q(fl, ti), fr=q(s(fl), s(ti)), schiebe=q(so, sb), heck=q(hk), haube=q(mh))


# ---------------------------------------------------------------- Heckschriften
def heckschrift(text, mitte, z, hoch, orte):
    """Schriftzug auf der Heckklappe, der Fläche folgend. mitte = x der Mitte (von hinten gesehen ist links −x)."""
    u0, v0, u1, v1 = orte[text]; b = hoch * ((u1 - u0) * 1024) / ((v1 - v0) * 512); x = np.linspace(mitte - b / 2, mitte + b / 2, 9); zz = np.linspace(z + hoch / 2, z - hoch / 2, 3); X_, Z_ = np.meshgrid(x, zz, indexing='ij'); P = np.stack([X_, B.hinten_y(X_, Z_) - .0016, Z_], -1); U = np.stack(np.meshgrid(np.linspace(u0, u1, 9), np.linspace(v0, v1, 3), indexing='ij'), -1); return Netz().flaeche('schriftzug', P, uv=U, nach=(0, -1, 0), winkel=60)


# ---------------------------------------------------------------- Zahlteller
TELLER = (-.196, .085, .004)                # Mitte im Gerätemaß des Druckers (links neben dem Gerät)


def zahlteller():
    """Kleine Geldschale links am Drucker, mit Arm an der Tragplatte."""
    m = V.IM @ verschiebe(*TELLER); n = Netz(); f = rrecht(-.058, -.075, .058, .075, .016); i = f.buffer(-.0045); n.prisma('ivu_schwarz', f.difference(i), -.006, .010, .0018, mx=m, stufen=2); n.platte('ivu_schwarz', i, -.0005, mx=m); n.prisma('ivu_schwarz', f, -.010, -.006, 0, mx=m)
    for k in range(5): n.quader('ivu_grau', (.086, .003, .0022), (0, -.044 + k * .022, .0004), 0, m)
    n.quader_mm('i_schwarz', (.03, -.02, -.016), (.115, .02, -.009), .002, m); return n


def teller_ort(): return tuple((V.IM @ verschiebe(*TELLER))[:3, 3])


def schein_ort(): return tuple((V.IM @ A([.044, .190, V.H + .045, 1]))[:3])


# ---------------------------------------------------------------- Bilder
def halttext():
    """Leuchtschrift „Wagen hält“ (512 × 96)."""
    b = Image.new('RGBA', (1024, 192), (255, 60, 30, 0)); d = ImageDraw.Draw(b); f = X.schrift(X.INTER % 'Bold', 132); d.text((512, 92), 'Wagen hält', fill=(255, 70, 36, 255), font=f, anchor='mm'); return b.resize((512, 96), Image.LANCZOS)


def umgebung(n=256):
    """Kugelförmiges Spiegelbild der Umgebung für [matl_envmap]: dunkler Boden, heller Horizont, Himmel (in Direct3D liegt der Himmel unten im Bild)."""
    y, x = np.mgrid[0:n, 0:n]; u, v = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1; r = np.clip(np.hypot(u, v), 0, 1); h = v * np.sqrt(np.clip(2 - r ** 2, 0, None)) * .72; r_ = np.random.default_rng(2); w = sum(np.sin(u * a + v * b + c) * d for a, b, c, d in r_.uniform((2, 6, 0, .2), (9, 16, 6, 1), (9, 4)))
    hi = np.stack([np.interp(h, [0, .10, .45, 1], c) for c in ((226, 188, 134, 96), (232, 206, 168, 136), (236, 224, 206, 184))], -1); hi += (np.clip(w, 0, 3) * 13 * (h > .1))[..., None]; bo = np.stack([np.interp(h, [-1, -.25, -.03, 0], c) for c in ((34, 52, 74, 120), (35, 52, 74, 120), (37, 52, 72, 118))], -1); g = np.clip((h + .015) / .03, 0, 1)[..., None]; return Image.fromarray(np.clip(bo * (1 - g) + hi * g, 0, 255).astype(np.uint8), 'RGB').filter(ImageFilter.GaussianBlur(1.2))
