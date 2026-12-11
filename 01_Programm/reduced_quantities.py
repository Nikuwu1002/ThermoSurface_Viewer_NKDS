"""
Datei: reduced_quantities.py
Projekt: ThermoSurface
Kategorie: Darstellung / Umrechnung

Beschreibung:
Zentrale Umrechnung zwischen physikalischen (SI) und reduzierten Zustandsgrößen.

Aufgaben:
- Rechnet SI-Werte, Grenzen, Schrittweiten und Zustände in reduzierte Anzeigegrößen um und zurück.
- Liefert Formelzeichen, Einheiten und kritische Referenzdaten je Stoff (nur Referenzabruf, keine Zustandsgleichung).
- Verwaltet den globalen Darstellungsmodus (physikalisch oder reduziert).

Konventionen:
- Thermische Größen: x_r = x / x_c (T, p, v, rho). Der kritische Punkt liegt bei 1.
- Kalorische Größen (projektspezifische, affine Normierung): a_r = 1 + (a - a_c) / (Rs Tc) für h, u, f, g und
  s_r = 1 + (s - s_c) / Rs. Rs = R/M (massenspezifisch) bzw. R (molar); die Normierung ist basisunabhängig.
- Schrittweiten werden nur mit dem Skalierungsfaktor umgerechnet, nie mit dem Offset.
- Die Module der Berechnungsgrundlage bleiben unberührt; reduzierte Werte entstehen nur aus SI-Werten.

Abhängigkeiten:
- Projektmodule (nur bei Referenzabruf): coolprop_heos_common.py
- Bibliotheken: numpy (Standard); CoolProp nur indirekt über coolprop_heos_common.py

Verwendet von:
- Projektmodule: diagram_axes.py, axes_view.py, comparison_view.py, diagram_viewport.py, fvt_slice_view.py,
  gui.py, hover_data.py, selection_manager.py, viewport_bounds.py, report_export.py
"""

from dataclasses import dataclass, replace
from functools import lru_cache
import math
from typing import Optional

import numpy as np

MODE_PHYSICAL = "physical"
MODE_REDUCED = "reduced"
MODES = (MODE_PHYSICAL, MODE_REDUCED)

R_GAS = 8.31446261815324          # J/(mol K), identisch zu coolprop_heos_common (CODATA 2018)

THERMAL = ("T", "p", "v", "rho")
CALORIC = ("h", "s", "u", "f", "g")
QUANTITIES = THERMAL + CALORIC

# Formelzeichen und SI-Einheit der Rohdaten (Massenbasis fuer h, s, u, f, g; molares Volumen und Dichte).
_SYMBOLS = {"T": "T", "p": "p", "v": "v", "rho": "rho", "h": "h", "s": "s", "u": "u", "f": "f", "g": "g"}
DEFAULT_UNITS = {"T": "K", "p": "Pa", "v": "m³/mol", "rho": "mol/m³", "h": "J/kg", "s": "J/(kg K)",
                 "u": "J/kg", "f": "J/kg", "g": "J/kg"}
CALORIC_FIELD = {"h": "hc", "s": "sc", "u": "uc", "f": "fc", "g": "gc"}

# Reihenfolge der Eintraege von `daten["critical_point"]` je Diagramm (Registry-Achsen siehe diagram_axes.py).
CRITICAL_POINT_LAYOUT = {
    "pvt": ("T", "p", "v"),
    "pht": ("T", "p", "h"),
    "pst": ("T", "p", "s"),
    "hsp": ("h", "s", "p"),
    "uvt": ("T", "v", "u"),
    "gpt": ("T", "p", "g"),
    "fvt": ("T", "v", "f"),
}
_QUANTITY_FIELD = {"T": "Tc", "p": "pc", "v": "vc"}


class ReferenceDataError(ValueError):
    """Kritische Referenzgroesse fehlt oder ist ungueltig; die reduzierte Anzeige wird abgelehnt."""


