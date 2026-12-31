@echo off
setlocal EnableExtensions
title GRINDLINE 3D -- The Lazy-8 of Crosstown
set "HERE=%~dp0"
if "%HERE:~-1%"=="\" set "HERE=%HERE:~0,-1%"
cd /d "%HERE%"
call "%HERE%\tools\pick-python.cmd"
if not defined PY goto :nopython
%PY% -c "import ursina" >nul 2>nul
if not "%errorlevel%"=="0" goto :nopython
%PY% "%HERE%\grindline3d.py" %*
if not "%errorlevel%"=="0" goto :crashed
exit /b 0

:nopython
echo ====================================================================
echo [ERROR] No Python 3.12, 3.13 or 3.14 on this PC can run ursina.
echo Python 3.15 has no Panda3D build yet. Run Install-Game.cmd to set it up.
echo ====================================================================
pause
exit /b 1

:crashed
echo.
echo [ERROR] GRINDLINE stopped with an error - see the message above.
echo Your autosave is safe: start the game again and pick Continue.
pause
exit /b 1
