# Siemens Vectron BR 193 – Lok für die Güterzüge

Bausteine der Lok in drei Lackierungen: **193 300** der DB Cargo und **X4 E-642** (193 642) der MRCE, beide mit vier
Stromabnehmern (MS), dazu **193 802-6** der Railpool mit zwei Stromabnehmern (AC) und LED-Frontanzeige. Beide Führerstände sind
ausgebaut. Die fertigen Dateien, der Betrachter und die Anleitung für das Spiel liegen in [`../Gueterwagen`](../Gueterwagen).

| Größe | Wert | Quelle |
| --- | --- | --- |
| Länge über Puffer | 18,98 m | Siemens-Datenblatt |
| Breite, Höhe | 3,012 m, 4,248 m | Siemens-Datenblatt |
| Drehzapfenabstand, Achsstand | 9,50 m, 3,00 m | Siemens-Datenblatt |
| Räder | 1250 mm neu, 1160 mm abgenutzt | Siemens-Datenblatt |
| Leistung, Anfahrzugkraft | 6400 kW, 320 kN | Siemens-Datenblatt |
| Elektrische Bremskraft | 240 kN | Siemens-Datenblatt |
| Höchstgeschwindigkeit | 160 oder 200 km/h | Siemens-Datenblatt |
| Masse | etwa 87 t (MS), 85 t (AC) | Siemens-Datenblatt |

| Datei | Inhalt |
| --- | --- |
| `masse193.py`, `flaechen193.py` | Maße, Außenflächen |
| `kopf193.py`, `kasten193.py`, `dach193.py`, `unterflur193.py`, `drehgestell193.py`, `kupplung193.py` | Außenteile |
| `fuehrerstand193.py`, `pultbilder193.py` | Führerstand, Pulttafeln und Bildschirme |
| `material193.py`, `beschriftung193.py`, `schilder193.py` | Lackierungen, Anschriften, Schilder |
| `lok193.py` | Zusammenbau und Animationen |

Nur die Lok bauen: `python lok193.py --art db --blend lok.blend --glb lok.glb` (oder `mrce`, `railpool`).

## Quellen

- [DB-Einsatzmerkblatt 193/X4E, 11/2013](https://www1.deutschebahn.com/resource/blob/12718372/f088a800dccda7cef3b9cc9ea9a85b06/TP-BEV-X4E_193____11-2013-data.pdf) (Maßzeichnung, Grundriss, Führerstand)
- Siemens: [Vectron Technik](https://assets.new.siemens.com/siemens/assets/api/uuid:d7af91a3-cd20-4f84-90cb-59b80a5609ff/vectron-technik-de.pdf), [Technical brochure](https://assets.new.siemens.com/siemens/assets/api/uuid:623d14cd-e56b-4a96-84c0-d7d7b7727847/mo-vectron-technical-brochure-en.pdf), [Drehgestell SF4](https://assets.new.siemens.com/siemens/assets/api/uuid:d468bf71-a481-4c37-babe-1190d835147c/mobility-datasheet-bogies-sf4-en.pdf), [Vectron vehicle concept](https://press.siemens.com/global/en/feature/vectron-vehicle-concept)
- MRCE: [Siemens-Presse](https://press.siemens.com/global/en/pressrelease/mrce-orders-14-vectron-locomotives-siemens-mobility), [Railcolor](https://railcolornews.com/?p=85258); Railpool: [Railcolor](https://railcolornews.com/category/siemens-vectron-railpool/)
- [Wikipedia: Siemens Vectron](https://de.wikipedia.org/wiki/Siemens_Vectron)

Die Fotos dienten nur zum Abmessen und sind nicht im Repository enthalten. Marken: siehe [`../Gueterwagen/README.md`](../Gueterwagen/README.md).
