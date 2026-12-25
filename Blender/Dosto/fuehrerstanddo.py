"""Führerstand des Steuerwagens DBpbzfa 766.0.

Durch die Scheiben der Fotos zu sehen: blaue, gerundete Pultabdeckung mit dem Grat in 2,53 m Höhe, cremeweiße Verkleidung, helles Rollo
bis 2,92 m. Höhe, Farbe und Form der Abdeckung stimmen mit dem Einheitspult des 612 (gleicher Hersteller, gleiche Bauzeit) überein;
deshalb dient dessen Aufbau als Vorlage. Belegung von Pult und Rückwand ist von außen nicht zu sehen und angenommen (README).

Das Pult wird in den Koordinaten des 612 gebaut (xh = Abstand von der Kupplungsebene) und mit DX in den Wagen geschoben."""
import math
import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box

import flaechendo as FL
import bau
import fuehrerstand612 as F6
import kopfdo as KO
import massedo as MA
import materialhc as MH
import raumdo as RD
import raumhc as R
import schilderdo as SD
from bau import MeshBuilder, add_box, add_lathe, cylinder, frame_from_axis, mat4, rrect, tube
from fuehrerstand612 import _f
from material import srgb
from raumdo import ZZ
from raumhc import X_, Y_, Z_, ebene_x, ebene_z, platte_x, quader

X_NULL = 13.950                       # Lage von xh = 0 im Wagen
DX = X_NULL - F6.MA.X_K
ZF, XR0, XR1, XS = F6.Z_FB, MA.X_K, 11.138, 11.620          # Fußboden, Rückwand (Fahrgastseite, Führerstandsseite), Stufe
TUER, ZTF = (-.345, .345), ZZ + 1.930          # Tür zum Fahrgastraum
DECKE = [(XR0, 3.500), (12.160, 3.500), (12.560, 3.330), (12.900, 3.232)]          # Decke (x, z), vorn unter der Zugzielanzeige
TIEF = .056                           # Abstand der Verkleidung von der Haut
Z_VORN = 2.236                        # Vorderkante der Pultabdeckung an der Scheibe
zd = lambda x: np.interp(x, [q[0] for q in DECKE], [q[1] for q in DECKE])


# ======================================================================= Bildschirme
def tachobild(w=512, h=600):
    """Tachometer bis 180 km/h, darunter Leuchtmelder von PZB, Sifa, Türen und Bremse."""
    im = F6.tachobild(w, h); k = 2; o = 461; m = Image.new("RGB", (w * k, (h - o) * k), (15, 17, 20)); d = ImageDraw.Draw(m); L = [[("85", (60, 120, 255), 1), ("70", (60, 120, 255), 0), ("55", (60, 120, 255), 0), ("1000 Hz", (255, 200, 30), 0), ("500 Hz", (255, 60, 50), 0), ("Befehl 40", (235, 235, 230), 0)], [("Sifa", (235, 235, 230), 0), ("Türen", (70, 220, 110), 1), ("NBÜ", (255, 200, 30), 0), ("ep", (60, 120, 255), 1), ("HS", (70, 220, 110), 1), ("Störung", (255, 60, 50), 0)]]
    for j, z in enumerate(L):
        for i, (t, f, an) in enumerate(z): b = 154; x0, y0 = 24 + i * (b + 9), 14 + j * 124; d.rounded_rectangle((x0, y0, x0 + b, y0 + 108), 10, fill=f if an else tuple(int(q * .20 + 8) for q in f), outline=(70, 74, 80), width=3); d.text((x0 + b / 2, y0 + 54), t, font=_f(31 if len(t) > 5 else 40), fill=(12, 14, 18) if an else (150, 154, 158), anchor="mm")
    im.paste(m.resize((w, h - o), Image.LANCZOS), (0, o)); return im


