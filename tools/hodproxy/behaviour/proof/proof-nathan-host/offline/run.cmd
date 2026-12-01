@echo off
rem The character host's offline smoke (CHARACTER_HOST_DESIGN.md H6): builds a Lua host from the behaviour engine's own
rem patched Lua into %TEMP%\hod_nathan_host_smoke and runs test.lua (Nathan's script and the smoke mod against a mock
rem of the v0.23 calls). No game, no proxy. Prints each check; the last line is "N passed, M failed".
rem usage: run.cmd
setlocal
set HERE=%~dp0
set ROOT=%HERE%..\..\..\..\..\..\
set LUA=%ROOT%tools\hodproxy\behaviour\lua
set LLVM=%ROOT%toolchain\clang+llvm-20.1.8-x86_64-pc-windows-msvc\bin
set OUT=%TEMP%\hod_nathan_host_smoke
call "%ROOT%tools\vsenv.cmd" >nul || exit /b 1
if not exist "%OUT%" mkdir "%OUT%"
for %%f in ("%LUA%\*.c") do (
  if not exist "%OUT%\%%~nf.o" "%LLVM%\clang.exe" -c -O1 -std=c99 -w -D_CRT_SECURE_NO_WARNINGS "%%f" -o "%OUT%\%%~nf.o" || exit /b 1
)
"%LLVM%\clang.exe" -O1 -std=c99 -fuse-ld=lld -D_CRT_SECURE_NO_WARNINGS -I"%LUA%" "%HERE%host.c" "%OUT%\*.o" -o "%OUT%\host.exe" || exit /b 1
del "%OUT%\*.lib" "%OUT%\*.exp" 2>nul
"%OUT%\host.exe" "%HERE%test.lua" "%HERE%.." || exit /b 1
"%OUT%\host.exe" "%HERE%test_dss.lua" "%HERE%.."
endlocal & exit /b %ERRORLEVEL%
