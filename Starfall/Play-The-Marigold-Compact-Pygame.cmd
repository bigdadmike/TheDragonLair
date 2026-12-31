@echo off
rem The Marigold Compact on pygame: the same window as Play-The-Marigold-Compact.cmd, drawn the way the browser copy draws it. Needs Python 3.10+ and pygame.
setlocal
cd /d "%~dp0"
call "%~dp0tools\pick-python.cmd"
if not defined PY goto nopython
%PY% -c "import pygame" >nul 2>nul
if not "%errorlevel%"=="0" (
  echo.
  echo  The Marigold Compact on pygame draws its window with pygame, which is not on this PC yet.
  echo  Installing it now for you only: %PY% -m pip install --user pygame
  echo.
  %PY% -m pip install --user pygame
)
%PY% play_pygame.py
if not "%errorlevel%"=="0" pause
goto :eof
:nopython
echo.
echo  The Marigold Compact needs Python 3.10 or later. Get it from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH". Then double-click this file again.
echo.
pause
