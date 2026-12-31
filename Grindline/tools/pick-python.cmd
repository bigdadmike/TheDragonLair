@echo off
rem pick-python.cmd  -  sets PY to a Python that can run this game. Called by the other .cmd files, not by hand.
rem The 3D library (panda3d) has Windows builds for Python 3.12, 3.13 and 3.14 only. A plain "py -3" can be 3.15, which has none.
rem First choice: one of those that already has the game's libraries. Second: any of those, 3.13 first.
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
set "PYOLD="
for %%V in (3.13 3.12 3.14) do call :try "py -%%V"
call :try "python"
call :try "py -3"
if not defined PY if defined PYOLD set "PY=%PYOLD%"
goto :eof

:try
if defined PY goto :eof
%~1 -c "import sys; sys.exit(0 if (3, 12) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32 else 1)" >nul 2>nul
if not "%errorlevel%"=="0" goto :eof
if not defined PYOLD set "PYOLD=%~1"
%~1 -c "import ursina, PIL" >nul 2>nul
if not "%errorlevel%"=="0" goto :eof
set "PY=%~1"
goto :eof