@dataclass(frozen=True)
class ReferenceState:
    """Kritische Referenzwerte eines Stoffs (SI; Energien je kg, Volumen molar)."""
    fluid: str
    Tc: float
    pc: float
    vc: float                           # m³/mol
    molar_mass: float                   # kg/mol
    hc: Optional[float] = None          # J/kg
    sc: Optional[float] = None          # J/(kg K)
    uc: Optional[float] = None
    fc: Optional[float] = None
    gc: Optional[float] = None

    def __post_init__(self):
        for name in ("Tc", "pc", "vc", "molar_mass"):
            value = getattr(self, name)
            if not (isinstance(value, (int, float)) and math.isfinite(value) and value > 0):
                raise ReferenceDataError(
                    f"Referenzgroesse {name} fuer {self.fluid!r} fehlt oder ist nicht positiv endlich: {value!r}.")
        for name in CALORIC_FIELD.values():
            value = getattr(self, name)
            if value is not None and not math.isfinite(value):
                raise ReferenceDataError(f"Referenzgroesse {name} fuer {self.fluid!r} ist nicht endlich.")

    @property
    def rho_c(self):
        return 1.0 / self.vc

    @property
    def specific_gas_constant(self):
        return R_GAS / self.molar_mass


# ---------------------------------------------------------------- Modus (global, nur Darstellung)

_active_mode = MODE_PHYSICAL


def set_active_mode(mode):
    global _active_mode
    if mode not in MODES:
        raise ValueError(f"Unbekannter Darstellungsmodus: {mode!r}")
    _active_mode = mode


def active_mode():
    return _active_mode


def is_reduced(mode=None):
    return (mode or _active_mode) == MODE_REDUCED


# ---------------------------------------------------------------- Referenzdaten

@lru_cache(maxsize=32)
def reference_for_fluid(fluid):
    """Kritische Referenzwerte direkt aus HEOS (separater Abruf, kein Eingriff in vorhandene Funktionen)."""
    if not fluid:
        raise ReferenceDataError("Kein bestaetigter Stoff fuer die reduzierte Darstellung.")
    try:
        import CoolProp.CoolProp as CP
        from coolprop_heos_common import _new_state

        state = _new_state(str(fluid))
        Tc, pc, rho_c = float(state.T_critical()), float(state.p_critical()), float(state.rhomolar_critical())
        molar_mass = float(state.molar_mass())
        state.update(CP.DmolarT_INPUTS, rho_c, Tc)
        caloric = {"hc": float(state.hmass()), "sc": float(state.smass()), "uc": float(state.umass()),
                   "fc": float(state.helmholtzmass()), "gc": float(state.gibbsmass())}
    except ReferenceDataError:
        raise
    except Exception as exc:
        raise ReferenceDataError(f"Kritische Referenzdaten fuer {fluid!r} nicht abrufbar: {exc}") from exc
    return ReferenceState(str(fluid), Tc, pc, 1.0 / rho_c, molar_mass, **caloric)


def reference_from_data(diagram_id, daten, fluid=None):
    """Referenz passend zu einem Diagrammergebnis: kritische Werte aus `critical_point`, sonst Stoffabruf.

    So liegt der kritische Punkt der Anzeige exakt bei 1, auch bei Rundungsunterschieden der Roherzeugung.
    """
    if fluid is None:
        fluid = ((daten or {}).get("meta") or {}).get("stoff")
    base = reference_for_fluid(fluid)
    layout = CRITICAL_POINT_LAYOUT.get(diagram_id)
    point = (daten or {}).get("critical_point")
    if layout is None or point is None or len(point) != len(layout):
        return base
    changes = {}
    for quantity, value in zip(layout, point):
        field = _QUANTITY_FIELD.get(quantity) or CALORIC_FIELD[quantity]
        value = float(value)
        if not math.isfinite(value):
            raise ReferenceDataError(f"Kritischer Punkt des Ergebnisses enthaelt keinen endlichen Wert fuer {quantity}.")
        changes[field] = value
    return replace(base, **changes)


# Pro Diagramm das tatsaechlich gerenderte Ergebnis und seine Referenz (Anzeigeschicht; kein Cache-Inhalt).
_DISPLAY_REFERENCES = {}


def register_display_reference(diagram_id, daten, fluid, only_if_missing=False):
    """Merkt die Referenz des angezeigten Ergebnisses; Fehler werden bei der Abfrage gemeldet."""
    entry = _DISPLAY_REFERENCES.get(diagram_id)
    if only_if_missing and entry is not None and entry[0] is daten:
        return
    try:
        _DISPLAY_REFERENCES[diagram_id] = (daten, reference_from_data(diagram_id, daten, fluid), None)
    except ReferenceDataError as exc:
        _DISPLAY_REFERENCES[diagram_id] = (daten, None, exc)


def forget_display_reference(diagram_id, daten=None):
    entry = _DISPLAY_REFERENCES.get(diagram_id)
    if entry is not None and (daten is None or entry[0] is daten):
        del _DISPLAY_REFERENCES[diagram_id]


