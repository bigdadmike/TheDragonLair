@echo off
rem Altered Horizon - double-click to play. Needs Python 3.10 or later; adds pygame the first time if it is missing.
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto nopython
%PY% -c "import pygame" >nul 2>nul || %PY% -m pip install --user pygame
%PY% view\play.py
if errorlevel 1 pause
goto :eof

:nopython
echo.
echo   Altered Horizon needs Python 3.10 or later, and this PC does not seem to have it.
echo   Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH". Then double-click me again.
echo.
pause
