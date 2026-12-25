"""Zusammenstellung der drei Güterzüge: Halter, Farben, Wagennummern und Ladungen.

Wagentypen: sgns = Containertragwagen, kessel = Kesselwagen, habb = Schiebewandwagen, t3000 = Taschenwagen, falns = Schüttgutwagen,
snps = Rungenwagen. nr = elf Ziffern der Wagennummer, die Prüfziffer wird berechnet; dreh = Wagen um 180 Grad gedreht.
Nur die Nummern der DB-Wagen 4558 531, 6646 401, 2740 003 und 4725 041 stehen so auf Fotos, alle übrigen sind frei gewählt."""
import anschriften_gw as AN
import firmen as FI
from beschriftung612 import db_zeichen

ROT = (214, 12, 12)
W, S = AN.WEISS, AN.SCHWARZ
FAHRWERK = (50, 52, 55)

# Halter: Halterzeichen, Anschrift am Wagen, Kürzel der Werkstatt im Revisionsraster
HALTER = {
    "db": ("D-DB", ("Halter: DB Cargo AG", "D-55116 Mainz"), "DBCM 14.11.24"),
    "vtg": ("D-VTG", ("Halter: VTG Rail Europe GmbH", "Hamburg"), "VTG 12.03.24"),
    "gatx": ("D-GATXD", ("Halter: GATX Rail Germany GmbH", "Hamburg"), "GRD 07.05.24"),
    "aae": ("CH-AAEC", ("Halter: AAE Cargo AG", "Baar"), "AAE 21.02.24"),
    "wascosa": ("CH-WASCO", ("Halter: WASCOSA AG", "Luzern"), "WAS 18.06.24"),
    "ermewa": ("F-ERMEW", ("Halter: ERMEWA SA",), "EVS 03.09.24"),
    "twa": ("S-TWA", ("Halter: TRANSWAGGON AB", "Helsingborg"), "TWA 25.04.24"),
    "rcw": ("A-RCW", ("Halter: Rail Cargo Austria AG", "Wien"), "TS 09.10.24"),
    "orme": ("D-ORME", ("Halter: On Rail GmbH", "Mettmann"), "ORM 16.01.24"),
}

# Lack des Wagens und Schriftfarbe je Halter und Typ; das Rot der DB ist vom Foto genommen, alle anderen Töne sind angenommen
LACK = {
    "db": ("DB verkehrsrot", ROT, W),
    ("vtg", "sgns"): ("VTG blau", (0, 72, 138), W), ("vtg", "t3000"): ("VTG blau", (0, 72, 138), W),
    ("aae", "sgns"): ("AAE blau", (0, 48, 104), W), ("aae", "t3000"): ("AAE blau", (0, 48, 104), W),
    ("wascosa", "sgns"): ("Wascosa orange", (236, 92, 8), W), ("wascosa", "t3000"): ("Wascosa orange", (236, 92, 8), W),
    ("twa", "snps"): ("Transwaggon braun", (108, 58, 40), W), ("twa", "habb"): ("Transwaggon grau", (74, 78, 83), S),
    ("rcw", "snps"): ("RCW oxidrot", (128, 44, 32), W), ("rcw", "falns"): ("RCW oxidrot", (128, 44, 32), W), ("rcw", "habb"): ("RCW rot", (196, 18, 22), S),
    ("orme", "falns"): ("On Rail grün", (52, 82, 56), W), ("ermewa", "falns"): ("Ermewa grau", (104, 112, 118), W),
    ("vtg", "kessel"): ("Tank VTG", (206, 208, 207), S), ("gatx", "kessel"): ("Tank GATX", (190, 194, 196), S), ("ermewa", "kessel"): ("Tank Ermewa", (214, 216, 214), S), ("wascosa", "kessel"): ("Tank Wascosa", (198, 200, 198), S),
}


def zeichen(h, dunkel):
    """Firmenzeichen des Halters passend zum Untergrund."""
    if h == "db": return db_zeichen(.77, 330) if dunkel else AN.db_silber(.60, 400)
    if h == "rcw": return FI.railcargo(auf_dunkel=dunkel)
    if h in ("aae", "orme"): return {"aae": FI.aae, "orme": FI.onrail}[h](f=W if dunkel else (0, 48, 104))
    f = {"vtg": (0, 62, 120), "gatx": (0, 72, 143), "wascosa": (236, 92, 8), "ermewa": (0, 84, 150), "twa": (0, 62, 130)}[h]; return {"vtg": FI.vtg, "gatx": FI.gatx, "wascosa": FI.wascosa, "ermewa": FI.ermewa, "twa": FI.transwaggon}[h](f=W if dunkel else f)


