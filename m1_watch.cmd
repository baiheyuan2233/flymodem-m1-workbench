@echo off
chcp 65001 >nul
title M1 auto-unlock watcher
set "PY=python"
if not exist "%PY%" set "PY=python"
"%PY%" -X utf8 "%~dp0scripts\m1_watch.py"
echo.
echo Watcher stopped. Press any key to close.
pause >nul
