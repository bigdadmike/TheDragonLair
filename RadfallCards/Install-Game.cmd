@echo off
rem Install-Game.cmd  -  Simulacrum Studios.  Double-click once after unzipping (or after an update).
rem It installs IN PLACE: the game stays in this folder.
rem  1. looks through every Python on this PC for one that can draw the window (pygame)
rem  2. if none can, tries to add pygame for you only (pip --user), newest stable Python first
rem  3. if that fails too, sets the game up on the text table, which needs nothing but Python
rem     (the shortcut then opens a normal window, not a minimised one)
rem  4. puts a shortcut with the game's icon on your Desktop and in Start > Simulacrum Studios
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "GAME=RADFALL the Card Game"
set "PLAY=Play-RadfallCards.cmd"
set "ICON=radfall_cards.ico"
set "HERE=%CD%"
set "WSTYLE=7"
echo.
echo   Installing %GAME%
echo   from %HERE%
echo.
if not exist "%PLAY%" goto nofolder
set "ANY="
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
for %%V in ("py -3.13" "py -3.12" "py -3.14" "py -3.11" "py -3.10" "py -3" "python" "python3") do (
  if not defined PY (
    %%~V -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
    if "!errorlevel!"=="0" (
      if not defined ANY set "ANY=%%~V"
      %%~V -c "import pygame" >nul 2>nul
      if "!errorlevel!"=="0" set "PY=%%~V"
    )
  )
)
if not defined ANY goto nopython
if defined PY goto picked
echo   No Python here has pygame yet. Trying to add it for you only...
for %%V in ("py -3.13" "py -3.12" "py -3.14" "py -3.11" "py -3.10" "py -3" "python" "python3") do (
  if not defined PY (
    %%~V -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
    if "!errorlevel!"=="0" (
      %%~V -m pip install --user --only-binary=:all: pygame >nul 2>nul
      %%~V -c "import pygame" >nul 2>nul
      if "!errorlevel!"=="0" set "PY=%%~V"
    )
  )
)
:picked
if defined PY (
  echo   Window table: using %PY%
  >python.pick echo %PY%
) else (
  echo   pygame would not install on any Python here, so the shortcut opens the text table.
  echo   It is the same game. To get the window later, install Python 3.13 and run me again.
  >python.pick echo TEXT %ANY%
  set "WSTYLE=1"
)
rem It looks for the two shortcuts afterwards and answers by what it finds, not by the last command's own mood (PC-Ops, 12-22 20:11, another game's installer).
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w = New-Object -ComObject WScript.Shell; $here = $env:HERE; $desk = [Environment]::GetFolderPath('Desktop'); $menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'; New-Item -ItemType Directory -Force $menu | Out-Null; foreach ($dir in @($desk, $menu)) { $s = $w.CreateShortcut((Join-Path $dir ($env:GAME + '.lnk'))); $s.TargetPath = (Join-Path $here $env:PLAY); $s.WorkingDirectory = $here; if (Test-Path (Join-Path $here $env:ICON)) { $s.IconLocation = (Join-Path $here $env:ICON) + ',0' }; $s.WindowStyle = [int]$env:WSTYLE; $s.Description = $env:GAME + ' (Simulacrum Studios)'; $s.Save() }; $made = (Test-Path (Join-Path $desk ($env:GAME + '.lnk'))) -and (Test-Path (Join-Path $menu ($env:GAME + '.lnk'))); if ($made) { Write-Host ('   Shortcut: ' + $env:GAME); exit 0 } else { exit 1 }"
if not "!errorlevel!"=="0" goto noshortcut
echo.
echo   Done. %GAME% is on your Desktop and in Start, under Simulacrum Studios.
echo   To update later: unzip the new version over this folder and run Install-Game.cmd again.
echo.
pause
goto :eof

:nofolder
echo   I cannot find %PLAY% next to me. Unzip the whole game folder first, then run me from inside it.
echo.
pause
goto :eof

:nopython
echo   %GAME% needs Python 3.8 or later, and this PC does not seem to have it.
echo   Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo   or install "Python 3.13" from the Microsoft Store. Then double-click me again.
echo.
pause
goto :eof

:noshortcut
echo.
echo   The game is ready, but Windows would not let me make the shortcuts.
echo   You can still play: double-click %PLAY% in this folder.
echo.
pause
