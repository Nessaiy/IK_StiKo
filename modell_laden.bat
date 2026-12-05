@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   IK_StiKo - Sprachmodell herunterladen
echo ============================================
echo Das Modell (ca. 1,6 GB) wird einmalig von Hugging Face geladen.
echo Standard: Ordner "modell" hier im Programmordner.
echo Tipp: In Dropbox wird es mit synchronisiert - danach ggf. herauskopieren.
echo.
set "ZIEL="
set /p "ZIEL=Anderen Zielordner hineinziehen oder Enter fuer Standard: "
if defined ZIEL set "ZIEL=%ZIEL:"=%"
python -m pip install --user --upgrade huggingface_hub || goto fehler
python tools\modell_laden.py "%ZIEL%" || goto fehler
echo.
pause
exit /b 0
:fehler
echo.
echo FEHLER - Meldung oben pruefen.
pause
exit /b 1
