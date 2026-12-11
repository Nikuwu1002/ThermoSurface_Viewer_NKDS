"""
Datei: gui.py
Projekt: ThermoSurface
Kategorie: GUI / Hauptfenster

Beschreibung:
Stellt das zentrale PySide6-Hauptfenster mit Stoffwahl und Diagrammsteuerung bereit.

Aufgaben:
- Verwaltet Raster, Isolinien, Layer, Viewports und Berechnungsaufträge.
- Koordiniert Punktauswahl, Zustandsvergleich und f-v-T-Tangentenansicht.

Abhängigkeiten:
- Projektmodule (direkt): axes_view.py, calculation_manager.py, comparison_view.py,
  diagram_axes.py, diagram_cache.py, diagram_registry.py, diagram_workspace.py,
  fvt_slice_view.py, fvt_tangent.py, isoline_levels.py, reduced_quantities.py,
  visualization.py, zustandsflaeche.py
- Weitere Imports: Debug.py, limits.py, selection_manager.py, state_picker.py,
  state_projection.py, state_resolver.py, state_store.py, thermo_state.py,
  viewport_bounds.py, viewport_recovery.py
- Bibliotheken: CoolProp, PySide6, numpy

Verwendet von:
- Projektmodule: main.py
"""

from zustandsflaeche import HOMOGENEOUS_CHOICE, resolve_homogeneous_choice, export_homogeneous_csv
import numpy as np
import logging
from limits import MAX_POINTS, CACHE_MAX_BYTES, CACHE_WARN_BYTES, STATE_CACHE
from diagram_registry import DIAGRAMS, LAYER_LABELS
from diagram_cache import DiagramResultCache
from calculation_manager import CalculationManager, CalculationWorker, DiagramTask
from diagram_workspace import DiagramWorkspace
from diagram_viewport import prepare_surface_export_mesh, surface_export_options
from report_export import build_report_metadata, capture_viewport_png, write_report_pair
from state_store import StateStore, StateStoreConfig
from state_resolver import StateResolver
from state_picker import pick_from_viewport, PickError
from state_projection import project_state
from selection_manager import SelectionManager, FluidMismatch, NotAddable
from thermo_state import SOURCE_AXIS_UNITS, SOURCE_HEOS_HOMOGENEOUS
import diagram_axes
import reduced_quantities as rq
from reduced_quantities import ReferenceDataError
from diagram_axes import ViewportBoundsError
from isoline_levels import (IsolineLevelError, FAMILIES as ISOLINE_FAMILIES, FACTOR_DEFAULT, generate_levels,
                            normalise_family_config, resolve_levels, validate_sampling_budget, normalise_isoline_config)
from scientific_volume import ScientificVolumeSpinBox, format_volume, normalize_volume_text
from viewport_bounds import ViewportState
from viewport_recovery import FAILED, READY, can_skip_render

LOGGER = logging.getLogger("thermosurface.gui")
from math import ceil
from copy import deepcopy
from datetime import datetime
from PySide6.QtCore import Qt, Slot, QTimer, QEvent, QCoreApplication, QObject
from PySide6.QtWidgets import(  QMainWindow, 
                                QWidget, 
                                QVBoxLayout, 
                                QSplitter, 
                                QLabel,
                                QComboBox, QTabBar, QFrame, QGridLayout,
                                QCheckBox,
                                QPushButton,
                                QGroupBox,
                                QFormLayout,
                                QAbstractSpinBox, QDoubleSpinBox, QApplication,
                                QSpinBox,
                                QLineEdit,
                                QScrollArea,
                                QMessageBox,
                                QFileDialog,
                                QSizePolicy,
                                QProgressBar,
                                QListWidget,
                                QListWidgetItem,
                                QDialog,
                                QDialogButtonBox,
                                QHBoxLayout,
                                QSlider,
                                QDockWidget,)


MODE_SINGLE = "single"
MODE_MULTI = "multi"

# Isolinienfamilien in der GUI: (Familie, Titel, Einheit, Faktor GUI->SI, Nachkommastellen)
ISOLINE_GUI_FAMILIES = (
    ("isothermen", "Isothermen T", "K", 1.0, 6),
    ("isochoren", "Isochoren v", "m³/mol", 1.0, 12),
    ("isobaren", "Isobaren p", "MPa", 1e6, 6),
)
ISOLINE_STEP_DEFAULTS = {"isothermen": 20.0, "isochoren": 1e-5, "isobaren": 1.0}



class SettingsScrollArea(QScrollArea):
    def focusNextPrevChild(self, next_child):
        focus = QApplication.focusWidget()
        if (focus is not None and self.isAncestorOf(focus)
                and (not focus.isEnabled() or not focus.isVisible())):
            # Ein gesperrtes oder ausgeblendetes Feld verliert seinen Fokus an die
            # Leiste. Qt würde sonst den nächsten Tab-Stopp in den Ausschnitt scrollen.
            self.setFocus(Qt.FocusReason.OtherFocusReason)
            return True
        return super().focusNextPrevChild(next_child)


class SidebarWheelFilter(QObject):
    """Leitet Radgesten der Wertefelder an die zugehörige Seitenleiste weiter."""

    def __init__(self, scroll):
        super().__init__(scroll)
        self.viewport = scroll.viewport()
        for control_type in (QAbstractSpinBox, QComboBox, QTabBar, QSlider):
            for control in scroll.widget().findChildren(control_type):
                if control.focusPolicy() == Qt.FocusPolicy.WheelFocus:
                    control.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                control.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() != QEvent.Type.Wheel:
            return False
        # Qt verarbeitet Winkel-/Pixeldelta, Scrollphase und Systemgeschwindigkeit.
        QCoreApplication.sendEvent(self.viewport, event)
        event.accept()
        return True


class IsolineTabs(QTabBar):
    """Horizontale Auswahl mit stabilen Konfigurationswerten."""

    def __init__(self, options):
        super().__init__()
        self.setDrawBase(False)
        for label, value in options:
            self.setTabData(self.addTab(label), value)

    def currentData(self):
        return self.tabData(self.currentIndex())

    def findData(self, value):
        return next((i for i in range(self.count()) if self.tabData(i) == value), -1)


