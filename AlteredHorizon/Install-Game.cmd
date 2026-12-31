@echo off
rem Install-Game.cmd  -  Simulacrum Studios.  Double-click once after unzipping (or after an update).
rem It installs IN PLACE: the game stays in this folder, and your saves are never touched.
rem  1. finds a Python that can run the game (3.10 or later; tools\pick-python.cmd says how)
rem  2. installs what this game needs for you only (pip --user), if it is missing
rem  3. puts a shortcut with the game's icon on your Desktop and in Start > Simulacrum Studios
setlocal
cd /d "%~dp0"
set "GAME=Altered Horizon"
set "PLAY=Play-AlteredHorizon.cmd"
set "ICON=altered.ico"
set "GAME2="
set "PLAY2="
set "ICON2="
set "PKGS=pygame"
set "OLD1="
set "OLD2="
set "HERE=%CD%"
echo.
echo   Installing %GAME%
echo   from %HERE%
echo.
if not exist "%PLAY%" goto nofolder
if not exist "tools\pick-python.cmd" goto nofolder
call "tools\pick-python.cmd"
if not defined PY goto nopython
echo   Python found: %PY%
set "FAILED="
for %%P in (%PKGS%) do call :need %%P
if defined FAILED goto nopkg
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w = New-Object -ComObject WScript.Shell; $here = $env:HERE; $desk = [Environment]::GetFolderPath('Desktop'); $menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Simulacrum Studios'; New-Item -ItemType Directory -Force $menu | Out-Null; foreach ($p in @(@($env:GAME, $env:PLAY, $env:ICON), @($env:GAME2, $env:PLAY2, $env:ICON2))) { if ($p[0] -and (Test-Path (Join-Path $here $p[1]))) { foreach ($dir in @($desk, $menu)) { $s = $w.CreateShortcut((Join-Path $dir ($p[0] + '.lnk'))); $s.TargetPath = (Join-Path $here $p[1]); $s.WorkingDirectory = $here; if (Test-Path (Join-Path $here $p[2])) { $s.IconLocation = (Join-Path $here $p[2]) + ',0' }; $s.WindowStyle = 7; $s.Description = $p[0] + ' (Simulacrum Studios)'; $s.Save() }; Write-Host ('   Shortcut: ' + $p[0]) } }; foreach ($o in @($env:OLD1, $env:OLD2)) { if ($o -and (Test-Path -LiteralPath (Join-Path $desk $o))) { $away = Join-Path $env:USERPROFILE ('Downloads\_Delete\' + $env:GAME + '_' + (Get-Date -Format yyyyMMdd)); New-Item -ItemType Directory -Force $away | Out-Null; $to = Join-Path $away $o; if (Test-Path -LiteralPath $to) { $to = Join-Path $away ((Get-Date -Format HHmmss) + '_' + $o) }; Move-Item -LiteralPath (Join-Path $desk $o) -Destination $to -ErrorAction SilentlyContinue; if (Test-Path -LiteralPath (Join-Path $desk $o)) { Write-Host ('   The old shortcut ' + $o + ' would not move. It is still on the desktop.') } else { Write-Host ('   Moved the old shortcut ' + $o + ' to Downloads\_Delete') } } }"
if not "%errorlevel%"=="0" goto noshortcut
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
%PY% -m pip install --user --only-binary %1 %1
%PY% -c "import %1" >nul 2>nul
if not "%errorlevel%"=="0" set "FAILED=%1"
goto :eof

:nofolder
echo   I cannot find the rest of the game next to me. Unzip the whole game folder first, then run me from inside it.
echo.
pause
goto :eof

:nopkg
echo.
echo   Not finished: %FAILED% could not be installed, and %GAME% needs it to run.
echo   Check that this PC is online, then double-click me again.
echo   If it still fails, your Python may be too new for it: install "Python 3.13" from the Microsoft Store and try once more.
echo   It can sit beside the one you have, and I will find it.
echo.
pause
goto :eof

:nopython
echo   %GAME% needs Python 3.10 or later, and this PC does not seem to have it.
echo   Install "Python 3.13" from the Microsoft Store, then double-click me again.
echo.
pause
goto :eof

:noshortcut
echo.
echo   The game is ready, but Windows would not let me make the shortcuts.
echo   You can still play: double-click %PLAY% in this folder.
echo.
pause

