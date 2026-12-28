@echo off
rem Startar Dogland i Windows. Dubbelklicka pa den har filen.
cd /d "%~dp0"

set PY=py
where py >nul 2>&1 || set PY=python

%PY% -c "import pygame; pygame.IS_CE" >nul 2>&1 || %PY% -m pip install -r requirements.txt
%PY% main.py

if errorlevel 1 (
    echo.
    echo Nagot gick fel. Se meddelandet ovanfor och README.md, rubriken Windows.
    pause
)
