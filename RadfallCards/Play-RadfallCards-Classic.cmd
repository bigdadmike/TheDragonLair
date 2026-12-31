@echo off
rem RADFALL: the Card Game. Opens the window table (the table the game has always had; since 0.4.42.1 this is the same as Play-RadfallCards.cmd) if this PC can draw it, the text table if not.
rem Install-Game.cmd writes python.pick with the Python it found. Without it, this file looks for one itself.
setlocal EnableDelayedExpansion
cd /d "%~dp0"
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
set "MODE=WINDOW"
if exist python.pick (
  set /p PICK=<python.pick
  if /i "!PICK:~0,5!"=="TEXT " (
    set "MODE=TEXT"
    set "PY=!PICK:~5!"
  ) else (
    set "PY=!PICK!"
  )
)
if defined PY (
  %PY% -c "import sys" >nul 2>nul
  if not "!errorlevel!"=="0" (
    rem the Python that Install-Game.cmd chose is gone: look again
    set "PY="
    set "MODE=WINDOW"
  )
)
if defined PY goto run
for %%V in ("py -3.13" "py -3.12" "py -3.14" "py -3.11" "py -3.10" "py -3" "python" "python3") do (
  if not defined PY (
    %%~V -c "import pygame" >nul 2>nul
    if "!errorlevel!"=="0" set "PY=%%~V"
  )
)
if defined PY goto run
set "MODE=TEXT"
for %%V in ("py -3.13" "py -3.12" "py -3.14" "py -3.11" "py -3.10" "py -3" "python" "python3") do (
  if not defined PY (
    %%~V -c "import sys" >nul 2>nul
    if "!errorlevel!"=="0" set "PY=%%~V"
  )
)
if not defined PY goto nopython
:run
if "%MODE%"=="TEXT" (
  %PY% play_text.py %*
  pause
  goto :eof
)
%PY% view\play.py --classic %*
if errorlevel 3 if not errorlevel 4 (
  echo.
  echo  The game stopped on an error. Your game was kept up to your last choice:
  echo  start it again and press Go on. What went wrong is in crash.txt, in this folder.
  echo.
  pause
  goto :eof
)
if not "!errorlevel!"=="0" (
  echo.
  echo  The window would not open, so here is the text table. It is the same game.
  echo.
  %PY% play_text.py
  pause
)
goto :eof
:nopython
echo.
echo  RADFALL: the Card Game needs Python 3.8 or later. Get it from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH". Then double-click Install-Game.cmd.
echo.
pause
