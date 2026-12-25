"""Firmenzeichen auf Containern, Sattelanhängern, Kessel- und Güterwagen, im Code nachgezeichnet (keine Bilddateien der Firmen).
Jede Funktion liefert ein Blatt in Metern. Die Zeichen gehören den jeweiligen Firmen; vor einer Veröffentlichung ist deren Erlaubnis nötig."""
import math
import os
import re
import numpy as np
from PIL import Image

import basis_gw          # noqa: F401  setzt die Suchpfade
from beschriftung612 import DIN_FETT, SANS, Blatt, db_zeichen, font, kapital
from beschriftung193 import GROT, GROT_FETT

HIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schrift")
MONT7, MONT8, MONT9, MONT9K, EXO, ARCH8, ARCH9K, ARCH7K, NUN9 = (os.path.join(HIER, n + ".woff") for n in ("montserrat-latin-700-normal", "montserrat-latin-800-normal", "montserrat-latin-900-normal", "montserrat-latin-900-italic", "exo-2-latin-800-italic", "archivo-latin-800-normal", "archivo-latin-900-italic", "archivo-latin-700-italic", "nunito-latin-900-normal"))
WEISS, SCHWARZ = (240, 241, 240), (22, 23, 25)


def breite(t, h, datei, sperr=0.0): c, _ = kapital(datei); return font(datei, 1000).getlength(t) / 1000 * h / c + sperr * (len(t) - 1)


def wort(t, h, farbe, datei=ARCH8, ppm=200, dehnen=1.0, sperr=0.0, unten=.10):
    """Einfacher Schriftzug mit Versalhöhe h."""
    w = breite(t, h, datei, sperr) * dehnen; B = Blatt(w + h * .20, h * (1.10 + unten + (.22 if re.search("[gjpqyQ]", t) else 0) + (.16 if re.search("[ÄÖÜ]", t) else 0)), ppm); B.text(h * .10, h * (1.05 + (.16 if re.search("[ÄÖÜ]", t) else 0)), t, h, farbe, datei, breite=w, sperr=sperr); return B


