@echo off
rem pick-python-pygame.cmd: sets PY to a Python that can run this game. The other .cmd files call it; there is no need to run it by hand.
rem The game draws its window with pygame, and pygame has no ready copy for the very newest Python. A plain "py -3" picks exactly that one.
rem First choice: a Python that already has pygame. Second: any that will do, 3.13 first.
rem The same as pick-python.cmd in our pygame games. Here pick-python.cmd looks for tkinter instead, for the ordinary window.
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
set "PYANY="
for %%V in (3.13 3.12 3.11 3.10 3.14) do call :try "py -%%V"
call :try "py -3"
call :try "python"
if not defined PY if defined PYANY set "PY=%PYANY%"
goto :eof

:try
if defined PY goto :eof
%~1 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if not "%errorlevel%"=="0" goto :eof
if not defined PYANY set "PYANY=%~1"
%~1 -c "import pygame" >nul 2>nul
if not "%errorlevel%"=="0" goto :eof
set "PY=%~1"
goto :eof