def display_reference(diagram_id, daten=None):
    """Referenz des angezeigten Ergebnisses von `diagram_id`; wirft ReferenceDataError, wenn nicht verfuegbar."""
    entry = _DISPLAY_REFERENCES.get(diagram_id)
    if entry is not None and (daten is None or entry[0] is daten):
        if entry[2] is not None:
            raise entry[2]
        return entry[1]
    if daten is not None and ((daten.get("meta") or {}).get("stoff")):
        return reference_from_data(diagram_id, daten)
    raise ReferenceDataError(f"Keine Referenzdaten fuer das Diagramm {diagram_id!r} verfuegbar.")


# ---------------------------------------------------------------- Umrechnung

def transform_params(quantity, reference, basis="mass"):
    """(scale, offset) mit reduziert = SI * scale + offset.

    basis 'mass': Energien in J/kg, Entropie in J/(kg K); 'molar': J/mol bzw. J/(mol K). Volumen und Dichte sind molar.
    """
    if quantity not in QUANTITIES:
        raise ValueError(f"Unbekannte Zustandsgroesse: {quantity!r}")
    if basis not in ("mass", "molar"):
        raise ValueError(f"Unbekannte Basis: {basis!r}")
    if quantity == "T":
        return 1.0 / reference.Tc, 0.0
    if quantity == "p":
        return 1.0 / reference.pc, 0.0
    if quantity == "v":
        return 1.0 / reference.vc, 0.0
    if quantity == "rho":
        return reference.vc, 0.0
    critical = getattr(reference, CALORIC_FIELD[quantity])
    if critical is None:
        raise ReferenceDataError(
            f"Kritischer Referenzwert {CALORIC_FIELD[quantity]} fuer {reference.fluid!r} fehlt; "
            "reduzierte Anzeige nicht moeglich.")
    gas_constant = reference.specific_gas_constant if basis == "mass" else R_GAS
    if basis == "molar":
        critical = critical * reference.molar_mass
    divisor = gas_constant if quantity == "s" else gas_constant * reference.Tc
    return 1.0 / divisor, 1.0 - critical / divisor


def _as_result(values, like):
    return float(values) if np.ndim(like) == 0 else values


def to_reduced(quantity, value_si, reference, basis="mass"):
    """SI-Wert (Skalar oder Array) -> dimensionsloser Wert; keine In-place-Aenderung."""
    scale, offset = transform_params(quantity, reference, basis)
    return _as_result(np.asarray(value_si, dtype=float) * scale + offset, value_si)


def from_reduced(quantity, value_reduced, reference, basis="mass"):
    """Dimensionslosen Wert -> SI-Wert (Umkehrung von `to_reduced`)."""
    scale, offset = transform_params(quantity, reference, basis)
    return _as_result((np.asarray(value_reduced, dtype=float) - offset) / scale, value_reduced)


def convert_bounds(quantity, bounds, reference, to_reduced_values=True, basis="mass"):
    """(lo, hi) umrechnen; der Offset wirkt auf beide Grenzen."""
    convert = to_reduced if to_reduced_values else from_reduced
    lo, hi = bounds
    return float(convert(quantity, lo, reference, basis)), float(convert(quantity, hi, reference, basis))


def convert_step_size(quantity, step, reference, to_reduced_values=True, basis="mass"):
    """Schrittweite umrechnen: nur Skalierungsfaktor, nie der Offset."""
    scale, _offset = transform_params(quantity, reference, basis)
    return _as_result(np.asarray(step, dtype=float) * (scale if to_reduced_values else 1.0 / scale), step)


def convert_state(state, reference, quantities=("T", "p", "v", "h", "s", "u", "f", "g")):
    """Kopie der Anzeigegroessen eines ThermoState (molare Basis) als {Groesse: reduzierter Wert oder None}."""
    out = {}
    for quantity in quantities:
        value = state.value(quantity)
        out[quantity] = None if value is None else to_reduced(quantity, value, reference,
                                                              "molar" if quantity in CALORIC else "mass")
    return out


# ---------------------------------------------------------------- Beschriftung

def get_quantity_label(quantity, mode=None):
    """Formelzeichen: 'T' bzw. 'T_r'."""
    symbol = _SYMBOLS[quantity]
    return f"{symbol}_r" if is_reduced(mode) else symbol


def get_quantity_unit(quantity, mode=None, physical_unit=None):
    """Anzeigeeinheit: im reduzierten Modus dimensionslos '-', sonst die bisherige Einheit."""
    if is_reduced(mode):
        return "-"
    return physical_unit if physical_unit is not None else DEFAULT_UNITS[quantity]
