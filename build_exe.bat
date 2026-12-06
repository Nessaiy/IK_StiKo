@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   IK_StiKo - EXE bauen
echo ============================================
python --version || (echo Python wurde nicht gefunden. & pause & exit /b 1)

rem Laeuft das Programm noch? Dann kann die alte EXE nicht ersetzt werden.
tasklist /FI "IMAGENAME eq IK_StiKo.exe" 2>NUL | find /I "IK_StiKo.exe" >NUL
if not errorlevel 1 (
  echo.
  echo IK_StiKo ist noch geoeffnet. Bitte schliessen und dann erneut starten.
  pause
  exit /b 1
)

rem Komplett ausserhalb von Dropbox bauen - Dropbox bzw. der Virenscanner sperren
rem sonst frisch erzeugte Dateien ("Zugriff verweigert"). Am Ende wird kopiert.
set "WORK=%LOCALAPPDATA%\IK_StiKo_build"
set "LOCALDIST=%WORK%\dist"
set "ZIEL=%~dp0dist\IK_StiKo"
set "EXTRA="

echo.
echo [1/5] Bibliotheken installieren (nur fuer den eigenen Benutzer, ohne Admin) ...
python -m pip install --user --upgrade -r requirements.txt pyinstaller || goto fehler

echo.
echo [2/5] QR-Erkennung Kontrollblatt und Spracherkennung (optional) ...
python -m pip install --user --upgrade zxing-cpp || python -m pip install --user --upgrade opencv-python-headless || echo   (QR-Erkennung Kontrollblatt nicht verfuegbar)
python -m pip install --user --upgrade ctranslate2 av tokenizers huggingface_hub && python -m pip install --user --upgrade --no-deps faster-whisper && set "EXTRA=--collect-data faster_whisper --collect-binaries ctranslate2 --collect-submodules av --collect-binaries av"
if not defined EXTRA echo   (Spracherkennung konnte nicht installiert werden - Programm wird ohne gebaut)
python -m pip install --user --upgrade onnxruntime >NUL 2>&1 && set "EXTRA=%EXTRA% --hidden-import onnxruntime --collect-binaries onnxruntime"
python -c "import zxingcpp" 2>NUL && set "EXTRA=%EXTRA% --hidden-import zxingcpp --exclude-module cv2"
set "EXTRA=%EXTRA% --exclude-module _pytest --exclude-module pytest --exclude-module matplotlib --exclude-module pkg_resources --exclude-module setuptools --exclude-module torch --exclude-module transformers --exclude-module tkinter"
rem reportlab laedt die Barcode-Module (QR-Code Kontrollblatt) erst zur Laufzeit -> ausdruecklich mitnehmen
set "EXTRA=%EXTRA% --collect-submodules reportlab.graphics.barcode"

echo.
echo [3/5] Build-Zeit und Kontrollblatt-Vorlage ...
python tools\write_build_info.py || goto fehler
python tools\kontrollblatt_erstellen.py || goto fehler

echo.
echo [4/5] EXE erzeugen ...
if exist "%~dp0build" rmdir /s /q "%~dp0build" 2>NUL
python -m PyInstaller --noconfirm --clean --windowed --name IK_StiKo ^
  --workpath "%WORK%\work" --specpath "%WORK%" --distpath "%LOCALDIST%" ^
  --icon "%~dp0assets\icon.ico" --add-data "%~dp0assets;assets" ^
  --collect-all pillow_heif %EXTRA% "%~dp0run.py" || goto fehler

echo.
echo [5/5] Ergebnis nach dist\IK_StiKo kopieren ...
robocopy "%LOCALDIST%\IK_StiKo" "%ZIEL%" /MIR /R:10 /W:2 /XD modell cuda /XF IK_StiKo.ini /NFL /NDL /NJH /NJS /NP
if errorlevel 8 goto kopierfehler

echo.
echo Selbsttest ...
if exist "%ZIEL%\IK_StiKo_selbsttest.txt" del "%ZIEL%\IK_StiKo_selbsttest.txt"
start "" /wait "%ZIEL%\IK_StiKo.exe" --selbsttest
if not exist "%ZIEL%\IK_StiKo_selbsttest.txt" goto testfehler
type "%ZIEL%\IK_StiKo_selbsttest.txt"
findstr /b /c:"FEHLER" "%ZIEL%\IK_StiKo_selbsttest.txt" >NUL && goto testfehler
echo.
echo Fertig:  dist\IK_StiKo\IK_StiKo.exe
echo Den ganzen Ordner dist\IK_StiKo kopieren (EXE + Unterordner _internal).
pause
exit /b 0

:testfehler
echo.
echo ACHTUNG: Die EXE wurde gebaut, startet aber nicht fehlerfrei (Selbsttest fehlgeschlagen).
echo Bitte die Fehlermeldung bzw. den Inhalt von dist\IK_StiKo\IK_StiKo_selbsttest.txt an Claude schicken.
pause
exit /b 1

:kopierfehler
echo.
echo Die EXE wurde gebaut, konnte aber nicht vollstaendig nach dist\IK_StiKo kopiert werden
echo (Datei gesperrt - z. B. Explorer-Fenster im Ordner dist offen oder Dropbox synchronisiert).
echo Fertiges Programm liegt hier und kann direkt gestartet werden:
echo   %LOCALDIST%\IK_StiKo\IK_StiKo.exe
echo Explorer-Fenster schliessen bzw. Dropbox pausieren und build_exe.bat erneut starten.
pause
exit /b 1

:fehler
echo.
echo FEHLER beim Bauen - Meldung oben pruefen.
echo Tipp: Dropbox kurz pausieren und erneut starten.
pause
exit /b 1
