@echo off
rem C2 (dev AOT tier): the offline engine run with bench-wasm on WAMR's AOT tier. Needs engine.cmd run once first
rem (its Lua/wasm3 objects in %TEMP%\hod_bench_engine), the WAMR source and wamrc (tools\hodproxy\behaviour\wamr).
rem Builds engine_test.cpp with -DHOD_WASM_AOT=1 into %TEMP%\hod_bench_engine_aot, makes the module's .aot (a dump
rem run, then make_aot.py) and runs compare.py there with HOD_WASM_AOT_DIR set: bench-wasm's column is then the
rem compiled tier (the log's "[aot] ...: compiled tier" line says so). Arguments go to compare.py.
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\..\..\..\
set BH=%ROOT%tools\hodproxy\behaviour
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set IN=%TEMP%\hod_bench_engine
set OUT=%TEMP%\hod_bench_engine_aot
set WOBJ=%OUT%\wamr_objs
set WI=%ROOT%tools\hodproxy\behaviour\wamr\src\core\iwasm\include
if not exist "%IN%\wasm3\m3_env.o" (echo engine_aot: run engine.cmd first & exit /b 1)
call "%ROOT%tools\vsenv.cmd" >nul 2>nul || exit /b 1
set /p W3FLAGS=<"%BH%\vendor\flags.txt"
if not exist "%OUT%" mkdir "%OUT%"
call "%BH%\wamr\build_wamr.cmd" "" "%WOBJ%" || exit /b 1
"%LLVM%\clang++.exe" -O1 -std=c++20 -fuse-ld=lld -w %W3FLAGS% -D_CRT_SECURE_NO_WARNINGS -DHOD_WASM_AOT=1 -I"%WI%" ^
  "%HERE%engine_test.cpp" "%IN%\lua\*.o" "%IN%\wasm3\*.o" "%WOBJ%\*.o" "%WOBJ%\*.obj" -o "%OUT%\engine_test.exe" -lkernel32 || exit /b 1
del "%OUT%\*.lib" "%OUT%\*.exp" 2>nul
if exist "%OUT%\aot" rmdir /s /q "%OUT%\aot"
mkdir "%OUT%\aot"
set HOD_WASM_AOT_DIR=%OUT%\aot
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%compare.py" "%OUT%" --runs 1 --set window_frames=5 >nul 2>nul
"%ROOT%.venv\Scripts\python.exe" -I "%BH%\wamr\make_aot.py" "%OUT%\aot" || exit /b 1
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%compare.py" "%OUT%" %*
endlocal & exit /b %ERRORLEVEL%
