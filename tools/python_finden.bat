@echo off
rem Sucht eine echte Python-Installation und setzt PY (wird von build_exe.bat und cuda_laden.bat aufgerufen).
rem Der Windows-"python"-Platzhalter aus dem Microsoft Store zaehlt nicht.
set "PY="
python -c "import sys" >NUL 2>&1 && set "PY=python"
if defined PY goto gefunden
py -3 -c "import sys" >NUL 2>&1 && set "PY=py -3"
if defined PY goto gefunden
for /d %%D in ("%LOCALAPPDATA%\Python\pythoncore-3*" "%LOCALAPPDATA%\Programs\Python\Python3*" "%ProgramFiles%\Python3*" "C:\Python3*") do (
  if exist "%%~D\python.exe" set "PY="%%~D\python.exe""
)
if defined PY goto gefunden
echo.
echo Python wurde auf diesem Rechner nicht gefunden.
echo.
echo Abhilfe (ohne Admin-Rechte):
echo   1. https://www.python.org/downloads/windows/ - "Windows installer (64-bit)" laden
echo   2. Im Installer unten "Add python.exe to PATH" ankreuzen, dann "Install Now"
echo      (installiert nur fuer Ihren Benutzer, kein Admin noetig)
echo   3. build_exe.bat erneut starten
echo.
exit /b 1
:gefunden
%PY% --version
exit /b 0
