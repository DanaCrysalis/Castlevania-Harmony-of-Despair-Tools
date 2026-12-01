@echo off
rem Build HarmonyRecomp (with the editor's runtime hooks) using the portable LLVM in toolchain\
rem and CMake/Ninja/MSVC libraries from Visual Studio 2022 Build Tools.
rem   build-runtime.cmd [configure]
setlocal
set ROOT=%~dp0
call "%ROOT%tools\vsenv.cmd" || exit /b 1
set PATH=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin;%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%
set SRC=%ROOT%external\Harmony-of-Despair
set OUT=%ROOT%build\runtime
if "%1"=="configure" goto configure
if not exist "%OUT%\build.ninja" goto configure
goto build
:configure
cmake -S "%SRC%" -B "%OUT%" -G Ninja ^
  -DCMAKE_BUILD_TYPE=RelWithDebInfo ^
  -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ ^
  "-DCMAKE_C_FLAGS=-march=x86-64-v2" "-DCMAKE_CXX_FLAGS=-march=x86-64-v2" ^
  -DREXSDK_DIR="%ROOT%external\rexglue-sdk" ^
  -DREXGLUE_USE_PREGENERATED=ON ^
  "-DGIT_EXECUTABLE=%ROOT%build\no-git.exe" || exit /b 1
:build
cmake --build "%OUT%" --target harmonyrecomp -- -k 0 || exit /b 1
endlocal
