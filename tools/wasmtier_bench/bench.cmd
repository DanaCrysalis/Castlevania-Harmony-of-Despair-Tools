@echo off
rem WASM_LOADTIME_COMPILE.md B1-B3 offline: builds bench_tiers.exe (WAMR AOT runtime + the engine's wasm3, clang-cl),
rem the proof-bench module and its gasified copy, compiles both with wamrc, then runs every tier.
rem   bench.cmd [WAMR source folder] [wamrc.exe]     defaults: work\wamr_src_2.4.6\..., work\wamr_build_2.4.6\wamrc.exe
rem Dev only: the WAMR source and wamrc are local builds under work\ (never in git). Output: %TEMP%\hod_wasmtier_bench.
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\
set WAMR=%~1
if "%WAMR%"=="" set WAMR=%ROOT%work\wamr_src_2.4.6\wasm-micro-runtime-WAMR-2.4.6
set WAMRC=%~2
if "%WAMRC%"=="" set WAMRC=%ROOT%work\wamr_build_2.4.6\wamrc.exe
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set OUT=%TEMP%\hod_wasmtier_bench
set SRC=%ROOT%tools\hodproxy\behaviour\proof\proof-bench\bench-wasm
set VS=C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools
set CMAKE=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe
set NINJA=%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja\ninja.exe
if not exist "%WAMR%\build-scripts\runtime_lib.cmake" echo bench: no WAMR source at %WAMR% & exit /b 1
if not exist "%WAMRC%" echo bench: no wamrc at %WAMRC% & exit /b 1
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
"%CMAKE%" -S "%HERE%." -B "%OUT%\build" -G Ninja "-DCMAKE_MAKE_PROGRAM=%NINJA%" -DCMAKE_BUILD_TYPE=Release ^
  "-DCMAKE_C_COMPILER=%LLVM%\clang-cl.exe" "-DCMAKE_CXX_COMPILER=%LLVM%\clang-cl.exe" "-DWAMR_ROOT=%WAMR%" >"%OUT%-cmake.log" 2>&1 || (type "%OUT%-cmake.log" & exit /b 1)
"%CMAKE%" --build "%OUT%\build" >"%OUT%-build.log" 2>&1 || (type "%OUT%-build.log" & exit /b 1)
"%ROOT%.venv\Scripts\python.exe" -I "%HERE%gasify.py" "%SRC%\main.c" "%OUT%\main_gas.c" || exit /b 1
set WFLAGS=--target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin -Wl,--no-entry -Wl,--allow-undefined -Wl,--initial-memory=131072 -Wl,--max-memory=16777216
"%LLVM%\clang.exe" %WFLAGS% "%SRC%\main.c" -o "%OUT%\main.wasm" || exit /b 1
"%LLVM%\clang.exe" %WFLAGS% -I"%SRC%" "%OUT%\main_gas.c" -o "%OUT%\main_gas.wasm" || exit /b 1
rem (wamrc's default code model emits 32-bit relocations: the AOT code must load below 2 GB, which bench_tiers' link
rem  flags guarantee; see README for the game side)
set AFLAGS=--target=x86_64 --opt-level=3 --bounds-checks=1 --stack-bounds-checks=1 --disable-simd
"%WAMRC%" %AFLAGS% "--stack-usage=%OUT%\main.su" -o "%OUT%\main.aot" "%OUT%\main.wasm" >nul || exit /b 1
"%WAMRC%" %AFLAGS% "--stack-usage=%OUT%\main_gas.su" -o "%OUT%\main_gas.aot" "%OUT%\main_gas.wasm" >nul || exit /b 1
set B=%OUT%\build\bench_tiers.exe
echo == wasm3 (no gas) & "%B%" "%OUT%\main.wasm" wasm3 runs=3 %3 %4 %5 || exit /b 1
echo == wasm3 (its gas armed, as the engine) & "%B%" "%OUT%\main.wasm" wasm3gas runs=3 %3 %4 %5 || exit /b 1
echo == aot (no gas) & "%B%" "%OUT%\main.aot" aot runs=3 %3 %4 %5 || exit /b 1
echo == aot (gasified, the injection pass stand-in) & "%B%" "%OUT%\main_gas.aot" aot runs=3 %3 %4 %5 || exit /b 1
echo == wasm3 (gasified module, no own gas) & "%B%" "%OUT%\main_gas.wasm" wasm3 runs=3 %3 %4 %5 || exit /b 1
for %%f in ("%OUT%\main.aot" "%OUT%\main_gas.aot" "%OUT%\main.wasm") do echo size %%~nxf %%~zf
echo == stack usage (B2) & type "%OUT%\main.su"
endlocal
