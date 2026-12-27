"""Lackierung „OVR modern“: weißer Wagen, zum Heck ansteigende Höhenzüge des Thüringer Waldes in Grün und Blau, Tannen auf dem vorderen Kamm. Eigener Entwurf."""
import numpy as np
from PIL import Image, ImageDraw
from texturen import G, K, KD, YL, YR, ZO, V_L, V_R, V_H, U_M, U_D, INTER, WEISS, ovr_logo, text_bild, feld_haube, _setze, _tafel
from netz import kurve

GRUND, SCHWARZ = (240, 243, 244), (62, 64, 67)
HELL, GRUEN, BLAU, TIEF, NACHT = ((178, 214, 84), (134, 192, 62)), ((38, 152, 82), (14, 118, 60)), ((52, 122, 198), (30, 88, 166)), ((20, 62, 134), (13, 44, 104)), ((12, 40, 94), (8, 28, 70))      # je Höhenzug: am Kamm, unten
# Kämme (y, z) von vorn nach hinten; jeder folgende Zug liegt darunter
_TIEF = [(2.7, -2.4), (2.0, -1.2), (1.62, -.42), (1.30, .09), (1.0, .24), (.6, .43), (.2, .60), (-.2, .765), (-.6, .92), (-1.0, 1.10), (-1.5, 1.41), (-2.0, 1.76), (-2.6, 2.25)]
ZUEGE = [('hell', .345, HELL, .012, 3), ('gruen', .265, GRUEN, .022, 8), ('blau', .130, BLAU, .026, 5), ('tief', .0, TIEF, .020, 21)]
_NACHT = [(.30, .0), (-.3, .14), (-.8, .235), (-1.25, .42), (-1.75, .70), (-2.2, .815), (-2.8, .90)]


def welle(t, hoch, start):
    """Sanfte Berglinie: Summe weniger Schwingungen mit abnehmender Höhe."""
    r = np.random.default_rng(start); return hoch * sum(a * np.sin(2 * np.pi * t / l + p) for a, l, p in zip((1., .62, .34, .13), (1.25, .56, .27, .115), r.uniform(0, 6.28, 4)))


def tanne(x, z, h, r):
    """Umriss einer Fichte (Fuß bei x, z, Höhe h) mit gestuften Zweigen."""
    n = 5; b = h * r.uniform(.19, .25); li, re = [], []
    for i in range(n):
        q = (i + 1) / n; zi = z + h * (1 - q); li += [(x - b * q ** .9, zi - .012 * h), (x - b * q ** .9 * .50, zi + .030 * h)]; re += [(x + b * q ** .9, zi - .012 * h), (x + b * q ** .9 * .50, zi + .030 * h)]
    return [(x, z + h)] + re[:-1] + [(x + b * .16, z), (x + b * .16, z - .05), (x - b * .16, z - .05), (x - b * .16, z)] + li[:-1][::-1]


def zug(breite, hoehe, punkte, s0, zo, k, wald=(), ss=3):
    """Deckung 0…1 eines Höhenzugs: alles unter der Linie punkte (s, z) samt Bäumen. s läuft im Bild nach rechts ab s0."""
    m = Image.new('L', (breite * ss, hoehe * ss), 0); d = ImageDraw.Draw(m); q = lambda p: [((a - s0) * k * ss, (zo - b) * k * ss) for a, b in p]; d.polygon(q(list(punkte) + [(punkte[-1][0], -9), (punkte[0][0], -9)]), fill=255)
    for t in wald: d.polygon(q(t), fill=255)
    return np.asarray(m.resize((breite, hoehe), Image.BOX), np.float32) / 255


def waelder(punkte, start, dicht, h0, h1, von=-9., bis=9.):
    """Bäume in lockeren Gruppen auf der Linie punkte (s, z)."""
    r = np.random.default_rng(start); p = np.array(punkte); L = []; s = max(p[0, 0], von)
    while s < min(p[-1, 0], bis):
        for _ in range(r.integers(2, 8)):
            if s >= min(p[-1, 0], bis): break
            L.append(tanne(s, np.interp(s, p[:, 0], p[:, 1]) - .010, r.uniform(h0, h1) * (1.25 if r.random() < .12 else 1), r)); s += r.uniform(.45, 1.1) * dicht
        s += r.uniform(.8, 5.5) * dicht
    return L


def male(a, m, farben, tiefe):
    """Zug mit Verlauf vom Kamm nach unten auf das Bild a (H, B, 3) legen."""
    f = np.asarray(farben[0], np.float32) * (1 - tiefe[..., None]) + np.asarray(farben[1], np.float32) * tiefe[..., None]; a += (f - a) * m[..., None]


def seite():
    """Linke Wagenseite, 4096 × 1240: vorn links im Bild (s = −y)."""
    B, H = G, V_R - V_L; a = np.empty((H, B, 3), np.float32); a[:] = GRUND; s = -YL + (np.arange(B) + .5) / K; z = ZO - (np.arange(H) + .5) / K; t = np.linspace(-YL - .1, 2.9, 700); g = np.array(kurve([(-y, q) for y, q in _TIEF], 12)); basis = np.interp(t, g[:, 0], g[:, 1])
    for name, hoch, farben, w, st in ZUEGE:
        r = basis + hoch + welle(t, w, st); p = np.c_[t, r]; wald = waelder(p, 4, .040, .050, .095, -1.55) if name == 'tief' else (); male(a, zug(B, H, p, -YL, ZO, K, wald), farben, np.clip((np.interp(s, t, r)[None] - z[:, None]) / .42, 0, 1))
    g = np.array(kurve([(-y, q) for y, q in _NACHT], 12)); r = np.interp(t, g[:, 0], g[:, 1]) + welle(t, .016, 33); p = np.c_[t, r]; male(a, zug(B, H, p, -YL, ZO, K, waelder(p, 9, .046, .045, .085, -.6)), NACHT, np.clip((np.interp(s, t, r)[None] - z[:, None]) / .5, 0, 1)); return a


