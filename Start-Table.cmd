@echo off
cd /d "%~dp0"
python ssgms_table.py %*
if errorlevel 1 py -3 ssgms_table.py %*
pause
