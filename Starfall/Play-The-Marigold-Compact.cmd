@echo off
rem The Marigold Compact: opens the game window. Needs Python 3.10+ with tkinter.
setlocal
cd /d "%~dp0"
call "%~dp0tools\pick-python.cmd"
if not defined PY goto nopython
%PY% -m starfall
if not "%errorlevel%"=="0" pause
goto :eof
:nopython
echo.
echo  The Marigold Compact needs Python 3.10 or later. Get it from https://www.python.org/downloads/
echo  and tick "Add python.exe to PATH". Then double-click this file again.
echo.
pause
