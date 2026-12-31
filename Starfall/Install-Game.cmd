@echo off
rem Install-Game.cmd  -  Simulacrum Studios.  Double-click once after unzipping (or after an update).
rem It installs IN PLACE: the game stays in this folder, and your saves are never touched.
rem  1. checks for Python 3.10 or later
rem  2. installs what this game needs for you only (pip --user), if it is missing
rem  3. puts a shortcut with the game's icon on your Desktop and in Start > Simulacrum Studios
rem  4. moves the launcher, icon and shortcuts of its old name to Downloads\_Delete, if they are there. It never deletes anything
setlocal
cd /d "%~dp0"
set "GAME=The Marigold Compact"
set "PLAY=Play-The-Marigold-Compact.cmd"
set "ICON=marigold-compact.ico"
set "GAME2="
set "PLAY2="
set "ICON2="
set "PKGS="
set "OLD1=Starfall"
set "OLDFILES=Play-Starfall.cmd|Play-Starfall-Pygame.cmd|starfall.ico"
set "HERE=%CD%"
echo.
echo   Installing %GAME%
echo   from %HERE%
echo.
if not exist "%PLAY%" goto nofolder
call "%~dp0tools\pick-python.cmd"
if not defined PY goto nopython
echo   Python found, with the window library the game needs.
for %%P in (%PKGS%) do call :need %%P
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference = 'Stop'; $w = New-Object -ComObject WScript.Shell; $here = $env:HERE; $desk = [Environment]::GetFolderPath('Desktop'); $menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'; New-Item -ItemType Directory -Force $menu | Out-Null; foreach ($p in @(@($env:GAME, $env:PLAY, $env:ICON), @($env:GAME2, $env:PLAY2, $env:ICON2))) { if ($p[0] -and (Test-Path (Join-Path $here $p[1]))) { foreach ($dir in @($desk, $menu)) { $s = $w.CreateShortcut((Join-Path $dir ($p[0] + '.lnk'))); $s.TargetPath = (Join-Path $here $p[1]); $s.WorkingDirectory = $here; if (Test-Path (Join-Path $here $p[2])) { $s.IconLocation = (Join-Path $here $p[2]) + ',0' }; $s.WindowStyle = 7; $s.Description = $p[0] + ' (Simulacrum Studios)'; $s.Save() }; Write-Host ('   Shortcut: ' + $p[0]) } }; exit 0"
if not "%errorlevel%"=="0" goto noshortcut
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\move-old-name.ps1"
echo.
echo   Done. %GAME% is on your Desktop and in Start, under Simulacrum Studios.
echo   Your saves stay in this folder. To update later: unzip the new version over this folder
echo   and run Install-Game.cmd again.
echo.
pause
goto :eof

:need
%PY% -c "import %1" >nul 2>nul
if "%errorlevel%"=="0" goto :eof
echo   %GAME% needs %1, which is not on this PC yet. Installing it for you only...
%PY% -m pip install --user %1
goto :eof

:nofolder
echo   I cannot find %PLAY% next to me. Unzip the whole game folder first, then run me from inside it.
echo.
pause
goto :eof

:nopython
echo   %GAME% needs Python 3.10 or later, and this PC does not seem to have it.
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
