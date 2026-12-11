"""
Datei: isoline_levels.py
Projekt: ThermoSurface
Kategorie: Thermodynamik / Isolinien

Beschreibung:
Berechnet und validiert die Niveaus der Isothermen, Isochoren und Isobaren.

Aufgaben:
- Erzeugt Isolinienwerte über eine geometrische Progression.
- Normalisiert Konfigurationen und unterstützt die Kurvenabtastung.

Abhängigkeiten:
- Projektmodule (direkt): keine
- Bibliotheken: numpy

Verwendet von:
- Projektmodule: coolprop_heos_fvt.py, gui.py, main.py
"""

import math
from typing import Optional

import numpy as np
from limits import MAX_POINTS

FACTOR_DEFAULT = 3.14
MAX_LEVELS_DEFAULT = 200      # empfohlene technische Obergrenze je Familie und Diagramm (TS-VP01, Abschn. 1.2)
MAX_LEVELS_CEILING = 10000    # harte Obergrenze fuer eine benutzerdefinierte max_levels-Vorgabe
FACTOR_MIN_STEP = 1e-9        # factor muss mindestens 1 + FACTOR_MIN_STEP betragen (sonst kein Fortschritt)
BOUNDARY_RTOL = 1e-12         # Grenztoleranz fuer x_n <= stop

FAMILIES = ("isothermen", "isochoren", "isobaren")
FAMILY_QUANTITY = {"isothermen": ("T", "K"), "isochoren": ("v", "m3/mol"), "isobaren": ("p", "Pa")}
_CONFIG_KEYS = ("start", "stop", "mode", "step", "factor", "max_levels", "sampling")
LEVEL_MODES = ("geometric", "linear")
_SAMPLING_MODES = ("legacy", "points")
_SAMPLING_KEYS = ("mode", "points", "quality_points")


class IsolineLevelError(ValueError):
    """Kontrollierte Validierungsmeldung fuer ungueltige Isolinienvorgaben (keine Hänger, keine Ueberlaeufe)."""


def _finite_float(value, name):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise IsolineLevelError(f"{name} muss eine Zahl sein (erhalten: {value!r}).") from None
    if not math.isfinite(number):
        raise IsolineLevelError(f"{name} muss endlich sein (erhalten: {value!r}).")
    return number


def _is_number(value):
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _normalise_sampling(raw, family):
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise IsolineLevelError(f"isolines.{family}.sampling muss ein Mapping sein.")
    unknown = sorted(set(raw) - set(_SAMPLING_KEYS))
    if unknown:
        raise IsolineLevelError(f"isolines.{family}.sampling: unbekannte Schluessel {unknown}.")
    mode = raw.get("mode", "legacy")
    if mode not in _SAMPLING_MODES:
        raise IsolineLevelError(
            f"isolines.{family}.sampling.mode muss einer von {_SAMPLING_MODES} sein (erhalten: {mode!r}).")

    def count(key):
        value = raw.get(key)
        if value is None:
            return None
        if isinstance(value, bool) or not _is_number(value):
            raise IsolineLevelError(f"isolines.{family}.sampling.{key} muss ganzzahlig sein.")
        number = _finite_float(value, f"isolines.{family}.sampling.{key}")
        if not number.is_integer() or not 2 <= number <= MAX_POINTS:
            raise IsolineLevelError(
                f"isolines.{family}.sampling.{key} muss ganzzahlig zwischen 2 und {MAX_POINTS} liegen.")
        return int(number)

    points = count("points")
    quality_points = count("quality_points")
    if mode == "points" and points is None:
        raise IsolineLevelError(f"isolines.{family}.sampling.points ist im points-Modus erforderlich.")
    return {"mode": mode, "points": points if mode == "points" else None,
            "quality_points": quality_points}


