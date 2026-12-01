@echo off
rem Builds wamrc.exe (WAMR 2.4.6's AOT compiler, plan step C1; WASM_LOADTIME_COMPILE.md section 9) from the full WAMR release
rem source against the repo's LLVM 20.1.8, the way C1 did (tools\wasmtier_bench\README.md), with __FILE__ trimmed so
rem the exe never names this PC's folders. tools\build_exe.py ships the result in tools\bin\wamr (aotcache.py runs it at
rem the Mod Loader's Start). Needs CMake + Ninja from VS 2022's C++ build tools and the DIA SDK (both found by
rem tools\vsenv.cmd's Visual Studio). Takes several minutes (LLVM is prebuilt; only WAMR's compiler is compiled).
rem   build_wamrc.cmd [WAMR source root] [build folder] [folder holding zydis-src + zycore-src]
rem Defaults: work\wamr_src_2.4.6\wasm-micro-runtime-WAMR-2.4.6 (the tarball vendor_wamr.py checks, extracted),
rem work\wamr_build_2.4.6, and none (CMake's FetchContent clones WAMR's pinned zydis/zycore tags: the runtime part
rem compiled into wamrc wants them on Windows; give a folder that has them to stay offline).
setlocal
set ROOT=%~dp0..\..\..\..
for %%i in ("%ROOT%") do set ROOT=%%~fi
set W=%~1
if "%W%"=="" set W=%ROOT%\work\wamr_src_2.4.6\wasm-micro-runtime-WAMR-2.4.6
set B=%~2
if "%B%"=="" set B=%ROOT%\work\wamr_build_2.4.6
set DEPS=%~3
if not exist "%W%\wamr-compiler\CMakeLists.txt" (echo build_wamrc: no WAMR source at "%W%" & exit /b 1)
call "%ROOT%\tools\vsenv.cmd" >nul 2>nul || exit /b 1
where cmake >nul 2>nul || (echo build_wamrc: no cmake ^(VS build tools^) & exit /b 1)
where ninja >nul 2>nul || (echo build_wamrc: no ninja ^(VS build tools^) & exit /b 1)
set DIA=%VSINSTALLDIR%DIA SDK\lib\amd64\diaguids.lib
if not exist "%DIA%" (echo build_wamrc: no DIA SDK at "%DIA%" & exit /b 1)
set LLVMDIR=%ROOT%\toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\lib\cmake\llvm
set FC=
if not "%DEPS%"=="" set FC="-DFETCHCONTENT_SOURCE_DIR_ZYDIS=%DEPS%\zydis-src" "-DFETCHCONTENT_SOURCE_DIR_ZYCORE=%DEPS%\zycore-src"
set TRIM=%W%;%B%;%ROOT%
if not "%DEPS%"=="" set TRIM=%W%;%B%;%DEPS%;%ROOT%
cmake -S "%W%\wamr-compiler" -B "%B%" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=cl -DCMAKE_CXX_COMPILER=cl ^
  -DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded -DCMAKE_POLICY_DEFAULT_CMP0091=NEW -DWAMR_BUILD_WITH_CUSTOM_LLVM=1 ^
  "-DLLVM_DIR=%LLVMDIR%" "-DCMAKE_PROJECT_INCLUDE=%~dp0wamrc_shims.cmake" "-DHOD_DIA_LIB=%DIA%" "-DHOD_TRIM_DIRS=%TRIM%" ^
  %FC% || exit /b 1
cmake --build "%B%" --target wamrc || exit /b 1
"%B%\wamrc.exe" --version || exit /b 1
endlocal & exit /b 0
