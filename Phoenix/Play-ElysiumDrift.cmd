@echo off
REM Children of the Rift: Elysium Drift, the living city and the dive (a first screen). Needs Python 3 and pygame.
cd /d "%~dp0"
py -c "import pygame" 2>nul || py -m pip install pygame
py view\city.py %*
