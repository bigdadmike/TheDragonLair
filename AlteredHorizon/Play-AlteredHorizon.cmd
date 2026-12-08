@echo off
rem Altered Horizon - double-click to play. Installs pygame the first time if it is missing.
cd /d "%~dp0"
python -c "import pygame" 2>nul || python -m pip install pygame
python view\play.py
if errorlevel 1 pause
