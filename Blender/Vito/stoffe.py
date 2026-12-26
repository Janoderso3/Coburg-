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
stoff('grill', (.045, .046, .049), .38, 0, .06); stoff('grillkante', (.30, .31, .32), .35, .4, .20); stoff('schwarz', (.012, .012, .013), .75); stoff('glanz', (.012, .012, .014), .12, 0, .16); stoff('scheibenrand', (.010, .010, .012), .10, 0, .14)
stoff('chrom', (.70, .71, .73), .12, 1, .62); stoff('spiegel', (.80, .81, .83), .10, 1, .55); stoff('lampengrau', (.17, .175, .18), .45, .1, .06); stoff('birne', (.92, .92, .88), .1, 0, .2); stoff('orange', (.92, .33, .03), .2, 0, .12); stoff('blinkhell', (.62, .60, .55), .15, 0, .2)
stoff('gummi', (.016, .016, .017), .75); stoff('stahl', (.22, .22, .23), .45, .7, .10); stoff('guss', (.10, .10, .105), .65, .4); stoff('filz', (.018, .018, .019), .95); stoff('unterboden', (.030, .030, .031), .85); stoff('reflektor', (.50, .012, .012), .2, 0, .12)
stoff('radblende', (.50, .51, .52), .30, .5, .14, 'vito_rad'); stoff('reifen', (.022, .022, .023), .85, 0, 0, 'vito_reifen'); stoff('rueckleuchte', (.5, .02, .02), .12, 0, .22, 'vito_leuchte'); stoff('kennzeichen', (.9, .9, .9), .5, 0, 0, 'vito_kennz'); stoff('schriftzug', (.7, .7, .72), .25, .6, 0, 'vito_schrift', durch=2)
stoff('glas', (.040, .050, .050), .04, 0, 1, 'vito_glas', durch=2, alpha=.42); stoff('glasklar', (.10, .13, .12), .04, 0, 1, 'vito_glasklar', durch=2, alpha=.20); stoff('klarglas', (.75, .77, .80), .03, 0, 1, 'vito_lampenglas', durch=2, alpha=.16); stoff('klarglas2', (.82, .83, .85), .05, 0, 0, 'vito_rippen', durch=2, alpha=.35); stoff('spiegelglas', (.55, .60, .64), .02, 1, .9, 'vito_spiegel')
# Leuchten an
stoff('licht_w', (1, .97, .90), 1, 0, 0, leucht=1); stoff('licht_o', (1, .50, .05), 1, 0, 0, leucht=1); stoff('licht_r', (.80, .04, .03), 1, 0, 0, leucht=1); stoff('licht_r2', (1, .10, .07), 1, 0, 0, leucht=1)


def ist_uni(n): return S[n]['bild'] is None


# ---------------------------------------------------------------- Farbtafel
ZELLE = 32; SEITE = 512; JE = SEITE // ZELLE


def _reihe(): return [n for n in S if ist_uni(n)]


def farb_uv(name):
    i = _reihe().index(name); return ((i % JE + .5) / JE, (i // JE + .5) / JE)


def srgb(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def farbtafel():
    """512er-Tafel mit einer Zelle je einfarbigem Stoff; Alpha = Spiegelung."""
    a = np.zeros((SEITE, SEITE, 4), np.uint8); a[..., 3] = 0
    for i, n in enumerate(_reihe()): x, y = i % JE * ZELLE, i // JE * ZELLE; a[y:y + ZELLE, x:x + ZELLE, :3] = np.round(srgb(S[n]['farbe']) * 255); a[y:y + ZELLE, x:x + ZELLE, 3] = round(S[n]['glanz'] * 255)
    return Image.fromarray(a, 'RGBA')


def grund(name):
    """Lackstoffe lack_s/lack_o/… auf den gemeinsamen Stoff zurückführen."""
    return 'lack' if name.startswith('lack_') else name
