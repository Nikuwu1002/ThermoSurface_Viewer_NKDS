# ThermoSurface Viewer – Bedienungsanleitung

Diese Anleitung beschreibt die Bedienung von ThermoSurface Viewer und die manuelle Konfiguration über die Datei `config.yaml`. Theorie, Rechenverfahren, Koordinatentransformationen und Validierung sind im Bericht dargestellt und werden hier nicht wiederholt; Verweise auf den Bericht stehen in der Form „(Bericht, Kap. x.y)“.

| Thema | Bericht |
|---|---|
| Zustandsgrößen, reduzierte Größen, Spinodale, metastabile und instabile Zustände, Isolinien | Kap. 2.1, 2.3, 2.4 |
| Raster, Isolinienberechnung, Tangente, Hermite-Ersatzfläche | Kap. 4.2 |
| Achsentransformationen, reduzierte Darstellung, Clipping, Mehrfachdarstellung, Punktauswahl | Kap. 4.3 |
| Exportverfahren | Kap. 4.5 |
| Beschreibung der Oberfläche mit Abbildungen, Darstellungsebenen (Tabelle 6) | Kap. 5.2 bis 5.4 |
| Validierung | Kap. 4.4 und 5.5 |

Bezeichnungen in **Fettschrift** entsprechen den Beschriftungen der Oberfläche, `Schreibmaschinenschrift` kennzeichnet Dateinamen und Einträge der `config.yaml`. Hervorgehoben sind: **Hinweis** (Ergänzung), **Wichtig** (Voraussetzung) und **Achtung** (häufige Fehlerquelle).

---

## Inhaltsverzeichnis