class ThermoSurfaceWindow(QMainWindow):

    def __init__(self, start_stoff, surface_cfg, raster, visu_raster, berechnen, grid_generator, debug_mode=False,
                 isoline_defaults=None, quantity_mode=rq.MODE_PHYSICAL):
        super().__init__()

        # Globale Groessendarstellung (nur Ein-/Ausgabe und Beschriftung); die Berechnung bleibt in SI.
        self._initial_quantity_mode = quantity_mode if quantity_mode in rq.MODES else rq.MODE_PHYSICAL
        rq.set_active_mode(rq.MODE_PHYSICAL)
        # Zuletzt geschriebene kanonische SI-Werte der Rasterfelder: (SI-Wert, angezeigter Feldwert) je Feld.
        self._grid_canonical = {}
        self._fvt_temperature_si = None
        self._fvt_range_si = None

        self.base_raster = deepcopy(raster)
        self.base_visu_raster = deepcopy(visu_raster)

        # TS-VP03/04: Isolinien-Vorgaben und Ansichtsbereiche je Diagrammtyp (ueberleben das Neuerzeugen von Viewports).
        self._isoline_defaults = deepcopy(isoline_defaults) if isoline_defaults else {}
        self._isoline_prefs = {}
        self._isoline_target_id = None
        self._view_prefs = {}
        self._view_edit = {}

        # Fehlende Zusatzfelder der alten config.yaml ergänzen (Fallback: linear).
        for groups in (self.base_raster, self.base_visu_raster):
            for name, cfg in groups.items():

                if name in ("isotherm_grid", "isotherm_visu", "isochore_grid", "isochore_visu"):
                    cfg.setdefault("v_spacing", "linear")
                    cfg.setdefault("v_points", 1000)

        # Druckgrenzen der p-v-T-Zweiphasenfläche (Pa); alte config.yaml ohne Grenzen: kein Beschnitt.
        self.base_visu_raster.setdefault("two_phase_visu", {}).setdefault("p_start_twophase", 1.0e3)
        self.base_visu_raster["two_phase_visu"].setdefault("p_stop_twophase", 1.0e10)

        self.confirmed_stoff = start_stoff
        self.auto_defaults = None
        self.grid_generator = grid_generator
        self.berechnen = berechnen
        self.pvt_grid_stoff = start_stoff

        self.debug_mode = debug_mode
        self._requested_ids = []

        # Berechnungsdaten bleiben ueber Moduswechsel hinweg im Cache (keine Kameradaten im Schluessel).
        self.cache = DiagramResultCache(max_bytes=CACHE_MAX_BYTES, warn_bytes=CACHE_WARN_BYTES)
        self.manager = CalculationManager(berechnen, self.cache, self)
        self.manager.progress.connect(self._update_progress)
        self.manager.finished.connect(self._batch_finished)

        # Layer-Vorgaben je Diagrammtyp; sie ueberleben das Neuerzeugen eines Viewports.
        self._layer_prefs = {}
        self._grid_prefs = {}
        self.mode = MODE_SINGLE

        # Zustandsvergleich (Implementierung B): inaktiv = keine Zustandsauswertung, kein Plattenzugriff.
        try:
            import CoolProp
            coolprop_version = CoolProp.__version__
        except Exception:
            coolprop_version = "n/a"
        self.state_store = StateStore(StateStoreConfig(**STATE_CACHE), coolprop_version=coolprop_version)
        self.resolver = StateResolver(self.state_store)
        self.selection = SelectionManager()
        self.selection.subscribe(self._on_selection_event)
        self.comparison_view = None
        self._projection_enabled = False
        self._projection_target_id = "pvt"
        self._projection_pending = False
        self._fvt_tangent_temperatures = {}
        self._fvt_tangent_result = None
        self._fvt_slice_dock = None
        self._fvt_slice_view = None
        self._fvt_isotherm_sampler = None
        self._tangent_timer = QTimer(self)
        self._tangent_timer.setSingleShot(True)
        self._tangent_timer.setInterval(130)
        self._tangent_timer.timeout.connect(self._update_fvt_tangent)

        self.setWindowTitle("ThermoSurface – 3D-Zustandsdiagramme")

        # 1. Hauptfenster aufteilen
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.controls = QWidget()
        self.viewer_container = QWidget()

        splitter.addWidget(self.controls)
        splitter.addWidget(self.viewer_container)

        # Seitenleiste soll bedienbar bleiben, der 3D-Viewport flexibel wachsen.
        self.controls.setMinimumWidth(360)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([480, 920])

        self.setCentralWidget(splitter)

        # 2. Layouts erstellen
        self.controls_layout = QVBoxLayout(self.controls)
        self.controls_layout.setContentsMargins(0, 0, 0, 0)
        self.controls_layout.setSpacing(0)
        self.viewer_layout = QVBoxLayout(self.viewer_container)

        # 3. Workspace (Viewports) vor den Steuerungselementen anlegen
        self.setup_viewer()

        # 4. Steuerungselemente erstellen
        self.setup_controls(start_stoff, surface_cfg)

        # 5. Fenstergröße festlegen
        self.resize(1400, 850)


    def setup_controls(self, start_stoff, surface_cfg):
        scroll = self.settings_scroll = SettingsScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        content = QWidget()
        panel = QVBoxLayout(content)
        panel.setContentsMargins(8, 8, 8, 8)
        panel.setSpacing(6)
        scroll.setWidget(content)
        self.controls_layout.addWidget(scroll)

        model_group = QGroupBox("Modellkonfiguration")
        model_form = QFormLayout(model_group)
        model_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        model_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        model_form.setContentsMargins(8, 7, 8, 7)
        model_form.setHorizontalSpacing(6)
        model_form.setVerticalSpacing(4)
        panel.addWidget(model_group)

        self.stoff_combo = QComboBox()
        self.stoff_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        for title, code in (
            ("Wasser", "Water"), 
            ("CO₂", "CO2"), 
            ("Methan", "Methane"),
            ("n-Propane", "n-Propane"), 
            ("Argon", "Argon"),
            ("Stickstoff", "Nitrogen"), 
            ("Ammoniak", "Ammonia"),
            ("Ethanol", "Ethanol"), 
            ("R134a - Kältemittel", "R134a"),
            ("n-Hexane", "n-Hexane")):

            self.stoff_combo.addItem(title, code)

        index = self.stoff_combo.findData(start_stoff)

        if index < 0:
            self.stoff_combo.addItem(start_stoff, start_stoff)
            index = self.stoff_combo.count() - 1

        self.stoff_combo.setCurrentIndex(index)

        # Darstellung: Einzel (Standard, bisherige Bedienung) oder Mehrfach (Checkboxen).
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Einzel", MODE_SINGLE)
        self.mode_combo.addItem("Mehrfach", MODE_MULTI)
        model_form.addRow("Darstellung:", self.mode_combo)

        model_form.addRow("Stoff (Auswahl):", self.stoff_combo)

        # Globale Groessendarstellung: physikalisch (Standard) oder reduziert; Signal erst am Ende der Initialisierung.
        self.quantity_mode_combo = QComboBox()
        self.quantity_mode_combo.addItem("Physikalische Größen", rq.MODE_PHYSICAL)
        self.quantity_mode_combo.addItem("Reduzierte Größen", rq.MODE_REDUCED)
        self.quantity_mode_combo.setToolTip(
            "Reduzierte Größen: T_r = T/Tc, p_r = p/pc, v_r = v/vc; h, s, u, f, g affin auf den kritischen Punkt "
            "normiert (1 + (a - a_c)/(Rs Tc), s: 1 + (s - s_c)/Rs). Die Berechnung bleibt unverändert in SI.")
        model_form.addRow("Größendarstellung:", self.quantity_mode_combo)
        self.confirm_button = QPushButton("Stoff festlegen")
        self.reset_button = QPushButton("Automatische Werte zurücksetzen")
        model_form.addRow(self.confirm_button)
        model_form.addRow(self.reset_button)

        self.diagram_combo = QComboBox()
        for spec in DIAGRAMS:
            self.diagram_combo.addItem(spec.label, spec.id)
        model_form.addRow("Diagrammtyp:", self.diagram_combo)

        # Mehrfachauswahl: eine Checkbox je registriertem Diagramm (mindestens eines erforderlich).
        self.diagram_checks_widget = QWidget()
        checks_layout = QVBoxLayout(self.diagram_checks_widget)
        checks_layout.setContentsMargins(0, 0, 0, 0)
        checks_layout.setSpacing(2)
        self.diagram_checks = {}
        for spec in DIAGRAMS:
            box = QCheckBox(spec.label)
            box.setChecked(spec.id == "pvt")
            box.toggled.connect(self._on_selection_changed)
            self.diagram_checks[spec.id] = box
            checks_layout.addWidget(box)
        model_form.addRow("Diagramme:", self.diagram_checks_widget)
        self._model_form = model_form
        model_form.setRowVisible(self.diagram_checks_widget, False)
        self.mode_combo.currentIndexChanged.connect(self.on_mode_changed)

        self.critical_info = QLabel("Startwerte aus config.yaml; noch nicht automatisch angepasst")
        self.critical_info.setWordWrap(True)
        model_form.addRow("Stoffdaten:", self.critical_info)
        self.confirm_button.clicked.connect(self.on_confirm_stoff)
        self.reset_button.clicked.connect(self.on_reset_auto)

        self.pvt_parameter_groups = []
        self.grid_fields = {"grid_points_creation": {}, "visu_points_creation": {}}
        surface_parameters = self.base_raster["isotherm_grid"]
        surface_group = QGroupBox("Berechnung: Zustandsfläche")
        surface_form = QFormLayout(surface_group)
        surface_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        surface_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        surface_form.setContentsMargins(8, 7, 8, 7)
        surface_form.setHorizontalSpacing(4)
        surface_form.setVerticalSpacing(3)
        self.pvt_parameter_groups.append(surface_group)
        self._surface_form = surface_form
        surface_fields = {}
        for key in ("T_start_isotherm", "T_stop_isotherm", "T_step_isotherm", "v_start_isotherm",
                    "v_stop_isotherm", "v_step_isotherm", "v_spacing", "v_points"):
            control = self._make_grid_field(key, surface_parameters[key])
            control.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            label = QLabel(self._grid_label(key))
            label.setWordWrap(True)
            surface_form.addRow(label, control)
            surface_fields[key] = control
        self._surface_fields = surface_fields
        self._surface_labels = {key: self._surface_form.labelForField(control)
                                for key, control in surface_fields.items()}
        self.grid_fields["grid_points_creation"]["isotherm_grid"] = surface_fields
        surface_fields["v_spacing"].currentIndexChanged.connect(self._update_volume_grid_controls)
        self._update_volume_grid_controls()

        layer_group = QGroupBox("Darstellungsebenen")
        layer_layout = QVBoxLayout(layer_group)
        layer_layout.setContentsMargins(8, 7, 8, 7)
        layer_layout.setSpacing(3)
        self.layer_checks = {}

        for key, label in LAYER_LABELS.items():
            checkbox = QCheckBox(label)
            self.layer_checks[key] = checkbox
            layer_layout.addWidget(checkbox)
            checkbox.toggled.connect(lambda checked, k=key: self._on_layer_toggled(k, checked))

        self.export_button = QPushButton("Homogene Flächen exportieren (CSV)")
        self.export_button.setToolTip(
            "Exportiert die vorhandenen homogenen Flächen; die source-Spalte kennzeichnet die Datenherkunft.")
        self.export_button.setEnabled(False)
        layer_layout.addWidget(self.export_button)
        self.export_button.clicked.connect(self.on_export_homogeneous)

        self.export_stl_button = QPushButton("Oberflächen als STL exportieren")
        self.export_stl_button.setToolTip(
            "Exportiert ausgewählte Flächen in den dargestellten, dimensionslosen Modellkoordinaten.")
        layer_layout.addWidget(self.export_stl_button)
        self.export_stl_button.clicked.connect(self.on_export_stl)

        self.export_report_button = QPushButton("Bericht als PNG + PDF exportieren")
        self.export_report_button.setToolTip(
            "Nimmt den aktiven 3D-Viewport auf und erstellt einen Bericht mit Berechnungs- und Ansichtsmetadaten.")
        self.export_report_button.setEnabled(False)
        layer_layout.addWidget(self.export_report_button)
        self.export_report_button.clicked.connect(self.on_export_report)

        # Checkbox für das Oberflächengitter (gilt für das aktive Diagramm)
        self.grid_checkbox = QCheckBox("Oberflächengitter anzeigen")
        self.grid_checkbox.setChecked(True)

        layer_layout.addWidget(self.grid_checkbox)

        # Signal mit Funktion verbinden
        self.grid_checkbox.toggled.connect(self.on_surface_grid_toggled)

        # Berechnungssteuerung als eigene Gruppe; derselbe Button/Callback.
        calculate_group = QGroupBox("Berechnung starten")
        calculate_layout = QVBoxLayout(calculate_group)
        calculate_layout.setContentsMargins(8, 7, 8, 7)
        self.calculate_button = QPushButton("Berechnung starten")
        calculate_layout.addWidget(self.calculate_button)

        # Sichtbarer Status und prozentualer Fortschritt unter dem Button
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat("%p %")
        self.progress_bar.setTextVisible(True)
        calculate_layout.addWidget(self.progress_bar)

        self.progress_label = QLabel("Bereit")
        self.progress_label.setWordWrap(True)
        calculate_layout.addWidget(self.progress_label)

        # Reihenfolge der Konfigurationsblöcke für Einzel- und Mehrfachansicht.
        panel.addWidget(calculate_group)
        panel.addWidget(layer_group)
        panel.addWidget(surface_group)
        panel.addWidget(self._build_view_group())
        panel.addWidget(self._build_isoline_group())
        panel.addWidget(self._build_compare_group())
        panel.addWidget(self._build_fvt_tangent_group())
        panel.addStretch()
        self._sidebar_wheel_filter = SidebarWheelFilter(scroll)
        self.calculate_button.clicked.connect(self.on_calculate_clicked)

        self.diagram_combo.currentIndexChanged.connect(self.on_diagram_changed)
        self.on_diagram_changed()
        self._refresh_fvt_tangent_panel()
        self.controls.setMinimumWidth(max(
            self.controls.minimumWidth(),
            content.minimumSizeHint().width() + scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth()))

        # Signalverbindung erst nach Aufbau aller abhaengigen Komponenten; Startmodus aus der Konfiguration.
        self.quantity_mode_combo.currentIndexChanged.connect(self.on_quantity_mode_changed)
        if self._initial_quantity_mode != rq.MODE_PHYSICAL:
            self.quantity_mode_combo.setCurrentIndex(self.quantity_mode_combo.findData(self._initial_quantity_mode))

    @staticmethod
    def _grid_label(key):
        labels = {
            "T_start_isotherm": "Temperatur von [K]",
            "T_stop_isotherm": "Temperatur bis [K]",
            "T_step_isotherm": "Temperaturabstand [K]",
            "n_isotherms": "Anzahl Isothermen",
            "T_start_isochore": "Temperatur von [K]",
            "T_stop_isochore": "Temperatur bis [K]",
            "T_start_isobare": "Temperatur von [K]",
            "T_stop_isobare": "Temperatur bis [K]",
            "T_start_sat": "Temperatur von [K]",
            "T_stop_sat": "Temperatur bis [K]",
            "T_start_spinodal": "Temperatur von [K]",
            "T_stop_spinodal": "Temperatur bis [K]",
            "v_start_isochore": "Volumen von [m³/mol]",
            "v_stop_isochore": "Volumen bis [m³/mol]",
            "v_start_isotherm": "Volumen von [m³/mol]",
            "v_stop_isotherm": "Volumen bis [m³/mol]",
            "T_step_isochore": "Temperaturabstand [K]",
            "T_step_isobare": "Temperaturabstand [K]",
            "T_step_sat": "Temperaturabstand [K]",
            "v_step_isochore": "Volumenabstand [m³/mol]",
            "v_step_isotherm": "Volumenabstand [m³/mol]",
            "p_step_isobare": "Druckabstand [Pa]",
        }
        if key in labels:
            return labels[key]
        if key == "v_spacing":
            return "Volumenraster (linear/log)"
        if key == "v_points":
            return "v-Punkte (nur log)"
        if key == "Q_points":
            return "Dampfgehalt Q: Punkte"
        if key == "p_start_twophase":
            return "Zweiphasenfläche (p-v-T): untere Druckgrenze [Pa]"
        if key == "p_stop_twophase":
            return "Zweiphasenfläche (p-v-T): obere Druckgrenze [Pa]"
        if key == "n_T":
            return "Spinodale: Temperaturpunkte"
        if key == "n_scan":
            return "Spinodale: Dichtepunkte (adaptive Suche)"
        if key == "residual_tolerance":
            return "Spinodale: interne Residualtoleranz"
        if key.startswith("v_"):
            return key + " [m³/mol]" + (" (nur linear)" if "_step_" in key else "")
        if key.startswith("T_"):
            return key + " [K]"
        if key.startswith("p_"):
            return key + " [Pa]"
        return key

    @staticmethod
    def _make_grid_field(key, value):
        if key == "v_spacing":
            field = QComboBox()
            field.addItem("Linear", "linear")
            field.addItem("Logarithmisch", "log")
            field.setCurrentIndex(field.findData(value))
            return field

        if key in ("v_points", "Q_points", "n_T", "n_scan", "n_isotherms"):
            field = QSpinBox()
            if key in ("n_T", "n_isotherms"):
                field.setRange(2, 10000)
            elif key == "n_scan":
                field.setRange(16, 10000)
            else:
                field.setRange(2, MAX_POINTS)

            field.setValue(int(value))

            return field

        field = ScientificVolumeSpinBox() if key.startswith("v_") else QDoubleSpinBox()
        if key == "residual_tolerance":
            field.setDecimals(12)
            field.setRange(1e-12, 1e-2)
            field.setSingleStep(1e-8)
        elif key.startswith("v_"):
            field.setRange(1e-12, 100000.0)
            field.setSingleStep(1e-6)
        elif key.startswith("p_"):
            field.setDecimals(3)
            field.setRange(1e-3, 1e11)
            field.setSingleStep(1e5)
        else:
            field.setDecimals(6)
            field.setRange(1e-6, 1e6)
            field.setSingleStep(0.1)
        field.setValue(float(value))

        return field

    # ------------------------------------------------------------------ Groessendarstellung (Rasterfelder)
    @staticmethod
    def _grid_key_quantity(key):
        """(Groesse, ist_Schrittweite) eines Rasterfelds; None fuer nicht umzurechnende Felder (Punktzahl, Spacing)."""
        prefix = key.split("_")[0]
        if prefix not in ("T", "v", "p") or key in ("v_spacing", "v_points"):
            return None
        return prefix, "_step_" in key

    def _display_reference(self, fluid=None):
        """Referenz des bestaetigten Stoffs im reduzierten Modus, sonst None (bisheriger physikalischer Pfad)."""
        if not rq.is_reduced():
            return None
        return rq.reference_for_fluid(fluid or self.confirmed_stoff)

    @staticmethod
    def _grid_to_display(key, value_si, reference):
        quantity, is_step = ThermoSurfaceWindow._grid_key_quantity(key)
        if is_step:
            return float(rq.convert_step_size(quantity, value_si, reference))
        return float(rq.to_reduced(quantity, value_si, reference))

    @staticmethod
    def _grid_from_display(key, value, reference):
        quantity, is_step = ThermoSurfaceWindow._grid_key_quantity(key)
        if is_step:
            return float(rq.convert_step_size(quantity, value, reference, to_reduced_values=False))
        return float(rq.from_reduced(quantity, value, reference))

    def _surface_label_text(self, key):
        text = self._grid_label(key)
        quantity = self._grid_key_quantity(key)
        if not rq.is_reduced() or quantity is None:
            return text
        if quantity[1]:
            return {"T": "Reduzierter Temperaturabstand ΔT_r [-]", "v": "Reduzierter Volumenabstand Δv_r [-]",
                    "p": "Reduzierter Druckabstand Δp_r [-]"}[quantity[0]]
        name = {"T": "Reduzierte Temperatur T_r", "v": "Reduziertes Volumen v_r", "p": "Reduzierter Druck p_r"}[quantity[0]]
        return f"{name} {'von' if '_start_' in key else 'bis'} [-]"

    def _refresh_grid_presentation(self):
        """Beschriftung und Schrittweite der Rasterfelder passend zur Groessendarstellung."""
        for key, field in self._surface_fields.items():
            quantity = self._grid_key_quantity(key)
            if quantity is None:
                continue
            reduced = rq.is_reduced()
            field.setSingleStep((0.01 if quantity[0] == "T" else 0.1) if reduced else
                                (0.1 if quantity[0] == "T" else 1e-6))
            self._surface_labels[key].setText(self._surface_label_text(key))
        self._update_volume_grid_controls()

    def _read_grids(self, fluid=None):
        raster = deepcopy(self.base_raster)
        visu_raster = deepcopy(self.base_visu_raster)
        reference = self._display_reference(fluid)
        for name, controls in self.grid_fields["grid_points_creation"].items():
            params = raster[name]
            for key, field in controls.items():
                if key == "v_spacing":
                    params[key] = field.currentData()
                    continue
                value = field.value()
                if reference is not None and self._grid_key_quantity(key) is not None:
                    # Unveraenderte Felder liefern den kanonischen SI-Wert (keine Rueckrechnung aus Anzeigerundung).
                    saved = self._grid_canonical.get(("grid_points_creation", name, key))
                    value = (saved[0] if saved is not None and value == saved[1]
                             else self._grid_from_display(key, value, reference))
                params[key] = value

        return raster, visu_raster

    def _update_volume_grid_controls(self, *_args):
        controls = getattr(self, "_surface_fields", None)
        if not controls:
            return
        logarithmic = controls["v_spacing"].currentData() == "log"
        controls["v_step_isotherm"].setEnabled(not logarithmic)
        controls["v_points"].setEnabled(logarithmic)
        label = self._surface_form.labelForField(controls["v_stop_isotherm"])
        label.setText(("Endvolumen (inklusiv)" if logarithmic else "Obere Volumengrenze (exklusiv)")
                      + (" v_r [-]" if rq.is_reduced() else " [m³/mol]"))

    def _write_grids(self, raster, visu_raster, fluid=None):
        reference = self._display_reference(fluid)
        for section, groups, source in (
                ("grid_points_creation", self.grid_fields["grid_points_creation"], raster),
                ("visu_points_creation", self.grid_fields["visu_points_creation"], visu_raster)):
            for name, controls in groups.items():
                params = source[name]
                for key, field in controls.items():
                    value = params[key]
                    if key == "v_spacing":
                        field.setCurrentIndex(field.findData(value))
                    elif reference is not None and self._grid_key_quantity(key) is not None:
                        field.setValue(self._grid_to_display(key, value, reference))
                        self._grid_canonical[(section, name, key)] = (float(value), field.value())
                    else:
                        field.setValue(value)
                        self._grid_canonical.pop((section, name, key), None)

    
    def selected_diagram_ids(self):
        """Ausgewaehlte Diagramme in Registry-Reihenfolge (Einzel: genau eines, Mehrfach: Checkboxen)."""
        if self.mode == MODE_SINGLE:
            return [self.diagram_combo.currentData()]
        return [spec.id for spec in DIAGRAMS if self.diagram_checks[spec.id].isChecked()]

    def on_confirm_stoff(self):

        stoff = self.stoff_combo.currentData()
        ids = self.selected_diagram_ids()

        # Reduzierte Darstellung: Referenzdaten des neuen Stoffs muessen vorliegen, sonst wird nichts uebernommen.
        if rq.is_reduced():
            try:
                rq.reference_for_fluid(stoff)
            except ReferenceDataError as exc:
                QMessageBox.warning(self, "Referenzdaten fehlen", str(exc))
                self.statusBar().showMessage(f"{stoff} nicht übernommen: {exc}")
                return

        # Nur p-v-T benoetigt die automatische Rasteranpassung; alle anderen Diagramme
        # erstellen ihr eigenes Raster bei Berechnungsstart.
        if "pvt" not in ids:
            # Kanonische SI-Werte mit der bisherigen Referenz lesen und fuer den neuen Stoff neu anzeigen.
            si_grids = self._read_grids() if rq.is_reduced() else None
            self.confirmed_stoff = stoff
            if si_grids is not None:
                self._write_grids(*si_grids)
                self._refresh_quantity_dependent_panels()
            self._refresh_isoline_preview()
            self.selection.clear_for_fluid_change(stoff)
            label = DIAGRAMS.get(ids[0]).confirm_label if len(ids) == 1 else "Mehrfachansicht"
            self.critical_info.setText(f"{stoff}: Stoff übernommen. " f"{label}-Raster wird beim Berechnungsstart erzeugt.")
            self.statusBar().showMessage(f"{stoff} übernommen; " f"{label}-Berechnung noch nicht gestartet.")

            return

        # p-v-T:
        # Bisherige automatische Rasteranpassung beibehalten.
        try:
            raster, visu, meta = self.grid_generator(stoff, self.base_raster, self.base_visu_raster)

        except Exception as exc:
            if self.debug_mode:
                LOGGER.exception("Automatische Stoffanpassung fehlgeschlagen")
            QMessageBox.warning(self, "Stoff konnte nicht übernommen werden", str(exc))

            return

        self.auto_defaults = deepcopy((raster, visu, meta))
        self.base_raster = deepcopy(raster)
        self.base_visu_raster = deepcopy(visu)
        self._write_grids(raster, visu, fluid=stoff)

        self.confirmed_stoff = stoff
        self.pvt_grid_stoff = stoff
        self._refresh_quantity_dependent_panels()
        self._refresh_isoline_preview()
        self.selection.clear_for_fluid_change(stoff)
        self.critical_info.setText(f"{stoff}: Tc={meta['Tc']:.3f} K, " f"pc={meta['pc']/1e6:.3f} MPa, " f"vc={meta['vc']:.8g} m³/mol, " f"Ttr={meta['Ttr']:.3f} K")

        self.statusBar().showMessage(f"Raster für {stoff} angepasst; ""Berechnung noch nicht gestartet.")

    def on_reset_auto(self):
        if "pvt" not in self.selected_diagram_ids():
            return
        
        if self.auto_defaults is None:
            # Beim ersten Zurücksetzen die aktuell bestätigte Stoffauswahl verwenden.
            current_index = self.stoff_combo.currentIndex()
            confirmed_index = self.stoff_combo.findData(self.confirmed_stoff)
            self.stoff_combo.setCurrentIndex(confirmed_index)
            self.on_confirm_stoff()
            self.stoff_combo.setCurrentIndex(current_index)
            return
        
        raster, visu, _meta = self.auto_defaults
        self.base_raster = deepcopy(raster)
        self.base_visu_raster = deepcopy(visu)
        self._write_grids(raster, visu)
        self.statusBar().showMessage("Automatische Standardwerte wiederhergestellt.")

    def get_settings(self):
        raster, visu_raster = self._read_grids()
        ids = self.selected_diagram_ids()
        viewport = self.workspace.active
        layers = viewport.effective_layers() if viewport is not None else {}
        return {
            "stoff": self.confirmed_stoff,
            "diagram_type": ids[0] if ids else None,
            "diagram_types": ids,
            "raster": raster,
            "visu_raster": visu_raster,
            "layers": layers,}

    def on_calculate_clicked(self):

        # Keine parallelen Berechnungen
        if self.manager.is_running:
            return

        # Mehrfachansicht braucht mindestens ein angekreuztes Diagramm
        if not self.selected_diagram_ids():
            QMessageBox.warning(self, "Kein Diagramm ausgewählt", "Bitte mindestens ein Diagramm ankreuzen.")
            self.statusBar().showMessage("Berechnung abgewiesen: kein Diagramm ausgewählt.")
            return

        # Stoff muss zuerst bestätigt werden
        if self.stoff_combo.currentData() != self.confirmed_stoff:

            QMessageBox.warning(self, "Stoffauswahl nicht bestätigt", "Bitte zuerst 'Stoff festlegen' wählen.")
            return

        settings = self.get_settings()
        ids = settings["diagram_types"]

        # Verhindert die Verwendung eines p-v-T-Rasters,
        # das noch zu einem zuvor bestätigten Stoff gehört.
        if ("pvt" in ids and self.pvt_grid_stoff != self.confirmed_stoff):
            QMessageBox.warning(self, "p-v-T-Raster aktualisieren","Bitte zuerst 'Stoff festlegen' wählen, ""damit die p-v-T-Raster angepasst werden.")
            return

        stoff, raster, visu_raster = self.prepare_calculation(settings)

        isolines, isoline_error = self._validate_isolines(ids)
        if isoline_error:
            QMessageBox.warning(self, "Ungültige Isolinienvorgabe", isoline_error)
            self.statusBar().showMessage(f"Berechnung abgewiesen: {isoline_error}")
            return

        # Auswahl der gestarteten Berechnung festhalten; sie darf waehrend des QThread-Laufs nicht wechseln.
        self._requested_ids = list(ids)
        tasks = [DiagramTask(diagram_id, stoff, deepcopy(raster), deepcopy(visu_raster),
                             isolines=deepcopy(isolines[diagram_id]) if diagram_id in self._isoline_prefs else None)
                 for diagram_id in ids]
        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Berechnung wird vorbereitet ...")
        self.statusBar().showMessage(f"Berechne {', '.join(ids)} für {stoff} ...")
        if not self.manager.start(tasks):
            self._set_busy(False)

    def _set_busy(self, busy):
        for widget in (self.calculate_button, self.confirm_button, self.stoff_combo,
                       self.diagram_combo, self.mode_combo, self.diagram_checks_widget,
                       self.quantity_mode_combo):
            widget.setEnabled(not busy)
        self.reset_button.setEnabled(not busy and "pvt" in self.selected_diagram_ids())

    @Slot(int, str)
    def _update_progress(self, percent, phase):
        self.progress_bar.setValue(int(percent))
        self.progress_label.setText(phase)
        self.statusBar().showMessage(phase)

    # ------------------------------------------------------------------ Ergebnisverarbeitung
    @Slot(object)
    def _batch_finished(self, batch):
        """Alle Diagramme der Warteschlange sind fertig: Ansicht aufbauen, Fehler je Diagramm melden."""
        self._set_busy(False)
        self.progress_bar.setValue(96)
        self.progress_label.setText("Erstelle 3D-Visualisierung ...")
        self.statusBar().showMessage("Erstelle 3D-Visualisierung ...")

        errors = [(o.task.label, o.error) for o in batch.failed]
        viewports = self._display_outcomes(batch.succeeded, errors)

        status_parts = []
        info_failed = {label for label, _ in errors}
        for outcome in batch.succeeded:
            if outcome.task.label in info_failed or outcome.task.diagram_id not in viewports:
                continue
            status = f"{outcome.task.diagram_id} abgeschlossen: {self.confirmed_stoff}"
            if outcome.from_cache:
                status += " (aus Cache)"
            report = outcome.daten.get("isoline_report") if isinstance(outcome.daten, dict) else None
            if report:
                status += " | Isolinien T/v/p: " + "/".join(str(report[f]["n_levels"]) for f in ISOLINE_FAMILIES)
            if outcome.task.diagram_id == "pvt":
                status, tooltips, progress_text = self._pvt_report(outcome.daten, status)
                viewports["pvt"].tooltips = tooltips
                if progress_text:
                    self.progress_label.setText(progress_text)
            status_parts.append(status)

        if self.cache.warnings:
            status_parts.append(self.cache.warnings[-1])
            self.cache.warnings.clear()
        if self.cache.evictions:
            status_parts.append(f"{len(self.cache.evictions)} ältere Ergebnis(se) aus dem Cache verdrängt (werden bei Bedarf neu berechnet)")
            self.cache.evictions.clear()

        if errors:
            self.progress_label.setText("Teilweise fehlgeschlagen: " + ", ".join(label for label, _ in errors))
            self._report_errors(errors, shown=len(viewports))
        elif viewports:
            self.progress_bar.setValue(100)
            if not self.progress_label.text().startswith("Druckachse"):
                self.progress_label.setText("Berechnung und Darstellung abgeschlossen")
        if self._projection_enabled:
            target_viewport = self.workspace.viewports.get(self._projection_target_id)
            if target_viewport is not None and target_viewport.has_result:
                self.workspace.set_active(target_viewport)
        self._refresh_layer_panel()
        self._refresh_view_panel()
        self._refresh_isoline_panel()
        self._refresh_fvt_tangent_panel()
        self._sync_markers()
        self.on_diagram_changed(preserve_status=True)
        if status_parts:
            self.statusBar().showMessage(" | ".join(status_parts))
        elif errors:
            self.statusBar().showMessage("Fehler")
        if self._projection_enabled and self._projection_pending:
            self._projection_pending = False
            QTimer.singleShot(0, self._ensure_projection_target)

    def _report_errors(self, errors, shown):
        lines = "\n".join(f"• {label}: {message}" for label, message in errors)
        if self.mode == MODE_SINGLE or shown == 0:
            QMessageBox.critical(self, "Berechnung fehlgeschlagen", lines)
        else:
            QMessageBox.warning(self, "Diagramme übersprungen",
                                "Folgende Diagramme konnten nicht erstellt werden und wurden übersprungen; "
                                "alle anderen sind verfügbar:\n" + lines)

    def _display_outcomes(self, outcomes, errors):
        """Zeigt erfolgreiche Ergebnisse im Workspace; Renderfehler werden wie Rechenfehler isoliert."""
        if not outcomes:
            return {}

        # Layer-/Gittereinstellungen aller bestehenden Viewports sichern (je Diagrammtyp).
        self._remember_viewport_state()
        viewports, created = self.workspace.ensure([o.task.diagram_id for o in outcomes])
        for diagram_id in created:
            viewport = viewports[diagram_id]
            viewport.set_layer_state(self._layer_prefs.get(diagram_id, {}))
            viewport.grid_on = self._grid_prefs.get(diagram_id, True)
            viewport.tooltips = {}
            # Neu gebildete Viewports desselben Typs uebernehmen den gespeicherten Ansichtsbereich.
            if diagram_id in self._view_prefs:
                viewport.view_state = self._view_prefs[diagram_id].copy()

        for outcome in outcomes:
            diagram_id = outcome.task.diagram_id
            viewport = viewports[diagram_id]
            if can_skip_render(viewport.has_result, viewport.result_key, outcome.key, viewport.render_state):
                LOGGER.debug("event=render_cache_skip diagram=%s viewport=%x key=%s",
                             diagram_id, id(viewport), outcome.key)
                continue
            if viewport.result_key == outcome.key and viewport.render_state == FAILED:
                viewport = self.workspace.replace_viewport(diagram_id)
                viewports[diagram_id] = viewport
            try:
                viewport.show_result(outcome.daten, outcome.key)
                self._after_render(viewport, outcome)
            except Exception as exc:
                LOGGER.exception("Visualisierung %s fehlgeschlagen", diagram_id)
                errors.append((outcome.task.label, f"Darstellung fehlgeschlagen: {exc}"))
                self.workspace.ensure([i for i in viewports if i != diagram_id])
                viewports = dict(self.workspace.viewports)
        return viewports

    def _after_render(self, viewport, outcome):
        viewport.info_text = viewport.spec.info_text(outcome.daten, self.confirmed_stoff)
        if self.debug_mode and viewport.diagram_id == "pvt":
            from Debug import diagnose_visualisierung
            from visualization import to_xyz

            daten = outcome.daten
            diagnose_visualisierung(
                daten, viewport.actors,
                lambda points, critical: to_xyz(points, critical, daten.get("pressure_axis", "log")))

    def _remember_viewport_state(self):
        for viewport in self.workspace.ordered():
            self._layer_prefs[viewport.diagram_id] = dict(viewport.layer_state)
            self._grid_prefs[viewport.diagram_id] = viewport.grid_on
            self._view_prefs[viewport.diagram_id] = viewport.view_state.copy()

    def _pvt_report(self, daten, status):
        """AP3-Statusmeldungen und Tooltips fuer p-v-T; Rueckgabe (status, tooltips, progress_text)."""
        tooltips = {}
        progress_text = None
        if isinstance(daten, dict):
            # AP3: Unvollstaendige oder nicht gepruefte Spinodalen nicht als
            # uneingeschraenkt validiert in der GUI praesentieren.
            checks = daten.get("spinodal_validation", {})
            incomplete = [branch for branch in ("liquid", "vapor")
                          if not checks.get(branch, {}).get("complete", False)]
            message = ("" if incomplete else
                       "AP3: beide Spinodalaeste innerhalb der Kriterien validiert")
            solver = daten.get("spinodal_solver", {})
            if solver:
                details = solver.get("temperature", {})
                message += (f"{' | ' if message else ''}"
                            f"Dampfquelle: {solver.get('selected', 'legacy')}, "
                            f"neue HEOS-Punkte: {details.get('valid_points', 0)}/"
                            f"{details.get('requested_points', 0)}, "
                            f"Abdeckung: {details.get('success_fraction', 0):.1%}")
                if solver.get("fallback_reason"):
                    message += " | " + solver["fallback_reason"]
            tooltips["spinodale"] = message
            # Neue homogene Bereiche haben eine unabhaengige Verfuegbarkeitsdiagnose.
            homogeneous = daten.get("homogeneous_validation", {})
            reports = homogeneous.get("surfaces", {})
            for key in ("metastable_liquid_surface", "metastable_vapor_surface", "unstable_surface"):
                info = reports.get(key, {})
                valid_rows = int(info.get("valid_rows", 0))
                partial_rows = int(info.get("partial_rows", 0))
                missing_rows = len(info.get("missing_rows", []))
                triangles = int(info.get("candidate_triangles", 0))
                cov = info.get("coverage") or {}
                cov_value = cov.get("coverage")
                gaps = len(info.get("gap_rows", {}))
                extra = ""
                if cov_value is not None:
                    extra += f" Zellabdeckung (auswertbar): {cov_value:.1%}."
                if gaps:
                    extra += (f" {gaps} T-Zeilen mit EOS-Artefakt-Luecke (zusaetzliche Extrema "
                              f"zwischen den Spinodalen) - dort nur spinodalnahe Aeste.")
                tooltips[key] = (
                    f"Homogene EOS: {valid_rows} vollstaendige, "
                    f"{partial_rows} teilweise gueltige, {missing_rows} fehlende T-Zeilen. "
                    f"{triangles} potentiell sichtbare Dreiecke. "
                    f"p-Achse: {daten.get('pressure_axis', 'log')}." + extra)
            if homogeneous.get("error"):
                status += " | Homogene Flaechen: " + homogeneous["error"]
            elif homogeneous.get("enabled") and not homogeneous.get("available"):
                status += " | Homogene Flaechen: keine renderbaren Dreiecke"
            elif homogeneous.get("enabled"):
                partial = [k for k in ("metastable_liquid_surface", "metastable_vapor_surface")
                           if reports.get(k, {}).get("missing_rows")]
                if partial:
                    status += " | Homogene HEOS-Flaechen unvollstaendig: " + ", ".join(partial)
            replacement = daten.get("replacement_status", {})
            sub_info = replacement.get("rows", {})
            tooltips["replacement_surface"] = (
                "MODELL-/ERSATZFLAECHE, keine EOS-Auswertung: kubische Hermite-Verbindung "
                "p(s)=p_L+(p_V-p_L)(3s^2-2s^3) zwischen den HEOS-Spinodalpunkten jeder Isotherme "
                "(Randpunkte = unveraenderte HEOS-Werte). Keine Fundamentalgleichung, keine abgeleiteten "
                f"Groessen. Zeilen: {sub_info}")
            if replacement.get("notice"):
                status += " | " + replacement["notice"]
            if daten.get("pressure_axis_notice"):
                status += " | " + daten["pressure_axis_notice"]
                progress_text = "Druckachse automatisch auf 'symlog' umgestellt (p <= 0)"
        return status, tooltips, progress_text

    # ------------------------------------------------------------------ Viewer / Lebenszyklus
    def setup_viewer(self):
        self.viewer_layout.setContentsMargins(0, 0, 0, 0)
        self.workspace = DiagramWorkspace(self.viewer_container)
        self.workspace.set_single_mode(True)
        self.workspace.active_changed.connect(self._on_active_changed)
        self.workspace.status_message.connect(lambda text: self.statusBar().showMessage(text))
        self.workspace.point_clicked.connect(self._on_point_clicked)
        self.viewer_layout.addWidget(self.workspace)

    def closeEvent(self, event):
        if self.manager.is_running:
            event.ignore()
            QMessageBox.information(self, "Berechnung läuft", "Bitte auf den Abschluss der Berechnung warten, bevor das Fenster geschlossen wird.")

            return

        self.manager.shutdown()
        self._tangent_timer.stop()
        if self._fvt_isotherm_sampler is not None:
            self._fvt_isotherm_sampler.shutdown()
        if self.comparison_view is not None:
            self.comparison_view.dispose()
            self.comparison_view = None
        self.state_store.flush()   # nur wirksam, wenn der Datei-Cache aktiviert ist
        self.workspace.close_all()
        super().closeEvent(event)

    # ------------------------------------------------------------------ Groessendarstellung (physikalisch | reduziert)
    def _revert_quantity_mode(self, message):
        self.quantity_mode_combo.blockSignals(True)
        self.quantity_mode_combo.setCurrentIndex(self.quantity_mode_combo.findData(rq.active_mode()))
        self.quantity_mode_combo.blockSignals(False)
        self.statusBar().showMessage(message)

    def _refresh_quantity_dependent_panels(self, force=False):
        """Beschriftungen und Anzeigewerte der Eingabepanels; ausserhalb des reduzierten Modus nur auf Anforderung."""
        if not (force or rq.is_reduced()) or not hasattr(self, "workspace"):
            return
        self._refresh_grid_presentation()
        self._refresh_isoline_panel()
        self._refresh_view_panel()
        self._refresh_fvt_tangent_panel()

    def on_quantity_mode_changed(self, _index=None):
        """Globale Umschaltung; rechnet nur Ein-/Ausgabe um, ohne Neuberechnung oder Cache-Eingriff."""
        new_mode = self.quantity_mode_combo.currentData()
        if new_mode == rq.active_mode():
            return
        if self.manager.is_running:
            self._revert_quantity_mode("Größendarstellung kann während einer Berechnung nicht gewechselt werden.")
            return
        if new_mode == rq.MODE_REDUCED:
            try:
                rq.reference_for_fluid(self.confirmed_stoff)
                for viewport in self.workspace.ordered():
                    if viewport.has_result:
                        rq.register_display_reference(
                            viewport.diagram_id, viewport.daten,
                            viewport.result_key.fluid if viewport.result_key is not None else None,
                            only_if_missing=True)
                        rq.display_reference(viewport.diagram_id, viewport.daten)
            except ReferenceDataError as exc:
                QMessageBox.warning(self, "Reduzierte Größen nicht verfügbar", str(exc))
                self._revert_quantity_mode(f"Reduzierte Größen abgelehnt: {exc}")
                return

        # Kanonische SI-Werte unter dem bisherigen Modus lesen, danach im neuen Modus anzeigen.
        si_grids = self._read_grids()
        rq.set_active_mode(new_mode)
        self._write_grids(*si_grids)
        self._refresh_grid_presentation()
        self._refresh_isoline_panel()
        for viewport in self.workspace.ordered():
            viewport.refresh_quantity_display(render=True)
        self._refresh_view_panel()
        self._refresh_fvt_tangent_panel(reschedule=False)
        self._refresh_fvt_slice()
        self._refresh_compare_list()
        if self.comparison_view is not None:
            self.comparison_view.refresh_quantity_labels()
        text = ("Größendarstellung: reduzierte Größen (nur Ein- und Ausgabe; die Berechnung bleibt in SI)."
                if new_mode == rq.MODE_REDUCED else "Größendarstellung: physikalische Größen.")
        self.statusBar().showMessage(text)

    # ------------------------------------------------------------------ Modus / Auswahl
    def on_mode_changed(self, _index=None):
        """Einzel <-> Mehrfach: Ansicht zuruecksetzen, Berechnungsdaten bleiben im Cache."""
        self.mode = self.mode_combo.currentData()
        single = self.mode == MODE_SINGLE
        self._model_form.setRowVisible(self.diagram_combo, single)
        self._model_form.setRowVisible(self.diagram_checks_widget, not single)
        self._remember_viewport_state()
        self.workspace.clear()
        self.workspace.set_single_mode(single)
        self.on_diagram_changed()
        self._refresh_layer_panel()
        self._refresh_view_panel()
        self._refresh_isoline_panel()
        self._refresh_fvt_tangent_panel()

    def _on_selection_changed(self, _checked=None):
        self.on_diagram_changed()
        if self.workspace.active is None:
            self._refresh_layer_panel()
        self._refresh_isoline_panel()

    # ------------------------------------------------------------------ Layer-Panel (aktives Diagramm)
    def _on_active_changed(self, _viewport):
        self._refresh_layer_panel()
        self._refresh_view_panel()
        self._refresh_isoline_panel()
        self._refresh_fvt_tangent_panel()

    def _refresh_layer_panel(self):
        viewport = self.workspace.active
        if viewport is not None:
            spec = viewport.spec
            state = viewport.layer_state
            grid_on = viewport.grid_on
            available = viewport.available_layers()
            tooltips = getattr(viewport, "tooltips", {})
            self.critical_info.setText(getattr(viewport, "info_text", "") or self.critical_info.text())
        else:
            ids = self.selected_diagram_ids()
            spec = DIAGRAMS.get(ids[0]) if ids else None
            state = self._layer_prefs.get(spec.id, spec.initial_layer_state()) if spec else {}
            grid_on = self._grid_prefs.get(spec.id, True) if spec else True
            available = {}
            tooltips = {}

        for key, checkbox in self.layer_checks.items():
            usable = bool(available.get(key, False))
            definition = spec.isolines.get(key) if spec is not None else None
            checkbox.blockSignals(True)
            checkbox.setVisible(spec is not None and key in spec.layers)
            checkbox.setEnabled(usable)
            checkbox.setChecked(bool(state.get(key, False)) and (usable or viewport is None))
            checkbox.setText(definition["label"] if definition else LAYER_LABELS[key])
            if definition:
                tip = f"{definition['quantity']} = konstant [{definition['unit']}]."
                if not usable:
                    tip += " Für dieses Diagramm ist diese Isolinie nicht berechnet."
            else:
                tip = tooltips.get(key, "")
            checkbox.setToolTip(tip)
            checkbox.blockSignals(False)

        self.grid_checkbox.blockSignals(True)
        self.grid_checkbox.setChecked(grid_on)
        self.grid_checkbox.setEnabled(viewport is not None)
        self.grid_checkbox.blockSignals(False)
        self.export_button.setEnabled(viewport is not None and viewport.diagram_id == "pvt" and viewport.has_result)
        self.export_stl_button.setEnabled(
            viewport is not None and viewport.has_result and viewport.render_state == READY)
        self.export_report_button.setEnabled(
            viewport is not None and viewport.has_result and viewport.render_state == READY
            and viewport.result_key is not None and isinstance(viewport.daten.get("_calculation_snapshot"), dict))

    def _on_layer_toggled(self, key, checked):
        viewport = self.workspace.active
        if viewport is None:
            return

        # HEOS-Rohfortsetzung und Ersatzflaeche nie gleichzeitig: zuletzt eingeschaltete gewinnt.
        if key in HOMOGENEOUS_CHOICE:
            states = {k: self.layer_checks[k].isChecked() for k in HOMOGENEOUS_CHOICE}
            for other, value in resolve_homogeneous_choice(states, key).items():
                box = self.layer_checks[other]
                if box.isChecked() != value:
                    box.blockSignals(True)
                    box.setChecked(value)
                    box.blockSignals(False)

        available = viewport.available_layers()
        viewport.set_layer_state({k: box.isChecked() for k, box in self.layer_checks.items() if available.get(k)})
        viewport.apply_layers()
        if self._projection_enabled and viewport.diagram_id == self._projection_target_id:
            self._sync_markers()

    # ------------------------------------------------------------------ Ansichtsbereich (TS-VP04)
    def _build_view_group(self):
        group = QGroupBox("Ansichtsbereich (nur Darstellung)")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(4)
        self.view_group = group

        self.view_check = QCheckBox("Ansichtsbereich manuell begrenzen")
        self.view_check.setToolTip("Begrenzt nur die gerenderte Darstellung des aktiven Diagramms; es wird nichts neu "
                                   "berechnet. Wirksam erst nach 'Ansicht anwenden'.")
        layout.addWidget(self.view_check)

        form = QFormLayout()
        form.setHorizontalSpacing(4)
        form.setVerticalSpacing(3)
        self.view_fields = []
        self.view_labels = []
        for index in range(6):
            edit = QLineEdit()
            edit.editingFinished.connect(lambda field=edit: self._normalize_view_volume(field))
            edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            label = QLabel("")
            label.setWordWrap(True)
            form.addRow(label, edit)
            self.view_fields.append(edit)
            self.view_labels.append(label)
        layout.addLayout(form)

        row = QHBoxLayout()
        self.view_apply_button = QPushButton("Ansicht anwenden")
        self.view_reset_button = QPushButton("Zurücksetzen")
        row.addWidget(self.view_apply_button)
        row.addWidget(self.view_reset_button)
        layout.addLayout(row)
        self.view_camera_button = QPushButton("Standardkamera")
        self.view_camera_button.setToolTip("Stellt die Standardkamera des Renderers wieder her (Ansichtsbereich bleibt).")
        layout.addWidget(self.view_camera_button)
        self.view_rebuild_button = QPushButton("Darstellung neu aufbauen")
        self.view_rebuild_button.setToolTip(
            "Erstellt nur den Renderer des aktiven Diagramms neu; Berechnungsdaten werden wiederverwendet.")
        layout.addWidget(self.view_rebuild_button)
        self.view_message = QLabel("")
        self.view_message.setWordWrap(True)
        self.view_message.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.view_message)

        self.view_check.toggled.connect(self.on_view_check_toggled)
        self.view_apply_button.clicked.connect(self.on_view_apply)
        self.view_reset_button.clicked.connect(self.on_view_reset)
        self.view_camera_button.clicked.connect(self.on_view_default_camera)
        self.view_rebuild_button.clicked.connect(self.on_view_rebuild)
        self._refresh_view_panel()
        return group

    @staticmethod
    def _format_field(value):
        return f"{value:.6g}"

    def _refresh_view_panel(self):
        """Beschriftungen, Werte und Aktivierung aus dem aktiven Viewport (ein Zustand je Diagramm)."""
        viewport = self.workspace.active if hasattr(self, "workspace") else None
        usable = viewport is not None and viewport.has_result
        diagram_id = viewport.diagram_id if viewport is not None else None
        specs = diagram_axes.axes_for(diagram_id) if diagram_id else None
        reduced = rq.is_reduced()
        for index, (label, edit) in enumerate(zip(self.view_labels, self.view_fields)):
            edit.setProperty("molarVolume", bool(specs and specs[index // 2].key == "v") and not reduced)
            if specs is None:
                label.setText("–")
            else:
                spec = specs[index // 2]
                letter = diagram_axes.AXIS_LETTERS[index // 2]
                label.setText(f"{letter}: {diagram_axes.axis_label(spec)} {'von' if index % 2 == 0 else 'bis'} "
                              f"[{diagram_axes.axis_unit(spec)}]")

        state = viewport.view_state if viewport is not None else None
        editing = bool(usable and (state.enabled or self._view_edit.get(diagram_id, False)))
        self.view_check.blockSignals(True)
        self.view_check.setChecked(editing)
        self.view_check.blockSignals(False)
        self.view_check.setEnabled(usable)
        texts = None
        if usable:
            texts = state.display_fields(viewport.daten) or self._suggest_view_fields(viewport)
        for index, edit in enumerate(self.view_fields):
            text = texts[index] if texts else ""
            edit.setText(normalize_volume_text(text) if edit.property("molarVolume") else text)
            edit.setEnabled(editing)
        self.view_apply_button.setEnabled(editing)
        self.view_reset_button.setEnabled(usable and (state.enabled or state.user_defined))
        self.view_camera_button.setEnabled(usable)
        self.view_rebuild_button.setEnabled(usable)
        self.view_group.setEnabled(True)
        self.view_message.setStyleSheet("")
        if not usable:
            self.view_message.setText("Zuerst eine Berechnung starten, dann kann der Ansichtsbereich begrenzt werden.")
        elif state.enabled:
            self.view_message.setText("Manuelle Begrenzung aktiv (nur Darstellung, keine Neuberechnung).")
        else:
            self.view_message.setText("")

    @staticmethod
    def _normalize_view_volume(edit):
        if edit.property("molarVolume"):
            edit.setText(normalize_volume_text(edit.text()))

    def _suggest_view_fields(self, viewport):
        """Vorschlag: aktuelle automatische Grenzen in physikalischen Anzeigeeinheiten (noch nicht angewendet)."""
        from axes_view import auto_bounds
        box = viewport.automatic_bounds
        if box is None:
            box = auto_bounds(viewport.diagram_id, viewport.actors)
        if box is None:
            return None
        try:
            bounds = diagram_axes.display_bounds_to_physical(viewport.diagram_id, viewport.daten, box)
        except Exception:
            return None
        reduced = rq.is_reduced()
        return [format_volume(x) if spec.key == "v" and not reduced else self._format_field(x)
                for spec, pair in zip(diagram_axes.axes_for(viewport.diagram_id), bounds) for x in pair]

    def _store_view_state(self, viewport):
        self._view_prefs[viewport.diagram_id] = viewport.view_state.copy()

    def on_view_check_toggled(self, checked):
        viewport = self.workspace.active
        if viewport is None or not viewport.has_result:
            return
        self._view_edit[viewport.diagram_id] = bool(checked)
        if not checked and viewport.view_state.enabled:
            viewport.reset_manual_view()
            self._store_view_state(viewport)
            if self._projection_enabled and viewport.diagram_id == self._projection_target_id:
                self._sync_markers()
        self._refresh_view_panel()

    def on_view_apply(self):
        viewport = self.workspace.active
        if viewport is None or not viewport.has_result:
            return
        try:
            for edit in self.view_fields:
                self._normalize_view_volume(edit)
            stats = viewport.apply_manual_view([edit.text() for edit in self.view_fields])
        except ViewportBoundsError as exc:
            # Der zuletzt gueltige Ausschnitt bleibt erhalten; nichts wird veraendert.
            self.view_message.setStyleSheet("color: #b00020;")
            self.view_message.setText(str(exc))
            self.statusBar().showMessage(f"Ansichtsbereich nicht angewendet: {exc}")
            return
        self._view_edit[viewport.diagram_id] = True
        self._store_view_state(viewport)
        if self._projection_enabled and viewport.diagram_id == self._projection_target_id:
            self._sync_markers()
        self._refresh_view_panel()
        text = "Ansichtsbereich angewendet (nur Darstellung, keine Neuberechnung)."
        if stats is not None and stats["empty"] == stats["actors"]:
            text += " Der Ausschnitt enthält keine Geometrie; Rahmen und Achsen bleiben sichtbar."
        self.view_message.setText(text)
        self.statusBar().showMessage(text)

    def on_view_reset(self):
        viewport = self.workspace.active
        if viewport is None or not viewport.has_result:
            return
        viewport.reset_manual_view(clear_state=True)
        self._view_edit[viewport.diagram_id] = False
        self._store_view_state(viewport)
        if self._projection_enabled and viewport.diagram_id == self._projection_target_id:
            self._sync_markers()
        self._refresh_view_panel()
        if viewport.automatic_bounds is None:
            text = "Zurückgesetzt; keine gültigen automatischen Grenzen verfügbar (keine endliche Geometrie sichtbar)."
        else:
            text = "Zurückgesetzt: vollständige Originaldarstellung mit automatischen Grenzen."
        self.view_message.setText(text)
        self.statusBar().showMessage("Ansichtsbereich zurückgesetzt." if viewport.automatic_bounds is not None else text)

    def on_view_default_camera(self):
        viewport = self.workspace.active
        if viewport is not None and viewport.has_result:
            viewport.restore_default_camera()

    def on_view_rebuild(self):
        viewport = self.workspace.active
        if viewport is None or not viewport.has_result:
            return
        diagram_id = viewport.diagram_id
        data, key = viewport.daten, viewport.result_key
        LOGGER.debug("event=manual_viewport_rebuild diagram=%s viewport=%x key=%s",
                     diagram_id, id(viewport), key)
        replacement = self.workspace.replace_viewport(diagram_id)
        if replacement is None:
            self.statusBar().showMessage(f"{diagram_id}: Viewport konnte nicht ersetzt werden.")
            return
        try:
            replacement.show_result(data, key)
        except Exception as exc:
            LOGGER.exception("Manueller Viewport-Neuaufbau fuer %s fehlgeschlagen", diagram_id)
            self.statusBar().showMessage(f"Darstellung konnte nicht neu aufgebaut werden: {exc}")
            return
        fluid = key.fluid if key is not None else self.confirmed_stoff
        replacement.info_text = replacement.spec.info_text(data, fluid)
        self._sync_markers()
        self._refresh_layer_panel()
        self._refresh_view_panel()
        self._refresh_isoline_panel()
        self._refresh_fvt_tangent_panel()
        self.statusBar().showMessage(f"{DIAGRAMS.get(diagram_id).label}: Darstellung aus vorhandenen Daten neu aufgebaut.")

    # ------------------------------------------------------------------ Isolinien (TS-VP03)
    def _build_isoline_group(self):
        group = QGroupBox("Isolinien – Linienwerte und Auflösung")
        form = QFormLayout(group)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setContentsMargins(8, 7, 8, 7)
        form.setHorizontalSpacing(4)
        form.setVerticalSpacing(3)
        self.isoline_form = form
        self.isoline_group = group
        self.isoline_fields = {}

        self.isoline_diagram_label = QLabel()
        form.addRow(self.isoline_diagram_label)
        self.family_tabs = IsolineTabs([(f.capitalize(), f) for f, *_ in ISOLINE_GUI_FAMILIES])
        self.family_tabs.setAccessibleName("Isolinienfamilie")
        form.addRow(self.family_tabs)
        self.isoline_pages = {}
        self.isoline_rows = {}
        self.isoline_sampling_labels = {}
        self.isoline_quality_labels = {}
        for family, _title, unit, _to_si, decimals in ISOLINE_GUI_FAMILIES:
            page = QWidget()
            layout = QGridLayout(page)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setColumnStretch(0, 1)
            layout.setColumnStretch(1, 1)
            self.isoline_pages[family] = page
            form.addRow(page)
            fields = {}
            self.isoline_rows[family] = {}
            layout.addWidget(QLabel("Verteilung der Linienwerte"), 0, 0, 1, 2)
            mode = IsolineTabs([("Linear", "linear"), ("Geometrisch", "geometric")])
            mode.setAccessibleName("Verteilung der Linienwerte")
            layout.addWidget(mode, 1, 0, 1, 2)
            mode.currentChanged.connect(self._on_isoline_field_changed)
            fields["mode"] = mode
            for key, text in (("start", f"Startwert [{unit}]"), ("stop", f"Endwert [{unit}]"),
                              ("factor", "Progressionsfaktor [–]"), ("step", f"Schrittweite [{unit}]")):
                is_volume = family == "isochoren" and key != "factor"
                spin = ScientificVolumeSpinBox() if is_volume else QDoubleSpinBox()
                spin.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                if key == "factor":
                    spin.setDecimals(4)
                    spin.setRange(1.0001, 1000.0)
                    spin.setSingleStep(0.01)
                    spin.setValue(FACTOR_DEFAULT)
                else:
                    if not is_volume:
                        spin.setDecimals(decimals)
                    spin.setRange(0.0, 1e12)
                    if key in ("start", "stop"):
                        spin.setSpecialValueText("Auto")
                        spin.setToolTip("Auto übernimmt die stoffabhängige Diagrammgrenze.")
                    spin.setSingleStep({"isothermen": 10.0, "isochoren": 1e-5, "isobaren": 1.0}[family])
                if key == "step":
                    spin.setRange(10.0 ** -decimals, 1e12)
                    spin.setSingleStep(ISOLINE_STEP_DEFAULTS[family])
                    spin.setValue(ISOLINE_STEP_DEFAULTS[family])
                spin.valueChanged.connect(self._on_isoline_field_changed)
                label = QLabel(text)
                label.setWordWrap(True)
                label.setBuddy(spin)
                bounds = key in ("start", "stop")
                row = 2 if bounds else 4
                col = int(key == "stop")
                width = 1 if bounds else 2
                spin.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
                layout.addWidget(label, row, col, 1, width)
                layout.addWidget(spin, row + 1, col, 1, width)
                self.isoline_rows[family][key] = label
                fields[key] = spin

            divider = QFrame()
            divider.setFrameShape(QFrame.Shape.HLine)
            layout.addWidget(divider, 6, 0, 1, 2)
            layout.addWidget(QLabel("Auflösung der einzelnen Isolinien"), 7, 0, 1, 2)
            sampling_mode = QComboBox()
            sampling_mode.addItem("Standardauflösung", "legacy")
            sampling_mode.addItem("Benutzerdefiniert", "points")
            sampling_mode.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            sampling_mode.currentIndexChanged.connect(self._on_isoline_field_changed)
            layout.addWidget(QLabel("Kurvenabtastung"), 8, 0, 1, 2)
            layout.addWidget(sampling_mode, 9, 0, 1, 2)
            fields["sampling_mode"] = sampling_mode

            sampling_points = QSpinBox()
            sampling_points.setRange(0, MAX_POINTS)
            sampling_points.setSpecialValueText("Punktzahl wählen")
            sampling_points.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            sampling_points.valueChanged.connect(self._on_isoline_field_changed)
            sampling_label = QLabel()
            sampling_label.setWordWrap(True)
            layout.addWidget(sampling_label, 10, 0, 1, 2)
            layout.addWidget(sampling_points, 11, 0, 1, 2)
            fields["sampling_points"] = sampling_points
            self.isoline_sampling_labels[family] = sampling_label

            quality_points = QSpinBox()
            quality_points.setRange(0, MAX_POINTS)
            quality_points.setSpecialValueText("Standard")
            quality_points.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            quality_points.valueChanged.connect(self._on_isoline_field_changed)
            quality_label = QLabel("Zusätzliche Stützstellen im Zweiphasengebiet")
            quality_label.setWordWrap(True)
            layout.addWidget(quality_label, 12, 0, 1, 2)
            layout.addWidget(quality_points, 13, 0, 1, 2)
            fields["quality_points"] = quality_points
            self.isoline_quality_labels[family] = quality_label
            self.isoline_fields[family] = fields
        self.family_tabs.currentChanged.connect(self._refresh_isoline_mode_controls)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        form.addRow(divider)
        self.isoline_preview = QLabel()
        self.isoline_preview.setWordWrap(True)
        self.isoline_preview.setTextFormat(Qt.TextFormat.PlainText)
        self.isoline_preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        form.addRow(self.isoline_preview)
        self.isoline_report_label = QLabel("")
        self.isoline_report_label.setWordWrap(True)
        self.isoline_report_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.isoline_report_toggle = QPushButton("Bericht der letzten Berechnung")
        self.isoline_report_toggle.setCheckable(True)
        self.isoline_report_toggle.toggled.connect(self.isoline_report_label.setVisible)
        form.addRow(self.isoline_report_toggle)
        form.addRow(self.isoline_report_label)
        self.isoline_label_group = QGroupBox("Isolinien beschriften")
        label_layout = QVBoxLayout(self.isoline_label_group)
        label_layout.setContentsMargins(6, 4, 6, 4)
        label_layout.setSpacing(2)
        self.isoline_label_list = QListWidget()
        self.isoline_label_list.setMaximumHeight(120)
        self.isoline_label_list.itemChanged.connect(self._on_isoline_label_item_changed)
        label_layout.addWidget(self.isoline_label_list)
        form.addRow(self.isoline_label_group)
        self._refresh_isoline_panel()
        return group

    def _isoline_target(self):
        ids = self.selected_diagram_ids() if hasattr(self, "diagram_checks") else []
        if self.mode == MODE_SINGLE:
            return ids[0] if ids else None
        active = self.workspace.active if hasattr(self, "workspace") else None
        if active is not None and active.diagram_id in ids:
            return active.diagram_id
        return ids[0] if ids else None

    def _isoline_gui_values(self, diagram_id):
        """GUI-Werte (Einheiten der Felder; 0 = auto) eines Diagramms: Benutzereingabe vor config.yaml-Vorgabe."""
        if diagram_id in self._isoline_prefs:
            return self._isoline_prefs[diagram_id]
        try:
            raw = normalise_isoline_config(self._isoline_defaults.get(diagram_id))
        except IsolineLevelError:
            raw = normalise_isoline_config(None)
        values = {}
        for family, _title, _unit, to_si, _decimals in ISOLINE_GUI_FAMILIES:
            cfg = raw[family]
            values[family] = {"start": 0.0 if cfg["start"] is None else cfg["start"] / to_si,
                              "stop": 0.0 if cfg["stop"] is None else cfg["stop"] / to_si,
                              "mode": cfg["mode"], "max_levels": cfg["max_levels"],
                              "factor": cfg["factor"] if cfg["factor"] is not None else FACTOR_DEFAULT,
                              "step": cfg["step"] / to_si if cfg["step"] is not None
                              else ISOLINE_STEP_DEFAULTS[family],
                              "sampling": deepcopy(cfg["sampling"])}
        return values

    def _isoline_display_factor(self, family):
        """Anzeigewert = GUI-Wert * Faktor: 1 im physikalischen Modus, sonst (GUI->SI) / kritischer Wert."""
        if not rq.is_reduced():
            return 1.0
        try:
            reference = rq.reference_for_fluid(self.confirmed_stoff)
        except ReferenceDataError:
            return 1.0
        to_si = next(k for f, _t, _u, k, _d in ISOLINE_GUI_FAMILIES if f == family)
        return to_si / {"isothermen": reference.Tc, "isochoren": reference.vc, "isobaren": reference.pc}[family]

    def _refresh_isoline_quantity_labels(self):
        """Beschriftung und Schrittweiten der Isolinienfelder passend zur Groessendarstellung."""
        reduced = rq.is_reduced()
        quantities = {"isothermen": "T", "isochoren": "v", "isobaren": "p"}
        for family, _title, unit, _to_si, _decimals in ISOLINE_GUI_FAMILIES:
            symbol = rq.get_quantity_label(quantities[family])
            shown = f"{symbol} [-]" if reduced else f"[{unit}]"
            for key, text in (("start", "Startwert"), ("stop", "Endwert"), ("step", "Schrittweite")):
                self.isoline_rows[family][key].setText(f"{text} {shown}")
            physical_step = {"isothermen": 10.0, "isochoren": 1e-5, "isobaren": 1.0}[family]
            reduced_step = {"isothermen": 0.01, "isochoren": 0.1, "isobaren": 0.01}[family]
            for key in ("start", "stop"):
                self.isoline_fields[family][key].setSingleStep(reduced_step if reduced else physical_step)
            self.isoline_fields[family]["step"].setSingleStep(
                reduced_step if reduced else ISOLINE_STEP_DEFAULTS[family])

    def _refresh_isoline_panel(self):
        target = self._isoline_target()
        self._isoline_target_id = target
        usable = target is not None
        self.isoline_group.setEnabled(usable)
        self.isoline_diagram_label.setText(
            f"Gilt für: {DIAGRAMS.get(target).label}" if usable else "Kein Diagramm ausgewählt.")
        values = self._isoline_gui_values(target) if usable else None
        for family, fields in self.isoline_fields.items():
            for key, spin in fields.items():
                spin.blockSignals(True)
                if key in ("mode", "sampling_mode"):
                    sampling = values[family]["sampling"] if values else {}
                    default = "geometric" if key == "mode" else "legacy"
                    selected = values[family][key] if values and key == "mode" else sampling.get("mode", default)
                    spin.setCurrentIndex(spin.findData(selected))
                elif key in ("sampling_points", "quality_points"):
                    sampling = values[family]["sampling"] if values else {}
                    sample_key = "points" if key == "sampling_points" else "quality_points"
                    spin.setValue(sampling.get(sample_key) or 0)
                else:
                    value = (values[family][key] if values else
                             (FACTOR_DEFAULT if key == "factor" else ISOLINE_STEP_DEFAULTS[family]
                              if key == "step" else 0.0))
                    if key in ("start", "stop", "step"):
                        value *= self._isoline_display_factor(family)
                    spin.setValue(value)
                spin.blockSignals(False)
        self._refresh_isoline_quantity_labels()
        report = None
        viewport = self.workspace.viewports.get(target) if usable and hasattr(self, "workspace") else None
        if viewport is not None and isinstance(viewport.daten, dict):
            report = viewport.daten.get("isoline_report")
        self.isoline_report_label.setText(self._isoline_report_text(report))
        self.isoline_report_toggle.setVisible(bool(report))
        self.isoline_report_label.setVisible(bool(report) and self.isoline_report_toggle.isChecked())
        self._refresh_isoline_sampling_labels(target)
        self._refresh_isoline_mode_controls()
        self._refresh_isoline_label_panel()

    def _refresh_isoline_label_panel(self):
        viewport = self.workspace.active if hasattr(self, "workspace") else None
        usable = viewport is not None and viewport.has_result
        self.isoline_label_group.setVisible(usable)
        self._isoline_label_viewport = viewport if usable else None
        self.isoline_label_list.blockSignals(True)
        self.isoline_label_list.clear()
        if usable:
            selected = viewport._isoline_label_selection
            for key, label in viewport.isoline_label_options():
                item = QListWidgetItem(label)
                item.setData(Qt.ItemDataRole.UserRole, key)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                item.setCheckState(Qt.CheckState.Checked if key in selected else Qt.CheckState.Unchecked)
                self.isoline_label_list.addItem(item)
        self.isoline_label_list.blockSignals(False)

    def _on_isoline_label_item_changed(self, _item):
        viewport = getattr(self, "_isoline_label_viewport", None)
        if viewport is None or viewport not in self.workspace.viewports.values():
            return
        selections = []
        for index in range(self.isoline_label_list.count()):
            item = self.isoline_label_list.item(index)
            if item.checkState() == Qt.CheckState.Checked:
                selections.append(item.data(Qt.ItemDataRole.UserRole))
        viewport.set_isoline_labels(selections)

    @staticmethod
    def _isoline_report_text(report):
        if not report:
            return ""
        parts = []
        for family, title, unit, _to_si, _d in ISOLINE_GUI_FAMILIES:
            entry = report.get(family)
            if entry is None:
                continue
            text = f"{title}: {entry['n_levels']} Level(s)"
            if entry.get("dropped_outside_domain"):
                text += f", {len(entry['dropped_outside_domain'])} außerhalb des Bereichs verworfen"
            if entry.get("failed_levels") or entry.get("empty_levels"):
                text += f", {len(entry.get('failed_levels', [])) + len(entry.get('empty_levels', []))} ohne Kurve"
            samples = entry.get("samples_per_curve")
            finite = entry.get("finite_points_per_curve")
            if samples:
                text += f", {min(samples)}–{max(samples)} Zeilen/Kurve"
                if finite:
                    text += f" ({min(finite)}–{max(finite)} endlich)"
            parts.append(text)
        return "Letzte Berechnung – " + "; ".join(parts)

    def _on_isoline_field_changed(self, _value=None):
        target = self._isoline_target_id
        if target is None:
            return
        values = deepcopy(self._isoline_gui_values(target))
        for family, fields in self.isoline_fields.items():
            for key, field in fields.items():
                if field is not self.sender():
                    continue
                if key == "mode":
                    values[family][key] = field.currentData()
                elif key == "sampling_mode":
                    values[family]["sampling"]["mode"] = field.currentData()
                elif key == "sampling_points":
                    value = int(field.value())
                    values[family]["sampling"]["points"] = value or None
                elif key == "quality_points":
                    value = int(field.value())
                    values[family]["sampling"]["quality_points"] = value or None
                else:
                    value = float(field.value())
                    if key in ("start", "stop", "step"):
                        value /= self._isoline_display_factor(family)
                    values[family][key] = value
        self._isoline_prefs[target] = values
        self._refresh_isoline_mode_controls()

    def _refresh_isoline_sampling_labels(self, diagram_id):
        labels = {
            "pvt": {"isothermen": "Volumenstützstellen", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "pht": {"isothermen": "Druckstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "pst": {"isothermen": "Druckstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "hsp": {"isothermen": "Druckstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "uvt": {"isothermen": "Volumenstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "gpt": {"isothermen": "Druckstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
            "fvt": {"isothermen": "Volumenstützstellen je Ast", "isochoren": "Temperaturstützstellen",
                    "isobaren": "Temperaturstützstellen"},
        }
        quality_families = {
            "pvt": {"isobaren"},
            "pht": {"isothermen", "isobaren"},
            "pst": {"isothermen", "isobaren"},
            "hsp": {"isothermen", "isobaren"},
            "uvt": {"isothermen", "isobaren"},
            "gpt": set(),
            "fvt": {"isothermen", "isobaren"},
        }
        self.quality_families = quality_families.get(diagram_id, set())
        for family in self.isoline_fields:
            self.isoline_sampling_labels[family].setText(labels.get(diagram_id, {}).get(family, "Stützstellen"))
            visible = family in quality_families.get(diagram_id, set())
            self.isoline_quality_labels[family].setVisible(visible)
            self.isoline_fields[family]["quality_points"].setVisible(visible)

    def _refresh_isoline_mode_controls(self, *_args):
        selected = self.family_tabs.currentData()
        for family, fields in self.isoline_fields.items():
            self.isoline_pages[family].setVisible(family == selected)
            linear = fields["mode"].currentData() == "linear"
            for key, visible in (("factor", not linear), ("step", linear)):
                fields[key].setEnabled(visible)
                fields[key].setVisible(visible)
                self.isoline_rows[family][key].setVisible(visible)
            custom = fields["sampling_mode"].currentData() == "points"
            fields["sampling_points"].setVisible(custom)
            fields["sampling_points"].setEnabled(custom)
            self.isoline_sampling_labels[family].setVisible(custom)
        self._refresh_isoline_preview()

    def _preview_result(self, target):
        viewport = self.workspace.viewports.get(target) if hasattr(self, "workspace") else None
        if (viewport and viewport.result_key and viewport.result_key.fluid == self.confirmed_stoff
                and isinstance(viewport.daten, dict)):
            return viewport.daten
        return {}

    def _preview_domain(self, target, family, result):
        if target == "pvt" and self.pvt_grid_stoff == self.confirmed_stoff:
            name, axis = {"isothermen": ("isotherm", "T"), "isochoren": ("isochore", "v"),
                          "isobaren": ("isobare", "p")}[family]
            grid = self.base_visu_raster.get(name + "_visu", {})
            bounds = (grid.get(f"{axis}_start_{name}"), grid.get(f"{axis}_stop_{name}"))
            if None not in bounds:
                return bounds
        return (result.get("isoline_report") or {}).get(family, {}).get("domain")

    def _preview_base_count(self, target, family, entry, result):
        if entry["sampling"]["mode"] == "points":
            return entry["sampling"]["points"]
        if target != "pvt":
            grid = result.get("raster", {})
            if family == "isothermen":
                return grid.get("n_v", grid.get("n_p", 41)) if target in ("uvt", "fvt", "gpt") else 41
            if family == "isochoren":
                if target in ("uvt", "fvt", "gpt"):
                    return len(grid["T_sub"]) + len(grid["T_high"]) if "T_high" in grid else 70
                return 121
            return 61 if target in ("fvt", "uvt") else 81
        name, axis = {"isothermen": ("isotherm", "v"), "isochoren": ("isochore", "T"),
                      "isobaren": ("isobare", "T")}[family]
        grid = self.base_visu_raster.get(name + "_visu", {})
        if axis == "v" and grid.get("v_spacing") == "log":
            return grid.get("v_points")
        step = grid.get(f"{axis}_step_{name}")
        if step and f"{axis}_stop_{name}" in grid and f"{axis}_start_{name}" in grid:
            return ceil((grid[f"{axis}_stop_{name}"] - grid[f"{axis}_start_{name}"]) / step)
        return None

    def _pvt_raster_preview(self, family, domain):
        """Anzahl und erste Werte des ursprünglichen Rasters ohne große Arrays."""
        from coolprop_heos_pvt import _volume_sample_count

        name, axis = {"isothermen": ("isotherm", "T"), "isochoren": ("isochore", "v"),
                      "isobaren": ("isobare", "p")}[family]
        grid = self.base_visu_raster[name + "_visu"]
        lo, hi = domain
        step = grid[f"{axis}_step_{name}"]
        log = family == "isochoren" and grid.get("v_spacing") == "log"
        if family == "isochoren":
            count = _volume_sample_count(lo, hi, step, grid.get("v_spacing", "linear"), grid.get("v_points"))
        elif family == "isothermen" and grid.get("n_isotherms") is not None:
            count = int(grid["n_isotherms"])
            step = (hi - lo) / max(1, count - 1)
        else:
            count = ceil((hi - lo) / step)
        if count > MAX_POINTS:
            raise IsolineLevelError(f"Punktlimit von {MAX_POINTS:,} Stützstellen überschritten.")
        indices = np.arange(min(8, count))
        values = lo * (hi / lo) ** (indices / (count - 1)) if log else lo + indices * step
        return count, values

    def _refresh_isoline_preview(self):
        target = self._isoline_target_id
        if not target:
            self.isoline_preview.clear()
            return
        family = self.family_tabs.currentData()
        config = self.isoline_config_si(target)
        result = self._preview_result(target)
        unit, scale = next((u, k) for f, _, u, k, _ in ISOLINE_GUI_FAMILIES if f == family)
        unit_text = f"[{unit}]"
        if rq.is_reduced():
            # Anzeige der Linienwerte als reduzierte Groesse (Bezug: bestaetigter Stoff); die Config bleibt SI.
            scale = scale / self._isoline_display_factor(family)
            unit_text = f"{rq.get_quantity_label({'isothermen': 'T', 'isochoren': 'v', 'isobaren': 'p'}[family])} [-]"
        try:
            sampling = config[family]["sampling"]
            if sampling["mode"] == "points" and not (sampling["points"] and sampling["points"] >= 2):
                raise IsolineLevelError("Mindestens zwei Stützstellen je Linie oder Phasenast wählen.")
            if sampling["quality_points"] == 1:
                raise IsolineLevelError("Im Zweiphasengebiet mindestens zwei Stützstellen oder Standard wählen.")
            entry = normalise_family_config(config[family], family)
            domain = self._preview_domain(target, family, result)
            provisional = domain is None
            if provisional:
                if entry["start"] is None or entry["stop"] is None:
                    self.isoline_preview.setText("Automatische Grenzen nach der ersten Berechnung verfügbar. "
                                                 "Für eine sofortige Vorschau Start- und Endwert eingeben.")
                    return
                domain = (entry["start"], entry["stop"])
            levels, report = resolve_levels({family: entry}, {family: domain})
            values = levels[family]
            count = len(values)
            raster_preview = target == "pvt" and target not in self._isoline_defaults and target not in self._isoline_prefs
            if raster_preview and not provisional:
                count, values = self._pvt_raster_preview(family, domain)
            points = self._preview_base_count(target, family, entry, result)
            base = "rasterabhängig" if points is None else str(count * points)
            shown = " · ".join(f"{v / scale:.7g}" for v in values[:8]) or "keine"
            if count > 8:
                shown += " …"
            message = (f"{count} Isolinien · ca. {base} Basisstützstellen\n"
                       f"Linienwerte {unit_text}: {shown}\n"
                       "Zusatzpunkte an Phasenübergängen und weitere Phasenäste ausgenommen.")
            if raster_preview:
                message += "\nDarstellungsraster aktiv, bis eine Isolinienvorgabe geändert wird."
            if provisional:
                message += "\nVorläufig, bis die Stoffgrenzen vorliegen."
            if target == "pvt":
                extra = (entry["sampling"]["quality_points"] or 30) if family == "isobaren" else 0
                if points is not None and count * (points + extra) > MAX_POINTS:
                    raise IsolineLevelError(f"Punktlimit von {MAX_POINTS:,} Stützstellen überschritten.")
            else:
                for other in ISOLINE_FAMILIES:
                    if other == family:
                        continue
                    bounds = self._preview_domain(target, other, result) or (config[other]["start"], config[other]["stop"])
                    if None not in bounds:
                        more, detail = resolve_levels({other: config[other]}, {other: bounds})
                        levels[other], report[other] = more[other], detail[other]
                validate_sampling_budget(levels, report, self.quality_families)
        except ValueError as exc:
            message = f"Eingaben prüfen: {exc}"
        self.isoline_preview.setText(message)

    def isoline_config_si(self, diagram_id):
        """Isolinienvorgabe in SI; level sequence and per-curve sampling remain independent."""
        values = self._isoline_gui_values(diagram_id)
        out = {}
        for family, _title, _unit, to_si, _decimals in ISOLINE_GUI_FAMILIES:
            gui = values[family]
            mode = gui["mode"]
            out[family] = {"start": gui["start"] * to_si if gui["start"] > 0 else None,
                           "stop": gui["stop"] * to_si if gui["stop"] > 0 else None,
                           "mode": mode, "max_levels": gui["max_levels"],
                           "factor": float(gui["factor"]) if mode == "geometric" else None,
                           "step": float(gui["step"]) * to_si if mode == "linear" else None,
                           "sampling": deepcopy(gui.get("sampling", {}))}
        return out

    def _validate_isolines(self, ids):
        """Prueft die Isolinienvorgaben aller zu berechnenden Diagramme; liefert (konfigurationen, fehlermeldung)."""
        configs = {}
        for diagram_id in ids:
            cfg = self.isoline_config_si(diagram_id)
            try:
                normalised = normalise_isoline_config(cfg)
                for family in ISOLINE_FAMILIES:
                    entry = normalised[family]
                    if entry["start"] is not None and entry["stop"] is not None:
                        generate_levels(
                            entry["start"], entry["stop"], entry["factor"] or FACTOR_DEFAULT,
                            entry["max_levels"], mode=entry["mode"], step=entry["step"])
            except IsolineLevelError as exc:
                return None, f"{DIAGRAMS.get(diagram_id).label}: {exc}"
            configs[diagram_id] = cfg
        return configs, None

    def _build_fvt_tangent_group(self):
        group = QGroupBox("Phasengleichgewicht / Tangente")
        self.fvt_tangent_group = group
        layout = QVBoxLayout(group)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(4)
        self.fvt_tangent_check = QCheckBox("Gemeinsame Tangente anzeigen")
        layout.addWidget(self.fvt_tangent_check)

        temperature_row = QHBoxLayout()
        self.fvt_tangent_temperature_label = QLabel("Temperatur [K]:")
        temperature_row.addWidget(self.fvt_tangent_temperature_label)
        self.fvt_tangent_temperature = QDoubleSpinBox()
        self.fvt_tangent_temperature.setDecimals(1)
        self.fvt_tangent_temperature.setSingleStep(0.1)
        self.fvt_tangent_temperature.setRange(1.0, 10000.0)
        temperature_row.addWidget(self.fvt_tangent_temperature)
        layout.addLayout(temperature_row)
        self.fvt_tangent_slider = QSlider(Qt.Orientation.Horizontal)
        self.fvt_tangent_slider.setRange(0, 1)
        layout.addWidget(self.fvt_tangent_slider)

        self.fvt_tangent_plane_check = QCheckBox("Schnittebene im 3D-Diagramm anzeigen")
        self.fvt_tangent_slice_check = QCheckBox("2D-Isothermenschnitt anzeigen")
        self.fvt_tangent_homogeneous_check = QCheckBox("Homogene EOS-Fortsetzung im 2D-Schnitt")
        self.fvt_tangent_homogeneous_check.setChecked(True)
        self.fvt_tangent_homogeneous_check.setToolTip(
            "Zeigt nur separat mit HEOS berechnete einphasige Bereiche ausserhalb der Gleichgewichtsstrecke.")
        for checkbox in (self.fvt_tangent_plane_check, self.fvt_tangent_slice_check,
                         self.fvt_tangent_homogeneous_check):
            layout.addWidget(checkbox)
        self.fvt_tangent_info = QLabel("Für ein berechnetes f-v-T-Diagramm verfügbar.")
        self.fvt_tangent_info.setWordWrap(True)
        layout.addWidget(self.fvt_tangent_info)

        self.fvt_tangent_check.toggled.connect(self._on_fvt_tangent_toggled)
        self.fvt_tangent_temperature.valueChanged.connect(self._on_fvt_tangent_temperature_changed)
        self.fvt_tangent_slider.valueChanged.connect(self._on_fvt_tangent_slider_changed)
        self.fvt_tangent_plane_check.toggled.connect(self._schedule_fvt_tangent_update)
        self.fvt_tangent_slice_check.toggled.connect(self._toggle_fvt_slice)
        self.fvt_tangent_homogeneous_check.toggled.connect(self._schedule_fvt_tangent_update)
        group.setVisible(False)
        return group

    def _fvt_reference(self):
        """Referenz des angezeigten f-v-T-Ergebnisses im reduzierten Modus, sonst None."""
        viewport = self.workspace.viewports.get("fvt") if hasattr(self, "workspace") else None
        if not rq.is_reduced() or viewport is None or not viewport.has_result:
            return None
        try:
            return rq.display_reference("fvt", viewport.daten)
        except ReferenceDataError:
            return None

    def _refresh_fvt_tangent_panel(self, reschedule=True):
        if not hasattr(self, "fvt_tangent_group"):
            return
        viewport = self.workspace.active
        is_fvt = viewport is not None and viewport.diagram_id == "fvt"
        usable = is_fvt and viewport.has_result
        self.fvt_tangent_group.setVisible(is_fvt)
        self.fvt_tangent_group.setEnabled(usable)
        if not usable:
            if self._fvt_isotherm_sampler is not None:
                self._fvt_isotherm_sampler.invalidate()
            return

        fluid = viewport.result_key.fluid if viewport.result_key is not None else self.confirmed_stoff
        raster = viewport.daten.get("raster", {})
        temperatures = np.asarray(raster.get("T_sub", ()), dtype=float)
        critical_temperature = float(viewport.daten["critical_point"][0])
        if not len(temperatures):
            self.fvt_tangent_info.setText("Kein unterkritischer Temperaturbereich im f-v-T-Ergebnis.")
            self.fvt_tangent_check.setEnabled(False)
            return
        minimum = float(np.min(temperatures))
        maximum = min(float(np.max(temperatures)), critical_temperature - max(1e-3, critical_temperature * 1e-5))
        if maximum <= minimum:
            self.fvt_tangent_info.setText("Kein gültiger unterkritischer Temperaturbereich.")
            self.fvt_tangent_check.setEnabled(False)
            return

        self.fvt_tangent_check.setEnabled(True)
        reference = self._fvt_reference()
        factor = 1.0 / reference.Tc if reference is not None else 1.0
        self._fvt_range_si = (minimum, maximum)
        self.fvt_tangent_temperature_label.setText("Temperatur [K]:" if reference is None else "Temperatur T_r [-]:")
        self.fvt_tangent_temperature.blockSignals(True)
        self.fvt_tangent_temperature.setDecimals(1 if reference is None else 5)
        self.fvt_tangent_temperature.setSingleStep(0.1 if reference is None else 0.001)
        self.fvt_tangent_temperature.setRange(minimum * factor, maximum * factor)
        chosen = self._fvt_tangent_temperatures.get(fluid, (minimum + maximum) / 2.0)
        if (not reschedule and self._fvt_tangent_result is not None
                and getattr(self._fvt_tangent_result, "fluid", None) == fluid):
            # Reiner Moduswechsel: Eingabefeld zeigt die Temperatur der vorhandenen Tangente.
            chosen = self._fvt_tangent_result.temperature
        chosen = min(maximum, max(minimum, chosen))
        self._fvt_temperature_si = chosen
        self.fvt_tangent_temperature.setValue(chosen * factor)
        self.fvt_tangent_temperature.blockSignals(False)
        self.fvt_tangent_slider.blockSignals(True)
        self.fvt_tangent_slider.setRange(0, max(1, int(np.ceil((maximum - minimum) * 10))))
        self.fvt_tangent_slider.setValue(int(round((chosen - minimum) * 10)))
        self.fvt_tangent_slider.blockSignals(False)
        enabled = self.fvt_tangent_check.isChecked()
        for control in (self.fvt_tangent_temperature, self.fvt_tangent_slider,
                        self.fvt_tangent_plane_check, self.fvt_tangent_slice_check,
                        self.fvt_tangent_homogeneous_check):
            control.setEnabled(enabled)
        if enabled and reschedule:
            self._schedule_fvt_tangent_update()

    def _on_fvt_tangent_toggled(self, checked):
        for control in (self.fvt_tangent_temperature, self.fvt_tangent_slider,
                        self.fvt_tangent_plane_check, self.fvt_tangent_slice_check,
                        self.fvt_tangent_homogeneous_check):
            control.setEnabled(bool(checked) and self.fvt_tangent_group.isEnabled())
        if not checked:
            self._tangent_timer.stop()
            if self._fvt_isotherm_sampler is not None:
                self._fvt_isotherm_sampler.invalidate()
            viewport = self.workspace.active
            if viewport is not None and viewport.diagram_id == "fvt":
                viewport.set_fvt_tangent(None)
            self._fvt_tangent_result = None
            if self.fvt_tangent_slice_check.isChecked():
                self.fvt_tangent_slice_check.setChecked(False)
            self.fvt_tangent_info.setText("Gemeinsame Tangente ausgeblendet.")
        else:
            self._schedule_fvt_tangent_update()

    def _on_fvt_tangent_temperature_changed(self, value):
        viewport = self.workspace.active
        fluid = (viewport.result_key.fluid if viewport is not None and viewport.result_key is not None
                 else self.confirmed_stoff)
        reference = self._fvt_reference()
        if reference is not None:
            # Reduzierte Eingabe T_r -> SI; die Tangente selbst wird weiterhin mit T in K berechnet.
            self._apply_fvt_temperature_si(float(value) * reference.Tc)
            return
        self._fvt_temperature_si = float(value)
        self._fvt_tangent_temperatures[fluid] = float(value)
        self.fvt_tangent_slider.blockSignals(True)
        self.fvt_tangent_slider.setValue(int(round((value - self.fvt_tangent_temperature.minimum()) * 10)))
        self.fvt_tangent_slider.blockSignals(False)
        self._schedule_fvt_tangent_update()

    def _apply_fvt_temperature_si(self, temperature):
        viewport = self.workspace.active
        fluid = (viewport.result_key.fluid if viewport is not None and viewport.result_key is not None
                 else self.confirmed_stoff)
        self._fvt_temperature_si = float(temperature)
        self._fvt_tangent_temperatures[fluid] = float(temperature)
        self.fvt_tangent_slider.blockSignals(True)
        self.fvt_tangent_slider.setValue(int(round((temperature - self._fvt_range_si[0]) * 10)))
        self.fvt_tangent_slider.blockSignals(False)
        self._schedule_fvt_tangent_update()

    def _on_fvt_tangent_slider_changed(self, value):
        reference = self._fvt_reference()
        if reference is not None:
            temperature = self._fvt_range_si[0] + value / 10.0
            self.fvt_tangent_temperature.blockSignals(True)
            self.fvt_tangent_temperature.setValue(temperature / reference.Tc)
            self.fvt_tangent_temperature.blockSignals(False)
            self._apply_fvt_temperature_si(temperature)
            return
        temperature = self.fvt_tangent_temperature.minimum() + value / 10.0
        self.fvt_tangent_temperature.blockSignals(True)
        self.fvt_tangent_temperature.setValue(temperature)
        self.fvt_tangent_temperature.blockSignals(False)
        self._on_fvt_tangent_temperature_changed(temperature)

    def _schedule_fvt_tangent_update(self, _checked=None):
        if self._fvt_isotherm_sampler is not None:
            self._fvt_isotherm_sampler.invalidate()
        if self.fvt_tangent_check.isChecked():
            self._tangent_timer.start()

    def _show_fvt_tangent_info(self, tangent):
        reference = self._fvt_reference()
        if reference is None:
            text = (f"T={tangent.temperature:.2f} K; pₛₐₜ={tangent.p_sat / 1e6:.6g} MPa; "
                    f"vₗ={tangent.v_l:.6g}, vᵥ={tangent.v_v:.6g} m³/mol; "
                    f"g={tangent.g_l_mass / 1000:.6g} kJ/kg; "
                    f"gₘ={tangent.g_l_molar / 1000:.6g} kJ/mol; μ={tangent.mu / 1000:.6g} kJ/mol; "
                    f"|Δμ|={tangent.chemical_potential_delta:.3g} J/mol.")
        else:
            text = (f"T_r={tangent.temperature / reference.Tc:.5g}; p_sat,r={tangent.p_sat / reference.pc:.6g}; "
                    f"v_l,r={tangent.v_l / reference.vc:.6g}, v_v,r={tangent.v_v / reference.vc:.6g}; "
                    f"physikalisch: T={tangent.temperature:.2f} K, μ={tangent.mu / 1000:.6g} kJ/mol "
                    f"(chemisches Potenzial bleibt unverändert; |Δμ|={tangent.chemical_potential_delta:.3g} J/mol).")
        self.fvt_tangent_info.setToolTip("")
        self.fvt_tangent_info.setText(text)

    def _refresh_fvt_slice(self):
        """Beschriftet den 2D-Schnitt nach Moduswechsel neu; die Tangente wird nicht neu berechnet."""
        if self._fvt_tangent_result is not None:
            self._show_fvt_tangent_info(self._fvt_tangent_result)
        if self._fvt_slice_view is not None:
            self._fvt_slice_view.redraw(self._fvt_reference())

    def _update_fvt_tangent(self):
        from fvt_tangent import calculate_fvt_tangent

        viewport = self.workspace.active
        if (viewport is None or viewport.diagram_id != "fvt" or not viewport.has_result
                or not self.fvt_tangent_check.isChecked()):
            return
        fluid = viewport.result_key.fluid if viewport.result_key is not None else self.confirmed_stoff
        reference = self._fvt_reference()
        if reference is None or self._fvt_temperature_si is None:
            temperature = float(self.fvt_tangent_temperature.value())
            if reference is not None:
                temperature *= reference.Tc
        else:
            temperature = self._fvt_temperature_si
        try:
            tangent = calculate_fvt_tangent(fluid, temperature)
        except ValueError as exc:
            self._fvt_tangent_result = None
            viewport.set_fvt_tangent(None)
            message = f"Tangente nicht verfügbar: {exc}"
            self.fvt_tangent_info.setText(message)
            if self._fvt_isotherm_sampler is not None:
                self._fvt_isotherm_sampler.invalidate()
            if self._fvt_slice_view is not None:
                self._fvt_slice_view.show_error(message)
            return

        viewport.set_fvt_tangent(tangent, show_slice=self.fvt_tangent_plane_check.isChecked())
        self._fvt_tangent_result = tangent
        self._show_fvt_tangent_info(tangent)
        if self._fvt_slice_view is not None and self._fvt_slice_dock is not None:
            self._fvt_slice_view.update_tangent(tangent, reference=reference)
            if self.fvt_tangent_slice_check.isChecked() and self.fvt_tangent_homogeneous_check.isChecked():
                self._fvt_isotherm_sampler.request(tangent, viewport.daten)

    @Slot(object, object, object)
    def _on_fvt_isotherm_sampled(self, tangent, branches, error):
        if (tangent is not self._fvt_tangent_result or not self.fvt_tangent_slice_check.isChecked()
                or not self.fvt_tangent_homogeneous_check.isChecked()):
            return
        if error is not None:
            message = f"Homogene Fortsetzung nicht verfügbar: {error}"
            self.fvt_tangent_info.setToolTip(message)
            self.statusBar().showMessage(message)
            return
        self._fvt_slice_view.update_tangent(tangent, branches, reference=self._fvt_reference())

    def _toggle_fvt_slice(self, checked):
        if checked:
            if self._fvt_slice_dock is None:
                from fvt_slice_view import FvtIsothermSampler, FvtSliceView

                self._fvt_slice_dock = QDockWidget("f-v-T-Isothermenschnitt", self)
                self._fvt_slice_view = FvtSliceView(self._fvt_slice_dock)
                self._fvt_isotherm_sampler = FvtIsothermSampler(self)
                self._fvt_isotherm_sampler.completed.connect(self._on_fvt_isotherm_sampled)
                self._fvt_slice_dock.setWidget(self._fvt_slice_view)
                self._fvt_slice_dock.visibilityChanged.connect(self._on_fvt_slice_visibility_changed)
                self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self._fvt_slice_dock)
            self._fvt_slice_dock.show()
            if self._fvt_tangent_result is not None:
                self._fvt_slice_view.update_tangent(self._fvt_tangent_result, reference=self._fvt_reference())
        elif self._fvt_slice_dock is not None:
            self._fvt_isotherm_sampler.invalidate()
            self._fvt_slice_dock.hide()

    def _on_fvt_slice_visibility_changed(self, visible):
        self.fvt_tangent_slice_check.blockSignals(True)
        self.fvt_tangent_slice_check.setChecked(bool(visible))
        self.fvt_tangent_slice_check.blockSignals(False)
        if visible:
            self._schedule_fvt_tangent_update()
        elif self._fvt_isotherm_sampler is not None:
            self._fvt_isotherm_sampler.invalidate()

    # ------------------------------------------------------------------ Zustandsvergleich (Implementierung B)
    def _build_compare_group(self):
        group = QGroupBox("Zustandsvergleich")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(4)

        self.compare_check = QCheckBox("Vergleichsmodus aktiv (Einfachklick auf eine Fläche wählt einen Punkt)")
        self.compare_check.setToolTip("Inaktiv: keine Zustandsauswertung, keine Plattenzugriffe des Zusatzcaches.")
        self.compare_check.toggled.connect(self.on_compare_toggled)
        layout.addWidget(self.compare_check)

        self.compare_list = QListWidget()
        self.compare_list.setMinimumHeight(110)
        self.compare_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        layout.addWidget(self.compare_list)

        row = QHBoxLayout()
        self.compare_delete_button = QPushButton("Löschen")
        self.compare_reset_button = QPushButton("Alle zurücksetzen")
        self.compare_up_button = QPushButton("▲")
        self.compare_down_button = QPushButton("▼")
        for button in (self.compare_delete_button, self.compare_reset_button, self.compare_up_button,
                       self.compare_down_button):
            row.addWidget(button)
        layout.addLayout(row)
        self.compare_list.itemSelectionChanged.connect(self._refresh_compare_controls)
        self.compare_open_button = QPushButton("Vergleichsdiagramm öffnen …")
        layout.addWidget(self.compare_open_button)
        projection_row = QHBoxLayout()
        self.projection_target_combo = QComboBox()
        for spec in DIAGRAMS:
            self.projection_target_combo.addItem(spec.label, spec.id)
        self.projection_target_combo.setCurrentIndex(self.projection_target_combo.findData("pvt"))
        projection_row.addWidget(QLabel("Zieldiagramm:"))
        projection_row.addWidget(self.projection_target_combo, 1)
        layout.addLayout(projection_row)
        self.projection_button = QPushButton("Ausgewählte Punkte auf 3D-Fläche anzeigen")
        layout.addWidget(self.projection_button)
        self.projection_info = QLabel("Keine Zielprojektion aktiv.")
        self.projection_info.setWordWrap(True)
        layout.addWidget(self.projection_info)
        self.compare_info = QLabel("Keine Punkte ausgewählt.")
        self.compare_info.setWordWrap(True)
        layout.addWidget(self.compare_info)

        self.compare_delete_button.clicked.connect(self.on_compare_delete)
        self.compare_reset_button.clicked.connect(self.on_compare_reset)
        self.compare_up_button.clicked.connect(lambda: self.on_compare_move(-1))
        self.compare_down_button.clicked.connect(lambda: self.on_compare_move(+1))
        self.compare_open_button.clicked.connect(self.on_open_comparison)
        self.projection_target_combo.currentIndexChanged.connect(self._on_projection_target_changed)
        self.projection_button.clicked.connect(self.on_toggle_projection)
        self._refresh_compare_list()
        return group

    def on_compare_toggled(self, checked):
        self.workspace.picking_enabled = checked
        self.statusBar().showMessage(
            "Vergleichsmodus aktiv: Einfachklick wählt einen Punkt, Doppelklick maximiert, Ziehen rotiert."
            if checked else "Vergleichsmodus beendet (gewählte Punkte bleiben in dieser Sitzung erhalten).")

    @Slot(object, int, int)
    def _on_point_clicked(self, viewport, x, y):
        if not self.compare_check.isChecked() or not viewport.has_result:
            return
        key = viewport.result_key
        fluid = key.fluid if key is not None else self.confirmed_stoff
        if fluid != self.confirmed_stoff:
            self.statusBar().showMessage(
                f"Kein Punkt gewählt: Das Diagramm zeigt {fluid}; bitte für {self.confirmed_stoff} neu berechnen.")
            return
        try:
            index = self.state_store.ensure(fluid, viewport.diagram_id, viewport.daten, key)
            pick = pick_from_viewport(viewport, index, x, y)
            state = self.resolver.resolve(pick, index)
            original = {f"{axis} [{SOURCE_AXIS_UNITS[axis]}]": value
                        for axis, value in zip(index.adapter.axes, pick.physical_hint["native_interpolated"])}
            point = self.selection.add(state, pick.display_xyz, original)
        except PickError as exc:
            self.statusBar().showMessage(f"Kein Punkt gewählt: {exc}")
            return
        except FluidMismatch as exc:
            QMessageBox.warning(self, "Anderes Fluid", str(exc))
            return
        except NotAddable as exc:
            QMessageBox.warning(self, "Zustand nicht darstellbar", str(exc))
            self.statusBar().showMessage(str(exc))
            return
        note = f" – {state.notes[0]}" if state.notes else ""
        if pick.message:
            note += f" – {pick.message}"
        self.statusBar().showMessage(f"Punkt {point.selection_index} ({point.source_diagram}): "
                                     f"{state.phase} [{state.validity}]{note}")

    def _on_selection_event(self, _event):
        self._refresh_compare_list()
        self._sync_markers()

    def _on_projection_target_changed(self, _index=None):
        self._projection_target_id = self.projection_target_combo.currentData()
        if self._projection_enabled:
            self._ensure_projection_target()

    def on_toggle_projection(self):
        if self._projection_enabled:
            self._projection_enabled = False
            self._projection_pending = False
            self.projection_button.setText("Ausgewählte Punkte auf 3D-Fläche anzeigen")
            self._sync_markers()
            return
        if not self.selection.points:
            self.projection_info.setText("Bitte zuerst mindestens einen Zustand auswählen.")
            return
        self._projection_target_id = self.projection_target_combo.currentData()
        self._projection_enabled = True
        self.projection_button.setText("Punkte auf 3D-Fläche ausblenden")
        self._ensure_projection_target()

    def _ensure_projection_target(self):
        if not self._projection_enabled:
            return
        target = self._projection_target_id
        if self.manager.is_running:
            self._projection_pending = True
            self.projection_info.setText("Zielprojektion wird nach der laufenden Berechnung bereitgestellt.")
            return
        viewport = self.workspace.viewports.get(target)
        if (viewport is not None and viewport.has_result and viewport.result_key is not None
                and viewport.result_key.fluid == self.confirmed_stoff and viewport.render_state == READY):
            self.workspace.set_active(viewport)
            self._sync_markers()
            return

        self.projection_info.setText(f"{DIAGRAMS.get(target).label} wird über den regulären Rechenweg bereitgestellt.")
        if self.mode == MODE_SINGLE:
            self.diagram_combo.setCurrentIndex(self.diagram_combo.findData(target))
        else:
            self.diagram_checks[target].setChecked(True)
        if target == "pvt" and self.pvt_grid_stoff != self.confirmed_stoff:
            self.on_confirm_stoff()
            if self.pvt_grid_stoff != self.confirmed_stoff:
                self.projection_info.setText("Das p-v-T-Raster konnte nicht für das aktuelle Fluid vorbereitet werden.")
                return
        self.on_calculate_clicked()

    def _refresh_compare_list(self):
        current = self._selected_compare_index()
        self.compare_list.clear()
        for point in self.selection.points:
            state = point.state
            item = QListWidgetItem(f"{point.selection_index}  {point.source_diagram}  {state.phase}  [{state.validity}]")
            item.setData(Qt.ItemDataRole.UserRole, point.selection_index)
            item.setForeground(Qt.GlobalColor.black)
            item.setToolTip(point.description() + "\n" + "\n".join(state.notes))
            self.compare_list.addItem(item)
            if point.selection_index == current:
                self.compare_list.setCurrentItem(item)
        n = len(self.selection)
        self.compare_info.setText("Keine Punkte ausgewählt." if not n else
                                  f"{n} Punkt(e), Fluid: {self.selection.fluid}. Nummern bleiben nach dem Löschen eindeutig.")
        self._refresh_compare_controls()

    def _selected_compare_index(self):
        item = self.compare_list.currentItem() if hasattr(self, "compare_list") else None
        return item.data(Qt.ItemDataRole.UserRole) if item is not None and item.isSelected() else None

    def _refresh_compare_controls(self):
        if hasattr(self, "compare_delete_button"):
            self.compare_delete_button.setEnabled(self._selected_compare_index() is not None)

    def _sync_markers(self):
        for viewport in self.workspace.ordered():
            projected = []
            skipped = []
            if self._projection_enabled and viewport.diagram_id == self._projection_target_id and viewport.has_result:
                for point in self.selection.points:
                    target_fluid = viewport.result_key.fluid if viewport.result_key is not None else None
                    if target_fluid != point.state.fluid or target_fluid != self.confirmed_stoff:
                        skipped.append(f"{point.selection_index}: Zieloberfläche gehört zu einem anderen Fluid.")
                        continue
                    if point.state.eos_source == SOURCE_HEOS_HOMOGENEOUS:
                        skipped.append(f"{point.selection_index}: homogene Fortsetzung; "
                                       "Zuordnung zur sichtbaren Gleichgewichtsfläche nicht gesichert.")
                        continue
                    result = project_state(point.state, viewport.diagram_id, viewport.daten)
                    if not result.valid:
                        skipped.append(f"{point.selection_index}: {result.reason}")
                    elif not viewport.point_in_manual_view(result.display_xyz):
                        skipped.append(f"{point.selection_index}: außerhalb des aktuellen Ansichtsbereichs.")
                    elif not viewport.point_in_visible_surface_bounds(result.display_xyz):
                        skipped.append(f"{point.selection_index}: außerhalb des sichtbaren Oberflächenbereichs.")
                    elif (point.state.Q is not None and 0 < point.state.Q < 1 and viewport.diagram_id != "gpt"
                          and not viewport.effective_layers()["zweiphasengebiet"]):
                        skipped.append(f"{point.selection_index}: Zweiphasenfläche ist nicht eingeblendet.")
                    else:
                        projected.append((point.selection_index, result.display_xyz, point.color))
            viewport.set_selection_markers(
                [(p.selection_index, p.display_xyz, p.color) for p in self.selection.points_of(viewport.diagram_id)],
                projected_markers=projected)
            if self._projection_enabled and viewport.diagram_id == self._projection_target_id:
                total = len(self.selection.points)
                self.projection_info.setText(f"{len(projected)} von {total} Zuständen auf "
                                             f"{DIAGRAMS.get(viewport.diagram_id).label} darstellbar.")
                self.projection_info.setToolTip("\n".join(skipped +
                    ["Der sichtbare Koordinatenbereich wird geprüft; eine genaue geometrische "
                     "Abdeckung durch die Oberfläche wird nicht behauptet."]))
        if self._projection_enabled and self._projection_target_id not in self.workspace.viewports:
            self.projection_info.setText(f"Zieloberfläche {DIAGRAMS.get(self._projection_target_id).label} "
                                         "wird noch berechnet.")
        elif not self._projection_enabled:
            self.projection_info.setText("Keine Zielprojektion aktiv.")

    def on_compare_delete(self):
        item = self.compare_list.currentItem()
        index = self._selected_compare_index()
        if item is None or index is None:
            return
        row = self.compare_list.row(item)
        if self.selection.remove(index) is not None and self.compare_list.count():
            self.compare_list.setCurrentRow(min(row, self.compare_list.count() - 1))

    def on_compare_reset(self):
        self.selection.reset()

    def on_compare_move(self, delta):
        index = self._selected_compare_index()
        if index is not None and self.selection.move(index, delta):
            self._refresh_compare_list()

    def on_open_comparison(self):
        LOGGER.debug("event=compare_open selection_count=%d existing=%s",
                     len(self.selection), self.comparison_view is not None)
        if self.comparison_view is None:
            from comparison_view import ComparisonView
            self.comparison_view = ComparisonView(self.selection)
        self.comparison_view.show()
        self.comparison_view.raise_()
        self.comparison_view.refresh()

    def prepare_calculation(self, settings):
        """Alle GUI-Raster vollständig übernehmen; keine veralteten Basiswerte."""
        return settings["stoff"], deepcopy(settings["raster"]), deepcopy(settings["visu_raster"])

    def on_export_homogeneous(self):
        viewport = self.workspace.active
        if viewport is None or viewport.diagram_id != "pvt" or not viewport.daten:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Homogene Flächen exportieren",
                                              "homogene_flaechen.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            stats = export_homogeneous_csv(viewport.daten, path)
        except Exception as exc:
            QMessageBox.critical(self, "Export fehlgeschlagen", str(exc))
            return
        self.statusBar().showMessage(
            f"Export: {stats['rows']} Knoten ({stats['by_source']}), Spalte 'source' = HEOS | Ersatz")

    def on_export_stl(self):
        viewport = self.workspace.active
        if (viewport is None or not viewport.has_result or viewport.render_state != READY
                or not viewport.scene_is_ready() or viewport.result_key is None):
            QMessageBox.information(self, "STL-Export", "Es ist kein gültiger dargestellter Viewport aktiv.")
            return
        options = surface_export_options(viewport.actors)
        if not options:
            QMessageBox.information(self, "STL-Export", "Der aktive Viewport enthält keine exportierbaren Flächen.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("STL-Oberflächen auswählen")
        layout = QVBoxLayout(dialog)
        explanation = QLabel(
            "Exportiert die dargestellte Form in dimensionslosen Modellkoordinaten. "
            "STL enthält keine thermodynamischen Achseneinheiten.")
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        choices = QListWidget(dialog)
        for option in options:
            item = QListWidgetItem(option["label"])
            item.setData(Qt.ItemDataRole.UserRole, option["key"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            item.setCheckState(Qt.CheckState.Checked if option["visible"] else Qt.CheckState.Unchecked)
            choices.addItem(item)
        layout.addWidget(choices)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        selected = {
            choices.item(index).data(Qt.ItemDataRole.UserRole)
            for index in range(choices.count())
            if choices.item(index).checkState() == Qt.CheckState.Checked
        }
        if not selected:
            QMessageBox.information(self, "STL-Export", "Wähle mindestens eine Oberfläche aus.")
            return

        result_key = viewport.result_key
        path, _ = QFileDialog.getSaveFileName(
            self, "Oberflächen als STL exportieren",
            f"{result_key.fluid}_{viewport.diagram_id}.stl", "STL (*.stl)")
        if not path:
            return
        if not path.lower().endswith(".stl"):
            path += ".stl"
        if (viewport is not self.workspace.active or viewport.result_key != result_key
                or viewport.render_state != READY or not viewport.scene_is_ready()):
            QMessageBox.information(self, "STL-Export", "Der aktive Viewport oder sein Ergebnis wurde geändert.")
            return
        try:
            mesh = prepare_surface_export_mesh(viewport.actors, selected)
            mesh.save(path)
        except Exception as exc:
            LOGGER.exception("STL-Export fehlgeschlagen fuer %s", viewport.diagram_id)
            QMessageBox.critical(self, "STL-Export fehlgeschlagen", str(exc))
            return
        self.statusBar().showMessage(
            f"STL-Export gespeichert: {path} ({mesh.n_cells} Dreiecke, dargestellte Modellkoordinaten)")

    def on_export_report(self):
        viewport = self.workspace.active
        if (viewport is None or not viewport.has_result or viewport.render_state != READY
                or not viewport.scene_is_ready() or viewport.result_key is None
                or not isinstance(viewport.daten.get("_calculation_snapshot"), dict)):
            QMessageBox.information(self, "Berichtsexport", "Es ist kein gültiger Ergebnis-Viewport aktiv.")
            return

        result_key = viewport.result_key
        result_data = viewport.daten
        render_count = viewport.render_count
        suggested_name = f"{result_key.fluid}_{viewport.diagram_id}_{datetime.now():%Y%m%d_%H%M%S}"
        path, _ = QFileDialog.getSaveFileName(
            self, "Bericht exportieren", suggested_name, "PNG/PDF-Bericht (*.png *.pdf)",
            options=QFileDialog.Option.DontConfirmOverwrite)
        if not path:
            return
        if (viewport is not self.workspace.active or viewport.result_key != result_key
                or viewport.daten is not result_data or viewport.render_count != render_count
                or viewport.render_state != READY or not viewport.scene_is_ready()):
            QMessageBox.information(self, "Berichtsexport", "Der aktive Viewport oder sein Ergebnis wurde geändert.")
            return

        try:
            image = capture_viewport_png(viewport, scale=3)
            selected_points = [point for point in self.selection.points if point.state.fluid == result_key.fluid]
            metadata = build_report_metadata(viewport, selected_points)
            png_path, pdf_path = write_report_pair(image, metadata, path)
        except Exception as exc:
            LOGGER.exception("Berichtsexport fehlgeschlagen fuer %s", viewport.diagram_id)
            QMessageBox.critical(self, "Berichtsexport fehlgeschlagen", str(exc))
            return
        self.statusBar().showMessage(f"Bericht gespeichert: {png_path} und {pdf_path}")

    def on_surface_grid_toggled(self, checked):
        viewport = self.workspace.active
        if viewport is not None:
            viewport.set_grid(checked)

    def on_diagram_changed(self, _index=None, *, preserve_status=False):
        ids = self.selected_diagram_ids()
        has_pvt = "pvt" in ids

        # p-v-T surface-grid controls are only relevant when p-v-T is selected.
        for group in self.pvt_parameter_groups:
            group.setEnabled(has_pvt)
            group.setVisible(has_pvt)

        # Automatisches p-v-T-Raster nur mit p-v-T
        self.reset_button.setEnabled(has_pvt and not self.manager.is_running)
        if self.workspace.active is None:
            self._refresh_layer_panel()
        if hasattr(self, "isoline_group"):
            self._refresh_isoline_panel()
        if not preserve_status:
            if self.mode == MODE_SINGLE:
                text = self.diagram_combo.currentText()
            else:
                text = ", ".join(DIAGRAMS.get(i).label for i in ids) or "Kein Diagramm"
            self.statusBar().showMessage(f"{text} ausgewählt. ""Berechnung noch nicht gestartet.")