def _pfad(d, n=10):
    """SVG-Pfad in Punktlisten zerlegen (M L H V C S Z, absolut und relativ)."""
    T = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?", d); i, P, c, p, cmd, ctrl = 0, [], [], np.zeros(2), "", None; z = lambda k: np.array([float(q) for q in T[i:i + k]])
    while i < len(T):
        if T[i].isalpha(): cmd = T[i]; i += 1
        r, C = cmd.islower(), cmd.upper()
        if C == "Z": P.append(np.array(c)); p = np.array(c[0]); c = [p.copy()]; ctrl = None; continue
        if C == "M": q = z(2); i += 2; p = p + q if r else q; c = [p.copy()]; cmd = "l" if r else "L"; ctrl = None
        elif C == "L": q = z(2); i += 2; p = p + q if r else q; c.append(p.copy()); ctrl = None
        elif C == "H": q = z(1); i += 1; p = np.array([p[0] + q[0] if r else q[0], p[1]]); c.append(p.copy()); ctrl = None
        elif C == "V": q = z(1); i += 1; p = np.array([p[0], p[1] + q[0] if r else q[0]]); c.append(p.copy()); ctrl = None
        elif C in "CS":
            k = 6 if C == "C" else 4; q = z(k).reshape(-1, 2); i += k; q = q + p if r else q; a = q[0] if C == "C" else (2 * p - ctrl if ctrl is not None else p); b, e = q[-2], q[-1]; t = np.linspace(0, 1, n + 1)[1:, None]; c += list((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t ** 2 * b + t ** 3 * e); ctrl, p = b, e
        else: raise ValueError(cmd)
    return [q for q in P if len(q) > 2]


# ======================================================================= Reedereien
def maersk(h=.62, ppm=200):
    """Blaues Feld mit weißem siebenzackigem Stern, daneben der Schriftzug."""
    t = h * .56; w = breite("MAERSK", t, MONT8, t * .10); B = Blatt(h * 1.30 + w + .04, h, ppm); B.rechteck(0, 0, h, h, (66, 176, 213), r=h * .10); q = lambda r, k: (h / 2 + r * math.sin(math.pi * k / 7), h * .505 - r * math.cos(math.pi * k / 7)); B.flaeche([q(h * (.42 if k % 2 == 0 else .185), k) for k in range(14)], WEISS); B.text(h * 1.26, h * .5 + t / 2, "MAERSK", t, (0, 36, 61), MONT8, sperr=t * .10); return B


def hapag(h=.60, ppm=200): return wort("Hapag-Lloyd", h, (0, 40, 98), ARCH8, ppm)
def evergreen(h=.62, ppm=200): return wort("EVERGREEN", h, WEISS, MONT9, ppm, 1.06)
def cmacgm(h=.70, ppm=200):
    w = breite("CMA CGM", h, ARCH8); B = Blatt(w + .10, h * 1.42, ppm); B.text(.05, h * 1.04, "CMA CGM", h, WEISS, ARCH8); B.flaeche([(.06, h * 1.18), (w * .62, h * 1.18), (w * .60, h * 1.27), (.05, h * 1.27)], (224, 28, 44)); B.flaeche([(w * .635, h * 1.18), (w + .04, h * 1.18), (w + .03, h * 1.27), (w * .615, h * 1.27)], WEISS); return B


def hamburgsued(h=.52, ppm=200): return wort("HAMBURG SÜD", h, WEISS, GROT, ppm, 1.05, h * .08)
def one(h=.80, ppm=200):
    w = breite("ONE", h, NUN9) * 1.12; B = Blatt(w + .10, h * 1.52, ppm); B.text(.05, h * 1.04, "ONE", h, WEISS, NUN9, breite=w); B.text(.05 + w / 2, h * 1.36, "OCEAN NETWORK EXPRESS", h * .150, WEISS, MONT7, breite=w * .96, anker="m"); return B


def msc(h=1.10, ppm=200):
    """Monogramm m über s und c."""
    S_ = SCHWARZ; w = h * .92; B = Blatt(w + .10, h * 1.10, ppm); b, r = h * .135, w * .17; y = r + b / 2 + .02
    for x in (.06, .40, .74): B.rechteck(w * x, y, w * x + b, h * .50, S_, r=b * .30); B.rechteck(w * x, y, w * x + b, y + b * .4, S_)
    for x in (.06, .40): B.bogen(w * (x + .17) + b / 2, y, r, 180, 360, S_, b)
    B.text(w * .035, h * 1.035, "s", h * .545, S_, NUN9, breite=w * .43); B.text(w * .475, h * 1.035, "c", h * .545, S_, NUN9, breite=w * .45); return B


def cosco(h=.62, ppm=200):
    w = breite("COSCO", h, MONT9); v = breite("SHIPPING", h * .60, MONT8); B = Blatt(w + v + h * .55, h * 1.16, ppm); B.text(.05, h * 1.05, "COSCO", h, WEISS, MONT9); B.text(.05 + w + h * .30, h * 1.05, "SHIPPING", h * .60, WEISS, MONT8); return B


def triton(h=.42, ppm=200): return wort("TRITON", h, WEISS, MONT8, ppm, 1.0, h * .12)
def hoyer(h=.42, ppm=240):
    w = breite("HOYER", h, MONT9); B = Blatt(w + .08, h * 1.50, ppm); B.text(.04, h * 1.02, "HOYER", h, (0, 74, 153), MONT9); B.rechteck(.04, h * 1.16, .04 + w, h * 1.22, (240, 130, 0)); B.text(.04 + w / 2, h * 1.44, "THE GLOBAL TANK LOGISTICS", h * .115, (0, 74, 153), MONT7, breite=w * .98, anker="m"); return B
def bertschi(h=.40, ppm=240): return wort("BERTSCHI", h, (0, 122, 61), MONT9, ppm)
def stolt(h=.34, ppm=240):
    w = breite("STOLT", h, MONT8, h * .10); B = Blatt(w + .08, h * 1.62, ppm); B.text(.04, h * 1.02, "STOLT", h, (0, 60, 120), MONT8, sperr=h * .10); B.text(.04 + w / 2, h * 1.46, "TANK CONTAINERS", h * .24, (0, 60, 120), MONT7, breite=w * .98, anker="m"); return B


# ======================================================================= Speditionen
def lkw_walter(b=6.40, ppm=150):
    """Balken, Weltkugel mit LKW, WALTER und unterer Balken wie auf der Plane."""
    G, D = (243, 205, 30), (24, 84, 150); k = b / 1070.0; B = Blatt(b, 210 * k, ppm); p = lambda u, v: ((u - 214) * k, (v - 247) * k); x0, y0, r = 557, 351, 102
    B.flaeche([p(232, 264), p(557, 264), p(557, 309), p(212, 309)], G); B.flaeche([p(557, 393), p(1284, 393), p(1244, 454), p(557, 454)], G); B.kreis(*p(x0, y0), r * k, G); B.flaeche([p(452, 309), p(662, 309), p(662, 312), p(452, 312)], D); B.flaeche([p(452, 392), p(662, 392), p(662, 395), p(452, 395)], D); B.linie([p(x0, y0 - r), p(x0, y0 + r)], D, 3.4 * k)
    for q in (.46, -.46): B.linie([p(x0 + q * r * math.cos(t), y0 + r * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 24)], D, 3.4 * k)
    B.linie([p(x0 - r, y0), p(x0 + r, y0)], D, 3.0 * k); B.kreis(*p(x0, y0), (r - 1.5) * k, None, D, 3.4 * k); B.text(p(x0 - 98, 0)[0], p(0, 389)[1], "LKW", 74 * k, G, ARCH9K, breite=188 * k); lay = Blatt(b, 210 * k, ppm); lay.text(p(x0 - 98, 0)[0], p(0, 389)[1], "LKW", 74 * k, D, ARCH9K, breite=188 * k); B._auf(lay.im, 0, 0)
    B.text(p(694, 0)[0], p(0, 388)[1], "WALTER", 106 * k, G, ARCH9K, breite=488 * k); B.text(p(236, 0)[0], p(0, 299)[1], "INTERNATIONALE", 24 * k, D, ARCH7K, breite=212 * k); B.text(p(694, 0)[0], p(0, 436)[1], "TRANSPORTORGANISATION  AG", 24 * k, D, ARCH7K, breite=470 * k); return B


DHL = "M4.22 10.303l-.767 1.043h4.18c.21 0 .208.078.105.218-.105.142-.28.39-.386.534-.054.073-.154.207.171.207h1.71l.505-.69c.314-.426.028-1.312-1.095-1.312H4.22zm7.204 0l-1.475 2.002h5.39l1.473-2.002H14.61l-.843 1.146h-.985l.846-1.146h-2.203zm6.105 0l-1.474 2.002h2.334l1.472-2.002H17.53zm-12.845 1.3l-1.54 2.094h3.754c1.24 0 1.932-.844 2.145-1.136h-2.56c-.326 0-.226-.133-.172-.207.107-.143.283-.388.388-.53.104-.14.107-.22-.105-.22h-1.91zM0 12.562v.242h3.398l.176-.242H0zm9.762 0l-.836 1.136h2.203l.836-1.136H9.762zm3.185 0l-.836 1.136h2.203l.836-1.136h-2.203zm2.918 0s-.159.22-.238.326c-.276.374-.033.81.87.81h3.538l.834-1.136h-5.004zm5.408 0l-.177.242H24v-.242h-2.727zM0 13.01v.24h3.068l.178-.24H0zm20.943 0l-.175.24H24v-.24h-3.057zM0 13.457v.24h2.74l.176-.24H0zm20.615 0l-.177.24H24v-.24h-3.385z"          # Umriss aus simple-icons (CC0)


def dhl(b=5.20, ppm=150):
    k = b / 24.0; B = Blatt(b, 3.42 * k, ppm); [B.flaeche([(x * k, (y - 10.29) * k) for x, y in q], (212, 5, 17)) for q in _pfad(DHL)]; return B


def schenker(h=.72, ppm=170, f=(38, 42, 52)):
    L = db_zeichen(h, ppm); t = h * .62; w = breite("SCHENKER", t, ARCH8); B = Blatt(L.w + h * .34 + w, h, ppm); B.bild(L.im, 0, 0, L.w, h); B.text(L.w + h * .28, h * .5 + t / 2, "SCHENKER", t, f, ARCH8); return B


def dsv(h=1.05, ppm=150):
    f = (0, 38, 100); w = breite("DSV", h, MONT9K); B = Blatt(w * 1.10 + .06, h * 1.46, ppm); B.text(.03, h * 1.03, "DSV", h, f, MONT9K, breite=w * 1.06); B.text(.04, h * 1.38, "Global Transport and Logistics", h * .150, f, GROT, breite=w * 1.02); return B


def krone(h=.17, ppm=330): return wort("KRONE", h, WEISS, MONT9, ppm, 1.05)
def cargobull(h=.13, ppm=330): return wort("SCHMITZ CARGOBULL", h, WEISS, MONT8, ppm)


# ======================================================================= Wagenhalter
def gatx(h=.42, ppm=240, f=(0, 72, 143)): return wort("GATX", h, f, MONT9, ppm, 1.06)
def vtg(h=.46, ppm=240, f=(0, 62, 120)):
    """Kräftige Buchstaben mit dem schrägen Balken über dem V."""
    w = breite("VTG", h, MONT9); B = Blatt(w + .10, h * 1.34, ppm); B.text(.05, h * 1.28, "VTG", h, f, MONT9); B.flaeche([(.05, h * .06), (.05 + h * .62, h * .06), (.05 + h * .56, h * .17), (.05 + h * .06, h * .17)], f); return B
def wascosa(h=.34, ppm=240, f=(236, 98, 10)): return wort("WASCOSA", h, f, MONT8, ppm, 1.0, h * .06)
def ermewa(h=.36, ppm=240, f=(0, 84, 150)): return wort("ERMEWA", h, f, MONT8, ppm)
def onrail(h=.36, ppm=240, f=WEISS): return wort("On Rail", h, f, MONT8, ppm)
def aae(h=.34, ppm=240, f=WEISS): return wort("AAE", h, f, MONT9, ppm, 1.05, h * .08)
def transwaggon(h=.44, ppm=200, f=(0, 62, 130)): return wort("TRANSWAGGON", h, f, MONT9, ppm)
def txl(h=.34, ppm=240, f=WEISS): return wort("TX LOGISTIK", h, f, MONT8, ppm)


def railcargo(h=.42, ppm=220, auf_dunkel=True):
    """Rail Cargo Group: rotes Rautenfeld um das mittlere Wort."""
    f = WEISS if auf_dunkel else SCHWARZ; t = h * .52; a, c, g = (breite(q, t, ARCH7K) for q in ("Rail", "Cargo", "Group")); B = Blatt(a + c + g + h * 1.16, h, ppm); y = h * .5 + t * .5; B.text(0, y, "Rail", t, f, ARCH7K); x = a + h * .16; B.flaeche([(x + h * .22, 0), (x + h * .62 + c, 0), (x + h * .40 + c, h), (x, h)], (226, 0, 26)); B.text(x + h * .31, y, "Cargo", t, WEISS, ARCH7K); B.text(x + h * .72 + c, y, "Group", t, f, ARCH7K); return B
