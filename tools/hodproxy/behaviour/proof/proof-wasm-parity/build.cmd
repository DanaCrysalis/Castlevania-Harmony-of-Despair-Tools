@echo off
rem Builds wasm-parity\main.wasm, wasm-host\main.wasm and wasm-enemy\main.wasm (the toolchain clang, as proof-bench\build.cmd).
setlocal
set ROOT=%~dp0..\..\..\..\..\
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
for %%M in (wasm-parity wasm-host wasm-enemy) do (
  "%LLVM%\clang.exe" --target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin -Wl,--no-entry -Wl,--allow-undefined ^
    -Wl,--initial-memory=131072 -Wl,--max-memory=16777216 "%~dp0%%M\main.c" -o "%~dp0%%M\main.wasm" || exit /b 1
)
endlocal & exit /b 0
