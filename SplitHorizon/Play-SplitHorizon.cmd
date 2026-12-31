@echo off
rem Split Horizon. Starts the game in its own window. Needs Python 3.10 or later; nothing else is installed.
setlocal
cd /d "%~dp0"
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto nopython
%PY% -m splithorizon --window
if not "%errorlevel%"=="0" pause
goto :eof
:nopython
echo.
echo  Split Horizon needs Python 3.10 or later, and this PC does not seem to have it.
echo  Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo  or install "Python 3.13" from the Microsoft Store. Then double-click this file again.
echo.
pause
