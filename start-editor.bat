@echo off
rem Windows: double-click this file to open the website editor in your web browser.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto venv
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import PIL" >nul 2>nul && goto system
echo First run: setting up the picture tools (this takes a minute)...
%PY% -m venv .venv
if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if exist ".venv\Scripts\python.exe" goto venv
:system
%PY% editor.py %*
if errorlevel 1 pause
goto :eof
:venv
".venv\Scripts\python.exe" editor.py %*
if errorlevel 1 pause
