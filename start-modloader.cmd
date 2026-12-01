@echo off
rem HoD Mod Loader: put packaged chapters (.hodchapter) into the game's chapter slots (opens http://localhost:8780/).
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -I tools\modloader\modloader.py %*
) else (
  py -3 -I tools\modloader\modloader.py %*
)
