@echo off
setlocal
cd /d "%~dp0"
call "%~dp0tools\pick-python.cmd"
if not defined PY echo   No Python 3.10 or later with tkinter here. Run Install-Game.cmd first.
if defined PY %PY% -m unittest discover -s tests
pause
