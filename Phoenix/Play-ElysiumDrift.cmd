@echo off
rem Children of the Rift: Elysium Drift, the living city, in its own window (pygame). Needs Python 3.10 or later and pygame.
setlocal
cd /d "%~dp0"
if not exist "tools\pick-python.cmd" goto nofolder
call "tools\pick-python.cmd"
if not defined PY goto nopython
%PY% -c "import pygame" >nul 2>nul
if "%errorlevel%"=="0" goto start
echo.
echo  Elysium Drift draws its window with pygame, which is not on this PC yet.
echo  Installing it now for you only: %PY% -m pip install --user pygame
echo.
%PY% -m pip install --user --only-binary pygame pygame
%PY% -c "import pygame" >nul 2>nul
if not "%errorlevel%"=="0" goto nopygame

:start
%PY% view\city.py %*
if not "%errorlevel%"=="0" pause
goto :eof

:nofolder
echo.
echo  I cannot find the rest of the game next to me. Unzip the whole folder first, then double-click me inside it.
echo.
pause
goto :eof

:nopygame
echo.
echo  pygame could not be installed, so Elysium Drift cannot open its window.
echo  Check that this PC is online, then double-click this file again.
echo  If it still fails, your Python may be too new for pygame: install "Python 3.13" from the Microsoft Store.
echo  It can sit beside the one you have, and the game will find it.
echo.
pause
goto :eof

:nopython
echo.
echo  Elysium Drift needs Python 3.10 or later, and this PC does not seem to have it.
echo  Install "Python 3.13" from the Microsoft Store, then double-click this file again.
echo.
pause
