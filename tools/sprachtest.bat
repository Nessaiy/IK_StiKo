@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   IK_StiKo - Sprachtest
echo ============================================
echo.
echo [1/2] Bibliotheken installieren (nur fuer den eigenen Benutzer) ...
python -m pip install --user --upgrade ctranslate2 av tokenizers huggingface_hub pillow pillow-heif || goto fehler
python -m pip install --user --upgrade --no-deps faster-whisper || goto fehler
python -m pip install --user --upgrade onnxruntime >NUL 2>&1 || echo (onnxruntime nicht verfuegbar - Pausenerkennung aus, kein Problem)

echo.
set "ORDNER=%~1"
if not defined ORDNER set /p "ORDNER=Ordner mit Sprachmemo und Fotos (hier hineinziehen, dann Enter): "
if defined ORDNER set "ORDNER=%ORDNER:"=%"
if not defined ORDNER (echo Kein Ordner angegeben. & pause & exit /b 1)
echo.
echo [2/2] Spracherkennung ...
python sprachtest.py "%ORDNER%" || goto fehler
echo.
pause
exit /b 0

:fehler
echo.
echo FEHLER - Meldung oben pruefen bzw. an Claude schicken.
pause
exit /b 1
