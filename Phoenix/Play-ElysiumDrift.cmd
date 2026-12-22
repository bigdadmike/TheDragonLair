@echo off
rem Children of the Rift: Elysium Drift, the living city, in its own window (pygame). Needs Python 3.10 or later and pygame.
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
%PY% -c "import pygame" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Elysium Drift draws its window with pygame, which is not on this PC yet.
  echo  Installing it now for you only: %PY% -m pip install --user pygame
  echo.
  %PY% -m pip install --user pygame
)
%PY% view\city.py %*
if errorlevel 1 pause
goto :eof
:nopython
echo.
echo  Elysium Drift needs Python 3.10 or later. Get it from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH". Then double-click this file again.
echo.
pause

