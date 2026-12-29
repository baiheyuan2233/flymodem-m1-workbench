@echo off
chcp 65001 >nul
title M1 own-SIM unlock
set "PY=python"
if not exist "%PY%" set "PY=python"
"%PY%" -X utf8 "%~dp0scripts\m1_enable.py" %*
echo.
echo Done. Press any key to close.
pause >nul
