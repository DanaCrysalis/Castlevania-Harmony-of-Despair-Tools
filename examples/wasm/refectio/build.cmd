@echo off
rem Builds main.wasm from main.c with clang's wasm32 target, then packs refectio-wasm.hodmod.
rem clang: set CLANG to its full path, or have clang on PATH (LLVM or wasi-sdk), or use the checkout's toolchain folder.
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\
if not defined CLANG set CLANG=clang
where "%CLANG%" >nul 2>nul || set CLANG=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin\clang.exe
"%CLANG%" --target=wasm32 -mcpu=mvp -O2 -nostdlib -fno-builtin -Wl,--no-entry -Wl,--allow-undefined ^
  -Wl,--initial-memory=131072 -Wl,--max-memory=16777216 "%HERE%main.c" -o "%HERE%main.wasm" || exit /b 1
py -3 "%HERE%..\pack_hodmod.py" "%HERE%." || exit /b 1
endlocal
