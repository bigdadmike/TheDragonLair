@echo off
setlocal EnableExtensions
rem GRINDLINE 0.8.3 installer: copies this complete build to C:\Scripts\Grindline, keeps your saves
rem and settings, installs ursina and Pillow, pulls the team's art, and puts the shortcuts on the Desktop.
rem To install somewhere else:  Install-Game.cmd "D:\Games\Grindline"
set "SRC=%~dp0"
if "%SRC:~-1%"=="\" set "SRC=%SRC:~0,-1%"
set "DEST=C:\Scripts\Grindline"
if not "%~1"=="" set "DEST=%~1"
title GRINDLINE 0.8.3 setup
echo.
echo  GRINDLINE 0.8.3 - Simulacrum Studios
echo  ----------------------------------------
echo  Installing to %DEST%
echo.

echo  1/6  Finding Python 3.13, 3.12 or 3.14 - 3.15 is skipped, it has no Panda3D build yet...
call "%SRC%\tools\pick-python.cmd"
if not defined PY goto :nopython
echo       Using: %PY%

echo  2/6  Copying the game - your saves and settings are kept...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SRC%\tools\install.ps1" -Step copy -Source "%SRC%" -Dest "%DEST%"
if not "%errorlevel%"=="0" goto :copyfail
cd /d "%DEST%"

echo  3/6  Making sure ursina and Pillow are installed in %PY%...
%PY% -c "import ursina, PIL" >nul 2>nul
if not "%errorlevel%"=="0" %PY% -m pip install --upgrade ursina pillow
%PY% -c "import ursina, PIL" >nul 2>nul
if not "%errorlevel%"=="0" goto :nolibs

echo  4/6  Copying the team's art into the game from the Drive mirror...
%PY% tools\fetch_art.py --near "%SRC%"
if not "%errorlevel%"=="0" goto :artfail

echo  5/6  Making the desktop icon...
%PY% art\make_grindline_icon.py "%DEST%" >nul 2>nul

echo  6/6  Pointing the Desktop and Start menu shortcuts at %DEST%...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\install.ps1" -Step shortcuts -Source "%DEST%" -Dest "%DEST%"
if not "%errorlevel%"=="0" goto :noshortcut
echo.
echo  Done. Double-click GRINDLINE on your Desktop to play 0.8.3.
echo  Your saves and settings live in %DEST%: the saves folder and grindline_settings.json.
pause
exit /b 0

:noshortcut
echo.
echo  The game is installed and ready, but Windows would not make the Desktop shortcut.
echo  To play, double-click GRINDLINE.cmd in %DEST%.
echo  Your saves and settings live there too: the saves folder and grindline_settings.json.
pause
exit /b 0

:nopython
echo.
echo  [ERROR] No Python 3.12, 3.13 or 3.14 was found on this PC.
echo  Python 3.15 is skipped on purpose: Panda3D, which ursina needs, has no build for it yet.
echo  Install Python 3.13 from python.org, tick "Add to PATH", then run Install-Game.cmd again.
pause
exit /b 1

:copyfail
echo.
echo  [ERROR] Could not copy the game to %DEST%. Nothing else was changed.
pause
exit /b 1

:nolibs
echo.
echo  [ERROR] ursina or Pillow would not install in %PY%. Check the pip messages above, then run this again.
pause
exit /b 1

:artfail
echo.
echo  [ERROR] The art copy stopped - see the message above: Pillow missing, or the #SS Drive folder not found.
echo  The game files are installed, but the art is incomplete. Fix that and run Install-Game.cmd again.
pause
exit /b 1
