@echo off
rem RADFALL: the Card Game, on the text table. Needs only Python 3.8 or later.
setlocal EnableDelayedExpansion
cd /d "%~dp0"
rem Looking must never fetch a Python: the newest Windows "py" can download one that is only asked about.
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PY="
for %%V in ("py -3.13" "py -3.12" "py -3.14" "py -3.11" "py -3.10" "py -3" "python" "python3") do (
  if not defined PY (
    %%~V -c "import sys" >nul 2>nul
    if "!errorlevel!"=="0" set "PY=%%~V"
  )
)
if not defined PY (
  echo  RADFALL: the Card Game needs Python 3.8 or later. Get it from https://www.python.org/downloads/
  pause
  goto :eof
)
%PY% play_text.py %*
pause
