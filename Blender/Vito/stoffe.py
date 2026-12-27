"""Stoffe des Vito. bild = Texturdatei (ohne Endung); ohne bild kommt die Farbe aus der gemeinsamen Farbtafel 'farben'.
glanz = Spiegelung 0–1 (Alphakanal der Textur für [matl_envmap]); durch = 0 deckend, 1 ausgestanzt, 2 durchsichtig (mit alpha)."""
import numpy as np
from PIL import Image

S = {}


def stoff(name, farbe=(.5, .5, .5), rauh=.6, metall=0., glanz=0., bild=None, durch=0, alpha=1., leucht=0., korn=0.):
    S[name] = dict(farbe=farbe, rauh=rauh, metall=metall, glanz=glanz, bild=bild, durch=durch, alpha=alpha, leucht=leucht, korn=korn)


# außen
stoff('lack', (.8, .8, .8), .22, 0, .16, 'vito_lack')
stoff('plaste', (.060, .062, .065), .55, 0, .035, korn=.010); stoff('spiegelkappe', (.052, .053, .057), .35, 0, .08); stoff('griff', (.045, .046, .050), .45, 0, .05)
stoff('grill', (.026, .0265, .028), .38, 0, .06); stoff('grillkante', (.30, .31, .32), .35, .4, .20); stoff('schwarz', (.012, .012, .013), .75); stoff('glanz', (.012, .012, .014), .12, 0, .16); stoff('scheibenrand', (.010, .010, .012), .10, 0, .14)
stoff('chrom', (.70, .71, .73), .12, 1, .62); stoff('spiegel', (.80, .81, .83), .10, 1, .55); stoff('lampengrau', (.17, .175, .18), .45, .1, .06); stoff('lampenrand', (.066, .068, .072), .42, 0, .05); stoff('lampenschwarz', (.011, .011, .013), .16, 0, .13); stoff('lampensilber', (.40, .41, .43), .24, .8, .30); stoff('lichtleiter', (.68, .70, .72), .20, 0, .14); stoff('linse', (.50, .51, .53), .08, 0, .35, 'vito_linse'); stoff('birne', (.92, .92, .88), .1, 0, .2); stoff('orange', (.92, .33, .03), .2, 0, .12); stoff('blinkhell', (.62, .60, .55), .15, 0, .2)
stoff('gummi', (.016, .016, .017), .75); stoff('fuge', (.0085, .0085, .009), .95); stoff('stahl', (.22, .22, .23), .45, .7, .10); stoff('guss', (.10, .10, .105), .65, .4); stoff('filz', (.018, .018, .019), .95); stoff('unterboden', (.030, .030, .031), .85); stoff('reflektor', (.50, .012, .012), .2, 0, .12)
stoff('radblende', (.50, .51, .52), .30, .5, .14); stoff('reifen', (.022, .022, .023), .85, 0, 0, 'vito_reifen'); stoff('rueckleuchte', (.5, .02, .02), .12, 0, .22, 'vito_leuchte'); stoff('kennzeichen', (.9, .9, .9), .5, 0, 0, 'vito_kennz'); stoff('schriftzug', (.7, .7, .72), .25, .6, 0, 'vito_schrift', durch=2)
stoff('glas', (.040, .050, .050), .04, 0, 1, 'vito_glas', durch=2, alpha=.42); stoff('glasklar', (.10, .13, .12), .04, 0, 1, 'vito_glasklar', durch=2, alpha=.20); stoff('klarglas', (.75, .77, .80), .03, 0, 1, 'vito_lampenglas', durch=2, alpha=.16); stoff('klarglas2', (.82, .83, .85), .05, 0, 0, 'vito_rippen', durch=2, alpha=.35); stoff('spiegelglas', (.55, .60, .64), .02, 1, .9, 'vito_spiegel')
# Leuchten an
stoff('licht_w', (1, .97, .90), 1, 0, 0, leucht=1); stoff('licht_o', (1, .50, .05), 1, 0, 0, leucht=1); stoff('licht_r', (.80, .04, .03), 1, 0, 0, leucht=1); stoff('licht_r2', (1, .10, .07), 1, 0, 0, leucht=1)