def zugbild(lok="193 802", w=640, h=480):
    """Diagnose des Wendezugs: Steuerwagen vorn, vier Doppelstockwagen, Lok am Ende."""
    im = Image.new("RGB", (w, h), (16, 30, 58)); d = ImageDraw.Draw(im); W, G, C = (236, 240, 244), (70, 214, 110), (120, 170, 226); d.rectangle((0, 0, w, 38), fill=(30, 58, 110)); d.text((12, 19), "Wendezug  RE 19", font=_f(20), fill=W, anchor="lm"); d.text((w - 12, 19), "Betriebsbereit", font=_f(20), fill=G, anchor="rm"); b = 98
    for i, t in enumerate(("766", "780", "780", "780", "785", lok)):
        x0 = 20 + i * 101; o = 62 if i < 5 else 74; d.polygon([(x0 + (14 if i == 0 else 0), o), (x0 + b - 4, o), (x0 + b - 4, 122), (x0, 122), (x0, o + (24 if i == 0 else 0))], outline=W, fill=(28, 50, 90) if i < 5 else (60, 66, 74)); d.text((x0 + b / 2, 140), t, font=_f(16), fill=W, anchor="mm")
        if i < 5: [d.rectangle((x0 + q, 88, x0 + q + 10, 119), fill=G) for q in (22, 64)]
        else: d.line([(x0 + 60, o), (x0 + 82, o - 12), (x0 + 66, o - 24)], fill=W, width=3)
    d.line((20, 164, w - 20, 164), fill=(70, 100, 150), width=2)
    for i, (a, t, c) in enumerate((("Fahrleitung", "15,1 kV  16,7 Hz", W), ("Hauptschalter Lok", "EIN", G), ("Zugsammelschiene", "1000 V  EIN", G), ("Türen", "zu und verriegelt", G), ("Hauptluftleitung", "5,0 bar", W), ("Hauptluftbehälterleitung", "9,6 bar", W), ("Batterie", "24 V", W))): y = 190 + i * 34; d.text((30, y), a, font=_f(20, False), fill=C, anchor="lm"); d.text((w - 34, y), t, font=_f(20), fill=c, anchor="rm")
    for i, t in enumerate(("Störung", "Klima", "Licht", "Zugziel", "Bremse")): x0 = 8 + i * 126; d.rounded_rectangle((x0, h - 42, x0 + 118, h - 8), 5, fill=(46, 76, 128), outline=C); d.text((x0 + 59, h - 25), t, font=_f(16), fill=W, anchor="mm")
    return im


def funkbild(w=320, h=160):
    im = Image.new("RGB", (w, h), (176, 200, 170)); d = ImageDraw.Draw(im)
    for i, (t, p) in enumerate((("GSM-R  bereit", 24), ("RE 19", 26), ("Tf 1  766 043", 24), ("Fdl      Wahl      Not", 21))): d.text((14, 24 + i * 38), t, font=_f(p), fill=(18, 26, 20), anchor="lm")
    return im


FAHRPLAN = ("RE 19", "Sonneberg Hbf", "", [("Nürnberg Hbf", 0), ("Fürth (Bay) Hbf", 7), ("Erlangen", 17), ("Bamberg", 41), ("Coburg", 66), ("Neustadt (b Coburg)", 82), ("Sonneberg Hbf", 90)])          # Beispielzeiten, kein amtlicher Fahrplan


# ======================================================================= Pult
class Pult(F6.Pult):
    """Einheitspult des 612, vorn an die Frontscheibe des Steuerwagens angepasst."""
    def __init__(self): y = np.linspace(-1.14, 1.14, 39); xs = KO.KV.place(y, np.full(39, Z_VORN), -TIEF)[:, 0] - X_NULL; self.scheibe = lambda q: np.interp(q, y, xs)

    def kurve(self, k, y):
        P = super().kurve(k, y)
        if k == "scheibe": P[..., 2] = Z_VORN
        return P


