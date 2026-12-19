@echo off
cd /d "%~dp0"
title GRINDLINE
where py >nul 2>nul && (py -3 grindline.py %*) || (python grindline.py %*)
echo.
pause

