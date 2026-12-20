@echo off
setlocal
rem GRINDLINE installer: copies the game to C:\Scripts\Grindline and puts its shortcuts on the Desktop
rem and Start menu. To install somewhere else:  Install-Game.cmd "D:\Games\Grindline"
set "SRC=%~dp0."
set "DEST=C:\Scripts\Grindline"
if not "%~1"=="" set "DEST=%~1"
title GRINDLINE 0.7.4.1 setup
echo.
echo  GRINDLINE 0.7.4.1 - Simulacrum Studios
echo  ------------------------------------
echo  Installing to %DEST%
echo.
echo  1/5  Copying the game (your saves and settings are kept)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%SRC%\tools\install.ps1" -Step copy -Source "%SRC%" -Dest "%DEST%"
if errorlevel 1 (
  echo  Could not copy the game to %DEST%. Nothing else was changed.
  pause
  exit /b 1
)
cd /d "%DEST%"
echo.
echo  2/5  Installing Python packages (ursina, pillow)...
py -3 -m pip install --upgrade ursina pillow
if errorlevel 1 python -m pip install --upgrade ursina pillow
echo.
echo  3/5  Copying the team's art into the game (from the Drive mirror if it is on this PC)...
py -3 tools\fetch_art.py --near "%SRC%"
if errorlevel 1 python tools\fetch_art.py --near "%SRC%"
echo.
echo  4/5  Making the desktop icon...
py -3 art\make_grindline_icon.py "%DEST%" >nul 2>&1
if errorlevel 1 python art\make_grindline_icon.py "%DEST%" >nul 2>&1
echo.
echo  5/5  Pointing the Desktop and Start menu shortcuts at %DEST%...
powershell -NoProfile -ExecutionPolicy Bypass -File "%DEST%\tools\install.ps1" -Step shortcuts -Source "%SRC%" -Dest "%DEST%"
echo.
echo  Done. Double-click GRINDLINE on your Desktop to play 0.7.4.1.
echo  Everything starts from the title screen: Continue, or a new game with your season and expansions.
echo  Your saves and settings live in %DEST% (the saves folder and grindline_settings.json).
pause