def pult(mb, bi, M):
    """Bau des Pults in den Koordinaten des 612; das kleinere Fenster vorn verlangt nur eine andere Vorderkante."""
    alt = F6.Pult; F6.Pult = Pult
    try: q = MeshBuilder(); F6.pult(q, bi, M, None)
    finally: F6.Pult = alt
    V = np.array(q.verts); w = q.mats.index(M["weiss"]); k = [i for i, f in enumerate(q.faces) if not (q.fmat[i] == w and V[f][:, 2].min() > 2.50 and np.ptp(V[f][:, 1]) < .05 and V[f][:, 0].mean() > F6.MA.X_K - 1.25)]          # ohne die weißen Schlitze auf dem Grat
    for n in ("faces", "fmat", "lnorm", "uvs"): setattr(q, n, [getattr(q, n)[i] for i in k])
    mb.extend(q, mat4(np.eye(3), (DX, 0, 0)))


# ======================================================================= Raum
def schale(mb, M, H):
    """Verkleidung: Rückseite der Kopfhaut ohne Fenster, vom Boden bis zur Decke; Laibungen der Scheiben."""
    V, T, z = np.asarray(H.V), np.asarray(H.T), np.array(H.z); weg = ("g_front", "g_anzeige", "g_seite", "d_glas", "d_rand", "fuge_e"); m = V[T].mean(1); g = ~np.isin(z, weg) & (m[:, 0] > XR0 - .02) & (m[:, 2] > ZF - .08) & (m[:, 2] < zd(m[:, 0]) + .07); g |= (z == "weg") & (m[:, 2] > 1.5); t = T[g]; u, inv = np.unique(t, return_inverse=True); N = FL.kopf_normale(V[u]); P = V[u] - N * TIEF; F = inv.reshape(-1, 3); mb.add(P, F.tolist(), M["tf_wand"], normals=-N, flip_to=-N)
    KO.laibung(mb, KO.KV, KO.G_FRONT, .020, M["tf_wand"], step=.10, off0=-.038)
    for s in (1, -1): [KO.laibung(mb, FL.KopfSeite(s), q, .016, M["tf_wand"], step=.10, off0=-.042) for q in (KO.FEN_V, KO.FEN_H)]


