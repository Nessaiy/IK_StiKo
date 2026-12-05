@echo off
setlocal
cd /d "%~dp0webapp"
echo ============================================
echo   IK StiKo Handy-App - lokal am PC testen
echo ============================================
echo Die App oeffnet sich gleich im Browser (Kamera des PCs).
echo Fenster offen lassen, solange getestet wird. Beenden mit Strg+C.
echo.
start "" http://localhost:8765/index.html
python -m http.server 8765
