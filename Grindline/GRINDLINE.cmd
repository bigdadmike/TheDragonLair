@echo off
rem GRINDLINE - the one launcher. Opens the title screen: Continue, or a new game (season length,
rem expansions such as Night Market, players and hot-seat, difficulty, dice).
rem   GRINDLINE.cmd --text   plays the classic text edition in this window instead.
cd /d "%~dp0"
if /i "%~1"=="--text" goto text
py -3 grindline3d.py %*
if errorlevel 1 python grindline3d.py %*
exit /b
:text
shift
py -3 grindline.py %1 %2 %3 %4 %5 %6 %7 %8 %9
if errorlevel 1 python grindline.py %1 %2 %3 %4 %5 %6 %7 %8 %9
pause