def heck():
    """Heck, 1446 × 1240: tiefes Blau, darin der dunkle Kamm mit Tannen."""
    B, H = int(1.92 * K), V_R - V_L; a = np.empty((H, B, 3), np.float32); x = -.96 + (np.arange(B) + .5) / K; z = ZO - (np.arange(H) + .5) / K; tf = np.clip((1.95 - z) / 1.0, 0, 1)[:, None] * np.ones(B); male(a, np.ones((H, B), np.float32), TIEF, tf.astype(np.float32)) if False else None
    a[:] = (np.asarray(TIEF[0], np.float32) * (1 - tf[..., None]) + np.asarray(TIEF[1], np.float32) * tf[..., None]); t = np.linspace(-1.0, 1.0, 300); r = .800 + .085 * np.abs(t) ** 2 + welle(t * 1.0, .020, 12) * np.clip((.95 - np.abs(t)) / .25, 0, 1); p = np.c_[t, r]; male(a, zug(B, H, p, -.96, ZO, K, waelder(p, 15, .046, .045, .090)), NACHT, np.clip((np.interp(x, t, r)[None] - z[:, None]) / .5, 0, 1)); return a


def dach():
    """Dach, 400 Bildpunkte je Meter: die Kämme laufen im flachen Bogen über das Dach. Bild: u nach hinten, v nach links."""
    B, H = int(3.75 * KD), int(1.5 * KD); a = np.empty((H, B, 3), np.float32); a[:] = GRUND; y = .95 - (np.arange(B) + .5) / KD; x = .75 - (np.arange(H) + .5) / KD; g = np.array(kurve([(-q, w) for q, w in _TIEF], 12)); t = np.linspace(-YL, 2.9, 700); ye = -(y[None] - .16 * (1 - np.clip(np.abs(x) / .72, 0, 1)[:, None] ** 2.2))
    for name, hoch, farben, w, st in ZUEGE:
        r = np.interp(t, g[:, 0], g[:, 1]) + hoch + welle(t, w, st) * .5; zz = np.interp(ye, t, r) - 1.868; st_ = np.interp(ye, t, np.gradient(r, t)); m = np.clip(.5 + zz / np.maximum(st_, .2) * KD, 0, 1).astype(np.float32); male(a, m, farben, np.clip(zz / .42, 0, 1).astype(np.float32))
    return a


def bild(nummer='612'):
    """Ganze Lackierung als 4096er-Bild; Alpha = Stärke der Spiegelung."""
    im = _tafel(GRUND, 58); lege = lambda a, x, y: im.paste(Image.merge('RGBA', (*Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8), 'RGB').split(), Image.new('L', (a.shape[1], a.shape[0]), 58))), (x, y)); s = seite(); lege(s, 0, V_L); lege(s[:, ::-1], 0, V_R); lege(heck(), 0, V_H); lege(dach(), U_D, V_H)
    satz = 'Den Thüringer Wald erfahren'; fett, mittel = INTER % 'Bold', INTER % 'SemiBold'; blau, gruen = BLAU[1], GRUEN[1]
    for links in (True, False):
        X = (lambda y: (YL - y) * K) if links else (lambda y: (y - YR) * K); Zv = lambda z, v0=V_L if links else V_R: v0 + (ZO - z) * K
        _setze(im, ovr_logo(int(.200 * K), HELL[0], WEISS, HELL[0]), X(-.560), Zv(.480)); _setze(im, text_bild(satz, mittel, .056 * K, WEISS), X(-1.73), Zv(.842))
        _setze(im, text_bild('Omnibus-Verkehr Rennsteig', fett, .053 * K, blau), X(.735), Zv(.966)); _setze(im, text_bild('Linienverkehr · Rufbus · Bürgerbus', mittel, .0345 * K, gruen), X(.735), Zv(.900)); _setze(im, text_bild(nummer, fett, .044 * K, blau), X(1.375), Zv(.962)); _setze(im, text_bild(nummer, fett, .046 * K, WEISS), X(-2.27), Zv(1.045))
    X = lambda x: (x + .96) * K; Zv = lambda z: V_H + (ZO - z) * K; _setze(im, text_bild('Omnibus-Verkehr Rennsteig', fett, .066 * K, WEISS), X(0), Zv(1.045)); _setze(im, ovr_logo(int(.075 * K), HELL[0], WEISS, HELL[0]), X(-.52), Zv(.455)); _setze(im, text_bild(nummer, fett, .048 * K, WEISS), X(.62), Zv(1.045))
    l = ovr_logo(int(.105 * K)).rotate(-90, expand=True); p = feld_haube(np.array([[.42, 2.09, 0.]]))[0]; _setze(im, l, p[0], p[1]); return im
