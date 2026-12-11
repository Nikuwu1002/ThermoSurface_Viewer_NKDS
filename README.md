# ThermoSurface Viewer

ThermoSurface Viewer zeigt thermodynamische Zustandsflächen und Diagramme an.

## Herunterladen und starten

1. Auf GitHub **Code → Download ZIP** wählen und die ZIP-Datei vollständig entpacken. Alternativ genügt der Download von `ThermoSurface.exe`.
2. Unter Windows 10 oder 11 (64 Bit) `ThermoSurface.exe` per Doppelklick starten.
3. Beim ersten Start lädt das Programm die benötigten Python-Pakete aus dem Internet. Die Einrichtung kann einige Minuten dauern. Danach öffnet sich die Anwendung; für weitere Starts genügt ein Doppelklick auf die EXE.

Eine separate Python-Installation ist nicht erforderlich. Die EXE entpackt ihren Programmstand mit den Python-Dateien nach `%LOCALAPPDATA%\ThermoSurface\Programm-<Kennung>` und richtet Python unter `%LOCALAPPDATA%\ThermoSurface\Python-<Kennung>` ein. Die Dateien in `01_Programm` sind der separat heruntergeladene Quellcode; die EXE im Repository-Root verwendet ihren eingebetteten Programmstand.

Bei Startproblemen befinden sich Protokolle unter `%LOCALAPPDATA%\ThermoSurface` als `Start-<Nr>.log`. Weitere Hinweise stehen in der [Bedienungsanleitung](01_Programm/ThermoSurface_Viewer_Bedienungsanleitung.md).
