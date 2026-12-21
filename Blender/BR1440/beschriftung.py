"""Beschriftungen und Anzeigen als Texturen (alles im Code gezeichnet, keine Fotos):

- Schilderatlas je Lackierung: DB-Logo, Fahrzeugnummern, S-Bahn-Zeichen, Klassen-Zweier, Piktogramme,
  UIC-Nummer, Datenfelder, Verbundlogos, Alstom-Logo. Die Abziehbilder (Decals) im Modell zeigen
  jeweils auf ein Feld des Atlas – ein Material für alle Schilder eines Zuges.
- Zugzielanzeige als LED-Punktmatrix (bernsteinfarben), z. B. "S1 Bamberg".

Koordinaten im Atlas: Pixel, Zeile 0 oben. Die Felder werden als UV-Rechtecke (u0, v0, u1, v1)
in Blender-Konvention (v nach oben) zurückgegeben.
"""
import math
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
    """S-Bahn-Zeichen: grüner Kreis mit weißem S."""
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
    """S-Bahn-Zeichen + 'Bahn Nürnberg' (das Zeichen ersetzt das S)."""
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


def bahnland_bayern(px_h=128):
    """Aufkleber 'Bahnland Bayern' (blaues Feld)."""
    W = int(px_h * 2.7)
    img = Image.new("RGBA", (W, px_h), (0, 92, 169, 255))
    d = ImageDraw.Draw(img)
    f = _font(FONT_BOLD, int(px_h * 0.30))
    f2 = _font(FONT_REG, int(px_h * 0.16))
    d.text((px_h * 0.35, px_h * 0.16), "Bahnland", font=f, fill=WEISS + (255,))
    d.text((px_h * 0.35, px_h * 0.46), "Bayern", font=f, fill=WEISS + (255,))
    d.text((px_h * 0.35, px_h * 0.78), "Freistaat Bayern", font=f2, fill=WEISS + (255,))
    # Rautenband links
    for k in range(4):
        y = px_h * (0.12 + 0.2 * k)
        d.polygon([(px_h * 0.10, y), (px_h * 0.20, y + px_h * 0.08), (px_h * 0.10, y + px_h * 0.16), (px_h * 0.0, y + px_h * 0.08)],
                  fill=(255, 255, 255, 255))
    return img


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
    A.add("db_logo", db_logo_image(220))
    for n in nummern:
        A.add("nr_" + n, text_image(n, 72, WEISS, FONT_BOLD, pad=0.05))
    A.add("klasse2", klasse2(150))
    A.add("rad", bike_pictogram(160))
    A.add("rolli", wheelchair_pictogram(160))
    A.add("alstom", alstom_logo(200))
    A.add("datenfeld", datenfeld(96))
    if stadt:
        A.add("sbahn", s_bahn_schriftzug(stadt, 110))
    if "vgn" in extras:
        A.add("vgn", vgn_logo(160))
    if "bahnland" in extras:
        A.add("bahnland", bahnland_bayern(120))
    for n in nummern:
        uic = "94 80 " + n.replace(" ", " ") + " D-DB"
        A.add("uic_" + n, text_image(uic, 44, WEISS, FONT_REG, pad=0.05))
        if "hlb" in extras:
            A.add("et_" + n, text_image("ET " + n.split()[-1], 72, WEISS, FONT_BOLD, pad=0.05))
    for name, im in extras_bilder(lack, extras):
        A.add(name, im)
    A.bleed()
    return A


def extras_bilder(lack, extras):
    out = []
    if "hlb" in extras:
        out.append(("hlb_front", hlb_logo(150, WEISS, None)))
        out.append(("hlb_seite", hlb_logo(220, (20, 20, 24), "Hessenbahn GmbH")))
        out.append(("rmv", rmv_logo(120)))
    return out


