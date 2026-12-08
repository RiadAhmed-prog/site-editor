@echo off
rem Windows: double-click this file, or type  start-editor.bat  in Command Prompt.
rem It opens the website editor in your web browser. Keep this window open while you edit.
setlocal
cd /d "%~dp0"

where git >nul 2>nul
if errorlevel 1 (
  echo Git is not installed. Get it from https://git-scm.com/download/win and run this again.
  pause
  exit /b 1
)

if exist ".venv\Scripts\python.exe" goto venv

set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python 3 is not installed. Get it from https://www.python.org/downloads/
  echo During its setup, tick "Add python.exe to PATH". Then run this again.
  pause
  exit /b 1
)

%PY% -c "import PIL" >nul 2>nul && goto system
echo First run: setting up the picture tools. This takes a minute...
%PY% -m venv .venv
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if exist ".venv\Scripts\python.exe" goto venv
echo The picture tools could not be set up automatically. The editor starts anyway.

:system
%PY% editor.py %*
if errorlevel 1 pause
exit /b

:venv
".venv\Scripts\python.exe" editor.py %*
if errorlevel 1 pause
exit /b
