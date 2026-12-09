@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   IK_StiKo - Grafikkarten-Dateien laden
echo ============================================
echo Laedt die NVIDIA-Bibliotheken (cuBLAS + cuDNN, ca. 1,8 GB, ohne Admin) in den
echo Ordner "cuda" neben IK_StiKo.exe. Danach rechnet die Spracherkennung auf der Grafikkarte.
echo Standard: dist\IK_StiKo\cuda  (bleibt beim naechsten build_exe.bat erhalten)
echo Gemeinsam fuer mehrere Programme: z. B. "D:\08 Programme\cuda" - liegt der Ordner "cuda" neben dem
echo Modellordner, findet IK_StiKo ihn automatisch (sonst in den Einstellungen angeben).
echo Voraussetzung auf dem Rechner, der rechnet: aktueller NVIDIA-Treiber.
echo.
set "ZIEL="
set /p "ZIEL=Zielordner (wird angelegt, z. B. D:\08 Programme\cuda) eingeben/hineinziehen oder Enter fuer Standard: "
if defined ZIEL set "ZIEL=%ZIEL:"=%"
call "%~dp0tools\python_finden.bat" || (pause & exit /b 1)
%PY% tools\cuda_laden.py "%ZIEL%" || goto fehler
echo.
pause
exit /b 0
:fehler
echo.
echo FEHLER - Meldung oben pruefen.
pause
exit /b 1
