# Logos – Quellen und Rechte

Die Logos auf dem Modell sind die Originalzeichen der Unternehmen. Der Auftraggeber dieses Modells hat
bestätigt, dass er die Lizenz für die Nutzung der Logos und Markenzeichen hat (DB, HLB, Alstom).
Unabhängig davon bleiben alle Marken Eigentum ihrer Inhaber; wer das Modell weitergibt oder in einem
Spiel veröffentlicht, braucht selbst die Erlaubnis der Markeninhaber.

Die Dateien stammen von Wikimedia Commons. Dort sind sie als gemeinfrei gekennzeichnet (zu einfach für
Urheberrechtsschutz), der Markenschutz bleibt davon unberührt.

| Datei | Quelle (Wikimedia Commons) | Verwendung |
|---|---|---|
| `Deutsche_Bahn_AG-Logo.svg` / `.png` | [File:Deutsche Bahn AG-Logo.svg](https://commons.wikimedia.org/wiki/File:Deutsche_Bahn_AG-Logo.svg) | DB-Keks auf der Front (DB-Fassungen), unverändert gerendert |
| `S-Bahn-Logo.svg` / `.png` | [File:S-Bahn-Logo.svg](https://commons.wikimedia.org/wiki/File:S-Bahn-Logo.svg) | S-Bahn-Zeichen |
| `S-Bahn_Nuernberg_logo.png` | [File:S-Bahn Nürnberg logo.svg](https://commons.wikimedia.org/wiki/File:S-Bahn_N%C3%BCrnberg_logo.svg) | Schriftzug „S-Bahn Nürnberg“ an der Seite, Schrift weiß eingefärbt wie am Zug |
| `Bahnland_Bayern_logo.png` | [File:Bahnland Bayern logo.svg](https://commons.wikimedia.org/wiki/File:Bahnland_Bayern_logo.svg) | Aufkleber „Bahnland Bayern“ (weiß auf blauem Feld, nach Foto S-Bahn Nürnberg) |
| `Alstom_logo.svg` | [File:Alstom logo.svg](https://commons.wikimedia.org/wiki/File:Alstom_logo.svg) | Ausgangsdatei für das Frontzeichen |
| `alstom_zug.svg` / `.png` | aus `Alstom_logo.svg` (Pfade unverändert, weiß gefärbt) | Alstom-Zeichen auf der Front: Ringsymbol über dem Schriftzug, wie an den Fotos ET 350 und 1440 020; erzeugt mit `alstom_zug.js` |
| `HLB-Logo.png` | [File:HLB-Logo.svg](https://commons.wikimedia.org/wiki/File:HLB-Logo.svg) | Bildmarke „HLB“ mit rotem Dach; am Zug ergänzt um „ahn“ und „Hessenbahn GmbH“ (Fotos ET 350, Bad Vilbel) |
| `Rhein-Main-Verkehrsverbund_logo.png` | [File:Rhein-Main-Verkehrsverbund logo.svg](https://commons.wikimedia.org/wiki/File:Rhein-Main-Verkehrsverbund_logo.svg) | RMV-Zeichen an der Kopfseite der HLB, mit weißem Aufkleberrand |
| `RMV_Logo.png` | [File:RMV Logo.svg](https://commons.wikimedia.org/wiki/File:RMV_Logo.svg) | Vergleich (nicht verwendet) |
| `hessen_loewe.png` | aus [File:Coat of arms of Hesse.svg](https://commons.wikimedia.org/wiki/File:Coat_of_arms_of_Hesse.svg) (Vorschaubild 330 px) | hessischer Löwe, ausgeschnitten und weiß mit Rand, im roten Dach des HLB-Zeichens zwischen L und B (Fotos ET 163, ET 350) |

Die PNG-Dateien von HLB, RMV, Bahnland Bayern und S-Bahn Nürnberg sind die Vorschaubilder, die
Wikimedia aus den SVG-Dateien rendert (die Originaldateien waren beim Abruf gesperrt). Die SVG-Dateien
von DB, S-Bahn und Alstom sind die Originale; ihre PNG-Fassungen erzeugt `svg2png.js` (Chromium über
Playwright):

    node logos/svg2png.js logos/Deutsche_Bahn_AG-Logo.svg logos/Deutsche_Bahn_AG-Logo.png 600
    node logos/alstom_zug.js logos/Alstom_logo.svg logos/alstom_zug.png 800

Nicht auf Commons vorhanden und deshalb nach Fotos gezeichnet (`beschriftung.py`): VGN-Zeichen,
das zweite Zeichen neben dem RMV-Logo am HLB-Vierteiler (blau-grüner Pfeil, Foto Bad Vilbel),
Klassenschilder, Piktogramme, Datenfeld.
