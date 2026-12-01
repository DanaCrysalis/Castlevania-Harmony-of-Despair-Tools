@echo off
rem Start the HoD map editor (development checkout) and open it in the default browser.
rem The first start builds the asset library from the installed game and DLC (a few minutes).
cd /d "%~dp0"
".venv\Scripts\python.exe" -I tools\start.py editor %*
if errorlevel 1 pause
