
"""
Datei: viewport_bounds.py
Projekt: ThermoSurface
Autor: Niklas King

Beschreibung:
Verwaltung benutzerdefinierter Darstellungsgrenzen
für die einzelnen dreidimensionalen Diagramme.

Aufgaben:
- Speicherung manueller Viewportgrenzen je Diagramm
- Verarbeitung und Validierung der Benutzereingaben
- Umrechnung physikalischer Grenzen in Darstellungskoordinaten
- Verwaltung des Aktivierungszustands der Begrenzung
- Zurücksetzen und Kopieren vorhandener Viewportzustände

Abhängigkeiten:
- diagram_axes.py: Achsendefinitionen und Grenzvalidierung
- Python-Standardbibliothek: dataclasses, math und copy

Verwendet von:
- gui.py: Eingabe und Verwaltung der Darstellungsgrenzen
- diagram_viewport.py: Anwendung der Viewportbegrenzung
"""

import math
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Optional

import diagram_axes as axes
import reduced_quantities as rq
from diagram_axes import ViewportBoundsError


def parse_field(text, name="Wert"):
    """GUI-Text -> float; akzeptiert Dezimalkomma und Exponentialschreibweise, wirft ViewportBoundsError."""
    if text is None:
        raise ViewportBoundsError(f"{name}: keine Eingabe.")
    cleaned = str(text).strip().replace(",", ".").replace(" ", "")
    if not cleaned:
        raise ViewportBoundsError(f"{name}: keine Eingabe.")
    try:
        value = float(cleaned)
    except ValueError:
        raise ViewportBoundsError(f"{name}: '{text}' ist keine Zahl.") from None
    if not math.isfinite(value):
        raise ViewportBoundsError(f"{name}: Wert muss endlich sein.")
    return value


@dataclass
class ViewportState:
    """Viewportzustand eines Diagramms.

    enabled      manuelle Begrenzung wirksam (nur nach "Ansicht anwenden")
    bounds       {Groesse: (min_si, max_si)} in Reihenfolge der Darstellungsachsen x, y, z
    fields       letzte gueltige Eingabetexte [x_von, x_bis, y_von, y_bis, z_von, z_bis] in Anzeigeeinheiten
    camera_state Kamera, getrennt vom Darstellungsfenster gespeichert (Standardansicht bleibt wiederherstellbar)
    user_defined True, sobald der Benutzer einmal gueltige Grenzen angewendet hat
    reduced_bounds / reduced_fields  zuletzt in reduzierter Darstellung eingegebene dimensionslose Grenzen und Texte;
                 sie werden bei Stoffwechsel neu in SI umgerechnet (bounds bleibt die SI-Grundlage der Geometrie)
    """
    diagram_id: str
    enabled: bool = False
    bounds: dict = field(default_factory=dict)
    fields: Optional[list] = None
    camera_state: Optional[list] = None
    user_defined: bool = False
    reduced_bounds: Optional[dict] = None
    reduced_fields: Optional[list] = None

    @classmethod
    def initial(cls, diagram_id):
        """Startausschnitt in Anzeigeeinheiten; Zurücksetzen verwendet die volle Geometrie."""
        state = cls(diagram_id)
        if diagram_id == "pvt":
            limits = ((1.5894857138804294e-5, 2.160894857138805e-3), (485.322, 808.87), (-10, 35))
            state.bounds = {spec.key: (lo / spec.scale, hi / spec.scale)
                            for spec, (lo, hi) in zip(axes.axes_for(diagram_id), limits)}
            state.fields = [str(value) for pair in limits for value in pair]
            state.enabled = True
        return state

    def copy(self):
        return deepcopy(self)

    @property
    def bounds_si(self):
        """[(lo, hi)_x, (lo, hi)_y, (lo, hi)_z] in SI oder None."""
        if not self.bounds:
            return None
        return [self.bounds[spec.key] for spec in axes.axes_for(self.diagram_id)]

    def apply_fields(self, texts, daten):
        """Prueft die sechs Eingabetexte und uebernimmt sie atomar; bei Fehler bleibt der alte Zustand unveraendert.

        Rueckgabe: VTK-Box (xmin, xmax, ymin, ymax, zmin, zmax). Wirft ViewportBoundsError.
        """
        specs = axes.axes_for(self.diagram_id)
        if len(texts) != 6:
            raise ViewportBoundsError("Es sind sechs Grenzen (Start/Stop je Achse) erforderlich.")
        pairs = []
        for index, spec in enumerate(specs):
            letter = axes.AXIS_LETTERS[index]
            name = f"{letter}-Achse ({axes.axis_label(spec)})"
            lo = parse_field(texts[2 * index], f"{name} Start")
            hi = parse_field(texts[2 * index + 1], f"{name} Stop")
            pairs.append((lo, hi))
        try:
            bounds_si, box = axes.validate_bounds(self.diagram_id, daten, pairs)
        except rq.ReferenceDataError as exc:
            raise ViewportBoundsError(f"Reduzierte Anzeige nicht moeglich: {exc}") from exc
        self.bounds = {spec.key: pair for spec, pair in zip(specs, bounds_si)}
        if rq.is_reduced():
            self.reduced_bounds = {spec.key: pair for spec, pair in zip(specs, pairs)}
            self.reduced_fields = [str(t).strip() for t in texts]
            self.fields = None
        else:
            self.fields = [str(t).strip() for t in texts]
            self.reduced_bounds = None
            self.reduced_fields = None
        self.enabled = True
        self.user_defined = True
        return box

    def display_fields(self, daten):
        """Eingabetexte fuer die aktuelle Groessendarstellung (aus Eingabe, sonst aus den SI-Grenzen) oder None."""
        if rq.is_reduced():
            if self.reduced_bounds and self.reduced_fields:
                return list(self.reduced_fields)
        elif self.fields:
            return list(self.fields)
        if not self.bounds:
            return None
        try:
            out = []
            for index, spec in enumerate(axes.axes_for(self.diagram_id)):
                lo, hi = axes.si_to_display(self.diagram_id, daten, index, self.bounds[spec.key])
                out += [f"{float(lo):.8g}", f"{float(hi):.8g}"]
            return out
        except rq.ReferenceDataError:
            return None

    def box(self, daten):
        """Aktuelle VTK-Box fuer `daten` oder None, wenn die manuelle Begrenzung nicht wirksam ist."""
        if not (self.enabled and self.bounds):
            return None
        if rq.is_reduced() and self.reduced_bounds:
            # Dimensionslose Eingabe bleibt beim Stoffwechsel erhalten; SI-Grenzen folgen der Referenz der Daten.
            try:
                self.bounds = {
                    spec.key: tuple(float(x) for x in axes.display_to_si(self.diagram_id, daten, index,
                                                                         self.reduced_bounds[spec.key]))
                    for index, spec in enumerate(axes.axes_for(self.diagram_id))}
            except rq.ReferenceDataError as exc:
                raise ViewportBoundsError(f"Reduzierte Anzeige nicht moeglich: {exc}") from exc
        return axes.bounds_to_box(self.diagram_id, daten, self.bounds_si)

    def reset(self):
        """Schaltet die manuelle Begrenzung aus; die letzten Eingaben bleiben als Vorschlag erhalten."""
        self.enabled = False
