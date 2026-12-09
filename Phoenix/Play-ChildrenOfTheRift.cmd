@echo off
REM Children of the Rift, prototype P-1. Needs Python 3 and pygame (py -m pip install pygame).
cd /d "%~dp0"
py -c "import pygame" 2>nul || py -m pip install pygame
py view\play.py
