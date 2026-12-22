"""Beschriftungen und Anzeigen als Texturen (alles im Code gezeichnet, keine Fotos):

- Schilderatlas je Lackierung: DB-Logo, Fahrzeugnummern, S-Bahn-Zeichen, Klassen-Zweier, Piktogramme,
  UIC-Nummer, Datenfelder, Verbundlogos, Alstom-Logo. Die Abziehbilder (Decals) im Modell zeigen
  jeweils auf ein Feld des Atlas – ein Material für alle Schilder eines Zuges.
- Zugzielanzeige als LED-Punktmatrix (bernsteinfarben), z. B. "S1 Bamberg".

Koordinaten im Atlas: Pixel, Zeile 0 oben. Die Felder werden als UV-Rechtecke (u0, v0, u1, v1)
in Blender-Konvention (v nach oben) zurückgegeben.
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union
from shapely import affinity

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_COND = "/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf"

ROT = (236, 0, 22)             # Verkehrsrot für Beschriftung auf Weiß (Logo-Rot)
WEISS = (255, 255, 255)
GRUEN_S = (0, 133, 62)         # S-Bahn-Grün


def _font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype(FONT_BOLD, size)


# ------------------------------------------------------------------ Vektorformen
def _rr(x0, y0, x1, y1, r, n=12):
    r = min(r, (x1 - x0) / 2 - 1e-6, (y1 - y0) / 2 - 1e-6)
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=n)


def db_logo_shapes(h=1.0):
    """DB-Logo als Flächen (Einheit: Logohöhe h). Rückgabe (rahmen, innen, buchstaben); x nach rechts,
    y nach oben, Ursprung unten links. Seitenverhältnis 1,4 : 1 (Rahmen rund 1/9 der Höhe)."""
    w = 1.4 * h
    outer = _rr(0, 0, w, h, 0.16 * h)
    t = 0.105 * h
    inner = _rr(t, t, w - t, h - t, 0.075 * h)
    # Buchstaben: kräftige, rechteckige Grotesk mit runden Bäuchen (D und B)
    cap = 0.56 * h               # Versalhöhe
    y0 = (h - cap) / 2
    st = 0.135 * h               # Strichstärke
    gap = 0.07 * h
    dw = 0.43 * h                # Breite D
    bw = 0.40 * h                # Breite B
    x_d = (w - (dw + gap + bw)) / 2
    x_b = x_d + dw + gap

    def bowl(x0, ya, x1, yb, r):
        o = _rr(x0 - r, ya, x1, yb, r)
        i = _rr(x0 - r + st, ya + st, x1 - st, yb - st, max(r - st, 0.012 * h))
        return o.difference(i)
    # D: Stamm + Bauch
    d = unary_union([box(x_d, y0, x_d + st, y0 + cap),
                     bowl(x_d + st * 0.5, y0, x_d + dw, y0 + cap, 0.17 * h).intersection(box(x_d, y0, x_d + dw, y0 + cap))])
    # B: Stamm + zwei Bäuche (oben etwas schmaler)
    ym = y0 + cap * 0.52
    b_lo = bowl(x_b + st * 0.5, y0, x_b + bw, ym + st / 2, 0.12 * h)
    b_hi = bowl(x_b + st * 0.5, ym - st / 2, x_b + bw - 0.03 * h, y0 + cap, 0.11 * h)
    b = unary_union([box(x_b, y0, x_b + st, y0 + cap), b_lo, b_hi]).intersection(box(x_b, y0, x_b + bw, y0 + cap))
    return outer.difference(inner), inner, unary_union([d, b])


def _fill(draw, geom, color, sx, sy, ox, oy, H):
    """shapely-Fläche (y nach oben) in ein PIL-Bild zeichnen (Skalierung sx/sy px je Einheit)."""
    geoms = getattr(geom, "geoms", [geom])
    for g in geoms:
        if g.is_empty or not hasattr(g, "exterior"):
            continue
        ext = [(ox + x * sx, oy + H - y * sy) for x, y in g.exterior.coords]
        draw.polygon(ext, fill=color)
        for ring in g.interiors:
            pts = [(ox + x * sx, oy + H - y * sy) for x, y in ring.coords]
            draw.polygon(pts, fill=(0, 0, 0, 0))


def draw_shapes(size, layers, unit_w, unit_h, ss=4):
    """Bild (RGBA) aus Schichten [(geom, farbe)], Einheitenbereich unit_w x unit_h auf size Pixel.
    Überabtastung ss für glatte Kanten."""
    W, H = size
    big = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    for geom, col in layers:
        lay = Image.new("RGBA", big.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        _fill(d, geom, col + (255,) if len(col) == 3 else col, W * ss / unit_w, H * ss / unit_h, 0, 0, H * ss)
        big = Image.alpha_composite(big, lay)
    return big.resize((W, H), Image.LANCZOS)


# ------------------------------------------------------------------ Einzelschilder
def db_logo_image(px_h=256, on_red=True):
    """DB-Logo: auf rotem Lack weißes Feld mit rotem Rahmen und roten Buchstaben."""
    rahmen, innen, buch = db_logo_shapes(1.0)
    w = int(px_h * 1.4)
    return draw_shapes((w, px_h), [(rahmen, ROT), (innen, WEISS), (buch, ROT)], 1.4, 1.0)


def text_image(text, px_h, color=WEISS, font=FONT_BOLD, pad=0.08, bg=None, tracking=0.0):
    f = _font(font, int(px_h * 0.86))
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    if tracking:
        widths = [d0.textlength(c, font=f) for c in text]
        tw = sum(widths) + tracking * px_h * (len(text) - 1)
    else:
        tw = d0.textlength(text, font=f)
    W = int(tw + 2 * pad * px_h)
    img = Image.new("RGBA", (W, px_h), bg or (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    asc, desc = f.getmetrics()
    y = (px_h - (asc + desc)) / 2 + px_h * 0.02
    if tracking:
        x = pad * px_h
        for c, cw in zip(text, widths):
            d.text((x, y), c, font=f, fill=color)
            x += cw + tracking * px_h
    else:
        d.text((pad * px_h, y), text, font=f, fill=color)
    return img


def s_bahn_logo(px=256, color=GRUEN_S):
    """S-Bahn-Zeichen: grüner Kreis mit weißem S (Original: Commons "S-Bahn-Logo.svg")."""
    try:
        return logo_bild("S-Bahn-Logo.png").resize((px, px), Image.LANCZOS)
    except OSError:
        pass
    ss = 4
    big = Image.new("RGBA", (px * ss, px * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    d.ellipse((0, 0, px * ss - 1, px * ss - 1), fill=color + (255,))
    f = _font(FONT_BOLD, int(px * ss * 0.82))
    tw = d.textlength("S", font=f)
    asc, desc = f.getmetrics()
    d.text(((px * ss - tw) / 2, (px * ss - asc - desc) / 2 + px * ss * 0.035), "S", font=f, fill=WEISS + (255,))
    return big.resize((px, px), Image.LANCZOS)


def s_bahn_schriftzug(stadt="Nürnberg", px_h=128, color=WEISS):
    """S-Bahn-Zeichen + 'Bahn Nürnberg' (das Zeichen ersetzt das S). Für Nürnberg das Original (Commons
    "S-Bahn Nürnberg logo.svg"), Schrift weiß wie am Zug."""
    if stadt == "Nürnberg":
        try:
            im = _einfaerben(logo_bild("S-Bahn_Nuernberg_logo.png"), color, nur_dunkel=True)
            return im.resize((int(im.width * px_h / im.height), px_h), Image.LANCZOS)
        except OSError:
            pass
    logo = s_bahn_logo(px_h)
    t = text_image("Bahn " + stadt, int(px_h * 0.86), color, FONT_REG, pad=0.05)
    W = logo.width + int(px_h * 0.12) + t.width
    img = Image.new("RGBA", (W, px_h), (0, 0, 0, 0))
    img.alpha_composite(logo, (0, 0))
    img.alpha_composite(t, (logo.width + int(px_h * 0.12), int((px_h - t.height) / 2 + px_h * 0.04)))
    return img


def bike_pictogram(px=256, color=WEISS, stroke=0.07):
    """Fahrrad-Piktogramm (Umriss)."""
    ss = 4
    S = px * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = int(S * stroke)
    r = S * 0.2
    c1 = (S * 0.24, S * 0.66)
    c2 = (S * 0.76, S * 0.66)
    for c in (c1, c2):
        d.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=color + (255,), width=lw)
    pedal = (S * 0.47, S * 0.66)
    seat = (S * 0.40, S * 0.36)
    head = (S * 0.70, S * 0.32)
    for a, b in ((c1, pedal), (pedal, seat), (seat, c1), (pedal, (S * 0.66, S * 0.40)), (seat, (S * 0.66, S * 0.40)),
                 ((S * 0.66, S * 0.40), c2), ((S * 0.66, S * 0.40), head)):
        d.line([a, b], fill=color + (255,), width=lw)
    d.line([(S * 0.33, S * 0.33), (S * 0.47, S * 0.33)], fill=color + (255,), width=lw)
    d.line([head, (S * 0.80, S * 0.30)], fill=color + (255,), width=lw)
    return img.resize((px, px), Image.LANCZOS)


def wheelchair_pictogram(px=256, fg=WEISS, bg=(0, 94, 168)):
    """Rollstuhl-Piktogramm auf blauem Feld."""
    ss = 4
    S = px * ss
    img = Image.new("RGBA", (S, S), bg + (255,))
    d = ImageDraw.Draw(img)
    lw = int(S * 0.07)
    d.ellipse((S * 0.42, S * 0.10, S * 0.56, S * 0.24), fill=fg + (255,))
    d.line([(S * 0.47, S * 0.28), (S * 0.45, S * 0.58), (S * 0.70, S * 0.58), (S * 0.78, S * 0.82)], fill=fg + (255,), width=lw)
    d.line([(S * 0.46, S * 0.40), (S * 0.66, S * 0.40)], fill=fg + (255,), width=lw)
    d.arc((S * 0.18, S * 0.42, S * 0.64, S * 0.88), 60, 330, fill=fg + (255,), width=lw)
    return img.resize((px, px), Image.LANCZOS)


def klasse2(px_h=256, color=WEISS):
    return text_image("2", px_h, color, FONT_BOLD, pad=0.06)


def alstom_logo(px=256, color=(235, 238, 240)):
    """Alstom-Bildmarke (Kreis-Schleife) mit Schriftzug darunter, vereinfacht."""
    ss = 4
    S = px * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = int(S * 0.045)
    d.ellipse((S * 0.30, S * 0.06, S * 0.70, S * 0.46), outline=color + (255,), width=lw)
    d.arc((S * 0.38, S * 0.16, S * 0.62, S * 0.40), 200, 470, fill=color + (255,), width=lw)
    f = _font(FONT_BOLD, int(S * 0.15))
    tw = d.textlength("ALSTOM", font=f)
    d.text(((S - tw) / 2, S * 0.56), "ALSTOM", font=f, fill=color + (255,))
    return img.resize((px, px), Image.LANCZOS)


def vgn_logo(px=256):
    """Verbundzeichen VGN (grüner Ring mit Schriftzug), vereinfacht."""
    ss = 4
    S = px * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, S - 1, S - 1), fill=(255, 255, 255, 255))
    d.ellipse((S * 0.06, S * 0.06, S * 0.94, S * 0.94), outline=(0, 140, 70, 255), width=int(S * 0.11))
    f = _font(FONT_BOLD, int(S * 0.30))
    tw = d.textlength("VGN", font=f)
    d.text(((S - tw) / 2, S * 0.30), "VGN", font=f, fill=(0, 100, 60, 255))
    return img.resize((px, px), Image.LANCZOS)


def _einfaerben(im, farbe, nur_dunkel=False):
    """Logo umfärben (Alpha bleibt). nur_dunkel: nur dunkle Pixel (z. B. schwarze Schrift) umfärben."""
    a = np.asarray(im.convert("RGBA")).copy()
    if nur_dunkel:
        m = a[..., :3].astype(int).sum(-1) < 200
    else:
        m = a[..., 3] > 0
    a[m, 0], a[m, 1], a[m, 2] = farbe
    return Image.fromarray(a, "RGBA")


def bahnland_bayern(px_h=128):
    """Aufkleber 'Bahnland Bayern' wie an der S-Bahn Nürnberg (Foto S-Bahn Nürnberg 01: blaues Feld
    1,23 x 0,25 m, links ein weißes Band): Wortmarke aus Commons "Bahnland Bayern logo.svg", weiß."""
    ss = 2
    H = px_h * ss
    W = int(H * 4.9)
    img = Image.new("RGBA", (W, H), (0, 94, 170, 255))
    d = ImageDraw.Draw(img)
    d.polygon([(0, H * 0.30), (W * 0.17, H), (0, H)], fill=(255, 255, 255, 255))
    d.polygon([(0, H * 0.05), (W * 0.035, H * 0.05), (W * 0.24, H), (W * 0.205, H)], fill=(255, 255, 255, 255))
    wm = _einfaerben(logo_bild("Bahnland_Bayern_logo.png"), (255, 255, 255))
    hw = int(H * 0.82)
    wm = wm.resize((int(wm.width * hw / wm.height), hw), Image.LANCZOS)
    img.alpha_composite(wm, (int(W * 0.34), int((H - hw) / 2)))
    return img.resize((W // ss, H // ss), Image.LANCZOS)


def datenfeld(px_h=128, color=WEISS):
    """Kleine Datenfelder (Bremse, Länge, Gewicht) als Kästchen mit Strichen."""
    W = int(px_h * 2.2)
    img = Image.new("RGBA", (W, px_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(2, px_h // 28)
    d.rectangle((2, 2, px_h * 0.95, px_h - 3), outline=color + (255,), width=lw)
    d.rectangle((px_h * 0.2, px_h * 0.25, px_h * 0.75, px_h * 0.75), outline=color + (255,), width=lw)
    f = _font(FONT_BOLD, int(px_h * 0.34))
    d.text((px_h * 1.1, px_h * 0.05), "✱", font=_font("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(px_h * 0.4)), fill=color + (255,))
    d.rectangle((px_h * 1.05, px_h * 0.52, W - 3, px_h - 3), outline=color + (255,), width=lw)
    d.text((px_h * 1.15, px_h * 0.55), "R 100", font=_font(FONT_BOLD, int(px_h * 0.3)), fill=color + (255,))
    return img


# ------------------------------------------------------------------ Atlas
class Atlas:
    """Einfacher Zeilenpacker für Schilder."""

    def __init__(self, size=2048, pad=6):
        self.size = size
        self.img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        self.x = pad
        self.y = pad
        self.row_h = 0
        self.pad = pad
        self.felder = {}

    def add(self, name, im):
        p = self.pad
        if self.x + im.width + p > self.size:
            self.x = p
            self.y += self.row_h + p
            self.row_h = 0
        if self.y + im.height + p > self.size:
            raise RuntimeError("Atlas voll: " + name)
        self.img.alpha_composite(im, (self.x, self.y))
        S = self.size
        # UV (Blender, v nach oben): unten links (u0, v0), oben rechts (u1, v1); halbes Pixel Rand
        u0 = (self.x + 0.5) / S
        u1 = (self.x + im.width - 0.5) / S
        v1 = 1 - (self.y + 0.5) / S
        v0 = 1 - (self.y + im.height - 0.5) / S
        self.felder[name] = (u0, v0, u1, v1, im.width / im.height)
        self.x += im.width + p
        self.row_h = max(self.row_h, im.height)
        return self.felder[name]

    def bleed(self):
        """Farbe in durchsichtige Ränder ausbluten lassen (keine dunklen Säume bei Mipmaps)."""
        a = np.asarray(self.img).astype(np.float32)
        rgb = a[..., :3]
        al = a[..., 3:] / 255.0
        acc = rgb * al
        w = al.copy()
        for _ in range(4):
            acc2 = acc.copy()
            w2 = w.copy()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                acc2 += np.roll(np.roll(acc, dy, 0), dx, 1)
                w2 += np.roll(np.roll(w, dy, 0), dx, 1)
            acc, w = acc2, w2
        fill = acc / np.maximum(w, 1e-6)
        out = np.where(al > 0.01, rgb, fill)
        res = np.concatenate([out, a[..., 3:]], axis=-1)
        self.img = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGBA")


def baue_atlas(lack, nummern, stadt=None, extras=()):
    """Atlas für eine Lackierung. nummern: Liste der Fahrzeugnummern (z. B. '1440 032')."""
    A = Atlas(2048)
    A.add("db_logo", db_logo_bild(220))
    for n in nummern:
        A.add("nr_" + n, text_image(n, 72, WEISS, FONT_BOLD, pad=0.05))
    A.add("klasse2", klasse2(150))
    A.add("rad", bike_pictogram(160))
    A.add("rolli", wheelchair_pictogram(160))
    A.add("alstom", alstom_zug_bild(200))
    A.add("datenfeld", datenfeld(96))
    A.add("klappe_l", klappe_bild(80))
    A.add("klappe_r", klappe_bild(80, spiegeln=True))
    if stadt:
        A.add("sbahn", s_bahn_schriftzug(stadt, 110))
    if "vgn" in extras:
        A.add("vgn", vgn_logo(160))
    if "bahnland" in extras:
        A.add("bahnland", bahnland_bayern(120))
    for n in nummern:
        uic = uic_nummer(n, "D-HEB" if "hlb" in extras else "D-DB")
        # HLB: dunkel auf Silber über der Schürze (Foto ET 163), DB: weiß auf der Schürze
        A.add("uic_" + n, text_image(uic, 44, (34, 34, 38) if "hlb" in extras else WEISS, FONT_REG, pad=0.05))
    if "hlb" in extras:
        n = nummern[0]
        A.add("et_" + n, text_image("ET " + n.split()[-1], 72, WEISS,
                                    "/usr/share/fonts/opentype/inter/InterDisplay-BoldItalic.otf", pad=0.05))
    for name, im in extras_bilder(lack, extras):
        A.add(name, im)
    A.bleed()
    return A


def extras_bilder(lack, extras):
    out = []
    if "hlb" in extras:
        out.append(("hlb_front", hlb_logo(150, front=True)[0]))
        out.append(("hlb_seite", hlb_logo(200)[0]))
        out.append(("rmv", rmv_logo(120)))
        out.append(("pfeil", pfeil_logo(100)))
        out.append(("rad_hlb", rad_hlb(200)))
        out.append(("klasse1_hlb", klasse_hlb("1")))
        out.append(("klasse2_hlb", klasse_hlb("2")))
    return out


FONT_HLB = "/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf"
FONT_HLB2 = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
LOGO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos")


def logo_bild(datei):
    """Original-Logo aus logos/ (Quellen und Lizenzen: logos/QUELLEN.md)."""
    return Image.open(os.path.join(LOGO_DIR, datei)).convert("RGBA")


def _maske_rand(maske, px):
    """Maske (L) um px Pixel erweitern."""
    from PIL import ImageFilter
    k = 2 * int(px) + 1
    return maske.filter(ImageFilter.MaxFilter(k)) if k > 1 else maske


def hlb_logo(cap_px=200, front=False, unterzeile="Hessenbahn GmbH"):
    """HLB-Wortmarke 'HLBahn' wie am Zug (Fotos ET 350, Bad Vilbel): Original-Bildmarke 'HLB' mit rotem Dach
    (Commons "HLB-Logo.svg"), dahinter 'ahn' hellgrau mit grauem Rand, darunter 'Hessenbahn GmbH'.
    Seite (auf Gelb): heller Rand um Buchstaben und Dach. Front (auf Rot): Buchstaben mit weißem Rand,
    das Dach nur als weiße Linie.
    Rückgabe (Bild, Maße): Maße in Vielfachen der Versalhöhe C (Breite, Höhe, Grundlinie von unten,
    linke Kante des H vom linken Bildrand)."""
    ss = 2
    C = cap_px * ss
    roh = logo_bild("HLB-Logo.png")
    a = np.asarray(roh).astype(int)
    schwarz = (a[..., 3] > 128) & (a[..., 0] < 90) & (a[..., 1] < 90)
    rot = (a[..., 3] > 128) & (a[..., 0] > 140) & (a[..., 1] < 90)
    zeilen = np.where(schwarz.any(1))[0]
    cap_oben, grund = zeilen.min(), zeilen.max() + 1
    sk = C / (grund - cap_oben)
    W0, H0 = int(roh.width * sk), int(roh.height * sk)
    def maske(m):
        return Image.fromarray((m * 255).astype(np.uint8), "L").resize((W0, H0), Image.LANCZOS)
    m_s, m_r = maske(schwarz), maske(rot)
    grund_px = grund * sk
    pad = int(C * 0.10)
    f = _font(FONT_HLB, int(C / 0.727))
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w_ahn = d0.textlength("ahn", font=f)
    W = int(pad + W0 + C * 0.02 + w_ahn + pad)
    sub = int(C * 0.52) if unterzeile else 0
    Hh = int(pad + H0 + sub + pad * 0.5)
    img = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
    hell = (250, 246, 228)
    dunkel = (22, 22, 26)
    ox, oy = pad, pad
    def schicht(m, farbe):
        lay = Image.new("RGBA", (W0, H0), farbe + (255,))
        lay.putalpha(m)
        img.alpha_composite(lay, (ox, oy))
    if front:
        rand_r = Image.fromarray(((np.asarray(_maske_rand(m_r, C * 0.035)).astype(int)
                                   - np.asarray(m_r).astype(int)).clip(0, 255)).astype(np.uint8), "L")
        schicht(rand_r, (255, 255, 255))
        schicht(_maske_rand(m_s, C * 0.035), (255, 255, 255))
        schicht(m_s, dunkel)
    else:
        schicht(_maske_rand(Image.fromarray(np.maximum(np.asarray(m_s), np.asarray(m_r)), "L"), C * 0.03), hell)
        schicht(m_r, (214, 0, 38))
        schicht(m_s, dunkel)
    # hessischer Löwe weiß im roten Dach zwischen L und B (Fotos ET 163, ET 350; aus Commons
    # "Coat of arms of Hesse.svg"): 0,5 C hoch, Oberkante 0,2 C unter der Versalhöhe
    try:
        loewe = logo_bild("hessen_loewe.png")
        zeile = int(cap_oben * sk + 0.45 * C)
        reihe = np.asarray(m_s)[min(zeile, H0 - 1)] > 128
        laeufe, innen, x_an = [], False, 0
        for x, v in enumerate(reihe):
            if v and not innen:
                innen, x_an = True, x
            elif not v and innen:
                innen = False
                laeufe.append((x_an, x))
        if len(laeufe) >= 3:
            gx0, gx1 = laeufe[-2][1], laeufe[-1][0]          # Lücke zwischen L und B
            lh = int(0.50 * C)
            lw = int(loewe.width * lh / loewe.height)
            lw = min(lw, int((gx1 - gx0) * 0.95))
            lh = int(loewe.height * lw / loewe.width)
            lo = loewe.resize((lw, lh), Image.LANCZOS)
            img.alpha_composite(lo, (int(ox + (gx0 + gx1) / 2 - lw / 2), int(oy + cap_oben * sk + 0.20 * C)))
    except OSError:
        pass
    d = ImageDraw.Draw(img)
    asc = f.getmetrics()[0]
    x_ahn = ox + W0 * 0.985
    y_txt = oy + grund_px - asc
    d.text((x_ahn, y_txt), "ahn", font=f, fill=(222, 226, 232, 255), stroke_width=int(C * 0.035),
           stroke_fill=(120, 124, 132, 255))
    # Breite der Buchstaben HLB (ohne Dach) für die Unterzeile
    spalten = np.where(np.asarray(m_s).max(0) > 128)[0]
    x_h, x_b = ox + spalten.min(), ox + spalten.max()
    if unterzeile:
        tmp = Image.new("RGBA", (int(C * 6), int(C * 0.6)), (0, 0, 0, 0))
        f2 = _font(FONT_HLB2, int(C * 0.30 / 0.727))
        ImageDraw.Draw(tmp).text((2, 0), unterzeile, font=f2, fill=dunkel + (255,) if not front else (40, 10, 10, 255))
        tmp = tmp.crop(tmp.getbbox())
        ziel_w = int(x_b - x_h)
        tmp = tmp.resize((ziel_w, max(1, int(tmp.height * 0.92))), Image.LANCZOS)
        img.alpha_composite(tmp, (int(x_h), int(oy + grund_px + C * 0.16)))
    out = img.resize((W // ss, Hh // ss), Image.LANCZOS)
    masse = dict(breite=W / C, hoehe=Hh / C, grund=(Hh - (oy + grund_px)) / C, links=x_h / C)
    return out, masse


def db_logo_bild(px_h=220):
    """DB-Logo (Commons "Deutsche Bahn AG-Logo.svg", unverändert gerendert)."""
    im = logo_bild("Deutsche_Bahn_AG-Logo.png")
    return im.resize((int(im.width * px_h / im.height), px_h), Image.LANCZOS)


def alstom_zug_bild(px_h=256):
    """Alstom-Zeichen wie auf der Zugfront: Ringsymbol über dem Schriftzug, weiß (aus Commons
    "Alstom logo.svg", siehe logos/alstom_zug.js)."""
    im = logo_bild("alstom_zug.png")
    return im.resize((int(im.width * px_h / im.height), px_h), Image.LANCZOS)


def rad_hlb(px_h=200, rot=(214, 34, 44), rand=(96, 22, 30)):
    """Großes Fahrrad-Piktogramm der HLB (rot mit dunklem Rand, Seitenverhältnis 2 : 1, Foto Bad Vilbel)."""
    ss = 3
    H = px_h * ss
    W = 2 * H
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = 0.40 * H
    c1, c2 = (0.46 * H, 0.56 * H), (1.54 * H, 0.56 * H)
    tret = (0.98 * H, 0.60 * H)
    sattel = (0.80 * H, 0.16 * H)
    lenk = (1.34 * H, 0.16 * H)
    rahmen = [(c1, tret), (tret, sattel), (sattel, c1), (tret, (1.30 * H, 0.26 * H)), (sattel, (1.30 * H, 0.26 * H)),
              ((1.30 * H, 0.26 * H), c2), ((1.30 * H, 0.26 * H), lenk)]
    for col, lw in ((rand, 0.085), (rot, 0.045)):
        w = int(H * lw)
        for c in (c1, c2):
            rr = r + w / 2                                 # Strich mittig auf dem Radius
            d.ellipse((c[0] - rr, c[1] - rr, c[0] + rr, c[1] + rr), outline=col + (255,), width=w)
        for a, b in rahmen:
            d.line([a, b], fill=col + (255,), width=w, joint="curve")
        d.line([(0.68 * H, 0.14 * H), (0.92 * H, 0.14 * H)], fill=col + (255,), width=w)
        d.line([lenk, (1.50 * H, 0.10 * H)], fill=col + (255,), width=w)
        rt = 0.07 * H + w / 2
        d.ellipse((tret[0] - rt, tret[1] - rt, tret[0] + rt, tret[1] + rt), outline=col + (255,), width=w)
    return img.resize((W // ss, H // ss), Image.LANCZOS)


def klasse_hlb(ziffer, px_h=300, farbe=(24, 24, 28)):
    """Klassenschild der HLB: große schwarze Ziffer, darunter das Rauchverbotszeichen (Foto Bad Vilbel:
    Ziffer 0,26 m hoch, Schild 0,55 m)."""
    ss = 2
    H = px_h * ss
    W = int(0.36 * H)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = _font("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", int(0.47 * H / 0.727))
    asc = f.getmetrics()[0]
    tw = d.textlength(ziffer, font=f)
    d.text(((W - tw) / 2, 0.49 * H - asc), ziffer, font=f, fill=farbe + (255,))
    # Rauchverbot: Kreis mit Zigarette und Schrägstrich
    cx, cy, r = W / 2, 0.70 * H, 0.15 * H
    lw = int(0.022 * H)
    d.rectangle((cx - 0.10 * H, cy - 0.018 * H, cx + 0.07 * H, cy + 0.018 * H), fill=farbe + (255,))
    d.rectangle((cx + 0.08 * H, cy - 0.018 * H, cx + 0.10 * H, cy + 0.018 * H), fill=farbe + (255,))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=farbe + (255,), width=lw)
    d.line([(cx - 0.7 * r, cy - 0.7 * r), (cx + 0.7 * r, cy + 0.7 * r)], fill=farbe + (255,), width=lw)
    return img.resize((W // ss, H // ss), Image.LANCZOS)


def uic_pruefziffer(ziffern):
    """Selbstprüfziffer der UIC-Fahrzeugnummer (Gewichte 2-1-2-1..., Quersummen addieren)."""
    s = 0
    for i, c in enumerate(ziffern):
        v = int(c) * (2 if i % 2 == 0 else 1)
        s += v // 10 + v % 10
    return (10 - s % 10) % 10


def uic_nummer(nr, halter="D-DB"):
    z = "9480" + nr.replace(" ", "")
    return f"94 80 {nr}-{uic_pruefziffer(z)} {halter}"


def rmv_logo(px_h=120):
    """Verbundzeichen RMV (Original: Commons "Rhein-Main-Verkehrsverbund logo.svg", weißes R und V, mintgrünes M
    wie am Zug, Foto ET 350) mit schmalem weißem Aufkleberrand."""
    im = logo_bild("Rhein-Main-Verkehrsverbund_logo.png")
    rand = int(im.height * 0.035)
    m = _maske_rand(im.split()[3], rand)
    out = Image.new("RGBA", (im.width + 2 * rand, im.height + 2 * rand), (0, 0, 0, 0))
    weiss = Image.new("RGBA", im.size, (255, 255, 255, 255))
    weiss.putalpha(m)
    out.alpha_composite(weiss, (rand, rand))
    out.alpha_composite(im, (rand, rand))
    return out.resize((int(out.width * px_h / out.height), px_h), Image.LANCZOS)


def pfeil_logo(px_h=120):
    """Zweites Zeichen neben dem RMV-Logo am HLB-Vierteiler (Foto Bad Vilbel, nachgezeichnet): blauer Balken
    links unten, grüner Balken rechts oben, dazwischen ein weißes Feld, oben eine grüne und unten eine blaue
    Spitze, heller Rand. Seitenverhältnis 2,65 : 1."""
    ss = 4
    H = px_h * ss
    W = int(H * 2.65)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    def P(pts):
        return [(x / 76.0 * W, y / 28.7 * H) for x, y in pts]
    blau, gruen, rand = (34, 46, 120, 255), (58, 104, 50, 255), (250, 240, 200, 255)
    formen = [(P([(0, 13), (50, 13), (50, 21), (0, 21)]), blau),
              (P([(25, 8), (76, 8), (76, 15), (25, 15)]), gruen),
              (P([(24, 12), (35, 1), (38, 12)]), gruen),
              (P([(35, 20), (44, 20), (39, 27.7)]), blau),
              (P([(28, 13), (48, 13), (48, 19), (28, 19)]), (236, 238, 246, 255))]
    m = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(m)
    for pts, _ in formen:
        dm.polygon(pts, fill=255)
    hell = Image.new("RGBA", (W, H), rand)
    hell.putalpha(_maske_rand(m, H * 0.035))
    img.alpha_composite(hell)
    for pts, col in formen:
        d.polygon(pts, fill=col)
    return img.resize((W // ss, H // ss), Image.LANCZOS)


def klappe_bild(px_h=120, spiegeln=False):
    """Umriss der Wartungsklappe unter dem Logo (Fotos Bad Vilbel, Forstbrücke): Trapez, vordere Kante schräg,
    als schmale dunkle Fuge mit heller Lichtkante. spiegeln: schräge Kante rechts im Bild."""
    ss = 4
    H = px_h * ss
    W = int(H * 2.0)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = H * 0.05
    pts = [(W * 0.18 + m, m), (W - m, m), (W - m, H - m), (m, H - m)]
    if spiegeln:
        pts = [(W - x, y) for x, y in pts]
    lw = int(H * 0.035)
    d.line(pts + [pts[0]], fill=(255, 255, 255, 70), width=lw * 2, joint="curve")
    d.line(pts + [pts[0]], fill=(10, 10, 12, 200), width=lw, joint="curve")
    return img.resize((W // ss, H // ss), Image.LANCZOS)


# ------------------------------------------------------------------ Zugzielanzeige
# 5x7-Punktschrift für Ziffern und Buchstaben (ASCII-Kunst, '#' = LED an)
def zugziel_atlas(ziele, cols=160, rows=19, dot_px=4):
    """Alle Zugziele in einer Textur, je Ziel zwei Zeilen untereinander (Zeile 2j: Ziel, Zeile 2j+1:
    Liniennummer und "über …"; ohne Zwischenhalte steht dort noch einmal das Ziel). Ziele ohne
    Liniennummer (z. B. 'Nicht einsteigen') stehen ohne Rahmen; '' ist eine dunkle Anzeige."""
    def zeile(txt):
        if not txt:
            return Image.new("RGB", (cols * dot_px, rows * dot_px), (6, 5, 4))
        erstes = txt.split(" ", 1)[0]
        mit_linie = any(c.isdigit() for c in erstes) and len(erstes) <= 5
        return led_text_image(txt if mit_linie else " " + txt, cols=cols, rows=rows, dot_px=dot_px,
                              line_box=mit_linie)
    bilder = []
    for eintrag in ziele:
        ziel, ueber = eintrag if isinstance(eintrag, tuple) else (eintrag, "")
        bilder.append(zeile(ziel))
        if ueber and ziel:
            bilder.append(zeile(ziel.split(" ", 1)[0] + " " + ueber))
        else:
            bilder.append(zeile(ziel))
    out = Image.new("RGB", (cols * dot_px, rows * dot_px * len(bilder)), (6, 5, 4))
    for k, b in enumerate(bilder):
        out.paste(b, (0, k * rows * dot_px))
    return out


INTER = "/usr/share/fonts/opentype/inter/Inter-"


def _passend(d, text, font_pfad, groesse, breite, minimum=14):
    """Schrift so weit verkleinern, dass text in breite passt."""
    g = groesse
    while g > minimum:
        f = _font(font_pfad, g)
        if d.textlength(text, font=f) <= breite:
            return f
        g -= 2
    return _font(font_pfad, minimum)


def fahrgastinfo_seiten(ziele, betreiber="hlb", w=512, h=384, spalten=5):
    """TFT-Fahrgastinformation (4:3) für alle Zugziele als Raster-Atlas (Zeile für Zeile, links oben Ziel 0).
    Je Seite: Kopfzeile mit Linie, Ziel und Uhr; "Nächster Halt" groß; darunter die folgenden Halte mit
    Ankunftszeiten am Linienband; Fußzeile mit Betreiberzeichen. HLB im Hausblau mit gelber Kante, DB weiß mit
    roter Kante (S-Bahn mit grünem Linienzeichen). Rückgabe (Bild, spalten, zeilen)."""
    import masse as MA
    zeilen = (len(ziele) + spalten - 1) // spalten
    atlas = Image.new("RGB", (w * spalten, h * zeilen), (6, 7, 9))
    hlb = betreiber == "hlb"
    blau, gelb, rot = (4, 28, 104), (250, 198, 0), (214, 34, 36)
    db_rot, dunkel, grau = (236, 0, 22), (24, 28, 36), (96, 102, 112)
    fuss_logo = None
    if hlb:
        logo, _ = hlb_logo(60)
        fuss_logo = logo.resize((int(logo.width * 30 / logo.height), 30), Image.LANCZOS)
        rmv = rmv_logo(26)
    else:
        fuss_logo = db_logo_bild(26)
        rmv = None
    for k, eintrag in enumerate(ziele):
        ziel, _ = eintrag if isinstance(eintrag, tuple) else (eintrag, "")
        x0, y0 = (k % spalten) * w, (k // spalten) * h
        if not ziel:
            continue                                     # dunkler Bildschirm
        im = Image.new("RGB", (w, h), (246, 247, 249))
        d = ImageDraw.Draw(im)
        erstes, _, rest = ziel.partition(" ")
        mit_linie = any(c.isdigit() for c in erstes) and len(erstes) <= 5
        s_bahn = mit_linie and erstes.startswith("S")
        linienfarbe = rot if hlb else (GRUEN_S if s_bahn else db_rot)
        # Kopfzeile
        if hlb:
            d.rectangle((0, 0, w, 70), fill=blau)
            d.rectangle((0, 70, w, 76), fill=gelb)
            kopf_txt, uhr_txt = (255, 255, 255), (220, 228, 245)
        else:
            d.rectangle((0, 0, w, 76), fill=(255, 255, 255))
            d.rectangle((0, 0, w, 6), fill=db_rot)
            d.line((0, 76, w, 76), fill=(210, 214, 220), width=2)
            kopf_txt, uhr_txt = dunkel, grau
        fu = _font(INTER + "SemiBold.otf", 24)
        d.text((w - 16 - d.textlength("12:34", font=fu), 22), "12:34", font=fu, fill=uhr_txt)
        x = 16
        if mit_linie:
            fl = _font(INTER + "Bold.otf", 28)
            tw = d.textlength(erstes, font=fl)
            if hlb:
                d.rounded_rectangle((x, 15, x + tw + 20, 57), radius=7, fill=(255, 255, 255))
                d.text((x + 10, 18), erstes, font=fl, fill=blau)
            elif s_bahn:
                d.rounded_rectangle((x, 15, x + tw + 24, 57), radius=21, fill=GRUEN_S)
                d.text((x + 12, 18), erstes, font=fl, fill=(255, 255, 255))
            else:
                d.rounded_rectangle((x, 15, x + tw + 20, 57), radius=5, fill=(70, 76, 86))
                d.text((x + 10, 18), erstes, font=fl, fill=(255, 255, 255))
            x += tw + 36
            titel = rest
        else:
            titel = ziel
        ft = _passend(d, titel, INTER + "Bold.otf", 30, w - x - 100)
        d.text((x, 36 - ft.size * 0.62), titel, font=ft, fill=kopf_txt)
        halte = MA.halte(ziel)
        if not halte:
            # Sonderanzeige
            fb = _passend(d, ziel, INTER + "Bold.otf", 42, w - 60)
            tw = d.textlength(ziel, font=fb)
            d.text(((w - tw) / 2, 170), ziel, font=fb, fill=dunkel)
        else:
            # Nächster Halt
            d.text((22, 92), "Nächster Halt", font=_font(INTER + "SemiBold.otf", 19), fill=blau if hlb else db_rot)
            fn = _passend(d, halte[0], INTER + "Bold.otf", 42, w - 44, 22)
            d.text((20, 116), halte[0], font=fn, fill=dunkel)
            # Ausstiegsseite (Tür mit Pfeil)
            rechts = k % 2 == 0
            ax, ay = 22, 172
            d.rounded_rectangle((ax, ay, ax + 16, ay + 22), radius=2, outline=grau, width=2)
            pf = [(ax + 22, ay + 11), (ax + 32, ay + 4), (ax + 32, ay + 18)] if not rechts else \
                 [(ax + 36, ay + 11), (ax + 26, ay + 4), (ax + 26, ay + 18)]
            d.polygon(pf, fill=grau)
            d.text((ax + 44, ay + 1), "Ausstieg " + ("rechts" if rechts else "links"),
                   font=_font(INTER + "Medium.otf", 17), fill=grau)
            # folgende Halte (höchstens vier Zeilen, sonst gekürzt mit "…")
            folge = halte[1:]
            if len(folge) > 4:
                folge = folge[:2] + ["…", folge[-1]]
            ty = 214
            zeile_h = 31
            minute = 36
            zeiten = []
            for nm in [halte[0]] + folge:
                if nm == "…":
                    zeiten.append(None)
                    minute += 6
                else:
                    zeiten.append(minute)
                    minute += 3
            if folge:
                lx = 92
                d.line((lx, ty + 6, lx, ty + (len(folge) - 1) * zeile_h + 12), fill=linienfarbe, width=6)
                for i, (nm, mi) in enumerate(zip(folge, zeiten[1:])):
                    yy = ty + i * zeile_h
                    letzter = i == len(folge) - 1
                    if nm == "…":
                        for q in range(3):
                            d.ellipse((lx - 2, yy + 4 + q * 7, lx + 2, yy + 8 + q * 7), fill=(255, 255, 255))
                        continue
                    r = 9 if letzter else 7
                    d.ellipse((lx - r, yy + 9 - r, lx + r, yy + 9 + r), fill=linienfarbe if letzter else (255, 255, 255),
                              outline=linienfarbe, width=3)
                    d.text((22, yy - 2), f"12:{mi:02d}", font=_font(INTER + "SemiBold.otf", 18), fill=grau)
                    fnm = _passend(d, nm, INTER + ("Bold.otf" if letzter else "Medium.otf"), 21, w - 130, 14)
                    d.text((112, yy - 3), nm, font=fnm, fill=dunkel)
        # Fußzeile
        d.rectangle((0, h - 40, w, h), fill=(232, 235, 240))
        if fuss_logo is not None:
            im.paste(fuss_logo, (14, h - 35), fuss_logo if fuss_logo.mode == "RGBA" else None)
        if rmv is not None:
            im.paste(rmv, (w - rmv.width - 14, h - 33), rmv)
        elif s_bahn:
            d.text((w - 14 - d.textlength("S-Bahn Nürnberg", font=_font(INTER + "SemiBold.otf", 16)), h - 30),
                   "S-Bahn Nürnberg", font=_font(INTER + "SemiBold.otf", 16), fill=grau)
        atlas.paste(im, (x0, y0))
    return atlas, spalten, zeilen


def innenanzeige_atlas(ziele, cols=160, rows=19, dot_px=4):
    """LED-Innenanzeige (orange) über den Durchgängen: je Ziel zwei Zeilen wie die Zugzielanzeige außen
    (Zeile 2j: Linie und Ziel, Zeile 2j+1: "Nächster Halt: …")."""
    import masse as MA

    def zeile(txt, box_=True):
        if not txt:
            return Image.new("RGB", (cols * dot_px, rows * dot_px), (6, 5, 4))
        erstes = txt.split(" ", 1)[0]
        mit_linie = box_ and any(c.isdigit() for c in erstes) and len(erstes) <= 5
        return led_text_image(txt if mit_linie else " " + txt, cols=cols, rows=rows, dot_px=dot_px, line_box=mit_linie)
    bilder = []
    for eintrag in ziele:
        ziel, _ = eintrag if isinstance(eintrag, tuple) else (eintrag, "")
        hl = MA.halte(ziel)
        bilder.append(zeile(ziel))
        bilder.append(zeile("Nächster Halt: " + hl[0], box_=False) if hl else zeile(ziel))
    out = Image.new("RGB", (cols * dot_px, rows * dot_px * len(bilder)), (6, 5, 4))
    for k, b in enumerate(bilder):
        out.paste(b, (0, k * rows * dot_px))
    return out


def led_text_image(text, cols=None, rows=19, dot_px=8, color=(255, 150, 20), line_box=True):
    """Zugzielanzeige als LED-Punktmatrix. Der Text wird mit einer Rasterschrift auf ein Punktraster
    gesetzt (Liniennummer links in einem Rahmen, Ziel daneben). Rückgabe RGB-Bild (schwarzer Grund)."""
    line, _, ziel = text.partition(" ")
    # Rasterschrift: TTF in Zielhöhe rendern und auf Punkte abtasten
    f = _font(FONT_BOLD, 64)
    def raster(s, h_dots, w_max=None):
        if not s:
            return np.zeros((h_dots, 0), bool)
        d0 = ImageDraw.Draw(Image.new("L", (10, 10)))
        w = int(d0.textlength(s, font=f)) + 4
        im = Image.new("L", (w, 90), 0)
        ImageDraw.Draw(im).text((2, 0), s, font=f, fill=255)
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop((bb[0], bb[1], bb[2], bb[3]))
        sc = h_dots / im.height
        wd = max(1, int(round(im.width * sc)))
        if w_max and wd > w_max:
            wd = w_max                       # lange Ziele schmaler setzen (wie die echte Anzeige)
        im = im.resize((wd, h_dots), Image.BILINEAR)
        return (np.asarray(im) > 110)
    h_txt = 11
    a_line = raster(line, h_txt)
    pad = 3
    w_line = a_line.shape[1] + 2 * pad + 2 if line else 0
    a_ziel = raster(ziel, h_txt, (cols - w_line - 6) if cols else None) if ziel else np.zeros((h_txt, 0), bool)
    total = w_line + 3 + a_ziel.shape[1] + 2
    cols = cols or max(total, 96)
    M = np.zeros((rows, cols), bool)
    y0 = (rows - h_txt) // 2
    x = 1
    if line_box and line:
        M[y0 - pad + 1, x:x + w_line] = True
        M[y0 + h_txt + pad - 2, x:x + w_line] = True
        M[y0 - pad + 1:y0 + h_txt + pad - 1, x] = True
        M[y0 - pad + 1:y0 + h_txt + pad - 1, x + w_line - 1] = True
    M[y0:y0 + h_txt, x + pad + 1:x + pad + 1 + a_line.shape[1]] |= a_line
    xz = x + w_line + 3
    wz = min(a_ziel.shape[1], cols - xz)
    M[y0:y0 + h_txt, xz:xz + wz] |= a_ziel[:, :wz]
    # Punkte zeichnen
    H, W = rows * dot_px, cols * dot_px
    img = Image.new("RGB", (W, H), (6, 5, 4))
    d = ImageDraw.Draw(img)
    r = dot_px * 0.38
    off = tuple(int(c * 0.06) for c in color)
    for j in range(rows):
        for i in range(cols):
            cx, cy = (i + 0.5) * dot_px, (j + 0.5) * dot_px
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color if M[j, i] else off)
    return img