def validate_levels_input(start, stop, factor, max_levels=MAX_LEVELS_DEFAULT):
    """Validiert die vier Eingaben und gibt (start, stop, factor, max_levels) als float/float/float/int zurueck."""
    start = _finite_float(start, "start")
    stop = _finite_float(stop, "stop")
    factor = _finite_float(factor, "factor")
    if isinstance(max_levels, bool) or not _is_number(max_levels) or not float(max_levels).is_integer():
        raise IsolineLevelError(f"max_levels muss eine ganze Zahl sein (erhalten: {max_levels!r}).")
    max_levels = int(max_levels)
    if not 1 <= max_levels <= MAX_LEVELS_CEILING:
        raise IsolineLevelError(f"max_levels muss zwischen 1 und {MAX_LEVELS_CEILING} liegen (erhalten: {max_levels}).")
    if start <= 0.0:
        raise IsolineLevelError(f"start muss > 0 sein (erhalten: {start:g}); die geometrische Progression ist fuer "
                                "start <= 0 nicht definiert.")
    if stop < start:
        raise IsolineLevelError(f"stop ({stop:g}) darf nicht kleiner als start ({start:g}) sein.")
    if factor <= 1.0 + FACTOR_MIN_STEP:
        raise IsolineLevelError(f"factor muss > 1 sein (mindestens 1 + {FACTOR_MIN_STEP:g}; erhalten: {factor!r}).")
    return start, stop, factor, max_levels


def generate_levels(start, stop, factor=FACTOR_DEFAULT, max_levels=MAX_LEVELS_DEFAULT,
                    mode="geometric", step=None):
    """Erzeugt geometrische oder lineare Isolinienwerte ohne erzwungenen Endpunkt.

    Der Endpunkt wird nur aufgenommen, wenn die Folge ihn innerhalb der
    Grenztoleranz erreicht. `mode="geometric"` verwendet factor; `mode="linear"`
    verwendet step.
    """
    if mode not in LEVEL_MODES:
        raise IsolineLevelError(f"mode muss einer von {LEVEL_MODES} sein (erhalten: {mode!r}).")
    if mode == "geometric":
        start, stop, factor, max_levels = validate_levels_input(start, stop, factor, max_levels)
    else:
        start = _finite_float(start, "start")
        stop = _finite_float(stop, "stop")
        if isinstance(max_levels, bool) or not _is_number(max_levels) or not float(max_levels).is_integer():
            raise IsolineLevelError(f"max_levels muss eine ganze Zahl sein (erhalten: {max_levels!r}).")
        max_levels = int(max_levels)
        if not 1 <= max_levels <= MAX_LEVELS_CEILING:
            raise IsolineLevelError(
                f"max_levels muss zwischen 1 und {MAX_LEVELS_CEILING} liegen (erhalten: {max_levels}).")
        if start <= 0.0:
            raise IsolineLevelError(f"start muss > 0 sein (erhalten: {start:g}).")
        if stop < start:
            raise IsolineLevelError(f"stop ({stop:g}) darf nicht kleiner als start ({start:g}) sein.")
        step = _finite_float(step, "step")
        if step <= 0.0:
            raise IsolineLevelError(f"step muss > 0 sein (erhalten: {step:g}).")
        ratio = (stop - start) / step
        if not math.isfinite(ratio):
            raise IsolineLevelError("Ueberlauf bei der Berechnung der linearen Isolinienwerte.")
        count = int(math.floor(ratio)) + 1
        next_value = start + count * step
        tolerance = BOUNDARY_RTOL * max(abs(stop), abs(next_value), np.finfo(float).tiny)
        if abs(next_value - stop) <= tolerance:
            count += 1
        if count > max_levels:
            raise IsolineLevelError(
                f"Mehr als max_levels={max_levels} Isolinien fuer start={start:g}, "
                f"stop={stop:g}, step={step:g}.")
        values = start + step * np.arange(count, dtype=float)
        if not np.isfinite(values).all():
            raise IsolineLevelError("Ueberlauf bei der Berechnung der Isolinienwerte.")
        if count > 1 and not np.all(np.diff(values) > 0.0):
            raise IsolineLevelError("Kein numerischer Fortschritt der Isolinienwerte (step zu klein).")
        return values

    limit = stop * (1.0 + BOUNDARY_RTOL)

    # log1p(factor-1) bleibt auch fuer factor nahe 1 genau; die Schaetzung wird unten exakt nachgeprueft.
    ratio = math.log(stop / start) if stop > start else 0.0
    n_estimate = int(math.floor(ratio / math.log1p(factor - 1.0) + 1e-9))
    if n_estimate > max_levels:
        raise IsolineLevelError(
            f"Mehr als max_levels={max_levels} Isolinien fuer start={start:g}, stop={stop:g}, factor={factor:g}; "
            "Faktor vergroessern, Bereich verkleinern oder max_levels erhoehen.")

    def level(n):
        with np.errstate(over="ignore"):
            return float(start * np.power(factor, float(n)))

    n = max(n_estimate, 0)
    while n > 0 and level(n) > limit:
        n -= 1
    while level(n + 1) <= limit and n + 1 <= max_levels:
        n += 1
    count = n + 1
    if count > max_levels:
        raise IsolineLevelError(
            f"Mehr als max_levels={max_levels} Isolinien fuer start={start:g}, stop={stop:g}, factor={factor:g}.")

    with np.errstate(over="ignore"):
        values = start * np.power(factor, np.arange(count, dtype=float))
    if not np.isfinite(values).all():
        raise IsolineLevelError("Ueberlauf bei der Berechnung der Isolinienwerte.")
    if count > 1 and not np.all(np.diff(values) > 0.0):
        raise IsolineLevelError("Kein numerischer Fortschritt der Isolinienwerte (factor zu nahe an 1).")
    return values


