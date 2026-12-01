@echo off
rem Find Visual Studio's C++ build tools (any edition, any drive) and set VS to its folder, then load vcvars64.
rem   call "%~dp0vsenv.cmd" || exit /b 1     (a VS already set in the environment wins)
if defined VS if exist "%VS%\VC\Auxiliary\Build\vcvars64.bat" goto found
set "VS="
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" set "VSWHERE=%ProgramFiles%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" goto missing
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
if not defined VS goto missing
if not exist "%VS%\VC\Auxiliary\Build\vcvars64.bat" goto missing
:found
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
exit /b 0
:missing
echo Visual Studio's C++ build tools were not found (install Build Tools for Visual Studio 2022, "Desktop development with C++"), or set VS to its folder.
exit /b 1