def raum(mb, li, M, H):
    wd, dk, g, al = M["tf_wand"], M["innen_dunkel"], M["innen_grau"], M["alu"]; schale(mb, M, H); hb = lambda x, z: float(FL.kopf_y(np.array(x), np.array(z))) - TIEF + .012
    # Decke, Leuchte, Lautsprecher
    xx = np.array([XR0, 11.60, 12.160, 12.360, 12.560, 12.740, 12.900]); Q = np.array([[x, s * hb(x, float(zd(x))), float(zd(x))] for x in xx for s in (-1, 1)]); mb.add(Q, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(xx) - 1)], M["innen_decke"], flip_to=np.tile([0, 0, -1.0], (len(Q), 1)))
    quader(mb, g, (11.62, 11.79), (-.33, .33), (3.480, 3.500)); ebene_z(li, M["licht_fst"], box(11.64, -.30, 11.77, .30), 3.478, -1); add_lathe(mb, g, [(0.0, .005), (.065, .004), (.072, 0.0)], 18, mat4(np.column_stack([X_, -Y_, -Z_]), (11.40, .55, 3.500)), smooth=False); quader(mb, dk, (12.05, 12.15), (.32, .54), (3.44, 3.50), r=.010)
    # Boden mit Stufe
    b = lambda x, z: min(float(FL.kopf_y(np.array(x), np.array(z))), MA.BREIT) - .030; ebene_z(mb, M["boden"], box(XR0 - .02, -1.34, XS, 1.34), ZZ, 1, .8); ebene_z(mb, M["boden_noppen"], Polygon([(XS, -1.34), (12.30, -b(12.30, 1.45)), (12.80, -b(12.80, 1.45)), (12.80, b(12.80, 1.45)), (12.30, b(12.30, 1.45)), (XS, 1.34)]), ZF, 1, .5); ebene_x(mb, g, box(-1.34, ZZ, 1.34, ZF), XS, -1); quader(mb, M["innen_kante"], (XS - .002, XS + .030), (-1.30, 1.30), (ZF - .020, ZF + .002))
    # Rückwand mit Türrahmen
    hw = lambda z: float(FL.kopf_y(np.array(XR0 + .05), np.array(z))) - TIEF + .010; zs = np.array([ZZ, 1.8, 2.4, 3.0, 3.25, 3.5]); r = [(hw(z), float(z)) for z in zs]; voll = Polygon(r + [(-a, c) for a, c in r[::-1]]); loch = box(TUER[0], ZZ - .1, TUER[1], ZTF); ebene_x(mb, wd, voll.difference(loch), XR1, 1); rah = loch.buffer(.032, join_style=2).difference(loch).intersection(box(-2, ZZ, 2, 5)); platte_x(mb, al, rah, XR1, .010); [quader(mb, al, (XR0, XR1), tuple(sorted((s * .345, s * .352))), (ZZ, ZTF)) for s in (1, -1)]; quader(mb, al, (XR0, XR1), (-.352, .352), (ZTF, ZTF + .008))
    # Schränke: niedrig unter den Fenstern, schmal und hoch neben der Tür
    for s in (1, -1):
        y0, y1 = .440, 1.300; quader(mb, wd, (XR1, XR1 + .230), (s * y0, s * y1), (ZZ, 2.270), r=.008); quader(mb, dk, (XR1, XR1 + .232), (s * (y0 - .002), s * (y1 + .002)), (2.270, 2.284), r=.004)
        for a in (.870,): quader(mb, M["fuge"], (XR1 + .2300, XR1 + .2308), (s * (a - .002), s * (a + .002)), (ZF + .06, 2.24))
        for a in (.52, .95): cylinder(mb, M["edelstahl"], (XR1 + .230, s * a, 1.95), (XR1 + .237, s * a, 1.95), .012, 12)
        quader(mb, wd, (11.72, 12.16), (s * 1.060, s * 1.330), (ZF, 2.060), r=.012); quader(mb, dk, (11.73, 12.15), (s * 1.070, s * 1.325), (2.060, 2.070), r=.003)
    quader(mb, M["griff_rot"], (XR1 + .010, XR1 + .150), (.80, .94), (2.300, 2.720), r=.050); quader(mb, dk, (XR1, XR1 + .012), (.77, .97), (2.40, 2.60)); quader(mb, M["monitor"], (XR1, XR1 + .06), (-1.05, -.60), (2.70, 3.02), r=.010); [add_lathe(mb, M["taster_gruen" if i == 0 else "gelb" if i == 1 else "weiss"], [(0.0, .010), (.010, .009), (.012, 0.0)], 12, mat4(frame_from_axis(X_), (XR1 + .060, -.98 + i * .075, 2.80))) for i in range(5)]
    [cylinder(mb, M["edelstahl"], (XR1, y, 3.05), (XR1 + .045, y, 3.05), .010, 10) for y in (.55, .68)]
    # Rollo an der Frontscheibe
    p = [KO.KV.place(np.array([0.0]), np.array([z]), -.100)[0] for z in (3.170, 2.915)]; cylinder(mb, al, (p[0][0] - .012, -.70, p[0][2]), (p[0][0] - .012, .70, p[0][2]), .024, 14); W = np.array([[p[0][0], -.655, p[0][2]], [p[0][0], .655, p[0][2]], [p[1][0], .655, p[1][2]], [p[1][0], -.655, p[1][2]]]); [mb.add(W + [n * .0012, 0, 0], [(0, 1, 2, 3)], M["rollo"], flip_to=np.tile([float(n), 0, 0], (4, 1))) for n in (1, -1)]; cylinder(mb, al, (p[1][0], -.68, p[1][2]), (p[1][0], .68, p[1][2]), .009, 12)


def wand_aussen(mb, M):
    """Rückwand von der Fahrgastseite aus, gehört zum Zwischendeck."""
    zs = np.array([ZZ, 3.10, 3.30, 3.50]); r = [(float(RD.yi(z)) + .02, float(z)) for z in zs]; voll = Polygon(r + [(-a, b) for a, b in r[::-1]]); loch = box(TUER[0], ZZ - .1, TUER[1], ZTF); ebene_x(mb, M["innen_wand"], voll.difference(loch), XR0, -1); platte_x(mb, M["alu"], loch.buffer(.035, join_style=2).difference(loch).intersection(box(-2, ZZ, 2, 5)), XR0, -.012)