def ist_uni(n): return S[n]['bild'] is None


# ---------------------------------------------------------------- Farbtafel
SEITE = 512; ZEILE = 8; F0, F1 = .05, 1.15       # Tafelgröße, Zeilenhöhe, Helligkeitsfaktor am Anfang und Ende des matten Teils
MATT, HOCH = .60, .50                       # Anteil des matten Teils am Verlauf, größte Aufhellung durch Glanzlicht (Bildwert)


def _reihe(): return [n for n in S if ist_uni(n)]


def srgb(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def farb_uv(name, f=1., h=0.):
    """Bildkoordinate eines einfarbigen Stoffs mit Helligkeitsfaktor f und Glanzlicht h (Bildwert, der dazukommt); Zahl oder Feld."""
    i = _reihe().index(name); f, h = np.asarray(f, float), np.asarray(h, float); c = max(float(srgb(S[name]['farbe']).mean()), .02); f = np.clip(f, F0, F1) + h / c; t = np.where(f <= F1, MATT * (f - F0) / (F1 - F0), MATT + (1 - MATT) * np.clip((f - F1) * c / HOCH, 0, 1))
    u = (i % 2 * 256 + 4 + 248 * np.clip(t, 0, 1)) / SEITE; v = (i // 2 * ZEILE + ZEILE / 2) / SEITE; return (float(u), v) if u.ndim == 0 else np.c_[u, np.full(len(u), v)]


def farbtafel():
    """512er-Tafel, je einfarbigem Stoff ein Verlauf von dunkel über die Stofffarbe zum Glanzlicht; Alpha = Spiegelung, in dunklen Ecken schwächer."""
    a = np.zeros((SEITE, SEITE, 4)); t = np.clip((np.arange(256) + .5 - 4) / 248, 0, 1); f = F0 + (F1 - F0) * np.clip(t / MATT, 0, 1); h = HOCH * np.clip((t - MATT) / (1 - MATT), 0, 1)
    for i, n in enumerate(_reihe()): x, y = i % 2 * 256, i // 2 * ZEILE; a[y:y + ZEILE, x:x + 256, :3] = np.clip(srgb(S[n]['farbe']) * f[:, None] + h[:, None] * (.975, .99, 1.02), 0, 1); a[y:y + ZEILE, x:x + 256, 3] = S[n]['glanz'] * np.clip((f - .10) / .60, .08, 1)
    return Image.fromarray(np.round(a * 255).astype(np.uint8), 'RGBA')


def grund(name):
    """Lackstoffe lack_s/lack_o/… auf den gemeinsamen Stoff zurückführen."""
    return 'lack' if name.startswith('lack_') else name

# innen
stoff('i_dunkel', (.038, .043, .050), .70, 0, .02, korn=.10); stoff('i_mittel', (.108, .118, .132), .72, 0, .02, korn=.08); stoff('i_hell', (.300, .315, .335), .75, 0, .02, korn=.06); stoff('i_himmel', (.47, .49, .51), .95, korn=.12); stoff('i_boden', (.066, .076, .088), .80, 0, .02, korn=.10); stoff('i_teppich', (.030, .031, .033), .98, korn=.2)
stoff('i_schwarz', (.018, .018, .020), .60, 0, .04, korn=.05); stoff('i_glanz', (.008, .008, .010), .14, 0, .14); stoff('i_chrom', (.30, .305, .315), .22, 1, .30); stoff('i_alu', (.36, .37, .38), .40, .8, .12); stoff('i_gelb', (.75, .52, .02), .6); stoff('i_gitter', (.005, .005, .006), .9); stoff('gurt', (.020, .020, .022), .85)
stoff('c_oben', (.068, .075, .085), .55, 0, .03, korn=.05); stoff('c_mitte', (.060, .067, .077), .52, 0, .035, korn=.04); stoff('c_unten', (.036, .041, .048), .55, 0, .03, korn=.05); stoff('leder', (.056, .062, .071), .42, 0, .05, korn=.04);
stoff('c_platte', (.056, .063, .072), .42, 0, .04, korn=.02); stoff('c_nabe', (.060, .068, .079), .46, 0, .04, korn=.03); stoff('c_feld', (.018, .019, .022), .28, 0, .08); stoff('c_fuge', (.011, .0125, .015), .9); stoff('c_licht', (.150, .155, .165), .5, 0, .03); stoff('c_linie', (.300, .310, .325), .5); stoff('c_silber', (.270, .277, .290), .36, .8, .12)
stoff('zeiger', (.80, .02, .015), .4)
stoff('kombi', (.02, .02, .02), .4, 0, 0, 'vito_kombi'); stoff('tft', (.02, .05, .2), .3, 0, 0, 'vito_tft', leucht=1); stoff('mbux', (.02, .05, .2), .3, 0, 0, 'vito_mbux', leucht=1); stoff('innenspiegel', (.5, .55, .6), .02, 1, .9, 'vito_spiegel'); stoff('lampenglas_i', (.75, .76, .74), .35, 0, .08)
stoff('paddel', (.085, .088, .092), .40, .5, .08)
stoff('s_rand', (.028, .030, .034), .86, korn=.15); stoff('s_mitte', (.040, .041, .045), .95, bild='vito_stoff'); stoff('s_schale', (.040, .042, .046), .60, 0, .02, korn=.08); stoff('s_fuss', (.090, .093, .10), .45, .5, .05); stoff('i_rot', (.70, .03, .02), .5)
stoff('ivu_grau', (.085, .088, .094), .55, 0, .03, korn=.03); stoff('ivu_schwarz', (.022, .022, .024), .45, 0, .05); stoff('ivu_hell', (.23, .24, .25), .5, 0, .03); stoff('ivu_blau', (.10, .42, .72), .5); stoff('ivu', (.02, .1, .3), .3, 0, 0, 'vito_ivu', leucht=1); stoff('ivu_kunde', (.02, .1, .3), .3, 0, 0, 'vito_ivu_kunde', leucht=1)
stoff('fahrschein', (.92, .93, .92), .8, bild='vito_fahrschein'); stoff('led_grund', (.010, .010, .009), .5); stoff('ziel', (.7, .9, .2), 1, bild='vito_ziel', leucht=1); stoff('led_maske', (.01, .01, .01), .6, bild='vito_ledmaske', durch=2)
stoff('symbol', (.80, .82, .84), .5, 0, 0, 'vito_symbole', durch=2, leucht=.35); stoff('symbol_d', (.05, .05, .06), .5, 0, 0, 'vito_symbole', durch=2); stoff('symbol_an', (1, 1, 1), .5, 0, 0, 'vito_symbole', durch=2, leucht=1); stoff('symbol_w', (.85, .86, .88), .5); stoff('licht_g', (.10, .95, .25), 1, leucht=1); stoff('klick', (1, 1, 1), 1, 0, 0, 'vito_klick', durch=2, alpha=0); stoff('halttext', (1, .3, .1), 1, 0, 0, 'vito_halt', durch=2, leucht=1); stoff('text', (1, 1, 1), 1, 0, 0, 'vito_text', durch=2, leucht=1)
stoff('kamera', (.05, .05, .06), .5, 0, 0, 'vito_kamera', leucht=1); stoff('linien', (1, .8, .1), 1, 0, 0, 'vito_linien', durch=2, leucht=1)
stoff('regen', (.6, .62, .65), .1, 0, 0, 'vito_regen', durch=2); stoff('regen_w', (.6, .62, .65), .1, 0, 0, 'vito_regen_w', durch=2); stoff('regen_r', (.6, .62, .65), .1, 0, 0, 'vito_regen_r', durch=2)
stoff('schatten', (0, 0, 0), 1, 0, 0, 'vito_schatten', durch=2); stoff('leder_loch', (0, 0, 0), 1, 0, 0, 'vito_leder', durch=2)
