"""Stoffe des Citaro C2, aufgebaut wie beim Vito: bild = Texturdatei (ohne Endung); ohne bild kommt die Farbe aus der gemeinsamen Farbtafel 'farben'.
glanz = Spiegelung 0–1; durch = 0 deckend, 1 ausgestanzt, 2 durchsichtig (mit alpha); leucht = 1 leuchtet selbst. Farben sind linear."""
import numpy as np
from PIL import Image

S = {}


def rgb(r, g, b): f = lambda c: c / 255 / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4; return (f(r), f(g), f(b))
def stoff(name, farbe=(.5, .5, .5), rauh=.6, metall=0., glanz=0., bild=None, durch=0, alpha=1., leucht=0., korn=0.): S[name] = dict(farbe=farbe, rauh=rauh, metall=metall, glanz=glanz, bild=bild, durch=durch, alpha=alpha, leucht=leucht, korn=korn)


# ---------------------------------------------------------------- außen
stoff('lack', rgb(239, 240, 238), .24, 0, .10); stoff('dach', rgb(232, 234, 232), .34, 0, .05); stoff('fuge', (.010, .010, .011), .9); stoff('dunkel', (.009, .009, .010), .85); stoff('band', (.0070, .0074, .0082), .06, 0, .22); stoff('bandfuge', (.0020, .0020, .0022), .9); stoff('leiste', (.016, .0155, .0155), .30, 0, .12)
stoff('frontkappe', (.0068, .0070, .0076), .07, 0, .22); stoff('frontdruck', (.0062, .0064, .0070), .06, 0, .22); stoff('heckscheibe', (.0062, .0064, .0070), .06, 0, .22); stoff('haube_dunkel', (.055, .057, .060), .45, 0, .04); stoff('led_grund', (.0050, .0050, .0052), .7)
stoff('gummi', (.015, .015, .016), .72); stoff('plaste', (.024, .024, .026), .50, 0, .03); stoff('tuerrahmen', (.018, .0185, .020), .34, 0, .07); stoff('schwelle', rgb(140, 142, 144), .42, .8, .12); stoff('kantengelb', rgb(238, 196, 20), .5); stoff('tuerkasten', rgb(122, 126, 131), .55, 0, .03); stoff('tuergelb', rgb(232, 206, 30), .45, 0, .04); stoff('stange_gelb', rgb(245, 200, 10), .28, 0, .08); stoff('chrom', (.72, .73, .75), .10, 1, .62); stoff('grauchrom', (.40, .41, .43), .25, .9, .25); stoff('stahl', (.40, .41, .43), .34, .9, .18)
stoff('reflektor', (.66, .67, .69), .12, 1, .55); stoff('reflektor_grau', (.30, .305, .315), .30, .6, .20); stoff('lampe_dunkel', (.014, .014, .016), .25, 0, .12); stoff('ruecklicht', (.34, .006, .010), .10, 0, .20); stoff('rueckstrahler', (.46, .010, .012), .15, 0, .16); stoff('tasterrot', rgb(206, 26, 22), .35, 0, .06)
stoff('spiegelhaus', (.050, .052, .056), .42, 0, .05); stoff('spiegelschwarz', (.014, .014, .015), .38, 0, .07); stoff('reifen', (.019, .019, .020), .84); stoff('reifenlinie', (.032, .032, .033), .7); stoff('radblende', rgb(214, 216, 216), .30, .2, .14); stoff('felge', (.50, .51, .52), .28, .85, .25); stoff('felgedunkel', (.040, .040, .042), .6); stoff('unterbau', (.026, .027, .028), .78); stoff('radkasten', (.014, .014, .015), .88)
stoff('schrift', (.018, .018, .020), .32, 0, .05); stoff('schriftrot', rgb(196, 26, 44), .35, 0, .05); stoff('schriftweiss', rgb(244, 244, 242), .32, 0, .05); stoff('schriftgrau', rgb(168, 172, 176), .35, 0, .05); stoff('schildblau', rgb(18, 62, 158), .32, 0, .05); stoff('schildrot', rgb(206, 24, 30), .32, 0, .05); stoff('vgngruen', rgb(0, 140, 92), .32, 0, .05)
# Lampen im ausgeschalteten Zustand
stoff('linse', (.52, .54, .57), .05, 0, .45); stoff('led_aus', (.60, .61, .60), .25, 0, .12); stoff('blink_aus', (.50, .47, .40), .25, 0, .12); stoff('rueck_rot', (.40, .007, .011), .12, 0, .18); stoff('rueck_dunkel', (.22, .004, .007), .14, 0, .18); stoff('rueck_orange', (.56, .11, .012), .15, 0, .16); stoff('rueck_weiss', (.66, .67, .68), .12, 0, .18); stoff('orange', (.80, .23, .015), .18, 0, .14); stoff('taster_gruen', (.10, .42, .15), .3, 0, .06)
# Lampen an
stoff('licht_w', (1, .97, .90), 1, leucht=1); stoff('licht_o', (1, .46, .04), 1, leucht=1); stoff('licht_r', (.80, .030, .025), 1, leucht=1); stoff('licht_r2', (1, .09, .06), 1, leucht=1); stoff('licht_g', (.12, .95, .25), 1, leucht=1); stoff('licht_b', (.10, .35, 1), 1, leucht=1)
# Scheiben
stoff('glas', (.030, .036, .036), .03, 0, 1, 'c2_glas', durch=2, alpha=.50); stoff('glas_front', (.10, .13, .12), .03, 0, 1, 'c2_glasklar', durch=2, alpha=.16); stoff('glas_tuer', (.045, .055, .055), .03, 0, 1, 'c2_glastuer', durch=2, alpha=.34); stoff('glas_heck', (.022, .026, .027), .03, 0, 1, 'c2_glasheck', durch=2, alpha=.58); stoff('glas_ziel', (.010, .012, .013), .03, 0, 1, 'c2_glasziel', durch=2, alpha=.34); stoff('glas_anzeige', (.006, .007, .008), .03, 0, 1, 'c2_glasziel', durch=2, alpha=.34); stoff('glas_lampe', (.75, .77, .80), .03, 0, 1, 'c2_lampenglas', durch=2, alpha=.13); stoff('acryl', (.70, .75, .75), .03, 0, .8, 'c2_acryl', durch=2, alpha=.12)
stoff('spiegelglas', (.55, .60, .64), .02, 1, .9, 'c2_spiegel'); stoff('spiegelglas_weit', (.55, .60, .64), .02, 1, .9, 'c2_spiegel'); stoff('innenspiegel', (.55, .60, .64), .02, 1, .9, 'c2_spiegel')