C4, C2, TC = "40", "20", "tank"
ZUEGE = {
    "db": dict(knoten="Gueterzug_DB_Cargo", titel="Güterzug mit 193 300 der DB Cargo", lok="193 300", schutt="kohle", holz="eiche", wagen=[
        dict(t="sgns", h="db", nr="31804558531", last=[("maersk", C4, "907214"), ("hapag", C2, "305182")]),
        dict(t="habb", h="db", nr="31802740003"),
        dict(t="t3000", h="db", nr="31804993041", last=[("lkw_walter", "LKWA 0408856"), ("schenker", "DBSC 2210473")]),
        dict(t="falns", h="db", nr="81806646401"),
        dict(t="kessel", h="gatx", nr="33807846215"),
        dict(t="snps", h="db", nr="31804725041", last=11),
        dict(t="falns", h="db", nr="81806646318", dreh=True),
        dict(t="sgns", h="db", nr="31804558247", last=[("hamburgsued", C2, "614093"), ("hoyer", TC, "751620"), ("msc", C2, "420867")]),
        dict(t="kessel", h="vtg", nr="33807845123", dreh=True),
        dict(t="habb", h="db", nr="31802740118", dreh=True),
        dict(t="snps", h="db", nr="31804725117", last=23, dreh=True),
        dict(t="t3000", h="db", nr="31804993027", last=[("schenker", "DBSC 2210518"), ("lkw_walter", "LKWA 0408931")])]),
    "mrce": dict(knoten="Gueterzug_MRCE", titel="Güterzug mit X4 E-642 (193 642) der MRCE", lok="X4 E-642", schutt="schotter", holz="fichte", wagen=[
        dict(t="t3000", h="vtg", nr="33804953211", last=[("dhl", "DHLT 5514203"), ("lkw_walter", "LKWA 0409017")]),
        dict(t="sgns", h="aae", nr="33854576108", last=[("evergreen", C4, "918350"), ("cmacgm", C2, "237416")]),
        dict(t="kessel", h="vtg", nr="33807845560"),
        dict(t="kessel", h="vtg", nr="33807845572", dreh=True),
        dict(t="snps", h="twa", nr="31744723055", last=11),
        dict(t="habb", h="twa", nr="31742892036"),
        dict(t="falns", h="orme", nr="33806640118"),
        dict(t="sgns", h="vtg", nr="33804552316", last=[("one", C2, "530772"), ("bertschi", TC, "264109"), ("triton", C2, "808256")]),
        dict(t="habb", h="twa", nr="31742892077", dreh=True),
        dict(t="t3000", h="aae", nr="33854993115", last=[("lkw_walter", "LKWA 0409125"), ("dhl", "DHLT 5514288")]),
        dict(t="falns", h="orme", nr="33806640126", dreh=True),
        dict(t="snps", h="twa", nr="31744723081", last=23, dreh=True)]),
    "railpool": dict(knoten="Gueterzug_Railpool", titel="Güterzug mit 193 802 der Railpool", lok="193 802-6", schutt="erz", holz="fichte", wagen=[
        dict(t="kessel", h="ermewa", nr="33877846033"),
        dict(t="habb", h="rcw", nr="31812743052"),
        dict(t="sgns", h="wascosa", nr="33854555214", last=[("cosco", C4, "716905"), ("maersk", C2, "284630")]),
        dict(t="snps", h="rcw", nr="31814723166", last=11),
        dict(t="falns", h="rcw", nr="31816649021"),
        dict(t="falns", h="ermewa", nr="33876640084", dreh=True),
        dict(t="t3000", h="wascosa", nr="33854986112", last=[("dsv", "DSVR 3320461"), ("lkw_walter", "LKWA 0409254")]),
        dict(t="sgns", h="wascosa", nr="33854555237", last=[("evergreen", C2, "105843"), ("stolt", TC, "637281"), ("hapag", C2, "492075")]),
        dict(t="habb", h="rcw", nr="31812743087", dreh=True),
        dict(t="kessel", h="wascosa", nr="33857846128", dreh=True),
        dict(t="t3000", h="wascosa", nr="33854986130", last=[("lkw_walter", "LKWA 0409318"), ("dsv", "DSVR 3320517")]),
        dict(t="snps", h="rcw", nr="31814723190", last=23, dreh=True)]),
}
