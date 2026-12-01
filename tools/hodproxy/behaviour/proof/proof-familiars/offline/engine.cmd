@echo off
rem proof-familiars offline run (FAMILIARS_BEHAVIOUR_PLAN.md section 5 step 2): makes art.json from the Mod Loader's
rem familiars.dat (made from the player's own disc: never committed), builds engine_test.cpp against the behaviour
rem engine's headers (its own Lua and wasm3 objects in %TEMP%\hod_fam_engine, as proof-bench's engine.cmd), runs it.
rem usage: engine.cmd [--head] [familiars.dat]   (default: tools\modloader\loader_data\features\familiars\familiars.dat)
rem   --head: build against HEAD's committed engine headers (git archive into %TEMP%\hod_fam_engine\head), for when the
rem   proxy writer's uncommitted edits in the checkout don't compile.
rem No game, no proxy DLL.
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\..\..\..\
set BH=%ROOT%tools\hodproxy\behaviour
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set OUT=%TEMP%\hod_fam_engine
set TEST=%HERE%engine_test.cpp
set HEAD=
if "%~1"=="--head" (
  set HEAD=1
  shift
)
set DAT=%~1
if "%DAT%"=="" set DAT=%ROOT%tools\modloader\loader_data\features\familiars\familiars.dat
if not exist "%DAT%" (
  echo no familiars.dat at %DAT%: build the Familiars mod's resources in the Mod Loader first
  exit /b 2
)
call "%ROOT%tools\vsenv.cmd" >nul 2>nul || exit /b 1
set /p W3FLAGS=<"%BH%\vendor\flags.txt"
if not exist "%OUT%\lua" mkdir "%OUT%\lua"
if not exist "%OUT%\wasm3" mkdir "%OUT%\wasm3"
if "%HEAD%"=="1" (
  if exist "%OUT%\head" rmdir /s /q "%OUT%\head"
  mkdir "%OUT%\head"
  git -C "%ROOT%." archive -o "%OUT%\head.tar" HEAD tools/hodproxy || exit /b 1
  tar -x -f "%OUT%\head.tar" -C "%OUT%\head" || exit /b 1
  if not exist "%OUT%\head\tools\hodproxy\behaviour\proof\proof-familiars\offline" mkdir "%OUT%\head\tools\hodproxy\behaviour\proof\proof-familiars\offline"
  copy /y "%HERE%engine_test.cpp" "%OUT%\head\tools\hodproxy\behaviour\proof\proof-familiars\offline\" >nul || exit /b 1
  set TEST=%OUT%\head\tools\hodproxy\behaviour\proof\proof-familiars\offline\engine_test.cpp
)
for %%f in ("%BH%\lua\*.c") do (
  if not exist "%OUT%\lua\%%~nf.o" "%LLVM%\clang.exe" -c -O2 -std=c99 -w -D_CRT_SECURE_NO_WARNINGS "%%f" -o "%OUT%\lua\%%~nf.o" || exit /b 1
)
for %%f in ("%BH%\wasm3\*.c") do (
  if not exist "%OUT%\wasm3\%%~nf.o" "%LLVM%\clang.exe" -c -O2 -std=c99 -w %W3FLAGS% -D_CRT_SECURE_NO_WARNINGS "%%f" -o "%OUT%\wasm3\%%~nf.o" || exit /b 1
)
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%make_art_json.py" "%DAT%" "%OUT%\art.json" || exit /b 1
"%LLVM%\clang++.exe" -O1 -std=c++20 -fuse-ld=lld -w %W3FLAGS% -D_CRT_SECURE_NO_WARNINGS "%TEST%" ^
  "%OUT%\lua\*.o" "%OUT%\wasm3\*.o" -o "%OUT%\engine_test.exe" -lkernel32 || exit /b 1
del "%OUT%\*.lib" "%OUT%\*.exp" 2>nul
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%check_block.py" "%OUT%\art.json" || exit /b 1
"%OUT%\engine_test.exe" "%HERE%.." "%DAT%" "%OUT%\art.json" "%OUT%\data"
endlocal & exit /b %ERRORLEVEL%
