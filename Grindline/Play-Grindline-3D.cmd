@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (py -3 grindline3d.py %* & exit /b)
python grindline3d.py %*