stoff('ziel_v', (1, .4, .02), 1, bild='c2_zielv', leucht=1); stoff('ziel_s', (1, .4, .02), 1, bild='c2_ziels', leucht=1); stoff('ziel_n', (1, .4, .02), 1, bild='c2_zieln', leucht=1); stoff('kennzeichen', (.9, .9, .9), .45, 0, .03, 'c2_kennz')

# ---------------------------------------------------------------- innen
stoff('wand_unten', rgb(104, 111, 118), .55, 0, .03); stoff('wand_oben', rgb(178, 182, 184), .55, 0, .03); stoff('decke', rgb(222, 224, 223), .6, 0, .02); stoff('leistengrau', rgb(122, 126, 130), .45, 0, .05); stoff('alu', rgb(176, 178, 180), .35, .8, .15); stoff('sitzschale', rgb(112, 117, 122), .50, 0, .04); stoff('griffschwarz', (.020, .020, .021), .45, 0, .04); stoff('taster', rgb(84, 88, 92), .45, 0, .05); stoff('tasterring', rgb(236, 232, 224), .4, 0, .05)
stoff('fahrerschwarz', (.014, .014, .015), .40, 0, .06); stoff('schildgruen', rgb(0, 128, 72), .4, 0, .03); stoff('schildgelb', rgb(246, 196, 12), .4, 0, .05); stoff('haltewunsch_aus', rgb(176, 22, 22), .35, 0, .08); stoff('leuchte_aus', rgb(236, 238, 236), .4, 0, .03); stoff('warn_aus', rgb(150, 40, 20), .35, 0, .08)
# Fahrerplatz
stoff('lenkrad', (.030, .031, .033), .50, 0, .05); stoff('tastfeld', (.0135, .014, .015), .30, 0, .09); stoff('haubenleder', (.040, .042, .045), .58, 0, .035); stoff('pult', rgb(112, 117, 121), .52, 0, .035); stoff('pult_dunkel', (.040, .042, .045), .55, 0, .035); stoff('pult_hell', rgb(168, 173, 176), .50, 0, .04); stoff('schalterrahmen', (.010, .0102, .011), .35, 0, .07); stoff('duese', (.012, .0122, .013), .22, 0, .12); stoff('stahlblech', (.62, .63, .64), .25, .9, .40); stoff('zeiger', rgb(255, 120, 16), .5)
stoff('tastenbild', (.014, .0145, .0155), .30, 0, .08, 'c2_tasten'); stoff('taster_rot', rgb(196, 18, 20), .22, 0, .12); stoff('taster_rot_bild', rgb(196, 18, 20), .22, 0, .12, 'c2_tasten'); stoff('kombi', (.006, .0063, .007), .10, 0, .12, 'c2_kombi'); stoff('kombileuchte', (1, .5, .1), 1, bild='c2_leuchten', durch=2, leucht=1); stoff('bild_tft', (.02, .05, .12), 1, bild='c2_tft', leucht=1); stoff('chromring', (.62, .63, .64), .22, .9, .4)
stoff('sitzschwarz', (.0170, .0174, .0185), .92); stoff('fsitz', rgb(30, 31, 33), .92, 0, 0, 'c2_fsitz'); stoff('naht', (.046, .047, .050), .8); stoff('kabine', rgb(140, 145, 149), .52, 0, .035); stoff('kabine_dunkel', rgb(74, 78, 82), .55, 0, .035); stoff('glas_dunkel', (.012, .013, .014), .04, 0, 1, 'c2_glasheck', durch=2, alpha=.72); stoff('rollo', (.016, .0162, .0165), .85); stoff('muenze', (.60, .47, .22), .30, .9, .30); stoff('bild_rechner', (.05, .09, .14), 1, bild='c2_rechner', leucht=1); stoff('bild_drucker', (.05, .09, .14), .4, 0, .05, 'c2_drucker', leucht=1); stoff('bild_preis', (.05, .09, .14), 1, bild='c2_preis', leucht=1); stoff('bild_monitor', (.02, .03, .04), .2, 0, .10)
stoff('decke_loch', rgb(206, 208, 207), .6, 0, .02, 'c2_loch'); stoff('boden', rgb(84, 86, 90), .7, 0, .02, 'c2_boden'); stoff('podest', rgb(84, 86, 90), .7, 0, .02, 'c2_boden'); stoff('sitzstoff', rgb(40, 52, 92), .9, 0, 0, 'c2_sitz'); stoff('riffel', rgb(40, 41, 43), .7, 0, .02, 'c2_riffel'); stoff('punktglas', (.75, .78, .78), .05, 0, .8, 'c2_punktglas', durch=2, alpha=.16)
stoff('bild_schirm', (.02, .05, .12), 1, bild='c2_schirm', leucht=1); stoff('bild_entwerter', (.1, .5, .3), 1, bild='c2_entwerter', leucht=1)

