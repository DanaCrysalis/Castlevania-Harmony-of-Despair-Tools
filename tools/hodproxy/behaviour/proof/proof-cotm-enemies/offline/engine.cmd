@echo off
rem The scripted CotM enemies in the real behaviour engine (COTM_ENEMIES_BEHAVIOUR_PLAN part G): write_mod.py writes the
rem mod folder as the Mod Loader does at Start (make_hodmods.cotm_behaviour), then engine_test.cpp, built against the
rem engine's headers with its own patched Lua and wasm3 objects in %TEMP%\hod_cotm_enemies_engine, loads it with
rem load_mods and drives the Poison Worm, the Skeleton Bomber and Cerberus against a mock game. No game, no proxy DLL.
rem The last line is "N passed, M failed". usage: engine.cmd
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\..\..\..\
set BH=%ROOT%tools\hodproxy\behaviour
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set OUT=%TEMP%\hod_cotm_enemies_engine
call "%ROOT%tools\vsenv.cmd" >nul 2>nul || exit /b 1
set /p W3FLAGS=<"%BH%\vendor\flags.txt"
if not exist "%OUT%\lua" mkdir "%OUT%\lua"
if not exist "%OUT%\wasm3" mkdir "%OUT%\wasm3"
for %%f in ("%BH%\lua\*.c") do (
  if not exist "%OUT%\lua\%%~nf.o" "%LLVM%\clang.exe" -c -O2 -std=c99 -w -D_CRT_SECURE_NO_WARNINGS "%%f" -o "%OUT%\lua\%%~nf.o" || exit /b 1
)
for %%f in ("%BH%\wasm3\*.c") do (
  if not exist "%OUT%\wasm3\%%~nf.o" "%LLVM%\clang.exe" -c -O2 -std=c99 -w %W3FLAGS% -D_CRT_SECURE_NO_WARNINGS "%%f" -o "%OUT%\wasm3\%%~nf.o" || exit /b 1
)
"%LLVM%\clang++.exe" -O1 -std=c++20 -fuse-ld=lld -w %W3FLAGS% -D_CRT_SECURE_NO_WARNINGS "%HERE%engine_test.cpp" ^
  "%OUT%\lua\*.o" "%OUT%\wasm3\*.o" -o "%OUT%\engine_test.exe" -lkernel32 || exit /b 1
del "%OUT%\*.lib" "%OUT%\*.exp" 2>nul
if exist "%OUT%\mod" rmdir /s /q "%OUT%\mod"
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%write_mod.py" "%OUT%\mod" || exit /b 1
"%OUT%\engine_test.exe" "%OUT%\mod"
endlocal & exit /b %ERRORLEVEL%