def hlb_logo(px_h=200, farbe=(20, 20, 24), unterzeile=None):
    """HLB-Wortmarke 'HLBahn' (HLB fett, 'ahn' heller, rotes Dach über 'LB'); optional Unterzeile.
    Nachgezeichnet nach dem Foto ET 348, vereinfacht."""
    f = _font(FONT_BOLD, int(px_h * 0.62))
    f2 = _font(FONT_REG, int(px_h * 0.62))
    f3 = _font(FONT_REG, int(px_h * 0.16))
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w1 = d0.textlength("HLB", font=f)
    w2 = d0.textlength("ahn", font=f2)
    W = int(w1 + w2 + px_h * 0.2)
    H = px_h + (int(px_h * 0.25) if unterzeile else 0)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y0 = px_h * 0.28
    d.text((px_h * 0.05, y0), "HLB", font=f, fill=farbe + (255,))
    d.text((px_h * 0.05 + w1, y0), "ahn", font=f2, fill=(farbe if farbe == WEISS else (90, 90, 96)) + (255,))
    # rotes Dach (Pfeil) über L und B
    xl = px_h * 0.05 + d0.textlength("H", font=f)
    xr = px_h * 0.05 + w1
    d.polygon([(xl, y0 + px_h * 0.12), ((xl + xr) / 2, y0 - px_h * 0.22), (xr, y0 + px_h * 0.12),
               (xr - px_h * 0.08, y0 + px_h * 0.12), ((xl + xr) / 2, y0 - px_h * 0.08), (xl + px_h * 0.08, y0 + px_h * 0.12)],
              fill=(214, 22, 30, 255))
    if unterzeile:
        d.text((px_h * 0.06, px_h * 0.98), unterzeile, font=f3, fill=farbe + (255,))
    return img


def rmv_logo(px_h=120):
    """Verbundzeichen RMV (weißes Feld, blaue Schrift), vereinfacht."""
    W = int(px_h * 2.4)
    img = Image.new("RGBA", (W, px_h), (255, 255, 255, 255))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, px_h - 1), outline=(0, 70, 150, 255), width=max(2, px_h // 20))
    f = _font(FONT_BOLD, int(px_h * 0.7))
    tw = d.textlength("RMV", font=f)
    d.text(((W - tw) / 2, px_h * 0.08), "RMV", font=f, fill=(0, 70, 150, 255))
    return img


# ------------------------------------------------------------------ Zugzielanzeige
# 5x7-Punktschrift für Ziffern und Buchstaben (ASCII-Kunst, '#' = LED an)
def led_text_image(text, cols=None, rows=19, dot_px=8, color=(255, 150, 20), line_box=True):
    """Zugzielanzeige als LED-Punktmatrix. Der Text wird mit einer Rasterschrift auf ein Punktraster
    gesetzt (Liniennummer links in einem Rahmen, Ziel daneben). Rückgabe RGB-Bild (schwarzer Grund)."""
    line, _, ziel = text.partition(" ")
    # Rasterschrift: TTF in Zielhöhe rendern und auf Punkte abtasten
    f = _font(FONT_BOLD, 64)
    def raster(s, h_dots):
        d0 = ImageDraw.Draw(Image.new("L", (10, 10)))
        w = int(d0.textlength(s, font=f)) + 4
        im = Image.new("L", (w, 80), 0)
        ImageDraw.Draw(im).text((2, 0), s, font=f, fill=255)
        bb = im.getbbox() or (0, 0, 1, 1)
        im = im.crop((bb[0], bb[1], bb[2], bb[3]))
        sc = h_dots / im.height
        im = im.resize((max(1, int(round(im.width * sc))), h_dots), Image.BILINEAR)
        return (np.asarray(im) > 110)
    h_txt = 11
    a_line = raster(line, h_txt)
    a_ziel = raster(ziel, h_txt) if ziel else np.zeros((h_txt, 0), bool)
    pad = 3
    w_line = a_line.shape[1] + 2 * pad + 2
    total = w_line + 3 + a_ziel.shape[1] + 2
    cols = cols or max(total, 96)
    M = np.zeros((rows, cols), bool)
    y0 = (rows - h_txt) // 2
    x = 1
    if line_box:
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