# Beleuchtete Fassungen, Texte, Spiegelkamera, unsichtbare Klickflächen, Regen, eingerechnete Schatten
stoff('tastenbild_an', (1, 1, 1), 1, bild='c2_tasten', leucht=1); stoff('led_leer', rgb(30, 21, 13), .7); stoff('led_maske', (.01, .01, .01), .6, bild='c2_ledmaske', durch=2); stoff('bild_stop', (.8, .05, .05), 1, bild='c2_stop', leucht=1); stoff('kamera', (.05, .05, .06), .5, bild='c2_kamera', leucht=1)
stoff('text', (1, 1, 1), 1, bild='c2_text', durch=2, leucht=1); stoff('klick', (1, 1, 1), 1, bild='c2_klick', durch=2, alpha=0); stoff('regen', (.6, .62, .65), .1, bild='c2_regen', durch=2); stoff('regen_w', (.6, .62, .65), .1, bild='c2_regen_w', durch=2); stoff('regen_r', (.6, .62, .65), .1, bild='c2_regen_r', durch=2); stoff('schatten', (0, 0, 0), 1, bild='c2_schatten', durch=2)

LICHTSTOFF = dict(Abblend='linse', Fern='linse', Nebel='linse', Tag='led_aus', Blinker='blink_aus', Blinker_hinten='rueck_orange', Blinker_seite='orange', Rueckfahr='rueck_weiss', Nebelschluss='rueck_rot', Bremse='rueck_rot', Schluss='rueck_dunkel', Seite='orange', Umriss_vorn='led_aus', Tuertaster='taster_gruen', Kennzeichen='led_aus', Bremse_oben='led_aus', Innen='leuchte_aus', Fahrer='leuchte_aus', Haltewunsch='haltewunsch_aus', Tuerwarnung='warn_aus')


