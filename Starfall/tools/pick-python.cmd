@echo off
rem pick-python.cmd  -  sets PY to a Python that can run this game: 3.10 or later, with tkinter (its window library).
rem Called by the other .cmd files, not by hand. Windows' empty "python" from the Store answers "where", so each is tried for real.
rem Looking must never fetch one: the newest Windows "py" can download a Python that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
call :try "py -3"
for %%V in (3.14 3.13 3.12 3.11 3.10) do call :try "py -%%V"
call :try "python"
goto :eof

:try
if defined PY goto :eof
%~1 -c "import sys, tkinter; sys.exit(0 if sys.version_info[:2] >= (3, 10) else 1)" >nul 2>nul
if not "%errorlevel%"=="0" goto :eof
set "PY=%~1"
goto :eof