# ---------------------------------------------------------------- Konfiguration je Familie

def normalise_family_config(raw, family):
    """Kanonische Familienkonfiguration; start/stop None stehen fuer automatische Grenzen."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise IsolineLevelError(f"isolines.{family} muss ein Mapping sein.")
    unknown = sorted(set(raw) - set(_CONFIG_KEYS))
    if unknown:
        raise IsolineLevelError(f"isolines.{family}: unbekannte Schluessel {unknown}.")

    def optional_bound(key):
        value = raw.get(key)
        if value is None or (isinstance(value, str) and value.strip().lower() in ("", "auto")):
            return None
        number = _finite_float(value, f"isolines.{family}.{key}")
        # 0 steht in der GUI fuer "automatisch"; echte Werte sind positiv.
        return None if number == 0.0 else number

    mode = raw.get("mode", "geometric")
    if mode not in LEVEL_MODES:
        raise IsolineLevelError(
            f"isolines.{family}.mode muss einer von {LEVEL_MODES} sein (erhalten: {mode!r}).")
    factor = (_finite_float(raw.get("factor", FACTOR_DEFAULT), f"isolines.{family}.factor")
              if mode == "geometric" else None)
    step = _finite_float(raw.get("step"), f"isolines.{family}.step") if mode == "linear" else None
    if factor is not None and factor <= 1.0 + FACTOR_MIN_STEP:
        raise IsolineLevelError(
            f"isolines.{family}.factor muss > 1 sein (mindestens 1 + {FACTOR_MIN_STEP:g}).")
    if step is not None and step <= 0.0:
        raise IsolineLevelError(f"isolines.{family}.step muss > 0 sein.")
    max_levels = raw.get("max_levels", MAX_LEVELS_DEFAULT)
    start, stop = optional_bound("start"), optional_bound("stop")
    if start is not None and stop is not None and start > stop:
        raise IsolineLevelError(
            f"isolines.{family}.stop ({stop:g}) darf nicht kleiner als start ({start:g}) sein.")
    sampling = _normalise_sampling(raw.get("sampling"), family)
    out = {"start": start, "stop": stop, "mode": mode, "step": step, "factor": factor,
           "max_levels": int(_finite_float(max_levels, f"isolines.{family}.max_levels")),
           "sampling": dict(sampling)}
    if out["start"] is not None and out["start"] < 0 or out["stop"] is not None and out["stop"] < 0:
        raise IsolineLevelError(f"isolines.{family}: start/stop muessen positiv sein.")
    return out


def normalise_isoline_config(raw):
    """Kanonische Konfiguration aller drei Familien (fehlende Familien = Standardfaktor, automatischer Bereich)."""
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise IsolineLevelError("isolines muss ein Mapping sein.")
    unknown = sorted(set(raw) - set(FAMILIES))
    if unknown:
        raise IsolineLevelError(f"isolines: unbekannte Familien {unknown}; erlaubt: {list(FAMILIES)}.")
    return {family: normalise_family_config(raw.get(family), family) for family in FAMILIES}


def default_isoline_config():
    return normalise_isoline_config({})


def resolve_levels(config, domains):
    """Levels je Familie aus der Konfiguration; `domains[family] = (lo, hi)` ist Auto-Bereich UND Gueltigkeitsfenster.

    - start/stop = None -> Grenzen der Domaene (die geometrische Gitterstruktur beginnt dann an `lo`).
    - Levels ausserhalb der Domaene (dort liegen keine berechneten Flaechendaten) werden nicht gezeichnet und im
      Bericht als `dropped_outside_domain` ausgewiesen.
    Rueckgabe (levels, report): levels[family] = ndarray (evtl. leer), report[family] = protokollierbares Dict.
    """
    config = normalise_isoline_config(config)
    levels, report = {}, {}
    for family in FAMILIES:
        cfg = config[family]
        quantity, unit = FAMILY_QUANTITY[family]
        domain = domains.get(family)
        entry = {"quantity": quantity, "unit": unit, "mode": cfg["mode"], "step": cfg["step"],
                 "factor": cfg["factor"], "max_levels": cfg["max_levels"],
                 "sampling": cfg["sampling"],
                 "domain": None if domain is None else (float(domain[0]), float(domain[1]))}
        if domain is None:
            levels[family] = np.empty(0)
            entry.update(start=cfg["start"], stop=cfg["stop"], levels=[], n_levels=0, dropped_outside_domain=[],
                         samples_per_curve=[], note="Familie in diesem Diagramm nicht verfuegbar")
            report[family] = entry
            continue
        lo, hi = float(domain[0]), float(domain[1])
        start = cfg["start"] if cfg["start"] is not None else lo
        stop = cfg["stop"] if cfg["stop"] is not None else hi
        try:
            generated = generate_levels(
                start, stop, cfg["factor"] or FACTOR_DEFAULT, cfg["max_levels"],
                mode=cfg["mode"], step=cfg["step"])
        except IsolineLevelError as exc:
            raise IsolineLevelError(f"{family}: {exc}") from None
        inside = (generated >= lo * (1.0 - 1e-9)) & (generated <= hi * (1.0 + 1e-9))
        levels[family] = generated[inside]
        entry.update(start=float(start), stop=float(stop), levels=[float(x) for x in levels[family]],
                     n_levels=int(inside.sum()), dropped_outside_domain=[float(x) for x in generated[~inside]],
                     samples_per_curve=[])
        report[family] = entry
    return levels, report


def record_sampling(report, family, curves):
    """Protokolliert die Abtastpunktzahl je Kurve getrennt von der Levelanzahl (Zahl der Punkte, nicht der Levels)."""
    arrays = [np.asarray(curve) for curve in curves]
    report[family]["samples_per_curve"] = [int(len(curve)) for curve in arrays]
    report[family]["finite_points_per_curve"] = [
        int(np.count_nonzero(np.isfinite(curve).all(axis=1))) for curve in arrays]
    report[family]["n_curves"] = len(curves)


def effective_sampling_count(report, family, legacy_value, *, quality=False):
    """Returns the configured sample count or the unchanged legacy count."""
    sampling = report[family]["sampling"]
    key = "quality_points" if quality else "points"
    configured = sampling[key]
    if quality:
        return configured if configured is not None else legacy_value
    return configured if sampling["mode"] == "points" else legacy_value


def validate_sampling_budget(levels, report, quality_families):
    """Reject explicit sampling whose conservative raw-row estimate exceeds MAX_POINTS."""
    estimated_total = 0
    legacy_points = {"isothermen": 82, "isochoren": 121, "isobaren": 81}
    for family in FAMILIES:
        sampling = report[family]["sampling"]
        count = len(levels[family])
        points = sampling["points"] if sampling["mode"] == "points" else None
        quality_points = sampling["quality_points"]
        quality_requested = family in quality_families and quality_points is not None
        if points is None and not quality_requested:
            continue
        if points is None:
            base_points = legacy_points[family]
        else:
            base_points = 2 * points if family == "isothermen" else points
            if family == "isobaren":
                base_points += 1
        q_points = 0
        if family in quality_families:
            q_points = quality_points or (41 if points is not None else 0)
        estimated_total += count * (base_points + q_points)
        if estimated_total > MAX_POINTS:
            raise IsolineLevelError(
                f"Abtastung der Isolinien ueberschreitet MAX_POINTS={MAX_POINTS:,} Stuetzstellen.")


def config_signature(config):
    """Kanonische, JSON-faehige Darstellung fuer Cache-Schluessel (nur Berechnungsparameter)."""
    config = normalise_isoline_config(config)
    return {family: {key: cfg[key] for key in _CONFIG_KEYS} for family, cfg in config.items()}


# Automatikbereiche fuer Diagramme ohne eigenes v-/p-Fenster (relativ zum kritischen Zustand).
V_DOMAIN_FACTORS = (0.5, 30.0)
P_DOMAIN_FACTORS = (0.1, 10.0)


def isotherm_over_volume(T, Tc, v_min, v_max, n_v, n_quality, evaluate, saturation):
    """Isotherme (T, v, x) ueber das molare Volumen: Fluessigkeit -> Nassdampf -> Dampf (T < Tc), sonst ein Ast.

    evaluate(T, v, phase) -> (T, v, x) wirft ValueError bei nicht auswertbarem Zustand (Zeile wird NaN, keine
    Bruecke); phase in {"liquid", "gas", None}. saturation(T) -> ((v_l, x_l), (v_g, x_g)) oder None.
    Der Nassdampfabschnitt ist die lineare Mischungsgerade in Q (wie die Zweiphasenflaeche).
    """
    def points(volumes, phase):
        rows = []
        for v in volumes:
            try:
                rows.append(evaluate(T, float(v), phase))
            except ValueError:
                rows.append((T, float(v), np.nan))
        return rows

    sat = saturation(T) if T < Tc else None
    if sat is None or not (v_min < sat[0][0] < sat[1][0] < v_max):
        return np.asarray(points(np.geomspace(v_min, v_max, 2 * n_v - 1), None), dtype=float)

    (v_l, x_l), (v_g, x_g) = sat
    q = np.linspace(0.0, 1.0, n_quality)[1:-1]
    liquid = points(np.geomspace(v_min, v_l, n_v)[:-1], "liquid") + [(T, v_l, x_l)]
    mix = [(T, (1.0 - qq) * v_l + qq * v_g, (1.0 - qq) * x_l + qq * x_g) for qq in q]
    vapor = [(T, v_g, x_g)] + points(np.geomspace(v_g, v_max, n_v)[1:], "gas")
    return np.asarray(liquid + mix + vapor, dtype=float)


def build_isolines(levels, report, makers, log=None, *, quality_families=("isothermen", "isobaren")):
    """Berechnet die Kurven entlang der konstanten Levels mit `makers[family](level) -> (n,3)`-Array.

    Fehlgeschlagene oder nirgends auswertbare Levels werden nachvollziehbar ausgelassen (Bericht: failed_levels,
    empty_levels); es werden keine Ersatzzustaende erfunden. Rueckgabe: {family: [Kurve, ...]}. Die Abtastpunktzahl
    je Kurve wird getrennt von der Levelanzahl protokolliert.
    """
    validate_sampling_budget(levels, report, quality_families)
    curves = {}
    for family in FAMILIES:
        kept, failed, empty, out = [], [], [], []
        for level in levels[family]:
            try:
                curve = np.asarray(makers[family](float(level)), dtype=float)
            except (ValueError, RuntimeError, ArithmeticError) as exc:
                failed.append(float(level))
                if log is not None:
                    log("%s: Level %.9g nicht berechenbar: %s", family, float(level), exc)
                continue
            if curve.ndim != 2 or curve.shape[1] != 3 or np.count_nonzero(np.isfinite(curve).all(axis=1)) < 2:
                empty.append(float(level))
                continue
            kept.append(float(level))
            out.append(curve)
        curves[family] = out
        report[family].update(computed_levels=kept, failed_levels=failed, empty_levels=empty)
        record_sampling(report, family, out)
    return curves