def ist_uni(n): return S[n]['bild'] is None
def grund(name):
    """Schaltbare Lampen (Licht_…) auf ihren Stoff im ausgeschalteten Zustand zurückführen."""
    if not name.startswith('Licht_'): return name
    k = name[6:]; k = k[:-2] if k.endswith(('_R', '_L')) else k; return LICHTSTOFF[k]


# ---------------------------------------------------------------- Farbtafel (gleiche Rechnung wie beim Vito)
SEITE = 512; ZEILE = 8; F0, F1 = .05, 1.15
MATT, HOCH = .60, .50
def _reihe(): return [n for n in S if ist_uni(n)]
def srgb(c): c = np.clip(np.asarray(c, float), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def farb_uv(name, f=1., h=0.):
    """Bildkoordinate eines einfarbigen Stoffs mit Helligkeitsfaktor f und Glanzlicht h (Bildwert, der dazukommt); Zahl oder Feld."""
    i = _reihe().index(name); f, h = np.asarray(f, float), np.asarray(h, float); c = max(float(srgb(S[name]['farbe']).mean()), .02); f = np.clip(f, F0, F1) + h / c; t = np.where(f <= F1, MATT * (f - F0) / (F1 - F0), MATT + (1 - MATT) * np.clip((f - F1) * c / HOCH, 0, 1))
    u = (i % 2 * 256 + 4 + 248 * np.clip(t, 0, 1)) / SEITE; v = (i // 2 * ZEILE + ZEILE / 2) / SEITE; return (float(u), v) if u.ndim == 0 else np.c_[u, np.full(len(u), v)]


def farbtafel():
    """512er-Tafel, je einfarbigem Stoff ein Verlauf von dunkel über die Stofffarbe zum Glanzlicht; Alpha = Spiegelung, in dunklen Ecken schwächer."""
    a = np.zeros((SEITE, SEITE, 4)); t = np.clip((np.arange(256) + .5 - 4) / 248, 0, 1); f = F0 + (F1 - F0) * np.clip(t / MATT, 0, 1); h = HOCH * np.clip((t - MATT) / (1 - MATT), 0, 1); assert len(_reihe()) <= 2 * SEITE // ZEILE, len(_reihe())
    for i, n in enumerate(_reihe()): x, y = i % 2 * 256, i // 2 * ZEILE; a[y:y + ZEILE, x:x + 256, :3] = np.clip(srgb(S[n]['farbe']) * f[:, None] + h[:, None] * (.975, .99, 1.02), 0, 1); a[y:y + ZEILE, x:x + 256, 3] = S[n]['glanz'] * np.clip((f - .10) / .60, .08, 1)
    return Image.fromarray(np.round(a * 255).astype(np.uint8), 'RGBA')
