"""Qt-Eingabe für Molvolumina in m³/mol mit verlustfreiem float-Roundtrip."""
import math
import re

import numpy as np
from PySide6.QtCore import Signal
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import QAbstractSpinBox


_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)(?:[eE][+-]?[0-9]+)?")
_PARTIAL_EXPONENT = re.compile(r"[+-]?(?:[0-9]+(?:[.,][0-9]*)?|[.,][0-9]+)[eE][+-]?")


def format_volume(value):
    return np.format_float_scientific(float(value), unique=True, trim="-", exp_digits=1)


def parse_volume(text):
    text = text.strip()
    if not _NUMBER.fullmatch(text):
        raise ValueError("Ungültiges Molvolumen")
    value = float(text.replace(",", "."))
    if not math.isfinite(value) or (value == 0 and re.search("[1-9]", text.lower().split("e")[0])):
        raise ValueError("Molvolumen außerhalb des darstellbaren Bereichs")
    return value


def normalize_volume_text(text):
    """Ungültige Ansichtsgrenzen für die bestehende Validierung stehen lassen."""
    try:
        return format_volume(parse_volume(text))
    except ValueError:
        return text


class ScientificVolumeSpinBox(QAbstractSpinBox):
    """Speichert den SI-float direkt, ohne feste Anzahl von Nachkommastellen."""

    valueChanged = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._minimum = self._value = 0.0
        self._maximum = 1.0
        self._step = 1.0
        self.lineEdit().textEdited.connect(self._track_edit)
        self.editingFinished.connect(self._finish_edit)
        self.setValue(0.0)

    def setRange(self, minimum, maximum):
        self._minimum, self._maximum = float(minimum), float(maximum)
        self.setValue(self._value)

    def setSingleStep(self, step):
        self._step = float(step)

    def value(self):
        return self._value

    def _store(self, value):
        if value != self._value:
            self._value = value
            self.valueChanged.emit(value)

    def setValue(self, value):
        value = max(self._minimum, min(float(value), self._maximum))
        self.lineEdit().setText(self.textFromValue(value))
        self._store(value)

    def setSpecialValueText(self, text):
        super().setSpecialValueText(text)
        self.setValue(self._value)

    def textFromValue(self, value):
        if value == self._minimum and self.specialValueText():
            return self.specialValueText()
        return format_volume(value)

    def valueFromText(self, text):
        if self.specialValueText() and text.strip().casefold() == self.specialValueText().casefold():
            return self._minimum
        return parse_volume(text)

    def validate(self, text, pos):
        state = QValidator.State
        token = text.strip()
        try:
            value = self.valueFromText(token)
        except ValueError:
            partial = (token in ("", "+", "-", ".", ",", "+.", "+,", "-.", "-,")
                       or _PARTIAL_EXPONENT.fullmatch(token)
                       or self.specialValueText().casefold().startswith(token.casefold()))
            return (state.Intermediate if partial else state.Invalid), text, pos
        valid = self._minimum <= value <= self._maximum
        return (state.Acceptable if valid else state.Intermediate), text, pos

    def fixup(self, text):
        if self.validate(text, len(text))[0] == QValidator.State.Acceptable:
            return self.textFromValue(self.valueFromText(text))
        return self.textFromValue(self._value)

    def _track_edit(self, text):
        if self.validate(text, len(text))[0] == QValidator.State.Acceptable:
            self._store(self.valueFromText(text))

    def _finish_edit(self):
        self.setValue(self.valueFromText(self.fixup(self.lineEdit().text())))

    def stepBy(self, steps):
        self._finish_edit()
        self.setValue(self._value + steps * self._step)
        self.selectAll()

    def stepEnabled(self):
        flags = self.StepEnabledFlag.StepNone
        if self._value < self._maximum:
            flags |= self.StepEnabledFlag.StepUpEnabled
        if self._value > self._minimum:
            flags |= self.StepEnabledFlag.StepDownEnabled
        return flags
