# ThermoSurface_viewer_v2

## Größendarstellung (physikalisch / reduziert)

In der **Modellkonfiguration** wählt das Dropdown **Größendarstellung** zwischen *Physikalische Größen* (Standard) und
*Reduzierte Größen*. Die Auswahl gilt global für Einzel- und Mehrfachansicht und ist schon vor der ersten Berechnung
möglich. Startmodus über `config.yaml` (`representation.quantity_mode: "physical" | "reduced"`; fehlt der Eintrag,
startet der physikalische Modus). Reduzierte Eingaben werden nie in die Konfiguration geschrieben.

Die Funktion ist ausschließlich eine Umrechnungs- und Darstellungsschicht ([reduced_quantities.py](reduced_quantities.py)).
HEOS-Berechnung, Raster, Cache-Schlüssel, Rohdaten und Exporte bleiben unverändert in SI; reduzierte Eingaben
(Berechnungsraster, Isolinien, Ansichtsgrenzen, Tangententemperatur) werden vor der Übergabe in SI zurückgerechnet.
Ein reiner Moduswechsel löst keine Neuberechnung aus. Wirkt auf Achsen/Ticks, Hover, Zustandsvergleich und den
2D-f-v-Schnitt; Stoffdaten bleiben physikalisch.

| Größe | Reduzierte Darstellung |
|---|---|
| T, p, v (molar), ρ | `x_r = x / x_c` (kritischer Punkt bei 1) |
| h, u, f, g | `a_r = 1 + (a − a_c) / (R_s·T_c)` (projektspezifische, affine Normierung) |
| s | `s_r = 1 + (s − s_c) / R_s` |

`R_s = R/M`; für molare Größen (Zustandsvergleich, f-v-Schnitt) gilt `R·T_c` bzw. `R`. Schrittweiten werden nur mit dem
Skalierungsfaktor umgerechnet (kein Offset). Die kritischen Referenzwerte stammen aus HEOS (Referenzzustand des
Ergebnisses) und gehören immer zum bestätigten Stoff bzw. zum dargestellten Ergebnis; fehlen sie, wird die reduzierte
Anzeige mit Meldung abgelehnt. Manuell gesetzte reduzierte Ansichtsgrenzen bleiben beim Stoffwechsel als dimensionsloser
Ausschnitt erhalten.
