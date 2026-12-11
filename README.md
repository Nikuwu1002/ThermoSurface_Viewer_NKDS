# ThermoSurface Viewer

ThermoSurface Viewer zeigt thermodynamische Zustandsflächen und Diagramme an.

## Herunterladen und starten

1. Download von `ThermoSurface.exe`.
2. Unter Windows 10 oder 11 (64 Bit) `ThermoSurface.exe` per Doppelklick starten.
3. Beim ersten Start lädt das Programm die benötigten Python-Pakete aus dem Internet. Die Einrichtung kann einige Minuten dauern. Danach öffnet sich die Anwendung; für weitere Starts genügt ein Doppelklick auf die EXE.

Eine separate Python-Installation ist nicht erforderlich. Die EXE entpackt ihren Programmstand mit den Python-Dateien nach `%LOCALAPPDATA%\ThermoSurface\Programm-<Kennung>` und richtet Python unter `%LOCALAPPDATA%\ThermoSurface\Python-<Kennung>` ein. Die Dateien in `01_Programm` sind der separat heruntergeladene Quellcode; die EXE im Repository-Root verwendet ihren eingebetteten Programmstand.

Bei Startproblemen befinden sich Protokolle unter `%LOCALAPPDATA%\ThermoSurface` als `Start-<Nr>.log`.



## Alternative
1. 01_Programm Herunterladen
2. Visual Studio Code Herunterladen
3. Visual Studio Code starten
4. Python 3.13 auswählen o. installieren

5. das Terminal im Projektordner öffnen und folgendes ausführen:

```powershell
py -m pip install -r ".\01_Programm\requirements.txt"
```

Falls VS-Code Ordner `01_Programm` geöffnet, im Terminal folgendes eingeben:

```powershell
py -m pip install -r requirements.txt
```
