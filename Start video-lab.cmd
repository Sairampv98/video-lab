@echo off
rem Double-click to open video-lab's review desk in the browser, with "New video" on its first page.
rem The first time it makes a project "my_first_video"; after that it opens the last project. When the computer lacks
rem something the steps need, the desk opens on its Set up page. Uses the main folder's .venv, else py, else python.
cd /d "%~dp0"
set "PY="
set "SETUP="
if not exist ".venv\Scripts\python.exe" set "SETUP=1"
if exist "studio\setup.unfinished" set "SETUP=1"
if defined SETUP powershell -NoProfile -ExecutionPolicy Bypass -File studio\tools\setup_windows.ps1
if exist "studio\studio.local.cmd" call "studio\studio.local.cmd"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo No Python found. Install Python 3, then run studio\tools\setup_check.py
  pause
  exit /b 2
)
%PY% -I studio\tools\start_desk.py %*
if errorlevel 1 pause
