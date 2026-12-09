@echo off
rem Chay mot kich ban trong Qtenv. Dung: _chay.cmd <Config> <run>   (cac file Sxx_*.cmd goi file nay)
call "%~dp0_opp.cmd" || (pause & exit /b 1)
set "ROOT=%~dp0.."
if not exist "%ROOT%\..\deps\inet-4.7.0\src\libINET.dll" (echo [LOI] Chua co INET 4.7.0. Nhap dup setup.cmd o thu muc goc repo truoc. & pause & exit /b 1)
set "HOME=%OPP%"
set "MSYSTEM=CLANG64"
set "CHERE_INVOKING=1"
"%OPP%\tools\win32.x86_64\usr\bin\bash.exe" -lc "cd \"$(cygpath -u \"$OPP\")\" && . ./setenv -q >/dev/null 2>&1; cd \"$(cygpath -u \"$ROOT\")\" && sh run.sh Qtenv %1 -r %2"
if errorlevel 1 pause