def tuer(M, sch):
    """Drehtür zum Führerstand mit Schild; Rückgabe Netz, Drehpunkt."""
    T = MeshBuilder(); quader(T, M["innen_wand"], (XR0 + .004, XR1 - .004), (TUER[0] + .003, TUER[1] - .003), (ZZ + .012, ZTF - .004)); c = np.array([XR1 - .010, TUER[1], ZZ])
    for x, n in ((XR0 + .004, -1), (XR1 - .004, 1)): tube(T, M["edelstahl"], bau.fillet_path([(x, -.285, ZZ + 1.02), (x + n * .045, -.285, ZZ + 1.02), (x + n * .045, -.175, ZZ + 1.02)], .015, 3), .009, 8); platte_x(T, M["alu"], rrect(-.312, ZZ + .90, -.258, ZZ + 1.10, .010, 2), x, n * .004)
    for x, n in ((XR0 + .004, -1), (XR1 - .004, 1)): platte_x(T, M["schwarz_glanz"], rrect(-.090, ZZ + 1.46, .090, ZZ + 1.62, .012, 2), x, n * .002)
    sch.innen(T, "nicht_oeffnen", (XR0 + .0035, 0, ZZ + 1.30), -Y_, Z_, -X_, .8); T.localize(c); return T, c


def stoffe(M):
    """Eigene Stoffe des Führerstands; Kopien der auch im Fahrgastraum benutzten, damit sich beide Räume getrennt beleuchten lassen."""
    P = lambda n, *a, **k: MH.neu("Dosto " + n + " Fst", *a, **k); E = dict(M)
    for k in ("alu", "boden_dunkel", "boden", "innen_decke", "edelstahl", "innen_dunkel", "innen_grau", "monitor", "riffelblech", "weiss", "gelb", "gruen", "griff_rot", "fuge", "innen_kante", "schwarz_glanz"):
        n = M[k].name + " St"; m = bau.bpy.data.materials.get(n)
        if m is None: m = M[k].copy(); m.name = n
        E[k] = m
    E["tf_wand"] = P("Wand creme", srgb(222, 217, 200), rough=.55); E["pult_blau"] = P("Pultabdeckung blau", srgb(80, 90, 140), rough=.5, coat=.12, coat_rough=.35); E["pult_tafel"] = P("Pult Tafel", srgb(58, 63, 72), rough=.5); E["pult_platte"] = P("Pult Platte", srgb(150, 157, 165), rough=.45); E["stoff_tf"] = P("Fahrersitz", srgb(38, 46, 72), rough=.95); E["rollo"] = P("Rollo", srgb(214, 212, 196), rough=.8); E["taster_gruen"] = P("Taster gruen", srgb(0, 132, 82), rough=.35, coat=.4); E["silber"] = P("Silber", srgb(186, 188, 189), rough=.42, metal=.25); E["sitz_grau"] = P("Tasten grau", srgb(146, 148, 146), rough=.45, metal=.1)
    E["boden_noppen"] = E["boden_dunkel"]; return E


def baue(M, H):
    """Führerstand als Netze: (Raum mit Pult und Sitz, Leuchte)."""
    E = stoffe(M); L = MH.LICHTER; B = lambda n, im: bau.image_material(n + "_Steuerwagen", bau.image_from_pil(n + "_Steuerwagen", im), rough=.18, emit_strength=L[n][1]); bi = dict(tacho=B("Licht_Anzeige_Tacho", tachobild()), ebula=B("Licht_Anzeige_EBuLa", F6.ebulabild(FAHRPLAN)), technik=B("Licht_Anzeige_Technik", zugbild()), funk=B("Licht_Anzeige_Zugfunk", funkbild()))
    mb, li, s = MeshBuilder(), MeshBuilder(), MeshBuilder(); pult(mb, bi, E); F6.sitz(s, E); mb.extend(s, mat4(np.eye(3), (DX, 0, 0))); raum(mb, li, E, H); return mb, li