- [1. Programmstart und erste Schritte](#1-programmstart-und-erste-schritte)
  - [1.1 Voraussetzungen](#11-voraussetzungen)
  - [1.2 Anwendung starten](#12-anwendung-starten)
  - [1.3 Übersicht über die Benutzeroberfläche](#13-übersicht-über-die-benutzeroberfläche)
  - [1.4 Das erste Diagramm erstellen](#14-das-erste-diagramm-erstellen)
- [2. Stoff- und Diagrammauswahl](#2-stoff--und-diagrammauswahl)
  - [2.1 Stoff auswählen und festlegen](#21-stoff-auswählen-und-festlegen)
  - [2.2 Diagrammtyp wählen und mehrere Diagramme darstellen](#22-diagrammtyp-wählen-und-mehrere-diagramme-darstellen)
  - [2.3 Besonderheiten einzelner Diagrammtypen](#23-besonderheiten-einzelner-diagrammtypen)
- [3. Berechnungseinstellungen](#3-berechnungseinstellungen)
  - [3.1 Berechnungsbereiche und Rasterauflösung (p-v-T)](#31-berechnungsbereiche-und-rasterauflösung-p-v-t)
  - [3.2 Automatische und manuelle Einstellungen](#32-automatische-und-manuelle-einstellungen)
  - [3.3 Übernahme und Neuberechnung](#33-übernahme-und-neuberechnung)
  - [3.4 Einstellungen der übrigen Diagramme](#34-einstellungen-der-übrigen-diagramme)
- [4. Darstellungsebenen](#4-darstellungsebenen)
  - [4.1 Ebenen ein- und ausblenden](#41-ebenen-ein--und-ausblenden)
  - [4.2 Übersicht der Ebenen](#42-übersicht-der-ebenen)
- [5. Isolinien](#5-isolinien)
  - [5.1 Isolinienwerte festlegen](#51-isolinienwerte-festlegen)
  - [5.2 Auflösung der einzelnen Isolinien](#52-auflösung-der-einzelnen-isolinien)
  - [5.3 Vorschau, Bericht und Beschriftung](#53-vorschau-bericht-und-beschriftung)
  - [5.4 Isolinien hinzufügen, entfernen und übernehmen](#54-isolinien-hinzufügen-entfernen-und-übernehmen)
- [6. Darstellungseinstellungen](#6-darstellungseinstellungen)
  - [6.1 Physikalische und reduzierte Größen](#61-physikalische-und-reduzierte-größen)
  - [6.2 Achsen und Druckachse](#62-achsen-und-druckachse)
  - [6.3 Ansichtsbereich begrenzen](#63-ansichtsbereich-begrenzen)
  - [6.4 Gitter, Farben und weitere Einstellungen](#64-gitter-farben-und-weitere-einstellungen)
- [7. Interaktive Bedienung](#7-interaktive-bedienung)
  - [7.1 Kamera und Zustandswerte](#71-kamera-und-zustandswerte)
  - [7.2 Aktives Diagramm und Maximieren](#72-aktives-diagramm-und-maximieren)
  - [7.3 Zustandsvergleich und Point Picker](#73-zustandsvergleich-und-point-picker)
  - [7.4 Vergleichsdiagramm und Projektion](#74-vergleichsdiagramm-und-projektion)
  - [7.5 f-v-T: Tangente und 2D-Schnitt](#75-f-v-t-tangente-und-2d-schnitt)
- [8. Exportfunktionen](#8-exportfunktionen)
- [9. Erweiterte Einstellungen über die config.yaml](#9-erweiterte-einstellungen-über-die-configyaml)
  - [9.1 Grundlagen](#91-grundlagen)
  - [9.2 Allgemeine Einstellungen](#92-allgemeine-einstellungen)
  - [9.3 grid_points_creation und visu_points_creation](#93-grid_points_creation-und-visu_points_creation)
  - [9.4 Abgrenzung: Oberfläche und config.yaml](#94-abgrenzung-oberfläche-und-configyaml)
  - [9.5 diagram_settings](#95-diagram_settings)
  - [9.6 Nicht konfigurierbare und inaktive Einstellungen](#96-nicht-konfigurierbare-und-inaktive-einstellungen)
  - [9.7 Vorher-Nachher-Beispiele](#97-vorher-nachher-beispiele)
- [10. Beschreibung der einzelnen Funktionen](#10-beschreibung-der-einzelnen-funktionen)
  - [10.1 Position: Modellkonfiguration](#101-position-modellkonfiguration)
  - [10.2 Position: Berechnung starten](#102-position-berechnung-starten)
  - [10.3 Position: Darstellungsebenen](#103-position-darstellungsebenen)
  - [10.4 Position: Berechnung: Zustandsfläche (nur p-v-T)](#104-position-berechnung-zustandsfläche-nur-p-v-t)
  - [10.5 Position: Ansichtsbereich (nur Darstellung)](#105-position-ansichtsbereich-nur-darstellung)
  - [10.6 Position: Isolinien – Linienwerte und Auflösung](#106-position-isolinien--linienwerte-und-auflösung)
  - [10.7 Position: Zustandsvergleich](#107-position-zustandsvergleich)
  - [10.8 Position: Phasengleichgewicht / Tangente (nur f-v-T)](#108-position-phasengleichgewicht--tangente-nur-f-v-t)
  - [10.9 Position: Diagrammbereich](#109-position-diagrammbereich)
- [11. Fehlerbehebung](#11-fehlerbehebung)
  - [11.1 Das Programm startet nicht](#111-das-programm-startet-nicht)
  - [11.2 Ein Diagramm wird nicht angezeigt oder erscheint leer](#112-ein-diagramm-wird-nicht-angezeigt-oder-erscheint-leer)
  - [11.3 Die Berechnung bricht mit einer Fehlermeldung ab](#113-die-berechnung-bricht-mit-einer-fehlermeldung-ab)
  - [11.4 Darstellungsebenen fehlen oder sind ausgegraut](#114-darstellungsebenen-fehlen-oder-sind-ausgegraut)
  - [11.5 Geänderte Einstellungen werden nicht übernommen](#115-geänderte-einstellungen-werden-nicht-übernommen)
  - [11.6 Die Berechnung dauert ungewöhnlich lange](#116-die-berechnung-dauert-ungewöhnlich-lange)
  - [11.7 Konfigurationsänderungen führen zu einem Programmfehler](#117-konfigurationsänderungen-führen-zu-einem-programmfehler)
  - [11.8 Weitere Probleme](#118-weitere-probleme)

---

## 1. Programmstart und erste Schritte

### 1.1 Voraussetzungen

| Voraussetzung | Anforderung |
|---|---|
| System | Windows 10/11 (64 Bit) mit OpenGL-fähiger Grafik |
| Programmordner | `01_Programm` mit `main.py`, `config.yaml` und `requirements.txt`; die EXE liegt im Projekt-Root |
| Internet | nur beim ersten Start der EXE (Paketinstallation) |
| Ohne EXE | Python 3.13 und `pip install -r requirements.txt` (numpy, scipy, CoolProp, PyYAML, PySide6, pyvista, pyvistaqt, matplotlib); optional `h5py` |

### 1.2 Anwendung starten

1. Im Projekt-Root auf `ThermoSurface.exe` doppelklicken. Beim ersten Start richtet die EXE unter `%LOCALAPPDATA%\ThermoSurface` eine private Python-Umgebung ein und installiert die Pakete.
2. Das Hauptfenster **ThermoSurface – 3D-Zustandsdiagramme** öffnet sich. Alternativ: `python main.py` im Ordner `01_Programm` (mit Konsolenausgaben).

> **Wichtig:** Die EXE im Projekt-Root verwendet ihren eingebetteten Programmstand und dessen `config.yaml`. Liegt die EXE neben `main.py`, gilt dessen `config.yaml`. Eine einzeln weitergegebene EXE entpackt ihren Programmstand nach `%LOCALAPPDATA%\ThermoSurface\Programm-<Kennung>`; dort liegt die wirksame `config.yaml`.

> **Hinweis:** Bei einem Startfehler nennt der Dialog das Protokoll `Start-<Nr>.log` im Ordner `%LOCALAPPDATA%\ThermoSurface`. `ThermoSurface.exe --check` testet Einrichtung, Importe und das Laden der Startabschnitte der `config.yaml` (Exitcode 0 = Erfolg).

### 1.3 Übersicht über die Benutzeroberfläche

Links liegt die scrollbare Seitenleiste, rechts der Diagrammbereich, unten die Statuszeile (Meldungen und Hover-Werte). Die Trennlinie ist verschiebbar (Bericht, Kap. 5.2.1).

| Gruppe der Seitenleiste (von oben) | Inhalt | Kapitel |
|---|---|---|
| **Modellkonfiguration** | **Darstellung:**, **Stoff (Auswahl):**, **Größendarstellung:**, **Stoff festlegen**, **Automatische Werte zurücksetzen**, **Diagrammtyp:** bzw. **Diagramme:**, **Stoffdaten:** | [2](#2-stoff--und-diagrammauswahl) |
| **Berechnung starten** | Schaltfläche, Fortschrittsbalken, Statustext | [3.3](#33-übernahme-und-neuberechnung) |
| **Darstellungsebenen** | Ebenen, **Oberflächengitter anzeigen**, Exportschaltflächen | [4](#4-darstellungsebenen), [8](#8-exportfunktionen) |
| **Berechnung: Zustandsfläche** | Raster der p-v-T-Fläche (nur bei p-v-T sichtbar) | [3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t) |
| **Ansichtsbereich (nur Darstellung)** | Achsengrenzen, Kamera | [6.3](#63-ansichtsbereich-begrenzen) |
| **Isolinien – Linienwerte und Auflösung** | Linienwerte, Auflösung, Beschriftung | [5](#5-isolinien) |
| **Zustandsvergleich** | Punktauswahl, Vergleichsdiagramm, Projektion | [7.3](#73-zustandsvergleich-und-point-picker) |
| **Phasengleichgewicht / Tangente** | nur bei aktivem f-v-T-Diagramm | [7.5](#75-f-v-t-tangente-und-2d-schnitt) |

> **Hinweis:** Das Mausrad über einem Eingabefeld der Seitenleiste scrollt die Seitenleiste und ändert keinen Wert.

### 1.4 Das erste Diagramm erstellen

Beispiel: p-v-T-Diagramm für Wasser.

1. Programm starten. Voreingestellt sind **Darstellung:** `Einzel`, der Stoff aus `config.yaml` (Standard Wasser) und **Diagrammtyp:** `p-v-T (3D)`.
2. Bei einem anderen Stoff: **Stoff (Auswahl):** wählen und **Stoff festlegen** klicken.
3. Optional Berechnungsbereiche unter **Berechnung: Zustandsfläche** anpassen ([3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t)).
4. **Berechnung starten** klicken und den Fortschritt abwarten.
5. Das Diagramm erscheint, die Ebenen unter **Darstellungsebenen** werden bedienbar. Mit der Maus drehen und zoomen ([7.1](#71-kamera-und-zustandswerte)); die Statuszeile zeigt beim Überfahren der Fläche die Zustandswerte.

> **Achtung:** Das p-v-T-Diagramm startet mit einem auf Wasser abgestimmten **Ansichtsbereich** (v 1,589·10⁻⁵ … 2,161·10⁻³ m³/mol, T 485,322 … 808,87 K, p −10 … 35 MPa). Bei anderen Stoffen kann das Diagramm dadurch leer erscheinen: unter **Ansichtsbereich (nur Darstellung)** **Zurücksetzen** klicken ([6.3](#63-ansichtsbereich-begrenzen)).

---

## 2. Stoff- und Diagrammauswahl

### 2.1 Stoff auswählen und festlegen

Verfügbar sind Wasser (`Water`), CO₂ (`CO2`), Methan (`Methane`), n-Propane (`n-Propane`), Argon (`Argon`), Stickstoff (`Nitrogen`), Ammoniak (`Ammonia`), Ethanol (`Ethanol`), R134a - Kältemittel (`R134a`) und n-Hexane (`n-Hexane`). Ein abweichender Startstoff aus `config.yaml` wird zusätzlich als letzter Eintrag angezeigt.

1. Unter **Stoff (Auswahl):** den Stoff wählen.
2. **Stoff festlegen** klicken. **Stoffdaten:** zeigt Tc, pc, vc und Ttr.
3. **Berechnung starten** ([3.3](#33-übernahme-und-neuberechnung)).

| Gewählte Diagramme | Wirkung von **Stoff festlegen** |
|---|---|
| Enthalten p-v-T | Alle p-v-T-Bereichsfelder werden stoffabhängig neu vorbelegt (Temperatur etwa 0,75·Tc bis 1,25·Tc, Volumen aus den Sättigungsvolumina, Isobarendruck etwa 0,1·pc bis 2·pc, Temperaturbereiche von Siede-/Taulinie und Spinodalen, Druckgrenzen der Zweiphasenfläche). Schrittweiten bleiben erhalten. |
| Nur andere Diagramme | Stoff wird übernommen; das Raster entsteht beim Berechnungsstart. |

> **Wichtig:** Nach einem Stoffwechsel zuerst **Stoff festlegen** klicken, sonst erscheint „Stoffauswahl nicht bestätigt“ bzw. „p-v-T-Raster aktualisieren“. Beim Stoffwechsel wird die Punktauswahl des Zustandsvergleichs gelöscht; ein dargestelltes Diagramm zeigt weiter den alten Stoff, bis neu berechnet wird.

### 2.2 Diagrammtyp wählen und mehrere Diagramme darstellen

Die sieben 3D-Diagramme sind **p-v-T (3D)**, **p-h-T (3D)**, **p-s-T (3D)**, **h-s-p (3D)**, **u-v-T (3D)**, **g-p-T (3D)** und **f-v-T (3D)**. Achsen, Einheiten und Skalierungen: [6.2](#62-achsen-und-druckachse). Ergänzend gibt es den 2D-Isothermenschnitt für f-v-T ([7.5](#75-f-v-t-tangente-und-2d-schnitt)) und das 3D-Vergleichsdiagramm ([7.4](#74-vergleichsdiagramm-und-projektion)).

**Einzeldarstellung**

1. **Darstellung:** `Einzel` (Standard), unter **Diagrammtyp:** ein Diagramm wählen.
2. **Berechnung starten** klicken. Das angezeigte Diagramm wechselt erst jetzt; bereits berechnete Ergebnisse kommen aus dem Zwischenspeicher („(aus Cache)“).

**Mehrfachdarstellung** (Bericht, Kap. 5.3.1)

1. **Darstellung:** `Mehrfach` wählen. Statt **Diagrammtyp:** erscheint die Liste **Diagramme:** (Standard: p-v-T).
2. Mindestens ein Diagramm ankreuzen und **Berechnung starten** klicken. Die Diagramme werden nacheinander berechnet und als Kacheln angeordnet (1: 1×1, 2: 1×2, 3–4: 2×2, 5–6: 2×3, 7: 3×3; Reihenfolge wie in der Liste).
3. Die Seitenleiste bezieht sich auf das **aktive** Diagramm (blauer Rahmen, [7.2](#72-aktives-diagramm-und-maximieren)).

> **Achtung:** Beim Umschalten zwischen `Einzel` und `Mehrfach` wird die Ansicht geleert. Die Daten bleiben im Zwischenspeicher; **Berechnung starten** zeigt sie ohne Neuberechnung wieder an. Schlägt ein Diagramm fehl, meldet „Diagramme übersprungen“ dies, die übrigen bleiben nutzbar.

### 2.3 Besonderheiten einzelner Diagrammtypen

| Diagramm | Besonderheit bei der Bedienung |
|---|---|
| p-v-T | Einziges Diagramm mit Raster in der Oberfläche; Ersatzfläche; CSV-Export; vorbelegter Ansichtsbereich; **Zweiphasengebiet** zunächst aus; Druckachse über `config.yaml` |
| p-h-T, p-s-T, h-s-p, u-v-T | Nur stabile Zustände, keine Spinodalen und homogenen Fortsetzungen |
| g-p-T | Kein Zweiphasengebiet als Fläche (nur Sättigungslinie); bei `log`-Druckachse nur homogene Knoten im berechneten Druckfenster (Hinweis in der Statuszeile) |
| f-v-T | **Zweiphasengebiet** als Regelfläche; homogene Ebenen zunächst aus; Gruppe **Phasengleichgewicht / Tangente** |

---

## 3. Berechnungseinstellungen

### 3.1 Berechnungsbereiche und Rasterauflösung (p-v-T)

**Position:** Gruppe **Berechnung: Zustandsfläche** (nur bei gewähltem p-v-T). Volumenfelder akzeptieren Exponentialschreibweise (`5e-6`) und Dezimalkomma. Zugehörige Konfiguration: `grid_points_creation.isotherm_grid` ([9.3](#93-grid_points_creation-und-visu_points_creation)).

| Eingabefeld | Einheit | Standard | Bedeutung |
|---|---|---|---|
| **Temperatur von [K]** / **Temperatur bis [K]** | K | 600,0 / 1200,0 | Temperaturgrenzen (Tc muss eingeschlossen sein) |
| **Temperaturabstand [K]** | K | 10 | Schrittweite der Temperaturzeilen |
| **Volumen von [m³/mol]** | m³/mol | 8,0·10⁻⁶ | untere Volumengrenze |
| **Obere Volumengrenze (exklusiv) [m³/mol]** bzw. **Endvolumen (inklusiv) [m³/mol]** | m³/mol | 6,0·10⁻⁴ | obere Volumengrenze (linear / logarithmisch) |
| **Volumenabstand [m³/mol]** | m³/mol | 5,0·10⁻⁶ | Schrittweite, nur bei linearem Raster |
| **Volumenraster (linear/log)** | – | `Linear` | `Linear` oder `Logarithmisch` |
| **v-Punkte (nur log)** | – | 1000 | Punktzahl, nur bei logarithmischem Raster |

Die Rasterauflösung steigt mit kleineren Abständen bzw. größerer **v-Punkte**-Zahl, ebenso Rechenzeit und Speicherbedarf. Regeln: Start < Ende, positive Schrittweiten, Temperaturbereich innerhalb des HEOS-Gültigkeitsbereichs, Gesamtpunktzahl ≤ `limits.max_points` ([9.2](#92-allgemeine-einstellungen)). Zur Temperaturachse tragen zusätzlich die Zeilen von `binodale_visu` und Tc bei. Im reduzierten Modus sind die Felder dimensionslos beschriftet ([6.1](#61-physikalische-und-reduzierte-größen)).

### 3.2 Automatische und manuelle Einstellungen

- **Automatisch:** **Stoff festlegen** ([2.1](#21-stoff-auswählen-und-festlegen)).
- **Manuell:** Felder aus [3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t) bearbeiten.
- **Zurück zu automatisch:** **Automatische Werte zurücksetzen** stellt die automatischen Werte des zuletzt festgelegten Stoffs wieder her, auch die nicht sichtbaren Darstellungsbereiche (nur bei p-v-T, nicht während einer Berechnung).

> **Achtung:** Die Standardwerte der `config.yaml` gelten für Wasser. Bei anderem Startstoff zuerst **Stoff festlegen** klicken.

### 3.3 Übernahme und Neuberechnung

Es gibt keine Übernehmen-Schaltfläche: **Berechnung starten** liest alle Raster- und Isolinienfelder in diesem Moment ein. Während der Berechnung sind Berechnungsstart, Stoff-, Diagramm- und Größenwahl gesperrt; ein Abbruch ist nicht vorgesehen, das Fenster lässt sich nicht schließen („Berechnung läuft“).

| Änderung | Folge |
|---|---|
| Unverändert | Ergebnis aus dem Zwischenspeicher („(aus Cache)“) |
| Raster, Isolinienvorgaben, `diagram_settings` | Neuberechnung |
| Ebenen, Ansichtsbereich, Kamera, Gitter, Beschriftungen, Größendarstellung | keine Neuberechnung |

> **Hinweis:** Änderungen in der Oberfläche werden nie in `config.yaml` geschrieben. Ist der Zwischenspeicher voll, meldet die Statuszeile „… ältere Ergebnis(se) aus dem Cache verdrängt“ ([9.2](#92-allgemeine-einstellungen)).

### 3.4 Einstellungen der übrigen Diagramme

Für p-h-T, p-s-T, h-s-p, u-v-T, g-p-T und f-v-T gibt es keine Rasterfelder; das Raster wird bei jeder Berechnung stoffabhängig erzeugt. Isolinien sind in der Oberfläche einstellbar ([5](#5-isolinien)); Rasterfeinheit, Bereichsgrenzen und Zusatzebenen nur in `config.yaml` ([9.5](#95-diagram_settings)).

---

## 4. Darstellungsebenen

### 4.1 Ebenen ein- und ausblenden

**Position:** Gruppe **Darstellungsebenen**; die Kästchen gehören zum **aktiven** (dargestellten) Diagramm und werden je Diagrammtyp gemerkt.

1. Diagramm berechnen; vorher sind die Kästchen gesperrt.
2. Kästchen an- bzw. abwählen. Die Ebene erscheint bzw. verschwindet sofort, es wird nichts neu berechnet.
3. Ausgegraute Kästchen: Ebene für dieses Diagramm nicht vorhanden oder nicht berechnet. Der Tooltip nennt Details (z. B. Zahl gültiger Zeilen und Dreiecke der homogenen Ebenen).

Welche Ebene in welchem Diagramm vorhanden ist, zeigt Tabelle 6 des Berichts (Kap. 5.2.5). Im p-v-T-Diagramm folgt der Achsenrahmen den sichtbaren Ebenen, in den übrigen Diagrammen der gesamten Geometrie.

> **Wichtig:** **Instabile Fortsetzung (HEOS)** und **Ersatzfläche (Modell, keine EOS-Auswertung)** schließen sich aus: Wird eine eingeschaltet, schaltet sich die andere ab.

### 4.2 Übersicht der Ebenen

Jede Zeile ist eine eigene Darstellungsebene (zur Bedeutung siehe Bericht, Kap. 2.3 und 4.2). „Standard“ nennt, in welchen Diagrammen die Ebene zunächst eingeblendet ist.

| Kontrollkästchen | Vorhanden in | Standard | Konfiguration und Hinweise |
|---|---|---|---|
| **Zustandsoberfläche** | alle | an | Raster: [3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t) bzw. [9.5](#95-diagram_settings). Gitterlinien: **Oberflächengitter anzeigen** |
| **Zweiphasengebiet** | alle außer g-p-T | an; p-v-T aus | `Q_points` und, nur p-v-T, `p_start_twophase`/`p_stop_twophase` ([9.3](#93-grid_points_creation-und-visu_points_creation)). In f-v-T Regelfläche |
| **Siede- und Taulinie** | alle | an | beide Linien gemeinsam (g-p-T: eine Sättigungslinie); p-v-T: `binodale_visu` |
| **Spinodale** | p-v-T, g-p-T, f-v-T | p-v-T, g-p-T an; f-v-T aus | `spinodale_grid`, `spinodale_visu`; g-p-T/f-v-T: `include_homogeneous`. Tooltip nennt Herkunft und Abdeckung |
| **Metastabile Flüssigkeit (homogen)**, **Metastabiler Dampf (homogen)** | p-v-T, g-p-T, f-v-T | p-v-T, g-p-T an; f-v-T aus | `include_homogeneous`, `homogeneous_points`. Ausgegraut bei deaktivierter Berechnung oder ohne darstellbare Zellen |
| **Instabile Fortsetzung (HEOS)** | p-v-T, g-p-T, f-v-T | aus | `include_unstable`, p-v-T zusätzlich `unstable_scan_points`. Tooltip weist auf „EOS-Artefakt-Lücken“ hin |
| **Ersatzfläche (Modell, keine EOS-Auswertung)** | nur p-v-T | an | `include_replacement`, `replacement_points`. Keine EOS-Auswertung; Hover und Auswahl kennzeichnen sie als Modellfläche. Statuszeile meldet nicht konstruierbare Temperaturzeilen |
| **Kritischer Punkt** | alle | an | keine Konfiguration; Werte unter **Stoffdaten:** |
| **Isothermen – T = konstant**, **Isobaren – p = konstant**, **Isochoren – v = konstant** | alle | aus | Werte und Auflösung: [Kapitel 5](#5-isolinien); Berechnung in Nicht-p-v-T-Diagrammen: `include_isolines`. Erst nach einer Berechnung bedienbar |

> **Hinweis:** Zustände mit Dampfgehalt 0 < Q < 1 werden bei ausgeblendeter Zweiphasenfläche nicht auf diese projiziert ([7.4](#74-vergleichsdiagramm-und-projektion)).

---

## 5. Isolinien

### 5.1 Isolinienwerte festlegen

**Position:** Gruppe **Isolinien – Linienwerte und Auflösung**. **Gilt für:** nennt das betroffene Diagramm (Einzelmodus: **Diagrammtyp:**, Mehrfachmodus: aktives Diagramm). Die Einstellungen werden je Diagramm für die Sitzung gemerkt; Startwerte stammen aus `diagram_settings.<Diagramm>.isolines` ([9.5](#95-diagram_settings)).

**Bedienung** (Bericht, Kap. 5.2.6)

1. Reiter **Isothermen**, **Isochoren** oder **Isobaren** wählen (Farben rot, grün, blau; Einheiten K, m³/mol, MPa).
2. Unter **Verteilung der Linienwerte** **Linear** (manuell: Start, Ende, Schrittweite) oder **Geometrisch** (Progression: Start, Ende, Faktor) wählen.
3. Felder ausfüllen:

| Eingabefeld | Gilt bei | Zulässig |
|---|---|---|
| **Startwert** | beide | ≥ 0; 0 bzw. `Auto` = untere Diagrammgrenze |
| **Endwert** | beide | ≥ 0; 0 bzw. `Auto` = obere Diagrammgrenze; nicht kleiner als Start |
| **Progressionsfaktor [–]** | **Geometrisch** | 1,0001 … 1000 |
| **Schrittweite** | **Linear** | > 0 |

Beispiele: Linear, Start 600 K, Ende 700 K, Schrittweite 20 K → 600, 620, …, 700 K. Geometrisch, Start 580 K, Faktor 1,1 → 580; 638; 701,8; 771,98 … K.

> **Wichtig:** Linienwerte außerhalb des Diagrammbereichs werden nicht gezeichnet. Der Bereich ist in p-v-T durch `isotherm_visu`, `isochore_visu` und `isobare_visu` bestimmt ([9.3](#93-grid_points_creation-und-visu_points_creation)); eine Isobare bei 1 MPa erscheint dort nur, wenn `p_start_isobare` höchstens 1 MPa beträgt. Mehr als 200 Linien je Familie weist „Eingaben prüfen: Mehr als max_levels=200 Isolinien …“ ab (`max_levels` nur in `config.yaml`).

### 5.2 Auflösung der einzelnen Isolinien

| Feld | Optionen | Wirkung |
|---|---|---|
| **Kurvenabtastung** | **Standardauflösung** / **Benutzerdefiniert** | Standardverfahren (p-v-T: Darstellungsraster) bzw. feste Punktzahl je Kurve |
| Punktzahl (Beschriftung je Diagramm und Familie, z. B. „Volumenstützstellen“, „Temperaturstützstellen“, „Druckstützstellen je Ast“) | ganze Zahl ≥ 2 | nur bei **Benutzerdefiniert** sichtbar |
| **Zusätzliche Stützstellen im Zweiphasengebiet** | 0 (Standard) oder ≥ 2 | Zusatzpunkte im Nassdampfbereich; sichtbar bei p-v-T nur für Isobaren, bei p-h-T, p-s-T, h-s-p, u-v-T, f-v-T für Isothermen und Isobaren, bei g-p-T nie |

Die Gesamtpunktzahl ist durch `limits.max_points` begrenzt („Abtastung der Isolinien ueberschreitet MAX_POINTS=…“).

### 5.3 Vorschau, Bericht und Beschriftung

- **Vorschau:** Die Textzeile unter den Reitern nennt Linienzahl, ungefähre Basisstützstellen und erste Linienwerte (z. B. „8 Isolinien · ca. 936 Basisstützstellen …“). „Eingaben prüfen: …“ nennt die Ursache unzulässiger Eingaben; bei `Auto` fehlen vor der ersten Berechnung (außer p-v-T) die Grenzen.
- **Bericht der letzten Berechnung** (nach einer Berechnung sichtbar): blendet je Familie Linienzahl, verworfene Werte und Zeilen je Kurve ein bzw. aus.
- **Isolinien beschriften** (nach einer Berechnung sichtbar): Einträge anhaken (`T = 600 K`, `p = 10 MPa`; reduziert `T_r = …`); die Beschriftung erscheint schwarz auf der Linie. Nur Isothermen und Isobaren, nur bei eingeblendeter Ebene.

### 5.4 Isolinien hinzufügen, entfernen und übernehmen

Einzelne Linien lassen sich nicht gezielt hinzufügen oder löschen; die Linienzahl ergibt sich aus Start, Ende und Faktor bzw. Schrittweite.

| Ziel | Vorgehen |
|---|---|
| Mehr / weniger Linien | Faktor bzw. Schrittweite verkleinern / vergrößern oder Bereich erweitern / verkleinern |
| Familie ausblenden | Ebene abwählen ([4.2](#42-übersicht-der-ebenen)) |
| Isolinien nicht berechnen (außer p-v-T) | `include_isolines: false` ([9.5](#95-diagram_settings)) |

**Übernahme:** Werte ändern (die Vorschau reagiert sofort) und **Berechnung starten** klicken. Ungültige Vorgaben weist „Ungültige Isolinienvorgabe“ ab. Nach der Berechnung zeigt die Statuszeile „Isolinien T/v/p: a/b/c“.

> **Wichtig:** Wurde in der Oberfläche ein Isolinienfeld eines Diagramms verändert, gelten für dieses Diagramm in der Sitzung alle drei Familien aus der Oberfläche. Ohne Änderung nutzt die Berechnung die aktuelle `config.yaml`, die Felder zeigen aber nur die beim Start geladenen Werte: nach Änderungen an `isolines` das Programm neu starten.

---

## 6. Darstellungseinstellungen

### 6.1 Physikalische und reduzierte Größen

**Position:** Auswahlfeld **Größendarstellung:** (**Physikalische Größen** / **Reduzierte Größen**); Startmodus über `representation.quantity_mode` ([9.2](#92-allgemeine-einstellungen)). Definitionen: Bericht, Kap. 2.1.3 und 4.3.1.

Der Wechsel ist jederzeit außer während einer Berechnung möglich, auch vor der ersten Berechnung. Er stellt nur Ein- und Ausgabe um (Achsen und Ticks, Hover, Raster-, Isolinien- und Ansichtsfelder, Tangententemperatur, Vergleichsdiagramm, 2D-Schnitt), ohne Neuberechnung. Die Felder erhalten dimensionslose Beschriftungen (z. B. **Reduzierte Temperatur T_r von [-]**). **Stoffdaten:**, CSV- und STL-Export bleiben unverändert.

> **Achtung:** Fehlen kritische Referenzwerte, wird der Wechsel abgelehnt („Reduzierte Größen nicht verfügbar“, „Referenzdaten fehlen“). Reduzierte Eingaben werden nie in `config.yaml` geschrieben.

### 6.2 Achsen und Druckachse

Die Achsenzuordnung ist fest (Bericht, Tabelle 4 in Kap. 4.3.1): x / y / z = v / T / p (p-v-T), h / T / p (p-h-T), s / T / p (p-s-T), h / s / p (h-s-p), v / T / u (u-v-T), p / T / g (g-p-T), v / T / f (f-v-T). Anzeigeeinheiten sind fest (K, MPa, m³/mol, kJ/kg, kJ/(kg K)); freie Skalierungsfaktoren gibt es nicht. Die Ticks folgen der Kamera und passen sich nach jeder Interaktion an.

Nur die Druckachse von **p-v-T** und **g-p-T** ist wählbar, ausschließlich in `config.yaml` (`pressure_axis`, [9.5](#95-diagram_settings)); alle anderen Diagramme verwenden `log`:

| Wert | Zustände mit p ≤ 0 | Achsentitel |
|---|---|---|
| `log` | nicht darstellbar (weggelassen) | `p [MPa] (log)` |
| `asinh` | darstellbar | `… (asinh)` |
| `symlog` | darstellbar | `… (symlog)` |
| `linear` | darstellbar | `p [MPa]` |

> **Hinweis:** Bei `log` und `auto_pressure_axis: true` schaltet das Programm bei p ≤ 0 automatisch auf `symlog` um und meldet dies in der Statuszeile. Ansichtsgrenzen für p müssen auf logarithmischen Achsen > 0 sein.

### 6.3 Ansichtsbereich begrenzen

**Funktion:** Begrenzt nur die dargestellten Achsenbereiche des aktiven Diagramms (Clipping, Bericht, Kap. 4.3.3 und 5.2.4); es wird nichts neu berechnet.

1. Diagramm berechnen (vorher ist die Gruppe gesperrt).
2. **Ansichtsbereich manuell begrenzen** anhaken; die sechs Felder werden mit den aktuellen Grenzen vorbelegt.
3. Grenzen eintragen (z. B. `x: v von [m³/mol]`, `y: T bis [K]`, `z: p von [MPa]`; Dezimalpunkt/-komma und `1e-5` zulässig).
4. **Ansicht anwenden** klicken. Die Geometrie wird abgeschnitten, Achsen und Kamera passen sich an.

| Schaltfläche | Wirkung |
|---|---|
| **Zurücksetzen** | hebt die Begrenzung auf und verwirft die Grenzen (vollständige Darstellung) |
| **Standardkamera** | stellt die Standardkamera wieder her, die Begrenzung bleibt |
| **Darstellung neu aufbauen** | erzeugt den Renderer des aktiven Diagramms aus den vorhandenen Daten neu (bei Darstellungsfehlern) |

Regeln: Start < Stop, endliche Werte, T und v > 0, auf logarithmischen Achsen auch der Startwert > 0. Fehler erscheinen rot, der zuletzt gültige Ausschnitt bleibt. Abwählen des Kästchens blendet die Begrenzung aus; die Eingaben bleiben erhalten. Die Einstellung wird je Diagramm gemerkt. Punkte außerhalb des Ausschnitts werden ausgeblendet, nicht gelöscht; STL-Export und Bericht geben den Ausschnitt wieder.

> **Achtung:** p-v-T ist beim ersten Öffnen bereits begrenzt ([1.4](#14-das-erste-diagramm-erstellen)). Enthält der Ausschnitt keine Geometrie, meldet die Statuszeile dies; **Zurücksetzen** zeigt das vollständige Diagramm.

### 6.4 Gitter, Farben und weitere Einstellungen

- **Oberflächengitter anzeigen** (Gruppe **Darstellungsebenen**, Standard an): blendet die Gitterlinien der Flächen für das aktive Diagramm ein bzw. aus (nicht des **Zweiphasengebiets**); je Diagramm gemerkt.
- **Farben und Transparenzen** sind fest und weder in der Oberfläche noch in `config.yaml` änderbar:

| Element | Farbe (Deckkraft) |
|---|---|
| **Zustandsoberfläche** | hellblau (65 %); p-h-T und g-p-T in drei Teilflächen: türkis `#47ADAC` / hellrot `#F09C9C` / rot `#EB0E0E` |
| **Zweiphasengebiet** | orange (85 %) |
| Metastabile Flüssigkeit / Dampf | stahlblau / meeresgrün (80 %) |
| **Instabile Fortsetzung (HEOS)** / **Ersatzfläche** | lachsrot (50 %) / gold (75 %) |
| Siedelinie / Taulinie | blau / rot |
| **Spinodale** | Flüssigkeitsast türkis `#4DEEEA`, Dampfast dunkelorange |
| Isothermen / Isochoren / Isobaren | rot / grün / blau |
| **Kritischer Punkt**, Tangente (f-v-T) | schwarze Kugel, hellgrüne Linie |

- **Orientierungswürfel** in jedem Viewport (Standard: oben rechts): Klick auf eine Seite dreht die Kamera animiert in die Standardansicht.

---

## 7. Interaktive Bedienung

### 7.1 Kamera und Zustandswerte

In jedem 3D-Viewport gilt die Standardbelegung des 3D-Fensters (PyVista/VTK); eigene Tastaturkürzel gibt es nicht.

| Aktion | Bedienung |
|---|---|
| Drehen | linke Maustaste ziehen |
| Verschieben | mittlere Maustaste ziehen (oder Umschalttaste + linke Maustaste) |
| Zoomen | Mausrad oder rechte Maustaste ziehen |
| Standardansicht | **Standardkamera** oder Orientierungswürfel |

**Hover:** Beim Überfahren einer Fläche zeigt die Statuszeile die Werte des nächstgelegenen Gitterpunkts, z. B. `pvt: T=600 K, v=1.2e-05 m³/mol, p=18.5 MPa (Gitterpunkt; HEOS)` (Bericht, Kap. 5.4.2). Zusätze: `interpolierter Schnittpunkt` (durch den Ansichtsbereich entstanden), `HEOS homogen`, `Modell (kein HEOS)` (Ersatzfläche). Im reduzierten Modus erscheinen `T_r=…` usw.; Linien und Punkte liefern keine Werte.

> **Hinweis:** Standardtasten des 3D-Fensters (z. B. `w`, `s`) können die Flächendarstellung ändern; **Darstellung neu aufbauen** stellt sie wieder her.

### 7.2 Aktives Diagramm und Maximieren

Im Mehrfachmodus: Klick auf die Kopfzeile aktiviert ein Diagramm (blauer Rahmen, die Seitenleiste folgt). Doppelklick auf die Kopfzeile oder in die 3D-Fläche maximiert es (nur bei mindestens zwei Diagrammen); **◀ Zurück zur Mehrfachansicht** stellt die Kacheln wieder her. Es wird nichts neu berechnet. Im Einzelmodus gibt es weder Kopfzeile noch Maximieren.

### 7.3 Zustandsvergleich und Point Picker

**Funktion:** Zustandspunkte auf den Flächen auswählen (auch aus verschiedenen Diagrammen desselben Stoffs), nummerieren und vergleichen (Bericht, Kap. 4.3.5 und 5.4.3).

1. Diagramm für den festgelegten Stoff berechnen.
2. Unter **Zustandsvergleich** **Vergleichsmodus aktiv (Einfachklick auf eine Fläche wählt einen Punkt)** anhaken.
3. Einmal auf eine Fläche klicken (nicht auf Linien oder Punkte). Ein nummerierter Marker erscheint, die Liste erhält einen Eintrag, die Statuszeile nennt Phase und Gültigkeit. Ziehen (über etwa 4 Pixel) dreht weiterhin und wählt nichts.
4. Weitere Punkte wählen. Die Liste zeigt `Nummer  Diagramm  Phase  [Gültigkeit]` (Tooltip mit Herkunft und Hinweisen).

| Bedienelement | Wirkung |
|---|---|
| **Löschen** | entfernt den markierten Punkt |
| **Alle zurücksetzen** | entfernt alle Punkte |
| **▲** / **▼** | verschiebt den markierten Punkt in der Verbindungsreihenfolge |

Markerfarbe je Ursprungsdiagramm: p-v-T blau, p-h-T rot, p-s-T grün, h-s-p orange, u-v-T violett, g-p-T braun, f-v-T türkis. Kästchen abwählen beendet den Modus, die Punkte bleiben in der Sitzung erhalten; Nummern werden nicht wiederverwendet.

> **Wichtig:** Eine Auswahl enthält nur einen Stoff („Anderes Fluid“); das Diagramm muss zum festgelegten Stoff gehören. Verwendbar sind die Gültigkeiten `valid`, `partially_valid` und `synthetic_substitute`; andere Zustände weist „Zustand nicht darstellbar“ ab. Werte sind molar (z. B. h in J/mol).

### 7.4 Vergleichsdiagramm und Projektion

**Vergleichsdiagramm:** **Vergleichsdiagramm öffnen …** öffnet das Fenster **ThermoSurface – Zustandsvergleich (3D)**. Mit **x-Achse:**, **y-Achse:**, **z-Achse:** je eine Größe aus T, p, v, h, s, u, f, g wählen (Voreinstellung p, v, T; eine bereits belegte Größe tauscht die Achsen). Punkte erscheinen nummeriert und in der Farbe ihres Ursprungsdiagramms, aufeinanderfolgende darstellbare Punkte sind verbunden. p und v werden als lg(·) gezeigt, solange alle Werte > 0, sonst linear mit Hinweis im Titel; Energien in kJ/mol. Eine orange Zeile unter dem Diagramm nennt nicht darstellbare Punkte. Das Fenster aktualisiert sich bei jeder Änderung der Auswahl.

**Projektion** (Bericht, Kap. 5.4.3):

1. Mindestens einen Punkt wählen.
2. Unter **Zieldiagramm:** ein Diagramm wählen (Standard p-v-T).
3. **Ausgewählte Punkte auf 3D-Fläche anzeigen** klicken; ein fehlendes Zieldiagramm wird automatisch ausgewählt und berechnet.
4. Die Zeile darunter meldet „n von N Zuständen auf … darstellbar.“; der Tooltip nennt Gründe für übersprungene Punkte (anderer Stoff, homogene Fortsetzung, außerhalb des Ausschnitts bzw. sichtbaren Flächenbereichs, Zweiphasenfläche ausgeblendet).
5. Ausblenden: **Punkte auf 3D-Fläche ausblenden**.

### 7.5 f-v-T: Tangente und 2D-Schnitt

**Position:** Gruppe **Phasengleichgewicht / Tangente** (nur bei aktivem, berechnetem f-v-T; Bericht, Kap. 4.2.8 und 5.4.1).

1. **Gemeinsame Tangente anzeigen** anhaken; die übrigen Elemente werden frei.
2. Temperatur im Feld **Temperatur [K]:** (reduziert: **Temperatur T_r [-]:**) oder mit dem Schieberegler (0,1 K) einstellen; Bereich: niedrigster berechneter unterkritischer Wert bis knapp unter Tc.
3. Optionen: **Schnittebene im 3D-Diagramm anzeigen** (halbtransparente Ebene bei der Temperatur), **2D-Isothermenschnitt anzeigen** (andockbares Fenster **f-v-T-Isothermenschnitt** mit Matplotlib-Werkzeugleiste), **Homogene EOS-Fortsetzung im 2D-Schnitt** (Standard an, graue Kurven).
4. Das Textfeld nennt T, p_sat, v_l, v_v, g bzw. g_m, μ und |Δμ|; im 3D-Diagramm erscheint die Tangente als hellgrüne Linie.
5. Ausblenden: **Gemeinsame Tangente anzeigen** abwählen (schließt auch den 2D-Schnitt).

> **Hinweis:** Die Aktualisierung erfolgt mit kurzer Verzögerung. Meldungen: „Tangente nicht verfügbar: …“, „Homogene Fortsetzung nicht verfügbar: …“.

---

## 8. Exportfunktionen

Die Schaltflächen liegen in der Gruppe **Darstellungsebenen** und beziehen sich auf das **aktive** Diagramm; ohne fehlerfrei dargestelltes Ergebnis sind sie gesperrt. Verfahren und Inhalte: Bericht, Kap. 4.5 und 5.2.7.

| Schaltfläche | Format | Verfügbar | Bedienung |
|---|---|---|---|
| **Homogene Flächen exportieren (CSV)** | `.csv` (UTF-8) | nur p-v-T | Klicken, Datei wählen (Vorschlag `homogene_flaechen.csv`). Spalten: `surface`, `T_K`, `v_m3_per_mol`, `p_Pa`, `source` (`HEOS`/`Ersatz`), `stability`, `display`, `filter`, `eval_status`; Gleichgewichtsfläche nicht enthalten |
| **Oberflächen als STL exportieren** | `.stl` | alle | Klicken, im Dialog **STL-Oberflächen auswählen** Flächen anhaken (**Einphasenflächen**, **Zweiphasenfläche**, **Metastabile Flüssigkeit**, **Metastabiler Dampf**, **Instabile HEOS-Fläche**, **Ersatzfläche (Modell)**; sichtbare sind vorbelegt), **OK**, Datei wählen (Vorschlag `<Stoff>_<Diagramm>.stl`) |
| **Bericht als PNG + PDF exportieren** | `.png` + `.pdf` | alle | Ansicht einstellen, klicken, Namen wählen (Vorschlag `<Stoff>_<Diagramm>_<Datum>_<Uhrzeit>`). PNG in dreifacher Fensterauflösung; PDF (A4 quer) mit Titel und Bild, danach Berichtsdaten |

Einschränkungen:
- STL enthält die dargestellte Form in dimensionslosen Modellkoordinaten (Bericht, Tabelle 4), ohne Einheiten; ein begrenzter **Ansichtsbereich** wirkt sich aus. Ohne gewählte Fläche meldet „Wähle mindestens eine Oberfläche aus.“
- Bestehende Berichte werden nie überschrieben (Anhang `_1`, `_2` …). Der Bericht erfasst nur den aktiven Viewport.
- Ändert sich das Ergebnis während des Dialogs, erscheint „Der aktive Viewport oder sein Ergebnis wurde geändert.“
- Keine Exportfunktion für Rohdaten der Gleichgewichtsflächen, Isolinien oder das Vergleichsdiagramm; der 2D-Schnitt lässt sich über die Matplotlib-Werkzeugleiste speichern.

---

## 9. Erweiterte Einstellungen über die config.yaml

### 9.1 Grundlagen

**Speicherort:** `config.yaml` neben `main.py` in `01_Programm` (EXE-Kopie: [1.2](#12-anwendung-starten)). Die Oberfläche schreibt nie in diese Datei.

| Abschnitt | Wirksam ab |
|---|---|
| `thermodynamics`, `representation`, `limits`, `state_cache`, `grid_points_creation`, `visu_points_creation` | **Programmneustart** |
| `diagram_settings.<Diagramm>` | nächste **Berechnung starten** (Datei wird bei jeder Berechnung neu gelesen) |
| `diagram_settings.<Diagramm>.isolines` | Berechnung: wie oben, solange die Isolinienfelder des Diagramms in der Oberfläche nicht verändert wurden; Anzeige der Startwerte: **Neustart** |

> **Wichtig:** Empfehlung: nach jeder Änderung neu starten und vorher eine Sicherungskopie anlegen. Pflichtabschnitte sind `thermodynamics`, `grid_points_creation`, `visu_points_creation`, `limits`; optional sind `representation`, `state_cache`, `diagram_settings`.

**YAML-Regeln:** Einrückung mit Leerzeichen (keine Tabulatoren), Kommentare mit `#`, Wahrheitswerte `true`/`false`, Texte in Anführungszeichen. Zahlen in Exponentialschreibweise erkennt YAML nur mit Dezimalpunkt **und** vorzeichenbehaftetem Exponenten: `0.8e-5`, `1.0e+6` sind Zahlen, `1e-5`, `1.0e6`, `5e+6` Text. Text wird bei Rasterwerten, Isolinienwerten und `T_min`, `T_max`, `p_min`, `p_max`, `v_min`, `v_max` automatisch in Zahlen umgewandelt; sonst Dezimalschreibweise verwenden. **Ganzzahlparameter** (`max_points`, `max_ram_states`, `n_*`, `*_points`) als reine Ganzzahl schreiben.

> **Achtung:** Fehler in den Startabschnitten verhindern den Start (Fehlerdialog bzw. Konsole). Fehler in `diagram_settings` melden „Berechnung fehlgeschlagen“ bei **Berechnung starten**.

### 9.2 Allgemeine Einstellungen

| Parameter | Funktion | Standard | Zulässig, Einheit | Auswirkung und Wechselwirkungen | Oberfläche / Neustart |
|---|---|---|---|---|---|
| `thermodynamics.stoff` | Startstoff | `"Water"` | CoolProp-Reinstoffname | Vorauswahl bei **Stoff (Auswahl):**. Die Rasterwerte der Datei gelten für Wasser: bei anderem Stoff **Stoff festlegen** klicken | ja (**Stoff (Auswahl):**) / ja |
| `thermodynamics.model` | Modell | `"heos"` | nur `"heos"` | anderer Wert bricht den Start ab; sonst keine Wirkung | nein / ja |
| `representation.quantity_mode` | Startmodus Größendarstellung | `"physical"` | `"physical"`, `"reduced"` | fehlt: `physical`; ungültig: Warnung und `physical` | ja (**Größendarstellung:**) / ja |
| `limits.max_points` | Obergrenze für Punktzahlen | `1000000` | Ganzzahl ≥ 2 (kein `1e6`) | begrenzt Raster, Isolinienstützstellen, Dampfgehalt-Punkte, homogene Flächen und Eingabefelder; Überschreitung ergibt Fehlermeldungen | indirekt / ja |
| `limits.cache_max_mb` | Budget des Ergebnis-Zwischenspeichers | `2048` | Zahl, MB | älteste Ergebnisse werden verdrängt und bei Bedarf neu berechnet (Meldung in der Statuszeile) | nein / ja |
| `limits.cache_warn_mb` | Warnschwelle | `1536` | Zahl, MB, ≤ `cache_max_mb` | Warnmeldung in der Statuszeile | nein / ja |
| `state_cache.max_ram_states` | Zustandscache des Zustandsvergleichs (RAM) | `5000` | Ganzzahl | nur Geschwindigkeit bei wiederholter Punktwahl | nein / ja |
| `state_cache.disk_enabled` | Festplattencache | `false` | `true`/`false` | benötigt `h5py`, sonst Cache nur im RAM (Protokollwarnung) | nein / ja |
| `state_cache.disk_path` | Cachedatei | `"cache/thermosurface_states.h5"` | Pfad, relativ zur `config.yaml` oder absolut | eine Datei, wird bei Bedarf angelegt | nein / ja |
| `state_cache.disk_threshold` | Schreibschwelle | `1000` | Ganzzahl | ab dieser Zahl Zustände je Stoff und Raster wird geschrieben, ferner beim Beenden | nein / ja |

### 9.3 grid_points_creation und visu_points_creation

Alle Werte sind Zahlen in SI-Einheiten (K, m³/mol, Pa). **Stoff festlegen** überschreibt die Bereiche stoffabhängig ([2.1](#21-stoff-auswählen-und-festlegen)). Alle Parameter dieses Abschnitts: Neustart erforderlich.

**`grid_points_creation.isotherm_grid`** – p-v-T-Zustandsfläche (aktiv; in der Oberfläche einstellbar, [3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t)):

| Parameter | Standard | Zulässig, Einheit | Auswirkung und Wechselwirkungen |
|---|---|---|---|
| `T_start_isotherm`, `T_stop_isotherm` | 600.0, 1200.0 | > 0, K; Tc eingeschlossen, innerhalb der HEOS-Grenzen | Temperaturgrenzen der Fläche |
| `T_step_isotherm` | 10 | > 0, K | Zeilenabstand; vereinigt mit den Zeilen von `binodale_visu` und Tc |
| `v_start_isotherm`, `v_stop_isotherm` | 0.8e-5, 6.0e-4 | > 0, m³/mol, Start < Stop | Volumengrenzen (linear: Stop exklusiv, log: inklusiv) |
| `v_step_isotherm` | 5.0e-6 | > 0, m³/mol | nur bei `v_spacing: "linear"` wirksam (wird bei `log` weiter geprüft) |
| `v_spacing` | `"linear"` (nicht in Datei) | `"linear"`, `"log"` | Volumenraster |
| `v_points` | 1000 (nicht in Datei) | Ganzzahl 2 … `max_points` | Punktzahl bei `log` |

**`grid_points_creation.spinodale_grid`** (aktiv, nur Datei):

| Parameter | Standard | Zulässig | Auswirkung und Wechselwirkungen |
|---|---|---|---|
| `T_start_spinodal`, `T_stop_spinodal` | 580.0, 647.0 | K | wirksamer Bereich = Schnitt mit `spinodale_visu` |
| `n_T` | 250 | Ganzzahl 2 … 10000 | Temperaturstützstellen des Dampfspinodal-Solvers; fehlt `n_T`, gilt das ältere Verfahren |
| `n_scan` | 200 | Ganzzahl 16 … 10000 | Dichtestützstellen je Temperatur, auch für homogene Flächen; `n_T · n_scan` ≤ 2 000 000 |
| `residual_tolerance` | 1.0e-8 | 0 < Wert ≤ 1e-2 | interne Solvertoleranz; kleiner = strenger, evtl. weniger Punkte |

**`visu_points_creation`** (Darstellungsraster; nicht in der Oberfläche einstellbar). Alle `*_start_*` < `*_stop_*`, Schrittweiten > 0. Bei Verwendung von `diagram_settings.pvt.isolines` (Standard) bestimmen die Bereiche die Isolinien-Domäne ([5.1](#51-isolinienwerte-festlegen)).

| Parameter | Standard | Einheit | Funktion und Wechselwirkungen |
|---|---|---|---|
| `isotherm_visu.T_start_isotherm`, `T_stop_isotherm` | 580.0, 1200.0 | K | Bereich der Isothermenwerte |
| `isotherm_visu.v_start_isotherm`, `v_stop_isotherm`, `v_step_isotherm` | 1.8e-5, 6.0e-4, 5.0e-6 | m³/mol | Volumenbereich und Standardauflösung der Isothermenkurven; optional `v_spacing`, `v_points` |
| `isochore_visu.v_start_isochore`, `v_stop_isochore` | 2.3e-5, 6.0e-4 | m³/mol | Bereich der Isochorenwerte |
| `isochore_visu.T_start_isochore`, `T_stop_isochore`, `T_step_isochore` | 580.0, 701.0, 4.0 | K | Temperaturbereich und Schrittweite der Isochorenkurven |
| `isobare_visu.p_start_isobare`, `p_stop_isobare` | 8.0e6, 28.0e6 | Pa | Bereich der Isobarenwerte |
| `isobare_visu.T_start_isobare`, `T_stop_isobare`, `T_step_isobare` | 580.0, 701.0, 4.0 | K | Temperaturbereich und Schrittweite der Isobarenkurven |
| `binodale_visu.T_start_sat`, `T_stop_sat`, `T_step_sat` | 580.0, 647.0, 2.0 | K | Temperaturzeilen von Siede-/Taulinie, Zweiphasen- und Zustandsfläche; Zeilen × `Q_points` ≤ `max_points` |
| `spinodale_visu.T_start_spinodal`, `T_stop_spinodal` | 580.0, 647.0 | K | sichtbarer Temperaturbereich der Spinodalen |
| `two_phase_visu.Q_points` | 40 | Ganzzahl ≥ 2 | Dampfgehalt-Stützstellen der Zweiphasenfläche, gilt für **alle** Diagramme |
| `two_phase_visu.p_start_twophase`, `p_stop_twophase` | 5.0e6, 2.2064e7 | Pa | Druckfenster der p-v-T-Zweiphasenfläche; **Stoff festlegen** setzt Auto-Werte; fehlen beide, wird nicht abgeschnitten |

### 9.4 Abgrenzung: Oberfläche und config.yaml

| Einstellung | Oberfläche | `config.yaml` |
|---|---|---|
| Stoff, Größendarstellung | ja | Startwert |
| p-v-T-Raster `isotherm_grid` | ja | Startwerte |
| `visu_points_creation`, `spinodale_grid`, `Q_points`, Druckgrenzen der Zweiphasenfläche | nur indirekt (**Stoff festlegen**) | ja |
| Isolinienwerte, Verteilung, Abtastung | ja | Startwerte; `max_levels` nur Datei |
| Rasterfeinheit und Bereiche der übrigen Diagramme, `include_*`, Punktzahlen homogener Flächen, Druckachse | nein | ja |
| Ebenen, Gitter, Ansichtsbereich, Beschriftungen | ja | nein |
| Speichergrenzen, Zustandscache | nein | ja |
| Farben, Transparenzen, Anzeigeeinheiten | nein | nein |

### 9.5 diagram_settings

`diagram_settings` enthält je Diagramm einen Eintrag (`pvt`, `pht`, `pst`, `hsp`, `uvt`, `gpt`, `fvt`). Außer bei p-v-T werden die Schlüssel als Berechnungsparameter übergeben: **unbekannte Schlüssel führen zu „unexpected keyword argument“**. `n_quality` ist verboten (nur `two_phase_visu.Q_points`). Wirksam ab der nächsten Berechnung.

**Isolinienvorgaben** `isolines` (in jedem Diagramm), je Familie `isothermen`, `isochoren`, `isobaren`:

```yaml
isolines:
  isothermen: {start: auto, stop: auto, factor: 1.1}
  isochoren:  {start: auto, stop: auto, factor: 1.5}
  isobaren:   {start: auto, stop: auto, factor: 1.5}
```

| Schlüssel | Standard | Zulässig, Einheit | Funktion |
|---|---|---|---|
| `start`, `stop` | `auto` | `auto`, `0` oder Zahl > 0; **SI**: K, m³/mol, **Pa** | Linienbereich; `auto` = Diagrammgrenze |
| `mode` | `geometric` | `geometric`, `linear` | Bildungsgesetz |
| `factor` | 3.14 (Datei: 1.1 / 1.5 / 1.5) | Zahl > 1 | Faktor, nur `geometric` |
| `step` | – | Zahl > 0 | Schrittweite, Pflicht bei `linear` |
| `max_levels` | 200 | Ganzzahl 1 … 10000 | Höchstzahl der Linien je Familie |
| `sampling.mode` | `legacy` | `legacy`, `points` | Standardabtastung oder feste Punktzahl |
| `sampling.points` | – | Ganzzahl 2 … `max_points` | Punkte je Kurve, Pflicht bei `points` |
| `sampling.quality_points` | – | Ganzzahl 2 … `max_points` | Zusatzstützstellen im Zweiphasengebiet (nicht g-p-T) |

> **Achtung:** Isobaren stehen in der Datei in **Pa**, in der Oberfläche in **MPa**. Unbekannte Schlüssel in `isolines` melden „… unbekannte Schluessel …“. Fehlt bei p-v-T der Abschnitt, gelten die Isolinienwerte der Darstellungsraster (Legacy); ein ungültiger Abschnitt wird beim Start durch Standardwerte ersetzt (Warnung).

**Parameter je Diagramm** (Datei-Standard = Wert in der ausgelieferten `config.yaml`; „fehlt“ = Wert bei fehlendem Eintrag):

| Parameter | Gilt für | Funktion | Datei-Standard / fehlt | Zulässig, Einheit | Auswirkung |
|---|---|---|---|---|---|
| `pressure_axis` | pvt; gpt | Druckachse | pvt `"asinh"` / `"log"`; gpt `"log"` / `"log"` | `"log"`, `"asinh"`, `"linear"`, `"symlog"` | [6.2](#62-achsen-und-druckachse); in fvt unzulässig |
| `auto_pressure_axis` | pvt; gpt | automatisch `log` → `symlog` | pvt `true` / `true`; gpt `false` / `false` | `true`/`false` | nur bei `log` wirksam, mit Hinweis |
| `include_homogeneous` | pvt, gpt, fvt | homogene Flächen (und Ersatzfläche in pvt) berechnen | `true` / `true` | `true`/`false` | bei `false` fehlen **Metastabile …**, **Instabile Fortsetzung**, **Ersatzfläche**; in p-v-T bleibt **Spinodale** (älteres Verfahren), CSV ohne auswertbare Knoten; in gpt/fvt fehlt auch **Spinodale** |
| `homogeneous_points` | pvt, gpt, fvt | Punkte je Temperaturzeile | pvt `200` / 20; gpt, fvt `20` / 20 | Ganzzahl 3 … 1000; pvt: Zeilen × Punkte × 3 ≤ `max_points` | mehr = feiner, deutlich langsamer |
| `include_unstable` | pvt, gpt, fvt | instabile Fortsetzung | pvt `true` / **`false`**; gpt, fvt `true` / `true` | `true`/`false` | ohne: **Instabile Fortsetzung (HEOS)** nicht verfügbar |
| `unstable_scan_points` | pvt | Suchpunkte je Isotherme | `256` / 256 | Ganzzahl | nur bei `include_unstable: true` |
| `include_replacement`, `replacement_points` | pvt | Ersatzfläche, Punkte je Zeile | `true`, `40` / `true`, 40 | `true`/`false`; Ganzzahl (3 … 1000) | ohne: **Ersatzfläche …** nicht verfügbar |
| `critical_refinement_rows` | pvt | Zusatzzeilen nahe Tc (nur homogene Flächen) | `4` / **`0`** | Ganzzahl ≥ 0, 0 = aus | dichter am kritischen Punkt |
| `close_critical_point` | pvt | Flächenschluss am kritischen Punkt | `false` / `false` | `true`/`false` | wirkt nur bei bestätigter Annäherung |
| `n_T_sub`, `n_T_super` | pht, pst, hsp, uvt, gpt, fvt | unter-/überkritische Temperaturzeilen | in der Datei nur hsp, uvt, gpt, fvt: 45, 25 / 45, 25 | Ganzzahl 2 … `max_points` | Auflösung entlang T |
| `n_p` | pht, pst, hsp, gpt | Druckstützstellen je Zeile | hsp, gpt: 41 / 41 | Ganzzahl 2 … `max_points` | Auflösung entlang p |
| `n_v` | uvt, fvt | Volumenstützstellen je Zeile | 41 / 41 | Ganzzahl 2 … `max_points` | Auflösung entlang v |
| `critical_refinement` | pht, pst, hsp, uvt, gpt, fvt | Verdichtung der Zeilen zu Tc | hsp, uvt, gpt, fvt: 1.5 / 1.5 | Zahl ≥ 1 (1 = gleichmäßig) | größer = dichter nahe Tc |
| `include_isolines` | pht, pst, hsp, uvt, gpt, fvt | Isolinien berechnen | `true` / pht **`false`**, übrige `true` | `true`/`false` | bei `false` Isolinienebenen ausgegraut |
| `T_min`, `T_max` | pht, pst, hsp, uvt, gpt, fvt | Temperaturgrenzen | nicht in Datei / automatisch (ca. 0,75·Tc, 1,2·Tc) | K; Ttr < `T_min` < Tc < `T_max` | begrenzt die Fläche |
| `p_min`, `p_max` | pht, pst, hsp, gpt | Druckgrenzen | nicht in Datei / automatisch (min. aus 0,02·pc und 0,25·p_sat(`T_min`); 2·pc) | Pa; 0 < `p_min` < p_sat(`T_min`) < pc < `p_max` | begrenzt die Fläche |
| `v_min`, `v_max` | uvt, fvt | Volumengrenzen | nicht in Datei / automatisch | m³/mol | begrenzt die Fläche |

Die Gesamtpunktzahl (bei Druckraster u. a. 2·(`n_T_sub`+1)·`n_p` + (`n_T_super`+1)·(2·`n_p`−1) + (`n_T_sub`+1)·(`Q_points`+2)) darf `limits.max_points` nicht überschreiten.

> **Achtung:** In pht, pst, hsp und uvt sind `include_homogeneous`, `include_unstable`, `homogeneous_points` und `pressure_axis` unzulässig, in fvt `pressure_axis`; sie führen zu einer Fehlermeldung.

### 9.6 Nicht konfigurierbare und inaktive Einstellungen

**Nicht konfigurierbar** (weder Oberfläche noch Datei): Farben, Linienstärken und Transparenzen ([6.4](#64-gitter-farben-und-weitere-einstellungen)), Anzeigeeinheiten und Achsenzuordnung (keine freien Skalierungsfaktoren; einzige Achsentransformation: Druckachse, [6.2](#62-achsen-und-druckachse)), die Stoffliste des Auswahlfelds (nur der Startstoff ist frei wählbar), Fenstergröße, Diagnosemodus (Konsolenausgaben, im Programmcode fest).

**Ohne aktive Funktion:**

| Parameter | Status |
|---|---|
| `thermodynamics.model` | wird nur geprüft |
| `grid_points_creation.isochore_grid.*`, `isobare_grid.*`, `binodale_grid.*` | keine Wirkung auf Berechnung oder Darstellung; werden nur geprüft, von **Stoff festlegen** überschrieben und gehen in den Cache-Schlüssel ein. Die wirksamen Sättigungszeilen stammen aus `binodale_visu` |
| `visu_points_creation.isotherm_visu.T_step_isotherm`, `isochore_visu.v_step_isochore`, `isobare_visu.p_step_isobare`, `isotherm_visu.n_isotherms` | nur im Legacy-Pfad (ohne `diagram_settings.pvt.isolines`) wirksam; müssen aber gültig (> 0) bleiben |
| Kommentar „nur fuer h-s-p und u-v-T“ über `diagram_settings` | veraltet: gilt für alle Diagramme |
| Kommentar „Alternative: "asinh"“ bei `pvt.pressure_axis` | missverständlich: `"asinh"` ist der **aktive** Wert |

Alle übrigen Parameter sind aktiv.

### 9.7 Vorher-Nachher-Beispiele

**Anderer Startstoff** (danach **Stoff festlegen** klicken) und **Start mit reduzierten Größen:**

```yaml
# vorher
thermodynamics:
  stoff: "Water"
representation:
  quantity_mode: "physical"
# nachher
thermodynamics:
  stoff: "CO2"
representation:
  quantity_mode: "reduced"
```

**Feinere p-v-T-Fläche** bzw. **logarithmisches Volumenraster:**

```yaml
# vorher
isotherm_grid:
  T_step_isotherm : 10
  v_step_isotherm : 5.0e-6
# nachher (feiner)
isotherm_grid:
  T_step_isotherm : 5
  v_step_isotherm : 2.5e-6
# nachher (logarithmisch; v_step_isotherm wird nicht verwendet)
isotherm_grid:
  T_step_isotherm : 10
  v_step_isotherm : 5.0e-6
  v_spacing: "log"
  v_points: 400
```

**Druckachse von p-v-T ändern:**

```yaml
# vorher
diagram_settings:
  pvt:
    pressure_axis: "asinh"
# nachher (p <= 0 wird bei "log" automatisch auf "symlog" umgestellt)
diagram_settings:
  pvt:
    pressure_axis: "log"
    auto_pressure_axis: true
```

**Isolinien** (dichtere Isothermen, lineare Isobaren in Pa mit fester Punktzahl, mehr als 200 Linien):

```yaml
# vorher
isolines:
  isothermen: {start: auto, stop: auto, factor: 1.1}
  isobaren:   {start: auto, stop: auto, factor: 1.5}
# nachher
isolines:
  isothermen: {start: auto, stop: auto, factor: 1.05}
  isobaren:   {start: 1.0e+7, stop: 2.5e+7, mode: linear, step: 5.0e+6,
               sampling: {mode: points, points: 150, quality_points: 60}}
# Isothermen im 2-K-Abstand (ohne max_levels: Fehler "Mehr als max_levels=200 ...")
  isothermen: {start: auto, stop: auto, mode: linear, step: 2.0, max_levels: 400}
```

**Homogene Flächen schneller berechnen:**

```yaml
# vorher
  pvt:
    homogeneous_points: 200
    include_unstable: true
# nachher
  pvt:
    homogeneous_points: 60
    include_unstable: false
```

**Zusatzdiagramme:** feineres Raster, begrenzter Temperaturbereich:

```yaml
# vorher
  hsp:
    n_T_sub: 45
    n_p: 41
  pht:
    include_isolines: true
# nachher
  hsp:
    n_T_sub: 60
    n_p: 61
  pht:
    include_isolines: true
    T_min: 450.0     # K
    T_max: 900.0     # K
```

**Zweiphasenfläche und Spinodalen** (`visu_points_creation` bzw. `grid_points_creation`):

```yaml
# vorher
two_phase_visu:
  Q_points: 40
  p_stop_twophase: 2.2064e7
spinodale_grid:
  n_T: 250
# nachher
two_phase_visu:
  Q_points: 80
  p_stop_twophase: 1.8e+7
spinodale_grid:
  n_T: 400
```

**Speicher und Zustandscache** (für `disk_enabled` zuvor `pip install h5py`):

```yaml
# vorher
limits:
  cache_max_mb: 2048
  cache_warn_mb: 1536
state_cache:
  disk_enabled: false
# nachher
limits:
  cache_max_mb: 4096
  cache_warn_mb: 3072
state_cache:
  disk_enabled: true
```

---

## 10. Beschreibung der einzelnen Funktionen

Kompaktübersicht aller Bedienelemente. Die **Position** ist die Gruppe der Seitenleiste (Überschrift der Tabelle); Details stehen in den verlinkten Kapiteln.

### 10.1 Position: Modellkonfiguration

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| **Darstellung:** | Eintrag wählen | `Einzel` (Standard), `Mehrfach` | Ansicht wird geleert, Daten bleiben im Cache; gesperrt während einer Berechnung ([2.2](#22-diagrammtyp-wählen-und-mehrere-diagramme-darstellen)) |
| **Stoff (Auswahl):** | Eintrag wählen, danach **Stoff festlegen** | zehn Stoffe ([2.1](#21-stoff-auswählen-und-festlegen)) | wirkt erst nach **Stoff festlegen** und **Berechnung starten** |
| **Größendarstellung:** | Eintrag wählen | **Physikalische Größen**, **Reduzierte Größen** | stellt Ein-/Ausgabe um, keine Neuberechnung ([6.1](#61-physikalische-und-reduzierte-größen)) |
| **Stoff festlegen** | klicken | – | belegt p-v-T-Bereiche stoffabhängig neu, **Stoffdaten:** zeigt Tc, pc, vc, Ttr; löscht bei Stoffwechsel die Punktauswahl |
| **Automatische Werte zurücksetzen** | klicken (nur p-v-T) | – | stellt automatische Rasterwerte wieder her ([3.2](#32-automatische-und-manuelle-einstellungen)) |
| **Diagrammtyp:** | Eintrag wählen, **Berechnung starten** | sieben Diagramme | nur bei `Einzel` sichtbar; Anzeige wechselt erst nach **Berechnung starten** |
| **Diagramme:** | Kästchen anhaken | je Diagramm eines, mindestens eines | nur bei `Mehrfach`; sonst „Kein Diagramm ausgewählt“ |
| **Stoffdaten:** | nur Anzeige | – | zeigt vor der ersten Anpassung „Startwerte aus config.yaml; noch nicht automatisch angepasst“, danach kritische Daten (physikalische Einheiten) |

### 10.2 Position: Berechnung starten

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| **Berechnung starten** | klicken, Fortschritt abwarten | liest Raster, Isolinienvorgaben und `config.yaml` | berechnet und zeigt alle gewählten Diagramme; Ergebnisse werden zwischengespeichert; kein Abbruch ([3.3](#33-übernahme-und-neuberechnung)) |

### 10.3 Position: Darstellungsebenen

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| Ebenen-Kästchen | an-/abwählen | zwölf Ebenen ([4.2](#42-übersicht-der-ebenen)) | sofortige Anzeigeänderung; ausgegraut = nicht berechnet; **Instabile Fortsetzung** und **Ersatzfläche** schließen sich aus |
| **Oberflächengitter anzeigen** | an-/abwählen | an (Standard) / aus | Gitterlinien des aktiven Diagramms ([6.4](#64-gitter-farben-und-weitere-einstellungen)) |
| **Homogene Flächen exportieren (CSV)** | klicken, Datei wählen | Dateiname | nur p-v-T ([8](#8-exportfunktionen)) |
| **Oberflächen als STL exportieren** | klicken, Flächen anhaken, **OK**, Datei wählen | Flächenauswahl | Modellkoordinaten, Ansichtsbereich wirkt sich aus |
| **Bericht als PNG + PDF exportieren** | klicken, Namen wählen | Dateiname | zwei Dateien, nie überschrieben |

### 10.4 Position: Berechnung: Zustandsfläche (nur p-v-T)

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| Temperatur- und Volumenfelder | Werte eintragen | **Temperatur von/bis [K]**, **Temperaturabstand [K]**, **Volumen von [m³/mol]**, obere Volumengrenze, **Volumenabstand [m³/mol]** | Neuberechnung beim nächsten Start; Tc muss eingeschlossen sein ([3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t)) |
| **Volumenraster (linear/log)**, **v-Punkte (nur log)** | Eintrag wählen, Punktzahl eintragen | `Linear`/`Logarithmisch`; 2 … `max_points` | `Linear` aktiviert **Volumenabstand**, `Logarithmisch` **v-Punkte** |

### 10.5 Position: Ansichtsbereich (nur Darstellung)

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| **Ansichtsbereich manuell begrenzen** | anhaken, sechs Grenzen eintragen | x/y/z von–bis in Anzeigeeinheiten bzw. reduziert | aktiviert die Eingabe; p-v-T startet vorbelegt ([6.3](#63-ansichtsbereich-begrenzen)) |
| **Ansicht anwenden** | klicken | – | schneidet die Geometrie ab, passt Achsen und Kamera an; bei Fehlern roter Hinweis |
| **Zurücksetzen** | klicken | – | vollständige Darstellung, Grenzen verworfen |
| **Standardkamera** | klicken | – | Kamera zurück, Begrenzung bleibt |
| **Darstellung neu aufbauen** | klicken | – | neuer Renderer aus den vorhandenen Daten (bei Darstellungsfehlern) |

### 10.6 Position: Isolinien – Linienwerte und Auflösung

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| Reiter **Isothermen** / **Isochoren** / **Isobaren** | anklicken | drei Familien | zeigt die Felder der Familie ([5.1](#51-isolinienwerte-festlegen)) |
| **Verteilung der Linienwerte** | **Linear** oder **Geometrisch** anklicken | Standard `Geometrisch` | blendet Schrittweite bzw. Progressionsfaktor ein |
| Startwert, Endwert, Progressionsfaktor, Schrittweite | Werte eintragen, `Auto` = 0 | siehe [5.1](#51-isolinienwerte-festlegen) | Vorschau sofort, Wirkung nach **Berechnung starten**; Isobaren in MPa, Isochoren in m³/mol, Isothermen in K |
| **Kurvenabtastung**, **Zusätzliche Stützstellen im Zweiphasengebiet** | Option wählen, Punktzahl eintragen | **Standardauflösung**/**Benutzerdefiniert**; ≥ 2 bzw. 0 | Punktzahl je Kurve ([5.2](#52-auflösung-der-einzelnen-isolinien)); Limit `max_points` |
| **Bericht der letzten Berechnung** | an-/abschalten | – | Isolinienstatistik; erst nach einer Berechnung sichtbar |
| **Isolinien beschriften** | Einträge anhaken | je berechneter Isotherme/Isobare | schwarze Beschriftung, nur bei eingeblendeter Ebene |

### 10.7 Position: Zustandsvergleich

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| **Vergleichsmodus aktiv …** | anhaken, auf Flächen klicken | ein/aus | Einfachklick wählt einen nummerierten Punkt; Doppelklick maximiert, Ziehen dreht ([7.3](#73-zustandsvergleich-und-point-picker)) |
| Punktliste, **Löschen**, **Alle zurücksetzen**, **▲**, **▼** | Zeile markieren, Schaltfläche klicken | – | verwaltet Liste, Marker und Verbindungsreihenfolge; Nummern werden nicht wiederverwendet |
| **Vergleichsdiagramm öffnen …** | klicken, im Fenster Achsen wählen | **x-Achse:**, **y-Achse:**, **z-Achse:** je T, p, v, h, s, u, f, g | 3D-Darstellung der Punkte mit Legende und Warnungen ([7.4](#74-vergleichsdiagramm-und-projektion)) |
| **Zieldiagramm:**, **Ausgewählte Punkte auf 3D-Fläche anzeigen** / **Punkte auf 3D-Fläche ausblenden** | Ziel wählen, klicken | alle sieben Diagramme | fehlendes Ziel wird berechnet; Meldung „n von N Zuständen … darstellbar“ |

### 10.8 Position: Phasengleichgewicht / Tangente (nur f-v-T)

| Funktion | Bedienung | Einstellungen | Auswirkung und Hinweise |
|---|---|---|---|
| **Gemeinsame Tangente anzeigen** | anhaken | ein/aus | hellgrüne Tangente im 3D-Diagramm, Kennwerte im Textfeld; schaltet die übrigen Elemente frei ([7.5](#75-f-v-t-tangente-und-2d-schnitt)) |
| **Temperatur [K]:** und Schieberegler | Wert eintragen oder Regler ziehen | niedrigster unterkritischer Wert bis knapp unter Tc, Schritt 0,1 K | Tangente, Ebene und 2D-Schnitt folgen; sonst „Tangente nicht verfügbar: …“ |
| **Schnittebene im 3D-Diagramm anzeigen**, **2D-Isothermenschnitt anzeigen**, **Homogene EOS-Fortsetzung im 2D-Schnitt** | anhaken | je ein/aus (Fortsetzung Standard an) | Ebene im 3D-Diagramm; andockbares Fenster **f-v-T-Isothermenschnitt**; graue Fortsetzungskurven |

### 10.9 Position: Diagrammbereich

| Funktion | Bedienung | Auswirkung und Hinweise |
|---|---|---|
| Drehen, Verschieben, Zoomen | linke / mittlere Maustaste ziehen, Mausrad | Ticks passen sich an; **Standardkamera** setzt zurück ([7.1](#71-kamera-und-zustandswerte)) |
| Hover | Mauszeiger über eine Fläche | Zustandswerte und Herkunft in der Statuszeile |
| Aktivieren, Maximieren, **◀ Zurück zur Mehrfachansicht** | Klick / Doppelklick auf die Kopfzeile, Schaltfläche | nur Mehrfachmodus, keine Neuberechnung ([7.2](#72-aktives-diagramm-und-maximieren)) |
| Orientierungswürfel | Seite anklicken | animierte Standardansicht |

---

## 11. Fehlerbehebung

### 11.1 Das Programm startet nicht

- **Mögliche Ursachen:** keine Internetverbindung beim ersten Start der EXE; fehlende Pakete; Fehler in `config.yaml` (Syntax, fehlender Pflichtabschnitt, `thermodynamics.model` ≠ `heos`, `limits.max_points` keine Ganzzahl); fehlender OpenGL-Treiber.
- **Behebung:** 1. Fehlerdialog und Protokoll `Start-<Nr>.log` lesen. 2. Internet herstellen bzw. `python -m pip install -r requirements.txt`. 3. `ThermoSurface.exe --check` ausführen; `config.yaml` mit der Sicherungskopie vergleichen ([9.1](#91-grundlagen)). 4. Grafiktreiber aktualisieren.

### 11.2 Ein Diagramm wird nicht angezeigt oder erscheint leer

- **Mögliche Ursachen:** **Berechnung starten** nicht ausgeführt (nach Diagrammwechsel oder Wechsel `Einzel`/`Mehrfach`); Fehlerdialog; **Ansichtsbereich** begrenzt (p-v-T startet für Wasser vorbelegt); Ebenen ausgeblendet; Darstellungsfehler.
- **Behebung:** 1. **Berechnung starten** klicken. 2. Fehlermeldung lesen ([11.3](#113-die-berechnung-bricht-mit-einer-fehlermeldung-ab)). 3. **Zurücksetzen** unter **Ansichtsbereich (nur Darstellung)**. 4. **Zustandsoberfläche** einschalten. 5. **Darstellung neu aufbauen**, **Standardkamera**.

### 11.3 Die Berechnung bricht mit einer Fehlermeldung ab

| Meldung (sinngemäß) | Ursache | Behebung |
|---|---|---|
| „Stoffauswahl nicht bestätigt“ / „p-v-T-Raster aktualisieren“ | Stoff nicht festgelegt | **Stoff festlegen** klicken |
| „AP2: … muss die kritische Temperatur … abdecken“, „… unterhalb des Tripel- bzw. HEOS-Temperaturminimums“, „… außerhalb des HEOS-Gültigkeitsbereichs“ | Temperaturbereich passt nicht zum Stoff (z. B. Wasserwerte bei anderem Stoff) | **Stoff festlegen** oder **Temperatur von/bis** anpassen |
| „… MAX_POINTS“, „… Rasterpunkte überschreiten …“ | Raster zu fein | Schrittweiten vergrößern, Punktzahlen verkleinern oder `limits.max_points` erhöhen |
| „Ungültiger Volumenbereich“, „… muss kleiner als … sein“, „… muss positiv sein“ | Start ≥ Stop, Wert ≤ 0 | Bereichsfelder korrigieren |
| „Ungültige Isolinienvorgabe“, „Eingaben prüfen: …“ | unzulässige Isolinienwerte | [5.1](#51-isolinienwerte-festlegen), [5.2](#52-auflösung-der-einzelnen-isolinien) |
| „unexpected keyword argument …“ | unzulässiger Schlüssel in `diagram_settings` | Schlüssel entfernen ([9.5](#95-diagram_settings)) |
| „n_quality ausschliesslich ueber two_phase_visu.Q_points …“ | `n_quality` in `diagram_settings` | Eintrag entfernen, `Q_points` verwenden |
| „pressure_axis muss eines von … sein“ | ungültige Druckachse | `log`, `asinh`, `linear` oder `symlog` |
| „Druckbereich muss 0 < p_min < psat(T_min) < pc < p_max erfuellen“, „T-Bereich muss … beidseits Tc liegen“ | unzulässige `T_min`, `T_max`, `p_min`, `p_max` | korrigieren oder entfernen |
| „Diagramme übersprungen“ | Diagramm der Mehrfachansicht fehlgeschlagen | Meldung lesen, Diagramm einzeln berechnen |

### 11.4 Darstellungsebenen fehlen oder sind ausgegraut

- **Mögliche Ursachen:** Ebene im Diagramm nicht vorhanden (Bericht, Tabelle 6); noch keine Berechnung; `include_isolines`, `include_homogeneous`, `include_unstable` oder `include_replacement` auf `false`; keine darstellbaren Zellen; Ausschluss von **Instabile Fortsetzung** und **Ersatzfläche**; Ebene außerhalb des **Ansichtsbereichs**; Isolinienwerte außerhalb des Diagrammbereichs.
- **Behebung:** Tooltip lesen; Einstellungen in [9.5](#95-diagram_settings) prüfen, neu starten, neu berechnen; **Ansichtsbereich** zurücksetzen; Isolinienbereich prüfen ([5.1](#51-isolinienwerte-festlegen)).

### 11.5 Geänderte Einstellungen werden nicht übernommen

| Situation | Behebung |
|---|---|
| Raster, Isolinien oder Stoff geändert, Diagramm unverändert | **Berechnung starten** klicken |
| Wert ändert sich beim Drehen des Mausrads nicht | Mausrad scrollt nur die Seitenleiste; Wert eintippen |
| Ansichtsbereich ohne Wirkung | Kästchen anhaken und **Ansicht anwenden** klicken |
| Änderung in `config.yaml` ohne Wirkung | Programm neu starten; richtige Datei prüfen ([1.2](#12-anwendung-starten)); Parameter ggf. ohne Funktion ([9.6](#96-nicht-konfigurierbare-und-inaktive-einstellungen)) |
| Isolinienfelder zeigen alte Werte | Startwerte nur beim Programmstart geladen; Änderungen in der Oberfläche haben Vorrang ([5.4](#54-isolinien-hinzufügen-entfernen-und-übernehmen)) |
| Reduzierte Größen nicht aktivierbar | Berechnung läuft oder Referenzdaten fehlen ([6.1](#61-physikalische-und-reduzierte-größen)) |

### 11.6 Die Berechnung dauert ungewöhnlich lange

- **Mögliche Ursachen:** sehr feines Raster; große `homogeneous_points`, `n_T · n_scan`, `Q_points`; viele Isolinien mit hoher Abtastung; mehrere Diagramme gleichzeitig.
- **Behebung:** Eine laufende Berechnung kann nicht abgebrochen werden. Künftig: Raster gröber wählen ([3.1](#31-berechnungsbereiche-und-rasterauflösung-p-v-t)), die genannten Parameter verkleinern, `include_unstable: false` setzen ([9.7](#97-vorher-nachher-beispiele)), Isolinienzahl und Abtastung verringern, nur benötigte Diagramme anhaken.

### 11.7 Konfigurationsänderungen führen zu einem Programmfehler

- **Mögliche Ursachen:** YAML-Syntaxfehler (Tabulatoren, Einrückung, fehlender Doppelpunkt); Exponentialschreibweise ohne Dezimalpunkt und Vorzeichen bei Ganzzahlparametern ([9.1](#91-grundlagen)); unzulässiger Wert oder Schlüssel; Wasserwerte bei anderem Stoff.
- **Behebung:** 1. Meldung (Dialog, Konsole oder `Start-<Nr>.log`) lesen. 2. Zuletzt geänderte Zeile mit dem Vorher-Zustand vergleichen ([9.7](#97-vorher-nachher-beispiele)). 3. Zulässige Werte in den Tabellen von [Kapitel 9](#9-erweiterte-einstellungen-über-die-configyaml) prüfen. 4. Im Zweifel Sicherungskopie wiederherstellen und Änderungen einzeln nachholen.

### 11.8 Weitere Probleme

- **Isolinien fehlen:** Ebene einschalten; Linienwerte außerhalb des Bereichs der Darstellungsraster ([9.3](#93-grid_points_creation-und-visu_points_creation)); `include_isolines: false`. „Mehr als max_levels=… Isolinien“: Schrittweite/Faktor vergrößern oder `max_levels` erhöhen. „Mindestens zwei Stützstellen …“: Punktzahl ≥ 2 eintragen; Zusatzstützstellen 0 oder ≥ 2.
- **Punktauswahl scheitert:** auf eine eingeblendete Fläche ohne Ziehen klicken; „Das Diagramm zeigt …; bitte … neu berechnen“: Stoff festlegen und neu berechnen; „Anderes Fluid“: **Alle zurücksetzen**; „Zustand nicht darstellbar“: anderen Punkt wählen; Projektion mit n < N: Gründe im Tooltip ([7.4](#74-vergleichsdiagramm-und-projektion)).
- **Schwarzes oder defektes Diagramm, Drahtgitter:** **Darstellung neu aufbauen**, Grafiktreiber aktualisieren.
- **Spinodalen oder homogene Flächen unvollständig:** Tooltips und Statuszeile beachten; bei `log`-Druckachse fehlen Zustände mit p ≤ 0 ([6.2](#62-achsen-und-druckachse)).
- **Export gesperrt oder abgebrochen:** kein fehlerfrei dargestelltes Ergebnis; CSV nur p-v-T; Export wiederholen, ohne das Diagramm zu wechseln ([8](#8-exportfunktionen)).
- **Fenster lässt sich nicht schließen („Berechnung läuft“):** Ende der Berechnung abwarten.




