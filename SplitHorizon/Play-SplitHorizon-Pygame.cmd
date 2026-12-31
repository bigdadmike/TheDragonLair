@echo off
rem Split Horizon 2 on pygame: the same window as Play-SplitHorizon.cmd, drawn the way the browser copy draws it. Needs Python 3.10+ and pygame.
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
%PY% -c "import pygame" >nul 2>nul
if not "%errorlevel%"=="0" (
  echo.
  echo  Split Horizon on pygame draws its window with pygame, which is not on this PC yet.
  echo  Installing it now for you only: %PY% -m pip install --user pygame
  echo.
  %PY% -m pip install --user pygame
)
%PY% play_pygame.py
if not "%errorlevel%"=="0" pause
goto :eof
:nopython
echo.
echo  Split Horizon needs Python 3.10 or later. Get it from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH". Then double-click this file again.
echo.
pause
