@echo off
rem proof-bench offline run: builds engine_test.cpp against the behaviour engine's headers (its own patched Lua and wasm3
rem objects in %TEMP%\hod_bench_engine, as the Nathan proof's engine.cmd does), then runs compare.py: each variant
rem (bench-lua, bench-wasm) loaded by the real engine against a mock game, frames timed, results compared.
rem usage: engine.cmd [compare.py arguments, e.g. --runs 3 --set window_frames=120]    No game, no proxy DLL. OFFLINE numbers.
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\..\..\..\
set BH=%ROOT%tools\hodproxy\behaviour
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set OUT=%TEMP%\hod_bench_engine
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
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%compare.py" "%OUT%" %*
endlocal & exit /b %ERRORLEVEL%
